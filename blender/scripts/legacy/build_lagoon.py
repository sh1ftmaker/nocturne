"""Siren's Lagoon: turquoise water, falls and a domed palace, the Crimson ship, The Siren's Kiss.

Run:  Blender -b --factory-startup --python-exit-code 1 -P build_lagoon.py  [-- --no-preview]
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
from mathutils import Vector  # noqa: E402

nk.reset()
rng = random.Random(7)
V = Vector
PI = math.pi

nk.mat_def("lagoon_rock", "#b39c98", 0.9, 0.0, "#a56e60", 0.24)
nk.mat_def("lagoon_rock_dark", "#7d6884", 0.93, 0.0, "#4a3470", 0.22)
nk.mat_def("lagoon_bed", "#0e8d9c", 0.6, 0.0, "#0fb6c4", 0.55)
nk.mat_def("lagoon_sail", "#fbeed4", 0.8, 0.0, "#ffd59a", 0.30)
nk.mat_def("lagoon_palace", "#f0e4da", 0.55, 0.0, "#ffc08a", 0.26)
nk.mat_def("lagoon_dome", "#2b3f9c", 0.28, 0.45, "#16245f", 0.45)
nk.mat_def("lagoon_bougain", "#c8318f", 0.8, 0.0, "#c8318f", 0.22)
nk.mat_def("lagoon_foam", "#eafcff", 0.3, 0.0, "#bfeeff", 1.3, 0.85)

# ------------------------------------------------------------------ geometry helpers
CX, CY, RX, RY = 112.0, -100.0, 45.0, 32.0


def facing(yaw):
    return V((math.sin(yaw), -math.cos(yaw), 0))


def yaw_to(dx, dy):
    return math.atan2(dx, -dy)


def frame(cx, cy, yaw, z0=0.0):
    """local (x right, y back, z) -> world; local -Y is the front."""
    c, s = math.cos(yaw), math.sin(yaw)

    def f(x, y, z=0.0):
        return V((cx + x * c - y * s, cy + x * s + y * c, z0 + z))
    return f


def ell(t, k=0.0, z=0.0):
    return V((CX + (RX + k) * math.cos(t), CY + (RY + k) * math.sin(t), z))


def in_ell(x, y, k=0.0):
    return ((x - CX) / (RX + k)) ** 2 + ((y - CY) / (RY + k)) ** 2 < 1


def glint(p, r=0.07, mat="bulb", group=None):
    p = V(p)
    v = [p + V(d) * r for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    nk.add(v, [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]],
           mat, group)


def glints(points, spacing=0.6, r=0.07, mat="bulb", group=None):
    P = [V(p) for p in points]
    carry = 0.0
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        s = carry
        while s < L:
            glint(a.lerp(b, s / L), r, mat, group)
            s += spacing
        carry = s - L


def sagline(a, b, sag, n=8):
    a, b = V(a), V(b)
    return [a.lerp(b, i / n) - V((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def string_lights(a, b, sag=0.5, spacing=0.55, r=0.065):
    pts = sagline(a, b, sag)
    nk.tube(pts, 0.015, "iron", sides=3)
    glints([p - V((0, 0, 0.07)) for p in pts], spacing, r)


def blob(pos, r, mat, scale=(1, 1, 1), jit=0.28, seg=7, rings=5, group=None):
    """Faceted jittered rock / bush."""
    pos = V(pos)
    verts = [V((0, 0, -r * scale[2]))]
    for j in range(1, rings):
        a = -PI / 2 + PI * j / rings
        for i in range(seg):
            t = (i + 0.5 * (j % 2)) / seg * math.tau
            k = 1 + rng.uniform(-jit, jit)
            verts.append(V((r * math.cos(a) * math.cos(t) * scale[0] * k,
                            r * math.cos(a) * math.sin(t) * scale[1] * k,
                            r * math.sin(a) * scale[2] * k)))
    verts.append(V((0, 0, r * scale[2])))
    top = len(verts) - 1
    faces = [[0, 1 + (i + 1) % seg, 1 + i] for i in range(seg)]
    for j in range(rings - 2):
        a, b = 1 + j * seg, 1 + (j + 1) * seg
        faces += [[a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i] for i in range(seg)]
    last = 1 + (rings - 2) * seg
    faces += [[last + i, last + (i + 1) % seg, top] for i in range(seg)]
    nk.add([pos + v for v in verts], faces, mat, group)


def flowers(center, spread, n, mat="lagoon_bougain", r=0.12):
    c = V(center)
    for _ in range(n):
        d = V((rng.uniform(-1, 1) * spread[0], rng.uniform(-1, 1) * spread[1], rng.uniform(-1, 1) * spread[2]))
        glint(c + d, r * rng.uniform(0.7, 1.35), mat)


def vine(p, length, mat="lagoon_bougain", spread=0.22, n=16):
    p = V(p)
    for i in range(n):
        t = i / n
        q = p + V((rng.uniform(-spread, spread) * (1 - t * 0.5), rng.uniform(-spread, spread) * (1 - t * 0.5),
                   -t * length))
        glint(q, 0.13 * (1 - t * 0.4), mat if rng.random() < 0.68 else "leaf")


def lantern(pos, s=1.0):
    """Standing lantern, pos = base."""
    p = V(pos)
    nk.box((0.34 * s, 0.34 * s, 0.07 * s), p, "iron")
    nk.box((0.22 * s, 0.22 * s, 0.36 * s), p + V((0, 0, 0.07 * s)), "window_warm")
    for dx in (-0.14, 0.14):
        for dy in (-0.14, 0.14):
            nk.box((0.035 * s, 0.035 * s, 0.42 * s), p + V((dx * s, dy * s, 0.06 * s)), "gold")
    nk.cyl(0.24 * s, 0.18 * s, p + V((0, 0, 0.45 * s)), "iron", seg=4, r2=0.04 * s)
    glint(p + V((0, 0, 0.68 * s)), 0.05 * s, "gold")


def prop(name, x, y, yaw=0.0, r=None, scale=1.0, z=0.0):
    nk.prop(name, (x, y, z), yaw, scale=scale)
    if r:
        nk.collider_circle(x, y, r)


def palm(x, y, h=6.5, lean=None, collide=True, z=0.0, lights=True):
    lean = lean if lean is not None else (rng.uniform(-1, 1), rng.uniform(-1, 1))
    pts = []
    for i in range(7):
        t = i / 6
        pts.append(V((x + lean[0] * t * t, y + lean[1] * t * t, z + h * t)))
    for i in range(6):
        a, b = pts[i], pts[i + 1]
        d = b - a
        pitch = math.atan2(math.hypot(d.x, d.y), d.z)
        nk.cyl(0.27 - i * 0.025, d.length * 1.04, a, "wood", seg=7, r2=0.2 - i * 0.02, caps=False,
               rot=(0, pitch, math.atan2(d.y, d.x)), smooth=False)
    top = pts[-1]
    for k in range(10):
        a = k / 10 * math.tau + rng.uniform(-0.2, 0.2)
        L = rng.uniform(2.4, 3.2)
        rise = rng.uniform(0.5, 1.5)
        d = V((math.cos(a), math.sin(a), 0))
        side = V((-d.y, d.x, 0))
        spine, edgeL, edgeR = [], [], []
        for i in range(6):
            t = i / 5
            p = top + d * L * t + V((0, 0, rise * 4 * t * (1 - t) * 0.8 - 1.2 * t * t))
            w = 0.55 * math.sin(PI * min(0.93, t * 0.85 + 0.1)) * (1.0 if i % 2 else 0.72)
            spine.append(p)
            edgeL.append(p + side * w - V((0, 0, w * 0.5)))
            edgeR.append(p - side * w - V((0, 0, w * 0.5)))
        for i in range(5):
            nk.quad(spine[i], spine[i + 1], edgeL[i + 1], edgeL[i], "leaf")
            nk.quad(spine[i], edgeR[i], edgeR[i + 1], spine[i + 1], "leaf")
    for k in range(3):
        blob(top + V((math.cos(k * 2.1) * 0.22, math.sin(k * 2.1) * 0.22, -0.2)), 0.18, "wood_dark", jit=0.1)
    if lights:
        for i in range(22):
            t = i / 22 * 0.9
            j = int(t * 6)
            p = pts[j].lerp(pts[j + 1], t * 6 - j)
            glint(p + V((math.cos(i * 1.7) * 0.29, math.sin(i * 1.7) * 0.29, 0)), 0.045)
    if collide:
        nk.collider_circle(x, y, 0.4)


def arch_window(f, x, y, z, w, h, yaw, mat="window_warm", trim="gold", frame_it=True):
    """Arched pane on a wall whose front is local -Y of frame f (f(x, y, z))."""
    r = w / 2
    sh = h - r
    poly = [(-r, 0), (r, 0)] + [(r * math.cos(PI * i / 6), sh + r * math.sin(PI * i / 6)) for i in range(7)]
    nk.extrude(poly, 0.07, f(x, y, z), mat, yaw=yaw, rot=(PI / 2, 0, 0))
    if frame_it:
        pts = [f(x - r, y - 0.09, z)] + \
              [f(x + r * math.cos(PI - PI * i / 6), y - 0.09, z + sh + r * math.sin(PI * i / 6)) for i in range(7)] + \
              [f(x + r, y - 0.09, z)]
        nk.tube(pts, 0.055, trim, sides=3)
        nk.box((w + 0.25, 0.22, 0.1), f(x, y - 0.08, z - 0.1), trim, yaw=yaw)


def dome(x, y, z, r, mat="lagoon_dome", tall=1.15, finial=True, seg=20):
    prof = [(r * 1.02, 0), (r * 1.08, r * 0.25), (r * 1.0, r * 0.55 * tall), (r * 0.78, r * 0.85 * tall),
            (r * 0.45, r * 1.05 * tall), (r * 0.16, r * 1.18 * tall), (0.05, r * 1.32 * tall)]
    nk.lathe(prof, (x, y, z), mat, seg=seg)
    nk.torus(r * 1.04, 0.1 + r * 0.02, (x, y, z), "gold", seg=seg, sides=4)
    for i in range(8):
        a = i / 8 * math.tau
        nk.tube([(x + math.cos(a) * pr * 1.012, y + math.sin(a) * pr * 1.012, z + pz) for pr, pz in prof],
                0.035 + r * 0.008, "gold", sides=3)
    if finial:
        top = z + r * 1.32 * tall
        nk.cyl(0.09, r * 0.5, (x, y, top - 0.1), "gold", seg=6, r2=0.02)
        glint((x, y, top + r * 0.12), 0.14 + r * 0.04, "gold")
        glint((x, y, top + r * 0.5), 0.1, "bulb")


def turret(x, y, z, r, h, dome_r=None, windows=2, face=None):
    nk.cyl(r, h, (x, y, z), "lagoon_palace", seg=14, smooth=False)
    for zz in (0.0, h * 0.5, h - 0.25):
        nk.cyl(r * 1.14, 0.25, (x, y, z + zz), "marble", seg=14, smooth=False)
    for w in range(windows):
        for i in range(8):
            a = i / 8 * math.tau + PI / 14
            if face is not None and facing(face).dot(V((math.cos(a), math.sin(a), 0))) < -0.2:
                continue
            f = frame(x + math.cos(a) * r * 0.98, y + math.sin(a) * r * 0.98,
                      yaw_to(math.cos(a), math.sin(a)))
            wh = min(1.7, h / (windows + 0.6) * 0.6)
            arch_window(f, 0, 0, z + 0.55 + w * h / windows, min(0.6, r * 0.5), wh,
                        yaw_to(math.cos(a), math.sin(a)), frame_it=False)
    # open belvedere under the dome
    for i in range(8):
        a = i / 8 * math.tau
        nk.cyl(0.11, 1.3, (x + math.cos(a) * r * 0.86, y + math.sin(a) * r * 0.86, z + h), "lagoon_palace", seg=6)
    nk.cyl(r * 0.55, 1.2, (x, y, z + h), "window_warm", seg=10)
    nk.cyl(r * 1.06, 0.3, (x, y, z + h + 1.3), "marble", seg=14, smooth=False)
    dome(x, y, z + h + 1.6, dome_r or r * 0.98, seg=16)


def balustrade(a, b, h=1.0, spacing=0.55, mat="marble", lights=True):
    a, b = V(a), V(b)
    L = (b - a).length
    n = max(1, int(L / spacing))
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        nk.cyl(0.09, h - 0.12, p, mat, seg=5, caps=False)
        if lights and i % 5 == 0:
            nk.box((0.26, 0.26, h + 0.1), p, mat)
            glint(p + V((0, 0, h + 0.3)), 0.17)
    nk.tube([a + V((0, 0, h - 0.06)), b + V((0, 0, h - 0.06))], 0.1, mat, sides=4)


def trident(f, x, y, z, s, yaw, mat="gold"):
    def p(dx, dz):
        return f(x + dx * s, y, z + dz * s)
    nk.tube([p(0, -0.7), p(0, 0.62)], 0.055 * s, mat, sides=4)
    nk.tube([p(-0.38, 0.55), p(-0.4, 0.18), p(-0.22, 0.0), p(0, -0.04), p(0.22, 0.0), p(0.4, 0.18),
             p(0.38, 0.55)], 0.05 * s, mat, sides=4)
    for dx, dz in ((-0.38, 0.62), (0, 0.72), (0.38, 0.62)):
        glint(p(dx, dz), 0.12 * s, mat)


def trident_banner(x, y, z_top, yaw, w=1.1, h=3.0):
    f = frame(x, y, yaw)
    pts = [f(-w / 2, 0, z_top), f(w / 2, 0, z_top), f(w / 2, 0, z_top - h), f(0, 0, z_top - h + 0.45),
           f(-w / 2, 0, z_top - h)]
    nk.add(pts, [[0, 4, 3, 2, 1]], "velvet_purple")
    nk.tube([f(-w / 2 + 0.07, -0.03, z_top - 0.08), f(-w / 2 + 0.07, -0.03, z_top - h + 0.14),
             f(0, -0.03, z_top - h + 0.55), f(w / 2 - 0.07, -0.03, z_top - h + 0.14),
             f(w / 2 - 0.07, -0.03, z_top - 0.08)], 0.028, "gold", sides=3)
    nk.tube([f(-w / 2 - 0.15, 0, z_top + 0.05), f(w / 2 + 0.15, 0, z_top + 0.05)], 0.05, "gold", sides=4)
    trident(f, 0, -0.06, z_top - h * 0.45, w * 0.7, yaw)


def sign_board(text, x, y, z, yaw, w, h, sub="", style="gold", back="velvet_purple"):
    """Scalloped plaque behind a web-rendered sign (front face 0.1 m behind the text)."""
    f = frame(x, y, yaw)
    hw, hh = w / 2 + 0.28, h / 2 + 0.18
    poly = [(-hw, -hh * 0.7), (-hw * 0.7, -hh), (hw * 0.7, -hh), (hw, -hh * 0.7), (hw * 1.06, 0),
            (hw, hh * 0.7), (hw * 0.55, hh), (hw * 0.2, hh * 1.28), (-hw * 0.2, hh * 1.28),
            (-hw * 0.55, hh), (-hw, hh * 0.7), (-hw * 1.06, 0)]
    nk.extrude(poly, 0.12, f(0, 0.22, z), back, yaw=yaw, rot=(PI / 2, 0, 0))
    nk.tube([f(px, 0.07, z + pz) for px, pz in poly], 0.075, "gold", sides=5, closed=True)
    nk.sign(text, (x, y, z), yaw, w, h, style=style, sub=sub)


# LanternTown buildings (full-detail models placed by the web runtime)
with open(os.path.join(nk.GLB_DIR, "lt", "catalog.json")) as fh:
    LT = json.load(fh)


def lt(name, x, y, yaw=0.0, scale=1.0, collide=True):
    nk.building(name, (x, y, 0), yaw, scale)
    if collide:
        nk.collider_box(x, y, LT[name]["width"] * scale, LT[name]["depth"] * scale, yaw)


def stand_billboard(art, x, y, yaw, w, h, z=2.4):
    """Free-standing framed poster on two gilded posts."""
    f = frame(x, y, yaw)
    for s_ in (-1, 1):
        q = f(s_ * (w / 2 + 0.2), 0.12, 0)
        nk.cyl(0.09, z + h / 2 + 0.15, q, "iron", seg=6)
        glint(q + V((0, 0, z + h / 2 + 0.35)), 0.2, "gold")
        nk.collider_circle(q.x, q.y, 0.18)
    nk.box((w + 0.3, 0.1, h + 0.3), f(0, 0.14, z - h / 2 - 0.15), "velvet_purple", yaw=yaw)
    string_lights(f(-w / 2 - 0.2, 0, z + h / 2 + 0.3), f(w / 2 + 0.2, 0, z + h / 2 + 0.3), 0.12, 0.35)
    nk.billboard(art, (x, y, z), yaw, w, h)


# ------------------------------------------------------------------ ground & water
arc = []
a0 = math.atan2(-math.sqrt(64.35 ** 2 - 45 ** 2), 45)
a1 = math.atan2(-40, math.sqrt(64.35 ** 2 - 40 ** 2))
for i in range(7):
    a = a1 + (a0 - a1) * i / 6
    arc.append((64.35 * math.cos(a), 64.35 * math.sin(a)))
ground = [(45, -145), (165, -145), (165, -40)] + arc
nk.add([(x, y, 0.02) for x, y in ground], [list(range(len(ground)))], "cobble")

# Cliff footline, north-east to south-west, with crest heights.
CLIFF = [((162.5, -77), 7.0), ((158, -85), 13.0), ((155.5, -94), 17.0), ((154.5, -104), 16.0),
         ((152.5, -113), 17.0), ((149.5, -120.5), 17.8), ((144, -126), 17.2), ((136, -131), 15.0),
         ((126, -135.5), 12.0), ((114, -138.5), 9.0), ((102, -140), 6.0), ((92, -141), 3.5)]


def ray_cliff(t):
    """Distance factor along the ellipse ray at angle t to where it meets the cliff foot."""
    d = V((RX * math.cos(t), RY * math.sin(t)))
    o = V((CX, CY))
    best = None
    for (a, _), (b, _) in zip(CLIFF, CLIFF[1:]):
        a, e = V(a), V(b) - V(a)
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-6:
            continue
        w = a - o
        s = (w.x * e.y - w.y * e.x) / den
        u = (w.x * d.y - w.y * d.x) / den
        if s > 0 and -0.01 <= u <= 1.01:
            best = s if best is None else min(best, s)
    return best


NW = 96
outline = []
for i in range(NW):
    t = i / NW * math.tau
    k = ray_cliff(t)
    k = max(1.0, k + 0.03) if k else 1.0
    outline.append((CX + RX * math.cos(t) * k, CY + RY * math.sin(t) * k))
for mat, z, rings in (("lagoon_bed", 0.032, 1), ("water", 0.06, 7)):
    verts = [(CX, CY, z)]
    for j in range(1, rings + 1):
        s = j / rings
        verts += [(CX + (x - CX) * s, CY + (y - CY) * s, z) for x, y in outline]
    faces = [[0, 1 + i, 1 + (i + 1) % NW] for i in range(NW)]
    for j in range(rings - 1):
        a, b = 1 + j * NW, 1 + (j + 1) * NW
        faces += [[a + i, b + i, b + (i + 1) % NW, a + (i + 1) % NW] for i in range(NW)]
    nk.add(verts, faces, mat)

# Rim gaps: dock (west, y -94..-90) and show pier (north, x 111..115).
DOCK_Y0, DOCK_Y1 = -94.0, -90.0
PIER_X0, PIER_X1 = 111.0, 115.0


def t_west(y):
    return PI - math.asin((y - CY) / RY)


def t_north(x):
    return math.acos((x - CX) / RX)


# arcs of open rim, counter-clockwise
RIM_ARCS = [(t_north(PIER_X0), t_west(DOCK_Y1)),
            (t_west(DOCK_Y0), t_north(PIER_X1) + math.tau)]
for t0, t1 in RIM_ARCS:
    length = (t1 - t0) * 39
    n = max(2, int(length / 2.6))
    for i in range(n):
        ta, tb = t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n
        a, b = ell(ta, -0.05), ell(tb, -0.05)
        m, d = (a + b) / 2, b - a
        nk.collider_box(m.x, m.y, d.length + 0.25, 0.6, math.atan2(d.y, d.x))
        nk.box((d.length + 0.1, 0.7, 0.26), (m.x, m.y, 0.0), "marble", yaw=math.atan2(d.y, d.x), bevel=0.07)
        if i % 2 == 0:
            p = ell(ta, -0.75, 0.09)
            glint(p, 0.09, "neon_cyan")
    # rope posts
    m = max(2, int(length / 3.1))
    prev = None
    for i in range(m + 1):
        t = t0 + (t1 - t0) * i / m
        p = ell(t, 0.05, 0.2)
        cliffy = ray_cliff(t % math.tau)
        at_cannon = 92.6 < p.x < 97.6 and p.y > -76
        at_bridge = 132 < p.x and p.y > -80 and p.x < 137
        if (cliffy and cliffy < 1.12) or at_cannon or at_bridge:
            prev = None
            continue
        nk.cyl(0.17, 0.95, p, "wood_dark", seg=8)
        nk.cyl(0.22, 0.1, p + V((0, 0, 0.72)), "gold", seg=8)
        nk.sphere(0.17, p + V((0, 0, 1.03)), "gold", seg=8, rings=5)
        if i % 3 == 0:
            lantern(p + V((0, 0, 1.15)), 0.75)
        if prev is not None:
            rope = sagline(prev + V((0, 0, 0.82)), p + V((0, 0, 0.82)), 0.28, 5)
            nk.tube(rope, 0.045, "gold", sides=4)
            if i % 2:
                glint(rope[2] - V((0, 0, 0.1)), 0.06)
                glint(rope[3] - V((0, 0, 0.1)), 0.06)
        prev = p

# floating lantern lilies
for x, y in [(75, -108), (80, -115), (88, -121), (97, -127), (110, -128), (74, -101), (108, -101),
             (100, -105), (92, -103), (110, -112), (97, -111), (148, -96), (146, -86), (128, -79),
             (84, -82), (120, -76), (104, -92), (136, -126)]:
    nk.disc(0.5, (x, y, 0.09), "leaf", seg=9)
    flowers((x, y, 0.2), (0.18, 0.18, 0.03), 5, "blossom_pink", 0.13)
    glint((x, y, 0.34), 0.11)

# ------------------------------------------------------------------ cliffs & waterfalls
# resample the footline
samples = []
for (a, ha), (b, hb) in zip(CLIFF, CLIFF[1:]):
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    n = max(1, int(round((b - a).length / 1.35)))
    for i in range(n):
        samples.append((a.lerp(b, i / n), ha + (hb - ha) * i / n))
samples.append((V((CLIFF[-1][0][0], CLIFF[-1][0][1], 0)), CLIFF[-1][1]))
N = len(samples)
norms = []
for i in range(N):
    t = (samples[min(N - 1, i + 1)][0] - samples[max(0, i - 1)][0]).normalized()
    n = V((-t.y, t.x, 0))
    if n.dot(samples[i][0] - V((CX, CY, 0))) < 0:
        n = -n
    norms.append(n)
arclen = [0.0]
for i in range(1, N):
    arclen.append(arclen[-1] + (samples[i][0] - samples[i - 1][0]).length)


def nearest_s(x, y):
    i = min(range(N), key=lambda k: (samples[k][0].x - x) ** 2 + (samples[k][0].y - y) ** 2)
    return arclen[i]


# (arc position, half width at the foot, ledge height)
FALLS = [(nearest_s(150.5, -119), 5.8, 8.6), (nearest_s(155.8, -93), 4.0, 7.6), (nearest_s(131, -133), 2.6, 6.8)]


def at_s(s):
    s = max(0.0, min(arclen[-1] - 1e-4, s))
    i = 0
    while arclen[i + 1] < s:
        i += 1
    u = (s - arclen[i]) / max(1e-6, arclen[i + 1] - arclen[i])
    return (samples[i][0].lerp(samples[i + 1][0], u), norms[i].lerp(norms[i + 1], u).normalized(),
            samples[i][1] + (samples[i + 1][1] - samples[i][1]) * u)


def ledge_of(s, H):
    z = H * 0.52
    for fs, hw, lz in FALLS:
        k = max(0.0, 1 - max(0.0, abs(s - fs) - hw - 1) / 6)
        z = z + (lz - z) * k
    return min(z, H - 1.0)


def calm(s):
    """0 inside a fall channel (rock kept smooth and recessed), 1 elsewhere."""
    return min([min(1.0, max(0.0, (abs(s - fs) - hw) / 2.5)) for fs, hw, _ in FALLS])


def clampR(p):
    return V((min(164.6, max(46, p.x)), max(-144.6, min(-41, p.y)), p.z))


def off(z, zl):
    return 0.13 * z + (2.8 if z > zl + 0.01 else 0.0)


grid, backs = [], []
KL, KU = 6, 7
for i in range(N):
    p, H = samples[i]
    n, s = norms[i], arclen[i]
    zl = ledge_of(s, H)
    zs = [zl * k / KL for k in range(KL + 1)] + [zl + 0.06] + [zl + (H - zl) * k / KU for k in range(1, KU + 1)]
    col = []
    c = calm(s)
    for j, z in enumerate(zs):
        o = off(z, zl)
        rib = 0.9 * math.sin(s * 0.85 + (1.7 if z > zl + 0.01 else 0)) + rng.uniform(-0.75, 0.75)
        o += c * rib
        zz = z + (rng.uniform(-0.3, 0.3) * c if 0 < j and j not in (KL, KL + 1) else 0)
        col.append(clampR(p + n * o + V((0, 0, zz))))
    grid.append(col)
    backs.append(clampR(p + n * 17 + V((0, 0, H + rng.uniform(-0.3, 0.6)))))
M = len(grid[0])
for i in range(N - 1):
    for j in range(M - 1):
        mat = "lagoon_rock_dark" if (j == KL or j < 1 or (i % 6 == 3 and calm(arclen[i]) > 0.5)) else "lagoon_rock"
        a, b, c, d = grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]
        nk.add([a, b, c], [[0, 1, 2]], mat)
        nk.add([a, c, d], [[0, 1, 2]], mat)
    nk.quad(grid[i][-1], grid[i + 1][-1], backs[i + 1], backs[i], "lagoon_rock_dark")
    nk.quad(backs[i], backs[i + 1], V((backs[i + 1].x, backs[i + 1].y, 0)), V((backs[i].x, backs[i].y, 0)),
            "lagoon_rock_dark")
for i in (0, N - 1):
    poly = grid[i] + [backs[i], V((backs[i].x, backs[i].y, 0))]
    nk.add(poly, [list(range(len(poly)))], "lagoon_rock")

# colliders along the foot (also keeps walkers out of the rock mass)
for i in range(0, N - 1, 4):
    a, b = samples[i][0], samples[min(N - 1, i + 4)][0]
    m, d = (a + b) / 2 + norms[i] * 2.2, b - a
    nk.collider_box(m.x, m.y, d.length + 0.8, 5.5, math.atan2(d.y, d.x))
nk.collider_box(159, -137, 14, 16)

# craggy buttresses standing proud of the face
s = 1.2
while s < arclen[-1]:
    p, n, H = at_s(s)
    zl = ledge_of(s, H)
    if calm(s) > 0.8:
        for z0, z1, o in ((0.0, zl, off(zl * 0.4, zl)), (zl, H, off(zl, zl) + 2.9)):
            if rng.random() < 0.75 and z1 - z0 > 2:
                h = (z1 - z0) * rng.uniform(0.28, 0.46)
                q = clampR(p + n * (o + 0.1) + V((0, 0, z0 + h * rng.uniform(0.8, 1.2))))
                blob(q, rng.uniform(0.8, 1.3), "lagoon_rock" if rng.random() < 0.7 else "lagoon_rock_dark",
                     (1, 1, h / 1.0), 0.3)
    s += 2.3

# boulders, shrubs, hanging flowers
s = 0.6
while s < arclen[-1]:
    p, n, H = at_s(s)
    zl = ledge_of(s, H)
    c = calm(s)
    if c > 0.6:
        r = rng.uniform(0.8, 1.9)
        blob(clampR(p - n * 0.1 + V((0, 0, r * 0.25))), r, "lagoon_rock", (1, 1, rng.uniform(0.7, 1.5)))
        if rng.random() < 0.65:
            q = clampR(p + n * (off(zl, zl) + 1.0) + V((0, 0, zl + 0.2)))
            blob(q, rng.uniform(0.6, 1.2), "leaf", (1, 1, 0.8), 0.35)
            if rng.random() < 0.55:
                flowers(q + V((0, 0, 0.5)) - n * 0.4, (0.9, 0.9, 0.45), 14,
                        rng.choice(["lagoon_bougain", "wisteria", "blossom_pink"]), 0.16)
        if rng.random() < 0.4:
            vine(p + n * (off(zl, zl) - 0.8) + V((0, 0, zl)), rng.uniform(2, 4.5),
                 rng.choice(["lagoon_bougain", "wisteria"]), 0.45, 24)
    if c > 0.3:
        blob(clampR(p + n * (off(H, zl) + 0.5) + V((0, 0, H))), rng.uniform(0.7, 1.5), "leaf", (1, 1, 0.75), 0.35)
        if rng.random() < 0.7:
            glint(p + n * (off(zl, zl) - 1.0) + V((0, 0, zl + 0.35)), 0.2)
    s += 1.9


def sheet(fs, hw_top, hw_bot, z_top, z_bot, zl, lip, cols=12, rows=10, extra=0.0, mat="waterfall"):
    g = []
    for j in range(rows + 1):
        t = j / rows  # 0 top .. 1 bottom
        z = z_top + (z_bot - z_top) * t
        hw = hw_top + (hw_bot - hw_top) * t
        row = []
        for i in range(cols + 1):
            u = i / cols * 2 - 1
            p, n, _ = at_s(fs + u * hw)
            base = off(z_top - 0.05, zl)
            o = base - 0.45 - lip * math.sqrt(t) - extra + 0.18 * math.sin(i * 2.3 + j * 0.4)
            o = min(o, off(max(z, 0), zl) - 0.35 - extra)
            row.append(p + n * o + V((0, 0, z)))
        g.append(row)
    for j in range(rows):
        for i in range(cols):
            nk.add([g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1]], [[0, 1, 2, 3]], mat, smooth=True)
    return g


for k, (fs, hw, zl) in enumerate(FALLS):
    p, n, H = at_s(fs)
    zl = ledge_of(fs, H)
    top = H + 0.1
    sheet(fs, hw * 0.55, hw * 0.68, top, zl + 0.1, zl, 1.1, cols=12 if k < 2 else 6)
    sheet(fs, hw * 0.8, hw * 1.05, zl + 0.25, 0.05, zl, 1.7, cols=16 if k < 2 else 7)
    for _ in range(30 if k == 0 else (22 if k == 1 else 8)):  # white streaks
        u = rng.uniform(-0.75, 0.75) * hw
        upper = rng.random() < 0.45
        a = (top - rng.uniform(0, 2), zl + 0.1, 1.1) if upper else (zl - rng.uniform(0, 3), 0.05, 1.7)
        sheet(fs + u * (0.65 if upper else 1.0), 0.07, 0.2, a[0], a[1], zl, a[2], cols=1, rows=7,
              extra=0.12, mat="lagoon_foam")
    # pool on the ledge
    for i in range(8):
        a0_, a1_ = fs - hw * 0.8 + i * hw * 0.2, fs - hw * 0.8 + (i + 1) * hw * 0.2
        pa, na, _ = at_s(a0_)
        pb, nb, _ = at_s(a1_)
        nk.quad(pa + na * (off(zl, zl) - 0.3) + V((0, 0, zl + 0.2)), pb + nb * (off(zl, zl) - 0.3) + V((0, 0, zl + 0.2)),
                pb + nb * (off(zl, zl) + 3.0) + V((0, 0, zl + 0.2)), pa + na * (off(zl, zl) + 3.0) + V((0, 0, zl + 0.2)),
                "water")
    # foam at the foot and on the ledge
    for _ in range(40 if k == 0 else (30 if k == 1 else 10)):
        q, m, _h = at_s(fs + rng.uniform(-1.1, 1.1) * hw)
        r = rng.uniform(0.25, 0.8) if k < 2 else rng.uniform(0.2, 0.45)
        blob(q - m * rng.uniform(1.2, 2.9) + V((0, 0, 0.1)), r, "lagoon_foam", (1.2, 1.2, 0.45), 0.3, 6, 4)
    for _ in range(10 if k == 0 else 3):
        q, m, _h = at_s(fs + rng.uniform(-0.7, 0.7) * hw)
        blob(q + m * (off(zl, zl) - 0.2) + V((0, 0, zl + 0.25)), rng.uniform(0.25, 0.55), "lagoon_foam",
             (1.2, 1.2, 0.5), 0.3, 6, 4)
    for side in (-1, 1):
        q, m, _h = at_s(fs + side * (hw + 1.2))
        blob(q + V((0, 0, 1.0)), 2.1 if k == 0 else 1.2, "lagoon_rock", (1, 1, 1.4))
        blob(q + m * (off(zl, zl) - 0.4) + V((0, 0, zl + 0.6)), 1.6 if k == 0 else 0.9, "lagoon_rock_dark", (1, 1, 1.2))
        q2, m2, H2 = at_s(fs + side * (hw * 0.68 + 1.0))
        blob(q2 + m2 * (off(H2, zl) - 0.2) + V((0, 0, H2)), 1.3 if k == 0 else 0.8, "lagoon_rock", (1, 1, 1.1))
    nk.emitter("mist", p - n * 2.2 + V((0, 0, 0.5)), radius=hw)
    if k == 1:
        nk.emitter("mist", p + n * 2.0 + V((0, 0, zl + 0.6)), radius=2.5)
        nk.light(p - n * 5 + V((0, 0, 5)), "#6fd8ff", 1.4, 22)
    if k == 0:
        nk.emitter("mist", p - n * 2.6 + V((2, -2, 0.4)), radius=3)
        nk.emitter("mist", p - n * 2.6 + V((-2, 2, 0.4)), radius=3)
        nk.emitter("mist", p + n * 2.0 + V((0, 0, zl + 0.6)), radius=3)
        nk.light(p - n * 5 + V((0, 0, 4)), "#6fd8ff", 1.6, 24)
        nk.light(p - n * 2 + V((0, 0, 13)), "#9fc8ff", 1.0, 18)

# ------------------------------------------------------------------ palace on the cliff
PX, PY, PZ = 152.8, -132.8, 18.0
PYAW = yaw_to(-1, 1)
pf = frame(PX, PY, PYAW)
nk.box((22, 9, 5.0), pf(0, 0, PZ - 5.0), "lagoon_palace", yaw=PYAW)
nk.box((22.6, 9.6, 0.4), pf(0, 0, PZ - 0.4), "marble", yaw=PYAW)
for i in range(9):  # buttressed plinth arches
    x = -9.6 + i * 2.4
    arch_window(pf, x, -4.52, PZ - 3.9, 1.2, 2.6, PYAW, frame_it=True)
    nk.box((0.45, 0.5, 4.6), pf(x + 1.2, -4.6, PZ - 5.0), "marble", yaw=PYAW)
balustrade(pf(-11, -4.6, PZ), pf(11, -4.6, PZ))
# main wing: two tiers
nk.box((17, 5.4, 6.2), pf(0, 0.8, PZ), "lagoon_palace", yaw=PYAW)
nk.box((17.5, 5.9, 0.4), pf(0, 0.8, PZ + 6.2), "marble", yaw=PYAW)
for i in range(11):  # colonnade
    x = -8.25 + i * 1.65
    nk.cyl(0.18, 2.55, pf(x, -2.45, PZ), "marble", seg=6)
    if i < 10:
        nk.arch(1.3, 2.4, 0.18, 0.3, pf(x + 0.825, -2.45, PZ), "marble", yaw=PYAW, seg=8, pillars=False)
        arch_window(pf, x + 0.825, -1.92, PZ + 0.1, 0.9, 2.4, PYAW, frame_it=False)
        arch_window(pf, x + 0.825, -1.92, PZ + 3.7, 0.8, 1.9, PYAW)
nk.box((17.2, 1.2, 0.25), pf(0, -2.35, PZ + 3.15), "marble", yaw=PYAW)
balustrade(pf(-8.5, -2.85, PZ + 3.4), pf(8.5, -2.85, PZ + 3.4), 0.65, 0.5, lights=False)
balustrade(pf(-8.7, -2.1, PZ + 6.6), pf(8.7, -2.1, PZ + 6.6), 0.8, 0.55)
nk.box((11, 4.2, 4.2), pf(0, 1.2, PZ + 6.6), "lagoon_palace", yaw=PYAW)
nk.box((11.4, 4.6, 0.35), pf(0, 1.2, PZ + 10.8), "marble", yaw=PYAW)
for i in range(7):
    arch_window(pf, -4.2 + i * 1.4, -0.92, PZ + 7.2, 0.8, 2.5, PYAW)
# pediment
nk.extrude([(-2.6, 0), (2.6, 0), (0, 1.6)], 0.5, pf(0, -0.75, PZ + 11.15), "lagoon_palace", yaw=PYAW,
           rot=(PI / 2, 0, 0))
trident(pf, 0, -1.35, PZ + 11.8, 0.9, PYAW)
# central rotunda and great dome
c = pf(0, 1.6, 0)
nk.cyl(3.5, 3.2, (c.x, c.y, PZ + 11.0), "lagoon_palace", seg=18, smooth=False)
nk.cyl(3.85, 0.35, (c.x, c.y, PZ + 14.2), "marble", seg=18, smooth=False)
for i in range(12):
    a = i / 12 * math.tau
    d = V((math.cos(a), math.sin(a), 0))
    fr = frame(c.x + d.x * 3.5, c.y + d.y * 3.5, yaw_to(d.x, d.y))
    arch_window(fr, 0, 0, PZ + 11.6, 0.9, 2.1, yaw_to(d.x, d.y), frame_it=False)
    nk.cyl(0.14, 3.2, (c.x + math.cos(a + 0.26) * 3.65, c.y + math.sin(a + 0.26) * 3.65, PZ + 11.0), "marble", seg=6)
dome(c.x, c.y, PZ + 14.55, 3.4, tall=1.2, seg=24)
for x, h, r, y in ((-9.4, 9.0, 1.75, -0.6), (9.4, 9.0, 1.75, -0.6), (-6.2, 12.4, 1.15, 2.6), (6.2, 12.4, 1.15, 2.6)):
    q = pf(x, y, 0)
    turret(q.x, q.y, PZ, r, h, windows=3, face=PYAW)
nk.light(pf(0, -9, PZ + 6), "#ffc9a0", 1.8, 30)

# upper gallery: a lit colonnade and domed pavilion along the east crest
GY = -PI / 2
gf = frame(163.0, -109.5, GY)
nk.box((13, 3.0, 6.4), gf(0, 0, 13.5), "lagoon_palace", yaw=GY)
nk.box((13.4, 3.4, 0.35), gf(0, 0, 19.9), "marble", yaw=GY)
nk.box((13.3, 3.3, 0.25), gf(0, 0, 16.6), "marble", yaw=GY)
for i in range(9):
    x = -5.6 + i * 1.4
    arch_window(gf, x, -1.52, 17.1, 0.85, 2.4, GY)
    nk.cyl(0.13, 3.0, gf(x + 0.7, -1.65, 16.85), "marble", seg=6)
balustrade(gf(-6.6, -1.7, 20.25), gf(6.6, -1.7, 20.25), 0.8, 0.55)
nk.cyl(1.9, 2.4, (163.0, -109.5, 20.25), "lagoon_palace", seg=14, smooth=False)
for i in range(10):
    a = i / 10 * math.tau
    fr = frame(163.0 + math.cos(a) * 1.9, -109.5 + math.sin(a) * 1.9, yaw_to(math.cos(a), math.sin(a)))
    arch_window(fr, 0, 0, 20.5, 0.65, 1.7, yaw_to(math.cos(a), math.sin(a)), frame_it=False)
nk.cyl(2.1, 0.3, (163.0, -109.5, 22.65), "marble", seg=14, smooth=False)
dome(163.0, -109.5, 22.95, 1.8, seg=16)

# garden terraces: towers, walls, cypress, lamps along the crest
for x, y, h in ((162.2, -101.5, 8.0), (161.8, -85.5, 6.0), (122, -140.5, 6.0)):
    _, _, H = at_s(nearest_s(x - 3, y))
    turret(x, y, H - 1.5, 1.9, h, windows=2, face=yaw_to(-1, 1))
for fs in range(2, int(arclen[-1]), 5):
    p, n, H = at_s(fs)
    q = clampR(p + n * (off(H, ledge_of(fs, H)) + 3.6 + rng.uniform(-0.6, 1.6)))
    if calm(fs) > 0.3 and (q - V((PX, PY, 0))).to_2d().length > 12:
        nk.prop("tree_pine", (q.x, q.y, H - 0.3), rng.uniform(0, 6), scale=rng.uniform(0.7, 1.15))
for i in range(N - 1):
    a, b = grid[i][-1], grid[i + 1][-1]
    if calm(arclen[i]) >= 1 and calm(arclen[i + 1]) >= 1 and (a - V((PX, PY, a.z))).length > 11:
        h = samples[i][1] + 0.05
        h2 = samples[i + 1][1] + 0.05
        qa, qb = V((a.x, a.y, h)), V((b.x, b.y, h2))
        nk.tube([qa + V((0, 0, 0.9)), qb + V((0, 0, 0.9))], 0.12, "marble", sides=4)
        nk.cyl(0.1, 1.1, qa - V((0, 0, 0.2)), "marble", seg=5)
        if i % 3 == 0:
            glint(qa + V((0, 0, 1.25)), 0.22)
for fs, zz in ((6, None), (46, None), (58, None)):
    p, n, H = at_s(fs)
    q = clampR(p + n * (off(H, 0) + 1.5))
    palm(q.x, q.y, 4.5, collide=False, z=H - 0.4, lights=False)
# lit grotto windows carved low in the cliff
for fs in (7.5, 28.0, 66.0, 73.0):
    p, n, H = at_s(fs)
    yw = yaw_to(-n.x, -n.y)
    q = p - n * 0.9
    fr = frame(q.x, q.y, yw)
    for dx in (-1.1, 0, 1.1):
        arch_window(fr, dx, 0, 0.5, 0.75, 1.7 if dx else 2.2, yw)
    nk.box((4.0, 1.6, 0.5), fr(0, 0.6, 0), "marble", yaw=yw)
    nk.box((3.8, 1.4, 0.3), fr(0, 0.6, 2.9), "marble", yaw=yw)

# ------------------------------------------------------------------ arched bridge across the north-east cove
A, B = V((134.0, -70.5, 0)), V((159.6, -83.6, 0))
BD = (B - A).normalized()
BL = (B - A).length
BYAW = math.atan2(BD.y, BD.x)
BN = V((-BD.y, BD.x, 0))
if BN.dot(V((CX, CY, 0)) - A) < 0:
    BN = -BN
SPANS = 4
sp = BL / SPANS
DECK = 5.9
for i in range(SPANS + 1):
    p = A + BD * sp * i
    nk.box((1.5, 3.4, DECK), p, "lagoon_palace", yaw=BYAW)
    nk.box((1.9, 3.8, 0.4), p, "marble", yaw=BYAW)
    nk.box((1.8, 3.7, 0.25), p + V((0, 0, 2.1)), "marble", yaw=BYAW)
    for s_ in (-1, 1):
        q = p + BN * s_ * 1.7
        glint(q + V((0, 0, 3.2)), 0.2)
        nk.cyl(0.08, 2.0, q + V((0, 0, DECK + 0.4)), "iron", seg=5)
        glint(q + V((0, 0, DECK + 2.6)), 0.26)
for i in range(SPANS):
    m = A + BD * sp * (i + 0.5)
    R = (sp - 1.5) / 2
    spring = DECK - 0.55 - R
    nk.arch(2 * R - 0.7, spring, 0.35, 3.0, m, "marble", yaw=BYAW, seg=14, pillars=False)
    seg = 14
    for s_ in (-1, 1):
        for k in range(seg):
            a0_, a1_ = PI * k / seg, PI * (k + 1) / seg
            q0 = m + BD * (R * math.cos(a0_)) + BN * s_ * 1.45
            q1 = m + BD * (R * math.cos(a1_)) + BN * s_ * 1.45
            nk.quad(q0 + V((0, 0, spring + R * math.sin(a0_))), q1 + V((0, 0, spring + R * math.sin(a1_))),
                    q1 + V((0, 0, DECK)), q0 + V((0, 0, DECK)), "lagoon_palace")
        glints([m + BD * (R * 0.99 * math.cos(PI * k / 14)) + BN * s_ * 1.58 +
                V((0, 0, spring + R * 0.99 * math.sin(PI * k / 14))) for k in range(15)], 0.55, 0.07)
    glint(m + V((0, 0, DECK - 1.2)), 0.3)
nk.box((BL + 1.6, 3.6, 0.4), (A + B) / 2 + V((0, 0, DECK)), "marble", yaw=BYAW, bevel=0.08)
for s_ in (-1, 1):
    balustrade(A + BN * s_ * 1.65 + V((0, 0, DECK + 0.4)), B + BN * s_ * 1.65 + V((0, 0, DECK + 0.4)), 0.95, 0.6)
turret(133.0, -69.0, 0, 2.1, 7.4, windows=2)
nk.collider_circle(133.0, -69.0, 2.45)
for i in range(1, SPANS + 1):
    q = A + BD * sp * i
    nk.collider_box(q.x, q.y, 1.9, 3.8, BYAW)
nk.light((147, -82, 4), "#ffc477", 1.0, 16)

# ------------------------------------------------------------------ the Crimson ship (anchored)
SC = V((126.0, -102.0, 0))
SA = V((0.51, 0.86, 0)).normalized()  # bow
SN = V((-SA.y, SA.x, 0))              # port, toward the restaurant


def S(u, v, z):
    return SC + SA * u + SN * v + V((0, 0, z))


def beam(u):
    if u > 2:
        return max(0.18, 3.9 * (1 - ((u - 2) / 9.2) ** 2.2))
    return 3.9 * (1 - 0.3 * (max(0.0, -u - 4) / 7) ** 2)


def sheer(u):
    return 3.1 + 1.5 * max(0.0, -u / 11) ** 2 + 1.7 * max(0.0, u / 11) ** 2


def section(u):
    b, h = beam(u), sheer(u)
    return [(0, -0.1), (b * 0.7, 0.12), (b * 0.97, 0.95), (b * 1.04, 1.9), (b * 0.94, h)]


def hull_v(u, z):
    pr = section(u)
    for (v0, z0), (v1, z1) in zip(pr, pr[1:]):
        if z0 <= z <= z1:
            return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return pr[-1][0]


US = [-11 + i for i in range(23)]
for ua, ub in zip(US, US[1:]):
    pa, pb = section(ua), section(ub)
    for j in range(len(pa) - 1):
        for s_ in (1, -1):
            nk.quad(S(ua, s_ * pa[j][0], pa[j][1]), S(ub, s_ * pb[j][0], pb[j][1]),
                    S(ub, s_ * pb[j + 1][0], pb[j + 1][1]), S(ua, s_ * pa[j + 1][0], pa[j + 1][1]),
                    "wood_dark" if j != 2 else "wood")
    nk.quad(S(ua, -hull_v(ua, sheer(ua) - 0.55), sheer(ua) - 0.55), S(ub, -hull_v(ub, sheer(ub) - 0.55), sheer(ub) - 0.55),
            S(ub, hull_v(ub, sheer(ub) - 0.55), sheer(ub) - 0.55), S(ua, hull_v(ua, sheer(ua) - 0.55), sheer(ua) - 0.55),
            "wood")
end = [S(-11, s_ * v, z) for s_, pr in ((1, section(-11)), (-1, section(-11)[::-1])) for v, z in pr]
nk.add(end, [list(range(len(end)))], "wood_dark")
for s_ in (1, -1):
    nk.tube([S(u, s_ * (hull_v(u, 0.95) + 0.05), 0.95) for u in US], 0.09, "gold", sides=4)
    nk.tube([S(u, s_ * (hull_v(u, 1.9) + 0.05), 1.9) for u in US], 0.13, "gold", sides=4)
    nk.tube([S(u, s_ * (section(u)[-1][0] + 0.04), sheer(u)) for u in US], 0.14, "gold", sides=4)
    for ua, ub in zip(US, US[1:]):  # crimson wale
        nk.quad(S(ua, s_ * (hull_v(ua, sheer(ua) - 0.7) + 0.05), sheer(ua) - 0.7),
                S(ub, s_ * (hull_v(ub, sheer(ub) - 0.7) + 0.05), sheer(ub) - 0.7),
                S(ub, s_ * (hull_v(ub, sheer(ub) - 0.12) + 0.05), sheer(ub) - 0.12),
                S(ua, s_ * (hull_v(ua, sheer(ua) - 0.12) + 0.05), sheer(ua) - 0.12), "velvet_red")
    # portholes
    for k, u in enumerate([-9.2 + 1.45 * i for i in range(13)]):
        for z, r in ((1.35, 0.27), (2.42, 0.2)):
            if z > 2 and k % 2:
                continue
            v = hull_v(u, z)
            db = (hull_v(u + 0.3, z) - hull_v(u - 0.3, z)) / 0.6
            nrm = (SN * s_ - SA * db).normalized()
            q = S(u, s_ * v, z) + nrm * 0.07
            yw = yaw_to(nrm.x, nrm.y)
            nk.cyl(r, 0.08, q - nrm * 0.04, "window_warm", seg=8, yaw=yw, rot=(PI / 2, 0, 0))
            nk.torus(r + 0.05, 0.055, q + nrm * 0.05, "gold", seg=8, sides=3, yaw=yw, rot=(PI / 2, 0, 0))
    # rail, rail lamps
    for u in US:
        nk.cyl(0.07, 0.75, S(u, s_ * section(u)[-1][0], sheer(u)), "wood", seg=5)
    nk.tube([S(u, s_ * section(u)[-1][0], sheer(u) + 0.75) for u in US], 0.08, "wood", sides=4)
    glints([S(u, s_ * (section(u)[-1][0] + 0.12), sheer(u) + 0.22) for u in US], 0.75, 0.11)

# stern castle (two stepped decks) and forecastle
for u0, u1, z0, z1, kw in ((-11.1, -5.5, 0.0, 1.9, 0.92), (-11.2, -8.2, 1.9, 3.6, 0.84)):
    us = [u0 + (u1 - u0) * i / 4 for i in range(5)]
    for ua, ub in zip(us, us[1:]):
        for s_ in (1, -1):
            nk.quad(S(ua, s_ * beam(ua) * kw, sheer(ua) + z0), S(ub, s_ * beam(ub) * kw, sheer(ub) + z0),
                    S(ub, s_ * beam(ub) * kw, sheer(ub) + z1), S(ua, s_ * beam(ua) * kw, sheer(ua) + z1), "wood_dark")
        nk.quad(S(ua, -beam(ua) * kw, sheer(ua) + z1), S(ub, -beam(ub) * kw, sheer(ub) + z1),
                S(ub, beam(ub) * kw, sheer(ub) + z1), S(ua, beam(ua) * kw, sheer(ua) + z1), "wood")
    for u in (u0, u1):
        nk.quad(S(u, -beam(u) * kw, sheer(u) + z0), S(u, beam(u) * kw, sheer(u) + z0),
                S(u, beam(u) * kw, sheer(u) + z1), S(u, -beam(u) * kw, sheer(u) + z1), "wood_dark")
    for s_ in (1, -1):
        nk.tube([S(u, s_ * (beam(u) * kw + 0.04), sheer(u) + z1) for u in us], 0.13, "gold", sides=4)
        nk.tube([S(u, s_ * beam(u) * kw, sheer(u) + z1 + 0.8) for u in us], 0.08, "gold", sides=4)
        for u in us:
            nk.cyl(0.07, 0.8, S(u, s_ * beam(u) * kw, sheer(u) + z1), "wood", seg=5)
        glints([S(u, s_ * (beam(u) * kw + 0.1), sheer(u) + z1 - 0.25) for u in us], 0.7, 0.1)
        nrm = SN * s_
        yw = yaw_to(nrm.x, nrm.y)
        u = u0 + 0.9
        while u < u1 - 0.4:
            fr = frame(*(S(u, s_ * beam(u) * kw, 0) + nrm * 0.02).to_2d(), yw)
            arch_window(fr, 0, 0, sheer(u) + z0 + 0.4, 0.6, 1.1, yw)
            u += 1.2
    yw = yaw_to(-SA.x, -SA.y)  # stern gallery
    fr = frame(*S(u0 - 0.03, 0, 0).to_2d(), yw)
    for i in range(-2, 3):
        arch_window(fr, i * 0.95, 0, sheer(u0) + z0 + 0.35, 0.65, 1.2, yw)
for s_ in (-1, 0, 1):
    q = S(-11.5, s_ * 2.0, sheer(-11) + 4.0)
    lantern(q, 1.5)
fr = frame(*S(-11.06, 0, 0).to_2d(), yaw_to(-SA.x, -SA.y))
for i in range(-2, 3):
    arch_window(fr, i * 1.0, 0, 2.3, 0.6, 1.1, yaw_to(-SA.x, -SA.y))
# figurehead & bowsprit
bow = S(10.9, 0, sheer(11))
tip = S(16.5, 0, sheer(11) + 2.6)
nk.tube([S(9.5, 0, sheer(9.5)), tip], 0.17, "wood", sides=6)
nk.tube([S(11, 0, 2.6), S(11.9, 0, 3.4), S(12.2, 0, 4.2)], 0.22, "gold", sides=6)
glint(S(12.3, 0, 4.55), 0.36, "gold")

# masts, braced yards, sails
phi = math.radians(52)
YD = (SN * math.cos(phi) + SA * math.sin(phi)).normalized()
BELLY = V((-YD.y, YD.x, 0))
if BELLY.dot(SA) < 0:
    BELLY = -BELLY


def sail(c, z_top, z_bot, w_top, w_bot, belly=1.1):
    cols, rows = 8, 6
    g = []
    for j in range(rows + 1):
        t = j / rows
        z = z_top + (z_bot - z_top) * t
        w = w_top + (w_bot - w_top) * t
        row = []
        for i in range(cols + 1):
            u = i / cols * 2 - 1
            bulge = belly * (1 - u * u * 0.7) * math.sin(PI * (0.12 + 0.76 * t))
            lift = 0.35 * (1 - u * u) if j == rows else 0
            row.append(c + YD * (u * w / 2) + BELLY * bulge + V((0, 0, z + lift)))
        g.append(row)
    for j in range(rows):
        for i in range(cols):
            nk.add([g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1]], [[0, 1, 2, 3]], "lagoon_sail", smooth=True)
    for j in (0, 2, 4, rows):
        nk.tube([q + BELLY * 0.04 for q in g[j]], 0.035, "wood", sides=3)
    for i in (0, cols):
        nk.tube([g[j][i] for j in range(rows + 1)], 0.03, "wood", sides=3)


for u, top in ((-5.2, 17.0), (0.6, 21.0), (6.4, 17.8)):
    base = S(u, 0, 2.4)
    nk.cyl(0.32, top - 2.4, base, "wood", seg=8, r2=0.12)
    c = S(u, 0, 0)
    lo_top, lo_bot = top * 0.62, sheer(u) + 3.2 + (1.4 if u < -3 else 0)
    hi_top, hi_bot = top * 0.9, top * 0.70
    wlo, whi = top * 0.39, top * 0.28
    for z, w in ((lo_top + 0.15, wlo), (hi_top + 0.15, whi)):
        nk.tube([c - YD * (w / 2 + 0.25) + BELLY * 0.1 + V((0, 0, z)), c + BELLY * 0.32 + V((0, 0, z)),
                 c + YD * (w / 2 + 0.25) + BELLY * 0.1 + V((0, 0, z))], 0.12, "wood", sides=5)
        for s_ in (-1, 1):
            glint(c + YD * s_ * (w / 2 + 0.3) + V((0, 0, z - 0.25)), 0.16)
    sail(c + BELLY * 0.25, lo_top, lo_bot, wlo, wlo * 1.12, 1.5)
    sail(c + BELLY * 0.25, hi_top, hi_bot, whi, whi * 1.18, 1.0)
    # crow's nest
    nk.cyl(0.7, 0.55, S(u, 0, top * 0.655), "wood_dark", seg=8, r2=0.85, caps=False)
    nk.torus(0.85, 0.06, S(u, 0, top * 0.655 + 0.55), "gold", seg=10, sides=3)
    # shrouds
    for s_ in (1, -1):
        for du in (-1.6, -0.6, 0.6):
            nk.tube([S(u, 0, top * 0.66), S(u + du, s_ * section(u + du)[-1][0], sheer(u + du) + 0.7)], 0.025, "iron", sides=3)
    pen = S(u, 0, top)
    nk.add([pen, pen + V((0, 0, 0.75)), pen - SA * 2.4 + V((0, 0, 0.2))], [[0, 1, 2]], "velvet_red")
    glint(pen + V((0, 0, 0.95)), 0.16)
# emblem on the main sail
fr = frame(*(S(0.6, 0, 0) + BELLY * 1.85).to_2d(), yaw_to(BELLY.x, BELLY.y))
trident(fr, 0, -0.12, 9.6, 2.0, yaw_to(BELLY.x, BELLY.y), "velvet_pink")
# stays with lights, jib, spanker
stay = [S(-11, 0, sheer(-11) + 3.8), S(-5.2, 0, 17.0), S(0.6, 0, 21.0), S(6.4, 0, 17.8), tip]
nk.tube(stay, 0.025, "iron", sides=3)
glints(stay, 0.95, 0.075)
nk.add([S(7.0, 0.05, 16.0), tip + V((0, 0.0, 0.1)), S(8.6, 0.5, 7.2)], [[0, 1, 2]], "lagoon_sail")
nk.add([S(6.9, 0.05, 12.5), S(12.8, 0.1, sheer(11) + 1.2), S(7.9, 0.45, 6.0)], [[0, 1, 2]], "lagoon_sail")
nk.add([S(-5.4, 0, 12.0), S(-10.6, 0.1, 10.2), S(-9.8, 0.4, 7.4), S(-5.4, 0.1, 6.6)], [[0, 1, 2, 3]], "lagoon_sail")
# the black flag
fp = S(0.6, 0, 21.2)
fa = -SA
nk.cyl(0.07, 2.0, fp - V((0, 0, 0.4)), "wood", seg=5)
nk.add([fp + V((0, 0, 1.55)), fp + fa * 2.6 + V((0, 0, 1.35)), fp + fa * 2.5 + V((0, 0, 0.0)), fp + V((0, 0, 0.15))],
       [[0, 1, 2, 3]], "black")
for s_ in (1, -1):
    q = fp + fa * 1.25 + SN * s_ * 0.06 + V((0, 0, 0.9))
    nk.sphere(0.3, q, "candy_white", seg=8, rings=6)
    for k in (-1, 1):
        nk.tube([q - fa * 0.55 + V((0, 0, -0.25 - 0.22 * k - 0.1)), q + fa * 0.55 + V((0, 0, -0.35 + 0.22 * k))],
                0.06, "candy_white", sides=4)
# anchor chain
nk.tube([S(9.6, 2.3, 3.6), S(10.8, 3.4, 1.4), S(11.6, 4.0, -0.2)], 0.07, "iron", sides=4)
nk.light(S(-2, 7, 3.5), "#ffb45a", 1.8, 22)

# ------------------------------------------------------------------ The Siren's Kiss
KY = yaw_to(0.68, -0.73)
KX_, KY_ = 64.5, -65.0
k = frame(KX_, KY_, KY)
lt("cafe_gallery_default", KX_, KY_, KY)
# waterfront order counter on the terrace, beside the door
CKX = 3.4
nk.box((2.6, 0.8, 1.05), k(CKX, -6.5, 0), "wood", yaw=KY, bevel=0.06)
nk.box((2.9, 1.0, 0.12), k(CKX, -6.55, 1.05), "marble", yaw=KY, bevel=0.04)
for i in range(-2, 3):
    nk.box((0.34, 0.06, 0.65), k(CKX + i * 0.5, -6.93, 0.2), "velvet_purple", yaw=KY)
    glint(k(CKX + i * 0.5, -6.97, 0.9), 0.05)
lantern(k(CKX - 1.05, -6.55, 1.17), 0.7)
lantern(k(CKX + 1.05, -6.55, 1.17), 0.7)
for i in range(6):
    nk.cyl(0.08, 0.32, k(CKX - 0.55 + i * 0.22, -6.4, 1.17), ["neon_cyan", "velvet_pink", "gold"][i % 3], seg=6, r2=0.03)
c1 = k(CKX, -6.55, 0)
nk.collider_box(c1.x, c1.y, 2.9, 1.0, KY)
nk.mark("STALL", "sirens_kiss", k(CKX, -7.8, 0), KY, name="The Siren's Kiss")
# marble pilasters with arches framing the gallery, in the lagoon's own stone
for x in (-6.45, 6.45):
    q = k(x, -5.75, 0)
    nk.cyl(0.36, 0.4, q, "marble", seg=10)
    nk.cyl(0.25, 4.9, q + V((0, 0, 0.4)), "marble", seg=10, r2=0.2)
    nk.box((0.65, 0.65, 0.25), q + V((0, 0, 5.3)), "gold", yaw=KY, bevel=0.05)
    nk.sphere(0.3, q + V((0, 0, 5.85)), "gold", seg=10, rings=6)
    nk.collider_circle(q.x, q.y, 0.36)
    lantern(k(x, -6.25, 2.7), 1.2)
    nk.box((0.35, 0.55, 0.1), k(x, -6.1, 2.6), "gold", yaw=KY)
string_lights(k(-6.45, -5.8, 5.55), k(-1.8, -5.8, 5.7), 0.6, 0.42)
string_lights(k(1.8, -5.8, 5.7), k(6.45, -5.8, 5.55), 0.6, 0.42)
for x in (-5.6, -3.6, 3.6, 5.6):  # window boxes along the gallery rail
    flowers(k(x, -5.75, 4.55), (0.6, 0.2, 0.18), 22, rng.choice(["lagoon_bougain", "blossom_pink"]), 0.13)
    vine(k(x + rng.uniform(-0.4, 0.4), -5.9, 4.45), rng.uniform(0.5, 1.1), n=10)

# the great sign
sign_board("Siren's Lagoon", *k(0, -6.05, 0).to_2d(), 6.4, KY, 5.4, 1.5, sub="Come aboard? The tide can wait.")
trident(k, 0, -6.0, 8.4, 1.1, KY)
for s_ in (-1, 1):  # gilded sea-serpent curls either side
    pts = []
    for i in range(22):
        t = i / 21
        a = t * 3.9
        r = 0.95 * (1 - t * 0.72)
        pts.append(k(s_ * (3.25 + r * math.cos(a - 1.2) * 0.8), -6.08, 6.25 + r * math.sin(a - 1.2)))
    nk.tube(pts, 0.12, "gold", sides=5)
    glint(pts[0], 0.22, "gold")
sign_board("The Siren's Kiss", *k(0, -5.95, 0).to_2d(), 3.5, KY, 3.4, 0.62, sub="The waterfront restaurant winks")
# bougainvillea spilling over the corners
for x, n in ((-6.4, 6), (6.4, 6)):
    for i in range(n):
        vine(k(x + rng.uniform(-0.5, 0.5), -5.9 + rng.uniform(-0.2, 0.1), 5.0 + rng.uniform(-0.3, 1.2)),
             rng.uniform(1.4, 3.6), spread=0.35, n=30)
    flowers(k(x, -5.75, 5.5), (0.8, 0.45, 0.65), 55, "lagoon_bougain", 0.18)
    flowers(k(x, -5.75, 5.4), (0.9, 0.5, 0.65), 18, "leaf", 0.22)
trident_banner(*k(-4.4, -6.0, 0).to_2d(), 7.2, KY, 0.9, 2.5)
trident_banner(*k(4.4, -6.0, 0).to_2d(), 7.2, KY, 0.9, 2.5)
# corner tower with a blue dome
tp = k(-8.4, 1.2, 0)
turret(tp.x, tp.y, 0, 1.8, 9.2, windows=3, face=KY)
nk.collider_circle(tp.x, tp.y, 2.0)
stand_billboard("menu_board", *k(8.6, -6.4, 0).to_2d(), KY, 1.2, 1.7, z=1.9)

# the chalk menu board (A-frame on the terrace)
mb = k(-2.7, -7.0, 0)
MY = KY + 0.12
m = frame(mb.x, mb.y, MY)
tilt = -0.12
for sx in (-0.6, 0.6):
    nk.tube([m(sx, -0.25, 0), m(sx, 0.08, 1.95)], 0.05, "wood", sides=4)
    nk.tube([m(sx, 0.55, 0), m(sx, 0.1, 1.9)], 0.05, "wood", sides=4)
nk.box((1.22, 0.07, 1.55), m(0, -0.12, 0.38), "black", yaw=MY, rot=(tilt, 0, 0))
nk.tube([m(-0.64, -0.17, 0.38), m(0.64, -0.17, 0.38), m(0.64, 0.02, 1.93), m(-0.64, 0.02, 1.93)], 0.045, "gold",
        sides=4, closed=True)
nk.sign("The Siren's Kiss", m(0, -0.19, 1.57), MY, 1.1, 0.52, style="chalk", sub="The waterfront restaurant winks")
nk.sign("Seafood With A Past · Island Cocktails, No Proof · Live Show · Character Dining", m(0, -0.27, 0.86), MY, 1.1, 0.82,
        style="chalk")
nk.collider_circle(mb.x, mb.y, 0.6)
lantern(m(-1.05, -0.1, 0), 1.2)
lantern(m(0.95, -0.3, 0), 0.85)

# terrace floor
ter = [k(-8.0, -5.4), k(8.0, -5.4), k(9.5, -10.0), k(7.0, -14.6), k(2.0, -17.0), k(-4.0, -16.2), k(-9.5, -10.0)]
nk.add([V((p.x, p.y, 0.045)) for p in ter], [list(range(len(ter)))], "plaza_stone")
nk.road([(p.x, p.y) for p in ter], 0.45, "marble", z=0.05, closed=True)
for rr in (1.2, 2.6):
    q = k(0, -11.2)
    nk.disc(rr, (q.x, q.y, 0.052 + rr * 0.001), "marble", seg=32, inner=rr - 0.22)
# tables
TABLES = [(-6.0, -8.4), (-3.2, -10.8), (-6.4, -12.6), (-3.6, -15.0), (6.8, -9.4), (3.2, -11.2), (6.2, -13.0),
          (3.0, -15.0)]
for i, (x, y) in enumerate(TABLES):
    p = k(x, y)
    if in_ell(p.x, p.y, 1.2):
        continue
    prop("cafe_table", p.x, p.y, rng.uniform(0, 6))
    a = rng.uniform(-0.5, 0.5) + KY + PI / 2
    for s_ in (0, PI):
        d = facing(a + s_)
        prop("cafe_chair", p.x + d.x * 0.85, p.y + d.y * 0.85, yaw_to(-d.x, -d.y))
    lantern(V((p.x, p.y, 0.78)), 0.5)
    flowers((p.x + 0.22, p.y + 0.1, 0.86), (0.1, 0.1, 0.05), 7, "lagoon_bougain", 0.06)
    nk.collider_circle(p.x, p.y, 1.05)
# string-light canopy over the terrace
poles = [k(-9.7, -11.6), k(-7.0, -15.2), k(9.0, -9.0), k(6.6, -14.0)]
for p in poles:
    nk.cyl(0.11, 5.0, p, "iron", seg=6)
    nk.sphere(0.2, p + V((0, 0, 5.1)), "gold", seg=8, rings=5)
    nk.collider_circle(p.x, p.y, 0.22)
    vine(p + V((0, 0, 3.9)), 2.2, spread=0.28, n=22)
    flowers(p + V((0, 0, 3.9)), (0.45, 0.45, 0.35), 22, "lagoon_bougain", 0.14)
Z = V((0, 0, 4.95))
for a, b in ((poles[0], poles[1]), (poles[2], poles[3]), (poles[0], poles[2]), 
            
             (k(-6.45, -5.75), poles[0]), (k(6.45, -5.75), poles[2])):
    string_lights(a + Z, b + Z, 0.55)
for x, y in ((-10.4, -3.0), (9.6, -3.6)):
    p = k(x, y)
    palm(p.x, p.y, 6.0)
for x, y in ((-7.8, -14.0), (8.4, -12.2), (-1.7, -6.3), (1.3, -6.3)):
    p = k(x, y)
    prop("flower_urn", p.x, p.y, r=0.45)
nk.light(k(0, -6.6, 3.0), "#ffb866", 2.0, 15)
nk.light(k(-1, -12, 3.8), "#ffc477", 1.4, 16)
nk.emitter("petals", k(-5, -8, 6), radius=5)
nk.emitter("petals", k(5, -8, 6), radius=5)
nk.emitter("steam", k(CKX + 0.7, -6.5, 1.5))

# ------------------------------------------------------------------ entrance arch from the ring road
EY = yaw_to(-0.72, 0.69)
EC = (50.2, -48.2)
e = frame(EC[0], EC[1], EY)
nk.arch(6.2, 4.2, 1.0, 1.1, e(0, 0, 0), "marble", yaw=EY, seg=20)
for s_ in (-1, 1):
    p = e(s_ * 3.6, 0, 0)
    nk.box((1.35, 1.45, 0.5), p, "marble", yaw=EY, bevel=0.1)
    nk.box((1.3, 1.4, 0.3), p + V((0, 0, 4.2)), "gold", yaw=EY, bevel=0.06)
    nk.box((0.95, 1.0, 2.2), p + V((0, 0, 4.5)), "lagoon_palace", yaw=EY)
    dome(p.x, p.y, 6.8, 0.7, seg=12)
    nk.collider_box(p.x, p.y, 1.35, 1.45, EY)
    lantern(e(s_ * 3.6, -0.95, 2.6), 1.2)
    nk.box((0.3, 0.5, 0.12), e(s_ * 3.6, -0.85, 2.5), "gold", yaw=EY)
    if s_ < 0:
        trident_banner(*e(s_ * 4.55, -0.1, 0).to_2d(), 5.6, EY, 0.75, 2.6)
    for i in range(4):
        vine(e(s_ * (3.9 - i * 0.4), -0.7, 6.0 + i * 0.35), rng.uniform(1.4, 3.2), spread=0.3, n=26)
glints([e(3.18 * math.cos(PI * i / 24), -0.62, 4.2 + 3.18 * math.sin(PI * i / 24)) for i in range(25)], 0.42, 0.08)
flowers(e(-2.5, -0.1, 7.0), (1.1, 0.6, 0.6), 55, "lagoon_bougain", 0.18)
flowers(e(2.6, -0.1, 6.9), (1.0, 0.6, 0.6), 45, "wisteria", 0.18)
sign_board("Siren's Lagoon", *e(0, -0.8, 0).to_2d(), 8.35, EY, 4.8, 1.25, sub="The lantern tide rolls in, preening")
be = frame(EC[0], EC[1], EY + PI)
sign_board("Fair Winds, Selective Trouble", *be(0, -0.8, 0).to_2d(), 8.35, EY + PI, 3.6, 0.9, sub="Calm water. Loud reflections.")
trident(e, 0, -0.8, 9.9, 1.0, EY)
nk.light(e(0, -2, 4), "#ffb866", 1.4, 14)

# approach paving
nk.road([(46.9, -45.4), (50.2, -48.2), (56, -54), (62, -56), (72, -55), (92, -56), (112, -58), (128, -64),
         (150, -66)], 6.0, "plaza_stone", z=0.035)
nk.road([(56, -54), (55, -64), (56, -80), (60, -92), (61, -106), (62, -120), (70, -131), (86, -133)],
        5.0, "plaza_stone", z=0.038)
nk.road([(60, -92), (68.5, -92)], 4.4, "plaza_stone", z=0.041)
nk.road([(113, -58), (113, -68.2)], 4.6, "plaza_stone", z=0.041)
nk.road([(140, -64), (140, -59)], 8.0, "plaza_stone", z=0.043)
for t0, t1 in ((math.radians(52), math.radians(150)), (math.radians(205), math.radians(262))):
    nk.road([tuple(ell(t0 + (t1 - t0) * i / 24, 2.0).to_2d()) for i in range(25)], 3.4, "marble", z=0.03)

# Passport podium (gold lectern)
sx, sy = 56.2, -59.2
st = frame(sx, sy, yaw_to(-0.4, 1))
nk.cyl(0.45, 0.14, (sx, sy, 0), "marble", seg=12)
nk.lathe([(0.26, 0.14), (0.12, 0.3), (0.09, 0.8), (0.17, 1.02), (0.1, 1.08)], (sx, sy, 0), "gold", seg=10)
nk.box((0.72, 0.5, 0.07), st(0, 0, 1.08), "gold", yaw=yaw_to(-0.4, 1), rot=(0.35, 0, 0))
nk.box((0.55, 0.36, 0.03), st(0, 0, 1.17), "candy_white", yaw=yaw_to(-0.4, 1), rot=(0.35, 0, 0))
trident(st, 0, 0.3, 1.65, 0.4, yaw_to(-0.4, 1))
nk.collider_circle(sx, sy, 0.45)
nk.sign("Lagoon Passport", (sx + 0.37 * 0.5, sy - 0.4 * 0 + 0.46, 0.55), yaw_to(-0.4, 1), 0.7, 0.22, style="gold")
nk.mark("STAMP", "lagoon", (sx - 0.45, sy + 1.1, 0), yaw_to(0.4, -1))
nk.mark("MASCOT", "pirate", (60, -52, 0), -0.85, zone="lagoon")
# Nima's bollard, just outside her clear circle
nk.cyl(0.28, 0.75, (64.4, -50.2, 0), "iron", seg=10)
nk.cyl(0.36, 0.14, (64.4, -50.2, 0.7), "gold", seg=10)
nk.collider_circle(64.4, -50.2, 0.36)


# ------------------------------------------------------------------ shops, stalls, townhouses
def north(name, x, scale=1.0):
    lt(name, x, -40.2 - LT[name]["depth"] * scale / 2, 0.0, scale)


def shop(sid, name, x, model, sub, goods):
    north(model, x)
    front = -40.2 - LT[model]["depth"]
    sign_board(name, x, front - 0.5, 3.55, 0.0, 4.2, 0.8, sub=sub)
    for s_ in (-1, 1):  # display tables with goods
        bx = x + s_ * 3.2
        nk.box((2.0, 0.6, 0.75), (bx, front - 0.45, 0), "wood_dark", bevel=0.05)
        nk.box((2.2, 0.75, 0.08), (bx, front - 0.45, 0.75), "velvet_purple" if goods == "pearl" else "cloth_teal")
        for i in range(5):
            q = V((bx - 0.8 + i * 0.4, front - 0.45, 0.97))
            if goods == "pearl":
                nk.sphere(0.13, q, "candy_white" if i % 2 else "plush_pink", seg=8, rings=5)
            else:
                nk.cyl(0.07, 0.4, q - V((0.15, 0, 0.05)), "gold", seg=6, rot=(0, 1.2, 0))
        lantern(V((bx + s_ * 0.9, front - 0.45, 0.83)), 0.6)
        nk.collider_box(bx, front - 0.45, 2.2, 0.8)
    string_lights((x - 4.8, front - 0.55, 4.3), (x + 4.8, front - 0.55, 4.3), 0.35, 0.55)
    nk.mark("SHOP", sid, (x, front - 1.4, 0), 0.0, name=name)


shop("keel_compass", "Corsen & Compass", 85.0, "house_timber_eaves_inn", "Charts & the brass to use them", "brass")
shop("pearl_counter", "Pearl Counter", 101.5, "shop_corner_charms", "Pearls With A Tide-Glass Alibi", "pearl")


def garden_wall(a, b, yaw, h=3.2):
    """Arcaded quay wall with lit niches, filling the gaps between the LanternTown houses."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    mid, L = (a + b) / 2, (b - a).length
    f = frame(mid.x, mid.y, yaw)
    nk.box((L, 0.6, h), mid, "lagoon_palace", yaw=yaw)
    nk.box((L + 0.2, 0.85, 0.22), mid + V((0, 0, h)), "marble", yaw=yaw)
    nk.collider_box(mid.x, mid.y, L, 0.7, yaw)
    n = max(1, int(L / 2.4))
    for i in range(n + 1):
        x = -L / 2 + L * i / n
        nk.box((0.45, 0.8, h + 0.45), f(x, 0, 0), "marble", yaw=yaw)
        glint(f(x, 0, h + 0.7), 0.22)
        if i < n:
            xm = x + L / n / 2
            arch_window(f, xm, -0.3, 0.75, min(1.3, L / n * 0.55), 1.9, yaw)
            flowers(f(xm, -0.25, h + 0.2), (L / n * 0.35, 0.25, 0.22), 18,
                    rng.choice(["lagoon_bougain", "lagoon_bougain", "wisteria", "blossom_pink"]), 0.15)
            if rng.random() < 0.6:
                vine(f(xm + rng.uniform(-0.8, 0.8), -0.45, h), rng.uniform(1.2, 2.6), n=18)
    string_lights(f(-L / 2, -0.45, h - 0.1), f(L / 2, -0.45, h - 0.1), 0.35, 0.6)


