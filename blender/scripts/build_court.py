"""THE GILDED COURT (zone "court"): white marble and gold stacked up the hill like a wedding cake.
Built from docs/maps/codex/court.png inside the footprint park.ZONES["court"].

  low   the GATE (battlemented arch between domed towers) and the LOWER TERRACE: reflecting pools ending in round
        fountains, colonnaded domed pavilions (Armoury Atelier, Varrow & Vow), the Marble Kiosk, quest board
  mid   the MIDDLE TERRACE up the twin stairs beside the WATER STAIR: gilt lions, round fountains, Swan Step,
        the knight; the OATH CAROUSEL in its domed rotunda on a stepped plinth (east); the Guild Dais (west)
  post  the WEST TIER level with the posterns, the POSTERN POCKET (valkyrie's nook) in its corner; the diagonal
        stair crossing it from the middle terrace up to the upper one
  up    the UPPER TERRACE: the ceremonial stage in its gold proscenium over banked red seating, the throne, the
        gazebo garden and its fountain, the rose pergolas, Fountain Cups; THE UNLIT BOX (knight's nook, box)
  ramp  the RAMPARTS and the keep walk, closed by the ivory gatehouse; beyond a low balustrade the pale crag
        rises with its falls, and the castle stands on it

PARAMETRIC (docs/maps/PARAMETRIC.md): everything that defines the land is in PARAMS below. The code reads only
PARAMS (and park.py for the seams) and derives the rest: the 1 m ground cells, every retaining face with its
trim, occluder and balustrade (found from the cells), stair lengths (from the levels), colliders, walk
surfaces, lanes and marks.
Run: blender -b --factory-startup --python-exit-code 1 -P build_court.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402
import court_parts as parts  # noqa: E402

PI, TAU = math.pi, math.tau
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0   # yaw of something FACING that way

# ================================================================================================ PARAMS
PARAMS = {
    # ---- levels (metres). "low" and "post" are the park's seams (park.portal), the rest are this land's
    "mid": 13.0,                    # middle terrace
    "up": 18.0,                     # upper terrace (stage, throne, gardens)
    "box": 21.5,                    # the Unlit Box bastion
    "ramp": 24.0,                   # ramparts and keep walk
    "crag": 42.0,                   # plateau of the fallback crag (only when asset_castle is missing)
    # ---- terrace lines (y of the faces)
    "f1": 62.0,                     # low | mid
    "f2": 76.0,                     # mid (and west tier) | up, west of the bastion
    "f3": 94.0,                     # up | ramp
    "fe": 86.0,                     # mid | up east of the bastion
    "tier": (-41.0, -12.0, 70.0),   # west tier at the posterns' level: x0, x1, y0 (runs to f2)
    "pocket": (-41.0, -35.0),       # the Postern Pocket: x0, x1 (from f1 to the tier)
    "bastion": (13.0, 17.5, 81.0),  # the Unlit Box: x0, x1, y0 (runs to fe); x0 is also where the east side begins
    # ---- walls
    "inner_x": 41.0,                # inner face of the west and east walls
    "south_y": 42.0,                # inner face of the south curtain
    "north_y": 102.0,               # north edge of the keep walk
    "wall_t": 3.2,                  # side wall thickness
    "wall_seg": 4.0,                # side walls step with the hill every this many metres (a turret at each step)
    "seam_gap": 0.03,               # the side walls' south ends stand this far inside the land's border: the circuit's own wall end
                                    # is flush with it there, and two faces in one plane fight
    "wall_h": 7.0,                  # side wall height over the ground inside
    "curtain_h": 8.0,               # south curtain height over the lower terrace
    "turret_r": 1.4,
    "turret_lod": 2,                # wall turrets: 16 of them, seen from 20 m and more
    "gazebo_cols": 6,               # columns of the small gazebos
    "fountain_lod_r": 3.0,          # round fountains smaller than this are built at lod 1
    "bake_refine": 0.02,           # share of extra triangles the contact-shade bake may add (nkbake refine_budget)
    "gate_tower_x": 7.2,            # half-width of the opening left for the hub's court gate (curtain starts 2 m further out)
    "gate_h": 13.5,
    # ---- stairs
    "rise": 0.17,
    "tread": 0.28,
    "stair_x": 5.5,                 # the twin stairs either side of the water stair
    "stair_w": 4.0,
    "side_stair_w": 3.4,            # the side flights between the pavilions (x = middle of the gap)
    "water_w": 5.0,
    "diag_foot": (-21.6, 68.8),     # the diagonal stair: foot on the middle terrace, rising north-east
    "diag_w": 4.0,
    "diag_tread": 0.4,
    "diag_landing": 0.0,
    "diag_e": (9.0, 78.0, 14.0, 68.0),  # the east diagonal: head on the upper terrace, the way down (x, y), mirror of the west
    "post_stair_w": 3.0,
    "cut_coping": 1.15,             # width of the coping / cheek along a flight cut diagonally through the terraces
    "ramp_stair_w": 3.4,
    "east_tier": True,              # the upper terrace's east shelf (east of the bastion, fe..f3) stands at the box's level:
                                    # the sheet's second tier under the rampart (False: one flat shelf at "up")
    "box_stair": (90.0, 3.4),       # the flight from the upper terrace east up to that shelf and the box: y, width
    # ---- the lower terrace
    "pool": (10.0, 26.4, 44.6, 49.4),          # reflecting pools: |x| from..to, y from..to (mirrored)
    "pool_jets": 2,
    "pool_fountain_r": 3.2,                    # round fountain at the outer end of each pool
    "pavilions": (                             # |x| from, to, dome radius, height, accent (mirrored)
        (10.5, 20.5, 2.7, 7.4, "velvet_purple"),
        (26.0, 40.6, 3.1, 7.6, "velvet_red"),
    ),
    "pavilion_flank_niches": True,             # lit niches on the pavilion sides that look into the side flights' gaps
    "pavilion_y": 53.6,                        # front (loggia) line of the pavilions; they back onto f1
    # ---- the middle terrace
    "lions": (9.8, 64.6, 1.0, 2.5),            # |x|, y, scale (1 = 4 m lion), plinth height
    "mid_fountains": ((18.5, 64.6, 2.5), (-18.5, 64.6, 2.5)),
    "knight": (8.0, 50.8),                     # the knight's post, the valkyrie's mirror on the lower terrace
    "dais": (-36.9, 85.7, "up"),               # the Guild Dais (valkyrie's greatsword): x, y, the level it stands on
    "rotunda": (29.2, 75.3, 9.0, 8.6, 14),     # x, y, column radius, column height, columns
    "rotunda_steps": (0.2, 0.4, 2),            # riser, tread, steps of its plinth
    "rotunda_apron": 1.4,                      # the plinth's flat top reaches this far beyond the column ring (the carousel's own
                                               # platform is 10.1 m across from the centre and must not hide the first tread)
    # ---- the upper terrace
    "stage_y": 93.55,                          # curtain line of the stage (against the rampart face)
    "stage_w": 16.0,
    "stage_h": 10.0,
    "seating": (7.7, 5, 0.9, 0.08, 130.0, 3.5),  # low red steps rising TO the stage: first radius, rows, depth, rise,
                                                 # arc (round the stage centre), the open aisle on the axis
    "head_pool": 2.0,                          # depth of the pool at the head of the water stair
    "head_pool_jets": 1.8,                     # its two jets stand this far either side of the axis (PHOTO court looks between them)
    "throne": (-19.0, 88.4),
    "up_fountain": (-30.0, 86.0, 2.2),
    "east_fountain": (25.4, 91.9, 2.0),
    "pergolas": ((-26.4, 79.6, 10, 2.2), (29.4, 88.2, 7, 3.0)),  # centre x, y, bays, bay: free-standing rose tunnels
    "pergola_roses": 2.0,
    # ---- gazebos (x, y, level name, radius, facing of the open bay)
    "gazebos": ((39.0, 84.0, "mid", 1.5, WEST), (30.6, 92.0, "up", 1.3, SOUTH),
                (-33.0, 99.6, "ramp", 1.6, SOUTH), (33.0, 99.6, "ramp", 1.6, SOUTH),
                (-24.5, 99.6, "ramp", 1.5, SOUTH), (-16.0, 99.6, "ramp", 1.5, SOUTH), (26.0, 99.6, "ramp", 1.5, SOUTH),
                (37.5, 46.5, "low", 1.5, WEST), (-37.5, 46.5, "low", 1.5, EAST)),
    "kiosk": (3.2, 51.7),                      # the Marble Kiosk: distance from the west wall, y (on the lower promenade)
    "walk_dress": ((14.0, 24.0), (19.0, 28.5)),  # keep walk: |x| of the braziers, of the benches (skipped beside a gazebo)
    # ---- the keep walk and beyond
    "gatehouse": (22.0, 14.0, 6.0, 9.0, 8.5),  # width, height, door width, door height, depth
    "gatehouse_y": 101.2,                      # its front
    "statues": (8.6, 97.6, 2.0),               # |x|, y, scale (the land's own fallback statue)
    "knight_h": 5.0,                           # marble knights flanking the gatehouse steps (asset_garden)
    "angel_h": 3.6,                            # gilt angels on the proscenium shoulders, to the crown
    "crag_front": 105.0,
    "falls": ((-34.0, 7.0), (-24.0, 5.0), (-16.0, 4.0), (16.0, 4.0), (24.0, 5.0), (34.0, 7.0)),  # x, width
    "castle": (0.0, 130.0),           # centre of the crag (asset_castle.build_summit: sizes and lips come from it)
    # ---- dressing
    "banner_step": 7.0,             # banners along faces and walls
    "lamp_step": 9.0,               # lamp posts along the walks
    "planting": True,               # cypress, rose masses and the parterre (asset_garden)
    "garden_lod": 1,                # planting detail (stamped into merged meshes: cost is triangles)
    "cypress": (70, 6.0, 5.5),      # how many, spacing along faces and walls, height
    "roses": (40, 4),               # bushes, per mass
    "parterre": (-34.6, 62.4, -25.6, 69.6),        # the knot garden west of the middle terrace: x0, y0, x1, y1 (the whole bed)
    "parterre_style": ("knot", 2, 0.4, 0.3, "tiered"),   # pattern, rings, border hedge width, inner hedge width, centre feature
    "plant_keepout": ((-9.0, 9.0, 88.0, 95.0),),   # no planting here (the stage floor): x0, x1, y0, y1
    "plant_walk": 7.0,              # no cypress on a level narrower than this (the west tier, the pocket: walks, not gardens)
    "plant_gap": 3.0,               # a plant must leave this much clear on the side away from whatever it stands against
    "carpet": (3.0, 1.6, 0.14),     # the crimson carpet on the axis: width, width of its branches to the twin stairs, gold edge
    "post_r": 1.6,                  # the mascots' medallions on the lower terrace
    "low_light": 0.6,               # the land's own lights on the lower terrace, times this (the floor clipped to white)
    "low_lamps": 13.0,              # lamp spacing along the lower promenade
    "terrace_lamps": ((-12.5, 63.0), (-33.0, 83.0), (21.0, 93.0)),
    "crag_pines": 40,
    "crag_lod": 0,                  # the crag's faceting (the castle on it stays at full detail)
    "crag_lamps": 12,
    "fall_niche_light": (0.55, 2.5, "#bfe4ff", 0.6),   # a niche light on the wet rock behind every leap of the crag's
                                    # falls: intensity (0 = none), metres under the lip (at most), colour, glow size
    "pilaster": 4.2,
    "face_guard": 0.42,             # solid depth along every dressed face (plinth, pilasters, niche surrounds stand 0.25 to 0.4 proud)
    "arcade": (3.0, 2.0),           # lit blind arcade on every face: bay, minimum face height
    "accent": "velvet_red",
    "seed": 11,
}
P = PARAMS
R = random.Random(P["seed"])

# ---- derived from the park and PARAMS (nothing below is a free design number)
LOW = park.portal("court_gate")["z"]
POST = park.portal("west_postern")["z"]
MID, UP, BOX, RAMP, CRAG = P["mid"], P["up"], P["box"], P["ramp"], P["crag"]
LEVEL = {"low": LOW, "mid": MID, "post": POST, "up": UP, "box": BOX, "ramp": RAMP}
F1, F2, F3, FE = P["f1"], P["f2"], P["f3"], P["fe"]
X0, X1, Y0, Y1 = park.ZONES["court"][0]
XI, YS, YN = P["inner_x"], P["south_y"], P["north_y"]
GATE = park.portal("court_gate")
POSTERN_Y = park.portal("west_postern")["y"]
POSTERN_W = park.portal("west_postern")["width"]
TX0, TX1, TY0 = P["tier"]
PX0, PX1 = P["pocket"]
BX0, BX1, BY0 = P["bastion"]
EUP = BOX if P["east_tier"] else UP          # floor of the upper terrace's east shelf
ROT = P["rotunda"][:2]
ROT_STEP = P["rotunda_steps"]
ROT_FLOOR = MID + ROT_STEP[0] * ROT_STEP[2]
ROT_R = P["rotunda"][2] + P["rotunda_apron"] + ROT_STEP[1] * ROT_STEP[2]       # outer radius of the stepped plinth
STAGE_C = (0.0, P["stage_y"] - 2.0)                              # centre of the seating rings
SHARDS = ("leaf", "blossom_pink", "cloth_white", "wisteria")     # the old bush() shards: read as broken crystal
WALL = parts.IVORY

nk.begin("court")
parts.track_order()      # face order, for resolve_coplanar() at the end
nk.CHUNK = 48.0      # this land is seen whole from its upper tiers: fewer, larger static meshes (draw calls)
L = parts.legacy()
V = L.V
GARDEN = parts.asset("asset_garden")   # planting and statuary (shared kit); the land's own primitives without it


def run(dz, tread=None):
    """Horizontal length of a flight climbing dz."""
    return max(1, round(abs(dz) / P["rise"])) * (tread or P["tread"])


# ================================================================ 0. STAIR SPECS (everything else is planned around them)
def unit(dx, dy):
    d = math.hypot(dx, dy)
    return dx / d, dy / d


DIAG_D = unit(1.0, 1.0)


def diag_flights():
    """The diagonal stair, two flights: middle terrace -> west tier -> upper terrace (west), along one line."""
    fx, fy = P["diag_foot"]
    dx, dy = DIAG_D
    l2 = run(POST - MID, P["diag_tread"])
    h2 = (fx + dx * l2, fy + dy * l2)
    f1 = (h2[0] + dx * P["diag_landing"], h2[1] + dy * P["diag_landing"])
    l1 = run(UP - POST, P["diag_tread"])
    h1 = (f1[0] + dx * l1, f1[1] + dy * l1)
    return [((fx, fy, MID), (h2[0], h2[1], POST)), ((f1[0], f1[1], POST), (h1[0], h1[1], UP))]


def stair_specs():
    """Every straight flight: dict(a=foot, b=head, w=width, kind)."""
    S = []
    sx_, w = P["stair_x"], P["stair_w"]
    for sx in (-1, 1):
        S.append(dict(a=(sx * sx_, F1 - run(MID - LOW), LOW), b=(sx * sx_, F1, MID), w=w, kind="grand"))
        S.append(dict(a=(sx * sx_, F2 - run(UP - MID), MID), b=(sx * sx_, F2, UP), w=w, kind="grand"))
    # the side flights in the gap between the two pavilions of each side
    (a0, a1, *_), (b0, b1, *_) = P["pavilions"]
    gx = (a1 + b0) / 2
    for sx in (-1, 1):
        S.append(dict(a=(sx * gx, F1 - run(MID - LOW), LOW), b=(sx * gx, F1, MID), w=P["side_stair_w"], kind="side"))
    # west postern: from the tier up to the upper terrace, against the west wall
    pw = P["post_stair_w"]
    S.append(dict(a=(-XI + pw / 2 + 0.05, F2, POST), b=(-XI + pw / 2 + 0.05, F2 + run(UP - POST), UP), w=pw, kind="postern"))
    # east postern: from the middle terrace up to its landing
    S.append(dict(a=(XI - 1.5, POSTERN_Y - 3.0 - run(POST - MID), MID), b=(XI - 1.5, POSTERN_Y - 3.0, POST), w=pw, kind="postern"))
    # up to the rampart, leaning on its face (both sides), heads on small decks at the corners
    rw = P["ramp_stair_w"]
    yr = F3 - rw / 2 - 0.05
    for sx in (-1, 1):
        xh = sx * (XI - 1.6)
        zf = EUP if sx > 0 else UP
        S.append(dict(a=(xh - sx * run(RAMP - zf), yr, zf), b=(xh, yr, RAMP), w=rw, kind="rampart"))
    by, bw = P["box_stair"]
    if P["east_tier"]:   # one flight east from the upper terrace, cut into the shelf: it serves the shelf and the Unlit Box
        S.append(dict(a=(BX0 - 0.4, by, UP), b=(BX0 - 0.4 + run(BOX - UP), by, BOX), w=bw, kind="tier"))
    else:                # the Unlit Box's own stair, from the upper terrace south up to the bastion
        bx = (BX0 + BX1) / 2 + 0.25
        S.append(dict(a=(bx, FE + run(BOX - UP), UP), b=(bx, FE, BOX), w=min(bw, BX1 - BX0 - 1.5), kind="box"))
    # the gatehouse steps
    gw = P["gatehouse"][0] * 0.5
    gy = P["gatehouse_y"] - 1.0
    S.append(dict(a=(0, gy - run(1.2), RAMP), b=(0, gy, RAMP + 1.2), w=gw, kind="gatehouse"))
    for a, b in diag_flights():
        S.append(dict(a=a, b=b, w=P["diag_w"], kind="diag"))
    # the east diagonal: one flight from the upper terrace down past the lions towards the carousel
    hx, hy, tx, ty = P["diag_e"]
    ux, uy = unit(tx - hx, ty - hy)
    le = run(UP - MID, P["diag_tread"])
    S.append(dict(a=(hx + ux * le, hy + uy * le, MID), b=(hx, hy, UP), w=P["diag_w"], kind="diag"))
    return S


STAIRS = stair_specs()


def rect_of(s, grow=0.0):
    """Axis-aligned bounds of a straight (axis-parallel) flight."""
    (ax, ay, _), (bx, by, _) = s["a"], s["b"]
    h = s["w"] / 2 + grow
    if abs(ax - bx) < 1e-6:
        return (ax - h, ax + h, min(ay, by) - grow, max(ay, by) + grow)
    return (min(ax, bx) - grow, max(ax, bx) + grow, ay - h, ay + h)


def in_rect(x, y, r):
    return r[0] <= x <= r[1] and r[2] <= y <= r[3]


def in_flight(x, y, s, grow=0.0):
    """Is (x, y) over flight s (any direction)?"""
    (ax, ay, _), (bx, by, _) = s["a"], s["b"]
    L_ = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L_, (by - ay) / L_
    t = (x - ax) * ux + (y - ay) * uy
    n = -(x - ax) * uy + (y - ay) * ux
    return -grow <= t <= L_ + grow and abs(n) <= s["w"] / 2 + grow


def flight_z(x, y, s):
    """Height of flight s's walk surface over (x, y) (clamped to its ends): the ground cut under a flight follows it."""
    (ax, ay, az), (bx, by, bz) = s["a"], s["b"]
    L_ = math.hypot(bx - ax, by - ay)
    t = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / (L_ * L_)
    return round(az + (bz - az) * max(0.0, min(1.0, t)) - 0.25, 2)


