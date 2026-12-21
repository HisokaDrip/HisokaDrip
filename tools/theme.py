"""Japanese theme for the profile page, in two versions:

  night (shown in GitHub dark mode)  - moonlit Fuji, ink and vermilion
  day   (shown in GitHub light mode) - washi paper, red sun, indigo Fuji

Every picture embeds its own font subsets (see fontkit.py), so it looks the
same on every computer. Run this file to rebuild the pictures that don't need
GitHub data:  python3 tools/theme.py
"""
from __future__ import annotations

import base64
import io
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontkit import Fonts, width as text_width  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
W = 880

# Every Japanese string the theme draws (the master fonts are cut to these).
JP_STRINGS = [
    "こんにちは", "ものづくり", "七転び八起き", "マジン", "名刺", "めいし", "またね",
    "名学地作志証業", "作品", "アプリ", "創", "つくったもの", "道具", "どうぐ", "数", "かず",
    "跡", "あしあと", "言語", "作る", "壱弐参肆伍陸漆捌玖拾", "一二三四五六七八九十月",
    "日月火水木金土", "年連庫作", "匠", "夜昼春桜富士山雲夢心", "他", "ほか",
    "千日の稽古を鍛とし、万日の稽古を錬とす", "宮本武蔵", "五輪書", "水之巻", "鍛錬",
]

NIGHT = {
    "mode": "dark", "page": "#0d1117",
    "panel": "#111520", "panel2": "#0c1018", "line": "#232b3d", "line2": "#303a52",
    "text": "#f0e8d8", "dim": "#ada797", "muted": "#706c7e",
    "shu": "#e9563f", "sakura": "#f3a9ba", "gold": "#dbb66d", "ai": "#8199dd", "matcha": "#95c49c",
    "seal": "#e24a36",
}
DAY = {
    "mode": "light", "page": "#ffffff",
    "panel": "#fbf8f1", "panel2": "#f4eee2", "line": "#e8dfcf", "line2": "#d8cbb4",
    "text": "#1e1c23", "dim": "#4c4854", "muted": "#8a8377",
    "shu": "#cc3b29", "sakura": "#d9728b", "gold": "#a97b22", "ai": "#2e4a8b", "matcha": "#3f7f4d",
    "seal": "#c8341f",
}
THEMES = (NIGHT, DAY)

STACK = {
    "serif": "'sg-serif','Cormorant Garamond',Georgia,serif",
    "mincho": "'sg-mincho','Shippori Mincho B1','Noto Serif JP','Yu Mincho',serif",
    "brush": "'sg-brush','Yuji Syuku','Shippori Mincho B1',serif",
    "sans": "'sg-sans',Inter,'Segoe UI',Helvetica,Arial,sans-serif",
    "kana": "'sg-kana','Zen Kaku Gothic New','Noto Sans JP',sans-serif",
    "mono": "'sg-mono','JetBrains Mono',Consolas,monospace",
}

LANG_COLORS = {
    "Python": ("#e9563f", "#cc3b29"),
    "Go": ("#8199dd", "#2e4a8b"),
    "Kotlin": ("#f3a9ba", "#d9728b"),
    "C#": ("#95c49c", "#3f7f4d"),
    "JavaScript": ("#dbb66d", "#a97b22"),
    "TypeScript": ("#7fb6cc", "#2f7591"),
    "HTML": ("#d9cdb8", "#8a7a5e"),
    "Rust": ("#c0835a", "#8f5630"),
    "C": ("#a49fb2", "#6c667a"),
    "Jupyter": ("#e08a4c", "#b8601f"),
    "other": ("#575468", "#b9b2a4"),
}


def lang_color(lang: str, p: dict) -> str:
    c = LANG_COLORS.get(lang, LANG_COLORS["other"])
    return c[0] if p["mode"] == "dark" else c[1]


def xml(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- document

class Doc:
    def __init__(self, w: int, h: int, p: dict):
        self.w, self.h, self.p = w, h, p
        self.fonts = Fonts()
        self.defs: list[str] = []
        self.body: list[str] = []
        self.css = ""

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
            f"<title>{xml(title)}</title>{d}{self.fonts.style(self.css)}<defs>{''.join(self.defs)}</defs>"
            f"{''.join(self.body)}</svg>\n"
        )


def write(path: str, s: str) -> None:
    out = ASSETS / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s, encoding="utf-8")


def paper(id: str = "paper", alpha: float = 0.05, freq: float = 0.85) -> str:
    """A soft washi-paper grain."""
    return (
        f'<filter id="{id}" x="0" y="0" width="100%" height="100%">'
        f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="2" seed="7"/>'
        f'<feColorMatrix type="saturate" values="0"/>'
        f'<feComponentTransfer><feFuncA type="table" tableValues="0 {alpha}"/></feComponentTransfer></filter>'
    )


def seigaiha(id: str, col: str, r: float = 12, sw: float = 1.0) -> str:
    """Overlapping wave scales, drawn as stroked arcs only (no background fill)."""
    w, h = 2 * r, r
    arcs = []
    for cx, cy in ((r, h), (0, 0), (2 * r, 0), (0, 2 * h), (2 * r, 2 * h)):
        for k in (0.92, 0.66, 0.40):
            rr = r * k
            arcs.append(
                f'<path d="M{f(cx - rr)},{f(cy)} A{f(rr)},{f(rr)} 0 0 1 {f(cx + rr)},{f(cy)}" fill="none" '
                f'stroke="{col}" stroke-width="{sw}"/>'
            )
    return f'<pattern id="{id}" width="{f(w)}" height="{f(2 * h)}" patternUnits="userSpaceOnUse">{"".join(arcs)}</pattern>'


def icon_data(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


# ---------------------------------------------------------------- motifs

def crest(cx: float, cy: float, r: float, col: str, accent: str, bg: str, sw: float = 2.0) -> str:
    """Mazy's mark: two peaks forming an M, a small sun, inside a double ring."""
    peaks = [(-0.56, 0.34), (-0.27, -0.36), (0.0, 0.06), (0.27, -0.36), (0.56, 0.34)]
    pts = " ".join(f"{f(cx + a * r)},{f(cy + b * r)}" for a, b in peaks)
    snow = []
    for sx in (-0.27, 0.27):
        x0, y0 = cx + sx * r, cy - 0.36 * r
        snow.append(
            f'<path d="M{f(x0)},{f(y0)} L{f(x0 - 0.115 * r)},{f(y0 + 0.155 * r)} L{f(x0 - 0.05 * r)},{f(y0 + 0.12 * r)} '
            f'L{f(x0)},{f(y0 + 0.17 * r)} L{f(x0 + 0.05 * r)},{f(y0 + 0.12 * r)} L{f(x0 + 0.115 * r)},{f(y0 + 0.155 * r)} Z" fill="{col}"/>'
        )
    return (
        f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{bg}" stroke="{col}" stroke-width="{sw}"/>'
        f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r * 0.86)}" fill="none" stroke="{col}" stroke-width="{f(sw * 0.5)}" opacity="0.7"/>'
        f'<circle cx="{f(cx)}" cy="{f(cy - 0.06 * r)}" r="{f(r * 0.11)}" fill="{accent}"/>'
        f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{f(sw * 1.25)}" stroke-linejoin="round" stroke-linecap="round"/>'
        + "".join(snow)
    )


def hanko(doc: Doc, x: float, y: float, size: float, ch: str, col: str, rot: float = -5) -> str:
    """A red stamp with one brush character, slightly rough like real ink."""
    fid = f"ink{int(x)}{int(y)}"
    doc.defs.append(
        f'<filter id="{fid}" x="-10%" y="-10%" width="120%" height="120%">'
        f'<feTurbulence type="fractalNoise" baseFrequency="0.55" numOctaves="2" seed="4" result="t"/>'
        f'<feDisplacementMap in="SourceGraphic" in2="t" scale="{f(size * 0.05)}"/></filter>'
    )
    s = size
    t = doc.text(0, s * 0.27, ch, "brush", 400, s * 0.72, col, anchor="middle")
    return (
        f'<g transform="translate({f(x)} {f(y)}) rotate({rot})" filter="url(#{fid})" opacity="0.93">'
        f'<rect x="{f(-s / 2)}" y="{f(-s / 2)}" width="{f(s)}" height="{f(s)}" rx="{f(s * 0.14)}" fill="none" '
        f'stroke="{col}" stroke-width="{f(s * 0.075)}"/>{t}</g>'
    )


def vertical(doc: Doc, x: float, y: float, s: str, fam: str, wt: int, size: float, col: str, gap: float = 1.18, op=None) -> str:
    out = []
    for i, ch in enumerate(s):
        out.append(doc.text(x, y + i * size * gap, ch, fam, wt, size, col, anchor="middle", op=op))
    return "".join(out)