# north street
for name, x, sc in (("townhouse_rose", 70.0, 1.0), ("townhouse_blue", 111.0, 1.0),
                    ("townhouse_rose", 133.0, 0.9), ("townhouse_blue", 151.0, 0.75)):
    north(name, x, sc)
for x0, x1 in ((72.4, 79.6), (90.4, 96.3), (114.2, 130.8), (135.2, 148.5), (153.5, 163.5)):
    garden_wall((x0, -47.2), (x1, -47.2), 0.0)
    x = x0 + 2.0
    while x < x1 - 1:
        nk.prop("tree_pine" if int(x) % 2 else "tree_blossom", (x, -43.4, 0), rng.uniform(0, 6),
                scale=rng.uniform(0.95, 1.25))
        x += 3.6
# west quay, facing east
for name, y, sc in (("townhouse_blue", -78.0, 0.85), ("townhouse_rose", -108.0, 0.9)):
    lt(name, 45.2 + LT[name]["depth"] * sc / 2, y, PI / 2, sc)
for y0, y1 in ((-66.0, -75.2), (-80.8, -105.8), (-110.2, -132.5)):
    garden_wall((51.8, y0), (51.8, y1), PI / 2)
    y = y0 - 2.0
    while y > y1 + 1:
        if int(-y) % 3 == 0:
            palm(48.6, y, rng.uniform(6.5, 9.0), collide=False)
        else:
            nk.prop("tree_pine" if int(-y) % 2 else "tree_wisteria", (48.2, y, 0), rng.uniform(0, 6),
                    scale=rng.uniform(0.95, 1.3))
        y -= 3.7
