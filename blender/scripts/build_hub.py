"""THE PROMISE (zone "hub"), built for the remodel sheet docs/maps/codex/hub.png. Parametric (docs/maps/PARAMETRIC.md):
everything below PARAMS is derived from it, from park.py (seams, portals, footprint, spawn) and from the LanternTown
catalogue (house sizes).

Levels: the arrival court at 0 inside the gilded gatehouse; Lantern Row climbs to Cross Keys and The Promise at +4;
beyond the plaza the ground drops into the canal cut (quay +1, water +0.5); the Kissing Bridge crosses nearly level
to the foot of the grand stair, which climbs between the two-tier arcade to the north bank and the Court gate (+8).
Side alleys climb by steps to the two raised gardens (each on two levels); the Rose Walk and the Belvedere sit on
the north bank.

Order of work: terrain -> LanternTown houses -> walkable structures -> the hub's own houses -> set pieces ->
dressing -> marks -> export. New geometry lives in hub_parts.py; the fountain, shop fascias, stalls, lectern,
fingerpost, menu stand and poster column are transplanted from the pre-remodel hub (legacy/build_hub.py).

Run: blender -b --factory-startup --python-exit-code 1 -P build_hub.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import nklight as L  # noqa: E402
import nkmat  # noqa: E402
import park  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

# ==================================================================================================== PARAMS
PARAMS = dict(
    # ---- levels of the hub's own (the seams: arrival 0, plaza +4, north bank +8 come from park.base)
    quay=1.0,                    # the canal walks and the north ledge
    water=0.5,                   # canal surface
    bed=-1.6,                    # canal floor
    bridge_land=4.6,             # the Kissing Bridge's north end = foot of the grand stair
    hush=(3.4, 5.4),             # Hush Garden (west): lower and upper terrace
    lantern=(3.8, 5.8),          # Lantern Garden (east): lower and upper terrace
    rose=11.0,                   # Rose Walk (north-west, on the bank)
    belvedere=12.0,              # Belvedere (north-east, on the bank)
    # ---- plan (metres, Blender x east / y north)
    gate_depth=6.5,              # the gatehouse, inner face 2.5 m north of the south border
    gate_half=8.4,               # half width of the gatehouse block
    gate_h=12.0,                 # its height (portal apex 9)
    gate_tower=(2.4, 5.5, "#5e5a6a"),   # gatehouse flank towers: radius, cone height, grey slate cone colour
    gate_sill=(8.2, 1.6),        # flag sill across the outer threshold (width, depth)
    awning_z=3.2,                # awnings over LanternTown fronts: top edge this high over the floor
    awning_colors=(("velvet_red", "cloth_white"), ("cloth_white", "velvet_red")),
    bank_urns=(5.6, 9.4, 17.6, 24.0),   # |x| of the urns on the bank balustrade
    plaza_cafe=((7.4, 13.9), (9.8, 12.7), (12.0, 11.3)),   # three parasol tables a side north of the parade ring
    land_gate=dict(tracery=2, crest="moon", orders=3, gable=1.2),   # the side gates: gilded frontispieces, not curtain walls
    gate_crags=((15.0, 6.0), (20.0, 4.5), (25.0, 3.0)),   # outside the gate: (|x|, height) of the crags each side
    row_half=5.0,                # Lantern Row: house fronts at x = +-5 (10 m between them)
    cross_keys=(-46.5, -33.5),   # Cross Keys, the cross street to the Revue and the Lagoon
    plaza_r=16.5,                # paved disc of The Promise
    ring_r=17.6,                 # house fronts round it
    alley=(0.0, 8.0),            # the Hexwood/Circuit alley between house fronts (south line, north line)
    cut_s=16.6,                  # top of the canal cut's south wall (the plaza's north edge)
    cut_wall=0.8,                # its thickness
    quay_w=3.0,                  # the south quay
    ledge_w=1.4,                 # the north ledge in front of the arcade
    cut_n=31.0,                  # face of the arcade (the north wall of the cut): water 9.2 m, 12.2 m in the end basins
    basin_gap=0.4,               # the quay stops this far past the stairwells: beyond, the canal's end basins reach the wall
    arcade_depth=1.0,            # depth of its recessed arches
    bridge_w=7.0,                # the Kissing Bridge
    bridge_start=14.8,           # its south end on the plaza
    bridge_hump=1.5,
    bridge_arch=(2.2, 1.75, 1.5),  # side arch over the quay: half span, spring above the quay; main arch spring above water
    bridge_pier=0.8,
    stair_w=7.4,                 # the grand stair
    stair_rise=0.17,
    stair_tread=0.34,
    stair_landing=1.0,           # the mid landing
    stair_pier=0.8,              # the landing at the bridge end
    apron=3.6,                   # level ground in front of the Court gate
    well_x=21.0,                 # the quay stairwells (centre line x = +-well_x)
    well_w=4.5,
    fall_bay=1,                  # which arcade bay (from the stair) holds the waterfall niche
    fall_w=3.5,                  # the falls
    fall_lip=4.4,                # lip height: the niche's crown stays under the bank's coping
    niche_w=4.6,
    niche_light=0.7,             # the pale light behind each fall in its niche (nklight.niche_light intensity, 0 = none)
    arcade_bays=5,               # round arches per side of the stair
    arch_w=3.0,
    arch_spring=2.5,
    garden_w=8.8,                # depth of the raised gardens from the rim inward
    garden_house=(4.6, 4.4),     # the pavilion house at the north end of each upper garden, facing down it
    rim_h=6.0,                   # the park wall
    rim_thick=0.8,
    portal_pier=1.7,             # wall stops this far beyond each portal's half width
    # ---- streets: LanternTown names, a number = an alley mouth of that width, ("own", w, d) = a house of our own
    # nine fronts a side, about 5 m each (the sheet's rhythm), LanternTown and own houses alternating
    row_west=["shop_keepsakes", ("own", 4.2, 8.0), "townhouse_rose", 3.2, ("own", 4.4, 8.0), "townhouse_mint", ("own", 0, 8.0)],
    row_east=["tower_house_slate", "shop_corner_curios", 3.2, ("own", 3.9, 8.0), ("own", 0, 8.0)],
    upper_west=["cafe_gallery_default"],          # the ninth front each side is the ring's corner house at the Row mouth
    upper_east=[("own", 4.0, 8.0), "townhouse_mint", ("own", 3.4, 8.0)],
    row_jetty=0.5,
    perron_min=0.45,             # LanternTown fronts standing this high over the street get a stone perron
    turret_r=1.05,               # corner turrets on the Row: corbelled out at the second floor, slate cones
    turret_z=(5.2, 4.4),         # their corbel height above the street, shaft height
    turret_cone=3.4,
    turret_tags=("ck_s", "ck_n", "ring", "alley_n"),   # own houses that get a corner turret toward the Row / plaza
    ring=[(322, "shop_perfume"), (345, "house_stone_gable"), (196, "townhouse_blue"), (218, "house_stone_rose"),
          (243, ("own", 6.0, 4.4)), (297, ("own", 6.0, 4.4))],      # degrees; own corner houses at the Row mouth
    alley_north=["house_timber_herringbone", "house_timber_default"],   # east, west of the wells
    # ---- the finale over the Court's castle (base 0, 133.9 at +52 on its crag y 104.7..144; spires reach ~+97).
    # The runtime bursts shells 0.27..0.47 x (seat->stage distance) above each mortar, so the seat sets the height.
    fireworks_stage=(0.0, 133.9, 75.0),
    mortars=((-22.0, 116.0, 52.0), (22.0, 116.0, 52.0), (-12.0, 141.0, 52.0), (12.0, 141.0, 52.0), (0.0, 143.0, 52.0)),
    fireworks_seat=(0.0, -50.0),
    kiss_nook=(-10.6, 33.8),     # the Kissing Bridge nook on the west bank, open to the south (the bridge below)
    # ---- counts and spacings
    lamp_step=6.0,               # kerb lamps on the Row (banner poles halfway between)
    garland_zig=(-80.0, -50.0),  # zigzag strings across the lower Row only: the axis stays open to the castle
    garland_step=7.0,
    garland_h=6.5,               # their height above the street
    kerb_string=4.5,             # north of that: two straight strings along the kerbs at x = +-4.5
    arrival_bands=(-94.0, -88.0),   # pale-gold bands across the arrival paving
    arrival_lane=6.0,            # width of the paved lane on the axis
    ring_lamps=8,                # double lamps round the fountain
    festoon_step=20,             # degrees between festoon posts round the plaza
    back_w=(3.8, 5.6),           # frontage range of the back-row houses (more, smaller roofs)
    back_storeys=(2, 4),
    halftimber_share=0.5,        # own houses (detail >= 1) with half-timbered upper storeys; every gable is half-timbered
    wisteria=10,                 # cascades on the Row fronts
    wisteria_kit=True,           # asset_garden.wisteria in place of the vine_hang prop when the kit has it
    fountain=dict(z=0.7, r=6.55, tiers=((2.29, 3.4), (4.18, 1.75)), jets=16, jet_r=6.3, jet_h=1.7, spout=0.0),  # the Promise
    parade_x=2.2,                # the parade runs this far either side of the Row's axis ...
    parade_lateral=2.0,          # ... with bearers this far out (floats are 3.8 wide)
    parade_r=12.5,
    # ---- garden kit (asset_garden, hub palette): statues on the arrival plinths, planting
    arrival_statues=(("knight", 5.2, -91.0, 4.2, {}),                   # (kind, x beyond the lane edge, y, height, opts)
                     ("angel", 3.2, -96.0, 3.6, {"holds": "lantern", "plinth": "round"})),   # angels frame the portal
    garden_statues=dict(hush=("nymph", 3.0, {}), lantern=("jester", 3.0, {"lantern": True})),   # in the knot beds
    urn=dict(height=1.15, pedestal=0.3, planting="flowers", lod=1),
    planter=dict(shape="box", width=1.3, depth=0.65, height=0.7, planting="ball"),
    blossom_h=5.6,
    parterre=(2.6, 1.8),         # the gardens' knot beds (w, d), in the south corner by the rim
    garden_flank=((-74.9, 3.8), (-71.0, 3.8)),   # houses on each garden's inner edge, lower level: (south end y, length)
    garden_flank_d=4.4,          # their depth from the inner edge (|x| 16.8 .. 21.2); the 4 m by the rim stays a walk
    garden_cypress_lo=(-75.6, -72.9, -70.2),
    garden_cypress_hi=(-64.4, -62.0),
    # ---- palette (the hub's one accent is amber/gold)
    # town walls (gatehouse, rim, canal, arcade, bridge, clock tower): pale grey-cream stone in big blocks; the houses'
    # ground storeys and perrons keep the default ashlar so houses and town walls differ
    wall=nkmat.get("ashlar", land="hub", variant="light", scale=0.9, wear=0.15),
    gate_stone="#ddd2bd",        # asset_gate stone colour on our faces (named gate_stone_*, it upgrades to ashlar)
    trim="marble",               # balustrades, kerbs, the compass rose, the fountain
    paving=nkmat.get("flagstone", variant="dark"),      # quay, bank, forecourt, stairs, terraces' flights
    street=nkmat.get("cobble", variant="dark"),         # Row, alleys, Cross Keys, gardens, arrival court
    lane=nkmat.get("cobble", variant="light"),          # the Row's paler centre lane
    lane_w=2.4,
    plaza="cobble",              # the Promise's disc: setts with pale rings
    plaza_rings=(7.0, 11.5, 16.0),   # radii of its 0.8 m pale flag rings
    ring_w=0.8,
    band=nkmat.get("flagstone", variant="light"),       # pale rings and the arrival court's bands
    flag_lane=nkmat.get("flagstone", variant="light"),  # the arrival lane on the axis
    plinth="stone_castle",
    roofs=(nkmat.get("rooftile", variant="terracotta"), nkmat.get("rooftile", variant="terracotta"),
           nkmat.get("slate", variant="violet"), nkmat.get("slate", variant="grey"), nkmat.get("rooftile", variant="terracotta")),
    walls=(nkmat.get("plaster", wear=0.0),) * 3 + ("brick",),
    warm="#ffc477",
    # ---- seeds
    merge_split=12000,           # a material above this many triangles keeps two meshes (Row / plaza halves)
    merge_max=120,
    seed=11,                     # dressing
    seed_houses=5,               # the hub's own houses
)
P = PARAMS

PI, TAU = math.pi, math.tau
R = random.Random(P["seed"])
RH = random.Random(P["seed_houses"])
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0

# ---- derived from park.py
PLAZA = park.base(0, 0)                                    # +4
BANK = park.base(0, 40)                                    # +8
ARRIVAL = park.base(0, -100)                               # 0
HUB = park.ZONES["hub"]
SOUTH_Y = min(r[2] for r in HUB)                           # -100
NORTH_Y = max(r[3] for r in HUB)                           # 40
INNER_X = HUB[0][1]                                        # 26: the narrow southern part
OUTER_X = HUB[1][1]                                        # 34: the wide northern part
NECK_Y = HUB[1][2]                                         # -22
PORT = {p[0]: park.portal(p[0]) for p in park.PORTALS if "hub" in p[1]}
RIM = P["rim_thick"] / 2                                   # walls stand this far inside the border
GATE_IN = SOUTH_Y + RIM + P["gate_depth"] - 4.0 + 0.1      # -97.5
ROW_Y0 = -80.0 if park.base(0, -80) < 0.05 else SOUTH_Y + 20
for _y in range(-100, 0):                                  # foot of the Row: where the ground starts to climb
    if park.base(0, _y) > 0.01:
        ROW_Y0 = _y - 1.0
        break
CK0, CK1 = P["cross_keys"]
RX = P["row_half"]
ROW_TOP = -math.sqrt(P["ring_r"] ** 2 - RX ** 2)           # where the upper Row meets the plaza ring
QUAY_S = P["cut_s"] + P["cut_wall"]                        # south quay from here ...
QUAY_EDGE = QUAY_S + P["quay_w"]                           # ... to its edge over the water
LEDGE_S = P["cut_n"] - P["ledge_w"]                        # the water ends at the north ledge
BANK_S = P["cut_n"] + P["arcade_depth"]                    # the bank (+8) behind the arcade
QUAY, WATER, BED = P["quay"], P["water"], P["bed"]
COURT = PORT["court_gate"]
# the grand stair, worked back from the Court gate's apron
_n = max(2, int(round((BANK - P["bridge_land"]) / P["stair_rise"])))
N1, N2 = _n // 2, _n - _n // 2
Z_MID = P["bridge_land"] + (BANK - P["bridge_land"]) * N1 / _n
STAIR_HEAD = COURT["y"] - RIM - P["apron"]
F2_FOOT = STAIR_HEAD - N2 * P["stair_tread"]
F1_HEAD = F2_FOOT - P["stair_landing"]
F1_FOOT = F1_HEAD - N1 * P["stair_tread"]
BRIDGE_END = F1_FOOT - P["stair_pier"]
SW = P["stair_w"] / 2
BRIDGE_A = (0.0, P["bridge_start"], PLAZA)
BRIDGE_B = (0.0, BRIDGE_END, P["bridge_land"])
WELL_N = int(round((PLAZA - QUAY) / 0.17))
WELL_HEAD = QUAY_S - WELL_N * P["stair_tread"]             # the stairwells to the quay climb south to here
WX, WW = P["well_x"], P["well_w"] / 2
BASIN_X = WX + WW + P["basin_gap"]                         # beyond this the canal's end basins reach the plaza wall
AL0, AL1 = P["alley"]
CANAL_X = OUTER_X - RIM - 3.2                              # the canal ends in water gates here
ARC_X0 = SW + 0.7                                          # the arcade runs from the stair ...
ARC_PITCH = (CANAL_X - 0.4 - ARC_X0) / P["arcade_bays"]
FALL_X = ARC_X0 + (P["fall_bay"] + 0.5) * ARC_PITCH        # ... with the falls in one of its bays
GARDEN_IN = INNER_X - RIM - P["garden_w"]                  # inner edge of the raised gardens (|x|)
HU, LA = P["hush"], P["lantern"]
WALL, TRIM = P["wall"], P["trim"]

nk.begin("hub")
import hub_parts as hp  # noqa: E402  (after begin: it registers materials)
hp.USE_WISTERIA = P["wisteria_kit"]

hp.WALL = WALL
BRASS = hp.BRASS


def lerp(a, b, t):
    return a + (b - a) * t


# ================================================================ 1. GROUND
def height(x, y):
    if y < P["cut_s"]:
        return park.base(x, y)                           # arrival 0, the Row climbs, +4 from y -46
    basin = abs(x) > BASIN_X
    if y < QUAY_S:
        return lerp(PLAZA, BED if basin else QUAY, (y - P["cut_s"]) / P["cut_wall"])
    if basin and y < LEDGE_S - 1:
        return BED                                       # the end basins: water from wall to wall
    if y < QUAY_EDGE:
        return QUAY
    if y < QUAY_EDGE + 1:
        return lerp(QUAY, BED, y - QUAY_EDGE)
    if y < LEDGE_S - 1:
        return BED
    if abs(abs(x) - FALL_X) < P["niche_w"] / 2 + 0.3 and y < BANK_S - 0.05:
        return BED                                       # the falls drop straight into the canal
    if y < LEDGE_S:
        return lerp(BED, QUAY, y - (LEDGE_S - 1))
    if y < P["cut_n"]:
        return QUAY                                      # the north ledge
    if y < BANK_S:
        return lerp(QUAY, BANK, (y - P["cut_n"]) / P["arcade_depth"])
    return BANK


def hole(x, y):
    if abs(abs(x) - WX) < WW and WELL_HEAD - 0.2 < y < QUAY_S + 0.1:   # stairwells plaza -> quay
        return True
    if abs(x) < SW + 0.1 and P["cut_n"] - 0.1 < y < STAIR_HEAD:          # the grand stair's slot in the bank
        return True
    return False


def material(x, y):
    if y >= P["cut_n"]:
        return P["paving"]
    if y >= QUAY_EDGE or (y >= QUAY_S and abs(x) > BASIN_X):
        return P["paving"] if y >= LEDGE_S and abs(abs(x) - FALL_X) > P["niche_w"] / 2 + 0.3 else hp.CANAL_BED
    if y >= P["cut_s"]:
        return P["paving"]
    if math.hypot(x, y) < P["plaza_r"] + 1.0:
        return P["plaza"]
    if y > 8:
        return P["paving"]
    if y < ROW_Y0 and abs(x) < P["arrival_lane"] / 2:
        return P["flag_lane"]                            # the flag lane on the axis through the cobbled arrival court
    if y >= ROW_Y0 and abs(x) < P["lane_w"] / 2:
        return P["lane"]                                 # the Row's paler centre lane
    return P["street"]                                   # dark setts everywhere else: no lawns in the old town


nk.terrain(height, material, hole)


def ground_details():
    pr = P["plaza_r"]
    # The Promise: concentric pale-gold bands with brass lines, a compass of marble rays at the rim
    for rc in P["plaza_rings"]:
        r0, r1 = rc - P["ring_w"] / 2, rc + P["ring_w"] / 2
        nk.disc_on(0, 0, r1, P["band"], lift=0.035, inner=r0, seg=64, rings=1)
        nk.disc_on(0, 0, r0 + 0.06, BRASS, lift=0.052, inner=r0 - 0.06, seg=64, rings=1)
    nk.disc_on(0, 0, pr + 0.5, TRIM, lift=0.035, inner=pr, seg=64, rings=1)
    for k in range(16):
        a = k / 16 * TAU
        c, s = math.cos(a), math.sin(a)
        w = 0.5
        rr = pr - 1.1
        pts = [(c * rr - s * w, s * rr + c * w), (c * rr + s * w, s * rr - c * w), (c * (pr - 0.2), s * (pr - 0.2))]
        nk.add([(x, y, PLAZA + 0.068 + 0.016 * (k % 2)) for x, y in pts], [[0, 1, 2]], BRASS if k % 2 else TRIM)
    # Lantern Row: marble kerbs, a brass seam down the middle
    for sx in (-1, 1):
        nk.road_on([(sx * (RX - 0.7), GATE_IN + 3), (sx * (RX - 0.7), ROW_TOP - 0.5)], 0.3, TRIM, lift=0.05)
    nk.road_on([(0, GATE_IN + 2), (0, ROW_TOP - 1.0)], 0.16, BRASS, lift=0.045)
    # Cross Keys: the parade's carpet, plain deep magenta with a gold border and tassels
    hp.carpet(-2.2, 2.2, CK0 + 0.6, CK1 - 0.6, 0.06)
    # the arrival court: cobble, a paved lane on the axis with marble edges, two pale-gold bands across the court,
    # the brass ring inlaid 5 m across with a compass of gold and marble rays
    hl = P["arrival_lane"] / 2
    xw = INNER_X - RIM - 1.0
    for sx in (-1, 1):
        nk.road_on([(sx * hl, GATE_IN + 0.6), (sx * hl, ROW_Y0 + 0.4)], 0.35, TRIM, lift=0.04)
    for yb in P["arrival_bands"]:
        nk.pave([(-xw, yb - 0.45), (xw, yb - 0.45), (xw, yb + 0.45), (-xw, yb + 0.45)], P["band"], lift=0.035)
        for d in (-0.5, 0.5):
            nk.road_on([(-xw, yb + d), (xw, yb + d)], 0.08, BRASS, lift=0.052)
    yc = sum(P["arrival_bands"]) / 2
    nk.disc_on(0, yc, 2.5, BRASS, lift=0.052, inner=2.25, seg=48, rings=1)
    nk.disc_on(0, yc, 2.0, TRIM, lift=0.052, inner=1.8, seg=48, rings=1)
    for k in range(8):
        a = k / 8 * TAU + PI / 8
        c, s = math.cos(a), math.sin(a)
        rr = 2.2 if k % 2 == 0 else 1.6
        w = 0.32
        pts = [(-s * w, yc + c * w), (s * w, yc - c * w), (c * rr, yc + s * rr)]
        nk.add([(x, y, ARRIVAL + 0.068 + 0.016 * (k % 2)) for x, y in pts], [[0, 1, 2]], "gold" if k % 2 == 0 else TRIM)


# ================================================================ 2. HOUSES
FOOT = []   # (name, corners) for the overlap check


def footprint(name, x, y, yaw, w, d, centred=True):
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, "Z")
    if centred:
        c = [M @ Vector((sx * w / 2, sy * d / 2, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    else:
        c = [M @ Vector((sx * w / 2, sy, 0)) for sx, sy in ((-1, 0), (1, 0), (1, d), (-1, d))]
    FOOT.append((name, c))
    return c


def overlaps(c, skip=()):
    def axes(q):
        return [(q[1] - q[0]).normalized(), (q[3] - q[0]).normalized()]

    def proj(q, ax):
        v = [p.dot(ax) for p in q]
        return min(v), max(v)
    for name, other in FOOT:
        if name in skip:
            continue
        sep = False
        for ax in axes(c) + axes(other):
            p, q = proj(c, ax), proj(other, ax)
            if p[1] < q[0] + 0.05 or q[1] < p[0] + 0.05:
                sep = True
                break
        if not sep:
            return name
    return None


def lt_house(name, x, y, yaw, scale=1.0):
    w, d, _ = nk.lt_size(name, scale)
    footprint(name, x, y, yaw, w, d)
    # nk.lt's plinth tops out exactly at the floor, which is the highest ground under the footprint: on that side it is
    # coplanar with the paving (z-fight, A1). Same box, 1.5 cm taller, made here.
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, "Z")
    gs = [nk.ground(c.x, c.y) for c in [M @ Vector((sx * w / 2, sy * d / 2, 0)) for sx in (-1, 1) for sy in (-1, 1)] + [Vector((x, y, 0))]]
    floor = nk.lt(name, x, y, yaw, scale, plinth=None)
    if floor - min(gs) > 0.04:
        nk.box((w + 0.2, d + 0.2, floor - min(gs) + 0.515), (x, y, min(gs) - 0.5), P["plinth"], yaw=yaw)
    return floor


OWN = []    # deferred: our own houses are built after the decks and stairs exist (they stand on them)


def own_house(x, y, yaw, w, d, detail=2, tag="own", **kw):
    """Queue one of the hub's own houses (front-line centre x, y). Its look is drawn from the seeded generator."""
    opts = dict(storeys=RH.randint(*P["back_storeys"]) if detail == 0 else RH.choice((3, 3, 4)),
                roof=RH.choice(("gable", "gable", "eaves")), pitch=RH.uniform(0.85, 1.35),
                roof_mat=RH.choice(P["roofs"]), wall=RH.choice(P["walls"]), jetty=RH.choice((0.3, 0.4, 0.5)),
                win=max(1, min(3, int(w / 1.9))), detail=detail, base=P["plinth"], sh=RH.uniform(2.9, 3.2),
                upper=hp.HALFTIMBER if detail >= 1 and RH.random() < P["halftimber_share"] else None)
    opts.update(kw)
    c = footprint(tag, x, y, yaw, w, d + opts["jetty"] * (opts["storeys"] - 1) * 0.5, centred=False)
    opts["tag"] = tag
    OWN.append((x, y, yaw, w, d, opts))
    return c


