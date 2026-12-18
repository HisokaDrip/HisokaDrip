"""Japanese night theme for the profile: ink sky, red sun, Fuji, waves, sakura.

Shared colours and drawing helpers, plus the parts of the page that don't
need the GitHub API (banner, headings, skills, footer). Run it directly to
rebuild those:  python3 tools/theme.py
"""
from __future__ import annotations

import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# Traditional-feeling colours on a night ink background.
BG = "#0b0d14"       # sumi ink night
PANEL = "#121522"
PANEL2 = "#0e1019"
LINE = "#262a3d"
WASHI = "#efe6d6"    # paper
DIM = "#b9b2a5"
MUTED = "#6e6a78"
SHU = "#e0483e"      # vermilion
SAKURA = "#f4a7b9"
GOLD = "#d4a95a"
AI = "#6f8fd6"       # indigo, lightened for night
MATCHA = "#8fbf8f"

SANS = "'Inter','Segoe UI','Helvetica Neue','Noto Sans JP','Hiragino Sans','Yu Gothic',Arial,sans-serif"
SERIF = "'Noto Serif JP','Yu Mincho','Hiragino Mincho ProN','Georgia','Times New Roman',serif"
MONO = "'JetBrains Mono','Cascadia Code',Consolas,'DejaVu Sans Mono',monospace"

LANG_COLORS = {
    "Python": SHU,
    "JavaScript": GOLD,
    "Go": AI,
    "Kotlin": SAKURA,
    "C#": MATCHA,
    "HTML": WASHI,
    "TypeScript": "#7fb2c9",
    "Rust": "#b5764a",
    "C": "#9a94a8",
    "Jupyter": "#d97c3a",
    "other": "#4a4658",
}


def xml(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def text_w(s: str, size: float, k: float = 0.56) -> float:
    """Rough width of text in px (wide CJK characters count about double)."""
    import unicodedata
    return sum((1.75 if unicodedata.east_asian_width(c) in "WF" else 1) for c in s) * size * k


def svg(w: int, h: int, body: str, defs: str = "", bg: str = BG, title: str = "") -> str:
    t = f"<title>{xml(title)}</title>" if title else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
        f"{t}<defs>{defs}</defs><rect width=\"{w}\" height=\"{h}\" rx=\"14\" fill=\"{bg}\"/>{body}</svg>\n"
    )


def write(name: str, s: str) -> None:
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / name).write_text(s, encoding="utf-8")


# ---------------------------------------------------------------- motifs

def seigaiha(id: str = "wave", col: str = LINE, op: float = 1.0, r: float = 14) -> str:
    """The overlapping-circles wave pattern."""
    w, h = r * 2, r
    rings = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="none" stroke="{col}" stroke-width="1"/>'
        for cx, cy in ((r, h), (0, 0), (2 * r, 0), (0, 2 * h), (2 * r, 2 * h))
        for rr in (r * 0.95, r * 0.7, r * 0.45, r * 0.2)
    )
    fills = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.97}" fill="{BG}"/>' for cx, cy in ((0, 0), (2 * r, 0))
    )
    return (
        f'<pattern id="{id}" width="{w}" height="{2 * h}" patternUnits="userSpaceOnUse" opacity="{op}">'
        f"{fills}{rings}</pattern>"
    )


PETAL = "M0,-7 C4,-6 6,-2 4,3 C3,6 1,7 0,5 C-1,7 -3,6 -4,3 C-6,-2 -4,-6 0,-7 Z"


