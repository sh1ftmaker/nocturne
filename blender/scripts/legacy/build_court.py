"""The Gilded Court: white marble and gold forecourt below Castle Encore.

Also holds the small sculpting helpers that build_revue.py reuses (it imports this module).
Run: Blender -b --factory-startup --python-exit-code 1 -P build_court.py [-- --no-preview]
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402

PI, TAU = math.pi, math.tau
rng = random.Random(7)


def V(x, y, z=0.0):
    return Vector((x, y, z))


def face_vec(yaw):
    return Vector((math.sin(yaw), -math.cos(yaw), 0))


def right_vec(yaw):
    """The direction to the right of a viewer standing in front of something facing `yaw`."""
    return Vector((math.cos(yaw), math.sin(yaw), 0))


def frame(pos, yaw=0.0):
    """Local frame: -Y is the front, +X is the viewer's right."""
    return Matrix.Translation(Vector(pos)) @ Matrix.Rotation(yaw, 4, "Z")


I4 = Matrix.Identity(4)

# ------------------------------------------------------------------ sculpting helpers

_PHI = (1 + 5 ** 0.5) / 2
_IV = [Vector(v).normalized() for v in
       [(-1, _PHI, 0), (1, _PHI, 0), (-1, -_PHI, 0), (1, -_PHI, 0), (0, -1, _PHI), (0, 1, _PHI),
        (0, -1, -_PHI), (0, 1, -_PHI), (_PHI, 0, -1), (_PHI, 0, 1), (-_PHI, 0, -1), (-_PHI, 0, 1)]]
_IF = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2],
       [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5],
       [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
_OV = [Vector(v) for v in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]]
_OF = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]


def ico(pos, r, mat, group=None, smooth=True, scale=(1, 1, 1)):
    """20-triangle ball (bulbs, gems, fruit)."""
    p = Vector(pos)
    nk.add([p + Vector((v.x * r * scale[0], v.y * r * scale[1], v.z * r * scale[2])) for v in _IV],
           _IF, mat, group, smooth)


def octa(pos, r, mat, group=None, sz=1.0):
    p = Vector(pos)
    nk.add([p + Vector((v.x * r, v.y * r, v.z * r * sz)) for v in _OV], _OF, mat, group, False)


def lights_on(points, spacing=0.38, r=0.065, mat="bulb", group=None):
    """Cheap bulb string along a polyline."""
    P = [Vector(p) for p in points]
    carry = 0.0
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        s = carry
        while s < L - 1e-6:
            ico(a.lerp(b, s / L), r, mat, group)
            s += spacing
        carry = s - L


def catenary(a, b, drop, n=14):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Vector((0, 0, drop * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def garland(a, b, drop, mats=("leaf", "blossom_pink", "blossom_pink"), per_m=7, spread=0.16, r=0.13):
    pts = catenary(a, b, drop, 10)
    for p, q in zip(pts, pts[1:]):
        for _ in range(max(1, int((q - p).length * per_m))):
            c = p.lerp(q, rng.random()) + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1),
                                                   rng.uniform(-1, 1))) * spread
            octa(c, r * rng.uniform(0.7, 1.25), rng.choice(mats))


def bush(pos, r, n=30, mats=("leaf", "blossom_pink"), size=0.16):
    p = Vector(pos)
    for _ in range(n):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        octa(p + Vector((d.x * r, d.y * r, abs(d.z) * r * 0.8)), size * rng.uniform(0.7, 1.3), rng.choice(mats))


def loft(pts, radii, mat, sides=8, M=I4, group=None, side=(0, 1, 0), caps=True, smooth=True):
    """Tube with a different elliptical section (r_side, r_other) at every point."""
    P = [Vector(p) for p in pts]
    n = len(P)
    S = Vector(side)
    verts = []
    for i in range(n):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        u = S - t * S.dot(t)
        if u.length < 1e-3:
            u = Vector((1, 0, 0)) - t * t.x
        u.normalize()
        v = t.cross(u)
        rr = radii[i]
        ru, rv = (rr, rr) if isinstance(rr, (int, float)) else rr
        verts += [M @ (P[i] + u * (ru * math.cos(j / sides * TAU)) + v * (rv * math.sin(j / sides * TAU)))
                  for j in range(sides)]
    faces = []
    for i in range(n - 1):
        faces += [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides,
                   (i + 1) * sides + j] for j in range(sides)]
    nk.add(verts, faces, mat, group, smooth)
    if caps:
        nk.add(verts[:sides], [list(range(sides - 1, -1, -1))], mat, group, False)
        nk.add(verts[-sides:], [list(range(sides))], mat, group, False)


