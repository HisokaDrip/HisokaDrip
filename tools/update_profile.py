#!/usr/bin/env python3
"""Rebuild the whole profile page: theme pictures (tools/theme.py), app and
project cards, numbers, and README, from the GitHub API.

Daily / from-scratch projects are public, non-fork Python repos created on or
after 2026-10-23, excluding the profile repo and a small denylist. The newest
MAIN_LIMIT of those go in the projects grid; the rest go under "More",
Other Cases, followed by a fixed list of featured older repos.
"""
from __future__ import annotations

import json
import os
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
README = ROOT / "README.md"
OWNER = "HisokaDrip"
DAILY_START = datetime(2026, 10, 23, tzinfo=timezone.utc)
MAIN_LIMIT = 12
NOT_DAILY = {
    "HisokaDrip",
    "leetcode-solutions",
}
FEATURED_OTHER = [
    "side-projects",
    "leetcode-solutions",
]
FEATURED_META = {
    "side-projects": {
        "desc": ["small one-folder projects (go, rust)"],
        "lang": "Go / Rust",
    },
    "leetcode-solutions": {
        "desc": ["my accepted leetcode solutions in python"],
        "lang": "Python",
    },
    "TourismAi": {"desc": ["python project"], "lang": "Python"},
    "The-Bridge": {"desc": ["python project"], "lang": "Python"},
    "Ai-Scavenger-Hunt": {"desc": ["python project"], "lang": "Python"},
    "ML-Mini-Project": {"desc": ["notebook project"], "lang": "Jupyter"},
    "Algorithm-Lab": {"desc": ["python project"], "lang": "Python"},
}

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import (  # noqa: E402
    BG, PANEL, PANEL2, LINE, WASHI, DIM, MUTED, SHU, SAKURA, GOLD, SANS, SERIF, MONO,
    LANG_COLORS, xml, text_w, svg, write as _write_asset, heading as _heading, hanko,
    seigaiha, build_static,
)

# The apps people can download and use, shown first.
APPS = [
    ("SpaceGoat", "Windows app", "Go", "See what is filling your disk, then clean it: storage map, junk, duplicates."),
    ("SpaceGoat-Mobile", "Android app", "Kotlin", "The same for your phone: storage map, junk, copies and app sizes."),
    ("Gobble", "Windows app", "Go", "Extract big .zip and .rar files without needing double the space."),
    ("RigTune", "Windows app", "C#", "A PC optimizer that shows every change first and can undo it."),
    ("OptiToggle", "Windows app", "C#", "Windows 11 performance tweaks with one-click rollback."),
]

# ---------------------------------------------------------------------------
# GitHub API
# ---------------------------------------------------------------------------

def _token() -> str | None:
    for key in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(key):
            return os.environ[key]
    try:
        return subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    except Exception:
        return None


def _api(path: str, token: str, retries: int = 3) -> object:
    url = path if path.startswith("http") else f"https://api.github.com{path}"
    last_err = None
    for attempt in range(retries):
        req = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "HisokaDrip-profile-updater",
                "X-GitHub-Api-Version": "2022-11-28",
                "Authorization": f"Bearer {token}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as resp:
                body = resp.read()
                link = resp.headers.get("Link", "")
                data = json.loads(body.decode("utf-8"))
                return data, link
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (502, 503, 429) and attempt + 1 < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            if attempt + 1 < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
    raise last_err


def _pages(path: str, token: str) -> list:
    items = []
    url = path
    while url:
        data, link = _api(url, token)
        if not isinstance(data, list):
            raise RuntimeError(f"expected a list from {url}, got {type(data)}")
        items.extend(data)
        nxt = None
        for part in link.split(","):
            if 'rel="next"' in part:
                nxt = part.split(";")[0].strip().strip("<>")
        url = nxt
    return items


def fetch_public_repos(token: str) -> list[dict]:
    raw = _pages(f"/users/{OWNER}/repos?per_page=100&type=public&sort=created&direction=desc", token)
    repos = []
    for r in raw:
        if r.get("private") or r.get("fork"):
            continue
        created = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        lang = r.get("language")
        repos.append(
            {
                "name": r["name"],
                "description": (r.get("description") or "").strip(),
                "language": lang,
                "created": created,
            }
        )
    return repos