def petals(n: int, w: float, h: float, seed: int = 7, scale: float = 1.0, op: float = 0.85) -> str:
    """Cherry blossom petals drifting down and sideways, forever."""
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        x0 = rnd.uniform(-20, w)
        dur = rnd.uniform(9, 16)
        begin = -rnd.uniform(0, dur)
        drift = rnd.uniform(60, 160)
        s = rnd.uniform(0.6, 1.2) * scale
        col = SAKURA if rnd.random() < 0.8 else "#ffd3de"
        out.append(
            f'<g opacity="{op}"><path d="{PETAL}" fill="{col}">'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{x0:.0f} -12; {x0 + drift / 2:.0f} {h / 2:.0f}; {x0 + drift:.0f} {h + 12:.0f}" '
            f'dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="rotate" values="0;200;360" '
            f'dur="{dur / 2:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite" additive="sum"/>'
            f'<animateTransform attributeName="transform" type="scale" values="{s:.2f}" dur="1s" additive="sum"/>'
            f"</path></g>"
        )
    return "".join(out)


def hanko(x: float, y: float, size: float, chars: str, col: str = SHU, rot: float = -4) -> str:
    """A red name seal. 1, 2 or 4 characters."""
    fs = size * (0.62 if len(chars) == 1 else 0.40)
    body = [
        f'<rect x="{-size / 2}" y="{-size / 2}" width="{size}" height="{size}" rx="{size * 0.12}" fill="none" '
        f'stroke="{col}" stroke-width="{size * 0.07:.1f}"/>'
    ]
    if len(chars) == 1:
        body.append(
            f'<text x="0" y="{fs * 0.36:.1f}" font-family="{SERIF}" font-size="{fs:.0f}" font-weight="bold" '
            f'fill="{col}" text-anchor="middle">{chars}</text>'
        )
    else:
        # read top-to-bottom, right column first (traditional order)
        cols = [chars[: (len(chars) + 1) // 2], chars[(len(chars) + 1) // 2:]]
        for ci, colchars in enumerate(cols):
            cx = size * 0.2 if ci == 0 else -size * 0.2
            for ri, ch in enumerate(colchars):
                cy = -size * 0.18 + ri * size * 0.40 + fs * 0.36
                body.append(
                    f'<text x="{cx:.1f}" y="{cy:.1f}" font-family="{SERIF}" font-size="{fs:.0f}" '
                    f'font-weight="bold" fill="{col}" text-anchor="middle">{ch}</text>'
                )
    return f'<g transform="translate({x} {y}) rotate({rot})" opacity="0.92">{"".join(body)}</g>'


def fuji(cx: float, base: float, w: float, h: float) -> str:
    """Mount Fuji: dark body with a snow cap."""
    l, r, top = cx - w / 2, cx + w / 2, base - h
    body = (
        f"M{l},{base} C{cx - w * 0.30},{base - h * 0.25} {cx - w * 0.14},{top + h * 0.12} {cx - w * 0.07},{top} "
        f"L{cx + w * 0.07},{top} C{cx + w * 0.14},{top + h * 0.12} {cx + w * 0.30},{base - h * 0.25} {r},{base} Z"
    )
    sy = top + h * 0.30
    snow = (
        f"M{cx - w * 0.07},{top} L{cx + w * 0.07},{top} C{cx + w * 0.10},{top + h * 0.08} {cx + w * 0.135},{sy - h * 0.06} "
        f"{cx + w * 0.155},{sy} L{cx + w * 0.11},{sy - h * 0.06} L{cx + w * 0.075},{sy + h * 0.02} "
        f"L{cx + w * 0.035},{sy - h * 0.08} L{cx},{sy + h * 0.03} L{cx - w * 0.04},{sy - h * 0.07} "
        f"L{cx - w * 0.08},{sy + h * 0.01} L{cx - w * 0.115},{sy - h * 0.05} L{cx - w * 0.155},{sy} "
        f"C{cx - w * 0.135},{sy - h * 0.06} {cx - w * 0.10},{top + h * 0.08} {cx - w * 0.07},{top} Z"
    )
    return (
        f'<path d="{body}" fill="url(#mt)"/>'
        f'<path d="{snow}" fill="{WASHI}" opacity="0.92"/>'
    )


def torii(x: float, base: float, s: float, col: str = SHU) -> str:
    """A small shrine gate."""
    return (
        f'<g transform="translate({x} {base}) scale({s})" fill="{col}">'
        f'<path d="M-34,-62 Q0,-70 34,-62 L36,-56 Q0,-63 -36,-56 Z"/>'
        f'<rect x="-28" y="-50" width="56" height="5"/>'
        f'<rect x="-24" y="-58" width="6" height="58"/><rect x="18" y="-58" width="6" height="58"/>'
        f'<rect x="-3" y="-56" width="6" height="8"/></g>'
    )


# ---------------------------------------------------------------- pieces

def banner() -> str:
    W, H = 880, 280
    defs = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#0b0d14"/><stop offset="0.65" stop-color="#151a33"/>'
        '<stop offset="1" stop-color="#2a1d36"/></linearGradient>'
        '<linearGradient id="mt" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#3a4270"/><stop offset="1" stop-color="#12152a"/></linearGradient>'
        '<radialGradient id="sun" cx="0.5" cy="0.5" r="0.5">'
        f'<stop offset="0" stop-color="#ff6a55"/><stop offset="1" stop-color="{SHU}"/></radialGradient>'
        '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>'
        '<clipPath id="frame"><rect width="880" height="280" rx="14"/></clipPath>'
        + seigaiha("wave", "#2b3354", r=13)
    )
    rnd = random.Random(3)
    stars = "".join(
        f'<circle cx="{rnd.uniform(10, 870):.0f}" cy="{rnd.uniform(8, 150):.0f}" r="{rnd.choice((0.7, 0.9, 1.2))}" fill="{WASHI}" '
        f'opacity="{rnd.uniform(0.25, 0.7):.2f}">'
        f'<animate attributeName="opacity" values="0.15;0.8;0.15" dur="{rnd.uniform(3, 7):.1f}s" '
        f'begin="{-rnd.uniform(0, 7):.1f}s" repeatCount="indefinite"/></circle>'
        for _ in range(45)
    )
    b = [f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="url(#sky)"/>', stars]
    # sun with a soft glow
    b.append(f'<circle cx="690" cy="112" r="78" fill="{SHU}" opacity="0.35" filter="url(#glow)"/>')
    b.append(f'<circle cx="690" cy="112" r="66" fill="url(#sun)"/>')
    # cloud bands across the sun
    for y, x1, x2 in ((96, 600, 740), (122, 650, 800), (146, 590, 720)):
        b.append(f'<rect x="{x1}" y="{y}" width="{x2 - x1}" height="5" rx="2.5" fill="#151a33" opacity="0.75"/>')
    # far hills, Fuji, near hills
    b.append(f'<path d="M0,232 C120,212 220,226 330,214 C430,204 520,220 620,210 C720,200 800,214 880,206 L880,280 L0,280 Z" fill="#161b33"/>')
    b.append(fuji(690, 236, 420, 150))
    b.append(torii(520, 238, 0.55))
    b.append(f'<path d="M0,246 C160,236 300,248 440,240 C580,232 720,246 880,238 L880,280 L0,280 Z" fill="#0f1224"/>')
    # waves along the bottom
    b.append(f'<rect x="0" y="252" width="{W}" height="28" fill="url(#wave)"/>')
    b.append(f'<rect x="0" y="250" width="{W}" height="2" fill="#2b3354"/>')
    # name and lines
    b.append(
        f'<text x="48" y="104" font-family="{SERIF}" font-size="58" font-weight="bold" fill="{WASHI}" letter-spacing="1">Mazy</text>'
    )
    b.append(hanko(262, 80, 40, "匠"))
    b.append(
        f'<text x="50" y="134" font-family="{SANS}" font-size="15" fill="{DIM}" letter-spacing="3">'
        f'マジン  ·  HISOKADRIP</text>'
    )
    b.append(f'<rect x="50" y="150" width="46" height="3" rx="1.5" fill="{SHU}"/>')
    b.append(
        f'<text x="50" y="178" font-family="{SANS}" font-size="16" fill="{WASHI}">'
        f'AI &amp; ML student  ·  I build Windows and Android apps</text>'
    )
    b.append(
        f'<text x="50" y="202" font-family="{SANS}" font-size="13" fill="{MUTED}" letter-spacing="1">'
        f'Kerala, India  ·  Bahi Labs</text>'
    )
    # vertical motto on the right edge
    motto = "ものづくり"
    for i, ch in enumerate(motto):
        b.append(
            f'<text x="846" y="{58 + i * 24}" font-family="{SERIF}" font-size="18" fill="{WASHI}" '
            f'opacity="0.75" text-anchor="middle">{ch}</text>'
        )
    b.append(petals(16, W, H, seed=11))
    b.append("</g>")
    return svg(W, H, "".join(b), defs, title="Mazy (HisokaDrip): AI and ML student who builds Windows and Android apps")


def heading(fname: str, title: str, kanji: str, label: str) -> None:
    W, H = 880, 70
    b = []
    b.append(f'<circle cx="50" cy="35" r="22" fill="{SHU}"/>')
    fs = 22 if len(kanji) == 1 else 15
    b.append(
        f'<text x="50" y="{35 + fs * 0.36:.1f}" font-family="{SERIF}" font-size="{fs}" font-weight="bold" '
        f'fill="{WASHI}" text-anchor="middle">{kanji}</text>'
    )
    b.append(
        f'<text x="88" y="43" font-family="{SERIF}" font-size="24" font-weight="bold" fill="{WASHI}" '
        f'letter-spacing="2">{xml(title)}</text>'
    )
    tw = 88 + text_w(title, 24, 0.62) + 2 * len(title) + 20
    lw = text_w(label, 12) + 2 * len(label)
    lx = 856 - lw
    # a brush-like line that tapers at both ends
    b.append(
        f'<path d="M{tw:.0f},35 Q{(tw + lx) / 2:.0f},31 {lx - 16:.0f},35 Q{(tw + lx) / 2:.0f},37 {tw:.0f},35 Z" '
        f'fill="{LINE}" stroke="{LINE}" stroke-width="1.2"/>'
    )
    b.append(
        f'<circle cx="{tw:.0f}" cy="35" r="3" fill="{SHU}">'
        f'<animate attributeName="cx" values="{tw:.0f};{lx - 18:.0f};{tw:.0f}" dur="9s" repeatCount="indefinite"/></circle>'
    )
    b.append(
        f'<text x="856" y="40" font-family="{SANS}" font-size="12" fill="{DIM}" text-anchor="end" '
        f'letter-spacing="2">{xml(label)}</text>'
    )
    write(fname, svg(W, H, "".join(b), bg="none", title=f"{title}"))


SKILLS = [
    ("Languages", ["Python", "Go", "Kotlin", "C# / .NET", "JavaScript"]),
    ("Building", ["Android (Jetpack Compose)", "Windows apps", "Machine learning", "NumPy"]),
    ("Also", ["AWS Solutions Architect", "Cybersecurity", "Git", "Linux"]),
]


def skills() -> str:
    W = 880
    rows = []
    y = 26
    b = []
    for label, items in SKILLS:
        b.append(
            f'<text x="34" y="{y + 20}" font-family="{SANS}" font-size="12" fill="{MUTED}" letter-spacing="2">'
            f"{xml(label.upper())}</text>"
        )
        x = 170
        for it in items:
            w = text_w(it, 14, 0.56) + 40
            if x + w > W - 24:
                x = 170
                y += 44
            b.append(
                f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="30" rx="15" fill="{PANEL}" stroke="{LINE}"/>'
                f'<circle cx="{x + 16:.0f}" cy="{y + 15}" r="4" fill="{SHU}"/>'
                f'<text x="{x + 27:.0f}" y="{y + 20}" font-family="{SANS}" font-size="14" fill="{WASHI}">{xml(it)}</text>'
            )
            x += w + 10
        y += 48
        rows.append(label)
    H = y + 6
    return svg(W, H, "".join(b), bg=PANEL2, title="Skills: " + "; ".join(f"{l}: {', '.join(i)}" for l, i in SKILLS))


def typing_banner(lines: list[str]) -> str:
    """One line at a time, typed out, with a red cursor."""
    import unicodedata
    W, H = 880, 70
    SLOT = 4.0
    n = len(lines)
    dur = SLOT * n
    X0, size = 92, 20
    cw = size * 0.56
    b = [
        f'<rect x="24" y="10" width="832" height="50" rx="25" fill="{PANEL}" stroke="{LINE}"/>',
        hanko(55, 35, 26, "道", rot=0),
    ]
    for i, text in enumerate(lines):
        w = round(sum(1.75 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text) * cw)
        s = i / n
        a, c1, c2, c3 = s, s + 0.28 / n, s + 0.88 / n, s + 0.885 / n
        kt = f"0;{a:.4f};{c1:.4f};{c2:.4f};{c3:.4f};1" if i else f"0;0;{c1:.4f};{c2:.4f};{c3:.4f};1"
        anim = lambda at, v: f'<animate attributeName="{at}" values="{v}" keyTimes="{kt}" dur="{dur:g}s" repeatCount="indefinite"/>'
        b.append(f'<clipPath id="c{i}"><rect x="{X0}" y="0" height="{H}" width="0">{anim("width", f"0;0;{w};{w};0;0")}</rect></clipPath>')
        b.append(
            f'<text x="{X0}" y="42" font-family="{SANS}" font-size="{size}" fill="{WASHI}" clip-path="url(#c{i})">{xml(text)}</text>'
        )
        b.append(
            f'<rect y="22" width="3" height="26" rx="1.5" fill="{SHU}" opacity="0">'
            f'{anim("x", f"{X0};{X0};{X0 + w + 3};{X0 + w + 3};{X0};{X0}")}{anim("opacity", "0;0;1;1;0;0")}</rect>'
        )
    return svg(W, H, "".join(b), bg="none", title="; ".join(lines))


def footer() -> str:
    W, H = 880, 150
    defs = (
        '<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#0b0d14"/><stop offset="1" stop-color="#2a1d36"/></linearGradient>'
        '<clipPath id="frame"><rect width="880" height="150" rx="14"/></clipPath>'
        + seigaiha("wave", "#2b3354", r=13)
    )
    b = [f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="url(#dusk)"/>']
    b.append(f'<circle cx="440" cy="118" r="44" fill="{SHU}" opacity="0.9"/>')
    b.append(f'<rect x="0" y="110" width="{W}" height="40" fill="{BG}"/>')
    b.append(f'<rect x="0" y="110" width="{W}" height="40" fill="url(#wave)"/>')
    b.append(f'<rect x="0" y="108" width="{W}" height="2" fill="#2b3354"/>')
    b.append(
        f'<text x="440" y="46" font-family="{SERIF}" font-size="22" fill="{WASHI}" text-anchor="middle" '
        f'letter-spacing="6">七転び八起き</text>'
    )
    b.append(
        f'<text x="440" y="72" font-family="{SANS}" font-size="13" fill="{DIM}" text-anchor="middle" '
        f'letter-spacing="2">fall seven times, stand up eight</text>'
    )
    b.append(petals(8, W, H, seed=5, scale=0.8, op=0.7))
    b.append("</g>")
    return svg(W, H, "".join(b), defs, title="Fall seven times, stand up eight")


def build_static() -> None:
    write("banner.svg", banner())
    write("skills.svg", skills())
    write("footer.svg", footer())
    heading("h-apps.svg", "APPS", "作", "アプリ · DOWNLOAD AND USE")
    heading("h-stack.svg", "TOOLS", "道具", "どうぐ · WHAT I USE")
    heading("h-stats.svg", "NUMBERS", "数", "かず · BY THE NUMBERS")
    heading("h-snake.svg", "ACTIVITY", "跡", "あしあと · A YEAR OF COMMITS")
    lines = [l.strip() for l in (ROOT / "typing.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    write("typing.svg", typing_banner(lines))


if __name__ == "__main__":
    build_static()
    print("static theme assets written")
