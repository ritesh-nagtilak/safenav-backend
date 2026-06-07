from flask import Blueprint, request, jsonify
from models.db import get_db
from datetime import datetime
import requests

sos_bp = Blueprint("sos", __name__)

# === TELEGRAM BOT CONFIGURATION ===
# Replace these with your real bot token and your personal chat ID.
# To get a bot token, message @BotFather on Telegram.
# To get your chat ID, message @userinfobot on Telegram.
# The Telegram Bot Token must remain configured here.
TELEGRAM_BOT_TOKEN = "8374280575:AAH524TEhR6TfmBnLbmQDOLg4FGvXm7sboo"

def send_telegram_alert(message: str, dynamic_chat_ids: list = None):
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("[Telegram] Skipping API call, no token configured.")
        return
        
    if not dynamic_chat_ids:
        print("[Telegram] No guardians with Telegram Chat IDs found for this user.")
        return
        
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    
    for chat_id in dynamic_chat_ids:
        if not chat_id: continue
        payload = {
            "chat_id": chat_id.strip(),
            "text": message,
            "parse_mode": "HTML"
        }
        try:
            res = requests.post(url, json=payload, timeout=5)
            print(f"[Telegram] Sent to {chat_id} -> HTTP {res.status_code}: {res.text}")
        except Exception as e:
            print(f"[Telegram] Failed to send alert to {chat_id}: {e}")

def _normalize_mobile(mobile: str) -> str:
    digits = "".join(ch for ch in (mobile or "") if ch.isdigit())
    return digits[len(digits)-10:] if len(digits) >= 10 else digits


