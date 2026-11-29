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

    karnataka_districts = (
        get_karnataka_district_coordinates()
    )


    # -------------------------------------------------
    # GET ALL HIGH-RISK AI ALERTS
    #
    # These are used for the Karnataka map.
    #
    # Example:
    #
    # Koppal
    # Huligi
    # Malnutrition
    # 21 cases
    # HIGH
    #
    # Therefore:
    #
    # Koppal → RED
    # -------------------------------------------------

    all_high_risk_alerts = (
        get_high_risk_village_predictions()
    )


    # -------------------------------------------------
    # CREATE NEARBY DISTRICT WARNINGS
    #
    # Example:
    #
    # Koppal HIGH
    #
    # ↓
    #
    # Vijayanagara → ORANGE
    # Gadag        → ORANGE
    # Ballari      → ORANGE
    # -------------------------------------------------

    all_nearby_warnings = (
        create_nearby_district_warnings(
            all_high_risk_alerts
        )
    )


    # -------------------------------------------------
    # BUILD MAP RISK INFORMATION
    #
    # Default:
    #     GREEN
    #
    # HIGH-RISK district:
    #     RED
    #
    # Nearby warning district:
    #     ORANGE
    #
    # HIGH always takes priority over ORANGE.
    # -------------------------------------------------

    district_risk_map = {}


    # -------------------------------------------------
    # 1. Mark HIGH-RISK districts as RED
    # -------------------------------------------------

    for alert in all_high_risk_alerts:

        district_id = alert["district_id"]

        district_risk_map[district_id] = {

            "risk_level": "HIGH",

            "color": "red",

            "disease_name": alert["disease_name"],

            "monthly_cases": alert["monthly_cases"],

            "village_name": alert["village_name"],

        }


    # -------------------------------------------------
    # 2. Mark nearby warning districts as ORANGE
    #
    # Only if they are not already HIGH-RISK.
    # -------------------------------------------------

    for warning in all_nearby_warnings:

        district_id = (
            warning["nearby_district_id"]
        )


        if district_id not in district_risk_map:

            district_risk_map[district_id] = {

                "risk_level": "WARNING",

                "color": "orange",

                "disease_name": (
                    warning["disease_name"]
                ),

                "monthly_cases": (
                    warning["monthly_cases"]
                ),

                "village_name": None,

                "source_district_name": (
                    warning["source_district_name"]
                ),

                "distance_km": (
                    warning["distance_km"]
                ),

            }


    # -------------------------------------------------
    # 3. Add risk information to every Karnataka
    #    district.
    #
    # Districts without alerts become GREEN.
    # -------------------------------------------------

    map_districts = []


    for district in karnataka_districts:

        district_id = district["district_id"]

        risk_info = district_risk_map.get(
            district_id
        )


        # ---------------------------------------------
        # HIGH or WARNING district
        # ---------------------------------------------

        if risk_info:

            map_district = {

                "district_id": district_id,

                "district_name": (
                    district["district_name"]
                ),

                "latitude": district["latitude"],

                "longitude": district["longitude"],

                "risk_level": (
                    risk_info["risk_level"]
                ),

                "color": (
                    risk_info["color"]
                ),

                "disease_name": (
                    risk_info["disease_name"]
                ),

                "monthly_cases": (
                    risk_info["monthly_cases"]
                ),

                "village_name": (
                    risk_info.get("village_name")
                ),

                "source_district_name": (
                    risk_info.get(
                        "source_district_name"
                    )
                ),

                "distance_km": (
                    risk_info.get("distance_km")
                ),

            }


        # ---------------------------------------------
        # NORMAL district
        # ---------------------------------------------

        else:

            map_district = {

                "district_id": district_id,

                "district_name": (
                    district["district_name"]
                ),

                "latitude": district["latitude"],

                "longitude": district["longitude"],

                "risk_level": "LOW",

                "color": "green",

                "disease_name": None,

                "monthly_cases": 0,

                "village_name": None,

                "source_district_name": None,

                "distance_km": None,

            }


        map_districts.append(
            map_district
        )


    # -------------------------------------------------
    # AI Risk Alerts shown in dashboard
    #
    # Only District Officers see:
    #
    # 1. Their own district HIGH alerts
    # 2. Nearby warnings
    # -------------------------------------------------

    risk_alerts = []

    nearby_warnings = []


    if session.get("role_name") == "District Officer":

        district_id = session.get(
            "district_id"
        )


        # -------------------------------------------------
        # Own district HIGH-RISK alerts
        # -------------------------------------------------

        risk_alerts = (
            get_high_risk_village_predictions(
                district_id=district_id
            )
        )


        # -------------------------------------------------
        # Show only nearby warnings for the
        # logged-in district.
        # -------------------------------------------------

        nearby_warnings = [

            warning

            for warning in all_nearby_warnings

            if warning["nearby_district_id"]
            == district_id

        ]


    # -------------------------------------------------
    # Chart data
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
    # Render dashboard
    # -------------------------------------------------

    return render_template(

        "dashboard/index.html",

        kpis=kpis,

        district_counts=district_counts,

        recent_cases=recent_cases,

        chart_data=json.dumps(
            chart_data
        ),

        risk_alerts=risk_alerts,

        nearby_warnings=nearby_warnings,

        karnataka_districts=map_districts,

    )