"""nk: the shared Nocturne building kit for headless Blender 5.x.

Coordinates are Blender's: +X east, +Y north, +Z up, metres, origin = fountain centre.
yaw is radians about +Z; yaw 0 means "faces south (-Y)"; the facing vector is (sin yaw, -cos yaw).

Geometry is accumulated in buckets and written as ONE mesh per (group, material), so call the
primitives as often as you like: draw calls stay low. Box-projected UVs are 1 unit = 1 metre.
Textures are NOT authored here: the web runtime textures materials by NAME.

A zone script looks like:

    import os, sys, math
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import nk
    nk.reset()
    nk.box((4, 2, 3), (10, 20, 0), "marble")          # base-centred
    nk.prop("lamp", (8, 18, 0))
    nk.sign("The Gilded Court", (0, 66, 6), 0, 7, 1.6, style="gold")
    nk.collider_box(10, 20, 4, 2)
    nk.export("court", preview=[((0, 40, 12), (0, 85, 5))])
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GLB_DIR = os.path.join(ROOT, "web", "assets", "glb")
MANIFEST_DIR = os.path.join(ROOT, "web", "data", "manifest")
OUT_GLB_DIR, OUT_MANIFEST_DIR = GLB_DIR, MANIFEST_DIR
if os.environ.get("NK_OUT"):  # build somewhere else (a scratch web root) without touching the live park
    OUT_GLB_DIR = os.path.join(os.environ["NK_OUT"], "assets", "glb")
    OUT_MANIFEST_DIR = os.path.join(os.environ["NK_OUT"], "data", "manifest")
PREVIEW_DIR = os.path.join(ROOT, "blender", "previews")

# name: (hex colour, roughness, metallic, emissive hex or None, emissive strength, alpha)
PALETTE = {
    "cobble": ("#6d5f7a", 0.35, 0.0, None, 0, 1),
    "plaza_stone": ("#b9a7a0", 0.3, 0.0, None, 0, 1),
    "marble": ("#efe6dc", 0.18, 0.0, None, 0, 1),
    "marble_dark": ("#3b2a4a", 0.18, 0.1, None, 0, 1),
    "gold": ("#e6b455", 0.25, 1.0, None, 0, 1),
    "iron": ("#1b1624", 0.45, 0.8, None, 0, 1),
    "steel_pink": ("#e0448f", 0.3, 0.7, None, 0, 1),
    "chrome": ("#cfd0e8", 0.12, 1.0, None, 0, 1),
    "stone_gothic": ("#4a3f55", 0.85, 0.0, None, 0, 1),
    "stone_castle": ("#d8c7d6", 0.7, 0.0, None, 0, 1),
    "brick": ("#7a4150", 0.85, 0.0, None, 0, 1),
    "plaster": ("#e7c9b3", 0.8, 0.0, None, 0, 1),
    "wood": ("#6b4430", 0.6, 0.0, None, 0, 1),
    "wood_dark": ("#35221c", 0.55, 0.0, None, 0, 1),
    "velvet_red": ("#8d1530", 0.9, 0.0, None, 0, 1),
    "velvet_purple": ("#4b1d6b", 0.9, 0.0, None, 0, 1),
    "velvet_pink": ("#d2457f", 0.9, 0.0, None, 0, 1),
    "cloth_white": ("#f4eee6", 0.85, 0.0, None, 0, 1),
    "cloth_teal": ("#17727a", 0.85, 0.0, None, 0, 1),
    "roof_blue": ("#34306e", 0.45, 0.2, None, 0, 1),
    "roof_purple": ("#42215c", 0.5, 0.2, None, 0, 1),
    "roof_red": ("#6e1c2c", 0.55, 0.0, None, 0, 1),
    "leaf": ("#2f5c3c", 0.8, 0.0, None, 0, 1),
    "blossom_pink": ("#f29ac6", 0.8, 0.0, "#f29ac6", 0.12, 1),
    "wisteria": ("#9a6ad6", 0.8, 0.0, "#9a6ad6", 0.12, 1),
    "grass": ("#25402f", 0.95, 0.0, None, 0, 1),
    "sand": ("#c9a87c", 0.95, 0.0, None, 0, 1),
    "rock": ("#7c7384", 0.9, 0.0, None, 0, 1),
    "water": ("#18b4c8", 0.05, 0.1, "#0a5d6e", 0.5, 0.82),
    "waterfall": ("#bfeaff", 0.1, 0.0, "#7fd4ff", 0.8, 0.7),
    "glass": ("#ffd9a0", 0.08, 0.0, "#ffb860", 0.6, 0.55),
    "window_warm": ("#ffd28a", 0.4, 0.0, "#ffb45a", 3.0, 1),
    "window_violet": ("#c79aff", 0.4, 0.0, "#9d5cff", 2.5, 1),
    "bulb": ("#fff0c8", 0.4, 0.0, "#ffcf6e", 7.0, 1),
    "neon_pink": ("#ff4fb4", 0.4, 0.0, "#ff2e9e", 5.0, 1),
    "neon_cyan": ("#69f0ff", 0.4, 0.0, "#22e0ff", 4.5, 1),
    "neon_violet": ("#b06bff", 0.4, 0.0, "#8b3dff", 5.0, 1),
    "neon_gold": ("#ffcf5a", 0.4, 0.0, "#ffb020", 4.0, 1),
    "black": ("#0b0910", 0.6, 0.0, None, 0, 1),
    "candy_white": ("#fdf6f0", 0.35, 0.0, None, 0, 1),
    "candy_red": ("#d6203f", 0.3, 0.0, None, 0, 1),
    "candy_mint": ("#8fe3c2", 0.35, 0.0, None, 0, 1),
    "plush_black": ("#17131d", 0.95, 0.0, None, 0, 1),
    "plush_pink": ("#f2a0c0", 0.95, 0.0, None, 0, 1),
    "skin_guest": ("#b98a74", 0.8, 0.0, None, 0, 1),
}

_buckets = {}
_manifest = []
_groups = {}  # group id -> pivot Vector
_custom = {}
CHUNK = 24.0  # static geometry is split into meshes of this size (metres) so the web can frustum-cull it
_state = {"zone": None, "terrain": None, "walks": [], "walk_grid": {}, "capturing": False, "vis": None}


def reset():
    """Empty the Blender file and the builder."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _buckets.clear()
    _manifest.clear()
    _groups.clear()
    _state.update(terrain=None, walks=[], walk_grid={}, vis=None)
    if not _state["capturing"]:
        _state["zone"] = None


