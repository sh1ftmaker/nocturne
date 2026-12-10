"""THE VELVET REVUE (zone "revue"): a cabaret quarter on three levels.

  +3   Marquee Row from the hub gate, under the marquee to the terrace at the back of the dress circle; the
       galleries either side of the house; the Witch Walk apron; the wing gallery; The Second Bow (nook).
  +1   the sunk theatre court (the house faces EAST, on the gate's axis), the Curtain Walk behind the stage,
       the Stage Door Yard, Peel Alley along the south flank.
  +4.6 The Crown Rail: the balcony over Wig & Crown (nook).          0  the Peel Garden, below the alley.

What is kept of the old land (legacy/build_revue.py) is transplanted FIRST, before the terrain, so that
what is cut away never touches the new ground. After that the order of work is the one in build_hub.py.

Run: Blender -b --factory-startup --python-exit-code 1 -P build_revue.py [-- --no-preview]
"""
import math
import os
import random
import sys
from collections import Counter
from contextlib import contextmanager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402,F401
from mathutils import Matrix, Vector  # noqa: E402

PI, TAU = math.pi, math.tau
R = random.Random(11)
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0   # yaw of something FACING that way

HI, LO, GD = 3.0, 1.0, 0.0     # the Row and the circle | the court and the alley | the garden
RAIL = 4.6                     # The Crown Rail
SX, SY = -79.0, -40.0          # the performer's spot: the middle of the stage
MX = -49.5                     # the marquee stands across the west end of the Row
ARCH_X = -29.0                 # the arrival arch, just inside the hub gate
ROW_N, ROW_S = -34.5, -45.5    # the two front lines of Marquee Row
TOW_X0, TOW_X1, TOW_T = -29.3, -26.45, HI + 11.0   # the two follow-spot towers that close the Row at the hub wall
TOW_CX, TOW_W = (TOW_X0 + TOW_X1) / 2, TOW_X1 - TOW_X0
DOCK = (-30.4, -26.5, -79.0, -53.6, 12.0)         # the scene dock on the east edge: x0, x1, y0, y1, top
BRICK, DARK = "brick", "stone_gothic"

nk.begin("revue")
nk.mat_def("revue_silk", "#e9a3c2", 0.75, 0.0, "#e9a3c2", 0.06)
nk.mat_def("revue_chalk", "#f2ede4", 0.95, 0.0, "#f2ede4", 0.25)
nk.mat_def("revue_copper", "#c06a3a", 0.3, 0.9)
nk.mat_def("revue_plum", "#7a2c8f", 0.4, 0.0, "#a23cc4", 1.6)
nk.mat_def("revue_green", "#2f6b4a", 0.9)


# ================================================================ 0. WHAT IS KEPT OF THE OLD LAND
cap = nk.capture("legacy/build_revue.py")
import build_court as bc  # noqa: E402  (the legacy helper module: curtains, swags, crowns, stalls)

T0 = bc.frame((-114, -110, 0), 3 * PI / 4)      # the old theatre's local frame
TURN = -PI / 4                                  # ...turned so that the stage faces east
ALLK = ("COLLIDER", "PROP", "BUILDING", "SIGN", "OCCLUDER", "LIGHT", "EMITTER", "BILLBOARD")
FLOOR = (-0.05, 0.06)                           # the old paving, which the new ground replaces


def OW(lx, ly):
    p = T0 @ Vector((lx, ly, 0))
    return p.x, p.y


def take(lx, ly, r, new, **kw):
    """Move what stood within r of the old theatre-local point (lx, ly) so that the point lands on `new`."""
    ox, oy = OW(lx, ly)
    return cap.take((ox, oy, r), (new[0] - ox, new[1] - oy, new[2]), yaw=TURN, flat=FLOOR, **kw)


def keep_only(keep, bound):
    """Clear everything transplanted inside `bound` that is outside `keep` (both x0, x1, y0, y1)."""
    kx0, kx1, ky0, ky1 = keep
    bx0, bx1, by0, by1 = bound
    for b in ((bx0, bx1, ky1, by1), (bx0, bx1, by0, ky0), (bx0, kx0, ky0, ky1), (kx1, bx1, ky0, ky1)):
        nk.carve(*b, kinds=ALLK)


@contextmanager
def lifted(dz):
    """Legacy helpers build on z = 0: whatever is made inside this block is raised by dz afterwards."""
    n0 = {k: len(b["v"]) for k, b in nk._buckets.items()}
    m0 = len(nk._manifest)
    yield
    for k, b in nk._buckets.items():
        for v in b["v"][n0.get(k, 0):]:
            v.z += dz
    for m in nk._manifest[m0:]:
        m["pos"][1] = round(m["pos"][1] + dz, 3)
        if m["kind"] == "COLLIDER":
            m["props"].setdefault("y0", round(dz - 1.0, 2))
            m["props"].setdefault("y1", round(dz + 6.0, 2))


def legacy():
    # the two searchlights, now on top of the follow-spot towers either side of the gate
    take(-16.0, 14.4, 1.5, (TOW_CX, ROW_S - TOW_W / 2, TOW_T), kinds=("DYN",))
    take(16.0, 14.4, 1.5, (TOW_CX, ROW_N + TOW_W / 2, TOW_T), kinds=("DYN",))
    # the arrival arch, just inside the hub gate
    take(0, -90.0, 5.7, (ARCH_X, SY, HI), kinds=("SIGN", "COLLIDER"))
    keep_only((ARCH_X - 0.9, ARCH_X + 0.9, SY - 5.5, SY + 5.5), (ARCH_X - 7, ARCH_X + 7, SY - 7, SY + 7))
    # the marquee, across the west end of the Row: the stage is framed beneath it
    take(0, -54.0, 11.2, (MX, SY, HI), kinds=("SIGN", "BILLBOARD", "COLLIDER"))
    keep_only((MX - 1.75, MX + 1.75, SY - 10.7, SY + 10.7), (MX - 13, MX + 13, SY - 13, SY + 13))
    # the theatre: stage house, seats, royal box, rigs and the Curtain Walk, as one piece
    take(0, 0, 27.6, (SX, SY, LO), skip_kinds=("PATH", "BUILDING", "MASCOT", "STALL", "SHOP", "STAMP"))
    B = (SX - 30, MX - 1.8, SY - 30, SY + 30)
    for b in ((B[0], B[1], -27.0, B[3]),                       # north of the house
              (B[0], -91.35, B[2], B[3]),                      # behind the curtain wall
              (-54.4, B[1], B[2], B[3]),                       # east of the back row
              (B[0], -72.95, B[2], -53.0), (-68.25, B[1], B[2], -53.0), (-73.0, -68.2, B[2], -55.75)):
        nk.carve(*b, kinds=ALLK)                               # ...and south, around the royal box
    for sy in (-25.8, -54.2):                                  # the two corner turrets
        nk.carve(-80.5, -75.9, sy - 2.3, sy + 2.3, kinds=ALLK)
    for y0, y1 in ((-28.2, -27.0), (-53.0, -51.9)):            # side balustrades: inside the gallery walls now
        nk.carve(-73.5, -54.4, y0, y1, z0=LO - 0.1, z1=LO + 1.35, kinds=ALLK)
    nk.carve(-56.0, -54.4, -50.6, -29.4, z0=LO - 0.1, z1=LO + 1.4, kinds=ALLK)   # the rope line
    nk.carve(-91.3, -85.3, -28.05, -27.0, kinds=ALLK)          # north arch of the Curtain Walk (rebuilt above)
    nk.carve(-88.4, -85.5, -33.2, -28.1, z0=LO - 0.1, z1=LO + 3.4, kinds=ALLK)   # dressing table under the stair


legacy()


# ================================================================ 1. GROUND
def height(x, y):
    """Called on the 1 m grid: a change of level always takes exactly one cell, and a wall stands on it."""
    if y >= -27:
        return HI                                   # the north band: galleries, the Witch Walk apron, the wing
    if y <= -68:
        return GD                                   # the Peel Garden and the backs of the alley houses
    if x <= -92:
        return HI if y >= -34 else LO               # The Second Bow | under the two hotels
    if x >= -54:
        if y >= -53:
            return LO if (-41 <= x <= -38 and y <= -47) else HI     # the Row and its courts | Wig Alley
        if y >= -58 and x <= -48:
            return HI                               # south end of the terrace
        return LO
    if x >= -72 and -58 <= y <= -53:
        return HI                                   # the south gallery
    return LO                                       # the court, the Curtain Walk, the yard, Peel Alley


def material(x, y):
    if y < -68:
        return "grass"
    if x < -91.5:
        return "wood" if y > -34 else "cobble"
    if y > -27:
        return "plaza_stone"
    if x > -54:
        if y > -53:
            if x < -48:
                return "plaza_stone"
            return "cobble"
        return "plaza_stone" if (x < -48 and y > -58) else "cobble"
    if -72 < x and -58 < y < -53:
        return "plaza_stone"
    if y < -52 or x < -91:
        return "cobble"
    if x < -85.4:
        return "wood_dark"
    return "marble_dark"


nk.terrain(height, material)


def flat(x0, x1, y0, y1, z, mat):
    nk.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [[0, 1, 2, 3]], mat)