# south quay, facing north
for name, x, sc in (("townhouse_rose", 60.0, 0.9), ("townhouse_blue", 76.0, 0.85)):
    lt(name, x, -144.8 + LT[name]["depth"] * sc / 2, PI, sc)
for x0, x1 in ((52.2, 57.8), (62.2, 73.3), (78.7, 89.2)):
    garden_wall((x0, -138.6), (x1, -138.6), PI)
    x = x0 + 1.8
    while x < x1 - 1:
        nk.prop("tree_pine" if int(x) % 2 else "tree_blossom", (x, -142.2, 0), rng.uniform(0, 6),
                scale=rng.uniform(0.95, 1.25))
        x += 3.7
# east end
lt("house_stone_grand", 164.8 - LT["house_stone_grand"]["depth"] * 0.75 / 2, -57.5, -PI / 2, 0.75)
turret(160, -71, 0, 2.6, 8.0, windows=2, face=yaw_to(-1, 0))
nk.collider_circle(160, -71, 2.9)
turret(91.5, -139.5, 0, 2.1, 8.5, windows=3, face=PI)
nk.collider_circle(91.5, -139.5, 2.4)
turret(49.5, -136, 0, 2.5, 10.0, windows=3, face=yaw_to(1, 1))
nk.collider_circle(49.5, -136, 2.8)
stand_billboard("zone_lagoon", 97.5, -137.2, PI, 3.8, 2.3)
stand_billboard("poster_pirate", 63.2, -45.0, 0.0, 1.7, 2.5)
stand_billboard("key_art", 83.2, -66.6, PI, 3.0, 1.7, z=2.3)


