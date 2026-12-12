"""revue_parts: the geometry generators of THE VELVET REVUE (zone "revue"), used by build_revue.py.

Small sculpting helpers (adapted from the legacy court/revue scripts so this land imports no other land), then
the land's set pieces: the seating tiers of the theatre bowl, the scalloped shell and stage, theatre fronts
with bulb marquees and blade signs, domes, the palace, chandeliers hung between lampposts, searchlights and
follow-spot towers (DYN groups), kiosks, supper clubs and the rotunda bar.

Conventions are nk's: Blender metres, +X east, +Y north, +Z up; yaw 0 faces south, facing = (sin, -cos).
A local frame made by frame(pos, yaw) has its FRONT toward local -Y and the viewer's right toward local +X.
"""
import math
import os
import random

from mathutils import Matrix, Vector

import nk

PI, TAU = math.pi, math.tau
I4 = Matrix.Identity(4)
rng = random.Random(23)

nk.mat_def("revue_ivory", "#dcc6ad", 0.62, 0.0)
# lit windows: an amber field (the runtime's `window` treatment adds panes, per-window variety and bloom)
nk.mat_def("revue_window", "#c8641e", 0.45, 0.0, "#c8641e", 1.4)
nk.mat_def("revue_bulb", "#ffe2a8", 0.4, 0.0, "#ffd27a", 3.0)              # warm bulbs (halo per bulb)
nk.mat_def("revue_lamp", "#ffe6b8", 0.3, 0.0, "#ffd27a", 2.4)              # globes of the pier standards
nk.mat_def("revue_cypress", "#2c4d38", 0.8, 0.0, "#17301f", 0.35)
nk.mat_def("revue_crag", "#5d5566", 0.92, 0.0)
# review r2: roof_red read black-maroon from the air (the web shades roof_red with its own dark shingle);
# the Revue's roofs are saturated crimson with a sheen. The land remaps every roof_red bucket to this before export.
try:                      # review r3 #4: smooth ribbed crimson metal with a sheen, not scalloped shingles
    import nkmat
    ROOF = nkmat.get("metalroof", land="revue", variant="crimson", scale=0.45)
except Exception as _e:   # (no material library: a plain crimson)
    print("REVUE roof: nkmat metalroof unavailable (%s), plain crimson" % _e)
    ROOF = nk.mat_def("shingles_revue_crimson", "#a8203c", 0.38, 0.0, "#a8203c", 0.15)
nk.mat_def("revue_lacquer", "#a3122b", 0.28, 0.1)                           # (as asset_theatre / asset_proscenium)
nk.mat_def("revue_mirror", "#dfe6f2", 0.04, 1.0, "#3a3550", 0.25)
nk.mat_def("revue_beam", "#ffe6f2", 1.0, 0.0, "#ffd0ea", 0.5, 0.03)
nk.mat_def("revue_beam_blue", "#dfe6ff", 1.0, 0.0, "#b8c6ff", 0.6, 0.035)


# ================================================================ small helpers
def V(x, y, z=0.0):
    return Vector((x, y, z))


def frame(pos, yaw=0.0):
    return Matrix.Translation(Vector(pos)) @ Matrix.Rotation(yaw, 4, "Z")


def face_vec(yaw):
    return V(math.sin(yaw), -math.cos(yaw))


def yaw_to(p, q):
    """yaw of something at p facing q."""
    return math.atan2(q[0] - p[0], -(q[1] - p[1]))


def yaw_of(M):
    return M.to_euler().z


_OV = [Vector(v) for v in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]]
_OF = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]


BULB_SCALE = 1.6          # bulbs read as lines of light from 30 m (review r1: "sparse white specks")
BULB_RUNS = []            # every bulb string as data: (points, spacing, mat) -> nklight.bulbs when it exists
try:
    import nklight        # the lighting agent's bulb system; until it exists bulbs are geometry
except ImportError:
    nklight = None


def octa(pos, r, mat="bulb", group=None, sz=1.0):
    """8-triangle bulb / gem / drop."""
    if mat == "bulb":
        mat, r = "revue_bulb", r * BULB_SCALE
    p = Vector(pos)
    nk.add([p + Vector((v.x * r, v.y * r, v.z * r * sz)) for v in _OV], _OF, mat, group, False)


def lights_on(points, spacing=0.4, r=0.07, mat="bulb", group=None, pattern="steady"):
    """A string of bulbs along a polyline of 3D points. Recorded in BULB_RUNS; handed to nklight.bulbs (one
    BULBS mark, chase-able) once that module exists, modelled as halo-ed bulb shapes until then."""
    P = [Vector(p) for p in points]
    BULB_RUNS.append(([tuple(p) for p in P], spacing, mat))
    if nklight is not None and group is None and mat == "bulb":
        nklight.bulbs([tuple(p) for p in P], spacing=spacing, color="#ffd27a", pattern=pattern)
        return
    carry = 0.0
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        if L < 1e-6:
            continue
        s = carry
        while s < L - 1e-6:
            octa(a.lerp(b, s / L), r, mat, group)
            s += spacing
        carry = s - L


def catenary(a, b, drop, n=14):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Vector((0, 0, drop * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def arc(c, r, a0, a1, n, z=None):
    """Points on a horizontal arc around c (2D or 3D), angles in radians, CCW from +X."""
    zz = c[2] if z is None and len(c) > 2 else (z or 0.0)
    return [V(c[0] + r * math.cos(a0 + (a1 - a0) * i / n), c[1] + r * math.sin(a0 + (a1 - a0) * i / n), zz)
            for i in range(n + 1)]


def loft(pts, radii, mat, sides=8, M=I4, group=None, side=(0, 1, 0), caps=True, smooth=True):
    """Tube with its own (elliptical) radius at every point."""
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


def sheet(fn, nu, nv, mat, M=I4, group=None, smooth=True, flip=False):
    """Parametric surface fn(u, v) -> (x, y, z), u and v in 0..1."""
    verts = [M @ Vector(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    w = nu + 1
    faces = [[j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i]
             for j in range(nv) for i in range(nu)]
    if flip:
        faces = [f[::-1] for f in faces]
    nk.add(verts, faces, mat, group, smooth)


def curtain(x0, x1, y, z0, z1, mat, folds, amp=0.18, M=I4, group=None, trim="gold"):
    """Pleated drape in the local XZ plane (front toward local -Y)."""
    def fn(u, v):
        return (x0 + (x1 - x0) * u, y + amp * math.sin(u * folds * TAU), z0 + (z1 - z0) * v)
    sheet(fn, max(4, int(folds * 6)), 1, mat, M, group, flip=True)
    if trim:
        nk.tube([M @ Vector(fn(i / (folds * 6), 0.02)) for i in range(int(folds * 6) + 1)], 0.04, trim,
                sides=4, group=group)


def swag(x0, x1, y, z, drop, mat, M=I4, group=None, depth=0.25, trim="gold", band=0.35, nu=12, nv=6):
    """A hanging scoop of cloth between two points (local XZ plane), with a gold fringe."""
    def fn(u, v):
        s = 4 * u * (1 - u)
        return (x0 + (x1 - x0) * u, y - depth * s * math.sin(v * PI) - 0.07 * math.sin(v * 4 * TAU) * s,
                z - v * (band + drop * s))
    sheet(fn, nu, nv, mat, M, group)
    if trim:
        nk.tube([M @ Vector(fn(i / nu, 1.0)) for i in range(nu + 1)], 0.045, trim, sides=4, group=group)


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
    """Prism from an outline [(x, z)] in the local XZ plane, between local y0 (front) and y1."""
    n = len(poly)
    verts = [M @ Vector((x, y0, z)) for x, z in poly] + [M @ Vector((x, y1, z)) for x, z in poly]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    faces += [[(i + 1) % n, i, n + i, n + (i + 1) % n] for i in range(n)]
    # the outline may come in either order, y0 and y1 either way round, M may mirror: measure the solid as
    # built (signed volume by the divergence theorem) and turn every face over when it is inside out
    o = verts[0]
    vol = 0.0
    for f in faces:
        for i in range(1, len(f) - 1):
            vol += (verts[f[0]] - o).dot((verts[f[i]] - o).cross(verts[f[i + 1]] - o))
    if vol < 0.0:
        faces = [f[::-1] for f in faces]
    nk.add(verts, faces, mat, group, False)


def arched_panel(w, h, mat, M=I4, y=0.0, z0=0.0, seg=10, group=None):
    """A flat round-headed panel (window, door, mirror) in the local XZ plane, facing local -Y."""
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


def crown(cx, cz, w, M=I4, y=0.0, mat="gold", gem="neon_pink", group=None):
    h = w * 0.62
    poly = [(-0.5, 0), (0.5, 0), (0.62, 0.9), (0.3, 0.45), (0.0, 1.05), (-0.3, 0.45), (-0.62, 0.9)]
    slab([(cx + x * w, cz + z * h) for x, z in poly], y - 0.08, y, mat, M, group)
    for x, z in ((0.62, 0.98), (0.0, 1.14), (-0.62, 0.98)):
        octa(M @ Vector((cx + x * w, y - 0.06, cz + z * h)), w * 0.08, "bulb", group)
    octa(M @ Vector((cx, y - 0.1, cz + h * 0.2)), w * 0.09, gem, group)


def column(x, y, h, r=0.3, mat="marble", z=0.0, seg=10):
    nk.box((r * 2.7, r * 2.7, 0.3), (x, y, z), mat, bevel=0.04)
    nk.lathe([(r * 1.2, 0.3), (r * 1.32, 0.42), (r, 0.55)], (x, y, z), "gold", seg=seg)
    nk.lathe([(r, 0.55), (r * 1.03, h * 0.35), (r * 0.84, h - 0.62)], (x, y, z), mat, seg=seg)
    nk.lathe([(r * 0.84, h - 0.62), (r, h - 0.55), (r * 0.86, h - 0.47), (r * 1.05, h - 0.35),
              (r * 1.42, h - 0.14)], (x, y, z), "gold", seg=seg)
    nk.box((r * 2.9, r * 2.9, 0.16), (x, y, z + h - 0.15), mat)


def balustrade(a, b, z, spacing=0.72, mat="marble", cap="gold", post=4.0, collide=True):
    """A turned-baluster rail from a to b (2D) standing at height z, with a height-ranged collider."""
    A, B = V(a[0], a[1], z), V(b[0], b[1], z)
    d = B - A
    L = d.length
    if L < 0.3:
        return
    yaw = math.atan2(d.y, d.x)
    mid = (A + B) / 2
    nk.box((L, 0.26, 0.14), mid, mat, yaw=yaw)
    nk.box((L, 0.3, 0.12), mid + V(0, 0, 0.84), mat, yaw=yaw)
    nk.box((L, 0.1, 0.05), mid + V(0, 0, 0.96), cap, yaw=yaw)
    n = max(1, int(L / spacing))
    for i in range(n):
        p = A + d * ((i + 0.5) / n)
        nk.lathe([(0.05, 0.14), (0.1, 0.3), (0.045, 0.56), (0.07, 0.84)], p, mat, seg=5, smooth=False)
    m = max(1, round(L / post))
    for i in range(m + 1):
        p = A + d * (i / m)
        nk.box((0.34, 0.34, 1.02), p, mat, yaw=yaw)
        octa(p + V(0, 0, 1.2), 0.11, "bulb")
    if collide:
        collide_seg(a, b, 0.36, z - 0.8, z + 1.6)


def rails(points, z, **kw):
    for a, b in zip(points, points[1:]):
        balustrade(a, b, z, **kw)


def hip_roof(w, d, h, pos, mat, yaw=0.0, inset=None, group=None):
    """A hipped roof on a w x d rectangle (base centre at pos), ridge along local X."""
    k = min(w, d) / 2 * 0.98 if inset is None else inset
    x, y, x2, y2 = w / 2, d / 2, max(w / 2 - k, 0.02), max(d / 2 - k, 0.02)
    verts = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x2, -y2, h), (x2, -y2, h), (x2, y2, h), (-x2, y2, h)]
    faces = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]]
    M = frame(pos, yaw)
    nk.add([M @ Vector(v) for v in verts], faces, mat, group, False)


def flag(x, y, z, h=2.4, yaw=0.0, mat="velvet_red"):
    nk.cyl(0.04, h, (x, y, z), "gold", seg=5)
    octa((x, y, z + h + 0.06), 0.08, "gold")
    M = frame((x, y, z), yaw)
    pts = [M @ V(0, 0, h - 0.05), M @ V(1.3, 0.12, h - 0.3), M @ V(0, 0, h - 0.65)]
    nk.add(pts, [[0, 1, 2]], mat)


def arc_box(c, ra, rb, a0, a1, z0, z1, mat, n=8, top=True, inner=True, outer=True, ends=False, zt=None):
    """A curved block between radii ra < rb and angles a0 < a1 around c (2D), from z0 to z1."""
    P = lambda r, a, z: V(c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)
    A = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    for i in range(n):
        aa, bb = A[i], A[i + 1]
        if top:
            nk.add([P(ra, aa, z1), P(rb, aa, z1), P(rb, bb, z1), P(ra, bb, z1)], [[0, 1, 2, 3]], zt or mat)
        if inner:
            nk.add([P(ra, bb, z0), P(ra, aa, z0), P(ra, aa, z1), P(ra, bb, z1)], [[0, 1, 2, 3]], mat)
        if outer:
            nk.add([P(rb, aa, z0), P(rb, bb, z0), P(rb, bb, z1), P(rb, aa, z1)], [[0, 1, 2, 3]], mat)
    if ends:
        nk.add([P(ra, a0, z0), P(rb, a0, z0), P(rb, a0, z1), P(ra, a0, z1)], [[3, 2, 1, 0]], mat)
        nk.add([P(ra, a1, z0), P(rb, a1, z0), P(rb, a1, z1), P(ra, a1, z1)], [[0, 1, 2, 3]], mat)


def collide_seg(a, b, thick, z0, z1):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 0.05:
        return
    nk.collider_box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L + thick * 0.5, thick,
                    math.atan2(b[0] - a[0], -(b[1] - a[1])) + PI / 2, z0=z0, z1=z1)


