"""Paints the figure from person.c flat, like a drawing: a few tones, hard edges, thin dark lines, light along the rim."""
from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
AIR, COAT, LINING, HAIR, SKIN, TROUSER, BOOT, STRAP, METAL, GLASS, SHIRT, SCARF = range(12)


def H(s):
    return np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


# for each material: deep shade, shade, light (as they look under plain light)
TONES = {
    COAT: ("#10151e", "#1c2532", "#3b4a60"), LINING: ("#3b1016", "#6d1c22", "#b23a36"), HAIR: ("#0d0f17", "#1a1f2d", "#3f4c69"), SKIN: ("#6b4640", "#b5836c", "#f3cdaa"),
    TROUSER: ("#0d1118", "#171d28", "#2b3545"), BOOT: ("#130f0f", "#261d1b", "#4a3a34"), STRAP: ("#2a1b12", "#51361f", "#916941"), METAL: ("#1a2029", "#46525f", "#b4c3cd"),
    GLASS: ("#2b3238", "#4d5a62", "#8fa3ad"), SCARF: ("#4d1016", "#93201f", "#e2473a"),
}


def shoot(pose: dict, name: str, w: int, h: int, frames=1):
    txt = BUILD / f"{name}.txt"
    txt.write_text("".join(f"{k} {' '.join(map(str, v)) if isinstance(v, (tuple, list)) else v}\n" for k, v in pose.items()))
    subprocess.run([str(BUILD / "person"), str(txt), f"w={w}", f"h={h}", f"frames={frames}", f"out={BUILD / name}"], check=True)
    path = BUILD / f"{name}.gbuf"
    with open(path, "rb") as f:
        w, h, n, c = np.fromfile(f, "<i4", 4)
        for _ in range(n):
            yield np.fromfile(f, "<f4", w * h * c).reshape(h, w, c)
    path.unlink()


class Eye:
    """The same camera as person.c, to turn depth back into places."""

    def __init__(self, pose, w, h):
        cam, look = np.array(pose["CAM"], np.float32), np.array(pose["LOOK"], np.float32)
        self.c = cam
        self.f = (look - cam) / np.linalg.norm(look - cam)
        self.r = np.cross([0, 1, 0], self.f)
        self.r /= np.linalg.norm(self.r)
        self.u = np.cross(self.f, self.r)
        self.foc = h / 2 / np.tan(np.radians(pose.get("FOV", 18)) / 2)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.x, self.y = (xx + .5 - w / 2) / self.foc, (h / 2 - yy - .5) / self.foc
        d = self.f + self.x[..., None] * self.r + self.y[..., None] * self.u
        self.d = d / np.linalg.norm(d, axis=-1, keepdims=True)

    def place(self, z):
        z = np.minimum(z, 100)[..., None]
        return self.c + z * (self.f + self.x[..., None] * self.r + self.y[..., None] * self.u)

    def screen(self, p, w, h):
        q = np.array(p, np.float32) - self.c
        z = q @ self.f
        return w / 2 + q @ self.r / z * self.foc, h / 2 - q @ self.u / z * self.foc


def step(x, a, soft=.02):
    return np.clip((x - a) / soft + .5, 0, 1)


