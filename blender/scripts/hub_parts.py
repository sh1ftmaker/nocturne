"""hub_parts: new geometry for The Promise (build_hub.py).

Everything here is modelled for the remodel sheet docs/maps/codex/hub.png: the gilded gatehouse with its two
round towers, arched walls (gates, arcades, the canal's blind arches), the slim clock tower on the plaza, the
lantern boats on the canal, waterfalls from the north bank, crenellated park walls, parasols, a garden fountain
and the small set dressing that nk does not have. Coordinates are Blender's (x east, y north, z up).
"""
import math

import nk
import nkmat
from mathutils import Matrix, Vector

PI, TAU = math.pi, math.tau
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0

# hub materials (one accent: amber)
SAND = nk.mat_def("hub_sandstone", "#c9a58a", 0.55, 0.0)            # warm paving of the Row and the plaza
SAND_DARK = nk.mat_def("hub_sandstone_dark", "#8a6a62", 0.6, 0.0)   # kerbs, steps' nosings, bands
BRASS = nk.mat_def("hub_brass", "#d9a24a", 0.3, 1.0)                # brass set into the floor
AMBER = nk.mat_def("hub_amber_glow", "#ffb347", 0.4, 0.0, "#ff9a1f", 4.0)
SLATE = nkmat.get("slate", variant="grey")                                                # tower cones (grey slate)
DOOR = "window_warm"                                                # lit doorways and passages (one shared glow name)
CANAL_BED = "stone_castle"                                          # the canal floor is paved in the wall ashlar

WALL = nkmat.get("ashlar", land="hub", variant="light", scale=0.9, wear=0.15)   # town walls: pale grey-cream ashlar in 0.9 m blocks; houses keep STONE
WALL_DARK = "brick"


def facing(yaw):
    return Vector((math.sin(yaw), -math.cos(yaw), 0))


def frame(cx, cy, cz, yaw):
    """F(lx, ly, lz): local -> world, local -y = the front (yaw)."""
    M = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Z")
    return lambda lx, ly, lz=0.0: M @ Vector((lx, ly, lz))


def yaw_to(src, dst):
    return math.atan2(dst[0] - src[0], -(dst[1] - src[1]))


# ------------------------------------------------------------------ small pieces
def lantern(pos, s=1.0, glass="bulb"):
    x, y, z = pos
    nk.cyl(0.22 * s, 0.1 * s, (x, y, z), "gold", seg=8)
    nk.cyl(0.17 * s, 0.42 * s, (x, y, z + 0.1 * s), glass, seg=6, r2=0.24 * s, caps=False)
    nk.cyl(0.34 * s, 0.3 * s, (x, y, z + 0.52 * s), "gold", seg=8, r2=0.04)
    nk.sphere(0.07 * s, (x, y, z + 0.88 * s), "gold", seg=6, rings=4)


def bulbs(points, spacing=0.45, r=0.07, mat="bulb", pattern="steady", sag=0.0, color="#ffcf7a"):
    """A row of bulbs along a polyline: a BULBS mark (nklight), never geometry."""
    import nklight
    pts = [tuple(p) for p in points]
    if len(pts) < 2:
        return
    nklight.bulbs(pts, spacing=spacing, color=color, pattern=pattern, size=max(0.25, r * 5), sag=sag)


def pier(x, y, z, h, w=1.2, mat="marble", lamp=1.3, light=None):
    """A square gate pier with a gold cap and a lantern."""
    nk.box((w, w, h), (x, y, z), mat, bevel=0.06)
    nk.box((w + 0.2, w + 0.2, 0.18), (x, y, z + h), "gold", bevel=0.04)
    if lamp:
        lantern((x, y, z + h + 0.18), lamp)
    if light:
        nk.light((x, y, z + h + 1.0), light, 0.9, 12)


def banner(pos, yaw, w=1.3, h=3.6, cloth="velvet_red", trim="gold"):
    """A hanging banner with a pointed foot and a gold rod, flat against a wall facing yaw."""
    F = frame(pos[0], pos[1], pos[2], yaw)
    pts = [F(-w / 2, -0.02, 0), F(w / 2, -0.02, 0), F(w / 2, -0.02, -h), F(0, -0.02, -h - w * 0.45), F(-w / 2, -0.02, -h)]
    nk.add(pts, [[4, 3, 2, 1, 0]], cloth)
    nk.tube([F(-w / 2 - 0.12, -0.06, 0.02), F(w / 2 + 0.12, -0.06, 0.02)], 0.05, trim, sides=6)
    nk.add([F(-0.18, -0.03, -h * 0.35), F(0.18, -0.03, -h * 0.35), F(0.18, -0.03, -h * 0.35 - 0.5),
            F(0, -0.03, -h * 0.35 - 0.7), F(-0.18, -0.03, -h * 0.35 - 0.5)], [[4, 3, 2, 1, 0]], trim)


def star(pos, yaw, r, mat, depth=0.08, points=5):
    F = frame(pos[0], pos[1], pos[2], yaw)
    outer = []
    for k in range(points * 2):
        a = PI / 2 + k * PI / points
        rr = r if k % 2 == 0 else r * 0.45
        outer.append((rr * math.cos(a), rr * math.sin(a)))
    n = len(outer)
    v = [F(x, -depth / 2, z) for x, z in outer] + [F(x, depth / 2, z) for x, z in outer] + [F(0, -depth, 0), F(0, depth, 0)]
    f = [[i, (i + 1) % n, 2 * n] for i in range(n)] + [[n + (i + 1) % n, n + i, 2 * n + 1] for i in range(n)]
    f += [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
    nk.add(v, f, mat)


def crenels(a, b, z, h=0.9, mat=WALL, cap="marble", step=1.9, thick=0.62, zb=None):
    """Merlons along a wall top from a to b (2D) standing at z (or zb(t) for a sloping top)."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    L = (b - a).length
    if L < 1.0:
        return
    d = (b - a).normalized()
    yaw = math.atan2(d.x, -d.y) + PI / 2
    n = max(1, int(L / step))
    for k in range(n):
        t = (k + 0.5) / n
        p = a.lerp(b, t)
        zz = zb(t) if zb else z
        nk.box((step * 0.52, thick, h), (p.x, p.y, zz), mat, yaw=yaw)
        if cap:
            nk.box((step * 0.52 + 0.12, thick + 0.12, 0.1), (p.x, p.y, zz + h), cap, yaw=yaw)


# ------------------------------------------------------------------ arched walls
def head(r, seg=10, point=0.0):
    """The head of an arch of half-span r as [(x, z)] from x = -r to x = +r (z above the springing).
    point = 0: a semicircle; point > 0: a two-centred pointed (gothic) arch whose arcs have radius r * (1 + point)."""
    if point <= 0:
        return [(r * math.cos(PI - PI * i / seg), r * math.sin(PI * i / seg)) for i in range(seg + 1)]
    R = r * (1 + point)
    c = r - R                                  # centre of the right-hand arc (left of the axis)
    top = math.sqrt(R * R - c * c)
    half = seg // 2
    right = []
    a0, a1 = math.atan2(top, -c), 0.0          # from the apex down to the springing
    for i in range(half + 1):
        a = a0 + (a1 - a0) * i / half
        right.append((c + R * math.cos(a), R * math.sin(a)))
    left = [(-x, z) for x, z in reversed(right)]
    return left[:-1] + right


def arch_panel(pos, yaw, w, spring, mat, seg=10, point=0.0, both=False):
    """A flat arch-headed panel (lit doorway, window) standing at pos (bottom centre), facing yaw."""
    F = frame(pos[0], pos[1], pos[2], yaw)
    pts = [F(-w / 2, 0, 0), F(w / 2, 0, 0)] + [F(x, 0, spring + z) for x, z in reversed(head(w / 2, seg, point))]
    nk.add(pts, [list(range(len(pts)))], mat)
    if both:
        nk.add(pts, [list(range(len(pts)))[::-1]], mat)


def arched_wall(a, b, z0, h, depth, openings, mat, soffit=None, seg=16, collide=True, trim=None, back=True,
                glow=None, point=0.0, glow_back=None):
    """A straight wall from a to b (2D, the centre line), base z0, height h, thickness depth, pierced by round-headed
    openings [(u, width, spring)] (u = distance of the opening's centre from a, spring = height above z0 where
    the semicircle starts). Proper faces both sides, soffits, jambs, ends and a top. trim = material of a thin
    arch ring on both faces. glow = material of a lit panel set back in each opening (blind arches, doors).
    Returns the wall's yaw (the side facing that yaw is the 'front' = left of a->b... see facing())."""
    A, B = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    L = (B - A).length
    d = (B - A).normalized()
    n = Vector((-d.y, d.x, 0)) * (depth / 2)   # left of a->b
    yaw = math.atan2(-n.x, n.y)                # the face on the left side looks along -n ... keep both
    ops = sorted(openings)
    # breakpoints along u with the top of the hole (None = solid)
    cols = []   # (u, hole_top or None)
    u = 0.0
    for (uc, w, spring) in ops:
        r = w / 2
        cols.append((max(0.0, uc - r), None))
        for hx, hz in head(r, seg, point):
            cols.append((uc + hx, spring + hz))
    cols.append((L, None))

    def P(uu, side, z):
        q = A + d * uu + n * side
        return Vector((q.x, q.y, z0 + z))
    # faces: walk the breakpoints; between consecutive points either a full slab (solid) or above the arch
    prev_u, prev_top = 0.0, None
    spans = []
    k = 0
    pts = [(0.0, None)] + cols
    for i in range(len(pts) - 1):
        u0, t0 = pts[i]
        u1, t1 = pts[i + 1]
        if u1 - u0 < 1e-5:
            continue
        lo0 = 0.0 if t0 is None or t1 is None else t0
        lo1 = 0.0 if t0 is None or t1 is None else t1
        spans.append((u0, u1, lo0, lo1))
    for u0, u1, lo0, lo1 in spans:
        for side in (-1, 1):
            if side < 0 or back:
                v = [P(u0, side, lo0), P(u1, side, lo1), P(u1, side, h), P(u0, side, h)]
                nk.add(v if side < 0 else v[::-1], [[0, 1, 2, 3]], mat)
        # top
        nk.add([P(u0, -1, h), P(u1, -1, h), P(u1, 1, h), P(u0, 1, h)], [[0, 1, 2, 3]], mat)
        if lo0 > 0 or lo1 > 0:   # soffit under the arch
            nk.add([P(u0, -1, lo0), P(u0, 1, lo0), P(u1, 1, lo1), P(u1, -1, lo1)], [[0, 1, 2, 3]], soffit or mat)
        else:                    # bottom (hidden mostly)
            pass
    # jambs and ends
    for (uc, w, spring) in ops:
        for uu, sgn in ((uc - w / 2, 1), (uc + w / 2, -1)):
            v = [P(uu, -1, 0), P(uu, 1, 0), P(uu, 1, spring), P(uu, -1, spring)]
            nk.add(v if sgn > 0 else v[::-1], [[0, 1, 2, 3]], soffit or mat)
        if trim:
            r = w / 2
            for side in (-1, 1):
                ring = [P(uc + hx, side * 1.04, spring + hz) for hx, hz in head(r + 0.12, 16, point)]
                nk.tube(ring, 0.09, trim, sides=5)
        if glow:
            c = A + d * uc
            r = w / 2 - 0.05
            outline = [(-r, 0.0)] + [(hx, spring + hz) for hx, hz in head(r, 12, point)] + [(r, 0.0)]
            off = n * (glow_back / (depth / 2)) if glow_back else Vector((0, 0, 0))
            V = [Vector((c.x + d.x * ox + off.x, c.y + d.y * ox + off.y, z0 + oz)) for ox, oz in outline]
            nk.add(V, [list(range(len(V)))[::-1]], glow)
            nk.add(V, [list(range(len(V)))], glow)
    for uu, sgn in ((0.0, -1), (L, 1)):
        v = [P(uu, -1, 0), P(uu, 1, 0), P(uu, 1, h), P(uu, -1, h)]
        nk.add(v if sgn > 0 else v[::-1], [[0, 1, 2, 3]], mat)
    if collide:
        # solid stretches only (openings stay passable)
        solid = []
        u = 0.0
        for (uc, w, spring) in ops:
            solid.append((u, uc - w / 2))
            u = uc + w / 2
        solid.append((u, L))
        wy = math.atan2(d.x, -d.y) + PI / 2
        for s0, s1 in solid:
            if s1 - s0 > 0.05:
                m = A + d * ((s0 + s1) / 2)
                nk.collider_box(m.x, m.y, s1 - s0, depth + 0.1, wy, z0=z0 - 1.0, z1=z0 + h + 0.5)
    return yaw


# ------------------------------------------------------------------ towers
def cone_roof(x, y, z, r, h, mat=SLATE, seg=16, finial=True, flag=None):
    """A bell-cast conical roof with a gold finial (and an optional pennant)."""
    nk.lathe([(r * 1.12, 0), (r * 0.92, h * 0.1), (r * 0.6, h * 0.4), (r * 0.27, h * 0.72), (0.03, h)], (x, y, z), mat,
             seg=seg)
    nk.add([(x + r * 1.12 * math.cos(i / seg * TAU), y + r * 1.12 * math.sin(i / seg * TAU), z) for i in range(seg)][::-1],
           [list(range(seg))], mat)
    if finial:
        nk.cyl(0.07, h * 0.18, (x, y, z + h * 0.95), "gold", seg=6)
        nk.sphere(0.16 + r * 0.04, (x, y, z + h * 1.05), "gold", seg=8, rings=5)
    if flag:
        t = z + h * 1.12
        nk.cyl(0.035, 1.3, (x, y, t), "gold", seg=4)
        nk.add([(x, y, t + 1.3), (x + 1.4, y, t + 1.1), (x + 0.9, y, t + 0.95), (x + 1.4, y, t + 0.8), (x, y, t + 0.75)],
               [[0, 1, 2, 3, 4]], flag)
        nk.add([(x, y, t + 1.3), (x + 1.4, y, t + 1.1), (x + 0.9, y, t + 0.95), (x + 1.4, y, t + 0.8), (x, y, t + 0.75)],
               [[4, 3, 2, 1, 0]], flag)


def round_tower(x, y, z0, r, h, roof_h=None, mat=WALL, roof=SLATE, windows=2, face=None, flag=None, seg=16,
                collide=True, light=None):
    """A round wall tower: plinth, shaft, corbelled walk, gold band, bell-cast slate cone. face = yaw of the side
    that gets the windows (None = all round)."""
    roof_h = roof_h if roof_h is not None else r * 2.3
    nk.cyl(r * 1.08, 1.2, (x, y, z0 - 0.6), WALL_DARK, seg=seg, caps=False)
    nk.cyl(r, h, (x, y, z0 + 0.6), mat, seg=seg, caps=False)
    nk.cyl(r, 0.6, (x, y, z0 + 0.6 + h - 0.6), mat, seg=seg, r2=r * 1.14, caps=False)
    nk.cyl(r * 1.14, 0.35, (x, y, z0 + 0.6 + h), "marble", seg=seg)
    nk.torus(r * 1.15, 0.07, (x, y, z0 + 0.6 + h + 0.18), "gold", seg=seg * 2, sides=4)
    cone_roof(x, y, z0 + 0.95 + h, r, roof_h, roof, seg=seg, flag=flag)
    angs = [face] if face is not None else [k * TAU / 4 + PI / 4 for k in range(4)]
    for a in angs:
        for k in range(windows):
            zc = z0 + 0.6 + h * (0.42 + 0.3 * k)
            for da in ((-0.5, 0, 0.5) if face is not None and k == windows - 1 else (0.0,)):
                aa = a + da
                c = Vector((x + math.sin(aa) * (r + 0.02), y - math.cos(aa) * (r + 0.02), zc))
                F = frame(c.x, c.y, c.z, aa)
                w, hh = 0.55, 1.25
                pts = [F(-w / 2, 0, 0), F(w / 2, 0, 0)] + [F(w / 2 * math.cos(PI * i / 6), 0, hh + w / 2 * math.sin(PI * i / 6))
                                                         for i in range(7)] + [F(-w / 2, 0, 0)]
                nk.add(pts[:-1], [list(range(len(pts) - 1))], "window_warm")
                nk.box((w + 0.25, 0.14, 0.1), F(0, -0.04, -0.08), "marble", yaw=aa)
    if collide:
        nk.collider_circle(x, y, r + 0.1)
    if light:
        nk.light((x, y, z0 + h + 2), light, 1.0, 12)


# ------------------------------------------------------------------ the gilded gatehouse
def archivolt(cx, y, z, r, spring, orders=3, step=0.26, proud=0.1, point=0.6, mat="gold", yaw_side=1):
    """Moulded gold orders round a pointed opening on a wall face at y (yaw_side = +1 for the north face)."""
    for k in range(orders):
        rr = r + 0.12 + k * step
        pts = [Vector((cx - rr, y + yaw_side * (proud + k * 0.06), z + 0.35))]
        pts += [Vector((cx + hx, y + yaw_side * (proud + k * 0.06), z + spring + hz)) for hx, hz in head(rr, 16, point)]
        pts += [Vector((cx + rr, y + yaw_side * (proud + k * 0.06), z + 0.35))]
        nk.tube(pts, 0.085 - k * 0.012, mat, sides=5)


def tracery(cx, y, z_tr, r, z_apex, mat="gold"):
    """Gold tracery in the head of a pointed portal (at the wall's centre plane): a transom, two sub-arches and an
    oculus with a quatrefoil, all above z_tr (headroom stays clear below it)."""
    nk.tube([(cx - r, y, z_tr), (cx + r, y, z_tr)], 0.07, mat, sides=5)
    for sx in (-1, 1):
        c = cx + sx * r / 2
        nk.tube([Vector((c + hx, y, z_tr + hz)) for hx, hz in head(r / 2 - 0.05, 10, 0.6)], 0.05, mat, sides=4)
    nk.tube([(cx, y, z_tr), (cx, y, z_tr + 0.6)], 0.05, mat, sides=4)
    oc = z_tr + (z_apex - z_tr) * 0.58
    ro = min(r * 0.42, (z_apex - z_tr) * 0.3)
    nk.torus(ro, 0.06, (cx, y, oc), mat, seg=20, sides=4, rot=(PI / 2, 0, 0))
    for k in range(4):
        a = PI / 4 + k * PI / 2
        nk.torus(ro * 0.42, 0.04, (cx + ro * 0.45 * math.cos(a), y, oc + ro * 0.45 * math.sin(a)), mat, seg=12, sides=3,
                 rot=(PI / 2, 0, 0))


def gable(cx, y, z, w, h, mat, side=1, crockets="gold", thick=0.5):
    """A triangular gable (pediment) standing on a wall face at y, base width w at height z, apex z + h, with gold
    crockets along the rakes and a finial."""
    v = [(cx - w / 2, y, z), (cx + w / 2, y, z), (cx, y, z + h)]
    V = [Vector(p) for p in v] + [Vector((p[0], p[1] + side * thick, p[2])) for p in v]
    F = [[0, 1, 2], [5, 4, 3], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]]
    nk.add(V, F, mat)
    nk.add(V, [f[::-1] for f in F], mat)
    yy = y + side * (thick + 0.02)
    for sx in (-1, 1):
        nk.tube([(cx + sx * w / 2, yy, z), (cx, yy, z + h)], 0.07, crockets, sides=4)
        for k in range(1, 5):
            t = k / 5
            nk.sphere(0.13, (cx + sx * w / 2 * (1 - t), yy, z + h * t + 0.12), crockets, seg=6, rings=4)
    nk.cyl(0.06, 1.0, (cx, yy - side * 0.2, z + h), crockets, seg=5)
    nk.sphere(0.2, (cx, yy - side * 0.2, z + h + 1.05), crockets, seg=8, rings=5)


