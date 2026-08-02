"""Dashboard route: main analytics landing page after login."""
import json
from flask import Blueprint, render_template
from utils.decorators import login_required
from models.dashboard_model import (
    get_kpi_summary, get_disease_wise_counts, get_village_wise_counts,
    get_district_wise_counts, get_monthly_trend, get_recent_cases,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    kpis = get_kpi_summary()
    disease_counts = get_disease_wise_counts()
    village_counts = get_village_wise_counts()
    district_counts = get_district_wise_counts()
    monthly_trend = get_monthly_trend()
    recent_cases = get_recent_cases()

    # Pre-serialise chart data as JSON for Chart.js in the template
    chart_data = {
        "disease_labels": [d["disease_name"] for d in disease_counts],
        "disease_values": [d["case_count"] for d in disease_counts],
        "village_labels": [v["village_name"] for v in village_counts],
        "village_values": [v["case_count"] for v in village_counts],
        "trend_labels": [m["month"] for m in monthly_trend],
        "trend_values": [m["case_count"] for m in monthly_trend],
    }

    return render_template(
        "dashboard/index.html",
        kpis=kpis,
        district_counts=district_counts,
        recent_cases=recent_cases,
        chart_data=json.dumps(chart_data),
    )
