"""ERG-7: an original desert sci-fi theme for the profile page.

The page is a field station on a desert world, sending out signals:
  dusk version (GitHub dark mode)  - violet sky, ember horizon, a ringed planet
  day version  (GitHub light mode) - pale sky, white sun, golden dunes

Same building blocks as theme.py (the Japanese theme, kept so we can switch
back): every picture carries its own fonts. update_profile.py makes the
pictures that need GitHub data; run this file alone to rebuild the rest:
  python3 tools/desert.py
"""
from __future__ import annotations

import base64
import datetime as dt
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontkit import Fonts, width as text_width  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
W = 880

DUSK = {
    "mode": "dark",
    "panel": "#120f10", "panel2": "#0b090a", "line": "#2e2622", "line2": "#40342d",
    "text": "#f1e6d2", "dim": "#bcad96", "muted": "#857766",
    "hud": "#f2a44f", "rust": "#e5652f", "teal": "#76c6bb", "sand": "#dcab6c",
    "topo": "#211b19", "glow": "#ff9a4a",
}
DAY = {
    "mode": "light",
    "panel": "#faf4e9", "panel2": "#f2e8d6", "line": "#e5d6bd", "line2": "#d5c0a0",
    "text": "#271c14", "dim": "#59473a", "muted": "#8a7563",
    "hud": "#9b4b17", "rust": "#c4521f", "teal": "#2a7a72", "sand": "#b9823f",
    "topo": "#efe3cf", "glow": "#e98a3c",
}
THEMES = (DUSK, DAY)

STACK = {
    "display": "'sg-display',Michroma,'Segoe UI',Arial,sans-serif",
    "wide": "'sg-wide',Syncopate,'Segoe UI',Arial,sans-serif",
    "grotesk": "'sg-grotesk','Space Grotesk','Segoe UI',Arial,sans-serif",
    "sans": "'sg-sans',Inter,'Segoe UI',Helvetica,Arial,sans-serif",
    "mono": "'sg-mono','JetBrains Mono',Consolas,monospace",
    "mincho": "'sg-mincho','Shippori Mincho B1','Noto Serif JP','Yu Mincho',serif",
}

LANG_COLORS = {
    "Python": ("#f2a44f", "#c25a1c"),
    "C#": ("#76c6bb", "#2a7a72"),
    "Go": ("#8eaae6", "#3a5aa8"),
    "TypeScript": ("#b59ce6", "#6b4fa6"),
    "JavaScript": ("#e8d47c", "#9a7a12"),
    "Kotlin": ("#ec90b2", "#b04776"),
    "HTML": ("#d9c4a2", "#8c7250"),
    "Rust": ("#d98a5e", "#a2552c"),
    "C": ("#aaa2ba", "#676179"),
    "Jupyter": ("#e3864c", "#b5611f"),
    "other": ("#655b55", "#b9ab98"),
}


def lang_color(lang: str, p: dict) -> str:
    c = LANG_COLORS.get(lang, LANG_COLORS["other"])
    return c[0] if p["mode"] == "dark" else c[1]


def xml(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def P(pt) -> str:
    return f"{f(pt[0])},{f(pt[1])}"


# ---------------------------------------------------------------- document

class Doc:
    def __init__(self, w: int, h: int, p: dict):
        self.w, self.h, self.p = w, h, p
        self.fonts = Fonts()
        self.defs: list[str] = []
        self.body: list[str] = []
        self._n = 0

    def uid(self, base: str) -> str:
        self._n += 1
        return f"{base}{self._n}"

    def add(self, *parts: str) -> None:
        self.body.extend(parts)

    def text(self, x, y, s, fam, wt, size, fill, anchor="start", ls=0.0, op=None, extra="", inner="") -> str:
        self.fonts.use(fam, wt, s)
        o = f' opacity="{op}"' if op is not None else ""
        l = f' letter-spacing="{f(ls)}"' if ls else ""
        return (
            f'<text x="{f(x)}" y="{f(y)}" font-family="{STACK[fam]}" font-weight="{wt}" font-size="{f(size)}"'
            f'{l} text-anchor="{anchor}" fill="{fill}"{o}{extra}>{xml(s)}{inner}</text>'
        )

    def tw(self, s, fam, wt, size, ls=0.0) -> float:
        return text_width(fam, wt, s, size, ls)

    def render(self, title: str, desc: str = "") -> str:
        d = f"<desc>{xml(desc)}</desc>" if desc else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{xml(title)}">'
            f"<title>{xml(title)}</title>{d}{self.fonts.style()}<defs>{''.join(self.defs)}</defs>"
            f"{''.join(self.body)}</svg>\n"
        )


def write(path: str, s: str) -> None:
    out = ASSETS / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s, encoding="utf-8")


def icon_data(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def grain(id: str = "grain", alpha: float = 0.06, freq: float = 0.9) -> str:
    return (
        f'<filter id="{id}" x="0" y="0" width="100%" height="100%">'
        f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="2" seed="11"/>'
        f'<feColorMatrix type="saturate" values="0"/>'
        f'<feComponentTransfer><feFuncA type="table" tableValues="0 {alpha}"/></feComponentTransfer></filter>'
    )


def wrap(doc: Doc, text: str, fam, wt, size, maxw, max_lines) -> list[str]:
    words = " ".join(text.split()).split(" ")
    lines, cur = [], ""
    for w_ in words:
        trial = w_ if not cur else f"{cur} {w_}"
        if doc.tw(trial, fam, wt, size) <= maxw:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    if 2 <= len(lines) <= max_lines:
        words2 = lines[-2].split(" ") + lines[-1].split(" ")
        best = None
        for k in range(1, len(words2)):
            l1, l2 = " ".join(words2[:k]), " ".join(words2[k:])
            w1, w2 = doc.tw(l1, fam, wt, size), doc.tw(l2, fam, wt, size)
            if w1 <= maxw and w2 <= maxw and w2 <= w1 + size * 2:
                score = abs(w1 - w2)
                if best is None or score < best[0]:
                    best = (score, l1, l2)
        if best and doc.tw(lines[-1], fam, wt, size) < maxw * 0.45:
            lines[-2:] = [best[1], best[2]]
    if len(lines) > max_lines:
        keep = lines[:max_lines]
        last = " ".join(lines[max_lines - 1:])
        while doc.tw(last + "…", fam, wt, size) > maxw and " " in last:
            last = last.rsplit(" ", 1)[0]
        keep[-1] = last.rstrip(" ,;:-—") + "…"
        lines = keep
    return lines


# ---------------------------------------------------------------- topographic lines

def _noise_grid(cols, rows, seed, scale):
    rnd = random.Random(seed)
    gw, gh = int(cols * 2.3 / scale) + 4, int(rows * 2.3 / scale) + 4
    g = [[rnd.random() for _ in range(gw)] for _ in range(gh)]

    def smooth(t):
        return t * t * (3 - 2 * t)

    def val(x, y):
        x0, y0 = int(x), int(y)
        tx, ty = smooth(x - x0), smooth(y - y0)
        a = g[y0][x0] * (1 - tx) + g[y0][x0 + 1] * tx
        b = g[y0 + 1][x0] * (1 - tx) + g[y0 + 1][x0 + 1] * tx
        return a * (1 - ty) + b * ty

    return [[val(i / scale, j / scale) * 0.72 + val(i / (scale / 2.3) + 0.5, j / (scale / 2.3) + 0.5) * 0.28
             for i in range(cols + 1)] for j in range(rows + 1)]


def topo_paths(w, h, seed=3, cell=8, scale=9.0, levels=(0.32, 0.40, 0.48, 0.56, 0.64)) -> list[str]:
    """Contour lines of smooth noise, like a topographic map (marching squares)."""
    cols, rows = int(w / cell) + 1, int(h / cell) + 1
    g = _noise_grid(cols, rows, seed, scale)
    out = []
    for lv in levels:
        segs = []
        for j in range(rows):
            for i in range(cols):
                a, b, c, d = g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]
                idx = (a > lv) * 8 + (b > lv) * 4 + (c > lv) * 2 + (d > lv)
                if idx in (0, 15):
                    continue
                x, y = i * cell, j * cell

                def cut(p1, p2, v1, v2):
                    t = (lv - v1) / (v2 - v1) if v2 != v1 else 0.5
                    return (p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t)

                top = cut((x, y), (x + cell, y), a, b)
                right = cut((x + cell, y), (x + cell, y + cell), b, c)
                bottom = cut((x, y + cell), (x + cell, y + cell), d, c)
                left = cut((x, y), (x, y + cell), a, d)
                table = {
                    1: [(left, bottom)], 2: [(bottom, right)], 3: [(left, right)], 4: [(top, right)],
                    5: [(left, top), (bottom, right)], 6: [(top, bottom)], 7: [(left, top)], 8: [(left, top)],
                    9: [(top, bottom)], 10: [(left, bottom), (top, right)], 11: [(top, right)], 12: [(left, right)],
                    13: [(bottom, right)], 14: [(left, bottom)],
                }
                segs += table[idx]
        if segs:
            out.append("".join(f"M{P(p1)}L{P(p2)}" for p1, p2 in segs))
    return out


# ---------------------------------------------------------------- HUD pieces

def chamfer(x, y, w, h, c=14) -> str:
    """A box with the top-left and bottom-right corners cut off."""
    return (f"M{f(x + c)},{f(y)} L{f(x + w)},{f(y)} L{f(x + w)},{f(y + h - c)} L{f(x + w - c)},{f(y + h)} "
            f"L{f(x)},{f(y + h)} L{f(x)},{f(y + c)} Z")


def brackets(x, y, w, h, col, size=12, sw=1.4, op=0.9) -> str:
    """Corner brackets around a box."""
    s = size
    d = (f"M{f(x)},{f(y + s)} L{f(x)},{f(y)} L{f(x + s)},{f(y)} "
         f"M{f(x + w - s)},{f(y)} L{f(x + w)},{f(y)} L{f(x + w)},{f(y + s)} "
         f"M{f(x + w)},{f(y + h - s)} L{f(x + w)},{f(y + h)} L{f(x + w - s)},{f(y + h)} "
         f"M{f(x + s)},{f(y + h)} L{f(x)},{f(y + h)} L{f(x)},{f(y + h - s)}")
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" opacity="{op}"/>'


