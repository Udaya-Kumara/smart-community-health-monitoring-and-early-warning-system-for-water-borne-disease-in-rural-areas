"""Audit Log viewer — Admin only. Read-only trail of who did what, when."""
from flask import Blueprint, render_template, request
from utils.decorators import login_required, role_required
from models.audit_model import get_logs, count_logs, get_distinct_actions
from models.user_model import get_all_users

audit_bp = Blueprint("audit", __name__, url_prefix="/audit")


@audit_bp.route("/")
@login_required
@role_required("Admin")
def list_logs():
    page = request.args.get("page", 1, type=int)
    per_page = 20

    filters = {
        "user_id": request.args.get("user_id", type=int),
        "action": request.args.get("action") or None,
        "date_from": request.args.get("date_from") or None,
        "date_to": request.args.get("date_to") or None,
    }

    total = count_logs(**filters)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, total_pages)
    offset = (page - 1) * per_page

    logs = get_logs(limit=per_page, offset=offset, **filters)

    return render_template(
        "users/audit_log.html",
        logs=logs,
        actions=get_distinct_actions(),
        users=get_all_users(limit=1000, offset=0),
        page=page, total_pages=total_pages, total=total, args=request.args,
    )
