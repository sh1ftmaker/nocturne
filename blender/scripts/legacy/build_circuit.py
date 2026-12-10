"""Velvet Circuit: magenta neon district (x 68..165, y -30..95).

Run:  Blender -b --factory-startup --python-exit-code 1 -P build_circuit.py [-- --no-preview]

Yaw conventions used for marks (yaw 0 = -Y, facing = (sin yaw, -cos yaw)):
  SHOP / STALL / GAME  direction the counter / machine faces (toward the customer)
  SHOW / PHOTO         direction the viewer / camera looks
  STAGE / MASCOT       direction the performer faces
Buildings are LanternTown models (nk.building); neon trim and signs are added on top here.
PATH "coaster" also carries props.bank (radians per point, + = up vector tilted to the rider's left).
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
rnd = random.Random(26)
PI = math.pi
V = Vector

# ------------------------------------------------------------------ materials
WALL = nk.mat_def("circuit_wall", "#2c1746", 0.5, 0.2)
WALL2 = nk.mat_def("circuit_wall_mauve", "#4a2263", 0.55, 0.15)
GLOSS = nk.mat_def("circuit_gloss", "#150d26", 0.12, 0.45)
STEEL = nk.mat_def("circuit_steel", "#6a3aa6", 0.28, 0.85)
GLASS = nk.mat_def("circuit_glass", "#ffb0e4", 0.04, 0.0, "#ff4fb4", 0.25, 0.22)
SCR_B = nk.mat_def("circuit_screen_blue", "#7a78ff", 0.3, 0.0, "#4a3cff", 1.7)
SCR_P = nk.mat_def("circuit_screen_pink", "#ff74c8", 0.3, 0.0, "#ff2e9e", 1.5)
WIN = nk.mat_def("circuit_window_rose", "#ffb4de", 0.4, 0.0, "#ff6ac0", 1.5)
PAVE = nk.mat_def("circuit_pave_wet", "#2e2146", 0.14, 0.35)


# ------------------------------------------------------------------ helpers
def frame(origin, yaw):
    """Local frame -> world. Local -Y is the front (faces `yaw`), +X is the right of a viewer."""
    M = Matrix.Translation(V(origin)) @ Matrix.Rotation(yaw, 4, "Z")
    return lambda x, y, z=0.0: M @ V((x, y, z))


def yaw_to(dx, dy):
    return math.atan2(dx, -dy)


def lbox(F, yaw, size, x, y, z, mat, **kw):
    nk.box(size, F(x, y, z), mat, yaw=yaw, **kw)


def lcol(F, yaw, x, y, w, d):
    p = F(x, y)
    nk.collider_box(p.x, p.y, w, d, yaw)


def line(a, b, r, mat, sides=5, group=None):
    nk.tube([a, b], r, mat, sides=sides, group=group)


def prop(name, x, y, yaw=0.0, col=None, scale=1.0):
    nk.prop(name, (x, y, 0), yaw, scale)
    radius = {"lamp": 0.28, "lamp_double": 0.3, "banner": 0.22, "planter": 0.55, "tree_blossom": 0.45,
              "tree_wisteria": 0.45, "cafe_table": 0.45, "bin": 0.3, "barrel": 0.4, "crate": 0.5,
              "flower_urn": 0.4, "food_cart": 1.0, "candelabra": 0.3, "signpost": 0.3,
              "balloon_cluster": 0.25, "rope_post": 0.12}.get(name)
    if col is None:
        col = radius
    if col:
        nk.collider_circle(x, y, col * scale)


def heart_pts(cx, cz, s, y=0.0, n=40):
    """Heart outline in a vertical plane (local x, z)."""
    out = []
    for i in range(n):
        t = i / n * math.tau
        hx = 16 * math.sin(t) ** 3
        hz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        out.append((cx + hx * s / 32, y, cz + hz * s / 32))
    return out


def neon_heart(F, x, y, z, s, mat="neon_pink", r=0.07, group=None):
    nk.tube([F(*p) for p in heart_pts(x, z, s, y)], r, mat, sides=5, closed=True, group=group)


def bolt(F, yaw, x, y, z, s, mat="neon_gold", group=None):
    poly = [(0.1, 1.0), (-0.38, -0.02), (-0.06, -0.02), (-0.2, -1.0), (0.4, 0.14), (0.06, 0.14), (0.36, 1.0)]
    nk.extrude([(px * s, py * s) for px, py in poly], 0.08, F(x, y, z), mat, yaw=yaw, group=group,
               rot=(PI / 2, 0, 0))


def star(F, yaw, x, y, z, r, mat="neon_gold"):
    poly = []
    for i in range(10):
        a = PI / 2 + i * PI / 5
        k = r if i % 2 == 0 else r * 0.45
        poly.append((k * math.cos(a), k * math.sin(a)))
    nk.extrude(poly, 0.07, F(x, y, z), mat, yaw=yaw, rot=(PI / 2, 0, 0))


def rect_outline(F, x0, x1, z0, z1, y, mat, r=0.05):
    pts = [F(x0, y, z0), F(x1, y, z0), F(x1, y, z1), F(x0, y, z1)]
    for i in range(4):
        line(pts[i], pts[(i + 1) % 4], r, mat, sides=4)


def crown_board(F, yaw, w, h, z, y, rise, mat_face, rim, depth=0.35, r=0.09):
    """Sign board with an arched top; (local) centred at x=0, bottom at z. Face is at y - depth/2."""
    n = 18
    top = [(w / 2 * math.cos(PI * i / n), h + rise * math.sin(PI * i / n)) for i in range(n + 1)]
    poly = [(-w / 2, 0), (w / 2, 0)] + top[0:]
    nk.extrude(poly, depth, F(0, y + depth / 2, z), mat_face, yaw=yaw, rot=(PI / 2, 0, 0))
    for off, m, rr, k in ((0.0, rim, r, 1.0), (0.04, "neon_violet", r * 0.6, 0.93)):
        pts = [F(px * k, y - depth / 2 - off, z + (pz - h / 2) * k + h / 2) for px, pz in poly]
        nk.tube(pts + pts[:2], rr, m, sides=5)


def ground(x0, x1, y0, y1, z, mat):
    nk.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat)


# ------------------------------------------------------------------ paving
ground(68, 165, -30, 95, 0.02, "cobble")
# apron from the ring road to the district gate (flat paving only)
apron = [(64.15 * math.cos(math.asin(y / 64.15)), y) for y in range(-6, 19, 3)]
nk.add([(x, y, 0.036) for x, y in apron] + [(68, 18, 0.036), (68, -6, 0.036)], [list(range(len(apron) + 2))], PAVE)
ground(68, 117.5, 0, 12, 0.032, PAVE)          # boulevard
ground(76, 87, 12, 74, 0.030, PAVE)            # neon row
ground(76, 100, -21, 0, 0.031, "marble_dark")  # cafe terrace
ground(100, 130, -10, 0, 0.033, PAVE)          # arcade front
ground(97.5, 117.5, 12, 19, 0.031, PAVE)
for yy in (0.25, 11.75):
    nk.box((49, 0.14, 0.02), (92.5, yy, 0.032), "neon_pink")
for xx in (78.0, 86.8):
    nk.box((0.12, 61, 0.02), (xx, 43.5, 0.03), "neon_violet")
for i in range(9):  # chevrons leading to the stage
    cx = 78 + i * 4.4
    for s in (-1, 1):
        nk.box((1.7, 0.12, 0.015), (cx, 6 + s * 0.6, 0.035), "neon_cyan" if i % 2 else "neon_violet", yaw=-s * 0.75)
for r, m in ((3.2, "neon_pink"), (4.0, "neon_violet")):
    nk.disc(r, (82, 24, 0.045), m, seg=40, inner=r - 0.09)   # Fenna's spot
nk.disc(3.11, (82, 24, 0.04), "marble_dark", seg=40)


# ------------------------------------------------------------------ LanternTown placements
with open(os.path.join(nk.GLB_DIR, "lt", "catalog.json")) as _f:
    CAT = json.load(_f)
VOLUMES = []  # (x, y, half_x, half_y, top) for the track clearance check
E, S_, N_, W_ = PI / 2, 0.0, PI, -PI / 2          # which way a front faces
LT = {   # key: (model, x, y, yaw, scale)
    "love_byte": ("cafe_gallery_default", 86.0, -24.35, N_, 1.0),
    "cafe_west": ("townhouse_rose", 77.6, -25.0, N_, 1.0),
    "cafe_east": ("townhouse_rose", 94.4, -25.0, N_, 1.0),
    "riot_wear": ("shop_tailor_harlequin", 72.6, 34.6, E, 1.0),
    "row_a": ("townhouse_rose", 72.96, 40.55, E, 1.0),
    "cartridge_heart": ("shop_corner_charms", 72.72, 48.0, E, 0.9),
    "row_b": ("townhouse_rose", 72.96, 55.3, E, 1.0),
    "infield_a": ("townhouse_blue", 107.0, 33.2, S_, 1.0),
    "infield_b": ("townhouse_rose", 112.5, 32.2, S_, 1.0),
    "infield_c": ("townhouse_blue", 118.2, 31.2, S_, 1.0),
    "infield_d": ("townhouse_rose", 124.0, 49.0, S_, 1.0),
    "backdrop_a": ("house_stone_grand", 151.0, -8.0, W_, 1.0),
    "backdrop_b": ("townhouse_blue", 151.0, -20.0, W_, 1.0),
}


def footprint(key):
    """(x, y, half_x, half_y, height) of a placement, from the catalogue sizes."""
    name, x, y, yaw, sc = LT[key]
    c = CAT[name]
    w, d = c["width"] * sc, c["depth"] * sc
    if abs(math.sin(yaw)) > 0.7:
        w, d = d, w
    return x, y, w / 2, d / 2, c["height"] * sc


# ------------------------------------------------------------------ coaster path
CTRL = [
    (94, 44, 0.8), (94, 52, 0.8), (94, 60, 1.1), (94.8, 68, 3.4), (96.5, 75.5, 8.8), (99.5, 82.5, 15.5),
    (104.5, 87, 21), (112, 88.3, 23.3), (120, 87.3, 23.6), (128, 84.5, 20.5), (135, 79.5, 12),
    (141, 74, 4.2), (148, 72.4, 3.2), (154.8, 71.6, 6), (159, 68, 9.5), (160, 62, 13), (157.5, 54.5, 16.5),
    (150, 50, 14), (140, 51.5, 8), (131, 57, 9.5), (121, 63, 16), (111, 64, 18.5), (104, 57, 14),
    (106, 47.5, 8.5), (116, 41, 5), (128, 37.5, 8.5), (140, 33.5, 14.5), (150.5, 32.6, 12.6),
    (157, 30.6, 11), (159.6, 26, 9.5), (156.8, 21.6, 8.2), (150, 20.4, 7.6), (140, 21, 10), (127, 23, 14.5), (115, 21.5, 9.5),
    (104.5, 21.5, 6.8), (97, 24.5, 3.6), (94.2, 31.5, 1.3), (94, 38, 0.8),
]


def catmull(p0, p1, p2, p3, u):
    """Centripetal Catmull-Rom segment p1->p2 (matches three.js CatmullRomCurve3 default)."""
    d0 = max((p1 - p0).length ** 0.5, 1e-4)
    d1 = max((p2 - p1).length ** 0.5, 1e-4)
    d2 = max((p3 - p2).length ** 0.5, 1e-4)
    t1 = ((p1 - p0) / d0 - (p2 - p0) / (d0 + d1) + (p2 - p1) / d1) * d1
    t2 = ((p2 - p1) / d1 - (p3 - p1) / (d1 + d2) + (p3 - p2) / d2) * d1
    c2 = -3 * p1 + 3 * p2 - 2 * t1 - t2
    c3 = 2 * p1 - 2 * p2 + t1 + t2
    return p1 + t1 * u + c2 * u * u + c3 * u * u * u


def spline(ctrl, sub):
    n = len(ctrl)
    return [catmull(ctrl[(i - 1) % n], ctrl[i], ctrl[(i + 1) % n], ctrl[(i + 2) % n], k / sub)
            for i in range(n) for k in range(sub)]


def resample(pts, step):
    loop = pts + [pts[0]]
    lens = [(b - a).length for a, b in zip(loop, loop[1:])]
    total = sum(lens)
    n = round(total / step)
    out, i, acc = [], 0, 0.0
    for k in range(n):
        s = total * k / n
        while acc + lens[i] < s:
            acc += lens[i]
            i += 1
        out.append(loop[i].lerp(loop[i + 1], (s - acc) / lens[i]))
    return out, total


PATH, LENGTH = resample(spline([V(c) for c in CTRL], 40), 2.1)
for p in PATH:
    p.z = min(p.z, 23.9)
SUB = 2
GEO = spline(PATH, SUB)
N = len(GEO)

# banking from horizontal curvature and an energy estimate of speed
bank = []
for i in range(N):
    a, b, c = GEO[(i - 4) % N], GEO[i], GEO[(i + 4) % N]
    h0 = math.atan2(b.y - a.y, b.x - a.x)
    h1 = math.atan2(c.y - b.y, c.x - b.x)
    dh = (h1 - h0 + PI) % math.tau - PI
    ds = ((b - a).length + (c - b).length) / 2
    v2 = max(30.0, 2 * 9.81 * (24.5 - b.z) * 0.7)
    ang = math.atan(v2 * dh / max(ds, 0.1) / 9.81) * 0.8
    if b.x < 99 and 28 < b.y < 66:
        ang = 0.0
    bank.append(max(-0.95, min(0.95, ang)))
for _ in range(60):
    bank = [(bank[(i - 1) % N] + 2 * bank[i] + bank[(i + 1) % N]) / 4 for i in range(N)]

FR = []  # (point, tangent, up, left)
for i in range(N):
    T = (GEO[(i + 1) % N] - GEO[(i - 1) % N]).normalized()
    U0 = (V((0, 0, 1)) - T * T.z).normalized()
    L0 = U0.cross(T).normalized()
    U = (U0 * math.cos(bank[i]) + L0 * math.sin(bank[i])).normalized()
    FR.append((GEO[i], T, U, U.cross(T).normalized()))

nk.path("coaster", [tuple(p) for p in PATH], closed=True,
        bank=[round(bank[i * SUB], 3) for i in range(len(PATH))], length=round(LENGTH, 1))

GAUGE = 0.58


def rail(offset_l, offset_u, r, mat, sides, step=1):
    pts = [FR[i][0] + FR[i][3] * offset_l + FR[i][2] * offset_u for i in range(0, N, step)]
    nk.tube(pts + pts[:2], r, mat, sides=sides)


for s in (-1, 1):
    rail(s * GAUGE, 0.0, 0.11, "neon_pink", 5)
    rail(s * (GAUGE + 0.19), -0.15, 0.045, "neon_violet" if s < 0 else "neon_cyan", 3, 2)
rail(0.0, -0.74, 0.27, "steel_pink", 7)
for i in range(0, N, 2):
    p, T, U, L = FR[i]
    a, b, c = p + L * GAUGE - U * 0.06, p - L * GAUGE - U * 0.06, p - U * 0.68
    line(a, b, 0.055, STEEL, 4)
    line(a, c, 0.065, STEEL, 4)
    line(b, c, 0.065, STEEL, 4)
for i in range(0, N, 12):   # glowing hoops on the spine
    p, T, U, L = FR[i]
    c = p - U * 0.74
    ring = [c + (L * math.cos(k / 8 * math.tau) + U * math.sin(k / 8 * math.tau)) * 0.36 for k in range(8)]
    nk.tube(ring + ring[:2], 0.045, "neon_violet", sides=3)

# chain-lift runway lights
for i in range(N):
    p, T, U, L = FR[i]
    if T.z > 0.35 and p.x < 108 and p.y > 62 and i % 2 == 0:
        for s in (-1, 1):
            nk.sphere(0.1, p + L * s * 1.0 - U * 0.2, "bulb", seg=6, rings=4)
        line(p - U * 0.4 + L * 1.0, p - U * 0.4 - L * 1.0, 0.04, "chrome", 4)

# ------------------------------------------------------------------ supports
KEEPOUT = [  # (x0, x1, y0, y1) no support columns here
    (86.5, 99.5, 33.5, 56.5),   # station
    (68, 87.5, -30, 95),        # shops and neon row
    (102, 110.5, 12.5, 19),     # amp sugar
] + [(x - hx - 0.7, x + hx + 0.7, y - hy - 0.7, y + hy + 0.7)
     for x, y, hx, hy, _ in (footprint(k) for k in LT if k.startswith("infield"))]


def column_clear(foot, top, own):
    for x0, x1, y0, y1 in KEEPOUT:
        if x0 < foot.x < x1 and y0 < foot.y < y1:
            return False
    for k in range(9):
        q = foot.lerp(top, k / 8)
        for j in range(N):
            if min((j - own) % N, (own - j) % N) < 12:
                continue
            if (GEO[j] - q).length < 1.7:
                return False
    return True


supports = 0
last = -99
for i in range(N):
    p, T, U, L = FR[i]
    if i - last < 8 or p.z < 2.6:
        continue
    head = p - U * 0.95
    side = V((-T.y, T.x, 0)).normalized()
    tall = head.z > 8.0
    spread = min(3.2, 0.5 + head.z * 0.11)
    if tall:
        feet = [V((head.x, head.y, 0)) + side * s * spread for s in (-1, 1)]
    else:
        feet = [V((head.x, head.y, 0))]
    if not all(column_clear(f, head, i) for f in feet):
        continue
    last = i
    supports += 1
    for f in feet:
        line(f, head, 0.2 if tall else 0.22, STEEL, 6)
        nk.cyl(0.5, 0.35, f, "iron", seg=8, smooth=False)
        nk.cyl(0.3, 0.08, f + V((0, 0, 0.36)), "neon_violet", seg=8, caps=True)
        nk.collider_circle(f.x, f.y, 0.5)
        nline = (head - f).normalized()
        off = V((T.x, T.y, 0)).normalized() * 0.23
        line(f + off + nline * 0.6, head + off - nline * 0.5, 0.045, "neon_pink" if supports % 2 else "neon_violet", 3)
    if tall:
        prevz = 0.12
        levels = int(head.z // 4.2) + 1
        for k in range(1, levels):
            u = k / levels
            a, b = feet[0].lerp(head, u), feet[1].lerp(head, u)
            line(a, b, 0.09, STEEL, 4)
            a0, b0 = feet[0].lerp(head, prevz), feet[1].lerp(head, prevz)
            line(a0, b, 0.05, STEEL, 3)
            line(b0, a, 0.05, STEEL, 3)
            prevz = u
    nk.box((0.55, 0.55, 0.3), head - V((0, 0, 0.1)), "chrome", yaw=math.atan2(T.y, T.x))


def track_fence(i0_test):
    """Neon guard rails beside low track."""
    for s in (-1, 1):
        run = []
        for i in list(range(0, N, 3)) + [0]:
            p, T, U, L = FR[i]
            if i0_test(p):
                side = V((-T.y, T.x, 0)).normalized()
                q = V((p.x, p.y, 0)) + side * s * 1.25
                nk.cyl(0.05, 1.0, q, "iron", seg=6)
                run.append(q + V((0, 0, 1.0)))
            else:
                if len(run) > 1:
                    nk.tube(run, 0.05, "neon_pink", sides=4)
                    nk.tube([r - V((0, 0, 0.45)) for r in run], 0.035, "iron", sides=4)
                run = []
        if len(run) > 1:
            nk.tube(run, 0.05, "neon_pink", sides=4)


track_fence(lambda p: p.z < 3.0 and p.x < 100 and (55.5 < p.y < 69 or p.y < 34))
nk.collider_box(94.2, 45.5, 2.6, 23)
nk.collider_box(94.3, 62, 2.8, 12)
nk.collider_box(94.6, 30.5, 3.2, 8)
nk.collider_box(96.8, 25.8, 3.0, 3.6, 0.7)

# ------------------------------------------------------------------ coaster car (faces -Y)
PIV = V(PATH[0])
car = nk.group("coaster_car", tuple(PIV), seats=4, gauge=GAUGE * 2)
C = frame(PIV, 0.0)


def cbox(size, x, y, z, mat, bevel=0.0, rot=None):
    nk.box(size, C(x, y, z), mat, group=car, bevel=bevel, rot=rot)


cbox((1.5, 2.7, 0.34), 0, 0, 0.18, "steel_pink", bevel=0.14)
cbox((1.3, 2.5, 0.12), 0, 0, 0.08, "iron")
for s in (-1, 1):
    cbox((0.16, 2.2, 0.5), s * 0.74, 0.1, 0.42, "steel_pink", bevel=0.07)
    line(C(s * 0.83, -1.0, 0.72), C(s * 0.83, 1.2, 0.9), 0.04, "neon_pink", 5, car)
    line(C(s * 0.77, -1.3, 0.26), C(s * 0.77, 1.3, 0.26), 0.035, "neon_cyan", 4, car)
    for yy in (-0.95, 0.95):
        nk.cyl(0.16, 0.16, C(s * GAUGE - 0.08, yy, 0.14), "chrome", seg=12, rot=(0, PI / 2, 0), group=car)
nk.sphere(0.72, C(0, -1.25, 0.46), "steel_pink", seg=16, rings=10, scale=(1.05, 0.85, 0.62), group=car)
nk.tube([C(x, -1.9, z) for x, _, z in heart_pts(0, 0.5, 0.52)], 0.045, "neon_pink", sides=5, closed=True,
        group=car)
for s in (-1, 1):
    nk.sphere(0.09, C(s * 0.45, -1.8, 0.46), "bulb", seg=8, rings=6, group=car)
for row in (-0.3, 0.85):
    for s in (-1, 1):
        cbox((0.54, 0.5, 0.18), s * 0.34, row, 0.5, "velvet_purple", bevel=0.06)
        cbox((0.54, 0.16, 0.74), s * 0.34, row + 0.32, 0.58, "velvet_purple", bevel=0.07)
        nk.sphere(0.17, C(s * 0.34, row + 0.33, 1.38), "velvet_purple", seg=10, rings=6, scale=(1.2, 0.6, 1), group=car)
    nk.tube([C(-0.65, row - 0.38, 0.55), C(-0.65, row - 0.38, 0.95), C(0.65, row - 0.38, 0.95),
             C(0.65, row - 0.38, 0.55)], 0.04, "chrome", sides=5, group=car)
cbox((1.5, 0.2, 0.8), 0, 1.34, 0.4, "steel_pink", bevel=0.09)
for s in (-1, 1):
    nk.tube([C(s * 0.5, 1.38, 1.15), C(s * 0.72, 1.55, 1.55), C(s * 0.55, 1.7, 1.8)], 0.05, "neon_violet",
            sides=5, group=car)

# ------------------------------------------------------------------ station
# platform west of the track, facade faces west (yaw -pi/2)
ground(87.4, 98.8, 35, 55.2, 0.045, "marble_dark")
for yy in range(36, 55, 2):
    nk.box((0.35, 1.1, 0.02), (92.45, yy + 0.2, 0.046), "neon_gold")
W = -PI / 2
F = frame((87.4, 45, 0), W)          # local x: viewer's right = south->north flipped; y: into station
for s in (-1, 1):                    # facade wings either side of the portal
    lbox(F, W, (6.2, 0.5, 4.3), s * 6.9, 0, 0, WALL)
    lbox(F, W, (6.4, 0.7, 0.22), s * 6.9, 0, 4.3, "chrome")
    for k in range(3):
        x = s * (5.0 + k * 1.9)
        lbox(F, W, (1.35, 0.08, 2.3), x, -0.28, 1.0, SCR_B if k % 2 else SCR_P)
        rect_outline(F, x - 0.75, x + 0.75, 0.92, 3.4, -0.34, "neon_violet" if k % 2 else "neon_pink", 0.045)
    lcol(F, W, s * 6.9, 0, 6.2, 0.55)
    # portal pylons
    lbox(F, W, (0.85, 0.9, 6.2), s * 3.45, 0, 0, STEEL, bevel=0.12)
    for z in (1.2, 2.6, 4.0):
        lbox(F, W, (0.95, 1.0, 0.14), s * 3.45, 0, z, "neon_pink")
    line(F(s * 3.45, -0.52, 0.3), F(s * 3.45, -0.52, 5.9), 0.07, "neon_cyan")
    lcol(F, W, s * 3.45, 0, 0.9, 0.9)
crown_board(F, W, 10.4, 2.4, 5.0, -0.2, 1.1, GLOSS, "neon_pink")
nk.sign("HEARTBREAKER EXPRESS", tuple(F(0, -0.55, 6.45)), W, 8.8, 1.8, style="neon_pink")
lbox(F, W, (5.6, 0.2, 0.6), 0, -0.2, 4.15, "black")
rect_outline(F, -2.8, 2.8, 4.15, 4.75, -0.34, "neon_cyan", 0.04)
nk.sign("COASTER ENTRANCE", tuple(F(0, -0.48, 4.45)), W, 5.2, 0.55, style="neon_cyan")
# broken heart on top
for s, m in ((-1, "neon_pink"), (1, "neon_violet")):
    half = [p for p in heart_pts(s * 0.28, 10.1, 2.8, -0.1, 48) if (p[0] - s * 0.28) * s >= -0.01]
    half.sort(key=lambda p: math.atan2(p[2] - 10.1, (p[0] - s * 0.28) * s))
    zig = [(s * 0.28, -0.1, half[0][2]), (s * 0.55, -0.1, 9.55), (s * 0.12, -0.1, 10.05), (s * 0.5, -0.1, 10.45),
           (s * 0.28, -0.1, half[-1][2])]
    nk.tube([F(*p) for p in half] + [F(*p) for p in zig[::-1]], 0.11, m, sides=5)
line(F(0, -0.1, 8.4), F(0, -0.1, 9.2), 0.08, "chrome")
# canopy: pillars, ribs and roof panels
for yy in (36.0, 42.0, 48.0, 54.4):
    for xx in (88.2, 97.9):
        nk.cyl(0.16, 4.6, (xx, yy, 0), "chrome", seg=10)
        nk.cyl(0.24, 0.12, (xx, yy, 1.2), "neon_violet", seg=10)
        nk.collider_circle(xx, yy, 0.22)
    rib = [(88.2 + (97.9 - 88.2) * k / 14, yy, 4.6 + 1.5 * math.sin(PI * k / 14)) for k in range(15)]
    nk.tube(rib, 0.13, "neon_pink" if yy in (36.0, 54.4) else STEEL, sides=6)
for k in range(14):
    x0, x1 = 88.2 + 9.7 * k / 14, 88.2 + 9.7 * (k + 1) / 14
    z0, z1 = 4.75 + 1.5 * math.sin(PI * k / 14), 4.75 + 1.5 * math.sin(PI * (k + 1) / 14)
    nk.quad((x0, 35.6, z0), (x1, 35.6, z1), (x1, 54.8, z1), (x0, 54.8, z0), "roof_purple" if k % 4 else GLOSS)
for xx in (88.2, 93.0, 97.9):
    z = 4.55 + 1.5 * math.sin(PI * (xx - 88.2) / 9.7)
    line((xx, 35.6, z), (xx, 54.8, z), 0.07, "neon_violet" if xx != 93.0 else "neon_pink")
    nk.bulbs([(xx, 36, z - 0.2), (xx, 54.4, z - 0.2)], spacing=0.9, r=0.07)
# back wall with departure boards
nk.box((0.35, 20, 3.6), (98.75, 45, 0), WALL2)
nk.collider_box(98.75, 45, 0.4, 20)
for k, yy in enumerate((38.5, 45, 51.5)):
    nk.box((0.1, 4.2, 1.8), (98.52, yy, 1.2), SCR_P if k == 1 else SCR_B)
    nk.box((0.14, 4.5, 0.12), (98.5, yy, 3.05), "neon_cyan")
    nk.box((0.14, 4.5, 0.12), (98.5, yy, 1.05), "neon_pink")
# end walls close the platform; boarding fence along the track with a gate at y 44
for yy in (35.0, 55.2):
    nk.box((5.4, 0.3, 1.1), (90.1, yy, 0), WALL)
    nk.box((5.4, 0.36, 0.08), (90.1, yy, 1.1), "neon_pink")
    nk.collider_box(90.1, yy, 5.4, 0.35)
for y0, y1 in ((35.2, 42.8), (45.2, 55.0)):
    n = int((y1 - y0) / 1.5) + 1
    for k in range(n + 1):
        yy = y0 + (y1 - y0) * k / n
        nk.cyl(0.05, 1.0, (92.85, yy, 0), "chrome", seg=8)
    line((92.85, y0, 1.0), (92.85, y1, 1.0), 0.05, "chrome")
    line((92.85, y0, 0.55), (92.85, y1, 0.55), 0.035, "neon_pink", 4)
nk.collider_box(92.95, 39.0, 0.15, 7.6)
nk.collider_box(92.95, 50.1, 0.15, 9.8)
for yy in (42.8, 45.2):
    nk.cyl(0.09, 1.5, (92.85, yy, 0), "gold", seg=8)
    nk.sphere(0.17, (92.85, yy, 1.65), "bulb", seg=8, rings=6)
for yy in (40.2, 49.8):
    for xx in (88.9, 90.3):
        prop("rope_post", xx, yy)
nk.mark("RIDE", "coaster", (92.2, 44, 0), PI / 2, name="Heartbreaker Express")
nk.sign("HEARTBREAKER: HOLD ON TILL THE PUNCHLINE.", (98.45, 45, 3.5), W, 9, 0.55, style="neon_pink")
nk.sign("Snug enough to cause gossip?", (92.9, 38.5, 1.6), W, 2.6, 0.5, style="chalk")


# ------------------------------------------------------------------ LanternTown buildings
for key, (name, x, y, yaw, sc) in LT.items():
    nk.building(name, (x, y, 0), yaw, sc)
    nk.collider_box(x, y, CAT[name]["width"] * sc, CAT[name]["depth"] * sc, yaw)
    VOLUMES.append(footprint(key))


def lt_frame(key):
    """Frame in the model's own coordinates (front = -Y, x to the viewer's right), scaled."""
    name, x, y, yaw, sc = LT[key]
    F = frame((x, y, 0), yaw)
    return (lambda lx, ly, lz=0.0: F(lx * sc, ly * sc, lz * sc)), yaw, sc


def neon_board(key, cx, wall, z0, w, h, label, accent, style="neon_pink"):
    """Black neon-framed shop board mounted over a model's painted lettering."""
    F, yaw, sc = lt_frame(key)
    nk.box((w * sc, 0.12, h * sc), F(cx, wall, z0), "black", yaw=yaw, bevel=0.04)
    rect_outline(F, cx - w / 2, cx + w / 2, z0, z0 + h, wall - 0.1, accent, 0.06)
    nk.sign(label, tuple(F(cx, wall - 0.16, z0 + h / 2)), yaw, w * sc * 0.92, h * sc * 0.85, style=style)
    nk.bulbs([F(cx - w / 2, wall - 0.12, z0 - 0.14), F(cx + w / 2, wall - 0.12, z0 - 0.14)], spacing=0.4, r=0.06)


