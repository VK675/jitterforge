"""Cracked gothic tombstone on a dirt mound."""
from psxforge import *

a = Asset("tombstone", budget="prop")
outline = [(-0.25, 0), (0.25, 0), (0.25, 0.55)] + arc(0.25, 0, 180, 6, 0, 0.55)[1:-1] + [(-0.25, 0.55)]
a.add(extrude(outline, 0.1).rotate(x=-4).at(0, 0.08, 0), "stone")
a.add(box(0.62, 0.1, 0.22).at(0, 0, 0), "stone_dark")                    # plinth
a.add(extrude([(-0.07, 0), (0.07, 0), (0.07, 0.12), (0.2, 0.12), (0.2, 0.2), (0.07, 0.2),
               (0.07, 0.3), (-0.07, 0.3), (-0.07, 0.2), (-0.2, 0.2), (-0.2, 0.12), (-0.07, 0.12)], 0.02)
      .scale(0.6).at(0, 0.45, 0.055), "stone_dark")                       # carved cross
a.add(rock(0.9, seed=3, sides=7).scale(1, 0.25, 0.8).at(0, -0.06, 0.25), "dirt")  # grave mound
a.save(gif=True)
