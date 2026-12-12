"""THE VELVET REVUE (zone "revue"): a theatre district of crimson velvet and ten thousand bulbs, built from the
canonical sheet docs/maps/codex/revue.png. The whole district is an auditorium.

The land is parametric (docs/maps/PARAMETRIC.md): the PARAMS block below defines it, everything else (ground,
walls, stairs, decks, colliders, walk surfaces, lanes, SEAT and gameplay marks) is derived from it.

Levels (walkable floors, defaults):
  +13  the belvedere south of the great dome, up a flight from the terrace
  +10  the palace roof terrace (domes, umbrellas, The Second Bow behind the stage), up the Grand Stair from the
       Row; a bridge over Supper Row lands on the Stage Door Supper roof (+9.2), which looks over the park wall
  +8.4 The Crown Rail, a balcony at the head of Encore Walk
  +4.6..+8 the upper bank of seats (the grand circle), its arcaded back wall behind the Encore Walk shops
  +4   Marquee Row from the hub gate to the palace colonnade, the Witch Walk gate to Hexwood; the cross-walk
       between the two banks of seats
  +4..0 Encore Walk down the east side
  -1.5..+4 the lower bank (12 curved velvet tiers, four carpeted aisles)
  -2   the bowl floor before the stage (-0.8) under the gold proscenium; the Stage Door Yard
   0   Supper Row along the south: Stage Door Supper, the Orange Peel rotunda, two more clubs

Run: blender -b --factory-startup --python-exit-code 1 -P build_revue.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402

nk.begin("revue")
import revue_parts as rp  # noqa: E402  (registers the land's materials)

# ================================================================ PARAMS: the whole design
PARAMS = dict(
    # --- levels (m)
    floor=-2.0,                    # the orchestra floor of the bowl and the Stage Door Yard
    stage=-0.8,                    # the stage deck
    supper=0.0,                    # Supper Row (= park seam at the south)
    terrace=10.0,                  # the palace roof terrace
    belvedere_up=3.0,              # the belvedere above the terrace
    club_roof=9.2,                 # the Stage Door Supper roof terrace (over the 9 m park wall)
    crown_rail=8.4,                # the Crown Rail balcony
    # --- the bowl (lower bank: the rise of a row is derived so the top row meets the plateau)
    focus=(-72.0, -61.0),          # centre of the orchestra floor
    r0=7.5,                        # radius of the first row
    rows=12,                       # rows in the lower bank
    tread=0.95,                    # row depth
    half_deg=65.0,                 # the lower bank fans -half..half degrees round the east
    aisles=4,                      # carpeted aisles, evenly spaced across the bank
    aisle_w=3.3,
    crosswalk=3.0,                 # the walk between the banks (on the plateau)
    up_rows=7,                     # rows of the upper bank
    up_tread=0.95,
    up_rise=0.58,
    up_span_deg=(-40.0, 28.0),     # the upper bank's angular span
    up_aisles=2,
    up_wall_h=3.2,                 # the arcaded wall behind the grand circle's top row
    # --- stage, proscenium (asset_proscenium style "revue"), pylons
    curtain_x=-82.1,               # curtain line of the fan shell (stages.js hangs its curtain 2.4 m before the spot)
    stage_front=-76.6,
    stage_back=-88.0,
    stage_half=9.6,                # half the stage deck's width
    pros_width=22.0,               # the fan shell (asset_proscenium style "revue"): overall width
    pros_opening=(16.0, 10.0),     # clear opening w x h
    pros_depth=9.0,
    pros_lobes=10,
    pros_offset=1.6,               # frame centre behind the curtain line (asset_proscenium, no apron)
    pylon_h=12.0,
    pylon_dy=10.0,                 # the statue pylons either side of the stage front
    # --- lines of the plan
    row_front_y=-33.0,             # theatre fronts on Marquee Row
    row_width=9.4,                 # Marquee Row from the fronts to the lamp line
    north_wall_y=-50.0,            # wall between the stage wing (-2) and the plateau
    south_y=-80.5,                 # wall between the plateau / palace and Supper Row
    front_x=-37.5,                 # shop fronts on Encore Walk (facing east)
    palace_x=-88.0,                # east face of the palace
    club_y=-91.0,                  # fronts of the supper clubs (facing north)
    wall_y=-99.6, wall_x=-99.6,    # the park wall (south, west)
    seam_x=-26.4, seam_y=-22.4,    # our side of the hub (east) and Hexwood (north) borders
    # --- Marquee Row frontage (asset_theatre.theatre): (name, x0, x1, poster art, theatre parameters)
    theatres=(("The Lyric", -80.0, -67.5, "poster_argent", dict(crest="mask", colour="cream", storeys=2, blade_side=-1)),
              ("The Bijou", -60.4, -48.4, "poster_luna", dict(crest="fan", colour="crimson", storeys=2, blade_side=1)),
              ("The Velvet Revue", -48.4, -34.5, "poster_princess",
               dict(crest="crown", roof="dome", storeys=3, colour="cream", marquee_bays=3, blade_side=-1))),
    theatre_depth=10.4,            # fronts to the Hexwood border (the asset's fly tower stays on our side)
    witch_x=-64.0,                 # the Witch Walk (Hexwood builds the gate; we keep a 4 m apron)
    screen_up=16.0,                # the attic screen along the north border, above the plateau
    witch_arch=(12.0, 20.0, 6.0),  # the attic over the alley: underside z, top z, fan crest width
    perfumery=(-33.9, -26.5, 9.0),   # Encore Perfume (asset shopfront): x0, x1, depth
    apron=4.0,                     # clear flat apron inside each gate (the hub builds the revue gate)
    # --- Encore Walk: two long supper-club fronts either side of a carpet stair
    encore_lot_y=(-52.0, -79.8), encore_stair_w=3.0, encore_storeys=2, encore_barrels=3,
    encore_lamp_pitch=5.0,
    encore_colours=("cream", "cream"),   # the two Encore Walk fronts (review r3 #7: no pink plaster in the sheet)
    hub_bays=15,                   # lit bays on the inner face of the hub wall (Encore Walk to the south wall)
    # --- palace (asset_theatre.palace, its front on palace_x from Supper Row to the Hexwood border)
    grand_stair_w=4.0, grand_stair_y=-48.0,
    palace_domes=((-28.6, 5.6), (-75.6, 4.2), (-57.0, 3.0)),    # (y, radius): great dome first
    belvedere=(-99.2, -88.6, -44.4, -36.0),          # x0, x1, y0, y1
    # --- Supper Row
    club_x=(-99.6, -80.0), club_h=11.0,
    supper_clubs=(("The Footlight", -78.4, -64.4, dict(storeys=2, colour="cream")),),
    townhouse=("The Encore Room", -47.1, -38.1),
    rotunda=(-55.0, -92.6, 6.5),   # x, y, radius (asset_theatre.rotunda)
    promenade=(2.0, 1.2, 2.2, 2.0),  # the plateau rim over Supper Row and the landing below it: landing z, the rim's
                                   # S-bow south (m; the rotunda leaves a 3 m lane for no more), swag pitch, landing depth
    # --- the outer faces (south and west) and the cliffs below them
    outer_bays=(24, 18),           # lit arcade bays on the south and west outer faces
    outer_band=(-2.0, 3.0),        # z of the outer arcade
    outer_wall_h=9.0,              # the park wall's head above Supper Row (level: it does not climb the club roof)
    outer_upper=(5.0, 1.6, 2.2),   # the curtained bays over the arcade on the south face and the club's west end: z, w, h
    south_terraces=((-90.0, 3.4), (-70.0, 3.4), (-44.0, 3.4)),  # corbelled terraces on the south face: (x, z)
    corner_tower=(1.4, 12.0, 4.5), # round towers at the south corners: radius, height over Supper Row, least rise over a roof
    outer_lod=1,                   # detail of the outer faces (seen from 40 m and more): 0 full, 1 light
    west_terraces=((-40.0, 6.0), (-62.0, 3.0), (-90.0, 0.0)),   # corbelled 8 x 5 m terraces: (y, z)
    # --- cliffs outside the rim
    cliff_drop=(16.0, 18.0),       # skirt height under the south and west faces
    cliff_caves=6,                 # lit vault mouths at the foot of the south face
    cliff_lod=2,                   # the south crag's detail (it is 40 m and more from any path)
    cliff_palette="revue",         # asset_rock's palette for the south face (the lighter #6e6878 crag)
    cliff_ledges=(-5.0, -11.0),    # planted ledges on the south face (m below its top)
    ledge_planting=(10, 8, 3),     # on them: cypresses, rose thickets, bushes per thicket
    # --- dressing
    lamp_pitch=4.0,                # triple-globe standards along the balustrades
    row_lamps=(-54.0, -61.6, -71.5, -82.5),
    cypress_h=(5.0, 7.0),
    seed=11,
    # --- hero assets: use the shared module when it is there (else the land's own fallback)
    assets=dict(proscenium=True, court_kit=True, rock=True, theatre=True, garden=True),
    roses=12, pennants=10,
    # --- review r3
    marquee_light=0.25,            # scale of the three LIGHT marks under the marquees (soffits and fascias clipped to white at 0.5)
    soffit_glow=0.7,               # emission of the theatres' lit marquee soffits (asset_theatre's 1.6 blew them to a white slab)
    side_pitch=3.4,                # pilasters on the theatres' side walls
    alley_panel=(3.2, 0.9),        # the Witch Walk's side walls: lacquer panel height, dark base course
    pier_poster="poster_luna",     # the lit niche on the pier under the Crown Rail stair head
    drum_bays=4.5,                 # palace drums up to this radius get recessed bays over the asset's flat windows
    bake_refine=0.045,             # nkbake: share of extra triangles for contact shade (default 0.06; the budget,
                                   # with room for the ledges and their planting: about 1,900 triangles)
)
P = PARAMS

V = rp.V
PI, TAU = math.pi, math.tau
R = random.Random(P["seed"])
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0     # yaw of something FACING that way
A = P["assets"]

# ---------------------------------------------------------------- derived plan
UP = park.portal("revue_gate")["z"]          # the plateau = the seam height at the hub gate
FLOOR, SZ, SUP = P["floor"], P["stage"], P["supper"]
PAL, BEL, CLUB, CRZ = P["terrace"], P["terrace"] + P["belvedere_up"], P["club_roof"], P["crown_rail"]
FX, FY = P["focus"]
R0, ROWS, TREAD = P["r0"], P["rows"], P["tread"]
RISE = (UP - FLOOR) / ROWS
RT = R0 + ROWS * TREAD                       # back of the lower bank
HALF = math.radians(P["half_deg"])
AISLES = rp.bank_aisles((-HALF, HALF), P["aisles"])
RU0 = RT + P["crosswalk"]                    # first row of the upper bank
RU1 = RU0 + P["up_rows"] * P["up_tread"]
RB = RU1 + 0.7                               # behind the bank's back wall: the Encore Walk lots
UPTOP = UP + P["up_rows"] * P["up_rise"]
UA0, UA1 = (math.radians(a) for a in P["up_span_deg"])
CX = P["curtain_x"]
SX = CX - 2.4                                # the performer's spot (STAGE mark)
STAGE_FRONT, STAGE_BACK, SH = P["stage_front"], P["stage_back"], P["stage_half"]
ROW_N = P["row_front_y"]
ROW_S = ROW_N - P["row_width"]               # the lamp line on the Row's south side
NORTH_WALL_Y, SOUTH_Y = P["north_wall_y"], P["south_y"]
FRONT_X, PAL_X, CLUB_Y = P["front_x"], P["palace_x"], P["club_y"]
WALL_Y, WALL_X, SEAM_X, SEAM_Y = P["wall_y"], P["wall_x"], P["seam_x"], P["seam_y"]
LOT_N = FY + RB * math.sin(UA1)              # north end of the bank's back wall
GS_W, GS_Y = P["grand_stair_w"], P["grand_stair_y"]
_NR = math.ceil((PAL - UP) / 0.16)                        # asset_theatre.palace's grand stair: 0.16 risers, 0.34 goings,
GS_X0 = PAL_X + _NR * 0.34 + (2.4 if PAL - UP > 4.0 else 0.0)   # a 2.4 m half landing over 4 m: its foot on the Row
PAL_YC = (SOUTH_Y + SEAM_Y) / 2                          # the palace front runs from Supper Row to the Hexwood border
PAL_W, PAL_D = SEAM_Y - SOUTH_Y, PAL_X - WALL_X
TH = rp._asset("asset_theatre", A["theatre"])
assert TH is not None, "the Revue's buildings come from asset_theatre (assets['theatre'])"
GARDEN = rp._asset("asset_garden", A.get("garden", False))
rp.GARDEN = GARDEN
nk.mat_def("revue_ivory", "#dcc6ad", 0.62, 0.0)     # (after the assets register theirs) less blown-out at eye level
WALL, DARK = "stone_castle", "stone_gothic"


def ray_x(y, deg):
    """x of the ray from the focus at `deg` (degrees from east) at northing y."""
    a = math.radians(deg)
    return FX + (y - FY) / math.sin(a) * math.cos(a)


def polar(x, y):
    return math.hypot(x - FX, y - FY), math.atan2(y - FY, x - FX)


def at_r(r, a, z=0.0):
    return V(FX + r * math.cos(a), FY + r * math.sin(a), z)


def x_arc(y, r=None):
    r = r or RB
    return FX + math.sqrt(max(0.0, r * r - (y - FY) ** 2))


def palace(x, y):
    return (x <= PAL_X and y > SOUTH_Y) or (x < SEAM_Y * 0 + -80.0 and y > ROW_N)


def lot(x, y, r):
    return SOUTH_Y < y < LOT_N and x > FX and r >= RB


def in_bank(r, th):
    return UA0 <= th <= UA1 and RU0 <= r < RB


def tier_z(r):
    k = min(ROWS - 1, max(0, int((r - R0) / TREAD)))
    return FLOOR + RISE * (k + 1)


# ================================================================ 1. GROUND
def height(x, y):
    if palace(x, y):
        return PAL
    if y < SOUTH_Y:
        return SUP                     # (the promenade landing is a deck)
    if x > FRONT_X:
        return park.base(x, y)
    r, th = polar(x, y)
    if lot(x, y, r):
        return park.base(x, y)
    if r < R0:
        return FLOOR
    if abs(th) <= HALF and r < RT:
        return max(FLOOR, FLOOR + (r - R0) / TREAD * RISE - 0.6)
    if in_bank(r, th):
        return UPTOP if r >= RU1 else max(UP, UP + (r - RU0) / P["up_tread"] * P["up_rise"] - 0.6)
    if x >= PAL_X and SOUTH_Y + 0.5 <= y <= NORTH_WALL_Y:
        low = x < ray_x(y, P["half_deg"]) if y > FY else x < ray_x(y, -P["half_deg"])
        if low:
            y_flight = SOUTH_Y + 4.5
            if y > y_flight:
                return FLOOR
            return FLOOR + (SUP - FLOOR) * (y_flight - y) / 4.0 - 0.12          # under the Stage Door flight
    return UP


def material(x, y):
    if palace(x, y):
        return "plaza_stone"
    r, th = polar(x, y)
    if r < R0 + 0.5 or (abs(th) <= HALF and r < RT) or in_bank(r, th):
        return "marble_dark"
    if height(x, y) < SUP - 0.05:
        return "cobble"
    return "plaza_stone"


nk.terrain(height, material)


def ground_details():
    # the orchestra floor: a dark disc, a gold ring and a crimson star where the princess was discovered
    nk.disc_on(FX, FY, R0 - 0.05, "marble_dark", lift=0.04, seg=48, rings=3)
    nk.disc_on(FX, FY, R0 - 0.5, "gold", lift=0.05, inner=R0 - 0.7, seg=48, rings=1)
    nk.disc_on(FX, FY, 2.6, "velvet_red", lift=0.055, seg=32, rings=1)
    for k in range(8):
        a = k / 8 * TAU
        pts = [(FX + 2.6 * math.cos(a - 0.2), FY + 2.6 * math.sin(a - 0.2)), (FX + 4.6 * math.cos(a), FY + 4.6 * math.sin(a)),
               (FX + 2.6 * math.cos(a + 0.2), FY + 2.6 * math.sin(a + 0.2))]
        nk.add([(x, y, FLOOR + 0.06) for x, y in pts], [[0, 1, 2]], "gold")
    # red carpets: the Row from the gate, Encore Walk all the way down to Supper Row, the Witch Walk alley
    yc = (ROW_N + ROW_S) / 2 - 1.0
    rp.carpet([(SEAM_X - 1.1, yc), (P["witch_x"], yc)], 2.6, "velvet_red", lift=0.05)
    for s in (-1, 1):
        rp.carpet([(SEAM_X - 1.1, yc + s * 1.4), (P["witch_x"], yc + s * 1.4)], 0.16, "gold", lift=0.06)
    xe = (FRONT_X + SEAM_X) / 2
    rp.carpet([(xe, ROW_S - 2.0), (xe, SOUTH_Y - 0.5), (xe - 4.5, CLUB_Y + 5.0), (CX + 18, CLUB_Y + 5.0)], 2.4,
               "velvet_red", lift=0.05)
    rp.carpet([(xe, SOUTH_Y - 0.5), (xe, WALL_Y + 8.0)], 2.4, "velvet_red", lift=0.05)     # on into the south-east garden
    for s in (-1, 1):
        rp.carpet([(xe + s * 1.3, ROW_S - 2.0), (xe + s * 1.3, WALL_Y + 8.0)], 0.14, "gold", lift=0.06)
    rp.carpet([(P["witch_x"], SEAM_Y - 0.1), (P["witch_x"], ROW_N - 1.0)], 2.2, "velvet_red", lift=0.05)
    # the cross-walk between the banks: a band of dark marble with a gold line
    pts = [(FX + (RT + P["crosswalk"] / 2) * math.cos(a), FY + (RT + P["crosswalk"] / 2) * math.sin(a))
           for a in [math.radians(d) for d in range(-62, 64, 4)]]
    rp.carpet(pts, P["crosswalk"] - 0.6, "marble_dark", lift=0.04)
    # the hub gate apron and Supper Row's centre line
    nk.pave([(SEAM_X - 4.1, -43.6), (SEAM_X + 0.4, -43.6), (SEAM_X + 0.4, -36.4), (SEAM_X - 4.1, -36.4)], "marble_dark", lift=0.045)
    rp.carpet([(FRONT_X - 0.5, (SOUTH_Y + CLUB_Y) / 2 - 0.5), (WALL_X + 2.6, (SOUTH_Y + CLUB_Y) / 2 - 0.5)], 0.3, "gold", lift=0.05)


# ================================================================ 2. STRUCTURES PEOPLE STAND ON
def rail_lamps(points, z, pitch=None, skip=()):
    """Triple-globe standards on the piers of a balustrade along `points` (2D), every `pitch` metres."""
    pitch = pitch or P["lamp_pitch"]
    n = 0
    for a, b in zip(points, points[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(L / pitch))
        for i in range(k + 1 if b == points[-1] else k):
            t = i / k
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if any(math.hypot(x - sx, y - sy) < sr for sx, sy, sr in skip):
                continue
            rp.pier_lamp(x, y, z + 1.0)
            n += 1
    return n


SWAGS = []


def bowl():
    seats, asset = rp.seating_bank((FX, FY), R0, ROWS, TREAD, RISE, FLOOR, (-HALF, HALF), P["aisles"], aw=P["aisle_w"],
                                   focus=(SX + 2.0, FY), use_asset=A["court_kit"])
    if not asset:
        for a in AISLES:
            rp.aisle((FX, FY), a, R0, RT, FLOOR, UP, width=P["aisle_w"])
    # the low gilt rail round the back of the lower bank, open at the aisle heads, with lamps on its piers
    gaps = [(a - math.asin(1.9 / (RT + 0.4)), a + math.asin(1.9 / (RT + 0.4))) for a in AISLES]
    for s0, s1 in rp._spans(-HALF, HALF, gaps):
        n = max(1, int(math.degrees(s1 - s0) / 6))
        pts = [(FX + (RT + 0.35) * math.cos(s0 + (s1 - s0) * i / n), FY + (RT + 0.35) * math.sin(s0 + (s1 - s0) * i / n))
               for i in range(n + 1)]
        rp.rails(pts, UP, post=3.0)
        rail_lamps([pts[0], pts[-1]] if len(pts) == 2 else pts[::2] + ([pts[-1]] if len(pts) % 2 == 0 else []), UP)
        SWAGS.append(rp.swag_rail(pts[::2] + ([pts[-1]] if len(pts) % 2 == 0 else []), UP, 99.0))
    # the two side walls of the house: stepped velvet-panelled cheeks along the rays
    for deg in (P["half_deg"], -P["half_deg"]):
        a = math.radians(deg)
        r_end = RT if deg > 0 else (FY - SOUTH_Y) / math.sin(-a)
        steps = [R0 + k * TREAD for k in range(ROWS + 1)]
        for k in range(ROWS):
            ra, rb = steps[k], steps[k + 1]
            p, q = at_r(ra, a), at_r(rb, a)
            zt = FLOOR + RISE * (k + 1) + 1.0
            rp.wall_face(p.xy, q.xy, FLOOR - 0.4, FLOOR - 0.4, zt, zt, "revue_ivory", thick=0.5, collide=False)
            rp.balustrade(p.xy, q.xy, zt - 1.0, collide=False)
            c = (p + q) / 2
            M = rp.frame((c.x, c.y, FLOOR), a + (PI if deg > 0 else 0))
            nk.box((0.6, 0.08, max(0.4, zt - FLOOR - 1.6)), M @ V(0, -0.28, 0.3), "velvet_red", yaw=rp.yaw_of(M))
        if deg < 0 and r_end > RT:
            p, q = at_r(RT, a), at_r(r_end, a)
            rp.wall_face(p.xy, q.xy, FLOOR - 0.4, FLOOR, UP, UP, "revue_ivory", thick=0.5, collide=False)
            rp.balustrade(p.xy, q.xy, UP)
        # the cheek keeps walkers on both sides apart from the seat blocks: it stands on a drop (the bank against the
        # -2 wing floor on the stage side, against the +4 plateau beyond Supper Row's flight), so its collider must
        # rise above the HIGHER floor (the stepped walls above end at the bank's own height and let one walk
        # off the plateau into the velvet: trap at (-66, 49))
        rp.collide_strip(at_r(R0 - 0.3, a).xy, at_r(RT + 0.3, a).xy, 0.7, FLOOR - 1.0, UP + 1.0, ext=0.2)
        nk.occluder(tuple(at_r(R0 + 3 * TREAD, a).xy), tuple(at_r(RT, a).xy), FLOOR, FLOOR + 3.0)
        for r in (R0 + 4 * TREAD, R0 + 8 * TREAD):
            p = at_r(r, a)
            rp.pier_lamp(p.x, p.y, tier_z(r) + 1.0, h=1.1)
        for r in (RT + 0.8,):                              # cypresses at the cheek heads
            p = at_r(r, a + (0.06 if deg > 0 else -0.06))
            rp.cypress(p.x, p.y, UP, R.uniform(*P["cypress_h"]), lod=0)
    return seats + upper_bank()


def upper_bank():
    """The grand circle: a second curved bank above the cross-walk, its arcaded back wall facing Encore Walk."""
    F = (FX, FY)
    span = (UA0, UA1)
    seats, asset = rp.seating_bank(F, RU0, P["up_rows"], P["up_tread"], P["up_rise"], UP, span, P["up_aisles"],
                                   aw=P["aisle_w"], focus=(SX + 2.0, FY), back_wall=True, wall_h=P["up_wall_h"],
                                   use_asset=A["court_kit"])
    if not asset:
        for a in rp.bank_aisles(span, P["up_aisles"]):
            rp.aisle(F, a, RU0, RU1, UP, UPTOP, width=P["aisle_w"])
    # retaining wall under the bank's back, from the street up to the plateau, an arc round to Supper Row
    a_s = math.asin(max(-1.0, (SOUTH_Y - FY) / RB))
    n = max(6, int((UA1 - a_s) * RB / 3.4))
    pts = [at_r(RB + 0.2, a_s + (UA1 - a_s) * i / n) for i in range(n + 1)]
    ztop = UP + 0.05 if asset else UPTOP + 0.05
    for p, q in zip(pts, pts[1:]):
        zb = min(park.base(0, p.y), park.base(0, q.y))
        rp.wall_face(p.xy, q.xy, zb - 0.6, zb - 0.6, ztop, ztop, "revue_ivory", thick=0.6)
        nk.occluder(tuple(p.xy), tuple(q.xy), zb, ztop)
        yw = math.atan2(q.y - p.y, q.x - p.x)                 # break the face: a pilaster, a course, a sunk panel
        o = V(math.sin(yw), -math.cos(yw), 0.0) * 0.36
        nk.box((0.5, 0.25, ztop - zb + 0.6), V(p.x, p.y, zb - 0.6) + o, "marble", yaw=yw)
        nk.box(((q - p).length, 0.2, 0.22), V((p.x + q.x) / 2, (p.y + q.y) / 2, ztop - 0.5) + o, "gold", yaw=yw)
        if ztop - zb > 2.2:
            nk.box(((q - p).length - 1.4, 0.06, ztop - zb - 1.6), V((p.x + q.x) / 2, (p.y + q.y) / 2, zb + 0.5) + o * 0.92,
                   "velvet_red", yaw=yw)
    wall_top = UPTOP + (P["up_wall_h"] if asset else 0.0)
    # the asset's own back wall (and the 8 m terrain cliff behind it) is no collider and the retaining wall's stops at
    # +4: from the top row one walked through the ivory and down behind it into the shop lots, with no way back
    for p, q in zip(pts, pts[1:]):
        pa, pb = at_r(RU1 + 0.25, math.atan2(p.y - FY, p.x - FX)), at_r(RU1 + 0.25, math.atan2(q.y - FY, q.x - FX))
        rp.collide_strip(pa.xy, pb.xy, 0.8, UP - 1.0, UPTOP + 1.5, ext=0.3)
    top = [tuple(at_r(RB - 0.25, UA0 + (UA1 - UA0) * i / n).xy) for i in range(n + 1)]
    if not asset:
        rp.rails(top, UPTOP, post=3.0)
    rail_lamps(top, wall_top - 1.0 + 0.1)
    # the cheek at the bank's ends: stepped ivory walls along the end rays
    for a in (UA0 - 0.006, UA1 + 0.006):
        for k in range(P["up_rows"]):
            p, q = at_r(RU0 + k * P["up_tread"], a), at_r(RU0 + (k + 1) * P["up_tread"], a)
            zt = UP + P["up_rise"] * (k + 1) + 1.0
            rp.wall_face(p.xy, q.xy, UP - 0.4, UP - 0.4, zt, zt, "revue_ivory", thick=0.45, collide=True)
        p = at_r(RU0 - 0.6, a + (0.05 if a > 0 else -0.05))
        rp.cypress(p.x, p.y, UP, R.uniform(*P["cypress_h"]))
    # the flanks: a crimson drape and a swag on every step of the cheek walls, facing the cross-walk
    for a, sg in ((UA0 - 0.006, -1), (UA1 + 0.006, 1)):
        for k in range(P["up_rows"]):
            p, q = at_r(RU0 + k * P["up_tread"], a), at_r(RU0 + (k + 1) * P["up_tread"], a)
            zt = UP + P["up_rise"] * (k + 1) + 1.0
            c = (p + q) / 2
            M = rp.frame((c.x, c.y, 0.0), a + (PI if sg > 0 else 0.0))
            hw = P["up_tread"] / 2 - 0.05
            rp.curtain(-hw, hw, -0.3, UP - 0.2, zt - 0.35, "velvet_red", 2, amp=0.05, M=M)
            rp.swag(-hw - 0.05, hw + 0.05, -0.36, zt - 0.2, 0.15, "velvet_red", M, band=0.18, nu=6, nv=3)
    # the back wall seen from the house: recessed lit bays between the aisle heads
    n = max(1, int((UA1 - UA0) * RU1 / 3.4))                 # over the asset's blind arches (one every 3.4 m)
    nbay = 0
    for i in range(n):
        a = UA0 + (UA1 - UA0) * (i + 0.5) / n
        p = at_r(RU1 - 0.1, a)
        M = rp.frame((p.x, p.y, 0.0), a - PI / 2)
        rp.window_bay(M, 1.6, max(0.6, P["up_wall_h"] * 0.62 - 0.8), UPTOP + 0.45, chand=False, depth=0.28)
        nbay += 1
    print("REVUE upper bank back-wall bays", nbay)
    # the bulbs along each riser (a line of light on every row of the grand circle)
    for k in range(0 if asset else P["up_rows"]):
        r = RU0 + k * P["up_tread"] - 0.03
        rp.lights_on(rp.arc(F, r, UA0, UA1, 24, z=UP + P["up_rise"] * (k + 1) - 0.08), 0.5, 0.05)
    return seats


def stage_house():
    rp.stage(STAGE_BACK, STAGE_FRONT, FY - SH, FY + SH, SZ, FLOOR, flight_in=2.9)
    pros = rp.proscenium(CX - P["pros_offset"], FY, FLOOR, EAST, use_asset=A["proscenium"], width=P["pros_width"],
                         opening=P["pros_opening"], depth=P["pros_depth"], lobes=P["pros_lobes"],
                         floor_h=SZ - FLOOR - 0.03, apron=0.0, foot_spacing=0.0, openness=0.8)
    apex = FLOOR + pros["height"]
    print("REVUE proscenium curtain line", pros.get("curtain_line"), "stage floor", pros.get("stage_floor"))
    W = P["pros_width"]
    # the shell's south pier foot stands in the Stage Door Yard as a bare lacquer block (review r2 #11):
    # wrap it in an ivory stage-door porch facing the yard
    rp.stage_door_porch(CX - P["pros_offset"], FY - W / 2 - 0.45, FLOOR, SOUTH, w=4.2, d=3.7, h=4.4)
    for sg in (-1, 1):
        rp.pylon(STAGE_FRONT + 0.8, FY + sg * P["pylon_dy"], FLOOR, P["pylon_h"], EAST)
    # the upstage drop: deep crimson with a gold sunburst
    M = rp.frame((STAGE_BACK + 1.2, FY, SZ), EAST)
    rp.curtain(-SH + 1.2, SH - 1.2, 0.0, 0.0, 8.4, "velvet_red", 10, amp=0.2, M=M)
    for j in range(13):
        a = PI * j / 12
        rp.slab([(0, 4.2), (0.35 * math.cos(a + 0.12) * 4, 4.2 + 0.35 * math.sin(a + 0.12) * 4),
                 (4.6 * math.cos(a), 4.2 + 4.6 * math.sin(a)), (0.35 * math.cos(a - 0.12) * 4, 4.2 + 0.35 * math.sin(a - 0.12) * 4)],
                -0.45, -0.38, "gold", M)
    nk.torus(1.3, 0.12, M @ V(0, -0.5, 4.2), "gold", seg=24, sides=4, rot=(PI / 2, 0, 0), yaw=EAST)
    # fly bar with stage lanterns over the apron
    Mf = rp.frame((CX + 1.0, FY, SZ), EAST)
    nk.tube([Mf @ V(-SH, 0, 9.6), Mf @ V(SH, 0, 9.6)], 0.07, "gold", sides=6)
    for i in range(9):
        p = Mf @ V(-8 + i * 2, 0, 9.25)
        nk.cyl(0.2, 0.4, p, "iron", seg=8, r2=0.13)
        rp.octa(p, 0.14, ("neon_pink", "window_warm", "neon_pink")[i % 3], sz=0.6)
    nk.light((CX + 1.2, FY, SZ + 6.5), "#ffd0e0", 1.6, 18)
    nk.light((CX - 5.0, FY, SZ + 4.0), "#ff8fb0", 1.0, 12)
    nk.light((STAGE_FRONT + 6, FY, FLOOR + 3.0), "#ffc48a", 1.0, 16)
    nk.emitter("sparkle", (CX - 1, FY, apex + 2), radius=6)
    nk.emitter("mist", (CX - 3, FY - 4, SZ + 0.6), radius=4)
    nk.emitter("mist", (CX - 3, FY + 4, SZ + 0.6), radius=4)
    return apex


PROM_Z, PROM_BOW, SWAG_PITCH, PROM_D = P["promenade"]
PROM_X = (ray_x(SOUTH_Y, -P["half_deg"]), x_arc(SOUTH_Y))      # the retaining wall between plateau and Supper Row


def prom_rim(x):
    """The head of the retaining wall between the plateau and Supper Row: it bows south in an S (review r3 #12;
    it was a straight line with only the landing bowed)."""
    t = min(1.0, max(0.0, (x - PROM_X[0]) / (PROM_X[1] - PROM_X[0])))
    return SOUTH_Y - max(0.0, PROM_BOW * (math.sin(PI * t) + 0.3 * math.sin(TAU * t)))


def prom_edge(x):
    """South edge of the promenade landing: PROM_D below the bowed rim, all the way along."""
    return prom_rim(x) - PROM_D


def retaining():
    """The walls between the levels: arcaded ivory stone with lit bays, balustrades on top; between the
    plateau and Supper Row the promenade steps down twice (+4, a bowed +2 landing, 0) under swagged rails."""
    xw = ray_x(NORTH_WALL_Y, P["half_deg"])
    rp.arcade_face((PAL_X, NORTH_WALL_Y), (xw, NORTH_WALL_Y), FLOOR, UP, SOUTH, spill=True)
    xa, xb = PROM_X
    n = 12
    xs = [xa + (xb - xa) * i / n for i in range(n + 1)]
    for x0, x1 in zip(xs, xs[1:]):                          # the bowed belly of the plateau: deck strips, ivory to the ground
        r0, r1 = (x0, prom_rim(x0) - 0.3), (x1, prom_rim(x1) - 0.3)
        nk.deck([r0, r1, (x1, SOUTH_Y + 0.3), (x0, SOUTH_Y + 0.3)], UP + 0.02, "plaza_stone", to_ground=True, side="revue_ivory")
        rp.collide_seg(r0, r1, 0.4, SUP - 0.5, UP - 0.2)
        yw = math.atan2(r1[1] - r0[1], r1[0] - r0[0])
        nk.box((math.hypot(x1 - x0, r1[1] - r0[1]) + 0.05, 0.3, 0.25), ((x0 + x1) / 2, (r0[1] + r1[1]) / 2 - 0.15, UP - 0.6), "gold",
               yaw=yw)
    nk.occluder((xa, SOUTH_Y), (xb, SOUTH_Y), SUP, UP)
    m = max(2, int((xb - xa - 4.9) / P["lamp_pitch"]))
    rim = [(x, prom_rim(x) + 0.05) for x in (xa + 4.6 + (xb - 0.3 - xa - 4.6) * i / m for i in range(m + 1))]
    rp.rails(rim, UP)
    rail_lamps(rim, UP)
    nsw = rp.swag_rail(rim, UP, SWAG_PITCH)
    # the landing at +2 below the rim, following its bow: deck strips with their ivory faces to the ground, a
    # balustrade with lamps and swags
    xs = [xa + 0.4 + (xb - xa - 0.8) * i / n for i in range(n + 1)]
    for x0, x1 in zip(xs, xs[1:]):
        nk.deck([(x0, prom_edge(x0)), (x1, prom_edge(x1)), (x1, prom_rim(x1) - 0.25), (x0, prom_rim(x0) - 0.25)], PROM_Z,
                "plaza_stone", to_ground=True, side="revue_ivory")
    edge = [(x, prom_edge(x) + 0.3) for x in xs]
    rp.rails(edge[2:], PROM_Z)
    rail_lamps(edge[2::2], PROM_Z)
    nsw += rp.swag_rail(edge[2:], PROM_Z, SWAG_PITCH)
    rp.lights_on([V(x, prom_edge(x) - 0.05, PROM_Z - 0.15) for x in xs], 0.4, 0.07)
    # its flight down to Supper Row at the west end
    ys = SOUTH_Y - 1.15
    run = (PROM_Z - SUP) / 0.1667 * 0.3
    nk.stairs((xa + 0.4 - run, ys, SUP), (xa + 0.4, ys, PROM_Z), 1.7, "velvet_red", rise=0.1667, side="revue_ivory")
    rp.balustrade((xa + 0.4 - run, ys - 0.95), (xa + 0.4, ys - 0.95), SUP, collide=False)
    # roses spilling over the rim, in threes
    x = xa + 6.0
    while x < xb - 2.0:
        for d in (-0.7, 0.0, 0.7):
            nk.put("bush_rose", x + d, prom_rim(x) + 0.9 + abs(d) * 0.4, R.uniform(0, 6), 1.0)
        x += 5.5
    return nsw


def stairs_and_landings():
    # (the Grand Stair up to the palace terrace is the palace asset's; its foot is GS_X0 on the Row)
    nrail = [(GS_X0, NORTH_WALL_Y + 0.3), (ray_x(NORTH_WALL_Y + 0.3, P["half_deg"]), NORTH_WALL_Y + 0.3)]
    rp.balustrade(nrail[0], nrail[1], UP)
    SWAGS.append(rp.swag_rail(nrail[::-1], UP, SWAG_PITCH))           # hung over the yard
    # the Stage Door flight: from the yard (-2) up to Supper Row (0), as broad as the yard
    yf = SOUTH_Y + 4.5
    xa, xb = PAL_X + 1.0, ray_x(yf, -P["half_deg"]) - 0.3
    nk.stairs(((xa + xb) / 2, yf, FLOOR), ((xa + xb) / 2, SOUTH_Y + 0.1, SUP), xb - xa, "plaza_stone", rise=0.1667,
              side="revue_ivory")


def crown_rail():
    """The Crown Rail: a stair from the Row up beside the gate to a gilt balcony at the head of Encore Walk;
    the nook looks west down the length of the Row's marquees."""
    Z = CRZ
    y = ROW_S - 1.0 - 1.6
    xs = FRONT_X - 10.3
    nk.stairs((xs, y, UP), (FRONT_X + 0.3, y, Z), 3.2, "velvet_red", rise=0.1667, side="revue_ivory")
    nk.collider_box((xs + FRONT_X) / 2 + 1.0, y, FRONT_X - xs - 1.8, 3.2, 0.0, z0=UP - 1.0, z1=UP + 0.6)
    rp.wall_face((xs, y + 1.7), (FRONT_X + 0.3, y + 1.7), UP - 0.5, Z - 0.5, UP + 1.0, Z + 1.0, "revue_ivory", thick=0.3)
    for k in range(5):                                    # its face to the Row: gilt-framed crimson panels
        t = (k + 0.5) / 5
        px, pz = xs + (FRONT_X + 0.3 - xs) * t, UP + (Z - UP) * t
        nk.box((1.6, 0.05, max(0.5, pz - UP - 0.4)), (px, y + 1.86, UP + 0.2), "velvet_red")
        nk.box((1.8, 0.04, 0.12), (px, y + 1.87, max(UP + 0.7, pz - 0.2)), "gold")
    nk.tube([V(xs, y + 1.7, UP + 1.05), V(FRONT_X + 0.3, y + 1.7, Z + 1.05)], 0.06, "gold", sides=5)
    # the stair head's blank end, the second thing seen inside the gate (review r3 #16): a lit poster niche
    if Z - UP > 3.6:
        rp.poster_niche(rp.frame((FRONT_X + 0.34, y, UP), EAST), w=2.0, h=min(2.9, Z - UP - 1.2), z0=0.5, art=P["pier_poster"])
        rp.side_dress((FRONT_X + 0.3, y - 1.6), (FRONT_X + 0.3, y + 1.6), UP, Z - 0.45, EAST, pitch=3.2, off=0.02)
    x0, x1 = FRONT_X - 0.1, FRONT_X + 6.1
    y0, y1 = y - 6.4, y + 2.2
    poly = [(x0, y0), (x1 - 1.0, y0), (x1, y0 + 1.7), (x1, y1), (x0, y1)]
    nk.deck(poly, Z, "plaza_stone", thick=0.45, side="gold")
    for cx, cy in ((x1 - 1.0, y0 + 0.2), (x1 - 0.2, y1 - 0.2), (x0 + 0.2, y1 - 0.2), (x0 + 0.2, y0 + 0.2), (x1 - 0.2, (y0 + y1) / 2)):
        zb = park.base(0, cy)
        rp.column(cx, cy, Z - 0.45 - zb, r=0.22, mat="marble", z=zb)
        nk.collider_circle(cx, cy, 0.4, z0=zb - 1, z1=Z - 0.5)
    rail = [(x0 + 0.2, y + 1.6), (x0 + 0.2, y1 - 0.1), (x1 - 0.1, y1 - 0.1), (x1 - 0.1, y0 + 1.7), (x1 - 1.0, y0 + 0.1),
            (x0 + 0.1, y0 + 0.1), (x0 + 0.1, y - 1.7)]
    rp.rails(rail, Z)
    rail_lamps(rail, Z, pitch=3.0)
    SWAGS.append(rp.swag_rail(rail[::-1], Z, SWAG_PITCH))
    rp.lights_on([V(px, py, Z - 0.3) for px, py in poly + poly[:1]], 0.3, 0.07)
    rp.crown(0, Z + 1.4, 1.6, rp.frame((x1 + 0.1, (y0 + y1) / 2, 0), EAST), y=-0.1)
    plant("urn", x0 + 0.8, y0 + 0.8, Z, 0, prop="flower_urn", height=1.3, planting="trailing")
    nk.put("candelabra", x1 - 0.8, y0 + 2.2, ref=Z)
    for d in (-0.6, 0.0, 0.6):
        nk.put("bush_rose", x0 + 3.0 + d, y0 + 0.6, R.uniform(0, 6), 0.9, ref=Z)
    nk.light((x0 + 3.0, y, Z + 2.2), "#ffb0c8", 0.8, 8)
    # the web nook builds a bench and a 4 m screen 1.45 m behind the mark: back against the east rail,
    # facing west along the Row
    nk.date_spot("crown_rail", (x1 - 1.7, y - 0.2, Z), WEST, name="The Crown Rail", style="balcony")


