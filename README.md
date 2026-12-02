# ExperimentHub D5

A small Flask frontend using MySQL Connector/Python and basic HTML with table
borders and cell padding. There are
exactly four features:

1. List all experiments at `/`, using Q1's joins.
2. Filter the list by researcher ID and/or experiment start date (D1: R25).
   Either date can be omitted; both endpoints include the whole calendar day.
   Experiments with NULL start times are included only without a date filter.
3. Show F1 rankings at `/report`, using Q7's SELECT unchanged, including its
   per-dataset ranks and ties. Rows are sorted for display in Python.
4. Add an existing researcher to an existing project at `/membership`, using
   a parameterized INSERT like Q10. Duplicate memberships and missing foreign
   keys show readable errors. Failed inserts roll back; successful inserts commit.

The original `schema.sql`, `data.sql`, and `queries.sql` are unchanged. All user
values use Connector's `%s` parameters; no SQL string contains interpolated user
input. The app uses no ORM, JavaScript, CSS frameworks, or authentication.

## Database setup

Prerequisites: Python 3.10+ and native MySQL 8.4 with the `mysql` client on PATH.
MySQL 8.4.8 was used for verification. On macOS with Homebrew, install/start it:

```sh
brew install mysql@8.4
export PATH="$(brew --prefix mysql@8.4)/bin:$PATH"
brew services start mysql@8.4
```

Run all following commands from this repository directory. Use an empty
`experimenthub` database: `schema.sql` creates its tables and `data.sql` inserts
the seed rows, so they should be loaded once. If your local administrator account
has no password, omit `-p` from the `mysql` commands.

```sh
mysql -u root -p < schema.sql
mysql -u root -p < data.sql
mysql -u root -p
```

At the MySQL prompt, create the application's database account. Replace the
example password with your own and use that same password in `DB_PASSWORD` below:

```sql
CREATE USER 'experimenthub_app'@'127.0.0.1' IDENTIFIED BY 'YOUR_DATABASE_PASSWORD';
GRANT SELECT ON experimenthub.* TO 'experimenthub_app'@'127.0.0.1';
GRANT INSERT ON experimenthub.project_membership TO 'experimenthub_app'@'127.0.0.1';
EXIT;
```

Do not source `queries.sql` for application startup: its preamble drops and
recreates the database, and later queries insert/update data. The report copies
only Q7's SELECT; it does not execute the full file.

## Application startup

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DB_HOST=127.0.0.1
export DB_PORT=3306
export DB_NAME=experimenthub
export DB_USER=experimenthub_app
export DB_PASSWORD='YOUR_DATABASE_PASSWORD'
python -m flask --app app run --host 127.0.0.1 --port 5000
```

Open [ExperimentHub](http://127.0.0.1:5000). Stop Flask with Ctrl+C. Configuration
is read from environment variables; `.env` files are not used. `DB_SOCKET` can
optionally specify a MySQL Unix socket instead of a TCP connection.

For a quick demo, filter R1 from 2026-11-03 through 2026-11-04 (E4 and E6),
open the F1 report, then add R2 to P2 with join date 2026-11-28 and role
Contributor. Submit the same membership again to see the duplicate error.
Submitting an unknown researcher or project ID shows a foreign-key error.

## Native MySQL integration tests

`test_app.py` uses Python's standard `unittest` and HTML parser with Flask's
test client connected to real MySQL. It compares rendered rows with database
results and the original Q7, checks date boundaries and injection-shaped input,
and verifies inserts through a new connection. It also checks duplicate and
foreign-key errors, invalid inputs, and HTML escaping. No mocked database is used.

Run tests against a fresh disposable instance, since tests expect the original
seed rows. The following macOS/Linux commands create an isolated data directory
and socket, without using your normal MySQL server. First activate `.venv` and
put MySQL's `bin` directory on PATH as above:

```sh
export D5_TEST_DIR="$(mktemp -d /tmp/experimenthub-d5.XXXXXX)"
mysqld --no-defaults --initialize-insecure --datadir="$D5_TEST_DIR/data"
mysqld --no-defaults --datadir="$D5_TEST_DIR/data" \
  --socket="$D5_TEST_DIR/mysql.sock" --pid-file="$D5_TEST_DIR/mysql.pid" \
  --log-error="$D5_TEST_DIR/mysql.log" --skip-networking --mysqlx=OFF &
until mysqladmin --no-defaults --socket="$D5_TEST_DIR/mysql.sock" -u root ping >/dev/null 2>&1; do sleep 1; done
mysql --no-defaults --socket="$D5_TEST_DIR/mysql.sock" -u root < schema.sql
mysql --no-defaults --socket="$D5_TEST_DIR/mysql.sock" -u root < data.sql
DB_SOCKET="$D5_TEST_DIR/mysql.sock" DB_USER=root DB_PASSWORD='' \
  DB_NAME=experimenthub python -m unittest -v test_app
mysqladmin --no-defaults --socket="$D5_TEST_DIR/mysql.sock" -u root shutdown
unset D5_TEST_DIR
```

The temporary root account has no password and the test server has networking
disabled. Tests insert and then delete only R20/P1; they require DELETE permission
for that cleanup, which the regular application account intentionally lacks.
The temporary directory is retained for inspection after shutdown.

Verification completed against native MySQL Community Server 8.4.8: all four
integration tests passed. Live HTTP checks also passed for listing, combined
filters, the report, successful insertion, and constraint errors. SHA-256 checks
confirmed all three original SQL files were unchanged.