def panel(doc: Doc, x, y, w, h, c=14, topo_seed=None) -> str:
    """A dark (or light) card with cut corners, faint contour lines and two amber corner marks."""
    p = doc.p
    cid = doc.uid("pc")
    doc.defs.append(f'<clipPath id="{cid}"><path d="{chamfer(x, y, w, h, c)}"/></clipPath>')
    if not any('id="grain"' in d for d in doc.defs):
        doc.defs.append(grain("grain", 0.045 if p["mode"] == "light" else 0.06))
    out = [f'<path d="{chamfer(x + 0.5, y + 0.5, w - 1, h - 1, c)}" fill="{p["panel"]}" stroke="{p["line"]}"/>']
    if topo_seed is not None:
        lines = "".join(f'<path d="{d}" fill="none" stroke="{p["topo"]}" stroke-width="1"/>'
                        for d in topo_paths(w, h, topo_seed))
        out.append(f'<g clip-path="url(#{cid})"><g transform="translate({f(x)} {f(y)})">{lines}</g></g>')
    out.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" filter="url(#grain)" clip-path="url(#{cid})"/>')
    k = 10
    out.append(
        f'<path d="M{f(x + w - k - 5)},{f(y + 5)} L{f(x + w - 5)},{f(y + 5)} L{f(x + w - 5)},{f(y + k + 5)} '
        f'M{f(x + 5)},{f(y + h - k - 5)} L{f(x + 5)},{f(y + h - 5)} L{f(x + k + 5)},{f(y + h - 5)}" '
        f'fill="none" stroke="{p["hud"]}" stroke-width="1.4" opacity="0.75"/>'
    )
    # the cut corners get a short bright edge
    out.append(f'<path d="M{f(x + 0.5)},{f(y + c + 0.5)} L{f(x + c + 0.5)},{f(y + 0.5)}" stroke="{p["hud"]}" stroke-width="1.4" opacity="0.8"/>')
    out.append(f'<path d="M{f(x + w - c - 0.5)},{f(y + h - 0.5)} L{f(x + w - 0.5)},{f(y + h - c - 0.5)}" stroke="{p["hud"]}" stroke-width="1.4" opacity="0.8"/>')
    return "".join(out)


def barcode(x, y, w, h, seed, col, op=0.6) -> str:
    rnd = random.Random(seed)
    out, cx = [], x
    while cx < x + w:
        bw = rnd.choice((1, 1, 1.5, 2, 3))
        if cx + bw > x + w:
            break
        out.append(f'<rect x="{f(cx)}" y="{f(y)}" width="{f(bw)}" height="{f(h)}"/>')
        cx += bw + rnd.choice((1, 1.5, 2))
    return f'<g fill="{col}" opacity="{op}">{"".join(out)}</g>'


def chip(doc: Doc, x, y, label, dot=None, h=20) -> tuple[str, float]:
    """A small tag with cut corners. Returns (svg, width)."""
    p = doc.p
    tw_ = doc.tw(label, "mono", 500, 9.5, 1.3)
    w = tw_ + (28 if dot else 18)
    out = [f'<path d="{chamfer(x, y, w, h, 5)}" fill="{p["panel2"]}" stroke="{p["line2"]}" stroke-width="1"/>']
    tx = x + 9
    if dot:
        out.append(f'<rect x="{f(x + 8)}" y="{f(y + h / 2 - 3)}" width="6" height="6" fill="{dot}" transform="rotate(45 {f(x + 11)} {f(y + h / 2)})"/>')
        tx = x + 19
    out.append(doc.text(tx, y + h / 2 + 3.4, label, "mono", 500, 9.5, p["dim"], ls=1.3))
    return "".join(out), w


def emblem(cx, cy, r, p, spin=True) -> str:
    """Mazy's mark: a sun over two dunes that make an M, in a ring of ticks."""
    col, acc = p["text"], p["hud"]
    ticks = []
    for k in range(60):
        a = math.radians(k * 6)
        r1, r2 = r * 1.16, r * (1.3 if k % 5 == 0 else 1.22)
        ticks.append(f"M{f(cx + r1 * math.cos(a))},{f(cy + r1 * math.sin(a))}L{f(cx + r2 * math.cos(a))},{f(cy + r2 * math.sin(a))}")
    ring = f'<path d="{"".join(ticks)}" stroke="{acc}" stroke-width="1" opacity="0.7"/>'
    if spin:
        ring = (f'<g>{ring}<animateTransform attributeName="transform" type="rotate" from="0 {f(cx)} {f(cy)}" '
                f'to="360 {f(cx)} {f(cy)}" dur="90s" repeatCount="indefinite"/></g>')
    arc = (f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r * 1.42)}" fill="none" stroke="{acc}" stroke-width="1.6" '
           f'stroke-dasharray="{f(r * 1.2)} {f(r * 7.7)}" opacity="0.9">'
           f'<animateTransform attributeName="transform" type="rotate" from="360 {f(cx)} {f(cy)}" to="0 {f(cx)} {f(cy)}" '
           f'dur="14s" repeatCount="indefinite"/></circle>')
    m = (f"M{f(cx - 0.74 * r)},{f(cy + 0.4 * r)} C{f(cx - 0.56 * r)},{f(cy + 0.12 * r)} {f(cx - 0.44 * r)},{f(cy - 0.2 * r)} "
         f"{f(cx - 0.3 * r)},{f(cy - 0.24 * r)} L{f(cx - 0.04 * r)},{f(cy + 0.4 * r)} "
         f"M{f(cx - 0.02 * r)},{f(cy + 0.4 * r)} C{f(cx + 0.12 * r)},{f(cy + 0.12 * r)} {f(cx + 0.26 * r)},{f(cy - 0.2 * r)} "
         f"{f(cx + 0.4 * r)},{f(cy - 0.24 * r)} L{f(cx + 0.68 * r)},{f(cy + 0.4 * r)}")
    return (
        ring + arc
        + f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="none" stroke="{col}" stroke-width="1.6"/>'
        + f'<circle cx="{f(cx + 0.06 * r)}" cy="{f(cy - 0.5 * r)}" r="{f(0.15 * r)}" fill="{acc}"/>'
        + f'<path d="{m}" fill="none" stroke="{col}" stroke-width="{f(max(1.6, r * 0.07))}" stroke-linecap="round" stroke-linejoin="round"/>'
        + f'<line x1="{f(cx - 0.82 * r)}" y1="{f(cy + 0.43 * r)}" x2="{f(cx + 0.82 * r)}" y2="{f(cy + 0.43 * r)}" stroke="{col}" stroke-width="1.2" opacity="0.6"/>'
    )


def typed(doc: Doc, x, y, s, fam, wt, size, fill, start: float, per_char=0.022, ls=0.0) -> str:
    """Text that types itself in once when the page opens, then stays.
    (A viewer that ignores animation simply shows the text.)"""
    w = doc.tw(s, fam, wt, size, ls) + 4
    dur = max(0.25, per_char * len(s))
    total = start + dur + 0.05
    cid = doc.uid("ty")
    k0, k1 = start / total, (start + dur) / total
    doc.defs.append(
        f'<clipPath id="{cid}"><rect x="{f(x - 2)}" y="{f(y - size * 1.2)}" height="{f(size * 1.6)}" width="{f(w)}">'
        f'<animate attributeName="width" values="0;0;{f(w)};{f(w)}" keyTimes="0;{k0:.4f};{k1:.4f};1" dur="{total:.2f}s" fill="freeze"/>'
        f"</rect></clipPath>"
    )
    return f'<g clip-path="url(#{cid})">{doc.text(x, y, s, fam, wt, size, fill, ls=ls)}</g>'


def cycle_lines(doc: Doc, x, y, lines, fam, wt, size, fill, cursor_col, hold=4.5) -> str:
    """Status lines that type out one after another, forever, with a block cursor."""
    n = len(lines)
    dur = hold * n
    out = []
    for i, s in enumerate(lines):
        w = doc.tw(s, fam, wt, size)
        a = i / n
        k1 = a + min(0.6 / n, 0.03 * len(s) / dur)
        k2 = a + 0.93 / n
        k3 = a + 0.96 / n
        cid = doc.uid("cl")
        if i == 0:
            vals, kt, base = f"0;{f(w)};{f(w)};0;0", f"0;{k1:.4f};{k2:.4f};{k3:.4f};1", w
            xs = f"{f(x + 2)};{f(x + w + 5)};{f(x + w + 5)};{f(x + 2)};{f(x + 2)}"
            ops = "1;1;1;0;0"
        else:
            vals, kt, base = f"0;0;{f(w)};{f(w)};0;0", f"0;{a:.4f};{k1:.4f};{k2:.4f};{k3:.4f};1", 0
            xs = f"{f(x + 2)};{f(x + 2)};{f(x + w + 5)};{f(x + w + 5)};{f(x + 2)};{f(x + 2)}"
            ops = "0;0;1;1;0;0"
        doc.defs.append(
            f'<clipPath id="{cid}"><rect x="{f(x)}" y="{f(y - size * 1.2)}" height="{f(size * 1.6)}" width="{f(base)}">'
            f'<animate attributeName="width" values="{vals}" keyTimes="{kt}" dur="{dur:g}s" repeatCount="indefinite"/></rect></clipPath>'
        )
        out.append(f'<g clip-path="url(#{cid})">{doc.text(x, y, s, fam, wt, size, fill)}</g>')
        out.append(
            f'<rect y="{f(y - size * 0.82)}" width="{f(size * 0.56)}" height="{f(size)}" fill="{cursor_col}" '
            f'x="{f(x + w + 5) if i == 0 else f(x + 2)}" opacity="{1 if i == 0 else 0}">'
            f'<animate attributeName="x" values="{xs}" keyTimes="{kt}" dur="{dur:g}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{ops}" keyTimes="{kt}" dur="{dur:g}s" repeatCount="indefinite"/></rect>'
        )
    return "".join(out)


# ---------------------------------------------------------------- dunes

def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def bez_split(seg, t):
    p0, p1, p2, p3 = seg
    a, b, c = _lerp(p0, p1, t), _lerp(p1, p2, t), _lerp(p2, p3, t)
    d, e = _lerp(a, b, t), _lerp(b, c, t)
    m = _lerp(d, e, t)
    return (p0, a, d, m), (m, e, c, p3)


def bez_pt(seg, t):
    p0, p1, p2, p3 = seg
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])


class DuneRow:
    """One row of wind-shaped dunes: long gentle windward slopes, short steep slip faces,
    a sharp crest, and a ridge line running down from each crest."""

    def __init__(self, seed, base, n, hmin, hmax, x0=-70, x1=W + 70):
        rnd = random.Random(seed)
        self.base = base
        span = (x1 - x0) / n
        crests = [(x0 + (i + rnd.uniform(0.35, 0.85)) * span, rnd.uniform(hmin, hmax)) for i in range(n)]
        self.segs, self.dunes = [], []
        tx, ty = x0 - 40, base - rnd.uniform(0, hmin * 0.2)
        self.start = (tx, ty)
        for i, (cx, h) in enumerate(crests):
            cy = base - h
            nxt = crests[i + 1][0] if i + 1 < n else x1 + 90
            t2x = cx + (nxt - cx) * rnd.uniform(0.24, 0.33)
            t2y = base - rnd.uniform(0, h * 0.12)
            wl, sd = cx - tx, t2x - cx
            wind = ((tx, ty), (tx + wl * 0.45, ty - h * 0.02), (cx - wl * 0.3, cy + h * 0.06), (cx, cy))
            slip = ((cx, cy), (cx + sd * 0.16, cy + h * 0.42), (cx + sd * 0.55, t2y), (t2x, t2y))
            self.segs += [wind, slip]
            self.dunes.append(dict(cx=cx, cy=cy, h=h, wl=wl, wind=wind, slip=slip, r=rnd.uniform(0.12, 0.26)))
            tx, ty = t2x, t2y
        self.end = (tx, ty)

    def outline(self, extra=300) -> str:
        bottom = self.base + extra
        return (f"M{f(self.start[0])},{f(bottom)} L{P(self.start)} "
                + " ".join(f"C{P(c1)} {P(c2)} {P(p3)}" for _, c1, c2, p3 in self.segs)
                + f" L{f(self.end[0])},{f(bottom)} Z")

    def y_at(self, x) -> float:
        for seg in self.segs:
            if seg[0][0] <= x <= seg[3][0]:
                lo, hi = 0.0, 1.0
                for _ in range(40):
                    mid = (lo + hi) / 2
                    if bez_pt(seg, mid)[0] < x:
                        lo = mid
                    else:
                        hi = mid
                return bez_pt(seg, lo)[1]
        return self.base

    def shadows(self) -> list[str]:
        out = []
        for d in self.dunes:
            cx, cy, h = d["cx"], d["cy"], d["h"]
            _, s1, s2, t2 = d["slip"]
            rx, ry = cx - d["wl"] * d["r"], self.base + 4
            out.append(
                f"M{f(cx)},{f(cy)} C{P(s1)} {P(s2)} {P(t2)} "
                f"C{f(t2[0] - (t2[0] - rx) * 0.35)},{f(self.base + 12)} {f(rx + (t2[0] - rx) * 0.25)},{f(self.base + 12)} {f(rx)},{f(ry)} "
                f"C{f(rx + (cx - rx) * 0.12)},{f(ry - h * 0.55)} {f(cx - (cx - rx) * 0.3)},{f(cy + h * 0.32)} {f(cx)},{f(cy)} Z"
            )
        return out

    def crests(self, t=0.5) -> str:
        return "".join(f"M{P(s[0])} C{P(s[1])} {P(s[2])} {P(s[3])}" for s in (bez_split(d["wind"], t)[1] for d in self.dunes))