def bridge_to_club():
    xb = (WALL_X + PAL_X) / 2 + 0.8
    # a short flight on the terrace lifts the bridge over the palace's south balustrade
    zb = PAL + 1.6
    y0 = SOUTH_Y + 1.2
    run = (zb - PAL) / 0.1667 * 0.3
    nk.stairs((xb, y0 + run, PAL), (xb, y0, zb), 3.4, "velvet_red", rise=0.1667, side="revue_ivory")
    nk.collider_box(xb, (y0 + run * 0.5 + SOUTH_Y) / 2, 3.4, y0 + run * 0.5 - SOUTH_Y, z0=PAL - 1.0, z1=PAL + 0.75)
    top = nk.bridge((xb, y0, zb), (xb, CLUB_Y - 0.8, CLUB), 3.6, WALL, hump=0.5, deck_mat="velvet_red",
                    parapet=1.0, parapet_mat="revue_ivory", spring=4.6, segs=12)
    for t in (0.0, 0.5, 1.0):
        for s in (-1, 1):
            p = V(xb + s * 1.65, y0 + (CLUB_Y - 0.8 - y0) * t, top(t) + 1.0)
            rp.pier_lamp(p.x, p.y, p.z, h=0.9)
    for s in (-1, 1):
        nk.tube([V(xb + s * 1.62, y0 + (CLUB_Y - 0.8 - y0) * k / 12, top(k / 12) + 1.02)
                 for k in range(13)], 0.06, "gold", sides=5)
    return xb


