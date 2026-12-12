"""SIREN'S LAGOON (zone "lagoon"): a pirate harbour in a deep oval bowl of cliffs (docs/maps/codex/lagoon.png,
bible/v3/lands.md). You look down into it from everywhere.

  +15  the lighthouse crag in the north-east corner (the kit's striped light), up a railed stair and a short bridge
  +8   Harbour Street behind the skull, climbing from the hub gate (+4) by a broad stair; the Smuggler's lane
       comes down from the circuit portal (+4); a kit row and the tavern (roof deck, SEAT marks) on its north side;
       the skull's headland stands in it, its face turned towards the west ledge, net sheds on its back
  +4   the gate deck: a timber lookout on the hub gate's sightline, out over the west ledge
  +1   the mid tier: the west ledge (The Siren's Kiss on the cliff, the swing ship's platform out over the water on
       piles), the bastion and its bridge head, the shelf walk along the north-east wall under the stair's head
       (Tideglass), the north-east block (shanties on the park wall); the kit's rope bridge across the falls' pool
       joins west and east
  -5   the quays round the oval: the north-east hillside (asset_shanty.cluster: a quay boardwalk on piles, the
       Smuggler's Stair as three trestle flights up to the street, four houses, pads and a rope bridge; its top flight
       stands on the shelf's rock beside the watchtower) and a second trestle stair on the east up to the block; the
       east quay with the Mutiny, two shops and the warehouse with
       its crane, the curved south promenade under the sea wall, the west quay (boat shed, shanty, a row on piles
       over the water)
  -6   deep water (bed -10). The falls pour from a skull in the north cliff; Stolen Tide circles the lagoon and
       passes behind the falls under the skull's chin, into the grotto.

Every house, shed, stair on trestles, boardwalk, pier and rope bridge is asset_shanty (the pirate-port kit); the land
registers what each call returns (lp.kit_register: colliders, walks, bulb rows, lantern glows and pools, doors).

The basin is not height field: the terrain only carries the street level and the rock bank; everything below
the rim is a hole filled with mesh (cliff strata, quay walls, flat walk surfaces). Every dimension below comes
from PARAMS; change a level, a width or a count there and the walks, colliders, lanes, path and marks follow.

Run: blender -b --factory-startup --python-exit-code 1 -P build_lagoon.py [-- --no-preview]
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

PARAMS = dict(
    # ---- levels (m)
    gate=4.0,                    # the hub gate and the circuit portal: park.base there, never changes
    street=8.0,                  # Harbour Street behind the skull
    crag=15.0,                   # the lighthouse crag
    mid=1.0,                     # the mid tier: west ledge, bastion, north-east shelf and block
    quay=-5.0,                   # every quay
    water=-6.0,                  # the lagoon's surface
    bed=-10.0,                   # its deepest bed
    run_per_m=1.75,              # metres of stair run per metre of rise
    clear_w=3.0,                 # clear width kept on every route (mascots are 2.45 m)
    stair_w=3.0,                 # every stair, bridge and boardwalk (mascot: 3 m clear)
    # ---- the outline
    bank_x=29.8,                 # the west rock bank under the hub's wall
    rim_y=-44.6,                 # the cliff line under Harbour Street
    front_y=-34.5,               # the north row's fronts
    street_stair_x=37.0,         # where Harbour Street climbs from the gate level to the street level
    lane_x=(60.5, 67.5),         # the Smuggler's lane from the circuit portal
    lane_foot_y=-27.0,           # ... its foot (gate level) at the portal end
    neck_x=(47.8, 62.5),         # the falls' neck in the north wall
    bastion=(62.5, 66.5, -53.0),  # x0, x1, south face of the stair's foot (rock; a timber bridge head beyond it)
    shelf_y=-52.65,              # south face of the north-east shelf (rock; the hillside's top flight stands on it)
    block=(91.0, -56.1),         # west and south faces of the north-east block
    east_front_x=89.6,           # house fronts on the east quay
    ledge_south_y=-75.5,         # south face of the west ledge
    prom_w=7.0,                  # the south promenade between the water and the sea wall
    seawall_h=8.6,               # sea wall above the quay
    # the water's edge along the quays, from the bastion round to the ledge (smoothed, jittered)
    # (the north-east is water up to the shelf's rock face, crossed by a boardwalk landing on piles)
    quay_edge=((86.0, -52.7), (86.1, -57.0), (85.8, -62.0), (85.8, -72.0), (85.3, -84.5),
               (83.6, -88.4), (79.5, -90.6), (72.0, -91.7), (64.0, -92.0), (56.0, -91.3), (50.2, -89.2),
               (46.8, -85.2), (45.6, -80.0), (45.2, -76.2)),
    # the ledge's east face into the water, south to north
    ledge_edge=((44.3, -75.5), (44.6, -71.0), (45.0, -65.5), (45.6, -58.5), (46.2, -52.0), (46.4, -48.5), (47.4, -45.9), (48.6, -45.0)),
    # ---- set pieces
    # the skull (asset_rock's carved skull) in the headland's face: chin just under z 0, crown under the headland top;
    # its mouth's floor at +0.5, the fall leaving the lower jaw at fall_lip; a separate boat arch at the waterline
    skull=dict(x=56.0, w=12.5, h=16.0, relief=5.5, mouth=(6.0, 5.0), mouth_floor=0.5, teeth=6, fall_w=5.0, fall_lip=1.0,
               boat_arch=(5.0, 3.2), grotto_depth=9.0,
               mouth_card=(0.85, 0.8, 0.5)),   # the glow card in the mouth: share of the mouth's width, height; its light
    # the rock the skull is carved in, over the street. swing: metres its face's west end stands south of the rim (the
    # face turns towards the west ledge and the hub gate about its east end); chamfer (along the back, along the east
    # end): the north-east corner cut off, so the Smuggler's lane looks past it to the basin
    headland=dict(x=(45.5, 63.8), back_y=-39.5, top=(16.3, 17.6), swing=3.9, chamfer=(5.6, 4.4)),
    lean_tos=2,                  # net sheds against the headland's back on Harbour Street (lean_to_size: w, d, h)
    lean_to_size=(3.6, 0.9, 3.3), lean_to_off=0.85,   # ... off: how far the rock's relief stands out of its line
    gate_deck=dict(width=3.2, length=8.0),   # the timber lookout at gate level on the hub gate's sightline, over the ledge
    belvederes=(44.6, 65.0),     # x: small lookouts at the headland's two ends
    swing=(41.5, -62.6), swing_r=(9.0, 13.2),       # the Crimson Excuse's platform (a rounded square)
    bridge_y=-56.0, bridge_sag=0.5,
    ship=(80.5, -77.5), ship_len=20.0, ship_bowsprit=3.0,   # asset_ship galleon, bow north, starboard to the quay
    wreck=(66.0, -84.0, 1.3), wreck_len=11.0, wreck_sunk=0.86,
    buoys=((59.5, -87.2), (62.6, -88.6), (65.4, -88.0)),       # Broadside of Roses' three barrel buoys
    lantern_boats=((58.0, -68.0, 0.4), (66.0, -71.5, -0.7), (62.5, -64.5, 1.9)),   # lit boats adrift on open water
    # ---- the pirate-port kit (asset_shanty): every house, the tavern, the sheds, the light, the timber walks
    house_kit="shanty",          # "shanty": asset_shanty builds every house site; "facade": the old plastered cottage
    kit_lod=(0, 1),              # lod of kit buildings beside a path / more than ~40 m from one (or out of reach)
    kit_budget=(1500, 2400),     # triangles a lod 0 shanty may spend (the kit drops or adds dressing to fit)
    kit_seed=4,                  # base seed of every kit building (same seed, same port)
    # the north-east hillside IS the Smuggler's Stair: asset_shanty.cluster from the quay boardwalk up to the street
    # (three flights, four houses, the upper route with its rope bridge); depth under 14.3 keeps the kit's top-landing
    # house off (it would stand on the shelf walk); houses: None = every site
    cluster=dict(x=78.9, front_y=-62.4, width=24.4, depth=14.2, flights=3, first=1, seed=2, lod=0, houses=None),
    east_stair=dict(pad=1.9, slope_max=0.7),   # the second stair, quay boardwalk to the block: rock pad at its head (m), steepest flight
    garden_palms=3,              # palms on the rock between the flights
    tavern=dict(width=17.0, depth=9.5, seed=2, storeys=3),      # on Harbour Street's north side, east of the lane
    east_row=(("shanty", "pearl", 7.4, dict(storeys=3, sign="fish", roof="gable")),      # kind, shop key, width, options
              ("shanty", "compass", 8.0, dict(storeys=2, sign="anchor", roof="side")),
              ("warehouse", None, 13.0, dict(crane="left", depth=8.5))),
    east_gap=1.0,                # party gap along the east quay
    westquay_row=(("boat_shed", 6.0, dict(slip=0.0)), ("shanty", 7.2, dict(storeys=3))),   # against the bank: kind, width
    westquay_depth=6.2,
    north_row=dict(seed=8, storeys=(3, 4), depth=(6.0, 7.6), width=(6.0, 8.5)),   # kit row east of the street stair
    water_row=dict(a=(48.6, -88.4), b=(46.0, -76.4), seed=4, mix={"shanty": 1.0, "net_loft": 0.25}, storeys=(1, 3),
                   depth=(5.0, 5.8), width=(5.0, 5.6)),        # stilted over the water off the west quay's lip
    watchtower=(88.3, 6.0, 0.1),     # on the shelf's rock between the hillside and the block: x, platform height, splay
    pennant=(1.2, 0.8, 2.6),         # ridge pennants on the north row and the tavern: length, hoist, pole (m)
    crag_outline=((90.0, -25.6), (99.6, -25.6), (99.6, -44.6), (93.6, -45.4), (90.6, -42.6), (89.9, -36.0)),
    crag_stair_x=87.6, crag_stair_y0=-42.2,
    lighthouse=(96.4, -37.6, 14.0, 0.3),      # asset_shanty.lighthouse: x, y, height, yaw
    jetty_x=56.0, jetty_len=5.6,
    locker_x=(69.6, 75.6), locker_len=4.4,
    # ---- counts and spacings
    north_houses=("townhouse_blue", "townhouse_rose", "hotel_inn", "house_timber_eaves_inn", "townhouse_mint", "townhouse_cream"),
    ledge_houses=1,              # stilted shanties on the west ledge against the cliff, east of the gate deck (the last is The Siren's Kiss)
    block_houses=2,              # on the north-east block, backs on the east wall
    quay_wall_step=2.0,          # length of one segment of the quay wall and its kerb
    lamp_spacing=4.5,            # lantern posts along every quay edge
    cliff_plants=0.55,           # share of the cliff shelves that carry flowers or vines
    rock_foot=20,                # outcrops at the sea wall's outer foot
    rock_foot_size=(3.0, 5.0), rock_foot_sink=0.45,
    drain=dict(width=2.0, amount=1.5, drop=5.5, lip=0.9),   # the two drains through the sea wall: fall width, amount, drop, lip's reach beyond the outer face
    cliff_lod=dict(ledge=1, crag=1, skull=0),   # asset_rock lod of the big faces
    bollard_spacing=7.0,
    wall_lamp_spacing=7.0,       # lanterns on the sea wall
    rail_lamp_spacing=8.0,       # lamps along the street rail
    towers=3,                    # towers along the sea wall
    palms=5,                     # palms in planters on the promenade
    crag_palms=(4, 3), crag_palm_h=(5.0, 6.5),   # palms on the headland and on the lighthouse crag
    mermaid=(49.0, -51.6, 2.6),  # the mermaid statue on a rock in the falls' pool: x, y, yaw
    boat=((56.0, -84.4), (58.2, -81.2), (63.0, -79.0), (70.0, -78.6), (74.8, -76.0), (74.4, -71.0), (72.6, -66.4), (67.4, -65.0),
          (62.4, -62.6), (60.2, -56.0), "grotto", (52.0, -55.0), (53.4, -60.0),
          (55.2, -67.0), (56.4, -75.0), (56.2, -80.5)),     # "grotto": the pass under the skull's chin, below
    boat_grotto=((2.4, 4.2), (1.3, 0.0), (0.0, -4.0), (-1.3, 0.0), (-2.4, 4.2)),   # (along the face, out from it) from the boat arch
    seed=5,
    # ---- palette
    rock_palette=dict(name="lagoon_dusk", base="#1b1622", mid="#3f3550", top="#7d6f86", moss="#3b5a3a",
                      dressed="#5a4e66", mortar="#17121d", rb=0.3, rm=0.75),
    rock=("rock", "lagoon_rock"), street_mat="cobble", quay_mat="plaza_stone", ledge_mat="plaza_stone",
)
# LAGOON_PARAMS='{"mid": 1.4, "block_houses": 1}' overrides top-level entries for a trial build (the parametric test)
for _k, _v in __import__("json").loads(os.environ.get("LAGOON_PARAMS", "{}")).items():
    PARAMS[_k] = dict(PARAMS[_k], **_v) if isinstance(PARAMS.get(_k), dict) and isinstance(_v, dict) else _v
P = PARAMS
V = Vector
PI, TAU = math.pi, math.tau
R = random.Random(P["seed"])
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0     # yaw of something FACING that way
yaw_of = lp.yaw_of
GATE, STREET, CRAG_Z, MID, QUAY, WATER, BED = (P[k] for k in ("gate", "street", "crag", "mid", "quay", "water", "bed"))
RUN, SW = P["run_per_m"], P["stair_w"]
BANK, RIM, FRONT = P["bank_x"], P["rim_y"], P["front_y"]

nk.begin("lagoon")
lp.ROCK_PALETTE = P["rock_palette"]
import nklight as L  # noqa: E402


def materials():
    nk.mat_def("lagoon_sail", "#9c1a33", 0.85, 0.0, "#ff3a5a", 0.18)
    nk.mat_def("lagoon_bone", "#c9bea4", 0.85, 0.0)
    nk.mat_def("lagoon_skull", "#8f9a8c", 0.95, 0.0)
    nk.mat_def("lagoon_skull_dark", "#141c1e", 1.0, 0.0)
    nk.mat_def("lagoon_moss", "#4d6a3e", 1.0, 0.0)
    nk.mat_def("lagoon_eye", "#7ffcf2", 0.3, 0.0, "#2ff5e8", 3.0)
    nk.mat_def("lagoon_rock", "#3f3550", 0.95, 0.0)
    nk.mat_def("lagoon_sand", "#b9a57c", 1.0, 0.0)
    nk.mat_def("lagoon_lantern", "#fff3c8", 0.2, 0.0, "#ffc46a", 3.0)
    nk.mat_def("lagoon_rope", "#b8996a", 0.9, 0.0)
    nk.mat_def("lagoon_bougain", "#c8318f", 0.8, 0.0, "#c8318f", 0.22)
    nk.mat_def("lagoon_lamp", "#fff3c8", 0.2, 0.0, "#ffd27a", 6.0)
    nk.mat_def("lagoon_glow", "#5ff2ea", 0.4, 0.0, "#35e6e0", 2.4)
    nk.mat_def("lagoon_jelly", "#e0a4ff", 0.3, 0.0, "#c070ff", 2.6, 0.75)
    nk.mat_def("lagoon_beam", "#fff1c0", 0.2, 0.0, "#ffe2a0", 1.4, 0.16)
    nk.mat_def("lagoon_roof", "#8a1c2e", 0.7, 0.0)


materials()


# ================================================================ 0. DERIVED OUTLINE
def S(x):
    """Harbour Street's height at x: the gate level by the hub, a broad stair up to the street level."""
    x0 = P["street_stair_x"]
    x1 = x0 + RUN * (STREET - GATE)
    if x <= x0:
        return GATE
    if x >= x1:
        return STREET
    return GATE + (STREET - GATE) * (x - x0) / (x1 - x0)


