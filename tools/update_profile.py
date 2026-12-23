"""Rebuild the profile page from GitHub data.

  python3 tools/update_profile.py --out live

Pictures that depend on GitHub data (the year, languages, the app and project
cards) are written to the --out folder; the workflow sends that folder to the
"live" branch, so the daily refresh never adds commits to main. README.md is
rewritten only when a project or release changes, or once a week for the numbers.

Runs every day in .github/workflows/profile.yml.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))
import kit  # noqa: E402
import look  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
OWNER = "HisokaDrip"
SITE = f"https://github.com/{OWNER}"
LIVE = f"https://raw.githubusercontent.com/{OWNER}/{OWNER}/live"
FILM = f"https://raw.githubusercontent.com/{OWNER}/{OWNER}/main/assets/render/film-dusk.avif"

# Apps people can install, in the order they are shown.
APPS = [
    ("Strum", "Windows app", "Rust",
     "Type one request. It gives each part to the AI model that is best at it, runs the parts at the same time, and hands you one finished result. It uses Claude, GPT, Gemini and Grok."),
    ("SpaceGoat", "Windows app", "Go",
     "See what is filling your disk, then clean it up: a storage map, a junk cleaner, a duplicate finder and a biggest-files list."),
    ("SpaceGoat-Mobile", "Android app", "Kotlin",
     "The same idea for your phone: a storage map, junk, copies, and how much space each app really uses."),
    ("Gobble", "Windows app", "Go",
     "Extract big .zip and .rar files without needing double the space. It frees the archive as it goes."),
    ("RigTune", "Windows app", "C#",
     "A PC optimizer that shows every change before it happens, and can undo what it changed."),
    ("OptiToggle", "Windows app", "C#",
     "Windows 11 performance tweaks that adapt to your hardware, with one-click rollback."),
]
BIG = {"Strum", "SpaceGoat"}  # these get a picture as wide as the page
# what else there is to see on the screen, for people who listen to the page
ON_SCREEN = {"Strum": " On the screen, one request splits into three glowing strings, one for each AI model at work, and they join again into one answer."}

# From-scratch projects with a recorded run in demos/, and what the reader is looking at.
PROJECTS = {
    "ndgrad": ("An autograd engine and a small GPT in plain NumPy. Here it learns to write.",
               "A real training run: the error falls from 4.36 to 0.12 while its writing turns from noise into full English sentences."),
    "raft-kv-simulator": ("Raft consensus that I crash on purpose. Leaders fall, the rest elect a new one.",
                          "A real run with five servers: they elect leaders, crash, get cut off from each other and recover, while every saved entry stays in order."),
    "cdcl-sat-solver": ("A SAT solver that learns from every mistake. Here it cracks a famously hard sudoku.",
                        "A real run: the solver takes 52 wrong turns on the grid, never repeats one, and has the answer in 22 milliseconds."),
    "tiny-sql-engine": ("A SQL database engine in pure Python, answering a real query over 22,300 rows.",
                        "A real query plan: 20,000 orders, 2,000 customers and 300 products flow through two joins into units sold per category in Kochi. Games lead with 1,175."),
    "git-from-scratch": ("Git's storage, rebuilt byte for byte. Real git reads it and finds no errors.",
                         "A real session: two commits are stored as objects, the unchanged README is stored once, and real git checks the result and agrees."),
    "taintline": ("Follows untrusted input through Python code to the place where it does harm.",
                  "A real finding: a value from a web request is followed through seven lines in two files until it reaches a shell, and is flagged as command injection."),
}

# Never listed on the page.
HIDDEN = {OWNER, "Trial", "Torrent-Client", "Wd-Push", "Html-Portfolio", "NeonPulseSite", "Smart-Attendance-System",
          "MazyVazy-Self-Contained-Password-Vault-", "Desktop-Cleaner-Shredder-Automated-", "StockWatchlist",
          "TourismAi", "The-Bridge", "Ai-Scavenger-Hunt", "ML-Mini-Project", "Algorithm-Lab", "promptpaycheck-media"}


# ---------------------------------------------------------------- GitHub API

def _token() -> str | None:
    for key in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(key):
            return os.environ[key]
    try:
        return subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    except Exception:
        return None


def _request(url: str, token: str, body: dict | None = None, retries: int = 3):
    data = json.dumps(body).encode() if body is not None else None
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "HisokaDrip-profile",
                "X-GitHub-Api-Version": "2022-11-28",
                "Authorization": f"Bearer {token}",
                **({"Content-Type": "application/json"} if data else {}),
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
                return json.loads(r.read().decode()), r.headers.get("Link", "")
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 502, 503) and attempt + 1 < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            if attempt + 1 < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
    raise last


def api(path: str, token: str):
    return _request(path if path.startswith("http") else f"https://api.github.com{path}", token)


def pages(path: str, token: str) -> list:
    out, url = [], path
    while url:
        data, link = api(url, token)
        out.extend(data)
        url = None
        for part in link.split(","):
            if 'rel="next"' in part:
                url = part.split(";")[0].strip().strip("<>")
    return out


def public_repos(token: str) -> list[dict]:
    raw = pages(f"/users/{OWNER}/repos?per_page=100&type=owner&sort=created&direction=desc", token)
    return [
        {
            "name": r["name"],
            "description": (r.get("description") or "").strip(),
            "language": r.get("language"),
            "created": dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")),
            "pushed": r.get("pushed_at") or "",
        }
        for r in raw
        if not r.get("private") and not r.get("fork")
    ]


def languages(names: list[str], token: str) -> dict[str, int]:
    totals: dict[str, int] = defaultdict(int)
    for n in names:
        try:
            data, _ = api(f"/repos/{OWNER}/{n}/languages", token)
            for lang, size in data.items():
                totals[lang] += int(size)
        except Exception as e:
            print(f"warn: languages for {n}: {e}", file=sys.stderr)
    return dict(totals)


def latest_version(name: str, token: str) -> str | None:
    try:
        data, _ = api(f"/repos/{OWNER}/{name}/releases/latest", token)
        return data.get("tag_name")
    except Exception:
        return None


def calendar_from_page() -> tuple[int, list[tuple[str, int]]]:
    """Read the public contribution graph that GitHub shows on the profile."""
    req = urllib.request.Request(f"https://github.com/users/{OWNER}/contributions", headers={"User-Agent": "HisokaDrip-profile"})
    with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
        page = r.read().decode()
    ids = dict(re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="([^"]+)"', page))
    ids.update({d: i for i, d in re.findall(r'id="([^"]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', page)})
    tips = {}
    for for_id, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        m = re.match(r"\s*(\d+) contribution", text)
        tips[for_id] = int(m.group(1)) if m else 0
    days = sorted((d, tips.get(i, 0)) for d, i in ids.items())
    m = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
    total = int(m.group(1).replace(",", "")) if m else sum(c for _, c in days)
    return total, days


def calendar(token: str) -> tuple[int, list[tuple[str, int]]]:
    """Same numbers as the graph on the profile page (it also counts private work)."""
    try:
        total, days = calendar_from_page()
        if len(days) > 300:
            return total, days
        raise RuntimeError(f"only {len(days)} days found")
    except Exception as e:
        print(f"warn: public graph failed ({e}); using the API instead", file=sys.stderr)
        return calendar_graphql(token)


def calendar_graphql(token: str) -> tuple[int, list[tuple[str, int]]]:
    q = (
        "query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{"
        "totalContributions weeks{contributionDays{date contributionCount}}}}}}"
    )
    data, _ = _request("https://api.github.com/graphql", token, {"query": q, "variables": {"login": OWNER}})
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], days


# ---------------------------------------------------------------- helpers

def streaks(days: list[tuple[str, int]]) -> tuple[int, int]:
    """(longest, current). Today not having commits yet doesn't break the current streak."""
    longest = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    cur = 0
    for i, (_, c) in enumerate(reversed(days)):
        if c > 0:
            cur += 1
        elif i == 0:
            continue
        else:
            break
    return longest, cur


