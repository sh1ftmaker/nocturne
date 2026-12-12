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
PUMPKIN = nk.mat_def("hex_pumpkin", "#e8721c", 0.55, 0.0, "#ff6a0a", 0.6)
PUMPKIN_FACE = nk.mat_def("hex_pumpkin_face_glow", "#ffb040", 0.4, 0.0, "#ff9a20", 2.0)
AMBER = nk.mat_def("hex_lantern_amber", "#ffc070", 0.4, 0.0, "#ffb050", 2.5)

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
    V, T = _OCT_V, _OCT_F
    c = Vector(pos)
    nk.add([c + v * r * 1.15 for v in V], T, mat, group, True)


try:
    import nklight as _L
except Exception:                                          # noqa: BLE001
    _L = None
BULB_MARKS = True


def bulbs(points, spacing=0.4, r=0.07, mat="bulb", pattern="twinkle", color="#ffcf7a"):
    """A row of bulbs: one BULBS mark (docs/light/AUTHORING.md), geometry only if nklight is missing."""
    if _L is not None and BULB_MARKS and len(points) > 1:
        _L.bulbs([tuple(p) for p in points], spacing=max(spacing, 0.35), color=color, pattern=pattern,
                 size=max(0.25, r * 4.0))
        return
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
    seg, rings = 8, 4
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
                   (s * r * 0.32, y0 + r * 0.04, r * 1.18)], [[0, 1, 2]], PUMPKIN_FACE)
        grin = [(-0.55, 0.62), (-0.3, 0.42), (-0.12, 0.55), (0, 0.38), (0.12, 0.55), (0.3, 0.42),
                (0.55, 0.62), (0.28, 0.24), (0, 0.18), (-0.28, 0.24)]
        f.add([(a * r, y0 + abs(a) * r * 0.22 - 0.01, b * r) for a, b in grin],
              [list(range(len(grin)))], "bulb")


def lantern(pos, s=1.0, glow=None, chain=0.0):
    """Wrought-iron lantern; pos = bottom of the cage."""
    x, y, z = pos
    glow = AMBER if glow in (None, "window_warm", "window_violet") and s < 1.2 else (glow or AMBER)
    nk.cyl(0.16 * s, 0.4 * s, (x, y, z + 0.06 * s), glow, seg=6, r2=0.22 * s, smooth=False)
    small = s <= 0.8                                       # small lanterns: no cage bars, no foot ring (seen from afar)
    for i in range(0 if small else 4):
        a = i * PI / 2 + PI / 4
        c, d = math.cos(a), math.sin(a)
        nk.tube([(x + c * 0.18 * s, y + d * 0.18 * s, z + 0.04 * s),
                 (x + c * 0.24 * s, y + d * 0.24 * s, z + 0.47 * s)], 0.018 * s, "iron", sides=3)
    nk.cyl(0.3 * s, 0.22 * s, (x, y, z + 0.46 * s), "iron", seg=6 if not small else 4, r2=0.04 * s, smooth=False)
    if not small:
        nk.cyl(0.2 * s, 0.06 * s, (x, y, z), "iron", seg=6, smooth=False)
    nk.sphere(0.05 * s, (x, y, z + 0.72 * s), "gold", seg=4, rings=3)
    if chain > 0:
        nk.tube([(x, y, z + 0.72 * s), (x, y, z + 0.72 * s + chain)], 0.015, "iron", sides=3)


FLAT_PICKETS = True


def railing(a, b, h=1.5, step=0.28, collide=True, z=0.0, rings=True, posts=(True, True), zhi=None, back=0.0):
    """Spiked wrought-iron railing from a to b (world x, y). zhi = the highest ground the piece stands against when it
    crosses a step (its collider reaches up to there; at z it only stopped a walker on the lower level). back = extra
    depth of the collider on the left of a to b (the outside): a prop or tree that squeezes a walker against a 0.3 m box
    pushes him out through it, a deep box pushes him back in."""
    a, b = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
    d = b - a
    L = d.length
    yaw = math.atan2(d.y, d.x)
    n = max(2, int(L / step))
    u = d / max(L, 1e-6)
    for i in range(n + 1):
        q = a + d * (i / n)
        tall = h + (0.12 if i % 2 == 0 else -0.08)
        if FLAT_PICKETS:                                    # one flat spear, both faces: 6 triangles
            w = 0.03
            both([q - u * w, q + u * w, q + u * w + Vector((0, 0, tall)), q + Vector((0, 0, tall + 0.16)),
                  q - u * w + Vector((0, 0, tall))], "iron")
        else:
            nk.box((0.045, 0.045, tall), q, "iron", yaw=yaw)
            nk.cyl(0.06, 0.18, q + Vector((0, 0, tall)), "iron", seg=4, r2=0, caps=False, smooth=False)
    mid = a + d * 0.5
    for zz in (0.25, h - 0.28):
        nk.box((L, 0.06, 0.06), (mid.x, mid.y, z + zz), "iron", yaw=yaw)
    for i in range(int(L / 1.1) if rings else 0):
        q = a + d * ((i + 0.5) * 1.1 / L)
        nk.torus(0.17, 0.018, (q.x, q.y, z + h * 0.55), "iron", seg=10, sides=3, rot=(PI / 2, 0, 0), yaw=yaw)
    for q, on in zip((a, b), posts):
        if not on:
            continue
        nk.box((0.18, 0.18, h + 0.25), q, "iron")
        nk.sphere(0.13, q + Vector((0, 0, h + 0.36)), "gold", seg=6, rings=4)
    if collide:
        c = mid + Vector((-u.y, u.x, 0)) * (back / 2)
        nk.collider_box(c.x, c.y, L, 0.3 + back, yaw, z0=z - 1.0, z1=max(z, z if zhi is None else zhi) + h + 1.2)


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