STREET_STAIR = (P["street_stair_x"], P["street_stair_x"] + RUN * (STREET - GATE))
# the gate deck: x0, x1 (between the bank stair and the street stair's foot), its south end
GATE_DECK = (BANK + SW + 0.8, BANK + SW + 0.8 + P["gate_deck"]["width"], P["rim_y"] - P["gate_deck"]["length"])
assert GATE_DECK[1] <= STREET_STAIR[0], "the gate deck runs into the street stair"
LANE_MID = (P["lane_x"][0] + P["lane_x"][1]) / 2
LANE_TOP_Y = P["lane_foot_y"] - RUN * (STREET - GATE)          # where the lane's stair reaches the street


def street_z(x, y):
    if P["lane_x"][0] - 0.5 < x < P["lane_x"][1] + 0.5 and y > LANE_TOP_Y:
        if y >= P["lane_foot_y"]:
            return GATE
        return STREET + (GATE - STREET) * (y - LANE_TOP_Y) / (P["lane_foot_y"] - LANE_TOP_Y)
    return S(x)


BX0, BX1, BY = P["bastion"]
SHELF_Y = P["shelf_y"]
BLOCK_X, BLOCK_Y = P["block"]
NECK0, NECK1 = P["neck_x"]

QUAY_EDGE = lp.catmull(P["quay_edge"], n=4, jit=0.25, rng=random.Random(P["seed"] + 1))
LEDGE_EDGE = lp.catmull(P["ledge_edge"], n=3, jit=0.3, rng=random.Random(P["seed"] + 2))
# the sea wall follows the promenade's edge, prom_w out, and bends to meet the bank and the east border
_prom = [p for p in QUAY_EDGE if p[1] < -87.5]
_wall_mid = lp.offset(_prom, P["prom_w"])[::-1]                 # the land lies to the left of travel
SEAWALL = lp.catmull([(BANK, _wall_mid[0][1] + 1.5)] + _wall_mid[1:-1][::2] + [(99.6, _wall_mid[-1][1] + 3.0)], n=3)
SEAWALL = [p for p in SEAWALL if BANK - 0.01 <= p[0] <= 99.61]

# the water: ledge face, the neck (with the grotto behind it), the bastion, the quay edge
WATER_POLY = (LEDGE_EDGE[:-1] + [(NECK0 + 0.4, RIM + 0.4), (NECK1, RIM + 0.4), (BX0, BY), (BX1, BY), (BX1, SHELF_Y - 0.05)] +
              QUAY_EDGE[:-1])
# the quays: one C-shaped surface from the bastion's east face round to the ledge's foot
QUAY_POLY = ([(QUAY_EDGE[0][0], SHELF_Y), (BLOCK_X, SHELF_Y), (BLOCK_X, BLOCK_Y), (99.6, BLOCK_Y)] + SEAWALL[::-1] +
             [(BANK, P["ledge_south_y"]), (P["ledge_edge"][0][0], P["ledge_south_y"])] + QUAY_EDGE[::-1])
# the mid tier: the west ledge, and the bastion + shelf + north-east block
LEDGE_POLY = [(BANK, RIM), (NECK0, RIM)] + LEDGE_EDGE[::-1] + [(BANK, P["ledge_south_y"])]
_WEDGE = lp.resample(WATER_POLY + WATER_POLY[:1], 1.0)[::2]


def bed_z(x, y):
    """The lagoon's bed: shallow along every wall (where the water glows), bed level in the middle; a shoal
    under the wreck."""
    d = min(math.hypot(x - ex, y - ey) for ex, ey in _WEDGE) if lp.inside_poly(WATER_POLY, x, y) else 0.0
    zz = max(BED, WATER - 0.7 - d * 0.75)
    wx, wy, _ = P["wreck"]
    k = math.hypot((x - wx) / 6.0, (y - wy) / 8.5)
    return max(zz, WATER - 1.3 - 2.0 * k * k) if k < 1 else zz


def rock_z(x, y):
    """What the kit's piles and trestle legs stand on at (x, y): the street, the bank, the mid tier, the quay or
    the lagoon's bed (the kit's `ground`)."""
    if y >= RIM:
        return CRAG_Z if lp.inside_poly(P["crag_outline"], x, y) else street_z(x, y)
    if x < BANK:
        return bank_z(x, y)
    if lp.inside_poly(WATER_POLY, x, y):
        return bed_z(x, y)
    if lp.inside_poly(LEDGE_POLY, x, y):
        return MID
    if in_block(x, y) or (x >= BX1 and y > SHELF_Y) or (BX0 <= x < BX1 and y > BY):
        return MID
    return QUAY


def kit_lod(far=False):
    return P["kit_lod"][1 if far else 0]


def kit_seed(k):
    return P["kit_seed"] * 100 + k


# The north-east hillside comes first: the kit's cluster climbs from a quay boardwalk on piles to the landing of
# the Smuggler's Stair, and the stair's flights are laid out from where the cluster's top landing arrives.
import asset_shanty as AS  # noqa: E402
# the east stair: flight 1 east along the boardwalk's line, a landing by the wall, flight 2 back west to a rock pad
ES_Y2 = BLOCK_Y - SW / 2 - 0.05
ES_Y1 = ES_Y2 - SW - 0.25
ES_PAD = (BLOCK_X + P["east_stair"]["pad"], ES_Y2 - SW / 2)       # the pad's east face (x), its south face (y)


def in_block(x, y):
    return x >= BLOCK_X and (y > BLOCK_Y or (x <= ES_PAD[0] and y > ES_PAD[1]))


BOAT_LIFT = 0.04                                                   # a moored boat rides this far above the water sheet
LIFT = 0.02                                                        # a deck, floor or sign stands this far off the ground it lies on
DECK_Z = QUAY + 0.05                                               # timber decks lie a plank above the quay
_cl = P["cluster"]
# the shelf walk (mid tier, along the rim) passes under the stair's head: no post of the kit may stand on it
SHELF_WALK_S = _cl["front_y"] + _cl["depth"] + 0.1                 # its south edge: just behind the cluster's back edge
SHELF_WALK = [(BX1, SHELF_WALK_S, MID), (BLOCK_X, SHELF_WALK_S, MID), (BLOCK_X, RIM, MID), (BX1, RIM, MID)]
HILL = AS.cluster(_cl["x"], _cl["front_y"], DECK_Z, SOUTH, width=_cl["width"], depth=_cl["depth"], rise=STREET - DECK_Z,
                  flights=_cl["flights"], ground=rock_z, first=_cl["first"], seed=_cl["seed"], lod=_cl["lod"],
                  budget=P["kit_budget"], keep_clear=[SHELF_WALK], **({"houses": _cl["houses"]} if _cl["houses"] is not None else {}))
HILL_EXIT = HILL["anchors"]["exit"][0]
HEAD = (HILL_EXIT[0] - SW / 2 - 0.3, HILL_EXIT[0] + SW / 2 + 0.3)   # the stair head's bridge to the street (x0, x1)
assert abs(HILL_EXIT[2] - STREET) < 0.05, "the hillside's stair does not reach the street level"
assert RIM - SHELF_WALK_S >= P["clear_w"] + 0.2, "the shelf walk behind the hillside is under the clear width"
assert HILL_EXIT[0] + SW / 2 < BLOCK_X and SHELF_Y < HILL_EXIT[1], "the hillside does not stand on the shelf"
NE_POLY = [(BX0, RIM), (99.6, RIM), (99.6, BLOCK_Y), (ES_PAD[0], BLOCK_Y), (ES_PAD[0], ES_PAD[1]), (BLOCK_X, ES_PAD[1]),
           (BLOCK_X, SHELF_WALK_S), (BX1, SHELF_WALK_S), (BX1, BY), (BX0, BY)]                 # the walkable mid tier
NE_ROCK = [(BX1, SHELF_WALK_S), (BLOCK_X, SHELF_WALK_S), (BLOCK_X, SHELF_Y), (BX1, SHELF_Y)]  # the rock the top flight stands on
CRAGP = list(P["crag_outline"])
HX0, HX1 = P["headland"]["x"]
HBACK = P["headland"]["back_y"]
# the headland's face: from its west end, `swing` metres south of the rim, to its east end on the rim; (u, v) =
# metres east along it from the skull's centre line, metres out from it (towards the water)
FACE = ((HX0, RIM - P["headland"]["swing"]), (HX1, RIM))
FACE_T = (V(FACE[1]) - V(FACE[0])).normalized()
FACE_N = V((FACE_T.y, -FACE_T.x))
FACE_S = (P["skull"]["x"] - HX0) / FACE_T.x                         # the skull's place along the face (m)
FACE_YAW = math.atan2(FACE_N.x, -FACE_N.y)                          # nk yaw of something facing out of the face


def face_pt(u, v=0.0):
    c = V(FACE[0]) + FACE_T * (FACE_S + u) + FACE_N * v
    return (c.x, c.y)


def face_y(x):
    return FACE[0][1] + (FACE[1][1] - FACE[0][1]) * (x - HX0) / (HX1 - HX0)


BOAT_PTS = [q for p in P["boat"] for q in ([face_pt(u, v) for u, v in P["boat_grotto"]] if p == "grotto" else [p])]
BDECK = (BX0, BX1 + 0.3, BY + 0.1, P["bridge_y"] - SW / 2 - 0.3)   # the timber bridge head off the bastion: x0, x1, y1, y0


def headland_top(x, y=0.0):
    """The headland's ragged top (m)."""
    t0, t1 = P["headland"]["top"]
    return t0 + (t1 - t0) * (0.5 + 0.3 * math.sin(x * 0.83 + 1.1) + 0.2 * math.sin(x * 2.1))


def in_basin(x, y):
    return y < RIM


def hole(cx, cy):
    """Everything below the rim is mesh; so is the crag. Cells within half a metre of a cliff line go too, so
    the ground's edge always lies behind the cliff's cap."""
    if cx > BANK - 0.5 and cy < RIM + 0.5:
        return True
    return lp.inside_poly(CRAGP, cx, cy) or any(lp.inside_poly(CRAGP, cx + dx, cy + dy)
                                               for dx, dy in ((0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5)))


def bank_z(x, y):
    return max(park.base(x, y), MID + 1.6) if y < RIM else street_z(x, y)


def height(x, y):
    if x < BANK and y < RIM:
        return bank_z(x, y)
    return street_z(x, y)


def surface(cx, cy):
    if cx < BANK and cy < RIM:
        return "rock"
    if FRONT - 0.5 < cy < RIM + 10:
        return P["street_mat"] if cy < FRONT else "plaza_stone"
    return "plaza_stone"


nk.terrain(height, surface, hole, seam=2.0)


# ================================================================ 1. THE BOWL
def bed():
    """The lagoon's bed: a bowl, shallow along every wall (where the water glows) and 4 m down in the middle; a
    rock shoal under the wreck; an invisible floor under the whole basin so nobody steps into the void."""
    xs = [p[0] for p in WATER_POLY]
    ys = [p[1] for p in WATER_POLY]
    x0, x1, y0, y1 = math.floor(min(xs)) - 1, math.ceil(max(xs)) + 1, math.floor(min(ys)) - 1, math.ceil(max(ys)) + 1
    edge = lp.resample(WATER_POLY + WATER_POLY[:1], 1.0)

    def z(x, y):
        return bed_z(x, y) + R.uniform(-0.15, 0.15)
    step = 1.5
    nxs, nys = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    G = [[(x0 + i * step, y0 + j * step) for i in range(nxs)] for j in range(nys)]
    Z = [[z(*G[j][i]) for i in range(nxs)] for j in range(nys)]
    for j in range(nys - 1):
        for i in range(nxs - 1):
            cs = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            pts = [V((G[b][a][0], G[b][a][1], Z[b][a])) for a, b in cs]
            if not any(lp.inside_poly(WATER_POLY, p.x, p.y) for p in pts):
                continue
            nk.add(pts, [[0, 1, 2], [0, 2, 3]], "lagoon_sand" if max(p.z for p in pts) > WATER - 2.2 else "rock")
    # boulders at the foot of every wall
    for x, y in edge[::3]:
        if R.random() < 0.55:
            lp.blob((x + R.uniform(-0.8, 0.8), y + R.uniform(-0.8, 0.8), BED + 2.2), R.uniform(0.9, 2.0), "lagoon_rock",
                    (1.3, 1.1, 1.0), 0.3, 6, 4)
    nk.walk([(26, -100, BED - 1), (100, -100, BED - 1), (100, RIM, BED - 1)])
    nk.walk([(26, -100, BED - 1), (100, RIM, BED - 1), (26, RIM, BED - 1)])


def the_water():
    # a stand-in sheet of any outline (the runtime draws the real water from the mark)
    lp.flat(WATER_POLY, WATER, "water", walk=False)
    nk.water(WATER_POLY, WATER, style="lagoon", glow=1.2, light=1.3, wave=0.35, foam=0.8,
             life={"jellyfish": 9}, mesh=False)
    # no haze over the open water (it veiled the far quays and drew a ring of dither on the surface): the only
    # mist is the fall's own and the fog box at its foot (skull_and_falls)


ROCK = P["rock"]
LEDGES = []
# a rock face along a walk: upright, no talus, buttresses or ledges standing into the clear width
WALK_FACE = dict(batter=0.0, talus=0.0, relief=0.5, buttress=0, ledges=0.0, fissure=0.4)


