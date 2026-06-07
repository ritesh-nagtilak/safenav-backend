from flask import Blueprint, jsonify
from models.db import get_db

crime_bp = Blueprint("crime", __name__)

@crime_bp.route("/crimes", methods=["GET"])
def get_crimes():
    db = get_db()
    crimes = db.execute("SELECT * FROM crimes").fetchall()
    db.close()

    return jsonify([dict(c) for c in crimes])