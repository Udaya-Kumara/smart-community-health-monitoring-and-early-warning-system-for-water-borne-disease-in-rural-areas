"""
User model — all raw-SQL data access for the `users` table lives here.
Routes should never write SQL directly; they call these functions.
"""
from database.db import execute_query


def get_user_by_username(username):
    query = """
        SELECT u.*, r.role_name
        FROM users u
        JOIN roles r ON u.role_id = r.role_id
        WHERE u.username = %s
    """
    return execute_query(query, (username,), fetch_one=True)


def get_user_by_id(user_id):
    query = """
        SELECT u.*, r.role_name
        FROM users u
        JOIN roles r ON u.role_id = r.role_id
        WHERE u.user_id = %s
    """
    return execute_query(query, (user_id,), fetch_one=True)


def update_last_login(user_id):
    query = "UPDATE users SET last_login = NOW() WHERE user_id = %s"
    execute_query(query, (user_id,), commit=True)


def get_all_users(search=None, role_id=None, limit=10, offset=0):
    query = """
        SELECT u.user_id, u.full_name, u.username, u.email, u.phone,
               u.is_active, u.last_login, r.role_name,
               d.district_name, v.village_name
        FROM users u
        JOIN roles r ON u.role_id = r.role_id
        LEFT JOIN districts d ON u.district_id = d.district_id
        LEFT JOIN villages v ON u.village_id = v.village_id
        WHERE 1=1
    """
    params = []
    if search:
        query += " AND (u.full_name LIKE %s OR u.username LIKE %s OR u.email LIKE %s)"
        like = f"%{search}%"
        params += [like, like, like]
    if role_id:
        query += " AND u.role_id = %s"
        params.append(role_id)
    query += " ORDER BY u.created_at DESC LIMIT %s OFFSET %s"
    params += [limit, offset]
    return execute_query(query, tuple(params), fetch_all=True)


def count_users(search=None, role_id=None):
    query = "SELECT COUNT(*) AS total FROM users u WHERE 1=1"
    params = []
    if search:
        query += " AND (u.full_name LIKE %s OR u.username LIKE %s OR u.email LIKE %s)"
        like = f"%{search}%"
        params += [like, like, like]
    if role_id:
        query += " AND u.role_id = %s"
        params.append(role_id)
    row = execute_query(query, tuple(params), fetch_one=True)
    return row["total"] if row else 0


def create_user(full_name, username, email, password_hash, role_id, district_id=None, village_id=None, phone=None):
    query = """
        INSERT INTO users (full_name, username, email, password_hash, role_id, district_id, village_id, phone)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    return execute_query(
        query,
        (full_name, username, email, password_hash, role_id, district_id, village_id, phone),
        commit=True,
    )


def set_user_active_status(user_id, is_active):
    query = "UPDATE users SET is_active = %s WHERE user_id = %s"
    execute_query(query, (is_active, user_id), commit=True)


def update_user(user_id, full_name, email, role_id, district_id=None, village_id=None, phone=None):
    query = """
        UPDATE users
        SET full_name = %s, email = %s, role_id = %s, district_id = %s, village_id = %s, phone = %s
        WHERE user_id = %s
    """
    execute_query(query, (full_name, email, role_id, district_id, village_id, phone, user_id), commit=True)


def reset_password(user_id, new_password_hash):
    query = "UPDATE users SET password_hash = %s WHERE user_id = %s"
    execute_query(query, (new_password_hash, user_id), commit=True)


def username_or_email_exists(username, email, exclude_user_id=None):
    """Used for uniqueness validation on create/edit."""
    query = "SELECT user_id FROM users WHERE (username = %s OR email = %s)"
    params = [username, email]
    if exclude_user_id:
        query += " AND user_id != %s"
        params.append(exclude_user_id)
    row = execute_query(query, tuple(params), fetch_one=True)
    return row is not None


def get_all_roles():
    return execute_query("SELECT * FROM roles ORDER BY role_id", fetch_all=True)