def paint(g, eye: Eye, light: dict, half=True, tones=None):
    """light: ambient tone level, key (direction, colour, threshold), rims (direction, colour, width), lamp (place, colour, power)."""
    z, n, m, fl = g[..., 0], g[..., 1:4], g[..., 4].astype(np.int32), g[..., 5]
    a = (m > 0).astype(np.float32)
    lut = np.zeros((12, 3, 3), np.float32)
    for k, t in {**TONES, **(tones or {})}.items():
        lut[k] = [H(c) for c in t]
    lut = np.where(lut <= .04045, lut / 12.92, ((lut + .055) / 1.055) ** 2.4)
    deep, mid, hi = lut[m, 0], lut[m, 1], lut[m, 2]
    nv = -np.sum(n * eye.d, -1)
    out = np.zeros_like(n)
    # plain light from the sky: tops a little lighter
    amb = np.array(light["ambient"], np.float32)
    up = step(n[..., 1], .35, .12)
    base = deep * (1 - .55 * up[..., None]) + mid * .55 * up[..., None]
    out += base * amb * 3.2
    for d, col, th in light.get("keys", []):
        d = np.array(d, np.float32)
        d /= np.linalg.norm(d)
        l = n @ d
        s1, s2 = step(l, th, .05), step(l, th + .38, .04)
        out += (mid * (s1 * (1 - s2))[..., None] + hi * s2[..., None]) * np.array(col, np.float32)
    if "lamp" in light:
        p, col, power = light["lamp"]
        v = np.array(p, np.float32) - eye.place(z)
        r2 = (v ** 2).sum(-1)
        l = (n * v).sum(-1) / np.sqrt(r2 + 1e-6)
        e = np.clip(l * .82 + .18, 0, 1) * power / (r2 + .035)
        s0, s1, s2 = step(e, .16, .05), step(e, .55, .10), step(e, 1.7, .25)
        grey = lambda c: c * .35 + .65 * c.mean(-1, keepdims=True) * np.array([1.25, .95, .8], np.float32)  # warm light washes the blue out
        gm, gh = grey(mid), grey(hi)
        lit = gm * .8 * s0[..., None] + (gh - gm * .3) * .62 * s1[..., None] + gh * .9 * s2[..., None]
        out += np.maximum(lit, 0) * np.array(col, np.float32)
    # lines where one shape ends and another begins
    zz = np.where(m > 0, z, 0)
    pad = lambda q: (np.roll(q, 1, 0), np.roll(q, 1, 1))
    e = np.zeros_like(z)
    for q in pad(m):
        e = np.maximum(e, ((q != m) & (q > 0) & (m > 0)).astype(np.float32))
    for q in pad(zz):
        e = np.maximum(e, ((np.abs(q - zz) > .018) & (m > 0) & (q > 0)).astype(np.float32))
    for q in (np.roll(n, 1, 0), np.roll(n, 1, 1)):
        e = np.maximum(e, ((np.sum(q * n, -1) < .72) & (m > 0)).astype(np.float32) * .8)
    e = np.maximum(e, 0)
    e = cv2.dilate(e, np.ones((2, 2), np.uint8))
    seam = ((fl > .5) & (m > 0)).astype(np.float32)
    edge_in = cv2.erode(a, np.ones((3, 3), np.uint8))
    out *= (1 - .62 * e)[..., None]
    if (seam > 0).any():
        s = cv2.morphologyEx(seam, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)) * edge_in
        out *= (1 - .35 * s)[..., None]
    # light that catches the outline
    blurred = cv2.GaussianBlur(n * a[..., None], (0, 0), 1.2)
    for d, col, wd in light.get("rims", []):
        d = np.array(d, np.float32)
        d /= np.linalg.norm(d)
        t = np.clip(blurred @ d, 0, 1)
        r = step(1 - nv, 1 - wd, .10) * step(t, .22, .25)
        r = r * (1 - light.get("flat", 0) * step(n[..., 1], .62, .2))  # cloth lying flat is seen edge-on everywhere, so it would shine all over
        out += (np.array(col, np.float32) * (.55 + .45 * hi / (hi.max(-1, keepdims=True) + 1e-6))) * r[..., None]
    if light.get("glass") is not None:
        gl = (m == GLASS)[..., None]
        out = np.where(gl, np.array(light["glass"], np.float32), out)
    rgb = out * a[..., None]
    im = np.dstack([rgb, a])
    if half:
        im = cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA)
    return im  # light is linear, already multiplied by its coverage


STAND = dict(HEAD=(-.012, 1.665, .02), NECK=(-.004, 1.50, 0), CHEST=(0, 1.30, 0), WAIST=(.008, 1.02, 0), HIPL=(-.082, .93, 0), HIPR=(.088, .95, 0), KNEEL=(-.120, .52, .03), KNEER=(.100, .53, 0),
             ANKL=(-.165, .095, -.02), ANKR=(.110, .095, -.02), TOEL=(-.215, .05, .16), TOER=(.140, .05, .17), SHL=(-.182, 1.435, 0), SHR=(.182, 1.430, 0), ELL=(-.300, 1.185, -.07), ELR=(.292, 1.170, -.09),
             HAL=(-.475, 1.060, .06), HAR=(.205, .965, .05), LAMPC=(-.492, .885, .07), FACE=(-.35, -.03, 1), CAM=(0, 1.25, -6), LOOK=(-.20, .90, 0), WIND=(-4.4, .4, .9), BAG=(.175, .93, -.13), COATLEN=.70, FOV=17.9)

LAMP = (1.0, .56, .22)
CITY = dict(ambient=(.30, .36, .46), rims=[((-1, .25, .45), (.42, 1.05, 1.15), .36), ((1, .35, .35), (1.35, .86, .46), .36)], glass=(.55, .34, .16))
MOONLIT = dict(ambient=(.10, .145, .24), keys=[((-.80, .55, -.30), (.13, .20, .34), .42)], rims=[((-1, .5, .2), (.10, .17, .28), .28)], glass=(.02, .03, .045))
WARM = dict(ambient=(.10, .145, .24), keys=[((-.80, .55, -.30), (.06, .095, .16), .42)], rims=[((-1, .5, .2), (.09, .15, .25), .26)], lamp=(STAND["LAMPC"], tuple(1.7 * c for c in LAMP), .17), glass=(5.0, 3.3, 1.5))