def townhouse_neon(key, c1, c2, blade=True):
    """Corner tubes, storey bands and a blade heart so a townhouse belongs to the Circuit."""
    F, yaw, sc = lt_frame(key)
    blue = LT[key][0] == "townhouse_blue"
    hw, wall, top = (2.74, -4.44, 11.6) if blue else (1.88, -3.48, 11.1)
    for sx in (-1, 1):
        line(F(sx * hw, wall, 2.2), F(sx * hw, wall, top), 0.055, c1, 5)
        nk.sphere(0.12, F(sx * hw, wall, top + 0.08), c2, seg=8, rings=6)
    line(F(-hw, wall - 0.02, 4.9), F(hw, wall - 0.02, 4.9), 0.045, c2, 5)
    if blade:
        line(F(hw - 0.3, wall, 8.3), F(hw - 0.3, wall - 1.3, 8.3), 0.05, "iron", 4)
        bx = frame(tuple(F(hw - 0.3, wall - 0.85, 0)), yaw + PI / 2)
        neon_heart(bx, 0, 0, 7.55, 1.15, mat=c2, r=0.08)


townhouse_neon("cafe_west", "neon_pink", "neon_violet")
townhouse_neon("cafe_east", "neon_violet", "neon_pink")
townhouse_neon("row_a", "neon_cyan", "neon_pink")
townhouse_neon("row_b", "neon_violet", "neon_gold")
townhouse_neon("infield_a", "neon_pink", "neon_violet", blade=False)
townhouse_neon("infield_b", "neon_cyan", "neon_pink", blade=False)
townhouse_neon("infield_c", "neon_violet", "neon_cyan", blade=False)
townhouse_neon("infield_d", "neon_pink", "neon_cyan", blade=False)
townhouse_neon("backdrop_b", "neon_cyan", "neon_violet", blade=False)

