"""Hexwood Carnival: gothic carnival, haunted manor, the Violet Wheel, booths and the paper-star lawn.

Run: Blender -b --factory-startup --python-exit-code 1 -P build_hexwood.py [-- --no-preview]
Mark yaw conventions used here: SHOP / STALL / GAME yaw = the way the counter faces (toward the
customer); SHOW / PHOTO yaw = the way a person standing on the mark looks (toward the scene);
STAGE yaw = the way the performer faces.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk
from mathutils import Matrix, Vector

nk.reset()
rng = random.Random(1313)

PALE = nk.mat_def("hex_stone_pale", "#8e7da3", 0.8)
PORTAL = nk.mat_def("hex_portal", "#3a1766", 0.5, 0.0, "#6c2bd0", 1.1)
ROSEWIN = nk.mat_def("hex_window_rose", "#ff8fd6", 0.4, 0.0, "#e23c9c", 2.2)
PUMPKIN = nk.mat_def("hex_pumpkin", "#e8721c", 0.55, 0.0, "#ff6a0a", 1.1)

TAU = math.tau
PI = math.pi
EAST, NORTH, WEST, SOUTH = PI / 2, PI, -PI / 2, 0.0


def yaw_to(src, dst):
    """yaw that makes something at src face dst."""
    return math.atan2(dst[0] - src[0], -(dst[1] - src[1]))


_PHI = (1 + 5 ** 0.5) / 2
_ICO_V = [Vector(v).normalized() for v in (
    (-1, _PHI, 0), (1, _PHI, 0), (-1, -_PHI, 0), (1, -_PHI, 0), (0, -1, _PHI), (0, 1, _PHI),
    (0, -1, -_PHI), (0, 1, -_PHI), (_PHI, 0, -1), (_PHI, 0, 1), (-_PHI, 0, -1), (-_PHI, 0, 1))]
_ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
          (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
          (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
_OCT_V = [Vector(v) for v in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
_OCT_F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]


def bead(pos, r, mat="bulb", group=None):
    """A glowing bulb on a triangle budget."""
    V, T = (_ICO_V, _ICO_F) if r >= 0.065 else (_OCT_V, _OCT_F)
    c = Vector(pos)
    nk.add([c + v * r * (1.0 if r >= 0.065 else 1.15) for v in V], T, mat, group, True)


def bulbs(points, spacing=0.4, r=0.07, mat="bulb"):
    P = [Vector(p) for p in points]
    carry = 0.0
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        s = carry
        while s < L:
            bead(a.lerp(b, s / L), r, mat)
            s += spacing
        carry = s - L


class F:
    """Local frame: front faces local -Y, +X is the viewer's right."""

    def __init__(self, x, y, yaw=0.0, z=0.0):
        self.M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z")
        self.yaw = yaw

    def p(self, x, y, z=0.0):
        return self.M @ Vector((x, y, z))

    def box(self, size, pos, mat, yaw=0.0, group=None, rot=None, bevel=0.0):
        nk.box(size, self.p(*pos), mat, yaw=self.yaw + yaw, group=group, rot=rot, bevel=bevel)

    def cyl(self, r, h, pos, mat, seg=12, r2=None, caps=True, group=None, rot=None, yaw=0.0, smooth=True):
        nk.cyl(r, h, self.p(*pos), mat, seg=seg, r2=r2, caps=caps, group=group,
               yaw=self.yaw + yaw, rot=rot, smooth=smooth)

    def sphere(self, r, pos, mat, seg=10, rings=7, scale=(1, 1, 1), group=None):
        nk.sphere(r, self.p(*pos), mat, seg=seg, rings=rings, scale=scale, group=group)

    def torus(self, R, r, pos, mat, seg=20, sides=6, rot=None, yaw=0.0, arc=TAU, group=None):
        nk.torus(R, r, self.p(*pos), mat, seg=seg, sides=sides, rot=rot, yaw=self.yaw + yaw,
                 arc=arc, group=group)

    def tube(self, pts, r, mat, sides=5, closed=False, group=None):
        nk.tube([self.p(*q) for q in pts], r, mat, sides=sides, closed=closed, group=group)

    def add(self, verts, faces, mat, group=None, smooth=False):
        nk.add([self.p(*q) for q in verts], faces, mat, group, smooth)

    def bulbs(self, pts, spacing=0.4, r=0.07, mat="bulb"):
        bulbs([self.p(*q) for q in pts], spacing=spacing, r=r, mat=mat)

    def sign(self, text, pos, w, h, style="gothic", sub="", yaw=0.0):
        nk.sign(text, self.p(*pos), self.yaw + yaw, w, h, style=style, sub=sub)

    def collider(self, x, y, w, d, yaw=0.0):
        q = self.p(x, y)
        nk.collider_box(q.x, q.y, w, d, self.yaw + yaw)

    def circle(self, x, y, r):
        q = self.p(x, y)
        nk.collider_circle(q.x, q.y, r)

    def prop(self, name, pos, yaw=0.0, scale=1.0):
        nk.prop(name, self.p(*pos), self.yaw + yaw, scale=scale)


# LanternTown models (full detail), sizes from the catalogue the exporter writes
with open(os.path.join(nk.GLB_DIR, "lt", "catalog.json")) as _fh:
    LT = json.load(_fh)
_lt_tris = []


def lt(name, x, y, yaw=SOUTH):
    """Place a LanternTown model: (x, y) = footprint centre, with a matching collider."""
    c = LT[name]
    nk.building(name, (x, y, 0), yaw)
    nk.collider_box(x, y, c["width"], c["depth"], yaw)
    _lt_tris.append(c["tris"])


# ================================================================ shape helpers

def arch_pts(w, s, k=0.85, n=9):
    """Pointed arch from the right foot, over the apex, to the left foot: [(x, z)]."""
    R = k * w
    cx = w / 2 - R
    top = math.acos(-cx / R)
    right = [(cx + R * math.cos(top * i / n), s + R * math.sin(top * i / n)) for i in range(n + 1)]
    left = [(-x, z) for x, z in reversed(right)][1:]
    return [(w / 2, 0)] + right + left + [(-w / 2, 0)]


def apex(w, s, k=0.85):
    R = k * w
    return s + math.sqrt(R * R - (w / 2 - R) ** 2)


def slab(f, outline, y, depth, mat, x=0.0, z=0.0, group=None):
    """Extrude a counter-clockwise (x, z) outline from front plane y backwards by depth."""
    n = len(outline)
    verts = [(x + a, y, z + b) for a, b in outline] + [(x + a, y + depth, z + b) for a, b in outline]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    faces += [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
    f.add(verts, faces, mat, group)


def arch_panel(f, w, s, y, mat, x=0.0, z=0.0, depth=0.06, k=0.85, group=None):
    slab(f, arch_pts(w, s, k), y, depth, mat, x, z, group)


def arch_band(f, w, s, t, y, depth, mat, x=0.0, z=0.0, k=0.85, n=9, group=None):
    """Moulding of thickness t round a pointed opening of width w."""
    R = k * w
    cx = w / 2 - R
    inner = arch_pts(w, s, k, n)
    Ro = R + t
    top = math.acos(min(1.0, -cx / Ro))
    right = [(cx + Ro * math.cos(top * i / n), s + Ro * math.sin(top * i / n)) for i in range(n + 1)]
    outer = [(w / 2 + t, 0)] + right + [(-a, b) for a, b in reversed(right)][1:] + [(-w / 2 - t, 0)]
    m = len(inner)
    verts = []
    for yy in (y, y + depth):
        verts += [(x + a, yy, z + b) for a, b in inner] + [(x + a, yy, z + b) for a, b in outer]
    faces = []
    for i in range(m - 1):
        i0, o0, i1, o1 = 0, m, 2 * m, 3 * m
        faces.append([i0 + i, o0 + i, o0 + i + 1, i0 + i + 1])
        faces.append([i1 + i, i1 + i + 1, o1 + i + 1, o1 + i])
        faces.append([o0 + i, o1 + i, o1 + i + 1, o0 + i + 1])
        faces.append([i0 + i, i0 + i + 1, i1 + i + 1, i1 + i])
    f.add(verts, faces, mat, group)


def window(f, x, z, y, w, h, glow="window_violet", frame=PALE, k=0.9):
    """Gothic lancet: glowing pane, stone surround, mullions and sill. h = height to the apex."""
    s = max(0.2, h - (apex(w, 0, k)))
    arch_panel(f, w, s, y - 0.05, glow, x=x, z=z, k=k)
    arch_band(f, w, s, max(0.1, w * 0.11), y - 0.2, 0.2, frame, x=x, z=z, k=k, n=6)
    f.box((0.07, 0.08, h - 0.05), (x, y - 0.1, z), "iron")
    for zz in (s * 0.5, s):
        f.box((w, 0.08, 0.07), (x, y - 0.1, z + zz), "iron")
    f.box((w * 1.4, 0.32, 0.14), (x, y - 0.14, z - 0.14), frame)


def blob(pos, r, mat, tall=1.0):
    """8-triangle leaf / petal clump."""
    x, y, z = pos
    a = rng.random() * TAU
    c, s = math.cos(a) * r, math.sin(a) * r
    nk.add([(x + c, y + s, z), (x - s, y + c, z), (x - c, y - s, z), (x + s, y - c, z),
            (x, y, z + r * tall), (x, y, z - r * tall)],
           [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]], mat)


def wisteria(pos, length=1.1, width=0.28):
    """A drooping raceme hanging from pos."""
    x, y, z = pos
    n = int(7 + length * 6)
    mat = "wisteria" if rng.random() > 0.18 else "blossom_pink"
    for i in range(n):
        t = i / n
        w = width * (1 - t * 0.8)
        blob((x + rng.uniform(-w, w) * 0.6, y + rng.uniform(-w, w) * 0.6, z - t * length),
             0.06 + 0.11 * (1 - t), mat, tall=1.3)
    for _ in range(4):
        blob((x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3), z + rng.uniform(-0.05, 0.15)),
             0.2, "leaf", tall=0.7)


def vine(pts, per_m=14, spread=0.28, bloom="candy_red", bloom_share=0.3):
    """Climbing roses along a world-space polyline."""
    P = [Vector(p) for p in pts]
    for a, b in zip(P, P[1:]):
        n = int((b - a).length * per_m)
        for _ in range(n):
            q = a.lerp(b, rng.random()) + Vector([rng.uniform(-spread, spread) for _ in range(3)])
            if rng.random() < bloom_share:
                blob(q, rng.uniform(0.08, 0.14), bloom, tall=0.9)
            else:
                blob(q, rng.uniform(0.1, 0.19), "leaf", tall=0.6)


