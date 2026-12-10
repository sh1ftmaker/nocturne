"""THE PROMISE (zone "hub"): arrival court, Lantern Row climbing to the fountain plaza, the Moonwater canal
with its quay and the Kissing Bridge up to the Court gate.  This is the EXEMPLAR land of the remodel:
read it top to bottom before building another land (docs/remodel_plan.md).

Order of work, which every land should follow:
  1. nk.begin(zone); nk.terrain(height, material, hole)      the ground, also the walkable height field
  2. decks / stairs / bridges / walls                        everything else people stand on or are stopped by
  3. buildings (nk.lt, nk.lt_row)                             enclose every street; fronts flush, plinths on slopes
  4. set pieces (new geometry, or cap.take() from the legacy script)
  5. dressing at eye level, planting, overhead garlands, lights, emitters
  6. marks: every gameplay id, lanes (nk.lane), DATE nooks, SPAWN
  7. nk.export(zone, preview=[...])

Run: Blender -b --factory-startup --python-exit-code 1 -P build_hub.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402
from mathutils import Vector  # noqa: E402

PI, TAU = math.pi, math.tau
R = random.Random(7)
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0   # yaw of something FACING that way

PLAZA = 3.0          # height of The Promise
QUAY = 0.9           # the lower walk along the canal
WATER = 0.35
BANK = 5.0           # north bank, level with the Court gate
PLAZA_R = 17.5
GATE_Y = -86.0

nk.begin("hub")
WALL = "stone_castle"        # pale ashlar: park walls, quay walls, the bridge
WALL_DARK = "stone_gothic"   # dark ashlar: plinths, arch rings


# ================================================================ 1. GROUND
def height(x, y):
    if y < 22:
        return park.base(x, y)                     # arrival 0, the Row climbs, the plaza at +3
    if y < 23:
        return PLAZA - (PLAZA - QUAY) * (y - 22)   # retaining wall (a real wall is built over this cell)
    if y < 27:
        return QUAY
    if y < 28:
        return QUAY - 1.8 * (y - 27)               # into the water: deeper than a walker will step
    if y < 33:
        return QUAY - 1.8
    if y < 34:
        return QUAY - 1.8 + (BANK - QUAY + 1.8) * (y - 33)
    return BANK


def in_alley(x, y):
    """The two side streets from the plaza to the Hexwood and Circuit gates."""
    return abs(x) > 15 and -1.0 < y < 9.0


def material(x, y):
    if y >= 34:
        return "plaza_stone"
    if y >= 28:
        return "marble_dark"                       # the canal bed
    if y >= 22:
        return "cobble"
    if math.hypot(x, y) < PLAZA_R + 0.8 or y < GATE_Y:
        return "plaza_stone"
    if (abs(x) < 6.5 and y < -15) or -46 < y < -34 or y >= -22 or (y > -34 and abs(x) < 17):
        return "cobble"
    return "grass"


STAIRS_X = 10.5      # the two flights from the plaza down to the quay (mirrored)


def hole(x, y):
    return abs(abs(x) - STAIRS_X) < 1.5 and 17 < y < 23


nk.terrain(height, material, hole)


def ground_details():
    # the plaza: a dark ring where the parade turns, a gold line, a compass of marble rays
    nk.disc_on(0, 0, 14.9, "marble_dark", lift=0.035, inner=10.1, seg=64, rings=2)
    nk.disc_on(0, 0, 10.1, "gold", lift=0.04, inner=9.9, seg=64, rings=1)
    nk.disc_on(0, 0, 15.1, "gold", lift=0.04, inner=14.9, seg=64, rings=1)
    nk.disc_on(0, 0, PLAZA_R + 0.6, "marble", lift=0.035, inner=PLAZA_R, seg=64, rings=1)
    for k in range(16):
        a = k / 16 * TAU
        c, s = math.cos(a), math.sin(a)
        w = 0.5
        pts = [(c * 15.4 - s * w, s * 15.4 + c * w), (c * 15.4 + s * w, s * 15.4 - c * w), (c * 17.3, s * 17.3)]
        nk.add([(x, y, PLAZA + 0.045) for x, y in pts], [[0, 1, 2]], "gold" if k % 2 else "marble_dark")
    # Lantern Row: a marble kerb line each side and a centre seam the parade follows
    for sx in (-1, 1):
        nk.road_on([(sx * 5.6, GATE_Y + 3), (sx * 5.6, -18.5)], 0.35, "marble", lift=0.05)
    nk.road_on([(0, GATE_Y + 2), (0, -19)], 0.3, "marble_dark", lift=0.045)
    nk.pave([(-6.5, -46), (6.5, -46), (6.5, -34), (-6.5, -34)], "plaza_stone", lift=0.04)   # the crossing
    # arrival court: a welcome mat of dark marble under the gate
    nk.pave([(-9, -92), (9, -92), (9, -84), (-9, -84)], "marble_dark", lift=0.035)


# ================================================================ 2. CANAL, QUAY, BRIDGE, STAIRS
def canal():
    x0, x1 = -30.0, 30.0
    nk.water([(x0, 27), (x1, 27), (x1, 33.4), (x0, 33.4)], WATER)
    # south retaining wall under the plaza edge, north wall up to the bank
    for a, b in (((x0, 22.5), (-STAIRS_X - 1.5, 22.5)), ((-STAIRS_X + 1.5, 22.5), (-3.6, 22.5)),
                 ((3.6, 22.5), (STAIRS_X - 1.5, 22.5)), ((STAIRS_X + 1.5, 22.5), (x1, 22.5))):
        nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), 1.0, QUAY - 0.6, QUAY - 0.6, PLAZA, PLAZA, WALL)
    nk._wall_seg((x0, 33.6, 0), (x1, 33.6, 0), 0.8, WATER - 1.6, WATER - 1.6, BANK, BANK, WALL)
    nk.box((60, 0.5, 0.22), (0, 27.2, QUAY - 0.2), "marble")                       # quay kerb
    for a, b in ((x0, -STAIRS_X - 1.8), (-STAIRS_X + 1.8, -3.6), (3.6, STAIRS_X - 1.8), (STAIRS_X + 1.8, x1)):
        nk.box((b - a, 0.16, 0.3), ((a + b) / 2, 22.96, PLAZA - 0.75), "marble")    # string course under the rail
        nk.box((b - a, 0.2, 0.45), ((a + b) / 2, 22.98, QUAY), "stone_gothic")      # plinth course at the quay
    nk.box((60, 0.16, 0.3), (0, 33.2, BANK - 0.75), "marble")
    for x in range(-28, 29, 4):                                                    # mooring rings and wall arches
        nk.torus(0.16, 0.03, (x, 27.48, QUAY - 0.25), "gold", seg=10, sides=4, rot=(PI / 2, 0, 0))
        if abs(x) > 5:
            nk.arch(2.2, 1.3, 0.25, 0.3, (x + 2, 33.25, WATER + 0.2), WALL_DARK, yaw=0, seg=10)
            nk.box((2.2, 0.1, 2.3), (x + 2, 33.22, WATER + 0.2), "black")
    # the canal runs on under the walls of the neighbouring lands: two dark tunnel mouths with grates
    for sx in (-1, 1):
        X = sx * 30.2
        nk.box((1.2, 12.4, 7.6), (X + sx * 0.4, 28.0, QUAY - 1.9), WALL)
        nk.arch(5.2, 1.5, 0.5, 0.5, (X - sx * 0.25, 30.2, WATER - 0.2), WALL_DARK, yaw=EAST if sx > 0 else WEST, seg=14)
        nk.box((0.2, 5.2, 4.2), (X - sx * 0.22, 30.2, WATER - 0.2), "black")
        for k in range(9):
            y = 27.9 + k * 0.58
            nk.tube([(X - sx * 0.36, y, WATER - 0.2), (X - sx * 0.36, y, WATER + 3.6)], 0.035, "iron", sides=4)
        nk.light((X - sx * 1.6, 30.2, WATER + 2.6), "#7fd4ff", 0.8, 10)
        nk.put("ivy_wall", X - sx * 0.3, 24.6, WEST if sx > 0 else EAST, 1.3, ref=QUAY)
        nk.collider_box(X, 25, 1.4, 5, z0=QUAY - 1, z1=QUAY + 3)
    nk.emitter("mist", (0, 30, WATER + 0.3), radius=9)
    nk.emitter("mist", (-18, 30, WATER + 0.3), radius=8)
    nk.emitter("mist", (18, 30, WATER + 0.3), radius=8)
    for x, y, s in ((-22, 30.5, 1.2), (-9, 31.6, 0.9), (13, 29.4, 1.1), (24, 31.5, 1.0)):
        nk.prop("lily_pads", (x, y, WATER + 0.01), R.uniform(0, TAU), s)
    for x in (-27.5, -16, 19, 27):
        nk.prop("reeds", (x, 32.9, WATER), 0, 1.1)


def stairwells():
    for sx in (-1, 1):
        x = sx * STAIRS_X
        nk.stairs((x, 23.0, QUAY), (x, 17.0, PLAZA), 3.0, "plaza_stone", side=WALL)
        for dx in (-1.64, 1.64):                                   # cheek walls of the well, with a rail on top
            nk._wall_seg((x + dx, 17, 0), (x + dx, 23, 0), 0.28, QUAY - 0.5, QUAY - 0.5, PLAZA + 0.95, PLAZA + 0.95, WALL)
            nk.tube([(x + dx, 17, PLAZA + 1.0), (x + dx, 23, PLAZA + 1.0)], 0.06, "gold", sides=6)
            nk.collider_box(x + dx, 20, 0.3, 6.2, z0=QUAY - 1, z1=PLAZA + 1.8)
        nk.light((x, 21, PLAZA + 0.4), "#ffc477", 0.7, 9)


def bridge():
    """The Kissing Bridge: a humped stone arch from the plaza (+3) to the bank in front of the Court gate (+5)."""
    top = nk.bridge((0, 19.0, PLAZA), (0, 37.0, BANK), 7.0, WALL, hump=0.9, deck_mat="plaza_stone", parapet=1.0,
                    parapet_mat="marble", spring=WATER - 0.3, segs=18)
    for sx in (-1, 1):
        for t in (0.0, 0.5, 1.0):                                  # lantern piers
            y = 19 + 18 * t
            z = top(t)
            nk.box((0.7, 0.7, 1.45), (sx * 3.45, y, z), "marble", bevel=0.06)
            nk.box((0.84, 0.84, 0.14), (sx * 3.45, y, z + 1.45), "gold", bevel=0.03)
            lantern((sx * 3.45, y, z + 1.6), 1.1)
            nk.light((sx * 3.3, y, z + 2.4), "#ffc477", 0.9, 11)
        nk.tube([(sx * 3.45, 19 + 18 * k / 18, top(k / 18) + 1.05) for k in range(19)], 0.07, "gold", sides=6)
        for k in range(3):                                         # wisteria spilling over the parapet
            t = 0.25 + 0.25 * k
            nk.prop("vine_hang", (sx * 3.72, 19 + 18 * t, top(t) + 0.95), EAST, 0.95)
    return top


def lantern(pos, s=1.0):
    x, y, z = pos
    nk.cyl(0.22 * s, 0.1 * s, (x, y, z), "gold", seg=8)
    nk.cyl(0.17 * s, 0.42 * s, (x, y, z + 0.1 * s), "bulb", seg=6, r2=0.24 * s, caps=False)
    nk.cyl(0.34 * s, 0.3 * s, (x, y, z + 0.52 * s), "gold", seg=8, r2=0.04)
    nk.sphere(0.07 * s, (x, y, z + 0.88 * s), "gold", seg=6, rings=4)


def balustrades():
    # plaza edge over the canal, broken by the bridge and the two stairwells
    for a, b in (((-29, 21.6), (-STAIRS_X - 1.8, 21.6)), ((-STAIRS_X + 1.8, 21.6), (-3.9, 21.6)),
                 ((3.9, 21.6), (STAIRS_X - 1.8, 21.6)), ((STAIRS_X + 1.8, 21.6), (29, 21.6))):
        nk.rail([(a[0], a[1], PLAZA), (b[0], b[1], PLAZA)], 1.0, "marble", "gold", spacing=1.3)
    # the bank's edge
    for a, b in (((-30, 34.4), (-3.9, 34.4)), ((3.9, 34.4), (30, 34.4))):
        nk.rail([(a[0], a[1], BANK), (b[0], b[1], BANK)], 1.0, "marble", "gold", spacing=1.3)


# ================================================================ 3. BUILDINGS
def ring(name, deg, scale=1.0, r=PLAZA_R + 1.1):
    """A house on the plaza: front on the circle of radius r, facing the fountain."""
    w, d, _ = nk.lt_size(name, scale)
    a = math.radians(deg)
    rr = r + d / 2
    nk.lt(name, rr * math.cos(a), rr * math.sin(a), math.atan2(-math.cos(a), math.sin(a)), scale, plinth=WALL_DARK)


def street(names, x_front, y0, yaw):
    """Houses side by side along Lantern Row starting at y0 going north. A number in the list is a gap."""
    y, out = y0, {}
    for n in names:
        if not isinstance(n, str):
            y += n
            continue
        w, d, _ = nk.lt_size(n)
        cx = x_front + (-d / 2 if yaw == EAST else d / 2)
        out[n] = (cx, y + w / 2, nk.lt(n, cx, y + w / 2, yaw, plinth=WALL_DARK))
        y += w
    return out, y


def buildings():
    west, _ = street(["shop_keepsakes", "townhouse_blue", 3.5, "townhouse_cream", "townhouse_mint", "townhouse_rose"],
                     -6.5, -77.0, EAST)
    east, _ = street(["shop_corner_curios", "hotel_inn", "townhouse_blue"], 6.5, -77.0, WEST)
    street(["cafe_gallery_default"], -6.5, -33.8, EAST)
    street(["house_timber_default", 0.4, "townhouse_cream"], 6.5, -33.8, WEST)
    # The Promise: a ring of fronts with four ways out (Row south, alleys west and east, the bridge north)
    for name, deg in (("shop_corner_charms", 199), ("tower_house_slate", 228),
                      ("townhouse_blue", 137), ("house_stone_rose", 155.5),
                      ("house_stone_gable", 311), ("shop_perfume", 334), ("townhouse_mint", 353.5),
                      ("townhouse_rose", 26), ("shop_patisserie", 44)):
        ring(name, deg)
    return west, east


def rim():
    """The hub's own edge: every land hides the world beyond its border at eye level (plan: RIM)."""
    H = 5.2
    for sx in (-1, 1):
        nk.wall([(sx * 25.6, -99.6), (sx * 25.6, -44.2)], H, WALL, 0.7, cap="marble", step=5)
        nk.wall([(sx * 25.6, -35.8), (sx * 25.6, -22.4), (sx * 33.6, -22.4), (sx * 33.6, -1.2)], H, WALL, 0.7, cap="marble", step=5)
        nk.wall([(sx * 33.6, 9.2), (sx * 33.6, 21.5)], H, WALL, 0.7, cap="marble", step=5)
        nk.wall([(sx * 33.6, 34.5), (sx * 33.6, 39.6), (sx * 5.6, 39.6)], 3.2, WALL, 0.7, cap="marble", step=5)
        # gate piers at each opening
        for (x, y) in ((sx * 25.6, -44.2), (sx * 25.6, -35.8), (sx * 33.6, -1.2), (sx * 33.6, 9.2), (sx * 5.6, 39.6)):
            z = nk.ground(x, y)
            nk.box((1.3, 1.3, H + 1.0), (x, y, z - 0.5), "marble", bevel=0.08)
            nk.box((1.5, 1.5, 0.2), (x, y, z + H + 0.5), "gold", bevel=0.04)
            lantern((x, y, z + H + 0.7), 1.4)
            nk.light((x, y, z + H + 1.2), "#ffc477", 1.0, 12)
            nk.collider_circle(x, y, 0.8)
    nk.wall([(-25.6, -99.6), (25.6, -99.6)], 3.0, WALL, 0.7, cap="marble", step=5)
    # beyond the south wall: a dark line of trees so the arrival never looks out at nothing
    for i in range(15):
        x = -33 + i * 4.7
        nk.prop("tree_pine" if i % 3 else "tree_oak", (x + R.uniform(-1, 1), -104 - R.uniform(0, 3), -0.4), R.uniform(0, TAU),
                R.uniform(1.5, 2.1))


