"""Helpers for build_lagoon.py (Siren's Lagoon): rock, falling water, signs, lanterns, boats, palms.
Everything here only calls nk; nothing is exported from this file on its own."""
import math
import random

import nk
from mathutils import Vector

V = Vector
PI, TAU = math.pi, math.tau
R = random.Random(11)


def facing(yaw):
    return V((math.sin(yaw), -math.cos(yaw), 0))


def frame(cx, cy, yaw, z0=0.0):
    """local (x right, y back, z up) -> world; local -Y is the front, as for every nk yaw."""
    c, s = math.cos(yaw), math.sin(yaw)

    def f(x, y, z=0.0):
        return V((cx + x * c - y * s, cy + x * s + y * c, z0 + z))
    return f


def add2(verts, faces, mat, smooth=False, group=None):
    """Both windings: for thin shells seen from either side (rock skins, cloth, trellis)."""
    nk.add(verts, faces, mat, group, smooth)
    nk.add(verts, [list(reversed(f)) for f in faces], mat, group, smooth)


def glint(p, r=0.07, mat="bulb"):
    p = V(p)
    v = [p + V(d) * r for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    nk.add(v, [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]], mat)


def glints(points, spacing=0.6, r=0.07, mat="bulb"):
    P = [V(p) for p in points]
    carry = 0.0
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        s = carry
        while s < L:
            glint(a.lerp(b, s / L), r, mat)
            s += spacing
        carry = s - L