# ================================================================ 3. BUILDINGS
BUILDINGS = []


def building(kind, x, y, z, yaw, **kw):
    """An asset_theatre building, checked (positive width and depth: review r2's inside-out perfumery) and
    registered (walls, walks, stairs, rails, bulbs)."""
    w, d = kw.get("width"), kw.get("depth")
    for v in (w, d, kw.get("r")):
        assert v is None or v > 0.5, f"{kind} at ({x:.1f}, {y:.1f}) has non-positive size {kw}"
    res = getattr(TH, kind)(x, y, z, yaw, **kw)
    rp.asset_result(res)
    BUILDINGS.append((kind, res))
    return res


def signs_of(res, name, blade_text=None, poster=None):
    """Name the asset building: its marquee letterboard, the faces of its blade, poster cases as BILLBOARDs."""
    mq = res.get("marquee")
    if mq:
        sg = mq["sign"]
        nk.sign(name, sg["pos"], sg["yaw"], sg["w"], max(0.5, sg["h"]), style="marquee")
    bl = res.get("blade")
    if bl and blade_text:
        for f in bl["faces"]:
            nk.sign(blade_text, f["pos"], f["yaw"], f["w"], f["h"], style="marquee")
    for k, pc in enumerate(res.get("posters", [])):
        if poster:
            nk.billboard(poster, pc["pos"], pc["yaw"], pc["w"], pc["h"])


