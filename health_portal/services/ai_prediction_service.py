"""
AI Disease Prediction Service

This module:

1. Reads historical disease cases from MySQL.
2. Groups cases by week for ML prediction.
3. Builds features from historical case counts.
4. Trains a Random Forest regression model.
5. Predicts expected cases for the next 7 days.
6. Detects HIGH-RISK village + disease combinations
   when the current month's cases exceed 20.
7. Finds nearby districts using latitude/longitude.
8. Generates nearby-district warnings when a district
   has a HIGH-RISK disease situation.
"""

from pathlib import Path
from math import radians, sin, cos, sqrt, atan2

import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from database.db import execute_query


# ------------------------------------------------------------
# MODEL CONFIGURATION
# ------------------------------------------------------------

MODEL_DIR = Path(__file__).resolve().parent.parent / "ml_models"
MODEL_DIR.mkdir(exist_ok=True)


# ------------------------------------------------------------
# NEARBY DISTRICT CONFIGURATION
# ------------------------------------------------------------

# Maximum geographic distance considered "nearby".
# 150 km is used as the initial project threshold.
NEARBY_DISTANCE_KM = 150

# Maximum number of nearby districts shown for one alert.
MAX_NEARBY_DISTRICTS = 3


# ------------------------------------------------------------
# 1. GET HISTORICAL CASE DATA
# ------------------------------------------------------------

def get_historical_cases(village_id, disease_id):
    """
    Get historical disease records for one village and disease.
    """

    query = """
        SELECT case_date
        FROM disease_records
        WHERE village_id = %s
          AND disease_id = %s
        ORDER BY case_date
    """

    return execute_query(
        query,
        (village_id, disease_id),
        fetch_all=True
    )


# ------------------------------------------------------------
# 2. PREPARE WEEKLY DATA
# ------------------------------------------------------------

def prepare_weekly_data(rows):
    """
    Convert individual disease records into weekly case counts.

    This is used by the Random Forest prediction model.
    """

    if not rows:
        return pd.DataFrame()

    dates = [row["case_date"] for row in rows]

    df = pd.DataFrame({
        "case_date": pd.to_datetime(dates)
    })

    weekly = (
        df.set_index("case_date")
          .resample("7D")
          .size()
          .reset_index(name="cases")
    )

    return weekly


# ------------------------------------------------------------
# 3. CREATE ML FEATURES
# ------------------------------------------------------------

def create_features(weekly):
    """
    Create historical features for the Random Forest model.
    """

    if len(weekly) < 4:
        return pd.DataFrame()

    data = weekly.copy()

    data["previous_week"] = data["cases"].shift(1)

    data["previous_2_weeks"] = (
        data["cases"].shift(2)
    )

    data["previous_3_weeks"] = (
        data["cases"].shift(3)
    )

    data["moving_average"] = (
        data["cases"]
        .shift(1)
        .rolling(window=3)
        .mean()
    )

    data = data.dropna().reset_index(drop=True)

    return data


# ------------------------------------------------------------
# 4. TRAIN MODEL
# ------------------------------------------------------------

def train_prediction_model(feature_data):
    """
    Train a Random Forest regression model.
    """

    features = [
        "previous_week",
        "previous_2_weeks",
        "previous_3_weeks",
        "moving_average",
    ]

    X = feature_data[features]

    y = feature_data["cases"]

    model = RandomForestRegressor(
        n_estimators=100,
        random_state=42
    )

    model.fit(X, y)

    return model


# ------------------------------------------------------------
# 5. PREDICT NEXT 7 DAYS
# ------------------------------------------------------------

def predict_next_7_days(village_id, disease_id):
    """
    Predict the number of cases expected during the next 7 days.

    This remains the ML prediction component.

    It is NOT used to determine the monthly HIGH-RISK alert.
    """

    rows = get_historical_cases(
        village_id,
        disease_id
    )

    weekly = prepare_weekly_data(rows)

    if len(weekly) < 4:

        return {
            "success": False,
            "message": "Not enough historical data for prediction."
        }

    feature_data = create_features(weekly)

    if feature_data.empty:

        return {
            "success": False,
            "message": "Not enough data to create ML features."
        }

    model = train_prediction_model(feature_data)

    latest = feature_data.iloc[-1]

    input_data = pd.DataFrame([{

        "previous_week":
            latest["cases"],

        "previous_2_weeks":
            latest["previous_week"],

        "previous_3_weeks":
            latest["previous_2_weeks"],

        "moving_average":
            latest["moving_average"],

    }])

    prediction = model.predict(input_data)[0]

    prediction = max(
        0,
        round(float(prediction))
    )

    historical_average = weekly["cases"].mean()

    return {
        "success": True,

        "predicted_cases":
            prediction,

        "historical_cases":
            int(weekly["cases"].sum()),

        "historical_average":
            round(
                float(historical_average),
                2
            ),

        "weeks_available":
            len(weekly)
    }