# ================================================================ 4. SET PIECES (from the old hub)
def legacy_pieces(west, east):
    cap = nk.capture("legacy/build_hub.py")
    skip = ("PROP", "BUILDING", "SPAWN", "PATH", "FIREWORK", "PHOTO", "SHOW", "STAGE")
    # the fountain, the statue of the Promise and the wishing bowl beside it
    cap.take((0, 0, 9.9), (0, 0, PLAZA), skip_kinds=skip)
    # the golden NOCTURNE gate with its two walls, and the wisteria crest arch (now the door to the plaza)
    cap.take((-27, 27, -153, -144), (0, GATE_Y + 150, 0), skip_kinds=skip)
    cap.take((-10.5, 10.5, -90.5, -86.5), (0, -20.0 + 88.5, PLAZA), skip_kinds=skip)
    # the two shops: fascia, counter and SHOP mark, re-seated on the new houses
    cx, cy, cz = west["shop_keepsakes"]
    cap.take((-31, -18.2, -117, -109), (cx + 25.5, cy + 113, cz), skip_kinds=skip, colliders=False)
    cx, cy, cz = east["shop_corner_curios"]
    cap.take((17.6, 32, -119.5, -106.5), (cx - 26.0, cy + 113, cz), skip_kinds=skip, colliders=False)
    # stalls, turned to face the street they now stand on
    for old, new, face in (((-15.5, -128), (-9.6, -80.2), EAST), ((15.5, -127), (9.6, -80.2), WEST),
                           ((14.0, -100), (20.6, -12.6), math.atan2(-20.6, -12.6))):
        yaw0 = [m["yaw"] for m in cap.marks("STALL") if abs(m["pos"][0] - old[0]) < 3.5 and abs(-m["pos"][2] - old[1]) < 3.5][0]
        cap.take((old[0], old[1], 3.4), (new[0] - old[0], new[1] - old[1], nk.ground(*new)), yaw=face - yaw0, skip_kinds=skip)
    # the passport lectern and the fingerpost in the arrival court; the menu stand and the poster column
    cap.take((6.6, -130.5, 1.4), (0.4, 37.2, 0), skip_kinds=skip)
    cap.take((-6.8, -128, 2.3), (-0.9, 35.4, 0), skip_kinds=skip)
    cap.take((18.6, -122, 1.3), (-11.2, 93.5, PLAZA), skip_kinds=skip)
    cap.take((-13.5, -101, 1.4), (5.2, 62.6, PLAZA), skip_kinds=skip)
    # way-signs to the lands, each moved to the opening it names
    cap.take((-6, 6, 64, 66), (0, -26.4, BANK), skip_kinds=skip)                       # Court: north end of the bridge
    cap.take((-67, -65, -6, 6), (46.6, 4, PLAZA), skip_kinds=skip)                     # Hexwood: mouth of the west alley
    cap.take((65, 67, -6, 6), (-46.6, 4, PLAZA), skip_kinds=skip)                      # Circuit: mouth of the east alley
    cap.take((40.5, -40.5, 1.6), (-32.6, 5.0, PLAZA), yaw=EAST - math.atan2(-40.5, 21.5) - PI, skip_kinds=skip)
    cap.take((-40.5, -40.5, 1.6), (32.6, 5.0, PLAZA), yaw=WEST - math.atan2(40.5, 21.5) - PI, skip_kinds=skip)
    # the old signs pointed across a flat park: turn their arrows to the new geography
    fix = {"The Gilded Court  ↑": "The Gilded Court  ↑", "←  Hexwood Carnival": "↖  Hexwood Carnival",
           "Velvet Circuit  →": "Velvet Circuit  ↗", "Siren's Lagoon  ↗": "Siren's Lagoon  →",
           "↖  The Velvet Revue": "←  The Velvet Revue", "Siren's Lagoon  ↓": "Siren's Lagoon  →",
           "The Velvet Revue  ↓": "←  The Velvet Revue"}
    for m in nk._manifest:
        if m["kind"] == "SIGN" and m["id"] in fix:
            m["id"] = fix[m["id"]]
    left = cap.rescue(("SHOP", "STALL", "GAME", "STAMP"))
    if left:
        print("HUB rescued", left)


