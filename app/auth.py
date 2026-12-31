"""Sign in and sign out."""

from urllib.parse import urlsplit

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from .extensions import db
from .forms import LoginForm
from .models import User

bp = Blueprint("auth", __name__)


def _is_local_path(target):
    """Only follow redirects inside this site."""
    if not target or "\\" in target:
        return False
    parts = urlsplit(target)
    return target.startswith("/") and not parts.netloc and not parts.scheme


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(db.select(User).filter_by(username=form.username.data))
        if user and user.check_password(form.password.data):
            login_user(user)
            current_app.logger.info("Sign-in succeeded")
            target = request.args.get("next")
            return redirect(target if _is_local_path(target) else url_for("dashboard.index"))
        current_app.logger.warning("Sign-in failed")
        flash("The username or password is incorrect.", "error")
    return render_template("login.html", form=form)


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("You have signed out.", "success")
    return redirect(url_for("auth.login"))
