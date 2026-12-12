"""VELVET CIRCUIT (zone "circuit"): a neon arcade district built like a canyon of stacked decks, threaded by its
own roller coaster. Built to docs/maps/codex/circuit.png (remodel v3), parametric (docs/maps/PARAMETRIC.md):
everything below PARAMS is derived from it and from park.py.

  street      +4   the hub gate and Beat Street, Puddle Square at the foot of Smuggler's Stair, Love Byte Cafe,
                   the canyon (boulevard) between rows of blocks, Soundcheck Square and its stage, the bus yard,
                   the Gap (the alley the coaster dives through)
  deck_lo     +8   the west and east Arcade Galleries, the Stack's club deck, the stair landing, the North Deck,
                   the Stage Balcony, the two footbridges over the canyon
  deck_hi     +12  the Stack's roof (The Dead Pixel), the High Wire to the Ledge (The Green Room) above the tunnel
  yard        +10  the coaster yard: Neon Row, the yard blocks, Amp Sugar, the trestles; the Postern Ramp
  postern     +16  the landing at the Court's east postern and the station viaduct of Heartbreaker Express

Run: blender -b --factory-startup --python-exit-code 1 -P build_circuit.py [-- --no-preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402
from mathutils import Vector  # noqa: E402

# ==================================================================================================== PARAMS
PARAMS = {
    # ---- levels (the street and the postern come from park.py: the hub gate's and the east postern's seam z)
    "deck_lo": 8.0,                   # galleries, North Deck, Stage Balcony, footbridges
    "deck_hi": 12.0,                  # the Stack's roof, the High Wire, the Ledge
    "yard": 10.0,                     # the coaster yard
    "storey": 3.6,                    # one floor of a Circuit block
    "parapet": 0.9,                   # roof parapet of a Circuit block
    # ---- the canyon (boulevard), at street level
    "blvd_y": (-18.0, 22.0),          # Puddle Square (south end) to the foot of the grand stair (north end)
    "blvd_west": 56.0,                # west kerb = front of the west Arcade Gallery
    "carriageway": 9.6,               # kerb to kerb; the east gallery stands on the east kerb
    "gallery_w": 4.0,                 # depth of the west gallery (+deck_lo)
    "gallery_y": (-14.0, 29.5),       # west gallery: south stair head .. the grand stair's landing
    "east_gallery_w": 3.2,            # depth of the east gallery (+deck_lo)
    "east_block_d": 5.6,              # depth of the east row of blocks behind it
    "east_row_y": (-10.6, 12.6),       # the east row, cut in two by Beat Street's axis
    "east_floors": 4,
    "beat_w": 6.8,                    # Beat Street's width, centred on the hub gate
    "arch_inset": 2.4,                # the Coil Arch, metres inside the hub gate
    "bridge_y": (2.0, 14.8),          # footbridges: west->east gallery; west gallery->Stage Balcony
    "bridge3_y": -8.6,                # the third footbridge, gallery to gallery near Puddle Square
    "bridge_w": 3.2,
    "west_wall_x": 34.4,              # inner face of the hub seam wall
    "amp_hall_w": 7.0,                # the Amp Hall in the south-west corner
    "west_row_n": 2,                  # blocks between the Amp Hall and the west gallery, south of Beat Street
    "west_floors": 4,
    "south_wall_y": -21.8,            # inner face of the lagoon seam wall
    "cellar_floors": 1,               # the Cellar under the coaster's turn (clamped under the track anyway)
    "bolt": (71.0, 81.25, 17.0, 27.0, 4),           # Cartridge Heart (x0, x1, y0, y1, floors), front west, gold bolt
    "cafe": (74.6, 83.8, -9.4, -1.2, 3),            # Love Byte Cafe, front north onto Soundcheck Square
    "cafe_terrace": 2.4,                            # its terrace in front: awning, one row of umbrellas per 2.4 m
    "rask": (44.94, 52.0, 8.0, 16.96, 3),           # Rask Wear on Beat Street, front south
    "balc_w": 3.1,                    # Stage Balcony depth (+deck_lo), east of Cartridge Heart
    "stage_back": 95.0,               # the stage shell's back; its front is the balcony's east edge
    "stage_y": 3.6,
    "stage_w": 19.0,
    "stage_h": 12.0,
    "depot": (87.0, 100.0, -21.9, -16.1, 2),     # bus depot block (x0, x1, y0, y1, floors)
    "bus": (88.8, -14.0),
    "noodles": (96.4, -9.0),
    # ---- the north side of the canyon
    "stack": (36.0, 52.0, 22.6, 36.0),            # the Stack: hall, +deck_lo club deck, +deck_hi roof
    "stack_stair_x": 42.0,
    "stair": (58.0, 68.0),                        # the grand stair: street -> landing -> yard
    "stair_land": (29.5, 33.2),
    "yard_wall_y": 36.6,                          # the yard's retaining wall
    "ndeck_y": (29.5, 33.0),                      # the North Deck (+deck_lo), stair landing to balcony
    "ledge": (85.0, 93.4, 24.6, 34.4),            # the Ledge on the rock (+deck_hi)
    "tunnel_x": (94.6, 98.7),                     # the coaster's trench through the rock
    "high_wire_y": 29.1,
    # ---- the coaster yard and the postern
    "ramp": (44.0, 51.0, 42.0, 64.0),             # the Postern Ramp, yard -> postern
    "landing": (44.0, 58.0, 64.0, 83.0),          # the postern landing (+postern)
    "slot_w": 3.0,                                # the slot between the ramp's rail and Neon Row
    "neon_row_d": 7.0,
    "neon_row_y": (41.0, 59.0),
    "neon_row_n": 3,
    "neon_row_floors": 3,
    "amp_sugar": (67.0, 48.5),                    # the stall at the head of the grand stair, facing it
    "yard_blocks": [                              # (x0, x1, y0, y1, floors, facing)
        (67.9, 81.0, 37.2, 43.5, 3, "S"),         # the Yard Row over the canyon
        (70.0, 79.0, 46.5, 53.0, 3, "E"),
        (66.5, 78.0, 62.8, 69.0, 2, "S"),
    ],
    "north_row_x": (64.0, 92.0),                  # blocks along the park's north wall
    "north_row_n": 2,
    "north_row_d": 5.4,
    "north_row_floors": 3,
    "platform": (58.0, 89.0, 74.7, 81.0),         # the station viaduct (+postern)
    "canopy_x": (63.0, 87.5),
    "arcade_x": (62.5, 79.5),                     # shops under the viaduct, facing the yard
    "halo": ((82.5, 66.0), (76.0, 94.0)),         # the two halo towers
    # ---- the coaster (Heartbreaker Express), laid with asset_coaster. Hand-laid stretches are spline control
    # points (x, y, z; "ST" = station rail height); the SW turn, the loop, the exit turn and the helix are kit
    # elements between them. Order of the ride: station (east) -> chain up the east side -> the north turn on
    # top (+42) -> the NW hairpin, slow at the top -> the lower arc east (+26: two arcs 16 m apart from the south) -> chain south over the yard to the
    # crest under the Broken Heart -> the dive over the canyon -> the Gap -> down the west side -> the SW turn ->
    # the loop over Puddle Square -> the exit turn -> behind the stage -> the tunnel -> the helix -> home.
    "coaster_out": [
        (66, 73.2, "ST"), (73, 73.2, "ST"), (80, 73.2, "ST"),
        (87, 73.3, 17.6), (92.5, 74.6, 19.4), (96.0, 79.6, 23.6), (97.2, 85.5, 28.6), (97, 91.5, 33.8), (94.8, 97, 38.4),
        (89.5, 101, 41.2), (82, 102.6, 42.0), (74, 102.6, 41.6), (66, 102.2, 40.2), (59.5, 100.5, 37.6),
        (54.5, 96, 34.2), (54.0, 90.5, 30.6), (58.5, 87, 27.8), (66, 86.8, 26.2), (74, 87, 26.0), (81, 86.4, 26.2),
        (86.6, 83.4, 27.0), (89.2, 78, 28.4), (89.5, 71, 30.4), (89.5, 63, 32.8), (89.5, 56, 34.0), (89.3, 50, 35.0),
        (88.4, 45, 35.2), (85.6, 39.8, 34.2), (80, 34.4, 31.0), (72, 30.0, 26.5), (64, 26.6, 23.4), (57, 23.8, 21.4),
        (50.5, 21.2, 20.2), (45, 18.2, 19.6), (41.6, 13.5, 19.0), (40.4, 7.5, 18.2), (40.6, 3.0, 17.8),
    ],
    "chain": [((92.5, 74.6), (82, 102.6)), ((89.2, 78), (88.4, 45))],      # chain lifts: from .. to (track xy)
    "sw_turn": dict(x=40.6, radius=10.0, ease=0.45, speed=17.0),          # south along x, then east into the loop
    "loop": dict(center=(72.5, -15.5, 12.6), height=12.0, radius=None, hand=-1, lead=2.0),   # over Puddle Square
    "exit_turn": dict(radius=11.0, rise=5.0, ease=0.45),                 # loop exit -> north behind the stage
    "coaster_east": [(98.0, 3, 17.6), (98, 10, 17.4), (97.4, 18, 15.6), (96.7, 26, 13.4), (96.6, 33, 12.0)],
    "helix": dict(center=(89.5, 51.0, 11.6), radius=7.0, turns=1.25, drop=-3.4, direction=(0, 1), hand=1,
                  speed=11.0, ease=8.0),
    "coaster_home": [(74, 58.2, 15.6), (66.5, 58.6, 16.2), (61, 61.6, 16.6), (59.6, 67.2, "ST"), (61.8, 71.6, "ST")],
    "launch": None,                                # no launch segment: the 12 m loop is fed by the 35 m crest
    "smooth": 60,                                  # relaxation passes over the hand-laid stretches
    "station_rise": 0.85,                          # rail above the station deck
    "heart": (89.5, 62.5, 44.0, 10.0),             # the Broken Heart over the south chain (x, y, z, width)
    "heart_masts": (83.5, 95.5, 62.5, 40.0),       # gantry: west x, east x, y, beam z
    "bents": dict(spacing=5.0, min_height=4.5, spread=4.0, leg_r=0.25, brace_step=4.0, tower_height=20.0),
    "grids": [(62.0, 94.0, 84.0, 102.0, 6, 4, 30.0), (84.0, 98.0, 40.0, 70.0, 3, 4, 30.0)],   # x0 x1 y0 y1 nx ny h
    # ---- dressing
    "lamp_spacing": 4.5,                          # street lanterns on both kerbs (sheet: about every 4 m)
    "lamp_pool": (5.0, 1.0),                      # the warm card on the paving under each lamp: size (m), intensity
    "cap_lantern": 6.0,                           # spacing of the lanterns on the east and north wall caps
    "window_mix": (0.45, 0.40, 0.15),             # lit glass: amber, magenta, cyan
    "roof_card": ("#8a78c8", 0.7, 0.8),           # flat violet glow on every roof: colour, intensity, share of the footprint
    "skylight_long": 10.0,                        # roofs longer than this get a second skylight
    "sign_spill": dict(k=1.5, card=0.5, pool=0.6, pool_r=4.0),   # wall wash and ground pool of every big neon sign
    "amp_guitar": 6.0,                            # height of the neon guitar on the Amp Hall's Beat Street face
    "ramp_skin": (0.75, 6.0),                     # dark brick skin over the Court's wall on the Postern Ramp: proud, height
    "bulb_spacing": 1.2,
    "banner_spacing": 8.0,
    "wall_cap": 7.0,                              # the park wall's height above the ground
    "falls": ((54.0, 5.0), (68.0, 3.5)),            # waterfalls pouring from the east cliff's crest: (y0, width)
    "fall_leaps": (0.30, 0.65),                     # each strikes a rock lip at these shares of its height
    "fall_light": ("#7fe8ff", 2.0, 16.0),           # cyan light at each fall's foot and half way up
    "cliff_lights": dict(color="#8a4ad0", intensity=1.5, radius=22.0, y0=0.0, y1=100.0, step=20.0),   # strata wash
    "cliff_trees": dict(ledge_pines=6, ledge_blossom=8, crest_pines=12, crest_blossom=6),
    "portal_n": dict(width=9.0, height=8.0, flare=6.0, wall_gap=4.5),   # the cave mouth where the track leaves the rock
                                                    # (north): clear size, length of its flare, park wall left out beside it
    "portal_light": 3.0,                            # intensity of the magenta light in each tunnel mouth
    "portal_fog": dict(color="#ff3fb4", density=0.12, size=(8.0, 6.0, 6.0)),
    "cliff_x": 101.5,                               # the east cliff's foot line behind the park wall
    "cliff_h": (22.0, 32.0),                        # its height range above the foot (strata, crest varies)
    "cliff_bulge": (19.5, 41.5, 93.6),              # where it reaches into the land round the tunnel: y0, y1, face x
    "tunnel": dict(width=4.2, height=4.4),          # clear profile of the coaster's rock tunnel
    "bake_refine": 0.03,                            # share of extra triangles the contact-shade bake may add (nkbake)
    "palette": ("neon_pink", "neon_cyan", "neon_violet", "neon_gold"),
    "seed": 31,
}
P = PARAMS

# ==================================================================================================== derived
PI, TAU = math.pi, math.tau
V = Vector
R = random.Random(P["seed"])
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0     # yaw of something FACING that way
FACING = {"N": NORTH, "S": SOUTH, "E": EAST, "W": WEST}
PINK, CYAN, VIOLET, GOLDN = P["palette"]

GATES = {g[0]: g for g in park.PORTALS}
HUB = GATES["circuit_gate"]
SMUG = GATES["smuggler_stair"]
POST = GATES["east_postern"]
B = park.base(HUB[2], HUB[3])
TOP = park.base(POST[2], POST[3])
D8, D12, YARD = P["deck_lo"], P["deck_hi"], P["yard"]
ST = TOP + P["station_rise"]
STOREY, PARA = P["storey"], P["parapet"]

BW = P["blvd_west"]
GX0 = BW - P["gallery_w"]
EX = BW + P["carriageway"]
EGX1 = EX + P["east_gallery_w"]
ERX1 = EGX1 + P["east_block_d"]
BY0, BY1 = P["blvd_y"]
HUB_Y = HUB[3]
BEAT = (HUB_Y - P["beat_w"] / 2, HUB_Y + P["beat_w"] / 2)
WWX = P["west_wall_x"]
SWY = P["south_wall_y"]

nk.begin("circuit")
import circuit_parts as cp  # noqa: E402  (after nk.begin: it registers the Circuit's materials)
from circuit_parts import GLOSS, STEEL, WALL, PAVE, frame, line  # noqa: E402
cp.WINDOW_MIX[:] = P["window_mix"]
KIT_MIX = (P["window_mix"][1], P["window_mix"][2], P["window_mix"][0])     # the block kit's order: magenta, cyan, amber
PLATE = nk.mat_def("circuit_deck_plate", "#2a2438", 0.38, 0.6)   # dark steel plate: no veined marble in the Circuit
GD = cp._mod("asset_garden")


def tree(kind, x, y, z=None, lod=0, scale=1.0, seed=1, collide=True, **o):
    """A tree from the shared garden kit in the Circuit palette (blossom: broad, petals; pine: crag); z None =
    the ground there. Its collider circle when it stands where people walk."""
    if z is None:
        z = nk.ground(x, y, 30)
    if GD is None:
        nk.prop("tree_blossom" if kind == "blossom" else "tree_pine", (x, y, z), 0.0, scale)
        return None
    if kind == "blossom":
        o.setdefault("forks", 4)
        o.setdefault("petals", True)
    if kind == "pine":
        o.setdefault("style", "crag")
    r = getattr(GD, kind)(x, y, z, yaw=(seed * 2.399) % TAU, scale=scale, palette="circuit", seed=seed, lod=lod, **o)
    TREE_TRIS[0] += r.get("tris", 0) if isinstance(r, dict) else 0
    c = r.get("collider") if isinstance(r, dict) else None
    if collide and c:
        nk.collider_circle(c[0], c[1], max(0.3, c[2]), z0=z - 0.5, z1=z + 3.0)
    return r

BOLT = P["bolt"]
CAFE = P["cafe"]
RASK = P["rask"]
BOLT_X0, BOLT_X1, BOLT_Y0, BOLT_Y1 = BOLT[:4]
GAP_Y = (RASK[3] + 0.05, P["stack"][2])
STACK = P["stack"]
STAIR = P["stair"]
BALC = (BOLT_X1 + 0.05, BOLT_X1 + 0.05 + P["balc_w"], P["bridge_y"][1] - P["bridge_w"] / 2 - 0.2, P["ndeck_y"][1])
STAGE_X0, STAGE_X1 = BALC[1], P["stage_back"]
STAGE_Y = P["stage_y"]
STAGE = (STAGE_X0, STAGE_X1, STAGE_Y - P["stage_w"] / 2, STAGE_Y + P["stage_w"] / 2)
SQUARE = (ERX1, STAGE_X0, CAFE[3], BOLT_Y0)
NDECK = (STAIR[1], BALC[1], P["ndeck_y"][0], P["ndeck_y"][1])
LEDGE = P["ledge"]
TUNNEL_X = P["tunnel_x"]
RAMP, LANDING, PLATFORM = P["ramp"], P["landing"], P["platform"]
NEON_X = (RAMP[1] + P["slot_w"], RAMP[1] + P["slot_w"] + P["neon_row_d"])
YWALL = P["yard_wall_y"]
NOODLES = P["noodles"]
DEPOT = P["depot"]


HEX = {"neon_pink": "#ff2e9e", "neon_cyan": "#38d8ff", "neon_violet": "#9d5cff", "neon_gold": "#ffb020",
       "pink": "#ff2e9e", "cyan": "#38d8ff", "violet": "#9d5cff", "gold": "#ffb020", "red": "#ff3050"}


def spill(pos, yaw, w, h, color, floor=None):
    """The wall wash and ground pool of a big neon sign (PARAMS sign_spill); color = a palette name or hex."""
    cp.sign_spill(pos, yaw, w, h, HEX.get(color, color), floor=floor, **P["sign_spill"])


def split(a, b, n):
    """n equal spans from a to b."""
    return [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]


def kerb_points(a, b, spacing):
    """Evenly spaced points from a to b (inclusive), at about `spacing`."""
    n = max(1, int(round(abs(b - a) / spacing)))
    return [a + (b - a) * k / n for k in range(n + 1)]


# ==================================================================================================== 1. GROUND
def mouth_grow(y):
    """Metres the tunnel's trench (and its lining) widens each side at y: the flare of the north cave mouth."""
    pn = P["portal_n"]
    t = (y - (P["cliff_bulge"][1] - pn["flare"])) / pn["flare"]
    return max(0.0, min(1.0, t)) * (pn["width"] - P["tunnel"]["width"]) / 2


MOUTH_X0 = (TUNNEL_X[0] + TUNNEL_X[1]) / 2 - P["portal_n"]["width"] / 2 - 1.2     # the rail west of the mouth