def cliffs():
    """Every rock face of the bowl: the shared rock kit (asset_rock.cliff) in strata, darker purple-grey. A cliff's
    face is to the RIGHT of travel. Walls under a walk stop 0.3 m under it with a short cap (no crests in the rail)."""
    C = lp.cliff
    sg = P["seed"] * 10
    walk_edge = dict(top_rough=0.0, cap=0.5, moss=0.15)
    walk_face = dict(walk_edge, **WALK_FACE)
    # the north wall under Harbour Street: over the ledge to the headland; behind the grand stair; over the shelf
    LEDGES.extend(C([(BANK, RIM), (STREET_STAIR[0], RIM), (HX0, RIM)], lambda x, y: S(x) - 0.3, MID - 0.3, seed=sg + 1,
                    kit=walk_edge))
    C([(HX1, RIM), (93.6, RIM - 0.2)], STREET - 0.3, MID - 0.3, seed=sg + 6, kit=walk_face)
    # the ledge's face into the water, the bastion's faces, the shelf's and the block's faces (rock, not masonry)
    LEDGES.extend(C(LEDGE_EDGE, MID - 0.3, BED, seed=sg + 7, kit=walk_edge, lod=P["cliff_lod"]["ledge"]))
    C([(BX0, RIM - 0.4), (BX0, BY)], MID - 0.3, BED, seed=sg + 8, kit=walk_edge)
    C([(BX0, BY), (BX1, BY)], MID - 0.3, BED, seed=sg + 9, kit=walk_edge)
    C([(BX1, BY), (BX1, SHELF_Y)], MID - 0.3, BED, seed=sg + 10, kit=walk_edge)
    qx = QUAY_EDGE[0][0]
    LEDGES.extend(C([(BX1, SHELF_Y), (BLOCK_X, SHELF_Y)], MID - 0.3, lambda x, y: BED if x < qx else QUAY - 0.5, seed=sg + 16, kit=walk_edge))
    C([(BLOCK_X, SHELF_Y), (BLOCK_X, ES_PAD[1]), (ES_PAD[0], ES_PAD[1]), (ES_PAD[0], BLOCK_Y)], MID - 0.3, QUAY - 0.5, seed=sg + 17,
      kit=walk_edge)
    C([(ES_PAD[0], BLOCK_Y), (99.6, BLOCK_Y)], MID - 0.3, QUAY - 0.5, seed=sg + 18, kit=walk_edge)
    # the west bank under the hub: down to the ledge, then down to the west quay
    LEDGES.extend(C([(BANK, P["ledge_south_y"]), (BANK, RIM - 0.3)], lambda x, y: bank_z(x - 0.8, y) - 0.3, MID - 0.3, seed=sg + 11,
                    kit=walk_face))
    C([(BANK, SEAWALL[0][1]), (BANK, P["ledge_south_y"])], lambda x, y: bank_z(x - 0.8, y) - 0.3, QUAY - 0.3, seed=sg + 12, kit=walk_face)
    # the crag: its south face over the north-east block, its west face over the street end; the crest stays under
    # the lookout's rail
    cr = CRAGP
    crag_edge = dict(top_rough=0.0, cap=0.4, moss=0.2)
    C([cr[2], cr[3], cr[4]], CRAG_Z - 0.35, MID - 0.3, seed=sg + 13, kit=dict(walk_face, cap=0.4, moss=0.2), lod=P["cliff_lod"]["crag"])
    # the west face runs along the crag stair's east edge: upright, as every face along a walk (the full relief stood
    # 1 m out into the stair: 7 to 9 cells walked through rock at 88,13,33)
    C([cr[4], cr[5], cr[0]], CRAG_Z - 0.35, STREET - 0.3, seed=sg + 14, kit=dict(walk_face, cap=0.4, moss=0.2), lod=P["cliff_lod"]["crag"])
    C([cr[0], cr[1]], CRAG_Z - 0.35, GATE + 2.0, seed=sg + 15, kit=crag_edge, occlude=False)
    # colliders: the foot and the head of every drop a guest can reach
    CL = lp.collider_line
    CL([(BANK + 0.4, RIM - RUN * (GATE - MID) - 0.4), (BANK + 0.4, P["ledge_south_y"])], MID - 1, MID + 2.4)
    CL([(BANK + 0.5, P["ledge_south_y"] - 3.4), (BANK + 0.5, SEAWALL[0][1])], QUAY - 1, QUAY + 2.4)
    CL([(26.0, RIM - 0.3), (BANK - 0.3, RIM - 0.3)], GATE - 1, GATE + 2.4)
    CL(lp.offset([CRAGP[2], CRAGP[3], CRAGP[4]], -0.4), MID - 1, MID + 2.4)
    CL([(BX0 + 0.5, RIM - 0.3), (93.6, RIM - 0.5)], MID - 1, MID + 2.4)
    CL([(qx, SHELF_Y + 0.3), (BLOCK_X + 0.3, SHELF_Y + 0.3), (BLOCK_X + 0.3, ES_PAD[1] + 0.3), (ES_PAD[0] - 0.3, ES_PAD[1] + 0.3),
        (ES_PAD[0] - 0.3, BLOCK_Y + 0.3), (99.6, BLOCK_Y + 0.3)], QUAY - 1, QUAY + 2.4)
    CL([(BANK, P["ledge_south_y"] - 0.3), (P["ledge_edge"][0][0], P["ledge_south_y"] - 0.3)], QUAY - 1, QUAY + 2.4)
    # boulders breaking the waterline: along the ledge's face, under the skull, at the bastion's foot
    import asset_rock
    E = lp.resample(LEDGE_EDGE, 2.2)
    pts = [(x - n.x * 0.9, y - n.y * 0.9) for (x, y), n in zip(E, lp.normals_left(E))]
    sx, sy = P["swing"]
    rx, ry = P["swing_r"]
    pts = [p for p in pts if abs(p[1] - P["bridge_y"]) > 2.5 and abs((p[0] - sx) / rx) ** 4 + abs((p[1] - sy) / ry) ** 4 > 1.15]
    sk = P["skull"]
    pts += [face_pt(dx, 2.0 + abs(dx) * 0.2) for dx in (-6.6, -5.0, 5.0, 6.4)]
    pts += [(BX0 - 0.8, RIM - 3.0), (BX0 - 0.6, BY + 2.0), (BX1 + 1.0, SHELF_Y - 1.0), (BX1 + 4.0, SHELF_Y - 0.8)]
    for k, (x, y) in enumerate(pts):
        asset_rock.boulder(x, y, WATER - 0.9, size=R.uniform(0.9, 2.1), seed=P["seed"] * 100 + k, sink=0.2,
                           palette=P["rock_palette"], lod=1)
    return pts


def masonry_walls():
    """The one dressed wall left in the bowl: the west ledge's south retaining wall over the west quay."""
    lp.masonry([(BANK, P["ledge_south_y"]), (P["ledge_edge"][0][0], P["ledge_south_y"])], MID, QUAY - 0.5, arches=4.0)


def quay_edge(chain, top, gaps=()):
    """The quay's lip along `chain` (water to the right of travel): a stone wall from the bed up, a kerb, a lantern
    post every lamp_spacing m (emissive only), bollards with chain between them, a collider on the lip.
    gaps = ((x, y, r), ...) where the lip stays open (jetties, gangway, ladders)."""
    pts = lp.resample(chain, P["quay_wall_step"])
    N = [-n for n in lp.normals_left(pts)]                # towards the water
    for i in range(len(pts) - 1):
        a, b = V(pts[i]), V(pts[i + 1])
        n = (N[i] + N[i + 1]).normalized()
        lp.wseg((a.x - n.x * 0.45, a.y - n.y * 0.45), (b.x - n.x * 0.45, b.y - n.y * 0.45), 0.9, BED - 0.5, BED - 0.5,
                     top - 0.25, top - 0.25, "stone_castle")
        lp.wseg((a.x - n.x * 0.35, a.y - n.y * 0.35), (b.x - n.x * 0.35, b.y - n.y * 0.35), 0.75, top - 0.3, top - 0.3,
                     top + 0.06, top + 0.06, "marble")
    def open_at(x, y):
        return any(math.hypot(x - gx, y - gy) < gr for gx, gy, gr in gaps)
    lamps = lp.resample(chain, P["lamp_spacing"])
    LN = [-n for n in lp.normals_left(lamps)]
    for k, ((x, y), n) in enumerate(zip(lamps, LN)):
        if k == 0 or open_at(x, y) or lp.near_door(x, y, 2.6):
            continue
        lp.post_lantern(x - n.x * 0.45, y - n.y * 0.45, top + 0.06, h=2.6, glass="lagoon_lantern", low=False)
    bol = lp.resample(chain, P["bollard_spacing"])
    BN = [-n for n in lp.normals_left(bol)]
    prev = None
    for (x, y), n in zip(bol, BN):
        p = V((x - n.x * 0.55, y - n.y * 0.55, top + 0.06))
        if open_at(x, y) or lp.near_door(x, y, 2.6):
            prev = None
            continue
        nk.cyl(0.2, 0.6, p, "iron", seg=6, r2=0.16)
        nk.sphere(0.21, p + V((0, 0, 0.62)), "iron", seg=6, rings=3)
        if prev is not None:
            nk.tube(lp.sagline(prev + V((0, 0, 0.5)), p + V((0, 0, 0.5)), 0.3, 3), 0.03, "iron", sides=3)
        prev = p
    # the lip collider, broken at the gaps
    run = []
    for (x, y), n in zip(pts, N):
        if open_at(x, y):
            if len(run) > 1:
                lp.collider_line(run, top - 1.5, top + 1.8, 0.3)
            run = []
        else:
            run.append((x - n.x * 0.25, y - n.y * 0.25))
    if len(run) > 1:
        lp.collider_line(run, top - 1.5, top + 1.8, 0.3)


def quays():
    lp.flat(QUAY_POLY, QUAY, P["quay_mat"])
    sx, sy = P["ship"]
    gy = SHIP_GANGWAY_Y
    gaps = [(P["jetty_x"], QUAY_EDGE_Y(P["jetty_x"]), 1.8), (P["quay_edge"][3][0], gy, 1.8),
            ((P["locker_x"][0] + P["locker_x"][1]) / 2, QUAY_EDGE_Y((P["locker_x"][0] + P["locker_x"][1]) / 2), 3.2),
            (QUAY_EDGE[0][0], (SHELF_Y + P["cluster"]["front_y"]) / 2, (SHELF_Y - P["cluster"]["front_y"]) / 2 + 0.6)]
    quay_edge(QUAY_EDGE, QUAY, gaps)
    # the mid tier
    lp.flat(LEDGE_POLY, MID, P["ledge_mat"])
    lp.flat(NE_POLY, MID, P["ledge_mat"])
    lp.flat(NE_ROCK, MID, "rock_lagoon_dusk_moss", walk=False, lift=-0.03)   # under the bridge head's deck and the walk beside it
    # the bastion's west face (rail), its timber bridge head on piles out over the water, the shelf's edge
    lp.rope_rail([(BX0 + 0.35, RIM - 0.4, MID), (BX0 + 0.35, BY + 0.3, MID)], spacing=1.5, z0=MID - 0.6)
    bx0, bx1, by1, by0 = BDECK
    # the bridge head: a kit boardwalk on piles off the bastion's south face, open to the rope bridge on its west
    xm = (bx0 + bx1) / 2
    head = AS.boardwalk([(xm, by1 + 0.5), (xm, by0)], bx1 - bx0, MID + LIFT, piles_to=rock_z, rail="rope", lanterns=3.0,
                        ends=(False, True), openings=[(bx0, P["bridge_y"])], seed=kit_seed(40), lod=kit_lod())
    lp.kit_register(head)
    # the shelf walk's rail (on the rock side, clear of the walk), the block's west and south lips, the pad's lips
    ry = SHELF_WALK_S - 0.15
    lp.rope_rail([(bx1 + 0.2, ry, MID), (BLOCK_X + 0.25, ry, MID), (BLOCK_X + 0.25, ES_PAD[1] + 0.25, MID),
                  (ES_PAD[0] - 0.2, ES_PAD[1] + 0.25, MID)], spacing=1.6, z0=MID - 0.6, collide=False)
    lp.rope_rail([(ES_PAD[0] + 0.2, BLOCK_Y + 0.3, MID), (99.4, BLOCK_Y + 0.3, MID)], spacing=1.5, z0=MID - 0.6)
    lp.collider_seg((BLOCK_X + 0.25, SHELF_WALK_S), (BLOCK_X + 0.25, ES_PAD[1] + 0.25), MID - 0.6, MID + 1.8)
    for p in lp.resample([(bx1 + 1.0, ry - 0.45), (BLOCK_X - 1, ry - 0.45)], P["lamp_spacing"] * 2):
        if abs(p[0] - HILL_EXIT[0]) > SW:
            lp.post_lantern(p[0], p[1], MID, h=2.6, glass="lagoon_lantern", low=False)
    for x, y in ((bx0 + 0.3, by0 + 0.25), (bx1 - 0.25, by0 + 0.25)):
        lp.post_lantern(x, y, MID, h=2.6, glass="lagoon_lantern", low=False)


def QUAY_EDGE_X(y):
    """The quay edge's x on the east quay at y."""
    return min((p for p in QUAY_EDGE if p[0] > 75), key=lambda p: abs(p[1] - y))[0]


def QUAY_EDGE_Y(x):
    """The quay edge's y on the promenade at x (the southern stretch)."""
    best = min((p for p in QUAY_EDGE if p[1] < -80), key=lambda p: abs(p[0] - x))
    return best[1]


def ledge_lip():
    """The west ledge's rail along its face, open where the platform and the bridge meet it."""
    sx, sy = P["swing"]
    rx, ry = P["swing_r"]
    pts = [(x - 0.45, y) for x, y in LEDGE_EDGE if not (abs((x - sx) / rx) ** 4 + abs((y - sy) / ry) ** 4 < 1.0)
           and y < face_y(x) - 0.8]
    north = [p for p in pts if p[1] > sy]
    south = [p for p in pts if p[1] < sy]
    for run in (north[::-1], south):
        if len(run) > 1:
            lp.rope_rail([(x, y, MID) for x, y in run], spacing=1.6, z0=MID - 0.6)


# ================================================================ 2. THE SKULL, THE FALLS, THE GROTTO
SKULL = None
BOAT_ARCH = None


def skull_and_falls():
    """The headland: a rock mass on the street's rail side (x HX0..HX1, back to HBACK), its top at +16..+17.5, its
    south face the north wall of the neck from the lagoon bed. The skull is carved in that face (asset_rock's skull
    opening): chin just under z 0, crown under the headland's top, mouth floor at +0.5. The fall leaves the lower
    jaw and drops into the pool; under the chin a separate low arch at the waterline takes Stolen Tide into the
    grotto behind the fall."""
    global SKULL, BOAT_ARCH
    import asset_rock
    sk = P["skull"]
    sg = P["seed"] * 10
    z_mouth = sk["mouth_floor"] + 0.8                     # the kit cuts the mouth from 0.8 m under its 'z'
    aw, ah = sk["boat_arch"]

    def foot(x, y):
        wet = lp.inside_poly(WATER_POLY, x + FACE_N.x * 0.6, y + FACE_N.y * 0.6)
        return BED if wet or NECK0 - 0.3 < x < NECK1 + 0.3 else MID - 0.3
    face = [FACE[0], FACE[1]]
    r = lp.cliff(face, headland_top, foot, seed=sg + 2, lod=P["cliff_lod"]["skull"], full=True, occlude=True,
                 kit=dict(top_rough=0.6, cap=1.6, moss=0.45, strata_thickness=1.3),
                 openings=[{"kind": "skull", "s": FACE_S, "z": z_mouth - BED, "skull_width": sk["w"], "skull_height": sk["h"],
                            "relief": sk["relief"], "width": sk["mouth"][0], "height": sk["mouth"][1], "teeth": sk["teeth"],
                            "jaw_rocks": 0, "grotto": None, "depth": 5.0, "glow": "#40ffd0", "moss": 0.5},
                           {"kind": "cave", "s": FACE_S, "z": WATER - 0.8 - BED, "width": aw, "height": ah + 0.8,
                            "depth": sk["grotto_depth"], "rim": 0.6}])
    LEDGES.extend((l_["pos"][0], l_["pos"][1], l_["pos"][2], V(l_["normal"])) for l_ in r["ledges"])
    SKULL = [o for o in r["openings"] if o["kind"] == "skull"][0]
    BOAT_ARCH = [o for o in r["openings"] if o["kind"] == "cave"][0]
    # the headland's other faces and its top: the east end and the back over the street (the north-east corner cut
    # off on the Smuggler's lane's axis), the west end down to the ledge
    ch = P["headland"]["chamfer"]
    back = [(HX1, RIM), (HX1 + 0.2, HBACK - ch[1]), (HX1 - ch[0], HBACK), ((HX0 + HX1 - ch[0]) / 2, HBACK - 0.4), (HX0 + 0.5, HBACK),
            (HX0 - 0.6, (RIM + HBACK) / 2), (HX0, RIM), FACE[0]]
    LEDGES.extend(lp.cliff(back, headland_top, lambda x, y: MID - 0.3 if y < RIM - 0.1 else STREET - 0.3, seed=sg + 3, lod=1,
                           kit=dict(WALK_FACE, top_rough=0.6, cap=1.6, moss=0.45)))
    lp.flat(back, P["headland"]["top"][0] - 0.2, "rock_lagoon_dusk_moss", walk=False)
    # on the street side of the rock: its relief stands up to a metre out of its line; the west half (the last four
    # points, drawn with the 0.5 m walk-face relief) comes in to 0.7 m, it stood in the air at 44.7,8,38.9
    bk = back[:-1]
    lp.collider_line([p if i < len(bk) - 4 else q for i, (p, q) in enumerate(zip(lp.offset(bk, -1.2), lp.offset(bk, -0.7)))],
                     STREET - 1, STREET + 4)
    lp.collider_line([(HX0 - 0.35, RIM), (HX0 - 0.35, FACE[0][1] - 0.35), (NECK0 + 0.5, face_y(NECK0 + 0.5) - 0.4)], MID - 1, MID + 3)
    # the grotto behind the boat arch: water and a sand floor, two lanterns at the back, the mouth's glow
    fl = [(p[0], p[1]) for p in BOAT_ARCH["floor"]]
    if len(fl) > 2:
        nk.water(fl, WATER, style="lagoon", glow=1.4, light=1.4, wave=0.1, mesh=False, id="grotto")
        lp.flat(fl, WATER - 1.6, "lagoon_sand", walk=False)
    gd = sk["grotto_depth"]
    for k in (-1.4, 1.4):
        lp.lantern(face_pt(k, 1.5 - gd) + (WATER + 1.8,), 0.6, glass="lagoon_lantern")
    nk.light(face_pt(0.0, 2.5 - gd) + (WATER + 2.2,), "#ffb45a", 0.6, 7)
    ml = SKULL.get("mouth_light")                         # the kit's anchor inside the mouth: a glow card facing out of the
    if ml:                                                # face, the mouth's shape, with a tight light (docs/light: an arched
        cw, ch, cl = sk["mouth_card"]                     # opening seen from the front)
        L.glow_card(tuple(ml["pos"]), FACE_YAW, sk["mouth"][0] * cw, sk["mouth"][1] * ch, color=ml.get("color", "#ffb45a"),
                    light=cl, radius=min(6.0, ml.get("radius", 5.0)))
    # the fall: ONE WATERFALL mark (style lagoon), from the lower jaw, fall_w wide, opening out to the pool; its own
    # mist and a fog box at its foot; no water mesh of the land's
    c0 = V(face_pt(0.0, 0.0))
    lip = SKULL.get("lip") or []
    d = max((V(q[:2]) - c0).dot(FACE_N) for q in lip) + 0.2 if lip else sk["relief"] * 0.6
    hw = sk["fall_w"] / 2
    z_lip = sk["fall_lip"]
    nk.waterfall((face_pt(-hw, d) + (z_lip,), face_pt(hw, d) + (z_lip,)), z_lip - WATER, out=1.8, cave=1.6,
                 mist=2.0, spread=0.6, style="lagoon")
    # a lip stone across the lower jaw (the fall's sill)
    nk.box((sk["fall_w"] + 0.6, 1.2, 0.6), face_pt(0.0, d - 0.6) + (z_lip - 0.6,), "rock_lagoon_dusk_top", yaw=FACE_YAW)
    L.fog(face_pt(0.0, d + 4.0) + (WATER + 0.1,), size=(10.0, 4.0, 8.0), color="#c9f2ff", density=0.08)
    return SKULL