def sagline(a, b, sag, n=8):
    a, b = V(a), V(b)
    return [a.lerp(b, i / n) - V((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def rope(a, b, sag=0.25, r=0.045, mat="wood_dark"):
    nk.tube(sagline(a, b, sag, 6), r, mat, sides=4)


def lantern(pos, s=1.0, glass="window_warm"):
    """A standing or hanging ship's lantern, pos = base."""
    p = V(pos)
    nk.box((0.34 * s, 0.34 * s, 0.07 * s), p, "wood_dark")
    nk.box((0.24 * s, 0.24 * s, 0.38 * s), p + V((0, 0, 0.07 * s)), glass)
    nk.cyl(0.24 * s, 0.18 * s, p + V((0, 0, 0.45 * s)), "wood_dark", seg=4, r2=0.04 * s)


def post_lantern(x, y, z, h=3.2, glass="window_warm", low=True):
    """The lagoon's own lamp: a tarred post with a lantern at guest eye and one where the captain's ribs arrive."""
    nk.cyl(0.11, h, (x, y, z), "wood_dark", seg=5)
    nk.cyl(0.16, 0.5, (x, y, z), "wood_dark", seg=5, r2=0.11)
    nk.box((0.9, 0.08, 0.08), (x, y, z + h - 0.25), "wood_dark")
    lantern((x + 0.4, y, z + h - 0.95), 0.9, glass)
    if low:
        lantern((x - 0.4, y, z + 1.55), 0.7, "window_warm")
        nk.tube([(x - 0.4, y, z + h - 0.25), (x - 0.4, y, z + 2.05)], 0.015, "wood_dark", sides=3)
    nk.collider_circle(x, y, 0.2, z0=z - 0.8, z1=z + 2.4)


def sign_board(text, x, y, z, yaw, w, h, sub="", style="gold", back="velvet_red"):
    """Scalloped plaque behind a web-rendered sign (the legacy lagoon's board)."""
    f = frame(x, y, yaw)
    hw, hh = w / 2 + 0.28, h / 2 + 0.18
    poly = [(-hw, -hh * 0.7), (-hw * 0.7, -hh), (hw * 0.7, -hh), (hw, -hh * 0.7), (hw * 1.06, 0),
            (hw, hh * 0.7), (hw * 0.55, hh), (hw * 0.2, hh * 1.28), (-hw * 0.2, hh * 1.28),
            (-hw * 0.55, hh), (-hw, hh * 0.7), (-hw * 1.06, 0)]
    nk.extrude(poly, 0.12, f(0, 0.22, z), back, yaw=yaw, rot=(PI / 2, 0, 0))
    nk.tube([f(px, 0.07, z + pz) for px, pz in poly], 0.06, "gold", sides=4, closed=True)
    nk.sign(text, (x, y, z), yaw, w, h, style=style, sub=sub)


def plank_sign(text, x, y, z, yaw, w=2.2, h=0.5, style="wood", sub="", post=0.0):
    """A painted plank: the land book's notices. post > 0 stands it on two tarred posts of that height."""
    f = frame(x, y, yaw)
    nk.box((w + 0.24, 0.07, h + 0.2), f(0, 0.09, z - h / 2 - 0.1), "wood_dark", yaw=yaw)
    if post:
        for s in (-1, 1):
            q = f(s * (w / 2 + 0.05), 0.12, 0)
            nk.cyl(0.06, z + h / 2 + 0.2 - post, (q.x, q.y, post), "wood_dark", seg=6)
    nk.sign(text, (x, y, z), yaw, w, h, style=style, sub=sub)


def stand_billboard(art, x, y, z0, yaw, w, h, z=2.4):
    f = frame(x, y, yaw, z0)
    for s_ in (-1, 1):
        q = f(s_ * (w / 2 + 0.2), 0.12, 0)
        nk.cyl(0.09, z + h / 2 + 0.15, q, "wood_dark", seg=6)
        glint(q + V((0, 0, z + h / 2 + 0.35)), 0.2, "gold")
        nk.collider_circle(q.x, q.y, 0.18, z0=z0 - 0.8, z1=z0 + 2.4)
    nk.box((w + 0.3, 0.1, h + 0.3), f(0, 0.14, z - h / 2 - 0.15), "velvet_red", yaw=yaw)
    glints(sagline(f(-w / 2 - 0.2, 0, z + h / 2 + 0.3), f(w / 2 + 0.2, 0, z + h / 2 + 0.3), 0.12, 4), 0.35, 0.06)
    nk.billboard(art, f(0, 0, z), yaw, w, h)


def blob(pos, r, mat, scale=(1, 1, 1), jit=0.28, seg=7, rings=5):
    """Faceted jittered rock / bush / foam."""
    pos = V(pos)
    verts = [V((0, 0, -r * scale[2]))]
    for j in range(1, rings):
        a = -PI / 2 + PI * j / rings
        for i in range(seg):
            t = (i + 0.5 * (j % 2)) / seg * TAU
            k = 1 + R.uniform(-jit, jit)
            verts.append(V((r * math.cos(a) * math.cos(t) * scale[0] * k, r * math.cos(a) * math.sin(t) * scale[1] * k,
                            r * math.sin(a) * scale[2] * k)))
    verts.append(V((0, 0, r * scale[2])))
    top = len(verts) - 1
    faces = [[0, 1 + (i + 1) % seg, 1 + i] for i in range(seg)]
    for j in range(rings - 2):
        a, b = 1 + j * seg, 1 + (j + 1) * seg
        faces += [[a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i] for i in range(seg)]
    last = 1 + (rings - 2) * seg
    faces += [[last + i, last + (i + 1) % seg, top] for i in range(seg)]
    nk.add([pos + v for v in verts], faces, mat)


def leaf_card(p, r, mat, up=0.0):
    """One leaf or petal: a flat triangle of size r, seen from both sides (2 triangles), at a random turn; up = how
    far its tip hangs (negative) or lifts."""
    p = V(p)
    a = R.uniform(0, TAU)
    d = V((math.cos(a), math.sin(a), 0))
    s_ = V((-d.y, d.x, 0)) * (r * 0.55)
    add2([p - s_, p + s_, p + d * r * 1.3 + V((0, 0, up * r))], [[0, 1, 2]], mat)


def flowers(center, spread, n, mat="lagoon_bougain", r=0.12):
    """A cluster of small petal cards (0.1..0.16 m), never fewer than 36."""
    c = V(center)
    r = min(r, 0.13)
    for _ in range(max(36, n * 2)):
        d = V((R.uniform(-1, 1) * spread[0], R.uniform(-1, 1) * spread[1], R.uniform(-1, 1) * spread[2]))
        leaf_card(c + d, r * R.uniform(0.8, 1.4), mat, R.uniform(-0.6, 0.6))


def vine(p, length, mat="lagoon_bougain", spread=0.22, n=10):
    """A hanging vine: one thin stem and n leaf cards along it (no beads)."""
    p = V(p)
    k = 4
    stem = [p + V((R.uniform(-spread, spread) * 0.5 * (i > 0), R.uniform(-spread, spread) * 0.5 * (i > 0), -length * i / k))
            for i in range(k + 1)]
    nk.tube(stem, 0.02, "leaf", sides=3)
    for i in range(n):
        t = (i + R.random()) / n
        j = min(k - 1, int(t * k))
        q = stem[j].lerp(stem[j + 1], t * k - j)
        leaf_card(q, 0.14 * (1.15 - t * 0.4), mat if R.random() < 0.68 else "leaf", -0.9)


def pennant(x, y, z, length=1.2, hoist=0.8, pole=2.6, mat="velvet_red"):
    """A flagpole on a ridge with a swallow-free crimson pennant (both faces)."""
    nk.cyl(0.05, pole, (x, y, z), "wood_dark", seg=4)
    top = z + pole - 0.1
    a = R.uniform(-0.5, 0.5)
    d = V((math.cos(a), math.sin(a), 0)) * length
    add2([(x, y, top), (x, y, top - hoist), (x + d.x, d.y + y, top - hoist * 0.55)], [[0, 1, 2]], mat)


def lean_to(x, y, z, yaw, w=4.6, d=1.5, h=3.3, seed=0):
    """A net shed leaning on a rock face: (x, y) = the middle of its BACK at the rock, the open front facing yaw.
    Plank back and cheeks, two posts, a shingled lean roof with an overhang, a lit hatch, a shelf, floats and a
    barrel. No collider beyond its own box (the land keeps the street's clear width)."""
    f = frame(x, y, yaw, z)
    hw = w / 2
    nk.box((w, 0.12, h), f(0, -0.06, 0), "wood", yaw=yaw)                                   # back wall
    for sx in (-1, 1):
        nk.box((0.12, d * 0.7, h - 0.35), f(sx * (hw - 0.06), -d * 0.35, 0), "wood", yaw=yaw)     # cheeks
        nk.cyl(0.09, h - 0.75, f(sx * (hw - 0.12), -d + 0.1, 0), "wood_dark", seg=5)               # front posts
    r0, r1 = f(-hw - 0.25, 0.05, h + 0.15), f(hw + 0.25, 0.05, h + 0.15)
    r2, r3 = f(hw + 0.25, -d - 0.45, h - 0.85), f(-hw - 0.25, -d - 0.45, h - 0.85)
    add2([r0, r1, r2, r3], [[0, 1, 2, 3]], "roof_red")
    nk.tube([f(-hw - 0.2, -d - 0.4, h - 0.9), f(hw + 0.2, -d - 0.4, h - 0.9)], 0.07, "wood_dark", sides=4)
    nk.box((1.1, 0.06, 0.8), f(0.9 if seed % 2 else -0.9, -0.15, 1.5), "window_warm", yaw=yaw)   # a lit hatch
    nk.box((w - 0.5, 0.45, 0.06), f(0, -0.3, 0.95), "wood_dark", yaw=yaw)                         # shelf
    for k in range(4):
        glint(f(-hw + 0.6 + k * 0.45, -0.32, 1.12), 0.16, "velvet_red" if k % 2 else "candy_white")   # floats
    net_drape(f(-hw + 0.2, -d + 0.05, h - 0.8), f(hw - 0.2, -d + 0.05, h - 0.8), drop=1.1, cols=6, rows=2)
    lantern(f(hw - 0.5, -d + 0.1, h - 1.35), 0.6, "lagoon_lantern")
    c = f(0, -d / 2, 0)
    nk.collider_box(c.x, c.y, w, d, yaw, z0=z - 1, z1=z + h)


def rockwall(pts, z0, z1, side=1, bulge=0.8, lean=0.06, step=1.5, cap=0.0, cap_rise=0.0, mat="rock", zj=0.3):
    """A faceted rock face along the 2D polyline pts from z0 up to z1 (number, or one per input point).
    It stands on the line and bulges to the LEFT of the direction of travel when side=+1 (right for -1).
    cap = metres of rounded top running back from the crest (rising by cap_rise). Returns the crest points."""
    P = [V((p[0], p[1])) for p in pts]
    tops = list(z1) if isinstance(z1, (list, tuple)) else [z1] * len(P)
    cols = []
    for k in range(len(P) - 1):
        a, b = P[k], P[k + 1]
        n = max(1, int(round((b - a).length / step)))
        for i in range(n):
            cols.append((a.lerp(b, i / n), tops[k] + (tops[k + 1] - tops[k]) * i / n))
    cols.append((P[-1], tops[-1]))
    ph = R.uniform(0, 6)
    grid, nrms = [], []
    dist = 0.0
    for c, (p, zt) in enumerate(cols):
        d = (cols[min(c + 1, len(cols) - 1)][0] - cols[max(c - 1, 0)][0]).normalized()
        if c:
            dist += (p - cols[c - 1][0]).length
        nrm = V((-d.y, d.x)) * side
        zt += R.uniform(-0.45, 0.45) if cap else 0.0
        H = zt - z0
        rows = max(2, int(round(H / 1.35)))
        col = []
        for j in range(rows + 1):
            t = j / rows
            wave = 0.5 + 0.5 * math.sin(dist * 0.55 + ph + t * 2.1) * math.cos(dist * 0.21 + t * 3.3 + ph)
            o = lean * H * (1 - t) + bulge * (0.25 + 0.5 * wave + R.uniform(-0.22, 0.22))
            if j == rows:
                o *= 0.45
            z = z0 + H * t + (R.uniform(-zj, zj) if 0 < j < rows else 0)
            col.append(V((p.x + nrm.x * o, p.y + nrm.y * o, z)))
        grid.append(col)
        nrms.append(nrm)
    for c in range(len(grid) - 1):
        ca, cb = grid[c], grid[c + 1]
        na, nb = len(ca) - 1, len(cb) - 1
        m = max(na, nb)
        for j in range(m):
            a0, a1 = ca[min(na, round(j * na / m))], ca[min(na, round((j + 1) * na / m))]
            b0, b1 = cb[min(nb, round(j * nb / m))], cb[min(nb, round((j + 1) * nb / m))]
            tri = [[0, 1, 2], [0, 2, 3]] if (c + j) % 2 else [[0, 1, 3], [1, 2, 3]]
            add2([a0, b0, b1, a1], tri, mat)
    crest = [g[-1] for g in grid]
    if cap:
        mid = [V((p.x - n.x * cap * 0.4, p.y - n.y * cap * 0.4, p.z + cap_rise + R.uniform(-0.25, 0.35))) for p, n in zip(crest, nrms)]
        back = [V((p.x - n.x * cap, p.y - n.y * cap, p.z + cap_rise * 0.4 + R.uniform(-0.4, 0.3))) for p, n in zip(crest, nrms)]
        for ra, rb in ((crest, mid), (mid, back)):
            for c in range(len(crest) - 1):
                tri = [[0, 1, 2], [0, 2, 3]] if c % 2 else [[0, 1, 3], [1, 2, 3]]
                add2([ra[c], ra[c + 1], rb[c + 1], rb[c]], tri, mat)
        return back
    return crest


def fall(cx, cy, z_top, z_bot, w_top, w_bot, throw, yaw=0.0, cols=10, rows=8, mat="waterfall", wob=0.14):
    """A sheet of falling water whose lip is centred on (cx, cy), facing `yaw`, thrown `throw` metres forward."""
    f = frame(cx, cy, yaw)
    g = []
    for j in range(rows + 1):
        t = j / rows
        hw = (w_top + (w_bot - w_top) * t) / 2
        row = []
        for i in range(cols + 1):
            u = i / cols * 2 - 1
            row.append(f(u * hw, -throw * math.sqrt(t) - wob * math.sin(i * 2.3 + j * 0.7), z_top + (z_bot - z_top) * t * t ** 0.15))
        g.append(row)
    for j in range(rows):
        for i in range(cols):
            nk.add([g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1]], [[0, 1, 2, 3]], mat, smooth=True)


def foam(cx, cy, z, rx, ry, n, r=(0.25, 0.6)):
    for _ in range(n):
        a, k = R.uniform(0, TAU), R.uniform(0.2, 1)
        blob((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k, z), R.uniform(*r), "lagoon_foam", (1.2, 1.2, 0.4), 0.3, 6, 4)


PALM_SEED = [0]


def palm(x, y, z=0.0, h=6.5, lean=None, lights=True, lod=0):
    """A palm: the shared garden kit (asset_garden.palm, lagoon palette), leaning toward `lean` (2D, m)."""
    import asset_garden
    lean = lean if lean is not None else (R.uniform(-1, 1), R.uniform(-1, 1))
    PALM_SEED[0] += 1
    curve = min(1.1, 0.25 + 0.45 * math.hypot(*lean))
    return asset_garden.palm(x, y, z, yaw=yaw_of(lean[0], lean[1]) + PI / 2, height=h, curve=curve, fronds=10,
                             palette="lagoon", seed=PALM_SEED[0], lod=lod)


def palm_v1(x, y, z=0.0, h=6.5, lean=None, lights=True):
    lean = lean if lean is not None else (R.uniform(-1, 1), R.uniform(-1, 1))
    pts = [V((x + lean[0] * (i / 6) ** 2, y + lean[1] * (i / 6) ** 2, z + h * i / 6)) for i in range(7)]
    nk.tube(pts, 0.2, "wood", sides=6)
    top = pts[-1]
    for k in range(9):
        a = k / 9 * TAU + R.uniform(-0.2, 0.2)
        L, rise = R.uniform(2.3, 3.1), R.uniform(0.5, 1.4)
        d = V((math.cos(a), math.sin(a), 0))
        sd = V((-d.y, d.x, 0))
        sp, eL, eR = [], [], []
        for i in range(5):
            t = i / 4
            p = top + d * L * t + V((0, 0, rise * 4 * t * (1 - t) * 0.8 - 1.2 * t * t))
            w = 0.55 * math.sin(PI * min(0.93, t * 0.85 + 0.1))
            sp.append(p)
            eL.append(p + sd * w - V((0, 0, w * 0.5)))
            eR.append(p - sd * w - V((0, 0, w * 0.5)))
        for i in range(4):
            add2([sp[i], sp[i + 1], eL[i + 1], eL[i]], [[0, 1, 2, 3]], "leaf")
            add2([sp[i], eR[i], eR[i + 1], sp[i + 1]], [[0, 1, 2, 3]], "leaf")
    if lights:
        for i in range(14):
            t = i / 14 * 0.9
            j = int(t * 6)
            p = pts[j].lerp(pts[j + 1], t * 6 - j)
            glint(p + V((math.cos(i * 1.7) * 0.24, math.sin(i * 1.7) * 0.24, 0)), 0.045)
    nk.collider_circle(x, y, 0.3, z0=z - 0.8, z1=z + 2.4)


def rowboat(cx, cy, yaw, z, parasol=False, group=None):
    """A rowing boat: the shared kit, asset_ship.rowboat (z = the waterline)."""
    import asset_ship
    return asset_ship.rowboat(cx, cy, z, yaw=yaw, group=group, bench_for_two=parasol, oars="shipped", lantern=True)


def rowboat_v1(cx, cy, yaw, z, parasol=False, group=None):
    """A rowing boat (the Stolen Tide hull); bow toward local -Y; z = the waterline. With group= it is the
    ride's own DYN boat, in three materials only (the ride draws four of them)."""
    f = frame(cx, cy, yaw, z)
    g = group
    plank, seat2, lamp = ("wood_dark", "velvet_red", "gold") if g else ("wood", "velvet_purple", "bulb")
    ys = [-2.4, -2.0, -1.4, -0.6, 0.4, 1.3, 1.9, 2.25]
    bs = [0.06, 0.48, 0.82, 0.98, 0.98, 0.86, 0.68, 0.5]
    hs = [1.12, 0.82, 0.6, 0.52, 0.52, 0.6, 0.74, 0.86]
    secs = [[(-b * 0.94, h), (-b, h * 0.55), (-b * 0.65, -0.05), (0, -0.14), (b * 0.65, -0.05), (b, h * 0.55), (b * 0.94, h)]
            for b, h in zip(bs, hs)]
    for i in range(len(ys) - 1):
        for j in range(6):
            a, b, c_, d = secs[i][j], secs[i + 1][j], secs[i + 1][j + 1], secs[i][j + 1]
            add2([f(a[0], ys[i], a[1]), f(b[0], ys[i + 1], b[1]), f(c_[0], ys[i + 1], c_[1]), f(d[0], ys[i], d[1])],
                 [[0, 1, 2, 3]], "wood_dark" if j in (1, 2, 3, 4) else "velvet_red", group=g)
        add2([f(-bs[i] * 0.72, ys[i], 0.12), f(bs[i] * 0.72, ys[i], 0.12), f(bs[i + 1] * 0.72, ys[i + 1], 0.12),
              f(-bs[i + 1] * 0.72, ys[i + 1], 0.12)], [[0, 1, 2, 3]], plank, group=g)
    add2([f(v, ys[-1], zz) for v, zz in secs[-1]], [list(range(7))], "wood_dark", group=g)
    for s_ in (-1, 1):
        nk.tube([f(s_ * b * 0.95, y, h) for y, b, h in zip(ys, bs, hs)], 0.055, "gold", sides=5, group=g)
    for yy, mat_ in ((-0.75, "velvet_red"), (0.9, seat2)):
        nk.box((1.6, 0.42, 0.12), f(0, yy, 0.36), mat_, yaw=yaw, bevel=0.04, group=g)
    nk.tube([f(0, -2.35, 1.1), f(0, -2.62, 1.5), f(0, -2.45, 1.82), f(0, -2.22, 1.72)], 0.05, "gold", sides=5, group=g)
    nk.sphere(0.13, f(0, -2.22, 1.54), lamp, seg=8, rings=5, group=g)
    if parasol:
        nk.cyl(0.03, 1.75, f(0.55, 1.55, 0.4), "gold", seg=5, group=g)
        nk.cyl(0.85, 0.36, f(0.55, 1.55, 2.0), "velvet_red", seg=10, r2=0.04, caps=False, smooth=False, group=g)


def buoy(x, y, zw, zd):
    """A Broadside of Roses target: a small barrel buoy riding the water, its painted disc at zd."""
    nk.cyl(0.32, 0.75, (x, y, zw - 0.35), "wood", seg=8)
    for zz in (zw - 0.2, zw + 0.25):
        nk.cyl(0.335, 0.06, (x, y, zz), "iron", seg=8)
    nk.cyl(0.04, zd - zw - 0.2, (x, y, zw + 0.4), "wood_dark", seg=5)
    for j, (rr, mat_) in enumerate(((0.32, "velvet_red"), (0.21, "candy_white"), (0.1, "velvet_red"))):
        nk.cyl(rr, 0.03, (x - 0.02 - j * 0.015, y, zd), mat_, seg=10, rot=(0, -PI / 2, 0))
        nk.cyl(rr, 0.03, (x + 0.02 + j * 0.015, y, zd), mat_, seg=10, rot=(0, PI / 2, 0))


def target(x, y, zw, zd, flag="velvet_purple"):
    """A Broadside of Roses target: a float on the water at zw with its painted disc at zd, facing west."""
    nk.torus(0.75, 0.24, (x, y, zw + 0.1), "velvet_red", seg=12, sides=5)
    nk.cyl(0.6, 0.12, (x, y, zw + 0.1), "wood", seg=10)
    nk.cyl(0.07, zd - zw + 0.7, (x, y, zw + 0.2), "wood_dark", seg=6)
    for j, (rr, mat_) in enumerate(((0.62, "velvet_red"), (0.43, "candy_white"), (0.24, "velvet_red"), (0.1, "bulb"))):
        nk.cyl(rr, 0.05, (x - 0.05 - j * 0.025, y, zd), mat_, seg=14, rot=(0, -PI / 2, 0))
        nk.cyl(rr, 0.05, (x + 0.05 + j * 0.025, y, zd), mat_, seg=14, rot=(0, PI / 2, 0))
    nk.torus(0.65, 0.055, (x, y, zd), "gold", seg=14, sides=4, rot=(0, PI / 2, 0))
    add2([(x, y, zd + 0.7), (x, y, zd + 1.25), (x, y + 0.55, zd + 1.0)], [[0, 1, 2]], flag)


def trellis(a, b, z, h=2.6, mat="wood_dark", roses=True):
    """An open diamond trellis between two 2D points, standing on z, with climbing roses."""
    a, b = V((a[0], a[1], z)), V((b[0], b[1], z))
    L = (b - a).length
    up = V((0, 0, 1))
    for p in (a, b):
        nk.cyl(0.07, h + 0.15, p, mat, seg=6)
    nk.tube([a + up * h, b + up * h], 0.05, mat, sides=4)
    nk.tube([a + up * 0.15, b + up * 0.15], 0.04, mat, sides=4)
    H, sp = h - 0.15, 0.55
    k0 = -int(H / sp) - 1
    for k in range(k0, int(L / sp) + 2 - k0):
        for sgn in (1, -1):
            s0 = k * sp
            lo, hi = 0.0, 1.0   # the part of the diagonal that stays between the posts
            for bound, cmp in ((0.0, 1), (L, -1)):
                d = sgn * H
                tt = (bound - s0) / d
                if (d > 0) == (cmp > 0):
                    lo = max(lo, tt)
                else:
                    hi = min(hi, tt)
            if hi - lo < 0.08:
                continue
            p = a.lerp(b, (s0 + sgn * H * lo) / L) + up * (0.15 + H * lo)
            q = a.lerp(b, (s0 + sgn * H * hi) / L) + up * (0.15 + H * hi)
            nk.tube([p, q], 0.018, mat, sides=3)
    if roses:
        for _ in range(int(L * 7)):
            t = R.random()
            p = a.lerp(b, t) + up * R.uniform(0.3, h + 0.2) + V((R.uniform(-0.12, 0.12), R.uniform(-0.12, 0.12), 0))
            glint(p, R.uniform(0.07, 0.14), R.choice(["velvet_red", "velvet_red", "leaf", "leaf", "lagoon_bougain"]))
    yaw = math.atan2(b.x - a.x, -(b.y - a.y)) + PI / 2
    nk.collider_box((a.x + b.x) / 2, (a.y + b.y) / 2, L, 0.25, yaw, z0=z - 0.8, z1=z + h)


def painted_roses(cx, cy, z, w, h, yaw, n=9):
    """Salt-faded roses painted on a wall or hull: flat discs with petals, facing `yaw`."""
    f = frame(cx, cy, yaw)
    for _ in range(n):
        x, zz, r = R.uniform(-w / 2, w / 2), R.uniform(0, h), R.uniform(0.16, 0.34)
        for k, (rr, mat) in enumerate(((r, "velvet_red"), (r * 0.62, "lagoon_bougain"), (r * 0.3, "lagoon_bougain"))):
            nk.cyl(rr, 0.02, f(x, -0.02 - 0.012 * k, z + zz), mat, seg=7, yaw=yaw, rot=(PI / 2, 0, 0), smooth=False)
        nk.tube([f(x, -0.02, z + zz - r), f(x + R.uniform(-0.2, 0.2), -0.02, z + zz - r - R.uniform(0.3, 0.7))], 0.02, "leaf", sides=3)


# =====================================================================================================
# v3 (the sunken harbour): set pieces modelled for this land only. Everything takes world coordinates.
# =====================================================================================================
def yaw_of(dx, dy):
    """nk yaw of something whose front faces the 2D direction (dx, dy)."""
    return math.atan2(dx, -dy)


def collider_seg(a, b, z0, z1, thick=0.35):
    """A thin collider box on the 2D segment a-b, blocking bodies between z0 and z1."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 1e-3:
        return
    nk.collider_box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, thick, L + thick * 0.5, yaw_of(dx, dy), z0=z0, z1=z1)


def collider_line(points, z0, z1, thick=0.35):
    for a, b in zip(points, points[1:]):
        collider_seg(a, b, z0, z1, thick)


def stilt(x, y, z_top, r=0.15, mat="wood_dark", foot=None):
    """A timber pile from the ground (or the lagoon bed) up to z_top."""
    g = nk.terrain_height(x, y)
    z0 = (g if g is not None else z_top - 6) if foot is None else foot
    z0 = min(z0, z_top - 0.2) - 0.4
    nk.cyl(r, z_top - z0, (x, y, z0), mat, seg=6)
    return z0


def stilts_along(points, z_top, spacing=2.6, r=0.15, braces=True, foot=None):
    """Piles at even spacing along a 2D polyline under a deck, X-braced between neighbours."""
    P = nk._resample(points, spacing)
    feet = []
    for x, y in P:
        feet.append(((x, y), stilt(x, y, z_top, r, foot=foot)))
    if braces:
        for ((a, za), (b, zb)) in zip(feet, feet[1:]):
            lo = max(za, zb) + 0.6
            if z_top - lo > 1.6:
                nk.tube([(a[0], a[1], lo), (b[0], b[1], z_top - 0.4)], r * 0.45, "wood_dark", sides=4)
                nk.tube([(b[0], b[1], lo), (a[0], a[1], z_top - 0.4)], r * 0.45, "wood_dark", sides=4)


def plank_deck(poly, z, mat="wood", stilts=True, spacing=2.6, walkable=True, thick=0.25, foot=None):
    """A boardwalk deck (convex 2D outline, counter-clockwise) on piles, with plank seams drawn on top."""
    nk.deck(poly, z, mat, thick=thick, walkable=walkable, side="wood_dark")
    if stilts:
        stilts_along(list(poly) + [poly[0]], z - thick, spacing, foot=foot)


def rope_rail(points, h=1.05, post="wood_dark", rope="lagoon_rope", spacing=1.6, collide=True, z0=None):
    """A harbour rail: tarred posts, a sagging rope at hand height and one at the knee. 3D points."""
    P = [V(p) for p in points]
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        n = max(1, int(round(L / spacing)))
        for k in range(n + 1):
            c = a.lerp(b, k / n)
            nk.cyl(0.07, h + 0.1, c, post, seg=4)
        for k in range(n):
            p, q = a.lerp(b, k / n), a.lerp(b, (k + 1) / n)
            for hh, sag in ((h, 0.12), (h * 0.5, 0.08)):
                nk.tube(sagline(p + V((0, 0, hh)), q + V((0, 0, hh)), sag, 2), 0.028, rope, sides=3)
        if collide:
            lo = min(a.z, b.z) - 0.6 if z0 is None else z0
            collider_seg((a.x, a.y), (b.x, b.y), lo, max(a.z, b.z) + h + 0.6, 0.3)


def rope_bridge(a, b, width=3.0, sag=0.55, plank="wood", rope="lagoon_rope"):
    """A walkable plank bridge slung between two 3D points, with rope hand-lines and end posts.
    Returns z(t) of the deck."""
    a, b = V(a), V(b)
    d = V((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d.normalize()
    s = V((-d.y, d.x, 0)) * (width / 2)

    def z(t):
        return a.z + (b.z - a.z) * t - sag * 4 * t * (1 - t)
    n = max(4, int(L / 0.8))
    yaw = yaw_of(d.x, d.y)
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        p0, p1 = a + d * (L * t0), a + d * (L * t1)
        q = [V((p0.x, p0.y, z(t0))) - s, V((p0.x, p0.y, z(t0))) + s, V((p1.x, p1.y, z(t1))) + s, V((p1.x, p1.y, z(t1))) - s]
        nk.walk(q)
        m = (p0 + p1) / 2
        nk.box((width + 0.1, L / n - 0.07, 0.1), (m.x, m.y, (z(t0) + z(t1)) / 2 - 0.1), plank if k % 3 else "wood_dark", yaw=yaw)
        for sg in (-1, 1):
            e = s * sg * 0.98
            collider_seg((p0.x + e.x, p0.y + e.y), (p1.x + e.x, p1.y + e.y), min(z(t0), z(t1)) - 0.5, max(z(t0), z(t1)) + 1.7)
    for sg in (-1, 1):
        e = s * sg
        under = [V((a.x, a.y, 0)) + d * (L * k / 12) + e * 0.92 for k in range(13)]
        nk.tube([p + V((0, 0, z(k / 12) - 0.12)) for k, p in enumerate(under)], 0.05, rope, sides=4)
        hand = [p + V((0, 0, z(k / 12) + 1.08 + 0.12 * 4 * (k / 12) * (1 - k / 12))) for k, p in enumerate(under)]
        nk.tube(hand, 0.045, rope, sides=4)
        for k in range(1, 12):
            nk.tube([under[k] + V((0, 0, z(k / 12) - 0.1)), hand[k]], 0.016, rope, sides=3)
        for end, zz in ((a, a.z), (b, b.z)):
            p = end + e * 1.08
            nk.cyl(0.17, 2.3, (p.x, p.y, zz - 0.2), "wood_dark", seg=7)
            nk.sphere(0.16, (p.x, p.y, zz + 2.2), "gold", seg=6, rings=4)
            lantern((p.x, p.y, zz + 2.15), 0.7)
            nk.collider_circle(p.x, p.y, 0.25, z0=zz - 0.8, z1=zz + 2.4)
    return z


def timber_stairs(a, b, width=3.0, rails=True, stilts=True, low=None):
    """A flight of plank steps on piles from foot a to head b (3D). low = the floor height under the foot:
    nobody walks under the part with less than 2.6 m of headroom."""
    a, b = V(a), V(b)
    if b.z < a.z:
        a, b = b, a
    nk.stairs(a, b, width, "wood", rise=0.167, solid=False, side="wood")
    d = V((b.x - a.x, b.y - a.y, 0))
    L = d.length
    d.normalize()
    s = V((-d.y, d.x, 0)) * (width / 2 + 0.05)
    for sg in (-1, 1):
        nk.tube([a + s * sg - V((0, 0, 0.25)), b + s * sg - V((0, 0, 0.25))], 0.12, "wood_dark", sides=4)
        if stilts:
            k = 1
            while k * 2.4 < L - 0.5:
                p = a.lerp(b, k * 2.4 / L) + s * sg
                stilt(p.x, p.y, p.z - 0.3, 0.13)
                k += 1
        if rails:
            rope_rail([a + s * sg, b + s * sg], 1.05, spacing=1.5, collide=False)
            lo = (low if low is not None else a.z) - 1.0
            collider_seg((a.x + s.x * sg, a.y + s.y * sg), (b.x + s.x * sg, b.y + s.y * sg), lo, b.z + 1.7, 0.3)
    if low is not None:
        # under the low end: bodies standing on the floor below are kept out where headroom is short
        t0 = min(1.0, 0.6 / max(0.01, b.z - a.z))
        t1 = min(1.0, 2.8 / max(0.01, b.z - a.z))
        if t1 > t0:
            p, q = a.lerp(b, t0), a.lerp(b, t1)
            nk.collider_box((p.x + q.x) / 2, (p.y + q.y) / 2, width, (q - p).to_2d().length, yaw_of(d.x, d.y),
                            z0=low - 1.0, z1=low + 0.5)


def facade_house(x, y, z, yaw, w, d, h, wall="plaster", roof="roof_red", trim="wood_dark", floors=2, bays=3,
                 lean=0.0, stilts_to=None, balcony=False, collide=True, sides=True, roof_h=None, dormer=True, timber=True):
    """A crooked harbour cottage: plastered box, timber trim, steep red roof, lit windows. Front faces yaw.
    stilts_to = height of the ground under it when it stands out on piles. timber: half-timber framing on the
    front, a jettied (corbelled) upper floor and a scalloped crimson eave board."""
    nk.facade(w, h, d, (x, y, z), wall=wall, trim=trim, roof=roof, yaw=yaw, floors=floors, bays=bays,
              window="window_warm", roof_h=2.6 + w * 0.12 if roof_h is None else roof_h, door=True)
    f = frame(x, y, yaw, z)
    if dormer:   # a crooked dormer and a chimney
        nk.box((w * 0.32, d * 0.35, 1.2), f(-w * 0.18 + lean, -d * 0.05, h + 0.6), wall, yaw=yaw)
        nk.gable_roof(w * 0.32, d * 0.35, 0.8, f(-w * 0.18 + lean, -d * 0.05, h + 1.8), roof, yaw=yaw + 0.05, overhang=0.15)
        nk.box((w * 0.18, d * 0.2, 0.55), f(-w * 0.18 + lean, -d * 0.24, h + 0.85), "window_warm", yaw=yaw)
        nk.box((0.6, 0.6, 2.4), f(w * 0.3, d * 0.2, h + 1.2), "brick", yaw=yaw + 0.04)
    if timber:
        fy = -d / 2 - 0.04
        fh = h / max(1, floors)
        for k in range(bays + 1):          # posts between the bays, beams at each floor, braces upstairs
            nk.box((0.16, 0.08, h), f(-w / 2 + k * w / bays, fy, 0), trim, yaw=yaw)
        for j in range(1, floors + 1):
            nk.box((w + (0.5 if j == 1 else 0.1), 0.42 if j == 1 else 0.1, 0.22), f(0, fy - (0.17 if j == 1 else 0), j * fh - 0.11), trim, yaw=yaw)
        for k in range(bays):
            a, b = f(-w / 2 + k * w / bays + 0.1, fy - 0.02, fh + 0.15), f(-w / 2 + (k + 1) * w / bays - 0.1, fy - 0.02, 2 * fh - 0.25)
            if floors > 1:
                nk.tube([a, b] if k % 2 else [V((b.x, b.y, a.z)), V((a.x, a.y, b.z))], 0.06, trim, sides=4)
        for k in range(int(w / 0.5)):      # scalloped eave board
            c = f(-w / 2 + 0.25 + k * 0.5, fy - 0.2, h + 0.1)
            sd = V((math.cos(yaw), math.sin(yaw), 0)) * 0.25
            add2([c - sd, c + sd, c - V((0, 0, 0.3))], [[2, 1, 0]], "lagoon_roof")
    if sides:
        side_windows(x, y, z, yaw, w, d, h, floors)
    if balcony:
        nk.box((w * 0.8, 1.0, 0.15), f(0, -d / 2 - 0.5, h / floors), "wood", yaw=yaw)
        for i in range(7):
            nk.cyl(0.035, 0.9, f(-w * 0.38 + i * w * 0.76 / 6, -d / 2 - 0.95, h / floors + 0.15), "wood_dark", seg=4)
        nk.tube([f(-w * 0.4, -d / 2 - 0.95, h / floors + 1.0), f(w * 0.4, -d / 2 - 0.95, h / floors + 1.0)], 0.04, "wood_dark", sides=4)
        flowers(f(0, -d / 2 - 0.95, h / floors + 1.0), (w * 0.35, 0.1, 0.12), 14, "lagoon_bougain", 0.11)
    if stilts_to is not None:
        for sx in (-0.45, 0.0, 0.45):
            for sy in (-0.45, 0.45):
                p = f(sx * w, sy * d, 0)
                nk.cyl(0.2, z - stilts_to + 0.5, (p.x, p.y, stilts_to - 0.5), "wood_dark", seg=6)
        p, q = f(-0.45 * w, -0.45 * d, 0), f(0.45 * w, -0.45 * d, 0)
        nk.tube([(p.x, p.y, stilts_to + 0.5), (q.x, q.y, z - 0.3)], 0.07, "wood_dark", sides=4)
        nk.tube([(q.x, q.y, stilts_to + 0.5), (p.x, p.y, z - 0.3)], 0.07, "wood_dark", sides=4)
    if collide:
        nk.collider_box(x, y, w, d, yaw, z0=(stilts_to if stilts_to is not None else z) - 1.0, z1=z + h + 2)


def round_tower(x, y, z0, h, r=2.2, mat="stone_castle", cap="marble", banner=True, face=0.0):
    """A round park-wall tower: pale stone drum, gold-capped crenellations, a lit slit window, a crimson banner."""
    nk.cyl(r, h, (x, y, z0), mat, seg=16)
    nk.cyl(r + 0.25, 0.4, (x, y, z0 + h), cap, seg=16)
    for k in range(8):
        a = k / 8 * TAU
        nk.box((0.8, 0.55, 0.7), (x + (r + 0.05) * math.cos(a), y + (r + 0.05) * math.sin(a), z0 + h + 0.4), mat,
               yaw=a + PI / 2)
        nk.box((0.84, 0.6, 0.08), (x + (r + 0.05) * math.cos(a), y + (r + 0.05) * math.sin(a), z0 + h + 1.1), "gold",
               yaw=a + PI / 2)
    nk.cyl(r * 0.75, 1.8, (x, y, z0 + h + 0.4), mat, seg=12)
    nk.cyl(r * 0.95, 2.0, (x, y, z0 + h + 2.2), "roof_red", seg=12, r2=0.05)
    nk.sphere(0.22, (x, y, z0 + h + 4.3), "gold", seg=8, rings=5)
    fx, fy = math.sin(face), -math.cos(face)
    for zz in (z0 + h * 0.45, z0 + h * 0.75):
        nk.box((0.62, 0.2, 1.6), (x + fx * (r - 0.1), y + fy * (r - 0.1), zz - 0.2), "stone_gothic", yaw=face)   # the slit's frame
        nk.box((0.26, 0.2, 1.15), (x + fx * (r - 0.07), y + fy * (r - 0.07), zz), "window_warm", yaw=face)    # set in it, not proud
    for side in ((1, -1) if banner else ()):
        # a 1.2 x 3 m crimson skull banner, on the inner and the outer face of the drum
        gx, gy = fx * side, fy * side
        p = V((x + gx * (r + 0.1), y + gy * (r + 0.1), z0 + h - 0.6))
        sd = V((-gy, gx, 0)) * 0.6
        ban = [p - sd, p + sd, p + sd - V((0, 0, 3.0)), p - V((0, 0, 3.6)), p - sd - V((0, 0, 3.0))]
        nk.add(ban, [[0, 1, 2, 3, 4]], "velvet_red")
        back = V((gx, gy, 0)) * -0.03
        nk.add([v + back for v in ban], [[4, 3, 2, 1, 0]], "velvet_red")
        nk.tube([p - sd * 1.15, p + sd * 1.15], 0.04, "gold", sides=4)
        q = p + V((gx, gy, 0)) * 0.03 - V((0, 0, 1.5))
        nk.sphere(0.28, q, "candy_white", seg=8, rings=5)
        for k in (-1, 1):
            nk.tube([q + sd * 0.45 * k - V((0, 0, 0.5)), q - sd * 0.45 * k - V((0, 0, 0.9))], 0.05, "candy_white", sides=4)
    nk.collider_circle(x, y, r + 0.2, z0=z0 - 1, z1=z0 + h + 1)


def cannon(x, y, z, yaw, s=1.0, deck="marble_dark"):
    """A bronze-banded iron cannon on a red carriage, muzzle facing yaw. Returns the muzzle point."""
    f = frame(x, y, yaw, z)
    for sx in (-1, 1):
        nk.box((0.22 * s, 1.9 * s, 0.6 * s), f(sx * 0.45 * s, 0.1 * s, 0.05 * s), "velvet_red", yaw=yaw, bevel=0.05)
        for yy in (-0.55, 0.7):
            nk.cyl(0.36 * s, 0.16 * s, f(sx * 0.6 * s, yy * s, 0.36 * s), "wood_dark", seg=10, yaw=yaw, rot=(0, sx * PI / 2, 0))
            nk.torus(0.36 * s, 0.045 * s, f(sx * 0.78 * s, yy * s, 0.36 * s), "gold", seg=10, sides=3, yaw=yaw, rot=(0, PI / 2, 0))
    elev = math.radians(14)
    base = f(0, 0.9 * s, 0.82 * s)
    nk.cyl(0.38 * s, 2.7 * s, base, "iron", seg=12, r2=0.27 * s, yaw=yaw, rot=(PI / 2 - elev, 0, 0))
    fw = facing(yaw)
    for dd, rr in ((0.12, 0.4), (1.1, 0.36), (2.6, 0.31)):
        c = base + fw * dd * s * math.cos(elev) + V((0, 0, dd * s * math.sin(elev)))
        nk.torus(rr * s, 0.06 * s, c, "gold", seg=12, sides=4, yaw=yaw, rot=(PI / 2 - elev, 0, 0))
    for i, (dx, dz) in enumerate(((-0.22, 0), (0.22, 0), (0, 0.34))):
        nk.sphere(0.2 * s, f(1.2 * s + dx, 1.4 * s, 0.2 * s + dz), "iron", seg=8, rings=5)
    nk.collider_box(x, y, 1.8 * s, 2.6 * s, yaw, z0=z - 1, z1=z + 2)
    return base + fw * 2.8 * s * math.cos(elev) + V((0, 0, 2.8 * s * math.sin(elev)))


def crane(x, y, z, yaw, h=9.0, reach=6.0):
    """A timber harbour crane: a braced post, a jib leaning out toward yaw, a treadwheel and a cargo net."""
    f = frame(x, y, yaw, z)
    for sx in (-1, 1):
        for sy in (-1, 1):
            nk.tube([f(sx * 1.3, sy * 1.3, 0), f(sx * 0.25, sy * 0.25, h * 0.55)], 0.13, "wood_dark", sides=5)
    nk.box((3.2, 3.2, 0.4), f(0, 0, 0), "stone_gothic", yaw=yaw)
    nk.cyl(0.28, h, f(0, 0, 0.4), "wood", seg=8)
    tip = f(0, -reach, h + 1.6)
    nk.tube([f(0, 0.6, h * 0.45), f(0, 0, h * 0.7), tip], 0.2, "wood", sides=6)
    nk.tube([f(0, 0.8, h + 0.6), tip], 0.05, "lagoon_rope", sides=3)
    nk.tube([f(0, 0.8, h + 0.6), f(0, 1.2, 0.5)], 0.05, "lagoon_rope", sides=3)
    nk.torus(1.4, 0.1, f(0, 1.6, 1.8), "wood_dark", seg=16, sides=4, yaw=yaw + PI / 2, rot=(PI / 2, 0, 0))
    for k in range(8):
        a = k / 8 * TAU
        nk.tube([f(0, 1.6 + 0.0, 1.8), f(0, 1.6 + 1.35 * math.cos(a), 1.8 + 1.35 * math.sin(a))], 0.04, "wood_dark", sides=3)
    hook = tip - V((0, 0, 4.0))
    nk.tube([tip, hook + V((0, 0, 1.2))], 0.03, "lagoon_rope", sides=3)
    for k in range(6):
        a = k / 6 * TAU
        nk.tube([hook + V((0, 0, 1.2)), hook + V((0.7 * math.cos(a), 0.7 * math.sin(a), 0.1))], 0.025, "lagoon_rope", sides=3)
    nk.cyl(0.75, 0.9, hook - V((0, 0, 0.6)), "lagoon_rope", seg=8, r2=0.6, caps=False)
    for dx, dy in ((-0.3, 0.2), (0.3, -0.1), (0.0, 0.0)):
        nk.cyl(0.26, 0.6, hook + V((dx, dy, -0.55)), "wood", seg=8)
    lantern(tip - V((0, 0, 0.6)), 0.8)
    nk.collider_box(x, y, 3.2, 3.2, yaw, z0=z - 1, z1=z + 3)


def net_drape(a, b, drop=1.6, cols=10, rows=4, mat="lagoon_rope"):
    """A fishing net hung from two 3D points, sagging, with cork floats."""
    a, b = V(a), V(b)
    g = []
    for j in range(rows + 1):
        t = j / rows
        row = []
        for i in range(cols + 1):
            u = i / cols
            p = a.lerp(b, u) - V((0, 0, drop * t + 0.6 * 4 * u * (1 - u) * (0.4 + t)))
            row.append(p)
        g.append(row)
    for j in range(rows + 1):
        nk.tube(g[j], 0.014, mat, sides=3)
    for i in range(cols + 1):
        nk.tube([g[j][i] for j in range(rows + 1)], 0.014, mat, sides=3)
    for i in range(0, cols + 1, 2):
        nk.sphere(0.07, g[0][i], "velvet_red", seg=5, rings=3)


def jelly(x, y, z, r=0.5, mat="lagoon_jelly"):
    """A glowing jellyfish hanging under the surface."""
    nk.sphere(r, (x, y, z), mat, seg=10, rings=5, scale=(1, 1, 0.6))
    for k in range(6):
        a = k / 6 * TAU
        p = V((x + r * 0.6 * math.cos(a), y + r * 0.6 * math.sin(a), z - r * 0.2))
        nk.tube([p, p + V((0.1 * math.cos(a * 3), 0.1 * math.sin(a * 2), -r * 1.3)), p + V((0, 0.05, -r * 2.6))],
                0.025, mat, sides=3)


def wreck(cx, cy, z_bed, z_water, yaw, L=12.0, B=3.6):
    """The ribs of a sunken ship standing out of the shallows, a broken mast and a few planks."""
    f = frame(cx, cy, yaw)
    nk.tube([f(0, -L / 2 - 0.8, z_bed + 1.4), f(0, -L / 2, z_bed + 0.6), f(0, L / 2, z_bed + 0.5), f(0, L / 2 + 0.6, z_bed + 2.2)],
            0.3, "wood_dark", sides=6)
    n = 9
    for k in range(n):
        t = k / (n - 1)
        yy = -L / 2 + 0.6 + t * (L - 1.2)
        bb = B * (0.55 + 0.45 * math.sin(PI * (0.15 + 0.7 * t)))
        top = z_water + 1.2 + 1.4 * abs(t - 0.45) + R.uniform(-0.4, 0.6)
        for sg in (-1, 1):
            if R.random() < 0.18:
                top -= 1.3
            pts = []
            for j in range(7):
                u = j / 6
                ang = u * PI * 0.55
                pts.append(f(sg * bb * math.sin(ang) * (1 + 0.12 * u), yy + R.uniform(-0.05, 0.05),
                             z_bed + 0.5 + (top - z_bed - 0.5) * (1 - math.cos(ang)) / (1 - math.cos(PI * 0.55))))
            nk.tube(pts, 0.13 - 0.02 * u, "wood_dark", sides=5)
    for k in range(5):
        y0 = -L / 2 + R.uniform(0, L - 3)
        sg = R.choice((-1, 1))
        nk.tube([f(sg * B * 0.8, y0, z_water + R.uniform(-0.3, 0.5)), f(sg * B * 0.75, y0 + R.uniform(2, 3.5), z_water + R.uniform(-0.4, 0.8))],
                0.09, "wood", sides=4)
    base = f(0.2, -0.5, z_bed + 0.4)
    nk.tube([base, base + V((1.6, 0.8, 7.5))], 0.22, "wood_dark", sides=6)
    nk.tube([base + V((1.0, 0.5, 4.8)), base + V((1.0, 0.5, 4.8)) + facing(yaw + 0.8) * 2.4], 0.1, "wood_dark", sides=4)
    nk.add([base + V((1.6, 0.8, 7.4)), base + V((1.3, 0.6, 5.6)), base + V((2.4, -0.4, 6.0))], [[0, 1, 2]], "lagoon_sail")
    nk.add([base + V((1.6, 0.8, 7.4)), base + V((2.4, -0.4, 6.0)), base + V((1.3, 0.6, 5.6))], [[0, 1, 2]], "lagoon_sail")


def skull(cx, cy, z_jaw, s=1.0, yaw=0.0):
    """The skull carved in the north cliff: a cranium of pale stone with glowing eyes; the falls pour out of
    its open jaw. (cx, cy) = the middle of the face at the cliff line; it faces yaw. Returns the lip point of the
    mouth (where the water leaves it)."""
    f = frame(cx, cy, yaw, z_jaw)
    bone, dark = "lagoon_bone", "black"
    # cranium: a squashed dome pushed into the cliff
    c = f(0, 1.2 * s, 4.2 * s)
    nk.sphere(3.6 * s, c, bone, seg=18, rings=10, scale=(1.0, 0.75, 0.95))
    # cheekbones and the upper jaw
    for sx in (-1, 1):
        nk.sphere(1.3 * s, f(sx * 2.2 * s, -0.9 * s, 2.0 * s), bone, seg=10, rings=6, scale=(1.0, 0.8, 0.8))
    nk.box((5.4 * s, 2.4 * s, 1.0 * s), f(0, -0.6 * s, 1.0 * s), bone, yaw=yaw, bevel=0.25)
    # brow ridge
    nk.box((6.4 * s, 1.0 * s, 0.7 * s), f(0, -1.6 * s, 4.45 * s), bone, yaw=yaw, bevel=0.2)
    # eye sockets with teal fire inside
    for sx in (-1, 1):
        e = f(sx * 1.45 * s, -2.05 * s, 3.4 * s)
        nk.sphere(0.95 * s, e, dark, seg=12, rings=6, scale=(1.0, 0.35, 0.9))
        nk.sphere(0.42 * s, e + facing(yaw) * 0.25 * s, "lagoon_eye", seg=8, rings=5)
    # nose cavity
    nk.add([f(0, -2.2 * s, 2.9 * s), f(-0.45 * s, -1.95 * s, 1.95 * s), f(0.45 * s, -1.95 * s, 1.95 * s)], [[0, 1, 2]], dark)
    # the open mouth: a dark cavern behind a row of teeth, the lower jaw hanging below
    nk.box((4.0 * s, 1.6 * s, 1.5 * s), f(0, -0.9 * s, -0.5 * s), dark, yaw=yaw)
    for k in range(7):
        x = (-1.8 + k * 0.6) * s
        nk.cyl(0.24 * s, 0.75 * s, f(x, -1.75 * s, 0.2 * s), bone, seg=6, r2=0.08 * s, rot=(PI, 0, 0))
        nk.cyl(0.22 * s, 0.55 * s, f(x + 0.3 * s, -1.65 * s, -1.45 * s), bone, seg=6, r2=0.06 * s)
    nk.box((5.0 * s, 2.2 * s, 0.7 * s), f(0, -0.7 * s, -2.1 * s), bone, yaw=yaw, bevel=0.25)
    for sx in (-1, 1):
        nk.box((0.8 * s, 2.0 * s, 2.0 * s), f(sx * 2.35 * s, -0.4 * s, -1.6 * s), bone, yaw=yaw, bevel=0.2)
    # cracks and moss
    for _ in range(18):
        a = R.uniform(-1.2, 1.2)
        p = c + V((math.sin(a) * 3.2 * s, 0, math.cos(a) * 3.2 * s))
        glint(p + facing(yaw) * R.uniform(-0.5, 0.5), R.uniform(0.15, 0.3), "leaf")
    return f(0, -1.6 * s, -0.4 * s)


def lighthouse(x, y, z, h=13.0):
    """The harbour light: a tapering white tower with crimson bands, a gallery, a glowing lantern room, a beam."""
    nk.cyl(3.0, 0.8, (x, y, z), "stone_castle", seg=20)
    nk.lathe([(2.35, 0), (1.75, h)], (x, y, z + 0.8), "marble", seg=20)
    for zz in (h * 0.3, h * 0.62):
        nk.lathe([(2.35 - 0.6 * zz / h + 0.03, zz), (2.35 - 0.6 * (zz + 1.3) / h + 0.03, zz + 1.3)], (x, y, z + 0.8), "velvet_red", seg=20)
    for k, zz in enumerate((2.5, 6.0, 9.5)):
        a = k * 2.1
        r = 2.35 - 0.6 * zz / h
        nk.box((0.5, 0.3, 1.0), (x + r * math.cos(a), y + r * math.sin(a), z + 0.8 + zz), "window_warm", yaw=a + PI / 2)
    top = z + 0.8 + h
    nk.cyl(2.6, 0.3, (x, y, top), "iron", seg=20)
    for k in range(24):
        a = k / 24 * TAU
        nk.cyl(0.04, 1.0, (x + 2.5 * math.cos(a), y + 2.5 * math.sin(a), top + 0.3), "gold", seg=4)
    nk.torus(2.5, 0.05, (x, y, top + 1.3), "gold", seg=24, sides=4)
    nk.cyl(1.35, 2.2, (x, y, top + 0.3), "lagoon_lamp", seg=12)
    for k in range(8):
        a = k / 8 * TAU
        nk.cyl(0.06, 2.2, (x + 1.4 * math.cos(a), y + 1.4 * math.sin(a), top + 0.3), "iron", seg=4)
    nk.cyl(1.7, 1.6, (x, y, top + 2.5), "roof_red", seg=12, r2=0.15)
    nk.sphere(0.3, (x, y, top + 4.2), "gold", seg=8, rings=5)
    nk.cyl(0.04, 1.4, (x, y, top + 4.3), "gold", seg=4)
    return top + 1.4


def beam(p, direction, L=28.0, r0=0.5, r1=3.0, mat="lagoon_beam"):
    """A soft cone of light (a lighthouse sweep frozen in place)."""
    p = V(p)
    d = V(direction).normalized()
    up = V((0, 0, 1)) if abs(d.z) < 0.9 else V((1, 0, 0))
    u = d.cross(up).normalized()
    w = d.cross(u)
    seg = 10
    ring0 = [p + (u * math.cos(i / seg * TAU) + w * math.sin(i / seg * TAU)) * r0 for i in range(seg)]
    ring1 = [p + d * L + (u * math.cos(i / seg * TAU) + w * math.sin(i / seg * TAU)) * r1 for i in range(seg)]
    v = ring0 + ring1
    add2(v, [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)], mat)


def cave_front(x, y, z, yaw, w=4.2, h=3.6, depth=3.0, glow="window_warm"):
    """A shop cut into the cliff: a timber-framed arch, a lit room behind it, a counter across the mouth."""
    f = frame(x, y, yaw, z)
    nk.box((w, depth, 0.1), f(0, depth / 2, 0.0), "plaza_stone", yaw=yaw)
    nk.box((w, 0.2, h), f(0, depth, 0), glow, yaw=yaw)
    for sx in (-1, 1):
        nk.box((0.2, depth, h), f(sx * w / 2, depth / 2, 0), "stone_gothic", yaw=yaw)
    nk.box((w + 0.4, depth, 0.4), f(0, depth / 2, h), "stone_gothic", yaw=yaw)
    nk.arch(w - 0.2, h - (w - 0.2) / 2 - 0.2, 0.3, 0.35, f(0, -0.1, 0), "wood_dark", yaw=yaw, seg=10)
    nk.box((w * 0.8, 0.6, 1.05), f(0, 0.6, 0), "wood", yaw=yaw)
    nk.box((w * 0.84, 0.7, 0.08), f(0, 0.6, 1.05), "wood_dark", yaw=yaw)
    for sx in (-0.3, 0.0, 0.3):
        lantern(f(sx * w, 0.9, 1.13), 0.5)
    for k in range(5):
        nk.box((w * 0.8, 0.3, 0.05), f(0, depth - 0.3, 0.6 + k * 0.55), "wood_dark", yaw=yaw)
    nk.collider_box(*f(0, depth / 2 + 0.3, 0).to_2d(), w, depth, yaw, z0=z - 1, z1=z + h)


class Ship:
    """The Mutiny, moored: a full-rigged three-master with crimson sails. Her waist deck is walkable.
    (cx, cy) = midships at the waterline z_w; bow = 2D direction of the bow."""
    DECK = 2.55          # waist deck above the waterline

    def __init__(self, cx, cy, z_w, bow=(0.0, 1.0)):
        self.C = V((cx, cy, z_w))
        self.A = V((bow[0], bow[1], 0)).normalized()
        self.N = V((-self.A.y, self.A.x, 0))          # port
        self.zw = z_w
        self.deck = z_w + self.DECK

    def S(self, u, v, z):
        return self.C + self.A * u + self.N * v + V((0, 0, z))

    @staticmethod
    def beam(u):
        if u > 2:
            return max(0.18, 3.9 * (1 - ((u - 2) / 9.2) ** 2.2))
        return 3.9 * (1 - 0.3 * (max(0.0, -u - 4) / 7) ** 2)

    @staticmethod
    def sheer(u):
        return 3.1 + 1.5 * max(0.0, -u / 11) ** 2 + 1.7 * max(0.0, u / 11) ** 2

    def section(self, u):
        b, h = self.beam(u), self.sheer(u)
        return [(0, -1.2), (b * 0.55, -0.9), (b * 0.9, 0.0), (b * 1.04, 1.4), (b * 1.02, 2.2), (b * 0.94, h)]

    def hull_v(self, u, z):
        pr = self.section(u)
        for (v0, z0), (v1, z1) in zip(pr, pr[1:]):
            if z0 <= z <= z1:
                return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
        return pr[-1][0]

    def build(self, gangway_u=-1.0, gangway_side=-1):
        S, sec = self.S, self.section
        US = [-11 + i for i in range(23)]
        for ua, ub in zip(US, US[1:]):
            pa, pb = sec(ua), sec(ub)
            for j in range(len(pa) - 1):
                for s_ in (1, -1):
                    q = [S(ua, s_ * pa[j][0], pa[j][1]), S(ub, s_ * pb[j][0], pb[j][1]),
                         S(ub, s_ * pb[j + 1][0], pb[j + 1][1]), S(ua, s_ * pa[j + 1][0], pa[j + 1][1])]
                    if s_ < 0:
                        q.reverse()
                    nk.add(q, [[0, 1, 2, 3]], "wood_dark" if j not in (2, 4) else ("wood" if j == 2 else "velvet_red"))
                    # inner face of the bulwark
                    if j == len(pa) - 2:
                        nk.add(list(reversed(q)), [[0, 1, 2, 3]], "wood")
        for u, flip in ((-11, False), (11, True)):
            pr = sec(u)
            ring = [S(u, v, z) for v, z in pr] + [S(u, -v, z) for v, z in pr[::-1]]
            nk.add(ring if flip else ring[::-1], [list(range(len(ring)))], "wood_dark")
        # waist deck: flat and walkable between the castles
        U0, U1 = -5.5, 7.0
        du = [U0 + (U1 - U0) * k / 10 for k in range(11)]
        for ua, ub in zip(du, du[1:]):
            va, vb = self.hull_v(ua, self.DECK) - 0.05, self.hull_v(ub, self.DECK) - 0.05
            q = [S(ua, -va, self.DECK), S(ub, -vb, self.DECK), S(ub, vb, self.DECK), S(ua, va, self.DECK)]
            nk.add(q, [[0, 1, 2, 3]], "wood")
            wa, wb = va - 0.4, vb - 0.4
            nk.walk([S(ua, -wa, self.DECK), S(ub, -wb, self.DECK), S(ub, wb, self.DECK), S(ua, wa, self.DECK)])
        for k in range(1, 12):           # deck seams
            v = -3.0 + k * 0.5
            nk.tube([S(U0, v, self.DECK + 0.01), S(U1, v, self.DECK + 0.01)], 0.012, "wood_dark", sides=3)
        # bulwark colliders (a gap for the gangway) and the castle fronts
        for s_ in (1, -1):
            pts = [S(u, s_ * (self.hull_v(u, self.DECK) - 0.1), 0) for u in du]
            for a, b, ua in zip(pts, pts[1:], du):
                if s_ == gangway_side and abs(ua + 0.6 - gangway_u) < 2.0:
                    continue
                collider_seg((a.x, a.y), (b.x, b.y), self.deck - 0.6, self.deck + 1.8, 0.3)
        for u in (U0, U1):
            a, b = S(u, -3.8, 0), S(u, 3.8, 0)
            collider_seg((a.x, a.y), (b.x, b.y), self.deck - 0.6, self.deck + 2.5, 0.4)
        # sterncastle and forecastle
        for u0, u1, z0, z1, kw in ((-11.1, U0, self.DECK, self.DECK + 2.0, 0.93), (-11.2, -8.2, self.DECK + 2.0, self.DECK + 3.7, 0.84),
                                   (U1, 10.6, self.DECK, self.DECK + 1.7, 0.95)):
            us = [u0 + (u1 - u0) * i / 5 for i in range(6)]
            for ua, ub in zip(us, us[1:]):
                for s_ in (1, -1):
                    q = [S(ua, s_ * self.beam(ua) * kw, z0), S(ub, s_ * self.beam(ub) * kw, z0),
                         S(ub, s_ * self.beam(ub) * kw, z1), S(ua, s_ * self.beam(ua) * kw, z1)]
                    nk.add(q if s_ > 0 else q[::-1], [[0, 1, 2, 3]], "wood_dark")
                nk.add([S(ua, -self.beam(ua) * kw, z1), S(ub, -self.beam(ub) * kw, z1),
                        S(ub, self.beam(ub) * kw, z1), S(ua, self.beam(ua) * kw, z1)], [[0, 1, 2, 3]], "wood")
            for u, inward in ((u0, -1), (u1, 1)):
                q = [S(u, -self.beam(u) * kw, z0), S(u, self.beam(u) * kw, z0), S(u, self.beam(u) * kw, z1), S(u, -self.beam(u) * kw, z1)]
                add2(q, [[0, 1, 2, 3]], "wood_dark")
            for s_ in (1, -1):
                nk.tube([S(u, s_ * (self.beam(u) * kw + 0.04), z1) for u in us], 0.12, "gold", sides=4)
                nk.tube([S(u, s_ * self.beam(u) * kw, z1 + 0.85) for u in us], 0.07, "gold", sides=4)
                for u in us:
                    nk.cyl(0.06, 0.85, S(u, s_ * self.beam(u) * kw, z1), "wood", seg=5)
                glints([S(u, s_ * (self.beam(u) * kw + 0.1), z1 - 0.25) for u in us], 0.7, 0.1)
                u = u0 + 0.8
                while u < u1 - 0.5:
                    nrm = self.N * s_
                    yw = yaw_of(nrm.x, nrm.y)
                    p = S(u, s_ * (self.beam(u) * kw + 0.03), z0 + 0.45)
                    nk.box((0.6, 0.06, 1.0), p, "window_warm", yaw=yw)
                    nk.box((0.75, 0.08, 0.1), p + V((0, 0, 1.02)), "gold", yaw=yw)
                    u += 1.25
        # the castle fronts facing the waist: doors and lit windows
        for u, yw in ((U0, yaw_of(self.A.x, self.A.y)), (U1, yaw_of(-self.A.x, -self.A.y))):
            for v in (-2.0, 0.0, 2.0):
                p = S(u + (0.04 if u == U0 else -0.04), v, self.DECK + 0.2)
                nk.box((0.9 if v else 1.2, 0.06, 1.3 if v else 1.7), p, "window_warm" if v else "wood", yaw=yw)
        # stern gallery windows
        yb = yaw_of(-self.A.x, -self.A.y)
        for i in range(-2, 3):
            p = S(-11.08, i * 0.95, self.DECK + 0.4)
            nk.box((0.65, 0.06, 1.2), p, "window_warm", yaw=yb)
            p = S(-11.25, i * 0.85, self.DECK + 2.4)
            nk.box((0.6, 0.06, 1.0), p, "window_warm", yaw=yb)
        for s_ in (-1, 0, 1):
            lantern(S(-11.4, s_ * 2.0, self.DECK + 4.4), 1.4)
        # gun ports along the hull, gold mouldings
        for s_ in (1, -1):
            nrm = self.N * s_
            yw = yaw_of(nrm.x, nrm.y)
            for k in range(9):
                u = -7.0 + k * 1.75
                p = S(u, s_ * (self.hull_v(u, 1.0) + 0.04), 0.75)
                nk.box((0.6, 0.06, 0.55), p, "window_warm" if k % 2 else "black", yaw=yw)
            for zz, rr in ((0.0, 0.09), (1.4, 0.1), (2.2, 0.12)):
                nk.tube([S(u, s_ * (self.hull_v(u, zz) + 0.05), zz) for u in US], rr, "gold", sides=4)
            for u in US[1:-1]:
                if s_ != gangway_side or abs(u - gangway_u) > 1.5:
                    nk.cyl(0.06, 0.7, S(u, s_ * (self.section(u)[-1][0] - 0.05), self.sheer(u)), "wood", seg=5)
            nk.tube([S(u, s_ * (self.section(u)[-1][0] - 0.05), self.sheer(u) + 0.7) for u in US], 0.07, "wood", sides=4)
            glints([S(u, s_ * (self.section(u)[-1][0] + 0.1), self.sheer(u) + 0.2) for u in US], 0.8, 0.1)
        # figurehead and bowsprit
        tip = S(16.0, 0, self.sheer(11) + 2.8)
        nk.tube([S(9.5, 0, self.sheer(9.5)), tip], 0.18, "wood", sides=6)
        nk.tube([S(10.9, 0, 1.2), S(11.8, 0, 2.2), S(12.3, 0, 3.3), S(12.2, 0, 4.1)], 0.3, "gold", sides=6)
        nk.sphere(0.36, S(12.3, 0, 4.45), "gold", seg=8, rings=5)
        self.tip = tip
        # masts, yards, crimson sails
        phi = math.radians(62)
        YD = (self.N * math.cos(phi) + self.A * math.sin(phi)).normalized()
        BELLY = V((-YD.y, YD.x, 0))
        if BELLY.dot(self.A) < 0:
            BELLY = -BELLY
        self.YD, self.BELLY = YD, BELLY
        masts = ((-5.2, 18.0), (0.6, 22.0), (6.4, 18.8))
        for u, top in masts:
            base = S(u, 0, self.DECK)
            nk.cyl(0.34, top - self.DECK, base, "wood", seg=8, r2=0.12)
            nk.collider_circle(base.x, base.y, 0.45, z0=self.deck - 0.6, z1=self.deck + 2.5)
            c = S(u, 0, 0)
            courses = [(top * 0.55, self.DECK + 3.4, top * 0.40, 1.5), (top * 0.78, top * 0.57, top * 0.31, 1.15),
                       (top * 0.95, top * 0.80, top * 0.22, 0.8)]
            for zt, zb, w, bel in courses:
                nk.tube([c - YD * (w / 2 + 0.3) + V((0, 0, zt + 0.15)), c + BELLY * 0.3 + V((0, 0, zt + 0.15)),
                         c + YD * (w / 2 + 0.3) + V((0, 0, zt + 0.15))], 0.11, "wood", sides=5)
                for s_ in (-1, 1):
                    glint(c + YD * s_ * (w / 2 + 0.35) + V((0, 0, zt - 0.1)), 0.14)
                self.sail(c + BELLY * 0.25, zt, zb, w, w * 1.12, bel)
            nk.cyl(0.75, 0.55, S(u, 0, top * 0.56), "wood_dark", seg=8, r2=0.9, caps=False)
            nk.torus(0.9, 0.06, S(u, 0, top * 0.56 + 0.55), "gold", seg=10, sides=3)
            for s_ in (1, -1):
                for d_ in (-1.6, -0.5, 0.6):
                    nk.tube([S(u, 0, top * 0.56), S(u + d_, s_ * self.section(u + d_)[-1][0], self.sheer(u + d_) + 0.5)], 0.025, "iron", sides=3)
            pen = S(u, 0, top)
            nk.add([pen, pen + V((0, 0, 0.8)), pen - self.A * 3.0 + V((0, 0, 0.3))], [[0, 1, 2], [0, 2, 1]], "velvet_red")
            glint(pen + V((0, 0, 1.0)), 0.16)
        # the skull and bones on the main course, both faces
        mc = S(0.6, 0, 0) + BELLY * 1.9
        for sg in (1, -1):
            q = mc + BELLY * 0.05 * sg + V((0, 0, (22.0 * 0.55 + self.DECK + 3.4) / 2 + 0.2))
            nk.sphere(0.75, q, "candy_white", seg=10, rings=6, scale=(1, 0.25, 1))
            for k in (-1, 1):
                nk.tube([q + YD * 1.2 * k - V((0, 0, 1.3)), q - YD * 1.2 * k - V((0, 0, 0.6))], 0.13, "candy_white", sides=4)
            for k in (-1, 1):
                nk.sphere(0.2, q + YD * 0.3 * k + BELLY * 0.1 * sg + V((0, 0, 0.05)), "black", seg=6, rings=4)
        stay = [S(-11, 0, self.sheer(-11) + 3.9), S(-5.2, 0, 18.0), S(0.6, 0, 22.0), S(6.4, 0, 18.8), tip]
        nk.tube(stay, 0.025, "iron", sides=3)
        glints(stay, 0.9, 0.075)
        add2([S(7.0, 0.05, 16.5), tip + V((0, 0, 0.1)), S(8.8, 0.4, 7.6)], [[0, 1, 2]], "lagoon_sail")
        add2([S(6.9, 0.05, 12.8), S(13.0, 0.1, self.sheer(11) + 1.4), S(8.0, 0.4, 6.4)], [[0, 1, 2]], "lagoon_sail")
        add2([S(-5.4, 0, 12.6), S(-10.6, 0.1, 10.6), S(-9.8, 0.4, 7.6), S(-5.4, 0.1, 7.0)], [[0, 1, 2, 3]], "lagoon_sail")
        # the black flag at the main truck
        fp = S(0.6, 0, 22.2)
        fa = -self.A
        nk.cyl(0.07, 2.2, fp - V((0, 0, 0.4)), "wood", seg=5)
        add2([fp + V((0, 0, 1.6)), fp + fa * 2.8 + V((0, 0, 1.4)), fp + fa * 2.7 + V((0, 0, 0.0)), fp + V((0, 0, 0.15))],
             [[0, 1, 2, 3]], "black")
        nk.tube([S(9.6, 2.3, 3.6), S(10.8, 3.4, 1.4), S(11.6, 4.0, -0.4)], 0.07, "iron", sides=4)
        return self

    def sail(self, c, z_top, z_bot, w_top, w_bot, belly):
        YD, BELLY = self.YD, self.BELLY
        cols, rows = 8, 5
        g = []
        for j in range(rows + 1):
            t = j / rows
            z = z_top + (z_bot - z_top) * t
            w = w_top + (w_bot - w_top) * t
            row = []
            for i in range(cols + 1):
                u = i / cols * 2 - 1
                bulge = belly * (1 - u * u * 0.7) * math.sin(PI * (0.12 + 0.76 * t))
                lift = 0.3 * (1 - u * u) if j == rows else 0
                row.append(c + YD * (u * w / 2) + BELLY * bulge + V((0, 0, z + lift)))
            g.append(row)
        for j in range(rows):
            for i in range(cols):
                add2([g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1]], [[0, 1, 2, 3]], "lagoon_sail", smooth=True)
        for j in (0, rows):
            nk.tube([q + BELLY * 0.04 for q in g[j]], 0.035, "lagoon_rope", sides=3)


def ladder(a, b, w=0.55, mat="wood_dark"):
    """A ladder from a to b (3D, foot to top)."""
    a, b = V(a), V(b)
    d = b - a
    s = d.cross(V((0, 0, 1)))
    s = (s.normalized() if s.length > 1e-6 else V((1, 0, 0))) * (w / 2)
    for sg in (-1, 1):
        nk.tube([a + s * sg, b + s * sg], 0.045, mat, sides=4)
    n = max(2, int(d.length / 0.32))
    for k in range(1, n):
        p = a.lerp(b, k / n)
        nk.tube([p - s, p + s], 0.03, mat, sides=3)


def lobster_pots(x, y, z, n=3):
    for k in range(n):
        p = V((x + (k % 2) * 0.7 + R.uniform(-0.1, 0.1), y + (k // 2) * 0.6, z + (0.55 if k == 2 else 0)))
        nk.cyl(0.32, 0.5, p, "lagoon_rope", seg=8, r2=0.26, caps=True, smooth=False)
        nk.torus(0.32, 0.03, p + V((0, 0, 0.25)), "wood_dark", seg=8, sides=3)


def drying_net(x, y, z, yaw, L=3.2, h=2.3):
    f = frame(x, y, yaw, z)
    for sx in (-1, 1):
        nk.cyl(0.07, h, f(sx * L / 2, 0, 0), "wood_dark", seg=5)
    net_drape(f(-L / 2, 0, h - 0.05), f(L / 2, 0, h - 0.05), 1.3, 8, 3)
    nk.collider_box(x, y, L, 0.4, yaw, z0=z - 1, z1=z + 2)


def barrel_stack(x, y, z, yaw=0.0):
    f = frame(x, y, yaw, z)
    for dx in (-0.42, 0.42):
        nk.cyl(0.4, 0.95, f(dx, 0, 0), "wood", seg=10, r2=0.4)
        for zz in (0.15, 0.8):
            nk.torus(0.41, 0.03, f(dx, 0, zz), "iron", seg=10, sides=3)
    nk.cyl(0.4, 0.95, f(0, 0, 0.95), "wood", seg=10)
    nk.torus(0.41, 0.03, f(0, 0, 1.75), "iron", seg=10, sides=3)
    nk.box((0.9, 0.7, 0.6), f(0.1, 0.85, 0), "wood_dark", yaw=yaw + 0.2, bevel=0.03)
    nk.collider_box(*f(0, 0.3, 0).to_2d(), 1.8, 1.6, yaw, z0=z - 1, z1=z + 2)


# ======================================================================= v4: the basin as mesh
# Stand-ins for the shared kits being built (asset_rock.cliff / cave_mouth, asset_ship.wreck): every use in the
# land goes through ONE function here, so swapping the real kit in is a one-line change.
from mathutils.geometry import tessellate_polygon  # noqa: E402


def catmull(points, closed=False, n=4, jit=0.0, rng=None):
    """Catmull-Rom through 2D points, n samples per span; jit = random sideways wobble (m) on new points."""
    P = [V((p[0], p[1])) for p in points]
    rng = rng or R
    m = len(P)
    out = []
    spans = m if closed else m - 1
    for i in range(spans):
        p0 = P[(i - 1) % m] if closed or i > 0 else P[0]
        p1, p2 = P[i], P[(i + 1) % m]
        p3 = P[(i + 2) % m] if closed or i + 2 < m else P[-1]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            if jit and k:
                d = (p2 - p1)
                if d.length > 1e-6:
                    q = q + V((-d.y, d.x)).normalized() * rng.uniform(-jit, jit)
            out.append((q.x, q.y))
    if not closed:
        out.append((P[-1].x, P[-1].y))
    return out


def resample(points, step):
    return [tuple(p) for p in nk._resample([tuple(p) for p in points], step)]


def normals_left(points):
    """Unit normals to the LEFT of the direction of travel, one per point (2D)."""
    P = [V((p[0], p[1])) for p in points]
    out = []
    for i in range(len(P)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        d = (b - a)
        d = d.normalized() if d.length > 1e-9 else V((1, 0))
        out.append(V((-d.y, d.x)))
    return out


def offset(points, dist):
    """The polyline moved dist to its LEFT (negative = right)."""
    return [(p[0] + n.x * dist, p[1] + n.y * dist) for p, n in zip(points, normals_left(points))]


def poly_area(loop):
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1]))


def inside_poly(loop, x, y):
    c = False
    for i in range(len(loop)):
        (x1, y1), (x2, y2) = loop[i], loop[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def flat(loop, z, mat, walk=True, holes=(), lift=0.0):
    """A flat surface of any outline (concave allowed, holes allowed), as triangles facing up. walk=True
    registers each triangle as walkable at z. Returns the triangles (3D)."""
    loops = [[V((p[0], p[1], z + lift)) for p in loop]] + [[V((p[0], p[1], z + lift)) for p in h] for h in holes]
    flatpts = [p for lp_ in loops for p in lp_]
    tris = []
    for t in tessellate_polygon(loops):
        a, b, c = (flatpts[i] for i in t)
        if (b - a).cross(c - a).z < 0:
            b, c = c, b
        if (b - a).cross(c - a).length < 1e-6:
            continue
        nk.add([a, b, c], [[0, 1, 2]], mat)
        if walk:
            nk.walk([(a.x, a.y, z), (b.x, b.y, z), (c.x, c.y, z)])
        tris.append((a, b, c))
    return tris


def _quad(pts, mat, normal):
    """One quad, wound so that its front faces `normal`."""
    a, b, c = pts[0], pts[1], pts[2]
    if (b - a).cross(c - a).dot(normal) < 0:
        pts = pts[::-1]
    nk.add(pts, [[0, 1, 2, 3]], mat)


def stairs(a, b, width, mat="plaza_stone", rise=0.17, side=None, cheek=None, cheek_h=0.9):
    """nk.stairs with two differences: the tread of a step is the step's own top (nk draws a block whose top face
    lies 2 mm under a second tread, the two fight at any distance), and the walkers' ramp runs through the middle of
    the treads (nk's runs through their front edges: feet stood one rise, 17 cm, in the stone at the back)."""
    a, b, d, s, L = nk._span(a, b, width)
    if b.z < a.z:
        a, b = b, a
        d, s = -d, -s
    n = max(1, int(round((b.z - a.z) / rise)))
    run, h = L / n, (b.z - a.z) / n
    foot = min(nk.terrain_height(a.x, a.y) or a.z, a.z) - 0.3
    sm = mat if side is None else side
    sn = s.normalized()
    for i in range(n):
        f = a + d * (run * i)
        z1 = a.z + h * (i + 1)
        zr = foot if i == 0 else z1 - h
        _quad([V((f.x, f.y, z1)) + s * k + d * (run * m) for k, m in ((1, 0), (-1, 0), (-1, 1), (1, 1))], mat, V((0, 0, 1)))
        _quad([V((f.x, f.y, zz)) + s * k for k, zz in ((1, zr), (-1, zr), (-1, z1), (1, z1))], sm, -d)
        if not cheek:
            for k in (1, -1):
                e0, e1 = V((f.x, f.y, foot)) + s * k, V((f.x, f.y, foot)) + s * k + d * run
                _quad([e0, e1, e1 + V((0, 0, z1 - foot)), e0 + V((0, 0, z1 - foot))], sm, sn * k)
    f = a + d * L
    _quad([V((f.x, f.y, foot)) + s * k + V((0, 0, zz)) for k, zz in ((1, 0), (-1, 0), (-1, b.z - foot), (1, b.z - foot))], sm, d)
    up = V((0, 0, h / 2))
    nk.walk([a - s + up, a + s + up, b + s + up, b - s + up])
    if cheek:
        for k in (-1, 1):
            p, q = a + s * k * (1 + 0.14 / (width / 2)), b + s * k * (1 + 0.14 / (width / 2))
            nk._wall_seg(p, q, 0.28, foot, foot, p.z + cheek_h + h, q.z + cheek_h, cheek)
            m = (p + q) / 2
            nk.collider_box(m.x, m.y, 0.3, L, math.atan2(d.x, -d.y) + math.pi, z0=a.z - 0.5, z1=b.z + cheek_h + 0.6)
    return n


def _orient(quad, out):
    """Wind a quad so its normal points along the 2D direction out."""
    a, b, c = quad[0], quad[1], quad[2]
    n = (b - a).cross(c - a)
    if n.x * out.x + n.y * out.y < 0:
        return [quad[0], quad[3], quad[2], quad[1]]
    return quad


ROCK_PALETTE = dict(name="lagoon_dusk", base="#1b1622", mid="#3f3550", top="#7d6f86", moss="#3b5a3a",
                    dressed="#5a4e66", mortar="#17121d")
ROCK_KIT = dict(strata_thickness=1.1, strata_dip=0.06, ledges=0.3, ledge_depth=1.0, relief=1.0, cracks=0.5, moss=0.35,
                talus=0.9, vines=0.0)


def cliff(path, ztop, zbot, seed=1, lod=1, openings=(), full=False, kit=None, **kw):
    """A rock face on the 2D polyline `path` facing the RIGHT of travel, from zbot up to ztop (numbers or
    callables (x, y) -> z): the shared kit, asset_rock.cliff, in the lagoon palette. Returns ledge anchors
    [(x, y, z, normal)] (or the kit's whole result with full=True)."""
    import asset_rock
    zb = zbot if callable(zbot) else (lambda x, y, v=zbot: v)
    zt = ztop if callable(ztop) else (lambda x, y, v=ztop: v)
    occlude = kw.pop("occlude", True)
    for k in ("bands", "step", "relief", "cleft", "cap", "mats", "lean", "ledges"):
        kw.pop(k, None)
    opts = dict(ROCK_KIT)
    opts.update(kit or {})
    opts.update(kw)
    r = asset_rock.cliff([tuple(p[:2]) for p in path], height=lambda x, y: max(0.0, zt(x, y) - zb(x, y)), z0=zb,
                         side="right", seed=seed, palette=ROCK_PALETTE, lod=lod, openings=list(openings), occlude=occlude,
                         **opts)
    if full:
        return r
    return [(l_["pos"][0], l_["pos"][1], l_["pos"][2], V((l_["normal"][0], l_["normal"][1]))) for l_ in r["ledges"]]


def cliff_v1(path, ztop, zbot, seed=1, bands=None, step=1.3, relief=1.4, cleft=(5.0, 8.0), cap=1.1, mats=("rock", "lagoon_rock"),
          lean=0.35, ledges=True, occlude=True):
    """A fractured rock face standing on the 2D polyline `path`, its face turned to the RIGHT of the direction of
    travel. ztop / zbot: numbers or callables (x, y) -> z. Built from stacked strata bands, each stepped 0.5 to
    `relief` m in or out from the line, cut by vertical clefts every cleft[0]..cleft[1] m, flat-shaded; a cap runs
    `cap` m back from the crest (under the ground above). Returns ledge anchors [(x, y, z, out_vec)] for dressing.
    (Stand-in for asset_rock.cliff.)"""
    rng = random.Random(seed)
    P = resample(path, step)
    if len(P) < 2:
        return []
    N = [-n for n in normals_left(P)]                     # the open side
    zt = [ztop(*p) if callable(ztop) else ztop for p in P]
    zb = [zbot(*p) if callable(zbot) else zbot for p in P]
    H = max(t - b for t, b in zip(zt, zb))
    B = bands or max(1, min(5, int(round(H / 3.2))))
    # clefts: positions along the path where the face folds back
    L = sum(math.dist(a, b) for a, b in zip(P, P[1:]))
    cuts, s = [], rng.uniform(*cleft) * 0.5
    while s < L:
        cuts.append(s)
        s += rng.uniform(*cleft)
    acc = [0.0]
    for a, b in zip(P, P[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    dip = [max([0.0] + [max(0.0, 1.0 - abs(acc[i] - c) / 1.1) * rng.uniform(0.7, 1.3) for c in cuts]) for i in range(len(P))]
    # per band: a base step in/out and a low-frequency wobble
    base = [rng.uniform(-relief, relief) * (0.5 if b == 0 else 1.0) for b in range(B)]
    ph = [rng.uniform(0, TAU) for _ in range(B)]
    anchors = []
    rows = []                                       # rows of (bottom ring, top ring) per band, each a list of 3D points
    for b in range(B):
        bot, top = [], []
        for i, (p, n) in enumerate(zip(P, N)):
            f0, f1 = b / B, (b + 1) / B
            z0 = zb[i] + (zt[i] - zb[i]) * f0 + (rng.uniform(-0.35, 0.35) if 0 < b else -0.2)
            z1 = zb[i] + (zt[i] - zb[i]) * f1 + (rng.uniform(-0.35, 0.35) if b < B - 1 else 0.0)
            o = base[b] + 0.45 * math.sin(acc[i] / 3.1 + ph[b]) + rng.uniform(-0.22, 0.22) - dip[i] * 1.3
            ob = o + lean * (1 if b == 0 else 0.6) + rng.uniform(-0.15, 0.15)
            bot.append(V((p[0] + n.x * ob, p[1] + n.y * ob, z0)))
            top.append(V((p[0] + n.x * o, p[1] + n.y * o, z1)))
        rows.append((bot, top))
    # faces: each band's face (two triangles per span, split at a jittered mid row for facets)
    for b, (bot, top) in enumerate(rows):
        mat = mats[b % len(mats)]
        for i in range(len(P) - 1):
            out = N[i]
            m0 = bot[i].lerp(top[i], 0.5) + V((out.x, out.y, 0)) * rng.uniform(-0.25, 0.35)
            m1 = bot[i + 1].lerp(top[i + 1], 0.5) + V((out.x, out.y, 0)) * rng.uniform(-0.25, 0.35)
            for q in ([bot[i], bot[i + 1], m1, m0], [m0, m1, top[i + 1], top[i]]):
                q = _orient(q, out)
                nk.add(q, [[0, 1, 2], [0, 2, 3]], mat)
        # the shelf or overhang joining this band's top to the next band's bottom
        if b < B - 1:
            nb = rows[b + 1][0]
            for i in range(len(P) - 1):
                q = [top[i], top[i + 1], nb[i + 1], nb[i]]
                up = (q[1] - q[0]).cross(q[3] - q[0])
                if up.z < 0:
                    q = [q[0], q[3], q[2], q[1]]
                nk.add(q, [[0, 1, 2], [0, 2, 3]], "lagoon_rock" if b % 2 else "rock")
            if ledges:
                for i in range(1, len(P) - 1, 3):
                    shelf = (top[i] - nb[i])
                    w = shelf.x * N[i].x + shelf.y * N[i].y
                    if w > 0.35:
                        c = (top[i] + nb[i]) / 2
                        anchors.append((c.x, c.y, max(top[i].z, nb[i].z), N[i]))
    # cap: from the crest back under the ground above
    top = rows[-1][1]
    for i in range(len(P) - 1):
        back = [V((P[k][0] - N[k].x * cap, P[k][1] - N[k].y * cap, zt[k] - 0.06)) for k in (i, i + 1)]
        q = [top[i], top[i + 1], back[1], back[0]]
        if (q[1] - q[0]).cross(q[3] - q[0]).z < 0:
            q = [q[0], q[3], q[2], q[1]]
        nk.add(q, [[0, 1, 2], [0, 2, 3]], "rock")
    if occlude and H >= 3.0:
        for a, b, za, zb2 in ((P[0], P[-1], min(zb), min(zt)),):
            pass
        seg = 12.0
        k0 = 0
        while k0 < len(P) - 1:
            k1 = min(len(P) - 1, k0 + max(1, int(seg / step)))
            z0, z1 = max(zb[k0], zb[k1]), min(zt[k0], zt[k1])
            if z1 - z0 >= 3.0:
                nk.occluder(P[k0], P[k1], z0 + 0.3, z1 - 0.3)
            k0 = k1
    return anchors


def masonry(path, ztop, zbot, mat="stone_castle", thick=0.9, arches=0.0, cap="plaza_stone", seed=3):
    """A dressed harbour wall on the 2D path, its face to the RIGHT of travel, with blind arches every `arches` m."""
    P = resample(path, 4.0) if len(path) > 1 else path
    N = [-n for n in normals_left(P)]
    for i in range(len(P) - 1):
        a, b = V(P[i]), V(P[i + 1])
        zt0 = ztop(*P[i]) if callable(ztop) else ztop
        zt1 = ztop(*P[i + 1]) if callable(ztop) else ztop
        zb0 = zbot(*P[i]) if callable(zbot) else zbot
        n = (N[i] + N[i + 1]).normalized()
        c0, c1 = a - n * thick / 2, b - n * thick / 2
        wseg((c0.x, c0.y), (c1.x, c1.y), thick, zb0, zb0, zt0 - 0.03, zt1 - 0.03, mat)   # under the cap and the paving's plane
        wseg((a.x - n.x * 0.1, a.y - n.y * 0.1), (b.x - n.x * 0.1, b.y - n.y * 0.1), 0.4, zt0 - 0.25, zt1 - 0.25,
                     zt0 + 0.02, zt1 + 0.02, cap)
    if arches:
        Q = resample(path, arches)
        NQ = [-n for n in normals_left(Q)]
        for p, n in list(zip(Q, NQ))[1:-1]:
            z0 = zbot(*p) if callable(zbot) else zbot
            zt = ztop(*p) if callable(ztop) else ztop
            if zt - z0 < 3.5:
                continue
            yaw = yaw_of(n.x, n.y)
            nk.arch(2.0, min(2.4, zt - z0 - 2.0), 0.25, 0.3, (p[0] + n.x * 0.02, p[1] + n.y * 0.02, z0), "stone_gothic", yaw=yaw, seg=10)
            nk.box((2.0, 0.1, min(2.4, zt - z0 - 2.0) + 1.0), (p[0] - n.x * 0.02, p[1] - n.y * 0.02, z0), "black", yaw=yaw)


def skull_mouth(cx, y_face, z0, w=12.0, h=14.0, relief=5.0, res=0.24, seed=7):
    """The skull carved in the cliff (stand-in for asset_rock.cave_mouth(skull=True)): a relief w wide, h tall,
    up to `relief` m proud of the cliff line y_face (it faces south, -Y), chin at z0. Weathered grey-green rock,
    deep eye sockets with a teal glow far inside, a cave mouth 6 m wide and 4 m high whose lower lip is where
    the falls leave. Returns {"lip": ((x, y, z), (x, y, z)), "mouth": (x0, x1, z0, z1), "crown": z}."""
    rng = random.Random(seed)
    hw = w / 2
    zc = z0 + h * 0.6                                     # middle of the cranium
    mz0, mz1 = z0 + h * 0.25, z0 + h * 0.25 + 4.0          # the mouth
    mw = 3.0
    ez, ex, er = z0 + h * 0.66, w * 0.21, w * 0.14          # eyes

    def depth(x, z):
        u, v = x / hw, (z - zc) / (h * 0.42)
        dome = 1 - u * u * (1.0 if z > zc else 1.25) - v * v
        if z < zc:                                         # narrower jaw below the cheeks
            jaw = 1 - (x / (hw * (0.62 + 0.3 * (z - z0) / (zc - z0)))) ** 2 - ((z - zc) / (zc - z0 + 0.3)) ** 2
            dome = min(dome, jaw)
        if dome <= 0:
            return 0.0
        d = relief * math.sqrt(dome)
        for sx in (-1, 1):                                 # sockets: deep bowls
            r = math.hypot((x - sx * ex) / er, (z - ez) / (er * 1.05))
            if r < 1:
                d -= relief * 0.85 * math.sqrt(1 - r * r)
            # cheekbones
            r2 = math.hypot((x - sx * w * 0.3) / (w * 0.12), (z - (ez - h * 0.15)) / (h * 0.07))
            if r2 < 1:
                d += 0.6 * (1 - r2 * r2)
        # brow ridge
        if abs(z - (ez + er * 1.05)) < 0.5 and abs(x) < w * 0.42:
            d += 0.35 * (1 - abs(z - (ez + er * 1.05)) / 0.5)
        # nose: an inverted heart
        nz = ez - er * 1.25
        if nz - 1.8 < z < nz + 0.3 and abs(x) < 0.75 * (z - (nz - 1.8)) / 2.1 + 0.15:
            d -= relief * 0.55
        # mouth cave
        if mz0 < z < mz1 and abs(x) < mw:
            d = min(d, 0.25)
        # cracks
        for k in range(5):
            cxk = math.sin(k * 2.3 + 1.0) * hw * 0.6
            if abs(x - cxk - (z - zc) * 0.3 * math.cos(k)) < 0.09 and z > ez:
                d -= 0.3
        return max(0.0, d) + rng.uniform(-0.06, 0.06) * (d > 0.3)

    nx, nz_ = int(w / res) + 1, int(h / res) + 1
    G = [[None] * nx for _ in range(nz_)]
    for j in range(nz_):
        z = z0 + j * res
        for i in range(nx):
            x = -hw + i * res
            G[j][i] = V((cx + x, y_face - depth(x, z), z))
    for j in range(nz_ - 1):
        for i in range(nx - 1):
            q = [G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]]
            dd = [y_face - p.y for p in q]
            if max(dd) < 0.02:
                continue
            xm, zm = sum(p.x for p in q) / 4 - cx, sum(p.z for p in q) / 4
            if mz0 < zm < mz1 and abs(xm) < mw - 0.1:
                mat = "lagoon_skull_dark"
            elif min(dd) < relief * 0.45 and any(math.hypot((xm - sx * ex) / er, (zm - ez) / er) < 1.0 for sx in (-1, 1)):
                mat = "lagoon_skull_dark"
            elif (q[3] - q[0]).cross(q[1] - q[0]).z > 0.04 * res * res * 25 and zm > zc:
                mat = "lagoon_moss"
            else:
                mat = "lagoon_skull"
            nk.add(q, [[0, 3, 2], [0, 2, 1]], mat)
    # glow deep in the sockets, behind the face of the bowl
    for sx in (-1, 1):
        nk.sphere(er * 0.42, (cx + sx * ex, y_face - relief * 0.12, ez), "lagoon_eye", seg=10, rings=6, scale=(1, 0.4, 1))
    # teeth: upper row hangs from the top of the mouth, lower row stands on the lip
    lip_y = y_face - relief * 0.82
    for k in range(7):
        x = -mw + 0.45 + k * (2 * mw - 0.9) / 6
        nk.cyl(0.36, 1.1, (cx + x, lip_y + 0.4, mz1 + 0.05), "lagoon_bone", seg=6, r2=0.08, rot=(PI, 0, 0), smooth=False)
        if k % 2:
            nk.cyl(0.3, 0.7, (cx + x, lip_y + 0.5, mz0 - 0.05), "lagoon_bone", seg=6, r2=0.06, smooth=False)
    # the mouth goes back into the cliff: a dark throat
    nk.box((2 * mw, 3.5, mz1 - mz0), (cx, y_face + 1.5, mz0), "lagoon_skull_dark")
    return {"lip": ((cx - mw + 0.3, lip_y, mz0), (cx + mw - 0.3, lip_y, mz0)), "mouth": (cx - mw, cx + mw, mz0, mz1),
            "crown": z0 + h, "face": y_face, "relief": relief}


def grotto(x0, x1, y_mouth, y_back, z_floor, z_ceil, seed=5):
    """A rock vault behind the falls, open to the south, closed overhead and at the sides (all faces inward)."""
    rng = random.Random(seed)
    nxs = max(3, int((x1 - x0) / 1.0))
    nys = max(3, int((y_mouth - y_back) / 1.0))
    # ceiling, a shallow vault facing down
    G = []
    for j in range(nys + 1):
        y = y_mouth - (y_mouth - y_back) * j / nys
        row = []
        for i in range(nxs + 1):
            x = x0 + (x1 - x0) * i / nxs
            u = (i / nxs - 0.5) * 2
            row.append(V((x, y, z_ceil + 1.2 * (1 - u * u) + rng.uniform(-0.25, 0.25))))
        G.append(row)
    for j in range(nys):
        for i in range(nxs):
            nk.add([G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]], [[0, 1, 2], [0, 2, 3]], "lagoon_rock")
    # side walls and back wall facing in
    for xs, sgn in ((x0, 1), (x1, -1)):
        pts = [V((xs + rng.uniform(-0.3, 0.3) * sgn, y_mouth - (y_mouth - y_back) * k / nys, 0)) for k in range(nys + 1)]
        for k in range(nys):
            a, b = pts[k], pts[k + 1]
            q = [V((a.x, a.y, z_floor - 4)), V((b.x, b.y, z_floor - 4)), V((b.x, b.y, z_ceil + 0.3)), V((a.x, a.y, z_ceil + 0.3))]
            nk.add(_orient(q, V((sgn, 0, 0))), [[0, 1, 2], [0, 2, 3]], "rock")
    q = [V((x0, y_back, z_floor - 4)), V((x1, y_back, z_floor - 4)), V((x1, y_back, z_ceil + 1.5)), V((x0, y_back, z_ceil + 1.5))]
    nk.add(_orient(q, V((0, -1, 0))), [[0, 1, 2], [0, 2, 3]], "rock")
    # stalactites
    for k in range(int((x1 - x0) * (y_mouth - y_back) / 3)):
        x, y = rng.uniform(x0 + 0.6, x1 - 0.6), rng.uniform(y_back + 0.5, y_mouth - 0.5)
        L = rng.uniform(0.6, 1.8)
        nk.cyl(rng.uniform(0.15, 0.3), L, (x, y, z_ceil + 0.4 - L), "lagoon_rock", seg=5, r2=0.02, rot=(PI, 0, 0), smooth=False)


def crag_top(outline, z, mat="plaza_stone"):
    return flat(outline, z, mat)


def wreck_hull(cx, cy, z_bed, z_water, yaw, L=14.0, B=3.8):
    """Stand-in for asset_ship.wreck: a half-sunk hull on rocks, a stem post, 9 pairs of 0.3 m ribs, a little
    planking left, a broken mast with a rag of sail."""
    f = frame(cx, cy, yaw)
    for k in range(9):
        blob(f(R.uniform(-B, B), R.uniform(-L / 2, L / 2), z_bed + 0.6), R.uniform(0.8, 1.6), "rock", (1.2, 1.0, 0.8), 0.3, 6, 4)
    wreck(cx, cy, z_bed + 1.0, z_water, yaw, L, B)
    nk.tube([f(0, L / 2 - 0.4, z_bed + 1.2), f(0, L / 2 + 0.4, z_water + 2.6), f(0, L / 2 + 0.9, z_water + 3.4)], 0.2, "wood_dark", sides=6)
    for sg in (-1, 1):
        for k in range(3):
            y0 = -L / 2 + 1.5 + k * 1.1
            a, b = f(sg * B * 0.88, y0, z_water - 0.4 + k * 0.45), f(sg * B * 0.82, y0 + 4.5, z_water - 0.1 + k * 0.45)
            nk.tube([a, b], 0.12, "wood", sides=4)


def beam_mark(pos, yaw, pitch=-0.12, length=60.0, angle=0.16, color="#ffe9b0", sweep=0.35, id="lighthouse"):
    """The lighthouse beam as a BEAM mark for the lighting runtime (docs/light/AUTHORING.md): no geometry."""
    nk.mark("BEAM", id, tuple(pos), yaw, pitch=pitch, length=length, angle=angle, color=color, sweep=sweep)


def side_windows(x, y, z, yaw, w, d, h, floors=2, glass="window_warm", trim="wood_dark"):
    """Windows, shutters and timbering on the sides and back of a facade box (so no face is blank)."""
    f = frame(x, y, yaw, z)
    fh = h / floors
    for side, (lx, ly, span, ang) in enumerate(((w / 2, 0, d, yaw - PI / 2), (-w / 2, 0, d, yaw + PI / 2), (0, d / 2, w, yaw + PI))):
        n = max(1, int(span / 2.2))
        for fl in range(floors):
            zz = fl * fh + fh * 0.3
            for k in range(n):
                t = -span / 2 + span * (k + 0.5) / n
                if side < 2:
                    p = f(lx + (0.06 if lx > 0 else -0.06), t, zz)
                else:
                    p = f(t, ly + 0.06, zz)
                nk.box((min(1.0, span / n * 0.5), 0.1, fh * 0.45), p, glass, yaw=ang)
                for sx in (-1, 1):
                    off = facing(ang + PI / 2) * sx * (min(1.0, span / n * 0.5) / 2 + 0.22)
                    nk.box((0.36, 0.08, fh * 0.45), p + off, "velvet_red" if (k + fl) % 2 else "wood_dark", yaw=ang)
            # a timber band at each floor
            if side < 2:
                c = f(lx + (0.05 if lx > 0 else -0.05), 0, fl * fh + fh - 0.1)
            else:
                c = f(0, ly + 0.05, fl * fh + fh - 0.1)
            nk.box((span, 0.08, 0.16), c, trim, yaw=ang)


def wseg(p, q, thick, zb0, zb1, zt0, zt1, mat, group=None):
    """nk._wall_seg taking 2D or 3D end points."""
    nk._wall_seg((p[0], p[1], 0.0), (q[0], q[1], 0.0), thick, zb0, zb1, zt0, zt1, mat, group)


# ------------------------------------------------------------------ asset_shanty (the pirate-port kit) in the land
KIT = dict(tris=0, items=0, lanterns=0, doors=[], seats=0)


def kit_register(info, pool_every=4, walk=True, colliders=True, bulbs=True, door_pool=True, keep=None):
    """Register everything an asset_shanty call returned (the kit writes geometry only): every collider box and
    prop box (with their height ranges), every walk polygon (decks, landings, sloped stair quads), the bulb rows as
    nklight bulbs, a glow at every modelled lantern and a real pool of light at every `pool_every`-th, a pool in
    front of every mascot door. keep(collider) -> False drops a collider (where the land opens a rail).
    Doors are collected in KIT["doors"] (quay furniture keeps clear of them). Returns info."""
    import nklight as L
    if colliders:
        for c in list(info.get("colliders", [])) + list(info.get("props", [])):
            if keep is not None and not keep(c):
                continue
            z0, z1 = (c[5], c[6]) if len(c) > 6 else (None, None)
            nk.collider_box(c[0], c[1], max(c[2], 0.2), max(c[3], 0.2), c[4], z0=z0, z1=z1)
    if walk:
        for poly in info.get("walk", []):
            if len(poly) > 2:
                zs = [q[2] for q in poly if len(q) > 2]
                # a flight's ramp runs through the treads' middle: the kit's runs through their front edges
                up = 0.085 if zs and max(zs) - min(zs) > 0.6 else 0.0
                nk.walk([(q[0], q[1], q[2] + up) if len(q) > 2 else tuple(q) for q in poly])
    if bulbs:
        for row in info.get("bulb_rows", []):
            if len(row) > 1:
                L.bulbs([tuple(q) for q in row], spacing=0.6, color="#ffcf7a", size=0.3, sag=0.25)
    for i, q in enumerate(info.get("lanterns", [])):
        L.glow(tuple(q), "#ffb45a", size=0.7, intensity=0.9)
        if pool_every and i % pool_every == 0:
            L.pool((q[0], q[1], q[2] - 0.3), r=3.2, color="#ffc477", intensity=0.45)
    for d in info.get("doors", []):
        KIT["doors"].append(d)
        if door_pool:
            f = facing(d["yaw"])
            q = d["pos"]
            L.pool((q[0] + f.x * 1.0, q[1] + f.y * 1.0, q[2] + 2.2), r=2.6, color="#ffb45a", intensity=0.5)
    KIT["tris"] += info.get("tris", 0)
    KIT["items"] += len(info.get("items", [])) or 1
    KIT["lanterns"] += len(info.get("lanterns", []))
    return info


def near_door(x, y, r=2.2):
    """True within r metres of a registered kit door (lamps, bollards and props stay off the thresholds)."""
    return any(math.hypot(x - d["pos"][0], y - d["pos"][1]) < r for d in KIT["doors"])