def street(spec, x_front, y0, y1, yaw):
    """Houses side by side along a north-south street from y0 to y1, fronts on x_front, facing yaw. spec items: a
    LanternTown name, a number (an alley mouth that wide), ("own", w, d) for a house of ours (w = 0: whatever
    length is left). Returns {name: (cx, cy, floor)} and the alley mouths [(y_lo, y_hi)]."""
    fixed = sum(nk.lt_size(n)[0] if isinstance(n, str) else n if not isinstance(n, tuple) else n[1] for n in spec)
    rest = max(0.0, (y1 - y0) - fixed)
    out, alleys, y = {}, [], y0
    out["lt"] = []
    for i, n in enumerate(spec):
        if isinstance(n, str):
            w, d, _ = nk.lt_size(n)
            cx = x_front + (-d / 2 if yaw == EAST else d / 2)
            out[n] = (cx, y + w / 2, lt_house(n, cx, y + w / 2, yaw))
            out["lt"].append((n, x_front, y, y + w, out[n][2]))
            y += w
        elif isinstance(n, tuple):
            w = n[1] or rest
            own_house(x_front, y + w / 2, yaw, w, n[2], detail=2, shop=(i % 2 == 1), tag="row", jetty=P["row_jetty"],
                      storeys=3, roof="gable" if i % 3 else "eaves", dormer=True, sides=(False, False))
            out.setdefault("own", []).append((x_front, y + w / 2, w))
            y += w
        else:
            alleys.append((y, y + n))
            y += n
    return out, alleys


def ring_house(name, deg, r=None):
    """A LanternTown house on The Promise: front on the circle of radius r, facing the fountain."""
    r = r or P["ring_r"]
    w, d, _ = nk.lt_size(name)
    a = math.radians(deg)
    rr = r + d / 2
    x, y = rr * math.cos(a), rr * math.sin(a)
    return (x, y, lt_house(name, x, y, math.atan2(-math.cos(a), math.sin(a))))


def buildings():
    out = {}
    out["west"], out["alleys_w"] = street(P["row_west"], -RX, ROW_Y0, CK0, EAST)
    out["east"], out["alleys_e"] = street(P["row_east"], RX, ROW_Y0, CK0, WEST)
    out["upper_w"], _ = street(P["upper_west"], -RX, CK1, ROW_TOP, EAST)
    out["upper_e"], _ = street(P["upper_east"], RX, CK1, ROW_TOP, WEST)
    for deg, name in P["ring"]:
        if isinstance(name, tuple):
            a = math.radians(deg)
            r = P["ring_r"]
            own_house(r * math.cos(a), r * math.sin(a), math.atan2(-math.cos(a), math.sin(a)), name[1], name[2], detail=2,
                      shop=True, jetty=0.3, storeys=3, sides=(True, True), tag="ring", roof="gable", pitch=1.2,
                      roof_mat=P["roofs"][0], wall=P["walls"][0], back=True)
        else:
            out[(name, deg)] = ring_house(name, deg)
    out["perfume"] = [v for k, v in out.items() if isinstance(k, tuple) and k[0] == "shop_perfume"][0]
    # the alley's north side, outside the stairwells: fronts on y = AL1, facing south
    for sx, name in zip((1, -1), P["alley_north"]):
        w, d, _ = nk.lt_size(name)
        x = sx * (WX + WW + 0.3 + w / 2)
        lt_house(name, x, AL1 + d / 2, SOUTH)
    return out


def check_overlaps():
    for i in range(len(FOOT)):
        hit = overlaps(FOOT[i][1], skip=())
        for j in range(i + 1, len(FOOT)):
            pass
    bad = []
    for i in range(len(FOOT)):
        a = FOOT[i]
        rest = FOOT[:i] + FOOT[i + 1:]
        saved = FOOT[:]
        FOOT[:] = rest
        hit = overlaps(a[1])
        FOOT[:] = saved
        if hit and (hit, a[0]) not in bad:
            bad.append((a[0], hit))
    for a, b in bad:
        print("HUB OVERLAP", a, b)