# ================================================================ 1. GROUND
def landing(x, y):
    return XI - 3 <= abs(x) <= X1 and abs(y - POSTERN_Y) <= POSTERN_W / 2


NOTCH = []   # (flight, level) cut into the higher ground so a flight can cross a terrace edge at any angle


def cell(x, y, notch=True):
    """Design level of the 1 m cell whose centre is (x, y)."""
    if landing(x, y):
        return POST
    x = max(-XI + 0.5, min(XI - 0.5, x))
    y = max(YS + 0.5, min(YN - 0.5, y))
    if notch:
        for s, lv in NOTCH:
            if in_flight(x, y, s, 0.3):
                return flight_z(x, y, s)
    if PX0 <= x <= PX1 and F1 <= y < TY0:
        return POST                                  # the Postern Pocket
    if TX0 <= x < TX1 and TY0 <= y < F2:
        return POST                                  # the west tier
    if y >= F3:
        return RAMP
    if BX0 <= x <= BX1 and BY0 <= y <= FE:
        return BOX
    if P["east_tier"] and x >= BX0 and y >= FE:
        return BOX
    if y >= FE or (y >= F2 and x < BX0):
        return UP
    if y >= F1:
        return MID
    return LOW


for _s in STAIRS:
    if _s["kind"] in ("diag", "tier") or (_s["kind"] == "postern" and _s["a"][0] < 0):
        NOTCH.append((_s, _s["a"][2]))


def band(x, y):
    """Cells under the land's own thick walls: no ground, masonry instead."""
    if abs(x) > XI and not landing(x, y):
        return True
    return (y < YS and abs(x) > GATE["width"] / 2) or y > YN


def node(x, y):
    return min(cell(x + dx, y + dy) for dx in (-0.5, 0.5) for dy in (-0.5, 0.5))


def material(x, y):
    """Checker fields of cream marble on every terrace, a plain border band one cell wide along every face (top
    and foot), wall and stair cut; the crimson carpet on the axis is laid over it (carpets())."""
    lv = cell(x, y)
    if BX0 <= x <= BX1 and BY0 <= y <= FE:
        return "marble_dark"                         # the Unlit Box
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if band(x + dx, y + dy) or abs(lv - cell(x + dx, y + dy)) > 0.3:
            return parts.BORDER
    return parts.CHECKER


BLOCKS = []


def under_flight(cx, cy):
    """Is the whole 1 m cell under one of the straight flights that stand on the ground (not the ones cut into it)? The flight's
    step blocks fill it, and a walk surface of the paving inside them is a place to stand in stone."""
    for s in STAIRS:
        if s["kind"] in ("grand", "side", "rampart", "gatehouse") or (s["kind"] == "postern" and s["a"][0] > 0):
            if all(in_flight(cx + dx, cy + dy, s, 0.0) for dx in (-0.5, 0.5) for dy in (-0.5, 0.5)):
                return True
    return False


def hole(cx, cy):
    if band(cx, cy) or under_flight(cx, cy):
        return True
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
        run_ = [cells[0]]
        for c in cells[1:] + [None]:
            if c and abs(c[0] - run_[-1][0] - 1.0) < 1e-6:
                run_.append(c)
                continue
            xa, xb = run_[0][0] - 0.5, run_[-1][0] + 0.5
            lo = min(l_ for _, l_ in run_) - 0.6
            nk.box((xb - xa, 1.0, lv - 0.02 - lo), ((xa + xb) / 2, cy, lo), "marble")
            top = [(xa, cy - 0.5, lv), (xb, cy - 0.5, lv), (xb, cy + 0.5, lv), (xa, cy + 0.5, lv)]
            nk.add(top, [[0, 1, 2, 3]], m)
            nk.walk(top)
            if c:
                run_ = [c]


# ---------------------------------------------------------------- small helpers
def framed(art, pos, yaw, w, h):
    """A billboard in a gilt frame with a row of bulbs over it."""
    nk.billboard(art, pos, yaw, w, h)
    M = L.frame((pos[0], pos[1], 0), yaw)
    z = pos[2]
    nk.tube([M @ V(a, -0.02, b) for a, b in ((-w / 2 - 0.18, z - h / 2 - 0.18), (w / 2 + 0.18, z - h / 2 - 0.18),
                                             (w / 2 + 0.18, z + h / 2 + 0.18), (-w / 2 - 0.18, z + h / 2 + 0.18))],
            0.09, "gold", sides=5, closed=True)
    L.lights_on([M @ V(-w / 2, -0.15, z + h / 2 + 0.35), M @ V(w / 2, -0.15, z + h / 2 + 0.35)], 0.35)


def cypress(x, y, s=1.0, ref=None):
    """A dark slender cypress: asset_garden's (lod 1, stamped into merged meshes), else the land's own."""
    z = ref if ref is not None else cell(x, y, notch=False)
    h = P["cypress"][2] * R.uniform(0.9, 1.1) * min(1.1, s)
    if GARDEN:
        res = GARDEN.cypress(x, y, z, height=h, seed=len(PLANTED) % 5 + 1, lod=P["garden_lod"])
        cx_, cy_, cr = res["collider"]
        nk.collider_circle(cx_, cy_, max(cr, 0.35), z0=z - 1, z1=z + h)
    else:
        parts.cypress(x, y, z, h=h)
    PLANTED.append((x, y))


def rose(x, y, z, s=1.0):
    if GARDEN:
        res = GARDEN.rose(x, y, z, form="bush", height=1.1 * s, seed=int(abs(x * 7 + y)) % 5 + 1, lod=P["garden_lod"])
        cx_, cy_, cr = res["collider"]
        nk.collider_circle(cx_, cy_, max(cr, 0.35), z0=z - 1, z1=z + 1.5)
    else:
        nk.put("bush_rose", x, y, R.uniform(0, TAU), s, ref=z)


PLANTED = []


def spaced(a, b, step, inset=0.0):
    """Points every ~step metres from a to b (2D), inset from both ends."""
    L_ = math.hypot(b[0] - a[0], b[1] - a[1]) - 2 * inset
    if L_ <= 0:
        return []
    n = max(1, int(round(L_ / step)))
    ux, uy = unit(b[0] - a[0], b[1] - a[1])
    return [(a[0] + ux * (inset + L_ * (k + 0.5) / n), a[1] + uy * (inset + L_ * (k + 0.5) / n)) for k in range(n)]


def clear_runs(a, b, ok, step=0.5):
    """Sub-runs of the segment a-b where ok(x, y) holds (sampled every `step` m)."""
    L_ = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(L_ / step))
    out, cur = [], None
    for i in range(n + 1):
        t = i / n
        p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        if ok(*p):
            cur = [p, p] if cur is None else [cur[0], p]
        elif cur is not None:
            out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


# ================================================================ 2. TERRACE FACES (found from the cells)
FACE_SKIP = []     # rectangles where a face gets no balustrade (stair heads, pavilion backs, the water stair ...)
TRIM_SKIP = []     # exact rectangles of whatever stands against a face (flights, pavilion backs, the water stair): the face's
                   # plinth, cornice and pilasters are not drawn inside them (they would share planes with the thing there)
TRIM_SKIP.append((P["throne"][0] - 10.8, P["throne"][0] + 9.0, F3 - 1.2, F3 + 0.3))    # the lane behind the throne


def edges():
    """Every boundary between cells of different level inside the land, merged into straight runs:
    (a, b, lo, hi, out) with out the unit normal towards the low side."""
    raw = {}
    for ix in range(int(-XI), int(XI)):
        for iy in range(int(YS), int(YN)):
            cx, cy = ix + 0.5, iy + 0.5
            for dx, dy in ((1, 0), (0, 1)):
                nx_, ny_ = cx + dx, cy + dy
                if nx_ > XI or ny_ > YN:
                    continue
                if band(cx, cy) or band(nx_, ny_):
                    continue
                if any(in_flight(cx, cy, s, 0.6) or in_flight(nx_, ny_, s, 0.6) for s, _ in NOTCH):
                    continue
                a_, b_ = cell(cx, cy), cell(nx_, ny_)
                if abs(a_ - b_) < 0.3:
                    continue
                lo, hi = min(a_, b_), max(a_, b_)
                sgn = 1 if b_ < a_ else -1                   # out points towards the low cell
                if dx:
                    key = ("x", ix + 1.0, lo, hi, sgn)
                    raw.setdefault(key, []).append(iy)
                else:
                    key = ("y", iy + 1.0, lo, hi, sgn)
                    raw.setdefault(key, []).append(ix)
    out = []
    for (ori, c, lo, hi, sgn), ks in raw.items():
        ks.sort()
        start = prev = ks[0]
        for k in ks[1:] + [None]:
            if k is not None and k == prev + 1:
                prev = k
                continue
            if ori == "x":
                out.append(((c, start), (c, prev + 1.0), lo, hi, (sgn, 0)))
            else:
                out.append(((start, c), (prev + 1.0, c), lo, hi, (0, sgn)))
            if k is not None:
                start = prev = k
    return out


