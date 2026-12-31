import csv, datetime as dt, os, tempfile, unittest
from unittest import mock

import snapshot

DAY = dt.date(2027, 1, 1)
CALENDAR = """
<td data-date="2026-12-31" id="day-1" data-level="2" class="d"></td>
<td data-date="2027-01-01" id="day-2" data-level="4" class="d"></td>
<td data-date="2027-01-02" id="day-3" data-level="0" class="d"></td>
<tool-tip id="t1" for="day-1" popover="manual">15 contributions on December 31st.</tool-tip>
<tool-tip id="t2" for="day-2" popover="manual">1,204 contributions on January 1st.</tool-tip>
<tool-tip id="t3" for="day-3" popover="manual">No contributions on January 2nd.</tool-tip>
"""


class Calendar(unittest.TestCase):
    def count(self, day, page=CALENDAR):
        with mock.patch.object(snapshot, "fetch", return_value=page):
            return snapshot.calendar_count(day)

    def test_numbers(self):
        self.assertEqual(self.count(dt.date(2026, 12, 31)), 15)
        self.assertEqual(self.count(DAY), 1204)
        self.assertEqual(self.count(dt.date(2027, 1, 2)), 0)

    def test_day_that_has_not_started_in_utc(self):
        self.assertEqual(self.count(dt.date(2027, 1, 3)), 0)

    def test_changed_page_is_an_error_and_not_a_zero(self):
        with self.assertRaises(RuntimeError):
            self.count(DAY, "<html></html>")


class Rows(unittest.TestCase):
    detail = {"stargazers_count": 3, "forks_count": 1, "subscribers_count": 2, "open_issues_count": 0, "size": 206, "language": None}

    def test_one_row_a_day(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(snapshot, "HERE", folder):
            path = snapshot.add_row({"name": "a"}, self.detail, DAY)
            self.assertIsNone(snapshot.add_row({"name": "a"}, self.detail, DAY))
            snapshot.add_row({"name": "a"}, {**self.detail, "stargazers_count": 5}, DAY + dt.timedelta(days=1))
            with open(path, encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
        self.assertEqual([(r["date"], r["stars"]) for r in rows], [("2027-01-01", "3"), ("2027-01-02", "5")])
        self.assertEqual(rows[0]["main_language"], "")
        self.assertEqual(os.path.basename(path), "a.csv")


if __name__ == "__main__":
    unittest.main()