def buttress(x, y, z, w, proud, h, mat, cap="marble", side=1):
    """A stepped buttress pier standing proud of a wall face (side = the way it projects), pinnacle on top."""
    yc = y + side * proud / 2
    nk.box((w, proud, h * 0.62), (x, yc, z), mat, bevel=0.04)
    nk.box((w * 0.86, proud * 0.75, h * 0.38), (x, y + side * proud * 0.375, z + h * 0.62), mat, bevel=0.04)
    nk.box((w + 0.1, proud + 0.1, 0.16), (x, yc, z + h * 0.62 - 0.08), cap)
    cone_roof(x, y + side * proud * 0.375, z + h, w * 0.4, 1.8, "gold", seg=6, finial=False)


def parapet_pierced(a, b, z, h=0.9, mat="gold", rail="marble", step=0.85):
    """A pierced gilt parapet: rails top and bottom with a run of gold rings (quatrefoil band) between."""
    A, B = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
    L = (B - A).length
    d = (B - A).normalized()
    yaw = math.atan2(d.x, -d.y) + PI / 2
    th = math.atan2(d.y, d.x)
    m = (A + B) / 2
    nk.box((L, 0.32, 0.16), (m.x, m.y, z), rail, yaw=yaw)
    nk.box((L, 0.3, 0.14), (m.x, m.y, z + h - 0.14), rail, yaw=yaw)
    n = max(1, int(L / step))
    for k in range(n):
        p = A.lerp(B, (k + 0.5) / n)
        nk.torus(h * 0.3, 0.05, (p.x, p.y, z + h / 2), mat, seg=10, sides=3, rot=(PI / 2, 0, 0), yaw=th)

def stairs(a, b, width, mat="plaza_stone", rise=0.17, solid=True, side=None, cheek=None, cheek_h=0.9):
    """nk.stairs with its two coplanar spots mended (nk.py is shared-geometry's): the tread sheet stands 1.5 cm over the
    step box (it was 2 mm: z-fight on every flight whose side material differs from the tread), the walk ramp runs half a rise
    higher (it ran on the tread nosings' lower edge: feet up to a whole rise, 17 cm, inside the steps) and the cheek walls
    stand 2 cm outside the steps' flanks (their inner face lay in the flank's plane)."""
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
        nk.add([Vector((c.x, c.y, z1 + 0.015)) + s * k + d * (run * m) for k, m in ((1, -0.5), (-1, -0.5), (-1, 0.5), (1, 0.5))],
               [[0, 1, 2, 3]], mat)
    up = Vector((0, 0, h / 2))      # the ramp through the middle of the treads' heights: feet within half a rise of the step
    nk.walk([a - s + up, a + s + up, b + s + up, b - s + up])
    if cheek:
        off = 1 + 0.16 / (width / 2)
        for k in (-1, 1):
            p, q = a + s * k * off, b + s * k * off
            nk._wall_seg(p, q, 0.28, foot, foot, p.z + cheek_h + h, q.z + cheek_h, cheek)
            m = (p + q) / 2
            nk.collider_box(m.x, m.y, 0.3, L, yaw, z0=a.z - 0.5, z1=b.z + cheek_h + 0.6)
    return n



def gate_front(cx, y_face, side, half, h, portal, apex, door_w=2.2, door_u=5.4, point=0.6, mat=None, proud=0.8):
    """The gilded gothic front on one face of the gatehouse (side = +1 the inner north face, -1 the outer south
    face): buttresses either side of the portal, three gold orders round the pointed portal, tracery in its head,
    a gable with a crest over it, gold orders and amber infill in the two pointed side doors, a pierced gilt parapet
    along the top and banners. Until asset_gate exists this is the land's own model (see gate_main below)."""
    mat = mat or WALL
    r = portal / 2
    spring = apex - r * math.sqrt(1 + 2 * point)
    face = y_face + side * 0.6                     # the wall face (the wall is 1.2 thick)
    for sx in (-1, 1):
        buttress(cx + sx * (r + 1.15), face, 0.0, 1.2, proud, h + 1.2, mat, side=side)
        buttress(cx + sx * (half - 0.4), face, 0.0, 1.0, proud * 0.8, h + 0.6, mat, side=side)
    archivolt(cx, face, 0.0, r, spring, 3, 0.26, 0.08, point, "gold", side)
    tracery(cx, y_face, spring + 1.9, r - 0.1, apex - 0.15)
    gable(cx, face + side * 0.05, h - 0.9, portal + 2.2, 3.4, mat, side=side)
    # the crest on the gable: a gold ring and the star of the Promise
    cz = h + 0.6
    yy = face + side * 0.62
    nk.torus(0.95, 0.1, (cx, yy, cz), "gold", seg=28, sides=5, rot=(PI / 2, 0, 0))
    nk.cyl(0.88, 0.08, (cx, yy - side * 0.03, cz), "marble_dark", seg=20, rot=(PI / 2, 0, 0))
    star((cx, yy + side * 0.06, cz), NORTH if side > 0 else SOUTH, 0.62, "neon_gold", 0.1)
    # side doors: gold orders, amber light behind leaded panes
    dr = door_w / 2
    dspring = 2.2
    for sx in (-1, 1):
        x = cx + sx * door_u
        archivolt(x, face, 0.0, dr, dspring, 2, 0.2, 0.06, point, "gold", side)
        arch_panel((x, y_face, 0.0), NORTH, door_w - 0.1, dspring, DOOR, 10, point, both=True)
        nk.tube([(x, face + side * 0.03, 0.05), (x, face + side * 0.03, dspring + dr * 1.4)], 0.035, "gold", sides=4)
        for z in (0.9, 1.8):
            nk.tube([(x - dr + 0.06, face + side * 0.03, z), (x + dr - 0.06, face + side * 0.03, z)], 0.03, "gold", sides=4)
        lantern((x + sx * (dr + 0.55), face + side * 0.35, 2.4), 0.9)
        nk.box((0.12, 0.5, 0.08), (x + sx * (dr + 0.55), face + side * 0.12, 2.35), "iron")
    # the pierced gilt parapet along the top and gold string courses
    parapet_pierced((cx - half, face + side * 0.15), (cx + half, face + side * 0.15), h + 0.02)
    nk.box((2 * half + 0.3, 0.25, 0.25), (cx, face + side * 0.12, h - 0.4), "gold")
    nk.box((2 * half + 0.3, 0.2, 0.22), (cx, face + side * 0.1, spring - 0.1), "marble")
    # banners on brackets from the outer buttresses
    for sx in (-1, 1):
        x = cx + sx * (half - 0.4)
        nk.tube([(x, face + side * proud * 0.8, h - 1.6), (x, face + side * (proud + 0.55), h - 1.6)], 0.05, "gold", sides=4)
        banner((x, face + side * (proud + 0.6), h - 1.6), NORTH if side > 0 else SOUTH, 1.3, 3.4)
    return spring


