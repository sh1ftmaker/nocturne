"""NOCTURNE hub: ground, perimeter wall, gate, entrance plaza, promenade, fountain, ring road,
castle on its hill and the distant skyline. Writes hub.glb + manifest/hub.json.

Mark yaw convention: SHOP/STALL/GAME/STAMP face the customer; SPAWN, SHOW and PHOTO are the way
the player/viewer looks (toward the subject).
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

nk.reset()
R = random.Random(21)
PI = math.pi
TAU = math.tau

# ---------------------------------------------------------------- materials
FL_ROSE = nk.mat_def("hub_flood_rose", "#e6c6d6", 0.7, 0.0, "#ff7fb0", 0.34)
FL_VIOLET = nk.mat_def("hub_flood_violet", "#d2c4e6", 0.7, 0.0, "#8f66ff", 0.30)
FL_GOLD = nk.mat_def("hub_flood_gold", "#f1dcc4", 0.6, 0.0, "#ffab52", 0.55)
ROOF = nk.mat_def("hub_roof_castle", "#37358a", 0.4, 0.25, "#2c2a96", 0.28)
FAR = nk.mat_def("hub_silhouette", "#2b2354", 1.0, 0.0, "#35246a", 0.42)
HILL = nk.mat_def("hub_hill_far", "#1d1f3e", 1.0, 0.0, "#1d1648", 0.38)
PROMISE = nk.mat_def("hub_promise_gold", "#ffd06a", 0.22, 0.85, "#ffab30", 0.55)

# ---------------------------------------------------------------- helpers
REGIONS = [(-40, 40, 66, 116), (-165, -68, -30, 90), (68, 165, -30, 95),
           (45, 165, -145, -40), (-165, -45, -145, -40)]


def in_region(x, y, m=0.6):
    return any(a - m < x < b + m and c - m < y < d + m for a, b, c, d in REGIONS)


def on_ring(x, y, m=0.7):
    return 56 - m < math.hypot(x, y) < 64 + m


def yaw_to(p, t):
    return math.atan2(t[0] - p[0], -(t[1] - p[1]))


def frame(origin, yaw):
    """local (x right, y back, z up) -> world for something whose front faces yaw."""
    M = Matrix.Translation(Vector(origin)) @ Matrix.Rotation(yaw, 4, "Z")
    return lambda x, y, z=0.0: M @ Vector((x, y, z))


SOLID = {"lamp": 0.3, "lamp_double": 0.35, "banner": 0.28, "tree_blossom": 0.5,
         "tree_wisteria": 0.5, "tree_pine": 0.6, "planter": 0.6, "flower_urn": 0.45,
         "candelabra": 0.35, "rope_post": 0.12, "bin": 0.3, "cafe_table": 0.5}


def put(name, x, y, z=0.0, yaw=0.0, scale=1.0, solid=True):
    nk.prop(name, (x, y, z), yaw, scale)
    if solid and z < 0.5:
        if name == "bench":
            nk.collider_box(x, y, 1.9 * scale, 0.7 * scale, yaw)
        elif name == "hedge":
            nk.collider_box(x, y, 2.0 * scale, 0.8 * scale, yaw)
        elif name in SOLID:
            nk.collider_circle(x, y, SOLID[name] * scale)


_OCT = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
_OCTF = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]]


def bulbs(points, spacing=0.4, r=0.07, mat="bulb"):
    """nk.bulbs with 8-triangle beads (a 36-triangle sphere each blows the hub budget)."""
    P = [Vector(p) for p in points]
    carry, k = 0.0, r * 1.25
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        s = carry
        while s < L:
            c = a.lerp(b, s / L)
            nk.add([c + Vector(v) * k for v in _OCT], _OCTF, mat, None, True)
            s += spacing
        carry = s - L


with open(os.path.join(nk.GLB_DIR, "lt", "catalog.json")) as _f:
    LT = json.load(_f)


def lt(name, x, y, yaw):
    """A LanternTown building (pos = footprint centre) with its collider from the catalogue."""
    nk.building(name, (x, y, 0), yaw)
    nk.collider_box(x, y, LT[name]["width"], LT[name]["depth"], yaw)


def lt_row(names, cx, cy, yaw):
    """Terrace of LanternTown houses, fronts flush; (cx, cy) = middle of the shared front line."""
    F = frame((cx, cy, 0), yaw)
    x = -sum(LT[n]["width"] for n in names) / 2
    for n in names:
        w = LT[n]["width"]
        p = F(x + w / 2, LT[n]["depth"] / 2, 0)
        lt(n, p.x, p.y, yaw)
        x += w


def lantern(pos, s=1.0):
    x, y, z = pos
    nk.cyl(0.22 * s, 0.1 * s, (x, y, z), "gold", seg=8)
    nk.cyl(0.17 * s, 0.42 * s, (x, y, z + 0.1 * s), "bulb", seg=6, r2=0.24 * s, caps=False)
    nk.cyl(0.34 * s, 0.3 * s, (x, y, z + 0.52 * s), "gold", seg=8, r2=0.04)
    nk.sphere(0.07 * s, (x, y, z + 0.88 * s), "gold", seg=6, rings=4)


def window(pos, yaw, w, h, mat="window_warm", frame_mat=None, depth=0.08):
    """Pointed arch window; pos = bottom centre on the wall face."""
    poly = [(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.68), (w * 0.28, h * 0.9), (0, h),
            (-w * 0.28, h * 0.9), (-w / 2, h * 0.68)]
    nk.extrude(poly, depth, pos, mat, yaw=yaw, rot=(PI / 2, 0, 0))
    if frame_mat:
        t = max(0.09, w * 0.13)
        out = [(-w / 2 - t, -t), (w / 2 + t, -t), (w / 2 + t, h * 0.7), (w * 0.3 + t * .7, h * 0.9 + t),
               (0, h + t * 1.6), (-w * 0.3 - t * .7, h * 0.9 + t), (-w / 2 - t, h * 0.7)]
        nk.extrude(out, depth * 0.5, pos, frame_mat, yaw=yaw, rot=(PI / 2, 0, 0))


def balustrade(a, b, h=1.0, step=0.9, rail="gold", post="marble", beads=0.0):
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    n = max(1, int(L / step))
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        if i % 6 == 0 or i == n:
            nk.box((0.34, 0.34, h + 0.18), p, post)
            nk.sphere(0.14, p + Vector((0, 0, h + 0.3)), "gold", seg=6, rings=4)
        else:
            nk.cyl(0.07, h, p, post, seg=5, caps=False)
    up = Vector((0, 0, h))
    nk.tube([a + up, b + up], 0.09, rail, sides=5)
    if beads:
        bulbs([a + up * 1.12, b + up * 1.12], beads, 0.06)


def garland(a, b, sag=0.8, spacing=0.55, r=0.07, mat="bulb"):
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, i / 10) - Vector((0, 0, sag * 4 * (i / 10) * (1 - i / 10))) for i in range(11)]
    nk.tube(pts, 0.02, "iron", sides=3)
    bulbs(pts, spacing, r, mat)


def drape_banner(pos, yaw, w, h, cloth="velvet_purple"):
    """Pointed hanging banner with a gold crescent and star; pos = top centre, facing yaw."""
    poly = [(-w / 2, -h * 0.82), (0, -h), (w / 2, -h * 0.82), (w / 2, 0), (-w / 2, 0)]
    nk.extrude(poly, 0.06, pos, cloth, yaw=yaw, rot=(PI / 2, 0, 0))
    F = frame(pos, yaw)
    nk.tube([F(-w / 2 - 0.15, -0.07, 0), F(w / 2 + 0.15, -0.07, 0)], 0.07, "gold", sides=5)
    nk.tube([F(-w * .42, -0.08, -0.1), F(-w * .42, -0.08, -h * .8), F(0, -0.08, -h * .94),
             F(w * .42, -0.08, -h * .8), F(w * .42, -0.08, -0.1)], 0.035, "gold", sides=4)
    nk.torus(w * 0.22, w * 0.05, F(0, -0.09, -h * 0.34), "gold", seg=14, sides=4,
             rot=(PI / 2, -2.2, 0), yaw=yaw, arc=4.4)
    star(F(0, -0.09, -h * 0.58), yaw, w * 0.16, "gold")
    for s in (-1, 1):
        nk.sphere(0.1, F(s * (w / 2 + 0.15), -0.07, 0), "gold", seg=6, rings=4)


def star(pos, yaw, r, mat, depth=0.08, points=4):
    poly = []
    for i in range(points * 2):
        a = PI / 2 + i * PI / points
        rr = r if i % 2 == 0 else r * 0.32
        poly.append((rr * math.cos(a), rr * math.sin(a)))
    nk.extrude(poly, depth, pos, mat, yaw=yaw, rot=(PI / 2, 0, 0))


def bloom_clump(pos, r, mat="blossom_pink", n=6, spread=1.0):
    p = Vector(pos)
    for _ in range(n):
        o = Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-0.5, 0.5))) * spread
        nk.sphere(r * R.uniform(0.6, 1.1), p + o, mat, seg=6, rings=4, smooth=False)


FONT = None
for _f in ("/System/Library/Fonts/Supplemental/Baskerville.ttc",
           "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
           "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"):
    if os.path.exists(_f):
        FONT = bpy.data.fonts.load(_f)
        break


def text3d(body, pos, yaw, size, mat, depth=0.12, max_w=None, offset=0.0):
    """Real extruded lettering baked into the zone mesh (the crest reads without the web signs)."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    if FONT:
        cu.font = FONT
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.size = size
    cu.extrude = depth / 2
    cu.offset = offset
    cu.resolution_u = 3
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    xs = [v.co.x for v in me.vertices]
    k = min(1.0, max_w / (max(xs) - min(xs))) if max_w else 1.0
    M = (Matrix.Translation(Vector(pos)) @ Matrix.Rotation(yaw, 4, "Z")
         @ Matrix.Rotation(PI / 2, 4, "X") @ Matrix.Diagonal((k, k, 1, 1)))
    nk.add([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons], mat)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.curves.remove(cu)


# ================================================================ GROUND
def ground():
    xs = [-460 + 46 * i for i in range(21)]
    for i in range(20):
        for j in range(20):
            x0, x1, y0, y1 = xs[i], xs[i + 1], xs[j], xs[j + 1]
            nk.quad((x0, y0, -0.02), (x1, y0, -0.02), (x1, y1, -0.02), (x0, y1, -0.02), "grass")


def rect(x0, x1, y0, y1, z, mat):
    nk.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat)


# ================================================================ PAVING
def paving():
    # forecourt between the outer wall and the entrance plaza
    rect(-18, 18, -164, -134, 0.012, "cobble")
    # entrance plaza
    nk.disc(25, (0, -115, 0.02), "plaza_stone", seg=96)
    for r0, r1, m in ((24.2, 25.0, "marble_dark"), (23.8, 24.2, "gold"), (13.0, 13.35, "gold"),
                      (13.35, 14.2, "marble_dark")):
        nk.disc(r1, (0, -115, 0.027), m, seg=96, inner=r0)
    compass(0, -115, 8.5, 0.03)
    # promenade
    rect(-6, 6, -91, -21, 0.034, "plaza_stone")
    for s in (-1, 1):
        rect(*sorted((s * 6, s * 5.2)), -91, -21, 0.038, "marble_dark")
        rect(*sorted((s * 5.2, s * 5.0)), -91, -21, 0.039, "gold")
    for y in range(-85, -24, 8):
        if -67 < y < -53:
            continue
        diamond(0, y, 1.5, 0.043)
    for s in (-1, 1):  # pavement under the townhouse terraces
        rect(*sorted((s * 6, s * 14.2)), -87.5, -68.5, 0.025, "cobble")
        rect(*sorted((s * 13.1, s * 13.4)), -87.5, -68.5, 0.029, "gold")
    # spokes N / E / W
    rect(-4, 4, 21, 66, 0.033, "plaza_stone")
    for s in (-1, 1):
        rect(*sorted((s * 21, s * 68)), -4, 4, 0.033, "plaza_stone")
        for t in (-1, 1):
            rect(*sorted((s * 21, s * 56)), *sorted((t * 3.5, t * 3.75)), 0.038, "gold")
            rect(*sorted((t * 3.5, t * 3.75)), 21, 56, 0.038, "gold") if s > 0 else None
    # diagonal garden walks
    for a in (PI / 4, 3 * PI / 4, 5 * PI / 4, 7 * PI / 4):
        c, s = math.cos(a), math.sin(a)
        nk.road([(21 * c, 21 * s), (56.5 * c, 56.5 * s)], 3.2, "cobble", z=0.026)
        nk.disc(6.5, (38 * c, 38 * s, 0.031), "plaza_stone", seg=40)
        nk.disc(6.5, (38 * c, 38 * s, 0.036), "marble_dark", seg=40, inner=5.9)
    # ring road
    nk.disc(64, (0, 0, 0.041), "cobble", seg=160, inner=56)
    for r0 in (56.0, 63.5):
        nk.disc(r0 + 0.5, (0, 0, 0.044), "marble_dark", seg=160, inner=r0)
    for r0 in (56.55, 63.3):
        nk.disc(r0 + 0.15, (0, 0, 0.046), "gold", seg=160, inner=r0)
    # hub plaza
    nk.disc(22, (0, 0, 0.048), "plaza_stone", seg=128)
    for r0, r1, m in ((21.0, 22.0, "marble_dark"), (20.7, 21.0, "gold"), (15.2, 15.5, "gold"),
                      (9.6, 11.0, "marble_dark"), (9.3, 9.6, "gold")):
        nk.disc(r1, (0, 0, 0.052), m, seg=128, inner=r0)
    for k in range(16):
        a = k / 16 * TAU
        L = 20.5 if k % 2 == 0 else 17.5
        c, s = math.cos(a), math.sin(a)
        w = 0.6 if k % 2 == 0 else 0.35
        nk.add([(11.1 * c - s * w, 11.1 * s + c * w, 0.056), (11.1 * c + s * w, 11.1 * s - c * w, 0.056),
                (L * c, L * s, 0.056)], [[0, 1, 2]], "marble" if k % 2 == 0 else "marble_dark")


