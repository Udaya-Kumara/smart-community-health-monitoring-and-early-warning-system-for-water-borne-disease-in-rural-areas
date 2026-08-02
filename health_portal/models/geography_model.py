"""Geography model — districts, blocks, villages (for dropdowns and scoping)."""
from database.db import execute_query


def get_all_districts():
    return execute_query("SELECT * FROM districts ORDER BY district_name", fetch_all=True)


def get_all_villages():
    query = """
        SELECT v.village_id, v.village_name, b.block_name, d.district_name, d.district_id
        FROM villages v
        JOIN blocks b ON v.block_id = b.block_id
        JOIN districts d ON b.district_id = d.district_id
        ORDER BY d.district_name, v.village_name
    """
    return execute_query(query, fetch_all=True)


def get_villages_by_district(district_id):
    query = """
        SELECT v.village_id, v.village_name
        FROM villages v
        JOIN blocks b ON v.block_id = b.block_id
        WHERE b.district_id = %s
        ORDER BY v.village_name
    """
    return execute_query(query, (district_id,), fetch_all=True)


def get_village_by_id(village_id):
    query = """
        SELECT v.*, b.block_name, d.district_id, d.district_name
        FROM villages v
        JOIN blocks b ON v.block_id = b.block_id
        JOIN districts d ON b.district_id = d.district_id
        WHERE v.village_id = %s
    """
    return execute_query(query, (village_id,), fetch_one=True)