PETAL = "M0,-6.5 C3.6,-5.6 5.6,-1.8 3.8,2.6 C2.9,5.4 1,6.4 0,4.8 C-1,6.4 -2.9,5.4 -3.8,2.6 C-5.6,-1.8 -3.6,-5.6 0,-6.5 Z"


def falling_petals(n, x0, x1, y0, h, seed, cols, scale=1.0, op=0.9) -> str:
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        sx = rnd.uniform(x0, x1)
        dur = rnd.uniform(14, 22)
        begin = -rnd.uniform(0, dur)
        drift = -rnd.uniform(90, 220)
        sway = rnd.uniform(14, 30)
        s = rnd.uniform(0.55, 1.05) * scale
        col = rnd.choice(cols)
        path = (
            f"M{f(sx)},{f(y0)} C{f(sx + sway)},{f(y0 + h * 0.3)} {f(sx + drift * 0.5 - sway)},{f(y0 + h * 0.6)} "
            f"{f(sx + drift)},{f(y0 + h)}"
        )
        out.append(
            f'<g opacity="{op}"><path d="{PETAL}" fill="{col}" transform="scale({s:.2f})">'
            f'<animateTransform attributeName="transform" type="rotate" values="0;140;320;360" dur="{dur / 2.2:.1f}s" '
            f'begin="{begin:.1f}s" repeatCount="indefinite" additive="sum"/></path>'
            f'<animateMotion path="{path}" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/></g>'
        )
    return "".join(out)


def blossom(x, y, r, rot, fill_id, center, stamen, op=1.0) -> str:
    """A five-petal cherry blossom with notched petals."""
    petals = []
    for k in range(5):
        a = rot + k * 72
        petals.append(
            f'<path d="M0,0 C{f(-r * 0.55)},{f(-r * 0.25)} {f(-r * 0.62)},{f(-r * 0.95)} {f(-r * 0.18)},{f(-r * 1.05)} '
            f'L0,{f(-r * 0.88)} L{f(r * 0.18)},{f(-r * 1.05)} C{f(r * 0.62)},{f(-r * 0.95)} {f(r * 0.55)},{f(-r * 0.25)} 0,0 Z" '
            f'transform="rotate({a:.1f})" fill="url(#{fill_id})"/>'
        )
    st = []
    for k in range(10):
        a = math.radians(rot + k * 36 + 18)
        rr = r * (0.42 if k % 2 else 0.5)
        st.append(
            f'<line x1="0" y1="0" x2="{f(math.cos(a) * rr)}" y2="{f(math.sin(a) * rr)}" stroke="{stamen}" stroke-width="0.6"/>'
            f'<circle cx="{f(math.cos(a) * rr)}" cy="{f(math.sin(a) * rr)}" r="{f(r * 0.06)}" fill="{stamen}"/>'
        )
    return (
        f'<g transform="translate({f(x)} {f(y)})" opacity="{op}">{"".join(petals)}'
        f'<circle r="{f(r * 0.22)}" fill="{center}"/>{"".join(st)}</g>'
    )


def ridge(x0, x1, y, amp, seed, step=6, freqs=(1.0, 2.3, 5.1, 11.0)) -> list[tuple[float, float]]:
    rnd = random.Random(seed)
    phases = [rnd.uniform(0, 6.28) for _ in freqs]
    weights = [1.0, 0.45, 0.18, 0.06]
    pts = []
    x = x0
    while x <= x1 + step:
        t = (x - x0) / (x1 - x0)
        v = sum(w * math.sin(2 * math.pi * fr * t + ph) for fr, ph, w in zip(freqs, phases, weights))
        pts.append((x, y - amp * v))
        x += step
    return pts


def poly_to_bottom(pts, bottom) -> str:
    d = f"M{f(pts[0][0])},{f(bottom)} " + " ".join(f"L{f(x)},{f(y)}" for x, y in pts)
    return d + f" L{f(pts[-1][0])},{f(bottom)} Z"


def cubic(p0, p1, p2, p3, n=60):
    out = []
    for i in range(n + 1):
        t = i / n
        a = (1 - t) ** 3
        b = 3 * (1 - t) ** 2 * t
        c = 3 * (1 - t) * t * t
        d = t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def fuji(doc: Doc, cx, base, wd, ht, body_id, snow_id, ridge_col, seed=5) -> str:
    """Mount Fuji with concave slopes, a notched summit and a fingered snow cap."""
    top = base - ht
    left = cubic((cx - wd / 2, base), (cx - wd * 0.27, base - ht * 0.10), (cx - wd * 0.115, top + ht * 0.20), (cx - wd * 0.058, top + 2))
    right = cubic((cx + wd * 0.062, top + 1), (cx + wd * 0.118, top + ht * 0.22), (cx + wd * 0.28, base - ht * 0.09), (cx + wd / 2, base))
    summit = [(cx - wd * 0.034, top - 1.5), (cx - wd * 0.012, top + 2.5), (cx + wd * 0.006, top + 0.5), (cx + wd * 0.03, top - 1.2)]
    outline = left + summit + right
    d = "M" + " L".join(f"{f(x)},{f(y)}" for x, y in outline) + " Z"

    # snow: up the left slope from the snow line, across the top, down the right slope, back along a jagged edge
    yl, yr = top + ht * 0.31, top + ht * 0.27
    li = min(range(len(left)), key=lambda i: abs(left[i][1] - yl))
    ri = min(range(len(right)), key=lambda i: abs(right[i][1] - yr))
    snow_pts = left[li:] + summit + right[: ri + 1]
    xl, xr = left[li][0], right[ri][0]
    rnd = random.Random(seed)
    edge = []
    n = 30
    for i in range(1, n):
        t = i / n
        x = xr + (xl - xr) * t
        yb = yr + (yl - yr) * t
        mid = 1 - abs(t - 0.5) * 2  # deeper fingers in the middle
        if i % 2:
            dy = rnd.uniform(6, 17) * (0.6 + 0.7 * mid) * ht / 160
        else:
            dy = -rnd.uniform(1, 6) * ht / 160
        edge.append((x + rnd.uniform(-2, 2), yb + dy))
    snow_pts += edge
    ds = "M" + " L".join(f"{f(x)},{f(y)}" for x, y in snow_pts) + " Z"

    # faint gullies running down from the top
    clip = f"fjclip{int(cx)}"
    doc.defs.append(f'<clipPath id="{clip}"><path d="{d}"/></clipPath>')
    lines = []
    for k in (-6, -4.5, -3, -1.8, -0.8, 0.6, 1.7, 2.9, 4.2, 5.8):
        sx = cx + k * wd * 0.009
        ex = cx + k * wd * 0.062 + rnd.uniform(-10, 10)
        bend = rnd.uniform(-8, 8)
        lines.append(
            f'<path d="M{f(sx)},{f(top + ht * 0.2)} Q{f((sx + ex) / 2 + bend)},{f(top + ht * 0.55)} {f(ex)},{f(base)}" '
            f'fill="none" stroke="{ridge_col}" stroke-width="{rnd.uniform(0.6, 1.1):.2f}" opacity="{rnd.uniform(0.10, 0.2):.2f}"/>'
        )
    return (
        f'<path d="{d}" fill="url(#{body_id})"/>'
        f'<g clip-path="url(#{clip})">{"".join(lines)}</g>'
        f'<path d="{ds}" fill="url(#{snow_id})"/>'
    )


