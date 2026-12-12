"""HEXWOOD CARNIVAL (zone "hexwood"): a crooked gothic carnival on a haunted hill. Nothing is straight and
everything climbs. Built from docs/maps/codex/hexwood.png on the steepened park (docs/maps/README.md).

Parametric (docs/maps/PARAMETRIC.md): the land is defined by the PARAMS block below; everything after it, the
ground, ravine, stairs, bridges, terraces, rows of houses, lamps, fences, falls, colliders, walk surfaces, lanes
and marks, is derived from it. Park-wide values (seams, portals) come from park.py.

Levels (walkable floors): the Ravine (L_RAV), Hex Cross / Witch Walk / the gates (L_CROSS), the lopsided Midway
climbing to the Midway Top (L_TOP), the Witch Rise west of the ravine (L_WEST), the Crooked Mile and the West Ledge
(L_MILE), the Postern Yard (L_YARD), the graveyard Shelf (L_SHELF), the long stair's landing (L_LANDING), Gallows
Hill and its bastion (L_HILL: the Violet Wheel facing south, the Paper Star stage and its bowl, the Paper Moon) and
the Manor crag (L_CRAG) in the north-east corner, the manor's green falls tumbling down to the Yard.
The ravine wanders and widens into two misty bowls; three bridges cross it (covered, stone, rope); falls pour off
the outer escarpment into the fog.

Reused: the manor (scaled, turned south, windows poison green), the Wheel and its gondola (DYN, turned to face
south), the ring toss, the Swooning Bell, the three stalls, the paper-star stage set, the swing ride, the hex star
and the entrance arch, from legacy/build_hexwood.py (nk.capture; tents and awnings recoloured violet). Houses go
through hexwood_parts.house (asset_hexhouse when it exists). The court proscenium generator frames the stage.
Run: blender -b --factory-startup --python-exit-code 1 -P build_hexwood.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402
import hexwood_parts as hp  # noqa: E402
import nklight as LX  # noqa: E402

# ---------------------------------------------------------------- triangle budget: small round things get fewer sides
# (applies to the captured set pieces too, since they are rebuilt here)
_sph0, _cyl0, _tor0, _tube0 = nk.sphere, nk.cyl, nk.torus, nk.tube


def _sphere(r, pos, mat, seg=16, rings=10, *a, **k):
    if r < 0.6:
        seg, rings = min(seg, 6 if r < 0.2 else 8), min(rings, 4 if r < 0.2 else 5)
    return _sph0(r, pos, mat, seg, rings, *a, **k)


def _cyl(r, h, pos, mat, seg=16, *a, **k):
    if r < 0.35:
        seg = min(seg, 6)
    elif r < 1.0:
        seg = min(seg, 10)
    return _cyl0(r, h, pos, mat, seg, *a, **k)


def _torus(R, r, pos, mat, seg=32, sides=8, *a, **k):
    sides = min(sides, 4 if r < 0.08 else 6)
    seg = min(seg, max(8, int(R * 14)))
    return _tor0(R, r, pos, mat, seg, sides, *a, **k)


def _tube(points, r, mat, sides=6, *a, **k):
    if r < 0.06:
        sides = min(sides, 3)
    elif r < 0.2:
        sides = min(sides, 5)
    return _tube0(points, r, mat, sides, *a, **k)


if P_LOWPOLY := True:
    nk.sphere, nk.cyl, nk.torus, nk.tube = _sphere, _cyl, _torus, _tube

_garland0 = nk.garland


def _garland(a, b, sag=0.8, spacing=0.5, r=0.075, mat="bulb", wire="iron", colors=None):
    """Strings of bulbs are BULBS marks (docs/light/AUTHORING.md), a thin wire under them."""
    if nk._state.get("capturing"):
        return _garland0(a, b, sag, spacing, r, mat, wire, colors)
    LX.festoon(tuple(a), tuple(b), sag=sag, spacing=max(0.4, spacing), pattern="twinkle")
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - sag)
    _tube0([a, m, b], 0.012, wire, sides=3)


nk.garland = _garland
_add_raw = nk.add
_deck0 = nk.deck


def _deck(poly, z, mat, thick=0.3, to_ground=False, walkable=True, side=None, group=None):
    """A deck whose top lies in the terrain's own plane (a landing cut to the stair's height, a bridge head laid on
    the midway) is drawn 2.5 cm above it: two surfaces in one plane z-fight (checklist A1)."""
    if to_ground and nk._state.get("zone") and not nk._state.get("capturing"):
        hs = [nk.terrain_height(x, y) for x, y in poly]
        if any(h is not None and abs(h - z) < 0.03 for h in hs):
            z += 0.025
    return _deck0(poly, z, mat, thick, to_ground, walkable, side, group)


nk.deck = _deck


def recoloured(mapping, fn, *a, **k):
    """Run fn with every material in `mapping` swapped (asset kits keep their own palettes)."""
    def add(verts, faces, mat, group=None, smooth=False):
        return _add_raw(verts, faces, mapping.get(mat, mat), group, smooth)
    old = nk.add
    nk.add = add
    try:
        return fn(*a, **k)
    finally:
        nk.add = old


HOUSE_MATS = {f"hexhouse_plaster_{k}": hp.PLUM for k in ("plum", "damson", "mulberry")}   # plum walls, one material
HOUSE_MATS["hexhouse_doorglow"] = "wood_dark"
import asset_common as _AC  # noqa: E402
STAGE_MATS = {k: "stone_gothic" for k in ("marble", getattr(_AC, "MARBLE", "marble"))}
STAGE_MATS[getattr(_AC, "MARBLE_SHADE", "marble_shade")] = "hex_rock_dark"
PANE = hp.ORANGE
from hexwood_parts import F, PALE  # noqa: E402
from mathutils import Vector  # noqa: E402

# ==================================================================================================== PARAMS
PARAMS = {
    # ---- levels (m): every walkable floor
    "L_RAV": 0.0,            # ravine floor
    "L_CROSS": 4.0,          # Hex Cross, the Witch Walk, both gates (the park's seam height here)
    "L_TOP": 8.0,            # the Midway Top (the Midway climbs L_CROSS -> L_TOP)
    "L_WEST": 9.0,           # the Witch Rise, west of the ravine (pavilion, hall, witch tower)
    "L_MILE": 10.0,          # the Crooked Mile and the West Ledge
    "L_YARD": 16.0,          # the Postern Yard (the Court's postern seam)
    "L_SHELF": 18.0,         # the graveyard Shelf
    "L_LANDING": 22.0,       # the landing of the long stair
    "L_HILL": 26.0,          # Gallows Hill and the bastion
    "L_CRAG": 30.0,          # the manor crag
    # ---- the ravine
    "rav_line": ((-11.0, -77.0), (-3.0, -74.5), (8.0, -77.5), (18.0, -80.5), (27.0, -78.5), (34.0, -76.5)),  # (y, x)
    "rav_y0": -11.0,         # south end of the floor
    "rav_y1": 33.0,          # north end of the floor (the falls)
    "rav_hw": 3.0,           # half width of the floor between the bowls
    "bowls": ((2.0, 3.0, 6.0), (27.0, 2.5, 5.0)),   # (y, extra half width, length) of the two misty bowls
    "ledge_w": 2.4,          # rock ledges along both walls
    "ledge_bend": 1.2,       # and this much wider on the outside of each bend
    "ledge_frac": 0.5,       # ledge height as a share of the rim's
    "L_STREAM": -10.0,       # the gorge's stream: the old floor (L_RAV) is now a railed path on the east wall
    "rav_path_w": 3.4,       # that path's width (a mascot lane uses it: 3 m clear inside the rail)
    "rav_path_y": (-8.0, 29.5),   # it runs from the south stair's foot to a landing under the rope bridge
    "rav_landing": (24.5, 29.5, 5.0),  # the landing: y from, y to, width
    "rav_lamp_every": 6.0,   # lanterns on the path's rail
    "rav_west_shelves": (4.0, 27.5),   # y of the rock shelves low on the west wall
    "rav_shelf_z": -4.0,
    "rav_fog_top": -6.0,     # the gorge's fog lies over the stream, below the path
    "rav_fall_w": 1.6,       # the gorge fall's lip
    "rav_fall_tint": "#9dffc8",
    "pool_depth": 0.9,       # the poison pool under the falls
    "west_x_south": -75.5,   # south of the ravine the Witch Rise ends here
    # ---- streets and stairs
    "witch_walk": ((-64.0, -21.0), (-63.0, -13.0), (-58.5, -5.0), (-55.0, -1.0)),
    "midway": ((-53.0, 11.0), (-54.5, 19.0), (-53.5, 26.0), (-55.0, 33.0), (-56.0, 40.0)),
    "walk_w": 6.0,           # Witch Walk width
    "midway_w": 6.0,         # Midway width (kerbs both sides)
    "midway_y": (13.0, 33.0),  # the Midway climbs between these
    "mile_road": ((-98.0, 45.0), (-80.0, 45.6), (-68.0, 44.8), (-56.0, 46.6)),
    "mile_w": 5.5,
    "stair_w": 3.4,          # every ordinary flight
    "grand_w": 3.6,          # the grand stair, Mile to Yard
    "broad_w": 9.0,          # the broad steps, Midway Top to Mile
    "manor_stair_w": 5.0,
    "slope": 0.47,           # rise per metre of run of the long flights
    "rav_stairs": ((-14.0, -5.0), (15.5, 22.5)),   # the two stairs into the ravine: (y at the rim, y on the floor)
    "bridges": (2.6, 12.0, 26.8),   # y where the covered, the stone and the rope bridge cross
    # ---- terraces
    "overlook_x": -67.5,     # the falls overlook (L_MILE) west of this, north of overlook_y
    "overlook_y": 34.5,
    "steps_y": (41.0, 44.5),  # the broad steps / ramp from L_TOP to L_MILE
    "grand_x": -52.0,        # the grand stair
    "ramp_x": -54.0,         # east of this the ground ramps up beside the grand stair
    "mile_back_y": 58.5,     # the Mile's back cliff
    "shelf_y0": 59.5,        # the Shelf's south edge
    "hill_lip": (70.5, 65.5, 2.6, 2.3),  # Hill's south lip: y at the west, y at the east, scallop amplitude, wave (m)
    "hill_x1": -64.0,        # the Hill west of this; the bastion east of it
    "bastion_lip": (76.6, 0.0, 2.6),     # bastion's lip over the Yard: y, scallop amplitude, wave
    "yard_stair": (-49.6, 74.2, 21.0, 78.0, 3.2),  # switchback to the bastion: foot x, flight-1 y, landing z, flight-2 y, w
    "yard_houses": ((0.0, 69.2, 6.0),),            # backed against the Yard's west cliff, facing east (gap, y, w)
    "yard_tent": (-47.4, 64.8),
    "shelf_houses": ((-90.2, 6.0), (-84.0, 6.0)),  # a second row of roofs on the Shelf's lip (centre x, width)
    "mile_buttresses": (-86.0, -66.0),             # rock buttresses out of the Mile's back cliff
    "yard_x0": -62.5,        # the Yard east of this (at its south edge)
    "yard_angle": 12.0,      # degrees the Yard's west cliff turns from north-south (its north end swings east)
    "yard_y0": 61.5,
    # ---- landmarks
    "cross": (-52.5, 4.0), "cross_r": 7.6,
    "hat_tree": (-47.5, -6.5),
    "witch": (-46.8, 9.4),
    "axle": (-81.0, 95.0),   # the Violet Wheel: plane east-west, face to the south
    "manor": (-56.5, 90.4),  # the manor's gatehouse front centre; it faces south
    "manor_scale": 1.15,
    "manor_tower": (-46.6, 100.4, 36.0, 8.0),    # the leaning tower at the manor's north-east corner: x, y, h, spire
    "manor_spires": ((-62.0, 92.0, 24.0, 7.0, 0.05, 2.6), (-50.5, 91.5, 28.0, 8.0, 0.08, 0.0)),  # flanking the front: x y h spire lean dir
    "manor_fall_x": -58.4,   # the manor's fall: from the crag's lip into a basin on the bastion
    "manor_turrets": ((-66.0, 100.6, 15.0), (-66.4, 92.4, 12.0)),
    "manor_stair_x": -46.8,
    "stage": (-94.5, 88.0),  # the paper-star stage set (faces south); the bowl falls away south of it
    "bowl_rows": 5, "bowl_row_d": 1.3, "bowl_rise": 0.42, "bowl_arc": (-0.55, 0.8),
    "proscenium": (12.0, 9.0),   # width, height of the stage's gold frame
    "gate_turrets": (4.2, 8.2),  # the Witch Walk gatehouse dressing: spacing of the inner and outer turrets
    "wheel_tents": ((-69.0, 80.5), (-61.5, 81.8)),
    "tent_r": 2.5,
    "hill_ring": ((-88.0, 74.2), (-79.3, 74.6), (-71.5, 75.0), (-66.0, 79.6), (-66.5, 84.0),
                  (-71.0, 86.0), (-71.0, 100.5), (-80.0, 102.5), (-87.5, 101.0)),
    "moon": (-71.5, 71.4),
    "gallows_tree": (-98.6, 67.4),   # on the Shelf, under the Hill's west lip (clear of the seating bowl)
    # ---- houses: (front x or y, centre along the street, width, depth, floors)
    "mile_widths": (7.2, 8.0, 6.8, 6.8, 7.0),   # along the Mile's north side, west to east
    "mile_x0": -95.3, "mile_front_y": 48.6, "alley_after": 3, "alley_w": 5.0,
    "mile_south": ((-95.8, 7.0), (-88.2, 7.4)),          # facing north across the Mile, fronts on y 41.6
    "east_row": ((24.5, 6.8), (31.6, 6.8)),             # Midway east edge, facing west, fronts on x -41.2
    "se_row": ((-49.0, 7.0), (-41.4, 7.6)),             # south wall, facing north, fronts on y -15
    "west_hall": (-90.4, -4.0, 10.0, 9.0),              # the big striped hall on the Witch Rise (front x, y, w, d)
    "house_depth": 7.0,
    "hill_houses": ((95.4, 6.0), (101.2, 5.6)),
    "sw_houses": ((-72.2, -14.8, 6.0),),                # front x, front y, width        # west edge of the Hill, facing east (centre y, width)
    "mile_kinds": ("crone", "shop", "shop", "warlock", "twins"),
    # ---- counts and spacing
    "lamp_every": 4.5,       # Midway lamp posts, both sides
    "shoulder_booths": ((-60.4, 15.2, 1.5708), (-49.4, 20.6, -1.5708)),   # booths on the Midway's shoulders (x, y, yaw)
    "shoulder_stacks": ((-60.0, 28.6), (-49.6, 30.0), (-59.6, 12.0)),  # barrel, crate and planter stacks
    "banner_every": 8.0,     # banner poles along the spine, Hex Cross to the Mile
    "pier_every": 6.0,       # lantern piers on the Hill's lip
    "rim_pier_every": 12.0,   # lantern piers along the inside of the park wall
    "lip_pier_every": 6.0,    # and along the west lip's fence
    "pool_every": 6.0,
    "rim_h": 9.0,             # the park wall (hides the Revue's ashlar behind the south gate)        # warm light pools along the Shelf path and the Yard's west side
    "lip_trees": (-8.0, 14.0, 36.0, 56.0, 82.0),   # y of the big dead trees on the west lip
    "big_tree": (12.0, 8, 1.5),                     # their height, branches, scale
    "hill_lamp_every": 6.0,  # lamps round the Hill's ring path
    "bollard_every": 6.0,    # lamp bollards on stair cheeks
    "graves": 18,
    "escarp": (7.0, 8.0, 3.6, -6.0),  # outer cliff: top tier height, middle tier height, ledge depth, foot z
    "escarp_buttress": ((-12.0, 6.0), (30.0, 8.0), (52.0, 5.0), (84.0, 9.0)),   # west face: (y, push out m)
    "escarp_buttress_n": ((-90.0, 6.0), (-62.0, 7.0)),                         # north face: (x, push out m)
    "rock_res": (1.35, 1.25, 2.6),   # rock mesh grid (m): ravine, terrace cliffs, escarpment
    "tree_kit": "asset_garden",    # or "hexwood_parts" (the land's own gnarled trees)
    "statues": (("raven", -94.2, 66.0, 0.6), ("jester", -65.2, 39.6, 1.2)),   # (kind, x, y, facing yaw) on plinths
    "escarp_pine_every": 14.0,     # crag pines on the escarpment's ledges
    "pines": 0,
    # ---- palette
    "tent": ("velvet_purple", "hex_lilac"),
    "tent2": ("velvet_purple", "velvet_pink"),
    "warm": "#ffb45a", "violet": "#c79aff", "orange": "#ff8a2a", "green": "#62ff7a",
    "seed": 1313,
}
P = PARAMS
# =============================================================================================================

PI, TAU = math.pi, math.tau
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0     # yaw of something FACING that way
R = random.Random(P["seed"])
ss = park.smoothstep
import nkmat  # noqa: E402
STONE = "stone_gothic"
RUBBLE = nkmat.get("rubble", land="hexwood", scale=0.32)
FLAGS = nkmat.get("flagstone", land="hexwood", variant="dark", scale=0.45)
MIDWAY_COBBLE = nkmat.get("cobble", land="hexwood", scale=0.18, wet=0.5)
ROOF_MAGENTA = nkmat.get("shingles", land="hexwood", color="#b0338f")
ROOF_PLUM = nkmat.get("shingles", land="hexwood", color="#3a1f4a")
BOARDS_PLUM = nkmat.get("planks", land="hexwood", color="#4a2a4e")
L_RAV, L_CROSS, L_TOP, L_WEST, L_MILE = P["L_RAV"], P["L_CROSS"], P["L_TOP"], P["L_WEST"], P["L_MILE"]
L_STREAM = P["L_STREAM"]
L_YARD, L_SHELF, L_LANDING, L_HILL, L_CRAG = P["L_YARD"], P["L_SHELF"], P["L_LANDING"], P["L_HILL"], P["L_CRAG"]
RAV_Y0, RAV_Y1 = P["rav_y0"], P["rav_y1"]
X0, X1, Y0, Y1 = -100.0, -34.0, -22.0, 104.0               # the land's box (park.ZONES)
NX1 = -44.0                                                # the north part's east edge

nk.begin("hexwood")
nk.CHUNK = 36.0


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def lerp(a, b, t):
    return a + (b - a) * t


try:                                                       # the lighting agent's helpers, when they exist
    import nklight  # noqa: E402
except Exception:                                          # noqa: BLE001
    nklight = None


def light_fx(name, *a, **k):
    """Call site for nklight (docs/light/AUTHORING.md): fog beds, lamp pools on flights, the moon. No-op until
    the module lands."""
    fn = getattr(nklight, name, None) if nklight else None
    if fn:
        return fn(*a, **k)
    return None


# ================================================================ derived geometry of the ravine
def xr(y):
    """Centre line of the ravine: a smooth wander through P['rav_line']."""
    pts = P["rav_line"]
    if y <= pts[0][0]:
        return pts[0][1]
    for (ya, xa), (yb, xb) in zip(pts, pts[1:]):
        if y <= yb:
            t = (y - ya) / (yb - ya)
            return lerp(xa, xb, t * t * (3 - 2 * t))
    return pts[-1][1]


def hw(y):
    """Half width of the ravine floor: it widens into the bowls."""
    return P["rav_hw"] + sum(e * math.exp(-((y - yb) / ln) ** 2) for yb, e, ln in P["bowls"])


def lw(y, side=0):
    """Width of the ledge in the east (side 1) or west (side -1) wall, wider on the outside of each bend; side 0 =
    the wider of the two. None at the two ends."""
    if side == 0:
        return max(lw(y, 1), lw(y, -1))
    k = (xr(y + 3.0) - 2.0 * xr(y) + xr(y - 3.0)) / 9.0       # > 0: the centre line bends east, the west wall is outside
    extra = P["ledge_bend"] * clamp(-side * k * 15.0, 0.0, 1.0)
    return (P["ledge_w"] + extra) * ss(RAV_Y0, RAV_Y0 + 5.0, y) * (1.0 - ss(RAV_Y1 - 5.0, RAV_Y1, y))


def rav_d(x, y):
    yc = clamp(y, RAV_Y0, RAV_Y1)
    return math.hypot(x - xr(yc), y - yc) - hw(yc)


def rim_off(y, side=0):
    """Distance from the centre line to the lip of the ravine."""
    yc = clamp(y, RAV_Y0, RAV_Y1)
    return hw(yc) + 1.0 + lw(yc, side) + 0.6


def east_rim(y):
    return xr(clamp(y, RAV_Y0, RAV_Y1)) + rim_off(y, 1)


def west_rim(y):
    return xr(clamp(y, RAV_Y0, RAV_Y1)) - rim_off(y, -1)


HILL_MIN = []                                              # (x0, x1, y): the lip keeps north of y over x0..x1


def hill_lip(x):
    yw, ye, amp, wave = P["hill_lip"]
    y = lerp(yw, ye, ss(-95.0, P["hill_x1"], x)) + amp * math.sin((x + 100.0) / wave)
    for x0, x1, ym in HILL_MIN:
        if x0 - 1.5 <= x <= x1 + 1.5:
            y = max(y, ym + 1.5 * min(1.0, min(x - x0 + 1.5, x1 + 1.5 - x) / 1.5))
    return y


def bastion_lip(x):
    y, amp, wave = P["bastion_lip"]
    return y + amp * math.sin((x + 44.0) / wave)


MX, MY = P["manor"]
MS = P["manor_scale"]
MANOR_RECT = (-143.4, -131.0, -18.2, 2.2)                  # the old manor's footprint (old scene), pivot (-132, -8)
CRAG_X0 = MX - 10.2 * MS - 0.6                              # the crag under the manor's footprint, a forecourt in front
CRAG_Y0 = MY - 1.0 * MS - 4.0
CRAG_X1_LIP = -47.15                                      # where the crag's floor ends and the fall to the park wall begins


# ---------------------------------------------------------------- stair cuts (terrain is lowered under them)
CUTS = []


def cut(a, b, width):
    CUTS.append((Vector(a), Vector(b), width))


def _cut_h(x, y):
    best = None
    for a, b, w in CUTS:
        d = Vector((b.x - a.x, b.y - a.y))
        L = d.length
        u = d / L
        px, py = x - a.x, y - a.y
        t = px * u.x + py * u.y
        lat = abs(-px * u.y + py * u.x)
        if -0.6 <= t <= L + 0.6 and lat <= w / 2 + 0.7:
            z = a.z + (b.z - a.z) * clamp(t / L, 0, 1) - 0.25
            best = z if best is None else min(best, z)
    return best


# ================================================================ 1. GROUND
def yard_x(y):
    """The Yard's west cliff: x at y."""
    return P["yard_x0"] + max(0.0, y - P["yard_y0"]) * math.tan(math.radians(P["yard_angle"]))


