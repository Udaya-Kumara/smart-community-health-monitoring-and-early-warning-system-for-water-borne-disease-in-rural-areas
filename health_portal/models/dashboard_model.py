"""
Dashboard model — aggregate/analytics queries powering the dashboard
KPI cards and Chart.js visualisations.

Role-based scoping:
- Health Worker: only their assigned village
- District Officer: full district data is handled separately
- Admin/Viewer: all data
"""

from database.db import execute_query


def get_kpi_summary(village_id=None):
    """Top-level counts for the dashboard cards."""

    scope = ""
    params = []

    if village_id is not None:
        scope = " WHERE village_id = %s"
        params.append(village_id)

    total_cases = execute_query(
        f"SELECT COUNT(*) AS c FROM disease_records{scope}",
        tuple(params),
        fetch_one=True
    )["c"]

    confirmed = execute_query(
        f"""
        SELECT COUNT(*) AS c
        FROM disease_records
        {scope}
        {"AND" if scope else "WHERE"} case_status = 'Confirmed'
        """,
        tuple(params),
        fetch_one=True
    )["c"]

    recovered = execute_query(
        f"""
        SELECT COUNT(*) AS c
        FROM disease_records
        {scope}
        {"AND" if scope else "WHERE"} case_status = 'Recovered'
        """,
        tuple(params),
        fetch_one=True
    )["c"]

    deceased = execute_query(
        f"""
        SELECT COUNT(*) AS c
        FROM disease_records
        {scope}
        {"AND" if scope else "WHERE"} case_status = 'Deceased'
        """,
        tuple(params),
        fetch_one=True
    )["c"]

    villages_affected = execute_query(
        f"""
        SELECT COUNT(DISTINCT village_id) AS c
        FROM disease_records
        {scope}
        """,
        tuple(params),
        fetch_one=True
    )["c"]

    active_diseases = execute_query(
        f"""
        SELECT COUNT(DISTINCT disease_id) AS c
        FROM disease_records
        {scope}
        """,
        tuple(params),
        fetch_one=True
    )["c"]

    return {
        "total_cases": total_cases,
        "confirmed": confirmed,
        "recovered": recovered,
        "deceased": deceased,
        "villages_affected": villages_affected,
        "active_diseases": active_diseases,
    }


def get_disease_wise_counts(village_id=None):
    """Case count grouped by disease."""

    query = """
        SELECT d.disease_name, COUNT(*) AS case_count
        FROM disease_records dr
        JOIN diseases d ON dr.disease_id = d.disease_id
    """

    params = []

    if village_id is not None:
        query += " WHERE dr.village_id = %s"
        params.append(village_id)

    query += """
        GROUP BY d.disease_name
        ORDER BY case_count DESC
    """

    return execute_query(query, tuple(params), fetch_all=True)


def get_village_wise_counts(limit=10, village_id=None):
    """For bar chart: village case counts."""

    query = """
        SELECT v.village_name, dist.district_name, COUNT(*) AS case_count
        FROM disease_records dr
        JOIN villages v ON dr.village_id = v.village_id
        JOIN blocks b ON v.block_id = b.block_id
        JOIN districts dist ON b.district_id = dist.district_id
    """

    params = []

    if village_id is not None:
        query += " WHERE dr.village_id = %s"
        params.append(village_id)

    query += """
        GROUP BY v.village_name, dist.district_name
        ORDER BY case_count DESC
        LIMIT %s
    """

    params.append(limit)

    return execute_query(query, tuple(params), fetch_all=True)


def get_district_wise_counts(village_id=None):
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
    """

    params = []

    if village_id is not None:
        query += " WHERE dr.village_id = %s"
        params.append(village_id)

    query += """
        GROUP BY dist.district_name
        ORDER BY case_count DESC
    """

    return execute_query(query, tuple(params), fetch_all=True)


def get_monthly_trend(village_id=None):
    """For line chart: case counts grouped by month."""

    query = """
        SELECT DATE_FORMAT(case_date, '%Y-%m') AS month,
               COUNT(*) AS case_count
        FROM disease_records
    """

    params = []

    if village_id is not None:
        query += " WHERE village_id = %s"
        params.append(village_id)

    query += """
        GROUP BY month
        ORDER BY month ASC
    """

    return execute_query(query, tuple(params), fetch_all=True)


def get_recent_cases(limit=8, village_id=None):
    """Recently reported cases."""

    query = """
        SELECT dr.record_id, d.disease_name, v.village_name,
               dr.patient_name, dr.case_status, dr.case_date
        FROM disease_records dr
        JOIN diseases d ON dr.disease_id = d.disease_id
        JOIN villages v ON dr.village_id = v.village_id
    """

    params = []

    if village_id is not None:
        query += " WHERE dr.village_id = %s"
        params.append(village_id)

    query += """
        ORDER BY dr.created_at DESC
        LIMIT %s
    """

    params.append(limit)

    return execute_query(query, tuple(params), fetch_all=True)

def get_karnataka_district_coordinates():
    """Get all Karnataka districts with their map coordinates."""

    query = """
        SELECT
            district_id,
            district_name,
            latitude,
            longitude
        FROM districts
        WHERE state_name = 'Karnataka'
        ORDER BY district_name ASC
    """

    return execute_query(
        query,
        fetch_all=True
    )