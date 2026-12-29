"""Shared pieces for the profile pictures: colours, text with its own fonts, and small animation helpers."""
from __future__ import annotations

import base64
from pathlib import Path

from fontkit import Fonts, width as text_width

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
RENDER_LIVE = ROOT / "build"  # today's pictures of the year, before the words go on

NIGHT = {
    "mode": "dark", "panel": "#0a0f17", "inset": "#070b11", "line": "#1d2938", "line2": "#34475d",
    "text": "#edf3f7", "dim": "#b4c2ce", "muted": "#8093a6", "hud": "#ffb35c", "rust": "#ff5b4b",
    "teal": "#62d8dc", "violet": "#a4aef5", "ghost": "#121b28",
}
DAY = {
    "mode": "light", "panel": "#f5f8fa", "inset": "#e8eef3", "line": "#d2dde6", "line2": "#a3b5c4",
    "text": "#111a24", "dim": "#374656", "muted": "#5b6d7e", "hud": "#a84c08", "rust": "#c22e1f",
    "teal": "#0a6f78", "violet": "#4b55b4", "ghost": "#dde6ed",
}
THEMES = (NIGHT, DAY)

STACK = {
    "title": "'sg-title','Saira Semi Condensed','Segoe UI',Arial,sans-serif",
    "mincho": "'sg-mincho','Shippori Mincho B1','Yu Mincho',serif",
    "gothic": "'sg-gothic','Zen Kaku Gothic New','Yu Gothic',sans-serif",
    "dot": "'sg-dot',DotGothic16,monospace",
    "noise": "'sg-noise','RocknRoll One','Yu Gothic',sans-serif",
    "sans": "'sg-sans',Inter,'Segoe UI',Helvetica,Arial,sans-serif",
    "mono": "'sg-mono','JetBrains Mono',Consolas,monospace",
}

LANG_COLORS = {
    "Python": ("#ffb35c", "#b05a10"), "C#": ("#62d8dc", "#0a6f78"), "Go": ("#86b4ff", "#2f5fa8"),
    "TypeScript": ("#a4aef5", "#4b55b4"), "JavaScript": ("#f3dc7c", "#86690a"), "Kotlin": ("#ff8fb0", "#b03a62"),
    "HTML": ("#d9c6a8", "#806646"), "Rust": ("#ff7a5c", "#b03e22"), "C": ("#a9b6c6", "#5a6a7c"),
    "Jupyter": ("#f29a5e", "#a8571a"), "other": ("#53657a", "#a9b8c5"),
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


# ---- a timeline in CSS. Without animation every element rests in its base state, which is the finished picture.

class Reel:
    def __init__(self, doc: "Doc", seconds: float):
        self.doc, self.T, self.n = doc, seconds, 0

    def _pc(self, t: float) -> str:
        return f"{100 * min(max(t, 0), self.T) / self.T:.3f}".rstrip("0").rstrip(".") + "%"

    def _put(self, keys, timing: str, base: str) -> str:
        """timing: any CSS timing, or "film12" / "film24": the movement is cut into that many pictures a second, all on the same beat."""
        self.n += 1
        name = f"k{self.n}"
        if timing.startswith("film"):
            fps = int(timing[4:])
            keys = [(round(t * fps) / fps, v) for t, v in keys]
            body = "".join(f"{self._pc(t)}{{{v}" + (f";animation-timing-function:steps({max(1, round((u - t) * fps))})" if v != w else "") + "}" for (t, v), (u, w) in zip(keys, keys[1:] + keys[-1:]))
            timing = "step-end"
        else:
            body = "".join(f"{self._pc(t)}{{{v}}}" for t, v in keys)
        self.doc.css += f"@keyframes {name}{{{body}}}.{name}{{{base}animation:{name} {self.T:g}s {timing} infinite}}"
        return name

    def seen(self, spans, rest=False) -> str:
        """Visible only during the given (start, end) spans. rest: also visible when nothing moves."""
        keys, spans = [], sorted(spans)
        keys.append((0, "visibility:visible" if spans and spans[0][0] <= 0 else "visibility:hidden"))
        for a, b in spans:
            if a > 0:
                keys.append((a, "visibility:visible"))
            if b < self.T:
                keys.append((b, "visibility:hidden"))
        return self._put(keys, "step-end", "" if rest else "visibility:hidden;")

    def never(self) -> str:
        """Only there when nothing moves."""
        return self._put([(0, "visibility:hidden"), (self.T, "visibility:hidden")], "step-end", "")

    def fade(self, pts, rest=None, ease="linear") -> str:
        """Opacity through (time, value) points."""
        return self._put([(t, f"opacity:{v:g}") for t, v in pts], ease, "" if rest is None else f"opacity:{rest:g};")

    def move(self, pts, ease="linear", unit="px", base="") -> str:
        return self._put([(t, f"transform:translate({x:.2f}{unit},{y:.2f}{unit})") for t, x, y in pts], ease, base)

    def dash(self, pts, ease="linear") -> str:
        return self._put([(t, f"stroke-dashoffset:{v:.1f}") for t, v in pts], ease, "")

    def sway(self, ax: float, ay=0.0, fps=12, phase=0.0) -> str:
        """A slow drift there and back, moved in small steps like a camera stand."""
        import math

        n = 16
        pts = [(self.T * i / n, ax * math.sin(2 * math.pi * (i / n + phase)), ay * math.sin(2 * math.pi * (i / n + phase))) for i in range(n + 1)]
        return self.move(pts, f"steps({max(1, round(self.T / n * fps))})")


CALM = ".still{display:none}@media (prefers-reduced-motion:reduce){*{animation:none!important}.film{display:none}.still{display:inline}}"