def height(x, y):
    l0, l1, l2, l3 = LEDGE
    if y >= YWALL + 0.4 or (x >= l0 and y >= l2 - 0.6):
        if x >= l0 and y < YWALL + 1.4:                       # the rock above the tunnel
            if 87.2 <= x <= 90.8 and y > l3:
                return YARD                                   # the cut for the Ledge's stair
            if TUNNEL_X[0] - mouth_grow(y) <= x <= TUNNEL_X[1] + mouth_grow(y):
                return 10.4 if y < l2 + 1.4 else 10.2
            if x <= l1 and y <= l3:
                return D12
            return D12 + 5.0 if y < l3 + 1.1 else YARD + 3.0
        if x <= RAMP[1] and RAMP[2] <= y < LANDING[2]:
            return YARD + (TOP - YARD) * min(1.0, max(0.0, (y - RAMP[2] - 2.0) / (LANDING[2] - RAMP[2] - 2.0)))
        if x <= LANDING[1] and LANDING[2] <= y <= LANDING[3]:
            return TOP
        return YARD
    if y >= YWALL - 0.6:
        return B + (YARD - B) * (y - (YWALL - 0.6))           # the face of the yard's retaining wall
    return B


def material(x, y):
    if y >= YWALL + 0.4:
        if x >= LEDGE[0] and y < YWALL + 1.9:
            return "rock"
        if x <= LANDING[1] and LANDING[2] <= y <= LANDING[3]:
            return PLATE
        return PAVE
    if x >= LEDGE[0] and y >= LEDGE[2] - 0.6:
        return "rock"
    if BW <= x <= EX and BY0 <= y <= BY1:
        return PAVE
    if WWX <= x <= GX0 and BEAT[0] <= y <= BEAT[1]:
        return PAVE
    return PAVE


nk.terrain(height, material, lambda x, y: False)


def ground_details():
    # the canyon's carriageway: wet asphalt, chrome kerbs, a lane line of light (no paint-spill puddles)
    nk.pave([(BW, BY0 + 4), (EX, BY0 + 4), (EX, BY1), (BW, BY1)], PAVE, lift=0.03)
    for x in (BW + 0.2, EX - 0.2):
        nk.road_on([(x, BY0 + 4), (x, BY1)], 0.3, "chrome", lift=0.06)
    xc = (BW + EX) / 2
    for y in kerb_points(BY0 + 6, BY1 - 1, 4.0):
        nk.box((0.18, 1.8, 0.02), (xc, y, B + 0.035), CYAN)
    nk.pave([(WWX, BEAT[0]), (GX0, BEAT[0]), (GX0, BEAT[1]), (WWX, BEAT[1])], PAVE, lift=0.03)
    # Puddle Square: a ring of dark marble round a heart of pink inlay
    pc = (xc, BY0 + 9.0)
    nk.disc_on(pc[0], pc[1], 6.0, PLATE, lift=0.04, inner=5.6, seg=40, rings=1)
    heart = [(pc[0] + p[0], pc[1] + p[2]) for p in cp.heart_pts(0, 0, 3.2, 0, 24)]
    nk.add([(x, y, B + 0.05) for x, y in heart], [list(range(len(heart)))[::-1]], PINK)
    # Soundcheck Square: stage lines
    for k, x in enumerate(kerb_points(SQUARE[0] + 1.0, SQUARE[1] - 1.0, 2.2)):
        nk.box((0.12, SQUARE[3] - SQUARE[2] - 2.0, 0.02), (x, (SQUARE[2] + SQUARE[3]) / 2, B + 0.035), VIOLET if k % 2 else PINK)
    nk.wet_ground([(BW, BY0), (EX, BY0), (EX, BY1), (BW, BY1)], B, amount=0.95, id="canyon")
    nk.wet_ground([(WWX, BEAT[0]), (GX0, BEAT[0]), (GX0, BEAT[1]), (WWX, BEAT[1])], B, amount=0.9, id="beat_street")
    y_open = CAFE[3] + P["cafe_terrace"] + 0.5                     # the open square in front of the shell: a mirror
    nk.wet_ground([(SQUARE[0], SQUARE[2]), (SQUARE[1], SQUARE[2]), (SQUARE[1], y_open), (SQUARE[0], y_open)], B, amount=0.9, id="square")
    nk.wet_ground([(SQUARE[0], y_open), (SQUARE[1], y_open), (SQUARE[1], SQUARE[3] - 3.0), (SQUARE[0], SQUARE[3] - 3.0)], B, amount=0.9,
                  puddle=True, id="square_open")
    nk.wet_ground([(SQUARE[0], SQUARE[3] - 3.0), (SQUARE[1], SQUARE[3] - 3.0), (SQUARE[1], SQUARE[3]), (SQUARE[0], SQUARE[3])], B, amount=0.9, id="square_n")
    nk.wet_ground([(NEON_X[1], YWALL + 0.6), (LEDGE[0], YWALL + 0.6), (LEDGE[0], PLATFORM[2]), (NEON_X[1], PLATFORM[2])], YARD, amount=0.8, id="yard")


# ==================================================================================================== 2. DECKS
def retaining(a, b, z_lo, z_hi, mat=WALL, glow=PINK, thick=0.8, beading=True):
    """A retaining wall; z_hi may be a function of the point along it (a wall that follows a ramp)."""
    hi = z_hi if callable(z_hi) else (lambda p: z_hi)
    A, Bp = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    n = max(1, int((Bp - A).length / 2.0))
    for k in range(n):
        p, q = A.lerp(Bp, k / n), A.lerp(Bp, (k + 1) / n)
        zp, zq = hi(p), hi(q)
        nk._wall_seg((p.x, p.y, 0), (q.x, q.y, 0), thick, z_lo - 0.6, z_lo - 0.6, zp - 0.02, zq - 0.02, mat)   # (top 2 cm under its cap)
        nk._wall_seg((p.x, p.y, 0), (q.x, q.y, 0), thick + 0.14, zp, zq, zp + 0.14, zq + 0.14, "chrome")
    d = (Bp - A).normalized()
    s = V((-d.y, d.x, 0)) * (thick / 2 + 0.03)
    pts = [A.lerp(Bp, k / n) for k in range(n + 1)]
    if glow:
        for sg in (-1, 1):
            nk.tube([V((p.x, p.y, hi(p) - 0.5)) + s * sg for p in pts], 0.035, glow, sides=4)
    if beading:
        cp.bead([V((p.x, p.y, hi(p) + 0.24)) for p in pts], P["bulb_spacing"])
    if min(hi(p) for p in pts) - z_lo >= 3.0:
        nk.occluder(a, b, z_lo - 0.5, min(hi(p) for p in pts))


def ramp_z(p):
    return nk.terrain_height(p.x - 0.6, p.y) or YARD


def structure():
    x0, x1 = STAIR
    xc, w = (x0 + x1) / 2, x1 - x0
    l0, l1 = P["stair_land"]
    # --- the yard's retaining wall (the step from the canyon floor to the coaster yard)
    for a, b in (((GX0, YWALL), (x0, YWALL)), ((x1, YWALL), (LEDGE[0], YWALL))):
        retaining(a, b, B, YARD, glow=VIOLET)
    # --- the grand stair: street -> landing -> yard
    cp.stairs((xc, BY1, B), (xc, l0, D8), w, GLOSS, rise=0.16, side=WALL)
    nk.deck([(GX0, l0), (x1, l0), (x1, l1), (GX0, l1)], D8, GLOSS, to_ground=True, side=WALL)   # (from the gallery's own edge: they met at a corner)
    cp.stairs((xc, l1, D8), (xc, YWALL + 0.4, YARD), w, GLOSS, rise=0.16, side=WALL)
    # the landing is a solid block down to the street and the upper flight a solid stair: nothing kept a walker out
    # of them from the west (the landing's side, the flight's open flank)
    nk.collider_box((GX0 + x1) / 2, (l0 + l1) / 2, x1 - GX0, l1 - l0, z0=B - 1.0, z1=D8 - 0.5)
    ny = 4
    for k in range(ny):
        ya, yb = l1 + (YWALL + 0.4 - l1) * k / ny, l1 + (YWALL + 0.4 - l1) * (k + 1) / ny
        nk.collider_box(xc, (ya + yb) / 2, w, yb - ya, z0=B - 1.0, z1=D8 + (YARD - D8) * k / ny + 0.1)
    for x in (x0 - 0.15, x1 + 0.15):                                     # cheek walls with neon and beading
        nk._wall_seg((x, BY1, 0), (x, l0, 0), 0.3, B - 0.4, B - 0.4, B + 0.9, D8 + 0.9, WALL)
        nk.tube([(x, BY1, B + 1.0), (x, l0, D8 + 1.0)], 0.05, PINK, sides=4)
        cp.bead([(x, BY1, B + 1.15), (x, l0, D8 + 1.15)], P["bulb_spacing"])
        nk.collider_box(x, (BY1 + l0) / 2, 0.3, l0 - BY1, z0=B - 0.5, z1=D8 + 1.6)
    nk._wall_seg((x1 + 0.15, l1, 0), (x1 + 0.15, YWALL + 0.4, 0), 0.3, D8 - 0.4, D8 - 0.4, D8 + 0.9, YARD + 0.9, WALL)
    cp.bead([(x1 + 0.15, l1, D8 + 1.05), (x1 + 0.15, YWALL + 0.4, YARD + 1.05)], P["bulb_spacing"])
    for k in range(9):                                                   # light strips in the risers
        y = BY1 + 0.4 + k * (l0 - BY1) / 9
        nk.box((w - 0.4, 0.05, 0.05), (xc, y, B + (D8 - B) * (y - BY1) / (l0 - BY1) + 0.02), VIOLET if k % 2 else CYAN)
    # --- the west Arcade Gallery (+deck_lo) over the canyon's west walk, from Puddle Square to the landing
    g2, g3 = P["gallery_y"]
    cp.steel_deck(GX0, BW, g2, g3, D8, skip_legs=[(GX0 - 1, GX0 + 1.0, g2, g3)])
    if x0 - 2.0 - BW > 0.05:                                            # (no zero-width deck: mesh validation)
        cp.steel_deck(BW, x0 - 2.0, l0, l1, D8, legs=False)
    by = P["bridge_y"]
    hw = P["bridge_w"] / 2
    b3 = P["bridge3_y"]
    cuts = [g2 + 0.1] + sorted([by[0] - hw, by[0] + hw, by[1] - hw, by[1] + hw, b3 - hw, b3 + hw]) + [l0]
    for k in range(0, len(cuts), 2):
        cp.guard([(BW - 0.1, cuts[k], D8), (BW - 0.1, cuts[k + 1], D8)])
    cp.guard([(GX0 + 0.1, g2 + 0.1, D8), (GX0 + 1.2, g2 + 0.1, D8)])
    if x0 - 2.0 - BW > 0.05:
        cp.guard([(BW, l1 - 0.1, D8), (x0 - 2.0, l1 - 0.1, D8)])
    # its south stair down to Puddle Square
    gx = (GX0 + BW) / 2
    cp.flight((gx, g2, D8), (gx, g2 - (D8 - B) / 0.16 * 0.3, B), P["gallery_w"] - 0.4, glow=CYAN)
    # --- the east Arcade Gallery (+deck_lo) over the east walk, in front of the east row
    e0, e1 = P["east_row_y"]
    cp.steel_deck(EX, EGX1, e0, e1, D8, skip_legs=[(EGX1 - 1.0, EGX1 + 1.0, e0 - 1, e1 + 1)])
    cp.guard([(EX + 0.1, e0 + 0.1, D8), (EX + 0.1, b3 - hw, D8)])
    cp.guard([(EX + 0.1, b3 + hw, D8), (EX + 0.1, by[0] - hw, D8)])
    cp.guard([(EX + 0.1, by[0] + hw, D8), (EX + 0.1, e1 - 0.1, D8), (EGX1 - 0.1, e1 - 0.1, D8)])
    cp.guard([(EX + 0.1, e0 + 0.1, D8), (EGX1 - 0.1, e0 + 0.1, D8)])
    for y0, y1 in ((BEAT[0], BEAT[1]),):                                 # rail over the passage to the square
        cp.guard([(EGX1 - 0.1, y0, D8), (EGX1 - 0.1, y1, D8)], glow=CYAN)
    # --- the Stack's club deck (+deck_lo) and roof (+deck_hi), with the inner stair between them
    s0, s1, s2, s3 = STACK
    sx = P["stack_stair_x"]
    # the club deck stops at the inner stair's sides: a deck under the open stair would sit within one reach
    # level (1.5 m) of its lower treads and the flood fill (and guests) would never step onto them
    sh = 1.65
    cp.steel_deck(s0 + 4.0, sx - sh, s2, s3, D8, legs=False, mat=GLOSS)
    cp.steel_deck(sx + sh, s1, s2, s3, D8, legs=False, mat=GLOSS)
    cp.steel_deck(sx - sh, sx + sh, s2, s2 + 1.6, D8, legs=False, mat=GLOSS)
    cp.steel_deck(sx - sh, sx + sh, s3 - 4.4, s3, D8, legs=False, mat=GLOSS)
    cp.stairs((sx, s2 + 1.6, D8), (sx, s3 - 4.4, D12), 3.2, GLOSS, rise=0.16, solid=False, side=STEEL)
    gy = s2 + 3.4                                                        # open at the foot: the way onto the stair
    cp.guard([(sx + 1.7, gy, D8 + (D12 - D8) * (gy - s2 - 1.6) / (s3 - s2 - 6.0)), (sx + 1.7, s3 - 4.4, D12)], h=1.0, glow=CYAN)
    cp.steel_deck(sx + 1.6, s1, s2, s3, D12, legs=False)
    cp.steel_deck(s0 + 4.0, sx + 1.6, s3 - 4.4, s3, D12, legs=False)
    rx = (s0 + s1) / 2 - 0.75                                            # the ramp to the yard leaves here
    cp.guard([(s0 + 4.1, s3 - 4.3, D12), (s0 + 4.1, s3 - 0.1, D12), (rx - 1.8, s3 - 0.1, D12)])
    cp.guard([(rx + 1.8, s3 - 0.1, D12), (s1 - 0.1, s3 - 0.1, D12), (s1 - 0.1, P["high_wire_y"] + 1.7, D12)])
    cp.guard([(s1 - 0.1, P["high_wire_y"] - 1.7, D12), (s1 - 0.1, s2 + 0.1, D12), (sx + 1.6, s2 + 0.1, D12),
              (sx + 1.6, s3 - 4.4, D12)], glow=PINK)
    cp.guard([(s0 + 4.1, s2 + 0.1, D8), (s0 + 4.1, s3 - 0.1, D8), (s1, s3 - 0.1, D8)], glow=VIOLET)
    cp.guard([(s0 + 4.1, s2 + 0.1, D8), (GX0, s2 + 0.1, D8)], glow=VIOLET)
    for x in (s0 + 4.2, sx + 2.0, sx + 6.0, s1 - 0.2):                  # the Stack's frame
        for y in (s2 + 0.2, s3 - 0.2):
            cp.column(x, y, B, D12 - 0.4, 0.2, glow=PINK if x in (s0 + 4.2, s1 - 0.2) else None)
    # --- ramp from the Stack's roof down to the yard at the foot of the Postern Ramp
    nk.ramp((rx, s3, D12), (rx, RAMP[2] + 0.4, YARD), 3.5, GLOSS, side=STEEL)
    for dx in (-1.85, 1.85):
        cp.guard([(rx + dx, s3, D12), (rx + dx, RAMP[2] + 0.4, YARD)], glow=CYAN)
    # --- the North Deck and the Stage Balcony (+deck_lo), the fire stair down into Soundcheck Square
    cp.steel_deck(NDECK[0], NDECK[1], NDECK[2], NDECK[3], D8, skip_legs=[(NDECK[0] - 1, NDECK[0] + 1.5, NDECK[2] - 1, NDECK[3] + 1)])
    cp.steel_deck(BALC[0], BALC[1], BALC[2], NDECK[2], D8)
    hx = P["high_wire_y"]
    cp.guard([(NDECK[0] + 0.1, NDECK[3] - 0.1, D8), (BALC[1] - 0.1, NDECK[3] - 0.1, D8), (BALC[1] - 0.1, BALC[2] + 0.1, D8),
              ((BALC[0] + BALC[1]) / 2 + 1.6, BALC[2] + 0.1, D8)])
    cp.guard([(BALC[0] + 0.1, by[1] + hw, D8), (BALC[0] + 0.1, NDECK[2] - 0.1, D8), (NDECK[0] + 0.1, NDECK[2] - 0.1, D8),
              (NDECK[0] + 0.1, NDECK[2] + 0.2, D8)])
    fx = (BALC[0] + BALC[1]) / 2
    cp.flight((fx, BALC[2], D8), (fx, BALC[2] - (D8 - B) / 0.16 * 0.3, B), P["balc_w"] - 0.2)
    # --- footbridges across the canyon (+deck_lo) and the High Wire (+deck_hi) to the Ledge
    cp.cable_bridge((BW, by[0]), (EX, by[0]), D8, w=P["bridge_w"], hump=0.2, mast_h=5.0, glow=(CYAN, PINK))
    cp.cable_bridge((BW, by[1]), (BALC[0], by[1]), D8, w=P["bridge_w"], hump=0.3, mast_h=5.0)
    cp.cable_bridge((BW, b3), (EX, b3), D8, w=P["bridge_w"], hump=0.2, mast_h=5.0, glow=(PINK, CYAN))
    cp.cable_bridge((s1, hx), (LEDGE[0], hx), D12, w=P["bridge_w"], hump=0.5, mast_h=6.5, glow=(CYAN, PINK))
    # --- the Ledge: guards on its cliff edges, a stair cut down to the yard
    l0_, l1_, l2_, l3_ = LEDGE
    nk.pave([(l0_, l2_), (l1_, l2_), (l1_, l3_), (l0_, l3_)], PLATE, lift=0.04)
    cp.guard([(l0_, l2_ + 0.2, D12), (l1_ - 0.1, l2_ + 0.2, D12), (l1_ - 0.1, l3_ - 0.1, D12), (90.6, l3_ - 0.1, D12)], glow=CYAN)
    cp.guard([(l0_ + 0.1, hx + 1.7, D12), (l0_ + 0.1, l3_ - 0.1, D12), (87.4, l3_ - 0.1, D12)], glow=CYAN)
    cp.guard([(l0_ + 0.1, l2_ + 0.2, D12), (l0_ + 0.1, hx - 1.7, D12)], glow=CYAN)
    cp.flight((89.0, l3_, D12), (89.0, YWALL + 1.6, YARD), 3.0, glow=PINK, solid=True)
    # --- the Postern Ramp: its east edge is open, a low wall and a rail looking down into the slot and the yard
    retaining((RAMP[1], RAMP[2]), (RAMP[1], LANDING[2]), YARD, lambda p: max(YARD + 0.1, ramp_z(p)), glow=CYAN, beading=False)
    cp.guard([(RAMP[1] - 0.2, RAMP[2] + 2.0), (RAMP[1] - 0.2, LANDING[2])], glow=PINK, ref=TOP)
    retaining((RAMP[1], LANDING[2]), (LANDING[1], LANDING[2]), YARD, TOP, glow=CYAN)
    retaining((LANDING[1], LANDING[2]), (LANDING[1], PLATFORM[2]), YARD, TOP, glow=PINK)
    retaining((LANDING[0] + 3.0, LANDING[3]), (LANDING[1], LANDING[3]), YARD, TOP, glow=VIOLET)
    retaining((LANDING[1], PLATFORM[3]), (LANDING[1], LANDING[3]), YARD, TOP, glow=VIOLET)
    cp.guard([(RAMP[1] - 0.2, LANDING[2], TOP), (LANDING[1] - 0.2, LANDING[2] + 0.2, TOP), (LANDING[1] - 0.2, PLATFORM[2] - 0.1, TOP)], glow=PINK)
    cp.guard([(LANDING[1] - 0.2, PLATFORM[3] + 0.1, TOP), (LANDING[1] - 0.2, LANDING[3] - 0.2, TOP), (LANDING[0] + 3.2, LANDING[3] - 0.2, TOP)], glow=PINK)
    # --- the station viaduct (+postern): deck on steel arches across the yard
    p0, p1, p2, p3 = PLATFORM
    cp.steel_deck(p0, p1, p2, p3, TOP, legs=False)
    cp.guard([(p0, p3 - 0.1, TOP), (p1 - 0.1, p3 - 0.1, TOP), (p1 - 0.1, p2 + 0.1, TOP)], glow=VIOLET)
    ax0, ax1 = P["arcade_x"]
    for k, x in enumerate(kerb_points(ax1, p1 - 0.4, 4.5)):
        for y in (p2 + 0.3, p3 - 0.3):
            cp.column(x, y, YARD, TOP - 0.4, 0.24, glow=CYAN if k % 2 else None)
        if x < p1 - 1.0:
            xn = min(x + 4.5, p1 - 0.4)
            for y in (p2 + 0.3, p3 - 0.3):                             # steel arches between the legs
                arc = [(x + (xn - x) * j / 10, y, TOP - 0.5 - 1.6 * math.sin(PI * j / 10)) for j in range(11)]
                nk.tube(arc, 0.12, STEEL, sides=5)
                nk.tube([(a, b + (0.14 if y < 78 else -0.14) * -1, c - 0.1) for a, b, c in arc], 0.03, CYAN if y < 78 else VIOLET, sides=3)
    cp.bead([(ax1, p2 + 0.1, TOP - 0.35), (p1, p2 + 0.1, TOP - 0.35)], P["bulb_spacing"])


