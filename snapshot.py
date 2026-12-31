"""Daily snapshot of the public numbers of my repositories (stars, forks, issues, size, languages).

python snapshot.py              take today's snapshot of every repository
python snapshot.py --goal 8     only as many repositories as today's contribution count still needs
python snapshot.py --evening    do nothing unless it is after 23:00 (used by the timers)
Every repository gets its own CSV in data/ and its own commit.
"""
import argparse, csv, datetime as dt, json, os, re, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = dt.timezone(dt.timedelta(hours=5))  # Tashkent
OWNER = "odam-0"
FIELDS = ["date", "stars", "forks", "watchers", "open_issues", "size_kb", "main_language"]
HIDE = {"creationflags": 0x08000000} if os.name == "nt" else {}


def run(*cmd, check=True):
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding="utf-8", timeout=90, **HIDE)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(cmd[:3])}: {r.stderr.strip()[-300:]}")
    return r.stdout.strip()


def token():
    return os.environ.get("GH_TOKEN") or run("gh", "auth", "token")


def fetch(url, tok=None):
    h = {"User-Agent": "repo-stats"}
    if tok:
        h["Authorization"] = "Bearer " + tok
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return r.read().decode("utf-8")


def api(path, tok):
    return json.loads(fetch("https://api.github.com/" + path, tok))


def calendar_count(day):
    """Today's number on the public contribution calendar."""
    html = fetch(f"https://github.com/users/{OWNER}/contributions")
    cells = [t for t in re.findall(r"<td[^>]*>", html) if "data-date=" in t]
    if not cells:
        raise RuntimeError("the contribution calendar has changed")
    cell = next((t for t in cells if f'data-date="{day}"' in t), None)
    if not cell:
        return 0  # the public calendar starts a new day at 00:00 UTC
    cid = re.search(r'\bid="([^"]+)"', cell).group(1)
    tip = re.search(rf'<tool-tip[^>]*for="{re.escape(cid)}"[^>]*>\s*(No|[\d,]+) contribution', html).group(1)
    return 0 if tip == "No" else int(tip.replace(",", ""))


def commits_count(day, repos, tok):
    """Today's commits counted directly: the calendar can be some minutes behind."""
    start = dt.datetime.combine(day, dt.time(), TZ).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # this repository is counted from git itself, the API needs a while to notice a push
    n = len(run("git", "log", f"--since={start}", "--format=%h").split())
    for r in repos:
        if not r["fork"] and r["pushed_at"] >= start and r["full_name"] != f"{OWNER}/{os.path.basename(run('git', 'remote', 'get-url', 'origin')).removesuffix('.git')}":
            n += len(api(f"repos/{r['full_name']}/commits?author={OWNER}&since={start}&per_page=100", tok))
    return n


def add_row(repo, detail, day):
    path = os.path.join(HERE, "data", repo["name"] + ".csv")
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    if any(r["date"] == str(day) for r in rows):
        return None
    rows.append(dict(zip(FIELDS, [day, detail["stargazers_count"], detail["forks_count"], detail["subscribers_count"],
                                  detail["open_issues_count"], detail["size"], detail["language"] or ""])))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


def push():
    for attempt in range(3):
        try:
            return run("git", "push", "-q", "origin", "HEAD:main")
        except RuntimeError:
            if attempt == 2:
                raise
            run("git", "pull", "-q", "--rebase", "origin", "main")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--goal", type=int)
    a.add_argument("--evening", action="store_true")
    a = a.parse_args()
    now = dt.datetime.now(TZ)
    day = now.date()
    if a.evening and now.hour != 23:
        print(json.dumps({"skipped": "not evening"}))
        return
    tok = token()
    run("git", "pull", "-q", "--rebase", "origin", "main")
    repos = sorted((r for r in api(f"users/{OWNER}/repos?per_page=100", tok)), key=lambda r: r["name"].lower())
    before = max(calendar_count(day), commits_count(day, repos, tok)) if a.goal else 0
    need = max(0, a.goal - before) if a.goal else len(repos)
    done = 0
    for r in repos:
        if done >= need:
            break
        path = add_row(r, api("repos/" + r["full_name"], tok), day)
        if path:
            run("git", "add", path)
            run("git", "commit", "-q", "-m", f"{r['name']}: numbers for {day}")
            done += 1
    if done:
        push()
    print(json.dumps({"date": str(day), "before": before, "added": done, "total": before + done}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
        sys.exit(1)
