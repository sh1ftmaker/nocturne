"""SIREN'S LAGOON (zone "lagoon"): a pirate harbour wrapped round a sunken basin (bible/v2/land_lagoon.md).

  +3    Harbour Street along the north cliff: the lagoon arch at the hub gate, three townhouses, the Fall Bridge
        over the mill-race, Smuggler's cleft and landing, the platform of The Crimson Excuse over the west dock.
  -2.4  the dock: one loop round the water. Wet stair (from the gate) -> The Siren's Kiss -> the cave behind
        the fall -> Pearl Counter -> Smuggler's lower flight -> east dock (Tideglass, Corsen & Compass, the
        gangway) -> south boardwalk -> west dock (Stolen Tide jetty, Broadside of Roses, Dock Salt).
  -0.4  the deck of the moored ship Mutiny (bow south): the rail, the Watch stage, Corsen's Locker in her stern.
  -2.94 the water (bed at -4.7): nobody wades; Stolen Tide (PATH boat) circles it and kisses the fall.
Nooks: The Excuse's Shadow (under the swinging hull) and Corsen's Locker (Mutiny's stern cabin).

The ground is drawn from a table of 1 m cells (cell()): every edge between two levels is a true vertical wall
with a walkable lip on the high side, so quays, cliffs and the pool are crisp and nobody slides down a slope.

Run: Blender -b --factory-startup --python-exit-code 1 -P build_lagoon.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402
import lagoon_parts as lp  # noqa: E402
from mathutils import Vector  # noqa: E402

V = Vector
PI, TAU = math.pi, math.tau
R = random.Random(5)
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0     # yaw of something FACING that way

TOP, DOCK, WATER, BED, POOL = 3.0, -2.4, -2.94, -4.7, 1.4
X0, X1, Y0, Y1 = 26, 100, -100, -22
SHIP = (78.0, -71.0)                 # midships of the Mutiny; bow due south
EXC = (41.2, -55.5)                  # pivot of The Crimson Excuse (plan); she swings north-south
PLAT = (36.0, 46.0, -62.0, -49.0)    # her two galleries at street level, the Shadow beneath
SLOT = (39.6, 42.8)                  # the open slot between the galleries that the hull swings through
STAIR = (39.0, 47.4)                 # the wet stair: head (street) and foot (dock), along y = -47
FALL_X = 55.0

nk.begin("lagoon")
nk.mat_def("lagoon_foam", "#eafcff", 0.3, 0.0, "#bfeeff", 1.3, 0.85)
nk.mat_def("lagoon_bougain", "#c8318f", 0.8, 0.0, "#c8318f", 0.22)
nk.mat_def("lagoon_glow", "#35e6e0", 0.4, 0.0, "#35e6e0", 2.2)
nk.mat_def("lagoon_sail", "#fbeed4", 0.8, 0.0, "#ffd59a", 0.30)


# ================================================================ 1. GROUND
def cell(cx, cy):
    """Height of the 1 m cell whose centre is (cx, cy)."""
    if cy > -45:
        if 48 < cx < 63 and cy < -36:
            return DOCK                                   # the cave under Harbour Street
        if 51 < cx < 59 and -36 < cy < -31:
            return POOL                                   # the mill pool at the foot of the upper cascade
        return TOP
    if cx < STAIR[0] and cy > -49:
        return TOP                                        # the neck from the gate to the head of the wet stair
    if cx < PLAT[0] and cy > -63:
        return TOP                                        # the bank the Excuse Inn stands on
    if 61 < cx < 68 and cy > -48:
        return TOP                                        # Smuggler's landing: a bastion over the dock
    if 51 < cx < 58 and cy > -53:
        return BED                                        # the plunge pool under the fall
    if 46 < cx < 83 and -90 < cy < -53 and not (cx < 51 and cy > -57) and not (cx < 48 and cy > -63):
        return BED                                        # the basin (less the terrace of The Siren's Kiss and its quay)
    return DOCK


def height(x, y):
    return min(cell(cx, cy) for cx in (x - 0.5, x + 0.5) for cy in (y - 0.5, y + 0.5) if X0 < cx < X1 and Y0 < cy < Y1)


def surface(cx, cy):
    h = cell(cx, cy)
    if h == BED:
        return "sand"
    if h == POOL:
        return "rock"
    if h == TOP:
        if cx > 80 and cy < -36 or (cy > -36 and (48.4 < cx < 61 or cx > 67)):
            return "rock"
        if cy > -36 and not 61 < cx < 67:
            return "grass"
        if cx < 30 or (61 < cx < 68 and cy < -45):
            return "plaza_stone"
        return "cobble"
    if cy > -45:
        return "rock"                                     # cave floor
    if cy < -90 or (PLAT[0] < cx < PLAT[1] and PLAT[2] < cy < PLAT[3]):
        return "wood"
    return "plaza_stone"


nk.terrain(height, surface, seam=2.0)


def lips_and_walls():
    """Flat lips over the sloping edge cells, and a vertical wall with a collider on every change of level."""
    for j in range(Y0, Y1):
        run = None
        for i in list(range(X0, X1)) + [X1]:
            lip = None
            if i < X1:
                h = cell(i + 0.5, j + 0.5)
                low = min(nk.terrain_height(x, y) for x in (i, i + 1) for y in (j, j + 1))
                if low < h - 0.02 and h != BED:
                    lip = (h, surface(i + 0.5, j + 0.5))
            if run and (lip != run[1]):
                a, (h, mat) = run
                q = [(a, j, h), (i, j, h), (i, j + 1, h), (a, j + 1, h)]
                nk.add(q, [[0, 1, 2, 3]], mat)
                nk.walk(q)
                run = None
            if lip and not run:
                run = (i, lip)

    def wallmat(lo, hi, x, y):
        if hi == DOCK:
            return "stone_castle"
        if lo == POOL or hi == POOL or 47.5 < x < 63.5 and y > -45.5 or x > 79.5:
            return "rock"
        return "stone_castle"

    def emit(vert, c, a, b, lo, hi, plus):
        """A wall on the line x=c (vert) or y=c from a to b, facing +axis if plus."""
        mat = wallmat(lo, hi, c if vert else (a + b) / 2, (a + b) / 2 if vert else c)
        zb = lo - (0.4 if lo == BED else 0.0)
        if vert:
            q = [(c, a, zb), (c, b, zb), (c, b, hi), (c, a, hi)]
        else:
            q = [(b, c, zb), (a, c, zb), (a, c, hi), (b, c, hi)]
        nk.add(q if plus else q[::-1], [[0, 1, 2, 3]], mat)
        if lo != BED and hi - lo > 1.2:
            if vert:
                nk.collider_box(c, (a + b) / 2, 0.3, b - a + 0.3, z0=lo - 1.0, z1=hi - 0.5)
            else:
                nk.collider_box((a + b) / 2, c, b - a + 0.3, 0.3, z0=lo - 1.0, z1=hi - 0.5)
        if hi == TOP and lo <= DOCK and hi - lo > 4 and b - a > 2.5:
            nk.occluder((c, a) if vert else (a, c), (c, b) if vert else (b, c), lo, hi - 0.1)

    for vert in (True, False):
        for c in range((X0 if vert else Y0) + 1, X1 if vert else Y1):
            run = None
            n0, n1 = (Y0, Y1) if vert else (X0, X1)
            for t in list(range(n0, n1)) + [n1]:
                key = None
                if t < n1:
                    ha = cell(c - 0.5, t + 0.5) if vert else cell(t + 0.5, c - 0.5)
                    hb = cell(c + 0.5, t + 0.5) if vert else cell(t + 0.5, c + 0.5)
                    if ha != hb:
                        key = (min(ha, hb), max(ha, hb), ha > hb)
                if run and key != run[1]:
                    emit(vert, c, run[0], t, *run[1])
                    run = None
                if key and not run:
                    run = (t, key)


lips_and_walls()


def flat(x0, x1, y0, y1, z, mat, thick=0.35, side=None):
    nk.deck([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, mat, thick=thick, side=side)


def rock(pts, z0, z1, side=1, cap=0.0, cap_rise=0.0, collide=True, occlude=None, **kw):
    out = lp.rockwall(pts, z0, z1, side, cap=cap, cap_rise=cap_rise, **kw)
    tops = list(z1) if isinstance(z1, (list, tuple)) else [z1] * len(pts)
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        zt = min(tops[k], tops[k + 1])
        if collide:
            yaw = math.atan2(b[0] - a[0], -(b[1] - a[1])) + PI / 2
            nk.collider_box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L + 0.6, 1.3, yaw, z0=z0 - 1, z1=max(tops[k], tops[k + 1]))
        if (occlude if occlude is not None else collide) and zt - z0 > 3 and L > 2.5:
            nk.occluder(a, b, z0, zt - (0.6 if cap else 0.1))
    return out


# ================================================================ 2. STRUCTURES
def street():
    """Harbour Street: decks over the cave, the Fall Bridge over the mill-race, the pool and the upper cascade."""
    for x0, x1 in ((48, 51.5), (58.5, 63)):
        flat(x0, x1, -45, -36, TOP, "cobble", 0.5, "rock")
    for x0, x1 in ((51.5, 53.4), (56.6, 58.5)):
        flat(x0, x1, -45, -44, TOP, "cobble", 0.5, "rock")
    top = nk.bridge((51.5, -40, TOP), (58.5, -40, TOP), 8.0, "stone_castle", hump=0.55, deck_mat="cobble", parapet=0.0,
                    spring=TOP - 1.0, segs=10)
    for y in (-43.84, -36.16):                                   # parapets, low enough to lean on
        P = [(51.5 + 7 * k / 10, y, top(k / 10)) for k in range(11)]
        for a, b in zip(P, P[1:]):
            nk._wall_seg(a, b, 0.34, a[2], b[2], a[2] + 0.95, b[2] + 0.95, "stone_castle")
            nk._wall_seg(a, b, 0.46, a[2] + 0.95, b[2] + 0.95, a[2] + 1.05, b[2] + 1.05, "stone_castle")
        nk.collider_box(55, y, 7.2, 0.4, z0=TOP - 0.6, z1=TOP + 2.6)
        for x in (51.5, 58.5):
            nk.box((0.6, 0.6, 1.5), (x, y, TOP), "stone_castle", bevel=0.05)
            lp.lantern((x, y, TOP + 1.5), 1.1)
    # the mill-race: bed, banks and water from the pool, under the bridge, to the lip
    nk.add([(53.4, -45.3, 2.0), (56.6, -45.3, 2.0), (56.6, -35.8, 2.0), (53.4, -35.8, 2.0)], [[0, 1, 2, 3]], "rock")
    nk.add([(53.4, -45.3, 0.9), (56.6, -45.3, 0.9), (56.6, -45.3, 2.0), (53.4, -45.3, 2.0)], [[0, 1, 2, 3]], "rock")
    for x, s in ((53.4, 1), (56.6, -1)):
        q = [(x, -45.3, 0.9), (x, -35.8, 0.9), (x, -35.8, TOP), (x, -45.3, TOP)]
        lp.add2(q, [[0, 1, 2, 3]], "rock")
    nk.add([(53.4, -45.35, 2.52), (56.6, -45.35, 2.52), (56.6, -35.8, 2.6), (53.4, -35.8, 2.6)], [[0, 1, 2, 3]], "water")
    nk.add([(51, -36, 2.62), (59, -36, 2.62), (59, -31, 2.62), (51, -31, 2.62)], [[0, 1, 2, 3]], "water")
    for x0, x1 in ((51.5, 53.4), (56.6, 58.5)):                  # rails round the open end of the race
        nk.rail([(x0, -44.9, TOP), (x1, -44.9, TOP)], 0.95, "stone_castle", "gold", spacing=0.95)
    for x in (53.4, 56.6):
        nk.rail([(x, -44.9, TOP), (x, -44.1, TOP)], 0.95, "stone_castle", "gold", spacing=0.8)
    # the cliff edge of the street, either side of the bridge and on to the stair heads
    for a, b in (((46.3, -44.7), (51.3, -44.7)), ((58.7, -44.7), (61.0, -44.7)), ((68.0, -44.7), (79.4, -44.7))):
        nk.rail([(a[0], a[1], TOP), (b[0], b[1], TOP)], 1.0, "stone_castle", "gold", spacing=1.5)
    # the crag: the upper cascade comes down it into the pool
    rock([(48.5, -36.1), (51, -36.1), (51, -31), (59, -31), (59, -36.1), (61, -36.1), (61, -22.6)], 1.2,
         [6.4, 7.2, 10.6, 11.0, 7.4, 6.8, 6.2], side=-1, cap=5.5, cap_rise=1.2)
    lp.fall(FALL_X, -31.5, 10.5, 2.6, 2.2, 3.6, 1.7, SOUTH, cols=6, rows=8)
    lp.fall(FALL_X + 0.2, -31.6, 10.5, 2.6, 1.0, 2.0, 2.0, SOUTH, cols=4, rows=8)
    for dx, r in ((-1.5, 0.8), (1.6, 0.9)):
        lp.blob((FALL_X + dx, -31.3, 10.5), r, "rock", (1, 1, 0.8))
    lp.foam(FALL_X, -33.4, 2.7, 1.8, 0.8, 10)
    nk.emitter("mist", (FALL_X, -33, 3.2), radius=3)
    for x, y, r in ((51.6, -35.2, 0.7), (58.5, -35.4, 0.8), (52.2, -31.6, 0.9), (57.9, -31.8, 0.7)):
        lp.blob((x, y, 2.6), r, "rock", (1, 1, 0.8))
    # Smuggler's cleft and the ridge that closes the north-east
    rock([(67, -22.6), (67, -36.1), (80, -36.1), (80, -44.6)], TOP - 0.3, [8.0, 8.6, 9.6, 10.2], side=-1, cap=6, cap_rise=1.5)
    rock([(80.0, -45.2), (91.5, -45.2)], DOCK - 0.2, [10.0, 8.6], side=-1, cap=7, cap_rise=1.0)
    for x, y, z, s in ((50, -27, 8.6, 1.0), (59.6, -26, 8.4, 1.1), (71, -29, 10.2, 1.3), (77, -27, 10.6, 1.1), (86, -38, 10.6, 1.4),
                       (94, -36, 10.4, 1.3), (84, -29, 11, 1.5), (93, -27, 11, 1.2), (74.5, -33.5, 9.4, 0.9)):
        nk.prop("tree_pine", (x, y, z), R.uniform(0, 6), s)


def cave():
    """Behind the fall: a rock shelter under the street. In by the seam at the fall's left edge, out by the round mouth."""
    zc = 1.55
    rock([(48.15, -36.2), (48.15, -45.2)], DOCK - 0.2, zc + 0.3, side=1, collide=False, bulge=0.6, lean=0.02)
    rock([(48, -36.15), (63, -36.15)], DOCK - 0.2, zc + 0.3, side=-1, collide=False, bulge=0.7, lean=0.02)
    rock([(62.85, -45.2), (62.85, -36.2)], DOCK - 0.2, zc + 0.3, side=1, collide=False, bulge=0.6, lean=0.02)
    for a, b in (((48.15, -45), (48.15, -36.2)), ((48.15, -36.15), (62.85, -36.15)), ((62.85, -36.2), (62.85, -45))):
        nk.occluder(a, b, DOCK - 0.3, TOP - 0.1)                  # the rock the cave is cut in
    xs = [48 + 1.5 * i for i in range(11)]
    ys = [-45.3 + 1.55 * j for j in range(7)]
    g = [[V((x, y, zc + R.uniform(-0.12, 0.35))) for x in xs] for y in ys]
    for j in range(6):
        for i in range(10):
            lp.add2([g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]], [[0, 1, 2], [0, 2, 3]],
                    "rock")
    # the brow over the mouth, the pillar that leaves the seam, the round mouth to the north-east dock
    rock([(48, -45.25), (63, -45.25)], zc - 0.25, TOP - 0.1, side=-1, collide=False, bulge=0.45, lean=0.0, step=1.5)
    for x0, x1 in ((50.2, 51.4), (57.6, 59.0), (62.0, 63.0)):
        rock([(x0, -45.6), (x1, -45.6)], DOCK - 0.4, zc + 0.1, side=-1, collide=False, bulge=0.4, lean=0.0, step=0.6)
        rock([(x1, -44.8), (x0, -44.8)], DOCK - 0.4, zc + 0.1, side=-1, collide=False, bulge=0.3, lean=0.0, step=0.6)
        nk.collider_box((x0 + x1) / 2, -45.2, x1 - x0 + 0.2, 1.0, z0=DOCK - 1, z1=zc)
    nk.torus(1.5, 0.3, (60.5, -45.2, DOCK + 1.55), "rock", seg=14, sides=5, rot=(PI / 2, 0, 0))
    lp.add2([(59, -45.2, DOCK + 2.4), (62, -45.2, DOCK + 2.4), (62, -45.2, zc + 0.2), (59, -45.2, zc + 0.2)], [[0, 1, 2, 3]], "rock")
    # a dais at the back: one stone step, the shell bench in its lantern alcove, the fall for a door
    flat(52.5, 58.5, -39.4, -36.9, DOCK + 0.3, "stone_castle", 0.5)
    for k in range(9):                                            # the shell: a fan of ribs behind the bench
        a = PI * (0.08 + 0.84 * k / 8)
        nk.tube([(55.5, -37.05, DOCK + 0.5), (55.5 + 1.9 * math.cos(a), -37.0, DOCK + 0.5 + 2.5 * math.sin(a))], 0.09,
                "lagoon_bougain" if k % 2 else "stone_castle", sides=5)
    nk.torus(1.95, 0.1, (55.5, -37.0, DOCK + 0.5), "gold", seg=14, sides=4, rot=(PI / 2, 0, 0), arc=PI)
    nk.put("bench", 55.5, -37.75, SOUTH, 1.1, ref=DOCK + 0.3)
    for x in (53.2, 57.8):
        nk.put("candelabra", x, -37.5, ref=DOCK + 0.3)
    for x, y in ((49.2, -37.2), (61.8, -37.4), (49, -41.5), (62, -42)):
        lp.lantern((x, y, DOCK), 1.3, "window_warm")
        nk.collider_circle(x, y, 0.3, z0=DOCK - 1, z1=DOCK + 1.5)
    for k in range(5):                                            # brass bells where a shoulder finds them
        x = 59.2 + k * 0.42
        nk.tube([(x, -41.2, zc), (x, -41.2, DOCK + 1.95 - 0.06 * k)], 0.012, "wood_dark", sides=3)
        nk.cyl(0.11, 0.2, (x, -41.2, DOCK + 1.75 - 0.06 * k), "gold", seg=8, r2=0.04)
    for sx in (-0.34, 0.34):                                      # her boot-soles, inlaid in brass on the dry ledge
        nk.cyl(0.26, 0.012, (51.2 + sx, -42.6, DOCK + 0.012), "gold", seg=10)
        nk.cyl(0.21, 0.012, (51.2 + sx, -41.95, DOCK + 0.012), "gold", seg=10)
    lp.plank_sign("The cave returns you prettier.", 49.0, -43.6, DOCK + 2.3, EAST - 0.5, 2.3, 0.42)
    lp.plank_sign("The fall is a door. Use a sleeve.", 47.4, -45.45, DOCK + 2.6, SOUTH, 2.3, 0.42)
    nk.light((55.5, -39, DOCK + 2.4), "#ffb86a", 1.0, 9)
    nk.light((60.5, -42.5, DOCK + 2.2), "#5ff0ff", 0.8, 8)
    nk.emitter("mist", (54.5, -44.6, DOCK + 0.6), radius=3)
    nk.emitter("fireflies", (55.5, -40, DOCK + 1.5), radius=4)