def gate_main(cx, y_in, depth=6.5, half=8.4, h=12.0, portal=7.0, apex=9.0, tower_r=3.3, tower_h=14.5, point=0.6, **opts):
    """The hub gatehouse: a pale ashlar block pierced by a pointed portal 7 m wide (apex 9 m) and two pointed side
    doors, with a gilded gothic front on BOTH faces (gate_front), between two round towers with slate cones and
    crimson banners. y_in = the inner (north) face. The passage's outer end is closed by gilded doors under a lit
    tympanum. ONE call site: swap for asset_gate.build(..., preset="main") when that module exists."""
    try:
        import asset_gate  # noqa: F401
        has = hasattr(asset_gate, "build")
    except ImportError:
        has = False
    if has:
        g = asset_gate.build(cx, y_in - depth / 2, 0.0, 0.0, style="main", depth=depth, flank_r=tower_r, **opts)
        asset_gate.register(g)
        return g
    y_out = y_in - depth
    yc = (y_in + y_out) / 2
    r = portal / 2
    spring = apex - r * math.sqrt(1 + 2 * point)
    ops = [(half, portal, spring), (half - 5.4, 2.2, 2.2), (half + 5.4, 2.2, 2.2)]
    for yy in (y_in, y_out):
        arched_wall((cx - half, yy), (cx + half, yy), 0.0, h, 1.2, ops, WALL, soffit="marble", point=point,
                    collide=True)
    for sx in (-1, 1):
        x = cx + sx * (r + 0.3)
        nk._wall_seg((x, y_out + 0.6, 0), (x, y_in - 0.6, 0), 0.6, 0, 0, h, h, WALL)
        nk.collider_box(x, yc, 0.7, depth, z0=-1, z1=h)
        x2 = cx + sx * (half - 0.3)
        nk._wall_seg((x2, y_out + 0.6, 0), (x2, y_in - 0.6, 0), 0.6, 0, 0, h, h, WALL)
    # pointed vault over the passage, gold ribs
    H = head(r, 12, point)
    for (x0, z0), (x1, z1) in zip(H, H[1:]):
        nk.add([(cx + x1, y_out + 0.6, spring + z1), (cx + x0, y_out + 0.6, spring + z0), (cx + x0, y_in - 0.6, spring + z0),
                (cx + x1, y_in - 0.6, spring + z1)], [[0, 1, 2, 3]], "marble")
    for sx in (-1, 1):
        x = cx + sx * r
        nk.add([(x, y_out + 0.6, 0), (x, y_in - 0.6, 0), (x, y_in - 0.6, spring), (x, y_out + 0.6, spring)],
               [[0, 1, 2, 3] if sx > 0 else [3, 2, 1, 0]], "marble")
    for yy in (y_out + 2.0, yc, y_in - 2.0):
        nk.tube([Vector((cx + hx * 0.98, yy, spring + hz * 0.98)) for hx, hz in H], 0.07, "gold", sides=4)
    nk.light((cx, yc, spring + 1.5), "#ffb86a", 0.9, 9)
    # roof and fronts
    nk.box((2 * half, depth, 0.3), (cx, yc, h), "marble")
    gate_front(cx, y_in, 1, half, h, portal, apex, point=point)
    gate_front(cx, y_out, -1, half, h, portal, apex, point=point)
    # the shut outer doors, gilded, under a lit tympanum
    for sx in (-1, 1):
        nk.box((r - 0.05, 0.25, spring), (cx + sx * r / 2, y_out + 0.7, 0), "wood_dark")
        for z in (0.9, 2.1, 3.2):
            nk.box((r - 0.3, 0.32, 0.14), (cx + sx * r / 2, y_out + 0.72, z), "gold")
        nk.torus(0.3, 0.05, (cx + sx * 0.5, y_out + 0.86, 1.9), "gold", seg=14, sides=6, rot=(PI / 2, 0, 0))
    arch_panel((cx, y_out + 0.8, 0.0), SOUTH, portal - 0.1, spring, DOOR, 12, point)
    nk.collider_box(cx, y_out + 0.7, portal, 0.6)
    # an arch rope of bulbs round the inner portal
    bulbs([(cx + hx, y_in + 0.75, spring + hz) for hx, hz in head(r + 1.05, 24, point)], 0.42, 0.075)
    # towers
    for sx in (-1, 1):
        tx = cx + sx * (half + tower_r * 0.55)
        round_tower(tx, yc + 0.6, 0.0, tower_r, tower_h, tower_r * 2.6, flag="velvet_red", windows=2, light=None)
        banner((tx, yc + 0.6 + tower_r + 0.04, 10.4), NORTH, 1.5, 4.4)
        banner((tx, yc + 0.6 - tower_r - 0.04, 10.4), SOUTH, 1.5, 4.4)
    return {"floor": [(cx - r, y_out + 1.0), (cx + r, y_out + 1.0), (cx + r, y_in), (cx - r, y_in)], "spring": spring}

def land_gate(pid, zone="hub", name=None, **kw):
    """A two-faced gate on one of park.PORTALS (asset_gate.portal_gate, our style on our face) with the neighbour's
    name on our face's sign board; falls back to gate_arch when asset_gate is missing. Returns the gate dict."""
    try:
        import asset_gate
    except ImportError:
        asset_gate = None
    if asset_gate is None:
        import park
        p = park.portal(pid)
        return gate_arch(p["x"], p["y"], 0.0, p["width"], p["z"], "neon_gold", name)
    kw.setdefault("lod", 1)
    kw.setdefault("sign", bool(name))
    g = asset_gate.portal_gate(pid, zone, **kw)
    asset_gate.register(g)
    if name and g.get("sign") and g["sign"].get("a"):
        s = g["sign"]["a"]
        nk.sign(name, tuple(s["pos"]), s["yaw"], s["w"], s["h"], style="gold")
    return g


# ------------------------------------------------------------------ gate arches in the rim
def gate_arch(cx, cy, yaw, width, z, tint, name, h=8.2, pier_w=1.6, spring=4.6, depth=1.4):
    """A round-headed arch over a portal: piers, a gold ring, a band of the neighbour land's colour, a lantern
    and the land's name. yaw = the way a guest walking OUT through it faces."""
    d = Vector((math.cos(yaw), math.sin(yaw), 0))            # along the wall (perpendicular to travel)
    f = facing(yaw)
    d = Vector((-f.y, f.x, 0))
    half = width / 2 + pier_w
    a = Vector((cx, cy, 0)) - d * half
    b = Vector((cx, cy, 0)) + d * half
    arched_wall((a.x, a.y), (b.x, b.y), z - 0.5, h + 0.5, depth, [(half, width, spring + 0.5)], WALL, soffit="marble",
                trim="gold")
    # tinted band just inside the arch, both faces
    r = width / 2 - 0.1
    for side in (-1, 1):
        o = f * (depth / 2 + 0.06) * side
        ring = [Vector((cx, cy, z)) + o + d * (r * math.cos(PI * i / 18)) + Vector((0, 0, spring + r * math.sin(PI * i / 18)))
                for i in range(19)]
        nk.tube(ring, 0.1, tint, sides=5)
        bulbs([p + Vector((0, 0, 0.0)) + o * 0.3 for p in ring], 0.55, 0.06)
    for sx in (-1, 1):
        p = Vector((cx, cy, 0)) + d * sx * (half + 0.2)
        pier(p.x, p.y, z - 0.5, h + 1.3, 1.5, "marble", lamp=1.4)
        nk.collider_circle(p.x, p.y, 1.0)
    # crown: a small pediment with the name on both faces
    for side, yy in (((1, yaw + PI), (-1, yaw)) if name else ()):
        o = f * (depth / 2 + 0.08) * (-side)
        c = Vector((cx, cy, z + h - 1.25)) + o
        nk.box((width * 0.82, 0.12, 0.9), (c.x, c.y, c.z - 0.45), "marble_dark", yaw=yy)
        nk.sign(name, (c.x + o.x * 0.6, c.y + o.y * 0.6, c.z), yy, width * 0.78, 0.7, style="gold")
    star((cx, cy, z + h + 0.9), yaw + PI / 2, 0.55, "neon_gold", 0.1)
    nk.light((cx, cy, z + spring + 1.0), "#ffc477", 0.9, 11)


# ------------------------------------------------------------------ the clock tower
DIAL = "window_warm"