def sheet(fn, nu, nv, mat, M=I4, group=None, smooth=True):
    """Parametric surface fn(u, v) -> (x, y, z), u and v in 0..1."""
    verts = [M @ Vector(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    w = nu + 1
    faces = [[j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i]
             for j in range(nv) for i in range(nu)]
    nk.add(verts, faces, mat, group, smooth)


def curtain(x0, x1, y, z0, z1, mat, folds, amp=0.18, M=I4, group=None, nv=1, trim="gold"):
    """Pleated drape in the local XZ plane."""
    def fn(u, v):
        return (x0 + (x1 - x0) * u, y + amp * math.sin(u * folds * TAU), z0 + (z1 - z0) * v)
    sheet(fn, max(4, int(folds * 6)), nv, mat, M, group)
    if trim:
        nk.tube([M @ Vector(fn(i / (folds * 6), 0.03)) for i in range(int(folds * 6) + 1)], 0.045, trim,
                sides=4, group=group)


def swag(x0, x1, y, z, drop, mat, M=I4, group=None, depth=0.25, trim="gold", band=0.35):
    """A hanging scoop of cloth between two points, with horizontal folds and gold fringe."""
    def fn(u, v):
        s = 4 * u * (1 - u)
        zz = z - v * (band + drop * s)
        yy = y - depth * s * math.sin(v * PI) - 0.07 * math.sin(v * 4 * TAU) * s
        return (x0 + (x1 - x0) * u, yy, zz)
    sheet(fn, 14, 12, mat, M, group)
    if trim:
        edge = [M @ Vector(fn(i / 14, 1.0)) for i in range(15)]
        nk.tube(edge, 0.05, trim, sides=4, group=group)
        for p in edge[1:-1]:
            nk.cyl(0.045, 0.22, p - Vector((0, 0, 0.22)), trim, seg=5, r2=0.015, caps=False, group=group)


def arch_band(hs, spring, rise, thick, depth, mat, M=I4, seg=16, group=None):
    """Elliptical arch ring in the local XZ plane (no pillars)."""
    verts = []
    for y in (-depth / 2, depth / 2):
        for a_, b_ in ((hs, rise), (hs + thick, rise + thick)):
            verts += [M @ Vector((a_ * math.cos(PI * i / seg), y, spring + b_ * math.sin(PI * i / seg)))
                      for i in range(seg + 1)]
    n = seg + 1
    faces = []
    for i in range(seg):
        f0, f1, b0, b1 = 0, n, 2 * n, 3 * n
        faces += [[f0 + i, f1 + i, f1 + i + 1, f0 + i + 1], [b0 + i, b0 + i + 1, b1 + i + 1, b1 + i],
                  [f1 + i, b1 + i, b1 + i + 1, f1 + i + 1], [f0 + i, f0 + i + 1, b0 + i + 1, b0 + i]]
    nk.add(verts, faces, mat, group, False)


def slab(poly, y0, y1, mat, M=I4, group=None):
    """Prism from an outline [(x, z)] in the local XZ plane (counter-clockwise seen from the front)."""
    n = len(poly)
    verts = [M @ Vector((x, y0, z)) for x, z in poly] + [M @ Vector((x, y1, z)) for x, z in poly]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    faces += [[(i + 1) % n, i, n + i, n + (i + 1) % n] for i in range(n)]
    nk.add(verts, faces, mat, group, False)


def arched_panel(w, h, mat, M=I4, y=0.0, z0=0.0, seg=10, group=None):
    pts = [(-w / 2, z0), (w / 2, z0)]
    pts += [(w / 2 * math.cos(PI * i / seg), z0 + h + w / 2 * math.sin(PI * i / seg)) for i in range(seg + 1)]
    nk.add([M @ Vector((x, y, z)) for x, z in pts], [list(range(len(pts)))], mat, group, False)


def star(cx, cz, r, mat, M=I4, y=0.0, points=5, inner=0.42, th=0.06, group=None):
    poly = []
    for i in range(points * 2):
        a = PI / 2 + i * PI / points
        rr = r if i % 2 == 0 else r * inner
        poly.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    slab(poly, y - th, y, mat, M, group)


def heart(cx, cz, r, M=I4, y=0.0, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n * TAU
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append(M @ Vector((cx + x * r / 16, y, cz + z * r / 16)))
    return pts


def crown(cx, cz, w, M=I4, y=0.0, mat="gold", gem="window_violet", group=None):
    h = w * 0.62
    poly = [(-0.5, 0), (0.5, 0), (0.62, 0.9), (0.3, 0.45), (0.0, 1.05), (-0.3, 0.45), (-0.62, 0.9)]
    slab([(cx + x * w, cz + z * h) for x, z in poly], y - 0.08, y, mat, M, group)
    for x, z in ((0.62, 0.98), (0.0, 1.14), (-0.62, 0.98)):
        ico(M @ Vector((cx + x * w, y - 0.06, cz + z * h)), w * 0.08, mat, group)
    ico(M @ Vector((cx, y - 0.1, cz + h * 0.2)), w * 0.09, gem, group)


def phoenix(cx, cz, s, M=I4, y=0.0, mat="gold"):
    half = [(0.0, -0.5), (0.1, -0.2), (0.36, -0.34), (0.26, -0.1), (0.62, -0.08), (0.42, 0.06),
            (0.8, 0.26), (0.52, 0.22), (0.86, 0.62), (0.46, 0.42), (0.58, 0.8), (0.3, 0.44), (0.1, 0.24),
            (0.1, 0.46), (0.17, 0.56), (0.07, 0.66)]
    poly = half + [(0.0, 0.64)] + [(-x, z) for x, z in reversed(half[1:])]
    slab([(cx + x * s, cz + z * s) for x, z in poly], y - 0.05, y, mat, M)


def column(x, y, h, r=0.34, mat="marble", z=0.0):
    nk.box((r * 2.7, r * 2.7, 0.3), (x, y, z), mat, bevel=0.05)
    nk.lathe([(r * 1.2, 0.3), (r * 1.32, 0.42), (r, 0.55)], (x, y, z), "gold", seg=10)
    nk.lathe([(r, 0.55), (r * 1.03, h * 0.35), (r * 0.82, h - 0.62)], (x, y, z), mat, seg=10)
    nk.lathe([(r * 0.82, h - 0.62), (r, h - 0.55), (r * 0.84, h - 0.47), (r * 1.05, h - 0.35),
              (r * 1.42, h - 0.14)], (x, y, z), "gold", seg=10)
    nk.box((r * 2.9, r * 2.9, 0.16), (x, y, z + h - 0.15), mat)


def balustrade(a, b, z=0.0, spacing=0.52, mat="marble", cap="gold", post=4.0):
    a, b = V(a[0], a[1], z), V(b[0], b[1], z)
    d = b - a
    L = d.length
    yaw = math.atan2(d.y, d.x)
    mid = (a + b) / 2
    nk.box((L, 0.28, 0.14), mid, mat, yaw=yaw)
    nk.box((L, 0.3, 0.14), mid + V(0, 0, 0.82), mat, yaw=yaw)
    nk.box((L, 0.1, 0.05), mid + V(0, 0, 0.96), cap, yaw=yaw)
    n = int(L / spacing)
    for i in range(n):
        p = a + d * ((i + 0.5) / n)
        nk.lathe([(0.05, 0.14), (0.11, 0.3), (0.045, 0.58), (0.075, 0.82)], p, mat, seg=6)
    m = max(1, round(L / post))
    for i in range(m + 1):
        p = a + d * (i / m)
        nk.box((0.36, 0.36, 1.05), p, mat, yaw=yaw, bevel=0.04)
        ico(p + V(0, 0, 1.2), 0.15, cap)


# ------------------------------------------------------------------ park furniture

def pcircle(name, x, y, r, yaw=0.0, scale=1.0, z=0.0, **kw):
    nk.prop(name, (x, y, z), yaw, scale, **kw)
    nk.collider_circle(x, y, r)


def tree(x, y, name="tree_blossom", scale=1.0, r=0.5):
    nk.prop(name, (x, y, 0), rng.uniform(0, TAU), scale)
    nk.collider_circle(x, y, r * scale)


def urn_tree(x, y, scale=1.0, mats=("leaf", "blossom_pink", "blossom_pink")):
    """A marble urn spilling blossom (modelled, so it reads even without the kit)."""
    nk.lathe([(0.38, 0), (0.42, 0.12), (0.2, 0.28), (0.26, 0.42), (0.55, 0.85), (0.62, 0.95), (0.5, 0.98)],
             (x, y, 0), "marble", seg=10)
    nk.torus(0.6, 0.04, (x, y, 0.95), "gold", seg=12, sides=4)
    bush((x, y, 1.05), 0.55 * scale, n=int(36 * scale), mats=mats)
    nk.collider_circle(x, y, 0.65)


def gilt_chair(M, cushion="velvet_red"):
    """Gilded court chair, front toward local -Y."""
    for sx in (-0.23, 0.23):
        for sy in (-0.2, 0.2):
            loft([(sx * 1.1, sy * 1.1, 0), (sx * 0.9, sy * 0.9, 0.22), (sx, sy, 0.42)], [0.025, 0.04, 0.045],
                 "gold", sides=4, M=M, caps=False)
    nk.box((0.56, 0.52, 0.09), M @ V(0, 0, 0.4), "gold", yaw=M.to_euler().z, bevel=0.02)
    nk.box((0.48, 0.44, 0.07), M @ V(0, -0.01, 0.48), cushion, yaw=M.to_euler().z, bevel=0.03)
    back = [(-0.22, 0.5), (0.22, 0.5), (0.25, 0.92), (0.14, 1.1), (0, 1.16), (-0.14, 1.1), (-0.25, 0.92)]
    slab(back, 0.19, 0.27, cushion, M)
    nk.tube([M @ V(x, 0.23, z) for x, z in back], 0.035, "gold", sides=4, closed=True)
    ico(M @ V(0, 0.23, 1.22), 0.055, "gold")


def lectern(zone, x, y, yaw):
    """Passport stamp podium."""
    M = frame((x, y, 0), yaw)
    nk.cyl(0.34, 0.1, (x, y, 0), "marble_dark", seg=12)
    nk.lathe([(0.26, 0.1), (0.1, 0.22), (0.07, 0.6), (0.12, 0.7), (0.07, 0.8), (0.09, 1.0), (0.2, 1.06)],
             (x, y, 0), "gold", seg=10)
    nk.box((0.66, 0.5, 0.07), M @ V(0, 0, 1.08), "gold", yaw=yaw, rot=(0.42, 0, 0))
    for s in (-1, 1):
        nk.box((0.26, 0.36, 0.025), M @ V(s * 0.14, -0.015, 1.162), "cloth_white", yaw=yaw, rot=(0.42, -s * 0.07, 0))
    star(0, 1.48, 0.13, "neon_gold", M)
    nk.torus(0.2, 0.012, M @ V(0, -0.03, 1.48), "gold", seg=20, sides=4, rot=(PI / 2, 0, 0), yaw=yaw)
    nk.collider_circle(x, y, 0.38)
    nk.mark("STAMP", zone, (x, y, 0), yaw)


def goods(kind, M, w):
    """Little display objects standing on a ledge at local z=0, spread across width w."""
    n = max(3, int(w / 0.34))
    for i in range(n):
        x = -w / 2 + w * (i + 0.5) / n
        p = M @ V(x, 0, 0)
        if kind == "tarts":
            nk.cyl(0.13, 0.07, p, "gold", seg=8)
            ico(p + V(0, 0, 0.12), 0.07, "candy_red")
        elif kind == "macarons":
            for j, m in enumerate(("velvet_pink", "candy_white", "velvet_pink", "candy_mint")):
                nk.cyl(0.11 - j * 0.015, 0.06, p + V(0, 0, j * 0.085), m, seg=8)
        elif kind == "cups":
            nk.cyl(0.07, 0.19, p, "glass", seg=8, r2=0.095)
            nk.cyl(0.09, 0.02, p + V(0, 0, 0.19), "gold", seg=8)
        elif kind == "bottles":
            nk.lathe([(0.09, 0), (0.12, 0.1), (0.03, 0.22), (0.03, 0.3)], p, "glass" if i % 2 else "window_violet", seg=8)
            ico(p + V(0, 0, 0.34), 0.055, "gold")
        elif kind == "quills":
            nk.cyl(0.07, 0.1, p, "marble_dark", seg=8)
            loft([(0, 0, 0.08), (0.03, 0, 0.3), (0.1, 0, 0.5)], [(0.006, 0.006), (0.012, 0.06), (0.004, 0.008)],
                 "cloth_white" if i % 2 else "velvet_red", sides=5, M=frame(p), caps=False)
        elif kind == "armour":
            nk.lathe([(0.05, 0), (0.03, 0.22), (0.13, 0.3), (0.1, 0.44), (0.16, 0.6), (0.07, 0.66)], p, "chrome", seg=8)
            ico(p + V(0, 0, 0.78), 0.09, "chrome")
            nk.cyl(0.02, 0.18, p + V(0, 0, 0.84), "velvet_red", seg=5, r2=0.0)
        elif kind == "wigs":
            nk.cyl(0.05, 0.2, p, "wood_dark", seg=6)
            ico(p + V(0, 0, 0.32), 0.1, "cloth_white")
            for k in range(7):
                a = k / 7 * PI * 2
                ico(p + V(0.11 * math.cos(a), 0.09 * math.sin(a) + 0.02, 0.34 - 0.13 * (k % 2)), 0.07,
                    ("velvet_pink", "gold", "wisteria")[i % 3])
        elif kind == "peel":
            for k, d in enumerate(((0, 0, 0.08), (0.09, 0.03, 0.08), (-0.08, -0.02, 0.08), (0.01, 0.0, 0.2))):
                ico(p + Vector(d), 0.085, "neon_gold" if k == 3 else "candy_red")


def stall(kind_id, name, x, y, yaw, goods_kind, c1="velvet_red", c2="cloth_white", style="gold", sub=""):
    """Gazebo kiosk. The customer stands in front, along `yaw`."""
    M = frame((x, y, 0), yaw)
    nk.cyl(1.7, 0.16, (x, y, 0), "marble", seg=16)
    nk.cyl(1.25, 0.9, (x, y, 0.16), "marble", seg=16)
    nk.cyl(1.4, 0.1, (x, y, 1.06), "gold", seg=16)
    nk.torus(1.27, 0.035, (x, y, 0.32), "gold", seg=24, sides=4)
    for i in range(16):
        a = i / 16 * TAU
        star(0, 0, 0.1, "gold", frame((x + 1.27 * math.cos(a), y + 1.27 * math.sin(a), 0.68), a + PI / 2), points=4)
    for i in range(6):
        a = i / 6 * TAU + yaw
        px, py = x + 1.42 * math.cos(a), y + 1.42 * math.sin(a)
        nk.cyl(0.055, 2.15, (px, py, 1.1), "gold", seg=8)
        ico((px, py, 3.3), 0.09, "bulb")

    def roof(u, v):
        a = u * TAU
        r = 1.9 * (1 - v) ** 0.72 + 0.1
        return (x + r * math.cos(a), y + r * math.sin(a), 3.32 + 1.35 * v ** 1.15)
    for k in range(12):
        sheet(lambda u, v, k=k: roof((k + u) / 12, v), 2, 5, c1 if k % 2 else c2)
    for k in range(24):
        a0, a1 = k / 24 * TAU, (k + 1) / 24 * TAU
        am = (a0 + a1) / 2
        nk.add([V(x + 2.0 * math.cos(a0), y + 2.0 * math.sin(a0), 3.34),
                V(x + 2.0 * math.cos(am), y + 2.0 * math.sin(am), 2.98),
                V(x + 2.0 * math.cos(a1), y + 2.0 * math.sin(a1), 3.34)], [[0, 1, 2]], c2 if k % 2 else c1)
    nk.torus(2.0, 0.05, (x, y, 3.34), "gold", seg=24, sides=4)
    lights_on([V(x + 2.04 * math.cos(i / 24 * TAU), y + 2.04 * math.sin(i / 24 * TAU), 3.32) for i in range(25)],
              spacing=0.42, r=0.055)
    nk.lathe([(0.16, 0), (0.07, 0.12), (0.18, 0.28), (0.05, 0.44), (0.02, 0.7)], (x, y, 4.66), "gold", seg=8)
    # goods on the counter, lamp inside
    for k in (-2, -1, 0, 1, 2):
        a = yaw + k * 0.5
        d = face_vec(a)
        goods(goods_kind, frame(V(x, y, 1.16) + d * 1.08, a), 0.55)
    ico((x, y, 2.9), 0.22, "window_warm")
    nk.cyl(0.35, 0.8, (x, y, 1.16), "gold", seg=8, r2=0.12)
    # sign board hung in front of the canopy
    nk.box((2.7, 0.08, 0.62), M @ V(0, -1.95, 2.42), "marble_dark", yaw=yaw)
    nk.tube([M @ V(a, -2.0, b) for a, b in ((-1.38, 2.4), (1.38, 2.4), (1.38, 3.06), (-1.38, 3.06))], 0.04,
            "gold", sides=4, closed=True)
    nk.sign(name, M @ V(0, -2.02, 2.73), yaw, 2.5, 0.56, style=style, sub=sub)
    nk.collider_circle(x, y, 1.75)
    nk.mark("STALL", kind_id, V(x, y, 0) + face_vec(yaw) * 2.45, yaw, name=name)
    nk.emitter("steam", V(x, y, 1.5) + face_vec(yaw) * 0.8)


def shop(kind_id, name, x, y, yaw, goods_kind, wall="marble", accent="velvet_red", style="gold", sub="",
         w=8.4, d=4.0):
    """Ornate shopfront with display bays. (x, y) is the middle of the block, front along `yaw`."""
    M = frame((x, y, 0), yaw)
    f = -d / 2
    nk.box((w, d, 5.0), (x, y, 0), wall, yaw=yaw)
    nk.box((w + 0.35, d + 0.35, 0.4), (x, y, 0), "marble_dark", yaw=yaw)
    nk.box((w + 0.4, d + 0.4, 0.22), (x, y, 5.0), "gold", yaw=yaw)
    nk.box((w + 0.1, d + 0.1, 0.55), (x, y, 5.22), wall, yaw=yaw)
    nk.box((w + 0.55, d + 0.55, 0.14), (x, y, 5.77), "gold", yaw=yaw)
    for px in (-w / 2 + 0.22, -1.02, 1.02, w / 2 - 0.22):
        p = M @ V(px, f - 0.08, 0)
        column(p.x, p.y, 4.1, r=0.15, mat="marble")
    # door
    nk.box((1.5, 0.1, 2.5), M @ V(0, f - 0.03, 0.2), "wood_dark", yaw=yaw)
    arched_panel(1.5, 0.0, "window_warm", M, y=f - 0.09, z0=2.7)
    arch_band(0.75, 2.7, 0.75, 0.12, 0.2, "gold", M @ Matrix.Translation(V(0, f - 0.08, 0)), seg=10)
    for s in (-1, 1):
        ico(M @ V(s * 0.12, f - 0.12, 1.35), 0.06, "gold")
        # display bay
        cx = s * (w / 4 + 0.35)
        bw = w / 2 - 1.8
        Mb = M @ Matrix.Translation(V(cx, f, 0))
        arched_panel(bw, 3.05 - bw / 2 - 0.95, "window_warm", Mb, y=-0.02, z0=0.95)
        arch_band(bw / 2, 3.05 - bw / 2, bw / 2, 0.12, 0.2, "gold", Mb @ Matrix.Translation(V(0, -0.05, 0)), seg=10)
        nk.box((bw + 0.35, 0.55, 0.14), Mb @ V(0, -0.22, 0.82), "marble", yaw=yaw)
        nk.box((bw + 0.2, 0.2, 0.3), Mb @ V(0, -0.1, 0.45), accent, yaw=yaw)
        goods(goods_kind, Mb @ Matrix.Translation(V(0, -0.26, 0.96)), bw)
        for t in (-1, 1):
            nk.box((0.06, 0.08, 2.1), Mb @ V(t * bw / 2, -0.05, 0.95), "gold", yaw=yaw)

        # scalloped awning over the bay
        def aw(u, v, Mb=Mb, bw=bw):
            return (-bw / 2 - 0.25 + (bw + 0.5) * u, -0.05 - 0.95 * v, 3.75 - 0.5 * v ** 1.6)
        for k in range(8):
            sheet(lambda u, v, k=k, aw=aw: aw((k + u) / 8, v), 1, 3, accent if k % 2 else "cloth_white", Mb)
            a, b = Vector(aw(k / 8, 1)), Vector(aw((k + 1) / 8, 1))
            nk.add([Mb @ a, Mb @ ((a + b) / 2 - V(0, 0, 0.26)), Mb @ b], [[0, 1, 2]], accent if k % 2 else "cloth_white")
        # upper window
        arched_panel(1.1, 0.0, "window_violet", Mb, y=-0.04, z0=4.2)
        arch_band(0.55, 4.2, 0.55, 0.08, 0.14, "gold", Mb @ Matrix.Translation(V(0, -0.05, 0)), seg=8)
    # side and rear windows, so the block reads from every side
    for lx, ly_, a_, count in ((w / 2 + 0.02, 0.0, PI / 2, 1), (-w / 2 - 0.02, 0.0, -PI / 2, 1), (0.0, d / 2 + 0.02, PI, 3)):
        for k in range(count):
            Ms = M @ Matrix.Translation(V(lx + (k - (count - 1) / 2) * 2.5, ly_, 0)) @ Matrix.Rotation(a_, 4, "Z")
            arched_panel(1.1, 1.5, "window_warm", Ms, z0=1.4)
            arch_band(0.55, 2.9, 0.55, 0.12, 0.14, "gold", Ms, seg=8)
            nk.box((1.45, 0.18, 0.12), Ms @ V(0, -0.02, 1.28), "gold", yaw=yaw + a_)
            nk.box((0.06, 0.06, 1.5), Ms @ V(0, -0.02, 1.4), "gold", yaw=yaw + a_)
    # sign board
    nk.box((4.6, 0.14, 0.95), M @ V(0, f - 0.28, 4.12), accent, yaw=yaw)
    nk.tube([M @ V(a, f - 0.37, b) for a, b in ((-2.32, 4.1), (2.32, 4.1), (2.32, 5.08), (-2.32, 5.08))], 0.055,
            "gold", sides=4, closed=True)
    nk.sign(name, M @ V(0, f - 0.38, 4.59), yaw, 4.4, 0.85, style=style, sub=sub)
    lights_on([M @ V(-2.3, f - 0.4, 5.2), M @ V(2.3, f - 0.4, 5.2)], spacing=0.35)
    # roof: little gilded mansard and crest
    def mansard(u, v):
        k = 1 - 0.55 * v ** 1.6
        corners = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
        i = min(3, int(u * 4))
        t = u * 4 - i
        ax, ay = corners[i]
        bx, by = corners[i + 1]
        return ((ax + (bx - ax) * t) * w / 2 * (0.97 - 0.2 * v), (ay + (by - ay) * t) * d / 2 * 0.97 * k, 5.91 + 1.7 * v)
    sheet(mansard, 4, 5, "roof_blue", M, smooth=False)
    nk.box((w * 0.54, d * 0.44, 0.14), M @ V(0, 0, 7.6), "gold", yaw=yaw)
    crown(0, 5.95, 1.5, M, y=f - 0.2)
    for s in (-1, 1):
        for p in (M @ V(s * (w / 2), f, 5.9), M @ V(s * w * 0.26, 0, 7.74)):
            nk.lathe([(0.14, 0), (0.06, 0.15), (0.17, 0.34), (0.02, 0.8)], p, "gold", seg=8)
        lp = M @ V(s * 1.02, f - 0.35, 2.75)
        ico(lp, 0.13, "window_warm", scale=(1, 1, 1.5))
        nk.cyl(0.17, 0.12, lp + V(0, 0, 0.18), "gold", seg=6, r2=0.03)
    nk.collider_box(x, y, w + 0.45, d + 0.45, yaw)
    mp = M @ V(0, f - 1.45, 0)
    nk.collider_circle(*(M @ V(w / 2 - 0.22, f - 0.1, 0)).xy, 0.3)
    nk.collider_circle(*(M @ V(-w / 2 + 0.22, f - 0.1, 0)).xy, 0.3)
    nk.mark("SHOP", kind_id, mp, yaw, name=name)


# LanternTown models: distance from the model's centre to its front wall plane (measured by ray cast),
# and the stoop that sticks out past that wall as (x0, x1, how far).
LT_WALL = {"house_stone_grand": 4.6, "shop_tailor_harlequin": 3.8, "townhouse_rose": 3.3, "townhouse_blue": 4.3}
LT_STOOP = {"house_stone_grand": (-1.6, 1.6, 1.4), "townhouse_rose": (-0.2, 1.8, 1.5), "townhouse_blue": (-2.4, -0.2, 1.5)}
_catalog = {}


def lt_size(name):
    if not _catalog:
        with open(os.path.join(nk.GLB_DIR, "lt", "catalog.json")) as f:
            _catalog.update(json.load(f))
    return _catalog[name]["width"], _catalog[name]["depth"]


def lt_house(name, x, y, yaw, scale=1.0):
    """Place a LanternTown building with its FRONT WALL centred on (x, y), facing `yaw`, with colliders."""
    w, d = lt_size(name)
    off = LT_WALL[name]
    c = V(x, y, 0) - face_vec(yaw) * (off * scale)
    nk.building(name, c, yaw, scale)
    back = (off + d / 2) * scale
    m = V(x, y, 0) - face_vec(yaw) * (back / 2 - 0.1)
    nk.collider_box(m.x, m.y, w * scale, back + 0.2, yaw)
    if name in LT_STOOP:
        x0, x1, out = (v * scale for v in LT_STOOP[name])
        q = frame((x, y, 0), yaw) @ V((x0 + x1) / 2, -out / 2, 0)
        nk.collider_box(q.x, q.y, x1 - x0, out, yaw)


def dress_shop(kind, name, x, y, yaw, goods_kind, accent="velvet_red", style="gold", sub="", counters=(),
               awning=True, sign_z=3.45, sign_w=3.8, sign_out=0.8, customer=2.8):
    """Shop dressing on a building wall: display counters, awnings, name board and the SHOP mark.
    (x, y) is on the wall plane; counters = [(offset along the wall, width), ...]."""
    M = frame((x, y, 0), yaw)
    for cx, cw in counters:
        nk.box((cw, 0.6, 0.9), M @ V(cx, -0.42, 0), "marble", yaw=yaw, bevel=0.05)
        nk.box((cw + 0.12, 0.72, 0.08), M @ V(cx, -0.42, 0.9), "gold", yaw=yaw)
        nk.box((cw - 0.2, 0.05, 0.55), M @ V(cx, -0.74, 0.18), accent, yaw=yaw)
        for k in range(int(cw / 0.7)):
            star(cx - cw / 2 + 0.5 + k * 0.7, 0.46, 0.13, "gold", M, y=-0.77, points=4)
        goods(goods_kind, M @ Matrix.Translation(V(cx, -0.45, 0.98)), cw - 0.15)
        if awning:
            def aw(u, v, cx=cx, cw=cw):
                return (cx - cw / 2 - 0.2 + (cw + 0.4) * u, -0.04 - 1.05 * v, 3.05 - 0.5 * v ** 1.5)
            for k in range(7):
                mat = accent if k % 2 else "cloth_white"
                sheet(lambda u, v, k=k, aw=aw: aw((k + u) / 7, v), 1, 3, mat, M)
                a, b = Vector(aw(k / 7, 1)), Vector(aw((k + 1) / 7, 1))
                nk.add([M @ a, M @ ((a + b) / 2 - V(0, 0, 0.24)), M @ b], [[0, 1, 2]], mat)
            nk.tube([M @ Vector(aw(i / 7, 1)) for i in range(8)], 0.03, "gold", sides=4)
        for s in (-1, 1):
            lp = M @ V(cx + s * (cw / 2 - 0.1), -0.45, 1.5)
            nk.cyl(0.025, 0.52, lp - V(0, 0, 0.52), "gold", seg=5)
            ico(lp + V(0, 0, 0.1), 0.11, "window_warm", scale=(1, 1, 1.4))
        q = M @ V(cx, -0.42, 0)
        nk.collider_box(q.x, q.y, cw + 0.15, 0.75, yaw)
    h = 0.95
    nk.box((sign_w + 0.2, 0.1, h), M @ V(0, -sign_out, sign_z - h / 2), accent, yaw=yaw)
    z0, z1, hw = sign_z - h / 2, sign_z + h / 2, sign_w / 2 + 0.12
    nk.tube([M @ V(a, -sign_out - 0.06, b) for a, b in ((-hw, z0), (hw, z0), (hw, z1), (-hw, z1))], 0.055,
            "gold", sides=4, closed=True)
    for s in (-1, 1):
        nk.tube([M @ V(s * hw * 0.8, 0, z1 - 0.1), M @ V(s * hw * 0.8, -sign_out, z1 - 0.1)], 0.035, "gold", sides=4)
    lights_on([M @ V(-hw, -sign_out - 0.08, z1 + 0.1), M @ V(hw, -sign_out - 0.08, z1 + 0.1)], 0.32)
    nk.sign(name, M @ V(0, -sign_out - 0.08, sign_z), yaw, sign_w, h - 0.1, style=style, sub=sub)
    crown(0, z1 + 0.22, 0.7, M, y=-sign_out)
    nk.mark("SHOP", kind, M @ V(0, -customer, 0), yaw, name=name)


def finish(zone, views):
    """Export, then render previews with stand-in lamps (and stand-in props if the kit is not built yet)."""
    nk.export(zone)
    if "--no-preview" in sys.argv:
        return
    for m in nk._manifest:
        if m["kind"] == "LIGHT":
            x, y, z = m["pos"]
            li = bpy.data.lights.new("l", "POINT")
            li.color = nk._lin(m["props"]["color"])
            li.energy = 260 * m["props"]["intensity"]
            li.use_shadow = False
            ob = bpy.data.objects.new("l", li)
            ob.location = (x, -z, y)
            bpy.context.scene.collection.objects.link(ob)
    if not os.path.exists(os.path.join(nk.GLB_DIR, "kit.glb")):
        _standins()
    # a ground under everything (the hub draws the real one)
    me = bpy.data.meshes.new("g")
    me.from_pydata([(-200, -200, -0.01), (200, -200, -0.01), (200, 200, -0.01), (-200, 200, -0.01)], [], [[0, 1, 2, 3]])
    me.materials.append(nk._material("cobble"))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("g", me))
    nk.render_previews(zone, views)


def _standins():
    """Preview-only blobs where kit props will be."""
    made = {}

    def mesh(key, mat, kind, **kw):
        if key not in made:
            if kind == "cyl":
                bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=kw["r"], depth=kw["h"])
            else:
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=kw.get("sub", 2), radius=kw["r"])
            o = bpy.context.object
            o.data.materials.append(nk._material(mat))
            made[key] = o.data
            bpy.data.objects.remove(o)
        return made[key]

    def put(me, loc, s=1.0):
        o = bpy.data.objects.new("s", me)
        o.location = loc
        o.scale = (s, s, s)
        bpy.context.scene.collection.objects.link(o)

    for m in nk._manifest:
        if m["kind"] != "PROP":
            continue
        x, y, z = m["pos"]
        x, y, z = x, -z, y
        s = m["props"].get("scale", 1)
        n = m["id"]
        if n.startswith("tree"):
            mat = {"tree_blossom": "blossom_pink", "tree_wisteria": "wisteria"}.get(n, "leaf")
            put(mesh("trunk", "wood_dark", "cyl", r=0.18, h=2.4), (x, y, z + 1.2 * s), s)
            for dx, dy, dz, k in ((0, 0, 3.1, 1.0), (0.9, 0.3, 2.7, 0.65), (-0.8, -0.4, 2.8, 0.7), (0.1, -0.7, 3.6, 0.6)):
                put(mesh("crown" + mat, mat, "ico", r=1.25, sub=3), (x + dx * s, y + dy * s, z + dz * s), s * k)
        elif n.startswith("lamp") or n == "banner":
            put(mesh("pole", "iron", "cyl", r=0.08, h=4.4), (x, y, z + 2.2 * s), s)
            if n == "banner":
                put(mesh("flag", "velvet_purple", "cyl", r=0.45, h=2.2), (x, y, z + 3.2 * s), s)
            else:
                put(mesh("glow", "window_warm", "ico", r=0.28), (x, y, z + 4.4 * s), s)
        elif n == "candelabra":
            put(mesh("cpole", "gold", "cyl", r=0.05, h=1.8), (x, y, z + 0.9 * s), s)
            put(mesh("cglow", "window_warm", "ico", r=0.18), (x, y, z + 1.9 * s), s)
        else:
            put(mesh("misc", "marble_dark", "ico", r=0.45), (x, y, z + 0.4 * s), s)


