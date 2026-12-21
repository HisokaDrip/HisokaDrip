"""The year as a desert.

Every day with commits becomes a pile of sand, taller on busier days, with a
gentle side to the wind and a steep side away from it. This builds that height
map, parks the rover at today, films it with the engine, and works out where
the labels go.
"""
from __future__ import annotations

import datetime as dt
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import terrain

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
NX, NZ, C = 2048, 4096, 0.125          # 256 x 512 m
CX, Z0, WEEK, DAY = 128.0, 88.0, 2.0, 6.4
TOP = 12.5                              # height of the busiest day


def height(c, mx):
    return 0.0 if c <= 0 else 0.8 + (TOP - 0.8) * (c / mx) ** 0.62


def spot(i, n_weeks):
    w, r = divmod(i, 7)
    return CX + (w - (n_weeks - 1) / 2) * WEEK, Z0 + (6 - r) * DAY


def landscape(days, base_f32: Path, out: Path):
    b = np.fromfile(base_f32, np.float32).reshape(1024, 4096)[:, 600:600 + NX + 256] * 0.5
    k = np.linspace(0, 1, 256, dtype=np.float32) ** 2 * (3 - 2 * np.linspace(0, 1, 256, dtype=np.float32))
    b = np.concatenate([b[:, NX:NX + 256] * (1 - k) + b[:, :256] * k, b[:, 256:NX]], 1)
    b = np.tile(b, (4, 1))
    x, z = (np.arange(NX) * C).astype(np.float32), (np.arange(NZ) * C).astype(np.float32)
    X, Zm = np.meshgrid(x, z)
    ss = lambda a, c_, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (c_ - a), 0, 1))
    n = math.ceil(len(days) / 7)
    half = n * WEEK / 2
    # calm sand where the year lies, and in front of it; full dunes behind and at the sides
    calm = (1 - ss(140, 200, Zm)) * (1 - ss(half + 8, half + 46, np.abs(X - CX)))
    base = float(np.median(b))
    h = base + (b - base) * (1 - 0.86 * calm) + ss(150, 260, Zm) * (1 - ss(420, 505, Zm)) * 1.5
    mx = max((c for _, c in days), default=1) or 1
    piles = np.zeros_like(h)
    wx, wz = -0.894, -0.447
    for i, (_, c) in enumerate(days):
        hi = height(c, mx)
        if hi <= 0:
            continue
        px, pz = spot(i, n)
        R = hi / 0.5 + 1
        x0, x1, z0, z1 = (max(0, int((v) / C)) for v in (px - R, px + R, pz - R, pz + R))
        dx, dz = X[z0:z1, x0:x1] - px, Zm[z0:z1, x0:x1] - pz
        d = np.hypot(dx, dz) + 1e-4
        lee = (dx * wx + dz * wz) / d                       # +1 downwind
        s = 0.86 + 0.55 * ss(-0.45, 0.7, lee)              # gentle upwind, steep downwind
        piles[z0:z1, x0:x1] = np.maximum(piles[z0:z1, x0:x1], hi - s * d)
    # the wind rounds the very tips and feet
    for _ in range(2):
        for ax in (0, 1):
            piles = (np.roll(piles, 1, ax) + 2 * piles + np.roll(piles, -1, ax)) / 4
    h = h + piles
    h -= h.min() - 0.5
    h.astype(np.float32).tofile(out)
    return h, n, mx


def camera(w, hpx, fov, ax, ay, az, yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    f = np.array([math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p)])
    r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r); u = np.cross(f, r)
    th = math.tan(math.radians(fov) / 2)
    o = np.array([CX + ax, ay, az])

    def project(q):
        d = np.asarray(q, float) - o
        k = d @ f
        return ((d @ r) / k / th * 0.5 + 0.5) * w, (0.5 - (d @ u) / k / th * w / hpx * 0.5) * hpx
    return project


VIEWS = {
    "": dict(w=880, h=410, scale=1.5, fov=58, ax=40, ay=29, az=-30, yaw=-18, pitch=-2.2),
    "-phone": dict(w=400, h=500, scale=2, fov=47, ax=40, ay=28, az=-18, yaw=-11, pitch=3.2),
}
LIGHT = {"dusk": "day=0 saz=-58 sel=5.5 fogk=2.0", "day": "day=1 saz=-58 sel=14 fogk=1.2"}


