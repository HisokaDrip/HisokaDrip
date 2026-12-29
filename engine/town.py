"""Lays out the city that city.c films: streets, buildings, signs, lamps, and which part of the power grid each one hangs on."""
from __future__ import annotations

import io
import math
import os
import random
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OFFICE, CORRIDOR, BALCONY, RIBBON, GLASS, HOTEL, BLANK, ROOFBOX, RAIL, LAMP, SHOP, FLOOR, PAINT, NEON, SHUTTER, TILE = range(1, 17)
SIGN, CUTSIGN, LATTICE, SCREEN = 20, 21, 22, 23
FRONT, LEFT, RIGHT, BACK = 4, 1, 2, 8  # which sides of a sign show the picture: -z, -x, +x, +z


# ---------------------------------------------------------------- letters

# the letters on signs and walls: npm packages, see README.md in this folder
FONT_ROOT = Path(os.environ.get("FONTS", HERE / "node_modules")) / "@fontsource"


@lru_cache(None)
def _files(fam: str, wt: int):
    out = []
    for f in sorted((FONT_ROOT / fam / "files").glob(f"*-{wt}-normal.woff2")):
        t = TTFont(f)
        cm = set(t.getBestCmap())
        t.flavor = None
        b = io.BytesIO()
        t.save(b)
        out.append((cm, b.getvalue()))
    if not out:
        raise FileNotFoundError(fam)
    return out


@lru_cache(None)
def font(fam: str, wt: int, ch: str, size: int):
    for cm, data in _files(fam, wt):
        if ord(ch) in cm:
            return ImageFont.truetype(io.BytesIO(data), size)
    raise KeyError(f"{fam} has no {ch}")


