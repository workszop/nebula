"""Shared geometry of the zoom chain.

Every level is one image. Each level except the first sits inside its parent:
`box` is the parent's pixel rectangle (x0, y0, x1, y1) that the level covers.
Source pixel sizes are listed so the boxes can be read without opening files.
"""

ROOT_W, ROOT_H = 6695, 7000          # original.jpg
TARGET = (4330, 2330)                # point of original.jpg the zoom leads to

PLANET_W, PLANET_H = 1984, 2074      # planet.jpeg
HAB_W, HAB_H = 1984, 2074            # habitat.jpeg
GEN_W, GEN_H = 1536, 1024            # generated bridge frames (3:2)


def centred(cx, cy, w, h):
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


# The photograph is a mosaic with a ragged black edge. The viewer starts from
# the largest rectangle of it that holds none of that edge.
A0_BOX = (230, 612, 6465, 6366)

# original.jpg -> native-resolution crop of the same photo
A1_BOX = (3130, 1130, 5530, 3530)

# Space stages s1..s6, each a generated frame. s1 is given in original.jpg
# pixels; every later one is a rectangle of the stage before it, in that stage's
# pixels, six times closer. The spot is chosen on the finished parent frame.
S1_IN_ROOT = centred(*TARGET, 384, 256)
STEP_W, STEP_H = GEN_W / 6, GEN_H / 6
S_IN_PARENT = {
    "s2": centred(GEN_W / 2, GEN_H / 2, STEP_W, STEP_H),
    "s3": centred(775, 510, STEP_W, STEP_H),          # the dust-wrapped young star
    "s4": centred(673, 491, STEP_W, STEP_H),          # its disc of dust
    "s5": centred(1017, 662, STEP_W, STEP_H),         # the gap swept clean in that disc
    "s6": centred(GEN_W / 2, GEN_H / 2, STEP_W, STEP_H),
}
SPACE = ["s1", "s2", "s3", "s4", "s5", "s6"]

# planet.jpeg sits in the middle of s6 and is already a small dot in s5
PLANET_IN_S6_W = 247.2
PLANET_IN_S6 = centred(GEN_W / 2, GEN_H / 2, PLANET_IN_S6_W, PLANET_IN_S6_W * PLANET_H / PLANET_W)
PLANET_IN_S5 = centred(GEN_W / 2, GEN_H / 2, PLANET_IN_S6_W / 6, PLANET_IN_S6_W / 6 * PLANET_H / PLANET_W)

# boxes in planet.jpeg pixels (centre of the baked reticle)
PLANET_AIM = (990, 1040)
T1_IN_PLANET = centred(*PLANET_AIM, 496, 496 * GEN_H / GEN_W)
# T2 inside T1, in T1 pixels: the river mouth south-west of the bay
T2_IN_T1 = centred(540, 640, GEN_W / 4, GEN_H / 4)
# habitat.jpeg inside T2, in T2 pixels (a quarter of its width)
HAB_IN_T2_W = GEN_W / 4
HAB_IN_T2 = centred(GEN_W / 2, GEN_H / 2, HAB_IN_T2_W, HAB_IN_T2_W * HAB_H / HAB_W)
# Mid-descent: keep the original outpost footprint fixed inside a wider cloud break.
CLOUD_IN_T2 = centred(GEN_W / 2, GEN_H / 2, GEN_W / 2, GEN_H / 2)

# boxes in habitat.jpeg pixels (the three figures on the path)
HAB_AIM = (1003, 1678)
H1_IN_HAB = centred(*HAB_AIM, 400, 400 * GEN_H / GEN_W)
F_IN_HAB = centred(*HAB_AIM, 120, 120 * GEN_H / GEN_W)

# The way round: from the last surface frame into one alien's eye, where the
# photograph the trip started from sits as a reflection. e1 is the face, e2 the
# eye; both are four times closer than the frame before.
E1_IN_F = centred(745, 400, GEN_W / 4, GEN_H / 4)          # in f pixels: the middle alien's head
E2_IN_E1 = centred(585, 566, GEN_W / 4, GEN_H / 4)         # in e1 pixels: its left eye
LOOP_CENTRE = (860, 570)                                   # in e2 pixels: the dark middle of the eye, clear of its highlight
LOOP_W = GEN_W * 0.2
A0_ASPECT = (A0_BOX[3] - A0_BOX[1]) / (A0_BOX[2] - A0_BOX[0])
LOOP_IN_E2 = centred(*LOOP_CENTRE, LOOP_W, LOOP_W * A0_ASPECT)   # the whole first picture again


def rel(inner, outer):
    """inner box expressed as fractions (x, y, w, h) of the outer box."""
    ow, oh = outer[2] - outer[0], outer[3] - outer[1]
    return ((inner[0] - outer[0]) / ow, (inner[1] - outer[1]) / oh,
            (inner[2] - inner[0]) / ow, (inner[3] - inner[1]) / oh)
