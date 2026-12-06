"""Minimal .glb writer: flat-shaded triangles, one node per part, one material per colour."""
import json
import struct

import numpy as np

from .palette import linear


def write_glb(path, name, parts, generator="jitterforge", emissive_strength=3.0):
    """parts: list of dicts {name, pivot (3,), groups: {(color_key, rgb, glow): tris (k,3,3)}}"""
    bin_ = bytearray()
    views, accessors, meshes, nodes, materials = [], [], [], [], []
    mat_index = {}

    def view(data, target):
        while len(bin_) % 4:
            bin_.append(0)
        views.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": len(data), "target": target})
        bin_.extend(data)
        return len(views) - 1

    def material(key, rgb, glow):
        if (key, glow) not in mat_index:
            m = {"name": key, "pbrMetallicRoughness": {
                "baseColorFactor": [*linear(rgb), 1.0], "metallicFactor": 0.0, "roughnessFactor": 1.0}}
            if glow:
                m["emissiveFactor"] = list(linear(rgb))
                m["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": emissive_strength}}
            materials.append(m)
            mat_index[(key, glow)] = len(materials) - 1
        return mat_index[(key, glow)]

    for part in parts:
        prims = []
        for (key, rgb, glow), tris in part["groups"].items():
            pos = (np.asarray(tris, np.float32) - np.asarray(part["pivot"], np.float32)).reshape(-1, 3)
            a, b, c = pos[0::3], pos[1::3], pos[2::3]
            n = np.cross(b - a, c - a)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            nrm = np.repeat(n, 3, axis=0).astype(np.float32)
            accessors.append({"bufferView": view(pos.tobytes(), 34962), "componentType": 5126,
                              "count": len(pos), "type": "VEC3",
                              "min": pos.min(0).tolist(), "max": pos.max(0).tolist()})
            accessors.append({"bufferView": view(nrm.tobytes(), 34962), "componentType": 5126,
                              "count": len(nrm), "type": "VEC3"})
            prims.append({"attributes": {"POSITION": len(accessors) - 2, "NORMAL": len(accessors) - 1},
                          "material": material(key, rgb, glow)})
        meshes.append({"name": part["name"], "primitives": prims})
        node = {"name": part["name"], "mesh": len(meshes) - 1}
        if any(part["pivot"]):
            node["translation"] = [float(x) for x in part["pivot"]]
        nodes.append(node)

    nodes.append({"name": name, "children": list(range(len(nodes)))})
    gltf = {"asset": {"version": "2.0", "generator": generator},
            "scene": 0, "scenes": [{"name": name, "nodes": [len(nodes) - 1]}],
            "nodes": nodes, "meshes": meshes, "materials": materials,
            "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(bin_)}]}
    if any("extensions" in m for m in materials):
        gltf["extensionsUsed"] = ["KHR_materials_emissive_strength"]
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    bin_ += b"\0" * (-len(bin_) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(bin_)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack("<II", len(bin_), 0x004E4942))
        f.write(bin_)