def mat_def(name, color, rough=0.6, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    """Register an extra material (prefix the name with your zone id)."""
    _custom[name] = (color, rough, metal, emit, strength, alpha)
    return name


def _lin(hexstr):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def _material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    color, rough, metal, emit, strength, alpha = _custom.get(name) or PALETTE[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*_lin(color), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*_lin(emit), 1)
        b.inputs["Emission Strength"].default_value = strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    return m


# ---------------------------------------------------------------- groups

def group(gid, pivot=(0, 0, 0), kind="DYN", **props):
    """Declare a separately animated part. Pass the returned id as group= to primitives
    (positions stay in WORLD coordinates). The web finds node 'DYN__<gid>' at the pivot."""
    _groups[gid] = (Vector(pivot), kind)
    if kind == "DYN":
        _manifest.append({"kind": "DYN", "id": gid, "pos": _t3(pivot), "yaw": 0, "props": props})
    return gid


def add(verts, faces, mat, group=None, smooth=False):
    """Append raw geometry (world coordinates)."""
    verts = [Vector(v) for v in verts]
    if not verts:
        return
    chunk = None
    if group is None or group == "sky":
        c = verts[0]
        chunk = (math.floor(c.x / CHUNK), math.floor(c.y / CHUNK))
    key = (group, mat, chunk)
    b = _buckets.setdefault(key, {"v": [], "f": [], "s": []})
    n = len(b["v"])
    b["v"].extend(verts)
    for f in faces:
        b["f"].append([n + i for i in f])
        b["s"].append(smooth)


def _xf(pos, yaw=0.0, rot=None):
    M = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(yaw, 4, "Z")
    if rot:
        rx, ry, rz = rot
        M = M @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    return M


def _emit(M, verts, faces, mat, group, smooth):
    add([M @ Vector(v) for v in verts], faces, mat, group, smooth)


# ---------------------------------------------------------------- primitives

def box(size, pos, mat, yaw=0.0, group=None, rot=None, bevel=0.0):
    """size (sx, sy, sz); pos = centre of the BASE."""
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2]
    if bevel > 0:
        b = min(bevel, sx * 0.9, sy * 0.9, sz * 0.45)
        ring = [(-sx + b, -sy), (sx - b, -sy), (sx, -sy + b), (sx, sy - b),
                (sx - b, sy), (-sx + b, sy), (-sx, sy - b), (-sx, -sy + b)]
        inner = [(x * (sx - b) / sx, y * (sy - b) / sy) for x, y in ring]
        levels = [(inner, 0), (ring, b), (ring, sz - b), (inner, sz)]
        verts = [(x, y, z) for loop, z in levels for x, y in loop]
        faces = [list(range(7, -1, -1)), list(range(24, 32))]
        for k in range(3):
            for i in range(8):
                j = (i + 1) % 8
                faces.append([k * 8 + i, k * 8 + j, (k + 1) * 8 + j, (k + 1) * 8 + i])
    else:
        verts = [(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0),
                 (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        faces = [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    _emit(_xf(pos, yaw, rot), verts, faces, mat, group, False)


def cyl(r, h, pos, mat, seg=16, r2=None, caps=True, group=None, yaw=0.0, rot=None, smooth=True):
    """Cylinder / cone / frustum from the base centre up. r2 = top radius (0 = cone)."""
    r2 = r if r2 is None else r2
    verts = [(r * math.cos(i / seg * math.tau), r * math.sin(i / seg * math.tau), 0) for i in range(seg)]
    faces = []
    if r2 <= 1e-4:
        verts.append((0, 0, h))
        faces += [[i, (i + 1) % seg, seg] for i in range(seg)]
    else:
        verts += [(r2 * math.cos(i / seg * math.tau), r2 * math.sin(i / seg * math.tau), h) for i in range(seg)]
        faces += [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)]
    M = _xf(pos, yaw, rot)
    _emit(M, verts, faces, mat, group, smooth and seg > 8)
    if caps:
        _emit(M, verts[:seg], [list(range(seg - 1, -1, -1))], mat, group, False)
        if r2 > 1e-4:
            _emit(M, verts[seg:], [list(range(seg))], mat, group, False)


def sphere(r, pos, mat, seg=16, rings=10, scale=(1, 1, 1), group=None, smooth=True):
    """pos = centre."""
    verts = [(0, 0, -r * scale[2])]
    for j in range(1, rings):
        a = -math.pi / 2 + math.pi * j / rings
        for i in range(seg):
            t = i / seg * math.tau
            verts.append((r * math.cos(a) * math.cos(t) * scale[0], r * math.cos(a) * math.sin(t) * scale[1],
                          r * math.sin(a) * scale[2]))
    verts.append((0, 0, r * scale[2]))
    top = len(verts) - 1
    faces = [[0, 1 + (i + 1) % seg, 1 + i] for i in range(seg)]
    for j in range(rings - 2):
        a, b = 1 + j * seg, 1 + (j + 1) * seg
        faces += [[a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i] for i in range(seg)]
    last = 1 + (rings - 2) * seg
    faces += [[last + i, last + (i + 1) % seg, top] for i in range(seg)]
    _emit(_xf(pos), verts, faces, mat, group, smooth)


def torus(R, r, pos, mat, seg=32, sides=8, rot=None, yaw=0.0, group=None, arc=math.tau):
    """Ring lying in the XY plane before rot/yaw. rot=(pi/2,0,0) stands it up facing south."""
    closed = arc >= math.tau - 1e-4
    n = seg if closed else seg + 1
    verts = []
    for i in range(n):
        a = i / seg * arc
        for j in range(sides):
            b = j / sides * math.tau
            d = R + r * math.cos(b)
            verts.append((d * math.cos(a), d * math.sin(a), r * math.sin(b)))
    faces = []
    for i in range(seg):
        k = (i + 1) % n
        faces += [[i * sides + j, k * sides + j, k * sides + (j + 1) % sides, i * sides + (j + 1) % sides]
                  for j in range(sides)]
    _emit(_xf(pos, yaw, rot), verts, faces, mat, group, True)


def tube(points, r, mat, sides=6, closed=False, group=None):
    """Pipe along a polyline of world points (rails, railings, cables, ribs)."""
    P = [Vector(p) for p in points]
    n = len(P)
    verts, prev = [], None
    for i in range(n):
        a = P[(i - 1) % n] if (closed or i > 0) else P[i]
        b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        t = (b - a).normalized()
        if prev is None:
            up = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((1, 0, 0))
            u = t.cross(up).normalized()
        else:
            u = (prev - t * prev.dot(t)).normalized()
        prev = u
        v = t.cross(u)
        verts += [P[i] + (u * math.cos(j / sides * math.tau) + v * math.sin(j / sides * math.tau)) * r
                  for j in range(sides)]
    faces = []
    for i in range(n if closed else n - 1):
        k = (i + 1) % n
        faces += [[i * sides + j, i * sides + (j + 1) % sides, k * sides + (j + 1) % sides, k * sides + j]
                  for j in range(sides)]
    add(verts, faces, mat, group, True)


def lathe(profile, pos, mat, seg=24, group=None, smooth=True):
    """Revolve [(radius, z), ...] (bottom to top) around the vertical axis at pos."""
    verts = [(rr * math.cos(i / seg * math.tau), rr * math.sin(i / seg * math.tau), z)
             for rr, z in profile for i in range(seg)]
    faces = []
    for k in range(len(profile) - 1):
        a, b = k * seg, (k + 1) * seg
        faces += [[a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i] for i in range(seg)]
    _emit(_xf(pos), verts, faces, mat, group, smooth)


def extrude(poly, height, pos, mat, yaw=0.0, group=None, rot=None):
    """Prism from a counter-clockwise 2D outline [(x, y)], from z=0 to height."""
    n = len(poly)
    verts = [(x, y, 0) for x, y in poly] + [(x, y, height) for x, y in poly]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    faces += [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    _emit(_xf(pos, yaw, rot), verts, faces, mat, group, False)


def disc(r, pos, mat, seg=48, inner=0.0, group=None):
    """Flat disc or annulus facing up."""
    outer = [(r * math.cos(i / seg * math.tau), r * math.sin(i / seg * math.tau), 0) for i in range(seg)]
    if inner <= 0:
        _emit(_xf(pos), outer, [list(range(seg))], mat, group, False)
        return
    verts = outer + [(inner * math.cos(i / seg * math.tau), inner * math.sin(i / seg * math.tau), 0)
                     for i in range(seg)]
    faces = [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)]
    _emit(_xf(pos), verts, faces, mat, group, False)


def quad(a, b, c, d, mat, group=None):
    add([a, b, c, d], [[0, 1, 2, 3]], mat, group, False)


def road(points, width, mat, z=0.02, closed=False):
    """Flat strip following [(x, y)] points."""
    P = [Vector((p[0], p[1], 0)) for p in points]
    n = len(P)
    verts = []
    for i in range(n):
        a = P[(i - 1) % n] if (closed or i > 0) else P[i]
        b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        t = (b - a).normalized()
        side = Vector((-t.y, t.x, 0)) * width / 2
        verts += [P[i] + side + Vector((0, 0, z)), P[i] - side + Vector((0, 0, z))]
    faces = []
    for i in range(n if closed else n - 1):
        k = (i + 1) % n
        faces.append([2 * i, 2 * i + 1, 2 * k + 1, 2 * k])
    add(verts, faces, mat, None, False)


def arch(width, spring, thick, depth, pos, mat, yaw=0.0, seg=16, group=None, pillars=True):
    """Doorway arch seen from the south: opening `width`, pillars up to `spring`, then a semicircle."""
    M = _xf(pos, yaw)
    R0, R1 = width / 2, width / 2 + thick
    if pillars:
        for s in (-1, 1):
            c = M @ Vector((s * (R0 + thick / 2), 0, 0))
            box((thick, depth, spring), c, mat, yaw=yaw, group=group)
    verts = []
    for y in (-depth / 2, depth / 2):
        for rr in (R0, R1):
            verts += [(rr * math.cos(math.pi * i / seg), y, spring + rr * math.sin(math.pi * i / seg))
                      for i in range(seg + 1)]
    n = seg + 1
    faces = []
    for i in range(seg):
        f0, f1, b0, b1 = 0, n, 2 * n, 3 * n
        faces.append([f0 + i, f1 + i, f1 + i + 1, f0 + i + 1])
        faces.append([b0 + i, b0 + i + 1, b1 + i + 1, b1 + i])
        faces.append([f1 + i, b1 + i, b1 + i + 1, f1 + i + 1])
        faces.append([f0 + i, f0 + i + 1, b0 + i + 1, b0 + i])
    _emit(M, verts, faces, mat, group, False)


def gable_roof(w, d, h, pos, mat, yaw=0.0, overhang=0.3, group=None):
    """Ridge runs along local X. pos = centre at eave height."""
    x, y = w / 2 + overhang, d / 2 + overhang
    verts = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, 0, h), (x, 0, h)]
    faces = [[0, 1, 5, 4], [2, 3, 4, 5], [1, 2, 5], [3, 0, 4], [3, 2, 1, 0]]
    _emit(_xf(pos, yaw), verts, faces, mat, group, False)


def facade(w, h, d, pos, wall="plaster", trim="gold", roof="roof_blue", yaw=0.0, floors=2,
           bays=4, window="window_warm", door=True, roof_h=2.0, awning=None):
    """A ready-made shop/townhouse block whose front faces `yaw`. pos = base centre."""
    M = _xf(pos, yaw)
    box((w, d, h), pos, wall, yaw=yaw)
    box((w + 0.3, d + 0.3, 0.25), M @ Vector((0, 0, h)), trim, yaw=yaw)
    gable_roof(w, d, roof_h, M @ Vector((0, 0, h + 0.25)), roof, yaw=yaw)
    fh = h / floors
    bw = w / bays
    for f in range(floors):
        for i in range(bays):
            x = -w / 2 + bw * (i + 0.5)
            if door and f == 0 and i == bays // 2:
                box((bw * 0.62, 0.12, fh * 0.78), M @ Vector((x, -d / 2 - 0.05, 0)), "wood_dark", yaw=yaw)
                arch(bw * 0.62, fh * 0.78, 0.14, 0.2, M @ Vector((x, -d / 2 - 0.08, 0)), trim, yaw=yaw, seg=10)
                continue
            z = f * fh + fh * 0.25
            box((bw * 0.6, 0.1, fh * 0.52), M @ Vector((x, -d / 2 - 0.03, z)), window, yaw=yaw)
            box((bw * 0.7, 0.18, 0.1), M @ Vector((x, -d / 2 - 0.06, z - 0.1)), trim, yaw=yaw)
            box((bw * 0.7, 0.14, 0.1), M @ Vector((x, -d / 2 - 0.05, z + fh * 0.52)), trim, yaw=yaw)
            box((0.07, 0.14, fh * 0.52), M @ Vector((x, -d / 2 - 0.05, z)), trim, yaw=yaw)
        if f:
            box((w + 0.15, d + 0.15, 0.14), M @ Vector((0, 0, f * fh)), trim, yaw=yaw)
    if awning:
        a, b = (-w / 2, -d / 2, fh), (w / 2, -d / 2, fh)
        c, e = (w / 2, -d / 2 - 1.3, fh - 0.55), (-w / 2, -d / 2 - 1.3, fh - 0.55)
        add([M @ Vector(v) for v in (e, c, b, a)], [[0, 1, 2, 3]], awning)