def the_fall():
    lp.fall(FALL_X, -45.25, 2.5, WATER - 0.05, 3.1, 5.6, 1.25, SOUTH, cols=12, rows=9)
    lp.fall(FALL_X, -45.3, 2.5, WATER - 0.05, 2.4, 6.4, 1.6, SOUTH, cols=8, rows=8)
    for k in range(12):
        lp.fall(FALL_X + R.uniform(-1.3, 1.3), -45.33, 2.55, WATER + R.uniform(0, 2.5), 0.1, 0.3, R.uniform(1.1, 1.7), SOUTH,
                cols=1, rows=6, mat="lagoon_foam")
    lp.foam(FALL_X, -47.0, WATER + 0.05, 3.2, 1.0, 26)
    for x, y, r in ((51.5, -45.9, 1.0), (58.2, -46.0, 1.2), (52.3, -47.4, 0.6)):
        lp.blob((x, y, WATER + 0.2), r, "rock", (1, 1, 0.9))
    nk.emitter("mist", (FALL_X, -47.2, WATER + 0.5), radius=4)
    nk.emitter("mist", (FALL_X, -46.5, WATER + 2.4), radius=3)
    nk.emitter("sparkle", (FALL_X, -50, WATER + 0.3), radius=5)
    nk.light((FALL_X, -49.5, WATER + 2.2), "#6fd8ff", 1.5, 18)