def ground_details():
    # the red carpet: gate, Row, under the marquee, down the aisle to the footlights
    flat(-54.0, -27.0, -42.2, -37.8, HI + 0.04, "velvet_red")
    for y in (-42.3, -37.7):
        flat(-54.0, -27.0, y - 0.07, y + 0.07, HI + 0.05, "gold")
    flat(-73.0, -57.6, -41.15, -38.85, LO + 0.04, "velvet_red")
    for y in (-41.22, -38.78):
        flat(-73.0, -57.6, y - 0.06, y + 0.06, LO + 0.05, "gold")
    # kerbs along the Row, a gold seam round the court
    for y in (ROW_N - 1.6, ROW_S + 1.6):
        flat(-48.0, TOW_X0, y - 0.15, y + 0.15, HI + 0.045, "marble_dark")
    for y in (-51.6, -28.4):
        flat(-73.0, -59.4, y - 0.05, y + 0.05, LO + 0.045, "gold")
    # stars set into the Row and the terrace, as in the old foyer
    for x, y, r in ((-41.8, SY, 1.3), (-51.2, SY, 1.1), (-32.6, SY, 0.9)):
        bc.star(0, 0, r, "gold", bc.frame((x, y, HI + 0.058)) @ Matrix.Rotation(PI / 2, 4, "X"), th=0.005, points=5)
    # paths in the garden
    nk.road_on([(-52.4, -72.3), (-39.6, -72.3)], 2.2, "plaza_stone", lift=0.04)
    for x in (-50.0, -42.5):
        nk.road_on([(x, -69.4), (x, -72.3)], 2.8, "plaza_stone", lift=0.045)


