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
PUDDLE = nk.mat_def("circuit_puddle", "#1a1230", 0.02, 0.85)
LEATHER = nk.mat_def("circuit_leather", "#1c1016", 0.7, 0.0)
TUNGSTEN = nk.mat_def("circuit_tungsten", "#ffe2b0", 0.4, 0.0, "#ffb45a", 6.0)
TEAL = nk.mat_def("circuit_neon_teal", "#5ff0e0", 0.4, 0.0, "#18d8c0", 4.0)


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


def neon_heart(F, x, y, z, s, mat="neon_pink", r=0.07, group=None):
    nk.tube([F(*p) for p in heart_pts(x, z, s, y)], r, mat, sides=5, closed=True, group=group)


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
                m = "window_warm" if q < 0.3 else "window_violet"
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