def draw_row(doc: Doc, row: DuneRow, L: dict) -> str:
    gid = doc.uid("dg")
    doc.defs.append(
        f'<linearGradient id="{gid}" x1="0" y1="{f(row.base - 70)}" x2="0" y2="{f(row.base + 40)}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{L["fill"][0]}"/><stop offset="1" stop-color="{L["fill"][1]}"/></linearGradient>'
    )
    outline = row.outline()
    out = [f'<path d="{outline}" fill="url(#{gid})"/>']
    out.append(f'<g fill="{L["shade"]}" opacity="{L["shade_op"]}">' + "".join(f'<path d="{s}"/>' for s in row.shadows()) + "</g>")
    if L.get("ripples"):
        rid = doc.uid("rp")
        doc.defs.append(
            f'<pattern id="{rid}" width="64" height="{L["ripples"][1]}" patternUnits="userSpaceOnUse" patternTransform="rotate(-7)">'
            f'<path d="M0,4 Q16,1 32,4 T64,4" fill="none" stroke="{L["ripples"][0]}" stroke-width="0.8"/></pattern>'
        )
        out.append(f'<path d="{outline}" fill="url(#{rid})" opacity="{L["ripples"][2]}"/>')
    crest = row.crests(0.45)
    if L.get("glow"):
        out.append(f'<path d="{crest}" fill="none" stroke="{L["rim"]}" stroke-width="3.2" opacity="{L["glow"]}" filter="url(#soft)"/>')
    out.append(f'<path d="{crest}" fill="none" stroke="{L["rim"]}" stroke-width="{L.get("rim_w", 1.2)}" stroke-linecap="round" opacity="{L["rim_op"]}"/>')
    if L.get("sand"):
        out.append(spindrift(row, L["sand"], L.get("sand_n", 2), L["seed"]))
    return "".join(out)


def spindrift(row: DuneRow, col, per, seed) -> str:
    """Sand blowing off the dune crests."""
    rnd = random.Random(seed * 7 + 1)
    out = []
    for d in row.dunes:
        cx, cy = d["cx"], d["cy"]
        if cx < 10 or cx > W - 10:
            continue
        for _ in range(per):
            dur = rnd.uniform(2.6, 4.6)
            begin = -rnd.uniform(0, dur)
            dx, dy = rnd.uniform(40, 120), rnd.uniform(-12, 6)
            r = rnd.choice((0.6, 0.8, 1.0))
            out.append(
                f'<circle r="{r}" fill="{col}" opacity="0"><animateMotion path="M{f(cx)},{f(cy)} q{f(dx * 0.4)},{f(dy - 7)} {f(dx)},{f(dy)}" '
                f'dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;0.9;0" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/></circle>'
            )
        dur = rnd.uniform(3.5, 6)
        out.append(
            f'<ellipse cx="{f(cx + 30)}" cy="{f(cy - 2)}" rx="34" ry="2.6" fill="{col}" opacity="0" filter="url(#soft)">'
            f'<animate attributeName="opacity" values="0;0.45;0" dur="{dur:.1f}s" begin="{-rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="translate" values="-10 0;14 -2" dur="{dur:.1f}s" begin="{-rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/></ellipse>'
        )
    return "".join(out)


# ---------------------------------------------------------------- sky things

def giant(doc: Doc, cx, cy, r, look: dict, tilt=-16, sun=(-1.0, -0.3), op=1.0) -> str:
    """A huge ringed planet rising behind the dunes."""
    cid, sid, aid, rid, fid, bid = (doc.uid(k) for k in ("gc", "gs", "ga", "gr", "gf", "gb"))
    lx, ly = sun
    n = math.hypot(lx, ly) or 1
    lx, ly = lx / n, ly / n
    doc.defs += [
        f'<clipPath id="{cid}"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}"/></clipPath>',
        f'<radialGradient id="{sid}" gradientUnits="userSpaceOnUse" cx="{f(cx + lx * r * look["lit"])}" cy="{f(cy + ly * r * look["lit"])}" r="{f(r * 1.75)}">'
        f'<stop offset="0" stop-color="{look["night"]}" stop-opacity="0"/>'
        f'<stop offset="0.3" stop-color="{look["night"]}" stop-opacity="0"/>'
        f'<stop offset="0.62" stop-color="{look["night"]}" stop-opacity="{look["dark"] * 0.85:.2f}"/>'
        f'<stop offset="1" stop-color="{look["night"]}" stop-opacity="{look["dark"]:.2f}"/></radialGradient>',
        f'<linearGradient id="{aid}" gradientUnits="userSpaceOnUse" x1="{f(cx - lx * r)}" y1="{f(cy - ly * r)}" x2="{f(cx + lx * r)}" y2="{f(cy + ly * r)}">'
        f'<stop offset="0.35" stop-color="{look["limb"]}" stop-opacity="0"/><stop offset="1" stop-color="{look["limb"]}" stop-opacity="1"/></linearGradient>',
        f'<linearGradient id="{rid}" gradientUnits="userSpaceOnUse" x1="{f(cx - r * 1.9)}" y1="0" x2="{f(cx + r * 0.4)}" y2="0">'
        f'<stop offset="0" stop-color="{look["ring"]}" stop-opacity="0"/><stop offset="0.55" stop-color="{look["ring"]}" stop-opacity="0.55"/>'
        f'<stop offset="1" stop-color="{look["ring"]}" stop-opacity="1"/></linearGradient>',
        f'<filter id="{fid}" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur stdDeviation="2.2"/></filter>',
        f'<filter id="{bid}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="7"/></filter>',
    ]
    rnd = random.Random(6)
    bands, y = [], cy - r - 10
    while y < cy + r + 10:
        hh = rnd.uniform(5, 22)
        bands.append(f'<rect x="{f(cx - r - 40)}" y="{f(y)}" width="{f(2 * r + 80)}" height="{f(hh)}" fill="{rnd.choice(look["bands"])}" opacity="{rnd.uniform(0.3, 0.9):.2f}"/>')
        y += hh + rnd.uniform(0, 6)
    # a storm spot
    bands.append(f'<ellipse cx="{f(cx - r * 0.35)}" cy="{f(cy - r * 0.42)}" rx="{f(r * 0.13)}" ry="{f(r * 0.05)}" fill="{look["bands"][0]}" opacity="0.8"/>')
    rx, ry = r * 1.95, r * 0.2
    rings = "".join(
        f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(rx * sc)}" ry="{f(ry * sc)}" fill="none" stroke="url(#{rid})" stroke-width="{w_}" opacity="{o * look["ring_op"]:.2f}"/>'
        for sc, w_, o in ((1.0, 5, 0.75), (1.06, 1.5, 0.45), (1.12, 8, 0.5), (1.21, 2.5, 0.38), (1.27, 1, 0.3))
    )
    front = doc.uid("gfr")
    doc.defs.append(f'<clipPath id="{front}"><rect x="{f(cx - rx * 1.5)}" y="{f(cy)}" width="{f(rx * 3)}" height="{f(ry * 3)}"/></clipPath>')
    return (
        f'<g opacity="{op}">'
        f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r + 6)}" fill="none" stroke="url(#{aid})" stroke-width="10" opacity="{look["halo"]}" filter="url(#{bid})"/>'
        f'<g transform="rotate({tilt} {f(cx)} {f(cy)})">{rings}</g>'
        f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{look["body"]}"/>'
        f'<g clip-path="url(#{cid})"><g transform="rotate({tilt} {f(cx)} {f(cy)})"><g filter="url(#{fid})">{"".join(bands)}'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;-18 0;0 0" dur="80s" repeatCount="indefinite"/></g></g></g>'
        f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="url(#{sid})"/>'
        f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r - 0.8)}" fill="none" stroke="url(#{aid})" stroke-width="2"/>'
        f'<g transform="rotate({tilt} {f(cx)} {f(cy)})"><g clip-path="url(#{front})">{rings}</g></g></g>'
    )


def station(x, ground, h, p, dusk: bool) -> str:
    """A small field station: a dome, a lattice mast with a dish, and a beacon that pings."""
    body = "#1c1219" if dusk else "#3a2618"
    hi = p["glow"] if dusk else "#fff1da"
    w = h * 0.085
    top = ground - h
    legs = f"M{f(x - w)},{f(ground)} L{f(x - 1)},{f(top)} M{f(x + w)},{f(ground)} L{f(x + 1)},{f(top)}"
    brace = []
    n = 10
    for i in range(n):
        y1, y2 = ground - h * i / n, ground - h * (i + 1) / n
        w1, w2 = w * (1 - i / n) + 1, w * (1 - (i + 1) / n) + 1
        brace.append(f"M{f(x - w1)},{f(y1)} L{f(x + w2)},{f(y2)} M{f(x + w1)},{f(y1)} L{f(x - w2)},{f(y2)}")
    dy = top + h * 0.3
    dish = (f'<path d="M{f(x + 2)},{f(dy)} q{f(h * 0.13)},{f(-h * 0.03)} {f(h * 0.16)},{f(h * 0.1)} '
            f'q{f(-h * 0.08)},{f(h * 0.03)} {f(-h * 0.16)},{f(-h * 0.1)} Z" fill="{body}"/>'
            f'<line x1="{f(x + 2)}" y1="{f(dy)}" x2="{f(x + h * 0.12)}" y2="{f(dy - h * 0.04)}" stroke="{body}" stroke-width="1"/>')
    dome = (f'<path d="M{f(x - 34)},{f(ground + 1)} a17,13 0 0 1 34,0 Z" fill="{body}"/>'
            f'<path d="M{f(x - 30)},{f(ground - 5)} a13,9 0 0 1 9,-6" fill="none" stroke="{hi}" stroke-width="0.9" opacity="{0.55 if dusk else 0.8}"/>'
            f'<rect x="{f(x - 21)}" y="{f(ground - 6)}" width="6" height="3" fill="{p["hud"] if dusk else "#ffd9a0"}">'
            + ('<animate attributeName="opacity" values="1;0.55;1;0.9;1" dur="5s" repeatCount="indefinite"/>' if dusk else "")
            + "</rect>")
    rings = "".join(
        f'<circle cx="{f(x)}" cy="{f(top - 9)}" r="3" fill="none" stroke="{p["hud"] if dusk else p["rust"]}" stroke-width="1">'
        f'<animate attributeName="r" values="3;38" dur="3.6s" begin="{-k * 1.2:.1f}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0.75;0" dur="3.6s" begin="{-k * 1.2:.1f}s" repeatCount="indefinite"/></circle>'
        for k in range(3)
    )
    lights = "".join(
        f'<circle cx="{f(x + 18 + k * 13)}" cy="{f(ground - 0.5 + k * 1.2)}" r="1.2" fill="{p["hud"] if dusk else p["rust"]}">'
        f'<animate attributeName="opacity" values="0.15;1;0.15" dur="2.4s" begin="{k * 0.3:.1f}s" repeatCount="indefinite"/></circle>'
        for k in range(4)
    )
    return (
        dome + lights
        + f'<path d="{legs}" stroke="{body}" stroke-width="1.5" fill="none"/>'
        + f'<path d="{"".join(brace)}" stroke="{body}" stroke-width="0.7" fill="none"/>'
        + dish + rings
        + f'<line x1="{f(x)}" y1="{f(top)}" x2="{f(x)}" y2="{f(top - 9)}" stroke="{body}" stroke-width="1"/>'
        + f'<circle cx="{f(x)}" cy="{f(top - 10)}" r="2.4" fill="{p["rust"]}"><animate attributeName="opacity" values="1;0.15;1" dur="1.6s" repeatCount="indefinite"/></circle>'
    )