def lang_label(name: str | None) -> str:
    if not name:
        return "Code"
    return "Jupyter" if name == "Jupyter Notebook" else name


def lang_shares(totals: dict[str, int], top: int = 6) -> list[tuple[str, int]]:
    total = sum(totals.values()) or 1
    items = sorted(totals.items(), key=lambda kv: -kv[1])
    named, other = [], 0.0
    for name, size in items:
        share = size / total
        if len(named) < top and share >= 0.01 and name not in ("Procfile", "Batchfile", "PowerShell", "Dockerfile"):
            named.append((lang_label(name), share))
        else:
            other += share
    parts = named + ([("other", other)] if other > 0.004 else [])
    raw = [(n, 100 * s) for n, s in parts]
    floors = [(n, int(v)) for n, v in raw]
    left = 100 - sum(v for _, v in floors)
    order = sorted(range(len(raw)), key=lambda i: raw[i][1] - floors[i][1], reverse=True)
    counts = [v for _, v in floors]
    for i in order[:left]:
        counts[i] += 1
    return [(floors[i][0], counts[i]) for i in range(len(floors)) if counts[i] > 0]


def md_escape(s: str) -> str:
    for ch in "\\`*_[]<>|":
        s = s.replace(ch, "\\" + ch)
    return s


def html_attr(s: str) -> str:
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- README pieces

