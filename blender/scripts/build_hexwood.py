"""HEXWOOD CARNIVAL (zone "hexwood"): a gothic carnival built through a lantern wood.

The land is a cross of narrow streets round a turning swing ride, on four levels:
  +3   the Asking Arch and the midway (the gate throat, Hex Cross, the long midway north, Witch Walk south)
  +5   the manor rise: forecourt of the Manor of Maybe, Madam's Pour terrace, the graveyard walk, the bay below it
  +6   the Crooked Mile: the two shops, Brim Alley behind Filigree & Brim, a parapet over the tents
  +10  Gallows Hill: the Violet Wheel, the roofless Paper Star tent, the Court postern yard at +9
and one way above them all: the iron catwalk from the Wheel to the tents (+10), with stairs down to Brim Alley and to
the manor forecourt.

Set pieces of the old land (arch, manor front, wheel, ring toss, striker, stalls, stage, swinger) are transplanted
with their marks and wording (nk.capture); everything else is built here. Helpers: hexwood_parts.py.
Run: Blender -b --factory-startup --python-exit-code 1 -P build_hexwood.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402
import hexwood_parts as hp  # noqa: E402
from hexwood_parts import F, PALE, BARK, CANVAS, COPPER, BONE  # noqa: E402
from mathutils import Vector  # noqa: E402

PI, TAU = math.pi, math.tau
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0     # yaw of something FACING that way
R = random.Random(1313)

L3, L5, L6, L9, L10 = 3.0, 5.0, 6.0, 9.0, 10.0          # midway, manor rise, Crooked Mile, postern yard, Gallows Hill
RING = (-62.0, 4.5)                                       # Hex Cross: the swing ride the four streets meet at
AXLE = (-74.0, 82.0)                                      # the Violet Wheel (its plane runs north-south)
CAT_X = -66.5                                             # centre line of the catwalk
STONE = "stone_gothic"
RENAMED = (("Carmine Rue", "Delyth Glynn"), ("Rue's", "Glynn's"), ("Carmine", "Delyth"))

nk.begin("hexwood")
# Hexwood has many materials and long diagonals over its terraces: with the kit's 24 m meshes a view from a far
# corner drew about 300 meshes of this land alone. Larger meshes cost a few thousand more triangles in a street
# view and save about a third of the land's draw calls everywhere.
nk.CHUNK = 36.0


# ================================================================ 1. GROUND
def height(x, y):
    if y >= 64:
        return L9 if (x >= -54 and y <= 80) else L10
    if y >= 42:
        return L6
    if x <= -77 and y >= -13:
        return L5
    return L3


def material(x, y):
    if y >= 64:                                            # Gallows Hill (the Paper Star tent stands on a lawn)
        if y > 98.5:
            return "grass"
        return "cobble" if (x > -80.5 or y < 70.5) else "grass"
    if y >= 42:                                            # the Crooked Mile
        return "cobble" if x > -97.5 else "grass"
    if x <= -77 and y >= -13:                              # the manor rise
        return "cobble" if (x > -88.5 and y < 25.5) else "grass"
    if math.hypot(x - RING[0], y - RING[1]) < 10.8:
        return "cobble"
    if x > -54 and 0.5 < y < 9.5:                          # the gate throat
        return "cobble"
    if -66.3 < x < -57.7 and 9 < y < 42:                   # the long midway
        return "cobble"
    if -67.2 < x < -60.8 and y < -3:                       # Witch Walk
        return "cobble"
    if x < -77 and y < -13.5:                              # the manor's bay
        return "cobble"
    if -77 <= x < -67 and -20.2 < y < -15.8:               # the bay slit
        return "cobble"
    if -55.4 < x < -45.8 and 18.2 < y < 27.8:              # Bell Yard
        return "cobble"
    return "grass"


nk.terrain(height, material)


def ground_details():
    cx, cy = RING
    nk.disc_on(cx, cy, 10.4, "plaza_stone", lift=0.03, inner=9.6, seg=48, rings=1)
    nk.disc_on(cx, cy, 5.6, "stone_gothic", lift=0.035, inner=4.9, seg=40, rings=1)
    nk.disc_on(cx, cy, 5.0, "gold", lift=0.04, inner=4.85, seg=40, rings=1)
    pts = []                                               # the old midway's gold star, under the swings
    for i in range(10):
        a = PI / 2 + i * PI / 5
        rr = 3.3 if i % 2 == 0 else 1.4
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a), L3 + 0.05))
    nk.add(pts, [list(range(10))], "gold")
    for y in (1.3, 8.7):                                   # kerb lines of the throat
        nk.road_on([(-52.5, y), (-38.5, y)], 0.3, "plaza_stone", lift=0.04)
    for x in (-65.9, -58.1):
        nk.road_on([(x, 14.5), (x, 35.3)], 0.3, "plaza_stone", lift=0.04)
    nk.pave([(-38, 0.5), (-34.2, 0.5), (-34.2, 7.5), (-38, 7.5)], "plaza_stone", lift=0.035)        # under the Asking Arch
    # manor forecourt: a pale axis from the stair head to the door
    nk.pave([(-86.6, 2.0), (-77.4, 2.0), (-77.4, 9.0), (-86.6, 9.0)], "plaza_stone", lift=0.035)
    # the graveyard walk
    nk.road_on([(-82.5, 24.5), (-82, 30), (-85, 35.5), (-88, 39.6)], 2.6, "cobble", lift=0.04)
    # Gallows Hill: the marble slab the castle postern sweats cold on
    nk.pave([(-48, 69), (-44.2, 69), (-44.2, 75), (-48, 75)], "marble", lift=0.035)
    nk.disc_on(-59.5, 82, 4.6, "plaza_stone", lift=0.03, inner=4.0, seg=36, rings=1)
    # Witch Walk: a powder-pink fray at the Revue end
    nk.pave([(-67, -21.8), (-61, -21.8), (-61, -18), (-67, -18)], "plaza_stone", lift=0.035)


# ================================================================ 2. TERRACES, STAIRS
def terraces():
    rt = hp.retain
    # A: manor rise over the midway (x -77 | -76): spiked iron railing on a 2 m wall
    for y0, y1 in ((-14.0, 1.9), (9.1, 12.7), (14.3, 41.0)):
        rt((-76.5, y0), (-76.5, y1), L3, L5, (1, 0), iron=True)
    # B: manor rise over the bay (y -13 | -14)
    for x0, x1 in ((-99.6, -84.5), (-81.5, -76.0)):
        rt((x0, -13.5), (x1, -13.5), L3, L5, (0, -1))
    # C: the Crooked Mile over the graveyard walk (1 m) and over the midway (3 m)
    for x0, x1, zlo in ((-99.6, -90.3, L5), (-85.7, -77.0, L5), (-77.0, -65.4, L3), (-58.6, -44.6, L3)):
        rt((x0, 41.5), (x1, 41.5), zlo, L6, (0, -1))
    # D: Gallows Hill over the Mile (4 m), mostly behind the houses; the postern yard is a metre lower
    for x0, x1, zhi in ((-99.6, -96.2, L10), (-92.2, -73.5, L10), (-71.9, -67.9, L10), (-65.1, -58.7, L10),
                        (-54.4, -44.6, L9)):
        rt((x0, 63.5), (x1, 63.5), L6, zhi, (0, -1))
    # E, F: the wheel court over the postern yard (1 m)
    for y0, y1 in ((64.0, 67.7), (76.3, 80.9)):
        rt((-54.5, y0), (-54.5, y1), L9, L10, (1, 0), parapet=0.6)
    rt((-54.9, 80.5), (-44.6, 80.5), L9, L10, (0, -1), parapet=0.6)

    st = nk.stairs
    st((-72.0, 5.5, L3), (-77.0, 5.5, L5), 7.0, "plaza_stone", side=STONE, cheek=STONE, cheek_h=0.5)      # to the manor
    st((-62.0, 35.5, L3), (-62.0, 42.0, L6), 6.0, "plaza_stone", side=STONE, cheek=STONE)                  # midway to the Mile
    st((-88.0, 40.0, L5), (-88.0, 42.0, L6), 4.0, "plaza_stone", side=STONE, cheek=STONE, cheek_h=0.6)     # graveyard to the Mile
    st((-56.6, 55.5, L6), (-56.6, 64.0, L10), 3.4, "plaza_stone", side=STONE, cheek=STONE)                 # the Gallows Stair
    st((-94.2, 55.5, L6), (-94.2, 64.0, L10), 3.2, "plaza_stone", side=STONE, cheek=STONE)                 # the tent stair
    st((-52.5, 72.0, L9), (-55.0, 72.0, L10), 8.0, "marble", side=STONE, cheek=STONE, cheek_h=0.5)         # postern steps
    st((-83.0, -17.5, L3), (-83.0, -13.0, L5), 2.4, "plaza_stone", side=STONE, cheek=STONE)                # the bay stair


# ================================================================ 3. BUILDINGS
def front(name, fx, fy, yaw, z, **kw):
    """A LanternTown house given the middle of its FRONT line and the way it faces."""
    w, d, _ = nk.lt_size(name)
    cx, cy = fx - math.sin(yaw) * d / 2, fy + math.cos(yaw) * d / 2
    nk.lt(name, cx, cy, yaw, z=z, plinth=STONE, **kw)
    return cx, cy


def buildings():
    b = {}
    # the gate throat
    b["n1"] = front("shop_tailor_harlequin", -42.0, 9.6, SOUTH, L3)
    b["n2"] = front("townhouse_mint", -52.6, 9.3, SOUTH, L3)
    b["s1"] = front("townhouse_rose", -40.39, 0.6, NORTH, L3)
    # backs to the Promise: they close the east side behind Bell Yard
    front("townhouse_blue", -46.6, 24.0, WEST, L3 + 0.2)
    front("townhouse_cream", -46.1, 30.4, WEST, L3 + 0.5)
    # the manor's two flanking tower houses
    front("tower_house_slate", -88.0, -7.9, EAST, L5)
    front("tower_house_slate", -88.0, 19.9, EAST, L5)
    # the Crooked Mile, backs against Gallows Hill (west to east)
    front("townhouse_rose", -89.9, 54.0, SOUTH, L6)
    front("townhouse_blue", -84.5, 51.9, SOUTH, L6)
    b["charm"] = front("shop_perfume", -78.1, 54.0, SOUTH, L6)
    b["brim"] = front("townhouse_mint", -72.3, 47.3, SOUTH, L6)
    front("townhouse_cream", -61.5, 52.5, SOUTH, L6)
    front("townhouse_blue", -51.0, 51.9, SOUTH, L6)
    # Gallows Hill: the inn on the east side of the Wheel court
    front("hotel_inn", -55.2, 90.0, WEST, L10)
    return b


def shop(sid, name, model, centre, fascia_w, slogan, z, out=0.55, awning=False):
    """The park's own board on two lantern posts in front of a LanternTown storefront, and the SHOP mark."""
    x, cy = centre
    fr = cy - nk.lt_size(model)[1] / 2
    y = fr - out
    nk.box((fascia_w + 0.14, 0.07, 0.72), (x, y, z + 2.98), "velvet_purple")
    for zz in (2.94, 3.7):
        nk.box((fascia_w + 0.26, 0.1, 0.05), (x, y, z + zz), "gold")
    nk.sign(name, (x, y - 0.05, z + 3.34), SOUTH, fascia_w, 0.66, style="gothic", sub=slogan)
    nk.mark("SHOP", sid, (x, y - 0.9, z), SOUTH, name=name)
    for k in (-1, 1):
        px = x + k * (fascia_w / 2 + 0.2)
        nk.cyl(0.07, 3.9, (px, y, z), "iron", seg=8)
        nk.cyl(0.18, 0.3, (px, y, z), "iron", seg=8, r2=0.09)
        hp.bead((px, y, z + 4.0), 0.12, "gold")
        nk.tube([(px, y, z + 2.6), (px + k * 0.55, y, z + 2.75)], 0.035, "iron", sides=4)
        hp.lantern((px + k * 0.55, y, z + 1.85), 0.9, glow="window_violet" if k < 0 else "window_warm", chain=0.2)
        nk.collider_circle(px, y, 0.2, z0=z - 1, z1=z + 3)
    nk.light((x, y - 1.0, z + 3.0), "#ffc477", 0.9, 9)
    if awning:                                             # a townhouse turned shop: striped awning from the wall to the board
        n = 8
        w = (fascia_w + 0.3) / n
        for k in range(n):
            x0 = x - (fascia_w + 0.3) / 2 + k * w
            hp.both([(x0, fr - 0.05, z + 4.35), (x0 + w, fr - 0.05, z + 4.35), (x0 + w, y - 0.1, z + 3.74), (x0, y - 0.1, z + 3.74)],
                    "velvet_purple" if k % 2 else "gold")


