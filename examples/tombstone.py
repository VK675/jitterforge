"""Gothic tombstone with a carved cross, on a plinth beside a dirt mound."""
from jitterforge import *

a = Asset("tombstone", budget="prop")
outline = [(-0.25, 0), (0.25, 0), (0.25, 0.55)] + arc(0.25, 0, 180, 6, 0, 0.55)[1:-1] + [(-0.25, 0.55)]
cross = extrude([(-0.07, 0), (0.07, 0), (0.07, 0.12), (0.2, 0.12), (0.2, 0.2), (0.07, 0.2),
                 (0.07, 0.3), (-0.07, 0.3), (-0.07, 0.2), (-0.2, 0.2), (-0.2, 0.12), (-0.07, 0.12)], 0.02)
stone = extrude(outline, 0.1)                            # bottom at y=0, front face at z=0.05
cross = cross.scale(0.6).at(0, 0.37, 0.055)              # on the front face, in the slab's own space
lean = lambda m: m.rotate(x=-4).move(0, 0.08, 0)         # same transform for both: the cross stays on the slab
a.add(lean(stone), "stone")
a.add(lean(cross), "stone_dark")
a.add(box(0.62, 0.1, 0.22).at(0, 0, 0), "stone_dark")                                # plinth on the ground
a.add(rock(0.9, seed=3, sides=7).scale(1, 0.25, 0.8).at(0, 0, 0.3), "dirt")         # mound on the ground
a.save(gif=True)
