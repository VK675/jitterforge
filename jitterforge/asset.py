"""Asset: collect coloured parts, check them, export .glb + preview sheet (+ optional turntable GIF)."""
import os

import numpy as np

from . import contact, render
from .gltf import write_glb
from .palette import GLOWING, rgb

BUDGETS = {"tiny": 150, "prop": 300, "weapon": 400, "furniture": 400, "character": 800,
           "creature": 1000, "vehicle": 1200, "building": 1500, "scene": 5000}


class Asset:
    """Build a model from parts.

        a = Asset("lantern", budget="prop")
        a.add(cylinder(0.08, 0.3), "iron")
        a.add(cylinder(0.06, 0.2), "glow")          # glow/fire/magic/toxic colours are emissive
        a.save()                                    # psx_out/lantern.glb + lantern_preview.png

    part="lid", pivot=(x, y, z) puts geometry in its own node whose origin is the pivot,
    so a game can rotate it (doors, lids, wheels, turrets).
    """

    def __init__(self, name, budget="prop", out="psx_out"):
        self.name = name
        self.budget = BUDGETS[budget] if isinstance(budget, str) else int(budget)
        self.budget_name = budget if isinstance(budget, str) else "custom"
        self.out = out
        self.items = []    # (mesh, color_key, rgb, glow, part)
        self.pivots = {}

    def add(self, mesh, color="stone", part=None, pivot=None, glow=None):
        key = color if isinstance(color, str) else "#%02x%02x%02x" % tuple(int(c * 255) for c in color)
        g = (color in GLOWING) if glow is None else glow
        part = part or "body"
        if pivot is not None:
            self.pivots[part] = tuple(float(x) for x in pivot)
        self.items.append((mesh, key, rgb(color), g, part))
        return mesh

    @property
    def tris(self):
        return sum(m.tris for m, *_ in self.items)

    # ------------------------------------------------------------------ checks
    def check(self):
        """Return a list of warnings: budget, inside-out parts, floating parts."""
        warns = []
        if self.tris > self.budget:
            warns.append(f"over budget: {self.tris} tris > {self.budget} ({self.budget_name}); "
                         "cut sides on round parts or merge small details")
        for k, (m, key, *_r) in enumerate(self.items):
            if m.tris and m.volume() < -1e-9:
                warns.append(f"part #{k} ({key}) is inside-out: call .flip() on it")
        idx = [k for k, (m, *_r) in enumerate(self.items) if m.tris]
        if len(idx) > 1:
            meshes = [self.items[k][0] for k in idx]
            allv = np.vstack([m.v for m in meshes])
            tol = max(float((allv.max(0) - allv.min(0)).max()) * 0.005, 0.002)
            for j in contact.unsupported(meshes, tol):
                k = idx[j]
                warns.append(f"part #{k} ({self.items[k][1]}) is floating: it touches nothing that "
                             "reaches the ground. Sink it into its support or move it down")
            floor = allv[:, 1].min()
            for j in contact.hovering(meshes, tol, floor, float(allv[:, 1].max() - floor)):
                k = idx[j]
                gap = 100 * (meshes[j].bounds()[0][1] - floor)
                warns.append(f"part #{k} ({self.items[k][1]}) hovers {gap:.1f} cm above the ground with most of "
                             "its bottom resting on nothing (the lowest part sets the ground). Lower it")
        return warns

    # ------------------------------------------------------------------ output
    def _arrays(self, offset):
        tris, cols, glow = [], [], []
        for m, key, c, g, part in self.items:
            if not m.tris:
                continue
            t = m.v[m.f] + offset
            tris.append(t)
            cols.append(np.tile(c, (len(t), 1)))
            glow.append(np.full(len(t), g))
        return np.concatenate(tris), np.concatenate(cols), np.concatenate(glow)

    def save(self, preview=True, gif=False, ground=True, center=True, quiet=False):
        """Write <out>/<name>.glb and <name>_preview.png (and <name>.gif). Returns the .glb path.

        ground: lowest point on y = 0.  center: bounding box centred on X and Z.
        """
        if not self.items:
            raise ValueError("nothing added")
        os.makedirs(self.out, exist_ok=True)
        allv = np.vstack([m.v for m, *_ in self.items if m.tris])
        lo, hi = allv.min(0), allv.max(0)
        off = np.zeros(3)
        if center:
            off[0], off[2] = -(lo[0] + hi[0]) / 2, -(lo[2] + hi[2]) / 2
        if ground:
            off[1] = -lo[1]
        lo, hi = lo + off, hi + off

        parts = {}
        for m, key, c, g, part in self.items:
            if not m.tris:
                continue
            p = parts.setdefault(part, {"name": part, "pivot": np.asarray(self.pivots.get(part, (0, 0, 0))) + off,
                                        "groups": {}})
            if part not in self.pivots:
                p["pivot"] = np.zeros(3)
            grp = p["groups"].setdefault((key, c, g), [])
            grp.append(m.v[m.f] + off)
        for p in parts.values():
            p["groups"] = {k: np.concatenate(v) for k, v in p["groups"].items()}
        glb = os.path.join(self.out, f"{self.name}.glb")
        write_glb(glb, self.name, list(parts.values()))

        size = hi - lo
        warns = self.check()
        status = "OK" if self.tris <= self.budget else "OVER"
        line = (f"{self.name}: {self.tris}/{self.budget} tris ({self.budget_name}) {status} | "
                f"{size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} m (W x H x D) | "
                f"{len({(k, g) for _, k, _, g, _ in self.items})} colours | {len(parts)} part(s)")
        tris, cols, glow = self._arrays(off)
        ctr = (lo + hi) / 2
        radius = max(np.linalg.norm(tris.reshape(-1, 3) - ctr, axis=1).max(), 1e-3)
        written = [glb]
        if preview:
            png = os.path.join(self.out, f"{self.name}_preview.png")
            render.sheet(tris, cols, glow, ctr, radius, line, png)
            written.append(png)
        if gif:
            g = os.path.join(self.out, f"{self.name}.gif")
            render.turntable(tris, cols, glow, ctr, radius, g)
            written.append(g)
        if not quiet:
            print(line)
            for w in warns:
                print("  WARNING:", w)
            for w in written:
                print("  wrote", w)
        return glb