def m_way(y):
    """The Midway climbs from Hex Cross to the Midway Top."""
    y0, y1 = P["midway_y"]
    return L_CROSS + (L_TOP - L_CROSS) * ss(y0, y1, y)


POOLS = []                                                 # (x, y, r, depth): dips in the ravine floor under falls


def rav_profile(x, y):
    d = rav_d(x, y)
    floor = L_RAV
    for px, py, r, dep in POOLS:
        if math.hypot(x - px, y - py) < r:
            floor = L_RAV - dep
    if d <= 0.0:
        return floor
    land = south(x, y)
    ledge = L_RAV + P["ledge_frac"] * (land - L_RAV)
    yc_ = clamp(y, RAV_Y0, RAV_Y1)
    w = lw(yc_, 1 if x > xr(yc_) else -1)
    if d <= 1.0:
        return floor + (ledge - floor) * d
    if d <= 1.0 + w:
        return ledge + 0.3 * (d - 1.0) / max(w, 0.1)
    return ledge + 0.3 + 9.0 * (d - 1.0 - w)


def south(x, y):
    if (y < RAV_Y0 and x < P["west_x_south"]) or (y >= RAV_Y0 and x < xr(clamp(y, RAV_Y0, RAV_Y1)) and y < 40.0):
        if y <= 15.0:                                     # the Witch Rise, then up to the West Ledge
            return L_WEST
        if y < 19.0:
            return lerp(L_WEST, L_MILE, (y - 15.0) / 4.0)
        return L_MILE
    if y > P["overlook_y"] and x < P["overlook_x"]:       # the falls overlook, level with the Mile
        return L_MILE
    return m_way(y)


def north(x, y):
    if x >= CRAG_X0 and y >= CRAG_Y0:
        return L_CRAG
    if x > P["hill_x1"] and y >= bastion_lip(x):
        return L_HILL
    if x <= P["hill_x1"] and y >= hill_lip(x):
        return L_HILL
    if x <= yard_x(y) and y > P["shelf_y0"]:
        return L_SHELF
    if x > yard_x(y) and y > P["yard_y0"]:
        return L_YARD
    s0, s1 = P["steps_y"]
    if x > P["ramp_x"]:                                   # the ramp beside the grand stair, up the east side
        if y < s0:
            return L_TOP
        if y < s1:
            return lerp(L_TOP, L_MILE, (y - s0) / (s1 - s0))
        if y < 49.0:
            return L_MILE
        return lerp(L_MILE, L_YARD, clamp((y - 49.0) / (P["yard_y0"] - 49.0), 0, 1))
    if x > P["overlook_x"] - 0.5 and y < s1:              # broad steps from the Midway Top to the Mile
        if y < s0:
            return L_TOP
        return lerp(L_TOP, L_MILE, (y - s0) / (s1 - s0))
    if y > P["mile_back_y"]:
        return L_YARD if x > yard_x(y) else L_SHELF
    return L_MILE


def land(x, y):
    return south(x, y) if y < 40.0 else north(x, y)


def rav_hole(x, y):
    """The ravine is mesh in a hole in the terrain (docs/maps/LAND_AGENT.md, basins and ravines)."""
    if not (RAV_Y0 - 12.0 < y < RAV_Y1 + 12.0):
        return False
    yc = clamp(y, RAV_Y0, RAV_Y1)
    return rav_d(x, y) < 1.0 + lw(yc, 1 if x > xr(yc) else -1) + 1.2


def ledge_z(x, y):
    return L_RAV + P["ledge_frac"] * (south(x, y) - L_RAV)


def height(x, y):
    h = land(x, y)
    c = _cut_h(x, y)
    if c is not None:
        h = min(h, c)
    return h


def material(x, y):
    h = height(x, y)
    nb = [height(x + 0.5, y), height(x - 0.5, y), height(x, y + 0.5), height(x, y - 0.5)]
    if max(nb) - min(nb) > 0.9:                           # any step steeper than a stair: rock, never cobble
        return hp.ROCK
    if h >= L_HILL - 0.1 and x <= P["hill_x1"]:
        return "grass" if (x < -88 and y > 90) else "cobble"
    if abs(h - L_SHELF) < 0.1 and x <= yard_x(y):
        return "grass"
    return "cobble"


# ---------------------------------------------------------------- the flights, declared first so the terrain can
# be cut under them
SL = P["slope"]
SW = P["stair_w"]


def ravine_stair(y_rim, y_floor):
    a = (east_rim(y_rim) + 2.4, y_rim, land(east_rim(y_rim) + 2.4, y_rim))
    b = (xr(y_floor) + hw(y_floor) - 1.2, y_floor, L_RAV + 0.02)
    return (a, b, 3.2)


S_RAV = [ravine_stair(*p) for p in P["rav_stairs"]]
head = P["shelf_y0"] + 0.9
S_MILE_W = ((-97.5, head - (L_SHELF - L_MILE) / SL, L_MILE), (-97.5, head, L_SHELF), SW)       # Mile -> Shelf
f1y = P["shelf_y0"] + 3.0
f1x0 = P["yard_x0"] - 5.5
f1x1 = f1x0 - (L_LANDING - L_SHELF) / SL
S_LONG1 = ((f1x0, f1y, L_SHELF), (f1x1, f1y, L_LANDING), SW)                                    # Shelf -> landing
LAND_X = (f1x1 + 0.8, f1x1 - 4.8)                                                               # the landing deck
LAND_Y = (f1y - 2.1, f1y + 2.1)
f2x = f1x1 - 2.8
S_LONG2 = ((f2x, LAND_Y[1] - 0.6, L_LANDING), (f2x, LAND_Y[1] - 0.6 + (L_HILL - L_LANDING) / SL, L_HILL), SW)  # -> Hill
S_SHELF_YARD = ((yard_x(64.2) + 4.1, 64.2, L_YARD), (yard_x(64.2) - 1.1, 64.2, L_SHELF), 3.2)
S_GRAND = ((P["grand_x"], 49.0, L_MILE), (P["grand_x"], P["yard_y0"] + 0.1, L_YARD), P["grand_w"])
S_BROAD = ((-61.5, P["steps_y"][0] - 0.1, L_TOP), (-61.5, P["steps_y"][1] + 0.1, L_MILE), P["broad_w"])
# the manor stair climbs the crag from the bastion, east of the Yard's switchback
_msx = P["manor_stair_x"]
_my0 = max(bastion_lip(_msx + d_) for d_ in (-3, 0, 3)) + 2.4
S_MANOR = ((_msx, _my0, L_HILL), (_msx, _my0 + (L_CRAG - L_HILL) / SL, L_CRAG), P["manor_stair_w"])
# the Yard's switchback up the bastion face: flight 1 west along the face, a landing, flight 2 east in a cut ledge
_yx, _yy1, _yz, _yy2, _yw = P["yard_stair"]
_run1 = (_yz - L_YARD) / SL
_run2 = (L_HILL - _yz) / SL
S_YARD1 = ((_yx, _yy1, L_YARD), (_yx - _run1, _yy1, _yz), _yw)
YL_X = (_yx - _run1 - 0.1, _yx - _run1 - 3.6)              # the landing (x east, x west), y from flight 1 to flight 2
YL_Y = (_yy1 - _yw / 2 - 0.2, _yy2 + _yw / 2 + 0.2)
S_YARD2 = ((YL_X[1] + 1.8, _yy2, _yz), (YL_X[1] + 1.8 + _run2, _yy2, L_HILL), _yw)
for a_, b_, w_ in [S_MILE_W, S_LONG2, S_SHELF_YARD, S_MANOR, S_YARD2]:
    cut(a_, b_, w_)
cut(((YL_X[0] + YL_X[1]) / 2, YL_Y[0], _yz), ((YL_X[0] + YL_X[1]) / 2, YL_Y[1], _yz), YL_X[0] - YL_X[1])
# the Hill's lip keeps clear of the Shelf's houses and the long stair's landing
for _x, _w in P["shelf_houses"]:
    HILL_MIN.append((_x - _w / 2, _x + _w / 2, P["shelf_y0"] + 0.4 + 7.6))
HILL_MIN.append((LAND_X[1], LAND_X[0], LAND_Y[1] + 1.2))

BY = P["bridges"]

nk.terrain(height, material, hole=rav_hole)

import asset_rock as AR  # noqa: E402
import asset_garden as AG  # noqa: E402


def rock(pts, zlo, zhi, seed=0, flip=False, res=None, closed=False, cap=1.2, rough=0.35, **kw):
    """A rock face from the shared kit (asset_rock.cliff, palette hexwood) along a 2D polyline, facing the right of
    its direction of travel (flip: the left), from zlo up to zhi (numbers or f(x, y))."""
    lo = zlo if callable(zlo) else (lambda x, y, v=zlo: v)
    hi = zhi if callable(zhi) else (lambda x, y, v=zhi: v)
    opts = dict(height=lambda x, y: max(0.3, hi(x, y) - lo(x, y)), z0=lo, closed=closed, side="left" if flip else "right",
                seed=seed, palette="hexwood", res=res or P["rock_res"][1], cap=cap, top_rough=rough, sink=0.9,
                talus=0.3, relief=0.7, buttress=9.0, occlude=True)
    opts.update(kw)
    return AR.cliff([(p[0], p[1]) for p in pts], **opts)


# ================================================================ 2. THE RAVINE
def contour(dd, step=1.0, ledge=None):
    """A closed loop round the ravine, `dd` metres outside the floor's edge (or outside the ledge when ledge=k:
    dd + k * ledge width), counter-clockwise: east side going north, the north cap, west side going south."""
    out = []
    y = RAV_Y0
    while y <= RAV_Y1 + 0.01:
        out.append((xr(y) + hw(y) + dd + (lw(y, 1) * ledge if ledge else 0), y))
        y += step
    c, r = xr(RAV_Y1), hw(RAV_Y1) + dd
    out += [(c + r * math.cos(a), RAV_Y1 + r * math.sin(a)) for a in [i * PI / 8 for i in range(1, 8)]]
    y = RAV_Y1
    while y >= RAV_Y0 - 0.01:
        out.append((xr(y) - hw(y) - dd - (lw(y, -1) * ledge if ledge else 0), y))
        y -= step
    c, r = xr(RAV_Y0), hw(RAV_Y0) + dd
    out += [(c + r * math.cos(a), RAV_Y0 + r * math.sin(a)) for a in [PI + i * PI / 8 for i in range(1, 8)]]
    return out + [out[0]]


def pw(y):
    """Width of the gorge path at y (wider at the landing under the rope bridge)."""
    l0, l1, lw_ = P["rav_landing"]
    return P["rav_path_w"] + (lw_ - P["rav_path_w"]) * ss(l0 - 1.5, l0, y) * (1.0 - ss(l1, l1 + 1.5, y))


def xw(y):
    """x of the east wall's foot (the path's back)."""
    return xr(y) + hw(y) + 0.35


def xp(y):
    """x of the path's open (west) edge."""
    return xw(y) - pw(y) - 0.4


def on_path(y):
    return P["rav_path_y"][0] <= y <= P["rav_path_y"][1]


def chan_e(y):
    """East edge of the stream channel."""
    return xp(y) if on_path(y) else xr(y) + hw(y)


