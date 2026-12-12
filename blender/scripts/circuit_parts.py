"""Helpers for build_circuit.py (VELVET CIRCUIT): the Circuit's own materials, neon shapes, small set pieces
and the coaster track builder. Nothing here places anything by itself.

Conventions as in nk: Blender metres, yaw 0 faces -Y, the facing vector is (sin yaw, -cos yaw).
frame(origin, yaw) gives a local frame whose -Y is the front and +X the right of someone looking at the front.
"""
import math

import nk
from mathutils import Matrix, Vector

PI = math.pi
V = Vector

# ------------------------------------------------------------------ materials (same names as the legacy land)
WALL = nk.mat_def("circuit_wall", "#2c1746", 0.5, 0.2)
WALL2 = nk.mat_def("circuit_wall_mauve", "#4a2263", 0.55, 0.15)
GLOSS = nk.mat_def("circuit_gloss", "#150d26", 0.12, 0.45)
STEEL = nk.mat_def("circuit_steel", "#6a3aa6", 0.28, 0.85)
GLASS = nk.mat_def("circuit_glass", "#ffb0e4", 0.04, 0.0, "#ff4fb4", 0.25, 0.22)
SCR_B = nk.mat_def("circuit_screen_blue", "#7a78ff", 0.3, 0.0, "#4a3cff", 1.7)
SCR_P = nk.mat_def("circuit_screen_pink", "#ff74c8", 0.3, 0.0, "#ff2e9e", 1.5)
WIN = nk.mat_def("circuit_window_rose", "#ffb4de", 0.4, 0.0, "#ff6ac0", 1.5)
PAVE = nk.mat_def("circuit_pave_wet", "#2e2146", 0.14, 0.35)
CRT = nk.mat_def("circuit_crt_dead", "#07050d", 0.04, 0.9)
CRT_G = nk.mat_def("circuit_crt_green", "#7dff9a", 0.4, 0.0, "#2bff6a", 1.6)
PUDDLE = nk.mat_def("circuit_puddle", "#3a2c66", 0.04, 0.3, "#6a2c9a", 0.35)
LEATHER = nk.mat_def("circuit_leather", "#1c1016", 0.7, 0.0)
TUNGSTEN = nk.mat_def("circuit_tungsten", "#ffe2b0", 0.4, 0.0, "#ffb45a", 6.0)
TEAL = nk.mat_def("circuit_neon_teal", "#5ff0e0", 0.4, 0.0, "#18d8c0", 4.0)

# The block kit's roof, retuned for this land (round 2 review): lavender slate with a faint violet floor so roofs
# read from the air. Windows are the kit's own (recessed, mullioned, mixed colours, lit interiors).
try:
    import asset_circuitblock as _acb    # noqa: F401  (its own mat_def calls run first)
except ImportError:
    _acb = None
nk.mat_def("circuit_roof_tar", "#5c5078", 0.62, 0.0, "#7a5ab8", 0.35)
ROOF = "circuit_roof_tar"
# lit glass (review r3 #2): the block kit's three tints only, never nk's `window_warm` (the runtime draws that
# at emissive 3 and it clips to white-pink). Same names as asset_circuitblock.WIN / INTERIOR.
W_AMBER = nk.mat_def("circuit_window_amber", "#ffb040", 0.4, 0.0, "#ffa030", 1.4)
W_MAG = nk.mat_def("circuit_window_magenta", "#ff3aa8", 0.4, 0.0, "#ff3aa8", 1.3)
W_CYAN = nk.mat_def("circuit_window_cyan", "#3ad8ff", 0.4, 0.0, "#2ad4ff", 1.2)
INTERIOR = nk.mat_def("circuit_shop_interior", "#3a2230", 0.7, 0.0, "#8a3a3a", 0.45)
WIN = W_AMBER
WINDOW_MIX = [0.45, 0.40, 0.15]       # amber, magenta, cyan (the land sets it from PARAMS)


def lit_pane(rnd):
    """A lit-window material drawn by WINDOW_MIX (amber, magenta, cyan)."""
    r, acc = rnd.random() * sum(WINDOW_MIX), 0.0
    for m, wgt in zip((W_AMBER, W_MAG, W_CYAN), WINDOW_MIX):
        acc += wgt
        if r <= acc:
            return m
    return W_AMBER


# ------------------------------------------------------------------ small helpers
def frame(origin, yaw):
    M = Matrix.Translation(V(origin)) @ Matrix.Rotation(yaw, 4, "Z")
    return lambda x, y, z=0.0: M @ V((x, y, z))


def yaw_to(dx, dy):
    """yaw of something facing along (dx, dy)."""
    return math.atan2(dx, -dy)


def line(a, b, r, mat, sides=5, group=None):
    nk.tube([a, b], r, mat, sides=sides, group=group)


def lbox(F, yaw, size, x, y, z, mat, **kw):
    nk.box(size, F(x, y, z), mat, yaw=yaw, **kw)


def heart_pts(cx, cz, s, y=0.0, n=40):
    """Heart outline in a vertical plane (local x, z); s = its width."""
    out = []
    for i in range(n):
        t = i / n * math.tau
        hx = 16 * math.sin(t) ** 3
        hz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        out.append((cx + hx * s / 32, y, cz + hz * s / 32))
    return out


def neon_heart(F, x, y, z, s, mat="neon_pink", r=0.07, group=None, n=40, sides=5):
    nk.tube([F(*p) for p in heart_pts(x, z, s, y, n)], r, mat, sides=sides, closed=True, group=group)


def broken_heart(F, x, y, z, s, r=0.11, mats=("neon_pink", "neon_violet"), gap=0.28, group=None, n=56, sides=5):
    """The cracked heart: two halves pulled `gap` apart with a zigzag crack between them."""
    for sgn, m in zip((-1, 1), mats):
        ox = sgn * gap
        half = [p for p in heart_pts(x + ox, z, s, y, n) if (p[0] - x - ox) * sgn >= -0.01]
        half.sort(key=lambda p: math.atan2(p[2] - z, (p[0] - x - ox) * sgn))
        top, bot = half[-1][2], half[0][2]
        k = s / 2.8
        zig = [(x + ox, y, top), (x + ox + sgn * 0.27 * k, y, z - 0.55 * k + 0.9 * k), (x + ox - sgn * 0.16 * k, y, z - 0.05 * k),
               (x + ox + sgn * 0.22 * k, y, z - 0.75 * k), (x + ox - sgn * 0.1 * k, y, z - 1.5 * k), (x + ox, y, bot)]
        nk.tube([F(*p) for p in half] + [F(*p) for p in zig[::-1]], r, m, sides=sides, group=group)


def bolt(F, yaw, x, y, z, s, mat="neon_gold", group=None):
    poly = [(0.1, 1.0), (-0.38, -0.02), (-0.06, -0.02), (-0.2, -1.0), (0.4, 0.14), (0.06, 0.14), (0.36, 1.0)]
    nk.extrude([(px * s, py * s) for px, py in poly], 0.08, F(x, y, z), mat, yaw=yaw, group=group, rot=(PI / 2, 0, 0))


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
    """Sign board with an arched top; centred at local x = 0, bottom at z. The face is at y - depth / 2."""
    n = 18
    top = [(w / 2 * math.cos(PI * i / n), h + rise * math.sin(PI * i / n)) for i in range(n + 1)]
    poly = [(-w / 2, 0), (w / 2, 0)] + top
    nk.extrude(poly, depth, F(0, y + depth / 2, z), mat_face, yaw=yaw, rot=(PI / 2, 0, 0))
    for off, m, rr, k in ((0.0, rim, r, 1.0), (0.04, "neon_violet", r * 0.6, 0.93)):
        pts = [F(px * k, y - depth / 2 - off, z + (pz - h / 2) * k + h / 2) for px, pz in poly]
        nk.tube(pts + pts[:2], rr, m, sides=5)


def board(text, pos, yaw, w, h, style="neon_pink", sub="", accent="neon_pink", back="black", depth=0.12):
    """A black neon-framed board with a sign on it. pos = centre of the board's face."""
    F = frame(pos, yaw)
    nk.box((w + 0.24, depth, h + 0.24), F(0, depth / 2 + 0.03, -h / 2 - 0.12), back, yaw=yaw, bevel=0.03)
    rect_outline(F, -w / 2 - 0.08, w / 2 + 0.08, -h / 2 - 0.08, h / 2 + 0.08, -0.02, accent, 0.035)
    nk.sign(text, tuple(F(0, -0.06, 0)), yaw, w, h, style=style, sub=sub)


def lectern(x, y, z, yaw):
    F = frame((x, y, z), yaw)
    nk.cyl(0.48, 0.1, F(0, 0, 0), "marble_dark", seg=16)
    nk.lathe([(0.3, 0.1), (0.34, 0.18), (0.12, 0.3), (0.09, 0.85), (0.2, 1.0)], F(0, 0, 0), "chrome", seg=14)
    nk.box((0.7, 0.52, 0.07), F(0, 0, 1.02), "chrome", yaw=yaw, rot=(0.35, 0, 0), bevel=0.02)
    nk.box((0.54, 0.38, 0.03), F(0, -0.01, 1.1), "cloth_white", yaw=yaw, rot=(0.35, 0, 0))
    neon_heart(F, 0, 0.28, 1.55, 0.42, mat="neon_pink", r=0.03)
    nk.collider_circle(x, y, 0.45, z0=z - 1, z1=z + 2.4)


