"""ERG-7: the look of the profile page.

The film, the app shots, the aerial view and the stone are rendered by the small
C engine in engine/ and kept as pictures in assets/render/. This file sets the
words on top of them and draws everything else.

Every picture comes in four versions: dusk (dark mode) and day (light mode),
each for a computer and for a phone.
"""
from __future__ import annotations

import datetime as dt
import math

import demos
from kit import ASSETS, MONTHS, RENDER_LIVE, THEMES, Doc, P, data_uri, f, lang_color, ramp, wrap, write

W, PW = 880, 400
RENDER = ASSETS / "render"


def pic(name: str) -> str:
    for folder in (RENDER, RENDER_LIVE):
        for ext in (".avif", ".webp", ".png"):
            if (folder / f"{name}{ext}").exists():
                return data_uri(folder / f"{name}{ext}")
    raise FileNotFoundError(name)


def tone(p: dict) -> str:
    return "dusk" if p["mode"] == "dark" else "day"


def ink(p: dict) -> dict:
    """Colours for words that sit on a rendered scene."""
    return ({"text": "#fff4e2", "dim": "#ead9c1", "hud": "#ffb35c", "shade": "#07050a"} if p["mode"] == "dark"
            else {"text": "#1b140e", "dim": "#3a2d22", "hud": "#8f3c0a", "shade": "#fbf4e6"})


def frame(doc: Doc, name: str, w, h, r=10) -> str:
    cid = doc.clip(0, 0, w, h, r)
    return f'<g clip-path="url(#{cid})"><image href="{pic(name)}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"/>'


def edge(doc: Doc, w, h, r=10) -> str:
    op = 0.16 if doc.p["mode"] == "dark" else 0.22
    col = "#ffe2bd" if doc.p["mode"] == "dark" else "#5a3d22"
    return f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r - 0.5}" fill="none" stroke="{col}" stroke-opacity="{op}"/>'


def fade(doc: Doc, col: str, x1, y1, x2, y2, stops, rect) -> str:
    gid = doc.uid("g")
    doc.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
                    + "".join(f'<stop offset="{o}" stop-color="{col}" stop-opacity="{a}"/>' for o, a in stops) + "</linearGradient>")
    x, y, w, h = rect
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{gid})"/>'


def fit(doc: Doc, s, fam, wt, target, ls_em) -> float:
    """The size at which a line, spaced by ls_em, is exactly target wide."""
    w = doc.tw(s, fam, wt, 100) + 100 * ls_em * (len(s) - 1)
    return 100 * target / w


# ---------------------------------------------------------------- header

LINE = ("I go where the problem is, build the fix,", "and stay until it works.")
TITLE, AIM = "FREELANCE DEVELOPER", "Aiming for Forward Deployed Engineer"
FACTS = "AI & ML student  ·  AWS certified  ·  Freelance with BMYTech"


# People who turned animations off on their computer get a still picture with a play button instead of the film.
CALM = ".still{display:none}@media (prefers-reduced-motion:reduce){.film{display:none}.still{display:inline}}"


def hero(p: dict, phone=False) -> str:
    w, h = (PW, 489) if phone else (W, 440)
    doc, c = Doc(w, h, p), ink(p)
    doc.css = CALM
    name = f"film-{tone(p)}{'-phone' if phone else ''}"
    size = f'width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"'
    b = [f'<g clip-path="url(#{doc.clip(0, 0, w, h, 10)})"><image class="film" href="{pic(name)}" {size}/><image class="still" href="{pic(name + "-still")}" {size}/>']
    dark = p["mode"] == "dark"
    if dark:
        b.append(fade(doc, c["shade"], 0, 0, w * 0.62, 0, [(0, 0.5), (1, 0)], (0, 0, w * 0.62, h)) if not phone else
                 fade(doc, c["shade"], 0, 0, 0, 210, [(0, 0.55), (1, 0)], (0, 0, w, 210)))
        b.append(fade(doc, c["shade"], 0, h - 110, 0, h, [(0, 0), (1, 0.82)], (0, h - 110, w, 110)))
    else:
        b.append(fade(doc, c["shade"], 0, h - 100, 0, h, [(0, 0), (1, 0.8)], (0, h - 100, w, 100)))
    x = 26 if phone else 44
    lock = 300 if phone else 372
    ms = fit(doc, "MAZY", "display", 400, lock * 1.018, 0.14)
    y = 104 if phone else 134
    b.append(doc.text(x, y - ms * 0.98 - (4 if phone else 8), "@HisokaDrip", "mono", 500, 12 if phone else 13, c["dim"], ls=0.4))
    b.append(doc.text(x - ms * 0.05, y, "MAZY", "display", 400, ms, c["text"], ls=ms * 0.14))
    if phone:
        s1 = fit(doc, TITLE, "wide", 700, lock, 0.1)
        b.append(doc.text(x, y + 29, TITLE, "wide", 700, s1, c["hud"], ls=s1 * 0.1))
        b.append(doc.text(x, y + 53, AIM, "sans", 600, 15.5, c["hud"]))
        ly = h - 70
        for i, s in enumerate(LINE):
            b.append(doc.text(x, ly + i * 21, s, "sans", 600, 15.5, c["text"]))
        b.append(doc.text(x, h - 23, "AI & ML student · AWS certified · BMYTech", "sans", 500, 13, c["dim"]))
    else:
        s1 = fit(doc, TITLE, "wide", 700, lock, 0.09)
        b.append(doc.text(x, y + 34, TITLE, "wide", 700, s1, c["hud"], ls=s1 * 0.09))
        b.append(doc.text(x, y + 62, AIM, "sans", 600, 18, c["hud"]))
        for i, s in enumerate(LINE):
            b.append(doc.text(x, y + 98 + i * 25, s, "sans", 500, 18, c["text"]))
        b.append(doc.text(x, h - 28, FACTS, "sans", 500, 14.5, c["dim"]))
        b.append('<g class="film">' + doc.text(w - 30, h - 28, "10.85°N  76.27°E   Kerala, India", "mono", 400, 12, c["dim"], anchor="end") + "</g>")
    bw = 128
    bx, by = w - bw - (18 if phone else 30), 12 if phone else h - 54
    b.append(f'<g class="still"><rect x="{bx}" y="{by}" width="{bw}" height="30" rx="15" fill="{c["text"]}"/>'
             f'<path d="M{bx + 17},{by + 9.5}l9.5,5.5l-9.5,5.5Z" fill="{p["inset"]}"/>'
             + doc.text(bx + 35, by + 19.7, "Play the film", "sans", 600, 13, p["inset"]) + "</g>")
    b += ["</g>", edge(doc, w, h)]
    doc.add(*b)
    return doc.render("Mazy, freelance developer")