# ================================================================ 3. CANAL, QUAYS, BRIDGE, STAIRS
def canal():
    x0, x1 = -CANAL_X, CANAL_X
    # the water is the runtime's (docs/water): one generous sheet over a modelled bed, under the quays and gates
    xe = OUTER_X + 2.0
    nk.water([(-xe, QUAY_S - 0.2), (xe, QUAY_S - 0.2), (xe, BANK_S - 0.1), (-xe, BANK_S - 0.1)], WATER, style="canal",
             life="lilies", mesh=False, id="hub_canal")
    # the south retaining wall under the plaza edge, broken by the two stairwells (the bridge passes over it);
    # in the end basins it stands in the water
    for a, b in ((x0 - 3.2, -BASIN_X), (-BASIN_X, -WX - WW), (-WX + WW, WX - WW), (WX + WW, BASIN_X), (BASIN_X, x1 + 3.2)):
        basin = abs((a + b) / 2) > BASIN_X
        hp.retaining_wall((a, QUAY_S), (b, QUAY_S), (BED if basin else QUAY) - 0.6, PLAZA, WALL, P["cut_wall"], face=NORTH)
    # cellar doors along the quay, lit, a lamp bracket between each pair
    xs = [x for x in (-15.5, -7.0, 7.0, 15.5) if abs(abs(x) - WX) > WW + 1.4 and abs(x) > P["bridge_w"] / 2 + 1]
    for x in xs:
        hp.arch_panel((x, QUAY_S + 0.02, QUAY), NORTH, 1.6, 1.5, hp.DOOR, 16)
        nk.torus(0.86, 0.07, (x, QUAY_S + 0.06, QUAY + 1.5), "gold", seg=16, sides=4, rot=(PI / 2, 0, 0), arc=PI)
        hp.wall_lamp(x + 1.6, QUAY_S + 0.05, QUAY + 2.6, NORTH, 0.8)
    # quay face and kerb (returning at the basins), the north ledge's face and kerb (broken by the fall pools)
    nk._wall_seg((-BASIN_X, QUAY_EDGE, 0), (BASIN_X, QUAY_EDGE, 0), 0.3, BED, BED, QUAY - 0.02, QUAY - 0.02, "brick")
    nk.box((2 * BASIN_X, 0.54, 0.18), (0, QUAY_EDGE - 0.1, QUAY - 0.16), TRIM)
    for sx in (-1, 1):
        X = sx * BASIN_X
        nk._wall_seg((X, QUAY_S, 0), (X, QUAY_EDGE, 0), 0.3, BED, BED, QUAY - 0.02, QUAY - 0.02, "brick")
        nk.box((0.54, QUAY_EDGE - QUAY_S, 0.18), (X - sx * 0.1, (QUAY_S + QUAY_EDGE) / 2, QUAY - 0.16), TRIM)
        hp.railing([(X - sx * 0.25, QUAY_S + 0.1, QUAY), (X - sx * 0.25, QUAY_EDGE - 0.1, QUAY)], 1.0)
        nk.prop("lamp", (X - sx * 0.9, QUAY_EDGE - 0.5, QUAY), 0.0, 1.0)
    cuts = sorted([-FALL_X - P["niche_w"] / 2 - 0.3, -FALL_X + P["niche_w"] / 2 + 0.3,
                   FALL_X - P["niche_w"] / 2 - 0.3, FALL_X + P["niche_w"] / 2 + 0.3])
    for a, b in ((x0, cuts[0]), (cuts[1], cuts[2]), (cuts[3], x1)):
        nk._wall_seg((a, LEDGE_S, 0), (b, LEDGE_S, 0), 0.3, BED, BED, QUAY - 0.02, QUAY - 0.02, "brick")
        nk.box((b - a, 0.54, 0.18), ((a + b) / 2, LEDGE_S + 0.1, QUAY - 0.16), TRIM)
    for x in range(-int(BASIN_X) + 2, int(BASIN_X) - 1, 4):            # mooring rings
        nk.torus(0.16, 0.03, (x + 0.5, QUAY_EDGE + 0.06, QUAY - 0.3), "gold", seg=10, sides=4, rot=(PI / 2, 0, 0))
    # the north wall: a lower arcade of recessed lit arches on the ledge, string course, the bank's balustrade; one bay
    # each side is the aedicule of a fall
    spring_n = P["fall_lip"] + 0.6
    for sx in (-1, 1):
        a, b = (sx * ARC_X0, P["cut_n"]), (sx * (CANAL_X - 0.4), P["cut_n"])
        if sx < 0:
            a, b = b, a
        bays = P["arcade_bays"]
        fb = P["fall_bay"] if sx > 0 else bays - 1 - P["fall_bay"]
        hp.arcade(a, b, QUAY, bays, h_low=P["arch_spring"] + P["arch_w"] / 2, w=P["arch_w"], spring=P["arch_spring"],
                  depth=P["arcade_depth"], top=BANK, mat=WALL, skip=[fb], niche=(fb, P["niche_w"], spring_n - QUAY))
        hp.fall_niche(sx * FALL_X, P["cut_n"], P["fall_lip"], WATER, P["fall_w"], P["niche_w"], P["arcade_depth"],
                      spring=spring_n, seed=7 + sx, lit=P["niche_light"])
        hp.vine((sx * FALL_X, P["cut_n"] - 0.15, BANK - 0.3), SOUTH, 1.7)
        nk.prop("lily_pads", (sx * (FALL_X + 3.2), LEDGE_S - 1.5, WATER + 0.01), R.uniform(0, TAU), 1.0)
        # the ledge has no way on: a low rail where it meets the stair pier
        nk.collider_box(sx * (SW + 0.9), (LEDGE_S + P["cut_n"]) / 2, 0.4, P["ledge_w"], z0=QUAY - 0.5, z1=QUAY + 2)
    # water gates at the ends (the canal runs on under the neighbours' walls), the ends closed to full height; the
    # arcade turns the corner as two blind bays either side of each gate, wisteria over the head
    yc = (QUAY_S + LEDGE_S) / 2
    for sx in (-1, 1):
        X = sx * CANAL_X
        gw = min(6.0, LEDGE_S - QUAY_S - 4.6)
        hp.water_gate(X, yc, WATER, EAST if sx > 0 else WEST, w=gw, spring=2.2, h=BANK - WATER + 0.6)
        xe_ = sx * (OUTER_X - RIM)
        nk.box((abs(xe_ - X) + 0.4, BANK_S - P["cut_s"] + 0.6, BANK + 1.2 - BED), ((X + xe_) / 2 + sx * 0.2, (P["cut_s"] + BANK_S) / 2, BED - 0.3),
               WALL)
        nk.collider_box((X + xe_) / 2, (P["cut_s"] + BANK_S) / 2, abs(xe_ - X), BANK_S - P["cut_s"], z0=BED, z1=BANK + 3)
        nk.occluder((X + sx * 1.2, P["cut_s"]), (X + sx * 1.2, BANK_S), BED, BANK)
        face = WEST if sx > 0 else EAST
        for yy in (QUAY_S + 1.15, LEDGE_S + 0.3):
            off = 0.52 if abs(yy - yc) < gw / 2 + 1.6 else 0.02
            hp.arch_panel((X - sx * off, yy, WATER), face, 1.7, 2.4, hp.WALL_DARK, 16)
            nk.tube([Vector((X - sx * (off + 0.04), yy + hx, WATER + 2.4 + hz)) for hx, hz in hp.head(0.95, 16)], 0.08, "gold",
                    sides=4)
        nk.box((0.3, BANK_S - QUAY_S, 0.3), (X - sx * 0.15, (QUAY_S + BANK_S) / 2, QUAY + P["arch_spring"] + P["arch_w"] / 2 + 0.25), "marble")
        for k in range(3):
            hp.vine((X - sx * 0.6, yc + (k - 1) * 3.6, BANK + 0.4), face, 1.6)
        L.pool((X - sx * 2.0, yc, WATER + 2.4), r=5.0, intensity=0.6)
    for x, y, s in ((-24, LEDGE_S - 2, 1.2), (-8.5, QUAY_EDGE + 2.2, 0.9), (9.5, QUAY_EDGE + 1.6, 1.1), (25, QUAY_S + 2.4, 1.0)):
        nk.prop("lily_pads", (x, y, WATER + 0.01), R.uniform(0, TAU), s)
    for x in (-CANAL_X + 1.5, CANAL_X - 2.0):
        nk.prop("reeds", (x, LEDGE_S - 0.6, WATER), 0, 1.1)
    # two canopied lantern barges and two skiffs; a skiff moored in the west basin by the landing steps
    hp.barge(-17.5, (QUAY_EDGE + LEDGE_S) / 2 - 0.6, WATER - 0.18, EAST + 0.05, 8.0, 2.3, "velvet_red")
    hp.barge(19.0, (QUAY_EDGE + LEDGE_S) / 2 + 0.7, WATER - 0.18, WEST - 0.08, 8.0, 2.3, "velvet_red")
    hp.boat(9.5, LEDGE_S - 1.2, WATER, WEST + 0.1, seat="velvet_red", seed=3)
    hp.boat(-(BASIN_X + 3.2), QUAY_S + 2.6, WATER, EAST + 0.03, seat="velvet_red", seed=4)


def stairwells():
    """The two flights from the plaza down to the quay: 4.5 m wide, cheek walls stepping down as balustrades."""
    for sx in (-1, 1):
        x = sx * WX
        # the flight overruns the hole by a cell at each end so the walker never meets an edge with no floor
        hp.stairs((x, QUAY_S + 0.7, QUAY), (x, WELL_HEAD - 0.7, PLAZA), 2 * WW, P["paving"], side=WALL)
        for dx in (-WW - 0.16, WW + 0.16):
            nk._wall_seg((x + dx, WELL_HEAD, 0), (x + dx, QUAY_S, 0), 0.32, QUAY - 0.5, QUAY - 0.5, PLAZA, PLAZA, WALL)
            hp.railing([(x + dx, WELL_HEAD, PLAZA), (x + dx, QUAY_S - 0.2, PLAZA)], 1.0)
            nk.collider_box(x + dx, (WELL_HEAD + QUAY_S) / 2, 0.34, QUAY_S - WELL_HEAD, z0=QUAY - 1, z1=PLAZA + 1.6)
            for k in range(2):                              # lit niches in the well walls
                y = lerp(WELL_HEAD, QUAY_S, 0.35 + 0.35 * k)
                z = lerp(PLAZA, QUAY, 0.35 + 0.35 * k)
                hp.arch_panel((x + dx - math.copysign(0.17, dx), y, z + 0.3), EAST if dx < 0 else WEST, 0.8, 1.1, hp.DOOR, 8, 0.6)
            L.stair_lights((x + dx * 0.9, WELL_HEAD, PLAZA), (x + dx * 0.9, QUAY_S, QUAY), spacing=3.2)


def bridge():
    """The Kissing Bridge: from the plaza (+4) over the quay and the water, nearly level, to the pier at the foot of
    the grand stair. Under the deck it is three-arched: a side arch over the south quay (guests walk under it), the
    main arch over the water, solid piers between; gold archivolts and a warm light under each soffit."""
    hw = P["bridge_w"] / 2
    top = nk.bridge(BRIDGE_A, BRIDGE_B, P["bridge_w"], WALL, hump=P["bridge_hump"], deck_mat=P["paving"], parapet=1.0,
                    parapet_mat=TRIM, spring=BANK + 12.0, segs=24)
    y0, y1 = BRIDGE_A[1], BRIDGE_B[1]
    L_ = y1 - y0
    t_of = lambda y: (y - y0) / L_                                       # noqa: E731
    yq = (QUAY_S + QUAY_EDGE) / 2
    rq = P["bridge_arch"][0]
    ow0 = yq + rq + P["bridge_pier"]
    ow1 = y1 - 0.3
    ops = [(yq, rq, QUAY + P["bridge_arch"][1], QUAY), ((ow0 + ow1) / 2, (ow1 - ow0) / 2, WATER + P["bridge_arch"][2], BED)]

    def lo(y):
        for c, r, zs, fl in ops:
            if abs(y - c) <= r:
                return zs + math.sqrt(max(0.0, r * r - (y - c) ** 2))
        return min(height(0, y), PLAZA) - 0.3 if y < ops[0][0] else BED - 0.3
    n = int(L_ / 0.2)
    for k in range(n):
        ya, yb = y0 + L_ * k / n, y0 + L_ * (k + 1) / n
        la, lb = lo(ya + 1e-4), lo(yb - 1e-4)
        ha, hb = top(t_of(ya)) - 0.45, top(t_of(yb)) - 0.45
        if la >= ha - 0.02 and lb >= hb - 0.02:
            continue
        la, lb = min(la, ha), min(lb, hb)
        for sx in (-1, 1):
            hp.quad_out([(sx * hw, ya, la), (sx * hw, yb, lb), (sx * hw, yb, hb), (sx * hw, ya, ha)], WALL, (sx, 0, 0))
        if any(abs((ya + yb) / 2 - c) < r for c, r, _, _ in ops):
            hp.quad_out([(-hw, ya, la), (hw, ya, la), (hw, yb, lb), (-hw, yb, lb)], WALL, (0, 0, -1))
    for c, r, zs, fl in ops:
        for e, out in ((c - r, (0, 1, 0)), (c + r, (0, -1, 0))):           # jambs
            hp.quad_out([(-hw, e, fl - 0.3), (hw, e, fl - 0.3), (hw, e, zs), (-hw, e, zs)], WALL, out)
        for sx in (-1, 1):                                                  # archivolt, keystone
            nk.tube([Vector((sx * (hw + 0.06), c + hx, zs + hz)) for hx, hz in hp.head(r + 0.12, 20)], 0.09, "gold", sides=5)
            nk.box((0.3, 0.5, 0.6), (sx * (hw + 0.1), c, zs + r - 0.15), TRIM)
        L.pool((0.0, c, zs + r - 0.7), r=max(3.0, r * 1.6), intensity=0.6)
    for sx in (-1, 1):
        for t in (0.02, 0.5, 0.98):                                     # six lantern piers
            y = y0 + L_ * t
            z = top(t)
            nk.box((0.72, 0.72, 1.45), (sx * (hw - 0.1), y, z), TRIM, bevel=0.06)
            nk.box((0.86, 0.86, 0.14), (sx * (hw - 0.1), y, z + 1.45), "gold", bevel=0.03)
            hp.lantern((sx * (hw - 0.1), y, z + 1.6), 1.15)
        nk.tube([(sx * (hw - 0.1), y0 + L_ * k / 24, top(k / 24) + 1.05) for k in range(25)], 0.07, "gold", sides=6)
        for k in range(3):                                              # wisteria over the parapet
            t = 0.25 + 0.25 * k
            hp.vine((sx * (hw + 0.2), y0 + L_ * t, top(t) + 0.95), EAST if sx > 0 else WEST, 1.1)
        nk.collider_box(sx * (hw - 0.25), (y0 + P["cut_s"]) / 2, 0.6, P["cut_s"] - y0, z0=PLAZA - 1.0, z1=PLAZA + 0.45)
        hp.bulbs([(sx * (hw + 0.12), y0 + L_ * k / 30, top(k / 30) - 0.5) for k in range(4, 29)], 0.5, 0.06)
    nk.light((0, y0 + L_ * 0.5, top(0.5) + 2.6), P["warm"], 0.9, 13)
    return top