# Rask Wear: the harlequin house
F, yw, sc = lt_frame("riot_wear")
neon_board("riot_wear", 0.0, -4.45, 3.2, 5.7, 1.15, "Rask Wear", "neon_pink")
steps = [(3.44, 10.15), (3.44, 11.1), (2.74, 11.1), (2.74, 12.05), (2.04, 12.05), (2.04, 12.95), (1.34, 12.95),
         (1.34, 13.85), (0.64, 13.85), (0.64, 14.8)]
gable = [(-x, z) for x, z in steps] + steps[::-1]
for i in range(len(gable) - 1):
    line(F(gable[i][0], -4.02, gable[i][1]), F(gable[i + 1][0], -4.02, gable[i + 1][1]), 0.065, "neon_pink", 4)
for sx in (-1, 1):
    line(F(sx * 3.27, -4.2, 0.4), F(sx * 3.27, -4.2, 9.9), 0.055, "neon_violet", 5)
line(F(-3.45, -4.4, 10.05), F(3.45, -4.4, 10.05), 0.07, "neon_cyan", 5)
bolt(F, yw, 0, -3.9, 16.2, 1.0)
nk.mark("SHOP", "riot_wear", (78.2, 34.6, 0), yw, name="Rask Wear")
for s in (-1, 1):                       # jackets on dress stands
    q = F(s * 2.9, -4.9, 0)
    nk.cyl(0.05, 1.0, q, "chrome", seg=8)
    nk.box((0.65, 0.3, 0.8), q + V((0, 0, 0.95)), "plush_black", yaw=yw, bevel=0.13)
    nk.box((0.2, 0.32, 0.7), q + V((0.01, 0, 1.0)), "velvet_pink", yaw=yw)
    nk.sphere(0.15, q + V((0, 0, 1.95)), "chrome", seg=10, rings=6)
    nk.collider_circle(q.x, q.y, 0.42)

# Cartridge Heart: the turret corner shop
F, yw, sc = lt_frame("cartridge_heart")
neon_board("cartridge_heart", 0.25, -5.22, 2.45, 4.8, 1.05, "Cartridge Heart", "neon_cyan", "neon_cyan")
line(F(-4.82, -4.92, 6.85), F(1.9, -4.92, 6.85), 0.065, "neon_pink", 5)
line(F(-4.85, -5.05, 4.3), F(1.9, -5.05, 4.3), 0.06, "neon_cyan", 5)
line(F(-4.82, -4.76, 0.4), F(-4.82, -4.76, 6.8), 0.055, "neon_pink", 5)
for z, rr, m in ((8.5, 1.75, "neon_pink"), (4.35, 1.75, "neon_cyan")):
    nk.torus(rr * sc, 0.07, F(3.4, -3.45, z), m, seg=28, sides=5)
line(F(-1.4, 0.3, 10.9), F(-1.4, 0.3, 12.6), 0.07, "chrome")
neon_heart(F, -1.4, 0.3, 13.6, 2.4, mat="neon_pink", r=0.12)
nk.mark("SHOP", "cartridge_heart", (78.45, 48.0, 0), yw, name="Cartridge Heart")
for s in (-1, 1):                       # giant cartridges
    q = F(s * 4.2, -5.55, 0)
    nk.box((0.9, 0.35, 1.25), q, "velvet_purple", yaw=yw, bevel=0.08)
    nk.box((0.62, 0.04, 0.55), q + V((0.19, 0, 0.55)), SCR_P if s < 0 else SCR_B, yaw=yw)
    neon_heart(frame((q.x + 0.23, q.y, 0), yw), 0, 0, 0.85, 0.36, r=0.025)
    nk.collider_circle(q.x, q.y, 0.5)

# ------------------------------------------------------------------ Afterparty Noodles
yw = PI / 2
F = frame((74.6, 63.5, 0), yw)
lbox(F, yw, (10, 0.4, 3.9), 0, 5.6, 0, WALL2)
for s in (-1, 1):
    lbox(F, yw, (0.35, 5.8, 3.9), s * 5.0, 2.8, 0, WALL2)
    lcol(F, yw, s * 5.0, 2.8, 0.35, 5.8)
lbox(F, yw, (7.6, 0.9, 1.05), 0, 0.4, 0, "wood_dark", bevel=0.08)
lbox(F, yw, (8.0, 1.2, 0.1), 0, 0.3, 1.05, "chrome")
lbox(F, yw, (7.4, 0.06, 0.12), 0, -0.07, 0.5, "neon_gold")
lcol(F, yw, 0, 2.9, 10, 5.4)
lcol(F, yw, 0, 0.35, 8.0, 1.2)
lbox(F, yw, (9.2, 0.06, 2.2), 0, 5.35, 1.0, "window_warm")
for k in range(7):
    x = -3.6 + k * 1.2
    nk.cyl(0.26, 0.38, F(x, 2.0, 1.15), "chrome", seg=12)
    nk.cyl(0.29, 0.05, F(x, 2.0, 1.53), "iron", seg=12)
    lbox(F, yw, (0.7, 0.5, 1.1), x, 2.0, 0, GLOSS)
    nk.lathe([(0.1, 0), (0.22, 0.08), (0.26, 0.16)], F(x, 0.1, 1.16), "candy_red" if k % 2 else "candy_white", seg=10)
for k in range(9):                     # noren curtains and paper lanterns
    x = -4.0 + k * 1.0
    lbox(F, yw, (0.86, 0.04, 0.75), x, -0.1, 2.75, "velvet_red" if k % 2 else "velvet_purple")
for k in range(6):
    x = -4.0 + k * 1.6
    nk.sphere(0.34, F(x, -0.85, 3.05), "neon_pink" if k % 2 else "neon_gold", seg=10, rings=8, scale=(1, 1, 1.15))
    nk.cyl(0.16, 0.08, F(x, -0.85, 3.42), "iron", seg=8)
    line(F(x, -0.85, 3.48), F(x, -0.85, 3.8), 0.015, "iron", 3)
for s in (-1, 1):
    lbox(F, yw, (0.18, 0.18, 3.8), s * 4.7, -0.85, 0, STEEL)
    nk.collider_circle(*F(s * 4.7, -0.85).xy, 0.15)
lbox(F, yw, (10.4, 7.2, 0.28), 0, 2.4, 3.8, "roof_purple")
line(F(-5.2, -1.22, 3.94), F(5.2, -1.22, 3.94), 0.09, "neon_gold")
crown_board(F, yw, 7.6, 1.3, 4.15, -0.7, 0.55, GLOSS, "neon_gold", r=0.07)
nk.sign("Afterparty Noodles", tuple(F(0, -1.02, 4.95)), yw, 6.4, 1.1, style="neon_pink")
# giant bowl on the roof
nk.lathe([(0.35, 0), (1.15, 0.45), (1.35, 1.05), (1.25, 1.1)], F(2.8, 2.6, 4.1), "candy_red", seg=18)
nk.torus(1.35, 0.07, F(2.8, 2.6, 5.17), "neon_gold", seg=24, sides=5)
for k in range(3):
    nk.tube([F(2.4 + k * 0.4 + 0.2 * math.sin(j * 1.7), 2.6, 5.2 + j * 0.32) for j in range(6)], 0.05,
            "neon_cyan", sides=4)
for s in (-1, 1):
    line(F(2.8 + s * 0.15, 2.2, 5.0), F(2.8 + 1.6 + s * 0.35, 2.2, 6.9), 0.06, "gold")
nk.mark("STALL", "noodles", tuple(F(0, -1.5, 0)), yw, name="Afterparty Noodles")
nk.sign("Chili Night Noodles 9 · Sesame Cucumber 4 · Iced Barley 4", tuple(F(0, 5.28, 2.7)), yw, 7.5, 0.5,
        style="chalk")
nk.emitter("steam", tuple(F(-1.8, 0.6, 1.5)))
nk.emitter("steam", tuple(F(2.8, 2.6, 5.3)), scale=2.0)


