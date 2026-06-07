from flask import Blueprint, request, jsonify
from models.db import get_db
import sqlite3

guardians_bp = Blueprint("guardians", __name__)

def _normalize_mobile(mobile: str) -> str:
    digits = "".join(ch for ch in (mobile or "") if ch.isdigit())
    return digits[-10:] if len(digits) >= 10 else digits

@guardians_bp.route("/guardians/add", methods=["POST"])
def add_guardian():
    data = request.get_json(force=True)
    mobile = _normalize_mobile(data.get("mobile"))

    db = get_db()
    
    # Block duplicate guardians
    existing = db.execute(
        "SELECT id FROM guardians WHERE user_id=? AND mobile=?",
        (data["user_id"], mobile)
    ).fetchone()
    
    if existing:
        return jsonify({"status": "already_exists"})

    try:
        db.execute(
            "INSERT INTO guardians (user_id, name, mobile, relation, telegram_chat_id) VALUES (?, ?, ?, ?, ?)",
            (data["user_id"], data["name"], mobile, data.get("relation"), data.get("telegram_chat_id"))
        )
        db.commit()
        return jsonify({"status": "added"})
    except sqlite3.IntegrityError:
        return jsonify({"status": "already_exists"})

@guardians_bp.route("/guardians/<int:user_id>")
def list_guardians(user_id):
    db = get_db()
    guardians = db.execute(
        "SELECT * FROM guardians WHERE user_id=?",
        (user_id,)
    ).fetchall()

    return jsonify([dict(g) for g in guardians])

@guardians_bp.route("/guardians/delete/<int:id>", methods=["DELETE", "OPTIONS"])
def delete_guardian(id):
    if request.method == "OPTIONS":
        return jsonify({}), 200

    db = get_db()
    db.execute("DELETE FROM guardians WHERE id=?", (id,))
    db.commit()

    return jsonify({"status": "deleted"})