# ==================================================================================================== 3. BUILDINGS
HOUSES = {}
BOXES = []   # (x0, x1, y0, y1, roof z) of solid volumes: the coaster's bents may stand on them


def house(key, rect, floors, yaw, seed, **kw):
    """A named shop's block (Rask Wear, Cartridge Heart, Love Byte Cafe): a Circuit block whose front faces yaw."""
    x0, x1, y0, y1 = rect[:4]
    r = cblock(x0, x1, y0, y1, B, floors, yaw, seed, **kw)
    HOUSES[key] = (rect, (x0 + x1) / 2, (y0 + y1) / 2, yaw, r)
    return r


def front_of(key, out=0.0, z=0.0, along=0.0):
    """A point on the front face of a named block (out = metres in front of it, along = to the viewer's right)."""
    rect, x, y, yaw, r = HOUSES[key]
    d = (rect[1] - rect[0]) if abs(math.sin(yaw)) > 0.5 else (rect[3] - rect[2])
    return frame((x, y, B), yaw)(along, -d / 2 - out, z)


def track_floors(x0, x1, y0, y1, z, want, gap=1.6):
    """The most floors (<= want) a block on this footprint can have and stay under the coaster."""
    low = 1e9
    for p in TRACK.GEO:
        if x0 - 1.2 <= p.x <= x1 + 1.2 and y0 - 1.2 <= p.y <= y1 + 1.2:
            low = min(low, p.z - 1.05)
    f = want
    while f > 1 and z + cp.block_height(f, STOREY, PARA) + gap > low:
        f -= 1
    return f


BLOCKS = []


KIT_LIFT = 0.02      # the kit's own floors, door slabs and thresholds lie at the block's z: 2 cm over the street, never in it


def cblock(x0, x1, y0, y1, z, floors, facing, seed, **kw):
    """A Circuit block on the rectangle, front facing `facing` (yaw), floors clamped under the coaster."""
    f = track_floors(x0, x1, y0, y1, z, floors)
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = (x1 - x0, y1 - y0) if abs(math.sin(facing)) < 0.5 else (y1 - y0, x1 - x0)
    kw["opts"] = dict(kw.get("opts", {}), window_mix=KIT_MIX)
    r = cp.block(x, y, z + KIT_LIFT, w, d, f, facing, seed, storey=STOREY, parapet=PARA, bead_spacing=P["bulb_spacing"], **kw)
    BOXES.append((x0, x1, y0, y1, r["top"]))
    BLOCKS.append((x0, x1, y0, y1, z, r))
    return r


def buildings():
    # the three named shops, now Circuit blocks (round 2): Rask Wear, Cartridge Heart, Love Byte Cafe
    s = P["seed"]
    house("rask", RASK, RASK[4], SOUTH, s + 51, opts={"ground": "arcade", "wall": "plum"}, sign=False)
    house("bolt", BOLT, BOLT[4], WEST, s + 52, opts={"ground": "club", "wall": "slate"}, sign=False)
    house("cafe", CAFE, CAFE[4], NORTH, s + 53, opts={"ground": "cafe", "wall": "soot", "awning": True}, sign=False)
    # the west side: the Amp Hall in the corner, a row of blocks to the gallery, the Cellar under the coaster
    amp_x1 = WWX + P["amp_hall_w"]
    cblock(WWX, amp_x1, SWY, BEAT[0] - 0.8, B, 3, EAST, s + 1, shop=False, glow=(PINK, CYAN))
    for k, (y0, y1) in enumerate(split(SWY, BEAT[0] - 0.2, P["west_row_n"])):
        cblock(amp_x1 + 0.1, GX0 - 0.3, y0 + 0.05, y1 - 0.05, B, P["west_floors"], EAST, s + 2 + k, glow=(VIOLET, PINK))
    cblock(WWX, RASK[0] - 0.05, BEAT[1] + 0.9, GAP_Y[0] - 0.4, B, P["cellar_floors"], SOUTH, s + 5, sides=1, glow=(CYAN, PINK))
    # the east side: two blocks either side of Beat Street's axis, behind the east gallery
    e0, e1 = P["east_row_y"]
    for k, (y0, y1) in enumerate(((e0, BEAT[0]), (BEAT[1], e1))):
        cblock(EGX1, ERX1, y0, y1, B, P["east_floors"], WEST, s + 6 + k, glow=(PINK, CYAN) if k else (CYAN, PINK))
    # the bus depot against the lagoon wall
    cblock(DEPOT[0], DEPOT[1], DEPOT[2], DEPOT[3], B, DEPOT[4], NORTH, s + 8, shop=False, sides=2)
    # the coaster yard: Neon Row facing the Postern Ramp across the slot, the yard blocks, the north row
    for k, (y0, y1) in enumerate(split(P["neon_row_y"][0], P["neon_row_y"][1], P["neon_row_n"])):
        cblock(NEON_X[0], NEON_X[1], y0 + 0.1, y1 - 0.1, YARD, P["neon_row_floors"], WEST, s + 10 + k,
               glow=((PINK, CYAN), (CYAN, VIOLET), (VIOLET, PINK))[k % 3])
    for k, (x0, x1, y0, y1, f, fc) in enumerate(P["yard_blocks"]):
        cblock(x0, x1, y0, y1, YARD, f, FACING[fc], s + 20 + k)
    nx0, nx1 = P["north_row_x"]
    for k, (x0, x1) in enumerate(split(nx0, nx1, P["north_row_n"])):
        cblock(x0 + 0.1, x1 - 0.1, 103.8 - P["north_row_d"], 103.8, YARD, P["north_row_floors"], SOUTH, s + 30 + k)


def stack_hall():
    """The Stack's ground-floor hall (Pixel Parlour) and its skin: lit fronts, screens with something on them."""
    s0, s1, s2, s3 = STACK
    nk.box((s1 - 0.3 - s0, s3 - s2 - 0.6, D8 - B - 0.4), ((s0 + s1 - 0.3) / 2, (s2 + s3) / 2, B), cp.BRICK)
    nk.collider_box((s0 + s1 - 0.3) / 2, (s2 + s3) / 2, s1 - 0.3 - s0, s3 - s2 - 0.6, z0=B - 1, z1=D8 - 0.5)
    nk.occluder((s0 + 0.5, (s2 + s3) / 2), (s1 - 0.8, (s2 + s3) / 2), B - 0.5, D8 - 0.5)
    BOXES.append((s0, s1, s2, s3, D12 + 1.2))
    Fe = frame((s1 - 0.3, (s2 + s3) / 2, B), EAST)                       # canyon face: screens over a lit front
    rr = random.Random(P["seed"] + 40)
    cp.shopfront(Fe, EAST, -(s3 - s2) / 2 + 0.6, (s3 - s2) / 2 - 0.6, -0.02, 0.0, rr, PINK)
    Fg = frame(((s0 + s1) / 2, s2 + 0.3, B), SOUTH)                      # Gap face: three screens and a door
    for k, (xx, pat) in enumerate(((-5.5, "eq"), (0.0, "scan"), (5.5, "heart"))):
        cp.screen(Fg, SOUTH, xx, -0.06, 0.9, 3.2, 2.0, pat, k + 3)
    # the west skin above the decks (the Stack backs onto the park wall): a Circuit block face
    cblock(s0, s0 + 4.0, s2, s3, B, 3, EAST, P["seed"] + 41, shop=False, sides=1, fire_escape=False, roof=False)


def gap_closer():
    """The Gap ends at the park wall: close the vista with a lit poster wall under a neon bolt."""
    y0, y1 = GAP_Y
    F = frame((WWX + 0.35, (y0 + y1) / 2, B), EAST)
    w = y1 - y0 - 0.4
    nk.box((0.3, w, 7.6), (WWX + 0.2, (y0 + y1) / 2, B), cp.BRICK)
    for k, (xx, pat) in enumerate(((-w / 4, "board"), (w / 4, "eq"))):
        cp.screen(F, EAST, xx, -0.05, 1.2, w / 2 - 0.5, 2.4, pat, 50 + k)
    cp.bolt_tube(F, 0, -0.1, 6.0, 1.6, mat=GOLDN, r=0.07)
    cp.rect_outline(F, -w / 2 + 0.1, w / 2 - 0.1, 0.3, 7.3, -0.1, VIOLET, 0.04)
    cp.bead([F(-w / 2, -0.1, 7.7), F(w / 2, -0.1, 7.7)], P["bulb_spacing"])


def cellar_front():
    """The Cellar's door on Beat Street: a club entrance under a violet frame and a neon heart."""
    x0, x1 = WWX, RASK[0] - 0.05
    F = frame(((x0 + x1) / 2, BEAT[1] + 0.85, B), SOUTH)
    nk.box((2.4, 0.1, 2.5), F(0, -0.02, 0), "black", yaw=SOUTH)
    cp.rect_outline(F, -1.4, 1.4, 0, 2.7, -0.08, VIOLET, 0.05)
    cp.neon_heart(F, 0, -0.1, 3.1, 0.9, PINK, r=0.05)
    cp.screen(F, SOUTH, -(x1 - x0) / 2 + 2.2, -0.08, 0.8, 2.8, 1.8, "eq", 61)


# ==================================================================================================== 4. THE COASTER
TRACK = None
RIDE = {}
AC = cp._mod("asset_coaster")


def ctrl():
    return [(x, y, ST if z == "ST" else z) for x, y, z in P["coaster_out"]]


def _pts(lst):
    return [(x, y, ST if z == "ST" else z) for x, y, z in lst]


def _lead(e, end=False, d=(3.0, 6.0)):
    """Points on the straight that continues an element's start backwards (or its end forwards)."""
    s = V(e["end"] if end else e["start"])
    q = V(e["points"][-2] if end else e["points"][1])
    h = (s - q) if end else (q - s)
    h.z = 0
    h.normalize()
    return [tuple(s + h * k) for k in d] if end else [tuple(s - h * k) for k in sorted(d, reverse=True)]


def _relax(j, elems, iters):
    """Resample the joined path every metre and relax the hand-laid stretches (never the elements) so the
    curvature changes gently: the validator's jerk limit."""
    ln = AC.Line(j["points"], j["up"], None, True, 1.0)
    Pt = [V(p) for p in ln.P]
    epts = [(V(q), (e.get("up") or [None] * len(e["points"]))[i]) for e in elems for i, q in enumerate(e["points"])]
    fixed, ups = [], []
    for p in Pt:
        best = min(epts, key=lambda t: (t[0] - p).length_squared)
        f = (best[0] - p).length < 0.6
        fixed.append(f)
        ups.append(best[1] if f else None)
    n = len(Pt)
    w = [0.0 if fixed[i] else 1.0 for i in range(n)]
    for _ in range(3):
        w = [0.0 if fixed[i] else min(w[i], 0.5 * (w[(i - 1) % n] + w[(i + 1) % n]) + 0.25) for i in range(n)]
    for _ in range(iters):
        Q = Pt[:]
        for i in range(n):
            if w[i] > 0:
                Q[i] = Pt[i] + ((Pt[(i - 1) % n] + Pt[(i + 1) % n]) * 0.5 - Pt[i]) * 0.5 * w[i]
        Pt = Q
    return [tuple(p) for p in Pt], ups


def ride_route(ground=None, structure=False, lod=0):
    """The ride: kit elements joined by the hand-laid stretches of PARAMS. With structure=True the loop and the
    helix build their own steel (A-frames, gantry, column and arms). Returns the elements and the centreline."""
    lpp, hp, sw, xt = P["loop"], P["helix"], P["sw_turn"], P["exit_turn"]
    lc = lpp["center"]
    lc = (lc[0], lc[1], max(lc[2], D8 + 4.6))            # keep 3.6 m of headroom over the west gallery's end
    lp = AC.loop(lc, lpp["radius"], (1, 0), height=lpp["height"], hand=lpp["hand"], lead=lpp["lead"],
                 ground=ground, structure=structure, lod=lod)
    hx = AC.helix(hp["center"], hp["radius"], turns=hp["turns"], drop=hp["drop"], direction=hp["direction"],
                  hand=hp["hand"], speed=hp["speed"], ease=hp["ease"], ground=ground, structure=structure, lod=lod)
    A = ctrl()
    probe = AC.turn((0, 0, 0), (0, -1), 90, sw["radius"], ease=sw["ease"])
    off = V(probe["end"]) - V(probe["start"])
    z0 = A[-1][2] - 0.2
    swt = AC.turn((sw["x"], lp["start"][1] - off.y, z0), (0, -1), 90, sw["radius"], rise=lp["start"][2] - z0,
                  ease=sw["ease"], speed=sw["speed"])
    cn = AC.connect(swt["end"], swt["heading"], lp["start"], (1, 0), tension=0.4)
    ex = AC.turn(lp["end"], (1, 0), 90, xt["radius"], rise=xt["rise"], ease=xt["ease"])
    Bp = _pts(P["coaster_east"]) + _lead(hx)
    Cp = _lead(hx, end=True) + _pts(P["coaster_home"])
    j = AC.join(A, swt, cn, lp, ex, Bp, hx, Cp)
    pts, ups = _relax(j, [lp, hx, swt, cn, ex], P["smooth"])
    cum = [0.0]
    for a_, b_ in zip(pts, pts[1:]):
        cum.append(cum[-1] + (V(b_) - V(a_)).length)

    def s_at(xy):
        i = min(range(len(pts)), key=lambda k: (pts[k][0] - xy[0]) ** 2 + (pts[k][1] - xy[1]) ** 2)
        return cum[i]
    lifts = [(round(s_at(a_), 1), round(s_at(b_), 1)) for a_, b_ in P["chain"]]
    skip = list(lp.get("skip", [])) + list(hx.get("skip", []))
    return dict(loop=lp, helix=hx, points=pts, up=ups, lifts=lifts, skip=skip)


def track_plan():
    """The track's centre line and frames (needed before the blocks: they keep under it)."""
    global TRACK
    RIDE.update(ride_route())
    st = ctrl()[:3]
    xs = [c[0] for c in st]
    TRACK = cp.Track(RIDE["points"], flat=lambda p: p.z < ST + 0.2 and min(xs) - 4 < p.x < max(xs) + 1 and abs(p.y - st[0][1]) < 3)


def no_feet_rects():
    """Streets, decks and stalls a coaster leg may not stand in (x0, x1, y0, y1)."""
    e0, e1 = P["east_row_y"]
    return [
        (BW - 0.5, EX + 0.5, BY0, BY1), (WWX, GX0, BEAT[0] - 0.4, BEAT[1] + 0.6), (WWX + 4, GX0, GAP_Y[0], GAP_Y[1]),
        (STAIR[0] - 2.5, NDECK[1] + 0.5, BY1, YWALL + 0.4), (SMUG[2] - 4, SMUG[2] + 4, SWY - 0.5, BY0 + 1),
        (ERX1, STAGE_X1 + 0.5, CAFE[3], BOLT[2]), (BALC[0], BALC[1] + 0.5, BALC[2] - 8.0, NDECK[3]),
        (LEDGE[0] - 0.2, LEDGE[1] + 0.2, LEDGE[2] - 0.6, YWALL + 2.0), (RAMP[0], NEON_X[0], YWALL, LANDING[2] + 2),
        (LANDING[0], LANDING[1] + 0.5, LANDING[2] - 1, LANDING[3] + 1), (PLATFORM[0] - 0.5, PLATFORM[1] + 0.5, PLATFORM[2] - 0.5, PLATFORM[3] + 0.6),
        (NOODLES[0] - 2.4, NOODLES[0] + 2.4, NOODLES[1] - 5.0, NOODLES[1] + 5.0), (EX, EGX1, e0, e1),
        (CAFE[0], CAFE[1], CAFE[3], CAFE[3] + P["cafe_terrace"] + 0.5),
    ]


def boxed_top(x, y):
    for x0, x1, y0, y1, top in BOXES:
        if x0 + 0.3 <= x <= x1 - 0.3 and y0 + 0.3 <= y <= y1 - 0.3:
            return top
    return None


def gfun(x, y):
    """What a coaster foot stands on: a roof in BOXES, else open ground (None on a deck or off the land)."""
    r = boxed_top(x, y)
    if r is not None:
        return r
    g = nk.terrain_height(x, y)
    if g is None or nk.ground(x, y) > g + 0.3:
        return None
    return g


def coaster():
    """Heartbreaker Express in kit steel: the track, the loop's and helix's own structure, braced bents and towers
    under the rest, the ride PATH with its ups and chain lifts, and the validator's verdict in the log."""
    T = TRACK
    pts, ups = RIDE["points"], RIDE["up"]
    rp = AC.ride_path(pts, ups, closed=True)
    nk.path("coaster", rp["points"], closed=True, bank=rp["bank"], up=rp["up"], length=rp["length"],
            lifts=[list(l_) for l_ in RIDE["lifts"]])
    el = ride_route(ground=gfun, structure=True)                  # the elements' own steel
    AC.track(pts, ups, closed=True)
    NO = no_feet_rects()
    keep = [tuple(r_) for r_ in NO] + [
        (-1e3, WWX + 0.6, -1e3, 1e3), (99.3, 1e3, -1e3, 1e3), (-1e3, 1e3, -1e3, SWY + 0.6), (-1e3, 1e3, 103.4, 1e3)]
    bp = P["bents"]
    r = AC.supports(pts, ground=gfun, up=ups, closed=True, spacing=bp["spacing"], min_height=bp["min_height"],
                    keepout=keep, skip=el["skip"], spread=bp["spread"], leg_r=bp["leg_r"], brace_step=bp["brace_step"],
                    tower_height=bp["tower_height"], gap=2.0)
    FEET.extend(r["feet"])
    for f in r["feet"]:
        if boxed_top(f[0], f[1]) is None:
            nk.collider_circle(f[0], f[1], 0.45, z0=f[2] - 1, z1=f[2] + 4)
    print("COASTER supports: bents %d towers %d posts %d portals %d skipped %d tris %d" % (
        r["bents"], r["towers"], r["posts"], r["portals"], len(r["skipped"]), r["tris"]))
    # chain runway lights up both lifts
    L = cp._mod("nklight")
    cum = [0.0]
    for a_, b_ in zip(pts, pts[1:]):
        cum.append(cum[-1] + (V(b_) - V(a_)).length)
    for s0, s1 in RIDE["lifts"]:
        run = [pts[i] for i in range(len(pts)) if s0 <= cum[i] <= s1][::2]
        if L is not None and len(run) > 2:
            L.bulbs([(p[0], p[1], p[2] - 0.35) for p in run], spacing=0.8, color="#ff3aa8", pattern="chase", size=0.3)
    helix_fence()
    steel_grids()
    heart()
    v = AC.validate(pts, ups, closed=True, lifts=RIDE["lifts"],
                    boxes=[(x0, x1, y0, y1, top) for x0, x1, y0, y1, top in BOXES] + HEART_BOXES, quiet=True)
    print("COASTER validate:", v["text"] if "text" in v else v)
    RIDE["validate"] = v


