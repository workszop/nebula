"""Assemble the zoom layers and their manifest.

Usage: python3 tools/build.py [id ...]
With ids, only those layers are written again (the manifest always is).
Reads the source pictures (original.jpg, scratch/*-clean.png, img/*.png) and
writes layers/*.webp plus layers/manifest.js. Stops at the first level whose
source picture does not exist yet, so the chain can be built stage by stage.

Finished levels are cached as PNG in scratch/stage/. With ids given, every
other level is taken from that cache, which turns a three-minute build into
seconds; run without ids after changing a level that others depend on.

Each level is placed on a rectangle of its parent. Where a level was repainted
from that rectangle, its outer band is nudged toward the parent's broad colours
so the soft edge the viewer draws has nothing to reveal. The finished space
stages are also kept as PNG in scratch/stage/: the next stage is repainted from
a crop of exactly what the viewer shows.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

import chain as C

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "layers"
STAGE = ROOT / "scratch" / "stage"

GEN_BOX = (0, 0, C.GEN_W, C.GEN_H)
PLANET_BOX = (0, 0, C.PLANET_W, C.PLANET_H)
HAB_BOX = (0, 0, C.HAB_W, C.HAB_H)
A0_W = 2560


def gen(name):
    return lambda: Image.open(ROOT / "img" / f"{name}.png").convert("RGB").resize((C.GEN_W, C.GEN_H), Image.LANCZOS)


def photo(box, width=None):
    def load():
        im = Image.open(ROOT / "original.jpg").convert("RGB").crop(box)
        if width:
            im = im.resize((width, round(width * im.height / im.width)), Image.LANCZOS)
        return im
    return load


def clean(name):
    return lambda: Image.open(ROOT / "scratch" / f"{name}-clean.png").convert("RGB")


# id, loader, rectangle inside the parent as fractions, soft edge width (fraction
# of the shorter side), strength of the colour match toward the parent at the
# border (0 = none) and in the interior. A frame that only adds detail to a crop
# of the real photo takes all of its broad colour from it (inner = 1); with
# broad, a frame in which something new appears keeps that object's own shading.
# carry: the frame was repainted from its parent before the parent was matched,
# so it first receives the same correction the parent got at that spot.
# fade = [a, b]: the level is invisible until its longer side reaches a times the
# stage's shorter side, and fully there at b.
LEVELS = [
    dict(id="a0", load=photo(C.A0_BOX, A0_W), rect=None, feather=0, match=0),
    dict(id="a1", load=photo(C.A1_BOX), rect=C.rel(C.A1_BOX, C.A0_BOX), feather=0.04, match=0),
    dict(id="s1", load=gen("s1"), rect=C.rel(C.S1_IN_ROOT, C.A1_BOX), feather=0.16, match=1.0, inner=1.0),
    dict(id="s2", load=gen("s2"), rect=C.rel(C.S_IN_PARENT["s2"], GEN_BOX), feather=0.16, match=1.0, inner=1.0, broad=True),
    dict(id="s3", load=gen("s3"), rect=C.rel(C.S_IN_PARENT["s3"], GEN_BOX), feather=0.16, match=1.0, inner=1.0, broad=True),
    dict(id="s4", load=gen("s4"), rect=C.rel(C.S_IN_PARENT["s4"], GEN_BOX), feather=0.16, match=1.0, inner=1.0, broad=True),
    dict(id="s5", load=gen("s5"), rect=C.rel(C.S_IN_PARENT["s5"], GEN_BOX), feather=0.16, match=1.0, inner=1.0, broad=True),
    dict(id="s6", load=gen("s6"), rect=C.rel(C.S_IN_PARENT["s6"], GEN_BOX), feather=0.16, match=1.0, inner=1.0, broad=True),
    dict(id="planet", load=clean("planet"), rect=C.rel(C.PLANET_IN_S6, GEN_BOX), feather=0.14, match=0.8),
    # t1 repaints a patch of the painted planet in a crisper hand. It takes all of
    # its broad colour from the planet, has a wide soft edge and only comes in as
    # it grows, so the patch never shows as a sharper rectangle on the globe.
    dict(id="t1", load=gen("t1"), rect=C.rel(C.T1_IN_PLANET, PLANET_BOX), feather=0.30, match=1.0, inner=1.0,
         fade=[0.30, 1.0]),
    dict(id="t2", load=gen("t2"), rect=C.rel(C.T2_IN_T1, GEN_BOX), feather=0.20, match=1.0, carry=True,
         fade=[0.30, 1.0]),
    # The cloud break reveals the river and landing pad before the mist clears.
    dict(id="cloud", load=gen("cloud"), rect=C.rel(C.CLOUD_IN_T2, GEN_BOX), feather=0.18,
         match=1.0, inner=0.0, fade=[0.30, 0.85]),
    dict(id="habitat", load=clean("habitat"), rect=C.rel(C.HAB_IN_T2, C.CLOUD_IN_T2),
         feather=0.22, match=0, fade=[0.70, 1.30]),
    dict(id="h1", load=gen("h1"), rect=C.rel(C.H1_IN_HAB, HAB_BOX), feather=0.14, match=1.0, inner=0.3),
    dict(id="f", load=gen("f"), rect=C.rel(C.F_IN_HAB, C.H1_IN_HAB), feather=0.14, match=1.0, carry=True),
    # into the eye: crisper repaints of a small patch, so the same recipe as t1
    dict(id="e1", load=gen("e1"), rect=C.rel(C.E1_IN_F, GEN_BOX), feather=0.26, match=1.0, inner=1.0,
         fade=[0.30, 1.0]),
    dict(id="e2", load=gen("e2"), rect=C.rel(C.E2_IN_E1, GEN_BOX), feather=0.24, match=1.0, inner=0.4,
         fade=[0.30, 1.0]),
]

# The first picture again, inside the last one: this closes the loop. It shows
# dimly (`min`) while small and reaches full strength between `fade` sizes; its
# soft edge is wide, so it reads as a reflection in the eye.
LOOP = dict(rect=C.rel(C.LOOP_IN_E2, GEN_BOX), feather=0.25, fade=[0.10, 2.0], min=0.30)


def lowpass_diff(under, own, sigma):
    return np.stack([gaussian_filter(under[..., c], sigma) - gaussian_filter(own[..., c], sigma)
                     for c in range(3)], axis=-1)


def match_border(child, parent, rect, strength, inner=0.0, broad=False, band=0.24):
    """Pull the child toward the parent's low-frequency colour: fully in the
    outer band, by `inner` in the middle. With `broad` the middle follows only
    the parent's very broad tone, so an object that first appears in the child
    keeps its own light and shade."""
    w, h = child.size
    pw, ph = parent.size
    box = (rect[0] * pw, rect[1] * ph, (rect[0] + rect[2]) * pw, (rect[1] + rect[3]) * ph)
    under = np.asarray(parent.resize((w, h), Image.BICUBIC, box=box), dtype=np.float32)
    own = np.asarray(child, dtype=np.float32)
    fine = lowpass_diff(under, own, 0.05 * min(w, h))
    wide = lowpass_diff(under, own, 0.16 * min(w, h)) if broad else fine
    x = np.minimum(np.arange(w), np.arange(w)[::-1]) / (band * min(w, h))
    y = np.minimum(np.arange(h), np.arange(h)[::-1]) / (band * min(w, h))
    d = np.clip(np.minimum(x[None, :], y[:, None]), 0, 1)
    edge = (1 - d * d * (3 - 2 * d))[..., None]
    out = own + strength * (edge * fine + (1 - edge) * inner * wide)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def carry_over(child, rect, parent_raw, parent_done):
    """Apply to the child the smooth correction its parent received at `rect`."""
    delta = np.asarray(parent_done, dtype=np.float32) - np.asarray(parent_raw, dtype=np.float32)
    ph, pw = delta.shape[:2]
    sigma = 0.01 * min(pw, ph)
    delta = np.stack([gaussian_filter(delta[..., c], sigma) for c in range(3)], axis=-1)
    x0, y0 = rect[0] * pw, rect[1] * ph
    x1, y1 = x0 + rect[2] * pw, y0 + rect[3] * ph
    xs = np.clip(np.linspace(x0, x1, child.width).round().astype(int), 0, pw - 1)
    ys = np.clip(np.linspace(y0, y1, child.height).round().astype(int), 0, ph - 1)
    local = gaussian_filter(delta[np.ix_(ys, xs)], (4, 4, 0))
    out = np.asarray(child, dtype=np.float32) + local
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def main():
    only = set(sys.argv[1:])
    OUT.mkdir(exist_ok=True)
    STAGE.mkdir(parents=True, exist_ok=True)
    manifest = []
    parent = parent_raw = None
    for lv in LEVELS:
        try:
            im = lv["load"]()
        except FileNotFoundError as err:
            print(f"stopped before {lv['id']}: {Path(err.filename).name} is missing")
            break
        raw = im
        cached = STAGE / f"{lv['id']}.png"
        fresh = not only or lv["id"] in only or not cached.exists()
        if not fresh:
            im = Image.open(cached).convert("RGB")
        else:
            if lv.get("carry"):
                im = carry_over(im, lv["rect"], parent_raw, parent)
            if parent is not None and lv["match"] > 0:
                im = match_border(im, parent, lv["rect"], lv["match"], lv.get("inner", 0.0), lv.get("broad", False))
            im.save(cached)
        path = OUT / f"{lv['id']}.webp"
        if fresh or not path.exists():
            im.save(path, "WEBP", quality=88, method=6)
        entry = dict(id=lv["id"], src=f"layers/{lv['id']}.webp", w=im.width, h=im.height,
                     rect=lv["rect"], feather=lv["feather"])
        if "fade" in lv:
            entry["fade"] = lv["fade"]
        manifest.append(entry)
        print(f"{lv['id']:8s} {im.width}x{im.height}  {path.stat().st_size / 1024:7.0f} kB")
        parent, parent_raw = im, raw
    text = ("// Written by tools/build.py. rect = [x, y, w, h] inside the parent level, as fractions.\n"
            "window.NEBULA_LEVELS = " + json.dumps(manifest, indent=1) + ";\n")
    if len(manifest) == len(LEVELS):
        text += ("// The first level again, as a rectangle inside the last one.\n"
                 "window.NEBULA_LOOP = " + json.dumps(LOOP) + ";\n")
    (OUT / "manifest.js").write_text(text)


if __name__ == "__main__":
    main()