# ================================================================ 2. WALLS, STAIRS, DECKS
def swags(a, b, z, n, mat="velvet_red"):
    """Cloth swags hung on a wall face from a to b (2D); they belly out to the right of a->b."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    L = (b - a).length
    M = bc.frame(a, math.atan2(b.y - a.y, b.x - a.x))
    for k in range(n):
        bc.swag(L * k / n + 0.08, L * (k + 1) / n - 0.08, 0.0, z, 0.42, mat, M=M, depth=0.16, band=0.22)
    for k in range(n + 1):
        bc.ico(M @ Vector((L * k / n, -0.12, z + 0.02)), 0.13, "gold")


def parapet(points, cap="gold", mat="plaster", h=0.95, thick=1.0):
    """A gallery front: retaining wall from the court floor up to a solid balcony front."""
    nk.wall(points, (HI - LO) + h, mat, thick, cap=cap, z=LO, step=6)


def lantern(pos, s=1.0, glass="bulb"):
    x, y, z = pos
    nk.cyl(0.22 * s, 0.1 * s, (x, y, z), "gold", seg=8)
    nk.cyl(0.17 * s, 0.42 * s, (x, y, z + 0.1 * s), glass, seg=6, r2=0.24 * s, caps=False)
    nk.cyl(0.34 * s, 0.3 * s, (x, y, z + 0.52 * s), "gold", seg=8, r2=0.04)
    nk.sphere(0.07 * s, (x, y, z + 0.88 * s), "gold", seg=6, rings=4)


def sconce(x, y, z, yaw):
    """A powder-shaded wall lamp."""
    f = Vector((math.sin(yaw), -math.cos(yaw), 0))
    p = Vector((x, y, z)) + f * 0.24
    nk.tube([(x, y, z - 0.25), tuple(p - Vector((0, 0, 0.12))), tuple(p)], 0.025, "gold", sides=4)
    nk.cyl(0.2, 0.3, p, "revue_silk", seg=8, r2=0.11, caps=False)
    bc.ico(p + Vector((0, 0, 0.1)), 0.08, "bulb")


def pier(x, y, z, h, w=0.9, mat=BRICK, top="gold", lamp=True, collide=True):
    nk.box((w, w, h + 0.4), (x, y, z - 0.4), mat, bevel=0.05)
    nk.box((w + 0.16, w + 0.16, 0.14), (x, y, z + h), top, bevel=0.03)
    if lamp:
        lantern((x, y, z + h + 0.14), 1.0)
    if collide:
        nk.collider_circle(x, y, w * 0.62, z0=z - 1.5, z1=z + h)


def plaque(text, x, y, z, yaw, w=2.2, h=0.5, style="gold", sub="", back="marble_dark"):
    """A sign on a backing board. (x, y, z) = centre of the lettering; it faces `yaw`."""
    f = Vector((math.sin(yaw), -math.cos(yaw), 0))
    if back:
        nk.box((w + 0.18, 0.06, h + 0.16), (x - f.x * 0.045, y - f.y * 0.045, z - h / 2 - 0.08), back, yaw=yaw)
    nk.sign(text, (x, y, z), yaw, w, h, style=style, sub=sub)


def court_walls():
    # the three gallery fronts round the court: cream balcony fronts, gold caps, red swags
    parapet([(-91.5, -27.5), (-88.7, -27.5)])
    parapet([(-85.45, -27.5), (-54.0, -27.5)])
    parapet([(-54.5, -30.5), (-54.5, -38.35)])
    parapet([(-54.5, -41.65), (-54.5, -49.5)])
    parapet([(-54.0, -52.5), (-68.35, -52.5)])
    swags((-76.0, -28.02), (-59.2, -28.02), HI + 0.55, 6)
    swags((-59.2, -51.98), (-68.3, -51.98), HI + 0.55, 3)
    swags((-55.02, -30.6), (-55.02, -38.3), HI + 0.55, 3)
    swags((-55.02, -41.7), (-55.02, -49.4), HI + 0.55, 3)
    for x in (-61.0, -66.5, -72.0):
        sconce(x, -28.02, LO + 1.7, SOUTH)
    for x in (-61.0, -66.5):
        sconce(x, -51.98, LO + 1.7, NORTH)
    # royal box: a dark plinth under its front, a brick return at its west end
    nk.box((4.5, 0.7, 1.05), (-70.6, -52.15, LO - 0.05), "marble_dark", bevel=0.05)
    nk.collider_box(-70.6, -52.3, 4.6, 0.9, z0=LO - 1, z1=HI + 1.5)
    nk.box((0.7, 3.3, 3.3), (-72.75, -54.1, LO - 0.4), BRICK)
    # The Second Bow: its edge over the Curtain Walk, and its south wall under the hotel
    nk.wall([(-91.5, -28.0), (-91.5, -34.5)], (HI - LO) + 1.1, BRICK, 1.0, cap="marble_dark", z=LO)
    nk.wall([(-91.0, -34.5), (-99.6, -34.5)], (HI - LO) + 4.6, BRICK, 1.0, cap="marble_dark", z=LO)
    # the south flank: one tall brick wall between the house and Peel Alley
    nk.wall([(-77.0, -58.5), (-47.5, -58.5)], 7.6, BRICK, 1.0, cap="marble_dark", z=LO, step=5)
    for x in range(-76, -47, 4):
        nk.box((0.6, 0.3, 7.6), (x, -59.1, LO - 0.3), BRICK)
        nk.box((0.8, 0.4, 0.3), (x, -59.1, LO + 7.3), "marble_dark")
    nk.box((29.5, 0.14, 0.2), (-62.25, -59.06, LO + 5.2), "marble_dark")
    # the arcade's west end under the terrace
    nk.wall([(-47.5, -58.0), (-47.5, -54.0)], HI - LO, BRICK, 1.0, z=LO, collide=False)   # (its top is the stair's foot)
    nk.collider_box(-47.5, -56.0, 1.0, 5.0, z0=LO - 1, z1=HI - 0.2)
    nk.rail([(-47.8, -55.3, HI), (-47.8, -54.5, HI)], 1.0, "iron", "revue_silk", spacing=0.8)
    # the garden: retaining wall under the alley, its east wall, and the alley's south wall beyond it
    for a, b in ((-56.0, -51.65), (-48.35, -44.15), (-40.85, -37.6)):
        nk.wall([(a, -67.5), (b, -67.5)], LO - GD, BRICK, 1.0, cap="marble_dark", z=GD)
        nk.rail([(a, -67.3, LO), (b, -67.3, LO)], 1.0, "iron", "revue_silk", spacing=1.1)
    nk.wall([(-37.8, -67.2), (-37.8, -78.4)], 4.6, BRICK, 0.6, cap="marble_dark", z=GD)
    nk.wall([(-37.5, -67.6), (DOCK[0] + 0.2, -67.6)], 5.2, BRICK, 0.6, cap="marble_dark")
    nk.wall([(-56.0, -76.6), (-56.0, -78.2)], 5.0, BRICK, 0.6, z=GD)
    nk.wall([(-91.1, -66.4), (-89.6, -67.25)], 6.0, BRICK, 0.7, z=LO)


def stairs():
    # the three flights from the terrace into the court
    nk.stairs((-57.6, SY, LO), (-54.0, SY, HI), 3.0, "velvet_red", rise=0.2, side="marble", cheek="marble")
    for y in (-29.2, -50.8):
        nk.stairs((-59.0, y, LO), (-54.0, y, HI), 2.3, "plaza_stone", rise=0.2, side="marble", cheek="marble")
    # the wing gallery down into the Curtain Walk
    nk.stairs((-87.05, -32.0, LO), (-87.05, -27.0, HI), 2.9, "wood", rise=0.2, side="wood_dark", cheek=BRICK)
    # the Stage Door Yard up into the circle, behind the royal box
    nk.stairs((-77.0, -56.8, LO), (-72.0, -56.8, HI), 2.3, "plaza_stone", rise=0.2, side=BRICK, cheek=BRICK)
    # Wig Alley: from the Row down between two houses to the arcade
    nk.stairs((-39.45, -51.0, LO), (-39.45, -46.0, HI), 2.9, "plaza_stone", rise=0.2, side=DARK)
    # the garden steps
    for x in (-50.0, -42.5):
        nk.stairs((x, -69.5, GD), (x, -67.0, LO), 3.0, "plaza_stone", rise=0.2, side=BRICK, cheek=BRICK, cheek_h=0.5)


def crown_rail():
    """The balcony over Wig & Crown: an iron stair off the back of the circle, a deck on a brick arcade."""
    x0, x1, y0, y1 = -44.8, -30.5, -60.2, -54.5
    nk.deck([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], RAIL, "wood", thick=0.3, side="iron")
    nk.stairs((-48.0, -56.5, HI), (x0, -56.5, RAIL), 2.2, "iron", rise=0.2, solid=False)
    silk = dict(post="iron", top="revue_silk", spacing=0.9)
    nk.rail([(x0, y0, RAIL), (x1, y0, RAIL), (x1, y1, RAIL), (-33.4, y1, RAIL)], 1.05, **silk)   # street side, east, north-east
    nk.rail([(-37.9, y1, RAIL), (-40.95, y1, RAIL)], 1.05, **silk)                              # over Wig Alley
    nk.rail([(x0, y0, RAIL), (x0, -57.65, RAIL)], 1.05, **silk)
    nk.rail([(x0, -55.35, RAIL), (x0, y1, RAIL)], 1.05, **silk)
    for y in (-57.62, -55.38):                                                                   # the stair's own rails
        nk.rail([(-48.0, y, HI), (x0, y, RAIL)], 1.0, "iron", "revue_silk", spacing=0.8, thick=0.1)
    # worn pink silk wound round the top rail on the street side: slack loops between the posts
    for k in range(15):
        a, b = x0 + (x1 - x0) * k / 15, x0 + (x1 - x0) * (k + 1) / 15
        nk.tube(bc.catenary((a, y0 - 0.03, RAIL + 1.05), (b, y0 - 0.03, RAIL + 1.05), 0.14, 6), 0.045, "velvet_pink", sides=5)
    # the arcade that carries it: brick piers and arches along the alley
    xs = [-47.4, -44.2, -41.0, -37.8, -34.2, -30.8]
    for x in xs:
        nk.box((0.7, 0.7, RAIL - 0.3 - LO + 0.4), (x, y0 + 0.3, LO - 0.4), BRICK, bevel=0.04)
        nk.box((0.86, 0.86, 0.16), (x, y0 + 0.3, LO + 1.5), "marble_dark")
        nk.collider_circle(x, y0 + 0.3, 0.5, z0=LO - 1, z1=RAIL - 0.2)
    for a, b in zip(xs, xs[1:]):
        w = b - a - 0.7
        nk.arch(w, RAIL - 0.64 - LO - w / 2, 0.3, 0.6, ((a + b) / 2, y0 + 0.3, LO), BRICK, seg=12, pillars=False)
    nk.box((x1 - x0 + 3.2, 0.5, 0.34), ((x0 + x1) / 2 - 1.5, y0 + 0.3, RAIL - 0.64), "marble_dark")
    for x in (-42.6, -32.5):
        lantern((x, y0 + 0.3, RAIL - 1.75), 0.9)
    for k in range(8):                                                                           # joists
        nk.box((0.18, y1 - y0, 0.22), (x0 + 0.9 + k * 1.8, (y0 + y1) / 2, RAIL - 0.52), "wood_dark")


# ================================================================ 3. BUILDINGS
def run(names, x0, front_y, yaw, z):
    """Houses side by side along x from x0 eastward, fronts flush on y = front_y. A number is a gap."""
    x, out = x0, {}
    for n in names:
        if not isinstance(n, str):
            x += n
            continue
        w, d, _ = nk.lt_size(n)
        cy = front_y + (d / 2 if yaw == SOUTH else -d / 2)
        out[n] = (x + w / 2, cy, nk.lt(n, x + w / 2, cy, yaw, z=z, plinth=DARK))
        x += w
    return out, x


def buildings():
    north, x = run(["townhouse_cream", "shop_perfume"], -48.0, ROW_N, SOUTH, HI)
    w, d, _h = nk.lt_size("townhouse_blue", 1.04)            # ...and on to the tower at the hub wall
    nk.lt("townhouse_blue", x + w / 2, ROW_N + d / 2, SOUTH, 1.04, z=HI, plinth=DARK)
    _o, x = run(["shop_tailor_harlequin", 3.06, "townhouse_rose"], -48.0, ROW_S, NORTH, HI)
    w, d, _h = nk.lt_size("townhouse_mint", 0.92)
    nk.lt("townhouse_mint", x + w / 2, ROW_S - d / 2, NORTH, 0.92, z=HI, plinth=DARK)
    # Peel Alley: a terrace of narrow houses along the south side, one floor below the Row
    # (the scene store in the middle of it is the one warehouse; light models, since the whole row is in view)
    run(["townhouse_blue", "warehouse_wharf", "townhouse_cream", "townhouse_rose", "townhouse_blue"], -89.62, -67.0, NORTH, LO)
    # the garden's own three, lower again and a little larger, to fill the garden's south side exactly
    x, k = -56.0, 1.08
    for n in ("townhouse_blue", "townhouse_mint", "townhouse_cream"):
        w, d, _h = nk.lt_size(n, k)
        nk.lt(n, x + w / 2, -78.0 - d / 2, NORTH, k, z=GD, plinth=DARK)
        x += w
    # two hotels close the west: the Rosemere behind the stage, the inn on the yard
    _w, d, _h = nk.lt_size("hotel_splendide", 0.9)
    nk.lt("hotel_splendide", -91.0 - d / 2, -45.0, EAST, 0.9, z=LO, plinth=DARK)
    _w, d, _h = nk.lt_size("hotel_inn", 0.9)
    nk.lt("hotel_inn", -91.0 - d / 2, -60.5, EAST, 0.9, z=LO, plinth=DARK)
    return north


# ================================================================ 4. SET PIECES
def marquee_crown():
    """THE landmark: a crown of jewel-cut bulbs on the theatre roof, tall enough to clear the dress circle."""
    g = nk.sky()
    cx, cy, z0, r = -81.2, SY, 19.2, 3.7

    def p(ang, rr, z):
        return (cx + rr * math.cos(ang), cy + rr * math.sin(ang), z)
    for k in range(8):                                   # an iron drum lifts it clear of the roof
        a, b = (k + 0.5) / 8 * TAU, (k + 1.5) / 8 * TAU
        nk.tube([p(a, 2.5, 14.3), p(a, r, z0)], 0.09, "iron", sides=5, group=g)
        nk.tube([p(a, 2.5, 14.3), p(b, r, z0)], 0.05, "iron", sides=4, group=g)
        nk.tube([p(a, r, z0), p(b, 2.5, 14.3)], 0.05, "iron", sides=4, group=g)
    nk.cyl(r, 1.1, (cx, cy, z0), "velvet_pink", seg=32, caps=False, group=g)
    nk.cyl(r - 0.02, 1.1, (cx, cy, z0), "velvet_red", seg=32, caps=True, group=g)
    for z, rr in ((z0, 0.17), (z0 + 1.1, 0.13)):
        nk.torus(r + 0.03, rr, (cx, cy, z), "gold", seg=32, sides=6, group=g)
    bc.lights_on([p(i / 48 * TAU, r + 0.2, z0 + 0.55) for i in range(49)], 0.42, 0.13, "bulb", g)
    for k in range(16):
        bc.octa(p((k + 0.5) / 16 * TAU, r + 0.1, z0 + 0.55), 0.3, ("neon_pink", "neon_gold", "neon_violet")[k % 3], g, sz=1.3)
    top = Vector((cx, cy, z0 + 8.0))
    for k in range(8):
        a = k / 8 * TAU
        tall = k % 2 == 0
        tip = Vector(p(a, r + 0.7, z0 + 1.1 + (5.6 if tall else 3.5)))
        for da in (-TAU / 16, TAU / 16):
            foot = Vector(p(a + da, r, z0 + 1.1))
            nk.tube([foot, tip], 0.1, "gold", sides=5, group=g)
            bc.lights_on([foot.lerp(tip, 0.06), foot.lerp(tip, 0.94)], 0.48, 0.12, "bulb", g)
        bc.octa(tip + Vector((0, 0, 0.35)), 0.5 if tall else 0.36, "neon_pink" if tall else "neon_gold", g, sz=1.5)
        if tall:                                         # four arches meet under the orb
            pts = []
            for i in range(9):
                t = i / 8
                q = tip.lerp(top, t)
                q.z += 1.5 * math.sin(PI * t) * (1 - 0.4 * t)
                pts.append(q)
            nk.tube(pts, 0.08, "gold", sides=5, group=g)
            bc.lights_on(pts, 0.5, 0.11, "bulb", g)
    bc.ico(top + Vector((0, 0, 0.5)), 0.85, "neon_pink", g)
    nk.torus(0.9, 0.08, top + Vector((0, 0, 0.5)), "gold", seg=16, sides=5, group=g)
    bc.star(0, 0, 0.75, "neon_gold", bc.frame(top + Vector((0, 0, 2.1)), EAST), group=g)
    nk.light((cx + 4, cy, z0 + 3.0), "#ff8ad0", 1.8, 30)


def curtain_walk_arch():
    """The north door of the Curtain Walk, rebuilt at the head of its stair on the wing gallery."""
    cx, y = -87.05, -26.6
    M = bc.frame((cx, y, HI), SOUTH)
    for s in (-1, 1):
        nk.cyl(0.14, 3.3, (cx + s * 1.7, y, HI), "gold", seg=8)
        bc.ico((cx + s * 1.7, y, HI + 3.45), 0.2, "window_warm")
        nk.collider_circle(cx + s * 1.7, y, 0.22, z0=HI - 1, z1=HI + 3.4)
    bc.arch_band(1.7, 3.2, 0.75, 0.2, 0.2, "gold", M, seg=14)
    nk.box((2.9, 0.14, 0.66), (cx, y, HI + 3.98), "velvet_red")
    nk.sign("Curtain Walk", (cx, y + 0.1, HI + 4.31), NORTH, 2.8, 0.58, style="marquee",
            sub="the rope is velvet. backstage beckons.")
    bc.lights_on([M @ Vector((1.68 * math.cos(PI * i / 20), 0.14, 3.2 + 0.73 * math.sin(PI * i / 20))) for i in range(21)], 0.34)
    for a, b in ((-1.65, -0.5), (0.5, 1.65)):
        bc.swag(a, b, 0.0, 3.3, 0.5, "velvet_red", M=M, depth=0.12)


def witch_walk():
    """The mouth of the Witch Walk: two brick piers and a plum bead curtain, drawn back in the middle."""
    y, z = -23.4, HI
    for x in (-67.6, -60.4):
        pier(x, y, z, 5.4, 1.0)
    nk.tube([(-67.6, y, z + 4.3), (-60.4, y, z + 4.3)], 0.06, "gold", sides=6)
    rr = random.Random(3)
    n = 30
    for k in range(n + 1):
        x = -67.1 + 6.2 * k / n
        edge = 1.0 - min(k, n - k) / (n / 2)                 # 1 at the piers, 0 in the middle
        low = z + 3.55 - 2.6 * edge ** 2.2 + rr.uniform(-0.06, 0.06)
        zz = z + 4.25
        nk.tube([(x, y, zz), (x, y, low)], 0.008, "revue_plum", sides=3)
        while zz > low:
            bc.octa((x, y, zz), 0.055, "revue_plum" if rr.random() < 0.8 else "neon_violet", sz=1.4)
            zz -= 0.24
    plaque("Witch Walk: she is still in there.", -64.0, y - 0.1, z + 4.85, SOUTH, 4.2, 0.6, style="gothic")
    nk.light((-64.0, -24.6, z + 3.2), "#a23cc4", 1.1, 11)


def flank_dressing():
    """The wing side of Peel Alley and the Stage Door Yard."""
    # a ladder of bare bulbs on the flank wall (16)
    x, y = -66.0, -59.16
    for dx in (-0.32, 0.32):
        nk.tube([(x + dx, y, LO + 0.3), (x + dx, y, LO + 5.0)], 0.035, "iron", sides=4)
    for k in range(10):
        z = LO + 0.6 + k * 0.46
        nk.tube([(x - 0.32, y, z), (x + 0.32, y, z)], 0.025, "iron", sides=4)
        for dx in (-0.2, 0.0, 0.2):
            bc.ico((x + dx, y - 0.05, z + 0.09), 0.07, "bulb")
    plaque("Bulbs are hot. So is the rail.", x, -59.08, LO + 5.7, SOUTH, 2.3, 0.4)
    nk.light((x, y - 1.2, LO + 2.6), "#ffc477", 1.0, 9)
    # chalk feet on the brick (15): three human pairs and one pair absurdly hers
    for cx, s in ((-62.0, 1.0), (-61.4, 1.0), (-60.8, 1.0), (-59.5, 2.3)):
        for dx in (-0.11 * s, 0.11 * s):
            pts = [(cx + dx + 0.07 * s * math.cos(i / 10 * TAU), -59.02, LO + 0.5 + 0.2 * s + 0.16 * s * math.sin(i / 10 * TAU))
                   for i in range(10)]
            nk.tube(pts, 0.012, "revue_chalk", sides=3, closed=True)
    plaque("Chalk a star. Not a name.", -61.0, -59.04, LO + 2.4, SOUTH, 2.0, 0.38, style="chalk", back=None)
    # the gilt mirror leaning in the alley (8)
    M = bc.frame((-53.2, -59.2, LO), SOUTH)
    oval = [(0.62 * math.cos(k / 18 * TAU), 1.25 + 1.0 * math.sin(k / 18 * TAU)) for k in range(18)]

    def lean(a, b):
        return M @ Vector((a, -0.05 - 0.16 * (2.3 - b), b))
    nk.add([lean(a, b) for a, b in oval], [list(range(18))], "chrome")
    nk.tube([lean(a * 1.04, 1.25 + (b - 1.25) * 1.04) for a, b in oval], 0.07, "gold", sides=5, closed=True)
    plaque("This mirror crops primas. Kneel.", -53.2, -59.04, LO + 2.95, SOUTH, 2.2, 0.38)
    nk.collider_box(-53.2, -59.35, 1.4, 0.5, z0=LO - 1, z1=LO + 2.4)
    plaque("One more bow, then home.", -70.0, -59.04, LO + 3.1, SOUTH, 2.6, 0.45)
    plaque("Quiet in the wing. Fibs carry.", -74.6, -59.04, LO + 2.4, SOUTH, 2.2, 0.38, style="chalk", back=None)
    # the stage door: black, warm, chalk at guest eye-line and MARCI higher (6)
    dx, dy = -78.4, -50.98
    nk.box((1.3, 0.12, 2.3), (dx, dy, LO), "black")
    nk.arch(1.3, 2.3, 0.14, 0.2, (dx, dy - 0.03, LO), "gold", seg=10, pillars=True)
    bc.ico((dx + 0.45, dy - 0.1, LO + 1.1), 0.05, "gold")
    lantern((dx, dy - 0.3, LO + 3.25), 0.8)
    plaque("MARCI", dx + 0.2, dy - 0.075, LO + 2.0, SOUTH, 0.8, 0.3, style="chalk", back=None)
    for k in range(4):
        nk.tube([(dx - 0.45, dy - 0.07, LO + 1.25 + k * 0.14), (dx + 0.2 + 0.1 * (k % 2), dy - 0.07, LO + 1.25 + k * 0.14)],
                0.01, "revue_chalk", sides=3)
    # the call-board by the Curtain Walk door (18)
    bx, by = -85.1, -54.0
    for s in (-1, 1):
        nk.cyl(0.05, 2.3, (bx, by + s * 0.75, LO), "wood_dark", seg=6)
    nk.box((0.08, 1.6, 1.15), (bx, by, LO + 1.05), "black")
    for k in range(4):
        nk.tube([(bx + 0.05, by - 0.6, LO + 2.05 - k * 0.17), (bx + 0.05, by + 0.2 - 0.15 * (k % 2), LO + 2.05 - k * 0.17)],
                0.01, "revue_chalk", sides=3)
    nk.sign("THE HOUR", (bx + 0.06, by, LO + 1.3), EAST, 1.0, 0.24, style="chalk")
    nk.tube([(bx + 0.06, by - 0.42, LO + 1.15), (bx + 0.06, by + 0.42, LO + 1.15)], 0.012, "revue_chalk", sides=3)
    nk.collider_box(bx, by, 0.3, 1.7, z0=LO - 1, z1=LO + 2.4)
    # the playbill spindle (3)
    sx, sy = -76.4, -61.6
    nk.cyl(0.32, 0.12, (sx, sy, LO), "gold", seg=10)
    nk.cyl(0.03, 1.5, (sx, sy, LO + 0.1), "gold", seg=6)
    for k in range(7):
        nk.box((0.3, 0.42, 0.012), (sx, sy, LO + 0.75 + k * 0.035), "cloth_white", yaw=k * 0.5)
    bc.ico((sx, sy, LO + 1.65), 0.06, "gold")
    for s in (-1, 1):
        nk.cyl(0.03, 2.3, (sx + s * 1.2, sy + 0.06, LO), "gold", seg=6)
    plaque("FIRST BOW, THEN THE HOUR, THEN HOME", sx, sy, LO + 2.05, SOUTH, 2.3, 0.34)
    nk.collider_circle(sx, sy, 0.4, z0=LO - 1, z1=LO + 2.5)


def wing_gallery():
    """The north gallery: banquettes, the wall box, opera glasses, and the brick arch where the wing begins."""
    pier(-76.3, -26.55, HI, 5.0, 0.9)
    pier(-76.3, -22.95, HI, 5.0, 0.9, lamp=False)
    nk.box((0.6, 4.4, 0.7), (-76.3, -24.75, HI + 3.9), BRICK)
    plaque("Standing room for hearts. Seats for gowns.", -75.96, -24.75, HI + 4.25, EAST, 3.6, 0.42)
    plaque("Do not grab the curtain. Beckon.", -76.64, -24.75, HI + 4.25, WEST, 3.2, 0.42)
    # the wall box (11): one chair, one stool, ONE GUEST painted on the plaster
    bx = -70.4
    nk.box((3.0, 0.25, 3.0), (bx, -22.95, HI), "plaster")
    nk.box((3.3, 1.5, 0.14), (bx, -23.55, HI + 3.0), "gold", bevel=0.03)
    for s in (-1, 1):
        nk.box((0.22, 1.4, 3.0), (bx + s * 1.5, -23.55, HI), "plaster")
        bc.curtain(-0.6, 0.6, 0.0, 0.1, 2.95, "velvet_red", folds=3, amp=0.07, M=bc.frame((bx + s * 1.36, -23.6, HI), -s * PI / 2))
        nk.collider_box(bx + s * 1.5, -23.55, 0.3, 1.5, z0=HI - 1, z1=HI + 3)
    bc.swag(-1.4, 1.4, 0.0, 2.95, 0.5, "velvet_pink", M=bc.frame((bx, -24.3, HI), SOUTH), depth=0.15)
    nk.sign("ONE GUEST", (bx, -23.1, HI + 2.3), SOUTH, 1.5, 0.34, style="gold")
    bc.gilt_chair(bc.frame((bx - 0.55, -23.6, HI), SOUTH), "velvet_red")
    nk.cyl(0.2, 0.46, (bx + 0.6, -23.7, HI), "velvet_purple", seg=10)
    nk.cyl(0.22, 0.05, (bx + 0.6, -23.7, HI + 0.46), "gold", seg=10)
    sconce(bx, -23.1, HI + 1.75, SOUTH)
    # opera glasses on a brass chain (12), on the balcony front
    gx, gy, gz = -80.0, -27.4, HI + 1.07
    nk.cyl(0.04, 0.26, (gx, gy, gz), "gold", seg=6)
    for s in (-1, 1):
        nk.cyl(0.045, 0.16, (gx + s * 0.06, gy + 0.08, gz + 0.3), "gold", seg=8, rot=(PI / 2, 0, 0))
    nk.tube(bc.catenary((gx, gy, gz + 0.26), (gx + 0.6, gy + 0.05, gz), 0.16, 6), 0.012, "gold", sides=3)
    plaque("Opera glasses hate mittens. Be the hands.", gx, -22.84, HI + 2.1, SOUTH, 3.0, 0.4)
    # the deep banquettes (10), backs to the wall, facing the stage across the house
    for x, mat in ((-57.4, "velvet_pink"), (-73.4, "velvet_red")):
        nk.box((2.6, 0.9, 0.42), (x, -23.4, HI), mat, bevel=0.08)
        nk.box((2.6, 0.22, 0.75), (x, -22.98, HI + 0.3), mat, bevel=0.06)
        nk.box((2.7, 0.95, 0.08), (x, -23.4, HI), "gold")
        nk.collider_box(x, -23.3, 2.7, 1.0, z0=HI - 1, z1=HI + 1.6)
    plaque("Seats dip. That is the flirt.", -57.4, -22.84, HI + 2.0, SOUTH, 2.3, 0.4)


def second_bow():
    """THE SECOND BOW: behind the main curtain, between it and the wing wall. One stool, hot bulbs, and the
    high brick gap that frames the Marquee Crown."""
    # the standing-gap (19): two brick piers, and a heavy curtain edge held half across the door
    for y in (-27.3, -23.3):
        pier(-91.6, y, HI, 4.6, 0.8, lamp=False)
    nk.box((0.5, 4.0, 0.6), (-91.6, -25.3, HI + 3.6), BRICK)
    bc.curtain(-0.1, 1.5, 0.0, 0.05, 3.55, "velvet_red", folds=3, amp=0.1, M=bc.frame((-91.6, -25.2, HI), EAST))
    plaque("One guest. The room knows.", -91.3, -25.3, HI + 3.9, EAST, 2.4, 0.4)
    nk.collider_box(-91.6, -24.45, 0.4, 1.7, z0=HI - 1, z1=HI + 3.6)
    # the main curtain's back, on a brass pole along the edge over the Curtain Walk
    Mc = bc.frame((-92.05, -34.0, HI), EAST)
    bc.curtain(3.0, 6.3, 0.0, 0.3, 3.3, "velvet_red", folds=5, amp=0.12, M=Mc)
    nk.tube([(-92.05, -31.2, HI + 3.35), (-92.05, -27.6, HI + 3.35)], 0.05, "gold", sides=6)
    # the high brick gap: the crown burns in it
    for y in (-33.75, -31.35):
        nk.box((0.8, 0.5, 8.1), (-91.6, y, HI - 0.4), BRICK)
        nk.box((0.94, 0.64, 0.14), (-91.6, y, HI + 7.7), "marble_dark")
    nk.box((0.6, 2.6, 0.6), (-91.6, -32.55, HI + 7.0), BRICK)
    # the stool (20): green velvet worn to wood, the lipstick mark and the higher smudge on the brick
    sx, sy = -97.6, -33.4
    nk.cyl(0.24, 0.07, (sx, sy, HI + 0.5), "wood", seg=10)
    nk.cyl(0.23, 0.08, (sx, sy + 0.03, HI + 0.55), "revue_green", seg=10)
    for k in range(3):
        a = k / 3 * TAU
        nk.tube([(sx + 0.2 * math.cos(a), sy + 0.2 * math.sin(a), HI), (sx + 0.1 * math.cos(a), sy + 0.1 * math.sin(a), HI + 0.5)],
                0.022, "wood_dark", sides=4)
    nk.collider_circle(sx, sy, 0.28, z0=HI - 1, z1=HI + 1.5)
    nk.cyl(0.07, 0.012, (-96.9, -33.99, HI + 1.45), "candy_red", seg=8, rot=(PI / 2, 0, 0))
    nk.cyl(0.2, 0.012, (-96.6, -33.99, HI + 2.45), "revue_silk", seg=10, rot=(PI / 2, 0, 0))
    for k in range(6):                                          # a short ladder of bulbs, strings overhead
        for dx in (-0.14, 0.14):
            bc.ico((-94.6 + dx, -33.94, HI + 0.9 + k * 0.42), 0.065, "bulb")
    for a, b in (((-99.3, -33.6), (-92.2, -28.6)), ((-99.3, -24.0), (-92.2, -30.4)), ((-99.3, -28.5), (-92.0, -23.4))):
        nk.garland((a[0], a[1], HI + 4.3), (b[0], b[1], HI + 4.5), 0.6, 0.55, colors=("bulb", "bulb", "neon_pink"))
    plaque("Ask like you want the yes.", -96.2, -33.96, HI + 3.2, NORTH, 2.4, 0.4)
    plaque("If the grammar breaks, you heard it.", -99.55, -28.8, HI + 2.6, EAST, 2.8, 0.4, style="chalk", back=None)
    nk.put("ivy_wall", -99.5, -25.2, EAST, 1.2)
    nk.put("flower_urn", -98.9, -23.4, 0, 1.1)
    nk.put("bush_rose", -93.0, -33.2, 0, 1.0)
    nk.light((-95.5, -29.5, HI + 3.4), "#ffb48a", 0.9, 9)


def wig_and_crown():
    """A narrow brick shop under the Crown Rail: its window on the alley, its name on the balcony front."""
    x0, x1, y0, y1 = -37.75, -33.45, -58.75, -54.6
    cx = (x0 + x1) / 2
    nk.box((x1 - x0, y1 - y0, RAIL - 0.3 - LO + 0.4), (cx, (y0 + y1) / 2, LO - 0.4), BRICK)
    nk.collider_box(cx, (y0 + y1) / 2, x1 - x0, y1 - y0, z0=LO - 1, z1=RAIL - 0.2)
    nk.occluder((x0 + 0.3, (y0 + y1) / 2), (x1 - 0.3, (y0 + y1) / 2), LO - 0.5, RAIL - 0.4)
    # the window: warm bulbs in the lace fronts
    nk.box((3.0, 0.1, 1.7), (cx, y0 - 0.02, LO + 1.0), "window_warm")
    nk.tube([(cx + a, y0 - 0.08, LO + b) for a, b in ((-1.5, 1.0), (1.5, 1.0), (1.5, 2.7), (-1.5, 2.7))], 0.06, "gold",
            sides=4, closed=True)
    with lifted(LO):
        M0 = bc.frame((cx, y0, 0), SOUTH)
        nk.box((2.6, 0.6, 0.9), M0 @ Vector((0, -0.42, 0)), "marble", bevel=0.05)
        nk.box((2.72, 0.72, 0.08), M0 @ Vector((0, -0.42, 0.9)), "gold")
        nk.box((2.4, 0.05, 0.55), M0 @ Vector((0, -0.74, 0.18)), "velvet_pink")
        for k in range(3):
            bc.star(-0.8 + k * 0.8, 0.46, 0.13, "gold", M0, y=-0.77, points=4)
        bc.goods("wigs", M0 @ Matrix.Translation(Vector((0, -0.45, 0.98))), 2.45)
        for s in (-1, 1):
            lp = M0 @ Vector((s * 1.2, -0.45, 1.5))
            nk.cyl(0.025, 0.52, lp - Vector((0, 0, 0.52)), "gold", seg=5)
            bc.ico(lp + Vector((0, 0, 0.1)), 0.11, "window_warm", scale=(1, 1, 1.4))
    nk.collider_box(cx, y0 - 0.42, 2.75, 0.75, z0=LO - 1, z1=LO + 2)
    # the name board hangs on the balcony front, its crown above the rail
    zs, hw, yy = RAIL - 0.2, 2.42, -60.42
    nk.box((4.8, 0.1, 0.95), (cx, yy + 0.07, zs - 0.475), "velvet_pink")
    nk.tube([(cx + a, yy, b) for a, b in ((-hw, zs - 0.475), (hw, zs - 0.475), (hw, zs + 0.475), (-hw, zs + 0.475))], 0.055,
            "gold", sides=4, closed=True)
    bc.lights_on([(cx - hw, yy - 0.02, zs + 0.58), (cx + hw, yy - 0.02, zs + 0.58)], 0.32)
    nk.sign("Wig & Crown", (cx, yy - 0.02, zs), SOUTH, 4.6, 0.85, style="marquee", sub="tools for a louder close-up")
    bc.crown(0, zs + 0.7, 0.7, bc.frame((cx, yy + 0.02, 0), SOUTH))
    nk.mark("SHOP", "wig_crown", (cx, y0 - 2.9, LO), SOUTH, name="Wig & Crown")
    # the mirror hung too low for a prima, on the shop's side wall inside the arcade
    plaque("Crowns back by dawn. Panic is free.", x0 - 0.05, -56.7, LO + 2.25, WEST, 2.6, 0.4)
    nk.box((0.06, 1.1, 1.3), (x0 - 0.03, -56.7, LO + 0.35), "chrome")
    nk.tube([(x0 - 0.06, -56.7 + a, LO + b) for a, b in ((-0.57, 0.33), (0.57, 0.33), (0.57, 1.67), (-0.57, 1.67))], 0.04,
            "gold", sides=4, closed=True)


def frame_rect(pts, r=0.05, mat="gold"):
    nk.tube(pts, r, mat, sides=4, closed=True)


def spot_towers():
    """Two brick follow-spot towers close Marquee Row against the hub wall, one either side of the gate.
    The old searchlights turn on their tops."""
    w, cx, T = TOW_W, TOW_CX, TOW_T
    for face, s, yaw, line in ((ROW_N, 1, SOUTH, "The follow-spot is a moon with a job."),
                               (ROW_S, -1, NORTH, "Leave by any arch. The kiss does not chase.")):
        cy = face + s * w / 2
        nk.box((w, w, T - HI + 0.4), (cx, cy, HI - 0.4), BRICK)
        nk.box((w + 0.2, w + 0.2, 0.7), (cx, cy, HI - 0.1), "marble_dark", bevel=0.04)
        nk.box((w + 0.24, w + 0.24, 0.22), (cx, cy, HI + 6.2), "marble_dark", bevel=0.04)
        nk.box((w + 0.24, w + 0.24, 0.22), (cx, cy, HI + 9.2), "marble_dark", bevel=0.04)
        nk.box((w + 0.4, w + 0.4, 0.3), (cx, cy, T - 0.3), "gold", bevel=0.05)
        h = w / 2 - 0.12
        nk.rail([(cx - h, cy - h, T), (cx + h, cy - h, T), (cx + h, cy + h, T), (cx - h, cy + h, T), (cx - h, cy - h, T)],
                0.8, "iron", "gold", spacing=0.95, collide=False, thick=0.1)
        nk.collider_box(cx, cy, w, w, z0=HI - 1.5, z1=T + 1.0)
        nk.occluder((TOW_X0 + 0.15, cy), (TOW_X1 - 0.15, cy), HI - 1.0, T - 0.3)
        nk.occluder((cx, cy - w / 2 + 0.15), (cx, cy + w / 2 - 0.15), HI - 1.0, T - 0.3)
        # the face on the Row: a tall lit slit, the line under it, bare bulbs up both corners
        fy = face - s * 0.05
        nk.box((0.8, 0.1, 2.5), (cx, face - s * 0.01, HI + 3.4), "window_warm")
        frame_rect([(cx + a, fy, HI + b) for a, b in ((-0.4, 3.4), (0.4, 3.4), (0.4, 5.9), (-0.4, 5.9))], 0.045)
        nk.box((0.6, 0.1, 1.5), (cx, face - s * 0.01, HI + 7.0), "window_warm")
        frame_rect([(cx + a, fy, HI + b) for a, b in ((-0.3, 7.0), (0.3, 7.0), (0.3, 8.5), (-0.3, 8.5))], 0.04)
        plaque(line, cx, face - s * 0.09, HI + 2.75, yaw, 2.5, 0.36)
        for x in (TOW_X0 + 0.1, TOW_X1 - 0.1):
            bc.lights_on([(x, fy - s * 0.03, HI + 0.9), (x, fy - s * 0.03, T - 0.5)], 0.5, 0.07)
        # ...and a slit for the hub to see, over its wall
        nk.box((0.1, 0.7, 2.2), (TOW_X1 + 0.01, cy, HI + 6.7), "window_warm")
        frame_rect([(TOW_X1 + 0.05, cy + a, HI + b) for a, b in ((-0.35, 6.7), (0.35, 6.7), (0.35, 8.9), (-0.35, 8.9))], 0.04)
        nk.cyl(0.5, 0.14, (cx, cy, T), "iron", seg=10)            # the lamp's turntable


def scene_dock():
    """The scene dock: one long brick range down the east edge, from the back of the Row to the garden row,
    with a fly tower over Peel Alley's end. It closes the alley, backs The Crown Rail and hides the hub."""
    x0, x1, y0, y1, T = DOCK
    cx, cy, w, L = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    nk.box((w, L, T + 0.6), (cx, cy, -0.6), BRICK)
    nk.box((w + 0.24, L + 0.1, 0.34), (cx, cy, T - 0.1), "marble_dark", bevel=0.04)
    nk.collider_box(cx, cy, w, L, z0=-1.5, z1=T)
    nk.occluder((cx, y0 + 0.2), (cx, y1 - 0.2), -0.6, T - 0.2)
    nk.occluder((x0 + 0.5, y0 + 0.2), (x0 + 0.5, y1 - 0.2), -0.6, T - 0.2)
    # the fly tower
    ty, tl, TT = -62.6, 5.8, 16.6
    nk.box((w + 0.1, tl, TT - T + 0.2), (cx - 0.05, ty, T - 0.2), BRICK)
    nk.box((w + 0.44, tl + 0.34, 0.3), (cx - 0.05, ty, TT), "gold", bevel=0.05)
    nk.box((w - 0.8, tl - 1.2, 0.9), (cx - 0.05, ty, TT + 0.3), "iron")
    nk.occluder((cx, ty - tl / 2 + 0.2), (cx, ty + tl / 2 - 0.2), -0.6, TT - 0.2)
    fx = x0 - 0.06                                             # the face on the alley and the balcony
    nk.cyl(0.85, 0.1, (x0 - 0.02, ty, 14.3), "window_warm", seg=16, rot=(0, -PI / 2, 0))
    nk.tube([(fx - 0.04, ty + 0.9 * math.cos(k / 16 * TAU), 14.3 + 0.9 * math.sin(k / 16 * TAU)) for k in range(16)], 0.07,
            "gold", sides=5, closed=True)
    for a in (0, PI / 2):
        nk.tube([(fx - 0.05, ty - 0.88 * math.cos(a), 14.3 - 0.88 * math.sin(a)),
                 (fx - 0.05, ty + 0.88 * math.cos(a), 14.3 + 0.88 * math.sin(a))], 0.03, "gold", sides=4)
    nk.box((1.9, 0.22, 0.26), (x0 - 0.85, ty, 12.55), "iron")   # the hoist beam, its chain and hook
    nk.tube([(x0 - 1.5, ty, 12.6), (x0 - 1.5, ty, 9.9)], 0.02, "iron", sides=4)
    bc.ico((x0 - 1.5, ty, 9.8), 0.12, "gold")
    for y in (ty - tl / 2 + 0.3, ty + tl / 2 - 0.3, y1 - 0.6, -67.25):
        nk.box((0.3, 0.6, T + 0.4), (x0 - 0.13, y, -0.4), BRICK)
        nk.box((0.4, 0.74, 0.26), (x0 - 0.13, y, T - 0.36), "marble_dark")
    # the scenery door: tall enough for a painted moon, braced, with a wicket for people
    dw, dh = 3.0, 4.7
    nk.box((0.12, dw, dh), (x0 - 0.03, ty, LO), "wood_dark")
    frame_rect([(fx - 0.04, ty + a, LO + b) for a, b in ((-dw / 2, 0.0), (dw / 2, 0.0), (dw / 2, dh), (-dw / 2, dh))], 0.08)
    for sgn in (-1, 1):
        nk.tube([(fx - 0.05, ty + sgn * 0.06, LO + 0.1), (fx - 0.05, ty + sgn * 0.06, LO + dh - 0.1)], 0.03, "iron", sides=4)
        nk.tube([(fx - 0.05, ty + sgn * 0.12, LO + 0.2), (fx - 0.05, ty + sgn * (dw / 2 - 0.12), LO + dh - 0.25),
                 (fx - 0.05, ty + sgn * 0.12, LO + dh - 0.25)], 0.035, "iron", sides=4)
        lantern((x0 - 0.32, ty + sgn * (dw / 2 + 0.55), LO + 3.2), 0.9)
        nk.tube([(x0, ty + sgn * (dw / 2 + 0.55), LO + 3.05), (x0 - 0.32, ty + sgn * (dw / 2 + 0.55), LO + 3.2)], 0.03,
                "iron", sides=4)
    frame_rect([(fx - 0.06, ty + a, LO + b) for a, b in ((-1.3, 0.05), (-0.45, 0.05), (-0.45, 2.05), (-1.3, 2.05))], 0.03, "iron")
    bc.ico((fx - 0.1, ty - 0.58, LO + 1.05), 0.05, "gold")
    bc.star(0, LO + 3.55, 0.42, "gold", bc.frame((fx - 0.08, ty, 0), WEST), points=5)
    plaque("Rope's up at violet. Down at ember.", fx - 0.02, ty, LO + 5.45, WEST, 2.9, 0.42)
    nk.collider_box(x0 - 0.2, ty, 0.5, dw + 1.8, z0=LO - 1, z1=LO + 4)
    # what The Crown Rail sees of it: two lit windows, and the line about the gate
    for y in (-55.7, -58.3):
        nk.box((0.1, 1.0, 1.7), (x0 - 0.01, y, RAIL + 2.3), "window_warm")
        frame_rect([(fx, y + a, RAIL + b) for a, b in ((-0.5, 2.3), (0.5, 2.3), (0.5, 4.0), (-0.5, 4.0))], 0.045)
        nk.tube([(fx, y, RAIL + 2.3), (fx, y, RAIL + 4.0)], 0.025, "gold", sides=4)
        nk.box((0.22, 1.2, 0.1), (x0 - 0.1, y, RAIL + 2.2), "marble_dark")
    plaque("From this rail the gate is a choice.", fx - 0.02, -57.0, RAIL + 1.75, WEST, 2.2, 0.34)
    # under the balcony the shop's brick runs on to the dock
    nk.box((x0 - (-33.45), -54.6 - (-58.75), RAIL - 0.3 - LO + 0.4), ((x0 - 33.45) / 2, (-54.6 - 58.75) / 2, LO - 0.4), BRICK)
    nk.collider_box((x0 - 33.45) / 2, (-54.6 - 58.75) / 2, x0 + 33.45, 4.15, z0=LO - 1, z1=RAIL - 0.2)
    nk.put("ivy_wall", x0 - 0.05, -66.3, WEST, 1.4)
    nk.put("ivy_wall", x0 - 0.05, -59.4, WEST, 1.2)


