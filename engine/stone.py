"""Musashi's line, cut into sandstone, with a lamp passing over it.

The stone is a height map: layers, lumps, pits and grain, minus the letters.
Each frame moves the lamp and works out the light and the shadows again.

  python3 engine/stone.py [dusk|day]     writes assets/render/stone-*.avif
"""
from __future__ import annotations

import io
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RENDER = ROOT / "assets" / "render"
_f = TTFont(ROOT / "tools" / "fonts" / "shippori-800-00.woff2")
_f.flavor = None
_b = io.BytesIO()
_f.save(_b)
LETTERS = _b.getvalue()
ONE_LINE = ["千日の稽古を鍛とし、万日の稽古を錬とす"]
TWO_LINES = ["千日の稽古を鍛とし、", "万日の稽古を錬とす"]


class Rock:
    def __init__(self, w: int, h: int, s: float):
        self.w, self.h, self.s, self.rng = w, h, s, np.random.default_rng(11)

    def lumps(self, across, down):
        """Smooth random bumps of about this size, in page pixels."""
        a, d = across * self.s, down * self.s
        g = self.rng.normal(size=(max(2, int(self.h / d) + 3), max(2, int(self.w / a) + 3))).astype(np.float32)
        return cv2.resize(g, (self.w, self.h), interpolation=cv2.INTER_CUBIC)

    def surface(self):
        n = self.lumps
        a = 0.9 * n(260, 26) + 0.7 * n(120, 60) + 0.5 * n(90, 7) + 0.30 * n(14, 9) + 0.17 * n(5, 4) + 0.12 * n(2, 2)
        a += 0.07 * self.rng.normal(size=(self.h, self.w)).astype(np.float32)
        return a - 0.9 * np.clip(n(5, 4) + 0.6 * n(11, 8) - 1.9, 0, 2)

    def letters(self, lines, size, y0, gap):
        """How deep the chisel went, and which pixels it touched."""
        k, s = 3, self.s
        m = Image.new("L", (self.w * k, self.h * k), 0)
        d, fn = ImageDraw.Draw(m), ImageFont.truetype(io.BytesIO(LETTERS), int(size * s * k))
        sp = size * s * k * 0.10
        for i, t in enumerate(lines):
            x = (self.w * k - sum(d.textlength(c, font=fn) for c in t) - sp * (len(t) - 1)) / 2
            for c in t:
                d.text((x, (y0 + i * gap) * s * k), c, font=fn, fill=255, anchor="ls")
                x += d.textlength(c, font=fn) + sp
        a = np.asarray(m)
        far = cv2.distanceTransform((a > 127).astype(np.uint8), cv2.DIST_L2, 5) / k
        small = lambda q: cv2.resize(q, (self.w, self.h), interpolation=cv2.INTER_AREA).astype(np.float32)
        return np.minimum(small(far), 3.4 * s), small(a) / 255