def harbour_light():
    """The light at the harbour gate. It stands square in the way inside the hub gate: you walk round it and the
    harbour opens. It carries the lagoon's two gate signs and keeps the city behind it out of the harbour's sky."""
    cx, cy = 32.7, -40.3
    sx, sy, H = 3.4, 6.6, 8.5
    nk.box((sx + 0.5, sy + 0.5, 0.7), (cx, cy, TOP), "stone_castle", bevel=0.06)
    nk.box((sx, sy, H), (cx, cy, TOP), "stone_castle", bevel=0.05)
    for z in (3.4, 6.1):
        nk.box((sx + 0.16, sy + 0.16, 0.22), (cx, cy, TOP + z), "stone_castle")
    nk.box((sx + 0.7, sy + 0.7, 0.4), (cx, cy, TOP + H), "stone_castle", bevel=0.05)
    nk.collider_box(cx, cy, sx + 0.5, sy + 0.5, z0=TOP - 1, z1=TOP + H)
    nk.occluder((cx, cy - sy / 2), (cx, cy + sy / 2), TOP - 0.5, TOP + H - 0.1)
    for dx in (-1, 1):                                                         # battlement posts with lanterns
        for dy in (-1, 1):
            nk.box((0.5, 0.5, 0.9), (cx + dx * (sx / 2 + 0.05), cy + dy * (sy / 2 + 0.05), TOP + H + 0.4), "stone_castle")
            lp.lantern((cx + dx * (sx / 2 + 0.05), cy + dy * (sy / 2 + 0.05), TOP + H + 1.3), 0.9)
    nk.rail([(cx - sx / 2 - 0.2, cy - sy / 2 - 0.2, TOP + H + 0.4), (cx + sx / 2 + 0.2, cy - sy / 2 - 0.2, TOP + H + 0.4),
             (cx + sx / 2 + 0.2, cy + sy / 2 + 0.2, TOP + H + 0.4), (cx - sx / 2 - 0.2, cy + sy / 2 + 0.2, TOP + H + 0.4),
             (cx - sx / 2 - 0.2, cy - sy / 2 - 0.2, TOP + H + 0.4)], 0.8, "wood_dark", "gold", spacing=0.8, collide=False, thick=0.07)
    z = TOP + H + 0.4                                                          # the drum, the lantern room, the cap
    nk.cyl(1.45, 2.8, (cx, cy, z), "stone_castle", seg=8, r2=1.25, smooth=False)
    nk.cyl(1.75, 0.22, (cx, cy, z + 2.8), "wood_dark", seg=8, smooth=False)
    nk.cyl(1.0, 1.7, (cx, cy, z + 3.02), "window_warm", seg=8, smooth=False)
    for k in range(8):
        a = (k + 0.5) / 8 * TAU
        nk.cyl(0.06, 1.7, (cx + 1.02 * math.cos(a), cy + 1.02 * math.sin(a), z + 3.02), "gold", seg=5)
    nk.cyl(1.5, 1.5, (cx, cy, z + 4.72), "roof_red", seg=8, r2=0.08, smooth=False)
    nk.sphere(0.2, (cx, cy, z + 6.3), "gold", seg=8, rings=6)
    nk.light((cx, cy, z + 3.9), "#ffd27a", 1.6, 24)
    lp.add2([(cx, cy, z + 6.4), (cx, cy, z + 7.5), (cx + 1.5, cy - 0.7, z + 7.0)], [[0, 1, 2]], "velvet_red")
    nk.cyl(0.03, 1.4, (cx, cy, z + 6.2), "wood_dark", seg=5)
    # west face: what the arriving guest reads
    wx = cx - sx / 2
    nk.arch(4.4, 3.0, 0.3, 0.3, (wx - 0.02, cy, TOP + 0.7), "stone_castle", yaw=WEST, seg=14)
    nk.box((0.08, 4.4, 5.2), (wx - 0.03, cy, TOP + 0.7), "velvet_red")
    nk.billboard("zone_lagoon", (wx - 0.1, cy, TOP + 2.7), WEST, 3.8, 2.3)
    lp.sign_board("Siren's Lagoon", wx - 0.12, cy, TOP + 6.9, WEST, 4.8, 1.25, sub="The lantern tide rolls in, preening")
    for dy in (-2.75, 2.75):
        lp.lantern((wx - 0.35, cy + dy, TOP + 3.0), 1.0, "lagoon_glow")
        nk.box((0.4, 0.12, 0.08), (wx - 0.2, cy + dy, TOP + 2.96), "wood_dark")
    # east face: what the leaving guest reads
    ex = cx + sx / 2
    lp.sign_board("Fair Winds, Selective Trouble", ex + 0.12, cy, TOP + 5.6, EAST, 3.6, 0.9, sub="Calm water. Loud reflections.")
    nk.arch(1.5, 2.3, 0.22, 0.3, (ex + 0.02, cy, TOP), "stone_castle", yaw=EAST, seg=10)
    nk.box((0.08, 1.5, 3.0), (ex + 0.03, cy, TOP), "wood_dark")
    nk.sphere(0.07, (ex + 0.1, cy + 0.5, TOP + 1.15), "gold", seg=6, rings=4)
    for dy in (-2.1, 2.1):
        nk.arch(0.9, 1.1, 0.14, 0.2, (ex + 0.02, cy + dy, TOP + 1.3), "stone_castle", yaw=EAST, seg=8)
        nk.box((0.06, 0.9, 1.55), (ex + 0.03, cy + dy, TOP + 1.3), "window_warm")
        lp.flowers((ex + 0.3, cy + dy, TOP + 1.2), (0.15, 0.5, 0.15), 10, "lagoon_bougain", 0.1)
    for sy_, yy in ((-1, cy - sy / 2), (1, cy + sy / 2)):                       # the end walls: a window each, ivy
        nk.box((0.9, 0.06, 1.5), (cx, yy + sy_ * 0.03, TOP + 4.3), "window_warm")
        nk.box((1.1, 0.1, 0.12), (cx, yy + sy_ * 0.05, TOP + 4.18), "stone_castle")
    nk.put("ivy_wall", cx + 0.6, cy - sy / 2 - 0.05, SOUTH, 1.2, solid=False)
    lp.plank_sign("The mast is the way back.", cx, cy - sy / 2 - 0.12, TOP + 2.6, SOUTH, 2.6, 0.45)
    nk.put("planter", cx, cy + sy / 2 + 0.3, 0, 0.9)
    nk.put("flower_urn", wx - 0.6, cy - sy / 2 - 0.1)
    nk.put("flower_urn", wx - 0.6, cy + sy / 2 + 0.1)


def stairs_and_landings():
    # the wet stair: from the neck inside the gate down the slot between the cliff and the Excuse's galleries
    nk.stairs((STAIR[1], -47, DOCK), (STAIR[0], -47, TOP), 3.9, "plaza_stone", rise=0.18, side="stone_castle")
    nk._wall_seg((STAIR[0], -49.2, 0), (46.5, -49.2, 0), 0.5, DOCK - 0.3, DOCK - 0.3, TOP, TOP, "stone_castle")
    nk.collider_box((STAIR[0] + 46.5) / 2, -49.2, 46.5 - STAIR[0] + 0.2, 0.6, z0=DOCK - 1, z1=TOP - 0.5)
    nk.occluder((STAIR[0], -49.2), (46.5, -49.2), DOCK - 0.3, TOP - 0.05)
    run = STAIR[1] - STAIR[0]
    nk.tube([(STAIR[0] + 0.2, -45.22, TOP + 0.9), (STAIR[1], -45.22, DOCK + 0.9)], 0.05, "gold", sides=5)
    for k in range(3):
        x = STAIR[0] + 1.6 + k * 2.6
        z = TOP - (x - STAIR[0]) / run * 5.4
        lp.lantern((x, -45.2, z + 1.9), 0.8, "lagoon_glow" if k % 2 else "window_warm")
        nk.box((0.1, 0.3, 0.06), (x, -45.12, z + 1.86), "wood_dark")
    lp.plank_sign("Wet boots welcome. Dawn takes the vow.", 43.0, -48.9, 0.2, NORTH, 3.0, 0.45)
    # Smuggler's lower flight: from the landing east along the cliff to the north-east dock
    nk.stairs((79.6, -46.5, DOCK), (68.0, -46.5, TOP), 3.0, "plaza_stone", side="stone_castle")
    P = [(68.0, -48.05, TOP), (79.6, -48.05, DOCK)]
    nk._wall_seg(P[0], P[1], 0.3, DOCK - 0.3, DOCK - 0.3, TOP + 0.95, DOCK + 0.95, "stone_castle")
    nk.tube([(68, -48.05, TOP + 1.0), (79.6, -48.05, DOCK + 1.0)], 0.06, "gold", sides=5)
    nk.collider_box(73.8, -48.05, 11.8, 0.34, z0=DOCK - 1, z1=TOP + 1.6)
    for k in range(3):
        x = 70.5 + k * 3.4
        z = TOP - (x - 68) / 11.6 * 5.4
        lp.lantern((x, -45.25, z + 1.9), 0.8, "lagoon_glow" if k % 2 else "window_warm")
    lp.plank_sign("East wind up. The tide stays low.", 74, -48.25, 0.0, SOUTH, 2.6, 0.42)
    # the landing itself: a bastion with a too-low rail, a bench, a nail with two ribbons
    for a, b in (((61.2, -45), (61.2, -47.8)), ((61.2, -47.8), (67.8, -47.8))):
        nk.rail([(a[0], a[1], TOP), (b[0], b[1], TOP)], 0.72, "wood_dark", "gold", spacing=1.1)
    nk.put("bench", 64.5, -46.9, NORTH)
    nk.cyl(0.03, 0.14, (62.0, -47.75, TOP + 0.75), "wood_dark", seg=5)
    lp.add2([(61.9, -47.7, TOP + 0.8), (62.1, -47.7, TOP + 0.8), (62.18, -47.62, TOP + 0.2), (61.98, -47.62, TOP + 0.25)], [[0, 1, 2, 3]], "cloth_teal")
    lp.add2([(62.0, -47.72, TOP + 0.8), (62.2, -47.72, TOP + 0.8), (62.3, -47.66, TOP + 0.32), (62.1, -47.66, TOP + 0.26)], [[0, 1, 2, 3]], "lagoon_bougain")
    lp.plank_sign("Nobody leaves this landing sad.", 64.5, -47.95, TOP + 0.42, NORTH, 2.4, 0.4)
    nk.put("lamp", 61.7, -45.4)
    nk.put("lamp", 67.5, -45.3)
    nk.pave([(61, -36), (67, -36), (67, -22), (61, -22)], "plaza_stone", lift=0.04)


def excuse_yard():
    """The Crimson Excuse swings north-south in a slot between two timber galleries, out over the wet stair and
    the west dock. The Excuse Inn closes the west side; the Shadow is the room under her hull."""
    x0, x1, y0, y1 = PLAT
    s0, s1 = SLOT
    flat(x0, s0, y0, y1, TOP, "wood", 0.4, "wood_dark")
    flat(s1, x1, y0, y1, TOP, "wood", 0.4, "wood_dark")
    flat(43.8, 46.0, y1, -45.0, TOP, "wood", 0.3, "wood_dark")                  # the footbridge over the wet stair
    for x in (s0 - 0.2, s1 + 0.2):                                             # posts and beams under the inner edges
        for y in (y0 + 0.5, -57.6, -53.4, y1 - 0.6):
            nk.box((0.42, 0.42, 5.0), (x, y, DOCK), "wood_dark")
            nk.collider_circle(x, y, 0.32, z0=DOCK - 1, z1=TOP - 0.5)
        nk.box((0.36, y1 - y0, 0.45), (x, (y0 + y1) / 2, TOP - 0.85), "wood_dark")
    for y in (-60.2, -55.5, -50.8):
        nk.box((s1 - s0 + 0.6, 0.3, 0.32), ((s0 + s1) / 2, y, TOP - 0.78), "wood_dark")
    # rails: the slot (iron, to see the hull through), the outer edges, the bridge
    for x in (s0, s1):
        nk.rail([(x, y0 + 0.1, TOP), (x, y1 - 0.05, TOP)], 1.1, "wood_dark", "gold", spacing=0.9, thick=0.09)
    nk.rail([(x0 + 0.3, y0 + 0.15, TOP), (s0, y0 + 0.15, TOP)], 1.0, "wood_dark", "gold", spacing=1.2)
    nk.rail([(s1, y0 + 0.15, TOP), (x1 - 0.15, y0 + 0.15, TOP), (x1 - 0.15, y1, TOP), (x1 - 0.15, -45.0, TOP)], 1.0,
            "wood_dark", "gold", spacing=1.5)
    nk.rail([(s1, y1 - 0.05, TOP), (43.8, y1 - 0.05, TOP), (43.8, -45.0, TOP)], 1.0, "wood_dark", "gold", spacing=1.3)
    # the gate of the ride at the street end of the bridge, and the chalk wall of excuses that is its queue
    for x in (43.45, 46.35):
        nk.cyl(0.18, 4.4, (x, -44.75, TOP), "velvet_red", seg=8)
        nk.sphere(0.3, (x, -44.75, TOP + 4.6), "gold", seg=8, rings=6)
        nk.collider_circle(x, -44.75, 0.25, z0=TOP - 1, z1=TOP + 2.5)
    lp.sign_board("The Crimson Excuse", 44.9, -44.55, TOP + 3.75, NORTH, 4.4, 0.85,
                  sub="Middle row is glory. The door is a cameo.", back="velvet_red")
    nk.mark("RIDE", "swingship", (44.4, EXC[1], TOP), WEST, name="The Crimson Excuse")
    nk.box((4.4, 0.12, 1.9), (41.2, -44.8, TOP + 0.2), "black")
    nk.box((4.7, 0.2, 0.2), (41.2, -44.8, TOP), "wood")
    nk.box((4.7, 0.2, 0.1), (41.2, -44.8, TOP + 2.1), "wood")
    nk.collider_box(41.2, -44.8, 4.8, 0.3, z0=TOP - 1, z1=TOP + 2.5)
    nk.sign("Write an excuse. The chain will test it.", (41.2, -44.72, TOP + 1.65), NORTH, 4.0, 0.42, style="chalk")
    nk.sign("Rail or mitten. Ask before the top.", (41.2, -44.72, TOP + 0.95), NORTH, 3.8, 0.4, style="chalk",
            sub="\"The tide made me.\"  \"I was only passing.\"  \"She asked first.\"")
    nk.light((EXC[0], EXC[1], TOP + 5), "#ff6fa8", 1.3, 16)
    for x, y in ((x1 - 0.5, y0 + 0.6), (x1 - 0.5, y1 - 0.6), (x0 + 0.5, y0 + 0.7)):
        lp.post_lantern(x, y, TOP, 3.2)
    nk.put("bench", x1 - 0.75, -57.8, WEST)
    nk.put("flower_urn", x1 - 0.7, -53.0)
    nk.put("planter", x0 + 0.75, -61.2, EAST, 0.9)


