"""MySQL connection and query helpers. All SQL uses %s parameters."""
import pymysql
import pymysql.cursors

DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = ""
DB_NAME = "experimenthub"


def get_connection(use_database=True, **extra):
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME if use_database else None,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
        **extra,
    )


def fetch_all(sql, params=None):
    """Run a SELECT and return (column_names, rows)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
            columns = [d[0] for d in cur.description] if cur.description else []
            return columns, rows
    finally:
        conn.close()


def execute(sql, params=None):
    """Run an INSERT/UPDATE/DELETE. Rolls back and re-raises on a MySQL error."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()
    except pymysql.MySQLError:
        conn.rollback()
        raise
    finally:
        conn.close()