def bulbs(points, spacing=0.4, r=0.07, mat="bulb"):
    """A string of glowing bulbs along a polyline (marquees, garlands)."""
    P = [Vector(p) for p in points]
    carry = 0.0
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        s = carry
        while s < L:
            sphere(r, a.lerp(b, s / L), mat, seg=6, rings=4)
            s += spacing
        carry = s - L


# ---------------------------------------------------------------- manifest marks

def _t3(p):
    """Blender (x, y, z) -> three.js (x, z, -y). The ONLY coordinate conversion."""
    return [round(float(p[0]), 3), round(float(p[2]), 3), round(float(-p[1]), 3)]


def mark(kind, id, pos, yaw=0.0, **props):
    _manifest.append({"kind": kind, "id": id, "pos": _t3(pos), "yaw": round(yaw, 4), "props": props})


def prop(name, pos, yaw=0.0, scale=1.0, **props):
    """Place an instanced kit prop (see KIT_PROPS)."""
    mark("PROP", name, _on_ground(pos), yaw, scale=scale, **props)


def building(name, pos, yaw=0.0, scale=1.0):
    """Place a LanternTown model (full-detail only). `name` is a key of web/assets/glb/lt/catalog.json,
    which gives each model's size and which way its front faces. The web runtime loads and instances it."""
    mark("BUILDING", name, _on_ground(pos), yaw, scale=scale)


def sign(text, pos, yaw, w, h, style="gold", sub=""):
    """A text sign rendered by the web runtime. pos = centre of the board, facing `yaw`.
    style: gold | neon_pink | neon_cyan | wood | marquee | banner | gothic | chalk"""
    mark("SIGN", text, pos, yaw, w=w, h=h, style=style, sub=sub)


def billboard(art_id, pos, yaw, w, h, frame=True):
    """A framed art panel: web loads assets/art/<art_id>.jpg."""
    mark("BILLBOARD", art_id, pos, yaw, w=w, h=h, frame=frame)


def light(pos, color="#ffc477", intensity=1.0, radius=14.0):
    mark("LIGHT", "light", pos, color=color, intensity=intensity, radius=radius)


def emitter(type, pos, **props):
    """Particle source: fountain | steam | fireflies | petals | sparkle | mist | bubbles | smoke"""
    mark("EMITTER", type, pos, **props)


def _zrange(z0, z1):
    out = {}
    if z0 is not None:
        out["y0"] = round(float(z0), 2)
    if z1 is not None:
        out["y1"] = round(float(z1), 2)
    return out


def collider_box(cx, cy, sx, sy, yaw=0.0, z0=None, z1=None):
    """Blocks walkers. z0/z1 (optional) limit it to bodies between those heights, so a parapet on a bridge
    does not stop someone walking underneath. Without them it blocks at every height."""
    mark("COLLIDER", "box", (cx, cy, 0), yaw, w=sx, d=sy, **_zrange(z0, z1))


def collider_circle(cx, cy, r, z0=None, z1=None):
    mark("COLLIDER", "circle", (cx, cy, 0), 0, r=r, **_zrange(z0, z1))


def path(id, points, closed=False, **props):
    """points with 2 coordinates (or z None) are put on the ground."""
    pts = [_on_ground(p) for p in points]
    mark("PATH", id, pts[0], 0, points=[_t3(p) for p in pts], closed=closed, **props)


KIT_PROPS = [
    "lamp", "lamp_double", "banner", "bench", "planter", "tree_blossom", "tree_wisteria",
    "tree_pine", "hedge", "cafe_table", "cafe_chair", "fence", "rope_post", "bin", "barrel",
    "crate", "balloon_cluster", "bunting", "lantern_string", "market_stall", "food_cart",
    "signpost", "flower_urn", "candelabra",
    # remodel greenery
    "bush_round", "bush_flower", "bush_rose", "fern", "grass_tuft", "flowerbed", "topiary_ball", "topiary_cone",
    "ivy_wall", "vine_hang", "tree_oak", "tree_willow", "tree_birch", "tree_maple", "reeds", "lily_pads",
    "rock_small", "rock_large", "rose_arch",
]


# ---------------------------------------------------------------- build & export

def _box_uv(me):
    uvl = me.uv_layers.new(name="UVMap")
    co = [v.co for v in me.vertices]
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = co[me.loops[li].vertex_index]
            uvl.data[li].uv = (c.y, c.z) if ax == 0 else (c.x, c.z) if ax == 1 else (c.x, c.y)


def build(kit_names=False):
    """Turn the buckets into Blender objects. Returns triangle count."""
    parents, tris = {}, 0
    for gid, (pivot, kind) in _groups.items():
        e = bpy.data.objects.new(gid if kit_names else f"DYN__{gid}", None)
        e.location = pivot
        bpy.context.scene.collection.objects.link(e)
        parents[gid] = (e, pivot)
    if any(k[0] == "sky" for k in _buckets) and "sky" not in parents:
        e = bpy.data.objects.new(f"SKY__{_state['zone'] or 'zone'}", None)
        bpy.context.scene.collection.objects.link(e)
        parents["sky"] = (e, Vector((0, 0, 0)))
    for (gid, mat, _chunk), b in _buckets.items():
        off = parents[gid][1] if gid else Vector((0, 0, 0))
        me = bpy.data.meshes.new(f"{gid or 'static'}_{mat}")
        me.from_pydata([v - off for v in b["v"]], [], b["f"])
        me.update()
        me.polygons.foreach_set("use_smooth", b["s"])
        _box_uv(me)
        me.materials.append(_material(mat))
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        if gid:
            ob.parent = parents[gid][0]
        tris += sum(len(f) - 2 for f in b["f"])
    return tris


def export(name, preview=None, kit=False):
    """Write web/assets/glb/<name>.glb + web/data/manifest/<name>.json, optionally render previews.
    preview = [((cam x,y,z), (target x,y,z)), ...]"""
    os.makedirs(OUT_GLB_DIR, exist_ok=True)
    os.makedirs(OUT_MANIFEST_DIR, exist_ok=True)
    if _state["capturing"]:
        raise _Captured()
    _ground_mark()
    tris = build(kit_names=kit)
    out = os.path.join(OUT_GLB_DIR, f"{name}.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_apply=True,
                              export_cameras=False, export_lights=False, export_extras=False)
    if not kit:
        with open(os.path.join(OUT_MANIFEST_DIR, f"{name}.json"), "w") as f:
            json.dump(_manifest, f)
    print(f"NK {name}: {tris} tris, {len(_buckets)} meshes, {os.path.getsize(out) // 1024} KB, "
          f"{len(_manifest)} marks")
    if preview and "--no-preview" not in sys.argv:
        render_previews(name, preview)
    return tris


def render_previews(name, views, res=(1280, 720)):
    """Quick EEVEE night renders for self-checking; kit props and signs are stood in."""
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    sc = bpy.context.scene
    kit = os.path.join(GLB_DIR, "kit.glb")
    props = [m for m in _manifest if m["kind"] == "PROP"]
    if props and os.path.exists(kit):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=kit)
        new = [o for o in bpy.data.objects if o not in before]
        roots = {o.name.split(".")[0]: o for o in new if o.parent is None}
        for m in props:
            src = roots.get(m["id"])
            if not src:
                continue
            x, y, z = m["pos"]
            e = bpy.data.objects.new("p", None)
            sc.collection.objects.link(e)
            e.location = (x, -z, y)
            e.rotation_euler.z = m["yaw"]
            e.scale = [m["props"].get("scale", 1)] * 3
            for ch in [src] + list(src.children_recursive):
                if ch.type == "MESH":
                    d = ch.copy()
                    sc.collection.objects.link(d)
                    d.parent = e
                    d.matrix_parent_inverse = Matrix.Identity(4)
        for o in new:
            o.hide_render = True
    imported = {}
    for m in _manifest:
        if m["kind"] != "BUILDING":
            continue
        src_path = os.path.join(GLB_DIR, "lt", f"{m['id']}.glb")
        if not os.path.exists(src_path):
            continue
        if m["id"] not in imported:
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=src_path)
            imported[m["id"]] = [o for o in bpy.data.objects if o not in before]
            for o in imported[m["id"]]:
                o.hide_render = True
        x, y, z = m["pos"]
        e = bpy.data.objects.new("b", None)
        sc.collection.objects.link(e)
        e.location = (x, -z, y)
        e.rotation_euler.z = m["yaw"]
        e.scale = [m["props"].get("scale", 1)] * 3
        bpy.context.view_layer.update()
        for o in imported[m["id"]]:
            if o.type == "MESH":
                d = o.copy()
                sc.collection.objects.link(d)
                d.hide_render = False
                d.parent = e
                d.matrix_parent_inverse = Matrix.Identity(4)
                d.matrix_basis = o.matrix_world.copy()
    for m in _manifest:
        if m["kind"] == "SIGN":
            x, y, z = m["pos"]
            w, h = m["props"]["w"], m["props"]["h"]
            cu = bpy.data.curves.new("t", "FONT")
            cu.body = m["id"]
            cu.align_x, cu.align_y = "CENTER", "CENTER"
            cu.size = min(h * 0.6, w / max(1, len(m["id"])) * 1.8)
            t = bpy.data.objects.new("t", cu)
            sc.collection.objects.link(t)
            t.location = (x + math.sin(m["yaw"]) * 0.06, -z - math.cos(m["yaw"]) * 0.06, y)
            t.rotation_euler = (math.pi / 2, 0, m["yaw"])
            cu.materials.append(_material("neon_gold"))
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.09, 0.06, 0.22, 1)
    bg.inputs["Strength"].default_value = 1.3
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color = 2.2, (1.0, 0.78, 0.85)
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 24
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    for i, (pos, target) in enumerate(views):
        cam.location = pos
        cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(PREVIEW_DIR, f"{name}_{i}.png")
        bpy.ops.render.render(write_still=True)
        print("NK preview", sc.render.filepath)