def the_shadow():
    """THE EXCUSE'S SHADOW: under the hull. A trellis of roses keeps the dock out; the slot shows her belly."""
    x0, x1, y0, y1 = PLAT
    for a, b in (((36.3, y0 + 0.35), (39.1, y0 + 0.35)), ((39.7, y0 + 0.35), (42.7, y0 + 0.35))):
        lp.trellis(a, b, DOCK, 3.3)
    nk.arch(1.6, 2.6, 0.16, 0.5, (44.45, y0 + 0.35, DOCK), "wood_dark", yaw=0, seg=10)
    nk.put("vine_hang", 44.45, y0 + 0.3, 0, 1.0, dz=4.2, solid=False)
    nk._wall_seg((x1 - 0.25, y0 + 0.2, 0), (x1 - 0.25, y1 - 0.2, 0), 0.3, DOCK - 0.3, DOCK - 0.3, TOP - 0.4, TOP - 0.4, "wood_dark")
    nk.collider_box(x1 - 0.25, (y0 + y1) / 2, 0.4, y1 - y0, z0=DOCK - 1, z1=TOP - 0.5)
    nk.occluder((x1 - 0.25, y0 + 0.2), (x1 - 0.25, y1 - 0.2), DOCK - 0.3, TOP - 0.05)
    lp.plank_sign("Under the hull the lamps do not vote.", 44.45, y0 + 0.05, DOCK + 3.35, SOUTH, 2.6, 0.4)
    lp.painted_roses(41, y1 - 0.5, DOCK + 0.6, 9, 3.4, SOUTH, 14)
    lp.painted_roses(x0 + 0.04, EXC[1], DOCK + 0.6, 11, 3.4, EAST, 14)
    for y in (-60.2, -55.5, -50.8):                                              # warm chain hung in the slot
        nk.tube(lp.sagline((SLOT[0], y + 0.4, TOP - 0.7), (SLOT[1], y + 0.4, TOP - 0.7), 1.4, 8), 0.035, "wood_dark", sides=4)
        lp.lantern((EXC[0], y + 0.4, TOP - 2.75), 0.8, "window_warm")
    for x, y in ((37.6, -60.8), (37.6, -50.2), (44.6, -52.0), (44.9, -58.5)):
        lp.lantern((x, y, DOCK + 2.6), 0.9, "window_warm")
        nk.tube([(x, y, DOCK + 3.2), (x, y, TOP - 0.4)], 0.015, "wood_dark", sides=3)
    nk.put("crate", 37.0, -59.6, 0.3, 1.1, ref=DOCK)
    nk.put("barrel", 36.9, -51.0, ref=DOCK)
    nk.put("crate", 44.9, -50.4, 0.8, ref=DOCK)
    nk.put("bush_rose", 37.2, -61.0, 0, 0.9, ref=DOCK)
    nk.put("bush_rose", 43.3, -61.1, 0, 0.9, ref=DOCK)
    nk.light((EXC[0], EXC[1], DOCK + 2.6), "#ff8fb0", 0.9, 9)
    nk.emitter("petals", (EXC[0], EXC[1], DOCK + 3.5), radius=3)
    nk.date_spot("excuses_shadow", (EXC[0], EXC[1], DOCK), SOUTH, name="The Excuse's Shadow", style="bench")


def quays():
    """Sea walls west and south, the boardwalk, the jetty of Stolen Tide, fenders and bollards."""
    # the west: a ridge of rock between the lagoon and the plaza, tall enough to keep the city out of the harbour
    rock([(28.4, -98.0), (28.4, -88), (28.4, -76), (28.4, -63.1)], DOCK - 0.3, [9.5, 11.5, 13.2, 13.2], side=-1, cap=2.0, cap_rise=1.0)
    rock([(26.35, -99.5), (26.35, -88), (26.35, -76), (26.35, -63.1)], 6.5, [10.6, 12.6, 14.3, 14.3], side=1, collide=False,
         occlude=False, bulge=0.25, lean=0.0)
    for y, z, s in ((-93, 11, 1.0), (-82, 12.9, 1.2), (-70, 14.0, 1.1)):
        nk.prop("tree_pine", (27.3, y, z - 0.6), R.uniform(0, 6), s)
    # the south: a sea cliff on the park wall, and the rock that closes the south-east corner
    rock([(28.5, -97.4), (44, -97.6), (60, -97.3), (76, -97.6), (86.5, -97.2), (91.6, -93.5), (91.6, -84.2)], DOCK - 0.3,
         [8.6, 7.0, 6.0, 7.2, 8.4, 9.0, 8.6], side=1, cap=5, cap_rise=1.6)
    for x, y, z, s in ((36, -100, 6, 1.2), (52, -100.5, 7.4, 1.4), (67, -100, 7, 1.2), (81, -100.4, 8.6, 1.5), (93, -92, 9.5, 1.5),
                       (95.5, -98, 10, 1.3), (45, -101, 7.2, 1.0), (74, -101, 8, 1.1)):
        nk.prop("tree_pine", (x, y, z), R.uniform(0, 6), s)
    # fender course, mooring rings and bollards round the basin
    def edge(a, b, n):
        a, b = V((a[0], a[1], DOCK)), V((b[0], b[1], DOCK))
        d = (b - a).normalized()
        out = V((d.y, -d.x, 0))
        nk.tube([a + out * 0.08 - V((0, 0, 0.12)), b + out * 0.08 - V((0, 0, 0.12))], 0.11, "wood_dark", sides=5)
        for k in range(n):
            p = a.lerp(b, (k + 0.5) / n)
            nk.cyl(0.17, 0.62, p - out * 0.45, "wood_dark", seg=8, r2=0.2)
            nk.cyl(0.25, 0.1, p - out * 0.45 + V((0, 0, 0.62)), "gold", seg=8)
            nk.collider_circle(p.x - out.x * 0.45, p.y - out.y * 0.45, 0.25, z0=DOCK - 1, z1=DOCK + 1.5)
            nk.torus(0.16, 0.03, p + out * 0.06 - V((0, 0, 0.3)), "gold", seg=8, sides=4, rot=(0, PI / 2, 0), yaw=math.atan2(d.y, d.x) + PI / 2)
    edge((83, -53), (83, -90), 6)
    edge((83, -90), (46, -90), 7)
    edge((46, -90), (46, -62), 4)
    edge((58, -53), (83, -53), 4)
    edge((51, -45.5), (51, -57), 2)
    edge((48, -63), (48, -57), 1)
    # the jetty of Stolen Tide
    flat(46, 50.4, -87.6, -85.4, DOCK, "wood", 0.22, "wood_dark")
    for x in (47, 50.2):
        for y in (-87.5, -85.5):
            nk.cyl(0.16, 3.4, (x, y, BED), "wood_dark", seg=7)
            nk.sphere(0.16, (x, y, DOCK + 1.05), "gold", seg=8, rings=5)
            nk.cyl(0.13, 1.0, (x, y, DOCK), "wood_dark", seg=7)
    lp.rope((47, -87.5, DOCK + 0.85), (50.2, -87.5, DOCK + 0.85), 0.2, 0.04, "gold")
    lp.rope((47, -85.5, DOCK + 0.85), (50.2, -85.5, DOCK + 0.85), 0.2, 0.04, "gold")
    for y in (-87.75, -85.25):
        nk.cyl(0.17, 3.9, (45.6, y, DOCK), "wood_dark", seg=8)
        nk.sphere(0.24, (45.6, y, DOCK + 4.0), "gold", seg=8, rings=5)
        nk.collider_circle(45.6, y, 0.22, z0=DOCK - 1, z1=DOCK + 2)
    lp.sign_board("Stolen Tide", 45.5, -86.5, DOCK + 3.2, WEST, 3.0, 0.7, sub="Boat for two. One's fine. Parasol's vainer.")
    lp.plank_sign("One circuit. Bring a decision.", 45.5, -86.5, DOCK + 2.35, WEST, 2.3, 0.4)
    nk.mark("RIDE", "boat", (49.3, -86.5, DOCK), EAST, name="Stolen Tide")
    nk.box((0.7, 0.7, 0.55), (44.2, -88.6, DOCK), "wood_dark")            # the token crate
    nk.light((48, -86.5, DOCK + 3), "#ffc477", 1.0, 11)
    # moored boats
    lp.rowboat(47.2, -66.5, 0.2, WATER + 0.04)
    lp.rowboat(47.3, -72.6, -0.15, WATER + 0.04, parasol=True)
    lp.rowboat(66.5, -88.95, EAST, WATER + 0.04)
    lp.rowboat(81.6, -54.6, EAST + 0.1, WATER + 0.04)
    for x, y, s in ((60, -62, 1.0), (66, -79, 1.2), (53.5, -76, 0.9), (68.5, -66, 1.0), (60, -83.2, 0.8), (63, -60.5, 0.8), (80.5, -86, 1.1), (58, -68, 0.9),
                    (49.5, -89, 0.8), (68, -72.5, 0.9)):
        nk.prop("lily_pads", (x, y, WATER + 0.02), R.uniform(0, TAU), s)
        lp.glint((x, y, WATER + 0.25), 0.11)
    for a in range(10):                                           # the basin is lit from under the water
        x, y = R.uniform(50, 72), R.uniform(-86, -58)
        nk.cyl(0.35, 0.05, (x, y, BED + 0.05), "lagoon_glow", seg=8)
    nk.light((62, -72, WATER + 0.6), "#35e6e0", 1.3, 26)
    nk.emitter("sparkle", (60, -68, WATER + 0.3), radius=11)
    nk.emitter("sparkle", (64, -82, WATER + 0.3), radius=9)
    nk.emitter("bubbles", (51.5, -86.5, WATER + 0.1), radius=2)


def water():
    nk.water([(46, -90), (83, -90), (83, -53), (46, -53)], WATER)
    nk.water([(51, -53), (58, -53), (58, -45), (51, -45)], WATER)


# ================================================================ 3. BUILDINGS
def buildings():
    out = {}
    x = 26.4
    for name in ("townhouse_blue", "townhouse_rose", "townhouse_mint", "townhouse_cream"):   # Harbour Street, facing south
        w, d, _ = nk.lt_size(name)
        nk.lt(name, x + w / 2, -36 + d / 2, SOUTH, plinth="stone_castle")
        x += w + 0.2
    y = -50.6
    for name in ("townhouse_mint", "townhouse_cream", "warehouse_wharf", "townhouse_rose", "townhouse_blue"):   # east dock, facing west
        w, d, _ = nk.lt_size(name)
        nk.lt(name, 91 + d / 2, y - w / 2, WEST, z=DOCK, plinth=None)
        out[name] = y - w / 2
        y -= w + 0.2
    w, d, _ = nk.lt_size("warehouse_wharf")                                      # the west dock, facing east
    nk.lt("warehouse_wharf", 39.2 - d / 2, -69.0, EAST, z=DOCK, plinth=None)
    w, d, _ = nk.lt_size("hotel_inn")                                            # the Excuse Inn, facing her galleries
    nk.lt("hotel_inn", PLAT[0] + 0.2 - d / 2, -55.9, EAST, z=TOP, plinth="stone_castle")
    return out


# ================================================================ 4. THE MUTINY, RIDES AND STALLS (legacy pieces)
def sheer(u):
    return 3.1 + 1.5 * max(0.0, -u / 11) ** 2 + 1.7 * max(0.0, u / 11) ** 2


def beam(u):
    if u > 2:
        return max(0.18, 3.9 * (1 - ((u - 2) / 9.2) ** 2.2))
    return 3.9 * (1 - 0.3 * (max(0.0, -u - 4) / 7) ** 2)


SZ = WATER - 0.03                     # the ship's waterline