def road_case(x, y, z, yaw=0.0, size=(1.5, 0.62, 0.52), collide=True, stripe="neon_pink"):
    """A flight case: black box, chrome edges and latches. Doubles as a seat."""
    w, d, h = size
    F = frame((x, y, z), yaw)
    nk.box((w, d, h), F(0, 0, 0.06), "black", yaw=yaw, bevel=0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            nk.box((0.06, 0.06, h + 0.02), F(sx * (w / 2 - 0.02), sy * (d / 2 - 0.02), 0.05), "chrome", yaw=yaw)
            nk.cyl(0.05, 0.06, F(sx * (w / 2 - 0.14), sy * (d / 2 - 0.12), 0), "iron", seg=6)
    for zz in (0.06, h + 0.03):
        nk.box((w + 0.03, d + 0.03, 0.035), F(0, 0, zz), "chrome", yaw=yaw)
    for sx in (-0.3, 0.3):
        nk.box((0.14, 0.03, 0.1), F(sx * w, -d / 2 - 0.01, h * 0.5), "chrome", yaw=yaw)
    if stripe:
        nk.box((w * 0.7, 0.02, 0.04), F(0, -d / 2 - 0.012, h * 0.28), stripe, yaw=yaw)
    if collide:
        nk.collider_box(x, y, w, d, yaw, z0=z - 0.8, z1=z + 1.4)


def spool(x, y, z, r=0.62, h=0.5):
    """A cable spool on its side as a seat for two."""
    nk.cyl(r, 0.06, (x, y, z), "wood", seg=18)
    nk.cyl(r * 0.5, h - 0.12, (x, y, z + 0.06), "black", seg=14)
    nk.cyl(r, 0.06, (x, y, z + h - 0.06), "wood", seg=18)
    for k in range(5):
        nk.torus(r * 0.5 + 0.035, 0.035, (x, y, z + 0.12 + k * 0.065), "circuit_steel", seg=16, sides=4)
    nk.collider_circle(x, y, r, z0=z - 0.8, z1=z + 1.4)


def cabinet(x, y, z, yaw, i=0, group=None):
    """An arcade cabinet (legacy shape)."""
    F = frame((x, y, z), yaw)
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


def skyline(x, y, z, w, d, h, yaw, i, rnd):
    """A cheap lit tower block for the backdrop beyond the park wall."""
    F = frame((x, y, z), yaw)
    lbox(F, yaw, (w, d, h), 0, 0, 0, WALL if i % 2 else WALL2)
    lbox(F, yaw, (w * 0.7, d * 0.7, h * 0.22), 0, 0, h, GLOSS)
    lbox(F, yaw, (w + 0.2, d + 0.2, 0.2), 0, 0, h, "neon_pink" if i % 3 == 0 else "neon_violet")
    cols = max(2, int(w / 1.7))
    rows = int((h - 1.5) / 1.9)
    for c in range(cols):
        for r in range(rows):
            q = rnd.random()
            if q < 0.72 and 1.2 + r * 1.9 > 6.0:
                wx = -w / 2 + w / cols * (c + 0.5)
                m = W_AMBER if q < 0.5 else W_MAG
                xl, xr, z0 = wx - w / cols * 0.3, wx + w / cols * 0.3, 1.2 + r * 1.9
                nk.quad(F(xl, -d / 2 - 0.03, z0), F(xr, -d / 2 - 0.03, z0), F(xr, -d / 2 - 0.03, z0 + 1.15),
                        F(xl, -d / 2 - 0.03, z0 + 1.15), m)
    for s in (-1, 1):
        line(F(s * w / 2, -d / 2, 6.0), F(s * w / 2, -d / 2, h), 0.09, "neon_cyan" if i % 2 else "neon_pink", 4)
    line(F(0, 0, h * 1.22), F(0, 0, h * 1.22 + 2.5), 0.07, "chrome", 4)
    nk.sphere(0.2, F(0, 0, h * 1.22 + 2.6), "neon_pink", seg=6, rings=4)


def lattice(a, b, half=0.5, mat=STEEL, r=0.07, neon=None, group=None, bays=None, yaw=0.0):
    """A square lattice mast or beam from a to b: four chords, a ring and one diagonal a bay on every side."""
    a, b = V(a), V(b)
    t = (b - a).normalized()
    ref = V((math.cos(yaw), math.sin(yaw), 0)) if abs(t.z) > 0.9 else V((0, 0, 1))
    u = t.cross(ref).normalized()
    v = t.cross(u).normalized()
    L = (b - a).length
    n = bays or max(2, int(round(L / (half * 2.6))))
    cor = [(u * sx + v * sy) * half for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    for c in cor:
        nk.tube([a + c, b + c], r, mat, sides=4, group=group)
    for k in range(n + 1):
        p = a.lerp(b, k / n)
        ring = [p + c for c in cor]
        if k % 2 == 0 or k == n:
            nk.tube(ring + ring[:1], r * 0.6, mat, sides=3, group=group)
        if k < n:
            q = a.lerp(b, (k + 1) / n)
            for j in range(4):
                nk.tube([p + cor[(j + k) % 4], q + cor[(j + k + 1) % 4]], r * 0.55, mat, sides=3, group=group)
    if neon:
        nk.tube([a + cor[0] * 1.08, b + cor[0] * 1.08], r * 0.7, neon, sides=4, group=group)
        nk.tube([a + cor[2] * 1.08, b + cor[2] * 1.08], r * 0.7, neon, sides=4, group=group)


# ------------------------------------------------------------------ coaster
def catmull(p0, p1, p2, p3, u):
    """Centripetal Catmull-Rom segment p1->p2 (matches three.js CatmullRomCurve3 'centripetal')."""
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


GAUGE = 0.58


class Track:
    """The coaster's centre line, its frames and its steelwork. PATH = the points the web rides along."""

    def __init__(self, ctrl, flat=lambda p: False, step=2.1, sub=2):
        self.PATH, self.LENGTH = resample(spline([V(c) for c in ctrl], 40), step)
        self.SUB = sub
        self.GEO = spline(self.PATH, sub)
        G = self.GEO
        N = self.N = len(G)
        # Banking the way the web banks the train (rides/coaster.js): its speed profile (launch, gravity, drag,
        # chain lift), lean = v * v * turn rate / g averaged over about five metres either way.
        ds = self.LENGTH / N
        raw, v2, s_run = [], 9.0, 0.0
        for i in range(N):
            a, b, c = G[(i - 4) % N], G[i], G[(i + 4) % N]
            slope = (G[(i + 1) % N] - G[(i - 1) % N]).normalized().z
            acc = -9.81 * slope - 0.0021 * v2 - 0.1 + (5.5 if s_run < 28 else 0.0)
            v2 = max(4.0, v2 + 2 * acc * ds)
            v = math.sqrt(v2)
            if slope > 0.07 and v < 7:
                v = 7.0
            v = max(6.0, min(27.0, v))
            v2 = v * v
            s_run += ds
            h0 = math.atan2(b.y - a.y, b.x - a.x)
            h1 = math.atan2(c.y - b.y, c.x - b.x)
            dh = (h1 - h0 + PI) % math.tau - PI
            dd = ((b - a).length + (c - b).length) / 2
            raw.append(0.0 if flat(b) else v2 * dh / max(dd, 0.1) / 9.81)
        W = max(1, int(round(5.25 / ds)))
        bank = [math.atan(max(-1.5, min(1.5, sum(raw[(i + j) % N] for j in range(-W, W + 1)) / (2 * W + 1)))) for i in range(N)]
        self.bank = bank
        self.FR = []  # (point, tangent, up, left)
        for i in range(N):
            T = (G[(i + 1) % N] - G[(i - 1) % N]).normalized()
            U0 = (V((0, 0, 1)) - T * T.z).normalized()
            L0 = U0.cross(T).normalized()
            U = (U0 * math.cos(bank[i]) + L0 * math.sin(bank[i])).normalized()
            self.FR.append((G[i], T, U, U.cross(T).normalized()))

    def path_mark(self):
        nk.path("coaster", [tuple(p) for p in self.PATH], closed=True,
                bank=[round(self.bank[i * self.SUB], 3) for i in range(len(self.PATH))], length=round(self.LENGTH, 1))

    def nearest(self, x, y, z=None):
        best, bi = 1e9, 0
        for i, p in enumerate(self.GEO):
            d = (p.x - x) ** 2 + (p.y - y) ** 2 + (0 if z is None else (p.z - z) ** 2)
            if d < best:
                best, bi = d, i
        return bi

    def _rail(self, off_l, off_u, r, mat, sides, step=1, seg=48):
        FR, N = self.FR, self.N
        for i0 in range(0, N, seg):
            idx = list(range(i0, min(N, i0 + seg) + 1, step))
            if idx[-1] != min(N, i0 + seg):
                idx.append(min(N, i0 + seg))
            pts = [FR[i % N][0] + FR[i % N][3] * off_l + FR[i % N][2] * off_u for i in idx]
            nk.tube(pts, r, mat, sides=sides)

    def steel(self, lift=lambda p, T: False):
        FR, N = self.FR, self.N
        for s in (-1, 1):
            self._rail(s * GAUGE, 0.0, 0.11, "neon_pink", 5)
            self._rail(s * (GAUGE + 0.19), -0.15, 0.045, "neon_violet" if s < 0 else "neon_cyan", 3, 2)
        self._rail(0.0, -0.74, 0.27, "steel_pink", 7)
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
        for i in range(0, N, 2):    # chain-lift runway lights
            p, T, U, L = FR[i]
            if lift(p, T):
                for s in (-1, 1):
                    nk.sphere(0.1, p + L * s * 1.0 - U * 0.2, "bulb", seg=6, rings=4)
                line(p - U * 0.4 + L * 1.0, p - U * 0.4 - L * 1.0, 0.04, "chrome", 4)

    def clear_of_track(self, foot, top, own, gap=1.7):
        N, G = self.N, self.GEO
        for k in range(9):
            q = foot.lerp(top, k / 8)
            for j in range(0, N, 2):
                if min((j - own) % N, (own - j) % N) < 12:
                    continue
                if (G[j] - q).length < gap:
                    return False
        return True

    def column(self, foot, head, i=0, r=0.2, collide=True):
        """One leg from the ground point `foot` up to `head`."""
        foot, head = V(foot), V(head)
        line(foot, head, r, STEEL, 6)
        nk.cyl(0.5, 0.35, foot, "iron", seg=8, smooth=False)
        nk.cyl(0.3, 0.08, foot + V((0, 0, 0.36)), "neon_violet", seg=8, caps=True)
        n = (head - foot).normalized()
        off = V((0.23, 0, 0)) if abs(n.x) < 0.9 else V((0, 0.23, 0))
        line(foot + off + n * 0.6, head + off - n * 0.5, 0.045, "neon_pink" if i % 2 else "neon_violet", 3)
        if collide:
            nk.collider_circle(foot.x, foot.y, 0.5, z0=foot.z - 1, z1=foot.z + 4)

    def bent(self, i, feet, n=0, collide=True):
        """Two legs from `feet` to the underside of the track at sample i, with ladder bracing."""
        p, T, U, L = self.FR[i]
        head = p - U * 0.95
        feet = [V(f) for f in feet]
        for f in feet:
            self.column(f, head, n, 0.2, collide)
        if len(feet) == 2:
            hgt = head.z - min(f.z for f in feet)
            levels = int(hgt // 4.2) + 1
            prev = 0.12
            for k in range(1, levels):
                u = k / levels
                a, b = feet[0].lerp(head, u), feet[1].lerp(head, u)
                line(a, b, 0.09, STEEL, 4)
                a0, b0 = feet[0].lerp(head, prev), feet[1].lerp(head, prev)
                line(a0, b, 0.05, STEEL, 3)
                line(b0, a, 0.05, STEEL, 3)
                prev = u
        nk.box((0.55, 0.55, 0.3), head - V((0, 0, 0.1)), "chrome", yaw=math.atan2(T.y, T.x))

    def portal(self, i, a, b, n=0, lamp=True, collide=True):
        """A goalpost over a street: legs at the ground points a and b, a truss beam between them under the
        track at sample i, a hanger up to the spine. The beam carries a lantern over each kerb."""
        p, T, U, L = self.FR[i]
        head = p - U * 0.95
        a, b = V(a), V(b)
        zb = head.z - 0.55
        ta, tb = V((a.x, a.y, zb)), V((b.x, b.y, zb))
        for f, t in ((a, ta), (b, tb)):
            line(f, t + V((0, 0, 0.5)), 0.17, STEEL, 6)
            nk.cyl(0.42, 0.3, f, "iron", seg=8, smooth=False)
            nk.cyl(0.26, 0.07, f + V((0, 0, 0.31)), "neon_violet", seg=8)
            for z in (1.5, 3.0):
                if f.z + z < zb - 0.5:
                    nk.torus(0.23, 0.035, f + V((0, 0, z)), "neon_pink" if n % 2 else "neon_cyan", seg=10, sides=4)
            if collide:
                nk.collider_circle(f.x, f.y, 0.42, z0=f.z - 1, z1=f.z + 4)
        d = (tb - ta).normalized()
        for dz, r in ((0.0, 0.09), (0.5, 0.09)):
            line(ta + V((0, 0, dz)), tb + V((0, 0, dz)), r, STEEL, 5)
        W = (tb - ta).length
        k = max(4, int(W / 0.8))
        for j in range(k):
            q0, q1 = ta.lerp(tb, j / k), ta.lerp(tb, (j + 1) / k)
            line(q0 + V((0, 0, 0.5 if j % 2 else 0)), q1 + V((0, 0, 0 if j % 2 else 0.5)), 0.04, STEEL, 3)
        line(ta + V((0, 0, -0.1)), tb + V((0, 0, -0.1)), 0.04, "neon_pink" if n % 2 else "neon_violet", 4)
        mid = V((head.x, head.y, zb + 0.5))
        line(mid, head, 0.16, STEEL, 5)
        nk.box((0.55, 0.55, 0.3), head - V((0, 0, 0.1)), "chrome", yaw=math.atan2(T.y, T.x))
        if lamp:
            for f in (a, b):
                q = V((f.x, f.y, zb)) + d * (0.9 if f is a else -0.9)
                line(q, q - V((0, 0, 0.7)), 0.02, "iron", 3)
                nk.cyl(0.16, 0.34, q - V((0, 0, 1.05)), "bulb", seg=6, r2=0.2, caps=False)
                nk.cyl(0.24, 0.08, q - V((0, 0, 0.72)), "iron", seg=6, r2=0.08)


# ================================================================== remodel v3: the canyon of stacked decks
CHROME_RAIL = "chrome"


def seg_yaw(a, b):
    """yaw for a collider box whose length runs from a to b."""
    return math.atan2(b[0] - a[0], -(b[1] - a[1])) + PI / 2


GOLD = "#ffc060"          # the sheet's warm lantern gold (bulbs are BULBS marks for nklight, not geometry)
BULB_MARKS = True


def bulb_line(a, b, spacing=1.1, r=0.06, mat="bulb"):
    """Gold bulbs along a straight line: one nklight BULBS mark (the runtime draws every bulb of the land in
    one call); octahedra only when nklight is missing."""
    L = _mod("nklight") if BULB_MARKS else None
    if L is not None:
        a, b = V(a), V(b)
        L.bulbs([tuple(a), tuple(b)], spacing=spacing, color=GOLD, size=max(0.28, r * 4.5), intensity=1.1)
        return
    a, b = V(a), V(b)
    n = max(1, int((b - a).length / spacing))
    for k in range(n + 1):
        p = a.lerp(b, k / n)
        v = [p + V(o) * r for o in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.4), (0, 0, -1.4))]
        nk.add(v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]], mat)