# ================================================================ 4. SET PIECES OF THE OLD LAND
def set_pieces():
    cap = nk.capture("legacy/build_hexwood.py")
    g = hp.grab
    SK = ("BUILDING", "PATH", "PHOTO", "SHOW", "MASCOT", "STAMP", "BILLBOARD")
    SKP = SK + ("PROP",)
    # the Asking Arch: the old Hexwood entrance, now just inside the gate
    g(cap, hp.in_rect(-73.6, -70.2, -7.0, 7.0), (-72, 0), (-36.6, 4.0), L3, skip_kinds=SKP)
    # the Manor of Maybe: gatehouse, hall, tower, porch, the ride door and its signs
    g(cap, hp.in_rect(-144.3, -128.9, -18.2, 2.2), (-132, -8), (-87.0, 6.0), L5, skip_kinds=SKP)
    # the Violet Wheel: wheel and gondola (DYN), A-frames, deck, queue arch. Skyline: it shows over every wall.
    g(cap, hp.in_rect(-141.6, -124.4, 36.5, 63.5), (-135, 50), AXLE, L10, skip_kinds=SK, group_as="sky")
    for m in nk._manifest:
        if m["kind"] == "DYN" and m["id"] == "ferris_wheel":
            m["props"]["vis"] = "sky"
    # Glynn's Ring Toss on the long midway, counter to the east
    g(cap, hp.in_obb(-90.5, 8.5, 0.72, -4.4, 4.4, -3.6, 2.6), (-90.5, 8.5), (-70.3, 23.0), L3, EAST - 0.72, skip_kinds=SKP)
    # the Swooning Bell opposite, its back to Bell Yard
    g(cap, hp.in_obb(-86, -14, NORTH + 0.12, -2.1, 2.1, -2.2, 1.5), (-86, -14), (-56.8, 22.8), L3, WEST - NORTH - 0.12,
      skip_kinds=SKP)
    # the three stalls (their barrel and crate come along)
    g(cap, hp.in_obb(-76, -11.5, NORTH, -2.7, 2.7, -2.05, 1.3), (-76, -11.5), (-47.6, 10.7), L3, SOUTH - NORTH, skip_kinds=SK)
    g(cap, hp.in_obb(-108.5, -12, NORTH + 0.25, -2.7, 2.7, -2.05, 1.3), (-108.5, -12), (-86.6, 20.0), L5, EAST - NORTH - 0.25,
      skip_kinds=SK)
    g(cap, hp.in_obb(-101, 15, 0.25, -2.7, 2.7, -2.05, 1.3), (-101, 15), (-45.6, -0.7), L3, NORTH - 0.25, skip_kinds=SK)
    # the paper-star stage, turned to face west so the Wheel turns behind the reader
    g(cap, hp.in_rect(-148.2, -140.3, 11.7, 22.3), (-145, 17), (-85.0, 82.0), L10, PI, skip_kinds=SKP)
    # the swing ride at Hex Cross, and the turning star for the big top
    g(cap, hp.in_circle(-90, 31.5, 4.75), (-90, 31.5), RING, L3, skip_kinds=SKP, colliders=False)
    nk.collider_circle(RING[0], RING[1], 4.65, z0=L3 - 1, z1=L3 + 6)
    g(cap, hp.in_circle(-116, 28, 1.6), (-116, 28), (-50.2, -8.2), L3, geometry=False, kinds=("DYN",))
    for m in nk._manifest:                                 # the cast was renamed after the old land was written
        for old, new in RENAMED:
            if isinstance(m.get("id"), str) and m["kind"] == "SIGN":
                m["id"] = m["id"].replace(old, new)
            for key in ("name", "sub", "text"):
                if isinstance(m["props"].get(key), str):
                    m["props"][key] = m["props"][key].replace(old, new)