# ================================================================== THE GILDED COURT

CAR = V(24, 92, 0)


def paving():
    nk.road([(0, 66), (0, 116)], 80, "marble", z=0.02)
    # diamond tiles across the inner court
    for i in range(-8, 9):
        for j in range(0, 11):
            x, y = i * 4.0 + (2.0 if j % 2 else 0.0), 70 + j * 4.0
            if abs(x) <= 33:
                nk.add([V(x - 1.15, y, 0.025), V(x, y - 1.15, 0.025), V(x + 1.15, y, 0.025), V(x, y + 1.15, 0.025)],
                       [[0, 1, 2, 3]], "plaza_stone")
    for xa, xb, ya, yb in ((-40, 40, 66.0, 66.5), (-36.8, -36.2, 66, 116), (36.2, 36.8, 66, 116),
                           (-6.6, -5.9, 76, 103), (5.9, 6.6, 76, 103)):
        nk.road([((xa + xb) / 2, ya), ((xa + xb) / 2, yb)], xb - xa, "marble_dark", z=0.03)
    for x in (-5.75, 5.75, -6.75, 6.75):
        nk.road([(x, 76), (x, 103)], 0.14, "gold", z=0.035)
    # red runner from the knight to the charm steps
    nk.road([(0, 77), (0, 103.5)], 3.6, "velvet_red", z=0.034)
    for x in (-1.9, 1.9):
        nk.road([(x, 77), (x, 103.5)], 0.14, "gold", z=0.038)
    # sunburst medallion under the knight
    c = V(0, 72, 0)
    nk.disc(5.0, c + V(0, 0, 0.040), "marble_dark")
    nk.disc(4.75, c + V(0, 0, 0.044), "marble")
    for i in range(24):
        a = i / 24 * TAU
        r = 4.55 if i % 2 == 0 else 3.4
        nk.add([c + V(math.cos(a - 0.1) * 1.7, math.sin(a - 0.1) * 1.7, 0.048),
                c + V(math.cos(a) * r, math.sin(a) * r, 0.048),
                c + V(math.cos(a + 0.1) * 1.7, math.sin(a + 0.1) * 1.7, 0.048)], [[0, 1, 2]], "gold")
    nk.disc(1.75, c + V(0, 0, 0.050), "velvet_red")
    nk.disc(5.0, c + V(0, 0, 0.052), "gold", inner=4.78)
    nk.disc(1.85, c + V(0, 0, 0.052), "gold", inner=1.6)
    # ring under the carousel
    nk.disc(10.4, CAR + V(0, 0, 0.040), "marble_dark")
    nk.disc(10.1, CAR + V(0, 0, 0.044), "plaza_stone")
    nk.disc(10.4, CAR + V(0, 0, 0.048), "gold", inner=10.2)