def guard(points, z=None, h=1.1, glow="neon_pink", post=STEEL, spacing=1.6, collide=True, ref=None, bulbs=True):
    """A steel guard rail: posts, a chrome top rail, a neon strip at knee height, gold bulbs along the top.
    3D points keep their z; 2D points take z (or the ground). Colliders are limited to the rail's own level."""
    P = []
    for p in points:
        if len(p) == 3:
            P.append(V(p))
        else:
            P.append(V((p[0], p[1], z if z is not None else nk.ground(p[0], p[1], ref))))
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        if L < 0.05:
            continue
        n = max(1, int(round(L / spacing)))
        for k in range(n + 1):
            c = a.lerp(b, k / n)
            nk.box((0.09, 0.09, h), c, post)
        nk.tube([a + V((0, 0, h)), b + V((0, 0, h))], 0.05, CHROME_RAIL, sides=5)
        nk.tube([a + V((0, 0, h * 0.5)), b + V((0, 0, h * 0.5))], 0.022, CHROME_RAIL, sides=4)
        if glow:
            nk.tube([a + V((0, 0, 0.12)), b + V((0, 0, 0.12))], 0.03, glow, sides=4)
        if bulbs:
            bulb_line(a + V((0, 0, h + 0.1)), b + V((0, 0, h + 0.1)), 1.2)
        if collide:
            nk.collider_box((a.x + b.x) / 2, (a.y + b.y) / 2, L + 0.15, 0.3, seg_yaw(a, b),
                            z0=min(a.z, b.z) - 0.6, z1=max(a.z, b.z) + h + 0.8)


def column(x, y, z0, z1, r=0.22, mat=STEEL, glow=None, collide=True, base=True):
    """A steel post from z0 up to z1 (a deck leg)."""
    nk.cyl(r, z1 - z0, (x, y, z0), mat, seg=8, smooth=False)
    if base:
        nk.box((r * 3.2, r * 3.2, 0.25), (x, y, z0), "iron")
    if glow:
        nk.box((0.04, 0.04, z1 - z0 - 0.6), (x + r * 1.05, y, z0 + 0.3), glow)
    if collide:
        nk.collider_circle(x, y, r + 0.15, z0=z0 - 1.0, z1=z1 - 0.2)


def stairs(a, b, width, mat, rise=0.16, solid=True, side=None, lift=0.02):
    """nk.stairs with the tread sheet `lift` (2 cm) over the step block instead of 2 mm: at 10 m the 2 mm tread
    and the block's own top fought (shared-geometry owns nk.stairs; the same flight, walked the same)."""
    a, b, d, s, L = nk._span(a, b, width)
    if b.z < a.z:
        a, b = b, a
        d = -d
        s = -s
    n = max(1, int(round((b.z - a.z) / rise)))
    run, h = L / n, (b.z - a.z) / n
    yaw = math.atan2(d.x, -d.y) + math.pi
    foot = min(nk.terrain_height(a.x, a.y) or a.z, a.z) - 0.3
    for i in range(n):
        c = a + d * (run * (i + 0.5))
        z1 = a.z + h * (i + 1)
        z0 = foot if solid else z1 - max(h, 0.12)
        nk.box((width, run + 0.02, z1 - z0), (c.x, c.y, z0), mat if side is None else side, yaw=yaw)
        nk.add([Vector((c.x, c.y, z1 + lift)) + s * k + d * (run * m) for k, m in ((1, -0.5), (-1, -0.5), (-1, 0.5), (1, 0.5))],
               [[0, 1, 2, 3]], mat)
    up = Vector((0, 0, h / 2 + lift))                       # the walk plane through the middle of the treads (it ran along the
    nk.walk([a - s + up, a + s + up, b + s + up, b - s + up])   # nosings: every tread stood 8 to 16 cm over the feet)
    return n


