"""Turns the numbers from city.c into pictures: sky, stars, glow, colour."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

PARTS = 32


def load(path: Path):
    with open(path, "rb") as f:
        w, h, lw, lh = np.fromfile(f, "<i4", 4)
        a = np.fromfile(f, "<f4", w * h * 12).reshape(h, w, 12)
        q = np.fromfile(f, "<f4", lw * lh * PARTS).reshape(lh, lw, PARTS)
    return {"off": a[..., 0:3], "on": a[..., 3:6], "lamp": a[..., 6:9], "solid": a[..., 9:10], "ids": a[..., 10], "depth": a[..., 11], "parts": q}


def blur(x, s):
    if s < 14:
        return cv2.GaussianBlur(x, (0, 0), s)
    k = max(2, int(s / 5))  # wide glows are made small, then stretched
    h, w = x.shape[:2]
    y = cv2.resize(x, (max(2, w // k), max(2, h // k)), interpolation=cv2.INTER_AREA)
    y = cv2.GaussianBlur(y, (0, 0), s / k)
    return cv2.resize(y, (w, h), interpolation=cv2.INTER_CUBIC)


def glow(x, k=1.0, cap=5.0):
    s = x.shape[1] / 1760
    y = np.minimum(x, cap)
    return x * (1 - .10 * k) + k * (.20 * blur(y, 2.2 * s) + .10 * blur(y, 9 * s) + .075 * blur(y, 34 * s) + .05 * blur(y, 110 * s))


def film(x):
    """Bright light rolls off softly, colours stay."""
    m = x.max(-1, keepdims=True) + 1e-6
    t = 1 - np.exp(-m)
    y = x / m * t
    white = np.clip((m - 1.1) / 7, 0, 1) ** 1.2
    return y + (t - y) * white * .85


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def lin(x):
    return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)


def hexlin(h):
    h = h.lstrip("#")
    return lin(np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255).astype(np.float32)


def clouds(w, h, seed=3, stretch=4.5, octaves=6, scale=5):
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        n = scale * 2 ** o
        g = r.random((max(2, int(n * h / w * stretch)) + 3, n + 3), np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp *= .52
    return out / tot


def stars(w, h, seed=11, count=3400, band=(.1, .9, .9, -.1)):
    """Small, sharp, a few with colour, thicker along one pale band."""
    r = np.random.default_rng(seed)
    s = w / 1760
    out = np.zeros((h, w, 3), np.float32)
    x0, y0, x1, y1 = band
    n = np.array([-(y1 - y0) * h, (x1 - x0) * w])
    n /= np.hypot(*n)
    k = 0
    while k < count:
        x, y = r.random() * w, r.random() * h
        d = ((x - x0 * w) * n[0] + (y - y0 * h) * n[1]) / h
        if r.random() > .30 + .85 * np.exp(-(d / .10) ** 2):
            continue
        k += 1
        m = .05 + 1.1 * r.random() ** 12
        c = np.array([(1, .86, .72), (1, 1, 1), (.78, .88, 1), (.7, .82, 1)][r.integers(4)], np.float32)
        q = (.50 + .42 * m) * s
        rad = int(4 * q) + 2
        xi, yi = int(x), int(y)
        if xi < rad or yi < rad or xi >= w - rad or yi >= h - rad:
            continue
        yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1]
        g = np.exp(-((xx - (x - xi)) ** 2 + (yy - (y - yi)) ** 2) / (2 * q * q))
        out[yi - rad:yi + rad + 1, xi - rad:xi + rad + 1] += (g * m * 1.6)[..., None] * c
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = ((xx - x0 * w) * n[0] + (yy - y0 * h) * n[1]) / h
    c1, c2 = clouds(w, h, seed + 1, 1.4, 6, 6), clouds(w, h, seed + 2, 1.2, 6, 9)
    milky = np.exp(-(d / .13) ** 2) * np.clip(c1 * 1.9 - .62, 0, 1) * (1 - .75 * np.exp(-(d / .035) ** 2) * np.clip(c2 * 2.2 - .7, 0, 1))
    return out, milky


def ink(ids, depth, near=260, k=.35, width=1.0):
    """Thin dark lines where one thing ends and another begins, only close to us."""
    s = ids.shape[1] / 1760
    x = blur(ids.astype(np.float32), max(.5, .7 * s * width))
    gx, gy = cv2.Sobel(x, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(x, cv2.CV_32F, 0, 1, ksize=3)
    e = np.clip(np.hypot(gx, gy) * 1.6 - .06, 0, 1)
    return (1 - k * e * np.clip(1 - depth / near, 0, 1))[..., None]


def tone(x, lift="#0b1522", warm=.0, sat=1.08, gamma=1.0):
    """Shadows lean blue, lights lean warm."""
    y = srgb(film(x)).astype(np.float32)
    l = (y @ np.array([.299, .587, .114], np.float32))[..., None]
    y = l + (y - l) * sat
    a = np.array([int(lift[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
    y = y + a * (1 - l) ** 3
    if warm:
        y = y + np.array([.05, .018, -.04], np.float32) * warm * np.clip(l * 1.4 - .4, 0, 1)
    return np.clip(y, 0, 1) ** gamma


def paint(y, k=.5, r=2):
    """A little of the look of brushed background art: flat areas get flatter, edges stay."""
    b = (np.clip(y, 0, 1) * 255).astype(np.uint8)
    z = cv2.bilateralFilter(b, 0, 16, r * y.shape[1] / 1760 * 1.6)
    return y * (1 - k) + z.astype(np.float32) / 255 * k


def u8(y):
    r = np.random.default_rng(1)
    return np.clip(y * 255 + r.random(y.shape, np.float32), 0, 255).astype(np.uint8)
