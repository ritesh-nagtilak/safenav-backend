from flask import Blueprint, jsonify, request
from models.db import get_db
import hashlib
import sqlite3

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

admin_bp = Blueprint("admin", __name__)

# ---------------- GET ALL USERS ----------------
@admin_bp.route("/admin/users")
def get_all_users():

    db = get_db()

    users = db.execute(
        "SELECT id, name, mobile, role FROM users ORDER BY id DESC"
    ).fetchall()

    users_list = [dict(u) for u in users]

    return jsonify({
        "success": True,
        "users": users_list
    })


# ---------------- CREATE RESPONDER (Admin Only) ----------------
@admin_bp.route("/admin/create_responder", methods=["POST"])
def create_responder():
    data = request.get_json(force=True)
    admin_id = data.get("admin_id")
    name = data.get("name")
    mobile = data.get("mobile")
    password = data.get("password")
    role = data.get("role")

    if not all([admin_id, name, mobile, password, role]):
        return jsonify({"success": False, "error": "All fields required"}), 400

    db = get_db()
    admin = db.execute("SELECT role FROM users WHERE id=?", (admin_id,)).fetchone()
    if not admin or admin["role"] != "admin":
        return jsonify({"success": False, "error": "Unauthorized. Admin privileges required."}), 403
        
    if role not in ["police", "volunteer"]:
        return jsonify({"success": False, "error": "Invalid responder role."}), 400

    try:
        db.execute(
            "INSERT INTO users (name, mobile, password, role) VALUES (?, ?, ?, ?)",
            (name, mobile, hash_password(password), role)
        )
        db.commit()
        return jsonify({"success": True, "message": f"{role.capitalize()} created securely"})
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "error": "Mobile number already registered"}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ---------------- RESET DATABASE ----------------
@admin_bp.route("/admin/reset")
def reset_database():

    db = get_db()

    db.execute("DELETE FROM users WHERE role != 'admin'")
    db.execute("DELETE FROM sos_logs")
    db.execute("DELETE FROM guardians")

    db.commit()

    return jsonify({
        "success": True,
        "message": "Database reset complete"
    })


# ---------------- GET ALL RESPONDERS ----------------
@admin_bp.route("/admin/responders", methods=["GET"])
def get_responders():
    admin_id = request.args.get("admin_id")
    db = get_db()
    admin = db.execute("SELECT role FROM users WHERE id=?", (admin_id,)).fetchone()
    if not admin or admin["role"] != "admin":
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    responders = db.execute(
        "SELECT id, name, mobile, role, trust_points FROM users WHERE role IN ('volunteer', 'police') ORDER BY id DESC"
    ).fetchall()
    return jsonify({"success": True, "responders": [dict(r) for r in responders]})


# ---------------- UPDATE RESPONDER POINTS ----------------
@admin_bp.route("/admin/responder/update_points", methods=["POST"])
def update_responder_points():
    data = request.get_json(force=True)
    admin_id = data.get("admin_id")
    responder_id = data.get("responder_id")
    points = data.get("points")

    if points is None or not responder_id:
        return jsonify({"success": False, "error": "Missing fields"}), 400

    db = get_db()
    admin = db.execute("SELECT role FROM users WHERE id=?", (admin_id,)).fetchone()
    if not admin or admin["role"] != "admin":
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    db.execute("UPDATE users SET trust_points=? WHERE id=?", (points, responder_id))
    db.commit()
    return jsonify({"success": True, "message": "Points updated successfully"})


# ---------------- DELETE RESPONDER ----------------
@admin_bp.route("/admin/responder/delete", methods=["POST"])
def delete_responder():
    data = request.get_json(force=True)
    admin_id = data.get("admin_id")
    responder_id = data.get("responder_id")

    if not responder_id:
        return jsonify({"success": False, "error": "Missing responder_id"}), 400

    db = get_db()
    admin = db.execute("SELECT role FROM users WHERE id=?", (admin_id,)).fetchone()
    if not admin or admin["role"] != "admin":
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    db.execute("DELETE FROM users WHERE id=?", (responder_id,))
    db.commit()
    return jsonify({"success": True, "message": "Responder account deleted"})


# ---------------- GET SOS HISTORY ----------------
@admin_bp.route("/admin/sos_history", methods=["GET"])
def get_sos_history():
    admin_id = request.args.get("admin_id")
    db = get_db()
    admin = db.execute("SELECT role FROM users WHERE id=?", (admin_id,)).fetchone()
    if not admin or admin["role"] != "admin":
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    logs = db.execute(
        """
        SELECT s.id, s.user_name, s.user_mobile, s.latitude, s.longitude, s.timestamp, s.status, u.name as resolver_name
        FROM sos_logs s
        LEFT JOIN users u ON s.resolved_by = u.id
        ORDER BY s.timestamp DESC
        LIMIT 30
        """
    ).fetchall()
    return jsonify({"success": True, "history": [dict(l) for l in logs]})


# ---------------- FORCE CANCEL SOS ----------------
@admin_bp.route("/admin/sos/force_cancel", methods=["POST"])
def force_cancel_sos():
    data = request.get_json(force=True)
    admin_id = data.get("admin_id")
    sos_id = data.get("sos_id")

    if not sos_id:
        return jsonify({"success": False, "error": "Missing sos_id"}), 400

    db = get_db()
    admin = db.execute("SELECT role FROM users WHERE id=?", (admin_id,)).fetchone()
    if not admin or admin["role"] != "admin":
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    db.execute("UPDATE sos_logs SET status='cancelled' WHERE id=?", (sos_id,))
    db.commit()
    return jsonify({"success": True, "message": "Emergency session force cancelled"})