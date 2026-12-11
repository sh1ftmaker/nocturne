"""Shared plumbing for the asset_*.py modules (no geometry of its own).

  capture()              context manager: everything nk emits inside goes to a private bucket set
  emit(cap, M, mirror)   push captured geometry through a 4x4 matrix into the current buckets (mirror flips X)
  frame(x, y, z, yaw, s) the placement matrix (nk convention: yaw 0 = the asset's front faces SOUTH, -Y)
  place(...)             capture + emit in one step, returns the triangle count
  loft, lathe_mod, fan   organic / modulated surfaces built in local coordinates
  preview(...)           the standalone renders: front, three-quarter, top + a sheet of parameter sets

Assets are modelled in LOCAL coordinates: origin at the base centre, front toward -Y, +X to the viewer's right
when looking at the front, +Z up, metres at scale 1.
"""
import contextlib
import math
import os
import subprocess
import sys

import bpy
import nk
from mathutils import Matrix, Vector

PI, TAU = math.pi, math.tau

# The Court's palette additions. Gold is real metal, a touch brighter and warmer than nk "gold" with a faint
# self-glow so it reads as gold (not copper) under the park's dark night sky.
GILT = nk.mat_def("court_gilt", "#f4c75c", 0.26, 0.9, "#b07a1e", 0.35)
MARBLE = "marble"
MARBLE_SHADE = nk.mat_def("court_marble_warm", "#d9cbbb", 0.3, 0.0)   # warm grey for recesses and plinths
CRIMSON = "velvet_red"
CARPET = nk.mat_def("court_carpet", "#a3172f", 0.85, 0.0, "#5a0614", 0.15)
BULB = "bulb"
FOOT = nk.mat_def("court_footlight", "#fff1cc", 0.4, 0.0, "#ffc76a", 5.0)
WINDOW = "window_warm"


# ---------------------------------------------------------------- capture / placement

@contextlib.contextmanager
def capture():
    saved = nk._buckets
    tmp = {}
    nk._buckets = tmp
    try:
        yield tmp
    finally:
        nk._buckets = saved


def tris(cap):
    return sum(len(f) - 2 for b in cap.values() for f in b["f"])