def clock_tower(x, y, z, w=4.2, h=16.0, yaw=0.0, spire=8.0, course=4.0, belfry=3.6, stone=None, timber="wood_dark",
                infill="plaster", banner_cloth="velvet_red"):
    """A slim stone-and-timber clock tower (parametric): a warm stone shaft of side w and height h with a string
    course every `course` m and lit lancet windows up it, a jettied timber-framed belfry of height `belfry` with
    open arched louvres, four glowing dials with gold rims, a slate spire `spire` m tall with four corner
    pinnacles, and a crimson banner on the face toward yaw (the front)."""
    stone = stone or WALL
    F = frame(x, y, z, yaw)
    nk.box((w + 0.5, w + 0.5, 1.0), (x, y, z - 0.6), "marble", yaw=yaw)
    nk.box((w, w, h), (x, y, z), stone, yaw=yaw)
    n = max(1, int(h / course))
    for k in range(1, n + 1):
        zz = min(h, k * course) - 0.15
        nk.box((w + 0.25, w + 0.25, 0.28), F(0, 0, zz), "marble", yaw=yaw)
    for q in range(4):
        a = yaw + q * PI / 2
        G = frame(x, y, z, a)
        for k in range(n):
            zz = k * course + course * 0.3
            if q == 0 and k == 0:
                continue
            for sx in (-1, 1):                      # a two-light window per stage: lancets, colonnette, hood, sill
                arch_panel(G(sx * 0.38, -w / 2 - 0.03, zz), a, 0.58, 1.25, "window_warm", 8, 0.6)
                nk.tube([G(sx * 0.38 + hx, -w / 2 - 0.1, zz + 1.25 + hz) for hx, hz in head(0.36, 8, 0.6)], 0.06,
                        "marble", sides=4)
            nk.cyl(0.07, 1.4, G(0, -w / 2 - 0.08, zz), "marble", seg=6)
            nk.box((1.6, 0.3, 0.12), G(0, -w / 2 - 0.12, zz - 0.12), "marble", yaw=a)
    for sx in (-1, 1):                              # quoins up the four corners
        for sy in (-1, 1):
            for k in range(int(h / 0.6)):
                big = k % 2 == 0
                p = F(sx * (w / 2 - (0.3 if big else 0.2) + 0.04), sy * (w / 2 - (0.2 if big else 0.3) + 0.04), k * 0.6 + 0.05)
                nk.box((0.6 if big else 0.4, 0.4 if big else 0.6, 0.5), p, "marble", yaw=yaw)
    arch_panel(F(0, -w / 2 - 0.03, 0), yaw, 1.6, 2.2, DOOR, 10, 0.6)
    nk.tube([F(hx, -w / 2 - 0.08, 2.2 + hz) for hx, hz in head(0.92, 12, 0.6)], 0.07, "gold", sides=4)
    # belfry: jettied, timber framed, open louvred arches, the dials in its gables
    zb = h
    bw = w + 0.5
    nk.box((bw, bw, belfry), (x, y, z + zb), infill, yaw=yaw)
    for q in range(4):
        a = yaw + q * PI / 2
        G = frame(x, y, z, a)
        fy = -bw / 2 - 0.03
        for xx in (-bw / 2 + 0.1, bw / 2 - 0.1):
            strip(G(xx, fy, zb), G(xx, fy, zb + belfry), 0.2, timber, a)
        strip(G(-bw / 2, fy, zb + 0.1), G(bw / 2, fy, zb + 0.1), 0.2, timber, a)
        strip(G(-bw / 2, fy, zb + belfry - 0.1), G(bw / 2, fy, zb + belfry - 0.1), 0.2, timber, a)
        for sx in (-1, 1):
            arch_panel(G(sx * bw * 0.22, fy - 0.01, zb + 0.5), a, bw * 0.3, belfry * 0.45, "black", 8, 0.6)
            for k in range(4):
                nk.box((bw * 0.3, 0.08, 0.06), G(sx * bw * 0.22, fy - 0.06, zb + 0.75 + k * 0.42), timber, yaw=a,
                       rot=(0.5, 0, 0))
        # dial on the face, above the belfry openings
        c = G(0, -bw / 2 - 0.12, zb + belfry + 1.3)
        nk.cyl(1.25, 0.16, c, "gold", seg=24, rot=(PI / 2, 0, 0), yaw=a)
        nk.cyl(1.08, 0.2, G(0, -bw / 2 - 0.14, zb + belfry + 1.3), DIAL, seg=24, rot=(PI / 2, 0, 0), yaw=a)
        for i in range(12):
            t = i / 12 * TAU
            nk.box((0.09, 0.06, 0.22), G(0.9 * math.sin(t), -bw / 2 - 0.36, zb + belfry + 1.3 + 0.9 * math.cos(t) - 0.11),
                   "black", yaw=a)
        nk.box((0.09, 0.06, 0.8), G(0, -bw / 2 - 0.4, zb + belfry + 1.3), "black", yaw=a, rot=(0, 0.5, 0))
        nk.box((0.12, 0.06, 0.55), G(0, -bw / 2 - 0.42, zb + belfry + 1.3), "black", yaw=a, rot=(0, -2.2, 0))
    nk.box((bw + 0.1, bw + 0.1, 2.7), (x, y, z + zb + belfry), infill, yaw=yaw)
    nk.box((bw + 0.6, bw + 0.6, 0.3), F(0, 0, zb + belfry + 2.7), "marble", yaw=yaw)
    top = zb + belfry + 3.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = F(sx * (bw / 2 + 0.05), sy * (bw / 2 + 0.05), top)
            nk.cyl(0.26, 1.2, p, "marble", seg=6)
            cone_roof(p.x, p.y, p.z + 1.2, 0.3, 1.8, SLATE, seg=6, finial=True)
    nk.lathe([(bw / 2 + 0.3, 0), (bw * 0.44, 0.8), (bw * 0.24, spire * 0.45), (0.05, spire)], (x, y, z + top), SLATE, seg=8)
    nk.cyl(0.07, 1.4, (x, y, z + top + spire - 0.2), "gold", seg=6)
    nk.sphere(0.26, (x, y, z + top + spire + 1.2), "gold", seg=8, rings=6)
    star((x, y, z + top + spire + 2.0), yaw, 0.42, "neon_gold", 0.08)
    banner(F(0, -w / 2 - 0.08, h * 0.72), yaw, 1.3, 4.0, banner_cloth)
    nk.collider_box(x, y, w + 0.6, w + 0.6, yaw)
    for k in range(2):
        a = yaw + k * PI / 2
        G = frame(x, y, z, a)
        p, q = G(-w * 0.45, 0, 0), G(w * 0.45, 0, 0)
        nk.occluder((p.x, p.y), (q.x, q.y), z - 1, z + h)
    return z + top + spire


# ------------------------------------------------------------------ strips, quads (shared by the generators)
def quad_out(pts, mat, out):
    """Add a planar polygon facing `out` (a direction), whatever order the points come in."""
    P = [Vector(p) for p in pts]
    n = (P[1] - P[0]).cross(P[2] - P[0])
    if n.dot(Vector(out)) < 0:
        P = P[::-1]
    nk.add(P, [list(range(len(P)))], mat)


def strip(p, q, width, mat, yaw):
    """A flat strip (timber, rail) from p to q lying on a wall that faces yaw."""
    p, q = Vector(p), Vector(q)
    d = q - p
    if d.length < 1e-4:
        return
    f = facing(yaw)
    s = d.cross(f).normalized() * (width / 2)
    quad_out([p - s, p + s, q + s, q - s], mat, f)


# ------------------------------------------------------------------ the parametric townhouse (own geometry)
FRAME = "marble"            # window and door surrounds
HALFTIMBER = nkmat.get("halftimber", variant="warm")   # gables and upper storeys: cream panels in a dark oak frame
STONE = "stone_castle"      # coursed ashlar (textured by the runtime): ground storeys, quoins
TIMBER_W, TIMBER_P = 0.18, 0.06


def window2(G, yaw, cx, fy, z0, ww, wh, mull="wood_dark", frame=FRAME, box=False, shutters=None):
    """A real window on a wall whose surface is the local plane ly = fy of frame G (local -y = outward, facing yaw):
    a lit amber pane with 2 x 3 lights, a proud surround (jambs, head, sill) that reads as a 0.25 m reveal, an
    optional flower box and shutters. About 50 triangles."""
    f = facing(yaw)
    quad_out([G(cx - ww / 2, fy - 0.01, z0), G(cx + ww / 2, fy - 0.01, z0), G(cx + ww / 2, fy - 0.01, z0 + wh),
              G(cx - ww / 2, fy - 0.01, z0 + wh)], "window_warm", f)
    for sx in (-1, 1):
        nk.box((0.14, 0.25, wh + 0.08), G(cx + sx * (ww / 2 + 0.07), fy - 0.125, z0 - 0.04), frame, yaw=yaw)
    nk.box((ww + 0.44, 0.3, 0.2), G(cx, fy - 0.15, z0 + wh), frame, yaw=yaw)
    nk.box((ww + 0.5, 0.34, 0.1), G(cx, fy - 0.17, z0 - 0.12), frame, yaw=yaw)
    strip(G(cx, fy - 0.03, z0), G(cx, fy - 0.03, z0 + wh), 0.06, mull, yaw)
    for t in (1 / 3, 2 / 3):
        strip(G(cx - ww / 2, fy - 0.03, z0 + wh * t), G(cx + ww / 2, fy - 0.03, z0 + wh * t), 0.06, mull, yaw)
    if box:
        nk.box((ww + 0.2, 0.3, 0.24), G(cx, fy - 0.45, z0 - 0.06), "wood", yaw=yaw)
        nk.box((ww + 0.05, 0.26, 0.2), G(cx, fy - 0.45, z0 + 0.18), "blossom_pink", yaw=yaw)
    if shutters:
        for sx in (-1, 1):
            x0 = cx + sx * (ww / 2 + 0.16)
            quad_out([G(x0, fy - 0.02, z0), G(x0 + sx * ww * 0.5, fy - 0.02, z0), G(x0 + sx * ww * 0.5, fy - 0.02, z0 + wh),
                      G(x0, fy - 0.02, z0 + wh)], shutters, f)


def door2(G, yaw, cx, fy, zb, zg, lamp=True, frame=FRAME, leaf="wood_dark"):
    """A front door: panelled leaf under a lit fanlight in a stone surround with a keystone, a stoop of up to three
    steps down to the street at zg, and a lantern on a bracket beside it."""
    f = facing(yaw)
    dw, dh = 1.15, 2.2
    quad_out([G(cx - dw / 2, fy - 0.01, zb), G(cx + dw / 2, fy - 0.01, zb), G(cx + dw / 2, fy - 0.01, zb + dh),
              G(cx - dw / 2, fy - 0.01, zb + dh)], leaf, f)
    for t in (0.3, 0.7):
        strip(G(cx - dw / 2 + 0.12, fy - 0.03, zb + dh * t), G(cx + dw / 2 - 0.12, fy - 0.03, zb + dh * t), 0.05, "gold", yaw)
    arch_panel(G(cx, fy - 0.012, zb + dh), yaw, dw, 0.0, DOOR, 8)
    for sx in (-1, 1):
        nk.box((0.22, 0.26, dh + 0.1), G(cx + sx * (dw / 2 + 0.11), fy - 0.13, zb), frame, yaw=yaw)
    nk.tube([G(cx + hx, fy - 0.12, zb + dh + hz) for hx, hz in head(dw / 2 + 0.12, 8)], 0.1, frame, sides=4)
    nk.box((0.26, 0.3, 0.36), G(cx, fy - 0.15, zb + dh + dw / 2 - 0.04), frame, yaw=yaw)
    n = max(1, min(3, int(math.ceil((zb - zg) / 0.17 - 0.01))))
    rise = max(0.12, (zb - zg) / n)
    for i in range(n):
        nk.box((dw + 0.6, 0.3 * (n - i), rise * (i + 1)), G(cx, fy - 0.15 * (n - i), zb - rise * n), STONE, yaw=yaw)
    if lamp:
        p = G(cx + dw / 2 + 0.55, fy, zb + 2.5)
        wall_lamp(p.x, p.y, p.z, yaw, 0.6)


def shopfront(G, yaw, x0, x1, fy, zb, fascia="wood_dark", trim="gold"):
    """A glazed shop front from local x0 to x1: a panelled stall riser, lit bays (each its own island) with
    timber mullions and a transom, a deep fascia with a gold bead."""
    f = facing(yaw)
    w = x1 - x0
    nk.box((w, 0.2, 0.6), G((x0 + x1) / 2, fy - 0.1, zb), fascia, yaw=yaw)
    n = max(1, int(round(w / 0.95)))
    bw = w / n
    for i in range(n):
        a, b = x0 + i * bw + 0.05, x0 + (i + 1) * bw - 0.05
        quad_out([G(a, fy - 0.02, zb + 0.6), G(b, fy - 0.02, zb + 0.6), G(b, fy - 0.02, zb + 2.45), G(a, fy - 0.02, zb + 2.45)],
                 "window_warm", f)
    for i in range(n + 1):
        nk.box((0.09, 0.12, 1.85), G(x0 + i * bw, fy - 0.06, zb + 0.6), fascia, yaw=yaw)
    strip(G(x0, fy - 0.05, zb + 1.95), G(x1, fy - 0.05, zb + 1.95), 0.07, fascia, yaw)
    nk.box((w + 0.3, 0.28, 0.55), G((x0 + x1) / 2, fy - 0.14, zb + 2.5), fascia, yaw=yaw)
    nk.box((w + 0.34, 0.3, 0.07), G((x0 + x1) / 2, fy - 0.15, zb + 2.98), trim, yaw=yaw)


def front2(F, f, yaw, w, d, k, zb, sh, fy, win, shop, timber, wall, sides, back, storeys, zmin_front, zf):
    """One storey of a street front at detail 2 (see townhouse)."""
    if k == 0:
        if shop:
            dx = -w / 2 + 0.95
            door2(F, yaw, dx, fy, zb, zmin_front, lamp=False)
            shopfront(F, yaw, dx + 0.85, w / 2 - 0.3, fy, zb)
        else:
            dx = w * 0.22
            door2(F, yaw, dx, fy, zb, zmin_front)
            window2(F, yaw, -w * 0.22, fy, zb + 0.95, min(1.1, w * 0.26), 1.4, box=True)
        for sx in (-1, 1):                         # quoins up the stone ground storey
            for q in range(int(sh / 0.5)):
                ww_ = 0.5 if q % 2 == 0 else 0.3
                nk.box((ww_, 0.08, 0.42), F(sx * (w / 2 - ww_ / 2), fy - 0.04, zb - 0.25 + q * 0.5), FRAME, yaw=yaw)
        return
    ww = min(1.05, w / win * 0.44)
    wh = min(1.6, sh - 1.25)
    for i in range(win):
        cx = -w / 2 + (i + 0.5) * w / win
        window2(F, yaw, cx, fy - (TIMBER_P if timber else 0.0), zb + 0.8, ww, wh, box=(i + k) % 2 == 0)
    if timber:
        tf = fy - TIMBER_P / 2
        nk.box((w, TIMBER_P, TIMBER_W), F(0, tf, zb + 0.02), timber, yaw=yaw)
        nk.box((w, TIMBER_P, TIMBER_W), F(0, tf, zb + sh - TIMBER_W - 0.02), timber, yaw=yaw)
        for i in range(win + 1):
            xx = -w / 2 + TIMBER_W / 2 + i * (w - TIMBER_W) / win
            nk.box((TIMBER_W, TIMBER_P, sh), F(xx, tf, zb), timber, yaw=yaw)
        bay = w / win
        for i in range(win):                       # braces under the windows, a St Andrew's cross where there is room
            a, b = -w / 2 + i * bay + TIMBER_W, -w / 2 + (i + 1) * bay - TIMBER_W
            gap = (bay - ww) / 2 - TIMBER_W
            if gap > 0.25:
                strip(F(a, tf - 0.03, zb + 0.2), F(a + gap, tf - 0.03, zb + 0.7), 0.14, timber, yaw)
                strip(F(b, tf - 0.03, zb + 0.2), F(b - gap, tf - 0.03, zb + 0.7), 0.14, timber, yaw)
    for sx in (-1, 1):                             # side windows (corners, gardens, Cross Keys ends)
        if not sides[0 if sx < 0 else 1]:
            continue
        j = 0.0
        ys = yaw + sx * PI / 2
        c = F(sx * w / 2, d / 2, 0)
        G = frame(c.x, c.y, 0.0, ys)
        n = max(1, int(d / 3.4))
        for i in range(n):
            lx = (-0.5 + (i + 0.5) / n) * d * 0.8
            window2(G, ys, lx, -0.03, zb + 0.8, 0.85, wh, box=(i + k) % 2 == 1)
    if back:
        c = F(0, d, 0)
        G = frame(c.x, c.y, 0.0, yaw + PI)
        for i in range(max(1, win - 1)):
            lx = (-0.5 + (i + 0.5) / max(1, win - 1)) * w * 0.7
            window2(G, yaw + PI, lx, -0.03, zb + 0.8, 0.85, wh)