def gate():
    """Triumphal entrance arch with filigree and crown."""
    y = 67.5
    for s in (-1, 1):
        x = s * 7.0
        nk.box((2.1, 1.8, 0.5), (x, y, 0), "marble_dark", bevel=0.08)
        nk.box((1.7, 1.5, 6.0), (x, y, 0.5), "marble", bevel=0.06)
        for dx in (-0.62, 0.62):
            for dy in (-0.78, 0.78):
                nk.cyl(0.09, 5.6, (x + dx, y + dy, 0.6), "gold", seg=8)
        nk.box((2.1, 1.85, 0.35), (x, y, 6.5), "gold", bevel=0.06)
        nk.box((1.7, 1.5, 2.2), (x, y, 6.85), "marble")
        nk.box((2.1, 1.85, 0.25), (x, y, 9.05), "gold")
        nk.lathe([(0.55, 0), (0.75, 0.25), (0.62, 0.7), (0.12, 1.15), (0.18, 1.4), (0.02, 2.2)], (x, y, 9.3), "gold", seg=12)
        for side in (-1, 1):
            arched_panel(0.75, 0.9, "window_warm", frame((x, y + side * 0.76, 0), 0), z0=7.2)
            arch_band(0.375, 8.1, 0.375, 0.1, 0.1, "gold", frame((x, y + side * 0.78, 0), 0), seg=8)
        Mp = frame((x, y - 0.78, 0))
        phoenix(0, 4.4, 0.62, Mp, y=-0.03)
        ico((x + s * 1.2, y - 0.6, 5.2), 0.24, "window_warm", scale=(1, 1, 1.4))
        nk.cyl(0.3, 0.2, (x + s * 1.2, y - 0.6, 5.55), "gold", seg=8, r2=0.05)
        nk.tube([(x + s * 0.8, y - 0.6, 5.0), (x + s * 1.2, y - 0.6, 4.8), (x + s * 1.2, y - 0.6, 5.0)], 0.04, "gold", sides=4)
        nk.collider_box(x, y, 2.15, 1.85)
        urn_tree(s * 9.3, 67.6)
    M = frame((0, y, 0))
    arch_band(6.15, 6.6, 2.5, 0.9, 1.2, "marble", M, seg=28)
    for dy in (-0.63, 0.63):
        for hs, rise in ((6.15, 2.5), (7.05, 3.4)):
            nk.tube([V(hs * math.cos(PI * i / 28), y + dy, 6.6 + rise * math.sin(PI * i / 28)) for i in range(29)],
                    0.09, "gold", sides=5)
    lights_on([V(6.0 * math.cos(PI * i / 40), y - 0.66, 6.55 + 2.35 * math.sin(PI * i / 40)) for i in range(41)], 0.4)
    # wrought-gold scrolls hanging inside the span
    for s in (-1, 1):
        for cx, cz, r in ((5.2, 6.9, 0.7), (4.0, 7.75, 0.45), (3.0, 8.15, 0.28)):
            nk.tube([V(s * (cx + r * (1 - t * 0.7) * math.cos(t * 3.3 * PI)), y,
                       cz + r * (1 - t * 0.7) * math.sin(t * 3.3 * PI)) for t in [i / 24 for i in range(25)]],
                    0.045, "gold", sides=4)
    # name board and crest
    slab([(-4.4, 9.4), (4.4, 9.4), (4.7, 10.3), (4.4, 11.2), (-4.4, 11.2), (-4.7, 10.3)], -0.35, 0.35, "velvet_red", M)
    for dy in (-0.38, 0.38):
        nk.tube([V(a, y + dy, b) for a, b in ((-4.4, 9.4), (4.4, 9.4), (4.7, 10.3), (4.4, 11.2), (-4.4, 11.2), (-4.7, 10.3))],
                0.09, "gold", sides=5, closed=True)
    lights_on([V(-4.4, y - 0.48, 9.4), V(4.4, y - 0.48, 9.4)], 0.36)
    lights_on([V(-4.4, y - 0.48, 11.2), V(4.4, y - 0.48, 11.2)], 0.36)
    nk.sign("The Gilded Court", (0, y - 0.43, 10.3), 0, 8.4, 1.6, style="gold", sub="Adults Only")
    nk.sign("BOW IF YOU LIKE. A NO STILL GETS THE CROWN.", (0, y + 0.43, 10.3), PI, 8.4, 1.4, style="gold")
    crown(0, 11.45, 2.4, M, y=-0.05)
    phoenix(0, 12.7, 0.01, M)
    for s in (-1, 1):
        garland((s * 6.1, y - 0.75, 7.0), (0, y - 0.75, 9.1), 0.9, per_m=9)
    # low balustrade either side, with gaps as side entrances
    for s in (-1, 1):
        for a, b in ((10.2, 19.0), (26.0, 37.0)):
            balustrade((s * a, 66.9), (s * b, 66.9))
            nk.collider_box(s * (a + b) / 2, 66.9, b - a + 0.4, 0.42)
        for x in (19.0, 26.0):
            pcircle("lamp_double", s * x, 67.9, 0.3)


def colonnade(a, b, inward, h=6.0, bay=4.0, garlands=True):
    """Two-storey marble loggia: columns, arches, gold-lit windows, balcony and finials."""
    a, b = V(*a), V(*b)
    d = b - a
    L = d.length
    t = d / L
    n_in = V(*inward)
    back = -n_in * 1.9
    n = max(1, round(L / bay))
    step = L / n
    yaw = math.atan2(t.y, t.x)
    if t.dot(right_vec(math.atan2(n_in.x, -n_in.y))) < 0:
        yaw += PI
    wyaw = math.atan2(n_in.x, -n_in.y)  # yaw facing into the court
    mid = (a + b) / 2
    for i in range(n + 1):
        p = a + t * (i * step)
        column(p.x, p.y, h)
    for i in range(n):
        c = a + t * ((i + 0.5) * step)
        M = frame(c, wyaw)
        arch_band(step / 2 - 0.34, h - 1.9, 1.55, 0.28, 0.45, "marble", M, seg=12)
        nk.tube([M @ V((step / 2 - 0.34) * math.cos(PI * k / 12), -0.25, h - 1.9 + 1.55 * math.sin(PI * k / 12))
                 for k in range(13)], 0.045, "gold", sides=4)
        ico(M @ V(0, -0.25, h - 0.18), 0.14, "gold")
        # hanging lantern in the arch
        nk.cyl(0.015, 0.55, M @ V(0, 0, h - 0.95), "gold", seg=4)
        ico(M @ V(0, 0, h - 1.15), 0.17, "window_warm", scale=(1, 1, 1.4))
        # lit window in the back wall
        Mw = frame(c + back * 0.86, wyaw)
        arched_panel(step * 0.55, 2.6, "window_warm" if i % 3 else "window_violet", Mw, z0=0.9)
        arch_band(step * 0.275, 3.5, step * 0.275, 0.14, 0.12, "gold", Mw, seg=10)
        for sx in (-1, 0, 1):
            nk.box((0.07, 0.08, 2.9 if sx else 3.2), Mw @ V(sx * step * 0.285, 0, 0.9), "gold", yaw=wyaw)
        nk.box((step * 0.66, 0.2, 0.14), Mw @ V(0, -0.05, 0.78), "gold", yaw=wyaw)
        # upper gallery arch
        Mu = frame(c + back * 0.5, wyaw)
        arched_panel(step * 0.5, 1.4, "window_warm", Mu, y=-0.02, z0=h + 1.2)
        arch_band(step * 0.25, h + 2.6, step * 0.25, 0.2, 0.3, "gold", Mu, seg=10)
        if garlands:
            garland(c - t * step / 2 + n_in * 0.45 + V(0, 0, h - 0.05), c + t * step / 2 + n_in * 0.45 + V(0, 0, h - 0.05),
                    0.55, per_m=6)
    nk.box((L + 0.9, 0.85, 0.5), mid + V(0, 0, h), "marble", yaw=yaw)
    nk.box((L + 1.1, 1.05, 0.12), mid + V(0, 0, h + 0.5), "gold", yaw=yaw)
    nk.box((L + 0.7, 2.3, 0.14), mid + back * 0.45 + V(0, 0, h + 0.55), "marble", yaw=yaw)
    wall = mid + back
    nk.box((L + 0.7, 0.5, h + 4.0), wall, "marble", yaw=yaw)
    nk.box((L + 0.9, 0.75, 0.3), wall + V(0, 0, h + 4.0), "gold", yaw=yaw)
    balustrade((a + n_in * 0.2).xy, (b + n_in * 0.2).xy, z=h + 0.66, spacing=0.62)
    for i in range(n + 1):
        p = a + t * (i * step) + back * 0.55
        nk.cyl(0.18, 3.2, p + V(0, 0, h + 0.66), "marble", seg=8)
        ico(p + n_in * 0.3 + V(0, 0, h + 3.2), 0.2, "window_warm", scale=(1, 1, 1.4))
        top = a + t * (i * step) + back
        nk.lathe([(0.25, 0), (0.12, 0.2), (0.3, 0.5), (0.06, 0.8), (0.02, 1.3)], top + V(0, 0, h + 4.3), "gold", seg=8)
    lights_on([a + n_in * 0.45 + V(0, 0, h + 0.5), b + n_in * 0.45 + V(0, 0, h + 0.5)], 0.55)
    col = mid + back * 0.5
    nk.collider_box(col.x, col.y, L + 0.9, 2.75, yaw)


def pavilion(x, y, r, h, roof="roof_blue"):
    """Corner turret with a gilded dome."""
    nk.cyl(r, h, (x, y, 0), "marble", seg=12, smooth=False)
    for z in (0.5, h - 3.2, h - 0.25):
        nk.cyl(r + 0.16, 0.25, (x, y, z), "gold", seg=12, smooth=False)
    for i in range(12):
        a = (i + 0.5) / 12 * TAU
        M = frame((x + r * 0.975 * math.cos(a), y + r * 0.975 * math.sin(a), 0), a + PI / 2)
        arched_panel(0.65, 1.3, "window_warm", M, z0=h - 2.6)
        arch_band(0.325, h - 1.3, 0.325, 0.08, 0.1, "gold", M, seg=6)
    nk.lathe([(r + 0.2, 0), (r * 1.05, 0.8), (r * 0.8, 1.8), (r * 0.35, 2.5), (0.12, 3.4), (0.03, 5.0)], (x, y, h), roof, seg=12)
    for i in range(6):
        a = i / 6 * TAU
        nk.tube([(x + rr * math.cos(a), y + rr * math.sin(a), h + z) for rr, z in
                 ((r + 0.22, 0), (r * 1.07, 0.8), (r * 0.82, 1.8), (r * 0.37, 2.5), (0.14, 3.4))], 0.06, "gold", sides=4)
    ico((x, y, h + 5.1), 0.22, "neon_gold")
    lights_on([(x + (r + 0.2) * math.cos(i / 20 * TAU), y + (r + 0.2) * math.sin(i / 20 * TAU), h) for i in range(21)], 0.5)


def adults_banner(x, y, yaw, h=7.2, cloth="velvet_red", text="The Gilded Court", sub="Adults Only"):
    M = frame((x, y, 0), yaw)
    nk.cyl(0.32, 0.4, (x, y, 0), "marble_dark", seg=10)
    nk.cyl(0.07, h, (x, y, 0.4), "gold", seg=8)
    ico((x, y, h + 0.55), 0.18, "gold")
    crown(0, h + 0.75, 0.55, M, y=0.0)
    nk.tube([M @ V(-1.0, -0.14, h), M @ V(1.0, -0.14, h)], 0.055, "gold", sides=6)
    for s in (-1, 1):
        ico(M @ V(s * 1.05, -0.14, h), 0.1, "gold")
    zt, zb = h - 0.04, h - 3.4

    def fn(u, v):
        edge = zb - 0.55 * (1 - abs(2 * u - 1))
        return (-0.88 + 1.76 * u, -0.14 + 0.05 * math.sin(u * TAU * 1.5) * v, zt + (edge - zt) * v)
    sheet(fn, 10, 5, cloth, M)
    rim = [fn(i / 10, 1) for i in range(11)]
    for off in (-0.035, 0.035):
        nk.tube([M @ V(a, b + off, c) for a, b, c in [fn(0.04, i / 5) for i in range(6)]], 0.028, "gold", sides=4)
        nk.tube([M @ V(a, b + off, c) for a, b, c in [fn(0.96, i / 5) for i in range(6)]], 0.028, "gold", sides=4)
    nk.tube([M @ V(a, b, c) for a, b, c in rim], 0.045, "gold", sides=4)
    for a, b, c in rim[1:-1]:
        nk.cyl(0.04, 0.2, M @ V(a, b, c - 0.2), "gold", seg=5, r2=0.012, caps=False)
    phoenix(0, zb + 0.65, 0.58, M, y=-0.2)
    nk.sign(text, M @ V(0, -0.24, h - 1.05), yaw, 1.6, 1.3, style="banner", sub=sub)
    nk.collider_circle(x, y, 0.34)