def ravine():
    step = 1.5
    ys = [RAV_Y0 + k * step for k in range(int((RAV_Y1 - RAV_Y0) / step) + 1)] + [RAV_Y1]
    py0, py1 = P["rav_path_y"]
    pys = [py0] + [y for y in ys if py0 < y < py1] + [py1]
    zs = L_STREAM
    # the channel bed at L_STREAM, the whole floor's width (the path sits over its east part)
    for y0, y1 in zip(ys, ys[1:]):
        q = [(xr(y0) - hw(y0) - 0.7, y0), (xr(y0) + hw(y0) + 0.7, y0), (xr(y1) + hw(y1) + 0.7, y1), (xr(y1) - hw(y1) - 0.7, y1)]
        nk.add([(x, y, zs) for x, y in q], [[0, 1, 2, 3]], hp.MOSS)
    c0, r0 = xr(RAV_Y0), hw(RAV_Y0)
    cap = [(c0 + (r0 + 0.7) * math.cos(a), RAV_Y0 + (r0 + 0.7) * math.sin(a)) for a in [PI + i * PI / 8 for i in range(9)]]
    nk.add([(x, y, zs) for x, y in cap[::-1]], [list(range(len(cap)))], hp.MOSS)
    c1, r1 = xr(RAV_Y1), hw(RAV_Y1) + 0.8
    nk.disc(r1 + 0.6, (c1, RAV_Y1 + 0.2, zs - P["pool_depth"]), hp.ROCK_DARK, seg=18)
    # the clinging path: the old floor, kept as a shelf on the east wall, railed on its open side
    for y0, y1 in zip(pys, pys[1:]):
        q = [(xp(y0), y0), (xw(y0) + 0.3, y0), (xw(y1) + 0.3, y1), (xp(y1), y1)]
        nk.add([(x, y, L_RAV) for x, y in q], [[0, 1, 2, 3]], "plaza_stone")
        nk.walk([(xp(y0) + 0.1, y0, L_RAV), (xw(y0) - 0.3, y0, L_RAV), (xw(y1) - 0.3, y1, L_RAV), (xp(y1) + 0.1, y1, L_RAV)])
    edge = [(xw(py0) + 0.4, py0), (xp(py0), py0)] + [(xp(y), y) for y in pys[1:-1]] + [(xp(py1), py1), (xw(py1) + 0.4, py1)]
    rock(edge, zs - 0.4, L_RAV - 0.06, seed=9, flip=True, res=P["rock_res"][0], cap=0.3, rough=0.1, ledges=0.3, buttress=6.0,
         relief=0.4, smooth=1)
    rl = [(xw(py0) - 0.3, py0 + 0.15, L_RAV)] + [(xp(y) + 0.15, y, L_RAV) for y in pys] + [(xw(py1) - 0.3, py1 - 0.15, L_RAV)]
    rl[1] = (xp(py0) + 0.15, py0 + 0.15, L_RAV)
    rl[-2] = (xp(py1) + 0.15, py1 - 0.15, L_RAV)
    nk.rail(rl, h=1.05, post="iron", top="iron", spacing=1.8)
    y = py0 + 2.0
    while y < py1 - 1.0:
        x = xp(y) + 0.15
        nk.cyl(0.07, 1.9, (x, y, L_RAV), "iron", seg=5)
        hp.lantern((x + 0.35, y, L_RAV + 1.75), 0.55)
        LX.pool((x + 0.6, y, L_RAV + 1.6), 3.0, "#ffc477", 0.55)
        y += P["rav_lamp_every"]
    # rock of the shared kit: the walls from the stream to the ledges (the lower tier's cap is the ledge), then on
    # to the rim
    rr = P["rock_res"][0]
    rock(contour(0.35)[:-1], zs - P["pool_depth"] - 0.4, lambda x, y: ledge_z(x, y) + 0.1, seed=1, flip=True,
         closed=True, res=rr, cap=2.2, rough=0.25, ledges=0.35, buttress=7.0, smooth=1)
    rock(contour(1.0 + 0.15, ledge=1.0)[:-1], lambda x, y: ledge_z(x, y) - 0.3, lambda x, y: south(x, y) + 0.05, seed=2,
         flip=True, closed=True, res=rr, cap=1.6, rough=0.3, ledges=0.15, buttress=8.0, smooth=1)
    for side in (-1, 1):                                   # the ledge floors (rock tops), between the two tiers
        for y0, y1 in zip(ys, ys[1:]):
            if lw(y0, side) + lw(y1, side) < 0.3:
                continue
            pts = [(xr(y) + side * (hw(y) + 0.9), y) for y in (y0, y1)]
            pts += [(xr(y) + side * (hw(y) + 1.0 + lw(y, side) + 0.45), y) for y in (y1, y0)]
            V = [(x, y, ledge_z(x, y) + (0.12 if k < 2 else 0.3)) for k, (x, y) in enumerate(pts)]
            nk.add(V if side < 0 else V[::-1], [[0, 1, 2, 3]], "rock_hexwood_top")
    inner, outer = contour(1.15, ledge=1.0), contour(3.6, ledge=1.0)
    for (a, b), (c, d) in zip(zip(inner, inner[1:]), zip(outer, outer[1:])):
        V = [(a[0], a[1], south(*a) + 0.03), (b[0], b[1], south(*b) + 0.03), (d[0], d[1], south(*d) + 0.03), (c[0], c[1], south(*c) + 0.03)]
        nk.add(V, [[0, 3, 2, 1]], "cobble")
    # shelves low on the west wall, a dead tree on each
    for k, y in enumerate(P["rav_west_shelves"]):
        x = xr(y) - hw(y) + 0.7
        sx, sy = x + 0.2, y
        rock([(sx - 0.9, sy - 1.6), (sx + 1.1, sy - 1.0), (sx + 1.1, sy + 1.0), (sx - 0.9, sy + 1.6)], zs - 0.4,
             P["rav_shelf_z"], seed=40 + k, flip=False, closed=False, res=rr, cap=1.2, rough=0.2)
        nk.add([(sx - 1.0, sy - 1.6, P["rav_shelf_z"]), (sx + 1.1, sy - 1.0, P["rav_shelf_z"]), (sx + 1.1, sy + 1.0, P["rav_shelf_z"]),
                (sx - 1.0, sy + 1.6, P["rav_shelf_z"])], [[0, 1, 2, 3]], "rock_hexwood_top")
        tree("shelf_w", sx, sy, P["rav_shelf_z"], 5.5, seed=260 + k, crows=1, lod=1)
    # boulders and dead trees on the ledges, boulders in the stream
    k = 0
    y = RAV_Y0 + 3.0
    while y < RAV_Y1 - 3.0:
        for side in (-1, 1):
            if lw(y, side) < 1.2:
                continue
            x = xr(y) + side * (hw(y) + 1.0 + lw(y, side) * 0.5)
            z = ledge_z(x, y) + 0.15
            if any(abs(y - b_) < 2.8 for b_ in BY):
                continue
            if k % 3 == 0:
                tree("ledge", x, y, z, R.uniform(3.5, 5.0), seed=200 + k, lanterns=1 if k % 2 else 0, crows=k % 2, lod=1)
            elif k % 3 == 1:                               # a lantern on a crooked post
                nk.cyl(0.06, 1.4, (x, y, z), "iron", seg=4)
                hp.lantern((x, y, z + 1.4), 0.6)
                hp.boulder(x + 0.5 * side, y + 0.4, z, 0.35, seed=k)
            else:
                hp.boulder(x, y, z, R.uniform(0.5, 0.9), seed=k)
            k += 1
        y += R.uniform(3.2, 4.6)
    for k in range(10):
        y = RAV_Y0 + 1.0 + (RAV_Y1 - RAV_Y0 - 4.0) * k / 9
        x = lerp(xr(y) - hw(y) + 0.6, chan_e(y) - 0.6, R.uniform(0.0, 1.0))
        hp.boulder(x, y, zs, R.uniform(0.5, 0.9), seed=30 + k)
    # the stream: poison water down the channel
    east = [(chan_e(y) + 0.3, y) for y in ys]
    west = [(xr(y) - hw(y) - 0.3, y) for y in ys[::-1]]
    nk.water(east + west, zs + 0.35, hp.POISON_WATER, style="poison", mesh=False, id="gorge_stream")
    # the falls at the north end: two leaps, the overlook (L_MILE) to a rock shelf at L_RAV, then into the stream
    c = xr(RAV_Y1)
    ly = RAV_Y1 + hw(RAV_Y1) + 0.3
    lz = L_MILE
    fw = P["rav_fall_w"]
    tint = P["rav_fall_tint"]
    nk.waterfall(((c - fw / 2, ly, lz), (c + fw / 2, ly, lz)), lz - L_RAV, out=1.4, amount=0.8, mist=1.0, spread=0.5,
                 tint=tint, light=False, seed=3, id="ravine_falls")
    sy0 = ly - 3.2                                         # the shelf it lands on, and its lip
    rock([(c - 2.2, ly - 0.2), (c - 2.2, sy0), (c + 2.2, sy0), (c + 2.2, ly - 0.2)], zs - 0.4, L_RAV, seed=31, flip=False,
         res=rr, cap=0.6, rough=0.2)
    nk.add([(c - 2.3, sy0, L_RAV), (c + 2.3, sy0, L_RAV), (c + 2.3, ly, L_RAV), (c - 2.3, ly, L_RAV)], [[0, 1, 2, 3]], "rock_hexwood_top")
    hp.boulder(c + 0.1, ly - 0.2, lz - 0.6, 0.7, seed=33)  # the nose that splits the upper leap
    nk.waterfall(((c - 1.3, sy0 + 0.1, L_RAV), (c + 1.3, sy0 + 0.1, L_RAV)), L_RAV - (zs + 0.35), out=1.8, amount=0.8, mist=1.8,
                 spread=0.6, tint=tint, light=True, seed=6, id="ravine_falls_low")
    for k, y in enumerate((RAV_Y0 + 3, 2.0, 12.0, 21.0, 28.0)):
        nk.emitter("mist", (lerp(xr(y) - hw(y), chan_e(y), 0.5), y, zs + 0.4), w=max(1.5, chan_e(y) - xr(y) + hw(y)), d=8,
                   color="#8a6ad0" if k % 2 else "#7fd0a0")
    fl = [(lerp(xr(y) - hw(y), chan_e(y), 0.5), y, zs) for y in [RAV_Y0 + k * 4.0 for k in range(int((RAV_Y1 - RAV_Y0) / 4.0) + 1)]]
    LX.fog_along(fl, width=[max(2.0, chan_e(p[1]) - xr(p[1]) + hw(p[1]) + 0.6) for p in fl[:-1]], height=P["rav_fog_top"] - zs,
                 color="#b9a6ff", density=0.1)
    LX.accent((c, RAV_Y1 - 1.0, zs + 1.0), P["green"])
    nk.light((xr(RAV_Y1 - 2), RAV_Y1 - 2, zs + 2.0), P["green"], 1.3, 14)
    nk.light((lerp(xr(10.0) - hw(10.0), chan_e(10.0), 0.5), 10.0, zs + 2.0), P["green"], 1.0, 12)
    nk.light((lerp(xr(-6.0) - hw(-6.0), chan_e(-6.0), 0.5), -6.0, zs + 2.0), "#a36bff", 1.0, 12)


def _side(pts, toward):
    """True when `toward` lies to the left of the polyline's first segment (rock() faces it with flip=True)."""
    (ax, ay), (bx, by) = pts[0][:2], pts[1][:2]
    return (bx - ax) * (toward[1] - ay) - (by - ay) * (toward[0] - ax) > 0


def face(pts, zlo, zhi, toward, seed, **kw):
    """rock() facing the low side point `toward`."""
    return rock(pts, zlo, zhi, seed=seed, flip=_side(pts, toward), **kw)


def cliffs():
    """Rock on every other terrain step: the Witch Rise's south end, the overlook, the Mile's back cliff, the
    Shelf under the Hill, the Yard's west cliff, the bastion east of the switchback, the crag."""
    xs = P["west_x_south"]
    face([(xs + 0.4, Y0 + 0.4), (xs + 0.4, RAV_Y0 - 3.5)], L_CROSS, L_WEST, (xs + 5, -15), 11)
    ox, oy = P["overlook_x"], P["overlook_y"]
    face([(ox + 0.4, P["steps_y"][0]), (ox + 0.4, oy - 0.4), (east_rim(oy), oy - 0.4)], L_TOP, L_MILE, (ox + 5, oy - 5), 20)
    mb = P["mile_back_y"]
    face([(P["yard_x0"] + 0.2, mb - 0.4), (-95.8, mb - 0.4)], L_MILE, L_SHELF, (-80, 50), 13)
    for k, x in enumerate(P["mile_buttresses"]):            # buttresses pushing out of the Mile's back cliff
        AR.outcrop(x, mb - 1.6, z=L_MILE - 0.3, width=5.0, depth=3.2, height=L_SHELF - L_MILE + 1.6, shape="shoulder",
                   palette="hexwood", seed=30 + k, res=P["rock_res"][1], boulders=2, peaks=1)
    lip = [(x, hill_lip(x) - 0.4) for x in [P["hill_x1"] + 0.3 - i * 1.0 for i in range(int(P["hill_x1"] - X0) + 1)]]
    face(lip, L_SHELF, L_HILL, (-80, 60), 15)                                   # the Shelf under the Hill
    face([(P["hill_x1"] + 0.3, hill_lip(P["hill_x1"]) - 0.4), (P["hill_x1"] + 0.3, YL_Y[0] - 0.4)], L_SHELF, L_HILL,
         (-60, 70), 14)
    for y0, y1 in ((P["shelf_y0"] + 0.2, S_SHELF_YARD[0][1] - S_SHELF_YARD[2] / 2 - 0.6),
                   (S_SHELF_YARD[0][1] + S_SHELF_YARD[2] / 2 + 0.6, YL_Y[0] - 0.4)):
        if y1 - y0 > 1.0:
            face([(yard_x(y0) + 0.4, y0), (yard_x(y1) + 0.4, y1)], L_YARD, L_SHELF, (-50, 66), 19)   # the Yard's west cliff
    bl = [(x, bastion_lip(x) - 0.4) for x in [NX1 - 0.3 - i * 1.0 for i in range(int(NX1 - (S_YARD2[1][0] + 0.8)) + 1)]]
    if len(bl) > 1:
        face(bl, L_YARD, L_HILL, (-48, 70), 17)                                   # the bastion east of the switchback
    msx, msw = S_MANOR[0][0], S_MANOR[2]
    face([(msx - msw / 2 - 0.4, CRAG_Y0 - 0.3), (CRAG_X0 - 0.3, CRAG_Y0 - 0.3), (CRAG_X0 - 0.3, Y1 - 0.3)], L_HILL - 0.3,
         L_CRAG, (-70, 80), 18, res=P["rock_res"][1] * 0.8)                       # the manor crag
    AR.outcrop(CRAG_X0 + 2.0, Y1 - 2.6, z=L_CRAG - 0.5, width=6.0, depth=4.0, height=7.0, shape="shoulder",
               palette="hexwood", seed=41, res=P["rock_res"][1], boulders=3, peaks=2)


def escarpment():
    """The outer cliff west and north: three tiers of hexwood rock stepping down into the mist with ledges, broken
    by buttresses, dead trees on the ledges, the falls leaping from the top lip in two drops."""
    th1, th2, step, zf = P["escarp"]
    res = P["rock_res"][2]

    def bump(t, spec):
        return sum(e * math.exp(-((t - c) / 4.5) ** 2) for c, e in spec)

    def g_w(y):                                             # ground at the west edge
        return nk.ground(X0 + 0.6, clamp(y, Y0 + 0.5, Y1 - 0.6))

    def g_n(x):
        return nk.ground(clamp(x, X0 + 0.6, NX1 - 0.6), Y1 - 0.6)
    def mile_dip(y):
        """The top tier's cap reaches 4.4 m in from the lip at the ground's height, which lies over the Mile's west stair
        (x = -99.2 to -95.8) where it tops out on the Shelf: sunk by 0.7 m round the stair's head, it stays under the treads."""
        yh = S_MILE_W[1][1]
        return 0.7 * ss(yh - 2.4, yh - 1.6, y) * (1.0 - ss(yh + 2.6, yh + 3.4, y))
    ys = [Y0 - 0.5 + 1.5 * i for i in range(int((Y1 - Y0 + 1.0) / 1.5) + 1)]
    xs = [X0 - 0.5 + 1.5 * i for i in range(int((NX1 - X0 + 0.5) / 1.5) + 1)]
    E = {"w": [], "n": []}
    for k in range(3):
        off = 0.4 + step * k
        zt = [lambda x, y: g_w(y) - 0.2 - mile_dip(y), lambda x, y: g_w(y) - th1, lambda x, y: g_w(y) - th1 - th2][k]
        zb = [lambda x, y: max(zf, g_w(y) - th1 - 0.4), lambda x, y: max(zf, g_w(y) - th1 - th2 - 0.4), lambda x, y: zf][k]
        pts = [(X0 - off - bump(y, P["escarp_buttress"]) * (0.4 + 0.3 * k), y) for y in ys]
        E["w"].append(pts)
        if max(zt(0, y) - zb(0, y) for y in ys) > 0.5:
            rock(pts, zb, lambda x, y, zt=zt, zb=zb: max(zb(x, y) + 0.3, zt(x, y)), seed=50 + k, flip=True, res=res,
                 cap=step + 0.8, rough=0.8 if k == 0 else 0.5, ledges=0.15, buttress=10.0, fissure=2.0, relief=1.2, occlude=False)
        zt = [lambda x, y: g_n(x) - 0.2, lambda x, y: g_n(x) - th1, lambda x, y: g_n(x) - th1 - th2][k]
        zb = [lambda x, y: max(zf, g_n(x) - th1 - 0.4), lambda x, y: max(zf, g_n(x) - th1 - th2 - 0.4), lambda x, y: zf][k]
        pts = [(x, Y1 + off + bump(x, P["escarp_buttress_n"]) * (0.4 + 0.3 * k)) for x in xs]
        E["n"].append(pts)
        rock(pts, zb, lambda x, y, zt=zt, zb=zb: max(zb(x, y) + 0.3, zt(x, y)), seed=60 + k, flip=True, res=res,
             cap=step + 0.8, rough=0.8 if k == 0 else 0.5, ledges=0.15, buttress=10.0, fissure=2.0, relief=1.2, occlude=False)
    # dead trees on the ledges, black pines below in the mist
    ledge_path = [(X0 - 0.4 - step * 1.5 - bump(y, P["escarp_buttress"]) * 0.55, y) for y in ys if y < Y1 - 2.0]
    ledge_path += [(x, Y1 + 0.4 + step * 1.5 + bump(x, P["escarp_buttress_n"]) * 0.55) for x in xs if X0 + 2.0 < x < NX1 - 4.0]
    AG.scatter("pine", ledge_path, spacing=P["escarp_pine_every"], seed=5, palette="hexwood", lod=1, style="crag",
               windswept=0.7, height=6.5, size=(0.75, 1.2), jitter=0.8,
               ground=lambda x, y: (g_w(y) if x < X0 else g_n(x)) - th1 + 0.1,
               keepout=[(X0 - 2.0, 66.0, 4.0), (X0 - 2.0, 97.4, 4.0), (-95.0, Y1 + 2.0, 4.0)])
    foot = [(X0 - 3.0 * step - 5.0, y) for y in ys] + [(x, Y1 + 3.0 * step + 5.0) for x in xs]
    if P["pines"]:
        AG.scatter("pine", foot, spacing=126.0 / P["pines"], seed=6, palette="hexwood", lod=2, style="fir", height=13.0,
                   size=(0.8, 1.3), jitter=2.0, ground=lambda x, y: zf - 2.0)
    # the falls: white-violet, leaping from the top lip past the first ledge onto the second, then into the mist
    for k, (yc, w) in enumerate(((66.0, 2.8), (97.4, 2.4))):
        xa = X0 - 0.4 - bump(yc, P["escarp_buttress"]) * 0.4
        z = g_w(yc) - 0.3
        a3, b3 = (xa, yc + w / 2, z), (xa, yc - w / 2, z)
        nk.waterfall((a3, b3), th1 + th2, out=step * 2 + 0.6, amount=0.8, mist=1.4, light=False, seed=10 + k, tint="#d8ccff",
                     id=f"escarpment_{k}")
        z2 = z - th1 - th2
        xb = X0 - 0.4 - 2 * step - bump(yc, P["escarp_buttress"]) * 1.0 - 0.6
        nk.waterfall(((xb, yc + w / 2 + 0.4, z2), (xb, yc - w / 2 - 0.4, z2)), z2 - zf + 2.0, amount=0.8, mist=1.8,
                     light=False, seed=20 + k, tint="#d8ccff", id=f"escarpment_{k}_low")
    xc = -95.0
    z = g_n(xc) - 0.3
    nk.waterfall(((xc + 1.3, Y1 + 0.4, z), (xc - 1.3, Y1 + 0.4, z)), th1 + th2, out=step * 2 + 0.6, amount=0.7, mist=1.2,
                 light=False, seed=12, tint="#d8ccff", id="escarpment_2")
    LX.fog_along([(X0 - 12.0, Y0, zf + 1.0), (X0 - 12.0, Y1 + 12.0, zf + 1.0), (NX1, Y1 + 12.0, zf + 1.0)], width=26.0,
                 height=7.0, color="#a99ae6", density=0.08)


