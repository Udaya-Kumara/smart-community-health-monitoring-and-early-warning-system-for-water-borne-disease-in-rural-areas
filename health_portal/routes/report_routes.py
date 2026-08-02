"""
Reports blueprint — three analytical report pages, each filterable
by disease and date range (district report also supports drill-down
into block-level counts).
"""
import json
from datetime import datetime
from flask import Blueprint, render_template, request, session, send_file
from utils.decorators import login_required
from models.report_model import (
    get_village_report, get_district_report, get_block_breakdown,
    get_disease_trends, get_severity_summary,
)
from models.disease_model import get_all_diseases
from models.geography_model import get_all_districts
from models.audit_model import log_action
from services.export_service import build_pdf, build_excel

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _common_filters():
    return {
        "disease_id": request.args.get("disease_id", type=int),
        "date_from": request.args.get("date_from") or None,
        "date_to": request.args.get("date_to") or None,
    }


@reports_bp.route("/village")
@login_required
def village_report():
    filters = _common_filters()
    district_id = request.args.get("district_id", type=int)
    rows = get_village_report(district_id=district_id, **filters)

    totals = {
        "villages": len(rows),
        "total_cases": sum(r["total_cases"] for r in rows),
        "confirmed": sum(r["confirmed"] for r in rows),
        "deceased": sum(r["deceased"] for r in rows),
    }

    return render_template(
        "reports/village.html",
        rows=rows,
        totals=totals,
        diseases=get_all_diseases(),
        districts=get_all_districts(),
        args=request.args,
    )


@reports_bp.route("/village/export/<fmt>")
@login_required
def village_report_export(fmt):
    filters = _common_filters()
    district_id = request.args.get("district_id", type=int)
    rows = get_village_report(district_id=district_id, **filters)

    headers = ["Village", "District", "Population", "Total Cases", "Confirmed", "Recovered", "Deceased", "Cases/1000"]
    data_rows = [
        [r["village_name"], r["district_name"], r["population"], r["total_cases"],
         r["confirmed"], r["recovered"], r["deceased"], r["cases_per_1000"] or 0]
        for r in rows
    ]

    log_action(session["user_id"], f"EXPORT_{fmt.upper()}", "villages", None,
               "Exported village-wise report", request.remote_addr)

    if fmt == "excel":
        buffer = build_excel("Village-wise Disease Statistics", headers, data_rows, sheet_name="Village Report")
        return send_file(buffer, as_attachment=True,
                          download_name=f"village_report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                          mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        buffer = build_pdf("Village-wise Disease Statistics", "Village Report", headers,
                            [[str(v) for v in row] for row in data_rows])
        return send_file(buffer, as_attachment=True,
                          download_name=f"village_report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                          mimetype="application/pdf")


@reports_bp.route("/district")
@login_required
def district_report():
    filters = _common_filters()
    rows = get_district_report(**filters)

    drilldown_district = request.args.get("drilldown", type=int)
    block_rows = get_block_breakdown(drilldown_district, **filters) if drilldown_district else None

    args_no_drilldown = {k: v for k, v in request.args.items() if k != "drilldown"}

    chart_data = {
        "labels": [r["district_name"] for r in rows],
        "values": [r["total_cases"] for r in rows],
    }

    return render_template(
        "reports/district.html",
        rows=rows,
        block_rows=block_rows,
        drilldown_district=drilldown_district,
        diseases=get_all_diseases(),
        args=request.args,
        args_no_drilldown=args_no_drilldown,
        chart_data=json.dumps(chart_data),
    )


@reports_bp.route("/district/export/<fmt>")
@login_required
def district_report_export(fmt):
    filters = _common_filters()
    rows = get_district_report(**filters)

    headers = ["District", "Villages", "Total Cases", "Suspected", "Confirmed", "Recovered", "Deceased"]
    data_rows = [
        [r["district_name"], r["total_villages"], r["total_cases"], r["suspected"],
         r["confirmed"], r["recovered"], r["deceased"]]
        for r in rows
    ]

    log_action(session["user_id"], f"EXPORT_{fmt.upper()}", "districts", None,
               "Exported district-wise report", request.remote_addr)

    if fmt == "excel":
        buffer = build_excel("District-wise Report", headers, data_rows, sheet_name="District Report")
        return send_file(buffer, as_attachment=True,
                          download_name=f"district_report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                          mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        buffer = build_pdf("District-wise Report", "District Report", headers,
                            [[str(v) for v in row] for row in data_rows])
        return send_file(buffer, as_attachment=True,
                          download_name=f"district_report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                          mimetype="application/pdf")


@reports_bp.route("/trends")
@login_required
def disease_trends():
    disease_ids = request.args.getlist("disease_id", type=int) or None
    date_from = request.args.get("date_from") or None
    date_to = request.args.get("date_to") or None

    raw_rows = get_disease_trends(disease_ids=disease_ids, date_from=date_from, date_to=date_to)
    print("RAW ROWS:", raw_rows)
    severity_rows = get_severity_summary()

    # Pivot rows of (month, disease_name, count) into one series per disease
    months = sorted({r["month"] for r in raw_rows})
    diseases_present = sorted({r["disease_name"] for r in raw_rows})
    series = {d: [0] * len(months) for d in diseases_present}
    for r in raw_rows:
        idx = months.index(r["month"])
        series[r["disease_name"]][idx] = r["case_count"]

    # chart_data = {
    #     "months": months,
    #     "series": series,
    #     "severity_labels": [r["severity_level"] for r in severity_rows],
    #     "severity_values": [r["case_count"] for r in severity_rows],
    # }
    # Calculate total cases for each disease
        disease_totals = {}
        for row in raw_rows:
            disease = row["disease_name"]
            disease_totals[disease] = disease_totals.get(disease, 0) + row["case_count"]

        chart_data = {
            "months": months,
            "series": series,

            # NEW
            "disease_labels": list(disease_totals.keys()),
            "disease_values": list(disease_totals.values()),

            "severity_labels": [r["severity_level"] for r in severity_rows],
            "severity_values": [r["case_count"] for r in severity_rows],
        }
        print("CHART DATA:", chart_data)

    return render_template(
        "reports/trends.html",
        diseases=get_all_diseases(),
        args=request.args,
        selected_disease_ids=disease_ids or [],
        chart_data=json.dumps(chart_data),
    )
