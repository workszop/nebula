"""Paste the HUD-free generated patches back into the full-resolution frames.

The generated patch is a repaint of a square crop. Only the pixels under the
baked HUD (text box, leader line, reticle) are taken from it; everything else
stays the user's original pixels. A phase-correlation step measures how far the
repaint drifted from the crop, and the patch is shifted back before pasting.

Usage: python3 tools/clean.py planet | habitat
Writes scratch/<name>-clean.png and scratch/<name>-clean-check.jpg
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent

JOBS = {
    "planet": dict(
        src="planet.jpeg", patch="img/planet-clean.png", box=(830, 700, 1690, 1560),
        rects=[(850, 905, 1140, 1165), (1185, 1205, 1668, 1362)],
        lines=[((1085, 1135), (1205, 1255), 44)],
    ),
    "habitat": dict(
        src="habitat.jpeg", patch="img/habitat-clean2.png", box=(875, 1000, 1675, 1800),
        rects=[(878, 1328, 1112, 1538), (1183, 1218, 1650, 1366)],
        lines=[((1092, 1345), (1195, 1232), 30)],
    ),
}


def drift(a, b):
    """Integer (dx, dy) that moves b onto a, by phase correlation."""
    fa = np.fft.fft2(np.asarray(a.convert("L"), dtype=np.float32))
    fb = np.fft.fft2(np.asarray(b.convert("L"), dtype=np.float32))
    cross = fa * np.conj(fb)
    corr = np.fft.ifft2(cross / (np.abs(cross) + 1e-6)).real
    dy, dx = np.unravel_index(np.argmax(corr), corr.shape)
    h, w = corr.shape
    return (int(dx - w if dx > w // 2 else dx), int(dy - h if dy > h // 2 else dy))


def main(name):
    job = JOBS[name]
    src = Image.open(ROOT / job["src"]).convert("RGB")
    x0, y0, x1, y1 = job["box"]
    size = (x1 - x0, y1 - y0)
    patch = Image.open(ROOT / job["patch"]).convert("RGB").resize(size, Image.LANCZOS)
    crop = src.crop(job["box"])

    dx, dy = drift(crop, patch)
    print(f"{name}: repaint drift dx={dx} dy={dy} px")
    if abs(dx) > 12 or abs(dy) > 12:
        raise SystemExit("drift too large to trust, look at the patch")
    patch = ImageChops.offset(patch, dx, dy)

    mask = Image.new("L", src.size, 0)
    d = ImageDraw.Draw(mask)
    for r in job["rects"]:
        d.rectangle(r, fill=255)
    for a, b, width in job["lines"]:
        d.line([a, b], fill=255, width=width)
    mask = mask.filter(ImageFilter.GaussianBlur(7))

    layer = src.copy()
    layer.paste(patch, (x0, y0))
    out = Image.composite(layer, src, mask)
    out.save(ROOT / "scratch" / f"{name}-clean.png")

    check = out.crop((x0 - 60, y0 - 60, x1 + 60, y1 + 60))
    check.thumbnail((1100, 1100))
    check.save(ROOT / "scratch" / f"{name}-clean-check.jpg", quality=88)


if __name__ == "__main__":
    main(sys.argv[1])