def shops_and_stalls(north):
    cx = north["shop_perfume"][0]
    with lifted(HI):
        # Encore Perfume trades from the perfumer's house on the Row
        bc.dress_shop("encore_perfume", "Encore Perfume", cx, ROW_N, SOUTH, "bottles", accent="velvet_purple",
                      style="marquee", sub="Overture · Intermission · Taxi home", counters=((-1.9, 1.7),), sign_z=3.75,
                      sign_w=3.4, sign_out=0.45)
        # the passport lectern, and the two Adults Only banners inside the arch
        bc.lectern("revue", -47.2, -36.9, EAST + 0.3)
        bc.adults_banner(-32.4, -35.0, EAST + 0.25, h=6.8, cloth="velvet_purple", text="The Velvet Revue", sub="Adults Only")
        bc.adults_banner(-32.4, -45.0, EAST - 0.25, h=6.8, cloth="velvet_purple", text="The Velvet Revue", sub="Adults Only")
        # Powder Sweet, the gown-pink cart under the marquee
        bc.stall("powder_sweet", "Powder Sweet", -51.2, -27.2, SOUTH, "macarons", c1="velvet_pink", style="marquee",
                 sub="rose puffs dueling bubbly sorbet")
        # the sign boards of the old foyer
        bc.board(-53.0, -35.0, EAST - 0.3, "OVATIONS ARE A STANDING SPORT.", "THE SEATS HAVE SEEN WORSE LOVE.", w=3.0,
                 style="marquee", back="velvet_red")
        bc.board(-53.0, -45.0, EAST + 0.3, "THE GLOVE IS WHERE BLOWN KISSES RETIRE.", w=3.0, style="marquee", back="velvet_red")
        bc.board(-35.4, -36.1, EAST + 0.5, "Tonight: One More Bow returns", "you bought the look. that's plenty.", w=2.6,
                 style="marquee", back="velvet_red")
        # the poster hoarding, on the flank of the first house of the Row, over the terrace bench
        M = bc.frame((-48.2, -29.2, 0), WEST)
        nk.billboard("zone_revue", M @ Vector((0, -0.1, 2.9)), WEST, 4.2, 2.6)
        nk.box((4.6, 0.14, 3.0), M @ Vector((0, 0.04, 1.4)), "velvet_purple")
        nk.tube([M @ Vector((a, -0.1, b)) for a, b in ((-2.35, 1.4), (2.35, 1.4), (2.35, 4.4), (-2.35, 4.4))], 0.09, "gold",
                sides=5, closed=True)
        bc.lights_on([M @ Vector((-2.35, -0.16, 4.6)), M @ Vector((2.35, -0.16, 4.6))], 0.34, 0.07)
        for s in (-1, 1):
            nk.cyl(0.09, 1.5, M @ Vector((s * 1.9, 0.04, 0)), "gold", seg=6)
        nk.collider_box(-48.2, -29.2, 0.35, 4.7)
    with lifted(LO):
        bc.stall("stage_door", "Stage Door Supper", -81.4, -52.95, SOUTH, "cups", c1="velvet_purple", style="marquee",
                 sub="salmon blin, cider, both stone sober.")
        bc.board(-75.6, -66.3, NORTH - 0.2, "COSTUME GOWN. NOT A HANDHOLD.", "FROM THE AISLE, THE GOWN IMPROVES.", w=3.0,
                 style="marquee", back="velvet_red")
    with lifted(GD):
        bc.stall("orange_peel", "Orange Peel Bar", -45.4, -74.9, NORTH, "peel", c1="velvet_red", style="marquee",
                 sub="zero-proof spritz. the tea notes it.")
    wig_and_crown()