def pagoda(x, base, h, roof, wall, window=None) -> str:
    """A five-storey pagoda silhouette."""
    spire = h * 0.24
    body_h = h - spire
    tiers = 5
    out = []
    y = base
    wb = h * 0.62
    heights = [body_h * k for k in (0.24, 0.205, 0.19, 0.18, 0.185)]
    out.append(f'<rect x="{f(x - wb * 0.36)}" y="{f(base - 3)}" width="{f(wb * 0.72)}" height="3" fill="{roof}"/>')
    y -= 3
    for i in range(tiers):
        rw = wb * (1 - i * 0.085)
        th = heights[i]
        wall_h = th * 0.42
        ww = rw * 0.42
        out.append(f'<rect x="{f(x - ww / 2)}" y="{f(y - wall_h)}" width="{f(ww)}" height="{f(wall_h)}" fill="{wall}"/>')
        if window:
            out.append(f'<rect x="{f(x - ww * 0.16)}" y="{f(y - wall_h * 0.78)}" width="{f(ww * 0.32)}" height="{f(wall_h * 0.5)}" fill="{window}" opacity="0.85"/>')
        ry = y - wall_h
        rt = th * 0.58
        out.append(
            f'<path d="M{f(x - rw * 0.17)},{f(ry - rt)} L{f(x + rw * 0.17)},{f(ry - rt)} '
            f'Q{f(x + rw * 0.33)},{f(ry - rt * 0.35)} {f(x + rw * 0.5)},{f(ry - rt * 0.55)} '
            f'Q{f(x + rw * 0.44)},{f(ry - rt * 0.05)} {f(x + rw * 0.36)},{f(ry + rt * 0.06)} '
            f'L{f(x - rw * 0.36)},{f(ry + rt * 0.06)} Q{f(x - rw * 0.44)},{f(ry - rt * 0.05)} {f(x - rw * 0.5)},{f(ry - rt * 0.55)} '
            f'Q{f(x - rw * 0.33)},{f(ry - rt * 0.35)} {f(x - rw * 0.17)},{f(ry - rt)} Z" fill="{roof}"/>'
        )
        y = ry - rt
    out.append(f'<rect x="{f(x - 0.9)}" y="{f(y - spire)}" width="1.8" height="{f(spire)}" fill="{roof}"/>')
    for k in range(6):
        ry = y - spire * 0.18 - k * spire * 0.11
        out.append(f'<rect x="{f(x - 2.6 + k * 0.2)}" y="{f(ry)}" width="{f(5.2 - k * 0.4)}" height="1.1" fill="{roof}"/>')
    out.append(f'<circle cx="{f(x)}" cy="{f(y - spire)}" r="1.6" fill="{roof}"/>')
    return "".join(out)


def pines(pts, every, seed, col, hmin=8, hmax=20, start=0.0, stop=1.0) -> str:
    rnd = random.Random(seed)
    out = []
    n = len(pts)
    for i in range(int(n * start), int(n * stop), every):
        x, y = pts[i]
        h = rnd.uniform(hmin, hmax)
        w = h * 0.42
        for k in range(3):
            yy = y - h * k * 0.3
            ww = w * (1 - k * 0.25)
            out.append(f'<path d="M{f(x - ww)},{f(yy + 2)} L{f(x)},{f(yy - h * 0.55)} L{f(x + ww)},{f(yy + 2)} Z" fill="{col}"/>')
    return "".join(out)


def suyari(x, y, w, h, col, op, dur, dx, blur_id) -> str:
    """A long rounded mist band (suyari-gasumi), drifting slowly."""
    return (
        f'<g opacity="{op}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(h / 2)}" fill="{col}" '
        f'filter="url(#{blur_id})"><animateTransform attributeName="transform" type="translate" values="0 0;{f(dx)} 0;0 0" '
        f'dur="{dur}s" repeatCount="indefinite"/></rect></g>'
    )


def rotating(doc: Doc, x, y, lines, fam, wt, size, fill, hold=5.0) -> str:
    """Lines that take turns, fading in and out."""
    n = len(lines)
    dur = hold * n
    fade = 0.6 / dur
    out = []
    for i, s in enumerate(lines):
        a, z = i / n, (i + 1) / n
        if i == 0:
            kt = f"0;{z - fade:.4f};{z:.4f};{1 - fade:.4f};1"
            vals = "1;1;0;0;1"
        else:
            kt = f"0;{a:.4f};{a + fade:.4f};{z - fade:.4f};{z:.4f};1"
            vals = "0;0;1;1;0;0"
        anim = f'<animate attributeName="opacity" values="{vals}" keyTimes="{kt}" dur="{dur:g}s" repeatCount="indefinite"/>'
        out.append(doc.text(x, y, s, fam, wt, size, fill, op=1 if i == 0 else 0, inner=anim))
    return "".join(out)


# ---------------------------------------------------------------- hero