def light(hm, az, el, reach, s):
    """Sunlight on a height map from one direction, with cast shadows."""
    lx, ly = math.cos(az), -math.sin(az)
    gx, gy = cv2.Sobel(hm, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(hm, cv2.CV_32F, 0, 1, ksize=3) / 8
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
    lit = np.clip((-gx * lx - gy * ly) * math.cos(el) * nz + math.sin(el) * nz, 0, 2)
    open_ = np.ones_like(hm)
    for i in range(1, reach + 1):
        r = i * 0.9 * s
        q = cv2.warpAffine(hm, np.float32([[1, 0, -lx * r], [0, 1, -ly * r]]), hm.shape[::-1], flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        open_ = np.minimum(open_, 1 - np.clip((q - hm - r * math.tan(el)) / (0.55 * s), 0, 1))
    return lit * open_


def make(name, W, H, s, lines, size, y0, gap, dusk, frames=120, fps=15):
    rock = Rock(int(W * s), int(H * s), s)
    w, h = rock.w, rock.h
    base = rock.surface() * 0.62 * s
    dep, cov = rock.letters(lines, size, y0, gap)
    hm = base * (1 - 0.55 * cov) * (1 if dusk else 0.8) - dep * (1.05 if dusk else 1.35)
    ao = 1 - 0.62 * np.clip(dep / (3.0 * s), 0, 1) ** 0.7
    tint = rock.lumps(300, 18) * 0.5 + rock.lumps(60, 5) * 0.5
    a, b = ((0.40, 0.275, 0.19), (0.30, 0.20, 0.145)) if dusk else ((0.93, 0.81, 0.62), (0.86, 0.70, 0.49))
    k = np.clip(tint * 0.28 + 0.5, 0, 1)[..., None]
    alb = np.float32(a) * k + np.float32(b) * (1 - k)
    alb *= 1 + 0.05 * rock.rng.normal(size=(h, w, 1)).astype(np.float32)
    amb = light(hm, math.radians(128), math.radians(30 if dusk else 38), 10, s)
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32) / s, np.arange(h, dtype=np.float32) / s)
    vig = 1 - (0.42 if dusk else 0.22) * np.clip(((X / W - .5) * 2) ** 2 * .7 + ((Y / H - .5) * 2) ** 2 * .5, 0, 1)
    lamp, sky = np.float32((1.0, 0.66, 0.34) if dusk else (1.0, 0.90, 0.72)), np.float32((0.55, 0.47, 0.56) if dusk else (1.0, 0.985, 0.96))
    sky_k, lamp_k = (0.62, 2.9) if dusk else (1.2, 0.6)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                            "-c:v", "libsvtav1", "-preset", "4", "-crf", "33", "-g", "999", "-pix_fmt", "yuv420p10le", "-loop", "0", str(RENDER / f"{name}.avif")],
                           stdin=subprocess.PIPE)
    for i in range(frames):
        xb = W * (-0.42 + 1.84 * i / frames)
        beam = np.exp(-((X - xb + (Y - H / 2) * 0.28) / (0.21 * W)) ** 2) * (1 - 0.25 * np.abs(Y / H - .5) * 2)
        lit = light(hm, math.radians(158 - 136 * min(max(xb / W, 0), 1)), math.radians(21 if dusk else 24), 12, s)
        c = alb * (sky * (amb * sky_k * ao * vig)[..., None] + lamp * (lit * beam * lamp_k * (0.35 + 0.65 * ao))[..., None])
        if dusk:  # gold in the grooves: dim in the shade, bright as the lamp passes
            fill = np.clip((dep / s - 0.35) / 0.9, 0, 1)
            fill = (fill * fill * (3 - 2 * fill) * cov)[..., None]
            c *= 1 - 0.62 * (cov[..., None] * (1 - fill))
            sheen = 0.36 + 0.10 * tint + 2.3 * beam * (0.45 + 0.55 * np.clip(lit * 1.6, 0, 1))
            c = c * (1 - 0.93 * fill) + np.float32((0.98, 0.56, 0.185)) * sheen[..., None] * fill
            c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14)
        else:  # old dust in the grooves
            c *= 1 - 0.55 * (np.clip((dep / s - 0.25) / 1.1, 0, 1) * cov)[..., None]
        c = np.clip(c, 0, 1)
        c = np.where(c <= .0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - .055)
        enc.stdin.write((c * 255 + .5).astype(np.uint8)[..., ::-1].tobytes())
    enc.stdin.close()
    enc.wait()


if __name__ == "__main__":
    for tone in sys.argv[1:] or ("dusk", "day"):
        make(f"stone-{tone}", 880, 236, 1.5, ONE_LINE, 35, 112, 0, tone == "dusk")
        make(f"stone-{tone}-phone", 400, 300, 2.0, TWO_LINES, 33, 92, 50, tone == "dusk")
        print(tone, flush=True)
