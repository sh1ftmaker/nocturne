"""NOCTURNE park guests: three faceless, indistinct ADULT figures -> web/assets/glb/guests.glb.

For i in 0..2 the file holds five top-level nodes: body_<i>, legL_<i>, legR_<i>, armL_<i>, armR_<i>.
All three guests stand on the same spot (feet at the origin, facing Blender -Y = three.js +Z),
1.78 m tall. body_<i> has its origin at the feet; each leg at its hip; each arm at its shoulder,
so a node's own position is its place relative to the feet and rotation.x swings the limb
(three.js: negative rotation.x swings a limb forward). L is the guest's own left (+X).
Colour is in vertex colours on ONE shared material ("guest"), so every node is a single mesh.
  0 = man in a dark evening suit, 1 = woman in a plum cocktail dress, 2 = long slate-teal coat.

Run: Blender -b --factory-startup --python-exit-code 1 -P build_guests.py [-- --no-preview]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import nk  # noqa: E402
from mathutils import Vector  # noqa: E402

V = Vector
TAU = math.tau
HIP = (0.095, 0.0, 0.93)
SHOULDER = (0.205, 0.0, 1.425)


class Part:
    """Accumulates one node's mesh (world coordinates) with a colour per face."""

    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def add(self, verts, faces, colors):
        n = len(self.v)
        self.v += [V(p) for p in verts]
        for k, face in enumerate(faces):
            self.f.append([n + i for i in face])
            self.c.append(colors[k] if isinstance(colors, list) else colors)

    def loft(self, rings, seg, colors, cap0=True, cap1=True, phase=0.0):
        """rings = [(cx, cy, z, rx, ry)] bottom to top; colors = one hex, or one per band."""
        bands = len(rings) - 1
        cols = colors if isinstance(colors, list) else [colors] * bands
        verts = [(cx + rx * math.cos(i / seg * TAU + phase), cy + ry * math.sin(i / seg * TAU + phase), z)
                 for cx, cy, z, rx, ry in rings for i in range(seg)]
        faces, fc = [], []
        for k in range(bands):
            a, b = k * seg, (k + 1) * seg
            for i in range(seg):
                j = (i + 1) % seg
                faces.append([a + i, a + j, b + j, b + i])
                fc.append(cols[k])
        for cap, ring, col, up in ((cap0, 0, cols[0], False), (cap1, bands, cols[-1], True)):
            if cap:
                base = ring * seg
                loop = [base + i for i in range(seg)]
                faces.append(loop if up else loop[::-1])
                fc.append(col)
        self.add(verts, faces, fc)

    def tris(self):
        return sum(len(f) - 2 for f in self.f)


def head(p, skin, cz=1.655):
    """Smooth featureless head: 1.54 to 1.765 before hair."""
    rings = [(0, -0.012, cz - 0.112, 0.038, 0.042), (0, -0.008, cz - 0.08, 0.068, 0.078),
             (0, 0.0, cz - 0.03, 0.084, 0.096), (0, 0.004, cz + 0.025, 0.087, 0.101),
             (0, 0.006, cz + 0.07, 0.074, 0.088), (0, 0.006, cz + 0.099, 0.045, 0.055)]
    p.loft(rings, 9, skin)


def hair(p, color, front, side, back, grow=1.1, cz=1.655, seg=10):
    """Cap of hair; front/side/back = height of the hairline relative to the head centre."""
    top = cz + 0.1 + 0.025
    verts = []
    levels = 5
    for k in range(levels):
        t = k / levels
        for i in range(seg):
            a = i / seg * TAU
            s = math.sin(a)  # -1 front, +1 back
            low = side + (back - side) * max(s, 0) ** 1.5 + (front - side) * max(-s, 0) ** 1.5
            z = cz + low + (top - cz - low) * math.sin(t * math.pi / 2)
            h = (z - cz - 0.004) / 0.125
            r = max(0.0, 1 - max(h, 0) ** 2) ** 0.5
            if h < -0.5:
                r = 1 - (-0.5 - h) * 0.12
            verts.append((0.087 * grow * r * math.cos(a), 0.004 + 0.101 * grow * r * s, z))
    verts.append((0, 0.006, top))
    last = len(verts) - 1
    faces = []
    for k in range(levels - 1):
        a, b = k * seg, (k + 1) * seg
        faces += [[a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i] for i in range(seg)]
    a = (levels - 1) * seg
    faces += [[a + i, a + (i + 1) % seg, last] for i in range(seg)]
    p.add(verts, faces, color)


