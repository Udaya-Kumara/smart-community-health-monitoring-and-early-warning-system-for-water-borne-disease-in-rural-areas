"""
Disease record model — all data access for the `disease_records` table.
Supports search, multi-field filtering, and pagination for the records list page.
"""
from database.db import execute_query

BASE_SELECT = """
    SELECT dr.record_id, dr.patient_name, dr.patient_age, dr.patient_gender,
           dr.case_status, dr.case_date, dr.remarks, dr.created_at,
           d.disease_id, d.disease_name, d.severity_level,
           v.village_id, v.village_name,
           dist.district_id, dist.district_name,
           reporter.full_name AS reported_by_name,
           verifier.full_name AS verified_by_name,
           dr.verified_at
    FROM disease_records dr
    JOIN diseases d ON dr.disease_id = d.disease_id
    JOIN villages v ON dr.village_id = v.village_id
    JOIN blocks b ON v.block_id = b.block_id
    JOIN districts dist ON b.district_id = dist.district_id
    JOIN users reporter ON dr.reported_by = reporter.user_id
    LEFT JOIN users verifier ON dr.verified_by = verifier.user_id
"""


def _build_filters(search=None, disease_id=None, village_id=None, district_id=None,
                    status=None, date_from=None, date_to=None):
    """Shared WHERE-clause builder so list + count queries never drift apart."""
    clauses = ["1=1"]
    params = []

    if search:
        clauses.append("(dr.patient_name LIKE %s OR d.disease_name LIKE %s OR v.village_name LIKE %s)")
        like = f"%{search}%"
        params += [like, like, like]
    if disease_id:
        clauses.append("dr.disease_id = %s")
        params.append(disease_id)
    if village_id:
        clauses.append("dr.village_id = %s")
        params.append(village_id)
    if district_id:
        clauses.append("dist.district_id = %s")
        params.append(district_id)
    if status:
        clauses.append("dr.case_status = %s")
        params.append(status)
    if date_from:
        clauses.append("dr.case_date >= %s")
        params.append(date_from)
    if date_to:
        clauses.append("dr.case_date <= %s")
        params.append(date_to)

    return " AND ".join(clauses), params


def get_records(filters, limit=10, offset=0):
    where_sql, params = _build_filters(**filters)
    query = f"{BASE_SELECT} WHERE {where_sql} ORDER BY dr.created_at DESC LIMIT %s OFFSET %s"
    return execute_query(query, tuple(params + [limit, offset]), fetch_all=True)


def count_records(filters):
    where_sql, params = _build_filters(**filters)
    query = f"""
        SELECT COUNT(*) AS total
        FROM disease_records dr
        JOIN diseases d ON dr.disease_id = d.disease_id
        JOIN villages v ON dr.village_id = v.village_id
        JOIN blocks b ON v.block_id = b.block_id
        JOIN districts dist ON b.district_id = dist.district_id
        WHERE {where_sql}
    """
    row = execute_query(query, tuple(params), fetch_one=True)
    return row["total"] if row else 0


def get_record_by_id(record_id):
    query = f"{BASE_SELECT} WHERE dr.record_id = %s"
    return execute_query(query, (record_id,), fetch_one=True)


def create_record(disease_id, village_id, reported_by, patient_name, patient_age,
                   patient_gender, case_status, case_date, remarks):
    query = """
        INSERT INTO disease_records
            (disease_id, village_id, reported_by, patient_name, patient_age,
             patient_gender, case_status, case_date, remarks)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    return execute_query(
        query,
        (disease_id, village_id, reported_by, patient_name, patient_age,
         patient_gender, case_status, case_date, remarks),
        commit=True,
    )


def update_record(record_id, disease_id, village_id, patient_name, patient_age,
                   patient_gender, case_status, case_date, remarks):
    query = """
        UPDATE disease_records
        SET disease_id = %s, village_id = %s, patient_name = %s, patient_age = %s,
            patient_gender = %s, case_status = %s, case_date = %s, remarks = %s
        WHERE record_id = %s
    """
    execute_query(
        query,
        (disease_id, village_id, patient_name, patient_age, patient_gender,
         case_status, case_date, remarks, record_id),
        commit=True,
    )


def delete_record(record_id):
    execute_query("DELETE FROM disease_records WHERE record_id = %s", (record_id,), commit=True)


def verify_record(record_id, verified_by):
    query = """
        UPDATE disease_records
        SET verified_by = %s, verified_at = NOW()
        WHERE record_id = %s
    """
    execute_query(query, (verified_by, record_id), commit=True)