def collide_strip(a, b, thick, z0, z1, ext=0.0):
    """A collider box from a to b (2D) of width `thick`, exactly as long as the chord plus `ext` at each end
    (collide_seg adds half the thickness at each end: right for rails and walls, too long for seat blocks)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 0.05:
        return
    nk.collider_box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L + 2 * ext, thick,
                    math.atan2(b[0] - a[0], -(b[1] - a[1])) + PI / 2, z0=z0, z1=z1)


def wall_face(a, b, z0a, z0b, z1a, z1b, mat, thick=0.6, collide=True):
    """A wall slab from a to b (2D) with its own bottom and top heights at both ends."""
    nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), thick, z0a, z0b, z1a, z1b, mat)
    if collide:
        collide_seg(a, b, thick, min(z0a, z0b) - 0.5, max(z1a, z1b) + 0.5)


# ================================================================ street furniture
def tall_lamp(x, y, z, h=6.2, arms=True):
    """A gilt lamppost taller than the kit lamp: the posts the outdoor chandeliers hang between."""
    nk.box((0.56, 0.56, 0.5), (x, y, z), "marble_dark", bevel=0.05)
    nk.lathe([(0.2, 0.5), (0.13, 0.9), (0.09, 1.6), (0.075, h - 0.5), (0.13, h - 0.35), (0.06, h - 0.1)],
             (x, y, z), "gold", seg=8)
    octa((x, y, z + h + 0.12), 0.26, "bulb", sz=1.4)
    nk.cyl(0.24, 0.12, (x, y, z + h + 0.42), "gold", seg=8, r2=0.05)
    if arms:
        for a in (0.0, PI):
            p = V(x + 0.55 * math.cos(a), y + 0.55 * math.sin(a), z + h - 0.9)
            nk.tube([V(x, y, z + h - 0.6), p + V(0, 0, 0.25), p], 0.03, "gold", sides=4)
            octa(p - V(0, 0, 0.12), 0.15, "bulb", sz=1.5)
    nk.collider_circle(x, y, 0.35, z0=z - 1, z1=z + 3)
    return V(x, y, z + h - 0.2)


def chandelier(p, s=1.0, group=None):
    """A gilt chandelier whose top hook is at p: two rings of bulbs and crystal drops."""
    p = Vector(p)
    nk.cyl(0.03 * s, 0.9 * s, p - V(0, 0, 0.9 * s), "gold", seg=5, group=group)
    for R, dz, n in ((0.95, -1.35, 12), (0.6, -0.95, 8)):
        c = p + V(0, 0, dz * s)
        nk.torus(R * s, 0.035 * s, c, "gold", seg=n * 2, sides=4, group=group)
        for i in range(n):
            a = i / n * TAU
            q = c + V(R * s * math.cos(a), R * s * math.sin(a), 0)
            nk.tube([c + V(0, 0, 0.25 * s), q + V(0, 0, 0.08 * s), q], 0.015 * s, "gold", sides=3, group=group)
            octa(q + V(0, 0, 0.12 * s), 0.08 * s, "bulb", group, sz=1.5)
            octa(q - V(0, 0, 0.2 * s), 0.05 * s, "bulb", group, sz=2.6)
    octa(p + V(0, 0, -1.75 * s), 0.12 * s, "bulb", group, sz=2.2)
    nk.lathe([(0.02 * s, -1.62 * s), (0.2 * s, -1.45 * s), (0.12 * s, -1.2 * s), (0.05 * s, -0.9 * s)], p, "gold",
             seg=8, group=group)


def chandelier_small(p, s=1.0):
    """A cheap chandelier for a window bay: one gilt ring, six bulbs, a drop (about 120 triangles)."""
    p = Vector(p)
    nk.cyl(0.03 * s, 0.6 * s, p - V(0, 0, 0.6 * s), "gold", seg=4)
    c = p - V(0, 0, 0.9 * s)
    nk.torus(0.55 * s, 0.035 * s, c, "gold", seg=10, sides=3)
    for i in range(6):
        a = i / 6 * TAU
        octa(c + V(0.55 * s * math.cos(a), 0.55 * s * math.sin(a), 0.1 * s), 0.07 * s, "bulb", sz=1.5)
    nk.cyl(0.12 * s, 0.5 * s, c - V(0, 0, 0.35 * s), "gold", seg=5, r2=0.02)
    octa(c - V(0, 0, 0.5 * s), 0.1 * s, "bulb", sz=2.0)


def chandelier_span(a, b, sag=0.6, s=1.0):
    """A cable between two lamp tops with a chandelier at its lowest point."""
    pts = catenary(a, b, sag, 12)
    nk.tube(pts, 0.018, "iron", sides=3)
    lights_on(pts[1:6] + pts[7:12], 0.55, 0.05)
    chandelier(pts[6], s)
    return pts[6]


def velvet_rope(points, z_of, h=0.95):
    """Brass posts with sagging velvet ropes between them (points 2D; z_of(x, y) gives the floor)."""
    P = [V(x, y, z_of(x, y)) for x, y in points]
    for p in P:
        nk.cyl(0.18, 0.06, p, "gold", seg=8)
        nk.cyl(0.035, h, p, "gold", seg=6)
        octa(p + V(0, 0, h + 0.05), 0.07, "gold")
    for a, b in zip(P, P[1:]):
        nk.tube(catenary(a + V(0, 0, h - 0.08), b + V(0, 0, h - 0.08), 0.22, 6), 0.04, "velvet_red", sides=5)


def umbrella(x, y, z, r=1.6, h=2.5, c1="velvet_red", c2="cloth_white"):
    nk.cyl(0.04, h, (x, y, z), "gold", seg=5)
    for k in range(8):
        a0, a1 = k / 8 * TAU, (k + 1) / 8 * TAU
        nk.add([V(x, y, z + h + 0.45), V(x + r * math.cos(a0), y + r * math.sin(a0), z + h - 0.1),
                V(x + r * math.cos(a1), y + r * math.sin(a1), z + h - 0.1)], [[0, 1, 2]], c1 if k % 2 else c2)
    octa((x, y, z + h + 0.5), 0.07, "gold")


def mirror(M, w=1.4, h=2.0, z0=0.4):
    """A dressing-room mirror ringed with bulbs (local XZ plane, glass facing local -Y)."""
    nk.box((w + 0.3, 0.12, h + 0.3), M @ V(0, 0.06, z0 - 0.15), "gold", yaw=yaw_of(M))
    arched_panel(w, h - w / 2, "revue_mirror", M, y=-0.02, z0=z0)
    pts = [V(-w / 2 - 0.08, -0.05, z0)] + [V((w / 2 + 0.08) * math.cos(PI - PI * i / 10), -0.05,
                                             z0 + h - w / 2 + (w / 2 + 0.08) * math.sin(PI - PI * i / 10)) for i in range(11)]
    pts.append(V(w / 2 + 0.08, -0.05, z0))
    lights_on([M @ p for p in pts], 0.24, 0.05)


# ================================================================ the theatre bowl
def _spans(a0, a1, gaps):
    out = [(a0, a1)]
    for g0, g1 in sorted(gaps):
        nxt = []
        for s0, s1 in out:
            if g1 <= s0 or g0 >= s1:
                nxt.append((s0, s1))
                continue
            if g0 > s0:
                nxt.append((s0, g0))
            if g1 < s1:
                nxt.append((g1, s1))
        out = nxt
    return [s for s in out if s[1] - s[0] > 0.02]


def tiers(F, R0, rows, tread, rise, zf, half, aisles, aw=3.3, focus=None, span=None, sid="revue"):
    """The curved velvet seat tiers of the bowl around F (2D): rows of treads stepping up from the floor zf,
    between angles -half..half (radians, 0 = east), with straight aisles (angles) of clear width aw.
    Every seat gets a SEAT mark (id "revue"). Returns the number of seats."""
    fx, fy = F
    focus = focus or F
    P = lambda r, a, z: V(fx + r * math.cos(a), fy + r * math.sin(a), z)
    seats = 0
    for k in range(rows):
        r0, r1 = R0 + k * tread, R0 + (k + 1) * tread
        z = zf + rise * (k + 1)
        zlo = zf - 0.3 if k == 0 else z - rise
        gaps = []
        for a in aisles:
            h = math.asin(min(0.99, (aw / 2 + 0.05) / r0))
            gaps.append((a - h, a + h))
        for s0, s1 in _spans(*(span or (-half, half)), gaps):
            n = max(1, int(math.degrees(s1 - s0) / 3.0))
            A = [s0 + (s1 - s0) * i / n for i in range(n + 1)]
            for i in range(n):
                aa, bb = A[i], A[i + 1]
                top = [P(r0, aa, z), P(r1, aa, z), P(r1, bb, z), P(r0, bb, z)]
                nk.add(top, [[0, 1, 2, 3]], "plaza_stone")
                nk.walk(top)
                nk.add([P(r0, bb, zlo), P(r0, aa, zlo), P(r0, aa, z), P(r0, bb, z)], [[0, 1, 2, 3]], "revue_ivory")
                nk.add([P(r0 - 0.04, bb, z - 0.06), P(r0 - 0.04, aa, z - 0.06), P(r0 - 0.04, aa, z),
                        P(r0 - 0.04, bb, z)], [[0, 1, 2, 3]], "gold")
            for a, sg in ((s0, -1), (s1, 1)):        # end faces at the aisles, down to the floor
                q = [P(r0, a, zf - 0.3), P(r1, a, zf - 0.3), P(r1, a, z), P(r0, a, z)]
                nk.add(q if sg < 0 else q[::-1], [[0, 1, 2, 3]], "revue_ivory")
            # the seats: a velvet cushion strip, a back, gilt arms; one SEAT mark per place
            rs, rb = r0 + 0.2, r0 + 0.72
            arc_box(F, rs, rb - 0.02, s0 + 0.01, s1 - 0.01, z + 0.3, z + 0.46, "velvet_red", n, inner=True, outer=False)
            arc_box(F, rb - 0.02, rb + 0.12, s0 + 0.01, s1 - 0.01, z + 0.3, z + 1.02,
                    "velvet_pink" if k == 0 else "velvet_red", n)
            nk.tube([P(rb + 0.05, s0 + (s1 - s0) * i / n, z + 1.04) for i in range(n + 1)], 0.035, "gold", sides=4)
            L = (s1 - s0) * (rs + rb) / 2
            m = max(1, int(L / 0.62))
            for j in range(m + 1):
                a = s0 + 0.01 + (s1 - s0 - 0.02) * j / m
                p = P((rs + rb) / 2, a, z)
                nk.box((0.06, 0.5, 0.66), p, "gold", yaw=a + PI / 2)
                if j < m:
                    am = s0 + 0.01 + (s1 - s0 - 0.02) * (j + 0.5) / m
                    q = P((rs + rb) / 2, am, z)
                    nk.mark("SEAT", sid, q, yaw_to(q, focus), row=k, n=seats, seat_height=0.46)
                    seats += 1
            for i in range(n):                         # seat colliders: chords along the row
                pa, pb = P((rs + rb) / 2, A[i], z), P((rs + rb) / 2, A[i + 1], z)
                collide_seg(pa, pb, 0.62, z - 0.3, z + 1.3)
    return seats


def aisle(F, a, R0, R1, z0, z1, width=3.3, rise=0.1667):
    """A broad red-carpeted flight down a radius of the bowl, with brass-capped bulb posts at every row."""
    d = V(math.cos(a), math.sin(a))
    s = V(-d.y, d.x)
    A = V(F[0], F[1]) + d * (R0 - 0.35)
    B = V(F[0], F[1]) + d * R1
    nk.stairs((A.x, A.y, z0), (B.x, B.y, z1), width, "velvet_red", rise=rise, side="revue_ivory")
    for k in (-1, 1):                                 # gold carpet edging
        e0, e1 = A + s * k * (width / 2 - 0.12), B + s * k * (width / 2 - 0.12)
        nk.tube([V(e0.x, e0.y, z0 + 0.03), V(e1.x, e1.y, z1 + 0.03)], 0.04, "gold", sides=4)
    n = int(round((R1 - R0) / 0.95))
    for i in range(1, n + 1, 2):
        t = i / n
        for k in (-1, 1):
            p = A.lerp(B, t) + s * k * (width / 2 + 0.05)
            zz = z0 + (z1 - z0) * t + 0.02
            nk.cyl(0.05, 0.62, (p.x, p.y, zz), "gold", seg=6)
            octa((p.x, p.y, zz + 0.7), 0.08, "bulb", sz=1.3)
    return A, B


# ================================================================ the stage and its shell
def shell(C, Rh, Rv, z0, zs, ribs=12):
    """The scalloped half-dome behind the stage. C = middle of the opening (2D) on the curtain line, the shell
    opens EAST. Its vertical sides rise from z0 to zs, the half-dome from zs to zs + Rv. Returns the apex z."""
    cx, cy = C
    def pt(phi, psi, k=1.0):           # phi -pi/2..pi/2 around the back (0 = due west), psi 0..pi/2 up
        if psi < 0:                     # the straight sides below the springing
            return V(cx - Rh * k * math.cos(phi), cy + Rh * k * math.sin(phi), z0 + (zs - z0) * (1 + psi))
        return V(cx - Rh * k * math.cos(psi) * math.cos(phi), cy + Rh * k * math.cos(psi) * math.sin(phi),
                 zs + Rv * k * math.sin(psi))
    # gores: inner faces alternating crimson and red, the outer skin roof red; each gore bellies (a scallop)
    def psi_of(v):
        return -1 + v / 0.3 if v < 0.3 else (v - 0.3) / 0.7 * (PI / 2)
    for g in range(ribs):
        p0, p1 = -PI / 2 + PI * g / ribs, -PI / 2 + PI * (g + 1) / ribs
        mat = "velvet_red" if g % 2 else "velvet_red"
        def fn(u, v, p0=p0, p1=p1):
            return tuple(pt(p0 + (p1 - p0) * u, psi_of(v), 1.0 + 0.05 * math.sin(PI * u)))
        sheet(fn, 4, 12, mat, smooth=True)
        def fo(u, v, p0=p0, p1=p1):
            return tuple(pt(p0 + (p1 - p0) * u, psi_of(v), 1.07))
        sheet(fo, 3, 10, "roof_red", smooth=True, flip=True)
    for g in range(ribs + 1):
        phi = -PI / 2 + PI * g / ribs
        line = [pt(phi, -1 + i / 4, 0.985) for i in range(5)] + [pt(phi, (PI / 2) * i / 10, 0.985) for i in range(1, 11)]
        nk.tube(line, 0.09 if g in (0, ribs) else 0.06, "gold", sides=5)
        if 0 < g < ribs:
            lights_on(line[4:], 0.55, 0.06)
        outer = [pt(phi, (PI / 2) * i / 10, 1.07) for i in range(11)]
        nk.tube(outer, 0.08, "gold", sides=4)
    # the front edge: a bulb-studded arch band and a row of gilded scallops along it
    Mf = frame((cx + 0.05, cy, 0), PI / 2)    # local -Y = east (front), +X = north... (viewer facing west: right = south)
    arch_band(Rh, zs, Rv, 0.55, 0.7, "gold", Mf, seg=28)
    lights_on([Mf @ V(-(Rh + 0.3) * math.cos(PI * i / 40), -0.4, zs + (Rv + 0.3) * math.sin(PI * i / 40)) for i in range(41)],
              0.42, 0.09)
    for s in (-1, 1):
        nk.box((0.7, 0.6, zs - z0), Mf @ V(s * (Rh + 0.28), 0, z0), "gold", yaw=PI / 2)
        lights_on([Mf @ V(s * (Rh + 0.28), -0.36, z0 + 0.3), Mf @ V(s * (Rh + 0.28), -0.36, zs)], 0.4, 0.08)
    for i in range(1, 14):
        a = PI * i / 14
        cxs, czs = (Rh + 0.9) * math.cos(a), zs + (Rv + 0.9) * math.sin(a)
        fan = [(cxs + 0.85 * math.cos(a + b), czs + 0.85 * math.sin(a + b)) for b in [-PI / 2 + PI * j / 8 for j in range(9)]]
        slab(fan, -0.12, 0.12, "gold" if i % 2 else "velvet_red", Mf)
    # the crest: a fan of gold rays above the apex, and a crown
    apex = zs + Rv
    for j in range(11):
        b = PI * (0.12 + 0.76 * j / 10)
        p, q = Mf @ V(1.0 * math.cos(b), -0.1, apex + 0.6 + 1.0 * math.sin(b)), Mf @ V(3.9 * math.cos(b), -0.1, apex + 0.6 + 3.2 * math.sin(b))
        loft([p, q], [0.12, 0.03], "gold", sides=4, caps=False)
        octa(q, 0.12, "bulb")
    crown(0, apex + 0.9, 2.2, Mf, y=-0.2)
    return apex


def stage(x0, x1, y0, y1, z, zf, flight_in=1.9):
    """The stage deck (x0 back, x1 the front lip), from the floor zf up to z."""
    nk.deck([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, "wood_dark", to_ground=True, side="marble_dark")
    nk.box((0.22, y1 - y0, 0.18), (x1 + 0.05, (y0 + y1) / 2, z - 0.18), "gold")
    for k in range(int((y1 - y0) / 0.5) + 1):                       # footlights
        y = y0 + 0.4 + (y1 - y0 - 0.8) * k / int((y1 - y0) / 0.5)
        octa((x1 - 0.2, y, z + 0.06), 0.07, "bulb", sz=0.6)
    # the front of the stage: crimson panels between gold pilasters
    n = int((y1 - y0) / 2.4)
    for k in range(n):
        ya, yb = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
        nk.box((0.06, yb - ya - 0.3, z - zf - 0.35), (x1 + 0.03, (ya + yb) / 2, zf + 0.12), "velvet_red")
        nk.box((0.14, 0.2, z - zf), (x1 + 0.04, ya, zf), "gold")
    # little flights up to the stage at both ends of the lip (for whoever is pulled up for the last song)
    for y in (y0 + flight_in, y1 - flight_in):
        nk.stairs((x1 + 2.4, y, zf), (x1 + 0.05, y, z), 2.2, "velvet_red", side="marble_dark")
    nk.collider_box(x1 - 0.1, (y0 + y1) / 2, 0.3, y1 - y0 - 2 * (flight_in + 1.3), z0=zf - 0.3, z1=z + 0.05)  # the lip, between the flights


def pylon(x, y, z0, h, yaw, statue=True):
    """One side of the proscenium: a bulb-studded marble pylon with a gold muse on top."""
    M = frame((x, y, z0), yaw)
    nk.box((2.0, 1.6, 1.2), (x, y, z0), "marble_dark", yaw=yaw, bevel=0.1)
    nk.box((1.6, 1.3, h - 1.2), (x, y, z0 + 1.2), "revue_ivory", yaw=yaw)
    nk.box((2.1, 1.7, 0.4), (x, y, z0 + h), "gold", yaw=yaw, bevel=0.08)
    for dx in (-0.55, 0.55):
        lights_on([M @ V(dx, -0.7, z0 + 1.5), M @ V(dx, -0.7, z0 + h - 0.3)], 0.36, 0.07)
    nk.box((0.9, 0.1, h - 2.4), M @ V(0, -0.66, z0 + 1.8), "velvet_red", yaw=yaw)
    nk.tube(heart(0, z0 + h - 2.4, 0.38, M, y=-0.74), 0.05, "neon_pink", sides=4)
    if statue:
        top = z0 + h + 0.4
        nk.lathe([(0.55, 0), (0.6, 0.25), (0.42, 0.35), (0.42, 0.9), (0.6, 1.0)], (x, y, top), "marble", seg=10)
        b = top + 1.0
        nk.lathe([(0.42, 0), (0.36, 0.6), (0.22, 1.4), (0.28, 1.8), (0.2, 2.2), (0.08, 2.35)], (x, y, b), "gold", seg=10)
        nk.sphere(0.2, (x, y, b + 2.55), "gold", seg=8, rings=6)
        for s in (-1, 1):                                       # arms raised, holding a star
            nk.tube([V(x, y, b + 2.1), M @ V(s * 0.45, -0.1, b + 2.6 - z0), M @ V(s * 0.55, -0.15, b + 3.2 - z0)], 0.06, "gold", sides=4)
        star(0, b + 3.45 - z0, 0.32, "bulb", M, y=-0.15)
    nk.collider_box(x, y, 2.0, 1.6, yaw)


# ================================================================ buildings
def fan_window(M, cx, spring, R, base, mat="revue_window", ribs=9, bulbs=True):
    """A great round-headed window with a sunburst of gold glazing bars (local XZ plane at y=-0.05)."""
    arched_panel(2 * R, spring - base, mat, M, y=-0.04, z0=base, seg=16)
    swag(cx - R, cx + R, -0.14, spring + R * 0.55, R * 0.18, "velvet_red", M, band=0.3, nu=10, nv=3)
    for s_ in (-1, 1):   # tied-back drapes inside the frame
        curtain(cx + s_ * R - s_ * 0.05, cx + s_ * R * 0.62, -0.12, base, spring + R * 0.5, "velvet_red", 2, amp=0.1,
                M=M, trim=None)
    for j in range(ribs + 1):
        a = PI * j / ribs
        nk.tube([M @ V(cx, -0.1, spring), M @ V(cx + R * math.cos(a), -0.1, spring + R * math.sin(a))], 0.05, "gold", sides=4)
    nk.tube([M @ V(cx + R * 0.35 * math.cos(PI * i / 12), -0.1, spring + R * 0.35 * math.sin(PI * i / 12)) for i in range(13)],
            0.05, "gold", sides=4)
    arch_band(R, spring, R, 0.35, 0.4, "gold", M @ Matrix.Translation(V(cx, -0.12, 0)), seg=20)
    for x in (cx - R - 0.18, cx + R + 0.18):
        nk.box((0.35, 0.4, spring - base), M @ V(x, -0.12, base), "gold", yaw=yaw_of(M))
    if bulbs:
        lights_on([M @ V(cx + (R + 0.55) * math.cos(PI * i / 30), -0.38, spring + (R + 0.55) * math.sin(PI * i / 30))
                   for i in range(31)], 0.36, 0.08)


def marquee(M, w, depth, z, h=0.9, rows=3, color="velvet_red"):
    """A projecting marquee canopy (local front = -Y) with bulb-studded fascias and a lit soffit."""
    Y = yaw_of(M)
    nk.box((w, depth, h), M @ V(0, -depth / 2, z), color, yaw=Y)
    nk.box((w + 0.12, depth + 0.12, 0.12), M @ V(0, -depth / 2, z + h), "gold", yaw=Y)
    nk.box((w - 0.3, depth - 0.3, 0.04), M @ V(0, -depth / 2, z - 0.04), "window_warm", yaw=Y)
    nk.box((w + 0.12, depth + 0.12, 0.1), M @ V(0, -depth / 2, z - 0.02), "gold", yaw=Y)
    for r in range(rows):
        zz = z + 0.18 + (h - 0.3) * r / max(1, rows - 1)
        lights_on([M @ V(-w / 2 - 0.08, -depth - 0.08, zz), M @ V(w / 2 + 0.08, -depth - 0.08, zz)], 0.3, 0.07, pattern="chase")
        for s in (-1, 1):
            lights_on([M @ V(s * (w / 2 + 0.08), -depth - 0.08, zz), M @ V(s * (w / 2 + 0.08), 0.0, zz)], 0.3, 0.07, pattern="chase")
    # crest of bulbs along the top edge
    lights_on([M @ V(-w / 2, -depth, z + h + 0.2), M @ V(w / 2, -depth, z + h + 0.2)], 0.26, 0.09, pattern="chase")
    # tie rods back to the facade
    for s in (-1, 1):
        nk.tube([M @ V(s * (w / 2 - 0.4), -depth + 0.2, z + h), M @ V(s * (w / 2 - 0.4), 0, z + h + 2.4)], 0.04, "gold", sides=4)


def blade_sign(M, x, z0, h, out=1.5, color="velvet_red", text=""):
    """A vertical blade sign standing out from a facade at local x: bulb-edged, its name in stacked letters on
    both faces (web text signs), stars and bulbs between."""
    Y = yaw_of(M)
    c = M @ V(x, -out / 2 - 0.1, z0)
    nk.box((0.32, out, h), c, color, yaw=Y)
    nk.box((0.38, out + 0.14, 0.16), M @ V(x, -out / 2 - 0.1, z0 + h), "gold", yaw=Y)
    nk.box((0.38, out + 0.14, 0.16), M @ V(x, -out / 2 - 0.1, z0 - 0.12), "gold", yaw=Y)
    for s in (-1, 1):
        sx = x + s * 0.18
        lights_on([M @ V(sx, -0.25, z0 + 0.15), M @ V(sx, -out + 0.05, z0 + 0.15), M @ V(sx, -out + 0.05, z0 + h - 0.15),
                   M @ V(sx, -0.25, z0 + h - 0.15)], 0.3, 0.07, pattern="chase")
        if not text:
            for k in range(int(h / 1.3)):
                q = M @ V(sx + s * 0.02, -out / 2 - 0.1, z0 + 0.9 + k * 1.3)
                octa(q, 0.16, "bulb" if k % 2 else "neon_pink")
    star(0, 0, 0.42, "gold", frame(M @ V(x, -out / 2 - 0.1, z0 + h + 0.6), Y + PI / 2), th=0.1)
    letters = [c for c in text.upper() if c.strip()][:max(1, int(h / 1.05))]
    for i, c in enumerate(letters):
        zc = z0 + h - 0.75 - i * min(1.25, (h - 0.9) / max(1, len(letters)))
        for sgn in (-1, 1):
            nk.sign(c, M @ V(x + sgn * 0.2, -out / 2 - 0.1, zc), Y + sgn * PI / 2, min(0.95, out - 0.3), 0.95, style="marquee")


def fan_crest(M, cz, Rc, segs=10, y=-0.05):
    """The scalloped fan gable of the sheet's theatres: a half-disc of crimson and gold rays standing on the
    cornice (local XZ plane), a scalloped rim, a string of bulbs round it and a star on top."""
    for j in range(segs):
        a0, a1 = PI * j / segs, PI * (j + 1) / segs
        poly = [(0.0, cz)] + [(Rc * math.cos(a0 + (a1 - a0) * t / 3), cz + Rc * math.sin(a0 + (a1 - a0) * t / 3)) for t in range(4)]
        slab(poly, y - 0.12, y + 0.12, "velvet_red" if j % 2 else "revue_ivory", M)
        am = (a0 + a1) / 2
        sc = [(Rc * math.cos(am) + 0.42 * Rc / segs * 3 * math.cos(am + b), cz + Rc * math.sin(am) + 0.42 * Rc / segs * 3 * math.sin(am + b))
              for b in [-PI / 2 + PI * i / 6 for i in range(7)]]
        slab(sc, y - 0.1, y + 0.1, "gold", M)
        nk.tube([M @ V(0, y - 0.15, cz), M @ V(Rc * math.cos(a0), y - 0.15, cz + Rc * math.sin(a0))], 0.05, "gold", sides=4)
    nk.tube([M @ V(Rc * math.cos(PI * i / 24), y - 0.15, cz + Rc * math.sin(PI * i / 24)) for i in range(25)], 0.07, "gold", sides=4)
    lights_on([M @ V((Rc + 0.55) * math.cos(PI * i / 30), y - 0.2, cz + (Rc + 0.55) * math.sin(PI * i / 30)) for i in range(31)],
              0.34, 0.08)
    lights_on([M @ V(Rc * 0.45 * math.cos(PI * i / 12), y - 0.2, cz + Rc * 0.45 * math.sin(PI * i / 12)) for i in range(13)], 0.3, 0.06)
    star(0, cz + Rc + 1.1, 0.5, "gold", M, y=y - 0.1, th=0.12)
    octa(M @ V(0, y - 0.3, cz + Rc * 0.2), 0.3, "neon_pink")


def theatre(cx, yf, w, depth, z, h, yaw=0.0, body="revue_ivory", roof="roof_red", accent="velvet_red",
            fan=True, marquee_w=None, blades=(1,), doors=3, crown_it=False, crest=True, flags=True, name=None,
            blade_text=None, sides=(True, True)):
    """A theatre front facing `yaw` with its front wall on the line through (cx, yf); the body runs back `depth`.
    A great fan window, a bulb marquee over the doors, blade signs, a red hipped roof with flags."""
    M = frame((cx, yf, z), yaw)
    Y = yaw
    nk.box((w, depth, h), M @ V(0, depth / 2, 0), body, yaw=Y)
    nk.box((w + 0.3, 0.6, 0.7), M @ V(0, 0.15, -0.3), "marble_dark", yaw=Y)
    nk.box((w + 0.5, depth + 0.4, 0.4), M @ V(0, depth / 2, h), "gold", yaw=Y)
    nk.box((w + 0.2, depth + 0.1, 1.0), M @ V(0, depth / 2, h + 0.4), body, yaw=Y)
    nk.box((w + 0.5, depth + 0.4, 0.18), M @ V(0, depth / 2, h + 1.4), "gold", yaw=Y)
    lights_on([M @ V(-w / 2 - 0.2, -0.25, h + 0.2), M @ V(w / 2 + 0.2, -0.25, h + 0.2)], 0.33, 0.08)
    hip_roof(w + 0.2, depth, min(w, depth) * 0.32, M @ V(0, depth / 2, h + 1.58), roof, yaw=Y)
    # pilasters and string courses
    npil = max(2, int(w / 3.2))
    for i in range(npil + 1):
        x = -w / 2 + 0.3 + (w - 0.6) * i / npil
        nk.box((0.55, 0.32, h - 0.7), M @ V(x, -0.14, 0.4), "marble", yaw=Y)
        nk.box((0.7, 0.42, 0.25), M @ V(x, -0.18, h - 0.4), "gold", yaw=Y)
    nk.box((w + 0.1, 0.35, 0.18), M @ V(0, -0.12, 4.6), "gold", yaw=Y)
    # doors under the marquee
    for k in range(doors):
        x = (k - (doors - 1) / 2) * 2.2
        nk.box((1.5, 0.1, 2.4), M @ V(x, -0.06, 0.0), "wood_dark", yaw=Y)
        arched_panel(1.5, 0.0, "window_warm", M, y=-0.1, z0=2.4, seg=8)
        arch_band(0.75, 2.4, 0.75, 0.12, 0.2, "gold", M @ Matrix.Translation(V(x, -0.1, 0)), seg=8)
    # upper windows either side of the fan
    R = min(w * 0.3, (h - 6.0) * 0.5, 4.2)
    spring = h - R - 1.0
    if fan and R > 1.2:
        fan_window(M, 0, spring, R, 5.0)
        side_x = R + 1.6
    else:
        side_x = 0.0
    for s in (-1, 1):
        x = s * (side_x + (w / 2 - side_x) / 2)
        if w / 2 - side_x > 1.8:
            Mw = M @ Matrix.Translation(V(x, 0, 0))
            for zb in (5.2, 5.2 + (h - 6.2) / 2) if h > 10 else (5.2,):
                window_bay(Mw, 1.3, 1.6, zb)
    mw = marquee_w or min(w - 1.0, doors * 2.2 + 2.0)
    marquee(M, mw, 2.4, 3.2, 0.95)
    if name:   # the name on the marquee fascia (web text sign), front and both ends
        nk.sign(name, M @ V(0, -2.62, 3.2 + 0.47), yaw, min(mw - 0.8, 1.0 + 0.62 * len(name)), 0.72, style="marquee")
    for b in blades:
        blade_sign(M, b * (w / 2 - 0.5), 5.4, min(h - 5.0, 8.5), text=blade_text or (name or "").replace("The ", ""))
    # side walls: pilasters, cornice and lit windows where they show
    for sgn, show in zip((-1, 1), sides):
        if not show:
            continue
        a, b = M @ V(sgn * w / 2, 0.4, 0), M @ V(sgn * w / 2, depth - 0.4, 0)
        Ms = frame(((a + b) / 2).to_tuple(), yaw + sgn * PI / 2)
        n = max(1, int((depth - 0.8) / 3.4))
        for i in range(n + 1):
            xx = -(depth - 0.8) / 2 + (depth - 0.8) * i / n
            nk.box((0.5, 0.3, h - 0.7), Ms @ V(xx, -0.12, 0.4), "marble", yaw=yaw_of(Ms))
        for i in range(n):
            xx = -(depth - 0.8) / 2 + (depth - 0.8) * (i + 0.5) / n
            Mw = Ms @ Matrix.Translation(V(xx, 0, 0))
            for zb in (1.4, h * 0.55):
                window_bay(Mw, 1.2, 1.7, zb, curtains=zb > 2)
        nk.box((depth, 0.4, 0.3), Ms @ V(0, -0.15, h - 0.5), "gold", yaw=yaw_of(Ms))
        lights_on([Ms @ V(-depth / 2, -0.4, h - 0.2), Ms @ V(depth / 2, -0.4, h - 0.2)], 0.34, 0.07)
    if crest:
        fan_crest(M, h + 1.58, min(w * 0.36, 5.2), segs=10 if w > 10 else 8)
    if crown_it:   # the Marquee Crown: a crown of bulbs on the roof
        top = h + 1.6 + min(w, depth) * 0.32
        c = M @ V(0, depth / 2, top - 0.2)
        for i in range(24):
            a = i / 24 * TAU
            hh = 1.3 + 1.1 * (1 + math.cos(a * 5)) / 2
            p = c + V(2.4 * math.cos(a), 2.4 * math.sin(a), 0)
            nk.tube([p, p + V(0, 0, hh)], 0.05, "gold", sides=4)
            lights_on([p, p + V(0, 0, hh)], 0.3, 0.08)
            octa(p + V(0, 0, hh + 0.15), 0.16, "neon_pink" if i % 3 == 0 else "bulb")
        nk.torus(2.4, 0.09, c, "gold", seg=32, sides=4)
        nk.torus(2.4, 0.06, c + V(0, 0, 1.3), "gold", seg=32, sides=4)
        nk.light(c + V(0, 0, 1.5), "#ffd8a0", 1.0, 16)
    if flags:
        for s in (-1, 1):
            p = M @ V(s * (w / 2 - 0.2), 0.0, h + 1.6)
            flag(p.x, p.y, p.z, 2.6, Y + PI / 2)
    nk.collider_box(*(M @ V(0, depth / 2, 0)).xy, w, depth, Y)
    nk.occluder(tuple((M @ V(-w / 2 + 0.3, depth / 2, 0)).xy), tuple((M @ V(w / 2 - 0.3, depth / 2, 0)).xy), z - 1, z + h)
    return M


def dome(x, y, z, r, drum=3.0, h=None, roof=ROOF, windows=10, lantern=True, ribs=12, group=None, flag_it=True):
    """A drum with arched windows and a ribbed onion-ish dome, bulbs along the ribs, a lantern and a flag."""
    h = h or r * 1.25
    nk.cyl(r + 0.3, 0.5, (x, y, z), "marble_dark", seg=24, group=group)
    nk.cyl(r, drum, (x, y, z + 0.5), "revue_ivory", seg=24, group=group)
    nk.torus(r + 0.12, 0.14, (x, y, z + 0.5 + drum), "gold", seg=32, sides=4, group=group)
    for i in range(windows):
        a = (i + 0.5) / windows * TAU
        Mw = frame((x + (r + 0.02) * math.cos(a), y + (r + 0.02) * math.sin(a), z), a + PI / 2)
        ww = min(1.2, r * TAU / windows * 0.42)
        z0w, hw = 0.5 + drum * 0.18, drum * 0.42           # r2: a real recess 0.3 deep, amber back, gold surround
        arched_panel(ww, hw, "revue_window", Mw, y=0.3, z0=z0w, seg=8)
        for s in (-1, 1):
            nk.box((0.12, 0.34, hw), Mw @ V(s * (ww / 2 + 0.06), 0.15, z0w), "revue_ivory", yaw=yaw_of(Mw))
        arch_band(ww / 2, z0w + hw, ww / 2, 0.12, 0.34, "revue_ivory", Mw @ Matrix.Translation(V(0, 0.15, 0)), seg=8)
        arch_band(ww / 2 + 0.12, z0w + hw, ww / 2 + 0.12, 0.1, 0.1, "gold", Mw @ Matrix.Translation(V(0, -0.04, 0)), seg=8)
        nk.box((ww + 0.4, 0.4, 0.1), Mw @ V(0, 0.1, z0w - 0.1), "gold", yaw=yaw_of(Mw))
        p = V(x + (r + 0.15) * math.cos(a + PI / windows), y + (r + 0.15) * math.sin(a + PI / windows), z + 0.5)
        nk.cyl(0.14, drum, p, "marble", seg=6)
    zb = z + 0.5 + drum + 0.1
    prof = [(r * 1.0, 0.0), (r * 1.04, 0.18 * h), (r * 0.96, 0.42 * h), (r * 0.74, 0.66 * h), (r * 0.42, 0.86 * h),
            (r * 0.14, 0.97 * h), (0.02, h)]
    nk.lathe(prof, (x, y, zb), roof, seg=ribs * 2, group=group)
    for i in range(ribs):
        a = i / ribs * TAU
        line = [V(x + (rr + 0.04) * math.cos(a), y + (rr + 0.04) * math.sin(a), zb + zz) for rr, zz in prof[:-1]]
        nk.tube(line, 0.07, "gold", sides=4, group=group)
        lights_on(line, 0.5, 0.07, group=group)
    top = zb + h
    if lantern:
        nk.cyl(r * 0.2, r * 0.32, (x, y, top - 0.1), "revue_ivory", seg=8, group=group)
        for i in range(6):
            a = i / 6 * TAU
            octa((x + r * 0.21 * math.cos(a), y + r * 0.21 * math.sin(a), top + r * 0.16), 0.1, "window_warm")
        nk.lathe([(r * 0.24, 0), (r * 0.18, r * 0.12), (0.02, r * 0.3)], (x, y, top + r * 0.22), "gold", seg=8)
        top += r * 0.52
    nk.lathe([(0.16, 0), (0.06, 0.25), (0.18, 0.5), (0.03, 1.1)], (x, y, top), "gold", seg=8)
    if flag_it:
        flag(x, y, top + 1.0, 2.2, rng.uniform(0, TAU))
    return top


def kiosk(kind_id, name, x, y, z, yaw, goods_kind="sweets", c1="velvet_red", c2="cloth_white"):
    """A round gilt kiosk with a striped tent roof. The customer stands in front (facing yaw)."""
    M = frame((x, y, z), yaw)
    nk.cyl(1.7, 0.16, (x, y, z), "marble", seg=16)
    nk.cyl(1.25, 0.9, (x, y, z + 0.16), "velvet_red", seg=16)
    nk.cyl(1.4, 0.1, (x, y, z + 1.06), "gold", seg=16)
    for i in range(6):
        a = i / 6 * TAU + yaw
        px, py = x + 1.42 * math.cos(a), y + 1.42 * math.sin(a)
        nk.cyl(0.055, 2.15, (px, py, z + 1.1), "gold", seg=6)
    def roof(u, v):
        a = u * TAU
        r = 1.9 * (1 - v) ** 0.72 + 0.1
        return (x + r * math.cos(a), y + r * math.sin(a), z + 3.32 + 1.35 * v ** 1.15)
    for k in range(12):
        sheet(lambda u, v, k=k: roof((k + u) / 12, v), 2, 4, c1 if k % 2 else c2)
    nk.torus(2.0, 0.05, (x, y, z + 3.34), "gold", seg=24, sides=4)
    lights_on([V(x + 2.04 * math.cos(i / 24 * TAU), y + 2.04 * math.sin(i / 24 * TAU), z + 3.3) for i in range(25)], 0.42, 0.06)
    nk.lathe([(0.16, 0), (0.07, 0.12), (0.18, 0.28), (0.05, 0.44), (0.02, 0.7)], (x, y, z + 4.66), "gold", seg=8)
    for k in (-2, -1, 0, 1, 2):            # goods on the counter
        a = yaw + k * 0.5
        p = V(x, y, z + 1.16) + face_vec(a) * 1.08
        if goods_kind == "sweets":
            for j, m in enumerate(("velvet_pink", "cloth_white", "velvet_pink")):
                nk.cyl(0.11 - j * 0.015, 0.06, p + V(0, 0, j * 0.085), m, seg=8)
        else:
            nk.cyl(0.07, 0.19, p, "window_warm", seg=8, r2=0.095)
            octa(p + V(0, 0, 0.26), 0.06, "bulb")
    octa((x, y, z + 2.9), 0.22, "window_warm")
    nk.box((2.7, 0.08, 0.62), M @ V(0, -1.95, 2.42), "marble_dark", yaw=yaw)
    nk.tube([M @ V(a, -2.0, b) for a, b in ((-1.38, 2.4), (1.38, 2.4), (1.38, 3.06), (-1.38, 3.06))], 0.04, "gold", sides=4, closed=True)
    nk.sign(name, M @ V(0, -2.02, 2.73), yaw, 2.5, 0.56, style="gold")
    nk.collider_circle(x, y, 1.75, z0=z - 1, z1=z + 4)
    nk.mark("STALL", kind_id, V(x, y, z) + face_vec(yaw) * 2.45, yaw, name=name)
    nk.emitter("steam", V(x, y, z + 1.5) + face_vec(yaw) * 0.8)


def counter(kind, kind_id, name, M, w=3.6, sign_z=3.1):
    """A serving hatch on a building front (local frame, front -Y): counter, awning, sign, STALL/SHOP mark."""
    Y = yaw_of(M)
    nk.box((w, 0.7, 1.05), M @ V(0, -0.35, 0), "velvet_red", yaw=Y)
    nk.box((w + 0.12, 0.82, 0.08), M @ V(0, -0.35, 1.05), "gold", yaw=Y)
    nk.box((w - 0.4, 0.06, 1.3), M @ V(0, -0.03, 1.2), "window_warm", yaw=Y)
    def aw(u, v):
        return (-w / 2 - 0.2 + (w + 0.4) * u, -0.05 - 1.2 * v, 2.85 - 0.55 * v ** 1.4)
    for k in range(8):
        sheet(lambda u, v, k=k: aw((k + u) / 8, v), 1, 3, "velvet_red" if k % 2 else "cloth_white", M)
    lights_on([M @ V(*aw(0, 1)), M @ V(*aw(1, 1))], 0.3, 0.06)
    nk.box((w * 0.9, 0.12, 0.6), M @ V(0, -0.12, sign_z), "marble_dark", yaw=Y)
    nk.sign(name, M @ V(0, -0.2, sign_z + 0.3), Y, w * 0.85, 0.5, style="gold")
    p = M @ V(0, -2.2, 0)
    nk.mark(kind, kind_id, p, Y, name=name)
    nk.collider_box(*(M @ V(0, -0.35, 0)).xy, w + 0.2, 0.8, Y, z0=M.translation.z - 1, z1=M.translation.z + 2)


# ================================================================ DYN pieces (data driven by rides.js)
def searchlight(gid, x, y, z, speed, h=4.0, lean=0.34):
    """A searchlight on a short gilt lattice tower with a lacquer platform (review r3 #13: the iron read black): the head and its pale beam spin about the vertical axis
    (spin_* groups turn about the vertical at their pivot, rides.js)."""
    for dx in (-0.5, 0.5):
        for dy in (-0.5, 0.5):
            nk.tube([V(x + dx * 1.6, y + dy * 1.6, z), V(x + dx * 0.7, y + dy * 0.7, z + h)], 0.07, "gold", sides=4)
    for k in range(int(h / 1.0)):
        zz = z + k * 1.0
        f0, f1 = 1.6 - 0.9 * k / h, 1.6 - 0.9 * (k + 1) / h
        nk.tube([V(x - f0 / 2, y - f0 / 2, zz), V(x + f1 / 2, y - f1 / 2, zz + 1.0)], 0.04, "gold", sides=3)
        nk.tube([V(x + f0 / 2, y + f0 / 2, zz), V(x - f1 / 2, y + f1 / 2, zz + 1.0)], 0.04, "gold", sides=3)
    nk.cyl(0.75, 0.25, (x, y, z + h), "revue_lacquer", seg=12)
    nk.torus(0.78, 0.05, (x, y, z + h + 0.25), "gold", seg=16, sides=4)
    nk.collider_circle(x, y, 1.0, z0=z - 1, z1=z + h)
    g = nk.group(gid, (x, y, z + h + 0.3), speed=speed)
    base = V(x, y, z + h + 0.55)
    d = V(lean, 0, 1).normalized()
    loft([base - d * 0.3, base + d * 0.6], [0.45, 0.62], "gold", sides=10, group=g)
    loft([base + d * 0.6, base + d * 0.62], [0.55, 0.55], "window_warm", sides=10, group=g)
    loft([base + d * 0.66, base + d * 46], [0.5, 3.4], "revue_beam_blue", sides=12, group=g, caps=False)
    for s in (-1, 1):
        nk.tube([base + V(0, s * 0.7, -0.3), base + V(0, s * 0.7, 0.2)], 0.05, "gold", sides=4, group=g)
    return g


def spot_tower(gid, x, y, z, h, targets, tz):
    """A lattice tower with two follow spots aimed at the stage; the head sways (sway_* groups, rides.js)."""
    for dx in (-0.3, 0.3):
        for dy in (-0.3, 0.3):
            nk.cyl(0.07, h, (x + dx, y + dy, z), "gold", seg=5, caps=False)
    for k in range(int(h / 0.7)):
        zz = z + k * 0.7
        nk.tube([V(x - 0.3, y - 0.3, zz), V(x + 0.3, y - 0.3, zz + 0.7)], 0.04, "gold", sides=3)
        nk.tube([V(x + 0.3, y + 0.3, zz), V(x - 0.3, y + 0.3, zz + 0.7)], 0.04, "gold", sides=3)
        nk.tube([V(x - 0.3, y + 0.3, zz), V(x - 0.3, y - 0.3, zz + 0.7)], 0.04, "gold", sides=3)
        nk.tube([V(x + 0.3, y - 0.3, zz), V(x + 0.3, y + 0.3, zz + 0.7)], 0.04, "gold", sides=3)
    nk.box((1.9, 1.9, 0.16), (x, y, z + h), "gold")
    for k in range(4):                                     # a crimson velvet skirt round the platform
        a = k * PI / 2
        nk.box((1.95, 0.06, 0.7), (x + 0.97 * math.sin(a), y - 0.97 * math.cos(a), z + h - 0.62), "velvet_red", yaw=a)
    balustrade_iron = [V(x - 0.95, y - 0.95, z + h + 0.9), V(x + 0.95, y - 0.95, z + h + 0.9),
                       V(x + 0.95, y + 0.95, z + h + 0.9), V(x - 0.95, y + 0.95, z + h + 0.9)]
    nk.tube(balustrade_iron, 0.03, "gold", sides=4, closed=True)
    lights_on(balustrade_iron + balustrade_iron[:1], 0.3, 0.06)
    nk.collider_circle(x, y, 0.55, z0=z - 1, z1=z + h)
    g = nk.group(gid, (x, y, z + h))
    for k, t in enumerate(targets):
        c = V(x, y + (k - 0.5) * 0.9, z + h + 0.55)
        d = (V(t[0], t[1], tz) - c).normalized()
        loft([c - d * 0.35, c + d * 0.3], [0.22, 0.3], "revue_lacquer", sides=10, group=g, side=(0, 0, 1))      # (r3 #13: was iron)
        loft([c + d * 0.3, c + d * 0.32], [0.25, 0.25], "window_warm", sides=10, group=g, side=(0, 0, 1))
        end = V(t[0], t[1], tz + 0.05)
        if nklight is not None and hasattr(nklight, "follow_spot"):   # the light system's soft beam and deck pool
            nklight.follow_spot(tuple(c + d * 0.36), tuple(end), color=("#ffd6ea", "#fff1d6")[k % 2], r=1.3)
        else:
            loft([c + d * 0.36, end], [0.2, 1.1], "revue_beam", sides=12, group=g, side=(0, 0, 1), caps=False)
    return g


# ================================================================ round 2: windows, pavilions, greenery, lamps
def window_bay(M, w, h, z0, curtains=True, chand=None, mullions=False, depth=0.45, valance=True, lod=0):
    """A deep lit bay in the local XZ plane (front toward local -Y): an amber field set back behind an ivory
    reveal `depth` deep with a gilt edge and sill, a pair of tied-back crimson drapes and a valance, gold
    mullions if asked, a chandelier hanging in it when it is wider than 2 m (or chand=True).
    lod=1 (bays on the outer faces, 40 m and more from any path): coarser arches, a flat gilt edge, flat drapes
    and valance; no faces that only the wall behind could see."""
    Y = yaw_of(M)
    if lod:
        sg = 5

        def outline(e):                      # up the left jamb, over the arch, down the right (clockwise from the front)
            return ([(-w / 2 - e, z0)]
                    + [(-(w / 2 + e) * math.cos(PI * i / sg), z0 + h + (w / 2 + e) * math.sin(PI * i / sg)) for i in range(sg + 1)]
                    + [(w / 2 + e, z0)])

        def band(inner, outer, mat):         # a strip between two outlines given as 3D rows, facing the front / the opening
            n = len(inner)
            nk.add(inner + outer, [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)], mat, None, False)

        def row(e, y):
            return [M @ Vector((x, y, z)) for x, z in outline(e)]

        arched_panel(w, h, "revue_window", M, y=-0.02, z0=z0, seg=sg)
        band(row(0.0, -0.02), row(0.0, -depth), "revue_ivory")           # the reveal
        band(row(0.0, -depth), row(0.3, -depth), "revue_ivory")          # the frame's front
        band(row(0.3, -depth), row(0.3, 0.0), "revue_ivory")             # its outer side, back to the wall
        band(row(0.2, -depth - 0.02), row(0.32, -depth - 0.02), "gold")  # a flat gilt edge
        nk.box((w + 0.8, depth + 0.16, 0.14), M @ V(0, -depth / 2, z0 - 0.14), "gold", yaw=Y)
        if curtains:
            top = z0 + h + w * 0.32
            for s in (-1, 1):
                pts = [(s * w / 2, z0), (s * w * 0.36, z0), (s * w * 0.4, z0 + (top - z0) * 0.4), (s * w * 0.14, top), (s * w / 2, top)]
                vv = [M @ Vector((x, -0.09, z)) for x, z in pts]
                nk.add(vv, [[2, 1, 0], [4, 2, 0], [4, 3, 2]] if s > 0 else [[0, 1, 2], [0, 2, 4], [2, 3, 4]], "velvet_red", None, False)
            if valance:
                pts = [(-w / 2, top + 0.05), (-w / 2, top - 0.2), (0.0, top - 0.2 - w * 0.12), (w / 2, top - 0.2), (w / 2, top + 0.05)]
                nk.add([M @ Vector((x, -0.13, z)) for x, z in pts], [[0, 1, 2, 3, 4]], "velvet_red", None, False)
        return
    arched_panel(w, h, "revue_window", M, y=-0.02, z0=z0, seg=10)
    for s in (-1, 1):
        nk.box((0.3, depth, h), M @ V(s * (w / 2 + 0.15), -depth / 2, z0), "revue_ivory", yaw=Y)
    arch_band(w / 2, z0 + h, w / 2, 0.3, depth, "revue_ivory", M @ Matrix.Translation(V(0, -depth / 2, 0)), seg=8)
    arch_band(w / 2 + 0.3, z0 + h, w / 2 + 0.3, 0.09, 0.12, "gold", M @ Matrix.Translation(V(0, -depth - 0.04, 0)), seg=8)
    nk.box((w + 0.8, depth + 0.16, 0.14), M @ V(0, -depth / 2, z0 - 0.14), "gold", yaw=Y)
    if mullions:
        nk.tube([M @ V(0, -0.06, z0), M @ V(0, -0.06, z0 + h + w / 2)], 0.035, "gold", sides=4)
        nk.tube([M @ V(-w / 2, -0.06, z0 + h), M @ V(w / 2, -0.06, z0 + h)], 0.035, "gold", sides=4)
    if curtains:
        top = z0 + h + w * 0.32
        for s in (-1, 1):
            def drape(u, v, s=s):
                width = w * (0.1 + 0.26 * abs(v - 0.4) / 0.6)          # gathered at the tie-back
                return (s * (w / 2 - u * width), -0.08 - 0.05 * math.sin(u * 3 * PI), z0 + (top - z0) * v)
            sheet(drape, 6, 4, "velvet_red", M)
        if valance:
            swag(-w / 2 - 0.05, w / 2 + 0.05, -0.12, top + 0.05, w * 0.1, "velvet_red", M, band=0.22, nu=8, nv=3)
    if chand or (chand is None and w > 2.0):
        chandelier_small(M @ V(0, -0.35, z0 + h * 0.72 + 0.3), min(1.0, w * 0.35))


def arcade_face(a, b, z0, z1, face_yaw, bay=3.2, collide=True, thick=0.8, wall=True, bulbs=True, every=1, spill=False,
                lite=False, lod=0, foot=0.5):
    """An arcaded ivory wall from a to b (2D) between z0 and z1, facing face_yaw: lit window bays between
    marble pilasters, a gold string course, a bulb over each bay. foot: how far the wall goes below z0 (0 for a storey
    stacked on another, so its panel does not overlap the one below). wall=False dresses an existing wall face.
    lod=1: the bays as window_bay(lod=1) (faces seen only from far off)."""
    if wall:
        wall_face(a, b, z0 - foot, z0 - foot, z1, z1, "revue_ivory", thick=thick, collide=collide)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(L / bay))
    d = V((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    out = face_vec(face_yaw)
    off = thick / 2 + 0.02
    nk.box((L, 0.3, 0.25), V((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z1 - 0.55) + out * (off + 0.1), "gold", yaw=face_yaw)
    h = min(3.4, z1 - z0 - 1.6)
    for i in range(n):
        c = V(a[0], a[1]) + d * (L * (i + 0.5) / n) + out * off
        M = frame((c.x, c.y, z0), face_yaw)
        nk.box((0.45, 0.25, z1 - z0 - 0.6), M @ V(-L / n / 2, 0.0, 0.0), "marble", yaw=face_yaw)
        if h < 1.0 or i % every:
            continue
        w = min(1.8, L / n - 1.1)
        window_bay(M, w, max(0.6, h - w / 2), 0.35, curtains=not lite, chand=False, lod=lod)     # lite: seen from afar
        if bulbs:
            octa(M @ V(0, -0.5, h + 0.9), 0.09, "bulb")
    if spill and nklight is not None and hasattr(nklight, "window_spill"):
        nklight.window_spill(a, b, z0, count=n, depth=3.0, out=tuple(out.xy), intensity=0.45)
    if wall:
        nk.occluder(a, b, z0 - foot, z1)


def barrel_roof(w, d, rise, M, mat=ROOF, ribs=True, bulbs=True, front=True):
    """A crimson barrel roof in a local frame: the vault runs from local y=0 (the street end, a bulb-lined
    arched gable) back to y=d; it spans local x -w/2..w/2 and rises `rise` above local z=0."""
    def fn(u, v):
        return (w / 2 * math.cos(PI * u), d * v, rise * math.sin(PI * u))
    sheet(fn, 12, max(1, int(d / 2)), mat, M, flip=True)
    gable = [(w / 2 * math.cos(PI * i / 12), rise * math.sin(PI * i / 12)) for i in range(13)]
    for y0 in (0.0, d - 0.25):
        slab(gable, y0, y0 + 0.25, "revue_ivory", M)
    nk.tube([M @ V(x, -0.06, z + 0.06) for x, z in gable], 0.08, "gold", sides=4)
    if ribs:
        nr = max(3, int(d / 0.8))                     # gold ribs every 0.8 m (r2: doubled)
        for k in range(1, nr):
            y = d * k / nr
            nk.tube([M @ V(w / 2 * 1.01 * math.cos(PI * i / 10), y, rise * 1.02 * math.sin(PI * i / 10)) for i in range(11)],
                    0.045, "gold", sides=4)
        nk.tube([M @ V(0, 0, rise + 0.05), M @ V(0, d, rise + 0.05)], 0.06, "gold", sides=4)
    if bulbs:
        lights_on([M @ V(x * 1.04, -0.18, z * 1.04 + 0.1) for x, z in gable], 0.3, 0.08)
    if front:   # a small fan light in the gable
        r = min(w * 0.22, rise * 0.55)
        arched_panel(2 * r, 0.0, "revue_window", M, y=-0.03, z0=0.15, seg=10)
        for j in range(7):
            a = PI * j / 6
            nk.tube([M @ V(0, -0.08, 0.15), M @ V(r * math.cos(a), -0.08, 0.15 + r * math.sin(a))], 0.03, "gold", sides=3)


def pavilion(cx, yf, w, d, z, h, yaw, bays=None, storeys=2, awning=True, vaults=None, name=None, collide=True,
             crest=False):
    """A Revue pavilion (supper club, shop, inn): ivory body w x d x h with its front on the line through
    (cx, yf) facing yaw; arched curtained bays on every storey (count from the width), red awnings, a gold
    cornice with bulbs, and a row of crimson barrel roofs whose bulb-lined gables face the street.
    Returns the frame M (front = local -Y)."""
    M = frame((cx, yf, z), yaw)
    Y = yaw
    nk.box((w, d, h), M @ V(0, d / 2, -0.6), "revue_ivory", yaw=Y)
    nk.box((w + 0.3, 0.5, 0.7), M @ V(0, 0.1, -0.6), "marble_dark", yaw=Y)
    nk.box((w + 0.5, d + 0.4, 0.4), M @ V(0, d / 2, h - 0.6), "gold", yaw=Y)
    lights_on([M @ V(-w / 2 - 0.2, -0.25, h - 0.35), M @ V(w / 2 + 0.2, -0.25, h - 0.35)], 0.32, 0.08)
    n = bays or max(1, int(w / 3.2))
    bw = w / n
    zs = [0.4] + [0.4 + (h - 1.4) * k / storeys for k in range(1, storeys)]
    for i in range(n + 1):
        x = -w / 2 + bw * i
        nk.box((0.5, 0.32, h - 1.1), M @ V(x, -0.14, -0.2), "marble", yaw=Y)
        nk.box((0.62, 0.42, 0.22), M @ V(x, -0.18, h - 0.85), "gold", yaw=Y)
    for k, z0 in enumerate(zs):
        nk.box((w + 0.1, 0.3, 0.16), M @ V(0, -0.12, z0 - 0.3), "gold", yaw=Y) if k else None
        hh = (h - 1.4) / storeys - 1.0 - (bw - 0.9) / 2
        for i in range(n):
            Mi = M @ Matrix.Translation(V(-w / 2 + bw * (i + 0.5), 0, 0))
            ww = bw - 0.9
            window_bay(Mi, ww, max(0.8, hh), z0 + 0.1, chand=k == 0 and ww > 1.6)
            if awning and k == 0:
                aw = ww + 0.5
                top = z0 + 0.1 + max(0.8, hh) + ww / 2 + 0.5
                sheet(lambda u, v, aw=aw, top=top: (-aw / 2 + aw * u, -0.5 - 1.1 * v, top - 0.7 * v - 0.08 * math.sin(u * 8 * PI) * v),
                      8, 1, "velvet_red", Mi)
                nk.tube([Mi @ V(-aw / 2 + aw * j / 8, -1.62, top - 0.72) for j in range(9)], 0.04, "gold", sides=4)
    nv = vaults or max(1, round(w / 7.0))
    vw = w / nv
    for j in range(nv):
        Mv = M @ Matrix.Translation(V(-w / 2 + vw * (j + 0.5), 0.0, h - 0.2))
        barrel_roof(vw - 0.2, d, min(vw * 0.42, 3.6), Mv)
    if crest:
        fan_crest(M, h - 0.2, min(w * 0.3, 3.5), segs=8)
    if name:
        nk.sign(name, M @ V(0, -0.5, zs[1] - 0.75 if storeys > 1 else h - 1.4), Y, min(w - 1.5, 0.9 + 0.5 * len(name)), 0.6,
                style="gold")
    if collide:
        nk.collider_box(*(M @ V(0, d / 2, 0)).xy, w, d, Y)
        nk.occluder(tuple((M @ V(-w / 2 + 0.3, d / 2, 0)).xy), tuple((M @ V(w / 2 - 0.3, d / 2, 0)).xy), z - 1, z + h)
    return M


GARDEN = None             # asset_garden, when the land switches it on (rp.GARDEN = module)


def cypress(x, y, z, h=6.0, r=0.85, lod=1):
    """A dark Italian cypress (the sheet's dark columns at every stair head): asset_garden's in the revue palette
    when it is on (lod 0 beside paths, 1 elsewhere), else a ten-sided spindle."""
    if GARDEN is not None:
        res = GARDEN.cypress(x, y, z, height=h, width=min(1.6, max(0.6, 2 * r * 0.85)), palette="revue",
                             seed=int(abs(x * 7 + y * 13)) % 997, lod=lod)
        cx, cy, cr = res.get("collider") or (x, y, r * 0.8)
        nk.collider_circle(cx, cy, cr, z0=z - 1, z1=z + h)
        return res
    prof = [(r * 0.3, 0.0), (r * 0.85, h * 0.12), (r, h * 0.3), (r * 0.9, h * 0.55), (r * 0.6, h * 0.8), (0.05, h)]
    nk.cyl(0.12, 0.5, (x, y, z), "wood_dark", seg=5)
    nk.lathe([(a, b + 0.3) for a, b in prof], (x, y, z), "revue_cypress", seg=10)
    nk.collider_circle(x, y, r * 0.8, z0=z - 1, z1=z + h)


def pier_lamp(x, y, z, h=1.5, s=1.0, collide=False):
    """A triple-globe gilt standard on a balustrade pier or the pavement (emissive only, no light source)."""
    nk.cyl(0.07 * s, h, (x, y, z), "gold", seg=6)
    nk.cyl(0.13 * s, 0.25, (x, y, z), "gold", seg=6, r2=0.07 * s)
    top = z + h
    nk.tube([V(x - 0.34 * s, y, top - 0.05), V(x, y, top + 0.08), V(x + 0.34 * s, y, top - 0.05)], 0.035, "gold", sides=4)
    for dx, dz in ((-0.34, 0.12), (0.34, 0.12), (0.0, 0.36)):
        nk.sphere(0.15 * s, (x + dx * s, y, top + dz * s), "revue_lamp", seg=6, rings=3)
    if collide:
        nk.collider_circle(x, y, 0.2)


def attic_screen(a, b, z0, z1, face_yaw, bay=3.6, gaps=(), lintel=True):
    """A tall ivory screen wall along a border (hides the neighbour behind the roofs): pilasters, blind arcades
    with lit oculi, a gold cornice lined with bulbs, urns on the pilaster heads. gaps = [(t0, t1)] metres along
    a->b left open below z0 + 6 (a gate passage)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    d = V((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    out = face_vec(face_yaw)
    cuts = [0.0] + [t for g in gaps for t in g] + [L]
    for i in range(0, len(cuts), 2):
        p, q = V(a[0], a[1]) + d * cuts[i], V(a[0], a[1]) + d * cuts[i + 1]
        if (q - p).length > 0.2:
            wall_face(p.xy, q.xy, z0 - 0.5, z0 - 0.5, z1, z1, "revue_ivory", thick=0.7)
    for g0, g1 in gaps if lintel else ():
        p, q = V(a[0], a[1]) + d * g0, V(a[0], a[1]) + d * g1
        wall_face(p.xy, q.xy, z0 + 6.0, z0 + 6.0, z1, z1, "revue_ivory", thick=0.7, collide=False)
    n = max(1, int(L / bay))
    for i in range(n + 1):
        c = V(a[0], a[1]) + d * (L * i / n)
        if any(g0 - 0.5 <= L * i / n <= g1 + 0.5 for g0, g1 in gaps):
            continue
        for sg in (1, -1):
            nk.box((0.6, 0.3, z1 - z0 - 0.4), c + out * sg * 0.45 + V(0, 0, z0), "marble", yaw=face_yaw)
        nk.lathe([(0.25, 0), (0.14, 0.18), (0.32, 0.5), (0.2, 0.8), (0.06, 0.9)], (c.x, c.y, z1 + 0.3), "gold", seg=8)
        octa((c.x, c.y, z1 + 1.45), 0.14, "bulb", sz=1.5)
    for i in range(n):
        c = V(a[0], a[1]) + d * (L * (i + 0.5) / n)
        if any(g0 - 1 <= L * (i + 0.5) / n <= g1 + 1 for g0, g1 in gaps):
            continue
        for sg in (1, -1):
            M = frame((c + out * sg * 0.37).to_tuple(), face_yaw if sg > 0 else face_yaw + PI)
            arched_panel(bay - 1.4, z1 - z0 - 6.5, "marble", M, y=-0.02, z0=z0 + 3.0, seg=8 if sg > 0 else 4)
            if sg < 0:        # the back looks into the neighbouring land (drawn from there as the far version):
                nk.add([M @ V(0.5 * math.cos(TAU * i / 8), -0.03, z1 - 2.0 + 0.5 * math.sin(TAU * i / 8)) for i in range(8)],
                       [list(range(8))], "revue_window", None, False)        # a flat lit oculus, no mouldings
                continue
            arch_band((bay - 1.4) / 2, z0 + z1 - z0 - 3.5, (bay - 1.4) / 2, 0.12, 0.16, "gold", M, seg=8)
            nk.torus(0.55, 0.08, M @ V(0, -0.06, z1 - 2.0), "gold", seg=12, sides=4, rot=(PI / 2, 0, 0), yaw=yaw_of(M))
            nk.cyl(0.5, 0.04, M @ V(0, -0.03, z1 - 2.0), "revue_window", seg=10, rot=(PI / 2, 0, 0), yaw=yaw_of(M))
    for i in range(0, len(cuts), 2) if not lintel else [(None)]:
        p, q = (V(a[0], a[1]) + d * cuts[i], V(a[0], a[1]) + d * cuts[i + 1]) if i is not None else (V(*a), V(*b))
        if (q - p).length < 0.2:
            continue
        for sg in (1, -1):
            nk.box(((q - p).length + 0.4, 0.4, 0.4), ((p + q) / 2).to_3d() + V(0, 0, z1 - 0.4) + out * sg * 0.5, "gold", yaw=face_yaw)
        lights_on([p.to_3d() + V(0, 0, z1 + 0.1) + out * 0.62, q.to_3d() + V(0, 0, z1 + 0.1) + out * 0.62], 0.34, 0.08)
        nk.occluder(tuple(p.xy), tuple(q.xy), z0, z1)


def gate_towers(x, y, yaw, clear, h, z, cupola_r=1.6, tw=2.6, sign=None, group=None):
    """Two ivory towers either side of a passage (clear width `clear`), crimson cupolas with flags, a double bulb
    arch between them with a crown, the name on a marquee board both ways. Facing yaw (front = local -Y)."""
    M = frame((x, y, z), yaw)
    half = clear / 2 + tw / 2
    tops = []
    for s in (-1, 1):
        c = M @ V(s * half, 0, 0)
        nk.box((tw + 0.4, tw + 0.4, 1.0), (c.x, c.y, z - 0.4), "marble_dark", yaw=yaw)
        nk.box((tw, tw, h), (c.x, c.y, z), "revue_ivory", yaw=yaw, bevel=0.05)
        for zz in (h * 0.45, h - 0.4):
            nk.box((tw + 0.3, tw + 0.3, 0.35), (c.x, c.y, z + zz), "gold", yaw=yaw)
        for f in range(4):
            Mf = frame((c.x, c.y, z), yaw + f * PI / 2) @ Matrix.Translation(V(0, -tw / 2, 0))
            window_bay(Mf, 0.9, 1.6, h * 0.55, curtains=False, chand=False, depth=0.25)
            lights_on([Mf @ V(-tw / 2, -0.15, h - 0.1), Mf @ V(tw / 2, -0.15, h - 0.1)], 0.3, 0.07)
        top = dome(c.x, c.y, z + h, cupola_r, drum=1.2, h=cupola_r * 1.5, windows=6, ribs=8, group=group)
        tops.append(top)
        nk.collider_box(c.x, c.y, tw, tw, yaw)
    hs = clear / 2
    arch_band(hs, h * 0.62, h * 0.22, 0.45, 0.9, "gold", M, seg=22)
    arch_band(hs + 0.45, h * 0.62, h * 0.22 + 0.45, 0.3, 0.6, "velvet_red", M, seg=22)
    for k, rr in enumerate((hs + 0.9, hs - 0.1)):
        lights_on([M @ V(rr * math.cos(PI * i / 30), -0.5, h * 0.62 + (h * 0.22 + (0.9 if k == 0 else -0.1)) * math.sin(PI * i / 30))
                   for i in range(31)], 0.3, 0.09)
    crown(0, h * 0.84 + 1.0, 2.2, M, y=-0.2)
    swag(-hs + 0.3, hs - 0.3, -0.5, h * 0.62 - 0.1, 0.8, "velvet_red", M, depth=0.3, band=0.4)
    if sign:
        nk.sign(sign, M @ V(0, -0.65, h * 0.62 - 1.4), yaw, min(clear - 1.0, 5.6), 0.9, style="marquee")
        nk.sign(sign, M @ V(0, 0.65, h * 0.62 - 1.4), yaw + PI, min(clear - 1.0, 5.6), 0.9, style="marquee")
    return tops


def rotunda(cx, cy, R, z, z1, z2, z3, bays=12):
    """A free-standing two-storey round supper club: a drum of curtained glowing bays to z1 with a balcony ring
    and umbrellas, an upper drum of bays to z2, a crimson ribbed dome with bulbs to z3 and a gilt lantern."""
    for i in range(bays):
        a0, a1 = TAU * i / bays, TAU * (i + 1) / bays
        wall_face((cx + R * math.cos(a0), cy + R * math.sin(a0)), (cx + R * math.cos(a1), cy + R * math.sin(a1)),
                  z - 0.5, z - 0.5, z1, z1, "revue_ivory", thick=0.5, collide=False)
        am = (a0 + a1) / 2
        p = (cx + (R + 0.27) * math.cos(am), cy + (R + 0.27) * math.sin(am), z)
        Mi = frame(p, yaw_to((cx, cy), (cx + math.cos(am), cy + math.sin(am))))
        bw = TAU * R / bays
        window_bay(Mi, bw - 1.1, z1 - z - 3.2, 0.4, chand=True)
        nk.cyl(0.22, z1 - z, (cx + (R + 0.3) * math.cos(a0), cy + (R + 0.3) * math.sin(a0), z), "marble", seg=8)
    arc_box((cx, cy), R - 0.3, R + 1.3, 0.0, TAU, z1 - 0.4, z1, "revue_ivory", 36, inner=False, zt="plaza_stone")
    arc_box((cx, cy), R + 1.3, R + 1.42, 0.0, TAU, z1 - 0.4, z1, "gold", 36, inner=False, top=False)
    lights_on(arc((cx, cy), R + 1.38, 0.0, TAU, 60, z=z1 - 0.2), 0.32, 0.07)
    pts = [(cx + (R + 1.2) * math.cos(TAU * i / 16), cy + (R + 1.2) * math.sin(TAU * i / 16)) for i in range(17)]
    for p, q in zip(pts, pts[1:]):
        balustrade(p, q, z1, collide=False)
    for i in range(6):
        a = TAU * (i + 0.25) / 6
        umbrella(cx + (R + 0.45) * math.cos(a), cy + (R + 0.45) * math.sin(a), z1, 1.0, 2.0)
    Ru = R * 0.74
    nub = max(8, bays - 2)
    arc_box((cx, cy), 0.01, Ru, 0.0, TAU, z1, z2, "revue_ivory", 28, inner=False, top=False)
    for i in range(nub):
        a = TAU * (i + 0.5) / nub
        Mi = frame((cx + (Ru + 0.02) * math.cos(a), cy + (Ru + 0.02) * math.sin(a), z1),
                   yaw_to((cx, cy), (cx + math.cos(a), cy + math.sin(a))))
        window_bay(Mi, TAU * Ru / nub - 1.0, z2 - z1 - 2.6, 0.6, chand=False, depth=0.3)
    nk.torus(Ru + 0.1, 0.14, (cx, cy, z2), "gold", seg=32, sides=4)
    hd = z3 - z2 - 1.2
    prof = [(Ru + 0.1, 0.0), (Ru * 1.02, 0.25 * hd), (Ru * 0.84, 0.6 * hd), (Ru * 0.5, 0.88 * hd), (0.05, hd)]
    nk.lathe(prof, (cx, cy, z2), "roof_red", seg=24)
    for i in range(12):
        a = TAU * i / 12
        line = [V(cx + (r + 0.06) * math.cos(a), cy + (r + 0.06) * math.sin(a), z2 + zz) for r, zz in prof]
        nk.tube(line, 0.07, "gold", sides=4)
        lights_on(line, 0.5, 0.07)
    nk.lathe([(0.45, 0), (0.18, 0.5), (0.4, 0.9), (0.05, 1.8)], (cx, cy, z2 + hd - 0.1), "gold", seg=8)
    flag(cx, cy, z3 + 0.6, 2.2, 0.3)
    nk.collider_circle(cx, cy, R + 0.3)


def crag(points, ztop, zbot, out, seed=5, lean=0.35):
    """A grey crag falling from ztop to zbot along a 2D polyline, bulging out toward `out` (2D unit vector)
    as it drops, with ledges; the fallback for asset_rock's cliffs."""
    rr = random.Random(seed)
    P = [V(*p) for p in points]
    L = sum((b - a).length for a, b in zip(P, P[1:]))
    nu = max(8, int(L / 2.0))
    nv = 8
    noise = [[rr.uniform(-1, 1) for _ in range(nv + 1)] for _ in range(nu + 1)]

    def along(t):
        s = t * L
        for a, b in zip(P, P[1:]):
            l = (b - a).length
            if s <= l:
                return a.lerp(b, s / l)
            s -= l
        return P[-1]
    o = V(out[0], out[1])

    def fn(u, v):
        p = along(u)
        i, j = int(round(u * nu)), int(round(v * nv))
        depth = (ztop - zbot) * lean * v ** 1.3 + 1.2 * noise[i][j] + 0.8 * math.sin(u * 23 + v * 5)
        q = p + o * (0.4 + max(0.0, depth))
        return (q.x, q.y, ztop - (ztop - zbot) * v + 0.6 * noise[i][j])
    sheet(fn, nu, nv, "revue_crag", smooth=False)
    sheet(fn, nu, nv, "revue_crag", smooth=False, flip=True)


# ================================================================ swappable heroes (one function each)
def _asset(name, use):
    if not use:
        return None
    try:
        return __import__(name)
    except ImportError:
        return None


def proscenium(x, y, z, yaw, use_asset=True, **opts):
    """The stage frame. asset_proscenium (style "revue": the gold-and-crimson fan shell) when it is there, else
    the land's own scalloped half-dome. Returns the asset's anchors (height, curtain_line, ...)."""
    mod = _asset("asset_proscenium", use_asset)
    if mod is not None:
        res = mod.build(x, y, z, yaw, style="revue", **opts)
        BULB_RUNS.extend((r, 0.45, "bulb") for r in res.get("bulb_rows", []))
        return res
    w = opts.get("width", 24.0)
    apex = shell((x, y), w / 2 - 2.4, opts.get("height", 18.0) * 0.5, z + 1.2, z + 1.2 + 3.2)
    return {"height": apex - z}


def great_dome(x, y, z, diameter, drum_h, dome_h, windows=12, ribs=16, use_asset=True):
    """A palace dome: asset_court_kit.dome (revue colours) when it is there, else rp.dome. Returns the top z."""
    mod = _asset("asset_court_kit", use_asset)
    if mod is not None and hasattr(mod, "dome"):
        res = mod.dome(x, y, z, diameter=diameter, drum_h=drum_h, dome_h=dome_h, ribs=ribs, windows=windows,
                       colors="revue")
        return res["finial"][2] if "finial" in res else z + drum_h + dome_h
    return dome(x, y, z, diameter / 2, drum=drum_h, h=dome_h, windows=windows, ribs=ribs)


def bank_aisles(span, aisles):
    """The aisle centre angles (radians) of a bank: evenly spaced inside its span (asset_court_kit's rule)."""
    a0, a1 = span
    return [a0 + (a1 - a0) * (k + 1) / (aisles + 1) for k in range(aisles)]


def seating_bank(F, r0, rows, tread, rise, z, span, aisles, aw=3.3, focus=None, back_wall=False, wall_h=3.2,
                 use_asset=True):
    """A banked curved block of seats round F between the angles span (radians, 0 = east), rows stepping up
    from z (row k's tread at z + (k + 1) * rise), `aisles` evenly spaced carpeted aisles of width aw.
    asset_court_kit.seating (revue velvet) when it is there, else tiers(). Registers the walkable treads and
    aisle steps, one SEAT mark per place facing `focus`, chord colliders along the benches.
    Returns (seat count, built by the asset)."""
    focus = focus or F
    mod = _asset("asset_court_kit", use_asset)
    if mod is None or not hasattr(mod, "seating"):
        return tiers(F, r0, rows, tread, rise, z, 0.0, bank_aisles(span, aisles), aw=aw, focus=focus, span=span), False
    mid = (span[0] + span[1]) / 2
    res = mod.seating(F[0], F[1], z, mid - PI / 2, r0=r0, rows=rows, row_depth=tread, rise=rise, z_first=rise,
                      arc=math.degrees(span[1] - span[0]), aisles=aisles, aisle_w=aw, colors="revue",
                      back_wall=back_wall, wall_h=wall_h)
    for poly in res["rows"]:
        m = len(poly) // 2
        front, back = poly[:m], poly[m:][::-1]
        for i in range(m - 1):
            nk.walk([front[i], front[i + 1], back[i + 1], back[i]])
    for steps in res["aisles"]:
        for q in steps:
            nk.walk(q)
    for k, st in enumerate(res["seats"]):
        q = st["pos"]
        nk.mark("SEAT", "revue", q, yaw_to(q, focus), n=k, seat_height=0.42)
    # A8/A4/A6: the whole of every seat block (legroom, cushion, back: the full row depth) is solid, in chords of
    # 3 m at most. Before, chords covered every other seat pair only, so one could walk onto the terrain that lies
    # 0.6 m under the seats, inside the velvet, and could not climb out (sunk / walk-through / traps).
    for poly in res["rows"]:
        m = len(poly) // 2
        front, ztop = poly[:m], poly[0][2]
        rm = math.hypot(front[0][0] - F[0], front[0][1] - F[1]) + tread / 2
        ang = [math.atan2(p[1] - F[1], p[0] - F[0]) for p in front]
        ang = [a if abs(a - ang[0]) < PI else a + TAU * (1 if a < ang[0] else -1) for a in ang]
        i = 0
        while i < m - 1:
            j = i + 1
            while j < m - 1 and abs(ang[j + 1] - ang[i]) * rm <= 3.0:
                j += 1
            pa = (F[0] + rm * math.cos(ang[i]), F[1] + rm * math.sin(ang[i]))
            pb = (F[0] + rm * math.cos(ang[j]), F[1] + rm * math.sin(ang[j]))
            collide_strip(pa, pb, tread, ztop - 1.0, ztop + 1.3, ext=0.04)
            i = j
    BULB_RUNS.extend((r, 0.6, "bulb") for r in res.get("bulb_rows", []))
    return len(res["seats"]), True


def cliffs(path, heights, out=(0, -1), seed=5, use_asset=True, lod=2, palette="park", **kw):
    """The crag under the rim, hanging below the wall line: path = [(x, y, z_top)], heights per vertex; the face
    looks to the right of the path's direction. asset_rock.cliff when it is there (kw: ledges, openings, ...),
    else the land's own crag. Returns the asset's result (or {})."""
    mod = _asset("asset_rock", use_asset)
    if mod is not None and hasattr(mod, "cliff"):
        return mod.cliff([tuple(p) for p in path], list(heights), anchor="top", side="right", seed=seed, palette=palette,
                         lod=lod, cap=0.6, **kw)
    for (a, b), h in zip(zip(path, path[1:]), heights):
        d = V(b[0] - a[0], b[1] - a[1]).normalized()
        crag([a[:2], b[:2]], a[2], a[2] - h, (d.y, -d.x), seed)
    return {}


def revue_building(kind, use_asset=True, **kw):
    """Theatres, pavilions and clubs: asset_theatre's generator of that kind when it is there, else ours."""
    mod = _asset("asset_theatre", use_asset)
    if mod is not None and hasattr(mod, kind):
        return getattr(mod, kind)(**kw)
    return {"theatre": theatre, "pavilion": pavilion}[kind](**kw)


# ================================================================ round 3 (review r2)
def asset_result(res, collide=True, top=None, rails=True, bulbs=True, rail_h=1.2):
    """Register what an asset_theatre building hands back: walls round its footprint, its walk polygons and
    stair ramps, colliders on its balustrades, and its bulb polylines as BULBS marks (chase where the asset
    says so). Returns res."""
    fp = res.get("footprint") or []
    if collide and fp:
        z0 = min(p[2] for p in fp)
        z1 = top if top is not None else res.get("height", z0 + 12.0)
        for a, b in zip(fp, fp[1:] + fp[:1]):
            collide_seg(a, b, 0.6, z0 - 1.0, z1)
    for w in res.get("walk", []):
        nk.walk(w)
    for st in res.get("stairs", []):
        a, b, w = Vector(st["foot"]), Vector(st["head"]), st["width"]
        d = (b - a).to_2d()
        if d.length < 1e-3:
            continue
        n = Vector((-d.y, d.x, 0)).normalized() * (w / 2)
        nk.walk([tuple(a - n), tuple(a + n), tuple(b + n), tuple(b - n)])
    if rails:
        for a, b in res.get("rails", []):
            collide_seg(a, b, 0.3, a[2] - 0.3, a[2] + rail_h)
    if bulbs and nklight is not None:
        for r in res.get("bulbs", []):
            if len(r.get("pts", [])) >= 2:
                nklight.bulbs([tuple(p) for p in r["pts"]], spacing=max(0.25, r.get("pitch", 0.36)), color="#ffd27a",
                              pattern="chase" if r.get("chase") else "steady", size=0.22)
    return res


def pennant(x, y, z, h=4.0, yaw=0.0, mat="velvet_red"):
    """A crimson swallow-tail pennant on a gilt mast with a ball finial (the sheet's crest and dome flags)."""
    nk.cyl(0.06, h, (x, y, z), "gold", seg=6)
    nk.sphere(0.14, (x, y, z + h + 0.1), "gold", seg=6, rings=3)
    M = frame((x, y, z), yaw)
    pts = [M @ V(0, 0, h - 0.1), M @ V(1.2, 0.15, h - 0.25), M @ V(2.4, 0.3, h - 0.35), M @ V(1.9, 0.25, h - 0.7),
           M @ V(2.3, 0.3, h - 1.1), M @ V(1.1, 0.15, h - 1.0), M @ V(0, 0, h - 1.2)]
    nk.add(pts, [[0, 1, 5, 6], [1, 2, 3, 5], [3, 4, 5]], mat)
    nk.add(pts, [[6, 5, 1, 0], [5, 3, 2, 1], [5, 4, 3]], mat)


def rose_cluster(x, y, z, n=5, s=1.6, r=1.3, seed=0, lod=1):
    """A massed cluster of roses (n bushes at scale s) spilling over a wall head or rail: 3..5 m across.
    asset_garden.scatter("rose") in the revue palette when it is on, else n bush_rose props."""
    if GARDEN is not None:
        bed = [(x + (r + 0.9) * math.cos(TAU * k / 8), y + (r + 0.9) * math.sin(TAU * k / 8)) for k in range(8)]
        return GARDEN.scatter("rose", bed, count=n, seed=seed, z=z, size=(s * 0.85, s * 1.1), palette="revue", lod=lod,
                              batch="mesh", passable=False, min_gap=-0.8, height=1.2)
    g = random.Random(seed)
    for i in range(n):
        a = TAU * i / n + g.uniform(-0.3, 0.3)
        rr = 0 if i == 0 else r * g.uniform(0.6, 1.0)
        nk.put("bush_rose", x + rr * math.cos(a), y + rr * math.sin(a), g.uniform(0, TAU), s * g.uniform(0.85, 1.1), ref=z)


def swag_rail(points, z, pitch=4.0, drop=0.45, mat="velvet_red", out_yaw=None):
    """Crimson swags hung on the outer face of a balustrade between its piers (every `pitch` m) along the
    2D polyline `points` at rail height z. Returns the count."""
    n = 0
    for a, b in zip(points, points[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(round(L / pitch)))
        yaw = math.atan2(b[1] - a[1], b[0] - a[0]) if out_yaw is None else out_yaw     # faces the right of travel
        for i in range(k):
            p = V(a[0] + (b[0] - a[0]) * (i + 0.5) / k, a[1] + (b[1] - a[1]) * (i + 0.5) / k)
            M = frame((p.x, p.y, 0), yaw)
            seg = L / k
            swag(-seg / 2 + 0.2, seg / 2 - 0.2, -0.25, z + 0.95, drop, mat, M, band=0.2, nu=8, nv=3)
            n += 1
    return n


def witch_arch(x, y, clear, z0, z1, yaw=0.0, crest_w=6.0):
    """The triumphal attic over the Witch Walk (review r2 #7): a block closing the attic screen from z0 to z1
    across the alley, a bulb-lined arch cut along its underside, gilt cornice, a fan crest crest_w wide on top
    and two pennant masts. Front faces yaw. Returns the crest top z."""
    M = frame((x, y, 0), yaw)
    w = clear + 2.4
    hs = w / 2 - 0.6
    nk.box((w, 1.0, z1 - z0 - hs * 0.45), M @ V(0, 0, z0 + hs * 0.45), "revue_ivory", yaw=yaw)
    # the arch's spandrels hang below the block down to z0 at the piers
    for s in (-1, 1):
        nk.box((0.9, 1.0, hs * 0.45 + 0.2), M @ V(s * (w / 2 - 0.45), 0, z0 - 0.2), "revue_ivory", yaw=yaw)
    arch = [M @ V(hs * math.cos(PI * i / 16), -0.55, z0 + hs * 0.45 * math.sin(PI * i / 16)) for i in range(17)]
    nk.tube(arch, 0.12, "gold", sides=5)
    lights_on([p + V(0, 0, -0.15) for p in arch], 0.3, 0.08)
    for zz in (z1 - 0.4, z0 + hs * 0.45 + 0.3):
        nk.box((w + 0.5, 1.3, 0.4), M @ V(0, 0, zz), "gold", yaw=yaw)
    lights_on([M @ V(-w / 2 - 0.2, -0.7, z1 + 0.05), M @ V(w / 2 + 0.2, -0.7, z1 + 0.05)], 0.3, 0.08)
    for s in (-1, 1):                                             # pilasters with lit niches
        nk.box((0.7, 0.3, z1 - z0), M @ V(s * (w / 2 - 0.9), -0.6, z0), "marble", yaw=yaw)
        Mi = M @ Matrix.Translation(V(s * (w / 4), -0.5, 0))
        window_bay(Mi, 1.1, 1.6, z1 - 3.6, curtains=False, chand=False, depth=0.25)
    for side in (0.0, PI):
        fan_crest(frame((x, y, 0), yaw + side), z1, crest_w / 2, segs=10, y=-0.1)
    for s in (-1, 1):
        p = M @ V(s * (w / 2 - 0.4), 0, z1)
        pennant(p.x, p.y, p.z, 4.0, yaw + (PI / 2 if s > 0 else -PI / 2))
    nk.occluder(tuple((M @ V(-w / 2, 0, 0)).xy), tuple((M @ V(w / 2, 0, 0)).xy), z0 + hs * 0.45, z1)
    return z1 + crest_w / 2 + 1.7


def stage_door_porch(x, y, z, yaw, w=4.0, d=3.0, h=4.4):
    """An ivory stage-door porch (review r2 #11): an arched door under a gilt cornice, a 'Stage Door' marquee
    sign with bulbs and a lantern."""
    M = frame((x, y, z), yaw)
    nk.box((w, d, h), M @ V(0, d / 2, 0), "revue_ivory", yaw=yaw)
    nk.box((w + 0.3, d + 0.3, 0.35), M @ V(0, d / 2, h), "gold", yaw=yaw)
    nk.box((w + 0.2, d + 0.2, 0.5), M @ V(0, d / 2, -0.2), "marble_dark", yaw=yaw)
    nk.box((1.8, 0.1, 2.5), M @ V(0, -0.03, 0), "wood_dark", yaw=yaw)
    arched_panel(1.8, 2.5, "wood_dark", M, y=-0.04, z0=0.0, seg=8)
    arch_band(0.9, 2.5, 0.9, 0.18, 0.2, "gold", M @ Matrix.Translation(V(0, -0.08, 0)), seg=8)
    nk.box((w - 0.4, 0.5, 0.7), M @ V(0, -0.25, 3.35), "velvet_red", yaw=yaw)
    lights_on([M @ V(-w / 2 + 0.2, -0.55, 3.35), M @ V(w / 2 - 0.2, -0.55, 3.35), M @ V(w / 2 - 0.2, -0.55, 4.05),
               M @ V(-w / 2 + 0.2, -0.55, 4.05), M @ V(-w / 2 + 0.2, -0.55, 3.35)], 0.22, 0.06)
    nk.sign("Stage Door", M @ V(0, -0.52, 3.7), yaw, w - 0.9, 0.5, style="marquee")
    p = M @ V(1.4, -0.35, 2.6)
    nk.tube([M @ V(1.4, 0, 2.9), M @ V(1.4, -0.35, 2.9)], 0.04, "gold", sides=4)
    nk.cyl(0.14, 0.4, p, "revue_lamp", seg=6)
    nk.collider_box(*(M @ V(0, d / 2, 0)).xy, w, d, yaw)


def corbel_terrace(x, y, z, yaw, w=8.0, d=5.0, seed=0, lod=1):
    """A balconied terrace corbelled off an outer wall (review r2 #5): a slab on gilt-edged ivory brackets, a
    balustrade, a little domed gazebo and two umbrellas. Decorative (outside the walkable land). (x, y) =
    the middle of the wall line, the terrace stands out toward yaw. lod=1 (the outer faces are 40 m and more
    from any path): balusters at twice the pitch, a lighter gazebo."""
    M = frame((x, y, z), yaw)
    nk.box((w, d, 0.45), M @ V(0, -d / 2, -0.45), "revue_ivory", yaw=yaw)
    nk.box((w + 0.2, d + 0.2, 0.14), M @ V(0, -d / 2, -0.55), "gold", yaw=yaw)
    for k in range(5):
        u = -w / 2 + 0.6 + (w - 1.2) * k / 4
        slab([(0, 0), (d - 0.3, 0), (0, -2.6)], u - 0.2, u + 0.2, "revue_ivory",
             M @ Matrix.Rotation(-PI / 2, 4, "Z") @ Matrix.Translation(V(0, 0, -0.45)))
    pts = [M @ V(-w / 2 + 0.2, -0.1), M @ V(-w / 2 + 0.2, -d + 0.2), M @ V(w / 2 - 0.2, -d + 0.2), M @ V(w / 2 - 0.2, -0.1)]
    rails([(p.x, p.y) for p in pts], z, collide=False, spacing=1.44 if lod else 0.72)
    lights_on([p + V(0, 0, z + 1.05) for p in pts], 0.4, 0.07)
    g = M @ V(-w / 2 + 2.0, -d / 2)
    for k in range(6):
        a = TAU * k / 6
        nk.cyl(0.08, 2.6, (g.x + 1.3 * math.cos(a), g.y + 1.3 * math.sin(a), z), "gold", seg=4 if lod else 5, caps=not lod)
    nk.lathe([(1.6, 0), (1.5, 0.4), (1.0, 1.0), (0.3, 1.5), (0.03, 1.8)], (g.x, g.y, z + 2.6), ROOF, seg=12)
    nk.torus(1.55, 0.06, (g.x, g.y, z + 2.62), "gold", seg=12, sides=3 if lod else 4)
    lights_on([V(g.x + 1.62 * math.cos(TAU * i / 16), g.y + 1.62 * math.sin(TAU * i / 16), z + 2.6) for i in range(17)], 0.4, 0.07)
    for u in (0.8, 2.6):
        p = M @ V(u, -d / 2)
        umbrella(p.x, p.y, z, 1.4, 2.3)


def carpet(points, width, mat="velvet_red", lift=0.05, step=1.5):
    """A strip following the terrain (as nk.road_on, wound to face up: road_on's strips face down and the web
    culls them, so the Revue's carpets were invisible in round 2)."""
    P = nk._resample([(p[0], p[1]) for p in points], step, False)
    n = len(P)
    rows = []
    for i in range(n):
        a, b = P[max(0, i - 1)], P[min(n - 1, i + 1)]
        t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        sx, sy = -t.y * width / 2, t.x * width / 2
        rows.append([(P[i][0] + sx * k, P[i][1] + sy * k, (nk.terrain_height(P[i][0] + sx * k, P[i][1] + sy * k) or 0.0) + lift)
                     for k in (-1.0, 0.0, 1.0)])
    for a, b in zip(rows, rows[1:]):
        nk.add([a[0], a[1], a[2], b[0], b[1], b[2]], [[0, 3, 4, 1], [1, 4, 5, 2]], mat, None, True)


# ================================================================ round 4 (review r3)
def side_dress(a, b, z0, z1, face_yaw, pitch=3.4, panels=0.0, base=0.0, off=0.06):
    """Dress a plain building side from a to b (2D) between z0 and z1, facing face_yaw (review r3 #17, #7):
    marble pilasters every `pitch` m, a gold cornice with a bulb line, and, when panels > 0, a gilt-framed crimson
    lacquer panel `panels` high in every bay over a dark base course `base` high. Geometry only (the building's
    own collider stands behind). Returns the number of bays."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 1.0 or z1 - z0 < 0.8:
        return 0
    d = V((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    out = face_vec(face_yaw)
    n = max(1, round(L / pitch))
    mid = V((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for i in range(n + 1):
        c = V(a[0], a[1]) + d * (0.3 + (L - 0.6) * i / n) + out * (off + 0.11)
        nk.box((0.5, 0.22, z1 - z0 - 0.3), (c.x, c.y, z0), "marble", yaw=face_yaw)
    nk.box((L + 0.1, 0.34, 0.3), mid.to_3d() + V(0, 0, z1 - 0.3) + out * (off + 0.17), "gold", yaw=face_yaw)
    lights_on([V(a[0], a[1], z1 + 0.06) + out * (off + 0.3), V(b[0], b[1], z1 + 0.06) + out * (off + 0.3)], 0.4, 0.07)
    if base > 0:
        nk.box((L, 0.16, base), mid.to_3d() + V(0, 0, z0) + out * (off + 0.08), "marble_dark", yaw=face_yaw)
    if panels > 0:
        bw = (L - 0.6) / n
        for i in range(n):
            c = V(a[0], a[1]) + d * (0.3 + bw * (i + 0.5)) + out * off
            M = frame((c.x, c.y, z0 + base + 0.35), face_yaw)
            pw = bw - 1.1
            nk.box((pw, 0.05, panels), M @ V(0, -0.025, 0), "revue_lacquer", yaw=face_yaw)
            nk.tube([M @ V(x, -0.07, z) for x, z in ((-pw / 2, 0), (pw / 2, 0), (pw / 2, panels), (-pw / 2, panels))], 0.045,
                    "gold", sides=4, closed=True)
    return n


def poster_niche(M, w=2.0, h=2.6, z0=0.5, art=None, depth=0.25):
    """An arched lit niche on a blank pier (review r3 #16), front toward local -Y: an amber field in an ivory
    reveal with a gilt edge, a gilt-framed poster (BILLBOARD `art`) in it and an arch of bulbs over it."""
    Y = yaw_of(M)
    window_bay(M, w, h - w / 2, z0, curtains=False, chand=False, depth=depth)
    if art:
        pw, ph = w - 0.5, (h - w / 2) - 0.1
        nk.box((pw + 0.16, 0.05, ph + 0.16), M @ V(0, -0.07, z0 + 0.12), "gold", yaw=Y)
        nk.billboard(art, M @ V(0, -0.13, z0 + 0.2 + ph / 2), Y, pw, ph)
    r = w / 2 + 0.55
    lights_on([M @ V(-r, -depth - 0.1, z0)] + [M @ V(-r * math.cos(PI * j / 12), -depth - 0.1, z0 + h - w / 2 + r * math.sin(PI * j / 12))
                                               for j in range(13)] + [M @ V(r, -depth - 0.1, z0)], 0.3, 0.07)



# ================================================================ walkers and the terrain's cliffs
def _collider_list():
    """The registered colliders in web space: ('box', x, z, yaw, w, d, y0, y1) / ('circle', x, z, 0, r, 0, y0, y1)."""
    out = []
    for m in nk._manifest:
        if m["kind"] != "COLLIDER":
            continue
        p = m["props"]
        y0, y1 = p.get("y0", -1e9), p.get("y1", 1e9)
        if m["id"] == "box":
            out.append(("box", m["pos"][0], m["pos"][2], m["yaw"], p["w"], p["d"], y0, y1))
        else:
            out.append(("circle", m["pos"][0], m["pos"][2], 0.0, p["r"], 0.0, y0, y1))
    return out


def _clearance(c, px, pz):
    """Distance from a point to the collider's surface (0 inside), as world.js push() measures it."""
    if c[0] == "circle":
        return max(0.0, math.hypot(px - c[1], pz - c[2]) - c[4])
    _, x, z, yaw, w, d, _, _ = c
    dx, dz = px - x, pz - z
    cs, sn = math.cos(yaw), math.sin(yaw)
    lx, lz = dx * cs - dz * sn, dx * sn + dz * cs
    return math.hypot(lx - max(-w / 2, min(w / 2, lx)), lz - max(-d / 2, min(d / 2, lz)))


def _push_out(c, px, pz, clear):
    """Unit direction and distance to move a point at (px, pz) so that it is `clear` from collider c's surface,
    or None when it is far enough already."""
    if c[0] == "circle":
        dx, dz = px - c[1], pz - c[2]
        d = math.hypot(dx, dz)
        if d >= c[4] + clear:
            return None
        if d < 1e-6:
            return (1.0, 0.0), c[4] + clear
        return (dx / d, dz / d), c[4] + clear - d
    _, x, z, yaw, w, dd, _, _ = c
    dx, dz = px - x, pz - z
    cs, sn = math.cos(yaw), math.sin(yaw)
    lx, lz = dx * cs - dz * sn, dx * sn + dz * cs
    qx, qz = max(-w / 2, min(w / 2, lx)), max(-dd / 2, min(dd / 2, lz))
    ex, ez = lx - qx, lz - qz
    d = math.hypot(ex, ez)
    if d >= clear:
        return None
    if d > 1e-6:
        u, move = (ex / d, ez / d), clear - d
    elif w / 2 - abs(lx) < dd / 2 - abs(lz):                       # inside: out through the nearer long face
        u, move = ((1.0 if lx >= 0 else -1.0), 0.0), w / 2 - abs(lx) + clear
    else:
        u, move = (0.0, (1.0 if lz >= 0 else -1.0)), dd / 2 - abs(lz) + clear
    return (u[0] * cs + u[1] * sn, -u[0] * sn + u[1] * cs), move


def lane(id, points, closed=True, step=0.75, start_z=None, clear=0.6, iters=80, **props):
    """nk.lane, then every point is pushed out of whatever stands within `clear` metres of it (A9: 0.5 m free on both
    sides of a guest lane, round furniture, never through it): the lane is the polyline of its points, kept
    off every collider whose height range meets a walker on that floor (as world.js push() decides it)."""
    P = [list(q) for q in nk._resample(points, step, closed)]
    cols = _collider_list()
    out, ref = [], start_z
    for x, y in P:                                          # the floor each point stands on (before moving)
        z = nk.ground(x, y, ref)
        ref = z
        out.append(z)
    zs = out
    n = len(P)

    def normal(k):
        a, b = P[(k - 1) % n] if (closed or k > 0) else P[k], P[(k + 1) % n] if (closed or k < n - 1) else P[k]
        tx, ty = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, ty) or 1.0
        return -ty / L, tx / L                         # blender (x, y) left of the way along

    def relax(rounds):
        for it in range(rounds):
            worst = 0.0
            for k, q in enumerate(P):
                z = zs[k]
                nx_, ny_ = normal(k)
                for c in cols:
                    if z + 1.6 < c[6] or z + 0.35 > c[7]:
                        continue
                    r = _push_out(c, q[0], -q[1], clear)
                    if r is None:
                        continue
                    (ux, uz), mv = r
                    ux, uy = ux, -uz                    # to blender (x, y)
                    dn = ux * nx_ + uy * ny_            # the part of the push across the way
                    side = 1.0 if dn >= 0 else -1.0
                    amt = min(mv / max(abs(dn), 0.4), 1.6)
                    q[0] += nx_ * side * amt * 0.5
                    q[1] += ny_ * side * amt * 0.5
                    worst = max(worst, mv)
            if worst < 0.01:
                break

    relax(40)
    for _ in range(2):                                  # smooth the bends the detours made, then clear them again
        Q = [list(q) for q in P]
        for k in range(n):
            if not closed and k in (0, n - 1):
                continue
            a, b = Q[(k - 1) % n], Q[(k + 1) % n]
            P[k][0] += 0.35 * ((a[0] + b[0]) / 2 - P[k][0])
            P[k][1] += 0.35 * ((a[1] + b[1]) / 2 - P[k][1])
        relax(25)
    res = []
    ref = start_z
    for q in P:
        z = nk.ground(q[0], q[1], ref)
        ref = z
        res.append((q[0], q[1], z))
    nk.mark("PATH", id, res[0], 0, points=[nk._t3(p) for p in res], closed=closed, **props)
    short = sum(1 for k, q in enumerate(P) for c in cols if not (zs[k] + 1.6 < c[6] or zs[k] + 0.35 > c[7])
                and _clearance(c, q[0], -q[1]) < clear - 0.1)
    print(f"REVUE lane {id}: {len(P)} points, {short} within {clear - 0.1:.2f} m of a collider")
    return res


def guard_cliffs(min_drop=2.0, radius=0.4, inset=0.5, report="REVUE"):
    """A8/A3/A5: the terrain is a 1 m grid, so every step between two levels (a plateau edge, a palace terrace over
    the Row) is a 1 m wide ramp of 4 to 12 m. world.walk() refuses a drop of more than 1.25 m per step but takes a
    10 cm step down that ramp, and a walker cannot climb it back: a trap behind a rail that ends 0.3 m short, or
    under a wall collider that stops at the upper floor. Every terrain cell with a rise of `min_drop` or more that
    a walker could enter (a 10 cm grid of points on its steep middle, `inset` m under its top and over its foot, at
    the terrain's own height, clear of every collider by less than a body radius) gets a collider box over that
    steep part: z from 1 m under its low side to 1 m over its high side, merged along rows and columns. A cell
    crossed by a sloping walk surface (a stair or ramp between the levels) is left open.
    Returns (cells found open, boxes added)."""
    t = nk._state["terrain"]
    if not t:
        return 0, 0
    H, nx, ny, cell, x0, y0 = t["H"], t["nx"], t["ny"], t["cell"], t["x0"], t["y0"]
    cols = _collider_list()
    sloped = [tri for tri in nk._state["walks"] if max(v.z for v in tri) - min(v.z for v in tri) > 0.2]
    boxes = {}
    for j in range(ny - 1):
        for i in range(nx - 1):
            if j * (nx - 1) + i in t["holes"]:
                continue
            h = (H[j][i], H[j][i + 1], H[j + 1][i + 1], H[j + 1][i])
            if None in h or max(h) - min(h) < min_drop:
                continue
            lo, hi = min(h), max(h)
            xa, ya = x0 + i * cell, y0 + j * cell
            joined = False                            # a stair or ramp over the cell joins its levels: not a wall
            for tri in sloped:
                if max(v.x for v in tri) < xa or min(v.x for v in tri) > xa + cell or max(v.y for v in tri) < ya or min(v.y for v in tri) > ya + cell:
                    continue
                if lo + 0.3 < sum(v.z for v in tri) / 3 < hi - 0.3:
                    joined = True
                    break
            if joined:
                continue
            steep = []                                # the points of the face that a walker could be standing on
            for a in range(11):
                for b in range(11):
                    px, py = xa + cell * a / 10, ya + cell * b / 10
                    z = nk.terrain_height(px, py)
                    if z is None or not (lo + inset <= z <= hi - inset):
                        continue
                    steep.append((px, py, z))
            if not steep:
                continue
            open_pt = any(not any(not (z + 1.6 < c[6] or z + 0.35 > c[7]) and _clearance(c, px, -py) < radius for c in cols)
                          for px, py, z in steep if z >= hi - inset - 1.2)
            if open_pt:
                boxes[(i, j)] = [min(p[0] for p in steep) - 0.05, max(p[0] for p in steep) + 0.05,
                                 min(p[1] for p in steep) - 0.05, max(p[1] for p in steep) + 0.05, lo, hi]
    out = []                                           # merge touching boxes of equal extent (rows, then columns)
    for key in sorted(boxes, key=lambda k: (k[1], k[0])):
        bx = boxes[key]
        for o in out:
            if abs(o[2] - bx[2]) < 0.2 and abs(o[3] - bx[3]) < 0.2 and abs(o[1] - bx[0]) < 0.12:
                o[1] = bx[1]; o[4] = min(o[4], bx[4]); o[5] = max(o[5], bx[5])
                break
        else:
            out.append(list(bx))
    merged = []
    for bx in sorted(out, key=lambda o: (o[0], o[2])):
        for o in merged:
            if abs(o[0] - bx[0]) < 0.2 and abs(o[1] - bx[1]) < 0.2 and abs(o[3] - bx[2]) < 0.12:
                o[3] = bx[3]; o[4] = min(o[4], bx[4]); o[5] = max(o[5], bx[5])
                break
        else:
            merged.append(list(bx))
    for xa, xb, ya, yb, lo, hi in merged:
        nk.collider_box((xa + xb) / 2, (ya + yb) / 2, xb - xa, yb - ya, 0.0, z0=lo - 1.0, z1=hi + 1.0)
    print(f"{report} guard_cliffs: {len(boxes)} open cliff cells -> {len(merged)} colliders")
    return len(boxes), len(merged)


# ================================================================ export hygiene (cleanup pass)
def drop_hidden_twins(report="REVUE"):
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


# ================================================================ export hygiene: no two surfaces in one plane
def _clip_area(P, Q):
    """Area of the overlap of two convex 2D polygons (Sutherland-Hodgman); Q is wound either way."""
    def area(pts):
        return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area(Q) < 0:
        Q = Q[::-1]
    out = P if area(P) >= 0 else P[::-1]
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]
        inp, out = out, []
        if not inp:
            break
        def side(p):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return abs(area(out)) if len(out) >= 3 else 0.0


SAME_PIECE = []
FOUND = []


def lift_coplanar(passes=3, **kw):
    """lift_coplanar_once until nothing lies in another's plane (a lift can bring a piece into the plane of a third)."""
    total = 0
    for _ in range(passes):
        n = _lift_once(**kw)
        total += n
        if not n:
            break
    return total


def _lift_once(lift=0.02, gap=0.008, min_area=0.002, report="REVUE", dry=False):
    """Z-fighting at the source: wherever two faces of one facing lie in one plane (within `gap`) and really overlap,
    the smaller connected piece (fewer faces; the later one on a tie) is moved `lift` m along its own normal, so it
    stands proud of what it lies on. Pieces are connected components of shared vertices, so a trim, carpet, panel or
    box moves whole, with no crack at its edge, and only once. Static buckets only. Returns the number of pieces lifted."""
    import collections
    tris, par = [], {}
    pieces, parea = {}, {}
    for key, b in nk._buckets.items():
        if key[0] is not None or not b["f"]:
            continue
        V, F = b["v"], b["f"]
        p = list(range(len(V)))

        def root(i, p=p):
            while p[i] != i:
                p[i] = p[p[i]]
                i = p[i]
            return i
        for f in F:
            for i in f[1:]:
                ra, rb = root(f[0]), root(i)
                if ra != rb:
                    p[ra] = rb
        par[key] = p
        for fi, f in enumerate(F):
            pc = (key, root(f[0]))
            pieces[pc] = pieces.get(pc, 0) + 1
            for i in range(1, len(f) - 1):
                A, B, C = V[f[0]], V[f[i]], V[f[i + 1]]
                n = (B - A).cross(C - A)
                ln = n.length
                if ln < 1e-9:
                    continue
                n = n / ln
                tris.append((pc, key[1], n, n.dot(A), (A, B, C)))
                parea[pc] = parea.get(pc, 0.0) + ln / 2
    bins = collections.defaultdict(list)
    for ti, t in enumerate(tris):
        n = t[2]
        bins[(round(n.x * 100), round(n.y * 100), round(n.z * 100))].append((t[3], ti))
    victims, under, nbrs = {}, {}, {}
    for k, lst in bins.items():
        lst.sort()
        cl = [lst[0]]
        for e in lst[1:] + [None]:
            if e is not None and e[0] - cl[-1][0] <= gap:
                cl.append(e)
                continue
            if len(cl) > 1 and cl[-1][0] - cl[0][0] <= 2 * gap:
                grid = collections.defaultdict(list)
                for _d, ti in cl:
                    pts = tris[ti][4]
                    for gx in range(int(min(p.x for p in pts) // 2), int(max(p.x for p in pts) // 2) + 1):
                        for gy in range(int(min(p.y for p in pts) // 2), int(max(p.y for p in pts) // 2) + 1):
                            grid[(gx, gy)].append(ti)
                seen = set()
                for cell in grid.values():
                    for ia in range(len(cell)):
                        for ib in range(ia + 1, len(cell)):
                            ta, tb = cell[ia], cell[ib]
                            if (ta, tb) in seen:
                                continue
                            seen.add((ta, tb))
                            n = tris[ta][2]
                            ax = max(range(3), key=lambda i: abs(n[i]))
                            u, v = [i for i in range(3) if i != ax]
                            P = [(q[u], q[v]) for q in tris[ta][4]]
                            Q = [(q[u], q[v]) for q in tris[tb][4]]
                            if _clip_area(P, Q) * abs(n[ax]) < min_area:
                                continue
                            pa, pb = tris[ta][0], tris[tb][0]
                            FOUND.append((round(_clip_area(P, Q) * abs(n[ax]), 3), tris[ta][1], tris[tb][1], tuple(round(c, 1) for c in tris[ta][4][0]), pa == pb))
                            if pa == pb:                      # within one piece: nothing to lift, reported for the source
                                SAME_PIECE.append((round(_clip_area(P, Q) * abs(n[ax]), 2), tris[ta][1], tuple(round(c, 2) for c in tris[ta][4][0])))
                                continue
                            rank = lambda c: (-round(parea[c], 2), str(c[0]), c[1])     # one total order: the piece of less area is above
                            hi_, lo_ = (pa, pb) if rank(pa) > rank(pb) else (pb, pa)
                            under.setdefault(hi_, set()).add(lo_)
                            nbrs.setdefault(hi_, set()).add(lo_)
                            nbrs.setdefault(lo_, set()).add(hi_)
                            nn = tris[ta][2] if hi_ == pa else tris[tb][2]
                            ent = victims.setdefault(hi_, {}).setdefault((round(nn.x, 2), round(nn.y, 2), round(nn.z, 2)), [nn, 0.0])
                            ent[1] += _clip_area(P, Q) * abs(n[ax])
            cl = [e] if e is not None else []
    involved = set(nbrs)
    if dry:
        return 0
    # layers: a piece goes above every different-material piece it lies on (a carpet on a floor), and takes a layer
    # of its own against same-material neighbours (stacked wall panels), working from the largest piece down
    level = {}
    for c in sorted(involved, key=lambda c: (-round(parea[c], 2), str(c[0]), c[1])):
        L = max([level[u] + 1 for u in under.get(c, ()) if u in level and u[0][1] != c[0][1]], default=0)
        taken = {level[u] for u in nbrs[c] if u in level and u[0][1] == c[0][1]}
        while L in taken:
            L += 1
        level[c] = L

    def lev(c):
        return level[c]
    if os.environ.get('REVUE_DBG'):
        import collections as _c
        print('LEVELS', sorted(_c.Counter(lev(c) for c in victims).items()))
        for c in sorted(victims, key=lev, reverse=True)[:6]:
            print('DEEP', lev(c), c[0][1], round(parea[c], 1), [(u[0][1], round(parea[u], 1), lev(u)) for u in list(under[c])[:4]])
    moved = set()
    for (key, rt), n in victims.items():
        b = nk._buckets[key]
        p = par[key]

        def root(i, p=p):
            while p[i] != i:
                i = p[i]
            return i
        done = set()
        for f in b["f"]:
            if root(f[0]) == rt:
                done.update(f)
        amount = lift * min(lev((key, rt)), 4)
        chosen, grow = [], []                           # off every plane it lies on at once; a slab with both faces on
        for nn, _ar in sorted(n.values(), key=lambda e: -e[1]):          # something grows along that axis instead
            if any(nn.dot(c) < -0.9 for c in chosen):
                grow.append(next(c for c in chosen if nn.dot(c) < -0.9))
                chosen = [c for c in chosen if nn.dot(c) >= -0.9]
            elif not any(nn.dot(g) < -0.9 or nn.dot(g) > 0.9 for g in grow):
                chosen.append(nn)
        ctr = sum((b["v"][i] for i in done), Vector((0.0, 0.0, 0.0))) / max(1, len(done))
        for g in list(grow):                            # a flat card has no slab to grow: it simply stands proud
            ext = [(b["v"][i] - ctr).dot(g) for i in done]
            if max(ext) - min(ext) < 0.005:
                grow.remove(g)
                chosen.append(g)
        shift = sum(chosen, Vector((0.0, 0.0, 0.0))) * amount
        pass
        for i in done:
            d_ = shift.copy()
            for g in grow:
                d_ += g * (amount if (b["v"][i] - ctr).dot(g) > 0 else -amount)
            b["v"][i] = b["v"][i] + d_
        if os.environ.get('REVUE_DBG'):
            cc = sum((b["v"][i] for i in done), Vector((0.0, 0.0, 0.0))) / max(1, len(done))
            print('MOVE', key[1], tuple(round(x, 1) for x in cc), 'lev', lev((key, rt)), 'faces', len(done), 'shift', tuple(round(x, 3) for x in shift), 'grow', [tuple(round(x,1) for x in g) for g in grow])
        moved.add((key, rt))
    print(f"{report} coplanar pieces lifted {lift * 100:.0f} cm a layer: {len(moved)}, deepest {max(level.values(), default=0)}")
    return len(moved)


def drop_duplicate_faces(report="REVUE"):
    """Remove faces that are given twice, same corners and same facing, in one bucket: the post at the joint of two
    balustrade runs, a box laid twice. The second copy lies exactly on the first (it z-fights with it for ever).
    Static buckets only. Returns the number of triangles removed."""
    seen, drop = {}, {}
    for key, b in nk._buckets.items():
        if key[0] is not None or not b["f"]:
            continue
        V = b["v"]
        for fi, f in enumerate(b["f"]):
            if len(f) < 3:
                continue
            pk = frozenset((round(V[i][0], 3), round(V[i][1], 3), round(V[i][2], 3)) for i in f)
            if len(pk) != len(f):
                continue
            n = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]])
            if n.length < 1e-12:
                continue
            k = (key, pk)
            if k in seen and seen[k].dot(n) > 0:
                drop.setdefault(key, set()).add(fi)
            else:
                seen.setdefault(k, n)
    tris = 0
    for key, idx in drop.items():
        b = nk._buckets[key]
        keep = [i for i in range(len(b["f"])) if i not in idx]
        tris += sum(len(b["f"][i]) - 2 for i in idx)
        if b.get("nkbake_x"):
            before = [0]
            for i in range(len(b["f"])):
                before.append(before[-1] + (0 if i in idx else 1))
            b["nkbake_x"] = [(before[n0], before[min(n1, len(b["f"]))], r_, c_) for n0, n1, r_, c_ in b["nkbake_x"]]
        b["f"] = [b["f"][i] for i in keep]
        b["s"] = [b["s"][i] for i in keep]
    print(f"{report} duplicate faces dropped: {sum(len(v) for v in drop.values())} ({tris} triangles)")
    return tris
