from flask import Blueprint, request, jsonify

from models.db import get_db
from utils.security import hash_password, verify_password

auth_bp = Blueprint("auth", __name__)

# Only normal users can register publicly
ALLOWED_ROLES = {"user"}

def _normalize_mobile(mobile: str) -> str:
    digits = "".join(ch for ch in (mobile or "") if ch.isdigit())
    return digits[len(digits)-10:] if len(digits) >= 10 else digits



# ---------------- REGISTER ----------------
@auth_bp.route("/register", methods=["POST"])
def register():

    data = request.get_json(force=True)

    name = data.get("name")
    mobile = _normalize_mobile(data.get("mobile"))
    password = data.get("password")
    role = (data.get("role") or "user").strip().lower()

    if role in ["police", "volunteer"]:
         return jsonify({
             "status": "error",
             "message": "Only admin can create police or volunteer accounts",
             "success": False
         }), 403

    if not name or not mobile or not password:
        return jsonify({
            "status": "error",
            "message": "All fields are required",
            "success": False
        }), 400

    if len(mobile) != 10:
        return jsonify({
            "status": "error",
            "message": "Mobile must be 10 digits",
            "success": False
        }), 400

    if role not in ["user", "guardian", "police", "volunteer"]:
        return jsonify({
            "status": "error",
            "message": "Invalid role",
            "success": False
        }), 400

    db = get_db()

    try:

        existing = db.execute(
            "SELECT * FROM users WHERE mobile=?",
            (mobile,)
        ).fetchone()

        # ---------------- EXISTING USER ----------------
        if existing:

            if verify_password(password, existing["password"]):

                return jsonify({
                    "status": "success",
                    "message": "User already registered",
                    "success": True,
                    "data": {
                        "user": {
                            "id": dict(existing)["id"],
                            "name": dict(existing)["name"],
                            "mobile": dict(existing)["mobile"],
                            "role": dict(existing)["role"],
                            "trust_points": dict(existing).get("trust_points", 0)
                        }
                    },
                    "user_id": existing["id"],
                    "name": existing["name"],
                    "mobile": existing["mobile"],
                    "role": existing["role"]
                })

            return jsonify({
                "status": "error",
                "message": "Incorrect password for this mobile",
                "success": False
            }), 400


        # ---------------- CREATE USER ----------------
        cursor = db.execute(
            "INSERT INTO users (name, mobile, password, role) VALUES (?, ?, ?, ?)",
            (name, mobile, hash_password(password), "user")
        )

        db.commit()

        user_id = cursor.lastrowid

        return jsonify({
            "status": "success",
            "message": "User registered successfully",
            "success": True,
            "data": {
                "user": {
                    "id": user_id,
                    "name": name,
                    "mobile": mobile,
                    "role": "user",
                    "trust_points": 0
                }
            },
            "user_id": user_id,
            "name": name,
            "mobile": mobile,
            "role": "user"
        })

    except Exception as e:

        return jsonify({
            "status": "error",
            "message": "Registration failed",
            "success": False
        }), 400


# ---------------- LOGIN ----------------
@auth_bp.route("/login", methods=["POST"])
def login():

    data = request.get_json(force=True)

    mobile = _normalize_mobile(data.get("mobile"))
    password = data.get("password")

    if not mobile or not password:
        return jsonify({
            "status": "error",
            "message": "Mobile and password required",
            "success": False
        }), 400

    if len(mobile) != 10:
        return jsonify({
            "status": "error",
            "message": "Mobile must be 10 digits",
            "success": False
        }), 400

    db = get_db()

    user = db.execute(
        "SELECT * FROM users WHERE mobile=?",
        (mobile,)
    ).fetchone()

    if user and verify_password(password, user["password"]):

        user_payload = {
            "id": dict(user)["id"],
            "name": dict(user)["name"],
            "mobile": dict(user)["mobile"],
            "role": dict(user)["role"],
            "trust_points": dict(user).get("trust_points", 0)
        }

        return jsonify({
            "status": "success",
            "success": True,
            "data": {"user": user_payload},
            "user_id": user["id"],
            "name": user["name"],
            "mobile": user["mobile"],
            "role": user["role"]
        })

    return jsonify({
        "status": "error",
        "message": "Invalid credentials",
        "success": False
    }), 401


# ---------------- GET USER PROFILE ----------------
@auth_bp.route("/user/<int:user_id>", methods=["GET"])
def get_user(user_id):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    if not user:
        return jsonify({"status": "error", "message": "User not found"}), 404
        
    user_payload = {
        "id": dict(user)["id"],
        "name": dict(user)["name"],
        "mobile": dict(user)["mobile"],
        "role": dict(user)["role"],
        "trust_points": dict(user).get("trust_points", 0)
    }
    return jsonify({"success": True, "user": user_payload})

