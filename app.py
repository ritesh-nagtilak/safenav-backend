import os
from dotenv import load_dotenv
load_dotenv()

from flask import Flask, request, jsonify
from flask_cors import CORS

# Blueprints
from models.db import init_db
from routes.auth import auth_bp
from routes.guardians import guardians_bp
from routes.crime import crime_bp
from routes.sos import sos_bp
from routes.admin import admin_bp
from routes.route import route_bp

from utils.crime_loader import load_crime_data

# ML
from ml.route_risk_model import predict_risk, predict_probability

import requests
from math import sqrt

# -------------------------------------------------
# APP INIT
# -------------------------------------------------

app = Flask(__name__)

CORS(
    app,
    resources={r"/api/*": {"origins": "*"}},
    supports_credentials=True,
    methods=["GET", "POST", "OPTIONS", "DELETE", "PUT"],
    allow_headers=["Content-Type", "Authorization"]
)

# -------------------------------------------------
# DATABASE INIT
# -------------------------------------------------

init_db()
load_crime_data()

# -------------------------------------------------
# REGISTER BLUEPRINTS
# -------------------------------------------------

app.register_blueprint(auth_bp, url_prefix="/api")
app.register_blueprint(guardians_bp, url_prefix="/api")
app.register_blueprint(crime_bp, url_prefix="/api")
app.register_blueprint(sos_bp, url_prefix="/api")
app.register_blueprint(admin_bp, url_prefix="/api")
app.register_blueprint(route_bp, url_prefix="/api")

# -------------------------------------------------
# HEALTH CHECK
# -------------------------------------------------

@app.route("/")
def health():
    return jsonify({"status": "SafeNav Backend Running"})


# -------------------------------------------------
# ADMIN CREATE RESPONDER
# -------------------------------------------------

@app.route("/api/admin/create_responder", methods=["POST"])
def create_responder():

    from models.db import get_db
    from utils.security import hash_password

    data = request.json

    name = data["name"]
    mobile = data["mobile"]
    password = hash_password(data["password"])
    role = data["role"]

    if role not in ["police", "volunteer"]:
        return jsonify({"error": "Invalid role"}), 400

    db = get_db()

    db.execute(
        "INSERT INTO users(name,mobile,password,role,created_by) VALUES(?,?,?,?,?)",
        (name, mobile, password, role, data["admin_id"])
    )

    db.commit()
    db.close()

    return jsonify({"success": True})


# -------------------------------------------------
# HELPERS
# -------------------------------------------------

def distance(a, b, c, d):
    """Simple Euclidean distance in degrees (~ city scale)."""
    return sqrt((c - a) ** 2 + (d - b) ** 2)


# Pune locality hard overrides
LOCALITY_OVERRIDES = {
    "narhe": (18.4474, 73.8245),
    "katraj": (18.4575, 73.8671),
    "swargate": (18.5018, 73.8636),
    "shivajinagar": (18.5308, 73.8475),
    "hadapsar": (18.5089, 73.9259),
    "wakad": (18.5993, 73.7645),
}


# -------------------------------------------------
# GEOCODER
# -------------------------------------------------

def geocode(place: str):

    place = place.strip()

    # direct lat,lng support
    if "," in place:
        try:
            lat, lon = place.split(",")
            return float(lat), float(lon)
        except:
            pass

    key = place.lower()

    if key in LOCALITY_OVERRIDES:
        return LOCALITY_OVERRIDES[key]

    headers = {"User-Agent": "SafeNav-App"}

    queries = [
        f"{place} Pune",
        f"{place} Pimpri Chinchwad",
        f"{place} PCMC",
        f"{place} Maharashtra",
    ]

    for q in queries:
        try:

            r = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": q, "format": "json", "limit": 1},
                headers=headers,
                timeout=5
            )

            data = r.json()

            if data:
                return float(data[0]["lat"]), float(data[0]["lon"])

        except:
            continue

    raise ValueError(f"Location not found: {place}")


def label_from_ml(x: int):
    return ["SAFE", "MODERATE", "UNSAFE"][x]


# -------------------------------------------------
# SEGMENT RISK ENGINE
# -------------------------------------------------

def segment_risk_from_crimes(mid_lat, mid_lon, crimes, is_night):

    radius_deg = 0.007

    severities = []
    crime_count = 0

    for c in crimes:

        lat = c.get("latitude")
        lon = c.get("longitude")

        if lat is None or lon is None:
            continue

        if distance(mid_lat, mid_lon, lat, lon) <= radius_deg:

            crime_count += 1
            sev = c.get("severity") or 0
            severities.append(sev)

    avg_sev = (sum(severities) / len(severities)) if severities else 0
    max_sev = max(severities) if severities else 0

    features = [
        float(crime_count),
        float(avg_sev),
        float(max_sev),
        1 if is_night else 0,
        0
    ]

    try:
        cls = int(predict_risk(features))
        probs = predict_probability(features)
    except Exception:
        cls = 0
        probs = [1.0,0.0,0.0]

    return {
        "crime_count": crime_count,
        "avg_severity": avg_sev,
        "max_severity": max_sev,
        "class": int(cls),
        "label": label_from_ml(cls),
        "confidence": float(probs[cls]),
    }


