"""Create or reset the experimenthub database from schema.sql and data.sql."""
from pathlib import Path

from pymysql.constants import CLIENT

from db import get_connection, load_settings

REPO_ROOT = Path(__file__).resolve().parent.parent
SQL_FILES = ["schema.sql", "data.sql"]

COUNT_QUERIES = {
    "researcher": "SELECT COUNT(*) AS n FROM researcher",
    "project": "SELECT COUNT(*) AS n FROM project",
    "experiment": "SELECT COUNT(*) AS n FROM experiment",
    "evaluation_result": "SELECT COUNT(*) AS n FROM evaluation_result",
    "project_membership": "SELECT COUNT(*) AS n FROM project_membership",
}


def run_sql_file(conn, path):
    with conn.cursor() as cur:
        cur.execute(path.read_text(encoding="utf-8"))
        while cur.nextset():
            pass
    conn.commit()


def main():
    if load_settings()["DB_NAME"] != "experimenthub":
        raise SystemExit("schema.sql always creates `experimenthub`; "
                         "set DB_NAME=experimenthub in app/.env")

    conn = get_connection(use_database=False,
                          client_flag=CLIENT.MULTI_STATEMENTS)
    try:
        with conn.cursor() as cur:
            cur.execute("DROP DATABASE IF EXISTS experimenthub")
        for name in SQL_FILES:
            run_sql_file(conn, REPO_ROOT / name)
            print(f"Ran {name}")
    finally:
        conn.close()

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            for table, sql in COUNT_QUERIES.items():
                cur.execute(sql)
                print(f"  {table}: {cur.fetchone()['n']} rows")
    finally:
        conn.close()
    print("Database is ready.")


if __name__ == "__main__":
    main()