ROOFS = (nkmat.get("rooftile", variant="terracotta"),) * 2 + (nkmat.get("slate", variant="violet"), SLATE)
WALLS = (nkmat.get("plaster", wear=0.0),) * 3 + ("brick",)


def dormer(B, yaw_d, z0, s, roof_mat, wall, lit=True):
    """A gabled dormer standing out of a roof slope: its front face centred on B (x, y) at base height z0, facing
    yaw_d (out of the slope), scaled by s (1 = 1.4 m wide, 2.05 m to its ridge); its cheeks and roof run 2.2 s
    back into the slope so they always meet it."""
    D = frame(B[0], B[1], 0.0, yaw_d)
    fd = facing(yaw_d)
    rot = Matrix.Rotation(yaw_d, 4, "Z")
    Ld, Rd = rot @ Vector((-1, 0, 0)), rot @ Vector((1, 0, 0))
    hw, h, ap, back = 0.7 * s, 1.3 * s, 2.05 * s, 2.2 * s
    for sx, out in ((-1, Ld), (1, Rd)):                                   # cheeks
        quad_out([D(sx * hw, 0, z0), D(sx * hw, back, z0), D(sx * hw, back, z0 + h), D(sx * hw, 0, z0 + h)], wall, out)
    quad_out([D(-hw, 0, z0), D(hw, 0, z0), D(hw, 0, z0 + h), D(0, 0, z0 + ap), D(-hw, 0, z0 + h)], wall, fd)
    for sx, out in ((-1, Ld), (1, Rd)):                                   # its little roof, oversailing 0.15
        quad_out([D(sx * (hw + 0.15 * s), -0.15 * s, z0 + h - 0.05 * s), D(sx * (hw + 0.15 * s), back, z0 + h - 0.05 * s),
                  D(0, back, z0 + ap + 0.05 * s), D(0, -0.15 * s, z0 + ap + 0.05 * s)], roof_mat, out + Vector((0, 0, 1)))
    if lit:
        quad_out([D(-0.4 * s, -0.02, z0 + 0.3 * s), D(0.4 * s, -0.02, z0 + 0.3 * s), D(0.4 * s, -0.02, z0 + 1.1 * s),
                  D(-0.4 * s, -0.02, z0 + 1.1 * s)], "window_warm", fd)


def roof_dormers(F, yaw, eave_len, half, pitch, zt, slopes, roof_mat, wall, step=3.0):
    """One dormer per `step` m of eaves on each slope. slopes: [(local eave point fn u -> (x, y), inward unit
    (lx, ly), yaw of the slope's outward face)], u running -eave_len/2 .. +eave_len/2."""
    t = min(0.9, half * 0.4)
    s = min(1.0, pitch * (half - t) / 1.85)
    if s < 0.55:
        return
    n = max(1, int(eave_len / step))
    for eave, inward, yd in slopes:
        for i in range(n):
            u = -eave_len / 2 + (i + 0.5) * eave_len / n
            lx, ly = eave(u)
            B = F(lx + inward[0] * t, ly + inward[1] * t, 0)
            dormer((B.x, B.y), yd, zt + pitch * t - 0.3 * s, s, roof_mat, wall)


def cross_gable(F, f, fl, zt, pitch, cw, roof_mat, wall, timber=None, yaw=0.0):
    """A front cross-gable cw wide on an eaves roof: a gabled bay rising out of the front slope, its valleys
    meeting the main roof, a lit lancet in its gable."""
    hc = pitch * cw / 2
    rot = Matrix.Rotation(yaw, 4, "Z")
    L, Rr = rot @ Vector((-1, 0, 0)), rot @ Vector((1, 0, 0))
    fy = fl - 0.25
    quad_out([F(-cw / 2, fy, zt), F(cw / 2, fy, zt), F(0, fy, zt + hc)], wall, f)
    quad_out([F(-cw / 2, fy, zt), F(cw / 2, fy, zt), F(cw / 2, fl + 0.05, zt), F(-cw / 2, fl + 0.05, zt)], wall,
             Vector((0, 0, -1)))
    for sx, out in ((-1, L), (1, Rr)):
        quad_out([F(sx * (cw / 2 + 0.25), fy - 0.3, zt - 0.25 * pitch), F(0, fy - 0.3, zt + hc + 0.05),
                  F(0, fl + cw / 2 + 0.2, zt + hc + 0.05), F(sx * (cw / 2 + 0.25), fl, zt - 0.05)], roof_mat, out + Vector((0, 0, 1)))
    arch_panel(F(0, fy - 0.03, zt + hc * 0.2), yaw, min(0.7, cw * 0.28), max(0.4, hc * 0.4), "window_warm", 6, 0.5)
    if timber:
        strip(F(-cw / 2, fy - 0.04, zt), F(0, fy - 0.04, zt + hc), 0.18, timber, yaw)
        strip(F(cw / 2, fy - 0.04, zt), F(0, fy - 0.04, zt + hc), 0.18, timber, yaw)


def townhouse(x, y, yaw, w=6.0, d=8.0, storeys=3, sh=3.0, jetty=0.35, roof="gable", pitch=1.0, roof_mat="rooftile_terracotta",
              wall="plaster__w0", timber="wood_dark", base="marble", win=2, chimney=True, detail=2, z=None, collide=True,
              occlude=True, shop=False, sides=(True, True), back=False, dormer=True, smoke=False, ground=STONE, cross=7.0,
              dormer_step=3.0, upper=None, gable_mat=HALFTIMBER):
    """A crooked old-town house of the hub's own (no LanternTown model), as cheap as its place allows.

    (x, y)   centre of the FRONT line on the street; the house extends behind it. yaw = the way the front faces.
    w, d     frontage 3.5..9 and depth 4..12 m.            storeys 1..5 of sh 2.6..3.4 m each.
    jetty    0..0.6: how far each upper storey oversails the one below at the front.
    roof     "gable" (gable end to the street) or "eaves" (ridge along the street); pitch 0.6..1.6 (rise / half span).
    detail   2 = street front (timber frame, sills, flower boxes, door), 1 = across a yard (windows), 0 = a roof in
             the back row (walls, roof, a lit window or two, chimney) at about 60 triangles.
    win      windows per upper storey on the front 1..4.  sides / back: windows on the side faces / back face.
    Returns {"top": ridge height, "chimney": (x, y, z) or None, "floor": z}."""
    F = frame(x, y, 0.0, yaw)
    f = facing(yaw)
    jmax = jetty * (storeys - 1)
    corners = [F(sx * w / 2, ly, 0) for sx in (-1, 1) for ly in (-jmax * 0.5, d)]
    gs = [nk.ground(c.x, c.y) for c in corners]
    z0 = max(gs) if z is None else z
    zmin = min(gs)
    pl = 0.25
    if detail >= 1 or z0 - zmin > 0.05:
        nk.box((w + 0.12, d + 0.12, z0 + pl - zmin + 0.6), F(0, d / 2, zmin - 0.6), base, yaw=yaw)
    zf = z0 + pl
    left, right = Vector((-1, 0, 0)), Vector((1, 0, 0))
    rot = Matrix.Rotation(yaw, 4, "Z")
    L, Rr, B = rot @ left, rot @ right, -f
    if detail == 0:
        nk.box((w, d, storeys * sh), F(0, d / 2, zf), wall, yaw=yaw)
    else:
        for k in range(storeys):
            j = jetty * k
            nk.box((w, d + j, sh), F(0, (d - j) / 2, zf + k * sh), ground if (k == 0 and detail >= 2) else
                   (upper or wall) if k > 0 else wall, yaw=yaw)
    zt = zf + storeys * sh
    fl = -jmax if detail else 0.0              # the front line of the top storey
    o = 0.5 if detail >= 1 else 0.3
    if roof == "gable":
        rh = pitch * w / 2
        for sx, out in ((-1, L), (1, Rr)):
            e = [F(sx * (w / 2 + o), fl - o, zt - o * pitch), F(sx * (w / 2 + o), d + o, zt - o * pitch)]
            r = [F(0, d + o, zt + rh), F(0, fl - o, zt + rh)]
            quad_out(e + r, roof_mat, out + Vector((0, 0, 1)))
            quad_out(e + r, "wood_dark", -(out + Vector((0, 0, 1))))
        for ly, out in ((fl, f), (d, B)):
            quad_out([F(-w / 2, ly, zt), F(w / 2, ly, zt), F(0, ly, zt + rh)], gable_mat if detail >= 1 else wall, out)
            if detail >= 1 and (out is f or back):
                gy = ly - 0.03 if out is f else ly + 0.03
                arch_panel(F(0, gy, zt + rh * 0.18), yaw if out is f else yaw + PI, min(0.8, w * 0.16),
                           max(0.4, rh * 0.32), "window_warm", 6, 0.5)
        if detail >= 2 and timber:
            fy = fl - 0.04
            strip(F(-w / 2, fy, zt), F(0, fy, zt + rh), 0.22, timber, yaw)
            strip(F(w / 2, fy, zt), F(0, fy, zt + rh), 0.22, timber, yaw)
            strip(F(-w / 2 - o, fy - o, zt - o * pitch), F(0, fy - o, zt + rh + 0.05), 0.2, "wood", yaw)
            strip(F(w / 2 + o, fy - o, zt - o * pitch), F(0, fy - o, zt + rh + 0.05), 0.2, "wood", yaw)
        ridge_top = zt + rh
        if dormer:                                   # dormers on both side slopes, one per dormer_step of eaves
            span_y = d - fl
            roof_dormers(F, yaw, span_y - 1.0, w / 2, pitch, zt,
                         [(lambda u: (-w / 2, fl + span_y / 2 + u), (1, 0), yaw - PI / 2),
                          (lambda u: (w / 2, fl + span_y / 2 + u), (-1, 0), yaw + PI / 2)], roof_mat, wall, dormer_step)
    else:
        span = d - fl
        rh = pitch * span / 2
        mid = (fl + d) / 2
        for ly0, out in ((fl - o, f), (d + o, B)):
            e = [F(-w / 2 - o, ly0, zt - o * pitch), F(w / 2 + o, ly0, zt - o * pitch)]
            r = [F(w / 2 + o, mid, zt + rh), F(-w / 2 - o, mid, zt + rh)]
            quad_out(e + r, roof_mat, out + Vector((0, 0, 1)))
            quad_out(e + r, "wood_dark", -(out + Vector((0, 0, 1))))
        for sx, out in ((-1, L), (1, Rr)):
            quad_out([F(sx * w / 2, fl, zt), F(sx * w / 2, d, zt), F(sx * w / 2, mid, zt + rh)], gable_mat if detail >= 1 else wall, out)
        if w > cross:                                # a long eaves roof gets a cross-gable over the middle of its front
            cross_gable(F, f, fl, zt, pitch, min(2.8, w * 0.32), roof_mat, wall, timber if detail >= 2 else None, yaw)
        if dormer:                                   # front-slope dormers, one per dormer_step of eaves (not over the cross-gable)
            n_side = w > cross
            roof_dormers(F, yaw, (w - 3.2) / 2 if n_side else w - 0.8, span / 2, pitch, zt,
                         [(lambda u, c=c: (c + u, fl), (0, 1), yaw) for c in ((-(w + 3.2) / 4, (w + 3.2) / 4) if n_side else (0.0,))],
                         roof_mat, wall, dormer_step)
        ridge_top = zt + rh
    # windows and timbers, storey by storey
    for k in range(storeys):
        zb = zf + k * sh
        j = jetty * k if detail else 0.0
        fy = -j - 0.035
        if detail >= 2:
            front2(F, f, yaw, w, d, k, zb, sh, fy, win, shop, timber, wall, sides, back, storeys, zmin_front=min(gs[0], gs[2]),
                   zf=zf)
            continue
        if detail >= 1:
            if k == 0:
                dx = -w * 0.25 if shop else w * 0.28
                arch_panel(F(dx, fy, zb), yaw, 1.15, 1.9, "window_warm", 6, 0.0)
                quad_out([F(-w * 0.32 - 0.45, fy, zb + 0.9), F(-w * 0.32 + 0.45, fy, zb + 0.9),
                          F(-w * 0.32 + 0.45, fy, zb + 2.1), F(-w * 0.32 - 0.45, fy, zb + 2.1)], "window_warm", f)
            else:
                ww = min(1.0, w / win * 0.42)
                for i in range(win):
                    cx = -w / 2 + (i + 0.5) * w / win
                    quad_out([F(cx - ww / 2, fy, zb + 0.85), F(cx + ww / 2, fy, zb + 0.85), F(cx + ww / 2, fy, zb + 2.25),
                              F(cx - ww / 2, fy, zb + 2.25)], "window_warm", f)
            for sx, out in ((-1, L), (1, Rr)):
                if not sides[0 if sx < 0 else 1] or k == 0:
                    continue
                c = F(sx * (w / 2 + 0.035), d * 0.5, 0)
                t = Vector((0, 0, 0)) + B * 0.6
                quad_out([c - t + Vector((0, 0, zb + 0.85)), c + t + Vector((0, 0, zb + 0.85)), c + t + Vector((0, 0, zb + 2.2)),
                          c - t + Vector((0, 0, zb + 2.2))], "window_warm", out)
            if back and k > 0:
                c = F(0, d + 0.035, 0)
                t = L * 0.5
                quad_out([c - t + Vector((0, 0, zb + 0.85)), c + t + Vector((0, 0, zb + 0.85)), c + t + Vector((0, 0, zb + 2.2)),
                          c - t + Vector((0, 0, zb + 2.2))], "window_warm", B)
        elif k == storeys - 1:
            for out, c in ((f, F(w * 0.18, -0.035, 0)), (B, F(-w * 0.18, d + 0.035, 0))):
                t = (L if out is f else Rr) * 0.45
                quad_out([c - t + Vector((0, 0, zb + 0.9)), c + t + Vector((0, 0, zb + 0.9)), c + t + Vector((0, 0, zb + 2.1)),
                          c - t + Vector((0, 0, zb + 2.1))], "window_warm", out)
    ch = None
    if chimney:
        cx = w * 0.26 if roof == "gable" else w * 0.3
        cy = d * 0.62
        zc0 = zt + (rh * (1 - abs(cx) / (w / 2)) if roof == "gable" else rh * 0.5) - 0.6
        p = F(cx, cy, zc0)
        nk.box((0.8, 0.6, ridge_top - zc0 + 1.0), p, "brick", yaw=yaw)
        nk.box((0.98, 0.78, 0.16), F(cx, cy, ridge_top + 1.0), "brick", yaw=yaw)
        if detail >= 1:
            for px in (-0.18, 0.18):
                nk.cyl(0.11, 0.42, F(cx + px, cy, ridge_top + 1.16), "roof_red", seg=6, r2=0.08)
        ch = (p.x, p.y, ridge_top + 1.5)
        if smoke:
            nk.emitter("smoke", ch, radius=0.5)
    c = F(0, d / 2, 0)
    if collide:                                  # the ground storey's footprint: the jetties oversail above 3 m
        nk.collider_box(c.x, c.y, w, d, yaw, z0=zmin - 1.5, z1=ridge_top)
    if occlude and storeys * sh >= 3:
        p, q = F(-w * 0.45, d * 0.5, 0), F(w * 0.45, d * 0.5, 0)
        nk.occluder((p.x, p.y), (q.x, q.y), zmin - 1.0, zt)
        p, q = F(0, d * 0.08, 0), F(0, d * 0.92, 0)
        nk.occluder((p.x, p.y), (q.x, q.y), zmin - 1.0, zt)
    return {"top": ridge_top, "chimney": ch, "floor": z0}