def tent(x, y, r, wall_h, roof_h, mats=("velvet_purple", "hex_lilac"), yaw=SOUTH, seg=16,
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
        bead(f.p(*e0, wall_h - 0.18), 0.09, "gold")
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
         colliders=True, marks=True, flat=(-0.05, 0.0175), skip_mats=(), scale=1.0, remap=None):
    """nk.Capture.take with any footprint: inside(x, y) -> bool in the OLD scene; the piece is turned by `yaw`
    about `pivot` (old x, y), scaled by `scale` and that point is put at `to` (new x, y) on height z.
    remap = {old material: new material} recolours what is copied. Returns triangles copied."""
    cx, cy = pivot
    remap = remap or {}
    M = (Matrix.Translation((to[0], to[1], z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(scale, 4)
         @ Matrix.Translation((-cx, -cy, 0)))
    n0 = len(nk._manifest)
    cap.moves.append(((cx, cy), M, yaw))
    tris, moved = 0, set()
    for gid, (pv, kind) in cap.groups.items():
        if dyn and gid not in cap.taken_groups and inside(pv.x, pv.y):
            moved.add(gid)
            cap.taken_groups.add(gid)
            if gid not in nk._groups:
                nk._groups[gid] = (M @ pv, kind)
    static_bulbs = []
    for key, b in cap.buckets.items():
        gid, mat = key[0], key[1]
        if mat in skip_mats:
            continue
        mat = remap.get(mat, mat)
        if mat == "bulb" and BULB_ISLANDS and (gid is None or gid == "sky" or gid in moved):
            V = b["v"]
            if gid is None or gid == "sky":
                if not geometry:
                    continue
                done = cap.taken_faces[key]
                fs = [n for n, f in enumerate(b["f"]) if n not in done and all(inside(V[i].x, V[i].y) for i in f)]
                done.update(fs)
            else:
                fs = list(range(len(b["f"])))
            for c, r in _islands(V, [b["f"][n] for n in fs]):
                w = M @ c
                if gid is None or gid == "sky":
                    static_bulbs.append(tuple(w))
                    if _L is None:
                        bead(w, r * scale, "bulb")
                else:
                    bead(w, r * scale, "bulb", gid)
                tris += 8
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
    if static_bulbs and _L is not None:
        _L.bulb_points(static_bulbs, pattern="twinkle", size=0.3)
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
    if scale != 1.0:                                       # sizes of what was moved shrink with it
        for m in nk._manifest[n0:]:
            for k in ("w", "d", "r", "h"):
                if isinstance(m["props"].get(k), (int, float)):
                    m["props"][k] = round(m["props"][k] * scale, 3)
    return tris


BULB_ISLANDS = True


def _islands(V, faces):
    """Group faces into connected little shapes (bulbs): [(centre Vector, radius)]."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    key = lambda v: (round(v.x, 3), round(v.y, 3), round(v.z, 3))   # noqa: E731
    for f in faces:
        ks = [key(V[i]) for i in f]
        for k in ks[1:]:
            ra, rb = find(ks[0]), find(k)
            if ra != rb:
                parent[ra] = rb
    groups = {}
    for f in faces:
        for i in f:
            groups.setdefault(find(key(V[i])), {})[key(V[i])] = V[i]
    out = []
    for pts in groups.values():
        P = list(pts.values())
        c = sum(P, Vector()) / len(P)
        out.append((c, max(0.03, max((p - c).length for p in P))))
    return out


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
    nk.cyl(0.09, h, (x, y, z), "iron", seg=5)
    nk.cyl(0.2, 0.3, (x, y, z), "iron", seg=6, r2=0.1)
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


# =====================================================================================================
# v3 rebuild (the steepened park): rock, bridges over the ravine, waterfalls, the crooked midway kit
# =====================================================================================================
ROCK = nk.mat_def("hex_rock", "#3b3247", 0.93)
ROCK_DARK = nk.mat_def("hex_rock_dark", "#272130", 0.95)
MOSS = nk.mat_def("hex_moss", "#1f3329", 0.95)
POISON = nk.mat_def("hex_poison", "#86ff6e", 0.4, 0.0, "#3dff4a", 3.2)
POISON_WATER = nk.mat_def("hex_poison_water", "#1d5c36", 0.05, 0.1, "#27c957", 0.8, 0.86)
LILAC = nk.mat_def("hex_lilac", "#b58ad8", 0.75)
PLUM = nk.mat_def("hex_plum", "#4b2b52", 0.85)
TIMBER = nk.mat_def("hex_timber", "#24161f", 0.8)
ROOF_A = nk.mat_def("hex_roof_violet", "#5a2a7c", 0.65)
ROOF_B = nk.mat_def("hex_roof_lilac", "#9a62c4", 0.65)
WIN_ORANGE = nk.mat_def("hex_window_orange", "#ffb466", 0.4, 0.0, "#ff8a2a", 2.6)
WIN_GREEN = nk.mat_def("hex_window_green", "#9dffb0", 0.4, 0.0, "#3dff6a", 2.6)
SHINGLE = nk.mat_def("hex_shingle", "#2b1838", 0.7, 0.1)
ORANGE = nk.mat_def("hex_orange", "#ff9a3a", 0.4, 0.0, "#ff7a10", 3.5)


def _h(i, k, seed):
    """Deterministic noise in -1..1."""
    v = math.sin(i * 12.9898 + k * 78.233 + seed * 37.719) * 43758.5453
    return (v - math.floor(v)) * 2 - 1


def rock_face(pts, zlo, zhi, seed=0, lean=1.0, cell=1.2, rough=0.38, mat=None, flip=False, occlude=True):
    """A jagged rock wall along a 2D polyline that faces the RIGHT of its direction of travel (flip: the left).
    zlo / zhi: heights of its foot and top (numbers, or f(x, y)). The foot stands lean/2 out on the low side,
    the top lean/2 back, so it covers a terrain cliff cell drawn on the same line."""
    P = nk._resample([(p[0], p[1]) for p in pts], cell)
    if flip:
        P = P[::-1]
    n = len(P)
    lo = [zlo(*p) if callable(zlo) else zlo for p in P]
    hi = [zhi(*p) if callable(zhi) else zhi for p in P]
    m = max(1, int(math.ceil(max(h - l for h, l in zip(hi, lo)) / cell)))
    V = []
    for i, p in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, ty) or 1.0
        nx, ny = ty / L, -tx / L
        for k in range(m + 1):
            t = k / m
            edge = k in (0, m)
            j = 0.0 if (k == m) else rough * _h(i, k, seed)
            off = lean * (0.5 - t) + j * (0.4 if edge else 1.0)
            z = lo[i] - 0.6 + (hi[i] - lo[i] + 0.6) * t + (0 if edge else 0.35 * rough * _h(k, i, seed + 3))
            V.append((p[0] + nx * off, p[1] + ny * off, z))
    F_ = []
    for i in range(n - 1):
        for k in range(m):
            a = i * (m + 1) + k
            F_.append([a, a + m + 1, a + m + 2, a + 1])
    nk.add(V, [[f[0], f[1], f[2]] for f in F_] + [[f[0], f[2], f[3]] for f in F_], mat or ROCK, None, False)
    if occlude:
        for i in range(0, n - 1, max(1, int(6 / cell))):
            j = min(n - 1, i + max(1, int(6 / cell)))
            z0, z1 = min(lo[i:j + 1]), min(hi[i:j + 1])
            if z1 - z0 >= 3.0:
                nk.occluder(P[i], P[j], z0 - 0.5, z1 - 0.3)


def boulder(x, y, z, r, seed=0, mat=None, squash=0.7):
    """A faceted rock (20 triangles) half sunk in the ground."""
    R = random.Random(seed * 17 + 3)
    leaf_clump((x, y, z + r * 0.2), r, R, mat=mat or ROCK, squash=squash)


def rope_bridge(a, b, width=3.2, sag=0.55, post_h=2.4):
    """Plank bridge on ropes from a to b (deck centre line, 3D). Walk surface, rope rails with colliders, timber
    posts with lanterns at both ends. Returns deck_z(t)."""
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d.normalize()
    s = Vector((-d.y, d.x, 0))
    yaw = math.atan2(d.x, -d.y) + PI

    def top(t):
        return a.z + (b.z - a.z) * t - sag * math.sin(PI * t)

    def P(t, off, dz=0.0):
        q = a + d * (L * t) + s * off
        return Vector((q.x, q.y, top(t) + dz))
    n = max(4, int(L / 0.42))
    for i in range(n):
        t = (i + 0.5) / n
        q = P(t, 0)
        nk.box((width - 0.1, L / n - 0.07, 0.07), (q.x, q.y, q.z - 0.07), "wood" if i % 3 else "wood_dark", yaw=yaw)
    segs = 10
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        nk.walk([P(t0, -width / 2), P(t0, width / 2), P(t1, width / 2), P(t1, -width / 2)])
        for k in (-1, 1):
            m = (P(t0, k * width / 2) + P(t1, k * width / 2)) / 2
            nk.collider_box(m.x, m.y, 0.3, L / segs + 0.05, yaw, z0=min(top(t0), top(t1)) - 0.5, z1=max(top(t0), top(t1)) + 1.8)
    # a tarred backing board under the planks: the 7 cm gaps between them showed nothing (sky, then the ravine floor)
    for i in range(16):
        t0, t1 = i / 16, (i + 1) / 16
        q = [P(t0, -width / 2 + 0.05, -0.078), P(t0, width / 2 - 0.05, -0.078), P(t1, width / 2 - 0.05, -0.078), P(t1, -width / 2 + 0.05, -0.078)]
        up = (q[1] - q[0]).cross(q[2] - q[0]).z >= 0
        nk.add(q, [[0, 1, 2, 3] if up else [3, 2, 1, 0]], "wood_dark")
    for k in (-1, 1):
        off = k * (width / 2 + 0.05)
        nk.tube([P(i / 16, off, -0.1) for i in range(17)], 0.06, "wood_dark", sides=4)          # stringers
        hand = [P(i / 16, off, 1.1) + Vector((0, 0, sag * 0.55 * math.sin(PI * i / 16))) for i in range(17)]
        nk.tube(hand, 0.045, "sand", sides=5)
        mid = [P(i / 16, off, 0.55) + Vector((0, 0, sag * 0.3 * math.sin(PI * i / 16))) for i in range(17)]
        nk.tube(mid, 0.03, "sand", sides=4)
        for i in range(1, 16):
            nk.tube([P(i / 16, off, -0.08), hand[i]], 0.015, "sand", sides=3)
        for t, end in ((0.0, a), (1.0, b)):
            q = P(t, off) - d * (0.25 if t == 0 else -0.25)
            nk.cyl(0.17, post_h + 0.6, (q.x, q.y, end.z - 0.6), "wood_dark", seg=6, smooth=False)
            nk.cyl(0.24, 0.12, (q.x, q.y, end.z + post_h), "iron", seg=6)
            lantern((q.x, q.y, end.z + post_h + 0.12), 0.75, glow="window_warm" if k < 0 else "window_violet")
            nk.collider_circle(q.x, q.y, 0.25, z0=end.z - 1, z1=end.z + 2.5)
    return top


def covered_bridge(a, b, width=3.6, clear=3.4, seed=0, roof=None, lean=0.25):
    """A crooked covered timber bridge from a to b (floor centre line, 3D; it may climb): a stepped plank floor
    over a smooth walk ramp, board walls to the hip with lit window bays above, a sagging shingle roof that
    leans to one side, truss underneath. Colliders keep walkers inside."""
    roof = roof or SHINGLE
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d.normalize()
    s = Vector((-d.y, d.x, 0))
    yaw = math.atan2(d.x, -d.y) + PI
    R = random.Random(seed)
    rise = b.z - a.z

    def fz(t):
        return a.z + rise * t

    def P(t, off, dz=0.0):
        q = a + d * (L * t) + s * off
        return Vector((q.x, q.y, fz(t) + dz))
    nst = max(2, int(abs(rise) / 0.16)) if abs(rise) > 0.3 else int(L / 0.5)
    for i in range(nst):                                   # the floor: treads (steps when it climbs)
        t0, t1 = i / nst, (i + 1) / nst
        zz = fz(t1) if rise > 0 else fz(t0)
        c = P((t0 + t1) / 2, 0)
        nk.box((width, L / nst + 0.02, 0.22), (c.x, c.y, zz - 0.2), "wood" if i % 2 else "wood_dark", yaw=yaw)
    nk.walk([P(0, -width / 2, 0.08), P(0, width / 2, 0.08), P(1, width / 2, 0.08), P(1, -width / 2, 0.08)])
    w2 = width / 2 + 0.12
    nb = max(3, int(L / 1.7))
    for k in (-1, 1):                                      # walls, posts, windows
        for i in range(nb):
            t0, t1 = i / nb, (i + 1) / nb
            p0, p1 = P(t0, k * w2), P(t1, k * w2)
            nk._wall_seg(p0, p1, 0.14, p0.z - 0.3, p1.z - 0.3, p0.z + 1.05, p1.z + 1.05, "wood_dark")
            nk._wall_seg(p0, p1, 0.12, p0.z + clear - 0.75, p1.z + clear - 0.75, p0.z + clear, p1.z + clear, "wood_dark")
            nk._wall_seg(p0, p1, 0.08, p0.z + 1.05, p1.z + 1.05, p0.z + clear - 0.75, p1.z + clear - 0.75, PLUM)
            m_ = P((t0 + t1) / 2, k * (w2 + 0.05))         # one small orange window per bay, with shutters
            wy = math.atan2(d.x, -d.y) + (PI / 2 if k > 0 else -PI / 2)
            wf = F(m_.x, m_.y, wy, m_.z)
            wf.box((0.8, 0.08, 1.2), (0, 0, 1.35), WIN_ORANGE)
            for sx in (-0.62, 0.62):
                wf.box((0.42, 0.06, 1.25), (sx, -0.04, 1.33), "wood_dark", rot=(0, 0.06 * sx, 0))
            nk.box((0.22, 0.26, clear + 0.35), (p0.x, p0.y, p0.z - 0.35), "wood", yaw=yaw)
            m = (p0 + p1) / 2
            nk.collider_box(m.x, m.y, 0.3, L / nb + 0.05, yaw, z0=min(p0.z, p1.z) - 0.6, z1=max(p0.z, p1.z) + clear)
        q = P(1, k * w2)
        nk.box((0.22, 0.26, clear + 0.35), (q.x, q.y, q.z - 0.35), "wood", yaw=yaw)
    # the roof: a gable that sags in the middle and leans
    nr = 12
    ov = 0.7
    ridge, eaveL, eaveR = [], [], []
    for i in range(nr + 1):
        t = -ov / L + (1 + 2 * ov / L) * i / nr
        sagz = -0.6 * math.sin(PI * min(1, max(0, t))) + 0.35 * (abs(2 * t - 1) ** 3)
        base = P(t, 0, clear + sagz)
        ridge.append(base + s * lean + Vector((0, 0, 1.9 + 0.15 * _h(i, 1, seed))))
        eaveL.append(base - s * (w2 + 0.65) + Vector((0, 0, -0.15)))
        eaveR.append(base + s * (w2 + 0.65) + Vector((0, 0, -0.15 + 0.2 * lean)))
    for i in range(nr):
        hexq = lambda A, B: ([A[i], A[i + 1], B[i + 1], B[i]])
        q1 = hexq(eaveL, ridge)
        q2 = hexq(ridge, eaveR)
        rm = ROOF_A if i % 2 else ROOF_B                   # the house roofs' two violet stripes
        both([*q1], rm)
        both([*q2], rm)
    nk.tube(ridge, 0.09, "gold", sides=4)
    for E in (eaveL, eaveR):
        nk.tube(E, 0.06, "wood_dark", sides=4)
    for t in (0.3, 0.7):                                   # two little cupolas with bent tips
        i = int(round((t + ov / L) / (1 + 2 * ov / L) * nr))
        c = ridge[i]
        nk.box((0.9, 0.9, 1.0), (c.x, c.y, c.z - 0.3), PLUM, yaw=yaw)
        nk.box((0.4, 0.95, 0.5), (c.x, c.y, c.z + 0.05), WIN_ORANGE, yaw=yaw)
        f_ = F(c.x, c.y, yaw, c.z + 0.7)
        stripes_cone(f_, [(0.85, 0), (0.45, 0.7), (0.18, 1.5), (0.02, 2.1)], (ROOF_A, ROOF_B), 6)
        nk.tube([(c.x, c.y, c.z + 2.75), (c.x + 0.35 * s.x, c.y + 0.35 * s.y, c.z + 3.2)], 0.03, "gold", sides=3)
    for t in (0.0, 1.0):                                   # gable boards at both ends
        q = P(t, 0, clear - 0.4 * 0)
        r = P(t, 0, clear) + s * lean + Vector((0, 0, 1.75))
        both([q - s * (w2 + 0.1), q + s * (w2 + 0.1), r], "wood_dark")
    # truss underneath
    for k in (-1, 1):
        nk.tube([P(0, k * (w2 - 0.1), -0.3), P(1, k * (w2 - 0.1), -0.3)], 0.14, "wood_dark", sides=4)
        low = [P(i / 8, k * (w2 - 0.1), -0.3 - 1.2 * math.sin(PI * i / 8)) for i in range(9)]
        nk.tube(low, 0.11, "wood_dark", sides=4)
        for i in range(1, 8):
            nk.tube([low[i], P(i / 8, k * (w2 - 0.1), -0.3)], 0.06, "wood", sides=3)
    for i in range(2, nb, 3):                              # lanterns inside
        q = P((i + 0.5) / nb, 0, clear - 0.35)
        lantern((q.x, q.y, q.z - 0.7), 0.7, glow="window_warm", chain=0.35)


def taper(points, r0, r1, mat="black", sides=5, tip=True):
    """A branch: rings shrinking from r0 to r1 along a polyline, closed to a point at the end (tip=True)."""
    P = [Vector(p) for p in points]
    n = len(P)
    V, Fc = [], []
    for i, c in enumerate(P):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((1, 0, 0))
        u = t.cross(up).normalized()
        v = t.cross(u)
        r = r0 + (r1 - r0) * i / max(1, n - 1)
        if tip and i == n - 1:
            V.append(c)
            Fc += [[(i - 1) * sides + j, (i - 1) * sides + (j + 1) % sides, i * sides] for j in range(sides)]
            break
        for j in range(sides):
            a = j * TAU / sides + i * 0.7
            V.append(c + (u * math.cos(a) + v * math.sin(a)) * r)
        if i:
            Fc += [[(i - 1) * sides + j, (i - 1) * sides + (j + 1) % sides, i * sides + (j + 1) % sides, i * sides + j]
                   for j in range(sides)]
    nk.add(V, Fc, mat, None, False)


def gnarled_tree(x, y, z, h=7.0, seed=0, lanterns=2, glow="window_warm", lean=None, hat=False, crows=0, girth=1.0,
                 hollow=None, twigs=False, low=None):
    """A dead, twisted Hexwood tree: a thick writhing trunk that splits, crooked bare branches clawing up and out,
    a few lanterns. hat=True crowns it with a huge crooked witch's hat."""
    R = random.Random(seed * 131 + 7)
    lean = R.uniform(0, TAU) if lean is None else lean
    pts = [Vector((x, y, z - 0.4))]
    for i in range(1, 6):                                  # a writhing trunk: wobbles round and twists
        wob = 0.25 * i * (1.0 + 0.35 * math.sin(i * 2.3 + seed))
        pts.append(Vector((x + math.cos(lean + i * 1.1) * wob, y + math.sin(lean + i * 1.1) * wob, z + h * 0.11 * i)))
    radii = [0.62, 0.48, 0.4, 0.33, 0.27, 0.2]
    s = h / 7.0
    V, Fc = [], []
    for i, (c, r) in enumerate(zip(pts, radii)):
        for j in range(7):
            a = j * TAU / 7 + i * 0.5
            rr = r * s * girth ** (1.0 - i / 6) * (1.0 + 0.18 * _h(i, j, seed))
            V.append((c.x + rr * math.cos(a), c.y + rr * math.sin(a), c.z))
        if i:
            Fc += [[(i - 1) * 7 + j, (i - 1) * 7 + (j + 1) % 7, i * 7 + (j + 1) % 7, i * 7 + j] for j in range(7)]
    nk.add(V, Fc, "black", None, True)
    for k in range(4):                                     # roots
        a = lean + k * TAU / 4 + R.uniform(-0.4, 0.4)
        nk.tube([pts[0] + Vector((0, 0, 0.9)), pts[0] + Vector((math.cos(a) * 1.2 * s * girth, math.sin(a) * 1.2 * s * girth, 0.35))],
                0.16 * s * girth, "black", sides=4)
    if hollow is not None:                                             # a glowing hollow in the trunk, facing `hollow` (yaw)
        hf = F(x, y, hollow, z)
        r0 = 0.62 * s * girth
        hf.add([(-0.32 * girth, -r0 - 0.02, 0.5), (0.32 * girth, -r0 - 0.02, 0.5), (0.2 * girth, -r0 - 0.02, 1.7),
                (0.0, -r0 - 0.02, 2.0), (-0.22 * girth, -r0 - 0.02, 1.6)], [[0, 1, 2, 3, 4]], ORANGE)
    hang = []
    nb = 7
    for k in range(nb):
        a = lean + k * TAU / nb + R.uniform(-0.3, 0.3)
        p0 = pts[3 + k % 3]
        if low is not None and p0.z < z + low:             # keep the lowest branch above head height
            p0 = pts[min(5, 3 + k % 3 + 1)] if pts[min(5, 3 + k % 3 + 1)].z >= z + low else pts[5]
        L = h * R.uniform(0.22, 0.34)
        p1 = p0 + Vector((math.cos(a) * L, math.sin(a) * L, h * R.uniform(0.05, 0.16)))
        if low is not None:
            p1.z = max(p1.z, z + low + 0.2)
        mid = p0.lerp(p1, 0.5) + Vector((0, 0, 0.12 * L * math.sin(k * 1.7)))
        p2 = p1 + Vector((math.cos(a + 0.8) * L * 0.6, math.sin(a + 0.8) * L * 0.6, h * R.uniform(0.1, 0.2)))
        p3 = p2 + Vector((math.cos(a - 0.5) * L * 0.4, math.sin(a - 0.5) * L * 0.4, h * R.uniform(-0.02, 0.12)))
        taper([p0, mid, p1, p2, p3], 0.19 * s, 0.03 * s, sides=5)        # one crooked branch tapering to a claw
        taper([p1, p1 + Vector((-math.sin(a) * 0.9 * s, math.cos(a) * 0.9 * s, 0.8 * s))], 0.06 * s, 0.0, sides=3)
        if twigs:                                          # a third level of fine twigs
            for j, (q, sp) in enumerate(((p2, 0.5), (p3, -0.6), (mid, 1.2))):
                b = a + sp + R.uniform(-0.3, 0.3)
                taper([q, q + Vector((math.cos(b) * 0.7 * s, math.sin(b) * 0.7 * s, 0.45 * s)),
                       q + Vector((math.cos(b + 0.4) * 1.2 * s, math.sin(b + 0.4) * 1.2 * s, 0.6 * s))], 0.035 * s, 0.0, sides=3)
        hang.append(p1.lerp(p2, 0.5))
    for k in range(lanterns):
        q = hang[(k * 3) % nb]
        if k >= nb:                                        # more lanterns than branches: hang them further out
            p2 = hang[k % nb]
            q = p2 + (p2 - pts[3]) * 0.35
        lantern((q.x, q.y, q.z - 1.3 + 0.35 * (k % 3)), 0.75, glow=glow if k % 2 == 0 else "window_violet", chain=0.9)
    for k in range(crows):
        q = hang[(k * 2 + 1) % nb]
        crow(q.x, q.y, q.z + 0.04, R.uniform(0, TAU))
    if hat:
        top = pts[5] + Vector((0, 0, 0.2))
        witch_hat(top.x, top.y, top.z, 2.6 * s, seed)
    nk.collider_circle(x, y, 0.7 * s, z0=z - 1.0, z1=z + 3.0)
    return pts[5]


def witch_hat(x, y, z, r, seed=0, mat="velvet_purple", band="gold"):
    """A huge crooked witch's hat: a wavy brim and a tall cone that bends over at the tip."""
    n = 20
    brim = []
    for i in range(n):
        a = i / n * TAU
        brim.append((x + r * math.cos(a), y + r * math.sin(a), z + 0.18 * r * math.sin(2 * a + seed)))
    inner = [(x + 0.55 * r * math.cos(i / n * TAU), y + 0.55 * r * math.sin(i / n * TAU), z + 0.05 * r) for i in range(n)]
    nk.add(brim + inner, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], mat)
    nk.add(brim + inner, [[n + i, n + (i + 1) % n, (i + 1) % n, i] for i in range(n)], mat)
    pts = [Vector((x, y, z))]
    for k in range(1, 6):
        t = k / 5
        pts.append(Vector((x + 0.5 * r * t ** 2.2, y + 0.15 * r * t ** 2, z + 1.9 * r * t - 0.35 * r * t ** 3)))
    rings = [0.55 * r * (1 - k / 5) ** 0.9 + 0.02 for k in range(6)]
    V, Fc = [], []
    m = 10
    for k, (c, rr) in enumerate(zip(pts, rings)):
        for i in range(m):
            a = i / m * TAU
            V.append((c.x + rr * math.cos(a), c.y + rr * math.sin(a), c.z))
        if k:
            Fc += [[(k - 1) * m + i, (k - 1) * m + (i + 1) % m, k * m + (i + 1) % m, k * m + i] for i in range(m)]
    nk.add(V, Fc, mat, None, True)
    nk.torus(0.56 * r, 0.06 * r, (x, y, z + 0.12 * r), band, seg=20, sides=5)
    nk.box((0.3 * r, 0.06 * r, 0.24 * r), (x + 0.56 * r, y, z + 0.02 * r), band, yaw=PI / 2)


def crow(x, y, z, yaw=0.0):
    f = F(x, y, yaw, z)
    f.sphere(0.13, (0, 0, 0.16), "black", seg=6, rings=4, scale=(1, 1.5, 0.9))
    f.sphere(0.08, (0, -0.2, 0.3), "black", seg=6, rings=4)
    f.cyl(0.03, 0.1, (0, -0.28, 0.3), "gold", seg=4, r2=0, rot=(PI / 2, 0, 0))
    tail = [(0, 0.15, 0.18), (0.06, 0.45, 0.12), (-0.06, 0.45, 0.12)]
    f.add(tail + tail, [[0, 1, 2], [3, 5, 4]], "black")       # two-sided: the back face on its own vertices


def booth(x, y, yaw, z, w=4.2, d=2.8, mats=("velvet_purple", "gold"), lean=0.12, goods=0, seed=0, ground=None):
    """A lopsided midway booth: a crooked counter, posts that lean, a striped awning roof that dips to one side,
    a lit back wall with prizes. Front faces `yaw`."""
    f = F(x, y, yaw, z)
    gz = z if ground is None else ground
    if z - gz > 0.05:
        f.box((w + 0.3, d + 0.3, z - gz + 0.4), (0, 0, gz - z - 0.4), "stone_gothic")
    f.box((w, d, 0.18), (0, 0, 0), "wood_dark")
    f.box((w - 0.2, 0.5, 1.05), (0, -d / 2 + 0.3, 0.18), mats[0], bevel=0.04)
    f.box((w + 0.1, 0.7, 0.08), (0, -d / 2 + 0.3, 1.23), mats[1])
    f.box((w - 0.1, 0.12, 2.6), (0, d / 2 - 0.1, 0.18), "wood_dark")
    f.box((w - 0.5, 0.06, 1.5), (0, d / 2 - 0.2, 1.0), "window_warm")
    hl, hr = 3.2 + lean * w, 3.2 - lean * w
    for sx, hh in ((-w / 2 + 0.1, hl), (w / 2 - 0.1, hr)):
        for sy in (-d / 2 + 0.1, d / 2 - 0.1):
            f.tube([(sx, sy, 0.1), (sx + 0.12 * _h(int(sx * 10), int(sy * 10), seed), sy, hh)], 0.07, "wood", sides=5)
    n = 8
    for i in range(n):
        u0, u1 = -w / 2 - 0.3 + (w + 0.6) * i / n, -w / 2 - 0.3 + (w + 0.6) * (i + 1) / n
        h0 = hl + (hr - hl) * (i / n)
        h1 = hl + (hr - hl) * ((i + 1) / n)
        both([f.p(u0, -d / 2 - 0.6, h0 - 0.45), f.p(u1, -d / 2 - 0.6, h1 - 0.45), f.p(u1, d / 2 + 0.1, h1 + 0.5), f.p(u0, d / 2 + 0.1, h0 + 0.5)],
             mats[0] if i % 2 else LILAC)
        both([f.p(u0, -d / 2 - 0.6, h0 - 0.45), f.p(u1, -d / 2 - 0.6, h1 - 0.45), f.p((u0 + u1) / 2, -d / 2 - 0.62, (h0 + h1) / 2 - 0.85)],
             mats[0] if i % 2 == 0 else LILAC)
    f.bulbs([(-w / 2 - 0.3 + (w + 0.6) * i / 12, -d / 2 - 0.62, hl + (hr - hl) * i / 12 - 0.5) for i in range(13)], spacing=0.45, r=0.07)
    R = random.Random(seed)
    for i in range(int(w / 0.6)):
        px = -w / 2 + 0.5 + i * 0.6
        if goods == 0:
            pumpkin(*f.p(px, d / 2 - 0.4, 1.35)[:2], z + 1.35, R.uniform(0.15, 0.22), yaw, glow_face=(i % 2 == 0))
        elif goods == 1:
            f.sphere(0.16, (px, d / 2 - 0.4, 1.65 + 0.3 * (i % 2)), ("velvet_pink", "velvet_purple", "candy_mint")[i % 3], seg=8, rings=5)
        else:
            f.cyl(0.18, 0.04, (px, d / 2 - 0.4, 1.75), ("velvet_purple", "plush_black")[i % 2], seg=10)
            f.cyl(0.09, 0.3, (px, d / 2 - 0.4, 1.79), ("velvet_purple", "plush_black")[i % 2], seg=8, r2=0.01)
    f.collider(0, 0, w + 0.2, d + 0.2)


def turret(x, y, z, r=1.3, h=7.0, roof_h=4.0, mats=("velvet_purple", "plush_black"), flag="velvet_red", ground=None, seg=10):
    """A crooked striped turret: a stone drum, a lit window band, a tall striped cone that leans."""
    gz = z if ground is None else ground
    nk.cyl(r + 0.15, z - gz + 0.6, (x, y, gz - 0.6), "stone_gothic", seg=seg, smooth=False)
    nk.cyl(r, h, (x, y, z), "stone_gothic", seg=seg, smooth=False)
    nk.cyl(r + 0.2, 0.25, (x, y, z + h * 0.55), PALE, seg=seg, smooth=False)
    for i in range(4):
        a = i * PI / 2 + PI / 4
        f = F(x + math.cos(a) * r, y + math.sin(a) * r, a + PI / 2, z)
        f.box((0.45, 0.12, 1.0), (0, 0, h * 0.62), "window_warm" if i % 2 else ORANGE)
    nk.cyl(r + 0.45, 0.3, (x, y, z + h), PALE, seg=seg, smooth=False)
    f = F(x, y, 0, z + h + 0.3)
    stripes_cone(f, [(r + 0.6, 0), (r * 0.7, roof_h * 0.35), (r * 0.3, roof_h * 0.75), (0.05, roof_h)], mats, 12)
    f.cyl(0.04, 1.4, (0, 0, roof_h - 0.1), "gold", seg=5)
    pen = [(0, 0, roof_h + 1.25), (1.1, 0.1, roof_h + 1.0), (0, 0, roof_h + 0.8)]
    f.add(pen + pen, [[0, 1, 2], [3, 5, 4]], flag)             # two-sided: the back face on its own vertices
    nk.collider_circle(x, y, r + 0.2, z0=z - 1.0, z1=z + h)


def gallows_lamp(x, y, z, h=6.0, yaw=0.0, glow="window_warm"):
    """A crooked gibbet post that hangs a big lantern out over the path."""
    f = F(x, y, yaw, z)
    f.box((0.32, 0.32, h), (0, 0, 0), "wood_dark")
    f.box((0.3, 2.4, 0.3), (0, -1.0, h - 0.3), "wood_dark")
    f.tube([(0, 0, h - 1.4), (0, -1.0, h - 0.3)], 0.08, "wood_dark", sides=4)
    lantern(f.p(0, -1.95, h - 1.65), 1.3, glow=glow, chain=0.75)
    f.circle(0, 0, 0.3)


def iron_fence(points, z=None, h=1.3, step=0.62, post_every=6.0, back=0.0):
    """Spiked iron railing along a 2D polyline on the ground (z None), at a fixed height, or at z(x, y).
    A gilt-capped post at the ends and about every `post_every` metres."""
    run = 0.0
    n = len(points)
    for k, (a, b) in enumerate(zip(points, points[1:])):
        def zz(p):
            return nk.ground(*p) if z is None else (z(*p) if callable(z) else z)
        za, zb = zz(a), zz(b)
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        run += seg
        post_a = k == 0
        post_b = k == n - 2 or run >= post_every
        if post_b:
            run = 0.0
        if abs(za - zb) < 0.3:
            railing(a, b, h=h, step=step, z=(za + zb) / 2, rings=False, posts=(post_a, post_b), back=back)
        else:
            m = max(1, int(seg / 2.0))
            for i in range(m):
                p = (a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m)
                q = (a[0] + (b[0] - a[0]) * (i + 1) / m, a[1] + (b[1] - a[1]) * (i + 1) / m)
                railing(p, q, h=h, step=step, z=min(zz(p), zz(q)), rings=False, posts=(post_a and i == 0, post_b and i == m - 1),
                        zhi=max(zz(p), zz(q)), back=back)


def stone_stair_rail(a, b, width, h=1.0):
    """Iron handrails along both sides of a flight given foot a and head b (3D)."""
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0)).normalized()
    s = Vector((-d.y, d.x, 0)) * (width / 2 - 0.1)
    for k in (-1, 1):
        nk.tube([a + s * k + Vector((0, 0, h)), b + s * k + Vector((0, 0, h))], 0.04, "gold", sides=5)
        L = (b - a).length
        for i in range(int(L / 1.6) + 1):
            p = (a + s * k).lerp(b + s * k, i / max(1, int(L / 1.6)))
            nk.tube([p, p + Vector((0, 0, h))], 0.03, "iron", sides=4)