def hero(p: dict) -> str:
    night = p["mode"] == "dark"
    Wd, H = W, 340
    doc = Doc(Wd, H, p)
    lake_y = 286

    if night:
        sky = ("#05070e", "#0b1024", "#18204a", "#2a2c55")
        far, mid, near, shore = "#1b2246", "#141a36", "#0d1226", "#080b17"
        fuji_body = ("#334079", "#1f274f", "#141a38")
        snow = ("#f4efe4", "#cdd3e6", "#8e9bc2")
        ridge_col = "#9aa8d8"
        lake = ("#0a0f22", "#05070f")
        mist_col, mist_op = "#3a4478", 0.32
        branch, bl_in, bl_out, bl_center, stamen = "#2b1f2a", "#fbd9e1", "#ef9fb3", "#d9677f", "#c24763"
        petal_cols = ["#f6bfcd", "#f3a9ba", "#fde3ea"]
        roof, wall, window = "#090c19", "#0b0f1f", "#e8b45a"
    else:
        sky = ("#f3ece0", "#f5e3d0", "#f7d8c2", "#f3cdb5")
        far, mid, near, shore = "#c6cfdc", "#9aabc4", "#5d7299", "#3d4f74"
        fuji_body = ("#5b77ac", "#3c568c", "#2b406f")
        snow = ("#ffffff", "#f0f3f8", "#c9d3e3")
        ridge_col = "#1f2f57"
        lake = ("#e9edf1", "#d9e1e9")
        mist_col, mist_op = "#ffffff", 0.75
        branch, bl_in, bl_out, bl_center, stamen = "#4a332f", "#fde8ee", "#f2a7ba", "#e0728d", "#b8405c"
        petal_cols = ["#f4b7c6", "#eea0b3", "#fbd3dd"]
        roof, wall, window = "#3a2d33", p["shu"], None

    doc.defs += [
        f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/>'
        f'<stop offset="0.45" stop-color="{sky[1]}"/><stop offset="0.78" stop-color="{sky[2]}"/><stop offset="1" stop-color="{sky[3]}"/></linearGradient>',
        f'<linearGradient id="fjb" x1="0" y1="0" x2="1" y2="0.35"><stop offset="0" stop-color="{fuji_body[0]}"/>'
        f'<stop offset="0.55" stop-color="{fuji_body[1]}"/><stop offset="1" stop-color="{fuji_body[2]}"/></linearGradient>',
        f'<linearGradient id="fjs" x1="0" y1="0" x2="1" y2="0.2"><stop offset="0" stop-color="{snow[0]}"/>'
        f'<stop offset="0.52" stop-color="{snow[1]}"/><stop offset="1" stop-color="{snow[2]}"/></linearGradient>',
        f'<linearGradient id="lake" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{lake[0]}"/><stop offset="1" stop-color="{lake[1]}"/></linearGradient>',
        f'<radialGradient id="bl" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{bl_out}"/><stop offset="0.35" stop-color="{bl_in}"/>'
        f'<stop offset="1" stop-color="{bl_in}"/></radialGradient>',
        '<filter id="soft" x="-30%" y="-200%" width="160%" height="500%"><feGaussianBlur stdDeviation="7"/></filter>',
        '<filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="22"/></filter>',
        '<clipPath id="frame"><rect width="880" height="340" rx="18"/></clipPath>',
        paper("paper", 0.06 if not night else 0.05),
    ]
    b = ['<g clip-path="url(#frame)">', f'<rect width="{Wd}" height="{H}" fill="url(#sky)"/>']

    cx_m, cy_m = 548, 76
    if night:
        rnd = random.Random(21)
        stars = []
        for _ in range(70):
            x, y = rnd.uniform(8, 872), rnd.uniform(6, 215)
            if (x - cx_m) ** 2 + (y - cy_m) ** 2 < 75 ** 2 or (x > 680 and y < 140) or (x < 470 and 60 < y < 250):
                continue
            r = rnd.choice((0.6, 0.7, 0.8, 1.0, 1.3))
            stars.append(
                f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="#fff6e3"><animate attributeName="opacity" '
                f'values="{rnd.uniform(0.15, 0.35):.2f};{rnd.uniform(0.7, 1):.2f};{rnd.uniform(0.15, 0.35):.2f}" '
                f'dur="{rnd.uniform(3, 8):.1f}s" begin="{-rnd.uniform(0, 8):.1f}s" repeatCount="indefinite"/></circle>'
            )
        b += stars
        doc.defs.append(
            '<radialGradient id="moon" cx="0.42" cy="0.4" r="0.6"><stop offset="0" stop-color="#fffaf0"/>'
            '<stop offset="0.7" stop-color="#f4e7c7"/><stop offset="1" stop-color="#e6d2a4"/></radialGradient>'
        )
        b.append(f'<circle cx="{cx_m}" cy="{cy_m}" r="62" fill="#f3e3bb" opacity="0.2" filter="url(#glow)"/>')
        b.append(f'<circle cx="{cx_m}" cy="{cy_m}" r="34" fill="url(#moon)"/>')
        for dx, dy, rr, op in ((-10, -7, 6, 0.08), (9, 5, 4.5, 0.07), (-3, 12, 3.5, 0.06), (12, -12, 2.5, 0.06)):
            b.append(f'<circle cx="{cx_m + dx}" cy="{cy_m + dy}" r="{rr}" fill="#b89f6c" opacity="{op}"/>')
    else:
        doc.defs.append(
            f'<radialGradient id="sun" cx="0.45" cy="0.42" r="0.6"><stop offset="0" stop-color="#e65a43"/>'
            f'<stop offset="1" stop-color="{p["shu"]}"/></radialGradient>'
        )
        b.append(f'<circle cx="{cx_m}" cy="{cy_m}" r="56" fill="#f2b28f" opacity="0.35" filter="url(#glow)"/>')
        b.append(f'<circle cx="{cx_m}" cy="{cy_m}" r="36" fill="url(#sun)"/>')

    # mist bands crossing the sky and the moon/sun
    b.append(suyari(470, 84, 190, 9, mist_col, mist_op * 0.9, 38, 22, "soft"))
    b.append(suyari(520, 104, 170, 7, mist_col, mist_op * 0.8, 46, -18, "soft"))
    b.append(suyari(700, 160, 200, 9, mist_col, mist_op * 0.6, 52, 26, "soft"))

    if not night:
        # a few birds gliding across the day sky
        for i, (bx, by, s, dur) in enumerate(((452, 46, 1.0, 60), (480, 58, 0.8, 66), (430, 64, 0.7, 72))):
            wing_a = f"M{-7 * s},{-1 * s} Q{-3.5 * s},{-4 * s} 0,0 Q{3.5 * s},{-4 * s} {7 * s},{-1 * s}"
            wing_b = f"M{-7 * s},{2 * s} Q{-3.5 * s},{-1 * s} 0,0 Q{3.5 * s},{-1 * s} {7 * s},{2 * s}"
            b.append(
                f'<g transform="translate({bx} {by})"><g><path d="{wing_a}" fill="none" stroke="{p["text"]}" stroke-width="1.3" '
                f'stroke-linecap="round" opacity="0.65"><animate attributeName="d" values="{wing_a};{wing_b};{wing_a}" '
                f'dur="{1.4 + i * 0.3:.1f}s" repeatCount="indefinite"/></path>'
                f'<animateTransform attributeName="transform" type="translate" values="0 0;-140 -18;0 0" dur="{dur}s" '
                f'repeatCount="indefinite"/></g></g>'
            )

    # far range, Fuji, then nearer hills
    fr = [(x, y + max(0.0, (500 - x) / 500) * 18) for x, y in ridge(0, Wd, 238, 9, 3, freqs=(1.3, 2.9, 6.0, 13.0))]
    b.append(f'<path d="{poly_to_bottom(fr, H)}" fill="{far}"/>')
    b.append(fuji(doc, 640, 262, 470, 172, "fjb", "fjs", ridge_col))
    b.append(suyari(380, 222, 520, 14, mist_col, mist_op, 60, -30, "soft"))
    md = ridge(0, Wd, 262, 7, 8, freqs=(0.8, 2.1, 4.7, 9.0))
    b.append(f'<path d="{poly_to_bottom(md, H)}" fill="{mid}"/>')
    # the near hill with the pagoda rises on the left of Fuji
    nr = ridge(300, Wd + 10, 276, 3, 13, freqs=(0.7, 1.9, 4.0, 8.0))
    hill = []
    for x, y in nr:
        bump = 24 * math.exp(-((x - 528) / 60) ** 2)
        hill.append((x, y - bump))
    b.append(f'<path d="{poly_to_bottom(hill, H)}" fill="{near}"/>')
    b.append(pines(hill, 3, 4, near, 7, 17, 0.0, 1.0))
    peak_x = 528
    peak_y = min(y for x, y in hill if abs(x - peak_x) < 8)
    b.append(pagoda(peak_x, peak_y + 2, 64, roof, wall, window))
    lw = ridge(0, 330, 280, 3, 17, freqs=(0.9, 2.4, 5.0, 10.0))
    b.append(f'<path d="{poly_to_bottom(lw, H)}" fill="{near}"/>')
    b.append(pines(lw, 3, 9, near, 6, 15, 0.2, 1.0))

    # lake with a moon/sun path and slow ripples
    b.append(f'<rect x="0" y="{lake_y}" width="{Wd}" height="{H - lake_y}" fill="url(#lake)"/>')
    b.append(f'<rect x="0" y="{lake_y}" width="{Wd}" height="1.2" fill="{shore}" opacity="0.8"/>')
    rnd = random.Random(31)
    glint = "#f6e7c2" if night else "#d8553f"
    for i in range(12):
        y = lake_y + 6 + i * 4.2
        w = rnd.uniform(18, 46) * (1 - i * 0.04)
        x = cx_m - w / 2 + rnd.uniform(-6, 6)
        b.append(
            f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="1.4" rx="0.7" fill="{glint}" opacity="0.5">'
            f'<animate attributeName="opacity" values="0.15;0.7;0.15" dur="{rnd.uniform(2.5, 4.5):.1f}s" '
            f'begin="{-rnd.uniform(0, 4):.1f}s" repeatCount="indefinite"/></rect>'
        )
    ripple = "#2b3563" if night else "#b8c6d6"
    for i in range(16):
        y = lake_y + 8 + rnd.uniform(0, H - lake_y - 12)
        x = rnd.uniform(-40, Wd)
        w = rnd.uniform(40, 120)
        b.append(
            f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="1" fill="{ripple}" opacity="0.7">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;{rnd.choice((-1, 1)) * rnd.uniform(10, 24):.0f} 0;0 0" '
            f'dur="{rnd.uniform(8, 14):.1f}s" repeatCount="indefinite"/></rect>'
        )

    # cherry branch reaching in from the top right
    limbs = [
        ("M905,-6 C860,26 820,40 770,52", 9),
        ("M770,52 C745,58 728,70 712,86", 5.5),
        ("M800,44 C792,70 796,92 808,112", 4.5),
        ("M746,57 C730,46 712,42 690,44", 3.4),
        ("M712,86 C704,96 700,108 702,120", 2.6),
        ("M840,26 C850,52 862,66 878,76", 3.6),
    ]
    for d, w in limbs:
        b.append(f'<path d="{d}" fill="none" stroke="{branch}" stroke-width="{w}" stroke-linecap="round"/>')
    flowers = [
        (770, 50, 9, 10), (752, 62, 7.5, 40), (790, 36, 8, 70), (712, 86, 8.5, 20), (700, 104, 7, 55),
        (702, 122, 6.5, 5), (808, 110, 8, 35), (800, 84, 7, 60), (690, 44, 7.5, 15), (722, 46, 6.5, 50),
        (840, 26, 8, 25), (862, 64, 7.5, 45), (878, 78, 6.5, 12), (826, 18, 6.5, 66), (735, 74, 6, 30),
    ]
    for x, y, r, rot in flowers:
        b.append(blossom(x, y, r, rot, "bl", bl_center, stamen))
    for x, y, rot in ((684, 58, 20), (718, 132, -30), (816, 122, 10), (856, 40, 40)):
        b.append(f'<ellipse cx="{x}" cy="{y}" rx="3.2" ry="4.6" fill="{bl_out}" transform="rotate({rot} {x} {y})"/>')
    b.append(falling_petals(11, 560, 900, -10, 330, 12, petal_cols))

    # words
    tx = 64
    b.append(vertical(doc, 30, 64, "ものづくり", "mincho", 500, 15, p["text"], gap=1.25, op=0.75))
    b.append(f'<rect x="29.5" y="146" width="1" height="64" fill="{p["text"]}" opacity="0.35"/>')
    b.append(doc.text(tx, 84, "こんにちは", "kana", 500, 14, p["dim"], ls=2))
    hw = doc.tw("こんにちは", "kana", 500, 14, 2)
    b.append(doc.text(tx + hw + 12, 84, "· HELLO, I'M", "mono", 400, 12, p["dim"], ls=2.5))
    b.append(doc.text(tx - 4, 164, "Mazy", "serif", 700, 100, p["text"]))
    nw = doc.tw("Mazy", "serif", 700, 100)
    b.append(hanko(doc, tx + nw + 32, 122, 44, "匠", p["seal"]))
    b.append(doc.text(tx, 216, "AI & ML student · I build Windows & Android apps", "sans", 500, 17.5, p["text"]))
    b.append(rotating(doc, tx, 244, [
        "Kerala, India · freelance with BMYTech",
        "I learn by building things from scratch",
        "Making apps that free up space on your PC and phone",
    ], "sans", 400, 14.5, p["dim"]))
    b.append(f'<rect width="{Wd}" height="{H}" filter="url(#paper)"/>')
    b.append("</g>")
    doc.add(*b)
    scene = "night under a full moon" if night else "daytime under a red sun"
    return doc.render(
        "Mazy (HisokaDrip): AI and ML student who builds Windows and Android apps",
        f"Illustration of Mount Fuji at {scene}, with a pagoda on a hill, a lake, mist, and cherry blossoms falling from a branch.",
    )