def faces():
    """Dress every retaining face (plinth, cornice, pilasters), mark it opaque, hang banners on the tall ones,
    and run a balustrade along its top wherever a guest could walk off it."""
    for a, b, lo, hi, (ox, oy) in edges():
        L_ = math.hypot(b[0] - a[0], b[1] - a[1])
        arcade = hi - lo >= P["arcade"][1] and L_ >= 2.5
        for ta, tb in clear_runs(a, b, lambda x, y: not any(in_rect(x + ox * 0.1, y + oy * 0.1, r) for r in TRIM_SKIP), step=0.25):
            parts.face_trim(ta, tb, lo, hi, (ox, oy), pil=P["arcade"][0] if arcade else P["pilaster"], lift=0.015 if oy else 0.0)
            if math.hypot(tb[0] - ta[0], tb[1] - ta[1]) >= 0.8:      # the dressing stands proud of the face: solid to the walker too
                parts.wall_guard(ta, tb, (ox, oy), P["face_guard"], lo - 0.3, lo + 2.6)
        if arcade:
            # a lit arched niche in every bay, broken where a stair, pool or pavilion stands against the face
            for ra, rb in clear_runs(a, b, lambda x, y: not any(in_rect(x + ox * 0.6, y + oy * 0.6, r) for r in FACE_SKIP)):
                if math.hypot(rb[0] - ra[0], rb[1] - ra[1]) >= 2.0:
                    parts.blind_arcade((ra[0], ra[1]), (rb[0], rb[1]), lo + 0.5,
                                       hi - 0.45, (ox, oy), bay=P["arcade"][0], lit="all")
        if hi - lo >= 3.0 and L_ >= 3.0:
            nk.occluder((a[0] - ox * 0.5, a[1] - oy * 0.5), (b[0] - ox * 0.5, b[1] - oy * 0.5), lo - 0.5, hi)
        if hi - lo >= 4.0 and L_ >= 6.0:
            for x, y in spaced(a, b, P["banner_step"] * 1.4, 2.0):
                if not any(in_rect(x + ox, y + oy, r) for r in FACE_SKIP):
                    parts.banner(x + ox * 0.06, y + oy * 0.06, hi - 0.5, parts._yaw_of(ox, oy), w=1.1, h=min(4.6, hi - lo - 1.2),
                                 emblem=False)
        # balustrade on the high side, broken where something arrives or stands
        bx, by = -ox * 0.25, -oy * 0.25
        ts = [k / max(1, int(L_ * 2)) for k in range(int(L_ * 2) + 1)]
        seg = []
        for t in ts + [None]:
            ok = False
            if t is not None:
                x, y = a[0] + (b[0] - a[0]) * t + bx, a[1] + (b[1] - a[1]) * t + by
                ok = not any(in_rect(x, y, r) or in_rect(x + ox * 0.6, y + oy * 0.6, r) for r in FACE_SKIP)
            if ok:
                seg.append((x, y))
                continue
            if len(seg) >= 2 and math.hypot(seg[-1][0] - seg[0][0], seg[-1][1] - seg[0][1]) > 0.6:
                parts.balus(seg[0], seg[-1], hi)
            seg = []


# ================================================================ 3. THE LAND'S WALLS, GATE AND POSTERNS
def walls():
    yw = YS - 0.75
    gx = P["gate_tower_x"]
    zc = LOW + P["curtain_h"]
    for sx in (-1, 1):
        x0, x1 = gx + 2.0, XI - 2.6
        nk.box((x1 - x0, 2.3, zc - LOW + 0.7), (sx * (x0 + x1) / 2, yw, LOW - 1.0), WALL)   # to the cap's underside: no shared top plane
        nk.collider_box(sx * (x0 + x1) / 2, yw, x1 - x0, 2.3 + 2 * P["face_guard"])      # with the niche surrounds on both faces
        nk.occluder((sx * x0, yw), (sx * x1, yw), LOW - 1, zc)
        parts.crenels((sx * x0, yw), (sx * x1, yw), zc, h=0.9, mat=WALL, thick=2.4, collide=False)
        for x, _ in spaced((x0, 0), (x1, 0), 1.9 * 2):
            parts.bulb((sx * x, yw - 1.0, zc + 1.0), 0.8)
        nk.box((x1 - x0, 2.6, 0.3), (sx * (x0 + x1) / 2, yw, zc - 0.3), "marble")
        nk.box((x1 - x0, 2.65, 0.06), (sx * (x0 + x1) / 2, yw, zc), "gold")
        parts.blind_arcade((sx * x0, yw + 1.15), (sx * x1, yw + 1.15), LOW, zc - 1.0, (0, 1), bay=3.6, lit="all")
        parts.blind_arcade((sx * x0, yw - 1.15), (sx * x1, yw - 1.15), LOW - 0.5, zc - 1.0, (0, -1), bay=4.2, lit=True)
        for x, _ in spaced((x0, 0), (x1, 0), P["banner_step"]):
            parts.banner(sx * x, yw - 1.2, zc - 0.6, SOUTH, w=1.3, h=5.0)
        for x, _ in spaced((x0, 0), (x1, 0), P["banner_step"] * 2.5):
            parts.banner(sx * x, yw + 1.2, zc - 0.6, NORTH, w=1.2, h=4.4)
        parts.drum_tower(sx * (XI - 0.4), YS, LOW - 1, LOW + P["gate_h"] - 1.5, 2.8)
    # the court gate itself is the hub's (docs/maps/README.md "Gates"): a clear flat apron 4 m deep here
    nk.light((0, yw + 3.5, LOW + 5.0), "#ffd39a", round(1.0 * P["low_light"], 2), 13)
    for sx in (-1, 1):
        parts.brazier(sx * (gx + 0.8), YS + 3.6, LOW, 0.9)

    # ---- west and east: thick walls stepping up with the hill, a gold-domed turret at every step,
    # open only at the posterns
    t = P["wall_t"]
    xc = XI + t / 2
    ys = [YS] + [YS + P["wall_seg"] * k for k in range(1, int((YN - YS) / P["wall_seg"]) + 1)] + [YN]
    ys = sorted(set(round(y, 3) for y in ys if YS <= y <= YN))
    ys[0] = round(ys[0] + P["seam_gap"], 3)
    py0, py1 = POSTERN_Y - POSTERN_W / 2 - 0.4, POSTERN_Y + POSTERN_W / 2 + 0.4
    segs = []
    for y0, y1 in zip(ys, ys[1:]):
        for a, b in ((y0, min(y1, py0)), (max(y0, py1), y1)):
            if b - a > 0.2:
                segs.append((a, b))
    for sx in (-1, 1):
        tops = []
        for y0, y1 in segs:
            lv = max(cell(sx * (XI - 0.5), y0 + 0.2, False), cell(sx * (XI - 0.5), y1 - 0.2, False))
            b_ = max(park.base(sx * X1, y0), park.base(sx * X1, y1))
            lo = min(cell(sx * (XI - 0.5), y0 + 0.2, False), park.base(sx * X1, y0)) - 1.0
            top = max(lv + P["wall_h"], b_ + 5.5)
            tops.append((y0, y1, top))
            x = sx * xc
            nk.box((t, y1 - y0, top - lo - 0.3), (x, (y0 + y1) / 2, lo), WALL)   # ends under the marble cap
            nk.box((t + 0.2, y1 - y0, 0.3), (x, (y0 + y1) / 2, top - 0.3), "marble")
            nk.box((t + 0.25, y1 - y0, 0.05), (x, (y0 + y1) / 2, top), "gold")
            nk.collider_box(x - sx * P["face_guard"] / 2, (y0 + y1) / 2, t + P["face_guard"], y1 - y0)     # with the niche surrounds inside
            nk.occluder((x, y0), (x, y1), lo, top)
            for k in range(int((y1 - y0) / 2.0)):
                yy = y0 + 1.0 + 2.0 * k
                nk.box((t, 1.0, 0.8), (x, yy, top + 0.05), WALL)
                if k % 2 == 0:
                    parts.bulb((x - sx * (t / 2 - 0.3), yy, top + 0.85), 0.8)
            parts.blind_arcade((sx * XI, y0), (sx * XI, y1), lv, top - 1.0, (-sx, 0), bay=3.4, lit=True)
        # turrets where the wall steps
        for (ya, yb, ta), (yc, yd, tb) in zip(tops, tops[1:]):
            if abs(yb - yc) < 0.01 and abs(ta - tb) > 0.4:
                parts.turret(sx * xc, yb, max(ta, tb) + 0.05, EAST if sx > 0 else WEST, P["turret_r"], lod=P["turret_lod"])
        nk.light((sx * (XI - 1.5), POSTERN_Y, POST + 4.0), "#ffc477", 0.9, 11)
    # the posterns: two-faced gates (court face inward), built here because the court comes first in park.ORDER
    gate = parts.asset("asset_gate")
    for pid in ("west_postern", "east_postern"):
        if gate:
            g = gate.portal_gate(pid, "court", lod=1, sign=True)
            gate.register(g)
            sg = (g.get("sign") or {}).get("a")
            if sg:
                nk.sign("The Gilded Court", sg["pos"], sg["yaw"], sg["w"], sg["h"], style="gold")
        else:
            sx = 1 if park.portal(pid)["x"] > 0 else -1
            parts.arch_wall((sx * xc, py0), (sx * xc, py1), POST, POST + 9.0, WALL, t, doors=[((py1 - py0) / 2, POSTERN_W, 3.6)],
                            trim="gold")
            parts.postern_cap(sx * xc, POSTERN_Y, POST + 9.4, EAST if sx > 0 else WEST, py1 - py0 + 1.2)
    # ---- north: a low wall with a balustrade behind the keep walk so it looks at the crag; corner towers
    gw2 = P["gatehouse"][0] / 2 + 0.5
    for sx in (-1, 1):
        xa, xb = sorted((sx * gw2, sx * XI))
        nk.box((xb - xa, Y1 - YN, RAMP - 6.2), ((xa + xb) / 2, (YN + Y1) / 2, 6.0), WALL)   # ends under the cap
        nk.box((xb - xa, Y1 - YN + 0.1, 0.2), ((xa + xb) / 2, (YN + Y1) / 2 + 0.05, RAMP - 0.2), "marble")   # starts at YN: no overlap with the keep walk's own paving
        parts.balus((xa, YN + 0.3), (xb, YN + 0.3), RAMP)
        parts.drum_tower(sx * (XI - 2.4), YN - 2.4, RAMP - 1, RAMP + 9.5, 2.6)


# ================================================================ 4. THE LOWER TERRACE
def lower():
    x0, x1, y0, y1 = P["pool"]
    rf = P["pool_fountain_r"]
    for sx in (-1, 1):
        xa, xb = sorted((sx * x0, sx * x1))
        jets = [(sx * (x0 + (x1 - x0) * (k + 0.5) / P["pool_jets"]), (y0 + y1) / 2) for k in range(P["pool_jets"])]
        parts.basin(xa, xb, y0, y1, LOW, jets=jets, id=f"court_pool_{'e' if sx > 0 else 'w'}")
        parts.round_fountain(sx * (x1 + rf + 0.6), (y0 + y1) / 2, LOW, rf, jets=10, id=f"court_low_fountain_{'e' if sx > 0 else 'w'}", lod=0 if rf >= P["fountain_lod_r"] else 1)
    # the foot of the water stair
    foot = F1 - run(MID - LOW)
    ww = P["water_w"] / 2 + 0.4
    parts.basin(-ww, ww, foot - 4.4, foot + 0.25, LOW, jets=[(0, foot - 2.2)], id="court_stair_foot")
    FACE_SKIP.append((-ww - 0.2, ww + 0.2, foot - 5, F1 + 1))
    TRIM_SKIP.append((-ww - 0.4, ww + 0.4, foot - 5, F1 + 0.3))
    # pavilions backing onto the middle terrace's face
    out = {}
    for k, (a, b, dome_r, h, accent) in enumerate(P["pavilions"]):
        for sx in (-1, 1):
            xa, xb = sorted((sx * a, sx * b))
            out[(sx, k)] = parts.pavilion(xa, xb, P["pavilion_y"], F1, LOW, h=h, dome_r=dome_r, accent=accent)
            top = LOW + h + 1.3
            # the flank that looks into the side flight's gap was a blank slab 8 m tall: the niches the land's faces wear
            if P["pavilion_flank_niches"]:
                fx = xa if (k == 1) == (sx > 0) else xb          # k 0: the face turned away from the axis, k 1: the one turned to it
                fo = (1 if fx == xb else -1, 0)
                fa, fb_ = (fx, out[(sx, k)]), (fx, F1)
                parts.blind_arcade(fa, fb_, LOW + 0.2, LOW + h - 1.0, fo, bay=3.0, lit="all")
                parts.wall_guard(fa, fb_, fo, P["face_guard"], LOW - 0.3, LOW + 3.5, inset=parts.arcade_inset(abs(fb_[1] - fa[1]), 3.0) + 0.45)
            FACE_SKIP.append((xa - 0.1, xb + 0.1, F1 - 1, F1 + 1))
            TRIM_SKIP.append((xa, xb, F1 - 1, F1 + 0.3))
            if top > MID + 1.5:
                parts.blind_arcade((xa, F1), (xb, F1), MID, top, (0, 1), bay=3.4, lit=True)
                nk.box((xb - xa, 0.2, 0.12), ((xa + xb) / 2, F1 + 0.1, MID + 0.5), "gold")
                parts.banner((xa + xb) / 2, F1 + 0.12, top - 0.2, NORTH, w=1.1, h=min(2.9, top - MID - 1.0), emblem=False)
    # shops in the loggias of the two inner pavilions
    ia, ib = P["pavilions"][0][:2]
    ic = (ia + ib) / 2
    for sx, sid, name, goods, acc in ((-1, "armoury", "Armoury Atelier", "armour", "velvet_red"),
                                      (1, "voss_vow", "Varrow & Vow", "quills", "velvet_purple")):
        parts.placed(LOW, L.dress_shop, sid, name, sx * ic, out[(sx, 0)] - 0.05, SOUTH, goods, accent=acc, sub="",
                     counters=((-3.0, 2.2), (3.0, 2.2)), sign_z=4.2, sign_w=3.6, sign_out=0.4, customer=3.6, awning=False)
        nk.light((sx * ic, P["pavilion_y"] + 0.8, LOW + 4.5), "#ffcf8a", round(1.0 * P["low_light"], 2), 9)
    # the Marble Kiosk in the west corner, the poster wall in the east one
    parts.placed(LOW, L.stall, "marble_kiosk", "Marble Kiosk", -XI + P["kiosk"][0], P["kiosk"][1], EAST, "tarts", sub="")
    framed("zone_court", (XI - 0.05, (y1 + P["pavilion_y"]) / 2, LOW + 3.2), WEST, 3.4, 2.4)
    nk.light((-XI + P["kiosk"][0] + 1.6, P["kiosk"][1], LOW + 3.6), "#ffc477", round(0.8 * P["low_light"], 2), 8)
    # the quest board and the passport lectern at the feet of the twin stairs
    sxx = P["stair_x"] + P["stair_w"] / 2
    parts.placed(LOW, L.board, -(sxx + 1.7), P["pavilion_y"] - 0.6, 0.15, "Quest Board", "", w=2.6)
    parts.placed(LOW, L.lectern, "court", sxx + 2.6, P["pavilion_y"] - 0.6, -0.15)


