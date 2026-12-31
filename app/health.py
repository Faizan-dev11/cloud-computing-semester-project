"""Health check used by Docker, both pipelines and Azure availability checks."""

from flask import Blueprint, current_app, jsonify
from sqlalchemy.exc import SQLAlchemyError

from .extensions import db

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    body = {
        "status": "ok",
        "version": current_app.config["APP_VERSION"],
        "deployed_by": current_app.config["DEPLOYED_BY"],
    }
    try:
        db.session.execute(db.text("SELECT 1"))
    except SQLAlchemyError:
        current_app.logger.exception("Health check could not reach the database")
        return jsonify(body | {"status": "database unavailable"}), 503
    return jsonify(body)