def horse(M, saddle_mat, group="carousel"):
    """White carousel horse in gold barding. Local +X is forward, origin = body centre."""
    g = group
    W = "candy_white"
    loft([(-0.74, 0, 0.06), (-0.66, 0, 0.06), (-0.46, 0, 0.07), (-0.16, 0, 0.0), (0.16, 0, 0.0), (0.42, 0, 0.05),
          (0.6, 0, 0.07), (0.68, 0, 0.08)],
         [(0.08, 0.1), (0.22, 0.25), (0.28, 0.31), (0.22, 0.25), (0.23, 0.27), (0.26, 0.32), (0.18, 0.25), (0.06, 0.09)],
         W, sides=10, M=M, group=g)
    neck = [(0.42, 0, 0.1), (0.6, 0, 0.36), (0.7, 0, 0.62), (0.8, 0, 0.82), (0.88, 0, 0.88)]
    loft(neck, [(0.18, 0.24), (0.13, 0.19), (0.1, 0.15), (0.09, 0.13), (0.07, 0.1)], W, sides=8, M=M, group=g)
    loft([(0.8, 0, 0.9), (0.92, 0, 0.87), (1.04, 0, 0.76), (1.12, 0, 0.62), (1.16, 0, 0.55)],
         [(0.08, 0.1), (0.115, 0.14), (0.08, 0.095), (0.06, 0.065), (0.04, 0.04)], W, sides=8, M=M, group=g)
    for s in (-1, 1):
        loft([(0.84, s * 0.07, 0.96), (0.83, s * 0.095, 1.06), (0.86, s * 0.1, 1.15)], [0.04, 0.032, 0.003], W,
             sides=5, M=M, group=g, caps=False)
        ico(M @ V(0.95, s * 0.11, 0.87), 0.022, "black", g)
        ico(M @ V(1.15, s * 0.04, 0.58), 0.016, "black", g)
        # bridle
        nk.tube([M @ V(*p) for p in ((1.06, s * 0.08, 0.64), (0.96, s * 0.115, 0.82), (0.84, s * 0.1, 0.96))],
                0.014, "gold", sides=4, group=g)
        nk.tube([M @ V(*p) for p in ((1.06, s * 0.08, 0.64), (0.72, s * 0.2, 0.42), (0.2, s * 0.2, 0.3))],
                0.012, saddle_mat, sides=4, group=g)
        ico(M @ V(0.97, s * 0.12, 0.8), 0.03, "gold", g)
    # legs: one front leg raised high, one striding; hind legs gathered
    legs = [
        [(0.46, -0.15, -0.08), (0.74, -0.16, -0.28), (0.9, -0.16, -0.36), (0.8, -0.16, -0.56), (0.77, -0.16, -0.66)],
        [(0.44, 0.15, -0.1), (0.56, 0.15, -0.36), (0.66, 0.15, -0.52), (0.62, 0.15, -0.76), (0.62, 0.15, -0.86)],
        [(-0.48, -0.18, -0.04), (-0.4, -0.18, -0.36), (-0.62, -0.18, -0.55), (-0.54, -0.18, -0.8), (-0.52, -0.18, -0.9)],
        [(-0.52, 0.18, -0.04), (-0.55, 0.18, -0.36), (-0.82, 0.18, -0.54), (-0.86, 0.18, -0.76), (-0.9, 0.18, -0.85)],
    ]
    for L_ in legs:
        loft(L_, [(0.11, 0.15), (0.07, 0.085), (0.052, 0.062), (0.038, 0.042), (0.045, 0.05)], W, sides=6, M=M, group=g,
             caps=False)
        a, b = Vector(L_[-2]), Vector(L_[-1])
        d = (b - a).normalized()
        loft([b - d * 0.01, b + d * 0.12], [0.056, 0.074], "gold", sides=7, M=M, group=g)
        loft([b - d * 0.06, b - d * 0.01], [0.06, 0.058], "gold", sides=7, M=M, group=g, caps=False)
    # flowing gold mane: two wavy falls down the crest of the neck, plus a forelock
    crest = [Vector(p) for p in ((0.34, 0, 0.33), (0.44, 0, 0.52), (0.54, 0, 0.72), (0.65, 0, 0.9), (0.77, 0, 1.01),
                                 (0.88, 0, 1.0))]

    def along(u):
        k = min(int(u * 5), 4)
        return crest[k].lerp(crest[k + 1], u * 5 - k)
    for s, ln in ((-1, 0.34), (1, 0.2)):
        def fall(u, v, s=s, ln=ln):
            p = along(u)
            wave = 0.5 + 0.5 * math.sin(u * 4 * TAU)
            reach = v * ln * (0.45 + 0.55 * wave) * (1.0 - 0.45 * u)
            return (p.x - reach * 0.85 - 0.02 * v, s * (0.015 + 0.17 * math.sin(v * PI * 0.62)),
                    p.z + 0.03 * math.sin(v * PI) - reach * 0.45 - 0.04 * v)
        sheet(fall, 24, 3, "gold", M, g)
    loft(crest, [0.025, 0.04, 0.05, 0.05, 0.045, 0.02], "gold", sides=5, M=M, group=g, caps=False)
    loft([(0.86, 0, 1.01), (1.0, 0.02, 1.02), (1.07, 0.05, 0.92)], [0.04, 0.045, 0.004], "gold", sides=5, M=M,
         group=g, caps=False)
    # sweeping tail
    for dy, k in ((0.0, 1.0), (0.09, 0.85), (-0.09, 0.8)):
        loft([(-0.7, 0, 0.16), (-0.96, dy * 0.6, 0.26), (-1.16, dy, 0.02), (-1.14, dy * 1.4, -0.34 * k),
              (-1.26, dy * 1.8, -0.6 * k)],
             [0.055, (0.07, 0.09), (0.07, 0.1), (0.04, 0.07), 0.003], "gold", sides=5, M=M, group=g, caps=False)
    # head plume
    for dx, col in ((0.0, "velvet_red"), (-0.07, "cloth_white"), (0.07, "cloth_white")):
        loft([(0.86, 0, 1.0), (0.86 + dx, 0, 1.17), (0.76 + dx, 0, 1.3), (0.62 + dx, 0, 1.25)],
             [0.02, (0.04, 0.055), (0.035, 0.05), 0.003], col, sides=5, M=M, group=g, caps=False)

    # saddle cloth draped over the back, with gold hem
    def cloth(u, v):
        a = -2.0 + 4.0 * v
        x = -0.3 + 0.55 * u
        flare = 0.012 + 0.015 * abs(2 * v - 1)
        return (x, (0.25 + flare) * math.sin(a), 0.01 + (0.285 + flare) * math.cos(a))
    sheet(cloth, 5, 12, saddle_mat, M, g)
    for edge in ([cloth(0, i / 12) for i in range(13)], [cloth(1, i / 12) for i in range(13)],
                 [cloth(i / 5, 0) for i in range(6)], [cloth(i / 5, 1) for i in range(6)]):
        nk.tube([M @ Vector(p) for p in edge], 0.017, "gold", sides=4, group=g)
    for v in (0, 1):
        for u in (0, 0.5, 1):
            p = Vector(cloth(u, v))
            nk.cyl(0.028, 0.13, M @ (p - V(0, 0, 0.13)), "gold", seg=5, r2=0.008, caps=False, group=g)
    loft([(-0.24, 0, 0.3), (-0.16, 0, 0.32), (0.04, 0, 0.3), (0.14, 0, 0.33), (0.19, 0, 0.42)],
         [(0.1, 0.1), (0.15, 0.05), (0.13, 0.04), (0.08, 0.05), (0.025, 0.025)], "gold", sides=8, M=M, group=g)
    # chest and rump straps with jewels
    for x0, ry, rz, zc in ((0.47, 0.28, 0.34, 0.05), (-0.47, 0.295, 0.325, 0.07)):
        nk.tube([M @ V(x0 + (0.08 if x0 > 0 else -0.04) * max(0, math.cos(a)), ry * math.sin(a), zc + rz * math.cos(a))
                 for a in [i / 16 * TAU for i in range(16)]], 0.03, "gold", sides=4, closed=True, group=g)
        for s in (-1, 1):
            ico(M @ V(x0, s * (ry + 0.02), zc), 0.055, "gold", g)
            ico(M @ V(x0, s * (ry + 0.06), zc), 0.03, "window_violet", g)
    ico(M @ V(0.74, 0, 0.1), 0.07, "window_violet", g)