# ------------------------------------------------------------------ street furniture of the hub's own
def awning(x, y, z, yaw, w=3.0, out=0.9, drop=0.7, colors=("velvet_red", "cloth_white"), stripe=0.5):
    """A striped shop awning hung from a wall facing yaw: top edge on the wall at (x, y, z), sloping out `out` m
    and down `drop` m, a scalloped valance, iron brackets. Both sides drawn."""
    F = frame(x, y, z, yaw)
    n = max(2, int(round(w / stripe)))
    for i in range(n):
        x0, x1 = -w / 2 + i * w / n, -w / 2 + (i + 1) * w / n
        m = colors[i % len(colors)]
        P = [F(x0, 0, 0), F(x1, 0, 0), F(x1, -out, -drop), F(x0, -out, -drop)]
        nk.add(P, [[0, 1, 2, 3]], m)
        nk.add(P, [[3, 2, 1, 0]], m)
        V = [F(x0, -out, -drop), F(x1, -out, -drop), F((x0 + x1) / 2, -out, -drop - 0.28)]
        nk.add(V, [[0, 1, 2]], m)
        nk.add(V, [[2, 1, 0]], m)
    for sx in (-1, 1):
        nk.tube([F(sx * (w / 2 - 0.1), 0, -drop - 0.5), F(sx * (w / 2 - 0.1), -out, -drop)], 0.025, "iron", sides=3)


def banner_pole(x, y, z, face, h=5.2, cloth="velvet_red", lean=0.0, lamp=True, collide=True):
    """A gilt-topped banner pole on a kerb: a crimson banner hanging from a short arm, its face toward `face` (yaw),
    a little lantern on top."""
    nk.box((0.42, 0.42, 0.35), (x, y, z), "marble", bevel=0.04)
    nk.cyl(0.07, h, (x, y, z + 0.35), "iron", seg=6)
    nk.sphere(0.13, (x, y, z + h + 0.38), "gold", seg=6, rings=4)
    f = facing(face)
    s = Vector((-f.y, f.x, 0))
    arm = Vector((x, y, z + h - 0.15))
    tip = arm + s * 0.6 + f * 0.02
    nk.tube([arm, tip], 0.04, "gold", sides=4)
    banner((arm.x + s.x * 0.32 + f.x * 0.04, arm.y + s.y * 0.32 + f.y * 0.04, arm.z - 0.06), face, 0.62, 2.0, cloth)
    banner((arm.x + s.x * 0.32 - f.x * 0.04, arm.y + s.y * 0.32 - f.y * 0.04, arm.z - 0.06), face + PI, 0.62, 2.0, cloth)
    if lamp:
        lantern((x, y, z + h + 0.5), 0.75)
    if collide:
        nk.collider_circle(x, y, 0.25, z0=z - 0.5, z1=z + 2.5)


USE_WISTERIA = True       # build_hub sets this from PARAMS["wisteria_kit"]


def vine(pos, yaw, scale=1.6, seed=1):
    """A wisteria cascade hung at pos (x, y, z = its top) on a wall facing yaw: asset_garden.wisteria (1.5 to 3 m
    racemes) when the kit has it and USE_WISTERIA is on, else the kit prop vine_hang."""
    m = _asset("asset_garden") if USE_WISTERIA else None
    if m and hasattr(m, "wisteria"):
        x, y, z = pos
        try:
            return m.wisteria(x, y, z, yaw=yaw, palette="hub", seed=seed, lod=1, width=1.2 * scale, drop=1.4 * scale)
        except TypeError:
            return m.wisteria(x, y, z, yaw=yaw, palette="hub", seed=seed, lod=1)
    return nk.prop("vine_hang", pos, yaw, scale)


def rose_climber(path, z, width=0.7, blooms=3.0, seed=1, lod=1):
    """A climbing rose along a world polyline [(x, y)] at height z (a pergola beam, a wall top), hub palette."""
    m = _asset("asset_garden")
    if m:
        return m.rose_climber(path, width=width, blooms=blooms, z=z, seed=seed, palette="hub", lod=lod)


def parterre(rect, z, pattern="knot", centre="ball", seed=1, lod=1):
    """A clipped-box knot bed in a rectangle (x0, y0, x1, y1) at z, hub palette, with its border colliders."""
    m = _asset("asset_garden")
    if not m:
        return nk.prop("flowerbed", ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2, z), 0.0, 1.0)
    g = m.parterre(rect, pattern=pattern, centre=centre, border_h=0.45, z=z, seed=seed, palette="hub", lod=lod)
    for c in g.get("colliders", ()):
        cx, cy, ln, wd, yaw = c
        nk.collider_box(cx, cy, ln, wd, yaw, z0=z - 0.5, z1=z + 0.9)
    return g


def cypress(x, y, z, h=6.5, r=0.75, mat="leaf", seg=7, collide=True, lod=1, seed=None):
    """A slim Italian cypress: asset_garden.cypress in the hub palette (lod 1: ~34 triangles); own lathe fallback."""
    if _asset("asset_garden"):
        return plant("cypress", x, y, z, lod=lod, collide=collide, height=h, width=2 * r * 0.9,
                     seed=seed if seed is not None else int(abs(x) * 7 + abs(y) * 3) % 97 + 1)
    nk.cyl(0.12, 0.6, (x, y, z), "wood_dark", seg=5)
    nk.lathe([(r * 0.55, 0.4), (r, h * 0.18), (r * 0.96, h * 0.45), (r * 0.7, h * 0.72), (r * 0.32, h * 0.92), (0.03, h)],
             (x, y, z), mat, seg=seg)
    if collide:
        nk.collider_circle(x, y, r * 0.6, z0=z - 0.5, z1=z + 2.4)


def wall_lamp(x, y, z, yaw, s=0.85):
    """A lantern on an iron bracket fixed to a wall that faces yaw."""
    f = facing(yaw)
    nk.box((0.22, 0.1, 0.5), (x, y, z - 0.25), "iron", yaw=yaw)
    tip = Vector((x, y, z)) + f * 0.55
    nk.tube([Vector((x, y, z)) + f * 0.02, tip + Vector((0, 0, 0.12)), tip], 0.03, "iron", sides=3)
    lantern((tip.x, tip.y, tip.z - 0.75 * s), s)


def turret(x, y, z0, r=1.3, h=5.0, z_base=None, roof_h=3.4, mat=None, roof=SLATE, corbel=True):
    """A corner turret (oriel) corbelled out of a house wall at z0, slate cone, lit slit windows."""
    mat = mat or "plaster__w0"
    if corbel:                                   # three stepped stone rings, a bracket of 0.9 m, not a cone
        for k, f in enumerate((0.92, 0.72, 0.5)):
            nk.cyl(r * f, 0.3, (x, y, z0 - 0.3 * (k + 1)), "stone_castle", seg=12)
        nk.cyl(r * 0.3, 0.25, (x, y, z0 - 1.15), "gold", seg=8, r2=0.05)
    nk.cyl(r, h, (x, y, z0), mat, seg=12, caps=False)
    nk.cyl(r * 1.04, 0.22, (x, y, z0), "stone_castle", seg=12)
    nk.torus(r + 0.02, 0.06, (x, y, z0 + h), "gold", seg=20, sides=4)
    cone_roof(x, y, z0 + h, r, roof_h, roof, seg=10)
    for k in range(3):
        a = k * TAU / 3 + 0.3
        c = Vector((x + math.cos(a) * (r + 0.02), y + math.sin(a) * (r + 0.02), z0 + h * 0.4))
        yaw = math.atan2(math.cos(a), -math.sin(a))
        arch_panel(c, yaw, 0.45, 1.0, "window_warm", 6, 0.5)


def boat(x, y, z_water, yaw, L=5.2, seat="velvet_red", seed=1):
    """A lantern boat on the canal at the waterline. ONE call site: asset_ship.lantern_boat when it exists."""
    m = _asset("asset_ship")
    if m and hasattr(m, "lantern_boat"):
        return m.lantern_boat(x, y, z_water, yaw=yaw, length=L, seat=seat, seed=seed)
    return lantern_boat(x, y, z_water - 0.18, yaw, L, L * 0.29, seat)