def steel_deck(x0, x1, y0, y1, z, legs=True, leg_step=6.0, mat=GLOSS, edge="neon_violet", skip_legs=(), ref_low=None):
    """A walkable steel deck (rectangle) with a fascia, a neon edge and legs down to the ground below."""
    nk.deck([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, mat, thick=0.4, side=STEEL)
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        nk.tube([(a[0], a[1], z - 0.32), (b[0], b[1], z - 0.32)], 0.035, edge, sides=4)
    for k in range(int((x1 - x0) / 2.2) + 1):                      # tread plates
        xx = x0 + 0.6 + k * 2.2
        if xx < x1 - 0.4:
            nk.box((0.05, y1 - y0 - 0.4, 0.012), (xx, (y0 + y1) / 2, z + 0.003), "iron")
    if not legs:
        return
    nx = max(1, int(round((x1 - x0) / leg_step)))
    ny = max(1, int(round((y1 - y0) / leg_step)))
    for i in range(nx + 1):
        for j in range(ny + 1):
            if 0 < i < nx and 0 < j < ny:
                continue
            x = x0 + 0.3 + (x1 - x0 - 0.6) * i / nx
            y = y0 + 0.3 + (y1 - y0 - 0.6) * j / ny
            if any(a <= x <= b and c <= y <= d for a, b, c, d in skip_legs):
                continue
            g = nk.ground(x, y, ref_low if ref_low is not None else z - 1.0)
            if z - 0.4 - g > 0.6:
                column(x, y, g, z - 0.4, 0.2, glow="neon_pink" if (i + j) % 2 else None)


def under_flight(a, b, width, headroom=2.1, step=0.9):
    """An open stair leaves a wedge under it that a walker at the foot could enter with the treads at his chest or his
    head (head-hits, feet 'sunk' under a tread). Colliders for the part with less than `headroom` m under the treads,
    cut in slices so that each stops just under its lowest tread (a body on the treads, 0.35 m up from its feet, passes over; a body under them does not)."""
    A, B = V(a), V(b)
    if B.z < A.z:
        A, B = B, A
    d = V((B.x - A.x, B.y - A.y, 0))
    L = d.length
    d.normalize()
    n = max(1, int(L / step))
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        zlow = A.z + (B.z - A.z) * t0
        c = A + (B - A) * ((t0 + t1) / 2)
        g = nk.ground(c.x, c.y, zlow - 1.0)
        if zlow - g >= headroom:
            continue
        along_y = abs(d.y) >= abs(d.x)
        nk.collider_box(c.x, c.y, width if along_y else L / n, L / n if along_y else width, 0.0, z0=g - 1.0, z1=zlow - 0.1)


def flight(a, b, width=3.2, mat=GLOSS, rails=True, glow="neon_cyan", solid=False):
    """A steel stair (open treads) from a to b, centre line, with stringers and guard rails both sides."""
    stairs(a, b, width, mat, rise=0.16, solid=solid, side=STEEL)
    A, B = V(a), V(b)
    if B.z < A.z:
        A, B = B, A
    d = V((B.x - A.x, B.y - A.y, 0)).normalized()
    s = V((-d.y, d.x, 0)) * (width / 2 + 0.08)
    for k in (-1, 1):
        p, q = A + s * k, B + s * k
        nk.tube([p - V((0, 0, 0.25)), q - V((0, 0, 0.25))], 0.12, STEEL, sides=4)
        if rails:
            guard([tuple(p), tuple(q)], h=1.05, glow=glow, spacing=1.8)
    if not solid:
        under_flight(a, b, width)
    if not solid:                                              # a leg under the head if it floats
        g = nk.ground(B.x, B.y, B.z - 1.5)
        if B.z - g > 1.5:
            for k in (-1, 1):
                q = B + s * k * 0.9 - d * 0.4
                column(q.x, q.y, g, B.z - 0.3, 0.14, collide=True)


def cable_bridge(a, b, z, w=3.2, hump=0.35, mast_h=6.0, glow=("neon_pink", "neon_cyan")):
    """A steel footbridge from a to b (2D) at height z, hung from two masts by cables: grate deck, rails."""
    A, B = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    d = (B - A)
    L = d.length
    d.normalize()
    s = V((-d.y, d.x, 0))

    def top(t):
        return z + hump * math.sin(PI * t)
    n = max(4, int(L / 2.0))
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        p0, p1 = A + d * (L * t0), A + d * (L * t1)
        quad = [p0 - s * w / 2, p0 + s * w / 2, p1 + s * w / 2, p1 - s * w / 2]
        zs = [top(t0), top(t0), top(t1), top(t1)]
        nk.walk([(q.x, q.y, zz) for q, zz in zip(quad, zs)])
    for k in range(n):                                         # a dark plate under the grate: the walk had nothing drawn under it
        t0, t1 = k / n, (k + 1) / n
        p0, p1 = A + d * (L * t0), A + d * (L * t1)
        nk.add([p0 - s * w / 2 + V((0, 0, top(t0) - 0.03)), p1 - s * w / 2 + V((0, 0, top(t1) - 0.03)),
                p1 + s * w / 2 + V((0, 0, top(t1) - 0.03)), p0 + s * w / 2 + V((0, 0, top(t0) - 0.03))], [[0, 1, 2, 3]], "iron")
    m = int(L / 0.4)
    yaw = math.atan2(d.x, -d.y)
    for k in range(m + 1):                                     # the grate
        t = k / m
        c = A + d * (L * t)
        nk.box((w, 0.2, 0.06), (c.x, c.y, top(t) - 0.04), "iron" if k % 5 else "chrome", yaw=yaw)
    for sg, gl in zip((-1, 1), glow):
        e = s * sg * (w / 2 + 0.05)
        edge = [A + d * (L * k / 24) + e for k in range(25)]
        pts = [V((p.x, p.y, top(k / 24) - 0.14)) for k, p in enumerate(edge)]
        nk.tube(pts, 0.1, STEEL, sides=5)
        nk.tube([p + V((0, 0, 1.12)) for p in pts], 0.045, CHROME_RAIL, sides=5)
        nk.tube([p + V((0, 0, 0.45)) for p in pts], 0.03, gl, sides=4)
        bead([p + V((0, 0, 1.24)) for p in pts[::3]] + [pts[-1] + V((0, 0, 1.24))], 1.2)
        mid = (A + B) / 2 + e
        nk.collider_box(mid.x, mid.y, L, 0.3, yaw + PI / 2, z0=z - 0.7, z1=z + hump + 2.0)
        # masts at each end and the sagging main cable
        mz = z + mast_h
        m0, m1 = A + e * 1.12 + d * 0.6, B + e * 1.12 - d * 0.6
        for mp in (m0, m1):
            nk.cyl(0.13, mast_h + 0.4, (mp.x, mp.y, z - 0.4), STEEL, seg=8)
            nk.sphere(0.18, (mp.x, mp.y, mz + 0.1), gl, seg=8, rings=6)
            nk.collider_circle(mp.x, mp.y, 0.3, z0=z - 1, z1=z + 3)
        cab = []
        for k in range(25):
            t = k / 24
            p = m0.lerp(m1, t)
            cab.append(V((p.x, p.y, mz - (mz - top(t) - 1.6) * 4 * t * (1 - t) * 0.98)))
        nk.tube(cab, 0.05, STEEL, sides=5)
        nk.tube([p + V((0, 0, 0.07)) for p in cab], 0.02, gl, sides=3)
        for k in range(1, 24, 2):
            p = cab[k]
            t = k / 24
            line(p, V((p.x, p.y, top(t) + 0.95)), 0.012, CHROME_RAIL, 3)
    return top


def neon_guitar(F, x, y, z, s, body="neon_pink", neck="neon_cyan", r=0.08):
    """A giant neon guitar (no letters): a waisted body, a sound hole, a long neck and a headstock."""
    n = 56
    pts = []
    for i in range(n):
        t = i / n * math.tau
        zz = math.cos(t)
        w = 0.42 - 0.1 * math.cos(2 * t) + 0.08 * zz
        pts.append((x + math.sin(t) * w * s, y, z - zz * 0.5 * s))
    nk.tube([F(*p) for p in pts], r, body, sides=5, closed=True)
    ring = [(x + 0.11 * s * math.cos(k / 16 * math.tau), y - 0.02, z + 0.05 * s + 0.11 * s * math.sin(k / 16 * math.tau)) for k in range(16)]
    nk.tube([F(*p) for p in ring], r * 0.7, neck, sides=4, closed=True)
    top = z + 0.5 * s
    for dx in (-0.05 * s, 0.05 * s):
        nk.tube([F(x + dx, y, top - 0.05 * s), F(x + dx, y, top + 0.95 * s)], r * 0.8, neck, sides=4)
    hs = [(x - 0.09 * s, top + 0.95 * s), (x - 0.12 * s, top + 1.25 * s), (x + 0.1 * s, top + 1.3 * s), (x + 0.09 * s, top + 0.95 * s)]
    nk.tube([F(px, y, pz) for px, pz in hs], r * 0.8, body, sides=4, closed=True)
    nk.tube([F(x - 0.16 * s, y, z - 0.3 * s), F(x + 0.16 * s, y, z - 0.3 * s)], r * 0.8, neck, sides=4)   # the bridge


def bolt_tube(F, x, y, z, s, mat="neon_gold", r=0.08):
    poly = [(0.1, 1.0), (-0.38, -0.02), (-0.06, -0.02), (-0.2, -1.0), (0.4, 0.14), (0.06, 0.14), (0.36, 1.0)]
    nk.tube([F(x + px * s, y, z + py * s) for px, py in poly], r, mat, sides=4, closed=True)


PANE = 0.04      # panes stand this much further out of the wall than their facade plane: 3 cm was inside the depth
                 # precision of the eye at 25 to 50 m (brick against pane flickered); 7 cm is not


def windows_grid(F, w, h, z0, y, cols, rows, rnd, mats=None, fill=0.75, gap_z=1.0):
    """Flat lit windows on a facade (local -Y front at y)."""
    cw = w / cols
    rh = (h - z0) / rows
    for c in range(cols):
        for r in range(rows):
            if rnd.random() > fill:
                continue
            m = mats[int(rnd.random() * len(mats))] if mats else lit_pane(rnd)
            xl, xr = -w / 2 + cw * (c + 0.18), -w / 2 + cw * (c + 0.82)
            za = z0 + r * rh + 0.2
            zb = za + rh - gap_z * 0.6
            y_ = y - PANE
            nk.quad(F(xl, y_, za), F(xr, y_, za), F(xr, y_, zb), F(xl, y_, zb), m)


def club_block(x, y, z, w, d, h, yaw, rnd, wall=WALL, neon=("neon_pink", "neon_cyan"), roof_kit=True, collide=True,
               occlude=True, front_windows=True):
    """A flat-roofed steel-and-render block (club, arcade, depot): lit windows, neon corner tubes, roof clutter.
    (x, y) = footprint centre; its front faces `yaw`."""
    F = frame((x, y, z), yaw)
    lbox(F, yaw, (w, d, h), 0, 0, 0, wall)
    lbox(F, yaw, (w + 0.3, d + 0.3, 0.35), 0, 0, h, GLOSS)
    lbox(F, yaw, (w + 0.34, d + 0.34, 0.06), 0, 0, h + 0.05, neon[0])
    if front_windows:
        windows_grid(F, w - 0.8, h - 0.5, 3.6, -d / 2 - 0.03, max(2, int(w / 2.4)), max(1, int((h - 3.6) / 3.0)), rnd)
    for sx in (-1, 1):
        line(F(sx * (w / 2 + 0.04), -d / 2 - 0.04, 0.3), F(sx * (w / 2 + 0.04), -d / 2 - 0.04, h), 0.06, neon[1], 4)
    if roof_kit:
        for k in range(2):
            px = (-0.25 + 0.5 * k) * w
            lbox(F, yaw, (1.4, 1.2, 0.9), px, d * 0.15, h + 0.35, "iron", bevel=0.06)
            nk.cyl(0.42, 0.12, F(px, d * 0.15, h + 1.25), "chrome", seg=10)
    if collide:
        nk.collider_box(x, y, w, d, yaw, z0=z - 1.0, z1=z + h + 0.5)
    if occlude and h >= 3.0:
        for ax in (0, 1):
            e = V((w * 0.45, 0, 0)) if ax == 0 else V((0, d * 0.45, 0))
            p, q = F(-e.x, -e.y), F(e.x, e.y)
            nk.occluder((p.x, p.y), (q.x, q.y), z - 0.5, z + h * 0.96)
    return F


def water_tower(x, y, z, r=1.5, h=2.6, legs=3.0):
    """A rooftop water tank on legs (the sheet's skyline punctuation)."""
    for k in range(4):
        a = k * PI / 2 + PI / 4
        line((x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), z), (x + r * 0.7 * math.cos(a), y + r * 0.7 * math.sin(a), z + legs), 0.07, "iron", 4)
    nk.cyl(r, h, (x, y, z + legs), "wood_dark", seg=12)
    for zz in (0.5, 1.3, 2.1):
        nk.torus(r + 0.03, 0.035, (x, y, z + legs + zz), "iron", seg=16, sides=3)
    nk.cyl(r + 0.1, 0.9, (x, y, z + legs + h), "roof_purple", seg=12, r2=0.1)
    nk.torus(r + 0.06, 0.04, (x, y, z + legs + 0.15), "neon_cyan", seg=16, sides=3)


def speaker(x, y, z, yaw, w=1.4, h=2.2, d=1.0):
    F = frame((x, y, z), yaw)
    lbox(F, yaw, (w, d, h), 0, 0, 0, "black", bevel=0.04)
    for k, (zz, rr) in enumerate(((h * 0.3, w * 0.33), (h * 0.72, w * 0.22))):
        nk.cyl(rr, 0.06, F(0, -d / 2 - 0.02, zz), "iron", seg=16, rot=(PI / 2, 0, 0), yaw=yaw)
        nk.torus(rr, 0.035, F(0, -d / 2 - 0.05, zz), "neon_pink" if k else "neon_violet", seg=18, sides=4, rot=(PI / 2, 0, 0), yaw=yaw)
    nk.collider_box(x, y, w, d, yaw, z0=z - 1, z1=z + h + 0.3)


def tour_bus(x, y, z, yaw):
    """The band's tour bus, parked: glossy black and magenta, lit windows, chrome, neon underglow."""
    F = frame((x, y, z), yaw)
    L, W, H = 11.5, 2.6, 3.4
    lbox(F, yaw, (W, L, H - 0.5), 0, 0, 0.5, "velvet_purple", bevel=0.25)
    lbox(F, yaw, (W + 0.04, L - 1.0, 0.9), 0, 0.3, 1.9, "black", bevel=0.1)
    for k in range(8):                                        # windows
        yy = -L / 2 + 1.6 + k * 1.2
        for sx in (-1, 1):
            nk.quad(F(sx * (W / 2 + 0.03), yy, 2.0), F(sx * (W / 2 + 0.03), yy + 0.95, 2.0),
                    F(sx * (W / 2 + 0.03), yy + 0.95, 2.7), F(sx * (W / 2 + 0.03), yy, 2.7), W_AMBER if k % 3 else W_MAG)
    lbox(F, yaw, (W - 0.2, 0.08, 1.3), 0, -L / 2 - 0.02, 1.6, GLASS)              # windscreen
    lbox(F, yaw, (W + 0.06, L + 0.06, 0.08), 0, 0, 1.25, "neon_pink")              # stripe
    lbox(F, yaw, (W - 0.2, L - 0.4, 0.06), 0, 0, 0.32, "neon_cyan")                # underglow strip
    for yy in (-L / 2 + 2.0, L / 2 - 2.4, L / 2 - 3.6):
        for sx in (-1, 1):
            nk.cyl(0.5, 0.36, F(sx * (W / 2 - 0.15), yy, 0.5), "black", seg=12, rot=(0, PI / 2, 0), yaw=yaw)
            nk.cyl(0.25, 0.38, F(sx * (W / 2 - 0.13), yy, 0.5), "chrome", seg=8, rot=(0, PI / 2, 0), yaw=yaw)
    for sx in (-0.8, 0.8):
        nk.sphere(0.16, F(sx, -L / 2 - 0.05, 0.95), "bulb", seg=8, rings=6)
    lbox(F, yaw, (1.6, 2.8, 0.35), 0, 1.5, H, "iron")                               # roof units
    nk.collider_box(x, y, W + 0.2, L + 0.2, yaw, z0=z - 1, z1=z + H + 0.5)
    return F


def puddle(x, y, z, rx, ry, rot=0.0, seg=14):
    """A flat puddle: a mirror-dark ellipse a few millimetres above the asphalt."""
    c, s = math.cos(rot), math.sin(rot)
    pts = []
    for k in range(seg):
        a = k / seg * math.tau
        w = 1.0 + 0.18 * math.sin(3 * a + x) + 0.1 * math.cos(5 * a + y)
        px, py = rx * math.cos(a) * w, ry * math.sin(a) * w
        pts.append((x + c * px - s * py, y + s * px + c * py, z + 0.045))
    nk.add(pts, [list(range(seg))], PUDDLE)


def rock_lump(x, y, z, sx, sy, sz, seed=0, mat="rock"):
    """An angular boulder (for the cliff of the coaster's tunnel)."""
    import random
    R = random.Random(seed)
    nk.sphere(1.0, (x, y, z), mat, seg=7, rings=5, scale=(sx * R.uniform(0.85, 1.15), sy * R.uniform(0.85, 1.15), sz), smooth=False)