# he works on other things than standing on roofs
SIT = dict(HEAD=(0, 1.315, .115), NECK=(0, 1.15, .07), CHEST=(0, .94, .03), WAIST=(0, .66, -.01), HIPL=(-.085, .56, 0), HIPR=(.085, .56, 0), KNEEL=(-.11, .54, .43), KNEER=(.11, .54, .42), ANKL=(-.11, .10, .34), ANKR=(.11, .10, .38),
           TOEL=(-.12, .05, .52), TOER=(.12, .05, .56), SHL=(-.18, 1.085, .06), SHR=(.18, 1.085, .06), ELL=(-.23, .86, .22), ELR=(.23, .86, .22), HAL=(-.10, .815, .46), HAR=(.10, .815, .47), FACE=(0, -.10, 1), WIND=(0, 0, -.35), GUST=.3,
           COATLEN=.50, FLARE=.20, HASBAG=0, SITY=0, HAIRWIND=.6)
RAISE = dict(STAND, HAR=(.43, 1.60, .36), ELR=(.38, 1.33, .15), SHR=(.19, 1.46, .02), LAMPC=(.445, 1.425, .38), HAL=(-.235, .93, .08), ELL=(-.30, 1.16, -.08), FACE=(.55, .06, 1), WIND=(-.5, 0, .1), GUST=.4, HAIRWIND=.4, BAG=(-.19, .92, -.12), COATLEN=.72, SCARFLEN=.62)
CRATE = dict(SIT, HIPL=(-.09, .57, 0), HIPR=(.09, .57, 0), WAIST=(0, .67, -.02), CHEST=(.01, .95, .05), NECK=(.015, 1.15, .12), HEAD=(.03, 1.30, .17), SHL=(-.18, 1.085, .10), SHR=(.19, 1.085, .10), HAL=(-.06, .72, .46), HAR=(.20, .74, .50), ELL=(-.24, .84, .24), ELR=(.28, .86, .24), KNEEL=(-.17, .55, .40), KNEER=(.19, .55, .40),
             ANKL=(-.19, .10, .36), ANKR=(.21, .10, .40), TOEL=(-.22, .05, .54), TOER=(.24, .05, .57), FACE=(.12, -.32, 1), WIND=(-.2, 0, -.2), COATLEN=.52)
WHITECOAT = {COAT: ("#2b3138", "#6f7c86", "#e3e9ea"), LINING: ("#2b3138", "#6f7c86", "#c6d0d3"), HAIR: ("#141216", "#2a2427", "#5a4a45"), TROUSER: ("#14181e", "#2a323c", "#46525f")}


def side(pose: dict, right: bool, dist=6.0, fov=18.0, aim=.80):
    """See him from the side: facing right, or facing left."""
    s = 1 if right else -1
    return dict(pose, CAM=(s * dist, aim + .15, .25), LOOK=(0, aim, .25), FOV=fov)


# the last picture: sitting on the edge of the roof, one hand behind him, a cup in the other
EDGE = dict(STAND, HIPL=(-.09, .105, .02), HIPR=(.09, .105, .02), KNEEL=(-.13, .115, .44), KNEER=(.13, .12, .42), ANKL=(-.14, -.28, .46), ANKR=(.15, -.27, .50), TOEL=(-.15, -.33, .60), TOER=(.16, -.32, .64),
            WAIST=(0, .21, -.03), CHEST=(0, .49, -.01), NECK=(0, .69, .03), HEAD=(-.008, .85, .07), SHL=(-.18, .625, .02), SHR=(.18, .625, .02), ELL=(-.275, .37, -.08), HAL=(-.315, .075, -.15), ELR=(.255, .37, .12), HAR=(.15, .245, .33),
            FACE=(.42, .06, 1), LAMPC=(-.60, .083, -.02), WIND=(-2.0, .3, .3), GUST=.9, COATLEN=.56, FLARE=.30, SITY=0, HASBAG=0, SCARFLEN=.70, HAIRWIND=.8)


def above(g, eye: Eye, y0: float):
    """Drop everything below a height, for example legs that hang behind the edge of a roof."""
    p = eye.place(g[..., 0])
    g = g.copy()
    low = (p[..., 1] < y0) & (g[..., 4] > 0)
    g[low, 4] = 0
    g[low, 0] = 1e9
    return g