def picture(name: str, alt: str, base: str = "assets", phone: bool = True, width: str = "100%") -> str:
    """One picture in all its versions. The browser takes the first line that fits.

    People can also pick a light or dark GitHub that differs from their computer.
    For them GitHub rewrites every line that says "prefers-color-scheme: light":
    it always fits on a light GitHub, and never on a dark one. That is why the big
    light picture has to be the first of those lines.
    """
    light = "(prefers-color-scheme: light)"
    rows = [(light, "light", "")]
    if phone:
        rows = [(f"(min-width: 601px) and {light}", "light", ""), (light, "light", "-phone"), ("(max-width: 600px)", "dark", "-phone")]
    lines = "".join(f'<source media="{when}" srcset="{base}/{mode}/{name}{end}.svg">' for when, mode, end in rows)
    return f'<picture>{lines}<img src="{base}/dark/{name}.svg" width="{width}" alt="{html_attr(alt)}"></picture>'


def heading(key: str, anchor: str) -> list[str]:
    pic = picture("h-" + key, look.heading_alt(key))
    return [f'<h3 align="center" id="{anchor}"><a href="#{anchor}">{pic}</a></h3>', ""]


def centered(*rows: str) -> list[str]:
    return ['<p align="center">', *rows, "</p>", ""]


def by_month(days) -> list[tuple[str, int]]:
    out: dict[str, int] = {}
    for d, c in days:
        out[d[:7]] = out.get(d[:7], 0) + c
    return [(dt.date.fromisoformat(m + "-01").strftime("%B %Y"), c) for m, c in out.items() if c]


def in_words(n: int) -> str:
    return ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")[n] if n < 10 else str(n)