def stairs():
    st = hp.stairs
    for a, b, w in S_RAV:
        st(a, b, w, "plaza_stone", side=STONE, cheek=STONE, cheek_h=0.9)
    for a, b, w in (S_MILE_W, S_LONG1, S_LONG2, S_SHELF_YARD):
        st(a, b, w, "plaza_stone", side=STONE, cheek=STONE, cheek_h=0.9)
    a, b, w = S_GRAND
    st(a, b, w, "marble", side=STONE, cheek=STONE, cheek_h=0.9)
    a, b, w = S_BROAD
    st(a, b, w, "plaza_stone", side=STONE)
    a, b, w = S_MANOR
    st(a, b, w, "marble", side=STONE, cheek=STONE, cheek_h=1.0)
    for a, b, w in (S_YARD1, S_YARD2):
        st(a, b, w, "plaza_stone", side=STONE, cheek=STONE, cheek_h=1.0)
    # the Mile's west stair: terrain (cut 0.25 under the flight, a 1 m grid) dips below the top treads and rises over the
    # last riser as a green mound; a stone landing at the stair's own top height, 1.2 m deep, covers the dip (a to_ground deck)
    a, b, w = S_MILE_W
    nk.deck([(a[0] - w / 2 - 0.15, b[1]), (a[0] + w / 2 + 0.15, b[1]), (a[0] + w / 2 + 0.15, b[1] + 1.2),
             (a[0] - w / 2 - 0.15, b[1] + 1.2)], b[2], "plaza_stone", to_ground=True, side=STONE)
    for a, b, w in S_RAV + [S_MILE_W, S_LONG1, S_LONG2, S_GRAND, S_MANOR, S_YARD1, S_YARD2]:
        hp.flight_dressing(a, b, w, every=P["bollard_every"])
        dx, dy = b[0] - a[0], b[1] - a[1]
        L_ = math.hypot(dx, dy)
        ox, oy = -dy / L_ * (w / 2 + 0.15), dx / L_ * (w / 2 + 0.15)
        LX.stair_lights((a[0] + ox, a[1] + oy, a[2] + 0.9), (b[0] + ox, b[1] + oy, b[2] + 0.9), spacing=4.0, height=0.3,
                        bulbs_too=False)
    # the switchback's landing, and the arcade carrying its upper flight along the bastion face
    lx0, lx1 = YL_X
    _, _, lz, _, _ = P["yard_stair"]
    nk.deck([(lx1, YL_Y[0]), (lx0, YL_Y[0]), (lx0, YL_Y[1]), (lx1, YL_Y[1])], lz, "plaza_stone", to_ground=True, side=STONE)
    nk.rail([(lx0, YL_Y[0] + 0.2, lz), (lx1 + 0.2, YL_Y[0] + 0.2, lz), (lx1 + 0.2, YL_Y[1] - 0.2, lz)], 1.0, "iron", "gold",
            spacing=1.4)
    hp.pier_lantern(lx1 + 0.5, YL_Y[0] + 0.5, lz, glow=hp.WIN_ORANGE, seed=4)
    LX.accent((lx1 + 0.6, (YL_Y[0] + YL_Y[1]) / 2, lz + 1.4), P["warm"])
    a, b, w = S_YARD2
    yf = a[1] - w / 2 - 0.06
    n = max(2, int((b[0] - a[0]) / 2.6))
    for i in range(n):
        x0 = a[0] + (b[0] - a[0]) * (i + 0.15) / n
        x1 = a[0] + (b[0] - a[0]) * (i + 0.85) / n
        ztop = a[2] + (b[2] - a[2]) * (i + 0.5) / n - 1.0
        if ztop - L_YARD < 2.2:
            continue
        xm, rr = (x0 + x1) / 2, (x1 - x0) / 2
        zs = ztop - rr
        arch = [(x0, yf, L_YARD + 0.05), (x1, yf, L_YARD + 0.05), (x1, yf, zs)]
        arch += [(xm + rr * math.cos(t * PI / 8), yf, zs + rr * math.sin(t * PI / 8)) for t in range(1, 8)]
        arch += [(x0, yf, zs)]
        nk.add(arch, [list(range(len(arch)))[::-1]], "rock_cave")
        nk.torus(rr + 0.12, 0.14, (xm, yf - 0.05, zs), PALE, seg=8, sides=4, rot=(PI / 2, 0, 0), arc=PI)
    # the landing of the long stair, a lit niche on it
    lx0, lx1 = LAND_X
    nk.deck([(lx1, LAND_Y[0]), (lx0, LAND_Y[0]), (lx0, LAND_Y[1]), (lx1, LAND_Y[1])], L_LANDING, "plaza_stone",
            to_ground=True, side=STONE)
    nk.rail([(lx0, LAND_Y[0] + 0.2, L_LANDING), (lx1 + 0.2, LAND_Y[0] + 0.2, L_LANDING), (lx1 + 0.2, LAND_Y[1] - 0.2, L_LANDING),
             (f2x - SW / 2 - 0.2, LAND_Y[1] - 0.2, L_LANDING)], 1.0, "iron", "gold", spacing=1.4)
    nk.rail([(f2x + SW / 2 + 0.2, LAND_Y[1] - 0.2, L_LANDING), (lx0 - 0.2, LAND_Y[1] - 0.2, L_LANDING)], 1.0, "iron", "gold", spacing=1.4)
    hp.pier_lantern(lx1 + 0.5, LAND_Y[0] + 0.5, L_LANDING, glow=hp.WIN_ORANGE, seed=0)
    hp.pier_lantern(lx1 + 0.5, LAND_Y[1] - 0.5, L_LANDING, glow="window_warm", seed=1)
    nk.box((1.6, 0.45, 0.45), (lx1 + 0.9, f1y, L_LANDING), "velvet_purple", yaw=EAST)
    hp.gallows_lamp(lx0 - 0.5, LAND_Y[0] + 0.3, L_LANDING, 4.2, NORTH, glow="window_warm")


def bridges():
    # the covered bridge: Hex Cross (L_CROSS) to the Witch Rise (L_WEST), with a pier in the ravine
    y = BY[0]
    a = (east_rim(y) + 1.8, y, L_CROSS)
    b = (west_rim(y - 0.6) - 1.8, y - 0.6, L_WEST)
    hp.covered_bridge(a, b, width=3.6, seed=3)
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    zm = (a[2] + b[2]) / 2
    for dx in (-1.6, 1.6):
        nk.cyl(0.6, zm - L_STREAM - 1.6, (m[0], m[1] + dx, L_STREAM - 0.3), STONE, seg=8, smooth=False)
        nk.cyl(0.85, 0.5, (m[0], m[1] + dx, L_STREAM - 0.3), STONE, seg=8, smooth=False)
    for t in (0.22, 0.78):                                 # timber trestles under the deck, down to the rock
        q = (lerp(a[0], b[0], t), lerp(a[1], b[1], t))
        zt = lerp(a[2], b[2], t) - 0.5
        if on_path(q[1]) and q[0] > xp(q[1]) - 0.5:
            continue
        for dy in (-1.5, 1.5):
            nk.tube([(q[0], q[1] + dy, L_STREAM + 2.0), (q[0], q[1] + dy, zt)], 0.16, "wood_dark", sides=4)
        nk.tube([(q[0], q[1] - 1.5, L_STREAM + 4.0), (q[0], q[1] + 1.5, zt - 0.4)], 0.1, "wood_dark", sides=4)
        nk.tube([(q[0], q[1] + 1.5, L_STREAM + 4.0), (q[0], q[1] - 1.5, zt - 0.4)], 0.1, "wood_dark", sides=4)
    for p, z in ((a, L_CROSS), (b, L_WEST)):
        nk.deck([(p[0] - 0.9, p[1] - 2.2), (p[0] + 0.9, p[1] - 2.2), (p[0] + 0.9, p[1] + 2.2), (p[0] - 0.9, p[1] + 2.2)], z,
                "plaza_stone", to_ground=True, side=STONE)
    # the stone bridge: the Midway to the Witch Rise
    y = BY[1]
    a = (east_rim(y) + 1.8, y, m_way(east_rim(y) + 1.8))
    b = (west_rim(y) - 1.8, y, L_WEST)
    hp.stone_bridge(a, b, width=3.4, arch_rise=2.0)        # the path passes under its east half with 3.2 m clear
    t = clamp((a[0] - lerp(xr(y) - hw(y), xp(y), 0.5)) / (a[0] - b[0]), 0.0, 1.0)   # piers in the channel
    q = (lerp(a[0], b[0], t), y)
    zq = lerp(a[2], b[2], t) - 0.45 - 2.0 * (1 - abs(2 * t - 1) ** 1.6)
    for dy in (-1.2, 1.2):
        nk.cyl(0.55, zq - L_STREAM + 0.3, (q[0], q[1] + dy, L_STREAM - 0.3), STONE, seg=8, smooth=False)
    # its fall: from the Witch Rise's lip, under the bridge, breaking on the ledge, into a pool
    fy = y + 1.5
    wx = west_rim(fy)
    lz = L_WEST
    lx = xr(fy) - hw(fy) - 1.0 - lw(fy, -1)
    hp.lip_stones((wx - 0.3, fy - 1.1, lz), (wx - 0.3, fy + 1.1, lz), seed=7)
    nk.waterfall(((wx - 0.2, fy - 1.1, lz), (wx - 0.2, fy + 1.1, lz)), lz - (L_RAV + P["ledge_frac"] * (lz - L_RAV)),
                 mist=0.8, light=False, seed=4, id="bridge_falls_upper")
    ledge_z = L_RAV + P["ledge_frac"] * (lz - L_RAV)
    nk.waterfall(((lx + 0.2, fy - 1.0, ledge_z), (lx + 0.2, fy + 1.0, ledge_z)), ledge_z - (L_STREAM + 0.35), out=1.6,
                 mist=1.2, light=False, seed=5, tint=P["rav_fall_tint"], id="bridge_falls_lower")
    for k in range(4):
        hp.boulder(xr(fy) - hw(fy) + 0.9, fy - 1.2 + 0.8 * k, L_STREAM, 0.55, seed=80 + k, mat=hp.ROCK_DARK)
    # the rope bridge: the Midway to the West Ledge
    y = BY[2]
    za = m_way(y)
    a = (east_rim(y) + 1.8, y, za)
    b = (west_rim(y + 1.0) - 1.8, y + 1.0, L_MILE)
    for p, z in ((a, za), (b, L_MILE)):
        nk.deck([(p[0] - 0.8, p[1] - 1.6), (p[0] + 0.8, p[1] - 1.6), (p[0] + 0.8, p[1] + 1.6), (p[0] - 0.8, p[1] + 1.6)], z,
                "wood_dark", to_ground=True, side=STONE)
    hp.rope_bridge(a, b, width=3.1, sag=0.6)
    return


def rim_fence(side, y0, y1, z=None):
    pts, y = [], y0
    while y <= y1 + 0.01:
        pts.append(((east_rim(y) + 1.0) if side > 0 else (west_rim(y) - 1.0), y))
        y += 1.5
    if len(pts) > 1:
        hp.iron_fence(pts, z=south)


def fences():
    """Iron railings along every drop a guest could walk to, gaps where stairs and bridges leave."""
    gaps_e = sorted([(p[0] - 2.3, p[0] + 2.3) for p in P["rav_stairs"]] + [(y - 2.4, y + 2.4) for y in BY] +
                    [(29.4, 35.0)])                       # Bell Yard
    gaps_w = sorted([(y - 2.6, y + 2.6) for y in BY[:2]] + [(BY[2] - 1.0, BY[2] + 3.0), (BY[1] + 0.2, BY[1] + 3.0)])

    def runs(gaps, y0, y1):
        out, y = [], y0
        for g0, g1 in gaps:
            if g0 > y:
                out.append((y, min(g0, y1)))
            y = max(y, g1)
        if y < y1:
            out.append((y, y1))
        return [(a, b) for a, b in out if b - a > 1.0]
    for a, b in runs(gaps_e, RAV_Y0 - 2.0, RAV_Y1 + 1.0):
        rim_fence(1, a, b)
    for a, b in runs(gaps_w, RAV_Y0 - 2.0, RAV_Y1 + 1.0):
        rim_fence(-1, a, b)
    c = xr(RAV_Y1)
    r = rim_off(RAV_Y1) + 1.0
    hp.iron_fence([(c + r * math.cos(a), RAV_Y1 + r * math.sin(a)) for a in [i * PI / 6 for i in range(7)]], z=L_MILE)
    hp.iron_fence([(P["overlook_x"] - 0.3, P["steps_y"][0] - 0.2), (P["overlook_x"] - 0.3, P["overlook_y"] + 0.6)], z=L_MILE)
    # the Witch Rise's south lip
    hp.iron_fence([(X0 + 0.6, RAV_Y0 - 0.2 - 3.0), (P["west_x_south"] - 0.4, RAV_Y0 - 3.2), (P["west_x_south"] - 0.4, Y0 + 1.0)], z=L_WEST)
    # the Shelf's edge over the Mile roofs; the Hill's and the bastion's lips with lantern piers
    hp.iron_fence([(-95.6, P["shelf_y0"] + 0.6), (yard_x(P["shelf_y0"]) - 0.3, P["shelf_y0"] + 0.6)], z=L_SHELF)
    yt = min(YL_Y[0] - 0.6, hill_lip(yard_x(70.0)) - 0.5)
    hp.iron_fence([(yard_x(66.0) - 0.4, 66.0), (yard_x(yt) - 0.4, yt)], z=L_SHELF)

    def lip_line(xs, f, gap):
        pts = [(x, f(x) + 0.5) for x in xs if not (gap[0] <= x <= gap[1])]
        run = []
        for p in pts:
            if run and abs(p[0] - run[-1][0]) > 1.6:
                hp.iron_fence(run, z=L_HILL)
                run = []
            run.append(p)
        if len(run) > 1:
            hp.iron_fence(run, z=L_HILL)
    sx = S_LONG2[0][0]
    lip_line([X0 + 0.5 + i * 1.5 for i in range(int((P["hill_x1"] - X0) / 1.5) + 1)], hill_lip, (sx - 2.2, sx + 2.2))
    lip_line([P["hill_x1"] + i * 1.5 for i in range(int((NX1 - P["hill_x1"]) / 1.5) + 1)], bastion_lip, (P["hill_x1"] - 0.5, S_YARD2[1][0] + 0.6))
    k = 0
    x = X0 + 3.0
    while x < NX1 - 1.0:                                   # lantern piers along both lips
        f = hill_lip if x <= P["hill_x1"] else bastion_lip
        if not (sx - 2.6 <= x <= sx + 2.6) and not (P["hill_x1"] - 0.5 <= x <= S_YARD2[1][0] + 0.8):
            hp.pier_lantern(x, f(x) + 0.5, L_HILL, glow=hp.WIN_ORANGE if k % 2 else "window_warm", seed=k)
        x += P["pier_every"]
        k += 1
    # the manor crag's east lip: the plateau (30 m) is level to x = -47 and falls away to the court's seam height inside
    # the park wall, a pit with no way back (walk check: trap). The manor stair's top step and the lip beyond it are fenced.
    cx0 = CRAG_X1_LIP
    ya = S_MANOR[1][1] + 0.2
    hp.iron_fence([(NX1 + 0.35, ya), (cx0, ya), (cx0, Y1 - 0.45)], z=L_CRAG)      # to the north wall: the pit was entered round its end
    # the Hill's east edge in front of the manor stair: the flat (26 m) ends at x = -47 and falls to the court's seam height
    # under the stair's east half, entered by stepping off the Hill. A stone landing at the stair's foot, out to the park wall,
    # makes the Hill meet the wall (to_ground: its sides go down into the fall, behind the bastion's cliff skin)
    nk.deck([(CRAG_X1_LIP - 0.05, bastion_lip(NX1) + 0.1), (NX1 - 0.46, bastion_lip(NX1) + 0.1), (NX1 - 0.46, S_MANOR[0][1] + 0.05),
             (CRAG_X1_LIP - 0.05, S_MANOR[0][1] + 0.05)], L_HILL, "plaza_stone", to_ground=True, side=STONE)
    # the falls overlook's south edge: the Mile (10 m) drops 2 m to the Midway Top (8 m) along y = 34.5 from the overlook rail
    # west to the ravine's lip; the open edge let a guest step down into a pocket between the ravine and the Midway Top rock
    ov_y = P["overlook_y"] + 0.6
    xw = P["overlook_x"] - 0.3
    while not rav_hole(xw - 0.5, ov_y) and xw > X0:
        xw -= 0.5
    hp.iron_fence([(P["overlook_x"] - 0.3, ov_y), (xw, ov_y)], z=L_MILE)
    # the Mile's east end over the grand stair ramp
    hp.iron_fence([(P["ramp_x"] - 0.2, 49.8), (P["ramp_x"] - 0.2, P["mile_back_y"] - 0.2)], z=L_MILE)


