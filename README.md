# ExperimentHub

CS 480 term project: a MySQL database for tracking ML research experiments, with a Flask front end.

## Requirements

- **MySQL 8**, running locally, user `root` with **no password**
- **Python 3.10+**

Connection settings (host, user, password, database) are at the top of `app/db.py`. The defaults are `localhost`, `root`, no password, `experimenthub`.

## Setup

From the repository root, create and activate a virtual environment:

```bash
# Mac / Linux
cd app
python3 -m venv .venv
source .venv/bin/activate

# Windows (PowerShell)
cd app
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the Python packages and load the database:

```bash
pip install -r requirements.txt
python setup_db.py
```

`setup_db.py` drops and recreates the `experimenthub` database from `schema.sql` and `data.sql`. Run it again any time to reset the data.

## Run

```bash
python app.py
```

Then open <http://127.0.0.1:5000>.