# ---------------------------------------------------------------- section titles

HEADINGS = {
    "work": ("How I work", "four steps, the same every time"),
    "apps": ("Apps", "free to download, with the source"),
    "projects": ("From scratch", "every panel below is a real run"),
    "tools": ("Toolkit", "what I carry"),
    "year": ("The year", "every commit moves some sand"),
}


def heading_alt(key: str) -> str:
    return f"{HEADINGS[key][0]}: {HEADINGS[key][1]}"


def heading(p: dict, key: str, phone=False) -> str:
    title, sub = HEADINGS[key]
    w, h = (PW, 72) if phone else (W, 78)
    doc = Doc(w, h, p)
    t = title.upper()
    if phone:
        s = min(27.0, fit(doc, t, "display", 400, 330, 0.12))
        doc.add(doc.text(w / 2 + s * 0.06, 34, t, "display", 400, s, p["text"], anchor="middle", ls=s * 0.12),
                doc.text(w / 2, 58, sub, "sans", 400, 15, p["muted"], anchor="middle"))
    else:
        s = 28.0
        doc.add(doc.text(w / 2 + s * 0.08, 38, t, "display", 400, s, p["text"], anchor="middle", ls=s * 0.16),
                doc.text(w / 2, 63, sub, "sans", 400, 15.5, p["muted"], anchor="middle"))
    return doc.render(heading_alt(key))


# ---------------------------------------------------------------- how I work

STEPS = [
    ("Land", "Sit with the people who have the problem and watch the real work."),
    ("Find", "Pick out the one thing that costs them the most time."),
    ("Build", "Put a small working version in their hands, fast."),
    ("Stay", "Fix it, teach it and improve it until it runs without me."),
]


