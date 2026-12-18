"""Builds assets/typing.svg from typing.txt (one line = one phrase)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import ROOT, typing_banner, write  # noqa: E402

lines = [l.strip() for l in (ROOT / "typing.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
write("typing.svg", typing_banner(lines))
