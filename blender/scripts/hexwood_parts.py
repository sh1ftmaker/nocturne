"""hexwood_parts: shape helpers for build_hexwood.py.

The first half is the shape vocabulary of the pre-remodel Hexwood script (legacy/build_hexwood.py), copied so new
dressing matches the transplanted set pieces, with a base height added where the old flat park assumed z = 0.
The second half is new for the remodel: lantern-wood trees, retaining walls, iron stairs, the catwalk kit and the
small props of the land book's vignettes.
"""
import math
import random

import nk
from mathutils import Matrix, Vector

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
        self.z = z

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
        nk.collider_box(q.x, q.y, w, d, self.yaw + yaw, z0=self.z - 1.2, z1=self.z + 6.0)

    def circle(self, x, y, r):
        q = self.p(x, y)
        nk.collider_circle(q.x, q.y, r, z0=self.z - 1.2, z1=self.z + 6.0)

    def prop(self, name, pos, yaw=0.0, scale=1.0):
        nk.prop(name, self.p(*pos), self.yaw + yaw, scale=scale)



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


def railing(a, b, h=1.5, step=0.28, collide=True, z=0.0, rings=True):
    """Spiked wrought-iron railing from a to b (world x, y)."""
    a, b = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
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
    for zz in (0.25, h - 0.28):
        nk.box((L, 0.06, 0.06), (mid.x, mid.y, z + zz), "iron", yaw=yaw)
    for i in range(int(L / 1.1) if rings else 0):
        q = a + d * ((i + 0.5) * 1.1 / L)
        nk.torus(0.17, 0.018, (q.x, q.y, z + h * 0.55), "iron", seg=10, sides=3, rot=(PI / 2, 0, 0), yaw=yaw)
    for q in (a, b):
        nk.box((0.18, 0.18, h + 0.25), q, "iron")
        nk.sphere(0.13, q + Vector((0, 0, h + 0.36)), "gold", seg=8, rings=5)
    if collide:
        nk.collider_box(mid.x, mid.y, L, 0.3, yaw, z0=z - 1.0, z1=z + h + 1.2)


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
         flag="velvet_pink", glow=True, z=0.0, collide=True):
    """Round striped carnival tent with scalloped eaves, bulbs and a lit open flap."""
    f = F(x, y, yaw, z)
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
    if collide:
        nk.collider_circle(x, y, r + 0.25, z0=z - 1.2, z1=z + wall_h + roof_h)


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



def dead_tree(x, y, h, z=0.0):
    """Twisted bare tree with a few hanging lanterns."""
    base = Vector((x, y, z))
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
    nk.collider_circle(x, y, 0.5, z0=z - 1.0, z1=z + 3.0)


def poster(x, y, yaw, art, w, h, z=0.7, base=0.0):
    """Free-standing wrought-iron poster frame."""
    f = F(x, y, yaw, base)
    for s in (-1, 1):
        f.cyl(0.07, z + h + 0.25, (s * (w / 2 + 0.16), 0.05, 0), "iron", seg=8)
        f.sphere(0.13, (s * (w / 2 + 0.16), 0.05, z + h + 0.34), "gold", seg=8, rings=5)
    f.box((w + 0.18, 0.08, h + 0.18), (0, 0.08, z - 0.09), "velvet_purple")
    f.tube([(w / 2 * math.cos(PI * i / 12) * 1.15, 0.05, z + h + 0.2 + 0.4 * math.sin(PI * i / 12))
            for i in range(13)], 0.045, "gold")
    star(f, (0, 0.05, z + h + 0.78), 0.18, "neon_gold")
    nk.billboard(art, f.p(0, -0.02, z + h / 2), yaw, w, h)
    f.collider(0, 0.05, w + 0.45, 0.35)


def heart_banner(x, y, yaw, h=7.2, z=0.0):
    """Tall crimson banner with a gold heart, as hangs beside the Hexwood sign."""
    f = F(x, y, yaw, z)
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


def caravan(x, y, yaw, title, sub, z=0.0):
    """Fortune teller's painted wagon."""
    f = F(x, y, yaw, z)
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
        pumpkin(q.x, q.y, q.z, 0.3, yaw)
    f.collider(0, -0.15, 5.1, 3.1)