def carousel():
    g = nk.group("carousel", tuple(CAR), radius=6.2, horses=12, seat_height=1.85, deck=0.5)
    cx, cy = CAR.x, CAR.y

    def at(r, a, z):
        return V(cx + r * math.cos(a), cy + r * math.sin(a), z)

    def ring(r, z, n=48):
        return [at(r, i / n * TAU, z) for i in range(n + 1)]
    nk.cyl(8.0, 0.42, (cx, cy, 0.06), "marble", seg=48, group=g)
    nk.disc(7.85, (cx, cy, 0.495), "wood", seg=48, group=g)
    for i in range(24):
        a = i / 24 * TAU
        nk.add([at(1.9, a - 0.02, 0.5), at(7.6, a - 0.012, 0.5), at(7.6, a + 0.012, 0.5), at(1.9, a + 0.02, 0.5)],
               [[0, 1, 2, 3]], "gold", g)
    for r, z, t in ((8.02, 0.48, 0.09), (8.02, 0.1, 0.07), (4.6, 0.5, 0.04)):
        nk.torus(r, t, (cx, cy, z), "gold", seg=48, sides=4, group=g)
    lights_on(ring(8.08, 0.28), 0.46, group=g)
    # central drum with mirrors
    nk.cyl(1.9, 0.5, (cx, cy, 0.5), "gold", seg=12, group=g, smooth=False)
    nk.cyl(1.6, 4.6, (cx, cy, 1.0), "marble", seg=12, group=g, smooth=False)
    for i in range(12):
        a = (i + 0.5) / 12 * TAU
        M = frame(at(1.56, a, 0), a + PI / 2)
        mat = "chrome" if i % 2 else "window_warm"
        arched_panel(0.58, 2.35, mat, M, z0=1.45, group=g)
        arch_band(0.29, 3.8, 0.29, 0.09, 0.12, "gold", M, seg=8, group=g)
        for s in (-1, 1):
            nk.box((0.08, 0.1, 2.4), M @ V(s * 0.31, 0, 1.45), "gold", yaw=a + PI / 2, group=g)
        nk.cyl(0.07, 4.5, at(1.68, i / 12 * TAU, 1.0), "gold", seg=6, group=g)
        ico(at(1.8, i / 12 * TAU, 4.2), 0.11, "bulb", g)
    nk.cyl(1.95, 0.3, (cx, cy, 4.55), "gold", seg=12, group=g, smooth=False)
    # horses on twisted gold poles
    for i in range(12):
        a = i / 12 * TAU + 0.13
        zb = 1.72 + (0.28 if i % 2 else -0.04)
        M = frame(at(6.1, a, zb), a + PI / 2)
        horse(M, ("velvet_red", "velvet_purple", "velvet_pink")[i % 3], g)
        p = M @ V(0.06, 0, 0)
        nk.cyl(0.045, 4.65, (p.x, p.y, 0.5), "gold", seg=8, group=g)
        nk.tube([V(p.x + 0.065 * math.cos(k * 0.75), p.y + 0.065 * math.sin(k * 0.75), 0.55 + k * 0.1)
                 for k in range(46)], 0.016, "candy_white", sides=3, group=g)
        for z in (0.5, zb + 0.55, 4.95):
            ico((p.x, p.y, z), 0.1, "gold", g)
    # slim outer columns
    for i in range(12):
        a = i / 12 * TAU + 0.13 + PI / 12
        p = at(7.55, a, 0.5)
        nk.cyl(0.08, 4.55, p, "gold", seg=8, group=g)
        nk.lathe([(0.16, 0), (0.09, 0.18), (0.08, 0.3)], p, "marble", seg=8, group=g)
        ico((p.x, p.y, 3.9), 0.15, "window_warm", g, scale=(1, 1, 1.35))
    # ceiling with radiating bulbs
    sheet(lambda u, v: tuple(at(1.9 + 6.3 * v, u * TAU, 5.35 - 0.2 * v)), 48, 1, "velvet_purple", group=g)
    for i in range(24):
        a = i / 24 * TAU
        lights_on([at(2.1, a, 5.22), at(7.9, a, 5.04)], 0.62, 0.055, group=g)
    # rounding boards: scalloped, framed, with painted medallions
    nb = 24
    for i in range(nb):
        a0, a1 = i / nb * TAU, (i + 1) / nb * TAU
        am = (a0 + a1) / 2
        sheet(lambda u, v, a0=a0, a1=a1: tuple(at(8.35, a0 + (a1 - a0) * u,
                                                  5.0 - 0.28 * math.sin(PI * u) * (1 - v) + 0.95 * v +
                                                  0.22 * math.sin(PI * u) * v)), 6, 2,
              "velvet_red" if i % 2 else "marble", group=g)
        M = frame(at(8.38, am, 0), am + PI / 2)
        nk.torus(0.36, 0.05, M @ V(0, -0.03, 5.48), "gold", seg=14, sides=4, rot=(PI / 2, 0, 0), yaw=am + PI / 2, group=g)
        if i % 2:
            star(0, 5.48, 0.27, "gold", M, y=-0.04, group=g)
        else:
            nk.add([M @ V(0.31 * math.cos(k / 12 * TAU), -0.02, 5.48 + 0.31 * math.sin(k / 12 * TAU)) for k in range(12)],
                   [list(range(12))], "window_violet", g)
        nk.tube([at(8.4, a0, 4.98), at(8.4, a0, 6.0)], 0.06, "gold", sides=5, group=g)
        ico(at(8.42, a0, 6.12), 0.13, "gold", g)
        nk.tube([at(8.4, a0 + (a1 - a0) * u, 5.0 - 0.28 * math.sin(PI * u)) for u in [k / 8 for k in range(9)]],
                0.055, "gold", sides=4, group=g)
        lights_on([at(8.45, a0 + (a1 - a0) * u, 5.06 - 0.28 * math.sin(PI * u)) for u in [k / 6 for k in range(7)]],
                  0.36, 0.06, group=g)
    nk.torus(8.38, 0.08, (cx, cy, 5.98), "gold", seg=48, sides=4, group=g)

    # swooping tent roof
    def roof(u, v):
        a = u * TAU
        r = 8.45 * (1 - v) ** 1.28 + 0.75
        return tuple(at(r, a, 6.02 + 3.0 * v ** 1.25))
    for i in range(nb):
        sheet(lambda u, v, i=i: roof((i + u) / nb, v), 3, 8, "velvet_red" if i % 2 else "cloth_white", group=g)
        rib = [Vector(roof(i / nb, k / 8)) + V(0, 0, 0.05) for k in range(9)]
        nk.tube(rib, 0.055, "gold", sides=4, group=g)
        lights_on(rib[:6], 0.62, 0.065, group=g)
    nk.lathe([(0.9, 0), (1.0, 0.2), (0.55, 0.4), (0.75, 0.75), (0.7, 1.05), (0.25, 1.3), (0.1, 1.55), (0.22, 1.75),
              (0.04, 2.1), (0.025, 3.0)], (cx, cy, 8.95), "gold", seg=16, group=g)
    for i in range(8):
        a = i / 8 * TAU
        loft([tuple(at(0.8, a, 9.9)), tuple(at(1.1, a, 10.35)), tuple(at(0.75, a, 10.75)), tuple(at(0.12, a, 10.7))],
             [0.07, 0.06, 0.05, 0.04], "gold", sides=5, group=g, caps=False)
        ico(at(1.14, a, 10.36), 0.1, "bulb", g)
    ico((cx, cy, 12.0), 0.2, "neon_gold", g)

    # --- static surround: railing with a boarding gate to the west
    R = 9.2
    gap = 0.2
    n = 40
    posts = [PI + gap + (TAU - 2 * gap) * i / n for i in range(n + 1)]
    for i, a in enumerate(posts):
        nk.cyl(0.05, 1.0, at(R, a, 0.04), "gold", seg=6)
        ico(at(R, a, 1.12), 0.09, "gold")
    for z in (0.55, 0.98):
        nk.tube([at(R, PI + gap + (TAU - 2 * gap) * i / 80, z) for i in range(81)], 0.035, "gold", sides=4)
    for s in (-1, 1):
        a = PI + s * gap
        p = at(R + 0.1, a, 0)
        nk.box((0.5, 0.5, 3.0), p, "marble", yaw=a, bevel=0.06)
        nk.box((0.65, 0.65, 0.16), p + V(0, 0, 3.0), "gold", yaw=a)
        ico(p + V(0, 0, 3.42), 0.3, "window_warm")
    # arch over the gate with the name
    gy = R * math.sin(gap) + 0.02
    gx = cx - R - 0.02
    Mg = frame((gx, cy, 0), -PI / 2)
    arch_band(gy, 3.05, 1.0, 0.22, 0.2, "gold", Mg, seg=14)
    nk.box((3.3, 0.14, 0.8), Mg @ V(0, 0, 4.05), "velvet_red", yaw=-PI / 2)
    nk.tube([Mg @ V(a, -0.09, b) for a, b in ((-1.68, 4.03), (1.68, 4.03), (1.68, 4.88), (-1.68, 4.88))], 0.055,
            "gold", sides=4, closed=True)
    nk.sign("Oath Carousel", Mg @ V(0, -0.1, 4.45), -PI / 2, 3.2, 0.75, style="gold", sub="Press MAY I. Even the horses require it.")
    crown(0, 4.95, 0.7, Mg, y=0.0)
    lights_on([Mg @ V(-1.65, -0.12, 4.97), Mg @ V(1.65, -0.12, 4.97)], 0.3, 0.055)
    nk.collider_circle(cx, cy, R + 0.15)
    nk.mark("RIDE", "carousel", (cx - R - 1.15, cy, 0), PI / 2)


def swan(M, crown_it=True):
    W = "candy_white"
    loft([(-0.55, 0, 0.28), (-0.4, 0, 0.2), (-0.05, 0, 0.16), (0.28, 0, 0.18), (0.42, 0, 0.22)],
         [(0.03, 0.03), (0.2, 0.15), (0.27, 0.2), (0.19, 0.17), (0.07, 0.08)], W, sides=10, M=M)
    loft([(0.32, 0, 0.24), (0.52, 0, 0.45), (0.5, 0, 0.7), (0.4, 0, 0.88), (0.46, 0, 1.0), (0.58, 0, 0.98)],
         [0.11, 0.07, 0.055, 0.05, 0.075, 0.05], W, sides=8, M=M)
    loft([(0.58, 0, 0.98), (0.74, 0, 0.9)], [0.04, 0.004], "gold", sides=6, M=M)
    for s in (-1, 1):
        ico(M @ V(0.52, s * 0.066, 1.02), 0.018, "black")
        for k, (lift, back) in enumerate(((0.72, -0.5), (0.6, -0.64), (0.45, -0.7))):
            loft([(0.2 - k * 0.14, s * 0.2, 0.25), (-0.12 - k * 0.14, s * 0.32, 0.25 + lift * 0.7),
                  (back - k * 0.1, s * 0.36, 0.25 + lift)],
                 [(0.05, 0.1), (0.03, 0.13), (0.004, 0.008)], W, sides=5, M=M, caps=False)
    if crown_it:
        crown(0.45, 1.08, 0.18, M)


def fountain(x, y, r=2.4):
    nk.lathe([(r - 0.15, 0), (r, 0.1), (r - 0.1, 0.45), (r + 0.1, 0.62), (r + 0.05, 0.72), (r - 0.18, 0.7), (r - 0.28, 0.3)],
             (x, y, 0), "marble", seg=28)
    nk.torus(r + 0.07, 0.05, (x, y, 0.68), "gold", seg=32, sides=4)
    nk.disc(r - 0.2, (x, y, 0.55), "water", seg=28)
    nk.lathe([(0.5, 0.3), (0.2, 0.8), (0.16, 1.4), (0.3, 1.5), (0.85, 1.75), (0.9, 1.84), (0.12, 1.8), (0.1, 2.4),
              (0.4, 2.55), (0.44, 2.62), (0.06, 2.6)], (x, y, 0), "marble", seg=16)
    nk.torus(0.9, 0.04, (x, y, 1.83), "gold", seg=20, sides=4)
    nk.disc(0.82, (x, y, 1.81), "water", seg=20)
    nk.lathe([(0.1, 0), (0.04, 0.25), (0.13, 0.45), (0.02, 0.75)], (x, y, 2.6), "gold", seg=10)
    for i in range(8):
        a = i / 8 * TAU
        nk.tube([(x + math.cos(a) * rr, y + math.sin(a) * rr, z) for rr, z in
                 ((0.84, 1.82), (1.0, 1.75), (1.14, 1.45), (1.24, 1.0), (1.3, 0.57))], 0.025, "waterfall", sides=4)
        ico((x + math.cos(a + 0.39) * (r - 0.4), y + math.sin(a + 0.39) * (r - 0.4), 0.57), 0.09, "bulb")
    for a in (0.5, 3.6):
        swan(frame((x + 1.55 * math.cos(a), y + 1.55 * math.sin(a), 0.5), a + PI / 2) @ Matrix.Scale(0.85, 4))
    nk.collider_circle(x, y, r + 0.15)
    nk.emitter("fountain", (x, y, 2.9))
    nk.emitter("sparkle", (x, y, 1.2))


def throne():
    cx, cy, yaw = -29.0, 94.0, PI / 2
    M = frame((cx, cy, 0), yaw)  # front toward the court (+X world); local x runs along world +y
    for w, d, z, off in ((12.0, 8.0, 0.0, 0.0), (10.0, 6.4, 0.32, 0.8), (8.0, 4.8, 0.64, 1.6)):
        nk.box((w, d, 0.32), M @ V(0, off, z), "marble", yaw=yaw, bevel=0.06)
        nk.box((w - 0.05, 0.06, 0.07), M @ V(0, off - d / 2 - 0.01, z + 0.2), "gold", yaw=yaw)
    zt = 0.96
    nk.box((2.2, 4.4, 0.03), M @ V(0, 0.6, zt), "velvet_red", yaw=yaw)
    nk.box((2.2, 0.05, 0.96), M @ V(0, -0.82, 0.0), "velvet_red", yaw=yaw)
    # the throne
    nk.box((2.2, 1.5, 0.7), M @ V(0, 2.4, zt), "gold", yaw=yaw, bevel=0.1)
    nk.box((1.55, 1.2, 0.2), M @ V(0, 2.3, zt + 0.7), "velvet_red", yaw=yaw, bevel=0.08)
    Mb = M @ Matrix.Translation(V(0, 2.95, 0))
    back = [(-0.95, zt + 0.5), (0.95, zt + 0.5), (1.05, zt + 2.7), (0.8, zt + 3.4), (0.4, zt + 3.6), (0, zt + 4.05),
            (-0.4, zt + 3.6), (-0.8, zt + 3.4), (-1.05, zt + 2.7)]
    slab(back, 0.0, 0.3, "gold", Mb)
    slab([(x * 0.76, zt + 0.8 + (z - zt - 0.5) * 0.82) for x, z in back], -0.09, 0.0, "velvet_red", Mb)
    nk.tube([Mb @ V(x * 0.8, -0.1, zt + 0.74 + (z - zt - 0.5) * 0.86) for x, z in back], 0.05, "gold", sides=5, closed=True)
    for i in range(3):
        for j in range(3):
            ico(Mb @ V((j - 1) * 0.42 + (0.21 if i % 2 else 0), -0.12, zt + 1.5 + i * 0.5), 0.045, "gold")
    for s in (-1, 1):
        nk.box((0.35, 1.3, 0.5), M @ V(s * 0.98, 2.4, zt + 0.7), "gold", yaw=yaw, bevel=0.1)
        nk.box((0.3, 1.0, 0.1), M @ V(s * 0.98, 2.45, zt + 1.2), "velvet_red", yaw=yaw, bevel=0.04)
        ico(M @ V(s * 0.98, 1.74, zt + 1.18), 0.2, "gold")
        nk.cyl(0.11, 3.9, Mb @ V(s * 1.12, 0.12, zt), "gold", seg=8)
        nk.lathe([(0.2, 0), (0.1, 0.2), (0.24, 0.45), (0.03, 0.9)], Mb @ V(s * 1.12, 0.12, zt + 3.9), "gold", seg=10)
        nk.prop("candelabra", M @ V(s * 2.3, 1.6, zt), yaw)
        nk.prop("flower_urn", M @ V(s * 3.4, 0.6, zt), yaw)
        bush(M @ V(s * 3.6, 1.7, zt + 0.1), 0.65, n=40, mats=("leaf", "blossom_pink", "cloth_white"))
    # sunburst halo above the throne
    hz = zt + 4.15
    for r, t in ((1.65, 0.09), (1.35, 0.045)):
        nk.torus(r, t, Mb @ V(0, 0.28, hz), "gold", seg=40, sides=6, rot=(PI / 2, 0, 0), yaw=yaw)
    for i in range(24):
        a = i / 24 * TAU
        r1 = 2.7 if i % 2 == 0 else 2.15
        loft([(1.65 * math.cos(a), 0.28, hz + 1.65 * math.sin(a)), (r1 * math.cos(a), 0.28, hz + r1 * math.sin(a))],
             [0.085, 0.004], "gold", sides=4, M=Mb, side=(0, 1, 0), caps=False)
        if i % 2 == 0:
            ico(Mb @ V(1.5 * math.cos(a), 0.26, hz + 1.5 * math.sin(a)), 0.07, "bulb")
    star(0, zt + 3.45, 0.34, "window_violet", Mb, y=-0.1, points=4)
    # canopy of drapes behind
    Mc = M @ Matrix.Translation(V(0, 4.35, 0))
    curtain(-5.0, 5.0, 0.0, 0.0, 7.6, "velvet_purple", folds=14, amp=0.16, M=Mc)
    for i in range(3):
        x0 = -5.2 + i * 10.4 / 3
        swag(x0, x0 + 10.4 / 3, -0.3, 7.7, 1.15, "velvet_red", M=Mc, depth=0.45)
    for x in (-5.2, -1.733, 1.733, 5.2):
        nk.cyl(0.13, 8.0, Mc @ V(x, -0.25, 0), "gold", seg=8)
        ico(Mc @ V(x, -0.25, 8.2), 0.26, "gold")
    nk.box((10.8, 0.5, 0.35), Mc @ V(0, -0.1, 7.65), "gold", yaw=yaw, bevel=0.1)
    crown(0, 8.05, 1.9, Mc, y=-0.25)
    for s in (-1, 1):
        phoenix(s * 3.46, 4.4, 1.5, Mc, y=-0.24)
    lights_on([Mc @ V(-5.2, -0.4, 7.98), Mc @ V(5.2, -0.4, 7.98)], 0.42)
    # velvet-roped audience chairs
    for k, (dx, dy) in enumerate(((-3.3, -5.7), (-1.9, -6.4), (1.9, -6.4), (3.3, -5.7))):
        p = M @ V(dx, dy, 0)
        a = yaw + PI + (0.12 if dx < 0 else -0.12) * 2
        gilt_chair(frame(p, a), "velvet_red")
        nk.collider_circle(p.x, p.y, 0.36)
        nk.mark("SEAT", "court", p, a, seat_height=0.52)
    nk.collider_box(*(M @ V(0, 0.35, 0)).xy, 12.1, 8.8, yaw)
    nk.mark("PHOTO", "court_throne", M @ V(0, -7.2, 0), yaw + PI)


