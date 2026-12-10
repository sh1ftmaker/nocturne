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
    nk.box((0.22 * s, 0.22 * s, 0.36 * s), p + V((0, 0, 0.07 * s)), glass)
    for dx in (-0.14, 0.14):
        for dy in (-0.14, 0.14):
            nk.box((0.035 * s, 0.035 * s, 0.42 * s), p + V((dx * s, dy * s, 0.06 * s)), "gold")
    nk.cyl(0.24 * s, 0.18 * s, p + V((0, 0, 0.45 * s)), "wood_dark", seg=4, r2=0.04 * s)
    glint(p + V((0, 0, 0.68 * s)), 0.05 * s, "gold")


def post_lantern(x, y, z, h=3.2, glass="window_warm", low=True):
    """The lagoon's own lamp: a tarred post with a lantern at guest eye and one where the captain's ribs arrive."""
    nk.cyl(0.11, h, (x, y, z), "wood_dark", seg=7)
    nk.cyl(0.16, 0.5, (x, y, z), "wood_dark", seg=7, r2=0.11)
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


def flowers(center, spread, n, mat="lagoon_bougain", r=0.12):
    c = V(center)
    for _ in range(n):
        d = V((R.uniform(-1, 1) * spread[0], R.uniform(-1, 1) * spread[1], R.uniform(-1, 1) * spread[2]))
        glint(c + d, r * R.uniform(0.7, 1.35), mat)


def vine(p, length, mat="lagoon_bougain", spread=0.22, n=14):
    p = V(p)
    for i in range(n):
        t = i / n
        q = p + V((R.uniform(-spread, spread) * (1 - t * 0.5), R.uniform(-spread, spread) * (1 - t * 0.5), -t * length))
        glint(q, 0.13 * (1 - t * 0.4), mat if R.random() < 0.68 else "leaf")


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


def palm(x, y, z=0.0, h=6.5, lean=None, lights=True):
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
