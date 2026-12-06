"""Hanging iron lantern with a glowing core."""
from jitterforge import *

a = Asset("lantern", budget="prop")
a.add(cylinder(0.11, 0.03, sides=6).at(0, 0, 0), "iron")                  # base plate
a.add(cylinder(0.06, 0.16, sides=6).at(0, 0.03, 0), "glow")               # flame glass
for k in range(6):                                                        # cage bars
    a.add(box(0.015, 0.17, 0.015).at(0.085, 0.03, 0).rotate(y=60 * k + 30), "iron")
a.add(cone(0.12, 0.09, sides=6).at(0, 0.2, 0), "iron")                    # roof
a.add(torus(0.035, 0.012, sides=6, ring_sides=4).rotate(x=90).at(0, 0.285, 0), "iron")  # hook ring
a.save(gif=True)
