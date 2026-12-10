"""THE GILDED COURT (zone "court"): a walled citadel in four tiers behind the Promise.

  +5   the gate apron, the PINCH ARCH and the LOWER STREET (Varrow & Vow, the Marble Kiosk, the Board, Cape Rank),
       a walled garden at either end and the OATH GALLERY under the carousel
  +7   the landing of the VOW STAIR with the Swan Step
  +9   the UPPER COURT: Charm Court with the stage and the PAIRED STEPS, the Oath Carousel on its terrace,
       the throne, the Guild Dais, the Armoury, the two posterns, the POSTERN POCKET (nook)
  +12  the RAMPART under the keep, with THE UNLIT BOX (nook, +13.6) over the paired steps

The ground is designed in 1 m cells of constant level (cell()); wherever a cell stands higher than a
neighbour it becomes a solid block with a walkable top, so every terrace edge is a true vertical wall.
Run: Blender -b --factory-startup --python-exit-code 1 -P build_court.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402
import court_parts as parts  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

PI, TAU = math.pi, math.tau
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0   # yaw of something FACING that way
R = random.Random(11)

LOW, LAND, MID, TOP, BANK, BOX = 5.0, 7.0, 9.0, 12.0, 13.0, 13.6
FY = 51.6            # front line of the south row (the lower street runs from here to TY)
TY = 59.0            # the terrace face above the lower street
CAR = (27.0, 68.5)   # the Oath Carousel
WALL = "stone_castle"

nk.begin("court")
nk.CHUNK = 48.0      # this land is small and seen whole from its upper tiers: fewer, larger static meshes (draw calls)
L = parts.legacy()
V = L.V


# ================================================================ 1. GROUND
def cell(x, y):
    """Design level of the 1 m cell whose centre is (x, y)."""
    ax = abs(x)
    if y > 88:
        return BANK if (y > 95 and ax > 11) else TOP
    if 14 < x < 22 and y > 81:
        return BOX                                   # the bastion of the Unlit Box
    if y > TY:
        if ax < 4 and y < 60:
            return LOW                               # under the head of the Vow Stair
        if (ax < 4 and y < 64) or (4 < ax < 9 and 61 < y < 64):
            return LAND                              # the landing and the bed of the two side flights
        if 19 < x < 35 and y < 77:
            return LOW                               # the Oath Gallery, under the carousel terrace
        if 32 < x < 35 and y < 84:
            return LOW                               # its stair well
        if -34 < x < -31 and y < 66:
            return LOW                               # the back stair
        return MID
    return LOW


def node(x, y):
    return min(cell(x + dx, y + dy) for dx in (-0.5, 0.5) for dy in (-0.5, 0.5))


def material(x, y):
    lv, ax = cell(x, y), abs(x)
    if lv == BANK:
        return "grass"
    if lv == BOX:
        return "marble_dark"
    if lv == LAND:
        return "marble"
    if lv == TOP:
        return "marble" if y < 89 or (ax < 7 and y < 93) else "plaza_stone"
    if lv == MID:
        if x < -36 and 60 < y < 68:
            return "grass"                           # the Postern Pocket
        if ax < 10 and 65 < y < 81:
            return "marble_dark" if (ax > 9 or y < 66 or y > 80) else "marble"
        if 59 < y < 61 and ax < 36:
            return "marble"
        return "plaza_stone"
    if 19 < x < 35 and y > TY:
        return "marble" if (int(x) + int(y)) % 2 else "marble_dark"
    if (x < -35 or x > 36.2) and y < TY:
        return "grass"
    if ax < 4.5 and y < 56:
        return "plaza_stone"
    return "cobble"


BLOCKS = []


def hole(cx, cy):
    lv = cell(cx, cy)
    if lv - min(cell(cx + dx, cy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)) > 0.3:
        BLOCKS.append((cx, cy, lv))
        return True
    return False


def ground():
    nk.terrain(node, material, hole)
    t = nk._state["terrain"]
    H, x0, y0 = t["H"], t["x0"], t["y0"]
    rows = {}
    for cx, cy, lv in BLOCKS:
        i, j = int(math.floor(cx - x0)), int(math.floor(cy - y0))
        lo = min(h for h in (H[j][i], H[j][i + 1], H[j + 1][i], H[j + 1][i + 1]) if h is not None)
        rows.setdefault((cy, lv, material(cx, cy), int(math.floor(cx / 12))), []).append((cx, lo))
    for (cy, lv, m, _), cells in rows.items():
        cells.sort()
        run = [cells[0]]
        for c in cells[1:] + [None]:
            if c and abs(c[0] - run[-1][0] - 1.0) < 1e-6:
                run.append(c)
                continue
            xa, xb = run[0][0] - 0.5, run[-1][0] + 0.5
            lo = min(l for _, l in run) - 0.6
            nk.box((xb - xa, 1.0, lv - 0.02 - lo), ((xa + xb) / 2, cy, lo), WALL)
            top = [(xa, cy - 0.5, lv), (xb, cy - 0.5, lv), (xb, cy + 0.5, lv), (xa, cy + 0.5, lv)]
            nk.add(top, [[0, 1, 2, 3]], m)
            nk.walk(top)
            if c:
                run = [c]


# ---------------------------------------------------------------- small local helpers
def rail(pts, z, **kw):
    nk.rail([(x, y, z) for x, y in pts], 1.0, "marble", "gold", spacing=1.25, **kw)


def parapet(pts, z, h=1.0, mat="marble", cap="gold", thick=0.34):
    nk.wall(pts, h, mat, thick, cap=cap, z=z, sink=0.15, occlude=False)


def quad2(a, b, c, d, mat):
    nk.add([a, b, c, d], [[0, 1, 2, 3], [3, 2, 1, 0]], mat)


def coping(a, b, z, thick, mat="marble"):
    nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), thick + 0.18, z, z, z + 0.14, z + 0.14, mat)


def framed(art, pos, yaw, w, h):
    """A billboard in a gilt frame with a row of bulbs over it (as the old court hung its posters)."""
    nk.billboard(art, pos, yaw, w, h)
    M = L.frame((pos[0], pos[1], 0), yaw)
    z = pos[2]
    nk.tube([M @ V(a, -0.02, b) for a, b in ((-w / 2 - 0.18, z - h / 2 - 0.18), (w / 2 + 0.18, z - h / 2 - 0.18),
                                             (w / 2 + 0.18, z + h / 2 + 0.18), (-w / 2 - 0.18, z + h / 2 + 0.18))],
            0.09, "gold", sides=5, closed=True)
    L.lights_on([M @ V(-w / 2, -0.15, z + h / 2 + 0.35), M @ V(w / 2, -0.15, z + h / 2 + 0.35)], 0.35)


def gable(x0, x1, y0, y1, z, h, mat):
    xm = (x0 + x1) / 2
    v = [(x0, y0, z), (x1, y0, z), (xm, y0, z + h), (x0, y1, z), (x1, y1, z), (xm, y1, z + h)]
    nk.add(v, [[0, 1, 2], [4, 3, 5], [0, 2, 5, 3], [1, 4, 5, 2]], mat)


def urn(x, y, z, s=1.0):
    """A marble urn with a clipped ball of leaf: stands on piers and parapets (no prop mark, no collider)."""
    nk.lathe([(0.16 * s, 0), (0.1 * s, 0.1 * s), (0.26 * s, 0.34 * s), (0.3 * s, 0.5 * s), (0.22 * s, 0.56 * s)], (x, y, z), "marble", seg=8)
    L.ico((x, y, z + 0.78 * s), 0.3 * s, "leaf")


# ================================================================ 2. THE GATE, THE PINCH ARCH AND THE SOUTH ROW
def gate():
    for sx in (-1, 1):
        nk.wall([(sx * 5.7, 40.35), (sx * 4.9, 42.7)], 5.4, WALL, 0.7, cap="marble")
        parts.plaque("Silence counts. The arch counts too." if sx < 0 else "Leave warmer than the marble found you.",
                     (sx * 4.42, 49.9, LOW + 1.75), EAST if sx < 0 else WEST, 2.6, 0.4)
        parts.lantern((sx * 4.3, 49.9, LOW + 2.6), 0.9)
        nk.box((0.3, 0.3, 0.1), (sx * 4.36, 49.9, LOW + 2.5), "gold")
    # the Pinch Arch: the battlemented gate that already carries the land's name
    nk.lt("gate_arch_battlement", 0, 46.0, SOUTH, 1.0, z=LOW, plinth=None, collide=False, occlude=False)
    for sx in (-1, 1):
        nk.collider_box(sx * 3.45, 46.0, 2.1, 3.8, z0=LOW - 1, z1=LOW + 8)
    nk.light((0, 42.4, LOW + 4.2), "#ffc477", 1.0, 12)
    nk.light((0, 50.2, LOW + 4.4), "#ffd39a", 1.0, 13)
    parts.post_plaque("Come back while the court's ink is wet.", 3.7, 48.9, LOW, SOUTH - 0.5, 2.4, 0.4)


def south_row():
    """Eight houses with their backs to the Promise: the wall that hides the hub from every level of the Court."""
    out = []
    for sx, names in ((-1, ("townhouse_rose", "hotel_inn", "warehouse_wharf")),
                      (1, ("hotel_inn", "townhouse_rose", "warehouse_wharf"))):
        x = 4.5
        for n in names:
            w, d, h = nk.lt_size(n)
            nk.lt(n, sx * (x + w / 2), FY - d / 2, NORTH, z=LOW, plinth=None)
            out.append((sx * (x + w / 2), h))
            x += w
    return out


# ================================================================ 3. THE LOWER STREET
def lower_street():
    z1 = LOW + 5.2
    # --- the two garden walls that close the ends of the street
    parts.arch_wall((-35, TY), (-35, FY), LOW - 0.3, z1, WALL, 0.5, doors=[(6.0, 2.4, 2.3)], trim="marble")
    nk.wall([(-35.2, FY), (-32.5, FY)], 5.2, WALL, 0.5, cap="marble", z=LOW)
    coping((-35, TY), (-35, FY), z1, 0.5)
    parts.arch_wall((36.2, FY), (36.2, TY), LOW - 0.3, z1, WALL, 0.5, doors=[(1.4, 2.4, 2.3)], trim="marble")
    nk.wall([(32.5, FY), (36.4, FY)], 5.2, WALL, 0.5, cap="marble", z=LOW)
    coping((36.2, FY), (36.2, TY), z1, 0.5)
    for x in (-35, 36.2):
        nk.arch(2.4, 2.3, 0.2, 0.62, (x, 53.0, LOW), "marble", yaw=EAST, pillars=False)
    framed("poster_astraea", (-34.72, 56.6, LOW + 2.65), EAST, 2.8, 4.0)
    framed("zone_court", (35.92, 56.7, LOW + 2.6), WEST, 4.2, 2.6)
    # --- the terrace face: plinth, cornice and pilasters
    for a, b in (((-31, TY), (-9, TY)), ((-9, TY), (-4.2, TY)), ((4.2, TY), (9, TY)), ((9, TY), (19, TY))):
        parts.face_trim(a, b, LOW, MID, (0, -1), pil=4.4)
    # --- Varrow & Vow: the scriptorium right of the stair, its window looking onto the inlaid treads
    parts.placed(LOW, L.dress_shop, "voss_vow", "Varrow & Vow", 14.0, TY - 0.03, SOUTH, "quills", accent="velvet_purple",
                 sub="oaths in ink. wax with a grudge.", counters=((-3.3, 2.4), (3.3, 2.4)), sign_z=3.4, sign_w=3.7,
                 sign_out=0.85)
    nk.box((1.9, 0.08, 1.5), (14.0, TY - 0.04, LOW + 0.95), "window_warm")
    nk.arch(1.9, 0.95 + 1.5, 0.12, 0.14, (14.0, TY - 0.05, LOW), "gold", pillars=True, seg=10)
    nk.add([(14.0 + 0.95 * math.cos(PI * i / 10), TY - 0.05, LOW + 2.45 + 0.95 * math.sin(PI * i / 10)) for i in range(11)],
           [list(range(11))], "window_warm")
    for dx in (-0.32, 0.32):
        nk.box((0.04, 0.1, 1.5), (14.0 + dx, TY - 0.06, LOW + 0.95), "gold")
    nk.box((2.1, 0.3, 0.08), (14.0, TY - 0.15, LOW + 0.9), "marble")
    parts.plaque("Two favours: keep your own book.", (14.0, TY - 0.06, LOW + 0.5), SOUTH, 1.9, 0.34)
    # --- the Marble Kiosk, cut from the same block as the stair, with its two ledges
    parts.placed(LOW, L.stall, "marble_kiosk", "Marble Kiosk", -13.4, 57.0, SOUTH, "tarts",
                 sub="knight's cocoa judges your pear tart")
    for x, z, w in ((-15.9, 0.72, 1.2), (-10.9, 1.5, 1.2)):
        nk.box((w, 0.5, 0.08), (x, TY - 0.25, LOW + z), "marble", bevel=0.02)
        for dx in (-w / 2 + 0.12, w / 2 - 0.12):
            nk.add([(x + dx, TY, LOW + z), (x + dx, TY - 0.42, LOW + z), (x + dx, TY, LOW + z - 0.4)], [[0, 1, 2], [2, 1, 0]], "gold")
    parts.plaque("High ledge for enormous hands.", (-10.9, TY - 0.06, LOW + 2.2), SOUTH, 1.9, 0.34)
    parts.plaque("She will try to pay. Allow the theft.", (-15.9, TY - 0.06, LOW + 1.75), SOUTH, 2.1, 0.34)
    # --- the Board: oak, brass nails, quest slips
    bx = -20.2
    nk.box((3.2, 0.1, 2.0), (bx, TY - 0.05, LOW + 1.05), "wood_dark")
    nk.tube([(bx + a, TY - 0.12, LOW + b) for a, b in ((-1.6, 1.05), (1.6, 1.05), (1.6, 3.05), (-1.6, 3.05))], 0.06, "wood", sides=4, closed=True)
    for k in range(14):
        sx_, sz_ = R.uniform(-1.3, 1.3), R.uniform(1.3, 2.8)
        tilt = R.uniform(-0.25, 0.25)
        M = Matrix.Translation((bx + sx_, TY - 0.115, LOW + sz_)) @ Matrix.Rotation(tilt, 4, "Y")
        w, h = R.uniform(0.2, 0.3), R.uniform(0.26, 0.36)
        nk.add([M @ V(-w / 2, 0, -h / 2), M @ V(w / 2, 0, -h / 2), M @ V(w / 2, -0.01, h / 2), M @ V(-w / 2, -0.01, h / 2)],
               [[0, 1, 2, 3]], "cloth_white" if k % 4 else "blossom_pink")
        L.ico(M @ V(0, -0.02, h / 2 - 0.04), 0.018, "gold")
    L.crown(0, LOW + 3.2, 0.5, L.frame((bx, TY - 0.1, 0), SOUTH))
    parts.plaque("Quest slips are dates with better handwriting.", (bx, TY - 0.06, LOW + 0.72), SOUTH, 3.0, 0.36)
    # --- Cape Rank: five red capes and one empty hook
    cx0 = -28.6
    nk.tube([(cx0 - 0.3, TY - 0.16, LOW + 2.35), (cx0 + 5.3, TY - 0.16, LOW + 2.35)], 0.03, "gold", sides=6)
    for k in range(6):
        x = cx0 + k
        nk.tube([(x, TY, LOW + 2.35), (x, TY - 0.2, LOW + 2.35), (x, TY - 0.24, LOW + 2.2)], 0.022, "gold", sides=4)
        if k < 5:
            sway = R.uniform(-0.05, 0.05)
            a, b = V(x - 0.24, TY - 0.2, LOW + 2.22), V(x + 0.24, TY - 0.2, LOW + 2.22)
            c, d = V(x + 0.44 + sway, TY - 0.12, LOW + 0.72), V(x - 0.44 + sway, TY - 0.12, LOW + 0.72)
            quad2(a, b, c, d, "velvet_red")
            nk.tube([d, c], 0.02, "gold", sides=4)
            L.ico((x, TY - 0.23, LOW + 2.2), 0.05, "gold")
    parts.plaque("The cape fits two. The pinch arch doesn't.", (cx0 + 2.5, TY - 0.06, LOW + 2.95), SOUTH, 3.0, 0.36)
    # --- court banners at the foot of the stair
    for sx in (-1, 1):
        parts.placed(LOW, L.adults_banner, sx * 6.3, 57.6, SOUTH, cloth="velvet_red")


# ================================================================ 4. THE VOW STAIR
def vow_stair():
    n = nk.stairs((0, 56, LOW), (0, 60, LAND), 8.0, "marble", side="marble", cheek="marble", cheek_h=0.95)
    run, h = 4.0 / n, (LAND - LOW) / n
    for i in range(0, n, 3):                         # every third riser is a gold-inlaid oath
        nk.box((7.6, 0.02, h * 0.66), (0, 56 + i * run - 0.012, LOW + i * h + h * 0.17), "gold")
        for k in range(5):
            L.star(-3.0 + k * 1.5, LOW + i * h + h * 0.5, 0.05, "neon_gold", L.frame((0, 56 + i * run, 0), SOUTH), y=-0.03, points=4)
    for sx in (-1, 1):
        parts.pier(sx * 4.2, 55.75, LOW, h=1.5, w=0.7, lamp=1.0)
        nk.stairs((sx * 4, 62.5, LAND), (sx * 9, 62.5, MID), 3.0, "marble", side="marble")
        rail([(sx * 4.15, 59.15), (sx * 4.15, 60.85), (sx * 9.0, 60.85)], MID)
        rail([(sx * 4.95, 64.15), (sx * 9.0, 64.15)], MID)
        nk.collider_circle(sx * 4.2, 55.75, 0.5, z0=LOW - 1, z1=LOW + 3)
        # gilt swans either side of the Swan Step
        p = V(sx * 2.95, 63.25, LAND)
        nk.box((0.9, 0.9, 0.55), p, "marble", bevel=0.08)
        L.swan(L.frame(p + V(0, 0, 0.5), -PI / 2 + sx * 0.5))
        nk.collider_circle(p.x, p.y, 0.6, z0=LAND - 1, z1=LAND + 2.5)
    parts.placed(LAND, L.stall, "swan_step", "Swan Step", 0.0, 62.1, SOUTH, "macarons", c1="velvet_pink",
                 sub="rose macarons upstaging The Toast")
    parts.post_plaque("Vows in the treads expire at dawn.", 5.0, 55.0, LOW, SOUTH - 0.35, 2.2, 0.38)
    parts.post_plaque("Third tread is portrait. Choose a posture.", -3.3, 60.45, LAND, SOUTH + 0.3, 2.4, 0.38)
    # Ribbon Rail: the east flight's rail, a ribbon on every post
    for k in range(5):
        parts.bow((5.0 + k * 1.0, 64.05, MID + 1.0), SOUTH, 1.0)
        parts.bow((4.4 + k * 1.15, 60.95, MID + 1.0), NORTH, 1.0)
    parts.plaque("Retie the ribbon. It was already perfect.", (7.0, 64.02, MID + 0.5), SOUTH, 2.3, 0.34)
    # --- the frontispiece: it closes the axis above the landing and carries the old gate's two inscriptions
    zt = MID + 4.6
    nk.box((9.8, 1.0, zt - LAND + 0.1), (0, 64.4, LAND - 0.1), "marble")
    nk.collider_box(0, 64.4, 9.8, 1.0, z0=LAND - 1, z1=zt + 2)
    for sx in (-1, 1):
        for y in (63.84, 64.96):
            nk.box((0.7, 0.14, zt - (LAND if y < 64 else MID)), (sx * 4.4, y, LAND if y < 64 else MID), "marble")
            nk.box((0.84, 0.2, 0.16), (sx * 4.4, y, zt - 0.3), "gold")
    nk.box((10.3, 1.36, 0.24), (0, 64.4, zt), "marble", bevel=0.05)
    nk.box((10.4, 1.44, 0.06), (0, 64.4, zt + 0.24), "gold")
    gable(-5.0, 5.0, 63.9, 64.9, zt + 0.3, 1.5, "marble")
    L.crown(0, zt + 1.95, 1.3, L.frame((0, 64.4, 0), SOUTH))
    L.star(0, zt + 0.95, 0.42, "neon_gold", L.frame((0, 63.88, 0), SOUTH), points=8)
    L.star(0, zt + 0.95, 0.42, "neon_gold", L.frame((0, 64.92, 0), NORTH), points=8)
    for yaw, y, text, sub, h in ((SOUTH, 63.82, "The Gilded Court", "Adults Only", 1.6),
                                 (NORTH, 64.98, "BOW IF YOU LIKE. A NO STILL GETS THE CROWN.", "", 1.4)):
        M = L.frame((0, y, 0), yaw)
        zc = zt - 1.35
        nk.box((8.7, 0.06, h + 0.3), M @ V(0, 0.02, zc - h / 2 - 0.15), "velvet_red", yaw=yaw)
        nk.tube([M @ V(a, -0.04, b) for a, b in ((-4.35, zc - h / 2 - 0.15), (4.35, zc - h / 2 - 0.15),
                                                 (4.35, zc + h / 2 + 0.15), (-4.35, zc + h / 2 + 0.15))], 0.06, "gold", sides=4, closed=True)
        nk.sign(text, M @ V(0, -0.05, zc), yaw, 8.4, h, style="gold", sub=sub)
        L.lights_on([M @ V(-4.3, -0.12, zc + h / 2 + 0.3), M @ V(4.3, -0.12, zc + h / 2 + 0.3)], 0.4)
    nk.arch(3.0, 1.5, 0.2, 0.16, (0, 64.94, MID), "gold", yaw=NORTH, seg=14)
    nk.box((3.0, 0.05, 1.5), (0, 64.93, MID), "velvet_purple")
    nk.add([(1.5 * math.cos(PI * i / 14), 64.93, MID + 1.5 + 1.5 * math.sin(PI * i / 14)) for i in range(15)],
           [list(range(15))], "velvet_purple")
    L.phoenix(0, MID + 1.7, 1.5, L.frame((0, 64.97, 0), NORTH))
    # a blind arch behind the Swan Step, lit warm
    nk.arch(3.4, 2.3, 0.22, 0.16, (0, 63.86, LAND), "gold", seg=14)
    nk.box((3.4, 0.05, 2.3), (0, 63.87, LAND), "marble_dark")
    nk.add([(1.7 * math.cos(PI * i / 14), 63.87, LAND + 2.3 + 1.7 * math.sin(PI * i / 14)) for i in range(15)],
           [list(range(14, -1, -1))], "marble_dark")
    nk.light((0, 61.2, LAND + 3.6), "#ffd9a8", 1.1, 12)


# ================================================================ 5. THE OATH GALLERY
def gallery():
    zc = MID - 0.4                                   # ceiling
    nk.deck([(19, TY), (35, TY), (35, 77), (19, 77)], MID, "plaza_stone", thick=0.4, side=WALL)
    # front: a door and two barred windows on the lower street
    parts.arch_wall((19, TY + 0.3), (35, TY + 0.3), LOW - 0.2, zc, WALL, 0.6,
                    doors=[(3.4, 2.0, 1.55, 0.95), (8.0, 3.0, 1.9), (12.6, 2.0, 1.55, 0.95)], trim="marble", sill="marble")
    for u in (3.4, 12.6):
        for k in range(5):
            x = 19 + u - 0.8 + k * 0.4
            nk.cyl(0.025, 1.95, (x, TY + 0.3, LOW + 0.95), "gold", seg=5)
        nk.box((1.9, 0.5, 0.04), (19 + u, TY + 0.3, LOW + 0.99), "window_warm")
    nk.arch(3.0, 1.9, 0.24, 0.72, (27, TY + 0.3, LOW), "marble", seg=12, pillars=True)
    parts.face_trim((19, TY), (35, TY), LOW, MID, (0, -1), pil=16.0)
    nk.box((3.3, 0.1, 0.62), (27, TY - 0.08, LOW + 3.52), "marble_dark")
    nk.sign("Gallery horses are resting. Sit kindly.", (27, TY - 0.14, LOW + 3.52), SOUTH, 3.1, 0.5, style="gold")
    for dx in (-2.2, 2.2):
        parts.lantern((27 + dx, TY - 0.3, LOW + 2.5), 0.9)
        nk.box((0.3, 0.3, 0.08), (27 + dx, TY - 0.16, LOW + 2.42), "gold")
    # inside: two rows of piers, a checker floor, a gilt rib under the ceiling
    for x in (23.5, 30.5):
        for y in (63.5, 68.5, 73.5):
            nk.box((0.62, 0.62, zc - LOW), (x, y, LOW), "marble", bevel=0.06)
            nk.box((0.8, 0.8, 0.16), (x, y, LOW), "marble_dark")
            nk.box((0.84, 0.84, 0.18), (x, y, zc - 0.18), "gold")
            nk.collider_box(x, y, 0.7, 0.7, z0=LOW - 1, z1=zc)
        nk.box((0.3, 15.0, 0.2), (x, 68.5, zc - 0.2), "marble")
    for y in (63.5, 68.5, 73.5):
        nk.box((15.6, 0.26, 0.16), (27, y, zc - 0.16), "marble")
    for x, y in ((27, 66), (27, 71), (21.2, 68.5), (33, 66)):
        parts.lantern((x, y, zc - 1.05), 1.0)
        nk.cyl(0.015, 0.2, (x, y, zc - 0.2), "gold", seg=4)
    nk.light((27, 64.5, LOW + 2.6), "#ffcf8a", 1.2, 11)
    nk.light((23, 72, LOW + 2.6), "#ffb86a", 1.1, 11)
    nk.light((32, 71, LOW + 2.6), "#ffcf8a", 1.0, 10)
    # 15 Tall Saddle: a horse on a high plinth with a mounting step
    horse_at(21.3, 62.4, 0.35, 0.85, "velvet_purple", tall=True)
    nk.box((0.7, 0.5, 0.3), (22.6, 61.3, LOW), "marble")
    nk.box((0.7, 0.5, 0.6), (22.6, 61.8, LOW), "marble")
    # two more resting horses down the west aisle
    horse_at(21.2, 66.3, 0.2, 0.3, "velvet_red")
    # 20 Horse Off Duty: the one that waits, blanket folded on the rail of its stall
    horse_at(21.4, 74.4, -0.3, 0.25, "cloth_white")
    for a, b in (((19.6, 72.6), (23.0, 72.6)), ((23.0, 72.6), (23.0, 76.4))):
        nk.rail([(a[0], a[1], LOW), (b[0], b[1], LOW)], 0.95, "wood_dark", "gold", spacing=1.1, collide=True)
    nk.box((0.7, 0.24, 0.3), (22.0, 72.6, LOW + 0.95), "velvet_red", bevel=0.05)
    parts.plaque("She walks. This horse is waiting.", (21.3, 72.5, LOW + 0.55), SOUTH, 2.2, 0.34)
    # 16 Rib Mirror: three tall glasses on the east wall, one of them covered
    for k, y in enumerate((62.5, 65.5, 68.5)):
        nk.box((0.06, 1.3, 2.5), (34.95, y, LOW + 0.35), "chrome")
        nk.tube([(34.9, y + a, LOW + b) for a, b in ((-0.68, 0.33), (0.68, 0.33), (0.68, 2.87), (-0.68, 2.87))], 0.05, "gold", sides=4, closed=True)
        L.crown(0, LOW + 3.0, 0.4, L.frame((34.9, y, 0), WEST))
        if k == 1:
            quad2((34.84, y - 0.72, LOW + 2.9), (34.84, y + 0.72, LOW + 2.9), (34.8, y + 0.6, LOW + 1.25), (34.8, y - 0.66, LOW + 1.0), "velvet_purple")
    parts.plaque("Covered lens, kept picture.", (34.92, 70.6, LOW + 1.6), WEST, 1.8, 0.34)
    # 17 Wax Table: the seal of the small oath
    tx, ty = 25.6, 76.2
    nk.box((1.9, 0.9, 0.08), (tx, ty, LOW + 0.78), "wood_dark", bevel=0.02)
    for dx in (-0.8, 0.8):
        for dy in (-0.33, 0.33):
            nk.cyl(0.05, 0.78, (tx + dx, ty + dy, LOW), "wood_dark", seg=6)
    nk.box((0.5, 0.36, 0.012), (tx - 0.3, ty, LOW + 0.862), "cloth_white", yaw=0.2)
    nk.cyl(0.07, 0.02, (tx - 0.2, ty - 0.05, LOW + 0.875), "candy_red", seg=10)
    nk.cyl(0.035, 0.16, (tx + 0.25, ty + 0.1, LOW + 0.86), "gold", seg=8, r2=0.05)
    nk.cyl(0.03, 0.22, (tx + 0.7, ty - 0.15, LOW + 0.86), "candy_white", seg=6)
    L.ico((tx + 0.7, ty - 0.15, LOW + 1.12), 0.035, "bulb")
    nk.collider_box(tx, ty, 2.0, 1.0, z0=LOW - 1, z1=LOW + 2)
    parts.plaque("Stamps are yeses. Wet ink stays honest.", (25.6, 76.93, LOW + 1.75), SOUTH, 2.5, 0.34)
    # 18 Lost Mitten: under glass, left on purpose
    mx, my = 29.0, 61.6
    nk.box((0.6, 0.6, 1.0), (mx, my, LOW), "marble", bevel=0.05)
    nk.box((0.5, 0.5, 0.5), (mx, my, LOW + 1.0), "glass")
    L.ico((mx, my, LOW + 1.12), 0.09, "plush_pink", scale=(1.0, 0.7, 1.3))
    L.ico((mx + 0.07, my, LOW + 1.08), 0.04, "plush_pink")
    nk.collider_circle(mx, my, 0.45, z0=LOW - 1, z1=LOW + 2)
    parts.post_plaque("No portrait without the mitten's yes.", mx + 1.0, my - 0.2, LOW, SOUTH + 0.3, 2.1, 0.34)
    # 19 Dip Bench and a second seat under the mirrors
    nk.put("bench", 33.9, 64.0, WEST, ref=LOW + 0.2)
    nk.put("bench", 29.4, 76.35, SOUTH, ref=LOW + 0.2)
    nk.put("candelabra", 27.6, 76.4, ref=LOW + 0.2)
    nk.put("candelabra", 19.6, 60.2, ref=LOW + 0.2)
    nk.put("flower_urn", 34.3, 60.3, ref=LOW + 0.2)
    # the stair well up to the carousel terrace ("unload on the rampart side")
    nk.stairs((33.5, 77.2, LOW), (33.5, 84.0, MID), 3.0, "marble", side=WALL)
    rail([(31.85, 84.0), (31.85, 76.85), (35.15, 76.85), (35.15, 84.0)], MID)
    nk.light((33.5, 79.5, LOW + 3.0), "#ffc477", 0.8, 9)


def horse_at(x, y, yaw, plinth, saddle, tall=False):
    """A carousel horse at rest in the gallery, on a marble plinth."""
    nk.box((2.5, 1.0, plinth), (x, y, LOW), "marble", yaw=yaw + PI / 2, bevel=0.05)
    nk.box((2.6, 1.1, 0.06), (x, y, LOW + plinth), "gold", yaw=yaw + PI / 2)
    M = Matrix.Translation((x, y, LOW + plinth + 0.98)) @ Matrix.Rotation(yaw + PI / 2, 4, "Z")
    L.horse(M, saddle, group=None)
    if tall:   # the tall saddle: a high cantle and pommel in gold
        for dx, hh in ((-0.26, 0.55), (0.2, 0.36)):
            nk.box((0.08, 0.36, hh), M @ V(dx, 0, 0.28), "gold", yaw=yaw + PI / 2, bevel=0.03)
    nk.collider_box(x, y, 2.6, 1.2, yaw + PI / 2, z0=LOW - 1, z1=LOW + 3)


# ================================================================ 6. THE UPPER COURT
def carousel(cap):
    parts.take_to(cap, (24, 92, 10.5), (24, 92), CAR, 0.0, MID, skip_kinds=("PATH", "LIGHT", "PROP"))
    cx, cy = CAR
    nk.light((cx, cy, MID + 4.4), "#ffbd6a", 1.8, 18)
    nk.light((cx - 10.5, cy, MID + 5.0), "#ff9ad0", 0.8, 11)
    # the queue is a wedding aisle: gilt hoops and velvet rope from Charm Court to the gate
    for x in (11.2, 13.6):
        nk.arch(2.3, 2.1, 0.09, 0.09, (x, cy, MID), "gold", yaw=EAST, seg=12)
        for sy in (-1, 1):
            nk.prop("vine_hang", (x, cy + sy * 1.2, MID + 2.9), EAST, 0.8)
            nk.collider_circle(x, cy + sy * 1.2, 0.12, z0=MID - 1, z1=MID + 3)
    for sy in (-1, 1):
        pts = [(10.2 + k * 1.7, cy + sy * 1.55) for k in range(4)]
        for x, y in pts:
            nk.put("rope_post", x, y)
        for a, b in zip(pts, pts[1:]):
            nk.tube(L.catenary((a[0], a[1], MID + 0.95), (b[0], b[1], MID + 0.95), 0.16, 8), 0.035, "velvet_red", sides=5)
        nk.collider_box(12.75, cy + sy * 1.55, 5.3, 0.25, z0=MID - 1, z1=MID + 1.6)
    parts.post_plaque("A hand on the pole is a question.", 9.9, cy - 2.3, MID, WEST, 2.0, 0.36)
    parts.post_plaque("Palms up. Fists closed. The horse takes both.", 21.0, 79.2, MID, NORTH - 0.5, 2.6, 0.36)
    nk.mark("PHOTO", "court_carousel", (15.4, 72.4, MID), math.atan2(cx - 15.4, -(cy - 72.4)))


def charm(cap):
    """Charm Court: the stage of the Changing of the Charm between the Paired Steps, both mascots at their foot."""
    cap.take((-10.4, 10.4, 103.2, 111.2), (0, 88.0 - 110.4, MID), skip_kinds=("PATH", "LIGHT"))
    nk.mark("SHOW", "changing", (0, 74.5, MID), NORTH)
    nk.light((0, 84.0, MID + 5.5), "#ffe0b0", 1.8, 16)
    nk.light((0, 73, MID + 6.5), "#ffd39a", 1.5, 18)
    for sx in (-1, 1):
        nk.stairs((sx * 12, 82, MID), (sx * 12, 88, TOP), 4.0, "marble", side="marble", cheek="marble", cheek_h=0.95)
        parts.pier(sx * 9.85, 81.6, MID, h=1.7, w=0.7, lamp=1.1)
        nk.collider_circle(sx * 9.85, 81.6, 0.5, z0=MID - 1, z1=MID + 3)
    parts.pier(-14.15, 81.6, MID, h=1.7, w=0.7, lamp=1.1)
    nk.collider_circle(-14.15, 81.6, 0.5, z0=MID - 1, z1=MID + 3)
    parts.placed(MID, L.board, -6.6, 80.2, 0.2, "Changing of the Charm", "castle steps · three volunteers · try not to preen", w=3.2)
    parts.placed(MID, L.board, 6.6, 80.2, -0.2, "LOOK UP. THE TURRETS ARE PREENING.", "", w=3.2)
    parts.post_plaque("Out-of-rank bows are still legal.", -9.4, 78.6, MID, SOUTH + 0.4, 2.0, 0.36)
    parts.post_plaque("Two lamps bow before the first gold.", 9.5, 81.0, MID, SOUTH - 0.2, 2.1, 0.36)
    # the knight holds the right-hand steps
    kx, ky = 14.2, 77.6
    nk.mark("MASCOT", "knight", (kx, ky, MID), -0.5, zone="court")
    nk.disc(2.7, (kx, ky, MID + 0.046), "marble_dark")
    nk.disc(2.55, (kx, ky, MID + 0.05), "marble")
    nk.disc(2.7, (kx, ky, MID + 0.054), "gold", inner=2.58)
    nk.disc(1.5, (kx, ky, MID + 0.054), "gold", inner=1.42)
    nk.light((kx, ky, MID + 4.5), "#ffd9a8", 1.0, 11)
    parts.placed(MID, L.lectern, "court", 6.6, 67.2, 0.7)
    parts.placed(MID, L.board, -11.6, 66.9, 0.5, "CAPES SWISH. EXPLANATIONS DON'T.", w=2.9)
    parts.placed(MID, L.board, 11.6, 66.9, -0.5, "MARBLE FLIRTS. IT'S SLIPPERY.", "SURE STEPS. THE MARBLE KEEPS SCORE.", w=2.9)
    nk.mark("PHOTO", "court", (0, 70.0, MID), NORTH)
    # the bastion of the Unlit Box (see nooks()) carries the knight's poster on its court face
    framed("poster_knight", (18.0, 80.93, MID + 2.4), SOUTH, 2.8, 4.0)
    parts.face_trim((14, 81), (22, 81), MID, BOX, (0, -1), pil=8.0)
    parts.face_trim((22, 81), (22, 88), MID, BOX, (1, 0), pil=7.0)
    # the face of the rampart either side
    parts.face_trim((-44, 88), (-14, 88), MID, TOP, (0, -1), pil=5.0)
    parts.face_trim((22, 88), (44, 88), MID, TOP, (0, -1), pil=4.4)


def west_court(cap):
    # --- the throne, its drapes against the rampart
    parts.take_to(cap, (-34.3, -21.5, 87.4, 100.6), (-29, 94), (-28.0, 83.45), -PI / 2, MID, skip_kinds=("PATH", "LIGHT"))
    nk.light((-28, 79.5, MID + 6), "#ffc477", 1.6, 15)
    nk.light((-28, 85.5, MID + 7.5), "#b98aff", 0.9, 11)
    # --- the Guild Dais: the valkyrie's medallion at the left-hand steps, the winged sword behind her
    yaw = 0.45
    plinth = V(-18.2, 84.4, 0)
    p_new = plinth + L.face_vec(yaw) * 6.4
    parts.take_to(cap, (-20.3, 105.65, 7.7), (-18.5, 103.0), (p_new.x, p_new.y), yaw - 0.6, MID, skip_kinds=("PATH", "LIGHT"))
    nk.light((p_new.x, p_new.y, MID + 4.5), "#ffd9a8", 1.0, 12)
    # --- the Armoury Atelier: two houses under the rampart, left of the steps
    x = -43.4
    for n in ("townhouse_rose", "townhouse_mint"):
        w, d, _ = nk.lt_size(n)
        nk.lt(n, x + w / 2, 79.0 + d / 2, SOUTH, z=MID, plinth=WALL)
        x += w
    parts.placed(MID, L.dress_shop, "armoury", "Armoury Atelier", -38.83, 78.97, SOUTH, "armour", accent="velvet_red",
                 sub="arm the outfit. start a rumor.", counters=((-2.5, 2.2), (2.5, 2.2)), sign_z=3.4, sign_w=3.7, sign_out=0.85)
    # --- the south-west terrace over the lower street: a fountain, seats, the passport board
    parts.placed(MID, L.fountain, -20.5, 64.4)
    for sx in (-1, 1):
        parts.placed(MID, L.adults_banner, -39.6, 72 + sx * 2.75, EAST, h=6.6, cloth="velvet_purple")
        parts.placed(MID, L.adults_banner, 39.6, 72 + sx * 2.75, WEST, h=6.6, cloth="velvet_purple",
                     text="THE BANNER ISN'T DECOR. IT'S CODE.", sub="and the law, in the same ink")
    # --- the back stair from the lower street
    nk.stairs((-32.5, 59.0, LOW), (-32.5, 66.0, MID), 3.0, "marble", side=WALL)
    rail([(-36.0, 59.18), (-34.15, 59.18), (-34.15, 66.0)], MID)
    rail([(-30.85, 66.0), (-30.85, 59.18), (-4.3, 59.18)], MID)
    rail([(4.3, 59.18), (38.2, 59.18)], MID)
    nk.light((-32.5, 62, LOW + 4.5), "#ffc477", 0.8, 9)


def east_court():
    nk.lt("townhouse_mint", 40.6, 79.0 + nk.lt_size("townhouse_mint")[1] / 2, SOUTH, z=MID, plinth=WALL)
    nk.lt("townhouse_rose", 40.6, 68.4 - nk.lt_size("townhouse_rose")[1] / 2, NORTH, z=MID, plinth=WALL)
    # 12 The Wrong Bench: by the Circuit postern, turned to face the Needle
    yaw = math.atan2(-37.4, -(98 - 77.4))
    nk.put("bench", 37.4, 77.4, yaw)
    parts.post_plaque("East bench faces home. Bass is a rumour.", 36.2, 79.3, MID, yaw, 2.3, 0.36)
    nk.put("tree_blossom", 36.6, 86.2, 0, 1.0)
    nk.put("flower_urn", 36.3, 75.9)
    nk.put("topiary_cone", 37.3, 61.0)
    nk.put("topiary_ball", 37.3, 63.2)
    nk.put("topiary_cone", 37.3, 65.4)
    nk.put("bench", 37.2, 67.4, WEST + 0.0)


# ================================================================ 7. THE RAMPART
def rampart():
    # the keep closes the axis; the Needle of Astraea rises off it with its one long red ribbon
    nk.lt("tower_keep_royal", 0, 98.0, SOUTH, 1.0, z=TOP, plinth=None, vis="sky", occlude=True)
    g = nk.sky()
    kz = TOP + nk.lt_size("tower_keep_royal")[2]
    nk.cyl(0.42, 15.0, (0, 98, kz - 1.5), "candy_white", seg=8, r2=0.1, group=g)
    nk.sphere(0.5, (0, 98, kz + 13.9), "gold", seg=10, rings=6, group=g)
    nk.cyl(0.22, 2.2, (0, 98, kz + 14.2), "gold", seg=6, r2=0.0, group=g)
    rib = [V(0.2 + 1.9 * k + 0.5 * math.sin(k * 1.3), 98 - 0.9 * k + 0.6 * math.sin(k * 0.9), kz + 12.6 - 0.75 * k - 0.4 * math.sin(k * 1.7)) for k in range(9)]
    v, f = [], []
    for k, p in enumerate(rib):
        v += [p + V(0, 0, 0.35), p - V(0, 0, 0.35)]
    for k in range(8):
        f += [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2], [2 * k + 2, 2 * k + 3, 2 * k + 1, 2 * k]]
    nk.add(v, f, "candy_red", g)
    nk.sky(False)
    for sx in (-1, 1):
        w, d, _ = nk.lt_size("townhouse_mint")
        nk.lt("townhouse_mint", sx * (5.95 + w / 2), 94.4 + d / 2, SOUTH, z=TOP, plinth=None)
    # battlements over the court; five crenels of the west run are the Land Notches
    for a, b in (((-43.6, 88.25), (-14.3, 88.25)), ((22.2, 88.25), (43.6, 88.25))):
        parts.crenels(a, b, TOP)
    rail([(-9.8, 88.2), (9.8, 88.2)], TOP)
    for sx in (-1, 1):
        parts.pier(sx * 9.9, 88.3, TOP, h=1.3, w=0.6, lamp=1.1)
        parts.pier(sx * 14.2, 88.3, TOP, h=1.3, w=0.6, lamp=1.1) if sx < 0 else None
    for k, name in enumerate(("Hexwood", "Revue", "Promise", "Lagoon", "Circuit")):
        x = -31.0 + k * 3.4
        nk.box((1.5, 0.05, 0.3), (x, 88.5, TOP + 0.55), "marble_dark")
        nk.sign(name, (x, 88.53, TOP + 0.7), NORTH, 1.4, 0.26, style="gold")
    # the corner turrets
    for sx in (-1, 1):
        x, y = sx * 40.2, 100.2
        nk.cyl(3.9, 10.5, (x, y, TOP - 0.5), WALL, seg=14)
        nk.cyl(4.3, 0.6, (x, y, TOP + 10.0), "marble", seg=14)
        nk.cyl(4.6, 5.2, (x, y, TOP + 10.6), "roof_blue", seg=14, r2=0.12)
        nk.sphere(0.3, (x, y, TOP + 15.9), "gold", seg=8, rings=5)
        for a in (-2.2, -1.57, -0.9):
            ax_, ay_ = x + 3.92 * math.cos(a), y + 3.92 * math.sin(a)
            nk.box((0.5, 0.12, 1.3), (ax_, ay_, TOP + 5.2), "window_warm", yaw=math.atan2(ax_ - x, -(ay_ - y)))
        nk.collider_circle(x, y, 4.0)
        nk.occluder((x - 3.2, y), (x + 3.2, y), TOP - 1, TOP + 10)
    # 14 Mortar Rope: hooded gold tubes on the north lip, behind a velvet rope
    for k in range(6):
        x = 23.5 + k * 1.9
        nk.cyl(0.2, 1.1, (x, 96.6, BANK), "gold", seg=8, rot=(-0.22, 0, 0))
        nk.cyl(0.26, 0.14, (x, 96.6, BANK), "marble_dark", seg=8)
        nk.cyl(0.27, 0.3, (x, 96.84, BANK + 1.06), "velvet_purple", seg=8, r2=0.05, rot=(-0.22, 0, 0))
    pts = [(22.2 + k * 2.4, 95.3) for k in range(6)]
    for x, y in pts:
        nk.put("rope_post", x, y)
    for a, b in zip(pts, pts[1:]):
        nk.tube(L.catenary((a[0], a[1], TOP + 0.95), (b[0], b[1], TOP + 0.95), 0.2, 8), 0.035, "velvet_red", sides=5)
    parts.post_plaque("Rockets answer a queen who sends none.", 21.6, 94.7, TOP, SOUTH, 2.3, 0.36)
    parts.post_plaque("Astraea's Needle. Eyes up. Rope stays.", 6.6, 90.2, TOP, SOUTH - 0.3, 2.3, 0.36)
    # Fountain Cups, on the rampart, aimed down at the Promise
    parts.placed(TOP, L.stall, "fountain_cups", "Fountain Cups", -18.0, 91.6, SOUTH, "cups", c1="velvet_purple",
                 sub="violet lemonade or a scheming bergamot")
    parts.post_plaque("Larger half loses on purpose. Let her.", -21.0, 89.4, TOP, SOUTH, 2.2, 0.36)
    # 10 The Gold Throat: a speaking tube from the battlements down to the stage
    nk.tube([(8.6, 88.6, TOP + 0.2), (8.6, 88.6, TOP + 1.25), (8.6, 88.3, TOP + 1.45), (8.6, 88.0, TOP + 1.4)], 0.06, "gold", sides=8)
    nk.cyl(0.07, 0.3, (8.6, 88.0, TOP + 1.4), "gold", seg=10, r2=0.2, rot=(PI / 2, 0, 0))
    nk.tube([(8.6, 88.6, TOP + 0.2), (8.6, 87.9, TOP + 0.1), (8.6, 87.9, MID + 2.0)], 0.04, "gold", sides=6)
    # planting on the bank under the curtain wall
    for sx in (-1, 1):
        nk.row("hedge", [(sx * 12.5, 95.7), (sx * 36.0, 95.7)], 2.0, yaw=0.0)
        for k, x in enumerate((14.5, 19.5, 24.5, 29.5, 34.5)):
            if sx > 0 and 22 < x < 35:
                continue
            nk.put("tree_blossom" if k % 2 else "tree_pine", sx * x, 99.4 + (k % 2) * 1.2, R.uniform(0, TAU), 1.15 + 0.2 * (k % 2))
        nk.put("tree_pine", sx * 33.0, 101.6, 0.4, 1.4)
        for x in (16.5, 27.0, 36.0):
            nk.put("bush_rose", sx * x, 97.2, R.uniform(0, TAU), 1.1)
            nk.put("flowerbed", sx * (x + 3.0), 96.9, 0.0, 1.0)


# ================================================================ 8. THE TWO NOOKS
def nooks():
    # ---- POSTERN POCKET: one turn before the door into the wood
    H = 3.4
    nk.wall([(-43.6, 68.5), (-37.55, 68.5)], H, WALL, 0.5, cap="marble", z=MID)
    nk.wall([(-36.0, 68.75), (-36.0, 60.3)], H, WALL, 0.5, cap="marble", z=MID)
    nk.wall([(-35.75, 60.3), (-43.6, 60.3)], H, WALL, 0.5, cap="marble", z=MID)
    # the ribbon curtain across the crack
    nk.tube([(-37.6, 68.5, MID + 2.55), (-36.0, 68.5, MID + 2.55)], 0.03, "gold", sides=6)
    for k in range(7):
        x = -37.45 + k * 0.22
        ln = 2.2 + 0.12 * math.sin(k * 2.1)
        quad2(V(x - 0.085, 68.5, MID + 2.53), V(x + 0.085, 68.5, MID + 2.53), V(x + 0.085, 68.5 + 0.05 * math.sin(k), MID + 2.53 - ln),
              V(x - 0.085, 68.5 + 0.05 * math.sin(k), MID + 2.53 - ln), "velvet_red" if k % 3 else "blossom_pink")
    parts.bow((-37.6, 68.42, MID + 2.5), NORTH, 1.3)
    parts.plaque("West crack leaks carnival. Hold the vow.", (-40.6, 68.78, MID + 1.7), NORTH, 2.6, 0.36)
    parts.post_plaque("One guest. The Pocket remembers.", -35.2, 69.6, MID, NORTH - 0.6, 2.0, 0.36)
    nk.put("rope_post", -36.3, 69.3)
    # the park wall here is the Pocket's own: thinner around a murder-slit that looks onto the Wheel
    zb, zt = 6.5, 17.2
    for y0, y1, th in ((60.0, 63.2, 0.8), (65.6, 68.9, 0.8)):
        nk._wall_seg((-44, y0, 0), (-44, y1, 0), th, zb, zb, zt, zt, WALL)
    for y0, y1, za, zc_ in ((63.2, 64.05, zb, zt), (64.75, 65.6, zb, zt), (64.05, 64.75, zb, MID + 0.75), (64.05, 64.75, MID + 2.5, zt)):
        nk._wall_seg((-43.85, y0, 0), (-43.85, y1, 0), 0.4, za, za, zc_, zc_, WALL)
    nk._wall_seg((-44, 60.0, 0), (-44, 68.9, 0), 0.96, zt, zt, zt + 0.12, zt + 0.12, "marble")
    nk.collider_box(-44, 64.45, 0.8, 8.9, z0=zb - 1, z1=zt)
    nk.occluder((-44, 60.0), (-44, 63.2), zb, zt)
    nk.occluder((-44, 65.6), (-44, 68.9), zb, zt)
    nk.tube([(-43.64, 64.05, MID + 0.75), (-43.64, 64.75, MID + 0.75), (-43.64, 64.75, MID + 2.5), (-43.64, 64.05, MID + 2.5)], 0.035, "gold", sides=4, closed=True)
    # inside: ivy, roses, the red cushion on its stool, one candle
    for y in (61.6, 66.9):
        nk.prop("ivy_wall", (-43.55, y, MID), EAST, 1.2)
    for x in (-42.2, -39.8, -37.6):
        nk.prop("ivy_wall", (x, 60.6, MID), NORTH, 1.15)
    nk.prop("ivy_wall", (-36.3, 63.0, MID), WEST, 1.1)
    nk.prop("ivy_wall", (-41.5, 68.2, MID), SOUTH, 1.1)
    for x, y in ((-42.7, 61.4), (-36.9, 61.3), (-42.8, 67.5)):
        nk.put("bush_rose", x, y, R.uniform(0, TAU), 1.0)
    nk.put("flowerbed", -42.6, 65.9, EAST)
    nk.put("fern", -36.8, 65.6)
    nk.cyl(0.26, 0.42, (-42.3, 63.3, MID), "marble", seg=10)
    nk.cyl(0.25, 0.12, (-42.3, 63.3, MID + 0.42), "velvet_red", seg=10)
    nk.put("candelabra", -37.0, 67.4)
    nk.light((-39.8, 64.4, MID + 2.4), "#ffb0d0", 0.8, 8)
    nk.emitter("fireflies", (-39.8, 64.4, MID + 1.3), radius=3.2)
    nk.date_spot("postern_pocket", (-39.9, 64.1), NORTH, mascot="valkyrie", name="Postern Pocket", style="bench")
    # ---- THE UNLIT BOX: a dark theatre box over the Paired Steps, up a narrow stair off the rampart
    nk.stairs((16.2, 90.8, TOP), (16.2, 88.0, BOX), 1.6, "marble_dark", side=WALL, cheek="marble", cheek_h=0.9)
    parapet([(15.25, 87.8), (14.2, 87.8), (14.2, 81.2), (21.8, 81.2), (21.8, 87.8), (17.15, 87.8)], BOX, h=1.0)
    for x, y in ((14.2, 81.2), (21.8, 81.2), (14.2, 87.8), (21.8, 87.8)):
        nk.box((0.5, 0.5, 1.25), (x, y, BOX), "marble", bevel=0.05)
        nk.sphere(0.2, (x, y, BOX + 1.4), "gold", seg=8, rings=5)
    # heavy drapes close the back and the sides; the front looks down on the stage
    Mb = L.frame((21.55, 84.5, BOX), EAST)
    L.curtain(-3.2, 3.2, 0.0, 0.0, 4.4, "velvet_purple", folds=9, amp=0.12, M=Mb)
    for x in (-3.25, 3.25):
        nk.cyl(0.07, 4.6, Mb @ V(x, 0.05, 0), "gold", seg=6)
    nk.box((6.7, 0.2, 0.16), Mb @ V(0, 0.05, 4.4), "gold", yaw=EAST)
    quad2(V(15.25, 91.0, TOP + 0.95), V(15.25, 91.0, TOP + 0.87), V(16.7, 91.5, TOP + 0.5), V(16.7, 91.5, TOP + 0.58), "velvet_red")
    nk.put("rope_post", 15.2, 91.0)
    nk.put("rope_post", 17.2, 91.0)
    parts.post_plaque("Unlit on purpose. Gold dust tells.", 18.2, 90.6, TOP, NORTH, 2.1, 0.36)
    for k in range(14):   # gold dust on the rail
        L.ico((14.2 + R.uniform(-0.1, 0.1), 81.8 + k * 0.42, BOX + 1.13), R.uniform(0.012, 0.03), "neon_gold")
    nk.put("flower_urn", 21.0, 82.0)
    nk.put("candelabra", 21.0, 87.0)
    nk.date_spot("unlit_box", (18.5, 84.2, BOX), -2.0, mascot="knight", name="The Unlit Box", style="balcony")


# ================================================================ 9. THE GARDENS AT THE ENDS OF THE STREET
def gardens():
    # west: the Kneel Garden, with the pale plinth where she chose the ground (4 Kneel Scuff)
    nk.box((1.9, 1.9, 0.3), (-39.5, 53.0, LOW - 0.05), "marble", bevel=0.05)
    nk.box((1.5, 1.5, 0.5), (-39.5, 53.0, LOW + 0.25), "candy_white", bevel=0.08)
    nk.disc(0.55, (-39.5, 53.0, LOW + 0.76), "cloth_white", seg=16)
    nk.torus(0.62, 0.03, (-39.5, 53.0, LOW + 0.76), "gold", seg=20, sides=4)
    nk.collider_circle(-39.5, 53.0, 1.2, z0=LOW - 1, z1=LOW + 2)
    parts.post_plaque("Kneel-shine marks where she chose the ground.", -37.4, 54.9, LOW, EAST - 0.3, 2.5, 0.36)
    nk.put("tree_oak", -40.5, 46.2, 0.5, 1.35)
    nk.put("tree_blossom", -37.0, 48.2, 1.2, 1.1)
    nk.put("tree_willow", -41.6, 57.0, 0.0, 1.0)
    nk.put("bench", -37.3, 57.4, SOUTH)
    nk.light((-39.5, 53, LOW + 3.4), "#ffd9a8", 0.8, 9)
    nk.emitter("fireflies", (-39.5, 51, LOW + 1.6), radius=5)
    nk.scatter([("bush_rose", 2), "bush_flower", ("fern", 2), "grass_tuft", "flowerbed"], 16, (-43.2, -35.6, 41.5, 58.4), seed=3,
               keep=lambda x, y: (x + 39.5) ** 2 + (y - 53) ** 2 > 5 and not (-38.5 < x and 52 < y < 56), gap=1.5)
    # east: the Cup Garden, a fountain between rose hoops
    parts.placed(LOW, L.fountain, 40.0, 50.6)
    nk.put("tree_blossom", 41.0, 44.6, 0.3, 1.25)
    nk.put("tree_maple", 38.2, 57.4, 0.0, 0.95)
    nk.put("rose_arch", 38.2, 53.0, EAST)
    nk.put("bench", 42.4, 55.4, WEST)
    nk.light((40, 51, LOW + 3.6), "#ffb0d0", 0.8, 9)
    nk.scatter([("bush_rose", 2), "bush_flower", ("fern", 2), "grass_tuft", "flowerbed"], 14, (36.8, 43.2, 41.5, 58.4), seed=5,
               keep=lambda x, y: (x - 40) ** 2 + (y - 50.6) ** 2 > 10 and not (x < 39.5 and 51.5 < y < 54.5), gap=1.5)


# ================================================================ 10. THE LAND'S EDGE AND THE SKYLINE
def walls():
    H = 8.0
    nk.rim(H, seams=False)                             # the outer wall on the park's north edge
    for run in ([(-44, 40), (-34, 40)], [(34, 40), (44, 40)], [(-44, 40), (-44, 60.0)], [(-44, 75.4), (-44, 104)],
                [(44, 40), (44, 68.6)], [(44, 75.4), (44, 104)]):
        nk.wall(run, H, WALL, 0.8, cap="marble", step=4.0)
    for x, y in ((-44, 68.6), (-44, 75.4), (44, 68.6), (44, 75.4)):
        z = MID
        nk.box((1.4, 1.4, 7.0), (x, y, z - 0.8), WALL, bevel=0.08)
        nk.box((1.6, 1.6, 0.2), (x, y, z + 6.2), "gold", bevel=0.04)
        parts.lantern((x, y, z + 6.4), 1.5)
        nk.collider_circle(x, y, 0.9)
    nk.light((-43, 72, MID + 5.0), "#ffc477", 0.9, 12)
    nk.light((43, 72, MID + 5.0), "#ffc477", 0.9, 12)
    # 11 The West Crack: the Hexwood postern's iron leaf, ajar on a short chain
    M = L.frame((-43.9, 75.0, MID), WEST + 1.15)
    for k in range(9):
        nk.cyl(0.03, 2.9, M @ V(-0.2 - k * 0.3, 0, 0.1), "iron", seg=5)
        L.ico(M @ V(-0.2 - k * 0.3, 0, 3.08), 0.05, "gold")
    for zz in (0.25, 1.5, 2.8):
        nk.tube([M @ V(-0.05, 0, zz), M @ V(-2.75, 0, zz)], 0.035, "iron", sides=4)
    nk.tube(L.catenary(M @ V(-2.7, 0, 1.4), V(-43.4, 71.9, MID + 1.3), 0.35, 8), 0.025, "gold", sides=4)
    nk.cyl(0.07, 1.4, (-43.4, 71.9, MID), "iron", seg=6)
    # skyline: the royal castle on its crag outside the wall
    g = nk.sky()
    nk.cyl(32, 20, (0, 128, -6), WALL, seg=9, r2=15, group=g)
    nk.cyl(18, 14, (-26, 122, -6), WALL, seg=7, r2=6, group=g)
    nk.cyl(20, 16, (27, 124, -6), WALL, seg=7, r2=7, group=g)
    nk.sky(False)
    nk.lt("castle_royal", 0, 128, 0, 1.0, z=13.5, plinth=None, collide=False, vis="sky")


# ================================================================ 11. DRESSING
def dressing(row):
    # --- lantern piers on the terrace edge: they light the lower street and the upper court at once
    for x in (-28, -20, -12, 12, 20):
        parts.pier(x, 59.5, MID, h=1.45, w=0.62, lamp=1.15)
        nk.collider_circle(x, 59.5, 0.45, z0=MID - 1, z1=MID + 3)
    for x in (-24, -16, 8, 16):
        nk.box((0.6, 0.6, 0.5), (x, 59.5, MID), "marble", bevel=0.05)
        urn(x, 59.5, MID + 0.5, 1.0)
        nk.collider_circle(x, 59.5, 0.42, z0=MID - 1, z1=MID + 3)
    # --- lamps (about every 8 m of street)
    for x, y in ((-9.5, 52.3), (-17.5, 52.3), (-25.5, 52.3), (-32.0, 53.2), (9.5, 52.3), (17.5, 52.3), (25.5, 52.3), (33.2, 53.2),
                 (-25.0, 58.3), (22.2, 58.3), (31.8, 58.3),
                 (-9.6, 68.5), (9.6, 73.5), (-9.6, 75.0), (-22.0, 70.2), (-30.0, 68.6), (-33.0, 76.2), (-21.5, 76.6),
                 (22.6, 79.6), (30.0, 80.6), (36.9, 69.0), (36.9, 75.2), (10.5, 61.6), (-12.5, 62.0),
                 (-26.0, 89.2), (-36.0, 89.2), (26.0, 89.2), (36.0, 89.2), (-6.4, 89.3), (6.4, 89.3), (-22.5, 94.6), (30.5, 89.2)):
        nk.put("lamp", x, y)
    # --- seats (about every 15 m)
    for x, y, yaw in ((-20.0, 52.1, NORTH), (22.0, 52.1, NORTH), (-6.6, 52.4, NORTH), (30.4, 58.3, SOUTH),
                      (-16.0, 61.2, NORTH), (-25.5, 61.2, NORTH), (-10.7, 71.5, EAST), (10.7, 70.6, WEST),
                      (-2.6, 65.7, NORTH), (2.6, 65.7, NORTH), (-31.0, 75.9, SOUTH), (24.6, 80.2, SOUTH),
                      (-28.0, 94.3, SOUTH), (-38.0, 94.3, SOUTH), (14.0, 94.3, SOUTH), (38.0, 94.3, SOUTH), (-9.2, 89.6, NORTH), (26.5, 89.3, NORTH)):
        nk.put("bench", x, y, yaw)
    # --- planters and urns at eye level
    for x, y in ((-12.0, 52.2), (12.2, 52.2), (-28.6, 52.2), (28.2, 52.2), (-5.2, 53.0), (5.2, 53.0),
                 (-9.4, 65.4), (9.4, 65.4), (-9.4, 80.6), (-23.6, 61.0), (-13.2, 61.0), (-29.6, 66.8), (-22.6, 77.2), (-33.4, 77.4),
                 (36.4, 80.8), (22.0, 88.9 + 0.6), (-16.0, 89.5), (-34.0, 89.4), (34.0, 89.4), (11.0, 93.6), (-11.0, 93.6)):
        nk.put("flower_urn" if (int(abs(x)) + int(y)) % 2 else "planter", x, y)
    for x, y, s in ((-13.0, 73.6, 0.9), (-28.4, 62.4, 1.0)):
        nk.put("tree_blossom", x, y, R.uniform(0, TAU), s)
    for x in (-40, -30, 29, 40):
        nk.put("topiary_cone", x, 94.2)
    for x, y in ((-18.2, 80.2), (-24.2, 61.9), (-17.0, 61.9)):
        nk.put("topiary_ball", x, y)
    # ivy and wisteria on the bare stretches
    for x in (-29.5, -24.0):
        nk.prop("vine_hang", (x, TY - 0.2, MID - 0.2), SOUTH, 1.0)
    for x in (10.2, 17.8, 20.4, 33.6):
        nk.prop("vine_hang", (x, TY - 0.2, MID - 0.15), SOUTH, 1.0)
    for x in (24.0, 28.0, 32.0, 37.0, 41.0):
        nk.prop("ivy_wall", (x, 87.9, MID), SOUTH, 1.25)
    for x in (-21.5, -16.0):
        nk.prop("vine_hang", (x, 87.95, TOP + 0.05), SOUTH, 1.0)
    for y in (83.0, 86.0):
        nk.prop("ivy_wall", (22.1, y, MID), EAST, 1.2)
    # --- garlands over the lower street, from the eaves to the lantern piers
    hz = LOW + 7.6
    for a, b in (((-24, FY + 0.1, hz), (-28, 59.5, MID + 2.7)), ((-24, FY + 0.1, hz), (-20, 59.5, MID + 2.7)),
                 ((-16, FY + 0.1, hz), (-20, 59.5, MID + 2.7)), ((-16, FY + 0.1, hz), (-12, 59.5, MID + 2.7)),
                 ((16, FY + 0.1, hz), (12, 59.5, MID + 2.7)), ((16, FY + 0.1, hz), (20, 59.5, MID + 2.7)),
                 ((-7, FY + 0.1, hz), (-4.2, 55.75, LOW + 2.7)), ((7, FY + 0.1, hz), (4.2, 55.75, LOW + 2.7))):
        nk.garland(a, b, 0.9, 0.55, colors=("bulb", "bulb", "neon_gold"))
    # --- and over Charm Court, from the frontispiece and the bastion to the stage's gilt arch
    crown_ = (0, 87.5, MID + 9.6)
    for a in ((-4.6, 64.6, MID + 4.9), (4.6, 64.6, MID + 4.9)):
        nk.garland(a, crown_, 2.6, 0.6, colors=("bulb", "neon_gold", "bulb"))
    nk.garland((14.2, 81.2, BOX + 1.6), crown_, 1.3, 0.6)
    nk.garland((-14.15, 81.6, MID + 2.9), crown_, 1.2, 0.6)
    # --- light and air
    for pos, col, i, r in (((-20, 55, LOW + 4.6), "#ffc477", 1.2, 15), ((20, 55, LOW + 4.6), "#ffc477", 1.2, 15),
                           ((0, 54, LOW + 5.0), "#ffd39a", 1.2, 14), ((-20.5, 66, MID + 4.5), "#ffd39a", 1.0, 13),
                           ((-36, 72, MID + 4.5), "#ffc477", 1.0, 12), ((36.8, 72, MID + 4.5), "#ffc477", 1.0, 12),
                           ((-28, 91.5, TOP + 4.5), "#ffc477", 1.0, 15), ((28, 91.5, TOP + 4.5), "#ffc477", 1.0, 15),
                           ((0, 90.3, TOP + 5.0), "#ffe0b0", 1.3, 14), ((-38.8, 77.0, MID + 4.0), "#ffc477", 1.0, 11)):
        nk.light(pos, col, i, r)
    for p in ((0, 72, MID + 7), (0, 55, LOW + 7), (-24, 91, TOP + 5)):
        nk.emitter("petals", p)


def court_floor():
    """What fills the open paving of the upper court without closing the lanes the show and the guests need."""
    # the charm medallion in the middle of Charm Court (flat: the guard marches over it)
    c = V(0, 73.0, MID)
    nk.disc(4.3, c + V(0, 0, 0.012), "marble_dark")
    nk.disc(4.1, c + V(0, 0, 0.016), "marble")
    nk.disc(4.3, c + V(0, 0, 0.02), "gold", inner=4.14)
    nk.disc(2.4, c + V(0, 0, 0.02), "gold", inner=2.3)
    for i in range(16):
        a = i / 16 * TAU
        r = 3.85 if i % 2 == 0 else 2.9
        nk.add([c + V(math.cos(a - 0.11) * 1.1, math.sin(a - 0.11) * 1.1, 0.024), c + V(math.cos(a) * r, math.sin(a) * r, 0.024),
                c + V(math.cos(a + 0.11) * 1.1, math.sin(a + 0.11) * 1.1, 0.024)], [[0, 1, 2]], "gold" if i % 2 == 0 else "velvet_red")
    nk.disc(1.0, c + V(0, 0, 0.024), "velvet_red")
    L.star(0, 0, 0.8, "gold", L.frame((0, 73.0, MID + 0.03)) @ Matrix.Rotation(PI / 2, 4, "X"), points=8)
    # clipped trees in tubs down both sides, a gilt rope between them: the court keeps its lane
    for sx in (-1, 1):
        for y in (67.6, 71.0, 77.2):
            if sx > 0 and y < 70:
                continue                                   # the wedding aisle of the carousel opens here
            nk.box((0.8, 0.8, 0.5), (sx * 9.45, y, MID), "marble_dark", bevel=0.05)
            nk.box((0.9, 0.9, 0.06), (sx * 9.45, y, MID + 0.5), "gold")
            nk.put("topiary_cone" if y != 71.0 else "topiary_ball", sx * 9.45, y, 0, 1.0, dz=0.5, solid=False)
            nk.collider_circle(sx * 9.45, y, 0.55, z0=MID - 1, z1=MID + 3)
    # the west yard: blossom along the south side of the postern way, two cafe tables by the fountain
    for x in (-30.4, -25.0):
        nk.put("tree_blossom", x, 68.2, R.uniform(0, TAU), 1.05)
        nk.put("hedge", x + 2.7, 68.2, 0.0)
    for x, y in ((-26.4, 65.0), (-14.4, 64.6)):
        nk.put("cafe_table", x, y)
        for k in range(3):
            a = k * TAU / 3 + x
            p = V(x + 0.95 * math.cos(a), y + 0.95 * math.sin(a), MID)
            L.gilt_chair(L.frame(p, a - PI / 2), "velvet_red")
            nk.collider_circle(p.x, p.y, 0.3, z0=MID - 1, z1=MID + 2)
    for x, y in ((-22.2, 78.2), (-33.8, 78.2)):           # rope posts framing the throne approach
        nk.put("rope_post", x, y)
        nk.put("rope_post", x, y - 1.8)
        nk.tube(L.catenary((x, y, MID + 0.95), (x, y - 1.8, MID + 0.95), 0.18, 8), 0.035, "velvet_red", sides=5)
    # north of the carousel: the unloading side
    nk.put("tree_blossom", 26.4, 85.6, 0.4, 1.1)
    nk.put("tree_blossom", 30.2, 86.0, 1.4, 0.9)
    nk.put("cafe_table", 27.6, 82.4)
    for k in range(3):
        a = k * TAU / 3 + 0.6
        p = V(27.6 + 0.95 * math.cos(a), 82.4 + 0.95 * math.sin(a), MID)
        L.gilt_chair(L.frame(p, a - PI / 2), "velvet_purple")
        nk.collider_circle(p.x, p.y, 0.3, z0=MID - 1, z1=MID + 2)
    # the Pocket seen from outside: ivy over its walls and a blossom tree looking over them
    for x in (-42.4, -39.6):
        nk.prop("ivy_wall", (x, 68.78, MID), NORTH, 1.15)
    for y in (62.0, 65.0, 67.6):
        nk.prop("ivy_wall", (-35.72, y, MID), EAST, 1.15)
    nk.put("tree_blossom", -37.3, 61.6, 0.8, 0.95)


# ================================================================ 12. MARKS
def marks():
    nk.lane("lane_court_1", [(-1.5, 41.5), (-1.5, 55.0), (-2.7, 57.0), (-2.9, 60.6), (-4.5, 62.5), (-9.6, 62.5), (-9.4, 66.0),
                             (-5.0, 70.0), (-4.2, 78.2), (4.2, 78.2), (5.0, 70.0), (9.4, 66.0), (9.6, 62.5), (4.5, 62.5), (2.9, 60.6),
                             (2.7, 57.0), (1.5, 55.0), (1.5, 41.5)], start_z=LOW, step=1.5)
    nk.lane("lane_court_2", [(-31.0, 52.9), (-8.0, 52.9), (8.0, 52.9), (31.0, 52.9), (31.0, 54.5), (8.0, 54.5), (-8.0, 54.5), (-31.0, 54.5)],
            start_z=LOW)
    nk.lane("lane_court_3", [(-32.5, 57.6), (-32.5, 67.2), (-26.0, 72.0), (-12.0, 72.0), (-11.8, 69.0), (-16.0, 67.6), (-26.0, 67.4),
                             (-30.6, 67.6)], start_z=LOW, step=1.5)
    nk.lane("lane_court_4", [(12.0, 80.6), (12.0, 89.6), (34.0, 90.2), (34.0, 93.0), (8.6, 93.4), (6.6, 90.2), (-6.6, 90.2), (-8.6, 93.4),
                             (-34.0, 93.0), (-34.0, 90.2), (-12.0, 89.6), (-12.0, 80.6)], start_z=MID, step=1.5)
    nk.lane("lane_court_5", [(27.0, 56.6), (27.0, 74.2), (33.5, 75.8), (33.5, 85.4), (27.0, 80.6), (16.5, 78.6), (11.4, 72.0), (10.6, 65.6),
                             (9.6, 62.5), (4.5, 62.5), (3.0, 60.5), (3.0, 56.6), (6.0, 54.6), (20.0, 55.4)], start_z=LOW, step=1.5)


ground()
gate()
ROW = south_row()
lower_street()
vow_stair()
gallery()
CAP = nk.capture("legacy/build_court.py")
carousel(CAP)
charm(CAP)
west_court(CAP)
east_court()
rampart()
nooks()
gardens()
walls()
dressing(ROW)
court_floor()
marks()
nk.reground(kinds=("RIDE", "SHOP", "STALL", "SHOW", "PHOTO", "STAMP", "MASCOT", "SEAT"))
nk.audit("court")
n_prop = sum(1 for m in nk._manifest if m["kind"] == "PROP")
n_light = sum(1 for m in nk._manifest if m["kind"] == "LIGHT")
n_lt = sum(1 for m in nk._manifest if m["kind"] == "BUILDING")
print(f"COURT props {n_prop}, lights {n_light}, LanternTown {n_lt}")
if "--stats" in sys.argv:
    from collections import Counter
    cm, ct = Counter(), Counter()
    for (gid, mat, chunk), b in nk._buckets.items():
        cm[(gid or "static", mat)] += 1
        ct[(gid or "static", mat)] += sum(len(f) - 2 for f in b["f"])
    for k, n in sorted(cm.items(), key=lambda kv: -kv[1]):
        print("STAT", k, n, ct[k])
nk.export("court", preview=[
    ((0, 41, 6.8), (0, 62, 9)),            # through the Pinch Arch to the Vow Stair
    ((-24, 55, 6.7), (0, 57, 7.5)),        # the lower street
    ((0, 68, 10.7), (0, 90, 13)),          # Charm Court, the stage and the keep
    ((0, 70, 70), (0, 70.1, 0)),           # plan
])
