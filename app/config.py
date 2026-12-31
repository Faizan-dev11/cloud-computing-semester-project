"""Configuration, read from environment variables so no secret lives in the code."""

import os


def _database_url():
    url = os.environ.get("DATABASE_URL", "sqlite:///students.db")
    # SQLAlchemy needs the driver name; cloud providers usually give a plain URL.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def load_config(overrides=None):
    production = os.environ.get("APP_ENV", "development") == "production"
    config = {
        "SECRET_KEY": os.environ.get("SECRET_KEY"),
        "SQLALCHEMY_DATABASE_URI": _database_url(),
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": production,
        "APP_VERSION": os.environ.get("APP_VERSION", "local"),
        "DEPLOYED_BY": os.environ.get("DEPLOYED_BY", "local"),
    }
    config.update(overrides or {})
    if not config["SECRET_KEY"]:
        if production:
            raise RuntimeError("SECRET_KEY must be set in production.")
        config["SECRET_KEY"] = "development-only"
    return config