def S(u, v, z=0.0):
    """Ship coordinates (u toward the bow, v to port, z above the waterline) -> world."""
    return V((SHIP[0] + v, SHIP[1] - u, SZ + z))


def deck_z(u):
    return SZ + sheer(u) - 0.55


def legacy(cap):
    skip = ("PROP", "BUILDING", "PATH", "PHOTO", "SHOW", "STAGE", "MASCOT", "EMITTER", "SHOP", "RIDE", "STAMP")
    # the moored ship, turned bow-south
    yaw = -PI / 2 - math.atan2(0.86, 0.51)
    c = V((127.3, -99.85))
    sc = V((126.0 - c.x, -102.0 - c.y))
    rot = V((sc.x * math.cos(yaw) - sc.y * math.sin(yaw), sc.x * math.sin(yaw) + sc.y * math.cos(yaw)))
    cap.take((c.x, c.y, 17.6), (SHIP[0] - c.x - rot.x, SHIP[1] - c.y - rot.y, SZ), yaw=yaw, marks=False,
             skip_mats=("water", "lagoon_bed", "stone_castle", "leaf", "lagoon_bougain"), zmin=-0.3)
    # The Crimson Excuse: frame, axle and the swinging hull (no fence: the platform has its own)
    cap.take((133.6, 146.4, -59.3, -50.7), (EXC[0] - 140, EXC[1] + 55, TOP), yaw=-PI / 2, kinds=("DYN",), skip_mats=("plaza_stone",))
    for m in nk._manifest:
        if m["kind"] == "DYN" and m["id"] == "swing_ship":
            m["props"]["axis"] = "x"                              # her axle now lies east-west
    # Broadside of Roses, turned to fire east across the basin
    cap.take((91, 99.5, -70.3, -64.4), (40.5 - 95.25, -78 + 67.35, DOCK), yaw=PI / 2, skip_kinds=skip, skip_mats=("plaza_stone", "cobble"))
    # stalls: Dock Salt on the west dock, Tideglass in the cool under the Mutiny's stern
    cap.take((57.6, -97.6, 3.4), (33.6 - 57.6, -85.5 + 97.6, DOCK), skip_kinds=skip, skip_mats=("plaza_stone",))
    cap.take((123.5, -53.5, 3.4), (87.2 - 123.5, -47.4 + 53.5, DOCK), skip_kinds=skip, skip_mats=("plaza_stone",))
    # the passport lectern; Stolen Tide's boat (built here in three materials: the ride draws four of them)
    cap.take((56.2, -59.2, 1.3), (47.2 - 56.2, -50.2 + 59.2, DOCK), skip_kinds=("PROP", "PATH", "EMITTER"))
    nk.group("boat", (51.6, -86.5, WATER + 0.06))
    lp.rowboat(51.6, -86.5, 0.0, WATER + 0.06, parasol=True, group="boat")
    for m in nk._manifest:                                        # the targets ride at anchor in the new basin
        if m["kind"] == "GAME" and m["id"] == "cannon":
            T = [(55.5, -84.5), (57.5, -77.5), (54.5, -70.5), (62.5, -81), (62, -73)]
            m["props"]["targets"] = [nk._t3((x, y, DOCK + 1.55)) for x, y in T]
            for k, (x, y) in enumerate(T):
                lp.target(x, y, WATER, DOCK + 1.55, "velvet_red" if k % 2 else "velvet_red")


def mutiny():
    """Make the legacy hull a place: a walkable deck, the gangway, the bell, and Corsen's Locker in the stern."""
    us = [-6.0 + k for k in range(16)]
    hv = lambda u: beam(u) * 0.94 - 0.75
    for a, b in zip(us, us[1:]):
        if hv(b) < 0.6:
            break
        nk.walk([S(a, -hv(a), sheer(a) - 0.55), S(a, hv(a), sheer(a) - 0.55), S(b, hv(b), sheer(b) - 0.55), S(b, -hv(b), sheer(b) - 0.55)])
    # the gangway: a long plank up the dock side, a landing, the brow across to the port rail
    ug = 1.2
    zg = deck_z(ug)
    yg = SHIP[1] - ug
    nk.ramp((84.25, -64.6, DOCK), (84.25, yg + 0.85, zg), 1.5, "wood", thick=0.14, to_ground=False, side="wood_dark")
    flat(83.5, 85.0, yg - 0.85, yg + 0.85, zg, "wood", 0.14, "wood_dark")
    flat(80.6, 83.5, yg - 0.8, yg + 0.8, zg, "wood", 0.14, "wood_dark")
    for k in range(9):
        t = k / 8
        nk.box((1.5, 0.06, 0.05), (84.25, -64.6 + (yg + 0.85 + 64.6) * t, DOCK + (zg - DOCK) * t + 0.01), "wood_dark")
    for x in (83.5, 85.0):
        P = [V((x, -64.6, DOCK)), V((x, yg + 0.85, zg)), V((x, yg - 0.85, zg))]
        for p in P:
            nk.cyl(0.07, 1.1, p, "wood_dark", seg=6)
            nk.sphere(0.1, p + V((0, 0, 1.15)), "gold", seg=6, rings=4)
        lp.rope(P[0] + V((0, 0, 1.0)), P[1] + V((0, 0, 1.0)), 0.2, 0.035, "gold")
        if x > 84:
            lp.rope(P[1] + V((0, 0, 1.0)), P[2] + V((0, 0, 1.0)), 0.1, 0.035, "gold")
            nk.collider_box(x + 0.1, (yg - 64.6) / 2, 0.2, abs(yg + 64.6) + 1.7, z0=DOCK + 0.3, z1=zg + 1.5)
    for x in (83.6, 84.9):
        nk.cyl(0.12, 3.6, (x, yg - 0.9, BED), "wood_dark", seg=6)
        nk.cyl(0.12, 2.2, (x, yg + 0.8, DOCK), "wood_dark", seg=6) if x > 84 else None
    nk.carve(81.2, 82.6, yg - 0.75, yg + 0.75, z0=zg + 0.08, z1=zg + 1.6)       # open the port rail for the brow
    lp.plank_sign("Mind the coat. It boards last.", 85.15, -66.2, DOCK + 1.75, EAST, 2.2, 0.4, post=DOCK)
    # the bell and the signal lantern by the brow; the salute notch on the starboard rail; the speaking horn
    bx, by = 80.4, yg - 1.6
    nk.cyl(0.07, 2.3, (bx, by, zg), "wood_dark", seg=6)
    nk.box((0.7, 0.08, 0.08), (bx - 0.3, by, zg + 2.2), "wood_dark")
    nk.cyl(0.24, 0.3, (bx - 0.55, by, zg + 1.8), "gold", seg=10, r2=0.1)
    lp.lantern((80.9, yg + 1.5, zg + 1.6), 1.0, "lagoon_glow")
    nk.tube([(80.9, yg + 1.5, zg + 2.3), (80.9, yg + 1.5, zg + 3.4), (82.6, yg + 1.5, zg + 3.4), (82.6, yg + 1.5, DOCK + 2.2)], 0.015, "wood_dark", sides=3)
    nk.cyl(0.05, 2.8, (80.9, yg + 1.5 + 0.25, zg), "wood_dark", seg=5)
    wx = SHIP[0] - beam(3) * 0.94
    nk.box((0.5, 1.0, 0.05), (wx + 0.05, SHIP[1] - 3, SZ + sheer(3) + 0.72), "gold")
    lp.plank_sign("The gate is small. The plan is not.", wx + 0.42, SHIP[1] - 3, SZ + sheer(3) + 0.3, EAST, 1.9, 0.32)
    nk.cyl(0.05, 0.7, (wx + 0.5, SHIP[1] - 5.2, deck_z(5.2) + 0.9), "gold", seg=8, r2=0.2, rot=(0, -1.1, 0))
    nk.cyl(0.04, 0.95, (wx + 0.5, SHIP[1] - 5.2, deck_z(5.2)), "wood_dark", seg=5)
    # a sailcloth bench slung on the rail, a hook with the spare epaulette
    nk.put("bench", SHIP[0] - 2.2, SHIP[1] - 7.3, EAST + 0.25, 0.9, ref=deck_z(7))
    nk.cyl(0.03, 0.2, (SHIP[0] + 0.4, SHIP[1] - 0.9, zg + 1.6), "gold", seg=5, rot=(PI / 2, 0, 0))
    nk.box((0.34, 0.12, 0.1), (SHIP[0] + 0.4, SHIP[1] - 1.0, zg + 1.38), "gold")
    nk.light((SHIP[0], SHIP[1] - 3, zg + 3.2), "#ffb45a", 1.4, 16)
    nk.light((SHIP[0] + 5.5, SHIP[1] + 4, zg + 2), "#ffc477", 0.9, 12)
    # masthead: the crimson pennant, the land's landmark
    mt = S(0.6, 0, 22.8)
    nk.cyl(0.05, 3.2, (mt.x, mt.y, mt.z - 0.6), "wood", seg=5)
    lp.add2([mt + V((0, 0, 2.5)), mt + V((0, 0, 1.3)), mt + V((1.6, 2.2, 1.7)), mt + V((3.0, 4.6, 1.5)), mt + V((1.5, 2.3, 2.3))],
            [[0, 1, 2, 4], [4, 2, 3]], "velvet_red")
    lp.glint(mt + V((0, 0, 2.75)), 0.2, "bulb")

    # ---- CORSEN'S LOCKER: the stern cabin. Open the legacy castle, sink the floor, cut a tall narrow door, and line
    # it (the old castle walls are single-sided), with a porthole in the stern looking north at the Violet Wheel.
    yb = SHIP[1] + 5.5                                             # the forward bulkhead (u = -5.5)
    nk.carve(76, 80, yb - 0.1, yb + 0.1, z0=SZ + 3.3, z1=SZ + 5.6)                    # the bulkhead
    nk.carve(74.5, 81.5, SHIP[1] + 8.25, SHIP[1] + 11.2, z0=SZ + 5.75, z1=SZ + 6.7)   # the ceiling under the poop
    nk.carve(76, 80, SHIP[1] + 6.0, SHIP[1] + 11.0, z0=SZ + 2.9, z1=SZ + 4.3)         # the old deck inside
    zd, zf = deck_z(-5.5), deck_z(-5.5) - 0.7
    zq = SZ + sheer(-5.5) + 1.9
    bw = beam(-5.5) * 0.92
    dx = 1.5                                                       # the door stands to port of the mizzen mast
    for x0, x1 in ((-bw, dx - 0.62), (dx + 0.62, bw)):
        nk.box((x1 - x0, 0.14, zq - zd + 0.1), (SHIP[0] + (x0 + x1) / 2, yb, zd - 0.1), "wood_dark")
        nk.collider_box(SHIP[0] + (x0 + x1) / 2, yb, x1 - x0, 0.3, z0=zd - 1, z1=zq)
    nk.box((1.24, 0.14, zq - zd - 2.3), (SHIP[0] + dx, yb, zd + 2.36), "wood_dark")
    for sx in (-1, 1):
        nk.box((0.12, 0.2, 2.3), (SHIP[0] + dx + sx * 0.68, yb - 0.02, zd), "gold")
    nk.box((1.5, 0.2, 0.14), (SHIP[0] + dx, yb - 0.02, zd + 2.3), "gold")
    nk.torus(0.12, 0.035, (SHIP[0] + dx + 0.98, yb - 0.12, zd + 1.3), "wood", seg=8, sides=4, rot=(PI / 2, 0, 0))   # rope-knot knocker
    for u in (-5.2, 0.6, 6.4):                                     # the masts stand in the way, as masts do
        nk.collider_circle(SHIP[0], SHIP[1] - u, 0.4, z0=SZ + 1.5, z1=SZ + 7)
    lp.plank_sign("Corsen's Locker", SHIP[0] - 1.9, yb - 0.1, zd + 1.75, SOUTH, 1.5, 0.34, sub="The locker is one guest.")
    nk.stairs((SHIP[0] + dx, yb + 1.5, zf), (SHIP[0] + dx, yb + 0.4, zd), 1.4, "wood", rise=0.175, solid=True, side="wood_dark")
    ye = SHIP[1] + 10.95                                           # the inside of the stern
    fl = [(SHIP[0] - 2.75, yb + 0.4), (SHIP[0] + 2.75, yb + 0.4), (SHIP[0] + 2.45, ye), (SHIP[0] - 2.45, ye)]
    nk.add([(x, y, zf) for x, y in fl], [[0, 1, 2, 3]], "wood")
    nk.walk([(x, y, zf) for x, y in fl])
    nk.add([(SHIP[0] - 2.4, SHIP[1] + 7.2, zf + 0.012), (SHIP[0] + 2.4, SHIP[1] + 7.2, zf + 0.012), (SHIP[0] + 2.2, SHIP[1] + 10.7, zf + 0.012),
            (SHIP[0] - 2.2, SHIP[1] + 10.7, zf + 0.012)], [[0, 1, 2, 3]], "velvet_red")
    # lining: the hull below the rail, the two castle boxes, their ceilings
    for sx in (-1, 1):
        us = [-5.5, -6.9, -8.3, -9.7, -10.95]
        for ua, ub in zip(us, us[1:]):
            lo = [S(ua, sx * 2.75 + sx * (ua + 5.5) * 0.055, zf - SZ), S(ub, sx * 2.75 + sx * (ub + 5.5) * 0.055, zf - SZ)]
            hi = [S(ub, sx * beam(ub) * 0.915, sheer(ub)), S(ua, sx * beam(ua) * 0.915, sheer(ua))]
            lp.add2(lo + hi, [[0, 1, 2, 3]], "wood_dark")
            lp.add2([hi[1], hi[0], S(ub, sx * beam(ub) * 0.915, sheer(ub) + 1.9), S(ua, sx * beam(ua) * 0.915, sheer(ua) + 1.9)],
                    [[0, 1, 2, 3]], "wood_dark")
        us = [-8.2, -9.2, -10.2, -11.15]
        for ua, ub in zip(us, us[1:]):
            lp.add2([S(ua, sx * beam(ua) * 0.835, sheer(ua) + 1.9), S(ub, sx * beam(ub) * 0.835, sheer(ub) + 1.9),
                     S(ub, sx * beam(ub) * 0.835, sheer(ub) + 3.6), S(ua, sx * beam(ua) * 0.835, sheer(ua) + 3.6)], [[0, 1, 2, 3]], "wood_dark")
    for ua, ub, z in ((-5.5, -6.9, 1.88), (-6.9, -8.25, 1.88), (-8.2, -9.7, 3.58), (-9.7, -11.15, 3.58)):
        k = 0.915 if z < 2 else 0.835
        lp.add2([S(ua, -beam(ua) * k, sheer(ua) + z), S(ua, beam(ua) * k, sheer(ua) + z), S(ub, beam(ub) * k, sheer(ub) + z),
                 S(ub, -beam(ub) * k, sheer(ub) + z)], [[0, 1, 2, 3]], "wood_dark")
    lp.add2([S(-8.22, -beam(-8.2) * 0.9, sheer(-8.2) + 1.86), S(-8.22, beam(-8.2) * 0.9, sheer(-8.2) + 1.86),
             S(-8.22, beam(-8.2) * 0.84, sheer(-8.2) + 3.6), S(-8.22, -beam(-8.2) * 0.84, sheer(-8.2) + 3.6)], [[0, 1, 2, 3]], "wood_dark")
    # the stern wall with the porthole
    hw, pz, top = beam(-11) * 0.9, zf + 1.85, SZ + sheer(-11) + 3.6
    for x0, x1, z0, z1 in ((-hw, -0.7, zf, top), (0.7, hw, zf, top), (-0.7, 0.7, zf, pz - 0.7), (-0.7, 0.7, pz + 0.7, top)):
        lp.add2([(SHIP[0] + x0, ye, z0), (SHIP[0] + x1, ye, z0), (SHIP[0] + x1, ye, z1), (SHIP[0] + x0, ye, z1)], [[0, 1, 2, 3]], "wood_dark")
    for k in range(16):
        a0, a1 = k / 16 * TAU, (k + 1) / 16 * TAU
        sq = lambda a: 0.7 / max(abs(math.cos(a)), abs(math.sin(a)))
        lp.add2([(SHIP[0] + 0.55 * math.cos(a0), ye, pz + 0.55 * math.sin(a0)), (SHIP[0] + sq(a0) * math.cos(a0), ye, pz + sq(a0) * math.sin(a0)),
                 (SHIP[0] + sq(a1) * math.cos(a1), ye, pz + sq(a1) * math.sin(a1)), (SHIP[0] + 0.55 * math.cos(a1), ye, pz + 0.55 * math.sin(a1))],
                [[0, 1, 2, 3]], "wood_dark")
    nk.cyl(0.56, 0.05, (SHIP[0], ye + 0.08, pz), "window_violet", seg=18, rot=(PI / 2, 0, 0))             # Wheel-violet glass
    nk.torus(0.58, 0.075, (SHIP[0], ye - 0.04, pz), "gold", seg=18, sides=5, rot=(PI / 2, 0, 0))
    nk.torus(0.62, 0.09, (SHIP[0], SHIP[1] + 11.2, pz), "gold", seg=18, sides=5, rot=(PI / 2, 0, 0))
    for sx in (-1, 1):
        lp.lantern((SHIP[0] + sx * 1.7, ye - 0.3, pz + 0.3), 0.7, "window_violet")
        nk.box((0.1, 0.36, 0.06), (SHIP[0] + sx * 1.7, ye - 0.18, pz + 0.26), "wood_dark")
    for k in range(3):                                             # the quarterdeck beams
        nk.box((bw * 2 - 0.3, 0.16, 0.18), (SHIP[0], yb + 0.6 + k * 0.95, zq - 0.22), "wood_dark")
    east = SHIP[0] + 2.7                                           # two hooks at her height, one set spitefully lower
    for y, z in ((SHIP[1] + 6.7, 2.2), (SHIP[1] + 7.4, 2.2), (SHIP[1] + 8.1, 1.25)):
        nk.tube([(east + 0.3, y, zf + z), (east, y, zf + z), (east - 0.02, y, zf + z + 0.14)], 0.03, "gold", sides=5)
    nk.box((1.5, 1.05, 0.82), (SHIP[0] - 1.8, yb + 1.45, zf), "wood", bevel=0.04)                 # the map table, too big
    nk.box((1.3, 0.85, 0.02), (SHIP[0] - 1.8, yb + 1.45, zf + 0.82), "candy_white")
    nk.tube([(SHIP[0] - 2.25, yb + 1.2, zf + 0.85), (SHIP[0] - 1.65, yb + 1.6, zf + 0.85), (SHIP[0] - 1.35, yb + 1.3, zf + 0.85)], 0.012, "velvet_red", sides=3)
    nk.collider_box(SHIP[0] - 1.8, yb + 1.45, 1.5, 1.05, z0=zf - 0.5, z1=zf + 1.5)
    lp.lantern((SHIP[0] - 1.8, yb + 1.45, zf + 0.84), 0.7)
    nk.light((SHIP[0], SHIP[1] + 8.4, zf + 2.4), "#c79aff", 0.7, 7)
    nk.date_spot("keels_locker", (SHIP[0], SHIP[1] + 8.75, zf), NORTH, mascot="pirate", name="Corsen's Locker", style="balcony")
    return zg, yg


