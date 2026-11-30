"""ExperimentHub D5 front end."""
from flask import Flask, redirect, render_template, url_for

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


if __name__ == "__main__":
    app.run(debug=True, port=5000)