def rims():
    """The park wall, spiked, with lantern piers and pumpkins along the inside of the south and east edges."""
    # no parapet along the Shelf and the Hill: an iron fence on the rock lip, open to the sky
    open_w = (X0 - 2.0, X0 + 2.0, Y0 + 1.0, Y1 + 2.0)
    open_n = (X0 - 2.0, CRAG_X0, Y1 - 2.0, Y1 + 2.0)
    nk.rim(P["rim_h"], STONE, STONE, pier=False, skip=[open_w, open_n], thick=0.92)
    hp.iron_fence([(X0 + 0.45, Y0 + 1.2), (X0 + 0.45, Y1 - 0.45), (CRAG_X0 + 0.2, Y1 - 0.45)], h=1.4, step=0.9, back=2.2)
    n = int((P["mile_back_y"] - Y0 - 2.0) / P["lip_pier_every"])
    for i in range(1, n + 1):                              # lantern piers on the west lip
        y = Y0 + 1.2 + i * P["lip_pier_every"]
        if any(abs(y - t_) < 2.0 for t_ in P["lip_trees"]):
            continue
        hp.pier_lantern(X0 + 0.45, y, nk.ground(X0 + 0.45, y), h=2.0, glow="window_warm" if i % 2 else hp.WIN_ORANGE, seed=i + 9)
    bh, bb, bs = P["big_tree"]
    for k, y in enumerate(P["lip_trees"]):
        x = X0 + 2.4                                       # a trunk 0.6 m off the fence left a gap too narrow to walk, and the
        tree("lip", x, y, nk.ground(x, y), bh - 1.0 + (k % 3), scale=bs, branches=bb, twist=0.8, seed=400 + k, crows=2)
    hp.spikes([(X0, Y0), (X1, Y0)], L_CROSS + 7.0 + 0.4) if False else None
    for (a, b) in (((X0 + 0.5, Y0 + 0.2), (-67.4, Y0 + 0.2)), ((-60.6, Y0 + 0.2), (X1 - 0.5, Y0 + 0.2))):
        L_ = abs(b[0] - a[0])
        n = max(1, int(L_ / P["rim_pier_every"]))
        for i in range(n + 1):
            x = lerp(a[0], b[0], i / n)
            z = nk.ground(x, Y0 + 1.0)
            hp.pier_lantern(x, Y0 + 1.0, z, h=2.4, glow=hp.WIN_ORANGE if i % 2 else "window_warm", seed=i)
    for (y0, y1) in ((Y0 + 2.0, 0.0), (8.5, 39.5)):        # the east edge (the hub's wall), our side
        n = max(1, int((y1 - y0) / P["rim_pier_every"]))
        for i in range(n + 1):
            y = lerp(y0, y1, i / n)
            hp.pier_lantern(X1 - 0.9, y, nk.ground(X1 - 0.9, y), h=2.4, glow="window_warm" if i % 2 else hp.WIN_ORANGE, seed=i + 3)
    for y in (42.0, 48.0, 54.0, 80.0, 86.0, 92.0, 98.0):
        x = NX1 - 0.9
        if CRAG_X0 <= x and y >= CRAG_Y0:
            continue
        hp.pier_lantern(x, y, nk.ground(x, y), h=2.4, seed=int(y))


# ================================================================ 3. SET PIECES FROM THE OLD LAND
REMAP_TENT = {"velvet_red": "velvet_purple", "cloth_white": hp.ROOF_B, "candy_red": "velvet_purple",
              "candy_white": hp.ROOF_B, "plush_pink": "velvet_pink", "window_warm": hp.PLUM, "window_violet": hp.PLUM}


def set_pieces():
    cap = nk.capture("legacy/build_hexwood.py")
    g = hp.grab
    SK = ("BUILDING", "PATH", "PHOTO", "SHOW", "MASCOT", "STAMP", "BILLBOARD")
    SKP = SK + ("PROP",)
    # the Manor of Maybe on its crag in the north-east, door to the south, windows poison green
    g(cap, hp.in_rect(-146.0, -126.0, -19.0, 3.0), (-132, -8), (MX, MY), L_CRAG, -PI / 2, kinds=("RIDE",), geometry=False,
      dyn=False, scale=MS)
    g(cap, hp.in_rect(*MANOR_RECT), (-132, -8), (MX, MY), L_CRAG, -PI / 2, skip_kinds=SKP, scale=MS,
      skip_mats=("leaf", "wisteria", "blossom_pink"),
      remap={"window_violet": hp.WIN_GREEN, "hex_window_rose": hp.WIN_GREEN, "neon_violet": hp.POISON})
    # the Violet Wheel and its gondola on Gallows Hill, turned to face south (DYN and RIDE yaw turn with it)
    g(cap, hp.in_rect(-141.6, -124.4, 36.5, 63.5), (-135, 50), P["axle"], L_HILL, -PI / 2, skip_kinds=SK, group_as="sky")
    for m in nk._manifest:
        if m["kind"] == "DYN" and m["id"] == "ferris_wheel":
            m["props"]["vis"] = "sky"
    # Glynn's Ring Toss on the Midway's east side, counter to the west
    g(cap, hp.in_obb(-90.5, 8.5, 0.72, -4.4, 4.4, -3.6, 2.6), (-90.5, 8.5), RING, m_way(RING[1]) + 0.3, WEST - 0.72,
      skip_kinds=SKP, remap=REMAP_TENT, skip_mats=("plush_black", "plush_pink", "black", "candy_white", "candy_mint"))
    # the Swooning Bell on the west side, facing east
    g(cap, hp.in_obb(-86, -14, NORTH + 0.12, -2.1, 2.1, -2.2, 1.5), (-86, -14), BELL, m_way(BELL[1]) + 0.25,
      EAST - NORTH - 0.12, skip_kinds=SKP, remap=REMAP_TENT)
    # the three stalls
    g(cap, hp.in_obb(-76, -11.5, NORTH, -2.7, 2.7, -2.05, 1.3), (-76, -11.5), CANDY, L_CROSS, EAST - NORTH,
      skip_kinds=SK, remap=dict(REMAP_TENT, velvet_pink="velvet_purple"))
    g(cap, hp.in_obb(-108.5, -12, NORTH + 0.25, -2.7, 2.7, -2.05, 1.3), (-108.5, -12), MADAM, L_MILE,
      EAST - NORTH - 0.25, skip_kinds=SK, remap=dict(REMAP_TENT, velvet_pink="velvet_purple"))
    g(cap, hp.in_obb(-101, 15, 0.25, -2.7, 2.7, -2.05, 1.3), (-101, 15), RIND, L_CROSS, WEST - 0.25,
      skip_kinds=SK, remap=dict(REMAP_TENT, velvet_pink="velvet_purple"))
    # the paper-star stage set, facing south behind its proscenium
    sx, sy = P["stage"]
    g(cap, hp.in_rect(-148.2, -140.3, 11.7, 22.3), (-145, 17), (sx, sy), L_HILL + 0.6, -PI / 2, skip_kinds=SKP,
      skip_mats=("wisteria", "leaf", "blossom_pink"))
    # the swing ride on the Midway's east side (its chairs: the pink seat is drawn clear of the purple back)
    hp.sink_seats(cap, "spin_swinger", (-90, 31.5), 3.0)
    g(cap, hp.in_circle(-90, 31.5, 4.75), (-90, 31.5), SWING, m_way(SWING[1]) + 0.1, skip_kinds=SKP, colliders=False,
      remap=REMAP_TENT)
    nk.collider_circle(SWING[0], SWING[1], 4.65, z0=m_way(SWING[1]) - 1, z1=m_way(SWING[1]) + 6)
    # the turning hex star on its mast at the Midway Top
    g(cap, hp.in_circle(-116, 28, 1.6), (-116, 28), MAST, L_TOP + 4.5, geometry=False, kinds=("DYN",))
    names = {"Hexwood Carnival": "Hexwood Carnival", "The Hexwood Haunted Manor": "The Manor of Maybe", "SKIP": "SKIP",
             "The Violet Wheel": "The Violet Wheel", "Glynn's Ring Toss": "Glynn's Ring Toss", "The Swooning Bell":
             "The Swooning Bell", "Candy Hex": "Candy Hex", "Madam's Pour": "Madam's Pour", "Ring & Rind": "Ring & Rind",
             "Paper Star Reading": "Paper Star Reading"}
    keep = []
    for m in nk._manifest:                                 # signs carry plain names only (bible/v3/STYLE.md)
        if m["kind"] == "SIGN":
            if m["id"] not in names:
                continue
            m["id"] = names[m["id"]]
            m["props"]["sub"] = ""
        if m["kind"] == "GAME" and m["id"] == "ringtoss":
            m["props"]["name"] = "Glynn's Ring Toss"
        keep.append(m)
    nk._manifest[:] = keep


RING = (-45.6, 15.8)
BELL = (-61.4, 31.0)
CANDY = (-57.0, -9.0)
MADAM = (-90.4, 33.2)
RIND = (-38.2, -7.0)
SWING = (-46.0, 32.6)
MAST = (-61.0, 37.6)


# ================================================================ 4. HOUSES (all through hexwood_parts.house)
HOUSES = []


def house(fx, fy, yaw, z, w, d=None, floors=2, **kw):
    d = d or P["house_depth"]
    HOUSES.append((fx, fy, w, d))
    party = kw.get("party", (False, False))
    if not all(party):
        kw.setdefault("side_windows", 2)                   # no blank flank where a path passes
    mats = dict(HOUSE_MATS, hexhouse_window=PANE) if kw.get("lod", 0) else HOUSE_MATS
    return recoloured(mats, hp.house, fx, fy, yaw, z, w=w, d=d, floors=floors, seed=len(HOUSES) + P["seed"], **kw)


def buildings():
    b = {}
    # the Crooked Mile, north side, west to east, Brim Alley after the third house
    x = P["mile_x0"]
    fy = P["mile_front_y"]
    for i, w in enumerate(P["mile_widths"]):
        if i == P["alley_after"]:
            b["alley"] = (x + P["alley_w"] / 2, fy + 4.5)
            x += P["alley_w"]
        y = fy + 0.3 * math.sin(x)
        house(x + w / 2, y, SOUTH + 0.04 * math.sin(i * 2.1), L_MILE, w, floors=3 if i % 2 == 0 else 2,
              shop=(i in (1, 2)), kind=P["mile_kinds"][i % len(P["mile_kinds"])],
              roof_h=15.0 if i == len(P["mile_widths"]) - 1 else None,
              party=(i > 0 and i != P["alley_after"], i < len(P["mile_widths"]) - 1 and i + 1 != P["alley_after"]))
        b[i] = (x + w / 2, y)
        x += w
    # the Mile's south side, facing north
    for cx, w in P["mile_south"]:
        house(cx, 41.6, NORTH, L_MILE, w, floors=2)
    # the Midway's east edge, backs to the hub's wall, facing west; one by the gate throat facing south
    for cy, w in P["east_row"]:
        house(-41.2, cy, WEST, m_way(cy) + 0.15, w, d=X1 - 0.4 + 41.2, floors=3)
    house(-37.6, 12.6, SOUTH, L_CROSS, 6.4, d=7.0, kind="spire")
    # the south wall by the Witch Walk gate, facing north
    for cx, w in P["se_row"]:
        house(cx, -15.0, NORTH, L_CROSS, w, floors=2)
    # the Witch Rise: the big striped hall, the witch-hat tower, the pavilion with a tree through it
    fx, cy, w, d = P["west_hall"]
    house(fx, cy, EAST, L_WEST, w, d=d, floors=2, roof_h=14.0, kind="twins")
    house(-91.6, 18.5, EAST, L_MILE, 6.4, d=8.0, kind="crone", ground=L_WEST)
    # the Yard: houses backed against its west cliff, facing east
    for fx_, fy_, w_ in P["yard_houses"]:                 # fx_: metres of yard between the cliff and the house front
        house(yard_x(fy_ + w_ / 2) + 0.3 + 7.0 + fx_, fy_, EAST, L_YARD, w_, d=7.0, kind="crone")
    # the Shelf: a second row of roofs over the Mile, facing north onto the Shelf's path, backs to the Mile
    for x_, w_ in P["shelf_houses"]:
        house(x_, P["shelf_y0"] + 0.4 + 7.0, NORTH, L_SHELF, w_, d=7.0, kind="warlock", lod=1, back_detail=True)
    # the south-west corner by the Witch Walk gate, facing north
    for fx_, fy_, w_ in P["sw_houses"]:
        house(fx_, fy_, NORTH, L_CROSS, w_, d=7.0, kind="spire")
    # Gallows Hill: two houses on the west edge north of the stage
    for k, (cy_, w_) in enumerate(P["hill_houses"]):
        house(-91.2, cy_, EAST, L_HILL, w_, d=8.0, kind=("warlock", "spire")[k % 2], lod=1)
    return b


def tree(name, x, y, z, h, **kw):
    """Every signature tree goes through here: P['tree_kit'] picks the kit. asset_garden's dead_tree: clawed
    branches, hanging lanterns on the heroes, a glowing face in the bole where the old tree had a hollow."""
    if P["tree_kit"] == "asset_garden":
        hollow = kw.get("hollow")
        lod = kw.get("lod", 0)
        sc = kw.get("scale", 1.0)
        h = h / sc
        t = AG.dead_tree(x, y, z, yaw=hollow if hollow is not None else R.uniform(0, TAU), palette="hexwood", scale=sc,
                         seed=kw.get("seed", 1), lod=lod, height=h * (1.12 if kw.get("low") else 1.0),
                         branches=kw.get("branches", 6 if kw.get("twigs") else 5), claw=0.75, twist=kw.get("twist", 0.6),
                         lanterns=min(6, kw.get("lanterns", 0)), face=hollow is not None and lod == 0)
        cx, cy, cr = t["collider"]
        nk.collider_circle(cx, cy, max(cr, 0.35), z0=z - 1.0, z1=z + 3.0)
        tips = t.get("tips") or []
        if kw.get("hat") and tips:
            top = max(tips, key=lambda q: q[2])
            hp.witch_hat(top[0], top[1], top[2] - 0.6, 2.4 * h * sc / 7.0, kw.get("seed", 0))
        for k_, q in enumerate(tips[:kw.get("crows", 0)]):
            hp.crow(q[0], q[1], q[2] + 0.02, k_ * 1.3)
        if t.get("face"):
            LX.glow(t["face"], "#ff8a2a", 0.8)
        return t
    return hp.gnarled_tree(x, y, z, h, **{k: v for k, v in kw.items() if k != "lod"})


def statues():
    """A raven and a jester on plinths, uplit (asset_garden statues, hexwood palette)."""
    for k, (kind, x, y, yaw) in enumerate(P["statues"]):
        st = AG.statue(x, y, nk.ground(x, y), yaw=yaw, kind=kind, palette="hexwood", seed=7 + k, height=3.4)
        nk.collider_circle(x, y, 0.9, z0=nk.ground(x, y) - 1, z1=nk.ground(x, y) + 3)
        up = st.get("uplight")
        if up:
            LX.pool(tuple(up["pos"]), 3.0, up["color"], 0.6)