# ================================================================ 5. THE CATWALK
def catwalk():
    """Iron grate from the Wheel to the tent roofs (+10): over the Mile, between the two shops, above the long
    midway to a crow's nest over Hex Cross. Stairs: down to Brim Alley, and from the nest to the manor forecourt."""
    z = L10 + 0.03
    x0, x1 = CAT_X - 1.2, CAT_X + 1.2
    up = Vector((0, 0, 1))
    legs = [(x, y, nk.terrain_height(x, y)) for y in (17.6, 28.4, 38.5, 45.0, 50.2, 55.2) for x in (x0 + 0.1, x1 - 0.1)]
    nest_legs = [(x, y, L3) for x in (-69.0, -64.5) for y in (11.6, 15.3)]
    nk.deck([(x0, 15.5), (x1, 15.5), (x1, 64.0), (x0, 64.0)], z, "iron", thick=0.14)
    for x in (x0, x1):                                     # edge beams and a light truss below
        nk.box((0.14, 48.5, 0.3), (x, 39.75, z - 0.36), "iron")
        zig = [(x, 15.5 + 1.5 * k, z - (0.95 if k % 2 else 0.2)) for k in range(33)]
        nk.tube(zig, 0.035, "iron", sides=3)
        nk.tube([(x, 15.5, z - 0.95), (x, 63.2, z - 0.95)], 0.05, "iron", sides=4)
    for k in range(25):                                    # gold seams across the grate
        nk.box((2.4, 0.06, 0.02), (CAT_X, 15.5 + k * 2.0, z), "gold")
    nk.rail([(x0 + 0.06, 15.5, z), (x0 + 0.06, 63.1, z)], 1.1, "iron", "gold", spacing=1.6, thick=0.07)
    nk.rail([(x1 - 0.06, 15.5, z), (x1 - 0.06, 63.1, z)], 1.1, "iron", "gold", spacing=1.6, thick=0.07)
    for x, y, g in legs:
        nk.tube([(x, y, g - 0.2), (x, y, z - 0.3)], 0.09, "iron", sides=6)
        nk.cyl(0.26, 0.3, (x, y, g), STONE, seg=6)
        nk.collider_circle(x, y, 0.22, z0=g - 1, z1=g + 3)
    for i in range(0, len(legs), 2):                       # cross braces of each trestle
        a, b = legs[i], legs[i + 1]
        lo = max(a[2], b[2]) + 2.6
        nk.tube([(a[0], a[1], lo), (b[0], b[1], z - 0.5)], 0.04, "iron", sides=3)
        nk.tube([(b[0], b[1], lo), (a[0], a[1], z - 0.5)], 0.04, "iron", sides=3)
        nk.tube([(a[0], a[1], lo), (b[0], b[1], lo)], 0.05, "iron", sides=4)
    # the purple brace: wrapped at the exact height of her hat
    for y in (21.0, 34.0, 47.5, 60.5):
        for x in (x0 + 0.06, x1 - 0.06):
            nk.tube([(x, y, z), (x, y, z + 3.25)], 0.05, "iron", sides=5)
            hp.bead((x, y, z + 3.35), 0.1, "gold")
        nk.box((2.5, 0.2, 0.24), (CAT_X, y, z + 2.86), "velvet_purple", bevel=0.05)
        nk.tube([(x0 + 0.06, y, z + 2.2), (CAT_X, y, z + 2.86), (x1 - 0.06, y, z + 2.2)], 0.03, "iron", sides=3)
        hp.lantern((CAT_X, y, z + 2.05), 0.8, glow="window_violet", chain=0.15)
    hp.plaque("Purple brace. Duck, or join the hat's day.", x1 - 0.2, 62.2, z, WEST, 1.5, 0.5, style="gold", post=0.9)
    for k, y in enumerate(range(17, 63, 3)):               # paper lanterns under the grate, low over the midway
        hp.paper_lantern((x0 if k % 2 else x1, y + 0.5, z - 0.95), 0.2 + 0.05 * (k % 3), drop=0.3 + 0.35 * (k % 4), k=k)
    # --- the crow's nest over Hex Cross: uneven stools, the late horn, the laugh vane, a witch-hat roof
    nk.deck([(-69.2, 11.4), (-64.3, 11.4), (-64.3, 15.5), (-69.2, 15.5)], z, "iron", thick=0.14)
    nk.box((5.0, 4.2, 0.1), (-66.75, 13.45, z - 0.26), "wood_dark")
    for x, y, g in nest_legs:
        nk.tube([(x, y, g - 0.2), (x, y, z + 3.3)], 0.1, "iron", sides=6)
        nk.cyl(0.28, 0.3, (x, y, g), STONE, seg=6)
        nk.collider_circle(x, y, 0.24, z0=g - 1, z1=g + 3)
    for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)):
        p, q = nest_legs[a], nest_legs[b]
        nk.tube([(p[0], p[1], L3 + 3.0), (q[0], q[1], z - 0.5)], 0.045, "iron", sides=3)
        nk.tube([(q[0], q[1], L3 + 3.0), (p[0], p[1], z - 0.5)], 0.045, "iron", sides=3)
    R1 = dict(h=1.1, post="iron", top="gold", spacing=1.2, thick=0.07)
    nk.rail([(-69.1, 11.5, z), (-64.4, 11.5, z), (-64.4, 15.4, z), (-65.25, 15.4, z)], **R1)
    nk.rail([(-67.75, 15.4, z), (-69.1, 15.4, z), (-69.1, 14.3, z)], **R1)
    nk.rail([(-69.1, 12.7, z), (-69.1, 11.5, z)], **R1)
    hat = F(-66.75, 13.45, 0, z + 3.3)                     # the roof is a hat with a gold-wire brim
    hat.cyl(3.9, 0.12, (0, 0, 0), "velvet_purple", seg=16)
    hat.torus(3.9, 0.06, (0, 0, 0.06), "gold", seg=24, sides=4)
    hat.cyl(2.3, 1.3, (0, 0, 0.12), "velvet_purple", seg=12, r2=1.25, smooth=False)
    hat.cyl(1.25, 2.3, (0.25, 0, 1.42), "velvet_purple", seg=10, r2=0.05, smooth=False, rot=(0, 0.22, 0))
    hat.torus(2.3, 0.1, (0, 0, 0.2), "gold", seg=20, sides=4)
    hat.bulbs([(3.95 * math.cos(i / 32 * TAU), 3.95 * math.sin(i / 32 * TAU), -0.05) for i in range(33)], spacing=0.6, r=0.08)
    n = F(-66.75, 13.45, 0, z)
    n.cyl(0.24, 0.48, (1.7, -1.45, 0), "velvet_red", seg=8)             # one stool honest,
    n.cyl(0.24, 1.0, (0.9, -1.5, 0), "velvet_purple", seg=8)            # one built a head high
    for sx, hh in ((1.7, 0.48), (0.9, 1.0)):
        n.cyl(0.27, 0.05, (sx, -1.45 if sx > 1 else -1.5, hh), "gold", seg=8)
    n.cyl(0.04, 1.3, (-1.2, -1.75, 0), "iron", seg=5)                   # the late horn, aimed down at the tents
    n.cyl(0.05, 0.9, (-1.2, -1.75, 1.3), "gold", seg=10, r2=0.42, rot=(2.0, 0, 0), smooth=False)
    v = F(-64.45, 11.55, 0.6, z + 3.3 + 0.1)                            # the laugh vane: a filigree hat on a pivot
    v.cyl(0.03, 1.5, (0, 0, 0), "gold", seg=5)
    v.torus(0.42, 0.025, (0, 0, 1.5), "gold", seg=14, sides=3)
    v.cyl(0.22, 0.5, (0, 0, 1.5), "gold", seg=8, r2=0.02, smooth=False)
    v.tube([(0, 0, 1.2), (0.9, 0, 1.2)], 0.02, "gold", sides=3)
    hp.plaque("Lost? Walk toward the ticking.", -66.75, 11.62, z, SOUTH, 1.7, 0.5, style="gold", post=1.12)
    hp.paper_lantern((-66.75, 13.45, z + 3.25), 0.3, mat=hp.PAPER_V, drop=0.5)
    nk.light((-66.75, 13.45, z + 2.2), "#c79aff", 0.8, 9)
    hp.iron_stair((-77.0, 13.5, L5), (-69.2, 13.5, z), 1.5, ground=L3)  # down to the manor forecourt
    # --- the narrow stair down to Brim Alley: the hat goes first
    nk.deck([(-73.4, 61.3), (-72.0, 61.3), (-72.0, 64.0), (-73.4, 64.0)], z, "iron", thick=0.12)
    nk.rail([(-72.0, 61.35, z), (-73.35, 61.35, z), (-73.35, 63.0, z)], **R1)
    nk.rail([(-72.05, 62.95, z), (-72.05, 63.9, z)], h=1.1, post="iron", top="gold", spacing=1.0, thick=0.07)
    for x, y in ((-73.3, 61.4), (-72.1, 61.4)):
        nk.tube([(x, y, L6), (x, y, z - 0.1)], 0.06, "iron", sides=5)
    hp.iron_stair((-65.9, 62.1, L6), (-72.0, 62.1, z), 1.5, ground=L6)


# ================================================================ 6. THE MIDWAY (+3)
def midway():
    z = L3
    # --- the gate throat: Candy Hex and the harlequin tailor on the north, the big top's door on the south
    hp.tent(-50.2, -8.2, 6.6, 4.2, 6.6, ("velvet_red", "cloth_white"), yaw=NORTH, seg=20, flag="velvet_purple", z=z)
    hp.plaque("A CLEAR NO. THE HEX LOSES ITS HAT.", -52.6, 0.2, z, NORTH, 2.2, 0.8, post=1.0)
    for sx in (-1, 1):
        nk.put("rope_post", -50.2 + sx * 1.7, -0.6, NORTH, solid=False)
    nk.light((-50.2, 0.5, z + 3.4), "#ffb45a", 1.1, 11)
    nk.wall([(-49.55, 13.1), (-45.6, 13.1)], 3.6, "wood_dark", 0.22, cap="iron", step=2.5)      # the fence behind Candy Hex
    hp.plaque("Vows end at dawn. Buy the serious sugar.", -45.3, 9.2, z, SOUTH, 1.5, 0.75, style="chalk", post=0.9)
    hp.plaque("Give away the larger half. Then fight.", -48.15, 0.9, z, NORTH, 1.4, 0.7, style="chalk", post=0.9)
    f = F(-36.6, 4.0, EAST, z)                             # the plate on the inside of the Asking Arch
    f.sign("Ask first. The lamps are nosy.", (0, 0.86, 4.35), 4.6, 0.7, style="banner", yaw=PI)
    hp.lectern(-53.9, 8.7, SOUTH, z)
    # --- Hex Cross
    hp.poster(-55.6, 14.0, WEST, "zone_hexwood", 3.2, 1.9, z=1.1, base=z)
    hp.poster(-55.7, -2.6, hp.yaw_to((-55.7, -2.6), RING), "poster_witch", 2.0, 2.9, base=z)
    nk.cyl(0.07, 3.7, (-70.4, 0.5, z), "iron", seg=8)
    hp.bead((-70.4, 0.5, z + 3.8), 0.14, "gold")
    nk.collider_circle(-70.4, 0.5, 0.2, z0=z - 1, z1=z + 3)
    for zz, text in ((3.35, "The Violet Wheel"), (2.95, "Haunted Manor"), (2.55, "Manor Lawn"), (2.15, "Ring Toss"), (1.75, "Shops")):
        nk.sign(text, (-70.25, 0.5, z + zz), EAST, 1.2, 0.3, style="wood")
    nk.light((RING[0], RING[1], z + 6.5), "#ffb45a", 1.2, 16)
    # --- the long midway: Pell's cabinet, the Bell and its board, the violet tent; the ring toss under the catwalk
    hp.tent(-51.2, 34.2, 5.2, 3.4, 5.0, ("velvet_purple", "cloth_white"), yaw=WEST, seg=16, flag="velvet_red", z=z)
    hp.poster(-68.9, 28.7, EAST, "poster_luna", 1.7, 2.4, base=z)
    hp.tent(-71.4, 36.4, 3.4, 2.7, 3.4, ("velvet_red", "velvet_purple"), yaw=EAST, seg=12, flag="velvet_red", z=z)
    nk.put("bench", -72.6, 30.4, EAST)
    nk.collider_box(-71.4, 40.4, 8.0, 0.8, z0=z - 1, z1=z + 3)
    hp.plaque("Missed rings hang on Later.", -67.85, 18.2, z, EAST, 1.5, 0.6, style="banner", post=1.5)
    hp.plaque("You saw the cheat. Tip it like a truth.", -67.85, 27.75, z, EAST, 1.3, 0.6, style="gold", post=0.95)
    bell_board()
    pell_cabinet(-56.25, 19.3, WEST, z)
    nk.light((-62, 30, z + 5.5), "#ff9a6a", 1.0, 14)
    # --- Witch Walk: the star curtain, single file to the Revue
    for k, y in enumerate((-5.6, -8.6, -11.6, -14.6, -17.2)):
        a, b = (-66.9, y, z + 4.6), (-61.1, y + 0.3, z + 4.6)
        hp.star_thread(a, b, sag=0.5, n=7, seed=k, size=(0.14, 0.24),
                       mats=("bulb", "neon_gold", "bulb", "neon_violet") if k < 4 else ("neon_violet", "bulb"))
    f = F(-64.0, -5.2, SOUTH, z)
    f.sign("Single file. You may keep the star.", (0, 0, 5.1), 4.4, 0.7, style="banner", yaw=PI)
    f.sign("Short reading. Ends at midnight.", (-2.75, -0.42, 1.75), 0.8, 0.5, style="chalk", yaw=PI)   # pencil on the playbill
    for sx in (-66.6, -61.4):
        for y0, y1 in ((-5.9, -12.2), (-16.6, -17.9)) if sx > -62 else ((-5.9, -15.4),):
            hp.railing((sx, y0), (sx, y1), h=1.05, z=z, rings=False, step=0.36)
    hp.caravan(-57.5, -14.4, WEST, "Sweet Hexes", "Kind fortunes. Mean ones: cut.", z=z)
    for a, b in (((-61.4, -5.9), (-56.8, -6.3)), ((-59.2, -6.2), (-59.2, -12.0)), ((-59.2, -16.9), (-59.2, -21.5)),
                 ((-43.75, 0.2), (-42.6, 0.2)), ((-57.0, 28.0), (-57.0, 32.4)), ((-57.0, 36.0), (-57.0, 40.9)),
                 ((-38.3, -0.3), (-37.3, -1.2)), ((-38.5, 9.9), (-37.3, 10.4)), ((-72.9, 18.9), (-75.9, 18.9)), ((-73.0, 27.2), (-75.9, 27.2))):
        hp.railing(a, b, h=1.05, z=z, rings=False, step=0.36)
    nk.put("bench", -71.6, -8.0, EAST)                     # a seat for two in the lantern wood
    nk.pave([(-61.4, -16.4), (-59.4, -16.4), (-59.4, -12.4), (-61.4, -12.4)], "cobble", lift=0.035)
    nk.light((-64, -12, z + 3.6), "#c79aff", 0.9, 11)