def stall(sid, name, x, y, yaw, cloth, sub):
    """Kiosk with a striped tented roof; (x, y) = kiosk centre, customer 1.7 m in front."""
    f = frame(x, y, yaw)
    nk.box((3.0, 1.9, 1.0), f(0, 0, 0), "wood", yaw=yaw, bevel=0.07)
    nk.box((3.3, 2.2, 0.12), f(0, 0, 1.0), "marble", yaw=yaw, bevel=0.04)
    for i in range(7):
        nk.box((0.22, 0.05, 0.7), f(-1.2 + i * 0.4, -0.97, 0.16), cloth, yaw=yaw)
    for sx_ in (-1.45, 1.45):
        for sy_ in (-0.9, 0.9):
            nk.cyl(0.06, 2.8, f(sx_, sy_, 0), "gold", seg=6)
    apex = f(0, 0, 4.15)
    ring = [f(x_, y_, 2.8) for x_, y_ in
            [(-1.8, -1.3), (-1.08, -1.3), (-0.36, -1.3), (0.36, -1.3), (1.08, -1.3), (1.8, -1.3), (1.8, -0.43),
             (1.8, 0.43), (1.8, 1.3), (1.08, 1.3), (0.36, 1.3), (-0.36, 1.3), (-1.08, 1.3), (-1.8, 1.3),
             (-1.8, 0.43), (-1.8, -0.43)]]
    for i in range(16):
        a, b = ring[i], ring[(i + 1) % 16]
        m_ = cloth if i % 2 else "cloth_white"
        nk.add([a, b, apex], [[0, 1, 2]], m_)
        nk.add([a - V((0, 0, 0.35)), b - V((0, 0, 0.35)), b, a], [[0, 1, 2, 3]], m_)
        glint(a - V((0, 0, 0.45)), 0.08)
        glint((a + b) / 2 - V((0, 0, 0.45)), 0.08)
    glint(apex + V((0, 0, 0.25)), 0.22, "gold")
    for i in range(6):
        nk.cyl(0.1, 0.3, f(-1.1 + i * 0.42, 0.1, 1.12), ["glass", "velvet_pink", "gold"][i % 3], seg=7, r2=0.13)
    lantern(f(1.3, -0.7, 1.12), 0.65)
    sign_board(name, *f(0, -1.62, 0).to_2d(), 3.05, yaw, 2.5, 0.55, sub=sub)
    nk.collider_box(x, y, 3.3, 2.2, yaw)
    nk.mark("STALL", sid, f(0, -2.0, 0), yaw, name=name)