HEART_BOXES = []


def helix_fence():
    """The helix runs 1.6 m over the yard: a guard ring keeps people out of its circle (gaps where the track
    itself comes low through the ring)."""
    cx, cy, _ = P["helix"]["center"]
    R_ = P["helix"]["radius"] + 2.2
    ring = [(cx + R_ * math.cos(k / 36 * TAU), cy + R_ * math.sin(k / 36 * TAU)) for k in range(37)]
    low = [p for p in TRACK.GEO if p.z < YARD + 4.5]
    run = []
    for q in ring:
        ok = gfun(q[0], q[1]) is not None and abs(nk.ground(q[0], q[1], YARD + 0.4) - YARD) < 0.3 and \
            all((p.x - q[0]) ** 2 + (p.y - q[1]) ** 2 > 4.0 for p in low)
        if ok:
            run.append(q)
        else:
            if len(run) > 1:
                cp.guard(run, z=YARD, glow=CYAN)
            run = []
    if len(run) > 1:
        cp.guard(run, z=YARD, glow=CYAN)


def heart():
    """The Broken Heart on a lattice gantry over the south chain lift: the land's landmark, seen from The Promise."""
    sky = nk.sky()
    hx, hy, hz, hs = P["heart"]
    mx0, mx1, my, mtop = P["heart_masts"]
    for x in (mx0, mx1):
        cp.lattice((x, my, YARD), (x, my, mtop), 0.7, STEEL, 0.1, neon=VIOLET, group=sky)
        nk.cyl(1.0, 0.5, (x, my, YARD), "iron", seg=8, smooth=False)
        nk.collider_circle(x, my, 0.95, z0=YARD - 1, z1=YARD + 5)
        HEART_BOXES.append((x - 0.5, x + 0.5, my - 0.5, my + 0.5, YARD, mtop))
    cp.lattice((mx0, my, mtop), (mx1, my, mtop), 0.6, STEEL, 0.08, neon=PINK, group=sky)
    HEART_BOXES.append((mx0, mx1, my - 0.5, my + 0.5, mtop - 0.5, mtop + 0.8))
    F = frame((hx, hy, 0), SOUTH)
    cp.broken_heart(F, 0, 0, hz, hs, r=0.3, gap=0.45, group=sky, n=64, sides=6)
    cp.broken_heart(F, 0, -0.25, hz, hs * 0.9, r=0.12, gap=0.45, mats=(VIOLET, PINK), group=sky, n=48)
    for x in (hx - 3.2, hx + 3.2):
        nk.tube([(x, hy, mtop), (x, hy, hz + 2.0)], 0.05, "chrome", sides=4, group=sky)
    nk.light((hx, hy - 2, hz - 2.5), "#ff2e9e", 2.0, 30)
    nk.emitter("sparkle", (hx, hy, hz - 0.5), radius=6)
    spill((hx, hy + 0.4, hz), SOUTH, hs, hs * 0.95, PINK, floor=YARD)    # its wash hangs in the haze; a pool on the yard
    nk.sky(False)


def _seg_clear(a, b, gap):
    """True if the segment a-b stays `gap` metres from the track."""
    a, b = V(a), V(b)
    n = max(2, int((b - a).length / 1.0))
    G = TRACK.GEO
    for k in range(n + 1):
        q = a.lerp(b, k / n)
        for p in G[::2]:
            if abs(p.x - q.x) < gap and abs(p.y - q.y) < gap and (p - q).length < gap:
                return False
    return True


def steel_grids():
    """The sheet's steel forest: free-standing braced grids of 8 m bays under the north turn and around the
    south chain, every member kept 2.8 m off the track (columns stop short under it), dark steel with a cyan
    tube up every fourth column and a cyan glow at its foot."""
    L = cp._mod("nklight")
    n_col = 0
    for gi, (x0, x1, y0, y1, nx, ny, h) in enumerate(P["grids"]):
        tops = {}
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                g = gfun(x, y)
                if g is None or any(x_ <= x <= x1_ and y_ <= y <= y1_ for x_, x1_, y_, y1_ in no_feet_rects()):
                    continue
                if boxed_top(x, y) is not None:
                    continue
                top = g + h
                for p in TRACK.GEO[::2]:            # stop under the track
                    if abs(p.x - x) < 2.8 and abs(p.y - y) < 2.8:
                        top = min(top, p.z - 2.8)
                if top - g < 6.0 or not _seg_clear((x, y, g + 0.5), (x, y, top), 2.4):
                    continue
                tops[(i, j)] = (V((x, y, g)), top)
        for (i, j), (f, top) in tops.items():
            line(f, V((f.x, f.y, top)), 0.25, AC.MIDNIGHT, 6)
            nk.cyl(0.5, 0.35, f, "iron", seg=8, smooth=False)
            nk.collider_circle(f.x, f.y, 0.45, z0=f.z - 1, z1=f.z + 4)
            if (i + j) % 4 == 0:
                line(f + V((0.3, 0, 0.5)), V((f.x + 0.3, f.y, top - 0.5)), 0.04, CYAN, 3)
                if L is not None:
                    L.glow((f.x, f.y, f.z + 0.4), color="#3fe2ff", size=1.4, intensity=1.0)
            n_col += 1
        for (i, j), (f, top) in tops.items():         # ledgers every 4 m and X braces to the east and north neighbours
            for di, dj in ((1, 0), (0, 1)):
                o = tops.get((i + di, j + dj))
                if o is None:
                    continue
                g2, top2 = o
                zt = min(top, top2)
                z = f.z + 4.0
                while z <= zt - 0.5:
                    a_, b_ = V((f.x, f.y, z)), V((g2.x, g2.y, z))
                    if _seg_clear(a_, b_, 2.4):
                        line(a_, b_, 0.12, AC.MIDNIGHT, 4)
                        if z + 4.0 <= zt:
                            c_, d_ = V((f.x, f.y, z + 4.0)), V((g2.x, g2.y, z + 4.0))
                            if _seg_clear(a_, d_, 2.4) and _seg_clear(b_, c_, 2.4):
                                line(a_, d_, 0.07, AC.MIDNIGHT, 3)
                                line(b_, c_, 0.07, AC.MIDNIGHT, 3)
                    z += 4.0
    print("COASTER steel grid columns", n_col)


def car_take(cap):
    """The train is the legacy model: coaster.js clones DYN coaster_car along the PATH."""
    p0 = TRACK.PATH[0]
    cap.take((94.0, 44.0, 0.6), (p0.x - 94.0, p0.y - 44.0, p0.z - 0.8), geometry=False, kinds=("DYN",), colliders=False)


def station():
    """Heartbreaker Express: the platform on the viaduct at +postern, under a glass vault; shops below."""
    p0, p1, p2, p3 = PLATFORM
    X0, X1 = P["canopy_x"]
    st = ctrl()[:3]
    ty = st[0][1]
    gx = [st[0][0] + 0.5, (st[0][0] + st[1][0]) / 2 + 1.5, (st[1][0] + st[2][0]) / 2 + 1.5]
    a = X0 - 1.0
    for g in gx:                                                         # boarding fence with three gates
        cp.guard([(a, p2 + 0.15, TOP), (g - 1.0, p2 + 0.15, TOP)], h=1.0, glow=PINK, spacing=1.4)
        a = g + 1.0
    cp.guard([(a, p2 + 0.15, TOP), (X1, p2 + 0.15, TOP)], h=1.0, glow=PINK, spacing=1.4)
    nk.mark("RIDE", "coaster", (gx[1], p2 + 1.9, TOP), SOUTH, name="Heartbreaker Express")
    yA, yB = ty - 2.2, p3 - 0.4
    ribs_x = kerb_points(X0, X1, 4.4)
    for k, x in enumerate(ribs_x):
        for y in (yA, yB):
            nk.cyl(0.16, 5.2, (x, y, TOP if y > p2 else nk.ground(x, y, YARD + 1)), "chrome", seg=10)
            if y < p2:
                nk.cyl(0.16, TOP + 5.2 - YARD, (x, y, YARD), STEEL, seg=8)
        rib = [(x, yA + (yB - yA) * j / 14, TOP + 5.2 + 1.8 * math.sin(PI * j / 14)) for j in range(15)]
        nk.tube(rib, 0.13, PINK if k in (0, len(ribs_x) - 1) else STEEL, sides=6)
        nk.collider_circle(x, yB, 0.3, z0=TOP - 1, z1=TOP + 3)
    for j in range(14):
        ya, yb = yA + (yB - yA) * j / 14, yA + (yB - yA) * (j + 1) / 14
        za, zb = TOP + 5.35 + 1.8 * math.sin(PI * j / 14), TOP + 5.35 + 1.8 * math.sin(PI * (j + 1) / 14)
        nk.quad((X0, ya, za), (X1, ya, za), (X1, yb, zb), (X0, yb, zb), cp.GLASS if j % 3 else GLOSS)
    for y in (yA + 1.0, (yA + yB) / 2, yB - 1.0):
        z = TOP + 5.1 + 1.8 * math.sin(PI * (y - yA) / (yB - yA))
        line((X0, y, z), (X1, y, z), 0.06, CYAN if y != (yA + yB) / 2 else VIOLET)
    for y in (yA, yB):
        cp.bead([(X0, y, TOP + 5.45), (X1, y, TOP + 5.45)], P["bulb_spacing"])
    ridge = [(X0, (yA + yB) / 2, TOP + 7.2), (X1, (yA + yB) / 2, TOP + 7.2)]
    cp.bead(ridge, P["bulb_spacing"])
    F = frame(((X0 + X1) / 2, yB + 0.3, TOP), SOUTH)                     # the crown board, the name in neon
    cp.crown_board(F, SOUTH, 9.0, 1.9, 7.4, 0, 1.0, GLOSS, PINK)
    nk.sign("Heartbreaker Express", tuple(F(0, -0.25, 8.5)), SOUTH, 8.0, 1.3, style="neon_pink")
    cp.neon_heart(F, 0, -0.3, 10.6, 1.3, mat=PINK, r=0.06)
    for k, x in enumerate(kerb_points(X0 + 2.5, X1 - 2.5, 6.2)):        # departure boards
        cp.screen(frame((x, p3 - 0.35, TOP), SOUTH), SOUTH, 0, 0, 1.3, 3.0, 1.6, "board" if k % 2 == 0 else "wave", 70 + k)
    for x in (gx[0] - 2.0, gx[1] + 4.0):
        nk.put("rope_post", x, p2 + 2.5, 0, ref=TOP, solid=False)
    nk.put("bench", X1 - 1.0, p3 - 1.1, SOUTH, ref=TOP)
    nk.light(((X0 + X1) / 2, (p2 + p3) / 2, TOP + 4.2), "#ff4fb4", 1.4, 18)
    nk.emitter("sparkle", ((X0 + X1) / 2, p2 + 1.3, TOP + 5), radius=4)
    # the arcade under the viaduct: real shopfronts facing the yard, awnings, screens above
    ax0, ax1 = P["arcade_x"]
    rr = random.Random(P["seed"] + 60)
    cx = (ax0 + ax1) / 2
    dz = TOP - YARD - 0.5
    nk.box((ax1 - ax0, p3 - p2 - 0.6, dz), (cx, (p2 + p3) / 2, YARD), cp.BRICK)
    nk.collider_box(cx, (p2 + p3) / 2, ax1 - ax0, p3 - p2 - 0.6, z0=YARD - 1, z1=TOP - 0.5)
    Fa = frame((cx, p2 + 0.3, YARD), SOUTH)
    n = max(2, int((ax1 - ax0) / 4.2))
    for k, (u0, u1) in enumerate(split(-(ax1 - ax0) / 2, (ax1 - ax0) / 2, n)):
        cp.shopfront(Fa, SOUTH, u0 + 0.15, u1 - 0.15, -0.02, 0.0, rr, (PINK, CYAN, VIOLET)[k % 3],
                     ("velvet_red", "roof_purple", "velvet_pink")[k % 3])
        cp.screen(Fa, SOUTH, (u0 + u1) / 2, -0.03, 3.8, u1 - u0 - 1.2, 1.4, ("eq", "heart", "scan", "wave")[k % 4], 80 + k)


# ==================================================================================================== 5. GATES
def hub_gate_apron():
    """The circuit gate is built by the hub (asset_gate, circuit style on this side): keep a clear flat apron
    4 m deep at +street and frame the photo looking back at it."""
    X, Y = HUB[2], HUB_Y
    nk.mark("PHOTO", "circuit_arch", (X + P["arch_inset"] + 5.1, Y, B), WEST, name="Velvet Circuit Gate")
    nk.light((X + 5.0, Y, B + 5.0), "#ff4fb4", 1.2, 14)


def smugglers_gate():
    """The Smuggler's Stair gate to the Lagoon (this land owns the border): asset_gate, two-faced, lod 1,
    the plain name on the circuit face's sign rectangle."""
    import asset_gate
    g = asset_gate.portal_gate("smuggler_stair", "circuit", lod=1)
    asset_gate.register(g)
    sg = (g.get("sign") or {}).get("a")
    if sg:
        nk.sign("Smuggler's Stair", tuple(sg["pos"]), sg["yaw"], sg["w"] * 0.92, sg["h"] * 0.8, style="gold")
    for x in (SMUG[2] - SMUG[4] / 2 - 4.0, SMUG[2] + SMUG[4] / 2 + 4.0):
        tree("blossom", x, SMUG[3] + 2.4, height=5.0, seed=int(x))


# ==================================================================================================== 6. SET PIECES
CAP = None
KEEP = ("SIGN", "BILLBOARD", "LIGHT", "EMITTER", "DYN", "STALL", "SHOP", "GAME", "SHOW", "STAGE", "PHOTO", "MASCOT", "STAMP")
NAMES = {   # the only sign wording that survives from the legacy pieces (plain names, bible/v3/STYLE.md)
    "Love Byte Cafe": "Love Byte Cafe", "Afterparty Noodles": "Afterparty Noodles", "Amp Sugar": "Amp Sugar",
    "Heart Claw": "Heart Claw", "DOWNBEAT": "Downbeat", "Soundcheck for One City": "Soundcheck for One City",
    "Riot Wear": "Rask Wear", "Cartridge Heart": "Cartridge Heart", "SIGNAL LOST": "Signal Lost",
    "Love Byte": "Love Byte", "Heartbreaker": "Heartbreaker", "Soundcheck": "Soundcheck", "Arcade": "Arcade",
    "PIXEL PARLOUR": "Pixel Parlour",
}


def take(region, old, new, yaw=0.0, dz=0.0, kinds=KEEP, **kw):
    """Transplant a legacy piece: `old` (a point of it) lands on `new` after turning by yaw (counter-clockwise).
    Its signs keep plain names only (the filter touches only what this piece brought)."""
    if len(region) == 3:
        cx, cy = region[0], region[1]
    else:
        cx, cy = (region[0] + region[1]) / 2, (region[2] + region[3]) / 2
    c, s = math.cos(yaw), math.sin(yaw)
    rx, ry = c * (old[0] - cx) - s * (old[1] - cy), s * (old[0] - cx) + c * (old[1] - cy)
    n0 = len(nk._manifest)
    tris = CAP.take(region, (new[0] - cx - rx, new[1] - cy - ry, dz), yaw=yaw, kinds=kinds, colliders=False, **kw)
    keep = []
    for m in nk._manifest[n0:]:
        if m["kind"] == "SIGN":
            m["props"]["sub"] = ""
            if m["id"] not in NAMES.values():
                if m["id"] not in NAMES:
                    continue
                m["id"] = NAMES[m["id"]]
        keep.append(m)
    nk._manifest[n0:] = keep
    return tris


def lift_flush(mat, y, x0, x1, z0, z1, dy=0.02):
    """Faces of `mat` that lie in the plane y between x0..x1, z0..z1 and look towards +y are moved dy out. A transplanted
    legacy piece lays its steel posts flush with its brick (0 mm: z-fighting from 5 to 15 m, flicker pictures); the
    transplant is not ours to edit, the faces it made are."""
    n = 0
    for (grp, m, ch), b in nk._buckets.items():
        if m != mat:
            continue
        moved = set()
        for f in b["f"]:
            vs = [b["v"][i] for i in f]
            if len(vs) < 3 or not all(abs(v.y - y) < 1e-3 and x0 <= v.x <= x1 and z0 <= v.z <= z1 for v in vs):
                continue
            nrm = (vs[1] - vs[0]).cross(vs[2] - vs[0])
            if nrm.y > 0:
                moved.update(f)
        for i in moved:
            b["v"][i].y += dy
        n += len(moved)
    return n


