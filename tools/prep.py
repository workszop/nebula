"""Build the input pictures for the generated bridge frames.

Usage: python3 tools/prep.py wave1 | wave2 | s1 | s2 ... s6 | e1 | e2 | cloud
wave1 and wave2 prepare the planet and surface frames; sN prepares one space
stage from the finished stage before it (run tools/build.py in between).
Writes PNGs to scratch/in/. Each one is a crop of its parent level, enlarged to
the size of a generated frame, so the generated result can be placed back onto
exactly that crop.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import chain as C

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "scratch" / "in"
OUT.mkdir(parents=True, exist_ok=True)
GEN = (C.GEN_W, C.GEN_H)


def crop_to(im, box, size=GEN):
    return im.resize(size, Image.LANCZOS, box=tuple(box))


def soft_ellipse(size, inset=0.06, blur=0.08):
    w, h = size
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse([w * inset, h * inset, w * (1 - inset), h * (1 - inset)], fill=255)
    return m.filter(ImageFilter.GaussianBlur(max(1, w * blur)))


def soft_rect(size, feather=0.12):
    w, h = size
    f = max(1, int(w * feather))
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rectangle([f, f, w - f, h - f], fill=255)
    return m.filter(ImageFilter.GaussianBlur(f / 2))


def paste_child(canvas, child, box_in_canvas, mask_fn):
    x0, y0, x1, y1 = [round(v) for v in box_in_canvas]
    small = child.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    canvas.paste(small, (x0, y0), mask_fn(small.size))


def box_in(inner, outer, size=GEN):
    x, y, w, h = C.rel(inner, outer)
    return (x * size[0], y * size[1], (x + w) * size[0], (y + h) * size[1])


def wave1():
    planet = Image.open(ROOT / "planet.jpeg").convert("RGB")
    hab = Image.open(ROOT / "habitat.jpeg").convert("RGB")
    aliens = Image.open(ROOT / "aliens.jpeg").convert("RGB")

    crop_to(planet, C.T1_IN_PLANET).save(OUT / "t1-in.png")
    crop_to(hab, C.H1_IN_HAB).save(OUT / "h1-in.png")

    # HUD clean-up crops (square, enlarged to 1024)
    crop_to(planet, C_PLANET_CLEAN, (1024, 1024)).save(OUT / "planet-clean-in.png")
    crop_to(hab, C_HAB_CLEAN, (1024, 1024)).save(OUT / "habitat-clean-in.png")

    # character sheet for the final close-up
    aliens.crop((566, 1188, 1810, 1858)).save(OUT / "aliens-ref.png")


def wave2():
    t1 = Image.open(ROOT / "img" / "t1.png").convert("RGB").resize(GEN, Image.LANCZOS)
    h1 = Image.open(ROOT / "img" / "h1.png").convert("RGB").resize(GEN, Image.LANCZOS)

    crop_to(t1, C.T2_IN_T1).save(OUT / "t2-in.png")
    crop_to(h1, box_in(C.F_IN_HAB, C.H1_IN_HAB)).save(OUT / "f-in.png")


def space(name):
    """Input for one space stage: the rectangle of the stage before it, enlarged."""
    if name == "s1":
        im = crop_to(Image.open(ROOT / "original.jpg").convert("RGB"), C.S1_IN_ROOT)
    else:
        prev = C.SPACE[C.SPACE.index(name) - 1]
        parent = Image.open(ROOT / "scratch" / "stage" / f"{prev}.png").convert("RGB")
        im = crop_to(parent, C.S_IN_PARENT[name])
    # the planet is seeded as a dot in s5 and as a small disc in s6
    if name in ("s5", "s6"):
        planet = Image.open(ROOT / "scratch" / "planet-clean.png").convert("RGB")
        if name == "s5":
            paste_child(im, planet, C.PLANET_IN_S5, soft_ellipse)
        else:
            paste_child(im, planet, C.PLANET_IN_S6, soft_rect)
    im.save(OUT / f"{name}-in.png")


def eye(name):
    """Input for the way into the eye: e1 from the finished f, e2 from the finished e1."""
    prev, box = {"e1": ("f", C.E1_IN_F), "e2": ("e1", C.E2_IN_E1)}[name]
    parent = Image.open(ROOT / "scratch" / "stage" / f"{prev}.png").convert("RGB")
    crop_to(parent, box).save(OUT / f"{name}-in.png")


def cloud():
    parent = Image.open(ROOT / "scratch" / "stage" / "t2.png").convert("RGB")
    habitat = Image.open(ROOT / "scratch" / "stage" / "habitat.png").convert("RGB")
    guide = crop_to(parent, C.CLOUD_IN_T2)
    paste_child(guide, habitat, box_in(C.HAB_IN_T2, C.CLOUD_IN_T2),
               lambda size: soft_ellipse(size).point(lambda v: round(v * 0.62)))
    guide.save(OUT / "cloud-in.png")


# HUD regions in source pixels
C_PLANET_CLEAN = (830, 700, 1690, 1560)
C_HAB_CLEAN = (875, 1025, 1575, 1725)

if __name__ == "__main__":
    arg = sys.argv[1]
    if arg in C.SPACE:
        space(arg)
    elif arg in ("e1", "e2"):
        eye(arg)
    else:
        {"wave1": wave1, "wave2": wave2, "cloud": cloud}[arg]()
    print("written to", OUT)