# ================================================================ 5. DRESSING
def garlands():
    # Lantern Row: zigzag strings from eave to eave, well above the parade floats
    y, side = -78.0, 1
    while y < -22:
        z = park.base(0, y) + 8.2
        nk.garland((-6.3 * side, y, z), (6.3 * side, y + 3.5, z + 0.3), 1.1, 0.55,
                   colors=("bulb", "bulb", "neon_pink", "bulb", "bulb", "neon_gold"))
        y += 3.5
        side = -side
    # The Promise: a crown of strings from eight masts to the star in the statue's hand
    hubz = PLAZA + 13.4
    for k in range(8):
        a = math.radians(22.5 + k * 45)
        x, y = 16.6 * math.cos(a), 16.6 * math.sin(a)
        nk.cyl(0.11, 9.2, (x, y, PLAZA), "iron", seg=8)
        nk.cyl(0.3, 0.5, (x, y, PLAZA), "gold", seg=10, r2=0.14)
        nk.sphere(0.2, (x, y, PLAZA + 9.3), "gold", seg=8, rings=6)
        nk.collider_circle(x, y, 0.3, z0=PLAZA - 1, z1=PLAZA + 3)
        nk.garland((x, y, PLAZA + 9.1), (0.6 * math.cos(a), 0.6 * math.sin(a), hubz), 1.6, 0.6,
                   colors=("bulb", "neon_gold", "bulb", "neon_pink", "bulb", "neon_violet"))
        b = math.radians(22.5 + (k + 1) * 45)
        nk.garland((x, y, PLAZA + 9.1), (16.6 * math.cos(b), 16.6 * math.sin(b), PLAZA + 9.1), 1.3, 0.6)
    # the crossing and the two alleys
    for sx in (-1, 1):
        for y in (-44.5, -40, -35.5):
            nk.garland((sx * 7, y, PLAZA + 7.2), (sx * 25, y, PLAZA + 7.2), 1.2, 0.6, colors=("bulb", "neon_violet", "bulb"))
        for y in (0.2, 4, 7.8):
            nk.garland((sx * 19, y, PLAZA + 7.0), (sx * 33, y, PLAZA + 7.0), 1.0, 0.6, colors=("bulb", "neon_pink", "bulb"))
    # the quay: a low string along the wall, reflected in the water
    for x in range(-28, 28, 8):
        if abs(x + 4) > 5:
            nk.garland((x, 22.95, QUAY + 2.5), (x + 8, 22.95, QUAY + 2.5), 0.5, 0.5, r=0.06)


