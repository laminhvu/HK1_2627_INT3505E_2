from flask import Blueprint, jsonify
from sqlalchemy import text

from ..extensions import db


health_bp = Blueprint("health", __name__)


@health_bp.get("/healthz")
def healthz():
    
    return jsonify({"status": "ok"}), 200


@health_bp.get("/ready")
def ready():
    
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        return jsonify({"status": "unavailable",
                        "detail": "database not reachable"}), 503
    return jsonify({"status": "ready"}), 200