def peel_garden():
    """Below the alley: Orange Peel Bar with its six stools and the promoted crate, the copper tub of peels."""
    bx, by = -45.4, -74.9
    for a in (-1.2, -0.85, -0.5, 0.5, 0.85, 1.2):
        x, y = bx + 2.3 * math.sin(a), by + 2.3 * math.cos(a)
        nk.cyl(0.19, 0.06, (x, y, GD + 0.72), "velvet_red", seg=10)
        nk.cyl(0.035, 0.72, (x, y, GD), "gold", seg=6)
        nk.cyl(0.17, 0.04, (x, y, GD), "gold", seg=8)
        nk.collider_circle(x, y, 0.22, z0=GD - 1, z1=GD + 1.5)
    nk.put("crate", bx + 3.2, by + 0.2, 0.3, 1.15)
    plaque("The crate is structural. Do not retire it.", bx + 3.2, by - 0.45, GD + 1.5, NORTH, 2.6, 0.36, style="chalk", back=None)
    for s in (-1, 1):
        nk.cyl(0.03, 1.7, (bx + 3.2 + s * 1.35, by - 0.5, GD), "wood_dark", seg=5)
    # the copper tub of spent peels (5)
    tx, ty = bx - 3.5, by + 0.6
    nk.lathe([(0.5, 0), (0.62, 0.15), (0.7, 0.62), (0.74, 0.66), (0.66, 0.66), (0.6, 0.2), (0.0, 0.16)], (tx, ty, GD),
             "revue_copper", seg=14)
    bc.bush((tx, ty, GD + 0.45), 0.4, n=34, mats=("neon_gold", "revue_copper", "blossom_pink"), size=0.1)
    nk.emitter("steam", (tx, ty, GD + 0.8))
    nk.collider_circle(tx, ty, 0.78, z0=GD - 1, z1=GD + 1.6)
    nk.light((bx, by + 2.6, GD + 2.8), "#ff9d4a", 1.0, 11)