def film_year(days, out: Path) -> dict | None:
    """Film the year with the engine. If anything goes wrong, the page keeps the last good pictures."""
    try:
        import year
        return year.film(days, kit.RENDER_LIVE)
    except Exception as e:  # noqa: BLE001
        print(f"the year could not be filmed today: {e!r}", file=sys.stderr)
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="live", help="folder for the pictures that change")
    ap.add_argument("--fixed", action="store_true", help="also rebuild the pictures that never change")
    ap.add_argument("--readme", action="store_true", help="write README.md even if only the numbers moved")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    token = _token()
    if not token:
        print("no GitHub token", file=sys.stderr)
        return 1
    repos = public_repos(token)
    if not repos:
        print("GitHub returned no public repos", file=sys.stderr)
        return 1
    by = {r["name"]: r for r in repos}
    total, days = calendar(token)
    longest, _ = streaks(days)
    langs = lang_shares(languages([r["name"] for r in repos], token))
    peak_day, peak = max(days, key=lambda t: (t[1], t[0]))
    pd = dt.date.fromisoformat(peak_day)
    today = dt.datetime.now(dt.timezone.utc).date()

    apps = [dict(name=n, kind=k, lang=l, text=t, version=latest_version(n, token)) for n, k, l, t in APPS if n in by]
    big, small = [a for a in apps if a["name"] in BIG], [a for a in apps if a["name"] not in BIG]
    projects = [n for n in PROJECTS if n in by]
    shown = {a["name"] for a in apps} | set(projects) | HIDDEN
    rest = [r for r in repos if r["name"] not in shown and r["description"]]

    # ---- pictures
    if args.fixed:
        look.build_fixed()
    marks = film_year(days, out)
    stats = dict(total=total, longest=longest, repos=len(repos), apps=len(apps), peak=f"{peak} on {pd.day} {kit.MONTHS[pd.month - 1]}", marks=marks)

    def save(mode: str, name: str, svg: str) -> None:
        (out / mode).mkdir(parents=True, exist_ok=True)
        (out / mode / f"{name}.svg").write_text(svg, encoding="utf-8")

    for p in kit.THEMES:
        m = p["mode"]
        for end, phone in look.SIZES:
            if marks:
                save(m, f"year{end}", look.year(p, stats, phone))
            save(m, f"languages{end}", look.languages(p, langs, phone))
            for a in big:
                save(m, f"app-{a['name']}{end}", look.app_wide(p, a, phone))
        for a in small:
            save(m, f"app-{a['name']}", look.app_card(p, a))
        for n in projects:
            save(m, f"project-{n}", look.project_card(p, n, PROJECTS[n][0], lang_label(by[n]["language"]), by[n]["pushed"]))

    # ---- words
    link = lambda n, inner: f'<a href="{SITE}/{n}">{inner}</a>'
    app_alt = lambda a: f"{a['name']}, {a['kind']} in {a['lang']}{', ' + a['version'] if a['version'] else ''}. {a['text']} The picture shows the real app on a giant screen standing in the desert.{ON_SCREEN.get(a['name'], '')}"
    L: list[str] = []
    L += centered(f'<a href="{FILM}">' + picture("hero", look.ALT["hero"]) + "</a>")
    L += centered("I am a <b>freelance developer</b> with BMYTech, aiming for <b>Forward Deployed Engineer</b>.<br>",
                  "That means I build the software next to the people who will use it.<br>",
                  f"I have shipped {in_words(len(apps))} apps, and I rebuild hard things from scratch to learn how they work.")
    places = [("how-i-work", "How I work"), ("apps", "Apps"), ("from-scratch", "From scratch"), ("toolkit", "Toolkit"), ("the-year", "The year"), ("plain-text", "Plain text")]
    L += centered("&nbsp;&nbsp;·&nbsp;\n".join(f'<a href="#{a}">{t.replace(" ", "&nbsp;")}</a>' for a, t in places))
    L += heading("work", "how-i-work") + centered(picture("work", look.work_alt()))
    L += heading("apps", "apps")
    for a in big:
        L += centered(link(a["name"], picture("app-" + a["name"], app_alt(a), LIVE)))
    L += centered(*[link(a["name"], picture("app-" + a["name"], app_alt(a), LIVE, phone=False, width="412")) for a in small])
    L += heading("projects", "from-scratch")
    L += centered(*[link(n, picture("project-" + n, f"{n}. {PROJECTS[n][0]} {PROJECTS[n][1]}", LIVE, phone=False, width="412")) for n in projects])
    if rest:
        L += ["<details>", f"<summary><b>{len(rest)} more projects</b></summary>", "<br>", ""]
        L += [f"- **[{md_escape(r['name'])}]({SITE}/{r['name']})** · {lang_label(r['language'])} · {md_escape(r['description'])}" for r in rest]
        L += ["", "</details>", ""]
    L += heading("tools", "toolkit") + centered(picture("tools", look.tools_alt()))
    L += heading("year", "the-year")
    L += centered(picture("year", "The last 12 months as a desert at sunset. Every day with commits is a pile of sand, taller on busier days. "
                                  "The picture is redrawn every day; the numbers are in the plain text version below.", LIVE))
    L += centered(picture("languages", "Languages across my public repos. The shares are in the plain text version below.", LIVE))
    L += centered(picture("stone", look.ALT["stone"]))
    L += centered(f'<a href="{SITE}/{OWNER}/tree/main/engine">' + picture("footer", look.ALT["footer"]) + "</a>")

    # ---- the same page for screen readers and search
    months = by_month(days)
    L += ['<details id="plain-text">', "<summary><b>Read this page as plain text</b></summary>", "", "#### Mazy, freelance developer, aiming for Forward Deployed Engineer", "",
          "I go where the problem is, build the fix, and stay until it works. I freelance with BMYTech, "
          "building the software next to the people who will use it.", "",
          "- B.Tech in Computer Science (AI & ML), class of 2027", "- AWS Certified Solutions Architect – Associate", "- Kerala, India", "",
          "#### How I work", ""]
    L += [f"{i + 1}. **{t}.** {s}" for i, (t, s) in enumerate(look.STEPS)]
    L += ["", "#### Apps you can download", ""]
    L += [f"- **[{a['name']}]({SITE}/{a['name']})** · {a['kind']}, {a['lang']}{', ' + a['version'] if a['version'] else ''} · {a['text']}" for a in apps]
    L += ["", "#### Built from scratch", ""]
    L += [f"- **[{n}]({SITE}/{n})** · {PROJECTS[n][0]} {PROJECTS[n][1]}" for n in projects]
    L += ["", "#### Toolkit", ""] + [f"- {t}: {', '.join(i)}" for t, i in look.TOOLS]
    L += ["", "#### The last 12 months", "", "<!-- numbers -->",
          f"As of {today.day} {today:%B %Y}: {total:,} contributions, {len(repos)} public repos, {len(apps)} apps. "
          f"Longest run of days in a row: {longest}. Busiest day: {pd.day} {pd:%B %Y}, with {peak}.", "",
          "By month: " + ", ".join(f"{m} {c}" for m, c in months) + ".", "",
          "Languages: " + ", ".join(f"{n} {v}%" for n, v in langs) + ".", "<!-- /numbers -->", "", "</details>", ""]
    new = "\n".join(L)
    old = README.read_text(encoding="utf-8") if README.exists() else ""
    still = lambda s: re.sub(r"<!-- numbers -->.*?<!-- /numbers -->", "", s, flags=re.S)
    if args.readme or still(new) != still(old) or (today.weekday() == 0 and new != old):
        README.write_text(new, encoding="utf-8")
        print("README.md written")
    print(f"repos={len(repos)} apps={len(apps)} projects={len(projects)} more={len(rest)} contributions={total} longest={longest} year={'filmed' if marks else 'kept'} langs={langs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