# ------------------------------------------------------------
# 6. GET CURRENT MONTH CASE COUNT
# ------------------------------------------------------------

def get_current_month_cases(village_id, disease_id):
    """
    Count cases reported during the current calendar month
    for one village and one disease.

    Example:

        August 2026
        Huligi + Malnutrition
        21 cases

    Result:

        21
    """

    query = """
        SELECT COUNT(*) AS case_count
        FROM disease_records
        WHERE village_id = %s
          AND disease_id = %s
          AND YEAR(case_date) = YEAR(CURDATE())
          AND MONTH(case_date) = MONTH(CURDATE())
    """

    result = execute_query(
        query,
        (village_id, disease_id),
        fetch_one=True
    )

    if not result:
        return 0

    return int(result["case_count"])


# ------------------------------------------------------------
# 7. CALCULATE MONTHLY RISK
# ------------------------------------------------------------

def calculate_monthly_risk(monthly_cases):
    """
    Determine risk based on the number of cases
    reported during the current calendar month.

    More than 20 cases = HIGH risk.
    20 or fewer cases = LOW / no alert.
    """

    if monthly_cases > 20:
        return "HIGH"

    return "LOW"


# ------------------------------------------------------------
# 8. GET ALL DISTRICTS WITH COORDINATES
# ------------------------------------------------------------

def get_all_district_coordinates():
    """
    Get all districts and their geographic coordinates.

    Latitude and longitude were added to the districts table
    so nearby districts can be calculated dynamically.
    """

    query = """
        SELECT
            district_id,
            district_name,
            latitude,
            longitude
        FROM districts
        WHERE latitude IS NOT NULL
          AND longitude IS NOT NULL
    """

    return execute_query(
        query,
        fetch_all=True
    )


# ------------------------------------------------------------
# 9. CALCULATE DISTANCE BETWEEN TWO DISTRICTS
# ------------------------------------------------------------

def calculate_distance_km(
    latitude1,
    longitude1,
    latitude2,
    longitude2
):
    """
    Calculate approximate geographic distance between
    two latitude/longitude points using the Haversine formula.

    Result is returned in kilometres.
    """

    earth_radius_km = 6371.0

    lat1 = radians(float(latitude1))
    lon1 = radians(float(longitude1))

    lat2 = radians(float(latitude2))
    lon2 = radians(float(longitude2))

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        sin(delta_lat / 2) ** 2
        +
        cos(lat1)
        * cos(lat2)
        * sin(delta_lon / 2) ** 2
    )

    c = 2 * atan2(
        sqrt(a),
        sqrt(1 - a)
    )

    return earth_radius_km * c


# ------------------------------------------------------------
# 10. FIND NEARBY DISTRICTS
# ------------------------------------------------------------

def get_nearby_districts(
    district_id,
    max_distance_km=NEARBY_DISTANCE_KM,
    max_results=MAX_NEARBY_DISTRICTS
):
    """
    Find the nearest districts to the given district.

    The current district itself is excluded.

    Districts are sorted by geographic distance.
    """

    districts = get_all_district_coordinates()

    source_district = None

    # --------------------------------------------------------
    # Find source district
    # --------------------------------------------------------

    for district in districts:

        if district["district_id"] == district_id:

            source_district = district

            break

    if not source_district:

        return []

    # --------------------------------------------------------
    # Calculate distance to every other district
    # --------------------------------------------------------

    nearby = []

    for district in districts:

        if district["district_id"] == district_id:
            continue

        distance = calculate_distance_km(
            source_district["latitude"],
            source_district["longitude"],
            district["latitude"],
            district["longitude"]
        )

        if distance <= max_distance_km:

            nearby.append({

                "district_id":
                    district["district_id"],

                "district_name":
                    district["district_name"],

                "distance_km":
                    round(distance, 1)
            })

    # --------------------------------------------------------
    # Sort nearest first
    # --------------------------------------------------------

    nearby.sort(
        key=lambda x: x["distance_km"]
    )

    return nearby[:max_results]