def bell_board():
    """The Swooning Bell's painted board (5 m): the bell's spine and warm rope hang down its back, into Bell Yard."""
    z = L3
    X = -55.25
    nk.box((0.26, 7.4, 5.2), (X, 22.2, z), "wood_dark")
    nk.box((0.06, 7.0, 4.4), (X - 0.15, 22.2, z + 0.4), "velvet_purple")
    for zz in (0.4, 4.8):
        nk.box((0.1, 7.2, 0.1), (X - 0.17, 22.2, z + zz), "gold")
    hp.bulbs([(X - 0.2, 18.6, z + 5.25), (X - 0.2, 25.8, z + 5.25)], spacing=0.45, r=0.09)
    for k in range(7):                                     # striped pediment
        y = 19.05 + k * 1.05
        hp.both([(X - 0.14, y - 0.55, z + 5.2), (X - 0.14, y + 0.55, z + 5.2), (X - 0.14, y, z + 5.9)],
                "velvet_red" if k % 2 else "cloth_white")
    nk.sign("The bell swoons. Do not catch it.", (X - 0.2, 20.1, z + 2.6), WEST, 1.7, 0.8, style="chalk")
    nk.sign("The Hex does not strike. Guests may.", (X - 0.2, 25.0, z + 2.6), WEST, 1.5, 0.8, style="wood")
    nk.sign("2.45 — HEX, ALREADY KNOWN", (X - 0.2, 25.0, z + 3.7), WEST, 1.5, 0.4, style="chalk")
    nk.box((0.5, 0.9, 0.12), (-57.5, 24.6, z + 1.0), "velvet_purple", bevel=0.04)          # the mallet rest, guest height
    nk.cyl(0.04, 1.0, (-57.5, 24.6, z), "iron", seg=6)
    nk.collider_box(X, 22.2, 0.4, 7.5, z0=z - 1, z1=z + 6)
    nk.occluder((X, 18.5), (X, 25.9), z - 0.5, z + 5.0)
    for zz in (0.5, 4.7):                                  # the back: old show bills, the spine, the rope and its coil
        nk.box((0.06, 7.0, 0.08), (X + 0.15, 22.2, z + zz), "gold")
    for k, (y, zz, w, h, m) in enumerate(((19.6, 2.5, 1.3, 1.8, "cloth_white"), (21.2, 3.1, 1.1, 1.5, "velvet_red"), (21.0, 1.3, 1.0, 1.3, "cloth_white"),
                                          (24.9, 2.7, 1.4, 1.9, "velvet_purple"), (24.6, 1.0, 1.1, 1.2, "cloth_white"))):
        nk.box((0.03, w, h), (X + 0.15, y, z + zz - h / 2), m)
        hp.star(F(X + 0.18, y, EAST, z), (0, 0, zz), 0.22, "neon_gold" if k % 2 else "neon_violet")
    hp.bulbs([(X + 0.2, 18.7, z + 5.1), (X + 0.2, 25.8, z + 5.1)], spacing=0.6, r=0.08)
    nk.tube([(X + 0.2, 23.0, z + 5.2), (X + 0.2, 23.0, z + 0.3)], 0.06, "iron", sides=5)
    nk.tube([(X + 0.3, 23.4, z + 5.0), (X + 0.34, 23.45, z + 2.0), (X + 0.75, 23.6, z + 0.5)], 0.04, "sand", sides=5)
    for k in range(4):
        nk.torus(0.52 - 0.03 * k, 0.07, (X + 0.95, 23.6, z + 0.1 + 0.13 * k), "sand", seg=14, sides=5)
    # the gate is a ribbon, not a lock
    for y in (25.95, 27.55):
        nk.box((0.2, 0.2, 2.3), (X, y, z), "wood_dark", bevel=0.03)
        hp.bead((X, y, z + 2.42), 0.12, "gold")
        nk.collider_circle(X, y, 0.16, z0=z - 1, z1=z + 3)
    nk.tube([(X, 25.95, z + 1.15), (X + 0.25, 26.2, z + 0.95), (X + 0.5, 26.05, z + 0.5), (X + 0.45, 26.25, z + 0.15)], 0.03, "velvet_red", sides=4)
    nk.sign("The rope stays warm. Notice, or pretend.", (X - 0.12, 27.55, z + 1.6), WEST, 0.9, 0.42, style="gold")
    # Bell Yard: a yard the size of a spread cape
    nk.wall([(X, 27.65), (-46.5, 27.65)], 3.2, STONE, 0.4, cap=STONE, step=3.2)
    nk.wall([(-46.4, 21.0), (-46.4, 18.7), (-50.2, 18.7)], 3.2, STONE, 0.4, cap=STONE, step=3.2)
    nk.wall([(-55.0, 18.75), (X, 18.75)], 3.2, STONE, 0.3, step=3.2)
    for x, y, yw in ((-52.6, 27.4, SOUTH), (-48.6, 27.4, SOUTH), (-48.2, 18.95, NORTH)):
        nk.put("ivy_wall", x, y, yw, 1.3, solid=False)
    nk.put("candelabra", -47.3, 26.9)
    nk.put("candelabra", -47.2, 19.6)
    nk.put("flower_urn", -53.6, 19.5)
    nk.put("barrel", -54.3, 20.5)
    nk.put("bush_rose", -52.2, 26.9, 0.4, 1.0)
    nk.put("fern", -47.2, 22.5, 0.0, 1.2)
    hp.plaque("One guest per nook. Curtains do not vote.", -54.6, 27.1, z, SOUTH, 1.2, 0.5, style="gold", post=1.0)
    nk.light((-50.6, 23.0, z + 2.6), "#ffb86a", 0.8, 9)
    nk.emitter("fireflies", (-50.5, 23, z + 1.4), r=4)
    nk.date_spot("bell_yard", (-50.3, 23.0, z), WEST, name="Bell Yard", style="yard")


def pell_cabinet(x, y, yaw, z):
    """ARGENT PELL, in retired brass: a cabinet whose shutter sticks open exactly a bow-length."""
    f = F(x, y, yaw, z)
    f.box((1.5, 0.75, 0.3), (0, 0, 0), "wood_dark", bevel=0.05)
    f.box((1.3, 0.62, 2.2), (0, 0, 0.3), COPPER, bevel=0.05)
    f.box((1.45, 0.72, 0.14), (0, 0, 2.5), "gold", bevel=0.04)
    hp.arch_panel(f, 0.9, 0.5, -0.33, "black", z=1.25, depth=0.05)                 # the open half
    hp.arch_band(f, 0.9, 0.5, 0.08, -0.37, 0.08, "gold", z=1.25, n=6)
    f.box((0.92, 0.05, 0.42), (0, -0.36, 1.86), "gold")                           # the stuck shutter
    f.box((0.9, 0.5, 0.06), (0, -0.5, 1.2), "wood_dark")                          # the empty drawer
    for k in range(3):
        f.box((1.1, 0.04, 0.22), (0, -0.33, 0.42 + k * 0.27), "gold")
        f.sphere(0.035, (0, -0.37, 0.53 + k * 0.27), "wood_dark", seg=6, rings=4)
    hp.star(f, (0, -0.05, 2.9), 0.2, "neon_violet")
    f.sign("ARGENT PELL", (0, -0.35, 2.33), 1.2, 0.26, style="gold")
    f.sign("Pell is retired. Your hurry may join her.", (-1.25, -0.3, 1.55), 0.95, 0.5, style="gold")
    f.sign("Do not consult the cabinet. It blushes.", (-1.25, -0.3, 0.95), 0.95, 0.5, style="wood")
    f.box((1.0, 0.08, 1.3), (-1.25, -0.24, 0.6), "wood_dark")
    f.collider(0, 0, 1.5, 0.8)


