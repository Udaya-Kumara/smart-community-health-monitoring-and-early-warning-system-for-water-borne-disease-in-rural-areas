"""
Report model — aggregate queries powering the three report pages:
village-wise statistics, district-wise report, and disease trend analysis.
All queries accept optional filters (disease, district, date range) so the
report pages can be interactively narrowed down.
"""
from database.db import execute_query


def _date_disease_clause(disease_id=None, date_from=None, date_to=None, alias="dr"):
    clauses = []
    params = []
    if disease_id:
        clauses.append(f"{alias}.disease_id = %s")
        params.append(disease_id)
    if date_from:
        clauses.append(f"{alias}.case_date >= %s")
        params.append(date_from)
    if date_to:
        clauses.append(f"{alias}.case_date <= %s")
        params.append(date_to)
    where = (" AND " + " AND ".join(clauses)) if clauses else ""
    return where, params


def get_village_report(district_id=None, disease_id=None, date_from=None, date_to=None):
    """Village-wise case counts, with population for a per-1000 rate."""
    where, params = _date_disease_clause(disease_id, date_from, date_to)
    query = f"""
        SELECT v.village_id, v.village_name, v.population,
               dist.district_name,
               COUNT(dr.record_id) AS total_cases,
               SUM(CASE WHEN dr.case_status = 'Confirmed' THEN 1 ELSE 0 END) AS confirmed,
               SUM(CASE WHEN dr.case_status = 'Recovered' THEN 1 ELSE 0 END) AS recovered,
               SUM(CASE WHEN dr.case_status = 'Deceased' THEN 1 ELSE 0 END) AS deceased,
               ROUND(COUNT(dr.record_id) / NULLIF(v.population, 0) * 1000, 2) AS cases_per_1000
        FROM villages v
        JOIN blocks b ON v.block_id = b.block_id
        JOIN districts dist ON b.district_id = dist.district_id
        LEFT JOIN disease_records dr ON dr.village_id = v.village_id {where}
        WHERE 1=1 {"AND dist.district_id = %s" if district_id else ""}
        GROUP BY v.village_id, v.village_name, v.population, dist.district_name
        ORDER BY total_cases DESC
    """
    # district filter param must come after the LEFT JOIN's params (they're bound in query order)
    final_params = params + ([district_id] if district_id else [])
    return execute_query(query, tuple(final_params), fetch_all=True)


def get_district_report(disease_id=None, date_from=None, date_to=None):
    """District-wise summary with block-level breakdown available via drill-down."""
    where, params = _date_disease_clause(disease_id, date_from, date_to)
    query = f"""
        SELECT dist.district_id, dist.district_name,
               COUNT(DISTINCT v.village_id) AS total_villages,
               COUNT(dr.record_id) AS total_cases,
               SUM(CASE WHEN dr.case_status = 'Confirmed' THEN 1 ELSE 0 END) AS confirmed,
               SUM(CASE WHEN dr.case_status = 'Recovered' THEN 1 ELSE 0 END) AS recovered,
               SUM(CASE WHEN dr.case_status = 'Deceased' THEN 1 ELSE 0 END) AS deceased,
               SUM(CASE WHEN dr.case_status = 'Suspected' THEN 1 ELSE 0 END) AS suspected
        FROM districts dist
        JOIN blocks b ON b.district_id = dist.district_id
        JOIN villages v ON v.block_id = b.block_id
        LEFT JOIN disease_records dr ON dr.village_id = v.village_id {where}
        GROUP BY dist.district_id, dist.district_name
        ORDER BY total_cases DESC
    """
    return execute_query(query, tuple(params), fetch_all=True)


def get_block_breakdown(district_id, disease_id=None, date_from=None, date_to=None):
    """Drill-down: block-level counts within a single district."""
    where, params = _date_disease_clause(disease_id, date_from, date_to)
    query = f"""
        SELECT b.block_name, COUNT(dr.record_id) AS total_cases
        FROM blocks b
        JOIN villages v ON v.block_id = b.block_id
        LEFT JOIN disease_records dr ON dr.village_id = v.village_id {where}
        WHERE b.district_id = %s
        GROUP BY b.block_name
        ORDER BY total_cases DESC
    """
    return execute_query(query, tuple(params + [district_id]), fetch_all=True)


def get_disease_trends(disease_ids=None, date_from=None, date_to=None):
    """
    Monthly case counts per disease, for the multi-line trend chart.
    Returns rows of (month, disease_name, case_count) — the route pivots
    this into per-disease series for Chart.js.
    """
    clauses = []
    params = []
    if disease_ids:
        placeholders = ",".join(["%s"] * len(disease_ids))
        clauses.append(f"dr.disease_id IN ({placeholders})")
        params += disease_ids
    if date_from:
        clauses.append("dr.case_date >= %s")
        params.append(date_from)
    if date_to:
        clauses.append("dr.case_date <= %s")
        params.append(date_to)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    query = f"""
        SELECT DATE_FORMAT(dr.case_date, '%Y-%m') AS month, d.disease_name, COUNT(*) AS case_count
        FROM disease_records dr
        JOIN diseases d ON dr.disease_id = d.disease_id
        {where}
        GROUP BY month, d.disease_name
        ORDER BY month ASC
    """
    return execute_query(query, tuple(params), fetch_all=True)


def get_severity_summary():
    """Cases grouped by disease severity level — useful context on the trends page."""
    query = """
        SELECT d.severity_level, COUNT(*) AS case_count
        FROM disease_records dr
        JOIN diseases d ON dr.disease_id = d.disease_id
        GROUP BY d.severity_level
        ORDER BY FIELD(d.severity_level, 'Critical','High','Medium','Low')
    """
    return execute_query(query, fetch_all=True)