def vault(a, b, half_w, spring, rise, mat="rock", seg=10, thick=1.2, inner="black"):
    """An arched tunnel roof along the 2D line a-b: inner face `inner`, outer face `mat`."""
    A, B = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    d = (B - A).normalized()
    s = V((-d.y, d.x, 0))
    rings = []
    for k in range(seg + 1):
        t = PI * k / seg
        rings.append((math.cos(t), math.sin(t)))
    for r_, m, flip in ((half_w, inner, True), (half_w + thick, mat, False)):
        verts, faces = [], []
        for P in (A, B):
            for cx, cz in rings:
                q = P + s * (cx * r_)
                verts.append((q.x, q.y, spring + cz * (rise + (r_ - half_w))))
        n = seg + 1
        for k in range(seg):
            f = [k, k + 1, n + k + 1, n + k]
            faces.append(f[::-1] if flip else f)
        nk.add(verts, faces, m)


def crag(x, y, z, w, d, h, seed=0, mat="rock", top="stone_gothic"):
    """A jagged rock pillar for the backdrop: an irregular tapering prism of three rings with a dark crown."""
    import random
    Rr = random.Random(seed)
    n = 8
    base = []
    for k in range(n):
        a = k / n * math.tau + Rr.uniform(-0.22, 0.22)
        r = Rr.uniform(0.7, 1.0)
        base.append((math.cos(a) * w / 2 * r, math.sin(a) * d / 2 * r))
    rings = [(0.0, 1.0, 0.0, 0.0), (0.45, Rr.uniform(0.7, 0.85), Rr.uniform(-0.6, 0.6), Rr.uniform(-0.6, 0.6)),
             (0.82, Rr.uniform(0.45, 0.6), Rr.uniform(-1.0, 1.0), Rr.uniform(-1.0, 1.0)), (1.0, 0.18, Rr.uniform(-1.2, 1.2), Rr.uniform(-1.2, 1.2))]
    verts = []
    for t, k, ox, oy in rings:
        for px, py in base:
            j = Rr.uniform(0.9, 1.1)
            verts.append((x + px * k * j + ox, y + py * k * j + oy, z + h * t * Rr.uniform(0.94, 1.0) if t < 1 else z + h))
    faces = []
    for r_ in range(len(rings) - 1):
        for i in range(n):
            a0, a1 = r_ * n + i, r_ * n + (i + 1) % n
            faces.append([a0, a1, a1 + n, a0 + n])
    nk.add(verts[:3 * n], faces[:2 * n], mat)
    nk.add(verts, faces[2 * n:] + [list(range(3 * n, 4 * n))], top)


def neon_wings(F, x, y, z, s, mats=("neon_pink", "neon_cyan", "neon_violet"), r=0.07):
    """A pair of neon wings with a heart between them (the Neon Wings photo wall); s = half span."""
    for side in (-1, 1):
        for k, m in enumerate(mats + mats[:1]):
            t = k / 3.0
            pts = []
            for j in range(13):
                u = j / 12
                px = side * (0.12 + u * (0.55 + 0.45 * (1 - t))) * s
                pz = (0.15 + 0.55 * math.sin(PI * u * 0.9) * (1 - 0.5 * t) - 0.45 * t * u) * s
                pts.append(F(x + px, y, z + pz))
            nk.tube(pts, r, m, sides=4)
            nk.tube([pts[-1], F(x + side * 0.12 * s, y, z - 0.05 * s)], r * 0.6, m, sides=3)
    nk.tube([F(*p) for p in heart_pts(x, z + 0.05 * s, 0.32 * s, y, 32)], r * 1.3, "neon_gold", sides=5, closed=True)


# ================================================================== round 2: blocks, screens, steel, set pieces
# Every hero model below is a fallback for an asset module another agent is building (docs/maps/ASSETS.md).
# Each public generator first tries the module; swapping one in is a change here only.
import random as _random

BRICK = "stone_gothic"                       # dark violet-grey block masonry (textured by the web)
BAND = "marble_dark"                         # stone bands and cornices
CAVE = nk.mat_def("circuit_cave_glow", "#ff6ac0", 0.5, 0.0, "#ff2e9e", 1.3)
SCR_D = nk.mat_def("circuit_screen_dark", "#140c2a", 0.3, 0.0, "#24104e", 0.6)


def _mod(name):
    try:
        return __import__(name)
    except ImportError:
        return None


def light_hook(name, **kw):
    """A call site for the lighting agent (blender/scripts/nklight.py): wet road, sign spill, stage beams, haze.
    Does nothing until that module exists and offers `name`."""
    m = _mod("nklight")
    if m is not None and hasattr(m, name):
        try:
            return getattr(m, name)(**kw)
        except TypeError as e:
            print("light_hook", name, "skipped:", e)
    return None


def bead(points, spacing=1.2, r=0.07, lanterns=4):
    """Gold lantern beading (the sheet's lamps on every rail, parapet and wall cap) along a 3D polyline: one
    BULBS mark, plus a bigger lantern every `lanterns` bulbs."""
    P = [tuple(V(p)) for p in points]
    L = _mod("nklight") if BULB_MARKS else None
    if L is not None and len(P) >= 2:
        L.bulbs(P, spacing=spacing, color=GOLD, size=0.32, intensity=1.1)
        if lanterns:
            L.bulbs(P, spacing=spacing * lanterns, color="#ffb040", size=0.62, intensity=1.3, lift=0.04)
        return
    Q = [V(p) for p in points]
    for a, b in zip(Q, Q[1:]):
        if (b - a).length > 0.05:
            bulb_line(a, b, spacing, r)


def face_quad(F, x0, x1, z0, z1, y, mat):
    """A rectangle in the facade plane local y (front faces local -Y)."""
    nk.quad(F(x0, y, z0), F(x1, y, z0), F(x1, y, z1), F(x0, y, z1), mat)


def arch_window(F, x, z0, w, h, y, mat, seg=5):
    """A tall round-headed window pane (one n-gon) in the facade plane."""
    zs = z0 + h - w / 2
    pts = [F(x - w / 2, y, z0), F(x + w / 2, y, z0)]
    for k in range(seg + 1):
        a = PI * k / seg
        pts.append(F(x + w / 2 * math.cos(a), y, zs + w / 2 * math.sin(a)))
    nk.add(pts, [list(range(len(pts)))], mat)
    return pts


def screen(F, yaw, x, y, z, w, h, pattern="eq", seed=0):
    """A lit screen with something on it (never a blank panel): a black bezel, a dark glowing ground and a drawn
    pattern: eq (equaliser bars), heart (pixel heart), scan (scan lines and a heart), wave, board (departures)."""
    R = _random.Random(seed)
    lbox(F, yaw, (w + 0.24, 0.12, h + 0.24), x, y + 0.06, z - 0.12, "black", bevel=0.03)
    face_quad(F, x - w / 2, x + w / 2, z, z + h, y - 0.02, SCR_D)    # (2 cm proud of the bezel's front: 5 mm fought it)
    yy = y - 0.04
    if pattern == "eq":
        n = max(6, int(w / 0.35))
        bw = w / n
        for k in range(n):
            hh = h * (0.2 + 0.7 * abs(math.sin(k * 0.9 + seed)) * R.uniform(0.6, 1.0))
            face_quad(F, x - w / 2 + bw * (k + 0.15), x - w / 2 + bw * (k + 0.85), z + 0.08, z + 0.08 + hh, yy,
                      "neon_cyan" if k % 3 else "neon_pink")
    elif pattern == "heart":
        mask = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")
        px = min(w / 9, h / 8)
        for r_, row in enumerate(mask):
            for c, ch in enumerate(row):
                if ch == "1":
                    cx, cz = x + (c - 3) * px, z + h / 2 + (2.5 - r_) * px
                    face_quad(F, cx - px * 0.42, cx + px * 0.42, cz - px * 0.42, cz + px * 0.42, yy, SCR_P)
    elif pattern == "scan":
        for k in range(1, 10):
            zz = z + h * k / 10
            face_quad(F, x - w / 2 + 0.05, x + w / 2 - 0.05, zz - 0.025, zz + 0.025, yy, SCR_B)
        nk.tube([F(p[0], yy - 0.01, p[2]) for p in heart_pts(x, z + h / 2, min(w, h) * 0.55, 0, 24)], 0.03, "neon_pink",
                sides=3, closed=True)
    elif pattern == "wave":
        pts = [F(x - w / 2 + w * k / 24, yy - 0.01, z + h / 2 + h * 0.32 * math.sin(k / 24 * math.tau * 2 + seed)) for k in range(25)]
        nk.tube(pts, 0.035, "neon_cyan", sides=3)
        face_quad(F, x - w / 2 + 0.05, x + w / 2 - 0.05, z + h / 2 - 0.015, z + h / 2 + 0.015, yy, "neon_violet")
    elif pattern == "board":
        rows = max(3, int(h / 0.32))
        for r_ in range(rows):
            zz = z + h - (r_ + 0.8) * h / rows
            x0 = x - w / 2 + 0.12
            for c in range(R.randint(3, 5)):
                ww = R.uniform(0.25, 0.7)
                if x0 + ww > x + w / 2 - 0.1:
                    break
                face_quad(F, x0, x0 + ww, zz, zz + h / rows * 0.5, yy, "neon_gold" if c == 0 else "neon_cyan")
                x0 += ww + 0.12


def banner(x, y, z, yaw, h=2.6, w=0.9):
    """A crimson banner with a gold heart hung from a bracket (top at z), front facing yaw."""
    F = frame((x, y, 0), yaw)
    line(F(0, 0.55, z + 0.05), F(0, -0.05, z + 0.05), 0.035, "iron", 4)
    line(F(-w / 2 - 0.08, -0.05, z), F(w / 2 + 0.08, -0.05, z), 0.03, "gold", 4)
    lbox(F, yaw, (w, 0.05, h), 0, -0.05, z - h, "velvet_red")
    nk.add([F(-w / 2, -0.05, z - h), F(0, -0.05, z - h - 0.35), F(w / 2, -0.05, z - h)], [[0, 1, 2]], "velvet_red")
    neon_heart(F, 0, -0.1, z - h * 0.42, w * 0.55, "neon_gold", r=0.028, n=16, sides=3)
    line(F(-w / 2, -0.09, z - 0.18), F(w / 2, -0.09, z - 0.18), 0.02, "gold", 3)


def awning(F, x0, x1, z, depth, mat="velvet_red", glow="neon_pink", y=0.0):
    """A sloping shop awning on the facade plane y, from x0 to x1, top edge at z."""
    nk.add([F(x0, y - depth, z - 0.55), F(x1, y - depth, z - 0.55), F(x1, y, z), F(x0, y, z)], [[0, 1, 2, 3]], mat)
    nk.add([F(x0, y - depth, z - 0.55), F(x0, y - depth, z - 0.85), F(x1, y - depth, z - 0.85), F(x1, y - depth, z - 0.55)],
           [[3, 2, 1, 0]], mat)
    nk.tube([F(x0, y - depth - 0.02, z - 0.86), F(x1, y - depth - 0.02, z - 0.86)], 0.03, glow, sides=4)


