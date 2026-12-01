"""ExperimentHub D5 front end."""
import pymysql
from flask import Flask, redirect, render_template, request, url_for

from db import execute, fetch_all

app = Flask(__name__)


@app.route("/")
def index():
    return redirect(url_for("experiments"))


LIST_SQL = """
SELECT experiment_id, name, status, project_id, researcher_id,
       model_version_id, dataset_id, start_time, end_time, computational_cost
FROM experiment
ORDER BY CAST(SUBSTRING(experiment_id, 2) AS UNSIGNED)
"""


@app.route("/experiments")
def experiments():
    columns, rows = fetch_all(LIST_SQL)
    return render_template("experiments.html", columns=columns, rows=rows)


STATUSES = ["pending", "running", "completed", "failed"]

SEARCH_SQL = """
SELECT e.experiment_id, e.name, e.status, p.title AS project_title,
       r.full_name AS researcher_name, e.dataset_id
FROM experiment e
JOIN project p ON e.project_id = p.project_id
JOIN researcher r ON e.researcher_id = r.researcher_id
WHERE e.name LIKE %s
  AND (%s = '' OR e.status = %s)
ORDER BY CAST(SUBSTRING(e.experiment_id, 2) AS UNSIGNED)
"""


@app.route("/search")
def search():
    name = request.args.get("name", "").strip()
    status = request.args.get("status", "")
    columns, rows = fetch_all(SEARCH_SQL, (f"%{name}%", status, status))
    return render_template("search.html", columns=columns, rows=rows,
                           name=name, status=status, statuses=STATUSES)


# D4 Q7 (R22), with an optional dataset filter.
REPORT_SQL = """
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
  AND (%s = '' OR e.dataset_id = %s)
ORDER BY CAST(SUBSTRING(e.dataset_id, 2) AS UNSIGNED), performance_rank
"""

DATASETS_SQL = """
SELECT DISTINCT e.dataset_id
FROM experiment e
JOIN evaluation_result r ON e.experiment_id = r.experiment_id
WHERE r.metric_name = 'F1'
ORDER BY CAST(SUBSTRING(e.dataset_id, 2) AS UNSIGNED)
"""


@app.route("/report")
def report():
    dataset = request.args.get("dataset", "")
    _, dataset_rows = fetch_all(DATASETS_SQL)
    datasets = [d["dataset_id"] for d in dataset_rows]
    columns, rows = fetch_all(REPORT_SQL, (dataset, dataset))
    return render_template("report.html", columns=columns, rows=rows,
                           dataset=dataset, datasets=datasets)


# D4 Q10 (R13, R15).
INSERT_SQL = """
INSERT INTO project_membership (researcher_id, project_id, join_date, project_role)
VALUES (%s, %s, %s, %s)
"""

MEMBERS_SQL = """
SELECT pm.project_id, p.title AS project_title, pm.researcher_id,
       r.full_name, pm.project_role, pm.join_date
FROM project_membership pm
JOIN project p ON pm.project_id = p.project_id
JOIN researcher r ON pm.researcher_id = r.researcher_id
ORDER BY CAST(SUBSTRING(pm.project_id, 2) AS UNSIGNED),
         CAST(SUBSTRING(pm.researcher_id, 2) AS UNSIGNED)
"""

RESEARCHERS_SQL = """
SELECT researcher_id, full_name FROM researcher
ORDER BY CAST(SUBSTRING(researcher_id, 2) AS UNSIGNED)
"""

PROJECTS_SQL = """
SELECT project_id, title FROM project
ORDER BY CAST(SUBSTRING(project_id, 2) AS UNSIGNED)
"""


@app.route("/membership", methods=["GET", "POST"])
def membership():
    message = error = None
    form = {"researcher_id": "", "project_id": "", "join_date": "", "project_role": ""}

    if request.method == "POST":
        form = {key: request.form.get(key, "").strip() for key in form}
        try:
            execute(INSERT_SQL, (form["researcher_id"], form["project_id"],
                                 form["join_date"] or None,
                                 form["project_role"] or None))
            message = f"Added {form['researcher_id']} to {form['project_id']}."
            form = {key: "" for key in form}
        except pymysql.MySQLError as exc:
            code, text = exc.args[0], exc.args[1]
            error = f"MySQL error {code}: {text}"

    _, researchers = fetch_all(RESEARCHERS_SQL)
    _, projects = fetch_all(PROJECTS_SQL)
    columns, rows = fetch_all(MEMBERS_SQL)
    return render_template("membership.html", columns=columns, rows=rows,
                           form=form, message=message, error=error,
                           researchers=researchers, projects=projects)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