def shoe(p, x, color, heel=False):
    """Rounded shoe pointing toward -Y."""
    sections = [(0.062, 0.034, 0.036, 0.036), (0.0, 0.05, 0.05, 0.05), (-0.085, 0.052, 0.036, 0.036),
                (-0.15, 0.032, 0.022, 0.022)]  # (y, half width, half height, centre z)
    if heel:
        sections = [(0.055, 0.026, 0.03, 0.075), (0.0, 0.04, 0.04, 0.06), (-0.08, 0.04, 0.025, 0.026),
                    (-0.135, 0.02, 0.015, 0.016)]
    seg = 6
    verts = []
    for y, w, h, z in sections:
        for i in range(seg):
            a = i / seg * TAU - math.pi / 2
            verts.append((x + w * math.cos(a), y, max(0.0, z + h * math.sin(a))))
    faces = []
    for k in range(len(sections) - 1):
        a, b = k * seg, (k + 1) * seg
        faces += [[a + i, b + i, b + (i + 1) % seg, a + (i + 1) % seg] for i in range(seg)]
    faces.append([i for i in range(seg)])
    faces.append([(len(sections) - 1) * seg + i for i in range(seg)][::-1])
    p.add(verts, faces, color)
    if heel:
        p.loft([(x, 0.052, 0.0, 0.009, 0.009), (x, 0.048, 0.062, 0.016, 0.018)], 5, color, cap1=False)


def leg(side, thigh, knee_col, shin, shoe_col, slim=1.0, heel=False):
    p = Part()
    x = HIP[0] * side
    k = slim
    rings = [(x * 0.98, 0.012, 0.075, 0.043 * k, 0.047 * k), (x, 0.016, 0.28, 0.052 * k, 0.058 * k),
             (x, 0.014, 0.38, 0.057 * k, 0.064 * k), (x, -0.002, 0.5, 0.054 * k, 0.059 * k),
             (x, 0.0, 0.68, 0.069 * k, 0.075 * k), (x * 0.98, 0.004, 0.86, 0.088 * k, 0.098 * k),
             (x * 0.9, 0.004, 0.965, 0.07 * k, 0.088 * k)]
    p.loft(rings, 7, [shin, shin, knee_col, thigh, thigh, thigh], cap0=False)
    shoe(p, x * 0.98, shoe_col, heel)
    return p


def arm(side, upper, fore, skin, cuff=None, k=1.0):
    p = Part()
    sx, _, sz = SHOULDER
    s = side
    rings = [((sx + 0.075) * s, -0.012, 0.865, 0.027 * k, 0.03 * k), ((sx + 0.062) * s, 0.004, 1.12, 0.041 * k, 0.045 * k),
             ((sx + 0.038) * s, 0.008, 1.27, 0.047 * k, 0.052 * k), ((sx + 0.002) * s, 0.002, 1.39, 0.054 * k, 0.062 * k),
             ((sx - 0.034) * s, 0.002, 1.448, 0.03 * k, 0.042 * k)]
    p.loft(rings, 6, [fore, upper, upper, upper], cap0=True)
    if cuff:
        p.loft([((sx + 0.074) * s, -0.011, 0.87, 0.031 * k, 0.034 * k), ((sx + 0.072) * s, -0.01, 0.905, 0.032 * k, 0.035 * k)],
               6, cuff, cap0=False, cap1=False)
    hx = (sx + 0.08) * s
    p.loft([(hx, -0.022, 0.718, 0.012, 0.018), (hx, -0.022, 0.755, 0.02, 0.036), (hx, -0.018, 0.82, 0.021, 0.039),
            ((sx + 0.075) * s, -0.012, 0.872, 0.019, 0.024)], 5, skin, cap1=False)
    return p