def dressing():
    put = nk.put
    # --- arrival court
    for sx in (-1, 1):
        put("lamp_double", sx * 8.5, -96.5)
        put("banner", sx * 12.5, -93)
        put("banner", sx * 21, -93)
        put("tree_blossom", sx * 16.5, -95.5, R.uniform(0, 6), 1.25)
        put("tree_blossom", sx * 22.5, -89.5, R.uniform(0, 6), 1.1)
        put("planter", sx * 12.5, -89.2, 0)
        put("planter", sx * 19.5, -98.0, 0)
        put("bench", sx * 17, -91.2, NORTH if sx < 0 else NORTH)
        put("topiary_cone", sx * 10.2, -98.2, 0, 1.2)
        put("flowerbed", sx * 15.5, -98.6, 0, 1.3)
        put("flowerbed", sx * 23, -96, EAST, 1.2)
        put("bush_flower", sx * 24, -92.5, 0, 1.2)
        put("rope_post", sx * 4.6, -89.5, EAST)
    put("balloon_cluster", -13.5, -96.5, 0, 1.0, solid=False)
    nk.emitter("petals", (16.5, -95.5, 4), radius=5)
    nk.emitter("petals", (-16.5, -95.5, 4), radius=5)
    nk.light((0, -93, 5), "#ffb86a", 1.2, 18)
    # --- Lantern Row: lamps both kerbs, planters and flowers at the house fronts, benches in the stall pockets
    for i, y in enumerate(range(-74, -20, 8)):
        for sx in (-1, 1):
            if -46 < y < -34:
                continue
            put("lamp", sx * 5.95, y + (2 if sx > 0 else -2))
    for sx in (-1, 1):
        for y in (-71, -62.5, -57.5, -52, -29, -25):
            if sx > 0 and y in (-62.5,):
                continue
            put("planter", sx * 6.05, y + (0.6 if sx > 0 else 0), EAST, 0.9)
        put("bench", sx * 10.2, -83.8, NORTH)
        put("flower_urn", sx * 6.3, -47.2)
        put("flower_urn", sx * 6.3, -32.8)
        put("banner", sx * 6.2, -46.6)
        put("banner", sx * 6.2, -33.4)
    # --- the crossing: Cross Keys, where the first choice is made
    for sx in (-1, 1):
        for y in (-45.2, -34.8):
            put("hedge", sx * 12, y, 0, 1.0)
            put("hedge", sx * 14.2, y, 0, 1.0)
            put("hedge", sx * 20.5, y, 0, 1.0)
            put("flowerbed", sx * 17.4, y, 0, 1.1)
        put("lamp", sx * 9.5, -44.6)
        put("lamp", sx * 22.5, -35.4)
        put("tree_wisteria", sx * 17.4, -47.8, R.uniform(0, 6), 1.15)
        put("tree_wisteria", sx * 17.4, -32.4, R.uniform(0, 6), 1.1)
        put("bench", sx * 16, -44.4, NORTH)
        put("bench", sx * 19, -35.6, SOUTH)
    # --- The Promise
    for k in range(8):
        a = math.radians(k * 45)
        if k in (0, 4):                 # the alleys
            continue
        if k == 6:                      # the Row
            continue
        if k == 2:                      # the bridge
            continue
        put("lamp_double", 16.1 * math.cos(a), 16.1 * math.sin(a), a + PI / 2)
    for deg in (205, 222, 238, 302, 318, 335, 30, 45, 135, 150, 67, 113):
        a = math.radians(deg)
        put("bench", 16.0 * math.cos(a), 16.0 * math.sin(a), math.atan2(-math.cos(a), math.sin(a)))
    for deg in (213.5, 230, 310, 326.5, 37.5, 142.5):
        a = math.radians(deg)
        put("flower_urn", 16.6 * math.cos(a), 16.6 * math.sin(a))
    # tables for two under the plaza's four wisteria trees
    for deg in (247, 293, 62, 118):
        a = math.radians(deg)
        x, y = 15.9 * math.cos(a), 15.9 * math.sin(a)
        put("tree_wisteria", 17.0 * math.cos(a + 0.09), 17.0 * math.sin(a + 0.09), R.uniform(0, 6), 1.2)
        put("cafe_table", x, y)
        for da in (0.0, PI):
            put("cafe_chair", x + 0.85 * math.cos(a + PI / 2 + da), y + 0.85 * math.sin(a + PI / 2 + da),
                math.atan2(math.cos(a + PI / 2 + da), -math.sin(a + PI / 2 + da)) + PI, solid=False)
    # cafe terrace in front of the gallery cafe on the upper Row
    for y in (-31.5, -28, -24.5):
        put("cafe_table", -8.0 + 2.35, y, 0, 0.9)
        put("cafe_chair", -8.0 + 2.35, y + 0.85, SOUTH, solid=False)
        put("cafe_chair", -8.0 + 2.35, y - 0.85, NORTH, solid=False)
    # --- the alleys to Hexwood and the Circuit
    for sx in (-1, 1):
        for x in (21, 27, 32):
            put("planter", sx * x, -0.4, 0)
            put("planter", sx * x, 8.4, 0)
        put("lamp", sx * 24, -0.3)
        put("lamp", sx * 30, 8.3)
        put("ivy_wall", sx * 33.2, -3.5, WEST if sx > 0 else EAST, 1.4)
        put("ivy_wall", sx * 33.2, 12.5, WEST if sx > 0 else EAST, 1.4)
    # --- the plaza's north edge: look-outs over the canal
    for sx in (-1, 1):
        put("lamp", sx * 5.2, 20.6)
        put("lamp", sx * 15.5, 20.6)
        put("lamp", sx * 26, 20.6)
        put("bench", sx * 20.5, 20.3, NORTH)
        put("flower_urn", sx * 13.2, 20.9)
        put("topiary_ball", sx * 7.6, 20.8)
        put("tree_blossom", sx * 28.5, 17.5, R.uniform(0, 6), 1.2)
        put("bush_flower", sx * 30.8, 19.8, 0, 1.2)
        put("bush_rose", sx * 31, 15.5, 0, 1.1)
    # --- the quay
    for x in (-25, -15, 15, 25):
        put("lamp", x, 23.4, ref=QUAY)
    for x in (-20, 20):
        put("bench", x, 23.7, NORTH, ref=QUAY)
        put("barrel", x + 2.2, 23.6, ref=QUAY)
        put("crate", x - 2.4, 23.7, 0.4, ref=QUAY)
    for x in (-27, -23, -7, 7, 14, 23, 27):
        put("ivy_wall", x, 23.02, SOUTH, 1.0, ref=QUAY)
    nk.light((0, 25, QUAY + 2.2), "#ffb86a", 0.9, 10)
    nk.light((-18, 25, QUAY + 2.4), "#ffc477", 0.7, 12)
    nk.light((18, 25, QUAY + 2.4), "#ffc477", 0.7, 12)
    # --- the bank in front of the Court gate: willows over the water
    for sx in (-1, 1):
        put("tree_willow", sx * 10.5, 36.6, R.uniform(0, 6), 1.15)
        put("tree_willow", sx * 24, 36.9, R.uniform(0, 6), 1.3)
        put("bench", sx * 17, 35.3, SOUTH)
        put("lamp", sx * 14, 35.0)
        put("lamp", sx * 28.5, 35.0)
        put("flowerbed", sx * 20.5, 38.6, 0, 1.4)
        put("bush_flower", sx * 13.5, 38.7, 0, 1.2)
        put("bush_round", sx * 29.5, 38.3, 0, 1.4)
        put("topiary_cone", sx * 7.2, 38.4, 0, 1.1)
    nk.emitter("fireflies", (-17, 37, BANK + 1.5), radius=9)
    nk.emitter("fireflies", (17, 37, BANK + 1.5), radius=9)


