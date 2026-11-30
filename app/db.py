"""MySQL connection and query helpers. All SQL uses %s parameters."""
import os
from pathlib import Path

import pymysql
import pymysql.cursors

ENV_FILE = Path(__file__).with_name(".env")


def load_settings():
    """Defaults, overridden by app/.env, overridden by environment variables."""
    settings = {
        "DB_HOST": "localhost",
        "DB_PORT": "3306",
        "DB_USER": "root",
        "DB_PASSWORD": "",
        "DB_NAME": "experimenthub",
    }
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                settings[key.strip()] = value.strip().strip("'\"")
    for key in settings:
        if key in os.environ:
            settings[key] = os.environ[key]
    return settings


def get_connection(use_database=True, **extra):
    s = load_settings()
    return pymysql.connect(
        host=s["DB_HOST"],
        port=int(s["DB_PORT"]),
        user=s["DB_USER"],
        password=s["DB_PASSWORD"],
        database=s["DB_NAME"] if use_database else None,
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