def grand_stair():
    """The pier at the bridge's end, two flights of N1 + N2 risers with a mid landing, up between the arcade wings
    to the Court gate's apron (+8). The cheeks step down with the flight as balustrades, so it is seen from the
    plaza."""
    zl = P["bridge_land"]
    hw = SW + 0.45
    nk.deck([(-hw, BRIDGE_END - 0.2), (hw, BRIDGE_END - 0.2), (hw, F1_FOOT + 0.05), (-hw, F1_FOOT + 0.05)], zl, P["paving"],
            to_ground=True, side=WALL)
    hp.stairs((0, F1_FOOT, zl), (0, F1_HEAD, Z_MID), P["stair_w"], P["paving"], rise=(Z_MID - zl) / N1, side=WALL)
    nk.deck([(-hw, F1_HEAD - 0.05), (hw, F1_HEAD - 0.05), (hw, F2_FOOT + 0.05), (-hw, F2_FOOT + 0.05)], Z_MID, P["paving"],
            to_ground=True, side=WALL)
    hp.stairs((0, F2_FOOT, Z_MID), (0, STAIR_HEAD, BANK), P["stair_w"], P["paving"], rise=(BANK - Z_MID) / N2, side=WALL)
    for sx in (-1, 1):
        x = sx * (SW + 0.2)
        # outside the bank: the stair stands free over the water: stepped balustrade on a solid cheek
        pts = [(x, BRIDGE_END - 0.1, zl), (x, F1_FOOT, zl), (x, F1_HEAD, Z_MID), (x, F2_FOOT, Z_MID), (x, STAIR_HEAD, BANK)]
        hp.railing(pts[:3], 1.05)
        nk._wall_seg((x, BRIDGE_END - 0.2, 0), (x, P["cut_n"], 0), 0.4, BED, BED, zl, lerp(zl, Z_MID, (P["cut_n"] - F1_FOOT) / (F1_HEAD - F1_FOOT)), WALL)
        # inside the bank: retaining walls up to +8 with the bank's balustrade on top
        nk._wall_seg((x + sx * 0.05, P["cut_n"], 0), (x + sx * 0.05, STAIR_HEAD, 0), 0.5, zl, zl, BANK + 0.04, BANK + 0.04, WALL)   # coping 4 cm over the bank, not in its plane
        hp.railing([(x, F1_HEAD, Z_MID), (x, F2_FOOT, Z_MID)], 1.0)
        nk.collider_box(x, (P["cut_n"] + STAIR_HEAD) / 2, 0.5, STAIR_HEAD - P["cut_n"], z0=zl - 1, z1=Z_MID + 1.0)
        nk.collider_box(x, (F2_FOOT + STAIR_HEAD) / 2, 0.5, STAIR_HEAD - F2_FOOT, z0=Z_MID - 0.5, z1=BANK + 0.2)
        # lantern piers at the foot, the landing and the head
        hp.pier(x, BRIDGE_END - 0.05, zl, 1.4, 0.8, TRIM, lamp=1.1)
        hp.pier(x, F1_HEAD - 0.2, Z_MID, 1.4, 0.8, TRIM, lamp=1.1)
        hp.pier(x, F2_FOOT + 0.2, Z_MID, 1.4, 0.8, TRIM, lamp=1.1)
        hp.pier(x + sx * 0.3, STAIR_HEAD + 0.3, BANK, 1.4, 0.9, TRIM, lamp=1.2)
        L.stair_lights((x - sx * 0.3, F1_FOOT, zl), (x - sx * 0.3, F1_HEAD, Z_MID), spacing=2.8, height=1.2)
        L.stair_lights((x - sx * 0.3, F2_FOOT, Z_MID), (x - sx * 0.3, STAIR_HEAD, BANK), spacing=2.8, height=1.2)
    nk.light((0, (F1_HEAD + F2_FOOT) / 2, Z_MID + 2.8), P["warm"], 0.9, 12)


def terrace_walls(x0, x1, y0, y1, z):
    """nk.terrace is a solid block drawn down to the ground, but the ground under it is still a walk surface: guests
    walked into the block through its faces. A thin collider inside each face, from the ground up to 0.4 m under
    the top: it stops bodies below the top (world.js: blocked while feet + 0.35 <= z1) and lets the ones on the top, and
    those arriving up a flight at the top step, pass."""
    t = 0.3
    for cx, cy, sx, sy in (((x0 + x1) / 2, y0 + t / 2, x1 - x0, t), ((x0 + x1) / 2, y1 - t / 2, x1 - x0, t),
                           (x0 + t / 2, (y0 + y1) / 2, t, y1 - y0), (x1 - t / 2, (y0 + y1) / 2, t, y1 - y0)):
        nk.collider_box(cx, cy, sx, sy, 0.0, z1=z - 0.4)


def bank():
    """The north bank (+8): a balustrade over the canal, the Court gate in the middle, the Rose Walk (west) and the
    Belvedere (east) reached by stairs."""
    yb = BANK_S + 0.2
    for sx in (-1, 1):
        hp.railing([(sx * (SW + 0.5), yb, BANK), (sx * (OUTER_X - RIM - 0.5), yb, BANK)], 1.05)
    ty0, ty1 = BANK_S + 3.4, NORTH_Y - RIM - 0.2
    ym = (ty0 + ty1) / 2
    xo = OUTER_X - RIM - 0.2
    for sx, z, name in ((1, P["belvedere"], "belv"), (-1, P["rose"], "rose")):
        n = int(round((z - BANK) / 0.17))
        run = n * 0.34
        xi = xo - 12.6
        nk.terrace(min(sx * xi, sx * xo), max(sx * xi, sx * xo), ty0, ty1, z, P["paving"], side=WALL)
        terrace_walls(min(sx * xi, sx * xo), max(sx * xi, sx * xo), ty0, ty1, z)
        hp.stairs((sx * (xi - run), ym, BANK), (sx * xi, ym, z), 3.0, P["paving"], side=WALL, cheek=WALL, cheek_h=0.9)
        hp.railing([(sx * xi, ty0, z), (sx * xo, ty0, z)], 1.05)
        hp.railing([(sx * xi, ty0, z), (sx * xi, ym - 1.7, z)], 1.05)
        hp.railing([(sx * xi, ym + 1.7, z), (sx * xi, ty1, z)], 1.05)
        if name == "belv":
            rotunda(sx * (xo - 3.2), ym, z, r=1.8)
            BANKPTS["belv"] = (sx * (xi + 1.4), ty0 + 0.8, z)
        else:
            for k in range(4):
                nk.put("rose_arch", sx * (xi + 1.6 + k * 2.9), ym, EAST, 1.1, solid=False)
            L.festoon((sx * (xi + 0.8), ym, z + 3.6), (sx * (xo - 1.0), ym, z + 3.6), sag=0.6, spacing=0.45, pattern="twinkle")
        BANKPTS[name + "_stair"] = (sx * (xi - run - 1.0), ym)
        BANKPTS[name + "_top"] = (sx * (xi + 2.0), ym)
        BANKPTS[name + "_far"] = (sx * (xo - (5.8 if name == "belv" else 2.0)), ym)


BANKPTS = {}


def rotunda(x, y, z, r=2.7, n=8, h=3.4):
    """A small gilded rotunda: eight columns, an entablature ring and a gold dome."""
    nk.cyl(r + 0.5, 0.25, (x, y, z), TRIM, seg=24)
    for k in range(n):
        a = k / n * TAU + PI / n
        cx, cy = x + r * math.cos(a), y + r * math.sin(a)
        nk.cyl(0.2, h, (cx, cy, z + 0.25), TRIM, seg=8)
        nk.cyl(0.28, 0.2, (cx, cy, z + 0.25), "gold", seg=8)
        nk.collider_circle(cx, cy, 0.25, z0=z - 0.5, z1=z + 3)
    nk.cyl(r + 0.35, 0.55, (x, y, z + 0.25 + h), TRIM, seg=24)
    nk.torus(r + 0.36, 0.06, (x, y, z + 0.6 + h), "gold", seg=32, sides=4)
    nk.lathe([(r + 0.2, 0), (r * 0.95, 0.9), (r * 0.7, 1.7), (r * 0.35, 2.2), (0.05, 2.45)], (x, y, z + 0.8 + h), "gold", seg=20)
    nk.cyl(0.06, 0.8, (x, y, z + 3.2 + h), "gold", seg=5)
    hp.star((x, y, z + 4.3 + h), PI / 4, 0.35, "neon_gold", 0.07)
    L.bulbs_ring((x, y, z + 0.75 + h), r + 0.4, spacing=0.5)
    nk.light((x, y, z + h - 0.4), P["warm"], 1.0, 11)


# ================================================================ 4. RIM, GATES, GARDEN TERRACES
def rim():
    """The hub closes all its own borders: crenellated park walls with round turrets, a named arch at every portal
    and the gilded gatehouse in the south wall. Runs are derived from park.ZONES and park.PORTALS."""
    H = P["rim_h"]
    xi, xo, ys, yn, yk = INNER_X - RIM, OUTER_X - RIM, SOUTH_Y + RIM, NORTH_Y - RIM, NECK_Y - RIM
    # the five land gates on our borders (asset_gate, two-faced, our style on our side), the neighbour's name on ours.
    # Built first: the rim wall ends at the centre of each gate's flank tower (inside it), not in the gate's own
    # wall body, whose faces would lie in the same planes as the rim's (z-fight on every gate flank).
    names = {"revue_gate": "The Velvet Revue", "lagoon_gate": "Siren's Lagoon", "hexwood_gate": "Hexwood Carnival",
             "circuit_gate": "Velvet Circuit", "court_gate": "The Gilded Court"}
    for pid, name in names.items():
        GATES[pid] = hp.land_gate(pid, "hub", name, stone=P["gate_stone"], stone_b=None, **P["land_gate"])   # our stone on our face only
    def tower_gap(pid):
        g = GATES[pid]
        half = max(max(abs(q[0] - PORT[pid]["x"]), abs(q[1] - PORT[pid]["y"])) for q in g["footprint"])   # outer edge of the flank
        return half - g["params"]["flank_r"]
    gap = lambda p: tower_gap(next(k for k, v in PORT.items() if v is p))
    rv, hx, ct = PORT["revue_gate"], PORT["hexwood_gate"], COURT
    cut_lo, cut_hi = P["cut_s"] - 0.4, BANK_S + 0.4                  # the canal's end blocks close the wall here
    runs = [[(-xi, ys), (-xi, rv["y"] - gap(rv))],
            [(-xi, rv["y"] + gap(rv)), (-xi, yk), (-xo, yk), (-xo, hx["y"] - gap(hx))],
            [(-xo, hx["y"] + gap(hx)), (-xo, cut_lo)],
            [(-xo, cut_hi), (-xo, yn), (ct["x"] - gap(ct), yn)]]
    # the gilded gatehouse (spawn stands just inside it): asset_gate "main", both faces, full detail
    GATE.update(hp.gate_main(0.0, GATE_IN, depth=P["gate_depth"], half=P["gate_half"], h=P["gate_h"], portal=7.0, apex=9.0,
                             tower_r=P["gate_tower"][0], roof_h=P["gate_tower"][1], roof_color=P["gate_tower"][2],
                             stone=P["gate_stone"]))
    yo = GATE_IN - P["gate_depth"]                                   # a flag sill bridging the slot at the outer threshold
    nk.box((P["gate_sill"][0], P["gate_sill"][1], 0.6), (0.0, yo + 0.15, -0.58), P["flag_lane"])
    gate_x = max(abs(q[0]) for q in GATE["footprint"]) - 0.6 if "footprint" in GATE else P["gate_half"] + 4.7
    runs.append([(-xi, ys), (-gate_x, ys)])
    for pts in runs:
        for sx in (-1, 1):
            Q = [(sx * x, y) for x, y in pts]
            nk.wall(Q, H, WALL, P["rim_thick"], cap=TRIM, step=4)
            for a, b in zip(Q, Q[1:]):
                n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 8))
                for k in range(n):
                    p = (lerp(a[0], b[0], k / n), lerp(a[1], b[1], k / n))
                    q = (lerp(a[0], b[0], (k + 1) / n), lerp(a[1], b[1], (k + 1) / n))
                    za, zb = nk.ground(*p), nk.ground(*q)
                    hp.crenels(p, q, 0, h=0.85, mat=WALL, cap=TRIM, step=1.8, thick=P["rim_thick"] - 0.06,
                               zb=lambda t, za=za, zb=zb: lerp(za, zb, t) + H + 0.12)
    # the canal ends: the end blocks carry merlons too
    for sx in (-1, 1):
        hp.crenels((sx * xo, cut_lo), (sx * xo, cut_hi), BANK + 0.9, h=0.85, mat=WALL, cap=TRIM, step=1.8, thick=0.74)
    # corner turrets
    for sx in (-1, 1):
        for x, y in ((xi, ys), (xi, yk), (xo, yk), (xo, yn)):
            hp.tower(sx * x, y, nk.ground(sx * x, y), 1.9, H + 2.6, 4.6, windows=1, seg=12)
    nk.light((0, GATE_IN + 3.0, 7.5), "#ffb86a", 1.3, 18)
    nk.occluder((-12, GATE_IN - 3.2), (12, GATE_IN - 3.2), -1, 12)
    # the gate's outer face: lit, a cobbled apron with lamps, cypresses and rock beyond the park wall
    yo = GATE_IN - P["gate_depth"]
    for sx in (-1, 1):
        nk.light((sx * 4.5, yo - 4.0, 4.5), "#ffb86a", 1.1, 16)
    nk.add([(-14, yo - 13, -0.02), (14, yo - 13, -0.02), (14, yo + 0.4, -0.02), (-14, yo + 0.4, -0.02)], [[0, 1, 2, 3]], P["street"])
    nk.add([(-3.2, yo - 13, 0.0), (3.2, yo - 13, 0.0), (3.2, yo + 0.4, 0.0), (-3.2, yo + 0.4, 0.0)], [[0, 1, 2, 3]], P["paving"])
    for sx in (-1, 1):
        nk.add([(sx * 3.2, yo - 13, 0.01), (sx * 3.5, yo - 13, 0.01), (sx * 3.5, yo + 0.4, 0.01), (sx * 3.2, yo + 0.4, 0.01)][::sx],
               [[0, 1, 2, 3]], TRIM)
        for k, y in enumerate((yo - 2.5, yo - 7.0, yo - 11.5)):
            nk.prop("lamp_double" if k == 0 else "lamp", (sx * 5.2, y, 0.0), 0.0, 1.0)
            hp.cypress(sx * (8.5 + 1.5 * k), y - 1.0, 0.0, 6.0 + R.uniform(-0.6, 0.8), 0.7, collide=False)
        for k, (cx, ch) in enumerate(P["gate_crags"]):             # three faceted crags a side, the sheet's foreground rock
            hp.outcrop(sx * cx, yo - 7.5 - k * 0.8, -0.6, ch * 1.4, ch, seed=3 + sx + 5 * k, peaks=1 + (k == 0),
                       lod=0 if k == 0 else 1, boulders=2)
        for k in range(4):                         # cypresses on the rocks, not spruces
            hp.cypress(sx * (17 + k * 3.4), yo - 4 - R.uniform(0, 6), -0.2, R.uniform(6.5, 8.5), 0.8, collide=False)
        # six lamps at the wall foot each side, and lanterns on the wall's outer face between them
        for k in range(6):
            x = sx * (gate_x + 1.6 + k * (xi - gate_x - 2.0) / 5)
            nk.prop("lamp", (x, ys - 1.1, 0.0), 0.0, 0.9)
            if k < 5:
                hp.wall_lamp(x + sx * (xi - gate_x - 2.0) / 10, ys - RIM - 0.05, 3.6, SOUTH, 0.8)
    # wisteria spilling over the south wall each side of the gate (inside and out)
    for sx in (-1, 1):
        for k in range(2):
            x = sx * (gate_x + 2.0 + 5.0 * k)
            hp.vine((x, ys + 0.5, H - 0.2), NORTH, 1.7)
            hp.vine((x + sx * 2.2, ys - 0.5, H - 0.2), SOUTH, 1.7)