def shopfront(F, yaw, x0, x1, y, z, R, glow="neon_pink", awn="velvet_red", door=True):
    """A lit ground-floor shopfront on the facade plane y between x0 and x1: window band, door, awning."""
    w = x1 - x0
    # a dark warm interior behind the glass (review r3 #2: not a white grid), a transom of small lit panes over
    # it, and something glowing on a shelf in every bay
    face_quad(F, x0 + 0.2, x1 - 0.2, z + 0.45, z + 2.7, y - 0.03, INTERIOR)
    nb = max(2, int(w / 1.6))
    bw = (w - 0.4) / nb
    tint = lit_pane(R)
    for k in range(nb):
        xa = x0 + 0.2 + bw * k
        if k:
            lbox(F, yaw, (0.08, 0.06, 2.25), xa, y - 0.05, z + 0.45, "iron")
        face_quad(F, xa + 0.1, xa + bw - 0.1, z + 2.2, z + 2.62, y - 0.06, tint)
        if door and abs(xa + bw / 2 - (x0 + w / 2)) < 0.6 + bw / 2 - 0.25:
            continue
        cx, sw = xa + bw / 2, min(0.9, bw - 0.5) * R.uniform(0.6, 1.0)
        zz = z + R.uniform(0.9, 1.35)
        face_quad(F, cx - sw / 2, cx + sw / 2, zz, zz + R.uniform(0.3, 0.6), y - 0.06, (SCR_P, W_AMBER, SCR_B, W_AMBER)[int(R.random() * 4)])
    lbox(F, yaw, (w - 0.4, 0.06, 0.07), (x0 + x1) / 2, y - 0.05, z + 2.12, "iron")
    if door:
        face_quad(F, x0 + w / 2 - 0.6, x0 + w / 2 + 0.6, z, z + 2.12, y - 0.09, "black")   # (the plinth course stands 8 cm out: the door 3 cm in front of it)
        face_quad(F, x0 + w / 2 - 0.42, x0 + w / 2 + 0.42, z + 1.2, z + 1.95, y - 0.12, W_AMBER)
    lbox(F, yaw, (w, 0.14, 0.18), (x0 + x1) / 2, y - 0.07, z + 2.75, BAND)
    awning(F, x0 + 0.1, x1 - 0.1, z + 3.35, 1.3, awn, glow, y)


def roof_kit(F, yaw, w, d, top, R, tank=True):
    """Roof clutter (sheet): two HVAC units, a water tank on legs, a stair hut with a lit door, a lit skylight."""
    for k in range(2):
        px, py = (-0.28 + 0.3 * k) * w, (0.22 - 0.1 * k) * d
        lbox(F, yaw, (1.5, 1.1, 0.95), px, py, top, "iron", bevel=0.05)
        q = F(px, py, top + 0.95)
        nk.cyl(0.38, 0.1, q, "chrome", seg=8, smooth=False)
        nk.cyl(0.3, 0.03, q + V((0, 0, 0.1)), "neon_cyan", seg=8)
    hx, hy = 0.3 * w, -0.2 * d
    lbox(F, yaw, (2.0, 2.0, 2.3), hx, hy, top, BRICK)
    lbox(F, yaw, (2.2, 2.2, 0.15), hx, hy, top + 2.3, GLOSS)
    face_quad(F, hx - 0.45, hx + 0.45, top, top + 1.9, hy - 1.02, W_AMBER)
    sx, sy = -0.05 * w, -0.25 * d
    nk.add([F(sx - 1.0, sy - 0.7, top + 0.1), F(sx + 1.0, sy - 0.7, top + 0.1), F(sx + 1.0, sy + 0.7, top + 0.7),
            F(sx - 1.0, sy + 0.7, top + 0.7)], [[0, 1, 2, 3]], W_AMBER)
    if tank and min(w, d) > 6.5:
        q = F(-0.3 * w, -0.22 * d, top)
        water_tower(q.x, q.y, top, r=1.05, h=2.0, legs=2.2)


def tenement(x, y, z, w, d, floors, yaw, seed=0, storey=3.6, parapet=0.9, shop=True, sides=4, fire_escape=True,
             roof=True, collide=True, occlude=True, glow=("neon_pink", "neon_cyan"), lit=0.7, awn="velvet_red",
             bead_spacing=1.2):
    """A Velvet Circuit block (fallback for asset_circuitblock): dark violet masonry, stone string courses, tall
    round-headed windows lit magenta/amber/violet (lit = share lit), a lit shopfront with an awning on the front,
    a steel fire escape on the right flank, a neon cornice, a parapet beaded with gold lamps, roof clutter.
    (x, y) = footprint centre, w along the front, d deep, front faces yaw. floors 1..6, storey 3.2..4.2 m.
    sides = how many facades get windows (1 front, 2 + back, 4 all). Returns a dict: F, top (parapet top), roof."""
    R = _random.Random(seed)
    F = frame((x, y, z), yaw)
    H = floors * storey
    lbox(F, yaw, (w, d, H + 0.6), 0, 0, -0.6, BRICK)
    lbox(F, yaw, (w + 0.16, d + 0.16, 0.5), 0, 0, -0.1, BAND)
    for f in range(1, floors):
        lbox(F, yaw, (w + 0.14, d + 0.14, 0.2), 0, 0, f * storey - 0.2, BAND)
    lbox(F, yaw, (w + 0.5, d + 0.5, 0.36), 0, 0, H, GLOSS)
    pz = H + 0.36
    nk.quad(F(-w / 2, -d / 2, pz + 0.02), F(w / 2, -d / 2, pz + 0.02), F(w / 2, d / 2, pz + 0.02), F(-w / 2, d / 2, pz + 0.02), ROOF)
    for (sx, sy, lx, ly) in ((0, -1, w + 0.5, 0.3), (0, 1, w + 0.5, 0.3), (-1, 0, 0.3, d - 0.1), (1, 0, 0.3, d - 0.1)):
        lbox(F, yaw, (lx, ly, parapet), sx * (w / 2 + 0.1), sy * (d / 2 + 0.1), pz, BRICK)
    corners = [F(-w / 2 - 0.27, -d / 2 - 0.27, H + 0.18), F(w / 2 + 0.27, -d / 2 - 0.27, H + 0.18),
               F(w / 2 + 0.27, d / 2 + 0.27, H + 0.18), F(-w / 2 - 0.27, d / 2 + 0.27, H + 0.18)]
    nk.tube(corners, 0.05, glow[0], sides=4, closed=True)
    top = pz + parapet
    bead([F(-w / 2 - 0.1, -d / 2 - 0.1, top + 0.08), F(w / 2 + 0.1, -d / 2 - 0.1, top + 0.08),
          F(w / 2 + 0.1, d / 2 + 0.1, top + 0.08), F(-w / 2 - 0.1, d / 2 + 0.1, top + 0.08),
          F(-w / 2 - 0.1, -d / 2 - 0.1, top + 0.08)], bead_spacing)
    # the four facades: (yaw offset, centre offset, facade length)
    faces = [(0.0, (0, -d / 2), w), (PI, (0, d / 2), w), (PI / 2, (w / 2, 0), d), (-PI / 2, (-w / 2, 0), d)][:max(1, sides)]
    if sides == 3:
        faces = faces[:1] + faces[2:4]
    for k, (dy, off, L) in enumerate(faces):
        c = F(off[0], off[1], 0)
        Fs = frame((c.x, c.y, z), yaw + dy)
        cols = max(1, int((L - 1.0) / 2.5))
        ww = min(1.25, L / cols * 0.5)
        for f in range(floors):
            if f == 0 and k == 0 and shop:
                shopfront(Fs, yaw + dy, -L / 2 + 0.3, L / 2 - 0.3, -0.03, 0.0, R, glow[f % 2], awn)
                continue
            for cI in range(cols):
                cx = -L / 2 + L * (cI + 0.5) / cols
                lit_here = R.random() < (lit if f else lit * 0.6)
                mat = lit_pane(R) if lit_here else "black"
                z0 = f * storey + 0.55
                pts = arch_window(Fs, cx, z0, ww, storey - 1.05, -0.03 - PANE, mat)
                lbox(Fs, yaw + dy, (ww + 0.3, 0.12, 0.1), cx, -0.06, z0 - 0.12, BAND)          # sill
                if f == floors - 1 and k == 0:                                                   # neon on the top arches
                    nk.tube([p + (Fs(0, -0.05, 0) - Fs(0, 0, 0)) for p in pts[2:]], 0.025, glow[1], sides=3)
    if fire_escape and floors >= 2:
        dy, off, L = PI / 2, (w / 2, 0), d
        c = F(off[0], off[1], 0)
        Fs = frame((c.x, c.y, z), yaw + PI / 2)
        for f in range(1, floors):
            zz = f * storey + 0.05
            lbox(Fs, yaw + PI / 2, (3.0, 1.1, 0.08), d * 0.12, -0.6, zz, "iron")
            for a, b in (((-1.5, -1.15), (1.5, -1.15)), ((-1.5, -1.15), (-1.5, -0.05)), ((1.5, -1.15), (1.5, -0.05))):
                line(Fs(d * 0.12 + a[0], a[1], zz + 1.0), Fs(d * 0.12 + b[0], b[1], zz + 1.0), 0.03, "iron", 3)
            line(Fs(d * 0.12 - 1.3, -0.6, zz), Fs(d * 0.12 + 1.3, -0.6, zz - storey + 0.1 if f > 1 else zz - 1.4), 0.05, "iron", 4)
            for sx in (-1.45, 1.45):
                line(Fs(d * 0.12 + sx, -1.12, zz), Fs(d * 0.12 + sx, -1.12, zz + 1.0), 0.025, "iron", 3)
    if roof:
        roof_kit(F, yaw, w, d, pz, R)
    if collide:
        nk.collider_box(x, y, w, d, yaw, z0=z - 1.0, z1=z + H + 0.5)
    if occlude and H >= 3.0:
        for ax in (0, 1):
            e = V((w * 0.42, 0, 0)) if ax == 0 else V((0, d * 0.42, 0))
            p, q = F(-e.x, -e.y), F(e.x, e.y)
            nk.occluder((p.x, p.y), (q.x, q.y), z - 0.5, z + H * 0.96)
    return {"F": F, "top": z + top, "roof": z + pz, "H": H}


BLOCK_GROUNDS = ("club", "arcade", "cafe", "club", "arcade", "blank")
BLOCK_SIGNS = (("heart", "pink", "red"), ("bolt", "pink", None), ("guitar", "pink", "cyan"), ("star", "gold", "pink"))
BLOCK_NEON = (("pink", "cyan"), ("violet", "pink"), ("cyan", "pink"), ("pink", "violet"))


def block_height(floors, storey=3.6, parapet=0.9):
    """Height of a block (to the parapet top) of `floors` storeys, whichever generator draws it."""
    if _mod("asset_circuitblock") is not None and floors >= 3:
        return 4.6 + (floors - 1) * storey + 0.4 + parapet
    return floors * storey + 0.36 + parapet


