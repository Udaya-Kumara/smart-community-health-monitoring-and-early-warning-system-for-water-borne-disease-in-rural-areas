"""
Database connection layer.
Provides a single connection pool that every model reuses,
plus a helper for safely running parameterised queries
(protects against SQL injection - never use string formatting for SQL).
"""
import mysql.connector
from mysql.connector import pooling, Error
from flask import current_app, g

_pool = None



def init_pool(app):
    """Create the secure TiDB connection pool once, at app startup."""
    global _pool

    import os

    # Locate the CA certificate inside health_portal/certs/
    ca_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "certs",
        "tidb-ca.pem"
    )

    if not os.path.isfile(ca_path):
        raise FileNotFoundError(f"TiDB CA certificate not found: {ca_path}")

    _pool = pooling.MySQLConnectionPool(
        pool_name="health_portal_pool",
        pool_size=10,
        host=app.config["MYSQL_HOST"],
        port=app.config["MYSQL_PORT"],
        user=app.config["MYSQL_USER"],
        password=app.config["MYSQL_PASSWORD"],
        database=app.config["MYSQL_DB"],
        autocommit=False,
        ssl_ca=ca_path,
        ssl_verify_cert=True,
        ssl_verify_identity=True
    )



def get_connection():
    """Get a pooled connection, stored on Flask's request-scoped `g` object."""
    if "db_conn" not in g:
        g.db_conn = _pool.get_connection()
    return g.db_conn


def close_connection(e=None):
    conn = g.pop("db_conn", None)
    if conn is not None:
        conn.close()


def execute_query(query, params=None, fetch_one=False, fetch_all=False, commit=False):
    """
    Central helper for running parameterised SQL safely.
    ALWAYS use %s placeholders + params tuple - never f-string SQL.
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        result = None
        if fetch_one:
            result = cursor.fetchone()
        elif fetch_all:
            result = cursor.fetchall()
        if commit:
            conn.commit()
            result = cursor.lastrowid
        return result
    except Error as e:
        conn.rollback()
        current_app.logger.error(f"Database error: {e}")
        raise
    finally:
        cursor.close()


def register_db(app):
    """Wire up connection lifecycle with the Flask app context."""
    init_pool(app)
    app.teardown_appcontext(close_connection)