GATE, GATES = {}, {}


def gardens_terraces():
    """The raised gardens behind the Row, each on two levels joined by a flight; an alley stair climbs to each from
    the Row through an arched mouth, and a stair climbs to each from the arrival court."""
    for sx, lv, alleys, name in ((-1, HU, BLD["alleys_w"], "hush"), (1, LA, BLD["alleys_e"], "lantern")):
        xi, xo = GARDEN_IN, INNER_X - RIM - 0.4
        x0, x1 = min(sx * xi, sx * xo), max(sx * xi, sx * xo)
        y_lo0, y_split, y_hi1 = ROW_Y0, (ROW_Y0 + CK0 - 7.5) / 2, CK0 - 7.5
        nk.terrace(x0, x1, y_lo0, y_split, lv[0], P["street"], side=WALL)
        nk.terrace(x0, x1, y_split, y_hi1, lv[1], P["street"], side=WALL)
        terrace_walls(x0, x1, y_lo0, y_split, lv[0])
        terrace_walls(x0, x1, y_split, y_hi1, lv[1])
        # the flight between the levels, against the rim
        xs = sx * (xo - 2.2)
        n = int(round((lv[1] - lv[0]) / 0.17))
        hp.stairs((xs, y_split - n * 0.36, lv[0]), (xs, y_split, lv[1]), 3.0, P["paving"], side=WALL, cheek=WALL, cheek_h=0.9)
        hp.railing([(x0 if sx > 0 else x1, y_split, lv[1]), (xs - sx * 1.7, y_split, lv[1])], 1.0)
        # the alley stair from the Row up to whichever level the alley meets
        ya0, ya1 = alleys[0]
        ya = (ya0 + ya1) / 2
        lvl = lv[0] if ya < y_split else lv[1]
        g = nk.ground(sx * (RX + 0.3), ya)
        n = int(round((lvl - g) / 0.17))
        xa = sx * (RX + 0.3 + n * 0.36)
        hp.stairs((sx * (RX + 0.3), ya, g), (xa, ya, lvl), ya1 - ya0 - 0.2, P["paving"], side=WALL)
        nk.deck([(min(xa, sx * xi), ya0 + 0.1), (max(xa, sx * xi), ya0 + 0.1), (max(xa, sx * xi), ya1 - 0.1),
                 (min(xa, sx * xi), ya1 - 0.1)], lvl, P["paving"], to_ground=True, side=WALL)
        # the ground under that block is still a walk surface (like the terraces'): close its faces to bodies below the top
        terrace_walls(min(xa, sx * xi), max(xa, sx * xi), ya0 + 0.1, ya1 - 0.1, lvl)
        GARDEN[name] = dict(lv=lv, x0=x0, x1=x1, y0=y_lo0, ys=y_split, y1=y_hi1, ya=ya, xa=xa, xs=xs, lvl=lvl, g=g)
        # the stair from the arrival court
        n = int(round(lv[0] / 0.17))
        xc = sx * (xi + 3.0)
        hp.stairs((xc, ROW_Y0 - n * 0.36, ARRIVAL), (xc, ROW_Y0, lv[0]), 3.0, P["paving"], side=WALL, cheek=WALL, cheek_h=0.9)
        GARDEN[name]["xc"] = xc
        GARDEN[name]["yc"] = ROW_Y0 - n * 0.36
        # the flight's inner cheek frames the spawn view: two lanterns on it
        for t in (0.3, 0.75):
            y = lerp(ROW_Y0 - n * 0.36, ROW_Y0, t)
            hp.wall_lamp(xc - sx * 1.72, y, lerp(ARRIVAL, lv[0], t) + 2.2, WEST if sx > 0 else EAST, 0.75)
        # parapets on the open edges
        hp.railing([(x0, ROW_Y0, lv[0]), (xc - 1.7, ROW_Y0, lv[0])] if sx > 0 else [(xc + 1.7, ROW_Y0, lv[0]), (x1, ROW_Y0, lv[0])], 1.0)
        hp.railing([(xc + 1.7, ROW_Y0, lv[0]), (x1, ROW_Y0, lv[0])] if sx > 0 else [(x0, ROW_Y0, lv[0]), (xc - 1.7, ROW_Y0, lv[0])], 1.0)
        # the terraces' south faces over the arrival court: lit cellar arches and lamps
        for k in range(2):
            x = sx * (xi + 1.2 + k * 5.0)
            if abs(x - xc) < 2.4:
                x += sx * 2.6
            hp.arch_panel((x, ROW_Y0 - 0.02, ARRIVAL), SOUTH, 1.5, 1.4, hp.DOOR, 8, 0.6)
            hp.wall_lamp(x + 1.2, ROW_Y0 - 0.02, 2.8, SOUTH, 0.75)


GARDEN = {}


# ================================================================ 5. THE HUB'S OWN HOUSES (back rows, corners, infill)
def fill_block(x0, x1, y0, y1, face, detail=0, along=None, seed_tag="back"):
    """Stand a row of the hub's own houses in a rectangle, fronts on the side `face` looks out of (yaw), widths from
    P["back_w"], skipping any that would overlap a house already placed. along = "x" or "y" (default: the long side)."""
    f = hp.facing(face)
    horiz = abs(f.y) > 0.5                       # fronts on a north or south edge: the row runs along x
    if horiz:
        y_front = y0 if f.y < 0 else y1
        d = y1 - y0
        pos, end = x0, x1
    else:
        x_front = x0 if f.x < 0 else x1
        d = x1 - x0
        pos, end = y0, y1
    n = 0
    while end - pos >= P["back_w"][0] - 0.01:
        w = min(end - pos, RH.uniform(*P["back_w"]))
        if end - pos - w < P["back_w"][0]:
            w = end - pos
        c = pos + w / 2
        x, y = (c, y_front) if horiz else (x_front, c)
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(face, 4, "Z")
        for dd in (min(d, 11.0), min(d, 11.0) * 0.75, min(d, 11.0) * 0.55):
            if dd < 3.5:
                break
            corners = [M @ Vector((sx * (w / 2 - 0.05), sy, 0)) for sx, sy in ((-1, 0.05), (1, 0.05), (1, dd + 0.6), (-1, dd + 0.6))]
            if not overlaps(corners):
                own_house(x, y, face, w - 0.1, dd - 0.1, detail=detail, tag=seed_tag, smoke=(n % 3 == 0))
                n += 1
                break
        pos += w


CLOCK = (WX - WW - 2.6, AL1 + 2.4, math.atan2(-(WX - WW - 2.6), AL1 + 2.4), 4.2)   # x, y, yaw (dial to the fountain), side


def own_houses():
    xi, xo, yk = INNER_X - RIM - 0.4, OUTER_X - RIM - 0.4, NECK_Y - RIM
    for sx in (-1, 1):
        face_out = EAST if sx < 0 else WEST
        # Cross Keys, south side: fronts on CK0 facing north, from the Row houses' backs to the rim
        back_x = RX + max(nk.lt_size(n)[1] if isinstance(n, str) else (n[2] if isinstance(n, tuple) else 0)
                          for n in (P["row_west"] if sx < 0 else P["row_east"])) + 0.3
        a, b = sorted((sx * back_x, sx * xi))
        fill_block(a, b, CK0 - 7.5, CK0, NORTH, detail=2, seed_tag="ck_s")
        # Cross Keys, north side: fronts on CK1 facing south, back to the neck
        ub = RX + max(nk.lt_size(n)[1] if isinstance(n, str) else n[2] for n in (P["upper_west"] if sx < 0 else P["upper_east"])) + 0.3
        a, b = sorted((sx * ub, sx * xi))
        fill_block(a, b, CK1, CK1 + 7.0, SOUTH, detail=2, seed_tag="ck_n")
        a, b = sorted((sx * ub, sx * xi))
        fill_block(a, b, CK1 + 7.0, yk - 0.2, NORTH, detail=0, seed_tag="back")
        # the quadrant behind the plaza ring, between the neck and the alley: roofs behind roofs
        a, b = sorted((sx * (RX + 9.0), sx * xo))
        fill_block(a, b, yk + 0.4, AL0 - 9.0, NORTH, detail=0, seed_tag="back")
        fill_block(a, b, yk + 0.4, yk + 5.6, SOUTH, detail=0, seed_tag="back")
        a, b = sorted((sx * (RX + 0.4), sx * (RX + 16.0)))
        fill_block(a, b, ROW_TOP - 5.2, ROW_TOP + 1.0, SOUTH, detail=0, seed_tag="back")
        a, b = sorted((sx * (P["ring_r"] + 6.0), sx * xo))
        fill_block(a, b, AL0 - 9.0, AL0, NORTH, detail=2, seed_tag="alley_s")
        # the north-west/north-east corner between the plaza and the stairwell: one house facing the fountain
        if sx < 0:
            cx, cy = sx * (WX - WW - 3.2), AL1 + 3.2
            own_house(cx, cy, math.atan2(-cx, cy), 5.0, 4.0, detail=2, tag="corner", back=True, shop=True)
        else:                       # a narrow house butting against the clock tower's west side, fronts in line
            G = hp.frame(CLOCK[0], CLOCK[1], 0.0, CLOCK[2])
            p = G(-(CLOCK[3] / 2 + 2.0), -CLOCK[3] / 2)
            own_house(p.x, p.y, CLOCK[2], 4.0, 3.0, detail=2, tag="tower", storeys=2, roof="eaves", sides=(True, False),
                      back=True)
        # past the alley's LanternTown house to the rim
        w_lt = nk.lt_size(P["alley_north"][0 if sx > 0 else 1])[0]
        xa = WX + WW + 0.3 + w_lt + 0.2
        if xo - xa > 3.5:
            own_house(sx * (xa + xo) / 2, AL1, SOUTH, xo - xa, P["cut_s"] - AL1 - 0.3, detail=2, tag="alley_n")
        # the gardens' flanks: two-storey houses on the inner edge of the lower level, doors to the walk by the rim
        gd = GARDEN["hush" if sx < 0 else "lantern"]
        for yf, wf in P["garden_flank"]:
            own_house(sx * (GARDEN_IN + P["garden_flank_d"]), yf + wf / 2, WEST if sx < 0 else EAST, wf - 0.1,
                      P["garden_flank_d"] - 0.1, detail=2, tag="flank", z=gd["lv"][0], storeys=2, sides=(True, True),
                      back=True, roof="gable", jetty=0.3)
        # the gardens: a house on each upper terrace, against the rim
        gname = "hush" if sx < 0 else "lantern"
        gd = GARDEN[gname]
        own_house(sx * (xi - P["garden_house"][0] / 2 - 0.2), gd["y1"] - P["garden_house"][1] - 0.8, SOUTH, P["garden_house"][0], P["garden_house"][1],
                  detail=2, tag="garden", z=gd["lv"][1], storeys=2, sides=(True, True), roof="eaves", dormer=True)
    # alley mouths on the Row: an oversailing room on an arch between the houses
    for sx, alleys in ((-1, BLD["alleys_w"]), (1, BLD["alleys_e"])):
        for ya0, ya1 in alleys:
            ya = (ya0 + ya1) / 2
            g = nk.ground(sx * RX, ya)
            OWN.append((sx * RX, ya, EAST if sx < 0 else WEST, ya1 - ya0 + 0.3, 4.0,
                        dict(storeys=1, sh=3.2, roof="eaves", pitch=1.0, roof_mat="rooftile_terracotta", wall="plaster__w0", jetty=0.0,
                             win=1, detail=1, z=g + 4.3, collide=False, occlude=False, chimney=False, base="plaster__w0",
                             plinth=False)))
            hp.arched_wall((sx * (RX + 0.3), ya0 - 0.1), (sx * (RX + 0.3), ya1 + 0.1), g - 0.3, 4.6, 0.6,
                           [((ya1 - ya0 + 0.2) / 2, ya1 - ya0 - 0.2, 3.6)], "plaster__w0", soffit=TRIM, trim="gold", collide=False)
            hp.wall_lamp(sx * (RX - 0.05), ya0 - 0.35, g + 3.0, EAST if sx < 0 else WEST, 0.7)


DOORS = []   # street doors (x, y) of the Row: kerb furniture keeps clear of their stoops


def build_own():
    for x, y, yaw, w, d, o in OWN:
        o = dict(o)
        o.pop("plinth", None)
        tag = o.pop("tag", "own")
        r = hp.townhouse(x, y, yaw, w, d, **o)
        if tag == "row":
            lx = -w / 2 + 0.95 if o.get("shop") else w * 0.22
            DOORS.append((x + lx * math.cos(yaw), y + lx * math.sin(yaw)))
        if o.get("detail", 2) >= 2 and o.get("shop"):
            f = hp.facing(yaw)
            z = r["floor"] + 0.25 + 3.15
            lx = 0.75
            hp.awning(x + f.x * 0.3 + math.cos(yaw) * lx, y + f.y * 0.3 + math.sin(yaw) * lx, z, yaw,
                      max(1.6, min(3.4, w - 2.1)), 0.85, 0.6, ("velvet_red", "cloth_white"))