def heading_tape(doc: Doc, cx, y, half, col) -> str:
    """A compass tape that sways slowly, like a sensor sweeping the horizon."""
    ticks, labels = [], []
    names = {0: "N", 90: "E", 180: "S", 270: "W"}
    for u in range(-240, 600, 5):
        x = cx + (u - 180) * 2
        hh = 7 if u % 30 == 0 else 3.5
        ticks.append(f"M{f(x)},{f(y)} L{f(x)},{f(y + hh)}")
        if u % 30 == 0:
            lab = names.get(u % 360, f"{u % 360:03d}")
            labels.append(doc.text(x, y + 17, lab, "mono", 500 if lab in names.values() else 400, 7.5, col, anchor="middle", op=0.9 if lab in names.values() else 0.65))
    mid = doc.uid("tm")
    doc.defs.append(
        f'<linearGradient id="{mid}g" x1="{f(cx - half)}" x2="{f(cx + half)}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.2" stop-color="#fff"/><stop offset="0.8" stop-color="#fff"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<mask id="{mid}"><rect x="{f(cx - half)}" y="{f(y - 4)}" width="{f(half * 2)}" height="26" fill="url(#{mid}g)"/></mask>'
    )
    return (
        f'<g mask="url(#{mid})"><g stroke="{col}" stroke-width="1" opacity="0.75">'
        f'<path d="{"".join(ticks)}"/></g><g>{"".join(labels)}</g>'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;-46 0;24 0;0 0" keyTimes="0;0.4;0.75;1" '
        f'calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1;0.45 0 0.55 1" dur="22s" repeatCount="indefinite"/></g>'
        f'<path d="M{f(cx)},{f(y - 2)} l4,-6 l-8,0 Z" fill="{col}"/>'
        f'<line x1="{f(cx - half)}" y1="{f(y)}" x2="{f(cx + half)}" y2="{f(y)}" stroke="{col}" stroke-width="1" opacity="0.35"/>'
    )


def waveform(x, y, w, h, n, col, seed, op=0.85) -> str:
    """Bars that bounce like a live signal."""
    rnd = random.Random(seed)
    bw = w / n
    out = []
    for i in range(n):
        env = math.sin(math.pi * (i + 0.5) / n) ** 0.8
        a, b = h * env * rnd.uniform(0.15, 0.45), h * env * rnd.uniform(0.6, 1.0)
        dur = rnd.uniform(0.9, 1.8)
        bx = x + i * bw
        out.append(
            f'<rect x="{f(bx)}" y="{f(y - a / 2)}" width="{f(bw * 0.55)}" height="{f(a)}">'
            f'<animate attributeName="height" values="{f(a)};{f(b)};{f(a)}" dur="{dur:.2f}s" begin="{-rnd.uniform(0, dur):.2f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="{f(y - a / 2)};{f(y - b / 2)};{f(y - a / 2)}" dur="{dur:.2f}s" begin="{-rnd.uniform(0, dur):.2f}s" repeatCount="indefinite"/></rect>'
        )
    return f'<g fill="{col}" opacity="{op}">{"".join(out)}</g>'


# ---------------------------------------------------------------- hero

def scene_style(dusk: bool) -> dict:
    if dusk:
        return dict(
            sky=[("0", "#05060c"), ("0.34", "#101024"), ("0.56", "#251a33"), ("0.7", "#4a2733"), ("0.8", "#8a3f2f"), ("0.88", "#d0703a"), ("1", "#f0a060")],
            rows=[
                dict(seed=3, base=258, n=8, hmin=14, hmax=28, fill=("#6a3c3f", "#4a2b34"), shade="#2d1a25", shade_op=0.55, rim="#ffbf86", rim_op=0.7, glow=0.5),
                dict(seed=8, base=286, n=7, hmin=20, hmax=40, fill=("#40262f", "#2b1a22"), shade="#170d14", shade_op=0.6, rim="#ffa463", rim_op=0.7, glow=0.55, sand="#ffd2a3", sand_n=2),
                dict(seed=14, base=318, n=5, hmin=28, hmax=54, fill=("#2a1a22", "#1b1117"), shade="#0b060a", shade_op=0.62, rim="#f39159", rim_op=0.65, glow=0.5, sand="#f6c08f", sand_n=2),
                dict(seed=21, base=356, n=4, hmin=34, hmax=64, fill=("#1a1015", "#0e080b"), shade="#050305", shade_op=0.6, rim="#e07c48", rim_op=0.6, glow=0.45, sand="#eaa87a", sand_n=3,
                     ripples=("#e07c48", 7, 0.1)),
            ],
            haze="#e98250", haze_op=0.32,
            giant=dict(body="#6f5a66", bands=["#b08a78", "#7a6170", "#c9a385", "#5e4b5d", "#d8b490", "#8c6d72"], night="#08060d", dark=0.9,
                       lit=0.62, limb="#ffcf9e", ring="#f6d7ae", ring_op=0.9, halo=0.55),
        )
    return dict(
        sky=[("0", "#93b8cc"), ("0.4", "#c5d9e0"), ("0.62", "#e9e5d8"), ("0.75", "#f6e3c4"), ("1", "#f9dcb0")],
        rows=[
            dict(seed=3, base=258, n=8, hmin=14, hmax=28, fill=("#f3d6a8", "#ebc690"), shade="#d4a670", shade_op=0.5, rim="#fffaf0", rim_op=0.9),
            dict(seed=8, base=286, n=7, hmin=20, hmax=40, fill=("#ebbe7c", "#e0ad69"), shade="#bd8146", shade_op=0.55, rim="#fff6e4", rim_op=0.85, sand="#fffaf2", sand_n=2),
            dict(seed=14, base=318, n=5, hmin=28, hmax=54, fill=("#dfa45c", "#d49450"), shade="#a2632d", shade_op=0.58, rim="#ffefd6", rim_op=0.8, sand="#fff6e8", sand_n=2,
                 ripples=("#a2632d", 8, 0.12)),
            dict(seed=21, base=356, n=4, hmin=34, hmax=64, fill=("#cc8b44", "#bd7b37"), shade="#86491b", shade_op=0.6, rim="#ffe2b8", rim_op=0.75, sand="#fff1dc", sand_n=3,
                 ripples=("#86491b", 7, 0.14)),
        ],
        haze="#fff7ea", haze_op=0.75,
        giant=dict(body="#d9e2e8", bands=["#c3d0d9", "#eef3f5", "#b4c4cf", "#e2e9ee", "#cdd8e0"], night="#8ea6b8", dark=0.5,
                   lit=0.7, limb="#ffffff", ring="#ffffff", ring_op=0.85, halo=0.6),
    )


def hero(p: dict, sync: str | None = None) -> str:
    dusk = p["mode"] == "dark"
    Wd, H = W, 360
    doc = Doc(Wd, H, p)
    st = scene_style(dusk)
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in st["sky"])
    doc.defs += [
        f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient>',
        f'<clipPath id="frame"><path d="{chamfer(0, 0, Wd, H, 22)}"/></clipPath>',
        '<filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="22"/></filter>',
        '<filter id="haze" x="-10%" y="-300%" width="120%" height="700%"><feGaussianBlur stdDeviation="9"/></filter>',
        '<filter id="soft" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="1.6"/></filter>',
        grain("grain", 0.05),
    ]
    hud = p["hud"] if dusk else "#3a2a1d"
    b = ['<g clip-path="url(#frame)">', f'<rect width="{Wd}" height="{H}" fill="url(#sky)"/>']

    if dusk:
        rnd = random.Random(5)
        for _ in range(110):
            x, y = rnd.uniform(4, Wd - 4), rnd.uniform(4, 200)
            r = rnd.choice((0.5, 0.6, 0.7, 0.8, 1.0, 1.3))
            b.append(
                f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="#fff4e4"><animate attributeName="opacity" '
                f'values="{rnd.uniform(0.1, 0.3):.2f};{rnd.uniform(0.6, 1):.2f};{rnd.uniform(0.1, 0.3):.2f}" dur="{rnd.uniform(3, 8):.1f}s" '
                f'begin="{-rnd.uniform(0, 8):.1f}s" repeatCount="indefinite"/></circle>'
            )
        # a meteor now and then
        doc.defs.append('<linearGradient id="met" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>')
        b.append(
            '<g opacity="0"><rect x="-70" y="-0.7" width="70" height="1.4" fill="url(#met)" transform="rotate(18)"/>'
            '<animateMotion path="M330,30 L520,92" dur="11s" keyTimes="0;0.07;1" keyPoints="0;1;1" calcMode="linear" repeatCount="indefinite"/>'
            '<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;0.03;0.07;1" dur="11s" repeatCount="indefinite"/></g>'
        )
        # the sun has just set: an ember glow on the horizon
        b.append('<ellipse cx="430" cy="266" rx="330" ry="60" fill="#ff8a45" opacity="0.45" filter="url(#glow)"/>')
        b.append('<ellipse cx="470" cy="262" rx="130" ry="24" fill="#ffd39a" opacity="0.5" filter="url(#glow)"/>')
        b.append(giant(doc, 728, 274, 172, st["giant"], tilt=-30, sun=(-1.0, -0.15)))
    else:
        b.append(giant(doc, 728, 274, 172, st["giant"], tilt=-30, sun=(-1.0, -0.7), op=0.9))
        b.append('<circle cx="560" cy="84" r="84" fill="#fffaf0" opacity="0.75" filter="url(#glow)"/>')
        b.append('<circle cx="560" cy="84" r="26" fill="#fffdf6"/>')

    rows = [DuneRow(L["seed"], L["base"], L["n"], L["hmin"], L["hmax"]) for L in st["rows"]]
    haze = lambda y, op: (f'<rect x="-40" y="{y}" width="{Wd + 80}" height="20" rx="10" fill="{st["haze"]}" opacity="{op:.2f}" filter="url(#haze)">'
                          f'<animateTransform attributeName="transform" type="translate" values="0 0;26 0;0 0" dur="34s" repeatCount="indefinite"/></rect>')
    b.append(haze(232, st["haze_op"]))
    b.append(draw_row(doc, rows[0], st["rows"][0]))
    b.append(haze(258, st["haze_op"] * 0.7))
    b.append(draw_row(doc, rows[1], st["rows"][1]))
    # the station stands on the second row of dunes
    sx = 596
    sy = rows[1].y_at(sx) + 2
    b.append(station(sx, sy, 76, p, dusk))
    b.append(haze(284, st["haze_op"] * 0.4))
    b.append(draw_row(doc, rows[2], st["rows"][2]))
    b.append(draw_row(doc, rows[3], st["rows"][3]))

    # reticle on the beacon, with a label
    tx, ty = sx, sy - 76 - 10
    b.append(
        f'<g opacity="0.9"><circle cx="{f(tx)}" cy="{f(ty)}" r="15" fill="none" stroke="{hud}" stroke-width="1" stroke-dasharray="5 3">'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {f(tx)} {f(ty)}" to="360 {f(tx)} {f(ty)}" dur="12s" repeatCount="indefinite"/></circle>'
        f'<path d="M{f(tx - 23)},{f(ty)} L{f(tx - 18)},{f(ty)} M{f(tx + 18)},{f(ty)} L{f(tx + 23)},{f(ty)} M{f(tx)},{f(ty - 23)} L{f(tx)},{f(ty - 18)}" stroke="{hud}" stroke-width="1"/></g>'
    )
    b.append(f'<path d="M{f(tx + 13)},{f(ty - 9)} L{f(tx + 32)},{f(ty - 28)} L{f(tx + 44)},{f(ty - 28)}" fill="none" stroke="{hud}" stroke-width="0.9" opacity="0.85"/>')
    b.append(doc.text(tx + 48, ty - 25, "STATION 07", "mono", 500, 9.5, hud, ls=1.4))
    b.append(doc.text(tx + 48, ty - 13, "TRANSMITTING", "mono", 400, 8, hud, ls=1.4, op=0.75))

    # HUD frame
    b.append(brackets(14, 14, Wd - 28, H - 28, hud, 16, 1.4, 0.85))
    b.append(doc.text(34, 38, "HISOKADRIP // FIELD STATION 07", "wide", 400, 9, hud, ls=2.2, op=0.95))
    b.append(heading_tape(doc, 452, 28, 110, hud))
    live = "SIGNAL LIVE"
    lw = doc.tw(live, "wide", 400, 9, 2.2)
    b.append(f'<circle cx="{f(Wd - 34 - lw - 11)}" cy="34.8" r="3.3" fill="{p["teal"]}"><animate attributeName="opacity" values="1;0.25;1" dur="1.4s" repeatCount="indefinite"/></circle>')
    b.append(doc.text(Wd - 34, 38, live, "wide", 400, 9, hud, anchor="end", ls=2.2, op=0.95))

    # bottom status bar
    bar_fill = "#0c090b" if dusk else "#fbf6ec"
    b.append(f'<rect x="28" y="322" width="{Wd - 56}" height="22" fill="{bar_fill}" opacity="{0.55 if dusk else 0.72}"/>')
    b.append(f'<line x1="28" y1="322" x2="{Wd - 28}" y2="322" stroke="{hud}" stroke-width="1" opacity="0.4"/>')
    b.append(doc.text(40, 337, "ERG-7  ·  10.85°N  76.27°E", "mono", 400, 10, hud, ls=1.5))
    b.append(waveform(Wd / 2 - 60, 333, 120, 12, 30, hud, 3, 0.8))
    if sync:
        b.append(doc.text(Wd - 40, 337, f"LAST SYNC {sync}", "mono", 400, 10, hud, anchor="end", ls=1.5))

    # words
    x0 = 48
    text_col = p["text"] if dusk else "#271c14"
    sub_col = "#d8c8b0" if dusk else "#4a3a2c"
    b.append(doc.text(x0 + 2, 94, "HELLO, I'M", "wide", 700, 11, p["hud"] if dusk else p["rust"], ls=5))
    doc.defs.append(
        f'<linearGradient id="namefill" x1="0" y1="104" x2="0" y2="160" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{"#fff6e6" if dusk else "#2c1f15"}"/>'
        f'<stop offset="1" stop-color="{"#e2b685" if dusk else "#6e4626"}"/></linearGradient>'
    )
    if dusk:
        b.append(doc.text(x0, 162, "MAZY", "display", 400, 72, "#ff9a4a", ls=20, op=0.35, extra=' filter="url(#soft)"'))
    b.append(doc.text(x0, 162, "MAZY", "display", 400, 72, "url(#namefill)", ls=20))
    nw = doc.tw("MAZY", "display", 400, 72, 20) - 20
    b.append(f'<rect x="{x0 + 2}" y="178" width="{f(nw)}" height="1" fill="{text_col}" opacity="0.3"/>')
    b.append(f'<rect x="{x0 + 2}" y="177" width="52" height="3" fill="{p["rust"]}"><animate attributeName="width" values="52;84;52" dur="6s" repeatCount="indefinite"/></rect>')
    b.append(doc.text(x0 + 2, 208, "AI & ML student  ·  I build Windows & Android apps", "sans", 500, 16, text_col))
    b.append(cycle_lines(doc, x0 + 2, 238, [
        "> building apps that free up space",
        "> learning by building things from scratch",
        "> freelance with BMYTech · Kerala, India",
    ], "mono", 400, 13, sub_col, p["rust"], hold=4.5))

    # a scan line that sweeps across now and then
    b.append(
        f'<rect x="-8" y="0" width="2" height="{H}" fill="{hud}" opacity="0">'
        f'<animate attributeName="x" values="-8;-8;{Wd + 8}" keyTimes="0;0.72;1" dur="12s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;0;0.45;0" keyTimes="0;0.72;0.76;1" dur="12s" repeatCount="indefinite"/></rect>'
    )
    b.append(f'<rect width="{Wd}" height="{H}" filter="url(#grain)"/>')
    b.append("</g>")
    b.append(f'<path d="{chamfer(0.5, 0.5, Wd - 1, H - 1, 22)}" fill="none" stroke="{p["line2"]}"/>')
    doc.add(*b)
    return doc.render(ALT["hero_title"], ALT["hero"])


