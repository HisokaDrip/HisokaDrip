"""Embed real fonts in the profile SVGs, so they look the same on every computer.

GitHub shows README pictures as images, and an image can't use fonts from the
page or from Google. So each SVG carries its own tiny font: only the letters it
actually uses, as base64 WOFF2 inside a <style>.

tools/fonts/ holds "master" fonts: Latin + punctuation + the Japanese
characters this theme uses. They are small and committed, so the daily GitHub
Action can build pictures without downloading anything.

All fonts are under the SIL Open Font License (see tools/fonts/LICENSES.txt).
"""
from __future__ import annotations

import base64
import io
from functools import lru_cache
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

FONTS_DIR = Path(__file__).resolve().parent / "fonts"

# CSS family name used inside the SVGs -> (master key, weight)
FAMILIES = {
    "serif": "cormorant",   # English display: titles, the name
    "mincho": "shippori",   # Japanese display
    "brush": "yuji",        # calligraphy accents and seals
    "sans": "inter",        # body text
    "kana": "zenkaku",      # small Japanese labels
    "mono": "jetbrains",    # small technical labels
    "display": "michroma",  # desert theme: big wide titles
    "wide": "syncopate",    # desert theme: small wide labels
    "grotesk": "spacegrotesk",  # desert theme: card titles
}


# ---------------------------------------------------------------- runtime

@lru_cache(maxsize=None)
def _masters(key: str, weight: int) -> list[Path]:
    files = sorted(FONTS_DIR.glob(f"{key}-{weight}-*.woff2"))
    if not files:
        raise FileNotFoundError(f"no master font for {key} {weight} in {FONTS_DIR}")
    return files


@lru_cache(maxsize=None)
def _load(path: Path) -> TTFont:
    return TTFont(str(path))


@lru_cache(maxsize=None)
def _cmap(path: Path) -> dict[int, str]:
    return _load(path).getBestCmap()


def _ranges(chars: set[str]) -> str:
    cps = sorted(ord(c) for c in chars)
    out, start, prev = [], cps[0], cps[0]
    for c in cps[1:]:
        if c == prev + 1:
            prev = c
            continue
        out.append(f"U+{start:X}" if start == prev else f"U+{start:X}-{prev:X}")
        start = prev = c
    out.append(f"U+{start:X}" if start == prev else f"U+{start:X}-{prev:X}")
    return ",".join(out)


def _subset_bytes(path: Path, chars: set[str]) -> bytes:
    font = TTFont(str(path))
    opts = Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt", "palt", "locl", "lnum", "pnum", "tnum"]
    opts.name_IDs = []
    opts.notdef_outline = True
    opts.hinting = False
    opts.desubroutinize = True
    sub = Subsetter(opts)
    sub.populate(unicodes=[ord(c) for c in chars])
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return buf.getvalue()


def face(family: str, weight: int, text: str) -> str:
    """@font-face rules that cover `text` for the given family and weight."""
    key = FAMILIES[family]
    need = {c for c in text if c.isprintable() and not c.isspace()}
    need.add(" ")
    css = []
    for path in _masters(key, weight):
        have = {c for c in need if ord(c) in _cmap(path)}
        if not have:
            continue
        need -= have
        data = base64.b64encode(_subset_bytes(path, have)).decode()
        css.append(
            f"@font-face{{font-family:'sg-{family}';font-weight:{weight};font-style:normal;"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');unicode-range:{_ranges(have)}}}"
        )
    missing = need - {" "}
    if missing:
        print(f"warn: {family} {weight} has no glyph for {''.join(sorted(missing))!r}")
    return "".join(css)


def width(family: str, weight: int, text: str, size: float, tracking: float = 0) -> float:
    """Width of `text` in px at `size` (advance widths; good enough for layout)."""
    key = FAMILIES[family]
    total = 0.0
    for ch in text:
        for path in _masters(key, weight):
            cm = _cmap(path)
            if ord(ch) in cm:
                f = _load(path)
                upm = f["head"].unitsPerEm
                total += f["hmtx"][cm[ord(ch)]][0] / upm * size
                break
        else:
            total += size * 0.5
    return total + tracking * max(len(text) - 1, 0)


class Fonts:
    """Collects the text each family draws, then emits one <style> block."""

    def __init__(self) -> None:
        self.used: dict[tuple[str, int], str] = {}

    def use(self, family: str, weight: int, text: str) -> None:
        k = (family, weight)
        self.used[k] = self.used.get(k, "") + text

    def style(self, extra_css: str = "") -> str:
        rules = "".join(face(f, w, t) for (f, w), t in sorted(self.used.items()))
        return f"<style>{rules}{extra_css}</style>"


# ---------------------------------------------------------------- building masters