def barge(x, y, z, yaw, L=8.0, W=2.3, cloth="velvet_red", group=None):
    """A canopied lantern barge (about 8 m): the boat hull, a gilt-posted canopy with scalloped edges, lanterns
    at the corners and a bulb string along the ridge."""
    boat(x, y, z + 0.18, yaw, L, cloth, seed=int(abs(x) * 7) % 97)
    F = frame(x, y, z, yaw)
    hz = 0.55
    posts = [F(sx * W * 0.32, sy * L * 0.2, hz) for sx in (-1, 1) for sy in (-1, 1)]
    for p in posts:
        nk.tube([p, p + Vector((0, 0, 1.9))], 0.04, "gold", sides=4, group=group)
    ridge = [F(0, -L * 0.24, hz + 2.45), F(0, L * 0.24, hz + 2.45)]
    for sx in (-1, 1):
        e = [F(sx * W * 0.4, -L * 0.24, hz + 1.85), F(sx * W * 0.4, L * 0.24, hz + 1.85)]
        V = [e[0], e[1], ridge[1], ridge[0]]
        nk.add(V, [[0, 1, 2, 3]], cloth, group=group)
        nk.add(V, [[3, 2, 1, 0]], cloth, group=group)
        n = 6
        for i in range(n):
            a, b = e[0].lerp(e[1], i / n), e[0].lerp(e[1], (i + 1) / n)
            m = (a + b) / 2 - Vector((0, 0, 0.25))
            nk.add([a, b, m], [[0, 1, 2]], "gold", group=group)
            nk.add([a, b, m], [[2, 1, 0]], "gold", group=group)
    for sy in (-1, 1):
        V = [F(-W * 0.4, sy * L * 0.24, hz + 1.85), F(W * 0.4, sy * L * 0.24, hz + 1.85), F(0, sy * L * 0.24, hz + 2.45)]
        nk.add(V, [[0, 1, 2]], cloth, group=group)
        nk.add(V, [[2, 1, 0]], cloth, group=group)
    bulbs([ridge[0] + Vector((0, 0, 0.05)), ridge[1] + Vector((0, 0, 0.05))], 0.45, 0.06)
    for p in (F(0, -L * 0.5 - 0.1, hz + 1.0), F(0, L * 0.5 + 0.1, hz + 1.0)):
        nk.cyl(0.13, 0.36, p, "bulb", seg=6, r2=0.17, group=group)


# ------------------------------------------------------------------ the canal: two-tier arcade, falls, water gates
def arcade(a, b, z0, bays, h_low=4.0, w=3.0, spring=2.5, depth=1.0, top=8.0, mat=None, glow=DOOR, skip=(), niche=None):
    """The north wall of the cut, along a -> b (2D, the face line; the arcade faces south = right of a->b when a is
    west of b), base at z0: a lower arcade of `bays` real recessed round arches w wide (crown spring + w/2 above
    z0) with warm panels at their backs and a lamp bracket on each pier, a string course, the wall up to `top`.
    skip = bay indices left solid (where a fall niche goes). Returns the bay centres."""
    mat = mat or WALL
    A, B = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    L = (B - A).length
    d = (B - A).normalized()
    nrm = Vector((d.y, -d.x, 0))                 # the face normal (south for a west->east wall)
    yaw = math.atan2(nrm.x, -nrm.y)
    pitch = L / bays
    ops = [((i + 0.5) * pitch, w, spring) for i in range(bays) if i not in skip]
    if niche:                                    # (bay, width, spring): a taller opening for a fall niche
        ops.append(((niche[0] + 0.5) * pitch, niche[1], niche[2]))
    A2, B2 = A - nrm * (depth / 2), B - nrm * (depth / 2)
    arched_wall((A2.x, A2.y), (B2.x, B2.y), z0, top - z0, depth, ops, mat, soffit=mat, trim=None, collide=False,
                back=False)
    cs = []
    for i in range(bays):
        c = A + d * ((i + 0.5) * pitch)
        cs.append(c)
        if i in skip:
            continue
        back = c - nrm * depth
        arch_panel((back.x, back.y, z0), yaw, w, spring, glow, 10)
        nk.tube([Vector((c.x, c.y, z0 + spring)) + d * hx + nrm * 0.06 + Vector((0, 0, hz)) for hx, hz in head(w / 2 + 0.08, 12)],
                0.07, "gold", sides=4)
        nk.box((0.5, 0.36, 0.42), (c.x + nrm.x * 0.12, c.y + nrm.y * 0.12, z0 + spring + w / 2 - 0.1), "marble", yaw=yaw)
    for i in range(bays + 1):
        p = A + d * (i * pitch)
        if 0 < i < bays:
            nk.box((0.7, 0.3, spring + w / 2 + 0.3), (p.x + nrm.x * 0.12, p.y + nrm.y * 0.12, z0), mat, yaw=yaw)
            if not (niche and i in (niche[0], niche[0] + 1)):
                wall_lamp(p.x + nrm.x * 0.28, p.y + nrm.y * 0.28, z0 + spring - 0.1, yaw, 0.7)
    zc = z0 + h_low + 0.25
    runs = [(0.0, L)]
    if niche:                                    # the string course stops at the aedicule
        c = (niche[0] + 0.5) * pitch
        runs = [(0.0, c - niche[1] / 2 - 0.6), (c + niche[1] / 2 + 0.6, L)]
    for u0, u1 in runs:
        if u1 - u0 > 0.1:
            m = A + d * ((u0 + u1) / 2) + nrm * 0.1
            nk.box((u1 - u0, 0.4, 0.3), (m.x, m.y, zc), "marble", yaw=yaw)
    m = (A + B) / 2 + nrm * 0.1
    nk.box((L, 0.3, 0.22), (m.x, m.y, top - 0.6), "marble", yaw=yaw)
    return cs


def fall_niche(x, y_face, z_lip, z_foot, fall_w=3.5, niche_w=5.0, niche_d=1.0, mat=None, spring=None, seed=0, lit=0.0):
    """A recessed round-headed bay in the north wall (face at y_face, opening south) framed as an aedicule: two
    pilasters, a gold mask over the lip, a marble lip stone, a dark coursed back wall 0.4 m behind the lip.
    The water is the runtime's: a WATERFALL mark from the lip down to the canal at z_foot (docs/water).
    lit > 0: a niche light (nklight.niche_light, that intensity) behind the fall, 0.5 m off the back wall."""
    mat = mat or WALL
    r = niche_w / 2
    spring = spring if spring is not None else z_lip + 0.6
    yb = y_face + niche_d
    nk.add([(x - r, yb, z_foot - 2.2), (x + r, yb, z_foot - 2.2), (x + r, yb, spring), (x - r, yb, spring)], [[3, 2, 1, 0]], WALL_DARK)
    for sx in (-1, 1):
        xx = x + sx * r
        V = [(xx, y_face, z_foot - 2.2), (xx, yb, z_foot - 2.2), (xx, yb, spring), (xx, y_face, spring)]
        nk.add(V, [[0, 1, 2, 3] if sx < 0 else [3, 2, 1, 0]], mat)
    H = head(r, 16)
    for (x0, z0), (x1, z1) in zip(H, H[1:]):
        nk.add([(x + x0, y_face, spring + z0), (x + x1, y_face, spring + z1), (x + x1 * 0.2, yb, spring + z1 * 0.2),
                (x + x0 * 0.2, yb, spring + z0 * 0.2)], [[3, 2, 1, 0]], mat)
    nk.tube([Vector((x + hx, y_face - 0.08, spring + hz)) for hx, hz in head(r + 0.1, 16)], 0.09, "gold", sides=5)
    for sx in (-1, 1):                     # pilasters with gold capitals: the aedicule
        nk.box((0.55, 0.35, spring - z_foot + 0.6), (x + sx * (r + 0.3), y_face - 0.12, z_foot - 0.6), "marble", bevel=0.04)
        nk.box((0.75, 0.5, 0.3), (x + sx * (r + 0.3), y_face - 0.15, spring), "gold", bevel=0.04)
        wall_lamp(x + sx * (r + 0.3), y_face - 0.3, spring - 0.6, SOUTH, 0.8)
    nk.box((fall_w + 0.6, 0.9, 0.3), (x, yb - 0.45, z_lip - 0.3), "marble", bevel=0.05)
    nk.sphere(0.5, (x, yb - 0.25, z_lip + 0.6), "gold", seg=10, rings=6, scale=(1, 0.55, 1.1))
    lip = (x, yb - 0.85, z_lip)
    nk.waterfall(lip, z_lip - z_foot, width=fall_w, yaw=SOUTH, style="canal", glow=1.2, mist=1.0, seed=seed,
                 id="hub_fall")
    if lit > 0:
        import nklight
        nklight.niche_light((x, yb - 0.5, z_foot + min(1.2, (z_lip - z_foot) * 0.3)), intensity=lit)
    return lip


def water_gate(x, y, z_water, yaw, w=5.4, spring=2.4, h=None, mat=None):
    """The canal's way out under the neighbour's wall: a round arch with a gold archivolt over the water, a dark
    tunnel behind, a lamp each side and warm light inside. yaw = the way out (the tunnel runs that way)."""
    mat = mat or WALL
    h = h or spring + w / 2 + 2.0
    f = facing(yaw)
    s = Vector((-f.y, f.x, 0))
    c = Vector((x, y, 0))
    a, b = c - s * (w / 2 + 1.6), c + s * (w / 2 + 1.6)
    arched_wall((a.x, a.y), (b.x, b.y), z_water - 0.6, h, 1.0, [(w / 2 + 1.6, w, spring + 0.6)], mat, soffit=WALL_DARK,
                collide=False)
    for side in (-1, 1):
        o = f * (-0.55)
        nk.tube([Vector((c.x, c.y, z_water + spring)) + o + s * hx + Vector((0, 0, hz)) for hx, hz in head(w / 2 + 0.15, 14)],
                0.1, "gold", sides=5)
        p = c + s * side * (w / 2 + 0.8) - f * 0.6
        wall_lamp(p.x, p.y, z_water + spring + 0.5, yaw + PI, 0.85)
    back = c + f * 3.0
    nk.add([back - s * w / 2 + Vector((0, 0, z_water - 0.5)), back + s * w / 2 + Vector((0, 0, z_water - 0.5)),
            back + s * w / 2 + Vector((0, 0, z_water + spring + w / 2)), back - s * w / 2 + Vector((0, 0, z_water + spring + w / 2))],
           [[0, 1, 2, 3]], "black")
    for side in (-1, 1):
        p0 = c + s * side * w / 2
        nk.add([p0 + Vector((0, 0, z_water - 0.5)), p0 + f * 3 + Vector((0, 0, z_water - 0.5)),
                p0 + f * 3 + Vector((0, 0, z_water + spring + w / 2)), p0 + Vector((0, 0, z_water + spring + w / 2))],
               [[0, 1, 2, 3]], WALL_DARK)
    for k in range(9):
        p = c + s * (-w / 2 + 0.3 + k * (w - 0.6) / 8) + f * 0.9
        nk.tube([p + Vector((0, 0, z_water - 0.3)), p + Vector((0, 0, z_water + spring + 0.8))], 0.035, "iron", sides=4)
    nk.tube([c - s * w / 2 + f * 0.9 + Vector((0, 0, z_water + spring + 0.5)),
             c + s * w / 2 + f * 0.9 + Vector((0, 0, z_water + spring + 0.5))], 0.04, "iron", sides=4)


# ------------------------------------------------------------------ asset modules: one call site each
def _asset(name):
    try:
        return __import__(name)
    except ImportError:
        return None


def retaining_wall(a, b, z0, z1, mat=None, thick=1.0, courses=True, face=None):
    """The canal cut's retaining walls: (a, b) = the FACE line, z0 foot, z1 top, face = yaw the face looks along.
    ONE call site: asset_rock.retaining_wall (dressed ashlar, hub palette) when it exists."""
    m = _asset("asset_rock")
    if m and hasattr(m, "retaining_wall") and face is not None:
        d = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        f = facing(face)
        right = Vector((d.y, -d.x, 0))
        side = "right" if right.dot(f) > 0 else "left"
        return m.retaining_wall([(a[0], a[1], z0), (b[0], b[1], z0)], height=z1 - z0, side=side, palette="hub",
                                buttress=0.0, lod=1)
    mat = mat or WALL
    nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), thick, z0, z0, z1, z1, mat)
    if courses:
        A, B = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
        d = (B - A).normalized()
        n = Vector((d.y, -d.x, 0)) * (thick / 2 + 0.06)
        yaw = math.atan2(d.x, -d.y) + PI / 2
        L = (B - A).length
        for side in (-1, 1):
            m_ = (A + B) / 2 + n * side
            nk.box((L, 0.18, 0.3), (m_.x, m_.y, z1 - 0.75), "marble", yaw=yaw)
            nk.box((L, 0.2, 0.4), (m_.x, m_.y, z0 + 0.6), "marble", yaw=yaw)


def tower(x, y, z0, r, h, roof_h=None, collide=True, **kw):
    """Rim and corner towers. ONE call site: asset_castle.tower (ivory, slate cone) when it exists."""
    m = _asset("asset_castle")
    if m and hasattr(m, "tower"):
        out = m.tower(x, y, z0, r=r, h=h, roof="cone", lod=1, pitch=(roof_h or r * 2.3) / max(r, 0.1))
        if collide:
            nk.collider_circle(x, y, r + 0.1)
        return out
    return round_tower(x, y, z0, r, h, roof_h, collide=collide, **kw)