def diamond(x, y, r, z):
    nk.add([(x, y - r, z), (x + r, y, z), (x, y + r, z), (x - r, y, z)], [[0, 1, 2, 3]], "marble_dark")
    r *= 0.55
    nk.add([(x, y - r, z + .002), (x + r, y, z + .002), (x, y + r, z + .002), (x - r, y, z + .002)],
           [[0, 1, 2, 3]], "gold")


def compass(x, y, r, z):
    nk.disc(r, (x, y, z), "marble_dark", seg=64)
    nk.disc(r * 0.97, (x, y, z + 0.002), "gold", seg=64, inner=r * 0.92)
    for k in range(8):
        a = k / 8 * TAU
        L = r * (0.9 if k % 2 == 0 else 0.6)
        c, s = math.cos(a), math.sin(a)
        w = r * 0.1
        tip = (x + L * c, y + L * s, z + 0.005)
        nk.add([(x, y, z + 0.005), (x + c * w - s * w, y + s * w + c * w, z + 0.005), tip],
               [[0, 2, 1]], "gold")
        nk.add([(x, y, z + 0.005), tip, (x + c * w + s * w, y + s * w - c * w, z + 0.005)],
               [[0, 2, 1]], "marble")


# ================================================================ FOUNTAIN & STATUE
def fountain():
    nk.lathe([(7.55, 0.0), (7.55, 0.18), (7.15, 0.2), (7.05, 0.72), (7.35, 0.82), (7.35, 1.0),
              (6.75, 1.02), (6.55, 0.9), (6.5, 0.1)], (0, 0, 0), "marble", seg=64)
    nk.torus(7.37, 0.07, (0, 0, 0.9), "gold", seg=96, sides=6)
    nk.torus(7.12, 0.05, (0, 0, 0.3), "neon_violet", seg=96, sides=4)
    nk.disc(6.55, (0, 0, 0.7), "water", seg=64)
    for k in range(16):
        a = k / 16 * TAU
        x, y = 7.06 * math.cos(a), 7.06 * math.sin(a)
        nk.box((0.5, 0.35, 0.85), (x, y, 0.1), "marble", yaw=a + PI / 2)
        nk.sphere(0.17, (x, y, 1.14), "gold", seg=8, rings=6)
        # arcing jets into the basin
        c, s = math.cos(a + PI / 16), math.sin(a + PI / 16)
        pts = []
        for i in range(9):
            t = i / 8
            rr = 6.5 - 2.4 * t
            pts.append((rr * c, rr * s, 0.75 + 2.2 * t * (1 - t) * 1.6))
        nk.tube(pts, 0.045, "waterfall", sides=4)
    # tier 1
    nk.lathe([(2.8, 0.6), (2.6, 0.9), (1.55, 1.2), (1.25, 1.9), (1.5, 2.2), (2.4, 2.4), (3.65, 2.85),
              (3.8, 3.05), (3.55, 3.1), (3.3, 2.95)], (0, 0, 0), "marble", seg=48)
    nk.torus(3.78, 0.09, (0, 0, 3.04), "gold", seg=64, sides=6)
    nk.disc(3.4, (0, 0, 2.99), "water", seg=48)
    streams(3.8, 3.02, 4.2, 0.72, 44, 0.04)
    for k in range(8):
        a = k / 8 * TAU + PI / 8
        c, s = math.cos(a), math.sin(a)
        nk.sphere(0.3, (1.55 * c, 1.55 * s, 1.55), "gold", seg=8, rings=6, scale=(1, 1, 1.9))
        nk.sphere(0.11, (3.5 * c, 3.5 * s, 2.72), "bulb", seg=6, rings=4)
    # tier 2
    nk.lathe([(1.1, 3.0), (0.65, 3.4), (0.55, 4.1), (0.85, 4.35), (1.95, 4.75), (2.05, 4.92),
              (1.85, 4.96), (1.7, 4.85)], (0, 0, 0), "marble", seg=36)
    nk.torus(2.04, 0.07, (0, 0, 4.91), "gold", seg=48, sides=6)
    nk.disc(1.75, (0, 0, 4.88), "water", seg=36)
    streams(2.07, 4.9, 2.45, 3.02, 28, 0.035)
    # pedestal for the Promise
    nk.lathe([(0.8, 4.85), (0.45, 5.2), (0.38, 5.75), (0.72, 5.95), (0.78, 6.12), (0.4, 6.2)],
             (0, 0, 0), "gold", seg=24)
    for k in range(12):
        a = k / 12 * TAU
        c, s = math.cos(a), math.sin(a)
        pts = [(c * (0.6 + 1.9 * t), s * (0.6 + 1.9 * t), 6.0 + 1.3 * t - 3.0 * t * t) for t in
               (i / 8 for i in range(9))]
        nk.tube(pts, 0.035, "waterfall", sides=4)
    statue(6.15)
    nk.collider_circle(0, 0, 7.55)
    nk.emitter("fountain", (0, 0, 7.0), radius=3.5)
    nk.emitter("mist", (0, 0, 1.0), radius=6.5)
    nk.emitter("sparkle", (0, 0, 10.0), radius=2.0)


def streams(r0, z0, r1, z1, n, rad):
    for k in range(n):
        a = k / n * TAU + R.uniform(-0.03, 0.03)
        c, s = math.cos(a), math.sin(a)
        nk.tube([(c * (r0 + (r1 - r0) * t), s * (r0 + (r1 - r0) * t), z0 + (z1 - z0) * t * t)
                 for t in (0, 0.3, 0.55, 0.8, 1.0)], rad * R.uniform(0.7, 1.4), "waterfall", sides=3)


def statue(z):
    """The Promise: golden winged figure facing the entrance (south)."""
    g = PROMISE
    nk.lathe([(0.78, 0.0), (0.62, 0.25), (0.42, 0.9), (0.33, 1.4), (0.2, 1.8), (0.27, 2.08),
              (0.33, 2.28), (0.2, 2.5), (0.09, 2.58), (0.08, 2.72)], (0, 0, z), g, seg=20)
    for k in range(9):  # drapery folds
        a = -PI / 2 + (k - 4) * 0.42
        nk.tube([(0.2 * math.cos(a), 0.2 * math.sin(a), z + 1.75), (0.5 * math.cos(a), 0.5 * math.sin(a), z + 0.8),
                 (0.86 * math.cos(a + .25), 0.86 * math.sin(a + .25), z + 0.05)], 0.055, g, sides=5)
    nk.sphere(0.24, (0, -0.03, z + 2.9), g, seg=14, rings=10)
    nk.sphere(0.25, (0, 0.1, z + 2.93), g, seg=12, rings=8)
    nk.sphere(0.14, (0, 0.28, z + 3.02), g, seg=8, rings=6)
    nk.torus(0.4, 0.03, (0, 0.12, z + 3.02), "neon_gold", seg=24, sides=5, rot=(PI / 2, 0, 0))
    # raised arm with the star, other arm offered
    nk.tube([(0.26, 0, z + 2.3), (0.6, -0.1, z + 2.75), (0.72, -0.2, z + 3.45)], 0.085, g, sides=6)
    star((0.73, -0.18, z + 3.85), 0, 0.5, "neon_gold", 0.1)
    star((0.73, -0.2, z + 3.85), 0, 0.3, "bulb", 0.14)
    nk.tube([(-0.26, 0, z + 2.3), (-0.6, -0.3, z + 2.0), (-0.85, -0.7, z + 2.12)], 0.085, g, sides=6)
    nk.sphere(0.12, (-0.88, -0.74, z + 2.14), g, seg=8, rings=6)
    # wings
    root_z = z + 2.15
    for s in (-1, 1):
        bone = [(s * 0.18, 0.22, root_z), (s * 0.85, 0.34, root_z + 0.95), (s * 1.55, 0.4, root_z + 1.45),
                (s * 2.1, 0.45, root_z + 1.35)]
        nk.tube(bone, 0.09, g, sides=6)
        for row, (cnt, ln, wd, off) in enumerate(((12, 2.05, 0.3, 0.0), (9, 1.2, 0.27, -0.07))):
            for i in range(cnt):
                t = i / (cnt - 1)
                k = min(2, int(t * 3))
                u = t * 3 - k
                p = Vector(bone[k]).lerp(Vector(bone[k + 1]), u)
                ang = math.radians(-100 + 118 * t ** 1.4)  # hanging inboard, flaring at the tip
                if s < 0:
                    ang = PI - ang
                L = ln * (0.55 + 0.55 * math.sin(PI * (0.2 + 0.65 * t)))
                poly = [(0, -wd / 2), (L * 0.72, -wd * 0.55), (L, 0), (L * 0.72, wd * 0.35), (0, wd / 2)]
                nk.extrude(poly, 0.05, p + Vector((0, off + 0.01 * i, 0)), g, rot=(PI / 2, -ang, 0))


# ================================================================ SIGNPOST, LECTERN, WISH
def signpost(x, y):
    nk.lathe([(0.75, 0), (0.7, 0.25), (0.4, 0.4), (0.28, 0.85), (0.2, 1.0)], (x, y, 0), "gold", seg=16)
    nk.cyl(0.14, 4.6, (x, y, 0.9), "iron", seg=10)
    for z in (1.5, 5.2):
        nk.torus(0.17, 0.06, (x, y, z), "gold", seg=14, sides=6)
    lantern((x, y, 5.5), 1.4)
    rows = [("The Gilded Court  ↑", "velvet_red"), ("←  Hexwood Carnival", "velvet_purple"),
            ("Velvet Circuit  →", "velvet_pink"), ("Siren's Lagoon  ↗", "cloth_teal"),
            ("↖  The Velvet Revue", "velvet_purple")]
    for i, (txt, m) in enumerate(rows):
        z = 4.7 - i * 0.62
        nk.box((3.5, 0.12, 0.54), (x, y - 0.16, z - 0.27), "gold", bevel=0.04)
        nk.box((3.36, 0.06, 0.42), (x, y - 0.22, z - 0.21), "black")
        nk.sign(txt, (x, y - 0.27, z), 0, 3.3, 0.5, style="gold")
        for s in (-1, 1):
            nk.sphere(0.09, (x + s * 1.82, y - 0.16, z), "gold", seg=6, rings=4)
    for s in (-1, 1):  # scroll brackets
        nk.torus(0.4, 0.04, (x + s * 0.5, y, 5.15), "gold", seg=16, sides=5, rot=(PI / 2, 0, 0))
    nk.box((2.5, 0.08, 0.42), (x, y - 0.24, 1.24), "velvet_purple")
    nk.box((2.6, 0.05, 0.5), (x, y - 0.19, 1.2), "gold")
    nk.sign("SIX BANNERS. A YES DOES NOT CARRY.", (x, y - 0.3, 1.45), 0, 2.4, 0.34, style="banner")
    nk.collider_circle(x, y, 0.75)


