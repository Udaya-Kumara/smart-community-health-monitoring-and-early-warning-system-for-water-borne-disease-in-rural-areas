"""
Route-protection decorators: login_required and role_required.
Keeps auth logic out of every individual route (DRY).
"""
from functools import wraps
from flask import session, redirect, url_for, flash, abort


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)
    return wrapped


def role_required(*allowed_roles):
    """
    Usage: @role_required("Admin", "District Officer")
    Must be stacked BELOW @login_required.
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if session.get("role_name") not in allowed_roles:
                flash("You do not have permission to access that page.", "danger")
                return abort(403)
            return view_func(*args, **kwargs)
        return wrapped
    return decorator