# ================================================================ 5. GATES, HEX CROSS, THE WITCH WALK, THE MIDWAY
def gates():
    """The Witch Walk gate is ours (docs/maps/README.md, gates): the park's gate family, two-faced, hexwood inside.
    The hub builds the hexwood gate and the Court the west postern: we keep flat aprons there."""
    z = L_CROSS
    import asset_gate
    g = asset_gate.portal_gate("witch_walk", "hexwood", lod=1, seed=P["seed"])
    asset_gate.register(g)
    sg = (g.get("sign") or {}).get("a")
    if sg:
        nk.sign("Hexwood Carnival", tuple(sg["pos"]), sg["yaw"], sg["w"] * 0.95, sg["h"] * 0.9, style="gothic")
    gx, gy = park.portal("witch_walk")["x"], park.portal("witch_walk")["y"]
    fp = g.get("footprint") or []
    half = max((abs(q[0] - gx) for q in fp), default=5.0)
    deep = max((q[1] - gy for q in fp), default=2.0)
    ti, to = P["gate_turrets"]
    for s in (-1, 1):                                      # four turrets with striped spires to 16 m, red pennants
        for k, (dx, h, rh) in enumerate(((half + 1.5, 10.0, 8.0), (half + 1.5 + to - ti, 7.5, 6.5))):
            hp.turret(gx + s * dx, gy + 1.8, z, r=1.4 - 0.2 * k, h=h, roof_h=rh, mats=(hp.ROOF_A, hp.ROOF_B), flag="velvet_red",
                      seg=8)
        bx = gx + s * (half - 0.4)                         # a hat-crest banner beside the arch
        nk.box((1.2, 0.08, 5.0), (bx, gy + deep + 0.15, z + 2.6), "velvet_pink")
        nk.box((1.3, 0.1, 0.12), (bx, gy + deep + 0.15, z + 7.6), "gold")
        hp.witch_hat(bx, gy + deep + 0.26, z + 4.4, 0.35, seed=s) if False else None
        nk.cyl(0.36, 0.06, (bx, gy + deep + 0.24, z + 5.2), "gold", seg=8, rot=(PI / 2, 0, 0))
        for k in range(2):
            hp.pumpkin(gx + s * (half + 3.6 + 0.6 * k), gy + 3.6 + 0.3 * k, z, 0.32 + 0.06 * k, k)
    nk.light((X1 - 2.5, 4.0, z + 4.5), P["warm"], 1.2, 14)


def hex_cross():
    z = L_CROSS
    cx, cy = P["cross"]
    r = P["cross_r"]
    nk.disc_on(cx, cy, r, "plaza_stone", lift=0.03, inner=r - 0.7, seg=40, rings=1)
    hp.disc_on(cx, cy, 2.8, STONE, lift=0.04, seg=20, rings=1)
    nk.torus(2.8, 0.16, (cx, cy, z + 0.25), PALE, seg=24, sides=6)
    nk.torus(2.4, 0.07, (cx, cy, z + 0.12), hp.POISON, seg=24, sides=4)
    for k in range(9):                                     # glowing roots in the ring
        a = k * TAU / 9
        nk.tube([(cx + 0.6 * math.cos(a), cy + 0.6 * math.sin(a), z + 0.15), (cx + 2.2 * math.cos(a + 0.3), cy + 2.2 * math.sin(a + 0.3), z + 0.08)],
                0.06, hp.POISON, sides=3)
    tree("cross", cx, cy, z, 14.0, scale=1.4, branches=8, twist=0.8, seed=4, lanterns=10, crows=3, girth=2.1, hollow=SOUTH + 0.4, twigs=True)
    nk.collider_circle(cx, cy, 2.9, z0=z - 1, z1=z + 3)
    nk.light((cx, cy, z + 2.0), P["green"], 1.4, 12)
    nk.emitter("mist", (cx, cy, z + 0.15), w=6, d=6, color="#5fd08a")
    for i in range(6):
        a = 0.4 + i * TAU / 6
        x, y = cx + (r - 0.6) * math.cos(a), cy + (r - 0.6) * math.sin(a)
        hp.lantern_post(x, y, z, 3.6, glow="window_warm" if i % 2 else hp.WIN_ORANGE, yaw=a + PI)
    nk.put("bench", cx + 4.2, cy - 3.2, hp.yaw_to((cx + 4.2, cy - 3.2), (cx, cy)) + PI)
    nk.put("bench", cx - 4.4, cy + 3.0, hp.yaw_to((cx - 4.4, cy + 3.0), (cx, cy)) + PI)
    nk.sign("Hex Cross", (cx + 3.1, cy + 0.2, z + 1.2), EAST, 1.6, 0.4, style="wood")
    wx, wy = P["witch"]
    nk.mark("MASCOT", "witch", (wx, wy, z), hp.yaw_to((wx, wy), (cx, cy)), zone="hexwood")
    # the witch-hat tree south of the throat: Candy Hex and Ring & Rind round it
    tx, ty = P["hat_tree"]
    nk.disc_on(tx, ty, 4.4, "plaza_stone", lift=0.035, inner=3.7, seg=32, rings=1)
    tree("hat", tx, ty, z, 14.0, scale=1.4, branches=8, twist=0.8, seed=9, lanterns=9, glow="window_warm", hat=True, crows=1, girth=1.8, hollow=NORTH, twigs=True)
    nk.torus(1.6, 0.12, (tx, ty, z + 0.2), hp.ORANGE, seg=20, sides=4)
    for a in (0.0, 1.6, 3.2, 4.8):
        hp.pumpkin(tx + 2.1 * math.cos(a), ty + 2.1 * math.sin(a), z, 0.38 + 0.1 * (a > 2), a + PI / 2)
    nk.collider_circle(tx, ty, 2.5, z0=z - 1, z1=z + 3)
    nk.light((tx, ty, z + 2.6), P["orange"], 1.3, 12)
    hp.lectern(-40.4, -1.2, hp.yaw_to((-40.4, -1.2), (cx, cy)), z)
    hp.poster(-59.0, -14.0, EAST + 0.2, "poster_witch", 2.0, 2.9, base=z)
    hp.poster(-48.0, 10.4, SOUTH + 0.3, "zone_hexwood", 3.2, 1.9, z=1.1, base=z)


def witch_walk():
    z = L_CROSS
    pts = P["witch_walk"]
    nk.road_on(list(pts) + [P["cross"]], P["walk_w"], "plaza_stone", lift=0.035)
    Pw = nk._resample(list(pts), P["lamp_every"] * 1.5)
    for i, (x, y) in enumerate(Pw[1:], 1):
        q = Pw[i - 1]
        dx, dy = x - q[0], y - q[1]
        L_ = math.hypot(dx, dy) or 1
        nx, ny = dy / L_, -dx / L_
        s = 1 if i % 2 else -1
        hp.lantern_post(x + s * nx * (P["walk_w"] / 2 + 0.4), y + s * ny * (P["walk_w"] / 2 + 0.4), z, 3.4,
                        glow="window_violet" if s < 0 else hp.WIN_ORANGE, yaw=math.atan2(-s * ny, -s * nx))
    hp.booth(-67.6, -8.4, EAST + 0.2, z, w=3.6, d=2.4, mats=("velvet_purple", "gold"), goods=0, seed=11)
    hp.booth(-56.5, -16.6, WEST - 0.1, z, w=3.6, d=2.4, mats=("velvet_purple", "gold"), goods=2, seed=12)
    hp.caravan(-71.0, -17.0, EAST + 0.15, "", "", z=z)
    for k, y in enumerate((-12.0, -16.0)):
        hp.star_thread((-66.6, y, z + 4.3), (-60.0, y + 0.4, z + 4.3), sag=0.5, n=7, seed=k, size=(0.14, 0.24))


def midway():
    pts = list(P["midway"])
    w = P["midway_w"]
    nk.road_on(pts, w, MIDWAY_COBBLE, lift=0.035)
    # kerbs, lamp posts every lamp_every m and banner poles every banner_every m on both sides
    side = {}
    for s in (-1, 1):
        line = []
        for i, (x, y) in enumerate(pts):
            q0 = pts[max(0, i - 1)]
            q1 = pts[min(len(pts) - 1, i + 1)]
            dx, dy = q1[0] - q0[0], q1[1] - q0[1]
            L_ = math.hypot(dx, dy)
            line.append((x + s * dy / L_ * (w / 2 + 0.2), y - s * dx / L_ * (w / 2 + 0.2)))
        side[s] = line
        hp.kerb(line)
    k = 0
    for s in (-1, 1):
        Lp = nk._resample(side[s], P["lamp_every"])
        for i, (x, y) in enumerate(Lp[1:-1], 1):
            if any(abs(y - g) < 2.0 for g in (BY[1], BY[2], P["rav_stairs"][1][0])) and s > 0:
                continue
            if i % int(round(P["banner_every"] / P["lamp_every"])) == 0:
                hp.banner_pole(x + 0.3 * s, y, m_way(y), EAST if s > 0 else WEST, seed=k)
            else:
                hp.lantern_post(x + 0.3 * s, y, m_way(y), 3.6, glow=hp.WIN_ORANGE if k % 2 else "window_warm",
                                yaw=0.0 if s < 0 else PI)
            k += 1
    for y in (16.0, 23.0, 30.0, 37.0):
        za = m_way(y) + 5.6
        nk.garland((side[1][0][0] if False else -59.0, y, za), (-50.0, y + 1.2, m_way(y + 1.2) + 5.4), sag=0.7, spacing=0.5,
                   colors=("velvet_purple", "bulb", hp.ORANGE, "bulb"))
    # tree circles either side (lamp-ringed, thick trunks, lit hollows)
    for (tx, ty), sd in (((-62.6, 21.0), 1), ((-46.6, 24.2), -1)):
        z = m_way(ty)
        nk.disc_on(tx, ty, 3.4, "plaza_stone", lift=0.04, inner=2.8, seg=28, rings=1)
        tree("midway", tx, ty, z, 8.5, seed=int(tx * 3), lanterns=10, glow="window_warm", crows=2, girth=1.8,
             hollow=EAST if sd > 0 else WEST, low=3.4)
        nk.torus(1.4, 0.1, (tx, ty, z + 0.18), hp.ORANGE if sd > 0 else hp.POISON, seg=18, sides=4)
        for i in range(5):
            a = i * TAU / 5 + 0.3
            hp.bollard(tx + 3.1 * math.cos(a), ty + 3.1 * math.sin(a), z, glow=hp.WIN_ORANGE)
        nk.collider_circle(tx, ty, 2.0, z0=z - 1, z1=z + 3)
    # booths and tents hard against the walk; pumpkin piles, barrels, planters between
    hp.booth(-60.3, 36.0, EAST + 0.1, m_way(36.0) + 0.1, w=3.8, d=2.6, mats=("velvet_purple", "gold"), goods=1, seed=3)
    hp.booth(-49.0, 39.4, WEST - 0.1, L_TOP + 0.1, w=3.8, d=2.6, mats=("velvet_purple", "gold"), goods=0, seed=5)
    for k, (bx, by, byaw) in enumerate(P["shoulder_booths"]):    # the Midway's shoulders
        hp.booth(bx, by, byaw, m_way(by) + 0.05, w=3.6, d=2.4, mats=("velvet_purple", "gold"), goods=k % 3, seed=20 + k)
    for k, (bx, by) in enumerate(P["shoulder_stacks"]):
        zb = m_way(by)
        nk.put("barrel", bx, by, 0.4 * k)
        nk.put("barrel", bx + 0.8, by + 0.2, 1.1 * k)
        nk.put("crate", bx + 0.3, by - 0.8, 0.3 * k)
        AG.planter(bx - 1.4, by, zb, palette="hexwood", seed=k, shape="round", width=1.1, planting="spiral", lod=1)
        nk.collider_circle(bx - 1.4, by, 0.65, z0=zb - 1, z1=zb + 1.2)
    hp.booth(-46.8, 8.6, SOUTH + 0.3, L_CROSS + 0.05, w=3.4, d=2.4, mats=("velvet_purple", "gold"), goods=2, seed=6) if False else None
    hp.tent(-61.0, 15.0, 2.2, 2.4, 3.4, P["tent2"], yaw=EAST + 0.2, seg=12, flag="velvet_red", z=m_way(15.0)) if False else None
    for x, y in ((-58.8, 26.3), (-50.6, 28.4), (-58.9, 17.0), (-49.7, 12.0)):
        z = m_way(y)
        for k in range(3):
            hp.pumpkin(x + 0.5 * math.cos(k * 2.1), y + 0.5 * math.sin(k * 2.1), z, 0.28 + 0.06 * k, k)
        nk.collider_circle(x, y, 0.8, z0=z - 1, z1=z + 1.5)
    for x, y in ((-58.9, 33.6), (-50.2, 36.0)):
        nk.put("barrel", x, y, R.uniform(0, 6))
        nk.put("barrel", x, y + 0.9, R.uniform(0, 6))
    nk.light((-50.0, 14.0, L_CROSS + 4.5), P["warm"], 1.1, 12)
    nk.light((SWING[0], SWING[1], m_way(SWING[1]) + 7.0), P["orange"], 1.0, 13)
    nk.light((-58.0, 24.0, m_way(24.0) + 4.0), P["violet"], 1.0, 12)
    bell_yard()
    # the Midway Top: the hex-star mast
    z = L_TOP
    mx, my = MAST
    nk.cyl(0.9, 0.8, (mx, my, z), STONE, seg=8, smooth=False)
    for k in range(8):
        nk.cyl(0.26 - 0.015 * k, 1.5, (mx, my, z + 0.8 + 1.5 * k), "velvet_purple" if k % 2 else "gold", seg=8, caps=False)
    nk.collider_circle(mx, my, 0.95, z0=z - 1, z1=z + 3)
    for a in range(6):
        t = a * TAU / 6
        nk.garland((mx, my, z + 11.5), (mx + 7.0 * math.cos(t), my + 4.0 * math.sin(t), z + 4.6 + (0 if a % 2 else 1.0)), sag=0.9,
                   spacing=0.6, colors=("bulb", hp.ORANGE, "bulb", "neon_violet"))
    nk.light((mx, my, z + 6.5), P["warm"], 1.0, 14)


def bell_yard():
    """Bell Yard: behind the Swooning Bell, a yard the width of a cape on the lip of the ravine by the falls."""
    z = m_way(32.0)
    x1 = BELL[0] - 2.4
    x0 = max(east_rim(32.0) - 0.6, x1 - 5.4)
    nk.deck([(x0, 29.8), (x1, 29.8), (x1, 34.6), (x0, 34.6)], z, "plaza_stone", to_ground=True, side=STONE)
    nk.wall([(x1, 29.6), (x0 - 0.1, 29.6)], 2.6, STONE, 0.35, cap=PALE, z=z, step=2.7)
    nk.wall([(x1, 34.8), (x0 - 0.1, 34.8)], 2.6, STONE, 0.35, cap=PALE, z=z, step=2.7)
    hp.iron_fence([(x0 + 0.2, 29.9), (x0 + 0.2, 34.5)], z=z)
    nk.put("candelabra", x1 - 0.8, 34.0)
    nk.put("flower_urn", x1 - 0.7, 30.4)
    nk.light(((x0 + x1) / 2, 32.2, z + 2.6), "#ffb86a", 0.8, 8)
    nk.emitter("fireflies", ((x0 + x1) / 2, 32.2, z + 1.4), r=3)
    nk.date_spot("bell_yard", ((x0 + x1) / 2 + 0.4, 32.2, z), WEST, name="Bell Yard", style="yard")


# ================================================================ 6. THE WITCH RISE AND THE WEST LEDGE
def witch_rise():
    z = L_WEST
    hp.witch_tower(-95.0, -15.6, z, r=2.5, h=11.5, seed=2)
    nk.light((-91.5, -15.4, z + 3.0), P["orange"], 1.0, 12)
    hp.pavilion(-93.4, 7.8, z, r=3.8, tree_seed=23)
    nk.light((-93.4, 7.8, z + 3.0), P["warm"], 1.0, 12)
    for k, (x, y) in enumerate(((-83.0, -12.5), (-86.0, -14.0), (-88.6, -12.2), (-82.0, -9.8), (-87.4, -9.8))):
        if x < west_rim(y) - 1.0:
            hp.gravestone(x, y, z, R.uniform(-0.4, 0.4), 0.8 + 0.5 * R.random(), k)
    tree("grave", -86.0, 15.5, height(-86.0, 15.5), 7.0, seed=22, lanterns=4, crows=1, girth=1.3)
    nk.emitter("mist", (-90.0, -12.0, z + 0.15), w=16, d=6, color="#7a5ac8")
    for x, y in ((-88.6, -1.0), (-88.6, 11.0), (-97.5, 0.8)):
        hp.lantern_post(x, y, z, 3.4, glow="window_violet", yaw=PI)
    nk.pave([(west_rim(BY[0]) - 1.0, BY[0] - 3.0), (-89.0, BY[0] - 3.0), (-89.0, BY[0] + 2.0), (west_rim(BY[0]) - 1.0, BY[0] + 2.0)],
            "plaza_stone", lift=0.035)
    hp.poster(-89.0, -9.8, EAST - 0.2, "poster_argent", 1.8, 2.5, base=z)


def west_ledge():
    z = L_MILE
    for tx, ty in ((-89.6, 22.8), (-90.4, 36.6) if False else (-85.2, 37.6)):
        nk.put("cafe_table", tx, ty)
        nk.put("cafe_chair", tx - 0.85, ty, EAST, solid=False)
        nk.put("cafe_chair", tx + 0.85, ty, WEST, solid=False)
    for x, y in ((west_rim(22.0) - 1.6, 22.0), (west_rim(33.0) - 1.4, 33.0), (-98.4, 28.0)):
        hp.lantern_post(x, y, z, 3.6, glow="window_warm", yaw=0.0)
    hp.tent(-95.4, 25.4, 3.4, 3.2, 5.2, P["tent"], yaw=EAST, seg=18, flag="velvet_red", z=z)
    hp.poster(west_rim(20.6) - 1.2, 20.0, EAST - 0.3, "poster_luna", 1.7, 2.4, base=z)
    tree("grave", -98.0, 31.4, z, 8.0, seed=31, lanterns=3, crows=2, girth=1.2)
    hp.tent(-62.6, 8.4, 2.2, 2.4, 3.6, P["tent2"], yaw=EAST + 0.3, seg=12, flag="velvet_red", z=L_CROSS)
    nk.light((-92.0, 28.0, z + 3.0), P["warm"], 1.0, 13)
    nk.mark("PHOTO", "hexwood_falls", (-80.0, 39.6, z), hp.yaw_to((-80.0, 39.6), (xr(RAV_Y1), RAV_Y1)), name="The Falls")


