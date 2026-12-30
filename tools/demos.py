"""Six small films of the from-scratch projects, drawn from real runs recorded in demos/*.json."""
from __future__ import annotations

import json
import math

from kit import ROOT, Doc, P, blink_dot, f, ramp, shown, steps, strip

DEMOS = ROOT / "demos"
W, H = 408, 200  # the demo window


def _load(name: str) -> dict:
    return json.loads((DEMOS / f"{name}.json").read_text(encoding="utf-8"))


def _tag(doc: Doc, s: str, right: str) -> list[str]:
    p = doc.p
    return [blink_dot(16, 18, 2.6, p["rust"]), doc.text(24, 21.3, s, "mono", 500, 9.5, p["muted"], ls=0.6),
            doc.text(W - 14, 21.3, right, "mono", 400, 9.5, p["muted"], anchor="end", ls=0.3)]


# ---- the solver on the hard sudoku

def sat(doc: Doc) -> list[str]:
    p, d = doc.p, _load("sat")
    n, T, t0, dt = len(d["frames"]), 12.5, 0.5, 0.155
    tf = t0 + n * dt
    gx, gy, c = 16, 14, 19.2
    b = [f'<rect x="{gx}" y="{gy}" width="{f(9 * c)}" height="{f(9 * c)}" fill="{p["panel"]}" rx="2"/>']
    thin = "".join(f"M{f(gx + i * c)},{gy}v{f(9 * c)}M{gx},{f(gy + i * c)}h{f(9 * c)}" for i in range(1, 9) if i % 3)
    bold = "".join(f"M{f(gx + i * c)},{gy}v{f(9 * c)}M{gx},{f(gy + i * c)}h{f(9 * c)}" for i in (0, 3, 6, 9))
    b.append(f'<path d="{thin}" stroke="{p["line"]}"/><path d="{bold}" stroke="{p["line2"]}" stroke-width="1.2"/>')
    pos = lambda i: (gx + (i % 9 + 0.5) * c, gy + (i // 9 + 0.5) * c + 4.6)
    guess: dict[tuple[int, str], list] = {}
    for k, fr in enumerate(d["frames"]):
        for i, ch in enumerate(fr):
            if ch != "." and d["given"][i] == ".":
                sp = guess.setdefault((i, ch), [])
                a, z = t0 + k * dt, t0 + (k + 1) * dt
                if sp and abs(sp[-1][1] - a) < 1e-6:
                    sp[-1][1] = z
                else:
                    sp.append([a, z])
    for i, ch in enumerate(d["given"]):
        x, y = pos(i)
        if ch != ".":
            b.append(doc.text(x, y, ch, "mono", 500, 13, p["text"], anchor="middle"))
    for (i, ch), sp in guess.items():
        x, y = pos(i)
        b.append(doc.text(x, y, ch, "mono", 400, 13, p["hud"], anchor="middle", op=0, inner=shown(sp, T)))
    order = sorted((i for i in range(81) if d["given"][i] == "."), key=lambda i: i % 9 + i // 9)
    for k, i in enumerate(order):
        x, y = pos(i)
        b.append(doc.text(x, y, d["final"][i], "mono", 500, 13, p["teal"], anchor="middle", inner=shown([(tf + k * 0.012, T)], T)))
    # how deep each guess went, and how far it had to jump back
    rx, rw = 206, 186
    b += [blink_dot(rx + 3, 18, 2.6, p["rust"]), doc.text(rx + 11, 21.3, "SEARCHING", "mono", 500, 9.5, p["muted"], ls=0.6)]
    top, bot, mx = 84, 142, max(a for a, _ in d["back"])
    X = lambda k: rx + rw * k / n
    Y = lambda v: bot - (bot - top) * v / mx
    pts = "".join(f"{'M' if k == 0 else 'L'}{f(X(k))},{f(Y(d['back'][k - 1][1] if k else 0))}L{f(X(k + 0.92))},{f(Y(a))}" for k, (a, _) in enumerate(d["back"]))
    cid = doc.uid("w")
    doc.defs.append(f'<clipPath id="{cid}"><rect x="{rx}" y="{top - 6}" width="{rw + 2}" height="{bot - top + 8}">'
                    + ramp("width", [0, t0, tf, T], [0, 0, rw + 2, rw + 2], T) + "</rect></clipPath>")
    b.append(f'<path d="M{rx},{bot + 0.5}h{rw}" stroke="{p["line2"]}"/>')
    b.append(f'<g clip-path="url(#{cid})"><path d="{pts}L{f(X(n))},{bot}L{rx},{bot}Z" fill="{p["hud"]}" opacity="0.14"/>'
             f'<path d="{pts}" fill="none" stroke="{p["hud"]}" stroke-width="1.3" stroke-linejoin="round"/></g>')
    ts = [t0 + k * dt for k in range(n)]
    b.append(strip(doc, rx, 60, [str(k + 1) for k in range(n)], ts, T, "display", 400, 25, p["text"], 74))
    b.append(doc.text(rx + 70, 48, "wrong turns,", "sans", 400, 12.5, p["dim"]))
    b.append(doc.text(rx + 70, 63, "never repeated", "sans", 400, 12.5, p["dim"]))
    b.append(doc.text(rx, 157, "depth of each guess", "mono", 400, 9.5, p["muted"]))
    b.append(f'<g>{shown([(tf, T)], T)}<rect x="{rx}" y="166" width="{rw}" height="21" rx="3" fill="{p["teal"]}" opacity="0.16"/>'
             + doc.text(rx + 9, 180.4, f"SOLVED IN {d['ms']} ms", "mono", 500, 11, p["teal"], ls=0.6) + "</g>")
    return b


# ---- five servers agreeing on one history while things break

def raft(doc: Doc) -> list[str]:
    p, d = doc.p, _load("raft")
    T = d["ms"] / 1000
    cx, cy, R, r = 104, 106, 59, 15
    N = [(cx + R * math.sin(2 * math.pi * k / 5), cy - R * math.cos(2 * math.pi * k / 5)) for k in range(5)]
    S = [(t / 1000, a, term, g) for t, a, term, g in d["states"]]
    S[0] = (0.0,) + S[0][1:]
    ends = [s[0] for s in S[1:]] + [T]

    def spans(test):
        out = []
        for s, e in zip(S, ends):
            if test(s):
                if out and abs(out[-1][1] - s[0]) < 1e-6:
                    out[-1][1] = e
                else:
                    out.append([s[0], e])
        return out
    b = []
    talk = lambda s, i, j: s[1][i] != "X" and s[1][j] != "X" and (not s[3] or s[3][i] == s[3][j])
    for i in range(5):
        for j in range(i + 1, 5):
            ln = f'x1="{f(N[i][0])}" y1="{f(N[i][1])}" x2="{f(N[j][0])}" y2="{f(N[j][1])}"'
            b.append(f'<line {ln} stroke="{p["line"]}"/>')
            b.append(f'<line {ln} stroke="{p["line2"]}" stroke-width="1.3">{shown(spans(lambda s: talk(s, i, j)), T)}</line>')
    # heartbeats from whoever leads to everyone it can reach
    L = [(t / 1000, k) for t, k in d["leader"]]
    lead_at = lambda t: next((k for tt, k in reversed(L) if tt <= t), -1)
    st_at = lambda t: next(s for s in reversed(S) if s[0] <= t)
    t, tr = 0.3, 0.3
    while t < T - tr:
        k = lead_at(t)
        if k >= 0 and lead_at(t + tr) == k:
            for j in range(5):
                if j != k and talk(st_at(t), k, j) and talk(st_at(t + tr), k, j):
                    b.append(f'<circle r="2.3" fill="{p["hud"]}" opacity="0"><animateMotion path="M{P(N[k])}L{P(N[j])}" keyPoints="0;0;1;1" '
                             f'keyTimes="0;{t / T:.4f};{(t + tr) / T:.4f};1" calcMode="linear" dur="{T:g}s" repeatCount="indefinite"/>{shown([(t, t + tr)], T)}</circle>')
        t += 0.62
    for i, (x, y) in enumerate(N):
        b.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="{p["panel"]}" stroke="{p["muted"]}" stroke-width="1.3"/>')
        cand, ld, dead = (spans(lambda s, q=q: s[1][i] == q) for q in "CLX")
        b.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r + 4}" fill="none" stroke="{p["violet"]}" stroke-width="1.5" stroke-dasharray="4 3" opacity="0">{shown(cand, T)}</circle>')
        b.append(f'<g opacity="{1 if i == 1 else 0}">{shown(ld, T)}<circle cx="{f(x)}" cy="{f(y)}" r="{r + 5}" fill="{p["hud"]}" opacity="0.22"/>'
                 f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="{p["hud"]}"/></g>')
        b.append(doc.text(x, y + 4.2, f"n{i + 1}", "mono", 500, 12, p["text"], anchor="middle"))
        b.append(f'<g opacity="0">{shown(ld, T)}' + doc.text(x, y + 4.2, f"n{i + 1}", "mono", 500, 12, p["inset"] if p["mode"] == "dark" else "#fff", anchor="middle") + "</g>")
        b.append(f'<g opacity="0">{shown(dead, T)}<circle cx="{f(x)}" cy="{f(y)}" r="{r + 1}" fill="{p["inset"]}" stroke="{p["rust"]}" stroke-width="1.3" stroke-dasharray="3 3"/>'
                 f'<path d="M{f(x - 5.5)},{f(y - 5.5)}l11,11m0,-11l-11,11" stroke="{p["rust"]}" stroke-width="2.2" stroke-linecap="round"/></g>')
    # who is in charge right now
    def rule(s):
        lead = [i for i in range(5) if s[1][i] == "L"]
        return "leading" if lead else "waiting" if sum(ch != "X" for ch in s[1]) < 3 else "voting"
    for q, tx, col in (("leading", "one leader", p["hud"]), ("voting", "voting for a leader", p["violet"]), ("waiting", "too few left to vote", p["rust"])):
        b.append(f'<g opacity="{1 if q == "leading" else 0}">{shown(spans(lambda s: rule(s) == q), T)}' + doc.text(cx, 192, tx, "mono", 500, 10, col, anchor="middle") + "</g>")
    # what each server has safely stored
    rx, rw = 224, 144
    b.append(doc.text(rx, 40, "ENTRIES SAVED ON EACH SERVER", "mono", 500, 9.5, p["muted"], ls=0.2))
    C = d["commits"]
    mx = max(max(c) for _, c in C)
    for i in range(5):
        y = 58 + i * 18
        w = [f(rw * c[i] / mx) for _, c in C]
        b.append(doc.text(rx, y + 3.6, f"n{i + 1}", "mono", 500, 10.5, p["dim"]))
        b.append(f'<rect x="{rx + 24}" y="{y - 4}" width="{rw}" height="8" rx="2" fill="{p["ghost"]}"/>')
        last = max(range(len(C)), key=lambda k: C[k][1][i])
        b.append(f'<rect x="{rx + 24}" y="{y - 4}" width="{f(rw * C[last][1][i] / mx)}" height="8" rx="2" fill="{p["teal"]}">'
                 + ramp("width", [t / 1000 for t, _ in C] + [T], w + [w[-1]], T) + "</rect>")
    b.append(f'<path d="M224,152h168" stroke="{p["line"]}"/>')
    b += [blink_dot(16, 18, 2.6, p["rust"]), doc.text(24, 21.3, "REAL RUN, SEED 7", "mono", 500, 9.5, p["muted"], ls=0.6)]
    ev = d["events"]

    def say(s):
        s = s.replace(" elected leader for term ", " elected, term ")
        return "split: " + s[10:].replace(",", " ").replace(" | ", " / ") if s.startswith("partition") else s
    b.append(strip(doc, 224, 169, ["starting up"] + [f"{t / 1000:.2f} s" for t, _ in ev], [0] + [t / 1000 for t, _ in ev], T, "mono", 400, 9.5, p["muted"], 168))
    b.append(strip(doc, 224, 185, [""] + [say(s) for _, s in ev], [0] + [t / 1000 for t, _ in ev], T, "mono", 500, 10.8, p["text"], 172))
    return b


# ---- a query's rows flowing through the plan

def sql(doc: Doc) -> list[str]:
    p, d = doc.p, _load("sql")
    T = 9.0
    b = _tag(doc, "REAL QUERY PLAN", "")
    b.append(doc.text(14, 40, "SELECT category, SUM(qty) FROM orders, customers, products", "mono", 400, 9.7, p["dim"]))
    b.append(doc.text(14, 54, "WHERE city = 'Kochi' GROUP BY category", "mono", 400, 9.7, p["dim"]))
    box = lambda x, y, w, a, n, col, t: (
        f'<g>{shown([(t, T)], T)}<rect x="{x}" y="{y - 15}" width="{w}" height="30" rx="4" fill="{p["panel"]}" stroke="{col}" stroke-width="1.1"/>'
        + doc.text(x + w / 2, y - 2.6, a, "mono", 400, 8.8, p["dim"], anchor="middle") + doc.text(x + w / 2, y + 9.6, n, "mono", 500, 11, p["text"], anchor="middle") + "</g>")
    ya, yb, yc = 82, 126, 170

    def flow(x1, y1, x2, y2, rows, t, col):
        mx = (x1 + x2) / 2
        path = f"M{x1},{y1}C{f(mx)},{y1} {f(mx)},{y2} {x2},{y2}"
        sw = 0.9 + 1.25 * math.log10(max(rows, 1))
        return (f'<g>{shown([(t, T)], T)}<path d="{path}" fill="none" stroke="{col}" stroke-width="{f(sw)}" opacity="0.22"/>'
                f'<path d="{path}" fill="none" stroke="{col}" stroke-width="{f(max(1.4, sw * 0.5))}" stroke-dasharray="3 7" stroke-linecap="round">'
                f'<animate attributeName="stroke-dashoffset" values="0;-40" dur="{1.6 if rows > 1000 else 2.4}s" repeatCount="indefinite"/></path></g>')
    a, tl = p["hud"], p["teal"]
    b += [flow(84, ya, 100, ya, 2000, 0.6, a), flow(172, ya, 198, yb - 6, 314, 1.3, tl), flow(84, yb, 198, yb, 20000, 0.6, a),
          flow(84, yc, 268, yb + 6, 300, 2.3, a),
          flow(248, yb, 268, yb, 3211, 2.0, tl)]
    b += [box(14, ya, 70, "customers", "2,000", p["line2"], 0.2), box(14, yb, 70, "orders", "20,000", p["line2"], 0.2),
          box(14, yc, 70, "products", "300", p["line2"], 0.2), box(100, ya, 72, "Kochi only", "314", a, 0.9),
          box(198, yb, 50, "join", "3,211", tl, 1.7), box(268, yb, 50, "join", "3,089", tl, 2.7)]
    # the answer
    x0, mx = 334, max(r[1] for r in d["rows"])
    b.append(flow(318, yb, 332, yb, 3089, 3.1, tl))
    b.append(doc.text(x0, 71, "units sold", "mono", 400, 8.8, p["muted"]))
    for i, (cat, units, _) in enumerate(d["rows"]):
        y, w = 87 + i * 22, 58 * units / mx
        t = 3.5 + i * 0.28
        b.append(f'<g>{shown([(t, T)], T)}<rect x="{x0}" y="{y + 4}" width="{f(w)}" height="5" rx="1.5" fill="{a}">'
                 + ramp("width", [0, t, t + 0.6, T], [0, 0, f(w), f(w)], T) + "</rect>"
                 + doc.text(x0, y, cat, "mono", 400, 9, p["dim"]) + doc.text(W - 14, y, f"{units:,}", "mono", 500, 9, p["text"], anchor="end") + "</g>")
    return b


# ---- a tiny GPT learning to write

def gpt(doc: Doc) -> list[str]:
    p, d = doc.p, _load("gpt")
    T, t0, t1 = 12.5, 0.3, 8.8
    pts = d["points"]
    q = 0.35
    fx = lambda s: (s ** q - 1) / (1500 ** q - 1)
    x0, x1, ya, yb, mx = 16, 392, 38, 104, d["first"]
    XY = [(x0 + (x1 - x0) * fx(s), yb - (yb - ya) * (v - 0.05) / (mx - 0.05)) for s, v in pts]
    tm = lambda s: t0 + (t1 - t0) * fx(s)
    path = "M" + "L".join(P(q_) for q_ in XY)
    b = _tag(doc, "REAL TRAINING RUN", "")
    b.append("".join(f'<path d="M{f(x0 + (x1 - x0) * fx(s))},{ya - 4}V{yb}" stroke="{p["line"]}" stroke-dasharray="2 3"/>' for s in (10, 100, 500, 1500)))
    b.append(f'<path d="M{x0},{yb + 0.5}H{x1}" stroke="{p["line2"]}"/>')
    cid = doc.uid("w")
    doc.defs.append(f'<clipPath id="{cid}"><rect x="{x0 - 2}" y="{ya - 8}" width="{x1 - x0 + 4}" height="{yb - ya + 12}">'
                    + ramp("width", [0, t0, t1, T], [2, 2, x1 - x0 + 4, x1 - x0 + 4], T) + "</rect></clipPath>")
    b.append(f'<g clip-path="url(#{cid})"><path d="{path}L{f(x1)},{yb}L{x0},{yb}Z" fill="{p["hud"]}" opacity="0.13"/>'
             f'<path d="{path}" fill="none" stroke="{p["hud"]}" stroke-width="1.8" stroke-linejoin="round"/></g>')
    ts = [0] + [tm(s) for s, _ in pts[::4]] + [T]
    xs = [XY[0]] + XY[::4] + [XY[-1]]
    b.append(f'<circle cx="{f(XY[-1][0])}" cy="{f(XY[-1][1])}" r="4" fill="{p["text"]}" stroke="{p["inset"]}" stroke-width="1.5">'
             + ramp("cx", ts, [f(a) for a, _ in xs], T) + ramp("cy", ts, [f(c) for _, c in xs], T) + "</circle>")
    sm = [(1, "1"), (60, "60"), (120, "120"), (200, "200"), (500, "500"), (1500, "1500")]
    b.append(strip(doc, W - 14, 21.3, [f"step {k}   error {v:.2f}" for k, v in ((s, min(pts, key=lambda z: abs(z[0] - s))[1]) for s, _ in sm)],
                   [0] + [tm(s) for s, _ in sm[1:]], T, "mono", 500, 9.8, p["dim"], 190, anchor="end"))
    b.append(doc.text(16, 124, "what it writes", "mono", 400, 9.5, p["muted"]))
    for k, (s, key) in enumerate(sm):
        tx = " ".join(d["samples"][key].replace("\n", " ").split())
        if key == "1500":
            tx = tx.replace("The Zen of Python, by Tim Peters ", "")
        ls, cur = [], ""
        for ch in tx:
            cur += ch
            if doc.tw(cur, "mono", 400, 11.3) > 368:
                cut = cur.rsplit(" ", 1)
                if len(cut) == 2 and len(cut[1]) < 22 and cut[0]:
                    ls.append(cut[0]); cur = cut[1]
                else:
                    ls.append(cur[:-1]); cur = ch
                if len(ls) == 3:
                    break
        if len(ls) < 3 and cur.strip():
            ls.append(cur)
        a, z = (0 if k == 0 else tm(s)), (tm(sm[k + 1][0]) if k + 1 < len(sm) else T)
        col = p["teal"] if k == len(sm) - 1 else p["text"] if k > 2 else p["dim"]
        b.append(f'<g opacity="{1 if k == len(sm) - 1 else 0}">{shown([(a, z)], T)}'
                 + "".join(doc.text(16, 144 + i * 17, l, "mono", 400, 11.3, col) for i, l in enumerate(ls[:3])) + "</g>")
    return b


# ---- two commits, stored the way git stores them

def git(doc: Doc) -> list[str]:
    p, d = doc.p, _load("git")
    T = 12.5
    c1, c2 = d["commits"]
    h = lambda s: s[:7]
    t1, t2, t3 = 2.0, 5.6, 9.2
    b = [f'<rect x="0" y="0" width="{W}" height="42" fill="{p["panel"]}"/><path d="M0,42.5H{W}" stroke="{p["line"]}"/>']
    lines = [('$ tinygit commit -m "first commit"', f"[main (root-commit) {h(c1['hash'])}] first commit"),
             ('$ tinygit commit -m "use an f-string"', f"[main {h(c2['hash'])}] use an f-string"),
             ("$ git fsck --strict", "real git agrees: no errors")]
    for k, ((cmd, out), a, z, t) in enumerate(zip(lines, (0, 4.0, 7.8), (4.0, 7.8, T), (t1, t2, t3))):
        w = doc.tw(cmd, "mono", 500, 10.8) + 4
        cid = doc.uid("w")
        doc.defs.append(f'<clipPath id="{cid}"><rect x="12" y="4" width="{f(w)}" height="18">' + ramp("width", [0, a + 0.2, t - 0.3, T], [0, 0, f(w), f(w)], T) + "</rect></clipPath>")
        b.append(f'<g opacity="{1 if k == 2 else 0}">{shown([(a, z)], T)}<g clip-path="url(#{cid})">' + doc.text(14, 17.5, cmd, "mono", 500, 10.8, p["text"]) + "</g>"
                 + f"<g>{shown([(t, z)], T)}" + doc.text(14, 33.5, out, "mono", 400, 10.3, p["teal"] if k == 2 else p["muted"]) + "</g></g>")
    y1, y2, ym = 74, 168, 121
    xc, xt, xs, xb = 44, 146, 248, 350
    lab = lambda x, y, s, hs: doc.text(x, y, s, "mono", 500, 9.4, p["dim"], anchor="middle") + doc.text(x, y + 11.5, hs, "mono", 400, 9.2, p["muted"], anchor="middle")

    def node(kind, x, y, name, hs, t, col):
        s = {"tree": f'<path d="M{x},{y - 11}l10.5,5.5v11l-10.5,5.5l-10.5,-5.5v-11Z" fill="{p["panel"]}" stroke="{col}" stroke-width="1.6"/>',
             "blob": f'<path d="M{x - 8},{y - 11}h11l5,5v17h-16Z" fill="{p["panel"]}" stroke="{col}" stroke-width="1.6"/>',
             "commit": f'<circle cx="{x}" cy="{y}" r="11" fill="{p["panel"]}" stroke="{col}" stroke-width="2"/><circle cx="{x}" cy="{y}" r="4" fill="{col}"/>'}[kind]
        return f"<g>{shown([(t, T)], T)}{s}{lab(x, y + 22, name, hs)}</g>"

    def edge(xa, ya, xz, yz, t, col, dash=""):
        return f'<path d="M{xa},{ya}L{xz},{yz}" stroke="{col}" stroke-width="1.4" fill="none"{dash}>{shown([(t, T)], T)}</path>'
    hud, teal = p["hud"], p["teal"]
    r1, s1 = c1["items"][0], c1["items"][1]
    s2 = c2["items"][1]
    b += [edge(xc + 12, y1, xt - 11, y1, t1 + 0.2, hud), edge(xt + 11, y1, xs - 11, y1, t1 + 0.5, hud), edge(xs + 11, y1, xb - 9, y1, t1 + 0.8, hud),
          edge(xc + 12, y2, xt - 11, y2, t2 + 0.2, teal), edge(xt + 11, y2, xs - 11, y2, t2 + 0.5, teal), edge(xs + 11, y2, xb - 9, y2, t2 + 0.8, teal),
          edge(xc, y2 - 12, xc, y1 + 36, t2 + 0.1, p["muted"], ' stroke-dasharray="3 3"')]
    b.append(f'<path d="M{xt + 9},{y1 + 8}Q{xs - 10},{ym - 6} {xs + 40},{ym - 3}" fill="none" stroke="{hud}" stroke-width="1.4">{shown([(t1 + 0.5, T)], T)}</path>')
    b.append(f'<path d="M{xt + 9},{y2 - 8}Q{xs - 14},{ym + 10} {xs + 40},{ym + 4}" fill="none" stroke="{teal}" stroke-width="1.4">{shown([(t2 + 0.5, T)], T)}</path>')
    b += [node("commit", xc, y1, "commit", h(c1["hash"]), t1, hud), node("tree", xt, y1, "tree", h(c1["tree"]), t1 + 0.3, hud),
          node("tree", xs, y1, "src/", h(s1["hash"]), t1 + 0.6, hud), node("blob", xb, y1, "hello.py", h(s1["child"]["hash"]), t1 + 0.9, hud)]
    b.append(f'<g>{shown([(t1 + 0.7, T)], T)}<path d="M{xs + 42},{ym - 11}h9l5,5v17h-14Z" fill="{p["panel"]}" stroke="{p["text"]}" stroke-width="1.6"/>'
             + doc.text(xs + 63, ym - 1.5, "README.md", "mono", 500, 9.4, p["dim"]) + "</g>")
    b.append(f"<g>{shown([(t1 + 0.7, t2 + 0.7)], T)}" + doc.text(xs + 63, ym + 10, h(r1["hash"]), "mono", 400, 9.2, p["muted"]) + "</g>"
             + f"<g>{shown([(t2 + 0.7, T)], T)}" + doc.text(xs + 63, ym + 10, "stored once", "mono", 400, 9.2, teal) + "</g>")
    # the second row's names sit above it, so nothing falls off the card
    for kind, x, name, hs, t in (("commit", xc, "commit", h(c2["hash"]), t2), ("tree", xt, "tree", h(c2["tree"]), t2 + 0.3),
                                 ("tree", xs, "src/", h(s2["hash"]), t2 + 0.6), ("blob", xb, "hello.py", h(s2["child"]["hash"]), t2 + 0.9)):
        s = {"tree": f'<path d="M{x},{y2 - 11}l10.5,5.5v11l-10.5,5.5l-10.5,-5.5v-11Z" fill="{p["panel"]}" stroke="{teal}" stroke-width="1.6"/>',
             "blob": f'<path d="M{x - 8},{y2 - 11}h11l5,5v17h-16Z" fill="{p["panel"]}" stroke="{teal}" stroke-width="1.6"/>',
             "commit": f'<circle cx="{x}" cy="{y2}" r="11" fill="{p["panel"]}" stroke="{teal}" stroke-width="2"/><circle cx="{x}" cy="{y2}" r="4" fill="{teal}"/>'}[kind]
        b.append(f"<g>{shown([(t, T)], T)}{s}" + doc.text(x, y2 + 23.5, hs, "mono", 400, 9.2, p["muted"], anchor="middle") + "</g>")
    return b


# ---- following bad input to where it does harm

def taint(doc: Doc) -> list[str]:
    p = doc.p
    T, t0, dt = 10.5, 0.8, 0.95
    rows = [("app.py", 21, 'host = request.args.get("host", …)', "host"), ("app.py", 22, "return ping(host)", "host"),
            ("netutils.py", 10, "def ping(host):", "host"), ("netutils.py", 11, "cmd = _build(host)", "host"),
            ("netutils.py", 6, "def _build(host, count=1):", "host"), ("netutils.py", 7, 'return f"ping -c {count} {host}"', "host"),
            ("netutils.py", 12, "with os.popen(cmd) as proc:", "cmd")]
    n = len(rows)
    ts = [t0 + k * dt for k in range(n)]
    b = _tag(doc, "REAL FINDING", "")
    y0, lh = 45, 18.6
    ys = [y0 + i * lh for i in range(n)]
    col = lambda k: p["rust"] if k in (0, n - 1) else p["hud"]
    b.append(f'<path d="M22,{f(ys[0])}V{f(ys[-1])}" stroke="{p["line2"]}" stroke-width="1.4"/>')
    b.append(f'<rect x="20.8" y="{f(ys[0])}" width="2.4" height="{f(ys[-1] - ys[0])}" fill="{p["hud"]}">'
             + ramp("height", [0] + ts + [T], [0] + [f(y - ys[0]) for y in ys] + [f(ys[-1] - ys[0])], T) + "</rect>")
    for k, (fl, no, code, var) in enumerate(rows):
        y = ys[k]
        b.append(f'<rect x="34" y="{f(y - 8.4)}" width="{W - 48}" height="16.8" rx="3" fill="{col(k)}" opacity="0.15">{steps("opacity", [0, ts[k]], [0, 0.15], T)}</rect>')
        b.append(doc.text(40, y + 3.6, f"{fl}:{no}", "mono", 400, 9.6, p["muted"]))
        x = 128
        i = code.index(var) if k else 0
        if k == 5:
            i = code.index("{host}") + 1
        if k == 1:
            i = code.index("(host)") + 1
        if k in (2, 3, 4):
            i = code.index("(host") + 1
        pre, post = code[:i], code[i + len(var):]
        wpre = doc.tw(pre, "mono", 400, 10.6)
        if pre:
            b.append(doc.text(x, y + 3.6, pre, "mono", 400, 10.6, p["dim"], extra=' xml:space="preserve"'))
        wv = doc.tw(var, "mono", 500, 10.6)
        b.append(doc.text(x + wpre, y + 3.6, var, "mono", 500, 10.6, p["dim"]))
        b.append(f"<g>{shown([(ts[k], T)], T)}" + doc.text(x + wpre, y + 3.6, var, "mono", 500, 10.6, col(k)) + "</g>")
        b.append(doc.text(x + wpre + wv, y + 3.6, post, "mono", 400, 10.6, p["dim"], extra=' xml:space="preserve"'))
        b.append(f'<circle cx="22" cy="{f(y)}" r="4.2" fill="{p["inset"]}" stroke="{p["line2"]}" stroke-width="1.4"/>'
                 f'<circle cx="22" cy="{f(y)}" r="4.2" fill="{col(k)}">{shown([(ts[k], T)], T)}</circle>')
    for k, s in ((0, "input"), (n - 1, "shell")):
        b.append(f"<g>{shown([(ts[k], T)], T)}" + doc.text(W - 20, ys[k] + 3.6, s, "mono", 500, 9.4, p["rust"], anchor="end") + "</g>")
    b.append(f'<g>{shown([(ts[-1] + 0.35, T)], T)}<rect x="34" y="173.5" width="{W - 48}" height="18.5" rx="3" fill="{p["rust"]}"/>'
             + doc.text(42, 186.5, "HIGH   command injection, caught across 2 files", "mono", 500, 10.4, "#fff" if p["mode"] == "light" else "#1a0b05") + "</g>")
    return b


WINDOWS = {"cdcl-sat-solver": sat, "raft-kv-simulator": raft, "tiny-sql-engine": sql, "ndgrad": gpt, "git-from-scratch": git, "taintline": taint}