def work(p: dict, phone=False) -> str:
    dark = p["mode"] == "dark"
    c = ink(p)
    name = f"air-{tone(p)}{'-phone' if phone else ''}"
    marks = MARKS["phone" if phone else "wide"]
    if phone:
        w, img_h = PW, 250
        row = 74
        h = img_h + 14 + row * 4
        doc = Doc(w, h, p)
        b = [f'<rect width="{w}" height="{h}" rx="10" fill="{p["panel"]}"/>', frame(doc, name, w, img_h, 10),
             f'</g><rect x="0" y="{img_h - 12}" width="{w}" height="16" fill="{p["panel"]}"/>']
        b.append(fade(doc, p["panel"], 0, img_h - 70, 0, img_h - 11, [(0, 0), (1, 1)], (0, img_h - 70, w, 60)))
    else:
        w, h, img_h = W, 424, 300
        doc = Doc(w, h, p)
        b = [f'<rect width="{w}" height="{h}" rx="10" fill="{p["panel"]}"/>', frame(doc, name, w, img_h, 10), "</g>",
             f'<rect x="0" y="{img_h - 12}" width="{w}" height="16" fill="{p["panel"]}"/>',
             fade(doc, p["panel"], 0, img_h - 90, 0, img_h - 11, [(0, 0), (1, 1)], (0, img_h - 90, w, 80))]
    route = "M" + " L".join(P(q) for q in marks["route"])
    glow = "#ffd9a3" if dark else "#ffffff"
    b.append(f'<path d="{route}" fill="none" stroke="{c["hud"]}" stroke-width="2.2" stroke-dasharray="1 8" stroke-linecap="round">'
             f'<animate attributeName="stroke-dashoffset" values="0;-36" dur="2.4s" repeatCount="indefinite"/></path>')
    for i, (x, y) in enumerate(marks["stops"]):
        b.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="11" fill="none" stroke="{glow}" stroke-width="1.2" opacity="0"><animate attributeName="r" values="11;26" dur="4s" begin="{i:.1f}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0.9;0" dur="4s" begin="{i:.1f}s" repeatCount="indefinite"/></circle>'
                 f'<circle cx="{f(x)}" cy="{f(y)}" r="13" fill="{c["hud"]}"/>'
                 + doc.text(x, y + 5, str(i + 1), "grotesk", 600, 14.5, "#1a0d04" if dark else "#fff8ec", anchor="middle"))
    if phone:
        for i, (t, s) in enumerate(STEPS):
            y = img_h + 18 + i * row
            b.append(f'<circle cx="34" cy="{y + 12}" r="13" fill="{p["hud"]}"/>' + doc.text(34, y + 17, str(i + 1), "grotesk", 600, 14.5, p["panel"], anchor="middle"))
            b.append(doc.text(60, y + 17.5, t, "grotesk", 600, 20, p["text"]))
            for k, l in enumerate(wrap(doc, s, "sans", 400, 14.5, w - 60 - 24, 2)):
                b.append(doc.text(60, y + 37 + k * 18.5, l, "sans", 400, 14.5, p["dim"]))
    else:
        cw = (w - 56) / 4
        for i, (t, s) in enumerate(STEPS):
            x = 34 + i * cw
            b.append(f'<circle cx="{f(x + 11)}" cy="{img_h + 18}" r="11" fill="{p["hud"]}"/>' + doc.text(x + 11, img_h + 22.8, str(i + 1), "grotesk", 600, 13, p["panel"], anchor="middle"))
            b.append(doc.text(x + 31, img_h + 25, t, "grotesk", 600, 21, p["text"]))
            for k, l in enumerate(wrap(doc, s, "sans", 400, 14, cw - 26, 4)):
                b.append(doc.text(x, img_h + 52 + k * 19, l, "sans", 400, 14, p["dim"]))
    b.append(edge(doc, w, h))
    doc.add(*b)
    return doc.render("How I work", " ".join(f"{i + 1}. {t}: {s}" for i, (t, s) in enumerate(STEPS)))


# where the rover's tracks run in the aerial pictures (the engine's "probe" prints these)
MARKS = {"wide": {"route": [(0, 175), (125, 176), (230, 176), (335, 177), (440, 184), (543, 187), (645, 181), (719, 175)],
                  "stops": [(125, 176), (364, 179), (572, 186), (719, 175)]},
         "phone": {"route": [(0, 124), (63, 125), (122, 127), (171, 127), (219, 127), (282, 129)],
                   "stops": [(63, 125), (142, 127), (219, 127), (282, 129)]}}


# ---------------------------------------------------------------- cards

def arrow(doc: Doc, x_end, y, label, col, size=14.5) -> str:
    aw = 15
    return (f'<path d="M{f(x_end - aw)},{f(y - size * 0.35)}h13m-5,-5l5,5l-5,5" fill="none" stroke="{col}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
            + doc.text(x_end - aw - 8, y, label, "sans", 600, size, col, anchor="end"))


def chips(doc: Doc, x, y, items, size=12.5) -> str:
    out = []
    for i, (s, dot) in enumerate(items):
        if dot:
            out.append(f'<circle cx="{f(x + 4.5)}" cy="{f(y - size * 0.35)}" r="4.5" fill="{dot}"/>')
            x += 15
        out.append(doc.text(x, y, s, "sans", 500, size, doc.p["muted"]))
        x += doc.tw(s, "sans", 500, size) + 16
    return "".join(out)


# Strum shows a request as light on strings. On its giant screen the strings really move.
# A point of the app's window, measured in the screenshot, becomes a point of the picture through these numbers.
STRUM = {"wide": ((0.195425692, -0.0175523844, 428.015418), (-0.00968235018, 0.208283157, 105.820455), (-3.98734166e-05, -3.37309151e-05, 1)),
         "phone": ((0.149630705, -0.00634698668, 64.8670062), (-0.00353306475, 0.151204015, 68.8890699), (-2.3849044e-05, -2.58621514e-05, 1))}
ANTENNA = {"wide": (336.5, 216.5), "phone": None}
# model colour, height of the string, how far it swings, how many waves, swings per loop, when its part is done
STRINGS = [("#ffb23e", 158.4, 19, 2, 24, 4.3), ("#2fdca4", 236, 12.5, 2, 28, 3.5), ("#ff6b5e", 313.4, 15.5, 4, 36, 5.2)]