# ================================================================ 7. THE MANOR RISE (+5) AND THE BAY BELOW IT (+3)
MIRROR = "glass"


def paper_palm(x, y, z, h=2.7, seed=0):
    """A paper palm from the dark ride's lobby, retired to the bay."""
    Rr = random.Random(seed)
    nk.cyl(0.3, 0.45, (x, y, z), "velvet_purple", seg=8, r2=0.36)
    nk.tube([(x, y, z + 0.4), (x + 0.1, y, z + h * 0.5), (x - 0.05, y + 0.05, z + h)], 0.07, BONE, sides=5)
    for k in range(7):
        a = k * TAU / 7 + Rr.uniform(-0.2, 0.2)
        c, s = math.cos(a), math.sin(a)
        L = Rr.uniform(1.0, 1.4)
        top = Vector((x - 0.05, y + 0.05, z + h))
        mid = top + Vector((c * L * 0.55, s * L * 0.55, 0.28))
        end = top + Vector((c * L, s * L, -0.45))
        side = Vector((-s, c, 0)) * 0.2
        hp.both([top, mid - side, end, mid + side], BONE if k % 3 else "cloth_white")


def manor_rise():
    z = L5
    for y in (1.3, 9.7):                                   # gargoyle piers at the head of the manor stair
        f = F(-76.6, y, EAST, z)
        f.box((1.0, 1.0, 5.1), (0, 0, -2.5), STONE, bevel=0.05)
        f.box((1.2, 1.2, 0.16), (0, 0, 2.6), PALE)
        hp.gargoyle(f, (0, 0, 2.76), 1.0)
        hp.lantern((-76.0, y, z + 1.9), 0.9, glow="window_violet")
        nk.collider_circle(-76.6, y, 0.7, z0=L3 - 1, z1=z + 3.5)
    nk.light((-75.2, 5.5, z + 2.2), "#b78cff", 0.9, 12)
    hp.poster(-79.6, -12.3, NORTH, "poster_argent", 2.0, 2.9, base=z)
    hp.plaque("The door stays shut. Wanting was the room.", -87.2, -10.4, z, EAST, 1.5, 0.6, style="gold", post=1.1)
    # Madam's Pour's terrace: two tables for two, the oath bottles on their shelf
    for tx, ty in ((-80.6, 17.4), (-79.4, 21.6)):
        nk.put("cafe_table", tx, ty)
        nk.put("cafe_chair", tx, ty - 0.85, NORTH, solid=False)
        nk.put("cafe_chair", tx, ty + 0.85, SOUTH, solid=False)
    f = F(-84.2, 23.5, SOUTH, z)
    f.box((2.0, 0.34, 0.08), (0, 0, 1.0), "wood_dark")
    f.box((2.0, 0.34, 0.08), (0, 0, 1.5), "wood_dark")
    for sx in (-0.95, 0.95):
        f.box((0.08, 0.34, 1.6), (sx, 0, 0), "wood_dark")
    for k in range(9):
        f.cyl(0.07, 0.26, (-0.8 + k * 0.2, 0, 1.08 if k % 2 else 1.58), ("window_violet", "glass", "velvet_red")[k % 3], seg=6, r2=0.03)
    f.sign("One true sentence. Then the marble.", (0, -0.2, 0.55), 1.7, 0.5, style="chalk")
    f.collider(0, 0, 2.1, 0.5)
    nk.put("bench", -78.0, -6.2, WEST)
    nk.put("bench", -78.0, 11.0, WEST)
    for x, y in ((-78.1, -1.0), (-78.1, -10.6), (-78.2, 23.4), (-84.6, 0.6), (-84.6, 11.4)):
        nk.put("lamp", x, y)
    for y in (2.4, 8.6):
        nk.put("flower_urn", -78.0, y)
    nk.put("bush_rose", -87.0, -2.6, 0, 1.1)
    nk.put("bush_rose", -87.0, 14.6, 0, 1.1)
    nk.mark("PHOTO", "hexwood_manor", (-70.4, 5.5, L3), WEST, name="Manor Gate")

    # --- the graveyard walk (north of the forecourt, on the way up to the Mile)
    hp.tent(-94.4, 32.4, 4.2, 3.0, 4.4, ("velvet_purple", "velvet_red"), yaw=EAST, seg=14, flag="velvet_red", z=z)
    stones = ((-79.4, 27.6), (-79.2, 30.4), (-79.5, 36.4), (-80.6, 38.9), (-86.0, 27.0), (-88.6, 28.4), (-86.4, 30.6),
              (-89.4, 35.6), (-91.4, 38.0), (-83.0, 38.4), (-88.0, 32.6))
    for k, (x, y) in enumerate(stones):
        hp.gravestone(x, y, z, hp.yaw_to((x, y), (-83.5, 32)) + R.uniform(-0.3, 0.3), 0.8 + 0.5 * R.random(), k)
    hp.dead_tree(-81.0, 33.0, 5.0, z)
    nk.put("bench", -80.4, 31.6, WEST)
    nk.put("lamp", -84.2, 27.4)
    nk.put("lamp", -85.4, 38.4)
    nk.put("candelabra", -90.6, 40.6)
    nk.emitter("mist", (-85, 32, z + 0.15), w=14, d=10, color="#7a5ac8")

    # --- the Manor's bay: where the cars sleep between frights
    z = L3
    for y0, y1 in ((-21.6, -19.0), (-17.0, -14.0)):        # the bay slit: one plank wide of timber fence
        nk.wall([(-77.0, y0), (-77.0, y1)], 3.6, "wood_dark", 0.3, cap="iron", step=3.0, z=z)
    nk.box((0.34, 2.2, 0.4), (-77.0, -18.0, z + 2.5), "wood_dark")
    nk.box((0.3, 2.0, 0.75), (-77.0, -18.0, z + 2.9), "wood_dark")
    hp.lantern((-76.7, -18.0, z + 2.5), 0.8, glow="window_violet")
    for y in (-17.75, -18.95):                             # the cars' rails
        nk.tube([(-99.4, y, z + 0.06), (-85.6, y, z + 0.06)], 0.045, "iron", sides=4)
    for x in range(-99, -85, 1):
        nk.box((0.2, 1.7, 0.06), (x + 0.5, -18.35, z), "wood_dark")
    hp.ride_car(-88.4, -18.35, z, EAST, curtain=0.45)
    hp.ride_car(-92.0, -18.35, z, EAST, curtain=0.15)
    hp.ride_car(-95.6, -18.35, z, EAST, curtain=1.0, glow=True)      # car three keeps its curtain drawn
    hp.plaque("Do not wake a curtain. It believes.", -94.4, -15.0, z, SOUTH, 1.3, 0.5, style="gold", post=1.0)
    nk.put("bench", -79.6, -20.7, NORTH)                   # the paper palms bench
    paper_palm(-81.4, -20.8, z, 2.8, 1)
    paper_palm(-77.9, -20.7, z, 2.5, 2)
    f = F(-86.6, -21.4, NORTH, z)                          # the convinced mirror
    f.box((1.5, 0.12, 2.5), (0, 0, 0.1), "gold", bevel=0.04)
    f.box((1.26, 0.04, 2.2), (0, -0.07, 0.25), MIRROR)
    hp.star(f, (0, -0.02, 2.85), 0.2, "neon_violet")
    g = F(-90.5, -14.25, SOUTH, z)                         # overflow: the gown hooks
    g.box((4.0, 0.1, 0.12), (0, 0, 2.1), "wood_dark")
    for k in range(7):
        g.cyl(0.02, 0.16, (-1.8 + k * 0.6, -0.1, 2.02), "gold", seg=4, rot=(PI / 2, 0, 0))
    for k, m in ((0, "velvet_red"), (2, "velvet_purple"), (5, "cloth_white")):
        x = -1.8 + k * 0.6
        hp.both([g.p(x - 0.2, -0.14, 2.0), g.p(x + 0.2, -0.14, 2.0), g.p(x + 0.42, -0.2, 0.5), g.p(x - 0.42, -0.2, 0.5)], m)
    nk.put("lamp", -86.4, -15.0)
    nk.put("lamp", -97.6, -20.6)
    nk.put("barrel", -98.6, -15.2)
    nk.light((-90, -18, z + 3.2), "#b78cff", 0.8, 11)
    nk.emitter("mist", (-90, -18, z + 0.15), w=16, d=5, color="#8a5ab8")
    # the slit lane to Witch Walk
    hp.lantern_post(-72.0, -15.4, z, 3.2, yaw=-PI / 2)
    hp.lantern_post(-68.6, -20.6, z, 3.2, glow="window_warm", yaw=PI / 2)


