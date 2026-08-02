"""Disease master model — for dropdowns and lookups."""
from database.db import execute_query


def get_all_diseases():
    query = """
        SELECT d.disease_id, d.disease_name, d.severity_level, c.category_name
        FROM diseases d
        JOIN disease_categories c ON d.category_id = c.category_id
        ORDER BY d.disease_name
    """
    return execute_query(query, fetch_all=True)


def get_disease_by_id(disease_id):
    return execute_query("SELECT * FROM diseases WHERE disease_id = %s", (disease_id,), fetch_one=True)