def marks(days, h, view):
    """Screen positions, in page pixels, for the months, the busiest day and today."""
    v = VIEWS[view]
    pr = camera(v["w"], v["h"], v["fov"], v["ax"], v["ay"], v["az"], v["yaw"], v["pitch"])
    n = math.ceil(len(days) / 7)
    g = lambda x, z: float(h[int(z / C) % NZ, int(x / C) % NX])
    months, seen = [], None
    front = Z0 - 7.5
    for i in range(0, len(days), 7):
        m = days[i][0][:7]
        if seen is not None and m != seen:
            x, _ = spot(i, n)
            sx, sy = pr((x, g(x, front), front))
            months.append([round(float(sx), 1), round(float(sy), 1), dt.date.fromisoformat(m + "-01").strftime("%b")])
        seen = m
    if len(months) > 2:                                                         # keep the month names on one straight line
        slope, start = np.polyfit([m[0] for m in months], [m[1] for m in months], 1)
        for m in months:
            m[1] = round(float(start + slope * m[0]), 1)
    k = max(range(len(days)), key=lambda j: (days[j][1], j))
    x, z = spot(k, n); peak = pr((x, g(x, z), z))
    x, z = today_spot(days); today = pr((x, g(x, z), z))
    return dict(months=months, peak=[round(float(a), 1) for a in peak], today=[round(float(a), 1) for a in today])


def today_spot(days):
    """Where the rover is parked: in front of today."""
    return spot(len(days) - 1, math.ceil(len(days) / 7))[0] + 3.2, Z0 - 7.5


def command(engine: Path, ter: Path, tone: str, view: str, spp: int, out: Path, days, scale=None) -> list[str]:
    v = VIEWS[view]; s = scale or v["scale"]
    x, z = today_spot(days)
    bend = 2 * math.pi * z / (NZ * C)                    # the engine's route winds a little; undo that here
    rx = x - CX - 1.7 * math.sin(bend + 0.6) - 0.6 * math.sin(2 * bend + 2)
    a = (f"ter={ter} free=1 flat=0 x0={CX} w={int(v['w'] * s)} h={int(v['h'] * s)} spp={spp} fov={v['fov']} ax={v['ax']} ay={v['ay']} az={v['az']} "
         f"yaw={v['yaw']} pitch={v['pitch']} rx={rx:.2f} rvz={z} mast=0 pr=0.5 paz=80 sec=1000 {LIGHT[tone]} out={out}")
    return [str(engine), *a.split()]

def film(days, out: Path, spp: int = 40) -> dict:
    """Make year-dusk, year-day and their phone versions in out, and return the label positions."""
    BUILD.mkdir(exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    base, streaks, ground, engine = BUILD / "dunes.f32", BUILD / "streaks.f32", BUILD / "year.f32", BUILD / "year-engine"
    if not base.exists():
        terrain.dunes(base)
    if not streaks.exists():
        terrain.streaks(streaks)
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", f"-DNX={NX}", f"-DNZ={NZ}", f"-DC0={C}f",
                    "-o", str(engine), str(HERE / "engine.c"), "-lm"], check=True)
    h, *_ = landscape(days, base, ground)
    for tone in LIGHT:
        for view, v in VIEWS.items():
            raw = BUILD / "year.rgb48"
            subprocess.run(command(engine, ground, tone, view, spp, raw, days), cwd=BUILD, check=True, stderr=subprocess.DEVNULL, timeout=1200)
            w, ht = int(v["w"] * v["scale"]), int(v["h"] * v["scale"])
            a = np.fromfile(raw, np.uint16).reshape(ht, w, 3)
            if a.mean() < 3000 or (a.sum(-1) == 0).mean() > 0.01:
                raise RuntimeError(f"the {tone}{view} picture came out dark")
            Image.fromarray((a / 257 + 0.5).astype(np.uint8)).save(out / f"year-{tone}{view}.avif", quality=66, speed=4)
            raw.unlink()
    return {"wide": marks(days, h, ""), "phone": marks(days, h, "-phone")}


if __name__ == "__main__":
    import json
    print(film(json.load(open(sys.argv[1])), Path(sys.argv[2])))