# ------------------------------------------------------------------ Amp Sugar booth (faces south)
F = frame((106, 15.4, 0), 0.0)
lbox(F, 0, (6.0, 0.3, 3.2), 0, 2.2, 0, WALL)
for s in (-1, 1):
    lbox(F, 0, (0.3, 3.0, 3.2), s * 2.9, 0.85, 0, STEEL)
    line(F(s * 2.9, -0.68, 0.1), F(s * 2.9, -0.68, 3.2), 0.06, "neon_cyan")
    # amplifier stacks
    for z in (0.0, 0.95):
        lbox(F, 0, (0.95, 0.7, 0.92), s * 3.55, -0.2, z, "black", bevel=0.05)
        nk.torus(0.3, 0.05, F(s * 3.55, -0.57, z + 0.46), "neon_pink", seg=16, sides=4, rot=(PI / 2, 0, 0))
        nk.cyl(0.18, 0.06, F(s * 3.55, -0.57, z + 0.46), "chrome", seg=10, rot=(PI / 2, 0, 0))
    lcol(F, 0, s * 3.55, -0.2, 1.0, 0.75)
lbox(F, 0, (5.5, 0.7, 1.0), 0, -0.3, 0, GLOSS, bevel=0.1)
lbox(F, 0, (5.6, 0.85, 0.08), 0, -0.3, 1.0, "chrome")
lbox(F, 0, (5.3, 0.05, 0.1), 0, -0.68, 0.55, "neon_cyan")
lbox(F, 0, (5.4, 0.05, 1.8), 0, 2.02, 1.1, SCR_P)
for k in range(10):                    # candy jars
    x = -2.3 + k * 0.51
    m = ["candy_red", "candy_mint", "neon_gold", "velvet_pink"][k % 4]
    nk.cyl(0.17, 0.36, F(x, -0.2, 1.08), m, seg=10)
    nk.cyl(0.19, 0.07, F(x, -0.2, 1.44), "gold", seg=10)
lbox(F, 0, (6.6, 3.9, 0.22), 0, 0.7, 3.2, "roof_purple")
nk.bulbs([F(-3.3, -1.28, 3.25), F(3.3, -1.28, 3.25)], spacing=0.4, r=0.065)
crown_board(F, 0, 4.8, 0.9, 3.5, -0.6, 0.6, GLOSS, "neon_cyan", r=0.07)
nk.sign("Amp Sugar", tuple(F(0, -0.92, 4.15)), 0, 3.8, 0.9, style="neon_cyan")
for s in (-1, 1):                      # lollipops
    line(F(s * 2.9, -0.4, 3.4), F(s * 2.9, -0.4, 4.5), 0.06, "candy_white")
    for rr, m in ((0.55, "neon_pink"), (0.36, "candy_white"), (0.18, "neon_violet")):
        nk.torus(rr, 0.1, F(s * 2.9, -0.4, 5.05), m, seg=20, sides=5, rot=(PI / 2, 0, 0))
lcol(F, 0, 0, 0.85, 6.1, 3.1)
nk.mark("STALL", "amp_sugar", (106, 13.0, 0), 0.0, name="Amp Sugar")

# ------------------------------------------------------------------ Love Byte Cafe (faces north)
yw = PI
F, _, _ = lt_frame("love_byte")        # model coordinates: porch front at y -5.5, ridge at z 11.45
for z, wall, m in ((5.75, -5.72, "neon_pink"), (3.08, -5.66, "neon_cyan")):
    line(F(-5.9, wall, z), F(6.0, wall, z), 0.07, m, 5)
nk.bulbs([F(-5.8, -5.66, 2.92), F(5.9, -5.66, 2.92)], spacing=0.45, r=0.06)
for sx in (-5.9, 6.05):                # neon barge boards and corner posts
    nk.tube([F(sx, -5.5, 5.85), F(sx, 0.0, 11.5), F(sx, 5.5, 5.85)], 0.08, "neon_violet", sides=5)
    line(F(sx, -5.5, 0.4), F(sx, -5.5, 5.7), 0.06, "neon_pink", 5)
line(F(-5.9, 0.0, 11.52), F(6.05, 0.0, 11.52), 0.09, "neon_pink", 5)
# order counter in front of the porch
nk.box((3.2, 0.55, 1.02), (86, -18.4, 0), GLOSS, bevel=0.1)
nk.box((3.4, 0.68, 0.08), (86, -18.4, 1.02), "marble")
G = frame((86, -18.4, 0), yw)
neon_heart(G, 0, -0.31, 0.55, 0.65, r=0.04)
line(G(-1.5, -0.3, 0.14), G(1.5, -0.3, 0.14), 0.035, "neon_pink", 4)
for s in (-1, 1):
    nk.lathe([(0.16, 0), (0.2, 0.08), (0.05, 0.15), (0.04, 0.32), (0.18, 0.46), (0.16, 0.56)], G(s * 1.2, 0, 1.1),
             "chrome", seg=12)
nk.box((0.5, 0.4, 0.44), G(0.45, 0.05, 1.1), "chrome", yaw=yw, bevel=0.07)
nk.collider_box(86, -18.4, 3.4, 0.7)
# the sign stands on the porch eave; from here local y = 0 is the sign plane
F = frame((86, -18.6, 0), yw)
for s in (-1, 1):
    line(F(s * 3.4, 0.1, 6.3), F(s * 3.4, 1.7, 7.3), 0.08, "iron")
    line(F(s * 3.4, 0.1, 8.4), F(s * 3.4, 2.4, 8.8), 0.08, "iron")
# the big script sign with the neon cat
nk.box((8.8, 0.22, 2.8), F(0, 0.0, 6.0), "black", yaw=yw, bevel=0.1)
rect_outline(F, -4.4, 4.4, 6.0, 8.8, -0.16, "neon_pink", 0.1)
rect_outline(F, -4.17, 4.17, 6.22, 8.58, -0.16, "neon_violet", 0.045)
nk.sign("Love Byte Cafe", tuple(F(0, -0.4, 7.4)), yw, 7.8, 2.1, style="neon_pink", sub="open till the last bad idea")
# cat head: outline with ears, face, whiskers
CZ = 10.4
head = []
for deg in range(0, 360, 10):
    a = math.radians(deg)
    if deg in (50, 60, 70, 110, 120, 130):
        continue
    head.append((1.9 * math.cos(a), CZ + 1.45 * math.sin(a)))
    if deg == 40:
        head += [(1.55, CZ + 2.3), (0.55, CZ + 1.43)]
    if deg == 100:
        head += [(-0.55, CZ + 1.43), (-1.55, CZ + 2.3)]
nk.extrude([(x, z - CZ) for x, z in head], 0.12, F(0, 0.14, CZ), "black", yaw=yw, rot=(PI / 2, 0, 0))
nk.tube([F(x, -0.08, z) for x, z in head], 0.11, "neon_pink", sides=6, closed=True)
for s in (-1, 1):
    nk.tube([F(s * 0.75 + 0.32 * math.cos(a), -0.1, CZ + 0.1 + 0.3 * math.sin(a))
             for a in [PI * k / 8 for k in range(9)]], 0.08, "neon_cyan", sides=5)
    for dz, tip in ((0.0, 0.28), (-0.32, 0.0), (-0.62, -0.3)):
        line(F(s * 1.35, -0.12, CZ - 0.25 + dz * 0.6), F(s * 2.75, -0.12, CZ - 0.25 + tip), 0.055, "neon_violet")
    nk.sphere(0.13, F(s * 1.05, -0.08, CZ - 0.28), "neon_pink", seg=8, rings=6, scale=(1.5, 0.5, 0.8))
neon_heart(F, 0, -0.11, CZ - 0.18, 0.4, mat="neon_gold", r=0.05)
nk.tube([F(x, -0.1, CZ - 0.5 - dz) for x, dz in ((-0.5, 0), (-0.25, 0.18), (0, 0.02), (0.25, 0.18), (0.5, 0))],
        0.06, "neon_cyan", sides=5)
nk.mark("STALL", "love_byte", (86, -17.35, 0), yw, name="Love Byte Cafe")
nk.sign("LOVE BYTE: COCOA WITH A MEMORY.", (89.4, -18.62, 3.45), yw, 4.8, 0.42, style="neon_cyan")
for dx in (-0.75, 0.75):
    line((89.2 + dx, -18.0, 0), (89.2 + dx * 0.9, -18.15, 1.75), 0.045, "gold")
nk.box((1.75, 0.08, 1.0), (89.2, -18.17, 0.65), "black", bevel=0.03)
rect_outline(frame((89.2, -18.17, 0), yw), -0.9, 0.9, 0.62, 1.68, -0.06, "neon_pink", 0.03)
nk.sign("Neon Latte 6 · Heartbeat Shortcake 7 · Electric Citrus 6", (89.2, -18.09, 1.15), yw, 1.65, 0.85,
        style="chalk")
nk.collider_box(89.2, -18.1, 1.8, 0.3)
nk.emitter("steam", (85.5, -18.4, 1.7))

# patio: kit tables and chairs, glowing table lanterns on pedestals, rail, string lights
for tx, ty in ((79, -16.2), (82.6, -12.4), (78.6, -8.4), (92.8, -16.2), (89.6, -11.8), (93.4, -8.0), (82.4, -5.8)):
    prop("cafe_table", tx, ty)
    a0 = rnd.random() * math.tau
    for k in range(3):
        a = a0 + k * math.tau / 3
        cx, cy = tx + 0.9 * math.cos(a), ty + 0.9 * math.sin(a)
        prop("cafe_chair", cx, cy, yaw_to(tx - cx, ty - cy), col=0)
posts = [(76.8, -19.4), (76.8, -10), (76.8, -2.6), (83.4, -2.6), (95.6, -2.6), (95.6, -10), (95.6, -19.4)]
for x, y in posts:
    nk.cyl(0.09, 3.7, (x, y, 0), "iron", seg=8)
    nk.sphere(0.2, (x, y, 3.82), "neon_pink", seg=8, rings=6)
    nk.collider_circle(x, y, 0.15)


def swag(a, b, sag=0.7, spacing=0.55, mat="bulb"):
    a, b = V(a), V(b)
    pts = [a.lerp(b, k / 10) - V((0, 0, sag * math.sin(PI * k / 10))) for k in range(11)]
    nk.tube(pts, 0.012, "iron", sides=3)
    nk.bulbs(pts, spacing=spacing, r=0.065, mat=mat)


for (ax, ay), (bx, by) in zip(posts, posts[1:]):
    swag((ax, ay, 3.65), (bx, by, 3.65), 0.55)
swag((76.8, -10, 3.65), (95.6, -10, 3.65), 0.9)
for y0, y1 in ((-19.4, -13.5), (-10.5, -3.0)):
    for x in (76.8, 95.6):
        line((x, y0, 0.9), (x, y1, 0.9), 0.05, "gold")
        line((x, y0, 0.45), (x, y1, 0.45), 0.035, "neon_pink", 4)
        for k in range(5):
            nk.cyl(0.04, 0.9, (x, y0 + (y1 - y0) * k / 4, 0), "iron", seg=6)
        nk.collider_box(x, (y0 + y1) / 2, 0.2, y1 - y0)
for x in (78.2, 93.9):
    prop("planter", x, -19.4)
prop("tree_blossom", 73, -8)
prop("tree_blossom", 73, -18)
prop("flower_urn", 81.3, -18.1)
prop("flower_urn", 91.0, -18.1)


# ------------------------------------------------------------------ arcade hall (open to the north)
AX0, AX1, AY0, AY1, AH = 100.0, 128.0, -29.0, -10.0, 6.4
ground(AX0, AX1, AY0, AY1, 0.04, GLOSS)
for k in range(1, 14):
    nk.box((0.06, AY1 - AY0, 0.012), (AX0 + k * 2, (AY0 + AY1) / 2, 0.04), "neon_violet" if k % 2 else "neon_cyan")
nk.box((AX1 - AX0, 0.4, AH), (114, AY0, 0), WALL)
nk.collider_box(114, AY0, 28, 0.45)
for x in (AX0, AX1):
    nk.box((0.4, AY1 - AY0, AH), (x, (AY0 + AY1) / 2, 0), WALL)
    nk.collider_box(x, (AY0 + AY1) / 2, 0.45, AY1 - AY0)
    for z in (0.9, 3.0, 5.2):
        out = x - 0.24 if x == AX0 else x + 0.24
        nk.box((0.08, AY1 - AY0 - 1, 0.09), (out, (AY0 + AY1) / 2, z), "neon_pink" if z != 3.0 else "neon_cyan")
for x in (100.3, 107.2, 120.8, 127.7):
    nk.box((0.55, 0.55, AH), (x, AY1, 0), STEEL, bevel=0.1)
    for z in (0.8, 1.9, 3.0, 4.1):
        nk.box((0.65, 0.65, 0.1), (x, AY1, z), "neon_pink")
    nk.collider_circle(x, AY1, 0.38)
nk.box((AX1 - AX0 + 0.8, AY1 - AY0 + 0.8, 0.35), (114, (AY0 + AY1) / 2, AH), "roof_purple")
nk.box((AX1 - AX0 + 0.9, 0.5, 1.3), (114, AY1 + 0.15, 5.1), GLOSS)
F = frame((114, AY1 + 0.45, 0), PI)
rect_outline(F, -14.2, 14.2, 5.15, 6.35, -0.02, "neon_pink", 0.08)
nk.bulbs([F(-14, -0.06, 5.02), F(14, -0.06, 5.02)], spacing=0.55, r=0.08)
nk.bulbs([F(-14.4, -0.3, 6.82), F(14.4, -0.3, 6.82)], spacing=0.55, r=0.08)
crown_board(F, PI, 12.0, 2.0, 6.7, 0.2, 1.4, GLOSS, "neon_cyan")
nk.sign("PIXEL PARLOUR", tuple(F(0, -0.1, 8.1)), PI, 10, 1.9, style="neon_cyan", sub="arcade")
nk.sign("RACK THE SCORE. A STOP OUTRANKS IT.", tuple(F(0, -0.06, 5.75)), PI, 12, 0.7, style="neon_pink")
for s in (-1, 1):
    bolt(F, PI, s * 7.6, 0.1, 8.0, 1.2, "neon_gold")
    star(F, PI, s * 10.0, 0.0, 7.7, 0.8, "neon_pink")
    star(F, PI, s * 12.2, 0.0, 7.4, 0.55, "neon_violet")