def block(x, y, z, w, d, floors, yaw, seed=0, sign=True, **kw):
    """One Circuit block: asset_circuitblock when it exists and the footprint suits it (front 7..26 m, depth 8..16 m,
    3..5 storeys), else tenement(). The land gets {F, top, roof, H} back either way; colliders and occluders here."""
    m = _mod("asset_circuitblock")
    if m is not None and floors >= 3 and 7.0 <= w <= 26.0 and 8.0 <= d <= 16.0:
        R = _random.Random(seed)
        opts = dict(width=w, depth=d, storeys=min(5, floors), storey_h=kw.get("storey", 3.6), parapet_h=kw.get("parapet", 0.9),
                    ground=BLOCK_GROUNDS[seed % len(BLOCK_GROUNDS)] if kw.get("shop", True) else "blank",
                    neon=BLOCK_NEON[seed % len(BLOCK_NEON)], bulbs=kw.get("bead_spacing", 1.2), bulb_mesh=not BULB_MARKS, seed=seed,
                    fire_escape=("left", "right", None)[seed % 3] if kw.get("fire_escape", True) else None,
                    bead_storeys=seed % 2 == 0, windows="arched" if seed % 3 else "grid",
                    wall=("violet", "plum", "slate", "soot")[seed % 4], neon_strips=("corners", "pilasters", "centre")[seed % 3])
        if sign and w >= 9.0:
            shape, c1, c2 = BLOCK_SIGNS[seed % len(BLOCK_SIGNS)]
            opts["sign"] = dict(shape=shape, size=min(4.2, w * 0.3), color=c1, mount="wall", at=(0, None))
            if c2:
                opts["sign"]["color2"] = c2
        opts.update(kw.get("opts", {}))
        r = m.build(x, y, z, yaw=yaw, **opts)
        c = r["collider"]
        ring = [(cx, cy, z + r["height"] + 0.06) for cx, cy in r["corners"]]
        L = _mod("nklight")
        if L is not None:                                  # the kit's parapet / string-course rows as BULBS marks
            for row in r.get("bulb_rows", ()):
                L.bulbs(row["points"], spacing=row["spacing"], color=GOLD, size=0.32, intensity=1.1, closed=row["closed"])
                L.bulbs(row["points"], spacing=row["spacing"] * 4, color="#ffb040", size=0.62, intensity=1.3, closed=row["closed"])
        if L is not None:                                  # a warm lantern on every parapet corner
            L.bulb_points([p for p in ring], color="#ffb040", pattern="steady", size=0.9, intensity=1.4)
        if kw.get("collide", True):
            nk.collider_box(c["cx"], c["cy"], c["sx"], c["sy"], c["yaw"], z0=c["z0"], z1=z + r["height"])
        F = frame((x, y, z), yaw)
        H = r["height"]
        if kw.get("occlude", True):
            for ax in (0, 1):
                e = V((w * 0.42, 0, 0)) if ax == 0 else V((0, d * 0.42, 0))
                p, q = F(-e.x, -e.y), F(e.x, e.y)
                nk.occluder((p.x, p.y), (q.x, q.y), z - 0.5, r["roof_z"] - 0.2)
        return {"F": F, "top": z + H, "roof": r["roof_z"], "H": H, "asset": r}
    kw.pop("opts", None)
    return tenement(x, y, z, w, d, floors, yaw, seed, **kw)