def lectern(x, y, yaw):
    F = frame((x, y, 0), yaw)
    nk.cyl(0.42, 0.14, (x, y, 0), "marble_dark", seg=16)
    nk.lathe([(0.26, 0.14), (0.1, 0.35), (0.09, 0.85), (0.2, 1.0)], (x, y, 0), "gold", seg=14)
    nk.box((0.72, 0.52, 0.07), F(0, 0, 1.02), "gold", yaw=yaw, rot=(0.36, 0, 0))
    nk.box((0.56, 0.38, 0.05), F(0, -0.01, 1.09), "velvet_purple", yaw=yaw, rot=(0.36, 0, 0))
    star(F(0, -0.02, 1.62), yaw, 0.2, "neon_gold")
    nk.torus(0.26, 0.025, F(0, 0, 1.62), "gold", seg=20, sides=5, rot=(PI / 2, 0, 0), yaw=yaw)
    nk.collider_circle(x, y, 0.45)
    nk.mark("STAMP", "hub", (x, y, 0), yaw)
    nk.box((1.28, 0.06, 0.28), F(0, -0.41, 0.41), "velvet_purple", yaw=yaw)
    nk.sign("PASSPORTS STAMP THE GOSSIP TOO", F(0, -0.45, 0.55), yaw, 1.2, 0.22, style="gold")


def wish_spot():
    x, y = 3.7, -8.5
    yaw = yaw_to((0, 0), (x, y))
    F = frame((x, y, 0), yaw)
    nk.lathe([(0.34, 0), (0.12, 0.2), (0.1, 0.75), (0.42, 0.98), (0.46, 1.08), (0.38, 1.08), (0.3, 1.0)],
             (x, y, 0), "gold", seg=18)
    nk.disc(0.34, (x, y, 1.03), "water", seg=16)
    for _ in range(10):
        nk.cyl(0.05, 0.015, (x + R.uniform(-.2, .2), y + R.uniform(-.2, .2), 1.035), "neon_gold", seg=6)
    nk.box((1.58, 0.06, 0.3), F(0, -0.46, 0.4), "velvet_purple", yaw=yaw)
    nk.sign("LEAN IN. THIS PROMISE EAVESDROPS.", F(0, -0.5, 0.55), yaw, 1.5, 0.25, style="gold")
    nk.collider_circle(x, y, 0.45)
    p = F(0, -1.0, 0)
    nk.mark("GAME", "wish", p, yaw)
    nk.emitter("sparkle", (x, y, 1.3), radius=0.5)


# ================================================================ GATE & CRESTS
def crest(cx, cy, cz, yaw, s, titled=True):
    """Ornate NOCTURNE shield, facing yaw; s scales (s=1 is 12 m wide)."""
    F = frame((cx, cy, cz), yaw)

    def P(poly, depth, mat, yoff):
        nk.extrude([(x * s, z * s) for x, z in poly], depth * s, F(0, yoff * s, 0), mat, yaw=yaw,
                   rot=(PI / 2, 0, 0))

    outline = [(-6.0, -0.6), (-5.3, -1.7), (-3.2, -1.9), (-1.6, -2.4), (0, -3.0), (1.6, -2.4), (3.2, -1.9),
               (5.3, -1.7), (6.0, -0.6), (5.4, 0.2), (6.1, 1.2), (4.6, 1.9), (2.8, 2.0), (1.8, 2.9),
               (0, 3.4), (-1.8, 2.9), (-2.8, 2.0), (-4.6, 1.9), (-6.1, 1.2), (-5.4, 0.2)]
    P(outline, 0.3, "gold", 0.0)
    P([(x * 0.93, z * 0.9) for x, z in outline], 0.1, "velvet_purple", -0.3)
    ring = [F(x * s * 0.87, -0.43 * s, z * s * 0.83) for x, z in outline]
    nk.tube(ring, 0.06 * s, "gold", sides=5, closed=True)
    bulbs([F(x * s * 1.0, -0.34 * s, z * s * 1.0) for x, z in outline + outline[:1]], 0.55 * s, 0.1 * s)
    # lettering
    text3d("NOCTURNE", F(0, -0.52 * s, -0.12 * s), yaw, 2.35 * s, "neon_gold", 0.22 * s, max_w=9.6 * s,
           offset=0.018 * s)
    if titled:
        text3d("The City of Enchantment", F(0, -0.46 * s, -1.55 * s), yaw, 0.82 * s, "bulb", 0.1 * s,
               max_w=7.2 * s, offset=0.006 * s)
    # crescent moon cradling a little castle
    moon = []
    for i in range(17):
        a = math.radians(35 + 290 * i / 16)
        moon.append((1.35 * math.cos(a), 1.35 * math.sin(a)))
    for i in range(16, -1, -1):
        a = math.radians(35 + 290 * i / 16)
        k = math.sin(PI * i / 16)
        moon.append((1.35 * math.cos(a) * (1 - 0.34 * k) + 0.18 * k, 1.35 * math.sin(a) * (1 - 0.3 * k)))
    nk.extrude([((x - 1.35) * s, (z + 1.75) * s) for x, z in moon[:17] + moon[17:]], 0.12 * s,
               F(0, -0.45 * s, 0), "neon_gold", yaw=yaw, rot=(PI / 2, 0, 0))
    for tx, h, w in ((0.15, 1.15, 0.24), (0.55, 1.55, 0.28), (1.0, 2.05, 0.34), (1.45, 1.5, 0.28),
                     (1.85, 1.1, 0.24)):
        P([(tx - w / 2, 1.05), (tx + w / 2, 1.05), (tx + w / 2, 1.05 + h * 0.55), (tx - w / 2, 1.05 + h * 0.55)],
          0.1, "window_violet", -0.42)
        P([(tx - w * .8, 1.05 + h * 0.55), (tx + w * .8, 1.05 + h * 0.55), (tx, 1.05 + h)], 0.12,
          "neon_violet", -0.43)
    star(F(0, -0.1 * s, 4.35 * s), yaw, 0.8 * s, "neon_gold", 0.14 * s)
    for sx in (-1, 1):
        star(F(sx * 3.7 * s, -0.46 * s, 1.15 * s), yaw, 0.42 * s, "gold", 0.1 * s)
        for rr, px, pz in ((1.0, 6.35, 0.4), (0.6, 5.9, 2.1), (0.7, 5.0, -2.2)):
            nk.torus(rr * s, 0.1 * s, F(sx * px * s, 0, pz * s), "gold", seg=18, sides=5,
                     rot=(PI / 2, 0, 0), yaw=yaw, arc=TAU * 0.78)


def pillar(x, y, h, w):
    nk.box((w + 0.7, w + 0.7, 0.9), (x, y, 0), "marble_dark", bevel=0.12)
    nk.box((w, w, h - 0.9), (x, y, 0.9), "marble", bevel=0.14)
    for z in (1.0, h * 0.62, h - 0.2):
        nk.box((w + 0.3, w + 0.3, 0.28), (x, y, z), "gold", bevel=0.06)
    for yaw, dx, dy in ((0, 0, -1), (PI, 0, 1), (PI / 2, 1, 0), (-PI / 2, -1, 0)):
        window((x + dx * (w / 2 + 0.01), y + dy * (w / 2 + 0.01), h * 0.2), yaw, w * 0.36, h * 0.3,
               "window_warm", "gold", 0.1)
    nk.box((w + 0.55, w + 0.55, 0.35), (x, y, h + 0.08), "marble", bevel=0.1)
    lantern((x, y, h + 0.43), w * 1.5)


def gate():
    y = -150.0
    for s in (-1, 1):
        pillar(s * 9.2, y, 10.0, 2.6)
        nk.collider_box(s * 9.2, y, 3.3, 3.3)
        pillar(s * 15.0, y, 6.2, 1.6)
        nk.collider_box(s * 15.0, y, 2.3, 2.3)
        # side wings of wrought iron
        nk.arch(3.0, 3.4, 0.2, 0.3, (s * 12.0, y, 0), "gold", seg=10, pillars=False)
        garland((s * 10.4, y - 0.3, 6.5), (s * 14.4, y - 0.3, 5.4), 0.7, 0.4)
        garland((s * 10.4, y + 0.3, 6.5), (s * 14.4, y + 0.3, 5.4), 0.7, 0.4)
        for px in (-1.0, 0.0, 1.0):
            nk.tube([(s * 12.0 + px * 0.7, y, 4.9 - abs(px) * 0.4), (s * 12.0 + px * 0.7, y, 6.0)], 0.05, "iron", sides=4)
        for fy in (-1, 1):
            drape_banner((s * 9.2, y + fy * 1.75, 9.0), 0 if fy < 0 else PI, 1.5, 4.6)
        # curved fence running out to the plaza houses
        for k in range(14):
            fx = s * (16.2 + k * 0.7)
            nk.cyl(0.05, 2.6, (fx, y, 0), "iron", seg=4, caps=False)
            nk.cyl(0.09, 0.28, (fx, y, 2.6), "gold", seg=4, r2=0.0, caps=False)
        nk.tube([(s * 15.8, y, 2.3), (s * 26, y, 2.3)], 0.06, "gold", sides=4)
        nk.collider_box(s * 21, y, 10.4, 0.4)
        bloom_clump((s * 9.2, y - 1.2, 10.4), 0.55, "wisteria", 8, 1.2)
        bloom_clump((s * 9.2, y + 1.2, 10.4), 0.55, "blossom_pink", 8, 1.2)
    # the sweeping arch
    for dy in (-0.45, 0.45):
        for R0, R1, z0, rad, m in ((9.2, 4.6, 10.2, 0.2, "gold"), (8.1, 3.6, 9.2, 0.12, "iron")):
            nk.tube([(R0 * math.cos(PI * i / 28), y + dy, z0 + R1 * math.sin(PI * i / 28)) for i in range(29)],
                    rad, m, sides=6)
        for i in range(2, 27, 2):
            a = PI * i / 28
            nk.tube([(9.2 * math.cos(a), y + dy, 10.2 + 4.6 * math.sin(a)),
                     (8.1 * math.cos(a), y + dy, 9.2 + 3.6 * math.sin(a))], 0.06, "gold", sides=4)
            nk.torus(0.36, 0.045, (8.65 * math.cos(a + PI / 28), y + dy, 9.7 + 4.1 * math.sin(a + PI / 28)),
                     "gold", seg=10, sides=4, rot=(PI / 2, 0, 0))
        bulbs([(7.9 * math.cos(PI * i / 28), y + dy, 9.05 + 3.45 * math.sin(PI * i / 28)) for i in range(29)],
                 0.55, 0.09)
    crest(0, y - 0.42, 15.6, 0, 1.0)
    crest(0, y + 0.42, 15.6, PI, 1.0)
    nk.sign("ADULTS ONLY: TWENTY-ONE, AND WORKING IT.", (0, y - 0.8, 10.9), 0, 8.5, 0.8, style="marquee")
    nk.sign("COURT AHEAD. THE LANTERNS DRESSED.", (0, y + 0.8, 10.9), PI, 7.0, 0.8, style="marquee")
    nk.box((8.8, 0.3, 0.95), (0, y - 0.55, 10.42), "marble_dark", bevel=0.1)
    nk.box((8.8, 0.3, 0.95), (0, y + 0.55, 10.42), "marble_dark", bevel=0.1)
    nk.light((0, y + 4, 11), "#ffc477", 1.4, 22)
    nk.emitter("sparkle", (0, y, 17), radius=7)
    # velvet ropes funnelling arrivals
    for s in (-1, 1):
        pts = [(s * 5.2, -148.0 + k * 2.2) for k in range(3)]
        for px, py in pts:
            put("rope_post", px, py)
        for a, b in zip(pts, pts[1:]):
            nk.tube([(a[0], a[1], 0.92), (a[0], (a[1] + b[1]) / 2, 0.7), (b[0], b[1], 0.92)], 0.045,
                    "velvet_red", sides=5)
        nk.collider_box(s * 5.2, -145.8, 0.2, 4.4)