def marquee_row():
    """The north frontage: three asset theatres, the perfumery shopfront by the hub gate, the attic screen
    behind them and the triumphal attic over the Witch Walk."""
    out = {}
    d = min(P["theatre_depth"], SEAM_Y - ROW_N - 0.2)
    for k, (name, x0, x1, poster, opts) in enumerate(P["theatres"]):
        res = building("theatre", (x0 + x1) / 2, ROW_N, UP, SOUTH, width=x1 - x0, depth=d, seed=P["seed"] + k, **opts)
        signs_of(res, name, name.split()[-1].upper(), poster)
        if rp.nklight is not None and hasattr(rp.nklight, "window_spill"):
            rp.nklight.window_spill((x0, ROW_N), (x1, ROW_N), UP, bay=3.5, depth=3.5, out=(0.0, -1.0), intensity=0.5)
        out[name] = res
    # Encore Perfume: a bulb-canopied shopfront between The Velvet Revue and the hub gate
    px0, px1, pd = P["perfumery"]
    pd = min(pd, SEAM_Y - ROW_N - 0.4)
    res = building("shopfront", (px0 + px1) / 2, ROW_N, UP, SOUTH, width=px1 - px0, depth=pd, canopy="bulb", crest="crown",
                   seed=P["seed"] + 7)
    signs_of(res, "Encore Perfume")
    out["perfumery"] = res
    # the theatres' side walls (review r3 #17): pilasters and a gold cornice wherever a side shows above its
    # neighbour; the two sides of the Witch Walk alley (#7) also get crimson lacquer panels over a dark base
    wxa, wcl = P["witch_x"], park.portal("witch_walk")["width"]
    ths = [(x0, x1, out[name]["anchors"]["cornice"][2]) for name, x0, x1, _, _ in P["theatres"]]
    nside = 0
    for k, (x0, x1, top) in enumerate(ths):
        for x, yaw, nbr in ((x0, WEST, [t for t in ths if abs(t[1] - x0) < 1.0]), (x1, EAST, [t for t in ths if abs(t[0] - x1) < 1.0])):
            zn = max([t[2] for t in nbr] + [UP])
            if x <= -80.0 + 0.5:
                zn = max(zn, PAL)                                # the palace's north block stands against the Lyric
            if abs(x - px0) < 1.0:
                zn = max(zn, out["perfumery"].get("height", UP + 8.0))     # Encore Perfume against The Velvet Revue
            alley = abs(x - wxa) < wcl / 2 + 3.0 and zn <= UP
            if top - zn < 1.0:
                continue
            a, b = (x, ROW_N + 0.25), (x, ROW_N + d - 0.1)
            if yaw == EAST:
                a, b = b, a
            pn, base = P["alley_panel"] if alley else (0.0, 0.0)
            nside += rp.side_dress(a, b, zn, top, yaw, pitch=P["side_pitch"], panels=pn, base=base)
    print("REVUE theatre side bays", nside)
    # the attic screen along the north border, behind the roofs (hides Hexwood), open over the alley ...
    wx, cl = P["witch_x"], park.portal("witch_walk")["width"]
    a, b = (-80.0, SEAM_Y + 0.2), (SEAM_X, SEAM_Y + 0.2)
    g0 = wx - cl / 2 - a[0] - 1.0
    rp.attic_screen(a, b, UP, UP + P["screen_up"], SOUTH, gaps=((g0, g0 + cl + 2.0),), lintel=False)
    # ... and closed above the gate by the Row's tallest piece: a bulb-lined arch, a fan crest, two pennants
    z0, z1, cw = P["witch_arch"]
    out["witch_top"] = rp.witch_arch(wx, SEAM_Y - 0.3, cl, z0, z1, SOUTH, crest_w=cw)
    nk.garland((wx - 3.4, ROW_N - 1.5, UP + 6.5), (wx + 3.4, ROW_N - 6.5, UP + 6.5), 0.8, 0.5, colors=("bulb", "neon_pink", "bulb"))
    nk.garland((wx + 3.4, ROW_N - 1.0, UP + 6.0), (wx - 3.4, ROW_N - 7.0, UP + 6.0), 0.8, 0.5, colors=("bulb", "neon_pink", "bulb"))
    return out


def encore_walk():
    """Encore Walk: two long supper-club fronts (three bulb-gabled vaults each, a taller fan gable in the middle)
    between the street and the grand circle, a carpet stair up between them; the hub wall's inner face an
    arcade of lit bays in two storeys all the way down to the south wall."""
    y0, y1 = P["encore_lot_y"]
    sw = P["encore_stair_w"]
    L = (y0 - y1 - sw) / 2
    out = []
    for i in range(2):
        ya = y0 - i * (L + sw)
        yb = ya - L
        cy = (ya + yb) / 2
        xa = x_arc(FY) if yb <= FY <= ya else max(x_arc(ya), x_arc(yb))
        depth = FRONT_X - xa - 0.4
        z = park.base(0, cy) + 0.3
        res = building("supper_club", FRONT_X, cy, z, EAST, width=L, depth=depth, storeys=P["encore_storeys"],
                       barrels=P["encore_barrels"], colour=P["encore_colours"][i], seed=P["seed"] + 20 + i, tables=2)
        # a rusticated plinth under the lower end (the street falls 4 m along the Walk)
        nk.box((depth, L, 2.6), (FRONT_X - depth / 2, cy, z - 2.6), "marble_dark")
        M = rp.frame((FRONT_X, cy, z), EAST)
        zr = res["anchors"]["terrace"][2] - z
        nb = P["encore_barrels"]
        sp = L / nb
        for k in range(nb):                       # the gables facing the house: bulb arches and lit lunettes
            xc = -L / 2 + sp * (k + 0.5)
            r = sp / 2 - 0.1
            hh = min(r, 3.2)
            Mb = rp.frame(M @ V(xc, depth + 0.3, 0), EAST + PI)
            rp.lights_on([Mb @ V((r + 0.12) * math.cos(PI * j / 14), -0.12, zr + (hh + 0.12) * math.sin(PI * j / 14))
                          for j in range(15)], 0.34, 0.07)
            rp.arched_panel(r * 1.1, 0.0, "revue_window", Mb, y=-0.04, z0=zr + 0.3, seg=8)
            nk.tube([Mb @ V(r * math.cos(PI * j / 10), -0.08, zr + hh * math.sin(PI * j / 10)) for j in range(11)], 0.07, "gold",
                    sides=4)
        rp.fan_crest(M, zr + 0.2, 2.6, segs=8, y=-0.35)            # the taller centre gable over the terrace
        # its outer end wall (north for the first, south for the second: not the sides of the 3 m carpet stair)
        ye, yaw_e = (ya, NORTH) if i == 0 else (yb, SOUTH)
        rp.side_dress((FRONT_X - depth, ye), (FRONT_X, ye), z, res["anchors"]["terrace"][2], yaw_e, pitch=P["side_pitch"],
                      panels=min(P["alley_panel"][0], zr - 1.6))
        out.append((res, cy, z, L))
    # the carpet stair between them, up to a lit mirror niche on the grand circle's retaining wall
    yc = y0 - L - sw / 2
    zf = park.base(0, yc)
    run = (UP - zf) / 0.1667 * 0.3
    xr = x_arc(yc, RB + 0.2) + 0.4
    xh = max(FRONT_X - run, xr + 0.8)
    nk.stairs((FRONT_X + 0.2, yc, zf), (xh, yc, UP), sw - 0.2, "velvet_red", rise=0.1667, side="revue_ivory")
    nk.deck([(xr, yc - sw / 2 + 0.1), (xh, yc - sw / 2 + 0.1), (xh, yc + sw / 2 - 0.1), (xr, yc + sw / 2 - 0.1)], UP, "velvet_red",
            thick=0.4, side="gold")
    Mn = rp.frame((xr - 0.05, yc, UP), EAST)
    rp.mirror(Mn, 1.2, 2.2, 0.3)
    rp.arch_band(0.9, 2.5, 0.9, 0.2, 0.25, "gold", Mn, seg=8)
    rp.lights_on([Mn @ V(1.0 * math.cos(PI * j / 12), -0.2, 2.5 + 1.0 * math.sin(PI * j / 12)) for j in range(13)], 0.25, 0.06)
    for s in (-1, 1):
        rp.pier_lamp(FRONT_X + 0.4, yc + s * (sw / 2 + 0.3), zf, h=2.2, s=1.0, collide=True)
        rp.lights_on([V(FRONT_X + 0.2, yc + s * (sw / 2 - 0.15), zf + 1.0), V(xh, yc + s * (sw / 2 - 0.15), UP + 1.0)], 0.4, 0.06)
    # the hub wall's inner face: two storeys of lit bays from the Row to the south wall
    ya, yb = ROW_S - 2.4, WALL_Y + 1.5
    k = P["hub_bays"]
    for j in range(k):
        y_a, y_b = ya - j * (ya - yb) / k, ya - (j + 1) * (ya - yb) / k
        z0 = min(park.base(0, y_a), park.base(0, y_b)) if y_b > SOUTH_Y else SUP
        rp.arcade_face((SEAM_X, y_b), (SEAM_X, y_a), z0, z0 + 5.5, WEST, bay=3.0, thick=0.4, every=1, spill=True)
        rp.arcade_face((SEAM_X, y_b), (SEAM_X, y_a), z0 + 5.5, z0 + 10.0, WEST, bay=3.0, thick=0.4, every=1, collide=False,
                       lite=True, lod=P["outer_lod"], foot=0.0)          # (the storey over the guests' heads: light bays)
    y = ya - 1.0
    while y > SOUTH_Y + 0.5:
        z = park.base(0, y)
        rp.pier_lamp(SEAM_X - 0.9, y, z, h=3.6, s=1.3, collide=True)
        if not (yc - sw / 2 - 0.8 < y - 1.0 < yc + sw / 2 + 0.8):
            rp.pier_lamp(FRONT_X + 0.6, y - 1.0, park.base(0, y - 1.0), h=3.6, s=1.3, collide=True)
        y -= P["encore_lamp_pitch"]
    return out