def glyph(fam: str, ch: str, size: int, wt: int = 400) -> Image.Image:
    """One letter, white on nothing, cut to its ink."""
    ft = font(fam, wt, ch, size)
    im = Image.new("L", (size * 2, size * 2), 0)
    ImageDraw.Draw(im).text((size // 2, size // 3), ch, font=ft, fill=255)
    return im.crop(im.getbbox()) if im.getbbox() else im


def rgba(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def sign_tex(text: str, fam: str, bg: str, fg: str, across=False, cell=72, tube=False, border=None) -> Image.Image:
    """A shop sign, one character per square, running down (or across)."""
    n = len(text)
    w, h = (cell * n + 20, cell + 20) if across else (cell + 16, cell * n + 20)
    im = Image.new("RGBA", (w, h), rgba(bg))
    d = ImageDraw.Draw(im)
    if border:
        d.rectangle([3, 3, w - 4, h - 4], outline=rgba(border), width=4)
    for i, ch in enumerate(text):
        if ch == "ー" and not across:
            g = glyph(fam, ch, int(cell * .84)).rotate(90, expand=True)
        else:
            g = glyph(fam, ch, int(cell * .84))
        cx, cy = (10 + cell * (i + .5), h / 2) if across else (w / 2, 10 + cell * (i + .5))
        at = (int(cx - g.width / 2), int(cy - g.height / 2))
        if tube:
            soft = Image.new("L", im.size, 0)
            soft.paste(g, at)
            glow = soft.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * .55))
            im.paste(Image.new("RGBA", im.size, rgba(fg)), (0, 0), glow)
            edge = Image.fromarray(np.asarray(soft.filter(ImageFilter.MaxFilter(5))).astype(np.int16).__sub__(np.asarray(soft.filter(ImageFilter.MinFilter(5))).astype(np.int16)).clip(0, 255).astype(np.uint8))
            im.paste(Image.new("RGBA", im.size, tuple(int(c + (255 - c) * .55) for c in rgba(fg)[:3]) + (255,)), (0, 0), edge)
        else:
            im.paste(Image.new("RGBA", g.size, rgba(fg)), at, g)
    return im


WORDS = ["電気", "修理", "珈琲", "喫茶", "薬局", "書店", "酒場", "鍵", "時計", "写真", "工具", "銭湯", "ラーメン", "カラオケ", "ホテル", "駐車場", "歯科", "映画", "旅館", "食堂",
         "中華", "整体", "麻雀", "花", "寿司", "焼鳥", "古着", "楽器", "レコード", "印刷", "設計室", "質", "居酒屋", "宿", "眼鏡", "模型", "本", "夜間受付", "二階", "地下"]
LOOKS = [("#c8231c", "#fff4e6", 0), ("#f4f1e8", "#c2211b", 0), ("#f4f1e8", "#1c2836", 0), ("#0e6b63", "#f2fff9", 0), ("#f0b323", "#20160a", 0), ("#173a6a", "#ffe08a", 0), ("#0a0c12", "#ff5147", 1),
         ("#0a0c12", "#4fe3ea", 1), ("#0a0c12", "#ffbe55", 1), ("#0a0c12", "#ff6fa8", 1), ("#0a0c12", "#7dffc4", 1), ("#1f7a43", "#ffffff", 0), ("#e9e9e4", "#0d5fa8", 0)]
FACES = ["dela-gothic-one", "rocknroll-one", "zen-antique", "yuji-boku"]


@lru_cache(None)
def street_signs() -> tuple:
    rng = random.Random(4)
    out = []
    for i, w in enumerate(WORDS):
        bg, fg, tube = LOOKS[(i * 5 + rng.randrange(3)) % len(LOOKS)]
        out.append(sign_tex(w, FACES[rng.choice([0, 0, 1, 2, 3])], bg, fg, tube=bool(tube), border=fg if rng.random() < .3 else None))
    return tuple(out)


@lru_cache(None)
def posters() -> tuple:
    """Big advertising boards. All made up: a word, a shape, a colour."""
    out = []
    sets = [("夜", "#10243f", "#f6f3ea", "#ff5a3c"), ("灯", "#ffb43a", "#1a130a", "#fff3d8"), ("朝", "#e9f3f5", "#0f4a5c", "#ff7a4d"), ("光", "#0a1420", "#5ff0ea", "#ffffff"), ("音", "#d8262a", "#fff2df", "#140707"),
            ("水", "#0d5f7a", "#e8fbff", "#7fe6ff"), ("星", "#1b1440", "#ffe9a8", "#ff7fb0"), ("旅", "#f3efe4", "#b3201c", "#22313f")]
    for i, (w, a, b, c) in enumerate(sets):
        im = Image.new("RGBA", (384, 216), rgba(a))
        d = ImageDraw.Draw(im)
        if i % 3 == 0:
            d.ellipse([180, -40, 460, 240], fill=rgba(c))
        elif i % 3 == 1:
            for k in range(7):
                d.rectangle([200 + k * 28, 0, 212 + k * 28, 216], fill=rgba(c))
        else:
            d.polygon([(384, 0), (384, 216), (150, 216)], fill=rgba(c))
        g = glyph(FACES[i % 3], w, 170)
        im.paste(Image.new("RGBA", g.size, rgba(b)), (34, (216 - g.height) // 2), g)
        d.rectangle([228, 172, 356, 180], fill=rgba(b))
        d.rectangle([228, 188, 316, 194], fill=rgba(b))
        out.append(im)
    return tuple(out)


def roof_letter(ch: str, fam: str, wt: int, height=256, face="#eafcff", rim="#58e6f0", width_k=1.0) -> Image.Image:
    """A big channel letter for a roof: bright rim, softer face, nothing around it."""
    g = glyph(fam, ch, int(height * 1.5), wt)
    g = g.resize((max(8, int(g.width * height / g.height * width_k)), height), Image.LANCZOS)
    a = np.asarray(g).astype(np.float32) / 255
    solid = (a > .5).astype(np.uint8)
    dist = cv2.distanceTransform(cv2.copyMakeBorder(solid, 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 5)[1:-1, 1:-1]
    m = max(dist.max(), 1)
    tube = np.exp(-((dist - m * .42) / (m * .13)) ** 2)[..., None]
    f, r = np.array(rgba(face)[:3], np.float32), np.array(rgba(rim)[:3], np.float32)
    rgb = r * (.34 + .16 * (dist / m)[..., None]) + tube * f * .95
    return Image.fromarray(np.dstack([rgb.clip(0, 255), solid * 255]).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- the town

class Town:
    def __init__(self, x0, z0, x1, z1, res, seed=1):
        self.x0, self.z0, self.res = x0, z0, res
        self.w, self.h = int((x1 - x0) / res), int((z1 - z0) / res)
        self.boxes: list[tuple] = []
        self.xs: list[tuple] = []
        self.zs: list[tuple] = []
        self.lamp = np.zeros((self.h, self.w, 3), np.float32)
        self.near = np.zeros((self.h, self.w, 3), np.float32)
        self.part = np.zeros((self.h, self.w), np.uint8)
        self.kind = np.zeros((self.h, self.w), np.uint8)
        self.tex: list[Image.Image] = []
        self.rng = random.Random(seed)
        self.part_of = lambda x, z: 0
        self.signs = self.boards = None

    # ---- pieces
    def add_tex(self, im: Image.Image) -> int:
        self.tex.append(im.convert("RGBA"))
        return len(self.tex) - 1

    def box(self, x0, x1, z0, z1, y0, y1, style, part=None, tex=0, gain=1.0, p0=0.0, p1=0.0, seed=None):
        if part is None:
            part = self.part_of((x0 + x1) / 2, (z0 + z1) / 2)
        self.boxes.append((min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1), y0, y1, style, seed if seed is not None else self.rng.getrandbits(31), part, tex, gain, p0, p1))

    def px(self, x, z):
        return int((x - self.x0) / self.res), int((z - self.z0) / self.res)

    def spot(self, grid, x, z, rgb, k=1.0):
        i, j = self.px(x, z)
        if 0 <= i < self.w and 0 <= j < self.h:
            grid[j, i] += np.array(rgb, np.float32) * k

    def mark(self, x0, x1, z0, z1, kind):
        (a, b), (c, d) = self.px(x0, z0), self.px(x1, z1)
        self.kind[max(b, 0):max(d, 0), max(a, 0):max(c, 0)] = kind

    # ---- buildings
    def sign_down(self, x, z, y0, tall, facing="z", part=None, i=None, gain=1.0, wide=None, out=1.1):
        """A tall narrow sign that sticks out from a wall, readable from both sides."""
        if self.signs is None:
            self.signs = [self.add_tex(t) for t in street_signs()]
        i = self.rng.randrange(len(self.signs)) if i is None else i
        t = self.tex[self.signs[i]]
        w = wide or tall * t.width / t.height
        if facing == "z":  # faces along z, sticks out along x
            self.box(x, x + w * out / abs(out) if out else x + w, z - .15, z + .15, y0, y0 + tall, SIGN, part, self.signs[i], 1.6 * gain, FRONT | BACK)
        else:
            self.box(x - .15, x + .15, z, z + w * out / abs(out) if out else z + w, y0, y0 + tall, SIGN, part, self.signs[i], 1.6 * gain, LEFT | RIGHT)
        c = np.asarray(t.convert("RGB"), np.float32).mean((0, 1)) / 255
        self.spot(self.near, x, z, c ** 2.2, 60 * gain)

    def board(self, x0, x1, z0, z1, y0, y1, sides, part=None, i=None, gain=1.0):
        if self.boards is None:
            self.boards = [self.add_tex(t) for t in posters()]
        i = self.rng.randrange(len(self.boards)) if i is None else i
        self.box(x0, x1, z0, z1, y0, y1, SIGN, part, self.boards[i], 1.25 * gain, sides)

    def roof(self, x0, x1, z0, z1, y, part=None, busy=1.0):
        """Machines, water tanks, a stair house, sometimes a mast or a board."""
        r, w, d = self.rng, x1 - x0, z1 - z0
        if w < 7 or d < 7:
            return
        sx, sz = min(4.2, w * .4), min(5.0, d * .4)
        ax, az = r.uniform(x0 + 1, x1 - sx - 1), r.uniform(z0 + 1, z1 - sz - 1)
        self.box(ax, ax + sx, az, az + sz, y, y + 2.9, ROOFBOX, part)
        if r.random() < .55:
            self.box(ax + .6, ax + sx - .6, az + .6, az + sz - .6, y + 2.9, y + 5.2, ROOFBOX, part)
        for _ in range(int(busy * r.randint(1, 3 + int(w * d / 160)))):
            a, b = r.uniform(1.1, 2.8), r.uniform(1.0, 2.4)
            if w - a - 2 <= 0 or d - b - 2 <= 0:
                continue
            bx, bz = r.uniform(x0 + 1, x1 - a - 1), r.uniform(z0 + 1, z1 - b - 1)
            self.box(bx, bx + a, bz, bz + b, y + .25, y + r.uniform(1.1, 2.3), ROOFBOX, part)
        if r.random() < .22:
            h = r.uniform(5, 13)
            self.box(ax + 1, ax + 1.25, az + 1, az + 1.25, y + 2.9, y + 2.9 + h, BLANK, part)
        if r.random() < .10 and w > 9:
            bw, bh = min(w - 1.5, r.uniform(7, 12)), r.uniform(3.4, 5.5)
            bx = r.uniform(x0 + .5, x1 - bw - .5)
            self.box(bx, bx + bw, z0 + .7, z0 + 1.0, y, y + 1.6, LATTICE, part, p0=1.6, p1=.12)
            self.board(bx, bx + bw, z0 + .4, z0 + .7, y + 1.5, y + 1.5 + bh, FRONT, part)

    def building(self, x0, x1, z0, z1, h, dens=.4, part=None, style=None, busy=None, warm=None, signs=0.0, roof=True):
        r = self.rng
        if part is None:
            part = self.part_of((x0 + x1) / 2, (z0 + z1) / 2)
        w, d = x1 - x0, z1 - z0
        if style is None:
            if h > 70:
                style = r.choices([RIBBON, GLASS, HOTEL, BALCONY, OFFICE], [4, 3.4, 1.4, 1.2, 1])[0]
            elif h > 30:
                style = r.choices([OFFICE, CORRIDOR, BALCONY, RIBBON, HOTEL, BLANK], [3, 2.1, 3, 2, 1.3, .35])[0]
            else:
                style = r.choices([OFFICE, CORRIDOR, BALCONY, HOTEL, BLANK, RIBBON], [4, 1.8, 2.4, 1, .6, .8])[0]
        busy = busy if busy is not None else {OFFICE: r.uniform(.18, .62), CORRIDOR: .5, BALCONY: r.uniform(.28, .6), RIBBON: r.uniform(.2, .72), GLASS: r.uniform(.2, .68), HOTEL: r.uniform(.25, .6)}.get(style, .4)
        warm = warm if warm is not None else r.choice([.3, .5, .6, .75, .9]) if style in (BALCONY, HOTEL) else r.choice([.12, .25, .4, .55, .8])
        y = 0.0
        if h > 75 and w > 24 and d > 24 and r.random() < .55:  # a wide base, a slimmer tower
            ph = r.uniform(12, 26)
            self.box(x0, x1, z0, z1, 0, ph, r.choice([OFFICE, RIBBON]), part, p0=warm, p1=.6)
            self.roof(x0, x1, z0, z1, ph, part)
            k = r.uniform(.12, .22)
            x0, x1, z0, z1, y = x0 + w * k, x1 - w * k * r.uniform(.4, 1), z0 + d * k, z1 - d * k * r.uniform(.4, 1), ph
        if h > 110 and r.random() < .6:  # and a step near the top
            hh = h * r.uniform(.72, .88)
            self.box(x0, x1, z0, z1, y, hh, style, part, p0=warm, p1=busy)
            k = r.uniform(.10, .2)
            ww, dd = x1 - x0, z1 - z0
            x0, x1, z0, z1, y = x0 + ww * k, x1 - ww * k, z0 + dd * k, z1 - dd * k, hh
        self.box(x0, x1, z0, z1, y, h, style, part, p0=warm, p1=busy)
        if roof:
            self.roof(x0, x1, z0, z1, h, part)
        if signs and r.random() < signs and h > 9:
            tall = min(h - 4, r.uniform(4.5, 11))
            yb = r.uniform(3.6, max(3.7, h - tall - 1))
            side = r.random()
            if side < .5:
                self.sign_down(x0 - .1 if r.random() < .5 else x1 + .1, z0 + .6, yb, tall, "z", part, out=-1 if r.random() < .5 else 1)
            else:
                self.sign_down(x0 - .5, z0 + r.uniform(.5, max(.6, d - 2)), yb, tall, "x", part)

    # ---- streets, blocks and lots
    def lots(self, x0, x1, z0, z1, target):
        w, d = x1 - x0, z1 - z0
        r = self.rng
        if (w <= target * 1.35 and d <= target * 1.35) or min(w, d) < 9 and max(w, d) < target * 1.6:
            yield x0, x1, z0, z1
            return
        k = r.uniform(.36, .64)
        if w > d:
            yield from self.lots(x0, x0 + w * k, z0, z1, target)
            yield from self.lots(x0 + w * k, x1, z0, z1, target)
        else:
            yield from self.lots(x0, x1, z0, z0 + d * k, target)
            yield from self.lots(x0, x1, z0 + d * k, z1, target)

    def street_lamps(self):
        """Lamps along every street, and the light of shops on the wide ones."""
        r = self.rng
        x1, z1 = self.x0 + self.w * self.res, self.z0 + self.h * self.res
        for along, list_ in (("z", self.xs), ("x", self.zs)):
            a0, a1 = (self.z0, z1) if along == "z" else (self.x0, x1)
            for c, w in list_:
                big = w > 20
                rgb = (1.0, .74, .42) if big else r.choice([(1.0, .72, .40), (.80, .95, 1.0), (.92, 1.0, .86), (1.0, .84, .62)])
                step, power = (24, 1.55) if big else (27, 1.0) if w > 11 else (30, .62)
                a = a0 + r.uniform(0, step)
                k = 0
                while a < a1:
                    for s in ((-1, 1) if w > 11 else ((-1,) if k % 2 else (1,))):
                        o = c + s * (w / 2 - 2)
                        self.spot(self.lamp, *((o, a) if along == "z" else (a, o)), rgb, power)
                        if w > 11 and r.random() < .75:  # shop light spilling out
                            q = r.choice([(1, .75, .45), (1, .9, .75), (.75, .95, 1), (1, .5, .45), (.5, .95, .9)])
                            o2 = c + s * w / 2
                            aa = a + r.uniform(-12, 12)
                            self.spot(self.lamp, *((o2, aa) if along == "z" else (aa, o2)), q, .55)
                    a += step
                    k += 1

    def save(self, path: Path, haze=1.0, lamp=1.0):
        res = self.res
        n = int(34 / res) | 1
        yy, xx = np.mgrid[-n:n + 1, -n:n + 1] * res
        hgt = 7.5
        ker = (hgt ** 3 / (xx ** 2 + yy ** 2 + hgt ** 2) ** 1.5 / hgt ** 0).astype(np.float32)
        ker = np.where(xx ** 2 + yy ** 2 < (n * res) ** 2, ker, 0)
        lamps = cv2.filter2D(self.lamp, -1, ker, borderType=cv2.BORDER_CONSTANT) * lamp * 2.6
        k2 = (3.4 ** 3 / (xx ** 2 + yy ** 2 + 3.4 ** 2) ** 1.5).astype(np.float32)
        lamps += cv2.filter2D(self.near, -1, k2, borderType=cv2.BORDER_CONSTANT) * .05
        s = 46 / res
        glow = cv2.GaussianBlur(lamps, (0, 0), min(s, 60))
        for b in self.boxes:  # windows light the air too
            if b[6] in (OFFICE, CORRIDOR, BALCONY, RIBBON, GLASS, HOTEL):
                self.spot(glow, (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (1.0, .80, .58), 0)
        h2 = cv2.GaussianBlur(glow, (0, 0), max(1.0, 60 / res))
        hazemap = (glow * .35 + h2 * .65) * .42 * haze
        for j in range(0, self.h, 4):
            for i in range(0, self.w, 4):
                self.part[j:j + 4, i:i + 4] = self.part_of(self.x0 + (i + 2) * res, self.z0 + (j + 2) * res)
        rec = np.zeros(len(self.boxes), np.dtype([("f", "<f4", 6), ("style", "<i4"), ("seed", "<u4"), ("part", "<i4"), ("tex", "<i4"), ("q", "<f4", 3)]))
        for i, b in enumerate(self.boxes):
            rec[i] = (b[:6], b[6], b[7], b[8], b[9], b[10:13])
        with open(path, "wb") as f:
            np.array([len(rec), len(self.xs), len(self.zs), self.w, self.h, len(self.tex), 0, 0], "<i4").tofile(f)
            np.array([self.x0, self.z0, res], "<f4").tofile(f)
            rec.tofile(f)
            for s_ in (self.xs, self.zs):
                np.array(sorted(s_) or np.zeros((0, 2)), "<f4").tofile(f)
            lamps.astype("<f4").tofile(f)
            hazemap.astype("<f4").tofile(f)
            self.part.tofile(f)
            self.kind.tofile(f)
            for t in self.tex:
                np.array(t.size, "<i4").tofile(f)
                np.asarray(t).tofile(f)
        print(f"{path.name}: {len(rec)} boxes, map {self.w}x{self.h}, {len(self.tex)} pictures", flush=True)


# ---------------------------------------------------------------- the big view from the roof

class View:
    """Turns places in the picture into places in the city."""

    def __init__(self, yaw, hfov, w=880, h=495, cx=0, cy=95, cz=0):
        self.yaw, self.w, self.h, self.c = math.radians(yaw), w, h, (cx, cy, cz)
        self.f = w / 2 / math.tan(math.radians(hfov / 2))

    def at(self, sx, depth):
        a = math.atan((sx - self.w / 2) / self.f)
        r = depth / math.cos(a)
        return self.c[0] + r * math.sin(self.yaw + a), self.c[2] + r * math.cos(self.yaw + a)

    def where(self, x, z):
        x, z = x - self.c[0], z - self.c[2]
        depth = x * math.sin(self.yaw) + z * math.cos(self.yaw)
        side = x * math.cos(self.yaw) - z * math.sin(self.yaw)
        return (self.w / 2 + self.f * side / max(depth, 1e-3), depth)


EYE = 140.0
ROOF_Y = EYE - 1.95


# the two cameras on the roof: one for wide screens, one for phones
WIDE = dict(yaw=20, hfov=55.02, w=880, h=495, pitch=6.5, him=(676, 5.9))
TALL = dict(yaw=20, hfov=27.25, w=400, h=560, pitch=3.1, him=(284, 5.9))


def camera(tall=False) -> View:
    c = TALL if tall else WIDE
    return View(c["yaw"], c["hfov"], c["w"], c["h"], cy=EYE)


def big_view(path: Path, seed=7, tall=False) -> View:
    v = camera(tall)
    k = v.w / 880
    t = Town(-700, -100, 6100, 6100, 4, seed)
    r = t.rng

    bands = [300, 520, 780, 1080, 1600, 2500]

    def part_of(x, z):
        sx, d = v.where(x, z)
        b = sum(d > q for q in bands)
        s = (0 if sx < 480 else 1 if sx < 640 else 2) if not tall else (0 if sx < 190 else 1 if sx < 285 else 2)
        return b * 3 + s
    t.part_of = part_of

    # where the city is tall
    hills = [(*v.at(262, 1500), 250, 1.0), (*v.at(190, 1950), 230, .85), (*v.at(330, 1350), 170, .85), (*v.at(230, 2700), 520, .8), (*v.at(100, 1700), 200, .5)] if tall else [(*v.at(640, 1500), 330, 1.0), (*v.at(500, 1900), 260, .8), (*v.at(790, 1350), 230, .85), (*v.at(720, 2600), 560, .8), (*v.at(330, 3000), 520, .5), (*v.at(820, 640), 120, .5), (*v.at(430, 1300), 120, .5)]
    dens = lambda x, z: min(1.0, sum(k * math.exp(-((x - a) ** 2 + (z - b) ** 2) / (2 * s * s)) for a, b, s, k in hills))

    def cuts(a, b, small, big, wide=26):
        out, x, i = [], a, 0
        while x < b:
            w = wide if i % 4 == 0 else r.choice([8, 8, 9, 12, 14])
            out.append((x, w))
            x += r.uniform(small, big) + w
            i += 1
        return out
    river = (628, 676)
    open_ = (556, 604)  # low ground in front of the water, so we can see it
    t.xs = sorted(cuts(-680, 6050, 50, 100))
    t.zs = sorted([(c, w) for c, w in cuts(-60, 6050, 44, 92) if not (open_[0] - 24 < c < river[1] + 40)] + [(open_[0] - 8, 12), (river[1] + 14, 16)])
    t.mark(-700, 6100, *river, 2)

    clear = [(8, 40, 100, 140)] if tall else [(-24, 54, 118, 180)]     # the building with the big letters
    tower = (50, 92, 46, 84.5) if tall else (82, 124, 48, 88)  # the tall one at the right edge
    clear.append(tower)
    hit = lambda x0, x1, z0, z1: any(x0 < b and x1 > a and z0 < d and z1 > c for a, b, c, d in clear)
    xs, zs = t.xs, t.zs
    for (xa, wa), (xb, wb) in zip(xs, xs[1:]):
        for (za, va), (zb, vb) in zip(zs, zs[1:]):
            x0, x1, z0, z1 = xa + wa / 2 + .3, xb - wb / 2 - .3, za + va / 2 + .3, zb - vb / 2 - .3
            if x1 - x0 < 7 or z1 - z0 < 7:
                continue
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            sx, dep = v.where(cx, cz)
            if dep < 25 or not (-160 * (k if not tall else 1) < sx < v.w + 180 * k) or dep > 5600:
                continue
            if z0 < river[1] + 4 and z1 > open_[0]:
                continue
            q = dens(cx, cz)
            far = dep > 2200
            if r.random() < .03 and not far:
                t.mark(x0, x1, z0, z1, 3)
                continue
            for a, b, c, d in t.lots(x0, x1, z0, z1, (46 if q > .5 else 26 if q > .22 else 19) * (1.7 if far else 1)):
                g = r.uniform(.2, .9)
                a, b, c, d = a + g, b - g, c + g, d - g
                if b - a < 5 or d - c < 5 or hit(a - 1, b + 1, c - 1, d + 1):
                    continue
                qq = dens((a + b) / 2, (c + d) / 2)
                h = 7 + 22 * r.random() ** 1.6 + (r.random() ** 1.35) * 235 * qq ** 1.3 + (30 * r.random() if qq > .3 else 0)
                if r.random() < .07:
                    h *= 1.6
                sxx, dd = v.where((a + b) / 2, (c + d) / 2)
                lim = 300
                if sxx < 430 and not tall:  # quiet behind the letters
                    lim = 120 if dd < 1500 else 150
                if tall and dd < 900:
                    lim = 90
                if dd < 330:
                    lim = min(lim, 60)
                elif dd < 800:
                    lim = min(lim, 74)
                if open_[0] - 130 < (c + d) / 2 < open_[0]:
                    lim = 11 + .16 * (open_[0] - (c + d) / 2)
                h = min(h, lim * r.uniform(.8, 1))
                t.building(a, b, c, d, h, qq, signs=.55 if dd < 1200 else 0, roof=dd < 1900)
    # the railway beside the river
    y, k0, k1 = 9, river[0] - 18, river[0] - 8
    t.mark(-700, 6100, open_[0], k0 - 2, 3)
    for c, w in t.xs:
        t.mark(c - w / 2, c + w / 2, open_[0], river[0], 1)
    t.box(-700, 6000, k0, k1, y - 1.6, y, RAIL, 9)
    t.box(-700, 6000, k0 - .4, k0, y, y + 1.1, RAIL, 9)
    t.box(-700, 6000, k1, k1 + .4, y, y + 1.1, RAIL, 9)
    for i in range(-46, 400):
        t.box(i * 15 - .9, i * 15 + .9, k0 + 2, k1 - 2, 0, y - 1.6, RAIL)
    for c, w in t.xs:  # bridges
        if w > 11:
            t.box(c - w / 2, c + w / 2, river[0] - 1, river[1] + 1, 3.6, 5.0, RAIL)
    t.box(-700, 6000, river[1], river[1] + .8, 0, 3.4, BLANK)
    t.street_lamps()
    for i in range(-46, 400):  # lamps along the water
        t.spot(t.lamp, i * 15, river[1] + 3, (1, .74, .42), 1.3)
        t.spot(t.lamp, i * 15 + 7, river[0] - 4, (.8, .95, 1), .7)
        t.box(i * 15 - .25, i * 15 + .25, river[1] + 2, river[1] + 2.5, 6.0, 6.5, LAMP, gain=9, p0=.2)

    if tall:  # on a phone the letters run down the side of a building, as they do over there
        x0, x1, zf = 13.4, 31.0, 108.0
        t.box(x0, x1, zf, zf + 24, 0, 170, RIBBON, 24, p0=.3, p1=.5, seed=8)
        t.box(x0 + 1.2, x0 + 15.4, zf - 1.0, zf, 116.6, 168.6, BLANK, 24, seed=6)
        t.roof(x0, x1, zf, zf + 24, 170, 24, busy=2)
        y = 167.2
        for i, ch in enumerate("MAZY"):
            im = roof_letter(ch, "saira-extra-condensed", 800, 384, width_k=1.62)
            hgt = 10.6
            w = min(11.8, hgt * im.width / im.height)
            c = x0 + 8.3
            t.box(c - w / 2, c + w / 2, zf - 1.35, zf - 1.05, y - hgt, y, CUTSIGN, 25 + i, t.add_tex(im), 3.0)
            y -= hgt + 1.9
    else:  # a dark band under them carries the words of the page
        x0, x1, top = -13.5, 43.5, EYE - 4.6
        t.box(x0, x1, 134, 166, 0, top - 15, RIBBON, 24, p0=.25, p1=.55, seed=5)
        t.box(x0 - .4, x1 + .4, 133.4, 166.4, top - 15, top, BLANK, 24, seed=6)
        t.roof(x0 + 4, x1 - 4, 142, 164, top, 24, busy=2)
        lx, gap, hgt = -9.3, 1.9, 14.0
        for i, ch in enumerate("MAZY"):
            im = roof_letter(ch, "saira-extra-condensed", 800, 384, width_k=1.62)
            w = hgt * im.width / im.height
            t.box(lx, lx + w, 134.6, 135.0, top + 3.4, top + 3.4 + hgt, CUTSIGN, 25 + i, t.add_tex(im), 3.0)
            lx += w + gap
        end = lx - gap
        t.box(-10.2, end + .9, 135.7, 135.75, top, top + 17.7, LATTICE, 24, p0=2.95, p1=.15)
        for k in range(9):
            xx = -9.8 + k * (end + 10.2) / 8
            t.box(xx - .16, xx + .16, 135.8, 136.1, top, top + 17.7, BLANK, 24)
    # the tall one at the right, close enough to look inside
    a, b, c, d = tower
    t.box(a, b, c, d, 0, 210, RIBBON, 29, p0=.62, p1=.62, seed=99)
    # a signal mast far away
    mx, mz = v.at(*((222, 1720) if tall else (566, 1720)))
    n, s = 30, 40.0
    for k in range(n):
        w = s * (1 - k / n) ** 1.5 / 2 + 1.5
        t.box(mx - w, mx + w, mz - w, mz + w, 20 + k * 11, 31 + k * 11, LATTICE, None, gain=1.0 + 1.1, p0=max(3.6, w), p1=.6)
    for yy, ww in ((176, 11), (262, 7)):
        t.box(mx - ww, mx + ww, mz - ww, mz + ww, yy, yy + 7, RIBBON, None, p0=.1, p1=1.6)
    t.box(mx - .8, mx + .8, mz - .8, mz + .8, 340, 384, BLANK)

    # the roof we stand on, and the block at its corner
    Y = ROOF_Y
    t.box(-60, 60, -40, 4.4, Y - 6, Y, FLOOR, 30, seed=3)
    t.box(-60, 60, 4.4, 5.0, Y - 6, Y + .10, FLOOR, 30, seed=4)      # the kerb
    bx = 2.42 if tall else 3.3
    t.box(bx, 14, 3.0, 5.6 if tall else 5.2, Y - 1, Y + .66, FLOOR, 30, seed=5)                # the block he stands on
    t.box(bx - .08, 14, 2.92, 5.68 if tall else 5.28, Y + .60, Y + .70, FLOOR, 30, seed=6)  # its lid
    for k, (xx, zz, rr) in enumerate([(-1.2, 4.05, .05), (-1.2, 3.9, .035)]):  # pipes along the kerb
        t.box(-60, bx, zz - rr, zz + rr, Y + .06, Y + .06 + 2 * rr, FLOOR, 30, seed=7 + k)
    for xx in np.arange(-8, bx - .1, 1.35):
        t.box(xx, xx + .06, 3.82, 4.13, Y, Y + .18, FLOOR, 30, seed=9)
    t.save(path)
    return v


# ---------------------------------------------------------------- small sets, seen from the street

def paint(t: Town, x0, x1, y0, y1, z0, z1, rgb, part=0, style=PAINT):
    t.box(x0, x1, z0, z1, y0, y1, style, part, 0, rgb[0], rgb[1], rgb[2])


def flat(text, fam, bg, fg, w, h, size, wt=400, sub=None, border=None) -> Image.Image:
    """A sign board with a line of letters across it."""
    im = Image.new("RGBA", (w, h), rgba(bg))
    d = ImageDraw.Draw(im)
    if border:
        d.rectangle([4, 4, w - 5, h - 5], outline=rgba(border), width=5)
    gl = [glyph(fam, ch, size, wt) for ch in text]
    gap = size * .16
    x = (w - sum(q.width for q in gl) - gap * (len(gl) - 1)) / 2
    for q in gl:
        im.paste(Image.new("RGBA", q.size, rgba(fg)), (int(x), (h - q.height) // 2), q)
        x += q.width + gap
    return im


def pharmacy(path: Path, seed=3) -> None:
    """A narrow street with one small shop. Part 0 is the street, part 1 the shop."""
    t = Town(-40, -30, 40, 50, .25, seed)
    r = t.rng
    t.zs = [(2.5, 13.0)]  # the street runs left and right
    F = 9.0               # shop fronts stand here
    # the shop: an open front, a counter, shelves with boxes
    x0, x1 = -2.7, 2.7
    paint(t, x0 - .35, x0, 0, 3.0, F, F + 6, (.30, .29, .27)); paint(t, x1, x1 + .35, 0, 3.0, F, F + 6, (.30, .29, .27))
    paint(t, x0 - .35, x1 + .35, 2.75, 3.0, F, F + 6, (.42, .41, .39)); paint(t, x0, x1, -.02, .06, F, F + 6, (.34, .31, .27), 0, TILE)
    paint(t, x0 - .35, x1 + .35, 0, 3.0, F + 5.8, F + 6, (.46, .45, .42))
    t.box(x0 - .35, x1 + .35, F, F + 6, 3.0, 9.4, BALCONY, 0, p0=.7, p1=.55, seed=77)
    for k, y in enumerate((.35, .85, 1.35, 1.85)):  # shelves at the back
        paint(t, x0 + .1, x1 - .1, y, y + .03, F + 5.35, F + 5.8, (.40, .36, .30))
        x = x0 + .15
        while x < x1 - .3:
            w, h = r.uniform(.08, .22), r.uniform(.12, .36)
            if r.random() < .86:
                c = r.choice([(.55, .16, .12), (.12, .36, .40), (.62, .55, .40), (.55, .56, .55), (.16, .22, .40), (.62, .38, .10), (.20, .42, .24)])
                paint(t, x, x + w, y + .03, y + .03 + h, F + 5.42, F + 5.72, c)
            x += w + .025
    paint(t, -1.05, 1.05, .70, .76, F + 1.9, F + 2.75, (.42, .28, .17)); paint(t, -.95, .95, .06, .70, F + 2.1, F + 2.6, (.26, .18, .12))  # the counter
    for x in (-1.45, 1.45):  # stools
        paint(t, x - .19, x + .19, .43, .47, F + 2.12, F + 2.5, (.34, .22, .14)); paint(t, x - .03, x + .03, .06, .43, F + 2.28, F + 2.34, (.2, .2, .21))
    paint(t, -.9, .9, 2.66, 2.70, F + 2.1, F + 2.35, (5.0, 4.4, 3.2), 1, NEON)  # the tube light
    # its sign, and a small cross that hangs over the street
    t.box(x0 - .2, x1 + .2, F - .14, F, 3.05, 3.75, SIGN, 1, t.add_tex(flat("薬局", "dela-gothic-one", "#f3f6ee", "#0b7a4b", 860, 112, 84, border="#0b7a4b")), 1.05, FRONT)
    im = Image.new("RGBA", (120, 120), rgba("#0b7a4b")); d = ImageDraw.Draw(im); d.rectangle([48, 18, 72, 102], fill=rgba("#f4fff6")); d.rectangle([18, 48, 102, 72], fill=rgba("#f4fff6"))
    k = t.add_tex(im)
    t.box(2.05, 2.75, F - 1.02, F - .9, 3.95, 4.65, SIGN, 1, k, 2.4, FRONT | BACK); paint(t, 2.36, 2.44, 4.2, 4.3, F - .92, F, (.2, .2, .22))
    for k_, (w, x) in enumerate((("処方", -2.35), )):  # a soft awning strip
        paint(t, x0 - .3, x1 + .3, 2.78, 2.98, F - .55, F - .02, (.10, .30, .22))
    # neighbours, shut for the night
    x = x1 + .35
    while x < 34:
        w = r.uniform(4.2, 7.5); h = r.uniform(6.5, 13)
        t.box(x + .1, x + w - .1, F + .1, F + 9, 3.1, h, r.choice([BALCONY, OFFICE, CORRIDOR]), 2, p0=.6, p1=.5)
        paint(t, x + .1, x + w - .1, 0, 3.1, F + .12, F + 9, (.26, .26, .27), 2)
        paint(t, x + .5, x + w - .5, 0, 2.6, F + .02, F + .12, r.choice([(.30, .33, .34), (.36, .33, .28), (.20, .27, .32)]), 2, SHUTTER)
        t.box(x + .5, x + w - .5, F - .05, F + .1, 2.7, 3.3, SIGN, 2, t.add_tex(flat(r.choice(["時計", "書店", "珈琲", "写真", "工具"]), r.choice(FACES), *r.choice([("#1a2d4d", "#f2e6c8"), ("#efe8d6", "#7a1f1a"), ("#222529", "#e9e4d6")]), 520, 72, 56)), 1.2, FRONT)
        if r.random() < .8:
            t.sign_down(x + w - .5, F - .75, 3.6, r.uniform(2.4, 3.6), "x", 2, gain=.8)
        x += w
    x = x0 - .35
    while x > -34:
        w = r.uniform(4.2, 7.5); h = r.uniform(6.5, 12)
        t.box(x - w + .1, x - .1, F + .1, F + 9, 3.1, h, r.choice([BALCONY, OFFICE, CORRIDOR]), 3, p0=.7, p1=.5)
        paint(t, x - w + .1, x - .1, 0, 3.1, F + .12, F + 9, (.27, .26, .25), 3)
        paint(t, x - w + .5, x - .5, 0, 2.6, F + .02, F + .12, r.choice([(.30, .33, .34), (.34, .30, .26), (.22, .28, .30)]), 3, SHUTTER)
        t.box(x - w + .5, x - .5, F - .05, F + .1, 2.7, 3.3, SIGN, 3, t.add_tex(flat(r.choice(["眼鏡", "模型", "楽器", "印刷", "花"]), r.choice(FACES), *r.choice([("#143a35", "#e9f3e8"), ("#efe8d6", "#1d3557"), ("#5b1b18", "#f4e6cf")]), 520, 72, 56)), 1.2, FRONT)
        if r.random() < .8:
            t.sign_down(x - w + .4, F - .75, 3.6, r.uniform(2.2, 3.4), "x", 3, gain=.8)
        x -= w
    for i in range(9):  # taller buildings behind
        xx = -42 + i * 10 + r.uniform(-2, 2)
        t.building(xx, xx + r.uniform(8, 11), F + 14 + r.uniform(0, 8), F + 34, r.uniform(16, 34), .4, 2 if xx > 0 else 3)
    # a lamp post and a vending machine
    paint(t, -4.75, -4.63, 0, 5.4, 7.5, 7.62, (.22, .23, .25)); paint(t, -4.75, -3.9, 5.34, 5.42, 7.5, 7.62, (.22, .23, .25)); t.box(-4.2, -3.8, 7.42, 7.7, 5.24, 5.34, LAMP, 3, gain=9, p0=.7)
    paint(t, 3.35, 4.45, 0, 1.86, F - .72, F - .02, (.55, .10, .09), 1)
    im = Image.new("RGBA", (220, 372), rgba("#dfe9ee")); d = ImageDraw.Draw(im)
    cols = ["#d8322c", "#1f6fb0", "#e9a52b", "#2c8a57", "#f2f2ee", "#5b3a26", "#0f3b57"]
    for a in range(3):
        for b in range(6):
            c = cols[(a * 3 + b * 5) % 7]; d.rounded_rectangle([18 + b * 32, 20 + a * 66, 40 + b * 32, 72 + a * 66], 5, fill=rgba(c)); d.rectangle([18 + b * 32, 42 + a * 66, 40 + b * 32, 52 + a * 66], fill=rgba("#ffffff"))
    d.rectangle([0, 224, 220, 372], fill=rgba("#a31b17")); d.rectangle([28, 292, 192, 340], fill=rgba("#1c0c0b")); d.rectangle([160, 238, 200, 276], fill=rgba("#2a3338"))
    t.box(3.38, 4.42, F - .74, F - .72, .03, 1.83, SIGN, 1, t.add_tex(im), 1.7, FRONT)
    t.spot(t.lamp, -4, 7.2, (.85, .95, 1), 3)
    t.save(path, haze=.8, lamp=.22)
    (path.parent / f"{path.stem}.bulbs").write_text(
        f"0 2.56 {F + 2.2} .66 .52 .34 .10 1\n0 3.4 {F - .7} .10 .15 .12 .25 1\n3.9 1.25 {F - 1.05} .15 .16 .16 .22 1\n-4.0 5.1 7.55 .85 .93 1.0 .08 3\n2.4 4.3 {F - 1.2} .03 .12 .055 .15 1\n")


def machine_room(path: Path, seed=5, open_=False, live=None) -> None:
    """A long wall of switch cabinets under pipes. One of the hundred lights is red."""
    t = Town(-20, -10, 20, 14, .25, seed)
    r = t.rng
    paint(t, -14, 14, -.2, 0, -6, 9, (.17, .18, .18), 0, TILE)
    paint(t, -14, 14, 0, 4.2, 7.0, 7.3, (.30, .32, .33)); paint(t, -14, 14, 3.9, 4.2, -6, 7.3, (.22, .23, .24))
    paint(t, -14.3, -14, 0, 4.2, -6, 9, (.3, .32, .33)); paint(t, 14, 14.3, 0, 4.2, -6, 9, (.3, .32, .33))
    faces = []
    for k in range(5):  # cabinet doors: vents, small dead lights, labels, switches
        im = Image.new("RGBA", (200, 520), rgba("#7f8b8f")); d = ImageDraw.Draw(im)
        d.rectangle([4, 4, 195, 515], outline=rgba("#4d565a"), width=4); d.rectangle([14, 14, 185, 505], outline=rgba("#93a0a4"), width=2)
        for i in range(9):
            d.rectangle([34, 400 + i * 10, 166, 404 + i * 10], fill=rgba("#3d4549"))
        for j in range(3 + k % 2):
            for i in range(6):
                on = ["#5ff0c0", "#5ff0c0", "#8fe9ff", "#5ff0c0", "#ffc46a", "#5ff0c0", "#22302f"][(i * 5 + j * 3 + k) % 7] if live else "#30383c"
                d.ellipse([30 + i * 25, 40 + j * 26, 42 + i * 25, 52 + j * 26], fill=rgba(on), outline=rgba("#a9b4b8" if not live else "#45545a"))
        for j in range(2):
            for i in range(4 + k % 2):
                d.rounded_rectangle([30 + i * 30, 166 + j * 58, 50 + i * 30, 204 + j * 58], 3, fill=rgba("#22282b")); d.rectangle([34 + i * 30, 170 + j * 58, 46 + i * 30, 184 + j * 58], fill=rgba("#c9d2d4"))
        d.rectangle([30, 300, 120, 326], fill=rgba("#e6e2cf")); d.rectangle([36, 308, 100, 312], fill=rgba("#3a3a36")); d.rectangle([36, 317, 84, 320], fill=rgba("#3a3a36"))
        if k == 2:
            d.polygon([(150, 296), (134, 326), (166, 326)], fill=rgba("#e0a91c")); d.rectangle([148, 304, 152, 317], fill=rgba("#20180a"))
        d.rectangle([172, 230, 180, 290], fill=rgba("#c4cdd0"))
        faces.append(t.add_tex(im))
    x, n = -12.6 if not live else -1.45 - .82 * 13, 0
    while x < 12.4:
        w, h = .82, r.choice([2.12, 2.12, 2.12, 2.35])
        if live and -1.46 < x < 1.45:  # the app hangs where some of the cabinets were
            x = 1.45
        paint(t, x, x + w - .03, 0, h, 5.45, 6.1, (.26, .29, .30))
        gone = open_ and -.45 < x + .4 < .45
        if not gone:
            t.box(x + .02, x + w - .05, 5.42, 5.45, .06, h - .04, SIGN, 2 if live else 0, faces[(n * 3 + r.randrange(3)) % 5], .42 if live else .0, FRONT)
        else:  # its door is open: a dark box full of cables
            paint(t, x + .05, x + w - .08, .10, h - .08, 5.44, 5.46, (.03, .035, .04))
            for j in range(26):
                cx = x + r.uniform(.10, .66); y0 = r.uniform(.15, 1.3); c = r.choice([(.62, .10, .08), (.65, .45, .08), (.10, .32, .50), (.55, .56, .55), (.10, .42, .28), (.05, .05, .06)])
                paint(t, cx, cx + .016, y0, y0 + r.uniform(.3, .9), 5.38, 5.43, c)
            for j in range(7):
                paint(t, x + .1, x + w - .14, .3 + j * .26, .315 + j * .26, 5.36, 5.38, r.choice([(.62, .10, .08), (.10, .32, .50), (.6, .6, .58)]))
            paint(t, x - .74, x - .02, .06, h - .04, 5.05, 5.08, (.30, .33, .34))
        x += w
        n += 1
    for y, z, rr, c in ((3.55, 5.2, .11, (.34, .35, .35)), (3.35, 4.7, .07, (.38, .20, .14)), (3.62, 4.35, .05, (.33, .34, .35)), (3.2, 6.6, .09, (.20, .30, .34)), (2.75, 6.75, .06, (.33, .34, .35))):
        paint(t, -14, 14, y, y + 2 * rr, z, z + 2 * rr, c)
    for x in np.arange(-12, 13, 3.0):  # cable trays and hangers
        paint(t, x, x + .05, 3.1, 3.9, 4.2, 5.6, (.25, .26, .27))
    for i in range(40):
        x = r.uniform(-12, 12); paint(t, x, x + .035, 2.2, 3.4, 5.75, 5.79, r.choice([(.05, .05, .06), (.28, .09, .07), (.08, .16, .24)]))
    if not live:
        paint(t, 1.135, 1.17, 1.72, 1.755, 5.395, 5.42, (7.5, .55, .30), 1, NEON)  # the one that is red
    if open_:
        paint(t, .52, 1.32, 0, .44, 3.45, 4.05, (.30, .21, .13)); paint(t, .62, 1.22, .44, .458, 3.60, 3.98, (.10, .10, .11))  # a crate with the laptop
        im = Image.new("RGBA", (360, 220), rgba("#0b1622")); d = ImageDraw.Draw(im); q = random.Random(9)
        for i in range(12):  # lines of code
            x_ = 16 + 18 * [0, 1, 2, 2, 1, 2, 3, 3, 2, 1, 0, 0][i]
            for _ in range(q.randint(1, 4)):
                w_ = q.randint(18, 70); d.rectangle([x_, 14 + i * 16, min(x_ + w_, 345), 21 + i * 16], fill=rgba(q.choice(["#8fe3ea", "#dfe9f2", "#ffc27a", "#7f93a8", "#a4aef5"]))); x_ += w_ + 9
        t.box(.62, 1.22, 3.97, 3.985, .462, .83, SCREEN, 1, t.add_tex(im), 2.6, FRONT)
        paint(t, -.62, -.02, 0, .46, 2.75, 3.3, (.30, .21, .13))
    if live:
        im = shot(live)
        sw = 2.72
        sh = sw * im.height / im.width
        paint(t, -1.5, 1.5, 0, 2.5, 5.7, 6.1, (.20, .23, .25)); paint(t, -sw / 2 - .05, sw / 2 + .05, .53, .63 + sh, 5.52, 5.7, (.04, .045, .05), 1); t.box(-sw / 2, sw / 2, 5.5, 5.52, .58, .58 + sh, SCREEN, 1, t.add_tex(im), 3.0, FRONT)
        for x in (-5.4, -1.8, 1.8, 5.4):
            paint(t, x - .7, x + .7, 3.05, 3.09, 3.2, 3.32, (3.4, 3.9, 4.0), 2, NEON)
        t.save(path, haze=0, lamp=0)
        bulbs(path, [(-1.8, 2.98, 3.26, .52, .60, .62, .12, 2), (1.8, 2.98, 3.26, .52, .60, .62, .12, 2), (0, 1.5, 4.9, .30, .42, .58, .5, 1), (-5.4, 2.98, 3.26, .5, .58, .6, .12, 2), (5.4, 2.98, 3.26, .5, .58, .6, .12, 2)])
        return
    t.save(path, haze=0, lamp=0)
    (path.parent / f"{path.stem}.bulbs").write_text("1.15 1.74 5.30 .30 .02 .01 .02 1\n" + (".92 .66 3.90 .16 .30 .36 .10 1\n" if open_ else ""))


# ---------------------------------------------------------------- places for the apps

def shot(name) -> Image.Image:
    return Image.open(HERE / "screens" / f"{name}.webp").convert("RGBA")


def bulbs(path: Path, rows) -> None:
    """x y z  red green blue  size  part"""
    (path.parent / f"{path.stem}.bulbs").write_text("".join(" ".join(f"{q:.4g}" for q in r) + "\n" for r in rows))


def side_street(t: Town, xw, z0, z1, hmin, hmax, right: bool, signs=.95, part=2):
    """A row of buildings along one side of a street that runs away from us."""
    r, z = t.rng, z0
    while z < z1:
        d = r.uniform(7, 15)
        if z + d > z1 + 3:
            break
        h, w = r.uniform(hmin, hmax), r.uniform(14, 24)
        x0, x1 = (xw, xw + w) if right else (xw - w, xw)
        t.building(x0, x1, z + .2, z + d - .2, h, .4, part, busy=r.uniform(.35, .7))
        face = x0 if right else x1
        for _ in range(r.choice([1, 2, 2, 3])):
            if r.random() < signs:
                tall = r.uniform(3.5, min(9, h - 5))
                yb, zz = r.uniform(3.8, max(4, h * .55 - tall * .3)), z + r.uniform(.5, d - .5)
                k = r.randrange(len(WORDS))
                if t.signs is None:
                    t.signs = [t.add_tex(q) for q in street_signs()]
                im = t.tex[t.signs[k]]
                ww = tall * im.width / im.height
                a, b = (face - ww - .25, face - .25) if right else (face + .25, face + ww + .25)
                t.box(a, b, zz - .13, zz + .13, yb, yb + tall, SIGN, part, t.signs[k], 2.0, FRONT | BACK)
                t.spot(t.near, (a + b) / 2, zz - 1.5, (np.asarray(im.convert("RGB"), np.float32).mean((0, 1)) / 255) ** 2.2, 90)
        z += d


def crossing(path: Path, app="Strum", seed=12) -> None:
    """A big crossing in the rain, with the app on the screen over it."""
    t = Town(-80, -50, 110, 260, .5, seed)
    t.xs, t.zs = [(0, 24)], [(56, 20)]
    side_street(t, -12.4, -40, 45, 14, 32, False)
    side_street(t, -12.4, 67, 240, 16, 44, False); side_street(t, 12.4, 108, 240, 18, 40, True)
    im = shot(app)
    x0, x1, y0 = 14.0, 38.0, 4.3
    h = (x1 - x0) * im.height / im.width
    t.box(12.5, 43, 67, 106, 0, 42, RIBBON, 3, p0=.35, p1=.55, seed=41); t.box(44, 72, 66, 100, 0, 30, OFFICE, 3, p0=.5, p1=.5, seed=43)
    for z_, k_ in ((64.6, 3), (66.2, 9)):
        t.sign_down(44.6, z_, 7, 9, "z", 3, i=k_, gain=1.1)
    t.box(x0 - .5, x1 + .5, 66.5, 67, y0 - .5, y0 + h + .5, BLANK, 1, seed=2)
    t.box(x0, x1, 66.35, 66.5, y0, y0 + h, SCREEN, 1, t.add_tex(im), 3.4, FRONT)
    t.street_lamps()
    c = (np.asarray(im.convert("RGB"), np.float32).mean((0, 1)) / 255) ** 2.2
    for x in range(15, 40, 3):
        t.spot(t.near, x, 62, c * 6, 60); t.spot(t.lamp, x, 63, (1, .85, .65), .7)
    for x, z in ((-9.6, 44.5), (-9.6, 67.8), (11.6, 64.8)):  # poles
        t.box(x - .11, x + .11, z - .11, z + .11, 0, 7.6 if x < 0 else 4.0, PAINT, 2, 0, .12, .13, .14)
    t.save(path, haze=.30, lamp=.20)
    bulbs(path, [(26, 11, 61, 22, 20, 30, 4, 1), (20, 2, 65, 2.6, 2, 1.3, 1.2, 3), (33, 2, 65, 2, 2.3, 2.4, 1.2, 3)])


def ring() -> Image.Image:
    """SpaceGoat's own map of a disk, cut out of the screenshot."""
    im = shot("SpaceGoat")
    cx, cy, rr = 496, 507, 216
    c = im.crop((cx - rr, cy - rr, cx + rr, cy + rr)).resize((512, 512), Image.LANCZOS)
    a = np.asarray(c).astype(np.float32)
    lum = a[..., :3].max(-1)
    a[..., 3] = np.where(lum > 46, 255, 0)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def canal(path: Path, seed=21) -> None:
    """Water in front, the app on a building behind it, and a big wheel that shows the map of a disk."""
    t = Town(-120, -20, 140, 260, .5, seed)
    r = t.rng
    t.zs = [(70, 9)]
    t.mark(-120, 140, 3, 60, 2)
    paint(t, -120, 140, 0, 1.35, 60, 61, (.09, .095, .10), 2, TILE); t.box(-120, 140, 60, 65, 1.35, 1.5, RAIL, 2)
    for i in range(-40, 46):
        paint(t, i * 3 - .12, i * 3 + .12, 0, 1.35, 59.86, 60, (.06, .065, .07), 2)
    paint(t, -120, 140, 2.35, 2.41, 60.1, 60.16, (.16, .17, .18), 2)
    for i in range(-100, 116):
        paint(t, i * 1.2 - .03, i * 1.2 + .03, 1.5, 2.35, 60.1, 60.16, (.16, .17, .18), 2)
    im = shot("SpaceGoat")
    x0, x1, y0 = 9.0, 33.0, 3.7
    h = (x1 - x0) * im.height / im.width
    t.box(7.6, 34.4, 76, 100, 0, 30, RIBBON, 3, p0=.4, p1=.5, seed=17)
    t.box(x0 - .4, x1 + .4, 75.5, 76, y0 - .4, y0 + h + .4, BLANK, 1); t.box(x0, x1, 75.35, 75.5, y0, y0 + h, SCREEN, 1, t.add_tex(im), 3.2, FRONT)
    x = -110
    while x < 130:
        w = r.uniform(9, 19)
        if x + w < 7 or x > 35:
            t.building(x, x + w - .6, 76 + r.uniform(0, 3), 96, r.uniform(12, 30) if not (-30 < x < 8) else r.uniform(9, 14), .4, 2 if x < 0 else 4, signs=.5)
        x += w
    x = -110
    while x < 130:
        w = r.uniform(12, 24)
        t.building(x, x + w - .8, 108 + r.uniform(0, 30), 160, r.uniform(20, 62), .5, 2 if x < 0 else 4)
        x += w
    # the wheel
    wx, wy, R = -1.9, 11.4, 8.5
    t.box(wx - R, wx + R, 71.8, 72.0, wy - R, wy + R, CUTSIGN, 5, t.add_tex(ring()), 2.6)
    t.street_lamps()
    for i in range(-16, 20):
        t.box(i * 7 + 1.4, i * 7 + 1.56, 62.2, 62.36, 1.5, 4.9, PAINT, 2, 0, .12, .13, .14); t.box(i * 7 + 1.2, i * 7 + 1.76, 62.0, 62.5, 4.8, 5.1, LAMP, 2, gain=9, p0=.15); t.spot(t.lamp, i * 7, 63, (1, .74, .42), 1.0)
    t.save(path, haze=.35, lamp=.24)
    bulbs(path, [(21, 11, 71, 12, 13, 18, 4, 1), (wx, wy, 68, 7, 17, 17, 5, 5)])


def train_window(path: Path) -> None:
    """Inside a night train: a phone stands on the ledge of the window. The city goes by outside, drawn by the page."""
    t = Town(-6, -6, 6, 6, .25, 1)
    fr, wall = (.17, .19, .21), (.40, .42, .41)
    paint(t, -3, -.34, 0, 2.4, .06, .14, wall); paint(t, .34, 3, 0, 2.4, .06, .14, wall); paint(t, -.34, .34, 0, .92, .06, .14, wall); paint(t, -.34, .34, 1.50, 2.4, .06, .14, wall)
    for a, b, c, d in ((-.345, -.315, .905, 1.515), (.315, .345, .905, 1.515), (-.345, .345, .90, .93), (-.345, .345, 1.49, 1.52)):
        paint(t, a, b, c, d, .03, .15, fr)
    paint(t, -.44, .44, .885, .905, -.085, .10, (.30, .31, .32))  # the ledge
    x, w, h = .085, .0745, .149
    paint(t, x - .002, x + w + .002, .905, .905 + h + .004, .004, .013, (.05, .05, .055)); t.box(x + .001, x + w - .001, .0025, .004, .907, .907 + h, SCREEN, 1, t.add_tex(shot("SpaceGoat-Mobile")), 2.8, FRONT)
    t.save(path, haze=0, lamp=0)
    bulbs(path, [(-.05, 1.62, -.62, .34, .38, .40, .10, 0), (x + w / 2, .985, -.05, .0011, .0012, .0022, .02, 1)])


def alley(path: Path, seed=8) -> None:
    """A narrow alley. The machine at the end of it eats archives."""
    t = Town(-20, -10, 20, 30, .25, seed)
    r = t.rng
    t.xs = [(0, 3.3)]
    for s in (-1, 1):
        x = s * 1.7
        paint(t, x, x + s * 6, 0, 9, -8, 14, (.13, .125, .14) if s < 0 else (.14, .13, .125), 0, TILE)
        for k in range(3):
            z, y = 2.2 + k * 2.6 + r.uniform(-.4, .4), r.uniform(1.9, 2.6)
            paint(t, x - s * .42, x, y, y + .62, z, z + .85, (.44, .45, .43)); paint(t, x - s * .43, x - s * .42, y + .1, y + .52, z + .1, z + .52, (.10, .11, .12))
        paint(t, x - s * .10, x, 0, 9, 3.9, 4.0, (.30, .31, .32)); paint(t, x - s * .09, x, 0, 9, 6.4, 6.47, (.34, .22, .16))
        for k in range(2):
            yb = 3.1 + k * .5
            t.sign_down(x - s * .1, 2.9 + k * 3.4 + (.8 if s > 0 else 0), yb, 2.3, "z", 2, gain=.75, out=-s * 1)
    paint(t, -1.7, 1.7, 0, 9, 9.2, 9.6, (.13, .13, .15), 0, TILE)
    im = shot("Gobble").crop((90, 80, 1262, 880))
    mw, mz = 1.62, 7.9
    h = (mw - .22) * im.height / im.width
    paint(t, -mw / 2, mw / 2, 0, 2.02, mz, mz + .85, (.40, .115, .045), 1); paint(t, -mw / 2 + .05, mw / 2 - .05, .80, 1.94, mz - .02, mz, (.05, .05, .06), 1)
    t.box(-mw / 2 + .11, mw / 2 - .11, mz - .035, mz - .02, .88, .88 + h, SCREEN, 1, t.add_tex(im), 3.4, FRONT)
    paint(t, -.52, .52, .26, .52, mz - .03, mz, (.02, .02, .025), 1); paint(t, -.46, .46, .30, .33, mz - .05, mz - .03, (1.7, .75, .20), 1, NEON); paint(t, .60, .70, .60, .70, mz - .03, mz, (2.4, 1.3, .3), 1, NEON)
    for q in ((-1.45, -.95, .0, .72, 7.2, 7.75, (.10, .18, .20)), (1.02, 1.5, 0, .5, 7.0, 7.5, (.28, .20, .12)), (1.05, 1.45, .5, .86, 7.05, 7.45, (.32, .23, .14)), (-1.5, -1.1, 0, .34, 6.3, 6.7, (.30, .22, .13))):
        paint(t, *q)
    t.save(path, haze=.12, lamp=.05)
    bulbs(path, [(0, 1.45, 7.40, .42, .26, .30, .35, 1), (0, .42, 7.65, .12, .055, .02, .10, 1), (-1.2, 4.6, 3.6, .17, .07, .20, .3, 2), (1.2, 4.6, 6.4, .04, .15, .18, .3, 2)])


def repair_shop(path: Path, seed=31) -> None:
    """A workshop at night: a bench, tools on the wall, the app on the big monitor."""
    t = Town(-12, -8, 12, 16, .25, seed)
    r = t.rng
    paint(t, -4, 4, -.1, 0, -3, 6, (.26, .21, .17), 0, TILE); paint(t, -4, 4, 0, 3.4, 5.2, 5.5, (.36, .33, .30)); paint(t, -4.2, -3.6, 0, 3.4, -3, 5.5, (.33, .31, .29)); paint(t, 3.6, 4.2, 0, 3.4, -3, 5.5, (.33, .31, .29)); paint(t, -4, 4, 3.3, 3.5, -3, 5.5, (.28, .27, .26))
    paint(t, -3.5, 3.5, .74, .80, 4.05, 5.2, (.42, .29, .18))
    for x in (-3.3, 3.2, 0):
        paint(t, x - .05, x + .05, 0, .74, 4.15, 4.25, (.2, .2, .21))
    paint(t, -3.4, 3.4, 1.12, 3.05, 5.16, 5.2, (.24, .33, .33))  # the board with tools
    im = shot("RigTune")
    mw = 2.0
    h = mw * im.height / im.width
    x0 = -.10
    paint(t, x0 - .04, x0 + mw + .04, .95, .95 + h + .08, 4.86, 4.94, (.04, .04, .045), 1); t.box(x0, x0 + mw, 4.84, 4.86, .99, .99 + h, SCREEN, 1, t.add_tex(im), 2.9, FRONT); paint(t, x0 + mw / 2 - .06, x0 + mw / 2 + .06, .8, .96, 4.86, 4.92, (.05, .05, .05)); paint(t, x0 + mw / 2 - .2, x0 + mw / 2 + .2, .80, .82, 4.7, 4.95, (.05, .05, .05))
    x = -3.3
    while x < 3.3:  # tools
        w, l = r.uniform(.03, .10), r.uniform(.16, .46)
        y = r.choice([1.55, 2.12, 2.7])
        if not (x0 - .1 < x < x0 + mw + .1 and y < 2.2):
            paint(t, x, x + w, y - l, y, 5.11, 5.16, r.choice([(.5, .12, .08), (.6, .62, .62), (.12, .3, .5), (.62, .45, .08), (.12, .12, .13)])); paint(t, x + w * .2, x + w * .8, y, y + .10, 5.12, 5.15, (.55, .57, .58))
        x += r.uniform(.13, .26)
    # an open computer on the bench, its lights on
    cx = -1.62
    paint(t, cx, cx + .03, .80, 1.34, 4.35, 4.95, (.08, .08, .09)); paint(t, cx + .55, cx + .58, .80, 1.34, 4.35, 4.95, (.08, .08, .09)); paint(t, cx, cx + .58, .80, .83, 4.35, 4.95, (.08, .08, .09)); paint(t, cx, cx + .58, 1.31, 1.34, 4.35, 4.95, (.08, .08, .09)); paint(t, cx, cx + .58, .8, 1.34, 4.92, 4.95, (.06, .07, .08))
    paint(t, cx + .06, cx + .40, .92, 1.26, 4.84, 4.92, (.05, .14, .10)); paint(t, cx + .08, cx + .46, 1.02, 1.07, 4.5, 4.84, (.12, .12, .13)); paint(t, cx + .10, cx + .44, 1.015, 1.022, 4.52, 4.60, (.5, 1.6, 1.9), 3, NEON); paint(t, cx + .16, cx + .30, 1.12, 1.24, 4.72, 4.80, (.7, .55, 1.9), 3, NEON)
    for k in range(4):
        paint(t, cx + .42 + k * .018, cx + .428 + k * .018, 1.12, 1.24, 4.74, 4.80, (.4, 1.4, 1.7), 3, NEON)
    paint(t, 1.95, 2.35, .80, 1.05, 4.5, 4.85, (.45, .34, .2)); paint(t, 2.45, 2.9, .80, .96, 4.4, 4.8, (.55, .10, .08)); paint(t, -2.9, -2.6, .80, 1.0, 4.5, 4.75, (.60, .62, .63)); paint(t, -.62, -.44, .80, .88, 4.3, 4.42, (.7, .68, .62))
    t.box(-2.12, -.72, 5.05, 5.12, 2.14, 2.60, SIGN, 2, t.add_tex(flat("修理工房", "dela-gothic-one", "#1a0d08", "#ff9a3c", 640, 240, 128, border="#ff9a3c")), 1.9, FRONT)
    paint(t, -1.55, -1.33, 2.62, 2.80, 4.35, 4.57, (.10, .11, .12)); paint(t, -1.50, -1.38, 2.60, 2.63, 4.39, 4.53, (7, 5.2, 3.0), 2, NEON); paint(t, -1.45, -1.43, 2.8, 3.3, 4.45, 4.47, (.05, .05, .05))
    t.save(path, haze=0, lamp=0)
    bulbs(path, [(-1.44, 2.55, 4.46, 1.05, .78, .46, .05, 2), (x0 + mw / 2, 1.6, 4.55, .16, .17, .24, .35, 1), (cx + .3, 1.1, 4.3, .03, .09, .12, .08, 3), (-1.42, 2.36, 4.7, .16, .08, .03, .12, 2)])


def switch_room(path: Path, seed=5) -> None:
    """The machine room again, with every light back on and the app on the wall."""
    machine_room(path, seed, live="OptiToggle")


def passing(path: Path, near: bool, period=240.0, seed=6) -> None:
    """A strip of city that repeats, for the window of the train."""
    t = Town(-80, -30, period + 80, 260, 1, seed + near)
    r = t.rng
    rows = [(0, 7, 20, 7, 14, .9)] if near else [(60, 16, 40, 10, 22, .6), (130, 30, 95, 16, 34, .3)]
    for z, lo, hi, wl, wh, sg in rows:
        x, first = 0.0, len(t.boxes)
        while x < period - wl:
            w = min(r.uniform(wl, wh), period - x)
            t.building(x + .3, x + w - .3, z + r.uniform(0, 5), z + 24, r.uniform(lo, hi), .5, 1, signs=sg)
            x += w
        for b in list(t.boxes[first:]):
            for s in (-period, period):
                q = list(b)
                q[0] += s; q[1] += s
                if q[1] > -70 and q[0] < period + 70:
                    t.boxes.append(tuple(q))
    for i in range(int(period / 12)):
        t.spot(t.lamp, i * 12, -4, (1, .78, .48), 1.2)
    t.save(path, haze=.5, lamp=.5)
    bulbs(path, [(0, -50, 0, 0, 0, 0, 1, 0)])


PLACES = {"passing0": lambda p: passing(p, False), "passing1": lambda p: passing(p, True), "crossing": crossing, "canal": canal, "train": train_window, "alley": alley, "repair": repair_shop, "switches": switch_room}


if __name__ == "__main__":
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    big_view(build / "big.bin")
    big_view(build / "tall.bin", tall=True)
    pharmacy(build / "pharmacy.bin")
    machine_room(build / "room.bin")
    machine_room(build / "room2.bin", open_=True)
    for n, f in PLACES.items():
        f(build / f"{n}.bin")