def strings(phone: bool) -> str:
    """One request goes in, splits between the models, every part runs at its own speed, and one answer comes out."""
    m, tip, dur = STRUM["phone" if phone else "wide"], ANTENNA["phone" if phone else "wide"], 9
    beam, start, a, b, v0, c, d, end = 236, 366, 463, 754.5, 992, 1491, 1783, 1856
    thin = 1.1 if phone else 1.3

    def at(x, y) -> str:
        w = m[2][0] * x + m[2][1] * y + m[2][2]
        return P(((m[0][0] * x + m[0][1] * y + m[0][2]) / w, (m[1][0] * x + m[1][1] * y + m[1][2]) / w))

    def light(path, col, t0, t1, size=9) -> str:
        """A short piece of light that runs along a path between two moments."""
        move = ramp("stroke-dashoffset", [0, t0, t1, dur], [size + 1, size + 1, -101, -101], dur)
        return "".join(f'<path d="{path}" pathLength="100" stroke="{k}" stroke-width="{f(wd)}" stroke-opacity="{op}" stroke-dasharray="{size} 300" stroke-dashoffset="{size + 1}">{move}</path>'
                       for k, wd, op in ((col, thin * 4.4, 0.32), ("#ffffff", thin * 1.35, 0.95)))

    out, ask, last = [], 1.5, max(s[5] for s in STRINGS)
    if tip:  # the rover asks
        x, y = tip
        edge_x, edge_y = map(float, at(0, beam).split(","))
        out.append(light(f"M{f(x)},{f(y)}Q{f(x + 34)},{f(edge_y - 14)} {f(edge_x)},{f(edge_y)}", "#ffe2b8", 0.4, 1.2, 26))
    out.append(light(f"M{at(start, beam)}L{at(a, beam)}", "#ffffff", 1.1, ask, 60))
    for col, y, swing, waves, beats, done in STRINGS:
        k = 0.467  # makes the bend the same as the one in the app
        lane = (f"M{at(a, beam)}C{at(a + k * (b - a), beam)} {at(b - k * (b - a), y)} {at(b, y)}L{at(c, y)}"
                f"C{at(c + k * (d - c), y)} {at(d - k * (d - c), beam)} {at(d, beam)}")
        enter, leave = (ask + (done - ask) * q for q in (0.38, 0.8))

        def wave(t: float, sign: int) -> str:
            busy = 0.0 if t < enter else min(1, (t - enter) / 0.3) if t < leave else math.exp(-(t - leave) * 1.5)
            h, w, x, pts = sign * swing * (0.16 + 0.84 * busy), (c - v0) / waves, v0, [f"M{at(v0, y)}"]
            for i in range(waves):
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


def app_wide(p: dict, a: dict, phone=False) -> str:
    """A flagship app, on a giant screen in the sand."""
    c = ink(p)
    w, h = (PW, 430) if phone else (W, 340)
    doc = Doc(w, h, p)
    moving = strings(phone) if a["name"] == "Strum" else ""
    if moving:
        doc.css = CALM
    if phone:
        ih = 236
        b = [f'<rect width="{w}" height="{h}" rx="10" fill="{p["panel"]}"/>', frame(doc, f"app-{a['name']}-{tone(p)}-phone", w, ih), moving, "</g>",
             f'<rect x="0" y="{ih - 12}" width="{w}" height="16" fill="{p["panel"]}"/>',
             fade(doc, p["panel"], 0, ih - 46, 0, ih - 11, [(0, 0), (1, 1)], (0, ih - 46, w, 36))]
        b.append(doc.text(22, ih + 32, a["name"], "grotesk", 600, 29, p["text"]))
        for i, l in enumerate(wrap(doc, a["text"], "sans", 400, 15.5, w - 44, 5)):
            b.append(doc.text(22, ih + 62 + i * 22, l, "sans", 400, 15.5, p["dim"]))
        b.append(chips(doc, 22, h - 22, [(a["kind"], None), (a["lang"], lang_color(a["lang"], p))], 14))
        b.append(arrow(doc, w - 22, h - 22, a["version"] or "Open", p["hud"], 15))
    else:
        b = [frame(doc, f"app-{a['name']}-{tone(p)}", w, h), moving]
        if p["mode"] == "dark":
            b.append(fade(doc, c["shade"], 0, 0, 420, 0, [(0, 0.72), (0.6, 0.45), (1, 0)], (0, 0, 420, h)))
        else:
            b.append(fade(doc, c["shade"], 0, 0, 420, 0, [(0, 0.62), (0.6, 0.35), (1, 0)], (0, 0, 420, h)))
        b.append(doc.text(36, 74, a["name"], "grotesk", 600, 40, c["text"], ls=-0.4))
        b.append(doc.text(37, 100, f"{a['kind']}  ·  {a['lang']}" + (f"  ·  {a['version']}" if a["version"] else ""), "sans", 500, 14, c["hud"]))
        for i, l in enumerate(wrap(doc, a["text"], "sans", 500, 15.5, 290, 6)):
            b.append(doc.text(37, 134 + i * 23, l, "sans", 500, 15.5, c["text"]))
        b.append("</g>")
    b.append(edge(doc, w, h))
    doc.add(*b)
    return doc.render(f"{a['name']}: {a['kind']}", a["text"])


