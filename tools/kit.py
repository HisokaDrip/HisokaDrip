"""Shared pieces for the profile pictures: colours, text with its own fonts, and small animation helpers."""
from __future__ import annotations

import base64
from pathlib import Path

from fontkit import Fonts, width as text_width

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
RENDER_LIVE = ROOT / "build"  # today's pictures of the year, before the words go on

DUSK = {
    "mode": "dark", "panel": "#0f0c0d", "inset": "#090708", "line": "#2d2521", "line2": "#4a3b33",
    "text": "#f5ead7", "dim": "#c4b49e", "muted": "#93826f", "hud": "#f4a751", "rust": "#ee6c35",
    "teal": "#7ed0c4", "violet": "#ab92da", "ghost": "#1c1614",
}
DAY = {
    "mode": "light", "panel": "#fcf7ee", "inset": "#f4ebdb", "line": "#e6d9c3", "line2": "#c9b391",
    "text": "#231913", "dim": "#554437", "muted": "#7a6552", "hud": "#a04c14", "rust": "#c24d1a",
    "teal": "#1b726a", "violet": "#6a4ea4", "ghost": "#ebdfca",
}
THEMES = (DUSK, DAY)

STACK = {
    "display": "'sg-display',Michroma,'Segoe UI',Arial,sans-serif",
    "wide": "'sg-wide',Syncopate,'Segoe UI',Arial,sans-serif",
    "grotesk": "'sg-grotesk','Space Grotesk','Segoe UI',Arial,sans-serif",
    "sans": "'sg-sans',Inter,'Segoe UI',Helvetica,Arial,sans-serif",
    "mono": "'sg-mono','JetBrains Mono',Consolas,monospace",
}

LANG_COLORS = {
    "Python": ("#f4a751", "#bf5817"), "C#": ("#7ed0c4", "#1b726a"), "Go": ("#8fb0ec", "#36589f"),
    "TypeScript": ("#b8a0ea", "#6a4ea4"), "JavaScript": ("#ead67e", "#8a6c0c"), "Kotlin": ("#ef95b7", "#ad4373"),
    "HTML": ("#dcc8a7", "#85694a"), "Rust": ("#dc8f63", "#9c5029"), "C": ("#aea7bf", "#635d76"),
    "Jupyter": ("#e78a50", "#ae5c1c"), "other": ("#6e635c", "#b3a490"),
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def lang_color(lang: str, p: dict) -> str:
    return LANG_COLORS.get(lang, LANG_COLORS["other"])[0 if p["mode"] == "dark" else 1]


def xml(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def P(pt) -> str:
    return f"{f(pt[0])},{f(pt[1])}"


class Doc:
    def __init__(self, w: int, h: int, p: dict):
        self.w, self.h, self.p = w, h, p
        self.fonts = Fonts()
        self.defs: list[str] = []
        self.body: list[str] = []
        self.css = ""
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
        sp = ' xml:space="preserve"' if "  " in s else ""
        return (f'<text x="{f(x)}" y="{f(y)}" font-family="{STACK[fam]}" font-weight="{wt}" font-size="{f(size)}"'
                f'{l} text-anchor="{anchor}" fill="{fill}"{o}{sp}{extra}>{xml(s)}{inner}</text>')

    def tw(self, s, fam, wt, size, ls=0.0) -> float:
        return text_width(fam, wt, s, size, ls)

    def clip(self, x, y, w, h, r=0.0) -> str:
        cid = self.uid("c")
        self.defs.append(f'<clipPath id="{cid}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(r)}"/></clipPath>')
        return cid

    def render(self, title: str, desc: str = "") -> str:
        d = f"<desc>{xml(desc)}</desc>" if desc else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{xml(title)}">'
                f"<title>{xml(title)}</title>{d}{self.fonts.style(self.css)}<defs>{''.join(self.defs)}</defs>"
                f"{''.join(self.body)}</svg>\n")


def write(path: str, s: str) -> None:
    out = ASSETS / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s, encoding="utf-8")