stall("dock_salt", "Dock Salt", 57.6, -97.6, PI / 2, "cloth_teal", "Fries in a Paper Boat")
stall("tideglass", "Tideglass", 123.5, -53.5, 0.0, "velvet_purple", "Sparkling Yuzu, Story Toddy, Unspiked")

# ------------------------------------------------------------------ boat dock + boat
DY = (DOCK_Y0 + DOCK_Y1) / 2
x = 66.8
while x < 77.2:
    nk.box((0.48, 4.0, 0.06), (x, DY, 0.055), "wood" if int(x * 2) % 3 else "wood_dark")
    x += 0.52
for yy in (DOCK_Y0, DOCK_Y1):
    prev = None
    for xx in (69.0, 71.7, 74.4, 77.2):
        p = V((xx, yy, 0))
        nk.cyl(0.18, 1.1, p, "wood_dark", seg=8)
        nk.sphere(0.17, p + V((0, 0, 1.17)), "gold", seg=8, rings=5)
        if prev is not None:
            nk.tube(sagline(prev + V((0, 0, 0.95)), p + V((0, 0, 0.95)), 0.28, 5), 0.05, "gold", sides=4)
        prev = p
    nk.collider_box(72.7, yy, 9.6, 0.4)
    lantern(V((77.2, yy, 1.32)), 0.9)