def man_suit():
    skin, suit, dark, shirt, tie, hairc, shoes = ("#b98a74", "#2e2a44", "#232034", "#cfc6c4", "#5b2338", "#2a1c18",
                                                  "#141118")
    b = Part()
    torso = [(0, 0.004, 0.85, 0.125, 0.092), (0, 0.006, 0.95, 0.163, 0.112), (0, 0.004, 1.05, 0.148, 0.1),
             (0, 0.002, 1.18, 0.165, 0.112), (0, 0.0, 1.32, 0.2, 0.128), (0, 0.004, 1.43, 0.205, 0.108),
             (0, 0.008, 1.485, 0.11, 0.082), (0, 0.008, 1.505, 0.055, 0.058)]
    b.loft(torso, 10, [dark, suit, suit, suit, suit, suit, suit], phase=-math.pi / 2)
    # shirt front and tie, floating just proud of the jacket
    b.add([(-0.058, -0.103, 1.47), (0.0, -0.122, 1.19), (0.058, -0.103, 1.47), (0.0, -0.136, 1.34),
           (0.0, -0.092, 1.5)], [[0, 3, 4], [3, 2, 4], [0, 1, 3], [1, 2, 3]], shirt)
    b.add([(-0.014, -0.114, 1.465), (-0.026, -0.134, 1.27), (0.0, -0.13, 1.215), (0.026, -0.134, 1.27),
           (0.014, -0.114, 1.465), (0.0, -0.142, 1.34)], [[0, 1, 5], [1, 2, 5], [2, 3, 5], [3, 4, 5], [4, 0, 5]], tie)
    b.loft([(0, 0.008, 1.47, 0.05, 0.054), (0, 0.004, 1.575, 0.045, 0.048)], 6, skin, cap0=False, cap1=False)
    head(b, skin)
    hair(b, hairc, front=0.062, side=0.012, back=-0.062, grow=1.14)
    parts = {"body": b}
    for name, s in (("legL", 1), ("legR", -1)):
        parts[name] = leg(s, dark, dark, dark, shoes)
    for name, s in (("armL", 1), ("armR", -1)):
        parts[name] = arm(s, suit, suit, skin, cuff=shirt)
    return parts


def woman_dress():
    skin, dress, trim, stock, hairc, shoes = ("#c49480", "#5a2f58", "#8a6a45", "#3c2c3c", "#4a2a20", "#2b1626")
    b = Part()
    skirt = [(0, 0.004, 0.575, 0.232, 0.188), (0, 0.004, 0.74, 0.21, 0.162), (0, 0.006, 0.93, 0.175, 0.127),
             (0, 0.004, 1.075, 0.113, 0.083)]
    b.loft(skirt, 10, dress, cap0=True, cap1=False, phase=-math.pi / 2)
    upper = [(0, 0.004, 1.075, 0.113, 0.083), (0, 0.002, 1.115, 0.116, 0.086), (0, -0.008, 1.27, 0.149, 0.112),
             (0, -0.004, 1.35, 0.158, 0.107), (0, 0.004, 1.43, 0.178, 0.088), (0, 0.008, 1.492, 0.07, 0.056)]
    b.loft(upper, 10, [trim, dress, dress, skin, skin], cap0=False, phase=-math.pi / 2)
    b.loft([(0, 0.008, 1.48, 0.04, 0.043), (0, 0.004, 1.575, 0.037, 0.041)], 6, skin, cap0=False, cap1=False)
    head(b, skin)
    hair(b, hairc, front=0.058, side=-0.045, back=-0.095, grow=1.14)
    b.loft([(0, 0.115, 1.595, 0.03, 0.028), (0, 0.128, 1.635, 0.062, 0.055), (0, 0.118, 1.68, 0.055, 0.047),
            (0, 0.095, 1.71, 0.022, 0.02)], 6, hairc)  # chignon
    parts = {"body": b}
    for name, s in (("legL", 1), ("legR", -1)):
        parts[name] = leg(s, stock, stock, stock, shoes, slim=0.82, heel=True)
    for name, s in (("armL", 1), ("armR", -1)):
        p = arm(s, skin, skin, skin, k=0.78)
        # narrower shoulders than the suit jacket
        p.v = [v + V((-0.028 * s, 0, 0)) for v in p.v]
        parts[name] = p
    return parts