# ================================================================ 6. SET PIECES (from the old hub)
FOUNTAIN_REMAP = {"neon_pink": "neon_gold", "neon_violet": "neon_gold", "velvet_pink": "velvet_red",
                  "window_violet": "window_warm"}


def legacy_pieces(B):
    cap = nk.capture("legacy/build_hub.py")
    skip = ("PROP", "BUILDING", "SPAWN", "PATH", "FIREWORK", "PHOTO", "SHOW", "STAGE")
    n0 = len(nk._manifest)
    # the fountain, the statue of the Promise and the wishing bowl: magenta strips turned gold
    add0 = nk.add

    def add_gold(verts, faces, mat, group=None, *a, **k):
        if mat == "waterfall" or mat.endswith("_foam"):
            return None                                  # the runtime draws falling water from the FOUNTAIN mark
        if mat == "water" and verts and math.hypot(sum(v[0] for v in verts) / len(verts),
                                                   sum(v[1] for v in verts) / len(verts)) < 7.6:
            return None                                  # the fountain's basin and bowls: the mark fills them
        if group is None:
            mat = FOUNTAIN_REMAP.get(mat, mat)
        return add0(verts, faces, mat, group, *a, **k)
    nk.add = add_gold
    n_em = len(nk._manifest)
    try:
        cap.take((0, 0, 10.6), (0, 0, PLAZA), skip_kinds=skip)
    finally:
        nk.add = add0
    nk._manifest[n_em:] = [m for m in nk._manifest[n_em:] if not (m["kind"] == "EMITTER" and m["id"] in ("fountain", "mist"))]
    f = P["fountain"]
    nk.fountain((0.0, 0.0, PLAZA + f["z"]), f["r"], tiers=f["tiers"], jets=f["jets"], jet_r=f["jet_r"], jet_h=f["jet_h"],
                spout=f["spout"], style="fountain", glow=1.1, seed=P["seed"], id="hub_promise")
    for a in (PI * 0.25, PI * 1.25):
        nk.light((4.6 * math.cos(a), 4.6 * math.sin(a), PLAZA + 1.0), "#ffc06a", 0.8, 9)
    # the two shops: fascia, counter and SHOP mark, re-seated on their houses (same facing as before)
    cx, cy, cz = B["west"]["shop_keepsakes"]
    cap.take((-31, -18.2, -117, -109), (cx + 25.5, cy + 113, cz), skip_kinds=skip, colliders=False)
    cx, cy, cz = B["east"]["shop_corner_curios"]
    cap.take((17.6, 32, -119.5, -106.5), (cx - 26.0, cy + 113, cz), skip_kinds=skip, colliders=False)
    # stalls, turned to face the street they now stand on
    px, py, _ = B["perfume"]
    a = math.atan2(py, px)
    ls = ((P["plaza_r"] - 0.9) * math.cos(a), (P["plaza_r"] - 0.9) * math.sin(a))
    yst = ROW_Y0 - 3.0
    for old, new, face in (((-15.5, -128), (-10.4, yst), EAST), ((15.5, -127), (10.4, yst), WEST),
                           ((14.0, -100), ls, math.atan2(-ls[0], ls[1]) + PI)):
        yaw0 = [m["yaw"] for m in cap.marks("STALL") if abs(m["pos"][0] - old[0]) < 3.5 and abs(-m["pos"][2] - old[1]) < 3.5][0]
        cap.take((old[0], old[1], 3.4), (new[0] - old[0], new[1] - old[1], nk.ground(*new)), yaw=face - yaw0, skip_kinds=skip)
    # the passport lectern and the fingerpost in the arrival court; the menu stand at the cafe; the poster column
    cap.take((6.6, -130.5, 1.4), (1.2, 37.2, 0), skip_kinds=skip)
    cap.take((-6.8, -128, 2.3), (-1.0, 35.2, 0), skip_kinds=skip)
    yc = B["upper_w"]["cafe_gallery_default"][1]
    cap.take((18.6, -122, 1.3), (-(RX - 0.55) - 18.6 - 0.0, yc + 122, PLAZA), yaw=PI / 2, skip_kinds=skip)
    cap.take((-13.5, -101, 1.4), (21.0, 56.4, PLAZA), yaw=-PI / 2, skip_kinds=skip)
    # plain names only on signs: drop the old slogans, turn the arrows to the new geography
    fix = {"←  Hexwood Carnival": "↖  Hexwood Carnival", "Velvet Circuit  →": "Velvet Circuit  ↗"}
    keep = []
    for i, m in enumerate(nk._manifest):
        if i >= n0 and m["kind"] == "SIGN" and m["id"].isupper():
            continue
        if m["kind"] == "SIGN" and m["id"] in fix:
            m["id"] = fix[m["id"]]
        if i >= n0 and m["kind"] == "SIGN":
            m["props"]["sub"] = ""
        keep.append(m)
    nk._manifest[:] = keep
    left = cap.rescue(("SHOP", "STALL", "GAME", "STAMP"))
    nk.reground(kinds=("SHOP", "STALL", "GAME", "STAMP"))
    if left:
        print("HUB rescued", left)


# ================================================================ 7. NEW SET PIECES
def set_pieces():
    # the clock tower at the plaza's north-east corner, rising out of the houses, its dial toward the fountain
    tx, ty, tyaw, tw = CLOCK
    hp.clock_tower(tx, ty, PLAZA, tw, 15.0, tyaw)
    nk.light((tx - 2.6, ty - 2.6, PLAZA + 4.0), P["warm"], 0.8, 11)
    # billboards: key art on the arrival court's west wall, Astraea on the bank by the Court gate
    xw = -(INNER_X - RIM - 0.45)
    nk.billboard("key_art", (xw, (GATE_IN + ROW_Y0) / 2 + 1.5, 3.4), EAST, 7.2, 4.0)
    nk.box((0.3, 7.6, 4.4), (xw - 0.1, (GATE_IN + ROW_Y0) / 2 + 1.5, 1.2), "gold", bevel=0.05)
    nk.billboard("poster_astraea", (-10.2, NORTH_Y - RIM - 0.55, BANK + 2.6), SOUTH, 2.2, 3.0)
    nk.box((2.6, 0.25, 3.4), (-10.2, NORTH_Y - RIM - 0.35, BANK + 1.0), "gold", bevel=0.04)
    # garden fountains in the arrival court and in the two raised gardens
    hp.fountain_basin(15.0, GATE_IN + 3.4, ARRIVAL, 2.1)
    for name in ("hush", "lantern"):
        g = GARDEN[name]
        sx = 1 if g["x0"] > 0 else -1
        hp.fountain_basin((g["x0"] + g["x1"]) / 2 + sx * 1.0, (g["ys"] + g["y1"]) / 2 - 1.5, g["lv"][1], 1.5)


# ================================================================ 8. DRESSING
def garlands():
    """Strings of bulbs, all BULBS marks (nklight: one draw call for the land). Zigzags cross the lower Row only;
    further north two straight strings run along the kerbs, so from the spawn the axis is open sky from the Court
    gate's crest up to the castle."""
    warm = "#ffcf7a"
    y, side = P["garland_zig"][0], 1
    while y < P["garland_zig"][1]:
        z = park.base(0, y) + P["garland_h"]
        L.festoon((-(RX - 0.3) * side, y, z), ((RX - 0.3) * side, y + P["garland_step"], z + 0.2), sag=0.9, spacing=0.5,
                  color=warm, pattern="twinkle", seed=int(y))
        y += P["garland_step"]
        side = -side
    for sx in (-1, 1):
        for a, b in ((P["garland_zig"][1], CK0 - 0.6), (CK1 + 0.6, ROW_TOP - 0.5)):
            pts, yy = [], a
            while yy < b + 0.01:
                pts.append((sx * P["kerb_string"], yy, nk.ground(sx * P["kerb_string"], yy) + 5.2))
                yy += P["lamp_step"]
            if len(pts) > 1:
                L.festoons(pts, sag=0.35, spacing=0.5, color=warm, pattern="steady")
    # Cross Keys: strings across to the gates; the alleys to Hexwood and the Circuit
    for sx in (-1, 1):
        for y in (CK0 + 1.7, (CK0 + CK1) / 2, CK1 - 1.7):
            L.festoon((sx * (RX + 1.5), y, PLAZA + 7.0), (sx * (INNER_X - 2.5), y, PLAZA + 7.0), sag=1.2, color=warm,
                      pattern="alternate")
        for y in (AL0 + 1.0, AL1 - 1.0):
            L.festoon((sx * (P["ring_r"] + 1.0), y, PLAZA + 6.6), (sx * (OUTER_X - 1.5), y, PLAZA + 6.6), sag=1.0,
                      color=warm, pattern="alternate")
    # The Promise: festoons from lamp to lamp round the ring
    pr = P["plaza_r"] - 0.5
    pts = [(pr * math.cos(math.radians(d)), pr * math.sin(math.radians(d)), PLAZA + 4.6) for d in range(0, 361, P["festoon_step"])]
    L.festoons(pts, sag=0.7, spacing=0.55, color=warm, pattern="twinkle")
    # the quay: a low string along the wall, reflected in the water; along the arcade's crown
    for sx in (-1, 1):
        x0_, x1_ = P["bridge_w"] / 2 + 2.6, BASIN_X - 1.0
        n = max(1, int(round((x1_ - x0_) / 6.0)))
        L.festoons([(sx * lerp(x0_, x1_, i / n), QUAY_S + 0.12, QUAY + 2.7) for i in range(n + 1)], sag=0.4, color=warm)
        for a, b in ((ARC_X0, FALL_X - P["niche_w"] / 2 - 0.9), (FALL_X + P["niche_w"] / 2 + 0.9, CANAL_X - 1)):
            L.festoon((sx * a, P["cut_n"] - 0.2, QUAY + 5.6), (sx * b, P["cut_n"] - 0.2, QUAY + 5.6), sag=0.5, color=warm,
                      pattern="chase")