# ================================================================ 7. THE CROOKED MILE AND BRIM ALLEY
def shop(sid, name, x, fy, fascia_w, z):
    y = fy - 0.15
    nk.box((fascia_w + 0.14, 0.07, 0.72), (x, y - 0.1, z + 3.35), "velvet_purple")
    for zz in (3.31, 4.07):
        nk.box((fascia_w + 0.26, 0.1, 0.05), (x, y - 0.1, z + zz), "gold")
    nk.sign(name, (x, y - 0.16, z + 3.71), SOUTH, fascia_w, 0.66, style="gothic")
    nk.mark("SHOP", sid, (x, y - 2.0, z), SOUTH, name=name)


def mile(b):
    z = L_MILE
    nk.road_on(list(P["mile_road"]), P["mile_w"], "plaza_stone", lift=0.035)
    fy = P["mile_front_y"]
    shop("charm_cabinet", "The Charm Cabinet", b[1][0], b[1][1], 5.4, z)
    shop("filigree_brim", "Filigree & Brim", b[2][0], b[2][1], 4.4, z)
    Lp = nk._resample([(x, y - 3.4) for x, y in P["mile_road"]], P["lamp_every"] * 2.0)
    for i, (x, y) in enumerate(Lp[1:-1]):
        hp.lantern_post(x, y + (0 if i % 2 else 6.6), z, 3.8, glow="window_warm" if i % 2 else hp.WIN_ORANGE,
                        yaw=PI / 2 if i % 2 else -PI / 2)
    nk.put("bench", -86.0, 42.6 + 0.0, NORTH) if False else None
    hp.gallows_lamp(-63.0, 41.6, z, 5.6, NORTH)
    nk.light((-84.0, 45.0, z + 4.0), P["warm"], 1.0, 14)
    nk.light((-66.0, 45.0, z + 4.0), P["violet"], 0.9, 13)
    for x in (-91.0, -83.0, -70.0, -62.0):
        nk.garland((x, fy - 0.6, z + 5.8), (x + 2.0, 42.2, z + 4.8), sag=0.6, spacing=0.55, colors=("bulb", hp.ORANGE, "bulb", "neon_violet"))
    nk.sign("The Crooked Mile", (-96.0, 43.0, z + 2.4), EAST, 2.4, 0.5, style="wood")
    # Brim Alley: the slot between the hat shop and its neighbour, under the cliff
    ax, ay = b["alley"]
    aw = P["alley_w"]
    nk.pave([(ax - aw / 2 + 0.3, fy + 0.2), (ax + aw / 2 - 0.3, fy + 0.2), (ax + aw / 2 - 0.3, P["mile_back_y"] - 0.2),
             (ax - aw / 2 + 0.3, P["mile_back_y"] - 0.2)], "cobble", lift=0.04)
    hp.rock_face([(ax + aw / 2, P["mile_back_y"] + 0.2), (ax - aw / 2, P["mile_back_y"] + 0.2)], L_MILE, L_SHELF, seed=44, cell=0.9)
    for k, y in enumerate((fy + 2.4, fy + 4.8, fy + 7.2)):
        nk.garland((ax - aw / 2 + 0.3, y, z + 4.2), (ax + aw / 2 - 0.3, y + 0.6, z + 4.0), sag=0.35, spacing=0.4,
                   colors=("bulb", "neon_violet"))
    # a string of hats across the alley, shop signs, shutters and a lit window pair on the flanks, vines
    for i in range(7):
        t = (i + 0.5) / 7
        hx, hy, hz = ax - aw / 2 + 0.4 + (aw - 0.8) * t, fy + 3.6, z + 3.3 - 0.4 * math.sin(PI * t)
        hp.witch_hat(hx, hy, hz, 0.3, seed=i, mat="velvet_purple" if i % 2 else "plush_black")
    nk.tube([(ax - aw / 2 + 0.3, fy + 3.6, z + 3.6), (ax, fy + 3.6, z + 3.25), (ax + aw / 2 - 0.3, fy + 3.6, z + 3.6)], 0.015, "iron", sides=3)
    for s in (-1, 1):
        x = ax + s * (aw / 2 - 0.08)
        for y in (fy + 2.4, fy + 5.6):
            nk.box((0.06, 1.1, 1.4), (x, y, z + 3.6), hp.WIN_ORANGE, yaw=0.0)
            for dy in (-0.75, 0.75):
                nk.box((0.08, 0.4, 1.5), (x - s * 0.05, y + dy, z + 3.55), "velvet_purple")
        nk.sign("Hats" if s < 0 else "Charms", (x - s * 0.1, fy + 1.0, z + 2.6), EAST if s < 0 else WEST, 1.0, 0.35, style="wood")
        hp.vine([(x - s * 0.06, fy + 7.8, z + 0.1), (x - s * 0.06, fy + 7.0, z + 3.0), (x - s * 0.06, fy + 4.0, z + 4.6)])
    hp.hatboxes(ax - 1.5, P["mile_back_y"] - 1.2, z, (3, 2), 4)
    hp.hatboxes(ax + 1.6, fy + 3.2, z, (2, 4, 1), 5, r=0.3)
    nk.collider_circle(ax - 1.5, P["mile_back_y"] - 1.2, 0.6, z0=z - 1, z1=z + 2)
    nk.collider_circle(ax + 1.6, fy + 3.2, 0.55, z0=z - 1, z1=z + 2)
    hp.lantern((ax + 1.7, P["mile_back_y"] - 0.7, z + 2.4), 0.9, glow="window_warm")
    nk.light((ax, fy + 6.6, z + 2.6), P["warm"], 0.8, 8)
    nk.sign("Brim Alley", (ax, fy + 0.3, z + 3.6), SOUTH, 1.8, 0.4, style="wood")
    nk.date_spot("brim_alley", (ax, fy + 6.4, z), SOUTH, mascot="witch", name="Brim Alley", style="alley")


# ================================================================ 8. THE SHELF, THE YARD, GALLOWS HILL, THE CRAG
def shelf():
    z = L_SHELF
    y0 = P["shelf_y0"]
    hx0 = min(x - w / 2 for x, w in P["shelf_houses"]) - 1.6
    hx1 = max(x + w / 2 for x, w in P["shelf_houses"]) + 1.6
    hy = y0 + 0.4 + 7.0 + 1.8
    nk.road_on([(-97.5, y0 + 1.6), (hx0, hy), (hx1, hy), (S_LONG1[0][0] - 3.0, f1y), (yard_x(64.2) - 0.5, 64.2)], 3.0, "cobble",
               lift=0.035)
    route = [(-97.5, y0 + 1.6), (hx0, hy), (hx1, hy), (S_LONG1[0][0] - 3.0, f1y), (yard_x(64.2) - 0.5, 64.2)]
    for q in nk._resample(route, P["pool_every"])[::1]:       # warm pools along the Shelf path
        LX.pool((q[0], q[1], z + 1.6), 3.5, "#ffc477", 0.5)
    k = 0
    for i in range(P["graves"]):
        x = -94.0 + i * 1.7 + R.uniform(-0.4, 0.4)
        y = (y0 + 5.6 if i % 2 else hill_lip(x) - 1.6) + R.uniform(-0.4, 0.4)
        if LAND_X[1] - 1.0 < x < LAND_X[0] + 1.0 or abs(x - S_LONG2[0][0]) < 3.0 or x > S_LONG1[0][0] - 0.5:
            continue
        if hx0 - 0.5 < x < hx1 + 0.5:
            continue
        if y > hill_lip(x) - 0.9 or abs(y - f1y) < 2.4:
            continue
        hp.gravestone(x, y, z, (NORTH if y < 64 else SOUTH) + R.uniform(-0.4, 0.4), 0.8 + 0.5 * R.random(), k)
        hp.lantern((x + 0.5, y, z + 0.35), 0.5, glow=hp.POISON if k % 3 == 0 else "window_warm")
        if k % 3 == 0 and k < 18:
            LX.glow((x, y - 0.3, z + 0.5), "#62ff7a", 1.0)
        k += 1
    tree("shelf", -80.5, 65.6, z, 14.0, scale=1.4, branches=8, twist=0.8, seed=41, lanterns=4, crows=2, girth=1.2, twigs=True)
    for x in (-91.0, -72.0, P["yard_x0"] - 3.0):
        hp.lantern_post(x, y0 + 1.0, z, 3.4, glow="window_violet", yaw=PI / 2)
    nk.emitter("mist", (-82.0, 64.0, z + 0.15), w=24, d=8, color="#6ad08a")
    LX.fog_along([(-98.0, hill_lip(-98.0) - 1.5, z), (-80.0, hill_lip(-80.0) - 1.5, z), (P["yard_x0"] - 1.0, 66.0, z)], width=5.0,
                 height=2.2, color="#9c8ad8", density=0.09)
    nk.light((-84.0, 66.0, z + 1.2), "#5ad07a", 0.6, 6)   # low and short: green stays on the graves
    # the fall from the Hill's lip into a basin on the Shelf
    fx = -93.0
    ly = hill_lip(fx) - 0.3
    a, b = (fx - 1.2, ly, L_HILL), (fx + 1.2, ly, L_HILL)
    hp.lip_stones(a, b, seed=12)
    by = ly - 2.4
    nk.cyl(2.0, 0.45, (fx, by, z - 0.1), STONE, seg=16, smooth=False) if False else None
    for i in range(14):
        t = i * TAU / 14
        nk.box((0.95, 0.4, 0.55), (fx + 1.9 * math.cos(t), by + 1.5 * math.sin(t), z - 0.1), STONE, yaw=t + PI / 2)
    nk.disc(1.9, (fx, by, z - 0.35), hp.ROCK_DARK, seg=16)
    nk.water([(fx + 1.9 * math.cos(t), by + 1.5 * math.sin(t)) for t in [i * TAU / 12 for i in range(12)]], z + 0.3,
             hp.POISON_WATER, style="poison", mesh=False, id="shelf_basin")
    nk.waterfall(((a[0], a[1], a[2]), (b[0], b[1], b[2])), L_HILL - (z + 0.3), mist=0.9, light=False, seed=8, id="hill_falls")
    nk.collider_circle(fx, by, 2.1, z0=z - 1, z1=z + 1.0)


def yard():
    """The Postern Yard: the Court's way in. A tree with lanterns, a house against the west cliff, a tent, lamp piers,
    and the switchback up the bastion to the manor."""
    z = L_YARD
    x0 = P["yard_x0"]
    ya, yb = P["yard_y0"] + 1.0, S_YARD1[0][1] - 2.0
    nk.pave([(yard_x(ya) + 1.0, ya), (NX1 - 1.0, ya), (NX1 - 1.0, yb), (yard_x(yb) + 1.0, yb)], "cobble", lift=0.035)
    tx, ty = -51.0, 67.4
    hp.disc_on(tx, ty, 2.2, STONE, lift=0.05, seg=16, rings=1)
    tree("yard", tx, ty, z, 12.0, scale=1.4, branches=8, twist=0.8, seed=51, lanterns=8, crows=1, girth=1.4, hollow=SOUTH, twigs=True)
    tnx, tny = P["yard_tent"]
    hp.tent(tnx, tny, 2.0, 2.4, 3.6, P["tent"], yaw=WEST, seg=12, flag="velvet_red", z=z)
    x = x0 + 2.5
    k = 0
    while x < NX1 - 2.0:                                   # lamp piers every 5 m along the Yard's south edge
        if abs(x - P["grand_x"]) > P["grand_w"] / 2 + 1.0:
            hp.pier_lantern(x, P["yard_y0"] + 0.7, z, h=2.2, glow="window_warm" if k % 2 else hp.WIN_ORANGE, seed=40 + k)
        x += 5.0
        k += 1
    nk.put("bench", -48.6, 67.0, WEST)
    nk.light((tx, ty, z + 3.4), P["warm"], 1.0, 13)
    for y in (P["yard_y0"] + 1.5, 69.2, S_YARD1[0][1] - 2.4):      # warm pools down the Yard's west side
        LX.pool((yard_x(y) + (8.6 if abs(y - 69.2) < 0.1 else 1.2), y, z + 1.6), 3.5, "#ffc477", 0.5)
    for x in (-56.0, -49.0):                               # violet on the bastion's foot
        LX.pool((x, 75.5, z + 2.0), 5.0, "#c79aff", 0.4)
    nk.emitter("mist", (-55.0, 70.0, z + 0.15), w=12, d=6, color="#7a5ac8")
    # wisps at the terrace feet and between the houses (docs/light/AUTHORING.md fog_along)
    mb = P["mile_back_y"]
    LX.fog_along([(-96.0, mb - 1.5, L_MILE), (yard_x(mb) - 1.0, mb - 1.5, L_MILE)], width=4.0, height=1.6, color="#a99ae6",
                 density=0.06)
    LX.fog_along([(p_[0], p_[1], L_MILE) for p_ in P["mile_road"]], width=4.0, height=1.2, color="#a99ae6", density=0.05)
    LX.fog_along([(yard_x(63.0) + 1.0, 63.0, L_YARD), (yard_x(74.0) + 1.0, 74.0, L_YARD)], width=3.0, height=1.5, color="#9c8ad8",
                 density=0.06)
    LX.fog_along([(-66.0, -18.5, L_CROSS), (-44.0, -18.5, L_CROSS)], width=3.0, height=1.2, color="#a99ae6", density=0.05)


def manor_tower(x, y, z, h, spire, r=2.2, lean=0.05, seed=0, dirn=None):
    """A leaning octagonal tower behind the manor: dark stone in three stages, green windows, a striped spire."""
    R_ = random.Random(seed)
    k3 = 3
    cx, cy = x, y
    for k in range(k3):
        hk = h / k3
        rk = r * (1.0 - 0.08 * k)
        nk.cyl(rk, hk + 0.05, (cx, cy, z + hk * k), STONE, seg=8, r2=rk * 0.97, smooth=False)
        nk.cyl(rk + 0.25, 0.35, (cx, cy, z + hk * (k + 1) - 0.2), PALE, seg=8, smooth=False)
        for j in range(4):
            a = j * PI / 2 + PI / 8 + k * 0.4
            f = F(cx + math.cos(a) * rk, cy + math.sin(a) * rk, a + PI / 2, z + hk * k)
            f.box((0.7, 0.14, 1.6), (0, 0, hk * 0.45), hp.WIN_GREEN)
        cx += math.cos(seed if dirn is None else dirn) * lean * hk
        cy += math.sin(seed if dirn is None else dirn) * lean * hk
    f = F(cx, cy, 0, z + h)
    hp.stripes_cone(f, [(r * 0.95 + 0.4, 0), (r * 0.6, spire * 0.4), (r * 0.25, spire * 0.8), (0.05, spire)],
                    (hp.ROOF_A, hp.ROOF_B), 12)
    bd = (seed if dirn is None else dirn) + 0.8             # the tip bends over like a witch's hat
    hp.taper([(cx, cy, z + h + spire * 0.75), (cx + 0.35 * math.cos(bd), cy + 0.35 * math.sin(bd), z + h + spire + 0.3),
              (cx + 1.4 * math.cos(bd), cy + 1.4 * math.sin(bd), z + h + spire + 0.5)], 0.32, 0.03, mat=hp.ROOF_A, sides=4)
    nk.collider_circle(x, y, r + 0.2, z0=z - 1, z1=z + h)


