"""Measure how tall each solid LanternTown model is along its two centre lines, for occlusion culling.
Writes blender/scripts/lt_profile.json: name -> {"across": h, "along": h, "cx": .., "cy": ..}
  across = height that is solid all the way along the WIDTH line through the middle of the depth
  along  = the same along the DEPTH line through the middle of the width
(0.42 of the size either side of the centre; front/back = width lines 0.34 of the depth off centre; across48/along48 = the same out to 0.48). nk.lt() turns these into OCCLUDER marks.
    Blender -b --factory-startup -P blender/scripts/lt_profile.py
"""
import json
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LT = os.path.join(ROOT, "web", "assets", "glb", "lt")
SOLID = ("house_", "townhouse_", "shop_", "hotel_", "tower_house", "warehouse_", "civic_hall", "clock_tower", "tower_keep")
cat = json.load(open(os.path.join(LT, "catalog.json")))
out = {}
for name, e in sorted(cat.items()):
    if not name.startswith(SOLID):
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(LT, e["file"]))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box]
    lo = Vector(min(p[i] for p in pts) for i in range(3))
    hi = Vector(max(p[i] for p in pts) for i in range(3))
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    w, d = e["width"], e["depth"]

    def top(x, y):
        hit, loc, *_ = bpy.context.scene.ray_cast(dg, Vector((x, y, hi.z + 5)), Vector((0, 0, -1)))
        return (loc.z - lo.z) if hit else 0.0

    N = 25
    across = min(top(cx + w * 0.42 * (2 * i / (N - 1) - 1), cy) for i in range(N))
    along = min(top(cx, cy + d * 0.42 * (2 * i / (N - 1) - 1)) for i in range(N))
    across48 = min(top(cx + w * 0.48 * (2 * i / (N - 1) - 1), cy) for i in range(N))
    along48 = min(top(cx, cy + d * 0.48 * (2 * i / (N - 1) - 1)) for i in range(N))
    front = min(top(cx + w * 0.46 * (2 * i / (N - 1) - 1), cy - d * 0.34) for i in range(N))
    back = min(top(cx + w * 0.46 * (2 * i / (N - 1) - 1), cy + d * 0.34) for i in range(N))
    out[name] = {"front": round(front, 2), "back": round(back, 2), "across": round(across, 2), "along": round(along, 2), "across48": round(across48, 2),
                 "along48": round(along48, 2), "h": round(hi.z - lo.z, 2)}
    print("PROFILE", name, out[name], "catalog", w, d, e["height"])
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lt_profile.json"), "w"), indent=1)