# ================================================================ PERIMETER WALL
def wall_run(a, b, banners=True):
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    yaw = math.atan2(by - ay, bx - ax)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    nk.box((L, 1.0, 4.4), (mx, my, 0), "stone_gothic", yaw=yaw)
    nk.box((L, 1.35, 0.6), (mx, my, 0), "rock", yaw=yaw)
    nk.box((L, 1.3, 0.3), (mx, my, 4.4), "marble", yaw=yaw)
    nk.collider_box(mx, my, L, 1.3, yaw)
    n = max(1, round(L / 12))
    dx, dy = (bx - ax) / L, (by - ay) / L
    # inward normal (toward the park centre)
    nx, ny = -dy, dx
    if nx * -mx + ny * -my < 0:
        nx, ny = -nx, -ny
    iyaw = math.atan2(nx, -ny)
    for i in range(n + 1):
        px, py = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
        nk.box((1.6, 1.6, 5.6), (px, py, 0), "stone_gothic", yaw=yaw, bevel=0.12)
        nk.box((1.9, 1.9, 0.28), (px, py, 5.6), "gold", yaw=yaw)
        lantern((px, py, 5.88), 1.2)
        if banners and i % 2 == 1:
            drape_banner((px + nx * 0.9, py + ny * 0.9, 5.2), iyaw, 1.2, 3.4)
        if i < n:
            qx, qy = px + (bx - ax) / n / 2, py + (by - ay) / n / 2
            window((qx + nx * 0.5, qy + ny * 0.5, 1.0), iyaw, 1.5, 2.6,
                   "window_violet" if i % 2 else "window_warm", "marble", 0.08)
    k = int(L / 1.5)
    for i in range(k):
        t = (i + 0.5) / k
        nk.cyl(0.07, 0.8, (ax + (bx - ax) * t, ay + (by - ay) * t, 4.7), "iron", seg=4, r2=0.0, caps=False)
    nk.tube([(ax, ay, 5.05), (bx, by, 5.05)], 0.05, "gold", sides=3)


def walls():
    wall_run((-168, -165), (-7.2, -165))
    wall_run((7.2, -165), (168, -165))
    wall_run((168, -165), (168, 118))
    wall_run((-168, 118), (-168, -165))
    wall_run((-168, 118), (-57, 118))
    wall_run((57, 118), (168, 118))
    # corner turrets
    for x, y in ((-168, -165), (168, -165), (168, 118), (-168, 118)):
        turret(x, y, 0, 3.2, 10, 8, flag=True)
        nk.collider_circle(x, y, 3.4)
    # outer gatehouse: the LanternTown NOCTURNE arch with its doors shut
    nk.building("gate_arch_grand", (0, -165, 0), PI)
    nk.collider_box(0, -165, LT["gate_arch_grand"]["width"], LT["gate_arch_grand"]["depth"], PI)
    for s in (-1, 1):
        nk.box((2.3, 0.3, 5.1), (s * 1.16, -165, 0), "wood_dark")
        for z in (0.8, 2.4):
            nk.box((2.2, 0.42, 0.18), (s * 1.16, -165, z), "gold")
        nk.torus(0.24, 0.05, (s * 0.42, -164.74, 1.7), "gold", seg=14, sides=6, rot=(PI / 2, 0, 0))
    nk.box((4.2, 0.08, 0.6), (0, -164.8, 3.3), "velvet_purple")
    nk.sign("A U-TURN HERE STILL PHOTOGRAPHS WELL.", (0, -164.72, 3.6), PI, 4.1, 0.55, style="gold")
    for s in (-1, 1):
        lt("kiosk_bell", s * 15.5, -157, -s * PI / 2)
    nk.billboard("key_art", (-22, -164.2, 4.2), PI, 9, 5)


def turret(x, y, z, r, h, roof_h, flag=False, mat="stone_gothic"):
    nk.cyl(r * 1.15, 1.0, (x, y, z), "rock", seg=12)
    nk.cyl(r, h, (x, y, z + 1.0), mat, seg=12, caps=False)
    nk.cyl(r * 1.22, 0.5, (x, y, z + 1.0 + h), "marble", seg=12)
    nk.torus(r * 1.22, 0.1, (x, y, z + 1.0 + h), "gold", seg=24, sides=4)
    spire(x, y, z + 1.5 + h, r * 1.2, roof_h, ROOF, seg=12, flag=flag)
    for k in range(6):
        a = k / 6 * TAU + 0.3
        window((x + r * 0.97 * math.cos(a), y + r * 0.97 * math.sin(a), z + h * 0.62), a + PI / 2,
               r * 0.3, r * 0.75, "window_warm")


def spire(x, y, z, r, h, mat, seg=14, flag=False, flag_mat="velvet_red"):
    nk.lathe([(r * 1.1, 0), (r * 0.78, h * 0.14), (r * 0.46, h * 0.4), (r * 0.2, h * 0.7), (0.04, h)],
             (x, y, z), mat, seg=seg, smooth=seg > 8)
    nk.cyl(0.05 + r * 0.025, h * 0.16, (x, y, z + h * 0.96), "gold", seg=5)
    nk.sphere(0.12 + r * 0.07, (x, y, z + h * 1.04), "gold", seg=8, rings=5)
    if flag:
        t = z + h * 1.12
        s = max(1.0, r * 0.7)
        nk.cyl(0.04, s * 0.9, (x, y, t - 0.1), "gold", seg=4)
        nk.add([(x, y, t + s * 0.75), (x + s * 0.9, y, t + s * 0.62), (x + s * 1.8, y, t + s * 0.45),
                (x + s * 0.9, y, t + s * 0.38), (x, y, t + s * 0.3)], [[0, 4, 3, 2, 1]], flag_mat)


