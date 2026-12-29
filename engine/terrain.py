"""From loose sand to a landscape.

dunes.png is what the wind simulation (dunes.c) left behind: one pixel per square
metre, brighter is higher. This smooths the grains away while keeping the crests
sharp, and writes a height map with 25 cm cells that wraps around at its edges.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent


def _blur(a, sig):
    fz, fx = np.fft.fftfreq(a.shape[0]), np.fft.rfftfreq(a.shape[1])
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * sig) ** 2 * (fz[:, None] ** 2 + fx[None] ** 2)), a.shape)


def _upsample(a, k):
    A, (h, w) = np.fft.rfft2(a), a.shape
    B = np.zeros((h * k, w * k // 2 + 1), complex)
    B[: h // 2, : w // 2] = A[: h // 2, : w // 2]
    B[-h // 2 + 1:, : w // 2] = A[-h // 2 + 1:, : w // 2]
    return np.fft.irfft2(B, (h * k, w * k)) * k * k


def _slopes(a, c):
    return (np.roll(a, -1, 1) - a) / c, (np.roll(a, -1, 0) - a) / c


def _calm(gx, gz, rad, near, alike):
    """Average each slope with neighbours that lean the same way, so faces turn smooth but crests stay sharp."""
    gx, gz = gx.astype(np.float32), gz.astype(np.float32)
    ax, az, w = np.zeros_like(gx), np.zeros_like(gz), np.zeros_like(gx)
    for dz in range(-rad, rad + 1):
        for dx in range(-rad, rad + 1):
            d2 = dx * dx + dz * dz
            if d2 > rad * rad:
                continue
            qx, qz = np.roll(gx, (dz, dx), (0, 1)), np.roll(gz, (dz, dx), (0, 1))
            k = np.exp(-d2 / (2 * near * near)) * np.exp(-((qx - gx) ** 2 + (qz - gz) ** 2) / (2 * alike * alike))
            ax += qx * k
            az += qz * k
            w += k
    return ax / w, az / w


def _heights(gx, gz, c, mean):
    """The surface whose slopes fit best (a Poisson equation, solved with Fourier transforms)."""
    h, w = gx.shape
    div = (gx - np.roll(gx, 1, 1)) / c + (gz - np.roll(gz, 1, 0)) / c
    fz, fx = np.fft.fftfreq(h), np.fft.rfftfreq(w)
    lap = (2 * np.cos(2 * np.pi * fz)[:, None] - 2 + 2 * np.cos(2 * np.pi * fx)[None] - 2) / (c * c)
    lap[0, 0] = 1
    D = np.fft.rfft2(div) / lap
    D[0, 0] = mean * h * w
    return np.fft.irfft2(D, (h, w))


def dunes(out: Path, seed: int = 7) -> Path:
    """Write the height map (1024 x 4096 floats, metres)."""
    h = np.asarray(Image.open(HERE / "dunes.png")).astype(np.float64) / 5 / 3
    m = h.mean()
    h = _blur(h, 1.15)
    for _ in range(3):
        h = _heights(*_calm(*_slopes(h, 1.0), 4, 2.2, 0.16), 1.0, m)
    h = _upsample(h, 4)
    for rad, near, alike in ((6, 3.4, 0.14), (5, 3.0, 0.10)):
        h = _heights(*_calm(*_slopes(h, 0.25), rad, near, alike), 0.25, m)
    # long, gentle swells under the dunes
    rng = np.random.default_rng(seed)
    Z, X = np.meshgrid(np.arange(h.shape[0]) / h.shape[0], np.arange(h.shape[1]) / h.shape[1], indexing="ij")
    sw = np.zeros_like(h)
    for kx in range(-9, 10):
        for kz in range(0, 3):
            k = np.hypot(kx, kz * 4)
            if k >= 1:
                sw += rng.normal() / k ** 1.3 * np.cos(2 * np.pi * (kx * X + kz * Z) + rng.uniform(0, 6.28))
    h += sw * 2.6 / sw.std()
    (h - h.min()).astype(np.float32).tofile(out)
    return out


def streaks(out: Path) -> Path:
    """Four wrapping 64 m textures: two of wind-drawn sand, two of soft noise."""
    rng, n = np.random.default_rng(5), 512

    def tile(along, across, ang, fall=0.0):
        q = np.fft.fftfreq(n) * n
        fz, fx = np.meshgrid(q, q, indexing="ij")
        a, b = fx * np.cos(ang) + fz * np.sin(ang), -fx * np.sin(ang) + fz * np.cos(ang)
        k = 2 * np.pi / 64
        g = np.exp(-0.5 * ((a * k * along) ** 2 + (b * k * across) ** 2))
        if fall:
            g = g / np.maximum(np.hypot(a / 3, b), 1) ** fall
        g[0, 0] = 0
        t = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * g).real
        return (np.argsort(np.argsort(t.ravel())).reshape(n, n) / (n * n - 1)).astype(np.float32)

    wind = np.arctan2(-0.45, -0.9)
    np.stack([tile(5.0, 0.32, wind), tile(2.2, 0.16, wind), tile(1.6, 1.6, 0, 0.8), tile(0.5, 0.5, 0, 0.6)]).tofile(out)
    return out


if __name__ == "__main__":
    b = HERE / "build"
    b.mkdir(exist_ok=True)
    print(dunes(b / "dunes.f32"), streaks(b / "streaks.f32"))
