import os
from datetime import date

import mysql.connector
from flask import Flask, g, redirect, render_template, request, url_for

app = Flask(__name__)


def get_db():
    if "db" not in g:
        settings = {
            "host": os.getenv("DB_HOST", "127.0.0.1"),
            "port": int(os.getenv("DB_PORT", "3306")),
            "user": os.getenv("DB_USER", "experimenthub_app"),
            "password": os.getenv("DB_PASSWORD", ""),
            "database": os.getenv("DB_NAME", "experimenthub"),
        }
        if os.getenv("DB_SOCKET"):
            settings["unix_socket"] = os.environ["DB_SOCKET"]
        g.db = mysql.connector.connect(**settings)
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def select(sql, params=()):
    with get_db().cursor(dictionary=True) as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def parse_date(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Use YYYY-MM-DD dates.")
    return parsed


@app.route("/")
def experiments():
    researcher_id = request.args.get("researcher_id", "").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()
    error = None
    rows = []
    try:
        start = parse_date(start_date) if start_date else None
        end = parse_date(end_date) if end_date else None
        if start and end and start > end:
            raise ValueError("Start date must be on or before end date.")
    except ValueError:
        error = "Enter valid YYYY-MM-DD dates, with start date on or before end date."
    if error is None:
        # Q1's joins, with optional R25 filters. Only fixed SQL fragments are appended.
        sql = """
            SELECT e.experiment_id, e.name AS experiment_name, e.status,
                   e.start_time, e.end_time, e.computational_cost,
                   r.full_name AS researcher_name, p.title AS project_title,
                   d.name AS dataset_name
            FROM experiment e
            JOIN researcher r ON e.researcher_id = r.researcher_id
            JOIN project p ON e.project_id = p.project_id
            JOIN dataset d ON e.dataset_id = d.dataset_id
            WHERE 1 = 1
        """
        params = []
        if researcher_id:
            sql += " AND e.researcher_id = %s"
            params.append(researcher_id)
        if start:
            sql += " AND DATE(e.start_time) >= %s"
            params.append(start)
        if end:
            sql += " AND DATE(e.start_time) <= %s"
            params.append(end)
        rows = select(sql + " ORDER BY e.experiment_id", params)
    researchers = select("SELECT researcher_id, full_name FROM researcher ORDER BY full_name")
    return render_template("experiments.html", rows=rows, researchers=researchers,
                           researcher_id=researcher_id, start_date=start_date,
                           end_date=end_date, error=error), 400 if error else 200


@app.route("/report")
def report():
    # Q7 from queries.sql, unchanged. Ties share a rank within each dataset.
    rows = select("""
        SELECT
            e.dataset_id,
            e.model_version_id,
            e.experiment_id,
            r.numeric_value AS f1_score,
            RANK() OVER (
                PARTITION BY e.dataset_id
                ORDER BY r.numeric_value DESC
            ) AS performance_rank
        FROM experiment e
        JOIN evaluation_result r ON e.experiment_id = r.experiment_id
        WHERE r.metric_name = 'F1'
    """)
    rows.sort(key=lambda row: (row["dataset_id"], row["performance_rank"], row["experiment_id"]))
    return render_template("report.html", rows=rows)


@app.route("/membership", methods=["GET", "POST"])
def membership():
    values = {key: request.form.get(key, "").strip()
              for key in ("researcher_id", "project_id", "join_date", "project_role")}
    error = None
    status = 200
    if request.method == "POST":
        try:
            if not all(values.values()):
                raise ValueError("All fields are required.")
            if len(values["researcher_id"]) > 12 or len(values["project_id"]) > 12:
                raise ValueError("Researcher and project IDs must be at most 12 characters.")
            if len(values["project_role"]) > 60:
                raise ValueError("Project role must be at most 60 characters.")
            join_date = parse_date(values["join_date"])
            db = get_db()
            with db.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO project_membership
                        (researcher_id, project_id, join_date, project_role)
                    VALUES (%s, %s, %s, %s)
                """, (values["researcher_id"], values["project_id"],
                      join_date, values["project_role"]))
            db.commit()
            return redirect(url_for("membership", added="1"))
        except ValueError as exc:
            error, status = str(exc), 400
        except mysql.connector.Error as exc:
            if "db" in g:
                g.db.rollback()
            messages = {
                1062: "This researcher is already a member of this project.",
                1452: "The researcher or project does not exist. Use an existing ID.",
            }
            error = messages.get(exc.errno, "The database could not save this membership. Check the field values and database connection.")
            status = 400
    return render_template("membership.html", values=values, error=error,
                           added=request.args.get("added") == "1"), status


@app.errorhandler(mysql.connector.Error)
def database_error(error):
    return render_template("base.html", error="Database unavailable. Check the database settings and try again."), 503
