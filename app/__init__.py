"""Application factory for the Student Management System."""

import logging
import sys

from flask import Flask, render_template

from .config import load_config
from .extensions import csrf, db, login_manager


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(load_config(test_config))
    _configure_logging(app)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    from . import auth, cli, courses, dashboard, health, students

    for module in (auth, courses, dashboard, health, students):
        app.register_blueprint(module.bp)
    cli.register(app)

    @app.context_processor
    def inject_release():
        return {
            "app_version": app.config["APP_VERSION"],
            "deployed_by": app.config["DEPLOYED_BY"],
        }

    _register_error_pages(app)
    return app


def _configure_logging(app):
    """Log to standard output, where Docker and Azure App Service collect it."""
    if not app.logger.handlers:
        app.logger.addHandler(logging.StreamHandler(sys.stdout))
    app.logger.setLevel(logging.INFO)


def _register_error_pages(app):
    messages = {
        400: ("Bad request", "The form expired or was incomplete. Go back and try again."),
        404: ("Page not found", "That page or record does not exist."),
        500: ("Something went wrong", "The error has been logged. Please try again."),
    }

    def make_handler(code, title, message):
        def handler(_error):
            if code == 500:
                db.session.rollback()
            return render_template("error.html", code=code, title=title, message=message), code

        return handler

    for code, (title, message) in messages.items():
        app.register_error_handler(code, make_handler(code, title, message))