def row_furniture():
    """Kerb lamps and banner poles up both sides of the Row (clear of the doors' stoops), stoops and urns at the
    LanternTown fronts, six corner turrets, wisteria."""
    put = nk.put
    kx = RX - 0.4
    lt_doors = []
    for side in ("west", "east", "upper_w", "upper_e"):              # LanternTown fronts: a stone perron per door
        sx = -1 if side in ("west", "upper_w") else 1
        for name, xf, ya, yb, floor in BLD[side]["lt"]:
            e = nk.catalog()[name]
            lx = next((l[0] for l in e.get("lights", []) if l[1] < 3.2), 0.0)
            yd = (ya + yb) / 2 + (lx if sx < 0 else -lx)
            yd = min(max(yd, ya + 0.9), yb - 0.9)
            g = nk.ground(xf, yd)
            h = floor - g
            lt_doors.append((xf, yd))
            if h < P["perron_min"]:
                continue                                   # the model's own front steps are enough
            n = max(1, int(round(h / 0.17)))
            rise = h / n
            nk.box((0.9, 1.4, h), (xf - sx * 0.45, yd, g), P["plinth"], yaw=0.0)
            for i in range(1, n):                                      # treads running downhill along the front
                yy = yd - 0.7 - (i - 0.5) * 0.3
                if yy < ya + 0.1:
                    break
                nk.box((0.9, 0.3, h - i * rise), (xf - sx * 0.45, yy, nk.ground(xf, yy)), P["plinth"], yaw=0.0)
            hp.plant("urn", xf - sx * 0.45, min(yd + 1.3, yb - 0.4), **P["urn"])
    doors = DOORS + lt_doors
    for sx in (-1, 1):
        y = ROW_Y0 + 1.5
        k = 0
        while y < ROW_TOP - 1.5:
            yy = y + (0.0 if sx > 0 else P["lamp_step"] / 2)
            clear = not any(abs(yy - dy) < 2.3 and dx * sx > 0 for dx, dy in doors)
            if clear and not (CK0 - 1.0 < yy < CK1 + 1.0) and not any(a - 0.6 < yy < b + 0.6 for a, b in BLD["alleys_w" if sx < 0 else "alleys_e"]):
                if k % 2 == 0:
                    put("lamp", sx * kx, yy)
                else:
                    hp.banner_pole(sx * kx, yy, nk.ground(sx * kx, yy), SOUTH + sx * 0.75, 5.2)
                k += 1
            y += P["lamp_step"] / 2
    # six corner turrets: both sides of each alley mouth on the west, the north side of the east one, the two Cross
    # Keys corners and the keepsakes shop at the gate (it answers the tower house opposite)
    r = P["turret_r"]
    spots = []
    for sx, alleys in ((-1, BLD["alleys_w"]), (1, BLD["alleys_e"])):
        for ya0, ya1 in alleys:
            if sx < 0:
                spots.append((sx, ya0 - r * 0.55))
            spots.append((sx, ya1 + r * 0.55))
        spots.append((sx, CK0 - r * 0.55))
    # and slate cones on the corner of the house nearest the Row at Cross Keys (four), the ring's two Row-mouth
    # houses and the two alley_n houses north of the plaza
    corner = []
    for tag in P["turret_tags"]:
        for sx in (-1, 1):
            hs = [h for h in OWN if h[5].get("tag") == tag and h[0] * sx > 0]
            if not hs:
                continue
            x, y, yaw, w, d, o = min(hs, key=lambda h: abs(h[0]))
            F = hp.frame(x, y, 0.0, yaw)
            c = min((F(lx, -0.25) for lx in (-(w / 2 - r * 0.55), w / 2 - r * 0.55)), key=lambda v: abs(v.x))
            corner.append((c.x, c.y))
    ks = [t for t in BLD["west"]["lt"] if t[0] == "shop_keepsakes"]
    if ks:
        spots.append((-1, ks[0][2] + r * 0.55))
        ky = (ks[0][2] + ks[0][3]) / 2
        hp.awning(-RX + 0.35, ky, ks[0][4] + 3.2, EAST, 3.2, 0.9, 0.6, ("velvet_red", "cloth_white"))
    for x, y in [(sx * (RX - 0.25), y) for sx, y in spots] + corner:
        z0 = nk.ground(x, y) + P["turret_z"][0]
        hp.turret(x, y, z0, r, P["turret_z"][1], roof_h=P["turret_cone"], mat="plaster__w0")
    # striped awnings over the LanternTown fronts on the Row and round the ring (red and cream, alternating)
    k = 0
    for key, sx in (("west", -1), ("east", 1), ("upper_w", -1), ("upper_e", 1)):
        for n, xf, y0, y1, floor in BLD[key]["lt"]:
            if n == "shop_keepsakes" or y1 - y0 < 3.0:
                continue
            hp.awning(xf - sx * 0.35, (y0 + y1) / 2, floor + P["awning_z"], EAST if sx < 0 else WEST,
                      min(3.2, y1 - y0 - 1.4), 0.9, 0.6, P["awning_colors"][k % 2])
            k += 1
    for key, v in BLD.items():
        if isinstance(key, tuple) and len(v) == 3:
            a = math.radians(key[1])
            rr = P["ring_r"] - 0.35
            hp.awning(rr * math.cos(a), rr * math.sin(a), v[2] + P["awning_z"], math.atan2(-math.cos(a), math.sin(a)), 3.0,
                      0.9, 0.6, P["awning_colors"][k % 2])
            k += 1
    # wisteria cascades from the eaves of the Row fronts
    n = P["wisteria"]
    ys = [lerp(ROW_Y0 + 3, ROW_TOP - 3, (i + 0.5) / (n / 2)) for i in range(n // 2)]
    for sx in (-1, 1):
        for i, y in enumerate(ys):
            if CK0 - 1 < y < CK1 + 1:
                y = CK0 - 2.0 if y < (CK0 + CK1) / 2 else CK1 + 2.0
            z = nk.ground(sx * RX, y) + 6.2 + (i % 2) * 1.5
            hp.vine((sx * (RX + 0.05), y + sx * 0.7, z), EAST if sx < 0 else WEST, R.uniform(1.5, 2.0))
    for sx in (-1, 1):
        hp.plant("urn", sx * (RX - 0.45), CK0 - 0.6, **P["urn"])
        hp.plant("urn", sx * (RX - 0.45), CK1 + 0.6, **P["urn"])


def dressing():
    put = nk.put
    yg, yr = GATE_IN, ROW_Y0
    ym = (yg + yr) / 2
    # --- arrival court
    for sx in (-1, 1):
        put("lamp_double", sx * 9.6, yg + 2.0)
        hp.banner_pole(sx * 12.6, yg + 1.6, ARRIVAL, SOUTH, 5.4)
        hp.plant("blossom", sx * 16.8, yg + 0.6, ARRIVAL, R.uniform(0, 6), lod=0, height=P["blossom_h"], seed=4 + sx)
        hp.cypress(sx * 10.8, yg + 0.8, ARRIVAL, 6.2)
        put("flowerbed", sx * 14.8, yg + 0.4, 0, 1.3)
        put("rope_post", sx * 3.6, ym + 1.9, EAST)
        put("lamp", sx * 6.2, yr - 4.0)
        for yb in P["arrival_bands"]:                  # planters and lamps where the gold bands meet the lane
            hp.plant("planter", sx * (P["arrival_lane"] / 2 + 2.6), yb - 2.4, ARRIVAL, PI / 2, lod=0, **P["planter"])
            put("lamp", sx * (P["arrival_lane"] / 2 + 2.2), yb + 1.6)
        for kind, dx, y, h, opts in P["arrival_statues"]:       # flanking pairs on the arrival plinths, uplit
            hp.statue(sx * (P["arrival_lane"] / 2 + dx), y, ARRIVAL, EAST if sx < 0 else WEST, h, kind, seed=3,
                      lod=0, mirror=sx > 0, **opts)
    for x, y in ((-22.0, yg + 4.0), (-17.4, yg + 3.4), (-22.4, ym - 1.6), (-17.0, ym - 1.6)):     # the gate cafe
        put("cafe_table", x, y, 0, 0.95)
        put("cafe_chair", x + 0.85, y, WEST, solid=False)
        put("cafe_chair", x - 0.85, y, EAST, solid=False)
        hp.parasol(x, y, ARRIVAL, 1.35, 2.6, "velvet_red")
    fx, fy = 15.0, yg + 3.4
    for dx, dy in ((-3.4, -3.1), (3.4, -3.1), (-3.4, 3.1), (3.4, 3.1)):
        put("bench", fx + dx, fy + dy, math.atan2(-dx, dy) + PI)
    put("balloon_cluster", -13.0, yg + 2.9, 0, 1.0, solid=False)
    nk.emitter("petals", (17.0, yg + 1.5, 4), radius=5)
    nk.emitter("petals", (-17.0, yg + 1.5, 4), radius=5)
    nk.light((0, ym + 1.5, 5.5), "#ffb86a", 1.2, 18)
    # --- Cross Keys
    for sx in (-1, 1):
        for y in (CK0 + 0.5, CK1 - 0.5):
            hp.plant("urn", sx * (RX + 4.2), y, **P["urn"])
            put("bench", sx * (RX + 8.0), y, NORTH if y < (CK0 + CK1) / 2 else SOUTH)
            put("flowerbed", sx * (RX + 11.5), y, 0, 1.1)
        put("lamp", sx * (RX + 2.0), CK0 + 1.2)
        put("lamp", sx * (INNER_X - 3.6), CK1 - 1.2)
        hp.cypress(sx * (RX + 14.5), CK0 + 0.7, PLAZA, 6.0)
        hp.cypress(sx * (RX + 14.5), CK1 - 0.7, PLAZA, 6.4)
    nk.light((0, (CK0 + CK1) / 2, PLAZA + 5.5), "#ffb86a", 1.0, 16)
    # --- The Promise: double lamps round the ring, benches, cafe tables
    pr = P["plaza_r"]
    n = P["ring_lamps"]
    for i in range(n):
        deg = 22.5 + i * 360 / n
        a = math.radians(deg)
        put("lamp_double", (pr - 0.5) * math.cos(a), (pr - 0.5) * math.sin(a), a + PI / 2)
    for deg in (205, 229, 311, 335, 128, 52):
        a = math.radians(deg)
        put("bench", (pr - 0.9) * math.cos(a), (pr - 0.9) * math.sin(a), math.atan2(-math.cos(a), math.sin(a)))
    for deg in (155, 25):
        a = math.radians(deg)
        x, y = (pr - 1.4) * math.cos(a), (pr - 1.4) * math.sin(a)
        put("cafe_table", x, y)
        for da in (0.0, PI):
            put("cafe_chair", x + 0.85 * math.cos(a + PI / 2 + da), y + 0.85 * math.sin(a + PI / 2 + da),
                math.atan2(math.cos(a + PI / 2 + da), -math.sin(a + PI / 2 + da)) + PI, solid=False)
    nk.light((-9.0, -9.0, PLAZA + 6.0), P["warm"], 0.9, 16)
    nk.light((9.0, 9.0, PLAZA + 6.0), P["warm"], 0.9, 16)
    # --- the alleys to Hexwood and the Circuit
    for sx in (-1, 1):
        put("lamp", sx * (OUTER_X - 6.5), AL0 + 0.5)
        put("lamp", sx * (OUTER_X - 6.5), AL1 - 0.5)
        hp.plant("planter", sx * (OUTER_X - 3.5), AL1 - 0.6, None, 0.0, lod=1, **P["planter"])
        nk.light((sx * 26.0, (AL0 + AL1) / 2, PLAZA + 4.5), P["warm"], 0.8, 12)
    # --- the plaza's edge over the canal: a balustrade, lamps
    yb = P["cut_s"] - 0.1
    hw = P["bridge_w"] / 2 + 0.1
    for a, b in ((-(CANAL_X + 2.5), -WX - WW - 0.1), (-WX + WW + 0.1, -hw), (hw, WX - WW - 0.1), (WX + WW + 0.1, CANAL_X + 2.5)):
        hp.railing([(a, yb, PLAZA), (b, yb, PLAZA)], 1.0)
    for sx in (-1, 1):
        put("lamp", sx * (hw + 1.0), yb - 0.8)
    # --- the quay
    for x in (-27, -13, 13, 27):
        if abs(abs(x) - WX) > WW + 1:
            put("lamp", x, QUAY_S + 0.5, ref=QUAY)
    for x in (-25, 25):
        put("barrel", x + 2.2, QUAY_S + 0.5, ref=QUAY)
        put("crate", x - 2.4, QUAY_S + 0.6, 0.4, ref=QUAY)
    nk.light((-15.0, QUAY_S + 1.6, QUAY + 2.4), P["warm"], 0.7, 12)
    nk.light((15.0, QUAY_S + 1.6, QUAY + 2.4), P["warm"], 0.7, 12)
    # --- the bank: benches at the balustrade looking south over the canal, slim cypresses against the rim, wisteria
    # planters, two rows of lamps; the Kissing Bridge nook looks down on the bridge from the west bank
    yr_ = NORTH_Y - RIM - 0.9
    yb_ = BANK_S + 0.75
    for sx in (-1, 1):
        for x in ((7.6, 10.5, 13.4) if sx > 0 else (6.2, 8.4, 12.8)):
            hp.cypress(sx * x, yr_, BANK, 6.0 + R.uniform(-0.4, 0.6), 0.6)
        for x in (15.5, 19.2):
            put("bench", sx * x, yb_ + 0.1, SOUTH)
        for x in (17.35, 25.0):
            hp.plant("planter", sx * x, yb_, BANK, 0.0, lod=1, planting="rose", **{k: v for k, v in P["planter"].items() if k != "planting"})
            hp.vine((sx * x, P["cut_n"] - 0.15, BANK - 0.3), SOUTH, 1.7)
        for x in (SW + 1.6, 12.0, 22.4):
            put("lamp", sx * x, yb_)
        put("lamp", sx * (9.0 if sx > 0 else 14.3), yr_ + 0.3)
        for x in (7.5, 21.0):
            hp.vine((sx * x, P["cut_n"] - 0.15, BANK - 0.3), SOUTH, 1.6)
    nk.emitter("fireflies", (-12, (BANK_S + NORTH_Y) / 2, BANK + 1.5), radius=6)
    nk.emitter("fireflies", (12, (BANK_S + NORTH_Y) / 2, BANK + 1.5), radius=6)
    # --- the Rose Walk and the Belvedere
    for sx in (-1, 1):                                  # planted urns on the bank balustrade's piers
        for x in P["bank_urns"]:
            hp.plant("urn", sx * x, BANK_S + 0.2, BANK + 1.08, height=0.85, pedestal=0.0, planting="trailing", lod=1,
                     collide=False)
    for sx in (-1, 1):                                  # cafe tables on the plaza's north side, between the disc and the canal
        for x, y in P["plaza_cafe"]:
            put("cafe_table", sx * x, y, 0, 0.95)
            put("cafe_chair", sx * x + 0.85, y, WEST, solid=False)
            put("cafe_chair", sx * x - 0.85, y, EAST, solid=False)
            hp.parasol(sx * x, y, PLAZA, 1.3, 2.6, "velvet_red" if sx < 0 else "cloth_white", trim="velvet_red" if sx > 0 else "cloth_white")
    put("candelabra", BANKPTS["rose_far"][0], BANKPTS["rose_far"][1] + 1.6, ref=P["rose"])
    put("bench", BANKPTS["rose_far"][0] + 4.0, NORTH_Y - RIM - 0.9, SOUTH, ref=P["rose"])
    nk.light((BANKPTS["rose_top"][0] - 4, BANKPTS["rose_top"][1], P["rose"] + 2.5), "#ffc8a0", 0.7, 9)
    hp.plant("urn", BANKPTS["belv_top"][0], NORTH_Y - RIM - 0.9, P["belvedere"], **P["urn"])


def gardens():
    """The two raised gardens: lamps, cypresses, a pergola, the Hush Garden's nook for two, tables in the Lantern
    Garden."""
    put = nk.put
    for name in ("hush", "lantern"):
        g = GARDEN[name]
        sx = 1 if g["x0"] > 0 else -1
        lo, hi = g["lv"]
        xm = (g["x0"] + g["x1"]) / 2
        xin = g["x0"] if sx > 0 else g["x1"]
        xout = g["x1"] if sx > 0 else g["x0"]
        # six lamps, two warm lights
        yh = g["y1"] - P["garden_house"][1] - 0.8                       # the garden house's front
        for y, z in ((g["y0"] + 2.5, lo), (g["ys"] + 2.0, hi), (yh - 1.6, hi)):
            if abs(y - g["ya"]) < 2.6:
                y = g["ya"] + 2.8
            put("lamp", xin + sx * 0.5, y, ref=z)
        put("lamp", xout - sx * 0.5, (P["garden_flank"][0][0] + P["garden_flank"][1][0]) / 2 + 1.0, ref=lo)
        put("lamp", xout - sx * 0.8, g["ys"] + 5.0, ref=hi)
        nk.light((xin + sx * 6.2, (g["y0"] + g["ys"]) / 2, lo + 3.0), P["warm"], 0.8, 11)
        nk.light((xm, (g["ys"] + yh) / 2, hi + 3.2), P["warm"], 0.75, 10)
        L.festoon((xin + sx * 0.4, yh - 0.6, hi + 3.4), (xout - sx * 0.6, yh - 0.6, hi + 3.4), sag=0.5, pattern="twinkle")
        # the lower level is a lane now: flank houses on the inner edge (own_houses), the walk along the rim
        # between cypresses, a climbing rose along the rim wall, the knot bed and its statue in the south corner
        for y in P["garden_cypress_lo"]:
            hp.cypress(xout - sx * 0.6, y, lo, 6.0)
        for y in P["garden_cypress_hi"]:
            hp.cypress(xout - sx * 0.6, y, hi, 6.0)
        for y in (g["y0"] + 4.0, g["ys"] - 3.0):
            nk.prop("ivy_wall", (xout - sx * 0.1, y, lo), EAST if sx < 0 else WEST, 1.5)
        pw, pd = P["parterre"]
        px, py = xout - sx * (1.2 + pw / 2), g["y0"] + 0.2 + pd / 2
        hp.parterre((px - pw / 2, py - pd / 2, px + pw / 2, py + pd / 2), lo, centre=None)
        kind, h, opts = P["garden_statues"][name]
        hp.statue(px, py, lo, SOUTH if sx < 0 else SOUTH, h, kind, seed=5, lod=1, plinth_w=0.9, plinth_d=0.9, **opts)
        hp.rose_climber([(xout - sx * 0.3, g["y0"] + 3.4), (xout - sx * 0.3, g["ys"] - 4.6)], lo + 2.4)
        for (yf, wf) in P["garden_flank"]:                       # roses at the flank houses' doors
            hp.plant("rose", xin + sx * (P["garden_flank_d"] + 0.5), yf + wf - 0.5, lo, form="standard", height=1.6, seed=2)
        xd = xout - sx * (P["garden_house"][0] / 2 + 0.2)              # the garden house door
        for dx in (-1.5, 1.5):
            hp.plant("topiary", xd + dx, yh - 0.7, hi, shape="ball", height=1.3, pot=True)
    # the Hush Garden: a bench for two under the blossom, candles, fireflies (upper level)
    g = GARDEN["hush"]
    hi = g["lv"][1]
    yh = g["y1"] - P["garden_house"][1] - 0.8
    bx, by = g["x0"] + 2.8, yh - 2.2
    put("bench", bx, by, EAST, ref=hi)
    put("candelabra", bx, by + 1.8, ref=hi)
    put("candelabra", bx, by - 1.8, ref=hi)
    hp.plant("blossom", g["x1"] - 0.9, g["ys"] + 2.4, hi, 1.0, lod=0, height=P["blossom_h"] - 0.8, seed=7)
    put("rose_arch", g["x1"] - 1.4, by, EAST, 1.15, solid=False, ref=hi)
    nk.light((bx + 1.2, by, hi + 2.2), "#ffc8a0", 0.8, 9)
    nk.emitter("fireflies", (bx + 0.8, by, hi + 1.2), radius=4)
    nk.date_spot("hush_garden", (bx + 1.2, by, hi), EAST, name="The Hush Garden", style="bench")
    GARDEN["hush"]["date"] = (bx + 1.2, by)
    # the Lantern Garden: tables under parasols round its fountain (upper level)
    g = GARDEN["lantern"]
    hi = g["lv"][1]
    yh = g["y1"] - P["garden_house"][1] - 0.8
    for x, y in ((g["x0"] + 1.8, g["ys"] + 2.2), (g["x0"] + 1.8, yh - 2.2)):
        put("cafe_table", x, y, 0, 0.9, ref=hi)
        put("cafe_chair", x, y + 0.8, SOUTH, solid=False, ref=hi)
        put("cafe_chair", x, y - 0.8, NORTH, solid=False, ref=hi)
        hp.parasol(x, y, hi, 1.3, 2.6, "velvet_red")


# ================================================================ 9. MARKS
def marks(top):
    nk.mark("SPAWN", "player", (park.SPAWN[0], park.SPAWN[1], ARRIVAL), park.SPAWN[2])
    px, pr = P["parade_x"], P["parade_r"]
    a0 = math.degrees(math.asin(px / pr))
    pts = [(px, y) for y in range(int(ROW_Y0) + 2, int(-pr) - 2, 6)]
    pts += [(pr * math.cos(math.radians(d)), pr * math.sin(math.radians(d))) for d in range(int(-90 + a0) + 4, int(270 - a0) - 3, 12)]
    pts += [(-px, y) for y in range(int(-pr) - 4, int(ROW_Y0) + 1, -6)]
    yl = ROW_Y0 - 3.5
    pts += [(-px, ROW_Y0 - 1.5), (0, yl), (px, ROW_Y0 - 1.5)]
    nk.lane("parade", pts, closed=True, step=2.5, lateral=P["parade_lateral"])
    ckm = (CK0 + CK1) / 2
    nk.mark("SHOW", "parade", nk.at(RX + 1.5, ckm), WEST)
    nk.mark("STAGE", "parade", nk.at(0, ckm), EAST)
    nk.mark("SHOW", "fireworks", nk.at(*P["fireworks_seat"]), NORTH)
    nk.mark("STAGE", "fireworks", P["fireworks_stage"], 0.0)
    for m in P["mortars"]:
        nk.mark("FIREWORK", "castle", m)
    # PHOTO yaw = the way the viewer looks
    nk.mark("PHOTO", "hub_arch", nk.at(0, GATE_IN + 1.1), NORTH)
    nk.mark("PHOTO", "hub_promise", nk.at(-2.6, ROW_TOP + 1.3), math.atan2(2.6, ROW_TOP + 1.3))
    L = BRIDGE_B[1] - BRIDGE_A[1]
    yb = BRIDGE_A[1] + L * 0.6
    nk.mark("PHOTO", "hub_stair", (0.0, yb, top(0.6)), NORTH)
    bx, by, bz = BANKPTS["belv"]
    nk.mark("PHOTO", "hub_belvedere", (bx, by, bz), math.atan2(-4.0 - bx, -(0.0 - by)))
    # guest lanes along every street and level (checked against colliders below)
    yq = (QUAY_S + QUAY_EDGE) / 2
    ring_l = P["plaza_r"] - 2.6
    nk.lane("lane_hub_1", [(ring_l * math.cos(i / 28 * TAU), ring_l * math.sin(i / 28 * TAU)) for i in range(28)], step=3)
    lx = RX - 1.5
    nk.lane("lane_hub_2", [(-lx, ROW_TOP), (-lx, ROW_Y0), (-4.5, GATE_IN + 5.5), (0, GATE_IN + 2.5), (4.5, GATE_IN + 5.5), (lx, ROW_Y0),
                           (lx, ROW_TOP), (0, ROW_TOP + 2.5)])
    yw = (WELL_HEAD + QUAY_S) / 2
    nk.lane("lane_hub_3", [(-WX, WELL_HEAD - 1.0), (-WX, yq), (WX, yq), (WX, WELL_HEAD - 1.0), (WX - 2.0, AL1 - 1.5),
                           (12.5, AL0 + 4.0), (9.5, AL1 + 1.8), (-9.5, AL1 + 1.8), (-12.5, AL0 + 4.0), (-WX + 2.0, AL1 - 1.5)], start_z=PLAZA, step=0.6)
    nk.lane("lane_hub_4", [(-1.8, P["bridge_start"] - 1.5), (-1.8, NORTH_Y - 1.6), (1.8, NORTH_Y - 1.6), (1.8, P["bridge_start"] - 1.5)],
            start_z=PLAZA, step=0.6)
    ckm = (CK0 + CK1) / 2
    nk.lane("lane_hub_5", [(-(INNER_X - 2), ckm - 1.6), (INNER_X - 2, ckm - 1.6), (INNER_X - 2, ckm + 1.6), (-(INNER_X - 2), ckm + 1.6)])
    alm = (AL0 + AL1) / 2
    for i, sx in ((6, -1), (7, 1)):
        nk.lane("lane_hub_%d" % i, [(sx * (OUTER_X - 1), alm - 1.8), (sx * (P["plaza_r"] + 1.0), alm - 1.8),
                                     (sx * (P["plaza_r"] + 1.0), alm + 1.8), (sx * (OUTER_X - 1), alm + 1.8)])
    yb8 = BANK_S + 2.0
    nk.lane("lane_hub_8", [(-(SW + 1.9), yb8), (-(SW + 1.9), STAIR_HEAD + 1.5), (SW + 1.9, STAIR_HEAD + 1.5), (SW + 1.9, yb8)],
            closed=False, start_z=BANK)
    for i, name in ((9, "belv"), (10, "rose")):
        s, t, f = BANKPTS[name + "_stair"], BANKPTS[name + "_top"], BANKPTS[name + "_far"]
        sx = 1 if s[0] > 0 else -1
        s = (s[0] + sx * 1.0, s[1])
        nk.lane("lane_hub_%d" % i, [(sx * (SW + 3.2), s[1] - 1.4), (s[0], s[1] - 0.9), (t[0], t[1] - 0.9), (f[0], f[1] - 0.9),
                                     (f[0], f[1] + 0.3), (t[0], t[1] + 0.3), (s[0], s[1] + 0.3), (s[0] - sx * 1.0, s[1] - 0.4),
                                     (sx * (SW + 3.2), s[1] - 0.4)],
                start_z=BANK, step=0.6)
    for i, name in ((11, "hush"), (12, "lantern")):
        g = GARDEN[name]
        sx = 1 if g["x0"] > 0 else -1
        xin = g["x0"] if sx > 0 else g["x1"]
        xm = xin + sx * 2.6
        yin = (g["y0"] + g["ys"]) / 2
        pts = [(sx * (RX - 1.2), g["ya"]), (g["xa"], g["ya"]), (xm, g["ya"])]
        if g["lvl"] == g["lv"][1]:     # the alley meets the upper level: go down the flight to the lower one
            yl = g["ys"] - (g["ys"] - (g["y0"] + 2)) * 0.5
            xw = sx * (GARDEN_IN + P["garden_flank_d"] + 1.5)       # the walk by the rim, past the flank houses
            yg = (P["garden_flank"][0][0] + g["y0"] + 0.2 + P["parterre"][1]) / 2   # between the knot bed and the houses
            pts += [(xm, g["ys"] + 1.2), (g["xs"], g["ys"] + 1.2), (g["xs"], yl), (xw, yl), (xw, yg), (g["xc"], yg)]
        else:
            yl = g["ys"] - (g["ys"] - g["y0"]) * 0.45 - 1.0
            pts += [(xm, yl), (g["xs"], yl), (g["xs"], g["ys"] + 1.5), (xm, g["ys"] + 1.5), (g["xs"], g["ys"] + 1.0),
                    (g["xs"], yl - 1.0), (xm, yin)]
        pts += [(g["xc"], g["y0"] + 1.4), (g["xc"], g["yc"] - 1.2), (sx * (RX - 1.2), g["yc"] - 1.2)]
        nk.lane("lane_hub_%d" % i, pts, step=0.6)
    yc = (GATE_IN + ROW_Y0) / 2
    nk.lane("lane_hub_13", [(-7.0, yc + 4.0), (7.0, yc + 4.0), (7.0, ROW_Y0 - 1.5), (-7.0, ROW_Y0 - 1.5)])
    # the second nook: the quay bench in the shadow of the bridge
    xq = P["bridge_w"] / 2 + 2.6
    nk.put("bench", xq, QUAY_S + 0.5, NORTH, ref=QUAY)
    nk.put("candelabra", xq + 1.8, QUAY_S + 0.4, ref=QUAY)
    dx, dy = P["kiss_nook"]
    nk.date_spot("kissing_bridge", (dx, dy, BANK), SOUTH, name="Above the Kissing Bridge", style="lookout")
    nk.emitter("fireflies", (dx, dy - 1.2, BANK + 1.2), radius=3.5)


def check_lanes():
    """Print any lane point that falls inside a collider (and parade points within its lateral of one)."""
    cols = [m for m in nk._manifest if m["kind"] == "COLLIDER"]
    for m in nk._manifest:
        if m["kind"] != "PATH":
            continue
        pad = 0.3
        pts = m["props"]["points"]
        bad = 0
        for p in pts:
            x, y, z = p[0], -p[2], p[1]
            for c in cols:
                pr_ = c["props"]
                y0, y1 = pr_.get("y0", -1e9), pr_.get("y1", 1e9)
                if not (z + 0.2 < y1 and z + 1.8 > y0):
                    continue
                cx, cy = c["pos"][0], -c["pos"][2]
                if "r" in pr_:
                    hit = math.hypot(x - cx, y - cy) < pr_["r"] + pad
                else:
                    a = c["yaw"]
                    dx, dy = x - cx, y - cy
                    lx = dx * math.cos(a) + dy * math.sin(a)
                    ly = -dx * math.sin(a) + dy * math.cos(a)
                    hit = abs(lx) < pr_["w"] / 2 + pad and abs(ly) < pr_["d"] / 2 + pad
                if hit:
                    bad += 1
                    if bad <= 3:
                        print("HUB LANE", m["id"], [round(x, 1), round(y, 1), round(z, 1)], "hits", c["id"], [round(cx, 1), round(cy, 1)])
                    break


ground_details()
BLD = buildings()
canal()
stairwells()
TOP = bridge()
grand_stair()
bank()
gardens_terraces()
own_houses()
check_overlaps()
if os.environ.get("HUB_DEBUG"):
    import json
    json.dump([(n, [(round(v.x, 2), round(v.y, 2)) for v in c]) for n, c in FOOT], open(os.environ["HUB_DEBUG"], "w"))
build_own()
rim()
legacy_pieces(BLD)
set_pieces()
garlands()
row_furniture()
dressing()
gardens()
marks(TOP)
check_lanes()
nk.audit("hub")

kinds = {}
for m in nk._manifest:
    kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
print("HUB marks", {k: kinds[k] for k in ("PROP", "LIGHT", "BUILDING", "COLLIDER", "OCCLUDER") if k in kinds},
      "own houses", len(OWN))

# ================================================================ 10. ONE MESH PER MATERIAL


def merge_static(split_tris=P["merge_split"], max_meshes=P["merge_max"]):
    """Join the static geometry by material (nk splits it into 24 m chunks: 574 meshes in round 2). A material
    with more than split_tris triangles keeps two meshes, the Row's half and the plaza's half, so the far one can
    still be culled; everything under a DYN or SKY group stays as it is (the runtime addresses those by name)."""
    tri = {}
    for (g, mat, ch), b in nk._buckets.items():
        if g is None:
            m = mat
            tri[m] = tri.get(m, 0) + sum(len(f) - 2 for f in b["f"])
    out = {}
    hidden = 0
    for (g, mat, ch), b in nk._buckets.items():
        if g is None:                                  # drop the undersides of boxes standing on the ground or a deck
            V, F, S, kf, ks = b["v"], b["f"], b["s"], [], []
            for i, f in enumerate(F):
                p0, p1, p2 = V[f[0]], V[f[1]], V[f[2]]
                nz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
                if nz < 0 and all(abs(V[j][2] - nk.ground(V[j][0], V[j][1])) < 0.06 for j in f):
                    hidden += len(f) - 2
                    continue
                kf.append(f)
                ks.append(S[i])
            b = dict(b, f=kf, s=ks)
            m = mat
            key = (None, m, (0, 0 if ch is None or tri[m] < split_tris else int(ch[1] * nk.CHUNK >= NECK_Y)))
        else:
            key = (g, mat, ch)
        o = out.setdefault(key, {"v": [], "f": [], "s": []})
        n = len(o["v"])
        o["v"].extend(b["v"])
        o["f"].extend([[i + n for i in f] for f in b["f"]])
        o["s"].extend(b["s"])
    before = len(nk._buckets)
    nk._buckets.clear()
    nk._buckets.update(out)
    print("HUB merge", before, "->", len(out), "meshes,", hidden, "hidden underside triangles dropped", "(over budget)" if len(out) > max_meshes else "")


merge_static()
nk.export("hub", preview=[
    ((0, -95, 1.7), (0, -40, 6)),           # the arrival: up the Row to the fountain and the castle beyond
    ((0, -60, 3.4), (0, 0, 8)),             # on the Row
    ((0, -22, 5.7), (0, 20, 8)),            # stepping into The Promise
    ((-12, 14, 6.2), (8, 32, 4.5)),         # the bridge and the canal from the plaza edge
    ((-22, 19.3, 2.7), (6, 24, 3.5)),       # along the quay, under the bridge
    ((0, -10, 130), (0, -9.9, 0)),          # plan
    ((40, -120, 70), (0, -20, 0)),          # bird's eye from the south-east
    ((-22, -74, 7.2), (-21, -60, 5.0)),     # the Hush Garden
])
