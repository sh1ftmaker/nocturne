"""asset_coaster: a parametric steel roller-coaster structure kit (Heartbreaker Express, Velvet Circuit).

Everything is generated around a track CENTRELINE: a list of 3D points (Blender park coordinates, +X east,
+Y north, +Z up, metres; the centreline is the rail-top line the car's wheels ride on, as in the land's PATH
"coaster"), optionally with a per-point `up` vector or a `bank` angle. Geometry goes through nk only; no
colliders, marks or walk surfaces are made: the functions RETURN the points a land needs (boarding point,
platform outline, keep-out boxes, the ride path with its banks) and the land decides.

Conventions
  bank   radians, roll about the direction of travel relative to the gravity frame; + rolls the car's up
         toward its LEFT (the inside of a left turn). |bank| > pi/2 is inverted (pi at the top of a loop).
  up     the car's up vector; given for inverting elements (loops, corkscrews) because bank is undefined
         where the track is vertical. Points with up=None and bank=None are banked automatically from the
         same speed profile and smoothing the web ride uses (web/src/rides/coaster.js).
  direction  a plan heading: a (dx, dy) vector, or a number = nk yaw (facing (sin yaw, -cos yaw)).
  ground     callback ground(x, y) -> z of the surface a foot stands on.
  boxes      keep-out boxes (x0, x1, y0, y1) for feet; validate() also takes (x0, x1, y0, y1, top) or
             (x0, x1, y0, y1, z0, z1) solids.
  lod        0 = full detail, 1 = about half the triangles.

Functions (all parametric; see each docstring for ranges)
  track(points, up, bank, closed, gauge=1.1, rail_r=0.1, spine_r=0.27, spine_drop=0.72, tie_spacing=1.5,
        edge=True, edge_mats=(magenta, magenta), edge_pattern=(0.55, 0.45), spine_glow=cyan, lod)
  supports(points, ground, up, bank, closed, spacing=6, min_height=8, post_min=1.2, keepout=(), skip=(),
        spread=4, brace_step=4, tower_height=20, tower_depth=3.2, portal_max=16, ledgers=True, lod)
  loop(center, radius=None, direction, height=22, offset=3.4, hand=-1, lead=6, anchor="center", ground)
  helix(center, radius=8, turns=1.5, drop=8, direction, hand=+1, speed=14, ease=10, ground)
  corkscrew(start, direction, length=26, radius=3.2, hand=+1, rise=0, lead=3, ground)
  camelback(start, direction, height=10, angle=32, valley_radius=18, crest_radius=24, count=1, decay=0.75)
  lift_hill(start, direction, height=30, angle=35, r_bottom=22, r_top=26, lead=4, crest=6, chain=True,
        catwalk=-1)
  slope(start, direction, rise, angle=50, r_in=20, r_out=24, lead=0, tail=4)     (drops and ramps)
  turn(start, direction, angle=90, radius=15, rise=0, ease=0.3, speed=None)
  connect(start, heading, end, end_heading, tension=0.42)                          (closing pieces)
  brake_run(start, direction, length=30, drop=0, fins=True, fin_spacing=1.0)
  station(start, direction, length=30, side=+1, width=None, deck_drop=0.85, canopy_clear=3.6, queue_rows=3,
        cars=5, car_len=2.4, ground)
  tunnel_portal(position, direction, width=5.0, height=5.4, depth=3.0, face=(12, 9), rings=3, ring_spacing=1.8,
        ring_mats=(magenta, cyan), ring_pattern=None)
  validate(points, up, bank, closed, boxes=(), clearance=2.5, lifts=(), ...)  -> report dict, prints it
  join(*elements) -> {"points", "up"}        splice(path, element, ...) -> {"points", "up"}
  ride_path(points, up, bank, closed, step=2.1) -> {"points", "bank", "up", "length"}   for nk.path("coaster", ...)

Every element returns a dict: points, up (None = free), start, end, heading (exit, unit (dx, dy)), length,
skip (boxes (x0, x1, y0, y1, z0, z1) whose track the element's own structure carries: pass them to
supports(skip=...)), tris.

Standalone preview (demo ride on uneven ground with two keep-out boxes, dusk, three views + parameter sheet):
  blender -b --factory-startup -P blender/scripts/asset_coaster.py -- --preview <dir>
"""
import bisect
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
from mathutils import Vector  # noqa: E402

V = Vector
PI, TAU = math.pi, math.tau
G = 9.81
ZUP = V((0.0, 0.0, 1.0))

# ------------------------------------------------------------------ materials (chrome + midnight blue steel)
MIDNIGHT = nk.mat_def("coaster_midnight", "#24317a", 0.34, 0.7)
MIDNIGHT_DARK = nk.mat_def("coaster_midnight_dark", "#141a48", 0.45, 0.6)
CHROME = "chrome"
MAGENTA = "neon_pink"
CYAN = "neon_cyan"
FOOTING = nk.mat_def("coaster_footing", "#2d2a3a", 0.85, 0.0)
DECK = nk.mat_def("coaster_deck", "#231b3a", 0.3, 0.3)
CANOPY = nk.mat_def("coaster_canopy_glass", "#9fe8ff", 0.05, 0.0, "#22c8ff", 0.35, 0.35)
FIN = nk.mat_def("coaster_brake_fin", "#d8dbe8", 0.2, 1.0)
TUNNEL = nk.mat_def("coaster_tunnel_dark", "#07060d", 0.9, 0.0)
FACE = nk.mat_def("coaster_portal_face", "#2a2140", 0.6, 0.2)
CHAIN = "iron"

TRACK_STYLE = dict(gauge=1.1, rail_r=0.1, spine_r=0.27, spine_drop=0.72)
WEB = dict(v0=3.0, launch_len=28.0, launch_acc=5.5, drag=0.0021, roll=0.1, vmin=6.0, vmax=27.0, lift_v=7.0,
           lift_slope=0.07, bank_window=5.25)


def _tris():
    return sum(len(f) - 2 for b in nk._buckets.values() for f in b["f"])


def _heading(direction):
    if isinstance(direction, (int, float)):
        return V((math.sin(direction), -math.cos(direction), 0.0))
    return V((direction[0], direction[1], 0.0)).normalized()


def _flat(_x, _y):
    return 0.0


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (t * 6 - 15) + 10)


def _nlerp(a, b, u):
    v = a * (1 - u) + b * u
    return v.normalized() if v.length > 1e-6 else (a if u < 0.5 else b)


def _catmull(p0, p1, p2, p3, u):
    """Centripetal Catmull-Rom segment p1->p2 (three.js CatmullRomCurve3 'centripetal', as the web uses)."""
    d0 = max((p1 - p0).length ** 0.5, 1e-4)
    d1 = max((p2 - p1).length ** 0.5, 1e-4)
    d2 = max((p3 - p2).length ** 0.5, 1e-4)
    t1 = ((p1 - p0) / d0 - (p2 - p0) / (d0 + d1) + (p2 - p1) / d1) * d1
    t2 = ((p2 - p1) / d1 - (p3 - p1) / (d1 + d2) + (p3 - p2) / d2) * d1
    c2 = -3 * p1 + 3 * p2 - 2 * t1 - t2
    c3 = 2 * p1 - 2 * p2 + t1 + t2
    return p1 + t1 * u + c2 * u * u + c3 * u * u * u


def _gravity_up(T, prev=None):
    """Unbanked up for tangent T; falls back to the previous up where the track is near vertical."""
    if abs(T.z) < 0.985:
        u = (ZUP - T * T.z).normalized()
        if prev is None or u.dot(prev) > -0.2:
            return u
    if prev is None:
        return V((1, 0, 0)) if abs(T.x) < 0.9 else V((0, 1, 0))
    u = prev - T * prev.dot(T)
    return u.normalized() if u.length > 1e-6 else prev


def _roll(U, T, b):
    L = U.cross(T)
    return (U * math.cos(b) + L * math.sin(b)).normalized()


def bank_of(T, U):
    """Bank angle (see module doc) of up vector U on tangent T, relative to the gravity frame."""
    T = V(T).normalized()
    U = V(U)
    if abs(T.z) > 0.985:
        return None
    U0 = (ZUP - T * T.z).normalized()
    L0 = U0.cross(T)
    return math.atan2(U.dot(L0), U.dot(U0))


# ================================================================== the centreline
class Line:
    """A centreline resampled every `step` metres along a centripetal Catmull-Rom spline through `points`,
    with a frame (P, T tangent, U up, L left) at every sample and the arc length s."""

    def __init__(self, points, up=None, bank=None, closed=False, step=1.0, auto=True, web=None):
        pts = [V(p) for p in points]
        keep = [0]
        for i in range(1, len(pts)):
            if (pts[i] - pts[keep[-1]]).length > 0.05:
                keep.append(i)
        if closed and len(keep) > 2 and (pts[keep[-1]] - pts[keep[0]]).length < 0.05:
            keep.pop()
        pts = [pts[i] for i in keep]
        up = [up[i] for i in keep] if up is not None else None
        bank = [bank[i] for i in keep] if bank is not None else None
        n = len(pts)
        self.closed, self.web = closed, dict(WEB, **(web or {}))
        self.ctrl = pts

        def get(i):
            if closed:
                return pts[i % n]
            if i < 0:
                return 2 * pts[0] - pts[1]
            if i >= n:
                return 2 * pts[-1] - pts[-2]
            return pts[i]

        # control ups: given, from bank, or the gravity frame (free, auto banked below)
        cu, fixed, prev = [], [], None
        for i in range(n):
            T = (get(i + 1) - get(i - 1)).normalized()
            g = _gravity_up(T, prev)
            if up is not None and up[i] is not None:
                u = V(up[i])
                u = (u - T * u.dot(T)).normalized()
                cu.append(u)
                fixed.append(1.0)
            elif bank is not None and bank[i] is not None:
                cu.append(_roll(g, T, bank[i]))
                fixed.append(1.0)
            else:
                cu.append(g)
                fixed.append(0.0)
            prev = cu[-1]
        # dense spline
        D, DU, DF = [], [], []
        for i in range(n if closed else n - 1):
            p0, p1, p2, p3 = get(i - 1), get(i), get(i + 1), get(i + 2)
            k = max(2, int(math.ceil((p2 - p1).length / (step * 0.25))))
            j1 = (i + 1) % n
            for j in range(k):
                u = j / k
                D.append(_catmull(p0, p1, p2, p3, u))
                DU.append(_nlerp(cu[i], cu[j1], u))
                DF.append(fixed[i] * (1 - u) + fixed[j1] * u)
        if not closed:
            D.append(pts[-1])
            DU.append(cu[-1])
            DF.append(fixed[-1])
        loopD = D + [D[0]] if closed else D
        cum = [0.0]
        for a, b in zip(loopD, loopD[1:]):
            cum.append(cum[-1] + (b - a).length)
        total = cum[-1]
        N = max(2, int(round(total / step)))
        S = [total * k / N for k in range(N if closed else N + 1)]
        P, Uu, F = [], [], []
        j = 0
        nD = len(D)
        for s in S:
            while j < len(cum) - 2 and cum[j + 1] < s:
                j += 1
            seg = max(cum[j + 1] - cum[j], 1e-9)
            u = min(1.0, max(0.0, (s - cum[j]) / seg))
            a, b = j % nD, (j + 1) % nD
            P.append(loopD[j].lerp(loopD[j + 1], u))
            Uu.append(_nlerp(DU[a], DU[b], u))
            F.append(DF[a] * (1 - u) + DF[b] * u)
        self.P, self.s, self.length, self.N = P, S, total, len(P)
        self.ds = total / N
        self._frames(Uu)
        self.speed, self.lift, self.vphys = self._speed()
        if auto and any(f < 0.999 for f in F):
            bank = self._auto_bank()
            self._frames([_roll(self.U[i], self.T[i], bank[i] * (1 - F[i])) for i in range(self.N)])
        self.fixed = F
        self._grid = None

    # ---------------------------------------------------------- frames
    def _idx(self, i):
        return i % self.N if self.closed else min(max(i, 0), self.N - 1)

    def _frames(self, ups):
        P, N = self.P, self.N
        T, U, L = [], [], []
        prev = None
        for i in range(N):
            t = P[self._idx(i + 1)] - P[self._idx(i - 1)]
            t = t.normalized() if t.length > 1e-9 else (T[-1] if T else V((1, 0, 0)))
            u = ups[i] - t * ups[i].dot(t)
            u = u.normalized() if u.length > 1e-6 else (prev if prev is not None else _gravity_up(t))
            T.append(t)
            U.append(u)
            L.append(u.cross(t).normalized())
            prev = u
        self.T, self.U, self.L = T, U, L

    def _speed(self):
        """The web ride's speed model: launch, gravity, drag, chain lift where slow uphill, clamp."""
        w = self.web
        v2, vp2 = w["v0"] ** 2, w["v0"] ** 2
        speed, lift, phys = [], [], []
        for i in range(self.N):
            slope = self.T[i].z
            s = self.s[i]
            acc = -G * slope - w["drag"] * v2 - w["roll"] + (w["launch_acc"] if s < w["launch_len"] else 0.0)
            accp = -G * slope - w["drag"] * vp2 - w["roll"] + (w["launch_acc"] if s < w["launch_len"] else 0.0)
            v2 = max(4.0, v2 + 2 * acc * self.ds)
            vp2 = vp2 + 2 * accp * self.ds
            v = math.sqrt(v2)
            on = slope > w["lift_slope"] and v < w["lift_v"]
            if on:
                v = w["lift_v"]
                vp2 = max(vp2, w["lift_v"] ** 2)
            v = min(w["vmax"], max(w["vmin"], v))
            v2 = v * v
            speed.append(v)
            lift.append(on)
            phys.append(math.sqrt(max(vp2, 0.0)) if vp2 > 0 else -math.sqrt(-vp2))
        return speed, lift, phys

    def _auto_bank(self):
        N, ds = self.N, self.ds
        raw = []
        for i in range(N):
            a, b = self._idx(i - 1), self._idx(i + 1)
            turn = (self.T[b] - self.T[a]) / max(self.s[b] - self.s[a] if b > a else 2 * ds, 1e-6)
            T = self.T[i]
            left = ZUP.cross(T)
            if left.length < 0.2:
                raw.append(0.0)
                continue
            raw.append(self.speed[i] ** 2 * turn.dot(left.normalized()) / G)
        W = max(1, int(round(self.web["bank_window"] / ds)))
        out = []
        for i in range(N):
            acc = sum(raw[self._idx(i + j)] for j in range(-W, W + 1)) / (2 * W + 1)
            out.append(math.atan(max(-1.5, min(1.5, acc))))
        return out

    # ---------------------------------------------------------- queries
    def at(self, s):
        """(P, T, U, L) at arc length s (interpolated)."""
        if self.closed:
            s %= self.length
        else:
            s = min(max(s, 0.0), self.s[-1])
        i = min(bisect.bisect_right(self.s, s) - 1, self.N - 1)
        j = self._idx(i + 1)
        s1 = self.s[j] if j > i else (self.length if self.closed else self.s[i] + 1e-9)
        u = 0.0 if s1 <= self.s[i] else (s - self.s[i]) / (s1 - self.s[i])
        u = min(1.0, max(0.0, u))
        P = self.P[i].lerp(self.P[j], u)
        T = _nlerp(self.T[i], self.T[j], u)
        U = _nlerp(self.U[i], self.U[j], u)
        U = (U - T * U.dot(T)).normalized()
        return P, T, U, U.cross(T).normalized()

    def arc_gap(self, s0, s1):
        d = abs(s0 - s1)
        return min(d, self.length - d) if self.closed else d

    def grid(self, cell=4.0):
        if self._grid is None:
            g = {}
            for i, p in enumerate(self.P):
                g.setdefault((int(p.x // cell), int(p.y // cell), int(p.z // cell)), []).append(i)
            self._grid = (g, cell)
        return self._grid

    def near(self, q, r, s_own=None, window=8.0):
        """Indices of samples within r of point q, ignoring those within `window` of arc s_own."""
        g, cell = self.grid()
        out = []
        cx, cy, cz = int(q.x // cell), int(q.y // cell), int(q.z // cell)
        k = int(math.ceil(r / cell))
        for i in range(cx - k, cx + k + 1):
            for j in range(cy - k, cy + k + 1):
                for m in range(cz - k, cz + k + 1):
                    for idx in g.get((i, j, m), ()):
                        if (self.P[idx] - q).length < r and (s_own is None or self.arc_gap(self.s[idx], s_own) > window):
                            out.append(idx)
        return out

    def seg_clear(self, a, b, gap, s_own=None, window=8.0, below=1.2):
        """True when segment a-b keeps `gap` from the track (the train envelope reaches 1.8 m above the
        centreline and `below` under it: points of the segment within that band are measured to the band)."""
        a, b = V(a), V(b)
        n = max(1, int((b - a).length / 0.6))
        for k in range(n + 1):
            q = a.lerp(b, k / n)
            for idx in self.near(q, gap + 1.8, s_own, window):
                p, U = self.P[idx], self.U[idx]
                d = q - p
                h = d.dot(U)
                hc = min(max(h, -below), 1.8)
                if (d - U * hc).length < gap:
                    return False
        return True


def _line(points, up=None, bank=None, closed=False, step=1.0, line=None):
    if isinstance(points, Line):
        return points
    if line is not None:
        return line
    if isinstance(points, dict):
        return Line(points["points"], points.get("up"), points.get("bank"), closed, step)
    return Line(points, up, bank, closed, step)


# ================================================================== small builders
def _tube_run(pts, r, mat, sides, chunk=24, closed=False):
    """A tube along a long polyline, cut into pieces of `chunk` points so the web can cull it."""
    pts = list(pts)
    if closed:
        pts = pts + [pts[0], pts[1]]
    i = 0
    while i < len(pts) - 1:
        piece = pts[i:i + chunk + 1]
        if len(piece) >= 2:
            nk.tube(piece, r, mat, sides=sides)
        i += chunk


def _bar(a, b, r, mat, sides=4):
    if (V(b) - V(a)).length > 1e-3:
        nk.tube([a, b], r, mat, sides=sides)


def _yaw_along(h):
    """nk yaw that turns a box's local +Y onto plan heading h."""
    return math.atan2(-h.x, h.y)


def _octa(p, r, mat):
    p = V(p)
    v = [p + V(o) * r for o in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.4), (0, 0, -1.4))]
    nk.add(v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]], mat)