def app_card(p: dict, a: dict) -> str:
    w, ih, h = 408, 214, 344
    doc = Doc(w, h, p)
    b = [f'<rect width="{w}" height="{h}" rx="10" fill="{p["panel"]}"/>', frame(doc, f"app-{a['name']}-{tone(p)}", w, ih), "</g>",
         f'<rect x="0" y="{ih - 12}" width="{w}" height="16" fill="{p["panel"]}"/>',
         fade(doc, p["panel"], 0, ih - 40, 0, ih - 11, [(0, 0), (1, 1)], (0, ih - 40, w, 30))]
    b.append(doc.text(22, ih + 26, a["name"], "grotesk", 600, 24, p["text"], ls=-0.2))
    for i, l in enumerate(wrap(doc, a["text"], "sans", 400, 14.6, w - 44, 3)):
        b.append(doc.text(22, ih + 51 + i * 20, l, "sans", 400, 14.6, p["dim"]))
    b.append(chips(doc, 22, h - 19, [(a["kind"], None), (a["lang"], lang_color(a["lang"], p))], 13))
    b.append(arrow(doc, w - 22, h - 19, a["version"] or "Open", p["hud"], 13.5))
    b.append(edge(doc, w, h))
    doc.add(*b)
    return doc.render(f"{a['name']}: {a['kind']}", a["text"])


def project_card(p: dict, name: str, text: str, lang: str, pushed: str | None) -> str:
    w, ih, h = 408, demos.H, 322
    doc = Doc(w, h, p)
    cid = doc.clip(0, 0, w, h, 10)
    b = [f'<g clip-path="url(#{cid})"><rect width="{w}" height="{h}" fill="{p["panel"]}"/><rect width="{w}" height="{ih}" fill="{p["inset"]}"/>']
    b += demos.WINDOWS[name](doc)
    b.append(f'<path d="M0,{ih + 0.5}H{w}" stroke="{p["line"]}"/>')
    b.append(doc.text(22, ih + 34, name, "grotesk", 600, 22, p["text"], ls=-0.2))
    for i, l in enumerate(wrap(doc, text, "sans", 400, 14.6, w - 44, 2)):
        b.append(doc.text(22, ih + 59 + i * 20, l, "sans", 400, 14.6, p["dim"]))
    when = ""
    if pushed:
        try:
            d = dt.date.fromisoformat(pushed[:10])
            when = f"Updated {MONTHS[d.month - 1]} {d.year}"
        except ValueError:
            pass
    b.append(chips(doc, 22, h - 18, [(lang, lang_color(lang, p))] + ([(when, None)] if when else []), 13))
    b.append(arrow(doc, w - 22, h - 18, "Read the code", p["hud"], 13.5))
    b.append("</g>")
    b.append(edge(doc, w, h))
    doc.add(*b)
    return doc.render(name, text)


# ---------------------------------------------------------------- toolkit

TOOLS = [
    ("Languages", ["Python", "Go", "Kotlin", "C# and .NET", "JavaScript"]),
    ("I build", ["Windows apps (Wails, WPF)", "Android apps (Jetpack Compose)", "Machine learning (NumPy)", "Automation (GitHub Actions)"]),
    ("I run it on", ["AWS, as a certified architect", "Linux", "Git and GitHub"]),
]
# where the crates, the cabin and the dish are in the pictures
PARTS = {"wide": [(345, 270), (551, 262), (526, 184)], "phone": [(127, 172), (264, 179), (290, 101)]}
# for the wide picture: where each list starts, how wide its line is, and which end the pointer leaves from
LISTS = [(100, 100, 132, 23, "right"), (612, 154, 232, 21.5, "left"), (612, 40, 232, 21.5, "left")]