# ================================================================ 5. THE STAIRS AND THE WATER STAIR
def stairs():
    for s in STAIRS:
        a, b, w, kind = s["a"], s["b"], s["w"], s["kind"]
        if kind == "diag":
            continue
        cheek = "marble" if kind in ("grand", "side", "box") else None
        parts.stairs(a, b, w, "marble_dark" if kind == "box" else "marble", side="marble", cheek=cheek, cheek_h=0.95)
        FACE_SKIP.append(rect_of(s, 0.6))
        TRIM_SKIP.append(rect_of(s, 0.0))
        if kind == "tier":       # a flight in a cut between two walls: lantern glows and small pools along both
            light = parts.asset("nklight")
            for k in (-1, 1) if light else ():
                o = k * (w / 2 - 0.12)
                light.stair_lights((a[0], a[1] + o, a[2]), (b[0], b[1] + o, b[2]), spacing=P["lamp_step"] / 3)
        if kind in ("grand", "side"):
            # piers with lanterns at the foot, crimson runner, cypress pairs
            ux, uy = unit(b[0] - a[0], b[1] - a[1])
            for k in (-1, 1):
                px, py = a[0] - uy * k * (w / 2 + 0.2) - ux * 0.4, a[1] + ux * k * (w / 2 + 0.2) - uy * 0.4
                parts.pier(px, py, a[2], h=1.6, w=0.7, lamp=1.05)
                nk.collider_circle(px, py, 0.5, z0=a[2] - 1, z1=a[2] + 3)
            n = max(1, round((b[2] - a[2]) / P["rise"]))
            for i in range(n):
                ya, yb = a[1] + (b[1] - a[1]) * i / n, a[1] + (b[1] - a[1]) * (i + 1) / n
                zt = a[2] + (b[2] - a[2]) * (i + 1) / n + 0.02
                hw = (P["carpet"][1] if kind == "grand" else w * 0.4) / 2
                zr = a[2] + (b[2] - a[2]) * i / n
                nk.add([(a[0] - hw, ya, zt), (a[0] + hw, ya, zt), (a[0] + hw, yb, zt), (a[0] - hw, yb, zt),
                        (a[0] - hw, ya - 0.018, zr), (a[0] + hw, ya - 0.018, zr), (a[0] + hw, ya - 0.018, zt), (a[0] - hw, ya - 0.018, zt)],
                       [[0, 1, 2, 3], [4, 5, 6, 7]], parts.CARPET)          # the tread and the riser under it
        if kind == "rampart":
            sx = 1 if a[0] > 0 else -1
            yb_ = a[1] - w / 2 - 0.2
            parts.balus((a[0], yb_), (b[0], yb_), a[2], collide=False)
            L_ = abs(b[0] - a[0])
            for k in range(9):
                xa, xb = a[0] + (b[0] - a[0]) * k / 9, a[0] + (b[0] - a[0]) * (k + 1) / 9
                nk.box((abs(xb - xa), 0.3, 0.9), ((xa + xb) / 2, yb_, a[2] + (RAMP - a[2]) * (k + 1) / 9 - 0.1), "marble")
            nk.collider_box((a[0] + b[0]) / 2, yb_, L_ + 0.2, 0.4, z0=a[2] - 0.5, z1=RAMP + 1.6)
            xa, xb = sorted((b[0], sx * XI))
            nk.deck([(xa, yb_ + 0.15), (xb, yb_ + 0.15), (xb, F3), (xa, F3)], RAMP, "marble", to_ground=True, side="marble")
            nk.collider_box((xa + xb) / 2, yb_ - 0.05, xb - xa, 0.3, z0=RAMP - 0.5, z1=RAMP + 1.5)
            FACE_SKIP.append((xa - 0.5, xb + 0.5, yb_, F3 + 1.0))
    # the diagonal stair: two flights on one line, cut into the terraces, balustrades where it drops away
    for s, _ in NOTCH:
        a, b = s["a"], s["b"]
        diag = s["kind"] == "diag"
        if diag:
            parts.stairs(a, b, s["w"], "marble", side="marble")
        L_ = math.hypot(b[0] - a[0], b[1] - a[1])
        ux, uy = unit(b[0] - a[0], b[1] - a[1])
        for k in (-1, 1):
            nx_, ny_ = -uy * k, ux * k
            off = s["w"] / 2 + 0.25
            pts = []
            for i in range(int(L_ / 0.5) + 2):
                t = min(L_, i * 0.5)
                x, y = a[0] + ux * t + nx_ * off, a[1] + uy * t + ny_ * off
                zs = a[2] + (b[2] - a[2]) * t / L_
                adj = cell(x + nx_ * 0.6, y + ny_ * 0.6, notch=False)
                pts.append((x, y, adj if adj - zs > 0.6 else None))
            seg = []
            for p in pts + [(0, 0, None)]:
                if p[2] is not None and (not seg or abs(seg[-1][2] - p[2]) < 0.1):
                    seg.append(p)
                    continue
                if len(seg) >= 2:
                    parts.balus(seg[0][:2], seg[-1][:2], seg[0][2])
                seg = [p] if p[2] is not None else []
            # the sides of the cut: where the terrace stands above the flight, a coping at the terrace's level down to
            # the flight (the wall of the cut); where the flight stands above the ground, a broad sloped cheek. Both
            # bury the 1 m ground cells' saw-tooth edge along a flight that crosses them at an angle.
            T = P["cut_coping"]
            groups = []
            nseg = max(1, int(math.ceil(L_ / 0.5)))
            for i in range(nseg):
                t0, t1 = L_ * i / nseg, L_ * (i + 1) / nseg
                tm = (t0 + t1) / 2
                xm, ym = a[0] + ux * tm + nx_ * (s["w"] / 2 + T / 2), a[1] + uy * tm + ny_ * (s["w"] / 2 + T / 2)
                zs = a[2] + (b[2] - a[2]) * tm / L_
                adj = cell(xm, ym, notch=False)
                mode = None if band(xm, ym) or abs(xm) > XI - 0.2 else ("high", adj) if adj > zs - 0.13 else ("low", 0) if adj < zs - 0.35 else None
                if groups and groups[-1][0] == mode:
                    groups[-1][2] = t1
                    groups[-1][3] = min(groups[-1][3], adj)
                else:
                    groups.append([mode, t0, t1, adj])
            for mode, t0, t1, lo_ in groups:
                if mode is None or t1 - t0 < 0.3:
                    continue
                off_c = s["w"] / 2 + T / 2
                p = (a[0] + ux * t0 + nx_ * off_c, a[1] + uy * t0 + ny_ * off_c, 0)
                q = (a[0] + ux * t1 + nx_ * off_c, a[1] + uy * t1 + ny_ * off_c, 0)
                z0_, z1_ = a[2] + (b[2] - a[2]) * t0 / L_, a[2] + (b[2] - a[2]) * t1 / L_
                if mode[0] == "high":
                    zt = mode[1] + 0.02
                    nk._wall_seg(p, q, T, z0_ - 0.5, z0_ - 0.5, zt, zt, parts.BORDER)
                    h_ = T / 2
                    nk.walk([(p[0] - nx_ * h_, p[1] - ny_ * h_, zt), (q[0] - nx_ * h_, q[1] - ny_ * h_, zt),
                             (q[0] + nx_ * h_, q[1] + ny_ * h_, zt), (p[0] + nx_ * h_, p[1] + ny_ * h_, zt)][::(1 if k > 0 else -1)])
                else:
                    nk._wall_seg(p, q, T, lo_ - 0.5, lo_ - 0.5, z0_ + 0.1, z1_ + 0.1, "marble")
                    nk.collider_box((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, t1 - t0, T, math.atan2(uy, ux), z0=lo_ - 0.5, z1=z1_ + 0.9)
            # lamps on piers every 4 m along the low cheek
            for t in ([i * 4.0 + 1.0 for i in range(int(L_ / 4.0) + 1)] if diag else []):
                if t > L_:
                    continue
                x, y = a[0] + ux * t + nx_ * (off - 0.1), a[1] + uy * t + ny_ * (off - 0.1)
                zs = a[2] + (b[2] - a[2]) * t / L_
                z0 = min(zs - 0.2, cell(x, y, notch=False))
                parts.pier(x, y, z0, h=zs + 1.1 - z0, w=0.5, lamp=0.85)
                nk.collider_circle(x, y, 0.35, z0=zs - 1, z1=zs + 2.5)
        # a threshold slab at each free end of a diagonal flight, over the cells its cut leaves sunk there
        for end, (ex, ey, ez), sg in (("foot", a, -1), ("head", b, 1)) if s["kind"] in ("diag", "tier") else ():
            if any(o is not s and min(math.hypot(o["a"][0] - ex, o["a"][1] - ey), math.hypot(o["b"][0] - ex, o["b"][1] - ey)) < 0.3
                   for o, _ in NOTCH):
                continue                                           # another flight carries on from here
            d_ = P["cut_coping"]
            hw_ = s["w"] / 2 + d_
            cxs, cys = ex + sg * ux * d_ / 2, ey + sg * uy * d_ / 2
            corners = [(cxs + i * -uy * hw_ + j * ux * d_ / 2, cys + i * ux * hw_ + j * uy * d_ / 2) for i, j in ((1, -1), (-1, -1), (-1, 1), (1, 1))]
            lo_ = min([cell(x_, y_, notch=False) for x_, y_ in corners] + [ez])
            zt = ez + 0.02
            nk.extrude(corners, ez - lo_ + 0.45, (0, 0, zt - (ez - lo_) - 0.45), parts.BORDER)
            nk.walk([(x_, y_, zt) for x_, y_ in corners])
    # the water stair between the twin flights, its basins on the landing and at the top
    ww = P["water_w"] / 2
    parts.water_stair(-ww, ww, F1 - run(MID - LOW) + 0.25, LOW + 0.4, F1, MID + 0.4, steps=10, id="court_water_stair_1")
    parts.basin(-ww - 0.4, ww + 0.4, F1, F2 - run(UP - MID), MID, jets=[(0, (F1 + F2 - run(UP - MID)) / 2)], id="court_landing")
    parts.water_stair(-ww, ww, F2 - run(UP - MID), MID + 0.4, F2, UP + 0.4, steps=10, id="court_water_stair_2")
    hp = P["head_pool"]
    hj = P["head_pool_jets"]
    parts.basin(-ww - 0.4, ww + 0.4, F2, F2 + hp, UP, jets=[(-hj, F2 + hp / 2), (hj, F2 + hp / 2)] if hj else [], id="court_head_pool",
                spout=0.5)
    FACE_SKIP.append((-ww - 0.6, ww + 0.6, F1 - 1, F2 + hp + 0.4))
    TRIM_SKIP.append((-ww - 0.4, ww + 0.4, F2 - run(UP - MID) - 1, F2 + 0.3))     # the water stair's head against the f2 face
    nk.light((0, (F1 + F2) / 2 - 3, MID + 2.5), "#bfe6ff", 0.8, 11)


def carpets():
    """The crimson carpet of the sheet: up the axis from the gate, branching to the twin stairs (whose runners carry
    it up), across each landing, and from the head of the stairs up the aisle to the stage. Laid over the paving."""
    cw, bw, ge = P["carpet"]
    sx_ = P["stair_x"]
    g = [s for s in STAIRS if s["kind"] == "grand" and s["a"][0] > 0]
    f1 = [s for s in g if s["a"][2] == LOW][0]
    f2 = [s for s in g if s["a"][2] == MID][0]

    def gold(x0, x1, y0, y1, z):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        nk.add([(x0, y0, z + 0.04), (x1, y0, z + 0.04), (x1, y1, z + 0.04), (x0, y1, z + 0.04)], [[0, 1, 2, 3]], parts.GILT)

    def strip(x0, x1, y0, y1, z, edges="we"):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        nk.add([(x0, y0, z + 0.02), (x1, y0, z + 0.02), (x1, y1, z + 0.02), (x0, y1, z + 0.02)], [[0, 1, 2, 3]], parts.CARPET)
        if "w" in edges:
            gold(x0, x0 + ge, y0, y1, z)
        if "e" in edges:
            gold(x1 - ge, x1, y0, y1, z)
    xo, xi = sx_ + bw / 2, sx_ - bw / 2
    # lower terrace: gate -> the cross before the water stair's pool -> the two stair feet
    yc = f1["a"][1] - 4.4 - 0.9 - bw
    strip(-cw / 2, cw / 2, YS - 1.5, yc, LOW)
    strip(-xo, xo, yc, yc + bw, LOW)
    gold(-xi, xi, yc + bw - ge, yc + bw, LOW)
    for sx in (-1, 1):
        gold(sx * cw / 2, sx * xo, yc, yc + ge, LOW)
        strip(sx * sx_ - bw / 2, sx * sx_ + bw / 2, yc + bw, f1["a"][1], LOW)
        strip(sx * sx_ - bw / 2, sx * sx_ + bw / 2, f1["b"][1], f2["a"][1], MID)          # the landing between the flights
    # upper terrace: the stair heads -> the cross behind the head pool -> the aisle to the stage
    yu = F2 + P["head_pool"] + 0.5
    strip(-xo, xo, yu, yu + bw, UP)
    gold(-xi, xi, yu, yu + ge, UP)
    strip(-cw / 2, cw / 2, yu + bw, P["stage_y"] - 2.2, UP)
    for sx in (-1, 1):
        strip(sx * sx_ - bw / 2, sx * sx_ + bw / 2, f2["b"][1], yu, UP)
        gold(sx * cw / 2, sx * xo, yu + bw - ge, yu + bw, UP)


# ================================================================ 6. THE MIDDLE TERRACE
def middle(cap):
    lx, ly, ls, lh = P["lions"]
    for sx in (-1, 1):
        parts.lion_monument(sx * lx, ly, MID, SOUTH, ls, lh)
        nk.light((sx * lx, ly - 3.2, MID + lh + 3.5), "#ffd9a8", 0.7, 9)
    for k, (x, y, r) in enumerate(P["mid_fountains"]):
        parts.round_fountain(x, y, MID, r, jets=8, id=f"court_mid_fountain_{k}", lod=0 if r >= P["fountain_lod_r"] else 1)
    # Swan Step: between the tier's face and the west twin stair, gilt swans either side
    swx = (TX1 + (-P["stair_x"] - P["stair_w"] / 2)) / 2 - 0.4
    swy = (TY0 + F2) / 2 - 2.4
    parts.placed(MID, L.stall, "swan_step", "Swan Step", swx, swy, EAST, "macarons", c1="velvet_pink", sub="")
    for dy in (-3.0, 3.0):
        p = V(swx + 0.3, swy + dy, MID)
        nk.box((0.9, 0.9, 0.55), p, "marble", bevel=0.08)
        L.swan(L.frame(p + V(0, 0, 0.5), EAST + (0.5 if dy > 0 else -0.5)))
        nk.collider_circle(p.x, p.y, 0.6, z0=MID - 1, z1=MID + 2.5)
    nk.light((swx + 1.1, swy, MID + 4.0), "#ffd9a8", 0.8, 10)
    # the knight's post
    kx, ky = P["knight"]
    pr = P["post_r"]
    nk.disc(pr, (kx, ky, LOW + 0.046), "marble_dark")
    nk.disc(pr - 0.15, (kx, ky, LOW + 0.05), "marble")
    nk.disc(pr, (kx, ky, LOW + 0.054), "gold", inner=pr - 0.12)
    nk.disc(pr * 0.6, (kx, ky, LOW + 0.054), "gold", inner=pr * 0.6 - 0.1)
    nk.light((kx, ky, LOW + 4.0), "#ffd9a8", round(0.8 * P["low_light"], 2), 8)
    # the Guild Dais: the winged greatsword, with box hedges round it
    c = L.VALKYRIE - L.face_vec(L.VALKYRIE_YAW) * 6.4
    dx, dy, dl = P["dais"]
    dz = LEVEL[dl]
    parts.take_to(cap, (c.x, c.y, 3.9), (c.x, c.y), (dx, dy), -0.1, dz, skip_kinds=("PATH", "LIGHT"), zmin=0.03,
                  skip_mats=SHARDS)
    nk.collider_circle(dx, dy, 2.3, z0=dz - 1, z1=dz + 5)
    nk.light((dx + 2.0, dy - 2.3, dz + 4.5), "#ffd9a8", 0.9, 12)
    # the carousel under its rotunda, on a stepped plinth
    rx, ry, rr, rh, rn = P["rotunda"]
    parts.take_to(cap, (24, 92, 10.6), (24, 92), ROT, 0.0, ROT_FLOOR, skip_kinds=("PATH", "LIGHT", "PROP"), zmin=0.03)
    parts.take_to(cap, (24, 92, 10.6), (24, 92), ROT, 0.0, ROT_FLOOR, kinds=("RIDE",), geometry=False, dyn=False)

    def clip(px, py):
        if py > BY0 - 0.2 and px < BX1 + 0.3:
            px = max(px, BX1 + 0.3)
        return (min(XI - 0.3, px), min(FE - 0.25, py))
    riser, tread, n = ROT_STEP
    seg = 28
    for k in range(n + 1):
        r_in = 0.0 if k == 0 else rr + P["rotunda_apron"] + tread * (k - 1)
        r_out = rr + P["rotunda_apron"] + tread * k
        zt = ROT_FLOOR - riser * k - (0.02 if k == 0 else 0.0)
        zt = max(zt, MID + 0.02)    # the last tread must not lie in the terrace's own plane (z-fight with the checker)
        for i in range(seg):
            t0, t1 = i / seg * TAU, (i + 1) / seg * TAU
            if k == 0:
                poly = [clip(rx, ry), clip(rx + r_out * math.cos(t0), ry + r_out * math.sin(t0)), clip(rx + r_out * math.cos(t1), ry + r_out * math.sin(t1))]
            else:
                poly = [clip(rx + r_in * math.cos(t0), ry + r_in * math.sin(t0)), clip(rx + r_out * math.cos(t0), ry + r_out * math.sin(t0)),
                        clip(rx + r_out * math.cos(t1), ry + r_out * math.sin(t1)), clip(rx + r_in * math.cos(t1), ry + r_in * math.sin(t1))]
            nk.deck(poly, zt, "marble" if k else "plaza_stone", thick=zt - MID + 0.2, side="marble")
        if k:
            nk.torus(r_out - 0.02, 0.035, (rx, ry, zt + 0.01), "gold", seg=28, sides=3)
    parts.rotunda(rx, ry, ROT_FLOOR, r=rr, h=rh, n=rn, gap=PI)
    # a ring of lamp posts and banners on the outer step
    for i in range(12):
        a = (i + 0.5) / 12 * TAU
        px, py = rx + (ROT_R - 0.45) * math.cos(a), ry + (ROT_R - 0.45) * math.sin(a)
        if py > FE - 1.0 or (py > BY0 - 1 and px < BX1 + 1) or px > XI - 0.8 or py < F1 + 3.5 or not clear_of_lanes(px, py, 0.9):
            continue
        nk.put("lamp", px, py, a, ref=MID + riser)
    nk.light((rx, ry, ROT_FLOOR + 7.5), "#ffbd6a", 1.6, 18)
    nk.light((rx - ROT_R - 0.5, ry, MID + 4.5), "#ff9ad0", 0.8, 10)
    # the queue: a gilt hoop at the foot of the plinth on the west side
    qx = rx - ROT_R - 0.9
    nk.arch(2.6, 2.3, 0.09, 0.09, (qx, ry, MID), "gold", yaw=EAST, seg=12)
    for sy in (-1, 1):
        nk.collider_circle(qx, ry + sy * 1.35, 0.12, z0=MID - 1, z1=MID + 3)
    # the poster of the knight on the bastion's south face
    framed("poster_valkyrie", ((BX0 + BX1) / 2, BY0 - 0.06, MID + 2.8), SOUTH, 2.4, 3.4)


# ================================================================ 7. THE UPPER TERRACE
def upper(cap):
    sy = P["stage_y"]
    # the ceremonial stage against the rampart: the old charm steps, inside a gold proscenium
    parts.take_to(cap, (-10.4, 10.4, 103.2, 111.2), (0, 106.8), (0, sy - 4.95), 0.0, UP, skip_kinds=("PATH", "LIGHT"), zmin=0.03,
                  skip_mats=SHARDS)
    nk.mark("SHOW", "changing", (0, STAGE_C[1] - P["seating"][0] + 1.2, UP), NORTH)
    w = P["stage_w"]
    res = parts.proscenium(0, F3 - 1.3, UP, w=w, h=P["stage_h"], angels=P["angel_h"] if GARDEN else 2.0, floor_h=0.4, apron=0.0)
    if not (isinstance(res, dict) and "stage_floor" in res):
        Mc = L.frame((0, sy, 0))
        op = w - 4.0
        L.curtain(-op / 2, op / 2, 0.0, UP, UP + P["stage_h"] - 2.0, "velvet_red", folds=14, amp=0.14, M=Mc)
        for i in range(4):
            x0 = -op / 2 + i * op / 4
            L.swag(x0, x0 + op / 4, -0.25, UP + P["stage_h"] - 1.8, 1.0, "velvet_red", M=Mc, depth=0.35)
    nk.light((0, sy - 7.5, UP + 6.5), "#ffe0b0", 1.6, 16)
    nk.light((0, sy - 13.0, UP + 7.0), "#ffd39a", 1.2, 16)
    # five low red steps rising TO the stage, open on the axis (the stair head looks straight at the stage)
    r0, rows, depth, rise, arc, aisle = P["seating"]
    parts.low_steps(STAGE_C[0], STAGE_C[1], UP, r0, rows, depth, rise, a0=270.0 - arc / 2, a1=270.0 + arc / 2, gap=aisle)
    # the throne on the west side, facing the axis
    TH = P["throne"]
    n0 = {k: len(b["v"]) for k, b in nk._buckets.items()}
    parts.take_to(cap, (-34.3, -21.5, 87.4, 100.6), (-29, 94), TH, -PI / 2, UP, skip_kinds=("PATH", "LIGHT", "COLLIDER"), zmin=0.03,
                  skip_mats=SHARDS)
    # the throne's own collider was one 12.1 x 8.8 m box, 2 m wider each side and 3 m deeper in front than what is drawn (invisible
    # walls all round it): four boxes that follow the footprint measured from the built mesh (wings, seat, the back row)
    for bx, by, bw, bd in ((-22.75, 89.9, 1.2, 5.2), (-14.95, 89.9, 1.6, 5.2), (-19.0, 89.2, 3.6, 5.0), (-19.0, 92.1, 12.2, 1.6)):
        nk.collider_box(bx, by, bw, bd, z0=UP - 1, z1=UP + 5.5)
    vs = [v for k, b in nk._buckets.items() for v in b["v"][n0.get(k, 0):]]
    if vs:
        print("THRONE BBOX", round(min(v.x for v in vs), 1), round(max(v.x for v in vs), 1), round(min(v.y for v in vs), 1),
              round(max(v.y for v in vs), 1))
    parts.take_to(cap, (-34.3, -21.5, 87.4, 100.6), (-29, 94), TH, -PI / 2, UP, kinds=("SEAT", "PHOTO"), geometry=False, dyn=False)
    nk.light((TH[0], TH[1] - 4.0, UP + 6.0), "#ffc477", 1.3, 14)
    nk.light((TH[0], TH[1] + 2.0, UP + 7.5), "#b98aff", 0.8, 10)
    # the garden fountains, west and east
    fx, fy, fr = P["up_fountain"]
    parts.round_fountain(fx, fy, UP, fr, jets=8, id="court_up_fountain_w", lod=0 if fr >= P["fountain_lod_r"] else 1)
    fx, fy, fr = P["east_fountain"]
    fz = cell(fx, fy, notch=False)
    parts.round_fountain(fx, fy, fz, fr, jets=8, id="court_up_fountain_e", lod=0 if fr >= P["fountain_lod_r"] else 1)
    nk.light((fx, fy - 2.5, fz + 3.5), "#ffd9a8", 0.7, 9)
    # free-standing rose tunnels at the front of the upper terrace
    kit = parts.asset("asset_court_kit")
    for cx, y, n, bay in P["pergolas"]:
        L_ = n * bay
        pz = cell(cx, y, notch=False)
        if kit:
            res = kit.pergola(cx, y, pz, 0.0, length=L_, bay=bay, roses=0 if GARDEN else P["pergola_roses"], seed=int(cx))
            if GARDEN:   # climbing roses up every second post and along both beams
                for sy in (-1, 1):
                    yb = y + sy * 1.45
                    GARDEN.rose_climber([(cx - L_ / 2, yb, pz + 3.0), (cx + L_ / 2, yb, pz + 3.0)], density=P["pergola_roses"] / 2,
                                        drape=0.5, seed=int(cx) + sy + 5, lod=P["garden_lod"])
                    for i in range(0, n + 1, 2):
                        px = cx - L_ / 2 + i * bay
                        GARDEN.rose_climber([(px, yb, pz + 0.2), (px, yb, pz + 3.0)], width=0.5, seed=i + 7, lod=P["garden_lod"])
            w = 3.2
            for i in range(n + 1):
                for sy in (-1, 1):
                    nk.collider_circle(cx - L_ / 2 + i * bay, y + sy * (w / 2 - 0.2), 0.2, z0=pz - 1, z1=pz + 3)
        else:
            parts.pergola(cx - L_ / 2, cx + L_ / 2, y, pz, bay)
    # poster of Astraea on the rampart face
    framed("poster_astraea", (TH[0] + 8.5, F3 - 0.1, UP + 2.8), SOUTH, 2.4, 3.4)


# ================================================================ 8. GAZEBOS
def gazebos():
    for x, y, lv, r, yaw in P["gazebos"]:
        z = LEVEL[lv]
        z = cell(x, y, notch=False) if lv == "up" else z      # the upper terrace has two shelves in the east
        parts.gazebo(x, y, z, r, n=P["gazebo_cols"], yaw=yaw)
        nk.light((x, y, z + 3.2), "#ffd9a8", 0.6, 8) if lv != "ramp" and r >= 1.8 else None


# ================================================================ 9. THE KEEP WALK, THE GATEHOUSE, THE CRAG AND THE CASTLE
def rampart():
    gw, gh, dw, dh, gd = P["gatehouse"]
    gy = P["gatehouse_y"]
    zf = RAMP + 1.2
    half = gw / 2
    body = half - 3.0
    # the body: an ivory block, its front a lit arcade over a gold door, crenels, banners, the crown
    nk.box((2 * body, gd, gh + 2), (0, gy + gd / 2, RAMP - 2), WALL)
    nk.collider_box(0, gy + gd / 2, 2 * body, gd, z0=RAMP - 2, z1=RAMP + gh)
    nk.occluder((-body + 0.5, gy + 1), (body - 0.5, gy + 1), RAMP, RAMP + gh - 1)
    nk.deck([(-dw, gy - 1.0), (dw, gy - 1.0), (dw, gy + 0.01), (-dw, gy + 0.01)], zf, "marble", to_ground=True, side="marble")
    M = L.frame((0, gy - 0.02, 0))
    parts.door_panels(M, dw, dh - dw / 2, zf)                 # 2 x 4 raised panels, a centre seam, studs
    parts.fanlight(M, dw / 2, zf + dh - dw / 2)                # the lit fanlight over it
    nk.light((0, gy - 2.0, zf + dh - 1.0), "#ffd39a", 0.8, 8)
    L.arch_band(dw / 2 + 0.2, zf + dh - dw / 2, dw / 2 + 0.2, 0.3, 0.3, "marble", M, seg=16)
    L.arch_band(dw / 2 + 0.45, zf + dh - dw / 2, dw / 2 + 0.45, 0.12, 0.34, "gold", M, seg=16)
    for k in range(17):
        a = PI * k / 16
        parts.bulb((0 + (dw / 2 + 0.7) * math.cos(a), gy - 0.3, zf + dh - dw / 2 + (dw / 2 + 0.7) * math.sin(a)), 0.7)
    nk.box((2 * body + 0.4, 0.3, 0.4), (0, gy - 0.1, RAMP + gh - 3.2), "gold")
    parts.blind_arcade((-body, gy), (-dw / 2 - 1.2, gy), zf, RAMP + gh - 3.4, (0, -1), bay=2.2, lit=True)
    parts.blind_arcade((dw / 2 + 1.2, gy), (body, gy), zf, RAMP + gh - 3.4, (0, -1), bay=2.2, lit=True)
    parts.blind_arcade((-body, gy), (body, gy), RAMP + gh - 3.0, RAMP + gh - 0.4, (0, -1), bay=2.0, lit=True)
    for xa_, xb_ in ((-body, -dw / 2 - 1.2), (dw / 2 + 1.2, body)):      # the niche surrounds of the front hang over the walk: solid to the walker
        parts.wall_guard((xa_, gy), (xb_, gy), (0, -1), P["face_guard"], RAMP - 0.3, RAMP + 3.2, inset=parts.arcade_inset(abs(xb_ - xa_), 2.2) + 0.45)
    parts.crenels((-body, gy + 0.3), (body, gy + 0.3), RAMP + gh, h=0.9, mat=WALL, thick=0.8, collide=False)
    for x, _ in spaced((-body, 0), (body, 0), 1.9):
        parts.bulb((x, gy + 0.1, RAMP + gh + 1.45), 0.8)
    L.crown(0, RAMP + gh + 1.6, 3.2, L.frame((0, gy + 0.4, 0)), y=0.0)
    L.phoenix(0, RAMP + gh - 1.8, 1.4, L.frame((0, gy - 0.05, 0)), y=-0.02)
    for sx in (-1, 1):
        parts.banner(sx * (dw / 2 + 2.6), gy - 0.05, RAMP + gh - 3.5, SOUTH, w=1.8, h=9.0)
        parts.drum_tower(sx * (half - 2.6), gy + 1.8, RAMP - 2, RAMP + gh + 3.0, 2.6)
    nk.light((0, gy - 4.0, RAMP + 6.0), "#ffe0b0", 1.3, 16)
    # knights in marble flank the steps; braziers, benches, lamps along the walk
    stx, sty, sts = P["statues"]
    for sx in (-1, 1):
        if GARDEN:
            res = GARDEN.knight(sx * stx, sty, RAMP, SOUTH, height=P["knight_h"], mirror=sx > 0, cape=True, plume=True)
            cx_, cy_, cr = res["collider"]
            nk.collider_circle(cx_, cy_, max(cr, 0.8), z0=RAMP - 1, z1=RAMP + P["knight_h"])
            nk.light(res["uplight"]["pos"], res["uplight"]["color"], 0.9, 8)
        else:
            parts.statue(sx * stx, sty, RAMP, SOUTH, sts)
        clear = lambda x_: all(abs(x_ - g_[0]) > g_[3] + 2.0 for g_ in P["gazebos"] if g_[2] == "ramp")   # noqa: E731
        for x in P["walk_dress"][0]:
            if clear(sx * x):
                parts.brazier(sx * x, YN - 1.4, RAMP, 1.0)
        for x in P["walk_dress"][1]:
            if clear(sx * x):
                nk.put("bench", sx * x, YN - 0.9, SOUTH)
    for x in spaced((-XI, 0), (XI, 0), P["lamp_step"] * 1.4):
        if abs(x[0]) > half + 1.5 and all(abs(x[0] - g_[0]) > g_[3] + 1.5 for g_ in P["gazebos"] if g_[2] == "ramp"):
            nk.put("lamp_double", x[0], YN - 0.6)
    # Fountain Cups, a stall on the keep walk looking down the axis
    parts.placed(RAMP, L.stall, "fountain_cups", "Fountain Cups", 18.5, 98.4, SOUTH, "cups", c1="velvet_purple", sub="")
    nk.light((-24.0, 98.0, RAMP + 4.0), "#ffc477", 0.9, 14)
    nk.light((24.0, 98.0, RAMP + 4.0), "#ffc477", 0.9, 14)
    # the crag, its falls and the castle: skyline pieces, seen over the low north wall from every terrace
    castle = parts.asset("asset_castle")
    cx, cy = P["castle"]
    if castle:
        g = castle.build_summit(cx, cy, RAMP, group=nk.sky(), crag={"lod": P["crag_lod"], "pines": P["crag_pines"],
                                                                    "lip_lamps": P["crag_lamps"], "rock_palette": "court"})
        nk.sky(False)
        light = parts.asset("nklight")
        if light and g["crag"].get("searchlights"):
            light.searchlights(g["crag"]["searchlights"], seed=P["seed"])
        # the falls: white strands from the carved notches, leaps and plunge mist, a WATER sheet per pool
        if hasattr(castle, "mark_falls"):
            castle.mark_falls(g)
        ni, nd, nc, ns = P["fall_niche_light"]
        if light and ni > 0:                # the dark channels behind the falls: lit from the lip line, under each leap
            for lip in g["crag"].get("lips", []):
                lx, ly, lz = lip["pos"]
                light.niche_light((lx, ly, lz - min(nd, lip["drop"] * 0.35)), color=nc, intensity=ni, size=ns)
        # the castle's floodlights (real lights, warm), aimed from its own anchors
        for f in g["castle"].get("floodlights", []):
            nk.light(f["pos"], "#ffd9a8", 1.4, 22)
    else:
        g = nk.sky()
        yc = P["crag_front"]
        parts.crag(-50.0, 50.0, yc, 165.0, CRAG, 6.0, seed=P["seed"], group=g)
        nk.sky(False)
        for x, w in P["falls"]:
            parts.fall(x, yc + 0.7, CRAG - 1.0, CRAG - RAMP + 4, w)
        nk.lt("castle_royal", cx, cy, SOUTH, 1.0, z=CRAG, plinth=None, collide=False, vis="sky")


# ================================================================ 10. THE TWO NOOKS
def nooks():
    # ---- POSTERN POCKET: the walled corner of the west tier over the lower terrace, open to the garden
    px, py = (PX0 + 2.4, (F1 + TY0) / 2 + 0.2)
    nk.put("ivy_wall", PX0 + 0.1, py, EAST, 1.3, ref=POST)
    for y in (F1 + 0.8, TY0 - 0.6):
        nk.put("bush_rose", PX0 + 0.7, y, R.uniform(0, TAU), 1.0, ref=POST)
    cypress(PX1 - 0.6, F1 + 0.7, 1.2, ref=POST)
    cypress(PX1 - 0.6, TY0 - 0.6, 1.2, ref=POST)
    nk.light((px + 1.0, py, POST + 2.6), "#ffb0d0", 0.8, 8)
    nk.emitter("fireflies", (px + 1.0, py, POST + 1.2), radius=3.0)
    nk.date_spot("postern_pocket", (px, py, POST), EAST, mascot="valkyrie", name="Postern Pocket", style="bench")
    # ---- THE UNLIT BOX: a dark theatre box over the east side of the steps, looking at the stage and the keep
    a, b, y0, y1 = BX0 + 0.2, BX1 - 0.2, BY0 + 0.2, FE - 0.2
    # the box's rails along its south, east and west faces are the faces() balustrades (the same line, 5 cm apart: two
    # rails in one plane z-fought); only the north rail, which has no face under it, is laid here
    if not P["east_tier"]:                      # with the shelf the box is open to it on the north
        st_ = [s_ for s_ in STAIRS if s_["kind"] == "box"][0]
        parts.balus((a, y1), (st_["a"][0] - st_["w"] / 2 - 0.2, y1), BOX)
    for x, y in ((a, y0), (b, y0), (a, y1), (b, y1)):
        nk.box((0.55, 0.55, 1.4), (x, y, BOX), "marble", bevel=0.05)
        nk.sphere(0.22, (x, y, BOX + 1.55), "gold", seg=8, rings=5)
    Mb = L.frame((b - 0.25, (y0 + y1) / 2, BOX), WEST)
    L.curtain(-2.2, 2.2, 0.0, 0.0, 3.8, "velvet_purple", folds=7, amp=0.12, M=Mb)
    for x in (-2.25, 2.25):
        nk.cyl(0.07, 4.0, Mb @ V(x, 0.05, 0), "gold", seg=6)
    nk.box((4.7, 0.2, 0.16), Mb @ V(0, 0.05, 3.85), "gold", yaw=WEST)
    nk.put("candelabra", b - 0.7, y0 + 0.8, ref=BOX)
    nk.put("flower_urn", a + 0.6, y0 + 0.6, ref=BOX)
    nk.date_spot("unlit_box", ((a + b) / 2, (y0 + y1) / 2, BOX), -2.6, mascot="knight", name="The Unlit Box", style="balcony")


# ================================================================ 11. DRESSING
def dressing():
    put = nk.put
    x0, x1, y0, y1 = P["pool"]
    # lamps along the lower promenade, between the pools and the pavilions
    yl = y1 + 0.6
    for x, _ in spaced((-XI + 4, 0), (XI - 4, 0), P["low_lamps"]):
        if abs(x) > GATE["width"] / 2 + 3 and not any(in_flight(x, yl, t, 2.5) for t in STAIRS):
            put("lamp", x, yl)
    for sx in (-1, 1):
        put("lamp", sx * (GATE["width"] / 2 + 1.5), YS + 2.5)
    # lamps on the terraces
    for x, y in P["terrace_lamps"]:
        put("lamp", x, y)
    # seats
    for x, y, yaw in ((-14.0, y1 + 0.9, SOUTH), (14.0, y1 + 0.9, SOUTH), (-31.0, y1 + 0.9, SOUTH), (36.0, y1 + 0.9, SOUTH)):
        put("bench", x, y, yaw)
    # braziers
    for sx in (-1, 1):
        parts.brazier(sx * 9.0, STAGE_C[1] - 2.0, UP, 1.0)          # either side of the stage
    if P["planting"]:
        plant()
    nk.emitter("petals", (P["dais"][0], P["dais"][1], LEVEL[P["dais"][2]] + 6))
    nk.emitter("petals", (0, STAGE_C[1] - 8, UP + 7))
    nk.emitter("sparkle", (ROT[0], ROT[1], MID + 6))
    nk.emitter("fireflies", (P["up_fountain"][0], P["up_fountain"][1] + 4, UP + 1.5), radius=6)
    # strings of lights over the landing and across the audience
    sxx = P["stair_x"] + P["stair_w"] / 2
    for y in (F1 + 2.0, F1 + 4.5):
        nk.garland((-sxx, y, MID + 4.6), (sxx, y, MID + 4.6), 0.8, 0.55, colors=("bulb", "bulb", "neon_gold"))


def level_span(x, y, z, reach=12.0):
    """The smaller of the two extents (along x, along y) of the level z through (x, y): how wide the walk is here."""
    out = []
    for dx, dy in ((1, 0), (0, 1)):
        n = 0.0
        for sg in (-1, 1):
            d = 0.0
            while d < reach:
                d += 0.5
                px, py = x + sg * dx * d, y + sg * dy * d
                if band(px, py) or abs(cell(px, py, notch=False) - z) > 0.3:
                    break
            n += d - 0.5
        out.append(n)
    return min(out)


def free(x, y, z, r=0.5, lane_d=1.7, gap=None, walk=None):
    """Is there room for a plant of radius r standing at (x, y, z): same level all round, clear of every
    collider, prop, mark, flight and guest lane so far, outside the keep-outs, not on a narrow walk (`walk`),
    and leaving `gap` metres clear on the side away from whatever it stands against?"""
    if band(x, y) or abs(x) > XI - 0.6:
        return _why("band")
    if any(in_rect(x, y, k_) for k_ in P["plant_keepout"]):
        return _why("keepout")
    if level_span(x, y, z) < (P["plant_walk"] if walk is None else walk):
        return _why("narrow")
    if any(abs(cell(x + dx, y + dy, notch=False) - z) > 0.1 for dx in (-r - 0.3, 0, r + 0.3) for dy in (-r - 0.3, 0, r + 0.3)):
        return _why("level")
    if any(in_flight(x, y, s_, r + 0.3) for s_ in STAIRS):
        return _why("flight")
    for m in nk._manifest:
        k = m["kind"]
        mx, mz, my = m["pos"][0], m["pos"][1], -m["pos"][2]
        if abs(mx - x) > 16 or abs(my - y) > 16:
            continue
        pr = m["props"]
        if k == "COLLIDER":
            if pr.get("y1", 1e9) < z + 0.2 or pr.get("y0", -1e9) > z + 5:
                continue
            if m["id"] == "circle":
                if math.hypot(x - mx, y - my) < pr["r"] + r:
                    return _why("circle")
            else:
                c, s_ = math.cos(m["yaw"]), math.sin(m["yaw"])
                lx, ly = (x - mx) * c + (y - my) * s_, -(x - mx) * s_ + (y - my) * c
                if abs(lx) < pr["w"] / 2 + r and abs(ly) < pr["d"] / 2 + r:
                    return _why("box")
        elif k == "PROP":
            if abs(mz - z) < 3 and math.hypot(x - mx, y - my) < r + 0.7:
                return _why("prop")
        elif k in ("SEAT", "PHOTO", "MASCOT", "SHOP", "STALL", "SHOW", "STAMP", "DATE", "RIDE"):
            if abs(mz - z) < 3 and math.hypot(x - mx, y - my) < r + 2.0:
                return _why("mark")
    for _id, pts, _z, _st in lane_defs():
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy or 1e-9
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
            if math.hypot(x - ax - dx * t, y - ay - dy * t) < lane_d:
                return _why("lane")
    if any(math.hypot(x - px, y - py) < 1.6 for px, py in PLANTED):
        return _why("planted")
    g = P["plant_gap"] if gap is None else gap
    if g > 0:
        near = []
        for m in nk._manifest:
            if m["kind"] != "COLLIDER" or abs(m["pos"][0] - x) > g + 8 or abs(-m["pos"][2] - y) > g + 8:
                continue
            pr = m["props"]
            if pr.get("y1", 1e9) < z + 0.2 or pr.get("y0", -1e9) > z + 5:
                continue
            near.append((m["id"] == "circle", m["pos"][0], -m["pos"][2], pr, math.cos(m["yaw"]), math.sin(m["yaw"])))

        def blocked(ux, uy):
            d = r + 0.3
            while d <= r + g:
                px, py = x + ux * d, y + uy * d
                if band(px, py) or abs(cell(px, py, notch=False) - z) > 0.3:
                    return True
                for circ, mx, my, pr, c, s_ in near:
                    if circ:
                        if math.hypot(px - mx, py - my) < pr["r"]:
                            return True
                    else:
                        lx, ly = (px - mx) * c + (py - my) * s_, -(px - mx) * s_ + (py - my) * c
                        if abs(lx) < pr["w"] / 2 and abs(ly) < pr["d"] / 2:
                            return True
                d += 0.4
            return False
        bl = [blocked(math.cos(k_ * PI / 4), math.sin(k_ * PI / 4)) for k_ in range(8)]
        if any(bl[k_] and bl[k_ + 4] for k_ in range(4)):
            return _why("gap")
    return True


WHY = {}


def _why(k):
    WHY[k] = WHY.get(k, 0) + 1
    return False


def clear_of_lanes(x, y, d):
    for _id, pts, _z, _st in lane_defs():
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy or 1e-9
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
            if math.hypot(x - ax - dx * t, y - ay - dy * t) < d:
                return False
    return True


def plant():
    """Cypress in pairs at every stair foot and head and along every face and both side walls; rose masses at the
    terrace corners; the clipped-hedge parterre round the Guild Dais. Placement only where free()."""
    n_cyp, step, _h = P["cypress"]
    # pairs at the stair feet and heads
    for s_ in STAIRS:
        if s_["kind"] not in ("grand", "side", "postern", "diag", "rampart"):
            continue
        a, b, w = s_["a"], s_["b"], s_["w"]
        ux, uy = unit(b[0] - a[0], b[1] - a[1])
        for (px, py, pz), back in ((a, -1), (b, 1)):
            for k in (-1, 1):
                for off in (1.0, 1.8):
                    cx = px - uy * k * (w / 2 + off) + ux * back * 0.9
                    cy = py + ux * k * (w / 2 + off) + uy * back * 0.9
                    if len(PLANTED) < n_cyp and free(cx, cy, pz, gap=0):
                        cypress(cx, cy, ref=pz)
                        break
    # along the foot of every face over 2 m, every `step` m
    for a, b, lo, hi, (ox, oy) in edges():
        if hi - lo < 2.0:
            continue
        for x, y in spaced(a, b, step, 1.5):
            for off, zz in ((1.2, lo), (2.0, lo), (-1.4, hi)):      # at the foot; else behind the balustrade (wide levels only)
                if len(PLANTED) < n_cyp and free(x + ox * off, y + oy * off, zz):
                    cypress(x + ox * off, y + oy * off, ref=zz)
                    break
    # along both side walls
    for sx in (-1, 1):
        for y in [YS + 3 + step * k for k in range(int((YN - YS - 4) / step) + 1)]:
            for xo in (1.2, 2.0):
                x = sx * (XI - xo)
                z = cell(x, y, notch=False)
                if len(PLANTED) < n_cyp and free(x, y, z):
                    cypress(x, y, ref=z)
                    break
    # along the keep walk's north parapet, between its lamps, benches and gazebos
    for x, _ in spaced((-XI + 2, 0), (XI - 2, 0), step * 0.75):
        if len(PLANTED) < n_cyp and free(x, YN - 1.0, RAMP):
            cypress(x, YN - 1.0, ref=RAMP)
    print("PLANT after rows", len(PLANTED))
    # a ring of four round every fountain and every gazebo on the ground (they stand against it: a shorter gap rule)
    rings = [(fx, fy, fr + 1.3) for fx, fy, fr in list(P["mid_fountains"]) + [P["up_fountain"], P["east_fountain"]]]
    rings += [(sx * (P["pool"][1] + P["pool_fountain_r"] + 0.6), (P["pool"][2] + P["pool"][3]) / 2, P["pool_fountain_r"] + 1.3) for sx in (-1, 1)]
    rings += [(gx, gy, gr + 2.0) for gx, gy, _lv, gr, *_ in P["gazebos"]]
    for fx, fy, rr in rings:
        for k_ in range(4):
            x, y = fx + rr * math.cos(PI / 4 + k_ * PI / 2), fy + rr * math.sin(PI / 4 + k_ * PI / 2)
            z = cell(x, y, notch=False)
            w0 = dict(WHY)
            if len(PLANTED) < n_cyp and free(x, y, z, gap=P["plant_gap"] * 0.6, walk=0):
                cypress(x, y, ref=z)
            elif "--stats" in sys.argv:
                print("RING", round(x, 1), round(y, 1), z, [k for k in WHY if WHY[k] != w0.get(k, 0)])
    print("PLANT after rings", len(PLANTED))
    # fill: every 3 m along the faces, then along the walks of the lower terrace
    for a, b, lo, hi, (ox, oy) in edges():
        for x, y in spaced(a, b, step / 3, 1.0):
            for off, zz in ((1.2, lo),):
                if len(PLANTED) < n_cyp and free(x + ox * off, y + oy * off, zz):
                    cypress(x + ox * off, y + oy * off, ref=zz)
                    break
    x0, x1, y0, y1 = P["pool"]
    for sx in (-1, 1):
        for x in [x0 + 0.5 + 3.0 * k for k in range(int((x1 - x0) / 3.0) + 1)]:
            for y, gap in ((y0 - 1.2, 0), (y1 + 1.0, None)):      # behind the pools nobody walks: no gap rule
                if len(PLANTED) < n_cyp and free(sx * x, y, LOW, gap=gap):
                    cypress(sx * x, y, ref=LOW)
    # rose masses at the terrace corners
    n_rose, per = P["roses"]
    corners = []
    for lv_y0, lv_y1 in ((YS, P["pavilion_y"]), (F1, F2), (F2, F3), (F3, YN)):
        for sx in (-1, 1):
            corners += [(sx * (XI - 2.2), lv_y0 + 2.2), (sx * (XI - 2.2), lv_y1 - 2.2)]
    corners += [(TX1 - 2.0, TY0 + 2.0), (TX1 - 2.0, F2 - 2.0), (BX1 + 2.0, FE + 2.0), (BX0 - 2.0, F2 + 2.0), (-BX0 + 2.0, F2 + 2.0),
                (-(GATE["width"] / 2 + 2.5), YS + 2.5), (GATE["width"] / 2 + 2.5, YS + 2.5)]
    for gx, gy, _lv, gr, *_ in P["gazebos"]:
        corners += [(gx + (gr + 1.9) * math.cos(a), gy + (gr + 1.9) * math.sin(a)) for a in (PI / 4, 3 * PI / 4, 5 * PI / 4, 7 * PI / 4)]
    for fx, fy, fr in list(P["mid_fountains"]) + [P["up_fountain"], P["east_fountain"]]:
        corners += [(fx + (fr + 1.2) * math.cos(a), fy + (fr + 1.2) * math.sin(a)) for a in (PI / 4, 3 * PI / 4, 5 * PI / 4, 7 * PI / 4)]
    n = 0
    for cx, cy in corners:
        if band(cx, cy):
            continue
        z = cell(cx, cy, notch=False)
        k = 0
        for i in range(12):
            if k >= per or n >= n_rose:  # noqa
                break
            a = i * 2.4
            x, y = cx + 0.9 * (i % 3) * math.cos(a), cy + 0.9 * (i % 3) * math.sin(a)
            if free(x, y, z, r=0.45, lane_d=1.8, gap=0, walk=0):
                rose(x, y, z, R.uniform(1.0, 1.3))
                k += 1
                n += 1
    # the parterre round the Guild Dais: a knot garden on its own terrace, the dais in the middle
    px0, py0, px1, py1 = P["parterre"]
    pat, rings, bw, iw, centre = P["parterre_style"]
    if GARDEN:
        pz = cell((px0 + px1) / 2, (py0 + py1) / 2, notch=False)
        res = GARDEN.parterre((px0, py0, px1, py1), pat, rings=rings, border_w=bw, inner_w=iw, hole=0.0, centre=centre, accents="cone",
                              accent_h=1.1, z=pz, seed=3, lod=0)
        for cx_, cy_, ln, wd, yw in res["colliders"]:
            nk.collider_box(cx_, cy_, ln, wd, yw, z0=pz - 1, z1=pz + 1.2)
        nk.light(((px0 + px1) / 2, (py0 + py1) / 2, pz + 3.6), "#ffd9a8", 0.7, 9)


# ================================================================ 12. MARKS
def marks():
    kx, ky = P["knight"]
    nk.mark("MASCOT", "knight", (kx, ky, LOW), 0.55, zone="court")
    vx, vy = -(P["stair_x"] + P["stair_w"] / 2 + 0.5), P["pool"][3] + 1.2
    nk.mark("MASCOT", "valkyrie", (vx, vy, LOW), -0.55, zone="court")
    pr = P["post_r"]
    nk.disc(pr, (vx, vy, LOW + 0.046), "marble_dark")
    nk.disc(pr - 0.15, (vx, vy, LOW + 0.05), "marble")
    nk.disc(pr, (vx, vy, LOW + 0.054), "gold", inner=pr - 0.12)
    nk.light((vx, vy, LOW + 4.0), "#ffd9a8", round(0.8 * P["low_light"], 2), 8)
    # PHOTO yaw = the way the viewer looks
    nk.mark("PHOTO", "court", (0.0, F2 + P["head_pool"] + 1.0, UP), NORTH)
    nk.mark("PHOTO", "court_valkyrie", (vx - 1.6, vy - 2.8, LOW), math.atan2(1.6, -2.8) + PI)
    kpx, kpy = ROT[0] - ROT_R - 2.2, ROT[1] - 5.0
    nk.mark("PHOTO", "court_carousel", (kpx, kpy, MID), parts._yaw_of(ROT[0] - kpx, ROT[1] - kpy))
    nk.mark("PHOTO", "court_gate", (0.0, YS + 5.0, LOW), NORTH)
    nk.mark("PHOTO", "court_rampart", (20.0, F3 + 1.4, RAMP), parts._yaw_of(-0.6, -1.0))
    lanes()


_LANES = None


def lane_defs():
    """Guest lanes over every terrace and every stair, from the stair specs: [(id, points, start_z, step)]."""
    global _LANES
    if _LANES is not None:
        return _LANES
    S = 0.75   # lane points close enough that each 0.17 m riser finds the next tread
    out = []
    sx_ = P["stair_x"]
    g = [s for s in STAIRS if s["kind"] == "grand"]
    l1, l2 = [s for s in g if s["a"][0] < 0 and s["a"][2] == LOW][0], [s for s in g if s["a"][0] < 0 and s["a"][2] == MID][0]
    sy = F2 + P["head_pool"] + 1.0
    r0 = P["seating"][0]
    pts = [(-2.2, YS - 1.0), (-2.2, YS + 4.0), (-sx_, l1["a"][1] - 1.5), (-sx_, l1["b"][1] + 0.6), (-sx_, l2["a"][1] - 0.6),
           (-sx_, l2["b"][1] + 0.6), (-sx_, sy), (-1.0, sy), (-1.0, STAGE_C[1] - r0 + 0.4)]
    pts = pts + [(-x, y) for x, y in reversed(pts)]
    out.append(("lane_court_1", pts, LOW, S))
    x0, x1, y0, y1 = P["pool"]
    ya, yb = y1 + 1.75, y1 + 2.45      # (the benches and lamps stand along y1 + 0.6 .. 1.2, the quest board and the lectern at y1 + 3.6)
    w = P["water_w"] / 2 + 2.0
    foot = F1 - run(MID - LOW) - 4.4
    out.append(("lane_court_2", [(-XI + 6.6, ya), (-w - 4, ya), (-w, foot - 1.0), (w, foot - 1.0), (w + 4, ya), (XI - 5, ya), (XI - 5, yb),
                                 (w + 4, yb), (w + 0.5, foot - 2.2), (-w - 0.5, foot - 2.2), (-w - 4, yb), (-XI + 6.6, yb)], LOW, 1.5))
    side = [s for s in STAIRS if s["kind"] == "side"]
    sw = [s for s in side if s["a"][0] < 0][0]
    d1, d2 = diag_flights()
    pw = [s for s in STAIRS if s["kind"] == "postern" and s["a"][0] < 0][0]
    dx, dy = DIAG_D
    pcx, pyy = P["pergolas"][0][:2]
    plen = P["pergolas"][0][2] * P["pergolas"][0][3]
    pw_x = pcx - plen / 2
    up_y = pyy + 2.0
    out.append(("lane_court_3", [(sw["a"][0], sw["a"][1] - 1.0), (sw["b"][0], sw["b"][1] + 1.0), (d1[0][0] + 0.5, d1[0][1] - 2.0),
                                 (d1[0][0] - dx * 0.8, d1[0][1] - dy * 0.8), (d1[1][0], d1[1][1]), (d2[0][0], d2[0][1]),
                                 (d2[1][0] + dx * 0.8, d2[1][1] + dy * 0.8), (d2[1][0] - 0.6, pyy), (pw_x + 0.6, pyy), (pw_x - 1.0, pyy),
                                 (pw_x - 1.6, up_y), (pw["b"][0] + 2.0, up_y + 0.4),
                                 (pw["b"][0], pw["b"][1] + 0.7), (pw["a"][0], pw["a"][1] - 0.8), (pw["a"][0] - 0.5, POSTERN_Y), (-X1 + 0.6, POSTERN_Y),
                                 (-XI + 2.0, POSTERN_Y), ((PX0 + PX1) / 2 + 1.5, (F1 + TY0) / 2), (-XI + 4.5, POSTERN_Y + 1.0),
                                 (pw["a"][0] + 0.4, pw["a"][1] - 0.8), (pw["b"][0] + 0.4, pw["b"][1] + 0.7), (pw["b"][0] + 2.0, up_y + 0.6),
                                 (pw_x - 1.6, up_y + 0.2), (pw_x - 1.0, pyy + 0.5), (pw_x + 0.6, pyy + 0.5), (d2[1][0] - 0.6, pyy + 0.5),
                                 (d2[1][0] + dx * 0.8, d2[1][1] + dy * 0.8), (d2[0][0], d2[0][1]),
                                 (d1[1][0], d1[1][1]), (d1[0][0] - dx * 0.8, d1[0][1] - dy * 0.8), (sw["b"][0], sw["b"][1] + 1.5)], LOW, S))
    rs = [s for s in STAIRS if s["kind"] == "rampart"]
    rw, re = [s for s in rs if s["a"][0] < 0][0], [s for s in rs if s["a"][0] > 0][0]
    yr = F3 + 2.0
    ecx, ey = P["pergolas"][1][:2]
    ebay = P["pergolas"][1][3]
    elen = P["pergolas"][1][2] * ebay
    bs = [s for s in STAIRS if s["kind"] in ("tier", "box")][0]
    # down from the rampart, into the rose tunnel through its bay beside the stair foot, along it, out of its west end
    kb = max(0, min(P["pergolas"][1][2] - 1, int((re["a"][0] - 1.0 - (ecx - elen / 2)) / ebay)))
    xb_ = ecx - elen / 2 + (kb + 0.5) * ebay
    east = [(re["a"][0] - 0.8, re["a"][1]), (xb_, ey + 2.2), (xb_, ey), (ecx - elen / 2 + 0.7, ey), (ecx - elen / 2 - 0.8, ey + 0.2)]
    if bs["kind"] == "tier":
        east += [(bs["b"][0] - 0.8, bs["b"][1]), (bs["a"][0] - 1.0, bs["a"][1])]     # (the tunnel's first post stands at the flight's head)
    else:
        east += [(bs["a"][0] + bs["w"] / 2 + 1.0, re["a"][1] - 0.2), (bs["a"][0] - bs["w"] / 2 - 1.2, re["a"][1] - 0.2)]
    # (the throne fills the west corner against the f3 face and the lane passes behind it: its collider ends at y 93.15,
    # so the lane keeps 0.4 m from it and the f3 face gets no guard there, see TRIM_SKIP below)
    out.append(("lane_court_4", [(-11.5, F2 + 5.0), (-11.5, F3 - 0.45), (rw["a"][0] + 2.0, F3 - 0.45), (rw["a"][0] + 0.8, rw["a"][1]), (rw["b"][0], rw["b"][1]),
                                 (rw["b"][0] - 0.8, rw["b"][1] + 0.2), (rw["b"][0] - 0.8, yr - 0.5), (rw["b"][0] + 3.0, yr), (-8.0, yr),
                                 (8.0, yr), (re["b"][0] - 3.0, yr), (re["b"][0] + 0.8, yr - 0.5), (re["b"][0] + 0.8, re["b"][1] + 0.2),
                                 (re["b"][0], re["b"][1])] + east + [(11.5, F2 + 5.0)], UP, S))
    se = [s for s in side if s["a"][0] > 0][0]
    pe = [s for s in STAIRS if s["kind"] == "postern" and s["a"][0] > 0][0]
    de = [s for s in STAIRS if s["kind"] == "diag" and s["a"][0] > 0][0]
    eu, ev = unit(de["b"][0] - de["a"][0], de["b"][1] - de["a"][1])
    ry = F1 + 2.0
    out.append(("lane_court_5", [(se["a"][0], se["a"][1] - 1.0), (se["b"][0], ry), (pe["a"][0] - pe["w"] / 2 - 1.2, ry), (pe["a"][0], pe["a"][1] - 0.4),
                                 (pe["b"][0], pe["b"][1] + 0.6), (pe["b"][0] + 1.0, POSTERN_Y), (X1 - 0.6, POSTERN_Y), (pe["b"][0] - 0.3, POSTERN_Y),
                                 (pe["b"][0] - 0.3, pe["b"][1] + 0.6), (pe["a"][0] - 0.3, pe["a"][1] - 0.4), (se["b"][0] + 4.0, ry + 0.6),
                                 (22.0, 67.6), (ROT[0] - ROT_R - 1.4, ROT[1] - 4.0), (17.0, 68.6), (de["a"][0] - eu * 1.2, de["a"][1] - ev * 1.2),
                                 (de["b"][0] + eu * 1.0, de["b"][1] + ev * 1.0), (de["b"][0] + eu * 1.0 + ev * 0.5, de["b"][1] + ev * 1.0 - eu * 0.5),
                                 (de["a"][0] - eu * 1.2 + ev * 0.5, de["a"][1] - ev * 1.2 - eu * 0.5), (17.5, 68.0), (22.0, 67.3),
                                 (se["b"][0] - 0.6, ry + 0.3)], LOW, S))
    _LANES = out
    return out


def lanes():
    for id_, pts, z, st in lane_defs():
        nk.lane(id_, pts, start_z=z, step=st)


def fix_signs():
    """Signs carry plain names only (bible/v3/STYLE.md)."""
    for m in nk._manifest:
        if m["kind"] == "SIGN":
            m["props"]["sub"] = ""


# ================================================================ BUILD
def _tris():
    out = {}
    for (gid, mat, chunk), b_ in nk._buckets.items():
        out[mat] = out.get(mat, 0) + sum(len(f) - 2 for f in b_["f"])
    return out


CAP = None


def _count(kind):
    return sum(1 for m in nk._manifest if m["kind"] == kind)


def _step(fn, *a):
    t0 = _tris()
    fn(*a)
    if "--stats" in sys.argv:
        t1 = _tris()
        d = {k: t1[k] - t0.get(k, 0) for k in t1 if t1[k] - t0.get(k, 0) > 0}
        print("STEP", fn.__name__, sum(d.values()), sorted(d.items(), key=lambda kv: -kv[1])[:5])


def bulb_marks():
    """Every static bulb of the land as nklight BULBS marks (one draw call for all), grouped by size."""
    light = parts.asset("nklight")
    groups = {}
    for x, y, z, sc in parts.BULB_PTS:
        groups.setdefault(min(4, max(1, round(sc * 2))), []).append((x, y, z))
    for k, pts in sorted(groups.items()):
        pts.sort(key=lambda p: (round(p[1] / 24), p[0]))
        for i in range(0, len(pts), 400):
            light.bulb_points(pts[i:i + 400], color="#ffcf7a", pattern="twinkle", size=round(0.3 * k / 2 + 0.12, 2), seed=k + i)
    print("BULBS", {k: len(v) for k, v in groups.items()})


def lowpoly_bulbs(mat="bulb", keep=8):
    """Every bulb island with more than `keep` faces (the old ico-sphere bulbs, on the carousel too) becomes the
    8-triangle bead parts.bulb makes: same centre, same size, still one island each (so each keeps its halo)."""
    saved = 0
    for key, b in list(nk._buckets.items()):
        if key[1] != mat or not b["f"]:
            continue
        static = key[0] is None
        par = list(range(len(b["v"])))

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        for f in b["f"]:
            r0 = find(f[0])
            for i in f[1:]:
                ri = find(i)
                if ri != r0:
                    par[ri] = r0
        isl = {}
        for fi, f in enumerate(b["f"]):
            isl.setdefault(find(f[0]), []).append(fi)
        nv, nf, ns = [], [], []
        for root, fis in isl.items():
            vids = sorted({i for fi in fis for i in b["f"][fi]})
            if len(fis) <= keep and not static:
                m = {}
                for i in vids:
                    m[i] = len(nv)
                    nv.append(b["v"][i])
                for fi in fis:
                    nf.append([m[i] for i in b["f"][fi]])
                    ns.append(b["s"][fi])
                continue
            pts = [b["v"][i] for i in vids]
            c = sum(pts, pts[0] * 0) / len(pts)
            r = max(0.02, sum((p - c).length for p in pts) / len(pts))
            if static:
                parts.BULB_PTS.append((c.x, c.y, c.z, r / 0.13))
                saved += sum(len(b["f"][fi]) - 2 for fi in fis)
                continue
            o = len(nv)
            nv += [c + V(r, 0, 0), c + V(-r, 0, 0), c + V(0, r, 0), c + V(0, -r, 0), c + V(0, 0, r * 1.3), c + V(0, 0, -r)]
            for q in ([0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]):
                nf.append([o + i for i in q])
                ns.append(False)
            saved += sum(len(b["f"][fi]) - 2 for fi in fis) - 8
        b["v"], b["f"], b["s"] = nv, nf, ns
    return saved


PROF = {}
if "--stats" in sys.argv:            # triangles per helper (inclusive), to see where the budget goes
    import types

    def _wrap(mod, name, fn):
        def w(*a_, **k_):
            n0 = sum(_tris().values())
            out = fn(*a_, **k_)
            e = PROF.setdefault(name, [0, 0])
            e[0] += 1
            e[1] += sum(_tris().values()) - n0
            return out
        setattr(mod, name, w)
    for _n, _f in list(vars(parts).items()):
        if isinstance(_f, types.FunctionType) and not _n.startswith("_") and _n not in ("asset", "legacy", "bulb"):
            _wrap(parts, _n, _f)
    for _n in ("stall", "dress_shop", "board", "lectern", "swan", "crown", "phoenix", "curtain", "frame"):
        if hasattr(L, _n) and _n != "frame":
            _wrap(L, _n, getattr(L, _n))
_step(ground)
_step(walls)
_step(lower)
_step(stairs)
_step(faces)
_step(carpets)
CAP = nk.capture("legacy/build_court.py")
_step(middle, CAP)
_step(upper, CAP)
_step(gazebos)
_step(rampart)
_step(nooks)
_step(dressing)
_step(marks)
print("COPLANAR pairs, faces removed, faces cut:", parts.resolve_coplanar())
fix_signs()
print("LOWPOLY bulbs saved", lowpoly_bulbs())
bulb_marks()
print("PLANT", len(PLANTED), "cypress; rejected", WHY)
for _n, (_c, _t) in sorted(PROF.items(), key=lambda kv: -kv[1][1])[:40]:
    print("PROF", _n, _c, _t)
nk.reground(kinds=("RIDE", "SHOP", "STALL", "SHOW", "PHOTO", "STAMP", "MASCOT", "SEAT"))
nk.audit("court")
n_prop = sum(1 for m in nk._manifest if m["kind"] == "PROP")
n_light = sum(1 for m in nk._manifest if m["kind"] == "LIGHT")
n_lt = sum(1 for m in nk._manifest if m["kind"] == "BUILDING")
print(f"COURT props {n_prop}, lights {n_light}, LanternTown {n_lt}")
if "--stats" in sys.argv:
    from collections import Counter
    ct = Counter()
    for (gid, mat, chunk), b in nk._buckets.items():
        ct[(gid or "static", mat)] += sum(len(f) - 2 for f in b["f"])
    print("SKY tris", sum(n for (g_, _m), n in ct.items() if g_ == "sky"), "land tris", sum(n for (g_, _m), n in ct.items() if g_ != "sky"))
    for k, n in ct.most_common(30):
        print("STAT", k, n)
try:
    import nkbake
    nkbake.configure(refine_budget=P["bake_refine"])
except Exception as e:      # the bake is optional
    print("nkbake not configured:", e)
nk.export("court", preview=[
    ((0, YS - 1.5, LOW + 2.0), (0, (F1 + F2) / 2, MID + 3)),          # through the gate up the axis
    ((0, YS - 30, 48), (0, (YS + YN) / 2, MID)),                      # the wedding cake from over the hub
    ((-30, (P["pool"][3] + P["pavilion_y"]) / 2, LOW + 2.5), (10, 66, MID + 1)),
    ((6, F1 + 2.5, MID + 2.2), (ROT[0], ROT[1], MID + 6)),
    ((0, F2 + 1.0, UP + 2.5), (0, P["stage_y"], UP + 4)),
    ((20, F3 + 1.4, RAMP + 2.0), (-4, 60, MID)),
    ((-XI + 3, (F1 + TY0) / 2, POST + 1.8), (-20, 66, MID)),
    ((0, 72, 95), (0, 72.1, 0)),
])
