
"""Dashboard route: main analytics landing page after login."""

import json

from flask import Blueprint, render_template, session

from utils.decorators import login_required, role_required

from models.dashboard_model import (
    get_kpi_summary,
    get_disease_wise_counts,
    get_village_wise_counts,
    get_district_wise_counts,
    get_monthly_trend,
    get_recent_cases,
    get_karnataka_district_coordinates,
)

from services.ai_prediction_service import (
    get_high_risk_village_predictions,
    create_nearby_district_warnings,
    get_district_weekly_predictions,
)


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
@role_required("District Officer", "Health Worker", "Viewer")
def index():

    # -------------------------------------------------
    # Health Worker village restriction
    # -------------------------------------------------

    village_id = None

    if session.get("role_name") == "Health Worker":
        village_id = session.get("village_id")

    # -------------------------------------------------
    # Dashboard data
    # -------------------------------------------------

    kpis = get_kpi_summary(village_id)

    disease_counts = get_disease_wise_counts(village_id)

    village_counts = get_village_wise_counts(
        limit=10,
        village_id=village_id
    )

    district_counts = get_district_wise_counts(village_id)

    monthly_trend = get_monthly_trend(village_id)

    recent_cases = get_recent_cases(
        limit=8,
        village_id=village_id
    )

    # -------------------------------------------------
    # Karnataka district coordinates
    # -------------------------------------------------

    karnataka_districts = get_karnataka_district_coordinates()

    # -------------------------------------------------
    # EXISTING MONTHLY HIGH-RISK ALERTS
    # -------------------------------------------------

    all_high_risk_alerts = (
        get_high_risk_village_predictions()
    )

    # -------------------------------------------------
    # EXISTING NEARBY DISTRICT WARNINGS
    # -------------------------------------------------

    all_nearby_warnings = (
        create_nearby_district_warnings(
            all_high_risk_alerts
        )
    )

    # -------------------------------------------------
    # NEW: RANDOM FOREST NEXT 7-DAY PREDICTIONS
    # -------------------------------------------------

    district_weekly_predictions = (
        get_district_weekly_predictions()
    )

    # Create lookup using district_id
    weekly_prediction_map = {
        item["district_id"]: item
        for item in district_weekly_predictions
    }

    # -------------------------------------------------
    # BUILD EXISTING MONTHLY MAP RISK INFORMATION
    # -------------------------------------------------

    district_risk_map = {}

    # 1. Monthly HIGH-risk districts
    for alert in all_high_risk_alerts:

        district_id = alert["district_id"]

        district_risk_map[district_id] = {
            "risk_level": "HIGH",
            "color": "red",
            "disease_name": alert["disease_name"],
            "monthly_cases": alert["monthly_cases"],
            "village_name": alert["village_name"],
        }

    # 2. Nearby warning districts
    for warning in all_nearby_warnings:

        district_id = warning["nearby_district_id"]

        if district_id not in district_risk_map:

            district_risk_map[district_id] = {
                "risk_level": "WARNING",
                "color": "orange",
                "disease_name": warning["disease_name"],
                "monthly_cases": warning["monthly_cases"],
                "village_name": None,
                "source_district_name": (
                    warning["source_district_name"]
                ),
                "distance_km": warning["distance_km"],
            }

    # -------------------------------------------------
    # ADD MONTHLY RISK + WEEKLY FORECAST TO MAP DISTRICTS
    # -------------------------------------------------

    map_districts = []

    for district in karnataka_districts:

        district_id = district["district_id"]

        risk_info = district_risk_map.get(district_id)

        weekly_info = weekly_prediction_map.get(district_id)

        # ---------------------------------------------
        # Existing monthly risk information
        # ---------------------------------------------

        if risk_info:

            monthly_risk_level = risk_info["risk_level"]
            monthly_color = risk_info["color"]
            disease_name = risk_info["disease_name"]
            monthly_cases = risk_info["monthly_cases"]
            village_name = risk_info.get("village_name")

            source_district_name = risk_info.get(
                "source_district_name"
            )

            distance_km = risk_info.get("distance_km")

        else:

            monthly_risk_level = "LOW"
            monthly_color = "green"
            disease_name = None
            monthly_cases = 0
            village_name = None
            source_district_name = None
            distance_km = None

        # ---------------------------------------------
        # New Random Forest prediction information
        # ---------------------------------------------

        if weekly_info:

            prediction_available = True

            predicted_cases = weekly_info["predicted_cases"]

            historical_average = weekly_info[
                "historical_average"
            ]

            prediction_risk_level = weekly_info[
                "risk_level"
            ]

            successful_predictions = weekly_info[
                "successful_predictions"
            ]

            prediction_details = weekly_info["details"]

        else:

            prediction_available = False

            predicted_cases = None

            historical_average = None

            prediction_risk_level = "INSUFFICIENT DATA"

            successful_predictions = 0

            prediction_details = []

        # ---------------------------------------------
        # Final map district object
        # ---------------------------------------------

        map_district = {

            "district_id": district_id,

            "district_name": district["district_name"],

            "latitude": district["latitude"],

            "longitude": district["longitude"],

            # Existing monthly alert fields
            "risk_level": monthly_risk_level,

            "color": monthly_color,

            "disease_name": disease_name,

            "monthly_cases": monthly_cases,

            "village_name": village_name,

            "source_district_name": source_district_name,

            "distance_km": distance_km,

            # New weekly prediction fields
            "prediction_available": prediction_available,

            "predicted_cases": predicted_cases,

            "historical_average": historical_average,

            "prediction_risk_level": prediction_risk_level,

            "successful_predictions": successful_predictions,

            "prediction_details": prediction_details,

        }

        map_districts.append(map_district)

    # -------------------------------------------------
    # AI ALERTS SHOWN TO DISTRICT OFFICERS
    # -------------------------------------------------

    risk_alerts = []

    nearby_warnings = []

    if session.get("role_name") == "District Officer":

        district_id = session.get("district_id")

        # Own district monthly HIGH-risk alerts
        risk_alerts = (
            get_high_risk_village_predictions(
                district_id=district_id
            )
        )

        # Nearby warnings for logged-in district
        nearby_warnings = [

            warning

            for warning in all_nearby_warnings

            if warning["nearby_district_id"] == district_id

        ]

    # -------------------------------------------------
    # CHART DATA
    # -------------------------------------------------

    chart_data = {

        "disease_labels": [
            d["disease_name"]
            for d in disease_counts
        ],

        "disease_values": [
            d["case_count"]
            for d in disease_counts
        ],

        "village_labels": [
            v["village_name"]
            for v in village_counts
        ],

        "village_values": [
            v["case_count"]
            for v in village_counts
        ],

        "trend_labels": [
            m["month"]
            for m in monthly_trend
        ],

        "trend_values": [
            m["case_count"]
            for m in monthly_trend
        ],

    }

    # -------------------------------------------------
    # RENDER DASHBOARD
    # -------------------------------------------------

    return render_template(

        "dashboard/index.html",

        kpis=kpis,

        district_counts=district_counts,

        recent_cases=recent_cases,

        chart_data=json.dumps(chart_data),

        risk_alerts=risk_alerts,

        nearby_warnings=nearby_warnings,

        karnataka_districts=map_districts,

        # New forecast data
        district_weekly_predictions=district_weekly_predictions,

    )
