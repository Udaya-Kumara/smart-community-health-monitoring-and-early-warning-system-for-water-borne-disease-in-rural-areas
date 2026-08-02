"""
Disease Records routes.
Role scoping:
  - Health Worker: sees & adds records only for their own assigned village
  - District Officer: sees records for their own district, can verify them
  - Admin: full access, including delete
  - Viewer: read-only, sees everything
"""
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, send_file
from mysql.connector import Error as DBError
from utils.decorators import login_required, role_required
from forms import DiseaseRecordForm
from models.record_model import (
    get_records, count_records, get_record_by_id, create_record,
    update_record, delete_record, verify_record,
)
from models.disease_model import get_all_diseases
from models.geography_model import get_all_villages, get_villages_by_district
from models.audit_model import log_action
from services.export_service import build_pdf, build_excel

records_bp = Blueprint("records", __name__, url_prefix="/records")


def _scoped_filters(base_filters):
    """Apply role-based visibility scoping on top of the user's chosen filters."""
    role = session.get("role_name")
    if role == "Health Worker" and session.get("village_id"):
        base_filters["village_id"] = session["village_id"]
    elif role == "District Officer" and session.get("district_id"):
        base_filters["district_id"] = session["district_id"]
    return base_filters


def _filters_from_request():
    filters = {
        "search": request.args.get("search", "").strip() or None,
        "disease_id": request.args.get("disease_id", type=int),
        "village_id": request.args.get("village_id", type=int),
        "district_id": None,
        "status": request.args.get("status") or None,
        "date_from": request.args.get("date_from") or None,
        "date_to": request.args.get("date_to") or None,
    }
    return _scoped_filters(filters)


@records_bp.route("/")
@login_required
def list_records():
    page = request.args.get("page", 1, type=int)
    per_page = 10

    filters = _filters_from_request()

    total = count_records(filters)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, total_pages)
    offset = (page - 1) * per_page

    records = get_records(filters, limit=per_page, offset=offset)

    # Query params without 'page', so pagination links can safely add their own page number
    args_no_page = {k: v for k, v in request.args.items() if k != "page"}

    return render_template(
        "records/list.html",
        records=records,
        diseases=get_all_diseases(),
        villages=get_all_villages(),
        page=page,
        total_pages=total_pages,
        total=total,
        args=request.args,
        args_no_page=args_no_page,
    )


@records_bp.route("/add", methods=["GET", "POST"])
@login_required
@role_required("Admin", "District Officer", "Health Worker")
def add_record():
    form = DiseaseRecordForm()
    form.disease_id.choices = [(d["disease_id"], d["disease_name"]) for d in get_all_diseases()]

    villages = get_all_villages()
    # Health Workers can only log cases for their own assigned village
    if session.get("role_name") == "Health Worker" and session.get("village_id"):
        villages = [v for v in villages if v["village_id"] == session["village_id"]]
    form.village_id.choices = [(v["village_id"], f"{v['village_name']} ({v['district_name']})") for v in villages]

    if form.validate_on_submit():
        try:
            case_date = datetime.strptime(form.case_date.data, "%Y-%m-%d").date()
        except ValueError:
            flash("Please enter a valid date (YYYY-MM-DD).", "danger")
            return render_template("records/form.html", form=form, mode="add")

        if case_date > datetime.now().date():
            flash("Case date cannot be in the future.", "danger")
            return render_template("records/form.html", form=form, mode="add")

        try:
            record_id = create_record(
                disease_id=form.disease_id.data,
                village_id=form.village_id.data,
                reported_by=session["user_id"],
                patient_name=form.patient_name.data.strip(),
                patient_age=form.patient_age.data,
                patient_gender=form.patient_gender.data,
                case_status=form.case_status.data,
                case_date=case_date,
                remarks=(form.remarks.data or "").strip(),
            )
        except DBError:
            flash("Could not save this case record — please check the values and try again.", "danger")
            return render_template("records/form.html", form=form, mode="add")

        log_action(session["user_id"], "CREATE_RECORD", "disease_records", record_id,
                   f"Reported case for {form.patient_name.data.strip()}", request.remote_addr)
        flash("Case record added successfully.", "success")
        return redirect(url_for("records.list_records"))

    return render_template("records/form.html", form=form, mode="add")