def star(f, pos, r, mat, thick=0.05, spin=0.0, group=None):
    """Upright five-point star facing local -Y."""
    pts = []
    for i in range(10):
        a = PI / 2 + i * PI / 5 + spin
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    x, y, z = pos
    n = 10
    verts = [(x + a, y, z + b) for a, b in pts] + [(x + a, y + thick, z + b) for a, b in pts]
    verts += [(x, y - thick, z), (x, y + thick * 2, z)]
    faces = [[20, i, (i + 1) % n] for i in range(n)]
    faces += [[21, n + (i + 1) % n, n + i] for i in range(n)]
    faces += [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
    f.add(verts, faces, mat, group)


def crescent(f, pos, r, mat, depth=0.25, n=16):
    """Crescent moon, bulge to the left, upright facing -Y."""
    outer = [(r * math.cos(a), r * math.sin(a)) for a in
             [PI * 0.33 + (PI * 1.34) * i / n for i in range(n + 1)]]
    p0, p1 = outer[0], outer[-1]
    mid_x = r * 0.38
    inner = []
    for i in range(n + 1):
        t = i / n
        z = p1[1] + (p0[1] - p1[1]) * t
        bow = math.sin(PI * t)
        inner.append((p0[0] + (-mid_x - p0[0]) * bow, z))
    x, y, z = pos
    m = n + 1
    verts = [(x + a, y, z + b) for a, b in outer] + [(x + a, y, z + b) for a, b in reversed(inner)]
    verts += [(a, b + depth, c) for a, b, c in verts]
    faces = []
    for i in range(n):
        o0, o1, i0, i1 = i, i + 1, m + i, m + i + 1
        faces.append([o0, i0, i1, o1])
        faces.append([2 * m + o0, 2 * m + o1, 2 * m + i1, 2 * m + i0])
        faces.append([o0, o1, 2 * m + o1, 2 * m + o0])
        faces.append([i0, 2 * m + i0, 2 * m + i1, i1])
    f.add(verts, faces, mat)


def pumpkin(x, y, z, r, yaw=EAST, glow_face=True):
    """Jack-o-lantern: ribbed glowing gourd with a carved grin, base at z."""
    seg, rings = 12, 6
    verts = [(0, 0, 0)]
    for j in range(1, rings):
        a = -PI / 2 + PI * j / rings
        for i in range(seg):
            t = i / seg * TAU
            rr = r * (1.0 if i % 2 == 0 else 0.86) * math.cos(a)
            verts.append((rr * math.cos(t), rr * math.sin(t), r * 0.8 * (math.sin(a) + 1)))
    verts.append((0, 0, r * 1.5))
    top = len(verts) - 1
    faces = [[0, 1 + (i + 1) % seg, 1 + i] for i in range(seg)]
    for j in range(rings - 2):
        a, b = 1 + j * seg, 1 + (j + 1) * seg
        faces += [[a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i] for i in range(seg)]
    last = 1 + (rings - 2) * seg
    faces += [[last + i, last + (i + 1) % seg, top] for i in range(seg)]
    f = F(x, y, yaw, z)
    f.add(verts, faces, PUMPKIN)
    f.cyl(r * 0.12, r * 0.4, (0, 0, r * 1.45), "wood_dark", seg=6, rot=(0.25, 0.2, 0))
    if glow_face:
        y0 = -r * 1.03
        for s in (-1, 1):
            f.add([(s * r * 0.15, y0, r * 0.9), (s * r * 0.55, y0 + r * 0.14, r * 0.92),
                   (s * r * 0.32, y0 + r * 0.04, r * 1.18)], [[0, 1, 2]], "bulb")
        grin = [(-0.55, 0.62), (-0.3, 0.42), (-0.12, 0.55), (0, 0.38), (0.12, 0.55), (0.3, 0.42),
                (0.55, 0.62), (0.28, 0.24), (0, 0.18), (-0.28, 0.24)]
        f.add([(a * r, y0 + abs(a) * r * 0.22 - 0.01, b * r) for a, b in grin],
              [list(range(len(grin)))], "bulb")


def lantern(pos, s=1.0, glow="window_warm", chain=0.0):
    """Wrought-iron lantern; pos = bottom of the cage."""
    x, y, z = pos
    nk.cyl(0.16 * s, 0.4 * s, (x, y, z + 0.06 * s), glow, seg=6, r2=0.22 * s, smooth=False)
    for i in range(4):
        a = i * PI / 2 + PI / 4
        c, d = math.cos(a), math.sin(a)
        nk.tube([(x + c * 0.18 * s, y + d * 0.18 * s, z + 0.04 * s),
                 (x + c * 0.24 * s, y + d * 0.24 * s, z + 0.47 * s)], 0.018 * s, "iron", sides=4)
    nk.cyl(0.3 * s, 0.22 * s, (x, y, z + 0.46 * s), "iron", seg=6, r2=0.04 * s, smooth=False)
    nk.cyl(0.2 * s, 0.06 * s, (x, y, z), "iron", seg=6, smooth=False)
    nk.sphere(0.05 * s, (x, y, z + 0.72 * s), "gold", seg=6, rings=4)
    if chain > 0:
        nk.tube([(x, y, z + 0.72 * s), (x, y, z + 0.72 * s + chain)], 0.015, "iron", sides=3)


def railing(a, b, h=1.5, step=0.28, collide=True):
    """Spiked wrought-iron railing from a to b (world x, y)."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    L = d.length
    yaw = math.atan2(d.y, d.x)
    n = max(2, int(L / step))
    for i in range(n + 1):
        q = a + d * (i / n)
        tall = h + (0.12 if i % 2 == 0 else -0.08)
        nk.box((0.045, 0.045, tall), q, "iron", yaw=yaw)
        nk.cyl(0.06, 0.18, q + Vector((0, 0, tall)), "iron", seg=4, r2=0, caps=False, smooth=False)
    mid = a + d * 0.5
    for z in (0.25, h - 0.28):
        nk.box((L, 0.06, 0.06), (mid.x, mid.y, z), "iron", yaw=yaw)
    for i in range(int(L / 1.1)):
        q = a + d * ((i + 0.5) * 1.1 / L)
        nk.torus(0.17, 0.018, (q.x, q.y, h * 0.55), "iron", seg=10, sides=3, rot=(PI / 2, 0, 0), yaw=yaw)
    for q in (a, b):
        nk.box((0.18, 0.18, h + 0.25), q, "iron")
        nk.sphere(0.13, q + Vector((0, 0, h + 0.36)), "gold", seg=8, rings=5)
    if collide:
        nk.collider_box(mid.x, mid.y, L, 0.3, yaw)


def gargoyle(f, pos, s=1.0, yaw=0.0):
    """Crouching winged grotesque facing local -Y; pos = top of its perch."""
    q = f.p(*pos)
    g = F(q.x, q.y, f.yaw + yaw, q.z)
    g.box((1.0 * s, 1.1 * s, 0.18 * s), (0, 0, 0), PALE, bevel=0.05)
    g.sphere(0.4 * s, (0, 0.08 * s, 0.68 * s), PALE, scale=(0.95, 0.9, 1.15))
    for k in (-1, 1):
        g.sphere(0.27 * s, (k * 0.3 * s, 0.15 * s, 0.45 * s), PALE, seg=8, rings=6, scale=(0.8, 1.1, 1))
        g.tube([(k * 0.24 * s, -0.1 * s, 0.85 * s), (k * 0.27 * s, -0.4 * s, 0.55 * s),
                (k * 0.2 * s, -0.44 * s, 0.2 * s)], 0.09 * s, PALE)
        g.sphere(0.11 * s, (k * 0.2 * s, -0.5 * s, 0.24 * s), PALE, seg=7, rings=5, scale=(1, 1.3, 0.7))
        wing = [(0.2, 0.7), (0.75, 0.75), (0.62, 1.0), (1.15, 1.2), (0.9, 1.35), (1.2, 1.9),
                (0.65, 1.72), (0.2, 1.15)]
        pts = [(k * a * s, (0.22 + a * 0.22) * s, b * s) for a, b in wing]
        n = len(pts)
        verts = pts + [(a, b + 0.06 * s, c) for a, b, c in pts]
        faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
        faces += [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
        g.add(verts, faces, PALE)
        g.tube([pts[0], pts[7], pts[5]], 0.05 * s, PALE, sides=4)
        g.cyl(0.07 * s, 0.3 * s, (k * 0.17 * s, -0.2 * s, 1.38 * s), PALE, seg=6, r2=0,
              rot=(-0.2, k * 0.45, 0))
        g.sphere(0.04 * s, (k * 0.11 * s, -0.49 * s, 1.27 * s), "neon_violet", seg=6, rings=4)
    g.sphere(0.27 * s, (0, -0.24 * s, 1.2 * s), PALE, seg=10, rings=7)
    g.box((0.24 * s, 0.22 * s, 0.14 * s), (0, -0.46 * s, 1.02 * s), PALE, bevel=0.04)
    g.tube([(0, 0.4 * s, 0.5 * s), (0.35 * s, 0.6 * s, 0.25 * s), (0.55 * s, 0.2 * s, 0.18 * s)],
           0.06 * s, PALE)


def spire(f, pos, r, h, mat="roof_purple", seg=8, finial=True):
    f.cyl(r * 1.15, 0.22, pos, PALE, seg=seg, smooth=False)
    x, y, z = pos
    f.cyl(r, h, (x, y, z + 0.22), mat, seg=seg, r2=0, smooth=False)
    if finial:
        f.cyl(0.05, 1.1, (x, y, z + h), "iron", seg=4)
        f.sphere(0.17, (x, y, z + h + 0.35), "gold", seg=8, rings=5)
        f.cyl(0.08, 0.5, (x, y, z + h + 1.05), "gold", seg=4, r2=0)


def balustrade(f, x0, x1, y, z, mat=PALE):
    L = x1 - x0
    f.box((L, 0.34, 0.14), ((x0 + x1) / 2, y, z), mat)
    f.box((L, 0.34, 0.14), ((x0 + x1) / 2, y, z + 0.82), mat)
    n = int(L / 0.5)
    for i in range(n + 1):
        x = x0 + L * i / n
        f.cyl(0.09, 0.7, (x, y, z + 0.12), mat, seg=6, r2=0.06, caps=False)


def pinnacle(f, x, y, z, s=1.0):
    f.box((0.7 * s, 0.7 * s, 1.1 * s), (x, y, z), PALE)
    f.box((0.9 * s, 0.9 * s, 0.14 * s), (x, y, z + 1.1 * s), PALE)
    f.cyl(0.45 * s, 2.0 * s, (x, y, z + 1.24 * s), "stone_gothic", seg=4, r2=0, yaw=PI / 4, smooth=False)
    f.sphere(0.1 * s, (x, y, z + 3.3 * s), "gold", seg=6, rings=4)


def stripes_cone(f, rings, mats, seg, group=None):
    """Concave striped canopy: rings = [(radius, z)] bottom to top; wedges alternate mats."""
    for i in range(seg):
        a0, a1 = i / seg * TAU, (i + 1) / seg * TAU
        verts = []
        for r, z in rings:
            verts += [(r * math.cos(a0), r * math.sin(a0), z), (r * math.cos(a1), r * math.sin(a1), z)]
        faces = [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2] for k in range(len(rings) - 1)]
        f.add(verts, faces, mats[i % len(mats)], group)


def tent(x, y, r, wall_h, roof_h, mats=("velvet_red", "cloth_white"), yaw=SOUTH, seg=16,
         flag="velvet_pink", glow=True):
    """Round striped carnival tent with scalloped eaves, bulbs and a lit open flap."""
    f = F(x, y, yaw)
    step = TAU / seg
    off = -PI / 2 - step / 2  # a panel centred on local -Y
    for i in range(seg):
        a0, a1 = off + i * step, off + (i + 1) * step
        p0 = (r * math.cos(a0), r * math.sin(a0))
        p1 = (r * math.cos(a1), r * math.sin(a1))
        if i != 0:
            am = (a0 + a1) / 2
            pm = (r * 1.03 * math.cos(am), r * 1.03 * math.sin(am))
            f.add([(*p0, 0), (*pm, 0), (*p1, 0), (*p1, wall_h), (*pm, wall_h), (*p0, wall_h)],
                  [[0, 1, 4, 5], [1, 2, 3, 4]], mats[i % len(mats)])
            f.cyl(0.045, wall_h, (*p0, 0), "gold", seg=5)
        e0 = (r * 1.14 * math.cos(a0), r * 1.14 * math.sin(a0))
        e1 = (r * 1.14 * math.cos(a1), r * 1.14 * math.sin(a1))
        pts = [(e0[0] + (e1[0] - e0[0]) * t, e0[1] + (e1[1] - e0[1]) * t) for t in (0, 0.25, 0.5, 0.75, 1)]
        drop = (0.15, 0.45, 0.6, 0.45, 0.15)
        verts = [(a, b, wall_h + 0.02) for a, b in pts] + [(a, b, wall_h - d) for (a, b), d in zip(pts, drop)]
        f.add(verts, [[k, k + 5, k + 6, k + 1] for k in range(4)], mats[(i + 1) % len(mats)])
        f.sphere(0.09, (*e0, wall_h - 0.18), "gold", seg=6, rings=4)
    stripes_cone(f, [(r * 1.14, wall_h), (r * 0.72, wall_h + roof_h * 0.26),
                     (r * 0.36, wall_h + roof_h * 0.6), (0.12, wall_h + roof_h)], mats, seg)
    for i in range(0, seg, 2):
        a = off + i * step
        f.tube([(rr * math.cos(a), rr * math.sin(a), zz + 0.04) for rr, zz in
                [(r * 1.14, wall_h), (r * 0.72, wall_h + roof_h * 0.26),
                 (r * 0.36, wall_h + roof_h * 0.6), (0.12, wall_h + roof_h)]], 0.045, "gold", sides=4)
    ring = [(r * 1.16 * math.cos(off + i / 48 * TAU), r * 1.16 * math.sin(off + i / 48 * TAU), wall_h + 0.06)
            for i in range(49)]
    f.bulbs(ring, spacing=0.48, r=0.085)
    # doorway: dark inside, warm lantern, tied-back flaps
    half = r * math.sin(step / 2)
    inner = -r * math.cos(step / 2)
    if glow:
        f.box((half * 2, 0.1, wall_h), (0, inner + 1.0, 0), "window_warm")
        f.box((half * 1.2, 0.1, wall_h * 0.82), (0, inner + 0.9, 0), "black")
    for s in (-1, 1):
        f.add([(s * half, inner - 0.05, wall_h), (s * 0.05, inner - 0.1, wall_h),
               (s * half * 0.72, inner - 0.2, wall_h * 0.5), (s * half * 1.05, inner - 0.08, wall_h * 0.5)],
              [[0, 1, 2, 3]], "velvet_purple")
        f.add([(s * half * 1.05, inner - 0.08, wall_h * 0.5), (s * half * 0.72, inner - 0.2, wall_h * 0.5),
               (s * half * 0.8, inner - 0.12, 0), (s * half * 1.08, inner - 0.05, 0)],
              [[0, 1, 2, 3]], "velvet_purple")
        f.sphere(0.14, (s * half * 0.9, inner - 0.2, wall_h * 0.5), "gold", seg=8, rings=5)
    top = wall_h + roof_h
    f.cyl(0.07, 1.8, (0, 0, top - 0.1), "gold", seg=6)
    f.sphere(0.2, (0, 0, top + 1.75), "gold", seg=8, rings=6)
    f.add([(0, 0, top + 1.5), (1.7, 0.15, top + 1.2), (0, 0, top + 0.9)], [[0, 1, 2]], flag)
    nk.collider_circle(x, y, r + 0.25)


def plush(f, pos, r, body="plush_black", accent="plush_pink", kind=0):
    """Squishy prize: kind 0 cat, 1 bunny, 2 bat-imp."""
    x, y, z = pos
    f.sphere(r * 0.7, (x, y, z + r * 0.6), body, seg=8, rings=6, scale=(1, 0.9, 1))
    hz = z + r * 1.7
    f.sphere(r, (x, y, hz), body, seg=10, rings=6, scale=(1.08, 0.92, 0.92))
    for s in (-1, 1):
        if kind == 1:
            f.sphere(r * 0.3, (x + s * r * 0.45, y, hz + r * 1.3), body, seg=6, rings=5, scale=(0.8, 0.6, 2.4))
        else:
            f.cyl(r * 0.38, r * 0.75, (x + s * r * 0.6, y, hz + r * 0.55), body, seg=6, r2=0,
                  rot=(0, s * 0.4, 0))
        if kind == 2:
            f.add([(x + s * r * 0.6, y + r * 0.2, z + r), (x + s * r * 2.0, y + r * 0.2, z + r * 1.6),
                   (x + s * r * 1.5, y + r * 0.2, z + r * 0.9), (x + s * r * 1.7, y + r * 0.2, z + r * 0.4)],
                  [[0, 1, 2], [0, 2, 3]], accent)
        f.sphere(r * 0.2, (x + s * r * 0.36, y - r * 0.82, hz + r * 0.08), "candy_white", seg=6, rings=3)
        f.sphere(r * 0.11, (x + s * r * 0.34, y - r * 1.0, hz + r * 0.07), "black", seg=4, rings=3)
        f.sphere(r * 0.24, (x + s * r * 0.45, y, z + r * 0.15), body, seg=6, rings=4)
    f.sphere(r * 0.34, (x, y - r * 0.78, hz - r * 0.32), accent, seg=7, rings=5, scale=(1.2, 0.7, 0.75))
    heart(f, (x, y - r * 0.72, z + r * 0.62), r * 0.42, "velvet_pink")


def heart(f, pos, s, mat, depth=0.06):
    pts = []
    for i in range(14):
        t = i / 14 * TAU
        px = 16 * math.sin(t) ** 3
        pz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((-px / 17 * s, pz / 17 * s))
    x, y, z = pos
    slab(f, pts, y - depth, depth, mat, x=x, z=z)


def lectern(x, y, yaw):
    """Gold passport podium."""
    f = F(x, y, yaw)
    f.cyl(0.34, 0.12, (0, 0, 0), "gold", seg=10)
    f.cyl(0.11, 0.9, (0, 0, 0.12), "gold", seg=8, r2=0.08)
    f.sphere(0.13, (0, 0, 0.6), "gold", seg=8, rings=5)
    f.box((0.66, 0.48, 0.07), (0, 0, 1.03), "gold", rot=(0.4, 0, 0))
    f.box((0.52, 0.36, 0.05), (0, -0.03, 1.09), "cloth_white", rot=(0.4, 0, 0))
    star(f, (0, 0.28, 1.5), 0.17, "neon_gold")
    f.circle(0, 0, 0.36)
    nk.mark("STAMP", "hexwood", (x, y, 0), yaw)


# ================================================================ ground

def poly(pts, z, mat):
    nk.add([(x, y, z) for x, y in pts], [list(range(len(pts)))], mat)


def ground():
    poly([(-165, -30), (-68, -30), (-68, 90), (-165, 90)], 0.015, "grass")
    poly([(-123, -26), (-68, -26), (-68, 62), (-76, 68), (-122, 68), (-123, 42)], 0.024, "cobble")
    nk.road([(-123, -8), (-132, -8)], 6.0, "cobble", z=0.03)
    nk.road([(-110, 0), (-118, -6), (-123, -8)], 6.0, "cobble", z=0.032)
    nk.road([(-112, 44), (-122, 48), (-128, 50)], 6.0, "cobble", z=0.033)
    nk.road([(-114, 66), (-130, 68), (-140, 62), (-129, 55)], 4.0, "cobble", z=0.034)
    nk.road([(-108, 14), (-124, 18), (-132, 17)], 4.5, "cobble", z=0.035)
    nk.road([(-92, 64), (-94, 78)], 3.6, "cobble", z=0.036)
    nk.road([(-151, 18.5), (-146, 24), (-132, 18)], 3.0, "cobble", z=0.037)
    # ferris deck and the main walk
    poly([(-134, 38), (-126, 38), (-126, 62), (-134, 62)], 0.045, "wood")
    nk.road([(-68, 0), (-100, 0)], 8.0, "plaza_stone", z=0.04)
    nk.road([(-68, 3.8), (-100, 3.8)], 0.25, "gold", z=0.05)
    nk.road([(-68, -3.8), (-100, -3.8)], 0.25, "gold", z=0.05)
    for c, r in (((-101, 2), 8.5), ((-82, 22), 5.0), ((-132, 17), 6.0), ((-88, 43), 5.5)):
        nk.disc(r, (c[0], c[1], 0.042), "plaza_stone", seg=32)
        nk.disc(r - 0.3, (c[0], c[1], 0.048), "stone_gothic", seg=32, inner=r - 0.75)
        nk.disc(r * 0.45, (c[0], c[1], 0.048), "stone_gothic", seg=24, inner=r * 0.45 - 0.2)
    for cx, cy, r in ((-101, 2, 2.6), (-82, 22, 2.3)):
        pts = []
        for i in range(10):
            a = PI / 2 + i * PI / 5
            rr = r if i % 2 == 0 else r * 0.42
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        poly(pts, 0.052, "gold")


# ================================================================ entrance arch

def entrance():
    f = F(-72, 0, EAST)  # local x runs north
    for s in (-1, 1):
        x = s * 5.4
        f.box((1.5, 1.5, 0.7), (x, 0, 0), "stone_gothic", bevel=0.1)
        f.box((1.1, 1.1, 5.4), (x, 0, 0.7), "stone_gothic", bevel=0.12)
        f.box((1.5, 1.5, 0.3), (x, 0, 6.1), PALE)
        for dx in (-0.62, 0.62):
            f.tube([(x + dx, -0.62, 0.7), (x + dx, -0.62, 6.1)], 0.06, "gold")
        gargoyle(f, (x, 0, 6.4), 0.85, yaw=s * 0.25)
        f.collider(x, 0, 1.5, 1.5)
        for yy in (-0.9, 0.9):
            lantern(f.p(x - s * 0.3, yy, 3.8), 1.1, chain=0.35)
            f.tube([(x - s * 0.3, yy * 0.55, 5.1), (x - s * 0.3, yy, 4.95)], 0.05, "iron")
        for yy in (-0.9,):
            q = f.p(x + s * 0.15, yy - 0.25, 0)
            pumpkin(q.x, q.y, 0, 0.42, EAST - s * 0.3)
        vine([f.p(x, -0.68, 0.7), f.p(x - s * 0.5, -0.7, 3.2), f.p(x + s * 0.1, -0.68, 6.0)],
             per_m=12, spread=0.24, bloom="candy_red")
    # double wrought-iron arch
    for yy in (-0.35, 0.35):
        for rise, base in ((4.2, 6.2), (3.1, 5.7)):
            pts = [(5.2 * math.cos(PI * i / 28), yy, base + rise * math.sin(PI * i / 28) ** 0.85)
                   for i in range(29)]
            f.tube(pts, 0.1 if rise > 4 else 0.07, "iron" if rise > 4 else "gold")
        for i in range(2, 27, 2):
            a = PI * i / 28
            f.tube([(5.2 * math.cos(a), yy, 5.7 + 3.1 * math.sin(a) ** 0.85),
                    (5.2 * math.cos(a), yy, 6.2 + 4.2 * math.sin(a) ** 0.85)], 0.035, "iron", sides=4)
            f.torus(0.24, 0.025, (5.2 * math.cos(a), yy, 5.98 + 3.65 * math.sin(a) ** 0.85), "iron",
                    seg=10, sides=3, rot=(PI / 2, 0, 0))
    f.bulbs([(5.2 * math.cos(PI * i / 28), -0.5, 6.25 + 4.25 * math.sin(PI * i / 28) ** 0.85)
             for i in range(29)], spacing=0.55, r=0.09)
    for i in range(1, 28):
        a = PI * i / 28
        x = 5.2 * math.cos(a)
        z = 5.75 + 3.1 * math.sin(a) ** 0.85
        if abs(x) < 3.6:
            wisteria(f.p(x, rng.uniform(-0.2, 0.2), z + 0.25), length=0.25, width=0.22)
        else:
            wisteria(f.p(x, rng.uniform(-0.3, 0.3), z), length=0.9 + rng.random() * 1.1)
    star(f, (0, 0, 11.4), 0.8, "neon_gold")
    crescent(f, (0, -0.05, 11.4), 1.35, "neon_violet", depth=0.15)
    # sign boards hang under the crown
    for s, yy in ((0.0, -0.55), (PI, 0.55)):
        f.sign("Hexwood Carnival", (0, yy * 0.4, 6.95), 6.2, 2.1, style="gothic",
               sub="Black iron in a wisteria scandal", yaw=s)
    f.box((6.6, 0.3, 2.4), (0, 0, 5.75), "velvet_purple")
    for dx in (-3.35, 3.35):
        f.box((0.14, 0.42, 2.6), (dx, 0, 5.65), "gold")
        f.tube([(dx * 0.85, 0, 8.2), (dx * 0.85, 0, 8.55)], 0.035, "gold", sides=4)
    for zz in (5.65, 8.15):
        f.box((6.8, 0.42, 0.12), (0, 0, zz), "gold")
    bulbs([f.p(x, -0.26, 5.6) for x in (-3.4, 3.4)], spacing=0.36, r=0.08)
    for s in (-1, 1):
        nk.prop("banner", f.p(s * 7.6, -0.2, 0), EAST)
    f.sign("WISTERIA CLIMBS. A STROLL IS PLENTY WICKED.", (-5.4, -0.8, 2.3), 1.9, 0.9, style="wood")
    nk.light((-71, 0, 6.5), "#ffc477", 1.3, 16)


# ================================================================ manor

def tower(f, x, y, r, h, roof_h, glow):
    f.cyl(r + 0.35, 1.1, (x, y, 0), PALE, seg=8, smooth=False, yaw=PI / 8)
    f.cyl(r, h, (x, y, 0), "stone_gothic", seg=8, smooth=False, yaw=PI / 8)
    for z in (6.0, 11.4, h - 0.4):
        f.cyl(r + 0.22, 0.28, (x, y, z), PALE, seg=8, smooth=False, yaw=PI / 8)
    a = r * math.cos(PI / 8)
    for side in (0.0, -PI / 4, PI / 4, PI / 2 if x > 0 else -PI / 2):
        g = F(*f.p(x, y).to_2d(), f.yaw + side)
        for k, (z, hh) in enumerate(((2.0, 2.9), (7.2, 3.0), (12.6, 2.8))):
            if z + hh > h - 0.8:
                continue
            window(g, 0, z, -a, 1.0, hh, glow=glow if k != 1 else ROSEWIN)
    for i in range(8):
        ang = i * PI / 4 + PI / 8 + PI / 8
        f.cyl(0.16, 1.3, (x + r * math.cos(ang), y + r * math.sin(ang), h - 0.1), PALE, seg=4, r2=0,
              smooth=False)
    spire(f, (x, y, h), r + 0.25, roof_h)
    f.circle(x, y, r + 0.45)


def manor():
    f = F(-132, -8, EAST)  # origin = front centre of the gatehouse; local +x = north
    # main hall
    f.box((19, 8.5, 11.5), (0, 6.8, 0), "stone_gothic")
    f.box((19.4, 8.9, 0.9), (0, 6.8, 0), PALE)
    for z in (5.9, 11.3):
        f.box((19.4, 8.9, 0.3), (0, 6.8, z), PALE)
    nk.gable_roof(19, 8.5, 7.0, f.p(0, 6.8, 11.6), "roof_purple", yaw=f.yaw, overhang=0.35)
    for i in range(33):
        f.cyl(0.09, 0.7, (-9.3 + i * 0.58, 6.8, 18.55), "iron", seg=4, r2=0)
    f.box((19, 0.12, 0.12), (0, 6.8, 18.7), "iron")
    front = 6.8 - 4.25
    for s in (-1, 1):
        for i, x in enumerate((6.7, 8.5)):
            window(f, s * x, 1.5, front, 1.1, 3.4, glow="window_violet" if (i + s) % 2 else ROSEWIN)
            window(f, s * x, 7.1, front, 1.1, 3.4, glow=ROSEWIN if i == 0 and s < 0 else "window_violet")
        for x in (5.7, 7.6, 9.4):
            f.box((0.4, 0.6, 11.3), (s * x, front - 0.1, 0), "stone_gothic")
            pinnacle(f, s * x, front - 0.1, 11.4, 0.7)
        balustrade(f, min(s * 5.2, s * 9.4), max(s * 5.2, s * 9.4), front - 0.2, 11.55)
        # dormer
        f.box((2.0, 2.4, 2.2), (s * 7.4, front + 1.8, 12.6), "stone_gothic")
        nk.gable_roof(2.6, 2.0, 1.7, f.p(s * 7.4, front + 1.8, 14.8), "roof_purple", yaw=f.yaw + PI / 2)
        window(f, s * 7.4, 12.9, front + 0.6, 0.9, 1.8)
        # chimneys
        f.box((0.9, 0.9, 5.0), (s * 4.6, 8.6, 15.0), "stone_gothic")
        f.box((1.2, 1.2, 0.35), (s * 4.6, 8.6, 20.0), PALE)
    # gatehouse
    f.box((10.2, 3.2, 14.2), (0, 1.9, 0), "stone_gothic")
    f.box((10.6, 3.6, 0.35), (0, 1.9, 14.1), PALE)
    gable = [(-5.1, 0), (5.1, 0), (0, 6.4)]
    slab(f, gable, 0.3, 3.0, "stone_gothic", z=14.4)
    for s in (-1, 1):
        f.tube([(s * 5.45, 0.15, 14.4), (0, 0.15, 21.25)], 0.24, PALE, sides=6)
        f.add([(s * 5.4, 0.35, 14.45), (0, 0.35, 21.2), (0, 3.9, 21.2), (s * 5.4, 3.9, 14.45)],
              [[0, 1, 2, 3]], "roof_purple")
        for t in (0.2, 0.4, 0.6, 0.8):
            f.sphere(0.2, (s * 5.45 * (1 - t), 0.15, 14.65 + 6.85 * t), PALE, seg=6, rings=4)
    f.cyl(0.14, 2.0, (0, 0.15, 21.2), "gold", seg=6, r2=0.03)
    f.sphere(0.28, (0, 0.15, 21.5), "gold", seg=8, rings=6)
    # rose window
    f.cyl(1.7, 0.12, (0, 0.3, 16.3), ROSEWIN, seg=24, rot=(PI / 2, 0, 0))
    f.torus(1.75, 0.2, (0, 0.15, 16.3), PALE, seg=28, sides=6, rot=(PI / 2, 0, 0))
    f.torus(0.55, 0.09, (0, 0.1, 16.3), PALE, seg=16, sides=5, rot=(PI / 2, 0, 0))
    for i in range(8):
        a = i * PI / 4
        f.tube([(0.55 * math.cos(a), 0.12, 16.3 + 0.55 * math.sin(a)),
                (1.7 * math.cos(a), 0.12, 16.3 + 1.7 * math.sin(a))], 0.07, PALE, sides=4)
        f.torus(0.33, 0.045, (1.17 * math.cos(a + PI / 8), 0.12, 16.3 + 1.17 * math.sin(a + PI / 8)),
                PALE, seg=10, sides=4, rot=(PI / 2, 0, 0))
    # great arch around the tympanum, then the door arch
    for k, (w, t, y, d) in enumerate(((8.2, 0.45, -0.75, 1.05), (8.2 - 0.55, 0.22, -0.4, 0.7))):
        arch_band(f, w, 6.0, t, y, d, PALE if k == 0 else "stone_gothic", n=14)
    arch_panel(f, 7.2, 6.0, 0.22, "velvet_purple", depth=0.08)
    f.bulbs([(x * 0.985, -0.82, z * 0.995) for x, z in arch_pts(8.9, 6.0, (8.2 * 0.85 + 0.45) / 8.9, 14)
             if z > 5.9], spacing=0.75, r=0.075, mat="neon_violet")
    # portal: violet depth, a ghostly manor within
    arch_panel(f, 4.7, 3.5, 0.1, PORTAL, depth=0.08, k=0.88)
    arch_band(f, 4.7, 3.5, 0.34, -0.45, 0.62, PALE, k=0.88, n=12)
    arch_band(f, 4.2, 3.4, 0.2, -0.2, 0.34, "stone_gothic", k=0.88, n=12)
    sil = [(-2.05, 0), (2.05, 0), (2.05, 1.5), (1.65, 2.7), (1.3, 1.7), (0.95, 1.7), (0.95, 2.6),
           (0.45, 2.6), (0, 4.2), (-0.45, 2.6), (-0.95, 2.6), (-0.95, 2.0), (-1.3, 3.2), (-1.7, 2.0),
           (-2.05, 1.7)]
    slab(f, sil, 0.04, 0.05, "black")
    for x, z, w, h in ((-0.35, 1.5, 0.2, 0.55), (0.18, 1.5, 0.2, 0.55), (-1.35, 0.9, 0.18, 0.4),
                       (1.25, 0.8, 0.18, 0.4), (-0.1, 2.75, 0.2, 0.35)):
        arch_panel(f, w, h * 0.6, 0.0, "window_violet", x=x, z=z, depth=0.03)
    arch_panel(f, 1.2, 0.7, -0.01, "black", depth=0.04)
    lantern(f.p(0, -0.35, 4.9), 1.0, glow="window_violet", chain=1.7)
    # the doors stand open
    for s in (-1, 1):
        for i in range(5):
            f.box((0.06, 0.06, 4.0 - i * 0.1), (s * (2.15 - i * 0.08), -0.5 - i * 0.26, 0), "iron")
        for z in (0.5, 2.2, 3.5):
            f.tube([(s * 2.18, -0.48, z), (s * 1.8, -1.6, z)], 0.045, "iron", sides=4)
    f.sign("The Hexwood Haunted Manor", (0, -0.62, 9.25), 5.8, 2.1, style="gothic", sub="Manor of Maybe")
    f.box((6.0, 0.14, 2.3), (0, -0.45, 8.1), "velvet_purple")
    for z in (8.05, 10.4):
        f.box((6.2, 0.3, 0.12), (0, -0.46, z), "gold")
    star(f, (0, -0.55, 11.5), 0.55, "neon_violet")
    f.sign("NOT GHOSTS. CHOICES WITH FOLLOW-THROUGH.", (0, 0.1, 13.6), 4.6, 0.75, style="gothic")
    # flanking pillars with gargoyles
    for s in (-1, 1):
        x = s * 5.3
        f.box((1.7, 1.7, 1.2), (x, -0.5, 0), PALE, bevel=0.15)
        f.box((1.25, 1.25, 6.0), (x, -0.5, 1.2), "stone_gothic", bevel=0.1)
        for dx in (-0.42, 0.42):
            f.cyl(0.14, 5.6, (x + dx, -1.1, 1.3), PALE, seg=8)
        f.box((1.75, 1.75, 0.45), (x, -0.5, 7.2), PALE, bevel=0.12)
        gargoyle(f, (x, -0.65, 7.65), 1.35, yaw=s * 0.2)
        f.box((0.9, 0.9, 5.2), (x, 0.35, 7.6), "stone_gothic")
        pinnacle(f, x, 0.35, 12.8, 1.2)
        lantern(f.p(x - s * 0.15, -1.6, 3.6), 1.45, chain=0.15)
        f.tube([(x - s * 0.15, -1.1, 4.95), (x - s * 0.15, -1.6, 4.95), (x - s * 0.15, -1.6, 4.7)],
               0.06, "iron")
        f.collider(x, -0.5, 1.7, 1.7)
    # roses on the left of the arch, a spray on the right
    vine([f.p(-4.6, -1.3, 0.8), f.p(-4.2, -1.2, 4.5), f.p(-4.8, -1.45, 7.0), f.p(-3.8, -0.9, 10.2),
          f.p(-2.4, -0.85, 12.3)], per_m=22, spread=0.34, bloom_share=0.36)
    vine([f.p(5.9, -1.1, 0.6), f.p(6.4, 1.8, 4.0), f.p(5.9, 1.9, 8.5)], per_m=12, spread=0.3)
    for s in (-1, 1):
        for i in range(13):
            wisteria(f.p(s * (5.5 + i * 0.32), front - 0.45, 11.65), length=rng.uniform(0.7, 2.4))
    # parapet gargoyles
    for s in (-1, 1):
        gargoyle(f, (s * 8.55, front - 0.4, 12.5), 0.95, yaw=s * 0.35)
        f.box((1.0, 0.9, 0.95), (s * 8.55, front - 0.4, 11.55), PALE)
    # towers
    for s in (-1, 1):  # flanking tower houses
        q = f.p(s * 13.9, 5.5)
        lt("tower_house_slate", q.x, q.y, EAST)
    tower(f, -6.5, 10.0, 1.6, 22.0, 7.0, "window_violet")
    f.collider(0, 6.8, 19.4, 8.9)
    f.collider(0, 1.7, 10.2, 3.6)
    # the SKIP door
    arch_panel(f, 1.25, 2.0, front - 0.07, "gold", x=-5.0 - 2.55, depth=0.08)
    arch_band(f, 1.25, 2.0, 0.16, front - 0.25, 0.25, PALE, x=-7.55)
    f.sign("SKIP", (-7.55, front - 0.32, 1.85), 0.9, 0.42, style="gold")
    # porch flags and pumpkins
    for z, d in ((0.05, 3.2), (0.09, 2.2)):
        f.box((7.6 - d * 0.4, d, z), (0, -d / 2 - 0.4, 0), "plaza_stone")
    for s, x, y, r in ((-1, 3.9, -1.6, 0.55), (-1, 3.2, -2.1, 0.32), (1, 3.8, -1.7, 0.45),
                       (1, 4.6, -2.2, 0.28), (-1, 6.6, -0.6, 0.36), (1, 7.2, 0.9, 0.45)):
        q = f.p(s * x, y, 0)
        pumpkin(q.x, q.y, 0, r, EAST - s * 0.35)
        nk.collider_circle(q.x, q.y, r)
    nk.mark("RIDE", "manor", f.p(0, -2.4, 0), EAST, name="The Manor of Maybe")
    nk.emitter("mist", f.p(0, -1.0, 0.2), w=7, d=3, color="#a56bff")
    nk.emitter("mist", f.p(-9, -4.5, 0.1), w=10, d=7, color="#7a5ac8")
    nk.emitter("mist", f.p(9, -4.5, 0.1), w=10, d=7, color="#7a5ac8")
    nk.light(f.p(0, -3.0, 3.2), "#9d5cff", 2.0, 18)
    nk.light(f.p(0, -3.5, 11), "#c46bff", 1.4, 20)


def manor_garden():
    # front railing along x = -123 with a gate on the walk
    railing((-123, -29), (-123, -12.2))
    railing((-123, -3.8), (-123, 6.5))
    railing((-123, 6.5), (-132.8, 6.5))
    g = F(-123, -8, EAST)
    for s in (-1, 1):
        g.box((1.0, 1.0, 3.2), (s * 4.5, 0, 0), "stone_gothic", bevel=0.08)
        g.box((1.3, 1.3, 0.3), (s * 4.5, 0, 3.2), PALE)
        gargoyle(g, (s * 4.5, 0, 3.5), 0.8, yaw=s * 0.2)
        g.collider(s * 4.5, 0, 1.0, 1.0)
        q = g.p(s * 3.5, -0.8, 0)
        pumpkin(q.x, q.y, 0, 0.45, EAST - s * 0.2)
        nk.collider_circle(q.x, q.y, 0.45)
    for yy in (-0.15, 0.15):
        g.tube([(4.5 * math.cos(PI * i / 20), yy, 3.3 + 1.4 * math.sin(PI * i / 20)) for i in range(21)],
               0.075, "iron")
    for i in range(1, 20):
        a = PI * i / 20
        g.tube([(4.5 * math.cos(a), 0, 3.3 + 1.4 * math.sin(a)), (4.5 * math.cos(a), 0, 3.65 + 1.4 * math.sin(a))],
               0.03, "iron", sides=3)
        if i % 2:
            wisteria(g.p(4.5 * math.cos(a), 0, 3.2 + 1.4 * math.sin(a)), length=0.25 + 0.8 * abs(math.cos(a)) ** 2)
    lantern(g.p(0, 0, 3.4), 0.9, glow="window_violet", chain=0.65)
    # pumpkins sitting along the railing posts
    for y in (-27, -22, -17, 0.5, 4.5):
        pumpkin(-122.4, y, 0, rng.uniform(0.26, 0.42), EAST)
    # graveyard south of the manor
    for i in range(16):
        x = -150 + (i % 6) * 4.2 + rng.uniform(-0.8, 0.8)
        y = -28.4 + (i // 6) * 1.9 + rng.uniform(-0.3, 0.3)
        if x > -126 or (-143.5 < x < -132 and y > -27):
            continue
        yaw = EAST + rng.uniform(-0.35, 0.35)
        s = F(x, y, yaw)
        hh = rng.uniform(0.7, 1.3)
        if i % 4 == 3:
            s.box((0.18, 0.18, hh + 0.5), (0, 0, 0), PALE)
            s.box((0.8, 0.18, 0.18), (0, 0, hh), PALE)
        else:
            arch_panel(s, 0.7, hh * 0.7, 0, PALE, depth=0.18, k=0.55 + (i % 3) * 0.2)
        nk.collider_circle(x, y, 0.4)
    dead_tree(-128.5, -25.5, 6.5)
    dead_tree(-127.0, 2.8, 5.0)
    dead_tree(-153, -24, 8.0)
    dead_tree(-156, 6, 7.0)
    dead_tree(-127.5, -18.5, 4.2)
    for x, y in ((-126, -22), (-126, 3), (-130, -24), (-150, 8)):
        nk.prop("candelabra", (x, y, 0), EAST)
        nk.collider_circle(x, y, 0.35)


def dead_tree(x, y, h):
    """Twisted bare tree with a few hanging lanterns."""
    base = Vector((x, y, 0))
    trunk = [base]
    for i in range(1, 5):
        trunk.append(base + Vector((math.sin(i * 1.7) * 0.28, math.cos(i * 2.3) * 0.28, h * i / 6)))
    for i in range(4):
        nk.tube(trunk[i:i + 2], 0.34 - i * 0.06, "black", sides=6)
    for k in range(6):
        a = k * 2.4 + x
        p0 = trunk[2 + k % 3]
        p1 = p0 + Vector((math.cos(a) * 1.0, math.sin(a) * 1.0, h * 0.14))
        p2 = p1 + Vector((math.cos(a + 0.7) * 0.9, math.sin(a + 0.7) * 0.9, h * 0.1))
        p3 = p2 + Vector((math.cos(a) * 0.4, math.sin(a) * 0.4, h * 0.13))
        nk.tube([p0, p1], 0.12, "black", sides=4)
        nk.tube([p1, p2], 0.07, "black", sides=4)
        nk.tube([p2, p3], 0.035, "black", sides=3)
        nk.tube([p1, p1 + Vector((-math.sin(a) * 0.6, math.cos(a) * 0.6, 0.7))], 0.04, "black", sides=3)
        if k % 3 == 0:
            lantern(p1 + Vector((0, 0, -1.2)), 0.7, glow="window_violet" if k else "window_warm", chain=0.7)
    nk.collider_circle(x, y, 0.5)


# ================================================================ the Violet Wheel

HUB = Vector((-135, 50, 21))
RW = 18.0


def rim_point(a, r, dx=0.0):
    return (HUB.x + dx, HUB.y + r * math.cos(a), HUB.z + r * math.sin(a))


def ferris():
    g = nk.group("ferris_wheel", tuple(HUB), radius=18, gondolas=12)
    seg = 72
    for dx in (-1.3, 1.3):
        for r, rr, mat in ((RW, 0.17, "steel_pink"), (15.6, 0.11, "steel_pink"), (7.0, 0.09, "gold")):
            nk.tube([rim_point(i / seg * TAU, r, dx) for i in range(seg)], rr, mat, sides=5, closed=True, group=g)
        # lattice between the two outer rings
        zig = [rim_point(i / 48 * TAU, RW if i % 2 else 15.6, dx) for i in range(48)]
        nk.tube(zig, 0.055, "steel_pink", sides=3, closed=True, group=g)
        for i in range(24):
            a = i / 24 * TAU
            mat = "steel_pink" if i % 2 == 0 else "gold"
            nk.tube([rim_point(a, 1.2, dx * 1.25), rim_point(a, 15.6, dx)], 0.09 if i % 2 == 0 else 0.05,
                    mat, sides=4, group=g)
        # scalloped petals around the middle ring
        for i in range(12):
            a = i / 12 * TAU
            pts = [rim_point(a + (j / 8) * (TAU / 12), 7.0 + 2.6 * math.sin(PI * j / 8), dx) for j in range(9)]
            nk.tube(pts, 0.06, "neon_violet", sides=3, group=g)
    face = 1.52
    nk.tube([rim_point(i / seg * TAU, RW + 0.05, face) for i in range(seg)], 0.11, "neon_pink",
            sides=4, closed=True, group=g)
    nk.tube([rim_point(i / seg * TAU, 15.6, face) for i in range(seg)], 0.08, "neon_pink",
            sides=4, closed=True, group=g)
    nk.tube([rim_point(i / seg * TAU, 3.4, 2.3) for i in range(36 * 2)], 0.1, "neon_violet",
            sides=4, group=g)
    for i in range(24):
        a = i / 24 * TAU
        mat = "neon_pink" if i % 2 == 0 else "neon_violet"
        nk.tube([rim_point(a, 3.4, 1.9), rim_point(a, 15.4, face - 0.05)], 0.05, mat, sides=3, group=g)
    # marquee bulbs on both faces
    for dx in (face + 0.05, -face):
        for i in range(96):
            a = (i + 0.5) / 96 * TAU
            bead(rim_point(a, RW - 0.42, dx), 0.2, group=g)
        for i in range(48):
            a = (i + 0.5) / 48 * TAU
            bead(rim_point(a, 7.0, dx), 0.15, group=g)
    for i in range(24):
        a = i / 24 * TAU
        for r in (10.5, 13.0):
            bead(rim_point(a, r, face + 0.05), 0.13, group=g)
    # cross spars: the gondola pivots sit every 30 degrees
    for i in range(12):
        a = i / 12 * TAU
        nk.tube([rim_point(a, RW, -1.4), rim_point(a, RW, 1.4)], 0.1, "gold", sides=5, group=g)
        nk.tube([rim_point(a, 15.6, -1.3), rim_point(a, 15.6, 1.3)], 0.07, "steel_pink", sides=4, group=g)
    # hub medallion
    for dx in (-2.0, 2.0):
        nk.cyl(2.0, 0.4, (HUB.x + dx - 0.2, HUB.y, HUB.z), "gold", seg=24, rot=(0, PI / 2, 0), group=g)
        nk.torus(2.2, 0.16, (HUB.x + dx * 1.15, HUB.y, HUB.z), "neon_pink", seg=32, sides=5,
                 rot=(0, PI / 2, 0), group=g)
    hx = HUB.x + 2.3
    pts = []
    for i in range(32):
        t = i / 32 * TAU
        px = 16 * math.sin(t) ** 3
        pz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((hx, HUB.y + px * 0.085, HUB.z + pz * 0.085 + 0.15))
    nk.tube(pts, 0.13, "neon_pink", sides=4, closed=True, group=g)

    # static A-frames and axle
    nk.cyl(0.55, 7.0, (HUB.x - 3.5, HUB.y, HUB.z), "iron", seg=12, rot=(0, PI / 2, 0))
    for s in (-1, 1):
        x_top = HUB.x + s * 3.0
        for t in (-1, 1):
            foot = (HUB.x + s * 4.1, HUB.y + t * 10.5, 0)
            nk.tube([foot, (x_top, HUB.y + t * 0.5, HUB.z)], 0.42, "iron", sides=8)
            nk.box((1.7, 1.7, 0.7), foot, "stone_gothic", bevel=0.15)
            nk.collider_box(foot[0], foot[1], 1.7, 1.7)
            for i in range(1, 22):
                q = Vector(foot).lerp(Vector((x_top, HUB.y + t * 0.5, HUB.z)), i / 22)
                bead((q.x + s * 0.45, q.y, q.z), 0.12)
        for z in (7.0, 14.0):
            k = 1 - z / HUB.z
            x = HUB.x + s * (3.0 + 1.1 * k)
            nk.tube([(x, HUB.y - 10.5 * k - 0.5 * (1 - k), z), (x, HUB.y + 10.5 * k + 0.5 * (1 - k), z)],
                    0.16, "iron")
        nk.sphere(0.85, (HUB.x + s * 3.5, HUB.y, HUB.z), "gold", seg=14, rings=9)
    # under-wheel guard and queue
    nk.collider_box(-135, 50, 3.4, 18)
    railing((-132.9, 41), (-132.9, 47), h=1.0, step=0.4, collide=False)
    railing((-132.9, 53), (-132.9, 59), h=1.0, step=0.4, collide=False)
    nk.collider_box(-133.1, 44, 0.6, 6)
    nk.collider_box(-133.1, 56, 0.6, 6)
    for y in (46.5, 53.5):
        for x in (-130.8, -129.2, -127.6):
            nk.prop("rope_post", (x, y, 0), 0)
            nk.collider_circle(x, y, 0.2)
    # queue arch
    a = F(-125.5, 50, EAST)
    for s in (-1, 1):
        a.cyl(0.18, 4.4, (s * 3.4, 0, 0), "iron", seg=8)
        a.sphere(0.26, (s * 3.4, 0, 4.5), "gold", seg=10, rings=6)
        lantern(a.p(s * 2.9, -0.1, 2.5), 0.9, chain=0.7)
        a.collider(s * 3.4, 0, 0.4, 0.4)
        q = a.p(s * 3.9, -0.5, 0)
        pumpkin(q.x, q.y, 0, 0.45, EAST)
    a.tube([(3.4 * math.cos(PI * i / 20), 0, 4.3 + 1.7 * math.sin(PI * i / 20)) for i in range(21)], 0.1, "gold")
    a.bulbs([(3.4 * math.cos(PI * i / 20), -0.15, 4.45 + 1.7 * math.sin(PI * i / 20)) for i in range(21)],
            spacing=0.4)
    a.box((4.4, 0.14, 1.25), (0, 0, 4.0), "velvet_purple")
    a.box((4.6, 0.24, 0.1), (0, 0, 5.25), "gold")
    a.sign("The Violet Wheel", (0, -0.16, 4.62), 4.2, 1.1, style="gothic", sub="Slow cabins, shameless views")
    a.sign("INSIDE ONLY. THE CURTAIN TAKES ORDERS.", (3.4, -0.3, 1.6), 1.6, 0.8, style="wood")
    nk.mark("RIDE", "ferris", (-130.8, 50, 0), WEST, name="The Violet Wheel")
    nk.light((-131, 50, 5), "#ff5fb8", 1.8, 20)
    nk.light((-129, 50, 22), "#ff4fb4", 1.6, 30)
    nk.emitter("sparkle", (-133, 50, 21), r=14, color="#ff9ad8")


def gondola():
    """ONE cabin hanging below its pivot."""
    P = Vector((-135, 50, -30))
    g = nk.group("gondola", tuple(P))
    z = P.z
    nk.sphere(0.17, P, "gold", seg=10, rings=6, group=g)
    nk.cyl(0.06, 0.45, (P.x, P.y, z - 0.45), "gold", seg=6, group=g)
    # domed roof
    nk.lathe([(1.24, z - 0.82), (1.12, z - 0.66), (0.75, z - 0.5), (0.3, z - 0.4), (0.05, z - 0.3)],
             (P.x, P.y, 0), "roof_purple", seg=8, group=g, smooth=False)
    nk.torus(1.22, 0.06, (P.x, P.y, z - 0.82), "gold", seg=24, sides=5, group=g)
    for i in range(16):
        a = (i + 0.5) / 16 * TAU
        nk.sphere(0.065, (P.x + 1.22 * math.cos(a), P.y + 1.22 * math.sin(a), z - 0.93), "bulb",
                  seg=6, rings=4, group=g)
    # tub
    nk.lathe([(0.75, z - 2.55), (1.1, z - 2.25), (1.16, z - 1.65)], (P.x, P.y, 0), "velvet_red", seg=8,
             group=g, smooth=False)
    nk.cyl(0.75, 0.04, (P.x, P.y, z - 2.55), "gold", seg=8, group=g, smooth=False)
    nk.torus(1.16, 0.075, (P.x, P.y, z - 1.65), "gold", seg=24, sides=5, group=g)
    nk.torus(1.09, 0.045, (P.x, P.y, z - 2.25), "gold", seg=24, sides=5, group=g)
    for i in range(8):
        a = i / 8 * TAU
        c, s = math.cos(a), math.sin(a)
        nk.tube([(P.x + 1.12 * c, P.y + 1.12 * s, z - 1.65), (P.x + 1.14 * c, P.y + 1.14 * s, z - 0.82)],
                0.035, "gold", sides=4, group=g)
        if i % 2 == 0:  # gathered curtains
            for k in (-1, 1):
                a0 = a + k * 0.04
                a1 = a + k * 0.3
                nk.add([(P.x + 1.1 * math.cos(a0), P.y + 1.1 * math.sin(a0), z - 0.84),
                        (P.x + 1.07 * math.cos(a1), P.y + 1.07 * math.sin(a1), z - 0.84),
                        (P.x + 1.09 * math.cos(a0 + k * 0.05), P.y + 1.09 * math.sin(a0 + k * 0.05), z - 1.62)],
                       [[0, 1, 2]], "velvet_purple", g)
    for k in (-1, 1):  # facing benches (they sit across the wheel plane)
        nk.box((1.3, 0.34, 0.12), (P.x, P.y + k * 0.7, z - 2.12), "velvet_purple", group=g)
    nk.sphere(0.12, (P.x, P.y, z - 0.98), "window_warm", seg=8, rings=5, group=g)
    # heart badges on the east and west faces
    for s in (-1, 1):
        f = F(P.x, P.y, s * EAST, z)
        pts = []
        for i in range(12):
            t = i / 12 * TAU
            px = 16 * math.sin(t) ** 3
            pz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((-px * 0.015, pz * 0.015))
        slab(f, pts, -1.17, 0.05, "gold", z=-1.98, group=g)


# ================================================================ booths and games

def ring_toss():
    yaw = 0.72
    f = F(-90.5, 8.5, yaw)
    W, D = 7.8, 4.2
    f.box((W, D, 0.07), (0, 0, 0), "wood_dark")
    f.box((W, 0.2, 3.9), (0, D / 2, 0), "velvet_red")
    for i in range(13):  # pleated drape on the back wall
        f.cyl(0.18, 3.9, (-W / 2 + 0.3 + i * 0.6, D / 2 - 0.08, 0), "velvet_red", seg=8, caps=False)
    for s in (-1, 1):
        f.box((0.18, 2.5, 3.9), (s * W / 2, D / 2 - 1.25, 0), "velvet_purple")
        for yy in (-D / 2, D / 2):
            f.cyl(0.14, 4.1, (s * W / 2, yy, 0), "gold", seg=10)
            f.sphere(0.22, (s * W / 2, yy, 4.55), "gold", seg=10, rings=7)
        f.bulbs([(s * (W / 2 - 0.02), -D / 2 - 0.18, 1.25), (s * (W / 2 - 0.02), -D / 2 - 0.18, 3.75)],
                spacing=0.34, r=0.12)
        # tied curtains
        x0 = s * (W / 2 - 0.12)
        f.add([(x0, -D / 2 + 0.05, 3.75), (x0 - s * 1.5, -D / 2 + 0.05, 3.75),
               (x0 - s * 0.35, -D / 2 - 0.05, 2.35), (x0, -D / 2 + 0.05, 2.35)], [[0, 1, 2, 3]], "velvet_red")
        f.add([(x0, -D / 2 + 0.05, 2.35), (x0 - s * 0.35, -D / 2 - 0.05, 2.35),
               (x0 - s * 0.65, -D / 2 + 0.05, 1.15), (x0, -D / 2 + 0.05, 1.15)], [[0, 1, 2, 3]], "velvet_red")
        f.sphere(0.12, (x0 - s * 0.32, -D / 2 - 0.1, 2.35), "gold", seg=8, rings=5)
    # counter
    f.box((W - 0.1, 0.75, 1.0), (0, -D / 2 + 0.25, 0), "velvet_pink", bevel=0.06)
    f.box((W + 0.2, 0.95, 0.12), (0, -D / 2 + 0.22, 1.0), "gold", bevel=0.04)
    f.box((W, 0.8, 0.14), (0, -D / 2 + 0.25, 0), "gold")
    for x in (-3.8, -1.7, 1.7, 3.8):
        f.box((0.14, 0.82, 1.0), (x, -D / 2 + 0.25, 0), "gold", bevel=0.03)
    for x in (-2.75, 2.75):
        f.torus(0.28, 0.03, (x, -D / 2 - 0.14, 0.58), "gold", seg=20, sides=4, rot=(PI / 2, 0, 0))
        heart(f, (x, -D / 2 - 0.11, 0.58), 0.19, "gold")
    f.box((2.8, 0.08, 0.76), (0, -D / 2 - 0.14, 0.18), "marble_dark" if False else "velvet_purple")
    f.sign("Ring of Hearts", (0, -D / 2 - 0.22, 0.57), 2.6, 0.7, style="gold", sub="Luna Vex's")
    # pegs and rings on the counter
    for i, x in enumerate((-2.9, -2.5, -2.1, 1.9, 2.4, 2.9)):
        f.cyl(0.11, 0.03, (x, -D / 2 + 0.1 + (i % 2) * 0.22, 1.12), "candy_white", seg=10)
        f.cyl(0.035, 0.34, (x, -D / 2 + 0.1 + (i % 2) * 0.22, 1.14), "gold", seg=8)
        f.sphere(0.05, (x, -D / 2 + 0.1 + (i % 2) * 0.22, 1.49), "gold", seg=6, rings=4)
    for i, (x, y) in enumerate(((-1.5, -0.05), (-1.28, 0.1), (-0.9, -0.1), (1.2, 0.06), (1.4, -0.08))):
        f.torus(0.22, 0.05, (x, -D / 2 + 0.2 + y, 1.17 + (i % 2) * 0.08), "candy_red", seg=18, sides=5)
    # target table
    f.box((5.6, 1.5, 0.75), (0, 0.35, 0), "velvet_purple")
    f.box((5.8, 1.7, 0.08), (0, 0.35, 0.75), "gold")
    for i in range(9):
        for j in range(3):
            x, y = -2.4 + i * 0.6 + (j % 2) * 0.12, -0.15 + j * 0.5
            f.cyl(0.07, 0.3, (x, y, 0.83), "candy_mint" if (i + j) % 3 == 0 else "candy_white", seg=8, r2=0.025)
            f.sphere(0.045, (x, y, 1.15), "gold", seg=6, rings=4)
            if (i * 3 + j) % 7 == 0:
                f.torus(0.14, 0.03, (x, y, 0.88), "candy_red", seg=14, sides=4)
    # prize shelves
    pink = ("plush_pink", "plush_black")
    for k, z in enumerate((1.45, 2.3, 3.1)):
        f.box((W - 0.4, 0.55, 0.07), (0, D / 2 - 0.45, z - 0.07), "wood_dark")
        f.box((W - 0.4, 0.05, 0.1), (0, D / 2 - 0.74, z - 0.09), "gold")
        n = 9
        for i in range(n):
            x = -3.2 + i * 0.8 + rng.uniform(-0.05, 0.05)
            black = (i + k) % 3 != 0
            plush(f, (x, D / 2 - 0.46, z), rng.uniform(0.235, 0.27), body=pink[1] if black else pink[0],
                  accent=pink[0] if black else "candy_white", kind=(i + k * 2) % 3)
        f.bulbs([(-3.5, D / 2 - 0.78, z - 0.14), (3.5, D / 2 - 0.78, z - 0.14)], spacing=0.45, r=0.05)
    # giant hanging prizes at the front corners
    for x, z, r, kind in ((-3.25, 2.75, 0.34, 0), (-2.55, 2.95, 0.3, 2), (-2.0, 3.12, 0.24, 1),
                          (3.25, 2.8, 0.34, 1), (2.6, 3.05, 0.28, 0)):
        plush(f, (x, -D / 2 + 0.45, z), r, kind=kind)
        f.tube([(x, -D / 2 + 0.45, z + r * 2.4), (x, -D / 2 + 0.45, 3.9)], 0.015, "gold", sides=3)
    # header, marquee bulbs, swags
    f.box((W + 0.4, 0.35, 0.55), (0, -D / 2, 3.85), "gold", bevel=0.06)
    f.box((W + 0.2, 0.42, 0.3), (0, -D / 2, 3.97), "velvet_red")
    f.bulbs([(-W / 2, -D / 2 - 0.28, 3.84), (W / 2 + 0.1, -D / 2 - 0.28, 3.84)], spacing=0.4, r=0.14)
    f.bulbs([(-W / 2, -D / 2 - 0.25, 4.42), (W / 2 + 0.1, -D / 2 - 0.25, 4.42)], spacing=0.3, r=0.075)
    for i in range(5):
        x0 = -W / 2 + i * W / 5
        top = [(x0 + W / 5 * j / 6, -D / 2 - 0.12, 3.8) for j in range(7)]
        low = [(x0 + W / 5 * j / 6, -D / 2 - 0.16, 3.62 - 0.42 * math.sin(PI * j / 6)) for j in range(7)]
        f.add(top + low, [[j, 7 + j, 8 + j, j + 1] for j in range(6)], "velvet_red")
        f.tube(low, 0.035, "gold", sides=4)
        for j in range(1, 6):
            f.tube([low[j], (low[j][0], low[j][1], low[j][2] - 0.14)], 0.014, "gold", sides=3)
    # striped canopy roof
    n = 12
    eave = 4.4
    rim = []
    for i in range(n + 1):
        rim.append((-W / 2 - 0.3 + (W + 0.6) * i / n, -D / 2 - 0.3, eave))
    top = (0, 0, 6.7)
    for i in range(n):
        m = "velvet_red" if i % 2 else "cloth_white"
        f.add([rim[i], rim[i + 1], top], [[0, 1, 2]], m)
        f.add([(rim[i + 1][0], D / 2 + 0.3, eave), (rim[i][0], D / 2 + 0.3, eave), top], [[0, 1, 2]], m)
    for s in (-1, 1):
        for i in range(6):
            y0 = -D / 2 - 0.3 + (D + 0.6) * i / 6
            y1 = y0 + (D + 0.6) / 6
            f.add([(s * (W / 2 + 0.3), y0, eave), (s * (W / 2 + 0.3), y1, eave), top], [[0, 1, 2]],
                  "velvet_red" if i % 2 else "cloth_white")
    f.cyl(0.06, 1.1, (0, 0, 6.6), "gold", seg=6)
    heart(f, (0, 0, 7.95), 0.45, "neon_pink", depth=0.12)
    f.box((4.9, 0.12, 1.15), (0, -D / 2 - 0.18, 4.55), "velvet_purple")
    f.box((5.1, 0.2, 0.09), (0, -D / 2 - 0.18, 5.7), "gold")
    f.sign("Glynn's Ring Toss", (0, -D / 2 - 0.28, 5.13), 4.7, 1.05, style="gothic", sub="Three rings, 4 gl. Aim pretty.")
    f.bulbs([(-2.55, -D / 2 - 0.3, 4.55), (-2.55, -D / 2 - 0.3, 5.75), (2.55, -D / 2 - 0.3, 5.75),
             (2.55, -D / 2 - 0.3, 4.55)], spacing=0.28, r=0.06)
    f.sign("RINGS COME BACK. SMIRKS PAY NO DEPOSIT.", (W / 2 + 0.12, D / 2 - 1.25, 2.4), 2.2, 0.9,
           style="wood", yaw=EAST)
    f.collider(0, 0.05, W + 0.35, D + 0.35)
    nk.mark("GAME", "ringtoss", f.p(0, -D / 2 - 1.0, 0), yaw, name="Glynn's Ring Toss")
    nk.light(f.p(0, -3.0, 3.6), "#ffb45a", 2.0, 13)
    # Luna Vex poster stand beside the booth
    stand = f.p(W / 2 + 1.5, -0.6, 0)
    poster(stand.x, stand.y, yaw, "poster_luna", 1.7, 2.4)


def poster(x, y, yaw, art, w, h, z=0.7):
    """Free-standing wrought-iron poster frame."""
    f = F(x, y, yaw)
    for s in (-1, 1):
        f.cyl(0.07, z + h + 0.25, (s * (w / 2 + 0.16), 0.05, 0), "iron", seg=8)
        f.sphere(0.13, (s * (w / 2 + 0.16), 0.05, z + h + 0.34), "gold", seg=8, rings=5)
    f.box((w + 0.18, 0.08, h + 0.18), (0, 0.08, z - 0.09), "velvet_purple")
    f.tube([(w / 2 * math.cos(PI * i / 12) * 1.15, 0.05, z + h + 0.2 + 0.4 * math.sin(PI * i / 12))
            for i in range(13)], 0.045, "gold")
    star(f, (0, 0.05, z + h + 0.78), 0.18, "neon_gold")
    nk.billboard(art, f.p(0, -0.02, z + h / 2), yaw, w, h)
    f.collider(0, 0.05, w + 0.45, 0.35)


def high_striker():
    yaw = NORTH + 0.12
    f = F(-86, -14, yaw)  # tower; player stands in front of it
    f.box((2.6, 2.4, 0.12), (0, -0.6, 0), "wood_dark")
    f.box((1.7, 0.8, 0.5), (0, 0.15, 0), "velvet_purple", bevel=0.08)
    f.cyl(0.32, 0.22, (0, -0.75, 0.1), "candy_red", seg=12)
    f.box((0.2, 1.0, 0.08), (0, -0.35, 0.14), "iron")
    H = 9.2
    f.box((1.0, 0.25, H), (0, 0.35, 0.4), "velvet_purple")
    cols = ("candy_mint", "candy_white", "plush_pink", "velvet_pink", "candy_red")
    for i in range(15):
        f.box((0.62, 0.06, 0.48), (0, 0.2, 0.75 + i * 0.57), cols[i // 3])
    for s in (-1, 1):
        f.tube([(s * 0.56, 0.22, 0.4), (s * 0.56, 0.22, H + 0.4)], 0.08, "gold")
        f.bulbs([(s * 0.78, 0.22, 0.9), (s * 0.78, 0.22, H + 0.2)], spacing=0.32, r=0.085)
        f.tube([(s * 1.5, 0.9, 0), (s * 0.45, 0.45, 5.0)], 0.07, "iron")
    f.tube([(0, 0.12, 0.6), (0, 0.12, H + 0.3)], 0.025, "chrome" if False else "gold", sides=4)
    f.box((0.38, 0.22, 0.22), (0, 0.1, 3.8), "neon_pink", bevel=0.05)
    top = f.p(0, 0.25, H + 0.45)
    nk.lathe([(0.78, 0), (0.68, 0.12), (0.5, 0.42), (0.38, 0.78), (0.18, 0.95), (0.02, 1.0)], top, "gold", seg=16)
    f.torus(1.05, 0.07, (0, 0.28, H + 0.95), "neon_violet", seg=28, sides=5, rot=(PI / 2, 0, 0))
    star(f, (0, 0.2, H + 2.25), 0.55, "neon_gold")
    f.box((2.2, 0.12, 0.8), (0, 0.05, H - 1.25), "velvet_red")
    f.sign("The Swooning Bell", (0, -0.06, H - 0.85), 2.1, 0.72, style="marquee", sub="Make the Night Bell confess")
    # mallet rack
    f.cyl(0.05, 1.1, (1.05, -0.2, 0.1), "wood", seg=8, rot=(0, -0.2, 0))
    f.box((0.55, 0.3, 0.3), (0.82, -0.2, 1.1), "wood_dark", bevel=0.08)
    for x in (-1.5, 1.5):
        q = f.p(x, -0.1, 0)
        pumpkin(q.x, q.y, 0, 0.38, yaw)
        nk.collider_circle(q.x, q.y, 0.38)
    f.collider(0, 0.35, 2.0, 1.2)
    nk.mark("GAME", "highstriker", f.p(0, -1.7, 0), yaw, name="The Swooning Bell")
    nk.light(f.p(0, -1.5, 5), "#ffb020", 1.0, 10)


# ================================================================ food stalls

def stall(sid, name, x, y, yaw, mats, goods, sub=""):
    """Gothic carnival cart. (x, y) = cart centre; customer stands 1.8 m in front."""
    f = F(x, y, yaw)
    f.box((3.4, 1.5, 0.95), (0, 0, 0.12), mats[0], bevel=0.08)
    f.box((3.7, 1.75, 0.1), (0, -0.05, 1.07), "gold", bevel=0.03)
    f.box((3.5, 1.6, 0.12), (0, 0, 0.12), "gold")
    for i in range(5):
        arch_band(f, 0.46, 0.4, 0.045, -0.8, 0.05, "gold", x=-1.36 + i * 0.68, z=0.28, n=5)
    for s in (-1, 1):
        f.torus(0.45, 0.06, (s * 1.78, 0, 0.48), "gold", seg=18, sides=5, rot=(PI / 2, 0, PI / 2))
        for a in range(4):
            c, d = math.cos(a * PI / 4) * 0.45, math.sin(a * PI / 4) * 0.45
            f.tube([(s * 1.78, c, 0.48 + d), (s * 1.78, -c, 0.48 - d)], 0.025, "iron", sides=4)
        for yy in (-0.6, 0.65):
            f.cyl(0.055, 2.0, (s * 1.65, yy, 1.1), "iron", seg=8)
    # peaked striped awning
    n = 8
    for i in range(n):
        x0, x1 = -2.0 + i * 0.5, -1.5 + i * 0.5
        m = mats[1] if i % 2 else mats[2]
        f.add([(x0, -1.35, 2.9), (x1, -1.35, 2.9), (x1 * 0.55, 0, 3.75), (x0 * 0.55, 0, 3.75)], [[0, 1, 2, 3]], m)
        f.add([(x1, 1.1, 2.95), (x0, 1.1, 2.95), (x0 * 0.55, 0, 3.75), (x1 * 0.55, 0, 3.75)], [[0, 1, 2, 3]], m)
        f.add([(x0, -1.35, 2.9), (x0, -1.37, 2.68), ((x0 + x1) / 2, -1.38, 2.55), (x1, -1.37, 2.68),
               (x1, -1.35, 2.9)], [[0, 1, 2, 3, 4]], m)
    for s in (-1, 1):
        f.add([(s * 2.0, -1.35, 2.9), (s * 2.0, 1.1, 2.95), (s * 1.1, 0, 3.75)], [[0, 1, 2]], mats[1])
    f.bulbs([(-2.0, -1.4, 2.92), (2.0, -1.4, 2.92)], spacing=0.3, r=0.07)
    f.box((2.9, 0.1, 0.65), (0, -0.78, 3.2), "velvet_purple")
    f.box((3.0, 0.16, 0.07), (0, -0.78, 3.85), "gold")
    f.sign(name, (0, -0.87, 3.52), 2.8, 0.62, style="gothic", sub=sub)
    f.cyl(0.04, 0.7, (0, 0, 3.7), "gold", seg=6)
    star(f, (0, 0, 4.55), 0.22, "neon_gold")
    lantern(f.p(-1.65, -0.95, 2.1), 0.65, glow="window_violet", chain=0.2)
    lantern(f.p(1.65, -0.95, 2.1), 0.65, glow="window_warm", chain=0.2)
    goods(f)
    pumpkin(*f.p(2.25, -0.25, 0), 0.34, yaw)
    f.collider(0, 0, 3.9, 1.8)
    f.circle(2.25, -0.25, 0.36)
    nk.mark("STALL", sid, f.p(0, -1.8, 0), yaw, name=name)
    f.prop("barrel", (-2.4, 0.9, 0))
    f.prop("crate", (2.2, 1.1, 0), 0.4)
    f.circle(-2.4, 0.9, 0.45)
    f.circle(2.2, 1.1, 0.5)


def goods_candy(f):
    for i in range(7):
        x = -1.45 + i * 0.3
        f.sphere(0.12, (x, -0.35, 1.3), "candy_red", seg=8, rings=6)
        f.cyl(0.015, 0.25, (x, -0.35, 1.38), "wood", seg=4)
    for i, m in enumerate(("candy_mint", "plush_pink", "wisteria", "candy_white")):
        x = 0.6 + i * 0.3
        f.cyl(0.13, 0.32, (x, 0.1, 1.17), "glass", seg=10)
        f.sphere(0.11, (x, 0.1, 1.28), m, seg=8, rings=5)
        f.cyl(0.14, 0.06, (x, 0.1, 1.49), "gold", seg=10)
    for x in (-1.2, -0.6, 0.0):
        f.cyl(0.025, 0.6, (x, 0.35, 1.17), "candy_white", seg=4)
        f.torus(0.14, 0.05, (x, 0.35, 1.88), "plush_pink", seg=14, sides=5, rot=(PI / 2, 0, 0))


def goods_pour(f):
    f.sphere(0.34, (-0.8, 0.1, 1.5), "gold", seg=14, rings=9)
    f.cyl(0.1, 0.18, (-0.8, 0.1, 1.76), "gold", seg=10, r2=0.04)
    f.tube([(-0.5, 0.1, 1.45), (-0.3, 0.1, 1.6), (-0.2, 0.1, 1.78)], 0.045, "gold")
    f.torus(0.2, 0.035, (-1.12, 0.1, 1.5), "gold", seg=12, sides=4, rot=(PI / 2, 0, 0))
    for i in range(6):
        x = 0.2 + (i % 3) * 0.35
        y = -0.4 + (i // 3) * 0.35
        f.cyl(0.07, 0.17, (x, y, 1.17), "candy_white" if i % 2 else "velvet_purple", seg=10, r2=0.09)
    for i in range(4):
        f.cyl(0.08, 0.35, (1.4, -0.4 + i * 0.27, 1.17), "glass", seg=8)
        f.cyl(0.035, 0.15, (1.4, -0.4 + i * 0.27, 1.52), "velvet_red", seg=6)
    nk.emitter("steam", f.p(-0.2, 0.1, 1.85), r=0.2)


def goods_rind(f):
    for i, (x, z) in enumerate(((-1.2, 1.17), (-0.9, 1.17), (-0.6, 1.17), (-1.05, 1.4), (-0.75, 1.4), (-0.9, 1.63))):
        f.sphere(0.155, (x, -0.2, z + 0.12), "neon_gold" if i == 5 else PUMPKIN, seg=10, rings=7)
    f.cyl(0.1, 0.18, (0.35, -0.1, 1.17), "gold", seg=10, r2=0.04)
    f.cyl(0.42, 0.04, (0.35, -0.1, 1.35), "gold", seg=16)
    f.cyl(0.34, 0.24, (0.35, -0.1, 1.39), "candy_white", seg=16)
    for i in range(8):
        a = i / 8 * TAU
        f.sphere(0.06, (0.35 + 0.25 * math.cos(a), -0.1 + 0.25 * math.sin(a), 1.66), "candy_red", seg=6, rings=4)
    for i in range(3):
        f.cyl(0.09, 0.3, (1.05 + i * 0.25, -0.35, 1.17), "glass", seg=8, r2=0.12)
        f.sphere(0.12, (1.05 + i * 0.25, -0.35, 1.52), "candy_white", seg=8, rings=5)


# ================================================================ the high street

STREET = 50.5  # the line the shop walls stand on


def shop(sid, name, model, x, wall, fascia, fascia_w, slogan):
    """LanternTown storefront carrying the park's own name over its fascia.
    wall = how far the door wall sits in front of the footprint centre; fascia = same for the fascia."""
    cy = STREET + wall
    lt(model, x, cy)
    front = cy - LT[model]["depth"] / 2
    # our own board over the model's painted fascia
    nk.box((fascia_w + 0.14, 0.07, 0.72), (x, cy - fascia - 0.035, 2.68), "velvet_purple")
    for z in (2.64, 3.4):
        nk.box((fascia_w + 0.26, 0.1, 0.05), (x, cy - fascia - 0.045, z), "gold")
    nk.sign(name, (x, cy - fascia - 0.085, 3.04), SOUTH, fascia_w, 0.66, style="gothic", sub=slogan)
    nk.mark("SHOP", sid, (x, front - 0.9, 0), SOUTH, name=name)
    for k in (-1, 1):
        px = x + k * 3.0
        nk.cyl(0.07, 2.7, (px, front - 0.15, 0), "iron", seg=8)
        lantern((px, front - 0.15, 2.7), 0.9, glow="window_violet" if k < 0 else "window_warm")
        nk.collider_circle(px, front - 0.15, 0.2)
        pumpkin(px - k * 0.55, front - 0.3, 0, 0.3, SOUTH)
        nk.collider_circle(px - k * 0.55, front - 0.3, 0.3)
    nk.light((x, front - 1.5, 3.2), "#ffc477", 0.9, 9)


def high_street():
    """Five tall houses on the north side of the carnival, two of them the shops."""
    shop("filigree_brim", "Filigree & Brim", "shop_keepsakes", -96, 3.12, 3.41, 4.9, "Brims for the deliberately lost")
    shop("charm_cabinet", "The Charm Cabinet", "shop_perfume", -81.5, 3.5, 3.64, 4.4, "Perfume talks. The ribbon agrees.")
    for model, x in (("townhouse_rose", -101.55), ("townhouse_blue", -88.75), ("townhouse_mint", -75.7)):
        c = LT[model]
        front = STREET - 1.3
        lt(model, x, front + c["depth"] / 2)
        pumpkin(x + c["width"] / 2 - 0.4, front - 0.35, 0, 0.34, SOUTH)
        nk.collider_circle(x + c["width"] / 2 - 0.4, front - 0.35, 0.34)
    # lights strung across the street front, wisteria on the sags
    posts = [(-103.9, 46.9), (-92.2, 46.9), (-85.2, 46.9), (-73.2, 46.9)]
    garland_ring(posts, h=6.0, sag=0.8, close=False)
    for a, b in zip(posts, posts[1:]):
        for i in range(1, 8):
            t = i / 8
            wisteria((a[0] + (b[0] - a[0]) * t, a[1], 5.9 - 0.8 * math.sin(PI * t)), length=rng.uniform(0.25, 0.6))


def backdrop():
    """Tall houses closing the north and west rims."""
    lt("house_stone_gable", -136, 82)
    lt("house_timber_herringbone", -94, 83)
    lt("townhouse_blue", -78, 82)
    lt("house_stone_gable", -157.5, 14.5, EAST)
    lt("townhouse_cream", -157.5, 22.2, EAST)
    for x, y, yaw in ((-132, 74.6, SOUTH), (-97.5, 77.3, SOUTH), (-151.0, 18.6, EAST)):
        lantern((x, y, 2.6), 1.0, glow="window_violet")
        nk.cyl(0.07, 2.6, (x, y, 0), "iron", seg=8)
        nk.collider_circle(x, y, 0.2)
        pumpkin(x + 0.7, y, 0, 0.4, yaw)
        nk.collider_circle(x + 0.7, y, 0.4)


# ================================================================ paper-star lawn

def lawn():
    st = F(-145, 17, EAST)  # stage faces east
    st.cyl(4.2, 0.55, (0, 0, 0), "stone_gothic", seg=24, smooth=False)
    st.cyl(4.35, 0.12, (0, 0, 0.5), "gold", seg=24, smooth=False)
    st.cyl(4.0, 0.2, (0, 0, 0.6), "wood_dark", seg=24, smooth=False)
    st.bulbs([(4.4 * math.cos(-PI + PI * i / 24), 4.4 * math.sin(-PI + PI * i / 24), 0.5) for i in range(25)],
             spacing=0.45, r=0.07)
    # backdrop: crescent moon, drapes, iron arch
    crescent(st, (0.3, 2.4, 4.4), 2.9, "neon_gold", depth=0.25, n=20)
    for s in (-1, 1):
        st.cyl(0.14, 7.0, (s * 4.0, 2.0, 0), "iron", seg=8)
        st.sphere(0.24, (s * 4.0, 2.0, 7.2), "gold", seg=10, rings=6)
        for i in range(5):
            st.cyl(0.26, 5.4 - i * 0.35, (s * (3.75 - i * 0.34), 2.35, 0.8 + i * 0.35), "velvet_purple", seg=8,
                   r2=0.2, caps=False)
        st.collider(s * 4.0, 2.0, 0.4, 0.4)
    st.tube([(4.0 * math.cos(PI * i / 24), 2.0, 6.8 + 2.4 * math.sin(PI * i / 24)) for i in range(25)], 0.12, "iron")
    for i in range(1, 24):
        wisteria(st.p(4.0 * math.cos(PI * i / 24), 2.0, 6.7 + 2.4 * math.sin(PI * i / 24)),
                 length=rng.uniform(0.5, 1.5))
    for x, z, r in ((-2.8, 6.0, 0.35), (2.5, 6.4, 0.28), (2.9, 3.0, 0.2), (-3.0, 3.6, 0.22), (1.6, 7.4, 0.18)):
        star(st, (x, 2.2, z), r, "neon_violet", spin=x)
    # fortune table
    st.cyl(0.55, 0.9, (-2.3, 0.6, 0.8), "velvet_purple", seg=14, r2=0.35)
    st.cyl(0.5, 0.05, (-2.3, 0.6, 1.7), "gold", seg=16)
    st.sphere(0.24, (-2.3, 0.6, 2.0), "window_violet", seg=14, rings=9)
    for x, y, r in ((-3.4, -0.9, 0.42), (3.3, -1.1, 0.48), (2.6, -2.1, 0.26), (-2.7, -2.0, 0.3)):
        q = st.p(x, y, 0.8)
        pumpkin(q.x, q.y, q.z, r, EAST)
    st.collider(0, 0, 7.4, 6.0)
    st.circle(0, 0, 4.4)
    st.sign("Paper Star Reading", (4.9, -1.6, 2.3), 2.3, 0.9, style="gothic", sub="manor lawn, stars take notes")
    st.cyl(0.07, 1.85, (4.9, -1.55, 0), "iron", seg=8)
    st.circle(4.9, -1.55, 0.2)
    nk.mark("STAGE", "paperstar", (-143.6, 17, 0.8), EAST)
    nk.mark("SHOW", "paperstar", (-132.5, 17, 0), WEST)
    # seating
    for x in (-136.6, -134.4):
        for y in (12.6, 15.2, 18.8, 21.4):
            nk.prop("bench", (x, y, 0), WEST)
            nk.collider_box(x, y, 0.7, 1.8)
    # paper stars strung overhead
    poles = [(-141.5, 11.2), (-129, 11.2), (-129, 25.5), (-141.5, 25.5)]
    for x, y in poles:
        nk.cyl(0.09, 6.2, (x, y, 0), "iron", seg=8)
        nk.sphere(0.18, (x, y, 6.3), "gold", seg=8, rings=5)
        nk.collider_circle(x, y, 0.2)
    spans = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)]
    mats = ("neon_gold", "cloth_white", "bulb", "neon_violet", "plush_pink")
    k = 0
    for a, b in spans:
        A, B = Vector((*poles[a], 6.15)), Vector((*poles[b], 6.15))
        sag = 1.1 if (B - A).length > 13 else 0.8
        pts = [A.lerp(B, i / 12) - Vector((0, 0, sag * math.sin(PI * i / 12))) for i in range(13)]
        nk.tube(pts, 0.015, "iron", sides=3)
        for i in range(1, 12):
            if (a, b) in ((0, 2), (1, 3)) and i == 6:
                continue
            q = pts[i]
            drop = rng.uniform(0.15, 0.8)
            nk.tube([q, q - Vector((0, 0, drop))], 0.007, "gold", sides=3)
            f = F(q.x, q.y, EAST + rng.uniform(-0.5, 0.5), q.z - drop - 0.2)
            star(f, (0, 0, 0), rng.uniform(0.17, 0.3), mats[k % len(mats)], spin=rng.uniform(-0.3, 0.3))
            k += 1
    nk.emitter("sparkle", (-137, 17, 4.5), r=6, color="#ffd98a")
    nk.emitter("fireflies", (-140, 17, 1.5), r=9)
    nk.light((-140, 17, 4.5), "#c79aff", 1.5, 15)


# ================================================================ dressing

def wisteria_walk():
    """Iron pergola arches over the main walk."""
    xs = (-76.4, -81.2, -97.5)
    for x in xs:
        f = F(x, 0, EAST)
        for s in (-1, 1):
            f.cyl(0.1, 3.9, (s * 4.4, 0, 0), "iron", seg=8)
            f.torus(0.3, 0.035, (s * 4.0, 0, 3.7), "iron", seg=12, sides=4, rot=(PI / 2, 0, 0))
            f.collider(s * 4.4, 0, 0.35, 0.35)
            vine([f.p(s * 4.4, 0, 0.2), f.p(s * 4.4, 0, 3.8)], per_m=7, spread=0.2, bloom="wisteria", bloom_share=0.45)
        pts = [(4.4 * math.cos(PI * i / 18), 0, 3.9 + 1.7 * math.sin(PI * i / 18)) for i in range(19)]
        f.tube(pts, 0.09, "iron")
        for i in range(1, 18):
            for yy in (-0.28, 0.2):
                a = PI * (i + rng.uniform(-0.3, 0.3)) / 18
                wisteria(f.p(4.4 * math.cos(a), yy, 3.9 + 1.7 * math.sin(a) + 0.05),
                         length=rng.uniform(0.35, 0.8) + 0.9 * abs(math.cos(a)) ** 2)
        lantern(f.p(0, 0, 4.0), 1.0, chain=0.85)
    for x0, x1 in zip(xs, xs[1:]):
        for y in (-4.4, 4.4):
            if x1 < -90:
                continue
            nk.tube([(x0, y, 3.9), ((x0 + x1) / 2, y, 3.55), (x1, y, 3.9)], 0.04, "iron", sides=4)
            for i in range(8):
                t = (i + 0.5) / 8
                wisteria((x0 + (x1 - x0) * t, y, 3.85 - 0.35 * math.sin(PI * t)), length=rng.uniform(0.3, 0.8))
    nk.emitter("petals", (-84, 0, 5), r=9, color="#b78cff")


def spinner_and_moon():
    # turning star above the big top
    g = nk.group("spin_hexstar", (-116, 28, 14.2), speed=0.6)
    f = F(-116, 28, 0)
    star(f, (0, 0, 14.4), 1.2, "neon_gold", thick=0.14, group=g)
    f.torus(1.5, 0.07, (0, 0, 14.4), "neon_pink", seg=28, sides=5, rot=(PI / 2, 0, 0), group=g)
    # crescent-moon photo seat looking back at the wheel
    m = F(-112, 52, yaw_to((-112, 52), (-100, 56)))
    m.cyl(1.5, 0.25, (0, 0, 0), "stone_gothic", seg=20)
    m.torus(1.5, 0.07, (0, 0, 0.25), "gold", seg=28, sides=5)
    crescent(m, (0.2, 0.1, 2.5), 2.0, "neon_gold", depth=0.3, n=20)
    m.box((1.9, 0.6, 0.18), (0.1, 0.1, 0.8), "velvet_purple", bevel=0.07)
    for x, z, r in ((1.7, 3.9, 0.3), (1.4, 1.7, 0.2), (2.0, 2.8, 0.15)):
        star(m, (x, 0.2, z), r, "neon_violet")
        m.tube([(x, 0.25, z), (x * 0.6, 0.25, 4.6)], 0.012, "gold", sides=3)
    for s in (-1, 1):
        q = m.p(s * 1.9, -0.4, 0)
        pumpkin(q.x, q.y, 0, 0.4, m.yaw)
        nk.collider_circle(q.x, q.y, 0.4)
    m.circle(0, 0, 1.55)
    view = m.p(0, -3.4, 0)
    nk.mark("PHOTO", "hexwood_moon", view, yaw_to(view, (-112, 52)), name="The Paper Moon")
    nk.mark("PHOTO", "hexwood_manor", (-119, -8, 0), WEST, name="Manor Gate")


def dressing():
    # striped tents
    tent(-116, 28, 6.6, 4.2, 6.6, ("velvet_red", "cloth_white"), yaw=yaw_to((-116, 28), (-90, 12)), seg=20)
    tent(-84, 70, 5.2, 3.4, 5.0, ("velvet_purple", "velvet_pink"), yaw=SOUTH, seg=16, flag="velvet_red")
    tent(-106, 73, 6.0, 3.8, 6.0, ("velvet_red", "plush_black"), yaw=SOUTH, seg=18)
    tent(-150, 74, 5.4, 3.4, 5.4, ("velvet_purple", "cloth_white"), yaw=yaw_to((-150, 74), (-130, 62)), seg=16)
    tent(-155, 34, 4.6, 3.0, 4.6, ("velvet_pink", "plush_black"), yaw=EAST, seg=14)
    tent(-72.8, 33, 3.4, 2.7, 3.4, ("velvet_purple", "cloth_white"), yaw=WEST, seg=12)
    tent(-122, 82, 4.0, 2.8, 4.0, ("velvet_red", "cloth_white"), yaw=SOUTH, seg=12)
    tent(-90, -22, 4.2, 3.0, 4.4, ("velvet_pink", "velvet_purple"), yaw=yaw_to((-90, -22), (-98, -8)), seg=14)
    tent(-112, -22, 4.8, 3.2, 5.0, ("velvet_red", "cloth_white"), yaw=NORTH, seg=16)
    F(-116, 28, 0).sign("A CLEAR NO. THE HEX LOSES ITS HAT.",
                        (6.6 * 1.35 * 0.85, -6.6 * 1.35 * 0.52, 1.7), 2.4, 0.9, style="wood",
                        yaw=yaw_to((-116, 28), (-90, 12)))
    q = (-116 + 6.6 * 1.35 * 0.85, 28 - 6.6 * 1.35 * 0.52)
    nk.box((0.14, 0.14, 1.3), (q[0] - 0.08, q[1] + 0.05, 0), "wood_dark")
    nk.collider_circle(q[0], q[1], 0.2)

    # posters
    poster(-74.5, 14.5, yaw_to((-74.5, 14.5), (-84, 8)), "zone_hexwood", 3.2, 1.9, z=1.1)
    poster(-76.5, 27.5, yaw_to((-76.5, 27.5), (-86, 20)), "poster_witch", 2.0, 2.9)
    poster(-121.6, 3.4, EAST, "poster_argent", 1.8, 2.5)

    # lamps
    for x, y in ((-70, -6.5), (-70, 6.5), (-80, -5.4), (-80, 5.4), (-93, -5.4), (-99, -7), (-110, -3),
                 (-109, 10), (-119, -13.5), (-119, -2), (-95, 24), (-99, 38), (-74, 40), (-88, 38),
                 (-105, 60), (-90, 66), (-123, 39), (-123, 61), (-124, 13), (-124, 22),
                 (-142, 64), (-89, 77), (-114, 80), (-113, 43)):
        nk.prop("lamp", (x, y, 0), 0)
        nk.collider_circle(x, y, 0.3)
    for x, y, yaw in ((-69.5, 16, EAST), (-69.5, -17, EAST),                       (-124, 33, EAST), (-124, 67, EAST), (-129.5, -14, EAST), (-129.5, -2, EAST)):
        nk.prop("banner", (x, y, 0), yaw)
        nk.collider_circle(x, y, 0.3)
    # benches
    for x, y, yaw in ((-97, 10.5, yaw_to((-97, 10.5), (-101, 2))), (-107.5, 6, EAST), (-94, 33, WEST),
                      (-114, 62, SOUTH), (-124, 30, EAST)):
        nk.prop("bench", (x, y, 0), yaw)
        nk.collider_box(x, y, 1.8, 0.7, yaw)
    # cafe corner by Madam's Pour
    for x, y in ((-114.5, -12.5), (-118, -16.5), (-114, -17)):
        nk.prop("cafe_table", (x, y, 0), 0)
        nk.collider_circle(x, y, 0.55)
        for dx, yaw in ((-0.95, EAST), (0.95, WEST)):
            nk.prop("cafe_chair", (x + dx, y, 0), yaw)
            nk.collider_circle(x + dx, y, 0.3)
        pumpkin(x, y, 0.78, 0.16, NORTH)
    # trees: wisteria through the carnival, pines on the rim
    for x, y, s in ((-70, 11.5, 1.0), (-70, -13, 1.1), (-70, -24, 0.9), (-69.4, 38.5, 0.9), (-69.5, 66, 1.1),
                    (-100, -23, 1.1), (-120, -25, 1.0), (-117.2, 5.8, 0.8), (-121, 36, 0.9), (-98, 66, 1.0),
                    (-121, 66, 1.1), (-127, 74, 1.0), 
                    (-144, 31, 1.0), (-72, 80, 1.2), (-100, 85, 1.0), (-144.5, 82, 1.2), (-146, 62, 1.1),
                    (-146, 38, 1.1)):
        nk.prop("tree_wisteria", (x, y, 0), rng.random() * TAU, scale=s)
        nk.collider_circle(x, y, 0.45 * s)
    for i in range(24):
        y = -27 + i * 4.9
        if 8 < y < 27:
            continue
        nk.prop("tree_pine", (-162 + rng.uniform(-1, 1.5), y, 0), rng.random() * TAU, scale=rng.uniform(1.1, 1.7))
    for i in range(18):
        x = -157 + i * 5.1
        if any(abs(x - hx) < 5 for hx in (-136, -94, -78)):
            continue
        nk.prop("tree_pine", (x, 87.5 + rng.uniform(-1, 1), 0), rng.random() * TAU, scale=rng.uniform(1.1, 1.6))
    for x, y in ((-156, 48), (-152, 55), (-154, 66), (-148, 46), (-157, -18), (-153, -4)):
        nk.prop("tree_pine", (x, y, 0), rng.random() * TAU, scale=rng.uniform(1.0, 1.5))
    # strings of lanterns and bunting over the carnival
    for x, y, yaw in ((-101, -7.5, 0), (-101, 11.8, 0), (-100, 62, 0),
                      (-110.5, 2, EAST), (-78, 17, 0.7)):
        garland("lantern_string", x, y, yaw)
    for x, y, yaw in ((-80, -17, 0), (-96, 30, EAST), (-76, 38, 0)):
        garland("bunting", x, y, yaw)
    for x, y in ((-96.5, -7), (-72.5, -16), (-102, 36), (-92, 66)):
        nk.prop("balloon_cluster", (x, y, 0), 0)
        nk.collider_circle(x, y, 0.3)
    # scattered jack-o-lanterns
    for x, y, r in ((-76.5, -5.6, 0.34), (-82, -5.8, 0.28), (-84, 5.8, 0.36), (-95.8, 5.9, 0.3),
                    (-108.8, -1.4, 0.5), (-108.2, -2.3, 0.3), (-123.6, 41.5, 0.55), (-123.2, 58.8, 0.46),
                    (-105.6, 47.6, 0.5), (-98, 74, 0.4),
                    (-123.8, 11.4, 0.4), (-123.8, 23.8, 0.4), (-79, 66, 0.45), (-70.2, -8.2, 0.5)):
        pumpkin(x, y, 0, r, yaw_to((x, y), (x + 4, 0 if y > 0 else 4)))
        nk.collider_circle(x, y, r)
    # tall lantern posts with swinging violet lanterns
    for x, y in ((-106, -3.5), (-97, 16.5), (-110.5, 38), (-80, 36), (-117, 55)):
        nk.cyl(0.09, 3.6, (x, y, 0), "iron", seg=8)
        nk.tube([(x, y, 3.5), (x + 0.35, y, 3.9), (x + 0.75, y, 3.75)], 0.05, "iron")
        lantern((x + 0.75, y, 2.75), 1.0, glow="window_violet", chain=0.28)
        pumpkin(x, y, 3.55, 0.26, EAST)
        nk.collider_circle(x, y, 0.2)
    for text, x, y, yaw in (("WISTERIA CLIMBS. A STROLL IS PLENTY WICKED.", -104.5, 40, 0.5),):
        f = F(x, y, yaw)
        f.cyl(0.07, 1.6, (0, 0.06, 0), "iron", seg=6)
        f.sign(text, (0, 0, 1.9), 2.2, 0.8, style="wood")
        f.circle(0, 0, 0.2)
    # direction signpost: the kit's blank boards, lettered here
    nk.prop("signpost", (-108.5, 12, 0), 0)
    for z, text in ((3.35, "The Violet Wheel"), (2.95, "Haunted Manor"), (2.55, "Manor Lawn"),
                    (2.15, "Ring Toss"), (1.75, "Shops")):
        nk.sign(text, (-108.5, 11.85, z), 0, 1.2, 0.3, style="wood")
    nk.collider_circle(-108.5, 12, 0.3)


def garland(name, x, y, yaw):
    nk.prop(name, (x, y, 0), yaw)
    for s in (-2.0, 2.0):
        nk.collider_circle(x + s * math.cos(yaw), y + s * math.sin(yaw), 0.18)


def heart_banner(x, y, yaw, h=7.2):
    """Tall crimson banner with a gold heart, as hangs beside the Hexwood sign."""
    f = F(x, y, yaw)
    f.cyl(0.09, h, (0, 0.12, 0), "iron", seg=8)
    f.sphere(0.18, (0, 0.12, h + 0.1), "gold", seg=8, rings=5)
    f.box((1.6, 0.1, 0.1), (0, 0.05, h - 0.35), "gold")
    cloth = [(-0.68, 0), (0, -0.55), (0.68, 0), (0.68, 3.1), (-0.68, 3.1)]
    slab(f, cloth, -0.02, 0.05, "velvet_red", z=h - 3.45)
    f.tube([(a * 0.86, -0.05, h - 3.45 + (b * 0.93 + 0.1)) for a, b in cloth], 0.025, "gold", sides=4, closed=True)
    heart(f, (0, -0.03, h - 1.75), 0.36, "gold")
    heart(f, (0, -0.1, h - 1.75), 0.22, "velvet_pink", depth=0.03)
    star(f, (0, -0.07, h - 1.0), 0.17, "gold")
    star(f, (0, -0.07, h - 2.65), 0.14, "gold")
    f.circle(0, 0.12, 0.2)


def swinger(x, y):
    """A little turning swing ride (scenery): striped crown, chains, bat-black chairs."""
    nk.cyl(4.3, 0.12, (x, y, 0), "stone_gothic", seg=24, smooth=False)
    nk.cyl(0.55, 5.2, (x, y, 0), "gold", seg=12)
    nk.cyl(0.85, 1.0, (x, y, 0), "velvet_purple", seg=12, r2=0.6, smooth=False)
    g = nk.group("spin_swinger", (x, y, 5.0), speed=0.45)
    f = F(x, y, 0)
    n = 16
    stripes_cone(f, [(4.0, 5.0), (2.4, 5.75), (0.9, 6.8), (0.1, 7.9)], ("velvet_purple", "velvet_pink"), n, group=g)
    f.torus(4.0, 0.12, (0, 0, 5.0), "gold", seg=32, sides=5, group=g)
    for i in range(40):
        a = i / 40 * TAU
        bead((x + 4.08 * math.cos(a), y + 4.08 * math.sin(a), 4.85), 0.1, group=g)
    f.sphere(0.3, (0, 0, 8.05), "gold", seg=10, rings=6, group=g)
    for i in range(8):
        a = i / 8 * TAU
        c, d = math.cos(a), math.sin(a)
        top = Vector((x + 3.3 * c, y + 3.3 * d, 5.1))
        seat = Vector((x + 3.85 * c, y + 3.85 * d, 1.7))
        for k in (-0.22, 0.22):
            off = Vector((-d * k, c * k, 0))
            nk.tube([top + off, seat + off + Vector((0, 0, 0.5))], 0.018, "gold", sides=3, group=g)
        nk.box((0.55, 0.6, 0.12), seat, "velvet_pink", yaw=a, group=g)
        nk.box((0.12, 0.6, 0.55), seat + Vector((-0.24 * c, -0.24 * d, 0)), "velvet_purple", yaw=a, group=g)
        nk.tube([(x, y, 5.15), (x + 3.9 * c, y + 3.9 * d, 5.0)], 0.05, "gold", sides=4, group=g)
    # low guard rail (the ride is for looking at)
    pts = [(x + 4.55 * math.cos(i / 24 * TAU), y + 4.55 * math.sin(i / 24 * TAU), 0.95) for i in range(24)]
    nk.tube(pts, 0.05, "gold", sides=4, closed=True)
    for q in pts:
        nk.box((0.07, 0.07, 0.95), (q[0], q[1], 0), "iron")
    nk.collider_circle(x, y, 4.65)


def caravan(x, y, yaw, title, sub):
    """Fortune teller's painted wagon."""
    f = F(x, y, yaw)
    f.box((4.6, 2.4, 2.1), (0, 0, 0.85), "velvet_purple", bevel=0.08)
    for z in (0.85, 2.9):
        f.box((4.75, 2.55, 0.14), (0, 0, z), "gold")
    roof = [(-1.4, 0), (1.4, 0), (1.25, 0.5), (0.7, 0.88), (0, 1.0), (-0.7, 0.88), (-1.25, 0.5)]
    n = len(roof)
    verts = [(-2.5, a, 3.0 + b) for a, b in roof] + [(2.5, a, 3.0 + b) for a, b in roof]
    faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    faces += [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    f.add(verts, faces, "roof_purple")
    for s in (-1, 1):
        f.tube([(s * 2.52, a, 3.0 + b) for a, b in roof], 0.07, "gold")
        window(f, s * 1.45, 1.35, -1.2, 0.8, 1.35, glow="window_violet" if s < 0 else "window_warm", frame="gold")
        for yy in (-1.28, 1.28):
            f.torus(0.55, 0.08, (s * 1.65, yy, 0.62), "gold", seg=18, sides=5, rot=(PI / 2, 0, 0))
            for a in range(4):
                c, d = math.cos(a * PI / 4) * 0.55, math.sin(a * PI / 4) * 0.55
                f.tube([(s * 1.65 + c, yy, 0.62 + d), (s * 1.65 - c, yy, 0.62 - d)], 0.03, "wood", sides=4)
    arch_panel(f, 0.95, 1.35, -1.27, "window_warm", z=0.95, depth=0.07)
    arch_band(f, 0.95, 1.35, 0.12, -1.34, 0.12, "gold", z=0.95, n=6)
    for s in (-1, 1):
        f.add([(s * 0.5, -1.32, 2.5), (0, -1.34, 2.45), (s * 0.36, -1.36, 1.7), (s * 0.5, -1.33, 0.95)],
              [[0, 1, 2, 3]], "velvet_red")
    for i, z in enumerate((0.28, 0.56)):
        f.box((1.2, 0.35, 0.12), (0, -1.75 + i * 0.28, z), "wood_dark")
    f.sign(title, (0, -1.4, 3.15), 2.5, 0.55, style="gothic", sub=sub)
    f.box((2.7, 0.1, 0.66), (0, -1.31, 2.82), "velvet_red")
    f.bulbs([(-2.35, -1.3, 3.0), (-1.45, -1.3, 3.0)], spacing=0.3)
    f.bulbs([(1.45, -1.3, 3.0), (2.35, -1.3, 3.0)], spacing=0.3)
    star(f, (0, 0, 4.4), 0.3, "neon_gold")
    for s in (-1, 1):
        lantern(f.p(s * 2.55, -1.35, 2.0), 0.75, glow="window_violet", chain=0.25)
        q = f.p(s * 1.15, -1.75, 0)
        pumpkin(q.x, q.y, 0, 0.3, yaw)
    f.collider(0, -0.15, 5.1, 3.1)


def garland_ring(poles, h=5.6, sag=0.9, close=True):
    """Iron posts joined by sagging strings of bulbs."""
    for x, y in poles:
        nk.cyl(0.08, h, (x, y, 0), "iron", seg=6)
        bead((x, y, h + 0.12), 0.16, "gold")
        nk.collider_circle(x, y, 0.18)
    pairs = list(zip(poles, poles[1:] + (poles[:1] if close else [])))
    for a, b in pairs:
        A, B = Vector((*a, h - 0.05)), Vector((*b, h - 0.05))
        pts = [A.lerp(B, i / 10) - Vector((0, 0, sag * math.sin(PI * i / 10))) for i in range(11)]
        nk.tube(pts, 0.014, "iron", sides=3)
        bulbs([p - Vector((0, 0, 0.1)) for p in pts], spacing=0.62, r=0.085)


def midway():
    """Extra carnival density round the middle of the zone."""
    swinger(-90, 31.5)
    caravan(-110.5, 55.5, yaw_to((-110.5, 55.5), (-96, 42)), "Fortunes", "Your chair can void the fortune")
    caravan(-73.8, -22.5, WEST, "Sweet Hexes", "Kind fortunes. Mean ones: cut.")
    garland_ring([(-94.5, -6.8), (-107.8, -5.2), (-110.2, 5.5), (-103, 10.8), (-95, 10.5)], close=False)
    garland_ring([(-77, 31), (-77, 17.5), (-87, 14.8), (-97.5, 21), (-99, 34)], close=False)
    heart_banner(-73.4, -7.6, EAST)
    heart_banner(-73.4, 7.9, EAST)
    heart_banner(-96.5, 13.2, 0.5, 6.4)
    for name, x, y, face in (("market_stall", -97.5, 29.5, (-88, 24)), ("food_cart", -72.5, 38.5, (-82, 38)),
                             ("market_stall", -71.5, 22.5, (-82, 18)), ("market_stall", -99, -15.5, (-99, -5)),
                             ("food_cart", -93, -9.5, (-93, 0)), ("market_stall", -115, 10.5, (-106, 6)),
                             ("market_stall", -71.8, 71, (-82, 62)), ("food_cart", -115, 68.5, (-108, 62))):
        yaw = yaw_to((x, y), face)
        nk.prop(name, (x, y, 0), yaw)
        nk.collider_box(x, y, 3.0 if name == "market_stall" else 2.3, 1.9 if name == "market_stall" else 1.3, yaw)
        s = Vector((math.cos(yaw), math.sin(yaw), 0))
        q = Vector((x, y, 0)) + s * 1.9
        pumpkin(q.x, q.y, 0, 0.32, yaw)
        nk.collider_circle(q.x, q.y, 0.34)
    for name, x, y in (("barrel", -97.6, 27.4), ("crate", -113.5, 12.2), ("barrel", -100.8, -16.2),
                       ("crate", -70.8, 24.6), ("crate", -71, 36.5), ("barrel", -112.4, 57.8)):
        nk.prop(name, (x, y, 0), rng.random() * TAU)
        nk.collider_circle(x, y, 0.5)


def north_court():
    garland_ring([(-100.5, 44.5), (-109.5, 46), (-111, 61.5), (-101, 63), (-91, 61.5)], close=False)
    for x, y in ((-106.8, 50.2), (-106, 63), (-100.5, 32.5), (-103, 21.5)):
        nk.prop("cafe_table", (x, y, 0), 0)
        nk.collider_circle(x, y, 0.55)
        for dx, yaw in ((-0.95, EAST), (0.95, WEST)):
            nk.prop("cafe_chair", (x + dx, y, 0), yaw)
            nk.collider_circle(x + dx, y, 0.3)
        pumpkin(x, y, 0.78, 0.16, SOUTH)
    for x, y, yaw in ((-100, 25.5, EAST), (-122.5, 46, EAST),
                      (-122.5, 54, EAST)):
        nk.prop("planter", (x, y, 0), yaw)
        nk.collider_circle(x, y, 0.6)
    for x, y in ((-93.5, 38.4), (-83, 37.6), (-117, 61)):
        nk.prop("lamp_double", (x, y, 0), 0)
        nk.collider_circle(x, y, 0.3)


def lights_and_air():
    for pos, col, inten, rad in (
            ((-101, 2, 6), "#ffb45a", 1.2, 16), ((-86, 44, 4.5), "#ffc477", 1.4, 16),
            ((-113, 20, 5), "#ff9a6a", 1.5, 15), ((-108, -9, 3.5), "#c79aff", 1.0, 10),
            ((-95, 70, 5), "#ff5fb8", 1.2, 18)):
        nk.light(pos, col, inten, rad)
    for pos, r in (((-98, 14, 2), 14), ((-155, -20, 1.5), 10), ((-130, 72, 2), 12), ((-76, 20, 2), 8)):
        nk.emitter("fireflies", pos, r=r)
    nk.emitter("mist", (-142, -26, 0.15), w=20, d=7, color="#7a5ac8")
    nk.emitter("mist", (-140, 72, 0.15), w=24, d=16, color="#8a5ab8")
    nk.emitter("smoke", (-140.6, -3.4, 20.4), r=0.4)


def lanes():
    def lane(i, pts):
        nk.path(f"lane_hexwood_{i}", [(x, y, 0) for x, y in pts], closed=True)

    lane(1, [(-73.5, -2), (-80, -2.2), (-90, -2), (-100, -3.5), (-106, 0), (-105.5, 9), (-105, 17.5),
             (-98, 19), (-89, 17), (-82, 15), (-80.5, 10.5), (-76, 8), (-73.5, 2)])
    lane(2, [(-111.5, 1), (-119, -6), (-121, -8), (-120, -1), (-120, 3.5), (-120.8, 8), (-122.2, 13), (-126, 17), (-126, 24), (-126, 36),
             (-118, 40.5), (-108, 38), (-105.5, 26), (-107, 17), (-111, 9)])
    lane(3, [(-96, 41), (-86, 40), (-74, 43), (-70.7, 47.5), (-70.7, 59), (-76, 63), (-82, 63.5), (-96, 64), (-112, 66.5), (-122, 63),
             (-121, 50), (-118, 45), (-106, 45)])


ground()
entrance()
manor()
manor_garden()
ferris()
gondola()
ring_toss()
high_striker()
stall("candy_hex", "Candy Hex", -76, -11.5, NORTH, ("velvet_pink", "velvet_pink", "cloth_white"),
      goods_candy, "Sweets with a hex. Nothing binding.")
stall("madams_pour", "Madam's Pour", -108.5, -12, NORTH + 0.25, ("velvet_purple", "velvet_purple", "plush_black"),
      goods_pour, "Hot or iced. Never spiked.")
stall("ring_rind", "Ring & Rind", -101, 15, 0.25, ("velvet_red", "velvet_red", "cloth_white"),
      goods_rind, "Cake. The peel knows things.")
high_street()
backdrop()
lawn()
wisteria_walk()
spinner_and_moon()
dressing()
midway()
north_court()
lectern(-79, 12.5, yaw_to((-79, 12.5), (-84, 2)))
nk.mark("MASCOT", "witch", (-82, 22, 0), 1.35, zone="hexwood")
lanes()
lights_and_air()

print(f"HEX LanternTown: {len(_lt_tris)} placements, {sum(_lt_tris)} tris")
nk.export("hexwood", preview=[
    ((-62, -6, 6.5), (-110, 16, 8)),       # 0 arrival through the arch
    ((-83.5, 0.5, 2.2), (-93, 10.5, 3.0)),  # 1 ring toss
    ((-107, -8, 2.4), (-134, -8, 8.5)),     # 2 manor from the walk
    ((-80, 12, 3.0), (-130, 46, 13)),       # 3 tent and wheel from the witch
    ((-112, -34, 52), (-110, 36, 0)),       # 4 overview
    ((-124.5, 17, 3.4), (-146, 17, 4.2)),       # 5 paper-star lawn
    ((-106, 37, 5.0), (-88, 53, 4.5)),
    ((-97, -1, 11), (-140, -9, 9)),         # 7 manor and its flanks
    ((-108, 22, 22), (-150, 40, 4)),        # 8 west and north rims         # 6 shops
])