# ================================================================ 5. DRESSING, PLANTING, LIGHT
def rope(points, z):
    """Violet rope on brass posts (4)."""
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        nk.tube(bc.catenary((ax, ay, z + 0.92), (bx, by, z + 0.92), 0.2, 8), 0.04, "velvet_purple", sides=5)
    for x, y in points:
        nk.put("rope_post", x, y, 0)


def dressing():
    # ---- inside the gate: lamps and a bench for two under each tower, tubs at the doors
    nk.put("lamp_double", -33.8, -35.8, EAST)
    nk.put("lamp_double", -33.8, -44.2, EAST)
    nk.put("bench", -30.7, ROW_N - 0.75, SOUTH)
    nk.put("bench", -30.7, ROW_S + 0.75, NORTH)
    for y in (ROW_N - 0.75, ROW_S + 0.75):
        nk.put("planter", TOW_CX + 0.2, y, 0, 1.0)
    # ---- Marquee Row: rope on brass along both kerbs, urns at the doors, strings from eave to eave
    for y in (ROW_N - 1.6, ROW_S + 1.6):
        rope([(-46.8, y), (-44.4, y), (-42.0, y)], HI)
    for x, y in ((-47.4, ROW_N - 0.7), (-36.6, ROW_N - 0.7), (-47.4, ROW_S + 0.7), (-34.6, ROW_S + 0.7)):
        nk.put("flower_urn", x, y, 0, 1.1)
    nk.put("lamp", -42.3, ROW_N - 0.8, SOUTH)
    nk.put("lamp", -41.6, ROW_S + 0.8, NORTH)
    nk.put("bench", -44.8, ROW_S + 0.75, NORTH)
    nk.put("bench", -40.2, ROW_N - 0.75, SOUTH)
    x, side = -47.0, 1
    while x < -31.0:
        nk.garland((x, SY - 5.3 * side, HI + 8.4), (x + 2.9, SY + 5.3 * side, HI + 8.6), 1.2, 0.55,
                   colors=("bulb", "bulb", "neon_pink", "bulb", "bulb", "neon_gold"))
        x += 2.9
        side = -side
    plaque("First bow is the city's.", -44.4, ROW_S - 0.02, HI + 3.4, NORTH, 2.4, 0.42)
    # ---- the terrace at the back of the circle
    for x, y in ((-53.2, -24.0), (-48.8, -23.6), (-52.8, -47.2), (-52.8, -32.8)):
        nk.put("lamp", x, y, 0)
    nk.put("bench", -53.0, -55.6, EAST)
    nk.put("bench", -48.9, -28.2, WEST)
    plaque("Sit the south. You were invited.", -57.0, -57.96, HI + 2.2, NORTH, 2.6, 0.42)
    # the ticket window (2), cut for guest eyes, in a small booth behind the south pillar
    bx, by = -49.5, -51.9
    nk.box((1.9, 1.7, 2.5), (bx, by, HI), "velvet_red", bevel=0.06)
    nk.box((2.1, 1.9, 0.14), (bx, by, HI + 2.5), "gold", bevel=0.04)
    nk.lathe([(1.0, 0), (0.8, 0.35), (0.3, 0.7), (0.05, 1.2)], (bx, by, HI + 2.64), "roof_red", seg=8)
    nk.box((0.06, 0.8, 0.6), (bx - 0.96, by, HI + 1.15), "window_warm")
    nk.box((0.3, 1.0, 0.06), (bx - 1.05, by, HI + 1.08), "gold")
    nk.sign("TICKETS", (bx - 0.99, by, HI + 2.1), WEST, 1.3, 0.32, style="marquee")
    nk.collider_box(bx, by, 2.0, 1.8, z0=HI - 1, z1=HI + 3)
    # ---- the two galleries
    for x in (-66.0, -82.0):
        nk.put("lamp", x, -23.0, SOUTH, 0.9)
    nk.put("lamp", -60.5, -57.6, 0, 0.9)
    nk.put("lamp", -67.2, -57.6, 0, 0.9)
    nk.put("bench", -63.8, -57.4, NORTH)
    nk.put("bench", -88.6, -23.2, SOUTH)
    nk.put("barrel", -84.4, -23.1, 0)
    nk.put("crate", -83.4, -23.2, 0.4)
    # ---- the court
    for x, y in ((-73.6, -29.3), (-73.6, -50.7)):
        nk.put("flower_urn", x, y, 0, 1.15)
    for y in (-28.9, -51.1):
        nk.put("candelabra", -64.0, y, 0, 1.2)
    # ---- the Stage Door Yard and Peel Alley
    for x, y in ((-89.9, -57.0), (-78.0, -66.2), (-69.5, -66.2), (-60.0, -66.2), (-52.0, -59.9), (-46.2, -66.6), (-35.2, -66.8)):
        nk.put("lamp", x, y, 0)
    for x, y, yaw in ((-87.6, -63.4, EAST), (-72.6, -66.3, NORTH), (-63.4, -59.7, SOUTH), (-57.6, -66.3, NORTH), (-32.6, -66.6, NORTH)):
        nk.put("bench", x, y, yaw)
    nk.put("barrel", -90.2, -53.6, 0)
    nk.put("crate", -89.6, -65.6, 0.5)
    nk.put("barrel", -82.2, -66.3, 0)
    nk.put("crate", -68.6, -59.8, 0.2, 0.9)
    for x in (-80.5, -66.0, -54.6):
        nk.put("flower_urn", x, -66.45, 0, 1.0)
    for x in (-57.0, -50.0):
        nk.put("ivy_wall", x, -59.05, SOUTH, 1.3)
    for y in (-65.0, -60.2):
        nk.put("planter", DOCK[0] - 0.6, y, 0, 1.0)
    x, side = -88.0, 1
    while x < -60:
        nk.garland((x, -66.6 if side > 0 else -59.6, LO + 6.4), (x + 4.4, -59.6 if side > 0 else -66.6, LO + 6.6), 1.0, 0.6,
                   colors=("bulb", "bulb", "neon_violet", "bulb", "neon_pink"))
        x += 4.4
        side = -side
    # ---- the Peel Garden
    nk.put("bench", -54.6, -72.3, EAST)
    nk.put("bench", -39.0, -72.3, WEST)
    nk.put("lamp", -52.6, -69.4, 0)
    nk.put("lamp", -39.4, -76.4, 0)
    for x, y, n, s in ((-54.2, -76.2, "tree_willow", 1.1), (-39.4, -69.4, "tree_blossom", 1.1), (-46.3, -69.4, "tree_maple", 0.9)):
        nk.put(n, x, y, R.uniform(0, TAU), s)
    nk.scatter([("bush_rose", 3), ("bush_flower", 3), ("fern", 2), ("flowerbed", 3), "grass_tuft", "bush_round"], 34,
               (-55.6, -38.3, -77.4, -68.4), seed=9, gap=1.15,
               keep=lambda x, y: not (-73.7 < y < -70.9) and abs(x + 50) > 1.9 and abs(x + 42.5) > 1.9
               and math.hypot(x + 45.4, y + 74.9) > 3.3 and math.hypot(x + 48.9, y + 74.3) > 1.3
               and math.hypot(x + 42.2, y + 74.7) > 1.2)
    for x in (-54.4, -46.2):
        nk.put("ivy_wall", x, -68.05, SOUTH, 1.2)
    # trees behind the garden's east wall and the alley's south wall
    for x, y, n, s in ((-34.8, -70.6, "tree_oak", 1.4), (-32.6, -73.4, "tree_pine", 1.5), (-34.6, -76.6, "tree_oak", 1.5),
                       (-33.0, -80.5, "tree_pine", 1.6)):
        nk.prop(n, (x, y, nk.ground(x, y) - 0.2), R.uniform(0, TAU), s)
    nk.put("lamp", -90.0, -54.4, 0, 0.9)