def legacy_pieces():
    # Love Byte Cafe: the neon cat, the script sign and the counter, facing Puddle Square (west)
    take((79.6, 92.4, -30.2, -17.0), (86.0, -24.35), tuple(front_of("cafe", 1.6))[:2], 0.0, B)
    # Rask Wear's fascia on the tailor's shop (facing south onto Beat Street)
    take((67.9, 77.85, 30.9, 38.3), (72.6, 34.6), HOUSES["rask"][1:3], -PI / 2, B)
    # Afterparty Noodles: the noodle bar in the bus yard, facing west across it
    take((68.5, 76.4, 58.0, 68.85), (72.45, 63.5), NOODLES, PI, B)
    nk.collider_box(NOODLES[0] + 1.0, NOODLES[1], 4.4, 9.6, z0=B - 1, z1=B + 4)
    # Amp Sugar: at the head of the grand stair, facing down it
    ax, ay = P["amp_sugar"]
    take((102.3, 109.7, 12.8, 18.2), (106.0, 16.1), (ax, ay), 0.0, YARD)
    print("AMP back posts lifted", lift_flush("circuit_steel", ay + 1.65, ax - 4.0, ax + 4.0, YARD, YARD + 4.0))
    nk.collider_box(ax, ay + 0.6, 7.4, 3.0, z0=YARD - 1, z1=YARD + 4)
    # Heart Claw: four machines under the west gallery, facing the canyon
    cy = (BEAT[1] + P["bridge_y"][1]) / 2 + 3.0
    take((101.0, 112.0, -14.6, -11.6), (106.5, -13.8), (GX0 + 1.6, cy), -PI / 2, B)
    nk.collider_box(GX0 + 1.6, cy, 1.6, 10.6, z0=B - 1, z1=B + 3)
    # Downbeat: the rhythm pads on the square's north edge, under Cartridge Heart's flank, facing south
    dx, dy = (SQUARE[0] + SQUARE[1]) / 2, SQUARE[3] - 0.9
    take((120.6, 127.0, -19.6, -14.4), (123.8, -19.0), (dx, dy), PI, B)
    nk.collider_box(dx, dy, 6.2, 0.9, z0=B - 1, z1=B + 4)
    # Soundcheck for One City: the stage inside the shell
    take((117.4, 128.6, -7.6, 11.6), (127.4, 2.0), (STAGE_X1 - 0.9, STAGE_Y), 0.0, B + 1.2, zmin=0.03, geometry=False)
    # screens: Indigo on the Stack's west skin, Violette on the Ledge, the zone board on the depot
    take((71.5, 72.6, -8.8, -4.0), (72.0, -6.4), (STACK[0] + 4.35, (STACK[2] + STACK[3]) / 2 + 1.1), PI, D8)
    take((89.2, 90.1, 59.0, 64.0), (89.6, 61.5), (LEDGE[1] - 0.4, 30.0), 0.0, D12)
    take((70.0, 70.9, -17.1, -8.9), (70.4, -13.0), ((DEPOT[0] + DEPOT[1]) / 2, DEPOT[3] + 0.05), -PI / 2, B + 1.0)
    # the totem of names on Beat Street's north kerb
    take((71.4, 72.6, 16.3, 19.3), (72.0, 17.8), (GX0 - 1.2, BEAT[1] - 0.4), 0.0, B)
    nk.collider_circle(GX0 - 1.2, BEAT[1] - 0.4, 0.4, z0=B - 1, z1=B + 4)
    # skyline: the two halo towers in the coaster yard and the heart beacon over the bus yard
    sky = nk.sky()
    (h1x, h1y), (h2x, h2y) = P["halo"]
    take((141.0, -21.0, 4.5), (141.0, -21.0), (h1x, h1y), 0.0, YARD, group_as=sky)
    take((158.0, 6.0, 3.5), (158.0, 6.0), (h2x, h2y), 0.0, YARD, group_as=sky)
    take((132.5, 15.0, 1.5), (132.5, 15.0), (DEPOT[0] + 4.0, P["bus"][1] + 1.2), 0.0, B, group_as=sky)
    nk.sky(False)
    for m in nk._manifest:
        if m["kind"] == "DYN" and m["id"].startswith("spin_h"):
            m["props"]["vis"] = "sky"
    nk.collider_circle(h1x, h1y, 2.2, z0=YARD - 1, z1=YARD + 6)
    nk.collider_circle(h2x, h2y, 2.2, z0=YARD - 1, z1=YARD + 6)
    nk.collider_circle(DEPOT[0] + 4.0, P["bus"][1] + 1.2, 0.8, z0=B - 1, z1=B + 6)


STAGE_RES = {}
FEET = []


def lighting():
    """Marks for the lighting runtime (blender/scripts/nklight.py, docs/light/AUTHORING.md): short cyan and
    magenta cones from the shell's fixtures plus down-cones onto the deck, short tinted searchlights, violet haze
    lying through the coaster yard with cyan shafts at the steel's feet."""
    L = cp._mod("nklight")
    if L is None:
        return
    fx = [(tuple(f["pos"]), tuple(f["target"])) for f in STAGE_RES.get("fixtures", [])]
    deck = B + 1.2
    if fx:
        L.stage_beams(fx, colors=("#38d8ff", "#ff3aa8"))
        perf = STAGE_RES.get("performer", (STAGE_X0 + 3.0, STAGE_Y, deck))
        down = [(p_, (p_[0] + 0.6 * ((k % 3) - 1), p_[1], deck)) for k, (p_, _) in enumerate(fx[:8])]
        L.stage_beams(down, colors=("#ff3aa8", "#38d8ff"), r1=1.2)
        L.pool(perf, r=4.0, color="#ff6ac0", intensity=0.6)
    sky = [tuple(s_["pos"]) for s_ in STAGE_RES.get("sky", [])]
    if sky:
        L.searchlights(sky, length=15.0, colors=("#38d8ff", "#ff3aa8"))
    # haze through the yard (along the steel), the Gap
    L.fog_along([(NEON_X[1] + 1.0, YWALL + 4.0, YARD), (88.0, 50.0, YARD), (90.0, 72.0, YARD), (72.0, 92.0, YARD), (60.0, 96.0, YARD)],
                width=14.0, height=7.0, color="#8a4ad0", density=0.09, falloff=1.8)
    L.fog(((WWX + GX0) / 2, (GAP_Y[0] + GAP_Y[1]) / 2, B), size=(GX0 - WWX, 4.0, GAP_Y[1] - GAP_Y[0]), color="#c04bff", density=0.05)
    yard_feet = [f for f in FEET if abs(f[2] - YARD) < 0.3 and f[1] > YWALL + 1.0]
    for f in yard_feet[::2][:14]:
        L.haze_shaft((f[0], f[1], f[2] + 0.3), color="#3fe2ff", height=14.0)


def stage():
    """The Soundcheck shell round the legacy stage, opening west onto the square."""
    xc = (STAGE_X0 + STAGE_X1) / 2
    r = cp.stage_shell(xc, STAGE_Y, B, WEST, w=P["stage_w"], d=STAGE_X1 - STAGE_X0, h=P["stage_h"])
    perf = r.get("performer") if isinstance(r, dict) else None
    if perf is not None:                                # the STAGE mark on the shell's performer spot
        for m in nk._manifest:
            if m["kind"] == "STAGE" and m["id"] == "soundcheck":
                m["pos"] = list(nk._t3(tuple(perf)))
    STAGE_RES.update(r if isinstance(r, dict) else {})
    BOXES.append((STAGE_X0 + 0.5, STAGE_X1 - 0.5, STAGE[2], STAGE[3], B + P["stage_h"] + 0.4))
    nk.light((STAGE_X0 + 2.0, STAGE_Y, B + 6.0), "#22e0ff", 1.4, 16)
    # the name arch over the stage mouth: its wash inside the shell and a streak on the wet square
    spill((STAGE_X0 + 1.0, STAGE_Y, B + P["stage_h"] * 0.62), WEST, P["stage_w"] * 0.6, P["stage_h"] * 0.5, PINK, floor=B)


def bolt_building():
    """Cartridge Heart in the Bolt: a giant neon lightning bolt up the front, a water tower on the roof."""
    rect, x, y, yaw, rb = HOUSES["bolt"]
    floor, d, h = B, rect[1] - rect[0], rb["H"]
    F = frame((x, y, floor), yaw)
    fy = -d / 2 - 0.25
    cp.bolt_tube(F, 2.9, fy, 8.6, 3.2, mat=GOLDN, r=0.12)
    cp.bolt_tube(F, 2.9, fy - 0.05, 8.6, 2.9, mat=PINK, r=0.05)
    spill(F(2.9, fy - 0.1, 8.6), yaw, 0.8 * 3.2, 2.0 * 3.2, GOLDN, floor=floor)
    cp.board("Cartridge Heart", tuple(F(-1.5, fy - 0.1, 4.6)), yaw, 4.6, 0.95, style="neon_cyan", accent="neon_cyan")
    for sx in (-1, 1):                                    # giant cartridges either side of the door
        q = F(sx * 3.0, fy - 0.6, 0)
        nk.box((0.9, 0.35, 1.25), q, "velvet_purple", yaw=yaw, bevel=0.08)
        cp.screen(F, yaw, sx * 3.0, fy - 0.8, 0.42, 0.55, 0.42, "heart" if sx < 0 else "eq", 90 + sx)
        nk.collider_circle(q.x, q.y, 0.5, z0=floor - 1, z1=floor + 2.4)
    nk.mark("SHOP", "cartridge_heart", tuple(F(0, fy - 1.6, 0)), yaw, name="Cartridge Heart")
    cp.water_tower(x + 1.5, y - 2.0, rb["roof"], r=1.4)
    nk.light(tuple(F(0, fy - 2.0, 4.0)), "#38d8ff", 0.9, 11)


def big_signs():
    """Giant glowing shapes (no letters) on the canyon walls: guitars, hearts, bolts (sheet)."""
    rect, x, y, yaw, rr = HOUSES["rask"]
    gz = min(9.0, rr["H"] - 4.8)
    cp.neon_guitar(frame((x, rect[2] - 0.25, B), SOUTH), 0, 0, gz, 4.2, body=PINK, neck=VIOLET, r=0.09)
    spill((x, rect[2] - 0.3, B + gz + 0.65 * 4.2), SOUTH, 4.2, 2.3 * 4.2, PINK, floor=B)
    s0, s1, s2, s3 = STACK
    cp.neon_heart(frame(((s0 + s1) / 2, s2 - 0.05, 0), SOUTH), 0, 0, D8 + 1.6, 3.0, mat=PINK, r=0.1)
    cp.neon_heart(frame(((s0 + s1) / 2, s2 - 0.1, 0), SOUTH), 0, 0, D8 + 1.6, 2.5, mat=VIOLET, r=0.05)
    spill(((s0 + s1) / 2, s2 - 0.15, D8 + 1.6), SOUTH, 3.0, 2.8, PINK, floor=B)
    rect, x, y, yaw, rc = HOUSES["cafe"]
    cp.neon_heart(frame((x + 2.6, rect[3] + 0.3, 0), NORTH), 0, 0, B + rc["H"] - 2.6, 1.8, mat=PINK, r=0.07)
    spill((x + 2.6, rect[3] + 0.35, B + rc["H"] - 2.6), NORTH, 1.8, 1.7, PINK, floor=B)
    # one big shape on the canyon face of each block, alternating guitar / heart / bolt
    for k, (x0, x1, y0, y1, z, r) in enumerate(BLOCKS):
        F = r["F"]
        H = r["H"]
        if H < 7.0:
            continue
        kind = k % 3
        w = (x1 - x0, y1 - y0)
        zc = z + H * 0.62
        face = r["F"]
        # the front plane is local -Y at -d/2: find d from the footprint and the facing
        d = None
        for dd in (w[0], w[1]):
            pt = face(0, -dd / 2 - 0.12, 0)
            if x0 - 0.3 <= pt.x <= x1 + 0.3 and y0 - 0.3 <= pt.y <= y1 + 0.3:
                d = dd
        if d is None:
            continue
        o = face(0, 0, 0)
        yaw = math.atan2(face(0, -1, 0).x - o.x, -(face(0, -1, 0).y - o.y))
        Ff = frame((o.x, o.y, 0), yaw)
        yy = -d / 2 - 0.2
        if kind == 0:
            gs = min(4.5, H * 0.45)
            cp.neon_guitar(Ff, 0, yy, zc - H * 0.25, gs, body=PINK, neck=CYAN, r=0.08)
            spill(Ff(0, yy - 0.05, zc - H * 0.25 + 0.65 * gs), yaw, gs, 2.3 * gs, PINK, floor=z)
        elif kind == 1:
            hs = min(3.6, H * 0.35)
            cp.neon_heart(Ff, 0, yy, zc, hs, mat=PINK, r=0.09)
            cp.neon_heart(Ff, 0, yy - 0.05, zc, min(3.0, H * 0.3), mat=VIOLET, r=0.04)
            spill(Ff(0, yy - 0.05, zc), yaw, hs, hs * 0.95, PINK, floor=z)
        else:
            bs = min(2.6, H * 0.25)
            cp.bolt_tube(Ff, 0, yy, zc, bs, mat=GOLDN, r=0.09)
            spill(Ff(0, yy - 0.05, zc), yaw, 0.8 * bs, 2.0 * bs, GOLDN, floor=z)


def yard_steel():
    """The coaster yard (sheet): catwalks at +3 m between the trestles, light lines in the asphalt, steam."""
    for y in kerb_points(YWALL + 7.4, YWALL + 31.4, 8.0):
        nk.box((NEON_X[1] - NEON_X[0] + 24.0, 0.14, 0.02), ((NEON_X[1] + 85.0) / 2, y, YARD + 0.035), VIOLET)
    nk.emitter("steam", (NEON_X[1] + 2.0, YWALL + 7.0, YARD + 0.2), radius=2)
    nk.emitter("steam", (82.0, 66.0, YARD + 0.2), radius=2)
    for k, (x, y) in enumerate(((NEON_X[1] + 6.0, 60.6), (80.0, 58.4))):
        nk.light((x, y, YARD + 1.0), "#22e0ff", 1.2, 14)


def ramp_dressing():
    """The Postern Ramp's park-wall side: a dark steel frame with posters, gold lamps and crimson banners."""
    x = RAMP[0] + P["ramp_skin"][0] + 0.12
    ys = kerb_points(RAMP[2] + 1.0, LANDING[2] - 1.0, 5.5)
    for k, y in enumerate(ys):
        g = nk.terrain_height(x + 0.6, y) or YARD
        F = frame((x, y, g), EAST)
        cp.column(x, y, g, g + 4.6, 0.12, collide=False, base=False)
        if k < len(ys) - 1:
            y2 = ys[k + 1]
            g2 = nk.terrain_height(x + 0.6, y2) or YARD
            line((x, y, g + 4.4), (x, y2, g2 + 4.4), 0.06, STEEL, 4)
            cp.bead([(x + 0.1, y, g + 4.55), (x + 0.1, y2, g2 + 4.55)], P["bulb_spacing"])
            ym = (y + y2) / 2
            gm = (g + g2) / 2
            Fm = frame((x, ym, gm), EAST)
            cp.screen(Fm, EAST, 0, -0.1, 1.3, 3.2, 2.0, ("heart", "eq", "scan", "wave")[k % 4], 100 + k)
        if k % 2 == 0:
            cp.banner(x + 0.2, y, g + 4.2, EAST, 2.2, 0.8)
        if k % 2:
            nk.put("lamp", x + 0.5, y + 1.0)
    nk.light((RAMP[0] + 3.0, (RAMP[2] + LANDING[2]) / 2, (YARD + TOP) / 2 + 3.5), "#c04bff", 0.9, 14)


def wings_wall():
    """The Neon Wings: a black steel wall at the north end of the postern landing, wings and a heart in neon;
    stand in front of it and the coaster swoops past behind you."""
    wx = (LANDING[0] + LANDING[1]) / 2 - 0.0
    wy = LANDING[3] - 0.7
    F = frame((wx, wy, TOP), SOUTH)
    nk.box((8.6, 0.4, 5.6), F(0, 0, 0), GLOSS, bevel=0.06)
    for sx in (-1, 1):
        cp.column(*F(sx * 4.5, 0.2)[:2], TOP, TOP + 6.4, 0.18, glow=VIOLET)
        cp.banner(*F(sx * 4.5, -0.3)[:2], TOP + 6.0, SOUTH, 2.4, 0.8)
    cp.rect_outline(F, -4.2, 4.2, 0.3, 5.3, -0.22, VIOLET, 0.04)
    cp.neon_wings(F, 0, -0.25, 3.0, 3.9)
    cp.bead([F(-4.3, -0.2, 5.75), F(4.3, -0.2, 5.75)], 0.8)
    nk.collider_box(wx, wy, 9.0, 0.5, z0=TOP - 1, z1=TOP + 6)
    nk.disc_on(wx, wy - 3.9, 0.9, PINK, lift=0.05, inner=0.78, seg=28, rings=1)
    nk.light((wx, wy - 2.3, TOP + 3.5), "#ff4fb4", 1.0, 10)
    return wx, wy