def gardens():
    """Behind the house rows: the Hush Garden (west, a nook) and a wooded yard (east)."""
    # the lovers' alley between two houses of the west row, through a rose arch
    nk.pave([(-18.6, -64.2), (-6.5, -64.2), (-6.5, -60.9), (-18.6, -60.9)], "cobble", lift=0.04)
    nk.pave([(-24.6, -70), (-18.6, -70), (-18.6, -52), (-24.6, -52)], "plaza_stone", lift=0.04)
    nk.put("rose_arch", -7.6, -62.55, EAST, 1.15, solid=False)
    nk.put("rose_arch", -17.6, -62.55, EAST, 1.15, solid=False)
    nk.garland((-7, -62.5, nk.ground(-7, -62.5) + 4.2), (-18, -62.5, nk.ground(-18, -62.5) + 4.2), 0.5, 0.45, r=0.06,
               colors=("bulb", "neon_pink"))
    nk.put("tree_willow", -22.6, -66.5, 0.5, 1.2)
    nk.put("tree_blossom", -22.8, -54.2, 1.0, 1.1)
    nk.put("bench", -23.6, -60.5, EAST)
    nk.put("candelabra", -24.0, -58.6)
    nk.put("candelabra", -24.0, -62.4)
    for x, y in ((-19.4, -68.6), (-19.4, -53.4), (-24.2, -69.2), (-21.5, -51.6)):
        nk.put("bush_rose", x, y, R.uniform(0, 6), 1.1)
    for x, y in ((-19.2, -65.5), (-19.2, -57.5), (-21.5, -69.4), (-24.2, -55.5)):
        nk.put("flowerbed", x, y, R.uniform(0, 6), 1.0)
    nk.put("ivy_wall", -25.2, -64, EAST, 1.5)
    nk.put("ivy_wall", -25.2, -57, EAST, 1.5)
    nk.put("fern", -24.4, -67.6, 0, 1.3)
    nk.put("fern", -20.2, -52.4, 0, 1.2)
    nk.light((-22, -60.5, nk.ground(-22, -60.5) + 2.2), "#ffb0d0", 0.8, 9)
    nk.emitter("fireflies", (-22, -60.5, nk.ground(-22, -60.5) + 1.2), radius=4)
    nk.emitter("petals", (-22.8, -54.2, 6), radius=3)
    nk.date_spot("hush_garden", (-21.4, -60.5), EAST, name="The Hush Garden", style="bench")

    def free(x, y):
        return nk.terrain_height(x, y) is not None

    # every other back yard is planted thick, so roofs rise out of trees and no wall is bare
    yards = [(-25, -17.5, -84, -72), (-25, -18.5, -51, -46.5), (17.6, 25, -84, -46.5), (-25, -18.4, -33.5, -23),
             (17, 25, -33.5, -23)]
    for n, area in enumerate(yards):
        nk.scatter([("tree_pine", 2), ("tree_oak", 1), ("tree_birch", 2), ("tree_maple", 1)], 5, area, seed=40 + n,
                   keep=free, scale=(1.0, 1.5), gap=2.6)
        nk.scatter(["bush_round", "bush_flower", "fern", "grass_tuft", "grass_tuft"], 14, area, seed=60 + n, keep=free,
                   scale=(0.9, 1.5), gap=1.0)