def build_palace():
    """The palace behind the stage (asset_theatre.palace): its east front on palace_x from Supper Row to the
    Hexwood border, sunk to the Stage Door Yard south of the Grand Stair, a colonnade where the Row ends, the
    +10 roof terrace with three domes; lit windows on its back (the park's west face). Here: the north block
    over the Row's west end, the yard balcony, the belvedere (+13), roses and cypresses on the terrace."""
    domes = [(y - PAL_YC, PAL_D / 2, r) for y, r in P["palace_domes"]]
    res = TH.palace(PAL_X, PAL_YC, UP, EAST, width=PAL_W, depth=PAL_D, terrace_z=PAL - UP,
                    front_base=[(-PAL_W / 2 - 0.1, GS_Y - PAL_YC, FLOOR - UP)],
                    colonnade=(GS_Y + GS_W / 2 + 0.55 - PAL_YC, ROW_N + 0.05 - PAL_YC), stair_u=GS_Y - PAL_YC, stair_w=GS_W,
                    domes=domes, back_windows=True, seed=P["seed"] + 30, budget=16500)
    small_drums(res)
    assert PAL_W > 0 and PAL_D > 0
    BUILDINGS.append(("palace", res))
    rp.asset_result(res, collide=False)
    fp = res["footprint"]
    for a, b in zip(fp, fp[1:] + fp[:1]):                  # walls from the yard floor to under the terrace
        rp.collide_seg(a, b, 0.6, FLOOR - 1.0, PAL - 0.5)
        nk.occluder(a[:2], b[:2], FLOOR, PAL)
    for dm in res["domes"]:
        nk.collider_circle(dm["pos"][0], dm["pos"][1], dm["r"] + 0.5, z0=PAL - 1, z1=PAL + 6)
    # the Grand Stair (the asset's): nobody walks under its upper flight; cheeks keep guests off its sides
    nk.collider_box((GS_X0 - 5.0 + PAL_X) / 2, GS_Y, GS_X0 - 5.0 - PAL_X, GS_W, z0=UP - 1.0, z1=UP + 1.6)
    for sg in (-1, 1):
        rp.collide_seg((GS_X0 - 1.5, GS_Y + sg * (GS_W / 2 + 0.2)), (PAL_X, GS_Y + sg * (GS_W / 2 + 0.2)), 0.35, UP + 0.8, PAL + 1.5)
        rp.cypress(GS_X0 + 1.2, GS_Y + sg * (GS_W / 2 + 1.1), UP, R.uniform(*P["cypress_h"]), lod=0)
    nk.occluder((GS_X0, GS_Y), (PAL_X, GS_Y), UP - 0.5, UP + 2.5)
    hw = GS_W / 2                                         # the stair head to the terrace walk (over the terrain's lip)
    nk.walk([(PAL_X + 0.15, GS_Y - hw, PAL), (PAL_X + 0.15, GS_Y + hw, PAL), (PAL_X - 1.0, GS_Y + hw, PAL), (PAL_X - 1.0, GS_Y - hw, PAL)])
    # the north block over the Row's west end (x palace_x..-80), its front on the Row
    face_block((PAL_X, ROW_N), (-80.0, ROW_N), SOUTH, UP)
    rp.wall_face((-80.0, ROW_N), (-80.0, SEAM_Y), UP - 0.6, UP - 0.6, PAL, PAL, "revue_ivory", thick=0.8)
    north = [(PAL_X + 0.3, ROW_N + 0.4), (-80.4, ROW_N + 0.4), (-80.4, SEAM_Y - 0.2)]
    rp.rails(north, PAL)
    rail_lamps(north, PAL, pitch=6.0)
    # a balcony over the Stage Door Yard at +4
    yb0, yb1 = SOUTH_Y + 1.0, NORTH_WALL_Y - 22.0
    nk.deck([(PAL_X, yb0), (PAL_X + 1.8, yb0), (PAL_X + 1.8, yb1), (PAL_X, yb1)], FLOOR + 6.0, "plaza_stone", thick=0.4,
            side="gold", walkable=False)
    rp.balustrade((PAL_X + 1.6, yb0), (PAL_X + 1.6, yb1), FLOOR + 6.0, collide=False)
    for y in (yb0 + 0.5, (yb0 + yb1) / 2, yb1 - 0.5):
        nk.tube([V(PAL_X + 0.2, y, FLOOR + 4.6), V(PAL_X + 1.7, y, FLOOR + 5.6)], 0.06, "gold", sides=4)
    cd = 3.2                                              # the asset's colonnade depth: a fan crest on its roof
    rp.fan_crest(rp.frame((PAL_X + cd + 0.2, (ROW_N + GS_Y + GS_W / 2) / 2, PAL + 1.0), EAST), 0.0, 3.4, segs=10)
    nk.light((PAL_X + 1.5, -39.5, UP + 4.5), "#ffc477", 0.9, 12)
    # roses massed on the terrace's west rail, cypresses along it
    y = NORTH_WALL_Y + 2.0
    while y > SOUTH_Y + 2.0:
        for d in (-0.6, 0.0, 0.6):
            nk.put("bush_rose", WALL_X + 1.0, y + d, R.uniform(0, 6), 1.1, ref=PAL)
        rp.cypress(WALL_X + 1.3, y - 2.6, PAL, R.uniform(*P["cypress_h"]))
        y -= 7.5
    # the belvedere (+13) south of the great dome
    bx0, bx1, by0, by1 = P["belvedere"]
    nk.deck([(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)], BEL, "plaza_stone", to_ground=True, side="revue_ivory")
    sx = bx1 - 2.4
    nk.stairs((sx, by0 - (BEL - PAL) / 0.1667 * 0.3 - 0.4, PAL), (sx, by0 + 0.2, BEL), 3.0, "velvet_red", rise=0.1667,
              side="revue_ivory")
    brail = [(bx1 - 4.1, by0 + 0.2), (bx0 + 0.2, by0 + 0.2), (bx0 + 0.2, by1 - 0.2), (bx1 - 0.2, by1 - 0.2),
             (bx1 - 0.2, by0 + 0.2), (bx1 - 0.8, by0 + 0.2)]
    rp.rails(brail, BEL)
    rail_lamps(brail[:5], BEL, pitch=3.5)
    for x in (bx0 + 2.0, bx0 + 5.0):
        rp.umbrella(x, (by0 + by1) / 2, BEL, 1.8, 2.5)
        nk.put("cafe_table", x, (by0 + by1) / 2, ref=BEL)
    for sg in (-1, 1):
        rp.cypress(sx + sg * 2.2, by0 - 0.9, PAL, R.uniform(*P["cypress_h"]))
    nk.light((PAL_X - 6.0, (P["palace_domes"][0][0] + by0) / 2 - 4, PAL + 3.0), "#ffc477", 0.9, 12)
    return res["anchors"]["great_dome"][2], res


def small_drums(res):
    """Review r3 #15: the palace asset gives its small drums flat window cards (some unlit). Over each facet of a
    drum up to P["drum_bays"] in radius: a bay recessed 0.3 m with an amber back plane and a gold surround, as the
    great drum has. The facet layout is asset_theatre.dome's (windows per drum, chord, sill, spring)."""
    for dm in res["domes"]:
        r = dm["r"]
        if r > P["drum_bays"] or r > 4.0:          # (the asset details drums over 4 m itself)
            continue
        cx, cy, T = dm["pos"]
        nwin = max(8, int(r * 1.8))
        drum_h = r * 0.8
        chord = 2 * r * math.sin(PI / nwin)
        ww = min(1.6, chord * 0.48)
        sill, spring = drum_h * 0.18, drum_h - 0.55 - ww / 2
        for i in range(nwin):
            am = TAU * (i + 0.5) / nwin + EAST          # (the palace faces east)
            rr = r * math.cos(PI / nwin) + 0.02
            M = rp.frame((cx + rr * math.cos(am), cy + rr * math.sin(am), T + 0.6), am + PI / 2)
            rp.window_bay(M, ww, spring - sill, sill, curtains=False, chand=False, mullions=True, depth=0.3)