def fountain_basin(x, y, z, r=1.9, seed=0):
    """Garden fountains. ONE call site: asset_court_kit.fountain (marble, tiered) when it exists; its water is a
    FOUNTAIN mark (docs/water), the collider is ours."""
    m = _asset("asset_court_kit")
    if m and hasattr(m, "fountain"):
        out = m.fountain(x, y, z, diameter=2 * r, tiers=1, colors="court", lod=1)
        rim = out.get("rim", {}) if isinstance(out, dict) else {}
        zw = rim.get("z", z + 0.45) - 0.03
        nk.fountain((x, y, zw), rim.get("r", r - 0.25), spout=1.2, jets=6, jet_h=0.7, style="fountain", seed=seed,
                    id="hub_garden")
        nk.collider_circle(x, y, r + 0.05)
        return out
    return garden_fountain(x, y, z, r, seed)


def pergola(x0, y0, x1, y1, z, h=2.8, posts=4.0, mat="marble", beam="wood"):
    """A rose pergola walk from (x0, y0) to (x1, y1) at z. ONE call site: asset_court_kit.pergola when it exists."""
    m = _asset("asset_court_kit")
    if m and hasattr(m, "pergola"):
        L = math.hypot(x1 - x0, y1 - y0)
        return m.pergola((x0 + x1) / 2, (y0 + y1) / 2, z, math.atan2(y1 - y0, x1 - x0), length=L, height=h,
                         colors="court", lod=1)
    A, B = Vector((x0, y0, z)), Vector((x1, y1, z))
    L = (B - A).length
    d = (B - A).normalized()
    s = Vector((-d.y, d.x, 0)) * 1.7
    n = max(1, int(L / posts))
    for k in range(n + 1):
        c = A.lerp(B, k / n)
        for side in (-1, 1):
            p = c + s * side
            nk.cyl(0.14, h, p, mat, seg=6)
            nk.collider_circle(p.x, p.y, 0.2, z0=z - 0.5, z1=z + h)
        nk.tube([c - s * 1.25 + Vector((0, 0, h + 0.1)), c + s * 1.25 + Vector((0, 0, h + 0.1))], 0.08, beam, sides=4)
    for side in (-1, 0.0, 1):
        nk.tube([A + s * side * 0.8 + Vector((0, 0, h + 0.25)), B + s * side * 0.8 + Vector((0, 0, h + 0.25))], 0.06, beam, sides=4)


def outcrop(x, y, z, width, height, seed=1, palette="park", lod=0, peaks=2, boulders=6):
    """Rock beyond the walls: faceted, stratified grey-violet crags. ONE call site: asset_rock.outcrop."""
    m = _asset("asset_rock")
    if m and hasattr(m, "outcrop"):
        return m.outcrop(x, y, z, width=width, height=height, seed=seed, palette=palette, lod=lod, peaks=peaks,
                         boulders=boulders)
    for k in range(4):
        nk.prop("rock_large", (x + (k - 1.5) * width / 4, y, z + 0.3), k * 1.3, 1.0 + height / 6)


# ------------------------------------------------------------------ the canal
def lantern_boat(x, y, z, yaw, L=5.2, W=1.5, seat="velvet_red", group=None):
    """A small flat-bottomed lantern boat: lofted hull with curled ends, gold gunwale, a cushion and a lantern
    on a crook at the stern."""
    F = frame(x, y, z, yaw)
    n = 12
    rows = []
    for i in range(n + 1):
        u = -1 + 2 * i / n
        half = W / 2 * max(0.05, (1 - abs(u) ** 2.2)) ** 0.5
        top = 0.45 + 0.55 * abs(u) ** 4
        keel = -0.32 * (1 - abs(u) ** 2) + 0.15 * abs(u) ** 3
        ly = u * L / 2
        rows.append([F(-half, ly, top), F(-half * 0.85, ly, keel * 0.6), F(0, ly, keel), F(half * 0.85, ly, keel * 0.6), F(half, ly, top)])
    V, Fc = [], []
    for r in rows:
        V += r
    for i in range(n):
        a, b = i * 5, (i + 1) * 5
        for j in range(4):
            Fc.append([a + j, a + j + 1, b + j + 1, b + j])
    nk.add(V, Fc, "wood", group=group)                          # inside of the hull
    nk.add(V, [f[::-1] for f in Fc], "wood_dark", group=group)  # outside
    for s in (0, 4):
        nk.tube([rows[i][s] + Vector((0, 0, 0.02)) for i in range(n + 1)], 0.045, "gold", sides=5, group=group)
    nk.box((W * 0.7, 1.4, 0.25), F(0, 0.3, 0.05), seat, yaw=yaw, group=group)
    nk.box((W * 0.7, 0.3, 0.55), F(0, 1.05, 0.05), seat, yaw=yaw, group=group)
    p = F(0, -L / 2 + 0.6, 0.1)
    nk.tube([p, p + Vector((0, 0, 2.0)), F(0, -L / 2 + 0.25, 2.25)], 0.04, "gold", sides=5, group=group)
    q = F(0, -L / 2 + 0.05, 1.55)
    nk.cyl(0.14, 0.42, q, "bulb", seg=6, r2=0.18, group=group)
    nk.cyl(0.22, 0.18, q + Vector((0, 0, 0.42)), "gold", seg=6, r2=0.03, group=group)


def parasol(x, y, z, r=1.4, h=2.5, cloth="velvet_red", trim="cloth_white", seg=8):
    nk.cyl(0.04, h, (x, y, z), "gold", seg=5)
    apex = Vector((x, y, z + h + 0.45))
    for i in range(seg):
        a0, a1 = i / seg * TAU, (i + 1) / seg * TAU
        p0 = Vector((x + r * math.cos(a0), y + r * math.sin(a0), z + h))
        p1 = Vector((x + r * math.cos(a1), y + r * math.sin(a1), z + h))
        m = cloth if i % 2 == 0 else trim
        nk.add([p0, p1, apex], [[0, 1, 2]], m)
        nk.add([p0, apex, p1], [[0, 1, 2]], m)
        mid = (p0 + p1) / 2 - Vector((0, 0, 0.22))
        nk.add([p0, mid, p1], [[0, 1, 2]], m)
        nk.add([p0, p1, mid], [[0, 1, 2]], m)
    nk.sphere(0.07, apex, "gold", seg=6, rings=4)


def garden_fountain(x, y, z, r=1.9, seed=0):
    """A small round basin with a two-dish centre jet (the gardens); water by a FOUNTAIN mark."""
    nk.lathe([(r, 0), (r, 0.55), (r - 0.18, 0.62), (r - 0.25, 0.1)], (x, y, z), "marble", seg=24)
    nk.torus(r + 0.01, 0.04, (x, y, z + 0.6), "gold", seg=32, sides=4)
    nk.lathe([(0.35, 0.4), (0.2, 0.7), (0.16, 1.3), (0.7, 1.45), (0.62, 1.52), (0.16, 1.5), (0.12, 2.0), (0.34, 2.12),
              (0.3, 2.18), (0.05, 2.2)], (x, y, z), "marble", seg=14)
    nk.fountain((x, y, z + 0.45), r - 0.22, tiers=((1.05, 0.6),), spout=0.6, style="fountain", seed=seed, id="hub_garden")
    nk.collider_circle(x, y, r + 0.05)


CARPET = nkmat.get("velvet", variant="purple", color="#a0204e")   # deep magenta velvet


def carpet(x0, x1, y0, y1, zf, mat=CARPET, trim="gold", border=0.4):
    """A runner on the ground (the Lantern Parade's carpet at Cross Keys): plain deep magenta, a gold border all
    round with a dark inner line, gold tassels at the corners."""
    nk.pave([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], trim, lift=zf)
    nk.pave([(x0 + border, y0 + border), (x1 - border, y0 + border), (x1 - border, y1 - border), (x0 + border, y1 - border)],
            mat, lift=zf + 0.004)
    b2 = border + 0.3                                       # a second, 0.1 m gold line inside the magenta
    for (a, b) in (((x0 + b2, y0 + b2), (x1 - b2, y0 + b2)), ((x1 - b2, y0 + b2), (x1 - b2, y1 - b2)),
                   ((x1 - b2, y1 - b2), (x0 + b2, y1 - b2)), ((x0 + b2, y1 - b2), (x0 + b2, y0 + b2))):
        nk.road_on([a, b], 0.1, trim, lift=zf + 0.006)
    for x in (x0, x1):
        for y in (y0, y1):
            nk.cyl(0.07, 0.04, (x, y, nk.ground(x, y) + zf), trim, seg=6)
            nk.cyl(0.05, 0.18, (x + (0.12 if x > x0 else -0.12), y + (0.12 if y > y0 else -0.12), nk.ground(x, y) + zf),
                   trim, seg=5, r2=0.02)


GARDEN_KINDS = ("knight", "angel", "nymph", "jester", "mermaid", "raven")


def statue(x, y, z, yaw, h=None, kind="knight", seed=1, lod=1, light=0.45, **opts):
    """A statue on its plinth (asset_garden, hub palette) with its collider and its uplight lit: a small glow at
    the fixture and a tight pool aimed at the figure. kind = knight | angel | nymph | jester | mermaid | raven;
    h = total height with the plinth (None: the kit's default). Fallback: a marble pedestal with a flower urn."""
    m = _asset("asset_garden")
    if m and hasattr(m, "statue"):
        if h is not None:
            opts["height"] = h
        g = m.statue(x, y, z, yaw=yaw, kind=kind, palette="hub", seed=seed, lod=lod, **opts)
        cx, cy, cr = g["collider"]
        nk.collider_circle(cx, cy, max(cr, g["radius"] * 0.8), z0=z - 0.5, z1=z + g["height"])
        if light:
            import nklight
            u = g["uplight"]
            nklight.glow(u["pos"], u["color"], size=0.35, intensity=0.8)
            nklight.pool(u["aim"], r=max(1.6, g["height"] * 0.45), color=u["color"], intensity=light)
        for key in ("lantern", "flame"):
            pt = g.get(key)
            if pt and not isinstance(pt[0], (list, tuple)):
                import nklight
                nklight.glow(pt, "#ffb45a", size=0.5, intensity=1.0)
        return g
    nk.box((0.9, 0.9, 1.1), (x, y, z), "marble", yaw=yaw, bevel=0.05)
    nk.box((1.1, 1.1, 0.14), (x, y, z + 1.1), "gold", yaw=yaw, bevel=0.03)
    nk.prop("flower_urn", (x, y, z + 1.24), yaw, 0.9)
    nk.collider_box(x, y, 1.0, 1.0, yaw, z0=z - 0.5, z1=z + 2.2)


def plant(kind, x, y, z=None, yaw=0.0, lod=1, collide=True, seed=1, scale=1.0, **opts):
    """One asset_garden point asset (cypress, blossom, topiary, rose, planter, urn) in the hub palette, standing
    on the ground (or at z), with its collider circle. lod 1 everywhere a guest cannot touch it; 0 by the paths.
    Returns the asset dict (None when the kit is missing)."""
    m = _asset("asset_garden")
    if not m:
        return None
    z = nk.ground(x, y) if z is None else z
    g = getattr(m, kind)(x, y, z, yaw=yaw, scale=scale, palette="hub", seed=seed, lod=lod, **opts)
    if collide:
        cx, cy, cr = g["collider"]
        nk.collider_circle(cx, cy, cr, z0=z - 0.5, z1=z + min(2.4, g["height"]))
    return g


def railing(points, h=1.05, z=None, mat="marble", top="gold", spacing=0.55, collide=True):
    """A turned-baluster balustrade (heavier than nk.rail: balusters, a marble top rail and gold cap)."""
    P = [Vector(p) if len(p) == 3 else Vector(nk.at(p[0], p[1])) for p in points]
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        n = max(1, int(L / spacing))
        d = (b - a).normalized()
        yaw = math.atan2(d.x, -d.y) + PI / 2
        for k in range(n + 1):
            c = a.lerp(b, k / n)
            nk.cyl(0.09, h - 0.15, c, mat, seg=5, r2=0.06)
        nk._wall_seg(a + Vector((0, 0, h - 0.16)), b + Vector((0, 0, h - 0.16)), 0.26, a.z + h - 0.16, b.z + h - 0.16, a.z + h, b.z + h, mat)
        nk.tube([a + Vector((0, 0, h + 0.03)), b + Vector((0, 0, h + 0.03))], 0.05, top, sides=5)
        if collide:
            nk.collider_box((a.x + b.x) / 2, (a.y + b.y) / 2, math.hypot(b.x - a.x, b.y - a.y) + 0.2, 0.32, yaw,
                            z0=min(a.z, b.z) - 0.6, z1=max(a.z, b.z) + h + 0.6)