# ------------------------------------------------------------
# 11. CREATE NEARBY DISTRICT WARNING
# ------------------------------------------------------------

def create_nearby_district_warnings(high_risk_alerts):
    """
    Create warnings for districts located near a
    HIGH-RISK district.

    Example:

        Koppal → HIGH risk Malnutrition

        Nearby district:
        Vijayanagara

        Warning:
        Koppal has reported a HIGH-RISK level of
        Malnutrition. People from the affected area
        may travel to Vijayanagara for treatment,
        creating a potential risk of disease spread.
        Vijayanagara should be monitored closely.
    """

    nearby_warnings = []

    for alert in high_risk_alerts:

        nearby_districts = get_nearby_districts(
            district_id=alert["district_id"]
        )

        for nearby in nearby_districts:

            warning_message = (
                f"{alert['district_name']} has reported a "
                f"HIGH-RISK level of {alert['disease_name']}. "
                f"People from the affected area may travel to "
                f"{nearby['district_name']} for treatment, "
                f"creating a potential risk of disease spread. "
                f"{nearby['district_name']} should be monitored "
                f"closely."
            )

            nearby_warnings.append({

                "alert_type":
                    "Nearby District Warning",

                "source_district_id":
                    alert["district_id"],

                "source_district_name":
                    alert["district_name"],

                "source_village_id":
                    alert["village_id"],

                "source_village_name":
                    alert["village_name"],

                "disease_id":
                    alert["disease_id"],

                "disease_name":
                    alert["disease_name"],

                "monthly_cases":
                    alert["monthly_cases"],

                "risk_level":
                    "HIGH",

                "nearby_district_id":
                    nearby["district_id"],

                "nearby_district_name":
                    nearby["district_name"],

                "distance_km":
                    nearby["distance_km"],

                "message":
                    warning_message
            })

    return nearby_warnings


# ------------------------------------------------------------
# 12. GET HIGH-RISK VILLAGE PREDICTIONS
# ------------------------------------------------------------

def get_high_risk_village_predictions(district_id=None):
    """
    Generate HIGH-RISK alerts for village + disease
    combinations where the current month's case count
    is greater than 20.

    If district_id is provided, only that district
    is analyzed.

    The alert is based on the current month's actual
    reported cases.

    Random Forest prediction remains available separately
    through predict_next_7_days().
    """

    query = """
        SELECT DISTINCT

            dr.village_id,

            v.village_name,

            dist.district_id,

            dist.district_name,

            dr.disease_id,

            d.disease_name

        FROM disease_records dr

        JOIN villages v
            ON dr.village_id = v.village_id

        JOIN blocks b
            ON v.block_id = b.block_id

        JOIN districts dist
            ON b.district_id = dist.district_id

        JOIN diseases d
            ON dr.disease_id = d.disease_id
    """

    params = []

    # --------------------------------------------------------
    # District Officer filtering
    # --------------------------------------------------------

    if district_id is not None:

        query += """
            WHERE dist.district_id = %s
        """

        params.append(district_id)

    query += """
        ORDER BY
            dist.district_name,
            v.village_name,
            d.disease_name
    """

    combinations = execute_query(
        query,
        tuple(params),
        fetch_all=True
    )

    alerts = []

    # --------------------------------------------------------
    # Check every village + disease combination
    # --------------------------------------------------------

    for item in combinations:

        monthly_cases = get_current_month_cases(
            village_id=item["village_id"],
            disease_id=item["disease_id"]
        )

        risk_level = calculate_monthly_risk(
            monthly_cases
        )

        # ----------------------------------------------------
        # Only HIGH-RISK combinations are returned
        # ----------------------------------------------------

        if risk_level == "HIGH":

            alerts.append({

                "alert_type":
                    "High Risk Village Alert",

                "district_id":
                    item["district_id"],

                "district_name":
                    item["district_name"],

                "village_id":
                    item["village_id"],

                "village_name":
                    item["village_name"],

                "disease_id":
                    item["disease_id"],

                "disease_name":
                    item["disease_name"],

                "monthly_cases":
                    monthly_cases,

                "risk_level":
                    risk_level,
            })

    return alerts