def tools(p: dict, phone=False) -> str:
    """The rover from the side: the crates carry the languages, the cabin builds, the dish reaches the servers."""
    c, dark = ink(p), p["mode"] == "dark"
    name = f"kit-{tone(p)}{'-phone' if phone else ''}"
    pin_ink, glow = ("#1a0d04", "#ffd9a3") if dark else ("#fff8ec", "#ffffff")

    def pulse(x, y, i, r0=5, r1=20) -> str:
        return (f'<circle cx="{f(x)}" cy="{f(y)}" r="{r0}" fill="none" stroke="{glow}" stroke-width="1.3" opacity="0">'
                f'<animate attributeName="r" values="{r0};{r1}" dur="3.6s" begin="{i * 1.2:.1f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.9;0" dur="3.6s" begin="{i * 1.2:.1f}s" repeatCount="indefinite"/></circle>')

    if phone:
        w, img_h = PW, 280
        h = img_h + 6 + sum(42 + 25 * len(i) + 14 for _, i in TOOLS)
        doc, y = Doc(w, h, p), img_h + 6
        b = [f'<rect width="{w}" height="{h}" rx="10" fill="{p["panel"]}"/>', frame(doc, name, w, img_h, 10), "</g>",
             f'<rect x="0" y="{img_h - 12}" width="{w}" height="16" fill="{p["panel"]}"/>',
             fade(doc, p["panel"], 0, img_h - 46, 0, img_h - 11, [(0, 0), (1, 1)], (0, img_h - 46, w, 36))]
        for i, (x, yy) in enumerate(PARTS["phone"]):
            b.append(pulse(x, yy, i, 12, 26) + f'<circle cx="{x}" cy="{yy}" r="13" fill="{c["hud"]}"/>' + doc.text(x, yy + 5, str(i + 1), "grotesk", 600, 14.5, pin_ink, anchor="middle"))
        for k, (t, items) in enumerate(TOOLS):
            b.append(f'<circle cx="34" cy="{y + 14}" r="12" fill="{p["hud"]}"/>' + doc.text(34, y + 18.8, str(k + 1), "grotesk", 600, 13.5, p["panel"], anchor="middle"))
            b.append(doc.text(56, y + 20.5, t, "grotesk", 600, 19.5, p["text"]))
            for i, s in enumerate(items):
                b.append(doc.text(56, y + 46 + i * 25, s, "sans", 400, 16, p["dim"]))
            y += 42 + 25 * len(items) + 14
    else:
        w, h = W, 420
        doc = Doc(w, h, p)
        b = [frame(doc, name, w, h)]
        dim = c["shade"]
        b.append(fade(doc, dim, w - 330, 0, w, 0, [(0, 0), (0.35, 0.34 if dark else 0.3), (1, 0.42 if dark else 0.36)], (w - 330, 0, 330, 262)))
        b.append(fade(doc, dim, 0, 0, 320, 0, [(0, 0.5 if dark else 0.4), (0.7, 0.36 if dark else 0.3), (1, 0)], (0, 0, 320, 262)))
        for k, ((t, items), (px, py), (x, y, lw, gap, end)) in enumerate(zip(TOOLS, PARTS["wide"], LISTS)):
            rule = y + 10.5
            xa, xb = (x, x + lw) if end == "right" else (x + lw, x)  # the pointer leaves from xb
            line = f"M{f(px)},{f(py)}L{f(xb)},{f(rule)}H{f(xa)}"
            b.append(f'<path d="{line}" fill="none" stroke="{c["shade"]}" stroke-opacity="0.45" stroke-width="3.4" stroke-linejoin="round"/>')
            if k == 2:  # the dish is sending
                b.append(f'<path d="M{f(xb)},{f(rule)}H{f(xa)}" stroke="{c["hud"]}" stroke-width="1.4"/>'
                         f'<path d="M{f(px)},{f(py)}L{f(xb)},{f(rule)}" fill="none" stroke="{c["hud"]}" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="1 7">'
                         f'<animate attributeName="stroke-dashoffset" values="0;-32" dur="1.6s" repeatCount="indefinite"/></path>')
            else:
                b.append(f'<path d="{line}" fill="none" stroke="{c["hud"]}" stroke-width="1.4" stroke-linejoin="round"/>')
            b.append(pulse(px, py, k) + f'<circle cx="{px}" cy="{py}" r="4.6" fill="{c["hud"]}" stroke="{c["shade"]}" stroke-opacity="0.55" stroke-width="1.6"/>')
            b.append(doc.text(x, y, t, "grotesk", 600, 19, c["hud"]))
            for i, s in enumerate(items):
                b.append(doc.text(x, rule + 23 + i * gap, s, "sans", 500, 15, c["text"]))
        b.append("</g>")
    b.append(edge(doc, w, h))
    doc.add(*b)
    return doc.render("Toolkit", " ".join(f"{t}: {', '.join(i)}." for t, i in TOOLS))


# ---------------------------------------------------------------- the year

def halo(doc: Doc, p: dict) -> str:
    """A soft edge behind small words, so they read on bright sand."""
    col = "#1a0b06" if p["mode"] == "dark" else "#fff8ea"
    return f' paint-order="stroke" stroke="{col}" stroke-opacity="0.5" stroke-width="3" stroke-linejoin="round"'