# ================================================================ 8. THE CROOKED MILE (+6) AND BRIM ALLEY
def hat_front(x, fr, z):
    """Filigree & Brim's pavement display: hats on stands under the awning, cedar hatboxes by the door."""
    for k, (dx, kind) in enumerate(((-1.5, 0), (-0.95, 1), (1.0, 2), (1.55, 0))):
        f = F(x + dx, fr - 0.6, SOUTH, z)
        if k % 2 == 0:
            f.box((1.3, 0.6, 0.85), (0.28 if dx < 0 else 0.27, 0, 0), "velvet_purple", bevel=0.03)
            f.box((1.36, 0.66, 0.05), (0.28 if dx < 0 else 0.27, 0, 0.85), "gold")
        f.cyl(0.02, 0.3 + 0.1 * kind, (0, 0, 0.9), "gold", seg=5)
        top = 1.2 + 0.1 * kind
        f.cyl(0.3, 0.03, (0, 0, top), ("velvet_purple", "velvet_red", "plush_black")[kind], seg=12)
        f.torus(0.3, 0.012, (0, 0, top + 0.02), "gold", seg=12, sides=3)
        if kind == 0:                                          # the tall hex hat
            f.cyl(0.16, 0.46, (0, 0, top + 0.03), "velvet_purple", seg=10, r2=0.02, smooth=False)
        else:
            f.cyl(0.15, 0.2, (0, 0, top + 0.03), ("velvet_red", "plush_black")[kind - 1], seg=10, r2=0.13)
        f.torus(0.155, 0.02, (0, 0, top + 0.06), "gold", seg=10, sides=3)
    nk.collider_box(x - 1.22, fr - 0.6, 1.4, 0.7, z0=z - 1, z1=z + 2)
    nk.collider_box(x + 1.27, fr - 0.6, 1.4, 0.7, z0=z - 1, z1=z + 2)
    hp.hatboxes(x - 2.0, fr - 0.45, z, (2, 3), 11, r=0.26)


def mile(b):
    z = L6
    shop("charm_cabinet", "The Charm Cabinet", "shop_perfume", b["charm"], 5.6, "Perfume talks. The ribbon agrees.", z)
    shop("filigree_brim", "Filigree & Brim", "townhouse_mint", b["brim"], 4.8, "Brims for the deliberately lost", z, out=1.1, awning=True)
    hat_front(b["brim"][0], b["brim"][1] - nk.lt_size("townhouse_mint")[1] / 2, z)
    hp.plaque("Hats come off only when the hat offers.", -75.7, 46.4, z, SOUTH, 1.3, 0.55, style="gold", post=1.0)
    hp.caravan(-97.0, 49.6, EAST, "Fortunes", "Your chair can void the fortune", z=z)
    # the parapet side: benches for two over the tent roofs, lamps, pits for the black trees
    for x in (-79.0, -52.4):
        nk.put("bench", x, 43.5, NORTH)
    for x in (-92.4, -84.4, -76.6, -68.9, -57.4, -50.0):
        nk.put("lamp", x, 43.3)
    for x, y in ((-82.2, 44.1), (-74.4, 43.9), (-55.4, 44.0), (-48.6, 44.3)):
        nk.disc_on(x, y, 1.0, "grass", lift=0.045, seg=10, rings=1)
        nk.torus(1.0, 0.09, (x, y, z + 0.05), STONE, seg=10, sides=4)
    # between the doors
    for x, y, name in ((-87.4, 53.3, "flower_urn"), (-81.4, 53.3, "flower_urn"), (-64.8, 52.0, "flower_urn"), (-54.4, 51.4, "barrel"),
                       (-47.6, 51.4, "flower_urn"), (-92.5, 53.4, "barrel"), (-58.4, 53.6, "bush_rose"), (-92.5, 54.6, "fern")):
        nk.put(name, x, y)
    nk.put("bench", -46.4, 49.0, WEST)                     # the east end: a seat under the last tree
    nk.put("lamp", -46.6, 52.2)
    nk.put("lamp", -96.5, 54.4)                            # at the foot of each stair up to Gallows Hill
    nk.put("lamp", -58.4, 51.8)
    for k in range(16):                                    # wisteria over the parapet, where it climbs from the midway
        x = -77.0 + k * 0.75 if k < 8 else -58.2 + (k - 8) * 1.3
        hp.wisteria_fall((x, 41.0, z + 0.95), R.uniform(0.8, 1.6), R=R)
    # --- Brim Alley: behind Filigree & Brim, between the hatboxes and the black bark
    hp.canvas_wall([(-69.9, 56.3), (-67.2, 56.3)], z, h=2.7, mats=("velvet_purple", "velvet_red"), stripe=0.45, scallop=0.0)
    hp.canvas_wall([(-65.8, 56.3), (-64.4, 56.3)], z, h=2.7, mats=("velvet_red", "velvet_purple"), stripe=0.45, scallop=0.0)
    for k in range(14):                                    # the valance
        x = -70.0 + k * 0.4
        hp.both([(x, 56.3, z + 3.2), (x + 0.4, 56.3, z + 3.2), (x + 0.4, 56.3, z + 2.75), (x + 0.2, 56.3, z + 2.55), (x, 56.3, z + 2.75)],
                "velvet_purple" if k % 2 else "gold")
    nk.sign("Brim Alley holds one. The doorway stays public.", (-67.2, 56.22, z + 3.45), SOUTH, 3.6, 0.42, style="gold")
    boxes = ((-73.9, 57.2, (3, 2, 4), 0.8), (-69.3, 57.2, (2, 4), 0.6), (-74.2, 60.8, (4, 3, 2), 0.8), (-65.0, 57.1, (3,), 0.4),
             (-68.6, 60.7, (2, 1), 0.55))
    for k, (x, y, hs, r) in enumerate(boxes):
        hp.hatboxes(x, y, z, hs, k + 1)
        nk.collider_circle(x, y, r, z0=z - 1, z1=z + 2)
    hp.lantern_post(-65.0, 59.4, z, 2.7, glow="window_warm", yaw=PI)           # the one oil lamp
    nk.light((-66.0, 59.4, z + 2.4), "#ffb45a", 0.9, 8)
    for x in (-73.6, -70.9):
        nk.put("ivy_wall", x, 62.9, SOUTH, 1.3, solid=False)
    nk.put("fern", -74.3, 59.2, 0.3, 1.1)
    nk.put("fern", -67.0, 60.9, 1.2, 1.0)
    nk.date_spot("brim_alley", (-72.0, 58.95, z), EAST, mascot="witch", name="Brim Alley", style="alley")


# ================================================================ 9. GALLOWS HILL (+10)
def paper_moon(x, y, yaw, z):
    """The crescent-moon photo seat of the old land (PHOTO hexwood_moon)."""
    m = F(x, y, yaw, z)
    m.cyl(1.5, 0.25, (0, 0, 0), STONE, seg=20)
    m.torus(1.5, 0.07, (0, 0, 0.25), "gold", seg=28, sides=5)
    hp.crescent(m, (0.2, 0.1, 2.5), 2.0, "neon_gold", depth=0.3, n=20)
    m.box((1.9, 0.6, 0.18), (0.1, 0.1, 0.8), "velvet_purple", bevel=0.07)
    for sx, sz, r in ((1.7, 3.9, 0.3), (1.4, 1.7, 0.2), (2.0, 2.8, 0.15)):
        hp.star(m, (sx, 0.2, sz), r, "neon_violet")
        m.tube([(sx, 0.25, sz), (sx * 0.6, 0.25, 4.6)], 0.012, "gold", sides=3)
    for s in (-1, 1):
        q = m.p(s * 1.9, -0.4, 0)
        hp.pumpkin(q.x, q.y, z, 0.4, yaw)
        nk.collider_circle(q.x, q.y, 0.4, z0=z - 1, z1=z + 2)
    nk.collider_circle(x, y, 1.55, z0=z - 1, z1=z + 5)
    view = m.p(0, -3.4, 0)
    nk.mark("PHOTO", "hexwood_moon", (view.x, view.y, z), hp.yaw_to(view, (x, y)), name="The Paper Moon")