# ---------------------------------------------------------------- shared card parts

NUMERALS = "壱弐参肆伍陸漆捌玖拾"


def panel(doc: Doc, x, y, w, h, r=16, grain=True, fill=None) -> str:
    p = doc.p
    cid = f"pc{int(x)}{int(y)}{int(w)}"
    out = [f'<rect x="{f(x + 0.5)}" y="{f(y + 0.5)}" width="{f(w - 1)}" height="{f(h - 1)}" rx="{r}" fill="{fill or p["panel"]}" stroke="{p["line"]}"/>']
    if grain:
        doc.defs.append(f'<clipPath id="{cid}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{r}"/></clipPath>')
        if not any('id="paper"' in d for d in doc.defs):
            doc.defs.append(paper("paper", 0.055 if p["mode"] == "light" else 0.045))
        out.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" filter="url(#paper)" clip-path="url(#{cid})"/>')
    return "".join(out)


def wave_corner(doc: Doc, x, y, w, h, r=16) -> str:
    """Faint wave scales fading in from the right edge of a card."""
    p = doc.p
    col = "#2a3350" if p["mode"] == "dark" else "#e3d8c4"
    doc.defs.append(seigaiha("wv", col, r=10, sw=0.9))
    doc.defs.append(
        '<linearGradient id="wvfade" x1="0" y1="0" x2="1" y2="0"><stop offset="0.6" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0.7"/></linearGradient>'
        f'<mask id="wvm"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="url(#wvfade)"/></mask>'
        f'<clipPath id="wvc"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{r}"/></clipPath>'
    )
    return f'<g clip-path="url(#wvc)"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="url(#wv)" mask="url(#wvm)"/></g>'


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
        a, b_ = lines[-2].split(" "), lines[-1].split(" ")
        words2 = a + b_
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


def seal(doc: Doc, x, y, size, ch, p) -> str:
    """A small solid vermilion seal with one character."""
    return (
        f'<rect x="{f(x - size / 2)}" y="{f(y - size / 2)}" width="{f(size)}" height="{f(size)}" rx="{f(size * 0.18)}" fill="{p["seal"]}"/>'
        + doc.text(x, y + size * 0.27, ch, "mincho", 700, size * 0.62, p["panel"], anchor="middle")
    )


# ---------------------------------------------------------------- about card

ABOUT_ROWS = [
    ("名", "NAME", "Mazy · @HisokaDrip"),
    ("学", "STUDY", "B.Tech CSE (AI & ML) · class of 2027"),
    ("地", "BASED", "Kerala, India"),
    ("作", "BUILDS", "Windows & Android apps, AI tools"),
    ("志", "FOCUS", "Learning by building things from scratch"),
    ("証", "CERTIFIED", "AWS Solutions Architect – Associate"),
    ("業", "WORK", "Freelance with BMYTech"),
]


def about(p: dict) -> str:
    Wd, H = W, 268
    doc = Doc(Wd, H, p)
    b = [panel(doc, 0, 0, Wd, H, 18), wave_corner(doc, 0, 0, Wd, H, 18)]
    b.append(crest(130, 106, 58, p["text"], p["shu"], p["panel"], 2.2))
    b.append(doc.text(130, 204, "マジン", "mincho", 700, 19, p["text"], anchor="middle", ls=8))
    b.append(doc.text(130, 228, "@HISOKADRIP", "mono", 400, 10.5, p["muted"], anchor="middle", ls=2))
    b.append(f'<rect x="262" y="34" width="1" height="{H - 68}" fill="{p["line2"]}"/>')
    b.append(doc.text(296, 50, "名刺", "mincho", 700, 15, p["shu"], ls=2))
    b.append(doc.text(296 + doc.tw("名刺", "mincho", 700, 15, 2) + 10, 50, "·  ABOUT ME", "mono", 400, 10.5, p["muted"], ls=2.5))
    y0, step = 84, 25.5
    for i, (k, label, value) in enumerate(ABOUT_ROWS):
        y = y0 + i * step
        b.append(doc.text(304, y, k, "mincho", 700, 14, p["shu"], anchor="middle"))
        b.append(doc.text(322, y, label, "mono", 400, 10.5, p["muted"], ls=1.6))
        lw = doc.tw(label, "mono", 400, 10.5, 1.6)
        b.append(
            f'<line x1="{f(322 + lw + 10)}" y1="{f(y - 3.5)}" x2="458" y2="{f(y - 3.5)}" stroke="{p["line2"]}" '
            f'stroke-width="1.2" stroke-dasharray="1.2 4" stroke-linecap="round"/>'
        )
        b.append(doc.text(470, y, value, "sans", 500, 14, p["text"]))
    doc.add(*b)
    alt = "About Mazy. " + " ".join(f"{label.title()}: {value}." for _, label, value in ABOUT_ROWS)
    return doc.render("About Mazy", alt)


# ---------------------------------------------------------------- section headings

HEADINGS = {
    "apps": ("Apps", "作", "アプリ", "DOWNLOAD AND USE"),
    "projects": ("Projects", "創", "つくったもの", "BUILT FROM SCRATCH"),
    "toolbox": ("Toolbox", "道", "どうぐ", "WHAT I USE"),
    "numbers": ("Numbers", "数", "かず", "THIS YEAR ON GITHUB"),
    "activity": ("Activity", "跡", "あしあと", "A YEAR OF COMMITS"),
}


def heading(p: dict, key: str) -> str:
    title, kanji, jp, en = HEADINGS[key]
    Wd, H = W, 70
    doc = Doc(Wd, H, p)
    b = [f'<circle cx="30" cy="36" r="21" fill="{p["shu"]}"/>']
    b.append(doc.text(30, 36 + 21 * 0.36, kanji, "mincho", 800, 21, "#fbf5ea", anchor="middle"))
    b.append(doc.text(64, 47, title, "serif", 600, 34, p["text"]))
    tw_ = doc.tw(title, "serif", 600, 34)
    en_w = doc.tw(en, "mono", 400, 10.5, 2.4)
    jp_w = doc.tw(jp, "kana", 500, 12, 2)
    b.append(doc.text(Wd - 4, 46, en, "mono", 400, 10.5, p["muted"], anchor="end", ls=2.4))
    b.append(doc.text(Wd - 4 - en_w - 16, 46, jp, "kana", 500, 12, p["dim"], anchor="end", ls=2))
    x1, x2 = 64 + tw_ + 22, Wd - 4 - en_w - 16 - jp_w - 22
    mid = (x1 + x2) / 2
    b.append(f'<line x1="{f(x1)}" y1="38" x2="{f(x2)}" y2="38" stroke="{p["line2"]}" stroke-width="1"/>')
    b.append(f'<rect x="{f(mid - 3.5)}" y="34.5" width="7" height="7" fill="{p["shu"]}" transform="rotate(45 {f(mid)} 38)"/>')
    doc.add(*b)
    return doc.render(f"{title}: {en.capitalize()}")


# ---------------------------------------------------------------- app and project cards

def open_label(doc: Doc, x_end, y, p) -> str:
    aw = doc.tw("→", "sans", 500, 14)
    return (doc.text(x_end, y + 0.5, "→", "sans", 500, 14, p["shu"], anchor="end")
            + doc.text(x_end - aw - 8, y, "OPEN", "mono", 500, 10.5, p["shu"], anchor="end", ls=2))


def app_card(p: dict, name: str, kind: str, lang: str, text: str, icon_uri: str | None,
             version: str | None, idx: int, wide: bool = False) -> str:
    Wd, H = (W, 176) if wide else (432, 178)
    doc = Doc(Wd, H, p)
    b = [panel(doc, 0, 0, Wd, H, 16), wave_corner(doc, 0, 0, Wd, H, 16)]
    isz = 76 if wide else 60
    ix, iy = 26, 26
    if icon_uri:
        doc.defs.append(f'<clipPath id="ic"><rect x="{ix}" y="{iy}" width="{isz}" height="{isz}" rx="{isz * 0.24:.1f}"/></clipPath>')
        b.append(f'<rect x="{ix}" y="{iy + 3}" width="{isz}" height="{isz}" rx="{isz * 0.24:.1f}" fill="#000" opacity="{0.35 if p["mode"] == "dark" else 0.10}"/>')
        b.append(f'<image href="{icon_uri}" x="{ix}" y="{iy}" width="{isz}" height="{isz}" clip-path="url(#ic)"/>')
    nx = ix + isz + 20
    b.append(doc.text(nx, iy + (34 if wide else 28), name, "serif", 600, 32 if wide else 26, p["text"]))
    # chips: platform, language, version
    cy = iy + (52 if wide else 44)
    cx = nx
    chips = [(kind.upper(), None), (lang.upper(), lang_color(lang, p))]
    if version:
        chips.append((version, None))
    for label, dot in chips:
        tw_ = doc.tw(label, "mono", 500, 9.5, 1.2)
        wch = tw_ + (30 if dot else 18)
        b.append(f'<rect x="{f(cx)}" y="{f(cy)}" width="{f(wch)}" height="20" rx="10" fill="{p["panel2"]}" stroke="{p["line"]}"/>')
        tx = cx + 9
        if dot:
            b.append(f'<circle cx="{f(cx + 11)}" cy="{f(cy + 10)}" r="3.6" fill="{dot}"/>')
            tx = cx + 20
        b.append(doc.text(tx, cy + 13.6, label, "mono", 500, 9.5, p["dim"], ls=1.2))
        cx += wch + 7
    if wide:
        lines = wrap(doc, text, "sans", 400, 14.5, Wd - nx - 230, 3)
        for i, line in enumerate(lines):
            b.append(doc.text(nx, iy + 100 + i * 21, line, "sans", 400, 14.5, p["dim"]))
        b.append(seal(doc, Wd - 44, 44, 28, NUMERALS[idx], p))
        b.append(open_label(doc, Wd - 28, H - 26, p))
    else:
        lines = wrap(doc, text, "sans", 400, 13.5, Wd - 52, 2)
        for i, line in enumerate(lines):
            b.append(doc.text(26, 118 + i * 19.5, line, "sans", 400, 13.5, p["dim"]))
        b.append(seal(doc, Wd - 36, 36, 24, NUMERALS[idx], p))
        b.append(open_label(doc, Wd - 26, H - 20, p))
    doc.add(*b)
    return doc.render(f"{name}: {kind} in {lang}", text)


def project_card(p: dict, name: str, text: str, lang: str, idx: int, extra: dict | None = None) -> str:
    Wd, H = 432, 158
    doc = Doc(Wd, H, p)
    b = [panel(doc, 0, 0, Wd, H, 16), wave_corner(doc, 0, 0, Wd, H, 16)]
    b.append(seal(doc, Wd - 36, 34, 24, NUMERALS[idx % len(NUMERALS)], p))
    b.append(doc.text(26, 44, name, "serif", 600, 25, p["text"]))
    lines = wrap(doc, text, "sans", 400, 13.2, Wd - 52, 3)
    for i, line in enumerate(lines):
        b.append(doc.text(26, 72 + i * 19, line, "sans", 400, 13.2, p["dim"]))
    b.append(f'<circle cx="31" cy="{H - 24}" r="4" fill="{lang_color(lang, p)}"/>')
    b.append(doc.text(42, H - 20, lang.upper(), "mono", 500, 10, p["muted"], ls=1.6))
    b.append(doc.text(Wd - 26, H - 20, "→", "sans", 500, 15, p["shu"], anchor="end"))
    doc.add(*b)
    return doc.render(f"{name} ({lang})", text)


# ---------------------------------------------------------------- toolbox

TOOLBOX = [
    ("言語", "LANGUAGES", ["Python", "Go", "Kotlin", "C# / .NET", "JavaScript"]),
    ("作る", "BUILDING", ["Android · Jetpack Compose", "Windows · Wails, WPF", "Machine learning · NumPy", "Automation · GitHub Actions"]),
    ("道具", "TOOLS", ["AWS · certified architect", "Git & GitHub", "Linux", "Security tooling"]),
]


def toolbox(p: dict) -> str:
    Wd, H = W, 214
    doc = Doc(Wd, H, p)
    b = [panel(doc, 0, 0, Wd, H, 18)]
    colw = Wd / 3
    for c, (jp, en, items) in enumerate(TOOLBOX):
        x = 34 + c * colw
        if c:
            b.append(f'<rect x="{f(c * colw)}" y="30" width="1" height="{H - 60}" fill="{p["line"]}"/>')
        b.append(doc.text(x, 50, jp, "mincho", 700, 16, p["shu"], ls=2))
        b.append(doc.text(x + doc.tw(jp, "mincho", 700, 16, 2) + 12, 50, en, "mono", 400, 10.5, p["muted"], ls=2.4))
        for i, it in enumerate(items):
            y = 88 + i * 27
            b.append(f'<rect x="{f(x + 1)}" y="{f(y - 7.5)}" width="6" height="6" fill="{p["line2"] if i else p["shu"]}" transform="rotate(45 {f(x + 4)} {f(y - 4.5)})"/>')
            main, _, sub = it.partition(" · ")
            b.append(doc.text(x + 18, y, main, "sans", 500, 14.5, p["text"]))
            if sub:
                mw = doc.tw(main, "sans", 500, 14.5)
                b.append(doc.text(x + 18 + mw + 8, y, sub, "sans", 400, 13, p["muted"]))
    doc.add(*b)
    alt = "Toolbox. " + " ".join(f"{en.title()}: {', '.join(i.replace(' · ', ' with ') for i in items)}." for _, en, items in TOOLBOX)
    return doc.render("Toolbox", alt)


# ---------------------------------------------------------------- numbers

def numbers(p: dict, tiles: list[tuple[str, str, str, str]], langs: list[tuple[str, int]]) -> str:
    """tiles: (big number, unit, label, kanji). langs: (name, percent)."""
    Wd, H = W, 236
    doc = Doc(Wd, H, p)
    b = []
    n = len(tiles)
    gap = 14
    tw_ = (Wd - gap * (n - 1)) / n
    for i, (num, unit, label, kan) in enumerate(tiles):
        x = i * (tw_ + gap)
        b.append(panel(doc, x, 0, tw_, 124, 16))
        b.append(doc.text(x + tw_ - 16, 112, kan, "brush", 400, 76, p["text"], anchor="end", op=0.07))
        b.append(doc.text(x + 22, 70, num, "serif", 600, 46, p["text"], extra=' style="font-variant-numeric:lining-nums"'))
        if unit:
            nw = doc.tw(num, "serif", 600, 46)
            b.append(doc.text(x + 22 + nw + 6, 70, unit, "serif", 500, 20, p["dim"]))
        b.append(f'<rect x="{f(x + 22)}" y="84" width="22" height="2" rx="1" fill="{p["shu"]}"/>')
        b.append(doc.text(x + 22, 104, label, "mono", 400, 9.8, p["dim"], ls=1.8))
    by = 162
    b.append(doc.text(0, by - 14, "LANGUAGES", "mono", 400, 10, p["muted"], ls=2.4))
    doc.defs.append(f'<clipPath id="bar"><rect x="0" y="{by}" width="{Wd}" height="10" rx="5"/></clipPath>')
    b.append(f'<rect x="0" y="{by}" width="{Wd}" height="10" rx="5" fill="{p["panel2"]}"/>')
    b.append('<g clip-path="url(#bar)">')
    x = 0.0
    for name, pct in langs:
        w_ = Wd * pct / 100
        b.append(f'<rect x="{f(x)}" y="{by}" width="{f(max(w_ - 2, 1))}" height="10" fill="{lang_color(name, p)}"/>')
        x += w_
    b.append("</g>")
    x = 0.0
    for name, pct in langs:
        lab = f"{name}  {pct}%"
        b.append(f'<circle cx="{f(x + 5)}" cy="{by + 38}" r="5" fill="{lang_color(name, p)}"/>')
        b.append(doc.text(x + 16, by + 42.5, lab, "sans", 500, 13, p["dim"]))
        x += 16 + doc.tw(lab, "sans", 500, 13) + 26
    doc.add(*b)
    alt = ". ".join(f"{label.capitalize()}: {num}{' ' + unit if unit else ''}" for num, unit, label, _ in tiles) + ". Languages: " + ", ".join(f"{n_} {p_}%" for n_, p_ in langs) + "."
    return doc.render("Numbers", alt)


# ---------------------------------------------------------------- activity calendar

CAL_DARK = ["#1b2232", "#4a2b37", "#8c3a43", "#c9493e", "#f2694c"]
CAL_LIGHT = ["#efe8dc", "#f3c7be", "#e89384", "#d65c48", "#b5321f"]
JP_MONTHS = ["一月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "十一月", "十二月"]


def activity(p: dict, days: list[tuple[str, int]], total: int) -> str:
    """days: (YYYY-MM-DD, count) for about a year, oldest first, starting on a Sunday."""
    import datetime as dt

    Wd, H = W, 222
    doc = Doc(Wd, H, p)
    b = [panel(doc, 0, 0, Wd, H, 18)]
    cols = CAL_DARK if p["mode"] == "dark" else CAL_LIGHT
    nz = sorted(c for _, c in days if c > 0)

    def level(c: int) -> int:
        if c <= 0 or not nz:
            return 0
        q = [nz[int(len(nz) * k)] for k in (0.25, 0.5, 0.75)]
        return 1 + sum(c > t for t in q)

    x0, y0, step, r = 64, 48, 14.6, 5.2
    rnd = random.Random(2)
    last_month = None
    for i, (d, c) in enumerate(days):
        date = dt.date.fromisoformat(d)
        col, row = i // 7, (date.weekday() + 1) % 7
        cx, cy = x0 + col * step, y0 + row * step
        lv = level(c)
        anim = ""
        if lv >= 3:
            anim = (f'<animate attributeName="opacity" values="1;0.62;1" dur="{rnd.uniform(3, 6):.1f}s" '
                    f'begin="{-rnd.uniform(0, 6):.1f}s" repeatCount="indefinite"/>')
        b.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{r}" fill="{cols[lv]}">{anim}</circle>')
        if row == 0 and date.month != last_month and date.day <= 7:
            last_month = date.month
            if col < 51:
                b.append(doc.text(cx - r, y0 - 16, JP_MONTHS[date.month - 1], "mincho", 500, 11, p["dim"]))
    for row, ch in ((1, "月"), (3, "水"), (5, "金")):
        b.append(doc.text(x0 - 22, y0 + row * step + 4, ch, "mincho", 500, 10.5, p["muted"], anchor="middle"))
    yb = y0 + 7 * step + 26
    b.append(doc.text(x0 - r, yb, f"{total:,} contributions in the last year", "sans", 500, 13.5, p["dim"]))
    lx = Wd - 34
    b.append(doc.text(lx, yb, "MORE", "mono", 400, 9.5, p["muted"], anchor="end", ls=1.6))
    lx -= doc.tw("MORE", "mono", 400, 9.5, 1.6) + 14
    for lv in range(4, -1, -1):
        b.append(f'<circle cx="{f(lx)}" cy="{yb - 4}" r="{r}" fill="{cols[lv]}"/>')
        lx -= step
    b.append(doc.text(lx + 2, yb, "LESS", "mono", 400, 9.5, p["muted"], anchor="end", ls=1.6))
    doc.add(*b)
    best = max(days, key=lambda t: t[1]) if days else ("", 0)
    alt = f"Contribution calendar: {total:,} contributions in the last year. Busiest day: {best[1]} contributions on {best[0]}."
    return doc.render("Activity", alt)


# ---------------------------------------------------------------- Musashi (ink painting)

def enso(cx, cy, R, w0, w1, start, sweep, seed=3) -> str:
    """A brush circle: thick where the brush lands, thinning as it lifts."""
    rnd = random.Random(seed)
    ph = rnd.uniform(0, 6.28)
    outer, inner = [], []
    n = 140
    for i in range(n + 1):
        t = i / n
        a = math.radians(start + sweep * t)
        w = (w0 * min(1.0, t / 0.05)) * (1 - 0.8 * t) + w1 * t
        r = R * (1 + 0.03 * math.sin(2 * a + ph) + 0.012 * math.sin(7 * a))
        outer.append((cx + (r + w / 2) * math.cos(a), cy + (r + w / 2) * math.sin(a)))
        inner.append((cx + (r - w / 2) * math.cos(a), cy + (r - w / 2) * math.sin(a)))
    pts = outer + inner[::-1]
    return "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts) + " Z"


def peaks(x0, x1, base, tops, seed) -> str:
    """Steep ink-painting mountains: a row of sharp peaks."""
    rnd = random.Random(seed)
    pts = [(x0, base)]
    for px, ph in tops:
        lw, rw = rnd.uniform(26, 44), rnd.uniform(26, 44)
        pts += [(px - lw, base - ph * 0.35), (px - lw * 0.45, base - ph * 0.78), (px - 4, base - ph * 0.97),
                (px, base - ph), (px + 5, base - ph * 0.94), (px + rw * 0.5, base - ph * 0.72), (px + rw, base - ph * 0.3)]
    pts.append((x1, base))
    return "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts) + " Z"


def traveller(x, y, s, col) -> str:
    """A small wanderer in a straw hat with a walking stick, seen from behind."""
    return (
        f'<g transform="translate({f(x)} {f(y)}) scale({s})" fill="{col}">'
        f'<path d="M-10,0 L0,-5.5 L10,0 Q0,2 -10,0 Z"/>'
        f'<path d="M-3.6,1.2 L3.6,1.2 L6.8,17 Q0,19 -6.8,17 Z"/>'
        f'<path d="M-2.2,17.5 L-3.2,26 L-1.4,26 L-0.6,17.8 Z M2.2,17.5 L3.2,26 L1.4,26 L0.6,17.8 Z"/>'
        f'<path d="M7.5,-1 L10.5,26" stroke="{col}" stroke-width="1.1" stroke-linecap="round"/>'
        f"</g>"
    )


def seal2(doc: Doc, x, y, size, chars, col) -> str:
    """A red seal with two characters, top to bottom."""
    fs = size * 0.4
    t = "".join(
        doc.text(0, -size * 0.2 + k * size * 0.42 + fs * 0.36, ch, "brush", 400, fs, "#fbf5ea", anchor="middle")
        for k, ch in enumerate(chars)
    )
    return (
        f'<g transform="translate({f(x)} {f(y)}) rotate(-3)" filter="url(#inkseal)">'
        f'<rect x="{f(-size * 0.34)}" y="{f(-size / 2)}" width="{f(size * 0.68)}" height="{f(size)}" rx="{f(size * 0.08)}" fill="{col}"/>{t}</g>'
    )


QUOTE_JP = ("千日の稽古を鍛とし", "万日の稽古を錬とす")
QUOTE_EN = ("A thousand days of practice to forge,", "ten thousand days to polish.")


def musashi(p: dict) -> str:
    night = p["mode"] == "dark"
    Wd, H = W, 256
    doc = Doc(Wd, H, p)
    ink = "#d9d2c3" if night else "#1d1c22"
    bg = "#0d1018" if night else "#f8f3e9"
    orb = "#efe2bf" if night else p["shu"]
    doc.defs += [
        '<clipPath id="mclip"><rect width="880" height="256" rx="18"/></clipPath>',
        f'<linearGradient id="wash" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ink}" stop-opacity="1"/>'
        f'<stop offset="0.55" stop-color="{ink}" stop-opacity="0.35"/><stop offset="1" stop-color="{ink}" stop-opacity="0"/></linearGradient>',
        '<filter id="inkedge" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="3" seed="9" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="5"/><feGaussianBlur stdDeviation="0.6"/></filter>',
        '<filter id="dry" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.35 0.03" numOctaves="2" seed="5" result="n"/>'
        '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -3.2 2.55" result="holes"/>'
        '<feComposite in="SourceGraphic" in2="holes" operator="in" result="t"/><feDisplacementMap in="t" in2="n" scale="2.5"/></filter>',
        '<filter id="inkseal" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.6" numOctaves="2" seed="2" result="t"/>'
        '<feDisplacementMap in="SourceGraphic" in2="t" scale="1.6"/></filter>',
        '<filter id="mist" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="9"/></filter>',
        '<linearGradient id="scenefade" x1="0" y1="0" x2="1" y2="0"><stop offset="0.62" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
        '<mask id="scenemask"><rect width="440" height="256" fill="url(#scenefade)"/></mask>',
        paper("paper", 0.06 if not night else 0.05),
    ]
    b = ['<g clip-path="url(#mclip)">', f'<rect width="{Wd}" height="{H}" fill="{bg}"/>']
    b.append(f'<rect x="0.5" y="0.5" width="{Wd - 1}" height="{H - 1}" rx="18" fill="none" stroke="{p["line"]}"/>')

    # the ink scene on the left, fading out toward the words
    sc = ['<g mask="url(#scenemask)">']
    sc.append(f'<circle cx="168" cy="92" r="23" fill="{orb}" opacity="{0.95 if night else 0.9}"/>')
    sc.append(f'<path d="{enso(150, 104, 70, 17, 2.5, 115, 318)}" fill="{ink}" opacity="0.92" filter="url(#dry)"/>')
    layers = [
        (0.16, 214, [(70, 118), (128, 150), (196, 128), (262, 104), (330, 90)], 11),
        (0.30, 228, [(30, 96), (100, 120), (172, 92), (236, 112), (300, 78), (380, 66)], 12),
        (0.55, 244, [(-10, 70), (60, 88), (140, 62), (210, 74), (290, 52), (360, 44)], 13),
    ]
    for op, base, tops, seed in layers:
        sc.append(f'<path d="{peaks(-40, 460, base, tops, seed)}" fill="url(#wash)" opacity="{op}" filter="url(#inkedge)"/>')
    mist_col = "#0d1018" if night else "#f8f3e9"
    mist_op = 0.45 if night else 0.85
    for x, y, w_ in ((30, 176, 320), (-30, 214, 380)):
        sc.append(f'<rect x="{x}" y="{y}" width="{w_}" height="18" rx="9" fill="{mist_col}" opacity="{mist_op}" filter="url(#mist)"/>')
    # a rock in front, and the wanderer looking out at the mountains
    sc.append(f'<path d="M150,256 C176,240 214,229 256,225 C292,222 322,232 352,256 Z" fill="url(#wash)" opacity="0.75" filter="url(#inkedge)"/>')
    sc.append(traveller(256, 197, 1.05, ink))
    rnd = random.Random(6)
    for i in range(3):
        bx, by = 236 + i * 26 + rnd.uniform(-4, 4), 52 + i * 9
        sc.append(
            f'<path d="M{f(bx - 5)},{f(by)} Q{f(bx - 2.5)},{f(by - 3)} {f(bx)},{f(by)} Q{f(bx + 2.5)},{f(by - 3)} {f(bx + 5)},{f(by)}" '
            f'fill="none" stroke="{ink}" stroke-width="1.1" stroke-linecap="round" opacity="0.7"/>'
        )
    sc.append("</g>")
    b += sc

    # the words: English in the middle, the original as two columns on the right
    mx = 560
    label_jp = "宮本武蔵"
    lw = doc.tw(label_jp, "mincho", 700, 13, 3)
    en_lab = "MIYAMOTO MUSASHI, 1645"
    ew = doc.tw(en_lab, "mono", 400, 10.5, 2.4)
    total_w = lw + 14 + ew
    lx = mx - total_w / 2
    b.append(doc.text(lx, 70, label_jp, "mincho", 700, 13, p["shu"], ls=3))
    b.append(doc.text(lx + lw + 14, 70, en_lab, "mono", 400, 10.5, p["muted"], ls=2.4))
    b.append(doc.text(mx, 118, QUOTE_EN[0], "serif", 600, 27, p["text"], anchor="middle"))
    b.append(doc.text(mx, 152, QUOTE_EN[1], "serif", 600, 27, p["text"], anchor="middle"))
    b.append(f'<rect x="{mx - 16}" y="170" width="32" height="2" rx="1" fill="{p["shu"]}"/>')
    b.append(doc.text(mx, 198, "The Book of Five Rings  ·  Water scroll", "sans", 400, 13, p["dim"], anchor="middle"))
    for k, col_text in enumerate(QUOTE_JP):
        x = 838 - k * 36
        b.append(vertical(doc, x, 48, col_text, "brush", 400, 21, p["text"], gap=1.0))
    b.append(seal2(doc, 766, 196, 40, "鍛錬", p["seal"]))
    b.append(f'<rect width="{Wd}" height="{H}" filter="url(#paper)"/>')
    b.append("</g>")
    doc.add(*b)
    scene = "a pale moon" if night else "a red sun"
    return doc.render(
        "Miyamoto Musashi, The Book of Five Rings (1645): 千日の稽古を鍛とし、万日の稽古を錬とす",
        f"A thousand days of practice to forge, ten thousand days to polish. Ink painting of misty mountains, "
        f"a brush circle around {scene}, and a lone traveller in a straw hat.",
    )


# ---------------------------------------------------------------- footer

def footer(p: dict) -> str:
    night = p["mode"] == "dark"
    Wd, H = W, 176
    doc = Doc(Wd, H, p)
    sky = ("#070912", "#141a38") if night else ("#f4ede1", "#f5dcc8")
    water = ("#0b1022", "#06080f") if night else ("#e6ebf0", "#d6dee7")
    orb = "#f2e2b8" if night else p["shu"]
    doc.defs += [
        f'<linearGradient id="fsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/><stop offset="1" stop-color="{sky[1]}"/></linearGradient>',
        f'<linearGradient id="fwater" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{water[0]}"/><stop offset="1" stop-color="{water[1]}"/></linearGradient>',
        '<clipPath id="ff"><rect width="880" height="176" rx="18"/></clipPath>',
        '<filter id="fglow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="16"/></filter>',
        seigaiha("fw", "#232c4c" if night else "#c9d3de", r=11, sw=1),
        paper("paper", 0.05),
    ]
    b = ['<g clip-path="url(#ff)">', f'<rect width="{Wd}" height="{H}" fill="url(#fsky)"/>']
    hy = 128
    b.append(f'<circle cx="{Wd / 2}" cy="{hy}" r="54" fill="{orb}" opacity="0.25" filter="url(#fglow)"/>')
    b.append(f'<circle cx="{Wd / 2}" cy="{hy}" r="34" fill="{orb}"/>')
    b.append(f'<rect x="0" y="{hy}" width="{Wd}" height="{H - hy}" fill="url(#fwater)"/>')
    b.append(f'<rect x="0" y="{hy}" width="{Wd}" height="{H - hy}" fill="url(#fw)" opacity="0.8"/>')
    rnd = random.Random(8)
    for i in range(7):
        y = hy + 7 + i * 5.5
        w_ = 64 - i * 6 + rnd.uniform(-6, 6)
        b.append(
            f'<rect x="{f(Wd / 2 - w_ / 2)}" y="{f(y)}" width="{f(w_)}" height="1.6" rx="0.8" fill="{orb}" opacity="0.55">'
            f'<animate attributeName="opacity" values="0.2;0.75;0.2" dur="{rnd.uniform(2.5, 4.5):.1f}s" begin="{-rnd.uniform(0, 4):.1f}s" repeatCount="indefinite"/></rect>'
        )
    b.append(doc.text(Wd / 2, 52, "七転び八起き", "mincho", 700, 24, p["text"], anchor="middle", ls=10))
    b.append(doc.text(Wd / 2, 80, "Fall seven times, stand up eight.", "serif", 500, 18, p["dim"], anchor="middle"))
    b.append(crest(60, 64, 22, p["text"], p["shu"], "none", 1.4))
    b.append(doc.text(Wd - 60, 60, "またね", "kana", 500, 13, p["dim"], anchor="middle", ls=3))
    b.append(doc.text(Wd - 60, 78, "SEE YOU", "mono", 400, 9, p["muted"], anchor="middle", ls=2))
    b.append(f'<rect width="{Wd}" height="{H}" filter="url(#paper)"/>')
    b.append("</g>")
    doc.add(*b)
    return doc.render("Fall seven times, stand up eight", "A Japanese proverb, 七転び八起き, over a calm lake at sunset.")


def heading_alt(key: str) -> str:
    title, _, _, en = HEADINGS[key]
    return f"{title}: {en.capitalize()}"


def numbers_svg(p: dict, stats: dict) -> str:
    tiles = [
        (f"{stats['total']:,}", "", "CONTRIBUTIONS THIS YEAR", "年"),
        (str(stats["longest"]), "days", "LONGEST STREAK", "連"),
        (str(len(stats["repo_langs"])), "", "PUBLIC REPOS", "庫"),
        (str(stats["apps"]), "", "APPS YOU CAN USE", "作"),
    ]
    return numbers(p, tiles, stats["langs"])


ALT = {
    "hero": ("Mazy (HisokaDrip): AI and ML student who builds Windows and Android apps. Kerala, India. "
             "Freelance with BMYTech. The banner shows Mount Fuji with a pagoda, a lake and falling cherry blossoms: "
             "at night under a full moon in dark mode, and in daytime under a red sun in light mode."),
    "musashi": ("A line from Miyamoto Musashi's The Book of Five Rings, 1645: 千日の稽古を鍛とし、万日の稽古を錬とす. "
                "In English: a thousand days of practice to forge, ten thousand days to polish. "
                "Shown as an ink painting of misty mountains, a brush circle around the moon or sun, and a lone traveller in a straw hat."),
    "footer": "A Japanese proverb: 七転び八起き, fall seven times, stand up eight.",
}


def build_static(sync: str | None = None) -> None:
    for p in THEMES:
        m = p["mode"]
        write(f"{m}/hero.svg", hero(p))
        write(f"{m}/about.svg", about(p))
        write(f"{m}/toolbox.svg", toolbox(p))
        write(f"{m}/footer.svg", footer(p))
        write(f"{m}/musashi.svg", musashi(p))
        for key in HEADINGS:
            write(f"{m}/h-{key}.svg", heading(p, key))


if __name__ == "__main__":
    build_static()
    print("static theme assets written")
