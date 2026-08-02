"""Authentication routes: login, logout."""
from flask import Blueprint, render_template, redirect, url_for, session, flash, request
from forms import LoginForm
from models.user_model import get_user_by_username, update_last_login
from models.audit_model import log_action, count_recent_failed_logins
from utils.security import verify_password

auth_bp = Blueprint("auth", __name__)

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_WINDOW_MINUTES = 15


@auth_bp.route("/", methods=["GET"])
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        username = form.username.data.strip()

        # Basic brute-force protection: lock out a username after repeated failures
        if count_recent_failed_logins(username, LOCKOUT_WINDOW_MINUTES) >= MAX_FAILED_ATTEMPTS:
            flash(f"Too many failed login attempts. Please try again in {LOCKOUT_WINDOW_MINUTES} minutes.", "danger")
            return render_template("auth/login.html", form=form)

        user = get_user_by_username(username)

        if not user:
            log_action(None, "LOGIN_FAILED", details=f"Failed login for username '{username}'", ip_address=request.remote_addr)
            flash("Invalid username or password.", "danger")
        elif not user["is_active"]:
            flash("Your account has been deactivated. Contact the administrator.", "warning")
        elif not verify_password(form.password.data, user["password_hash"]):
            log_action(user["user_id"], "LOGIN_FAILED", details=f"Failed login for username '{username}'", ip_address=request.remote_addr)
            flash("Invalid username or password.", "danger")
        else:
            # --- Successful login: establish session ---
            session.permanent = True
            session["user_id"] = user["user_id"]
            session["full_name"] = user["full_name"]
            session["username"] = user["username"]
            session["role_name"] = user["role_name"]
            session["district_id"] = user["district_id"]
            session["village_id"] = user["village_id"]

            update_last_login(user["user_id"])
            log_action(user["user_id"], "LOGIN", ip_address=request.remote_addr)

            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
def logout():
    user_id = session.get("user_id")
    if user_id:
        log_action(user_id, "LOGOUT", ip_address=request.remote_addr)
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("auth.login"))