def _footing(p, size=0.95, glow=CYAN, lod=0):
    p = V(p)
    nk.box((size, size, 0.5), p - V((0, 0, 0.2)), FOOTING)
    if glow and lod == 0:
        nk.box((size * 0.5, 0.1, 0.05), p + V((0, -size / 2 - 0.02, 0.22)), glow)


def lattice(a, b, half=0.6, mat=MIDNIGHT, r=0.08, bays=None, neon=None, lod=0):
    """A square lattice mast or beam from a to b: four chords, rings and one diagonal a bay on each face."""
    a, b = V(a), V(b)
    t = (b - a).normalized()
    ref = V((1, 0, 0)) if abs(t.z) > 0.9 else ZUP
    u = t.cross(ref).normalized()
    v = t.cross(u).normalized()
    Ln = (b - a).length
    n = bays or max(2, int(round(Ln / (half * 2.4 * (1 if lod == 0 else 1.8)))))
    cor = [(u * sx + v * sy) * half for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    for c in cor:
        nk.tube([a + c, b + c], r, mat, sides=4 if lod == 0 else 3)
    for k in range(n + 1):
        p = a.lerp(b, k / n)
        if k % 2 == 0 or k == n:
            ring = [p + c for c in cor]
            nk.tube(ring + ring[:1], r * 0.6, mat, sides=3)
        if k < n:
            q = a.lerp(b, (k + 1) / n)
            for j in range(4 if lod == 0 else 2):
                jj = j * (1 if lod == 0 else 2)
                nk.tube([p + cor[(jj + k) % 4], q + cor[(jj + k + 1) % 4]], r * 0.55, mat, sides=3)
    if neon:
        nk.tube([a + cor[0] * 1.1, b + cor[0] * 1.1], r * 0.6, neon, sides=3)


# ================================================================== 1. TRACK
def track(points, up=None, bank=None, closed=False, gauge=1.1, rail_r=0.1, spine_r=0.27, spine_drop=0.72,
          tie_spacing=1.5, rail_mat=CHROME, spine_mat=MIDNIGHT, tie_mat=MIDNIGHT, edge=True,
          edge_mats=(MAGENTA, MAGENTA), edge_pattern=(0.55, 0.45), edge_r=0.04, spine_glow=CYAN, lod=0,
          line=None):
    """Twin tubular rails on a box-section spine, C-ties at `tie_spacing`, emissive edge-light strips.

    gauge 0.9..1.4 (rail centre to centre), rail_r 0.06..0.14, spine_r 0.18..0.45 (0 = no spine, a twin-rail
    track), spine_drop 0.5..1.2 below the rail line, tie_spacing 0.8..3. edge_pattern (on, off) metres for the
    strips on the outside of each rail (None = continuous; edge=False = none), edge_mats (left, right).
    spine_glow: material of a thin strip under the spine (None = off). Returns {tris, length, line}."""
    t0 = _tris()
    step = 1.0 if lod == 0 else 2.0
    ln = _line(points, up, bank, closed, step, line)
    if ln.ds > step * 1.3:
        ln = Line(ln.ctrl, None, None, closed, step)
    P, U, L = ln.P, ln.U, ln.L
    sides_r, sides_s = (5, 7) if lod == 0 else (4, 5)
    chunk = int(24 / ln.ds)
    for sgn in (-1, 1):
        _tube_run([P[i] + L[i] * sgn * gauge / 2 for i in range(ln.N)], rail_r, rail_mat, sides_r, chunk, closed)
    if spine_r > 0:
        _tube_run([P[i] - U[i] * spine_drop for i in range(ln.N)], spine_r, spine_mat, sides_s, chunk, closed)
    # ties: C-frames from rail to spine to rail
    sp = tie_spacing * (1 if lod == 0 else 2)
    n = int(ln.length // sp)
    for k in range(n + (0 if closed else 1)):
        p, T, Uu, Lv = ln.at(k * sp)
        a, b = p + Lv * gauge / 2 - Uu * 0.06, p - Lv * gauge / 2 - Uu * 0.06
        c = p - Uu * (spine_drop if spine_r > 0 else 0.25)
        if lod == 0:
            nk.tube([a, c, b], 0.055, tie_mat, sides=4)
            _bar(a, b, 0.045, tie_mat, 4)
        else:
            nk.tube([a, c, b], 0.06, tie_mat, sides=3)
    # edge light
    if edge:
        off = gauge / 2 + rail_r + edge_r + 0.03
        for side, mat in ((1, edge_mats[0]), (-1, edge_mats[1])):
            if edge_pattern and lod == 0:
                on, gap = edge_pattern
                s = 0.0
                while s < ln.length - (0 if closed else on):
                    seg = []
                    for q in (s, s + on):
                        p, T, Uu, Lv = ln.at(q)
                        seg.append(p + Lv * side * off - Uu * 0.04)
                    nk.tube(seg, edge_r, mat, sides=3)
                    s += on + gap
            else:
                stp = max(1, int(round(4.0 / ln.ds)))
                pts = [P[i] + L[i] * side * off - U[i] * 0.04 for i in range(0, ln.N, stp)]
                if not closed:
                    pts.append(P[-1] + L[-1] * side * off - U[-1] * 0.04)
                _tube_run(pts, edge_r, mat, 3, 12, closed)
    if spine_glow and spine_r > 0 and lod == 0:
        stp = max(1, int(round(2.0 / ln.ds)))
        pts = [P[i] - U[i] * (spine_drop + spine_r + 0.02) for i in range(0, ln.N, stp)]
        if not closed:
            pts.append(P[-1] - U[-1] * (spine_drop + spine_r + 0.02))
        _tube_run(pts, 0.04, spine_glow, 3, 16, closed)
    return {"tris": _tris() - t0, "length": ln.length, "line": ln}


# ================================================================== 2. SUPPORTS
def _in_boxes(x, y, boxes, margin=0.0, z=None):
    for b in boxes:
        if b[0] - margin <= x <= b[1] + margin and b[2] - margin <= y <= b[3] + margin:
            if z is None or len(b) < 6 or b[4] <= z <= b[5]:
                return True
    return False


def supports(points, ground=_flat, up=None, bank=None, closed=False, spacing=6.0, min_height=8.0, post_min=1.2,
             keepout=(), skip=(), spread=4.0, batter=0.035, brace_step=4.0, tower_height=20.0, tower_depth=3.2,
             tower_batter=0.06, portal_max=16.0, portal_min_height=5.0, ledgers=True, leg_r=0.175,
             spine_drop=0.72, spine_r=0.27, gap=2.0, mat=MIDNIGHT, glow=CYAN, cap_mat=CHROME, phase=0.0, lod=0,
             line=None):
    """X-braced lattice trestle under the track.

    Every `spacing` m (3..12) of track: where the spine's underside is more than `min_height` (4..20) above
    ground(x, y) a BENT (two legs `spread` apart (2.5..6), widened by `batter` per metre of height, a ledger and
    an X brace every `brace_step` m (2.5..6)), above `tower_height` (12..40) a four-legged braced TOWER
    `tower_depth` deep; between `post_min` and `min_height` a single POST. Neighbouring bents are tied with
    ledgers (ledgers=True). A foot may not stand in a `keepout` box (x0, x1, y0, y1) (streets, decks,
    buildings): the bent then becomes a PORTAL (goalpost with a truss beam) whose legs stand outside the box if
    the span is at most `portal_max` and the track is at least `portal_min_height` up, else it is left out.
    Track inside a `skip` box (x0, x1, y0, y1[, z0, z1]) is carried by an element's own structure and gets
    nothing. Inverted, steep
    (|grade| > 45 deg) and very heavily banked (> 70 deg) samples are skipped. Legs and braces keep `gap` from every
    other part of the track. Footings with a cyan uplight; a cyan tube up one leg of each bent and tower.
    Returns {tris, bents, towers, posts, portals, skipped: [(x, y, z, why)], feet: [(x, y, z)]}."""
    t0 = _tris()
    ln = _line(points, up, bank, closed, 1.0, line)
    out = {"bents": 0, "towers": 0, "posts": 0, "portals": 0, "skipped": [], "feet": []}
    sides = 6 if lod == 0 else 4
    prev = None   # (s, legs[(foot, top)...], levels)
    n = int((ln.length - phase) // spacing) + (0 if closed else 1)

    def foot_ok(x, y, head, s):
        z = ground(x, y)
        if z is None or _in_boxes(x, y, keepout, 0.4):
            return None
        f = V((x, y, z))
        if not ln.seg_clear(f, V((x, y, head.z - 0.3)), gap, s, 8.0):
            return None
        return f

    def leg(f, top, r):
        nk.tube([f, top], r, mat, sides=sides)
        _footing(f, 0.6 + r * 2, glow, lod)
        out["feet"].append(tuple(round(c, 2) for c in f))

    def brace(A, B, s, zband):
        """X bracing and ledgers between two legs A=(foot, top), B=(foot, top)."""
        zb = max(A[0].z, B[0].z) + 0.4
        zc = min(A[1].z, B[1].z) - 0.2
        nl = max(1, int(round((zc - zb) / brace_step)))
        levels = [zb + (zc - zb) * k / nl for k in range(nl + 1)]

        def on(Lg, z):
            f, t = Lg
            return f.lerp(t, min(1.0, max(0.0, (z - f.z) / max(t.z - f.z, 1e-6))))

        def free(z0, z1):
            return all(z1 < lo or z0 > hi for lo, hi in zband)

        for k in range(nl + 1):
            z = levels[k]
            if k < nl and free(z - 0.3, z + 0.3):
                _bar(on(A, z), on(B, z), 0.08, mat, 4 if lod == 0 else 3)
            if k < nl and free(z, levels[k + 1]):
                z1 = levels[k + 1]
                if lod == 0 or k % 2 == 0:
                    _bar(on(A, z), on(B, z1), 0.055, mat, 3)
                if lod == 0:
                    _bar(on(B, z), on(A, z1), 0.055, mat, 3)
        return levels

    def zband_between(A, B, s):
        """Height bands where another part of the track passes between legs A and B (no bracing there)."""
        bands = []
        a, b = A[0], B[0]
        mid = (a + b) / 2
        top = max(A[1].z, B[1].z)
        span = V((b.x - a.x, b.y - a.y, 0))
        w = span.length
        if w < 1e-6:
            return bands
        d = span / w
        for idx in ln.near(V((mid.x, mid.y, (mid.z + top) / 2)), w / 2 + (top - mid.z) / 2 + 2.5, s, 8.0):
            p = ln.P[idx]
            if p.z > top:
                continue
            rel = V((p.x - a.x, p.y - a.y, 0))
            along = rel.dot(d)
            perp = (rel - d * along).length
            if -1.5 <= along <= w + 1.5 and perp < 2.6:
                bands.append((p.z - 1.6, p.z + 2.4))
        return bands

    for k in range(n):
        s = phase + k * spacing
        P, T, U, L = ln.at(s)
        if keepout and _in_boxes(P.x, P.y, keepout, spread / 2 + 1.5):
            # slide the bent along the track (up to half a spacing) to stand clear of the keep-out
            for ds_ in (1, -1, 2, -2, 3, -3):
                q = ln.at(s + ds_ * spacing / 6)[0]
                if not _in_boxes(q.x, q.y, keepout, spread / 2 + 1.5):
                    s += ds_ * spacing / 6
                    P, T, U, L = ln.at(s)
                    break
        if U.z < 0.34 or abs(T.z) > 0.7:
            out["skipped"].append((round(P.x, 1), round(P.y, 1), round(P.z, 1), "inverted/steep"))
            prev = None
            continue
        if _in_boxes(P.x, P.y, skip, 0.0, P.z):
            prev = None
            continue
        head = P - U * (spine_drop + spine_r)
        g0 = ground(head.x, head.y)
        if g0 is None:
            prev = None
            continue
        h = head.z - g0
        if h < post_min:
            prev = None
            continue
        hp = V((T.x, T.y, 0))
        hp = hp.normalized() if hp.length > 1e-6 else V((1, 0, 0))
        side = V((-hp.y, hp.x, 0))
        capz = head.z - 0.35
        made = None
        if h >= min_height:
            tower = h >= tower_height
            half = spread / 2
            bat = (tower_batter if tower else batter) * h
            rows = [(-tower_depth / 2), (tower_depth / 2)] if tower else [0.0]
            legs, ok = [], True
            for r in rows:
                pair = []
                for sg in (-1, 1):
                    fx = head + side * sg * (half + bat) + hp * (r * (1 + bat / max(tower_depth, 1)))
                    f = foot_ok(fx.x, fx.y, head, s)
                    if f is None:
                        ok = False
                        break
                    pair.append((f, V((head.x, head.y, capz)) + side * sg * half + hp * r))
                if not ok:
                    break
                legs.append(pair)
            if ok:
                for pair in legs:
                    for f, t in pair:
                        leg(f, t, leg_r * (1.15 if tower else 1.0))
                    _bar(pair[0][1], pair[1][1], 0.14, mat, 4)
                    brace(pair[0], pair[1], s, zband_between(pair[0], pair[1], s))
                if tower:
                    for sg in (0, 1):
                        A, B = legs[0][sg], legs[1][sg]
                        _bar(A[1], B[1], 0.12, mat, 4)
                        brace(A, B, s, zband_between(A, B, s))
                    out["towers"] += 1
                    nk.box((spread + 0.6, tower_depth + 0.6, 0.18), V((head.x, head.y, capz - 0.1)), cap_mat,
                           yaw=_yaw_along(hp))
                else:
                    out["bents"] += 1
                if glow:
                    f, t = legs[0][0]
                    o = (t - V((head.x, head.y, t.z))).normalized() * (leg_r + 0.06)
                    _bar(f + o + V((0, 0, 0.4)), t + o, 0.035, glow, 3)
                _bar(V((head.x, head.y, capz)), head, 0.13, mat, 4)
                nk.box((0.5, 0.5, 0.22), head - V((0, 0, 0.2)), cap_mat, yaw=_yaw_along(hp))
                # ledgers to the previous bent
                if ledgers and prev is not None and prev[0] >= s - spacing * 1.6 and lod == 0:
                    for sg in (0, 1):
                        A, B = prev[1][sg], legs[0][sg]
                        z0 = max(A[0].z, B[0].z) + 0.4
                        z1 = min(A[1].z, B[1].z) - 0.2
                        for zl in prev[2][1:-1]:
                            if z0 < zl < z1:
                                pa = A[0].lerp(A[1], (zl - A[0].z) / max(A[1].z - A[0].z, 1e-6))
                                pb = B[0].lerp(B[1], (zl - B[0].z) / max(B[1].z - B[0].z, 1e-6))
                                if ln.seg_clear(pa, pb, gap, s - spacing / 2, spacing):
                                    _bar(pa, pb, 0.065, mat, 3)
                zb = max(legs[-1][0][0].z, legs[-1][1][0].z) + 0.4
                zc = min(legs[-1][0][1].z, legs[-1][1][1].z) - 0.2
                nl = max(1, int(round((zc - zb) / brace_step)))
                made = (s, legs[-1], [zb + (zc - zb) * q / nl for q in range(nl + 1)])
            else:
                # a portal over the keep-out, if the feet can stand outside it
                done = False
                if h >= portal_min_height and _in_boxes(head.x, head.y, keepout, 2.5) or not ok:
                    ends = []
                    for sg in (-1, 1):
                        f = None
                        t = half
                        while t <= portal_max - half:
                            q = head + side * sg * t
                            f = foot_ok(q.x, q.y, head, s)
                            if f is not None:
                                break
                            t += 0.5
                        ends.append((f, t))
                    if all(e[0] is not None for e in ends) and ends[0][1] + ends[1][1] <= portal_max \
                            and h >= portal_min_height:
                        _portal(ends[0][0], ends[1][0], head, mat, glow, cap_mat, lod)
                        out["feet"] += [tuple(round(c, 2) for c in e[0]) for e in ends]
                        out["portals"] += 1
                        done = True
                if not done:
                    f = foot_ok(head.x, head.y, head, s)
                    if f is not None:
                        leg(f, V((head.x, head.y, capz)), leg_r * 1.6)
                        nk.box((0.6, 0.6, 0.25), head - V((0, 0, 0.25)), cap_mat, yaw=_yaw_along(hp))
                        out["posts"] += 1
                    else:
                        why = "keep-out" if _in_boxes(head.x, head.y, keepout, spread) else "no footing"
                        out["skipped"].append((round(P.x, 1), round(P.y, 1), round(P.z, 1), why))
        else:
            f = foot_ok(head.x, head.y, head, s)
            if f is not None:
                leg(f, V((head.x, head.y, capz)), leg_r * 1.25)
                nk.box((0.55, 0.55, 0.22), head - V((0, 0, 0.2)), cap_mat, yaw=_yaw_along(hp))
                out["posts"] += 1
            else:
                out["skipped"].append((round(P.x, 1), round(P.y, 1), round(P.z, 1), "post blocked"))
        prev = made
    out["tris"] = _tris() - t0
    return out


def _portal(fa, fb, head, mat, glow, cap_mat, lod):
    """A goalpost: legs at ground points fa, fb, a Warren truss beam under the track, a hanger up to it."""
    zb = head.z - 1.0
    ta, tb = V((fa.x, fa.y, zb)), V((fb.x, fb.y, zb))
    for f, t in ((fa, ta), (fb, tb)):
        nk.tube([f, t + V((0, 0, 0.6))], 0.22, mat, sides=6 if lod == 0 else 4)
        _footing(f, 1.1, glow, lod)
        if glow:
            _bar(f + V((0.28, 0, 0.5)), t + V((0.28, 0, 0)), 0.035, glow, 3)
    for dz in (0.0, 0.6):
        _bar(ta + V((0, 0, dz)), tb + V((0, 0, dz)), 0.1, mat, 4)
    W = (tb - ta).length
    k = max(4, int(W / (0.9 if lod == 0 else 1.8)))
    for j in range(k):
        q0, q1 = ta.lerp(tb, j / k), ta.lerp(tb, (j + 1) / k)
        _bar(q0 + V((0, 0, 0.6 if j % 2 else 0)), q1 + V((0, 0, 0 if j % 2 else 0.6)), 0.045, mat, 3)
    if glow:
        _bar(ta - V((0, 0, 0.12)), tb - V((0, 0, 0.12)), 0.04, MAGENTA, 3)
    hb = V((head.x, head.y, zb + 0.6))
    if (head - hb).length > 0.2:
        _bar(hb, head, 0.15, mat, 5)
    nk.box((0.5, 0.5, 0.22), head - V((0, 0, 0.2)), cap_mat)


# ================================================================== 3. ELEMENTS
def _pack(P, U, extra=None, structure_tris=0, skip=()):
    """Element result dict from dense points P and ups U (None = free)."""
    h = P[-1] - P[-2]
    h = V((h.x, h.y, 0))
    h = h.normalized() if h.length > 1e-6 else V((1, 0, 0))
    length = sum((b - a).length for a, b in zip(P, P[1:]))
    d = {"points": [tuple(round(c, 4) for c in p) for p in P],
         "up": [tuple(round(c, 5) for c in u) if u is not None else None for u in U],
         "start": tuple(P[0]), "end": tuple(P[-1]), "heading": (h.x, h.y), "length": length,
         "skip": list(skip), "tris": structure_tris}
    if extra:
        d.update(extra)
    return d


def _integrate(start, heading, S, kh, kv, pitch0=0.0, step=1.0, roll=None, sub=8):
    """Integrate a centreline from plan turn rate kh(s) (rad/m, + = left) and pitch rate kv(s) over length S.
    Returns points, ups (pitch frame rolled by roll(s) if given), pitch at the samples."""
    h0 = math.atan2(heading.y, heading.x)
    P = V(start)
    h, p = h0, pitch0
    n = max(1, int(math.ceil(S / step)))
    ds = S / n / sub
    pts, ups, pitch = [], [], []

    def frame(h, p):
        T = V((math.cos(p) * math.cos(h), math.cos(p) * math.sin(h), math.sin(p)))
        U = V((-math.sin(p) * math.cos(h), -math.sin(p) * math.sin(h), math.cos(p)))
        return T, U

    s = 0.0
    for i in range(n + 1):
        T, U = frame(h, p)
        if roll is not None:
            U = _roll(U, T, roll(s))
        pts.append(P.copy())
        ups.append(U)
        pitch.append(p)
        if i == n:
            break
        for _ in range(sub):
            hm = h + kh(s + ds / 2) * ds / 2
            pm = p + kv(s + ds / 2) * ds / 2
            Tm, _u = frame(hm, pm)
            P = P + Tm * ds
            h += kh(s + ds / 2) * ds
            p += kv(s + ds / 2) * ds
            s += ds
    return pts, ups, pitch


def _piecewise(segs):
    """segs: [(length, kind, a, b)]; kind 'lin' ramps a->b, 'bump' turns by angle a over the length with a
    sine-shaped rate (continuous curvature, peak a*pi/2/length). Returns (f(s), total length)."""
    starts, tot = [], 0.0
    for L, *_ in segs:
        starts.append(tot)
        tot += L

    def f(s):
        i = bisect.bisect_right(starts, s) - 1
        if i < 0 or s > tot:
            return 0.0
        L, kind, a, b = segs[i]
        u = (s - starts[i]) / L if L > 0 else 0.0
        if kind == "lin":
            return a + (b - a) * u
        if kind == "bump":
            return a * PI / (2 * L) * math.sin(PI * u)
        return 0.0
    return f, tot


def _bump_len(angle, radius):
    """Length of a sine-rate transition turning `angle` whose tightest radius is `radius`."""
    return abs(angle) * PI / 2 * radius


def _zero(_s):
    return 0.0


# ------------------------------------------------------------------ vertical loop
def loop(center, radius=None, direction=(1, 0), height=22.0, offset=3.4, hand=-1, lead=6.0, anchor="center",
         ground=None, structure=True, lod=0, step=1.0, spine_drop=0.72, mat=MIDNIGHT, glow=CYAN):
    """A clothoid (teardrop) vertical loop standing in the vertical plane of `direction`.

    height 12..40 (rail line, bottom to top), radius = radius at the top (default 0.3 * height; the
    curvature ramps up linearly from 0 at the entry to 1/radius over the climb, so the entry is gentle and the
    top tight), offset 2.8..6: the exit runs parallel to the entry `offset` m to the side (hand -1 = right,
    +1 = left), lead: straight track before and after. anchor "center": center = (x, y, z) of the loop's
    footprint centre at bottom-rail height; "start": center is the entry point instead.
    Structure (needs `ground`): raking A-frames from the ground to the spine at the front and back of the
    loop, a gantry of two lattice towers with a truss over the top, posts under the bottom.
    Returns the element dict plus top (point), radius, entry/exit points."""
    fwd = _heading(direction)
    r_top = radius or height * 0.3

    kt = 1.0 / r_top

    def half_profile(s1):
        # ramp 0 -> kt over s1, then constant until pitch = pi
        kt = 1.0 / r_top
        th1 = kt * s1 / 2
        if th1 >= PI:
            s1 = 2 * PI / kt
            th1 = PI
        sc = (PI - th1) / kt
        return s1, sc

    def shape(s1):
        s1, sc = half_profile(s1)
        S = s1 + sc
        kt = 1.0 / r_top

        def kv(s):
            if s < s1:
                return kt * s / s1 if s1 > 0 else kt
            return kt
        pts, ups, _ = _integrate(V((0, 0, 0)), V((1, 0, 0)), S, _zero, kv, step=0.25, sub=2)
        return pts, ups, s1, sc

    for _grow in range(30):
        kt = 1.0 / r_top
        lo, hi = 0.0, 2 * PI * r_top
        for _ in range(40):
            mid = (lo + hi) / 2
            pts, _u, _a, _b = shape(mid)
            if pts[-1].z < height:
                lo = mid
            else:
                hi = mid
        s1 = (lo + hi) / 2
        pts_h, _ups_h, s1, sc = shape(s1)
        if abs(pts_h[-1].z - height) < 0.1:
            break
        r_top *= 1.04          # a pure clothoid is at most ~3.2 top radii high: widen the top
    Sh = s1 + sc
    kt = 1.0 / r_top

    def kv_full(s):
        if s < lead or s > lead + 2 * Sh:
            return 0.0
        q = s - lead
        if q > Sh:
            q = 2 * Sh - q
        return kt * q / s1 if q < s1 and s1 > 0 else kt

    S = 2 * Sh + 2 * lead
    side = V((-fwd.y, fwd.x, 0)) * hand
    raw, ups, pitch = _integrate(V((0, 0, 0)), V((1, 0, 0)), S, _zero, kv_full, step=step)
    u_top = pts_h[-1].x
    # local -> world: u along fwd, lateral shift by smootherstep through the loop
    if anchor == "center":
        origin = V(center) - fwd * (lead + u_top) - side * (offset / 2)
    else:
        origin = V(center)
    P, U = [], []
    n = len(raw)
    for i in range(n):
        s = S * i / (n - 1)
        lat = offset * _smooth((s - lead) / (2 * Sh))
        q = raw[i]
        P.append(origin + fwd * q.x + side * lat + ZUP * q.z)
        u = ups[i]
        U.append((fwd * u.x + ZUP * u.z).normalized())
    # re-orthogonalise ups to the shifted tangents
    for i in range(n):
        T = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        U[i] = (U[i] - T * U[i].dot(T)).normalized()
    t0 = _tris()
    itop = max(range(n), key=lambda i: P[i].z)
    xs = [p.x for p in P[1:-1]]
    ys = [p.y for p in P[1:-1]]
    zs = [p.z for p in P]
    skip = [(min(xs) - 2.0, max(xs) + 2.0, min(ys) - 2.0, max(ys) + 2.0, min(zs) - 2.0, max(zs) + 3.0)]
    if structure:
        ground = ground or _flat
        _loop_structure(P, U, itop, fwd, side, offset, ground, spine_drop, mat, glow, lod)
    return _pack(P, U, {"top": tuple(P[itop]), "radius": r_top, "height": P[itop].z - P[0].z},
                 _tris() - t0, skip)


def _aframe(attach, foot_c, across, spread, mat, glow, lod):
    """Two raking legs from the ground (spread apart along `across`) to one attachment point."""
    fa, fb = foot_c + across * spread / 2, foot_c - across * spread / 2
    for f in (fa, fb):
        nk.tube([f, attach], 0.2, mat, sides=6 if lod == 0 else 4)
        _footing(f, 1.0, glow, lod)
    n = max(1, int((attach.z - foot_c.z) / 4.0))
    for k in range(1, n + 1):
        u = k / (n + 1)
        _bar(fa.lerp(attach, u), fb.lerp(attach, u), 0.08, mat, 4 if lod == 0 else 3)
        if k > 0 and lod == 0:
            u0 = (k - 1) / (n + 1)
            _bar(fa.lerp(attach, u0), fb.lerp(attach, u), 0.05, mat, 3)
    if glow:
        _bar(fa + V((0, 0, 0.5)), attach, 0.035, glow, 3)


def _loop_structure(P, U, itop, fwd, side, offset, ground, spine_drop, mat, glow, lod):
    n = len(P)
    # front and back of the loop: where the track is vertical, the spine is outermost
    rising = [i for i in range(1, itop) if (P[i + 1] - P[i - 1]).normalized().z > 0.97]
    falling = [i for i in range(itop + 1, n - 1) if (P[i + 1] - P[i - 1]).normalized().z < -0.97]
    for grp in (rising, falling):
        if not grp:
            continue
        i = grp[len(grp) // 2]
        att = P[i] - U[i] * (spine_drop + 0.2)
        out = V((-U[i].x, -U[i].y, 0)).normalized()
        foot = att + out * max(3.0, (att.z - ground(att.x, att.y)) * 0.45)
        foot.z = ground(foot.x, foot.y)
        _aframe(att, foot, side, 4.0, mat, glow, lod)
    # gantry over the top: two lattice towers beside the loop, a truss across, a hanger to the spine
    pt, ut = P[itop], U[itop]
    att = pt - ut * (spine_drop + 0.2)
    zbeam = att.z + 1.4
    mid = V((pt.x, pt.y, 0))
    half = offset / 2 + 3.2
    tops = []
    for sg in (-1, 1):
        b = mid + side * (sg * half - offset * 0.0)
        g = ground(b.x, b.y)
        lattice(V((b.x, b.y, g)), V((b.x, b.y, zbeam)), 0.55, mat, 0.08, neon=glow, lod=lod)
        _footing(V((b.x, b.y, g)), 1.6, glow, lod)
        tops.append(V((b.x, b.y, zbeam)))
    lattice(tops[0] + V((0, 0, 0.5)), tops[1] + V((0, 0, 0.5)), 0.45, mat, 0.07, lod=lod)
    _bar(V((att.x, att.y, zbeam)), att, 0.16, mat, 5)
    # bottom posts
    for i in range(0, n, 4):
        if U[i].z < 0.95:
            continue
        head = P[i] - U[i] * (spine_drop + 0.27)
        g = ground(head.x, head.y)
        if head.z - g > 0.6:
            nk.tube([V((head.x, head.y, g)), head], 0.2, mat, sides=6 if lod == 0 else 4)
            _footing(V((head.x, head.y, g)), 0.8, glow, lod)


# ------------------------------------------------------------------ helix
def helix(center, radius=8.0, turns=1.5, drop=8.0, direction=(1, 0), hand=1, speed=14.0, ease=10.0,
          anchor="center", ground=None, structure=True, arm_deg=60.0, lod=0, step=1.0, spine_drop=0.72,
          mat=MIDNIGHT, glow=CYAN):
    """A banked helix: `turns` (0.75..3) round a circle of `radius` (6..20, the default 16 m across) about
    `center` (x, y, z at the entry rail height; anchor="start": `center` is the entry point instead and the
    circle lies `radius` to the entry's left (hand +1) or right, a little ahead), descending `drop` metres in all (negative climbs; keep
    drop/turns >= 4 for clearance), entered along `direction` turning left (hand +1) or right (-1), with clothoid
    easements `ease` m long at both ends and the bank of a train at `speed` m/s (explicit ups).
    Structure: a central lattice column with a cantilever arm and strut out to the spine every `arm_deg`.
    Returns the element dict plus center."""
    fwd = _heading(direction)
    k = hand / radius
    total = turns * TAU
    Le = min(ease, total * radius * 0.4)
    Lc = total * radius - Le     # the two half-easements add Le * k / 2 each
    kh, S = _piecewise([(Le, "lin", 0.0, k), (Lc, "lin", k, k), (Le, "lin", k, 0.0)])

    def kv(_s):
        return 0.0

    def bank(s):
        return max(-1.2, min(1.2, math.atan(speed * speed * kh(s) / G)))

    pts, ups, _ = _integrate(V((0, 0, 0)), fwd, S, kh, kv, step=step, roll=bank)
    # descend: z(t) = -drop * (t - sin(2 pi t) / (2 pi)): level at both ends
    n = len(pts)
    for i in range(n):
        t = i / (n - 1)
        pts[i] = pts[i] + ZUP * (-drop * (t - math.sin(TAU * t) / TAU))
    # the circle's centre from a constant-curvature sample
    i0 = int(n * 0.5)
    T0 = (pts[i0 + 1] - pts[i0 - 1])
    T0 = V((T0.x, T0.y, 0)).normalized()
    c_local = V((pts[i0].x, pts[i0].y, 0)) + V((-T0.y, T0.x, 0)) * radius * hand
    if anchor == "start":
        off = V(center)
    else:
        off = V(center) - V((c_local.x, c_local.y, 0))
        off.z = V(center).z
    P = [p + off for p in pts]
    center = (c_local.x + off.x, c_local.y + off.y, V(center).z if anchor != "start" else off.z)
    U = []
    for i in range(n):
        T = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        U.append((ups[i] - T * ups[i].dot(T)).normalized())
    t0 = _tris()
    c = V(center)
    skip = [(c.x - radius - 2.5, c.x + radius + 2.5, c.y - radius - 2.5, c.y + radius + 2.5,
             min(p.z for p in P) - 2.0, max(p.z for p in P) + 3.0)]
    if structure:
        ground = ground or _flat
        g = ground(c.x, c.y)
        ztop = max(p.z for p in P) + 0.5
        lattice(V((c.x, c.y, g)), V((c.x, c.y, ztop)), 0.75, mat, 0.1, neon=glow, lod=lod)
        _footing(V((c.x, c.y, g)), 2.2, glow, lod)
        last = -1e9
        acc = 0.0
        step_arc = radius * math.radians(arm_deg) * (1 if lod == 0 else 1.5)
        for i in range(1, n):
            acc += (P[i] - P[i - 1]).length
            if acc - last < step_arc:
                continue
            q = (V((P[i].x, P[i].y, 0)) - V((c.x, c.y, 0)))
            if q.length < radius * 0.6:
                continue
            last = acc
            att = P[i] - U[i] * (spine_drop + 0.25)
            d = V((att.x - c.x, att.y - c.y, 0)).normalized()
            root = V((c.x, c.y, att.z)) + d * 0.8
            _bar(root, att, 0.14, mat, 4 if lod == 0 else 3)
            low = V((c.x, c.y, att.z - min(4.0, radius * 0.5))) + d * 0.8
            if low.z > g + 0.5:
                _bar(low, root.lerp(att, 0.65), 0.09, mat, 3)
    return _pack(P, U, {"center": tuple(c)}, _tris() - t0, skip)


# ------------------------------------------------------------------ corkscrew
def corkscrew(start, direction=(1, 0), length=26.0, radius=3.2, hand=1, rise=0.0, lead=3.0, ground=None,
              structure=True, lod=0, step=1.0, spine_drop=0.72, mat=MIDNIGHT, glow=CYAN):
    """A corkscrew: one full roll (hand +1 rolls to the left first) about an axis `radius` m (2..5) above the
    rail line, over `length` m (16..40), with `lead` m of straight before and after; `rise` lifts the axis
    (smoothly) along the way. The rails trace a helix 2*radius high round the axis; explicit ups.
    Structure: a gantry with a truss over the inverted middle and A-frames under the two side-on points.
    Returns the element dict plus axis (start, end)."""
    fwd = _heading(direction)
    side = V((-fwd.y, fwd.x, 0))
    O = V(start)
    S = length + 2 * lead
    n = int(math.ceil(S / step)) + 1
    P, U = [], []
    for i in range(n):
        s = S * i / (n - 1)
        t = min(1.0, max(0.0, (s - lead) / length))
        phi = hand * TAU * _smooth(t)
        A = O + fwd * s + ZUP * (rise * _smooth(s / S))
        Uphi = ZUP * math.cos(phi) + side * math.sin(phi)
        P.append(A + ZUP * radius - Uphi * radius)
        U.append(Uphi)
    for i in range(n):
        T = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        U[i] = (U[i] - T * U[i].dot(T)).normalized()
    t0 = _tris()
    xs, ys = [p.x for p in P], [p.y for p in P]
    i_mid = n // 2
    i_q1 = min(range(n), key=lambda i: abs(i - (lead + length * 0.25) / S * (n - 1)))
    i_q3 = min(range(n), key=lambda i: abs(i - (lead + length * 0.75) / S * (n - 1)))
    a = P[int(lead / S * (n - 1))]
    b = P[int((lead + length) / S * (n - 1))]
    skip = [(min(xs[i_q1:i_q3 + 1]) - 2, max(xs[i_q1:i_q3 + 1]) + 2,
             min(ys[i_q1:i_q3 + 1]) - 2, max(ys[i_q1:i_q3 + 1]) + 2, min(p.z for p in P) - 2, max(p.z for p in P) + 3)]
    if structure:
        ground = ground or _flat
        pm, um = P[i_mid], U[i_mid]
        att = pm - um * (spine_drop + 0.2)
        zbeam = att.z + 1.3
        tops = []
        for sg in (-1, 1):
            q = V((pm.x, pm.y, 0)) + side * sg * (radius + 3.0)
            g = ground(q.x, q.y)
            lattice(V((q.x, q.y, g)), V((q.x, q.y, zbeam)), 0.5, mat, 0.08, neon=glow, lod=lod)
            _footing(V((q.x, q.y, g)), 1.4, glow, lod)
            tops.append(V((q.x, q.y, zbeam)))
        lattice(tops[0] + V((0, 0, 0.45)), tops[1] + V((0, 0, 0.45)), 0.4, mat, 0.07, lod=lod)
        _bar(V((att.x, att.y, zbeam)), att, 0.15, mat, 5)
        for i in (i_q1, i_q3):
            att = P[i] - U[i] * (spine_drop + 0.2)
            out = V((-U[i].x, -U[i].y, 0))
            out = out.normalized() if out.length > 1e-3 else side
            foot = att + out * 2.5
            foot.z = ground(foot.x, foot.y)
            if att.z - foot.z > 1.5:
                _aframe(att, foot, fwd, 3.0, mat, glow, lod)
    return _pack(P, U, {"axis": (tuple(a + ZUP * radius), tuple(b + ZUP * radius))}, _tris() - t0, skip)


# ------------------------------------------------------------------ vertical profiles: camelbacks, lifts, drops
def _vertical(start, fwd, segs, step):
    kv, S = _piecewise(segs)
    pts, _ups, pitch = _integrate(V(start), fwd, S, _zero, kv, step=step)
    return pts, pitch


def _profile_z(segs):
    """Height gained over pitch segments (pitch starts at 0)."""
    kv, S = _piecewise(segs)
    pts, _u, _p = _integrate(V((0, 0, 0)), V((1, 0, 0)), S, _zero, kv, step=0.5, sub=4)
    return pts[-1].z, pts


def camelback(start, direction=(1, 0), height=10.0, angle=32.0, valley_radius=18.0, crest_radius=24.0, count=1,
              decay=0.75, gap=0.0, step=1.0):
    """Airtime hills: `count` (1..5) hills, the first `height` m (3..40) above the start, each next one `decay`
    (0.5..1) times the last, climbing and diving at up to `angle` deg (15..60), with sine-rate transitions whose
    tightest radius is `valley_radius` in the valleys and `crest_radius` over the crests (rule of thumb for
    gentle airtime: crest_radius ~ v^2 / (1.4 g) at crest speed v). `gap` m flat between hills. Returns the
    element dict plus crests [(x, y, z)]. No structure of its own: wrap it with supports()."""
    fwd = _heading(direction)
    segs, crests_s = [], []
    h = height
    for k in range(count):
        a = math.radians(angle)
        for _ in range(30):
            up = [(_bump_len(a, valley_radius), "bump", a, 0)]
            crest = [(_bump_len(2 * a, crest_radius), "bump", -2 * a, 0)]
            kv, S = _piecewise(up + crest)
            pts, _u, pitch = _integrate(V((0, 0, 0)), V((1, 0, 0)), S, _zero, kv, step=0.25, sub=2)
            zmax = max(p.z for p in pts)
            d = (h - zmax) / math.sin(a)
            if d >= 0:
                break
            a *= 0.9
        d = max(0.0, d)
        segs += up + ([(d, "lin", 0, 0)] if d > 0 else []) + crest + ([(d, "lin", 0, 0)] if d > 0 else []) + \
            [(_bump_len(a, valley_radius), "bump", a, 0)]
        if gap > 0 and k < count - 1:
            segs.append((gap, "lin", 0, 0))
        h *= decay
    pts, pitch = _vertical(start, fwd, segs, step)
    crests = []
    for i in range(1, len(pts) - 1):
        if pts[i].z >= pts[i - 1].z and pts[i].z > pts[i + 1].z:
            crests.append(tuple(pts[i]))
    # level out residual height error at the exit
    dz = pts[-1].z - V(start).z
    n = len(pts)
    pts = [p - ZUP * dz * _smooth(i / (n - 1)) for i, p in enumerate(pts)]
    return _pack(pts, [None] * n, {"crests": crests})


def slope(start, direction=(1, 0), rise=-20.0, angle=50.0, r_in=20.0, r_out=24.0, lead=0.0, tail=4.0, step=1.0):
    """A straight climb or drop of `rise` m (+ up, - down) at up to `angle` deg (10..80) with sine-rate
    transitions of tightest radius r_in (into the slope) and r_out (out of it), `lead`/`tail` m level track
    before/after. The workhorse under lift_hill and the first drop."""
    fwd = _heading(direction)
    sg = 1 if rise >= 0 else -1
    a = math.radians(angle)
    for _ in range(40):
        t1 = [(_bump_len(a, r_in), "bump", sg * a, 0)]
        t2 = [(_bump_len(a, r_out), "bump", -sg * a, 0)]
        z, _ = _profile_z(t1 + t2)
        d = (abs(rise) - abs(z)) / math.sin(a)
        if d >= 0:
            break
        a *= 0.92
    d = max(0.0, d)
    segs = ([(lead, "lin", 0, 0)] if lead > 0 else []) + t1 + ([(d, "lin", 0, 0)] if d > 0 else []) + t2 + \
        ([(tail, "lin", 0, 0)] if tail > 0 else [])
    pts, pitch = _vertical(start, fwd, segs, step)
    s_climb = (lead, lead + _bump_len(a, r_in) + d + _bump_len(a, r_out))
    return _pack(pts, [None] * len(pts), {"angle": math.degrees(a), "straight": (lead + _bump_len(a, r_in),
                                                                                  lead + _bump_len(a, r_in) + d),
                                          "steep": s_climb})


def lift_hill(start, direction=(1, 0), height=30.0, angle=35.0, r_bottom=22.0, r_top=26.0, lead=4.0, crest=6.0,
              chain=True, catwalk=-1, gauge=1.1, spine_drop=0.72, lod=0, step=1.0, mat=MIDNIGHT, glow=CYAN):
    """A chain lift: `height` m (8..60) at `angle` deg (20..50), transitions of radius r_bottom / r_top, a
    level `crest` m at the top. chain=True lays the chain trough and dogs between the rails; catwalk = -1
    (right), +1 (left) or 0: a stepped service stair with handrails and runway bulbs beside the climb, landing
    at the crest. Returns the element dict plus lift (s0, s1) along the element, the chain's arc range for
    validate(lifts=...)."""
    e = slope(start, direction, height, angle, r_bottom, r_top, lead, crest, step)
    P = [V(p) for p in e["points"]]
    n = len(P)
    fwd = _heading(direction)
    t0 = _tris()
    ln = Line(P, None, None, False, step, auto=False)
    s0, s1 = e["steep"]
    if chain:
        # trough and chain dogs along the climb
        pts = []
        s = s0 - 3
        while s <= s1 + 3:
            p, T, U, L = ln.at(s)
            pts.append(p - U * 0.22)
            s += 2.0
        _tube_run(pts, 0.05, CHAIN, 4, 12)
        if lod == 0:
            s = s0 - 3
            while s <= s1 + 3:
                p, T, U, L = ln.at(s)
                _bar(p - U * 0.16, p - U * 0.16 + T * 0.22, 0.035, CHAIN, 3)
                s += 0.6
    if catwalk:
        side = catwalk
        off = gauge / 2 + 1.05
        a0, a1 = e["straight"]
        a0 = max(0.0, a0 - 2.0)
        a1 = min(ln.length, a1 + _bump_len(math.radians(e["angle"]), r_top) + crest)
        rail_in, rail_out, bulbs, stringers = [], [], [], [[], []]
        s = a0
        prev = None
        while s <= a1:
            p, T, U, L = ln.at(s)
            hp = V((T.x, T.y, 0)).normalized()
            lat = V((-hp.y, hp.x, 0)) * side
            c = p + lat * off - ZUP * 0.55
            for j, w in enumerate((-0.4, 0.4)):
                stringers[j].append(c + lat * w - ZUP * 0.1)
            rail_out.append(c + lat * 0.42 + ZUP * 1.05)
            if prev is not None:
                # treads: horizontal quads every rise of 0.2 m along the climb, a landing where level
                cz = prev.z
                while cz + 0.2 <= c.z:
                    cz += 0.2
                    u = (cz - prev.z) / max(c.z - prev.z, 1e-6)
                    q = prev.lerp(c, u)
                    run = 0.22 / max(T.z / max(math.hypot(T.x, T.y), 1e-3), 0.25) if T.z > 0.02 else 0.0
                    run = min(run, 0.6)
                    if lod == 0 and run > 0:
                        a = q + lat * 0.4
                        b = q - lat * 0.4
                        nk.add([a, b, b + hp * run, a + hp * run], [[0, 1, 2, 3]], MIDNIGHT_DARK)
                if T.z <= 0.05 or lod == 1:
                    a, b = prev + lat * 0.4, prev - lat * 0.4
                    nk.add([a, b, c - lat * 0.4, c + lat * 0.4], [[0, 1, 2, 3]], MIDNIGHT_DARK)
            if int(s / 2.0) != int((s - 1.0) / 2.0):
                nk.tube([c + lat * 0.42, c + lat * 0.42 + ZUP * 1.05], 0.03, mat, sides=3)
                if lod == 0:
                    _bar(p - U * spine_drop, c - ZUP * 0.1, 0.05, mat, 3)
            if lod == 0 and int(s / 1.5) != int((s - 1.0) / 1.5):
                bulbs.append(c + lat * 0.42 + ZUP * 1.12)
            prev = c
            s += 1.0
        for st in stringers:
            _tube_run(st, 0.05, mat, 4, 16)
        _tube_run(rail_out, 0.035, CHROME, 4, 16)
        _tube_run([q - ZUP * 0.5 for q in rail_out], 0.03, MAGENTA if glow else mat, 3, 16)
        for b in bulbs:
            _octa(b, 0.07, "bulb")
    e["tris"] = _tris() - t0
    e["lift"] = (s0, s1)
    return e


def brake_run(start, direction=(1, 0), length=30.0, drop=0.0, fins=True, fin_spacing=1.0, brake=(0.15, 0.95),
              gauge=1.1, lod=0, step=1.0):
    """A straight brake run `length` m (10..60) falling `drop` m (0..2) smoothly, with pairs of brake fins on
    the spine every `fin_spacing` m (0.6..2) over the fraction `brake` (start, end) of its length, and a
    magenta warning bar at the start of the fins. Returns the element dict."""
    fwd = _heading(direction)
    O = V(start)
    n = int(math.ceil(length / step)) + 1
    P = [O + fwd * (length * i / (n - 1)) - ZUP * drop * _smooth(i / (n - 1)) for i in range(n)]
    t0 = _tris()
    if fins:
        yaw = _yaw_along(fwd)
        sp = fin_spacing * (1 if lod == 0 else 2)
        s = length * brake[0]
        while s <= length * brake[1]:
            p = O + fwd * s - ZUP * drop * _smooth(s / length)
            for w in ((-0.14, 0.14) if lod == 0 else (0.0,)):
                q = p + V((-fwd.y, fwd.x, 0)) * w - ZUP * 0.5
                nk.box((0.035, 0.75, 0.3), q, FIN, yaw=yaw)
            s += sp
        p = O + fwd * (length * brake[0] - 0.6)
        _bar(p + V((-fwd.y, fwd.x, 0)) * (gauge / 2 + 0.25) - ZUP * 0.15,
             p - V((-fwd.y, fwd.x, 0)) * (gauge / 2 + 0.25) - ZUP * 0.15, 0.05, MAGENTA, 4)
    return _pack(P, [None] * n, None, _tris() - t0)


def turn(start, direction=(1, 0), angle=90.0, radius=15.0, rise=0.0, ease=0.3, speed=None, step=1.0):
    """A plan turn of `angle` deg (+ left, - right) at `radius` (6..60) with clothoid easements taking `ease`
    (0..0.5) of the turn at each end, climbing `rise` m (smoothly, level at both ends). speed=None leaves the
    bank free (auto banked from the ride's speed profile, like the web); a number banks for that speed."""
    fwd = _heading(direction)
    a = math.radians(angle)
    k = math.copysign(1.0 / radius, a)
    arc = abs(a) * radius
    Le = arc * min(max(ease, 0.0), 0.5)
    kh, S = _piecewise([(Le, "lin", 0.0, k), (arc - Le, "lin", k, k), (Le, "lin", k, 0.0)])

    def khs(s):
        return kh(s)

    roll = None
    if speed is not None:
        def roll(s):
            return max(-1.2, min(1.2, math.atan(speed * speed * khs(s) / G)))
    pts, ups, _ = _integrate(V(start), fwd, S, khs, _zero, step=step, roll=roll)
    n = len(pts)
    pts = [p + ZUP * rise * _smooth(i / (n - 1)) for i, p in enumerate(pts)]
    U = [None] * n if speed is None else ups
    return _pack(pts, U)


def connect(start, heading, end, end_heading, tension=0.42, step=1.0):
    """A closing piece: a cubic curve from `start` leaving along `heading` to `end` arriving along
    `end_heading` (plan headings; level at both ends), handles `tension` (0.25..0.6) x the distance.
    Bank free. Check it with validate()."""
    A, B = V(start), V(end)
    h0, h1 = _heading(heading), _heading(end_heading)
    d = (V((B.x, B.y, 0)) - V((A.x, A.y, 0))).length
    c0 = A + h0 * d * tension
    c1 = B - h1 * d * tension
    c0.z, c1.z = A.z, B.z
    fine = []
    m = max(20, int(d * 8))
    for i in range(m + 1):
        t = i / m
        q = A * (1 - t) ** 3 + c0 * 3 * t * (1 - t) ** 2 + c1 * 3 * t * t * (1 - t) + B * t ** 3
        q.z = A.z + (B.z - A.z) * _smooth(t)
        fine.append(q)
    cum = [0.0]
    for a, b in zip(fine, fine[1:]):
        cum.append(cum[-1] + (b - a).length)
    n = max(2, int(round(cum[-1] / step)))
    pts, j = [], 0
    for k in range(n + 1):
        s = cum[-1] * k / n
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        u = (s - cum[j]) / max(cum[j + 1] - cum[j], 1e-9)
        pts.append(fine[j].lerp(fine[j + 1], min(1.0, u)))
    return _pack(pts, [None] * len(pts))


# ------------------------------------------------------------------ station
def station(start, direction=(1, 0), length=30.0, side=1, width=None, deck_drop=0.85, canopy=True,
            canopy_clear=3.6, canopy_rise=1.8, bay=6.0, queue_rows=3, cars=5, car_len=2.4, car_gap=0.35,
            gauge=1.1, ground=None, lod=0, step=1.0, mat=MIDNIGHT, glow=MAGENTA):
    """The loading station: level track `length` m (20..60) from `start`; a platform on the `side` (+1 left of
    the direction of travel, -1 right) `width` m wide (default 2.6 boarding strip + 1.1 per queue row), its deck
    `deck_drop` m below the rail line, on a plinth or columns down to ground(x, y). Air gates (chrome with a
    magenta strip) at every car of a `cars`-car train (car_len + car_gap pitch, front car near the far end),
    fixed fence between; `queue_rows` switchback rails behind the boarding strip; a glass arched canopy on
    columns every `bay` m over platform and track whose lowest edge is `canopy_clear` (>= 3.0, mascot 2.45 m)
    above the deck. Returns the element dict plus boarding (point on the deck by the front gate), outline (deck
    corners, CCW), deck_z, gates [(x, y, z)], queue_entry, clear (lowest canopy height above the deck)."""
    canopy_clear = max(3.0, canopy_clear)
    fwd = _heading(direction)
    lat = V((-fwd.y, fwd.x, 0)) * side
    O = V(start)
    n = int(math.ceil(length / step)) + 1
    P = [O + fwd * (length * i / (n - 1)) for i in range(n)]
    width = width or (2.6 + 1.1 * queue_rows)
    zd = O.z - deck_drop
    o0 = gauge / 2 + 0.55
    o1 = o0 + width
    ground = ground or _flat
    t0 = _tris()
    yaw = _yaw_along(fwd)

    def at(s, o, z=zd):
        q = O + fwd * s + lat * o
        return V((q.x, q.y, z))

    # deck and its plinth / columns
    mid = at(length / 2, (o0 + o1) / 2, zd - 0.3)
    nk.box((width, length, 0.3), mid, DECK, yaw=yaw)
    nk.box((0.12, length, 0.04), at(length / 2, o0 + 0.06, zd), glow, yaw=yaw)    # platform edge strip
    gz = min(ground(*at(s, o)[:2]) for s in (0, length) for o in (o0, o1))
    if zd - 0.3 - gz < 1.4:
        nk.box((width - 0.2, length - 0.2, zd - 0.3 - gz + 0.4), at(length / 2, (o0 + o1) / 2, gz - 0.4), FOOTING,
               yaw=yaw)
    else:
        s = 1.0
        while s <= length - 0.9:
            for o in (o0 + 0.6, o1 - 0.6):
                q = at(s, o)
                g = ground(q.x, q.y)
                nk.tube([V((q.x, q.y, g)), V((q.x, q.y, zd - 0.3))], 0.22, mat, sides=6 if lod == 0 else 4)
                _footing(V((q.x, q.y, g)), 0.9, CYAN, lod)
            s += bay
    # air gates and fence along the platform edge
    pitch = car_len + car_gap
    gates = []
    front = length - 3.0
    centres = [front - k * pitch for k in range(cars)]
    eg = o0 + 0.3
    posts = []
    for c in centres:
        g0, g1 = c - 0.55, c + 0.55
        gates.append(tuple(at(c, eg)))
        for s0 in (g0, g1):
            posts.append(s0)
        # gate leaves: chrome frame with a magenta strip
        for a, b in ((g0 + 0.04, c - 0.02), (c + 0.02, g1 - 0.04)):
            pa, pb = at(a, eg, zd + 0.15), at(b, eg, zd + 0.15)
            nk.tube([pa, pa + ZUP * 0.85, pb + ZUP * 0.85, pb, pa], 0.025, CHROME, sides=3)
            _bar(pa + ZUP * 0.55, pb + ZUP * 0.55, 0.02, glow, 3)
    edges = sorted(posts)
    runs = [(0.4, edges[0])] + [(edges[i], edges[i + 1]) for i in range(1, len(edges) - 1, 2)] + \
        [(edges[-1], length - 0.4)]
    for a, b in runs:
        if b - a < 0.2:
            continue
        pa, pb = at(a, eg, zd), at(b, eg, zd)
        _bar(pa + ZUP * 1.05, pb + ZUP * 1.05, 0.035, CHROME, 4)
        _bar(pa + ZUP * 0.5, pb + ZUP * 0.5, 0.025, glow, 3)
    for s0 in edges + [0.4, length - 0.4]:
        q = at(s0, eg)
        _bar(q, q + ZUP * 1.1, 0.04, CHROME, 4)
    # switchback queue behind the boarding strip
    q0 = o0 + 2.6
    for r in range(queue_rows + 1):
        o = q0 + r * 1.1
        if o > o1 - 0.15:
            break
        a, b = (2.0, length - 0.5) if r % 2 == 0 else (0.5, length - 2.0)
        if r == 0:
            a, b = 0.5, length - 0.5
        pa, pb = at(a, o), at(b, o)
        _bar(pa + ZUP * 1.0, pb + ZUP * 1.0, 0.03, CHROME, 4)
        _bar(pa + ZUP * 0.55, pb + ZUP * 0.55, 0.02, CYAN, 3)
        k = max(1, int((b - a) / 2.0))
        for j in range(k + 1):
            q = at(a + (b - a) * j / k, o)
            _bar(q, q + ZUP * 1.0, 0.03, CHROME, 3)
    # canopy
    clear = None
    if canopy:
        oa, ob = -(gauge / 2 + 1.3), o1 - 0.25         # column lines: beyond the far rail, at the back edge
        zs = zd + canopy_clear
        nb = max(1, int(round(length / bay)))
        ribs = []
        for k in range(nb + 1):
            s = length * k / nb
            for o in (oa, ob):
                q = at(s, o)
                g = zd if o > 0 else ground(q.x, q.y)
                nk.tube([V((q.x, q.y, g)), V((q.x, q.y, zs))], 0.16, CHROME, sides=8 if lod == 0 else 5)
                if o < 0:
                    _footing(V((q.x, q.y, g)), 0.8, CYAN, lod)
            rib = [at(s, oa + (ob - oa) * j / 12, zs + canopy_rise * math.sin(PI * j / 12)) for j in range(13)]
            nk.tube(rib, 0.12, MAGENTA if k in (0, nb) else mat, sides=5)
            ribs.append(rib)
        for k in range(nb):
            for j in range(12):
                a, b = ribs[k][j], ribs[k][j + 1]
                c, d = ribs[k + 1][j + 1], ribs[k + 1][j]
                up = ZUP * 0.12
                nk.add([a + up, b + up, c + up, d + up], [[0, 1, 2, 3]], CANOPY)
        for j in (0, 6, 12):
            pts = [ribs[k][j] + ZUP * 0.15 for k in range(nb + 1)]
            nk.tube(pts, 0.05, CYAN if j == 6 else MAGENTA, sides=4)
        clear = canopy_clear
        if zs - 0.12 - zd < 3.0:
            print("asset_coaster.station: canopy lower than 3 m above the deck")
    outline = [tuple(at(0, o0)), tuple(at(length, o0)), tuple(at(length, o1)), tuple(at(0, o1))]
    if side < 0:
        outline = outline[::-1]
    boarding = tuple(at(front, o0 + 1.3))
    xs = [p[0] for p in outline] + [p.x for p in P]
    ys = [p[1] for p in outline] + [p.y for p in P]
    return _pack(P, [None] * n, {"boarding": boarding, "outline": outline, "deck_z": zd, "gates": gates,
                                 "queue_entry": tuple(at(0.8, o1 - 0.5)), "clear": clear,
                                 "box": (min(xs), max(xs), min(ys), max(ys))},
                 _tris() - t0, [(min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1)])


# ================================================================== 4. TUNNEL PORTAL
def tunnel_portal(position, direction=(1, 0), width=5.0, height=5.4, depth=3.0, face=(12.0, 9.0), frame=0.5,
                  rings=3, ring_spacing=1.8, ring_mats=(MAGENTA, CYAN), ring_pattern=None, face_mat=FACE,
                  frame_mat=MIDNIGHT, lining=TUNNEL, floor_drop=1.3, lod=0):
    """A tunnel mouth for the track: `position` = the centreline point at the mouth, `direction` = into the
    tunnel. Opening `width` x `height` (min 4.4 x 4.6 for the train) with a round head, measured from
    `floor_drop` below the rail line; a steel collar `frame` m thick, a face wall `face` (w, h), a dark lining
    `depth` m in, and `rings` neon hoops inside the mouth every `ring_spacing` m alternating `ring_mats`;
    ring_pattern (on, off) in metres dashes them (None = solid). Returns {opening (3D outline), tris}."""
    t0 = _tris()
    fwd = _heading(direction)
    right = V((fwd.y, -fwd.x, 0))
    O = V(position) - ZUP * floor_drop
    spring = height - width / 2

    def prof(inset=0.0, n=None):
        n = n or (14 if lod == 0 else 8)
        r = width / 2 - inset
        pts = [(r, 0.0), (r, spring)]
        for j in range(1, n):
            a = PI * j / n
            pts.append((r * math.cos(a), spring + r * math.sin(a)))
        pts += [(-r, spring), (-r, 0.0)]
        return pts

    def W(u, w, d):
        return O + right * u + ZUP * w + fwd * d

    inner = prof()
    outer = [(u * (width / 2 + frame) / (width / 2), w + (frame if w > spring - 1e-6 and abs(u) < width / 2 else 0))
             for u, w in inner]
    outer = []
    for u, w in inner:
        if w <= spring + 1e-6 and abs(abs(u) - width / 2) < 1e-6:
            outer.append((math.copysign(width / 2 + frame, u), w))
        else:
            a = math.atan2(w - spring, u)
            outer.append(((width / 2 + frame) * math.cos(a), spring + (width / 2 + frame) * math.sin(a)))
    m = len(inner)
    # collar: front face, lining
    for j in range(m - 1):
        a, b = inner[j], inner[j + 1]
        c, d = outer[j + 1], outer[j]
        nk.add([W(*a, -0.35), W(*b, -0.35), W(*c, -0.35), W(*d, -0.35)], [[3, 2, 1, 0]], frame_mat)
        nk.add([W(*d, -0.35), W(*c, -0.35), W(*c, 0.0), W(*d, 0.0)], [[0, 1, 2, 3]], frame_mat)
        nk.add([W(*a, -0.35), W(*b, -0.35), W(*b, depth), W(*a, depth)], [[0, 1, 2, 3]], lining)
    # face wall round the collar, out to a rectangle face[0] x face[1]
    fw, fh = face
    cx = 0.0
    rect = []
    for u, w in outer:
        a = math.atan2(w - spring, u) if w > 0.01 else (0.0 if u > 0 else PI)
        du, dw = math.cos(a), math.sin(a)
        tx = (fw / 2) / abs(du) if abs(du) > 1e-6 else 1e9
        tz = (fh - spring) / dw if dw > 1e-6 else 1e9
        t = min(tx, tz)
        rect.append((cx + du * t, spring + dw * t) if w > 0.01 else (math.copysign(fw / 2, u), w))
    for j in range(m - 1):
        a, b = outer[j], outer[j + 1]
        c, d = rect[j + 1], rect[j]
        nk.add([W(*a, 0.0), W(*b, 0.0), W(*c, 0.0), W(*d, 0.0)], [[3, 2, 1, 0]], face_mat)
    # the face's top corners
    for sg in (1, -1):
        j = max(range(m), key=lambda i: (rect[i][1], sg * rect[i][0]))
        c = (sg * fw / 2, fh)
        if abs(rect[j][0] - c[0]) > 0.05 or abs(rect[j][1] - c[1]) > 0.05:
            k = min(range(m), key=lambda i: abs(rect[i][0] - sg * fw / 2) + abs(rect[i][1] - spring))
            nk.add([W(*rect[k], 0.0), W(*c, 0.0), W(*rect[j], 0.0)], [[0, 1, 2]], face_mat)
    nk.box((fw + 0.4, 0.5, 0.35), W(0, fh, 0.25), frame_mat, yaw=_yaw_along(fwd))
    nk.box((fw + 0.5, 0.12, 0.1), W(0, fh + 0.35, -0.02), ring_mats[0], yaw=_yaw_along(fwd))
    # neon hoops
    for k in range(rings):
        d = 0.5 + k * ring_spacing
        if d > depth + 2:
            break
        pts = [W(u, w, d) for u, w in prof(0.12)]
        mat = ring_mats[k % len(ring_mats)]
        if ring_pattern:
            on, off = ring_pattern
            cum, run = 0.0, [pts[0]]
            state = True
            for a, b in zip(pts, pts[1:]):
                cum += (b - a).length
                if state:
                    run.append(b)
                if cum >= (on if state else off):
                    if state and len(run) > 1:
                        nk.tube(run, 0.07, mat, sides=4)
                    state = not state
                    run = [b]
                    cum = 0.0
            if state and len(run) > 1:
                nk.tube(run, 0.07, mat, sides=4)
        else:
            nk.tube(pts, 0.07, mat, sides=4 if lod == 0 else 3)
    # a ring on the collar's face
    nk.tube([W(u, w, -0.4) for u, w in prof(-frame * 0.5)], 0.06, ring_mats[-1], sides=4)
    return {"opening": [tuple(W(u, w, 0.0)) for u, w in inner], "tris": _tris() - t0}


# ================================================================== 5. VALIDATE
def validate(points, up=None, bank=None, closed=True, boxes=(), clearance=2.5, lifts=(), ground=None,
             street_clear=4.5, ground_clear=1.4, vert_max=5.0, vert_min=-1.0, inv_min=0.3, lat_max=2.0,
             jerk_max=0.035, web=None, line=None,
             quiet=False):
    """Check a centreline for a plausible, buildable ride, using the web ride's own speed model (launch
    over the first 28 m, gravity, drag, chain lift wherever the train goes uphill below 7 m/s).

    Problems reported (merged into spans along the track):
      clearance  the track comes within `clearance` m of another part of itself (> 10 m away along it)
      box        within `clearance` of a solid box (x0, x1, y0, y1, top) / (x0, x1, y0, y1, z0, z1); plain
                 (x0, x1, y0, y1) boxes are streets: with `ground` the track must be `street_clear` above them
      radius     curve too tight for the speed there: rider vertical g outside [vert_min, vert_max] or lateral
                 g above lat_max (with the bank the points carry, or the auto bank); upside down (car up
                 pointing below the horizon) under inv_min g: too slow for the inversion
      jerk       curvature (in the car's frame) changing faster than jerk_max per metre (a kink, a splice or a
                 gradient jump)
      ground     (with `ground`) the rail line less than `ground_clear` above ground(x, y) (the spine and the
                 car's underside hang about 1 m below it)
      stall      the web would have to chain-lift the train (uphill under 7 m/s) outside the `lifts` arc ranges
                 (s0, s1), or the train would not get over the top on its own
    Returns {ok, problems, length, speed (max, min), g (vertical max/min, lateral max), min_clearance, text}."""
    ln = line or _line(points, up, bank, closed, 1.0)
    N, ds = ln.N, ln.ds
    probs = []

    def add(kind, i, val, msg):
        probs.append((kind, i, val, msg))

    # clearance to itself
    min_clear = 1e9
    for i in range(N):
        for j in ln.near(ln.P[i], clearance + 3.0, ln.s[i], 10.0):
            d = (ln.P[j] - ln.P[i]).length
            min_clear = min(min_clear, d)
            if d < clearance:
                add("clearance", i, d, f"{d:.2f} m from the track at s={ln.s[j]:.0f}")
                break
    # boxes
    for b in boxes:
        if len(b) == 4:
            if ground is None:
                continue
            for i in range(N):
                p = ln.P[i]
                if b[0] <= p.x <= b[1] and b[2] <= p.y <= b[3]:
                    hgt = p.z - 1.2 - ground(p.x, p.y)
                    if hgt < street_clear:
                        add("box", i, hgt, f"only {hgt:.1f} m over the street {tuple(round(c, 1) for c in b)}")
            continue
        z0, z1 = (-1e9, b[4]) if len(b) == 5 else (b[4], b[5])
        for i in range(N):
            p = ln.P[i]
            dx = max(b[0] - p.x, 0, p.x - b[1])
            dy = max(b[2] - p.y, 0, p.y - b[3])
            dz = max(z0 - p.z, 0, p.z - z1)
            d = math.sqrt(dx * dx + dy * dy + dz * dz)
            if d < clearance:
                add("box", i, d, f"{d:.2f} m from box {tuple(round(c, 1) for c in b)}")
    # ground
    if ground is not None:
        for i in range(N):
            p = ln.P[i]
            g = ground(p.x, p.y)
            if g is not None and p.z - g < ground_clear and ln.U[i].z > 0:
                add("ground", i, p.z - g, f"rail line only {p.z - g:.1f} m above the ground")
    # g forces
    gv_max, gv_min, gl_max = -1e9, 1e9, 0.0
    W = max(1, int(round(1.5 / ds)))
    kap = []
    for i in range(N):
        a, b = ln._idx(i - W), ln._idx(i + W)
        if not ln.closed and (a == i or b == i):
            kap.append(V((0, 0, 0)))
            continue
        span = ln.arc_gap(ln.s[a], ln.s[b]) or 1e-6
        kap.append((ln.T[b] - ln.T[a]) / span)
    for i in range(N):
        v = ln.speed[i]
        f = kap[i] * v * v + ZUP * G
        gv = f.dot(ln.U[i]) / G
        gl = abs(f.dot(ln.L[i])) / G
        gv_max, gv_min, gl_max = max(gv_max, gv), min(gv_min, gv), max(gl_max, gl)
        r = 1.0 / max(kap[i].length, 1e-6)
        if gv > vert_max or gv < vert_min:
            add("radius", i, gv, f"vertical {gv:+.1f} g at {v:.0f} m/s, radius {r:.1f} m")
        elif ln.U[i].z < -0.2 and gv < inv_min:
            add("radius", i, gv, f"inverted at only {gv:+.1f} g ({v:.0f} m/s, radius {r:.1f} m): too slow")
        elif gl > lat_max:
            add("radius", i, gl, f"lateral {gl:.1f} g at {v:.0f} m/s, radius {r:.1f} m")
    # jerk: rate of change of curvature
    for i in range(N):
        a, b = ln._idx(i - 1), ln._idx(i + 1)
        if not ln.closed and (a == i or b == i):
            continue
        # in the car's own frame (a roll that carries the curvature round with it is not a jolt)
        ka = V((kap[a].dot(ln.U[a]), kap[a].dot(ln.L[a]), 0))
        kb = V((kap[b].dot(ln.U[b]), kap[b].dot(ln.L[b]), 0))
        dk = (kb - ka).length / max(ln.arc_gap(ln.s[a], ln.s[b]), 1e-6)
        if dk > jerk_max:
            add("jerk", i, dk, f"curvature jumps {dk:.3f} /m2")
    # stall / chain assists
    for i in range(N):
        on_lift = any(s0 <= ln.s[i] <= s1 for s0, s1 in lifts)
        if ln.lift[i] and not on_lift:
            add("stall", i, ln.speed[i], "the web would chain-lift here (uphill under 7 m/s)")
        elif ln.vphys[i] < 0.5 and not on_lift:
            add("stall", i, ln.vphys[i], "train would roll back here")
    # merge spans
    spans = []
    for kind in ("clearance", "box", "ground", "radius", "jerk", "stall"):
        idx = sorted((i, val, msg) for k, i, val, msg in probs if k == kind)
        cur = None
        for i, val, msg in idx:
            if cur and i - cur["i1"] <= 3:
                cur["i1"] = i
                if (kind in ("clearance", "box", "ground", "stall") and val < cur["val"]) or \
                        (kind in ("radius", "jerk") and abs(val) > abs(cur["val"])):
                    cur["val"], cur["msg"], cur["iw"] = val, msg, i
            else:
                cur = {"kind": kind, "i0": i, "i1": i, "val": val, "msg": msg, "iw": i}
                spans.append(cur)
    problems = []
    for sp in spans:
        p = ln.P[sp["iw"]]
        problems.append({"kind": sp["kind"], "s": (round(ln.s[sp["i0"]], 1), round(ln.s[sp["i1"]], 1)),
                         "at": (round(p.x, 1), round(p.y, 1), round(p.z, 1)), "detail": sp["msg"]})
    lines = [f"validate: {ln.length:.0f} m, speed {min(ln.speed):.1f}..{max(ln.speed):.1f} m/s, vertical "
             f"{gv_min:+.1f}..{gv_max:+.1f} g, lateral max {gl_max:.1f} g, nearest pass "
             f"{(f'{min_clear:.1f} m' if min_clear < 1e8 else 'none within ' + str(clearance + 3) + ' m')}: "
             f"{'OK' if not problems else str(len(problems)) + ' problem(s)'}"]
    for pr in problems:
        lines.append(f"  {pr['kind']:9s} s {pr['s'][0]:6.1f}..{pr['s'][1]:6.1f} at {pr['at']}: {pr['detail']}")
    text = "\n".join(lines)
    if not quiet:
        print(text)
    return {"ok": not problems, "problems": problems, "length": ln.length,
            "speed": (min(ln.speed), max(ln.speed)), "g": (gv_max, gv_min, gl_max), "min_clearance": min_clear,
            "text": text, "line": ln}


# ================================================================== joining and the ride path
def join(*elements):
    """Concatenate elements (dicts) or point lists end to start into {points, up, lifts} (the shared joint
    point is kept once). lifts = arc ranges of the lift_hill chains in the joined path."""
    P, U, lifts = [], [], []
    s_base = 0.0
    for e in elements:
        pts = e["points"] if isinstance(e, dict) else e
        ups = e.get("up") if isinstance(e, dict) else None
        ups = ups or [None] * len(pts)
        start = 0
        if P and (V(P[-1]) - V(pts[0])).length < 0.3:
            start = 1
        if isinstance(e, dict) and e.get("lift"):
            lifts.append((s_base + e["lift"][0], s_base + e["lift"][1]))
        for p, u in zip(pts[start:], ups[start:]):
            if P:
                s_base += (V(p) - V(P[-1])).length
            P.append(tuple(p))
            U.append(u)
    return {"points": P, "up": U, "lifts": lifts}


def splice(path, element, closed=True, blend=4.0):
    """Replace the stretch of `path` (points, or {points, up}) between the points nearest the element's start
    and end with the element. Path points within `blend` m of either joint are dropped so the spline eases
    in. The element's start must sit on the path's line, heading the same way. Returns {points, up}."""
    pts = [V(p) for p in (path["points"] if isinstance(path, dict) else path)]
    ups = (path.get("up") if isinstance(path, dict) else None) or [None] * len(pts)
    a, b = V(element["start"]), V(element["end"])
    n = len(pts)
    ia = min(range(n), key=lambda i: (pts[i] - a).length)
    ib = min(range(n), key=lambda i: (pts[i] - b).length)
    # walk from ia forward to ib
    keep_before, keep_after = [], []
    i = ib
    while True:
        i = (i + 1) % n if closed else i + 1
        if (closed and i == ia) or (not closed and i >= n):
            break
        keep_after.append(i)
    keep_after = [i for i in keep_after if (pts[i] - b).length > blend and (pts[i] - a).length > blend]
    order = keep_after
    newP = [pts[i] for i in order] + [V(p) for p in element["points"]]
    newU = [ups[i] for i in order] + list(element["up"])
    return {"points": [tuple(p) for p in newP], "up": newU}


def ride_path(points, up=None, bank=None, closed=True, step=2.1, line=None):
    """The PATH the web rides (web/src/rides/coaster.js): the centreline resampled every `step` m with, per point,
    how the car sits on the rails. Pass ALL of it to the land's path mark:

        rp = ride_path(...)
        nk.path("coaster", rp["points"], closed=True, bank=rp["bank"], up=rp["up"], length=rp["length"])

    The agreed format (one value per PATH point; the web reads `up` first, else `bank`):
      up    the car's up vector, unit, square to the track, ALREADY in web space (x east, y up, z south =
            (x, z, -y) of the Blender vector; nk.path converts the points but not extra props). Exact through
            any inversion; the web turns it evenly from one point to the next.
      bank  radians: the roll about the direction of travel that takes the UPRIGHT up (world up made square
            to the track, (Z - T * T.z) normalised) to the car's up; + leans the car's up to its LEFT (up x
            forward), 0 = upright, +-pi/2 = on its side, +-pi = upside down (the top of a loop). It is defined
            only where the track is more than about 18 degrees off vertical (|T.z| < 0.95). On steeper track
            the upright frame flips and means nothing: there the value written is the last good one, and the
            web IGNORES it and instead carries the up of the nearest good points on both sides along the
            track without twisting (parallel transport), blending the two. So a loop reads 0 on the way up,
            is carried through the vertical, reads pi over the top, is carried again and reads 0 on the way
            out. At step 2.1 m this reproduces the kit's frame to within 0.3 degrees on the demo ride.
    A land that lays a track by hand without this kit may instead give `roll` (radians, same sign): the roll
    from the frame that follows the track without twisting and starts upright at the first point.
    The web's speed model is unchanged by any of this (see WEB above and validate())."""
    ln = line or _line(points, up, bank, closed, 1.0)
    n = max(3, int(round(ln.length / step)))
    out, banks, ups, prev = [], [], [], 0.0
    for k in range(n if closed else n + 1):
        P, T, U, L = ln.at(ln.length * k / n)
        b = bank_of(T, U)
        b = prev if b is None else b
        out.append(tuple(round(c, 3) for c in P))
        banks.append(round(b, 3))
        ups.append([round(U.x, 4), round(U.z, 4), round(-U.y, 4)])
        prev = b
    return {"points": out, "bank": banks, "up": ups, "length": round(ln.length, 1)}


# ================================================================== demo ride and preview
def demo_ground(x, y):
    """Uneven ground for the demo: gentle swells, 0..5 m."""
    return 1.6 + 1.3 * math.sin(x / 23.0 + 0.4) + 1.1 * math.cos(y / 17.0) + 0.6 * math.sin((x + y) / 9.0)


DEMO_STREET = (52.0, 150.0, 58.0, 68.0)              # a street under the chain lift (feet keep out)
DEMO_HALL = (-98.0, -86.0, 26.0, 46.0, -2.0, 6.0)    # a low hall under the camelbacks (keep-out, solid)


def demo_layout(ground=demo_ground, origin=(46.0, 16.0), yaw_heading=(1.0, 0.0), lod=0, structure=True):
    """The demo ride (about 650 m), counter-clockwise: the station (platform on the right) at `origin`
    heading `yaw_heading`, a left turn onto a 34 m chain lift, a left turn at the top, the first drop over the
    street, a 19 m loop, a corkscrew, a climbing left turn, two camelbacks over the hall, a 1.25-turn helix, a
    long brake run and an S of two quarter turns into the station; the brake run's length and the turns' radius
    are solved so the circuit closes. Returns (elements by name, joined path {points, up, lifts})."""
    ox, oy = origin
    h = _heading(yaw_heading)
    lft = V((-h.y, h.x, 0))
    O = V((ox, oy, 0))

    def loc(p):                         # world -> (along, left) relative to the station start
        q = V((p[0], p[1], 0)) - O
        return q.dot(h), q.dot(lft)

    def gmax(a, b, n=40):               # highest ground on the straight line a -> b (plan)
        return max(ground(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1))

    z0 = gmax((ox, oy), tuple(O + h * 30.0)) + 1.6
    E = {}

    def nxt(e):
        return e["end"], e["heading"]

    E["station"] = station((ox, oy, z0), h, 30.0, side=-1, ground=ground, lod=lod)
    p, d = nxt(E["station"])
    E["t1"] = turn(p, d, 90.0, 12.0, ease=0.35)
    p, d = nxt(E["t1"])
    E["lift"] = lift_hill(p, d, height=34.0 + z0 - p[2], angle=40.0, r_bottom=16.0, r_top=18.0, lead=2.0, crest=3.0,
                          catwalk=-1, lod=lod)
    p, d = nxt(E["lift"])
    E["t2"] = turn(p, d, 90.0, 12.0, ease=0.3)
    p, d = nxt(E["t2"])
    ahead = (p[0] + d[0] * 90, p[1] + d[1] * 90)
    E["drop"] = slope(p, d, rise=-(p[2] - gmax(p, ahead) - 2.4), angle=58.0, r_in=14.0, r_out=24.0, tail=4.0)
    p, d = nxt(E["drop"])
    E["loop"] = loop(p, None, d, height=19.0, offset=3.4, hand=-1, lead=7.0, anchor="start", ground=ground,
                     structure=structure, lod=lod)
    p, d = nxt(E["loop"])
    E["cork"] = corkscrew(p, d, length=40.0, radius=2.0, hand=-1, lead=4.0, ground=ground, structure=structure,
                          lod=lod)
    p, d = nxt(E["cork"])
    E["t3"] = turn(p, d, 90.0, 16.0, rise=3.0, ease=0.4)
    p, d = nxt(E["t3"])
    E["camel"] = camelback(p, d, height=5.5, angle=26.0, valley_radius=20.0, crest_radius=22.0, count=2, decay=0.75)
    p, d = nxt(E["camel"])
    z_back = max(gmax(p, (ox, oy)), gmax((p[0], p[1] - 30), (ox, oy - 30)), z0 - 1.6) + 2.6
    E["helix"] = helix(p, 9.0, turns=1.25, drop=p[2] - z_back, direction=d, hand=1, speed=12.0, ease=12.0,
                       anchor="start", ground=ground, structure=structure, lod=lod)
    p, d = nxt(E["helix"])
    # close: the brake run and an S of two quarter turns into the station; the brake run's length and the turns'
    # radius are solved (Newton) so the S ends exactly on the station's start
    def closing(Lb, R, build=False):
        b = brake_run(p, d, Lb, brake=(max(0.05, 1 - 30.0 / Lb), 0.97), lod=lod) if build else \
            brake_run(p, d, Lb, fins=False)
        q, e = nxt(b)
        t = turn(q, e, 90.0, R, ease=0.35)
        q, e = nxt(t)
        m = turn(q, e, -90.0, R, rise=z0 - q[2], ease=0.35)
        return (b, t, m), V(loc(m["end"]))

    a_h, l_h = loc(p)
    R, Lb = max(8.0, -l_h / 2.2), max(12.0, -a_h - 2.2 * max(8.0, -l_h / 2.2))
    for _ in range(8):
        _, err = closing(Lb, R)
        if err.length < 0.01:
            break
        _, eL = closing(Lb + 0.5, R)
        _, eR = closing(Lb, R + 0.5)
        j11, j21 = (eL.x - err.x) / 0.5, (eL.y - err.y) / 0.5
        j12, j22 = (eR.x - err.x) / 0.5, (eR.y - err.y) / 0.5
        det = j11 * j22 - j12 * j21
        if abs(det) < 1e-9:
            break
        Lb -= (j22 * err.x - j12 * err.y) / det
        R -= (-j21 * err.x + j11 * err.y) / det
        Lb, R = max(6.0, Lb), max(7.0, R)
    (E["brake"], E["t5"], E["home"]), _ = closing(Lb, R, build=True)
    order = ["station", "t1", "lift", "t2", "drop", "loop", "cork", "t3", "camel", "helix", "brake", "t5", "home"]
    J = join(*[E[k] for k in order])
    if (V(J["points"][-1]) - V(J["points"][0])).length < 0.3:
        J["points"].pop()
        J["up"].pop()
    return E, J


def build(x=0.0, y=0.0, z=0.0, yaw=0.0, scale=1.0, group=None, lod=0, ground=None, keepout=(), **opts):
    """ASSETS.md entry point: the demo ride with its station starting at (x, y), heading `yaw` (nk yaw: the
    train leaves facing (sin yaw, -cos yaw)), on ground(x, y) (default flat at z). scale is ignored (a coaster is
    built to its own dimensions). Returns {elements, path, track, supports, validate, tris}."""
    ground = ground or (lambda _x, _y: z)
    t0 = _tris()
    E, J = demo_layout(ground, (x, y), _heading(yaw), lod)
    ln = Line(J["points"], J["up"], None, True, 1.0 if lod == 0 else 2.0)
    tr = track(None, line=ln, closed=True, lod=lod)
    skip = [b for k in ("loop", "helix", "cork", "station") for b in E[k]["skip"]]
    sp = supports(None, ground, line=ln, closed=True, keepout=list(keepout), skip=skip, lod=lod)
    rep = validate(None, line=ln, lifts=J["lifts"], quiet=True)
    return {"elements": E, "path": J, "track": tr, "supports": sp, "validate": rep, "tris": _tris() - t0}


# ------------------------------------------------------------------ preview rendering
def _ground_mesh(fn, x0, x1, y0, y1, cell=2.0, mat=None):
    mat = mat or nk.mat_def("coaster_ground", "#3a3050", 0.9, 0.0)
    nx, ny = int((x1 - x0) / cell), int((y1 - y0) / cell)
    for i in range(nx):
        for j in range(ny):
            xa, xb, ya, yb = x0 + i * cell, x0 + (i + 1) * cell, y0 + j * cell, y0 + (j + 1) * cell
            nk.add([(xa, ya, fn(xa, ya)), (xb, ya, fn(xb, ya)), (xb, yb, fn(xb, yb)), (xa, yb, fn(xa, yb))],
                   [[0, 1, 2, 3]], mat, None, True)


def _dusk_scene(res=(1600, 900)):
    import bpy
    sc = bpy.context.scene
    w = bpy.data.worlds.new("dusk")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.06, 0.03, 0.10, 1)
    cr.elements[1].position, cr.elements[1].color = 0.55, (0.035, 0.03, 0.12, 1)
    e = cr.elements.new(0.5)
    e.color = (0.55, 0.16, 0.22, 1)
    e2 = cr.elements.new(0.515)
    e2.color = (0.26, 0.08, 0.26, 1)
    bg.inputs["Strength"].default_value = 2.2
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color = 3.2, (1.0, 0.6, 0.5)
    sun.rotation_euler = (math.radians(76), 0, math.radians(-125))
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
    fill.data.energy, fill.data.color = 1.6, (0.5, 0.55, 1.0)
    fill.rotation_euler = (math.radians(40), 0, math.radians(60))
    sc.collection.objects.link(fill)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_end = 2000
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    try:
        sc.eevee.taa_render_samples = 32
    except AttributeError:
        pass
    sc.render.resolution_x, sc.render.resolution_y = res
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Punchy"
    except Exception:  # noqa: BLE001
        pass
    _bloom(sc)
    return cam


def _bloom(sc):
    """Fog-glow bloom in the compositor so neon reads like the park's runtime bloom."""
    try:
        import bpy
        if hasattr(sc, "compositing_node_group"):
            ng = bpy.data.node_groups.new("bloom", "CompositorNodeTree")
            inp = ng.nodes.new("NodeGroupInput")
            out = ng.nodes.new("NodeGroupOutput")
            ng.interface.new_socket("Image", in_out="INPUT", socket_type="NodeSocketColor")
            ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            rl = ng.nodes.new("CompositorNodeRLayers")
            gl = ng.nodes.new("CompositorNodeGlare")
            for k, v in (("Type", "Bloom"), ("Quality", "High")):
                if k in gl.inputs:
                    gl.inputs[k].default_value = v
            if "Threshold" in gl.inputs:
                gl.inputs["Threshold"].default_value = 1.2
            if "Strength" in gl.inputs:
                gl.inputs["Strength"].default_value = 0.6
            if "Size" in gl.inputs:
                gl.inputs["Size"].default_value = 0.6
            ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
            ng.links.new(gl.outputs["Image"], out.inputs[0])
            sc.compositing_node_group = ng
            sc.render.use_compositing = True
    except Exception as ex:  # noqa: BLE001
        print("asset_coaster: no bloom", ex)


def _shoot(cam, pos, target, path, lens=28):
    import bpy
    cam.data.lens = lens
    cam.location = pos
    cam.rotation_euler = (V(target) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("ASSET preview", path)


def _boxes_mesh():
    hall = DEMO_HALL
    g = min(demo_ground(x, y) for x in (hall[0], hall[1]) for y in (hall[2], hall[3]))
    nk.box((hall[1] - hall[0], hall[3] - hall[2], hall[5] - g), ((hall[0] + hall[1]) / 2, (hall[2] + hall[3]) / 2, g),
           nk.mat_def("coaster_demo_hall", "#3a2450", 0.6, 0.1))
    nk.box((hall[1] - hall[0] + 0.3, hall[3] - hall[2] + 0.3, 0.3), ((hall[0] + hall[1]) / 2, (hall[2] + hall[3]) / 2,
                                                                     hall[5]), "neon_violet")
    st = DEMO_STREET
    pts = []
    y = st[2]
    while y < st[3]:
        pts.append(y)
        y += 2.0
    for ya in pts:
        yb = ya + 2.0
        nk.add([(st[0], ya, demo_ground(st[0], ya) + 0.06), (st[1], ya, demo_ground(st[1], ya) + 0.06),
                (st[1], yb, demo_ground(st[1], yb) + 0.06), (st[0], yb, demo_ground(st[0], yb) + 0.06)],
               [[0, 1, 2, 3]], nk.mat_def("coaster_demo_street", "#151020", 0.25, 0.3))
    for x in (st[0] + 0.3, st[1] - 0.3):
        nk.tube([(x, yy, demo_ground(x, yy) + 0.1) for yy in pts], 0.06, "neon_violet", sides=3)


def preview(outdir):
    import bpy
    os.makedirs(outdir, exist_ok=True)
    report = {}
    for lod in (1, 0):
        nk.reset()
        t0 = _tris()
        E, J = demo_layout(demo_ground, lod=lod)
        el_tris = _tris() - t0
        ln = Line(J["points"], J["up"], None, True, 1.0 if lod == 0 else 2.0)
        tr = track(None, line=ln, closed=True, lod=lod)
        skip = [b for k in ("loop", "helix", "cork", "station") for b in E[k]["skip"]]
        sp = supports(None, demo_ground, line=ln, closed=True, keepout=[DEMO_STREET, DEMO_HALL[:4]], skip=skip,
                      lod=lod)
        report[lod] = (tr["tris"], sp["tris"], el_tris, ln.length, sp)
        print(f"DEMO lod{lod}: length {ln.length:.0f} m, track {tr['tris']} tris, supports {sp['tris']} tris "
              f"({sp['bents']} bents, {sp['towers']} towers, {sp['posts']} posts, {sp['portals']} portals, "
              f"{len(sp['skipped'])} skipped), element structure {el_tris} tris, total "
              f"{tr['tris'] + sp['tris'] + el_tris}")
    rep = validate(None, line=ln, lifts=J["lifts"], boxes=[DEMO_HALL, DEMO_STREET], ground=demo_ground)
    with open(os.path.join(outdir, "coaster_validate.txt"), "w") as f:
        f.write(rep["text"] + "\n")
        for lod, (a, b, c, L, sp) in sorted(report.items()):
            f.write(f"lod{lod}: length {L:.0f} m track {a} supports {b} elements {c} total {a + b + c}\n")
        f.write("skipped supports: " + repr(report[0][4]["skipped"]) + "\n")
        f.write("station: " + repr({k: E["station"][k] for k in ("boarding", "deck_z", "clear")}) + "\n")
    xs = [p[0] for p in J["points"]]
    ys = [p[1] for p in J["points"]]
    x0, x1, y0, y1 = min(xs) - 30, max(xs) + 30, min(ys) - 30, max(ys) + 30
    _ground_mesh(demo_ground, x0, x1, y0, y1, 2.0)
    _boxes_mesh()
    # a tunnel portal on the brake run's approach and the guest for scale on the platform
    br = E["brake"]
    hb = br["heading"]
    tp = V(br["start"]) + V((hb[0], hb[1], 0)) * 6.0
    tunnel_portal(tuple(tp), hb, rings=3, ring_pattern=None, lod=0)
    b = E["station"]["boarding"]
    nk.cyl(0.25, 1.78, b, "skin_guest", seg=10)
    nk.cyl(0.35, 2.45, (b[0] + 1.5, b[1], b[2]), "plush_pink", seg=10)
    nk.build()
    cam = _dusk_scene()
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    _shoot(cam, (cx + 25, y0 - 60, 95), (cx - 5, cy + 10, 4), os.path.join(outdir, "coaster_demo_wide.png"), lens=20)
    lp = E["loop"]["top"]
    _shoot(cam, (lp[0] + 30, lp[1] - 38, 8), (lp[0] - 2, lp[1] + 2, lp[2] * 0.5),
           os.path.join(outdir, "coaster_demo_loop.png"), lens=26)
    hc = E["helix"]["center"]
    st = E["station"]["boarding"]
    _shoot(cam, (st[0] - 12, st[1] + 26, st[2] + 9), (st[0] + 14, st[1] - 2, st[2] + 2),
           os.path.join(outdir, "coaster_demo_station.png"), lens=24)
    _shoot(cam, (hc[0] - 34, hc[1] + 30, 22), (hc[0] + 6, hc[1] - 8, 6), os.path.join(outdir, "coaster_demo_helix.png"),
           lens=24)
    _shoot(cam, (cx, cy - 1, 260), (cx, cy, 0), os.path.join(outdir, "coaster_demo_top.png"), lens=30)
    _sheet(outdir)
    return rep


def _sheet(outdir):
    """Parameter sheet: six sets side by side (loops of 14/22/30 m, helices, a corkscrew, track styles)."""
    import bpy
    nk.reset()
    flat = _flat
    xs = 0.0
    sets = [
        ("loop h14 r4 offset3", lambda x: loop((x, 0, 1.5), 4.0, (0, 1), 14.0, 3.0, 1, 4.0, ground=flat)),
        ("loop h22 default", lambda x: loop((x, 0, 1.5), None, (0, 1), 22.0, 3.4, 1, 4.0, ground=flat)),
        ("loop h30 r8", lambda x: loop((x, 0, 1.5), 8.0, (0, 1), 30.0, 4.5, 1, 4.0, ground=flat)),
        ("helix r8 1.5 turns", lambda x: helix((x, 0, 12), 8.0, 1.5, 9.0, (0, 1), 1, ground=flat)),
        ("helix r12 2 turns climb", lambda x: helix((x, 0, 2), 12.0, 2.0, -10.0, (0, 1), -1, ground=flat)),
        ("corkscrew r3", lambda x: corkscrew((x, -14, 3.0), (0, 1), 26.0, 3.0, 1, ground=flat)),
    ]
    labels = []
    for label, fn in sets:
        e = fn(xs)
        ln = Line(e["points"], e["up"], None, False, 1.0)
        style = {}
        if "r8 1.5" in label:
            style = dict(gauge=1.3, edge_pattern=None, edge_mats=(CYAN, CYAN), spine_glow=MAGENTA)
        if "climb" in label:
            style = dict(spine_r=0.0, edge_pattern=(1.2, 0.4))
        track(None, line=ln, **style)
        supports(None, flat, line=ln, skip=e["skip"])
        xmax = max(p[0] for p in e["points"])
        xmin = min(p[0] for p in e["points"])
        w = max(xmax - xmin, 30.0)
        labels.append((f"{label}\n[{e['tris']} structure tris]", ((xmin + xmax) / 2, -22.0, 0.2)))
        xs += w + 10.0
    _ground_mesh(lambda x, y: 0.0, -20, xs + 10, -40, 40, 4.0)
    nk.build()
    for text, pos in labels:
        cu = bpy.data.curves.new("t", "FONT")
        cu.body = text
        cu.align_x = "CENTER"
        cu.size = 2.4
        t = bpy.data.objects.new("t", cu)
        bpy.context.scene.collection.objects.link(t)
        t.location = pos
        t.rotation_euler = (math.radians(70), 0, 0)
        cu.materials.append(nk._material("neon_gold"))
    cam = _dusk_scene((2400, 800))
    _shoot(cam, (xs / 2 - 15, -215, 48), (xs / 2 - 15, 0, 9), os.path.join(outdir, "coaster_sheet.png"), lens=30)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in a:
        i = a.index("--preview")
        preview(a[i + 1] if i + 1 < len(a) else os.path.join(nk.PREVIEW_DIR, "assets"))