def lights():
    for pos, col, i, r in (
            ((ARCH_X - 1, SY, HI + 5.0), "#ff7ac0", 1.0, 14), ((-32.2, -62.6, LO + 3.4), "#ffc477", 0.9, 10),
            ((-41.5, SY, HI + 6.0), "#ffc9e0", 1.1, 16), ((MX + 2.5, SY, HI + 7.0), "#ff5fb0", 1.7, 18),
            ((-51.2, -29.6, HI + 3.4), "#ffc477", 0.9, 11), ((-51.4, -53.6, HI + 3.4), "#ffc477", 0.9, 11),
            ((-64.0, -25.4, HI + 3.0), "#ffd7a0", 0.8, 12), ((-80.5, -24.8, HI + 3.0), "#ffb48a", 0.8, 11),
            ((-88.0, -25.0, HI + 3.4), "#ffc477", 0.8, 10),
            ((-62.0, -55.6, HI + 3.0), "#ffd7a0", 0.8, 12), ((-70.6, -54.0, HI + 3.2), "#ff6aa8", 0.8, 9),
            ((-84.0, -58.5, LO + 3.6), "#ffc477", 1.0, 13), ((-79.5, -55.0, LO + 3.0), "#b98aff", 0.8, 10),
            ((-74.0, -63.0, LO + 4.0), "#ffc477", 0.9, 13), ((-58.0, -63.0, LO + 4.0), "#ff9ad0", 0.9, 13),
            ((-44.0, -63.5, LO + 4.0), "#ffc477", 0.9, 13), ((-41.5, -57.2, LO + 2.4), "#ffcf8a", 0.9, 9),
            ((-35.6, -61.6, LO + 2.6), "#ff9ad0", 0.9, 9), ((-40.0, -57.4, RAIL + 2.6), "#ffb8d8", 0.8, 10),
            ((-39.45, -49.0, HI + 2.0), "#b98aff", 0.8, 9), ((-51.0, -72.3, GD + 3.0), "#ffc477", 0.8, 11)):
        nk.light(pos, col, i, r)
    for p in ((MX, SY, HI + 12), (ARCH_X, SY, HI + 6)):
        nk.emitter("sparkle", p)
    for p in ((-41.5, SY, HI + 6), (-45.0, -73.0, GD + 5)):
        nk.emitter("petals", p)
    for p in ((-34, -63.5, LO + 1.6), (-49, -71, GD + 1.5), (-96, -29, HI + 1.6)):
        nk.emitter("fireflies", p)


