<div align="center">

# jitterforge

**A Claude skill that builds PS1-style low-poly 3D models in code, then looks at its own render and fixes what's wrong.**

No Blender · no GPU · no API keys · just `numpy` + `Pillow`

<img src="docs/graveyard_scene.gif" width="640" alt="A PS1-style graveyard diorama spinning: crypt, dead tree, iron fence, tombstones, coffin, lamp post">

<sub>The diorama above is one Python file: 9 props, 1,720 triangles, procedural 64 px textures. Rendered by jitterforge's own PS1 rasterizer.</sub>

</div>

---

## Why

Text-to-3D AI gives you a lumpy 30k-triangle blob that has to be cleaned up and still doesn't look like 1998.
jitterforge goes the other way. Claude writes the model as a short Python script out of boxes, tubes and lathes,
on a real triangle budget, in a real PS1 style. The result is a clean, engine-ready `.glb` and a script you can still edit.

The trick is the **feedback loop**. Every build renders a 4-view preview sheet. Claude reads it like you would
and fixes what's wrong: a floating part, a leg that's too thin, a silhouette that doesn't read.

<div align="center">
<img src="docs/zombie_preview.png" width="560" alt="4-view preview sheet of a low-poly zombie: front, right side, 3/4 front, 3/4 back, with a metre grid">
<img src="docs/zombie.gif" width="400" alt="The zombie turning in the PS1 look">

<sub>What Claude sees after each build (left) and the final turntable (right). <a href="examples/zombie.py">examples/zombie.py</a>, 686 tris.</sub>
</div>

It also gets told when something is physically wrong. Here is a real session, three rounds:

<div align="center">
<img src="docs/loop.png" width="900" alt="Three rounds of building a tombstone: round 1 the plinth hovers above the ground and a warning fires; round 2 the carved cross disappeared inside the slab; round 3 fixed">
</div>

Round 1's actual output:

```text
tombstone: 116/300 tris (prop) OK | 0.89 x 0.95 x 0.65 m (W x H x D) | 3 colours | 1 part(s)
  WARNING: part #2 (stone_dark) hovers 6.0 cm above the ground with most of its bottom resting on nothing
           (the lowest part sets the ground). Lower it
```

## Features

- **Self-checking.** Triangle budgets per asset class, inside-out parts, parts floating in mid-air,
  parts hovering just above the ground. These checks test real surface contact, not just bounding boxes.
- **Actually PS1.** Each material gets a procedural 64 px texture: tileable, 16 colours, 15-bit colour,
  ordered dithering, nearest filtering. Ground shade is baked into vertex colours. The GIF renderer snaps
  vertices to whole pixels, warps textures affinely and adds fog, like the real hardware.
- **Packs that match.** `Pack` keeps a set of assets in one style (same textures per material, same
  texel density) and renders a contact sheet so the odd one out is obvious.
- **Engine-ready.** glTF 2.0 `.glb` with metres, +Y up, model facing +Z, pivot on the ground.
  One node per moving part (doors, lids) with its own pivot.
- **Editable.** Every model is a short script. Change a number and rebuild in a couple of seconds (GIFs take longer).

<div align="center">
<img src="docs/graveyard_sheet.png" width="720" alt="Contact sheet of the graveyard pack: tombstone, celtic cross, iron fence, dead tree, lamp post, coffin, skull, crypt, grave mound">

<sub>The graveyard pack's contact sheet. <a href="examples/graveyard.py">examples/graveyard.py</a></sub>
</div>

## Install

```bash
git clone https://github.com/VK675/jitterforge ~/.claude/skills/jitterforge
pip install numpy pillow        # or skip it: Claude makes a venv on first use
```

Then ask Claude Code:

> make a PS1-style haunted well with a rope and bucket

> low-poly sword for a boomer shooter, rusty, under 400 tris

> a PSX graveyard asset pack: 6 props in one style, then a diorama with all of them

> here's my concept art [image], turn it into a PS1 model

## How a model looks in code

```python
from jitterforge import *

a = Asset("lantern", budget="prop")
a.add(cylinder(0.11, 0.03).at(0, 0, 0), "iron")                       # base plate
a.add(cylinder(0.06, 0.16).at(0, 0.03, 0), "glow")                    # glowing glass (emissive)
for k in range(6):                                                    # cage bars, swung around the axis
    a.add(box(0.015, 0.17, 0.015).at(0.085, 0.03, 0).rotate(y=60 * k + 30), "iron")
a.add(cone(0.12, 0.09).at(0, 0.2, 0), "iron")                         # roof
a.add(torus(0.035, 0.012, 6, 4).rotate(x=90).at(0, 0.285, 0), "iron")  # hook ring
a.save(gif=True)   # psx_out/lantern.glb, lantern_preview.png, lantern.gif
```

Shapes: `box`, `cylinder`, `cone`, `sphere`, `blob`, `rock`, `lathe`, `extrude` (concave outlines are fine),
`prism`, `tube` (limbs, branches, horns), `torus`, `loft` + `ring` (torsos), `plane`.
Transforms: `move`, `at`, `rotate`, `scale`, `taper`, `bend`, `jitter`, `mirror`, `symmetric`.
Full list in [reference.md](reference.md).

You can also use it without Claude: `PYTHONPATH=~/.claude/skills/jitterforge python my_model.py`.

## Compared to the alternatives

| | jitterforge | [blender-mcp](https://github.com/ahujasid/blender-mcp) | [MoGen](https://github.com/krazyjakee/MoGen) | [blender-skills](https://github.com/arjun988/blender-skills) `psx-horror-style` | Meshy / Tripo / Rodin |
|---|---|---|---|---|---|
| Needs | Python + numpy + Pillow | Blender + addon (one-line installer) | its own CLI | Blender + MCP | paid API |
| Model is | an editable Python script | Blender scene | an editable `.mog` DSL file | Blender scene | a dense AI mesh |
| Sees its result | 4-view sheet every build | `look`: multi-view sheets, animation strips | headless thumbnail | via Blender MCP | no |
| Automatic checks | budget, inside-out, floating, hovering | no | validation diagnostics | no | no |
| PS1 look | built in: 64 px 16-colour 15-bit dithered textures, tri budgets, PS1 GIF renderer | no | no | style guide text | "low-poly" mode |

blender-mcp is the right tool when you want all of Blender, including AI generation (`generate_3d`).
MoGen is a general procedural DSL. jitterforge does one job: crisp PS1 assets at 100-700 triangles,
offline, free, editable, with checks that catch what a quick glance misses.

## In your engine

- **Godot 4 / Blender**: drag the `.glb` in.
- **three.js**: `GLTFLoader`.
- **Unity**: install [glTFast](https://github.com/Unity-Technologies/com.unity.cloud.gltfast).

For the PS1 wobble and affine warp *in-engine*, pair it with a PSX shader, e.g.
[godot-psx-style-demo](https://github.com/MenacingMecha/godot-psx-style-demo).

## License

MIT. Models you make with it are yours.