for k in range(7):                     # ceiling light bars
    x = 102 + k * 4
    nk.box((0.16, AY1 - AY0 - 2, 0.1), (x, (AY0 + AY1) / 2, AH - 0.14), "neon_pink" if k % 2 else "neon_violet")
for k in range(13):                    # back wall pixel panels
    x = 101.5 + k * 2.08
    nk.box((1.5, 0.08, 2.1), (x, AY0 + 0.25, 3.0), SCR_B if k % 3 else SCR_P)
    neon_heart(frame((x, AY0 + 0.34, 0), PI), 0, 0, 4.05, 0.9, mat="neon_pink" if k % 3 else "neon_cyan", r=0.04)


def cabinet(x, y, yaw, i):
    F = frame((x, y, 0), yaw)
    body = ["velvet_purple", "black", STEEL][i % 3]
    glow = ["neon_pink", "neon_cyan", "neon_violet", "neon_gold"][i % 4]
    lbox(F, yaw, (0.95, 0.75, 1.0), 0, 0, 0, body, bevel=0.05)
    lbox(F, yaw, (0.95, 0.4, 0.95), 0, 0.18, 1.0, body)
    nk.add([F(-0.4, -0.2, 1.14), F(0.4, -0.2, 1.14), F(0.4, -0.01, 1.86), F(-0.4, -0.01, 1.86)], [[0, 1, 2, 3]],
           SCR_B if (i * 7) % 3 else SCR_P)
    lbox(F, yaw, (0.95, 0.4, 0.09), 0, -0.3, 1.0, "chrome")
    for k, m in enumerate(("neon_pink", "neon_cyan", "neon_gold")):
        nk.cyl(0.04, 0.04, F(0.02 + k * 0.13, -0.36, 1.09), m, seg=6)
    nk.cyl(0.02, 0.14, F(-0.24, -0.36, 1.09), "chrome", seg=5)
    nk.sphere(0.05, F(-0.24, -0.36, 1.26), "candy_red", seg=6, rings=4)
    lbox(F, yaw, (0.95, 0.5, 0.32), 0, 0.12, 1.95, glow)
    for s in (-1, 1):
        line(F(s * 0.49, -0.39, 0.1), F(s * 0.49, -0.39, 0.98), 0.025, glow, 4)


i = 0
for k in range(21):                    # back row
    cabinet(101.4 + k * 1.2, -27.9, PI, i)
    i += 1
nk.collider_box(113.4, -27.9, 25.2, 0.85)
for ix in (111.2, 117.0):              # two back-to-back islands
    for k in range(6):
        cabinet(ix - 0.4, -23.6 + k * 1.15, -PI / 2, i)
        cabinet(ix + 0.4, -23.6 + k * 1.15, PI / 2, i + 1)
        i += 2
    nk.collider_box(ix, -20.7, 1.65, 6.9)
    nk.box((0.2, 7.0, 0.15), (ix, -20.7, 2.35), "neon_gold")
for k in range(8):                     # west wall row
    cabinet(100.75, -25.5 + k * 1.2, PI / 2, i)
    i += 1
nk.collider_box(100.75, -21.3, 0.85, 9.4)


def plush(x, y, z, i):
    m = ["plush_pink", "cloth_white", "velvet_pink", "candy_mint", "wisteria", "plush_black"][i % 6]
    nk.sphere(0.16, (x, y, z + 0.14), m, seg=7, rings=5)
    nk.sphere(0.12, (x, y, z + 0.36), m, seg=7, rings=5)
    for s in (-1, 1):
        nk.cyl(0.05, 0.13, (x + s * 0.08, y, z + 0.43), m, seg=4, r2=0, smooth=False)