def face_block(a, b, face_yaw, zb, bay=3.4):
    """An arcaded ivory face of curtained, lit bays from a to b (2D), from zb up to the terrace."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    d = V((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    out = rp.face_vec(face_yaw)
    rp.wall_face(a, b, zb - 0.6, zb - 0.6, PAL + 0.05, PAL + 0.05, "revue_ivory", thick=0.8)
    nk.box((L + 0.6, 0.5, 0.45), V((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, PAL - 0.45) + out * 0.3, "gold", yaw=face_yaw)
    nk.box((L + 0.3, 0.3, 1.0), V((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zb - 0.4) + out * 0.42, "marble_dark", yaw=face_yaw)
    n = max(1, int(L / bay))
    storeys = max(1, int((PAL - zb) / 5.0))
    for i in range(n):
        c = V(a[0], a[1]) + d * (L * (i + 0.5) / n) + out * 0.42
        p = c + d * (L / n / 2)
        nk.box((0.5, 0.3, PAL - zb - 0.5), (p.x, p.y, zb), "marble", yaw=face_yaw)
        M = rp.frame((c.x, c.y, 0), face_yaw)
        hs = (PAL - zb) / storeys
        for k in range(storeys):
            rp.window_bay(M, min(2.2, L / n - 1.0), hs - 1.4 - min(2.2, L / n - 1.0) / 2, zb + k * hs + 0.5, mullions=True,
                          chand=k == 0)
    nk.occluder(a, b, zb - 0.6, PAL)


def supper_row():
    """Supper Row along the south wall: Stage Door Supper (roof terrace over the wall), two more clubs, the
    Orange Peel rotunda free-standing between them."""
    x0, x1 = P["club_x"]
    y0, y1 = WALL_Y, CLUB_Y
    H = P["club_h"]
    nk.deck([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], CLUB, "plaza_stone", to_ground=True, side="revue_ivory")
    M = rp.frame(((x0 + x1) / 2, y1, SUP), NORTH)
    L = x1 - x0
    n = 6
    nk.box((L + 0.4, 0.5, 0.45), M @ V(0, -0.15, CLUB - 0.5), "gold", yaw=NORTH)
    nk.box((L + 0.2, 0.3, 0.16), M @ V(0, -0.12, 4.7), "gold", yaw=NORTH)
    for i in range(n):
        x = -L / 2 + L * (i + 0.5) / n
        Mi = rp.frame(M @ V(x, -0.02, 0), NORTH)
        nk.box((0.5, 0.3, CLUB - 0.6), Mi @ V(L / n / 2, 0.0, 0.0), "marble", yaw=NORTH)
        rp.window_bay(Mi, 1.6, 2.0, 5.2, mullions=True, chand=False)
        if i == 4:
            continue
        rp.window_bay(Mi, 2.2, 2.0, 0.5, chand=True)
    rp.counter("STALL", "stage_door", "Stage Door Supper", rp.frame(M @ V(-L / 2 + L * 4.5 / n, -0.05, 0), NORTH), w=3.4)
    nk.sign("Stage Door Supper", M @ V(0, -0.45, CLUB - 1.3), NORTH, 7.0, 0.8, style="marquee")
    xb = (WALL_X + PAL_X) / 2 + 0.8
    rp.rails([(x0 + 0.4, y1 - 0.4), (xb - 1.9, y1 - 0.4)], CLUB)
    rp.rails([(xb + 1.9, y1 - 0.4), (x1 - 0.4, y1 - 0.4), (x1 - 0.4, y0 + 3.2)], CLUB)
    rail_lamps([(xb + 1.9, y1 - 0.4), (x1 - 0.4, y1 - 0.4), (x1 - 0.4, y0 + 3.2)], CLUB)
    rail_lamps([(x0 + 0.4, y1 - 0.4), (xb - 1.9, y1 - 0.4)], CLUB)
    # the roof's outer edges (review r3 #1: the park wall stood 9 m over them; now they look out over the cliff):
    # a balustrade with lamps on the west edge, a plain one behind the barrel range on the south edge
    west_rail = [(x0 + 0.4, y1 - 0.4), (x0 + 0.4, y0 + 3.2)]
    rp.rails(west_rail, CLUB)
    rail_lamps(west_rail, CLUB)
    rp.balustrade((x0 + 1.7, y0 + 0.3), (x1 - 0.3, y0 + 0.3), CLUB, spacing=1.44, collide=False)
    # crimson barrel roofs along the back of the roof terrace (the range reads 11 m and tops the wall)
    nv = 3
    for j in range(nv):
        cx = x0 + L * (j + 0.5) / nv
        Mv = rp.frame((cx, y0 + 3.0, CLUB), NORTH)
        nk.box((L / nv - 0.6, 3.0, H - CLUB - 1.0), Mv @ V(0, 1.5, 0), "revue_ivory", yaw=NORTH)
        rp.window_bay(Mv, 1.4, 0.4, 0.15, curtains=False, chand=False, depth=0.2)
        rp.barrel_roof(L / nv - 0.4, 3.0, 1.8, Mv @ rp.Matrix.Translation(V(0, 0, H - CLUB - 1.0)) if hasattr(rp, "Matrix")
                       else Mv, bulbs=True)
        nk.collider_box(cx, y0 + 1.5, L / nv - 0.6, 3.0, z0=CLUB - 1, z1=H + 2)
    for x in (x0 + 2.6, (x0 + x1) / 2 + 1.0, x1 - 2.6):
        rp.umbrella(x, y1 - 3.6, CLUB, 1.7, 2.4)
        nk.put("cafe_table", x, y1 - 3.6, ref=CLUB)
        for a in (0.0, PI):
            nk.put("cafe_chair", x + 0.9 * math.cos(a), y1 - 3.6 + 0.9 * math.sin(a), a + PI / 2, ref=CLUB, solid=False)
    a, b = rp.tall_lamp(x0 + 0.8, y1 - 0.8, CLUB, 4.2, arms=False), rp.tall_lamp(x1 - 0.8, y1 - 0.8, CLUB, 4.2, arms=False)
    rp.chandelier_span(a, b, 0.8, 0.8)
    nk.light(((x0 + x1) / 2, y1 - 4.0, CLUB + 3.0), "#ffb877", 0.9, 12)
    nk.occluder((x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2), -1, CLUB)
    # the other clubs, the Encore Room townhouse and the Orange Peel rotunda (asset_theatre)
    d = CLUB_Y - WALL_Y - 0.4
    for k, (name, cx0, cx1, opts) in enumerate(P["supper_clubs"]):
        res = building("supper_club", (cx0 + cx1) / 2, CLUB_Y, SUP, NORTH, width=cx1 - cx0, depth=d, seed=P["seed"] + 40 + k,
                       **opts)
        M = rp.frame(((cx0 + cx1) / 2, CLUB_Y, SUP), NORTH)
        if rp.nklight is not None and hasattr(rp.nklight, "window_spill"):
            rp.nklight.window_spill((cx0, CLUB_Y), (cx1, CLUB_Y), SUP, bay=3.8, depth=3.0, out=(0.0, 1.0), intensity=0.5)
        nk.sign(name, M @ V(0, -0.45, res["anchors"]["terrace"][2] - SUP - 1.0), NORTH, min(cx1 - cx0 - 2.0, 7.0), 0.7,
                style="marquee")
    name, tx0, tx1 = P["townhouse"]
    building("shopfront", (tx0 + tx1) / 2, CLUB_Y, SUP, NORTH, width=tx1 - tx0, depth=min(d, 9.0), storeys=3, colour="cream",
             canopy="awning", crest="shell", seed=P["seed"] + 45)
    nk.sign(name, V((tx0 + tx1) / 2, CLUB_Y + 0.5, 6.0), NORTH, tx1 - tx0 - 2.0, 0.6, style="gold")
    dd = min(d, 9.0)
    for x, yaw in ((tx1 + 0.03, EAST), (tx0 - 0.03, WEST)):     # its exposed side walls (r2 #10: a blank orange slab)
        for v in (0.3, 0.72):
            M = rp.frame((x, CLUB_Y - dd * v, 0.0), yaw)
            for z0, h in ((0.8, 2.4), (6.0, 1.6), (9.4, 1.3)):
                rp.window_bay(M, 1.5, h, z0, chand=z0 < 1.0, depth=0.3, curtains=z0 < 1.0)
        rp.lights_on([V(x, CLUB_Y, 5.3) + rp.face_vec(yaw) * 0.35, V(x, CLUB_Y - dd, 5.3) + rp.face_vec(yaw) * 0.35], 0.34, 0.07)
    rx, ry, rr = P["rotunda"]
    building("rotunda", rx, ry, SUP, NORTH, r=rr, seed=P["seed"] + 46, budget=5600)
    rp.counter("STALL", "orange_peel", "Orange Peel Bar", rp.frame((rx + 3.4, ry + rr * 0.86 + 0.5, SUP), NORTH - 0.5), w=2.6)
    nk.light((rx, ry + rr + 2.5, 3.5), "#ffa860", 1.0, 13)
    nk.emitter("sparkle", (rx, ry, 15.0), radius=3)


def outer_walls():
    """The park wall on the west and south: its inner face arcaded between the clubs; its OUTER faces (what the
    park sees from below) an arcade of lit vaults over a rusticated plinth, windows in the club backs, three
    corbelled terraces on the west; under it all a lighter crag skirt with ledges and lit vault mouths."""
    WH = P["outer_wall_h"]
    lod = P["outer_lod"]
    # (review r3 #1: with no z the wall followed the ground up onto the club roof and stood 18 m high there)
    nk.wall([(WALL_X, WALL_Y), (WALL_X, SOUTH_Y)], WH, WALL, 0.8, cap="marble", step=5, z=SUP)
    nk.wall([(WALL_X, SOUTH_Y + 0.6), (WALL_X, SEAM_Y)], 1.3, WALL, 0.8, cap="marble", step=5, occlude=False)
    nk.wall([(WALL_X, WALL_Y), (SEAM_X, WALL_Y)], WH, WALL, 0.8, cap="marble", step=5, z=SUP)
    # the inner face between the buildings: arcaded, with a balustrade and lamps on the wall head
    fl, (_, tx0, tx1) = P["supper_clubs"][-1], P["townhouse"]
    spans = [(fl[2] + 0.4, tx0 - 0.4), (tx1 + 0.4, SEAM_X - 0.4)]
    for xa, xb in spans:
        rp.arcade_face((xa, WALL_Y + 0.45), (xb, WALL_Y + 0.45), SUP, SUP + WH, NORTH, bay=3.2, wall=False, spill=True)
        rp.balustrade((xa, WALL_Y), (xb, WALL_Y), SUP + WH, collide=False)
        rail_lamps([(xa, WALL_Y), (xb, WALL_Y)], SUP + WH)
    tr, th, tup = P["corner_tower"]
    for x in (WALL_X, SEAM_X):
        roof = nk.ground(x + (0.5 if x < -50 else -0.5), WALL_Y + 0.6)        # a roof terrace inside the corner, or the Row
        top = max(SUP + th, roof + tup)
        nk.cyl(tr, top - SUP + 3.5, (x, WALL_Y, SUP - 3.5), "revue_ivory", seg=16)
        nk.cyl(tr + 0.2, 0.3, (x, WALL_Y, top - 0.5), "gold", seg=16)
        nk.cyl(tr + 0.3, 2.6, (x, WALL_Y, top - 0.2), rp.ROOF, seg=16, r2=0.05)
        rp.lights_on([V(x + (tr + 0.22) * math.cos(TAU * i / 24), WALL_Y + (tr + 0.22) * math.sin(TAU * i / 24), top - 0.25)
                      for i in range(25)], 0.34, 0.08)
        nk.collider_circle(x, WALL_Y, tr + 0.1)
    # --- the outer faces: a plinth down past the arcade, the lit arcade, a storey of curtained bays over it
    zb0, zb1 = P["outer_band"]
    ns, nw = P["outer_bays"]
    uz, uw, uh = P["outer_upper"]
    south = ((WALL_X, WALL_Y), (SEAM_X + 1.5, WALL_Y))
    west = ((WALL_X, SEAM_Y - 0.5), (WALL_X, WALL_Y))
    for (a, b), n, yaw in ((south, ns, SOUTH), (west, nw, WEST)):
        rp.wall_face(a, b, zb0 - 1.2, zb0 - 1.2, SUP + 0.1, SUP + 0.1, "revue_ivory", thick=0.8, collide=False)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        rp.arcade_face(a, b, zb0, zb1 + 0.6, yaw, bay=L / n - 1e-3, wall=False, lite=True, lod=lod)
        out = rp.face_vec(yaw)
        mid = V((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        nk.box((L, 0.5, 0.35), mid.to_3d() + V(0, 0, zb0 - 0.6) + out * 0.5, "gold", yaw=yaw)
        rp.lights_on([V(a[0], a[1], zb1 + 0.75) + out * 0.75, V(b[0], b[1], zb1 + 0.75) + out * 0.75], 0.5, 0.07)
    nb = 0
    uh = min(uh, SUP + WH - uz - uw / 2 - 0.9)             # (the bay and its valance stay under the wall head)
    (a, b), L = south, south[1][0] - south[0][0]
    for i in range(ns if uh > 0.6 else 0):                 # review r3 #6: a second storey over every bay of the south face
        M = rp.frame((a[0] + L * (i + 0.5) / ns, WALL_Y - 0.42, 0), SOUTH)
        rp.window_bay(M, uw, uh, uz, chand=False, depth=0.3, lod=lod)
        nb += 1
    nk.box((L, 0.3, 0.22), ((a[0] + b[0]) / 2, WALL_Y - 0.5, SUP + WH - 0.5), "gold")       # a gilt course under the coping
    for i in range(5 if uh > 0.6 else 0):                  # Stage Door Supper's west end
        M = rp.frame((WALL_X - 0.42, WALL_Y + (SOUTH_Y - WALL_Y) * (i + 0.5) / 5, 0), WEST)
        rp.window_bay(M, uw, uh, uz, chand=False, depth=0.3, lod=lod)
        nb += 1
    for y, z in P["west_terraces"]:
        rp.corbel_terrace(WALL_X - 0.4, y, z, WEST, seed=int(-y), lod=lod)
    for x, z in P["south_terraces"]:                       # ... and three balustraded terraces with umbrellas
        rp.corbel_terrace(x, WALL_Y - 0.4, z, SOUTH, seed=int(-x), lod=lod)
    # --- the crag skirt: lighter, ledged, the south face denser with six lit vault mouths at its foot
    ds, dw = P["cliff_drop"]
    pal = P["cliff_palette"]                               # (one palette for both faces: one set of rock materials)
    zt = zb0 - 1.0
    north = SEAM_Y - 3.6
    rp.cliffs([(WALL_X - 0.9, north, zt), (WALL_X - 0.9, WALL_Y - 0.9, zt)], [dw, dw], seed=P["seed"], use_asset=A["rock"],
              lod=2, palette=pal, ledges=0.35)
    Ls = SEAM_X + 2.4 - WALL_X + 0.9
    caves = [{"kind": "cave", "s": Ls * (i + 0.5) / P["cliff_caves"], "z": ds - 9.0, "width": 4.4, "height": 4.2, "depth": 3.5}
             for i in range(P["cliff_caves"])]
    res = rp.cliffs([(WALL_X - 0.9, WALL_Y - 0.9, zt), (SEAM_X + 2.4, WALL_Y - 0.9, zt)], [ds, ds], seed=P["seed"] + 1,
                    use_asset=A["rock"], lod=P["cliff_lod"], palette=P["cliff_palette"], ledges=list(P["cliff_ledges"]), openings=caves)
    # the planted ledges (review r3 #11, built by asset_rock): cypresses and rose thickets on its planting anchors.
    # NOTE asset_rock cuts no bench within 8.4 m of a cave mouth at ANY height (its openings' near()), so with six
    # mouths on this face it returns no bench and no anchors; with cliff_caves=0 it gives 2 ledges and 76 anchors.
    pts = [q for led in res.get("planting", []) for q in led["points"]]
    ncy, nro, nbush = P["ledge_planting"]
    if pts and GARDEN is not None:
        for k in range(min(ncy, len(pts))):
            x, y, z = pts[int((k + 0.5) * len(pts) / ncy) % len(pts)]
            GARDEN.cypress(x, y, z, height=R.uniform(3.2, 4.6), width=0.9, palette="revue", seed=k + 5, lod=1)
        for k in range(min(nro, len(pts))):
            x, y, z = pts[int((k + 0.15) * len(pts) / nro) % len(pts)]
            rp.rose_cluster(x, y, z, nbush, 1.3, r=0.9, seed=P["seed"] + 60 + k, lod=1)
    print("REVUE cliff ledges", len(res.get("planting", [])), "anchors", len(pts))
    for op in res.get("openings", []):                     # each vault mouth: an amber arched door deep inside, a glow
        c, nrm = V(*op["center"]), V(*op["normal"])
        yaw = math.atan2(nrm.x, -nrm.y)
        back = c - nrm * (op.get("depth", 3.5) * 0.7)
        fz = min(p[2] for p in op["floor"]) if op.get("floor") else c.z - 2.0
        M = rp.frame((back.x, back.y, fz), yaw)
        rp.arched_panel(2.2, 1.8, "revue_window", M, y=0.0, z0=0.0, seg=8)
        rp.arch_band(1.1, 1.8, 1.1, 0.15, 0.2, "gold", M, seg=8)
        rp.lights_on([M @ V(1.35 * math.cos(PI * j / 10), -0.2, 1.8 + 1.35 * math.sin(PI * j / 10)) for j in range(11)], 0.3, 0.07)
        if rp.nklight is not None:
            rp.nklight.glow((c.x, c.y, fz + 1.6), color="#ffb45a", size=2.4, intensity=0.9)
    return nb


# ================================================================ 4. SET PIECES
def rigs():
    for gid, deg in (("sway_spot_l", P["up_span_deg"][1] + 6.0), ("sway_spot_r", P["up_span_deg"][0] - 7.0)):
        p = at_r(RT + P["crosswalk"] * 0.85, math.radians(deg))
        rp.spot_tower(gid, p.x, p.y, UP, 7.0, [(SX + 1.5, FY - 1.5), (SX + 2.5, FY + 1.5)], SZ)
    bx0, bx1, by0, by1 = P["belvedere"]
    rp.searchlight("spin_search_l", bx0 + 1.6, by1 - 1.6, BEL, -0.35, h=2.6, lean=0.42)
    rp.searchlight("spin_search_r", SEAM_X - 5.1, WALL_Y + 4.1, SUP, 0.35, h=6.5, lean=0.36)
    nk.light((SEAM_X - 5.1, WALL_Y + 4.1, 7.5), "#cfd8ff", 0.8, 10)


def chandeliers():
    """Chandeliers hung outdoors between gilt lampposts: across Marquee Row, over Supper Row and Encore Walk."""
    for x in P["row_lamps"]:
        a = rp.tall_lamp(x, ROW_S - 1.5, UP, 6.4)
        top = V(x - 1.0, ROW_N - 1.6, UP + 9.6)
        nk.tube([V(x - 1.0, ROW_N + 0.1, UP + 9.8), top], 0.05, "gold", sides=4)
        rp.chandelier_span(a, top, 0.7, 1.0)
    ys = (SOUTH_Y - 4.4)
    for xa, xb in ((P["club_x"][1] + 1.0, P["club_x"][1] + 10.0), (FRONT_X - 0.5, FRONT_X - 9.5)):
        rp.chandelier_span(rp.tall_lamp(xa, ys, SUP, 6.0), rp.tall_lamp(xb, ys, SUP, 6.0), 0.7, 0.9)
    for y in (ROW_S - 9.0, ROW_S - 20.0, ROW_S - 32.0):
        a = rp.tall_lamp(SEAM_X - 1.6, y, park.base(0, y), 6.0)
        b = rp.tall_lamp(FRONT_X + 1.2, y - 0.5, park.base(0, y - 0.5), 6.0)
        rp.chandelier_span(a, b, 0.8, 0.9)


def stamp():
    x, y, z = SEAM_X - 7.1, ROW_S + 0.8, UP
    M = rp.frame((x, y, z), NORTH)
    nk.cyl(0.34, 0.1, (x, y, z), "marble_dark", seg=12)
    nk.lathe([(0.26, 0.1), (0.1, 0.22), (0.07, 0.6), (0.12, 0.7), (0.07, 0.8), (0.09, 1.0), (0.2, 1.06)], (x, y, z), "gold", seg=10)
    nk.box((0.66, 0.5, 0.07), M @ V(0, 0, 1.08), "gold", yaw=NORTH, rot=(0.42, 0, 0))
    nk.box((0.5, 0.36, 0.025), M @ V(0, -0.015, 1.162), "cloth_white", yaw=NORTH, rot=(0.42, 0, 0))
    rp.star(0, z + 1.48, 0.13, "bulb", M)
    nk.collider_circle(x, y, 0.38)
    nk.mark("STAMP", "revue", (x, y, z), NORTH)


def shops(row, encore):
    # Encore Perfume: the asset shopfront by the hub gate (its SHOP spot in front of the door)
    sx, sy, _ = row["perfumery"]["anchors"]["shop"]
    nk.mark("SHOP", "encore_perfume", (sx, sy, UP), SOUTH, name="Encore Perfume")
    # Wig & Crown: a hatch in the first club front on Encore Walk, under the Crown Rail
    res, cy, z, w = encore[0]
    rp.counter("SHOP", "wig_crown", "Wig & Crown", rp.frame((FRONT_X + 0.05, cy + w / 4, z), EAST), w=2.8, sign_z=3.0)
    # Powder Sweet: a kiosk on the Row in front of the Lyric
    lx = (P["theatres"][0][1] + P["theatres"][0][2]) / 2
    rp.kiosk("powder_sweet", "Powder Sweet", lx - 1.9, ROW_S + 1.8, UP, NORTH, "sweets", "velvet_pink", "cloth_white")


def mirrors():
    """The dressing-room mirrors on the palace's face in the Stage Door Yard (PHOTO revue_mirrors)."""
    y0 = SOUTH_Y + 1.5
    for k in range(4):
        y = y0 + k * 2.1
        rp.mirror(rp.frame((PAL_X + 0.45, y, FLOOR), EAST), 1.3, 2.4, 0.5)
        nk.put("cafe_chair", PAL_X + 1.6, y, WEST, ref=FLOOR, solid=False)
    nk.box((0.6, 8.6, 0.9), (PAL_X + 0.7, y0 + 3.15, FLOOR), "wood_dark")
    nk.collider_box(PAL_X + 0.7, y0 + 3.15, 0.6, 8.6)
    rp.lights_on([V(PAL_X + 0.8, y0 - 0.8, FLOOR + 3.6), V(PAL_X + 0.8, y0 + 7.4, FLOOR + 3.6)], 0.3, 0.07)
    nk.light((PAL_X + 3.0, y0 + 3.5, FLOOR + 3.0), "#ffd8b0", 0.9, 10)
    nk.mark("PHOTO", "revue_mirrors", nk.at(PAL_X + 4.2, y0 + 3.5), WEST)


