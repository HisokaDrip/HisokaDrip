#!/usr/bin/env python3
"""Rebuild the whole profile page from GitHub data: app and project cards,
numbers, the contribution calendar and README.md, in a night (dark mode) and
a day (light mode) version. The pictures that don't need data come from
tools/theme.py.

Runs every day in .github/workflows/profile.yml.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import theme  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
README = ROOT / "README.md"
OWNER = "HisokaDrip"
SITE = f"https://github.com/{OWNER}"

# Apps people can download and use. The first one gets the wide card.
APPS = [
    ("SpaceGoat", "Windows app", "Go",
     "See what is filling your disk, then clean it up: a storage map, a junk cleaner, a duplicate finder and a biggest-files list. One small .exe."),
    ("SpaceGoat-Mobile", "Android app", "Kotlin",
     "The same for your phone: a storage map, junk, copies, and how much space each app uses."),
    ("Gobble", "Windows app", "Go",
     "Extract big .zip and .rar files without needing double the space: it frees the archive as it goes."),
    ("RigTune", "Windows app", "C#",
     "A PC optimizer that shows every change before it happens, and can undo what it changed."),
    ("OptiToggle", "Windows app", "C#",
     "Windows 11 performance tweaks that adapt to your hardware, with one-click rollback."),
]

# Projects shown as cards, in this order. Everything else goes in the list below them.
FEATURED = ["tiny-sql-engine", "ndgrad", "raft-kv-simulator", "git-from-scratch", "taintline", "cdcl-sat-solver"]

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
    """Backup: read the public contribution graph that GitHub shows on the profile."""
    import re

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


def picture(name: str, alt: str, width: str = "100%") -> str:
    return (
        "<picture>"
        f'<source media="(prefers-color-scheme: dark)" srcset="assets/dark/{name}.svg">'
        f'<source media="(prefers-color-scheme: light)" srcset="assets/light/{name}.svg">'
        f'<img src="assets/dark/{name}.svg" width="{width}" alt="{html_attr(alt)}">'
        "</picture>"
    )


def heading_html(key: str) -> str:
    title, _, _, en = theme.HEADINGS[key]
    return f'<h3 align="center">{picture("h-" + key, f"{title}: {en.capitalize()}")}</h3>'


# ---------------------------------------------------------------- main

def main() -> int:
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
    longest, current = streaks(days)
    lang_totals = languages([r["name"] for r in repos], token)
    langs = lang_shares(lang_totals)

    apps = [a for a in APPS if a[0] in by]
    featured = [n for n in FEATURED if n in by]
    app_names = {a[0] for a in apps}
    rest = [
        r for r in repos
        if r["name"] not in app_names and r["name"] not in featured and r["name"] not in HIDDEN and r["description"]
    ]
    # fill up the cards if a featured repo disappeared
    for r in rest[:]:
        if len(featured) >= 6:
            break
        if r["language"] == "Python":
            featured.append(r["name"])
            rest.remove(r)

    theme.build_static()
    alts: dict[str, str] = {}
    versions = {name: latest_version(name, token) for name, *_ in apps}
    for p in theme.THEMES:
        m = p["mode"]
        for i, (name, kind, lang, text) in enumerate(apps):
            icon = ASSETS / "icons" / f"{name}.png"
            uri = theme.icon_data(icon) if icon.exists() else None
            theme.write(f"{m}/card-{name}.svg", theme.app_card(p, name, kind, lang, text, uri, versions[name], i, wide=(i == 0)))
        for i, name in enumerate(featured):
            r = by[name]
            theme.write(f"{m}/card-{name}.svg", theme.project_card(p, name, r["description"] or name, lang_label(r["language"]), i))
        tiles = [
            (f"{total:,}", "", "CONTRIBUTIONS THIS YEAR", "年"),
            (str(longest), "days", "LONGEST STREAK", "連"),
            (str(len(repos)), "", "PUBLIC REPOS", "庫"),
            (str(len(apps)), "", "APPS YOU CAN USE", "作"),
        ]
        theme.write(f"{m}/numbers.svg", theme.numbers(p, tiles, langs))
        theme.write(f"{m}/activity.svg", theme.activity(p, days, total))

    for i, (name, kind, lang, text) in enumerate(apps):
        v = f", version {versions[name]}" if versions[name] else ""
        alts[name] = f"{name}: {kind} in {lang}{v}. {text}"
    for name in featured:
        r = by[name]
        alts[name] = f"{name} ({lang_label(r['language'])}): {r['description']}"

    busiest = max(days, key=lambda t: t[1]) if days else ("", 0)
    numbers_alt = (
        f"{total:,} contributions in the last year. Longest streak: {longest} days. Current streak: {current} days. "
        f"{len(repos)} public repositories. {len(apps)} apps. Languages: " + ", ".join(f"{n} {pc}%" for n, pc in langs) + "."
    )
    activity_alt = (
        f"Contribution calendar for the last year: {total:,} contributions. "
        f"Busiest day: {busiest[1]} contributions on {busiest[0]}."
    )

    musashi_alt = (
        "A line from Miyamoto Musashi's The Book of Five Rings, 1645: 千日の稽古を鍛とし、万日の稽古を錬とす. "
        "In English: a thousand days of practice to forge, ten thousand days to polish. "
        "Shown as an ink painting of misty mountains, a brush circle around the moon or sun, and a lone traveller in a straw hat."
    )

    def cards(names: list[str], width: str = "49%", link=lambda n: f"{SITE}/{n}") -> str:
        return "\n".join(f'<a href="{link(n)}">{picture("card-" + n, alts[n], width)}</a>' for n in names)

    lines = [
        '<p align="center">',
        picture("hero", "Mazy (HisokaDrip): AI and ML student who builds Windows and Android apps. Kerala, India. "
                "Freelance with BMYTech. The banner shows Mount Fuji with a pagoda, a lake and falling cherry blossoms: "
                "at night under a full moon in dark mode, and in daytime under a red sun in light mode."),
        "</p>",
        "",
        f'<p align="center">{picture("about", "About Mazy. " + " ".join(f"{l.title()}: {v}." for _, l, v in theme.ABOUT_ROWS))}</p>',
        "",
        heading_html("apps"),
        "",
        '<p align="center">',
        cards([apps[0][0]], "100%"),
        "</p>",
        '<p align="center">',
        cards([a[0] for a in apps[1:]]),
        "</p>",
        "",
        heading_html("projects"),
        "",
        '<p align="center">',
        cards(featured),
        "</p>",
        "",
    ]
    if rest:
        lines += [
            "<details>",
            f"<summary><b>More projects ({len(rest)})</b></summary>",
            "<br>",
            "",
        ]
        for r in rest:
            lang = lang_label(r["language"])
            lines.append(f"- **[{md_escape(r['name'])}]({SITE}/{r['name']})** · {lang} · {md_escape(r['description'])}")
        lines += ["", "</details>", ""]
    tool_alt = "Toolbox. " + " ".join(
        f"{en.title()}: {', '.join(i.replace(' · ', ' with ') for i in items)}." for _, en, items in theme.TOOLBOX
    )
    lines += [
        heading_html("toolbox"),
        "",
        f'<p align="center">{picture("toolbox", tool_alt)}</p>',
        "",
        heading_html("numbers"),
        "",
        f'<p align="center">{picture("numbers", numbers_alt)}</p>',
        "",
        heading_html("activity"),
        "",
        f'<p align="center">{picture("activity", activity_alt)}</p>',
        "",
        f'<p align="center">{picture("musashi", musashi_alt)}</p>',
        "",
        f'<p align="center">{picture("footer", "A Japanese proverb: 七転び八起き, fall seven times, stand up eight.")}</p>',
        "",
    ]
    README.write_text("\n".join(lines), encoding="utf-8")

    keep = {f"card-{n}.svg" for n in [a[0] for a in apps] + featured}
    for m in ("dark", "light"):
        for path in (ASSETS / m).glob("card-*.svg"):
            if path.name not in keep:
                path.unlink()
    print(f"repos={len(repos)} apps={len(apps)} featured={len(featured)} more={len(rest)} "
          f"contributions={total} longest={longest} current={current} langs={langs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