# ---------------------------------------------------------------- about (dossier)

ABOUT_ROWS = [
    ("01", "NAME", "Mazy · @HisokaDrip"),
    ("02", "STUDY", "B.Tech CSE (AI & ML) · class of 2027"),
    ("03", "BASED", "Kerala, India"),
    ("04", "BUILDS", "Windows & Android apps, AI tools"),
    ("05", "FOCUS", "Learning by building things from scratch"),
    ("06", "CERTIFIED", "AWS Solutions Architect – Associate"),
    ("07", "WORK", "Freelance with BMYTech"),
]


def radar(doc: Doc, cx, cy, r, p, seed=2, period=4.0) -> str:
    col, line = p["teal"], p["line2"]
    out = [f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{p["panel2"]}" stroke="{line}"/>']
    for k in (0.33, 0.66):
        out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r * k)}" fill="none" stroke="{line}" stroke-dasharray="2 3"/>')
    out.append(f'<path d="M{f(cx - r)},{f(cy)} L{f(cx + r)},{f(cy)} M{f(cx)},{f(cy - r)} L{f(cx)},{f(cy + r)}" stroke="{line}"/>')
    ticks = []
    for k in range(36):
        a = math.radians(k * 10)
        r2 = r + (5 if k % 9 == 0 else 2.5)
        ticks.append(f"M{f(cx + r * math.cos(a))},{f(cy + r * math.sin(a))}L{f(cx + r2 * math.cos(a))},{f(cy + r2 * math.sin(a))}")
    out.append(f'<path d="{"".join(ticks)}" stroke="{p["muted"]}" stroke-width="1"/>')
    sl = []
    for i in range(14):
        a0, a1 = math.radians(-i * 3.5), math.radians(-(i + 1) * 3.5)
        sl.append(f'<path d="M{f(cx)},{f(cy)} L{f(cx + r * math.cos(a0))},{f(cy + r * math.sin(a0))} '
                  f'A{f(r)},{f(r)} 0 0 0 {f(cx + r * math.cos(a1))},{f(cy + r * math.sin(a1))} Z" fill="{col}" opacity="{0.42 * (1 - i / 14) ** 1.6:.3f}"/>')
    out.append(
        f'<g>{"".join(sl)}<line x1="{f(cx)}" y1="{f(cy)}" x2="{f(cx + r)}" y2="{f(cy)}" stroke="{col}" stroke-width="1.4"/>'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {f(cx)} {f(cy)}" to="360 {f(cx)} {f(cy)}" dur="{period}s" repeatCount="indefinite"/></g>'
    )
    rnd = random.Random(seed)
    for _ in range(5):
        a = rnd.uniform(0, 360)
        rr = rnd.uniform(0.25, 0.9) * r
        bx, by = cx + rr * math.cos(math.radians(a)), cy + rr * math.sin(math.radians(a))
        begin = a / 360 * period
        out.append(
            f'<circle cx="{f(bx)}" cy="{f(by)}" r="2.6" fill="{col}" opacity="0.15">'
            f'<animate attributeName="opacity" values="1;0.12;0.12" keyTimes="0;0.7;1" dur="{period}s" begin="{begin:.2f}s" repeatCount="indefinite"/></circle>'
        )
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="2" fill="{col}"/>')
    return "".join(out)