@sos_bp.route("/sos", methods=["POST"])
def sos():
    try:
        data = request.get_json(force=True)

        user_id = data.get("user_id")
        user_name = data.get("user_name", "Unknown")
        user_mobile = data.get("user_mobile")
        lat = data.get("lat")
        lng = data.get("lng")

        if not user_id and user_mobile:
            db = get_db()
            mobile_norm = _normalize_mobile(user_mobile)
            row = db.execute(
                "SELECT id FROM users WHERE mobile=?",
                (mobile_norm,)
            ).fetchone()
            user_id = row["id"] if row else None

        if not user_id or lat is None or lng is None:
            return jsonify({
                "status": "error",
                "message": "Missing SOS data"
            }), 400

        db = get_db()

        db.execute(
            """
            INSERT INTO sos_logs (user_id, user_name, user_mobile, latitude, longitude, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, user_name, user_mobile, lat, lng, datetime.utcnow())
        )
        db.commit()

        # 🔔 Fetch dynamic guardian chat IDs
        guardian_rows = db.execute(
            "SELECT telegram_chat_id FROM guardians WHERE user_id=? AND telegram_chat_id IS NOT NULL AND telegram_chat_id != ''",
            (user_id,)
        ).fetchall()
        dynamic_chat_ids = [row["telegram_chat_id"] for row in guardian_rows]

        # 🔔 Guardian notification simulation hook
        print(f"[SOS] User {user_id} at {lat},{lng}")
        
        # Send actual Telegram Alert
        maps_link = f"https://www.google.com/maps?q={lat},{lng}"
        msg = f"🚨 <b>EMERGENCY ALERT: SafeNav SOS</b> 🚨\n\n"
        msg += f"<b>Victim:</b> {user_name} ({user_mobile})\n"
        msg += f"<b>Location:</b> <a href='{maps_link}'>View Live Location on Map</a>\n\n"
        msg += "<i>Please respond immediately!</i>"

        send_telegram_alert(msg, dynamic_chat_ids)

        return jsonify({
            "status": "SOS_TRIGGERED",
            "message": "Emergency alert sent to guardians",
            "success": True
        })

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "SOS failed",
            "details": str(e)
        }), 500

@sos_bp.route("/sos/active", methods=["GET"])
def active_sos():
    role = (request.args.get("role") or "user").strip().lower()
    mobile = _normalize_mobile(request.args.get("mobile") or "")

    db = get_db()

    if role == "guardian":
        rows = db.execute(
            """
            SELECT s.id as sos_id, s.latitude, s.longitude, s.timestamp, s.status,
                   u.id as user_id, COALESCE(u.name, s.user_name, 'Unknown Victim') as name, u.mobile, COALESCE(u.role, 'user') as role
            FROM sos_logs s
            LEFT JOIN users u ON u.id = s.user_id
            WHERE u.id IN (
                SELECT user_id FROM guardians WHERE mobile = ?
            ) AND s.status = 'active'
            ORDER BY s.timestamp DESC
            LIMIT 50
            """,
            (mobile,)
        ).fetchall()
    elif role == "admin":
        rows = db.execute(
            """
            SELECT s.id as sos_id, s.latitude, s.longitude, s.timestamp, s.status,
                   u.id as user_id, COALESCE(u.name, s.user_name, 'Unknown Victim') as name, u.mobile, COALESCE(u.role, 'user') as role, u.trust_points
            FROM sos_logs s
            LEFT JOIN users u ON u.id = s.user_id
            WHERE s.status IN ('active', 'pending_resolve')
            ORDER BY s.timestamp DESC
            LIMIT 50
            """
        ).fetchall()
    else:
        rows = db.execute(
            """
            SELECT s.id as sos_id, s.latitude, s.longitude, s.timestamp, s.status,
                   u.id as user_id, COALESCE(u.name, s.user_name, 'Unknown Victim') as name, u.mobile, COALESCE(u.role, 'user') as role, u.trust_points
            FROM sos_logs s
            LEFT JOIN users u ON u.id = s.user_id
            WHERE s.status = 'active'
            ORDER BY s.timestamp DESC
            LIMIT 50
            """
        ).fetchall()

    return jsonify([dict(r) for r in rows])

@sos_bp.route("/sos/latest/<int:user_id>", methods=["GET"])
def latest_sos(user_id):
    db = get_db()

    sos = db.execute(
        """
        SELECT s.latitude, s.longitude, s.timestamp, s.status, s.resolved_by, u.name as resolver_name
        FROM sos_logs s
        LEFT JOIN users u ON s.resolved_by = u.id
        WHERE s.user_id=?
        ORDER BY s.timestamp DESC
        LIMIT 1
        """,
        (user_id,)
    ).fetchone()

    if not sos:
        return jsonify({"status": "none"})

    return jsonify({
        "status": sos["status"],
        "lat": sos["latitude"],
        "lng": sos["longitude"],
        "timestamp": sos["timestamp"],
        "resolved_by": sos["resolved_by"],
        "resolver_name": sos["resolver_name"] or "Unknown Responder"
    })

@sos_bp.route("/sos/logs/<int:user_id>", methods=["GET"])
def sos_logs(user_id):
    db = get_db()

    logs = db.execute(
        """
        SELECT latitude, longitude, timestamp
        FROM sos_logs
        WHERE user_id=?
        ORDER BY timestamp DESC
        LIMIT 20
        """,
        (user_id,)
    ).fetchall()

    return jsonify([dict(l) for l in logs])

@sos_bp.route("/sos/resolve", methods=["POST"])
def resolve_sos():
    try:
        data = request.get_json(force=True)
        sos_id = data.get("sos_id")
        volunteer_id = data.get("volunteer_id")

        if not sos_id or not volunteer_id:
            return jsonify({"status": "error", "message": "Missing sos_id or volunteer_id"}), 400

        db = get_db()
        
        # Check authorization / user role
        user = db.execute("SELECT role FROM users WHERE id=?", (volunteer_id,)).fetchone()
        if not user or user["role"] not in ["volunteer", "police"]:
            return jsonify({"status": "error", "message": "Not authorized to resolve"}), 403

        # Mark SOS as pending victim confirmation
        db.execute(
            "UPDATE sos_logs SET status='pending_resolve', resolved_by=? WHERE id=? AND status='active'",
            (volunteer_id, sos_id)
        )
        db.commit()
        
        # Check if the update succeeded
        if db.execute("SELECT changes()").fetchone()[0] > 0:
            return jsonify({"status": "success", "message": "SOS marked pending victim confirmation"})
        
        return jsonify({"status": "error", "message": "SOS already resolved, cancelled or not found"}), 400

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sos_bp.route("/sos/confirm_resolve", methods=["POST"])
def confirm_resolve():
    try:
        data = request.get_json(force=True)
        user_id = data.get("user_id")

        if not user_id:
            return jsonify({"status": "error", "message": "Missing user_id"}), 400

        db = get_db()
        
        sos = db.execute(
            "SELECT id, resolved_by FROM sos_logs WHERE user_id=? AND status='pending_resolve' ORDER BY timestamp DESC LIMIT 1",
            (user_id,)
        ).fetchone()

        if not sos:
            return jsonify({"status": "error", "message": "No pending resolution found for this user"}), 400

        sos_id = sos["id"]
        volunteer_id = sos["resolved_by"]

        db.execute("UPDATE sos_logs SET status='resolved' WHERE id=?", (sos_id,))

        if volunteer_id:
            db.execute(
                "UPDATE users SET trust_points = trust_points + 10 WHERE id=?",
                (volunteer_id,)
            )

        db.commit()
        return jsonify({"success": True, "status": "SOS_RESOLVED"})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sos_bp.route("/sos/reject_resolve", methods=["POST"])
def reject_resolve():
    try:
        data = request.get_json(force=True)
        user_id = data.get("user_id")

        if not user_id:
            return jsonify({"status": "error", "message": "Missing user_id"}), 400

        db = get_db()
        
        sos = db.execute(
            "SELECT id, resolved_by FROM sos_logs WHERE user_id=? AND status='pending_resolve' ORDER BY timestamp DESC LIMIT 1",
            (user_id,)
        ).fetchone()

        if not sos:
            return jsonify({"status": "error", "message": "No pending resolution found for this user"}), 400

        sos_id = sos["id"]
        volunteer_id = sos["resolved_by"]

        # Revert status back to active and clear resolver
        db.execute(
            "UPDATE sos_logs SET status='active', resolved_by=NULL WHERE id=?",
            (sos_id,)
        )

        # Penalize responder (deduct 20 trust points)
        if volunteer_id:
            db.execute(
                "UPDATE users SET trust_points = MAX(0, trust_points - 20) WHERE id=?",
                (volunteer_id,)
            )

        db.commit()
        return jsonify({"success": True, "status": "SOS_REVERTED_ACTIVE"})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sos_bp.route("/sos/guardian_alerts", methods=["GET"])
def guardian_alerts():
    mobile = request.args.get("mobile")
    if not mobile:
        return jsonify([])

    db = get_db()
    query = """
        SELECT s.id as sos_id, s.user_name as name, s.user_mobile as mobile,
               s.latitude, s.longitude, 'user' as role, g.relation 
        FROM sos_logs s
        JOIN guardians g ON s.user_id = g.user_id
        WHERE g.mobile = ? AND s.status = 'active'
    """
    try:
        alerts = db.execute(query, (mobile,)).fetchall()
        return jsonify([dict(a) for a in alerts])
    except Exception as e:
        return jsonify([])

@sos_bp.route("/sos/cancel", methods=["POST", "OPTIONS"])
def cancel_sos():
    try:
        if request.method == "OPTIONS":
            return jsonify({"status": "ok"}), 200
            
        data = request.json or {}
        user_id = data.get("user_id")
        if not user_id:
            return jsonify({"status": "error", "message": "Missing user_id"}), 400

        db = get_db()
        db.execute("UPDATE sos_logs SET status='cancelled' WHERE user_id=? AND status='active'", (user_id,))
        db.commit()
        return jsonify({"success": True, "status": "SOS_CANCELLED"})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": "Backend crash: " + str(e), "trace": traceback.format_exc()}), 500