# ================================================================ 5. SHOPS, STALLS, DRESSING
def siren_kiss():
    """The Siren's Kiss: a brass-lipped bar tucked into the mist at the base of the fall."""
    f = lp.frame(46.75, -53.6, EAST)
    nk.box((4.6, 0.8, 1.05), f(0, 0, DOCK), "wood", yaw=EAST, bevel=0.06)
    nk.box((4.9, 1.0, 0.1), f(0, -0.05, DOCK + 1.05), "gold", yaw=EAST, bevel=0.03)
    nk.collider_box(46.75, -53.6, 1.0, 4.9, z0=DOCK - 1, z1=DOCK + 1.6)
    for i in range(-4, 5):
        nk.box((0.34, 0.06, 0.65), f(i * 0.5, -0.43, DOCK + 0.2), "velvet_red" if i % 2 else "cloth_teal", yaw=EAST)
    for i in range(7):
        nk.cyl(0.08, 0.3, f(-1.5 + i * 0.5, 0.05, DOCK + 1.15), ["lagoon_glow", "lagoon_bougain", "gold"][i % 3], seg=6, r2=0.04)
    lp.blob(f(1.9, 0.0, DOCK + 1.3), 0.22, "bulb", (1, 1, 0.7), 0.2)              # orange peel piled like coins
    for s in (-1, 1):
        nk.cyl(0.07, 3.0, f(s * 2.35, -0.6, DOCK), "gold", seg=6)
        lp.lantern(f(s * 2.35, -0.6, DOCK + 1.5), 0.7, "lagoon_glow")
    c = [f(-2.6, 0.5, DOCK + 3.3), f(2.6, 0.5, DOCK + 3.3), f(2.6, -1.5, DOCK + 2.75), f(-2.6, -1.5, DOCK + 2.75)]
    for k in range(8):
        a, b = c[0].lerp(c[1], k / 8), c[0].lerp(c[1], (k + 1) / 8)
        d, e = c[3].lerp(c[2], k / 8), c[3].lerp(c[2], (k + 1) / 8)
        lp.add2([a, b, e, d], [[0, 1, 2, 3]], "cloth_teal" if k % 2 else "candy_white")
    nk.mark("STALL", "sirens_kiss", f(0, -1.5, DOCK), EAST, name="The Siren's Kiss")
    lp.sign_board("The Siren's Kiss", 46.05, -53.6, DOCK + 4.0, EAST, 3.4, 0.62, sub="The waterfront restaurant winks")
    lp.sign_board("Siren's Lagoon", 46.3, -55.6, TOP + 2.3, EAST, 5.4, 1.5, sub="Come aboard? The tide can wait.")
    nk.box((0.3, 0.3, 2.0), (46.15, -58.0, TOP), "wood_dark")
    nk.box((0.3, 0.3, 2.0), (46.15, -53.2, TOP), "wood_dark")
    # the chalk menu (A-frame) and tables for two at the water's edge
    m = lp.frame(47.6, -57.4, EAST + 0.5)
    for sx in (-0.6, 0.6):
        nk.tube([m(sx, -0.25, DOCK), m(sx, 0.08, DOCK + 1.95)], 0.05, "wood", sides=4)
        nk.tube([m(sx, 0.55, DOCK), m(sx, 0.1, DOCK + 1.9)], 0.05, "wood", sides=4)
    nk.box((1.22, 0.07, 1.55), m(0, -0.12, DOCK + 0.38), "black", yaw=EAST + 0.5, rot=(-0.12, 0, 0))
    nk.sign("The Siren's Kiss", m(0, -0.19, DOCK + 1.57), EAST + 0.5, 1.1, 0.52, style="chalk", sub="The waterfront restaurant winks")
    nk.sign("Seafood With A Past · Island Cocktails, No Proof · Live Show · Character Dining", m(0, -0.27, DOCK + 0.86), EAST + 0.5,
            1.1, 0.82, style="chalk")
    nk.collider_circle(47.6, -57.4, 0.55, z0=DOCK - 1, z1=DOCK + 2)
    for x, y in ((49.9, -50.6), (49.9, -55.4)):
        nk.put("cafe_table", x, y, 0, 0.9, ref=DOCK)
        nk.put("cafe_chair", x, y + 0.85, SOUTH, ref=DOCK, solid=False)
        nk.put("cafe_chair", x, y - 0.85, NORTH, ref=DOCK, solid=False)
    nk.billboard("menu_board", (46.42, -51.4, DOCK + 4.0), EAST, 1.2, 1.7)
    # the orange-peel brazier at the mist line
    nk.cyl(0.5, 0.3, (50.3, -46.3, DOCK + 0.55), "gold", seg=10, r2=0.62, caps=False)
    for a in range(3):
        nk.tube([(50.3 + 0.4 * math.cos(a * 2.1), -46.3 + 0.4 * math.sin(a * 2.1), DOCK), (50.3, -46.3, DOCK + 0.6)], 0.035, "wood_dark", sides=4)
    lp.blob((50.3, -46.3, DOCK + 0.82), 0.32, "bulb", (1, 1, 0.5), 0.3)
    nk.collider_circle(50.3, -46.3, 0.55, z0=DOCK - 1, z1=DOCK + 1.5)
    nk.emitter("steam", (50.3, -46.3, DOCK + 1.1))
    nk.light((48.6, -53.5, DOCK + 2.6), "#ffb866", 1.3, 11)