def witch_tower(x, y, z, r=2.4, h=11.0, seed=0, ground=None, yaw=0.0):
    """A crooked stone tower crowned by a giant bent witch's hat: the Hexwood skyline's signature."""
    gz = z if ground is None else ground
    f = F(x, y, yaw, z)
    nk.cyl(r + 0.3, z - gz + 1.0, (x, y, gz - 0.6), "stone_gothic", seg=10, smooth=False)
    pts = []
    for k in range(5):                                     # a leaning, bulging drum in five courses
        pts.append((0.25 * k * k / 4, 0.12 * k, h * k / 4))
    for k in range(4):
        (ax, ay, az), (bx, by, bz) = pts[k], pts[k + 1]
        rr = r * (1.0 + 0.06 * math.sin(k * 1.7 + seed))
        f.cyl(rr, bz - az, (ax, ay, az), "stone_gothic", seg=10, r2=rr * 0.97, smooth=False)
        f.cyl(rr + 0.12, 0.22, (ax, ay, az), PALE, seg=10, smooth=False)
    for k, zz in enumerate((2.0, 5.2, 8.2)):              # lit lancets round the drum
        for a in range(3):
            t = a * TAU / 3 + k * 0.9
            g = F(*f.p(math.cos(t) * r * 0.99 + pts[k + 1][0] * 0.6, math.sin(t) * r * 0.99).to_2d(), yaw + t + PI / 2, z)
            window(g, 0, zz, 0.0, 0.7, 1.7, glow=("window_warm", ORANGE, "window_violet")[(a + k) % 3])
    top = f.p(*pts[4])
    nk.cyl(r + 0.5, 0.35, (top.x, top.y, top.z), PALE, seg=12, smooth=False)
    witch_hat(top.x, top.y, top.z + 0.3, r * 1.55, seed)
    nk.collider_circle(x, y, r + 0.35, z0=gz - 1.0, z1=z + 4.0)
    nk.occluder((x - r * 0.7, y), (x + r * 0.7, y), gz - 0.5, z + h * 0.9)