# -------------------------------------------------
# ML ROUTE API
# -------------------------------------------------

@app.route("/api/ml/routes", methods=["POST"])
def ml_routes():

    try:

        data = request.get_json(force=True)

        src = data.get("source")
        dst = data.get("destination")
        is_night = data.get("time") == "night"

        if not src or not dst:
            return jsonify({"error": "Source and destination required"}), 400

        crime_res = requests.get(
            "http://127.0.0.1:5000/api/crimes",
            timeout=5
        ).json()

        # handle wrapped response
        if isinstance(crime_res, dict) and "data" in crime_res:
            crimes = crime_res["data"]
        else:
            crimes = crime_res

        s_lat, s_lon = geocode(src)
        d_lat, d_lon = geocode(dst)

        osrm_response = requests.get(
            f"https://router.project-osrm.org/route/v1/driving/{s_lon},{s_lat};{d_lon},{d_lat}",
            params={
                "alternatives": "true",
                "geometries": "geojson",
                "overview": "full",
                "steps": "true",
            },
            timeout=8,
        )

        osrm = osrm_response.json()

        if "routes" not in osrm:
            return jsonify({"error": "OSRM route not found"}), 500

        routes = []

        for r in osrm.get("routes", []):

            coords = [[c[1], c[0]] for c in r["geometry"]["coordinates"]]

            segments = []
            total_crime_density = 0
            total_avg_sev = 0
            total_max_sev = 0

            seg_count = 0
            unsafe_segments = 0

            

            step = max(1, len(coords) // 80)

            for i in range(len(coords) - 1):

                a = coords[i]
                b = coords[i + 1]

                # Only run ML on sampled segments
                if i % step == 0:

                    mid_lat = (a[0] + b[0]) / 2
                    mid_lon = (a[1] + b[1]) / 2

                    seg = segment_risk_from_crimes(
                        mid_lat, mid_lon, crimes, is_night
                    )

                    seg_class = seg["class"]

                    if seg_class == 2:
                        color = "#ef4444"
                        unsafe_segments += 1
                    elif seg_class == 1:
                        color = "#f59e0b"
                    else:
                        color = "#10b981"

                    last_color = color
                    last_class = seg_class
                    last_seg = seg

                # draw using last ML result
                segments.append({
                    "coords": [a, b],
                    "midpoint": [(a[0]+b[0])/2, (a[1]+b[1])/2],
                    "label": last_seg["label"],
                    "class": last_class,
                    "confidence": last_seg["confidence"],
                    "crime_count": last_seg["crime_count"],
                    "avg_severity": last_seg["avg_severity"],
                    "max_severity": last_seg["max_severity"],
                    "color": last_color,
                })

                total_crime_density += last_seg["crime_count"]
                total_avg_sev += last_seg["avg_severity"]
                total_max_sev += last_seg["max_severity"]

                seg_count += 1

            if seg_count == 0:
                routes.append({
                    "geometry": coords,
                    "eta": int(r["duration"] / 60),
                    "safety": "SAFE",
                    "confidence": 0.9,
                    "reason": "Default safe route",
                    "segments": [],
                    "steps": r["legs"][0]["steps"] if "legs" in r and r["legs"] else [],
                })
                continue

            avg_crime_density = total_crime_density / seg_count
            avg_avg_sev = total_avg_sev / seg_count
            avg_max_sev = total_max_sev / seg_count

            route_features = [
                float(avg_crime_density),
                float(avg_avg_sev),
                float(avg_max_sev),
                1 if is_night else 0,
                0
            ]

            risk_class = int(predict_risk(route_features))
            probs = predict_probability(route_features)

            label = label_from_ml(risk_class)
            confidence = float(probs[risk_class])

            routes.append({
                "geometry": coords,
                "eta": int(r["duration"] / 60),
                "safety": label,
                "confidence": confidence,
                "segments": segments,
                "segment_count": seg_count,
                "unsafe_segments": unsafe_segments,
                "steps": r["legs"][0]["steps"] if "legs" in r and r["legs"] else [],
            })

        if routes and not any(r["safety"] == "SAFE" for r in routes):
            safest = min(routes, key=lambda x: x["confidence"])
            safest["safety"] = "SAFE"

        return jsonify({"routes": routes[:3]})

    except Exception as e:

        return jsonify({
            "error": "Route processing failed",
            "message": str(e)
        }), 500


# -------------------------------------------------
# RUN
# -------------------------------------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)