def crag():
    """The Manor crag: the leaning tower and two turrets behind the manor, dead trees on the forecourt."""
    z = L_CRAG
    tx, ty, th, tsp = P["manor_tower"]
    manor_tower(tx, ty, z, th, tsp, seed=3)
    for k, (x, y, h, sp, ln, dr) in enumerate(P["manor_spires"]):
        manor_tower(x, y, z, h, sp, r=1.8, lean=ln, seed=5 + k, dirn=dr)
    # the manor's fall, green, from the forecourt's lip into a basin on the bastion
    fx = P["manor_fall_x"]
    a, b = (fx - 1.0, CRAG_Y0 + 0.1, z), (fx + 1.0, CRAG_Y0 + 0.1, z)
    hp.lip_stones(a, b, seed=15)
    by = CRAG_Y0 - 2.4
    for i in range(12):
        t = i * TAU / 12
        nk.box((0.8, 0.35, 0.5), (fx + 1.7 * math.cos(t), by + 1.3 * math.sin(t), L_HILL - 0.1), STONE, yaw=t + PI / 2)
    nk.disc(1.7, (fx, by, L_HILL - 0.3), hp.ROCK_DARK, seg=14)
    nk.water([(fx + 1.7 * math.cos(t), by + 1.3 * math.sin(t)) for t in [i * TAU / 12 for i in range(12)]], L_HILL + 0.3,
             hp.POISON_WATER, style="poison", mesh=False, id="bastion_basin")
    nk.waterfall((a, b), z - (L_HILL + 0.3), out=1.6, amount=0.8, mist=1.2, spread=0.4, tint=P["rav_fall_tint"], light=True,
                 seed=11, id="manor_falls")
    nk.collider_circle(fx, by, 1.8, z0=L_HILL - 1, z1=L_HILL + 1.0)
    for k, (x, y, h) in enumerate(P["manor_turrets"]):
        hp.turret(x, y, z, r=1.4, h=h, roof_h=6.0, mats=(hp.ROOF_A, hp.ROOF_B), flag="velvet_red", seg=8)
    tree("crag", CRAG_X0 + 1.6, CRAG_Y0 + 1.4, z, 12.0, scale=1.3, branches=8, twist=0.8, seed=71, lanterns=4, crows=3, girth=1.3, twigs=True)
    tree("crag2", MX - 6.2, CRAG_Y0 + 1.6, z, 7.5, seed=72, lanterns=3, crows=2)
    tree("crag3", NX1 - 0.9, 95.5, z, 12.0, scale=1.3, branches=8, twist=0.8, seed=73, crows=2)
    for k, (dx, dy) in enumerate(((0.6, -4.0), (1.2, -7.6))):
        AG.pine(CRAG_X0 + dx, Y1 + dy, L_CRAG, palette="hexwood", seed=80 + k, style="crag", windswept=0.6, height=7.0 - k,
                lod=1)
    LX.accent((MX, CRAG_Y0 + 1.0, z + 2.0), P["green"])
    a_, _, w_ = S_MANOR
    for sgn in (-1, 1):
        ux = a_[0] + sgn * (w_ / 2 + 0.9)
        AG.urn(ux, a_[1] + 0.2, L_HILL, palette="hexwood", seed=90 + sgn, height=1.6, planting="flame", lod=1)
        nk.collider_circle(ux, a_[1] + 0.2, 0.5, z0=L_HILL - 1, z1=L_HILL + 2)
    ph = (S_MANOR[0][0] - 3.6, bastion_lip(S_MANOR[0][0] - 3.6) + 1.8)
    nk.mark("PHOTO", "hexwood_manor", (ph[0], ph[1], L_HILL), hp.yaw_to(ph, (MX, MY + 4.0)), name="Manor Gate")


def hill():
    z = L_HILL
    sx, sy = P["stage"]
    # the proscenium frame round the paper-star stage set, the seating bowl falling south of it
    pw, ph = P["proscenium"]
    front = sy - 4.6
    try:
        import asset_proscenium
        pr = recoloured(STAGE_MATS, asset_proscenium.build, sx, front - 1.3, z, yaw=SOUTH, width=pw, height=ph, columns=1,
                        depth=2.2, floor_h=0.6, apron=1.6, foot_spacing=0.45, openness=0.85)
        lip = pr.get("lip", (sx, front - 3.0, z + 0.6))
        nk.deck([(sx - pw / 2 + 0.3, front - 2.4), (sx + pw / 2 - 0.3, front - 2.4), (sx + pw / 2 - 0.3, front + 0.2),
                 (sx - pw / 2 + 0.3, front + 0.2)], z + 0.6, "wood_dark", to_ground=True, side=STONE)
    except Exception as e:                                 # noqa: BLE001
        print("HEX proscenium failed:", e)
        lip = (sx, front - 3.0, z + 0.6)
    nk.collider_box(sx, front - 1.3, pw, 2.6, 0.0, z0=z - 1.0, z1=z + 0.5) if False else None
    cx, cy = sx, lip[1] - 0.4
    a0, a1 = P["bowl_arc"]
    hp.seat_bowl(cx, cy, z, 3.2, P["bowl_rows"], P["bowl_row_d"], P["bowl_rise"], -PI / 2 + a0, -PI / 2 + a1)
    rmax = 3.2 + P["bowl_rows"] * P["bowl_row_d"]
    nk.mark("SHOW", "paperstar", (cx, cy - 2.4, z), NORTH, name="Paper Star Reading")
    nk.sign("Paper Star Reading", (sx + pw / 2 + 0.8, front - 2.2, z + 1.4), SOUTH, 2.4, 0.5, style="wood")
    hp.bulbs([(cx + (rmax + 0.1) * math.cos(-PI / 2 + a0 + (a1 - a0) * i / 30), cy + (rmax + 0.1) * math.sin(-PI / 2 + a0 + (a1 - a0) * i / 30),
               z + P["bowl_rows"] * P["bowl_rise"] + 0.2) for i in range(31)], spacing=0.5, r=0.08)
    nk.light((cx, cy - 2.0, z + 5.0), "#ff9ad0", 1.1, 14)
    # the ring path round the Wheel, a lamp every hill_lamp_every metres
    ring = list(P["hill_ring"])
    nk.road_on(ring + [ring[0]], 3.0, "plaza_stone", lift=0.04)
    Lp = nk._resample(ring + [ring[0]], P["hill_lamp_every"])
    for i, (x, y) in enumerate(Lp[:-1]):
        q = Lp[i + 1]
        dx, dy = q[0] - x, q[1] - y
        L_ = math.hypot(dx, dy) or 1
        ox, oy = dy / L_ * 1.9, -dx / L_ * 1.9
        hp.lantern_post(x + ox, y + oy, nk.ground(x + ox, y + oy), 3.6, glow="window_warm" if i % 2 else hp.WIN_ORANGE,
                        yaw=math.atan2(-oy, -ox))
    ax, ay = P["axle"]
    nk.sign("The Violet Wheel", (ax + 5.5, ay - 9.0, z + 3.0), SOUTH, 3.0, 0.6, style="gothic")
    # three big striped tents east of the Wheel
    for k, (tx, ty) in enumerate(P["wheel_tents"]):
        tz = L_HILL
        hp.tent(tx, ty, P["tent_r"], 2.8, 4.6, P["tent"] if k % 2 == 0 else P["tent2"], yaw=hp.yaw_to((tx, ty), (ax, ay - 10)),
                seg=14, flag="velvet_red", z=tz)
    # the gallows tree and its crows on the south-west lip, more dead trees
    gx_, gy_ = P["gallows_tree"]
    tree("gallows", gx_, gy_, nk.ground(gx_, gy_), 14.0, scale=1.4, branches=8, twist=0.8, seed=61, lanterns=8, crows=4, girth=1.6, hollow=EAST, twigs=True)
    nk.light((gx_ + 1.5, gy_ + 1.5, z + 1.0), P["orange"], 1.0, 12)
    hp.gallows_lamp(S_LONG2[1][0] + 2.6, S_LONG2[1][1] + 1.0, z, 6.4, SOUTH, glow="window_warm")
    mx_, my_ = P["moon"]
    paper_moon(mx_, my_, NORTH, z)
    nk.light((ax + 8.0, ay - 11.0, z + 4.0), P["violet"], 1.2, 16)
    nk.emitter("fireflies", (-84.0, 80.0, z + 1.8), r=10)
    nk.emitter("mist", (-80.0, 76.0, z + 0.15), w=18, d=6, color="#7a5ac8")



def paper_moon(x, y, yaw, z):
    """The crescent-moon photo seat (PHOTO hexwood_moon)."""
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


# ================================================================ 9. MARKS
def marks():
    cx, cy = P["cross"]
    (ra, rb, _), (ma, mb, _) = S_RAV
    nk.lane("lane_hexwood_1", [(X1 - 2.0, 4.0), (cx + 6.0, 4.0)] + [p for p in P["witch_walk"]][::-1] + list(P["witch_walk"])
            + [(cx + 3.0, cy + 6.0), (X1 - 9.0, 6.0)], start_z=L_CROSS)
    mid = list(P["midway"])
    nk.lane("lane_hexwood_2", mid + [(P["grand_x"], 47.0), (-70.0, 45.0), (-90.0, 45.0), (-90.0, 36.0),
                                     (west_rim(BY[2] + 1) - 1.5, BY[2] + 1.0), (east_rim(BY[2]) + 1.5, BY[2]), (-55.0, 27.0),
                                     (-54.5, 19.0), (east_rim(BY[1]) + 1.5, BY[1]), (west_rim(BY[1]) - 1.5, BY[1]),
                                     (-88.0, 6.0), (west_rim(BY[0]) - 1.5, BY[0] - 0.6), (east_rim(BY[0]) + 1.5, BY[0]),
                                     (cx - 3.0, cy + 1.0)], start_z=L_CROSS)
    nk.lane("lane_hexwood_3", [(ra[0] + 1.0, ra[1]), ra[:2], rb[:2]] +
            [((xp(y) + xw(y)) / 2 - 0.1, y) for y in (-2.0, 2.0, 6.0, 10.0, 14.0, 18.0)] + [mb[:2], ma[:2],
                               (-58.0, ma[1]), (-55.0, 8.0), (-58.5, -5.0)], start_z=L_CROSS)
    (a1, b1, _), (a2, b2, _), (a3, b3, _) = S_MILE_W, S_LONG1, S_LONG2
    ring = list(P["hill_ring"])
    nk.lane("lane_hexwood_4", [(-75.0, 45.0), a1[:2], b1[:2], (-88.0, f1y), a2[:2], b2[:2], a3[:2], b3[:2]] + ring +
            [ring[0], b3[:2], a3[:2], b2[:2], a2[:2], S_SHELF_YARD[1][:2], S_SHELF_YARD[0][:2], (-53.0, 65.0),
             S_GRAND[1][:2], S_GRAND[0][:2], (-60.0, 46.0)], start_z=L_MILE)
    nk.lane("lane_hexwood_5", [(-60.0, BY[2]), (east_rim(BY[2]) + 1.5, BY[2]), (west_rim(BY[2] + 1) - 1.5, BY[2] + 1.0),
                               (-92.0, 28.0), (-90.0, 42.0), (-70.0, 44.5), (-61.5, 43.0), (-61.5, 38.0), (-56.0, 30.0)],
            start_z=m_way(BY[2]))
    nk.lane("lane_hexwood_6", [(NX1 - 2.0, 72.0), (-55.0, 72.0), S_SHELF_YARD[0][:2], S_SHELF_YARD[1][:2], (-75.0, 62.0),
                               S_SHELF_YARD[1][:2], (-55.0, 66.0)], start_z=L_YARD)


def _tris():
    return sum(sum(len(f) - 2 for f in b["f"]) for b in nk._buckets.values())


_PROF = {}
if os.environ.get("HEX_PROFILE"):
    import traceback
    _add0 = nk.add

    def _add(verts, faces, mat, group=None, smooth=False):
        if mat in ("iron", "gold", "bulb", "hex_pumpkin", "wood_dark", "hex_stone_pale", "black", "stone_gothic"):
            st = traceback.extract_stack(limit=8)[:-1]
            fn = "/".join(f"{f.name}:{f.lineno}" if f.name == "set_pieces" else f.name for f in traceback.extract_stack()[:-1]
                          if f.filename.endswith(("hexwood_parts.py", "build_hexwood.py")) and "legacy" not in f.filename)
            fn = "/".join(fn.split("/")[:3])
            if any("legacy" in f.filename for f in st):
                return _add0(verts, faces, mat, group, smooth)
            k = (mat, fn)
            _PROF[k] = _PROF.get(k, 0) + sum(len(f) - 2 for f in faces)
        return _add0(verts, faces, mat, group, smooth)
    nk.add = _add
_T = {}
_t0 = _tris()
for _fn in (escarpment, ravine, cliffs, stairs, bridges, fences, rims, set_pieces, buildings, gates, hex_cross, witch_walk,
            midway, witch_rise, west_ledge, None, shelf, yard, crag, hill, statues, marks):
    if _fn is None:
        mile(B)
        _name = "mile"
    else:
        _r = _fn()
        _name = _fn.__name__
        if _fn is buildings:
            B = _r
    _t1 = _tris()
    _T[_name] = _t1 - _t0
    _t0 = _t1
_bm = {}
for _k, _b in nk._buckets.items():
    _m = _k[1]
    _bm[_m] = _bm.get(_m, 0) + sum(len(f) - 2 for f in _b["f"])
for _k, _v in sorted(_PROF.items(), key=lambda kv: -kv[1])[:400]:
    print("PROF", _v, _k)
print("HEX materials", len(_bm), sorted(_bm))
print("HEX tris by mat", sorted(((v, k) for k, v in _bm.items()), reverse=True)[:16])
print("HEX tris by part", {k: v for k, v in sorted(_T.items(), key=lambda kv: -kv[1])}, "terrain+", _tris() - sum(_T.values()))
# fewer, shared material names (docs/materials/AUTHORING.md: each distinct name is a draw call per cell)
MERGE_MATS = {"hexhouse_roof_dark_damson": ROOF_PLUM, "hexhouse_roof_dark_mulberry": ROOF_PLUM, "hexhouse_roof_dark_plum": ROOF_PLUM,
              "hexhouse_roof_light_damson": ROOF_MAGENTA, "hexhouse_roof_light_mulberry": ROOF_MAGENTA,
              "hexhouse_roof_light_plum": ROOF_MAGENTA, "hex_roof_violet": ROOF_PLUM, "hex_roof_lilac": ROOF_MAGENTA,
              "stone_gothic": RUBBLE, "plaza_stone": FLAGS, "cloth_white": BOARDS_PLUM, "candy_white": BOARDS_PLUM,
              "hex_rock": "rock_hexwood", "hex_rock_dark": "rock_hexwood_base", "hex_moss": "rock_hexwood_moss",
              "hexhouse_lantern": "hex_lantern_amber", "garden_hexwood_lantern": "hex_lantern_amber",
              "hexhouse_chimney": "stone_gothic", "garden_hexwood_conifer_light": "garden_hexwood_conifer"}
for _k in list(nk._buckets):
    _g, _m, _c = _k
    if _m in MERGE_MATS:
        _src = nk._buckets.pop(_k)
        _dst = nk._buckets.setdefault((_g, MERGE_MATS[_m], _c), {"v": [], "f": [], "s": []})
        _n = len(_dst["v"])
        _dst["v"].extend(_src["v"])
        _dst["f"].extend([[_n + i for i in f] for f in _src["f"]])
        _dst["s"].extend(_src["s"])
print("HEX materials after merge", len({k[1] for k in nk._buckets}))
print("regrounded", nk.reground())
nk.audit("hexwood")
counts = {}
for m_ in nk._manifest:
    counts[m_["kind"]] = counts.get(m_["kind"], 0) + 1
print("HEX marks", counts)
print("HEX houses", len(HOUSES), "stairs", [round(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5, 1) for a, b, w in
                                            S_RAV + [S_MILE_W, S_LONG1, S_LONG2, S_GRAND, S_MANOR]])
for a_, b_, w_ in S_RAV + [S_MILE_W, S_LONG1, S_LONG2, S_SHELF_YARD, S_GRAND, S_MANOR]:
    run = ((b_[0] - a_[0]) ** 2 + (b_[1] - a_[1]) ** 2) ** 0.5
    if abs(b_[2] - a_[2]) / run > 0.55:
        print("HEX WARNING steep flight", a_, b_, round(abs(b_[2] - a_[2]) / run, 2))


def seal_lip_gaps(face_x, y0, y1, walker=0.85):
    """A walker is 0.8 m wide. Where something solid (a captured leg of the Wheel, a house's round collider, a trunk) stands
    closer than that to the west fence's inner face, a guest can squeeze in between it and the fence, is pushed through the
    thin box or jams there for good (walk check: trap). Fill each such slot, from the fence to the solid's edge, at the
    solid's own heights; the fill lies inside the narrowest part of the slot, nobody could stand there."""
    n = 0
    for m in list(nk._manifest):
        if m["kind"] != "COLLIDER":
            continue
        x, y, p = m["pos"][0], -m["pos"][2], m.get("props", {})
        if m["id"] == "circle":
            r = p.get("r", 0.5)
            if not (face_x + 0.02 < x - r < face_x + walker):
                continue
            half = math.sqrt(max(0.0, r * r - max(0.0, x - face_x - walker) ** 2))
            ya, yb, gap = max(y0, y - half), min(y1, y + half), x - r - face_x
        else:
            c, s_ = abs(math.cos(m.get("yaw", 0.0))), abs(math.sin(m.get("yaw", 0.0)))
            ex, ey = c * p.get("w", 1) / 2 + s_ * p.get("d", 1) / 2, s_ * p.get("w", 1) / 2 + c * p.get("d", 1) / 2
            gap = (x - ex) - face_x
            if not (0.02 < gap < walker):
                continue
            ya, yb = max(y0, y - ey), min(y1, y + ey)
        if yb - ya < 0.05:
            continue
        nk.collider_box(face_x + gap / 2 + 0.02, (ya + yb) / 2, gap + 0.1, yb - ya, 0.0, z0=p.get("y0"), z1=p.get("y1"))
        n += 1
    return n


print("sealed lip gaps", seal_lip_gaps(X0 + 0.6, Y0 + 1.2, Y1 - 0.45))
hp.drop_hidden_twins()        # wall-segment end caps inside the masonry (they exported as invalid meshes)
hp.lips_on_face()             # every fall's lip onto the face it pours from (the runtime measured 0.5 to 1.2 m inside)
nk.export("hexwood", preview=[
    ((-64, -24, 8), (-60, 10, 7)),          # the Witch Walk gate, looking north up the land
    ((-55, 8, 6.5), (-56, 38, 12)),         # up the midway
    ((-62, 2.5, 7), (-86, 2, 12)),          # the covered bridge to the Witch Rise
    ((xr(-6), -6, 1.7), (xr(20), 20, 4)),   # in the ravine
    ((-92, 44, 12), (-60, 47, 13)),         # the Crooked Mile
    ((-75, 75, 27.8), (-81, 95, 40)),       # the Wheel from the Hill
    ((-50, -30, 70), (-70, 40, 8)),         # bird's eye from the south, like the sheet
    ((-68, 42, 150), (-68, 42.1, 0)),       # plan
])