def posters():
    # (the theatres' poster cases are BILLBOARDs from the asset: signs_of)
    z = park.base(0, -60)
    nk.billboard("zone_revue", (SEAM_X - 1.1, -60.0, z + 2.6), WEST, 4.2, 2.6)


def roses_and_pennants(row, encore):
    """Review r2 #14: massed rose clusters spilling over the south wall head, the palace's west rail and the
    retaining walls; crimson pennants on the theatre cornices, the Witch Walk attic and the Encore gables."""
    spots = []
    fl, (_, tx0, tx1) = P["supper_clubs"][-1], P["townhouse"]
    for x in (fl[2] + 3.0, tx0 - 3.0, tx1 + 4.0, SEAM_X - 6.0):
        spots.append((x, WALL_Y + 0.2, 9.0))
    for y in (NORTH_WALL_Y - 4.0, -62.0, -70.0, SOUTH_Y + 4.0):
        spots.append((WALL_X + 1.1, y, PAL))
    xa, xb = PROM_X
    spots += [(xa + 3.0, prom_rim(xa + 3.0) + 0.7, UP), ((xa + xb) / 2 + 2.0, prom_edge((xa + xb) / 2 + 2.0) + 0.6, PROM_Z),
              (xb - 2.0, prom_rim(xb - 2.0) + 0.7, UP), (ray_x(NORTH_WALL_Y, P["half_deg"]) - 3.0, NORTH_WALL_Y + 0.6, UP)]
    nr = 0
    for k, (x, y, z) in enumerate(spots[:P["roses"]]):
        if GARDEN is not None and hasattr(GARDEN, "rose_cluster"):
            GARDEN.rose_cluster(x, y, z, seed=P["seed"] + k)
        else:
            rp.rose_cluster(x, y, z, 5, 1.6, seed=P["seed"] + k)
        nr += 1
    masts = []
    for name, x0, x1, _, _ in P["theatres"]:
        res = row[name]
        h = res["anchors"]["cornice"][2]
        for x in (x0 + 0.6, x1 - 0.6):
            masts.append((x, ROW_N + 0.3, h + 0.4, SOUTH + PI / 2))
    wx, cl = P["witch_x"], park.portal("witch_walk")["width"]
    for res, cy, z, w in encore:
        h = res["anchors"]["terrace"][2]
        for s in (-1, 1):
            masts.append((FRONT_X - 0.3, cy + s * (w / 2 - 0.5), h + 1.0, EAST + s * PI / 2))
    npn = 2                                            # (the witch attic carries two of its own)
    for x, y, z, yaw in masts[:max(0, P["pennants"] - npn)]:
        rp.pennant(x, y, z, 4.0, yaw)
        npn += 1
    return nr, npn


# ================================================================ 5. DRESSING
def plant(fn, x, y, z, lod, prop=None, collide=True, **opts):
    """A planting or statue piece from asset_garden (revue palette) with its collider; without the kit, the
    nk prop `prop` (or nothing)."""
    if GARDEN is None:
        if prop:
            nk.put(prop, x, y, R.uniform(0, TAU), 1.0, ref=z)
        return None
    res = getattr(GARDEN, fn)(x, y, z, R.uniform(0, TAU) if fn not in ("statue", "angel") else opts.pop("yaw", 0.0),
                                palette="revue", seed=int(abs(x * 31 + y * 17)) % 991, lod=lod, **opts)
    c = res.get("collider")
    if collide and c:
        nk.collider_circle(c[0], c[1], c[2], z0=z - 1, z1=z + res.get("height", 2.0))
    return res


def garden():
    """Review integration: climbing roses on the promenade and the south wall's arcade, three statues on plinths
    with their uplights lit, topiary in gilt pots at the two grand doors."""
    if GARDEN is None:
        return 0
    n = 0
    xa, xb = PROM_X
    xs = [xa + 2.0 + (xb - xa - 2.4) * i / 10 for i in range(11)]
    paths = [([(x, prom_edge(x) + 0.3) for x in xs], PROM_Z + 1.0, 0),                   # the landing rail
             ([(x, prom_rim(x) + 0.05) for x in xs if xa + 4.6 <= x <= xb - 0.3], UP + 1.0, 0)]   # the rim rail
    fl, (_, tx0, tx1) = P["supper_clubs"][-1], P["townhouse"]
    for a, b in ((fl[2] + 0.4, tx0 - 0.4), (tx1 + 0.4, SEAM_X - 0.4)):                   # the south wall's arcade head
        paths.append(([(a, WALL_Y + 0.6), (b, WALL_Y + 0.6)], 8.4, 1))
    for path, z, lod in paths:
        GARDEN.rose_climber(path, z=z, width=0.6, drape=0.45, palette="revue", seed=n + 3, lod=lod)
        n += 1
    # statues: an angel on the promenade landing, a nymph in the south-east garden, a jester at the stair foot
    ups = []
    xm = min(xs, key=prom_rim)                                # where the rim bows furthest: the angel's bastion
    for kind, x, y, z, yaw, opts in (
            ("angel", xm, prom_rim(xm) + 1.15, UP, SOUTH, dict(height=3.4, holds="lantern", plinth_h=0.9)),
            ("statue", SEAM_X - 8.6, WALL_Y + 9.5, SUP, EAST, dict(kind="nymph", height=3.2, plinth_h=1.0)),
            ("statue", GS_X0 - 2.8, GS_Y + GS_W / 2 + 1.9, UP, NORTH, dict(kind="jester", height=3.0, plinth_h=0.9))):
        res = plant(kind, x, y, z, 0, yaw=yaw, **opts)
        for u in res.get("uplights") or [res.get("uplight")]:
            if u:
                ups.append(u)
    for u in ups:
        if rp.nklight is not None:
            rp.nklight.glow(u["pos"], color=u.get("color", "#ffb866"), size=0.6, intensity=0.8, light=0.5, radius=4.0)
    # topiary spirals in gilt pots either side of the two grand doors
    mx = sum(P["theatres"][-1][1:3]) / 2
    cx0, cx1 = fl[1], fl[2]
    for x, y, z in ((mx - 3.4, ROW_N - 0.9, UP), (mx + 3.4, ROW_N - 0.9, UP),
                    ((cx0 + cx1) / 2 - 3.0, CLUB_Y + 1.0, SUP), ((cx0 + cx1) / 2 + 3.0, CLUB_Y + 1.0, SUP)):
        plant("topiary", x, y, z, 0, shape="spiral", height=2.0, pot=True)
    return n


