"""How the numbers in data/ changed, as a Markdown table.

python growth.py            from the first day of every repository until its last one
python growth.py --days 30  only the last 30 days
"""
import argparse, csv, datetime as dt, os

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
COLUMNS = [("stars", "Stars"), ("forks", "Forks"), ("watchers", "Watchers"), ("open_issues", "Open issues"), ("size_kb", "Size, KB")]


def read(folder=DATA):
    """{repository: rows, oldest first}"""
    repos = {}
    for name in sorted(os.listdir(folder), key=str.lower):
        if name.endswith(".csv"):
            with open(os.path.join(folder, name), encoding="utf-8", newline="") as f:
                rows = sorted(csv.DictReader(f), key=lambda r: r["date"])
            if rows:
                repos[name[:-4]] = rows
    return repos


def table(repos, days=None):
    lines = ["| Repository | Since | " + " | ".join(title for _, title in COLUMNS) + " |", "|---" * (len(COLUMNS) + 2) + "|"]
    for name, rows in repos.items():
        last = rows[-1]
        if days:
            start = str(dt.date.fromisoformat(last["date"]) - dt.timedelta(days=days))
            rows = [r for r in rows if r["date"] >= start]
        cells = []
        for key, _ in COLUMNS:
            change = int(last[key]) - int(rows[0][key])
            cells.append(last[key] + (f" ({change:+d})" if change else ""))
        lines.append(f"| {name} | {rows[0]['date']} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--days", type=int)
    print(table(read(), a.parse_args().days))