def edge():
    """The land's own edge: the park's outer wall west and south, our own wall along the north border."""
    nk.rim(8.0, BRICK, "marble_dark", skip=[(-101, -99, -67.5, -34.6)])
    nk.wall([(-99.6, -22.5), (-68.1, -22.5)], 7.0, BRICK, 0.6, cap="marble_dark", step=6)
    nk.wall([(-59.9, -22.5), (-29.4, -22.5)], 9.6, BRICK, 0.6, cap="marble_dark", step=6)   # high enough to hide the hub's roofs
    for x in list(range(-96, -68, 4)) + list(range(-58, -47, 4)):
        nk.box((0.5, 0.25, 9.6 if x > -60 else 7.0), (x, -22.9, HI - 0.2), BRICK)
    # a dark tree line beyond the outer walls
    for i in range(9):
        t = -96 + i * 8.5
        nk.prop("tree_pine" if i % 3 else "tree_oak", (-104.5 - R.uniform(0, 2), t + R.uniform(-1, 1), -0.4), R.uniform(0, TAU),
                R.uniform(1.6, 2.2))
        nk.prop("tree_pine" if i % 3 else "tree_oak", (t + R.uniform(-1, 1), -104.5 - R.uniform(0, 2), -0.4), R.uniform(0, TAU),
                R.uniform(1.6, 2.2))


# ================================================================ 6. MARKS
def marks():
    nk.mark("MASCOT", "princess", (-44.6, -42.4, HI), EAST + 0.25, zone="revue")
    nk.mark("PHOTO", "revue_marquee", (-39.0, -40.6, HI), WEST)
    nk.lane("lane_revue_1", [(-29.5, -38.4), (-46.0, -38.0), (-51.6, -36.6), (-51.6, -43.4), (-46.0, -42.0), (-29.5, -41.6)])
    nk.lane("lane_revue_2", [(-52.2, SY), (-57.6, SY), (-71.6, SY), (-72.2, -45.0), (-71.6, -50.6), (-59.4, -50.8),
                             (-54.0, -50.8), (-52.2, -49.8)], start_z=HI)
    nk.lane("lane_revue_3", [(-39.45, -44.6), (-39.45, -52.0), (-39.9, -57.4), (-40.4, -62.6), (-74.0, -62.8), (-78.2, -57.0),
                             (-71.6, -56.8), (-66.0, -56.6), (-53.0, -56.2), (-51.6, -46.4), (-46.0, -43.6), (-41.0, -43.6)],
            start_z=HI)
    nk.date_spot("second_bow", (-96.2, -29.4), EAST, mascot="princess", name="The Second Bow", style="bench")
    nk.date_spot("crown_rail", (-35.6, -57.2), SOUTH, name="The Crown Rail", style="balcony")


ground_details()
court_walls()
stairs()
crown_rail()
NORTH_ROW = buildings()
spot_towers()
scene_dock()
marquee_crown()
curtain_walk_arch()
witch_walk()
flank_dressing()
wing_gallery()
second_bow()
shops_and_stalls(NORTH_ROW)
peel_garden()
dressing()
lights()
edge()
marks()

print("REVUE marks:", dict(Counter(m["kind"] for m in nk._manifest)))
nk.audit("revue")
nk.export("revue", preview=[((-27, -40, 4.8), (-60, -41, 5)), ((-63, -61, 120), (-63, -60.9, 0))])