# ================================================================ SHOPS, STALLS
def shop(sid, name, sub, model, x, y, yaw, fascia, cloth, wares):
    """fascia = (local x, front y, centre z, width) of the model's own sign board, measured."""
    F = frame((x, y, 0), yaw)
    lt(model, x, y, yaw)
    sx, sy, sz, sw = fascia
    nk.box((sw + 0.16, 0.1, 0.72), F(sx, sy - 0.05, sz - 0.36), "gold", yaw=yaw, bevel=0.03)
    nk.box((sw, 0.06, 0.58), F(sx, sy - 0.11, sz - 0.29), "marble_dark", yaw=yaw)
    nk.sign(name, F(sx, sy - 0.16, sz), yaw, sw - 0.1, 0.56, style="gold", sub=sub)
    bulbs([F(sx - sw / 2, sy - 0.18, sz + 0.4), F(sx + sw / 2, sy - 0.18, sz + 0.4)], 0.32, 0.055)
    # counter on the pavement
    cy = -LT[model]["depth"] / 2 - 0.45
    nk.box((3.0, 0.7, 1.0), F(sx, cy, 0), "wood_dark", yaw=yaw, bevel=0.06)
    nk.box((3.25, 0.9, 0.11), F(sx, cy, 1.0), "gold", yaw=yaw, bevel=0.03)
    for k in range(-1, 2):
        window(F(sx + k * 0.92, cy - 0.36, 0.16), yaw, 0.52, 0.66, cloth, "gold", 0.04)
    for k in (-1.35, 1.35):
        nk.lathe([(0.17, 0), (0.06, 0.13), (0.15, 0.42), (0.1, 0.52)], F(sx + k, cy, 1.11), "gold", seg=10)
        nk.sphere(0.15, F(sx + k, cy, 1.76), "bulb", seg=8, rings=6)
    for k in range(7):
        px = sx - 0.9 + k * 0.3
        if wares == "coins":
            for j in range(1 + (k * 3) % 4):
                nk.cyl(0.1, 0.035, F(px, cy - 0.1, 1.11 + j * 0.04), "neon_violet" if k == 3 else "gold", seg=10)
        elif k % 2:
            nk.cyl(0.05, 0.5, F(px, cy - 0.25, 1.17), "cloth_white", seg=7, rot=(-PI / 2, 0, 0))
        else:
            nk.box((0.22, 0.3, 0.09), F(px, cy - 0.05, 1.11), ("velvet_purple", "velvet_red")[(k // 2) % 2], yaw=yaw)
    cc = F(sx, cy, 0)
    nk.collider_box(cc.x, cc.y, 3.25, 0.9, yaw)
    nk.mark("SHOP", sid, F(sx, cy - 1.1, 0), yaw, name=name)
    nk.light(F(sx, cy - 1.0, 3.0), "#ffc477", 1.1, 12)


def stall(sid, name, x, y, yaw, cloth, goods):
    F = frame((x, y, 0), yaw)
    nk.box((3.4, 1.7, 1.05), (x, y, 0), "wood", yaw=yaw, bevel=0.08)
    nk.box((3.7, 2.0, 0.12), (x, y, 1.05), "gold", yaw=yaw, bevel=0.04)
    for k in range(-2, 3):
        window(F(k * 0.64, -0.87, 0.14), yaw, 0.42, 0.72, cloth, "gold", 0.04)
    for sx in (-1, 1):
        for sy in (-0.8, 0.8):
            nk.cyl(0.07, 2.0, F(sx * 1.65, sy, 1.1), "gold", seg=8)
        nk.torus(0.55, 0.07, F(sx * 1.9, 0.5, 0.55), "iron", seg=18, sides=6, rot=(PI / 2, 0, PI / 2), yaw=yaw)
    # scalloped pyramid canopy
    corners = [(-2.2, -1.35), (2.2, -1.35), (2.2, 1.35), (-2.2, 1.35)]
    apex = F(0, 0, 4.4)
    for e in range(4):
        (ax, ay), (bx, by) = corners[e], corners[(e + 1) % 4]
        n = 6 if e % 2 == 0 else 4
        for i in range(n):
            p0 = F(ax + (bx - ax) * i / n, ay + (by - ay) * i / n, 3.05)
            p1 = F(ax + (bx - ax) * (i + 1) / n, ay + (by - ay) * (i + 1) / n, 3.05)
            m = cloth if i % 2 == 0 else "cloth_white"
            nk.add([p0, p1, apex], [[0, 1, 2]], m)
            nk.add([p0, (p0 + p1) / 2 - Vector((0, 0, 0.34)), p1], [[0, 1, 2]], m)
        bulbs([F(ax, ay, 3.05), F(bx, by, 3.05)], 0.36, 0.06)
    nk.sphere(0.18, F(0, 0, 4.5), "gold", seg=8, rings=6)
    star(F(0, 0, 4.9), yaw, 0.28, "neon_gold")
    # wares
    top = 1.17
    if goods == "cups":
        for k in range(7):
            nk.cyl(0.09, 0.2, F(-1.3 + k * 0.2, -0.55, top), ("velvet_purple", "cloth_white")[k % 2], seg=8, r2=0.12)
        for k in (0.5, 1.15):
            nk.lathe([(0.2, 0), (0.28, 0.25), (0.22, 0.55), (0.06, 0.72)], F(k, 0.15, top), "gold", seg=12)
            nk.emitter("steam", F(k, 0.15, top + 0.9))
    elif goods == "crepe":
        for k in (-0.9, 0.1):
            nk.cyl(0.42, 0.1, F(k, -0.2, top), "iron", seg=16)
            nk.cyl(0.36, 0.03, F(k, -0.2, top + 0.1), "sand", seg=16)
        for k in range(4):
            nk.cyl(0.1, 0.3, F(0.75 + k * 0.22, -0.45, top), "sand", seg=7, r2=0.02)
        nk.emitter("steam", F(-0.4, -0.2, top + 0.4))
    else:
        for i in range(4):
            for j in range(4 - i):
                nk.sphere(0.13, F(-1.2 + j * 0.27 + i * 0.13, -0.45, top + 0.12 + i * 0.22), "neon_gold" if (i + j) % 5 == 0
                          else "candy_red" if (i + j) % 2 else "gold", seg=8, rings=6)
        for k in (0.4, 0.85, 1.3):
            nk.lathe([(0.12, 0), (0.15, 0.1), (0.15, 0.4), (0.05, 0.58), (0.05, 0.72)], F(k, -0.35, top),
                     "glass", seg=10)
    nk.box((2.7, 0.14, 0.55), F(0, -1.42, 2.62), "marble_dark", yaw=yaw, bevel=0.04)
    nk.box((2.8, 0.08, 0.64), F(0, -1.36, 2.575), "gold", yaw=yaw)
    nk.sign(name, F(0, -1.51, 2.9), yaw, 2.6, 0.55, style="wood")
    nk.collider_box(x, y, 3.8, 2.1, yaw)
    nk.mark("STALL", sid, F(0, -2.0, 0), yaw, name=name)


def menu_stand(x, y, yaw):
    F = frame((x, y, 0), yaw)
    for s in (-1, 1):
        nk.cyl(0.08, 2.9, F(s * 1.0, 0.05, 0), "gold", seg=8)
        nk.sphere(0.13, F(s * 1.0, 0.05, 2.98), "gold", seg=8, rings=5)
    nk.box((2.1, 0.1, 1.7), F(0, 0.06, 0.9), "wood_dark", yaw=yaw)
    nk.billboard("menu_board", F(0, -0.02, 1.75), yaw, 1.8, 1.5)
    nk.collider_box(x, y, 2.2, 0.3, yaw)


def poster_column(x, y, art, yaw):
    F = frame((x, y, 0), yaw)
    nk.cyl(0.95, 0.5, (x, y, 0), "marble_dark", seg=16)
    nk.cyl(0.78, 3.6, (x, y, 0.5), "velvet_purple", seg=16)
    nk.cyl(1.0, 0.22, (x, y, 4.1), "gold", seg=16)
    nk.lathe([(0.95, 0), (0.8, 0.4), (0.4, 0.75), (0.08, 0.9), (0.05, 1.3)], (x, y, 4.32), "roof_purple", seg=16)
    nk.sphere(0.14, (x, y, 5.68), "neon_gold", seg=8, rings=5)
    nk.billboard(art, F(0, -0.86, 2.3), yaw, 1.5, 2.6)
    bulbs([(x + 0.98 * math.cos(i / 20 * TAU), y + 0.98 * math.sin(i / 20 * TAU), 4.05) for i in range(21)],
             0.32, 0.06)
    nk.collider_circle(x, y, 0.95)


# ================================================================ ENTRANCE PLAZA & PROMENADE
def entrance_plaza():
    shop("first_glance", "First Glance", "maps, covers, charms. all witnesses.", "shop_keepsakes",
         -25.5, -113, PI / 2, (0.0, -3.5, 3.02, 4.9), "velvet_purple", "maps")
    shop("exchange", "The Exchange of Glances", "glimmers, ribbons, silence in velvet", "shop_corner_curios",
         26.0, -113, -PI / 2, (0.8, -4.7, 2.78, 4.3), "velvet_red", "coins")
    # corner buildings turned toward the signpost
    for names, x, y in ((["hotel_inn"], -20.7, -132.8), (["hotel_inn"], 19.7, -98.2),
                        (["townhouse_cream", "townhouse_mint"], -19.5, -98.4),
                        (["townhouse_blue", "townhouse_rose"], 20.7, -132.8)):
        lt_row(names, x, y, yaw_to((x, y), (0, -115)))
    stall("gate_cup", "Gate Cup", -15.5, -128, yaw_to((-15.5, -128), (0, -122)), "velvet_purple", "cups")
    stall("banner_crepe", "Banner Crêpe", 15.5, -127, yaw_to((15.5, -127), (0, -121)), "velvet_red", "crepe")
    stall("last_sun", "The Last Sun", 14.0, -100, yaw_to((14, -100), (3, -112)), "velvet_pink", "sun")
    signpost(-6.8, -128)
    lectern(6.6, -130.5, yaw_to((6.6, -130.5), (0, -139)))
    menu_stand(18.6, -122, yaw_to((18.6, -122), (4, -119)))
    poster_column(-13.5, -101, "poster_luna", yaw_to((-13.5, -101), (0, -118)))
    # cafe corner
    for tx, ty in ((-16.5, -102), (-19, -106), (-18, -121.5)):
        put("cafe_table", tx, ty)
        for a in (0.3, 2.4, 4.4):
            put("cafe_chair", tx + 0.95 * math.cos(a), ty + 0.95 * math.sin(a), yaw=a - PI / 2, solid=False)
    # lamps, banners, benches round the rim
    for deg in (-62, -40, 40, 62, 118, 140, 232, 250):
        a = math.radians(deg)
        put("lamp", 18.5 * math.cos(a), -115 + 18.5 * math.sin(a))
    for s in (-1, 1):
        put("banner", s * 9.5, -137.5)
        put("banner", s * 11, -96)
        put("lamp_double", s * 7.8, -141.5)
        put("flower_urn", s * 8.5, -92.5)
        put("planter", s * 12.5, -93.5)
        put("bench", s * 18.5, -105, yaw=-s * PI / 2)
        put("bench", s * 12.5, -137, yaw=PI)
        put("tree_blossom", s * 17, -142.5)
        put("tree_wisteria", s * 25, -123, scale=1.15)
        put("tree_blossom", s * 25.5, -105.5)
        put("tree_blossom", s * 33, -118, scale=1.3)
        put("tree_wisteria", s * 33, -101, scale=1.2)
        put("tree_blossom", s * 36, -135, scale=1.2)
        put("tree_wisteria", s * 33, -84, scale=1.3)
        put("flower_urn", s * 5.4, -149)
        put("planter", s * 20.8, -119.5)
    put("balloon_cluster", -12, -134, solid=False)
    for s in (-1, 1):
        garland((s * 21.0, -107, 8.2), (s * 8.9, -89.4, 8.4), 1.4, 0.6)
        garland((s * 20.5, -133, 8.8), (s * 10.6, -149, 9.2), 1.3, 0.6)
        garland((s * 21.0, -119.5, 8.2), (s * 20.5, -133, 8.8), 1.0, 0.6)
        put("tree_blossom", s * 11.8, -90.5, scale=0.95)
        for dx, dy in ((9.3, -90.2), (6.9, -89.9)):
            bloom_clump((s * dx, dy, 0.25), 0.3, "blossom_pink", 7, 0.55)
            bloom_clump((s * dx, dy, 0.1), 0.3, "leaf", 5, 0.6)
    nk.light((0, -118, 6), "#ffb86a", 1.0, 20)
    nk.emitter("fireflies", (0, -115, 3), radius=20)


def crest_arch():
    """Second arch where the promenade begins: it frames the fountain and castle from the spawn."""
    y = -88.5
    for s in (-1, 1):
        pillar(s * 8.0, y, 8.8, 1.7)
        nk.collider_box(s * 8.0, y, 2.4, 2.4)
        drape_banner((s * 8.0, y - 1.15, 7.9), 0, 1.35, 4.2)
        drape_banner((s * 8.0, y + 1.15, 7.9), PI, 1.35, 4.2)
        bloom_clump((s * 7.0, y, 9.4), 0.5, "wisteria", 10, 1.1)
        for k in range(10):  # wisteria tresses
            px = s * (6.9 - k * 0.42)
            top = 9.2 + 5.2 * math.sin(math.acos(max(-1, min(1, px / 7.4))))
            for j in range(R.randint(2, 4 + (k < 4) * 3)):
                nk.sphere(0.26 - j * 0.024, (px + R.uniform(-.1, .1), y + R.uniform(-.2, .2), top - 0.5 - j * 0.36),
                          "wisteria" if (k + j) % 4 else "blossom_pink", seg=6, rings=4, smooth=False)
    for dy in (-0.3, 0.3):
        for rx, rz, rad, m in ((8.0, 5.8, 0.17, "gold"), (7.0, 5.0, 0.1, "gold")):
            nk.tube([(rx * math.cos(PI * i / 28), y + dy, 9.0 + rz * math.sin(PI * i / 28)) for i in range(29)],
                    rad, m, sides=6)
        for i in range(2, 27, 2):
            a = PI * i / 28
            nk.torus(0.34, 0.045, (7.5 * math.cos(a), y + dy, 9.0 + 5.4 * math.sin(a)), "gold", seg=10, sides=4,
                     rot=(PI / 2, 0, 0))
        bulbs([(6.85 * math.cos(PI * i / 28), y + dy, 8.9 + 4.9 * math.sin(PI * i / 28)) for i in range(29)],
                 0.5, 0.085)
    crest(0, y - 0.2, 16.4, 0, 0.62)
    crest(0, y + 0.2, 16.4, PI, 0.62)


def promenade():
    crest_arch()
    # townhouse street between plaza and ring road
    lt_row(["townhouse_rose", "townhouse_mint", "townhouse_blue"], -13.4, -78.4, PI / 2)
    lt_row(["townhouse_rose", "townhouse_blue", "townhouse_mint"], 13.4, -78.4, -PI / 2)
    for y in (-85, -76, -69, -50.5, -41, -32.5, -25):
        for s in (-1, 1):
            put("lamp", s * 7.0, y)
    for y in (-80.5, -72, -46, -36.5):
        for s in (-1, 1):
            put("banner", s * 7.4, y, yaw=-s * PI / 2)
    for y in (-83, -71, -48, -39, -29):
        for s in (-1, 1):
            put("planter", s * 9.0, y)
    for y in (-45, -34):
        for s in (-1, 1):
            put("tree_wisteria" if y < -40 else "tree_blossom", s * 11.5, y)
            put("bench", s * 8.3, y + 4.2, yaw=-s * PI / 2)
    for y in (-74, -50):
        for s in (-1, 1):
            put("flower_urn", s * 10.8, y - 11 if y == -74 else y)
    # light garlands running the length of the street
    for s in (-1, 1):
        for a, b in ((-85, -76), (-76, -69), (-50.5, -41), (-41, -32.5), (-32.5, -25)):
            garland((s * 7.0, a, 4.3), (s * 7.0, b, 4.3), 0.7, 0.55)
    for y in (-69, -50.5):
        garland((-7, y, 4.4), (7, y, 4.4), -0.0 + 0.5, 0.5)
    nk.light((0, -88, 8), "#ffc477", 1.3, 20)
    nk.light((0, -42, 5), "#ff9ad0", 0.9, 18)
    nk.emitter("petals", (0, -88, 12), radius=9)
    nk.emitter("petals", (0, -40, 6), radius=12)


# ================================================================ HUB GARDENS
def gazebo(x, y, roof):
    nk.cyl(3.6, 0.04, (x, y, 0.02), "marble", seg=16)
    for k in range(8):
        a = k / 8 * TAU + PI / 8
        px, py = x + 3.2 * math.cos(a), y + 3.2 * math.sin(a)
        nk.cyl(0.24, 0.4, (px, py, 0), "marble", seg=8)
        nk.cyl(0.15, 3.6, (px, py, 0.4), "marble", seg=8, r2=0.12)
        nk.cyl(0.2, 0.2, (px, py, 3.95), "gold", seg=8, r2=0.26)
        nk.collider_circle(px, py, 0.25)
        b = a + TAU / 8
        qx, qy = x + 3.2 * math.cos(b), y + 3.2 * math.sin(b)
        garland((px, py, 3.95), (qx, qy, 3.95), 0.5, 0.4, 0.06)
        if k % 2 == 0:
            bloom_clump((px, py, 4.4), 0.34, "wisteria", 5, 0.5)
    nk.cyl(3.55, 0.45, (x, y, 4.15), "marble", seg=16, caps=True)
    nk.torus(3.6, 0.1, (x, y, 4.6), "gold", seg=32, sides=6)
    nk.lathe([(3.4, 0), (3.0, 1.0), (2.0, 1.8), (0.9, 2.3), (0.25, 2.5), (0.2, 3.0)], (x, y, 4.6), roof, seg=16)
    for k in range(8):
        a = k / 8 * TAU + PI / 8
        nk.tube([(x + r * math.cos(a), y + r * math.sin(a), 4.62 + z) for r, z in
                 ((3.42, 0), (3.02, 1.0), (2.02, 1.8), (0.92, 2.3), (0.27, 2.52))], 0.05, "gold", sides=4)
    star((x, y, 8.0), 0, 0.5, "neon_gold")
    lantern((x, y, 3.1), 1.3)


def parterre(x, y):
    nk.lathe([(3.0, 0), (3.05, 0.5), (2.7, 0.55), (2.65, 0.1)], (x, y, 0), "marble", seg=32)
    nk.disc(2.7, (x, y, 0.4), "water", seg=32)
    nk.lathe([(0.7, 0), (0.25, 0.6), (0.22, 1.5), (0.9, 1.9), (0.95, 2.0), (0.7, 1.98)], (x, y, 0), "marble", seg=20)
    nk.disc(0.82, (x, y, 1.95), "water", seg=16)
    nk.lathe([(0.12, 1.95), (0.18, 2.3), (0.06, 2.7)], (x, y, 0), "gold", seg=10)
    nk.sphere(0.26, (x, y, 2.9), "window_violet", seg=10, rings=7)
    for k in range(10):
        a = k / 10 * TAU
        c, s = math.cos(a), math.sin(a)
        nk.tube([(x + c * (0.9 + 1.3 * t), y + s * (0.9 + 1.3 * t), 1.95 + 1.0 * t - 2.5 * t * t) for t in
                 (i / 7 for i in range(8))], 0.035, "waterfall", sides=4)
    nk.collider_circle(x, y, 3.1)
    nk.emitter("fountain", (x, y, 2.6), radius=0.8)


def gardens():
    quad = [(PI / 4, "gz", "roof_purple"), (3 * PI / 4, "gz", "roof_blue"), (5 * PI / 4, "pt", None),
            (7 * PI / 4, "pt", None)]
    for a, kind, roof in quad:
        c, s = math.cos(a), math.sin(a)
        x, y = 38 * c, 38 * s
        if kind == "gz":
            gazebo(x, y, roof)
        else:
            parterre(x, y)
        nk.emitter("fireflies", (x, y, 2), radius=12)
        # benches facing the centrepiece
        for da in (PI / 2, -PI / 2):
            bx, by = x + 5.2 * math.cos(a + da), y + 5.2 * math.sin(a + da)
            put("bench", bx, by, yaw=yaw_to((bx, by), (x, y)))
        for da, rr, tree, sc in ((-0.36, 33, "tree_blossom", 1.1), (0.36, 33, "tree_wisteria", 1.0),
                                 (-0.17, 47, "tree_wisteria", 1.2), (0.17, 47, "tree_blossom", 1.25),
                                 (-0.52, 49, "tree_pine", 1.0), (0.52, 49, "tree_pine", 1.0),
                                 (-0.58, 40, "tree_blossom", 0.9), (0.58, 40, "tree_wisteria", 0.9),
                                 (-0.62, 29, "tree_wisteria", 0.85), (0.62, 29, "tree_blossom", 0.85)):
            tx, ty = rr * math.cos(a + da), rr * math.sin(a + da)
            if abs(tx) < 10 or abs(ty) < 7:
                continue
            put(tree, tx, ty, yaw=R.uniform(0, TAU), scale=sc)
        # hedged flower beds either side of the walk
        for rr in (26.0, 29.0, 47.5, 50.5):
            for side in (-1, 1):
                px, py = rr * c - side * 3.0 * s, rr * s + side * 3.0 * c
                put("hedge", px, py, yaw=a)
                bloom_clump((px - side * 1.1 * s, py + side * 1.1 * c, 0.2), 0.28,
                            "blossom_pink" if side > 0 else "wisteria", 5, 0.7)
        for rr in (24.5, 51.5):
            for side in (-1, 1):
                put("lamp", rr * c - side * 2.4 * s, rr * s + side * 2.4 * c)
    # hub plaza furniture
    for deg in (22, 45, 68, 112, 135, 158, 202, 225, 248, 292, 315, 338):
        a = math.radians(deg)
        x, y = 21 * math.cos(a), 21 * math.sin(a)
        if deg % 45 == 0:
            put("flower_urn", x + 2.6 * math.sin(a), y - 2.6 * math.cos(a))
            put("flower_urn", x - 2.6 * math.sin(a), y + 2.6 * math.cos(a))
        else:
            put("lamp_double" if deg % 90 in (22, 68) else "lamp", x, y, yaw=a + PI / 2)
    for deg in (33, 57, 123, 147, 213, 237, 303, 327):
        a = math.radians(deg)
        put("bench", 19.2 * math.cos(a), 19.2 * math.sin(a), yaw=yaw_to((math.cos(a), math.sin(a)), (0, 0)))
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        put("banner", sx * 6.4, sy * 22.8)
        put("banner", sx * 22.8, sy * 6.4, yaw=PI / 2)
    # spoke lamps
    for d in (29, 39, 49):
        for t in (-1, 1):
            put("lamp", t * 5.2, d)
            put("lamp", d, t * 5.2)
            put("lamp", -d, t * 5.2)
    for d in (34, 44):
        for t in (-1, 1):
            put("planter", t * 5.4, d)
            put("planter", d, t * 5.4)
            put("planter", -d, t * 5.4)
    # ring road edging lamps (never on the road, never inside a zone)
    for i in range(36):
        a = (i + 0.5) / 36 * TAU
        for rr in (54.4, 65.6):
            x, y = rr * math.cos(a), rr * math.sin(a)
            if abs(x) < 8.5 or abs(y) < 6.5 or in_region(x, y):
                continue
            if rr < 56 and i % 2:
                continue
            put("lamp" if i % 4 else "banner", x, y, yaw=a + PI / 2)
    for x, y, col in ((0, -10, "#a98bff"), (27, 27, "#ffc477"), (-27, 27, "#ffc477"),
                      (-27, -27, "#ff8fd0"), (27, -27, "#ff8fd0")):
        nk.light((x, y, 5), col, 1.1, 18)


def hub_signs():
    # fingerposts where the spokes meet the ring
    for txt, sub, x, y, yaw, cloth in (
            ("The Gilded Court", "optional bow. the no holds the building up.", 0, 65.0, 0, "velvet_red"),
            ("Hexwood Carnival", "the vines climb. you get the easy glory.", -66.0, 0, PI / 2, "velvet_purple"),
            ("Velvet Circuit", "neon fibs the distance. check both streets.", 66.0, 0, -PI / 2, "velvet_pink")):
        F = frame((x, y, 0), yaw)
        for s in (-1, 1):
            p = F(s * 5.0, 0, 0)
            if not in_region(p.x, p.y, 0.0) or y > 60:
                nk.cyl(0.35, 0.5, p, "marble_dark", seg=10)
                nk.cyl(0.14, 6.0, p, "iron", seg=8)
                lantern(p + Vector((0, 0, 6.0)), 1.2)
                nk.collider_circle(p.x, p.y, 0.35)
                bloom_clump(p + Vector((0, 0, 5.4)), 0.28, "wisteria", 5, 0.5)
        nk.tube([F(-5, 0, 5.7), F(-2.5, 0, 6.5), F(0, 0, 6.8), F(2.5, 0, 6.5), F(5, 0, 5.7)], 0.09, "gold", sides=5)
        nk.box((7.0, 0.18, 1.2), F(0, 0, 5.0), "gold", yaw=yaw, bevel=0.06)
        nk.box((6.75, 0.28, 0.98), F(0, 0, 5.11), cloth, yaw=yaw)
        nk.sign(txt, F(0, -0.17, 5.6), yaw, 6.5, 0.95, style="gold", sub=sub)
    for txt, x, y in (("Siren's Lagoon", 40.5, -40.5), ("The Velvet Revue", -40.5, -40.5)):
        yaw = yaw_to((x, y), (0, -62))
        F = frame((x, y, 0), yaw)
        nk.cyl(0.4, 0.5, (x, y, 0), "marble_dark", seg=10)
        nk.cyl(0.12, 3.8, (x, y, 0), "gold", seg=8)
        nk.box((3.9, 0.16, 0.85), F(0, 0, 3.3), "gold", yaw=yaw, bevel=0.05)
        nk.box((3.7, 0.26, 0.66), F(0, 0, 3.4), "velvet_purple", yaw=yaw)
        nk.sign(txt + "  ↓", F(0, -0.16, 3.73), yaw, 3.6, 0.65, style="gold")
        lantern((x, y, 4.15), 1.0)
        nk.collider_circle(x, y, 0.4)


# ================================================================ CASTLE
def tower(x, y, r, z0, h, roof_h, wall=FL_VIOLET, flag=False, rows=3, seg=14, base=True):
    top = z0 + h
    nk.cyl(r, h, (x, y, z0), wall, seg=seg, caps=False)
    if base:
        nk.cyl(r * 1.18, 1.4, (x, y, z0), FL_GOLD, seg=seg, r2=r * 1.04)
    for f in (0.42, 0.74):
        nk.torus(r * 1.02, 0.13, (x, y, z0 + h * f), "gold", seg=seg, sides=4)
    # corbelled gallery
    nk.cyl(r, 0.9, (x, y, top - 0.9), "stone_castle", seg=seg, r2=r * 1.35, caps=False)
    nk.cyl(r * 1.38, 0.35, (x, y, top), "gold", seg=seg)
    nk.cyl(r * 1.1, 1.5, (x, y, top + 0.35), wall, seg=seg)
    nk.torus(r * 1.4, 0.09, (x, y, top + 0.1), "neon_gold", seg=seg * 2, sides=3)
    k = max(6, int(r * 4))
    for i in range(k):
        a = i / k * TAU
        window((x + r * 1.09 * math.cos(a), y + r * 1.09 * math.sin(a), top + 0.55), a + PI / 2,
               min(0.55, r * 0.34), 1.1, "window_warm")
    # windows spiralling up the shaft (mostly the faces guests see)
    for j in range(rows):
        z = z0 + h * (0.14 + 0.7 * j / max(1, rows))
        for da in (-1.05, -0.35, 0.35, 1.05):
            a = -PI / 2 + da + (0.3 if j % 2 else -0.1)
            if R.random() < 0.28:
                continue
            window((x + r * 0.985 * math.cos(a), y + r * 0.985 * math.sin(a), z), a + PI / 2,
                   min(0.8, r * 0.28), min(2.2, r * 0.8), "window_warm" if R.random() < 0.8 else "window_violet",
                   "stone_castle")
    spire(x, y, top + 1.85, r * 1.25, roof_h, ROOF, seg=seg, flag=flag)
    nk.torus(r * 1.3, 0.11, (x, y, top + 1.95), "gold", seg=seg * 2, sides=4)
    if r > 2.0:  # lucarnes on the roof
        for a in (-PI / 2, 0, PI):
            px, py = x + r * 0.92 * math.cos(a), y + r * 0.92 * math.sin(a)
            nk.box((0.7, 0.7, 1.1), (px, py, top + 2.3), "stone_castle", yaw=a + PI / 2)
            window((px + 0.36 * math.cos(a), py + 0.36 * math.sin(a), top + 2.4), a + PI / 2, 0.42, 0.85)
            spire(px, py, top + 3.4, 0.45, 1.2, ROOF, seg=6)


def keep_block(cx, cy, sx, sy, z0, h, wall, rows, merlon=True, window_gap=2.6, door_gap=0.0):
    nk.box((sx, sy, h), (cx, cy, z0), wall)
    nk.box((sx + 0.7, sy + 0.7, 0.9), (cx, cy, z0), FL_GOLD)
    nk.box((sx + 0.8, sy + 0.8, 0.4), (cx, cy, z0 + h - 0.4), "gold")
    nk.box((sx + 0.35, sy + 0.35, 0.25), (cx, cy, z0 + h * 0.5), "stone_castle")
    front = cy - sy / 2
    n = int(sx / window_gap)
    for j in range(rows):
        z = z0 + 1.6 + j * (h - 2.6) / rows
        for i in range(n):
            x = cx - sx / 2 + sx / n * (i + 0.5)
            if abs(x - cx) < door_gap:
                continue
            window((x, front - 0.02, z), 0, 0.85, min(2.4, (h - 3) / rows * 0.75),
                   "window_warm" if (i * 7 + j * 3) % 5 else "window_violet", "stone_castle")
        for side in (-1, 1):
            for i in range(int(sy / 3.4)):
                y = cy - sy / 2 + 3.4 * i + 1.7
                window((cx + side * (sx / 2 + 0.02), y, z), side * PI / 2, 0.85, min(2.2, (h - 3) / rows * 0.7))
    for i in range(n + 1):  # buttresses with pinnacles
        x = cx - sx / 2 + sx / n * i
        if i % 2 or abs(x - cx) < door_gap:
            continue
        nk.box((0.45, 0.6, h), (x, front - 0.2, z0), "stone_castle")
        nk.cyl(0.36, 1.5, (x, front - 0.2, z0 + h), ROOF, seg=6, r2=0.0, caps=False)
    if merlon:
        k = int(sx / 1.3)
        for i in range(k):
            x = cx - sx / 2 + sx / k * (i + 0.5)
            nk.box((0.65, 0.5, 0.75), (x, front, z0 + h), "stone_castle")
        for side in (-1, 1):
            for i in range(int(sy / 1.3)):
                nk.box((0.5, 0.65, 0.75), (cx + side * sx / 2, front + 1.3 * i + 0.65, z0 + h), "stone_castle")


def steep_roof(cx, cy, sx, sy, z, h, ridge=0.5):
    x, y, rx = sx / 2, sy / 2, sx / 2 * ridge
    v = [(cx - x, cy - y, z), (cx + x, cy - y, z), (cx + x, cy + y, z), (cx - x, cy + y, z),
         (cx - rx, cy, z + h), (cx + rx, cy, z + h)]
    nk.add(v, [[0, 1, 5, 4], [2, 3, 4, 5], [1, 2, 5], [3, 0, 4]], ROOF)
    nk.tube([v[4], v[5]], 0.14, "gold", sides=4)
    for a, b in ((0, 4), (1, 5), (2, 5), (3, 4)):
        nk.tube([v[a], v[b]], 0.1, "gold", sides=3)
    for i in range(int(rx * 2 / 1.4) + 1):
        nk.cyl(0.1, 0.8, (cx - rx + i * 1.4, cy, z + h), "gold", seg=4, r2=0.0, caps=False)


def gable(cx, y, z, w, h, mat=FL_ROSE):
    """South-facing ornamental gable with a rose window."""
    nk.extrude([(-w / 2, 0), (w / 2, 0), (0, h)], 0.7, (cx, y + 0.35, z), mat, rot=(PI / 2, 0, 0))
    nk.tube([(cx - w / 2, y - 0.4, z), (cx, y - 0.4, z + h), (cx + w / 2, y - 0.4, z)], 0.16, "gold", sides=4)
    r = w * 0.14
    nk.cyl(r, 0.15, (cx, y - 0.4, z + h * 0.36), "window_warm", seg=20, rot=(PI / 2, 0, 0))
    nk.torus(r, 0.12, (cx, y - 0.55, z + h * 0.36), "gold", seg=20, sides=4, rot=(PI / 2, 0, 0))
    for k in range(6):
        a = k / 6 * TAU
        nk.tube([(cx, y - 0.58, z + h * 0.36), (cx + r * math.cos(a), y - 0.58, z + h * 0.36 + r * math.sin(a))],
                0.05, "gold", sides=3)
    star((cx, y - 0.1, z + h + 0.9), 0, 0.8, "neon_gold", 0.15)


def castle():
    Z = 10.0
    # forebuilding and wings
    keep_block(0, 151, 46, 16, Z, 11, FL_ROSE, 2, door_gap=8.0)
    steep_roof(-15.5, 151.5, 15, 13, Z + 11, 6.5, 0.45)
    steep_roof(15.5, 151.5, 15, 13, Z + 11, 6.5, 0.45)
    # outer curtain with end towers
    for s in (-1, 1):
        keep_block(s * 31, 148, 16, 6, Z, 7, FL_ROSE, 1, window_gap=2.4)
        tower(s * 40, 146, 3.4, Z, 12, 10, FL_ROSE, flag=True, rows=2)
        tower(s * 23, 143, 3.0, Z, 17, 11, FL_ROSE, flag=True, rows=3)
        tower(s * 30, 160, 3.2, Z, 21, 12, FL_VIOLET, flag=True, rows=3)
        tower(s * 17.5, 153, 2.5, Z, 25, 12, FL_VIOLET, rows=4, seg=12)
        tower(s * 36, 167, 2.4, Z, 13, 9, FL_VIOLET, rows=2, seg=10)
        # gatehouse turrets
        tower(s * 7.6, 141.5, 2.2, Z, 17.5, 10.5, FL_GOLD, flag=True, rows=3, seg=12)
    # gatehouse with the glowing great door
    keep_block(0, 142.5, 13, 5, Z, 14, FL_GOLD, 0, merlon=False)
    gable(0, 140.0, Z + 14, 11, 8.5, FL_ROSE)
    steep_roof(0, 143.5, 11, 6, Z + 14, 7.5, 0.9)
    window((0, 139.9, Z), 0, 5.2, 8.2, "window_warm", None, 0.1)
    nk.arch(5.2, 5.4, 0.7, 0.7, (0, 139.7, Z), "gold", seg=18)
    nk.arch(6.8, 5.6, 0.45, 0.45, (0, 139.65, Z), "marble", seg=18)
    for k in (-1.3, 0, 1.3):
        nk.box((0.12, 0.16, 6.6 if k == 0 else 5.8), (k, 139.74, Z), "gold")
    for k in range(-2, 3):
        window((k * 1.9, 139.9, Z + 9.4), 0, 0.9, 2.6, "window_violet" if k % 2 else "window_warm", "gold")
    nk.billboard("poster_astraea", (0, 139.55, Z + 14.9), 0, 2.2, 3.0)
    for s in (-1, 1):
        drape_banner((s * 4.7, 139.6, Z + 9.0), 0, 1.5, 6.5, "velvet_purple")
        drape_banner((s * 12.5, 142.7, Z + 9.8), 0, 2.2, 7.5, "velvet_red" if s else "velvet_purple")
    # the great hall behind, with arcaded gallery
    keep_block(0, 156, 30, 13, Z + 11, 10, FL_VIOLET, 2, merlon=True, window_gap=2.5)
    gable(0, 149.2, Z + 21, 10, 8, FL_ROSE)
    steep_roof(-10, 156.5, 11, 11, Z + 21, 8, 0.4)
    steep_roof(10, 156.5, 11, 11, Z + 21, 8, 0.4)
    for s in (-1, 1):
        tower(s * 12.5, 149.8, 1.9, Z + 11, 17, 11, FL_ROSE, flag=True, rows=3, seg=12, base=False)
        tower(s * 15, 163, 2.3, Z + 11, 18, 12, FL_VIOLET, rows=3, seg=12, base=False)
        tower(s * 5.6, 150.2, 1.3, Z + 21, 10, 9, FL_GOLD, rows=2, seg=10, base=False)
        tower(s * 9, 169, 2.0, Z, 33, 13, FL_VIOLET, flag=True, rows=5, seg=10)
    # the Encore spire
    keep_block(0, 159, 13, 10, Z + 21, 7, FL_ROSE, 1, window_gap=2.1)
    tower(0, 159, 4.6, Z + 28, 12.5, 17, FL_VIOLET, flag=True, rows=3, seg=16)
    for k, (dx, dy) in enumerate(((-4.6, -2.4), (4.6, -2.4), (-3.6, 3.6), (3.6, 3.6), (0, -5.0))):
        px, py = dx, 159 + dy
        z = Z + 33 + (k % 3) * 1.3
        nk.lathe([(0.15, -2.6), (1.0, -0.6), (1.1, 0)], (px, py, z), "stone_castle", seg=10)
        tower(px, py, 0.95, z, 4.5 + (k % 2), 6.0, FL_GOLD, rows=1, seg=8, base=False)
    # flying bridges
    for s in (-1, 1):
        for a, b, z in (((s * 23, 143), (s * 30, 160), Z + 12), ((s * 17.5, 153), (s * 9, 169), Z + 22),
                        ((s * 12.5, 150), (s * 4, 157), Z + 24)):
            pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z + 1.6 * math.sin(PI * t))
                   for t in (i / 8 for i in range(9))]
            nk.tube(pts, 0.45, "stone_castle", sides=5)
            bulbs([(p[0], p[1], p[2] + 0.75) for p in pts], 0.85, 0.14)
    # floodlight lamps at the foot of the walls
    for x in (-36, -27, -18, -11, 11, 18, 27, 36):
        y = 142.0 if abs(x) < 24 else 144.0
        nk.box((0.9, 0.5, 0.35), (x, y - 1.8, Z), "iron")
        nk.box((0.7, 0.12, 0.22), (x, y - 1.52, Z + 0.1), "neon_gold" if x % 2 else "neon_pink")
    nk.light((0, 134, 16), "#ff9ac8", 2.0, 40)
    nk.light((-28, 136, 18), "#b090ff", 1.6, 36)
    nk.light((28, 136, 18), "#b090ff", 1.6, 36)
    nk.emitter("sparkle", (0, 156, 48), radius=26)


def hill():
    Z = 10.0
    # platform
    nk.extrude([(-46, 128), (46, 128), (46, 170), (36, 183), (-36, 183), (-46, 170)], 0.4, (0, 0, Z - 0.4),
               "plaza_stone")
    # rocky skirts: sides and back
    edge = [(46, 128), (46, 142), (46, 156), (46, 170), (36, 183), (18, 183), (0, 183), (-18, 183), (-36, 183),
            (-46, 170), (-46, 156), (-46, 142), (-46, 128)]
    nrm = [(1, 0), (1, 0), (1, 0), (1, .35), (.6, 1), (0, 1), (0, 1), (0, 1), (-.6, 1), (-1, .35), (-1, 0),
           (-1, 0), (-1, 0)]
    rings = []
    for z, off, jit in ((Z - 0.05, 0.0, 0.0), (7.0, 5.0, 1.6), (3.6, 12.0, 2.6), (-0.1, 24.0, 3.0)):
        ring = []
        for (x, y), (nx, ny) in zip(edge, nrm):
            L = math.hypot(nx, ny)
            o = off + R.uniform(-jit, jit)
            ring.append((x + nx / L * o, y + ny / L * o if y > 130 else y, z + R.uniform(-jit, jit) * 0.3 if z > 0 else z))
        rings.append(ring)
    for k in range(3):
        for i in range(len(edge) - 1):
            a, b, c, d = rings[k][i], rings[k][i + 1], rings[k + 1][i + 1], rings[k + 1][i]
            m = "rock" if (k == 0 or (i + k) % 4 == 0) else "grass"
            nk.add([a, d, c], [[0, 1, 2]], m)
            nk.add([a, c, b], [[0, 1, 2]], m)
    for i, flip in ((0, False), (len(edge) - 1, True)):
        pts = [rings[k][i] for k in range(4)] + [(edge[i][0], 128, -0.1)]
        nk.add(pts if flip else pts[::-1], [list(range(len(pts)))], "rock")
    # dark conifers and boulders on the slopes
    for k in range(3):
        for i in range(len(edge) - 1):
            for _ in range(7 if k else 3):
                u, v = R.random(), R.random()
                a = Vector(rings[k][i]).lerp(Vector(rings[k][i + 1]), u)
                b = Vector(rings[k + 1][i]).lerp(Vector(rings[k + 1][i + 1]), u)
                p = a.lerp(b, v)
                if R.random() < 0.12:
                    nk.sphere(R.uniform(0.8, 2.0), p, "rock", seg=6, rings=4, scale=(1.2, 1, 0.8), smooth=False)
                else:
                    conifer(p.x, p.y, p.z - 0.4, R.uniform(2.6, 5.2), "leaf")
    # terraces: three retaining walls with lit arcades
    tiers = [(118.0, 0.0, 3.4, 56), (123.0, 3.4, 6.7, 51), (128.0, 6.7, 10.0, 46)]
    for t, (y, z0, z1, xmax) in enumerate(tiers):
        for s in (-1, 1):
            x0, x1 = 7.0 - t * 0.55, xmax
            cx, w = s * (x0 + x1) / 2, x1 - x0
            nk.box((w, 5.6 if t < 2 else 1.4, z1 - z0), (cx, y + (2.8 if t < 2 else 0.7), z0), FL_ROSE if t % 2 == 0 else FL_VIOLET)
            nk.box((w + 0.3, 0.5, 0.35), (cx, y, z1 - 0.15), "gold")
            nk.box((w, 0.3, 0.45), (cx, y - 0.1, z0), "rock")
            n = int(w / 4.2)
            for i in range(n):
                px = s * (x0 + w / n * (i + 0.5))
                window((px, y - 0.02, z0 + 0.5), 0, 1.6, 2.3, "window_warm" if (i + t) % 3 else "window_violet",
                       "marble", 0.12)
                bx = s * (x0 + w / n * i)
                nk.box((0.55, 0.45, z1 - z0), (bx, y - 0.15, z0), "marble")
            balustrade((s * x0, y + 0.1, z1), (s * x1, y + 0.1, z1), 1.0, 1.0, beads=1.1 if t == 1 else 0.0)
    # terrace planting
    for y, z, xmax in ((120.8, 3.4, 52), (125.8, 6.7, 47)):
        for s in (-1, 1):
            x = 10.0
            i = 0
            while x < xmax:
                if abs(x - 26) > 3.5:
                    nk.prop(("tree_blossom", "tree_wisteria", "tree_blossom")[i % 3], (s * x, y, z), R.uniform(0, TAU),
                            0.75 if y < 123 else 0.7)
                    bloom_clump((s * (x + 2.6), y - 1.8, z + 0.5), 0.55, "blossom_pink" if i % 2 else "wisteria", 5, 0.9)
                    bloom_clump((s * x, y, z + 2.9), 1.0, "blossom_pink" if i % 3 != 1 else "wisteria", 5, 1.1)
                    nk.cyl(0.2, 2.6, (s * x, y, z), "wood_dark", seg=5)
                x += 5.5
                i += 1
    for s in (-1, 1):
        for x in (14, 25, 36):
            nk.prop("lamp", (s * x, 129.5, 10.0), 0)
    # twin waterfalls down the terraces
    for s in (-1, 1):
        x = s * 26.0
        for (y, z0, z1) in ((118.0, 0.1, 3.5), (123.0, 3.4, 6.8), (128.0, 6.7, 10.1)):
            pts = []
            for i, (dy, z) in enumerate(((0.25, z1), (-0.45, z1 - 0.2), (-0.8, z1 - 1.1), (-0.95, z0))):
                pts.append((dy, z))
            for (a, za), (b, zb) in zip(pts, pts[1:]):
                nk.quad((x - 2.2, y + a, za), (x - 2.2, y + b, zb), (x + 2.2, y + b, zb), (x + 2.2, y + a, za), "waterfall")
            nk.box((5.2, 0.9, 0.5), (x, y - 0.1, z1 - 0.1), "marble", bevel=0.1)
            nk.emitter("mist", (x, y - 1.2, z0 + 0.3), radius=2.2)
        nk.box((6.4, 0.3, 0.5), (x, 116.4, 0), "marble")
        for ex in (-3.2, 3.2):
            nk.box((0.3, 1.6, 0.5), (x + ex, 117.2, 0), "marble")
        rect(x - 3.1, x + 3.1, 116.5, 118, 0.3, "water")
    nk.collider_box(0, 119.2, 113, 3.0)
    for s in (-1, 1):
        nk.collider_box(s * 26, 117.1, 6.8, 1.8)


def grand_stair():
    n, y0, y1, Z = 40, 112.0, 130.0, 10.0
    run, rise = (y1 - y0) / n, Z / n

    def half(t):
        return 6.2 - 1.7 * min(1.0, t * 1.6) + 0.5 * max(0.0, t - 0.75) * 4

    for i in range(n):
        w = half(i / n) * 2
        nk.box((w, run + 0.02, (i + 1) * rise), (0, y0 + run * (i + 0.5), 0), "marble")
        nk.box((w * 0.4, run + 0.06, 0.03), (0, y0 + run * (i + 0.5), (i + 1) * rise), "velvet_red")
        for s in (-1, 1):
            nk.box((0.14, run + 0.07, 0.034), (s * w * 0.21, y0 + run * (i + 0.5), (i + 1) * rise), "gold")
    for s in (-1, 1):
        rail = []
        for i in range(0, 21):
            t = i / 20
            p = Vector((s * (half(t) + 0.35), y0 + (y1 - y0) * t, Z * t))
            rail.append(p)
        for a, b in zip(rail, rail[1:]):
            # solid stringer wall beneath the handrail
            ia, ib = a + Vector((s * 0.25, 0, 0)), b + Vector((s * 0.25, 0, 0))
            ja, jb = a - Vector((s * 0.25, 0, 0)), b - Vector((s * 0.25, 0, 0))
            up = Vector((0, 0, 0.6))
            g = Vector((0, 0, 0))
            for q in (((ia.x, ia.y, 0), (ib.x, ib.y, 0), ib + up, ia + up),
                      ((jb.x, jb.y, 0), (ja.x, ja.y, 0), ja + up, jb + up),
                      (ja + up, ia + up, ib + up, jb + up)):
                pts = [Vector(v) + g for v in q]
                nk.add(pts if s > 0 else pts[::-1], [[0, 1, 2, 3]], "marble")
        nk.tube([p + Vector((0, 0, 1.45)) for p in rail], 0.12, "gold", sides=6)
        for i, p in enumerate(rail):
            nk.cyl(0.08, 0.9, p + Vector((0, 0, 0.55)), "gold", seg=5, caps=False)
            if i % 4 == 0:
                nk.box((0.8, 0.8, 1.9), p, "marble", bevel=0.1)
                lantern(p + Vector((0, 0, 1.9)), 1.5)
        bulbs([p + Vector((0, 0, 1.68)) for p in rail], 0.7, 0.09)
    # rope across the foot: the castle is for looking at tonight
    xs = [-6.0, -3.0, 0.0, 3.0, 6.0]
    for x in xs:
        put("rope_post", x, 111.4)
    for a, b in zip(xs, xs[1:]):
        nk.tube([(a, 111.4, 0.92), ((a + b) / 2, 111.4, 0.68), (b, 111.4, 0.92)], 0.05, "velvet_red", sides=5)
    nk.collider_box(0, 112.2, 14.4, 1.6)
    nk.sign("LOOK UP. THE TURRETS ARE PREENING.", (0, 111.3, 1.45), 0, 5.0, 0.45, style="gold")
    nk.light((0, 116, 7), "#ffc477", 1.4, 22)


# ================================================================ SCENERY
def conifer(x, y, z, h, mat):
    nk.cyl(h * 0.3, h * 0.72, (x, y, z), mat, seg=6, r2=0.0, caps=False, smooth=False)
    nk.cyl(h * 0.22, h * 0.6, (x, y, z + h * 0.4), mat, seg=6, r2=0.0, caps=False, smooth=False)


def dome(x, y, rx, h, mat, seg=14):
    prof = [(rx, -0.5), (rx * 0.82, h * 0.38), (rx * 0.55, h * 0.72), (rx * 0.25, h * 0.94), (0.5, h)]
    nk.lathe(prof, (x, y, 0), mat, seg=seg, smooth=True)


def far_tower(x, y, h, r):
    yaw = yaw_to((x, y), (0, 0))
    nk.cyl(r, h, (x, y, 0), FAR, seg=8, caps=False, smooth=False)
    nk.cyl(r * 1.3, h * 0.04, (x, y, h), FAR, seg=8, smooth=False)
    nk.cyl(r * 1.15, h * R.uniform(0.28, 0.5), (x, y, h * 1.04), FAR, seg=8, r2=0.0, caps=False, smooth=False)
    F = frame((x, y, 0), yaw)
    for j in range(5):
        if R.random() < 0.7:
            nk.box((r * 0.3, 0.2, r * 0.55), F(R.uniform(-.4, .4) * r, -r * 0.99, h * (0.3 + 0.13 * j)),
                   "window_warm" if R.random() < 0.75 else "window_violet", yaw=yaw)


def scenery():
    # hills ringing the park
    for i in range(46):
        a = i / 46 * TAU + R.uniform(-.05, .05)
        rr = R.uniform(305, 360)
        x, y = rr * math.cos(a), rr * math.sin(a) * 1.02
        h = R.uniform(16, 40)
        if y > 200:
            y += 35
            h *= 1.6
        dome(x, y, R.uniform(45, 75), h, HILL)
    # mountains behind the castle
    for x, y, r, h in ((-130, 330, 85, 85), (-40, 380, 100, 105), (80, 360, 90, 92), (180, 320, 70, 70),
                       (-215, 290, 70, 60)):
        nk.lathe([(r, -1), (r * 0.62, h * 0.35), (r * 0.33, h * 0.62), (r * 0.12, h * 0.88), (0.5, h)],
                 (x, y, 0), HILL, seg=9, smooth=False)
    # far city: clusters of spired towers
    for cx, cy, n in ((-230, 60, 7), (235, 90, 7), (-215, -140, 5), (220, -120, 5), (-100, -245, 6),
                      (95, -250, 6), (-150, 205, 6), (150, 210, 6), (0, -265, 4)):
        for i in range(n):
            far_tower(cx + R.uniform(-28, 28), cy + R.uniform(-18, 18), R.uniform(12, 34), R.uniform(2.2, 4.5))
        for i in range(n):
            w, h = R.uniform(7, 14), R.uniform(6, 13)
            x, y = cx + R.uniform(-34, 34), cy + R.uniform(-22, 22)
            yaw = yaw_to((x, y), (0, 0))
            nk.box((w, 7, h), (x, y, 0), FAR, yaw=yaw)
            nk.gable_roof(w, 7, 4, (x, y, h), FAR, yaw=yaw)
            F = frame((x, y, 0), yaw)
            for k in range(3):
                nk.box((0.8, 0.2, 1.2), F((k - 1) * w * 0.28, -3.55, h * 0.55), "window_warm", yaw=yaw)
    # distant wheel of lights
    cx, cy = -250, -40
    nk.torus(22, 0.35, (cx, cy, 26), "neon_violet", seg=40, sides=4, rot=(PI / 2, 0, PI / 2))
    for k in range(10):
        a = k / 10 * TAU
        nk.tube([(cx, cy, 26), (cx, cy + 22 * math.cos(a), 26 + 22 * math.sin(a))], 0.2, FAR, sides=3)
    # forest beyond the walls
    count = 0
    while count < 950:
        x, y = R.uniform(-245, 245), R.uniform(-240, 235)
        if -174 < x < 174 and -171 < y < 124:
            continue
        if -74 < x < 74 and 100 < y < 205:
            continue
        conifer(x, y, 0, R.uniform(6, 12), FAR if R.random() < 0.65 else "leaf")
        count += 1


def interior_planting():
    """Fill the unclaimed ground inside the walls with lawns of trees."""
    count, tries = 0, 0
    placed = []
    while count < 130 and tries < 6000:
        tries += 1
        x, y = R.uniform(-163, 163), R.uniform(-161, 113)
        if in_region(x, y, 2.5) or math.hypot(x, y) < 69:
            continue
        if abs(x) < 43 and y < -68:  # entrance district is hand-placed
            continue
        if abs(x) < 60 and y > 108:
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < 36 for a, b in placed):
            continue
        placed.append((x, y))
        tree = R.choice(("tree_pine", "tree_pine", "tree_pine", "tree_blossom", "tree_wisteria"))
        put(tree, x, y, yaw=R.uniform(0, TAU), scale=R.uniform(0.9, 1.35))
        count += 1
    # dense belts just inside the outer wall (instanced-free conifers: far from any walkway)
    for x in range(-160, 161, 7):
        if abs(x) > 44:
            conifer(x + R.uniform(-2, 2), -157 + R.uniform(-3, 3), 0, R.uniform(5, 8), "leaf")
        if abs(x) > 60:
            conifer(x + R.uniform(-2, 2), 108 + R.uniform(-3, 3), 0, R.uniform(5, 9), "leaf")
    for sx in (-1, 1):
        for x, y in ((sx * 41, -103), (sx * 41, -112), (sx * 41, -142), (sx * 40, -92), (sx * 29, -146),
                     (sx * 14, -57 - 14), (sx * 27, -68), (sx * 38, -70)):
            if not on_ring(x, y) and not in_region(x, y):
                put("tree_blossom" if (x + y) % 2 else "tree_wisteria", x, y, scale=1.1)