def garland_ring(poles, h=5.6, sag=0.9, close=True, z=0.0):
    """Iron posts joined by sagging strings of bulbs."""
    for x, y in poles:
        nk.cyl(0.08, h, (x, y, z), "iron", seg=6)
        bead((x, y, z + h + 0.12), 0.16, "gold")
        nk.collider_circle(x, y, 0.18, z0=z - 1.0, z1=z + 3.0)
    pairs = list(zip(poles, poles[1:] + (poles[:1] if close else [])))
    for a, b in pairs:
        A, B = Vector((*a, z + h - 0.05)), Vector((*b, z + h - 0.05))
        pts = [A.lerp(B, i / 10) - Vector((0, 0, sag * math.sin(PI * i / 10))) for i in range(11)]
        nk.tube(pts, 0.014, "iron", sides=3)
        bulbs([p - Vector((0, 0, 0.1)) for p in pts], spacing=0.62, r=0.085)


# =====================================================================================================
# NEW FOR THE REMODEL
# =====================================================================================================
LEAF_N = nk.mat_def("hex_leaf_night", "#14282b", 0.95)
LEAF_V = LEAF_N
BARK = "iron"                                              # black iron in a wisteria scandal: the trees too
PAPER_W = "bulb"
PAPER_V = "window_violet"
PAPER_R = PAPER_V
COPPER = "gold"
BONE = "cloth_white"
CANVAS = "plush_black"
PAPERS = (PAPER_W, PAPER_V, PAPER_W, PAPER_W, PAPER_V)