def fetch_languages(names: list[str], token: str) -> dict[str, int]:
    totals: dict[str, int] = defaultdict(int)
    failures = 0
    for name in names:
        try:
            data, _ = _api(f"/repos/{OWNER}/{name}/languages", token)
            if not isinstance(data, dict):
                raise RuntimeError(f"bad languages payload for {name}")
            for lang, bytes_ in data.items():
                totals[lang] += int(bytes_)
        except Exception as e:
            failures += 1
            print(f"warn: languages for {name}: {e}", file=sys.stderr)
            if failures > max(3, len(names) // 3):
                raise RuntimeError("too many language API failures; aborting") from e
    return dict(totals)


# ---------------------------------------------------------------------------
# Classification and copy
# ---------------------------------------------------------------------------

def is_daily(repo: dict) -> bool:
    if repo["name"] in NOT_DAILY:
        return False
    if repo["created"] < DAILY_START:
        return False
    if not repo["description"]:
        return False
    # Daily repos are from-scratch Python projects.
    if repo["language"] and repo["language"] != "Python":
        return False
    return True


def wrap_desc(text: str, width: int = 52, max_lines: int = 2) -> list[str]:
    text = " ".join(text.split())
    if text.endswith(".") and not text.endswith("..."):
        text = text[:-1]
    for art in ("A ", "An "):
        if text.startswith(art):
            text = text[len(art):]
            text = text[0].upper() + text[1:]
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = w if not cur else f"{cur} {w}"
        if len(trial) <= width:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = w
    if cur:
        lines.append(cur)
    if not lines:
        return [""]
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    # fold leftover words into the last line, then ellipsize
    extra = " ".join(lines[max_lines:])
    last = kept[-1] + " " + extra
    if len(last) > width:
        last = last[: width - 1].rstrip()
        last = last.rsplit(" ", 1)[0] if " " in last else last
        last = last.rstrip(" ,;:-") + "…"
    kept[-1] = last
    return kept


def lang_label(name: str | None, fallback: str | None = None) -> str:
    if fallback:
        return fallback
    if not name:
        return "Code"
    if name == "Jupyter Notebook":
        return "Jupyter"
    return name


# ---------------------------------------------------------------------------
# Cards, headings, numbers, README
# ---------------------------------------------------------------------------

def write(name: str, s: str) -> None:
    _write_asset(name, s)


def card(name: str, idx: int, desc: list[str], lang: str, kind: str = "", accent: str = SHU) -> str:
    W, H = 430, 120
    begin = round(idx * 0.9 % 8, 1)
    defs = (
        seigaiha("wv", "#1d2236", r=11)
        + '<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>'
        '<mask id="m"><rect x="250" width="180" height="120" fill="url(#fade)"/></mask>'
        '<clipPath id="cp"><rect x="1" y="1" width="428" height="118" rx="12"/></clipPath>'
    )
    b = [f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{PANEL}" stroke="{LINE}"/>']
    b.append(f'<g clip-path="url(#cp)"><rect width="{W}" height="{H}" fill="url(#wv)" mask="url(#m)" opacity="0.9"/>')
    # a slow light sweep
    b.append(
        f'<rect x="-140" y="0" width="90" height="{H}" fill="#fff" opacity="0.03" transform="skewX(-20)">'
        f'<animate attributeName="x" values="-140;-140;{W + 90}" keyTimes="0;0.75;1" dur="10s" begin="{begin}s" repeatCount="indefinite"/></rect></g>'
    )
    b.append(f'<rect x="1" y="22" width="4" height="52" rx="2" fill="{accent}"/>')
    b.append(f'<circle cx="{W - 30}" cy="26" r="9" fill="{accent}"/>')
    label = f"No.{idx + 1:02d}" if not kind else kind.upper()
    b.append(
        f'<text x="{W - 48}" y="30" font-family="{SANS}" font-size="10" fill="{MUTED}" text-anchor="end" letter-spacing="2">{xml(label)}</text>'
    )
    b.append(
        f'<text x="22" y="38" font-family="{SERIF}" font-size="18" font-weight="bold" fill="{WASHI}">{xml(name)}</text>'
    )
    for i, line in enumerate(desc):
        b.append(f'<text x="22" y="{62 + i * 17}" font-family="{SANS}" font-size="12.5" fill="{DIM}">{xml(line)}</text>')
    col = LANG_COLORS.get(lang, LANG_COLORS["other"])
    lw = text_w(lang, 11) + 34
    lx = 22
    b.append(f'<rect x="{lx}" y="{H - 30}" width="{lw:.0f}" height="20" rx="10" fill="{PANEL2}" stroke="{LINE}"/>')
    b.append(f'<circle cx="{lx + 12}" cy="{H - 20}" r="4" fill="{col}"/>')
    b.append(f'<text x="{lx + 22}" y="{H - 16}" font-family="{SANS}" font-size="11" fill="{WASHI}">{xml(lang)}</text>')
    if kind:
        b.append(
            f'<text x="{W - 22}" y="{H - 16}" font-family="{SANS}" font-size="11" fill="{accent}" text-anchor="end" '
            f'letter-spacing="1">OPEN  →</text>'
        )
    title = f"{name}: {' '.join(desc)} ({lang})"
    return svg(W, H, "".join(b), defs, bg="none", title=title)


def heading(fname: str, title: str, kanji: str, label: str) -> None:
    _heading(fname, title, kanji, label)


def largest_remainder(parts: list[tuple[str, float]], n: int = 100) -> list[tuple[str, int]]:
    raw = [(name, n * share) for name, share in parts]
    floors = [(name, int(v)) for name, v in raw]
    leftover = n - sum(v for _, v in floors)
    order = sorted(range(len(raw)), key=lambda i: raw[i][1] - floors[i][1], reverse=True)
    counts = [v for _, v in floors]
    for i in order[:leftover]:
        counts[i] += 1
    return [(floors[i][0], counts[i]) for i in range(len(floors)) if counts[i] > 0]


def stats_svg(public_count: int, daily_count: int, app_count: int, lang_bytes: dict[str, int]):
    W, H = 880, 230
    b = []
    boxes = [
        (str(public_count), "PUBLIC REPOS", "庫"),
        (str(daily_count), "BUILT FROM SCRATCH", "創"),
        (str(app_count), "APPS YOU CAN USE", "作"),
    ]
    for i, (num, lab, kan) in enumerate(boxes):
        bx, bw = 24 + i * 282, 268
        b.append(f'<rect x="{bx}" y="14" width="{bw}" height="100" rx="12" fill="{PANEL}" stroke="{LINE}"/>')
        b.append(
            f'<text x="{bx + bw - 22}" y="96" font-family="{SERIF}" font-size="64" fill="{WASHI}" opacity="0.06" '
            f'text-anchor="end">{kan}</text>'
        )
        b.append(
            f'<text x="{bx + bw / 2}" y="70" font-family="{SERIF}" font-size="38" font-weight="bold" fill="{WASHI}" '
            f'text-anchor="middle">{xml(num)}</text>'
        )
        b.append(f'<rect x="{bx + bw / 2 - 14}" y="80" width="28" height="2" rx="1" fill="{SHU}"/>')
        b.append(
            f'<text x="{bx + bw / 2}" y="100" font-family="{SANS}" font-size="11" fill="{DIM}" text-anchor="middle" '
            f'letter-spacing="2">{lab}</text>'
        )

    total = sum(lang_bytes.values()) or 1
    items = sorted(lang_bytes.items(), key=lambda kv: -kv[1])
    named, other = [], 0.0
    for name, bytes_ in items:
        label = "Jupyter" if name == "Jupyter Notebook" else name
        share = bytes_ / total
        if len(named) < 5 and share >= 0.008 and label not in ("Procfile",):
            named.append((label, share))
        else:
            other += share
    parts = named + ([("other", other)] if other > 0 else [])
    langs = [(name, pct, LANG_COLORS.get(name, LANG_COLORS["other"])) for name, pct in largest_remainder(parts)]

    b.append(f'<text x="24" y="146" font-family="{SANS}" font-size="11" fill="{MUTED}" letter-spacing="2">LANGUAGES</text>')
    bx, bw, by = 24, 832, 156
    b.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="14" rx="7" fill="{PANEL}"/>')
    b.append(f'<clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="14" rx="7"/></clipPath><g clip-path="url(#bar)">')
    x = bx
    for name, p, col in langs:
        w = bw * p / 100
        b.append(f'<rect x="{x:.1f}" y="{by}" width="{max(w - 2, 1):.1f}" height="14" fill="{col}"/>')
        x += w
    b.append("</g>")
    x = 24
    for name, p, col in langs:
        lab = f"{name} {p}%"
        b.append(
            f'<circle cx="{x + 5}" cy="{by + 40}" r="5" fill="{col}"/>'
            f'<text x="{x + 16}" y="{by + 45}" font-family="{SANS}" font-size="13" fill="{DIM}">{xml(lab)}</text>'
        )
        x += 16 + text_w(lab, 13) + 28
    title = (
        f"{public_count} public repos, {daily_count} built from scratch, {app_count} apps. Languages: "
        + ", ".join(f"{n} {p}%" for n, p, _ in langs)
    )
    return svg(W, H, "".join(b), bg="none", title=title), langs


def card_links(names: list[str], alts: dict[str, str], href: dict[str, str] | None = None) -> str:
    lines = ['<p align="center">']
    for n in names:
        url = (href or {}).get(n, f"https://github.com/{OWNER}/{n}")
        lines.append(f'<a href="{url}"><img src="assets/card-{n}.svg" width="49%" alt="{xml(alts[n])}"/></a>')
    lines.append("</p>")
    return "\n".join(lines)


def img(src: str, alt: str) -> str:
    return f'<p align="center"><img src="{src}" width="100%" alt="{xml(alt)}"/></p>'


def update_readme(apps: list[str], main: list[str], other: list[str], alts: dict[str, str], stats_alt: str) -> None:
    from theme import SKILLS
    lines_txt = [l.strip() for l in (ROOT / "typing.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    skills_alt = "Skills. " + " ".join(f"{l}: {', '.join(i)}." for l, i in SKILLS)
    parts = [
        img("assets/banner.svg", "Mazy (HisokaDrip). AI and ML student who builds Windows and Android apps. Kerala, India. Bahi Labs."),
        img("assets/typing.svg", " · ".join(lines_txt)),
        "",
        img("assets/h-apps.svg", "Apps: download and use"),
        card_links(apps, alts),
        "",
        img("assets/h-projects.svg", "Projects built from scratch"),
        card_links(main, alts),
        "",
        img("assets/h-stack.svg", "Tools I use"),
        img("assets/skills.svg", skills_alt),
        "",
        img("assets/h-stats.svg", "By the numbers"),
        img("assets/stats.svg", stats_alt),
        "",
        img("assets/h-snake.svg", "A year of commits"),
        img(
            "https://raw.githubusercontent.com/HisokaDrip/HisokaDrip/output/github-snake-dark.svg",
            "Contribution graph being eaten by a snake",
        ),
        "",
    ]
    if other:
        parts += [img("assets/h-other.svg", "More projects"), card_links(other, alts), ""]
    parts.append(img("assets/footer.svg", "Fall seven times, stand up eight."))
    README.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> int:
    token = _token()
    if not token:
        print("no GitHub token (GITHUB_TOKEN / gh auth token)", file=sys.stderr)
        return 1
    repos = fetch_public_repos(token)
    if not repos:
        print("GitHub returned no public repos", file=sys.stderr)
        return 1
    public_count = len(repos)
    daily = [r for r in repos if is_daily(r)]
    daily.sort(key=lambda r: r["created"], reverse=True)
    if not daily:
        print("no daily repos matched; aborting so we don't wipe the grid", file=sys.stderr)
        return 1

    by_name = {r["name"]: r for r in repos}
    main_repos = daily[:MAIN_LIMIT]
    overflow = daily[MAIN_LIMIT:]
    other_names = [r["name"] for r in overflow] + [n for n in FEATURED_OTHER if n in by_name]
    main_names = [r["name"] for r in main_repos]

    lang_bytes = fetch_languages([r["name"] for r in repos], token)
    if not lang_bytes:
        print("language totals were empty; aborting", file=sys.stderr)
        return 1

    ASSETS.mkdir(exist_ok=True)
    build_static()
    alts: dict[str, str] = {}

    def emit(name: str, idx: int) -> None:
        repo = by_name[name]
        meta = FEATURED_META.get(name, {})
        desc = meta.get("desc") or wrap_desc(repo["description"] or name)
        lang = meta.get("lang") or lang_label(repo["language"])
        write(f"card-{name}.svg", card(name, idx, desc, lang))
        alts[name] = f"{name}: {' '.join(desc)} ({lang})"
        print(f"  No.{idx + 1:02d}  {name:40}  {desc}")

    app_names = []
    for i, (name, kind, lang, text) in enumerate(APPS):
        if name not in by_name:
            print(f"warn: app {name} is not a public repo; skipped", file=sys.stderr)
            continue
        desc = wrap_desc(text)
        write(f"card-{name}.svg", card(name, i, desc, lang, kind=kind, accent=SAKURA))
        alts[name] = f"{name}, {kind} in {lang}: {text}"
        app_names.append(name)

    print(f"public={public_count}  from-scratch={len(daily)}  main={len(main_names)}  other={len(other_names)}")
    for i, n in enumerate(main_names):
        emit(n, i)
    for i, n in enumerate(other_names):
        emit(n, len(main_names) + i)

    heading("h-projects.svg", "PROJECTS", "創", f"つくる · {len(main_names)} BUILT FROM SCRATCH")
    heading("h-other.svg", "MORE", "他", "ほか · OLDER AND SMALLER")
    svg_text, langs = stats_svg(public_count, len(daily), len(app_names), lang_bytes)
    write("stats.svg", svg_text)
    stats_alt = (
        f"{public_count} public repos, {len(daily)} built from scratch, {len(app_names)} apps. Languages: "
        + ", ".join(f"{n} {p}%" for n, p, _ in langs)
    )
    print("languages:", ", ".join(f"{n} {p}%" for n, p, _ in langs))

    update_readme(app_names, main_names, other_names, alts, stats_alt)

    referenced = {f"card-{n}.svg" for n in (app_names + main_names + other_names)}
    for path in ASSETS.glob("card-*.svg"):
        if path.name not in referenced:
            path.unlink()
            print(f"removed stale {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