def east_cliff():
    """The east edge (asset_rock, circuit basalt): one continuous cliff behind the park wall that reaches into
    the land round the coaster's tunnel (the Ledge stands against it), two portals cut where the track enters
    and leaves, the tunnel's rock lining with a magenta crown strip, three cascades from notches in the crest,
    pines and blossom on the ledges, mist at the feet."""
    rk = cp._mod("asset_rock")
    cx = P["cliff_x"]
    y0, y1, bx = P["cliff_bulge"]
    h0, h1 = P["cliff_h"]

    def foot(x, y):
        g = nk.terrain_height(x, y)
        return B if g is None else g

    def hgt(x, y):
        return h0 + (h1 - h0) * (0.5 + 0.5 * math.sin(y / 11.0) * math.cos(y / 23.0))
    south = [(cx, SWY - 3.0), (cx, y0 - 4.0)]
    # (its north face is a broad wall square to the track: room for the cave mouth of PARAMS portal_n)
    bulge = [(cx - 1.5, y0 - 1.0), (bx + 2.0, y0 + 1.6), (bx, y0 + 4.0), (bx, y1 - 3.2), (MOUTH_X0 + 0.3, y1 - 0.6), (cx + 0.8, y1)]
    north = [(cx, y1 + 3.5), (cx, 107.0)]
    path = south + bulge + north
    # portals: where the track crosses the bulge's south and north faces
    track = [p for p in TRACK.GEO]
    cum = [0.0]
    for a_, b_ in zip(path, path[1:]):
        cum.append(cum[-1] + math.dist(a_, b_))

    def cross(seg):
        (ax, ay), (bx_, by_) = path[seg], path[seg + 1]
        best = None
        for p in track:
            d = abs((bx_ - ax) * (ay - p.y) - (ax - p.x) * (by_ - ay)) / max(1e-6, math.dist((ax, ay), (bx_, by_)))
            t = ((p.x - ax) * (bx_ - ax) + (p.y - ay) * (by_ - ay)) / max(1e-6, math.dist((ax, ay), (bx_, by_)) ** 2)
            if 0 <= t <= 1 and (best is None or d < best[0]):
                best = (d, t, p)
        d, t, p = best
        return cum[seg] + t * (cum[seg + 1] - cum[seg]), p
    tw, th = P["tunnel"]["width"], P["tunnel"]["height"]
    ops = []
    pn = P["portal_n"]
    for seg, (pw, ph) in ((len(south), (tw, th)), (len(south) + len(bulge) - 2, (pn["width"], pn["height"]))):
        s_, p = cross(seg)
        zf = p.z - 1.6
        ops.append({"kind": "portal", "s": round(s_, 2), "z": round(zf - foot(p.x, p.y), 2), "width": pw, "height": ph,
                    "depth": 2.0})
    if rk is None:
        return
    r = rk.cliff(path, hgt, z0=foot, side="left", palette="circuit", lod=2, seed=7, strata_thickness=3.2,
                 ledges=0.35, ledge_depth=1.6, buttress=12.0, openings=ops, occlude=True)
    print("CLIFF tris", r["tris"], "portals", [(o["s"], o["z"]) for o in ops])
    # the tunnel's lining between the portals (inside the cliff: no outer mound)
    L = cp._mod("nklight")
    yf = y1 - pn["flare"]
    mouth = [p for p in track if bx - 1.0 < p.x < cx and yf - 0.6 < p.y < y1 + 0.2]
    mouth.sort(key=lambda p: p.y)
    if len(mouth) > 2:                                       # the flared, glowing cave mouth (sheet): 4.2 m -> portal_n
        glow_in = rk.glow_mat("#ff3fb4", 2.2) if hasattr(rk, "glow_mat") else cp.CAVE
        tr_ = cp.cave_flare([(p.x, p.y, p.z - 1.6) for p in mouth], tw + 0.5, th + 0.4, pn["width"] + 0.8, pn["height"] + 0.5,
                            (glow_in, cp.CAVE, "rock"), seed=P["seed"])
        print("CAVE mouth tris", tr_)
    inner = [p for p in track if bx - 1.0 < p.x < cx and y0 - 1.0 < p.y < yf + 0.6]
    if len(inner) > 3:
        tr = rk.tunnel([(p.x, p.y, p.z - 1.6) for p in inner[::2]], width=tw, height=th, shell=0, palette="circuit",
                       glow="#ff3fb4", lod=1, seed=5)
        print("TUNNEL tris", tr["tris"])
    tc = (TUNNEL_X[0] + TUNNEL_X[1]) / 2
    pf = P["portal_fog"]
    for (yy, zz) in ((y0, ops[0]["z"]), (y1, ops[1]["z"])):
        inw = 2.0 if yy == y0 else -2.0
        nk.light((tc, yy + inw, 14.0), "#ff2e9e", P["portal_light"], 14)
        if L is not None:                                    # magenta haze standing in each mouth
            L.fog((tc, yy - inw * 0.5, 10.2 if yy == y1 else 12.0), size=pf["size"], color=pf["color"], density=pf["density"], falloff=0.6)
    # waterfalls from the crest, white-cyan, landing on the wall cap; pines and blossom on the ledges
    crest = r.get("crest") or []
    fcol, fint, frad = P["fall_light"]
    for k, (fy, fw) in enumerate(P["falls"]):                # broad cascades in three leaps, each onto a rock lip
        cy_ = fy + fw / 2
        near = [c for c in crest if abs(c[1] - cy_) < fw / 2 + 1.0]
        top = min(c[2] for c in near) - 1.2 if near else foot(cx, cy_) + hgt(cx, cy_) - 1.2
        land = park.base(99.0, cy_) + P["wall_cap"]
        drop = top - land
        leaps = [round(drop * f, 1) for f in P["fall_leaps"]]
        nk.waterfall(((cx - 0.6, fy + fw, top), (cx - 0.6, fy, top)), drop, tint="#bff4ff", mist=1.4,
                     leaps=leaps, seed=k + 3, id="circuit_fall")
        for j, lp in enumerate(leaps):
            cp.fall_lip(cx - 0.9 - 0.5 * j, fy, fw, top - lp, seed=k * 5 + j)
        nk.emitter("mist", (cx - 2.0, cy_, land + 0.3), radius=3)
        for zl in (land + 1.0, land + drop * 0.5):
            nk.light((cx - 2.6, cy_, zl), fcol, fint, frad)
    cl = P["cliff_lights"]                                   # violet light up the strata, from behind the wall cap
    for y in kerb_points(cl["y0"], cl["y1"], cl["step"]):
        fx = bx if y0 <= y <= y1 else cx
        nk.light((fx - 1.2, y, foot(min(fx, 99.0), y) + P["wall_cap"] + 4.0), cl["color"], cl["intensity"], cl["radius"])
    led = [l_ for l_ in r.get("ledges", []) if l_.get("depth", 0) >= 1.0]
    rr = random.Random(P["seed"] + 77)
    rr.shuffle(led)
    n_p = n_b = 0
    ct = P["cliff_trees"]
    for l_ in led:
        x, y, z = l_["pos"]
        if any(fy - 2 < y < fy + fw + 2 for fy, fw in P["falls"]) or x < cx - 3.0:
            continue
        if n_p < ct["ledge_pines"]:
            tree("pine", x + 0.6, y, z, lod=1, collide=False, height=rr.uniform(6, 10), windswept=0.4, seed=n_p + 1)
            n_p += 1
        elif n_b < ct["ledge_blossom"]:
            tree("blossom", x + 0.6, y, z, lod=1, collide=False, height=rr.uniform(4.5, 6), seed=n_b + 40)
            n_b += 1
    # the crest line: pines with a blossom tree after every second one (sheet), evenly along the crest
    free = [c for c in crest if not any(fy - 3 < c[1] < fy + fw + 3 for fy, fw in P["falls"])]
    want = ct["crest_pines"] + ct["crest_blossom"]
    every = max(1, round(want / max(1, ct["crest_blossom"])))
    for j in range(want):
        c = free[int((j + 0.5) * len(free) / want)] if free else None
        if c is None:
            break
        if j % every == every - 1:
            tree("blossom", c[0] + 1.5, c[1], c[2] - 0.4, lod=1, collide=False, height=rr.uniform(5, 6.5), seed=n_b + 40)
            n_b += 1
        else:
            tree("pine", c[0] + 1.5, c[1], c[2] - 0.4, lod=1, collide=False, height=rr.uniform(8, 12), windswept=0.5, seed=n_p + 1)
            n_p += 1
    print("CLIFF pines", n_p, "blossom", n_b, "ledges", len(led))
    # the yard side under the Ledge: guard rails as before
    cp.guard([(LEDGE[0] + 0.6, YWALL + 3.9, YARD), (MOUTH_X0, YWALL + 3.9, YARD), (MOUTH_X0, YWALL + 1.8, YARD)], glow=PINK)
    cp.guard([(LEDGE[0] + 0.6, YWALL + 3.9, YARD), (LEDGE[0] + 0.6, PLATFORM[2] - 2.7, YARD)], glow=VIOLET, spacing=2.0)


def stamp_and_mascot():
    nk.mark("SHOW", "soundcheck", ((SQUARE[0] + SQUARE[1]) / 2 + 1.0, STAGE_Y, B), EAST, name="Soundcheck for One City")
    nk.mark("SHOP", "riot_wear", tuple(front_of("rask", 1.4)), SOUTH, name="Rask Wear")
    cp.lectern(BW + 1.2, BEAT[0] - 2.4, B, EAST)
    nk.mark("STAMP", "circuit", (BW + 2.1, BEAT[0] - 2.4, B), EAST, name="Velvet Circuit")
    nk.mark("MASCOT", "roxy", (BW + 2.0, HUB_Y - 2.0, B), -1.3, zone="circuit")
    nk.mark("PHOTO", "circuit_lovebyte", tuple(front_of("cafe", P["cafe_terrace"] + 3.0, 0.0, 2.6)), NORTH, name="The Neon Cat")


def nooks(wings):
    # ---- THE DEAD PIXEL: Fenna's corner on the Stack's roof, a dead screen and one seat, the coaster
    #      screaming past the rail below it on its way into the Gap
    s0, s1, s2, s3 = STACK
    X, Y = (P["stack_stair_x"] + 1.6 + s1) / 2, s2 + 3.0
    nk.pave([(X - 3.4, s2 + 0.2), (X + 3.4, s2 + 0.2), (X + 3.4, s2 + 5.6), (X - 3.4, s2 + 5.6)], PLATE, lift=0.05)
    Fs = frame((X, s2 + 0.35, D12), NORTH)
    nk.box((5.6, 0.3, 3.4), Fs(0, 0.05, 1.1), GLOSS, bevel=0.1)
    nk.box((5.0, 0.08, 2.8), Fs(0, -0.12, 1.4), cp.CRT, bevel=0.03)                  # the broken screen
    for k in range(5):                                                               # the crack
        line(Fs(-0.4 + 0.3 * k, -0.18, 1.6 + 0.45 * k), Fs(-0.1 + 0.25 * k, -0.18, 2.05 + 0.45 * k), 0.015, CYAN, 3)
    nk.box((0.5, 0.04, 0.5), Fs(1.4, -0.17, 3.2), cp.CRT_G)                         # one pixel still lit
    cp.rect_outline(Fs, -2.6, 2.6, 1.32, 4.28, -0.18, VIOLET, 0.035)
    for sx in (-2.5, 2.5):
        q = Fs(sx, 0.05)
        cp.column(q.x, q.y, D12, D12 + 1.1, 0.12, collide=False, base=False)
    nk.collider_box(X, s2 + 0.4, 5.6, 0.4, z0=D12 - 1, z1=D12 + 4.5)
    nk.put("planter", X + 3.0, s2 + 5.2, ref=D12)
    nk.light((X, s2 + 2.4, D12 + 2.6), "#8b3dff", 0.7, 7)
    nk.emitter("sparkle", (X, s2 + 1.9, D12 + 1.8), radius=2.5)
    nk.date_spot("dead_pixel", (X, Y, D12), NORTH, mascot="roxy", name="The Dead Pixel", style="alcove")

    # ---- THE GREEN ROOM: on the Ledge above the tunnel, a couch and a tungsten bulb over the canyon
    X, Y = (LEDGE[0] + LEDGE[1]) / 2 - 0.2, LEDGE[3] - 3.6
    Fc = frame((X, LEDGE[3] - 1.0, D12), SOUTH)
    nk.box((2.6, 0.95, 0.42), Fc(0, 0, 0.05), "velvet_purple", yaw=SOUTH, bevel=0.12)
    nk.box((2.6, 0.3, 0.6), Fc(0, 0.36, 0.42), "velvet_purple", yaw=SOUTH, bevel=0.1)
    for s in (-1, 1):
        nk.box((0.3, 0.95, 0.62), Fc(s * 1.3, 0, 0.05), "velvet_purple", yaw=SOUTH, bevel=0.1)
    nk.collider_box(X, LEDGE[3] - 1.0, 2.8, 1.0, z0=D12 - 1, z1=D12 + 1.5)
    line((LEDGE[1] - 0.6, Y, D12), (LEDGE[1] - 0.6, Y, D12 + 5.8), 0.05, STEEL, 4)
    line((LEDGE[1] - 0.6, Y, D12 + 5.8), (LEDGE[1] - 1.4, Y, D12 + 5.8), 0.04, STEEL, 4)
    nk.sphere(0.1, (LEDGE[1] - 1.4, Y, D12 + 5.45), cp.TUNGSTEN, seg=8, rings=6)
    nk.put("planter", LEDGE[1] - 1.0, LEDGE[3] - 1.0, ref=D12)
    nk.light((X, Y, D12 + 2.8), "#ffcf8a", 0.9, 8)
    nk.date_spot("green_room", (X, Y, D12), NORTH, name="The Green Room", style="lookout")
    nk.mark("PHOTO", "circuit_wings", (wings[0], wings[1] - 11.7, TOP), NORTH, name="Neon Wings")


# ==================================================================================================== 7. DRESSING
def garlands():
    cols = (PINK, "bulb", VIOLET, "bulb")
    for k, x in enumerate(kerb_points(WWX + 6.6, GX0 - 2.2, 2.2)[:-1]):          # Beat Street zigzag
        nk.garland((x, BEAT[0], B + 7.0), (x + 2.2, BEAT[1] + 0.4, B + 7.2), 0.9, 0.5, colors=cols)
    for y in kerb_points(BY0 + 6.0, BY1 - 6.0, 6.0):                              # across the canyon
        nk.garland((BW, y, D8 + 3.4), (EX, y, D8 + 3.4), 1.0, 0.6, colors=cols)
    for x in (SQUARE[0] + 1.0, SQUARE[1] - 2.0):
        nk.garland((x, SQUARE[2] + 0.5, B + 6.5), (x, SQUARE[3] - 2.0, B + 6.5), 1.2, 0.6, colors=(CYAN, "bulb", PINK))


def lamp_posts():
    put = nk.put
    sp = P["lamp_spacing"]
    for y in kerb_points(BY0 + 4.0, BY1 - 1.0, sp):                               # both kerbs of the canyon
        if nk.ground(EX - 0.5, y) < B + 1.0:                                       # (not where a footbridge crosses: the post stood on its deck)
            put("lamp_double", EX - 0.5, y)
        if y + sp / 2 < BY1 and nk.ground(BW + 0.5, y + sp / 2) < B + 1.0:
            put("lamp", BW + 0.5, y + sp / 2)
    for x in kerb_points(HUB[2] + 5.0, GX0 - 3.5, sp):                             # Beat Street (past the gate's apron)
        put("lamp", x, BEAT[0] + 0.3)
        put("lamp", x + sp / 2, BEAT[1] - 0.3)
    for x in (SMUG[2] - 2.5, SMUG[2] + 2.5):
        put("lamp", x, BY0 - 0.6)
    for x in kerb_points(SQUARE[0] + 1.0, SQUARE[1] - 1.0, sp):                  # Soundcheck Square
        put("lamp", x, SQUARE[2] + 0.6)
    for x, y in ((P["bus"][0] - 6.5, P["bus"][1] + 2.0), (99.0, -8.0)):
        put("lamp", x, y)
    for y in kerb_points(YWALL + 2.0, PLATFORM[2] - 3.0, sp):                    # the yard: the slot and the east edge
        put("lamp", NEON_X[0] - 0.4, y)
        put("lamp", LEDGE[0] + 0.2, y)
    for x in kerb_points(NEON_X[1] + 2.0, LEDGE[0] - 2.0, sp):
        put("lamp", x, YWALL + 1.4)
        put("lamp", x, PLATFORM[2] - 2.6)
    for y in kerb_points(P["gallery_y"][0] + 2.0, P["gallery_y"][1] - 1.0, sp):  # galleries and decks
        put("lamp", GX0 + 0.5, y, ref=D8)
    for y in kerb_points(P["east_row_y"][0] + 1.0, P["east_row_y"][1] - 1.0, sp):
        put("lamp", EGX1 - 0.4, y, ref=D8)
    for x, y, z in ((BALC[1] - 0.5, (BALC[2] + BALC[3]) / 2, D8), ((NDECK[0] + NDECK[1]) / 2, NDECK[3] - 0.4, D8),
                    (STACK[1] - 0.6, STACK[3] - 4.0, D12), (LEDGE[1] - 2.4, LEDGE[2] + 1.4, D12),
                    (LANDING[0] + 1.0, LANDING[2] + 2.0, TOP), (LANDING[1] - 0.6, LANDING[2] + 2.0, TOP),
                    (LANDING[0] + 1.0, LANDING[3] - 1.0, TOP), (PLATFORM[0] + 5.0, PLATFORM[3] - 0.6, TOP)):
        put("lamp", x, y, ref=z)


def banners():
    """Crimson banners with a gold heart: on the canyon blocks' fronts, the west wall and the north wall."""
    n = 0
    for (x0, x1, y0, y1, z, r) in BLOCKS:
        if r["H"] < 7.0:
            continue
        F = r["F"]
        o = F(0, 0, 0)
        yaw = math.atan2(F(0, -1, 0).x - o.x, -(F(0, -1, 0).y - o.y))
        for dd in (x1 - x0, y1 - y0):
            pt = F(0, -dd / 2 - 0.12, 0)
            if x0 - 0.3 <= pt.x <= x1 + 0.3 and y0 - 0.3 <= pt.y <= y1 + 0.3:
                ww = (y1 - y0) if dd == x1 - x0 else (x1 - x0)
                for sx in (-1, 1):
                    q = F(sx * (ww / 2 - 0.6), -dd / 2 - 0.05, 0)
                    cp.banner(q.x, q.y, z + r["H"] - 0.6, yaw, 2.6, 0.85)
                    n += 1
                break
    for y in kerb_points(P["cliff_bulge"][1] + 12.0, 98.0, P["banner_spacing"] * 2):   # the north part's east wall
        g = nk.ground(99.4, y)
        cp.banner(99.4, y, g + P["wall_cap"] - 0.3, WEST, 2.6, 0.9)
        n += 1
    return n


def wall_beading():
    """Gold lamps along the cap of every wall this land builds (the sheet's beaded wall tops)."""
    h = P["wall_cap"] + 0.35
    sp = P["bulb_spacing"]

    def run(a, b, inside):
        A, Bp = V(a), V(b)
        n = max(1, int((Bp - A).length / sp))
        pts = []
        for k in range(n + 1):
            q = A.lerp(Bp, k / n)
            g = nk.ground(q.x + inside[0], q.y + inside[1])
            pts.append((q.x, q.y, g + h))
        cp.bead(pts, sp)
    run((100.0, SWY - 0.2), (100.0, P["cliff_bulge"][0]), (-0.6, 0))
    run((100.0, MOUTH_GAP[1] + 3.0), (100.0, 104.0), (-0.6, 0))
    run((POST[2] + 0.0, 104.0), (100.0, 104.0), (0, -0.6))

    def lanterns(a, b, inside):
        """A lantern with an amber glow every PARAMS cap_lantern metres along a wall cap (not under a fall)."""
        A, Bp = V(a), V(b)
        n = max(1, int(round((Bp - A).length / P["cap_lantern"])))
        k_ = 0
        for k in range(n + 1):
            q = A.lerp(Bp, k / n)
            if abs(q.x - 100.0) < 0.1 and (any(fy - 1.0 < q.y < fy + fw + 1.0 for fy, fw in P["falls"])
                                           or P["cliff_bulge"][0] < q.y < MOUTH_GAP[1] + 3.0):
                continue
            g = nk.ground(q.x + inside[0], q.y + inside[1])
            cp.cap_lantern(q.x, q.y, g + P["wall_cap"] + 0.15)
            k_ += 1
        return k_
    print("CAP lanterns", lanterns((100.0, SWY), (100.0, 104.0), (-0.6, 0)) + lanterns((POST[2] + 2.0, 104.0), (97.0, 104.0), (0, -0.6)))
    gx0, gx1 = SMUG[2] - SMUG[4] / 2 - 1.2, SMUG[2] + SMUG[4] / 2 + 1.2
    run((WWX, -22.0), (gx0, -22.0), (0, 0.6))
    run((gx1, -22.0), (100.0, -22.0), (0, 0.6))