# =====================================================================================================
# REMODEL FOUNDATION: terrain, walkable surfaces, stairs, ramps, bridges, walls, planting, LanternTown
# placement, culling classes and transplanting pieces of the legacy zone scripts.
# docs/remodel_plan.md section "Foundation" is the contract; this is its implementation.
# =====================================================================================================
import random as _random
import runpy as _runpy

import park

STEP = 0.55        # the web walker climbs a ledge up to this high
_WALK_CELL = 4.0
_catalog = None


class _Captured(Exception):
    pass


def begin(zone):
    """Start a land script: nk.begin("court"). Sets the zone whose footprint terrain() fills."""
    reset()
    _state["zone"] = zone
    return zone


def catalog():
    global _catalog
    if _catalog is None:
        with open(os.path.join(GLB_DIR, "lt", "catalog.json")) as f:
            _catalog = json.load(f)
    return _catalog


# ---------------------------------------------------------------- terrain

def terrain(height=None, material=None, hole=None, seam=3.0, cell=1.0):
    """Fill the zone's footprint with ground.

    height(x, y) -> z      the land's own relief. Within `seam` metres of a border shared with another land
                           it is blended to park.base(), so neighbours always meet. None = park.base everywhere.
    material(x, y) -> name surface per 1 m cell (default "grass"). Paths are better drawn with pave()/road_on().
    hole(x, y) -> bool     True leaves the 1 m cell open, in the mesh AND for walkers (a stairwell, a pit, a
                           tunnel mouth): whatever you build there must bring its own walk surface.

    The same grid is exported as the walkable height field (GROUND mark), so what you see is what guests
    stand on. Call it once, before anything that asks for ground()."""
    zone = _state["zone"]
    assert zone, "call nk.begin(zone) first"
    rects = park.ZONES[zone]
    x0 = min(r[0] for r in rects)
    x1 = max(r[1] for r in rects)
    y0 = min(r[2] for r in rects)
    y1 = max(r[3] for r in rects)
    nx, ny = int(round((x1 - x0) / cell)) + 1, int(round((y1 - y0) / cell)) + 1
    H = [[None] * nx for _ in range(ny)]
    for j in range(ny):
        y = y0 + j * cell
        for i in range(nx):
            x = x0 + i * cell
            if not park.inside(zone, x, y):
                continue
            b = park.base(x, y)
            if height is None:
                H[j][i] = b
            else:
                w = park.smoothstep(0.0, seam, park.seam_distance(zone, x, y))
                H[j][i] = b + (height(x, y) - b) * w if w > 0 else b
    holes = set()
    _state["terrain"] = {"x0": x0, "y0": y0, "nx": nx, "ny": ny, "cell": cell, "H": H, "holes": holes}
    for j in range(ny - 1):
        for i in range(nx - 1):
            h = (H[j][i], H[j][i + 1], H[j + 1][i + 1], H[j + 1][i])
            if None in h:
                continue
            cx, cy = x0 + (i + 0.5) * cell, y0 + (j + 0.5) * cell
            if not park.inside(zone, cx, cy):
                continue
            if hole and hole(cx, cy):
                holes.add(j * (nx - 1) + i)
                continue
            xa, xb, ya, yb = x0 + i * cell, x0 + (i + 1) * cell, y0 + j * cell, y0 + (j + 1) * cell
            add([(xa, ya, h[0]), (xb, ya, h[1]), (xb, yb, h[2]), (xa, yb, h[3])], [[0, 1, 2], [0, 2, 3]],
                material(cx, cy) if material else "grass", None, True)


def terrain_height(x, y):
    """Height of the terrain grid alone (no decks), or None outside the zone."""
    t = _state["terrain"]
    if not t:
        return None
    u, v = (x - t["x0"]) / t["cell"], (y - t["y0"]) / t["cell"]
    i, j = min(max(int(math.floor(u)), 0), t["nx"] - 2), min(max(int(math.floor(v)), 0), t["ny"] - 2)
    u, v = min(max(u - i, 0.0), 1.0), min(max(v - j, 0.0), 1.0)
    H = t["H"]
    if j * (t["nx"] - 1) + i in t["holes"]:
        return None
    h00, h10, h11, h01 = H[j][i], H[j][i + 1], H[j + 1][i + 1], H[j + 1][i]
    if None in (h00, h10, h11, h01):
        vals = [h for h in (h00, h10, h11, h01) if h is not None]
        return sum(vals) / len(vals) if vals else None
    if u >= v:
        return h00 + u * (h10 - h00) + v * (h11 - h10)
    return h00 + u * (h11 - h01) + v * (h01 - h00)


def walk(points):
    """Register a walkable polygon given as 3D points (planar, any winding). Decks, stairs, ramps and bridges
    call this for you. Guests stand on the highest surface that is not more than STEP above their feet."""
    P = [Vector(p) for p in points]
    for k in range(1, len(P) - 1):
        tri = (P[0], P[k], P[k + 1])
        n = len(_state["walks"])
        _state["walks"].append(tri)
        xs, ys = [p.x for p in tri], [p.y for p in tri]
        for i in range(int(math.floor(min(xs) / _WALK_CELL)), int(math.floor(max(xs) / _WALK_CELL)) + 1):
            for j in range(int(math.floor(min(ys) / _WALK_CELL)), int(math.floor(max(ys) / _WALK_CELL)) + 1):
                _state["walk_grid"].setdefault((i, j), []).append(n)


def _tri_height(tri, x, y):
    a, b, c = tri
    d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y)
    if abs(d) < 1e-9:
        return None
    u = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d
    v = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d
    w = 1 - u - v
    if u < -1e-6 or v < -1e-6 or w < -1e-6:
        return None
    return u * a.z + v * b.z + w * c.z


def ground(x, y, ref=None):
    """Walkable height at (x, y): the terrain or a deck. ref = the height you are coming from (picks the right
    level under and on bridges); None = the topmost surface. Returns 0 if there is nothing."""
    cands = []
    t = terrain_height(x, y)
    if t is not None:
        cands.append(t)
    for n in _state["walk_grid"].get((int(math.floor(x / _WALK_CELL)), int(math.floor(y / _WALK_CELL))), ()):
        h = _tri_height(_state["walks"][n], x, y)
        if h is not None:
            cands.append(h)
    if not cands:
        return 0.0
    if ref is None:
        return max(cands)
    ok = [h for h in cands if h <= ref + STEP]
    return max(ok) if ok else min(cands)


def at(x, y, dz=0.0, ref=None):
    """(x, y, ground + dz): the usual way to give a position."""
    return (x, y, ground(x, y, ref) + dz)


def _on_ground(p):
    if len(p) == 2 or p[2] is None:
        return (p[0], p[1], ground(p[0], p[1]))
    return p


def _ground_mark():
    t = _state["terrain"]
    if not t and not _state["walks"]:
        return
    props = {}
    if t:
        props.update(x0=t["x0"], north0=t["y0"], nx=t["nx"], ny=t["ny"], cell=t["cell"],
                     heights=[-32768 if h is None else int(round(h * 100)) for row in t["H"] for h in row],
                     holes=sorted(t["holes"]))
    props["walks"] = [[round(c, 2) for p in tri for c in _t3(p)] for tri in _state["walks"]]
    _manifest.append({"kind": "GROUND", "id": _state["zone"] or "zone", "pos": [0, 0, 0], "yaw": 0, "props": props})


# ---------------------------------------------------------------- surfaces on the ground

