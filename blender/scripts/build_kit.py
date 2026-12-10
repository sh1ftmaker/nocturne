"""NOCTURNE prop kit: one KIT group per name in nk.KIT_PROPS, modelled around the origin,
front toward -Y, feet at z=0. Every prop stays under 2500 triangles (asserted below).

Footprints (width X x depth Y x height Z, metres) for zone authors:
  lamp 0.75x0.75x4.5        lamp_double 1.9x0.6x4.6     banner 1.15x0.5x5.0
  bench 1.9x0.7x1.05        planter 1.3x0.65x0.95       tree_blossom r2.0 h4.8
  tree_wisteria r2.3 h4.7   tree_pine r1.3 h5.0         hedge 2.0x0.7x1.05 (tiles along X)
  cafe_table r0.46 h1.1     cafe_chair 0.5x0.5x1.0      fence 2.0x0.1x1.2 (tiles along X)
  rope_post  = TWO posts at x=+-0.75 joined by a red rope (one 1.5 m queue segment, tiles)
  bin r0.33 h1.15           barrel r0.45 h1.0           crate 0.9x0.9x0.9
  balloon_cluster r0.8 h3.0
  bunting, lantern_string = self-standing: poles at x=+-2.0, garland 3.0-3.9 m up (tile every 4 m)
  market_stall 2.8x1.8x3.3 (counter faces -Y)           food_cart 2.2x1.2x2.7
  signpost 1.5x0.4x4.2: five blank boards, centres z = 3.35 2.95 2.55 2.15 1.75, front face
           y=-0.12, 1.2 x 0.3 usable (put nk.sign text just in front of them)
  flower_urn r0.5 h1.55     candelabra 1.0x0.4x1.9

Run: Blender -b --factory-startup --python-exit-code 1 -P build_kit.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

TAU = math.tau
PI = math.pi
V = Vector

nk.reset()

# extra materials
nk.mat_def("kit_blossom_pale", "#ffd0e6", 0.8, 0.0, "#ffb6da", 0.2)
nk.mat_def("kit_wisteria_pale", "#c9a8f5", 0.8, 0.0, "#b48cf0", 0.22)
nk.mat_def("kit_leaf_light", "#4d8453", 0.8)
nk.mat_def("kit_balloon_pink", "#ff5aa8", 0.18, 0.1, "#c0186a", 0.35)
nk.mat_def("kit_balloon_violet", "#8e55e8", 0.18, 0.1, "#4c1fb0", 0.35)
nk.mat_def("kit_balloon_pearl", "#fbe8f2", 0.18, 0.2, "#e0b8d0", 0.2)
nk.mat_def("kit_lantern_amber", "#ffc873", 0.7, 0.0, "#ff9c33", 2.4)
nk.mat_def("kit_lantern_rose", "#ff8fbf", 0.7, 0.0, "#ff3d8e", 2.2)
nk.mat_def("kit_lantern_violet", "#b794ff", 0.7, 0.0, "#7a45ff", 2.2)

G = None  # current prop group


# ---------------------------------------------------------------- helpers

def start(name, seed=0):
    global G
    G = nk.group(name, (0, 0, 0), kind="KIT")
    random.seed(seed or sum(map(ord, name)))


def add(verts, faces, mat, smooth=False):
    nk.add(verts, faces, mat, group=G, smooth=smooth)


def box(size, pos, mat, **kw):
    nk.box(size, pos, mat, group=G, **kw)


def cyl(r, h, pos, mat, seg=8, **kw):
    nk.cyl(r, h, pos, mat, seg=seg, group=G, **kw)


def sphere(r, pos, mat, seg=8, rings=5, **kw):
    nk.sphere(r, pos, mat, seg=seg, rings=rings, group=G, **kw)


def torus(R, r, pos, mat, seg=12, sides=4, **kw):
    nk.torus(R, r, pos, mat, seg=seg, sides=sides, group=G, **kw)


def tube(points, r, mat, sides=4, closed=False):
    nk.tube(points, r, mat, sides=sides, closed=closed, group=G)


def lathe(profile, pos, mat, seg=10, smooth=True, sharp=38):
    """Like nk.lathe but keeps hard edges where the profile turns sharply and closes r=0 tips."""
    P = V(pos)

    def ring(r, z):
        if r <= 1e-4:
            return [P + V((0, 0, z))]
        return [P + V((r * math.cos(i / seg * TAU), r * math.sin(i / seg * TAU), z)) for i in range(seg)]

    runs = [[profile[0], profile[1]]]
    for k in range(2, len(profile)):
        a, b, c = (V((profile[k - 2][0], profile[k - 2][1])), V((profile[k - 1][0], profile[k - 1][1])),
                   V((profile[k][0], profile[k][1])))
        u, w = b - a, c - b
        if u.length > 1e-6 and w.length > 1e-6 and math.degrees(u.angle(w)) < sharp:
            runs[-1].append(profile[k])
        else:
            runs.append([profile[k - 1], profile[k]])
    for run in runs:
        rings = [ring(r, z) for r, z in run]
        verts, idx = [], []
        for rg in rings:
            idx.append(list(range(len(verts), len(verts) + len(rg))))
            verts += rg
        faces = []
        for a, b in zip(idx, idx[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                if len(a) == 1 and len(b) > 1:
                    faces.append([a[0], b[j], b[i]])
                elif len(b) == 1 and len(a) > 1:
                    faces.append([a[i], a[j], b[0]])
                elif len(a) > 1:
                    faces.append([a[i], a[j], b[j], b[i]])
        add(verts, faces, mat, smooth)


def octa(r, pos, mat, h=None, drop=None):
    """8-triangle gem / bulb / floret. h = upward half height, drop = downward."""
    h = r if h is None else h
    drop = h if drop is None else drop
    p = V(pos)
    verts = [p + V(o) for o in ((r, 0, 0), (0, r, 0), (-r, 0, 0), (0, -r, 0), (0, 0, h), (0, 0, -drop))]
    faces = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]]
    add(verts, faces, mat, False)


def rand_unit():
    while True:
        v = V((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        if 0.05 < v.length <= 1:
            return v.normalized()


def flower(pos, r, mat, normal=(0, 0, 1)):
    """Five-petal rosette, 10 triangles."""
    n = V(normal).normalized()
    u = n.orthogonal().normalized()
    u.rotate(Matrix.Rotation(random.uniform(0, TAU), 3, n))
    w = n.cross(u)
    p = V(pos)

    def at(a, d, lift):
        return p + (u * math.cos(a) + w * math.sin(a)) * d + n * lift

    for i in range(5):
        a = i / 5 * TAU
        add([p, at(a - 0.55, r * 0.8, r * 0.28), at(a, r * 1.12, r * 0.42), at(a + 0.55, r * 0.8, r * 0.28)],
            [[0, 1, 2, 3]], mat)


def card(pos, size, mat, normal=None):
    """A leaf / petal: one diamond quad."""
    n = rand_unit() if normal is None else V(normal).normalized()
    u = n.orthogonal().normalized()
    u.rotate(Matrix.Rotation(random.uniform(0, TAU), 3, n))
    w = n.cross(u)
    p = V(pos)
    add([p + u * size, p + w * size * 0.55, p - u * size, p - w * size * 0.55], [[0, 1, 2, 3]], mat)


def _ico():
    t = (1 + 5 ** 0.5) / 2
    vs = [V(v).normalized() for v in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
                                      (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
          (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
          (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    return vs, fs


def _ico2():
    vs, fs = _ico()
    cache, out = {}, []

    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in cache:
            cache[k] = len(vs)
            vs.append((vs[a] + vs[b]).normalized())
        return cache[k]

    for a, b, c in fs:
        ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
        out += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    return vs, out


def blob(pos, r, mat, scale=(1, 1, 1), jitter=0.22, fine=True, smooth=False):
    """Lumpy foliage mass: 80 tris (fine) or 20."""
    vs, fs = _ico2() if fine else _ico()
    p = V(pos)
    out = []
    for v in vs:
        k = r * (1 + random.uniform(-jitter, jitter))
        out.append(p + V((v.x * k * scale[0], v.y * k * scale[1], v.z * k * scale[2])))
    add(out, [list(f) for f in fs], mat, smooth)


def sprinkle(pos, r, mat, n, size, scale=(1, 1, 1), spread=(0.92, 1.28)):
    """Cards scattered over an ellipsoid shell."""
    p = V(pos)
    for _ in range(n):
        d = rand_unit()
        k = r * random.uniform(*spread)
        q = p + V((d.x * k * scale[0], d.y * k * scale[1], d.z * k * scale[2]))
        card(q, size * random.uniform(0.75, 1.25), mat, normal=d + rand_unit() * 0.7)


def bez(p0, p1, p2, p3, n=8):
    p0, p1, p2, p3 = V(p0), V(p1), V(p2), V(p3)
    out = []
    for i in range(n + 1):
        t = i / n
        s = 1 - t
        out.append(p0 * s ** 3 + p1 * 3 * s * s * t + p2 * 3 * s * t * t + p3 * t ** 3)
    return out


def curl(center, r, a0, turns, n=9, shrink=0.65, axis="y"):
    """Flat spiral in the XZ plane (axis='y') or YZ plane (axis='x'); angle a0 is the start."""
    c = V(center)
    out = []
    for i in range(n + 1):
        t = i / n
        a = a0 + turns * TAU * t
        rr = r * (1 - shrink * t)
        if axis == "y":
            out.append(c + V((rr * math.cos(a), 0, rr * math.sin(a))))
        else:
            out.append(c + V((0, rr * math.cos(a), rr * math.sin(a))))
    return out


def plate(poly, y_back, thick, mat, z=0.0, x=0.0):
    """Upright slab facing -Y from a CCW outline of (x, z) points."""
    nk.extrude(poly, thick, (x, y_back, z), mat, group=G, rot=(PI / 2, 0, 0))


def star_poly(r, r_in, points=4, cx=0.0, cy=0.0, phase=PI / 2):
    out = []
    for i in range(points * 2):
        a = phase + i / (points * 2) * TAU
        rr = r if i % 2 == 0 else r_in
        out.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return out


def crescent_poly(r, n=9):
    """Crescent opening to the right, CCW."""
    outer = [(r * math.cos(a), r * math.sin(a)) for a in (math.radians(55 + 250 * i / n) for i in range(n + 1))]
    tip_a, tip_b = V(outer[0]), V(outer[-1])
    inner = []
    for i in range(1, n):
        t = i / n
        p = tip_b.lerp(tip_a, t)
        inner.append((p.x - r * 0.95 * math.sin(PI * t), p.y))
    return outer + inner


def heart_pts(n, s):
    out = []
    for i in range(n):
        t = -i / n * TAU  # CCW
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        out.append((x * s / 16, y * s / 16))
    return out


# ---------------------------------------------------------------- street furniture

def lantern(x, y, z, s=1.0):
    """Gilded hexagonal lantern with glowing glass; z = bottom of the glass. About 0.9*s tall."""
    lathe([(0.0, -0.14 * s), (0.05 * s, -0.09 * s), (0.04 * s, -0.05 * s), (0.17 * s, 0.0)], (x, y, z), "gold", seg=6,
          smooth=False)
    lathe([(0.15 * s, 0.0), (0.25 * s, 0.46 * s)], (x, y, z), "window_warm", seg=6, smooth=False)
    for i in range(6):
        a = i / 6 * TAU
        c, sn = math.cos(a), math.sin(a)
        tube([(x + 0.158 * s * c, y + 0.158 * s * sn, z), (x + 0.26 * s * c, y + 0.26 * s * sn, z + 0.46 * s)],
             0.017 * s, "gold", sides=3)
    torus(0.165 * s, 0.022 * s, (x, y, z + 0.01 * s), "gold", seg=6, sides=3)
    torus(0.26 * s, 0.028 * s, (x, y, z + 0.46 * s), "gold", seg=6, sides=3)
    lathe([(0.34 * s, 0.46 * s), (0.2 * s, 0.56 * s), (0.09 * s, 0.68 * s), (0.07 * s, 0.74 * s)], (x, y, z), "iron",
          seg=6, smooth=False)
    lathe([(0.07 * s, 0.74 * s), (0.04 * s, 0.77 * s), (0.065 * s, 0.82 * s), (0.015 * s, 0.86 * s),
           (0.0, 0.96 * s)], (x, y, z), "gold", seg=6, smooth=False)
    for i in range(6):
        a = i / 6 * TAU
        octa(0.022 * s, (x + 0.335 * s * math.cos(a), y + 0.335 * s * math.sin(a), z + 0.45 * s), "gold",
             h=0.02 * s, drop=0.07 * s)


def post_base(x, y=0.0, k=1.0):
    lathe([(0.3 * k, 0), (0.3 * k, 0.1), (0.22 * k, 0.16), (0.19 * k, 0.45), (0.23 * k, 0.5), (0.12 * k, 0.58),
           (0.09 * k, 0.9)], (x, y, 0), "iron", seg=8, smooth=False)
    torus(0.215 * k, 0.025, (x, y, 0.5), "gold", seg=10, sides=4)
    torus(0.1 * k, 0.025, (x, y, 0.9), "gold", seg=10, sides=4)


def lamp():
    start("lamp")
    post_base(0)
    lathe([(0.09, 0.9), (0.065, 3.25)], (0, 0, 0), "iron", seg=8)
    for z, r in ((1.9, 0.09), (2.85, 0.085), (3.25, 0.1)):
        torus(r, 0.024, (0, 0, z), "gold", seg=10, sides=4)
    lathe([(0.065, 3.25), (0.045, 3.43), (0.12, 3.48)], (0, 0, 0), "gold", seg=8)
    for side in (-1, 1):  # scroll brackets cradling the lantern
        pts = bez((0.05 * side, 0, 2.8), (0.55 * side, 0, 2.85), (0.22 * side, 0, 3.22), (0.42 * side, 0, 3.5), 7)
        tube(pts, 0.024, "gold")
        tube(curl((0.29 * side, 0, 2.98), 0.12, PI / 2, -1.2 * side, 10), 0.018, "gold")
    lantern(0, 0, 3.54, 1.0)


def lamp_double():
    start("lamp_double")
    post_base(0)
    lathe([(0.08, 0.9), (0.06, 3.5)], (0, 0, 0), "iron", seg=8)
    for z in (1.9, 3.0, 3.5):
        torus(0.085, 0.026, (0, 0, z), "gold", seg=10, sides=4)
    lathe([(0.05, 3.5), (0.035, 3.75), (0.08, 3.82), (0.03, 3.9)], (0, 0, 0), "gold", seg=8)
    for side in (-1, 1):
        arm = bez((0, 0, 3.15), (0.45 * side, 0, 2.95), (0.78 * side, 0, 3.15), (0.68 * side, 0, 3.52), 9)
        tube(arm, 0.032, "iron", sides=5)
        tube(curl((0.32 * side, 0, 3.3), 0.17, -PI / 2, 1.25 * side, 11), 0.018, "gold")
        lantern(0.68 * side, 0, 3.62, 0.76)
    lantern(0, 0, 3.98, 0.7)


def banner():
    start("banner")
    post_base(0, 0, 0.8)
    lathe([(0.055, 0.9), (0.042, 4.75)], (0, 0, 0), "iron", seg=8)
    lathe([(0.04, 4.75), (0.09, 4.8), (0.04, 4.86), (0.03, 4.9)], (0, 0, 0), "gold", seg=8)
    plate(crescent_poly(0.13), 0.015, 0.03, "gold", z=5.02)
    octa(0.035, (0.03, 0, 5.02), "bulb")
    yb, t = -0.075, 0.025
    tube([(-0.56, -0.07, 4.58), (0.56, -0.07, 4.58)], 0.03, "gold", sides=6)
    for sx in (-0.58, 0.58):
        sphere(0.055, (sx, -0.07, 4.58), "gold", seg=8, rings=5)
    outline = [(-0.47, 4.55), (-0.47, 2.25), (0.0, 1.78), (0.47, 2.25), (0.47, 4.55)]
    plate(outline, yb, t, "velvet_purple")
    inner = [(-0.4, 4.46), (-0.4, 2.29), (0.0, 1.89), (0.4, 2.29), (0.4, 4.46)]
    for y in (yb - t - 0.004, yb + 0.004):
        tube([(x, y, z) for x, z in outline], 0.022, "gold", sides=4, closed=True)
        tube([(x, y, z) for x, z in inner], 0.008, "gold", sides=3, closed=True)
    for side, y in ((1, yb - t), (-1, yb + 0.012)):
        plate(crescent_poly(0.31), y, 0.012, "neon_gold", z=3.45, x=-0.02)
        plate(star_poly(0.18, 0.05), y, 0.012, "gold", z=3.47, x=0.12)
        plate(star_poly(0.13, 0.035), y, 0.012, "gold", z=4.12)
        plate(star_poly(0.1, 0.028), y, 0.012, "gold", z=2.8)
        plate(star_poly(0.05, 0.015), y, 0.012, "gold", z=2.45)
    for sx, sz in ((-0.47, 2.25), (0.0, 1.78), (0.47, 2.25)):  # tassels
        sphere(0.035, (sx, yb - t / 2, sz - 0.03), "gold", seg=6, rings=4)
        lathe([(0.06, -0.22), (0.015, -0.05)], (sx, yb - t / 2, sz), "gold", seg=6, smooth=False)


def bench():
    start("bench")
    for x in (-0.86, 0.86):
        # front leg, arm rest, back upright: all in the YZ plane
        tube(bez((x, -0.33, 0.0), (x, -0.19, 0.18), (x, -0.36, 0.3), (x, -0.27, 0.45), 6), 0.032, "iron", sides=5)
        tube(bez((x, -0.27, 0.45), (x, -0.2, 0.72), (x, -0.42, 0.72), (x, -0.28, 0.68), 7), 0.028, "iron", sides=5)
        tube(bez((x, -0.28, 0.68), (x, -0.06, 0.64), (x, 0.12, 0.64), (x, 0.24, 0.7), 5), 0.028, "iron", sides=5)
        tube(bez((x, 0.34, 0.0), (x, 0.18, 0.25), (x, 0.14, 0.55), (x, 0.31, 1.0), 8), 0.032, "iron", sides=5)
        tube([(x, -0.27, 0.43), (x, 0.2, 0.43)], 0.028, "iron", sides=5)
        tube(curl((x, -0.04, 0.26), 0.13, PI / 2, 1.35, 12, axis="x"), 0.014, "gold")
        sphere(0.05, (x, -0.33, 0.69), "gold", seg=8, rings=5)
        sphere(0.045, (x, 0.315, 1.02), "gold", seg=8, rings=5)
    for y in (-0.25, -0.12, 0.01, 0.14):
        box((1.78, 0.11, 0.04), (0, y, 0.45), "wood", bevel=0.012)
    for z, y in ((0.58, 0.19), (0.72, 0.2)):
        box((1.72, 0.035, 0.11), (0, y, z), "wood", rot=(-0.12, 0, 0))
    # crest rail with a heart and scrolls
    tube(bez((-0.86, 0.27, 0.9), (-0.35, 0.28, 0.88), (-0.3, 0.3, 1.08), (0, 0.3, 1.05), 8) +
         bez((0, 0.3, 1.05), (0.3, 0.3, 1.08), (0.35, 0.28, 0.88), (0.86, 0.27, 0.9), 8)[1:], 0.025, "gold", sides=5)
    plate(heart_pts(14, 0.09), 0.305, 0.03, "gold", z=0.95)
    for s in (-1, 1):
        tube(curl((0.24 * s, 0.28, 0.95), 0.075, PI / 2, 1.2 * s, 9), 0.012, "gold", sides=3)


def planter():
    start("planter")
    box((1.2, 0.56, 0.08), (0, 0, 0), "marble", bevel=0.02)
    box((1.1, 0.48, 0.38), (0, 0, 0.08), "marble", bevel=0.03)
    box((1.26, 0.62, 0.09), (0, 0, 0.44), "gold", bevel=0.03)
    for y in (-0.245, 0.245):
        s = -1 if y < 0 else 1
        for x in (-0.34, 0.34):
            torus(0.09, 0.012, (x, y, 0.26), "gold", seg=12, sides=3, rot=(PI / 2, 0, 0))
        plate(heart_pts(14, 0.09), y + (0 if s < 0 else 0.02), 0.02, "gold", z=0.27)
    for x in (-0.4, 0.0, 0.4):
        blob((x, 0, 0.56 + (0.07 if x == 0 else 0)), 0.23, "leaf", scale=(1.15, 1.0, 0.8))
    for _ in range(150):
        x, y = random.uniform(-0.62, 0.62), random.uniform(-0.31, 0.31)
        z = 0.57 + 0.2 * (1 - (x / 0.66) ** 2) * (1 - (y / 0.42) ** 2) + random.uniform(-0.02, 0.07)
        card((x, y, z), 0.065, "kit_leaf_light", normal=(random.uniform(-.6, .6), random.uniform(-.6, .6), 1))
    for i in range(46):
        x, y = random.uniform(-0.55, 0.55), random.uniform(-0.27, 0.27)
        z = 0.64 + 0.2 * (1 - (x / 0.66) ** 2) * (1 - (y / 0.42) ** 2) + random.uniform(0, 0.08)
        flower((x, y, z), 0.062, ("blossom_pink", "kit_blossom_pale", "blossom_pink")[i % 3],
               normal=(x * 0.5 + random.uniform(-.3, .3), y - 0.12, 1))


# ---------------------------------------------------------------- trees and greenery

def trunk(points, radii, mat="wood_dark", sides=7):
    """Tapered limb."""
    P = [V(p) for p in points]
    verts, prev = [], None
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = t.orthogonal().normalized() if prev is None else (prev - t * prev.dot(t)).normalized()
        prev = u
        w = t.cross(u)
        verts += [p + (u * math.cos(j / sides * TAU) + w * math.sin(j / sides * TAU)) * radii[i]
                  for j in range(sides)]
    faces = [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j]
             for i in range(len(P) - 1) for j in range(sides)]
    add(verts, faces, mat, True)


def tree_blossom():
    start("tree_blossom", 11)
    trunk([(0, 0, 0), (0.0, 0.0, 0.25), (-0.1, 0.03, 1.0), (0.08, -0.02, 1.8), (0.0, 0.0, 2.5)],
          [0.34, 0.2, 0.16, 0.13, 0.1])
    for dx, dy, z in ((1.15, 0.2, 3.1), (-1.15, -0.25, 3.15), (0.1, 1.0, 3.3), (-0.15, -1.05, 3.2), (0.2, 0.1, 3.9)):
        trunk([(0.02, 0, 2.0), (dx * 0.35, dy * 0.35, z - 0.55), (dx * 0.9, dy * 0.9, z)], [0.1, 0.07, 0.03], sides=5)
    clumps = [((0.0, 0.0, 4.05), 0.82), ((1.15, 0.2, 3.35), 0.72), ((-1.2, -0.25, 3.4), 0.74),
              ((0.15, 1.05, 3.5), 0.68), ((-0.15, -1.08, 3.45), 0.7), ((0.8, -0.65, 3.85), 0.52),
              ((-0.7, 0.7, 3.95), 0.55), ((1.55, -0.3, 2.95), 0.38), ((-1.5, 0.45, 2.95), 0.4)]
    for i, (c, r) in enumerate(clumps):
        mat = "blossom_pink" if i % 3 else "kit_blossom_pale"
        blob(c, r * 0.82, mat, scale=(1, 1, 0.78), jitter=0.25, fine=i < 7)
        n = int(95 * r)
        sprinkle(c, r, "blossom_pink", n, 0.12, scale=(1, 1, 0.8))
        sprinkle(c, r, "kit_blossom_pale", int(n * 0.55), 0.1, scale=(1, 1, 0.8), spread=(1.0, 1.38))
    for _ in range(26):  # fallen petals
        a, d = random.uniform(0, TAU), random.uniform(0.3, 1.6)
        card((d * math.cos(a), d * math.sin(a), 0.045), 0.07, "blossom_pink", normal=(0, 0, 1))


def raceme(x, y, z, length, mat):
    """A hanging wisteria cluster: overlapping florets tapering to a tip."""
    n = 5
    for i in range(n):
        k = 1 - i / (n + 0.8)
        zz = z - length * (i / n)
        a = i * 2.4 + x * 7
        octa(0.135 * k, (x + 0.04 * math.cos(a), y + 0.04 * math.sin(a), zz), mat, h=length / n * 0.5,
             drop=length / n * 0.7)


def tree_wisteria():
    start("tree_wisteria", 5)
    for ph in (0.0, PI):  # twisted double trunk
        pts = []
        for i in range(7):
            t = i / 6
            a = ph + t * 4.2
            r = 0.15 * (1 - t * 0.5)
            pts.append((r * math.cos(a), r * math.sin(a), t * 3.2))
        trunk(pts, [0.2, 0.14, 0.12, 0.11, 0.1, 0.09, 0.08], sides=6)
    for k in range(6):
        a = k / 6 * TAU + 0.3
        c, s = math.cos(a), math.sin(a)
        trunk([(0, 0, 3.0), (0.8 * c, 0.8 * s, 3.95), (1.75 * c, 1.75 * s, 3.8)], [0.07, 0.05, 0.02], sides=4)
    crown = [((0, 0, 4.15), 0.85)] + [((1.25 * math.cos(k / 6 * TAU), 1.25 * math.sin(k / 6 * TAU),
                                        3.9 + 0.12 * (k % 2)), 0.64) for k in range(6)]
    for i, (c, r) in enumerate(crown):
        blob(c, r * 0.85, "wisteria", scale=(1.1, 1.1, 0.55), jitter=0.3, fine=i < 1)
        sprinkle(c, r, "wisteria", int(36 * r), 0.13, scale=(1.15, 1.15, 0.65))
        sprinkle(c, r, "kit_wisteria_pale", int(17 * r), 0.11, scale=(1.15, 1.15, 0.7), spread=(1.0, 1.35))
        sprinkle(c, r, "kit_leaf_light", int(14 * r), 0.13, scale=(1.15, 1.15, 0.75), spread=(0.9, 1.3))
    for i in range(34):
        a = i * 2.399963
        d = 0.45 + 1.75 * math.sqrt((i + 0.5) / 34)
        z = 3.9 - 0.22 * d + random.uniform(-0.1, 0.1)
        raceme(d * math.cos(a), d * math.sin(a), z, random.uniform(0.7, 1.3),
               "kit_wisteria_pale" if i % 3 == 0 else "wisteria")


def pine_tier(z, r, h, n, mat, twist):
    verts = [(0, 0, z + h)]
    for i in range(n * 2):
        a = i / (n * 2) * TAU + twist
        rr = r * (random.uniform(0.92, 1.1) if i % 2 == 0 else 0.7)
        verts.append((rr * math.cos(a), rr * math.sin(a), z + (0.0 if i % 2 == 0 else 0.16)))
    verts.append((0, 0, z + h * 0.3))
    last = len(verts) - 1
    m = n * 2
    add(verts, [[1 + i, 1 + (i + 1) % m, 0] for i in range(m)] +
        [[1 + (i + 1) % m, 1 + i, last] for i in range(m)], mat, False)


def tree_pine():
    start("tree_pine", 3)
    trunk([(0, 0, 0), (0, 0, 0.2), (0, 0, 1.0)], [0.26, 0.16, 0.14])
    for i in range(8):
        t = i / 7
        r = 1.35 - 1.05 * t
        z = 0.7 + 3.45 * t
        pine_tier(z, r, 0.95 - 0.28 * t, 11 if i < 5 else 8, "leaf", i * 0.7)
        for k in range(int(34 * r)):
            a = random.uniform(0, TAU)
            u = random.uniform(0.45, 1.0)
            card((r * u * math.cos(a), r * u * math.sin(a), z + (1 - u) * 0.75 + 0.07), 0.13, "kit_leaf_light",
                 normal=(math.cos(a), math.sin(a), 1.2))
    for i in range(30):  # fairy lights spiral
        t = i / 30
        a = t * TAU * 4.3
        r = 1.3 - 1.05 * t
        octa(0.032, (r * math.cos(a), r * math.sin(a), 0.85 + 3.55 * t), "bulb")
    octa(0.15, (0, 0, 5.0), "gold", h=0.24, drop=0.14)
    octa(0.07, (0, -0.0, 5.0), "bulb", h=0.3)


def hedge():
    start("hedge", 9)
    box((2.0, 0.7, 0.1), (0, 0, 0), "marble_dark", bevel=0.02)
    nx, ny, nz = 12, 4, 5
    L, W, z0, H = 1.98, 0.62, 0.09, 0.9
    cache, verts, faces = {}, [], []

    def vid(i, j, k):
        if (i, j, k) not in cache:
            x, y, z = -L / 2 + L * i / nx, -W / 2 + W * j / ny, z0 + H * k / nz
            if 0 < i < nx:
                x += random.uniform(-0.04, 0.04)
            y += random.uniform(-0.045, 0.045)
            if k:
                z += random.uniform(-0.03, 0.04)
            if k == nz and j in (0, ny):
                z -= 0.07
                y *= 0.9
            cache[(i, j, k)] = len(verts)
            verts.append((x, y, z))
        return cache[(i, j, k)]

    for i in range(nx):
        for k in range(nz):
            faces.append([vid(i, 0, k), vid(i + 1, 0, k), vid(i + 1, 0, k + 1), vid(i, 0, k + 1)])
            faces.append([vid(i + 1, ny, k), vid(i, ny, k), vid(i, ny, k + 1), vid(i + 1, ny, k + 1)])
        for j in range(ny):
            faces.append([vid(i, j, nz), vid(i + 1, j, nz), vid(i + 1, j + 1, nz), vid(i, j + 1, nz)])
    for j in range(ny):
        for k in range(nz):
            faces.append([vid(0, j + 1, k), vid(0, j, k), vid(0, j, k + 1), vid(0, j + 1, k + 1)])
            faces.append([vid(nx, j, k), vid(nx, j + 1, k), vid(nx, j + 1, k + 1), vid(nx, j, k + 1)])
    add(verts, faces, "leaf", False)
    for i in range(390):
        face = random.random()
        x = random.uniform(-0.99, 0.99)
        if face < 0.4:
            card((x, random.uniform(-0.31, 0.31), 1.0 + random.uniform(-0.03, 0.05)), 0.07, "kit_leaf_light",
                 normal=rand_unit() * 0.7 + V((0, 0, 1)))
        else:
            s = -1 if i % 2 else 1
            card((x, s * (0.33 + random.uniform(-0.01, 0.04)), random.uniform(0.14, 0.97)), 0.07, "kit_leaf_light",
                 normal=rand_unit() * 0.7 + V((0, s, 0)))
    for i in range(34):
        s = -1 if i % 2 else 1
        x = random.uniform(-0.92, 0.92)
        if i % 3 == 0:
            flower((x, random.uniform(-0.27, 0.27), 1.045), 0.048, "blossom_pink")
        else:
            flower((x, s * 0.355, random.uniform(0.25, 0.93)), 0.05, "kit_blossom_pale" if i % 4 else "blossom_pink",
                   normal=(random.uniform(-.3, .3), s, 0.3))


def flower_urn():
    start("flower_urn", 21)
    box((0.62, 0.62, 0.1), (0, 0, 0), "marble", bevel=0.02)
    box((0.46, 0.46, 0.42), (0, 0, 0.1), "marble", bevel=0.025)
    box((0.58, 0.58, 0.08), (0, 0, 0.52), "marble", bevel=0.02)
    torus(0.12, 0.016, (0, -0.236, 0.31), "gold", seg=14, sides=4, rot=(PI / 2, 0, 0))
    plate(star_poly(0.09, 0.025), -0.23, 0.015, "gold", z=0.31)
    lathe([(0.17, 0.6), (0.08, 0.68), (0.1, 0.74), (0.3, 0.84), (0.36, 0.98), (0.33, 1.05), (0.41, 1.12),
           (0.37, 1.15), (0.3, 1.1)], (0, 0, 0), "gold", seg=14)
    for s in (-1, 1):
        tube(bez((0.34 * s, 0, 0.95), (0.55 * s, 0, 0.9), (0.55 * s, 0, 1.18), (0.4 * s, 0, 1.11), 7), 0.02, "gold")
    blob((0, 0, 1.24), 0.28, "leaf", scale=(1.15, 1.15, 0.85))
    sprinkle((0, 0, 1.24), 0.31, "kit_leaf_light", 80, 0.09, scale=(1.15, 1.15, 0.9))
    for i in range(48):
        d = rand_unit()
        d.z = abs(d.z)
        flower((d.x * 0.39, d.y * 0.39, 1.24 + d.z * 0.32), 0.064,
               ("blossom_pink", "kit_blossom_pale", "blossom_pink")[i % 3], normal=d)
    for k in range(7):  # trailing vines
        a = k / 7 * TAU + 0.2
        c, s = math.cos(a), math.sin(a)
        pts = bez((0.3 * c, 0.3 * s, 1.18), (0.52 * c, 0.52 * s, 1.2), (0.5 * c, 0.5 * s, 0.95),
                  (0.48 * c, 0.48 * s, random.uniform(0.5, 0.82)), 5)
        tube(pts, 0.008, "leaf", sides=3)
        for p in pts[1:]:
            card(p + rand_unit() * 0.03, 0.065, "kit_leaf_light", normal=(c, s, 0.3))
            if random.random() < 0.5:
                octa(0.035, p + rand_unit() * 0.04, "wisteria", drop=0.06)


# ---------------------------------------------------------------- cafe

def cafe_table():
    start("cafe_table")
    lathe([(0.43, 0.715), (0.45, 0.73), (0.45, 0.755), (0.43, 0.765), (0.0, 0.765)], (0, 0, 0), "marble", seg=20)
    torus(0.45, 0.018, (0, 0, 0.74), "gold", seg=20, sides=4)
    lathe([(0.05, 0.12), (0.07, 0.2), (0.032, 0.28), (0.028, 0.5), (0.06, 0.58), (0.03, 0.64), (0.14, 0.715)],
          (0, 0, 0), "gold", seg=8)
    for k in range(3):
        a = k / 3 * TAU + PI / 2
        c, s = math.cos(a), math.sin(a)
        pts = [(p.x * c, p.x * s, p.z) for p in
               bez((0.04, 0, 0.22), (0.18, 0, 0.27), (0.18, 0, 0.0), (0.34, 0, 0.022), 8)]
        tube(pts, 0.022, "iron", sides=5)
        ring = [(p.x * c, p.x * s, p.z) for p in curl((0.17, 0, 0.19), 0.07, PI, -1.1, 9)]
        tube(ring, 0.01, "gold", sides=3)
    # candle lantern and a little vase with a rose
    lathe([(0.065, 0.765), (0.03, 0.785), (0.02, 0.81)], (0.06, 0.03, 0), "gold", seg=8)
    cyl(0.024, 0.11, (0.06, 0.03, 0.81), "marble", seg=6)
    octa(0.018, (0.06, 0.03, 0.955), "bulb", h=0.045, drop=0.025)
    lathe([(0.025, 0.765), (0.045, 0.81), (0.018, 0.88), (0.026, 0.9)], (-0.12, -0.05, 0), "glass", seg=8)
    tube([(-0.12, -0.05, 0.79), (-0.13, -0.06, 1.02)], 0.005, "leaf", sides=3)
    blob((-0.13, -0.06, 1.04), 0.045, "velvet_red", jitter=0.2, fine=False)
    card((-0.11, -0.05, 0.96), 0.05, "leaf", normal=(0.3, -1, 0.5))


def cafe_chair():
    start("cafe_chair")
    lathe([(0.0, 0.43), (0.22, 0.43), (0.24, 0.455), (0.19, 0.5), (0.0, 0.515)], (0, 0, 0), "velvet_pink", seg=14)
    torus(0.235, 0.018, (0, 0, 0.44), "gold", seg=16, sides=4)
    for sx in (-1, 1):
        tube(bez((0.16 * sx, -0.16, 0.44), (0.22 * sx, -0.22, 0.26), (0.12 * sx, -0.13, 0.17),
                 (0.22 * sx, -0.23, 0.0), 7), 0.017, "gold", sides=5)
        tube(bez((0.16 * sx, 0.16, 0.44), (0.15 * sx, 0.15, 0.28), (0.18 * sx, 0.2, 0.12),
                 (0.22 * sx, 0.26, 0.0), 6), 0.017, "gold", sides=5)
        # back upright
        tube(bez((0.15 * sx, 0.18, 0.44), (0.15 * sx, 0.22, 0.6), (0.21 * sx, 0.24, 0.72),
                 (0.19 * sx, 0.25, 0.84), 6), 0.016, "gold", sides=5)
    torus(0.15, 0.009, (0, 0, 0.17), "gold", seg=12, sides=3)
    heart = [(x, 0.25, 0.78 + z) for x, z in heart_pts(22, 0.2)]
    tube(heart, 0.017, "gold", sides=5, closed=True)
    for s in (-1, 1):
        tube(curl((0.07 * s, 0.25, 0.8), 0.065, -PI / 2 if s > 0 else -PI / 2, 1.2 * s, 10), 0.008, "gold", sides=3)
    tube([(0, 0.18, 0.45), (0, 0.25, 0.65)], 0.012, "gold")


# ---------------------------------------------------------------- barriers, street clutter

def fence():
    start("fence")
    for x in (-0.965, 0.965):
        box((0.07, 0.09, 1.06), (x, 0, 0), "iron", bevel=0.012)
        box((0.07, 0.11, 0.04), (x, 0, 1.06), "gold")
        octa(0.045, (x, 0, 1.17), "gold", h=0.08, drop=0.07)
    for z, r in ((0.13, 0.022), (0.74, 0.016), (0.9, 0.024)):
        tube([(-0.95, 0, z), (0.95, 0, z)], r, "gold" if z > 0.8 else "iron", sides=5)
    n = 11
    for i in range(n):
        x = -0.8 + 1.6 * i / (n - 1)
        tall = 1.07 if i % 2 else 0.99
        cyl(0.013, tall - 0.04, (x, 0, 0.04), "iron", seg=4, caps=False)
        octa(0.032, (x, 0, tall + 0.045), "gold", h=0.085, drop=0.035)
    for i in range(n - 1):
        x = -0.8 + 1.6 * (i + 0.5) / (n - 1)
        torus(0.062, 0.009, (x, 0, 0.82), "gold", seg=10, sides=3, rot=(PI / 2, 0, 0))
    for x in (-0.48, 0.48):
        for s in (-1, 1):
            tube(curl((x + 0.075 * s, 0, 0.33), 0.09, PI / 2, 1.25 * s, 10), 0.01, "gold", sides=3)
    torus(0.11, 0.012, (0, 0, 0.44), "gold", seg=14, sides=3, rot=(PI / 2, 0, 0))
    plate(star_poly(0.1, 0.03), 0.01, 0.02, "gold", z=0.44)


def rope_post():
    start("rope_post")
    for x in (-0.75, 0.75):
        lathe([(0.17, 0), (0.17, 0.03), (0.07, 0.07), (0.03, 0.12), (0.028, 0.88), (0.05, 0.9), (0.03, 0.93),
               (0.055, 0.97), (0.045, 1.02), (0.0, 1.04)], (x, 0, 0), "gold", seg=10)
    pts = [(-0.72 + 1.44 * i / 12, 0, 0.9 - 0.24 * (1 - (i / 6 - 1) ** 2)) for i in range(13)]
    tube(pts, 0.03, "velvet_red", sides=7)
    for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        tube([p, V(p).lerp(V(q), 0.5)], 0.037, "gold", sides=7)


def bin_prop():
    start("bin")
    lathe([(0.24, 0), (0.27, 0.05), (0.22, 0.09)], (0, 0, 0), "gold", seg=12)
    lathe([(0.23, 0.09), (0.27, 0.82)], (0, 0, 0), "iron", seg=12)
    for i in range(12):
        a = i / 12 * TAU
        c, s = math.cos(a), math.sin(a)
        tube([(0.247 * c, 0.247 * s, 0.16), (0.278 * c, 0.278 * s, 0.76)], 0.012, "gold", sides=3)
    for z, r in ((0.14, 0.245), (0.78, 0.278)):
        torus(r, 0.022, (0, 0, z), "gold", seg=16, sides=4)
    lathe([(0.3, 0.82), (0.31, 0.88), (0.27, 0.9)], (0, 0, 0), "gold", seg=12)
    lathe([(0.25, 0.9), (0.2, 0.99), (0.09, 1.05), (0.04, 1.06)], (0, 0, 0), "iron", seg=12)
    lathe([(0.04, 1.06), (0.025, 1.08), (0.05, 1.12), (0.0, 1.17)], (0, 0, 0), "gold", seg=8)
    plate(heart_pts(14, 0.09), -0.262, 0.02, "neon_pink", z=0.47)


def barrel():
    start("barrel")
    zs = [0.0, 0.2, 0.5, 0.8, 1.0]
    rs = [0.35, 0.42, 0.455, 0.42, 0.35]
    n = 14
    for i in range(n):
        verts = []
        for z, r in zip(zs, rs):
            for f, k in ((0.03, 0.965), (0.5, 1.0), (0.97, 0.965)):
                a = (i + f) / n * TAU
                verts.append((r * k * math.cos(a), r * k * math.sin(a), z))
        faces = [[k * 3 + j, k * 3 + j + 1, (k + 1) * 3 + j + 1, (k + 1) * 3 + j]
                 for k in range(len(zs) - 1) for j in range(2)]
        add(verts, faces, "wood", False)
    cyl(0.335, 0.94, (0, 0, 0.01), "wood_dark", seg=14, caps=True, smooth=False)
    for z, r in ((0.07, 0.378), (0.24, 0.426), (0.76, 0.426), (0.93, 0.378)):
        lathe([(r - 0.012, z - 0.04), (r + 0.012, z - 0.025), (r + 0.012, z + 0.025), (r - 0.012, z + 0.04)],
              (0, 0, 0), "iron", seg=14, smooth=False)
    torus(0.345, 0.018, (0, 0, 0.99), "wood", seg=14, sides=4)
    torus(0.115, 0.014, (0, -0.462, 0.5), "gold", seg=14, sides=4, rot=(PI / 2, 0, 0))
    plate(heart_pts(14, 0.075), -0.44, 0.03, "gold", z=0.5)
    cyl(0.04, 0.025, (0.1, 0.08, 0.95), "gold", seg=8)


def crate():
    start("crate")
    box((0.82, 0.82, 0.82), (0, 0, 0.04), "wood_dark")
    h = 0.41
    for x in (-h, h):
        for y in (-h, h):
            box((0.11, 0.11, 0.9), (x, y, 0), "wood", bevel=0.012)
            for z in (-0.005, 0.8):
                box((0.125, 0.125, 0.105), (x, y, z), "gold")
    for z in (0.015, 0.775):
        for s in (-h, h):
            box((0.72, 0.1, 0.1), (0, s, z), "wood")
            box((0.1, 0.72, 0.1), (s, 0, z), "wood")
    diag = math.atan2(0.66, 0.72)
    for s in (-1, 1):
        box((0.96, 0.035, 0.1), (s * 0.0, s * 0.425, 0.4), "wood", rot=(0, -s * diag, 0))
        box((0.035, 0.96, 0.1), (s * 0.425, 0.0, 0.4), "wood", rot=(s * diag, 0, 0))
    for x in (-0.22, 0.0, 0.22):
        box((0.2, 0.7, 0.025), (x, 0, 0.855), "wood")
    plate(star_poly(0.13, 0.05, 5), -0.445, 0.012, "gold", z=0.45)


# ---------------------------------------------------------------- party

def heart_balloon(c, s, mat):
    c = V(c)
    n = 16
    outline = heart_pts(n, s)
    depths = [(-0.42, 0.0), (-0.36, 0.6), (-0.2, 0.9), (0.0, 1.0), (0.2, 0.9), (0.36, 0.6), (0.42, 0.0)]
    verts = [c + V((0, depths[0][0] * s, 0.05 * s))]
    for d, k in depths[1:-1]:
        verts += [c + V((x * k, d * s, (z - 0.05 * s) * k + 0.05 * s)) for x, z in outline]
    verts.append(c + V((0, depths[-1][0] * s, 0.05 * s)))
    last = len(verts) - 1
    faces = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
    for k in range(4):
        a, b = 1 + k * n, 1 + (k + 1) * n
        faces += [[a + i, b + i, b + (i + 1) % n, a + (i + 1) % n] for i in range(n)]
    a = 1 + 4 * n
    faces += [[a + i, last, a + (i + 1) % n] for i in range(n)]
    add(verts, faces, mat, True)
    octa(0.035, c + V((0, 0, -1.02 * s)), mat, h=0.05, drop=0.02)


def balloon_cluster():
    start("balloon_cluster")
    lathe([(0.2, 0), (0.2, 0.08), (0.14, 0.14), (0.05, 0.18), (0.07, 0.24), (0.0, 0.28)], (0, 0, 0), "gold", seg=10)
    balloons = [((0.0, 0.0, 2.65), "H", "kit_balloon_pink", 0.34), ((-0.5, 0.1, 2.28), "R", "kit_balloon_violet", 0.27),
                ((0.52, -0.05, 2.32), "R", "kit_balloon_pearl", 0.26), ((-0.24, -0.3, 2.02), "H", "kit_balloon_pearl", 0.25),
                ((0.28, -0.28, 1.97), "H", "kit_balloon_violet", 0.26), ((0.14, 0.38, 2.12), "R", "kit_balloon_pink", 0.26),
                ((-0.3, 0.34, 2.62), "R", "gold", 0.23)]
    for c, shape, mat, s in balloons:
        c = V(c)
        if shape == "H":
            heart_balloon(c, s, mat)
            knot = c + V((0, 0, -1.02 * s))
        else:
            sphere(s * 0.95, c, mat, seg=12, rings=8, scale=(1, 1, 1.16))
            knot = c + V((0, 0, -s * 1.12))
            lathe([(0.04, -0.04), (0.0, 0.03)], knot, mat, seg=6)
        mid = V((knot.x * 0.35 + random.uniform(-.05, .05), knot.y * 0.35, knot.z * 0.55))
        tube([(0, 0, 0.26), mid, knot], 0.005, "gold", sides=3)
    for s in (-1, 1):  # ribbon bow
        tube([(0, -0.03, 0.34), (0.12 * s, -0.04, 0.42), (0.14 * s, -0.04, 0.31), (0, -0.03, 0.34),
              (0.1 * s, -0.08, 0.1)], 0.014, "velvet_pink", sides=4)


def garland_posts(top=3.95):
    for x in (-2.0, 2.0):
        lathe([(0.14, 0), (0.14, 0.08), (0.07, 0.16), (0.045, 0.4)], (x, 0, 0), "iron", seg=8, smooth=False)
        lathe([(0.04, 0.4), (0.03, top)], (x, 0, 0), "iron", seg=6)
        torus(0.045, 0.016, (x, 0, 0.4), "gold", seg=8, sides=4)
        lathe([(0.03, top), (0.07, top + 0.05), (0.035, top + 0.1), (0.0, top + 0.22)], (x, 0, 0), "gold", seg=8)


def sag(n, z, depth, y=0.0):
    return [V((-2.0 + 4.0 * i / n, y, z - depth * (1 - (2 * i / n - 1) ** 2))) for i in range(n + 1)]


def sag_z(x, z, depth):
    return z - depth * (1 - (x / 2.0) ** 2)


def bunting():
    start("bunting")
    garland_posts()
    for z, depth, y, count, flag in ((3.9, 0.45, -0.01, 15, 0.34), (3.5, 0.55, 0.01, 12, 0.24)):
        tube(sag(14, z, depth, y), 0.008, "gold", sides=3)
        mats = ("velvet_pink", "velvet_purple", "cloth_white") if count == 15 else ("velvet_purple", "velvet_pink")
        for i in range(count):
            x = -2.0 + 4.0 * (i + 0.5) / count
            w = 4.0 / count * 0.42
            za, zb = sag_z(x - w, z, depth), sag_z(x + w, z, depth)
            zm = (za + zb) / 2 - flag
            add([(x - w, y, za), (x, y - 0.03, zm), (x + w, y, zb)], [[0, 1, 2]], mats[i % len(mats)])
            octa(0.018, (x, y - 0.018, (za + zb) / 2 - flag * 0.38), "gold", h=0.028)
    for i in range(1, 16):
        x = -2.0 + 4.0 * i / 16
        octa(0.032, (x, -0.02, sag_z(x, 3.9, 0.45) - 0.045), "bulb", h=0.045)


def lantern_string():
    start("lantern_string")
    garland_posts()
    tube(sag(16, 3.9, 0.4), 0.01, "iron", sides=3)
    mats = ("kit_lantern_amber", "kit_lantern_rose", "kit_lantern_amber", "kit_lantern_violet")
    for i in range(7):
        x = -2.0 + 4.0 * (i + 0.5) / 7
        z = sag_z(x, 3.9, 0.4)
        big = 1.2 if i % 2 else 0.95
        drop = 0.1
        tube([(x, 0, z), (x, 0, z - drop)], 0.006, "iron", sides=3)
        base = z - drop - 0.3 * big
        mat = mats[i % 4]
        lathe([(0.055 * big, 0.0), (0.125 * big, 0.06 * big), (0.15 * big, 0.15 * big), (0.125 * big, 0.24 * big),
               (0.055 * big, 0.3 * big)], (x, 0, base), mat, seg=10, smooth=True, sharp=60)
        for zz in (0.0, 0.29 * big):
            cyl(0.065 * big, 0.028, (x, 0, base + zz - 0.012), "gold", seg=8)
        lathe([(0.032, -0.17), (0.008, -0.03), (0.0, -0.012)], (x, 0, base), "gold", seg=5, smooth=False)
    for i in range(1, 7):
        x = -2.0 + 4.0 * i / 7
        octa(0.03, (x, 0, sag_z(x, 3.9, 0.4) - 0.04), "bulb")


# ---------------------------------------------------------------- stalls

def stripes_roof(w, d, eave, rise, n, mats, y0=0.0):
    """Hipped tent roof with striped gores and a scalloped, gold-edged valance."""
    ridge = w * 0.28
    for side in (-1, 1):  # front and back slopes
        for i in range(n):
            a, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
            ta, tb = a / (w / 2) * ridge, b / (w / 2) * ridge
            ya, yt = y0 + side * d / 2, y0
            mid = 0.55
            pa = V((a, ya, eave))
            pb = V((b, ya, eave))
            qa, qb = V((ta, yt, eave + rise)), V((tb, yt, eave + rise))
            ma, mb = pa.lerp(qa, mid), pb.lerp(qb, mid)
            ma.z -= rise * 0.13
            mb.z -= rise * 0.13
            quadl = [pa, pb, mb, ma, qb, qa]
            faces = [[0, 1, 2, 3], [3, 2, 4, 5]]
            if side > 0:
                faces = [f[::-1] for f in faces]
            add(quadl, faces, mats[i % 2])
    for s in (-1, 1):  # side gores
        a, b = (s * w / 2, y0 - d / 2, eave), (s * w / 2, y0 + d / 2, eave)
        top = (s * ridge, y0, eave + rise)
        mid = (s * w / 2, y0, eave)
        add([a, mid, top], [[0, 1, 2] if s > 0 else [2, 1, 0]], mats[0])
        add([mid, b, top], [[0, 1, 2] if s > 0 else [2, 1, 0]], mats[1])

    def valance(p0, p1, count):
        p0, p1 = V(p0), V(p1)
        for i in range(count):
            a, b = p0.lerp(p1, i / count), p0.lerp(p1, (i + 1) / count)
            m = (a + b) / 2
            drop = 0.26
            pts = [a, a + V((0, 0, -0.13)), a.lerp(b, 0.22) + V((0, 0, -0.22)), m + V((0, 0, -drop)),
                   a.lerp(b, 0.78) + V((0, 0, -0.22)), b + V((0, 0, -0.13)), b]
            add(pts, [list(range(7))], mats[i % 2])
            octa(0.03, m + V((0, 0, -drop - 0.025)), "gold")
        tube([p0, p1], 0.028, "gold", sides=4)

    x, yf, yb = w / 2, y0 - d / 2, y0 + d / 2
    valance((-x, yf, eave), (x, yf, eave), n)
    valance((x, yb, eave), (-x, yb, eave), n)
    valance((x, yf, eave), (x, yb, eave), max(4, n // 2))
    valance((-x, yb, eave), (-x, yf, eave), max(4, n // 2))
    tube([(-ridge, y0, eave + rise), (ridge, y0, eave + rise)], 0.03, "gold", sides=4)
    return ridge


def jar(x, y, z, mat, r=0.07, h=0.17):
    lathe([(r * 0.8, 0), (r, h * 0.2), (r, h * 0.75), (r * 0.5, h * 0.92)], (x, y, z), mat, seg=7)
    lathe([(r * 0.62, h * 0.92), (r * 0.62, h * 1.06), (0.0, h * 1.22)], (x, y, z), "gold", seg=6, smooth=False)


def market_stall():
    start("market_stall")
    # counter
    box((2.4, 0.5, 0.1), (0, -0.52, 0), "wood")
    box((2.3, 0.42, 0.82), (0, -0.52, 0.1), "velvet_purple")
    box((2.52, 0.62, 0.09), (0, -0.55, 0.92), "wood", bevel=0.02)
    for z in (0.14, 0.84):
        box((2.34, 0.03, 0.045), (0, -0.74, z), "gold")
    for x in (-1.14, -0.38, 0.38, 1.14):
        box((0.06, 0.04, 0.82), (x, -0.74, 0.1), "gold")
    for x in (-0.76, 0.0, 0.76):
        torus(0.17, 0.016, (x, -0.74, 0.51), "gold", seg=10, sides=3, rot=(PI / 2, 0, 0))
        plate(heart_pts(14, 0.1), -0.735, 0.025, "gold", z=0.51)
    for x in (-1.22, 1.22):
        for y in (-0.72, 0.7):
            lathe([(0.055, 0), (0.045, 2.4)], (x, y, 0), "gold", seg=6)
    # back wall, shelves, goods
    box((2.4, 0.07, 1.95), (0, 0.69, 0), "velvet_purple")
    for z in (1.12, 1.62):
        box((2.3, 0.28, 0.05), (0, 0.52, z), "wood")
        box((2.3, 0.025, 0.03), (0, 0.37, z + 0.01), "gold")
    cols = ("velvet_red", "candy_mint", "cloth_white", "velvet_red")
    for k, z in enumerate((1.17, 1.67)):
        for i in range(6):
            x = -0.95 + 0.38 * i
            if (i + k) % 2:
                jar(x, 0.52, z, cols[(i + k) % 4], 0.08, 0.2)
            else:  # little plush prize
                m = cols[(i + k * 2) % 4]
                sphere(0.1, (x, 0.52, z + 0.09), m, seg=6, rings=4)
                for s in (-1, 1):
                    octa(0.045, (x + 0.075 * s, 0.52, z + 0.19), m)
    for i, x in enumerate((-0.9, -0.68, 0.7, 0.92)):
        jar(x, -0.55, 1.01, cols[i], 0.085, 0.22)
    lathe([(0.13, 0), (0.04, 0.03), (0.035, 0.1), (0.26, 0.12), (0.0, 0.14)], (0.0, -0.55, 1.01), "gold", seg=10)
    for i in range(9):
        a = i / 8 * TAU
        d = 0.0 if i == 8 else 0.15
        octa(0.065, (d * math.cos(a), -0.55 + d * math.sin(a), 1.19 + (0.07 if i == 8 else 0)), cols[i % 4], h=0.055)
    ridge = stripes_roof(2.8, 1.8, 2.42, 0.72, 8, ("velvet_red", "cloth_white"))
    for s in (-1, 1):
        lathe([(0.025, 0), (0.07, 0.05), (0.02, 0.1), (0.0, 0.28)], (s * ridge, 0, 3.13), "gold", seg=8)
    for i in range(13):
        octa(0.038, (-1.32 + 2.64 * i / 12, -0.94, 2.38), "bulb", h=0.048)
    for x in (-0.82, 0.82):
        tube([(x, -0.7, 2.42), (x, -0.7, 2.08)], 0.008, "gold", sides=3)
        sphere(0.095, (x, -0.7, 1.98), "bulb", seg=6, rings=4, scale=(1, 1, 1.15))
        cyl(0.05, 0.035, (x, -0.7, 2.075), "gold", seg=6)


def wheel(x, y, z, r):
    torus(r, 0.04, (x, y, z), "gold", seg=20, sides=5, rot=(PI / 2, 0, 0))
    torus(r * 0.82, 0.016, (x, y, z), "gold", seg=20, sides=3, rot=(PI / 2, 0, 0))
    for i in range(10):
        a = i / 10 * TAU
        tube([(x, y, z), (x + r * math.cos(a), y, z + r * math.sin(a))], 0.016, "gold", sides=3)
    cyl(0.075, 0.1, (x, y + 0.05, z), "gold", seg=8, rot=(PI / 2, 0, 0))
    octa(0.04, (x, y - 0.065, z), "gold")


def food_cart():
    start("food_cart")
    box((1.6, 0.76, 0.56), (0, 0, 0.5), "velvet_pink", bevel=0.05)
    box((1.74, 0.9, 0.08), (0, 0, 1.06), "cloth_white", bevel=0.02)
    box((1.66, 0.82, 0.05), (0, 0, 0.48), "gold")
    for y in (-0.385, 0.385):
        for x in (-0.55, 0.0, 0.55):
            tube([(x - 0.2, y, 0.6), (x + 0.2, y, 0.6), (x + 0.2, y, 0.97), (x - 0.2, y, 0.97)], 0.012, "gold",
                 sides=3, closed=True)
    plate(heart_pts(16, 0.12), -0.37, 0.03, "gold", z=0.8, x=-0.0)
    for y in (-0.47, 0.47):
        wheel(0.45, y, 0.43, 0.42)
    for y in (-0.3, 0.3):  # prop legs and push handle
        tube([(-0.65, y, 0.5), (-0.7, y, 0.0)], 0.03, "gold", sides=5)
        sphere(0.045, (-0.7, y, 0.045), "gold", seg=6, rings=4)
        tube(bez((0.8, y, 0.8), (1.05, y, 0.8), (1.0, y, 1.05), (1.18, y, 1.05), 6), 0.025, "gold", sides=5)
    tube([(1.18, -0.36, 1.05), (1.18, 0.36, 1.05)], 0.032, "gold", sides=6)
    for x in (-0.76, 0.76):
        for y in (-0.37, 0.37):
            tube([(x, y, 1.1), (x, y, 2.05)], 0.022, "gold", sides=5)
    # goods: glass jars, cupcakes, a tiered stand
    for i, x in enumerate((-0.6, -0.4)):
        jar(x, 0.12, 1.14, "glass", 0.09, 0.27)
        jar(x + 0.1, -0.18, 1.14, ("velvet_red", "candy_mint")[i], 0.065, 0.16)
    tube([(0.35, 0, 1.14), (0.35, 0, 1.6)], 0.015, "gold", sides=5)
    for z, r, n in ((1.17, 0.27, 8), (1.38, 0.18, 5), (1.58, 0.09, 1)):
        cyl(r, 0.02, (0.35, 0, z), "gold", seg=10)
        for i in range(n):
            a = i / n * TAU
            d = r * 0.7 if n > 1 else 0
            px, py = 0.35 + d * math.cos(a), d * math.sin(a)
            cyl(0.035, 0.05, (px, py, z + 0.02), "cloth_white", seg=6, r2=0.05, caps=False)
            octa(0.058, (px, py, z + 0.09), ("velvet_red", "candy_mint", "velvet_pink")[i % 3], h=0.05, drop=0.025)
    # scalloped parasol canopy
    n = 14
    rx, ry = 1.1, 0.68
    levels = [(1.0, 2.05), (0.78, 2.28), (0.45, 2.44), (0.0, 2.52)]
    for i in range(n):
        a0, a1 = i / n * TAU, (i + 1) / n * TAU
        am = (a0 + a1) / 2
        mat = ("velvet_pink", "cloth_white")[i % 2]
        verts = []
        for k, z in levels[:-1]:
            verts += [(rx * k * math.cos(a0), ry * k * math.sin(a0), z), (rx * k * math.cos(a1), ry * k * math.sin(a1), z)]
        verts.append((0, 0, levels[-1][1]))
        add(verts, [[0, 1, 3, 2], [2, 3, 5, 4], [4, 5, 6]], mat)
        p0 = V((rx * math.cos(a0), ry * math.sin(a0), 2.05))
        p1 = V((rx * math.cos(a1), ry * math.sin(a1), 2.05))
        m = V((rx * 1.02 * math.cos(am), ry * 1.02 * math.sin(am), 1.88))
        add([p0, p0.lerp(m, 0.5) + V((0, 0, -0.06)), m, p1.lerp(m, 0.5) + V((0, 0, -0.06)), p1], [[0, 1, 2, 3, 4]], mat)
        tube([p0, p1], 0.018, "gold", sides=3)
        octa(0.028, m + V((0, 0, -0.025)), "bulb")
    lathe([(0.06, 2.5), (0.03, 2.57), (0.07, 2.63), (0.02, 2.68), (0.0, 2.82)], (0, 0, 0), "gold", seg=8)


# ---------------------------------------------------------------- signpost and candelabra

def signpost():
    start("signpost")
    post_base(0, 0.04)
    lathe([(0.075, 0.9), (0.06, 3.65)], (0, 0.04, 0), "iron", seg=8)
    for z in (1.4, 3.65):
        torus(0.085, 0.026, (0, 0.04, z), "gold", seg=10, sides=4)
    for i, z in enumerate((3.35, 2.95, 2.55, 2.15, 1.75)):
        d = 1 if i % 2 == 0 else -1
        out = [(-0.68, -0.165), (0.6, -0.165), (0.76, 0.0), (0.6, 0.165), (-0.68, 0.165), (-0.62, 0.0)]
        out = [(x * d, h) for x, h in out]
        if d < 0:
            out = out[::-1]
        plate(out, -0.04, 0.07, "marble_dark", z=z)
        tube([(x * 0.985, -0.115, z + h * 0.97) for x, h in out], 0.018, "gold", sides=4, closed=True)
        octa(0.03, (-0.62 * d, -0.12, z), "gold")
    # crown: scrolls and a crescent moon holding a glowing star
    for s in (-1, 1):
        tube(bez((0, 0.04, 3.68), (0.45 * s, 0.04, 3.65), (0.45 * s, 0.04, 4.0), (0.24 * s, 0.04, 3.9), 8), 0.022, "gold")
    lathe([(0.06, 3.66), (0.03, 3.74), (0.07, 3.8), (0.02, 3.86)], (0, 0.04, 0), "gold", seg=8)
    plate(crescent_poly(0.22, 11), 0.065, 0.05, "gold", z=4.05)
    plate(star_poly(0.11, 0.035), 0.055, 0.03, "bulb", z=4.06, x=0.08)


def candelabra():
    start("candelabra")
    for k in range(3):
        a = k / 3 * TAU - PI / 2
        c, s = math.cos(a), math.sin(a)
        pts = [(p.x * c, p.x * s, p.z) for p in
               bez((0.02, 0, 0.35), (0.18, 0, 0.35), (0.12, 0, 0.0), (0.3, 0, 0.03), 8)]
        tube(pts, 0.024, "gold", sides=5)
        sphere(0.035, (0.3 * c, 0.3 * s, 0.035), "gold", seg=6, rings=4)
    lathe([(0.05, 0.25), (0.08, 0.34), (0.03, 0.42), (0.022, 0.8), (0.05, 0.87), (0.022, 0.94), (0.018, 1.3),
           (0.04, 1.36), (0.018, 1.45), (0.022, 1.62)], (0, 0, 0), "gold", seg=8)

    def candle(x, z, h):
        lathe([(0.02, 0), (0.065, 0.035), (0.055, 0.05)], (x, 0, z), "gold", seg=8)
        cyl(0.028, h, (x, 0, z + 0.04), "candy_white", seg=6)
        octa(0.026, (x, 0, z + h + 0.095), "bulb", h=0.07, drop=0.035)

    candle(0, 1.6, 0.24)
    for s in (-1, 1):
        for x, z0, z1, h in ((0.24, 1.22, 1.52, 0.2), (0.45, 1.0, 1.4, 0.18)):
            tube(bez((0, 0, z0), (x * s * 0.6, 0, z0 - 0.2), (x * s * 1.08, 0, z0), (x * s, 0, z1), 10), 0.018, "gold",
                 sides=5)
            candle(x * s, z1, h)
            octa(0.022, (x * s, 0, z1 - 0.06), "glass", h=0.025, drop=0.07)
        tube(curl((0.13 * s, 0, 1.3), 0.075, -PI / 2, 1.2 * s, 10), 0.009, "gold", sides=3)


# ---------------------------------------------------------------- remodel greenery (docs/remodel_plan.md)

nk.mat_def("kit_leaf_deep", "#1f4a34", 0.85)
nk.mat_def("kit_maple", "#b23a52", 0.8, 0.0, "#b23a52", 0.14)
nk.mat_def("kit_rose_red", "#d8284a", 0.7, 0.0, "#d8284a", 0.2)
nk.mat_def("kit_bark_pale", "#d9d2cc", 0.7)
nk.mat_def("kit_reed", "#6f7d46", 0.85)
nk.mat_def("kit_lily", "#2f6b4a", 0.6)


def bush_round():
    start("bush_round", 21)
    for c, r in (((0, 0, 0.42), 0.5), ((0.42, 0.1, 0.34), 0.36), ((-0.4, -0.08, 0.36), 0.38), ((0.05, 0.38, 0.3), 0.32)):
        blob(c, r, "leaf", scale=(1, 1, 0.85), jitter=0.2, fine=r > 0.45)
        sprinkle(c, r, "kit_leaf_light", int(70 * r), 0.09, scale=(1, 1, 0.85))


def bush_flower():
    start("bush_flower", 22)
    for c, r in (((0, 0, 0.4), 0.48), ((0.4, -0.1, 0.3), 0.34), ((-0.38, 0.12, 0.32), 0.36)):
        blob(c, r, "leaf", scale=(1, 1, 0.82), jitter=0.2, fine=r > 0.45)
        sprinkle(c, r, "kit_leaf_light", int(46 * r), 0.09, scale=(1, 1, 0.82))
        for i in range(int(30 * r)):
            d = rand_unit()
            d.z = abs(d.z) * 0.9 + 0.1
            d.normalize()
            flower(V(c) + V((d.x * r, d.y * r, d.z * r * 0.86)), 0.07,
                   ("blossom_pink", "kit_blossom_pale", "wisteria")[i % 3], normal=d)


def bush_rose():
    start("bush_rose", 23)
    for c, r in (((0, 0, 0.5), 0.5), ((0.36, 0.2, 0.36), 0.34), ((-0.34, -0.16, 0.38), 0.36)):
        blob(c, r, "kit_leaf_deep", scale=(1, 1, 0.95), jitter=0.24, fine=r > 0.45)
        sprinkle(c, r, "leaf", int(46 * r), 0.09, scale=(1, 1, 0.95))
        for i in range(int(22 * r)):
            d = rand_unit()
            d.z = abs(d.z)
            q = V(c) + V((d.x * r, d.y * r, d.z * r)) * 1.02
            octa(0.06, q, "kit_rose_red", h=0.05)
            flower(q, 0.075, "kit_rose_red", normal=d)


def fern():
    start("fern", 24)
    for k in range(11):
        a = k / 11 * TAU + random.uniform(-0.2, 0.2)
        L = random.uniform(0.55, 0.85)
        c, s = math.cos(a), math.sin(a)
        prev = None
        for i in range(6):
            t = i / 5
            p = V((c * L * t, s * L * t, 0.05 + 0.55 * math.sin(t * 2.2) * (1 - 0.35 * t)))
            w = 0.16 * math.sin(PI * (0.15 + 0.8 * t))
            row = (p + V((-s * w, c * w, 0)), p + V((s * w, -c * w, 0)))
            if prev:
                add([prev[0], prev[1], row[1], row[0]], [[0, 1, 2, 3]], "leaf" if k % 2 else "kit_leaf_light")
            prev = row


def grass_tuft():
    start("grass_tuft", 25)
    for k in range(22):
        a = random.uniform(0, TAU)
        d = random.uniform(0, 0.28)
        h = random.uniform(0.25, 0.6)
        x, y = d * math.cos(a), d * math.sin(a)
        lean = V((math.cos(a), math.sin(a), 0)) * random.uniform(0.05, 0.3)
        w = V((-math.sin(a), math.cos(a), 0)) * 0.035
        add([V((x, y, 0)) - w, V((x, y, 0)) + w, V((x, y, h)) + lean], [[0, 1, 2]], "leaf" if k % 3 else "kit_leaf_light")


def flowerbed():
    start("flowerbed", 26)
    for i in range(9):
        x, y = random.uniform(-0.7, 0.7), random.uniform(-0.4, 0.4)
        blob((x, y, 0.1), random.uniform(0.2, 0.3), "leaf", scale=(1.2, 1.2, 0.6), fine=False)
    mats = ("blossom_pink", "kit_blossom_pale", "wisteria", "kit_rose_red", "neon_gold")
    for i in range(70):
        x, y = random.uniform(-0.85, 0.85), random.uniform(-0.5, 0.5)
        z = random.uniform(0.2, 0.36)
        tube([(x, y, 0.05), (x, y, z)], 0.008, "leaf", sides=3)
        flower((x, y, z), random.uniform(0.05, 0.075), mats[(i * 7) % 5 if i % 9 else 4],
               normal=(random.uniform(-.3, .3), random.uniform(-.3, .3), 1))
    for i in range(60):
        card((random.uniform(-0.85, 0.85), random.uniform(-0.5, 0.5), random.uniform(0.1, 0.24)), 0.07, "kit_leaf_light")


def _pot(r=0.3, h=0.42):
    lathe([(r * 0.7, 0), (r * 0.75, 0.04), (r * 0.62, 0.1), (r, h - 0.06), (r * 1.08, h), (r * 0.9, h)], (0, 0, 0),
          "marble", seg=12)
    torus(r * 1.02, 0.02, (0, 0, h - 0.04), "gold", seg=14, sides=4)


def topiary_ball():
    start("topiary_ball", 27)
    _pot()
    trunk([(0, 0, 0.38), (0.02, 0, 0.9), (0, 0, 1.3)], [0.045, 0.04, 0.035], sides=5)
    for z, r in ((1.55, 0.42), (0.86, 0.24)):
        blob((0, 0, z), r, "leaf", jitter=0.07)
        sprinkle((0, 0, z), r, "kit_leaf_light", int(190 * r), 0.06, spread=(0.98, 1.08))
    for i in range(14):
        d = rand_unit()
        flower(V((0, 0, 1.55)) + d * 0.44, 0.045, "kit_blossom_pale", normal=d)


def topiary_cone():
    start("topiary_cone", 28)
    _pot(0.34, 0.46)
    n = 12
    rings = [(0.5, 0.46), (0.55, 0.75), (0.4, 1.4), (0.22, 2.0), (0.0, 2.45)]
    verts = []
    for r, z in rings[:-1]:
        verts += [(r * math.cos(i / n * TAU) * random.uniform(0.96, 1.04), r * math.sin(i / n * TAU) * random.uniform(0.96, 1.04), z)
                  for i in range(n)]
    verts.append((0, 0, rings[-1][1]))
    faces = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(3) for i in range(n)]
    faces += [[3 * n + i, 3 * n + (i + 1) % n, 4 * n] for i in range(n)]
    add(verts, faces, "leaf", False)
    for i in range(150):
        t = random.uniform(0.02, 0.95)
        z = 0.5 + 1.9 * t
        r = 0.56 * (1 - t) ** 0.85 + 0.02
        a = random.uniform(0, TAU)
        card((r * math.cos(a), r * math.sin(a), z), 0.06, "kit_leaf_light", normal=(math.cos(a), math.sin(a), 0.5))
    for i in range(26):  # a spiral of fairy lights
        t = i / 26
        a = t * TAU * 3
        r = 0.6 * (1 - t) ** 0.85 + 0.03
        octa(0.028, (r * math.cos(a), r * math.sin(a), 0.55 + 1.85 * t), "bulb")


def ivy_wall():
    """A 2.4 m wide, 3 m tall drift of ivy to lean on a wall: origin at the foot, grows on the -Y face."""
    start("ivy_wall", 29)
    for i in range(330):
        x = random.gauss(0, 0.62)
        z = random.uniform(0, 3.0)
        if abs(x) > 1.2 or random.random() > 1.05 - (z / 3.0) * 0.55 - abs(x) * 0.18:
            continue
        m = ("leaf", "kit_leaf_light", "kit_leaf_deep")[i % 3]
        card((x, -0.04 - random.uniform(0, 0.07), z), random.uniform(0.09, 0.14), m,
             normal=(random.uniform(-.5, .5), -1, random.uniform(-.2, .6)))
    for k in range(5):
        x = -0.9 + k * 0.45 + random.uniform(-0.1, 0.1)
        tube([(x, -0.02, 0), (x + random.uniform(-.2, .2), -0.03, 1.2), (x + random.uniform(-.3, .3), -0.03, 2.6)], 0.018,
             "wood_dark", sides=3)
    for i in range(16):
        flower((random.gauss(0, 0.5), -0.13, random.uniform(0.5, 2.7)), 0.06, "kit_wisteria_pale" if i % 2 else "blossom_pink",
               normal=(0, -1, 0.3))


def vine_hang():
    """A 2 m curtain of wisteria to hang from eaves, bridges and pergolas: origin at the TOP centre."""
    start("vine_hang", 30)
    for i in range(15):
        x = -0.95 + i * 1.9 / 14 + random.uniform(-0.04, 0.04)
        y = random.uniform(-0.12, 0.12)
        L = random.uniform(0.7, 1.7) * (0.75 + 0.25 * math.sin(i * 1.3))
        tube([(x, y, 0), (x, y, -L * 0.5)], 0.01, "leaf", sides=3)
        raceme(x, y, -L * 0.35, L * 0.65, "kit_wisteria_pale" if i % 3 == 0 else "wisteria")
        for j in range(3):
            card((x + random.uniform(-.08, .08), y, -random.uniform(0.02, L * 0.4)), 0.09, "kit_leaf_light")
    for i in range(30):
        card((random.uniform(-1.0, 1.0), random.uniform(-0.15, 0.15), random.uniform(-0.12, 0.06)), 0.11, "leaf")


def _canopy(clumps, mat, light, cards=60, card=0.16, flat=0.8):
    for i, (c, r) in enumerate(clumps):
        blob(c, r * 0.86, mat, scale=(1, 1, flat), jitter=0.24, fine=i < 4)
        sprinkle(c, r, light, int(cards * r), card, scale=(1, 1, flat))


def tree_oak():
    start("tree_oak", 31)
    trunk([(0, 0, 0), (0.02, 0, 0.4), (-0.08, 0.05, 1.6), (0.06, -0.04, 3.0), (0, 0, 4.2)], [0.62, 0.42, 0.34, 0.3, 0.22], sides=8)
    limbs = [(2.3, 0.3, 5.3), (-2.2, -0.5, 5.2), (0.4, 2.2, 5.5), (-0.5, -2.3, 5.4), (1.4, -1.6, 6.1), (-1.5, 1.5, 6.2)]
    for dx, dy, z in limbs:
        trunk([(0, 0, 3.4), (dx * 0.4, dy * 0.4, z - 1.0), (dx, dy, z)], [0.2, 0.13, 0.05], sides=5)
    clumps = [((0, 0, 7.0), 1.9)] + [((dx * 1.08, dy * 1.08, z + 0.35), 1.45) for dx, dy, z in limbs] + \
             [((2.9, -1.2, 5.0), 0.95), ((-2.8, 1.3, 5.1), 1.0), ((0.9, 3.0, 5.2), 0.9), ((-1.0, -3.0, 5.0), 0.95)]
    _canopy(clumps, "leaf", "kit_leaf_light", cards=30, card=0.2)
    for i in range(26):  # lanterns of fairy light in the crown
        d = rand_unit()
        octa(0.05, V((0, 0, 6.0)) + V((d.x * 3.2, d.y * 3.2, -abs(d.z) * 1.6)), "bulb")


def tree_willow():
    start("tree_willow", 32)
    trunk([(0, 0, 0), (0.05, 0, 0.5), (0.25, 0.1, 1.8), (0.1, 0.0, 3.2), (0, 0, 4.0)], [0.44, 0.3, 0.24, 0.2, 0.14], sides=7)
    clumps = [((0, 0, 4.9), 1.5), ((1.3, 0.3, 4.5), 1.0), ((-1.3, -0.3, 4.5), 1.05), ((0.2, 1.3, 4.5), 1.0), ((-0.2, -1.3, 4.45), 1.0)]
    _canopy(clumps, "leaf", "kit_leaf_light", cards=22, card=0.16, flat=0.7)
    for i in range(46):  # weeping strands
        a = i * 2.399963
        d = 1.1 + 1.7 * math.sqrt((i + 0.5) / 46)
        x, y = d * math.cos(a), d * math.sin(a)
        top = 4.9 - 0.3 * d
        L = random.uniform(2.2, 3.6)
        w = V((-math.sin(a), math.cos(a), 0)) * 0.1
        pts = [V((x * (1 + 0.06 * k), y * (1 + 0.06 * k), top - L * k / 3)) for k in range(4)]
        for k in range(3):
            add([pts[k] - w, pts[k] + w, pts[k + 1] + w * (0.7 if k < 2 else 0.1), pts[k + 1] - w * (0.7 if k < 2 else 0.1)],
                [[0, 1, 2, 3]], "kit_leaf_light" if i % 2 else "leaf")


def tree_birch():
    start("tree_birch", 33)
    trunk([(0, 0, 0), (0.03, 0, 0.3), (0.1, 0.04, 2.2), (-0.04, 0.02, 4.4), (0.05, 0, 6.2)], [0.2, 0.13, 0.11, 0.08, 0.03],
          mat="kit_bark_pale", sides=6)
    for z in (0.7, 1.5, 2.6, 3.5):
        torus(0.115, 0.012, (0.05, 0.02, z), "wood_dark", seg=8, sides=3)
    for k in range(9):
        a = k * 2.4
        z = 3.2 + k * 0.36
        r = 1.5 - k * 0.12
        c = (r * 0.6 * math.cos(a), r * 0.6 * math.sin(a), z)
        trunk([(0, 0, z - 0.5), c], [0.035, 0.012], mat="kit_bark_pale", sides=4)
        blob(c, 0.5, "kit_leaf_light", scale=(1.2, 1.2, 0.6), fine=False)
        sprinkle(c, 0.62, "kit_leaf_light", 20, 0.11, scale=(1.2, 1.2, 0.7))
        sprinkle(c, 0.6, "leaf", 10, 0.11, scale=(1.2, 1.2, 0.7))


def tree_maple():
    start("tree_maple", 34)
    trunk([(0, 0, 0), (0, 0, 0.3), (0.08, -0.03, 1.4), (-0.04, 0.03, 2.4)], [0.3, 0.19, 0.15, 0.12], sides=6)
    limbs = [(1.2, 0.2, 3.2), (-1.2, -0.3, 3.3), (0.2, 1.2, 3.4), (-0.2, -1.2, 3.3)]
    for dx, dy, z in limbs:
        trunk([(0, 0, 2.2), (dx * 0.5, dy * 0.5, z - 0.4), (dx, dy, z)], [0.09, 0.06, 0.03], sides=5)
    clumps = [((0, 0, 4.2), 1.15)] + [((dx * 1.1, dy * 1.1, z + 0.25), 0.9) for dx, dy, z in limbs]
    _canopy(clumps, "kit_maple", "kit_maple", cards=44, card=0.14)
    for c, r in clumps:
        sprinkle(c, r, "blossom_pink", int(14 * r), 0.11, scale=(1, 1, 0.8), spread=(1.0, 1.3))


def reeds():
    start("reeds", 35)
    for k in range(16):
        a, d = random.uniform(0, TAU), random.uniform(0, 0.45)
        x, y = d * math.cos(a), d * math.sin(a)
        h = random.uniform(0.9, 1.7)
        lean = V((random.uniform(-.12, .12), random.uniform(-.12, .12), 0))
        tube([(x, y, -0.2), V((x, y, h)) + lean], 0.012, "kit_reed", sides=3)
        if k % 2 == 0:
            p = V((x, y, h)) + lean
            cyl(0.03, 0.22, p - V((0, 0, 0.26)), "wood_dark", seg=5)
        else:
            w = V((-math.sin(a), math.cos(a), 0)) * 0.03
            add([V((x, y, 0)) - w, V((x, y, 0)) + w, V((x, y, h * 0.8)) + lean * 3], [[0, 1, 2]], "kit_reed")


def lily_pads():
    """Floats: origin at the water surface."""
    start("lily_pads", 36)
    for k in range(7):
        a, d = random.uniform(0, TAU), random.uniform(0.1, 0.9)
        x, y, r = d * math.cos(a), d * math.sin(a), random.uniform(0.16, 0.28)
        n, gap = 10, random.uniform(0, TAU)
        ring = [(x + r * math.cos(gap + 0.3 + i / n * (TAU - 0.6)), y + r * math.sin(gap + 0.3 + i / n * (TAU - 0.6)), 0.012)
                for i in range(n + 1)]
        add([(x, y, 0.012)] + ring, [[0, i + 1, i + 2] for i in range(n)], "kit_lily")
        if k % 3 == 0:
            for j in range(7):
                b = j / 7 * TAU
                add([(x, y, 0.03), (x + 0.1 * math.cos(b - 0.3), y + 0.1 * math.sin(b - 0.3), 0.07),
                     (x + 0.15 * math.cos(b), y + 0.15 * math.sin(b), 0.14),
                     (x + 0.1 * math.cos(b + 0.3), y + 0.1 * math.sin(b + 0.3), 0.07)], [[0, 1, 2, 3]],
                    "kit_blossom_pale" if j % 2 else "blossom_pink")
            octa(0.035, (x, y, 0.09), "neon_gold")


def rock_small():
    start("rock_small", 37)
    blob((0, 0, 0.16), 0.42, "rock", scale=(1.2, 0.9, 0.6), jitter=0.3, fine=False)
    blob((0.38, 0.14, 0.08), 0.22, "rock", scale=(1.1, 1, 0.7), jitter=0.3, fine=False)
    for i in range(8):
        card((random.uniform(-.4, .4), random.uniform(-.3, .3), 0.36), 0.07, "kit_leaf_deep", normal=(0, 0, 1))


def rock_large():
    start("rock_large", 38)
    blob((0, 0, 0.55), 1.05, "rock", scale=(1.25, 0.95, 0.8), jitter=0.28, fine=True)
    blob((0.95, 0.3, 0.3), 0.6, "rock", scale=(1.1, 1, 0.8), jitter=0.3, fine=False)
    blob((-0.8, -0.45, 0.25), 0.5, "rock", scale=(1.2, 1, 0.7), jitter=0.3, fine=False)
    for i in range(30):
        a = random.uniform(0, TAU)
        card((0.9 * math.cos(a), 0.7 * math.sin(a), random.uniform(0.9, 1.3)), 0.09, "kit_leaf_deep",
             normal=(math.cos(a) * .4, math.sin(a) * .4, 1))


def rose_arch():
    """A garden arch to walk through (2.2 m clear, along local X), smothered in roses."""
    start("rose_arch", 39)
    for y in (-0.3, 0.3):
        pts = [(-1.2, y, 0)] + [(1.2 * math.cos(PI - PI * i / 12), y, 1.75 + 1.05 * math.sin(PI * i / 12)) for i in range(13)] + [(1.2, y, 0)]
        tube(pts, 0.03, "iron", sides=4)
    for i in range(13):
        a = PI - PI * i / 12
        x, z = 1.2 * math.cos(a), 1.75 + 1.05 * math.sin(a)
        tube([(x, -0.3, z), (x, 0.3, z)], 0.015, "iron", sides=3)
    for s in (-1, 1):
        for z in (0.4, 0.9, 1.4):
            tube([(s * 1.2, -0.3, z), (s * 1.2, 0.3, z)], 0.015, "iron", sides=3)
    for i in range(210):
        t = random.uniform(0, 1)
        if t < 0.3:
            x, z = -1.2, 1.75 * t / 0.3
        elif t > 0.7:
            x, z = 1.2, 1.75 * (1 - t) / 0.3
        else:
            a = PI - PI * (t - 0.3) / 0.4
            x, z = 1.2 * math.cos(a), 1.75 + 1.05 * math.sin(a)
        p = (x + random.uniform(-.12, .12), random.uniform(-0.36, 0.36), z + random.uniform(-.1, .12))
        if i % 4 == 0:
            flower(p, 0.07, ("kit_rose_red", "blossom_pink", "kit_blossom_pale")[i % 3], normal=rand_unit())
        else:
            card(p, 0.1, "leaf" if i % 2 else "kit_leaf_light")
    for s in (-1, 1):
        box((0.34, 0.8, 0.1), (s * 1.2, 0, 0), "marble", bevel=0.02)


BUILDERS = {
    "lamp": lamp, "lamp_double": lamp_double, "banner": banner, "bench": bench, "planter": planter,
    "tree_blossom": tree_blossom, "tree_wisteria": tree_wisteria, "tree_pine": tree_pine, "hedge": hedge,
    "cafe_table": cafe_table, "cafe_chair": cafe_chair, "fence": fence, "rope_post": rope_post, "bin": bin_prop,
    "barrel": barrel, "crate": crate, "balloon_cluster": balloon_cluster, "bunting": bunting,
    "lantern_string": lantern_string, "market_stall": market_stall, "food_cart": food_cart, "signpost": signpost,
    "flower_urn": flower_urn, "candelabra": candelabra,
    "bush_round": bush_round, "bush_flower": bush_flower, "bush_rose": bush_rose, "fern": fern,
    "grass_tuft": grass_tuft, "flowerbed": flowerbed, "topiary_ball": topiary_ball, "topiary_cone": topiary_cone,
    "ivy_wall": ivy_wall, "vine_hang": vine_hang, "tree_oak": tree_oak, "tree_willow": tree_willow,
    "tree_birch": tree_birch, "tree_maple": tree_maple, "reeds": reeds, "lily_pads": lily_pads,
    "rock_small": rock_small, "rock_large": rock_large, "rose_arch": rose_arch,
}


# ---------------------------------------------------------------- preview

def preview(tris):
    """blender/previews/kit_sheet.png (one cell per prop) and kit_lineup.png (relative scale)."""
    import bpy
    import numpy as np

    sc = bpy.context.scene
    os.makedirs(nk.PREVIEW_DIR, exist_ok=True)
    roots = {n: bpy.data.objects[n] for n in nk.KIT_PROPS}

    def meshes(n):
        return list(roots[n].children)

    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.11, 0.08, 0.24, 1)
    bg.inputs["Strength"].default_value = 1.5

    def sun(energy, color, rx, rz):
        o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        o.data.energy, o.data.color = energy, color
        o.rotation_euler = (math.radians(rx), 0, math.radians(rz))
        sc.collection.objects.link(o)

    sun(3.0, (1.0, 0.8, 0.7), 52, 32)
    sun(1.6, (0.7, 0.55, 1.0), 60, -62)
    sun(1.8, (1.0, 0.5, 0.8), 55, 160)

    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-60, -40, -0.002), (60, -40, -0.002), (60, 60, -0.002), (-60, 60, -0.002)], [], [[0, 1, 2, 3]])
    me.materials.append(nk._material(nk.mat_def("kit_preview_floor", "#4a3d5c", 0.45)))
    sc.collection.objects.link(bpy.data.objects.new("floor", me))

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.35

    def look(pos, target):
        cam.location = pos
        cam.rotation_euler = (V(target) - V(pos)).to_track_quat("-Z", "Y").to_euler()

    cell, cols = 420, 6
    rows = math.ceil(len(nk.KIT_PROPS) / cols)
    sheet = np.zeros((rows * cell, cols * cell, 4), dtype=np.float32)
    sheet[..., 3] = 1
    sc.render.resolution_x = sc.render.resolution_y = cell
    cam.data.lens = 70
    tmp = os.path.join(nk.PREVIEW_DIR, "_kit_cell.png")
    for idx, name in enumerate(nk.KIT_PROPS):
        for n in nk.KIT_PROPS:
            for o in meshes(n):
                o.hide_render = n != name
        pts = [o.matrix_local @ v.co for o in meshes(name) for v in o.data.vertices]
        lo = V([min(p[i] for p in pts) for i in range(3)])
        hi = V([max(p[i] for p in pts) for i in range(3)])
        c = (lo + hi) / 2
        direction = V((0.38, -1, 0.3)).normalized()
        quat = (-direction).to_track_quat("-Z", "Y").to_matrix().inverted()
        half = math.tan(cam.data.angle / 2) * 0.9
        dist = 0.0
        for p in pts:
            q = quat @ (p - c)
            dist = max(dist, q.z + max(abs(q.x), abs(q.y)) / half)
        look(c + direction * dist, c)
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(tmp)
        buf = np.empty(cell * cell * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        r, k = rows - 1 - idx // cols, idx % cols
        sheet[r * cell:(r + 1) * cell, k * cell:(k + 1) * cell] = buf.reshape(cell, cell, 4)
        bpy.data.images.remove(img)
    os.remove(tmp)
    out = bpy.data.images.new("sheet", cols * cell, rows * cell, alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = os.path.join(nk.PREVIEW_DIR, "kit_sheet.png")
    out.file_format = "PNG"
    out.save()
    print("NK preview", out.filepath_raw, "order:", " ".join(nk.KIT_PROPS))

    # lineup at true relative scale, tall things at the back
    for n in nk.KIT_PROPS:
        for o in meshes(n):
            o.hide_render = False
    layout = [
        (["tree_pine", "tree_blossom", "market_stall", "tree_wisteria", "food_cart", "signpost"], 6.5,
         [-12.5, -8, -3, 2.5, 7.8, 11.5]),
        (["lamp", "bunting", "lamp_double", "balloon_cluster", "lantern_string", "banner"], 2.2,
         [-10.5, -7.2, -3.6, 0.0, 4.4, 8.4]),
        (["hedge", "planter", "flower_urn", "bench", "candelabra", "fence", "rope_post"], -1.4,
         [-8.6, -6.2, -4.4, -2.3, -0.1, 2.3, 5.0]),
        (["barrel", "crate", "cafe_chair", "cafe_table", "bin"], -3.8, [-5.2, -3.4, -1.4, 0.0, 2.0]),
    ]
    for names, y, xs in layout:
        for n, x in zip(names, xs):
            roots[n].location = (x, y, 0)
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    cam.data.lens = 40
    look((0, -23.5, 8.5), (0, 0.5, 1.4))
    sc.render.filepath = os.path.join(nk.PREVIEW_DIR, "kit_lineup.png")
    bpy.ops.render.render(write_still=True)
    print("NK preview", sc.render.filepath)


def main():
    assert list(BUILDERS) and set(BUILDERS) == set(nk.KIT_PROPS), "kit names out of step with nk.KIT_PROPS"
    for name in nk.KIT_PROPS:
        BUILDERS[name]()
    tris, mats = {}, {}
    for (gid, mat, _chunk), b in nk._buckets.items():
        tris[gid] = tris.get(gid, 0) + sum(len(f) - 2 for f in b["f"])
        mats[gid] = mats.get(gid, 0) + 1
    for name in nk.KIT_PROPS:
        print(f"KIT {name:16s} {tris[name]:5d} tris  {mats[name]} materials")
    nk.export("kit", kit=True)
    over = {n: t for n, t in tris.items() if t >= 2500}
    assert not over, f"over budget: {over}"
    if "--no-preview" not in sys.argv:
        preview(tris)


main()