# ================================================================ 3. STAIRS, BRIDGES, PLATFORMS


def stairs():
    st = "plaza_stone"
    # Harbour Street: a broad stair from the gate level to the street level, the full street's width
    x0, x1 = STREET_STAIR
    sw = RIM - FRONT
    lp.stairs(((x0, (RIM + FRONT) / 2, GATE)), (x1, (RIM + FRONT) / 2, STREET), abs(sw) - 0.4, st, side="stone_castle")
    for y in (RIM + 0.9, FRONT - 0.6):
        lp.post_lantern(x0 - 0.4, y, GATE, glass="lagoon_lantern", low=False)
    # the Smuggler's lane: from the circuit portal down... up to the street
    lw = P["lane_x"][1] - P["lane_x"][0] - 0.6
    lp.stairs((LANE_MID, P["lane_foot_y"], GATE), (LANE_MID, LANE_TOP_Y, STREET), lw, st, side="stone_castle")
    for sx in (-1, 1):       # low rails, not cheek walls: the view from the portal runs down the lane to the basin
        x = LANE_MID + sx * (lw / 2 + 0.1)
        lp.rope_rail([(x, P["lane_foot_y"], GATE), (x, LANE_TOP_Y, STREET)], spacing=1.6)
    # the Smuggler's Stair is the hillside's zigzag (asset_shanty.cluster, built first); here its head: a kit boardwalk
    # from the cluster's back edge over the shelf walk to the street, a signed portal on the rim
    ex, ey = HILL_EXIT[0], HILL_EXIT[1]
    br = AS.boardwalk([(ex, ey - 0.4), (ex, RIM + 1.3)], SW, STREET + LIFT, piles_to=None, rail="rope", lanterns=0.0,
                      seed=kit_seed(41), lod=kit_lod(), keep_clear=[SHELF_WALK])
    lp.kit_register(br)
    for x in (HEAD[0] + 0.5, HEAD[1] - 0.5):
        nk.tube([(x, RIM - 0.2, STREET - 2.6), (x, ey + 0.3, STREET - 0.3)], 0.13, "wood_dark", sides=4)
    lp.plank_sign("Smuggler's Stair", ex, RIM + 0.5, STREET + 3.3, SOUTH, 3.2, 0.55)
    for sx in (HEAD[0] + 0.1, HEAD[1] - 0.1):
        nk.cyl(0.13, 3.8, (sx, RIM + 0.5, STREET), "wood_dark", seg=6)
        lp.lantern((sx, RIM + 0.25, STREET + 2.2), 0.8, glass="lagoon_lantern")
    nk.tube([(HEAD[0] + 0.1, RIM + 0.5, STREET + 3.75), (HEAD[1] - 0.1, RIM + 0.5, STREET + 3.75)], 0.1, "wood_dark", sides=4)
    L.pool((ex, RIM - 1.5, STREET + 2.0), r=3.0, intensity=0.5)
    # W1: from the gate's apron down the bank to the west ledge
    w1x = BANK + SW / 2
    lp.stairs((w1x, RIM - RUN * (GATE - MID), MID), (w1x, RIM, GATE), SW, st, side="stone_castle")
    lp.rope_rail([(w1x + SW / 2 + 0.1, RIM - RUN * (GATE - MID), MID), (w1x + SW / 2 + 0.1, RIM, GATE)], spacing=1.5)
    nk.deck([(w1x - SW / 2, RIM - 0.1), (w1x + SW / 2, RIM - 0.1), (w1x + SW / 2, RIM + 1.3), (w1x - SW / 2, RIM + 1.3)], GATE, st,
            thick=0.4, side="stone_castle")
    # W2: the ledge down to the west quay, along the ledge's south retaining wall
    w2y = P["ledge_south_y"] - SW / 2 - 0.1
    top_x = BANK + 2.2
    nk.deck([(BANK, P["ledge_south_y"] - SW - 0.2), (top_x, P["ledge_south_y"] - SW - 0.2), (top_x, P["ledge_south_y"] + 0.4),
             (BANK, P["ledge_south_y"] + 0.4)], MID, st, to_ground=False, thick=MID - QUAY + 0.5, side="stone_castle")
    lp.stairs((top_x + RUN * (MID - QUAY), w2y, QUAY), (top_x, w2y, MID), SW, st, side="stone_castle", cheek="stone_castle")
    lp.collider_seg((BANK, P["ledge_south_y"] - SW - 0.35), (top_x, P["ledge_south_y"] - SW - 0.35), QUAY, MID + 1.6)
    # the crag: a railed stair up its west face to a rock pillar, a short bridge across the cleft
    cx, cy0 = P["crag_stair_x"], P["crag_stair_y0"]
    cy1 = cy0 + RUN * (CRAG_Z - STREET)
    lp.stairs((cx, cy0, STREET), (cx, cy1, CRAG_Z), SW, st, side="stone_castle", cheek="stone_castle")
    px0, px1 = cx - SW / 2 - 0.3, cx + SW / 2 + 0.3
    pillar = [(px0, cy1), (px1, cy1), (px1, cy1 + 3.4), (px0, cy1 + 3.4)]
    lp.cliff(pillar + pillar[:1], CRAG_Z - 0.3, STREET - 0.3, seed=71, kit=dict(top_rough=0.0, cap=0.5, moss=0.15), occlude=False)   # under the deck, as every wall under a walk
    nk.deck(pillar, CRAG_Z, st, thick=0.5, side="rock")
    lp.rope_rail([(px0 + 0.15, cy1 + 0.2, CRAG_Z), (px0 + 0.15, cy1 + 3.3, CRAG_Z), (px1 - 0.2, cy1 + 3.3, CRAG_Z)], spacing=1.4)
    bx0, bx1 = px1, CRAG_X_AT(cy1 + 1.7) + 0.8
    by = cy1 + 1.7
    nk.deck([(bx0 - 0.1, by - SW / 2), (bx1, by - SW / 2), (bx1, by + SW / 2), (bx0 - 0.1, by + SW / 2)], CRAG_Z + LIFT, "wood", thick=0.3, side="wood_dark")
    for s_ in (-1, 1):
        lp.rope_rail([(bx0, by + s_ * (SW / 2 - 0.05), CRAG_Z), (bx1 - 0.6, by + s_ * (SW / 2 - 0.05), CRAG_Z)], spacing=1.2)
    for y in (cy0 + 0.3, cy1 - 0.3):
        z = STREET + (CRAG_Z - STREET) * (y - cy0) / (cy1 - cy0)
        lp.lantern((cx - SW / 2 - 0.15, y, z + 1.05), 0.8, glass="lagoon_lantern")


def CRAG_X_AT(y):
    """x of the crag's west face at y."""
    xs = []
    for (x1, y1), (x2, y2) in zip(CRAGP, CRAGP[1:] + CRAGP[:1]):
        if (y1 > y) != (y2 > y):
            xs.append(x1 + (x2 - x1) * (y - y1) / (y2 - y1))
    return min(xs) if xs else CRAGP[0][0]


def SUPER(cx, cy, rx, ry, a, e=4.0):
    """A point on a rounded square (superellipse of exponent e)."""
    c, s_ = math.cos(a), math.sin(a)
    return (cx + rx * math.copysign(abs(c) ** (2 / e), c), cy + ry * math.copysign(abs(s_) ** (2 / e), s_))


def SUPER_X(cx, rx, ry, dy, e=4.0):
    return cx + rx * max(0.0, 1 - abs(dy / ry) ** e) ** (1 / e)