def grab(cap, inside, pivot, to, z, yaw=0.0, kinds=None, skip_kinds=(), geometry=True, dyn=True, group_as=None,
         colliders=True, marks=True, flat=(-0.05, 0.0175), skip_mats=()):
    """nk.Capture.take with any footprint: inside(x, y) -> bool in the OLD scene; the piece is turned by `yaw`
    about `pivot` (old x, y) and that point is put at `to` (new x, y) on height z. Returns triangles copied."""
    cx, cy = pivot
    M = Matrix.Translation((to[0], to[1], z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Translation((-cx, -cy, 0))
    cap.moves.append(((cx, cy), M, yaw))
    tris, moved = 0, set()
    for gid, (pv, kind) in cap.groups.items():
        if dyn and gid not in cap.taken_groups and inside(pv.x, pv.y):
            moved.add(gid)
            cap.taken_groups.add(gid)
            if gid not in nk._groups:
                nk._groups[gid] = (M @ pv, kind)
    for key, b in cap.buckets.items():
        gid, mat = key[0], key[1]
        if mat in skip_mats:
            continue
        if gid is not None and gid != "sky":
            if gid in moved:
                nk.add([M @ v for v in b["v"]], b["f"], mat, gid, False)
                nk._buckets[(gid, mat, None)]["s"][-len(b["f"]):] = b["s"]
                tris += sum(len(f) - 2 for f in b["f"])
            continue
        if not geometry:
            continue
        V = b["v"]
        ok = [inside(v.x, v.y) for v in V]
        done = cap.taken_faces[key]
        for n, (f, sm) in enumerate(zip(b["f"], b["s"])):
            if n not in done and all(ok[i] for i in f):
                if flat and all(flat[0] <= V[i].z <= flat[1] for i in f):
                    continue
                done.add(n)
                nk.add([M @ V[i] for i in f], [list(range(len(f)))], mat, group_as, sm)
                tris += len(f) - 2
    if marks:
        for n, m in enumerate(cap.manifest):
            if n in cap.taken_marks or (kinds and m["kind"] not in kinds) or m["kind"] in skip_kinds:
                continue
            if m["kind"] == "COLLIDER" and not colliders:
                continue
            if m["kind"] == "DYN":
                if m["id"] not in moved:
                    continue
            elif not inside(m["pos"][0], -m["pos"][2]):
                continue
            cap.taken_marks.add(n)
            nk._manifest.append(cap._moved(m, M, yaw, z))
    return tris


def both(verts, mat, group=None):
    """One polygon seen from both sides (its own vertices each way: shared ones make an invalid mesh)."""
    n = len(verts)
    nk.add(verts, [list(range(n))], mat, group)
    nk.add(verts, [list(range(n - 1, -1, -1))], mat, group)


def in_rect(x0, x1, y0, y1):
    return lambda x, y: x0 <= x <= x1 and y0 <= y <= y1


def in_circle(cx, cy, r):
    return lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def in_obb(cx, cy, yaw, x0, x1, y0, y1):
    """Box in the local frame of F(cx, cy, yaw): local x in x0..x1, local y in y0..y1 (front = -y)."""
    c, s = math.cos(yaw), math.sin(yaw)

    def f(x, y):
        dx, dy = x - cx, y - cy
        lx, ly = dx * c + dy * s, -dx * s + dy * c
        return x0 <= lx <= x1 and y0 <= ly <= y1
    return f


# ---------------------------------------------------------------- the lantern wood
def paper_lantern(pos, r=0.2, mat=None, drop=0.0, k=0):
    """A paper lantern (20 triangles) hanging `drop` below pos on a thread."""
    x, y, z = pos
    mat = mat or PAPERS[k % len(PAPERS)]
    if drop > 0:
        nk.tube([(x, y, z), (x, y, z - drop)], 0.012, "iron", sides=3)
    c = Vector((x, y, z - drop - r * 1.2))
    nk.add([c + Vector((v.x * r, v.y * r, v.z * r * 1.3)) for v in _ICO_V], _ICO_F, mat, None, True)
    nk.add([c + Vector((0.5 * r * math.cos(a), 0.5 * r * math.sin(a), r * 1.25 + dz)) for dz in (0, 0.07)
            for a in (0, TAU / 3, 2 * TAU / 3)], [[0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]], "gold")


def leaf_clump(c, r, R, mat=None, squash=0.6):
    """A faceted mass of leaves (20 triangles): a squashed, jittered icosahedron."""
    a0 = R.uniform(0, TAU)
    cs, sn = math.cos(a0), math.sin(a0)
    V = []
    for v in _ICO_V:
        k = r * R.uniform(0.78, 1.18)
        V.append((c[0] + (v.x * cs - v.y * sn) * k, c[1] + (v.x * sn + v.y * cs) * k, c[2] + v.z * k * squash))
    nk.add(V, _ICO_F, mat or LEAF_N, None, False)


def black_tree(x, y, z, h=7.0, seed=0, lanterns=3, crown=True, collide=True, spread=1.0, low=2.5):
    """A black tree of the lantern wood: twisted trunk, a dark layered crown, paper lanterns hung low in the branches."""
    R = random.Random(int(seed) * 7919 + 17)
    lean = R.uniform(0, TAU)
    base = Vector((x, y, z - 0.25))
    pts = [base]
    for i in range(1, 5):
        pts.append(base + Vector((math.cos(lean + i * 0.9) * 0.16 * i, math.sin(lean + i * 0.9) * 0.16 * i,
                                  (0.55, 0.25 + h * 0.25, 0.25 + h * 0.375, 0.25 + h * 0.5)[i - 1])))
    radii = (0.56, 0.36, 0.3, 0.24, 0.17)                  # one tapering, twisting trunk with a flared root
    V, Fc = [], []
    for i, (c, r) in enumerate(zip(pts, radii)):
        for j in range(7):
            a = j * TAU / 7 + i * 0.35
            V.append((c.x + r * math.cos(a), c.y + r * math.sin(a), c.z))
        if i:
            Fc += [[(i - 1) * 7 + j, (i - 1) * 7 + (j + 1) % 7, i * 7 + (j + 1) % 7, i * 7 + j] for j in range(7)]
    nk.add(V, Fc, BARK, None, True)
    n = 5
    hang = []
    k7 = h / 7.0
    for k in range(n):
        a = lean + k * TAU / n + R.uniform(-0.35, 0.35)
        L = h * R.uniform(0.3, 0.42) * spread
        p0 = pts[2 + (k % 3 != 0)] if k % 2 else pts[4]
        p1 = p0 + Vector((math.cos(a) * L * 0.55, math.sin(a) * L * 0.55, h * R.uniform(0.1, 0.2)))
        p2 = p1 + Vector((math.cos(a + 0.6) * L * 0.5, math.sin(a + 0.6) * L * 0.5, h * R.uniform(0.08, 0.16)))
        nk.tube([p0, p1], 0.13, BARK, sides=4)
        nk.tube([p1, p2], 0.07, BARK, sides=3)
        hang.append(p1)
        if crown:
            leaf_clump((p1.x, p1.y, p1.z + 0.55 * k7), 1.15 * k7 * R.uniform(0.9, 1.2), R)
            leaf_clump((p2.x, p2.y, p2.z + 0.45 * k7), 1.45 * k7 * R.uniform(0.9, 1.25), R)
    if crown:
        c = pts[4]
        leaf_clump((c.x, c.y, c.z + h * 0.2), 1.7 * k7, R)
        leaf_clump((c.x + R.uniform(-0.6, 0.6), c.y + R.uniform(-0.6, 0.6), c.z + h * 0.34), 1.2 * k7, R, squash=0.7)
    for k in range(lanterns):
        q = hang[(k * 2) % n]
        t = R.uniform(0.45, 1.0)
        p = pts[4].lerp(q, t) if k % 2 else pts[3].lerp(q, t)
        bottom = z + low + R.uniform(0.0, 1.3)
        drop = max(0.15, p.z - bottom - 0.5)
        paper_lantern((p.x, p.y, p.z), R.uniform(0.17, 0.26), drop=drop, k=seed + k)
    if collide:
        nk.collider_circle(x, y, 0.45, z0=z - 1.0, z1=z + 3.0)


def thicket(x, y, z, r=1.0, seed=0, n=5):
    """Night undergrowth: a clump of dark leaf masses (20 triangles each)."""
    R = random.Random(int(seed) * 31 + 5)
    for i in range(n):
        a, d = R.uniform(0, TAU), R.uniform(0, r)
        rr = R.uniform(0.5, 0.9) * (0.7 + 0.5 * r)
        leaf_clump((x + math.cos(a) * d, y + math.sin(a) * d, z + rr * 0.35), rr, R, squash=0.75)


def dark_pine(x, y, z, h=12.0, seed=0):
    """Backdrop conifer (about 30 triangles): the black tree line beyond the walls."""
    R = random.Random(int(seed) * 13 + 3)
    nk.cyl(0.3, h * 0.3, (x, y, z), BARK, seg=4, caps=False)
    for k in range(3):
        nk.cyl(h * (0.24 - 0.055 * k) * R.uniform(0.9, 1.1), h * 0.36, (x, y, z + h * (0.2 + 0.24 * k)), LEAF_N, seg=6, r2=0,
               caps=False, smooth=False, yaw=R.uniform(0, 1))


# ---------------------------------------------------------------- terraces and stairs
def _box_yaw(a, b):
    return math.atan2(b[0] - a[0], -(b[1] - a[1])) + PI / 2


def retain(a, b, zlo, zhi, low, parapet=0.95, mat="stone_gothic", cap="stone_gothic", thick=1.06, iron=False, collide=True,
           occlude=True):
    """A retaining wall standing on the cliff cell whose centre line is a-b (2D); `low` = unit (dx, dy) towards the
    lower ground. Stone parapet (or a spiked iron railing) on top, one collider for walkers on both levels."""
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    if L < 0.05:
        return
    nk._wall_seg((ax, ay, 0), (bx, by, 0), thick, zlo - 0.8, zlo - 0.8, zhi + 0.02, zhi + 0.02, mat)
    ox, oy = low[0] * thick / 2, low[1] * thick / 2
    nk._wall_seg((ax + ox, ay + oy, 0), (bx + ox, by + oy, 0), 0.18, zlo - 0.3, zlo - 0.3, zlo + 0.5, zlo + 0.5, cap)
    if zhi - zlo > 1.6:
        nk._wall_seg((ax + ox, ay + oy, 0), (bx + ox, by + oy, 0), 0.14, zhi - 0.42, zhi - 0.42, zhi - 0.2, zhi - 0.2, cap)
    px, py = low[0] * 0.3, low[1] * 0.3
    if iron:
        railing((ax + px, ay + py), (bx + px, by + py), h=1.25, z=zhi, collide=False, rings=False, step=0.34)
        top = 1.3
    elif parapet:
        nk._wall_seg((ax + px, ay + py, 0), (bx + px, by + py, 0), 0.36, zhi, zhi, zhi + parapet, zhi + parapet, mat)
        nk._wall_seg((ax + px, ay + py, 0), (bx + px, by + py, 0), 0.52, zhi + parapet, zhi + parapet, zhi + parapet + 0.1,
                     zhi + parapet + 0.1, cap)
        top = parapet
    else:
        top = 0.0
    if collide:
        nk.collider_box((ax + bx) / 2 + px, (ay + by) / 2 + py, L + 0.3, 0.5, _box_yaw(a, b), z0=zlo - 1.2, z1=zhi + top + 0.8)
    if occlude and zhi - zlo >= 2.5:
        nk.occluder(a, b, zlo - 0.5, zhi)


def iron_stair(a, b, width, block_under=True, rail="gold", ground=None):
    """An open iron stair from a (foot) to b (head), with handrails; walkers get a ramp. Colliders are stepped so
    the rails only stop people on the stair, and the low space under it is closed to people on the ground."""
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d.normalize()
    s = Vector((-d.y, d.x, 0)) * (width / 2)
    n = max(1, int(round((b.z - a.z) / 0.18)))
    run, h = L / n, (b.z - a.z) / n
    yaw = math.atan2(d.x, -d.y) + PI
    up = Vector((0, 0, 1))
    for i in range(n):
        c = a + d * (run * (i + 0.5))
        nk.box((width, run + 0.03, 0.05), (c.x, c.y, a.z + h * (i + 1) - 0.05), "iron", yaw=yaw)
    for k in (-1, 1):
        nk.tube([a + s * k - up * 0.12, b + s * k - up * 0.12], 0.07, "iron", sides=4)
        nk.tube([a + s * k + up * 1.05, b + s * k + up * 1.05], 0.035, rail, sides=5)
        nk.tube([a + s * k + up * 0.55, b + s * k + up * 0.55], 0.02, "iron", sides=3)
        m = max(2, int(L / 1.1))
        for i in range(m + 1):
            p = (a + s * k).lerp(b + s * k, i / m)
            nk.tube([p - up * 0.1, p + up * 1.05], 0.025, "iron", sides=4)
    pieces = max(1, int(math.ceil(L / 1.4)))
    for i in range(pieces):
        t0, t1 = i / pieces, (i + 1) / pieces
        z0, z1 = a.z + (b.z - a.z) * t0, a.z + (b.z - a.z) * t1
        c = a.lerp(b, (t0 + t1) / 2)
        for k in (-1, 1):
            q = c + s * k * 1.08
            nk.collider_box(q.x, q.y, 0.16, L / pieces + 0.05, yaw, z0=z0 - 0.5, z1=z1 + 1.7)
        g = ground if ground is not None else nk.ground(c.x, c.y, a.z)
        if block_under and 0.7 < z0 - g < 2.3:
            nk.collider_box(c.x, c.y, width + 0.3, L / pieces + 0.05, yaw, z0=g - 1.0, z1=z0 + 0.2)
    nk.walk([a - s, a + s, b + s, b - s])
    return n


def canvas_wall(points, z, h=3.2, mats=("velvet_purple", CANVAS), stripe=1.0, scallop=0.35, collide=True, poles=True):
    """A roofless tent wall: striped canvas hung between poles along 2D points, with a scalloped top edge."""
    k = 0
    for a, b in zip(points, points[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(L / stripe)))
        for i in range(n):
            p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            q = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            both([(p[0], p[1], z), (q[0], q[1], z), (q[0], q[1], z + h), (m[0], m[1], z + h + scallop), (p[0], p[1], z + h)],
                 mats[k % len(mats)])
            k += 1
        if poles:
            for p in (a, b):
                nk.cyl(0.07, h + 0.9, (p[0], p[1], z), "gold", seg=6)
                bead((p[0], p[1], z + h + 1.0), 0.13, "gold")
        nk.tube([(a[0], a[1], z + h + 0.02), (b[0], b[1], z + h + 0.02)], 0.03, "gold", sides=4)
        if collide:
            nk.collider_box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L + 0.2, 0.3, _box_yaw(a, b), z0=z - 1.0, z1=z + h + 0.5)


def star_thread(a, b, sag=0.9, n=9, mats=("neon_gold", "bulb", "neon_violet"), seed=0, size=(0.16, 0.28)):
    """Paper stars hung on threads from a sagging line between two 3D points."""
    R = random.Random(seed * 101 + 7)
    A, B = Vector(a), Vector(b)
    pts = [A.lerp(B, i / (n + 1)) - Vector((0, 0, sag * math.sin(PI * i / (n + 1)))) for i in range(n + 2)]
    nk.tube(pts, 0.013, "iron", sides=3)
    yaw = math.atan2(B.y - A.y, B.x - A.x)
    for i in range(1, n + 1):
        q = pts[i]
        drop = R.uniform(0.15, 0.9)
        nk.tube([q, q - Vector((0, 0, drop))], 0.007, "gold", sides=3)
        f = F(q.x, q.y, yaw + R.uniform(-0.6, 0.6), q.z - drop - 0.22)
        star(f, (0, 0, 0), R.uniform(*size), mats[(i + seed) % len(mats)], spin=R.uniform(-0.3, 0.3))


def hatboxes(x, y, z, heights=(3, 2, 4), seed=0, r=0.34):
    """Cedar hatboxes with gold bands, stacked; heights = boxes per stack."""
    R = random.Random(seed * 53 + 1)
    for i, nbox in enumerate(heights):
        a = i * TAU / max(1, len(heights)) + R.uniform(0, 1)
        cx, cy = x + (0.0 if len(heights) == 1 else math.cos(a) * r * 1.25), y + (0.0 if len(heights) == 1 else math.sin(a) * r * 1.25)
        zz = z
        for k in range(nbox):
            rr = r * R.uniform(0.82, 1.08)
            hh = R.uniform(0.3, 0.42)
            nk.cyl(rr, hh, (cx + R.uniform(-0.04, 0.04), cy + R.uniform(-0.04, 0.04), zz), ("wood_dark", "velvet_purple", "velvet_red")[(i + k) % 3],
                   seg=10)
            nk.cyl(rr + 0.015, 0.05, (cx, cy, zz + hh - 0.06), "gold", seg=10, caps=False)
            zz += hh


def ride_car(x, y, z, yaw, curtain=0.5, glow=False):
    """A sleeping Maybe: a high-backed dark-ride car for two with one curtain on a brass rod."""
    f = F(x, y, yaw, z)
    f.box((1.9, 2.3, 0.3), (0, 0, 0.18), "velvet_purple", bevel=0.08)
    f.box((2.0, 2.4, 0.08), (0, 0, 0.16), "gold")
    f.box((1.9, 0.18, 1.9), (0, 1.06, 0.4), "velvet_purple", bevel=0.06)          # the high back
    arch_panel(f, 1.7, 1.2, 0.95, "velvet_red", z=0.9, depth=0.06)
    for s in (-1, 1):
        f.box((0.14, 1.9, 0.75), (s * 0.88, 0.1, 0.45), "velvet_purple", bevel=0.04)
        f.cyl(0.03, 1.9, (s * 0.9, -0.95, 0.45), "gold", seg=5)
        f.cyl(0.2, 0.08, (s * 0.75, -0.7, 0.02), "iron", seg=8, rot=(0, PI / 2, 0))
        f.cyl(0.2, 0.08, (s * 0.75, 0.7, 0.02), "iron", seg=8, rot=(0, PI / 2, 0))
    f.box((1.5, 0.6, 0.16), (0, 0.6, 0.62), "velvet_red", bevel=0.05)             # the bench
    f.tube([(-0.9, -0.95, 2.33), (0.9, -0.95, 2.33)], 0.025, "gold", sides=5)
    w = 1.8 * curtain
    both([f.p(-0.9, -0.97, 2.3), f.p(-0.9 + w, -0.97, 2.3), f.p(-0.9 + w * 0.92, -1.02, 0.75), f.p(-0.9, -0.97, 0.7)], "velvet_red")
    if glow:
        f.sphere(0.09, (0.6, 0.2, 1.5), "window_violet", seg=6, rings=4)
    f.collider(0, 0, 2.0, 2.4)


def plaque(text, x, y, z, yaw, w=1.5, h=0.6, style="wood", post=1.25, sub=""):
    """A small sign on an iron post; (x, y, z) = foot of the post."""
    f = F(x, y, yaw, z)
    if post:
        f.cyl(0.045, post + h * 0.5, (0, 0.05, 0), "iron", seg=6)
        nk.collider_circle(x, y, 0.16, z0=z - 1.0, z1=z + 2.2)
    f.sign(text, (0, 0, post + h * 0.5), w, h, style=style, sub=sub)


def lectern(x, y, yaw, z=0.0):
    """Gold passport podium (STAMP hexwood)."""
    f = F(x, y, yaw, z)
    f.cyl(0.34, 0.12, (0, 0, 0), "gold", seg=10)
    f.cyl(0.11, 0.9, (0, 0, 0.12), "gold", seg=8, r2=0.08)
    f.sphere(0.13, (0, 0, 0.6), "gold", seg=8, rings=5)
    f.box((0.66, 0.48, 0.07), (0, 0, 1.03), "gold", rot=(0.4, 0, 0))
    f.box((0.52, 0.36, 0.05), (0, -0.03, 1.09), "cloth_white", rot=(0.4, 0, 0))
    star(f, (0, 0.28, 1.5), 0.17, "neon_gold")
    f.circle(0, 0, 0.36)
    nk.mark("STAMP", "hexwood", (x, y, z), yaw)


def gravestone(x, y, z, yaw, h=1.0, kind=0):
    s = F(x, y, yaw, z - 0.1)
    if kind % 4 == 3:
        s.box((0.18, 0.18, h + 0.5), (0, 0, 0), PALE)
        s.box((0.8, 0.18, 0.18), (0, 0, h), PALE)
    else:
        arch_panel(s, 0.7, h * 0.7, 0, PALE, depth=0.18, k=0.55 + (kind % 3) * 0.2)
    nk.collider_circle(x, y, 0.4, z0=z - 1.0, z1=z + 2.0)


def lantern_post(x, y, z, h=3.6, glow="window_violet", arm=0.75, yaw=0.0, pumpkin_top=False):
    """Tall iron post with a swinging lantern on a bracket (the Hexwood street lamp of the old land)."""
    c, s = math.cos(yaw), math.sin(yaw)
    nk.cyl(0.09, h, (x, y, z), "iron", seg=8)
    nk.cyl(0.2, 0.3, (x, y, z), "iron", seg=8, r2=0.1)
    nk.tube([(x, y, z + h - 0.1), (x + 0.35 * c, y + 0.35 * s, z + h + 0.3), (x + arm * c, y + arm * s, z + h + 0.15)], 0.05, "iron")
    lantern((x + arm * c, y + arm * s, z + h - 0.85), 1.0, glow=glow, chain=0.28)
    if pumpkin_top:
        pumpkin(x, y, z + h - 0.05, 0.26, EAST)
    nk.collider_circle(x, y, 0.2, z0=z - 1.0, z1=z + 2.6)


def wisteria_fall(pos, length=1.1, width=0.3, R=None):
    """A raceme of wisteria in one material (the legacy one needs three)."""
    R = R or rng
    x, y, z = pos
    n = int(5 + length * 5)
    for i in range(n):
        t = i / n
        w = width * (1 - t * 0.8)
        blob((x + R.uniform(-w, w) * 0.6, y + R.uniform(-w, w) * 0.6, z - t * length), 0.07 + 0.12 * (1 - t), "wisteria", tall=1.3)