def dressing():
    put = nk.put
    # --- Puddle Square: the cafe terrace with umbrellas, tables for two, blossom planters
    cx0, cx1, _, cy1 = CAFE[:4]
    td = P["cafe_terrace"]
    rows = max(1, int(td / 2.2))
    spots = [(cx0 + (cx1 - cx0) * (i + 0.5) / 3, cy1 + td * (j + 0.5) / rows) for i in range(3) for j in range(rows)]
    for k, (x, y) in enumerate(spots):                       # umbrellas over tables for two (one row: the stage stays in view)
        put("cafe_table", x, y, 0, 0.95)
        put("cafe_chair", x - 0.85, y, EAST, solid=False)
        put("cafe_chair", x + 0.85, y, WEST, solid=False)
        nk.cyl(0.04, 2.5, (x, y, B), "chrome", seg=6)
        nk.cyl(1.25, 0.55, (x, y, B + 2.2), "velvet_red" if k % 2 else "velvet_pink", seg=10, r2=0.05, smooth=False)
        nk.torus(1.23, 0.025, (x, y, B + 2.2), PINK, seg=14, sides=3)
    # crimson scalloped awning, 12 m, along the cafe front
    aw = max(12.0, cx1 - cx0)
    xm = (cx0 + cx1) / 2
    nk.box((aw, 1.6, 0.08), (xm, cy1 + 0.8, B + 3.5), "velvet_red", yaw=0.0)
    for k in range(int(aw / 0.8)):
        x = xm - aw / 2 + 0.4 + k * 0.8
        nk.cyl(0.4, 0.05, (x, cy1 + 1.6, B + 3.25), "velvet_red" if k % 2 else "velvet_pink", seg=8)
    cp.bead([(xm - aw / 2, cy1 + 1.62, B + 3.5), (xm + aw / 2, cy1 + 1.62, B + 3.5)], 0.6)
    nk.box((cx1 - cx0 - 3.0, 0.4, 0.7), (xm - 1.5, cy1 + td + 0.2, B), "velvet_purple", bevel=0.06)     # planter rail
    nk.collider_box(xm - 1.5, cy1 + td + 0.2, cx1 - cx0 - 3.0, 0.45, z0=B - 1, z1=B + 1.6)
    # --- the bus yard: the tour bus clear of the stage, vending machines with lit fronts
    bx, by_ = P["bus"]
    cp.tour_bus(bx, by_, B, PI / 2)
    for k, x in enumerate((DEPOT[0] - 2.4, DEPOT[0] - 1.3)):
        y = DEPOT[3] - 0.5
        nk.box((1.0, 0.8, 1.95), (x, y, B), "velvet_purple" if k else "black", bevel=0.04)
        cp.screen(frame((x, y - 0.4, B), SOUTH), SOUTH, 0, -0.02, 0.6, 0.7, 1.0, "heart" if k else "eq", 120 + k)
        nk.collider_box(x, y, 1.0, 0.8, z0=B - 1, z1=B + 2.2)
    for k, (x, y) in enumerate(((bx - 5.0, by_ + 2.3), (bx - 3.6, by_ + 2.3), (STAGE_X1 + 2.4, STAGE[3] - 1.0),
                                (STAGE_X1 + 2.4, STAGE[3] + 0.6))):
        cp.road_case(x, y, B, EAST if k < 2 else WEST)
    # --- Soundcheck Square: a mixing desk facing the stage, cable spools to sit on
    mx = SQUARE[0] + 2.4
    nk.box((2.2, 1.0, 1.0), (mx, STAGE_Y, B), "black", bevel=0.05)
    cp.screen(frame((mx + 0.55, STAGE_Y, B + 1.0), EAST), EAST, 0, 0, 0.05, 1.8, 0.5, "eq", 130)
    nk.collider_box(mx, STAGE_Y, 2.4, 1.2, z0=B - 1, z1=B + 2)
    for x, y in ((SQUARE[0] + 2.0, SQUARE[2] + 2.0), (SQUARE[1] - 3.0, SQUARE[3] - 3.0)):
        cp.spool(x, y, B)
    # --- under the west gallery and on Beat Street
    for y in kerb_points(P["bridge_y"][1] + 2.4, STACK[2] + 2.4, 2.8):
        cp.cabinet(GX0 + 0.6, y, B, EAST, int(y))
        nk.collider_circle(GX0 + 0.6, y, 0.55, z0=B - 1, z1=B + 3)
    put("bench", GX0 - 3.0, BEAT[1] - 0.3, SOUTH)
    put("bench", WWX + 9.0, BEAT[0] + 0.3, NORTH)
    put("planter", GX0 - 1.4 - 2.4, BEAT[1] - 0.3)
    # --- benches along the kerbs
    for y in (BY0 + 10.0, BY1 - 3.5):
        put("bench", EX - 0.6, y, WEST)
    put("bench", BW + 0.6, BY0 + 12.0, EAST)
    # --- the yard: benches for two under the track, road cases, spools
    ax, ay = P["amp_sugar"]
    for x, y, yw in ((NEON_X[1] + 2.0, YWALL + 2.0, NORTH), (ax + 5.5, ay - 1.0, WEST), (78.0, 56.0, NORTH),
                     (70.0, 60.0, NORTH), (NEON_X[1] + 1.6, 62.0, EAST)):
        put("bench", x, y, yw)
    for x, y in ((NEON_X[1] + 2.5, 52.0), (72.0, 55.0)):
        cp.spool(x, y, YARD)
    # --- decks: benches and blossom planters looking over the canyon
    put("bench", GX0 + 3.2, BEAT[1] + 9.0, EAST, ref=D8)      # (on the canyon rail side: mid-deck they left the gallery 1 m wide)
    put("bench", GX0 + 3.2, BEAT[1] + 15.0, EAST, ref=D8)
    put("bench", BALC[0] + 0.7, (BALC[2] + BALC[3]) / 2 + 3.0, WEST, ref=D8)
    put("bench", (NDECK[0] + NDECK[1]) / 2 - 4.0, NDECK[3] - 0.6, SOUTH, ref=D8)
    put("bench", STACK[1] - 1.6, STACK[3] - 3.0, EAST, ref=D12)
    put("bench", LANDING[0] + 5.0, LANDING[3] - 3.0, SOUTH, ref=TOP)
    put("bench", LANDING[0] + 2.0, LANDING[3] - 6.0, EAST, ref=TOP)
    for x, y, z in ((GX0 + 0.8, P["gallery_y"][0] + 1.0, D8), (GX0 + 0.8, BEAT[1] + 12.0, D8), (EGX1 - 0.7, P["east_row_y"][0] + 1.0, D8),
                    (EGX1 - 0.7, P["east_row_y"][1] - 1.0, D8), ((NDECK[0] + NDECK[1]) / 2 + 2.0, NDECK[3] - 0.7, D8),
                    (LANDING[1] - 1.2, LANDING[3] - 1.2, TOP), (BALC[1] - 0.7, BALC[3] - 1.0, D8)):
        put("planter", x, y, ref=z)
        put("bush_flower", x, y, R.uniform(0, TAU), 0.7, ref=z + 0.5)
    # --- blossom against the walls
    for x, y, s in ((WWX + 1.6, SWY + 1.6, 1.1), (99.0, SWY + 1.6, 1.1), (99.0, BY1, 1.2), (LANDING[0] + 1.5, LANDING[3] - 1.0, 1.0),
                    (GX0 + 0.6, YWALL - 0.6, 1.0), (98.6, YWALL, 1.0)):
        tree("blossom", x, y, lod=1, height=5.5 * s, seed=int(x + y))
    # --- light and air
    xc = (BW + EX) / 2
    nk.light((xc, BY0 + 9.0, B + 4.0), "#ff6ac0", 1.0, 16)
    nk.light((xc, (BY0 + BY1) / 2 + 6.0, B + 5.0), "#22e0ff", 0.9, 16)
    nk.light(((WWX + GX0) / 2, HUB_Y, B + 5.0), "#ffc477", 0.9, 14)
    nk.light(((WWX + GX0) / 2, (GAP_Y[0] + GAP_Y[1]) / 2, B + 3.5), "#8b3dff", 0.9, 10)
    nk.light((GX0 + 2.0, BY1, D8 + 2.5), "#ff4fb4", 0.8, 12)
    nk.light(((STAIR[0] + STAIR[1]) / 2, P["stair_land"][1], D8 + 3.0), "#ffc477", 0.8, 12)
    nk.light((ax, ay - 4.0, YARD + 4.0), "#22e0ff", 1.0, 18)
    nk.light(((LANDING[0] + LANDING[1]) / 2, LANDING[2] + 8.0, TOP + 3.0), "#ff4fb4", 0.9, 14)
    nk.emitter("smoke", (TUNNEL_X[1] - 1.0, YWALL - 6.0, 11.0), radius=3)
    nk.emitter("mist", (xc, BY0 + 9.0, B + 0.3), radius=6)


# ==================================================================================================== 7b. ROUND 2 DRESSING
def roof_lights():
    """Every flat roof reads from the air (sheet: lavender slate, lighter than the streets): one flat violet glow
    card over PARAMS roof_card's share of the roof, an amber skylight (two on a long roof), one HVAC unit with a
    neon tube ring and a small amber lamp on its side, a steam vent on the yard blocks."""
    L = cp._mod("nklight")
    col, inten, share = P["roof_card"]
    n = [0]

    def card(x0, x1, y0, y1, z):
        if L is not None and x1 - x0 > 1.0 and y1 - y0 > 1.0:
            L.glow_card(((x0 + x1) / 2, (y0 + y1) / 2, z + 0.05), 0.0, share * (x1 - x0), share * (y1 - y0), color=col,
                        intensity=inten, flat=True)
            n[0] += 1
    for k, (x0, x1, y0, y1, z, r) in enumerate(BLOCKS):
        rz = r.get("roof", z + r["H"] - 1.0)
        card(x0, x1, y0, y1, rz)
        w, d = x1 - x0, y1 - y0
        if w < 5.5 or d < 5.5:
            continue
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        lights = [(cx - w * 0.18, cy + d * 0.12)]
        if max(w, d) > P["skylight_long"]:                    # a second skylight towards the far end
            lights.append((cx + w * 0.36, cy + d * 0.14) if w >= d else (cx - w * 0.18, cy - d * 0.34))
        for sx, sy in lights:
            nk.box((3.0, 2.0, 0.35), (sx, sy, rz), "iron", bevel=0.04)
            nk.quad((sx - 1.4, sy - 0.9, rz + 0.37), (sx + 1.4, sy - 0.9, rz + 0.37), (sx + 1.4, sy + 0.9, rz + 0.37),
                    (sx - 1.4, sy + 0.9, rz + 0.37), cp.W_AMBER)
            if L is not None:
                L.glow((sx, sy, rz + 0.9), color="#ffb040", size=2.2, intensity=0.8)
        hx_, hy_ = cx + w * 0.2, cy - d * 0.15
        nk.box((1.6, 1.2, 1.0), (hx_, hy_, rz), "iron", bevel=0.05)
        nk.torus(0.7, 0.05, (hx_, hy_, rz + 1.05), (PINK, CYAN)[k % 2], seg=14, sides=4)
        if L is not None:
            L.glow((hx_ - 0.85, hy_, rz + 0.55), color="#ffb040", size=0.3, intensity=1.0)
        if z >= YARD - 0.1 and k % 2 == 0:
            nk.emitter("steam", (hx_, hy_, rz + 1.2), radius=1.2)
    # the other flat roofs: the Stack's roof deck and the station deck either side of its canopy
    s0, s1, s2, s3 = STACK
    card(s0 + 4.0, s1, s2, s3, D12)
    p0, p1, p2, p3 = PLATFORM
    X0, X1 = P["canopy_x"]
    card(p0, X0, p2, p3, TOP)
    card(X1, p1, p2, p3, TOP)
    print("ROOF cards", n[0])


def yard_lamps():
    """Double the yard's lamps: one every 8 m on a grid over the yard floor, away from blocks, track and decks;
    a warm disc of light on the paving under each (and under the canyon's lamps)."""
    L = cp._mod("nklight")
    low = [p for p in TRACK.GEO if p.z < YARD + 5.0]
    n = 0
    for x in kerb_points(NEON_X[1] + 3.0, 94.0, 8.0):
        for y in kerb_points(YWALL + 7.0, PLATFORM[2] - 3.0, 8.0):
            if boxed_top(x, y) is not None or abs(nk.ground(x, y, YARD + 0.4) - YARD) > 0.2:
                continue
            if any(x0 - 1.5 <= x <= x1 + 1.5 and y0 - 1.5 <= y <= y1 + 1.5 for x0, x1, y0, y1, _ in BOXES):
                continue
            hc = P["helix"]["center"]
            if math.hypot(x - hc[0], y - hc[1]) < P["helix"]["radius"] + 3.0:
                continue
            if any((p.x - x) ** 2 + (p.y - y) ** 2 < 6.0 for p in low) or any(math.dist((x, y), f[:2]) < 1.5 for f in FEET):
                continue
            nk.put("lamp", x, y, ref=YARD)
            n += 1
    if L is not None:
        for m in nk._manifest:
            if m["kind"] == "PROP" and m["id"] in ("lamp", "lamp_double"):
                x, y, z = m["pos"][0], -m["pos"][2], m["pos"][1]
                L.glow_card((x, y, z + 0.06), 0.0, P["lamp_pool"][0], P["lamp_pool"][0], color="#ffb45a", intensity=P["lamp_pool"][1], flat=True)
    print("YARD lamps added", n)


def catwalk(a, b, w=1.6, legs=True):
    """A steel catwalk (scenery between the yard's roofs and trestles): grating, two rails, gold beads."""
    a, b = V(a), V(b)
    d = b - a
    side = V((-d.y, d.x, 0)).normalized() * (w / 2)
    nk.quad(a - side, b - side, b + side, a + side, "iron")
    for sg in (-1, 1):
        o = side * sg
        line(a + o, b + o, 0.06, STEEL, 4)
        line(a + o + V((0, 0, 1.05)), b + o + V((0, 0, 1.05)), 0.04, "chrome", 4)
        cp.bead([a + o + V((0, 0, 1.15)), b + o + V((0, 0, 1.15))], P["bulb_spacing"])
        n = max(1, int(d.length / 1.6))
        for k in range(n + 1):
            q = a.lerp(b, k / n) + o
            line(q, q + V((0, 0, 1.05)), 0.03, STEEL, 3)
    if legs:
        m = (a + b) / 2
        g = gfun(m.x, m.y)
        if g is not None and m.z - g > 2.0:
            line(V((m.x, m.y, g)), m, 0.14, AC.MIDNIGHT if AC else STEEL, 6)


def yard_middle():
    """The yard's middle layer (sheet): catwalks between the yard blocks' roofs, the lift's steel and the
    viaduct, two water towers on the yard blocks."""
    yb = [r for r in BLOCKS if r[4] >= YARD - 0.1 and r[2] >= YWALL - 1 and r[3] <= PLATFORM[2] + 1]

    def roof(x, y):
        for x0, x1, y0, y1, z, r in yb:
            if x0 <= x <= x1 and y0 <= y <= y1:
                return r.get("roof", z + r["H"] - 1.0)
        return None
    pairs = [((74.0, 43.0), (74.0, 47.0)), ((78.6, 52.5), (83.0, 57.0)), ((75.0, PLATFORM[2] + 0.2), (72.0, 68.6))]
    for (ax, ay), (bx_, by_) in pairs:
        za = roof(ax, ay)
        zb = roof(bx_, by_)
        za = TOP if za is None and ay >= PLATFORM[2] else za
        if za is None:
            za = zb
        if zb is None:
            zb = za
        if za is None:
            continue
        catwalk((ax, ay, za + 0.05), (bx_, by_, zb + 0.05))
    for x0, x1, y0, y1, z, r in yb[:2]:
        rz = r.get("roof", z + r["H"] - 1.0)
        cp.water_tower(x1 - 2.2, y1 - 2.2, rz, r=1.3)


def dead_backs():
    """Faces the yard and the square saw blank (review r2 #7, #13, #14)."""
    rr = random.Random(P["seed"] + 90)
    # Neon Row's yard face: lit windows above, one shopfront per block on the yard side
    for k, (y0, y1) in enumerate(split(P["neon_row_y"][0], P["neon_row_y"][1], P["neon_row_n"])):
        y0, y1 = y0 + 0.1, y1 - 0.1
        F = frame((NEON_X[1] + 0.02, (y0 + y1) / 2, YARD), EAST)
        w = y1 - y0
        H = cp.block_height(P["neon_row_floors"], STOREY, PARA)
        cp.windows_grid(F, w - 1.0, H - 1.6, 5.0, -0.03, max(2, int(w / 2.4)), P["neon_row_floors"] - 1, rr,
                        fill=0.7)
        cp.shopfront(F, EAST, -w / 2 + 1.0, -w / 2 + 1.0 + min(5.0, w - 2.0), -0.04, 0.0, rr, (PINK, CYAN, VIOLET)[k % 3])
    # the landing's east retaining wall over the yard: two screens, a banner, a bead line
    lx = LANDING[1]
    F = frame((lx + 0.05, (LANDING[2] + 74.0) / 2, YARD), EAST)
    cp.screen(F, EAST, -2.6, -0.06, 1.6, 3.4, 2.2, "eq", 131)
    cp.screen(F, EAST, 2.6, -0.06, 1.6, 3.4, 2.2, "heart", 132)
    cp.banner(lx + 0.15, (LANDING[2] + 74.0) / 2, TOP - 0.3, EAST)
    cp.bead([(lx + 0.12, LANDING[2], TOP - 0.15), (lx + 0.12, 74.0, TOP - 0.15)], P["bulb_spacing"])
    # the stage's north flank: a poster wall, road cases, a truss ramp
    y = STAGE[3] + 0.4
    x0, x1 = STAGE_X0 + 2.0, STAGE_X1 - 0.5
    nk.box((x1 - x0, 0.3, 3.2), ((x0 + x1) / 2, y + 0.15, B), cp.BRICK)
    for k, xx in enumerate(kerb_points(x0 + 0.8, x1 - 0.8, 1.6)):
        nk.quad((xx - 0.7, y + 0.32, B + 0.5), (xx + 0.7, y + 0.32, B + 0.5), (xx + 0.7, y + 0.32, B + 2.6),
                (xx - 0.7, y + 0.32, B + 2.6), ("circuit_poster_red", "circuit_poster_violet")[k % 2])
    cp.bead([(x0, y + 0.35, B + 3.3), (x1, y + 0.35, B + 3.3)], P["bulb_spacing"])
    for k in range(5):
        cx_ = x0 + 1.0 + k * 1.5
        nk.box((1.2, 0.8, 0.9 + (k % 2) * 0.6), (cx_, y + 1.4, B), "black", bevel=0.03)
        nk.box((1.22, 0.82, 0.06), (cx_, y + 1.4, B + 0.45), "chrome")
    nk.collider_box(x0 + 4.0, y + 1.4, 7.6, 0.9, z0=B - 1, z1=B + 1.6)
    cp.lattice((x1 - 4.0, y + 2.8, B), (x1 - 0.5, y + 2.8, B + 1.2), 0.3, STEEL, 0.04)
    # the Postern Ramp's west side: dark brick skin over the Court's wall, 6 m above the ramp
    def RZ(y):
        return ramp_z(V(((RAMP[0] + RAMP[1]) / 2 + 0.6, y, 0)))
    pts = kerb_points(RAMP[2], RAMP[3], 2.0)
    sx_, sh_ = RAMP[0] + P["ramp_skin"][0], P["ramp_skin"][1]
    for ya, yb_ in zip(pts, pts[1:]):
        za, zb = RZ(ya), RZ(yb_)
        # (the Court's wall is 0.8 m thick on x = RAMP[0]: the skin stands proud of its face, or it is buried)
        nk.add([(sx_, ya, za - 0.6), (sx_, yb_, zb - 0.6), (sx_, yb_, zb + sh_), (sx_, ya, za + sh_)], [[0, 1, 2, 3]], WALL)
        nk.add([(sx_, ya, za + sh_), (sx_, yb_, zb + sh_), (RAMP[0] - 0.45, yb_, zb + sh_), (RAMP[0] - 0.45, ya, za + sh_)],
               [[0, 1, 2, 3]], PLATE)
    for ye, sg in ((RAMP[2], 1), (RAMP[3], -1)):                        # its two ends
        q = [(RAMP[0] - 0.45, ye, RZ(ye) - 0.6), (sx_, ye, RZ(ye) - 0.6), (sx_, ye, RZ(ye) + sh_), (RAMP[0] - 0.45, ye, RZ(ye) + sh_)]
        nk.add(q, [[0, 1, 2, 3] if sg > 0 else [3, 2, 1, 0]], WALL)
    nk.tube([(sx_ + 0.04, y_, RZ(y_) + sh_ - 0.4) for y_ in pts], 0.04, VIOLET, sides=4)
    nk.collider_box((RAMP[0] + sx_) / 2, (RAMP[2] + RAMP[3]) / 2, sx_ - RAMP[0], RAMP[3] - RAMP[2], z0=YARD - 1, z1=TOP + sh_)
    cp.bead([(sx_ + 0.05, RAMP[2], RZ(RAMP[2]) + sh_ + 0.1), (sx_ + 0.05, RAMP[3], RZ(RAMP[3]) + sh_ + 0.1)],
            P["bulb_spacing"])
    # the Amp Hall's face on Beat Street, first thing through the hub gate: a 6 m neon guitar, lit arches
    ay = BEAT[0] - 0.8
    ax = (WWX + WWX + P["amp_hall_w"]) / 2
    Fa = frame((ax, ay + 0.05, B), NORTH)
    gs = P["amp_guitar"] / 2.3                                          # a guitar is 2.3 s tall (body 1 s, neck 1.3 s)
    cp.neon_guitar(Fa, 0, -0.25, 3.0 + gs * 0.5, gs, body=PINK, neck=CYAN, r=0.1)
    spill(Fa(0, -0.3, 3.0 + P["amp_guitar"] / 2), NORTH, gs, P["amp_guitar"], PINK, floor=B)
    for u in (-2.3, 2.3):                                               # two lit arches either side of it
        cp.lbox(Fa, NORTH, (1.7, 0.16, 3.0), u, -0.02, 0.5, "black")
        pane = cp.arch_window(Fa, u, 0.7, 1.4, 2.7, -0.13, cp.W_AMBER)
        cp.lbox(Fa, NORTH, (0.07, 0.05, 2.0), u, -0.16, 0.7, "iron")
        cp.lbox(Fa, NORTH, (1.4, 0.05, 0.07), u, -0.16, 2.0, "iron")
        nk.tube([q + (Fa(0, -0.05, 0) - Fa(0, 0, 0)) for q in pane[2:]], 0.03, CYAN, sides=3)
    # the end of the axis from the hub opening: one large sign on the east gallery's block
    Fs = frame((EGX1 - 0.25, HUB_Y, 0), WEST)
    cp.crown_board(Fs, WEST, 5.6, 4.4, D8 + 2.2, -0.1, 0.8, GLOSS, PINK)
    cp.neon_heart(Fs, 0, -0.45, D8 + 4.6, 3.4, mat=PINK, r=0.12)
    cp.bolt_tube(Fs, 0, -0.55, D8 + 4.6, 2.2, mat=GOLDN, r=0.09)
    spill(Fs(0, -0.5, D8 + 4.6), WEST, 3.4, 3.2, PINK, floor=B)
    nk.sign("Velvet Circuit", tuple(Fs(0, -0.5, D8 + 2.6)), WEST, 4.8, 0.9, style="neon_pink")