def swing_platform():
    """The Crimson Excuse's round timber platform, half on the ledge, half out over the water on piles."""
    sx, sy = P["swing"]
    rx, ry = P["swing_r"]
    z = MID + 0.12
    n = 28
    poly = [SUPER(sx, sy, rx, ry, k / n * TAU) for k in range(n)]
    nk.deck(poly, z, "wood", thick=0.35, side="wood_dark")
    # piles where it stands over the water, braced
    edge = [p for p in poly if not lp.inside_poly(LEDGE_POLY, p[0] - 0.4, p[1])]
    for x, y in edge:
        nk.cyl(0.24, z - BED + 0.6, (x - 0.3 * math.copysign(1, x - sx), y, BED), "wood_dark", seg=7)
    for (a, b) in zip(edge, edge[1:]):
        nk.tube([(a[0], a[1], WATER - 0.6), (b[0], b[1], z - 0.5)], 0.08, "wood_dark", sides=4)
        nk.tube([(b[0], b[1], WATER - 0.6), (a[0], a[1], z - 0.5)], 0.08, "wood_dark", sides=4)
    inner = [SUPER(sx, sy, rx - 0.5, ry - 0.5, k / n * TAU) + (z,) for k in range(n + 1)]
    pts = [p for p in inner if not lp.inside_poly(LEDGE_POLY, p[0] + 0.6, p[1]) or p[0] > sx]
    # rail round the water side, open at the bridge
    by = P["bridge_y"]
    run = []
    for p in inner:
        over = p[0] > sx + 1.0
        at_bridge = abs(p[1] - by) < SW / 2 + 0.3 and p[0] > sx
        if over and not at_bridge:
            run.append(p)
        elif len(run) > 1:
            lp.rope_rail(run, spacing=1.6, z0=z - 0.6)
            run = []
        else:
            run = []
    if len(run) > 1:
        lp.rope_rail(run, spacing=1.6, z0=z - 0.6)
    nk.garland(inner[n // 4 * 3], inner[0], 0.6, 0.45, colors=("bulb", "neon_pink", "bulb"))
    nk.garland(inner[0], inner[n // 4], 0.6, 0.45, colors=("bulb", "neon_pink", "bulb"))
    return pts


def rope_bridge():
    """The kit's rope bridge across the falls' pool, from the swing ship's platform to the bastion's bridge head."""
    sx, sy = P["swing"]
    rx, ry = P["swing_r"]
    by = P["bridge_y"]
    xw = SUPER_X(sx, rx, ry, by - sy) - 0.6
    a, b = (xw, by, MID + 0.12), (BX0 + 0.3, by, MID)
    br = AS.rope_bridge(a, b, SW, sag=P["bridge_sag"], portals=True, lanterns=True, ground=rock_z, seed=kit_seed(42), lod=kit_lod())
    lp.kit_register(br)
    return (lambda t: a[2] + (b[2] - a[2]) * t - P["bridge_sag"] * 4 * t * (1 - t)), xw


# ================================================================ 4. BUILDINGS
HOUSES = {}
KIT_HOUSES = []
KIT_OF = dict(house="shanty", shanty="shanty", tavern="tavern", warehouse="warehouse", net_loft="net_loft", boat_shed="boat_shed")


def house(x, y, z, yaw, w, d, h=None, kind="shanty", far=False, key=None, **kw):
    """One house site: (x, y, z) = the middle of the FRONT wall at floor level, the front facing yaw.
    P["house_kit"] == "shanty": asset_shanty builds it (kind = shanty | tavern | warehouse | net_loft | boat_shed;
    h metres becomes storeys for a shanty; stilts_to = the level its piles stand on, None = a stone foot; far = the
    far lod; every other keyword is the kit's own parameter) and everything it returns is registered.
    "facade": the old plastered cottage on the same site. Returns the kit's dict (doors, top, anchors ...)."""
    stilts_to = kw.pop("stilts_to", None)
    if P["house_kit"] == "shanty":
        kind = KIT_OF[kind]
        o = dict(seed=kit_seed(len(KIT_HOUSES)), lod=kit_lod(far), width=w, depth=d)
        if kind == "shanty":
            if h is not None:
                o["storeys"] = max(1, min(4, 1 + int(round((h - 4.2) / 2.8))))
            o["budget"] = P["kit_budget"]
        if stilts_to is not None and z - stilts_to > 0.45:
            o["piles"] = round(z - stilts_to + 0.15, 2)
        else:
            o["piles"], o["foot"] = 0.0, 0.6
        o.update(kw)
        info = AS.build(x, y, z + LIFT, yaw, kind=kind, **o)
        lp.kit_register(info, door_pool=not o["lod"])
    else:
        f = lp.facing(yaw)
        hh = h or 6.5
        lp.facade_house(x - f.x * d / 2, y - f.y * d / 2, z, yaw, w, d, hh, roof="lagoon_roof", stilts_to=stilts_to,
                        floors=max(1, int(hh / 3.0)), bays=max(2, int(w / 1.6)))
        info = dict(doors=[dict(pos=(x, y, z), inside=(x - f.x, y - f.y, z), yaw=yaw, width=3.0, height=3.2)], top=z + hh,
                    corners=[], anchors={}, walk=[], tris=0)
    KIT_HOUSES.append(info)
    if key:
        HOUSES[key] = info
    return info


def low_under(x, y, yaw, w, d):
    """The lowest ground under a house whose front middle is (x, y): what its piles must reach."""
    f = lp.facing(yaw)
    t = V((-f.y, f.x, 0))
    return min(rock_z(x + t.x * a - f.x * b, y + t.y * a - f.y * b) for a in (-w / 2, 0.0, w / 2) for b in (0.0, d / 2, d))


def north_row():
    """Harbour Street's north side: LanternTown houses west of the Smuggler's lane, fronts on front_y, filled plot by
    plot; east of the lane the kit's tavern (roof deck with seats over the street, SEAT marks on its seat anchors)."""
    plots = [(BANK + 0.8, STREET_STAIR[0] - 0.2), (STREET_STAIR[0] + 0.2, STREET_STAIR[1] + 0.4)]
    names = list(P["north_houses"])
    for x0, x1 in plots:
        x = x0
        while names:
            w, d, _ = nk.lt_size(names[0])
            if x + w > x1:
                break
            name = names.pop(0)
            cx, cy = x + w / 2, FRONT + d / 2
            HOUSES[name] = (cx, cy, nk.lt(name, cx, cy, SOUTH, plinth="stone_gothic"))
            x += w + 0.3
    nr = P["north_row"]
    row = AS.row([(STREET_STAIR[1] + 0.8, FRONT), (P["lane_x"][0] - 0.4, FRONT)], seed=nr["seed"], ground=lambda x, y: rock_z(x, y) + LIFT, side="left",
                 storeys=nr["storeys"], depth=nr["depth"], width=nr["width"], lod=kit_lod(), budget=P["kit_budget"], stair=None)
    lp.kit_register(row)
    KIT_HOUSES.extend(row["items"])
    tv = P["tavern"]
    x0, x1 = P["lane_x"][1] + 0.5, P["crag_stair_x"] - SW / 2 - 0.6
    w = min(tv["width"], x1 - x0)
    t = house((x0 + x1) / 2, FRONT, STREET, SOUTH, w, tv["depth"], kind="tavern", key="tavern", seed=tv["seed"], storeys=tv["storeys"],
              **{k: v for k, v in tv.items() if k not in ("width", "depth", "seed", "storeys")})
    for it in list(row["items"]) + [t]:
        cs = it.get("corners") or []
        if len(cs) == 4 and it.get("top"):
            lp.pennant(sum(c[0] for c in cs) / 4, sum(c[1] for c in cs) / 4, it["top"] - 0.4, *P["pennant"])
    for k, st in enumerate(t["anchors"].get("seats", [])):
        nk.mark("SEAT", "tavern_%d" % k, tuple(st["pos"]), st["yaw"], seat_height=0.46)
        lp.KIT["seats"] += 1
    if t["doors"]:
        q = t["doors"][0]["pos"]
        lp.plank_sign("The Drowned Lantern", q[0], q[1] - 0.25, STREET + 4.0, SOUTH, 3.4, 0.5)
    # gaps between the houses are closed at the back
    lp.collider_line([(BANK, -25.0), (P["lane_x"][0], -25.0)], GATE - 1, STREET + 4)
    lp.collider_line([(P["lane_x"][1], -25.0), (CRAGP[0][0], -25.0)], GATE - 1, STREET + 4)
    for x0, x1 in ((BANK, P["lane_x"][0]), (P["lane_x"][1], CRAGP[0][0])):
        lp.wseg((x0, -25.2), (x1, -25.2), 0.6, GATE - 0.5, GATE - 0.5, STREET + 2.5, STREET + 2.5, "stone_castle")


def east_row():
    """The east quay: kit shanties (the two shops) and the warehouse with its treadwheel crane by the Mutiny's
    stern, fronts on east_front_x facing the water, from the foot of the hillside south."""
    y = min(BLOCK_Y - 0.8, P["cluster"]["front_y"] - 0.9)
    y_end = SEAWALL[-1][1] + 3.6
    rows = list(P["east_row"])
    spare = (y - y_end) - sum(r_[2] for r_ in rows) - P["east_gap"] * (len(rows) - 1)
    for kind, key, w, opts in rows:
        w = w + min(0.0, spare / len(rows))                 # a short quay narrows every plot alike
        d = min(opts.get("depth", 7.6), 99.2 - P["east_front_x"])
        o = {k: v for k, v in opts.items() if k != "depth"}
        if QUAY_EDGE_X(y - w / 2) > P["east_front_x"] - P["clear_w"] - 1.6:
            o.update(barrels=0, crates=0)                   # a narrow quay: no dressing in the 3 m route
        house(P["east_front_x"], y - w / 2, QUAY, WEST, w, d, kind=kind, key=key or kind, **o)
        y -= w + P["east_gap"]


def ledge_houses():
    """Stilted shanties on the west ledge, backed on the cliff under the street between the gate deck and the
    headland, roofs up past the rail; the last is The Siren's Kiss."""
    n = P["ledge_houses"]
    x0, x1 = GATE_DECK[1] + 0.6, HX0 - 0.4
    d = 4.6
    out = []
    for k in range(n):
        w = (x1 - x0) / n - 0.5
        cx = x0 + (k + 0.5) * (x1 - x0) / n
        house(cx, RIM - d - 0.15, MID, SOUTH, w, d, kind="shanty", storeys=3, roof="gable" if (n - k) % 2 else "side",
              stair=None, balcony="front", awning=None, sign=None if k < n - 1 else "mug", barrels=1, crates=0)
        out.append((cx, w, RIM - d - 0.15))
    return out


def gate_deck():
    """The lookout on the hub gate's sightline: a kit boardwalk at gate level out over the west ledge on piles, so the
    first steps through the gate show the swing ship, the water and the galleon (and the skull in three-quarter)."""
    x0, x1, y1 = GATE_DECK
    xm = (x0 + x1) / 2
    dk = AS.boardwalk([(xm, RIM + 1.2), (xm, y1)], x1 - x0, GATE + LIFT, piles_to=rock_z, rail="rope", lanterns=3.0, ends=(False, True),
                      seed=kit_seed(47), lod=kit_lod())
    lp.kit_register(dk)
    # the ledge under it has under 3 m of headroom: not a walk
    nk.collider_box(xm, (RIM + y1) / 2, x1 - x0 + 0.5, RIM - y1 + 0.3, 0.0, z0=MID - 1, z1=MID + 2.4)
    lp.rope_rail([(BANK + SW + 0.1, RIM + 0.7, GATE), (x0 - 0.15, RIM + 0.7, GATE)], spacing=1.0)


def block_houses():
    """The north-east block: stilted shanties backed on the park's east wall, fronts to the walk from the shelf to
    the east stair; the kit's watchtower on the shelf's rock between the hillside and the block (off every walk)."""
    n = P["block_houses"]
    y0, y1 = RIM - 0.6, BLOCK_Y + 0.5
    d = 4.6
    for k in range(n):
        w = (y0 - y1) / n - 0.3
        cy = y0 - (k + 0.5) * (y0 - y1) / n
        house(99.2 - d, cy, MID, WEST, w, d, kind="shanty", storeys=3 - k % 2, stair=None, awning=None, barrels=0, crates=0)
    wx, wh, spl = P["watchtower"]
    half = 1.6 + wh * spl                                        # the kit's base: half its 3.2 m top + height x splay
    assert SHELF_WALK_S - SHELF_Y >= 2 * half, "the watchtower's legs do not fit on the shelf's rock"
    wt = AS.watchtower(wx, (SHELF_Y + SHELF_WALK_S) / 2 - 0.1, MID, SOUTH, height=wh, splay=spl, seed=kit_seed(43), lod=kit_lod())
    lp.kit_register(wt)
    print("LAGOON watchtower box", [round(v, 1) for v in wt["collider"][:4]], "rock y", SHELF_Y, SHELF_WALK_S)
    HOUSES["watchtower"] = wt


def westquay_houses():
    """The west quay: against the bank the kit's boat shed and a tall shanty, fronts to the water; across the quay a
    kit row on piles over the lagoon, backs to the water, doors on the quay's lip."""
    y = P["ledge_south_y"] - SW - 2.2
    d = P["westquay_depth"]
    for kind, w, opts in P["westquay_row"]:
        house(BANK + 0.5 + d, y - w / 2, QUAY, EAST, w, d, kind=kind, **opts)
        y -= w + 1.2
    wr = P["water_row"]
    row = AS.row([wr["a"], wr["b"]], seed=wr["seed"], ground=lambda x, y: rock_z(x, y) + LIFT, water_z=WATER, side="right", mix=wr["mix"], storeys=wr["storeys"],
                 depth=wr["depth"], width=wr["width"], lod=kit_lod(), budget=P["kit_budget"], barrels=0, crates=0, awning=None,
                 stair=None)
    lp.kit_register(row)
    HOUSES["water_row"] = row
    KIT_HOUSES.extend(row["items"])


def ne_hillside():
    """Registers the north-east hillside (asset_shanty.cluster, built first: see the derived outline): colliders,
    walks, bulbs, lanterns, doors; boats on lines along its quay boardwalk; palms and boulders on the rock between
    its flights."""
    import asset_rock
    lp.kit_register(HILL)
    KIT_HOUSES.extend(i for i in HILL["items"] if i.get("kind") == "shanty")
    fy = P["cluster"]["front_y"]
    x0 = P["cluster"]["x"] - P["cluster"]["width"] / 2
    for bx, by, yaw in ((x0 + 5.0, fy - 2.0, 1.5), (x0 + 12.0, fy - 1.8, 1.7)):
        lp.rowboat(bx, by, yaw, WATER + BOAT_LIFT)
        nk.tube([(bx, by + 1.0, WATER + 0.8), (bx + 0.4, fy + 0.1, DECK_Z + 0.4)], 0.03, "lagoon_rope", sides=3)
    n = P["garden_palms"]
    gy = SHELF_WALK_S - 0.75
    for k in range(n):
        x = BX1 + (BLOCK_X - BX1) * (k + 0.8) / (n + 0.6)
        if abs(x - HILL_EXIT[0]) < SW / 2 + 0.8:
            x += SW
        lp.palm(x, gy, MID - 0.2, R.uniform(5.5, 7.0), (R.uniform(-0.5, 0.5), -0.7))
        asset_rock.boulder(x + 1.3, gy - 0.4, MID - 0.3, size=R.uniform(0.9, 1.5), seed=P["seed"] * 500 + k, sink=0.3,
                           palette=P["rock_palette"], lod=1)


def east_stair():
    """The hillside's second stair, on the east: a kit trestle stair from the quay boardwalk's east end along the
    block's south face, a landing against the park wall, back west up to a rock pad on the block's corner."""
    es = P["east_stair"]
    x0 = P["cluster"]["x"] + P["cluster"]["width"] / 2 - 0.3
    xl = 99.6 - SW / 2 - 0.2
    xh = ES_PAD[0] - 0.3
    r1, r2 = xl - SW / 2 - x0, xl - SW / 2 - xh           # the sloped runs (the kit shortens a flight at a turning landing)
    assert (MID - DECK_Z) / (r1 + r2) <= es["slope_max"], "the east stair is too steep: lengthen the block or lower the mid tier"
    assert abs(ES_Y1 - (P["cluster"]["front_y"] + SW / 2)) < 0.8, "the east stair does not meet the quay boardwalk"
    zm = DECK_Z + (MID - DECK_Z) * r1 / (r1 + r2)
    st = AS.trestle_stair((x0, ES_Y1, DECK_Z), (xh, ES_Y2, MID), SW, via=[(xl, ES_Y1, zm), (xl, ES_Y2, zm)], ground=rock_z,
                          rail="rope", lanterns=True, seed=kit_seed(46), lod=kit_lod())
    lp.kit_register(st)
    # nobody walks under the low end of the first flight
    xu = min(xl - SW / 2, x0 + 3.6 * r1 / max(0.1, zm - DECK_Z))
    for dy in (-1, 1):
        lp.collider_seg((x0 + 0.4, ES_Y1 + dy * (SW / 2 + 0.3)), (xu, ES_Y1 + dy * (SW / 2 + 0.3)), QUAY - 1, QUAY + 2.2, 0.2)
    lp.collider_seg((xu, ES_Y1 - SW / 2 - 0.3), (xu, ES_Y1 + SW / 2 + 0.3), QUAY - 1, QUAY + 2.2, 0.2)
    return (x0, xl, xh)


def aprons():
    """The hub builds the lagoon gate at (26, -40) and the Circuit the Smuggler's Stair gate at (64, -22)
    (asset_gate.portal_gate, the lagoon's style on this side). Here: only the clear, flat 4 m aprons inside them,
    paved, with a lantern either side of each so the first view opens on the basin and the skull."""
    nk.pave([(26.0, -43.8), (30.0, -43.8), (30.0, -36.2), (26.0, -36.2)], "plaza_stone", lift=0.03)
    nk.pave([(LANE_MID - 3.0, -26.0), (LANE_MID + 3.0, -26.0), (LANE_MID + 3.0, -22.0), (LANE_MID - 3.0, -22.0)], "plaza_stone", lift=0.03)
    for y in (-44.2, -35.8):
        lp.post_lantern(30.6, y, GATE, glass="lagoon_lantern", low=False)


def sea_wall():
    """The curved sea wall behind the promenade: one welded, battered strip of stone (8 degrees outside), a
    crenellated parapet, towers with crimson skull banners inside and out, lanterns and anchors on the inner face;
    outside, a rock foot of outcrops from -8 to -3 with bougainvillea, two drains spilling over it at the mid-spans."""
    import asset_rock
    top = QUAY + P["seawall_h"]
    W = lp.resample(SEAWALL, 1.0)
    NL = lp.normals_left(W)                    # towards the promenade (the wall runs west to east)
    zb = QUAY - 5.0
    bat = math.tan(math.radians(8.0))
    th = 1.6
    rows = []
    for (x, y), n in zip(W, NL):
        p = V((x, y))
        o = -n
        rows.append((V((p.x, p.y, QUAY - 0.3)), V((p.x, p.y, top)), V((p.x + o.x * th, p.y + o.y * th, top)),
                     V((p.x + o.x * (th + (top - zb) * bat), p.y + o.y * (th + (top - zb) * bat), zb))))
    verts = [v for r in rows for v in r]
    faces, outer = [], []
    for i in range(len(rows) - 1):
        a, b = 4 * i, 4 * (i + 1)
        faces += [[a, b, b + 1, a + 1], [a + 1, b + 1, b + 2, a + 2]]
        outer.append([a + 3, b + 3, b + 2, a + 2])
    faces = [f[::-1] for f in faces]           # inner face to the promenade, top up
    nk.add(verts, faces, "stone_castle")
    ov = [v for r in rows for v in r[2:]]      # the outer face: one smooth-shaded strip of its own (no pleats)
    nk.add(ov, [[2 * i + 1, 2 * i + 3, 2 * i + 2, 2 * i] for i in range(len(rows) - 1)], "stone_castle", None, True)
    for i in range(0, len(W) - 1, 2):          # merlons on the parapet's outer half
        a, n = V(W[i]), -NL[i]
        m = a + n * (th * 0.7)
        nk.box((1.0, 0.9, 0.8), (m.x, m.y, top), "stone_castle", yaw=yaw_of(n.x, n.y))
    lp.collider_line([(p[0] + n.x * 0.15, p[1] + n.y * 0.15) for p, n in zip(W, NL)], QUAY - 1, top + 1)
    for k in range(0, len(W) - 1, 6):
        nk.occluder(W[k], W[min(len(W) - 1, k + 6)], QUAY, top - 0.5)
    # towers (their drums stand on the outside rock foot), banners both ways
    nt = P["towers"]
    picks = [int(len(W) * (k + 1) / (nt + 1)) for k in range(nt)] + [2, len(W) - 3]
    for j in picks:
        (x, y), n = W[j], NL[j]
        lp.round_tower(x - n.x * 0.6, y - n.y * 0.6, zb, top - zb + 2.2, 2.3, face=yaw_of(n.x, n.y))
    # lanterns on the inner face, anchors
    LW = lp.resample(SEAWALL, P["wall_lamp_spacing"])
    for k, ((x, y), n) in enumerate(zip(LW, lp.normals_left(LW))):
        if k == 0:
            continue
        lp.lantern((x + n.x * 0.25, y + n.y * 0.25, QUAY + 3.4), 1.0, glass="lagoon_lantern")
        if k % 3 == 1:
            nk.torus(0.55, 0.08, (x + n.x * 0.12, y + n.y * 0.12, QUAY + 5.6), "iron", seg=8, sides=3,
                     yaw=yaw_of(n.x, n.y), rot=(PI / 2, 0, 0), arc=PI)
            nk.cyl(0.08, 1.6, (x + n.x * 0.12, y + n.y * 0.12, QUAY + 5.1), "iron", seg=5)
    # outside: 20 outcrops 3..5 m across from z -8 to -3, petals on some; a low fog band
    nr = P["rock_foot"]
    foot_pts = []
    drains = [int(len(W) * frac) for frac in (3 / 8, 5 / 8)]
    for k in range(nr):
        i = int((k + 0.5) / nr * (len(W) - 1))
        if any(abs(i - j) < P["drain"]["width"] + 3.0 for j in drains):      # nothing stands in a drain's fall
            continue
        (x, y), n = W[i], -NL[i]
        d = th + (top - zb) * bat + R.uniform(0.4, 2.2)
        o = V((x, y)) + n * d
        sz = R.uniform(*P["rock_foot_size"])
        asset_rock.boulder(o.x, o.y, QUAY - 3.0 - sz * 0.6, size=sz, seed=P["seed"] * 300 + k, sink=P["rock_foot_sink"],
                           palette=P["rock_palette"], lod=1)
        foot_pts.append((o.x, o.y))
        if k % 3 == 0:
            lp.flowers((o.x, o.y, QUAY - 3.0 + 0.2), (1.0, 1.0, 0.4), 20, "lagoon_bougain")
    L.fog_along([(x, y, QUAY - 6.5) for x, y in foot_pts[::4]], width=12.0, height=3.5, color="#b9a6ff", density=0.06)
    # the drains at the mid-spans (3/8 and 5/8), spilling over the outer face onto the rocks
    dr = P["drain"]
    for j in drains:
        (x, y), n = W[j], -NL[j]
        zl = QUAY - 0.4
        face = th + (top - zl) * bat                          # the battered outer face at the lip's height
        o = V((x, y)) + n * (face + dr["lip"] / 2 - 0.15)
        yw = yaw_of(n.x, n.y)
        nk.box((dr["width"] + 0.5, dr["lip"] + 0.3, 0.45), (o.x, o.y, zl - 0.45), "stone_gothic", yaw=yw)     # the spout stone
        for sd in (-1, 1):
            q = o + V((-n.y, n.x)) * (sd * (dr["width"] / 2 + 0.15))
            nk.box((0.3, dr["lip"] + 0.3, 0.75), (q.x, q.y, zl - 0.45), "stone_gothic", yaw=yw)
        lipc = V((x, y)) + n * (face + dr["lip"])
        # a sill inside the masonry behind the lip (nobody reaches it): the runtime compares the ground either side of a
        # lip, and the basin's hidden floor under the wall would make it pour inwards
        bk, sd = V((x, y)) + n * (face - 1.0), V((-n.y, n.x)) * (dr["width"] / 2 + 0.6)
        nk.walk([(q.x, q.y, zl) for q in (bk - sd - n * 1.2, bk + sd - n * 1.2, bk + sd + n * 0.9, bk - sd + n * 0.9)])
        nk.waterfall((lipc.x, lipc.y, zl), dr["drop"], width=dr["width"], yaw=yw, out=1.6, amount=dr["amount"], mist=1.0,
                     id="drain%d" % j)


def rim_walls():
    """The park's outer wall on the east: behind the east quay houses, the block and the crag."""
    nk.wall([(99.7, SEAWALL[-1][1]), (99.7, BLOCK_Y)], 8.6, "stone_castle", 0.6, cap="marble", z=QUAY, step=6.0)
    nk.wall([(99.7, BLOCK_Y), (99.7, RIM)], 4.0, "stone_castle", 0.6, cap="marble", z=MID, step=5.0)
    nk.wall([(99.7, -25.6), (99.7, -22.2)], 4.0, "stone_castle", 0.6, cap="marble", z=STREET, step=3.0)


# ================================================================ 5. SET PIECES
def the_mutiny():
    """The Mutiny: asset_ship's galleon moored along the east quay, bow north, her starboard entry port to the
    quay with a gangway across."""
    import asset_ship
    sx, sy = P["ship"]
    info = asset_ship.ship(sx, sy, WATER, yaw=PI, length=P["ship_len"], bowsprit=P["ship_bowsprit"], gangway=("starboard",),
                           seed=P["seed"])
    asset_ship.register(info)
    g = info["gangways"]["starboard"]
    sill = V(g["sill"])
    out = V((g["out"][0], g["out"][1], 0)).normalized()
    # the gangway angles north along the hull so it lands just inside the quay lip and the quay stays clear
    qx = P["quay_edge"][4][0] + 0.7
    t = (qx - sill.x) / out.x if abs(out.x) > 1e-3 else 2.0
    foot = sill + out * t + V((0.0, 3.2, 0.0))
    foot.z = QUAY
    nk.ramp((foot.x, foot.y, QUAY), (sill.x, sill.y, sill.z), g["width"], "wood", thick=0.2, to_ground=False, side="wood_dark")
    side = V((-out.y, out.x, 0)) * (g["width"] / 2 + 0.05)
    for sg in (-1, 1):
        lp.rope_rail([(foot.x + side.x * sg, foot.y + side.y * sg, QUAY), (sill.x + side.x * sg, sill.y + side.y * sg, sill.z)],
                     spacing=1.2, z0=QUAY - 0.5)
    for k, lpos in enumerate(info.get("stern_lanterns", [])[:1] + info.get("lanterns", [])[:1]):
        nk.light(tuple(lpos), "#ffb45a", 1.4, 16)
    for y in (sy - P["ship_len"] * 0.38, sy + P["ship_len"] * 0.45):
        lp.rope((sx + 3.4, y, WATER + 3.0), (P["quay_edge"][4][0] - 0.1, y + (2.0 if y > sy else -2.0), QUAY + 0.55), 0.8, 0.05, "lagoon_rope")
    global SHIP_GANGWAY_Y
    SHIP_GANGWAY_Y = foot.y
    return info


def the_wreck():
    import asset_ship
    x, y, yaw = P["wreck"]
    asset_ship.wreck(x, y, WATER, yaw=yaw, length=P["wreck_len"], sunk=P["wreck_sunk"], bed=1.6, seed=P["seed"])
    # lit boats adrift on the open water, rowboats on lines along the west quay
    for k, (bx, by, yaw_) in enumerate(P["lantern_boats"]):
        asset_ship.lantern_boat(bx, by, WATER + BOAT_LIFT, yaw=yaw_, seed=P["seed"] + k)


def lighthouse():
    """The kit's striped harbour light on the crag; its beam anchor carries the BEAM mark."""
    x, y, h, yaw = P["lighthouse"]
    lh = AS.lighthouse(x, y, CRAG_Z + LIFT, yaw, height=h, seed=kit_seed(44), lod=kit_lod())
    lp.kit_register(lh, colliders=False)
    cx, cy, r = lh["anchors"].get("circle", (x, y, 3.0))
    nk.collider_circle(cx, cy, r + 0.1, z0=CRAG_Z - 1, z1=CRAG_Z + 4)
    b = lh["anchors"]["beam"][0]
    nk.light(tuple(b["pos"]), "#ffd27a", 1.8, 30)
    lp.beam_mark(tuple(b["pos"]), yaw_of(-1.0, -0.6), pitch=-0.1, length=70.0)
    HOUSES["lighthouse"] = lh


def swing_ship(cap):
    """The Crimson Excuse, transplanted from the old lagoon onto its platform, swinging north-south."""
    old_c = (140.0, (-62.0 - 48.5) / 2)
    rot = PI / 2
    piv0 = V((140.0 - old_c[0], -55.0 - old_c[1]))
    piv = V((-piv0.y, piv0.x)) + V(old_c)
    sx, sy = P["swing"]
    to = (sx - piv.x, sy - piv.y, MID + 0.12)
    n0 = len(nk._manifest)
    cap.take((128.8, 151.2, -62.0, -48.5), to, yaw=rot, skip_kinds=("PROP", "EMITTER", "BUILDING"))
    for m in nk._manifest[n0:]:
        if m["kind"] == "DYN" and m["id"] == "swing_ship":
            m["props"]["axis"] = "x"
        if m["kind"] == "SIGN":
            m["props"]["sub"] = ""
    nk.light((sx + 5, sy, MID + 5), "#ff6fa8", 1.2, 14)


def boat_ride():
    path = lp.catmull(BOAT_PTS, closed=True, n=3)
    p0 = path[0]
    piv = (p0[0], p0[1], WATER + 0.06)
    nk.group("boat", piv)
    lp.rowboat(piv[0], piv[1], 0.0, WATER, parasol=True, group="boat")
    nk.path("boat", [(x, y, WATER + 0.06) for x, y in path], closed=True)
    return path


def jetty():
    """Stolen Tide's jetty off the promenade and its painted arch."""
    z = DECK_Z
    jx, jl = P["jetty_x"], P["jetty_len"]
    y0 = QUAY_EDGE_Y(jx) + 0.4
    jt = AS.pier((jx, y0 - 1.2), (jx, y0 + jl), SW, z, bed=rock_z, rail="rope", lanterns=0.0, head=None, ladder=True, barrels=0,
                 crates=0, seed=kit_seed(45), lod=kit_lod())
    lp.kit_register(jt)
    for sx in (-1, 1):
        nk.cyl(0.16, 4.0, (jx + sx * 1.7, y0 - 1.0, QUAY), "velvet_red", seg=8)
        nk.sphere(0.22, (jx + sx * 1.7, y0 - 1.0, QUAY + 4.1), "gold", seg=8, rings=5)
        nk.collider_circle(jx + sx * 1.7, y0 - 1.0, 0.22, z0=QUAY - 1, z1=QUAY + 2)
    nk.garland((jx - 1.9, y0 - 1.0, QUAY + 3.9), (jx + 1.9, y0 - 1.0, QUAY + 3.9), 0.25, 0.35, r=0.06)
    lp.plank_sign("Stolen Tide", jx, y0 - 1.05, QUAY + 3.25, SOUTH, 2.8, 0.5)
    lp.rowboat(jx + 2.8, y0 + jl * 0.6, 0.3, WATER + BOAT_LIFT, parasol=True)
    nk.light((jx, y0 + 1.5, QUAY + 2.6), "#ffc477", 0.9, 10)
    nk.mark("RIDE", "boat", (jx, y0 + 1.8, z), NORTH, name="Stolen Tide")



def corsens_locker():
    """Nima's corner: a balcony on piles off the promenade's east end over the water, under a rose pergola,
    the Mutiny's stern lanterns beside it and the falls straight ahead."""
    z = QUAY + 0.05
    x0, x1 = P["locker_x"]
    ye = min(QUAY_EDGE_Y(x0), QUAY_EDGE_Y(x1)) + 0.6
    y1 = ye + P["locker_len"]
    poly = [(x0, ye - 0.8), (x1, ye - 0.8), (x1, y1), (x0, y1)]
    lp.plank_deck(poly, z, spacing=2.0)
    lp.rope_rail([(x0 + 0.1, ye, z), (x0 + 0.1, y1 - 0.1, z), (x1 - 0.1, y1 - 0.1, z), (x1 - 0.1, ye, z)], spacing=1.2, z0=z - 0.6)
    for x, y in ((x0 + 0.4, y1 - 0.4), (x1 - 0.4, y1 - 0.4), (x0 + 0.4, ye + 0.2), (x1 - 0.4, ye + 0.2)):
        nk.cyl(0.1, 2.9, (x, y, z), "wood_dark", seg=6)
    for y in (y1 - 0.4, ye + 0.2):
        nk.tube([(x0 + 0.2, y, z + 2.9), (x1 - 0.2, y, z + 2.9)], 0.08, "wood_dark", sides=4)
    for k in range(9):
        x = x0 + 0.4 + k * (x1 - x0 - 0.8) / 8
        nk.tube([(x, ye + 0.2, z + 2.95), (x, y1 - 0.4, z + 2.95)], 0.04, "wood_dark", sides=3)
    for k in range(40):
        lp.glint((R.uniform(x0 + 0.3, x1 - 0.3), R.uniform(ye + 0.2, y1 - 0.4), z + 2.95 + R.uniform(0, 0.25)), R.uniform(0.1, 0.18),
                 R.choice(("lagoon_bougain", "velvet_red", "leaf", "leaf")))
    lp.vine((x0 + 0.4, y1 - 0.4, z + 2.9), 1.8)
    lp.vine((x1 - 0.4, y1 - 0.4, z + 2.9), 1.8)
    xm = (x0 + x1) / 2
    nk.garland((x0 + 0.4, y1 - 0.4, z + 2.7), (x1 - 0.4, y1 - 0.4, z + 2.7), 0.35, 0.4, r=0.06, colors=("bulb", "neon_pink"))
    nk.put("bench", xm, y1 - 1.2, NORTH, ref=z)
    nk.box((1.1, 0.6, 0.6), (x1 - 1.0, ye + 0.8, z), "wood_dark", bevel=0.05)
    nk.box((1.14, 0.64, 0.1), (x1 - 1.0, ye + 0.8, z + 0.6), "gold", bevel=0.02)
    lp.lantern((x1 - 1.4, ye + 0.8, z + 0.72), 0.6, glass="lagoon_lantern")
    nk.light((xm, y1 - 1.5, z + 2.2), "#ff9ad0", 0.9, 8)
    nk.date_spot("corsens_locker", (xm, y1 - 2.0, z), NORTH, mascot="pirate", name="Corsen's Locker", style="balcony")
    lp.plank_sign("Corsen's Locker", xm, ye + 0.15, z + 2.55, SOUTH, 2.6, 0.42)


def cannons():
    """Broadside of Roses on the promenade, and a cannon on its carriage at each corner."""
    W = lp.resample(SEAWALL, 1.0)
    mid = min(W, key=lambda p: abs(p[0] - 66.0))
    ye = QUAY_EDGE_Y(mid[0])
    cy = ye - 1.7
    muzzle = lp.cannon(mid[0], cy, QUAY, NORTH, 1.0)
    for sx in (-1, 1):
        nk.cyl(0.14, 5.0, (mid[0] + sx * 2.4, cy, QUAY), "wood_dark", seg=8)
        lp.glint((mid[0] + sx * 2.4, cy, QUAY + 5.25), 0.24, "gold")
        nk.collider_circle(mid[0] + sx * 2.4, cy, 0.25, z0=QUAY - 1, z1=QUAY + 2)
    nk.garland((mid[0] - 2.4, cy, QUAY + 5.0), (mid[0] + 2.4, cy, QUAY + 5.0), 0.25, 0.4, r=0.06, colors=("bulb", "neon_pink"))
    lp.sign_board("Broadside of Roses", mid[0], cy + 0.15, QUAY + 4.3, SOUTH, 3.9, 0.7)
    targets = []
    for x, y in P["buoys"]:
        lp.buoy(x, y, WATER, WATER + 1.2)
        targets.append((x, y))
    gz = (mid[0], cy - 2.0)
    nk.mark("GAME", "cannon", (gz[0], gz[1], QUAY), NORTH, name="Broadside of Roses", muzzle=nk._t3(muzzle),
            targets=[nk._t3((x, y, WATER + 1.2)) for x, y in targets], targetRadius=0.45)
    for frac in (0.12, 0.9):
        (x, y) = W[int(len(W) * frac)]
        ye = QUAY_EDGE_Y(x) if 46 < x < 85 else y + 3
        c = (x + (55 - x) * 0.04, y + 2.2)
        lp.cannon(c[0], c[1], QUAY, NORTH + (0.5 if x < 60 else -0.4), 0.95)
        for k in range(3):
            nk.sphere(0.2, (c[0] + 1.4 + (k % 2) * 0.42, c[1] - 0.8 - (k // 2) * 0.4, QUAY + 0.2), "iron", seg=8, rings=5)


# ================================================================ 6. DRESSING
def street_dressing():
    put = nk.put
    # the cliff rail along the street, round the skull's crown, open at the stair heads
    sk = P["skull"]
    ry = RIM + 1.0
    bw, be = P["belvederes"]
    runs = [[(GATE_DECK[1] + 0.2, ry), (bw - 1.2, ry), (bw - 1.2, RIM - 1.6), (HX0 + 0.2, RIM - 1.6)],
            [(HX1 - 0.2, RIM - 1.6), (be + 1.4, RIM - 1.6), (be + 1.4, ry), (HEAD[0] - 0.2, ry)],
            [(HEAD[1] + 0.2, ry), (CRAG_X_AT(ry) - 0.4, ry)]]
    for pts in runs:
        P3 = [(x, y, nk.ground(x, y) if y > RIM else STREET) for x, y in lp.resample(pts, 1.6)]
        lp.rope_rail(P3, spacing=1.6, z0=GATE - 1.0)
    # the two belvederes at the headland's ends: decks on brackets out over the drop, looking along the wall
    for x0, x1 in ((bw - 1.2, HX0 + 0.3), (HX1 - 0.3, be + 1.4)):
        nk.deck([(x0, RIM - 1.7), (x1, RIM - 1.7), (x1, RIM + 0.6), (x0, RIM + 0.6)], STREET, "wood", thick=0.3, side="wood_dark")
        for x in (x0 + 0.4, x1 - 0.4):
            nk.tube([(x, RIM - 0.2, STREET - 2.4), (x, RIM - 1.5, STREET - 0.3)], 0.12, "wood_dark", sides=4)
        nk.put("bench", (x0 + x1) / 2, RIM + 0.4, SOUTH, ref=STREET)      # 2 m back from the rail: the look-down stays open
    lamp_runs = [[(GATE_DECK[1] + 0.2, ry), (bw - 1.2, ry)], [(be + 1.4, ry), (HEAD[0] - 0.2, ry)], runs[2]]
    for x, y in [p for r_ in lamp_runs for p in lp.resample(r_, P["rail_lamp_spacing"])[1:-1]]:
        lp.post_lantern(x, y + 0.4, nk.ground(x, y + 0.4), glass="lagoon_lantern")
    # stalls and benches along the rail every 8 m
    for k, (x, y) in enumerate([p for r_ in lamp_runs for p in lp.resample(r_, 8.0)[1:-1]]):
        x += 4.0
        if HX0 - 1 < x < HX1 + 1 or abs(x - HILL_EXIT[0]) < 3.5 or abs(x - STREET_STAIR[0]) < 2 or x > CRAG_X_AT(y) - 2:
            continue
        if k % 3 == 1:
            put("food_cart", x, y + 1.6, SOUTH)
        else:
            put("bench", x, y + 1.0, SOUTH)
    for x in (STREET_STAIR[1] + 3.0, P["lane_x"][0] - 2.0, P["lane_x"][1] + 4.0):
        lp.post_lantern(x, FRONT - 0.7, nk.ground(x, FRONT - 0.7), low=False, glass="lagoon_lantern")
    for x in (STREET_STAIR[1] + 1.5, HEAD[0] - 3.0):
        put("bench", x, RIM + 2.0, SOUTH)
    for x, y in ((P["lane_x"][0] - 1.0, FRONT - 0.9), (P["lane_x"][1] + 1.0, FRONT - 0.9), (CRAG_X_AT(-40) - 1.6, -40.6)):
        put(R.choice(("barrel", "barrel", "crate")), x, y, R.uniform(0, TAU))
    # overhead strings from the house eaves to the rail
    for x in range(int(STREET_STAIR[1]) + 1, int(CRAGP[0][0]) - 2, 5):
        if abs(x - LANE_MID) < 4:
            continue
        far = (x + 2.5, HBACK + 0.3, STREET + 5.4) if HX0 - 1 < x + 2.5 < HX1 + 1 else (x + 2.5, ry - 0.3, STREET + 4.6)
        nk.garland((x, FRONT - 0.1, STREET + 7.4), far, 0.9, 0.5, colors=("bulb", "bulb", "neon_pink", "bulb", "neon_gold"))
    for x in (STREET_STAIR[0] - 3, 52, 72, 84):
        nk.light((x, (HBACK + FRONT) / 2, S(x) + 5.0), "#ffc477", 0.6, 12)
    # against the headland's back: net sheds with a drying net between them (the street keeps its clear width)
    nl = P["lean_tos"]
    lw, ld, lh = P["lean_to_size"]
    xa, xb = HX0 + 2.2, HX1 - P["headland"]["chamfer"][0] - 0.4
    lo = P["lean_to_off"]
    assert (HBACK - ld - lo) - FRONT <= -P["clear_w"], "the lean-tos leave under the clear width on Harbour Street"
    prev = None
    for k in range(nl):
        x = xa + (xb - xa) * (k + 0.5) / nl
        lp.lean_to(x, HBACK - lo, STREET, NORTH, lw, ld, lh, seed=k)
        if prev is not None and x - prev > lw + 1.2:
            lp.net_drape((prev + lw / 2 + 0.3, HBACK - lo - 0.3, STREET + lh - 0.3), (x - lw / 2 - 0.3, HBACK - lo - 0.3, STREET + lh - 0.3), drop=1.7, cols=8, rows=3)
        prev = x
    # the Smuggler's lane: lanterns, a net, crates
    for y in (P["lane_foot_y"] + 1.0, LANE_TOP_Y + 1.0):
        lp.post_lantern(P["lane_x"][0] + 0.3, y, street_z(LANE_MID, y), low=False, glass="lagoon_lantern")
        lp.post_lantern(P["lane_x"][1] - 0.3, y, street_z(LANE_MID, y), low=False, glass="lagoon_lantern")
    # the gate apron and the bank
    lp.palm(BANK - 1.6, RIM - 1.0, bank_z(BANK - 1.6, RIM - 1.0), 6.0, (0.6, -0.4))
    for y in (-58.0, -72.0, -86.0):
        lp.palm(BANK - 1.8, y, bank_z(BANK - 1.8, y), R.uniform(6.0, 7.2), (1.0, R.uniform(-0.4, 0.4)))
    nk.scatter([("bush_flower", 2), "fern", ("grass_tuft", 2), "bush_round"], 16, (26.5, BANK - 0.6, -98, RIM - 1.5), seed=31,
               keep=lambda x, y: nk.terrain_height(x, y) is not None, gap=1.6)
    # the crag top: a bench and a spyglass over the whole lagoon, the lookout's rail
    cx, cy = P["lighthouse"][0], P["lighthouse"][1]
    top = [(x, y) for x, y in CRAGP]
    rail = lp.offset([top[1], top[2], top[3], top[4], top[5], top[0]], -0.5)
    cy1 = P["crag_stair_y0"] + RUN * (CRAG_Z - STREET)
    rr = [(x, y, CRAG_Z) for x, y in lp.resample(rail, 1.0) if not abs(y - (cy1 + 1.7)) < SW / 2 + 0.2 or x > CRAG_X_AT(y) + 1.5]
    seg = []
    for p in rr:
        if seg and math.dist(seg[-1][:2], p[:2]) > 1.6:
            if len(seg) > 1:
                lp.rope_rail(seg, spacing=1.4, z0=CRAG_Z - 0.6)
            seg = []
        seg.append(p)
    if len(seg) > 1:
        lp.rope_rail(seg, spacing=1.4, z0=CRAG_Z - 0.6)
    put("bench", 95.0, RIM + 1.6, SOUTH + 0.5, ref=CRAG_Z)
    tx_, ty_ = CRAGP[2][0] - 1.1, RIM + 1.1                    # a small spyglass at the rail's east end, out of the photo
    nk.cyl(0.04, 0.85, (tx_, ty_, CRAG_Z), "gold", seg=5)
    nk.cyl(0.06, 0.5, (tx_, ty_, CRAG_Z + 0.85), "gold", seg=6, rot=(PI / 2 - 0.2, 0, 0.6))
    put("bush_flower", 97.6, RIM + 3.4, 0, 1.1, ref=CRAG_Z)
    lp.palm(98.4, -27.6, CRAG_Z, 5.5, (-0.6, -0.4))
    lp.post_lantern(92.6, RIM + 2.4, CRAG_Z, low=False, glass="lagoon_lantern")


def tavern_terrace():
    """The tavern's balcony over the drop, east of the stair head: a timber deck on brackets, no piles below."""
    z = STREET + LIFT
    x0, x1 = HEAD[1] + 0.4, min(CRAG_X_AT(RIM + 0.5) - 0.6, HEAD[1] + 7.4)
    y0 = RIM - 3.6
    nk.deck([(x0, y0), (x1, y0), (x1, RIM + 1.3), (x0, RIM + 1.3)], z, "wood", thick=0.3, side="wood_dark")
    for x in lp.resample([(x0 + 0.4, 0), (x1 - 0.4, 0)], 2.0):
        nk.tube([(x[0], RIM - 0.3, z - 3.0), (x[0], y0 + 0.3, z - 0.35)], 0.13, "wood_dark", sides=4)
    lp.rope_rail([(x0 + 0.1, RIM + 0.4, z), (x0 + 0.1, y0 + 0.1, z), (x1 - 0.1, y0 + 0.1, z), (x1 - 0.1, RIM + 0.4, z)], spacing=1.3, z0=z - 0.6)
    for k in range(2):
        x = x0 + (k + 1) * (x1 - x0) / 3
        nk.put("cafe_table", x, y0 + 1.6, ref=z)
        nk.put("cafe_chair", x - 0.85, y0 + 1.6, EAST, ref=z, solid=False)
        nk.put("cafe_chair", x + 0.85, y0 + 1.6, WEST, ref=z, solid=False)
    nk.garland((x0 + 0.1, y0 + 0.1, z + 2.6), (x1 - 0.1, y0 + 0.1, z + 2.6), 0.4, 0.45, colors=("bulb", "neon_gold"))
    for x in (x0 + 0.1, x1 - 0.1):
        nk.cyl(0.07, 2.6, (x, y0 + 0.1, z), "wood_dark", seg=5)


def quay_dressing():
    put = nk.put
    # palms in planters and benches along the promenade, barrels and crates in groups, banners on the wall
    W = lp.resample(SEAWALL, 1.0)
    for k in range(P["palms"]):
        x, y = W[int(len(W) * (k + 0.7) / (P["palms"] + 0.4))]
        if 61 < x < 71:
            continue
        lp.palm(x, y + 1.4, QUAY, R.uniform(6.0, 7.5), (R.uniform(-0.6, 0.6), 0.8))
        put("planter", x, y + 1.4, 0, 1.0, solid=False)
        nk.collider_circle(x, y + 1.4, 0.6, z0=QUAY - 1, z1=QUAY + 2)
    for x in (50.0, 60.0, 76.5):
        put("bench", x, QUAY_EDGE_Y(x) - 1.2, NORTH)
    for x in (47.0, 58.5, 80.5):
        (wx, wy) = min(W, key=lambda p: abs(p[0] - x))
        lp.barrel_stack(wx, wy + 1.3, QUAY, R.uniform(0, 1))
    for frac in (0.2, 0.45, 0.62, 0.85):
        (x, y) = W[int(len(W) * frac)]
        nk.add([(x - 0.5, y + 0.35, QUAY + 7.4), (x + 0.5, y + 0.35, QUAY + 7.4), (x + 0.5, y + 0.35, QUAY + 4.6),
                (x, y + 0.35, QUAY + 4.0), (x - 0.5, y + 0.35, QUAY + 4.6)], [[0, 4, 3, 2, 1]], "velvet_red")
        nk.sphere(0.24, (x, y + 0.4, QUAY + 6.2), "candy_white", seg=8, rings=5)
    # Dock Salt: a cart under an awning at the west quay's corner
    dx, dy = P["ledge_edge"][0][0] - 1.6, SEAWALL[0][1] + 5.5
    put("food_cart", dx, dy, EAST)
    for k in range(6):
        x = dx - 1.8 + k * 0.6
        lp.add2([(x, dy + 1.4, QUAY + 2.6), (x + 0.6, dy + 1.4, QUAY + 2.6), (x + 0.6, dy - 1.2, QUAY + 2.6)], [[0, 1, 2]],
                "candy_red" if k % 2 else "candy_white")
    for x in (dx - 1.8, dx + 1.8):
        nk.cyl(0.06, 2.6, (x, dy + 1.4, QUAY), "wood_dark", seg=5)
    lp.plank_sign("Dock Salt", dx, dy + 1.45, QUAY + 3.0, NORTH, 2.2, 0.42)
    nk.mark("STALL", "dock_salt", (dx, dy + 1.8, QUAY), NORTH, name="Dock Salt")
    put("cafe_table", dx - 3.0, dy + 3.4, 0, 0.9)
    put("cafe_chair", dx - 3.0, dy + 4.25, SOUTH, solid=False)
    put("cafe_chair", dx - 3.0, dy + 2.55, NORTH, solid=False)
    # a boat stair down the west quay's lip into the water
    ex, ey = min(QUAY_EDGE, key=lambda p: abs(p[1] + 81.0))
    for k in range(6):
        nk.box((1.4, 0.7, 0.18), (ex + 0.3 + k * 0.32, ey, QUAY - 0.18 * (k + 1)), "plaza_stone", yaw=EAST)
    # the east quay: crane by the stern, barrels, the stage audience's lamps
    sx, sy = P["ship"]
    for y in (sy + 15.0, sy - 3.0, sy - 8.0):
        put(R.choice(("barrel", "crate", "barrel")), P["east_front_x"] - 0.6, y, R.uniform(0, TAU))
    nk.light((87.5, sy + 4.5, QUAY + 3.0), "#ffc477", 1.0, 14)
    nk.light((87.5, sy - 8, QUAY + 3.0), "#ffc477", 0.8, 12)
    # the north-east quay and the shelf: Tideglass in the cliff under the tavern's balcony
    tx = HEAD[1] + 2.8
    lp.cave_front(tx, RIM - 0.2, MID, SOUTH, 4.2, 3.6, 3.2)
    nk.mark("STALL", "tideglass", (tx, RIM - 2.6, MID), SOUTH, name="Tideglass")
    lp.plank_sign("Tideglass", tx, RIM - 0.45, MID + 4.0, SOUTH, 2.2, 0.45)
    nk.light((tx, RIM - 2.5, MID + 2.5), "#ffb45a", 0.9, 10)
    lp.barrel_stack(BX1 + 1.6, SHELF_WALK_S - 0.9, MID, 0.3)
    # the west ledge: The Siren's Kiss
    kx, _, ky = LEDGE_HOUSES[-1]
    ky -= 0.3
    for k in range(9):
        x = kx - 3.6 + k * 0.8
        lp.add2([(x, ky, MID + 2.7), (x + 0.8, ky, MID + 2.7), (x + 0.8, ky - 1.5, MID + 2.15), (x, ky - 1.5, MID + 2.15)],
                [[0, 1, 2, 3]], "candy_red" if k % 2 else "candy_white")
    nk.mark("STALL", "sirens_kiss", (kx, ky - 0.6, MID), SOUTH, name="The Siren's Kiss")
    lp.sign_board("The Siren's Kiss", kx, ky + 0.1, MID + 3.3, SOUTH, 4.2, 0.62)
    nk.light((kx, ky - 1.2, MID + 2.6), "#ffb45a", 1.0, 11)
    lp.stand_billboard("menu_board", kx + 3.4, ky - 1.2, MID, SOUTH + 0.4, 1.2, 1.7, z=1.3)
    nk.emitter("fireflies", (BANK + 1.5, P["swing"][1], MID + 1.5), radius=5)
    nk.emitter("petals", (kx, RIM - 2.0, MID + 5), radius=4)


def garden():
    """The garden kit: wind-bent crag pines on the headland and the crag, a mermaid on a rock in the falls' pool
    (uplit), urns of flowers on the belvederes."""
    import asset_garden as G
    nh, nc = P["crag_palms"]
    h0, h1 = P["crag_palm_h"]
    xa, xb = HX0 + 1.8, HX1 - P["headland"]["chamfer"][0] - 0.8
    for k in range(nh):
        x = xa + (xb - xa) * (k + 0.5) / nh
        y = (face_y(x) + HBACK) / 2 + (1.3 if k % 2 else -1.3)
        lp.palm(x, y, headland_top(x) - 0.4, R.uniform(h0, h1), (R.uniform(-0.5, 0.5), -0.6))
    lx, ly = P["lighthouse"][:2]
    route = lp.resample([(P["crag_stair_x"], RIM + 3.0), (94.0, RIM + 2.5), (95.0, RIM + 1.2)], 1.0)
    ring = lp.offset(CRAGP + CRAGP[:1], 1.7)
    cand = [q for q in lp.resample(ring, 2.4) if lp.inside_poly(CRAGP, q[0], q[1]) and math.hypot(q[0] - lx, q[1] - ly) > 4.6
            and min(math.hypot(q[0] - a, q[1] - b) for a, b in route) > 2.6]
    for k in range(min(nc, len(cand))):
        x, y = cand[int((k + 0.5) * len(cand) / nc) % len(cand)]
        lp.palm(x, y, CRAG_Z - 0.1, R.uniform(h0, h1), (x - lx, y - ly))
    mx, my, myaw = P["mermaid"]
    m = G.statue(mx, my, WATER - 0.4, yaw=myaw, kind="mermaid", palette="lagoon", seed=P["seed"], lod=0, height=3.6,
                 plinth="rock", material="verdigris")
    up = m.get("uplight") or {}
    if up.get("pos"):
        L.pool(tuple(up["pos"]), r=3.0, color=up.get("color", "#9ff0e0"), intensity=0.6)
    bw, be = P["belvederes"]
    for x in (bw - 0.8, be + 1.0):
        G.planter(x, RIM - 1.3, STREET, palette="lagoon", seed=int(x), lod=1, shape="round", width=0.75, height=0.6, planting="flowers")


def cliff_dressing():
    """Planted shelves, hanging vines and bougainvillea on the strata, boulders at the waterline."""
    for k, (x, y, z, n) in enumerate(LEDGES):
        if R.random() > P["cliff_plants"]:
            continue
        r = R.random()
        if r < 0.45:
            lp.flowers((x, y, z + 0.2), (0.9, 0.5, 0.3), 16, "lagoon_bougain", 0.13)
        elif r < 0.75:
            lp.vine((x + n.x * 0.3, y + n.y * 0.3, z), R.uniform(2.0, 4.0), R.choice(("leaf", "lagoon_bougain")))
        else:
            lp.flowers((x, y, z + 0.2), (0.8, 0.5, 0.4), 12, "leaf", 0.18)
    # tufts over the rim, vines down the north wall
    for k in range(18):
        x = R.uniform(BANK + 2, 92)
        if HX0 - 0.5 < x < HX1 + 0.5:
            continue
        lp.vine((x, RIM - 0.4, S(x) - 0.2), R.uniform(2.5, 5.5), R.choice(("leaf", "lagoon_bougain", "leaf")))


def nooks_and_marks(ship):
    sx, sy = P["swing"]
    rx, _ = P["swing_r"]
    bx = BANK + 0.9
    nk.put("bench", bx, sy, EAST, ref=MID)
    nk.put("candelabra", bx, sy + 1.6, ref=MID)
    nk.put("fern", bx - 0.4, sy - 1.8, 0, 1.2, ref=MID)
    nk.light((bx + 0.8, sy, MID + 2.2), "#ff9ad0", 0.6, 7)
    nk.date_spot("excuses_shadow", (bx + 1.0, sy, MID), EAST, name="The Excuse's Shadow", style="bench")
    st = V(ship["stage"]["waist"])
    nk.mark("STAGE", "watch", tuple(st), EAST)
    nk.mark("SHOW", "watch", (P["east_front_x"] - 1.0, st.y, QUAY), WEST)
    nk.mark("MASCOT", "pirate", (P["east_front_x"] - 2.2, P["ship"][1] + 9.0, QUAY), EAST, zone="lagoon")
    lp.stand_billboard("poster_pirate", P["east_front_x"] - 0.7, P["ship"][1] - 4.0, QUAY, WEST, 1.7, 2.5)
    for key, sid, name in (("compass", "keel_compass", "Corsen & Compass"), ("pearl", "pearl_counter", "Pearl Counter")):
        cy = HOUSES[key]["doors"][0]["pos"][1]
        nk.mark("SHOP", sid, (P["east_front_x"] - 1.2, cy, QUAY), WEST, name=name)
        lp.plank_sign(name, P["east_front_x"] - 0.9, cy, QUAY + 3.55, WEST, 3.0, 0.5)
    nk.mark("STAMP", "lagoon", (BANK + 1.8, -37.4, GATE), yaw_of(1, -0.4))
    nk.cyl(0.35, 1.0, (BANK + 1.2, -36.8, GATE), "gold", seg=10, r2=0.25)
    nk.box((0.8, 0.6, 0.08), (BANK + 1.2, -36.8, GATE + 1.0), "gold", rot=(0.4, 0, 0))
    nk.collider_circle(BANK + 1.2, -36.8, 0.4, z0=GATE - 1, z1=GATE + 2)
    lp.stand_billboard("zone_lagoon", STREET_STAIR[1] + 4.0, RIM + 2.4, STREET, NORTH - 0.35, 3.0, 1.8)
    lp.stand_billboard("key_art", HX1 + 5.5, RIM + 2.4, STREET, NORTH, 3.0, 1.7)
    nk.mark("PHOTO", "lagoon_ship", (P["east_front_x"] - 1.0, P["ship"][1] - 4.0, QUAY), yaw_of(-7.5, 8.0), name="Under the Crimson Sails")
    nk.mark("PHOTO", "lagoon_moon", (94.6, RIM + 1.0, CRAG_Z), yaw_of(-30, -24), name="Lantern Water")
    nk.mark("PHOTO", "lagoon_falls", ((ROPE_X + BX0) / 2, P["bridge_y"], ROPE_Z(0.5)), NORTH, name="The Long Way Past the Falls")


def out_back(points, off=0.6):
    """A closed lane: along the points on one side, back on the other."""
    a = lp.offset(points, off)
    b = lp.offset(points, -off)
    return a + b[::-1]


def lanes():
    L = nk.lane
    ym = (RIM + FRONT) / 2
    yb = FRONT - 2.4                       # the lane's axis along the headland's back: clear of the rock's relief and the street's barrels
    L("lane_lagoon_1", out_back([(BANK + 0.5, -40.0), (STREET_STAIR[0] - 1, ym), (STREET_STAIR[1] - 0.5, ym), (HX0 - 1.0, yb),
                                 (HX1 - 1.0, yb), (HX1 + 2.0, ym), (P["crag_stair_x"] - SW / 2 - 1.8, ym)], 0.8),
      step=0.8, start_z=GATE)
    L("lane_lagoon_2", out_back([(LANE_MID, -23.0), (LANE_MID, P["lane_foot_y"]), (LANE_MID, LANE_TOP_Y), (LANE_MID, ym)], 0.8),
      step=0.8, start_z=GATE)
    # the mid tier: the bastion's bridge head, the shelf walk along the rim, the block, the pad at the east stair's head
    ys = (RIM + SHELF_WALK_S) / 2
    L("lane_lagoon_3", out_back([((BX0 + BX1) / 2, P["bridge_y"] + 2.0), ((BX0 + BX1) / 2, ys), (BX1 + 2.5, ys), (BLOCK_X + 0.4, ys),
                                 (BLOCK_X + 1.9, ys - 3.0), (BLOCK_X + 1.9, BLOCK_Y + 1.2), (ES_PAD[0] - 0.95, ES_PAD[1] + 1.5)], 0.5),
      step=0.8, start_z=MID)
    ex0, exl, exh = EAST_STAIR
    nk.lane("lane_lagoon_15", [(ex0 - 1.2, ES_Y1), (exl, ES_Y1), (exl, ES_Y2), (exh - 0.6, ES_Y2)], closed=False, step=0.8, start_z=QUAY)
    # the quay ring keeps 2.4 m off the lip, wider behind the cannon on the promenade
    ring = [b if (60 < a[0] < 72 and a[1] < -88) else a
            for a, b in zip(lp.offset(QUAY_EDGE, 2.4), lp.offset(QUAY_EDGE, 5.4))][1:-1]
    L("lane_lagoon_4", out_back(ring, 0.6), step=1.2, start_z=QUAY)
    # spurs: the Stolen Tide jetty, Corsen's Locker, the ship's gangway foot, Nima's post, the excuses bench
    jx = P["jetty_x"]
    L("lane_lagoon_8", [(jx, QUAY_EDGE_Y(jx) - 3.0), (jx, QUAY_EDGE_Y(jx) - 0.5), (jx, QUAY_EDGE_Y(jx) + 2.4)], step=0.8, start_z=QUAY)
    lx = sum(P["locker_x"]) / 2
    L("lane_lagoon_9", [(lx, QUAY_EDGE_Y(lx) - 3.0), (lx, QUAY_EDGE_Y(lx) - 0.6), (lx - 1.8, QUAY_EDGE_Y(lx) + 1.4)], step=0.8, start_z=QUAY)
    mx = P["east_front_x"] - 2.2
    L("lane_lagoon_10", [(mx, P["ship"][1] + 4.0), (mx, P["ship"][1] + 9.0), (mx, P["ship"][1] + 13.0)], step=0.8, start_z=QUAY)
    L("lane_lagoon_11", [(BANK + SW / 2 + 0.6, GATE_DECK[2] - 1.3), (BANK + 3.2, RIM - 11.0), (BANK + 2.6, P["swing"][1] + 1.0),
                         (BANK + 2.2, P["swing"][1] - 6.0), (BANK + 1.6, P["ledge_south_y"] + 2.6)], step=0.8, start_z=MID)
    # the hillside: along every stair run the cluster returns (the zigzag from the quay boardwalk to the stair
    # landing, the rope bridge of its upper route), and along its quay boardwalk to the east quay
    fy = P["cluster"]["front_y"] + SW / 2
    for k, run in enumerate(HILL.get("stairs", [])):
        vs = [tuple(v) for v in run["vertices"]]
        if run["kind"] == "trestle_stair":
            vs = [(vs[0][0], fy, vs[0][2])] + vs + [(vs[-1][0], RIM + 1.0, vs[-1][2])]
        nk.lane("lane_lagoon_%d" % (12 + k), [v[:2] for v in vs], closed=False, step=0.8, start_z=vs[0][2])
    L("lane_lagoon_14", out_back([(P["cluster"]["x"] - P["cluster"]["width"] / 2 + 1.5, fy), (QUAY_EDGE[0][0] + 2.4, fy),
                                  (QUAY_EDGE[0][0] + 2.4, fy - 4.0)], 0.5), step=0.8, start_z=QUAY)
    sx, sy = P["swing"]
    rx, ry = P["swing_r"]
    L("lane_lagoon_5", out_back([(BANK + SW / 2, RIM + 0.6), (BANK + SW / 2, RIM - RUN * (GATE - MID) - 0.6), (BANK + SW / 2 + 0.6, GATE_DECK[2] - 1.3),
                                 (GATE_DECK[1] + 1.0, GATE_DECK[2] - 1.3), (sx, sy + ry - 1.5), (ROPE_X - 1.0, P["bridge_y"]), (ROPE_X + 0.5, P["bridge_y"]),
                                 (BX0 - 0.5, P["bridge_y"]), ((BX0 + BX1) / 2, P["bridge_y"])], 0.6), step=0.8, start_z=GATE)
    cy0 = P["crag_stair_y0"]
    cy1 = cy0 + RUN * (CRAG_Z - STREET)
    L("lane_lagoon_6", out_back([(P["crag_stair_x"] - SW / 2 - 2.0, cy0 - 0.6), (P["crag_stair_x"], cy0 - 0.6), (P["crag_stair_x"], cy0 + 0.3), (P["crag_stair_x"], cy1 - 0.2),
                                 (P["crag_stair_x"], cy1 + 1.7), (CRAG_X_AT(cy1 + 1.7) + 2.5, cy1 + 1.7), (94.0, RIM + 2.5)], 0.6),
      step=0.8, start_z=STREET)
    top_x = BANK + 2.2
    w2y = P["ledge_south_y"] - SW / 2 - 0.1
    L("lane_lagoon_7", out_back([(BANK + 1.2, P["ledge_south_y"] + 2.0), (BANK + 1.1, w2y), (top_x + 0.2, w2y),
                                 (top_x + RUN * (MID - QUAY) + 0.5, w2y), (top_x + RUN * (MID - QUAY) + 1.5, w2y - 4.0)], 0.6),
      step=0.8, start_z=MID)


# ================================================================ BUILD
TRI_LOG = []


def tris_now():
    return sum(len(f) - 2 for b in nk._buckets.values() for f in b["f"])


def step(fn, *a, **kw):
    """Run one build step and log what it cost in triangles (printed as LAGOON tris ...)."""
    t0 = tris_now()
    out = fn(*a, **kw)
    TRI_LOG.append((fn.__name__, tris_now() - t0))
    return out


CRAGP = list(P["crag_outline"])
step(bed)
step(the_water)
step(cliffs)
step(masonry_walls)
SHIP_ = step(the_mutiny)
step(westquay_houses)
step(ne_hillside)
EAST_STAIR = step(east_stair)
step(quays)
step(ledge_lip)
step(skull_and_falls)
step(stairs)
lp.flat(CRAGP, CRAG_Z, "plaza_stone")
step(swing_platform)
ROPE_Z, ROPE_X = step(rope_bridge)
TRI_LOG.append(("cluster", HILL["tris"]))
step(north_row)
step(east_row)
LEDGE_HOUSES = step(ledge_houses)
step(gate_deck)
step(block_houses)
step(aprons)
step(sea_wall)
step(rim_walls)
step(the_wreck)
step(lighthouse)
CAP = nk.capture("legacy/build_lagoon.py")
materials()
step(swing_ship, CAP)
BOAT_PATH = step(boat_ride)
step(cannons)
step(corsens_locker)
step(jetty)
step(tavern_terrace)
step(street_dressing)
step(quay_dressing)
step(cliff_dressing)
step(garden)
step(nooks_and_marks, SHIP_)
step(lanes)
print("LAGOON kit: %d tris in %d pieces, %d houses, %d lanterns, %d doors, %d seats" % (
    lp.KIT["tris"], lp.KIT["items"], len(KIT_HOUSES), lp.KIT["lanterns"], len(lp.KIT["doors"]), lp.KIT["seats"]))
_ex = [c[0] - (abs(math.cos(c[4])) * c[2] + abs(math.sin(c[4])) * c[3]) / 2 for key in ("pearl", "compass", "warehouse")
       for c in HOUSES[key].get("colliders", [])[1:] + HOUSES[key].get("props", []) if c[5] < QUAY + 2.0] if P["house_kit"] == "shanty" else []
print("LAGOON east quay clear width %.2f m" % (min(_ex + [P["east_front_x"]]) - max(p[0] for p in QUAY_EDGE if p[1] < -62 and p[0] > 80) - 0.3))
_fy = P["cluster"]["front_y"]
_in = [c[1] - (abs(math.sin(c[4])) * c[2] + abs(math.cos(c[4])) * c[3]) / 2 for c in HILL.get("props", []) if c[5] < DECK_Z + 1.5]
print("LAGOON hillside boardwalk clear width %.2f m (%d props)" % (min(_in + [_fy + SW]) - _fy, len(_in)))
print("LAGOON tris", ", ".join("%s %d" % t for t in TRI_LOG if t[1]))
moved = nk.reground(kinds=("RIDE", "SHOP", "STALL", "GAME", "SHOW", "PHOTO", "STAMP", "MASCOT", "SEAT", "DATE"))
print("LAGOON reground", moved)
nk.audit("lagoon")
counts = {}
for m in nk._manifest:
    counts[m["kind"]] = counts.get(m["kind"], 0) + 1
print("LAGOON marks", counts)

PREVIEWS = [
    ((63, -128, 42), (63, -62, -4)),           # bird's eye from the south, like the sheet
    ((96, -43, 19), (60, -70, -4)),            # from the crag: the whole lagoon
    ((32, -40, 6.0), (70, -40, 9)),            # Harbour Street from the gate
    ((56, -88, -3.2), (56, -46, 4)),           # the promenade: the falls and the skull
    ((87.5, -60, -3.2), (80, -72, 4)),         # the east quay and the Mutiny
    ((63, -61, 95), (63, -60.9, 0)),           # plan
]
# LAGOON_VIEWS='[[[x,y,z],[x,y,z]], ...]' renders other stills for a look at one corner
PREVIEWS = [tuple(map(tuple, v)) for v in __import__("json").loads(os.environ.get("LAGOON_VIEWS", "[]"))] or PREVIEWS
nk.export("lagoon", preview=PREVIEWS)