def frame(x, y, z, yaw=0.0, scale=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(scale, 4)


def emit(cap, M, mirror=False, group=None):
    """Re-add captured geometry transformed by M into whatever buckets are current."""
    F = M @ Matrix.Scale(-1, 4, (1, 0, 0)) if mirror else M
    for (g, mat, _chunk), b in cap.items():
        verts = [F @ v for v in b["v"]]
        for flag in (False, True):
            idx = [i for i, s in enumerate(b["s"]) if s == flag]
            if not idx:
                continue
            used = sorted({vi for i in idx for vi in b["f"][i]})
            remap = {vi: k for k, vi in enumerate(used)}
            faces = [[remap[vi] for vi in b["f"][i]] for i in idx]
            if mirror:
                faces = [f[::-1] for f in faces]
            nk.add([verts[vi] for vi in used], faces, mat, group if group is not None else g, flag)


def place(fn, x, y, z, yaw=0.0, scale=1.0, mirror=False, group=None):
    """Run fn() (which models in local coordinates) and place the result. Returns (fn's result, triangles)."""
    with capture() as cap:
        out = fn()
    emit(cap, frame(x, y, z, yaw, scale), mirror, group)
    return out, tris(cap)


def to_world(p, x, y, z, yaw=0.0, scale=1.0, mirror=False):
    v = Vector(p)
    if mirror:
        v.x = -v.x
    w = frame(x, y, z, yaw, scale) @ v
    return (round(w.x, 3), round(w.y, 3), round(w.z, 3))


def anchors_to_world(d, x, y, z, yaw, scale, mirror=False):
    """Recursively convert every 3-tuple in a dict/list of local anchors to world coordinates."""
    if isinstance(d, dict):
        return {k: anchors_to_world(v, x, y, z, yaw, scale, mirror) for k, v in d.items()}
    if isinstance(d, (list, tuple)) and len(d) == 3 and all(isinstance(c, (int, float)) for c in d):
        return to_world(d, x, y, z, yaw, scale, mirror)
    if isinstance(d, list):
        return [anchors_to_world(v, x, y, z, yaw, scale, mirror) for v in d]
    return d


def segs(n, lod):
    return max(4, int(round(n * (1.0 if not lod else 0.6 if lod == 1 else 0.4))))


# ---------------------------------------------------------------- local surfaces

def loft(spine, radii, mat, sides=10, up=(0, 0, 1), caps=True, smooth=True, mod=None):
    """Tube along `spine` [(x,y,z)] with elliptic sections radii [(lateral, vertical) or r].
    mod(i, j, angle) -> radius multiplier for lumpy / tufted surfaces."""
    P = [Vector(p) for p in spine]
    n = len(P)
    U = Vector(up)
    verts = []
    for i in range(n):
        a = P[max(i - 1, 0)]
        b = P[min(i + 1, n - 1)]
        t = (b - a).normalized()
        ref = U if abs(t.dot(U)) < 0.95 else Vector((0, 1, 0))
        side = t.cross(ref).normalized()
        upv = side.cross(t).normalized()
        r = radii[i]
        rx, rz = (r, r) if isinstance(r, (int, float)) else r
        for j in range(sides):
            ang = j / sides * TAU
            k = mod(i, j, ang) if mod else 1.0
            verts.append(P[i] + side * (math.cos(ang) * rx * k) + upv * (math.sin(ang) * rz * k))
    faces = []
    for i in range(n - 1):
        a, b = i * sides, (i + 1) * sides
        faces += [[a + j, b + j, b + (j + 1) % sides, a + (j + 1) % sides] for j in range(sides)]
    if caps:
        c0 = len(verts)
        verts.append(P[0] - (P[1] - P[0]).normalized() * 0.0)
        c1 = len(verts)
        verts.append(P[-1])
        faces += [[c0, (j + 1) % sides, j] for j in range(sides)]
        last = (n - 1) * sides
        faces += [[c1, last + j, last + (j + 1) % sides] for j in range(sides)]
    nk.add(verts, faces, mat, None, smooth)


def lathe_mod(profile, pos, mat, seg=24, radfn=None, smooth=True, close_top=False, close_bottom=False):
    """Revolve [(r, z)] with an optional angular radius modulation radfn(angle) (lobed basins, scallops)."""
    x0, y0, z0 = pos
    verts = []
    for r, z in profile:
        for i in range(seg):
            a = i / seg * TAU
            k = radfn(a) if radfn and r > 1e-6 else 1.0
            verts.append((x0 + r * k * math.cos(a), y0 + r * k * math.sin(a), z0 + z))
    faces = []
    for k in range(len(profile) - 1):
        a, b = k * seg, (k + 1) * seg
        faces += [[a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i] for i in range(seg)]
    if close_bottom:
        faces.append(list(range(seg - 1, -1, -1)))
    if close_top:
        n = (len(profile) - 1) * seg
        faces.append([n + i for i in range(seg)])
    nk.add(verts, faces, mat, None, smooth)


def ngon_box(poly, z0, z1, mat):
    """Vertical prism from a CCW outline at z0..z1 (local)."""
    n = len(poly)
    verts = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    faces += [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    nk.add(verts, faces, mat)


def sector(r0, r1, a0, a1, z0, z1, mat, seg=8, top=None):
    """Solid annular sector (angles in radians, 0 = +X, CCW); optional separate top material."""
    inner = [(r0 * math.cos(a0 + (a1 - a0) * i / seg), r0 * math.sin(a0 + (a1 - a0) * i / seg)) for i in range(seg + 1)]
    outer = [(r1 * math.cos(a0 + (a1 - a0) * i / seg), r1 * math.sin(a0 + (a1 - a0) * i / seg)) for i in range(seg + 1)]
    v = [(x, y, z0) for x, y in inner] + [(x, y, z0) for x, y in outer] + \
        [(x, y, z1) for x, y in inner] + [(x, y, z1) for x, y in outer]
    n = seg + 1
    I0, O0, I1, O1 = 0, n, 2 * n, 3 * n
    side = []
    for i in range(seg):
        side.append([O0 + i, O0 + i + 1, O1 + i + 1, O1 + i])      # outer wall
        side.append([I0 + i + 1, I0 + i, I1 + i, I1 + i + 1])      # inner wall (riser facing the centre)
        side.append([I0 + i, I0 + i + 1, O0 + i + 1, O0 + i])      # bottom
    side.append([I0, O0, O1, I1])
    side.append([O0 + seg, I0 + seg, I1 + seg, O1 + seg])
    topf = [[I1 + i, O1 + i, O1 + i + 1, I1 + i + 1] for i in range(seg)]
    nk.add(v, side, mat)
    nk.add(v, topf, top or mat)


# ---------------------------------------------------------------- preview

def _bounds(cap):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for b in cap.values():
        for v in b["v"]:
            lo = Vector((min(lo.x, v.x), min(lo.y, v.y), min(lo.z, v.z)))
            hi = Vector((max(hi.x, v.x), max(hi.y, v.y), max(hi.z, v.z)))
    return lo, hi


def _scene(lo, hi, res):
    sc = bpy.context.scene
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
    c = (lo + hi) / 2
    size = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, 2.0)
    # warm lamp pools like the park's lanterns, in front and to the sides
    for dx, dy, e in ((-0.6, -0.9, 1.0), (0.6, -0.9, 1.0), (0.0, -0.4, 0.6), (0.0, 0.8, 0.35)):
        L = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
        L.data.color = (1.0, 0.78, 0.5)
        L.data.energy = 900 * e * (size / 10) ** 2
        L.data.shadow_soft_size = 0.5
        L.location = (c.x + dx * size, c.y + dy * size, lo.z + 0.45 * size + 1.5)
        sc.collection.objects.link(L)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 35
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    try:
        sc.eevee.taa_render_samples = 24
    except AttributeError:
        pass
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in
                                                         sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    return cam, c, size


def _shoot(cam, pos, target, path, lens=35):
    cam.data.lens = lens
    cam.location = pos
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("ASSET preview", path)


def _ground(lo, hi, pad):
    c = (lo + hi) / 2
    r = max(hi.x - lo.x, hi.y - lo.y) / 2 + pad
    nk.box((2 * r, 2 * r, 0.05), (c.x, c.y, -0.05), "plaza_stone")


def _label(text, pos, size):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.size = size
    t = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(t)
    t.location = pos
    t.rotation_euler = (math.pi / 2, 0, 0)
    cu.materials.append(nk._material("neon_gold"))


def preview(name, outdir, default, variants, res=(1280, 720)):
    """default: fn() building the default asset at the origin.
    variants: [(label, fn(x, y)) ...] built in a row along X for the parameter sheet."""
    os.makedirs(outdir, exist_ok=True)
    nk.reset()
    with capture() as cap:
        default()
    lo, hi = _bounds(cap)
    emit(cap, Matrix.Identity(4))
    print(f"ASSET {name}: default {tris(cap)} tris, bounds {tuple(round(v, 2) for v in lo)} .. "
          f"{tuple(round(v, 2) for v in hi)}")
    _ground(lo, hi, 4.0)
    nk.build()
    cam, c, size = _scene(lo, hi, res)
    d = size * 1.9
    _shoot(cam, (c.x, c.y - d, c.z + size * 0.12), (c.x, c.y, c.z), os.path.join(outdir, f"{name}_front.png"))
    _shoot(cam, (c.x + d * 0.72, c.y - d * 0.78, c.z + d * 0.45), (c.x, c.y, c.z * 0.8),
           os.path.join(outdir, f"{name}_threequarter.png"))
    _shoot(cam, (c.x, c.y - 0.01, c.z + d * 1.3), (c.x, c.y, c.z), os.path.join(outdir, f"{name}_top.png"))
    _shoot(cam, (c.x - d * 0.55, c.y + d * 0.85, c.z + d * 0.3), (c.x, c.y, c.z * 0.8),
           os.path.join(outdir, f"{name}_back.png"))
    # far view: does the silhouette hold at distance
    _shoot(cam, (c.x + 20, c.y - 58, c.z + 18), (c.x, c.y, c.z), os.path.join(outdir, f"{name}_far60m.png"), lens=50)
    if not variants:
        return
    # parameter sheet
    nk.reset()
    x = 0.0
    labels = []
    all_lo, all_hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for label, fn in variants:
        with capture() as vc:
            fn(0.0, 0.0)
        vlo, vhi = _bounds(vc)
        w = vhi.x - vlo.x
        ox = x - vlo.x
        emit(vc, Matrix.Translation((ox, 0, 0)))
        labels.append((f"{label}  [{tris(vc)} tris]", (ox + (vlo.x + vhi.x) / 2, vlo.y - 1.0, 0.1), max(0.35, w * 0.05)))
        all_lo = Vector((min(all_lo.x, vlo.x + ox), min(all_lo.y, vlo.y), 0))
        all_hi = Vector((max(all_hi.x, vhi.x + ox), max(all_hi.y, vhi.y), max(all_hi.z, vhi.z)))
        x += w + max(2.0, w * 0.25)
    _ground(all_lo, all_hi, 3.0)
    nk.build()
    for text, pos, s in labels:
        _label(text, pos, s)
    cam, c, size = _scene(all_lo, all_hi, (1920, 720))
    span = all_hi.x - all_lo.x
    d = max(span * 0.95, all_hi.z * 2.6)
    _shoot(cam, (c.x, c.y - d, all_hi.z * 0.45 + d * 0.28), (c.x, c.y, all_hi.z * 0.3),
           os.path.join(outdir, f"{name}_sheet.png"), lens=35)


def preview_dir():
    if "--" in sys.argv:
        a = sys.argv[sys.argv.index("--") + 1:]
        if "--preview" in a:
            i = a.index("--preview")
            return a[i + 1] if i + 1 < len(a) else os.path.join(nk.PREVIEW_DIR, "assets")
    return None


def run_preview(name, default, variants):
    out = preview_dir()
    if out:
        preview(name, out, default, variants)


def montage(paths, out):
    try:
        subprocess.run(["magick", "montage", *paths, "-tile", "2x", "-geometry", "+4+4", out], check=True)
    except Exception as e:  # noqa: BLE001
        print("montage failed", e)


# ---------------------------------------------------------------- bulbs (shared by every asset)

def bulb(p, r=0.07, mat="bulb"):
    """An 8-triangle bulb (octahedron): a bright emissive point, cheap enough to stud whole ribs and risers."""
    x, y, z = p
    v = [(x + r, y, z), (x - r, y, z), (x, y + r, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]
    f = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
    nk.add(v, f, mat)


def resample(pts, step):
    P = [Vector(p) for p in pts]
    out, carry = [], step / 2
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        if L < 1e-9:
            continue
        s = carry
        while s < L:
            out.append(a.lerp(b, s / L))
            s += step
        carry = s - L
    return out


def bulb_row(rows, points, spacing, r=0.075, mat="bulb"):
    """Stud a polyline with bulbs and append the stud positions (local) to `rows` for the lighting system."""
    pts = resample(points, spacing)
    for p in pts:
        bulb(tuple(p), r, mat)
    if pts and rows is not None:
        rows.append([tuple(round(c, 3) for c in p) for p in pts])
    return pts