def long_coat():
    skin, coat, dark, scarf, hairc, shoes, trousers = ("#8f624e", "#2f4a52", "#243a42", "#7c4a55", "#17110f",
                                                       "#241a18", "#2b2930")
    b = Part()
    tail = [(0, 0.012, 0.56, 0.218, 0.158), (0, 0.01, 0.78, 0.205, 0.14), (0, 0.006, 0.95, 0.18, 0.124),
            (0, 0.004, 1.06, 0.145, 0.102)]
    b.loft(tail, 10, [dark, coat, coat], cap1=False, phase=-math.pi / 2)
    torso = [(0, 0.004, 1.06, 0.145, 0.102), (0, 0.002, 1.18, 0.16, 0.112), (0, 0.0, 1.32, 0.195, 0.128),
             (0, 0.004, 1.43, 0.205, 0.11), (0, 0.008, 1.485, 0.11, 0.084), (0, 0.008, 1.5, 0.062, 0.064)]
    b.loft(torso, 10, coat, cap0=False, phase=-math.pi / 2)
    b.loft([(0, 0.004, 1.465, 0.082, 0.083), (0, 0.0, 1.51, 0.075, 0.077), (0, 0.004, 1.54, 0.05, 0.053)], 8, scarf,
           cap0=False)
    b.add([(-0.048, -0.09, 1.49), (-0.058, -0.134, 1.36), (-0.062, -0.134, 1.19), (-0.012, -0.136, 1.18),
           (-0.004, -0.14, 1.36), (0.012, -0.095, 1.48)], [[0, 1, 4, 5], [1, 2, 3, 4]], scarf)
    b.loft([(0, 0.008, 1.48, 0.046, 0.05), (0, 0.004, 1.575, 0.042, 0.046)], 6, skin, cap0=False, cap1=False)
    head(b, skin)
    hair(b, hairc, front=0.055, side=-0.07, back=-0.115, grow=1.16)
    parts = {"body": b}
    for name, s in (("legL", 1), ("legR", -1)):
        parts[name] = leg(s, trousers, trousers, trousers, shoes, slim=0.86)
    for name, s in (("armL", 1), ("armR", -1)):
        parts[name] = arm(s, coat, coat, skin, cuff=dark, k=1.0)
    return parts


# ---------------------------------------------------------------- build

