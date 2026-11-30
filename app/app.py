"""ExperimentHub D5 front end."""
from flask import Flask, redirect, render_template, request, url_for

from db import fetch_all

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


if __name__ == "__main__":
    app.run(debug=True, port=5000)
