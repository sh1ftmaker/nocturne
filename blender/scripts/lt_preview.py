"""Contact renders of shipped LanternTown GLBs, imported back through Blender's glTF importer (as nk previews do).

    Blender -b --factory-startup -P blender/scripts/lt_preview.py -- --names a,b,c --out file.png [--yaw 25] [--cols 4]
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LT = os.path.join(ROOT, "web", "assets", "glb", "lt")

ap = argparse.ArgumentParser()
ap.add_argument("--names", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--yaw", type=float, default=25)
ap.add_argument("--cols", type=int, default=4)
ap.add_argument("--cell", type=int, default=480)
ap.add_argument("--day", type=float, default=1.0)
ap.add_argument("--zoom", type=float, default=1.0)
ap.add_argument("--height", type=float, default=0.5)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.09, 0.06, 0.22, 1)
bg.inputs["Strength"].default_value = 1.3 * a.day
for rot, e, col in (((52, 0, 35), 2.2 * a.day, (1.0, 0.78, 0.85)), ((60, 0, -60), 0.8 * a.day, (0.6, 0.65, 1.0))):
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color = e, col
    sun.rotation_euler = [math.radians(v) for v in rot]
    sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.lens = 50
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = sc.render.resolution_y = a.cell

names = a.names.split(",")
tiles = []
for name in names:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(LT, name + ".glb"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    lo = Vector(min(p[i] for p in pts) for i in range(3))
    hi = Vector(max(p[i] for p in pts) for i in range(3))
    c = (lo + hi) / 2
    c.z = lo.z + (hi.z - lo.z) * a.height
    r = (hi - lo).length / 2
    dist = r * 2.75 / a.zoom
    yaw = math.radians(a.yaw)
    el = math.radians(10)
    cam.location = c + Vector((math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el))) * dist
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    tmp = a.out + ".tmp.png"
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp)
    px = np.empty(a.cell * a.cell * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    tiles.append(px.reshape(a.cell, a.cell, 4))
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)

cols = min(a.cols, len(tiles))
rows = math.ceil(len(tiles) / cols)
sheet = np.zeros((rows * a.cell, cols * a.cell, 4), dtype=np.float32)
for i, t in enumerate(tiles):
    r, cc = i // cols, i % cols
    y = (rows - 1 - r) * a.cell
    sheet[y:y + a.cell, cc * a.cell:(cc + 1) * a.cell] = t
out = bpy.data.images.new("sheet", cols * a.cell, rows * a.cell, alpha=True)
out.pixels.foreach_set(sheet.ravel())
out.file_format = "PNG"
out.filepath_raw = a.out
out.save()
os.remove(a.out + ".tmp.png")
print("PREVIEW", a.out)