def year(p: dict, st: dict, phone=False) -> str:
    c = ink(p)
    w, h = (PW, 500) if phone else (W, 410)
    doc = Doc(w, h, p)
    b = [frame(doc, f"year-{tone(p)}{'-phone' if phone else ''}", w, h)]
    deep = 210 if phone else 190
    b.append(fade(doc, c["shade"], 0, 0, 0, deep, [(0, 0.78), (0.55, 0.5), (1, 0)] if p["mode"] == "dark" else [(0, 0.42), (0.55, 0.26), (1, 0)], (0, 0, w, deep)))
    b.append(fade(doc, c["shade"], 0, h - 70, 0, h, [(0, 0), (1, 0.6)], (0, h - 70, w, 70)))
    total = f"{st['total']:,}"
    facts = [(str(st["longest"]), "days in a row, my best"), (str(st["repos"]), "public repos"), (str(st["apps"]), "apps shipped")]
    if phone:
        b.append(doc.text(24, 78, total, "display", 400, 54, c["text"], ls=1))
        b.append(doc.text(26, 104, "contributions in 12 months", "sans", 500, 16, c["text"]))
        for i, (n, s) in enumerate(facts):
            y = 136 + i * 23
            b.append(doc.text(26, y, n, "grotesk", 600, 18, c["hud"]))
            b.append(doc.text(26 + 28, y, s, "sans", 500, 15, c["dim"]))
    else:
        b.append(doc.text(34, 82, total, "display", 400, 58, c["text"], ls=1))
        b.append(doc.text(37, 109, "contributions in the last 12 months", "sans", 500, 16, c["text"]))
        x = w - 34
        for n, s in reversed(facts):
            sw = max(doc.tw(s, "sans", 500, 13.5), doc.tw(n, "display", 400, 25, 0.5))
            b.append(doc.text(x - sw, 62, n, "display", 400, 25, c["text"], ls=0.5))
            b.append(doc.text(x - sw, 83, s, "sans", 500, 13.5, c["dim"]))
            x -= sw + 34
    m = st["marks"]["phone" if phone else "wide"]
    hx = halo(doc, p)
    last = -99.0
    for x, y, s in m["months"]:
        if 8 < x < w - 30 and x - last > (30 if phone else 28):
            b.append(doc.text(x, y, s, "sans", 600, 13 if phone else 12.5, c["text"], extra=hx))
            last = x
    px, py = m["peak"]
    lab = st["peak"]
    lw = doc.tw(lab, "sans", 600, 13.5) + 20
    lx = min(max(px - lw / 2, 12), w - lw - 12)
    top = py - (46 if phone else 40)
    b.append(f'<path d="M{f(px)},{f(py - 4)}V{f(top + 24)}" stroke="{c["text"]}" stroke-width="1.3"/>'
             f'<rect x="{f(lx)}" y="{f(top)}" width="{f(lw)}" height="25" rx="12.5" fill="{c["text"]}"/>'
             + doc.text(lx + 10, top + 17.2, lab, "sans", 600, 13.5, p["inset"]))
    tx, ty = m["today"]  # the rover is parked here
    b.append(f'<circle cx="{f(tx)}" cy="{f(ty - 7)}" r="13" fill="none" stroke="{c["hud"]}" stroke-width="1.4" opacity="0">'
             f'<animate attributeName="r" values="13;30" dur="3s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.95;0" dur="3s" repeatCount="indefinite"/></circle>')
    lab_x = w - 14 if tx + 24 > w - 14 else tx
    b.append(doc.text(lab_x, ty + 21, "today", "sans", 600, 13, c["text"], anchor="end" if lab_x != tx else "middle", extra=hx))
    b += ["</g>", edge(doc, w, h)]
    doc.add(*b)
    return doc.render("The last 12 months, as a desert")


def languages(p: dict, langs, phone=False) -> str:
    w = PW if phone else W
    rows, x, y = [], 0.0, 0
    doc = Doc(w, 10, p)
    size, pad = (15, 24) if phone else (14.5, 36)
    for name, pc in langs:
        lw = 16 + doc.tw(name, "sans", 500, size) + 6 + doc.tw(f"{pc}%", "sans", 400, size) + (18 if phone else 22)
        if x + lw > w - 2 * pad + 18:
            x, y = 0.0, y + 1
        rows.append((x, y, name, pc))
        x += lw
    h = 92 + y * 26
    doc.h = h
    b = [f'<rect width="{w}" height="{h}" rx="10" fill="{p["panel"]}"/>']
    bw, tot, cx = w - 2 * pad, sum(v for _, v in langs) or 1, float(pad)
    cid = doc.clip(pad, 26, bw, 14, 7)
    b.append(f'<g clip-path="url(#{cid})">')
    for name, pc in langs:
        seg = bw * pc / tot
        b.append(f'<rect x="{f(cx)}" y="26" width="{f(max(seg - 2, 1))}" height="14" fill="{lang_color(name, p)}"/>')
        cx += seg
    b.append("</g>")
    for x, r, name, pc in rows:
        yy = 68 + r * 26
        b.append(f'<circle cx="{f(pad + x + 5)}" cy="{yy - 5}" r="5" fill="{lang_color(name, p)}"/>')
        b.append(doc.text(pad + x + 16, yy, name, "sans", 500, size, p["text"]))
        b.append(doc.text(pad + x + 22 + doc.tw(name, "sans", 500, size), yy, f"{pc}%", "sans", 400, size, p["muted"]))
    b.append(edge(doc, w, h))
    doc.add(*b)
    return doc.render("Languages", ", ".join(f"{n} {v}%" for n, v in langs))


# ---------------------------------------------------------------- the stone

QUOTE_JP = "千日の稽古を鍛とし、万日の稽古を錬とす"
QUOTE_EN = ("A thousand days of practice to forge,", "ten thousand days to polish.")