def pearl_counter(shop_y):
    """Pearl Counter: a low glass counter against the wet stone by the cave's round mouth."""
    x, y = 64.5, -48.9
    nk.box((4.4, 0.9, 0.2), (x, y, DOCK), "stone_castle", bevel=0.04)
    nk.box((4.2, 0.75, 0.62), (x, y, DOCK + 0.2), "glass")
    nk.box((4.4, 0.9, 0.06), (x, y, DOCK + 0.82), "gold", bevel=0.02)
    for i in range(7):
        nk.sphere(0.12, (x - 1.65 + i * 0.55, y, DOCK + 0.98), "candy_white" if i % 2 else "lagoon_bougain", seg=8, rings=5)
        nk.cyl(0.2, 0.06, (x - 1.65 + i * 0.55, y, DOCK + 0.86), "lagoon_glow", seg=8)
    nk.collider_box(x, y, 4.4, 0.9, z0=DOCK - 1, z1=DOCK + 1.5)
    nk.arch(4.6, 2.5, 0.3, 0.4, (x, -48.15, DOCK), "stone_castle", yaw=0, seg=14)
    nk.box((4.6, 0.1, 4.6), (x, -48.06, DOCK), "black")
    nk.box((3.6, 0.1, 1.9), (x, -48.12, DOCK + 1.0), "window_warm")
    lp.sign_board("Pearl Counter", x, -48.5, DOCK + 4.35, SOUTH, 4.2, 0.8, sub="Pearls With A Tide-Glass Alibi")
    lp.glints(lp.sagline((x - 2.6, -48.6, DOCK + 3.6), (x + 2.6, -48.6, DOCK + 3.6), 0.3), 0.5)
    lp.plank_sign("Hesitation is free. The wrapping is not.", x, -49.4, DOCK + 0.45, SOUTH, 2.6, 0.36)
    nk.mark("SHOP", "pearl_counter", (x, y - 1.5, DOCK), SOUTH, name="Pearl Counter")
    # Corsen & Compass: the chart room in the wharf warehouse at the foot of the gangway
    fx = 90.6
    lp.sign_board("Corsen & Compass", fx, shop_y, DOCK + 4.1, WEST, 4.2, 0.8, sub="Charts & the brass to use them")
    for s in (-1, 1):
        by = shop_y + s * 3.4
        nk.box((0.6, 2.0, 0.75), (fx - 0.2, by, DOCK), "wood_dark", bevel=0.05)
        nk.box((0.75, 2.2, 0.08), (fx - 0.2, by, DOCK + 0.75), "cloth_teal")
        for i in range(5):
            nk.cyl(0.07, 0.4, (fx - 0.2, by - 0.8 + i * 0.4, DOCK + 0.95), "gold", seg=6, rot=(1.2, 0, 0))
        lp.lantern((fx - 0.2, by + s * 0.9, DOCK + 0.83), 0.6)
        nk.collider_box(fx - 0.2, by, 0.8, 2.2, z0=DOCK - 1, z1=DOCK + 1.5)
    lp.glints(lp.sagline((fx - 0.3, shop_y - 4.8, DOCK + 4.9), (fx - 0.3, shop_y + 4.8, DOCK + 4.9), 0.35), 0.55)
    nk.mark("SHOP", "keel_compass", (fx - 1.6, shop_y, DOCK), WEST, name="Corsen & Compass")
    lp.plank_sign("This needle has never met north.", fx - 0.15, shop_y + 5.1, DOCK + 2.2, WEST, 2.2, 0.36)


def dressing(zg, yg):
    put = nk.put
    # ---- Harbour Street
    for x in (36, 47.3, 73, 78.4):
        put("lamp", x, -44.3 if x > 40 else -48.4)
    for x, y in ((34.6, -36.5), (42.2, -36.5), (47.6, -36.6), (63.2, -36.4), (70, -36.9), (61.5, -29), (66.5, -29)):
        put("lamp", x, y)
    for x in (35.6, 39.6, 44.6, 48.2):
        put("planter", x, -36.55, 0, 0.9)
    put("bench", 31.5, -48.3, NORTH)
    put("bench", 49.6, -37.0, SOUTH)
    put("bench", 60.2, -37.0, SOUTH)
    put("flower_urn", 38.3, -44.6)
    for x, y in ((49.2, -44.2), (60.4, -44.2)):
        put("topiary_ball", x, y)
    put("ivy_wall", 61.25, -30, EAST, 1.3)
    put("ivy_wall", 66.75, -27, WEST, 1.3)
    put("vine_hang", 61.3, -34, EAST, 1.0, dz=4.5, solid=False)
    # the east end: a look-out for two over the Mutiny's stern
    put("bench", 75.5, -43.9, SOUTH)
    put("bench", 79.0, -40.5, WEST)
    put("flower_urn", 79.2, -37.2)
    put("bush_flower", 79.3, -43.8, 0, 1.1)
    put("tree_blossom", 77.2, -37.6, 1.0, 1.0)
    lp.stand_billboard("key_art", 73, -36.75, TOP, SOUTH, 3.0, 1.7, z=2.3)
    lp.stand_billboard("poster_pirate", 28.6, -48.7, TOP, NORTH, 1.7, 2.5)
    nk.light((40, -40, TOP + 4.5), "#ffc477", 1.1, 16)
    nk.light((55, -40, TOP + 4), "#9fd8ff", 0.9, 14)
    nk.light((72, -40, TOP + 4.5), "#ffc477", 1.0, 16)
    nk.light((64, -27, TOP + 3.5), "#ff8fd0", 0.8, 11)
    for a, b in (((34.6, -38.5, 11.6), (40, -36.3, 9.3)), ((34.6, -42, 11.6), (38.2, -44.8, 7.6)), ((47, -36.3, 9.2), (47.6, -44.4, 7.6)),
                 ((30.8, -43.6, 11.6), (30.0, -49.2, 8.4))):
        nk.garland(a, b, 1.0, 0.55, colors=("bulb", "lagoon_glow", "bulb", "lagoon_bougain"))
    for x in (69, 74, 79):
        nk.garland((x, -36.3, TOP + 5.5), (x + 2, -44.5, TOP + 4.2), 0.8, 0.55, colors=("bulb", "bulb", "lagoon_glow"))
    # the yard behind the houses
    nk.scatter([("tree_pine", 2), ("tree_birch", 2), ("tree_maple", 1)], 4, (33, 48, -24.5, -22.8), seed=3, scale=(1.0, 1.4), gap=2.4)
    # ---- the north-east dock: Smuggler's foot, Tideglass under the stern
    for x, y in ((59.5, -52.3), (70, -52.3), (81, -49.4), (90.3, -52.6)):
        lp.post_lantern(x, y, DOCK, glass="lagoon_glow" if x < 75 else "window_warm")
    put("barrel", 69.3, -48.7, ref=DOCK)
    put("barrel", 70.3, -48.9, ref=DOCK)
    put("crate", 72.0, -48.8, 0.3, ref=DOCK)
    put("bench", 75.5, -49.0, SOUTH, ref=DOCK)
    lp.palm(82.5, -47.0, DOCK, 7.0)
    lp.palm(90.2, -47.4, DOCK, 6.2)
    put("cafe_table", 84.6, -51.2, 0, 0.9, ref=DOCK)
    put("cafe_chair", 84.6, -50.35, SOUTH, ref=DOCK, solid=False)
    put("cafe_chair", 85.45, -51.2, WEST, ref=DOCK, solid=False)
    lp.plank_sign("Two cups. One chain. Settle it.", 89.6, -47.6, DOCK + 2.0, WEST - 0.5, 2.1, 0.36)
    nk.cyl(0.42, 0.9, (90.0, -50.2, DOCK), "wood", seg=10)                       # two tin cups chained to a barrel head
    for s in (-1, 1):
        nk.cyl(0.07, 0.14, (90.0 + s * 0.15, -50.2, DOCK + 0.9), "gold", seg=7)
    nk.tube([(89.85, -50.2, DOCK + 0.97), (90.0, -50.05, DOCK + 0.92), (90.15, -50.2, DOCK + 0.97)], 0.012, "wood_dark", sides=3)
    nk.collider_circle(90.0, -50.2, 0.45, z0=DOCK - 1, z1=DOCK + 1.5)
    nk.light((86, -50, DOCK + 3), "#ffc477", 1.0, 12)
    nk.light((66, -50.5, DOCK + 2.6), "#ffd9a0", 1.0, 10)
    # ---- the east dock: the gangway, the shop, the posters, the watch's boot-dots
    for y in (-58.5, -67.5, -78.5, -88.5):
        lp.post_lantern(90.4, y, DOCK, glass="window_warm" if y != -78.5 else "lagoon_glow")
    for y in (-61.5, -80.2):
        lp.post_lantern(83.6, y, DOCK, 2.8, low=False)
    lp.stand_billboard("poster_indigo", 90.5, -63.2, DOCK, WEST, 1.5, 2.2)
    put("bench", 90.2, -55.6, WEST, ref=DOCK)
    put("bench", 89.6, -82.0, WEST, ref=DOCK)
    put("planter", 90.3, -60.2, EAST, 0.9, ref=DOCK)
    put("planter", 90.3, -85.4, EAST, 0.9, ref=DOCK)
    for k in range(4):                                                           # brass boot-dots in pairs, close on purpose
        for s in (-0.22, 0.22):
            nk.cyl(0.13, 0.012, (87.2, -68.6 - k * 1.1 + s, DOCK + 0.012), "gold", seg=8)
    nk.tube([(88.9, -88.5, DOCK), (88.9, -88.5, DOCK + 0.5)], 0.5, "wood_dark", sides=10)      # a coil of tarred rope: a seat that dips
    nk.torus(0.42, 0.14, (86.4, -87.6, DOCK + 0.14), "wood_dark", seg=12, sides=5)
    nk.torus(0.4, 0.14, (86.4, -87.6, DOCK + 0.38), "wood_dark", seg=12, sides=5)
    put("crate", 84.2, -86.6, 0.5, ref=DOCK)
    put("barrel", 85.0, -88.3, ref=DOCK)
    lp.palm(89.6, -88.2, DOCK, 6.8)
    nk.light((87, -72, DOCK + 3.2), "#ff8fc8", 1.2, 13)
    nk.light((87, -84, DOCK + 3.2), "#ffc477", 0.9, 12)
    for y in (-55, -62, -69, -76, -83):
        nk.garland((90.8, y, DOCK + 6.2), (83.2, y - 3.5, DOCK + 5.0), 0.7, 0.55, colors=("bulb", "bulb", "lagoon_glow", "bulb", "lagoon_bougain"))
    # ---- the south boardwalk
    for x in (36, 44.5, 53, 61.5, 70, 78.5):
        lp.post_lantern(x, -95.2, DOCK, glass="lagoon_glow" if int(x) % 2 else "window_warm")
    for x in (40, 57, 74):
        put("bench", x, -94.9, NORTH, ref=DOCK)
    for x, h in ((32, 7.5), (48.5, 6.4), (65.5, 7.2), (82, 6.6)):
        lp.palm(x, -95.0, DOCK, h)
    for x in (37.5, 55, 59, 72, 76.5):
        put("fern", x, -95.5, 0, 1.2, ref=DOCK)
    for x in (43, 62.5, 80):
        put("rock_small", x, -95.4, R.uniform(0, 6), 1.0, ref=DOCK)
    nk.disc(0.9, (42, -92.5, DOCK + 0.02), "lagoon_glow", seg=20)                      # the brass compass set in the planks
    nk.disc(1.05, (42, -92.5, DOCK + 0.018), "gold", seg=20, inner=0.9)
    nk.add([(42, -92.5, DOCK + 0.03), (41.9, -92.5, DOCK + 0.03), (42.75, -92.05, DOCK + 0.03)], [[0, 1, 2]], "velvet_red")
    lp.plank_sign("Leave warmer than the plank found you.", 66, -96.0, DOCK + 2.4, NORTH, 3.0, 0.42)
    nk.light((50, -93, DOCK + 3), "#ffc477", 0.9, 13)
    nk.light((72, -93, DOCK + 3), "#ffc477", 0.9, 13)
    for x in (34, 47, 60, 73):
        nk.garland((x, -96.2, DOCK + 5.2), (x + 13, -96.2, DOCK + 5.2), 1.0, 0.6, colors=("bulb", "lagoon_glow", "bulb", "bulb"))
    # ---- the west dock: the battery, Dock Salt, the warehouse front
    for y in (-65.5, -76, -83.5, -91):
        lp.post_lantern(45.2 if y > -80 else 39.5, y - (0 if y > -80 else 0.4), DOCK)
    put("barrel", 36.6, -84.6, ref=DOCK)                                           # barrels for tables
    put("barrel", 36.9, -87.0, ref=DOCK)
    put("crate", 31.0, -83.4, 0.2, ref=DOCK)
    put("crate", 31.0, -88.6, 0.6, 1.2, ref=DOCK)
    put("bench", 31.0, -92.2, EAST, ref=DOCK)
    lp.palm(31.2, -79.5, DOCK, 7.4)
    lp.palm(31.6, -94.6, DOCK, 6.2)
    put("bench", 44.6, -69.3, EAST, ref=DOCK)
    put("planter", 39.9, -64.6, EAST, 0.9, ref=DOCK)
    put("planter", 39.9, -73.6, EAST, 0.9, ref=DOCK)
    lp.plank_sign("Share the salt. Keep the last word.", 33.6, -83.3, DOCK + 0.9, SOUTH + 0.0, 2.3, 0.36, post=DOCK)
    lp.plank_sign("Roses only. Apologies are not shot.", 37.2, -75.6, DOCK + 2.0, SOUTH, 2.4, 0.4, post=DOCK)
    for sx, r in ((-0.2, 0.15), (0.2, 0.15)):                                      # the guest's brass feet, and the knees
        nk.cyl(r, 0.012, (38.55 + sx, -78.25, DOCK + 0.012), "gold", seg=8)
        nk.cyl(r * 1.8, 0.012, (38.4 + sx * 2.4, -79.9, DOCK + 0.012), "gold", seg=8)
    nk.light((40, -79, DOCK + 3.2), "#ffb45a", 1.0, 13)
    nk.light((42, -67, DOCK + 3.2), "#ffc477", 0.9, 12)
    for y in (-72, -76, -80):
        nk.garland((39.5, y, DOCK + 6.0), (45.8, y - 1.5, DOCK + 4.6), 0.6, 0.55, colors=("bulb", "bulb", "lagoon_bougain"))
    nk.emitter("fireflies", (36, -91, DOCK + 1.6), radius=6)
    nk.emitter("fireflies", (86, -86, DOCK + 1.6), radius=5)
    nk.emitter("petals", (77.2, -38, TOP + 4), radius=4)