def about(p: dict) -> str:
    Wd, H = W, 228
    doc = Doc(Wd, H, p)
    b = [panel(doc, 0, 0, Wd, H, 16, topo_seed=21)]
    b.append(doc.text(30, 38, "DOSSIER", "wide", 700, 11, p["hud"], ls=4.5))
    dw = doc.tw("DOSSIER", "wide", 700, 11, 4.5)
    right = "FILE 07  ·  CLEARANCE: PUBLIC"
    rw = doc.tw(right, "mono", 400, 9.5, 1.6)
    b.append(f'<line x1="{f(30 + dw + 18)}" y1="34.5" x2="{f(Wd - 30 - rw - 18)}" y2="34.5" stroke="{p["line2"]}"/>')
    b.append(doc.text(Wd - 30, 38, right, "mono", 400, 9.5, p["muted"], anchor="end", ls=1.6))
    b.append(emblem(104, 132, 40, p))
    b.append(doc.text(104, 210, "MZ-07", "mono", 500, 9.5, p["muted"], anchor="middle", ls=2))
    lx, vx, y0, step = 200, 300, 72, 21.5
    for i, (code, label, value) in enumerate(ABOUT_ROWS):
        y = y0 + i * step
        b.append(doc.text(lx, y, code, "mono", 400, 9, p["hud"], op=0.8))
        b.append(doc.text(lx + 22, y, label, "mono", 500, 9.5, p["muted"], ls=1.6))
        b.append(typed(doc, vx, y, value, "sans", 500, 14, p["text"], start=0.25 + i * 0.32))
        b.append(f'<line x1="{lx}" y1="{f(y + 7.5)}" x2="660" y2="{f(y + 7.5)}" stroke="{p["line"]}" opacity="0.7"/>')
    last_w = doc.tw(ABOUT_ROWS[-1][2], "sans", 500, 14)
    ly = y0 + (len(ABOUT_ROWS) - 1) * step
    b.append(f'<rect x="{f(vx + last_w + 5)}" y="{f(ly - 11)}" width="7" height="13" fill="{p["rust"]}">'
             f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.1s" repeatCount="indefinite"/></rect>')
    b.append(radar(doc, 772, 124, 58, p))
    b.append(doc.text(772, 210, "SCANNING FOR NEW IDEAS", "mono", 400, 8.5, p["muted"], anchor="middle", ls=1.4))
    doc.add(*b)
    return doc.render("About Mazy", " ".join(f"{l.title()}: {v}." for _, l, v in ABOUT_ROWS))


# ---------------------------------------------------------------- headings

HEADINGS = {
    "apps": ("Apps", "01", "DEPLOYED · DOWNLOAD AND USE", "download and use"),
    "projects": ("Projects", "02", "RESEARCH LOG · BUILT FROM SCRATCH", "built from scratch"),
    "toolbox": ("Toolkit", "03", "LOADOUT · WHAT I USE", "what I use"),
    "numbers": ("Telemetry", "04", "THIS YEAR ON GITHUB", "this year on GitHub"),
    "activity": ("Activity", "05", "DUNE MAP · A YEAR OF COMMITS", "a year of commits"),
}


def heading_alt(key: str) -> str:
    title, _, _, en = HEADINGS[key]
    return f"{title}: {en}"


def heading(p: dict, key: str) -> str:
    title, code, sub, _ = HEADINGS[key]
    Wd, H = W, 62
    doc = Doc(Wd, H, p)
    b = [f'<path d="{chamfer(2, 15, 44, 30, 7)}" fill="{p["panel"]}" stroke="{p["hud"]}" stroke-width="1.2"/>']
    b.append(doc.text(24, 34.5, code, "mono", 500, 12, p["hud"], anchor="middle", ls=1))
    t = title.upper()
    b.append(doc.text(62, 41, t, "display", 400, 23, p["text"], ls=6))
    tw_ = doc.tw(t, "display", 400, 23, 6)
    sw = doc.tw(sub, "wide", 400, 8.5, 2.2)
    x1, x2 = 62 + tw_ + 14, Wd - 4 - sw - 18
    ticks = "".join(f"M{f(x)},30 L{f(x)},{34 if (x - x1) % 40 else 36}" for x in range(int(x1) + 4, int(x2) - 4, 8))
    b.append(f'<line x1="{f(x1)}" y1="30" x2="{f(x2)}" y2="30" stroke="{p["line2"]}"/>')
    b.append(f'<path d="{ticks}" stroke="{p["line2"]}" stroke-width="1"/>')
    b.append(
        f'<rect x="{f(x1)}" y="28.5" width="26" height="3" fill="{p["hud"]}">'
        f'<animate attributeName="x" values="{f(x1)};{f(x2 - 26)}" dur="5s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.9;1" dur="5s" repeatCount="indefinite"/></rect>'
    )
    b.append(doc.text(Wd - 4, 34, sub, "wide", 400, 8.5, p["muted"], anchor="end", ls=2.2))
    doc.add(*b)
    return doc.render(heading_alt(key))


# ---------------------------------------------------------------- app and project cards

def open_label(doc: Doc, x_end, y, p, word="OPEN") -> str:
    aw = doc.tw("→", "sans", 500, 14)
    return (doc.text(x_end, y + 0.5, "→", "sans", 500, 14, p["hud"], anchor="end")
            + doc.text(x_end - aw - 8, y, word, "wide", 700, 9, p["hud"], anchor="end", ls=2.4))


def index_tag(doc: Doc, x_end, y, label, seed) -> str:
    p = doc.p
    w = doc.tw(label, "mono", 500, 10, 1.6)
    return (doc.text(x_end, y, label, "mono", 500, 10, p["muted"], anchor="end", ls=1.6)
            + barcode(x_end - w - 44, y - 9, 36, 10, seed, p["muted"], 0.5))


def app_card(p: dict, name: str, kind: str, lang: str, text: str, icon_uri: str | None,
             version: str | None, idx: int, wide: bool = False) -> str:
    Wd, H = (W, 184) if wide else (432, 182)
    doc = Doc(Wd, H, p)
    b = [panel(doc, 0, 0, Wd, H, 16, topo_seed=40 + idx)]
    isz = 92 if wide else 62
    ix, iy = 30, 30 if wide else 28
    if icon_uri:
        cid = doc.uid("ic")
        doc.defs.append(f'<clipPath id="{cid}"><rect x="{ix}" y="{iy}" width="{isz}" height="{isz}" rx="{isz * 0.22:.1f}"/></clipPath>')
        b.append(f'<rect x="{ix}" y="{iy + 3}" width="{isz}" height="{isz}" rx="{isz * 0.22:.1f}" fill="#000" opacity="{0.4 if p["mode"] == "dark" else 0.12}"/>')
        b.append(f'<image href="{icon_uri}" x="{ix}" y="{iy}" width="{isz}" height="{isz}" clip-path="url(#{cid})"/>')
        scan = doc.uid("sc")
        doc.defs.append(f'<linearGradient id="{scan}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{p["hud"]}" stop-opacity="0"/>'
                        f'<stop offset="1" stop-color="{p["hud"]}" stop-opacity="0.55"/></linearGradient>')
        b.append(
            f'<g clip-path="url(#{cid})"><rect x="{ix}" y="{iy - 18}" width="{isz}" height="18" fill="url(#{scan})">'
            f'<animate attributeName="y" values="{iy - 18};{iy - 18};{iy + isz}" keyTimes="0;0.7;1" dur="{5 + idx * 0.7:.1f}s" repeatCount="indefinite"/></rect></g>'
        )
    b.append(brackets(ix - 7, iy - 7, isz + 14, isz + 14, p["hud"], 8, 1.2, 0.85))
    nx = ix + isz + 24
    size = 32.0 if wide else 24.0
    while size > 16 and doc.tw(name, "grotesk", 600, size, 0.2) > Wd - nx - (220 if wide else 118):
        size -= 0.5
    b.append(doc.text(nx, iy + (30 if wide else 24), name, "grotesk", 600, size, p["text"], ls=0.2))
    cy = iy + (46 if wide else 38)
    cx = nx
    chips = [(kind.upper(), None), (lang.upper(), lang_color(lang, p))]
    for label, dot in chips:
        svg, cw = chip(doc, cx, cy, label, dot)
        b.append(svg)
        cx += cw + 7
    release = f"LATEST RELEASE  {version}" if version else "SOURCE ON GITHUB"
    if wide:
        lines = wrap(doc, text, "sans", 400, 14.5, Wd - nx - 210, 3)
        for i, line in enumerate(lines):
            b.append(doc.text(nx, iy + 96 + i * 21, line, "sans", 400, 14.5, p["dim"]))
        b.append(index_tag(doc, Wd - 30, 40, f"A-{idx + 1:02d}", idx + 3))
        b.append(status(doc, Wd - 30, 100, version))
        b.append(open_label(doc, Wd - 30, H - 26, p))
    else:
        lines = wrap(doc, text, "sans", 400, 13.5, Wd - 56, 2)
        for i, line in enumerate(lines):
            b.append(doc.text(28, 120 + i * 19.5, line, "sans", 400, 13.5, p["dim"]))
        b.append(index_tag(doc, Wd - 26, 38, f"A-{idx + 1:02d}", idx + 3))
        b.append(f'<rect x="28" y="{H - 25}" width="5" height="5" fill="{p["teal"]}" transform="rotate(45 30.5 {H - 22.5})"/>')
        b.append(doc.text(40, H - 18.5, release, "mono", 500, 9, p["muted"], ls=1.4))
        b.append(open_label(doc, Wd - 26, H - 18, p))
    doc.add(*b)
    v = f", version {version}" if version else ""
    return doc.render(f"{name}: {kind} in {lang}{v}", text)


def status(doc: Doc, x_end, y, version) -> str:
    """The status block on the wide card."""
    p = doc.p
    out = []
    rows = [("STATUS", "READY", p["teal"]), ("RELEASE", version or "SOURCE", p["text"])]
    for i, (k, v, col) in enumerate(rows):
        yy = y + i * 20
        out.append(doc.text(x_end - 132, yy, k, "mono", 400, 9, p["muted"], ls=1.6))
        out.append(doc.text(x_end, yy, v, "mono", 500, 10, col, anchor="end", ls=1.2))
    out.append(f'<circle cx="{f(x_end - doc.tw("READY", "mono", 500, 10, 1.2) - 9)}" cy="{f(y - 3.5)}" r="3" fill="{p["teal"]}">'
               f'<animate attributeName="opacity" values="1;0.3;1" dur="1.6s" repeatCount="indefinite"/></circle>')
    return "".join(out)


MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def project_card(p: dict, name: str, text: str, lang: str, idx: int, extra: dict | None = None) -> str:
    Wd, H = 432, 162
    doc = Doc(Wd, H, p)
    b = [panel(doc, 0, 0, Wd, H, 16, topo_seed=60 + idx)]
    b.append(index_tag(doc, Wd - 26, 36, f"P-{idx + 1:02d}", idx + 11))
    size = 23.0
    while size > 16 and doc.tw(name, "grotesk", 600, size, 0.2) > Wd - 28 - 132:
        size -= 0.5
    b.append(doc.text(28, 46, name, "grotesk", 600, size, p["text"], ls=0.2))
    lines = wrap(doc, text, "sans", 400, 13.2, Wd - 56, 3)
    for i, line in enumerate(lines):
        b.append(doc.text(28, 74 + i * 19, line, "sans", 400, 13.2, p["dim"]))
    col = lang_color(lang, p)
    b.append(f'<rect x="28" y="{H - 28}" width="7" height="7" fill="{col}" transform="rotate(45 31.5 {H - 24.5})"/>')
    b.append(doc.text(44, H - 20.5, lang.upper(), "mono", 500, 9.5, p["dim"], ls=1.6))
    pushed = (extra or {}).get("pushed")
    if pushed:
        try:
            d = dt.date.fromisoformat(pushed[:10])
            lw = doc.tw(lang.upper(), "mono", 500, 9.5, 1.6)
            b.append(doc.text(44 + lw + 16, H - 20.5, f"UPDATED {MONTHS[d.month - 1]} {d.year}", "mono", 400, 9, p["muted"], ls=1.4))
        except ValueError:
            pass
    b.append(open_label(doc, Wd - 26, H - 20, p, "READ"))
    doc.add(*b)
    return doc.render(f"{name} ({lang})", text)


# ---------------------------------------------------------------- toolkit

TOOLBOX = [
    ("A", "LANGUAGES", ["Python", "Go", "Kotlin", "C# / .NET", "JavaScript"]),
    ("B", "BUILDING", ["Android · Jetpack Compose", "Windows · Wails, WPF", "Machine learning · NumPy", "Automation · GitHub Actions"]),
    ("C", "TOOLS", ["AWS · certified architect", "Git & GitHub", "Linux", "Security tooling"]),
]


def toolbox(p: dict) -> str:
    Wd, H = W, 212
    doc = Doc(Wd, H, p)
    b = []
    cw, gap = (Wd - 24) / 3, 12
    for i, (code, title, items) in enumerate(TOOLBOX):
        x = i * (cw + gap)
        b.append(panel(doc, x, 0, cw, H, 14, topo_seed=80 + i))
        b.append(doc.text(x + 24, 34, f"SLOT {code}", "mono", 500, 9.5, p["hud"], ls=2))
        b.append(doc.text(x + 24, 56, title, "wide", 700, 12, p["text"], ls=3))
        b.append(f'<line x1="{f(x + 24)}" y1="70" x2="{f(x + cw - 24)}" y2="70" stroke="{p["line2"]}"/>')
        b.append(f'<rect x="{f(x + 24)}" y="69" width="28" height="3" fill="{p["hud"]}"/>')
        for j, item in enumerate(items):
            y = 98 + j * 24
            main, _, rest = item.partition(" · ")
            b.append(f'<path d="M{f(x + 26)},{f(y - 4.5)} l4,-4 l4,4 l-4,4 Z" fill="none" stroke="{p["hud"]}" stroke-width="1.2"/>')
            b.append(doc.text(x + 42, y, main, "sans", 500, 14, p["text"]))
            if rest:
                mw = doc.tw(main, "sans", 500, 14)
                b.append(doc.text(x + 42 + mw + 8, y, rest, "sans", 400, 13, p["muted"]))
        b.append(doc.text(x + cw - 24, 34, f"{len(items):02d} ITEMS", "mono", 400, 9, p["muted"], anchor="end", ls=1.4))
    doc.add(*b)
    return doc.render("Toolkit", " ".join(f"{t.title()}: {', '.join(i.replace(' · ', ' with ') for i in items)}." for _, t, items in TOOLBOX))


# ---------------------------------------------------------------- telemetry

def numbers_svg(p: dict, stats: dict) -> str:
    """stats: total, longest, current, repo_langs (one language per repo), app_icons (data URIs),
    langs [(name, percent)], days [(YYYY-MM-DD, count)]."""
    Wd = W
    tw_, th, gap = (Wd - 36) / 4, 160, 12
    lang_h = 104
    H = th + gap + lang_h
    doc = Doc(Wd, H, p)
    b = []
    big = lambda x, y, s: doc.text(x, y, s, "display", 400, 36, p["text"], ls=1)

    # 1. contributions + weekly bars
    x = 0
    b.append(panel(doc, x, 0, tw_, th, 14, topo_seed=101))
    b.append(doc.text(x + 22, 32, "CONTRIBUTIONS", "mono", 500, 9.5, p["hud"], ls=1.8))
    b.append(big(x + 20, 78, f"{stats['total']:,}"))
    b.append(doc.text(x + 22, 98, "IN THE LAST 12 MONTHS", "mono", 400, 8.5, p["muted"], ls=1.2))
    weeks = []
    days = stats.get("days") or []
    for i in range(0, len(days), 7):
        weeks.append(sum(c for _, c in days[i:i + 7]))
    weeks = weeks[-26:]
    if weeks:
        mx = max(weeks) or 1
        bw = (tw_ - 44) / len(weeks)
        for i, v in enumerate(weeks):
            h = max(1.5, 34 * v / mx)
            bx, by = x + 22 + i * bw, 142
            last = i == len(weeks) - 1
            b.append(
                f'<rect x="{f(bx)}" y="{f(by - h)}" width="{f(bw * 0.62)}" height="{f(h)}" fill="{p["rust"] if last else p["hud"]}" opacity="{1 if last else 0.75}">'
                f'<animate attributeName="height" values="0;{f(h)}" dur="0.9s" begin="{0.03 * i:.2f}s" fill="freeze"/>'
                f'<animate attributeName="y" values="{f(by)};{f(by - h)}" dur="0.9s" begin="{0.03 * i:.2f}s" fill="freeze"/></rect>'
            )
        b.append(f'<line x1="{f(x + 22)}" y1="142.5" x2="{f(x + tw_ - 22)}" y2="142.5" stroke="{p["line2"]}"/>')

    # 2. streaks
    x = tw_ + gap
    b.append(panel(doc, x, 0, tw_, th, 14, topo_seed=102))
    b.append(doc.text(x + 22, 32, "LONGEST STREAK", "mono", 500, 9.5, p["hud"], ls=1.8))
    num = str(stats["longest"])
    b.append(big(x + 20, 78, num))
    nw = doc.tw(num, "display", 400, 36, 1)
    b.append(doc.text(x + 26 + nw, 78, "DAYS", "wide", 700, 10, p["dim"], ls=2))
    b.append(doc.text(x + 22, 98, "DAYS IN A ROW WITH COMMITS", "mono", 400, 8.5, p["muted"], ls=1.2))
    cur, lon = stats["current"], max(stats["longest"], 1)
    track_w = tw_ - 44
    fill_w = track_w * min(cur / lon, 1)
    b.append(doc.text(x + 22, 124, f"CURRENT  {cur}", "mono", 500, 9.5, p["text"], ls=1.6))
    b.append(doc.text(x + tw_ - 22, 124, f"{round(100 * cur / lon)}% OF BEST", "mono", 400, 8.5, p["muted"], anchor="end", ls=1.2))
    b.append(f'<path d="{chamfer(x + 22, 134, track_w, 9, 3)}" fill="{p["panel2"]}" stroke="{p["line2"]}"/>')
    b.append(f'<rect x="{f(x + 24)}" y="136" width="{f(max(fill_w - 4, 0))}" height="5" fill="{p["teal"]}">'
             f'<animate attributeName="width" values="0;{f(max(fill_w - 4, 0))}" dur="1.4s" fill="freeze"/></rect>')

    # 3. repos as dots
    x = 2 * (tw_ + gap)
    b.append(panel(doc, x, 0, tw_, th, 14, topo_seed=103))
    b.append(doc.text(x + 22, 32, "PUBLIC REPOS", "mono", 500, 9.5, p["hud"], ls=1.8))
    langs_list = stats.get("repo_langs") or []
    b.append(big(x + 20, 78, str(len(langs_list))))
    b.append(doc.text(x + 22, 98, "ONE DOT PER REPO", "mono", 400, 8.5, p["muted"], ls=1.2))
    per_row = 16
    sp = (tw_ - 44) / per_row
    counts = {l: langs_list.count(l) for l in set(langs_list)}
    order = sorted(langs_list, key=lambda l: (l == "other", -counts[l], l))
    for i, lg in enumerate(order[: per_row * 4]):
        dx, dy = x + 22 + sp / 2 + (i % per_row) * sp, 116 + (i // per_row) * 10
        b.append(f'<rect x="{f(dx - 3)}" y="{f(dy - 3)}" width="6" height="6" fill="{lang_color(lg, p)}" opacity="0">'
                 f'<animate attributeName="opacity" values="0;1" dur="0.2s" begin="{0.02 * i:.2f}s" fill="freeze"/></rect>')

    # 4. apps
    x = 3 * (tw_ + gap)
    b.append(panel(doc, x, 0, tw_, th, 14, topo_seed=104))
    b.append(doc.text(x + 22, 32, "APPS SHIPPED", "mono", 500, 9.5, p["hud"], ls=1.8))
    icons = stats.get("app_icons") or []
    b.append(big(x + 20, 78, str(stats.get("apps", len(icons)))))
    b.append(doc.text(x + 22, 98, "READY TO DOWNLOAD", "mono", 400, 8.5, p["muted"], ls=1.2))
    isz, ig = 28, 6
    for i, uri in enumerate(icons[:5]):
        ix = x + 22 + i * (isz + ig)
        cid = doc.uid("ai")
        doc.defs.append(f'<clipPath id="{cid}"><rect x="{f(ix)}" y="118" width="{isz}" height="{isz}" rx="6"/></clipPath>')
        b.append(f'<image href="{uri}" x="{f(ix)}" y="118" width="{isz}" height="{isz}" clip-path="url(#{cid})" opacity="0">'
                 f'<animate attributeName="opacity" values="0;1" dur="0.4s" begin="{0.15 * i:.2f}s" fill="freeze"/></image>')

    # languages bar
    y0 = th + gap
    b.append(panel(doc, 0, y0, Wd, lang_h, 14, topo_seed=105))
    b.append(doc.text(22, y0 + 30, "LANGUAGES", "mono", 500, 9.5, p["hud"], ls=1.8))
    b.append(doc.text(Wd - 22, y0 + 30, "SHARE OF CODE ACROSS PUBLIC REPOS", "mono", 400, 8.5, p["muted"], anchor="end", ls=1.2))
    bx, bw_, by = 22, Wd - 44, y0 + 44
    cx = bx
    langs = stats.get("langs") or []
    tot = sum(v for _, v in langs) or 1
    for i, (name, pc) in enumerate(langs):
        w = bw_ * pc / tot
        b.append(f'<rect x="{f(cx)}" y="{f(by)}" width="{f(max(w - 2, 1))}" height="10" fill="{lang_color(name, p)}">'
                 f'<animate attributeName="width" values="0;{f(max(w - 2, 1))}" dur="0.6s" begin="{0.12 * i:.2f}s" fill="freeze"/></rect>')
        cx += w
    lx = bx
    for name, pc in langs:
        label = f"{name} {pc}%"
        b.append(f'<rect x="{f(lx)}" y="{f(y0 + 74)}" width="8" height="8" fill="{lang_color(name, p)}"/>')
        b.append(doc.text(lx + 14, y0 + 82, name, "sans", 500, 13, p["text"]))
        nw = doc.tw(name, "sans", 500, 13)
        b.append(doc.text(lx + 14 + nw + 6, y0 + 82, f"{pc}%", "mono", 400, 11, p["muted"]))
        lx += 14 + nw + 6 + doc.tw(f"{pc}%", "mono", 400, 11) + 24
    doc.add(*b)
    return doc.render("Telemetry", stats.get("alt", ""))


# ---------------------------------------------------------------- activity: the dune map

def _smooth(pts) -> str:
    """Catmull-Rom through points, as cubic Beziers."""
    d = f"M{P(pts[0])}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{P(c1)} {P(c2)} {P(p2)}"
    return d


def activity(p: dict, days: list[tuple[str, int]], total: int) -> str:
    """days: (YYYY-MM-DD, count) for about a year, oldest first, starting on a Sunday."""
    dusk = p["mode"] == "dark"
    Wd, H = W, 248
    doc = Doc(Wd, H, p)
    b = [panel(doc, 0, 0, Wd, H, 16)]
    b.append(doc.text(26, 36, "DUNE MAP", "wide", 700, 11, p["hud"], ls=4))
    right = f"{total:,} CONTRIBUTIONS  ·  LAST 12 MONTHS"
    b.append(doc.text(Wd - 26, 36, right, "mono", 400, 9.5, p["muted"], anchor="end", ls=1.4))
    weeks = (len(days) + 6) // 7
    x0, x1 = 58, Wd - 30
    step = (x1 - x0) / max(weeks - 1, 1)
    mx = max((c for _, c in days), default=1) or 1
    peak_h = 52
    base0, gapy = 104, 17.5
    rows_fill = (["#3a2a2c", "#33252a", "#2c2026", "#261b21", "#20171c", "#1a1217", "#150e12"] if dusk
                 else ["#f4e2c4", "#efd8b2", "#eacc9f", "#e4c08c", "#ddb27a", "#d6a46a", "#cf975c"])
    crest = (["#7e5a4c", "#916450", "#a56e52", "#bb7a52", "#d08552", "#e39156", "#f29e5b"] if dusk
             else ["#e2c28e", "#d9b37b", "#cfa368", "#c59457", "#ba8448", "#ae753b", "#a2672f"])
    grid = [[0] * weeks for _ in range(7)]
    dates = {}
    for i, (d, c) in enumerate(days):
        w, r = divmod(i, 7)
        if w < weeks:
            grid[r][w] = c
            dates[(r, w)] = d
    cut = base0 + 6 * gapy + 8
    clip = doc.uid("rc")
    doc.defs.append(f'<clipPath id="{clip}"><rect x="{x0 - 20}" y="40" width="{x1 - x0 + 40}" height="{f(cut - 40)}"/></clipPath>')
    b.append(f'<g clip-path="url(#{clip})">')
    for r in range(7):
        base = base0 + r * gapy
        pts = [(x0 - 14, base)]
        for w in range(weeks):
            v = grid[r][w]
            pts.append((x0 + w * step, base - peak_h * (v / mx) ** 0.6))
        pts.append((x1 + 14, base))
        edge = _smooth(pts)
        body = edge + f" L{f(x1 + 14)},{f(base + 40)} L{f(x0 - 14)},{f(base + 40)} Z"
        b.append(f'<path d="{body}" fill="{rows_fill[r]}"/>')
        b.append(f'<path d="{edge}" fill="none" stroke="{crest[r]}" stroke-width="{1 + r * 0.12:.2f}" stroke-linejoin="round"/>')
    b.append("</g>")
    b.append(f'<line x1="{x0 - 14}" y1="{cut}" x2="{x1 + 14}" y2="{cut}" stroke="{p["line2"]}"/>')
    for r, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
        b.append(doc.text(22, base0 + r * gapy + 3, name, "mono", 400, 8, p["muted"], ls=1))
    # month labels at the first week of each month
    last_m = None
    for w in range(weeks):
        d = dates.get((0, w))
        if not d:
            continue
        m = int(d[5:7])
        if m != last_m:
            if last_m is not None and x0 + w * step < x1 - 44:
                b.append(f'<line x1="{f(x0 + w * step)}" y1="{cut}" x2="{f(x0 + w * step)}" y2="{cut + 5}" stroke="{p["line2"]}"/>')
                b.append(doc.text(x0 + w * step + 3, cut + 17, MONTHS[m - 1], "mono", 400, 8.5, p["muted"], ls=1.2))
            last_m = m
    # the busiest day
    if days:
        i_max = max(range(len(days)), key=lambda i: (days[i][1], i))
        w, r = divmod(i_max, 7)
        px = x0 + w * step
        py = base0 + r * gapy - peak_h * (days[i_max][1] / mx) ** 0.6
        d = dt.date.fromisoformat(days[i_max][0])
        label = f"PEAK {days[i_max][1]} · {d.day} {MONTHS[d.month - 1]}"
        ly = max(py - 14, 58)
        b.append(f'<path d="M{f(px)},{f(py - 8)} l4,4 l-4,4 l-4,-4 Z" fill="{p["hud"]}"/>')
        lw = doc.tw(label, "mono", 500, 9, 1.2)
        left = px > Wd / 2
        lx = px - 22 - lw if left else px + 22
        b.append(f'<path d="{chamfer(lx - 6, ly - 12, lw + 12, 17, 4)}" fill="{p["panel"]}" stroke="{p["hud"]}" stroke-width="0.8" opacity="0.95"/>')
        sx_ = -1 if left else 1
        b.append(f'<path d="M{f(px + 3 * sx_)},{f(py - 7)} L{f(px + 10 * sx_)},{f(ly - 3.5)} L{f(px + 16 * sx_)},{f(ly - 3.5)}" fill="none" stroke="{p["hud"]}" stroke-width="0.9"/>')
        b.append(doc.text(lx, ly, label, "mono", 500, 9, p["hud"], ls=1.2))
    # the scan line
    b.append(
        f'<g opacity="0"><line x1="0" y1="56" x2="0" y2="{cut}" stroke="{p["hud"]}" stroke-width="1.2"/>'
        f'<animateTransform attributeName="transform" type="translate" values="{x0} 0;{x1} 0" dur="9s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;0.7;0.7;0" keyTimes="0;0.05;0.9;1" dur="9s" repeatCount="indefinite"/></g>'
    )
    # today
    b.append(f'<circle cx="{f(x1)}" cy="{f(cut - 6)}" r="3" fill="{p["teal"]}"><animate attributeName="opacity" values="1;0.2;1" dur="1.4s" repeatCount="indefinite"/></circle>')
    b.append(doc.text(Wd - 26, cut + 17, "TODAY", "mono", 500, 8.5, p["teal"], anchor="end", ls=1.4))
    doc.add(*b)
    return doc.render("Activity: a year of commits", f"{total:,} contributions in the last year, drawn as rows of dunes.")


# ---------------------------------------------------------------- codex (Musashi)

QUOTE_JP = "千日の稽古を鍛とし、万日の稽古を錬とす"
QUOTE_EN = "A thousand days of practice to forge, ten thousand days to polish."


def musashi(p: dict) -> str:
    dusk = p["mode"] == "dark"
    Wd, H = W, 212
    doc = Doc(Wd, H, p)
    stone = ("#1a1513", "#120e0d") if dusk else ("#efe3cf", "#e6d6bc")
    light = "#8a7462" if dusk else "#fffaf0"
    doc.defs += [
        f'<linearGradient id="stone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{stone[0]}"/><stop offset="1" stop-color="{stone[1]}"/></linearGradient>',
        f'<clipPath id="slab"><path d="{chamfer(0, 0, Wd, H, 20)}"/></clipPath>',
        f'<filter id="rock" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.018 0.05" numOctaves="4" seed="7"/>'
        f'<feDiffuseLighting surfaceScale="3.2" lighting-color="{light}"><feDistantLight azimuth="235" elevation="38"/></feDiffuseLighting>'
        f'<feComponentTransfer><feFuncA type="linear" slope="1"/></feComponentTransfer></filter>',
        '<filter id="glyphglow" x="-20%" y="-80%" width="140%" height="260%"><feGaussianBlur stdDeviation="5"/></filter>',
        f'<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{p["hud"]}" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="{p["hud"]}" stop-opacity="{0.16 if dusk else 0.2}"/><stop offset="1" stop-color="{p["hud"]}" stop-opacity="0"/></linearGradient>',
        grain("grain", 0.06),
    ]
    b = ['<g clip-path="url(#slab)">', f'<rect width="{Wd}" height="{H}" fill="url(#stone)"/>',
         f'<rect width="{Wd}" height="{H}" filter="url(#rock)" opacity="{0.16 if dusk else 0.35}" style="mix-blend-mode:{"screen" if dusk else "multiply"}"/>']
    # carved strata lines
    rnd = random.Random(12)
    for k in range(5):
        y = 26 + k * 42 + rnd.uniform(-6, 6)
        pts = [(x, y + 3 * math.sin(x / 70 + k)) for x in range(0, Wd + 20, 20)]
        b.append(f'<path d="{_smooth(pts)}" fill="none" stroke="{p["line"]}" stroke-width="1" opacity="0.6"/>')
    # glyph columns on both sides
    for side in (0, 1):
        gx = 38 if side == 0 else Wd - 58
        for row in range(9):
            y = 40 + row * 15
            for cidx in range(2):
                ln = rnd.choice((6, 8, 10, 12))
                b.append(f'<rect x="{gx + cidx * 12}" y="{f(y)}" width="{ln if rnd.random() > 0.3 else 3}" height="2" fill="{p["muted"]}" opacity="0.5"/>')
    b.append(f'<rect x="-300" y="0" width="300" height="{H}" fill="url(#beam)"><animate attributeName="x" values="-300;{Wd}" dur="7s" repeatCount="indefinite"/></rect>')
    b.append(doc.text(Wd / 2, 46, "ARCHIVE  ·  CODEX 1645", "wide", 700, 10, p["hud"], anchor="middle", ls=4))
    jp_col = "#f7e7cc" if dusk else "#2b1d12"
    if dusk:
        b.append(doc.text(Wd / 2, 102, QUOTE_JP, "mincho", 700, 28, "#ff9a4a", anchor="middle", ls=3, op=0.55, extra=' filter="url(#glyphglow)"'))
    else:
        b.append(doc.text(Wd / 2, 103, QUOTE_JP, "mincho", 700, 28, "#ffffff", anchor="middle", ls=3, op=0.9))
    b.append(doc.text(Wd / 2, 102, QUOTE_JP, "mincho", 700, 28, jp_col, anchor="middle", ls=3))
    b.append(doc.text(Wd / 2, 138, QUOTE_EN, "grotesk", 500, 17, p["dim"], anchor="middle"))
    b.append(f'<line x1="{Wd / 2 - 40}" y1="158" x2="{Wd / 2 + 40}" y2="158" stroke="{p["hud"]}" opacity="0.7"/>')
    b.append(doc.text(Wd / 2, 180, "MIYAMOTO MUSASHI  ·  THE BOOK OF FIVE RINGS  ·  1645", "mono", 500, 9.5, p["muted"], anchor="middle", ls=2))
    b.append(f'<rect width="{Wd}" height="{H}" filter="url(#grain)"/>')
    b.append("</g>")
    b.append(f'<path d="{chamfer(0.5, 0.5, Wd - 1, H - 1, 20)}" fill="none" stroke="{p["line2"]}"/>')
    b.append(brackets(10, 10, Wd - 20, H - 20, p["hud"], 12, 1.2, 0.7))
    doc.add(*b)
    return doc.render(ALT["musashi_title"], ALT["musashi"])


# ---------------------------------------------------------------- footer

def footer(p: dict) -> str:
    dusk = p["mode"] == "dark"
    Wd, H = W, 196
    doc = Doc(Wd, H, p)
    st = scene_style(dusk)
    sky = ([("0", "#07070f"), ("0.5", "#241930"), ("0.78", "#7a3a30"), ("1", "#e48a4a")] if dusk
           else [("0", "#a9c8d8"), ("0.6", "#ece5d6"), ("1", "#f8dcb2")])
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in sky)
    doc.defs += [
        f'<linearGradient id="fsky" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient>',
        f'<clipPath id="ff"><path d="{chamfer(0, 0, Wd, H, 20)}"/></clipPath>',
        '<filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="18"/></filter>',
        '<filter id="soft" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="1.6"/></filter>',
        grain("grain", 0.05),
    ]
    hud = p["hud"] if dusk else "#3a2a1d"
    b = ['<g clip-path="url(#ff)">', f'<rect width="{Wd}" height="{H}" fill="url(#fsky)"/>']
    if dusk:
        rnd = random.Random(9)
        for _ in range(40):
            b.append(f'<circle cx="{f(rnd.uniform(4, Wd - 4))}" cy="{f(rnd.uniform(4, 90))}" r="{rnd.choice((0.5, 0.7, 0.9))}" fill="#fff4e4" opacity="{rnd.uniform(0.3, 0.9):.2f}"/>')
        b.append(giant(doc, 792, 168, 96, st["giant"], tilt=-30, sun=(-1.0, 0.1)))
        b.append('<circle cx="440" cy="168" r="42" fill="#ffb066" opacity="0.6" filter="url(#glow)"/>')
        b.append('<circle cx="440" cy="168" r="26" fill="#ffd9a6"><animate attributeName="cy" values="164;176" dur="30s" fill="freeze"/></circle>')
    else:
        b.append(giant(doc, 792, 168, 96, st["giant"], tilt=-30, sun=(-1.0, -0.6), op=0.9))
        b.append('<circle cx="440" cy="150" r="60" fill="#fffaf0" opacity="0.8" filter="url(#glow)"/>')
        b.append('<circle cx="440" cy="150" r="22" fill="#fffdf6"/>')
    rows = [DuneRow(31, 172, 9, 10, 20), DuneRow(37, 196, 6, 14, 28)]
    b.append(draw_row(doc, rows[0], {**st["rows"][1], "sand": None}))
    b.append(station(150, rows[0].y_at(150) + 2, 48, p, dusk))
    b.append(draw_row(doc, rows[1], {**st["rows"][3], "seed": 37}))
    b.append(doc.text(Wd / 2, 52, "END OF TRANSMISSION", "wide", 700, 11, hud, anchor="middle", ls=6))
    b.append(doc.text(Wd / 2, 86, "Fall seven times, stand up eight.", "grotesk", 500, 22, p["text"] if dusk else "#271c14", anchor="middle"))
    b.append(waveform(Wd / 2 - 70, 112, 140, 16, 34, hud, 5, 0.8))
    b.append(doc.text(Wd - 30, H - 16, "SIGNING OFF · SEE YOU", "mono", 400, 9, "#f6d9b8" if dusk else "#3a2a1d", anchor="end", ls=1.6, op=0.9))
    b.append(brackets(12, 12, Wd - 24, H - 24, hud, 12, 1.2, 0.75))
    b.append(f'<rect width="{Wd}" height="{H}" filter="url(#grain)"/>')
    b.append("</g>")
    b.append(f'<path d="{chamfer(0.5, 0.5, Wd - 1, H - 1, 20)}" fill="none" stroke="{p["line2"]}"/>')
    doc.add(*b)
    return doc.render(ALT["footer_title"], ALT["footer"])


# ---------------------------------------------------------------- text for screen readers

ALT = {
    "hero_title": "Mazy (HisokaDrip): AI and ML student who builds Windows and Android apps",
    "hero": ("Mazy (HisokaDrip): AI and ML student who builds Windows and Android apps. Kerala, India. "
             "Freelance with BMYTech. The banner is a desert world called ERG-7, drawn like a sci-fi control screen: "
             "wind-carved dunes with sand blowing off the crests, a giant ringed planet in the sky, "
             "and a small field station with a radio mast that sends out signals. "
             "At dusk in dark mode, and under a white midday sun in light mode."),
    "musashi_title": "A line from Miyamoto Musashi, 1645",
    "musashi": ("A line from Miyamoto Musashi's The Book of Five Rings, 1645: 千日の稽古を鍛とし、万日の稽古を錬とす. "
                "In English: a thousand days of practice to forge, ten thousand days to polish. "
                "Shown carved into a stone slab, with a slow beam of light passing over it."),
    "footer_title": "Fall seven times, stand up eight",
    "footer": ("End of transmission. A Japanese proverb: fall seven times, stand up eight. "
               "Shown over the desert at sunset, with the field station on a dune and a moving signal wave."),
}


def build_static(sync: str | None = None) -> None:
    for p in THEMES:
        m = p["mode"]
        write(f"{m}/hero.svg", hero(p, sync))
        write(f"{m}/about.svg", about(p))
        write(f"{m}/toolbox.svg", toolbox(p))
        write(f"{m}/footer.svg", footer(p))
        write(f"{m}/musashi.svg", musashi(p))
        for key in HEADINGS:
            write(f"{m}/h-{key}.svg", heading(p, key))


if __name__ == "__main__":
    build_static(dt.date.today().isoformat())
    print("desert theme written")