def hill():
    z = L10
    C = (-85.0, 82.0)                                      # the paper-star stage
    # --- the Paper Star tent: canvas walls, no roof; the Wheel turns over the reader's shoulder
    hp.canvas_wall([(-80.9, 73.6), (-86.8, 73.6)], z, h=3.4)
    hp.canvas_wall([(-90.0, 73.6), (-97.2, 73.6), (-98.8, 77.5), (-98.8, 86.5), (-97.2, 90.4), (-80.9, 90.4), (-80.9, 87.4)], z, h=3.4)
    f = F(-88.4, 73.6, SOUTH, z)
    f.box((3.3, 0.1, 0.7), (0, 0, 3.25), "velvet_purple")
    f.sign("Paper lies kindly. You may catch the lie.", (0, -0.08, 3.6), 3.1, 0.55, style="banner")
    for a in (-40, -20, 20, 40):
        t = math.radians(a)
        x, y = C[0] - 6.5 * math.cos(t), C[1] + 6.5 * math.sin(t)
        nk.put("bench", x, y, hp.yaw_to((x, y), C))
    for a in (-45, -30, -15, 15, 30, 45):
        t = math.radians(a)
        x, y = C[0] - 9.3 * math.cos(t), C[1] + 9.3 * math.sin(t)
        nk.put("bench", x, y, hp.yaw_to((x, y), C))
    nk.mark("SHOW", "paperstar", (-91.6, 82.0, z), EAST)
    s = F(-90.25, 79.4, EAST + 0.35, z)                    # the kneeling sill: one cushion wide
    s.box((1.5, 0.6, 0.3), (0, 0, 0), "gold", bevel=0.05)
    s.box((1.36, 0.5, 0.14), (0, 0, 0.3), "velvet_red", bevel=0.05)
    s.collider(0, 0, 1.5, 0.6)
    hp.plaque("The sill fits one guest. Step only if asked.", -90.9, 77.9, z, EAST, 1.2, 0.5, style="gold", post=0.8)
    hp.plaque("An empty seat is still a reading.", -97.4, 79.4, z, EAST, 1.3, 0.5, style="chalk", post=1.0)
    hp.plaque("Silence counts as a card. Object anyway.", -81.6, 74.4, z, EAST, 1.3, 0.55, style="gold", post=1.1)
    hp.plaque("Fold the star shut if it insults the hour.", -90.4, 84.9, z, EAST, 1.2, 0.5, style="chalk", post=0.8)
    T = z + 4.25
    for k, (a, bb) in enumerate((((-98.8, 77.5), (-80.9, 73.6)), ((-98.8, 86.5), (-80.9, 90.4)), ((-97.2, 73.6), (-97.2, 90.4)),
                                 ((-90.0, 73.6), (-86.0, 90.4)))):
        hp.star_thread((a[0], a[1], T), (bb[0], bb[1], T), sag=1.1, n=11, seed=20 + k)
    nk.put("candelabra", -89.6, 77.0)
    nk.put("candelabra", -89.6, 87.0)
    nk.light((-90, 82, z + 3.6), "#ffd9a0", 1.0, 13)
    # the walk along the hill's lip, from the tent stair to the Wheel
    for x, y in ((-91.4, 65.6), (-83.2, 65.3), (-75.0, 65.3), (-98.0, 71.6), (-96.6, 65.2), (-59.6, 65.2)):
        nk.put("lamp", x, y)
    nk.put("bench", -87.0, 64.9, NORTH)
    nk.put("bench", -79.0, 64.9, NORTH)
    # --- the Wheel court
    hp.plaque("Gondolas list. Bar, or the question.", -63.2, 78.6, z, EAST, 1.3, 0.55, style="gold", post=1.1)
    hp.plaque("The Wheel gossips. Improve the story.", -63.2, 85.4, z, EAST, 1.3, 0.55, style="chalk", post=1.1)
    for x, y in ((-61.4, 66.2), (-55.8, 77.6), (-62.4, 74.6), (-62.4, 89.4), (-56.4, 97.6), (-66.8, 97.4)):
        nk.put("lamp", x, y)
    nk.put("bench", -55.8, 82.0, WEST)
    nk.put("bench", -60.2, 99.2, SOUTH)
    for x, y in ((-68.4, 64.9), (-64.6, 64.9)):
        nk.put("flower_urn", x, y)
    nk.put("flower_urn", -56.0, 86.2)
    nk.put("flower_urn", -56.0, 93.8)
    paper_moon(-64.6, 96.6, hp.yaw_to((-64.6, 96.6), (-61.0, 93.4)), z)
    nk.light((-60, 82, z + 4.5), "#c79aff", 1.0, 15)
    nk.light((-62, 95, z + 3.5), "#ffcf5a", 0.8, 10)
    # --- the Court postern (+9): a black timber frame built round the castle's cold
    zz = L9
    for y in (68.6, 75.4):
        nk.box((0.42, 0.42, 4.3), (-45.6, y, zz - 0.2), "wood_dark", bevel=0.04)
        nk.collider_circle(-45.6, y, 0.3, z0=zz - 1, z1=zz + 4)
    nk.box((0.46, 7.6, 0.46), (-45.6, 72.0, zz + 4.1), "wood_dark", bevel=0.04)
    nk.box((0.3, 5.0, 0.1), (-45.6, 72.0, zz + 4.62), "gold")
    hp.lantern((-45.9, 70.0, zz + 4.1), 1.0, glow="window_violet", chain=0.5)
    hp.lantern((-45.9, 74.0, zz + 4.1), 1.0, glow="window_warm", chain=0.5)
    hp.plaque("Leave here. Do not make the leaving cruel.", -48.4, 68.5, zz, WEST, 1.3, 0.55, style="gold", post=1.1)
    nk.put("bench", -50.6, 65.0, NORTH)
    nk.put("lamp", -52.9, 66.6)
    nk.put("lamp", -47.2, 77.4)
    nk.put("fern", -52.6, 79.4, 0.0, 1.2)
    nk.light((-48.5, 72, zz + 3.4), "#b7c8ff", 0.8, 10)


# ================================================================ 10. THE EDGES AND THE LANTERN WOOD
TREES = (
    # the wood between Witch Walk and the manor wall
    (-74.0, -12.6, 7.5), (-70.2, -9.6, 6.5), (-73.6, -6.0, 8.0), (-69.6, -13.4, 6.0), (-74.4, -1.2, 7.0), (-70.0, -4.6, 6.5),
    (-72.2, -21.0, 5.5),
    # south and east of the big top
    (-59.2, -19.6, 6.5), (-55.0, -18.4, 7.5), (-49.5, -19.0, 8.0), (-44.0, -17.6, 7.0), (-39.5, -19.5, 8.0), (-37.4, -13.0, 7.0),
    (-36.7, -6.4, 6.5), (-42.5, -13.2, 6.5), (-59.6, -7.6, 6.0),
    # behind the Asking Arch, and the corner by the Court wall
    (-36.6, 14.4, 7.0), (-36.9, 18.8, 6.0), (-41.5, 36.6, 8.0), (-37.2, 35.0, 7.0), (-45.6, 39.2, 6.5), (-38.2, 38.4, 6.0),
    # the long midway
    (-74.4, 17.0, 7.0), (-74.6, 22.5, 8.0), (-74.4, 28.6, 7.0), (-75.4, 39.9, 6.0), (-68.4, 31.4, 6.0), (-57.1, 40.3, 6.0),
    # the graveyard and the forecourt
    (-78.3, 26.0, 6.5), (-91.0, 26.6, 7.5), (-97.6, 26.4, 6.5), (-97.8, 38.6, 8.0), (-92.8, 39.4, 6.5), (-84.2, 39.9, 6.0),
    (-85.6, -11.9, 6.5), (-98.4, -15.4, 6.0),
    # the Crooked Mile
    (-82.2, 44.1, 6.5), (-74.4, 43.9, 6.0), (-55.4, 44.0, 6.5), (-48.6, 44.3, 7.0), (-98.2, 44.4, 7.0), (-98.3, 58.6, 6.5),
    (-46.3, 57.6, 7.0),
    # Gallows Hill
    (-98.2, 66.6, 7.0), (-96.4, 94.6, 8.0), (-90.4, 96.8, 7.0), (-84.6, 93.8, 7.5), (-97.6, 100.6, 7.0), (-88.0, 101.4, 8.0),
    (-79.2, 100.8, 7.0), (-72.4, 100.4, 8.0), (-66.2, 101.4, 6.5), (-58.4, 101.6, 7.5), (-78.4, 96.8, 6.0), (-51.6, 100.4, 7.0), (-47.6, 98.6, 6.5),
    (-47.2, 65.8, 6.5), (-52.2, 78.2, 6.0), (-49.6, 82.6, 6.5),
)
THICKETS = (
    (-75.2, -9.0, 1.2), (-72.0, -3.0, 1.0), (-68.4, -11.6, 1.0), (-74.6, -15.0, 0.8), (-70.4, -21.2, 0.7), (-74.6, -21.2, 0.7),
    (-68.2, -7.0, 0.8), (-57.0, -20.6, 1.0), (-52.0, -20.4, 1.2), (-46.6, -20.6, 1.1), (-41.6, -20.2, 1.2), (-36.4, -19.6, 1.0),
    (-36.2, -10.0, 1.0), (-40.6, -11.6, 1.1), (-36.0, -16.4, 0.9), (-44.6, -14.4, 0.8), (-60.0, -10.6, 0.7), (-36.0, 12.6, 0.8),
    (-37.4, 16.6, 0.8), (-36.0, 20.0, 0.7), (-36.4, 37.0, 1.0), (-40.0, 38.4, 1.0), (-43.6, 37.0, 1.0), (-39.6, 34.6, 0.9),
    (-75.2, 15.2, 0.8), (-75.0, 19.8, 0.9), (-75.2, 25.2, 0.9), (-75.2, 31.4, 0.8), (-73.6, 40.3, 0.7), (-69.6, 40.4, 0.7), (-71.6, 40.5, 0.6),
    (-75.2, 39.9, 0.8), (-57.2, 38.6, 0.5), (-98.6, 29.4, 0.9), (-98.8, 35.4, 0.9), (-95.6, 39.6, 0.9), (-98.8, 24.8, 0.7),
    (-78.2, 40.2, 0.7), (-98.8, 46.6, 0.8), (-98.6, 55.8, 0.9), (-98.4, 61.6, 0.9), (-46.4, 60.6, 0.9), (-46.2, 54.6, 0.8),
    (-98.8, 69.4, 0.8), (-93.6, 93.2, 1.0), (-87.4, 94.0, 0.9), (-98.4, 97.4, 1.0), (-92.6, 101.4, 1.2), (-83.2, 100.6, 1.1),
    (-75.6, 102.2, 1.0), (-69.2, 102.4, 1.0), (-62.2, 102.6, 1.0), (-81.2, 96.2, 0.9), (-46.2, 64.8, 0.7), (-45.8, 79.4, 0.7),
    (-52.4, 82.4, 0.8), (-46.6, 82.6, 0.8), (-98.8, -19.6, 0.7), (-84.8, -11.0, 0.6), (-58.6, -17.8, 0.6),
)


