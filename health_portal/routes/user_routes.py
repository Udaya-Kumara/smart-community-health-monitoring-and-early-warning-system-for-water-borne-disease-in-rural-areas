"""
User Management blueprint — Admin only.
Handles: list/search/filter users, create user, edit user, activate/deactivate,
and admin-initiated password reset.
"""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from utils.decorators import login_required, role_required
from utils.security import hash_password
from utils.validators import is_valid_phone
from forms import UserCreateForm, UserEditForm, ResetPasswordForm
from models.user_model import (
    get_all_users, count_users, get_user_by_id, create_user, update_user,
    set_user_active_status, reset_password, get_all_roles, username_or_email_exists,
)
from models.geography_model import get_all_districts, get_all_villages
from models.audit_model import log_action

users_bp = Blueprint("users", __name__, url_prefix="/users")


def _populate_choices(form):
    form.role_id.choices = [(r["role_id"], r["role_name"]) for r in get_all_roles()]
    districts = get_all_districts()
    villages = get_all_villages()
    form.district_id.choices = [(0, "-- None --")] + [(d["district_id"], d["district_name"]) for d in districts]
    form.village_id.choices = [(0, "-- None --")] + [
        (v["village_id"], f"{v['village_name']} ({v['district_name']})") for v in villages
    ]


@users_bp.route("/")
@login_required
@role_required("Admin")
def list_users():
    page = request.args.get("page", 1, type=int)
    per_page = 10
    search = request.args.get("search", "").strip() or None
    role_id = request.args.get("role_id", type=int)

    total = count_users(search=search, role_id=role_id)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, total_pages)
    offset = (page - 1) * per_page

    users = get_all_users(search=search, role_id=role_id, limit=per_page, offset=offset)

    return render_template(
        "users/list.html",
        users=users, roles=get_all_roles(),
        page=page, total_pages=total_pages, total=total, args=request.args,
    )


@users_bp.route("/add", methods=["GET", "POST"])
@login_required
@role_required("Admin")
def add_user():
    form = UserCreateForm()
    _populate_choices(form)

    if form.validate_on_submit():
        username = form.username.data.strip()
        email = form.email.data.strip()
        phone = (form.phone.data or "").strip()

        if username_or_email_exists(username, email):
            flash("A user with that username or email already exists.", "danger")
        elif phone and not is_valid_phone(phone):
            flash("Please enter a valid 10-digit Indian mobile number.", "danger")
        else:
            district_id = form.district_id.data or None
            village_id = form.village_id.data or None
            user_id = create_user(
                full_name=form.full_name.data.strip(),
                username=username,
                email=email,
                password_hash=hash_password(form.password.data),
                role_id=form.role_id.data,
                district_id=district_id,
                village_id=village_id,
                phone=phone or None,
            )
            log_action(session["user_id"], "CREATE_USER", "users", user_id,
                       f"Created user '{username}'", request.remote_addr)
            flash(f"User '{username}' created successfully.", "success")
            return redirect(url_for("users.list_users"))

    return render_template("users/form.html", form=form, mode="add")


@users_bp.route("/edit/<int:user_id>", methods=["GET", "POST"])
@login_required
@role_required("Admin")
def edit_user(user_id):
    user = get_user_by_id(user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("users.list_users"))

    form = UserEditForm()
    _populate_choices(form)

    if request.method == "GET":
        form.full_name.data = user["full_name"]
        form.email.data = user["email"]
        form.role_id.data = user["role_id"]
        form.district_id.data = user["district_id"] or 0
        form.village_id.data = user["village_id"] or 0
        form.phone.data = user["phone"]

    if form.validate_on_submit():
        email = form.email.data.strip()
        if username_or_email_exists(user["username"], email, exclude_user_id=user_id):
            flash("Another user already uses that email.", "danger")
        else:
            update_user(
                user_id=user_id,
                full_name=form.full_name.data.strip(),
                email=email,
                role_id=form.role_id.data,
                district_id=form.district_id.data or None,
                village_id=form.village_id.data or None,
                phone=(form.phone.data or "").strip() or None,
            )
            log_action(session["user_id"], "UPDATE_USER", "users", user_id,
                       f"Updated user '{user['username']}'", request.remote_addr)
            flash("User updated successfully.", "success")
            return redirect(url_for("users.list_users"))

    return render_template("users/form.html", form=form, mode="edit", user=user)


@users_bp.route("/toggle-active/<int:user_id>", methods=["POST"])
@login_required
@role_required("Admin")
def toggle_active(user_id):
    user = get_user_by_id(user_id)
    if not user:
        flash("User not found.", "danger")
    elif user_id == session["user_id"]:
        flash("You cannot deactivate your own account.", "warning")
    else:
        new_status = 0 if user["is_active"] else 1
        set_user_active_status(user_id, new_status)
        action = "ACTIVATE_USER" if new_status else "DEACTIVATE_USER"
        log_action(session["user_id"], action, "users", user_id,
                   f"{'Activated' if new_status else 'Deactivated'} user '{user['username']}'", request.remote_addr)
        flash(f"User {'activated' if new_status else 'deactivated'} successfully.", "success")
    return redirect(url_for("users.list_users"))


@users_bp.route("/reset-password/<int:user_id>", methods=["GET", "POST"])
@login_required
@role_required("Admin")
def reset_password_route(user_id):
    user = get_user_by_id(user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("users.list_users"))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        reset_password(user_id, hash_password(form.new_password.data))
        log_action(session["user_id"], "RESET_PASSWORD", "users", user_id,
                   f"Reset password for user '{user['username']}'", request.remote_addr)
        flash(f"Password reset for '{user['username']}'.", "success")
        return redirect(url_for("users.list_users"))

    return render_template("users/reset_password.html", form=form, user=user)