# ================================================================ MARKS
def marks():
    nk.mark("SPAWN", "player", (0, -140, 0), 3.14159)
    for p in ((-24, 170, 10), (-12, 174, 10), (0, 178, 10), (12, 174, 10), (24, 170, 10)):
        nk.mark("FIREWORK", "castle", p)
    nk.path("parade", [(60 * math.cos(PI + i / 96 * TAU), 60 * math.sin(PI + i / 96 * TAU), 0) for i in range(96)],
            closed=True)
    nk.mark("SHOW", "parade", (9.0, -52.0, 0), 0.0)  # kerb inside the ring, looking south at the road
    nk.mark("STAGE", "parade", (0, -60, 0), PI / 2)
    nk.mark("SHOW", "fireworks", (0, -18.0, 0), PI)
    nk.mark("STAGE", "fireworks", (0, 175, 10), 0.0)
    # PHOTO yaw = the way the viewer looks, toward the subject
    for pid, p, subject in (("hub_promise", (-2.6, -13.5), (0, 0)), ("hub_arch", (0, -108.0), (0, -88.5)),
                            ("hub_stair", (4.5, 62.0), (0, 140))):
        nk.mark("PHOTO", pid, (p[0], p[1], 0), yaw_to(p, subject))
    nk.path("lane_hub_1", [(12.8 * math.cos(i / 32 * TAU), 12.8 * math.sin(i / 32 * TAU), 0) for i in range(32)],
            closed=True)
    lane2 = [(-3, -26), (-3, -45), (-3, -60), (-3, -88), (-4, -100), (-11, -108), (-11, -117), (-8, -123),
             (0, -125), (9, -121), (10.5, -112), (8, -102), (3, -94), (3, -80), (3, -60), (3, -45), (3, -26),
             (0, -19)]
    nk.path("lane_hub_2", [(x, y, 0) for x, y in lane2], closed=True)
    nk.path("lane_hub_3", [(58.2 * math.cos(-i / 72 * TAU), 58.2 * math.sin(-i / 72 * TAU), 0) for i in range(72)],
            closed=True)