# ================================================================ 6. MARKS
def marks(top):
    nk.mark("SPAWN", "player", (park.SPAWN[0], park.SPAWN[1], 0), park.SPAWN[2])
    # the parade climbs the Row on the east side, circles the fountain and goes back down on the west
    pts = [(2.7, y) for y in range(-76, -18, 6)]
    pts += [(12.5 * math.cos(a), 12.5 * math.sin(a)) for a in [math.radians(d) for d in range(-72, 253, 12)]]
    pts += [(-2.7, y) for y in range(-22, -78, -6)]
    pts += [(-2.2, -80.5), (0, -82), (2.2, -80.5)]
    nk.lane("parade", pts, closed=True, step=2.5, lateral=2.25)
    nk.mark("SHOW", "parade", nk.at(5.3, -40), WEST)          # at the kerb of the crossing, watching the floats pass
    nk.mark("STAGE", "parade", nk.at(0, -40), EAST)
    nk.mark("SHOW", "fireworks", nk.at(0, 15.6), NORTH)       # on the plaza's north edge, looking up at the keep
    nk.mark("STAGE", "fireworks", (0, 96, 52), 0.0)
    for x, y, z in ((-22, 98, 40), (-11, 100, 46), (0, 102, 50), (11, 100, 46), (22, 98, 40)):
        nk.mark("FIREWORK", "castle", (x, y, z))
    # PHOTO yaw = the way the viewer looks
    nk.mark("PHOTO", "hub_arch", nk.at(0, -96.5), NORTH)
    nk.mark("PHOTO", "hub_promise", nk.at(-2.6, -15.6), math.atan2(2.6, -15.6))
    nk.mark("PHOTO", "hub_stair", (0.0, 26.0, top((26.0 - 19) / 18)), NORTH)     # from the crown of the bridge
    # guest lanes: they follow the slope of the Row, the stairs, the quay and the bridge
    nk.lane("lane_hub_1", [(15.6 * math.cos(i / 28 * TAU), 15.6 * math.sin(i / 28 * TAU)) for i in range(28)], step=3)
    nk.lane("lane_hub_2", [(-3.6, -20), (-3.6, -78), (-4.5, -92), (0, -96), (4.5, -92), (3.6, -78), (3.6, -20), (0, -17.5)])
    nk.lane("lane_hub_3", [(-10.5, 15.5), (-10.5, 24.6), (-4, 25.2), (4, 25.2), (10.5, 24.6), (10.5, 15.5), (5, 16.6), (-5, 16.6)],
            start_z=PLAZA, step=1.5)
    nk.lane("lane_hub_4", [(-1.8, 17), (-1.8, 38.6), (1.8, 38.6), (1.8, 17)], start_z=PLAZA, step=1.5)
    nk.lane("lane_hub_5", [(-24.5, -41.6), (24.5, -41.6), (24.5, -38.4), (-24.5, -38.4)])
    nk.lane("lane_hub_6", [(-33, 2.6), (-18.5, 2.6), (-18.5, 5.4), (-33, 5.4)])
    nk.lane("lane_hub_7", [(33, 2.6), (18.5, 2.6), (18.5, 5.4), (33, 5.4)])
    nk.lane("lane_hub_8", [(-27, 36.6), (-5, 36.2), (5, 36.2), (27, 36.6), (27, 38.2), (-27, 38.2)], start_z=BANK)
    # the second nook: the quay bench in the shadow of the bridge
    nk.put("bench", 5.6, 23.75, NORTH, ref=QUAY)
    nk.put("candelabra", 7.4, 23.5, ref=QUAY)
    nk.put("flower_urn", 3.9, 23.5, ref=QUAY)
    nk.date_spot("kissing_bridge", (5.6, 24.9, QUAY), NORTH, name="Under the Kissing Bridge", style="quay")
    nk.emitter("fireflies", (5.6, 26, QUAY + 1.2), radius=3.5)


ground_details()
canal()
stairwells()
TOP = bridge()
balustrades()
WEST_ROW, EAST_ROW = buildings()
rim()
legacy_pieces(WEST_ROW, EAST_ROW)
garlands()
dressing()
gardens()
marks(TOP)

nk.export("hub", preview=[
    ((0, -99, 2.2), (0, -40, 7)),          # the arrival: gate, Row, fountain and the keep beyond
    ((0, -70, 3.0), (0, 0, 9)),            # on the Row
    ((0, -24, 5.0), (0, 20, 8)),           # stepping into The Promise
    ((-12, 14, 5.2), (10, 32, 3.5)),       # the bridge and canal from the plaza edge
    ((-20, 25, 2.2), (6, 26, 2.6)),        # along the quay, under the bridge
    ((0, 0, 60), (0, 0.1, 0)),             # plan of the plaza
    ((0, -60, 75), (0, -59.9, 0)),         # plan of the Row
    ((-23, -66, 3.2), (-22, -56, 2.6)),    # the Hush Garden
])
