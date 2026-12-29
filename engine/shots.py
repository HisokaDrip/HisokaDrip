"""Every picture of the city, and how to take it.

  python3 engine/shots.py [name ...]      pictures for assets/render/
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import grade as g
import person
import town

HERE = Path(__file__).resolve().parent
BUILD, RENDER = HERE / "build", HERE.parent / "assets" / "render"


def build():
    BUILD.mkdir(exist_ok=True)
    RENDER.mkdir(parents=True, exist_ok=True)
    for n in ("city", "person"):
        exe, src = BUILD / n, HERE / f"{n}.c"
        if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
            subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", str(exe), str(src), "-lm"], check=True)
    big, tall = BUILD / "big.bin", BUILD / "tall.bin"
    if not big.exists():
        town.big_view(big)
        town.big_view(tall, tall=True)
    town.pharmacy(BUILD / "pharmacy.bin")
    town.machine_room(BUILD / "room.bin")
    town.machine_room(BUILD / "room2.bin", open_=True)
    for n, f in town.PLACES.items():
        if not (BUILD / f"{n}.bin").exists():
            f(BUILD / f"{n}.bin")


def shoot(name: str, args: str) -> dict:
    subprocess.run([str(BUILD / "city"), *args.split(), f"out={name}"], cwd=BUILD, check=True)
    d = g.load(BUILD / f"{name}.f32")
    (BUILD / f"{name}.f32").unlink()
    return d


MASTERS = BUILD / "masters"  # the same pictures without loss, so quality can be changed later without filming again


def save(name: str, im: np.ndarray, q=66, sub="4:2:0", speed=3) -> int:
    """im is 0..1, RGB or RGBA."""
    MASTERS.mkdir(exist_ok=True)
    pic = Image.fromarray(g.u8(im) if im.shape[-1] == 3 else np.dstack([g.u8(im[..., :3]), (im[..., 3] * 255 + .5).astype(np.uint8)]))
    pic.save(MASTERS / f"{name}.png", compress_level=1)
    p = RENDER / f"{name}.avif"
    pic.save(p, quality=q, speed=speed, subsampling=sub)
    print(f"{name:26s} {im.shape[1]}x{im.shape[0]}  {p.stat().st_size / 1024:.0f} KB", flush=True)
    return p.stat().st_size


def sheet(name: str, frames: list, cols: int, q=60) -> None:
    """All the frames of a small animation side by side in one picture. The page slides it behind a window, one frame at a time."""
    rows = -(-len(frames) // cols)
    h, w = frames[0].shape[:2]
    big = np.zeros((h * rows, w * cols, 4), np.float32)
    for i, f in enumerate(frames):
        big[i // cols * h:(i // cols + 1) * h, i % cols * w:(i % cols + 1) * w] = f
    save(name, big, q=q)


def curve(y, c):
    """More bite in the middle, the ends stay."""
    return np.clip(y + c * (y - .5) * (1 - (2 * y - 1) ** 2), 0, 1)


def over(back, im, x=0, y=0):
    """Lay light with coverage (already multiplied) on a picture made of light."""
    out = back.copy()
    h, w = im.shape[:2]
    H_, W_ = back.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W_), min(y + h, H_)
    if x1 <= x0 or y1 <= y0:
        return out
    q = im[y0 - y:y1 - y, x0 - x:x1 - x]
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - q[..., 3:]) + q[..., :3]
    return out


def peel(full, back, cover, floor=.012):
    """The layer that turns `back` into `full`: its own pixels, plus the glow around it as thin colour."""
    d = full - back
    need = np.where(d > 0, d / np.maximum(1 - back, 1e-3), -d / np.maximum(back, 1e-3)).max(-1, keepdims=True)
    a = np.clip(np.maximum(cover, np.where(cover > .02, need, np.maximum(need - floor, 0))), 0, 1)
    col = np.where(a > .004, back + d / np.maximum(a, .004), 0)
    return np.dstack([np.clip(col, 0, 1), np.where(a > .004, a, 0)]).astype(np.float32)


# ---------------------------------------------------------------- skies

def night_sky(w, h, hor):
    if h > w:  # on phones: a part of the wide sky, so the clouds and stars keep their size
        wide, x = int(h * 1.6), int(h * 1.6 * .48 - w * .62)
        return tuple(q[:, x:x + w] for q in night_sky(wide, h, hor))
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    e = np.clip((hor - yy) / hor, 0, 1)
    X = g.hexlin
    st, milky = g.stars(w, h, count=int(3400 * w * h / 1760 / 990), band=(.10, .42, .95, -.30) if w > h else (.0, .30, 1.0, -.02))
    c, c2 = g.clouds(w, h, 5, 5, 6, 3)[..., None], g.clouds(w, h, 9, 7, 5, 5)[..., None]
    wisp = np.clip(c * 2.6 - 1.15, 0, 1) * (.35 + .65 * (1 - e))
    clear = np.clip(1 - wisp * 1.4, 0, 1)
    off = X("#1d4a68") * (1 - e) ** 2.6 + X("#0a2340") * ((1 - e) * (1 - (1 - e) ** 2.6)) + X("#030817") * e
    off = off * .95 + (st * (.45 + .55 * e ** .5) * 1.2 + milky[..., None] * X("#7b95c9") * .30) * clear + wisp * X("#2b4a66") * .20
    warm, teal, rose = X("#ff9a5c"), X("#3fb7c4"), X("#c65a7a")
    on = X("#0c2036") * (1 - e) ** 1.4 + X("#04091a") + teal * .10 * (1 - e) ** 3 + rose * .085 * (1 - e) ** 5 + warm * .07 * (1 - e) ** 8
    cl = np.clip(c * 2.4 - .95, 0, 1) * (.55 + .45 * c2)
    on = on + cl * (teal * .11 * (1 - e) ** .8 + rose * .13 * (1 - e) ** 2.2 + warm * .08 * (1 - e) ** 4)
    return off, on


def day_sky(w, h, hor):
    """A bright morning with big soft clouds, for people who read GitHub in the light."""
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    e = np.clip((hor - yy) / hor, 0, 1)
    X = g.hexlin
    sky = X("#f6ece0") * 1.05 * (1 - e) ** 2.2 + X("#9cc3e0") * (1 - (1 - e) ** 2.2)
    c = np.clip(g.clouds(w, h, 5, 3.2, 6, 3)[..., None] * 2.7 - 1.05, 0, 1) * .75
    c2 = np.clip(g.clouds(w, h, 12, 4.5, 6, 5)[..., None] * 2.6 - 1.2, 0, 1) * .30
    sky = sky * (1 - c) + X("#fffdf9") * 1.10 * c
    return sky * (1 - c2) + X("#93a9c0") * c2


DAYLIGHT = "DAY=1 AMB=.98 SKR=.64 SKG=.73 SKB=.88 AIR=.76 AIG=.85 AIB=.94 FOG=1.0 MOON=.60 MAZ=-70 MEL=38 SUR=1.0 SUG=.90 SUB=.76"
DAY_ON = lambda x: curve(g.tone(g.glow(x, .5) * .95, "#22344a", sat=1.16, warm=.12), .32)
DAY_OFF = lambda x: curve(g.tone(g.glow(x, .5) * .95, "#1c2e46", sat=1.12), .34)
NIGHT_ON = lambda x: curve(g.tone(g.glow(x, 1.2) * .92, "#060d18", sat=1.28, warm=.35), .42)
NIGHT_OFF = lambda x: curve(g.tone(g.glow(x, 1.2) * 1.35, "#050c1a", sat=1.18), .30)


# ---------------------------------------------------------------- the roof

def on_the_roof(tall: bool):
    """Where he stands, and the places of his joints in the city."""
    cam, v = town.TALL if tall else town.WIDE, town.camera(tall)
    x, z = v.at(*cam["him"])
    at = np.array([x, town.ROOF_Y + .70, z])
    a = np.radians(cam["yaw"])
    right, ahead = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
    J = lambda k: at + right * person.STAND[k][0] + np.array([0, person.STAND[k][1], 0]) + ahead * person.STAND[k][2]
    rows = [(J(a), J(b), r) for a, b, r in (("HIPL", "KNEEL", .09), ("KNEEL", "ANKL", .07), ("HIPR", "KNEER", .09), ("KNEER", "ANKR", .07), ("WAIST", "CHEST", .15), ("CHEST", "NECK", .16), ("SHR", "ELR", .06), ("ELR", "HAR", .05))]
    rows.append((at + right * -.05 + [0, .45, 0], at + right * .02 + [0, 1.0, 0], .17))  # the coat
    (BUILD / "cast.txt").write_text("".join(" ".join(f"{q:.3f}" for q in (*p, *q_, r)) + "\n" for p, q_, r in rows))
    feet_y = cam["h"] / 2 - np.tan(np.radians(cam["pitch"])) * v.f + (1.95 - .70) / cam["him"][1] * v.f
    return v, J("LAMPC"), (cam["him"][0], feet_y)


def roof(tall=False, spp=64, day=False):
    cam, end = (town.TALL, "-phone") if tall else (town.WIDE, "")
    v, l, feet = on_the_roof(tall)
    S = 2
    w, h = cam["w"] * S, cam["h"] * S
    base = f"town={'tall' if tall else 'big'}.bin w={w} h={h} CY={town.EYE} YAW={cam['yaw']} PITCH={cam['pitch']} HFOV={cam['hfov']} WET=1 {DAYLIGHT if day else 'MAZ=-112 MEL=30 FOG=.85'} GLOW=.62"
    pre = "day-" if day else "hero-"
    F = shoot("F", f"{base} UPTO=23 spp={spp}")
    N = shoot("N", f"{base} UPTO=29 MATTE=24 spp={spp}")
    R = shoot("R", f"{base} UPTO=30 MATTE=30 spp={spp * 2} LAMPX={l[0]:.3f} LAMPY={l[1]:.3f} LAMPZ={l[2]:.3f} LAMPI=1.5 cast=cast.txt")
    hor = .5 - np.tan(np.radians(cam["pitch"])) * v.f / cam["h"]
    s_off, s_on = (day_sky(w, h, hor) * .80, day_sky(w, h, hor)) if day else night_sky(w, h, hor)
    cool, warm = np.array([.78, .92, 1.12], np.float32), np.array([1.06, .98, .95], np.float32)
    on, off = [], []
    if day and not tall:  # the wall that carries his title is painted dark, so the words can be read by day
        wall = g.blur((np.abs(N["ids"] - N["ids"][460, 400]) < 1e-4).astype(np.float32), 1.0)[..., None]
        N["off"] = N["off"] * (1 - wall * np.array([.80, .74, .66], np.float32))
    for i, d in enumerate((F, N, R)):
        k = g.ink(d["ids"], d["depth"], k=.42)
        gap = (1 - d["solid"]) if i == 0 else 0
        a = d["solid"]
        if day:
            on.append(np.dstack([(d["off"] + d["on"] * .32 + s_on * gap) * k, a]))
            off.append(np.dstack([(d["off"] * np.array([.62, .69, .78], np.float32) + s_off * gap + (d["lamp"] * .75 if i == 2 else 0)) * k, a]))
            continue
        on.append(np.dstack([(d["off"] * .5 + d["on"] * warm + s_on * gap) * k, a]))
        off.append(np.dstack([(d["off"] * cool + s_off * gap + (d["lamp"] * 1.15 if i == 2 else 0)) * k, a]))
    out = {}
    for name, L, T in (("on", on, DAY_ON if day else NIGHT_ON), ("off", off, DAY_OFF if day else NIGHT_OFF)):
        f0 = L[0][..., :3]
        f1 = over(f0, L[1])
        f2 = over(f1, L[2])
        p0, p1, p2 = T(f0), T(f1), T(f2)
        # behind the near towers and the roof only a narrow strip can ever show
        hide = cv2.erode((np.maximum(L[1][..., 3], L[2][..., 3]) > .995).astype(np.uint8), np.ones((49, 49), np.uint8))[..., None]
        hide2 = cv2.erode((L[2][..., 3] > .995).astype(np.uint8), np.ones((49, 49), np.uint8))[..., None]
        soft = lambda m: g.blur(m.astype(np.float32), 6)[..., None] if m.ndim == 2 else g.blur(m[..., 0].astype(np.float32), 6)[..., None]
        save(f"{pre}city-{name}{end}", p0 * (1 - soft(hide)), q=70 if name == "on" else 62)
        lay = peel(p1, p0, L[1][..., 3:])
        lay[..., 3:] *= 1 - soft(hide2)
        save(f"{pre}near-{name}{end}", lay, q=64)
        save(f"{pre}roof-{name}{end}", peel(p2, p1, L[2][..., 3:]), q=58)
        out[name] = f2
    if day:  # the lights sit in the same places as at night, so the switches are the same
        cuts(tall, day)
        return
    # which lamp posts and windows belong to which switch
    for kind, d, ids in (("city", F, range(0, 24)), ("near", N, range(24, 30))):
        q = np.stack([cv2.GaussianBlur(d["parts"][..., i], (0, 0), 1.6) for i in ids], -1)
        tot = q.sum(-1, keepdims=True)
        sky = cv2.resize(d["solid"][..., 0], (q.shape[1], q.shape[0]), interpolation=cv2.INTER_AREA)[..., None]
        q = q / (tot + 1e-4 * tot.max())
        for j, i in enumerate(ids):
            m = q[..., j]
            if kind == "city":
                m = m * np.clip(sky[..., 0] * 1.2, 0, 1)
            m = cv2.resize(m, (q.shape[1] // 2, q.shape[0] // 2), interpolation=cv2.INTER_AREA)
            if m.max() < .25 or (m > .3).mean() < .0008:
                continue
            Image.fromarray((np.clip(m * 1.15, 0, 1) * 255).astype(np.uint8), "L").save(BUILD / f"m{i:02d}{end}.png")
        if kind == "city":
            m = cv2.resize(1 - np.clip(sky[..., 0], 0, 1), (q.shape[1] // 2, q.shape[0] // 2), interpolation=cv2.INTER_AREA)
            Image.fromarray((g.blur(m, 2.0).clip(0, 1) * 255).astype(np.uint8), "L").save(BUILD / f"msky{end}.png")
    cuts(tall)
    np.savez_compressed(BUILD / f"roof{end}.npz", on=out["on"].astype(np.float16), off=out["off"].astype(np.float16), feet=np.array(feet))


def cuts(tall=False, day=False):
    """Every switch gets its own cut-out of the lit city. The page shows and hides them, which is much less work for a computer than masks."""
    import json

    pre, end = "day-" if day else "hero-", "-phone" if tall else ""
    path = RENDER / "switches.json"
    boxes = json.loads(path.read_text()) if path.exists() else {}
    mine = boxes["phone" if tall else "wide"] = {}
    read = lambda n: np.asarray(Image.open(MASTERS / f"{n}.png")).astype(np.float32) / 255
    total = 0
    for kind, ids in (("city", [*range(24), "sky"]), ("near", range(24, 30))):
        on = read(f"{pre}{kind}-on{end}")
        h, w = on.shape[:2]
        calm = g.blur(on[..., :3], 14)
        for i in ids:
            name = i if i == "sky" else f"{i:02d}"
            p = BUILD / f"m{name}{end}.png"
            if not p.exists():
                continue
            m = cv2.resize(np.asarray(Image.open(p).convert("L"), np.float32) / 255, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)
            a = m * (on[..., 3] if on.shape[-1] == 4 else 1)
            ys, xs = np.where(a > .035)
            x0, x1, y0, y1 = xs.min() // 2 * 2, min(xs.max() // 2 * 2 + 2, w), ys.min() // 2 * 2, min(ys.max() // 2 * 2 + 2, h)
            a = np.where(a > .02, a, 0)
            im = np.dstack([np.where(a[..., None] > 0, on[..., :3], calm), a])[y0:y1, x0:x1]
            k = .5 if i == "sky" else .6 if kind == "city" else .8  # they are only seen for a second, while the lights flicker
            if tall:
                k = min(1, k * 1.25)
            im = cv2.resize(im, (int(im.shape[1] * k / 2) * 2, int(im.shape[0] * k / 2) * 2), interpolation=cv2.INTER_AREA)
            total += save(f"{pre}s{name}{end}", im, q=50)
            mine[name] = [round(float(q) / 2, 1) for q in (x0, y0, x1 - x0, y1 - y0)]
    print(f"switches{end}: {total // 1024} KB")
    path.write_text(json.dumps(boxes))


def cel(im, T, gain=1.0):
    """A painted figure as plain colour with see-through edges."""
    a = im[..., 3:]
    rgb = np.where(a > .003, im[..., :3] / np.maximum(a, .003), 0)
    k = int(12)  # let the colour run a little past the edge, so no dark line shows
    fill = cv2.dilate(rgb.astype(np.float32), np.ones((3, 3), np.uint8))
    rgb = np.where(a > .6, rgb, fill)
    return np.dstack([np.where(a > .003, T(rgb * gain), 0), a])


FIG_ON = lambda x: curve(g.tone(x * .92, "#060d18", sat=1.28, warm=.35), .42)
DAY_FIG = lambda x: curve(g.tone(x * .95, "#1c2c40", sat=1.18, warm=.1), .34)
FIG_OFF = lambda x: curve(g.tone(x * 1.35, "#050c1a", sat=1.18), .30)


def him(frames=24, fps=8, day=False):
    """Standing in the wind. The same movement is painted twice: city light, and only his lamp."""
    pose = dict(person.STAND, FPS=fps, GUST=1.15)
    w, h = 960, 1080
    eye = person.Eye(pose, w, h)
    lit = dict(person.CITY, lamp=(pose["LAMPC"], tuple(.55 * q for q in person.LAMP), .15), glass=(2.2, 1.35, .6))
    A, B = [], []
    if day:
        soft = dict(ambient=(.62, .70, .82), keys=[((-.55, .85, -.45), (.50, .47, .42), .34)], rims=[((-1, .5, .3), (.62, .74, .86), .26), ((1, .45, .3), (.80, .76, .66), .26)], glass=(.55, .50, .40))
        dim = dict(ambient=(.40, .47, .60), keys=[((-.55, .85, -.45), (.26, .28, .32), .34)], rims=[((-1, .5, .3), (.34, .44, .56), .26)], lamp=(pose["LAMPC"], tuple(1.0 * q for q in person.LAMP), .15), glass=(4.4, 3.0, 1.5))
        for f in person.shoot(pose, "him", w, h, frames):
            A.append(cel(person.paint(f, eye, soft), DAY_FIG).astype(np.float16))
            B.append(cel(person.paint(f, eye, dim), DAY_FIG).astype(np.float16))
    for f in person.shoot(pose, "him", w, h, frames) if not day else ():
        A.append(cel(person.paint(f, eye, lit), FIG_ON).astype(np.float16))
        B.append(cel(person.paint(f, eye, person.WARM), FIG_OFF).astype(np.float16))
    cover = np.max([a[..., 3] for a in A], 0) > .01
    ys, xs = np.where(cover)
    x0, x1, y0, y1 = xs.min() // 2 * 2 - 2, xs.max() // 2 * 2 + 4, ys.min() // 2 * 2 - 2, ys.max() // 2 * 2 + 4
    fx, fy = eye.screen((0, 0, 0), w, h)
    lx, ly = eye.screen(pose["LAMPC"], w, h)
    cut = lambda L: [q[y0:y1, x0:x1].astype(np.float32) for q in L]
    sheet("him-day-on" if day else "him-on", cut(A), 6, q=44)
    sheet("him-day-off" if day else "him-off", cut(B), 6, q=44)
    if day:
        return
    # pixels per metre, where the feet are, where the lamp is
    (RENDER / "him.txt").write_text(f"{eye.foc / 6 / 2:.3f} {fx / 2 - x0:.2f} {fy / 2 - y0:.2f} {lx / 2 - x0:.2f} {ly / 2 - y0:.2f} {x1 - x0} {y1 - y0}\n")


# ---------------------------------------------------------------- small scenes with people in them

class Scene:
    """A set, a camera that keeps walls upright, and the people placed in it."""

    def __init__(self, name, set_, w, h, cam, ppm, dist, at_y=None, extra=""):
        self.name, self.w, self.h, self.cam = name, w, h, np.array(cam, np.float32)
        self.f = ppm * dist                      # so that things `dist` metres away are ppm pixels per metre
        self.shy = 0 if at_y is None else (cam[1] - at_y) / dist  # the height, at that distance, in the middle of the frame
        hf = np.degrees(2 * np.arctan(w / 2 / self.f))
        self.args = f"town={set_}.bin bulbs={set_}.bulbs w={w} h={h} CX={cam[0]} CY={cam[1]} CZ={cam[2]} YAW=0 PITCH=0 HFOV={hf:.4f} SHY={self.shy:.5f} {extra}"
        self.casters, self.people, self.lamp = [], [], None

    def at(self, p):
        q = np.array(p, np.float32) - self.cam
        return self.w / 2 + q[0] / q[2] * self.f, self.h / 2 - (q[1] / q[2] + self.shy) * self.f, q[2]

    def put(self, pose, at, yaw=0.0, tones=None, tall=2.05, light=None, solid=True):
        a = np.radians(yaw)
        R, F, at = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)]), np.array(at, float)
        W_ = lambda q: at + R * q[0] + np.array([0, q[1], 0]) + F * q[2]
        L_ = lambda q: ((q - at) @ R, q[1] - at[1], (q - at) @ F)
        if solid:
            for x, y, rr in (("HIPL", "KNEEL", .09), ("KNEEL", "ANKL", .07), ("HIPR", "KNEER", .09), ("KNEER", "ANKR", .07), ("WAIST", "CHEST", .14), ("CHEST", "NECK", .15), ("NECK", "HEAD", .11), ("SHR", "ELR", .055), ("ELR", "HAR", .045), ("SHL", "ELL", .055), ("ELL", "HAL", .045)):
                self.casters.append((*W_(pose[x]), *W_(pose[y]), rr))
        self.people.append((dict(pose), at, W_, L_, tones, tall, light))
        return W_

    def shoot(self, spp, lamps=()):
        """lamps: (place, power, colour). Each is filmed on its own and added."""
        (BUILD / "cast.txt").write_text("".join(" ".join(f"{q:.3f}" for q in c) + "\n" for c in self.casters[:16]))
        out = None
        for i, (p, k, c) in enumerate(lamps or [((0, -99, 0), 0, (1, 1, 1))]):
            d = shoot(self.name, f"{self.args} spp={spp} cast=cast.txt LAMPX={p[0]:.3f} LAMPY={p[1]:.3f} LAMPZ={p[2]:.3f} LAMPI={k} LAMPR={c[0]} LAMPG={c[1]} LAMPB={c[2]}")
            if out is None:
                out = d
            else:
                out["lamp"] = out["lamp"] + d["lamp"]
        return out

    def draw_people(self, back, lights):
        """lights: function(local place of a point) -> the light the figures are painted with."""
        order = sorted(self.people, key=lambda q: -(q[1][2]))
        for pose, at, W_, L_, tones, tall, light in order:
            mid = tall / 2 - .08
            cam = L_(self.cam.astype(float))
            look = (0.0, mid, .12 if tall < 1.9 else 0.0)
            dist = float(np.linalg.norm(np.array(cam) - np.array(look)))
            fov = 2 * np.degrees(np.arctan(tall / 2 * 1.04 / dist))
            pose = dict(pose, CAM=tuple(cam), LOOK=look, FOV=fov)
            x, y, z = self.at(W_(look))
            ph = int(np.clip(2 * tall * 1.04 * self.f / z, 320, 1300)) // 2 * 2
            pw = int(ph * 1.15) // 2 * 2
            fr = next(person.shoot(pose, "actor", pw, ph, 1))
            im = person.paint(fr, person.Eye(pose, pw, ph), (light or lights)(L_), tones=tones)
            k = (tall * 1.04 * self.f / z) / (ph / 2)
            if abs(k - 1) > .01:
                im = cv2.resize(im, (max(2, round(im.shape[1] * k)), max(2, round(im.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
            back = over(back, im, int(round(x - im.shape[1] / 2)), int(round(y - im.shape[0] / 2)))
        return back


WARMTH = (1.0, .56, .22)
SOFT = lambda x, gain=1.35: curve(g.tone(g.glow(x, 1.25) * gain, "#050c1a", sat=1.18), .30)
BRIGHT = lambda x, gain=.92: curve(g.tone(g.glow(x, 1.25) * gain, "#060d18", sat=1.24, warm=.3), .38)
COOL, NATURAL = np.array([.78, .92, 1.12], np.float32), np.array([1.06, .98, .95], np.float32)


def by_lamp(lamp, power=1.7, reach=.17, moon=1.0, more=None):
    """The light on a figure near a lamp at a place in the set."""
    def f(L_):
        d = dict(ambient=(.10 * moon, .145 * moon, .24 * moon), keys=[((-.8, .55, -.3), (.05 * moon, .08 * moon, .13 * moon), .42)], rims=[((-1, .5, .2), (.09 * moon, .15 * moon, .25 * moon), .26)],
                 lamp=(L_(np.array(lamp, float)), tuple(power * c for c in WARMTH), reach), glass=(5.0, 3.3, 1.5))
        if more:
            d.update(more)
        return d
    return f


def small_sky(w, h, hor, lit=False):
    off, on = night_sky(w, h, hor)
    return on if lit else off


def work(only=None, spp=90, ends=(False, True)):
    """The four steps: land, find, build, stay. Each for a tall panel and for a phone."""
    todo = only or ["land", "find", "build", "stay"]
    for phone in ends:
        end = "-phone" if phone else ""
        w, h = (800, 400) if phone else (560, 800)
        F = 9.0
        if "land" in todo:  # the two of them at the counter, one lamp between them
            s = Scene("land", "pharmacy", w, h, (.0, 1.35, -4.2), 98 if phone else 118, 15.6, 1.95 if phone else 1.42, "WET=1 MAZ=-60 MEL=48 FOG=.3")
            lamp = (0, .92, F + 2.3)
            s.put(person.SIT, (-1.42, 0, F + 2.3), 90, tall=1.62)
            s.put(dict(person.SIT, HASSCARF=0, SEED=4, HAIRWIND=.2, FACE=(0, -.02, 1), HAL=(-.12, .83, .52), HAR=(.12, .83, .40)), (1.42, 0, F + 2.3), -90, tones=person.WHITECOAT, tall=1.62)
            d = s.shoot(spp, [(lamp, 3.0, WARMTH)])
            k = g.ink(d["ids"], d["depth"], near=60, k=.45)
            sky = small_sky(w, h, .5)
            x = (d["off"] * COOL + d["lamp"] + sky * (1 - d["solid"])) * k
            x = s.draw_people(x, by_lamp(lamp, 3.2, .55, .5))
            x = put_lamp(s, x, (0, .76, F + 2.3))
            save(f"work-land{end}", SOFT(x, 1.5), q=62)
        if "find" in todo:  # one red light among a hundred dead ones
            s = Scene("find", "room", w, h, (-.04 if not phone else .15, 1.45, -.7), 128 if phone else 150, 6.1, 1.62 if phone else 1.40)
            to = s.put(person.RAISE, (-.52 if not phone else -.75, 0, 2.9), 8, tall=2.05)
            lamp = to(person.RAISE["LAMPC"])
            d = s.shoot(spp, [(lamp, 1.5, WARMTH)])
            k = g.ink(d["ids"], d["depth"], near=40, k=.5)
            x = (d["off"] * COOL * .55 + d["lamp"] + d["on"] * 1.3) * k
            x = s.draw_people(x, by_lamp(lamp, 1.7, .17, .8))
            save(f"work-find{end}", SOFT(x, 1.45), q=62)
        if "build" in todo:  # a lamp, a laptop, an open cabinet
            s = Scene("build", "room2", w, h, (.26 if not phone else .10, 1.15, -.9), 215 if phone else 235, 4.0, .92 if phone else .50)
            lamp = (-.80, .10, 3.38)
            s.put(person.CRATE, (-.32, 0, 2.98), 4, tall=1.70)
            d = s.shoot(spp, [(lamp, 1.1, WARMTH), ((.92, .68, 3.85), .34, (.42, .85, 1.0))])
            k = g.ink(d["ids"], d["depth"], near=40, k=.5)
            x = (d["off"] * COOL * .55 + d["lamp"] + d["on"] * 1.2) * k
            cold = dict(rims=[((1, .1, .5), (.42, .95, 1.10), .42), ((-1, .2, .3), (.9, .46, .17), .30)])
            x = s.draw_people(x, by_lamp(lamp, 1.7, .22, .8, cold))
            x = put_lamp(s, x, (lamp[0], 0, lamp[2]))
            save(f"work-build{end}", SOFT(x, 1.45), q=62)
        if "stay" in todo:  # the same shop with the lights back; he stands outside a while longer
            s = Scene("stay", "pharmacy", w, h, (-1.22 if not phone else -.75, 1.5, -5.4), 92 if phone else 90, 16.7, 1.75 if phone else 1.45, "WET=1 MAZ=-60 MEL=48 FOG=.3")
            s.put(dict(person.STAND, HAL=(-.30, .90, .02), ELL=(-.27, 1.165, -.05), LAMPC=(-.305, .725, .02), WIND=(-1.6, .2, .4), FACE=(.45, 0, 1), GUST=.7), (-1.52 if not phone else -1.95, 0, -.5), 12, tall=2.05, solid=False,
                  light=lambda L_: dict(ambient=(.14, .18, .25), rims=[((1, .2, .5), (.62, .70, .62), .36), ((-1, .3, .3), (.26, .34, .44), .26)], glass=(.05, .06, .08)))
            s.put(dict(person.SIT, HASSCARF=0, SEED=4, HAIRWIND=.2, FACE=(.5, .02, 1), HAR=(.16, .84, .50)), (1.42, 0, F + 2.3), -90, tones=person.WHITECOAT, tall=1.62,
                  light=lambda L_: dict(ambient=(.55, .58, .56), keys=[((0, 1, .5), (.55, .56, .52), .25)], rims=[]))
            d = s.shoot(spp)
            k = g.ink(d["ids"], d["depth"], near=60, k=.42)
            sky = small_sky(w, h, .5, True)
            x = (d["off"] * 1.2 + d["on"] * NATURAL + (sky * 1.2 + g.hexlin("#12283d") * .8) * (1 - d["solid"])) * k
            x = s.draw_people(x, None)
            save(f"work-stay{end}", BRIGHT(x, .82), q=66)


def work_marks():
    """Places in the four scenes that the page animates: lamps, the red light, the laptop."""
    import json

    out = {}
    for phone in (False, True):
        end = "-phone" if phone else ""
        w, h = (800, 400) if phone else (560, 800)
        S = lambda *a: Scene("", "", w, h, *a)
        land = S((.0, 1.35, -4.2), 98 if phone else 118, 15.6, 1.95 if phone else 1.42)
        find = S((-.04 if not phone else .15, 1.45, -.7), 128 if phone else 150, 6.1, 1.62 if phone else 1.40)
        build_ = S((.26 if not phone else .10, 1.15, -.9), 215 if phone else 235, 4.0, .92 if phone else .50)
        stay = S((-1.22 if not phone else -.75, 1.5, -5.4), 92 if phone else 90, 16.7, 1.75 if phone else 1.45)
        a = np.radians(8)
        l = person.RAISE["LAMPC"]
        him = np.array([-.52 if not phone else -.75, 0, 2.9])
        q = lambda s, p: [round(float(v) / 2, 1) for v in s.at(p)[:2]] + [round(float(s.f / s.at(p)[2]) / 2, 1)]
        out["land" + end] = dict(lamp=q(land, (0, .86, 11.3)))
        out["find" + end] = dict(lamp=q(find, him + np.array([np.cos(a) * l[0] + np.sin(a) * l[2], l[1], -np.sin(a) * l[0] + np.cos(a) * l[2]])), red=q(find, (1.152, 1.737, 5.4)))
        out["build" + end] = dict(lamp=q(build_, (-.80, .10, 3.38)), screen=q(build_, (.92, .646, 3.97)), red=q(build_, (1.152, 1.737, 5.4)))
        out["stay" + end] = dict(tube=q(stay, (0, 2.68, 11.2)), sign=q(stay, (0, 3.4, 8.9)))
    (RENDER / "work.json").write_text(json.dumps(out))
    print(out)


def put_lamp(s: Scene, x, foot):
    """The lamp standing by itself."""
    px, py, z = s.at(foot)
    k = s.f / z
    out = x.copy()
    yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)
    u, v = (xx - px) / k, (py - yy) / k
    metal = ((np.abs(u) < .046) & (v > 0) & (v < .032)) | ((np.abs(u) < .044 - .4 * np.clip(v - .14, 0, 1)) & (v > .132) & (v < .168)) | (np.abs(np.hypot(u, (v - .168) * .8) - .042) < .005) & (v > .168)
    glass = (np.abs(u) < .036) & (v >= .032) & (v <= .132)
    bar = glass & (np.abs(u) < .004)
    out[metal | bar] = np.array([.05, .04, .035])
    out[glass & ~bar] = np.array([6.0, 4.0, 1.8])
    return out


# ---------------------------------------------------------------- the places of the apps

class Cam:
    """The camera of a place: turns points of the set into points of the picture."""

    def __init__(self, w, h, at, yaw, hfov, shy):
        self.w, self.h, self.at, self.yaw, self.shy = w, h, np.array(at, float), np.radians(yaw), shy
        self.f = w / 2 / np.tan(np.radians(hfov / 2))
        self.args = f"w={w} h={h} CX={at[0]} CY={at[1]} CZ={at[2]} YAW={yaw} PITCH=0 HFOV={hfov} SHY={shy}"

    def see(self, x, y, z):
        q = np.array([x, y, z]) - self.at
        d = q[0] * np.sin(self.yaw) + q[2] * np.cos(self.yaw)
        s = q[0] * np.cos(self.yaw) - q[2] * np.sin(self.yaw)
        return self.w / 2 + s / d * self.f, self.h / 2 - (q[1] / d + self.shy) * self.f, d


def film_place(name, cam: Cam, spp, extra="", day=False):
    d = shoot(name, f"town={name}.bin bulbs={name}.bulbs {cam.args} spp={spp} MAZ=-60 MEL=40 {extra} {DAYLIGHT if day else ''}")
    k = g.ink(d["ids"], d["depth"], near=90, k=.40)
    hor = .5 - cam.shy * cam.f / cam.h
    if day:
        return d, (d["off"] + d["on"] * .40 + day_sky(cam.w, cam.h, max(hor, .12)) * (1 - d["solid"])) * k
    sky = night_sky(cam.w, cam.h, max(hor, .12))[1]
    return d, (d["off"] * .6 + d["on"] * NATURAL + sky * 1.15 * (1 - d["solid"])) * k


def skia_shape(w, h, draw, scale=4):
    """Draw with smooth curves, get light and coverage back."""
    import skia

    sf = skia.Surface(w * scale, h * scale)
    c = sf.getCanvas()
    c.clear(skia.ColorTRANSPARENT)
    c.scale(scale, scale)
    draw(c, skia)
    a = sf.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32) / 255
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    return np.dstack([g.lin(np.clip(a[..., :3] / np.maximum(a[..., 3:], 1e-3), 0, 1)) * a[..., 3:], a[..., 3:]]).astype(np.float32)


def walker(px, seed, rim=("#7fd9e8", "#ffb06a"), clear=False):
    """Someone with an umbrella, px pixels per metre, seen from behind."""
    r = np.random.default_rng(seed)
    w, h = int(1.35 * px) + 6, int(2.3 * px) + 6
    lean, stride, tall = r.uniform(-.05, .05), r.uniform(.05, .15), r.uniform(.93, 1.05)

    def draw(c, skia):
        X = lambda x: 3 + (x + .67) * px
        Y = lambda y: h - 3 - y * tall * px
        ink_ = lambda col, a=1.0: skia.Paint(Color=skia.Color(*[int(q * 255) for q in person.H(col)], int(a * 255)), AntiAlias=True)

        def poly(pts, paint_):
            p = skia.Path()
            p.moveTo(X(pts[0][0]), Y(pts[0][1]))
            for q in pts[1:]:
                p.lineTo(X(q[0]), Y(q[1])) if len(q) == 2 else p.quadTo(X(q[0]), Y(q[1]), X(q[2]), Y(q[3]))
            p.close()
            c.drawPath(p, paint_)
            return p
        dark = ["#0a0f18", "#0d1220", "#120f16", "#0b1518"][int(r.integers(4))]
        poly([(-.13, .80), (-.10 - stride, .02), (.0 - stride, .02), (-.01, .78)], ink_("#070a10")); poly([(.02, .78), (.04 + stride * .5, .02), (.14 + stride * .5, .02), (.13, .80)], ink_("#080b12"))
        poly([(-.11, 1.44), (-.25, 1.40, -.25, 1.18), (-.24, .92, -.23, .72), (.0, .66, .23, .72), (.25, .95, .25, 1.18), (.25, 1.40, .11, 1.44)], ink_(dark))
        c.drawOval(skia.Rect(X(-.10), Y(1.70), X(.10), Y(1.44)), ink_("#090b11"))
        for side, col in ((-1, rim[0]), (1, rim[1])):
            p = skia.Path()
            p.moveTo(X(side * .245), Y(1.33)); p.quadTo(X(side * .25), Y(1.0), X(side * .228), Y(.75))
            pn = ink_(col, .75); pn.setStyle(skia.Paint.kStroke_Style); pn.setStrokeWidth(max(.7, px * .016)); c.drawPath(p, pn)
        # the umbrella
        R, top, low = .64, 2.12, 1.64
        p = skia.Path()
        p.moveTo(X(lean - R), Y(low)); p.cubicTo(X(lean - R * .96), Y(top - .05), X(lean - R * .3), Y(top), X(lean), Y(top)); p.cubicTo(X(lean + R * .3), Y(top), X(lean + R * .96), Y(top - .05), X(lean + R), Y(low))
        n = 5
        for k in range(n):
            a, b = lean + R - 2 * R * k / n, lean + R - 2 * R * (k + 1) / n
            p.quadTo(X((a + b) / 2), Y(low + .075), X(b), Y(low))
        p.close()
        c.drawPath(p, ink_("#dcedf3", .46) if clear else ink_(["#0b1019", "#1a0f14", "#0c1620", "#151018"][int(r.integers(4))]))
        pn = ink_("#ffffff" if clear else rim[0], .9 if clear else .55); pn.setStyle(skia.Paint.kStroke_Style); pn.setStrokeWidth(max(.6, px * .012)); c.drawPath(p, pn)
        for k in range(1, n):
            q = skia.Path(); q.moveTo(X(lean), Y(top)); xx = lean - R + 2 * R * k / n; q.quadTo(X(lean + (xx - lean) * .8), Y(top - .06), X(xx), Y(low)); pn.setAlphaf(.38 if clear else .22); c.drawPath(q, pn)
        c.drawLine(X(lean), Y(top + .06), X(lean), Y(top), pn)
    return skia_shape(w, h, draw), 3


def cat(px, rim="#ffb27a"):
    w, h = int(.9 * px), int(.62 * px)

    def draw(c, skia):
        X, Y = (lambda x: w * .42 + x * px), (lambda y: h - 2 - y * px)
        ink_ = lambda col, a=1.0: skia.Paint(Color=skia.Color(*[int(q * 255) for q in person.H(col)], int(a * 255)), AntiAlias=True)
        p = skia.Path()
        p.moveTo(X(-.13), Y(0)); p.cubicTo(X(-.17), Y(.12), X(-.12), Y(.27), X(-.065), Y(.32)); p.cubicTo(X(-.095), Y(.36), X(-.092), Y(.42), X(-.080), Y(.44)); p.lineTo(X(-.074), Y(.515)); p.lineTo(X(-.030), Y(.468)); p.lineTo(X(.030), Y(.468)); p.lineTo(X(.074), Y(.515)); p.lineTo(X(.080), Y(.44))
        p.cubicTo(X(.092), Y(.42), X(.095), Y(.36), X(.065), Y(.32)); p.cubicTo(X(.12), Y(.27), X(.17), Y(.12), X(.13), Y(0)); p.close()
        c.drawPath(p, ink_("#07080d"))
        c.save(); c.clipPath(p, True); q = ink_(rim, .8); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(px * .024); c.drawPath(p, q); c.restore()
    return skia_shape(w, h, draw)


def stand_in(x, im, px, py, mirror=.0):
    """Put a small figure on the ground, with a faint reflection."""
    h, w = im.shape[:2]
    if mirror:
        r = g.blur(im[::-1].copy(), 1.6) * np.linspace(mirror, 0, h, dtype=np.float32)[:, None, None]
        x = over(x, r, int(px - w / 2), int(py))
    return over(x, im, int(px - w / 2), int(py - h))


def homography(src, dst):
    a = []
    for (x, y), (u, v) in zip(src, dst):
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    h = np.linalg.svd(np.array(a, float))[2][-1]
    return (h / h[-1]).reshape(3, 3).tolist()


def apps(only=None, spp=110, day=False):
    import json

    path = RENDER / "apps.json"
    out = json.loads(path.read_text()) if path.exists() else {}
    want = lambda n: not only or n in only
    T = lambda x, gain=.95, bite=.45: curve(g.tone(g.glow(x, 1.3) * gain, "#060c16", sat=1.26, warm=.25), bite)
    pre = "app-"
    if day:  # the same places in the morning
        T = lambda x, gain=.95, bite=.45: curve(g.tone(g.glow(x, .6) * .95, "#1e2f44", sat=1.18, warm=.1), .34)
        pre = "day-"
    rims = ("#dbe8f1", "#fff1dc") if day else ("#7fd9e8", "#ffb06a")
    if want("Strum"):
        for end, cam in (("", Cam(1760, 680, (-6, 1.7, 2), 17, 48, -.086)), ("-phone", Cam(800, 472, (-2, 1.7, 8), 23, 34, -.105))):
            d, x = film_place("crossing", cam, spp, "WET=1 FOG=.55", day)
            r = np.random.default_rng(5)
            spots = [(2.0, 38), (7.5, 44), (10.8, 50), (14.6, 47), (17.5, 56), (5.0, 57), (21, 44), (24.5, 52), (28.5, 58), (12.2, 33), (32, 50), (19.0, 36)] if not end else [(9, 40), (14, 46), (18, 53), (11.5, 52), (21, 43), (25, 55), (15.4, 36)]
            for i, (a, b) in enumerate(sorted(spots, key=lambda q: -q[1])):
                u, v_, z = cam.see(a, 0, b)
                im, pad = walker(cam.f / z, 40 + i, rims, clear=i % 3 == 0)
                x = stand_in(x, im, u, v_ + pad, .30)
            save(f"{pre}Strum{end}", T(x, .80, .5), q=66)
            if day:
                continue
            q = Image.open(HERE / "screens" / "Strum.webp").size
            x0, x1, y0 = 14.0, 38.0, 4.3
            hh = 24.0 * q[1] / q[0]
            cs = [cam.see(a, b, 66.35)[:2] for a, b in ((x0, y0 + hh), (x1, y0 + hh), (x1, y0), (x0, y0))]
            out["Strum" + end] = dict(h=homography([(0, 0), (q[0], 0), (q[0], q[1]), (0, q[1])], [(a / 2, b / 2) for a, b in cs]))
    if want("SpaceGoat"):
        for end, cam in (("", Cam(1760, 680, (0, 2.4, 0), 0, 50.2, -.066)), ("-phone", Cam(800, 472, (7.5, 2.4, 0), 0, 33.0, -.062))):
            d, x = film_place("canal", cam, spp, "WET=1 FOG=.55 SKIP=5", day)
            save(f"{pre}SpaceGoat{end}", T(x), q=66)
            u, v_, z = cam.see(-1.9, 11.4, 71.8)
            out["SpaceGoat" + end] = dict(x=u / 2, y=v_ / 2, r=8.5 * cam.f / z / 2)
    if want("SpaceGoat") and not day:
        im = np.asarray(town.ring().resize((460, 460), Image.LANCZOS)).astype(np.float32) / 255
        lit_ = g.lin(im[..., :3]) * 2.6
        save("wheel", np.dstack([T(lit_ * .95), im[..., 3]]), q=62)
    if want("SpaceGoat-Mobile"):
        cam = Cam(816, 428, (0, 1.115, -.74), 0, 28, .075)
        d = shoot("train", f"town=train.bin bulbs=train.bulbs {cam.args} spp={spp * 3} MATTE=-1 {DAYLIGHT if day else ''}")
        k = g.ink(d["ids"], d["depth"], near=8, k=.35)
        x = (d["off"] * (.95 if day else .5) + d["on"] * np.array([.92, 1.0, 1.08], np.float32) * (.6 if day else 1)) * k
        a = cv2.resize(d["solid"], (816, 428)) if d["solid"].ndim == 2 else d["solid"]
        near = (d["depth"] < 1.6).astype(np.float32)[..., None] * a
        x = np.where(near > .5, x, 0)
        save(pre + "SpaceGoat-Mobile", np.dstack([T(x, 1.05), g.blur(near[..., 0], .6)]), q=66)
        for i in (0, 1):  # the city outside, slightly out of focus
            w, h, per = (1500, 230, 240.0) if i == 0 else (1500, 240, 240.0)
            D = 3000.0
            hf = np.degrees(2 * np.arctan(per / 2 / D))
            low = 6.0 if i == 0 else 0.0
            tall = per * h / w
            c_ = f"w={w} h={h} CX={per / 2} CY={low + tall / 2} CZ={-D} YAW=0 PITCH=0 HFOV={hf:.6f}"
            d = shoot("passing", f"town=passing{i}.bin bulbs=passing{i}.bulbs {c_} spp=40 {DAYLIGHT if day else ''} FOG=0 NEAR=2900" + (" MATTE=1" if i else ""))
            y = d["off"] * .95 + d["on"] * .25 if day else d["off"] * .5 + d["on"] * NATURAL
            pad = 40
            wrap_ = lambda z_: np.concatenate([z_[:, -pad:], z_, z_[:, :pad]], 1)
            y = g.blur(wrap_(y), 2.0 if i == 0 else 3.4)[:, pad:-pad]
            if i == 0:
                y = y + (1 - g.blur(wrap_(d["solid"])[..., 0], 2.0)[:, pad:-pad, None]) * (g.hexlin("#dbe6ee") if day else g.hexlin("#0d2036") * .8)
                if day:
                    y = y * .72 + g.hexlin("#cfdde8") * .28  # morning haze
                save("day-passing0" if day else "passing0", T(y, 1.1), q=50)
            else:
                cov = g.blur(wrap_(d["solid"])[..., 0], 3.0)[:, pad:-pad, None]
                save("day-passing1" if day else "passing1", np.dstack([T(y / np.maximum(cov, .05), 1.0), cov]), q=46)
    if want("Gobble") and not day:  # the alley only has the light of the machine
        cam = Cam(816, 428, (.10, 1.30, 1.7), 0, 41, .075)
        d, x = film_place("alley", cam, spp, "WET=1 FOG=.3")
        u, v_, z = cam.see(.52, 0, 6.6)
        k_ = cam.f / z
        im = cat(k_)
        x = stand_in(x, im, u, v_ + 2, .25)
        save("app-Gobble", T(x, .80, .55), q=66)
        # where the tail starts, and how big the cat is; the page draws the tail so it can move
        out["Gobble"] = dict(tail=[round(float(u - im.shape[1] / 2 + im.shape[1] * .42 + .10 * k_) / 2, 1), round(float(v_ - .035 * k_) / 2, 1), round(float(k_) / 2, 1)])
    if want("RigTune") and not day:  # indoors it looks the same all day
        s = Scene("repair", "repair", 816, 428, (.0, 1.42, -.35), 180, 5.2, 1.44, "")
        pose = dict(person.CRATE, HAL=(-.12, 1.02, .50), HAR=(.16, 1.0, .52), ELL=(-.27, .93, .22), ELR=(.29, .93, .22), HIPL=(-.09, .66, 0), HIPR=(.09, .66, 0), WAIST=(0, .76, -.02), CHEST=(.01, 1.04, .05), NECK=(.015, 1.24, .12), HEAD=(.02, 1.39, .16), SHL=(-.18, 1.175, .10), SHR=(.19, 1.175, .10), KNEEL=(-.17, .62, .40), KNEER=(.19, .62, .40), FACE=(0, -.30, 1))
        s.put(pose, (-1.32, 0, 3.15), 0, tall=1.8)
        d = s.shoot(spp * 2)
        k = g.ink(d["ids"], d["depth"], near=40, k=.45)
        x = (d["off"] * .4 + d["on"] * NATURAL) * k
        x = s.draw_people(x, lambda L_: dict(ambient=(.10, .12, .16), rims=[((1, .3, .5), (.36, .42, .62), .38), ((-.3, 1, .4), (.85, .56, .28), .34)]))
        save("app-RigTune", T(x, 1.0), q=66)
    if want("OptiToggle") and not day:
        cam = Cam(816, 428, (0, 1.42, -.1), 0, 45, -.012)
        d, x = film_place("switches", cam, spp * 2)
        save("app-OptiToggle", T(x, 1.0), q=66)
        leds = []
        for x0 in (-1.45 - .82, -1.45 - 1.64, 1.45, 1.45 + .82):
            for i in range(6):
                for j in range(3):
                    a_, b_, _ = cam.see(x0 + .02 + (36 + 25 * i) / 200 * .75, 2.08 - (46 + 26 * j) / 520 * 2.02, 5.42)
                    if 6 < a_ < 810 and 6 < b_ < 420:
                        leds.append([round(float(a_) / 2, 1), round(float(b_) / 2, 1)])
        out["OptiToggle"] = dict(leds=leds)
    path.write_text(json.dumps(out))


# ---------------------------------------------------------------- the end: morning

def dawn_sky(w, h, hor, sun):
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    e = np.clip((hor - yy) / hor, 0, 1)
    X = g.hexlin
    sky = X("#ffc48a") * 1.2 * (1 - e) ** 5 + X("#f0909a") * .9 * ((1 - e) ** 2 - (1 - e) ** 5) + X("#7d7fc4") * .85 * ((1 - e) ** .9 - (1 - e) ** 2) + X("#2c4a86") * (1 - (1 - e) ** .9)
    c = np.clip(g.clouds(w, h, 5, 7, 6, 3)[..., None] * 2.6 - 1.1, 0, 1)
    c2 = np.clip(g.clouds(w, h, 14, 11, 6, 4)[..., None] * 2.9 - 1.35, 0, 1)
    sky = sky * (1 - c * .32) + c * (X("#ff9d86") * .58 * (1 - e) ** 1.2 + X("#6a6fb0") * .35) + c2 * X("#ffd3b0") * .34 * (1 - e) ** 1.6
    y2, x2 = np.mgrid[0:h, 0:w].astype(np.float32)
    sx, sy = sun
    r2 = ((x2 - sx) / w) ** 2 + ((y2 - sy) / w) ** 2
    halo = np.exp(-r2 / .0035) * 1.1 + np.exp(-r2 / .03) * .55 + np.exp(-(((x2 - sx) / (w * .5)) ** 2 + ((y2 - sy) / (h * .10)) ** 2)) * .5
    disc = np.clip((.0115 * w - np.sqrt(r2) * w) / 1.6 + .5, 0, 1)
    return (sky + X("#ffd49a") * halo[..., None] + disc[..., None] * np.array([7.5, 5.6, 3.4], np.float32)).astype(np.float32), halo[..., None]


MORNING = lambda x: curve(g.tone(g.glow(x, 1.25) * .96, "#171c38", sat=1.14, warm=.2), .32)


def dawn(tall=False, spp=64, frames=16):
    cam, end = (town.TALL, "-phone") if tall else (town.WIDE, "")
    v = town.camera(tall)
    w, h = cam["w"] * 2, cam["h"] * 2
    hor = .5 - np.tan(np.radians(cam["pitch"])) * v.f / cam["h"]
    d = shoot("dawn", f"town={'tall' if tall else 'big'}.bin w={w} h={h} CY={town.EYE} YAW={cam['yaw']} PITCH={cam['pitch']} HFOV={cam['hfov']} spp={spp} DAY=1 AMB=.60 SKR=.46 SKG=.50 SKB=.86 AIR=1.25 AIG=.66 AIB=.50 HOR=170 FOG=1.42 MOON=.46 MAZ=30 MEL=5 SUR=1.8 SUG=.86 SUB=.42 FOGH=70")
    # the sun comes up in a gap between the towers, right where he is looking
    line = np.argmax(d["solid"].reshape(h, w) > .5, 0).astype(np.float32)
    wide = int(.016 * w)
    top = np.array([line[max(0, i - wide):i + wide + 1].min() for i in range(w)])
    lo, hi = (.66, .80) if not tall else (.42, .72)
    col = int(lo * w) + int(np.argmax(top[int(lo * w):int(hi * w)]))
    sun = (float(col), float(np.median(line[col - wide // 2:col + wide // 2 + 1])) - .0025 * w)
    print("sun", sun[0] / w, sun[1] / h, flush=True)
    sky, halo = dawn_sky(w, h, hor, sun)
    k = g.ink(d["ids"], d["depth"], k=.34)
    y2, x2 = np.mgrid[0:h, 0:w].astype(np.float32)
    far = np.clip((d["depth"][..., None] - 300) / 2200, 0, 1) if d["depth"].ndim == 2 else np.clip((d["depth"] - 300) / 2200, 0, 1)
    low = np.exp(-(((x2 - sun[0]) / (w * .40)) ** 2 + ((y2 - hor * h) / (h * .16)) ** 2))[..., None]
    x = (d["off"] + sky * (1 - d["solid"]) + d["on"] * .085) * k
    x = x + g.hexlin("#ffb27e") * low * (.05 + .55 * far)       # the sun shines through the haze
    x = x + g.hexlin("#ffcf9a") * halo * .10
    # him
    pose = dict(person.EDGE, FPS=8)
    pose["LAMPC"] = (.55, .083, -.10) if tall else (-.56, .083, -.03)  # on the phone the roof ends right beside him, so the lamp stands on the other side
    a = np.radians(cam["yaw"])
    px_, pz_ = v.at(cam["him"][0] + (18 if not tall else 6), cam["him"][1] + .02)
    at = np.array([px_, town.ROOF_Y + .70, 4.86 if not tall else 5.22])
    R, F = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
    eye0 = np.array([0, town.EYE, 0])
    cam_l = ((eye0 - at) @ R, eye0[1] - at[1], (eye0 - at) @ F)
    look = (-.12, .50, .0)
    dist = float(np.linalg.norm(np.array(cam_l) - np.array(look)))
    span = 1.62
    pose.update(CAM=tuple(cam_l), LOOK=look, FOV=2 * np.degrees(np.arctan(span / 2 / dist)))
    W_ = at + R * look[0] + np.array([0, look[1], 0]) + F * look[2]
    q = W_ - eye0
    fw = np.array([np.sin(a) * np.cos(np.radians(cam["pitch"])), -np.sin(np.radians(cam["pitch"])), np.cos(a) * np.cos(np.radians(cam["pitch"]))])
    up = np.cross(fw, R)
    depth = q @ fw
    f_ = v.f * 2
    cx, cy = w / 2 + (q @ R) / depth * f_, h / 2 - (q @ up) / depth * f_
    ph = int(2 * span * f_ / depth) // 2 * 2
    pw = int(ph * 1.25) // 2 * 2
    lit = dict(ambient=(.30, .34, .54), rims=[((.55, .35, .60), (1.9, 1.10, .62), .46), ((-1, .4, .3), (.62, .42, .55), .30)], keys=[((0, 1, .25), (.16, .14, .20), .55)], glass=(.26, .20, .20), flat=1)
    ims = []
    for fr in person.shoot(pose, "edge", pw, ph, frames):
        e_ = person.Eye(pose, pw, ph)
        ims.append(person.paint(person.above(fr, e_, .004), e_, lit))
    # a soft shadow falls toward us, away from the sun
    sh = np.zeros((h, w), np.float32)
    cv2.ellipse(sh, (int(cx - .02 * w), int(cy + .50 * f_ / depth)), (int(.34 * f_ / depth), int(.09 * f_ / depth)), 0, 0, 360, 1, -1)
    x = x * (1 - .45 * g.blur(sh, 14)[..., None])
    top = (.16 if tall else .13) * h
    y0, y1 = int(max(0, top)) if not tall else 0, h
    base = MORNING(x)
    cut = (0, int(.105 * h), w, int(.105 * h) + 680) if not tall else (0, 40, w, 40 + 1000)
    save(f"end{end}", base[cut[1]:cut[3], cut[0]:cut[2]], q=66)
    T = lambda z: curve(g.tone(z * .96, "#171c38", sat=1.14, warm=.2), .32)
    cel_ = [cel(im, T).astype(np.float32) for im in ims]
    cover = np.max([c[..., 3] for c in cel_], 0) > .01
    ys, xs = np.where(cover)
    X0, X1, Y0, Y1 = xs.min() // 2 * 2, xs.max() // 2 * 2 + 2, ys.min() // 2 * 2, ys.max() // 2 * 2 + 2
    sheet(f"edge{end}", [c[Y0:Y1, X0:X1] for c in cel_], 4, q=56)
    import json

    path = RENDER / "end.json"
    out = json.loads(path.read_text()) if path.exists() else {}
    e_ = person.Eye(pose, pw, ph)
    q_ = at + R * (.425 if tall else .50) + np.array([0, .003, 0]) + F * -.06 - eye0  # a paper cup on the roof beside him
    mug = (w / 2 + (q_ @ R) / (q_ @ fw) * f_ - cut[0], h / 2 - (q_ @ up) / (q_ @ fw) * f_ - cut[1], f_ / (q_ @ fw))
    ox, oy = cx - pw / 4 - cut[0], cy - ph / 4 - cut[1]
    out["phone" if tall else "wide"] = dict(box=[round(float(q_) / 2, 2) for q_ in (ox + X0, oy + Y0, X1 - X0, Y1 - Y0)], cell=[int(X1 - X0), int(Y1 - Y0)], n=frames, cup=[round(float(z_) / 2, 1) for z_ in mug], sun=[round(float(q_) / 2, 1) for q_ in (sun[0] - cut[0], sun[1] - cut[1])], size=[(cut[2] - cut[0]) // 2, (cut[3] - cut[1]) // 2])
    path.write_text(json.dumps(out))
    c0 = ims[0]
    Image.fromarray(g.u8(MORNING(over(x, c0, int(cx - pw / 4), int(cy - ph / 4)))[cut[1]:cut[3], cut[0]:cut[2]])).save(MASTERS / f"end-check{end}.png")  # only to look at


# ---------------------------------------------------------------- the quote, written with a finger on a fogged window

def disc_blur(x, r):
    n = int(r) * 2 + 1
    yy, xx = np.mgrid[-int(r):int(r) + 1, -int(r):int(r) + 1]
    q = np.hypot(xx, yy)
    k = (np.clip(r - q + .5, 0, 1) * (.72 + .28 * (q / r) ** 4)).astype(np.float32)  # lens discs are a little brighter at the rim
    return cv2.filter2D(x, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)


QUOTE = "千日の稽古を鍛とし、万日の稽古を錬とす"


def window_quote(tall=False):
    import skia

    end = "-phone" if tall else ""
    w, h = (800, 1000) if tall else (1760, 520)
    hdr = np.load(BUILD / "roof.npz")["on"].astype(np.float32)
    src = hdr[60:640, 830:1590] if not tall else hdr[60:640, 1000:1470]
    z = max(w / src.shape[1], h / src.shape[0])
    big = cv2.resize(src, (int(src.shape[1] * z) + 1, int(src.shape[0] * z) + 1), interpolation=cv2.INTER_CUBIC)[-h:, :w]
    big = np.clip(big, 0, 12)
    sharp = disc_blur(big ** 1.35, 9 if not tall else 8) * 1.25          # through the clear strokes: dark night, bright lights
    fog = g.blur(disc_blur(big, 24), 30)
    r = np.random.default_rng(3)
    # letters
    M = np.zeros((h, w), np.float32)
    if tall:
        cols, size = ["千日の稽古を鍛とし、", "万日の稽古を錬とす"], 70
        for c, t_ in enumerate(cols):
            x0 = w * (.64 if c == 0 else .36)
            y = 86 + c * 34
            for ch in t_:
                gl = town.glyph("yuji-boku", ch, size)
                if ch == "、":
                    px, py = int(x0 + size * .22), int(y - size * .10)
                else:
                    px, py = int(x0 - gl.width / 2 + r.uniform(-2, 2)), int(y + (size - gl.height) / 2 + r.uniform(-2, 2))
                a = np.asarray(gl, np.float32) / 255
                M[py:py + a.shape[0], px:px + a.shape[1]] = np.maximum(M[py:py + a.shape[0], px:px + a.shape[1]], a)
                y += size * 1.06 if ch != "、" else size * .5
    else:
        size, x = 82, 78.0
        step_ = (w - 2 * 78) / (len(QUOTE) - .4)
        for ch in QUOTE:
            gl = town.glyph("yuji-boku", ch, size)
            a = np.asarray(gl, np.float32) / 255
            px, py = int(x + (step_ - gl.width) / 2 + r.uniform(-2, 2)) if ch != "、" else int(x + 6), int(176 + (size - gl.height) / 2 + r.uniform(-4, 4)) if ch != "、" else 176 + int(size * .62)
            M[py:py + a.shape[0], px:px + a.shape[1]] = np.maximum(M[py:py + a.shape[0], px:px + a.shape[1]], a)
            x += step_
    M = g.blur(cv2.dilate(M, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (4, 4))), 1.0)
    # water runs down from some of the strokes
    D = np.zeros((h, w), np.float32)
    low = [(x_, np.where(M[:, x_] > .5)[0].max()) for x_ in range(20, w - 20, 9) if (M[:, x_] > .5).any()]
    r.shuffle(low)
    for x_, y_ in low[:15 if not tall else 11]:
        L, wd, xx = r.uniform(40, 190 if not tall else 240), r.uniform(1.5, 2.9), float(x_)
        for t_ in range(int(L)):
            xx += r.normal(0, .16)
            yy = int(y_ + t_)
            if yy < h - 4:
                cv2.circle(D, (int(xx * 16), yy * 16), int(wd * 16 * (.7 + .3 * np.sin(t_ * .11))), 1, -1, cv2.LINE_AA, 4)
        if y_ + L < h - 6:
            cv2.circle(D, (int(xx * 16), int((y_ + L) * 16)), int((wd + 1.7) * 16), 1, -1, cv2.LINE_AA, 4)
    clear = np.clip(np.maximum(M, g.blur(D, .8)), 0, 1)
    # the fog itself: pale, uneven, made of very fine drops
    n1 = g.clouds(w, h, 4, 1.0, 5, 3)
    n2 = r.random((h // 2, w // 2), np.float32)
    n2 = cv2.resize(g.blur(n2, .9), (w, h), interpolation=cv2.INTER_LINEAR)
    grain = (n2 - n2.mean()) / n2.std()
    dens = np.clip(.80 + .22 * (n1 - .5) * 2, .5, .97)
    lumf = fog.mean(-1, keepdims=True)
    mist = g.hexlin("#8ea6b8") * (.50 + .55 * np.clip(lumf / (lumf.mean() * 2.2), 0, 1.3)) + fog * .34
    mist = mist * (1 + .050 * grain[..., None])
    glass = sharp * .06 + mist * dens[..., None] * .92
    view = np.clip(sharp - .05, 0, None) * .52 + g.hexlin("#050c18") * .8
    x = glass * (1 - clear[..., None]) + view * clear[..., None]
    # water piles up along the edges of the strokes and catches light
    gy = cv2.Sobel(g.blur(clear, 1.2), cv2.CV_32F, 0, 1, ksize=3)
    x = x + np.clip(-gy, 0, 1)[..., None] * g.hexlin("#e6f4ff") * .16 - np.clip(gy, 0, 1)[..., None] * .10 * x
    # single drops
    for _ in range(420 if not tall else 260):
        cx, cy, q = r.uniform(0, w), r.uniform(0, h), r.uniform(1.0, 3.6)
        x0, y0, x1, y1 = int(max(cx - 6, 0)), int(max(cy - 6, 0)), int(min(cx + 7, w)), int(min(cy + 7, h))
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        m = np.clip(q - np.hypot(xx - cx, yy - cy) + .5, 0, 1)[..., None]
        s_ = np.clip(1 - np.hypot(xx - cx + q * .3, yy - cy + q * .4) / q * 1.6, 0, 1)[..., None]
        x[y0:y1, x0:x1] = x[y0:y1, x0:x1] * (1 - .55 * m) + m * (view[y0:y1, x0:x1] * .5 + s_ * .55)
    # darker toward the foot, where the words go
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    x = x * (1 - .55 * np.clip((yy - .55) / .45, 0, 1))
    save(f"quote{end}", curve(g.tone(g.glow(np.maximum(x, 0), .8) * .95, "#0a1420", sat=1.2), .28), q=62)


def making():
    """Two pictures for README.md in this folder: how the city and the person come together."""
    import colorsys

    z = np.load(BUILD / "roof.npz")
    on, off = z["on"].astype(np.float32), z["off"].astype(np.float32)
    h, w = on.shape[:2]
    lights = np.maximum(on - off * .55, 0)
    lum = lights.mean(-1, keepdims=True)
    grid = np.zeros_like(on)
    for i in range(30):
        p = BUILD / f"m{i:02d}.png"
        if p.exists():
            m = cv2.resize(np.asarray(Image.open(p).convert("L"), np.float32) / 255, (w, h), interpolation=cv2.INTER_CUBIC)[..., None]
            grid += np.array(colorsys.hsv_to_rgb((i * .381) % 1, .72, 1.0), np.float32) * m * (.05 + np.minimum(lum * 1.6, 1.6))
    four = [NIGHT_OFF(off), NIGHT_ON(lights), curve(g.tone(g.glow(grid, .8) * .8, "#060a12", sat=1.1), .3), NIGHT_ON(on)]
    half = lambda x: cv2.resize(x, (w // 2 - 4, h // 2 - 4), interpolation=cv2.INTER_AREA)
    out = np.zeros((h, w, 3), np.float32) + np.array([.05, .067, .09], np.float32)
    for k, x in enumerate(four):
        y0, x0 = (k // 2) * (h // 2 + 4), (k % 2) * (w // 2 + 4)
        out[y0:y0 + h // 2 - 4, x0:x0 + w // 2 - 4] = half(x)
    save("making-city", out, q=58)
    pose = dict(person.STAND, FPS=8, GUST=1.15)
    pw, ph = 880, 1080
    eye = person.Eye(pose, pw, ph)
    f_ = list(person.shoot(pose, "making", pw, ph, 6))[5]
    bones = [("HEAD", "NECK"), ("NECK", "CHEST"), ("CHEST", "WAIST"), ("NECK", "SHL"), ("SHL", "ELL"), ("ELL", "HAL"), ("NECK", "SHR"), ("SHR", "ELR"), ("ELR", "HAR"), ("WAIST", "HIPL"), ("HIPL", "KNEEL"), ("KNEEL", "ANKL"), ("ANKL", "TOEL"), ("WAIST", "HIPR"), ("HIPR", "KNEER"), ("KNEER", "ANKR"), ("ANKR", "TOER"), ("HAL", "LAMPC")]
    back = np.zeros((ph // 2, pw // 2, 3), np.float32) + np.array([.030, .046, .072], np.float32)
    one = np.zeros((ph, pw, 3), np.float32)
    xy = lambda k: tuple(int(q * 16) for q in eye.screen(pose[k], pw, ph))
    for a, b in bones:
        cv2.line(one, xy(a), xy(b), (.30, .72, .80), 5, cv2.LINE_AA, 4)
    for k in {q for b in bones for q in b}:
        cv2.circle(one, xy(k), (16 if k == "HEAD" else 9) * 16, (1.0, .70, .36), -1, cv2.LINE_AA, 4)
    one = cv2.resize(one, (pw // 2, ph // 2), interpolation=cv2.INTER_AREA)
    solid = (f_[..., 4:5] > 0).astype(np.float32)
    two = cv2.resize((f_[..., 1:4] * np.array([.5, .5, -.5]) + .5).astype(np.float32) * solid, (pw // 2, ph // 2), interpolation=cv2.INTER_AREA) + back * (1 - cv2.resize(solid, (pw // 2, ph // 2), interpolation=cv2.INTER_AREA)[..., None])
    lit = dict(person.CITY, lamp=(pose["LAMPC"], tuple(.55 * q for q in person.LAMP), .15), glass=(2.2, 1.35, .6))
    three, last = (over(back, cel(person.paint(f_, eye, l_), T)) for l_, T in ((lit, FIG_ON), (person.WARM, FIG_OFF)))
    show = [np.where(one.max(-1, keepdims=True) > .02, one, back), two, three, last]
    gap = np.zeros((ph // 2, 8, 3), np.float32) + np.array([.05, .067, .09], np.float32)
    save("making-person", np.concatenate([q for x in show for q in (x[:, 40:-40], gap)][:-1], 1), q=60)


def marks():
    """Where the train, the cars and the red warning lights are in the picture."""
    out = {}
    for tall in (False, True):
        cam, v = town.TALL if tall else town.WIDE, town.camera(tall)
        base = f"town={'tall' if tall else 'big'}.bin w={cam['w']} h={cam['h']} CY={town.EYE} YAW={cam['yaw']} PITCH={cam['pitch']} HFOV={cam['hfov']} UPTO=23"

        def ask(pts):
            r = subprocess.run([str(BUILD / "city"), *base.split(), "probe=1"], cwd=BUILD, input="".join(f"{a} {b} {c}\n" for a, b, c in pts), text=True, capture_output=True, check=True)
            return [tuple(float(q) for q in l.split()) for l in r.stdout.splitlines()]
        rail = [(x, 10.9, 615.0) for x in range(-200, 1400, 20)]
        line = [(p[0], p[1]) for p in ask(rail) if -60 < p[0] < cam["w"] + 60]
        raw = np.fromfile(BUILD / ("tall.bin" if tall else "big.bin"), "<i4", 8)
        dt = np.dtype([("f", "<f4", 6), ("style", "<i4"), ("seed", "<u4"), ("part", "<i4"), ("tex", "<i4"), ("q", "<f4", 3)])
        with open(BUILD / ("tall.bin" if tall else "big.bin"), "rb") as f:
            f.seek(32 + 12)
            rec = np.fromfile(f, dt, raw[0])
        tops = [r for r in rec if r["style"] in (1, 3, 4, 5, 6) and r["f"][5] > 165 and r["part"] < 24]
        pts, seen = [], []
        for r_ in tops:
            x0, x1, z0, z1, _, y1 = r_["f"]
            pts += [(x0 + .4, y1 + 1.2, z0 + .4), (x1 - .4, y1 + 1.2, z0 + .4)]
        for (x, y, z), p in zip(pts, ask(pts)):
            if p[3] and 0 < p[0] < cam["w"] and p[1] > 4 and all(abs(p[0] - q[0]) > 13 or abs(p[1] - q[1]) > 22 for q in seen):
                seen.append(p[:2])
        mx, mz = v.at(*((222, 1720) if tall else (566, 1720)))
        mast = [p[:2] for p in ask([(mx, y, mz) for y in (384, 340, 266, 180)])]
        out["phone" if tall else "wide"] = dict(rail=line, red=[(round(a, 1), round(b, 1)) for a, b in seen][:16], mast=mast)
    import json

    (RENDER / "hero.json").write_text(json.dumps(out))
    print({k: (len(q["rail"]), len(q["red"])) for k, q in out.items()})


if __name__ == "__main__":
    build()
    names = sys.argv[1:]
    for n, f in {"roof": roof, "roof-phone": lambda: roof(True), "him": him, "marks": marks, "work": work, "work-marks": work_marks, "apps": apps,
                 "roof-day": lambda: roof(day=True), "roof-day-phone": lambda: roof(True, day=True), "him-day": lambda: him(day=True), "apps-day": lambda: apps(day=True),
                 "quote": window_quote, "quote-phone": lambda: window_quote(True), "dawn": dawn, "dawn-phone": lambda: dawn(True), "making": making}.items():
        if not names or n in names:
            f()