def edges():
    nk.rim(7.0, STONE, STONE)
    fence = dict(h=5.6, mat=STONE, thick=0.45, cap=STONE)
    # the Promise and the Court own the walls on their borders; this is Hexwood's side of them
    nk.wall([(-34.95, -21.6), (-34.95, -0.6)], **fence)
    nk.wall([(-34.95, 8.6), (-34.95, 20.8)], **fence)
    nk.wall([(-34.95, 33.4), (-34.95, 39.3), (-44.95, 39.3), (-44.95, 41.2)], **fence)
    nk.wall([(-44.95, 42.0), (-44.95, 63.2)], **fence)
    nk.wall([(-44.95, 63.9), (-44.95, 68.5)], **fence)
    nk.wall([(-44.95, 75.5), (-44.95, 80.3)], **fence)
    nk.wall([(-44.95, 80.9), (-44.95, 103.6)], **fence)
    for k, (x, y, h) in enumerate(TREES):
        hp.black_tree(x, y, nk.terrain_height(x, y), h, seed=k, lanterns=2 + k % 3)
    for k, (x, y, r) in enumerate(THICKETS):
        hp.thicket(x, y, nk.terrain_height(x, y), r, seed=k, n=4 + k % 3)
    k = 0
    y = -20.0
    while y < 104:                                         # the black tree line beyond the park wall
        hp.dark_pine(-103.0 - 2.5 * (k % 2) - R.random(), y, height(-99, y) - 1.0, R.uniform(13, 19), k)
        y += R.uniform(3.6, 5.4)
        k += 1
    x = -101.0
    while x < -46:
        hp.dark_pine(x, 106.6 + 2.5 * (k % 2) + R.random(), L10 - 1.0, R.uniform(13, 19), k)
        x += R.uniform(3.6, 5.4)
        k += 1
    for cx, cy, zz, r in ((-71, -9, L3, 9), (-45, -17, L3, 9), (-78, 99, L10, 12)):
        nk.emitter("fireflies", (cx, cy, zz + 1.8), r=r)


# ================================================================ 11. LAMPS, SEATS AND GARLANDS OF THE MIDWAY
def dressing():
    z = L3
    for x, y in ((-39.4, 1.6), (-44.2, 8.6), (-51.6, 1.4), (-56.6, 8.4), (-55.6, -2.0), (-68.6, 10.4), (-69.4, -3.6),
                 (-66.4, 16.6), (-57.6, 16.4), (-66.4, 29.4), (-57.6, 28.6), (-66.3, 35.0), (-57.7, 35.0),
                 (-67.0, -9.6), (-61.0, -18.4), (-71.6, 1.2), (-71.6, 9.8)):
        nk.put("lamp", x, y)
    nk.put("bench", -57.5, 31.6, WEST)                     # the long midway
    nk.put("bench", -66.7, 33.0, EAST)
    nk.put("bench", -54.6, 11.6, hp.yaw_to((-54.6, 11.6), RING))
    nk.put("bench", -69.6, -2.0, hp.yaw_to((-69.6, -2.0), RING))
    nk.put("bench", -49.6, 1.4, NORTH)
    nk.put("bench", -38.6, 8.8, SOUTH)
    nk.put("bench", -60.9, -14.4, WEST)                    # by the Sweet Hexes wagon
    for x, y, name in ((-38.0, 1.2, "flower_urn"), (-43.0, 1.0, "barrel"), (-55.6, 1.0, "balloon_cluster"), (-45.4, 13.6, "barrel"),
                       (-58.0, 12.4, "flower_urn"), (-72.6, 29.6, "barrel"),
                       (-66.5, 37.6, "flower_urn"), (-57.9, 37.4, "flower_urn"),
                       (-56.0, 5.0, "rope_post"), (-67.4, 13.8, "balloon_cluster")):
        nk.put(name, x, y)
    for x, y in ((-67.4, -6.2), (-60.6, -6.2), (-67.4, -17.4), (-60.6, -17.4)):
        nk.put("fern", x, y, R.uniform(0, 6), 1.1)
    # garlands: across the gate throat, round Hex Cross, over the long midway
    poles = [(-39.2, 1.0), (-39.2, 9.0), (-46.0, 1.0), (-46.0, 9.0), (-53.0, 1.0), (-53.0, 9.0)]
    for x, y in poles:
        nk.cyl(0.06, 5.4, (x, y, z), "iron", seg=6)
        hp.bead((x, y, z + 5.5), 0.13, "gold")
        nk.collider_circle(x, y, 0.16, z0=z - 1, z1=z + 3)
    for a, b in ((0, 1), (2, 3), (4, 5), (0, 3), (2, 5), (1, 2), (3, 4)):
        nk.garland((*poles[a], z + 5.3), (*poles[b], z + 5.3), sag=0.8, spacing=0.55,
                   colors=("bulb", "neon_violet", "bulb", "neon_gold"))
    ring = [(RING[0] + 10.6 * math.cos(a), RING[1] + 10.6 * math.sin(a)) for a in (0.62, 2.05, 3.58, 4.32, 5.1, 5.9)]
    for x, y in ring:
        nk.cyl(0.07, 6.2, (x, y, z), "iron", seg=6)
        hp.bead((x, y, z + 6.3), 0.15, "gold")
        nk.collider_circle(x, y, 0.18, z0=z - 1, z1=z + 3)
        nk.garland((x, y, z + 6.1), (RING[0], RING[1], z + 8.4), sag=1.3, spacing=0.6, colors=("bulb", "neon_pink", "bulb", "neon_violet"))
    for k, y in enumerate((17.0, 23.0, 29.0, 34.6)):       # from the catwalk truss to poles on the east kerb
        nk.cyl(0.06, 5.6, (-57.3, y, z), "iron", seg=6)
        hp.bead((-57.3, y, z + 5.7), 0.13, "gold")
        nk.collider_circle(-57.3, y, 0.16, z0=z - 1, z1=z + 3)
        nk.garland((CAT_X + 1.2, y, L10 - 0.9), (-57.3, y, z + 5.5), sag=0.9, spacing=0.55,
                   colors=("bulb", "neon_gold", "bulb", "neon_pink") if k % 2 else ("bulb", "neon_violet"))
    for x in (-90.0, -80.0, -70.0, -54.0):                 # and low paper lanterns over the Mile
        a, b = (x, 43.0, L6 + 4.6), (x + 2.0, 52.6, L6 + 5.4)
        nk.tube([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L6 + 4.2), b], 0.012, "iron", sides=3)
        nk.cyl(0.06, 4.7, (x, 43.0, L6), "iron", seg=6)
        for k in range(1, 6):
            t = k / 6
            hp.paper_lantern((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, L6 + 5.0 - 0.8 * math.sin(PI * t) + 0.8 * t - 0.4),
                             0.2 + 0.04 * (k % 3), drop=0.15, k=k + int(x))


# ================================================================ 12. MARKS
def marks():
    nk.mark("MASCOT", "witch", (-67.6, -2.6, L3), hp.yaw_to((-67.6, -2.6), RING), zone="hexwood")
    nk.lane("lane_hexwood_1", [(-38, 6.4), (-53, 6.4), (-57.4, 10.6), (-60, 13), (-60, 34.5), (-60, 42.6), (-56.0, 47), (-56.0, 55),
                               (-56.0, 64.6), (-58.6, 68), (-58.4, 80), (-60, 91), (-62.4, 80), (-61.6, 68), (-57.2, 64.6), (-57.2, 55),
                               (-58.2, 47), (-63.2, 42.6), (-63.2, 34.5), (-63.2, 13.6), (-67.6, 8.6), (-68.6, 3.6), (-65.4, -1.6),
                               (-60, -2.6), (-55.6, 1.0), (-53, 2.8), (-38, 2.8)], step=1.0, start_z=L3)
    nk.lane("lane_hexwood_2", [(-70.5, 4.0), (-77.6, 4.0), (-81.6, 4.4), (-81.8, 18), (-82.4, 25), (-82, 30), (-85, 35.5), (-87.4, 39.8),
                               (-87.4, 42.6), (-84, 46.8), (-70, 46.8), (-64.4, 44.6), (-61.6, 42.6), (-61.6, 34.8), (-61.6, 14),
                               (-64.6, 10.4), (-68.4, 7.0)], step=1.0, start_z=L3)
    nk.lane("lane_hexwood_3", [(-63.2, -21), (-63.2, -6), (-61.0, -3.4), (-64.8, -3.6), (-64.8, -17.0), (-70, -17.6), (-76, -17.8),
                               (-80.4, -19.2), (-86, -20.3), (-80.4, -20.6), (-76, -18.4), (-70, -18.6), (-64.8, -18.8), (-64.8, -21)],
            step=1.0, start_z=L3)
    nk.lane("lane_hexwood_4", [(-94.7, 47), (-94.7, 55), (-94.7, 64.8), (-90, 68.6), (-84, 66.4), (-70, 66.0), (-62, 66.2), (-62, 67.6),
                               (-70, 67.4), (-86, 67.6), (-93.6, 65.4), (-93.6, 55), (-93.6, 47), (-90, 45.4), (-91, 43.6)],
            step=1.0, start_z=L6)
    nk.lane("lane_hexwood_5", [(-46.5, 73), (-53, 73), (-56.5, 73), (-59, 76.5), (-56.5, 71), (-53, 71), (-46.5, 71)], step=1.0,
            start_z=L9)


ground_details()
terraces()
B = buildings()
set_pieces()
catwalk()
midway()
manor_rise()
mile(B)
hill()
edges()
dressing()
marks()
nk.reground()
nk.audit("hexwood")
nk.export("hexwood", preview=[
    ((-36, 4, 5), (-62, 5, 6)),             # in from the Promise, under the Asking Arch
    ((-62, 14, 4.6), (-62, 42, 9)),         # the long midway under the catwalk
    ((-70, 5.5, 4.6), (-87, 6, 9)),         # the Manor of Maybe from Hex Cross
    ((-90, 47, 7.6), (-55, 48, 8)),         # the Crooked Mile
    ((-58, 68, 11.6), (-74, 82, 24)),       # the Violet Wheel from its court
    ((-66.5, 60, 11.7), (-62, 10, 4)),      # the catwalk, looking down the midway
    ((-70, 40, 80), (-70, 40.1, 0)),        # plan
])
