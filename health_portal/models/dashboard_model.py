"""
Dashboard model — aggregate/analytics queries powering the dashboard
KPI cards and Chart.js visualisations.
"""
from database.db import execute_query


def get_kpi_summary():
    """Top-level counts for the dashboard cards."""
    total_cases = execute_query("SELECT COUNT(*) AS c FROM disease_records", fetch_one=True)["c"]
    confirmed = execute_query(
        "SELECT COUNT(*) AS c FROM disease_records WHERE case_status = 'Confirmed'", fetch_one=True
    )["c"]
    recovered = execute_query(
        "SELECT COUNT(*) AS c FROM disease_records WHERE case_status = 'Recovered'", fetch_one=True
    )["c"]
    deceased = execute_query(
        "SELECT COUNT(*) AS c FROM disease_records WHERE case_status = 'Deceased'", fetch_one=True
    )["c"]
    villages_affected = execute_query(
        "SELECT COUNT(DISTINCT village_id) AS c FROM disease_records", fetch_one=True
    )["c"]
    active_diseases = execute_query(
        "SELECT COUNT(DISTINCT disease_id) AS c FROM disease_records", fetch_one=True
    )["c"]
    return {
        "total_cases": total_cases,
        "confirmed": confirmed,
        "recovered": recovered,
        "deceased": deceased,
        "villages_affected": villages_affected,
        "active_diseases": active_diseases,
    }


def get_disease_wise_counts():
    """For pie/bar chart: case count grouped by disease."""
    query = """
        SELECT d.disease_name, COUNT(*) AS case_count
        FROM disease_records dr
        JOIN diseases d ON dr.disease_id = d.disease_id
        GROUP BY d.disease_name
        ORDER BY case_count DESC
    """
    return execute_query(query, fetch_all=True)


def get_village_wise_counts(limit=10):
    """For bar chart: top villages by case count."""
    query = """
        SELECT v.village_name, dist.district_name, COUNT(*) AS case_count
        FROM disease_records dr
        JOIN villages v ON dr.village_id = v.village_id
        JOIN blocks b ON v.block_id = b.block_id
        JOIN districts dist ON b.district_id = dist.district_id
        GROUP BY v.village_name, dist.district_name
        ORDER BY case_count DESC
        LIMIT %s
    """
    return execute_query(query, (limit,), fetch_all=True)


def get_district_wise_counts():
    """For district-wise report."""
    query = """
        SELECT dist.district_name, COUNT(*) AS case_count,
               SUM(CASE WHEN dr.case_status = 'Confirmed' THEN 1 ELSE 0 END) AS confirmed,
               SUM(CASE WHEN dr.case_status = 'Recovered' THEN 1 ELSE 0 END) AS recovered,
               SUM(CASE WHEN dr.case_status = 'Deceased' THEN 1 ELSE 0 END) AS deceased
        FROM disease_records dr
        JOIN villages v ON dr.village_id = v.village_id
        JOIN blocks b ON v.block_id = b.block_id
        JOIN districts dist ON b.district_id = dist.district_id
        GROUP BY dist.district_name
        ORDER BY case_count DESC
    """
    return execute_query(query, fetch_all=True)


def get_monthly_trend():
    """For line chart: case counts grouped by month."""
    query = """
        SELECT DATE_FORMAT(case_date, '%Y-%m') AS month, COUNT(*) AS case_count
        FROM disease_records
        GROUP BY month
        ORDER BY month ASC
    """
    return execute_query(query, fetch_all=True)


def get_recent_cases(limit=8):
    query = """
        SELECT dr.record_id, d.disease_name, v.village_name, dr.patient_name,
               dr.case_status, dr.case_date
        FROM disease_records dr
        JOIN diseases d ON dr.disease_id = d.disease_id
        JOIN villages v ON dr.village_id = v.village_id
        ORDER BY dr.created_at DESC
        LIMIT %s
    """
    return execute_query(query, (limit,), fetch_all=True)