def trestle_bent(T, i, g, half=2.0, prev=None, n=0, collide=True, step=4.0):
    """A trestle bent under track sample i (fallback for asset_coaster's supports): two vertical 0.34 m legs
    2*half apart from ground g, a ledger and X bracing every `step` metres, a cap beam under the spine, a cyan
    tube up one leg. prev = the previous bent's return value: its ledgers are tied to this one's.
    Returns (feet, levels) where levels = [(a, b)] ledger end points."""
    p, tan, U, L = T.FR[i]
    head = p - U * 0.95
    side = V((-tan.y, tan.x, 0))
    side = side.normalized() if side.length > 1e-6 else V((1, 0, 0))
    cap = head.z - 0.35
    feet = [V((head.x, head.y, g)) + side * half * s for s in (-1, 1)]
    for k, f in enumerate(feet):
        line(f, V((f.x, f.y, cap)), 0.17, STEEL, 6)
        nk.cyl(0.42, 0.3, f, "iron", seg=8, smooth=False)
        nk.torus(0.4, 0.04, f + V((0, 0, 0.32)), "neon_cyan", seg=10, sides=3)
        if collide:
            nk.collider_circle(f.x, f.y, 0.4, z0=g - 1, z1=g + 4)
    line(feet[0] + V((0.2, 0, 0.6)), V((feet[0].x + 0.2, feet[0].y, cap - 0.3)), 0.035, "neon_cyan", 3)
    a, b = V((feet[0].x, feet[0].y, cap)), V((feet[1].x, feet[1].y, cap))
    line(a, b, 0.12, STEEL, 5)
    line((a + b) / 2, head, 0.14, STEEL, 5)
    levels = []
    nlev = max(1, int((cap - g) // step))
    zs = [g + (cap - g) * k / nlev for k in range(nlev + 1)]
    for k in range(1, len(zs)):
        z0, z1 = zs[k - 1], zs[k]
        A0, B0 = V((feet[0].x, feet[0].y, z0)), V((feet[1].x, feet[1].y, z0))
        A1, B1 = V((feet[0].x, feet[0].y, z1)), V((feet[1].x, feet[1].y, z1))
        line(A0 + V((0, 0, 0.3)), B1 - V((0, 0, 0.1)), 0.05, STEEL, 3)
        line(B0 + V((0, 0, 0.3)), A1 - V((0, 0, 0.1)), 0.05, STEEL, 3)
        if k < len(zs) - 1:
            line(A1, B1, 0.08, STEEL, 4)
        levels.append((A1, B1))
    if prev is not None:
        pfeet, plev = prev
        for (pa, pb), (qa, qb) in zip(plev, levels):
            if abs(pa.z - qa.z) < 2.5 and (pa - qa).length < 9.5:
                line(pa, qa, 0.06, STEEL, 3)
                line(pb, qb, 0.06, STEEL, 3)
    nk.box((0.6, 0.6, 0.3), head - V((0, 0, 0.1)), "chrome", yaw=math.atan2(tan.y, tan.x))
    return feet, levels


def stage_shell(x, y, z, yaw, w=22.0, d=11.0, h=12.0):
    """The Soundcheck stage shell (fallback for asset_stageshell): a half-barrel truss roof on four truss towers,
    edged in magenta tube and gold lamps, a lighting bar of 16 fixtures, two PA towers of four cabinets, a drum
    riser. (x, y) = centre of the footprint, the open front faces yaw. Returns the anchors."""
    m = _mod("asset_stageshell")
    if m is not None:
        r = m.build(x, y, z, yaw=yaw, span=w, depth=d, height=h, led=False, deck_h=1.2, seed=3)
        for c in r.get("colliders", []):
            if c["kind"] == "circle":
                nk.collider_circle(c["x"], c["y"], c["r"], z0=z - 1, z1=z + 4)
            else:
                nk.collider_box(c["x"], c["y"], c["sx"], c["sy"], c.get("yaw", yaw), z0=c.get("z0", z - 1), z1=c["z1"])
        return r
    F = frame((x, y, z), yaw)
    spring = h * 0.55
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = F(sx * (w / 2 - 0.6), sy * (d / 2 - 0.6), 0)
            lattice((q.x, q.y, z), (q.x, q.y, z + spring), 0.55, STEEL, 0.08, neon="neon_cyan", yaw=yaw)
            nk.collider_box(q.x, q.y, 1.3, 1.3, yaw, z0=z - 1, z1=z + 4)
    ribs = []
    for k in range(5):
        ly = -d / 2 + 0.6 + (d - 1.2) * k / 4
        outer = [F((w / 2 - 0.6) * math.cos(PI * j / 16), ly, spring + (h - spring) * math.sin(PI * j / 16)) for j in range(17)]
        inner = [F((w / 2 - 1.4) * math.cos(PI * j / 16), ly, spring - 0.2 + (h - spring - 1.0) * math.sin(PI * j / 16)) for j in range(17)]
        nk.tube(outer, 0.13, STEEL, sides=6)
        nk.tube(inner, 0.09, STEEL, sides=5)
        for j in range(16):
            line(outer[j], inner[j + 1] if j % 2 == 0 else inner[j], 0.04, STEEL, 3)
        ribs.append(outer)
        if k in (0, 4):
            nk.tube([p + (F(0, -0.25 if k == 0 else 0.25, 0) - F(0, 0, 0)) for p in outer], 0.09, "neon_pink", sides=5)
            bead([p + V((0, 0, 0.25)) for p in outer], 1.0, 0.08)
    for j in range(0, 17, 2):                                   # purlins
        nk.tube([r[j] for r in ribs], 0.06, STEEL, sides=4)
    for k in range(4):                                          # roof skin, dark, between the ribs
        for j in range(16):
            nk.quad(ribs[k][j], ribs[k + 1][j], ribs[k + 1][j + 1], ribs[k][j + 1], GLOSS)
    bar_z = spring - 0.6
    line(F(-w / 2 + 1.2, -d / 2 + 1.6, bar_z), F(w / 2 - 1.2, -d / 2 + 1.6, bar_z), 0.1, STEEL, 5)
    for k in range(16):
        q = F(-w / 2 + 2.0 + (w - 4.0) * k / 15, -d / 2 + 1.6, bar_z - 0.45)
        nk.cyl(0.2, 0.4, q, "black", seg=6, smooth=False)
        nk.sphere(0.13, q - V((0, 0, 0.02)), "bulb" if k % 3 else "neon_cyan", seg=6, rings=4)
    for sx in (-1, 1):                                          # PA towers
        for k in range(4):
            q = F(sx * (w / 2 + 1.0), -d / 2 + 1.0, 0)
            speaker(q.x, q.y, z + k * 2.0, yaw, 1.6, 1.95, 1.2)
    q = F(0, d / 2 - 3.0, 0)
    lbox(F, yaw, (4.0, 3.0, 0.6), 0, d / 2 - 3.0, 1.2, GLOSS)
    lbox(F, yaw, (4.1, 3.1, 0.05), 0, d / 2 - 3.0, 1.8, "neon_violet")
    return {"floor": z + 1.2, "front": F(0, -d / 2, 0), "bar": F(0, -d / 2 + 1.6, bar_z)}


def cascade(x, y0, w, top, bottom, steps=3, group=None):
    """A stepped waterfall facing west from the cliff (x = its face), y0..y0+w, from top down to bottom:
    each fall drops onto a rock lip with a pool ledge and a cloud of mist."""
    drop = (top - bottom) / steps
    for k in range(steps):
        zh = top - k * drop
        zl = zh - drop
        xk = x - k * 0.9
        nk.waterfall((xk - 0.35, y0 + w / 2, zh), drop, width=w, yaw=-PI / 2, mist=1.0 if k == steps - 1 else 0.6,
                     seed=int(y0) + k, id="circuit_fall")
        nk.box((2.2, w + 1.4, 0.7), (xk - 0.9, y0 + w / 2, zl - 0.7), "rock")
        rock_lump(xk - 0.6, y0 - 0.5, zl - 0.2, 0.9, 0.8, 0.9, seed=k + int(y0))
        rock_lump(xk - 0.6, y0 + w + 0.5, zl - 0.2, 0.9, 0.8, 1.0, seed=k + 7 + int(y0))


def cave_mouth(x, y, z, r, yaw, seed=0):
    """A cave mouth glowing magenta from inside: a ring of crags round an emissive lining (front faces yaw)."""
    R = _random.Random(seed)
    F = frame((x, y, 0), yaw)
    n = 11
    for k in range(n):
        a = -0.15 + (PI + 0.3) * k / (n - 1)
        rr = r * R.uniform(1.0, 1.2)
        q = F(rr * math.cos(a), R.uniform(-0.4, 0.4), z + rr * math.sin(a))
        rock_lump(q.x, q.y, q.z - 1.0, R.uniform(1.4, 2.2), R.uniform(1.2, 1.8), R.uniform(1.6, 2.6), seed=seed + k)
    lining = []
    for j in range(13):
        a = PI * j / 12
        lining.append((r * 0.92 * math.cos(a), r * 0.92 * math.sin(a)))
    verts = [F(px, dy, z + pz) for dy in (0.3, 4.0) for px, pz in lining]
    faces = [[j, j + 1, 13 + j + 1, 13 + j] for j in range(12)]
    nk.add(verts, faces, CAVE)


def clean_mesh(verbose=True):
    """Drop what Blender's mesh validation rejects (it then warns "Mesh static_<material> is not valid"): faces
    that name a vertex twice or have fewer than three corners, zero-area faces, and a second face on the same
    corners as another (the same positions to a millimetre: the bake welds them, and Blender then keeps one of
    the pair anyway; they are the hidden faces where two wall segments abut). Works on nk's buckets just before
    nk.export; prints what it removed, per material, with one place each so the source can be fixed."""
    total = {}
    for (g, m, c), b in nk._buckets.items():
        Vs, Fs, Ss = b["v"], b["f"], b["s"]
        seen, keep, bad = set(), [], []
        for i, f in enumerate(Fs):
            why = None
            if len(f) < 3 or len(set(f)) < len(f):
                why = "index"
            else:
                key = frozenset((round(Vs[j].x, 3), round(Vs[j].y, 3), round(Vs[j].z, 3)) for j in f)
                if len(key) < len(f):
                    why = "point"
                else:
                    n = V((0, 0, 0))
                    for k in range(1, len(f) - 1):
                        n += (Vs[f[k]] - Vs[f[0]]).cross(Vs[f[k + 1]] - Vs[f[0]])
                    if n.length < 1e-7:
                        why = "area"
                    elif key in seen:
                        why = "double"
                    seen.add(key)
            if why:
                bad.append((why, tuple(round(x, 2) for x in Vs[f[0]])))
            else:
                keep.append(i)
        if bad:
            b["f"] = [Fs[i] for i in keep]
            b["s"] = [Ss[i] for i in keep]
            t = total.setdefault(m, {})
            for why, at in bad:
                t.setdefault(why, []).append(at)
    if verbose:
        for m, t in sorted(total.items()):
            print("CLEAN", m, {w: (len(a), a[:3]) for w, a in t.items()})
    return total


def cap_lantern(x, y, z, size=0.35, color="#ffb040"):
    """A lantern on a wall cap (sheet: one every few metres along the east and north walls): a small gilt cage
    with a dark cap, its light an nklight glow (no emissive mesh, so nothing doubles)."""
    nk.box((size * 0.5, size * 0.5, 0.25), (x, y, z), "iron")
    nk.box((size, size, size * 1.1), (x, y, z + 0.25), "gold")
    nk.cyl(size * 0.8, size * 0.5, (x, y, z + 0.25 + size * 1.1), "iron", seg=4, r2=0.03, smooth=False)
    L = _mod("nklight")
    if L is not None:
        L.glow((x, y, z + 0.25 + size * 0.55), color=color, size=1.2, intensity=1.0)


def sign_spill(pos, yaw, w, h, color, floor=None, out=2.0, k=1.5, card=0.5, pool=0.6, pool_r=4.0):
    """What a big neon sign throws (review r3 #8): a soft wash of its colour on the wall behind it, k times the
    sign's size (pos = the sign's centre on the wall, yaw = the way it faces), and, with floor = the z of the
    street below, a small real pool of the same colour `out` metres in front of the wall."""
    L = _mod("nklight")
    if L is None:
        return
    L.glow_card(tuple(pos), yaw, w * k, h * k, color=color, intensity=card)
    if floor is not None:
        L.pool((pos[0] + math.sin(yaw) * out, pos[1] - math.cos(yaw) * out, floor + 1.6), r=pool_r, color=color, intensity=pool)


def fall_lip(x, y0, w, z, seed=0, mat="rock"):
    """The rock lip a waterfall strikes and leaps from: a slab standing out of the cliff face (x = its front
    edge, the cliff is east of it) across y0..y0+w with its top at z, a rounded lump at either end."""
    nk.box((2.6, w + 1.0, 1.1), (x + 1.0, y0 + w / 2, z - 1.1), mat, bevel=0.25)
    nk.box((1.6, w * 0.6, 0.6), (x + 0.3, y0 + w / 2, z - 1.5), mat, bevel=0.2)
    rock_lump(x + 0.6, y0 - 0.4, z - 0.5, 1.1, 0.9, 1.0, seed=seed, mat=mat)
    rock_lump(x + 0.6, y0 + w + 0.4, z - 0.5, 1.1, 0.9, 1.1, seed=seed + 7, mat=mat)


def cave_flare(path, w0, h0, w1, h1, mats, seg=10, rough=0.3, seed=0):
    """The lining of a cave mouth that opens like a trumpet: an arch profile (straight sides, round crown) swept
    along path [(x, y, z floor)], growing from w0 x h0 at the first point to w1 x h1 at the last; faces look
    inward. mats = (deep, mid, mouth): the rings take them in thirds, so the glow sits inside and the last ring
    is rock. Returns the triangle count."""
    R = _random.Random(seed)
    P_ = [V(p) for p in path]
    n = len(P_)
    rings = []
    for i, p in enumerate(P_):
        t = i / (n - 1)
        t = t * t * (3 - 2 * t) if 0 < t < 1 else t
        w, h = w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
        a, b = P_[max(0, i - 1)], P_[min(n - 1, i + 1)]
        tan = V((b.x - a.x, b.y - a.y, 0)).normalized()
        side = V((tan.y, -tan.x, 0))
        hw, hs = w / 2, max(1.6, h - w / 2)
        prof = [(hw, -0.3), (hw, hs * 0.5), (hw, hs)]
        prof += [(hw * math.cos(PI * k / seg), hs + (h - hs) * math.sin(PI * k / seg)) for k in range(1, seg)]
        prof += [(-hw, hs), (-hw, hs * 0.5), (-hw, -0.3)]
        ring = []
        for j, (u, v) in enumerate(prof):
            k = 1.0 + (R.uniform(-rough, rough) / max(hw, 1.0) if 0 < i and 0 < j < len(prof) - 1 else 0.0)
            ring.append(p + side * (u * k) + V((0, 0, v * k if v > 0 else v)))
        rings.append(ring)
    tris = 0
    for i in range(n - 1):
        mat = mats[min(len(mats) - 1, int(i * len(mats) / (n - 1)))]
        mid = (P_[i] + P_[i + 1]) / 2 + V((0, 0, 2.0))
        A, B = rings[i], rings[i + 1]
        for j in range(len(A) - 1):
            q = [A[j], A[j + 1], B[j + 1], B[j]]
            nrm = (q[1] - q[0]).cross(q[3] - q[0])
            if nrm.dot(mid - (q[0] + q[2]) / 2) < 0:
                q = q[::-1]
            nk.add(q, [[0, 1, 2, 3]], mat)
            tris += 2
    return tris


# ------------------------------------------------------------------ guest lanes that go round what stands in the way
_PROP_R = {"lamp": 0.24, "lamp_double": 0.26, "banner": 0.18, "tree_blossom": 0.34, "tree_wisteria": 0.34, "tree_pine": 0.45,
           "barrel": 0.38, "flower_urn": 0.38, "signpost": 0.22, "candelabra": 0.22, "rope_post": 0.14, "bin": 0.3,
           "tree_oak": 0.5, "tree_willow": 0.45, "tree_birch": 0.25, "tree_maple": 0.4, "topiary_cone": 0.45,
           "topiary_ball": 0.4, "rock_large": 1.0}                       # web/src/core/world.js PROP_RADIUS


def _blockers():
    """The land's colliders so far, as the game builds them: (kind, x, y, a, b, c, s, z0, z1) in blender x/y."""
    out = []
    for m in nk._manifest:
        p = m["pos"]
        if m["kind"] == "COLLIDER":
            pr = m["props"]
            z0, z1 = pr.get("y0", -1e9), pr.get("y1", 1e9)
            if m["id"] == "circle":
                out.append((0, p[0], -p[2], pr.get("r", 0.5), 0, 1, 0, z0, z1))
            else:
                out.append((1, p[0], -p[2], pr.get("w", 1) / 2, pr.get("d", 1) / 2, math.cos(m.get("yaw", 0)), math.sin(m.get("yaw", 0)), z0, z1))
        elif m["kind"] == "PROP" and m["id"] in _PROP_R:
            out.append((0, p[0], -p[2], _PROP_R[m["id"]] * m["props"].get("scale", 1.0), 0, 1, 0, p[1] - 0.8, p[1] + 2.6))
    return out


def route(points, z=None, margins=(0.6, 0.5, 0.4), cell=0.5, pad=7.0):
    """The way along `points` (2D waypoints) that keeps a margin (the first of `margins` that leaves a way) from
    every collider a walker at level z would meet. Each leg is found on a grid and pulled straight; a leg that is
    already clear stays as drawn. z = the level (a deck's lane stays on its deck); None = whatever floor is there.
    Returns 2D points."""
    import heapq
    B = _blockers()

    def hit(x, y, feet, rr):
        for k, cx, cy, a, b, c, s, z0, z1 in B:
            if not (feet + 0.35 <= z1 and feet + 1.6 >= z0):
                continue
            dx, dy = x - cx, y - cy
            if k == 0:
                if dx * dx + dy * dy < (a + rr) ** 2:
                    return True
            else:
                lx, ly = c * dx + s * dy, s * dx - c * dy       # (the game's rotation of the point: it works in three's z = -y)
                if abs(lx) < a + rr and abs(ly) < b + rr:
                    return True
        return False

    def clear(p, q, ref, rr):
        n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 0.25))
        for i in range(n + 1):
            x, y = p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n
            if hit(x, y, nk.ground(x, y, ref), rr):
                return False
        return True

    def find(p, q, ref, rr):
        x0, y0 = min(p[0], q[0]) - pad, min(p[1], q[1]) - pad
        nx, ny = int((max(p[0], q[0]) + pad - x0) / cell) + 1, int((max(p[1], q[1]) + pad - y0) / cell) + 1
        cache = {}

        def free(i, j):
            if (i, j) not in cache:
                x, y = x0 + i * cell, y0 + j * cell
                f = nk.ground(x, y, ref)
                cache[(i, j)] = not hit(x, y, f, rr) and (z is None or abs(f - z) < 0.6)     # (a deck's lane stays on its deck)
            return cache[(i, j)]

        def nearest(pt):                                        # a waypoint inside a margin steps out to the nearest free cell
            i0, j0 = round((pt[0] - x0) / cell), round((pt[1] - y0) / cell)
            for rad in range(0, 7):
                for di in range(-rad, rad + 1):
                    for dj in range(-rad, rad + 1):
                        if 0 <= i0 + di < nx and 0 <= j0 + dj < ny and free(i0 + di, j0 + dj):
                            return (i0 + di, j0 + dj)
            return None
        s, g = nearest(p), nearest(q)
        if s is None or g is None:
            return None
        openq, came, cost = [(0, s)], {s: None}, {s: 0.0}
        while openq:
            _, cur = heapq.heappop(openq)
            if cur == g:
                break
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                nb = (cur[0] + di, cur[1] + dj)
                if not (0 <= nb[0] < nx and 0 <= nb[1] < ny) or not free(*nb):
                    continue
                c2 = cost[cur] + math.hypot(di, dj)
                if c2 < cost.get(nb, 1e9):
                    cost[nb], came[nb] = c2, cur
                    heapq.heappush(openq, (c2 + math.hypot(g[0] - nb[0], g[1] - nb[1]), nb))
        if g not in came:
            return None
        path, cur = [], g
        while cur is not None:
            path.append((x0 + cur[0] * cell, y0 + cur[1] * cell))
            cur = came[cur]
        path.reverse()
        pts, i = [path[0]], 0                                   # pulled straight: the farthest point seen clear from each one
        while i < len(path) - 1:
            j = len(path) - 1
            while j > i + 1 and not clear(path[i], path[j], ref, rr):
                j -= 1
            pts.append(path[j])
            i = j
        return pts

    out = [tuple(points[0])]
    for p, q in zip(points, points[1:]):
        p, q = tuple(p), tuple(q)
        ref = z if z is not None else nk.ground(p[0], p[1], None)
        if clear(p, q, ref, margins[-1]):
            out.append(q)
            continue
        for rr in margins:
            pts = find(p, q, ref, rr)
            if pts is not None:
                out += pts[1:] + ([q] if math.hypot(pts[-1][0] - q[0], pts[-1][1] - q[1]) > 0.05 else [])
                break
        else:
            out.append(q)
    return out