# ================================================================ BUILD
ground()
paving()
fountain()
wish_spot()
entrance_plaza()
promenade()
gate()
walls()
gardens()
hub_signs()
hill()
grand_stair()
castle()
scenery()
interior_planting()
marks()

VIEWS = [
    ((0, -140, 1.7), (0, 0, 15.5)),        # 0 spawn, looking north
    ((0, -34, 2.2), (0, 40, 11)),         # 1 fountain and castle
    ((-22, 66, 9), (6, 140, 26)),         # 2 castle close
    ((150, -215, 150), (0, -10, 0)),      # 3 aerial
    ((6, -128, 2.5), (0, -150, 12)),      # 4 gate from inside
    ((3, -134, 3.2), (-16, -112, 3)),     # 5 entrance plaza west
    ((20, -30, 9), (-4, 0, 4)),           # 6 hub plaza
    ((-6, -122, 3.2), (16, -106, 4)),     # 7 entrance plaza east
    ((-4, -93, 3.0), (12, -70, 7)),       # 8 promenade street
    ((0, -138, 3.5), (0, -165, 6)),       # 9 outer gatehouse
]
only = os.environ.get("HUB_VIEWS")
if only is not None:
    VIEWS_RUN = [VIEWS[int(i)] for i in only.split(",") if i != ""]
else:
    VIEWS_RUN = VIEWS
nk.export("hub", preview=VIEWS_RUN or None)