@records_bp.route("/edit/<int:record_id>", methods=["GET", "POST"])
@login_required
@role_required("Admin", "District Officer")
def edit_record(record_id):
    record = get_record_by_id(record_id)
    if not record:
        flash("Record not found.", "danger")
        return redirect(url_for("records.list_records"))

    form = DiseaseRecordForm()
    form.disease_id.choices = [(d["disease_id"], d["disease_name"]) for d in get_all_diseases()]
    villages = get_all_villages()
    form.village_id.choices = [(v["village_id"], f"{v['village_name']} ({v['district_name']})") for v in villages]

    if request.method == "GET":
        form.disease_id.data = record["disease_id"]
        form.village_id.data = record["village_id"]
        form.patient_name.data = record["patient_name"]
        form.patient_age.data = record["patient_age"]
        form.patient_gender.data = record["patient_gender"]
        form.case_status.data = record["case_status"]
        form.case_date.data = str(record["case_date"])
        form.remarks.data = record["remarks"]

    if form.validate_on_submit():
        try:
            case_date = datetime.strptime(form.case_date.data, "%Y-%m-%d").date()
        except ValueError:
            flash("Please enter a valid date (YYYY-MM-DD).", "danger")
            return render_template("records/form.html", form=form, mode="edit", record=record)

        if case_date > datetime.now().date():
            flash("Case date cannot be in the future.", "danger")
            return render_template("records/form.html", form=form, mode="edit", record=record)

        try:
            update_record(
                record_id=record_id,
                disease_id=form.disease_id.data,
                village_id=form.village_id.data,
                patient_name=form.patient_name.data.strip(),
                patient_age=form.patient_age.data,
                patient_gender=form.patient_gender.data,
                case_status=form.case_status.data,
                case_date=case_date,
                remarks=(form.remarks.data or "").strip(),
            )
        except DBError:
            flash("Could not save changes — please check the values and try again.", "danger")
            return render_template("records/form.html", form=form, mode="edit", record=record)

        log_action(session["user_id"], "UPDATE_RECORD", "disease_records", record_id,
                   f"Updated case for {form.patient_name.data.strip()}", request.remote_addr)
        flash("Case record updated successfully.", "success")
        return redirect(url_for("records.list_records"))

    return render_template("records/form.html", form=form, mode="edit", record=record)


@records_bp.route("/delete/<int:record_id>", methods=["POST"])
@login_required
@role_required("Admin")
def delete_record_route(record_id):
    record = get_record_by_id(record_id)
    if not record:
        flash("Record not found.", "danger")
    else:
        delete_record(record_id)
        log_action(session["user_id"], "DELETE_RECORD", "disease_records", record_id,
                   f"Deleted case for {record['patient_name']}", request.remote_addr)
        flash("Case record deleted.", "info")
    return redirect(url_for("records.list_records"))


@records_bp.route("/verify/<int:record_id>", methods=["POST"])
@login_required
@role_required("Admin", "District Officer")
def verify_record_route(record_id):
    record = get_record_by_id(record_id)
    if not record:
        flash("Record not found.", "danger")
    else:
        verify_record(record_id, session["user_id"])
        log_action(session["user_id"], "VERIFY_RECORD", "disease_records", record_id,
                   f"Verified case for {record['patient_name']}", request.remote_addr)
        flash("Case record verified.", "success")
    return redirect(url_for("records.list_records"))


@records_bp.route("/export/excel")
@login_required
def export_excel():
    filters = _filters_from_request()
    records = get_records(filters, limit=100000, offset=0)

    headers = ["Patient", "Age", "Gender", "Disease", "Village", "District", "Status", "Case Date", "Reported By", "Verified By"]
    rows = [
        [r["patient_name"], r["patient_age"], r["patient_gender"], r["disease_name"],
         r["village_name"], r["district_name"], r["case_status"], str(r["case_date"]),
         r["reported_by_name"], r["verified_by_name"] or "Pending"]
        for r in records
    ]
    buffer = build_excel("Disease Case Records", headers, rows, sheet_name="Disease Records")
    log_action(session["user_id"], "EXPORT_EXCEL", "disease_records", None,
               f"Exported {len(rows)} records to Excel", request.remote_addr)
    return send_file(
        buffer, as_attachment=True,
        download_name=f"disease_records_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@records_bp.route("/export/pdf")
@login_required
def export_pdf():
    filters = _filters_from_request()
    records = get_records(filters, limit=100000, offset=0)

    headers = ["Patient", "Age/Gender", "Disease", "Village", "District", "Status", "Case Date", "Reported By"]
    rows = [
        [r["patient_name"], f"{r['patient_age']}/{r['patient_gender']}", r["disease_name"],
         r["village_name"], r["district_name"], r["case_status"], str(r["case_date"]), r["reported_by_name"]]
        for r in records
    ]
    buffer = build_pdf("Disease Case Records", "Case Records Report", headers, rows)
    log_action(session["user_id"], "EXPORT_PDF", "disease_records", None,
               f"Exported {len(rows)} records to PDF", request.remote_addr)
    return send_file(
        buffer, as_attachment=True,
        download_name=f"disease_records_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
        mimetype="application/pdf",
    )


@records_bp.route("/villages-by-district/<int:district_id>")
@login_required
def villages_by_district_json(district_id):
    """AJAX endpoint used by the add/edit form's district->village cascading dropdown."""
    villages = get_villages_by_district(district_id)
    return {"villages": [{"id": v["village_id"], "name": v["village_name"]} for v in villages]}