nk.collider_box(77.3, DY, 0.4, 4.2)
for yy in (DOCK_Y0 - 0.15, DOCK_Y1 + 0.15):  # dock gateway
    nk.cyl(0.17, 3.9, (68.1, yy, 0), "wood_dark", seg=8)
    nk.sphere(0.24, (68.1, yy, 4.0), "gold", seg=8, rings=5)
    nk.collider_circle(68.1, yy, 0.22)
string_lights((68.1, DOCK_Y0, 3.9), (68.1, DOCK_Y1, 3.9), 0.2, 0.4)
sign_board("Stolen Tide", 68.0, DY, 3.15, -PI / 2, 3.0, 0.7, sub="Boat for two. One's fine. Parasol's vainer.")
nk.box((0.5, 0.5, 0.55), (65.4, -88.4, 0), "wood_dark")
prop("barrel", 66.4, -88.0, r=0.5)
prop("crate", 65.6, -96.2, r=0.55)
prop("barrel", 66.4, -96.8, r=0.5)
nk.mark("RIDE", "boat", (75.4, DY, 0), PI / 2, name="Stolen Tide")
nk.light((74, DY, 3.0), "#ffc477", 1.3, 12)


def rowboat(cx, cy, yaw, group=None, parasol=True):
    """Bow toward local -Y; origin at the waterline."""
    f = frame(cx, cy, yaw, 0.06)
    ys = [-2.4, -2.0, -1.4, -0.6, 0.4, 1.3, 1.9, 2.25]
    bs = [0.06, 0.48, 0.82, 0.98, 0.98, 0.86, 0.68, 0.5]
    hs = [1.12, 0.82, 0.6, 0.52, 0.52, 0.6, 0.74, 0.86]
    secs = [[(-b * 0.94, h), (-b, h * 0.55), (-b * 0.65, -0.05), (0, -0.14), (b * 0.65, -0.05), (b, h * 0.55),
             (b * 0.94, h)] for b, h in zip(bs, hs)]
    for i in range(len(ys) - 1):
        for j in range(6):
            a, b = secs[i][j], secs[i + 1][j]
            c_, d = secs[i + 1][j + 1], secs[i][j + 1]
            nk.quad(f(a[0], ys[i], a[1]), f(b[0], ys[i + 1], b[1]), f(c_[0], ys[i + 1], c_[1]),
                    f(d[0], ys[i], d[1]), "wood_dark" if j in (1, 2, 3, 4) else "velvet_red", group=group)
        nk.quad(f(-bs[i] * 0.72, ys[i], 0.12), f(bs[i] * 0.72, ys[i], 0.12), f(bs[i + 1] * 0.72, ys[i + 1], 0.12),
                f(-bs[i + 1] * 0.72, ys[i + 1], 0.12), "wood", group=group)
    nk.add([f(v, ys[-1], z) for v, z in secs[-1]], [list(range(7))], "wood_dark", group)
    for s_ in (-1, 1):
        nk.tube([f(s_ * b * 0.95, y, h) for y, b, h in zip(ys, bs, hs)], 0.055, "gold", sides=5, group=group)
    for yy, mat_ in ((-0.75, "velvet_red"), (0.9, "velvet_purple")):
        nk.box((1.6, 0.42, 0.12), f(0, yy, 0.36), mat_, yaw=yaw, group=group, bevel=0.04)
    nk.box((1.45, 0.14, 0.55), f(0, 1.2, 0.46), "velvet_purple", yaw=yaw, group=group, bevel=0.04)
    nk.tube([f(0, -2.35, 1.1), f(0, -2.62, 1.5), f(0, -2.45, 1.82), f(0, -2.22, 1.72)], 0.05, "gold", sides=5, group=group)
    nk.sphere(0.13, f(0, -2.22, 1.54), "bulb", seg=8, rings=5, group=group)
    nk.cyl(0.03, 0.14, f(0, -2.22, 1.62), "gold", seg=5, group=group)
    if parasol:
        nk.cyl(0.03, 1.75, f(0.55, 1.55, 0.4), "gold", seg=5, group=group)
        nk.cyl(0.85, 0.36, f(0.55, 1.55, 2.0), "velvet_pink", seg=10, r2=0.04, caps=False, group=group, smooth=False)
        nk.torus(0.85, 0.025, f(0.55, 1.55, 2.0), "gold", seg=10, sides=3, group=group)