def stone(p: dict, phone=False) -> str:
    w, h = (PW, 300) if phone else (W, 236)
    doc = Doc(w, h, p)
    dark = p["mode"] == "dark"
    t, d = ("#ffe9c8", "#dcbf98") if dark else ("#24170d", "#4a3524")
    b = [frame(doc, f"stone-{tone(p)}{'-phone' if phone else ''}", w, h)]
    y0 = 158 if phone else 124
    b.append(fade(doc, "#140a05" if dark else "#fff6e4", 0, y0, 0, y0 + 46, [(0, 0), (1, 0.66 if dark else 0.5)], (0, y0, w, h - y0)))
    if phone:
        for i, s in enumerate(QUOTE_EN):
            b.append(doc.text(w / 2, 190 + i * 23, s, "grotesk", 500, 17, t, anchor="middle"))
        b.append(doc.text(w / 2, 254, "Miyamoto Musashi", "sans", 600, 14.5, d, anchor="middle"))
        b.append(doc.text(w / 2, 274, "The Book of Five Rings, 1645", "sans", 500, 14, d, anchor="middle"))
    else:
        b.append(doc.text(w / 2, 158, " ".join(QUOTE_EN), "grotesk", 500, 19.5, t, anchor="middle"))
        b.append(doc.text(w / 2, 194, "Miyamoto Musashi, The Book of Five Rings, 1645", "sans", 500, 14, d, anchor="middle"))
    b += ["</g>", edge(doc, w, h)]
    doc.add(*b)
    return doc.render("A line from Miyamoto Musashi, 1645")


# ---------------------------------------------------------------- the last picture

def footer(p: dict, phone=False) -> str:
    c = ink(p)
    w, h = (PW, 330) if phone else (W, 300)
    doc = Doc(w, h, p)
    b = [frame(doc, f"end-{tone(p)}{'-phone' if phone else ''}", w, h)]
    x = 26 if phone else 44
    if phone:
        b.append(fade(doc, c["shade"], 0, 0, 0, 170, [(0, 0.62), (1, 0)], (0, 0, w, 170)))
        b.append(doc.text(x - 2, 62, "ONWARD", "display", 400, 34, c["text"], ls=5))
        for i, s in enumerate(("This whole page is drawn by code,", "and it redraws itself every day.")):
            b.append(doc.text(x, 92 + i * 21, s, "sans", 500, 15.5, c["text"]))
        b.append(arrow(doc, x + doc.tw("See how it is made", "sans", 600, 15) + 23, 142, "See how it is made", c["hud"], 15))
    else:
        b.append(fade(doc, c["shade"], 0, 0, 480, 0, [(0, 0.6), (1, 0)], (0, 0, 480, h)))
        b.append(doc.text(x - 2, 88, "ONWARD", "display", 400, 42, c["text"], ls=7))
        for i, s in enumerate(("This whole page is drawn by code,", "and it redraws itself every day.")):
            b.append(doc.text(x, 122 + i * 23, s, "sans", 500, 16.5, c["text"]))
        b.append(arrow(doc, x + doc.tw("See how it is made", "sans", 600, 15) + 23, 180, "See how it is made", c["hud"], 15))
    b += ["</g>", edge(doc, w, h)]
    doc.add(*b)
    return doc.render("Onward")


# ---------------------------------------------------------------- words for screen readers

ALT = {
    "hero": ("Mazy, freelance developer, aiming for Forward Deployed Engineer. I go where the problem is, build the fix, and stay until it works. "
             "AI and ML student, AWS certified, freelance with BMYTech, Kerala, India. "
             "The picture is a 3D film: a six-wheeled rover drives across sand dunes toward a giant planet with rings, "
             "at dusk in dark mode and in daylight in light mode."),
    "stone": ("Carved into sandstone, with a light passing over it: 千日の稽古を鍛とし、万日の稽古を錬とす. "
              "A thousand days of practice to forge, ten thousand days to polish. Miyamoto Musashi, The Book of Five Rings, 1645."),
    "footer": ("Onward. This whole page is drawn by code, and it redraws itself every day. See how it is made. "
               "The rover rests on a dune under the ringed planet."),
}


def work_alt() -> str:
    return "How I work, in four steps. " + " ".join(f"{i + 1}, {t}: {s}" for i, (t, s) in enumerate(STEPS))


def tools_alt() -> str:
    return ("My toolkit. " + " ".join(f"{t}: {', '.join(i)}." for t, i in TOOLS)
            + " The picture shows the rover from the side with its dish up, in front of the ringed planet.")


SIZES = (("", False), ("-phone", True))


def build_fixed() -> None:
    """The pictures that do not depend on GitHub data."""
    for p in THEMES:
        m = p["mode"]
        for suffix, phone in SIZES:
            write(f"{m}/hero{suffix}.svg", hero(p, phone))
            write(f"{m}/work{suffix}.svg", work(p, phone))
            write(f"{m}/tools{suffix}.svg", tools(p, phone))
            write(f"{m}/stone{suffix}.svg", stone(p, phone))
            write(f"{m}/footer{suffix}.svg", footer(p, phone))
            for key in HEADINGS:
                write(f"{m}/h-{key}{suffix}.svg", heading(p, key, phone))