def seat_bowl(cx, cy, z, r0, rows, depth, rise, a0, a1, seg=14, seat="velvet_red", step="stone_gothic"):
    """Curved rows of seats rising away from a stage at (cx, cy): row k spans radii r0 + k*depth .. + depth, its
    floor at z + (k + 1) * rise, between angles a0 and a1. Walkable; a velvet bench along each row's back."""
    for k in range(rows):
        ra, rb = r0 + k * depth, r0 + (k + 1) * depth
        zz = z + (k + 1) * rise
        for i in range(seg):
            t0, t1 = a0 + (a1 - a0) * i / seg, a0 + (a1 - a0) * (i + 1) / seg
            poly = [(cx + ra * math.cos(t0), cy + ra * math.sin(t0)), (cx + rb * math.cos(t0), cy + rb * math.sin(t0)),
                    (cx + rb * math.cos(t1), cy + rb * math.sin(t1)), (cx + ra * math.cos(t1), cy + ra * math.sin(t1))]
            if (poly[1][0] - poly[0][0]) * (poly[2][1] - poly[0][1]) - (poly[1][1] - poly[0][1]) * (poly[2][0] - poly[0][0]) < 0:
                poly = poly[::-1]
            nk.deck(poly, zz, step, to_ground=True)
            rs = rb - 0.55
            q = [(cx + rs * math.cos(t0), cy + rs * math.sin(t0)), (cx + rs * math.cos(t1), cy + rs * math.sin(t1))]
            m = ((q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2)
            L = math.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1])
            nk.box((L + 0.02, 0.5, 0.42), (m[0], m[1], zz), seat, yaw=(t0 + t1) / 2 + PI / 2)
        nk.tube([(cx + (rb - 0.02) * math.cos(a0 + (a1 - a0) * i / 24), cy + (rb - 0.02) * math.sin(a0 + (a1 - a0) * i / 24), zz + 0.02)
                 for i in range(25)], 0.04, "gold", sides=4)


