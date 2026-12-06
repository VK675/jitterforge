"""Shambling zombie, ~1.75 m: hunched, arms reaching, one leg dragging. Faces +Z; its left side is +X."""
from jitterforge import *

SKIN, SHIRT, PANTS, SHOE = "#7f8a62", "cloth_blue", "#4a4038", "#2e2620"
a = Asset("zombie", budget="character")
hunch = lambda m: m.rotate(x=22).move(0, 0, 0.02)   # upper body leans forward around the waist (y=0)

# legs: left foot forward, right dragging behind
a.add(box(0.12, 0.08, 0.26).at(0.11, 0, 0.12), SHOE)
a.add(box(0.12, 0.08, 0.26).rotate(y=-12).at(-0.12, 0, -0.14), SHOE)
a.add(tube([(0.11, 0.06, 0.08), (0.12, 0.47, 0.1), (0.1, 0.9, 0.0)], 0.07, radii=[0.06, 0.075, 0.095]), PANTS)
a.add(tube([(-0.12, 0.06, -0.16), (-0.12, 0.47, -0.1), (-0.1, 0.9, 0.0)], 0.07, radii=[0.06, 0.075, 0.095]), PANTS)
a.add(loft([ring(0.17, 0.11, 0.82, 8), ring(0.18, 0.12, 0.92, 8), ring(0.17, 0.11, 1.0, 8)]), PANTS)  # hips

# upper body, built upright at the waist (y=0) and then hunched
torso = loft([ring(0.17, 0.11, 0.0, 8), ring(0.19, 0.13, 0.28, 8), ring(0.22, 0.12, 0.46, 8), ring(0.1, 0.07, 0.54, 8)])
ribs = extrude([(0, 0), (0.05, 0.03), (0.1, 0), (0.12, 0.08), (0.09, 0.17), (0.04, 0.13), (-0.01, 0.16), (0.01, 0.07)], 0.03)\
    .move(0.04, 0.1, 0.115)                                                          # rip in the shirt, flesh showing
neck = cylinder(0.055, 0.12).at(0, 0.5, 0.01)
head = blob(0.11, 0.13, 0.12, sides=7).rotate(x=-18).at(0, 0.58, 0.05)   # head lifted, staring ahead
hair = blob(0.115, 0.07, 0.12, sides=7).rotate(x=-18).at(0, 0.74, 0.01)
jaw = box(0.11, 0.06, 0.03).rotate(x=-18).at(0, 0.6, 0.15)
eyes = [blob(0.022, 0.018, 0.01, 6, 2).move(x, 0.72, 0.15) for x in (-0.045, 0.045)]
waist = 0.95
up = lambda m: hunch(m).move(0, waist, 0)
a.add(up(torso), SHIRT)
a.add(up(ribs), "flesh")
a.add(up(neck), SKIN)
a.add(up(head), SKIN)
a.add(up(hair), "hair_black")
a.add(up(jaw), "black")
for e in eyes:
    a.add(up(e), "fire")

# arms: left reaches forward, right hangs lower; sleeves torn at the elbow
sh_l, sh_r = up(Mesh([(0.23, 0.44, 0.0)])).v[0], up(Mesh([(-0.23, 0.44, 0.0)])).v[0]
el_l, ha_l = sh_l + (0.03, -0.08, 0.3), sh_l + (0.0, -0.1, 0.58)
el_r, ha_r = sh_r + (-0.04, -0.26, 0.16), sh_r + (-0.02, -0.4, 0.42)
for sh, el, ha in ((sh_l, el_l, ha_l), (sh_r, el_r, ha_r)):
    a.add(tube([sh, el], 0.065, radii=[0.075, 0.06]), SHIRT)
    a.add(tube([el, ha], 0.05, radii=[0.05, 0.04]), SKIN)
    a.add(box(0.09, 0.05, 0.13).at(*(ha + (0, -0.03, 0.04))), SKIN)                          # hand
a.save(gif=True)