BOAT = [(79.9, -92.0), (80.2, -98.5), (83.8, -106.8), (92.5, -114.2), (105.5, -119.6), (120, -121.8),
        (133, -120.8), (141.2, -117), (144.8, -110), (144.6, -101), (141.4, -93), (134.5, -87), (124.5, -84.6),
        (114.5, -86.8), (104.5, -92.8), (93.5, -95.2), (86.0, -91.0), (81.8, -88.4)]
nk.group("boat", (79.9, -92.0, 0.06))
rowboat(79.9, -92.0, 0.0, group="boat")
nk.path("boat", [(x_, y_, 0.06) for x_, y_ in BOAT], closed=True)
rowboat(73.4, -97.2, 1.9, parasol=False)  # spare, tied up
nk.tube([(73.5, -96.0, 0.75), (71.8, -94.1, 0.9)], 0.03, "gold", sides=3)

# ------------------------------------------------------------------ the gangway show pier
PXm = (PIER_X0 + PIER_X1) / 2
y = -67.6
while y > -76.0:
    nk.box((4.0, 0.46, 0.06), (PXm, y, 0.055), "wood" if int(-y * 2) % 3 else "wood_dark")
    y -= 0.5
nk.box((7.4, 5.2, 0.55), (PXm, -78.6, 0.0), "wood_dark")
nk.box((7.6, 5.4, 0.08), (PXm, -78.6, 0.5), "wood", bevel=0.02)
nk.box((7.2, 0.12, 0.38), (PXm, -75.98, 0.1), "velvet_red")
glints([(PXm - 3.7, -75.9, 0.52), (PXm + 3.7, -75.9, 0.52)], 0.4, 0.07)
for xx in (PIER_X0, PIER_X1):
    prev = None
    for yy in (-68.6, -71.1, -73.6, -75.9):
        p = V((xx, yy, 0))
        nk.cyl(0.17, 1.05, p, "wood_dark", seg=8)
        nk.sphere(0.16, p + V((0, 0, 1.12)), "gold", seg=8, rings=5)
        if prev is not None:
            nk.tube(sagline(prev + V((0, 0, 0.9)), p + V((0, 0, 0.9)), 0.28, 5), 0.045, "gold", sides=4)
        prev = p
    nk.collider_box(xx, -72.0, 0.4, 8.4)
nk.collider_box(PXm, -76.15, 4.2, 0.4)
for s_ in (-1, 1):  # two stage masts with furled drapes
    mx = PXm + s_ * 3.4
    nk.cyl(0.16, 6.2, (mx, -80.6, 0.5), "wood", seg=8)
    glint((mx, -80.6, 6.9), 0.22, "gold")
    nk.add([(mx, -80.6, 6.4), (mx - s_ * 1.7, -80.6, 5.9), (mx - s_ * 0.55, -80.55, 4.2), (mx - s_ * 0.2, -80.55, 1.4),
            (mx, -80.6, 1.2)], [[0, 1, 2, 3, 4]], "velvet_red")
    nk.tube([(mx, -80.5, 6.4), (mx - s_ * 1.7, -80.5, 5.9), (mx - s_ * 0.55, -80.45, 4.2)], 0.05, "gold", sides=4)
    lantern(V((mx, -76.5, 0.58)), 1.0)
    trident_banner(mx, -80.4, 4.1, PI, 0.8, 2.4)
string_lights((PXm - 3.4, -80.6, 6.6), (PXm + 3.4, -80.6, 6.6), 0.5, 0.45)
nk.cyl(0.24, 0.5, (PXm + 1.6, -77.4, 0.58), "iron", seg=10)  # Nima's boot bollard
nk.cyl(0.31, 0.1, (PXm + 1.6, -77.4, 1.04), "gold", seg=10)
sign_board("Watch, If You Please", PXm, -80.45, 5.0, PI, 4.2, 0.8, sub="Gangway, nightly. Eyes invited.")
nk.mark("STAGE", "watch", (PXm, -78.2, 0.58), PI)
nk.mark("SHOW", "watch", (PXm, -72.4, 0), 0.0)
nk.light((PXm, -76, 4.5), "#ff8fc8", 1.4, 13)

# ------------------------------------------------------------------ Broadside of Roses (cannon game)
CNX = 95.0
nk.box((4.2, 3.2, 0.07), (CNX, -68.3, 0.0), "marble_dark")
for s_ in (-1, 1):  # carriage and wheels
    nk.box((0.22, 1.9, 0.6), (CNX + s_ * 0.45, -68.2, 0.25), "wood", bevel=0.05)
    for yy in (-67.6, -68.9):
        nk.cyl(0.36, 0.18, (CNX + s_ * 0.57, yy, 0.36), "wood_dark", seg=10, rot=(0, s_ * PI / 2, 0))
        nk.torus(0.36, 0.045, (CNX + s_ * 0.76, yy, 0.36), "gold", seg=10, sides=3, rot=(0, PI / 2, 0))
elev = math.radians(10)
nk.cyl(0.4, 2.7, (CNX, -67.1, 0.85), "iron", seg=14, r2=0.27, rot=(PI / 2 - elev, 0, 0))
for d_, rr in ((0.15, 0.41), (1.0, 0.37), (2.6, 0.31)):
    nk.torus(rr, 0.06, (CNX, -67.1 - d_ * math.cos(elev), 0.85 + d_ * math.sin(elev)), "gold", seg=14, sides=4,
             rot=(PI / 2 - elev, 0, 0))
nk.sphere(0.2, (CNX, -66.95, 0.83), "gold", seg=8, rings=5)
for i, (dx, dz) in enumerate(((-0.22, 0), (0.22, 0), (0, 0.34), (0, 0))):
    nk.sphere(0.2, (CNX + 1.55 + dx, -67.3 - (0.3 if i == 3 else 0), 0.25 + dz), "iron", seg=8, rings=5)
nk.collider_box(CNX, -68.4, 2.0, 2.6)
nk.collider_circle(CNX + 1.55, -67.4, 0.45)
for s_ in (-1, 1):
    nk.cyl(0.14, 4.2, (CNX + s_ * 2.4, -69.4, 0), "wood_dark", seg=8)
    glint((CNX + s_ * 2.4, -69.4, 4.45), 0.24, "gold")
    nk.collider_circle(CNX + s_ * 2.4, -69.4, 0.25)
    lantern(V((CNX + s_ * 2.4, -69.15, 2.0)), 0.8)
string_lights((CNX - 2.4, -69.4, 4.3), (CNX + 2.4, -69.4, 4.3), 0.2, 0.4)
sign_board("Broadside of Roses", CNX, -69.25, 3.5, PI, 3.9, 0.85, sub="Rose shells. Soft hit, loud bouquet.", back="velvet_red")
prop("barrel", 92.0, -67.8, r=0.5)
prop("crate", 98.4, -68.0, r=0.55)
TARGETS = [(89.0, -76.5), (96.0, -80.0), (102.5, -75.5), (92.0, -85.0), (101.0, -84.5)]
for i, (tx, ty) in enumerate(TARGETS):
    nk.torus(0.75, 0.24, (tx, ty, 0.14), "candy_red", seg=14, sides=6)
    nk.disc(0.6, (tx, ty, 0.2), "wood", seg=12)
    nk.cyl(0.07, 1.0, (tx, ty, 0.2), "wood_dark", seg=6)
    for j, (rr, mat_) in enumerate(((0.62, "candy_red"), (0.43, "candy_white"), (0.24, "candy_red"), (0.1, "neon_gold"))):
        nk.cyl(rr, 0.05, (tx, ty + 0.05 + j * 0.025, 1.55), mat_, seg=14, rot=(-PI / 2, 0, 0))
    nk.torus(0.65, 0.055, (tx, ty + 0.06, 1.55), "gold", seg=14, sides=4, rot=(PI / 2, 0, 0))
    nk.add([(tx, ty, 2.2), (tx, ty, 2.75), (tx + 0.55, ty, 2.5)], [[0, 1, 2]], "velvet_purple")
    nk.cyl(0.03, 0.6, (tx, ty, 2.15), "gold", seg=4)
nk.mark("GAME", "cannon", (CNX, -65.4, 0), 0.0, name="Broadside of Roses",
        muzzle=nk._t3((CNX, -69.8, 1.35)), targets=[nk._t3((tx, ty + 0.1, 1.55)) for tx, ty in TARGETS],
        targetRadius=0.65)

# ------------------------------------------------------------------ The Crimson Excuse (swing ship)
WX, WY, WZ = 140.0, -55.0, 11.0
for s_ in (-1, 1):
    yy = WY + s_ * 2.9
    for sx_ in (-1, 1):
        foot = V((WX + sx_ * 5.4, yy + s_ * 0.5, 0))
        head = V((WX + sx_ * 0.25, yy, WZ + 0.2))
        nk.tube([foot, head], 0.27, "velvet_red", sides=8)
        nk.box((1.2, 1.0, 0.45), foot, "marble", bevel=0.1)
        glints([foot.lerp(head, 0.08) + V((0, s_ * 0.34, 0)), head + V((0, s_ * 0.34, 0))], 0.55, 0.09)
        for t in (0.3, 0.62):
            nk.torus(0.31, 0.07, foot.lerp(head, t), "gold", seg=10, sides=4,
                     rot=(0, math.atan2(-sx_ * 5.15, WZ + 0.2), 0))
    if s_ > 0:
        nk.tube([(WX - 3.1, yy + s_ * 0.2, 4.7), (WX + 3.1, yy + s_ * 0.2, 4.7)], 0.09, "gold", sides=5)
    nk.cyl(0.55, 0.3, (WX, yy - s_ * 0.15 + 0.15, WZ), "gold", seg=12, rot=(PI / 2, 0, 0))
    dome(WX, yy, WZ + 0.55, 0.75, mat="lagoon_dome", seg=12)