def planting(zg):
    """Green on every bare foot of rock and wall."""
    put = nk.put
    for x, y, yaw in ((50.0, -36.4, SOUTH), (60.0, -36.4, SOUTH), (69.6, -36.45, SOUTH), (76.8, -36.45, SOUTH), (79.7, -39.2, WEST),
                      (79.7, -42.6, WEST)):
        put("ivy_wall", x, y, yaw, 1.25, solid=False)
    put("tree_wisteria", 62.0, -33.2, 0.4, 0.85)
    put("bush_flower", 66.2, -31.0, 0, 1.0)
    put("bush_rose", 68.3, -37.2, 0, 1.0)
    put("flowerbed", 70.6, -37.1, 0, 1.0)
    put("fern", 79.2, -41.6, 0, 1.2)
    put("bush_round", 79.1, -38.4, 0, 1.0)
    for x in (70.8, 77.2):
        put("planter", x, -44.2, NORTH, 0.9)
    put("topiary_cone", 34.9, -44.0)
    put("bush_flower", 26.9, -48.4, 0, 1.0)
    D = dict(ref=DOCK)
    for x, y, k, sc in ((30.4, -90.2, "fern", 1.3), (30.5, -86.2, "bush_round", 1.0), (30.4, -77.2, "fern", 1.2), (30.6, -75.4, "bush_flower", 1.0),
                        (30.3, -96.0, "rock_small", 1.2), (34.0, -96.0, "bush_flower", 1.0), (51.0, -96.1, "bush_round", 1.0),
                        (69.0, -96.0, "bush_flower", 1.0), (85.5, -95.2, "fern", 1.3), (87.6, -93.6, "rock_small", 1.2), (78.4, -48.8, "bush_flower", 1.0),
                        (60.6, -48.9, "fern", 1.1), (50.4, -56.3, "flower_urn", 1.0), (47.2, -62.4, "flower_urn", 1.0), (49.0, -38.0, "fern", 1.1),
                        (62.0, -39.4, "fern", 1.1), (39.9, -91.6, "bush_round", 0.9), (90.3, -57.4, "bush_flower", 0.9), (90.3, -79.6, "bush_round", 0.9)):
        put(k, x, y, R.uniform(0, TAU), sc, **D)
    for x, y in ((46.7, -89.3), (82.3, -89.3), (82.4, -53.8), (58.8, -53.7), (46.8, -63.6), (51.7, -57.6)):
        nk.prop("reeds", (x, y, WATER - 0.05), R.uniform(0, TAU), 1.0)
    # on the Mutiny's deck
    put("barrel", SHIP[0] + 1.7, SHIP[1] - 8.6, ref=deck_z(8.6))
    put("crate", SHIP[0] - 1.2, SHIP[1] - 9.3, 0.4, 0.9, ref=deck_z(9.3))
    put("barrel", SHIP[0] - 2.3, SHIP[1] + 4.3, ref=deck_z(-4.3))


# ================================================================ 6. MARKS
def marks(zg, yg):
    pts = [(51.6, -86.5), (50.6, -80), (50.3, -70), (50.6, -61), (52.6, -55.6), (54.6, -47.4), (56.6, -55), (60, -57.2), (66, -56.6),
           (71, -57.2), (72.3, -62), (72.3, -72), (72.3, -81), (70.5, -85.6), (64, -86.4), (57, -86.8)]
    nk.path("boat", [(x, y, WATER + 0.06) for x, y in pts], closed=True)
    # the pirate keeps the starboard rail of the Mutiny; the watch is called from the head of the brow
    nk.mark("MASCOT", "pirate", (SHIP[0] - 1.6, SHIP[1] - 3.2, deck_z(3.2)), WEST, zone="lagoon")
    nk.mark("STAGE", "watch", (SHIP[0] + 2.2, yg, zg), EAST)
    nk.mark("SHOW", "watch", (88.0, yg, DOCK), WEST)
    lp.sign_board("Watch, If You Please", 83.4, yg - 3.4, DOCK + 4.4, EAST, 4.2, 0.8, sub="Gangway, nightly. Eyes invited.")
    for y in (yg - 5.6, yg - 1.2):
        nk.cyl(0.14, 5.6, (83.35, y, DOCK), "wood", seg=8)
        lp.glint((83.35, y, DOCK + 5.8), 0.2, "gold")
        nk.collider_circle(83.35, y, 0.2, z0=DOCK - 1, z1=DOCK + 2)
    # PHOTO yaw = the way the viewer looks
    def look(p, t):
        return math.atan2(t[0] - p[0], -(t[1] - p[1])) + PI
    for pid, p, t, name in (("lagoon_falls", (55.0, -91.5), (55, -45), "The Long Way Past the Falls"),
                            ("lagoon_ship", (76.5, -42.6), (78, -70), "Under the Crimson Sails"),
                            ("lagoon_moon", (55.0, -40.0), (62, -75), "Lantern Water")):
        z = nk.ground(*p)
        nk.mark("PHOTO", pid, (p[0], p[1], z), look(p, t), name=name)
        nk.disc(0.75, (p[0], p[1], z + 0.06 + (0.5 if pid == "lagoon_moon" else 0)), "gold", seg=20, inner=0.6) if pid != "lagoon_moon" else None
    # guest lanes
    nk.lane("lane_lagoon_1", [(28, -40.5), (30, -46.3), (36.5, -46.6), (38, -41.6), (50, -41.6), (60, -41.6), (64.6, -42), (77, -42),
                             (77, -39), (65, -38.6), (65, -24.5), (63, -24.5), (63, -38.6), (50, -38.6), (39, -39), (36, -45),
                             (30.5, -45), (28.5, -39.5)], step=1.5)
    nk.lane("lane_lagoon_2", [(31.5, -46.6), (38.6, -47), (47.6, -47), (49.0, -47.6), (49.2, -43.5), (53, -42.2), (59, -42.6), (60.5, -45.2),
                             (60.2, -50.4), (70, -50.6), (80.5, -50.8), (79.6, -46.5), (68, -46.5), (65, -43), (50, -43), (36, -43)],
            start_z=TOP, step=1.2)
    nk.lane("lane_lagoon_3", [(86.5, -52), (87.2, -88), (84, -92.6), (48, -92.8), (42.5, -88), (42.2, -66), (44.8, -63.4), (47, -61.5),
                             (47.2, -57.5), (49.4, -55.5), (49.4, -51), (48.6, -56.5), (46.8, -63.6), (44, -66), (44, -90), (48, -93.6),
                             (85, -93.6), (88.6, -88), (88.4, -52)], start_z=DOCK, step=1.5)


# ================================================================ BUILD
street()
harbour_light()
cave()
the_fall()
stairs_and_landings()
excuse_yard()
the_shadow()
quays()
water()
EAST_ROW = buildings()
CAP = nk.capture("legacy/build_lagoon.py")
legacy(CAP)
ZG, YG = mutiny()
siren_kiss()
pearl_counter(EAST_ROW["warehouse_wharf"])
dressing(ZG, YG)
planting(ZG)
marks(ZG, YG)
# every guest mark of the old lagoon is re-made above by hand, so nothing is left to rescue
for m in nk._manifest:   # what stands on the street also hides what is behind it from the dock: the ground under it is solid
    if m["kind"] == "OCCLUDER" and 1.0 <= m["props"]["y0"] <= TOP and m["props"]["y1"] > TOP + 2:
        m["props"]["y0"] = DOCK - 0.3
        m["pos"][1] = DOCK - 0.3
nk.rim(9.0, cap="stone_castle")
nk.audit("lagoon")
for kind in ("PROP", "LIGHT", "BUILDING", "COLLIDER"):
    print("LAGOON", kind, sum(1 for m in nk._manifest if m["kind"] == kind))
nk.export("lagoon", preview=[
    ((27.5, -40, 4.7), (70, -52, 0)),          # from the hub gate
    ((64, -23.5, 4.7), (66, -60, -1)),         # down Smuggler's cleft
    ((49, -93, -0.8), (62, -50, 2)),           # the basin from the boardwalk
    ((87.5, -90, -0.8), (84, -60, 2)),         # the east dock and the Mutiny
    ((63, -62, 70), (63, -61.9, 0)),           # plan
    ((40, -64.5, -0.8), (37, -55, 0)),         # into the Shadow
    ((55.5, -43.5, -0.8), (55.5, -37, -1)),    # the cave
])
