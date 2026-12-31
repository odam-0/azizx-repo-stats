import unittest

import growth


def row(date, stars, size=100):
    return {"date": date, "stars": str(stars), "forks": "0", "watchers": "1", "open_issues": "0", "size_kb": str(size)}


class Growth(unittest.TestCase):
    rows = {"a": [row("2026-12-01", 1), row("2027-01-01", 4), row("2027-01-20", 6, 90)]}

    def line(self, days=None):
        return growth.table(self.rows, days).splitlines()[2]

    def test_since_the_first_day(self):
        self.assertEqual(self.line(), "| a | 2026-12-01 | 6 (+5) | 0 | 1 | 0 | 90 (-10) |")

    def test_last_days_only(self):
        self.assertEqual(self.line(30), "| a | 2027-01-01 | 6 (+2) | 0 | 1 | 0 | 90 (-10) |")

    def test_real_data_can_be_read(self):
        repos = growth.read()
        self.assertEqual(len(growth.table(repos).splitlines()), len(repos) + 2)


if __name__ == "__main__":
    unittest.main()