LATIN = (
    "".join(chr(c) for c in range(0x20, 0x7F))
    + "".join(chr(c) for c in range(0xA0, 0x180))
    + "‐‑‒–—―‘’‚“”„†‡•…‰′″‹›⁄€™←↑→↓↗↘↺⟶×÷−∙√∞≈≠≤≥·◆◇○●□■▲△▸▹★☆✓✕✦"
)
KANA = "".join(chr(c) for c in range(0x3041, 0x3097)) + "".join(chr(c) for c in range(0x30A1, 0x30FD))
CJK_PUNCT = "、。〃々〆〇〈〉《》「」『』【】〒〓〔〕〜・ー（）！？：，．～"


def build_masters(src_root: Path, japanese: str) -> None:
    """Make the committed master fonts from full font files (run locally)."""
    import glob

    fs = src_root / "node_modules" / "@fontsource"
    sources = {
        ("cormorant", 500): sorted(glob.glob(str(fs / "cormorant-garamond/files/cormorant-garamond-latin*-500-normal.woff2"))),
        ("cormorant", 600): sorted(glob.glob(str(fs / "cormorant-garamond/files/cormorant-garamond-latin*-600-normal.woff2"))),
        ("cormorant", 700): sorted(glob.glob(str(fs / "cormorant-garamond/files/cormorant-garamond-latin*-700-normal.woff2"))),
        ("shippori", 500): sorted(glob.glob(str(fs / "shippori-mincho-b1/files/shippori-mincho-b1-*-500-normal.woff2"))),
        ("shippori", 700): sorted(glob.glob(str(fs / "shippori-mincho-b1/files/shippori-mincho-b1-*-700-normal.woff2"))),
        ("shippori", 800): sorted(glob.glob(str(fs / "shippori-mincho-b1/files/shippori-mincho-b1-*-800-normal.woff2"))),
        ("yuji", 400): sorted(glob.glob(str(fs / "yuji-syuku/files/yuji-syuku-*-400-normal.woff2"))),
        ("zenkaku", 500): sorted(glob.glob(str(fs / "zen-kaku-gothic-new/files/zen-kaku-gothic-new-*-500-normal.woff2"))),
        ("zenkaku", 700): sorted(glob.glob(str(fs / "zen-kaku-gothic-new/files/zen-kaku-gothic-new-*-700-normal.woff2"))),
        ("jetbrains", 400): sorted(glob.glob(str(fs / "jetbrains-mono/files/jetbrains-mono-latin*-400-normal.woff2"))),
        ("jetbrains", 500): sorted(glob.glob(str(fs / "jetbrains-mono/files/jetbrains-mono-latin*-500-normal.woff2"))),
        ("michroma", 400): sorted(glob.glob(str(fs / "michroma/files/michroma-latin*-400-normal.woff2"))),
        ("syncopate", 400): sorted(glob.glob(str(fs / "syncopate/files/syncopate-latin*-400-normal.woff2"))),
        ("syncopate", 700): sorted(glob.glob(str(fs / "syncopate/files/syncopate-latin*-700-normal.woff2"))),
        ("spacegrotesk", 500): sorted(glob.glob(str(fs / "space-grotesk/files/space-grotesk-latin*-500-normal.woff2"))),
        ("spacegrotesk", 600): sorted(glob.glob(str(fs / "space-grotesk/files/space-grotesk-latin*-600-normal.woff2"))),
        ("inter", 400): ["/usr/share/fonts/opentype/inter/Inter-Regular.otf"],
        ("inter", 500): ["/usr/share/fonts/opentype/inter/Inter-Medium.otf"],
        ("inter", 600): ["/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"],
    }
    want_all = set(LATIN + KANA + CJK_PUNCT + japanese)
    FONTS_DIR.mkdir(exist_ok=True)
    for old in FONTS_DIR.glob("*.woff2"):
        old.unlink()
    for (key, weight), files in sources.items():
        if not files:
            raise FileNotFoundError(f"no source files for {key} {weight}")
        need = set(want_all)
        parts = []
        for f in files:
            cm = TTFont(f).getBestCmap()
            have = {c for c in need if ord(c) in cm}
            if not have:
                continue
            need -= have
            t = TTFont(io.BytesIO(_subset_bytes(Path(f), have)))
            t.flavor = None
            tmp = io.BytesIO()
            t.save(tmp)
            tmp.seek(0)
            parts.append(tmp)
        if len(parts) > 1:
            from fontTools.merge import Merger

            paths = []
            for i, part in enumerate(parts):
                pth = Path(f"/tmp/fontkit-part-{i}.ttf")
                pth.write_bytes(part.getvalue())
                paths.append(str(pth))
            font = Merger().merge(paths)
        else:
            font = TTFont(parts[0])
        font.flavor = "woff2"
        out = FONTS_DIR / f"{key}-{weight}-00.woff2"
        font.save(str(out))
        print(f"{key} {weight}: {len(parts)} piece(s) -> {out.stat().st_size // 1024} KB")