def pave(poly, mat, lift=0.03, step=1.0):
    """Drape a flat-looking paved area (2D outline, counter-clockwise or not) over the terrain."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]

    def inside(x, y):
        c = False
        for k in range(len(poly)):
            (ax, ay), (bx, by) = poly[k], poly[(k + 1) % len(poly)]
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                c = not c
        return c
    i0, i1 = int(math.floor(min(xs) / step)), int(math.ceil(max(xs) / step))
    j0, j1 = int(math.floor(min(ys) / step)), int(math.ceil(max(ys) / step))
    for i in range(i0, i1):
        for j in range(j0, j1):
            if not inside((i + 0.5) * step, (j + 0.5) * step):
                continue
            c = [(i * step, j * step), ((i + 1) * step, j * step), ((i + 1) * step, (j + 1) * step), (i * step, (j + 1) * step)]
            hs = [terrain_height(x, y) for x, y in c]
            if None in hs:
                continue
            add([(x, y, h + lift) for (x, y), h in zip(c, hs)], [[0, 1, 2], [0, 2, 3]], mat, None, True)


def disc_on(cx, cy, r, mat, lift=0.03, inner=0.0, seg=40, rings=None):
    """A round (or ring-shaped) paved area draped over the terrain."""
    rings = rings or max(1, int((r - inner) / 1.5))
    for k in range(rings):
        ra, rb = inner + (r - inner) * k / rings, inner + (r - inner) * (k + 1) / rings
        for i in range(seg):
            a0, a1 = i / seg * math.tau, (i + 1) / seg * math.tau
            pts = [(cx + ra * math.cos(a0), cy + ra * math.sin(a0)), (cx + rb * math.cos(a0), cy + rb * math.sin(a0)),
                   (cx + rb * math.cos(a1), cy + rb * math.sin(a1)), (cx + ra * math.cos(a1), cy + ra * math.sin(a1))]
            add([(x, y, (terrain_height(x, y) or 0.0) + lift) for x, y in pts], [[0, 1, 2], [0, 2, 3]], mat, None, True)


def road_on(points, width, mat, lift=0.035, step=1.5, closed=False):
    """A path strip that follows the terrain (use instead of nk.road on slopes)."""
    P = _resample([(p[0], p[1]) for p in points], step, closed)
    n = len(P)
    rows = []
    for i in range(n):
        a = P[(i - 1) % n] if (closed or i > 0) else P[i]
        b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        sx, sy = -t.y * width / 2, t.x * width / 2
        row = []
        for k in (-1.0, 0.0, 1.0):
            x, y = P[i][0] + sx * k, P[i][1] + sy * k
            row.append((x, y, (terrain_height(x, y) or 0.0) + lift))
        rows.append(row)
    for i in range(n if closed else n - 1):
        a, b = rows[i], rows[(i + 1) % n]
        add([a[0], a[1], a[2], b[0], b[1], b[2]], [[0, 1, 4, 3], [1, 2, 5, 4]], mat, None, True)


def _resample(pts, step, closed=False):
    P = [Vector((p[0], p[1])) for p in pts]
    if closed:
        P.append(P[0])
    out = []
    for a, b in zip(P, P[1:]):
        n = max(1, int(math.ceil((b - a).length / step)))
        out += [tuple(a.lerp(b, k / n)) for k in range(n)]
    if not closed:
        out.append(tuple(P[-1]))
    return out


def lane(id, points, closed=True, step=2.0, start_z=None, **props):
    """A guest lane / parade route: PATH points every `step` metres that follow slopes, stairs and bridges.
    start_z picks the level of the first point when surfaces overlap (default: the topmost)."""
    P = _resample(points, step, closed)
    out, ref = [], start_z
    for x, y in P:
        z = ground(x, y, ref)
        ref = z
        out.append((x, y, z))
    mark("PATH", id, out[0], 0, points=[_t3(p) for p in out], closed=closed, **props)
    return out


# ---------------------------------------------------------------- decks, stairs, ramps, bridges, walls

def deck(poly, z, mat, thick=0.3, to_ground=False, walkable=True, side=None, group=None):
    """A flat platform: 2D convex outline (counter-clockwise), top at z. to_ground=True gives it walls down
    into the terrain (a terrace or quay); otherwise it is a slab `thick` deep (a balcony or pier)."""
    bottom = z - thick
    if to_ground:
        bottom = min([terrain_height(x, y) or 0.0 for x, y in poly] + [z]) - 0.6
    n = len(poly)
    top = [(x, y, z) for x, y in poly]
    add(top, [list(range(n))], mat, group)
    low = [(x, y, bottom) for x, y in poly]
    add(top + low, [[(i + 1) % n, i, n + i, n + (i + 1) % n] for i in range(n)], side or mat, group)
    if not to_ground:
        add(low, [list(range(n - 1, -1, -1))], side or mat, group)
    if walkable:
        walk(top)


def terrace(x0, x1, y0, y1, z, mat, side=None):
    """Axis-aligned terrace with retaining walls down into the terrain."""
    deck([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, mat, to_ground=True, side=side)


def _span(a, b, width):
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d.normalize()
    s = Vector((-d.y, d.x, 0)) * (width / 2)
    return a, b, d, s, L


def ramp(a, b, width, mat, thick=0.3, to_ground=True, side=None):
    """A sloping walkway from a=(x, y, z) to b=(x, y, z) (centre line)."""
    a, b, d, s, L = _span(a, b, width)
    top = [a + s, a - s, b - s, b + s]
    if to_ground:
        zb = min([terrain_height(p.x, p.y) or 0.0 for p in top] + [a.z, b.z]) - 0.6
        low = [Vector((p.x, p.y, zb)) for p in top]
    else:
        low = [p - Vector((0, 0, thick)) for p in top]
    add(top, [[0, 1, 2, 3]], mat)
    add(top + low, [[(i + 1) % 4, i, 4 + i, 4 + (i + 1) % 4] for i in range(4)] + [[7, 6, 5, 4]], side or mat)
    walk(top)


def stairs(a, b, width, mat="plaza_stone", rise=0.17, solid=True, side=None, cheek=None, cheek_h=0.9):
    """A flight of steps from a=(x, y, z) at the foot to b=(x, y, z) at the head (centre line).
    Walkers get a smooth ramp over it. cheek = material for low side walls (with colliders), or None."""
    a, b, d, s, L = _span(a, b, width)
    if b.z < a.z:
        a, b = b, a
        d = -d
        s = -s
    n = max(1, int(round((b.z - a.z) / rise)))
    run, h = L / n, (b.z - a.z) / n
    yaw = math.atan2(d.x, -d.y) + math.pi  # box local +Y along the flight
    foot = min(terrain_height(a.x, a.y) or a.z, a.z) - 0.3
    for i in range(n):
        c = a + d * (run * (i + 0.5))
        z1 = a.z + h * (i + 1)
        z0 = foot if solid else z1 - max(h, 0.12)
        box((width, run + 0.02, z1 - z0), (c.x, c.y, z0), mat if side is None else side, yaw=yaw)
        add([Vector((c.x, c.y, z1 + 0.002)) + s * k + d * (run * m) for k, m in ((1, -0.5), (-1, -0.5), (-1, 0.5), (1, 0.5))],
            [[0, 1, 2, 3]], mat)
    walk([a - s, a + s, b + s, b - s])
    if cheek:
        for k in (-1, 1):
            p, q = a + s * k * (1 + 0.14 / (width / 2)), b + s * k * (1 + 0.14 / (width / 2))
            _wall_seg(p, q, 0.28, foot, foot, p.z + cheek_h + h, q.z + cheek_h, cheek)
            m = (p + q) / 2
            collider_box(m.x, m.y, 0.3, L, yaw, z0=a.z - 0.5, z1=b.z + cheek_h + 0.6)
    return n


def _wall_seg(p, q, thick, zb0, zb1, zt0, zt1, mat, group=None):
    p, q = Vector(p), Vector(q)
    d = Vector((q.x - p.x, q.y - p.y, 0))
    if d.length < 1e-6:
        return
    d.normalize()
    s = Vector((-d.y, d.x, 0)) * (thick / 2)
    P = lambda v, z: Vector((v.x, v.y, z))
    v = [P(p - s, zb0), P(p + s, zb0), P(q + s, zb1), P(q - s, zb1), P(p - s, zt0), P(p + s, zt0), P(q + s, zt1), P(q - s, zt1)]
    add(v, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], mat, group)


def wall(points, h, mat, thick=0.5, cap=None, collide=True, z=None, step=4.0, sink=0.8, occlude=None):
    """A wall along 2D points that follows the ground (garden wall, park wall, retaining edge).
    z = fixed base height instead of the ground. cap = material of a coping course."""
    P = _resample(points, step)
    zs = [(z if z is not None else ground(x, y)) for x, y in P]
    if occlude or (occlude is None and h >= 3.0):
        for a, b in zip(points, points[1:]):
            near = [zz for (x, y), zz in zip(P, zs) if min(a[0], b[0]) - 0.1 <= x <= max(a[0], b[0]) + 0.1
                    and min(a[1], b[1]) - 0.1 <= y <= max(a[1], b[1]) + 0.1]
            if near:
                occluder(a, b, min(near) - sink, min(near) + h)
    for (a, b), (za, zb) in zip(zip(P, P[1:]), zip(zs, zs[1:])):
        _wall_seg((a[0], a[1], 0), (b[0], b[1], 0), thick, za - sink, zb - sink, za + h, zb + h, mat)
        if cap:
            _wall_seg((a[0], a[1], 0), (b[0], b[1], 0), thick + 0.16, za + h, zb + h, za + h + 0.12, zb + h + 0.12, cap)
        if collide:
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            yaw = math.atan2(b[0] - a[0], -(b[1] - a[1])) + math.pi / 2
            collider_box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L + thick, thick, yaw, z0=min(za, zb) - 1.0, z1=max(za, zb) + h + 0.4)


def rail(points, h=1.0, post="marble", top="gold", spacing=1.2, collide=True, ref=None, thick=0.14):
    """A balustrade along points. 3D points keep their z (edge of a deck or bridge); 2D points sit on the ground."""
    P = [Vector(p) if len(p) == 3 else Vector(at(p[0], p[1], 0.0, ref)) for p in points]
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        n = max(1, int(round(L / spacing)))
        for k in range(n + 1):
            c = a.lerp(b, k / n)
            box((thick, thick, h), c, post)
        tube([a + Vector((0, 0, h)), b + Vector((0, 0, h))], thick * 0.45, top, sides=6)
        tube([a + Vector((0, 0, h * 0.45)), b + Vector((0, 0, h * 0.45))], thick * 0.25, top, sides=4)
        if collide:
            yaw = math.atan2(b.x - a.x, -(b.y - a.y)) + math.pi / 2
            collider_box((a.x + b.x) / 2, (a.y + b.y) / 2, math.hypot(b.x - a.x, b.y - a.y) + 0.2, 0.3, yaw,
                         z0=min(a.z, b.z) - 0.6, z1=max(a.z, b.z) + h + 0.6)


def bridge(a, b, width, mat="stone_castle", hump=0.0, deck_mat=None, parapet=1.0, parapet_mat=None,
           segs=14, thick=0.45, spring=None, clear=None):
    """An arched footbridge from a=(x, y, z) to b=(x, y, z) (deck centre line; the two ends may differ in height).
    hump lifts the middle. spring = height where the arch springs (default: 1.2 m below the lower end);
    the underside is an arch, so quays and boats pass beneath. Parapets get height-limited colliders.
    Returns deck_z(t) for t in 0..1 so you can hang things from it."""
    a, b, d, s, L = _span(a, b, width)
    s = -s
    deck_mat = deck_mat or mat
    parapet_mat = parapet_mat or mat
    spring = min(a.z, b.z) - 1.2 if spring is None else spring

    def top(t):
        return a.z + (b.z - a.z) * t + hump * math.sin(math.pi * t)

    def under(t):
        arch = spring + (top(0.5) - thick - spring) * max(0.0, math.sin(math.pi * t)) ** 0.6
        return min(top(t) - thick, arch)
    yaw = math.atan2(d.x, -d.y) + math.pi
    for k in range(segs):
        t0, t1 = k / segs, (k + 1) / segs
        p0, p1 = a + d * (L * t0), a + d * (L * t1)
        P = lambda p, off, z: Vector((p.x + off.x, p.y + off.y, z))
        v = [P(p0, -s, under(t0)), P(p0, s, under(t0)), P(p1, s, under(t1)), P(p1, -s, under(t1)),
             P(p0, -s, top(t0)), P(p0, s, top(t0)), P(p1, s, top(t1)), P(p1, -s, top(t1))]
        add(v, [[3, 2, 1, 0], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], mat)
        add(v[4:], [[0, 1, 2, 3]], deck_mat)
        walk(v[4:])
        if parapet:
            for sg in (-1, 1):
                e = s * sg * (1 - 0.16 / (width / 2))
                _wall_seg(P(p0, e, 0), P(p1, e, 0), 0.32, top(t0), top(t1), top(t0) + parapet, top(t1) + parapet, parapet_mat)
                m = (p0 + p1) / 2 + e
                collider_box(m.x, m.y, 0.34, L / segs + 0.05, yaw, z0=min(top(t0), top(t1)) - 0.5,
                             z1=max(top(t0), top(t1)) + parapet + 0.7)
    return top


def water(poly, z, mat="water"):
    """A flat sheet of water (2D outline, convex). Nobody walks or stands where the ground is more than 0.25 m
    under it (the WATER mark tells the web); shallower than that is a paddle."""
    add([(x, y, z) for x, y in poly], [list(range(len(poly)))], mat)
    cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
    mark("WATER", "sheet", (cx, cy, z), 0, poly=[[round(x, 2), round(-y, 2)] for x, y in poly])


def sky(on=True):
    """Geometry added while this is on belongs to the skyline: the web keeps drawing it when the rest of the
    land is hidden. Use for the few tall landmarks only (keep, wheel, towers). Returns the group to pass on."""
    return "sky" if on else None


# ---------------------------------------------------------------- LanternTown buildings

def lt_size(name, scale=1.0):
    e = catalog()[name]
    return e["width"] * scale, e["depth"] * scale, e["height"] * scale


SOLID_LT = ("house_", "townhouse_", "shop_", "hotel_", "tower_house", "warehouse_", "civic_hall", "clock_tower",
            "tower_keep")


def occluder(a, b, z0, z1):
    """Tell the web that nothing can be seen through the upright rectangle standing on the line a-b (2D
    points) between heights z0 and z1: a house block, a terrace wall, a cliff. The runtime hides scenery
    that is completely behind occluders (world.js vis). ONLY mark what is truly opaque over the whole
    rectangle: no arches, windows you can see through, or gaps. Keep it INSIDE the solid, not on its face."""
    if math.hypot(b[0] - a[0], b[1] - a[1]) < 1.5 or z1 - z0 < 1.5:
        return
    A, B = _t3((a[0], a[1], z0)), _t3((b[0], b[1], z1))
    mark("OCCLUDER", "wall", A, 0, a=[A[0], A[2]], b=[B[0], B[2]], y0=round(z0, 2), y1=round(z1, 2))


def lt(name, x, y, yaw=0.0, scale=1.0, z=None, plinth="stone_gothic", collide=True, vis=None, stoop=None,
       occlude=None):
    """Place a LanternTown model with its footprint centre at (x, y), front facing `yaw`.
    On a slope it stands level at the HIGHEST ground under its footprint, on a plinth of material `plinth`
    that fills the gap below (None = no plinth). vis="sky" keeps it drawn from other lands.
    Solid houses also become OCCLUDERs (occlude=False for a model you can see through or under).
    Returns the floor height used."""
    w, d, _h = lt_size(name, scale)
    M = _xf((x, y, 0), yaw)
    corners = [M @ Vector((sx * w / 2, sy * d / 2, 0)) for sx in (-1, 1) for sy in (-1, 1)] + [Vector((x, y, 0))]
    gs = [ground(c.x, c.y) for c in corners]
    floor = max(gs) if z is None else z
    props = {"scale": scale}
    if vis or _state["vis"]:
        props["vis"] = vis or _state["vis"]
    mark("BUILDING", name, (x, y, floor), yaw, **props)
    if plinth and floor - min(gs) > 0.04:
        box((w + 0.2, d + 0.2, floor - min(gs) + 0.5), (x, y, min(gs) - 0.5), plinth, yaw=yaw)
    if collide:
        collider_box(x, y, w, d, yaw, z0=min(gs) - 1.5, z1=floor + _h)
    if occlude is None:
        occlude = name.startswith(SOLID_LT) and not vis
    if occlude:   # its two centre lines, as high as lt_profile.py measured the model to be solid along them
        pr = _lt_profile().get(name)
        if pr:
            for key, ax in (("across", 0), ("along", 1)):
                k, hh = (0.48, pr[key + "48"]) if pr[key + "48"] >= 0.85 * pr[key] else (0.42, pr[key])
                if hh * scale < 3.0:
                    continue
                e = Vector((w * k, 0, 0)) if ax == 0 else Vector((0, d * k, 0))
                p, q = M @ (-e), M @ e
                occluder((p.x, p.y), (q.x, q.y), min(gs) - 1.0, floor + hh * scale * 0.96)
            for key, oy in (("front", -0.34), ("back", 0.34)):
                if pr.get(key, 0) * scale >= 3.0:
                    p, q = M @ Vector((-w * 0.46, d * oy, 0)), M @ Vector((w * 0.46, d * oy, 0))
                    occluder((p.x, p.y), (q.x, q.y), min(gs) - 1.0, floor + pr[key] * scale * 0.96)
    return floor


_profile = None


def _lt_profile():
    global _profile
    if _profile is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lt_profile.json")
        _profile = json.load(open(path)) if os.path.exists(path) else {}
    return _profile


def lt_row(names, cx, cy, yaw, gap=0.0, scale=1.0, **kw):
    """A terrace of LanternTown houses with their fronts flush on a line; (cx, cy) = middle of the front line.
    Each house steps to its own floor height, as on a hill street. Returns [(name, x, y, floor)]."""
    M = _xf((cx, cy, 0), yaw)
    total = sum(lt_size(n, scale)[0] for n in names) + gap * (len(names) - 1)
    u, out = -total / 2, []
    for n in names:
        w, d, _h = lt_size(n, scale)
        p = M @ Vector((u + w / 2, d / 2, 0))
        out.append((n, p.x, p.y, lt(n, p.x, p.y, yaw, scale, **kw)))
        u += w + gap
    return out


# ---------------------------------------------------------------- planting and dressing

PROP_SOLID = {"lamp": 0.3, "lamp_double": 0.35, "banner": 0.28, "planter": 0.6, "flower_urn": 0.45, "candelabra": 0.3,
              "cafe_table": 0.5, "barrel": 0.4, "crate": 0.45, "bin": 0.3, "signpost": 0.25, "market_stall": 1.3,
              "food_cart": 1.1, "rock_small": 0.5, "rock_large": 1.1, "topiary_ball": 0.45, "topiary_cone": 0.5}


def put(name, x, y, yaw=0.0, scale=1.0, dz=0.0, ref=None, solid=True, **props):
    """A kit prop standing on the ground (or on the deck at height `ref`), with its usual collider.
    Trees and lamps get their collider from the web runtime; benches and hedges get a box here."""
    z = ground(x, y, ref) + dz
    if _state["vis"]:
        props.setdefault("vis", _state["vis"])
    mark("PROP", name, (x, y, z), yaw, scale=scale, **props)
    if not solid:
        return z
    if name == "bench":
        collider_box(x, y, 1.9 * scale, 0.7 * scale, yaw, z0=z - 0.8, z1=z + 1.6)
    elif name in ("hedge", "fence"):
        collider_box(x, y, 2.0 * scale, 0.7 * scale, yaw, z0=z - 0.8, z1=z + 2.2)
    elif name in PROP_SOLID:
        collider_circle(x, y, PROP_SOLID[name] * scale, z0=z - 0.8, z1=z + 2.4)
    return z


def scatter(kinds, count, area, seed=1, keep=None, scale=(0.85, 1.2), gap=1.2, yaw=None, max_slope=None):
    """Scatter kit props over an area on the ground.
    kinds = ["bush_round", ("fern", 3), ...] (name or (name, weight)); area = (x0, x1, y0, y1);
    keep(x, y) -> bool rejects spots (paths, plazas, water); gap = minimum spacing in metres.
    Returns the placed [(name, x, y)] so later scatters can avoid them."""
    R = _random.Random(seed)
    names = [k if isinstance(k, str) else k[0] for k in kinds]
    weights = [1 if isinstance(k, str) else k[1] for k in kinds]
    x0, x1, y0, y1 = area
    placed, tries = [], 0
    zone = _state["zone"]
    while len(placed) < count and tries < count * 30:
        tries += 1
        x, y = R.uniform(x0, x1), R.uniform(y0, y1)
        if zone and not park.inside(zone, x, y, -0.3):
            continue
        if keep and not keep(x, y):
            continue
        if any((x - px) ** 2 + (y - py) ** 2 < gap * gap for _, px, py in placed):
            continue
        if max_slope is not None:
            g = terrain_height(x, y) or 0.0
            if max(abs((terrain_height(x + 1, y) or g) - g), abs((terrain_height(x, y + 1) or g) - g)) > max_slope:
                continue
        name = R.choices(names, weights)[0]
        put(name, x, y, R.uniform(0, math.tau) if yaw is None else yaw, R.uniform(*scale))
        placed.append((name, x, y))
    return placed


def row(name, points, spacing, yaw=None, scale=1.0, jitter=0.0, seed=1, **kw):
    """Props at even spacing along a 2D polyline (lamp rows, hedges, tree avenues). yaw None = along the line."""
    R = _random.Random(seed)
    P = [Vector((p[0], p[1])) for p in points]
    carry, out = 0.0, []
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        s = carry
        while s <= L + 1e-6:
            c = a.lerp(b, s / L)
            yw = math.atan2(b.x - a.x, -(b.y - a.y)) + math.pi / 2 if yaw is None else yaw
            put(name, c.x + R.uniform(-jitter, jitter), c.y + R.uniform(-jitter, jitter), yw, scale, **kw)
            out.append((c.x, c.y))
            s += spacing
        carry = s - L
    return out


def garland(a, b, sag=0.8, spacing=0.5, r=0.075, mat="bulb", wire="iron", colors=None):
    """An overhead string of bulbs between two 3D points (octahedral bulbs: 8 triangles each)."""
    a, b = Vector(a), Vector(b)
    n = max(2, int((b - a).length / spacing))
    pts = []
    for k in range(n + 1):
        t = k / n
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        pts.append(p)
    tube(pts, 0.012, wire, sides=3)
    for k, p in enumerate(pts[1:-1]):
        m = colors[k % len(colors)] if colors else mat
        v = [p + Vector(o) * r for o in ((1, 0, -1), (0, 1, -1), (-1, 0, -1), (0, -1, -1), (0, 0, 0.1), (0, 0, -2.2))]
        add(v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]], m)
    return pts


def date_spot(id, pos, yaw, mascot=None, name="", style="bench", **props):
    """A private nook for two (mark kind DATE, props.type "nook": the contract of web/data/dates.json).
    pos = centre of its floor (2D = on the ground), yaw = the way its open front and its bench face.
    Keep about 3.5 m clear around pos. mascot = id of the mascot whose favourite it is, or None.
    style is free set-dressing information: bench | balcony | bridge | gazebo | swing | lookout | quay."""
    mark("DATE", id, _on_ground(pos), yaw, type="nook", mascot=mascot, name=name, style=style, **props)


# ---------------------------------------------------------------- transplanting legacy scenery

class Capture:
    """Everything a legacy zone script emitted, kept aside so pieces of it can be re-placed."""

    def __init__(self, buckets, manifest, groups):
        self.buckets, self.manifest, self.groups = buckets, manifest, groups
        self.taken_marks = set()
        self.taken_faces = {k: set() for k in buckets}
        self.taken_groups = set()
        self.moves = []  # (region centre, transform) of every take, for rescue()

    def take(self, region, to=(0, 0, 0), yaw=0.0, kinds=None, skip_kinds=(), geometry=True, dyn=True,
             zmin=-1e9, zmax=1e9, skip_mats=(), group_as=None, colliders=True, marks=True,
             flat=(-0.05, 0.0175)):
        """Copy the part of the old scene inside `region` to a new place.
        region = (x0, x1, y0, y1) or (cx, cy, radius), in the OLD scene's Blender coordinates.
        to = (dx, dy, dz) translation, applied after turning by `yaw` (radians, counter-clockwise seen from
        above) about the region's centre. Faces are taken when ALL their corners are inside (so the old
        flat ground stays behind) and only once. Marks inside come along with their ids (kinds = whitelist).
        DYN groups whose pivot is inside come along whole (never turn a ride whose code assumes an axis).
        Returns the number of triangles copied."""
        if len(region) == 3:
            cx, cy, rr = region
            inside = lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 <= rr * rr
        else:
            x0, x1, y0, y1 = region
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            inside = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1
        M = Matrix.Translation(Vector(to)) @ Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(yaw, 4, "Z") \
            @ Matrix.Translation((-cx, -cy, 0))
        self.moves.append(((cx, cy), M, yaw))
        tris = 0
        moved = set()
        for gid, (pivot, kind) in self.groups.items():
            if dyn and gid not in self.taken_groups and inside(pivot.x, pivot.y) and zmin - 60 <= pivot.z <= zmax + 60:
                moved.add(gid)
                self.taken_groups.add(gid)
                if gid not in _groups:
                    _groups[gid] = (M @ pivot, kind)
        for key, b in self.buckets.items():
            gid, mat = key[0], key[1]
            if mat in skip_mats:
                continue
            if gid is not None and gid != "sky":
                if gid in moved:
                    add([M @ v for v in b["v"]], b["f"], mat, gid, False)
                    _buckets[(gid, mat, None)]["s"][-len(b["f"]):] = b["s"]
                    tris += sum(len(f) - 2 for f in b["f"])
                continue
            if not geometry:
                continue
            V = b["v"]
            ok = [inside(v.x, v.y) and zmin <= v.z <= zmax for v in V]
            done = self.taken_faces[key]
            for n, (f, sm) in enumerate(zip(b["f"], b["s"])):
                if n not in done and all(ok[i] for i in f):
                    if flat and all(flat[0] <= V[i].z <= flat[1] for i in f):
                        continue   # the old flat ground: the new terrain replaces it
                    done.add(n)
                    add([M @ V[i] for i in f], [list(range(len(f)))], mat, group_as, sm)
                    tris += len(f) - 2
        if marks:
            for n, m in enumerate(self.manifest):
                if n in self.taken_marks or (kinds and m["kind"] not in kinds) or m["kind"] in skip_kinds:
                    continue
                if m["kind"] == "COLLIDER" and not colliders:
                    continue
                if m["kind"] == "DYN":
                    if m["id"] not in moved:
                        continue
                else:
                    bx, by, bz = m["pos"][0], -m["pos"][2], m["pos"][1]
                    if not inside(bx, by) or not (zmin <= bz <= zmax or m["kind"] in ("COLLIDER", "PATH")):
                        continue
                self.taken_marks.add(n)
                _manifest.append(self._moved(m, M, yaw, to[2]))
        return tris

    @staticmethod
    def _moved(m, M, yaw, dz):
        def tp(q):  # three-space point through the Blender-space transform
            return _t3(M @ Vector((q[0], -q[2], q[1])))
        c = json.loads(json.dumps(m))
        c["pos"] = tp(c["pos"])
        if c["kind"] != "PATH":
            c["yaw"] = round(c.get("yaw", 0) + yaw, 4)
        p = c["props"]
        for k in ("points", "targets"):
            if k in p:
                p[k] = [tp(q) for q in p[k]]
        if "muzzle" in p:
            p["muzzle"] = tp(p["muzzle"])
        if c["kind"] == "COLLIDER":
            # the old park was flat: its colliders stand on their own level only
            p.setdefault("y0", round(dz - 1.2, 2))
            p.setdefault("y1", round(dz + 30.0, 2))
        return c

    def rescue(self, kinds=("RIDE", "SHOP", "STALL", "GAME", "SHOW", "STAGE", "PHOTO", "STAMP", "MASCOT", "SEAT")):
        """Marks of these kinds that no take() picked up are moved with the nearest take and put on the
        ground, so nothing a guest can use is ever lost. Returns their ids."""
        out = []
        for n, m in enumerate(self.manifest):
            if n in self.taken_marks or m["kind"] not in kinds or not self.moves:
                continue
            bx, by = m["pos"][0], -m["pos"][2]
            (_c, M, yaw) = min(self.moves, key=lambda t: (t[0][0] - bx) ** 2 + (t[0][1] - by) ** 2)
            c = self._moved(m, M, yaw, 0.0)
            c["pos"][1] = round(ground(c["pos"][0], -c["pos"][2]) + (m["pos"][1] if m["kind"] in ("STAGE",) else 0), 3)
            self.taken_marks.add(n)
            _manifest.append(c)
            out.append(f'{m["kind"]}:{m["id"]}')
        return out

    def marks(self, kind=None):
        return [m for m in self.manifest if kind is None or m["kind"] == kind]


def capture(script):
    """Run a legacy zone script (blender/scripts/legacy/build_<zone>.py) without exporting it and return a
    Capture of everything it built. Your own scene so far is kept."""
    path = script if os.path.isabs(script) else os.path.join(os.path.dirname(os.path.abspath(__file__)), script)
    saved = (dict(_buckets), list(_manifest), dict(_groups), dict(_state))
    _buckets.clear()
    _manifest.clear()
    _groups.clear()
    _state["capturing"] = True
    argv = sys.argv[:]
    sys.argv = [a for a in sys.argv] + ["--no-preview"]
    try:
        _runpy.run_path(path, run_name="__main__")
    except _Captured:
        pass
    finally:
        sys.argv = argv
        cap = Capture(dict(_buckets), list(_manifest), dict(_groups))
        _buckets.clear()
        _manifest.clear()
        _groups.clear()
        _buckets.update(saved[0])
        _manifest.extend(saved[1])
        _groups.update(saved[2])
        _state.update(saved[3])
        _state["capturing"] = False
    return cap


# ---------------------------------------------------------------- the land's edge
def rim(h=6.0, mat="stone_castle", cap="marble", outer=True, seams=True, skip=(), pier=True, thick=0.8):
    """The walls a land owes the park (plan: RIM). Builds
      * the outer park wall on every edge of this land that lies on park.BOUNDS, and
      * the wall on every border shared with a land that comes LATER in park.ORDER (the earlier land owns it),
    leaving each portal open with a pier either side. skip = [(x0, x1, y0, y1)] boxes where no wall is wanted
    (you close those yourself with buildings, cliffs or water). Replace stretches with house backs freely:
    the rule is only that nobody sees or walks out of the land except through a portal."""
    zone = _state["zone"]
    bx0, bx1, by0, by1 = park.BOUNDS
    segs = []
    if outer:
        for x0, x1, y0, y1 in park.ZONES[zone]:
            for a, b in park._edges((x0, x1, y0, y1)):
                if (a[0] == b[0] and a[0] in (bx0, bx1)) or (a[1] == b[1] and a[1] in (by0, by1)):
                    segs.append((a, b, []))
    if seams:
        mine = park.ORDER.index(zone)
        for a, b, other in park.seams(zone):
            if park.ORDER.index(other) < mine:
                continue
            gaps = []
            for pid, zs, px, py, w in park.PORTALS:
                if zone in zs and other in zs:
                    gaps.append((px, py, w))
            segs.append((a, b, gaps))
    for a, b, gaps in segs:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        cuts = sorted((max(0.0, (px - a[0]) * ux + (py - a[1]) * uy - w / 2 - 0.4), min(L, (px - a[0]) * ux + (py - a[1]) * uy + w / 2 + 0.4))
                      for px, py, w in gaps if abs((px - a[0]) * uy - (py - a[1]) * ux) < 0.5
                      and -w < (px - a[0]) * ux + (py - a[1]) * uy < L + w)
        t, runs = 0.0, []
        for c0, c1 in cuts:
            if c0 - t > 0.5:
                runs.append((t, c0, True))
            t = c1
        if L - t > 0.5:
            runs.append((t, L, False))
        for t0, t1, gap_after in runs:
            n = max(1, int((t1 - t0) / 4.0))
            pts = [(a[0] + ux * (t0 + (t1 - t0) * k / n), a[1] + uy * (t0 + (t1 - t0) * k / n)) for k in range(n + 1)]
            run = []
            for p in pts:
                if any(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for x0, x1, y0, y1 in skip):
                    if len(run) > 1:
                        wall([run[0], run[-1]], h, mat, thick, cap=cap, step=4.0)
                    run = []
                else:
                    run.append(p)
            if len(run) > 1:
                wall([run[0], run[-1]], h, mat, thick, cap=cap, step=4.0)
        if pier:
            for c0, c1 in cuts:
                for t in (c0, c1):
                    x, y = a[0] + ux * t, a[1] + uy * t
                    z = ground(x, y)
                    box((1.4, 1.4, h + 1.6), (x, y, z - 0.8), mat, bevel=0.08)
                    box((1.6, 1.6, 0.2), (x, y, z + h + 0.8), "gold", bevel=0.04)
                    sphere(0.32, (x, y, z + h + 1.3), "bulb", seg=10, rings=6)
                    light((x, y, z + h + 1.4), "#ffc477", 0.9, 12)
                    collider_circle(x, y, 0.9)


def reground(kinds=("RIDE", "SHOP", "STALL", "GAME", "SHOW", "PHOTO", "STAMP", "MASCOT", "SEAT", "DATE", "PROP"), tol=0.25):
    """After transplanting: put marks that ended up under or over the ground back on it. Returns how many moved."""
    n = 0
    for m in _manifest:
        if m["kind"] in kinds:
            g = ground(m["pos"][0], -m["pos"][2], m["pos"][1])
            if abs(g - m["pos"][1]) > tol:
                m["pos"][1] = round(g, 3)
                n += 1
    return n


def audit(zone, expect_from=None):
    """Compare the gameplay marks about to be exported with the pre-remodel manifest of this zone
    (legacy/manifest/<zone>.json, or the file given): prints anything missing. Every id that exists today must exist after a rebuild."""
    path = expect_from or os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "manifest", zone + ".json")
    if not os.path.exists(path):
        return []
    kinds = ("RIDE", "SHOP", "STALL", "GAME", "SHOW", "STAGE", "PHOTO", "STAMP", "MASCOT", "SEAT", "DYN", "SPAWN", "FIREWORK")
    have = {(m["kind"], m["id"]) for m in _manifest}
    missing = sorted({(m["kind"], m["id"]) for m in json.load(open(path)) if m["kind"] in kinds} - have)
    print(f"AUDIT {zone}: {'ok' if not missing else 'MISSING ' + str(missing)}")
    return missing


def carve(x0, x1, y0, y1, z0=-1e9, z1=1e9, kinds=("COLLIDER", "PROP", "BUILDING", "SIGN", "OCCLUDER", "LIGHT")):
    """Block-out tool: clear a box of transplanted scenery. Static faces whose centre lies inside go, and so
    do the marks of `kinds` standing in it (colliders when they overlap it). The terrain is left alone when
    you give z0 above it. Returns (faces removed, marks removed)."""
    nf = 0
    for key, b in _buckets.items():
        if key[0] is not None and key[0] != "sky":
            continue
        V = b["v"]
        keep_f, keep_s = [], []
        for f, sm in zip(b["f"], b["s"]):
            c = sum((V[i] for i in f), Vector((0, 0, 0))) / len(f)
            if x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1:
                nf += 1
            else:
                keep_f.append(f)
                keep_s.append(sm)
        b["f"], b["s"] = keep_f, keep_s
    keep, nm = [], 0
    for m in _manifest:
        x, y, z = m["pos"][0], -m["pos"][2], m["pos"][1]
        hit = False
        if m["kind"] in kinds:
            r = 0.0
            p = m["props"]
            if m["kind"] == "COLLIDER":
                r = p.get("r", 0) if m["id"] == "circle" else 0.5 * math.hypot(p.get("w", 1), p.get("d", 1)) * 0.75
                lo, hi = p.get("y0", -1e9), p.get("y1", 1e9)
                hit = x0 - r <= x <= x1 + r and y0 - r <= y <= y1 + r and hi >= z0 and lo <= z1
            else:
                hit = x0 <= x <= x1 and y0 <= y <= y1 and z0 - 0.5 <= z <= z1
        if hit:
            nm += 1
        else:
            keep.append(m)
    _manifest[:] = keep
    return nf, nm


def clear_portals(only=None, depth=9.0, extra=1.0, height=6.0):
    """Block-out tool: carve a clear way from each of this land's portals (or those named in `only`) `depth`
    metres into the land."""
    zone = _state["zone"]
    for pid, zs, px, py, w in park.PORTALS:
        if zone not in zs or (only and pid not in only):
            continue
        z = park.base(px, py)
        h = w / 2 + extra
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if park.inside(zone, px + dx * 2, py + dy * 2) and not park.inside(zone, px - dx * 2, py - dy * 2):
                if dx:
                    box_ = (min(px, px + dx * depth), max(px, px + dx * depth), py - h, py + h)
                else:
                    box_ = (px - h, px + h, min(py, py + dy * depth), max(py, py + dy * depth))
                n = carve(*box_, z0=z + 0.08, z1=z + height)
                print(f"PORTAL {pid}: cleared {n}")