VALKYRIE = V(-18.5, 103.0, 0)
VALKYRIE_YAW = 0.6


def valkyrie_dais():
    """The guild swordswoman's corner: a greatsword with wings, shields and guild banners behind her mark."""
    yaw = VALKYRIE_YAW
    p = VALKYRIE
    nk.mark("MASCOT", "valkyrie", p, yaw, zone="court")
    # her ground medallion (flat, so the circle stays clear)
    nk.disc(3.9, p + V(0, 0, 0.046), "marble_dark")
    nk.disc(3.7, p + V(0, 0, 0.050), "marble")
    nk.disc(3.9, p + V(0, 0, 0.054), "gold", inner=3.74)
    nk.disc(2.2, p + V(0, 0, 0.054), "gold", inner=2.1)
    for i in range(8):
        a = i / 8 * TAU + yaw
        r = 3.45 if i % 2 == 0 else 2.8
        nk.add([p + V(math.cos(a - 0.17) * 1.0, math.sin(a - 0.17) * 1.0, 0.058),
                p + V(math.cos(a) * r, math.sin(a) * r, 0.058),
                p + V(math.cos(a + 0.17) * 1.0, math.sin(a + 0.17) * 1.0, 0.058)], [[0, 1, 2]],
               "gold" if i % 2 == 0 else "velvet_red")
    c = p - face_vec(yaw) * 6.4
    M = frame(c, yaw)
    nk.cyl(2.1, 0.3, c, "marble", seg=8, smooth=False)
    nk.cyl(1.55, 0.3, c + V(0, 0, 0.3), "marble", seg=8, smooth=False)
    for r, z in ((2.1, 0.29), (1.55, 0.59)):
        nk.torus(r, 0.045, c + V(0, 0, z), "gold", seg=8, sides=5)
    nk.cyl(0.72, 0.55, c + V(0, 0, 0.6), "marble_dark", seg=8, r2=0.55, smooth=False)
    nk.torus(0.56, 0.05, c + V(0, 0, 1.15), "gold", seg=8, sides=5)
    # the greatsword, point down
    loft([(0, 0, 1.05), (0, 0, 1.75), (0, 0, 3.2), (0, 0, 4.75)], [(0.02, 0.01), (0.3, 0.07), (0.34, 0.085), (0.4, 0.09)],
         "chrome", sides=4, M=M, side=(1, 0, 0), smooth=False)
    for s in (-1, 1):
        nk.tube([M @ V(0, s * 0.095, 1.8), M @ V(0, s * 0.1, 4.6)], 0.028, "gold", sides=4)
        for k in range(3):
            ico(M @ V(0, s * 0.11, 3.3 + k * 0.45), 0.055, "window_violet")
        loft([(0, 0, 4.85), (s * 0.5, 0, 4.78), (s * 0.95, 0, 4.9), (s * 1.12, 0, 5.2)],
             [(0.15, 0.17), (0.1, 0.12), (0.07, 0.08), (0.02, 0.02)], "gold", sides=6, M=M)
        ico(M @ V(s * 1.13, 0, 5.24), 0.09, "gold")
        # wings spreading from the guard
        for k in range(7):
            a = 0.12 + k * 0.17
            ln = 1.15 + k * 0.22
            base = (s * (0.3 + 0.06 * k), 0.12, 4.9 + 0.06 * k)
            tip = (s * (0.3 + ln * math.cos(a)), 0.16, 4.9 + ln * math.sin(a))
            mid = ((base[0] + tip[0]) / 2, 0.15, (base[2] + tip[2]) / 2 + 0.14)
            loft([base, mid, tip], [(0.04, 0.09), (0.035, 0.15), (0.004, 0.01)], "candy_white" if k % 2 == 0 else "gold",
                 sides=5, M=M, side=(0, 1, 0), caps=False)
        # shields on the lower step
        q = (s * 1.35, -1.1)
        circ = [(q[0] + 0.52 * math.cos(i / 16 * TAU), 0.85 + 0.52 * math.sin(i / 16 * TAU)) for i in range(16)]
        slab(circ, q[1] - 0.07, q[1] + 0.07, "velvet_red", M)
        nk.tube([M @ V(x, q[1] - 0.09, z) for x, z in circ], 0.05, "gold", sides=5, closed=True)
        star(q[0], 0.85, 0.3, "gold", M, y=q[1] - 0.08, points=4, inner=0.3)
        ico(M @ V(q[0], q[1] - 0.14, 0.85), 0.07, "chrome")
        b = c + right_vec(yaw) * (s * 2.9) - face_vec(yaw) * 0.4
        adults_banner(b.x, b.y, yaw, h=6.4, cloth="velvet_red" if s < 0 else "velvet_purple", text="The Sword Guild",
                      sub="Adults Only")
    nk.cyl(0.12, 0.9, M @ V(0, 0, 4.85), "velvet_red", seg=8)
    for k in range(5):
        nk.torus(0.125, 0.025, M @ V(0, 0, 4.95 + k * 0.18), "gold", seg=10, sides=4)
    nk.torus(0.24, 0.07, M @ V(0, 0, 5.97), "gold", seg=16, sides=6, rot=(PI / 2, 0, 0), yaw=yaw)
    ico(M @ V(0, 0, 5.97), 0.17, "window_violet")
    nk.box((2.3, 0.08, 0.34), M @ V(0, -2.02, 0.02), "velvet_red", yaw=yaw)
    nk.sign("The Guild Dais", M @ V(0, -2.08, 0.19), yaw, 2.2, 0.32, style="gold", sub="armour's costume. a yes gets engraved.")
    for s in (-1, 1):
        nk.prop("candelabra", M @ V(s * 1.1, 0.5, 0.6), yaw)
    nk.collider_circle(c.x, c.y, 2.15)
    nk.emitter("sparkle", c + V(0, 0, 4.8))
    nk.light(p + V(0, 0, 4.5), "#ffd9a8", 1.0, 12)
    nk.mark("PHOTO", "court_valkyrie", p + face_vec(yaw) * 3.2, yaw + PI)


def charm_steps():
    """Changing of the Charm: broad steps and a dais at the foot of the castle stair."""
    for i, (y0, h) in enumerate(((103.6, 0.3), (104.1, 0.6), (104.6, 0.9))):
        w = 17.0 - i * 0.7
        nk.box((w, 110.4 - y0, 0.3), (0, (y0 + 110.4) / 2, h - 0.3), "marble")
        nk.box((w, 0.07, 0.07), (0, y0 - 0.01, h - 0.09), "gold")
    nk.box((3.6, 5.6, 0.025), (0, 107.5, 0.9), "velvet_red")
    nk.box((3.6, 0.52, 0.025), (0, 104.35, 0.6), "velvet_red")
    nk.box((3.6, 0.52, 0.025), (0, 103.85, 0.3), "velvet_red")
    for a, r in ((0, 1.6), (0, 1.25)):
        nk.torus(r, 0.05, (0, 107.2, 0.94), "gold", seg=32, sides=4)
    star(0, 0, 1.15, "gold", frame((0, 107.2, 0.93)) @ Matrix.Rotation(PI / 2, 4, "X"), points=8)
    nk.collider_box(0, 107.0, 17.0, 6.9)
    for s in (-1, 1):
        # sentry pedestals with standards bearing the charm
        x = s * 9.1
        nk.box((1.3, 1.3, 1.4), (x, 104.6, 0), "marble", bevel=0.1)
        nk.box((1.5, 1.5, 0.14), (x, 104.6, 1.4), "gold")
        nk.cyl(0.07, 4.4, (x, 104.6, 1.5), "gold", seg=8)
        M = frame((x, 104.55, 0))
        nk.torus(0.62, 0.07, (x, 104.6, 6.4), "gold", seg=28, sides=6, rot=(PI / 2, 0, 0), arc=TAU * 0.82)
        star(0, 6.4, 0.34, "neon_gold", M)
        sheet(lambda u, v: (u * s * 1.5, 0.12 * math.sin(u * 5), 5.5 - v * 1.5 * (1 - 0.7 * u) - 0.25 * u),
              8, 2, "velvet_red", M)
        nk.collider_box(x, 104.6, 1.55, 1.55)
        for y in (105.6, 108.2):
            nk.prop("candelabra", (s * 7.0, y, 0.9), 0)
        nk.prop("flower_urn", (s * 6.6, 110.0, 0.9), 0)
        balustrade((s * 8.3, 105.6), (s * 8.3, 110.2), z=0.0)
        nk.collider_box(s * 8.35, 107.9, 0.45, 5.0)
    # a slim gilded arch behind the dais that frames the castle stair
    for s in (-1, 1):
        column(s * 5.6, 109.8, 5.6, r=0.24, z=0.9)
        garland((s * 5.6, 109.5, 6.4), (s * 1.6, 109.5, 9.0), 0.5, per_m=8)
    Ma = frame((0, 109.8, 0))
    for hs, rise, t in ((5.35, 2.9, 0.1), (5.85, 3.4, 0.07)):
        nk.tube([V(hs * math.cos(PI * i / 32), 109.8, 6.45 + rise * math.sin(PI * i / 32)) for i in range(33)], t,
                "gold", sides=5)
    for i in range(1, 16):
        a = PI * i / 16
        nk.torus(0.2, 0.03, (5.6 * math.cos(a), 109.8, 6.45 + 3.15 * math.sin(a)), "gold", seg=12, sides=4,
                 rot=(PI / 2, 0, 0))
    lights_on([V(5.2 * math.cos(PI * i / 40), 109.65, 6.4 + 2.7 * math.sin(PI * i / 40)) for i in range(41)], 0.42)
    crown(0, 9.95, 1.5, Ma)
    nk.cyl(0.015, 1.1, (0, 109.8, 8.2), "gold", seg=4)
    nk.torus(0.62, 0.08, (0, 109.8, 7.6), "neon_gold", seg=28, sides=6, rot=(PI / 2, 0, 0), arc=TAU * 0.8)
    star(0, 7.6, 0.3, "neon_gold", Ma)
    for s in (-1, 1):
        nk.collider_circle(s * 5.6, 109.8, 0.4)
    nk.mark("STAGE", "changing", (0, 106.8, 0.9), 0.0)
    nk.mark("SHOW", "changing", (0, 96.5, 0), PI)
    # the programme board
    for x, text, sub in ((-12.2, "Changing of the Charm", "castle steps · three volunteers · try not to preen"),
                         (12.2, "LOOK UP. THE TURRETS ARE PREENING.", "")):
        board(x, 105.4, -0.25 if x > 0 else 0.25, text, sub, w=3.2)


def board(x, y, yaw, text, sub="", w=2.8, h=0.95, style="gold", back="marble_dark"):
    """Free-standing gilt sign board."""
    M = frame((x, y, 0), yaw)
    for s in (-1, 1):
        nk.cyl(0.055, 2.55, M @ V(s * w / 2, 0, 0), "gold", seg=8)
        ico(M @ V(s * w / 2, 0, 2.68), 0.11, "gold")
        nk.collider_circle(*(M @ V(s * w / 2, 0, 0)).xy, 0.18)
    nk.box((w - 0.08, 0.1, h), M @ V(0, 0, 1.35), back, yaw=yaw)
    for yy in (-0.07, 0.07):
        nk.tube([M @ V(a, yy, b) for a, b in ((-w / 2, 1.35), (w / 2, 1.35), (w / 2, 1.35 + h), (-w / 2, 1.35 + h))],
                0.035, "gold", sides=4, closed=True)
    nk.sign(text, M @ V(0, -0.09, 1.35 + h / 2), yaw, w - 0.15, h - 0.08, style=style, sub=sub)
    nk.collider_box(x, y, w, 0.2, yaw)
    crown(0, 1.35 + h + 0.12, 0.45, M, y=0.0)


