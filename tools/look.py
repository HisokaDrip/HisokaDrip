"""The look of the profile page: one night, told down the page.

The whole city loses power. One person with a lamp goes where the problem is,
builds the fix, and stays until the lights are back.

The city and the person are filmed by the two small C programs in engine/ and
kept as pictures in assets/render/. This file cuts them together, sets the
words, and draws everything else. Every picture comes for computers and for
phones, and works in GitHub's dark and light mode.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from functools import lru_cache

import demos
from kit import ASSETS, CALM, MONTHS, ROOT, THEMES, Doc, P, Reel, data_uri, f, lang_color, ramp, wrap, write

W, PW = 880, 400
RENDER = ASSETS / "render"


@lru_cache(None)
def pic(name: str) -> str:
    for ext in (".avif", ".webp", ".png"):
        if (RENDER / f"{name}{ext}").exists():
            return data_uri(RENDER / f"{name}{ext}")
    raise FileNotFoundError(name)


def has(name: str) -> bool:
    return any((RENDER / f"{name}{e}").exists() for e in (".avif", ".webp", ".png"))


def edge(w, h, r=10, col="#cfe6ff", op=0.14) -> str:
    return f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r - 0.5}" fill="none" stroke="{col}" stroke-opacity="{op}"/>'


def fade(doc: Doc, col: str, x1, y1, x2, y2, stops, rect) -> str:
    gid = doc.uid("g")
    doc.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}">'
                    + "".join(f'<stop offset="{o}" stop-color="{col}" stop-opacity="{a}"/>' for o, a in stops) + "</linearGradient>")
    x, y, w, h = rect
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="url(#{gid})"/>'


def halo(doc: Doc, col: str, stops=((0, 0.9), (0.18, 0.42), (0.5, 0.12), (1, 0))) -> str:
    """A round glow; returns the id of its paint."""
    gid = doc.uid("h")
    doc.defs.append(f'<radialGradient id="{gid}">' + "".join(f'<stop offset="{o}" stop-color="{col}" stop-opacity="{a}"/>' for o, a in stops) + "</radialGradient>")
    return gid


def fit(doc: Doc, s, fam, wt, target, ls_em) -> float:
    """The size at which a line, spaced by ls_em, is exactly target wide."""
    w = doc.tw(s, fam, wt, 100) + 100 * ls_em * (len(s) - 1)
    return 100 * target / w


def caption(doc: Doc, x, y, s, size, extra="", fill="#ffffff", anchor="middle") -> str:
    """Words at the foot of the frame, the way films are subtitled."""
    return doc.text(x, y, s, "sans", 600, size, fill, anchor=anchor, extra=f' paint-order="stroke" stroke="#04070d" stroke-width="{f(size * .22)}" stroke-linejoin="round"' + extra)


def cells(doc: Doc, n: int, cols: int, w: float, h: float, seconds: float) -> str:
    """The class that slides a sheet of n drawings behind its window, one drawing at a time."""
    name = doc.uid("s")
    keys = "".join(f"{100 * i / n:.3f}%{{transform:translate({-(i % cols) * w:g}px,{-(i // cols) * h:g}px)}}" for i in range(n))
    doc.css += f"@keyframes {name}{{{keys}}}.{name}{{animation:{name} {seconds:g}s step-end infinite}}"
    return name


def window(name: str, cls: str, box, size, cols: int, rows: int) -> str:
    (x, y, w, h), (fw, fh) = box, size
    return (f'<svg x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" viewBox="0 0 {fw:g} {fh:g}" overflow="hidden">'
            f'<image class="{cls}" href="{pic(name)}" width="{fw * cols:g}" height="{fh * rows:g}" preserveAspectRatio="none"/></svg>')


# ---------------------------------------------------------------- the opening

NIGHT = 16.0                         # seconds from one power cut to the next
FALL, DARK, RISE, BACK = 4.0, 6.0, 10.6, 12.9  # it starts to fail, all dark, it starts to return, all back
SAY = [("I go where the problem is,", 3.3, 7.0), ("build the fix,", 7.3, 10.3), ("and stay until it works.", 10.6, 15.4)]
TITLE, AIM = "FREELANCE DEVELOPER", "Aiming for Forward Deployed Engineer"
FACTS = "AI & ML student  ·  AWS certified  ·  Kerala, India"


TICK = 1 / 24  # film speed. Everything in the opening moves on these ticks, so the browser never draws more than 24 pictures a second


def tick(t: float, n: int = 1) -> float:
    return round(t / (n * TICK)) * n * TICK


@lru_cache(None)
def switches(phone: bool) -> dict:
    """Where the cut-out of each switch belongs."""
    return json.loads((RENDER / "switches.json").read_text())["phone" if phone else "wide"]


def pulse(doc: Doc, values, seconds: float, delay=0.0, fps=12) -> str:
    """A light that breathes or flickers through the given values, in small steps."""
    n, name = round(seconds * fps), doc.uid("q")
    at = lambda u: (lambda i, v: values[i] + (values[min(i + 1, len(values) - 1)] - values[i]) * v)(*(lambda x: (int(x), x - int(x)))(u * (len(values) - 1)))
    keys = "".join(f"{100 * k / n:.2f}%{{opacity:{at(k / n):.2f}}}" for k in range(n))
    doc.css += f"@keyframes {name}{{{keys}}}.{name}{{opacity:{max(values):g};animation:{name} {n / fps:.4g}s {-round(delay * fps) / fps:.4g}s step-end infinite}}"
    return name


def waves(ids: list[int], t0: float, t1: float, going: bool, seed=3) -> list[tuple[float, list[int]]]:
    """Which parts are lit at which moment. Each part flickers once before it goes or comes."""
    import random

    r = random.Random(seed)
    order = sorted(ids, key=lambda i: (-(i // 3) if going else i // 3, r.random()))
    n, lit, ev = len(order), {i: going for i in ids}, []
    for k, i in enumerate(order):
        t = t0 + (t1 - t0 - .25) * k / max(n - 1, 1)
        ev += [(t, i, not going), (t + .09, i, going), (t + .17, i, not going)]
    out, grid = [], 2 * TICK
    ev.sort()
    t = t0
    while t < t1 + grid:
        ch = [e for e in ev if t - grid <= e[0] < t]
        if ch:
            for _, i, v in ch:
                lit[i] = v
            now = [i for i in ids if lit[i]]
            if not out or out[-1][1] != now:
                out.append((t, now))
        t += grid
    return out


def flap(doc: Doc, up: str, dn: str, beat: int) -> str:
    """Wings drawn twice, up and down, shown in turn."""
    key = ("flap", beat)
    if key not in doc.__dict__.setdefault("shared", {}):
        a, n = doc.uid("w"), (.42, .5, .58)[beat]
        doc.shared[key] = a
        doc.css += (f"@keyframes {a}u{{0%{{visibility:visible}}50%{{visibility:hidden}}}}@keyframes {a}d{{0%{{visibility:hidden}}50%{{visibility:visible}}}}"
                    f".{a}u{{animation:{a}u {n}s step-end infinite}}.{a}d{{visibility:hidden;animation:{a}d {n}s step-end infinite}}")
    a = doc.shared[key]
    return f'<path class="{a}u" d="{up}"/><path class="{a}d" d="{dn}"/>'


def birds(t: Reel, r, w, h, phone) -> str:
    """A flock that leaves the roofs when the power goes."""
    out = []
    for i in range(13 if not phone else 9):
        x, y, s = i * 11 + r.uniform(-8, 8), r.uniform(-16, 16), r.uniform(2.6, 4.2)
        up = f"M{f(x - s)},{f(y - s * .6)}Q{f(x - s * .4)},{f(y - s * .5)} {f(x)},{f(y)}Q{f(x + s * .4)},{f(y - s * .5)} {f(x + s)},{f(y - s * .6)}"
        dn = f"M{f(x - s)},{f(y + s * .5)}Q{f(x - s * .5)},{f(y - s * .1)} {f(x)},{f(y)}Q{f(x + s * .5)},{f(y - s * .1)} {f(x + s)},{f(y + s * .5)}"
        out.append(flap(t.doc, up, dn, i % 3))
    x0, y0, x1, y1 = (w * .46, h * .30, w * 1.10, h * .02) if not phone else (w * .34, h * .40, w * 1.05, h * .06)
    a, c = DARK - 1, 14.0
    return (f'<g class="{t.seen([(a, c)])}"><g class="{t.move([(0, 0, 0), (a, 0, 0), (c, x1 - x0, y1 - y0), (NIGHT, x1 - x0, y1 - y0)], "film12")}"><g transform="translate({f(x0)},{f(y0)})" fill="none" stroke="#1c2a3a" stroke-width="1.2" stroke-linecap="round" stroke-opacity=".85">'
            + "".join(out) + "</g></g></g>")


def hero(p: dict, phone=False) -> str:
    w, h = (PW, 560) if phone else (W, 495)
    end = "-phone" if phone else ""
    day = p["mode"] == "light"  # people who read GitHub in the light see the same story in the morning
    pre, fig = ("day-", "him-day-") if day else ("hero-", "him-")
    doc = Doc(w, h, p)
    doc.css = CALM
    t = Reel(doc, NIGHT)
    size = f'width="{w}" height="{h}" preserveAspectRatio="none"'
    mk = json.loads((RENDER / "hero.json").read_text())["phone" if phone else "wide"]
    lit_all, not_all = [(0, FALL), (BACK, NIGHT)], [(FALL, BACK)]
    full, dark = t.seen(lit_all, True), t.seen(not_all)

    where = switches(phone)

    def cut(name: str, cls: str) -> str:
        x, y, cw, ch = where[name]
        return f'<image class="{cls}" href="{pic(f"{pre}s{name}{end}")}" x="{x:g}" y="{y:g}" width="{cw:g}" height="{ch:g}" preserveAspectRatio="none"/>'

    def switching(ids, a0, a1, b0, b1, seed) -> str:
        """Each switch has its own moment to fail and its own moment to come back."""
        spans: dict = {i: [] for i in ids}
        for t0, t1, going in ((a0, a1, True), (b0, b1, False)):
            st = [(tick(at), now) for at, now in waves(ids, t0, t1, going, seed)]
            st = ([(FALL, ids)] if going else []) + st + [(BACK, [])]
            for (at, now), (until, _) in zip(st, st[1:]):
                for i in now:
                    if spans[i] and abs(spans[i][-1][1] - at) < 1e-6:
                        spans[i][-1][1] = until
                    elif until > at:
                        spans[i].append([at, until])
        return "".join(cut(f"{i:02d}", t.seen(spans[i])) for i in ids if spans[i])

    city, near = ([i for i in range(a, c) if f"{i:02d}" in where] for a, c in ((0, 24), (24, 30)))

    # ---- far away: sky and city
    b = [f'<g class="{t.sway(1.6 if not phone else 1.0)}">', f'<image class="{dark}" href="{pic(f"{pre}city-off{end}")}" {size}/>']
    # stars that twinkle once the city is dark, and one that falls
    import random

    r = random.Random(12)
    tw = []
    for i in range(0 if day else 16 if not phone else 9):
        x, y = r.uniform(.03, .90) * w, r.uniform(.015, .20) * h
        if not phone and x < 460 and y > 52:
            y = r.uniform(8, 48)
        if phone and x < 150:
            x += 150
        a = tick(r.uniform(0, 1.2), 2)
        tw.append(f'<circle class="{t.fade([(0, 0), (DARK - .4, 0), (DARK + .4 + a, .95), (DARK + 1.2 + a, .2), (DARK + 2.0 + a, 1), (DARK + 2.9 + a, .25), (RISE + .4, .9), (RISE + 1.15, 0), (NIGHT, 0)], 0, "film12")}" cx="{f(x)}" cy="{f(y)}" r="{f(r.uniform(.7, 1.25))}" fill="{r.choice(["#ffffff", "#cfe0ff", "#ffe6c8"])}"/>')
    b.append("".join(tw))
    sx, sy = (300, 34) if phone else (610, 16)
    if day:  # by day there are no stars: when the hum of the city stops, the birds take off
        b.append(birds(t, r, w, h, phone))
    else:
        b.append(f'<path class="{t.dash([(0, 0), (8.75, 0), (9.25, -150), (NIGHT, -150)], "film24")}" d="M{sx},{sy}l-150,52" pathLength="100" stroke="#eaf3ff" stroke-width="1.3" stroke-linecap="round" stroke-dasharray="0 1 16 300" fill="none"/>')
    b.append(f'<g class="{dark}">' + cut("sky", t.fade([(0, 1), (4.75, 1), (6.25, 0), (11.5, 0), (BACK, 1), (NIGHT, 1)], 0, "film12")) + "</g>")
    b.append(switching(city, FALL, 5.7, RISE + .4, BACK - .1, 3))
    b.append(f'<image class="{full}" href="{pic(f"{pre}city-on{end}")}" {size}/>')
    # the night train: it stops where it is when the power goes, and moves on when it is back
    rail = [q for q in mk["rail"]]
    path = "M" + "L".join(P(q) for q in rail)
    long = sum(math.dist(a, c) for a, c in zip(rail, rail[1:]))
    gap, train = (560, 190) if not phone else (520, 200)
    rest_at = (430 if not phone else 150) + train  # where its nose stands in the dark
    run = t.dash([(0, -(rest_at - gap * (3.1 + 1.2) / 7.4)), (3.1, -(rest_at - gap * 1.2 / 7.4 * .55)), (4.6, -rest_at), (12.7, -rest_at), (14.0, -(rest_at + gap * 1.2 / 7.4 * .75)), (NIGHT, -(rest_at + gap - gap * (3.1 + 1.2) / 7.4))], "film24")
    dash = lambda a, c: f'stroke-dasharray="{a} {c}"'
    y_off = 1.2
    band = halo  # keep the name short below
    clip = doc.uid("c")
    if not phone:
        doc.defs.append(f'<clipPath id="{clip}"><path d="M412,280H{w}V330H412Z"/></clipPath>')
    else:
        doc.defs.append(f'<clipPath id="{clip}"><path d="M141,360H356V420H141Z"/></clipPath>')
    b.append(f'<g clip-path="url(#{clip})" fill="none"><g class="film" transform="translate(0,{y_off})">'
             f'<path class="{run}" d="{path}" stroke="{"#e8edf1" if day else "#2a3948"}" stroke-width="4.6" {dash(train, gap - train)}/>'
             f'<g class="{t.seen([(0, 4.75), (12.6, NIGHT)])}"><path class="{run}" d="{path}" stroke="#ffd9a0" stroke-width="9" stroke-opacity=".16" {dash(train, gap - train)}/>'
             f'<path class="{run}" d="{path}" stroke="{"#ffdf9a" if day else "#fff3d6"}" stroke-width="1.9" stroke-dasharray="{" ".join(["21.6 2"] * 7 + ["21.6 " + str(round(gap - train + 3, 1))])}"/></g></g></g>')
    red = halo(doc, "#ff4636")
    for i, (x, y) in enumerate([] if day else mk["red"] + mk["mast"][:3]):
        b.append(f'<g class="{pulse(doc, (.15, .5, .85, 1, .9, .75, .6, .48, .38, .3, .22, .15), 2.25, i * .61)}">'
                 f'<circle cx="{f(x)}" cy="{f(y)}" r="{6.5 if i % 3 else 8.5}" fill="url(#{red})"/><circle cx="{f(x)}" cy="{f(y)}" r="1" fill="#ffd0c4"/></g>')
    b.append("</g>")

    # ---- the two towers close by, and the letters on the roof
    b += [f'<g class="{t.sway(3.6 if not phone else 2.2)}">', f'<image class="{dark}" href="{pic(f"{pre}near-off{end}")}" {size}/>', switching(near, 4.7, 5.95, RISE + .1, 12.2, 8), f'<image class="{full}" href="{pic(f"{pre}near-on{end}")}" {size}/>']
    if not phone:
        s1 = fit(doc, TITLE, "title", 700, 338, .10)
        b.append(f'<g transform="translate(50,0) skewY(-1.1)">' + doc.text(0, 224, TITLE, "title", 700, s1, "#f4f9fc", ls=s1 * .10)
                 + doc.text(1, 249, AIM, "sans", 500, 18.6, "#ffc27a") + doc.text(1, 271, FACTS, "sans", 500, 13.4, "#b9cad8") + "</g>")
    b.append("</g>")

    # ---- the roof we stand on, and him
    ppm, fx, fy, lx, ly, fw, fh = map(float, (RENDER / "him.txt").read_text().split())
    cam = {True: (285, 409.8, 824.9 / 5.9), False: (676, 332.3, 844.6 / 5.9)}[phone]
    k = cam[2] / ppm
    hx, hy = cam[0] - fx * k, cam[1] - fy * k
    box, step = (hx, hy, fw * k, fh * k), cells(doc, 24, 6, fw, fh, 3)
    on2off = [(0, 0), (5.35, 0), (5.6, 1), (RISE + .6, 1), (RISE + .85, 0), (NIGHT, 0)]
    off2on = [(a, 1 - v) for a, v in on2off]
    b.append(f'<g class="{t.sway(7.5 if not phone else 4.0)}">')
    b.append(f'<image href="{pic(f"{pre}roof-on{end}")}" {size}/><image class="{t.fade(on2off, 0, "film12")}" href="{pic(f"{pre}roof-off{end}")}" {size}/>')
    gx, gy = hx + lx * k, hy + ly * k
    warm = halo(doc, "#ffb25a")
    b.append(f'<circle class="{t.fade([(q, .12 + .78 * v) for q, v in on2off], .12, "film12")}" cx="{f(gx)}" cy="{f(gy)}" r="{120 if not phone else 110}" fill="url(#{warm})"/>')
    b.append(f'<g class="{t.fade(on2off, 0, "film12")}">' + window(fig + "off", step, box, (fw, fh), 6, 4) + f'</g><g class="{t.fade(off2on, 1, "film12")}">' + window(fig + "on", step, box, (fw, fh), 6, 4) + "</g>")
    b.append(f'<g class="{t.fade(on2off, 0, "film12")}"><circle cx="{f(gx)}" cy="{f(gy)}" r="26" fill="url(#{warm})" class="{pulse(doc, (.8, 1, .86, .96, .8), 2.75)}"/></g>')
    b.append("</g>")

    b.append("<!--words-->")
    # ---- words
    if phone:
        b.append(fade(doc, "#05080f" if not day else "#f7fafc", 0, 400, 0, 560, [(0, 0), (.45, .72 if not day else .86), (1, .92 if not day else .98)], (0, 400, w, 160)))
        s1 = fit(doc, TITLE, "title", 700, 318, .10)
        b.append(doc.text(24, 494, TITLE, "title", 700, s1, p["text"] if day else "#f4f9fc", ls=s1 * .10) + doc.text(24, 519, AIM, "sans", 500, 18.2, p["hud"] if day else "#ffc27a") + doc.text(24, 543, FACTS, "sans", 500, 15.4, p["dim"] if day else "#b9cad8"))
    x, y, s = (w / 2, 455, 20.5) if phone else (w / 2 + 6, 470, 21)
    for line, a, c in SAY:
        b.append(f'<g class="{t.seen([(a, c)])}">' + caption(doc, x, y, line, s) + "</g>")
    b.append(f'<g class="{t.never()}">' + caption(doc, x, y, "I go where the problem is, build the fix, and stay until it works." if not phone else "I go, I build, I stay until it works.", 17 if not phone else 17) + "</g>")
    b.append(edge(w, h) if not day else edge(w, h, col="#1a2a3a", op=.16))
    cid = doc.clip(0, 0, w, h, 10)
    # everything is drawn a little larger than the frame, so the slow drift never shows an edge
    big = 1.022
    n = b.index("<!--words-->")
    doc.add(f'<g clip-path="url(#{cid})"><rect width="{w}" height="{h}" fill="#070c16"/><g transform="translate({f(-w * (big - 1) / 2)},{f(-h * (big - 1) / 2)}) scale({big})">', *b[:n], "</g>", *b[n + 1:], "</g>")
    return doc.render("Mazy, freelance developer")


# ---------------------------------------------------------------- title cards

HEADINGS = {
    "work": ("第一話", "現場", "How I work", "four steps, the same every time"),
    "apps": ("第二話", "灯り", "Apps", "free to download, with the source"),
    "projects": ("第三話", "ゼロから", "From scratch", "every screen below is a real run"),
    "tools": ("第四話", "路線図", "Toolkit", "the lines I ride"),
    "year": ("第五話", "夜景", "The year", "one lit window per contribution"),
}


def heading_alt(key: str) -> str:
    return f"{HEADINGS[key][2]}: {HEADINGS[key][3]}"


def heading(p: dict, key: str, phone=False) -> str:
    """The card before an episode. Power runs down a wire and the title comes on."""
    ep, kanji, title, sub = HEADINGS[key]
    if key == "year" and p["mode"] == "light":
        kanji = "街並"  # by day it is the town, not the lights at night
    w, h = (PW, 118) if phone else (W, 126)
    doc = Doc(w, h, p)
    doc.css = CALM
    t = Reel(doc, 9)
    ks, ts, ss = (43, 29, 16.5) if phone else (56, 36, 16)
    title = title.upper()
    kw = doc.tw(kanji, "mincho", 800, ks, 2)
    tw = max(doc.tw(title, "title", 700, ts, ts * .09), doc.tw(sub, "sans", 400, ss))
    gap = 26 if phone else 38
    if phone and kw + gap + tw > w - 28:
        ks *= (w - 28 - gap - tw) / kw
        kw = doc.tw(kanji, "mincho", 800, ks, 2)
    x = (w - kw - gap - tw) / 2
    base = 92 if phone else 100
    top = base - ks * .86
    cx = x + kw + gap / 2
    # the wire, and the light that comes down it
    b = [fade(doc, p["line2"], 0, 0, 0, top - 2, [(0, 0), (.5, 1), (1, 1)], (cx - .6, 0, 1.2, top - 2)), f'<path d="M{f(cx)},{f(top - 2)}V{f(base + 8)}" stroke="{p["line2"]}" stroke-width="1.2"/>']
    glow = halo(doc, p["hud"])
    b.append(f'<g class="{t.move([(0, 0, -14), (.55, 0, top + 6), (9, 0, top + 6)])}"><circle class="{t.seen([(0, .62)])}" cx="{f(cx)}" cy="0" r="11" fill="url(#{glow})"/></g>')
    b.append(f'<path class="{t.dash([(0, 100), (.5, 100), (.85, 0), (9, 0)])}" d="M{f(cx)},{f(top - 2)}V{f(base + 8)}" pathLength="100" stroke="{p["hud"]}" stroke-width="1.8" stroke-dasharray="100 100"/>')
    on = t.fade([(0, .28), (.62, .28), (.63, 1), (.70, .45), (.76, 1), (5.9, 1), (5.92, .62), (5.99, 1), (9, 1)], 1, "step-end")
    b.append(f'<g class="{on}">' + doc.text(x, base, kanji, "mincho", 800, ks, p["text"], ls=2) + doc.text(x + 2, top - (4 if phone else 6), ep, "gothic", 700, 13 if phone else 12.5, p["hud"], ls=2)
             + doc.text(x + kw + gap, base - (24 if phone else 28), title, "title", 700, ts, p["text"], ls=ts * .09) + doc.text(x + kw + gap + 1, base - 1, sub, "sans", 400, ss, p["dim"]) + "</g>")
    doc.add(*b)
    return doc.render(heading_alt(key))


# ---------------------------------------------------------------- how I work: one page of manga

STEPS = [
    ("Land", "Sit with the people who have the problem and watch the real work."),
    ("Find", "Pick out the one thing that costs them the most time."),
    ("Build", "Put a small working version in their hands, fast."),
    ("Stay", "Fix it, teach it and improve it until it runs without me."),
]
SHOTS = ["land", "find", "build", "stay"]


def work_alt() -> str:
    seen = ["He sits at the counter of a small pharmacy with the owner, one lamp between them.", "He holds the lamp up to a wall of dead switches. One small light is red.",
            "He works on the floor with a laptop, in front of an open cabinet full of cables.", "The shop is bright again. He stands outside a while longer, his lamp off."]
    return "How I work, in four steps, drawn as a page of manga. " + " ".join(f"{i + 1}, {t}: {s} {v}" for i, ((t, s), v) in enumerate(zip(STEPS, seen)))


def sound(doc: Doc, x, y, s, size, turn, fill, cls="") -> str:
    """A drawn sound, the way manga does it."""
    c = f' class="{cls}"' if cls else ""
    return f'<g{c}><g transform="translate({f(x)},{f(y)}) rotate({turn})">' + doc.text(0, 0, s, "noise", 400, size, fill, anchor="middle", ls=1, extra=f' paint-order="stroke" stroke="#05080e" stroke-width="{f(size * .16)}" stroke-linejoin="round"') + "</g></g>"


def _scene(doc: Doc, t: Reel, key: str, phone: bool, ox: float, oy: float, k: float) -> str:
    """The small movements in each of the four pictures."""
    m = json.loads((RENDER / "work.json").read_text())[key + ("-phone" if phone else "")]
    at = lambda q: (ox + q[0] * k, oy + q[1] * k, q[2] * k)
    out = []
    if key in ("land", "find", "build"):
        x, y, s = at(m["lamp"])
        out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(max(26, s * .75))}" fill="url(#{halo(doc, "#ffb25a")})"><animate attributeName="opacity" values=".55;.85;.62;.8;.55" dur="{2.3 + .3 * SHOTS.index(key):.1f}s" repeatCount="indefinite"/></circle>')
    if key == "land":
        out.append(sound(doc, *((ox + 58 * k, oy + 118 * k) if not phone else (ox + 52, oy + 40)), "シーン", 17, -8, "#9fb4c8"))
    if key == "find":
        x, y, s = at(m["red"])
        blink = t.fade([(0, .1), (.3, 1), (1.2, .1), (2, .1), (2.3, 1), (3.2, .1), (4, .1), (4.3, 1), (5.2, .1), (6, .1), (6.3, 1), (7.2, .1), (8, .1)], 1)
        out.append(f'<g class="{blink}"><circle cx="{f(x)}" cy="{f(y)}" r="{f(s * .42)}" fill="url(#{halo(doc, "#ff3a2a")})"/><circle cx="{f(x)}" cy="{f(y)}" r="1.9" fill="#ffe1da"/></g>')
        out.append(sound(doc, x - 4 * k, y - 26 * k, "ピッ", 16, 10, "#ff8272", t.seen([(.3, 1.1), (2.3, 3.1), (4.3, 5.1), (6.3, 7.1)], True)))
    if key == "build":
        x, y, s = at(m["screen"])
        out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(s * .62)}" fill="url(#{halo(doc, "#7fdcf0")})"><animate attributeName="opacity" values=".35;.6;.42;.7;.35" dur="1.9s" repeatCount="indefinite"/></circle>')
        out.append(sound(doc, x + 6 * k, y - s * .36, "カタカタ", 15, -7, "#a9ecf6", t.move([(i * .16, (i % 2) * .9, (i % 3) * .7) for i in range(51)], "step-end")))
        x, y, s = at(m["red"])
        out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(s * .3)}" fill="url(#{halo(doc, "#ff3a2a")})"><animate attributeName="opacity" values=".1;.9;.1" dur="2s" repeatCount="indefinite"/></circle>')
    if key == "stay":
        x, y, s = at(m["sign"])
        dark = t.fade([(0, .62), (.5, .62), (.52, 0), (.6, .5), (.68, 0), (8, 0)], 0, "step-end")  # the lights come back on
        out.append(f'<rect class="{dark}" x="{f(ox - 40)}" y="{f(oy)}" width="{f(600)}" height="{f(500)}" fill="#050a14"/>')
        out.append(sound(doc, x + (6 if not phone else 60) * k, y + s * (.92 if not phone else .55), "パッ", 19, -9, "#fff3cf", t.seen([(.52, 2.6)])))
    return "".join(out)


def work(p: dict, phone=False) -> str:
    dark = p["mode"] == "dark"
    line = "#04070c" if dark else "#ffffff"
    if phone:
        w, ih, row = PW, 200, 292
        h = row * 4 - 6
        doc = Doc(w, h, p)
        doc.css = CALM
        t, b = Reel(doc, 8), []
        for i, ((title, s), key) in enumerate(zip(STEPS, SHOTS)):
            y, tilt = i * row, (9 if i % 2 else -9)
            cid = doc.uid("c")
            top0, top1 = (0, 0) if i == 0 else (y + max(tilt, 0), y + max(-tilt, 0))
            doc.defs.append(f'<clipPath id="{cid}"><path d="M0,{top0}L{w},{top1}V{y + ih - 8 - max(tilt, 0)}L0,{y + ih - 8 - max(-tilt, 0)}Z"/></clipPath>')
            b.append(f'<g clip-path="url(#{cid})"><image href="{pic(f"work-{key}-phone")}" x="0" y="{y}" width="{w}" height="{ih}" preserveAspectRatio="xMidYMid slice"/>{_scene(doc, t, key, True, 0, y, 1)}</g>')
            b.append(doc.text(4, y + ih + 34, str(i + 1), "title", 700, 44, p["hud"]) + doc.text(38, y + ih + 23, title.upper(), "title", 700, 24, p["text"], ls=1.6))
            for j, l in enumerate(wrap(doc, s, "sans", 400, 17.4, w - 40, 2)):
                b.append(doc.text(38, y + ih + 47 + j * 22.5, l, "sans", 400, 17.4, p["dim"]))
        doc.add(*b)
        return doc.render("How I work")
    w, h, n, slant, gut = W, 452, 4, 17, 3.2
    doc = Doc(w, h, p)
    doc.css = CALM
    t = Reel(doc, 8)
    b = []
    pw = w / n
    for i, ((title, s), key) in enumerate(zip(STEPS, SHOTS)):
        a0, a1 = (0, 0) if i == 0 else (i * pw + slant + gut, i * pw - slant + gut)
        c0, c1 = (w, w) if i == n - 1 else ((i + 1) * pw + slant - gut, (i + 1) * pw - slant - gut)
        cid = doc.uid("c")
        doc.defs.append(f'<clipPath id="{cid}"><path d="M{f(a0)},0H{f(c0)}L{f(c1)},{h}H{f(a1)}Z"/></clipPath>')
        iw, ih = 280 * h / 400 * .92, h * .92
        mid = (min(a0, a1) + max(c0, c1)) / 2 + {"land": 0, "find": -4, "build": 2, "stay": 14}[key]
        ox = mid - iw / 2
        b.append(f'<g clip-path="url(#{cid})"><rect width="{w}" height="{h}" fill="#070b13"/><image href="{pic(f"work-{key}")}" x="{f(ox)}" y="0" width="{f(iw)}" height="{f(ih)}"/>{_scene(doc, t, key, False, ox, 0, ih / 400)}')
        b.append(fade(doc, "#05080f", 0, 236, 0, 330, [(0, 0), (.55, .74), (1, .95)], (a1 - 40, 236, 330, h - 236)))
        tx = (a1 if i else 0) + (18 if i else 20)
        b.append(doc.text(tx - 2, 347, str(i + 1), "title", 700, 50, "#ffb35c") + doc.text(tx + 7 + doc.tw(str(i + 1), "title", 700, 50), 345, title.upper(), "title", 700, 28, "#f4f9fc", ls=2))
        for j, l in enumerate(wrap(doc, s, "sans", 500, 14.6, pw - 38, 4)):
            b.append(doc.text(tx, 372 + j * 19.5, l, "sans", 500, 14.6, "#c6d3de"))
        b.append("</g>")
    cid = doc.clip(0, 0, w, h, 10)
    doc.add(f'<g clip-path="url(#{cid})">', *b, "</g>")
    return doc.render("How I work", " ".join(f"{i + 1}. {t_}: {s}" for i, (t_, s) in enumerate(STEPS)))


# ---------------------------------------------------------------- the apps: lights that are back on

def rain(doc: Doc, w, h, n: int, seed: int, op=.34, top=0) -> str:
    """Two curtains of rain. Each is one drawing that falls and starts again without a seam."""
    import random

    r = random.Random(seed)
    out = []
    for k, (ln, wd, sec, a) in enumerate(((26, .8, .62, .7), (15, .6, .95, .5))):
        d = "".join(f"M{f(x)},{f(y)}l{f(-ln * .16)},{ln}" for x, y in ((r.uniform(0, w + 20), r.uniform(-h, h)) for _ in range(n)))
        both = f'<path d="{d}"/><path d="{d}" transform="translate({f(h * .32)},{-2 * h})"/>'
        name = doc.uid("r")
        doc.css += f"@keyframes {name}{{to{{transform:translate({f(-h * .32)}px,{2 * h}px)}}}}.{name}{{animation:{name} {sec * 2:g}s steps({round(sec * 2 * 16)}) infinite}}"
        out.append(f'<g class="{name}" fill="none" stroke="#dbeaf6" stroke-opacity="{op * a:.2f}" stroke-width="{wd}" stroke-linecap="round">{both}</g>')
    return "".join(out)


def arrow(doc: Doc, x_end, y, label, col, size=14.5) -> str:
    aw = 15
    return (f'<path d="M{f(x_end - aw)},{f(y - size * 0.35)}h13m-5,-5l5,5l-5,5" fill="none" stroke="{col}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
            + doc.text(x_end - aw - 8, y, label, "sans", 600, size, col, anchor="end"))


def chips(doc: Doc, x, y, items, size=12.5) -> str:
    out = []
    for s, dot in items:
        if dot:
            out.append(f'<circle cx="{f(x + 4.5)}" cy="{f(y - size * 0.35)}" r="4.5" fill="{dot}"/>')
            x += 15
        out.append(doc.text(x, y, s, "sans", 500, size, doc.p["muted"]))
        x += doc.tw(s, "sans", 500, size) + 16
    return "".join(out)


def places() -> dict:
    return json.loads((RENDER / "apps.json").read_text())


# Strum shows a request as light on strings, and on the giant screen the strings really move.
# model colour, height of the string, how far it swings, how many waves, swings per loop, when its part is done
STRINGS = [("#ffb23e", 158.4, 19, 2, 24, 4.3), ("#2fdca4", 236, 12.5, 2, 28, 3.5), ("#ff6b5e", 313.4, 15.5, 4, 36, 5.2)]


def strings(phone: bool) -> str:
    """One request goes in, splits between the models, every part runs at its own speed, and one answer comes out."""
    m, dur = places()["Strum" + ("-phone" if phone else "")]["h"], 9
    beam, start, a, b, v0, c, d, end = 236, 366, 463, 754.5, 992, 1491, 1783, 1856
    thin = 1.1 if phone else 1.3

    def at(x, y) -> str:
        x, y = x * .8, y * .8  # the strings were measured on a larger picture of the same window
        w = m[2][0] * x + m[2][1] * y + m[2][2]
        return P(((m[0][0] * x + m[0][1] * y + m[0][2]) / w, (m[1][0] * x + m[1][1] * y + m[1][2]) / w))

    def light(path, col, t0, t1, size=9) -> str:
        """A short piece of light that runs along a path between two moments."""
        move = ramp("stroke-dashoffset", [0, t0, t1, dur], [size + 1, size + 1, -101, -101], dur)
        return "".join(f'<path d="{path}" pathLength="100" stroke="{k}" stroke-width="{f(wd)}" stroke-opacity="{op}" stroke-dasharray="{size} 300" stroke-dashoffset="{size + 1}">{move}</path>'
                       for k, wd, op in ((col, thin * 4.4, 0.32), ("#ffffff", thin * 1.35, 0.95)))

    out, ask, last = [], 1.5, max(s[5] for s in STRINGS)
    out.append(light(f"M{at(start, beam)}L{at(a, beam)}", "#ffffff", 1.1, ask, 60))
    for col, y, swing, waves_, beats, done in STRINGS:
        k = 0.467  # makes the bend the same as the one in the app
        lane = (f"M{at(a, beam)}C{at(a + k * (b - a), beam)} {at(b - k * (b - a), y)} {at(b, y)}L{at(c, y)}"
                f"C{at(c + k * (d - c), y)} {at(d - k * (d - c), beam)} {at(d, beam)}")
        enter, leave = (ask + (done - ask) * q for q in (0.38, 0.8))

        def wave(t: float, sign: int) -> str:
            busy = 0.0 if t < enter else min(1, (t - enter) / 0.3) if t < leave else math.exp(-(t - leave) * 1.5)
            h, w, x, pts = sign * swing * (0.16 + 0.84 * busy), (c - v0) / waves_, v0, [f"M{at(v0, y)}"]
            for i in range(waves_):
                g = 1.333 * h * (1 if i % 2 else -1)
                pts.append(f"C{at(x + 0.364 * w, y + g)} {at(x + 0.636 * w, y + g)} {at(x + w, y)}")
                x += w
            return "".join(pts)

        keys = [wave(dur * i / beats, 1 if i % 2 else -1) for i in range(beats + 1)]
        out.append(f'<path d="{keys[0]}" stroke="{col}" stroke-width="{f(thin)}" stroke-opacity="0.9"><animate attributeName="d" calcMode="spline" '
                   f'keySplines="{";".join([".37 0 .63 1"] * beats)}" values="{";".join(keys)}" dur="{dur}s" repeatCount="indefinite"/></path>')
        out.append(light(lane, col, ask, done))
    out.append(light(f"M{at(d, beam)}L{at(end, beam)}", "#ffffff", last - 0.15, last + 0.45, 60))
    return '<g class="film" fill="none" stroke-linecap="round">' + "".join(out) + "</g>"


def wheel(doc: Doc, phone: bool, day=False) -> str:
    """The map of a disk as a big wheel at the water, turning."""
    q = places()["SpaceGoat" + ("-phone" if phone else "")]
    x, y, r = q["x"], q["y"], q["r"]
    sec = 90
    legs = f"M{f(x)},{f(y)}L{f(x - r * .62)},{f(y + r * 1.13)}M{f(x)},{f(y)}L{f(x + r * .62)},{f(y + r * 1.13)}M{f(x - r * .34)},{f(y + r * .62)}H{f(x + r * .34)}"
    b = [f'<path d="{legs}" stroke="#26313d" stroke-width="{f(r * .05)}" fill="none" stroke-linecap="round"/><path d="{legs}" stroke="#5f7486" stroke-width="{f(r * .012)}" fill="none"/>']
    spokes = "".join(f"M{f(x)},{f(y)}L{f(x + r * 1.1 * math.cos(a))},{f(y + r * 1.1 * math.sin(a))}" for a in (2 * math.pi * k / 24 for k in range(24)))
    turn = f'<animateTransform attributeName="transform" type="rotate" from="0 {f(x)} {f(y)}" to="360 {f(x)} {f(y)}" dur="{sec}s" repeatCount="indefinite"/>'
    b.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r * 1.7)}" fill="url(#{halo(doc, "#46e0cf", ((0, .30), (.45, .16), (1, 0)) if not day else ((0, .16), (.45, .06), (1, 0)))})"/>')
    b.append(f'<g>{turn}<path d="{spokes}" stroke="#8fb4c4" stroke-opacity=".5" stroke-width=".7"/><circle cx="{f(x)}" cy="{f(y)}" r="{f(r * 1.10)}" fill="none" stroke="#bfe6f0" stroke-width="1.3" stroke-opacity=".85"/><circle cx="{f(x)}" cy="{f(y)}" r="{f(r * 1.04)}" fill="none" stroke="#bfe6f0" stroke-width=".7" stroke-opacity=".6"/>'
             f'<image href="{pic("wheel")}" x="{f(x - r)}" y="{f(y - r)}" width="{f(2 * r)}" height="{f(2 * r)}"/></g>')
    n = 12
    for k in range(n):  # cabins hang straight while the wheel turns
        a = 2 * math.pi * k / n
        cx, cy = x + r * 1.10 * math.cos(a), y + r * 1.10 * math.sin(a)
        s = r * .085
        col = ["#ffb35c", "#ff6f61", "#8fe3ea", "#f4f1e6"][k % 4]
        b.append(f'<g>{turn}<g><animateTransform attributeName="transform" type="rotate" from="0 {f(cx)} {f(cy)}" to="-360 {f(cx)} {f(cy)}" dur="{sec}s" repeatCount="indefinite"/>'
                 f'<rect x="{f(cx - s)}" y="{f(cy)}" width="{f(2 * s)}" height="{f(2 * s)}" rx="{f(s * .45)}" fill="{col}"/><rect x="{f(cx - s * .7)}" y="{f(cy + s * .35)}" width="{f(1.4 * s)}" height="{f(s * .7)}" rx="{f(s * .2)}" fill="#101a24" fill-opacity=".72"/></g></g>')
    b.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r * .06)}" fill="#dff3f7"/>')
    return "".join(b)


def app_wide(p: dict, a: dict, phone=False) -> str:
    """A flagship app, on a giant screen in the city."""
    w, h = (PW, 432) if phone else (W, 340)
    doc = Doc(w, h, p)
    doc.css = CALM
    name = a["name"]
    ih = 236 if phone else h
    if phone:  # the text on phones is larger, so the card is as tall as its text
        told = wrap(doc, a["text"], "sans", 400, 17.2, w - 44, 6)
        doc.h = h = round(ih + 66 + len(told) * 24 + 32)
    day = p["mode"] == "light"
    b = [f'<rect width="{w}" height="{h}" fill="{p["panel"]}"/><g clip-path="url(#{doc.clip(0, 0, w, ih)})"><image href="{pic(("day-" if day else "app-") + name + ("-phone" if phone else ""))}" width="{w}" height="{ih}" preserveAspectRatio="none"/>']
    if name == "Strum":
        b += [strings(phone), rain(doc, w, ih, 34 if phone else 60, 4)]
    if name == "SpaceGoat":
        b.append(wheel(doc, phone, day))
    b.append("</g>")
    if phone:
        b.append(fade(doc, p["panel"], 0, ih - 40, 0, ih, [(0, 0), (1, 1)], (0, ih - 40, w, 41)))
        b.append(doc.text(22, ih + 34, name, "title", 700, 33, p["text"], ls=.6))
        for i, l in enumerate(told):
            b.append(doc.text(22, ih + 64 + i * 24, l, "sans", 400, 17.2, p["dim"]))
        b.append(chips(doc, 22, h - 22, [(a["kind"], None), (a["lang"], lang_color(a["lang"], p))], 15.6))
        b.append(arrow(doc, w - 22, h - 22, a["version"] or "Open", p["hud"], 16.6))
    else:
        ink, sub, words_, veil = (p["text"], p["hud"], "#23303e", [(0, .97), (.60, .90), (1, 0)]) if day else ("#f6fafc", "#ffc27a", "#dde7ee", [(0, .93), (.62, .80), (1, 0)])
        b.append(fade(doc, "#f7fafc" if day else "#04070d", 0, 0, 452, 0, veil, (0, 0, 452, h)))
        b.append(doc.text(36, 82, name, "title", 700, 50, ink, ls=.8))
        b.append(doc.text(37, 110, f"{a['kind']}  ·  {a['lang']}" + (f"  ·  {a['version']}" if a["version"] else ""), "sans", 500, 14.5, sub))
        for i, l in enumerate(wrap(doc, a["text"], "sans", 500, 15.5, 286, 7)):
            b.append(doc.text(37, 144 + i * 23, l, "sans", 500, 15.5, words_))
        b.append(arrow(doc, 37 + doc.tw("Get it", "sans", 600, 15) + 23, h - 28, "Get it", sub, 15))
    b.append(edge(w, h) if p["mode"] == "dark" else edge(w, h, col="#1a2a3a", op=.16))
    cid = doc.clip(0, 0, w, h, 10)
    doc.add(f'<g clip-path="url(#{cid})">', *b, "</g>")
    return doc.render(f"{name}: {a['kind']}", a["text"])


def _train(doc: Doc, w, ih, day=False) -> str:
    """The window of a night train: the city slides past, drops crawl over the glass, coffee steams."""
    import random

    out = []
    for i, (y, h, sec, op) in enumerate(((-6, 190 * .98, 26, 1), (52, 128, 8.5, 1))):
        wd = h * 1500 / (230 if i == 0 else 240)
        name = doc.uid("t")
        doc.css += f"@keyframes {name}{{to{{transform:translateX({-wd:.1f}px)}}}}.{name}{{animation:{name} {sec}s linear infinite}}"
        one = f'<image id="{name}i" href="{pic(f"{'day-' if day else ''}passing{i}")}" y="{f(y)}" width="{f(wd + .4)}" height="{f(h)}" preserveAspectRatio="none"/>'
        out.append(f'<g class="{name}">{one}<use href="#{name}i" x="{f(wd)}"/></g>')
    out.append(f'<rect width="{w}" height="{ih}" fill="{"#eef4f8" if day else "#0a1626"}" opacity=".16"/>')
    r = random.Random(7)
    drops = []
    for i in range(46):
        x, y, s = r.uniform(0, w), r.uniform(0, ih - 26), r.uniform(.6, 2.1)
        drops.append(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(s)}" ry="{f(s * 1.12)}" fill="#d6e8f2" fill-opacity="{r.uniform(.16, .42):.2f}"/>')
    out.append("".join(drops))
    for i in range(9):  # the ones that run, blown back by the speed
        x, y, dx, dy, sec = r.uniform(40, w + 60), r.uniform(-10, ih * .5), r.uniform(-190, -110), r.uniform(40, 86), r.uniform(1.6, 3.4)
        name = doc.uid("d")
        doc.css += f"@keyframes {name}{{0%{{transform:translate(0,0)}}{r.randint(28, 46)}%{{transform:translate({dx * .32:.0f}px,{dy * .3:.0f}px)}}{r.randint(55, 66)}%{{transform:translate({dx * .38:.0f}px,{dy * .4:.0f}px)}}100%{{transform:translate({dx:.0f}px,{dy:.0f}px)}}}}.{name}{{animation:{name} {sec:.1f}s {-r.uniform(0, 3):.1f}s linear infinite}}"
        out.append(f'<g class="{name}"><path d="M{f(x)},{f(y)}l{f(-dx * .13)},{f(-dy * .13)}" stroke="#dcecf5" stroke-opacity=".28" stroke-width="1" stroke-linecap="round"/><circle cx="{f(x)}" cy="{f(y)}" r="1.7" fill="#e8f4fa" fill-opacity=".62"/></g>')
    out.append(f'<image href="{pic(("day-" if day else "app-") + "SpaceGoat-Mobile")}" width="{w}" height="{ih}"/>')
    # a paper cup
    cx, base = 118, 196
    g1 = doc.uid("g")
    doc.defs.append(f'<linearGradient id="{g1}" x1="0" x2="1"><stop offset="0" stop-color="#6d6a66"/><stop offset=".35" stop-color="#c9c1b3"/><stop offset=".62" stop-color="#8f887e"/><stop offset="1" stop-color="#2f3238"/></linearGradient>')
    g2 = doc.uid("g")
    doc.defs.append(f'<linearGradient id="{g2}" x1="0" x2="1"><stop offset="0" stop-color="#4a2a1a"/><stop offset=".35" stop-color="#94572f"/><stop offset=".65" stop-color="#5f361f"/><stop offset="1" stop-color="#20140f"/></linearGradient>')
    out.append(f'<ellipse cx="{cx + 6}" cy="{base}" rx="34" ry="4.4" fill="#04070c" fill-opacity=".6"/><path d="M{cx - 22},{base - 62}H{cx + 22}L{cx + 16.5},{base}Q{cx},{base + 4} {cx - 16.5},{base}Z" fill="url(#{g1})"/>'
               f'<path d="M{cx - 20.4},{base - 45}Q{cx},{base - 41} {cx + 20.4},{base - 45}L{cx + 18},{base - 17}Q{cx},{base - 13} {cx - 18},{base - 17}Z" fill="url(#{g2})"/><rect x="{cx - 24}" y="{base - 68}" width="48" height="7" rx="3" fill="#20262d"/><rect x="{cx - 20}" y="{base - 73}" width="40" height="6" rx="2.6" fill="#2b323a"/><path d="M{cx - 22},{base - 66.5}h20" stroke="#8fa2b0" stroke-opacity=".6" stroke-width="1"/>')
    for i, dx in enumerate((-6, 3, 9)):
        a = f"M{cx + dx},{base - 76}c{-6 if i % 2 else 6},-9 {8 if i % 2 else -8},-15 {2 if i % 2 else -2},-26"
        c = f"M{cx + dx},{base - 76}c{6 if i % 2 else -6},-9 {-8 if i % 2 else 8},-15 {-1 if i % 2 else 3},-29"
        out.append(f'<path d="{a}" fill="none" stroke="#e6eef4" stroke-width="{2.6 - i * .5}" stroke-linecap="round" opacity=".16"><animate attributeName="d" values="{a};{c};{a}" dur="{3.4 + i * .7:.1f}s" repeatCount="indefinite"/><animate attributeName="opacity" values=".05;.24;.05" dur="{3.4 + i * .7:.1f}s" repeatCount="indefinite"/></path>')
    return "".join(out)


def small(doc: Doc, b: list, p: dict, ih: float, name: str, text: str, top: float) -> tuple[list, float, float, float]:
    """A card for phones: the same picture, a narrower card, larger words."""
    k = 340 / 408
    told = wrap(doc, text, "sans", 400, 15.4, 340 - 40, 4)
    y = ih * k + top
    doc.w, doc.h = 340, round(y + 25 + (len(told) - 1) * 21 + 50)
    b = [f'<rect width="340" height="{doc.h}" fill="{p["panel"]}"/><g transform="scale({k:.5f})">', *b, "</g>", doc.text(20, y, name, "title", 700, 26, p["text"], ls=.4)]
    b += [doc.text(20, y + 25 + i * 21, l, "sans", 400, 15.4, p["dim"]) for i, l in enumerate(told)]
    return b, 340, doc.h, y


def app_card(p: dict, a: dict, phone=False) -> str:
    w, ih, h = 408, 214, 344
    doc = Doc(w, h, p)
    doc.css = CALM
    name = a["name"]
    day = p["mode"] == "light"
    b = [f'<rect width="{w}" height="{h}" fill="{p["panel"]}"/><g clip-path="url(#{doc.clip(0, 0, w, ih)})">']
    if name == "SpaceGoat-Mobile":
        b.append(_train(doc, w, ih, day))
    else:
        b.append(f'<image href="{pic("app-" + name)}" width="{w}" height="{ih}"/>')
    if name == "Gobble":  # the cat listens to the machine
        x, y, k = places()["Gobble"]["tail"]
        a1 = f"M{f(x)},{f(y)}c{f(.16 * k)},{f(.03 * k)} {f(.25 * k)},{f(-.02 * k)} {f(.21 * k)},{f(-.13 * k)}"
        a2 = f"M{f(x)},{f(y)}c{f(.16 * k)},{f(.04 * k)} {f(.29 * k)},{f(.02 * k)} {f(.30 * k)},{f(-.08 * k)}"
        b.append(f'<path d="{a1}" fill="none" stroke="#07080d" stroke-width="{f(.05 * k)}" stroke-linecap="round"><animate attributeName="d" values="{a1};{a1};{a2};{a1};{a2};{a1}" keyTimes="0;.5;.6;.7;.8;1" dur="5s" repeatCount="indefinite"/></path>')
        b.append(f'<circle cx="204" cy="152" r="60" fill="url(#{halo(doc, "#ff9a4a", ((0, .30), (.5, .10), (1, 0)))})"><animate attributeName="opacity" values="1;.5;.9;.6;1" keyTimes="0;.12;.2;.6;1" dur="4.2s" repeatCount="indefinite"/></circle>')
    if name == "RigTune":
        for cx, cy, r, col, d in ((68, 124, 34, "#8a6bff", 4.6), (92, 132, 26, "#46d9ee", 3.4)):
            b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{halo(doc, col, ((0, .55), (.5, .16), (1, 0)))})"><animate attributeName="opacity" values=".35;1;.35" dur="{d}s" repeatCount="indefinite"/></circle>')
    if name == "OptiToggle":
        import random

        r = random.Random(2)
        for x, y in r.sample(places()["OptiToggle"]["leds"], 9):
            b.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="7" fill="url(#{halo(doc, r.choice(["#5ff0c0", "#ffc46a", "#8fe9ff"]))})"><animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.06;.4;.46;1" dur="{r.uniform(2.2, 5):.1f}s" begin="{-r.uniform(0, 4):.1f}s" repeatCount="indefinite"/></circle>')
    deep = 14 if name == "SpaceGoat-Mobile" else 30
    b.append("</g>" + fade(doc, p["panel"], 0, ih - deep, 0, ih, [(0, 0), (1, 1)], (0, ih - deep, w, deep + 1)))
    foot = [(a["kind"], None), (a["lang"], lang_color(a["lang"], p))]
    if phone:
        b, w, h, y = small(doc, b, p, ih, name, a["text"], 30)
        b += [chips(doc, 20, h - 18, foot, 14), arrow(doc, w - 20, h - 18, a["version"] or "Open", p["hud"], 14.6)]
    else:
        b.append(doc.text(22, ih + 28, name, "title", 700, 27, p["text"], ls=.4))
        for i, l in enumerate(wrap(doc, a["text"], "sans", 400, 14.6, w - 44, 3)):
            b.append(doc.text(22, ih + 53 + i * 20, l, "sans", 400, 14.6, p["dim"]))
        b += [chips(doc, 22, h - 18, foot, 13), arrow(doc, w - 22, h - 18, a["version"] or "Open", p["hud"], 13.5)]
    b.append(edge(w, h) if p["mode"] == "dark" else edge(w, h, col="#1a2a3a", op=.16))
    cid = doc.clip(0, 0, w, h, 10)
    doc.add(f'<g clip-path="url(#{cid})">', *b, "</g>")
    return doc.render(f"{name}: {a['kind']}", a["text"])


# ---------------------------------------------------------------- from scratch: a wall of monitors

def project_card(p: dict, name: str, text: str, lang: str, pushed: str | None, phone=False) -> str:
    w, ih, h = 408, demos.H, 322
    doc = Doc(w, h, p)
    dark = p["mode"] == "dark"
    b = [f'<rect width="{w}" height="{h}" fill="{p["panel"]}"/><rect width="{w}" height="{ih}" fill="{p["inset"]}"/>']
    # the glass of the monitor: a soft light in the middle, fine lines, a band that rolls down now and then
    gid = doc.uid("g")
    doc.defs.append(f'<radialGradient id="{gid}" cx=".5" cy=".42" r=".75"><stop offset="0" stop-color="{"#17324a" if dark else "#ffffff"}" stop-opacity="{.62 if dark else .8}"/><stop offset="1" stop-color="{"#070b11" if dark else "#dfe7ee"}" stop-opacity="0"/></radialGradient>')
    b.append(f'<rect width="{w}" height="{ih}" fill="url(#{gid})"/>')
    b += demos.WINDOWS[name](doc)
    pid = doc.uid("p")
    doc.defs.append(f'<pattern id="{pid}" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="{"#000" if dark else "#16324a"}" fill-opacity="{.26 if dark else .035}"/></pattern>')
    b.append(f'<rect width="{w}" height="{ih}" fill="url(#{pid})"/>')
    doc.css += f"@keyframes roll{{0%{{transform:translateY(-60px)}}55%,100%{{transform:translateY({ih}px)}}}}.roll{{transform:translateY(-60px);animation:roll 7s steps(64) infinite}}@media (prefers-reduced-motion:reduce){{.roll{{animation:none}}}}"
    b.append(f'<g class="roll">' + fade(doc, "#9fd6ea" if dark else "#0a6f78", 0, 0, 0, 56, [(0, 0), (.85, .055), (1, 0)], (0, 0, w, 56)) + "</g>")
    b.append(f'<path d="M0,{ih + 0.5}H{w}" stroke="{p["line"]}"/>')
    when = ""
    if pushed:
        try:
            d = dt.date.fromisoformat(pushed[:10])
            when = f"Updated {MONTHS[d.month - 1]} {d.year}"
        except ValueError:
            pass
    foot = [(lang, lang_color(lang, p))] + ([(when, None)] if when else [])
    if phone:
        b, w, h, y = small(doc, b, p, ih, name, text, 34)
        b += [chips(doc, 20, h - 18, foot, 14), arrow(doc, w - 20, h - 18, "Code", p["hud"], 14.6)]
    else:
        b.append(doc.text(22, ih + 35, name, "title", 700, 25, p["text"], ls=.4))
        for i, l in enumerate(wrap(doc, text, "sans", 400, 14.6, w - 44, 2)):
            b.append(doc.text(22, ih + 60 + i * 20, l, "sans", 400, 14.6, p["dim"]))
        b += [chips(doc, 22, h - 18, foot, 13), arrow(doc, w - 22, h - 18, "Read the code", p["hud"], 13.5)]
    b.append(edge(w, h) if dark else edge(w, h, col="#1a2a3a", op=.16))
    doc.add(f'<g clip-path="url(#{doc.clip(0, 0, w, h, 10)})">', *b, "</g>")
    return doc.render(name, text)


# ---------------------------------------------------------------- toolkit: the map of the lines

LINES = {
    "L": ("Languages", ["Python", "JavaScript", "TypeScript", "C#", "Kotlin", "Rust", "Go"]),
    "B": ("What I build", ["Machine learning", "Automation", "Android apps", "Windows apps"]),
    "R": ("Where it runs", ["GitHub", "Git", "Linux", "AWS"]),
}
NOTES = {"Machine learning": "NumPy", "Automation": "GitHub Actions", "Android apps": "Jetpack Compose", "Windows apps": "Wails, WPF", "AWS": "as a certified architect", "C#": "and .NET"}


def tools_alt() -> str:
    return ("My toolkit, drawn as a map of train lines. " + " ".join(f"{n} line: {', '.join(k + (' (' + NOTES[k] + ')' if k in NOTES else '') for k in v)}." for n, v in LINES.values())
            + " You change trains where they meet: Python for machine learning, Kotlin for Android, C# for Windows, GitHub for automation.")


def tools(p: dict, phone=False) -> str:
    dark = p["mode"] == "dark"
    L, B, R = ("#ffb35c", "#5fd6dc", "#ff6f61") if dark else ("#d9780f", "#0a8590", "#d23c2c")
    w, h = (PW, 726) if phone else (W, 440)
    doc = Doc(w, h, p)
    doc.css = CALM
    b = [f'<rect width="{w}" height="{h}" rx="10" fill="{p["panel"]}"/>']
    pid = doc.uid("p")
    doc.defs.append(f'<pattern id="{pid}" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r="1" fill="{p["line2"]}" fill-opacity=".34"/></pattern>')
    b.append(f'<rect width="{w}" height="{h}" rx="10" fill="url(#{pid})"/>')
    r = 46
    if phone:
        x0, x1, y0, y1, mid = 44, 356, 186, 398, 292
        hub, d = (196, mid), 160
        S = {"Python": (x0, mid), "Go": (116, y0), "Rust": (209, y0), "Kotlin": (302, y0), "C#": (302, y1), "TypeScript": (218, y1), "JavaScript": (106, y1),
             "Automation": hub, "GitHub": hub, "Git": (d, 512), "Linux": (d, 580), "AWS": (d, 648)}
        rl = f"M{hub[0] + 14},{mid}V{mid + 34}Q{hub[0] + 14},{mid + 44} {hub[0] + 5},{mid + 51}L{d + 9},{mid + 74}Q{d},{mid + 81} {d},{mid + 92}V648"
        lab = {"Go": (0, -25, "middle"), "Rust": (0, -25, "middle"), "Kotlin": (0, -41, "middle"), "C#": (0, 34, "middle"), "TypeScript": (0, 34, "middle"), "JavaScript": (0, 34, "middle"), "Git": (26, 5, "start"), "Linux": (26, 5, "start"), "AWS": (26, 5, "start")}
    else:
        x0, x1, y0, y1, mid = 74, 530, 128, 344, 236
        hub = (300, mid)
        S = {"Python": (x0, mid), "Go": (174, y0), "Rust": (290, y0), "Kotlin": (440, y0), "C#": (440, y1), "TypeScript": (290, y1), "JavaScript": (174, y1),
             "Automation": hub, "GitHub": hub, "Git": (616, mid), "Linux": (708, mid), "AWS": (800, mid)}
        rl = f"M{hub[0]},{mid}H800"
        lab = {"Go": (0, -27, "middle"), "Rust": (0, -27, "middle"), "Kotlin": (0, -44, "middle"), "C#": (0, 35, "middle"), "TypeScript": (0, 35, "middle"), "JavaScript": (0, 35, "middle"), "Git": (0, -27, "middle"), "Linux": (0, -27, "middle"), "AWS": (0, -27, "middle")}
    # the building line opens like a fan at the middle station
    q, hv = hub[0], (y1 - y0) / 2
    bmain, bside = (f"M{x0},{mid}H{q - 14}Q{q},{mid} {q + 9},{f(mid - sg * 10)}L{f(q + hv - 12)},{f(mid - sg * (hv - 11))}Q{f(q + hv)},{f(mid - sg * hv)} {f(q + hv + 14)},{f(mid - sg * hv)}H{S['Kotlin'][0]}" for sg in (1, -1))
    loop = f"M{x0},{mid}V{y0 + r}Q{x0},{y0} {x0 + r},{y0}H{x1 - r}Q{x1},{y0} {x1},{y0 + r}V{y1 - r}Q{x1},{y1} {x1 - r},{y1}H{x0 + r}Q{x0},{y1} {x0},{y1 - r}Z"
    thick = 7
    # where a line passes under another one, a gap shows it
    for path, c in ((loop, L), (bmain, B), (bside, B), (rl, R)):
        b.append(f'<path d="{path}" fill="none" stroke="{p["panel"]}" stroke-width="{thick + 6}"/><path d="{path}" fill="none" stroke="{c}" stroke-width="{thick}" stroke-linecap="round" stroke-linejoin="round"/>')
    # trains: they slow down, stop at every station, and go on
    qa = r * math.pi / 2 * .93
    legs = [(x0, mid), S["Go"], S["Rust"], S["Kotlin"], S["C#"], S["TypeScript"], S["JavaScript"]]

    def along() -> tuple[list[float], float]:
        c = _corner(r)
        up = (mid - y0 - r)
        top = x1 - x0 - 2 * r
        side = y1 - y0 - 2 * r
        total = up + c + top + c + side + c + top + c + (y1 - r - mid)
        s0 = 0
        go = up + c + S["Go"][0] - x0 - r
        ru = go + S["Rust"][0] - S["Go"][0]
        ko = ru + S["Kotlin"][0] - S["Rust"][0]
        cs = up + c + top + c + side + c + (x1 - r - S["C#"][0])
        ts = cs + S["C#"][0] - S["TypeScript"][0]
        js = ts + S["TypeScript"][0] - S["JavaScript"][0]
        return [s0, go, ru, ko, cs, ts, js, total], total
    stops, total = along()
    order = ["Python", "Go", "Rust", "Kotlin", "C#", "TypeScript", "JavaScript"]
    stay, sec, times, pts, now = 1.5, 0.0, [], [], 0.0
    for k in range(7):  # arrive, wait, leave
        times += [now, now + stay]
        pts += [stops[k] / total] * 2
        now += stay + 1.1 + (stops[k + 1] - stops[k]) / 150
    sec = now
    times.append(sec); pts.append(1.0)

    def train(path, col, keyp, keyt, dur, big=True) -> str:
        ln, th = (25, 10.5) if big else (20, 9.5)
        kt, kp = ";".join(f"{t / dur:.4f}" for t in keyt), ";".join(f"{q:.4f}" for q in keyp)
        spl = ";".join(".45 0 .55 1" for _ in keyt[1:])
        return (f'<g class="film"><g><animateMotion path="{path}" rotate="auto" dur="{dur:.2f}s" repeatCount="indefinite" calcMode="spline" keyPoints="{kp}" keyTimes="{kt}" keySplines="{spl}"/>'
                f'<rect x="{-ln / 2}" y="{-th / 2}" width="{ln}" height="{th}" rx="3.6" fill="#f7fafc" stroke="#0a0f17" stroke-width="1.6"/><path d="M{-ln / 2 + 3.6},0H{ln / 2 - 3.6}" stroke="{col}" stroke-width="3"/><path d="M{ln / 2 - 1.6},-2.6V2.6" stroke="#ffe6a8" stroke-width="1.6" stroke-linecap="round"/></g></g>')
    # stations
    num = {}
    for code, (_, names) in LINES.items():
        for k, n in enumerate(names):
            num[n] = f"{code}{k + 1}"
    joint = {"Python": ("Machine learning", B), "Kotlin": ("Android apps", B), "C#": ("Windows apps", B), "Automation": ("GitHub", R)}
    ring = lambda x, y, c, t, rad=13: (f'<circle cx="{f(x)}" cy="{f(y)}" r="{rad}" fill="{p["panel"] if dark else "#ffffff"}" stroke="{c}" stroke-width="3.6"/>' + doc.text(x, y + 4, t, "title", 700, 11.5, p["text"], anchor="middle"))
    st, words = [], []
    for n, (x, y) in S.items():
        if n in ("GitHub",):
            continue
        c = L if n in LINES["L"][1] else B if n in LINES["B"][1] else R
        if n in joint:  # two lines meet: two rings in one white frame
            o, oc = joint[n]
            flat = n == "Automation"
            dx, dy = (15, 0) if (flat or (not flat and n != "Python")) else (0, 15)
            if n == "Python":
                dx, dy = 0, 15
            st.append(f'<rect x="{f(x - dx - 18.5)}" y="{f(y - dy - 18.5)}" width="{f(2 * dx + 37)}" height="{f(2 * dy + 37)}" rx="18.5" fill="{"#e9f0f5" if dark else "#22303d"}"/><rect x="{f(x - dx - 16.5)}" y="{f(y - dy - 16.5)}" width="{f(2 * dx + 33)}" height="{f(2 * dy + 33)}" rx="16.5" fill="{p["panel"]}"/>')
            st.append(ring(x - dx, y - dy, c, num[n]) + ring(x + dx, y + dy, oc, num[o]))
        else:
            st.append(ring(x, y, c, num[n]))
    big, small_ = (16.4, 13.8) if phone else (16, 13)
    bold = lambda x, y, s, a="middle", col=None: doc.text(x, y, s, "sans", 600, big, col or p["text"], anchor=a)
    note = lambda x, y, s, a="middle": doc.text(x, y, s, "sans", 400, small_, p["dim"], anchor=a)
    for n, (dx, dy, a) in lab.items():
        x, y = S[n]
        extra = {"Kotlin": "Android apps", "C#": "Windows apps"}.get(n)
        if extra and dy < 0:
            words += [bold(x, y + dy, f"{n} · {extra}" if not phone else n, a), note(x, y + dy + 16, NOTES[extra] if not phone else extra, a)]
        elif extra:
            words += [bold(x, y + dy + 2, f"{n} · {extra}" if not phone else n, a), note(x, y + dy + 20, NOTES[extra] if not phone else extra, a)]
        elif n == "AWS":
            words.append(bold(x + dx, y + dy, n, a))
            words.append(note(x + dx, y + dy + 20, NOTES[n], a) if phone else "".join(note(x, y + 33 + i * 17, l, a) for i, l in enumerate(("as a certified", "architect"))))
        else:
            words.append(bold(x + dx, y + dy, n, a))
    if phone:
        words += [bold(x0 + 28, mid - 28, "Python", "start"), note(x0 + 28, mid + 34, "Machine", "start"), note(x0 + 28, mid + 50, "learning", "start"), bold(hub[0] + 52, mid + 1, "Automation", "start"), note(hub[0] + 52, mid + 18, "GitHub Actions", "start")]
    else:
        words += [bold(x0 + 32, mid - 20, "Python", "start"), note(x0 + 32, mid + 27, "Machine learning", "start"), note(x0 + 32, mid + 44, "NumPy", "start"), bold(hub[0] - 52, mid - 48, "Automation · GitHub"), note(hub[0] - 52, mid - 30, "GitHub Actions")]
    b.append(train(loop, L, pts, times, sec))
    b.append(train(bmain, B, [0, 0, .62, .62, 1, 1, .62, .62, 0], [0, 1.6, 4.4, 5.9, 8.6, 10.4, 13.1, 14.6, 17.4], 17.4, False))
    b.append(train(rl, R, [0, 0, 1, 1, 0], [0, 1.4, 7, 8.6, 14.2], 14.2, False))
    b += st + words
    # the light board: which station the train is at
    bx, by, bw, bh = (24, 24, w - 48, 78) if phone else (572, 40, 272, 84)
    b.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" fill="#06080c" stroke="{"#2b3a4b" if dark else "#7f93a5"}" stroke-width="1.4"/>')
    t = Reel(doc, sec)
    amber, green = "#ffb03a", "#7be58f"
    b.append(doc.text(bx + 16, by + 26, "次は", "dot", 400, 16, green) + doc.text(bx + 56, by + 26, "Next stop", "dot", 400, 16, green))
    for k, n in enumerate(order):
        a, c = times[2 * k - 1] if k else -1, times[2 * k + 1]
        spans = [(0, c), (times[13], sec)] if k == 0 else [(a, c)]
        b.append(f'<g class="{t.seen(spans, k == 0)}">' + doc.text(bx + 16, by + 60, n, "dot", 400, 30, amber) + doc.text(bx + bw - 16, by + 26, num[n], "dot", 400, 16, green, anchor="end") + "</g>")
    # what the colours mean
    if phone:
        yy = 703
        xx = 24
        for code, c in (("L", L), ("B", B), ("R", R)):
            b.append(f'<circle cx="{xx + 6}" cy="{yy - 5}" r="6" fill="{c}"/>' + doc.text(xx + 18, yy, LINES[code][0], "sans", 500, 13.5, p["dim"]))
            xx += 18 + doc.tw(LINES[code][0], "sans", 500, 13.5) + 18
    else:
        for k, (code, c) in enumerate((("L", L), ("B", B), ("R", R))):
            yy = 340 + k * 27
            b.append(f'<path d="M576,{yy - 5}h30" stroke="{c}" stroke-width="7" stroke-linecap="round"/>' + doc.text(620, yy, LINES[code][0], "sans", 500, 15, p["dim"]))
    b.append(edge(w, h) if dark else edge(w, h, col="#1a2a3a", op=.16))
    doc.add(*b)
    return doc.render("Toolkit", tools_alt())


def _corner(r: float) -> float:
    """Length of a rounded corner drawn with one Q curve."""
    n, s, last = 40, 0.0, (0.0, r)
    for i in range(1, n + 1):
        t = i / n
        q = (r * t * t, r * (1 - t) ** 2)
        s += math.dist(q, last)
        last = q
    return s


# ---------------------------------------------------------------- the year: a skyline

def year_alt() -> str:
    return ("The last 12 months as a city. Every week is a building, and every lit window is one of my contributions. "
            "The quiet months are dark and the busy ones are bright. The picture is redrawn every day; the numbers are in the plain text version below.")


def year(p: dict, st: dict, phone=False) -> str:
    """days: [(date, count)]. One building for each week, one column for each day, one lit window for each contribution."""
    import random

    days = st["days"]
    w, h = (PW, 480) if phone else (W, 430)
    ground = 372 if phone else 330
    doc = Doc(w, h, p)
    day = p["mode"] == "light"
    c_ = dict(sky=("#a4c5dd", "#c9dde9", "#eee6da", "#dfe7ec"), far="#b3c5d3", body="#3f566d", line="#5f7a94", off="#54708a", warm="#ffdc94", cool="#e9fbff", water="#b7cbd8", bank="#7f97ab", deep="#dfe8ee", ink=p["text"], sub="#2c3a48", hot=p["hud"], soft=p["dim"], label="#141f2b", on="#ffffff", crane="#c4600c", glow=.0) if day else \
        dict(sky=("#050913", "#0a1a30", "#13324a", "#0a1626"), far="#0d1c2e", body="#0b1422", line="#22364c", off="#1a2b3f", warm="#ffc877", cool="#bdeff4", water="#071120", bank="#35506a", deep="#060d18", ink="#f6fafc", sub="#e3ecf3", hot="#ffc27a", soft="#c3d1dc", label="#f6fafc", on="#0a111b", crane="#ffb35c", glow=1.0)
    doc.css = CALM
    T = 18.0
    t = Reel(doc, T)
    rnd = random.Random(20)
    # weeks run from Monday to Sunday
    weeks: list[list[tuple[int, int, str]]] = []
    for d, n in days:
        wd = dt.date.fromisoformat(d).weekday()
        if not weeks or wd == 0:
            weeks.append([])
        weeks[-1].append((wd, n, d))
    if phone:
        weeks = weeks[-30:]
    pad, nw = (12, len(weeks)) if phone else (26, len(weeks))
    pitch = (w - 2 * pad) / nw
    cw = (pitch - 1.6) / 7  # width of one day
    ww, wh, fl = cw * .70, max(1.5, cw * 1.0), max(2.5, cw * 1.62)  # window, and height of a floor
    top_n = max(n for _, n in days) or 1
    room = ground - (190 if phone else 96)
    if (top_n + 3) * fl > room:
        fl = room / (top_n + 3)
        wh = fl * .62
    b = []
    sky = doc.uid("g")
    doc.defs.append(f'<linearGradient id="{sky}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c_["sky"][0]}"/><stop offset=".55" stop-color="{c_["sky"][1]}"/><stop offset=".78" stop-color="{c_["sky"][2]}"/><stop offset="1" stop-color="{c_["sky"][3]}"/></linearGradient>')
    b.append(f'<rect width="{w}" height="{h}" fill="url(#{sky})"/>')
    # where it is dark on the ground, the stars come out
    busy = [sum(n for _, n, _ in q) for q in weeks]
    mx = max(busy) or 1
    light = [sum(busy[j] * math.exp(-((j - i) / 3.2) ** 2) for j in range(nw)) / mx for i in range(nw)]
    stars_ = []
    for _ in range(0 if day else 170 if not phone else 90):
        x, y = rnd.uniform(0, w), rnd.uniform(4, ground - 120)
        l = light[min(nw - 1, max(0, int((x - pad) / pitch)))]
        a = (rnd.uniform(.2, .95)) * max(0, 1 - l * 1.1) * (1 - .5 * y / ground)
        if a > .08 and not (x < (250 if phone else 300) and 18 < y < (190 if phone else 218)):  # none behind the words
            stars_.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.choice([.6, .6, .8, 1.1]))}" fill-opacity="{a:.2f}"/>')
    b.append('<g fill="#e4efff">' + "".join(stars_) + "</g>")
    peak_i = max(range(nw), key=lambda i: light[i])
    gx = pad + (peak_i + .5) * pitch
    if day:  # morning clouds
        for cx, cy, s_ in ((w * .60, 60, 1.0), (w * .47, 128, .5), (w * .93, 40, .72)) if not phone else ((w * .74, 44, .7), (w * .93, 104, .42)):
            b.append(f'<g fill="#ffffff" fill-opacity=".62"><animateTransform attributeName="transform" type="translate" values="{f(cx - 14)} {f(cy)};{f(cx + 14)} {f(cy)};{f(cx - 14)} {f(cy)}" dur="60s" repeatCount="indefinite"/><path transform="scale({s_})" d="M-70,14a13,13 0 0 1 4,-25a22,22 0 0 1 38,-11a30,30 0 0 1 52,4a18,18 0 0 1 28,12a11,11 0 0 1 4,20z"/></g>')
    else:
        b.append(f'<ellipse cx="{f(gx)}" cy="{ground}" rx="{f(w * .36)}" ry="{f(ground * .74)}" fill="url(#{halo(doc, "#ff9d5a", ((0, .46), (.35, .22), (.7, .06), (1, 0)))})"/><ellipse cx="{f(gx)}" cy="{ground}" rx="{f(w * .5)}" ry="{f(ground * .34)}" fill="url(#{halo(doc, "#4fd0d6", ((0, .30), (.5, .10), (1, 0)))})"/>')
    # a far row of roofs, only shapes
    d, x = f"M0,{ground}", 0.0
    while x < w:
        bw_, bh_ = rnd.uniform(9, 26), rnd.uniform(16, 52)
        d += f"V{f(ground - bh_)}h{f(bw_)}"
        x += bw_
    b.append(f'<path d="{d}V{ground}Z" fill="{c_["far"]}"/>')
    # the buildings
    warm, cool, body, dim_, groups = [], [], [], [], []
    tops = []
    for i, q in enumerate(weeks):
        x0 = pad + i * pitch
        most = max((n for _, n, _ in q), default=0)
        floors = max(most + 1, rnd.randint(5, 11) if most else rnd.randint(3, 8))
        ht = floors * fl + fl * .9
        roof = ground - ht
        tops.append((x0 + pitch / 2, roof, most))
        bd = f"M{f(x0)},{ground}V{f(roof)}h{f(pitch - 1.2)}V{ground}Z"
        if rnd.random() < .45 and most:
            bd += f"M{f(x0 + pitch * .22)},{f(roof)}v{f(-rnd.uniform(2, 5))}h{f(pitch * .3)}V{f(roof)}Z"
        body.append(bd)
        a, c, off = "", "", ""
        for wd, n, _ in q:
            rows = set(rnd.sample(range(floors), min(n, floors)))
            for k in range(floors):
                wx, wy = x0 + .55 + wd * cw + cw * .15, ground - (k + 1) * fl + fl * .12
                rect = f"M{wx:.1f},{wy:.1f}h{ww:.1f}v{wh:.1f}h{-ww:.1f}z"
                if k in rows:
                    if rnd.random() < .68:
                        a += rect
                    else:
                        c += rect
                elif rnd.random() < .5:
                    off += rect
        dim_.append(off)
        if a or c:
            on = .5 + 3.4 * i / nw + rnd.uniform(0, .12)
            cls = t.seen([(on, on + .07), (on + .16, T - .35 + rnd.uniform(0, .2))], True)
            groups.append((cls, a, c, x0))
    b.append(f'<path d="{"".join(body)}" fill="{c_["body"]}" stroke="{c_["line"]}" stroke-width=".5"/><path d="{"".join(dim_)}" fill="{c_["off"]}"/>')
    lit_ = "".join(f'<g class="{k_}"><path d="{a}" fill="{c_["warm"]}"/><path d="{c}" fill="{c_["cool"]}"/></g>' for k_, a, c, _ in groups)
    b.append(f'<g id="lit">{lit_}</g>')
    # a crane on this week's building: it is still going up
    cx, cy, _ = tops[-1]
    cy = min(cy, ground - 40)
    b.append(f'<g stroke="{c_["crane"]}" stroke-width="1.2" fill="none"><path d="M{f(cx)},{f(cy)}v-30m-2.4,0h4.8"/><g><animateTransform attributeName="transform" type="translate" values="0 0;-1.5 0;0 0" dur="6s" repeatCount="indefinite"/><path d="M{f(cx + 7)},{f(cy - 27)}H{f(cx - 34)}M{f(cx)},{f(cy - 34)}L{f(cx - 30)},{f(cy - 27)}M{f(cx)},{f(cy - 34)}L{f(cx + 7)},{f(cy - 27)}" stroke-width=".9"/></g>'
             f'<g><animateTransform attributeName="transform" type="translate" values="0 0;11 0;11 0;0 0;0 0" keyTimes="0;.3;.5;.8;1" dur="9s" repeatCount="indefinite"/><path d="M{f(cx - 26)},{f(cy - 27)}v13" stroke-width=".7"/><rect x="{f(cx - 28.4)}" y="{f(cy - 14)}" width="4.8" height="3.6" fill="{c_["crane"]}" stroke="none"/></g></g>'
             f'<circle cx="{f(cx)}" cy="{f(cy - 35)}" r="1.5" fill="#ff5b4b"><animate attributeName="opacity" values="1;.1;1" dur="1.8s" repeatCount="indefinite"/></circle>')
    # the water gives it all back, a little shaken
    clip = doc.clip(0, ground + 1, w, h - ground)
    fid = doc.uid("w")
    b.append(f'<rect y="{ground}" width="{w}" height="{h - ground}" fill="{c_["water"]}"/><path d="M0,{ground + .5}H{w}" stroke="{c_["bank"]}" stroke-width="1"/>')
    b.append(f'<g clip-path="url(#{clip})"><g transform="translate(0,{2 * ground + 2}) scale(1,-1)" opacity=".42"><use href="#lit"/></g>')
    lines = "".join(f"M{f(rnd.uniform(-20, w))},{f(ground + 5 + k * (h - ground) / 26 + rnd.uniform(-1, 1))}h{f(rnd.uniform(60, 330))}" for k in range(25) for _ in range(3))
    b.append(f'<g><animateTransform attributeName="transform" type="translate" values="-9 0;9 0;-9 0" dur="7s" repeatCount="indefinite"/><path d="{lines}" stroke="{c_["water"]}" stroke-width="2.1" stroke-opacity=".8"/></g>' + fade(doc, c_["deep"], 0, ground, 0, h, [(0, 0), (1, .86)], (0, ground, w, h - ground)) + "</g>")
    # months
    seen_m, last = set(), -99.0
    for i, q in enumerate(weeks):
        m = q[0][2][:7]
        if m in seen_m:
            continue
        seen_m.add(m)
        x = pad + (i + .5) * pitch
        if int(q[0][2][8:10]) <= 7 and x - last > 30 and x < w - 22:
            b.append(doc.text(x, ground + (26 if phone else 22), MONTHS[int(m[5:]) - 1], "sans", 600, 15 if phone else 12.5, c_["sub"], anchor="middle", extra=f' paint-order="stroke" stroke="{c_["deep"]}" stroke-width="3" stroke-opacity=".75"'))
            last = x
    # words
    total = f"{st['total']:,}"
    facts = [(str(st["longest"]), "days in a row, my best"), (str(st["repos"]), "public repos"), (str(st["apps"]), "apps shipped")]
    if phone:
        b.append(doc.text(22, 74, total, "title", 700, 62, c_["ink"], ls=1) + doc.text(24, 101, "contributions in 12 months", "sans", 500, 17.6, c_["sub"]))
        for i, (n, s_) in enumerate(facts):
            b.append(doc.text(24, 134 + i * 25, n, "title", 700, 21, c_["hot"]) + doc.text(60, 134 + i * 25, s_, "sans", 500, 16.6, c_["soft"]))
    else:
        b.append(doc.text(34, 88, total, "title", 700, 72, c_["ink"], ls=1) + doc.text(37, 116, "contributions in the last 12 months", "sans", 500, 16, c_["sub"]))
        for i, (n, s_) in enumerate(facts):
            b.append(doc.text(37, 156 + i * 25, n, "title", 700, 21, c_["hot"]) + doc.text(37 + 34, 156 + i * 25, s_, "sans", 500, 14.5, c_["soft"]))
    pk = max(range(nw), key=lambda i: tops[i][2])
    px, py, _ = tops[pk]
    lab = st["peak"]
    ls_ = 15 if phone else 13
    lw = doc.tw(lab, "sans", 600, ls_) + 20
    lx = min(max(px - lw / 2, 12), w - lw - 12)
    top = py - 36
    b.append(f'<path d="M{f(px)},{f(py - 2)}V{f(top + 23)}" stroke="{c_["label"]}" stroke-width="1.2"/><rect x="{f(lx)}" y="{f(top)}" width="{f(lw)}" height="24" rx="12" fill="{c_["label"]}"/>' + doc.text(lx + 10, top + (17.2 if phone else 16.6), lab, "sans", 600, ls_, c_["on"]))
    b.append(edge(w, h) if not day else edge(w, h, col="#1a2a3a", op=.16))
    cid = doc.clip(0, 0, w, h, 10)
    doc.add(f'<g clip-path="url(#{cid})">', *b, "</g>")
    return doc.render("The last 12 months, as a city at night")


def languages(p: dict, langs, phone=False) -> str:
    """The languages as one long train: the longer the carriage, the more code."""
    dark = p["mode"] == "dark"
    w, pad = (PW, 20) if phone else (W, 34)
    doc = Doc(w, 10, p)
    doc.css = CALM
    tot = sum(v for _, v in langs) or 1
    bw, x = w - 2 * pad, float(pad)
    y, th = 30, 34
    b = []
    rail = y + th + 7
    b.append(f'<path d="M0,{rail}H{w}" stroke="{p["line2"]}" stroke-width="2"/><g><animateTransform attributeName="transform" type="translate" values="0 0;-24 0" dur=".5s" repeatCount="indefinite"/><path d="M0,{rail + 5}H{w + 48}" stroke="{p["line2"]}" stroke-width="4" stroke-dasharray="5 19" stroke-opacity=".8"/></g>')
    cars, n = [], len(langs)
    for i, (name, pc) in enumerate(langs):
        seg = bw * pc / tot
        cw = max(seg - 3, 6)
        col = lang_color(name, p)
        first, last = i == 0, i == n - 1
        r1, r2 = (13 if first else 4), (13 if last else 4)
        x1, y1 = x + cw, y + th
        cars.append(f'<path d="M{f(x + r1)},{y}H{f(x1 - r2)}Q{f(x1)},{y} {f(x1)},{f(y + r2)}V{f(y1 - 4)}Q{f(x1)},{y1} {f(x1 - 4)},{y1}H{f(x + 4)}Q{f(x)},{y1} {f(x)},{f(y1 - 4)}V{f(y + r1)}Q{f(x)},{y} {f(x + r1)},{y}Z" fill="{col}"/>')
        k, wx = max(1, int((cw - 10) / 17)), x + 6
        gap = (cw - 12 - k * 11) / max(k - 1, 1) if k > 1 else 0
        if cw > 20:
            cars.append("".join(f'<rect x="{f(wx + j * (11 + gap))}" y="{y + 8}" width="11" height="10" rx="2" fill="{"#fff6dd" if dark else "#fffdf4"}" fill-opacity="{.92 if (i * 7 + j * 3) % 5 else .45}"/>' for j in range(k)))
        cars.append(f'<path d="M{f(x + 3)},{y + th - 9}H{f(x1 - 3)}" stroke="#0a0f17" stroke-opacity=".28" stroke-width="2.4"/>')
        for q in ([.18, .82] if cw > 44 else [.5]):
            cars.append(f'<circle cx="{f(x + cw * q)}" cy="{y1 + 2}" r="3.6" fill="{"#1c2938" if dark else "#3c4c5b"}"/>')
        x += seg
    b.append('<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -.7;0 0;0 -.4;0 0" dur="1.1s" repeatCount="indefinite"/>' + "".join(cars) + "</g>")
    size = 16.6 if phone else 14.5
    rows, xx, yy = [], 0.0, 0
    for name, pc in langs:
        lw = 16 + doc.tw(name, "sans", 500, size) + 6 + doc.tw(f"{pc}%", "sans", 400, size) + (18 if phone else 22)
        if xx + lw > w - 2 * pad + 18:
            xx, yy = 0.0, yy + 1
        rows.append((xx, yy, name, pc))
        xx += lw
    for a, r_, name, pc in rows:
        ty = rail + 38 + r_ * 26
        b.append(f'<circle cx="{f(pad + a + 5)}" cy="{ty - 5}" r="5" fill="{lang_color(name, p)}"/>' + doc.text(pad + a + 16, ty, name, "sans", 500, size, p["text"]) + doc.text(pad + a + 22 + doc.tw(name, "sans", 500, size), ty, f"{pc}%", "sans", 400, size, p["muted"]))
    h = rail + 38 + yy * 26 + 22
    doc.h = h
    doc.add(f'<rect width="{w}" height="{h}" rx="10" fill="{p["panel"]}"/><g clip-path="url(#{doc.clip(0, 0, w, h, 10)})">', *b, "</g>", edge(w, h) if dark else edge(w, h, col="#1a2a3a", op=.16))
    return doc.render("Languages", ", ".join(f"{n} {v}%" for n, v in langs))


# ---------------------------------------------------------------- the quote on the window

QUOTE_JP = "千日の稽古を鍛とし、万日の稽古を錬とす"
QUOTE_EN = ("A thousand days of practice to forge,", "ten thousand days to polish.")


def quote(p: dict, phone=False) -> str:
    """Written with a finger on the fogged window of a train, with the city behind it."""
    import random

    w, h = (PW, 500) if phone else (W, 260)
    doc = Doc(w, h, p)
    doc.css = CALM
    b = [f'<image href="{pic("quote" + ("-phone" if phone else ""))}" width="{w}" height="{h}"/>']
    # a few drops are still on their way down
    r = random.Random(9)
    for i in range(6 if not phone else 5):
        x, y, n, sec = r.uniform(30, w - 30), r.uniform(6, 60), r.uniform(90, 170), r.uniform(9, 16)
        name = doc.uid("d")
        doc.css += f"@keyframes {name}{{0%,12%{{transform:translateY(0)}}{r.randint(28, 40)}%{{transform:translateY({n * .24:.0f}px)}}{r.randint(48, 58)}%{{transform:translateY({n * .30:.0f}px)}}{r.randint(74, 84)}%{{transform:translateY({n * .8:.0f}px)}}100%{{transform:translateY({n:.0f}px);opacity:0}}}}.{name}{{animation:{name} {sec:.1f}s {-r.uniform(0, 9):.1f}s ease-in-out infinite}}"
        b.append(f'<g class="{name}"><path d="M{f(x)},{f(y - 20)}V{f(y)}" stroke="#0c1a28" stroke-opacity=".34" stroke-width="1.6" stroke-linecap="round"/><circle cx="{f(x)}" cy="{f(y)}" r="2.1" fill="#12202e" fill-opacity=".62"/><circle cx="{f(x - .6)}" cy="{f(y - .7)}" r=".7" fill="#f4fbff" fill-opacity=".9"/></g>')
    b.append(fade(doc, "#060d17", 0, h - (120 if phone else 104), 0, h, [(0, 0), (.6, .55), (1, .78)], (0, h - 120, w, 120)))
    if phone:
        for i, l in enumerate(QUOTE_EN):
            b.append(doc.text(w / 2, h - 74 + i * 25, l, "sans", 500, 18.6, "#f3f8fb", anchor="middle"))
        b.append(doc.text(w / 2, h - 20, "Miyamoto Musashi, 1645", "sans", 500, 15.6, "#c6d5e0", anchor="middle"))
    else:
        b.append(doc.text(w / 2, h - 52, " ".join(QUOTE_EN), "sans", 500, 19, "#f3f8fb", anchor="middle") + doc.text(w / 2, h - 25, "Miyamoto Musashi, The Book of Five Rings, 1645", "sans", 500, 14, "#b9cad7", anchor="middle"))
    b.append(edge(w, h) if p["mode"] == "dark" else edge(w, h, col="#1a2a3a", op=.16))
    cid = doc.clip(0, 0, w, h, 10)
    doc.add(f'<g clip-path="url(#{cid})">', *b, "</g>")
    return doc.render("A line from Miyamoto Musashi, 1645")


# ---------------------------------------------------------------- the last picture

def footer(p: dict, phone=False) -> str:
    """Morning. The lights are back, and he watches the sun come up."""
    q = json.loads((RENDER / "end.json").read_text())["phone" if phone else "wide"]
    w, h = q["size"]
    doc = Doc(w, h, p)
    doc.css = CALM
    end = "-phone" if phone else ""
    b = [f'<image href="{pic(f"end{end}")}" width="{w}" height="{h}"/>']
    sx, sy = q["sun"]
    b.append(f'<circle cx="{f(sx)}" cy="{f(sy)}" r="{f(w * .20)}" fill="url(#{halo(doc, "#ffe3b0", ((0, .55), (.12, .30), (.45, .09), (1, 0)))})"><animate attributeName="opacity" values=".55;1;.55" dur="8s" repeatCount="indefinite"/></circle>')
    # birds
    import random

    r = random.Random(5)
    flock = []
    for i in range(7):
        x, y, s = i * 15 + r.uniform(-4, 4), r.uniform(-9, 9) + abs(i - 2) * 4, r.uniform(3.2, 4.6)
        up, dn = f"M{f(x - s)},{f(y - s * .5)}Q{f(x - s * .4)},{f(y - s * .5)} {f(x)},{f(y)}Q{f(x + s * .4)},{f(y - s * .5)} {f(x + s)},{f(y - s * .5)}", f"M{f(x - s)},{f(y + s * .4)}Q{f(x - s * .5)},{f(y - s * .1)} {f(x)},{f(y)}Q{f(x + s * .5)},{f(y - s * .1)} {f(x + s)},{f(y + s * .4)}"
        flock.append(flap(doc, up, dn, i % 3))
    y0 = sy - (46 if not phone else 60)
    b.append(f'<g class="film" fill="none" stroke="#2b2748" stroke-width="1.15" stroke-linecap="round" stroke-opacity=".85"><g><animateTransform attributeName="transform" type="translate" values="{f(w * .42)} {f(y0 + 16)};{f(w * 1.12)} {f(y0 - 26)}" dur="38s" repeatCount="indefinite"/><g transform="scale({.8 if phone else 1})">{"".join(flock)}</g></g></g>')
    (x, y, bw, bh), (cw, ch) = q["box"], q["cell"]
    step = cells(doc, q["n"], 4, cw, ch, q["n"] / 6)
    b.append(window(f"edge{end}", step, (x, y, bw, bh), (cw, ch), 4, -(-q["n"] // 4)))
    # his coffee, still hot
    cx, cy, k = q["cup"]
    cw_, ch_ = .042 * k, .115 * k
    b.append(f'<ellipse cx="{f(cx - cw_ * .5)}" cy="{f(cy)}" rx="{f(cw_ * 1.7)}" ry="{f(cw_ * .34)}" fill="#1c1f3c" fill-opacity=".45"/><path d="M{f(cx - cw_)},{f(cy - ch_)}H{f(cx + cw_)}L{f(cx + cw_ * .74)},{f(cy)}H{f(cx - cw_ * .74)}Z" fill="#8d7f92"/><path d="M{f(cx - cw_ * .93)},{f(cy - ch_ * .74)}H{f(cx + cw_ * .93)}L{f(cx + cw_ * .80)},{f(cy - ch_ * .26)}H{f(cx - cw_ * .80)}Z" fill="#5c3535"/>'
             f'<rect x="{f(cx - cw_ * 1.12)}" y="{f(cy - ch_ * 1.13)}" width="{f(cw_ * 2.24)}" height="{f(ch_ * .17)}" rx="1" fill="#2c2b4a"/><path d="M{f(cx - cw_ * 1.02)},{f(cy - ch_ * 1.13)}H{f(cx + cw_ * 1.02)}" stroke="#ffc99a" stroke-width=".9"/>')
    y1 = cy - ch_ * 1.25
    for i, dx in enumerate((-.4, .5)):
        u, g_ = cw_ * 1.3, ch_ * (1.5 + .5 * i)
        a, c = f"M{f(cx + dx * cw_)},{f(y1)}c{f(-u)},{f(-g_ * .35)} {f(u * .7)},{f(-g_ * .6)} {f(-u * 1.3)},{f(-g_)}", f"M{f(cx + dx * cw_)},{f(y1)}c{f(u * .7)},{f(-g_ * .35)} {f(-u * 1.5)},{f(-g_ * .6)} {f(-u * .6)},{f(-g_ * 1.1)}"
        b.append(f'<path d="{a}" fill="none" stroke="#fff2e0" stroke-width="{1.6 - i * .3:.1f}" stroke-linecap="round" opacity=".3"><animate attributeName="d" values="{a};{c};{a}" dur="{3.4 + i:.1f}s" repeatCount="indefinite"/><animate attributeName="opacity" values=".12;.55;.12" dur="{3.4 + i:.1f}s" repeatCount="indefinite"/></path>')
    lines = ("This whole page is drawn by code,", "and it redraws itself every day.")
    if phone:
        b.append(fade(doc, "#171b38", 0, h - 150, 0, h, [(0, 0), (.5, .74), (1, .94)], (0, h - 150, w, 150)))
        b.append(doc.text(24, h - 88, "つづく", "mincho", 800, 25, "#fff6ea", ls=3) + doc.text(24 + 100, h - 90, "to be continued", "sans", 500, 15.8, "#ffd9b8"))
        for i, l in enumerate(lines):
            b.append(doc.text(24, h - 61 + i * 22, l, "sans", 500, 17, "#f3eff6"))
        b.append(arrow(doc, w - 22, h - 14, "See how it is made", "#ffc48f", 16))
    else:
        # painted on the same dark band as in the opening
        b.append('<g transform="translate(50,0) skewY(-1.1)">' + doc.text(0, 170, lines[0], "sans", 500, 19, "#fbf6f4") + doc.text(0, 196, lines[1], "sans", 500, 19, "#fbf6f4")
                 + arrow(doc, doc.tw("See how it is made", "sans", 600, 15.5) + 23, 224, "See how it is made", "#ffd0a0", 15.5) + "</g>")
        b.append(fade(doc, "#141832", 0, h - 90, 0, h, [(0, 0), (1, .62)], (0, h - 90, w, 90)))
        b.append(doc.text(w - 34, h - 26, "つづく", "mincho", 800, 34, "#fff6ea", anchor="end", ls=5) + doc.text(w - 34 - doc.tw("つづく", "mincho", 800, 34, 5) - 18, h - 27, "to be continued", "sans", 500, 14.5, "#ffd9b8", anchor="end"))
    b.append(edge(w, h) if p["mode"] == "dark" else edge(w, h, col="#1a2a3a", op=.16))
    cid = doc.clip(0, 0, w, h, 10)
    doc.add(f'<g clip-path="url(#{cid})">', *b, "</g>")
    return doc.render("Morning. To be continued")


# ---------------------------------------------------------------- words for people who do not see the pictures

# the same things as on the map, as a list
TOOLS = [
    ("Languages", ["Python", "Go", "Rust", "Kotlin", "C# and .NET", "JavaScript", "TypeScript"]),
    ("I build", ["Windows apps (Wails, WPF)", "Android apps (Jetpack Compose)", "Machine learning (NumPy)", "Automation (GitHub Actions)"]),
    ("I run it on", ["AWS, as a certified architect", "Linux", "Git and GitHub"]),
]

# where in the city each app is running
PLACE = {
    "Strum": "The picture shows the real app on a giant screen over a rainy crossing, with people waiting under umbrellas. On the screen, one request splits into three glowing strings, one for each AI model at work, and they join again into one answer.",
    "SpaceGoat": "The picture shows the real app on a giant screen by the water. Its map of a disk turns next to it as a big wheel, with cabins on it.",
    "SpaceGoat-Mobile": "The picture shows the real app on a phone, at the window of a train, next to a cup of coffee. The city slides past in the rain.",
    "Gobble": "The picture shows the real app as the front of a vending machine in a back alley, with a cat sitting in front of it.",
    "RigTune": "The picture shows the real app on a big screen in a small repair shop, where someone is fixing a computer.",
    "OptiToggle": "The picture shows the real app in a room full of switches and small lights.",
}

ALT = {
    "hero": ("Mazy, freelance developer, aiming for Forward Deployed Engineer. AI and ML student, AWS certified, freelance with BMYTech, Kerala, India. "
             "The picture is an animated scene: he stands on a roof with a small lamp and looks at a big city and a neon sign with his name. The power goes out, street by street, until only his lamp is left. "
             "Then the lights come back. The subtitles say: I go where the problem is, build the fix, and stay until it works."),
    "quote": ("Written with a finger on the fogged window of a train, with the lights of the city behind it: 千日の稽古を鍛とし、万日の稽古を錬とす. "
              "A thousand days of practice to forge, ten thousand days to polish. Miyamoto Musashi, The Book of Five Rings, 1645."),
    "footer": ("Morning. The lights are back. He sits on the edge of the roof with a cup of coffee, his lamp switched off beside him, and watches the sun come up over the city. To be continued. "
               "This whole page is drawn by code, and it redraws itself every day. See how it is made."),
}

SIZES = (("", False), ("-phone", True))
FIXED = {"hero": hero, "work": work, "tools": tools, "quote": quote, "footer": footer, **{f"h-{k}": (lambda p, ph, k=k: heading(p, k, ph)) for k in HEADINGS}}


def build_fixed(only=()) -> None:
    """The pictures that do not depend on GitHub data."""
    for end, phone in SIZES:
        for p in THEMES:
            for name, draw in FIXED.items():
                if not only or name in only:
                    svg = draw(p, phone)
                    write(f"{p['mode']}/{name}{end}.svg", svg)
                    print(p["mode"], name + end, len(svg) // 1024, "KB")


if __name__ == "__main__":
    import sys

    build_fixed(sys.argv[1:])