def material():
    m = bpy.data.materials.new("guest")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.82
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def make_object(name, part, pivot, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([v - V(pivot) for v in part.v], [], part.f)
    me.update()
    me.polygons.foreach_set("use_smooth", [True] * len(part.f))
    col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    for poly, hexcol in zip(me.polygons, part.c):
        rgba = (*nk._lin(hexcol), 1.0)
        for li in poly.loop_indices:
            col.data[li].color = rgba
    me.color_attributes.active_color = col
    me.materials.append(mat)
    # crisp creases (cuffs, shoe soles, hems) while the rest stays smooth
    me.set_sharp_from_angle(angle=math.radians(72))
    ob = bpy.data.objects.new(name, me)
    ob.location = pivot
    bpy.context.scene.collection.objects.link(ob)
    return ob


def pivot_of(kind):
    if kind == "body":
        return (0.0, 0.0, 0.0)
    s = 1 if kind.endswith("L") else -1
    base = HIP if kind.startswith("leg") else SHOULDER
    return (base[0] * s, base[1], base[2])


def main():
    nk.reset()
    mat = material()
    guests = []
    for i, builder in enumerate((man_suit, woman_dress, long_coat)):
        parts = builder()
        top = max(v.z for p in parts.values() for v in p.v)
        k = 1.78 / top  # exact contract height; pivots scale with the figure
        for p in parts.values():
            p.v = [v * k for v in p.v]
        objs = {}
        for kind in ("body", "legL", "legR", "armL", "armR"):
            pivot = V(pivot_of(kind)) * k
            if i == 1 and kind.startswith("arm"):
                pivot.x -= 0.028 * k * (1 if kind.endswith("L") else -1)
            objs[kind] = make_object(f"{kind}_{i}", parts[kind], pivot, mat)
        total = sum(p.tris() for p in parts.values())
        print(f"GUEST {i}: {total} tris", {n: p.tris() for n, p in parts.items()})
        assert total < 900, f"guest {i} over budget: {total}"
        guests.append(objs)

    os.makedirs(nk.GLB_DIR, exist_ok=True)
    out = os.path.join(nk.GLB_DIR, "guests.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_apply=True,
                              export_cameras=False, export_lights=False, export_extras=False,
                              export_animations=False)
    print(f"NK guests: {os.path.getsize(out) // 1024} KB")
    if "--no-preview" not in sys.argv:
        preview(guests)


def preview(guests):
    """blender/previews/guests.png: front, 3/4 back, and a mid-stride pose to check the pivots."""
    sc = bpy.context.scene

    def clone(objs, x, yaw, swing=0.0):
        root = bpy.data.objects.new("g", None)
        sc.collection.objects.link(root)
        root.location = (x, 0, 0)
        root.rotation_euler.z = yaw
        for kind, o in objs.items():
            d = o.copy()
            sc.collection.objects.link(d)
            d.parent = root
            if kind != "body":
                sign = 1 if kind in ("legL", "armR") else -1
                d.rotation_euler.x = sign * swing * (1.0 if kind.startswith("leg") else 0.8)

    for i, g in enumerate(guests):
        clone(g, -3.75 + i * 0.8, 0.0)
        clone(g, -0.95 + i * 0.8, math.radians(145))
        clone(g, 1.75 + i * 1.15, math.radians(-70), swing=0.42)
    for g in guests:
        for o in g.values():
            o.hide_render = True

    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-30, -20, -0.002), (30, -20, -0.002), (30, 20, -0.002), (-30, 20, -0.002)], [], [[0, 1, 2, 3]])
    me.materials.append(nk._material(nk.mat_def("kit_preview_floor", "#4a3d5c", 0.45)))
    sc.collection.objects.link(bpy.data.objects.new("floor", me))
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.2, 0.15, 0.38, 1)
    bg.inputs["Strength"].default_value = 1.3
    for energy, color, rx, rz in ((3.2, (1.0, 0.82, 0.7), 55, 30), (1.4, (0.7, 0.55, 1.0), 65, -60),
                                  (2.0, (1.0, 0.45, 0.8), 55, 165)):
        o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        o.data.energy, o.data.color = energy, color
        o.rotation_euler = (math.radians(rx), 0, math.radians(rz))
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 70
    sc.collection.objects.link(cam)
    sc.camera = cam
    pos, target = V((0.25, -16.8, 2.8)), V((0.25, 0, 0.9))
    cam.location = pos
    cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.exposure = 0.3
    sc.render.resolution_x, sc.render.resolution_y = 1920, 720
    os.makedirs(nk.PREVIEW_DIR, exist_ok=True)
    sc.render.filepath = os.path.join(nk.PREVIEW_DIR, "guests.png")
    bpy.ops.render.render(write_still=True)
    print("NK preview", sc.render.filepath)


main()
