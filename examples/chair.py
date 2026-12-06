"""Wooden chair: 4 legs, seat, back with two slats."""
from jitterforge import *

a = Asset("chair", budget="furniture")
for x in (-0.19, 0.19):
    for z in (-0.19, 0.19):
        a.add(box(0.05, 0.45, 0.05).at(x, 0, z), "wood_dark")
a.add(box(0.46, 0.05, 0.46).at(0, 0.45, 0), "wood")
for x in (-0.19, 0.19):                                   # back posts continue the rear legs
    a.add(box(0.05, 0.5, 0.05).at(x, 0.5, -0.19), "wood_dark")
for y in (0.68, 0.88):
    a.add(box(0.38, 0.07, 0.03).at(0, y, -0.19), "wood")
a.save(gif=True)
