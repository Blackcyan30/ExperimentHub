"""Integration tests: run only against a disposable database loaded from data.sql."""
import unittest
from html.parser import HTMLParser
from pathlib import Path

from app import app, get_db, select


class TableParser(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.rows = []
        self.row = None
        self.cell = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag == "td":
            self.cell = ""

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data

    def handle_endtag(self, tag):
        if tag == "td":
            self.row.append(self.cell)
            self.cell = None
        elif tag == "tr" and self.row:
            self.rows.append(self.row)


class MySQLIntegrationTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def get_rows(self, url, query=None):
        response = self.client.get(url, query_string=query)
        self.assertEqual(response.status_code, 200)
        return TableParser(response.get_data(as_text=True)).rows

    def test_list_all_experiments(self):
        rows = self.get_rows("/")
        with app.app_context():
            expected = select("SELECT experiment_id FROM experiment ORDER BY experiment_id")
        self.assertEqual([row[0] for row in rows], [row["experiment_id"] for row in expected])
        self.assertEqual(len(rows), 32)
        self.assertIn("pending", [row[5] for row in rows])

    def test_researcher_and_inclusive_date_filters(self):
        cases = [
            ({"researcher_id": "R1"}, {"E1", "E4", "E6"}),
            ({"start_date": "2026-11-03", "end_date": "2026-11-03"}, {"E4", "E5"}),
            ({"researcher_id": "R1", "start_date": "2026-11-03", "end_date": "2026-11-04"}, {"E4", "E6"}),
            ({"researcher_id": "R1", "start_date": "2026-11-04"}, {"E6"}),
            ({"end_date": "2026-11-01"}, {"E1"}),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual({row[0] for row in self.get_rows("/", query)}, expected)
        for query in ({"researcher_id": "R1' OR 1=1 --"}, {"start_date": "2027-01-01"}):
            response = self.client.get("/", query_string=query)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"No experiments found.", response.data)
        for query in ({"start_date": "bad"}, {"end_date": "2026-02-30"},
                      {"start_date": "2026-11-04", "end_date": "2026-11-03"}):
            self.assertEqual(self.client.get("/", query_string=query).status_code, 400)

    def test_report_matches_original_q7_and_ties(self):
        # Execute only Q7; queries.sql's preamble resets the database.
        source = Path(__file__).with_name("queries.sql").read_text()
        q7 = source.split("-- 7.", 1)[1].split("-- 8.", 1)[0]
        q7 = q7[q7.index("SELECT"):].strip()
        with app.app_context():
            expected = select(q7)
        expected = sorted(tuple(str(row[key]) for key in
                                ("dataset_id", "model_version_id", "experiment_id", "f1_score", "performance_rank"))
                          for row in expected)
        actual = self.get_rows("/report")
        self.assertEqual(sorted(tuple(row) for row in actual), expected)
        self.assertEqual(len(actual), 25)
        tied = [row for row in actual if row[0] == "D2" and row[3] == "0.76000000"]
        self.assertEqual({row[2] for row in tied}, {"E8", "E32"})
        self.assertTrue(all(row[4] == "1" for row in tied))

    def test_membership_insert_commit_constraints_and_validation(self):
        self.assertEqual(self.client.get("/membership").status_code, 200)
        values = {"researcher_id": "R20", "project_id": "P1",
                  "join_date": "2026-11-28", "project_role": "Contributor's <test>"}
        with app.app_context():
            self.assertEqual(select("SELECT * FROM project_membership WHERE researcher_id = %s AND project_id = %s",
                                    ("R20", "P1")), [], "Use a fresh disposable seed database.")
        try:
            response = self.client.post("/membership", data=values, follow_redirects=True)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Membership added successfully.", response.data)
            # A new connection must see the committed row, including literal user input.
            with app.app_context():
                rows = select("SELECT project_role FROM project_membership WHERE researcher_id = %s AND project_id = %s",
                              ("R20", "P1"))
                self.assertEqual(rows, [{"project_role": values["project_role"]}])
            duplicate = self.client.post("/membership", data=values)
            self.assertEqual(duplicate.status_code, 400)
            self.assertIn(b"already a member", duplicate.data)
            self.assertNotIn(b"<test>", duplicate.data)
            for field in ("researcher_id", "project_id"):
                response = self.client.post("/membership", data={**values, field: "missing"})
                self.assertEqual(response.status_code, 400)
                self.assertIn(b"does not exist", response.data)
            for changes in ({"join_date": "2026-02-30"}, {"project_role": ""},
                            {"project_role": "x" * 61}, {"researcher_id": "x" * 13}):
                self.assertEqual(self.client.post("/membership", data={**values, **changes}).status_code, 400)
        finally:
            with app.app_context():
                with get_db().cursor() as cursor:
                    cursor.execute("DELETE FROM project_membership WHERE researcher_id = %s AND project_id = %s",
                                   ("R20", "P1"))
                get_db().commit()


if __name__ == "__main__":
    unittest.main(verbosity=2)