def claw_machine(x, y, yaw, i, claw_group=None):
    F = frame((x, y, 0), yaw)
    accent = ["neon_pink", "neon_cyan", "neon_violet"][i % 3]
    lbox(F, yaw, (1.45, 1.25, 0.95), 0, 0, 0, "velvet_pink" if i % 2 == 0 else "velvet_purple", bevel=0.08)
    lbox(F, yaw, (0.5, 0.06, 0.34), -0.3, -0.63, 0.18, "black")
    lbox(F, yaw, (0.55, 0.3, 0.1), 0.32, -0.68, 0.82, "chrome")
    nk.sphere(0.07, F(0.18, -0.72, 1.0), "candy_red", seg=8, rings=6)
    nk.cyl(0.08, 0.05, F(0.46, -0.72, 0.92), "neon_gold", seg=10)
    neon_heart(F, -0.3, -0.66, 0.68, 0.34, mat=accent, r=0.025)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lbox(F, yaw, (0.09, 0.09, 1.35), sx * 0.66, sy * 0.56, 0.95, "chrome")
            line(F(sx * 0.73, sy * 0.63, 0.95), F(sx * 0.73, sy * 0.63, 2.3), 0.022, accent, 4)
    for a, b in (((-0.66, -0.57), (0.66, -0.57)), ((0.66, -0.57), (0.66, 0.57)), ((-0.66, 0.57), (-0.66, -0.57))):
        nk.quad(F(a[0], a[1], 0.97), F(b[0], b[1], 0.97), F(b[0], b[1], 2.28), F(a[0], a[1], 2.28), GLASS)
    lbox(F, yaw, (1.3, 0.05, 1.3), 0, 0.57, 0.98, SCR_P if i % 2 else SCR_B)
    lbox(F, yaw, (1.45, 1.25, 0.42), 0, 0, 2.3, "black", bevel=0.08)
    lbox(F, yaw, (1.2, 0.05, 0.26), 0, -0.64, 2.38, accent)
    nk.bulbs([F(-0.7, -0.65, 2.74), F(0.7, -0.65, 2.74)], spacing=0.28, r=0.05)
    for k in range(11):
        p = F(-0.45 + (k % 4) * 0.3 + rnd.uniform(-0.05, 0.05), -0.32 + (k // 4) * 0.3, 0.96)
        plush(p.x, p.y, p.z + (0.12 if k > 7 else 0), k + i)
    top = F(0.1, 0, 2.28)
    c = V((top.x, top.y, 1.72))
    line(top, c, 0.018, "chrome", 4, claw_group)
    nk.sphere(0.08, c, "chrome", seg=8, rings=6, group=claw_group)
    for k in range(3):
        a = k * math.tau / 3
        nk.tube([c, c + V((0.14 * math.cos(a), 0.14 * math.sin(a), -0.07)),
                 c + V((0.08 * math.cos(a), 0.08 * math.sin(a), -0.2))], 0.017, "chrome", sides=4, group=claw_group)
    nk.collider_box(x, y, 1.55, 1.4, yaw)


sway = nk.group("sway_claw", (104.9, -13.8, 2.28))
for k, x in enumerate((101.9, 104.8, 107.0)):
    claw_machine(x if k != 2 else 108.9, -13.8, PI, k, claw_group=sway if k == 1 else None)
claw_machine(111.0, -13.8, PI, 3)
nk.mark("GAME", "claw", (104.8, -12.1, 0), PI, name="Heart Claw")
nk.sign("Heart Claw", (104.8, -12.95, 3.1), PI, 3.2, 0.6, style="neon_pink", sub="claw")
# two plush claw machines outside the arcade, by the boulevard
claw_machine(98.4, -6.6, -PI / 2, 4)
claw_machine(98.4, -9.0, -PI / 2, 5)

# rhythm game: twin screen, speakers, glowing dance pad
yw = PI
F = frame((123.8, -19.0, 0), yw)
lbox(F, yw, (4.4, 0.8, 0.9), 0, 0, 0, "black", bevel=0.08)
lbox(F, yw, (4.0, 0.35, 2.9), 0, 0.2, 0.9, GLOSS)
lbox(F, yw, (3.5, 0.06, 2.1), 0, -0.01, 1.2, SCR_B)
rect_outline(F, -1.8, 1.8, 1.15, 3.35, -0.07, "neon_pink", 0.06)
for k in range(4):
    x = -1.15 + k * 0.77
    for j in range(3):
        z = 1.4 + j * 0.62 + (k % 2) * 0.25
        star(F, yw, x, -0.05, z, 0.17, ["neon_pink", "neon_cyan", "neon_gold", "neon_violet"][k])
for s in (-1, 1):
    lbox(F, yw, (0.75, 0.7, 3.2), s * 2.55, 0, 0, "velvet_purple", bevel=0.1)
    for z in (0.8, 1.7, 2.6):
        nk.torus(0.24, 0.05, F(s * 2.55, -0.37, z), "neon_cyan", seg=14, sides=4, rot=(PI / 2, 0, 0))
crown_board(F, yw, 4.6, 0.8, 3.9, -0.1, 0.5, GLOSS, "neon_gold", r=0.06)
nk.sign("DOWNBEAT", tuple(F(0, -0.42, 4.5)), yw, 3.8, 0.8, style="neon_cyan", sub="rhythm")
lcol(F, yw, 0, 0.0, 5.9, 0.9)
lbox(F, yw, (3.6, 2.8, 0.06), 0, -2.9, 0.0, "chrome")
pad = ["neon_pink", GLOSS, "neon_cyan", GLOSS, "neon_gold", GLOSS, "neon_violet", GLOSS, "neon_pink"]
for k in range(9):
    lbox(F, yw, (1.0, 0.78, 0.03), -1.1 + (k % 3) * 1.1, -3.76 + (k // 3) * 0.86, 0.05, pad[k])
for s in (-1, 1):
    nk.tube([F(s * 1.8, -1.55, 0), F(s * 1.8, -1.55, 1.05), F(s * 1.8, -2.6, 1.05), F(s * 1.8, -2.6, 0)],
            0.05, "chrome", sides=6)
    lcol(F, yw, s * 1.82, -2.08, 0.14, 1.15)
nk.mark("GAME", "rhythm", (123.8, -16.0, 0), PI, name="Downbeat")

# ------------------------------------------------------------------ soundcheck stage (faces west)
SX0, SX1, SY0, SY1, SZ = 117.8, 128.0, -7.0, 11.0, 1.2
nk.box((SX1 - SX0, SY1 - SY0, SZ - 0.08), ((SX0 + SX1) / 2, 2, 0), WALL)
nk.box((SX1 - SX0 + 0.2, SY1 - SY0 + 0.2, 0.08), ((SX0 + SX1) / 2, 2, SZ - 0.08), GLOSS)
nk.collider_box((SX0 + SX1) / 2, 2, SX1 - SX0 + 0.3, SY1 - SY0 + 0.3)
for z, m in ((0.2, "neon_violet"), (0.65, "neon_pink"), (1.12, "neon_cyan")):
    nk.box((0.08, 18.2, 0.07), (SX0 - 0.05, 2, z), m)
for k in range(19):
    nk.sphere(0.11, (SX0 + 0.25, SY0 + k, SZ + 0.06), "bulb", seg=6, rings=4)
for rr, m in ((2.0, "neon_pink"), (1.55, "neon_violet")):
    nk.disc(rr, (120.2, 2, SZ + 0.015), m, seg=32, inner=rr - 0.1)
yw = -PI / 2
F = frame((127.4, 2, 0), yw)           # backdrop; local -Y = west
lbox(F, yw, (18.4, 0.5, 10.4), 0, 0.2, 0, GLOSS)
for k in range(10):
    x = -9 + k * 2.0
    line(F(x, -0.08, SZ), F(x, -0.08, 10.3), 0.05, "neon_violet" if k % 2 else "neon_pink", 4)
lbox(F, yw, (9.0, 0.3, 5.8), 0, -0.2, 3.5, "black", bevel=0.1)
rect_outline(F, -4.5, 4.5, 3.5, 9.3, -0.4, "neon_pink", 0.12)
nk.billboard("poster_roxy", tuple(F(0, -0.5, 6.4)), yw, 8.2, 5.2)
for s in (-1, 1):
    bolt(F, yw, s * 6.3, -0.2, 6.6, 2.0, "neon_pink" if s < 0 else "neon_cyan")
    star(F, yw, s * 7.9, -0.15, 8.7, 0.7, "neon_gold")
    star(F, yw, s * 7.4, -0.15, 4.0, 0.45, "neon_violet")
    # speaker stacks
    for j, (w, h) in enumerate(((2.2, 1.5), (2.0, 1.4), (1.6, 0.9))):
        z = SZ + (0, 1.52, 2.94)[j]
        lbox(F, yw, (w, 1.1, h), s * 7.6, -1.6, z, "black", bevel=0.08)
        for xx in ((-0.5, 0.5) if j < 2 else (0.0,)):
            nk.torus(min(0.42, h * 0.32), 0.06, F(s * 7.6 + xx, -2.17, z + h / 2), "neon_violet", seg=18, sides=4,
                     rot=(PI / 2, 0, 0), yaw=yw)
            nk.cyl(0.2, 0.08, F(s * 7.6 + xx, -2.14, z + h / 2), "chrome", seg=10, yaw=yw, rot=(PI / 2, 0, 0))
    # front truss towers
    for dx in (0.0, 0.55):
        for dy in (0.0, 0.55):
            line(F(s * (8.9 + dx * s * 0), -8.4 + dy, 0) + V((0, s * dx, 0)),
                 F(s * 8.9, -8.4 + dy, 9.8) + V((0, s * dx, 0)), 0.06, "chrome", 4)
    for k in range(9):
        a = F(s * 8.9, -8.4, k * 1.09)
        b = F(s * 8.9, -7.85, (k + 1) * 1.09)
        line(a, b, 0.035, "chrome", 3)
    nk.collider_circle(*F(s * 8.9, -8.2).xy, 0.55)
for z in (9.4, 10.0):                   # overhead truss
    line(F(-9.2, -8.1, z), F(9.2, -8.1, z), 0.08, "chrome", 5)
for k in range(24):
    line(F(-9.2 + k * 0.766, -8.1, 9.4), F(-9.2 + (k + 1) * 0.766, -8.1, 10.0), 0.035, "chrome", 3)
for k in range(9):                      # spotlights
    x = -8 + k * 2
    nk.cyl(0.3, 0.5, F(x, -8.1, 8.8), "iron", seg=10, r2=0.16)
    nk.cyl(0.24, 0.04, F(x, -8.1, 8.77), ["neon_pink", "neon_cyan", "neon_gold"][k % 3], seg=12)
crown_board(F, yw, 11.0, 1.7, 10.1, -8.1, 1.0, GLOSS, "neon_pink")
nk.sign("Soundcheck for One City", tuple(F(0, -8.45, 11.15)), yw, 9.4, 1.5, style="neon_pink", sub="skyline on the call sheet")
nk.sign("GOGGLES DOWN: SHE TAKES THE FIRST BEAT.", tuple(F(0, -0.3, 2.75)), yw, 7, 0.55, style="neon_cyan")
# drum kit, mic stand, monitors
D = frame((124.6, 4.6, SZ), yw)
nk.cyl(0.55, 0.45, D(0, 0.22, 0.58), "velvet_pink", seg=18, yaw=yw, rot=(PI / 2, 0, 0))
nk.torus(0.55, 0.05, D(0, -0.24, 0.58), "neon_pink", seg=20, sides=5, rot=(PI / 2, 0, 0), yaw=yw)
neon_heart(D, 0, -0.27, 0.58, 0.55, mat="neon_cyan", r=0.03)
for x, y, z, r in ((-0.7, 0.1, 0.7, 0.28), (0.7, 0.1, 0.7, 0.3), (-0.3, 0.1, 1.12, 0.22), (0.3, 0.1, 1.12, 0.22)):
    nk.cyl(r, 0.28, D(x, y, z), "velvet_purple", seg=14)
    nk.cyl(r + 0.02, 0.03, D(x, y, z + 0.28), "chrome", seg=14)
for x, z in ((-1.2, 1.35), (1.2, 1.5)):
    line(D(x, 0.2, 0), D(x, 0.2, z), 0.025, "chrome")
    nk.cyl(0.34, 0.025, D(x, 0.2, z), "gold", seg=16)
line((119.4, 2.35, SZ), (119.4, 2.35, SZ + 1.45), 0.03, "chrome")
nk.sphere(0.09, (119.4, 2.35, SZ + 1.52), "neon_pink", seg=8, rings=6)
nk.cyl(0.25, 0.04, (119.4, 2.35, SZ), "iron", seg=10)
for yy in (-2.5, 6.5):
    nk.box((0.6, 1.1, 0.4), (118.5, yy, SZ), "black", yaw=0, rot=(0, -0.35, 0))
nk.mark("STAGE", "soundcheck", (120.2, 2, SZ), -PI / 2, name="Soundcheck for One City")
nk.mark("SHOW", "soundcheck", (109.5, 2, 0), PI / 2, name="Soundcheck for One City")
nk.emitter("smoke", (118.8, -4, SZ), rate=0.5)
nk.emitter("smoke", (118.8, 8, SZ), rate=0.5)
nk.emitter("sparkle", (121, 2, 6), radius=7)


# ------------------------------------------------------------------ entrance arch
yw = -PI / 2
F = frame((72, 6, 0), yw)              # local -Y = west (front); local +X = south
for s in (-1, 1):
    x = s * 7.4
    lbox(F, yw, (2.3, 2.3, 0.7), x, 0, 0, GLOSS, bevel=0.15)
    lbox(F, yw, (2.4, 2.4, 0.1), x, 0, 0.7, "gold")
    for dx in (-0.75, 0.75):
        for dy in (-0.75, 0.75):
            lbox(F, yw, (0.24, 0.24, 11.2), x + dx, dy, 0.8, STEEL)
            line(F(x + dx * 1.22, dy * 1.22, 0.9), F(x + dx * 1.22, dy * 1.22, 11.8), 0.055,
                 "neon_pink" if dx * s < 0 else "neon_violet")
    lbox(F, yw, (1.2, 1.2, 10.6), x, 0, 0.8, GLOSS)
    for k in range(9):                  # lit slot windows up each pylon
        for dy in (-0.62, 0.62):
            lbox(F, yw, (0.55, 0.05, 0.62), x, dy, 1.4 + k * 1.12, WIN if k % 3 else "window_violet")
    for z in (3.9, 7.6, 11.9):
        lbox(F, yw, (2.05, 2.05, 0.22), x, 0, z, "chrome")
        lbox(F, yw, (2.15, 2.15, 0.07), x, 0, z + 0.08, "neon_pink")
    nk.cyl(0.85, 2.6, F(x, 0, 12.1), "roof_purple", seg=8, r2=0, smooth=False)
    line(F(x, 0, 14.5), F(x, 0, 16.2), 0.05, "gold")
    nk.sphere(0.28, F(x, 0, 16.3), "neon_pink", seg=10, rings=8)
    nk.torus(1.15, 0.08, F(x, 0, 12.7), "neon_violet", seg=28, sides=5)
    lcol(F, yw, x, 0, 2.35, 2.35)
    # hanging purple banners on the pylons
    for dy in (-1.26, 1.26):
        lbox(F, yw, (1.15, 0.05, 3.3), x, dy, 4.3, "velvet_purple")
        face = dy * 1.04
        neon_heart(F, x, face, 6.3, 0.7, r=0.035)
        line(F(x - 0.58, face, 4.3), F(x - 0.58, face, 7.6), 0.03, "gold", 4)
        line(F(x + 0.58, face, 4.3), F(x + 0.58, face, 7.6), 0.03, "gold", 4)
# lintel arch
for zoff, rr, m in ((0.0, 0.26, STEEL), (-0.38, 0.09, "neon_cyan"), (0.36, 0.09, "neon_pink")):
    pts = [F(-6.4 + 12.8 * k / 24, 0, 5.4 + 1.55 * math.sin(PI * k / 24) + zoff) for k in range(25)]
    nk.tube(pts, rr, m, sides=6)
for k in range(1, 24, 2):
    z = 5.4 + 1.55 * math.sin(PI * k / 24)
    nk.sphere(0.11, F(-6.4 + 12.8 * k / 24, -0.35, z), "bulb", seg=6, rings=4)
crown_board(F, yw, 12.6, 3.3, 7.3, 0, 2.1, GLOSS, "neon_pink", depth=0.6, r=0.17)
nk.sign("VELVET CIRCUIT", tuple(F(0, -0.45, 9.15)), yw, 11.2, 3.0, style="neon_pink", sub="NOCTURNE")
nk.sign("VELVET CIRCUIT", tuple(F(0, 0.45, 9.15)), PI / 2, 11.2, 3.0, style="neon_pink", sub="encore's running on star time")
nk.sign("NEON UNDERQUOTES THE GAP. LOOK BOTH WAYS.", tuple(F(0, -0.45, 7.55)), yw, 9.5, 0.5, style="neon_cyan")
rim = [(-6.3, 7.3), (6.3, 7.3)] + [(6.3 * math.cos(PI * i / 18), 10.6 + 2.1 * math.sin(PI * i / 18))
                                   for i in range(19)]
nk.tube([F(x, 0.36, z) for x, z in rim + rim[:1]], 0.14, "neon_pink", sides=5)     # back-face neon rim
# city skyline crown (the castle silhouette from the park crest)
heights = [0.7, 1.3, 0.9, 1.9, 1.4, 2.7, 1.5, 2.0, 1.0, 1.4, 0.8]
for k, h in enumerate(heights):
    x = -4.0 + k * 0.8
    base = 10.6 + 2.1 * math.sqrt(max(0.0, 1 - (x / 6.3) ** 2)) - 0.1
    lbox(F, yw, (0.62, 0.35, h), x, 0, base, "velvet_purple")
    nk.cyl(0.4, 0.75, F(x, 0, base + h), "neon_violet", seg=4, r2=0, smooth=False)
    for j in range(int(h / 0.42)):
        for dy in (-0.19, 0.19):
            lbox(F, yw, (0.16, 0.04, 0.2), x, dy, base + 0.15 + j * 0.42, "window_warm")
for s in (-1, 1):
    neon_heart(F, s * 5.35, -0.45, 12.9, 1.5, mat="neon_violet", r=0.08)
# side screens flanking the gate
x = 12.4
for dx in (-1.7, 1.7):
    lbox(F, yw, (0.28, 0.28, 3.0), x + dx, 0, 0, STEEL)
    nk.collider_circle(*F(x + dx, 0).xy, 0.25)
lbox(F, yw, (4.4, 0.35, 5.8), x, 0.15, 2.6, "black", bevel=0.1)
rect_outline(F, x - 2.2, x + 2.2, 2.6, 8.4, -0.08, "neon_cyan", 0.1)
nk.billboard("poster_indigo", tuple(F(x, -0.18, 5.5)), yw, 3.8, 5.2)
nk.sign("YOUR SAY-SO CUTS THE POWER.", tuple(F(x, -0.18, 2.2)), yw, 4.2, 0.5, style="neon_cyan")
# matching sign totem on the north side
x = -11.8
lbox(F, yw, (0.45, 0.45, 8.6), x, 0, 0, STEEL, bevel=0.1)
nk.collider_circle(*F(x, 0).xy, 0.4)
for z, rr, m in ((8.9, 1.35, "neon_pink"), (8.9, 0.95, "neon_violet")):
    nk.torus(rr, 0.1, F(x, 0, z), m, seg=28, sides=5, rot=(PI / 2, 0, 0), yaw=yw)
neon_heart(F, x, -0.05, 8.9, 1.4, mat="neon_gold", r=0.08)
for k, (txt, z) in enumerate((("Love Byte", 6.4), ("Heartbreaker", 5.5), ("Soundcheck", 4.6), ("Arcade", 3.7))):
    lbox(F, yw, (2.7, 0.18, 0.72), x, -0.3, z - 0.36, "black")
    rect_outline(F, x - 1.35, x + 1.35, z - 0.36, z + 0.36, -0.4, "neon_pink" if k % 2 else "neon_cyan", 0.04)
    nk.sign(txt, tuple(F(x, -0.5, z)), yw, 2.5, 0.62, style="neon_pink" if k % 2 else "neon_cyan")

# ------------------------------------------------------------------ boulevard dressing
for x in (80.5, 90.5, 101.0):
    for y in (-0.7, 12.7):
        if (x, y) != (90.5, -0.7):
            prop("lamp", x, y)
for x, y in ((111, 12.8), (77.2, 18.5), (77.4, 29.4), (86.2, 36), (86.2, 57), (86.4, 68), (97.5, -1.0), (114, -8.6)):
    prop("lamp", x, y)
for x, y in ((77.0, 13.2), (78.35, 41.4), (86.4, 15), (96, 13.4)):
    prop("banner", x, y, -PI / 2)
for x, y, yaw in ((86.6, 13.0, 0.0), (114.5, 13.2, 0.0), (86.5, 61, -PI / 2)):
    prop("bench", x, y, yaw, col=0)
    nk.collider_box(x, y, 1.8, 0.65, yaw)
for x, y in ((99.8, 13.6), (112.4, 14.2), (73, 24), (89.5, 18.5), (89, 62), (89, 72)):
    prop("planter", x, y)
for x, y in ((90.5, 14.8), (113.8, 17), (70, 20), (70, 74), (89.5, 80), (98.3, -22.5), (132, 13), (73, 92)):
    prop("tree_wisteria" if (x + y) % 2 > 1 else "tree_blossom", x, y)
prop("balloon_cluster", 78, 11.2)
prop("balloon_cluster", 114, -5.8)
prop("bin", 101.2, 14)
# swags of lights over the boulevard and neon row
for x in (80.5, 90.5, 101.0):
    swag((x, -0.7, 4.7), (x, 12.7, 4.7), 0.8, 0.6, "bulb")
for y, h in ((18, 5.2), (31, 5.4), (43, 5.4), (57, 5.4), (69, 5.2)):
    west = 76.3 if y in (18, 69) else 77.9
    if y in (18, 69):
        for x in (76.3, 87.0):
            nk.cyl(0.07, h, (x, y, 0), "iron", seg=8)
            nk.collider_circle(x, y, 0.12)
    swag((west, y, h), (87.0, y, h), 0.6, 0.55, "bulb")
    for k in (3, 7):
        x = 76.3 + (87.0 - 76.3) * k / 10
        neon_heart(frame((x, y, 0), 0), 0, 0, h - 1.05, 0.55, mat="neon_pink" if k == 3 else "neon_violet", r=0.04)
# Fenna Rask live board beside Amp Sugar
F = frame((113.6, 15.8, 0), 0.0)
for s in (-1, 1):
    lbox(F, 0, (0.2, 0.2, 2.0), s * 1.4, 0, 0, STEEL)
lbox(F, 0, (3.6, 0.25, 2.4), 0, 0.05, 1.8, "black", bevel=0.08)
rect_outline(F, -1.8, 1.8, 1.8, 4.2, -0.12, "neon_gold", 0.07)
nk.sign("FENNA RASK", tuple(F(0, -0.2, 3.4)), 0, 3.2, 1.0, style="marquee", sub="LIVE at Velvet Circuit tonight. Ears.")
nk.sign("FRONT ROW, THE KEY IS YOUR WEAPON.", tuple(F(0, -0.2, 2.4)), 0, 3.2, 0.45, style="neon_cyan")
nk.collider_box(113.6, 15.8, 3.2, 0.35)

# ------------------------------------------------------------------ billboard on the ring-road side
yw = -PI / 2
F = frame((70.4, -13.0, 0), yw)
for s in (-1, 1):
    lbox(F, yw, (0.3, 0.3, 3.4), s * 3.0, 0.1, 0, STEEL)
    nk.collider_circle(*F(s * 3.0, 0.1).xy, 0.25)
lbox(F, yw, (7.8, 0.25, 4.8), 0, 0.12, 3.2, "black", bevel=0.1)
rect_outline(F, -3.9, 3.9, 3.2, 8.0, -0.08, "neon_pink", 0.11)
nk.billboard("zone_circuit", tuple(F(0, -0.18, 5.6)), yw, 7.0, 4.2)
nk.sign("Velvet Circuit", tuple(F(0, -0.12, 2.4)), yw, 5.4, 1.0, style="neon_pink", sub="NOCTURNE")
neon_heart(F, 0, -0.05, 9.0, 1.7, r=0.1)
rect_outline(F, -3.7, 3.7, 3.4, 7.8, 0.29, "neon_violet", 0.07)
neon_heart(F, 0, 0.3, 5.6, 3.2, mat="neon_pink", r=0.1)
for s in (-1, 1):
    bolt(F, yw, s * 2.6, 0.34, 5.6, 1.1, "neon_cyan")

# violet screen tower above the station queue (Dr. Violette, who engineered the ride)
yw = -PI / 2
F = frame((89.6, 61.5, 0), yw)
for s in (-1, 1):
    lbox(F, yw, (0.35, 0.35, 4.2), s * 1.9, 0, 0, STEEL)
    nk.collider_circle(*F(s * 1.9, 0).xy, 0.3)
lbox(F, yw, (4.8, 0.4, 6.2), 0, 0.15, 4.0, "black", bevel=0.1)
rect_outline(F, -2.4, 2.4, 4.0, 10.2, -0.1, "neon_violet", 0.11)
nk.billboard("poster_violette", tuple(F(0, -0.2, 7.1)), yw, 4.2, 5.6)
nk.sign("HOLD THE RAIL. ASK WHAT YOU MEAN.", tuple(F(0, -0.2, 3.5)), yw, 4.6, 0.45, style="neon_pink")

# ------------------------------------------------------------------ Signal Lost frontage + wings wall
F = frame((81, 76, 0), 0.0)            # faces south down neon row
lbox(F, 0, (17, 10, 8.4), 0, 5, 0, WALL)
nk.collider_box(81, 81, 17, 10)
lbox(F, 0, (17.4, 10.4, 0.3), 0, 5, 8.4, "chrome")
for k in range(9):
    x = -8.4 + k * 2.1
    line(F(x, -0.08, 0.1), F(x, -0.08, 8.3), 0.05, "neon_violet" if k % 2 else "neon_cyan", 4)
lbox(F, 0, (9.4, 0.14, 4.4), 0, -0.1, 0.3, "black")
rect_outline(F, -4.7, 4.7, 0.3, 4.7, -0.2, "neon_violet", 0.08)
for s in (-1, 1):                       # neon angel wings
    for k in range(6):
        reach = 4.2 - k * 0.45
        pts = [(s * 0.55, -0.24, 2.9 - k * 0.22), (s * (0.55 + reach * 0.45), -0.24, 3.9 - k * 0.4),
               (s * (0.55 + reach * 0.8), -0.24, 4.15 - k * 0.55), (s * (0.4 + reach), -0.24, 3.8 - k * 0.6)]
        nk.tube([F(*p) for p in pts], 0.065, "neon_pink" if k % 2 == 0 else "neon_cyan", sides=5)
neon_heart(F, 0, -0.26, 2.9, 1.2, mat="neon_gold", r=0.07)
crown_board(F, 0, 10, 1.9, 5.5, -0.2, 1.2, GLOSS, "neon_cyan")
nk.sign("SIGNAL LOST", tuple(F(0, -0.55, 6.8)), 0, 8.4, 1.7, style="neon_cyan", sub="the duet button sleeps till asked")
for s in (-1, 1):
    for k in range(3):
        lbox(F, 0, (1.3, 0.1, 1.5), s * 6.9, -0.04, 0.9 + k * 2.3, SCR_P if (k + s) % 2 else SCR_B)
    prop("flower_urn", 81 + s * 5.6, 75)
nk.mark("PHOTO", "circuit_wings", (81, 71.2, 0), PI, name="Neon Wings")
nk.disc(0.9, (81, 71.2, 0.05), "neon_pink", seg=28, inner=0.78)


# ------------------------------------------------------------------ neon towers and skyline
def tower(x, y, h, c1="neon_pink", c2="neon_violet", halo=None, collide=True):
    VOLUMES.append((x, y, 4.4 if halo else 3.1, 4.4 if halo else 3.1, h + 4))
    seg = 6
    lv = [(2.1, 0), (1.55, h * 0.35), (0.95, h * 0.72), (0.5, h)]
    nk.lathe(lv, (x, y, 0), GLOSS, seg=seg, smooth=False)
    for k in range(seg):
        a = k / seg * math.tau
        nk.tube([(x + r * 1.04 * math.cos(a), y + r * 1.04 * math.sin(a), z) for r, z in lv], 0.075,
                c1 if k % 2 else c2, sides=4)
    for j in range(1, 8):
        z = h * j / 8
        r = 2.1 + (0.5 - 2.1) * (z / h)
        nk.torus(r + 0.12, 0.07, (x, y, z), "chrome" if j % 3 else c1, seg=seg * 2, sides=4)
        for k in range(3):
            a = (k * 2 + (j % 2)) / seg * math.tau + PI / seg
            nk.box((0.1, r * 0.55, 0.9), (x + r * 0.9 * math.cos(a), y + r * 0.9 * math.sin(a), z - 1.4), WIN, yaw=a)
    nk.cyl(0.55, 3.2, (x, y, h), "chrome", seg=8, r2=0.05)
    nk.sphere(0.45, (x, y, h + 3.4), c1, seg=10, rings=8)
    for rr, z, m in ((2.4, h * 0.72, c2), (3.0, h * 0.82, c1)):
        nk.torus(rr, 0.16, (x, y, z), m, seg=32, sides=5)
        for k in range(4):
            a = k * PI / 2 + PI / 4
            line((x, y, z - 0.6), (x + rr * math.cos(a), y + rr * math.sin(a), z), 0.06, "chrome", 4)
    if halo:
        g = nk.group(halo, (x, y, h * 0.92), speed=0.35 if halo.endswith("a") else -0.28)
        nk.torus(3.9, 0.13, (x, y, h * 0.92), c1, seg=40, sides=5, group=g)
        nk.torus(4.35, 0.06, (x, y, h * 0.92), c2, seg=40, sides=4, group=g)
        for k in range(12):
            a = k / 12 * math.tau
            p = (x + 4.12 * math.cos(a), y + 4.12 * math.sin(a), h * 0.92)
            nk.sphere(0.22, p, "bulb" if k % 3 else c2, seg=6, rings=4, group=g)
            if k % 3 == 0:
                line((x, y, h * 0.92), p, 0.05, "chrome", 4, g)
    if collide:
        nk.collider_circle(x, y, 2.15)


tower(141, -21, 30, halo="spin_halo_a")
tower(158, 6, 36, "neon_cyan", "neon_violet", halo="spin_halo_b")
tower(72.5, -25, 22, "neon_violet", "neon_pink")
tower(161, 91, 32, "neon_pink", "neon_cyan")
tower(124, 92, 18, "neon_violet", "neon_pink")
tower(69.9 + 2.2, 90.5, 24, "neon_cyan", "neon_pink")
tower(136, 8, 21, "neon_violet", "neon_cyan")

# the rotating neon heart beacon between stage and coaster
nk.cyl(0.4, 17, (132.5, 15.0, 0), STEEL, seg=10, r2=0.22)
nk.collider_circle(132.5, 15.0, 0.5)
for z in (4, 8, 12, 16):
    nk.torus(0.55, 0.07, (132.5, 15.0, z), "neon_pink", seg=16, sides=4)
g = nk.group("spin_heart", (132.5, 15.0, 19.4), speed=0.6)
for yawk, m in ((0.0, "neon_pink"), (PI / 2, "neon_violet")):
    neon_heart(frame((132.5, 15.0, 0), yawk), 0, 0, 19.5, 4.6, mat=m, r=0.2, group=g)
nk.sphere(0.45, (132.5, 15.0, 19.4), "bulb", seg=10, rings=8, group=g)


def skyline(x, y, w, d, h, yaw, i):
    turned = abs(math.sin(yaw)) > 0.7
    VOLUMES.append((x, y, (d if turned else w) / 2, (w if turned else d) / 2, h * 1.22 + 3))
    F = frame((x, y, 0), yaw)
    lbox(F, yaw, (w, d, h), 0, 0, 0, WALL if i % 2 else WALL2)
    lbox(F, yaw, (w * 0.7, d * 0.7, h * 0.22), 0, 0, h, GLOSS)
    lbox(F, yaw, (w + 0.2, d + 0.2, 0.2), 0, 0, h, "neon_pink" if i % 3 == 0 else "neon_violet")
    cols = max(2, int(w / 1.7))
    rows = int((h - 1.5) / 1.9)
    for c in range(cols):
        for r in range(rows):
            q = rnd.random()
            if q < 0.72:
                wx = -w / 2 + w / cols * (c + 0.5)
                m = WIN if q < 0.2 else "window_violet" if q < 0.45 else "window_warm" if q < 0.62 else SCR_B
                xl, xr, z0 = wx - w / cols * 0.3, wx + w / cols * 0.3, 1.2 + r * 1.9
                nk.quad(F(xl, -d / 2 - 0.03, z0), F(xr, -d / 2 - 0.03, z0), F(xr, -d / 2 - 0.03, z0 + 1.15),
                        F(xl, -d / 2 - 0.03, z0 + 1.15), m)
    for s in (-1, 1):
        line(F(s * w / 2, -d / 2, 0.1), F(s * w / 2, -d / 2, h), 0.09, "neon_cyan" if i % 2 else "neon_pink", 4)
    line(F(0, 0, h * 1.22), F(0, 0, h * 1.22 + 2.5), 0.07, "chrome", 4)
    nk.sphere(0.2, F(0, 0, h * 1.22 + 2.6), "neon_pink", seg=6, rings=4)
    nk.collider_box(x, y, w, d, yaw)


# east edge (faces west)
for i, (y, h, w) in enumerate(((-24, 16, 10), (-12.5, 12, 10), (-1, 19, 9), (16.5, 13, 9))):
    skyline(162.2 if y != -1 else 163, y, w, 4.5, h, -PI / 2, i)
for i, (y, h) in enumerate(((36, 15), (47, 21), (58, 13), (80, 18))):
    skyline(163.4, y, 9, 2.8, h, -PI / 2, i + 1)
# north edge (faces south), seen through the coaster
for i, (x, h) in enumerate(((98, 12), (108, 17), (137, 14), (148, 20))):
    skyline(x, 93, 9, 3.4, h, 0.0, i)
neon_heart(frame((148, 91.1, 0), 0.0), 0, 0, 15, 6.0, mat="neon_pink", r=0.18)
bolt(frame((137, 91.1, 0), 0.0), 0.0, 0, 0, 10.5, 2.4, "neon_cyan")
for x, y in ((102, 30), (118, 30), (134, 44), (150, 40), (134, 66), (152, 58), (104, 70), (140, 88)):
    d = min(math.hypot(p.x - x, p.y - y) for p in GEO if p.z < 6.5)
    housed = any(abs(x - bx_) < hx + 1.5 and abs(y - by_) < hy + 1.5 for bx_, by_, hx, hy, _ in map(footprint, LT))
    if d > 3.0 and not housed:
        prop("tree_wisteria" if int(x + y) % 4 == 0 else "tree_blossom", x, y)
# infield safety fence (walkers stay west of the coaster)
fence_pts = [(98.8, 55.2), (99.5, 70), (101, 76), (101, 90)]
south = [(98.8, 35), (101, 28), (110, 19), (130, 18), (148, 18), (164, 18)]
for run in (fence_pts, south):
    for (ax, ay), (bx_, by_) in zip(run, run[1:]):
        L = math.hypot(bx_ - ax, by_ - ay)
        yaw = math.atan2(by_ - ay, bx_ - ax)
        n = max(1, int(L / 2.0))
        for k in range(n + 1):
            nk.cyl(0.05, 1.15, (ax + (bx_ - ax) * k / n, ay + (by_ - ay) * k / n, 0), "iron", seg=6)
        line((ax, ay, 1.15), (bx_, by_, 1.15), 0.05, "neon_violet", 4)
        line((ax, ay, 0.6), (bx_, by_, 0.6), 0.035, "iron", 4)
        nk.collider_box((ax + bx_) / 2, (ay + by_) / 2, L, 0.2, yaw)

# ------------------------------------------------------------------ rooftops (seen from the coaster)
RZ = AH + 0.37
for x0, x1, y0, y1, m in ((100.4, 127.6, -28.6, -10.4, "neon_pink"), (101.4, 126.6, -27.6, -11.4, "neon_violet")):
    nk.tube([(x0, y0, RZ), (x1, y0, RZ), (x1, y1, RZ), (x0, y1, RZ), (x0, y0, RZ), (x1, y0, RZ)], 0.09, m, sides=4)
PIX = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")      # pixel heart skylight
for r, row in enumerate(PIX):
    for c, ch in enumerate(row):
        if ch == "1":
            nk.box((1.35, 1.35, 0.18), (109.5 + c * 1.5, -15.5 - r * 1.5, RZ - 0.05), SCR_P)
for x, y in ((103.5, -24), (124, -24), (124, -15)):
    nk.box((2.6, 2.2, 1.1), (x, y, RZ - 0.05), STEEL, bevel=0.15)
    nk.torus(0.75, 0.08, (x, y, RZ + 1.12), "neon_cyan", seg=18, sides=4)
# giant joystick
nk.box((3.0, 3.0, 0.7), (104.5, -16, RZ), "velvet_purple", bevel=0.2)
nk.cyl(0.28, 2.6, (104.5, -16, RZ + 0.7), "chrome", seg=10)
nk.sphere(0.95, (104.5, -16, RZ + 3.8), "neon_pink", seg=14, rings=10)
for k, m in enumerate(("neon_cyan", "neon_gold")):
    nk.cyl(0.34, 0.25, (105.5 - k * 1.0, -14.9, RZ + 0.7), m, seg=12)
# glowing pools on the coaster infield
for k, (x, y, r) in enumerate(((126.5, 29, 2.4), (134, 29, 2.4), (149, 46, 3.2), (130, 44, 2.0), (117, 69, 3.4),
                               (136, 78, 2.8), (152, 80, 2.2), (108, 41, 1.6), (150, 64, 2.0), (122, 82, 2.0))):
    for j in range(3):
        nk.disc(r - j * r * 0.28, (x, y, 0.04 + j * 0.002), ["neon_violet", "neon_pink", "neon_cyan"][(j + k) % 3],
                seg=28, inner=r - j * r * 0.28 - 0.1)
for a, b in (((126.5, 29), (130, 44)), ((130, 44), (149, 46)), ((130, 44), (117, 69)), ((117, 69), (136, 78)),
             ((149, 46), (150, 64)), ((136, 78), (152, 80)), ((126.5, 29), (134, 29)), ((108, 41), (126.5, 29))):
    nk.road([a, b], 0.14, "neon_violet", z=0.038)


# ------------------------------------------------------------------ marks: mascot, stamp, photos
nk.mark("MASCOT", "roxy", (82, 24, 0), -1.3, zone="circuit")


def lectern(x, y, yaw):
    F = frame((x, y, 0), yaw)
    nk.cyl(0.48, 0.1, F(0, 0, 0), "marble_dark", seg=16)
    nk.lathe([(0.3, 0.1), (0.34, 0.18), (0.12, 0.3), (0.09, 0.85), (0.2, 1.0)], F(0, 0, 0), "gold", seg=14)
    nk.box((0.7, 0.52, 0.07), F(0, 0, 1.02), "gold", yaw=yaw, rot=(0.35, 0, 0), bevel=0.02)
    nk.box((0.54, 0.38, 0.03), F(0, -0.01, 1.1), "cloth_white", yaw=yaw, rot=(0.35, 0, 0))
    neon_heart(F, 0, 0.28, 1.55, 0.42, mat="neon_pink", r=0.03)
    nk.collider_circle(x, y, 0.45)


lectern(78.6, -0.6, PI)
nk.mark("STAMP", "circuit", (78.6, 0.55, 0), PI, name="Velvet Circuit")
nk.sign("PASSPORT", (78.6, -0.35, 0.55), PI, 0.8, 0.22, style="gold")
nk.mark("PHOTO", "circuit_arch", (66.5, 6, 0), PI / 2, name="Velvet Circuit Gate")
nk.mark("PHOTO", "circuit_lovebyte", (86, -6.5, 0), 0.0, name="The Neon Cat")

# ------------------------------------------------------------------ lanes
nk.path("lane_circuit_1", [(70, 3.5, 0), (76, 3, 0), (88, 3, 0), (100, 3.5, 0), (113, 0, 0), (115, 5, 0),
                           (108, 9, 0), (94, 9.5, 0), (84, 9, 0), (74, 8, 0), (70, 7.5, 0)], closed=True)
nk.path("lane_circuit_2", [(79.5, 14, 0), (78.6, 19.5, 0), (77.3, 24, 0), (78.5, 28.5, 0), (79.5, 36, 0), (79.5, 52, 0),
                           (79.5, 66, 0), (81.5, 70, 0), (84.2, 64, 0), (84.2, 48, 0), (84.5, 36, 0),
                           (86.2, 28.5, 0), (86.8, 23.5, 0), (84.5, 16, 0)], closed=True)
nk.path("lane_circuit_3", [(85, -0.5, 0), (86.2, -5, 0), (86, -10, 0), (85.8, -16, 0), (86.5, -17.5, 0),
                           (87.2, -14, 0), (87.4, -8, 0), (88, -2.5, 0), (92, -1.3, 0), (100.5, -3.5, 0),
                           (108, -8.2, 0), (113.5, -11.8, 0), (114.2, -22, 0), (114, -25.5, 0), (113.9, -13, 0),
                           (110, -6, 0), (101, 0.9, 0), (93, 0.6, 0)], closed=True)

# ------------------------------------------------------------------ lights & atmosphere
for pos, col, inten, rad in (
        ((71, 6, 7), "#ff4fb4", 1.8, 20), ((86, -16, 5), "#ff7ac8", 1.6, 18), ((86, -6, 4), "#ffc477", 1.0, 12),
        ((106, -17, 4.5), "#9d5cff", 1.5, 16), ((121, -17, 4.5), "#38d8ff", 1.4, 15),
        ((118, -2, 7), "#ff2e9e", 2.0, 22), ((118, 7, 7), "#38d8ff", 1.5, 20), ((91, 45, 4.2), "#ff4fb4", 1.5, 16),
        ((81, 24, 5), "#ff5ec0", 1.2, 14), ((79, 43, 4.5), "#8b3dff", 1.2, 15), ((77.5, 63, 3.5), "#ffb860", 1.3, 12),
        ((106, 12, 4), "#38d8ff", 0.9, 10), ((81, 72, 4), "#8b3dff", 1.3, 14), ((130, 40, 10), "#ff2e9e", 1.4, 30)):
    nk.light(pos, col, inten, rad)
nk.emitter("sparkle", (72, 6, 11), radius=7)
nk.emitter("sparkle", (86, -18, 11), radius=3)
nk.emitter("sparkle", (93, 45, 5), radius=5)
nk.emitter("petals", (90.5, 14.8, 4), radius=4)
nk.emitter("petals", (73, -12, 4), radius=5)
nk.emitter("mist", (100, 76, 0.4), radius=8)
nk.emitter("fireflies", (82, 70, 2.5), radius=6)


# ------------------------------------------------------------------ self-checks
def _bl(m):
    return m["pos"][0], -m["pos"][2]


def validate():
    cols = [m for m in nk._manifest if m["kind"] == "COLLIDER"]

    def blocked(x, y, pad):
        for m in cols:
            cx, cy = _bl(m)
            if m["id"] == "circle":
                if math.hypot(x - cx, y - cy) < m["props"]["r"] + pad:
                    return True
            else:
                c, s = math.cos(m["yaw"]), math.sin(m["yaw"])
                dx, dy = x - cx, y - cy
                lx, ly = dx * c + dy * s, -dx * s + dy * c
                ex = max(abs(lx) - m["props"]["w"] / 2, 0)
                ey = max(abs(ly) - m["props"]["d"] / 2, 0)
                if math.hypot(ex, ey) < pad:
                    return True
        return False

    step, x0, y0 = 0.4, 60.0, -32.0
    nx, ny = int(106 / step) + 1, int(128 / step) + 1
    free = [[not blocked(x0 + i * step, y0 + j * step, 0.4) for j in range(ny)] for i in range(nx)]
    start = (int((63 - x0) / step), int((6 - y0) / step))
    seen, stack = {start}, [start]
    while stack:
        i, j = stack.pop()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < nx and 0 <= b < ny and free[a][b] and (a, b) not in seen:
                seen.add((a, b))
                stack.append((a, b))
    bad = 0
    for m in nk._manifest:
        if m["kind"] in ("SHOP", "STALL", "RIDE", "GAME", "SHOW", "STAMP", "PHOTO", "MASCOT"):
            x, y = _bl(m)
            i, j = round((x - x0) / step), round((y - y0) / step)
            if blocked(x, y, 0.4) or not any((i + a, j + b) in seen for a in (-1, 0, 1) for b in (-1, 0, 1)):
                print("CHECK unreachable/blocked mark", m["kind"], m["id"], (x, y), blocked(x, y, 0.4))
                bad += 1
        if m["kind"] == "PATH" and m["id"].startswith("lane"):
            pts = [V((p[0], -p[2], 0)) for p in m["props"]["points"]]
            # sample the same centripetal curve the web will walk
            curve = spline(pts, 24)
            hits = [(round(q.x, 1), round(q.y, 1)) for q in curve if blocked(q.x, q.y, 0.35)]
            if hits:
                print("CHECK lane hits", m["id"], len(hits), hits[:6])
                bad += 1
    for m in nk._manifest:
        if m["kind"] == "PATH" and m["id"].startswith("lane"):
            curve = spline([V((p[0], -p[2], 0)) for p in m["props"]["points"]], 24)
            near = min(math.hypot(q.x - 82, q.y - 24) for q in curve)
            if near < 4:
                print("CHECK lane inside Fenna's circle", m["id"], round(near, 2))
                bad += 1
    for m in cols:
        x, y = _bl(m)
        r = m["props"].get("r", min(m["props"].get("w", 0), m["props"].get("d", 0)) / 2)
        if math.hypot(x - 82, y - 24) < 4 + r:
            print("CHECK collider inside Fenna's circle", (x, y))
            bad += 1
        if not (68 <= x <= 165 and -30 <= y <= 95):
            print("CHECK collider outside region", (x, y))
            bad += 1
    for key in LT:
        x, y, hx, hy, _ = footprint(key)
        if x - hx < 68 or x + hx > 165 or y - hy < -30.05 or y + hy > 95:
            print("CHECK building outside region", key, (x - hx, x + hx, y - hy, y + hy))
            bad += 1
    keys = list(LT)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            ax, ay, ahx, ahy, _ = footprint(a)
            bx_, by_, bhx, bhy, _ = footprint(b)
            if abs(ax - bx_) < ahx + bhx - 0.02 and abs(ay - by_) < ahy + bhy - 0.02:
                print("CHECK buildings overlap", a, b)
                bad += 1
    print(f"CHECK LanternTown: {len(LT)} placements, {sum(CAT[v[0]]['tris'] for v in LT.values())} tris")
    # coaster self clearance
    worst = 99.0
    n = len(GEO)
    for i in range(0, n, 2):
        for j in range(i + 24, n, 1):
            if n - (j - i) < 24:
                continue
            d = (GEO[i] - GEO[j]).length
            if d < worst:
                worst, where = d, (tuple(round(v, 1) for v in GEO[i]), tuple(round(v, 1) for v in GEO[j]))
    zs = [p.z for p in PATH]
    print(f"CHECK coaster length {LENGTH:.0f} m, {len(PATH)} pts, z {min(zs):.1f}..{max(zs):.1f}, "
          f"x {min(p.x for p in PATH):.1f}..{max(p.x for p in PATH):.1f}, "
          f"y {min(p.y for p in PATH):.1f}..{max(p.y for p in PATH):.1f}, "
          f"min self distance {worst:.1f} at {where}, supports {supports}")
    for x, y, hx, hy, top in VOLUMES:
        hit = [p for p in GEO if abs(p.x - x) < hx + 1.0 and abs(p.y - y) < hy + 1.0 and p.z - 1.0 < top]
        if hit:
            print("CHECK track clips building/tower at", (x, y), tuple(round(c, 1) for c in hit[0]))
            bad += 1
    for b in nk._buckets.values():
        for v in b["v"]:
            if (v.x < 63.5 and v.z > 0.1) or v.x > 167 or v.y < -31 or v.y > 96:
                print("CHECK geometry outside region", tuple(round(c, 1) for c in v))
                bad += 1
                break
    print("CHECK problems:", bad)


validate()

VIEWS = [
    ((57, 3, 3.0), (84, 9, 8.0)),          # 0 arriving from the ring road
    ((74.5, 4, 2.6), (100, 13, 6.0)),      # 1 boulevard
    ((96, 2, 3.2), (84, -20, 6.0)),        # 2 Love Byte Cafe
    ((101, -2.5, 3.4), (116, -20, 1.5)),   # 3 arcade
    ((101, 0, 3.0), (124, 3, 5.0)),        # 4 stage
    ((78, 17, 2.8), (92, 50, 6.5)),        # 5 neon row and station
    ((40, -50, 62), (112, 30, 0)),         # 6 aerial
    ((84, 8, 2.2), (130, 55, 14)),         # 7 coaster from the street
    ((84.5, 55, 2.4), (74, 34, 3.4)),      # 8 shops
    ((90.6, 39.6, 2.5), (94.2, 44.4, 1.1)),  # 9 car at the platform
    ((122, 87, 26.5), (141, 66, 4)),       # 10 rider view at the top of the drop
]
if "--views" in sys.argv:
    VIEWS_SEL = [VIEWS[int(k)] for k in sys.argv[sys.argv.index("--views") + 1].split(",")]
else:
    VIEWS_SEL = VIEWS
nk.export("circuit", preview=VIEWS_SEL)