def dressing():
    put = nk.put
    # --- Marquee Row
    for x in (-40.0, -56.0, -84.0):
        put("lamp", x, ROW_N - 3.2)
    for x in (-61.0, -85.5):
        plant("planter", x, ROW_S + 0.4, UP, 0, prop="planter", shape="trough", width=2.2, planting="rose")
    for x in (-46.0, -68.5):
        put("bench", x, ROW_S + 0.9, NORTH)
    for x in (-60.8, -67.2, -80.6):
        rp.cypress(x, ROW_N - 0.8, UP, R.uniform(*P["cypress_h"]) - 0.5, r=0.7, lod=0)
    for x in (-38.0, -48.0, -58.0, -70.0, -78.0, -86.0):     # blossom along the Row
        plant("blossom", x, ROW_S - 0.3 if x > -50 else ROW_N - 2.6, UP, 0, prop="tree_blossom", height=5.5)
    for x in (-36.0, -62.0, -66.0):
        for d in (-0.6, 0.0, 0.6):
            put("bush_rose", x + d, ROW_N - 0.8 - abs(d) * 0.3, R.uniform(0, 6), 1.0)
    rp.velvet_rope([(-47.5, ROW_N - 3.4), (-45.0, ROW_N - 3.4), (-41.0, ROW_N - 3.4), (-38.5, ROW_N - 3.4)], lambda x, y: UP)
    ml = P["marquee_light"]                                   # (review r3 #8: at full strength the fascias clip to white)
    nk.light((-43.0, ROW_N - 3.5, UP + 4.0), "#ffd0a0", 1.2 * ml, 14)
    nk.light((-55.0, ROW_N - 3.0, UP + 4.0), "#ffc477", 0.9 * ml, 12)
    nk.light((-74.6, ROW_N - 3.0, UP + 4.0), "#ffc477", 0.9 * ml, 12)
    nk.light((P["witch_x"], ROW_N + 5.5, UP + 4.0), "#ffb0d8", 0.8, 10)
    nk.emitter("petals", (P["witch_x"], ROW_N + 6.0, UP + 6.0), radius=4)
    # --- the cross-walk and the plateau
    for deg in (P["up_span_deg"][1] + 14, P["up_span_deg"][0] - 14):
        p = at_r(RT + P["crosswalk"] + 1.6, math.radians(deg))
        put("bench", p.x, p.y, rp.yaw_to(p, (FX, FY)))
    nk.light((FX + RT + 2.0, FY, UP + 5.0), "#ffc477", 0.9, 16)
    nk.light((FX + 4.0, FY + 15.0, UP + 3.0), "#ffc477", 0.7, 12)
    # --- the house
    nk.light((FX + 9.0, FY + 6.0, 3.5), "#ffb88a", 1.0, 16)
    nk.light((FX + 9.0, FY - 6.0, 3.5), "#ffb88a", 1.0, 16)
    # --- the wing and the Stage Door Yard
    put("lamp", -71.5, NORTH_WALL_Y - 0.9, ref=FLOOR)
    for x in (-69.0, -84.5):
        put("lamp", x, SOUTH_Y + 7.5, ref=FLOOR)
    for d in (-0.6, 0.0, 0.6):
        put("bush_rose", -71.0 + d, SOUTH_Y + 8.1, R.uniform(0, 6), 1.0, ref=FLOOR)
    nk.light((-76.0, SOUTH_Y + 7.0, FLOOR + 3.5), "#ffc477", 0.9, 12)
    # --- Encore Walk
    for y in (-56.0, -70.0):
        put("bench", SEAM_X - 1.2, y + 3.0, WEST)
    for y in (-58.0, -72.0, -79.0):
        plant("blossom", SEAM_X - 1.4, y, park.base(0, y), 1, prop="tree_blossom", height=5.0)
    nk.light((-31.0, -50.0, park.base(0, -50) + 4.0), "#ffc477", 0.9, 14)
    nk.light((-31.0, -66.0, park.base(0, -66) + 4.0), "#ffc477", 0.9, 14)
    nk.light((-31.0, -80.0, 4.0), "#ffc477", 0.9, 14)
    # --- Supper Row
    for x in (-98.0, -88.0, -40.0):
        put("lamp", x, SOUTH_Y - 1.1)
    for x in (-77.0, -64.6, -45.4):
        plant("planter", x, CLUB_Y + 0.7, SUP, 1, prop="planter", shape="round", width=1.1, planting="ball")
    put("bench", -84.0, SOUTH_Y - 1.3, SOUTH)
    nk.light((-84.0, -86.0, 4.0), "#ffc477", 0.9, 14)
    nk.light((-70.0, -86.0, 4.0), "#ffc477", 0.9, 14)
    nk.light((-44.0, -86.0, 4.0), "#ffc477", 0.9, 14)
    nk.emitter("petals", (-55.0, -85.0, 6.0), radius=5)
    # --- the south-east garden round the searchlight
    for x, y in ((SEAM_X - 10.1, WALL_Y + 7.1), (SEAM_X - 1.6, WALL_Y + 7.6)):
        for d in (-0.6, 0.0, 0.6):
            put("bush_rose", x + d, y + abs(d) * 0.4, R.uniform(0, 6), 1.2)
    for x in (SEAM_X - 9.0, SEAM_X - 2.4):
        rp.cypress(x, WALL_Y + 1.4, SUP, R.uniform(*P["cypress_h"]))
    put("bench", SEAM_X - 8.6, WALL_Y + 4.8, EAST)
    nk.emitter("fireflies", (SEAM_X - 5.6, WALL_Y + 4.6, 1.5), radius=5)
    # --- the palace terrace (+10)
    for y in (NORTH_WALL_Y - 16.5, -44.0 + 0.0):
        x = PAL_X - 4.0
        rp.umbrella(x, y, PAL, 1.8, 2.5)
        put("cafe_table", x, y, ref=PAL)
        for a in (0.0, PI):
            put("cafe_chair", x + 0.9 * math.cos(a + 0.4), y + 0.9 * math.sin(a + 0.4), a + 0.4 + PI / 2, ref=PAL, solid=False)
    nk.light((-92.0, -52.0, PAL + 3.0), "#ffc477", 0.8, 14)
    nk.light((-92.0, -70.0, PAL + 3.0), "#ffc477", 0.8, 14)
    nk.emitter("petals", (-92.0, -60.0, PAL + 4.0), radius=6)


def second_bow():
    """The Second Bow: the princess's bench on the palace terrace, behind and above the stage."""
    x, y = PAL_X - 2.6, FY - 5.0
    nk.put("candelabra", x + 0.6, y + 2.6, ref=PAL)
    nk.put("candelabra", x + 0.6, y - 2.6, ref=PAL)
    nk.light((x, y, PAL + 2.4), "#ffa8d0", 0.8, 8)
    nk.emitter("fireflies", (x, y, PAL + 1.2), radius=3)
    nk.date_spot("second_bow", (x + 0.4, y, PAL), EAST, mascot="princess", name="The Second Bow", style="bench")


# ================================================================ 6. MARKS
def marks(xb):
    nk.mark("STAGE", "cabaret", (SX, FY, SZ), EAST)
    nk.mark("SHOW", "cabaret", (FX + 5.6, FY - 1.6, FLOOR), WEST)
    nk.mark("PHOTO", "revue_stage", (FX + 3.0, FY + 1.6, FLOOR), WEST)
    mx = sum(P["theatres"][-1][1:3]) / 2
    nk.mark("PHOTO", "revue_marquee", nk.at(mx, ROW_N - 9.0), NORTH)
    mq = ROWB[P["theatres"][-1][0]]["anchors"]["mascot"]
    nk.mark("MASCOT", "princess", (mq[0], mq[1], UP), SOUTH, zone="revue")
    # guest lanes
    yn, ys = ROW_N - 3.2, ROW_S + 0.8
    rp.lane("lane_revue_1", [(SEAM_X - 3.1, ys), (PAL_X + 4.6, ys), (PAL_X + 4.6, yn), (SEAM_X - 3.1, yn)])
    xe = (FRONT_X + SEAM_X) / 2
    rp.lane("lane_revue_2", [(xe - 1.7, ROW_S - 4.0), (xe - 1.7, SOUTH_Y - 3.5), (xe + 2.0, SOUTH_Y - 3.5), (xe + 2.0, ROW_S - 4.0)])
    rx, ry, rr = P["rotunda"][:3]
    yq = min(prom_edge(x) for x in (rx - rr, rx, rx + rr)) - 1.0
    rp.lane("lane_revue_3", [(FRONT_X + 1.5, -86.5), (rx + rr + 3.5, -86.5), (rx + rr, yq), (rx - rr, yq), (rx - rr - 3.5, -86.5),
                             (WALL_X + 3.0, -86.5), (WALL_X + 3.0, -88.5), (rx - rr - 3.5, -88.5), (rx - rr - 0.5, yq - 1.0),
                             (rx + rr + 0.5, yq - 1.0), (rx + rr + 3.5, -88.5), (FRONT_X + 1.5, -88.5)], start_z=SUP)
    a42, a26 = AISLES[-1], AISLES[1]
    rc = RT + P["crosswalk"] / 2
    pts = [at_r(RT + 0.8, a42).xy, at_r(R0 - 0.6, a42).xy, (FX + 2, FY - 2), at_r(R0 - 0.6, a26).xy, at_r(RT + 0.8, a26).xy,
           at_r(rc, math.radians(-8)).xy, at_r(rc, math.radians(20)).xy]
    rp.lane("lane_revue_4", [tuple(p) for p in pts], start_z=UP)
    xt = (WALL_X + PAL_X) / 2 - 1.5
    rp.lane("lane_revue_5", [(GS_X0 + 3.4, GS_Y + 4.8), (GS_X0 + 1.0, GS_Y + 0.8), (PAL_X - 1.5, GS_Y + 0.8), (xt, GS_Y - 3.0),
                             (xt, SOUTH_Y + 3.0), (xb - 0.6, SOUTH_Y + 1.5), (xb - 0.6, CLUB_Y - 3.0), (xb + 0.6, CLUB_Y - 3.0),
                             (xb + 0.6, SOUTH_Y + 1.5), (xt + 1.2, SOUTH_Y + 3.0), (xt + 1.2, GS_Y - 3.0), (PAL_X - 1.5, GS_Y - 0.8),
                             (GS_X0 + 1.0, GS_Y - 0.8), (GS_X0 + 4.0, GS_Y + 4.0)], start_z=UP)
    wx = P["witch_x"]
    rp.lane("lane_revue_6", [(wx - 0.8, SEAM_Y - 0.6), (wx - 0.8, ROW_N - 5.0), (wx + 0.8, ROW_N - 5.0), (wx + 0.8, SEAM_Y - 0.6)])
    rp.lane("lane_revue_7", [(-79.0, -86.0), (-79.0, -74.0), (-71.0, -66.5), (-69.5, -61.5), (-74.0, -66.0), (-75.0, -74.0),
                             (-75.0, -86.0)], start_z=SUP)
    rc2 = RU0 - 1.4
    rp.lane("lane_revue_8", [tuple(at_r(rc2, math.radians(d)).xy) for d in range(-36, 26, 6)]
            + [tuple(at_r(rc2 - 0.9, math.radians(d)).xy) for d in range(24, -38, -6)], start_z=UP)
    y = ROW_S - 2.6
    rp.lane("lane_revue_9", [(FRONT_X - 12.0, y + 0.6), (FRONT_X - 0.5, y + 0.6), (FRONT_X + 1.5, y - 2.4), (FRONT_X + 1.5, y - 5.0),
                             (FRONT_X + 0.6, y - 5.0), (FRONT_X + 0.6, y - 2.4), (FRONT_X - 0.5, y - 0.6), (FRONT_X - 12.0, y - 0.6)],
            start_z=UP)


ground_details()
SEATS = bowl()
APEX = stage_house()
NSW = retaining()
stairs_and_landings()
crown_rail()
XB = bridge_to_club()
ROWB = marquee_row()
ENC = encore_walk()
TOP, PALACE = build_palace()
supper_row()
NBACK = outer_walls()
rigs()
chandeliers()
stamp()
shops(ROWB, ENC)
mirrors()
posters()
dressing()
NROSE, NPEN = roses_and_pennants(ROWB, ENC)
NCLIMB = garden()
second_bow()
marks(XB)
print("REVUE seats", SEATS, "proscenium top", round(APEX, 2), "great dome top", round(TOP, 2), "bulb runs", len(rp.BULB_RUNS))
print("REVUE swags", NSW + sum(SWAGS), "club back windows", NBACK, "rose clusters", NROSE, "pennants", NPEN,
      "witch attic top", round(ROWB["witch_top"], 2))
# audit (review r2 #1): no building inside out
for kind, res in BUILDINGS:
    fp = res["footprint"]
    area = 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(fp, fp[1:] + fp[:1]))
    assert abs(area) > 4.0, f"{kind} footprint degenerate: {fp}"
    print("REVUE building", kind, res["params"].get("width", res["params"].get("r")), res["params"].get("depth"),
          "area", round(abs(area), 1), "tris", res.get("tris"))
for m in nk._manifest:
    if m["kind"] == "COLLIDER" and m["id"] == "box":
        assert m["props"]["w"] > 0 and m["props"]["d"] > 0, f"collider with non-positive size: {m}"
# roof_red reads black from the air (the web shades it with a dark shingle): every roof is the Revue's crimson
for key in [k for k in nk._buckets if k[1] == "roof_red"]:
    b = nk._buckets.pop(key)
    dst = nk._buckets.setdefault((key[0], rp.ROOF, key[2]), {"v": [], "f": [], "s": []})
    n0 = len(dst["v"])
    dst["v"].extend(b["v"])
    dst["f"].extend([[n0 + i for i in f] for f in b["f"]])
    dst["s"].extend(b["s"])
nk.reground(kinds=("SHOP", "STALL", "PHOTO", "STAMP", "MASCOT", "DATE", "PROP"))
nk.audit("revue")
from collections import Counter  # noqa: E402
print("REVUE marks", dict(Counter(m["kind"] for m in nk._manifest)))

try:                                                   # contact shade: the share of extra triangles it may add
    import nkbake
    nkbake.configure(refine_budget=P["bake_refine"])
except Exception as e:
    print("REVUE nkbake not configured:", e)
nk.mat_def("revue_soffit", "#ffe4b8", 0.5, 0.0, "#ffbf6a", P["soffit_glow"])   # under the bloom threshold: the soffit's
                                                                                 # bulb rows read instead of one white slab
rp.guard_cliffs()             # the terrain's 1 m cliff ramps no collider covers (traps, drops one cannot climb back)
rp.drop_duplicate_faces()     # a face given twice (the post at a rail joint)
rp.lift_coplanar()           # faces in one plane: the smaller piece stands 2 cm proud
rp.drop_hidden_twins()        # wall-segment end caps inside the masonry (they exported as invalid meshes)
nk.export("revue", preview=[
    ((-27.5, -40.0, 6.0), (-60.0, -40.0, 7.0)),        # in at the hub gate, up Marquee Row
    ((-40.0, -40.0, 30.0), (FX - 2, FY, 0.0)),         # over the Row into the bowl
    ((FX + 14.0, FY, 5.6), (CX - 4, FY, 6.0)),         # from the rim of the bowl at the stage
    ((-45.0, -125.0, 55.0), (-66.0, -58.0, 4.0)),      # the sheet's view, from the south
    ((-33.0, -46.0, 6.0), (-33.0, -84.0, 2.0)),        # down Encore Walk
    ((-92.0, -77.0, 11.6), (-60.0, -55.0, 2.0)),       # from the palace terrace
    ((-63.0, -61.0, 120.0), (-63.0, -60.9, 0.0)),      # plan
    ((-40.0, -86.0, 2.0), (-90.0, -86.0, 4.0)),        # along Supper Row
])