def stage_dress():
    """The shell from above (review r2 #9): dark skin over the top of the arc, a drum riser and amps on the
    deck, a magenta wash on the floor; a lit stripe on the tour bus roof."""
    L = cp._mod("nklight")
    xc = (STAGE_X0 + STAGE_X1) / 2
    rr = P["stage_w"] / 2
    zc = B + P["stage_h"] - rr
    n = 10
    for k in range(n):
        a0, a1 = PI * (0.2 + 0.6 * k / n), PI * (0.2 + 0.6 * (k + 1) / n)
        p0 = (STAGE_Y + rr * math.cos(a0), zc + rr * math.sin(a0))
        p1 = (STAGE_Y + rr * math.cos(a1), zc + rr * math.sin(a1))
        q = [(STAGE_X0 + 2.5, p0[0], p0[1]), (STAGE_X0 + 2.5, p1[0], p1[1]), (STAGE_X1 - 0.3, p1[0], p1[1]),
             (STAGE_X1 - 0.3, p0[0], p0[1])]
        nk.add(q, [[0, 1, 2, 3]], GLOSS)                                 # the top sheet ...
        nk.add([(x, y, z - 0.04) for x, y, z in q], [[3, 2, 1, 0]], GLOSS)   # ... and its own underside
    deck = B + 1.2
    nk.box((2.0, 3.0, 0.5), (STAGE_X1 - 2.5, STAGE_Y, deck), "black", bevel=0.03)
    nk.cyl(0.55, 0.6, (STAGE_X1 - 2.5, STAGE_Y, deck + 0.5), "velvet_red", seg=12)
    for k in range(6):
        yy = STAGE_Y + (-1 if k < 3 else 1) * (3.0 + (k % 3) * 1.0)
        nk.box((0.6, 0.8, 1.2), (STAGE_X1 - 1.6, yy, deck), "black", bevel=0.03)
        nk.quad((STAGE_X1 - 1.92, yy - 0.3, deck + 0.2), (STAGE_X1 - 1.92, yy + 0.3, deck + 0.2),
                (STAGE_X1 - 1.92, yy + 0.3, deck + 1.0), (STAGE_X1 - 1.92, yy - 0.3, deck + 1.0), "iron")
    if L is not None:
        L.glow_card((xc, STAGE_Y, deck + 0.06), 0.0, STAGE_X1 - STAGE_X0 - 2.0, P["stage_w"] - 4.0, color="#ff3aa8",
                    intensity=0.4, flat=True)
    bx, by_ = P["bus"]
    nk.box((0.35, 9.5, 0.06), (bx, by_, B + 3.45), PINK)


def planters():
    """Blossom in planters on the decks, terraces and by the gates (sheet: about 14 trees)."""
    spots = [(GX0 + 1.2, P["gallery_y"][0] + 3.0, D8), (GX0 + 1.2, 20.0, D8), (EGX1 - 1.0, P["east_row_y"][0] + 1.5, D8),
             (STACK[0] + 6.0, STACK[3] - 1.4, D12), (STACK[1] - 1.6, STACK[2] + 1.4, D12),
             (LEDGE[0] + 1.6, LEDGE[3] - 1.6, D12),
             (LANDING[0] + 1.5, LANDING[3] - 3.0, TOP), (LANDING[1] - 1.5, LANDING[3] - 3.0, TOP),
             (HUB[2] + 4.5, BEAT[1] - 0.6, B), (SWY + 0.0 + 60.0, SWY + 1.4, B)]
    n = 0
    for x, y, z in spots:
        if abs(nk.ground(x, y, z + 0.4) - z) > 0.3:
            continue
        if GD is not None:
            GD.planter(x, y, z, palette="circuit", shape="round", width=1.5, height=0.6, planting=None, seed=n + 3)
        else:
            nk.cyl(0.75, 0.6, (x, y, z), "velvet_purple", seg=10, smooth=False)
        nk.collider_circle(x, y, 0.8, z0=z - 0.5, z1=z + 1.4)
        tree("blossom", x, y, z + 0.55, height=3.6, spread=3.4, forks=3, fullness=0.8, seed=n + 11, collide=False)
        n += 1
    print("PLANTERS", n)


# ==================================================================================================== 8. LANES, CHECKS
def yard_row_y1():
    return P["yard_blocks"][0][3]


def lanes():
    xc = (BW + EX) / 2
    nk.lane("lane_circuit_1", [(xc - 2.5, BY0 + 3.0), (xc - 2.5, BY1 - 2.0), (xc + 2.5, BY1 - 2.0), (xc + 2.5, BY0 + 3.0)])
    # the lanes below are drawn as before and then led round whatever stands on them (lamps, planters, benches,
    # umbrellas, the fire stair's foot): cp.route keeps them 0.6 m from every collider a walker at that level meets
    nk.lane("lane_circuit_2", cp.route([(WWX + 2.0, HUB_Y), (BW, HUB_Y), (xc, BY0 + 9.0), (SMUG[2], BY0 - 1.5), (xc + 1.0, BY0 + 6.0),
                                        (BW + 1.0, HUB_Y - 1.6), (WWX + 2.0, HUB_Y - 1.4), (WWX + 2.0, HUB_Y)]), step=1.0)
    yl = NDECK[2] + 1.6                                                  # the lane over the deck level: gallery, landing, North Deck, balcony, bridge
    nk.lane("lane_circuit_3", cp.route([(GX0 + 2.6, BEAT[1] + 3.0), (GX0 + 2.6, yl), (STAIR[1], yl), ((BALC[0] + BALC[1]) / 2, yl),
                                        ((BALC[0] + BALC[1]) / 2, BALC[2] + 1.0), (EX, P["bridge_y"][1]), (BW + 0.5, P["bridge_y"][1]),
                                        (GX0 + 2.6, P["bridge_y"][1]), (GX0 + 2.6, BEAT[1] + 3.0)], z=D8), start_z=D8, step=1.0)
    # Soundcheck Square: a loop in front of the stage, clear of the cafe's terrace (umbrellas, fence) and of the fire stair's foot
    xa, xb = SQUARE[0] + 4.4, SQUARE[1] - 1.4
    ya, yb = CAFE[3] + P["cafe_terrace"] + 1.4, SQUARE[3] - 3.2
    xs = BALC[0] - 1.2
    nk.lane("lane_circuit_4", cp.route([(xa, ya), (xb, ya), (xb, ya + 2.0), (xs, ya + 2.0), (xs, yb), (xa, yb), (xa, ya)]), step=1.0)
    ax, ay = P["amp_sugar"]
    # the yard: out of the stair's head along the gap between the Yard Row and the next block, round that block's east
    # side and back down the corridor between Neon Row and the stall; then the slot and the ramp as before
    ys0 = (yard_row_y1() + P["yard_blocks"][1][2]) / 2                   # the middle of that gap
    nk.lane("lane_circuit_5", cp.route([((STAIR[0] + STAIR[1]) / 2 + 2.5, YWALL + 2.8), ((STAIR[0] + STAIR[1]) / 2 + 3.0, ys0),
                                        (P["yard_blocks"][1][1] + 0.5, ys0), (P["yard_blocks"][1][1] + 0.5, P["yard_blocks"][1][3] + 1.3),
                                        (NEON_X[1] + 1.6, P["yard_blocks"][1][3] + 1.3), (NEON_X[1] + 1.6, YWALL + 2.8),
                                        (NEON_X[0] - 1.5, YWALL + 2.0),
                                        ((RAMP[0] + RAMP[1]) / 2, RAMP[2] + 1.0), ((RAMP[0] + RAMP[1]) / 2, LANDING[2] - 1.0),   # (up the ramp from its foot: its east rail is no gate)
                                        ((LANDING[0] + LANDING[1]) / 2, LANDING[2] + 6.0), (PLATFORM[0] + 6.0, PLATFORM[2] + 3.0),
                                        (PLATFORM[0] + 18.0, PLATFORM[2] + 3.0), (PLATFORM[0] + 6.0, PLATFORM[2] + 4.0),
                                        ((LANDING[0] + LANDING[1]) / 2, LANDING[2] + 4.0), ((RAMP[0] + RAMP[1]) / 2, RAMP[2] + 1.0),
                                        ((STAIR[0] + STAIR[1]) / 2 + 2.5, YWALL + 2.8)]), step=1.0)
    # the High Wire: along the bridge from the Stack's roof to the Ledge, stopping short of The Green Room's nook
    # (its seats and the mesh it carries stand at the Ledge's middle: the lane ended in them)
    hw = P["high_wire_y"]
    nk.lane("lane_circuit_6", cp.route([(STACK[1] - 3.0, hw), (LEDGE[0] + 0.5, hw), (LEDGE[0] + 0.5, hw + 0.6),
                                        (STACK[1] - 3.0, hw + 0.6), (STACK[1] - 3.0, hw)], z=D12), start_z=D12, step=1.0)
    nk.lane("lane_circuit_7", [(WWX + 4.0, (GAP_Y[0] + GAP_Y[1]) / 2), (GX0 - 2.0, (GAP_Y[0] + GAP_Y[1]) / 2),
                               (GX0 - 2.0, (GAP_Y[0] + GAP_Y[1]) / 2 - 1.0), (WWX + 4.0, (GAP_Y[0] + GAP_Y[1]) / 2 - 1.0)])


def checks():
    """Self-checks: track clearance over walkable floors and against the buildings; counts against budget."""
    T = TRACK
    bad = []
    st = ctrl()[:3]
    for i in range(0, T.N, 2):
        p, tan, U, L = T.FR[i]
        bottom = p.z - 1.05
        in_station = min(c[0] for c in st) - 4 < p.x < max(c[0] for c in st) + 1 and abs(p.y - st[0][1]) < 3
        for d in (-1.1, 0.0, 1.1):
            q = p + L * d
            for ref in (B, D8, D12, YARD, TOP):
                g = nk.ground(q.x, q.y, ref + 0.4)
                if abs(g - ref) < 0.3 and 0 < bottom - g < 3.2 and not in_station:
                    walkable = not any(x0 <= q.x <= x1 and y0 <= q.y <= y1 for x0, x1, y0, y1 in (
                        (LEDGE[0] + 0.6, 100, YWALL, PLATFORM[2] - 2.7), (LANDING[0] + 8.0, LANDING[1] + 4.0, LANDING[3], 104),
                        (LEDGE[0] - 0.5, 100, LEDGE[2] - 1.6, YWALL + 3.4), (57, 63, 58, 74),
                        (P["helix"]["center"][0] - P["helix"]["radius"] - 2.2, 100, P["helix"]["center"][1] - P["helix"]["radius"] - 2.2,
                         P["helix"]["center"][1] + P["helix"]["radius"] + 2.2)))
                    if walkable:
                        bad.append((round(q.x, 1), round(q.y, 1), round(g, 1), round(bottom, 1)))
        for x0, x1, y0, y1, top in BOXES:
            if x0 - 0.8 <= p.x <= x1 + 0.8 and y0 - 0.8 <= p.y <= y1 + 0.8 and bottom < top + 0.3:
                bad.append(("box", round(p.x, 1), round(p.y, 1), round(p.z, 1), round(top, 1)))
    print("CHECK track clearance problems:", len(bad), bad[:20])
    xs = [p.x for p in T.GEO]
    ys = [p.y for p in T.GEO]
    print("CHECK track bounds x %.1f..%.1f y %.1f..%.1f length %.0f" % (min(xs), max(xs), min(ys), max(ys), T.LENGTH))
    n = {k: 0 for k in ("PROP", "LIGHT", "BUILDING", "SIGN")}
    for m in nk._manifest:
        if m["kind"] in n:
            n[m["kind"]] += 1
    n["LIGHT"] = sum(1 for m in nk._manifest if m["kind"] == "LIGHT" and m["props"].get("radius", 14) >= 10)
    n["small lights"] = sum(1 for m in nk._manifest if m["kind"] == "LIGHT" and m["props"].get("radius", 14) < 10)
    print("CHECK counts", n, "blocks", len(BLOCKS), "signs", sorted(m["id"] for m in nk._manifest if m["kind"] == "SIGN"))


# near-duplicate materials folded into one shared name each (one draw call per name per cell; the material
# library (docs/materials/AUTHORING.md) varies the surface from world position, not from the name)
FOLD = {
    "circuit_steel_dark": "circuit_steel", "gate_steel_dark": "circuit_steel", "gate_steel": "circuit_steel",
    "circuit_truss": "circuit_steel", "steel_pink": "circuit_steel",
    "black": "iron", "plush_black": "iron", "circuit_speaker_black": "iron", "circuit_door_dark": "iron",
    "circuit_black_gloss": "circuit_gloss", "circuit_win_dark": "circuit_gloss", "circuit_crt_dead": "circuit_gloss",
    "circuit_wall_mauve": "circuit_wall", "circuit_brick_soot": "circuit_brick_slate",
    "stone_castle": "circuit_stone_band", "coaster_footing": "stone_gothic", "marble": "circuit_deck_plate",
    "marble_dark": "circuit_deck_plate", "wood_dark": "wood", "gate_timber": "wood", "gate_timber_dark": "wood",
    "gate_brass": "gold", "plush_pink": "velvet_pink", "roof_purple": "circuit_roof_tar", "rock": "rock_circuit",
    "circuit_window_rose": "circuit_window_magenta", "circuit_cafe_glow": "circuit_window_amber",
    "window_warm": "circuit_window_amber", "window_violet": "circuit_window_magenta",
    "circuit_lens_pink": "neon_pink", "circuit_lens_cyan": "neon_cyan", "circuit_lens_violet": "neon_violet",
    "circuit_lens_white": "bulb", "circuit_screen_dark": "circuit_gloss", "circuit_speaker_cone": "iron",
    "wisteria": "garden_circuit_blossom", "gate_rope": "velvet_red", "circuit_stage_skirt": "velvet_purple",
    "cloth_white": "candy_white", "circuit_poster_violet": "circuit_poster_red",
}
TREE_TRIS = [0]


def fold_materials():
    n0 = len({k[1] for k in nk._buckets})
    for key in list(nk._buckets):
        g, m, c = key
        t = FOLD.get(m)
        if not t or not (t in nk._custom or t in nk.PALETTE):     # (a target an asset no longer defines: leave it)
            continue
        b = nk._buckets.pop(key)
        d = nk._buckets.setdefault((g, t, c), {"v": [], "f": [], "s": []})
        n = len(d["v"])
        d["v"].extend(b["v"])
        d["f"].extend([[n + i for i in f] for f in b["f"]])
        d["s"].extend(b["s"])
    print("TREES tris", TREE_TRIS[0])
    print("MATERIALS folded", n0, "->", len({k[1] for k in nk._buckets}))


# ==================================================================================================== BUILD
ground_details()
structure()
track_plan()
buildings()
stack_hall()
gap_closer()
cellar_front()
coaster()
CAP = nk.capture("legacy/build_circuit.py")
car_take(CAP)
station()
hub_gate_apron()
smugglers_gate()
legacy_pieces()
stage()
bolt_building()
WINGS = wings_wall()
ramp_dressing()
east_cliff()
yard_steel()
big_signs()
stamp_and_mascot()
nooks(WINGS)
garlands()
lamp_posts()
print("BANNERS", banners())
dressing()
MOUTH_GAP = (P["cliff_bulge"][1] - 1.0, P["cliff_bulge"][1] + P["portal_n"]["wall_gap"])   # the cliff closes the land here
# pier=False: the Smuggler's gate is the only opening in this land's rim and brings its own piers, lights and
# colliders; nk.rim's piers stood inside them, their gilt caps (1.6 m wide) exactly in the plane of the gate's wall face
nk.rim(P["wall_cap"], skip=[(99.0, 101.0, MOUTH_GAP[0], MOUTH_GAP[1])], pier=False)
nk.collider_box(100.0, (MOUTH_GAP[0] + MOUTH_GAP[1]) / 2, 0.8, MOUTH_GAP[1] - MOUTH_GAP[0] + 8.0, z0=YARD - 1, z1=YARD + 8)
wall_beading()
roof_lights()
yard_lamps()
yard_middle()
dead_backs()
stage_dress()
planters()
lighting()
lanes()
nk.reground()
checks()
fold_materials()
cp.clean_mesh()
import nkbake  # noqa: E402
nkbake.configure(refine_budget=P["bake_refine"])
nk.audit("circuit")
nk.export("circuit", preview=[
    ((HUB[2] + 6.5, HUB_Y, B + 1.8), (80, HUB_Y, B + 4)),                 # in the hub gate, down Beat Street to the stage
    ((SMUG[2] - 1.0, BY0 - 1.5, B + 1.6), (SMUG[2], BY1, B + 8)),         # Smuggler's Stair head, up the canyon
    ((GX0 + 2.0, BEAT[1] + 5.0, D8 + 1.8), (EX + 2, YWALL, D8 + 6)),       # on the west gallery
    ((STACK[1] - 3.0, STACK[3] - 2.0, D12 + 1.8), (LEDGE[0], P["high_wire_y"], D12 + 2)),   # the Stack's roof, the High Wire
    (((STAIR[0] + STAIR[1]) / 2, YWALL + 1.4, YARD + 1.8), (70, 80, 22)),  # the yard from the stair head
    ((LANDING[0] + 6.0, LANDING[2] + 6.0, TOP + 1.8), (80, 76, 18)),      # the landing toward the station
    ((67, 40, 140), (67, 40.1, 0)),                                        # plan
    ((69, -52, 108), (69, 40, 8)),                                         # the sheet's viewpoint
])
