"""Audit log model — records key actions for accountability/traceability."""
from database.db import execute_query


def log_action(user_id, action, table_name=None, record_id=None, details=None, ip_address=None):
    query = """
        INSERT INTO audit_logs (user_id, action, table_name, record_id, details, ip_address)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    execute_query(query, (user_id, action, table_name, record_id, details, ip_address), commit=True)


def get_recent_logs(limit=20):
    query = """
        SELECT al.*, u.full_name, u.username
        FROM audit_logs al
        LEFT JOIN users u ON al.user_id = u.user_id
        ORDER BY al.created_at DESC
        LIMIT %s
    """
    return execute_query(query, (limit,), fetch_all=True)


def get_logs(user_id=None, action=None, date_from=None, date_to=None, limit=25, offset=0):
    clauses = ["1=1"]
    params = []
    if user_id:
        clauses.append("al.user_id = %s")
        params.append(user_id)
    if action:
        clauses.append("al.action = %s")
        params.append(action)
    if date_from:
        clauses.append("DATE(al.created_at) >= %s")
        params.append(date_from)
    if date_to:
        clauses.append("DATE(al.created_at) <= %s")
        params.append(date_to)
    where = " AND ".join(clauses)

    query = f"""
        SELECT al.*, u.full_name, u.username
        FROM audit_logs al
        LEFT JOIN users u ON al.user_id = u.user_id
        WHERE {where}
        ORDER BY al.created_at DESC
        LIMIT %s OFFSET %s
    """
    return execute_query(query, tuple(params + [limit, offset]), fetch_all=True)


def count_logs(user_id=None, action=None, date_from=None, date_to=None):
    clauses = ["1=1"]
    params = []
    if user_id:
        clauses.append("user_id = %s")
        params.append(user_id)
    if action:
        clauses.append("action = %s")
        params.append(action)
    if date_from:
        clauses.append("DATE(created_at) >= %s")
        params.append(date_from)
    if date_to:
        clauses.append("DATE(created_at) <= %s")
        params.append(date_to)
    where = " AND ".join(clauses)
    row = execute_query(f"SELECT COUNT(*) AS total FROM audit_logs WHERE {where}", tuple(params), fetch_one=True)
    return row["total"] if row else 0


def get_distinct_actions():
    rows = execute_query("SELECT DISTINCT action FROM audit_logs ORDER BY action", fetch_all=True)
    return [r["action"] for r in rows]


def count_recent_failed_logins(username, minutes=15):
    """Used for basic brute-force lockout on the login form."""
    query = """
        SELECT COUNT(*) AS c FROM audit_logs
        WHERE action = 'LOGIN_FAILED'
          AND details = %s
          AND created_at >= DATE_SUB(NOW(), INTERVAL %s MINUTE)
    """
    row = execute_query(query, (f"Failed login for username '{username}'", minutes), fetch_one=True)
    return row["c"] if row else 0
