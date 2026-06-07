from flask import Blueprint, request, jsonify

route_bp = Blueprint("route", __name__)

@route_bp.route("/route", methods=["POST", "OPTIONS"])
def get_route():
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200
    data = request.json

    source = data.get("source")
    destination = data.get("destination")

    if not source or not destination:
        return jsonify({"success": False})

    return jsonify({
        "success": True,
        "route": [
            [18.5204, 73.8567],
            [18.5250, 73.8500],
            [18.5310, 73.8440]
        ]
    })