def build():
    nk.reset()
    paving()
    gate()

    # --- loggias east, west and north
    colonnade((-37.7, 84.5), (-37.7, 109.5), (1, 0))
    colonnade((37.7, 84.5), (37.7, 109.5), (-1, 0))
    colonnade((-34.5, 112.6), (-14.0, 112.6), (0, -1), bay=4.1)
    colonnade((14.0, 112.6), (34.5, 112.6), (0, -1), bay=4.1)
    for s in (-1, 1):
        pavilion(s * 37.2, 112.4, 2.3, 11.0)
        nk.collider_circle(s * 37.2, 112.4, 2.5)
        pavilion(s * 12.7, 113.4, 1.25, 9.0, roof="roof_purple")
        nk.collider_circle(s * 12.7, 113.4, 1.45)

    # --- marble flower boxes at the foot of the loggias
    for s in (-1, 1):
        for y in (87.0, 91.0, 97.0, 101.0, 105.0):
            if s < 0 and 87 <= y <= 101:
                continue
            nk.box((0.8, 2.6, 0.55), (s * 36.7, y, 0), "marble", bevel=0.08)
            nk.box((0.86, 2.66, 0.08), (s * 36.7, y, 0.55), "gold")
            for k in (-0.9, 0.0, 0.9):
                bush((s * 36.7, y + k, 0.7), 0.42, n=18, mats=("leaf", "blossom_pink", "cloth_white", "wisteria"), size=0.13)
        for x in ((30.0, 33.0) if s < 0 else (18.0, 22.0, 30.0, 33.0)):
            nk.box((2.4, 0.7, 0.55), (s * x, 111.5, 0), "marble", bevel=0.08)
            nk.box((2.46, 0.76, 0.08), (s * x, 111.5, 0.55), "gold")
            for k in (-0.8, 0.0, 0.8):
                bush((s * x + k, 111.5, 0.7), 0.4, n=18, mats=("leaf", "blossom_pink", "velvet_red"), size=0.13)
            nk.collider_box(s * x, 111.5, 2.5, 0.8)

    # --- mascot home, passport, fountains, carousel, throne, steps
    nk.mark("MASCOT", "knight", (0, 72, 0), 0.0, zone="court")
    lectern("court", -6.4, 76.2, 0.35)
    valkyrie_dais()
    for s in (-1, 1):
        fountain(s * 11.0, 85.0)
    carousel()
    throne()
    charm_steps()

    # --- shops and stalls
    for kind, name, x, yaw, g, accent, sub in (
            ("armoury", "Armoury Atelier", -30.05, PI / 2, "armour", "velvet_red", "arm the outfit. start a rumor."),
            ("voss_vow", "Varrow & Vow", 30.05, -PI / 2, "quills", "velvet_purple", "oaths in ink. wax with a grudge.")):
        lt_house("house_stone_grand", x, 76.5, yaw, 0.9)
        dress_shop(kind, name, x, 76.5, yaw, g, accent=accent, sub=sub, counters=((-3.3, 2.4), (3.3, 2.4)),
                   sign_z=3.4, sign_w=3.7, sign_out=0.85)
    stall("marble_kiosk", "Marble Kiosk", -20.0, 79.0, PI / 2, "tarts", sub="knight's cocoa judges your pear tart")
    stall("swan_step", "Swan Step", 19.5, 106.0, -0.55, "macarons", c1="velvet_pink",
          sub="rose macarons upstaging The Toast")
    stall("fountain_cups", "Fountain Cups", 15.0, 76.5, -PI / 2, "cups", c1="velvet_purple",
          sub="violet lemonade or a scheming bergamot")
    for s in (-1, 1):   # gilt swans flanking Swan Step
        p = V(19.5, 106.0, 0) + face_vec(-0.55) * 0.6 + right_vec(-0.55) * (s * 2.6)
        nk.box((0.9, 0.9, 0.55), p, "marble", bevel=0.08)
        swan(frame(p + V(0, 0, 0.5), -0.55 - PI / 2 + s * 0.5))
        nk.collider_circle(p.x, p.y, 0.65)

    # --- banners
    for s in (-1, 1):
        adults_banner(s * 7.4, 80.5, 0.0, cloth="velvet_red")
        adults_banner(s * 7.4, 98.5, 0.0, cloth="velvet_purple")
        nk.prop("banner", (s * 7.2, 89.5, 0), 0.0)
        nk.collider_circle(s * 7.2, 89.5, 0.25)
        for y in (73.0, 94.0, 101.5):
            pcircle("lamp", s * 7.5, y, 0.3)
    for y in (85.0, 103.0):
        adults_banner(-35.0, y, PI / 2, h=6.6, cloth="velvet_purple")
        adults_banner(35.0, y, -PI / 2, h=6.6, cloth="velvet_purple", text="THE BANNER ISN'T DECOR. IT'S CODE.", sub="and the law, in the same ink")

    # --- blossom everywhere
    for x, y, s in ((-30, 84.8, 1.1), (-33.5, 87, 1.0), (-33.5, 101.5, 1.1), (-29, 106.5, 1.25),
                    (-12.5, 110.4, 1.0), (12.5, 110, 1.0), (27, 107.5, 1.35), (33.5, 104, 1.2),
                    (34.2, 93, 1.15), (31.5, 84.6, 1.0), (-13.5, 70.2, 0.9), (13.0, 69.8, 0.9), (-27.0, 69.4, 1.0),
                    (27.0, 69.4, 1.0), (-24, 86.0, 0.95), (-14, 93.5, 0.9), (-33.5, 109, 1.1)):
        tree(x, y, "tree_blossom", s)
    for x, y in ((-10.8, 96.0), (10.8, 99.5), (-10.0, 78.0), (-22.5, 71.5), (22.5, 71.5),
                 (-35.2, 93.8), (35.2, 94.0), (-10.5, 105.0), (10.5, 105.0)):
        urn_tree(x, y)
    for x, y, yaw in ((-13.0, 89.6, PI / 2), (-35.0, 108.0, PI / 2), (24.5, 69.0, PI), (-24.5, 69.0, PI)):
        nk.prop("bench", (x, y, 0), yaw)
        nk.collider_box(x, y, 1.9, 0.7, yaw)
    # cafe corner south-west and south-east
    for x, y in ((-24.0, 83.6), (-14.5, 73.8), (22.0, 76.0), (20.2, 80.4), (29.0, 103.8)):
        pcircle("cafe_table", x, y, 0.55)
        for k in (0, 1, 2):
            a = k * TAU / 3 + x
            p = V(x + 0.95 * math.cos(a), y + 0.95 * math.sin(a), 0)
            gilt_chair(frame(p, a - PI / 2), "velvet_red" if x < 0 else "velvet_purple")
            nk.collider_circle(p.x, p.y, 0.3)
    for x, y in ((-21.4, 97.6), (-21.4, 90.4)):   # rope posts framing the throne approach
        for k in range(2):
            pcircle("rope_post", x + k * 1.8, y, 0.15)
        nk.tube(catenary((x, y, 0.95), (x + 1.8, y, 0.95), 0.18, 8), 0.035, "velvet_red", sides=5)

    # --- overhead garlands of light across the central walk
    for y in (80.5, 98.5):
        for drop, dz in ((1.0, 0.0), (1.5, -0.25)):
            lights_on(catenary((-7.4, y, 7.55 + dz), (7.4, y, 7.55 + dz), drop, 24), 0.55, 0.06)
    for s in (-1, 1):
        lights_on(catenary((s * 7.4, 80.5, 7.55), (s * 7.4, 98.5, 7.55), 1.6, 24), 0.6, 0.06)
        garland((s * 7.4, 80.5, 7.4), (s * 7.4, 98.5, 7.4), 2.0, mats=("wisteria", "blossom_pink", "leaf"), per_m=7)

    # --- signs and billboards
    board(-11.0, 72.2, 0.3, "CAPES SWISH. EXPLANATIONS DON'T.", w=2.9)
    board(11.0, 72.2, -0.3, "MARBLE FLIRTS. IT'S SLIPPERY.", "SURE STEPS. THE MARBLE KEEPS SCORE.", w=2.9)
    for x, y, yaw, art in ((-27.0, 110.55, 0.0, "poster_knight"), (27.0, 110.55, 0.0, "poster_astraea"),
                           (36.2, 100.0, -PI / 2, "zone_court")):
        w_, h_ = (4.2, 2.6) if art == "zone_court" else (2.8, 4.0)
        nk.billboard(art, (x, y, 3.2), yaw, w_, h_)
        M = frame((x, y, 0), yaw)
        nk.tube([M @ V(a, -0.02, b) for a, b in ((-w_ / 2 - 0.18, 3.2 - h_ / 2 - 0.18), (w_ / 2 + 0.18, 3.2 - h_ / 2 - 0.18),
                                                 (w_ / 2 + 0.18, 3.2 + h_ / 2 + 0.18), (-w_ / 2 - 0.18, 3.2 + h_ / 2 + 0.18))],
                0.09, "gold", sides=5, closed=True)
        lights_on([M @ V(-w_ / 2, -0.15, 3.2 + h_ / 2 + 0.35), M @ V(w_ / 2, -0.15, 3.2 + h_ / 2 + 0.35)], 0.35)
        for s in (-1, 1):
            nk.cyl(0.08, 3.2 - h_ / 2, M @ V(s * w_ * 0.4, 0.05, 0), "gold", seg=6)
        nk.collider_box(*(M @ V(0, 0.05, 0)).xy, w_ + 0.4, 0.35, yaw)

    # --- marks, atmosphere, lanes
    nk.mark("PHOTO", "court", (0, 79.5, 0), PI)
    nk.mark("PHOTO", "court_carousel", (12.4, 95.0, 0), math.atan2(24 - 12.4, -(92 - 95.0)))
    for pos, col, i, r in (((0, 70, 6), "#ffd39a", 1.6, 18), ((0, 88, 7.5), "#ffc477", 1.4, 18),
                           ((0, 106, 5), "#ffe0b0", 1.8, 16), ((24, 92, 4.4), "#ffbd6a", 2.0, 18),
                           ((14.5, 92, 5.5), "#ff9ad0", 0.8, 12), ((-22, 94, 6), "#ffc477", 1.8, 16),
                           ((-27, 94, 7.5), "#b98aff", 1.0, 12), ((-27.5, 76.5, 4), "#ffc477", 1.0, 12),
                           ((27.5, 76.5, 4), "#ffc477", 1.0, 12), ((-33, 106, 5), "#ff9ad0", 1.0, 14),
                           ((30, 106, 5), "#ff9ad0", 1.0, 14), ((-17, 80, 4), "#ffd39a", 0.9, 10),
                           ((24, 112, 5), "#ffc477", 1.0, 14)):
        nk.light(pos, col, i, r)
    for p in ((-29, 85, 4), (27, 106, 4.5), (-27, 106, 4.5), (0, 89, 7)):
        nk.emitter("petals", p)
    for p in ((24, 92, 6), (-29, 94, 4), (0, 72, 2.5), (0, 107, 2.5)):
        nk.emitter("sparkle", p)
    for p in ((-31, 104, 1.5), (31, 100, 1.5)):
        nk.emitter("fireflies", p)

    nk.path("lane_court_1", [(x, y, 0) for x, y in (
        (4.6, 69.6), (4.7, 77), (4.4, 85), (4.4, 94), (3.6, 100.5), (0, 101.6), (-3.6, 100.5), (-4.4, 94),
        (-4.4, 85), (-4.8, 74), (-4.8, 69.6), (-2.5, 66.7), (2.5, 66.7))], closed=True)
    nk.path("lane_court_2", [(x, y, 0) for x, y in (
        (-9.5, 75.2), (-12.6, 76.4), (-16.5, 76.5), (-16.5, 84), (-16.0, 90), (-17.0, 94), (-16.0, 99.0),
        (-11.5, 100.5), (-8.8, 94), (-8.6, 89), (-7.6, 85), (-8.5, 81), (-8.8, 77.5))], closed=True)
    nk.path("lane_court_3", [(x, y, 0) for x, y in (
        (9.4, 74), (11.6, 80.2), (14.3, 83.0), (14.35, 86.4), (12.6, 89.4), (12.0, 92), (12.6, 99), (15.5, 104), (10.8, 102.2),
        (9.0, 96), (8.8, 89.5), (7.8, 85.2), (8.3, 81))], closed=True)


VIEWS = [
    ((0, 46, 11), (0, 86, 5.5)),
    ((-6, 52, 46), (2, 92, 0)),
    ((10.5, 82.5, 5.2), (25, 93, 3.8)),
    ((-12, 85, 4.5), (-28, 95, 3.8)),
    ((-10.5, 93.0, 4.2), (-22, 108, 3.0)),
    ((-12, 86, 5.5), (-34, 75, 5.5)),
    ((1, 78, 2.2), (0, 110, 4.5)),
    ((17.6, 82.2, 2.5), (20.6, 86.0, 2.0)),
]

if __name__ == "__main__":
    build()
    finish("court", VIEWS)
