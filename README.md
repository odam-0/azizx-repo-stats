# azizx-repo-stats

A small history of the public numbers of my repositories: stars, forks, watchers, open issues, size and main language.

GitHub shows only today's numbers. This keeps the old ones, one CSV per repository in [`data/`](data), so growth can be seen later.

## Run it

```
python snapshot.py            # today's row for every repository
python snapshot.py --goal 8   # only as many as today's contribution count still needs
python growth.py              # how the numbers changed, as a table (--days 30 for the last month)
```

Python 3.9 or newer, no packages. It needs a signed-in [GitHub CLI](https://cli.github.com) or a `GH_TOKEN`.
To use it for your own account, change `OWNER` in `snapshot.py`.