nk.tube([(WX, WY - 3.2, WZ), (WX, WY + 3.2, WZ)], 0.22, "iron", sides=8)
string_lights((WX, WY - 2.9, WZ + 1.9), (WX, WY + 2.9, WZ + 1.9), 0.4, 0.4)

g = nk.group("swing_ship", (WX, WY, WZ), axis="y")
XS = [-5.6, -4.8, -3.6, -2.0, 0.0, 2.0, 3.6, 4.8, 5.6]


def sw_b(x_):
    return max(0.35, 1.75 * (1 - (abs(x_) / 6.2) ** 3))


def sw_keel(x_):
    return 1.15 + 2.1 * (abs(x_) / 5.6) ** 2.4


def sw_top(x_):
    return 2.75 + 1.7 * (abs(x_) / 5.6) ** 2.6


def sw_sec(x_):
    b, z0, z1 = sw_b(x_), sw_keel(x_), sw_top(x_)
    return [(0, z0), (b * 0.75, z0 + (z1 - z0) * 0.18), (b, z0 + (z1 - z0) * 0.6), (b * 0.96, z1)]


for xa, xb in zip(XS, XS[1:]):
    pa, pb = sw_sec(xa), sw_sec(xb)
    for s_ in (-1, 1):
        for j in range(3):
            nk.quad((WX + xa, WY + s_ * pa[j][0], pa[j][1]), (WX + xb, WY + s_ * pb[j][0], pb[j][1]),
                    (WX + xb, WY + s_ * pb[j + 1][0], pb[j + 1][1]), (WX + xa, WY + s_ * pa[j + 1][0], pa[j + 1][1]),
                    "velvet_red" if j == 2 else "wood_dark", group=g)
    za, zb = sw_keel(xa) + 0.75, sw_keel(xb) + 0.75
    nk.quad((WX + xa, WY - sw_b(xa) * 0.9, za), (WX + xb, WY - sw_b(xb) * 0.9, zb),
            (WX + xb, WY + sw_b(xb) * 0.9, zb), (WX + xa, WY + sw_b(xa) * 0.9, za), "wood", group=g)
for x_ in (-5.6, 5.6):
    sec = sw_sec(x_)
    ring = [(WX + x_, WY + v, z) for v, z in sec] + [(WX + x_, WY - v, z) for v, z in sec[::-1]]
    nk.add(ring, [list(range(len(ring)))], "wood_dark", g)
    d = 1 if x_ > 0 else -1
    nk.tube([(WX + x_, WY, sw_keel(x_) + 0.4), (WX + x_ + d * 0.8, WY, 4.2), (WX + x_ + d * 1.0, WY, 5.0),
             (WX + x_ + d * 0.55, WY, 5.45), (WX + x_ + d * 0.15, WY, 5.15)], 0.2, "gold", sides=6, group=g)
    nk.sphere(0.34, (WX + x_ + d * 0.2, WY, 5.1), "gold", seg=10, rings=6, group=g)
for s_ in (-1, 1):
    for jj, rad in ((2, 0.09), (3, 0.13)):
        nk.tube([(WX + x_, WY + s_ * (sw_sec(x_)[jj][0] + 0.04), sw_sec(x_)[jj][1]) for x_ in XS], rad, "gold",
                sides=5, group=g)
    glints([(WX + x_, WY + s_ * (sw_sec(x_)[2][0] + 0.14), sw_sec(x_)[2][1] - 0.16) for x_ in XS], 0.5, 0.1,
           group=g)
    for x_ in (-3.4, -1.7, 0, 1.7, 3.4):
        nk.torus(0.24, 0.06, (WX + x_, WY + s_ * (sw_b(x_) + 0.01), sw_keel(x_) + 0.75), "gold", seg=10, sides=4,
                 rot=(PI / 2, 0, 0), group=g)
        nk.cyl(0.2, 0.05, (WX + x_, WY + s_ * sw_b(x_) * 0.98 - 0.025 + 0.025, sw_keel(x_) + 0.75), "iron",
               seg=10, rot=(-s_ * PI / 2, 0, 0), group=g)
    for x_ in (-3.1, 3.1):
        nk.tube([(WX, WY + s_ * 1.9, WZ), (WX + x_, WY + s_ * (sw_b(x_) + 0.12), sw_top(x_) - 0.5)], 0.11, "iron",
                sides=6, group=g)
    nk.tube([(WX, WY + s_ * 1.9, WZ), (WX, WY + s_ * (sw_b(0) + 0.12), 2.4)], 0.11, "iron", sides=6, group=g)
    nk.torus(0.42, 0.12, (WX, WY + s_ * 1.9, WZ), "gold", seg=12, sides=5, rot=(PI / 2, 0, 0), group=g)
for x_ in (-3.8, -2.4, -1.0, 1.0, 2.4, 3.8):
    z = sw_keel(x_) + 0.75
    nk.box((0.55, sw_b(x_) * 1.7, 0.4), (WX + x_, WY, z), "wood", group=g)
    nk.box((0.6, sw_b(x_) * 1.75, 0.14), (WX + x_, WY, z + 0.4), "velvet_red", group=g, bevel=0.05)
    nk.box((0.14, sw_b(x_) * 1.75, 0.8), (WX + x_ + (0.32 if x_ > 0 else -0.32), WY, z + 0.3), "velvet_red", group=g)

# ride fence, gate and sign
FX0, FX1, FY0, FY1 = 129.4, 150.6, -59.6, -49.4
for a, b in (((FX0, FY0), (137.6, FY0)), ((142.4, FY0), (FX1, FY0)), ((FX1, FY0), (FX1, FY1)),
             ((FX1, FY1), (FX0, FY1)), ((FX0, FY1), (FX0, FY0))):
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    n = max(1, int((b - a).length / 0.9))
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        nk.cyl(0.05, 1.05, p, "iron", seg=5)
        glint(p + V((0, 0, 1.12)), 0.07, "gold")
    for z in (0.35, 0.95):
        nk.tube([a + V((0, 0, z)), b + V((0, 0, z))], 0.04, "gold", sides=4)
nk.collider_box((FX0 + FX1) / 2, (FY0 + FY1) / 2, FX1 - FX0, FY1 - FY0)
for xx in (137.5, 142.5):
    nk.cyl(0.18, 3.8, (xx, FY0, 0), "velvet_red", seg=8)
    dome(xx, FY0, 3.8, 0.35, seg=10)
    nk.collider_circle(xx, FY0, 0.24)
sign_board("The Crimson Excuse", WX, FY0 - 0.15, 3.1, 0.0, 4.4, 0.85, sub="Middle row is glory. The door is a cameo.",
           back="velvet_red")
nk.mark("RIDE", "swingship", (WX, -61.4, 0), PI, name="The Crimson Excuse")
nk.light((WX, -61, 5), "#ff6fa8", 1.5, 16)

# ------------------------------------------------------------------ planting, furniture, banners
LAMPS = [(66.5, -57.5), (80, -51.5), (93, -52), (109, -51.8), (127, -60), (151.8, -72.8), (105, -68), (86, -68.5),
         (123, -68), (65.3, -105), (66.4, -117.2), (74, -129.5), (89, -134.5), (54, -87), (55.5, -132), (143, -72)]
for x_, y_ in LAMPS:
    if not in_ell(x_, y_, 0.4):
        prop("lamp", x_, y_, r=0.28)
for x_, y_, yw in ((77, -65.5, 0.4), (103, -67.3, 0.0), (121.5, -67.5, -0.2), (66, -111, -PI / 2),
                   (68, -128.5, PI * 0.8), (88, -135.2, PI), (146, -66.8, 0.0)):
    prop("bench", x_, y_, yw, r=0.85)
for x_, y_ in ((93, -60), (109.5, -62), (73, -135.6), (157, -76)):
    prop("tree_blossom", x_, y_, rng.uniform(0, 6), r=0.55, scale=rng.uniform(0.85, 1.1))
for x_, y_ in ((76.5, -52.8), (110.5, -53.5), (63, -135),
               ):
    prop("tree_wisteria", x_, y_, rng.uniform(0, 6), r=0.55, scale=0.9)
for x_, y_ in ((82, -59.3), (86, -58), (104, -58.8), (126, -69.5), (153, -57), (155.5, -74), (59, -114.5), (66, -124), (60, -135.4), (79, -136), (104, -136), (88.5, -72.5),
               (108, -68.2), (119, -69.2)):
    if not in_ell(x_, y_, 0.7):
        palm(x_, y_, rng.uniform(5.2, 7.8))
for x_, y_ in ((79, -50.8), (92.8, -52), (108, -51.8), (128.8, -52.5), (60.5, -87), (60.5, -102.5), (131, -61),
               (149, -61)):
    prop("planter", x_, y_, r=0.55)
for x_, y_ in ((68, -53), (113, -54), (118, -62), (57, -123), (93, -134.6)):
    prop("banner", x_, y_, 0.0 if y_ > -90 else PI / 2, r=0.25)
for a, b in (((66.5, -57.5), (80, -51.5)), ((80, -51.5), (93, -52)), ((93, -52), (109, -51.8)),
             ((109, -51.8), (127, -60)), ((127, -60), (143, -72)), ((54, -87), (65.3, -105)),
             ((65.3, -105), (66.4, -117.2)), ((66.4, -117.2), (74, -129.5)), ((74, -129.5), (89, -134.5))):
    string_lights((a[0], a[1], 4.3), (b[0], b[1], 4.3), 0.7, 0.7)
# flower beds at the water's edge corners and under the cliffs
for x_, y_, r in ((53, -57, 1.1), (66, -85.6, 0.8), (86, -135.8, 0.9), (156, -64.5, 1.1), (65, -125.5, 0.7)):
    nk.cyl(r, 0.45, (x_, y_, 0), "marble", seg=12)
    blob((x_, y_, 0.6), r * 0.9, "leaf", (1, 1, 0.55), 0.3)
    flowers((x_, y_, 1.0), (r * 0.8, r * 0.8, 0.25), int(26 * r), "lagoon_bougain", 0.14)
    flowers((x_, y_, 1.1), (r * 0.6, r * 0.6, 0.2), int(12 * r), "blossom_pink", 0.13)
    nk.collider_circle(x_, y_, r)
prop("signpost", 54.5, -50.5, 0.0, r=0.35)
prop("balloon_cluster", 134.5, -61.8, r=0.3)

# ------------------------------------------------------------------ photos, lanes, atmosphere
ph = k(1.0, -15.6)
nk.mark("PHOTO", "lagoon_falls", (ph.x, ph.y, 0), yaw_to(150 - ph.x, -118 - ph.y), name="The Long Way Past the Falls")
nk.mark("PHOTO", "lagoon_ship", (118.0, -66.2, 0), yaw_to(126 - 118, -100 + 66.2), name="Under the Crimson Sails")
nk.mark("PHOTO", "lagoon_moon", (72.0, -123.5, 0), yaw_to(60, 16), name="Lantern Water")
for q in (k(1.0, -15.6), V((118.0, -66.2, 0)), V((72, -123.5, 0))):
    nk.disc(0.75, (q.x, q.y, 0.057), "gold", seg=20, inner=0.6)

nk.path("lane_lagoon_1", [(x_, y_, 0) for x_, y_ in
                          [(55.2, -82), (56.4, -88), (62.5, -90), (63, -100), (62, -111), (66.5, -121.5),
                           (74, -127), (86, -131.5), (80, -134), (69, -133.5), (60, -127), (56.5, -116),
                           (54.8, -104), (54.5, -92)]], closed=True)
nk.path("lane_lagoon_2", [(x_, y_, 0) for x_, y_ in
                          [(69, -54.5), (80, -55), (95, -55.5), (107, -55), (119, -60), (125, -64.5),
                           (117, -62.8), (107, -64.5), (96, -62.5), (84, -63), (75, -59)]], closed=True)
nk.path("lane_lagoon_3", [(x_, y_, 0) for x_, y_ in
                          [(129, -65.5), (136, -63.8), (143, -63.8), (149.5, -63.8), (150.5, -67),
                           (148.5, -70.4), (141, -68.8), (134, -65.8)]], closed=True)

nk.emitter("sparkle", (92, -108, 0.4), radius=14)
nk.emitter("sparkle", (130, -88, 0.4), radius=12)
nk.emitter("sparkle", (100, -80, 0.4), radius=9)
nk.emitter("fireflies", (64, -128, 2.5), radius=8)
nk.emitter("fireflies", (155, -70, 3.0), radius=6)
nk.emitter("fireflies", (PX - 8, PY + 8, 20), radius=10)
nk.emitter("bubbles", (80, -95, 0.1), radius=2)
nk.light((92, -49, 3.6), "#ffc477", 1.2, 18)
nk.light((57, -112, 3.8), "#ffc477", 1.0, 16)
nk.light((98, -108, 2.5), "#35e6e0", 1.4, 28)

# ------------------------------------------------------------------ export
mbp = m(0, -3.4, 1.7)
nk.export("lagoon", preview=[
    ((74, -79.5, 4.0), (140, -97, 9.5)),                             # 0 hero: water's edge to falls
    ((62, -86, 2.2), (65.5, -66.5, 4.3)),                            # 1 the Siren's Kiss
    ((101, -83, 7.0), (145, -108, 10.5)),                            # 2 ship and falls
    ((30, -25, 62), (112, -100, 0)),                                 # 3 aerial
    ((118, -82, 7.5), (141, -54, 4.5)),                              # 4 swing ship
    ((99, -56, 4.8), (92, -86, 1.0)),                                # 5 cannon
    ((44, -39, 3.2), (66, -64, 4.5)),                                # 6 entrance
    (tuple(mbp), tuple(m(0.3, 0, 1.2))),                             # 7 chalk board & terrace
    ((65.5, -72.5, 3.6), (135, -104, 7.0)),                          # 8 from the terrace
])