def data_uri(path: Path) -> str:
    mime = {".png": "image/png", ".avif": "image/avif", ".webp": "image/webp", ".jpg": "image/jpeg"}[path.suffix]
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def wrap(doc: Doc, text: str, fam, wt, size, maxw, max_lines=9) -> list[str]:
    lines, cur = [], ""
    for w_ in " ".join(text.split()).split(" "):
        trial = w_ if not cur else f"{cur} {w_}"
        if doc.tw(trial, fam, wt, size) <= maxw:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    # share the last two lines more evenly, so no word is left alone
    if 2 <= len(lines) <= max_lines and doc.tw(lines[-1], fam, wt, size) < maxw * 0.45:
        ws, best = (lines[-2] + " " + lines[-1]).split(" "), None
        for k in range(1, len(ws)):
            a, b = " ".join(ws[:k]), " ".join(ws[k:])
            wa, wb = doc.tw(a, fam, wt, size), doc.tw(b, fam, wt, size)
            if max(wa, wb) <= maxw and (best is None or abs(wa - wb) < best[0]):
                best = (abs(wa - wb), a, b)
        if best:
            lines[-2:] = [best[1], best[2]]
    if len(lines) > max_lines:
        last = " ".join(lines[max_lines - 1:])
        while doc.tw(last + "…", fam, wt, size) > maxw and " " in last:
            last = last.rsplit(" ", 1)[0]
        lines = lines[: max_lines - 1] + [last.rstrip(" ,;:-—") + "…"]
    return lines


# ---- animation. The plain attribute is always the finished picture, so a viewer without animation still sees it whole.

def _kt(ts, dur) -> str:
    out, prev = [], -1.0
    for t in ts:
        k = min(max(t / dur, 0), 1)
        k = max(k, prev + 1e-4) if prev >= 0 else 0.0
        out.append(k)
        prev = k
    return ";".join(f"{k:.4f}".rstrip("0").rstrip(".") for k in out)


def steps(attr: str, ts, vals, dur: float, tag="animate", extra="") -> str:
    """Jump from value to value at the given seconds."""
    return (f'<{tag} attributeName="{attr}"{extra} calcMode="discrete" values="{";".join(map(str, vals))}" '
            f'keyTimes="{_kt(ts, dur)}" dur="{dur:g}s" repeatCount="indefinite"/>')


def ramp(attr: str, ts, vals, dur: float, tag="animate", extra="") -> str:
    """Move smoothly through the values; the last key is the end of the loop."""
    return (f'<{tag} attributeName="{attr}"{extra} values="{";".join(map(str, vals))}" keyTimes="{_kt(ts, dur)}" '
            f'dur="{dur:g}s" repeatCount="indefinite"/>')


def shown(spans, dur: float) -> str:
    """Visible only during the given (start, end) spans."""
    ts, vs = [0.0], [0]
    for a, b in spans:
        if a <= 0:
            vs[0] = 1
        else:
            ts.append(a); vs.append(1)
        if b < dur:
            ts.append(b); vs.append(0)
    return steps("opacity", ts, vs, dur)


def strip(doc: Doc, x, y, items, ts, dur, fam, wt, size, fill, w, anchor="start", ls=0.0, final=-1) -> str:
    """One line of text that switches between items: a column of lines moved behind a window."""
    lh = size * 1.8
    cid = doc.clip(x - (w if anchor == "end" else 0) - 2, y - size * 1.15, w + 4, size * 1.6)
    n = len(items)
    col = "".join(doc.text(x, y + i * lh, s, fam, wt, size, fill, anchor=anchor, ls=ls) for i, s in enumerate(items))
    vals = [f"0 {f(-i * lh)}" for i in range(n)]
    ts = list(ts)
    if ts[0] > 0:
        ts, vals = [0.0] + ts, ["0 400"] + vals
    k = n - 1 if final < 0 else final
    return (f'<g clip-path="url(#{cid})"><g transform="translate(0 {f(-k * lh)})">{col}'
            + steps("transform", ts, vals, dur, "animateTransform", ' type="translate"') + "</g></g>")


def blink_dot(x, y, r, col, dur=1.6) -> str:
    return (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{col}">'
            f'<animate attributeName="opacity" values="1;0.25;1" dur="{dur:g}s" repeatCount="indefinite"/></circle>')