def get_district_weekly_predictions():
    """
    Generate next-7-day Random Forest predictions for all
    village + disease combinations and aggregate by district.

    Risk thresholds are demonstration classifications,
    not medically validated outbreak thresholds.
    """

    query = """
        SELECT DISTINCT
            dr.village_id,
            v.village_name,
            dist.district_id,
            dist.district_name,
            dr.disease_id,
            d.disease_name
        FROM disease_records dr
        JOIN villages v
            ON dr.village_id = v.village_id
        JOIN blocks b
            ON v.block_id = b.block_id
        JOIN districts dist
            ON b.district_id = dist.district_id
        JOIN diseases d
            ON dr.disease_id = d.disease_id
        ORDER BY dist.district_name, v.village_name
    """

    combinations = execute_query(
        query,
        fetch_all=True
    )

    district_predictions = {}

    for item in combinations:

        result = predict_next_7_days(
            village_id=item["village_id"],
            disease_id=item["disease_id"]
        )

        # Skip combinations without enough historical data
        if not result or not result.get("success"):
            continue

        district_id = item["district_id"]

        if district_id not in district_predictions:
            district_predictions[district_id] = {
                "district_id": district_id,
                "district_name": item["district_name"],
                "predicted_cases": 0,
                "historical_average": 0.0,
                "successful_predictions": 0,
                "details": []
            }

        district = district_predictions[district_id]

        district["predicted_cases"] += result["predicted_cases"]
        district["historical_average"] += result["historical_average"]
        district["successful_predictions"] += 1

        district["details"].append({
            "village_name": item["village_name"],
            "disease_name": item["disease_name"],
            "predicted_cases": result["predicted_cases"],
            "historical_average": result["historical_average"],
            "weeks_available": result["weeks_available"]
        })

    # Assign district-level demonstration risk
    for district in district_predictions.values():

        predicted = district["predicted_cases"]
        baseline = district["historical_average"]

        if baseline <= 0:
            if predicted > 0:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"

        else:
            ratio = predicted / baseline

            if ratio > 2.0:
                risk_level = "CRITICAL"
            elif ratio > 1.5:
                risk_level = "HIGH"
            elif ratio > 1.0:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"

        district["historical_average"] = round(
            baseline, 2
        )

        district["risk_level"] = risk_level

    return list(district_predictions.values())



# ------------------------------------------------------------
# 13. GET ALL AI ALERTS
# ------------------------------------------------------------

def get_ai_alerts(district_id=None):
    """
    Get both:

    1. HIGH-RISK village alerts
    2. Nearby-district warnings

    Returns them separately so the dashboard can display
    the two alert types differently.
    """

    high_risk_alerts = get_high_risk_village_predictions(
        district_id=district_id
    )

    nearby_warnings = create_nearby_district_warnings(
        high_risk_alerts
    )

    return {
        "high_risk_alerts":
            high_risk_alerts,

        "nearby_warnings":
            nearby_warnings
    }


# ------------------------------------------------------------
# 14. TEST AI SERVICE DIRECTLY
# ------------------------------------------------------------

if __name__ == "__main__":

    from app import create_app

    app = create_app()

    with app.app_context():

        result = get_ai_alerts()

        high_risk_alerts = result["high_risk_alerts"]

        nearby_warnings = result["nearby_warnings"]

        # ----------------------------------------------------
        # HIGH-RISK ALERTS
        # ----------------------------------------------------

        print("\n")
        print("HIGH RISK VILLAGE ALERTS")
        print("========================")

        if not high_risk_alerts:

            print(
                "No HIGH risk villages found."
            )

        else:

            for alert in high_risk_alerts:

                print(
                    f"{alert['district_name']} | "
                    f"{alert['village_name']} | "
                    f"{alert['disease_name']} | "
                    f"Monthly Cases: "
                    f"{alert['monthly_cases']} | "
                    f"Risk: "
                    f"{alert['risk_level']}"
                )

        # ----------------------------------------------------
        # NEARBY DISTRICT WARNINGS
        # ----------------------------------------------------

        print("\n")
        print("NEARBY DISTRICT WARNINGS")
        print("========================")

        if not nearby_warnings:

            print(
                "No nearby district warnings found."
            )

        else:

            for warning in nearby_warnings:

                print(
                    f"{warning['source_district_name']} → "
                    f"{warning['nearby_district_name']} | "
                    f"{warning['disease_name']} | "
                    f"{warning['distance_km']} km"
                )

                print(
                    warning["message"]
                )

                print()