"""Every shot on the page, and how to take it.

  python3 engine/film.py stills [name ...]   pictures for assets/render/
  python3 engine/film.py film [name ...]     the four header films (about half an hour each on two cores)
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import terrain

HERE = Path(__file__).resolve().parent
BUILD, RENDER = HERE / "build", HERE.parent / "assets" / "render"
LAND = "ter=dunes.f32 x0=660"

# The header: a drone follows the rover. The land repeats every 256 m, so the film can loop forever.
WIDE = "w=1320 h=660 pel=4.7 pr=10.9 paz=17"
TALL = "w=720 h=880 fov=44 yaw=-1 pitch=6.6 paz=8.5 pel=6.6 pr=11.8 rx=4.2 rdist=36 camh=4.8"
LOOP = f"{LAND} frames=360 sec=12"

AIR = f"{LAND} free=1 rx=0 mast=0 fogk=.35 sec=1000 yaw=-90"
END = f"{LAND} free=1 rx=0 mast=0 sec=24 rvz=187 pel=8"
KIT = "ter=dunes.f32 free=1 flat=0 kit=1 rx=0 mast=0 sec=24 x0=86.74 rvz=40 ax=15.76 ay=17.92 az=40 yaw=-90 saz=8 pr=13"
APP = "ter=dunes.f32 slab=1 mast=0"
CARD = "w=816 h=428 fov=40 rover=0"

# name: (dusk and day settings, dusk only, day only)
SHOTS = {
    "film-{}-still": (f"{LOOP} {WIDE} f0=0 f1=1", "", "sel=19"),
    "film-{}-phone-still": (f"{LOOP} {TALL} f0=0 f1=1", "", "sel=19"),
    "air-{}": (f"{AIR} w=1320 h=450 fov=46 ax=112 ay=92 az=122 pitch=-35 rvz=168", "sel=8", "sel=17"),
    "air-{}-phone": (f"{AIR} w=800 h=500 fov=36 ax=100 ay=88 az=96 pitch=-38 rvz=118", "sel=8", "sel=17"),
    "kit-{}": (f"{KIT} w=1320 h=630 fov=48 pitch=3.2 paz=-97 pel=11", "sel=7.5", "sel=24"),
    "kit-{}-phone": (f"{KIT} w=800 h=560 fov=27 pitch=1.2 paz=-93 pel=8.2", "sel=7.5", "sel=24"),
    "end-{}": (f"{END} w=1320 h=450 fov=50 ax=-10 ay=12.2 az=155 yaw=-1.5 pitch=7.5 paz=20 pr=11.5", "sel=9 saz=62", "sel=21"),
    "end-{}-phone": (f"{END} w=800 h=660 fov=42 ax=-6 ay=11 az=155 yaw=0 pitch=11 paz=12 pr=11", "sel=9 saz=62", "sel=21"),
    "app-Strum-{}": (f"{APP} tex=Strum.tex w=1320 h=510 x0=880 fov=50 cz=90 cam=0 camh=3.2 yaw=0 pitch=4.4 sw=21 spx=9.6 spz=136 syaw=10 stilt=4 rvz=128 rx=-5 paz=2.5 pel=14.2 pr=6.6", "", "sel=19"),
    "app-Strum-{}-phone": (f"{APP} tex=Strum.tex w=800 h=472 x0=880 fov=32 cz=92 cam=3 camh=3.4 yaw=2 pitch=2.6 sw=20 spx=5.2 spz=138 syaw=8 stilt=4 rvz=128 rx=-3.2 paz=0 pel=11.8 pr=4.6", "", "sel=19"),
    "app-SpaceGoat-{}": (f"{APP} tex=SpaceGoat.tex w=1320 h=510 x0=660 fov=50 cz=4 cam=0 camh=3.4 yaw=0 pitch=4.0 sw=20.6 spx=9.8 spz=50 syaw=-16 stilt=4 rvz=40 rx=-4.8", "", "sel=19"),
    "app-SpaceGoat-{}-phone": (f"{APP} tex=SpaceGoat.tex w=800 h=472 x0=660 fov=40 cz=6 cam=3 camh=3.6 yaw=2 pitch=4.6 sw=19 spx=6.4 spz=50 syaw=-10 stilt=4 rvz=34 rx=-2.6", "", "sel=19"),
    "app-SpaceGoat-Mobile-{}": (f"{APP} {CARD} tex=SpaceGoat-Mobile.tex x0=700 cz=150 cam=-2 camh=3.4 yaw=3 pitch=5.2 sw=6.1 spx=1.6 spz=183 syaw=16 stilt=5 srad=.9 sbz=.22 sth=.55 sink=1.2", "", "sel=19"),
    "app-Gobble-{}": (f"{APP} {CARD} tex=Gobble.tex x0=200 cz=40 cam=0 camh=3.6 yaw=0 pitch=2.4 sw=14.6 spx=1.0 spz=76 syaw=20 stilt=4", "", "sel=19"),
    "app-RigTune-{}": (f"{APP} {CARD} tex=RigTune.tex x0=880 cz=90 cam=0 camh=3.2 yaw=0 pitch=3.6 sw=15.4 spx=0.6 spz=124 syaw=-20 stilt=4", "", "sel=19"),
    "app-OptiToggle-{}": (f"{APP} {CARD} tex=OptiToggle.tex x0=560 cz=200 cam=0 camh=3.2 yaw=0 pitch=5.0 sw=15.2 spx=-.3 spz=236 syaw=18 stilt=4", "", "sel=19"),
}


def prepare() -> Path:
    BUILD.mkdir(exist_ok=True)
    RENDER.mkdir(parents=True, exist_ok=True)
    if not (BUILD / "dunes.f32").exists():
        terrain.dunes(BUILD / "dunes.f32")
    if not (BUILD / "streaks.f32").exists():
        terrain.streaks(BUILD / "streaks.f32")
    for f in (HERE / "screens").glob("*.webp"):  # screenshots, as plain pixels for the engine
        im = Image.open(f).convert("RGB")
        with open(BUILD / f"{f.stem}.tex", "wb") as t:
            np.array(im.size, np.int32).tofile(t)
            np.asarray(im).tofile(t)
    exe = BUILD / "engine"
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", str(exe), str(HERE / "engine.c"), "-lm"], check=True)
    return exe


def still(exe: Path, name: str, tone: str, spp: int = 64) -> None:
    both, dusk, day = SHOTS[name]
    out = name.format(tone)
    args = f"{both} {dusk if tone == 'dusk' else day + ' day=1'} spp={spp} out={out}.rgb48".split()
    subprocess.run([str(exe), *args], cwd=BUILD, check=True, stderr=subprocess.DEVNULL)
    size = {k: int(v) for k, v in (a.split("=") for a in args if a[:2] in ("w=", "h="))}
    raw = BUILD / f"{out}.rgb48"
    a = np.fromfile(raw, np.uint16).reshape(size["h"], size["w"], 3)
    raw.unlink()
    sharp = name.startswith("app-")
    Image.fromarray((a / 257 + 0.5).astype(np.uint8)).save(RENDER / f"{out}.avif", quality=72 if sharp else 68, speed=3,
                                                            subsampling="4:4:4" if sharp else "4:2:0")
    print(out, (RENDER / f"{out}.avif").stat().st_size // 1024, "KB", "black", round(float((a.sum(-1) == 0).mean()), 4), flush=True)


def film(exe: Path, names: list[str]) -> None:
    for tone, light in (("dusk", "day=0"), ("day", "day=1 sel=19")):
        for end, view, spp in (("", WIDE, 6), ("-phone", TALL, 5)):
            if names and f"film-{tone}{end}" not in names:
                continue
            size = "x".join(a[2:] for a in view.split()[:2])
            cam = subprocess.Popen([str(exe), *f"{LOOP} {view} {light} f0=0 f1=360 spp={spp} out=-".split()], cwd=BUILD, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", size, "-r", "30", "-i", "-",
                            "-c:v", "libsvtav1", "-preset", "4", "-crf", "32", "-g", "999", "-pix_fmt", "yuv420p10le", "-loop", "0",
                            str(RENDER / f"film-{tone}{end}.avif")], stdin=cam.stdout, check=True)


if __name__ == "__main__":
    what, names = (sys.argv[1] if len(sys.argv) > 1 else "stills"), sys.argv[2:]
    engine = prepare()
    if what == "film":
        film(engine, names)
    else:
        for n in SHOTS:
            if not names or any(k in n for k in names):
                for t in ("dusk", "day"):
                    still(engine, n, t)