def stair_lamps(a, b, width, every=6.0, cheek_h=0.9, glow=("window_warm", "window_violet")):
    """Short iron lantern posts standing on the cheek walls of a flight, alternating sides."""
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d.normalize()
    s = Vector((-d.y, d.x, 0)) * (width / 2 + 0.14)
    n = max(1, int(L / every))
    for i in range(n + 1):
        t = (i + 0.5) / (n + 1)
        k = 1 if i % 2 else -1
        p = a.lerp(b, t) + s * k
        z = p.z + cheek_h
        nk.cyl(0.05, 1.5, (p.x, p.y, z), "iron", seg=6)
        lantern((p.x, p.y, z + 1.5), 0.7, glow=glow[i % len(glow)])


# =====================================================================================================
# round 2: the crooked house, the pavilion, the stone bridge, piers, kerbs, banner poles, the escarpment
# =====================================================================================================
def clampf(v, a, b):
    return a if v < a else b if v > b else v


def _lbox(L, x0, x1, y0, y1, z0, z1, mat):
    """A box given in a house's leaning local frame L(x, y, z) -> world (8 corners, so it can lean)."""
    V = [L(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    nk.add(V, [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]], mat)


try:
    import asset_hexhouse as _HEXHOUSE                     # the house kit (docs/maps/ASSETS.md), when it exists
except Exception:                                         # noqa: BLE001
    _HEXHOUSE = None


def house(fx, fy, yaw, z, w=7.5, d=7.5, floors=2, seed=0, shop=False, ground=None, roof_h=None, lean=None,
          occlude=True, kind=None, lod=0, light=False, **opts):
    """A crooked Hexwood house given the middle of its FRONT line (fx, fy), the way it faces (yaw) and its floor z.
    Every house in the land goes through here: when asset_hexhouse exists it builds the house; until then this
    makes one: plum walls that lean, a jettied upper floor, dark timbers, orange windows on every floor, a tall
    flared gable roof in two violet stripes with a bent finial; shop=True adds a striped awning and a shop window.
    Footprint w x d (6..10 x 6..10). Adds the collider and occluders. Returns the front centre at street level."""
    R = random.Random(seed * 7919 + 11)
    cx, cy = fx - math.sin(yaw) * d / 2, fy + math.cos(yaw) * d / 2
    gz = z if ground is None else ground
    h1, hu = 3.3, 2.9
    H = h1 + hu * (floors - 1)
    rh = roof_h or w * R.uniform(0.85, 1.05)
    if _HEXHOUSE is not None:
        prm = _HEXHOUSE.preset(kind) if kind else {}
        prm.update(width=clampf(w, 6.0, 10.0), depth=clampf(d, 7.0, 10.0), seed=seed, lod=lod, **opts)
        if shop:
            prm.update(shop=True, awning=True)
        if roof_h:
            prm["ridge"] = clampf(roof_h, 11.0, 15.0)
        if z - gz > 0.05:
            prm["foot"] = z - gz + 0.4
        info = _HEXHOUSE.build(fx, fy, z, yaw, **prm)
        nk.collider_box(*info["collider"], z0=gz - 1.5, z1=z + info["height"])
        if light and info.get("lantern_light"):
            nk.light(info["lantern_light"], "#ffb45a", 0.8, 9)
        H = info.get("eave", 8.0) - z if info.get("eave", 0) > z else 8.0
        if occlude:
            for a_, b_ in (((-w * 0.45, d * 0.5), (w * 0.45, d * 0.5)), ((0, d * 0.08), (0, d * 0.92))):
                pa = F(fx, fy, yaw, z).p(*a_)
                pb = F(fx, fy, yaw, z).p(*b_)
                nk.occluder((pa.x, pa.y), (pb.x, pb.y), gz - 0.5, z + H * 0.95)
        return info
    if True:
        f = F(cx, cy, yaw, z)
        lx = (lean if lean is not None else R.choice((-1, 1)) * R.uniform(0.05, 0.1))
        ly = R.uniform(-0.03, 0.05)

        def L(x, y, zz, k=1.0):
            return f.p(x + lx * zz * k, y + ly * zz * k, zz)
        if z - gz > 0.05:
            f.box((w + 0.3, d + 0.3, z - gz + 0.6), (0, 0, gz - z - 0.6), "stone_gothic")
        _lbox(L, -w / 2, w / 2, -d / 2, d / 2, 0, h1, PLUM)
        jet = 0.35
        for k in range(1, floors):
            z0 = h1 + hu * (k - 1)
            _lbox(L, -w / 2 - 0.1 * k, w / 2 + 0.1 * k, -d / 2 - jet * k, d / 2, z0, z0 + hu, PLUM)
            _lbox(L, -w / 2 - 0.1 * k - 0.05, w / 2 + 0.1 * k + 0.05, -d / 2 - jet * k - 0.06, -d / 2 - jet * k + 0.2, z0 - 0.12, z0 + 0.12, TIMBER)
        top = H
        fr = -d / 2 - jet * (floors - 1)
        wt = w / 2 + 0.1 * (floors - 1)
        # timbers on the front: corner posts and a post between bays
        nb = max(2, int(w / 2.4))
        for i in range(nb + 1):
            u = -w / 2 + w * i / nb
            _lbox(L, u - 0.11, u + 0.11, -d / 2 - 0.07, -d / 2 + 0.05, 0, h1, TIMBER)
        # windows: every floor, every bay (the middle of the ground floor is the door)
        for k in range(floors):
            z0 = 0.9 if k == 0 else h1 + hu * (k - 1) + 0.75
            yf = (-d / 2 if k == 0 else -d / 2 - jet * k) - 0.06
            for i in range(nb):
                u = -w / 2 + w * (i + 0.5) / nb
                if k == 0 and (i == nb // 2 or shop):
                    continue
                ww, hh = min(1.0, w / nb - 0.8), 1.35 if k else 1.4
                _lbox(L, u - ww / 2 - 0.1, u + ww / 2 + 0.1, yf - 0.02, yf + 0.04, z0 - 0.14, z0 + hh + 0.12, TIMBER)
                _lbox(L, u - ww / 2, u + ww / 2, yf - 0.05, yf, z0, z0 + hh, WIN_ORANGE)
            if k:                                          # one window each side, for alleys and corners
                for sx in (-1, 1):
                    xs = sx * (w / 2 + 0.1 * k + 0.03)
                    _lbox(L, xs - 0.04, xs + 0.04, -0.4, 0.5, z0, z0 + 1.2, WIN_ORANGE if (k + sx) % 2 else "window_warm")
        # the door (or the shop window), a lantern beside it
        u = -w / 2 + w * (nb // 2 + 0.5) / nb if not shop else 0.0
        if shop:
            _lbox(L, -w / 2 + 0.5, w / 2 - 0.5, -d / 2 - 0.08, -d / 2 - 0.02, 0.6, 2.6, WIN_ORANGE)
            _lbox(L, -w / 2 + 0.4, w / 2 - 0.4, -d / 2 - 0.12, -d / 2 - 0.04, 2.6, 2.8, TIMBER)
            for i in range(9):                             # striped awning
                u0, u1 = -w / 2 + 0.2 + (w - 0.4) * i / 9, -w / 2 + 0.2 + (w - 0.4) * (i + 1) / 9
                both([f.p(u0, -d / 2 - 0.1, 3.1), f.p(u1, -d / 2 - 0.1, 3.1), f.p(u1, -d / 2 - 1.5, 2.55), f.p(u0, -d / 2 - 1.5, 2.55)],
                     "velvet_purple" if i % 2 else LILAC)
        else:
            _lbox(L, u - 0.65, u + 0.65, -d / 2 - 0.08, -d / 2 + 0.02, 0, 2.3, "wood_dark")
            _lbox(L, u - 0.8, u + 0.8, -d / 2 - 0.12, -d / 2 - 0.02, 2.3, 2.5, TIMBER)
            q = L(u + 1.05, -d / 2 - 0.25, 2.0)
            lantern((q.x, q.y, q.z), 0.6, glow="window_warm")
        # the roof: gable to the street, flared eaves, two-violet stripes running down it
        segs = 4
        ns = max(6, int((d + 1.0 - fr - d / 2) / 0.95))
        y0, y1 = fr - 0.5, d / 2 + 0.4
        for side in (-1, 1):
            for i in range(ns):
                ya, yb = y0 + (y1 - y0) * i / ns, y0 + (y1 - y0) * (i + 1) / ns
                for j in range(segs):
                    t0, t1 = j / segs, (j + 1) / segs
                    xa, xb = side * (wt + 0.55) * (1 - t0), side * (wt + 0.55) * (1 - t1)
                    za, zb = top - 0.35 + rh * t0 ** 1.7, top - 0.35 + rh * t1 ** 1.7
                    quad = [L(xa, ya, za, 0.6), L(xa, yb, za, 0.6), L(xb, yb, zb, 0.6), L(xb, ya, zb, 0.6)]
                    if side < 0:
                        quad = quad[::-1]
                    nk.add(quad, [[0, 1, 2, 3]], ROOF_A if i % 2 else ROOF_B)
        prof = [((wt + 0.55) * (1 - j / segs), top - 0.35 + rh * (j / segs) ** 1.7) for j in range(segs + 1)]
        for yy, flip in ((fr - 0.02, False), (d / 2 + 0.02, True)):
            poly = [L(-px, yy, pz, 0.6) for px, pz in prof] + [L(px, yy, pz, 0.6) for px, pz in prof[::-1][1:]]
            nk.add(poly if flip else poly[::-1], [list(range(len(poly)))], PLUM)
        # bent finial at the street gable, a crooked chimney
        apex = L(0, fr - 0.5, top - 0.35 + rh, 0.6)
        bend = R.choice((-1, 1))
        nk.tube([apex, apex + Vector((0, 0, 0.9)), apex + Vector((bend * 0.5, 0, 1.5)), apex + Vector((bend * 1.0, 0, 1.4))],
                0.09, ROOF_A, sides=4)
        nk.cyl(0.03, 0.9, (apex.x, apex.y, apex.z), "iron", seg=4)
        c = L(wt * 0.45, d / 4, top + rh * 0.45, 0.6)
        nk.box((0.7, 0.7, 2.2), (c.x, c.y, c.z - 0.6), "stone_gothic", yaw=yaw + R.uniform(-0.15, 0.15))
    nk.collider_box(cx, cy, w + 0.3, d + 0.3, yaw, z0=gz - 1.5, z1=z + H + rh)
    if occlude:
        for a, b in (((-w * 0.45, 0), (w * 0.45, 0)), ((0, -d * 0.42), (0, d * 0.42))):
            pa = F(cx, cy, yaw, z).p(*a)
            pb = F(cx, cy, yaw, z).p(*b)
            nk.occluder((pa.x, pa.y), (pb.x, pb.y), gz - 0.5, z + H * 0.95)
    return (fx, fy, z)


def pavilion(x, y, z, r=4.0, h=3.4, roof_h=4.6, seg=12, mats=None, tree_seed=0, ground=None):
    """The round striped pavilion with a dead tree growing up through its roof: columns, a striped cone roof
    with a hole, bulbs on the eaves, a stone floor ring and benches inside facing the trunk."""
    gz = z if ground is None else ground
    nk.cyl(r + 0.5, z - gz + 0.35, (x, y, gz - 0.2), "stone_gothic", seg=seg * 2, smooth=False)
    nk.walk([(x + (r + 0.5) * math.cos(a), y + (r + 0.5) * math.sin(a), z + 0.15) for a in (0, 2.1, 4.2)])
    for i in range(seg):
        a = i * TAU / seg
        if i in (seg // 4 * 3,):                          # the way in (south) stays open
            pass
        nk.cyl(0.14, h, (x + r * math.cos(a), y + r * math.sin(a), z + 0.15), "gold" if i % 2 else "iron", seg=6)
    f = F(x, y, 0, z + 0.15 + h)
    mats = mats or (ROOF_A, ROOF_B)
    rings = [(r + 0.7, 0), (r * 0.7, roof_h * 0.4), (1.05, roof_h * 0.85)]
    stripes_cone(f, rings, mats, seg * 2)
    nk.cyl(r + 0.72, 0.55, (x, y, z + 0.15 + h - 0.5), "velvet_purple", seg=seg * 2, caps=False, smooth=False)   # valance
    nk.cyl(r + 0.74, 0.08, (x, y, z + 0.15 + h - 0.52), "gold", seg=seg * 2, caps=False, smooth=False)
    ring = [(x + (r + 0.72) * math.cos(i / 40 * TAU), y + (r + 0.72) * math.sin(i / 40 * TAU), z + 0.12 + h) for i in range(41)]
    bulbs(ring, spacing=0.5, r=0.08)
    gnarled_tree(x, y, z + 0.15, h + roof_h + 3.5, seed=tree_seed, lanterns=8, glow="window_warm", girth=1.5,
                 hollow=PI, crows=2)
    for k in range(3):
        a = k * TAU / 3 + 0.5
        bx, by = x + (r - 1.3) * math.cos(a), y + (r - 1.3) * math.sin(a)
        nk.box((1.6, 0.5, 0.45), (bx, by, z + 0.15), "velvet_purple", yaw=a + PI / 2)
    nk.collider_circle(x, y, 1.3, z0=z - 1, z1=z + 4)


def stone_bridge(a, b, width=3.4, arch_rise=3.0, seed=0, parapet=1.05, lamps=2):
    """An arched stone bridge from a to b (deck centre line, 3D; it may climb): stepped treads over a walk ramp,
    a pointed arch under it, battlemented parapets with colliders, a lantern on each end post."""
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d.normalize()
    s = Vector((-d.y, d.x, 0))
    yaw = math.atan2(d.x, -d.y) + PI
    rise = b.z - a.z

    def P(t, off, dz=0.0):
        q = a + d * (L * t) + s * off
        return Vector((q.x, q.y, a.z + rise * t + dz))
    n = max(4, int(abs(rise) / 0.16)) if abs(rise) > 0.3 else int(L / 0.6)
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        zz = a.z + rise * (t1 if rise > 0 else t0)
        c = P((t0 + t1) / 2, 0)
        nk.box((width, L / n + 0.02, 0.3), (c.x, c.y, zz - 0.3), "plaza_stone", yaw=yaw)
    nk.walk([P(0, -width / 2, 0.06), P(0, width / 2, 0.06), P(1, width / 2, 0.06), P(1, -width / 2, 0.06)])
    w2 = width / 2 + 0.25
    # the spandrels and the pointed arch soffit, both faces
    m = 16
    zlo = min(a.z, b.z) - arch_rise - 0.8
    for k in (-1, 1):
        V, Fc = [], []
        for i in range(m + 1):
            t = i / m
            u = abs(2 * t - 1)
            soffit = -0.45 - arch_rise * (1 - u ** 1.6)
            V.append(P(t, k * w2, -0.3))
            V.append(P(t, k * w2, soffit))
        for i in range(m):
            q = [2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1]
            Fc.append(q if k > 0 else q[::-1])
        nk.add(V, Fc, "stone_gothic")
    V, Fc = [], []
    for i in range(m + 1):
        t = i / m
        u = abs(2 * t - 1)
        soffit = -0.45 - arch_rise * (1 - u ** 1.6)
        V.append(P(t, -w2, soffit))
        V.append(P(t, w2, soffit))
    for i in range(m):
        Fc.append([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2])
    nk.add(V, Fc, ROCK_DARK)
    for k in (-1, 1):                                      # parapets with merlons
        p0, p1 = P(0, k * (w2 - 0.12)), P(1, k * (w2 - 0.12))
        nk._wall_seg(p0, p1, 0.28, p0.z - 0.3, p1.z - 0.3, p0.z + parapet, p1.z + parapet, "stone_gothic")
        nm = max(2, int(L / 1.6))
        for i in range(nm):
            q = P((i + 0.5) / nm, k * (w2 - 0.12), parapet)
            nk.box((0.36, 0.6, 0.35), (q.x, q.y, q.z), "stone_gothic", yaw=yaw)
        mm = (p0 + p1) / 2
        nk.collider_box(mm.x, mm.y, 0.35, L + 0.3, yaw, z0=min(p0.z, p1.z) - 0.6, z1=max(p0.z, p1.z) + 2.0)
        for t in (0.0, 1.0)[:lamps]:
            q = P(t, k * (w2 - 0.12))
            nk.box((0.6, 0.6, parapet + 0.9), (q.x, q.y, q.z - 0.3), "stone_gothic", yaw=yaw)
            lantern((q.x, q.y, q.z + parapet + 0.6), 0.8, glow="window_warm" if k < 0 else WIN_ORANGE)
    return P


def pier_lantern(x, y, z, h=1.9, glow="window_warm", pumpkins=True, seed=0):
    """A stone pier with a lantern on top (and a pumpkin at its foot): the land's fence and rim post."""
    nk.box((0.62, 0.62, h), (x, y, z - 0.3), "stone_gothic", bevel=0.04)
    nk.box((0.78, 0.78, 0.14), (x, y, z - 0.3 + h), PALE)
    lantern((x, y, z - 0.16 + h), 0.75, glow=glow)
    if pumpkins and seed % 2 == 0:
        pumpkin(x + 0.55, y + 0.1, z, 0.26 + 0.05 * (seed % 3), seed * 1.3, glow_face=(seed % 4 == 0))
    nk.collider_circle(x, y, 0.42, z0=z - 1, z1=z + h)


def spikes(points, z, h=0.55, step=0.45):
    """A row of iron spikes on a wall top (2D polyline at height z)."""
    P = nk._resample([(p[0], p[1]) for p in points], step)
    nk.tube([(p[0], p[1], z + 0.1) for p in P], 0.035, "iron", sides=4)
    for p in P:
        nk.cyl(0.035, h, (p[0], p[1], z), "iron", seg=3, r2=0.0)


def kerb(points, lift=0.0):
    """A low stone kerb along a 2D polyline on the ground."""
    P = nk._resample([(p[0], p[1]) for p in points], 1.5)
    for p, q in zip(P, P[1:]):
        za, zb = nk.ground(*p), nk.ground(*q)
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        L_ = math.hypot(q[0] - p[0], q[1] - p[1])
        nk.box((0.32, L_ + 0.05, 0.18), (m[0], m[1], min(za, zb) - 0.05 + lift), PALE,
               yaw=math.atan2(q[0] - p[0], -(q[1] - p[1])))


def banner_pole(x, y, z, yaw, h=5.2, mats=("velvet_purple", "velvet_red"), seed=0):
    """An iron pole hung with a long swallow-tailed banner (red for pennants only, violet otherwise)."""
    nk.cyl(0.07, h, (x, y, z), "iron", seg=6)
    nk.sphere(0.13, (x, y, z + h + 0.05), "gold", seg=6, rings=4)
    f = F(x, y, yaw, z)
    m = mats[seed % len(mats)]
    f.box((0.06, 0.08, 0.08), (0.5, 0, h - 0.2), "iron")
    ban = [(0.1, 0, h - 0.25), (0.95, 0, h - 0.25), (0.95, 0, h - 2.6), (0.52, 0, h - 2.2), (0.1, 0, h - 2.6)]
    f.add(ban + ban, [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5]], m)    # two-sided: the back face on its own vertices
    f.box((0.85, 0.1, 0.06), (0.52, 0, h - 0.55), "gold")
    nk.collider_circle(x, y, 0.2, z0=z - 1, z1=z + 2.4)


def bollard(x, y, z, glow="window_warm"):
    """A knee-high iron lamp post on a stair cheek or a kerb."""
    nk.cyl(0.06, 0.7, (x, y, z), "iron", seg=4)
    nk.cyl(0.11, 0.26, (x, y, z + 0.68), AMBER, seg=4, r2=0.14, smooth=False)
    nk.cyl(0.17, 0.14, (x, y, z + 0.94), "iron", seg=4, r2=0.0)


def flight_dressing(a, b, width, every=3.0, cheek_h=0.9, strings=True):
    """Light a flight of steps without real lights: lamp bollards every `every` m on both cheeks and a string of
    bulbs and pennants overhead from foot to head."""
    a, b = Vector(a), Vector(b)
    d = Vector((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d.normalize()
    s = Vector((-d.y, d.x, 0)) * (width / 2 + 0.14)
    n = max(1, int(L / every))
    for i in range(n + 1):
        t = i / n
        for k in (-1, 1):
            p = a.lerp(b, t) + s * k
            bollard(p.x, p.y, p.z + cheek_h + 0.05 * (1 - t), glow=WIN_ORANGE if (i + (k > 0)) % 2 else "window_warm")
    if strings and L > 6:
        pa, pb = a + s * 1.0 + Vector((0, 0, 3.9)), b - s * 1.0 + Vector((0, 0, 3.9))
        nk.garland(tuple(pa), tuple(pb), sag=0.6, spacing=0.55, colors=("bulb", ORANGE, "bulb", "neon_violet"))
        for k in (-1, 1):
            for t in (0.0, 1.0):
                p = a.lerp(b, t) + s * k * 1.05
                nk.cyl(0.06, 4.0, (p.x, p.y, p.z + cheek_h - 0.2), "iron", seg=5)


def escarpment(pts, ztop, zbot=-26.0, seed=0, cell=2.6, out=6.0, flip=False):
    """The land's outer cliff: a rock face hanging down from just under the rim (ztop, number or f(x, y)) to the
    fog far below, leaning outward as it falls, along a 2D polyline (it faces the RIGHT of travel; flip = left)."""
    P = nk._resample([(p[0], p[1]) for p in pts], cell)
    if flip:
        P = P[::-1]
    n = len(P)
    hi = [ztop(*p) if callable(ztop) else ztop for p in P]
    m = 9
    V = []
    for i, p in enumerate(P):
        a_, b_ = P[max(0, i - 1)], P[min(n - 1, i + 1)]
        tx, ty = b_[0] - a_[0], b_[1] - a_[1]
        Ln = math.hypot(tx, ty) or 1.0
        nx, ny = ty / Ln, -tx / Ln
        for k in range(m + 1):
            t = k / m
            z = hi[i] + (zbot - hi[i]) * t ** 0.8
            off = out * t ** 1.3 + 1.1 * _h(i, k, seed) * (0.2 + t) + (1.6 * _h(i // 3, 7, seed) if k in (3, 4, 6) else 0)
            V.append((p[0] + nx * off, p[1] + ny * off, z + 0.6 * _h(k, i, seed + 1)))
    Fc = []
    for i in range(n - 1):
        for k in range(m):
            q = i * (m + 1) + k
            Fc.append([q, q + 1, q + m + 2])
            Fc.append([q, q + m + 2, q + m + 1])
    nk.add(V, Fc, ROCK, None, False)


def lip_stones(a, b, seed=0):
    """A lip of rock where a fall leaves the cliff: a slab under the line a-b (2D) with two split-stones."""
    a, b = Vector(a), Vector(b)
    m = (a + b) / 2
    L = (b - a).length
    yaw = math.atan2(b.x - a.x, -(b.y - a.y))
    nk.box((L + 0.8, 1.4, 0.6), (m.x, m.y, a.z - 0.55), ROCK_DARK, yaw=yaw)
    for t in (0.3, 0.72):
        q = a.lerp(b, t)
        boulder(q.x, q.y, q.z - 0.4, 0.45, seed=seed + int(t * 10), mat=ROCK_DARK)


# ================================================================ export hygiene (cleanup pass)
def disc_on(cx, cy, r, mat, lift=0.03, inner=0.0, seg=40, rings=None):
    """nk.disc_on without its zero-area triangles: with inner=0 the first ring of nk's is quads whose two inner
    corners are both the centre, so half its triangles are degenerate (the bake's contact skirts re-cut them
    into duplicate faces, which glTF export rejects). Here the centre ring is a fan of real triangles."""
    rings = rings or max(1, int((r - inner) / 1.5))
    h = lambda x, y: (nk.terrain_height(x, y) or 0.0) + lift      # noqa: E731
    for k in range(rings):
        ra, rb = inner + (r - inner) * k / rings, inner + (r - inner) * (k + 1) / rings
        for i in range(seg):
            a0, a1 = i / seg * TAU, (i + 1) / seg * TAU
            pb = [(cx + rb * math.cos(a0), cy + rb * math.sin(a0)), (cx + rb * math.cos(a1), cy + rb * math.sin(a1))]
            if ra < 1e-6:
                pts = [(cx, cy)] + pb
                nk.add([(x, y, h(x, y)) for x, y in pts], [[0, 1, 2]], mat, None, True)
                continue
            pts = [(cx + ra * math.cos(a0), cy + ra * math.sin(a0))] + pb + [(cx + ra * math.cos(a1), cy + ra * math.sin(a1))]
            nk.add([(x, y, h(x, y)) for x, y in pts], [[0, 1, 2], [0, 2, 3]], mat, None, True)


def drop_hidden_twins(report="HEX"):
    """Remove pairs of coincident, opposite-facing faces where two solids touch: the end caps between the segments
    of an nk.wall / _wall_seg run or an nk.bridge, a box butting into the next. They are inside the masonry,
    never seen, and the bake's knots turn each pair into one face given twice, which glTF export flags as an
    invalid mesh. A two-sided card or sheet (a piece whose EVERY face has such a twin) is left alone. Static
    buckets only. Returns the number of triangles removed."""
    keyed, pieces = {}, {}
    for key, b in nk._buckets.items():
        if key[0] is not None or not b["f"]:
            continue
        F, V = b["f"], b["v"]
        par = list(range(len(V)))

        def root(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        for f in F:
            for i in f[1:]:
                ra, rb = root(f[0]), root(i)
                if ra != rb:
                    par[ra] = rb
        for fi, f in enumerate(F):
            if len(f) < 3:
                continue
            pc = (key, root(f[0]))
            pieces[pc] = pieces.get(pc, 0) + 1
            pk = frozenset((round(V[i][0], 3), round(V[i][1], 3), round(V[i][2], 3)) for i in f)
            if len(pk) != len(f):
                continue
            n = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]])
            keyed.setdefault(pk, []).append((key, fi, n, pc))
    pairs = [h for h in keyed.values() if len(h) == 2 and h[0][2].dot(h[1][2]) < 0 and h[0][3] != h[1][3]]
    twinned = {}
    for h in pairs:
        for _k, _fi, _n, pc in h:
            twinned[pc] = twinned.get(pc, 0) + 1
    drop = {}
    for h in pairs:
        if all(twinned[pc] < pieces[pc] for _k, _fi, _n, pc in h):     # neither side is a two-sided card
            for key, fi, _n, _pc in h:
                drop.setdefault(key, set()).add(fi)
    tris = 0
    for key, idx in drop.items():
        b = nk._buckets[key]
        keep = [i for i in range(len(b["f"])) if i not in idx]
        tris += sum(len(b["f"][i]) - 2 for i in idx)
        if b.get("nkbake_x"):                              # exclude ranges are face index ranges: remap them
            before = [0]
            for i in range(len(b["f"])):
                before.append(before[-1] + (0 if i in idx else 1))
            b["nkbake_x"] = [(before[n0], before[min(n1, len(b["f"]))], r_, c_) for n0, n1, r_, c_ in b["nkbake_x"]]
        b["f"] = [b["f"][i] for i in keep]
        b["s"] = [b["s"][i] for i in keep]
    print(f"{report} hidden twin faces dropped: {sum(len(v) for v in drop.values())} ({tris} triangles)")
    return tris


def lips_on_face(margin=0.08, far=2.6, ids=None):
    """Bring every WATERFALL lip that lies inside the masonry it pours from forward onto the face (docs/water
    AUTHORING.md v1.2 'Lip on the face'), measured as the web runtime measures it (water/index.js, buried()):
    rays come back at the lip from `far` m in front, at two depths under it and three places along it; if all
    of them strike stone, the lip moves forward by the least of those protrusions plus `margin`. Run after all
    geometry is built (it reads nk's buckets); falls with cave= or steps are left alone. Returns {id: metres}."""
    from mathutils.bvhtree import BVHTree
    marks = [m for m in nk._manifest if m["kind"] == "WATERFALL" and (ids is None or m["id"] in ids)
             and not m["props"].get("cave") and not m["props"].get("steps") and len(m["props"].get("top") or ()) == 2]
    if not marks:
        return {}
    B = lambda p: Vector((p[0], -p[2], p[1]))                       # three -> Blender  # noqa: E731
    boxes = []
    for m in marks:
        a, b = B(m["props"]["top"][0]), B(m["props"]["top"][1])
        boxes.append((min(a.x, b.x) - far - 1, max(a.x, b.x) + far + 1, min(a.y, b.y) - far - 1, max(a.y, b.y) + far + 1,
                      a.z - 2.0, a.z + 1.0))
    verts, tris = [], []
    for (gid, mat, _c), bk in nk._buckets.items():
        if not bk["f"] or nk._alpha(mat) or any(w in mat for w in nk._NO_MERGE):
            continue
        V = bk["v"]
        for f in bk["f"]:
            ps = [V[i] for i in f]
            if not any(all(x0 <= p.x <= x1 and y0 <= p.y <= y1 and z0 <= p.z <= z1 for p in ps) or
                       (min(p.x for p in ps) <= x1 and max(p.x for p in ps) >= x0 and min(p.y for p in ps) <= y1
                        and max(p.y for p in ps) >= y0 and min(p.z for p in ps) <= z1 and max(p.z for p in ps) >= z0)
                       for x0, x1, y0, y1, z0, z1 in boxes):
                continue
            n = len(verts)
            verts.extend(ps)
            tris.extend([n, n + j, n + j + 1] for j in range(1, len(ps) - 1))
    if not tris:
        return {}
    bvh = BVHTree.FromPolygons(verts, tris)
    moved = {}
    for m in marks:
        a, b = B(m["props"]["top"][0]), B(m["props"]["top"][1])
        fc = Vector((math.sin(m["yaw"]), -math.cos(m["yaw"]), 0.0))
        drop = m["props"]["drop"]
        ll = (b - a).length
        if ll < 1.6:                                               # the runtime widens a narrow lip first
            k = (1.6 - ll) / 2 / ll
            a, b = a - (b - a) * k, b + (b - a) * k
        least = None
        for h in (min(0.35, drop * 0.2), min(0.9, drop * 0.45)):
            for t in (0.25, 0.5, 0.75):
                o = a.lerp(b, t) + fc * far - Vector((0, 0, h))
                hit = bvh.ray_cast(o, -fc, far - 0.02)
                if hit[0] is None:
                    least = None
                    break
                least = far - hit[3] if least is None else min(least, far - hit[3])
            else:
                continue
            break
        if least is None or least <= 0.04:
            continue
        k = min(least, 2.2) + margin
        sh = fc * k
        m["props"]["top"] = [[round(p[0] + sh.x, 3), p[1], round(p[2] - sh.y, 3)] for p in m["props"]["top"]]
        m["pos"] = [round(m["pos"][0] + sh.x, 3), m["pos"][1], round(m["pos"][2] - sh.y, 3)]
        moved[m["id"]] = round(k, 2)
    print("HEX lips brought onto the face:", moved)
    return moved


# ================================================================ polish: stairs without coplanar faces
def stairs(a, b, width, mat="plaza_stone", rise=0.17, side=None, cheek=None, cheek_h=0.9, cheek_gap=0.02):
    """nk.stairs with the two coplanar faults taken out (the tread lay 2 mm over the block top, and the cheek wall's
    inner face lay in the block's side face). The tread is the stepped block's own top (nothing stands proud of it),
    the cheek stands cheek_gap off the blocks and sinks into the ground. The walk ramp runs through the middle of the
    treads; only the cheek colliders are laid (as nk.stairs does, the blocks themselves have none)."""
    a, b, d, s, L = nk._span(a, b, width)
    if b.z < a.z:
        a, b = b, a
        d = -d
        s = -s
    n = max(1, int(round((b.z - a.z) / rise)))
    run, h = L / n, (b.z - a.z) / n
    yaw = math.atan2(d.x, -d.y) + math.pi
    foot = min(nk.terrain_height(a.x, a.y) or a.z, a.z) - 0.3
    _p3 = lambda v, z: (v.x, v.y, z)
    blk = mat if side is None else side
    left, right = s, -s

    def quad(pts, mt, want):
        """one quad with its normal toward `want` (a direction), no matter how the corners were given"""
        v = [Vector(q) for q in pts]
        nrm = (v[1] - v[0]).cross(v[2] - v[0])
        nk.add(v, [[0, 1, 2, 3] if nrm.dot(want) >= 0 else [3, 2, 1, 0]], mt)
    # one solid with a stepped outline: every face once (the old row of overlapping boxes laid the blocks' side
    # faces on top of each other), the tread is the block's own top at the true height (no second sheet over it)
    for i in range(n):
        u0, u1 = a + d * (run * i), a + d * (run * (i + 1))
        z1 = a.z + h * (i + 1)
        zr = foot if i == 0 else z1 - h
        for sd in (left, right):
            quad([_p3(u0 + sd, foot), _p3(u1 + sd, foot), _p3(u1 + sd, z1), _p3(u0 + sd, z1)],
                 blk, sd)
        quad([_p3(u0 - s, zr), _p3(u0 + s, zr), _p3(u0 + s, z1), _p3(u0 - s, z1)], blk, -d)
        quad([_p3(u0 - s, z1), _p3(u0 + s, z1), _p3(u1 + s, z1), _p3(u1 - s, z1)], mat,
             Vector((0, 0, 1)))
    up = Vector((0, 0, h / 2))        # the ramp through the middle of the treads' noses (it ran along their far edges, so
    nk.walk([a - s + up, a + s + up, b + s + up, b - s + up])   # the feet stood in the stone by up to a whole riser)
    if cheek:
        off = 1 + (0.14 + cheek_gap) / (width / 2)
        for k in (-1, 1):
            p, q = a + s * k * off, b + s * k * off
            nk._wall_seg(p, q, 0.28, foot, foot, p.z + cheek_h + h, q.z + cheek_h, cheek)
            m = (p + q) / 2
            nk.collider_box(m.x, m.y, 0.3, L, yaw, z0=a.z - 0.5, z1=b.z + cheek_h + 0.6)
    return n


def sink_seats(cap, gid, centre, zmax, shrink=(1.0, 0.94, 0.8)):
    """Polish: the legacy swing ride's pink seat and purple back share their side and bottom planes. Every closed
    island of the group's `velvet_pink` geometry that lies below zmax (the chairs, not the canopy) is scaled about
    its own centre, in its own axes (turned to face outward from `centre`), so none of its faces is in the back's plane."""
    for key, b in cap.buckets.items():
        if key[0] != gid or key[1] != "velvet_pink":
            continue
        V, F = b["v"], b["f"]
        parent = list(range(len(V)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for f in F:
            for i in f[1:]:
                parent[find(i)] = find(f[0])
        isl = {}
        for i in range(len(V)):
            isl.setdefault(find(i), []).append(i)
        for ids in isl.values():
            if max(V[i].z for i in ids) > zmax:
                continue
            c = sum((V[i] for i in ids), Vector()) / len(ids)
            a = math.atan2(c.y - centre[1], c.x - centre[0])
            R = Matrix.Rotation(a, 3, "Z")
            S = Matrix.Diagonal(shrink)
            for i in ids:
                V[i] = c + R @ (S @ (R.inverted() @ (V[i] - c)))
