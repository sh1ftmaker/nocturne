"""VELVET CIRCUIT (zone "circuit"): a neon arcade district on two levels, threaded by its own coaster.

  lower town  +2.4   Beat Gutter (the gate alley), Fenna's court with Puddle One, the Love Byte Cafe, lower Neon Row,
                     the Dead Pixel behind Cartridge Heart (DATE nook)
  gate, stair +3.0   the Coil Arch apron at the hub gate; the foot of Smuggler's Stair and Landing Three (DATE nook)
  upper town  +5.0   the boulevard to the Soundcheck stage, Afterparty Terrace and the head of Smuggler's Stair,
                     Claw Alley, the Brake Walk and the green room, upper Neon Row, the station, the Wings yard
  postern     +9.0   the landing at the Court's east postern, the cable bridge over the coaster to the Lift Catwalk

Heartbreaker Express (PATH "coaster") runs entirely inside x <= 100: out of the station under the cable bridge,
round the north wall, up the lift along the east wall, over the stage through the Broken Heart, down the
boulevard above the crowd, hard right over Fenna's court, up the whole of Neon Row on goalposts at eave height,
over the station and round the yard into the brakes.

Run: Blender -b --factory-startup --python-exit-code 1 -P build_circuit.py [-- --no-preview]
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
V = Vector
R = random.Random(26)
EAST, WEST, NORTH, SOUTH = PI / 2, -PI / 2, PI, 0.0   # yaw of something FACING that way

LOW, MID, UP, TOP = 2.4, 3.0, 5.0, 9.0
ROW_W, ROW_E, ROW_X = 54.5, 62.0, 58.2       # Neon Row between its house lines; the track above its middle
ST_X = 66.5                                    # the station track
BR_Y = 79.5                                    # the cable bridge
ISLE = (86.0, 94.5, 75.5, 83.5)                # the Lift Catwalk platform at the far end of the bridge

nk.begin("circuit")
import circuit_parts as cp  # noqa: E402  (after nk.begin: it registers the Circuit's materials)
from circuit_parts import GLOSS, STEEL, WALL, WALL2, SCR_B, SCR_P, PAVE, frame, line  # noqa: E402


# ================================================================ 1. GROUND
def height(x, y):
    if y >= 34:
        if x <= 53 and 68 <= y <= 83:
            return TOP                                   # the postern landing
        return UP
    if x >= 72:
        return UP                                        # Claw Alley and everything east of it
    if y > 8:                                            # between the boulevard and the Brake Walk
        if x > 62:
            return UP if (x >= 66 or y >= 30) else LOW   # the pocket under the coaster's turn stays low
        if 54 <= x <= 62 and y > 29:
            return LOW + (UP - LOW) * (y - 29) / 5.0     # the Row's stair
        if x <= 39 and y <= 19:
            return MID
        return LOW
    if y >= 0:                                           # the alley, the court, the boulevard
        if x > 62:
            return LOW + (UP - LOW) * min(1.0, (x - 62) / 5.0)   # the boulevard's stair
        return MID if x <= 39 else LOW
    if x >= 68:
        return UP                                        # Afterparty Terrace and the south-east
    if x >= 63 and y >= -9:
        return UP
    if y <= -16 or (x >= 62 and y <= -10):
        return MID                                       # the well of Smuggler's Stair, Landing Three
    if x <= 39 and y >= -12:
        return MID
    return LOW


STREETS = [(34, 49, 0, 8), (49, 62, -4.4, 12.9), (45, 49, 8, 12.9), (ROW_W, ROW_E, 12.2, 93.6), (62, 84.5, 0, 8),
           (62.9, 79.7, -12.3, 0), (62, 67.6, -22, -9), (55, 62, -22, -15.8), (72.1, 77.6, 8, 34), (62, 84.6, 34, 38.4),
           (44, 54.5, 67.4, 83.6), (47.2, 62.4, 83.4, 93.6), (34.5, 45.4, 19.3, 28.3), (45, 54.5, 21.3, 24.6),
           (62, 65.9, 8, 20.4), (62, 65.7, 48.8, 67.2), (ROW_W, 62.4, 67, 84)]


def street(x, y, pad=0.0):
    return any(a - pad <= x <= b + pad and c - pad <= y <= d + pad for a, b, c, d in STREETS)


def material(x, y):
    if street(x, y):
        return "cobble"
    if x > 62.3 and y > 38.3:
        return PAVE                                      # the coaster yard: wet black asphalt
    return "grass"


nk.terrain(height, material)


def ground_details():
    # Fenna's ring in the court, with the kick drum's rings round it
    nk.disc_on(55.5, 4.0, 3.2, "marble_dark", lift=0.04, seg=40, rings=2)
    nk.disc_on(55.5, 4.0, 3.3, "neon_pink", lift=0.05, inner=3.2, seg=40, rings=1)
    nk.disc_on(55.5, 4.0, 4.05, "neon_violet", lift=0.05, inner=3.97, seg=40, rings=1)
    # Puddle One at the mouth of the Row, and two more where the asphalt was cut to hold them
    for (x, y, r, sq) in ((57.6, 10.4, 1.7, 0.7), (59.3, 8.9, 0.9, 1.0), (44.5, 2.6, 1.1, 0.6), (58.6, 45.5, 1.5, 0.55),
                          (74.4, 28.5, 1.0, 0.7), (70.5, 2.4, 1.3, 0.6)):
        z = nk.ground(x, y) + 0.045
        pts = [(x + r * (1 + 0.18 * math.sin(3 * a + x)) * math.cos(a), y + r * sq * (1 + 0.15 * math.cos(2 * a)) * math.sin(a), z)
               for a in [k / 18 * TAU for k in range(18)]]
        nk.add(pts, [list(range(18))], cp.PUDDLE)
    # pink kerb lines: the alley, the boulevard, the Row
    for y in (0.9, 7.1):
        nk.road_on([(40.6, y), (48.8, y)], 0.12, "neon_pink", lift=0.05)
        nk.road_on([(67.4, y), (84.0, y)], 0.12, "neon_pink", lift=0.05)
    for x in (ROW_W + 1.55, ROW_E - 1.55):
        nk.road_on([(x, 12.6), (x, 28.8)], 0.1, "neon_violet", lift=0.05)
        nk.road_on([(x, 34.3), (x, 66.5)], 0.1, "neon_violet", lift=0.05)
    # chevrons up the boulevard to the stage
    for i in range(6):
        cx = 69.5 + i * 2.6
        for s in (-1, 1):
            nk.box((1.5, 0.12, 0.015), (cx, 4 + s * 0.52, UP + 0.05), "neon_cyan" if i % 2 else "neon_violet", yaw=-s * 0.75)
    # Downbeat Asphalt: the arrows are already the game
    for k, (dx, dy, yw) in enumerate(((0, 0, 0), (1.5, 0.9, PI / 2), (1.5, -0.9, -PI / 2), (3.0, 0, PI))):
        F = frame((72.4 + dx, -5.6 + dy, UP + 0.05), yw)
        nk.add([F(-0.35, -0.45), F(0.35, -0.45), F(0.35, 0.1), F(0.7, 0.1), F(0, 0.75), F(-0.7, 0.1), F(-0.35, 0.1)],
               [[0, 1, 2, 3, 4, 5, 6]], "neon_pink" if k % 2 == 0 else "neon_cyan")
    # Beat Gutter: the grate in the alley that pulses with the kick, and the two pairs of worn soles on it
    nk.box((1.3, 3.0, 0.05), (43.4, 5.2, LOW + 0.02), "black")
    for k in range(9):
        nk.box((1.34, 0.07, 0.04), (43.4, 3.9 + k * 0.33, LOW + 0.05), "iron")
    nk.box((1.1, 2.8, 0.02), (43.4, 5.2, LOW + 0.035), "neon_pink")
    for sx in (-0.3, 0.3):
        for sy in (-0.14, 0.14):
            nk.cyl(0.07, 0.012, (43.4 + sx + 0.02, 5.2 + sy, LOW + 0.09), "chrome", seg=8)
    # station platform, the landing and the wings yard get darker paving
    nk.pave([(62.3, 49), (65.6, 49), (65.6, 67), (62.3, 67)], "marble_dark", lift=0.04)
    for y in range(50, 67, 2):
        nk.box((0.3, 1.0, 0.02), (65.25, y + 0.3, UP + 0.045), "neon_gold")
    nk.pave([(48, 68.5), (52.6, 68.5), (52.6, 82.6), (48, 82.6)], "marble_dark", lift=0.04)


# ================================================================ 2. WALLS, STAIRS, RAILS
def retain(pts, z_lo, z_hi, mat=WALL, thick=1.0, cap="chrome", glow=None, z_hi2=None, block_top=False):
    """A retaining wall on 2D points between two levels. Its collider stops the people below; whoever stands
    on top is stopped by the rail built on it (rail2) unless block_top."""
    for a, b in zip(pts, pts[1:]):
        t0, t1 = z_hi, (z_hi if z_hi2 is None else z_hi2)
        nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), thick, z_lo - 0.7, z_lo - 0.7, t0, t1, mat)
        if cap:
            nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), thick + 0.14, t0, t1, t0 + 0.09, t1 + 0.09, cap)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        yaw = math.atan2(b[0] - a[0], -(b[1] - a[1])) + PI / 2
        top = max(t0, t1)
        nk.collider_box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L + thick * 0.5, thick, yaw, z0=z_lo - 1.0,
                        z1=top + (2.2 if block_top else -0.12))
        if glow:
            d = V((b[0] - a[0], b[1] - a[1], 0)).normalized()
            n = V((-d.y, d.x, 0)) * (thick / 2 + 0.03)
            for sgn in (-1, 1):
                p, q = V((a[0], a[1], 0)) + n * sgn, V((b[0], b[1], 0)) + n * sgn
                nk.tube([(p.x, p.y, t0 - 0.25), (q.x, q.y, t1 - 0.25)], 0.035, glow, sides=4)
        if top - z_lo >= 3.0 and L >= 2:
            nk.occluder(a, b, z_lo - 0.5, min(t0, t1))


def rail2(pts, z=None, collide=True, glow="neon_pink"):
    """The Circuit's doubled rail: a chrome bar at a guest's hip (1.0), a leather rest at her shoulder (1.7)."""
    P = [V(p) if len(p) == 3 else V((p[0], p[1], z if z is not None else nk.ground(p[0], p[1]))) for p in pts]
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        n = max(1, int(round(L / 1.7)))
        for k in range(n + 1):
            c = a.lerp(b, k / n)
            nk.box((0.09, 0.09, 1.72), c, STEEL)
        up = V((0, 0, 1))
        nk.tube([a + up * 1.0, b + up * 1.0], 0.045, "chrome", sides=5)
        nk.tube([a + up * 1.72, b + up * 1.72], 0.065, "black", sides=6)
        nk.tube([a + up * 0.5, b + up * 0.5], 0.025, glow, sides=4)
        if collide:
            yaw = math.atan2(b.x - a.x, -(b.y - a.y)) + PI / 2
            nk.collider_box((a.x + b.x) / 2, (a.y + b.y) / 2, math.hypot(b.x - a.x, b.y - a.y) + 0.2, 0.3, yaw,
                            z0=min(a.z, b.z) - 0.6, z1=max(a.z, b.z) + 2.4)


def fence(pts, z=None, h=1.15, glow="neon_violet"):
    """The yard fence: iron posts and one neon rail. Walkers stay on their side of it."""
    P = [V((p[0], p[1], z if z is not None else nk.ground(p[0], p[1]))) for p in pts]
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        n = max(1, int(L / 2.0))
        for k in range(n + 1):
            nk.cyl(0.05, h, a.lerp(b, k / n), "iron", seg=6)
        nk.tube([a + V((0, 0, h)), b + V((0, 0, h))], 0.05, glow, sides=4)
        nk.tube([a + V((0, 0, h * 0.52)), b + V((0, 0, h * 0.52))], 0.03, "iron", sides=4)
        yaw = math.atan2(b.x - a.x, -(b.y - a.y)) + PI / 2
        nk.collider_box((a.x + b.x) / 2, (a.y + b.y) / 2, L + 0.2, 0.25, yaw, z0=min(a.z, b.z) - 0.8, z1=max(a.z, b.z) + 2.6)


def tall_wall(a, b, z, h, mat=GLOSS, glow=("neon_pink", "neon_violet"), thick=0.5, ribs=2.0):
    """A dark party wall with neon ribs: closes a gap between houses, backs a nook."""
    nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), thick, z - 0.7, z - 0.7, z + h, z + h, mat)
    nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), thick + 0.14, z + h, z + h, z + h + 0.1, z + h + 0.1, "chrome")
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    yaw = math.atan2(b[0] - a[0], -(b[1] - a[1])) + PI / 2
    nk.collider_box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L + thick, thick, yaw, z0=z - 1.0, z1=z + h + 0.4)
    d = V((b[0] - a[0], b[1] - a[1], 0)).normalized()
    n = V((-d.y, d.x, 0)) * (thick / 2 + 0.03)
    if ribs:
        k = max(1, int(L / ribs))
        for j in range(k + 1):
            p = V((a[0], a[1], 0)).lerp(V((b[0], b[1], 0)), j / k)
            for sgn in (-1, 1):
                q = p + n * sgn
                nk.tube([(q.x, q.y, z + 0.15), (q.x, q.y, z + h - 0.1)], 0.035, glow[j % 2], sides=4)
    if h >= 3.0:
        nk.occluder(a, b, z - 0.5, z + h)


def structure():
    # --- the gate: four steps down from the apron into Beat Gutter
    nk.stairs((40.25, 4, LOW), (39.0, 4, MID), 8.0, "plaza_stone", side=GLOSS)
    # --- the boulevard's stair from the court up to the stage
    nk.stairs((62.0, 4, LOW), (67.0, 4, UP), 8.0, "plaza_stone", side=GLOSS)
    for k in range(1, 4):                                   # three neon risers
        x = 62.0 + k * 1.25
        nk.box((0.04, 7.8, 0.05), (x - 0.02, 4, LOW + (UP - LOW) * (x - 62) / 5.0 - 0.06), "neon_pink")
    nk._wall_seg((62.0, 8.25, 0), (65.75, 8.25, 0), 0.5, LOW - 0.7, LOW - 0.7, LOW + 1.1, LOW + 0.52 * 3.75 + 1.1, GLOSS)
    nk.tube([(62.0, 8.25, LOW + 1.15), (65.75, 8.25, LOW + 0.52 * 3.75 + 1.15)], 0.05, "neon_pink", sides=4)
    nk.collider_box(63.9, 8.25, 3.9, 0.5, 0, z0=LOW - 1, z1=UP + 1.6)
    # the terrace's edge over the court and over the stair
    retain([(62.5, -9.0), (62.5, -0.5), (67.0, -0.5)], LOW, UP, glow="neon_violet")
    rail2([(62.75, -4.0), (62.75, -0.75), (66.9, -0.75)], UP)
    # the pocket's kerb under the flank of the house
    nk.box((0.7, 11.8, 0.9), (65.42, 14.3, LOW - 0.1), GLOSS)
    nk.box((0.74, 11.84, 0.06), (65.42, 14.3, LOW + 0.8), "neon_violet")
    nk.collider_box(65.42, 14.3, 0.8, 11.9, z0=LOW - 1, z1=UP + 1)
    # --- the Row's stair
    nk.stairs((58.25, 29.0, LOW), (58.25, 34.0, UP), 7.5, "plaza_stone", side=GLOSS)
    for k in range(1, 4):
        y = 29.0 + k * 1.25
        nk.box((7.3, 0.04, 0.05), (58.25, y - 0.02, LOW + (UP - LOW) * (y - 29) / 5.0 - 0.06), "neon_violet")
    tall_wall((54.35, 29.3), (54.35, 34.55), LOW, 6.6)
    retain([(62.15, 29.45), (62.15, 34.0)], LOW, UP + 0.9, block_top=True, glow="neon_pink")
    # --- Smuggler's Stair: three flights and three landings from the terrace down to the lagoon gate
    for head, foot, zh in ((-9.0, -10.4, UP), (-12.0, -13.4, UP - 2 / 3), (-15.0, -16.4, UP - 4 / 3)):
        nk.stairs((64.7, foot, zh - 2 / 3), (64.7, head, zh), 4.8, "plaza_stone", side=GLOSS)
        nk.box((4.6, 0.04, 0.05), (64.7, head - 0.02, zh - 0.07), cp.TEAL)
    for y0, y1, z in ((-12.0, -10.4, UP - 2 / 3), (-15.0, -13.4, UP - 4 / 3)):
        nk.deck([(62.3, y0), (67.1, y0), (67.1, y1), (62.3, y1)], z, "plaza_stone", to_ground=True, side=GLOSS)
    retain([(62.15, -9.0), (62.15, -15.8)], MID, UP + 1.1, thick=0.5, block_top=True, glow=cp.TEAL)
    retain([(67.5, -8.8), (67.5, -12.3)], MID, UP, glow=cp.TEAL, block_top=True)
    rail2([(67.95, -8.9), (67.95, -12.45)], UP, glow=cp.TEAL)
    retain([(67.5, -12.3), (67.5, -21.5)], MID, UP + 1.1, block_top=True, glow=cp.TEAL)
    # --- Landing Three's walls
    tall_wall((55.0, -15.75), (61.9, -15.75), MID, 4.4, glow=(cp.TEAL, "neon_pink"))
    tall_wall((55.0, -15.75), (55.0, -21.6), MID, 4.4, glow=(cp.TEAL, "neon_pink"))
    # --- the Dead Pixel: its north wall (the dead screen hangs on it) and a liner on the hub's wall
    tall_wall((34.6, 28.3), (45.35, 28.3), LOW, 6.0, glow=("neon_violet", "neon_violet"), ribs=0)
    tall_wall((34.55, 19.2), (34.55, 28.3), LOW, 6.0, ribs=0)
    tall_wall((34.55, 28.3), (34.55, 39.7), LOW, 9.0, ribs=0)            # the hub's wall is open here: close our side
    # slits between houses that a walker could squeeze through
    for a, b, z in (((77.75, 19.3), (77.75, 20.8), UP), ((44.85, 13.0), (45.6, 13.0), LOW), ((44.4, 64.3), (45.5, 64.3), UP),
                    ((44.4, 34.4), (45.7, 34.4), UP)):
        tall_wall(a, b, z, 7.0, ribs=0)
    # --- the postern landing (+9) over the Row (+5)
    retain([(53.5, 67.5), (53.5, 83.5)], UP, TOP, glow="neon_pink")
    retain([(44.4, 67.5), (53.5, 67.5)], UP, TOP)
    retain([(44.4, 83.5), (48.4, 83.5)], UP, TOP)
    retain([(52.6, 83.5), (53.5, 83.5)], UP, TOP)
    rail2([(53.2, 68.0), (53.2, BR_Y - 1.6)], TOP)
    rail2([(53.2, BR_Y + 1.6), (53.2, 83.2), (52.65, 83.2)], TOP)
    rail2([(44.6, 83.2), (48.35, 83.2)], TOP)
    rail2([(44.5, 67.85), (53.2, 67.85)], TOP)
    nk.stairs((50.5, 90.7, UP), (50.5, 83.0, TOP), 4.0, "plaza_stone", side=GLOSS, cheek=GLOSS, cheek_h=1.0)
    for k in range(1, 6):
        y = 90.7 - k * 1.28
        nk.box((3.9, 0.04, 0.05), (50.5, y, UP + 4.0 * (90.7 - y) / 7.7 - 0.06), "neon_pink" if k % 2 else "neon_cyan")
    # the bank of the Court's wall behind the wings yard
    tall_wall((47.3, 83.9), (47.3, 93.5), UP, 6.4, glow=("neon_cyan", "neon_violet"))
    # --- Claw Alley's east side north of the last house; the end of the boulevard beside the stage
    tall_wall((77.75, 25.35), (77.75, 34.0), UP, 5.6)
    tall_wall((83.5, 8.7), (84.6, 8.7), UP, 7.0, ribs=0)
    tall_wall((78.5, -12.3), (80.6, -12.3), UP, 4.0, ribs=0)
    tall_wall((80.55, -12.3), (80.55, -10.2), UP, 4.0, ribs=0)
    # --- yard fences
    fence([(62.3, 38.4), (62.3, 49.0)], UP)
    fence([(62.3, 67.0), (62.3, 93.5)], UP)
    fence([(62.3, 38.4), (77.5, 38.4)], UP)
    # planted bed between the Row's stair and the Brake Walk
    for a, b in (((62.6, 33.95), (72.1, 33.95)), ((72.1, 29.6), (72.1, 33.95))):
        nk.wall([a, b], 0.7, GLOSS, 0.4, cap="neon_violet", z=UP)


# ================================================================ 3. BUILDINGS
# wall planes measured from the models: half width of the walls, y of the front wall, height of the eave
WALLP = {"townhouse_blue": (2.64, -4.33, 12.3), "townhouse_rose": (1.79, -3.33, 11.9), "townhouse_mint": (1.99, -3.08, 9.1),
         "townhouse_cream": (2.49, -4.12, 10.3), "hotel_inn": (5.95, -3.47, 10.9), "shop_tailor_harlequin": (3.1, -3.8, 10.0)}
HOUSES = {}   # key -> (model, x, y, yaw, scale, floor)


def house(key, name, x, y, yaw, z, scale=1.0, neon=None, blade=None):
    floor = nk.lt(name, x, y, yaw, scale, z=z, plinth=GLOSS)
    HOUSES[key] = (name, x, y, yaw, scale, floor)
    if neon and name in WALLP:
        hw, wy, eave = WALLP[name]
        F = frame((x, y, floor), yaw)
        c1, c2 = neon
        for sx in (-1, 1):
            line(F(sx * hw, wy - 0.07, 0.5), F(sx * hw, wy - 0.07, eave), 0.055, c1, 5)
            nk.sphere(0.12, F(sx * hw, wy - 0.07, eave + 0.08), c2, seg=8, rings=6)
        line(F(-hw, wy - 0.09, 4.9 if eave > 10.5 else 4.2), F(hw, wy - 0.09, 4.9 if eave > 10.5 else 4.2), 0.045, c2, 5)
        if blade:
            z = min(7.6, eave - 2.0)
            line(F(hw - 0.3, wy, z + 0.75), F(hw - 0.3, wy - 1.25, z + 0.75), 0.05, "iron", 4)
            bx = frame(tuple(F(hw - 0.3, wy - 0.8, 0)), yaw + PI / 2)
            if blade == "heart":
                cp.neon_heart(bx, 0, 0, z, 1.1, mat=c2, r=0.08)
            else:
                cp.bolt(bx, yaw + PI / 2, 0, 0, z, 0.62, c2)
    return floor


def buildings():
    P, Vi, C, G = "neon_pink", "neon_violet", "neon_cyan", "neon_gold"
    # Beat Gutter, north side (fronts on y = 8) and south side (fronts on y = 0)
    house("an_cream", "townhouse_cream", 37.385, 13.61, SOUTH, MID, neon=(P, Vi), blade="heart")
    house("an_mint", "townhouse_mint", 42.655, 12.61, SOUTH, LOW, neon=(C, P))
    house("as_rose", "townhouse_rose", 36.585, -4.86, NORTH, MID, neon=(Vi, P))
    house("as_blue", "townhouse_blue", 41.805, -5.86, NORTH, LOW, neon=(P, C), blade="bolt")
    house("as_rose2", "townhouse_rose", 47.025, -4.86, NORTH, LOW, neon=(C, Vi))
    # the court: Love Byte Cafe on the south side, Cartridge Heart on the corner of the Row
    house("love_byte", "cafe_gallery_default", 55.4, -9.925, NORTH, LOW)
    house("cartridge_heart", "warehouse_wharf", 49.9, 16.9, SOUTH, LOW, scale=0.8)
    # lower Neon Row
    house("lw_mint", "townhouse_mint", 49.89, 26.885, EAST, LOW, neon=(P, C), blade="heart")
    house("nb_blue", "townhouse_blue", 68.835, 14.26, SOUTH, UP, neon=(Vi, P), blade="heart")
    house("nb_rose", "townhouse_rose", 66.86, 22.485, WEST, LOW, neon=(C, P), blade="bolt")
    house("nb_mint", "townhouse_mint", 66.61, 27.055, WEST, LOW, neon=(P, Vi))
    # the boulevard and Claw Alley
    house("nc_cream", "townhouse_cream", 80.585, 14.01, SOUTH, UP, neon=(P, C), blade="bolt")
    house("nc_mint", "townhouse_mint", 82.11, 22.885, WEST, UP, neon=(Vi, C), blade="heart")
    house("se_rose", "townhouse_rose", 82.785, -5.36, NORTH, UP, neon=(Vi, P), blade="heart")
    # upper Neon Row, west side: Rask Wear, a rose house, the Inn, a mint house
    house("riot_wear", "shop_tailor_harlequin", 50.02, 38.13, EAST, UP)
    house("up_rose", "townhouse_rose", 49.64, 43.885, EAST, UP, neon=(C, P), blade="heart")
    house("up_inn", "hotel_inn", 49.455, 52.685, EAST, UP, neon=(P, Vi))
    house("up_mint", "townhouse_mint", 49.89, 61.685, EAST, UP, neon=(Vi, C), blade="bolt")


def lt_box(key, inset=True):
    """(x0, x1, y0, y1, top) of a house: its walls (inset) or its whole footprint."""
    name, x, y, yaw, sc, floor = HOUSES[key]
    w, d, h = nk.lt_size(name, sc)
    if inset and name in WALLP:
        w = WALLP[name][0] * 2 + 0.6
    if abs(math.sin(yaw)) > 0.7:
        w, d = d, w
    return x - w / 2, x + w / 2, y - d / 2, y + d / 2, floor + h


# ================================================================ 4. THE COASTER
CTRL = [
    (ST_X, 58, 5.9), (ST_X, 66, 5.9), (ST_X, 74, 6.2), (ST_X, 82, 6.6), (66.7, 88.5, 7.4),                   # out, under the bridge
    (68.7, 94.8, 8.3), (74, 97.0, 9.2), (81, 97.2, 8.9), (88, 97.0, 8.0), (94.6, 94.8, 7.5), (96.8, 89.5, 7.3),  # round the north wall
    (96.8, 84, 7.9), (96.8, 76, 10.6), (96.8, 66, 14.2), (96.8, 56, 17.9), (96.8, 46, 21.6), (96.8, 36, 25.3),    # the lift
    (96.8, 27, 28.6), (96.8, 20, 30.6), (96.8, 14.5, 31.3),
    (94.9, 5.9, 31.4), (90.3, 4.0, 31.0),                                                                        # the Break, through the heart
    (85.5, 4.0, 28.4), (81, 4.0, 22.4), (77, 4.0, 16.6), (73.5, 4.0, 13.0), (68.5, 4.1, 11.3),                    # the drop down the boulevard
    (63.8, 4.9, 10.9), (60.8, 6.9, 10.9), (58.9, 9.8, 11.0), (ROW_X, 13.5, 11.2),                                 # over Fenna's court
    (ROW_X, 22, 11.8), (ROW_X, 32, 12.4), (ROW_X, 44, 13.0), (ROW_X, 56, 13.3), (ROW_X, 64, 13.3),                # up Neon Row
    (60.5, 71.7, 13.0), (66.2, 74.0, 12.4), (74, 74.0, 10.2), (81, 73.9, 8.4),                                    # over the station's end
    (86.4, 71.9, 7.8), (88.5, 67, 7.4), (88.5, 58, 7.0), (88.5, 48.5, 6.8),                                       # round the yard
    (86.4, 42.6, 6.7), (81.5, 40.5, 6.6), (76, 40.5, 6.4), (68.84, 42.84, 6.1), (66.65, 46.94, 5.95),             # the brake run
    (ST_X, 50, 5.9),                                                                                             # and into the station
]
TRACK = None
SUPPORT_BOXES = [(62.3, 69.7, 47.5, 68.0), (ISLE[0] - 0.6, ISLE[1] + 0.4, ISLE[2] - 0.6, ISLE[3] + 0.6)]
YARD = [(62.9, 99.3, 38.9, 103.2), (94.3, 99.3, 16.0, 38.9)]
TOWERS = {"spin_halo_a": (77.0, 57.0), "spin_halo_b": (78.0, 89.0)}
GANTRY = {"w": [(90.3, -6.6), (90.3, 14.6)], "e": [(96.8, -6.6), (96.8, 17.2)], "z": 29.55}


def coaster():
    global TRACK
    T = TRACK = cp.Track(CTRL, flat=lambda p: (p.x < 67.5 and 50 < p.y < 80) or (p.x > 96 and 18 < p.y < 86))
    T.path_mark()
    T.steel(lift=lambda p, t: t.z > 0.2 and p.x > 96)

    def foot_ok(f):
        if not any(a <= f.x <= b and c <= f.y <= d for a, b, c, d in YARD):
            return False
        if any(a <= f.x <= b and c <= f.y <= d for a, b, c, d in SUPPORT_BOXES):
            return False
        return all(math.hypot(f.x - tx, f.y - ty) > 3.2 for tx, ty in TOWERS.values())

    # explicit steel where the track runs over streets
    done = []   # indices already carried

    def at(x, y):
        i = T.nearest(x, y)
        done.append(i)
        return i

    n = 0
    # goalposts along Neon Row: their feet stand between the doors
    for y, yw_, ye in ((15.6, 15.6, 15.6), (20.4, 20.4, 20.4), (29.5, 29.5, 29.5), (34.6, 34.6, 34.6), (41.6, 41.6, 41.6),
                       (46.1, 46.1, 46.1), (54.6, 54.6, 54.6), (60.4, 59.4, 61.45), (65.4, 65.4, 65.4)):
        i = at(ROW_X, y)
        T.portal(i, (ROW_W + 0.5, yw_, nk.ground(ROW_W + 0.5, yw_)), (ROW_E - 0.5, ye, nk.ground(ROW_E - 0.5, ye)), n)
        n += 1
    for x in (63.9, 69.6, 75.2, 80.4):                                              # and over the boulevard
        i = at(x, 4.0)
        T.portal(i, (x, 0.25, nk.ground(x, 0.25)), (x, 7.75, nk.ground(x, 7.75)), n)
        n += 1
    i = at(59.9, 8.2)                                                              # the turn over the court
    T.bent(i, [(60.4, 9.2, LOW)], n)
    i = at(60.5, 71.7)                                                             # the turn over the station's end
    T.bent(i, [(62.9, 70.2, UP)], n)
    i = at(66.2, 74.0)
    T.bent(i, [(63.4, 74.6, UP), (69.6, 74.4, UP)], n)
    # everywhere else in the yard: posts and braced bents wherever the ground is free
    last = -99
    made = 0
    for i in range(T.N):
        p, tan, U, L = T.FR[i]
        if any(min((i - j) % T.N, (j - i) % T.N) < 9 for j in done) or i - last < 7:
            continue
        g = UP
        head = p - U * 0.95
        if head.z - g < 0.7 or (p.y < 16.5 and p.x > 84) or p.x < 62.5 or p.y < 30 and p.x < 94:
            continue
        side = V((-tan.y, tan.x, 0)).normalized()
        tall = head.z - g > 3.4
        spread = min(2.25, 0.5 + (head.z - g) * 0.11)
        cands = [[V((head.x, head.y, g)) + side * s * spread for s in (-1, 1)]] if tall else []
        cands.append([V((head.x, head.y, g))])
        for feet in cands:
            if all(foot_ok(f) and T.clear_of_track(f, head, i) for f in feet):
                T.bent(i, feet, made)
                made += 1
                last = i
                break
    print("COASTER auto supports", made)

    # --- the gantry over the stage: four masts and a ring of beams that carry the Break and hang the Broken Heart
    gz = GANTRY["z"]
    sky = nk.sky()
    for (x, y) in GANTRY["w"] + GANTRY["e"]:
        cp.lattice((x, y, UP), (x, y, gz + 0.45), 0.75, STEEL, 0.1, neon="neon_violet", group=sky)
        nk.cyl(1.2, 0.5, (x, y, UP), "iron", seg=8, smooth=False)
        nk.collider_circle(x, y, 1.15, z0=UP - 1, z1=UP + 5)
    (w0, w1), (e0, e1) = GANTRY["w"], GANTRY["e"]
    for a, b in ((w0, w1), (e0, e1), (w0, e0), (w1, e1), ((96.8, 10.5), (90.3, 4.0))):
        cp.lattice((a[0], a[1], gz), (b[0], b[1], gz), 0.45, STEEL, 0.08, neon="neon_pink", group=sky)
    for x, y in ((96.8, 14.5), (96.8, 8.5), (95.3, 6.6), (92.6, 4.5), (90.3, 4.0)):       # saddles under the rails
        i = T.nearest(x, y, 31)
        p, tan, U, L = T.FR[i]
        head = p - U * 0.95
        line((head.x, head.y, gz + 0.4), head, 0.14, STEEL, 5)
    F = frame((90.3 - 0.55, 4.0, 0), WEST)
    cp.broken_heart(F, 0, 0, 23.6, 11.0, r=0.3, gap=0.45, group=sky, n=64, sides=6)
    cp.broken_heart(F, 0, -0.25, 23.6, 9.9, r=0.12, gap=0.45, mats=("neon_violet", "neon_pink"), group=sky, n=48)
    for y in (-0.6, 8.6):                                                               # it hangs on two cables
        nk.tube([(89.75, y, gz - 0.4), (89.75, y, 27.2)], 0.04, "chrome", sides=4, group=sky)
    nk.light((87.5, 4, 24), "#ff2e9e", 2.2, 34)
    nk.emitter("sparkle", (89, 4, 24), radius=7)

    # --- low fences beside the brake run and the outbound track where people stand near them
    car_take()


def car_take():
    """The train itself is the legacy model: coaster.js clones DYN coaster_car along the PATH."""
    p0 = TRACK.PATH[0]
    CAP.take((94.0, 44.0, 0.6), (p0.x - 94.0, p0.y - 44.0, p0.z - 0.8), geometry=False, kinds=("DYN",), colliders=False)


def station():
    """Heartbreaker Express: the platform on the Row's east side, under its own canopy."""
    yw = WEST
    F = frame((62.35, 58.0, UP), yw)                # local +x = south, -y = west (out into the Row)
    for s in (-1, 1):
        cp.lbox(F, yw, (5.2, 0.5, 4.3), s * 6.4, 0, 0, WALL)
        cp.lbox(F, yw, (5.4, 0.7, 0.22), s * 6.4, 0, 4.3, "chrome")
        for k in range(3):
            x = s * (4.8 + k * 1.6)
            cp.lbox(F, yw, (1.15, 0.08, 2.3), x, -0.28, 1.0, SCR_B if k % 2 else SCR_P)
            cp.rect_outline(F, x - 0.65, x + 0.65, 0.92, 3.4, -0.34, "neon_violet" if k % 2 else "neon_pink", 0.045)
        q = F(s * 6.4, 0)
        nk.collider_box(q.x, q.y, 0.6, 5.3, z0=UP - 1, z1=UP + 5)
        cp.lbox(F, yw, (0.85, 0.9, 6.2), s * 3.45, 0, 0, STEEL, bevel=0.12)
        for z in (1.2, 2.6, 4.0):
            cp.lbox(F, yw, (0.95, 1.0, 0.14), s * 3.45, 0, z, "neon_pink")
        line(F(s * 3.45, -0.52, 0.3), F(s * 3.45, -0.52, 5.9), 0.07, "neon_cyan")
        q = F(s * 3.45, 0)
        nk.collider_circle(q.x, q.y, 0.6, z0=UP - 1, z1=UP + 5)
    cp.crown_board(F, yw, 9.4, 2.2, 4.9, -0.2, 1.0, GLOSS, "neon_pink")
    nk.sign("HEARTBREAKER EXPRESS", tuple(F(0, -0.55, 6.25)), yw, 8.0, 1.6, style="neon_pink")
    cp.lbox(F, yw, (5.6, 0.2, 0.6), 0, -0.2, 4.15, "black")
    cp.rect_outline(F, -2.8, 2.8, 4.15, 4.75, -0.34, "neon_cyan", 0.04)
    nk.sign("COASTER ENTRANCE", tuple(F(0, -0.48, 4.45)), yw, 5.2, 0.55, style="neon_cyan")
    # canopy: pillars, ribs, roof
    X0, X1 = 62.9, 68.5
    for yy in (49.6, 55.2, 60.8, 66.4):
        for xx in (X0, X1):
            nk.cyl(0.14, 4.4, (xx, yy, UP), "chrome", seg=10)
            nk.cyl(0.22, 0.12, (xx, yy, UP + 1.2), "neon_violet", seg=10)
        rib = [(X0 + (X1 - X0) * k / 12, yy, UP + 4.4 + 1.3 * math.sin(PI * k / 12)) for k in range(13)]
        nk.tube(rib, 0.12, "neon_pink" if yy in (49.6, 66.4) else STEEL, sides=6)
    for k in range(12):
        x0, x1 = X0 + (X1 - X0) * k / 12, X0 + (X1 - X0) * (k + 1) / 12
        z0, z1 = UP + 4.55 + 1.3 * math.sin(PI * k / 12), UP + 4.55 + 1.3 * math.sin(PI * (k + 1) / 12)
        nk.quad((x0, 49.2, z0), (x1, 49.2, z1), (x1, 66.8, z1), (x0, 66.8, z0), "roof_purple" if k % 4 else GLOSS)
    for xx in (X0, 65.7, X1):
        z = UP + 4.35 + 1.3 * math.sin(PI * (xx - X0) / (X1 - X0))
        line((xx, 49.2, z), (xx, 66.8, z), 0.07, "neon_violet" if xx != 65.7 else "neon_pink")
    nk.bulbs([(64.2, 49.6, UP + 5.2), (64.2, 66.4, UP + 5.2)], spacing=1.0, r=0.07)
    # back wall with the departure boards, beyond the track
    nk.box((0.35, 18, 3.6), (68.85, 58, UP), WALL2)
    for k, yy in enumerate((52.2, 58, 63.8)):
        nk.box((0.1, 4.2, 1.8), (68.62, yy, UP + 1.2), SCR_P if k == 1 else SCR_B)
        nk.box((0.14, 4.5, 0.12), (68.6, yy, UP + 3.05), "neon_cyan")
        nk.box((0.14, 4.5, 0.12), (68.6, yy, UP + 1.05), "neon_pink")
    nk.sign("HEARTBREAKER: HOLD ON TILL THE PUNCHLINE.", (68.55, 58, UP + 3.5), yw, 9, 0.55, style="neon_pink")
    # the platform's ends and the boarding fence along the track
    for yy in (49.0, 67.0):
        nk.box((3.0, 0.3, 1.1), (63.8, yy, UP), WALL)
        nk.box((3.0, 0.36, 0.08), (63.8, yy, UP + 1.1), "neon_pink")
        nk.collider_box(64.0, yy, 3.6, 0.4, z0=UP - 1, z1=UP + 3)
    for y0, y1 in ((49.2, 56.0), (58.0, 66.8)):
        n = int((y1 - y0) / 1.5) + 1
        for k in range(n + 1):
            nk.cyl(0.05, 1.0, (65.55, y0 + (y1 - y0) * k / n, UP), "chrome", seg=8)
        line((65.55, y0, UP + 1.0), (65.55, y1, UP + 1.0), 0.05, "chrome")
        line((65.55, y0, UP + 0.55), (65.55, y1, UP + 0.55), 0.035, "neon_pink", 4)
    nk.collider_box(65.6, 58.0, 0.2, 18.0, z0=UP - 1, z1=UP + 3)
    for yy in (56.0, 58.0):
        nk.cyl(0.09, 1.5, (65.55, yy, UP), "chrome", seg=8)
        nk.sphere(0.17, (65.55, yy, UP + 1.65), "bulb", seg=8, rings=6)
    nk.mark("RIDE", "coaster", (64.5, 57.0, UP), PI / 2, name="Heartbreaker Express")
    nk.sign("Snug enough to cause gossip?", (65.45, 60.4, UP + 1.6), yw, 2.6, 0.5, style="chalk")
    cp.board("The track only pretends to leave.", (62.62, 51.6, UP + 2.2), EAST, 3.2, 0.42, style="neon_cyan", accent="neon_gold")
    nk.put("rope_post", 63.2, 55.5, 0, solid=False)
    nk.put("rope_post", 63.2, 60.5, 0, solid=False)
    nk.light((64.6, 58, UP + 4.0), "#ff4fb4", 1.4, 15)
    nk.emitter("sparkle", (65, 58, UP + 4.5), radius=4)


# ================================================================ 5. THE CABLE BRIDGE AND THE LIFT CATWALK
def bridge():
    x0, x1, w = 53.0, ISLE[0], 3.0
    L = x1 - x0

    def top(t):
        return TOP + 0.55 * math.sin(PI * t)

    n = 16
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        a, b = x0 + L * t0, x0 + L * t1
        nk.walk([(a, BR_Y - w / 2, top(t0)), (a, BR_Y + w / 2, top(t0)), (b, BR_Y + w / 2, top(t1)), (b, BR_Y - w / 2, top(t1))])
    m = int(L / 0.36)
    for k in range(m + 1):                                   # the grate: you see the track through it
        t = k / m
        nk.box((0.24, w, 0.06), (x0 + L * t, BR_Y, top(t) - 0.06), "iron" if k % 6 else "chrome")
    for sy in (-1, 1):
        y = BR_Y + sy * (w / 2 + 0.04)
        edge = [(x0 + L * k / 32, y, top(k / 32) - 0.12) for k in range(33)]
        nk.tube(edge, 0.09, STEEL, sides=5)
        nk.tube([(p[0], p[1], p[2] + 1.12) for p in edge], 0.045, "chrome", sides=5)          # the guest's rail
        nk.tube([(p[0], p[1], p[2] + 1.84) for p in edge], 0.065, "black", sides=6)        # the mitten-rest
        nk.tube([(p[0], p[1], p[2] + 0.62) for p in edge], 0.02, "neon_pink", sides=4)
        nk.collider_box(x0 + L / 2, y, L + 0.4, 0.3, 0, z0=TOP - 0.7, z1=TOP + 3.2)
        # the main cable: anchor, mast, the long sag, mast, anchor
        m0, m1, mz = 63.2, 79.6, 18.6
        yc = BR_Y + sy * (w / 2 + 0.25)
        cab = [(x0 - 1.2, yc, TOP + 1.9), (m0, yc, mz)]
        for k in range(1, 24):
            t = k / 24
            x = m0 + (m1 - m0) * t
            tt = (x - x0) / L
            cab.append((x, yc, mz - (mz - top(tt) - 2.6) * 4 * t * (1 - t)))
        cab += [(m1, yc, mz), (x1 + 1.0, yc, TOP + 1.9)]
        nk.tube(cab, 0.07, STEEL, sides=6)
        nk.tube([(p[0], p[1], p[2] + 0.09) for p in cab], 0.025, "neon_pink" if sy < 0 else "neon_violet", sides=4)
        P = [V(p) for p in cab]
        for k in range(m // 4 + 1):                          # hangers
            x = x0 + L * k / (m // 4)
            for a, b in zip(P, P[1:]):
                if a.x <= x <= b.x and b.x > a.x:
                    zc = a.z + (b.z - a.z) * (x - a.x) / (b.x - a.x)
                    line((x, yc, zc), (x, y, top((x - x0) / L) - 0.1), 0.014, "chrome", 3)
                    break
        for mx in (m0, m1):                                  # the masts stand in the yard, clear of the Row
            cp.lattice((mx, BR_Y + sy * 2.35, UP), (mx, yc, mz + 0.4), 0.3, STEEL, 0.06, neon="neon_pink" if sy < 0 else "neon_cyan")
            nk.cyl(0.6, 0.4, (mx, BR_Y + sy * 2.35, UP), "iron", seg=8, smooth=False)
    for mx in (63.2, 79.6):
        line((mx, BR_Y - 1.75, 18.9), (mx, BR_Y + 1.75, 18.9), 0.1, STEEL, 5)
        cp.neon_heart(frame((mx, BR_Y, 0), WEST), 0, 0, 16.4, 1.7, mat="neon_pink", r=0.07)
        line((mx, BR_Y - 2.2, TOP - 0.5), (mx, BR_Y + 2.2, TOP - 0.5), 0.1, STEEL, 5)
    # anchors: one on the landing, one on the platform
    for ax in (x0 - 1.2, x1 + 1.0):
        for sy in (-1, 1):
            yc = BR_Y + sy * (w / 2 + 0.25)
            nk.box((0.4, 0.4, 1.9), (ax, yc, TOP), STEEL, bevel=0.06)
            nk.sphere(0.2, (ax, yc, TOP + 2.0), "neon_pink", seg=8, rings=6)
            nk.collider_circle(ax, yc, 0.3, z0=TOP - 1, z1=TOP + 3)
    nk.light((70, BR_Y, TOP + 3.2), "#38d8ff", 1.0, 16)
    # signs on the bridge
    cp.board("Front row is a confession.", (58.2, BR_Y - 1.72, TOP - 0.75), SOUTH, 5.0, 0.6, style="banner", accent="neon_pink")
    cp.board("Hum with it, or hold someone.", (71.4, BR_Y + 1.42, TOP + 1.6), SOUTH, 2.6, 0.3, style="neon_cyan", accent="neon_violet")

    # --- the Lift Catwalk: a steel platform beside the chain
    a, b, c, d = ISLE
    nk.deck([(a, c), (b, c), (b, d), (a, d)], TOP, cp.GLOSS, thick=0.28, side=STEEL)
    for k in range(9):
        nk.box((b - a - 0.3, 0.05, 0.012), ((a + b) / 2, c + 0.5 + k * 0.9, TOP + 0.005), "neon_violet" if k % 2 else "neon_pink")
    for (x, y) in ((a + 0.6, c + 0.6), (b - 0.6, c + 0.6), (b - 0.6, d - 0.6), (a + 0.6, d - 0.6)):
        cp.lattice((x, y, UP), (x, y, TOP - 0.28), 0.3, STEEL, 0.06, neon="neon_violet")
    rail2([(a + 0.1, BR_Y - 1.6, TOP), (a + 0.1, c + 0.1, TOP), (b - 0.1, c + 0.1, TOP), (b - 0.1, d - 0.1, TOP),
           (a + 0.1, d - 0.1, TOP), (a + 0.1, BR_Y + 1.6, TOP)])
    # road-case benches (rated for her), the goggle hook, the bridge mic and Ohm's schematic
    cp.road_case(92.6, 78.2, TOP, EAST, (2.3, 0.7, 0.5))
    cp.road_case(92.6, 81.4, TOP, EAST, (1.6, 0.7, 0.5), stripe="neon_cyan")
    nk.put("bench", 88.6, 82.6, SOUTH, ref=TOP)
    F = frame((90.3, 83.25, TOP), SOUTH)
    nk.box((3.4, 0.1, 1.5), F(0, 0, 0.9), "black", bevel=0.03)
    for k in range(7):                                       # the schematic etched along the rail: one bar left blank
        if k != 4:
            line(F(-1.4 + k * 0.45, -0.07, 1.2), F(-1.1 + k * 0.45, -0.07, 1.2 + (0.5 if k % 2 else 0.9)), 0.018, cp.CRT_G, 3)
            line(F(-1.1 + k * 0.45, -0.07, 1.2 + (0.5 if k % 2 else 0.9)), F(-0.95 + k * 0.45, -0.07, 1.2), 0.018, cp.CRT_G, 3)
    nk.sign("Ohm did the math. Fenna did volume.", tuple(F(0, -0.08, 2.18)), SOUTH, 3.1, 0.26, style="neon_cyan")
    nk.sign("Do not clap the rest bar.", tuple(F(0.6, -0.08, 1.08)), SOUTH, 1.7, 0.2, style="chalk")
    # the crest camera: a gantry aimed up the lift at the Broken Heart
    line((87.2, 76.3, TOP), (87.2, 76.3, TOP + 3.4), 0.07, STEEL, 5)
    nk.box((0.5, 0.7, 0.42), (87.2, 76.3, TOP + 3.3), "black", yaw=0.5, bevel=0.06)
    nk.cyl(0.14, 0.3, (87.35, 75.95, TOP + 3.5), "chrome", seg=10, rot=(PI / 2, 0, 0), yaw=0.5)
    cp.board("Hold what you mean.", (87.2, 76.05, TOP + 2.3), SOUTH, 1.8, 0.3, style="neon_pink", accent="neon_gold")
    nk.collider_circle(87.2, 76.3, 0.25, z0=TOP - 1, z1=TOP + 3)
    # the bent mic and its staff plate; the goggle hook
    nk.cyl(0.24, 0.04, (89.0, 76.6, TOP), "iron", seg=10)
    nk.tube([(89.0, 76.6, TOP), (89.0, 76.6, TOP + 1.0), (89.25, 76.6, TOP + 1.3)], 0.022, "chrome", sides=5)
    nk.sphere(0.07, (89.3, 76.6, TOP + 1.34), "neon_pink", seg=8, rings=6)
    nk.sign("Turn the venue down between songs.", (89.6, 75.72, TOP + 1.35), SOUTH, 1.9, 0.22, style="chalk")
    nk.cyl(0.02, 0.3, (93.6, 76.0, TOP + 1.6), "chrome", seg=5, rot=(0, PI / 2, 0))
    for dx in (-0.09, 0.09):
        nk.torus(0.08, 0.02, (93.5 + dx, 75.85, TOP + 1.45), "neon_cyan", seg=12, sides=4, rot=(PI / 2, 0, 0))
    nk.sign("If the goggles drop, listen.", (93.0, 75.72, TOP + 1.9), SOUTH, 1.7, 0.2, style="chalk")
    nk.light((90, BR_Y, TOP + 3.0), "#ff4fb4", 1.1, 13)
    nk.put("lamp", 86.8, 82.9, ref=TOP)


# ================================================================ 6. SET PIECES
CAP = None
KEEP = ("SIGN", "BILLBOARD", "LIGHT", "EMITTER", "DYN")


def take(region, old, new, yaw=0.0, dz=0.0, kinds=KEEP, **kw):
    """Transplant a legacy piece: `old` (a point of it) lands on `new` after turning by yaw."""
    if len(region) == 3:
        cx, cy = region[0], region[1]
    else:
        cx, cy = (region[0] + region[1]) / 2, (region[2] + region[3]) / 2
    c, s = math.cos(yaw), math.sin(yaw)
    rx, ry = c * (old[0] - cx) - s * (old[1] - cy), s * (old[0] - cx) + c * (old[1] - cy)
    return CAP.take(region, (new[0] - cx - rx, new[1] - cy - ry, dz), yaw=yaw, kinds=kinds, colliders=False, **kw)


def coil_arch():
    """The Coil Arch: the door off the Promise is a heart of coiled cable, cracked down the middle."""
    X, Y = 38.45, 4.0
    for s in (-1, 1):
        y = Y + s * 4.45
        nk.box((1.5, 1.5, 0.6), (X, y, MID - 0.05), GLOSS, bevel=0.12)
        nk.box((1.56, 1.56, 0.08), (X, y, MID + 0.55), "chrome")
        nk.box((0.9, 0.9, 9.4), (X, y, MID + 0.6), GLOSS)
        for dx in (-0.55, 0.55):
            for dy in (-0.55, 0.55):
                nk.box((0.16, 0.16, 9.8), (X + dx, y + dy, MID + 0.6), STEEL)
                line((X + dx * 1.22, y + dy * 1.22, MID + 0.7), (X + dx * 1.22, y + dy * 1.22, MID + 10.4), 0.045,
                     "neon_pink" if dx * s < 0 else "neon_violet")
        for k in range(7):
            for dx in (-0.46, 0.46):
                nk.box((0.04, 0.5, 0.6), (X + dx, y, MID + 1.3 + k * 1.2), cp.WIN if k % 3 else "window_violet")
        for z in (3.6, 7.2, 10.2):
            nk.box((1.42, 1.42, 0.18), (X, y, MID + z), "chrome")
            nk.box((1.5, 1.5, 0.06), (X, y, MID + z + 0.07), "neon_pink")
        nk.cyl(0.62, 1.9, (X, y, MID + 10.4), "roof_purple", seg=8, r2=0, smooth=False)
        nk.sphere(0.2, (X, y, MID + 12.45), "neon_pink", seg=8, rings=6)
        nk.collider_box(X, y, 1.5, 1.5, z0=MID - 1, z1=MID + 6)
    # the heart of coiled cable, in two halves
    F = frame((X, Y, 0), WEST)
    cz, s = MID + 8.0, 9.4
    for sgn, mat in ((-1, "neon_pink"), (1, "neon_violet")):
        half = [p for p in cp.heart_pts(sgn * 0.3, cz, s, 0.0, 72) if (p[0] - sgn * 0.3) * sgn >= -0.01]
        half.sort(key=lambda p: math.atan2(p[2] - cz, (p[0] - sgn * 0.3) * sgn))
        P = [V(p) for p in half]
        nk.tube([F(*p) for p in P], 0.1, mat, sides=6)
        coil, acc = [], 0.0
        for a, b in zip(P, P[1:]):
            d = b - a
            Ls = d.length
            t = d.normalized()
            nrm = V((t.z, 0, -t.x))
            k = max(2, int(Ls / 0.035))
            for j in range(k):
                u = j / k
                th = (acc + Ls * u) * TAU / 0.3
                coil.append(a + d * u + nrm * (0.24 * math.cos(th)) + V((0, 0.24 * math.sin(th), 0)))
            acc += Ls
        nk.tube([F(*p) for p in coil[::2]], 0.032, STEEL, sides=3)
    # the lintel with the land's name on both faces
    for yy, zz in ((Y, MID + 4.75),):
        nk.box((0.5, 8.0, 1.9), (X, yy, zz), "black", bevel=0.08)
        for dx in (-0.27, 0.27):
            Fb = frame((X + dx, yy, 0), WEST if dx < 0 else EAST)
            cp.rect_outline(Fb, -3.95, 3.95, zz + 0.05, zz + 1.85, 0, "neon_pink", 0.06)
    nk.sign("VELVET CIRCUIT", (X - 0.3, Y, MID + 5.85), WEST, 7.2, 1.25, style="neon_pink", sub="NOCTURNE")
    nk.sign("VELVET CIRCUIT", (X + 0.3, Y, MID + 5.85), EAST, 7.2, 1.25, style="neon_pink", sub="encore's running on star time")
    nk.sign("NEON UNDERQUOTES THE GAP. LOOK BOTH WAYS.", (X - 0.3, Y, MID + 4.98), WEST, 7.0, 0.36, style="neon_cyan")
    nk.sign("Dawn ends the vow. Play anyway.", (X + 0.3, Y, MID + 4.98), EAST, 6.4, 0.36, style="neon_cyan")
    # banners on the pylons, code cards at hand height
    cp.board("Bar, or mitten. Ask on the hill.", (X - 0.5, Y + 4.45, MID + 3.0), WEST, 0.9 * 1.5, 0.9, style="banner")
    cp.board("Leave warmer than this arch.", (X + 0.5, Y - 4.45, MID + 3.0), EAST, 1.35, 0.9, style="banner")
    nk.sign("A no here is worn as style.", (X - 0.47, Y - 4.45, MID + 1.55), WEST, 1.2, 0.3, style="chalk")
    nk.sign("Still? The arch wants an answer.", (X + 0.47, Y + 4.45, MID + 1.55), EAST, 1.2, 0.3, style="chalk")
    nk.light((X - 1.5, Y, MID + 6.5), "#ff4fb4", 1.7, 18)
    nk.emitter("sparkle", (X, Y, MID + 9), radius=5)
    nk.mark("PHOTO", "circuit_arch", (35.3, 4.0, MID), PI / 2, name="Velvet Circuit Gate")


def legacy_pieces():
    """The Circuit's own neon set pieces, re-seated on the new streets with their wording."""
    # Love Byte Cafe: the neon cat, the script sign, the counter and the menu, on the new gallery cafe
    take((79.6, 92.4, -30.2, -17.0), (86.0, -24.35), (55.4, -9.925), 0.0, LOW)
    nk.collider_box(55.4, -3.975, 3.4, 0.7, z0=LOW - 1, z1=LOW + 2.4)
    nk.collider_box(58.6, -3.68, 1.8, 0.3, z0=LOW - 1, z1=LOW + 2.4)
    nk.mark("STALL", "love_byte", (55.4, -2.9, LOW), NORTH, name="Love Byte Cafe")
    nk.mark("PHOTO", "circuit_lovebyte", (55.4, 8.7, LOW), 0.0, name="The Neon Cat")
    # Rask Wear (same way round as before) and Cartridge Heart (turned to face the court)
    take((67.9, 77.85, 30.9, 38.3), (72.6, 34.6), (50.02, 38.13), 0.0, UP)
    nk.mark("SHOP", "riot_wear", (55.6, 38.13, UP), EAST, name="Rask Wear")
    cartridge_heart()
    # Afterparty Noodles at the head of Smuggler's Stair, turned to face north across the terrace
    take((68.5, 76.4, 58.0, 68.85), (72.45, 63.5), (73.2, -15.9), PI / 2, UP)
    nk.box((10.6, 7.4, 1.6), (73.2, -15.9, UP - 1.55), GLOSS)
    nk.collider_box(73.3, -16.15, 10.9, 7.3, z0=UP - 1, z1=UP + 5)
    nk.mark("STALL", "noodles", (73.2, -11.3, UP), NORTH, name="Afterparty Noodles")
    cp.board("Till the gate, and kinder.", (69.2, -12.62, UP + 2.2), NORTH, 1.9, 0.3, style="neon_pink", accent="neon_gold")
    # Amp Sugar under the girder at the top of the Row, its back to the landing's wall
    take((102.3, 109.7, 12.8, 18.2), (106.0, 16.1), (56.55, 72.5), PI / 2, UP)
    nk.collider_box(56.6, 72.5, 3.6, 7.4, z0=UP - 1, z1=UP + 4)
    nk.mark("STALL", "amp_sugar", (59.6, 72.5, UP), EAST, name="Amp Sugar")
    nk.sign("Syrup is the point. Lean.", (58.62, 70.3, UP + 1.25), EAST, 1.3, 0.2, style="chalk")
    # Heart Claw: the four machines down the west side of Claw Alley
    take((101.0, 112.0, -14.6, -11.6), (106.5, -13.8), (73.0, 17.0), -PI / 2, UP)
    for y in (21.6, 18.7, 14.6, 12.5):
        nk.collider_box(73.0, y, 1.45, 1.6, z0=UP - 1, z1=UP + 3)
    nk.mark("GAME", "claw", (74.75, 18.7, UP), EAST, name="Heart Claw")
    cp.board("This claw cheats in plain sight.", (72.42, 16.65, UP + 3.4), EAST, 3.0, 0.36, style="neon_cyan", accent="neon_pink")
    # Downbeat on the terrace, its back to the house, the pads on the asphalt
    take((120.6, 127.0, -19.6, -14.4), (123.8, -19.0), (79.7, -5.6), PI / 2, UP)
    nk.collider_box(79.7, -5.6, 0.95, 6.0, z0=UP - 1, z1=UP + 4)
    nk.mark("GAME", "rhythm", (76.7, -5.6, UP), WEST, name="Downbeat")
    cp.board("Best two out of one.", (80.2, -1.4, UP + 2.5), WEST, 1.9, 0.4, style="neon_pink", accent="neon_cyan")
    # Soundcheck for One City: the stage closes the boulevard
    take((117.4, 128.6, -7.6, 11.6), (127.4, 2.0), (94.0, 4.0), 0.0, UP, zmin=0.03)
    nk.collider_box(89.5, 4.0, 10.6, 18.6, z0=UP - 1, z1=UP + 12)
    nk.mark("STAGE", "soundcheck", (86.8, 4.0, UP + 1.2), -PI / 2, name="Soundcheck for One City")
    nk.mark("SHOW", "soundcheck", (76.6, 4.0, UP), PI / 2, name="Soundcheck for One City")
    # the stack of cabinets she lifts you onto, at the lip of the stage
    for k, (y, z) in enumerate(((0.9, 0), (1.95, 0), (1.4, 1.0))):
        nk.box((1.0, 1.0, 1.0), (83.6, y, UP + z), "black", bevel=0.05)
        nk.torus(0.3, 0.05, (83.08, y, UP + z + 0.5), "neon_pink" if k % 2 else "neon_violet", seg=14, sides=4, rot=(0, PI / 2, 0))
    nk.collider_box(83.6, 1.4, 1.1, 2.2, z0=UP - 1, z1=UP + 2.4)
    nk.sign("Lift on three. Down on purpose.", (83.07, 1.4, UP + 1.5), WEST, 1.9, 0.26, style="chalk")
    # Signal Lost and its neon wings close the north end of the Row
    take((72.3, 89.7, 75.6, 86.4), (81.0, 76.0), (54.0, 93.6), 0.0, UP)
    nk.collider_box(54.0, 98.6, 17.2, 10.2, z0=UP - 1, z1=UP + 9)
    nk.occluder((45.8, 98.6), (62.2, 98.6), UP - 1, UP + 8.2)
    nk.mark("PHOTO", "circuit_wings", (54.0, 88.9, UP), PI, name="Neon Wings")
    nk.disc_on(54.0, 88.9, 0.9, "neon_pink", lift=0.05, inner=0.78, seg=28, rings=1)
    cp.board("No portrait without the yes.", (58.2, 93.42, UP + 1.75), SOUTH, 2.1, 0.3, style="neon_pink", accent="neon_cyan")
    cp.board("A mitten over a lens is law.", (58.2, 93.42, UP + 1.25), SOUTH, 2.1, 0.3, style="neon_cyan", accent="neon_pink")
    # screens: Indigo on the court's east wall, Violette beside her ride, the zone board over the stair, Fenna's board
    take((71.5, 72.6, -8.8, -4.0), (72.0, -6.4), (61.75, -2.25), 0.0, LOW)
    take((89.2, 90.1, 59.0, 64.0), (89.6, 61.5), (62.75, 43.9), 0.0, UP)
    take((70.0, 70.9, -17.1, -8.9), (70.4, -13.0), (62.3, -8.3), PI, UP)
    take((111.7, 115.5, 15.4, 16.2), (113.6, 15.8), (64.6, -1.05), PI, UP)
    nk.collider_box(62.6, -6.6, 0.5, 5.6, z0=UP - 0.6, z1=UP + 3.0)                     # the zone board is the terrace's rail there
    nk.collider_box(64.6, -1.05, 3.4, 0.4, z0=UP - 1, z1=UP + 4.4)
    Fb = frame((64.6, -1.25, UP), SOUTH)                                                # the live board's back, towards the terrace
    cp.rect_outline(Fb, -1.8, 1.8, 1.8, 4.2, -0.03, "neon_violet", 0.05)
    cp.neon_heart(Fb, -0.75, -0.04, 3.0, 1.25, mat="neon_pink", r=0.06)
    cp.bolt(Fb, SOUTH, 0.85, -0.04, 3.0, 0.85, "neon_cyan")
    take((71.4, 72.6, 16.3, 19.3), (72.0, 17.8), (46.6, 9.6), 0.0, LOW)                 # the totem of names
    nk.collider_circle(46.6, 9.6, 0.4, z0=LOW - 1, z1=LOW + 4)
    # skyline: the two halo towers in the yard and the heart beacon behind the terrace
    sky = nk.sky()
    take((141.0, -21.0, 4.5), (141.0, -21.0), TOWERS["spin_halo_a"], 0.0, UP, group_as=sky)
    take((158.0, 6.0, 3.5), (158.0, 6.0), TOWERS["spin_halo_b"], 0.0, UP, group_as=sky)
    take((132.5, 15.0, 1.5), (132.5, 15.0), (93.0, -14.5), 0.0, UP, group_as=sky)
    for m in nk._manifest:
        if m["kind"] == "DYN" and m["id"].startswith("spin_h"):
            m["props"]["vis"] = "sky"
    # the legacy pieces still carry the cast's old names: the signs taken from them get the new ones
    renamed = {"Riot Wear": "Rask Wear", "ROXY RIOT": "FENNA RASK"}
    for m in nk._manifest:
        if m["kind"] == "SIGN" and m["id"] in renamed:
            m["id"] = renamed[m["id"]]


def cartridge_heart():
    """Cartridge Heart keeps shop in the old wharf warehouse on the corner of the Row."""
    name, x, y, yaw, sc, floor = HOUSES["cartridge_heart"]
    w, d, h = nk.lt_size(name, sc)
    F = frame((x, y, floor), yaw)
    fy = -d / 2
    cp.board("Cartridge Heart", tuple(F(0, fy - 0.1, 4.5)), yaw, 4.8, 1.05, style="neon_cyan", accent="neon_cyan")
    for sx in (-1, 1):
        line(F(sx * (w / 2 - 0.1), fy - 0.05, 0.4), F(sx * (w / 2 - 0.1), fy - 0.05, 8.4), 0.055, "neon_pink", 5)
    line(F(-w / 2 + 0.1, fy - 0.05, 8.4), F(w / 2 - 0.1, fy - 0.05, 8.4), 0.06, "neon_cyan", 5)
    line(F(0, 0, h - 0.4), F(0, 0, h + 1.0), 0.07, "chrome")
    cp.neon_heart(F, 0, 0, h + 2.1, 2.4, mat="neon_pink", r=0.12)
    for s in (-1, 1):                                   # giant cartridges either side of the door
        q = F(s * 3.5, fy - 0.5, 0)
        nk.box((0.9, 0.35, 1.25), q, "velvet_purple", yaw=yaw, bevel=0.08)
        nk.box((0.6, 0.04, 0.45), F(s * 3.5, fy - 0.69, 0.62), SCR_P if s < 0 else SCR_B, yaw=yaw)
        nk.box((0.7, 0.3, 0.12), F(s * 3.5, fy - 0.5, 1.25), "chrome", yaw=yaw)
        nk.collider_circle(q.x, q.y, 0.5, z0=floor - 1, z1=floor + 2.4)
    nk.mark("SHOP", "cartridge_heart", tuple(F(0, fy - 1.6, 0)), yaw, name="Cartridge Heart")
    cp.board("No rewinds. Finish, or give it.", tuple(F(-3.3, fy - 0.1, 2.3)), yaw, 1.9, 0.3, style="neon_cyan", accent="neon_pink")
    nk.light(tuple(F(0, fy - 2.0, 4.0)), "#38d8ff", 0.9, 11)


def court():
    # the passport lectern by the cafe
    cp.lectern(50.6, -2.7, LOW, NORTH)
    nk.mark("STAMP", "circuit", (50.6, -1.55, LOW), NORTH, name="Velvet Circuit")
    nk.sign("PASSPORT", (50.6, -2.45, LOW + 0.55), NORTH, 0.8, 0.22, style="gold")
    nk.mark("MASCOT", "roxy", (55.5, 4.0, LOW), -1.3, zone="circuit")
    # Two Rails along the flank of Cartridge Heart: leather at her shoulder, chrome at your hip, a hook on each
    rail2([(54.7, 13.4), (54.7, 20.6)], LOW, collide=False)
    for y, z in ((15.0, 1.0), (18.8, 1.72)):
        nk.tube([(54.7, y, LOW + z), (54.95, y, LOW + z - 0.05), (54.95, y, LOW + z + 0.12)], 0.02, "chrome", sides=4)
    nk.box((0.12, 0.5, 0.75), (55.0, 15.0, LOW + 0.2), "plush_black", bevel=0.04)          # the jacket hung low
    # the alley poster
    cp.board("Two lamps are legal. Dedicate clean.", (54.62, 31.9, LOW + 3.3), EAST, 3.6, 0.5, style="neon_pink", accent="neon_cyan")
    cp.board("Duck. The train is a ceiling.", (58.2, 33.6, UP + 4.6), SOUTH, 3.6, 0.42, style="neon_cyan", accent="neon_gold")


def green_room():
    """Backstage at the end of the Brake Walk: one tungsten bulb, the couch, the nail, the slit onto the brakes."""
    x0, x1, y0, y1 = 77.9, 84.4, 34.2, 38.4
    nk.pave([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], "marble_dark", lift=0.04)
    tall_wall((x1, y0 - 0.2), (x1, y1), UP, 3.6, mat="brick", ribs=0)
    tall_wall((x0, y0), (x1, y0), UP, 3.6, mat="brick", ribs=0)
    # north wall with the Brake Window: a slit at eye level
    for za, zb in ((0.0, 1.35), (1.95, 3.6)):
        nk._wall_seg((x0, y1, 0), (x1, y1, 0), 0.4, UP + za - (0.7 if za == 0 else 0), UP + za - (0.7 if za == 0 else 0), UP + zb, UP + zb, "brick")
    nk.collider_box((x0 + x1) / 2, y1, x1 - x0, 0.4, z0=UP - 1, z1=UP + 4)
    cp.rect_outline(frame(((x0 + x1) / 2, y1 - 0.22, UP), SOUTH), -3.1, 3.1, 1.35, 1.95, 0, "neon_pink", 0.03)
    nk.box((x1 - x0 + 0.6, y1 - y0 + 0.8, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, UP + 3.6), GLOSS)      # the roof
    # the Dent: a couch that kept her shape
    Fc = frame((x1 - 0.75, 36.3, UP), WEST)
    nk.box((2.6, 0.95, 0.42), Fc(0, 0, 0.05), "velvet_purple", yaw=WEST, bevel=0.12)
    nk.box((2.6, 0.3, 0.6), Fc(0, 0.36, 0.42), "velvet_purple", yaw=WEST, bevel=0.1)
    nk.box((1.2, 0.8, 0.1), Fc(0.45, -0.04, 0.4), "velvet_pink", yaw=WEST, bevel=0.04)
    for s in (-1, 1):
        nk.box((0.3, 0.95, 0.62), Fc(s * 1.3, 0, 0.05), "velvet_purple", yaw=WEST, bevel=0.1)
    nk.collider_box(x1 - 0.75, 36.3, 1.0, 2.7, z0=UP - 1, z1=UP + 1.5)
    nk.sign("Sit the dent. It remembers.", (x1 - 0.32, 34.9, UP + 1.3), WEST, 1.4, 0.2, style="chalk")
    # the Nail: setlists nailed to the brick, one nail left blank
    for k in range(5):
        x = x0 + 0.9 + k * 0.75
        if k != 3:
            nk.box((0.42, 0.02, 0.58), (x, y0 + 0.27, UP + 1.25 + (k % 2) * 0.12), "cloth_white", rot=(0, 0.06 * (k - 2), 0))
        nk.sphere(0.03, (x, y0 + 0.3, UP + 1.86 + (k % 2) * 0.12), "chrome", seg=6, rings=4)
    nk.sign("Setlists are nailed. Bring a pick.", (x0 + 2.4, y0 + 0.27, UP + 2.35), NORTH, 2.6, 0.26, style="chalk")
    # the string mirror, the bent mic and its road case
    nk.box((0.06, 0.9, 1.7), (x0 + 0.3, 37.1, UP + 0.25), "chrome", yaw=0.1)
    for k in range(5):
        line((x0 + 0.34, 36.6 + k * 0.03, UP + 0.2), (x0 + 0.34, 36.62 + k * 0.03, UP + 2.0), 0.008, "chrome", 3)
        line((x0 + 0.34, 37.5 + k * 0.03, UP + 0.2), (x0 + 0.34, 37.52 + k * 0.03, UP + 2.0), 0.008, "chrome", 3)
    nk.cyl(0.22, 0.04, (80.2, 37.3, UP), "iron", seg=10)
    nk.tube([(80.2, 37.3, UP), (80.2, 37.3, UP + 0.85), (80.45, 37.3, UP + 1.08)], 0.02, "chrome", sides=5)
    nk.sphere(0.065, (80.5, 37.3, UP + 1.12), "neon_pink", seg=8, rings=6)
    cp.road_case(81.4, 37.5, UP, SOUTH, (1.5, 0.62, 0.5))
    nk.sign("The floor is beneath her.", (80.8, 36.0, UP + 0.06), SOUTH, 2.2, 0.3, style="chalk")
    # one tungsten bulb: the only warm white on the east side
    line((81.0, 36.3, UP + 3.6), (81.0, 36.3, UP + 2.7), 0.012, "iron", 3)
    nk.sphere(0.09, (81.0, 36.3, UP + 2.62), cp.TUNGSTEN, seg=8, rings=6)
    nk.light((81.0, 36.3, UP + 2.4), "#ffcf8a", 0.9, 8)


def nooks():
    # ---- THE DEAD PIXEL: behind Cartridge Heart, through the cabinet that swings
    X, Y = 39.8, 23.6
    nk.pave([(34.8, 19.4), (45.3, 19.4), (45.3, 28.0), (34.8, 28.0)], "marble_dark", lift=0.04)
    nk.pave([(45.3, 21.6), (54.4, 21.6), (54.4, 24.4), (45.3, 24.4)], "marble_dark", lift=0.04)
    # the door on the Row: an arcade cabinet as tall as she is, swung open on its hinge
    Fd = frame((54.3, 23.0, LOW), EAST)
    for s in (-1, 1):
        nk.box((0.5, 0.45, 3.5), Fd(s * 1.55, 0.1, 0), GLOSS, yaw=EAST, bevel=0.05)
        line(Fd(s * 1.8, -0.14, 0.1), Fd(s * 1.8, -0.14, 3.5), 0.035, "neon_violet", 4)
    nk.box((3.6, 0.45, 0.8), Fd(0, 0.1, 3.5), GLOSS, yaw=EAST, bevel=0.05)
    nk.box((2.9, 0.06, 0.5), Fd(0, -0.15, 3.65), "black", yaw=EAST)
    nk.sign("THE DEAD PIXEL", tuple(Fd(0, -0.2, 3.9)), EAST, 2.7, 0.42, style="neon_cyan")
    nk.sign("One guest. The pixel knows.", tuple(Fd(1.56, -0.15, 1.6)), EAST, 0.46, 0.5, style="chalk")
    nk.box((0.11, 0.02, 0.11), Fd(-1.56, -0.14, 1.45), "black", yaw=EAST)                  # the one black square sticker
    q = Fd(-2.3, 0.75, 0)
    cp.cabinet(q.x, q.y, LOW, EAST + 1.1, 1)                                                # the cabinet on the left, swung aside
    nk.collider_circle(q.x, q.y, 0.55, z0=LOW - 1, z1=LOW + 3)
    for s in (-1, 1):
        q = Fd(s * 1.55, 0.1)
        nk.collider_box(q.x, q.y, 0.5, 0.55, z0=LOW - 1, z1=LOW + 4)
    for k in range(4):                                                                     # the service slot: a string of dim violet
        x = 46.5 + k * 2.2
        nk.sphere(0.07, (x, 21.72, LOW + 2.6), "neon_violet", seg=6, rings=4)
        nk.sphere(0.07, (x + 1.1, 24.3, LOW + 2.6), "neon_violet", seg=6, rings=4)
    # the dead screen on the north wall: a kinder mirror, the fountain in it as a gold coin
    Fs = frame((X, 28.02, LOW), SOUTH)
    nk.box((5.6, 0.3, 3.9), Fs(0, 0.05, 0.75), GLOSS, bevel=0.1)
    nk.box((5.0, 0.08, 3.3), Fs(0, -0.12, 1.05), cp.CRT, bevel=0.2)
    cp.rect_outline(Fs, -2.6, 2.6, 0.98, 4.42, -0.18, "neon_violet", 0.03)
    nk.cyl(0.09, 0.02, Fs(-1.3, -0.17, 3.2), "gold", seg=14, rot=(PI / 2, 0, 0))
    nk.sign("Kinder mirror. Still one at a time.", tuple(Fs(0, -0.2, 0.86)), SOUTH, 2.8, 0.2, style="chalk")
    nk.box((6.2, 1.6, 0.3), (X, 27.3, LOW - 0.02), GLOSS, bevel=0.05)                       # its dais
    # the single road case (it dips), the goggle hook, a stack of dead cabinets in the recess
    cp.road_case(43.6, 26.2, LOW, WEST, (1.7, 0.7, 0.5))
    nk.cyl(0.018, 0.26, (36.0, 27.9, LOW + 1.75), "chrome", seg=5, rot=(PI / 2, 0, 0))
    for dx in (-0.09, 0.09):
        nk.torus(0.08, 0.02, (36.0 + dx, 27.7, LOW + 1.6), "neon_cyan", seg=12, sides=4, rot=(PI / 2, 0, 0))
    for k, (x, y, yw) in enumerate(((41.2, 18.3, NORTH), (42.4, 18.2, NORTH + 0.2), (43.7, 18.4, NORTH - 0.15), (35.6, 20.1, EAST))):
        cp.cabinet(x, y, LOW, yw, k + 2)
        nk.collider_circle(x, y, 0.55, z0=LOW - 1, z1=LOW + 3)
    for x, y in ((35.4, 22.8), (35.3, 25.6), (44.6, 20.2)):
        nk.put("fern", x, y, R.uniform(0, 6), 1.2)
    nk.put("ivy_wall", 36.6, 28.0, SOUTH, 1.3)
    nk.put("ivy_wall", 43.2, 28.0, SOUTH, 1.3)
    nk.put("ivy_wall", 34.85, 21.5, EAST, 1.4)
    nk.put("ivy_wall", 34.85, 25.5, EAST, 1.4)
    nk.light((X, 25.6, LOW + 2.6), "#8b3dff", 0.7, 9)
    nk.emitter("sparkle", (X, 26.0, LOW + 2.0), radius=3)
    nk.date_spot("dead_pixel", (X, Y, LOW), NORTH, mascot="roxy", name="The Dead Pixel", style="alcove")

    # ---- LANDING THREE: where the lagoon wins by a nose, at the foot of Smuggler's Stair
    X, Y = 58.5, -18.8
    nk.pave([(55.3, -21.6), (61.9, -21.6), (61.9, -16.0), (55.3, -16.0)], "plaza_stone", lift=0.04)
    cp.spool(60.6, -20.6, MID)
    cp.spool(56.2, -16.9, MID, 0.5, 0.42)
    for k, (x, y) in enumerate(((55.8, -20.7), (56.0, -19.4))):
        nk.put("barrel" if k else "crate", x, y, 0.4)
    for k in range(3):                                                                     # rope
        nk.torus(0.32 - k * 0.03, 0.045, (61.0, -16.6, MID + 0.05 + k * 0.08), "wood", seg=14, sides=5)
    nk.put("ivy_wall", 57.0, -16.02, SOUTH, 1.3)
    nk.put("ivy_wall", 60.2, -16.02, SOUTH, 1.3)
    nk.put("vine_hang", 55.3, -18.6, EAST, 1.0, dz=4.2, solid=False)
    nk.put("fern", 55.7, -17.9, 0, 1.1)
    for y in (-16.4, -21.2):                                                               # two teal ship's lanterns
        nk.cyl(0.03, 2.5, (61.7, y, MID), "iron", seg=6)
        nk.cyl(0.13, 0.3, (61.7, y, MID + 2.5), cp.TEAL, seg=6, r2=0.16, caps=False)
        nk.cyl(0.19, 0.1, (61.7, y, MID + 2.8), "iron", seg=6, r2=0.04)
    cp.board("Jealousy may sing. It may not chase.", (62.42, -14.2, MID + 2.3), EAST, 2.9, 0.3, style="neon_cyan", accent=cp.TEAL)
    cp.board("East wind meets tide. Don't rush.", (67.22, -10.6, UP + 1.9), WEST, 2.8, 0.32, style="neon_pink", accent=cp.TEAL)
    nk.light((59.5, -18.8, MID + 2.6), "#38e0d0", 0.8, 9)
    nk.light((64.5, -13.5, UP + 1.5), "#38d8ff", 0.8, 11)
    nk.emitter("mist", (64.5, -19.5, MID + 0.4), radius=3)
    nk.emitter("fireflies", (58.5, -18.8, MID + 1.3), radius=3)
    nk.date_spot("landing_three", (X, Y, MID), EAST, name="Landing Three", style="quay")


# ================================================================ 7. DRESSING
def garlands():
    cols = ("neon_pink", "bulb", "neon_violet", "bulb")
    # Beat Gutter: zigzag strings from eave to eave
    for k in range(4):
        x = 40.5 + k * 2.4
        nk.garland((x, 0.9, LOW + 7.0), (x + 2.4, 7.1, LOW + 7.2), 0.9, 0.5, colors=cols)
    # the court: strings from the cafe and the corner shop to the goalpost over the turn
    for a in ((50.0, -3.6), (61.0, -3.6), (49.6, 11.6)):
        nk.garland((a[0], a[1], LOW + 6.4), (60.3, 9.0, LOW + 7.2), 1.1, 0.55, colors=cols)
    # Neon Row: strings below the track, hearts hung on every other one
    y, side = 13.5, 1
    while y < 64:
        z = nk.ground(ROW_X, y) + 5.4
        if not 28 < y < 35:
            nk.garland((ROW_X - 3.0 * side, y, z), (ROW_X + 3.0 * side, y + 3.4, z + 0.2), 0.7, 0.5,
                       colors=("neon_pink", "bulb", "bulb", "neon_cyan", "bulb", "bulb"))
            if int(y) % 2 == 0:
                cp.neon_heart(frame((ROW_X, y + 1.7, 0), SOUTH), 0, 0, z - 1.15, 0.6, mat="neon_pink" if side > 0 else "neon_violet", r=0.04)
        y += 3.4
        side = -side
    # Claw Alley: a ceiling of hearts
    for k, y in enumerate(range(11, 33, 3)):
        nk.garland((72.5, y, UP + 4.6), (77.3, y + 1.5, UP + 4.6), 0.5, 0.45, r=0.06, colors=("neon_pink", "neon_violet", "bulb"))
        cp.neon_heart(frame((74.9, y + 0.75, 0), SOUTH), 0, 0, UP + 3.55, 0.75, mat=("neon_pink", "neon_cyan", "neon_violet")[k % 3], r=0.045)
    # the boulevard, east of the drop's low point; the terrace on its own posts
    for x in (76.5, 79.5, 82.2):
        nk.garland((x, 0.4, UP + 5.2), (x + 1.4, 7.6, UP + 5.2), 0.8, 0.5, colors=cols)
    posts = [(63.6, -8.2), (68.2, -11.6), (79.0, -11.6), (79.2, -0.9), (71.5, -0.9), (67.6, -0.9)]
    for x, y in posts:
        nk.cyl(0.08, 3.9, (x, y, UP), "iron", seg=8)
        nk.sphere(0.19, (x, y, UP + 4.0), "neon_pink", seg=8, rings=6)
        nk.collider_circle(x, y, 0.15, z0=UP - 1, z1=UP + 3)
    for a, b in zip(posts, posts[1:] + posts[:1]):
        nk.garland((a[0], a[1], UP + 3.85), (b[0], b[1], UP + 3.85), 0.6, 0.5, colors=("bulb", "bulb", "neon_gold"))
    nk.garland((68.2, -11.6, UP + 3.85), (79.2, -0.9, UP + 3.85), 0.9, 0.5, colors=("bulb", "neon_pink"))
    # the Brake Walk and the wings yard
    for x in range(63, 77, 4):
        nk.garland((x, 34.2, UP + 4.2), (x + 2, 38.3, UP + 4.2), 0.5, 0.5, r=0.06, colors=("neon_violet", "bulb"))
    for y in (85.5, 88.5, 91.5):
        nk.garland((47.6, y, UP + 6.0), (62.2, y + 0.8, UP + 5.4), 1.1, 0.55, colors=cols)
    # Smuggler's Stair: teal leaks up it from the lagoon
    for y in (-10.5, -13.5, -16.5, -19.5):
        nk.garland((62.4, y, MID + 4.4), (67.25, y - 1.2, MID + 4.4), 0.45, 0.45, r=0.06, colors=(cp.TEAL, "bulb", cp.TEAL, "neon_pink"))


def dressing():
    put = nk.put
    # --- Beat Gutter
    put("lamp", 41.4, 0.75)
    put("lamp", 46.6, 7.25)
    put("planter", 37.2, 0.7, 0, 0.85)
    put("planter", 36.6, 7.4, 0, 0.85)
    put("bench", 44.6, 0.85, NORTH)
    put("planter", 47.6, 0.75, 0, 0.85)
    put("bin", 41.6, 7.3)
    put("banner", 40.5, 7.45)
    put("banner", 40.5, 0.55)
    nk.light((44, 4, LOW + 5.5), "#8b3dff", 1.1, 14)
    # --- the court
    for x, y in ((49.7, 0.4), (49.7, 7.4), (61.3, -3.4), (54.0, 11.6)):
        put("lamp", x, y)
    put("bench", 51.0, 11.3, SOUTH)
    put("bench", 49.6, -1.0, EAST)
    for tx, ty in ((52.3, -2.7), (59.4, -1.5), (60.6, 1.2)):                      # tables for two at Love Byte
        put("cafe_table", tx, ty)
        put("cafe_chair", tx - 0.85, ty, EAST, solid=False)
        put("cafe_chair", tx + 0.85, ty, WEST, solid=False)
    put("flower_urn", 50.2, -3.7)
    put("flower_urn", 60.7, -3.7)
    put("planter", 47.3, 11.6, 0, 0.9)
    put("tree_blossom", 46.4, 11.0, 1.0, 0.9)
    nk.light((55.5, 4, LOW + 6), "#ff5ec0", 1.5, 18)
    nk.light((55.4, -2.6, LOW + 4), "#ff7ac8", 1.1, 12)
    nk.emitter("sparkle", (55.4, -4.3, LOW + 11), radius=3)
    nk.emitter("steam", (54.9, -4.0, LOW + 1.7))
    nk.emitter("petals", (46.4, 11.0, LOW + 4), radius=3)
    # --- the pocket under the turn
    put("bench", 64.4, 12.2, WEST)
    put("lamp", 63.2, 9.3)
    put("planter", 64.5, 16.6, EAST, 0.9)
    put("tree_wisteria", 64.2, 18.9, 2.0, 0.95)
    nk.light((63.6, 14, LOW + 4), "#ff4fb4", 0.8, 10)
    # --- lower Neon Row
    put("lamp", 55.4, 19.0)
    put("lamp", 61.2, 26.0)
    put("bench", 61.4, 17.6, WEST)
    put("planter", 55.3, 26.9, EAST, 0.85)
    put("planter", 61.3, 21.2, EAST, 0.85)
    put("bin", 55.2, 28.6)
    nk.light((ROW_X, 21, LOW + 6), "#8b3dff", 1.2, 15)
    nk.light((ROW_X, 31.5, UP + 4), "#ff4fb4", 1.0, 13)
    # --- upper Neon Row
    for y, sx in ((36.2, 1), (42.2, -1), (48.0, 1), (55.6, -1), (63.4, -1)):
        put("lamp", ROW_X + sx * 3.05, y)
    put("bench", 55.5, 46.6, EAST)
    put("bench", 61.3, 42.6, WEST)
    put("bench", 55.5, 60.0, EAST)
    for y in (35.4, 41.6, 46.0, 58.8, 64.2):
        put("planter", 55.35, y, EAST, 0.85)
    put("banner", 61.6, 36.4)
    put("banner", 61.6, 48.2)
    put("bin", 61.5, 44.6)
    # the pocket at the foot of the landing's wall
    put("tree_wisteria", 51.5, 65.9, 1.0, 1.05)
    put("bench", 53.4, 65.4, EAST)
    put("flowerbed", 50.0, 66.3, 0, 1.2)
    put("bush_flower", 45.5, 65.7, 0, 1.3)
    nk.wall([(46.5, 64.25), (46.5, 67.1)], 0.9, GLOSS, 0.4, cap="neon_violet", z=UP)
    put("ivy_wall", 50.5, 66.95, SOUTH, 1.4)
    nk.light((ROW_X, 41, UP + 6), "#ff4fb4", 1.1, 15)
    nk.light((ROW_X, 53, UP + 6), "#8b3dff", 1.1, 15)
    nk.light((ROW_X, 64, UP + 6), "#38d8ff", 1.0, 14)
    nk.emitter("petals", (51.5, 65.9, UP + 4), radius=3)
    # --- top of the Row and the wings yard
    put("lamp", 61.4, 76.6)
    put("lamp", 55.2, 81.6)
    put("lamp", 61.4, 86.5)
    put("lamp", 48.0, 92.0)
    put("bench", 61.5, 82.6, WEST)
    put("bench", 56.8, 92.6, SOUTH)
    put("bench", 47.9, 87.6, EAST)
    put("planter", 61.5, 90.4, EAST, 0.9)
    put("flower_urn", 53.0, 91.4)
    put("balloon_cluster", 60.4, 92.4, 0, 1.0, solid=False)
    for y in (70.5, 76.0, 81.5):
        put("ivy_wall", 54.05, y, EAST, 1.5)
    nk.light((54, 89, UP + 5), "#8b3dff", 1.3, 15)
    nk.light((58.5, 76, UP + 4.5), "#38d8ff", 0.9, 12)
    nk.emitter("fireflies", (55, 88, UP + 2.5), radius=6)
    # --- the postern landing
    put("lamp", 48.6, 68.6, ref=TOP)
    put("lamp", 48.6, 76.4, ref=TOP)
    put("bench", 52.4, 71.2, EAST, ref=TOP)
    put("bench", 52.4, 75.2, EAST, ref=TOP)
    put("bench", 46.2, 81.9, SOUTH, ref=TOP)
    put("planter", 52.3, 68.9, EAST, 0.85, ref=TOP)
    put("planter", 45.2, 77.2, 0, 0.85, ref=TOP)
    put("flower_urn", 45.0, 68.3, ref=TOP)
    put("topiary_ball", 52.3, 77.4, ref=TOP)
    nk.light((49, 75, TOP + 3.5), "#ff4fb4", 1.1, 14)
    # --- the boulevard
    for x, y in ((68.4, 0.6), (74.6, 7.4), (80.2, 0.6), (83.0, 7.5)):
        put("lamp", x, y)
    put("bench", 70.2, 7.3, SOUTH)
    put("bench", 79.0, 7.3, SOUTH)
    put("planter", 67.4, 7.4, 0, 0.9)
    put("planter", 72.0, 7.5, 0, 0.9)
    put("banner", 77.9, 7.6)
    put("banner", 84.0, 0.5)
    nk.light((72, 4, UP + 5), "#ff4fb4", 1.2, 16)
    nk.emitter("smoke", (84.9, -3, UP + 1.2), rate=0.5)
    nk.emitter("smoke", (84.9, 11, UP + 1.2), rate=0.5)
    # --- Afterparty Terrace: its edge on the boulevard is a row of trees
    for x in (69.6, 73.6, 77.6):
        put("tree_blossom" if x != 73.6 else "tree_wisteria", x, -0.9, R.uniform(0, 6), 1.0)
    put("hedge", 71.6, -0.8, 0, 0.9)
    put("hedge", 75.6, -0.8, 0, 0.9)
    for tx, ty in ((66.2, -5.2), (70.2, -4.4), (69.6, -8.6), (74.4, -8.9)):
        put("cafe_table", tx, ty)
        put("cafe_chair", tx - 0.85, ty, EAST, solid=False)
        put("cafe_chair", tx + 0.85, ty, WEST, solid=False)
    put("bench", 63.5, -5.6, EAST)
    put("lamp", 63.4, -1.6)
    put("lamp", 67.9, -8.6)
    put("lamp", 78.9, -9.6)
    put("planter", 66.0, -1.3, 0, 0.9)
    put("flower_urn", 78.9, -1.6)
    put("bin", 68.4, -1.4)
    put("balloon_cluster", 78.6, -11.2, 0, 1.0, solid=False)
    nk.light((72, -6, UP + 4.5), "#ffb86a", 1.0, 14)
    nk.light((73.2, -11.5, UP + 3.4), "#ffb860", 1.1, 11)
    nk.emitter("petals", (73.6, -0.9, UP + 4), radius=4)
    # --- Smuggler's Stair
    put("lamp", 66.3, -19.6)
    put("barrel", 66.4, -17.2, 0)
    put("crate", 62.9, -17.0, 0.3, 0.8)
    put("ivy_wall", 67.05, -17.5, WEST, 1.3)
    # --- Claw Alley and the Brake Walk
    for x, y in ((76.9, 10.6), (72.8, 24.6), (76.9, 28.2)):
        put("lamp", x, y)
    put("bench", 76.9, 16.4, WEST)
    put("bench", 73.0, 28.2, EAST)
    put("planter", 76.9, 19.4, EAST, 0.85)
    put("planter", 73.0, 31.6, EAST, 0.85)
    put("bin", 76.9, 12.4)
    nk.light((74.9, 15, UP + 4), "#ff4fb4", 1.2, 13)
    nk.light((74.9, 27, UP + 4), "#38d8ff", 1.0, 13)
    for x in (64.6, 70.4, 76.2):
        put("lamp", x, 34.5)
    put("bench", 67.4, 37.7, SOUTH)
    put("bench", 73.4, 37.7, SOUTH)
    put("tree_wisteria", 66.0, 31.8, 1.0, 1.1)
    put("tree_blossom", 69.9, 31.6, 2.0, 0.95)
    for x in (63.6, 67.9, 71.4):
        put("bush_flower", x, 32.9, R.uniform(0, 6), 1.1)
    put("flowerbed", 64.2, 31.0, 0, 1.2)
    put("fern", 71.2, 30.6, 0, 1.2)
    nk.light((68, 36, UP + 4), "#8b3dff", 1.0, 13)
    nk.emitter("petals", (66, 31.8, UP + 4), radius=3)
    nk.emitter("mist", (76, 42, UP + 0.4), radius=7)


def planting():
    """Back yards are planted thick, so roofs rise out of trees and no wall is bare."""
    def free(x, y):
        if street(x, y, 0.6) or nk.terrain_height(x, y) is None:
            return False
        for key in HOUSES:
            a, b, c, d, _ = lt_box(key, inset=False)
            if a - 0.4 <= x <= b + 0.4 and c - 0.4 <= y <= d + 0.4:
                return False
        return True
    yards = [(34.6, 45.2, 28.8, 39.6), (34.6, 49, -21.6, -11.4), (49, 54.8, -21.6, -16), (45.0, 54.3, 29.6, 34.2),
             (84.9, 99.3, -21.4, -7.6), (78.6, 99.3, -21.4, -12.6), (84.0, 93.8, 14.2, 32.4), (78.0, 93.8, 25.8, 32.4),
             (44.6, 47.0, 84.2, 93.2)]
    for n, area in enumerate(yards):
        nk.scatter([("tree_pine", 3), ("tree_oak", 1), ("tree_birch", 2), ("tree_maple", 2)], 4 if n not in (2, 3, 8) else 2, area,
                   seed=40 + n, keep=free, scale=(1.2, 1.8), gap=3.0)
    # tall pines between the noodle booth and the south wall
    for x in (69.5, 72.5, 75.5, 78.2):
        nk.put("tree_pine", x, -20.6, R.uniform(0, 6), 1.5)


def yard():
    """The coaster yard: nobody walks here, everybody looks at it."""
    rnd = random.Random(8)
    pools = ((72.5, 50, 2.2), (83, 46.5, 1.8), (82, 63, 2.6), (72, 66, 1.8), (92.5, 60, 1.5), (72, 84, 2.2), (86, 90, 2.0),
             (92, 70, 1.4), (76, 100.5, 1.4), (90, 34, 1.6))
    for k, (x, y, r) in enumerate(pools):
        for j in range(3):
            nk.disc(r - j * r * 0.28, (x, y, UP + 0.04 + j * 0.002), ["neon_violet", "neon_pink", "neon_cyan"][(j + k) % 3],
                    seg=24, inner=r - j * r * 0.28 - 0.09)
    for a, b in ((0, 1), (0, 3), (1, 2), (2, 3), (2, 4), (5, 6), (3, 5), (6, 7), (4, 7), (5, 8)):
        nk.road([pools[a][:2], pools[b][:2]], 0.12, "neon_violet", z=UP + 0.038)

    def clear(x, y):
        if not (63.5 < x < 99 and 39.5 < y < 103):
            return False
        if any(a - 1 <= x <= b + 1 and c - 1 <= y <= d + 1 for a, b, c, d in SUPPORT_BOXES):
            return False
        if abs(y - BR_Y) < 3.4 and x < 87:
            return False
        if any(math.hypot(x - tx, y - ty) < 4.5 for tx, ty in TOWERS.values()):
            return False
        return min(math.hypot(p.x - x, p.y - y) for p in TRACK.GEO[::2] if p.z < 14) > 3.4
    nk.scatter([("tree_blossom", 2), ("tree_wisteria", 2), ("tree_maple", 1)], 9, (64, 98.5, 40, 102.5), seed=5, keep=clear,
               scale=(0.9, 1.25), gap=6.0)
    nk.scatter(["bush_round", "fern", "rock_small"], 9, (64, 98.5, 40, 102.5), seed=6, keep=clear,
               scale=(0.9, 1.4), gap=2.5)
    nk.light((77, 57, UP + 7), "#ff2e9e", 1.3, 28)
    nk.light((80, 90, UP + 6), "#8b3dff", 1.1, 24)
    nk.light((95, 45, UP + 14), "#8b3dff", 1.0, 24)
    nk.emitter("mist", (80, 60, UP + 0.4), radius=9)
    # the city beyond the wall: lit blocks to the east and north, taller towards the corner
    for i, (y, h, w) in enumerate(((-16, 17, 9), (-4, 23, 10), (9, 19, 9), (22, 26, 10), (35, 20, 9), (48, 28, 10), (61, 22, 9),
                                   (74, 30, 10), (87, 24, 9), (99, 32, 10))):
        cp.skyline(105.5 + (i % 3) * 1.6, y, 2.0, w, 4.5, h, WEST, i, rnd)
    for i, (x, h, w) in enumerate(((50, 22, 9), (61, 27, 10), (72, 21, 9), (83, 29, 10), (94, 23, 9))):
        cp.skyline(x, 109.5 + (i % 2) * 1.8, 5.0, w, 4.0, h, SOUTH, i + 1, rnd)
    cp.neon_heart(frame((83, 107.3, 0), SOUTH), 0, 0, 24, 5.0, mat="neon_pink", r=0.16)
    cp.bolt(frame((103.1, 48, 0), WEST), WEST, 0, 0, 22, 2.2, "neon_cyan")
    cp.neon_heart(frame((103.2, 74, 0), WEST), 0, 0, 23, 4.6, mat="neon_violet", r=0.15)


# ================================================================ 8. LANES
def lanes():
    nk.lane("lane_circuit_1", [(36, 2.4), (48, 2.4), (51, -0.6), (60.4, -0.3), (62.6, 2.4), (68, 2.2), (82.6, 2.2), (82.6, 5.8),
                               (68, 5.8), (62.6, 5.6), (61.0, 9.4), (51, 10.0), (48, 5.6), (36, 5.6)])
    nk.lane("lane_circuit_2", [(56.3, 13.5), (56.3, 28.5), (56.3, 35), (56.3, 66), (59.6, 68.6), (59.6, 77.0), (56.4, 86),
                               (57, 91.4), (60.6, 91.4), (60.8, 77), (60.6, 66), (60.2, 35), (60.2, 28.5), (60.2, 13.5)])
    nk.lane("lane_circuit_3", [(63.7, -20.4), (63.7, -8.4), (64.6, -2.9), (70.4, -2.3), (76.4, -2.3), (76.4, -9.9), (70.0, -10.2),
                               (66.6, -7.4), (65.5, -9.0), (65.5, -20.4)], start_z=MID)
    nk.lane("lane_circuit_4", [(75.4, 5.0), (75.2, 33.0), (71, 35.2), (63.4, 35.2), (63.4, 37.0), (72, 37.2), (76.5, 33.5),
                               (76.3, 5.0)])
    nk.lane("lane_circuit_5", [(45.6, 71.0), (51.4, 71.0), (52.0, 78.9), (60, 78.9), (85.6, 78.9), (88.2, 77.6), (91.2, 79.5),
                               (88.2, 80.8), (85.6, 80.1), (60, 80.1), (52.0, 80.1), (50.6, 81.6), (45.6, 73.6)], start_z=TOP,
            step=1.5)


# ================================================================ 9. CHECKS
def checks():
    T = TRACK
    zs = [p.z for p in T.PATH]
    print(f"COASTER length {T.LENGTH:.0f} m, {len(T.PATH)} pts, z {min(zs):.1f}..{max(zs):.1f}, "
          f"x {min(p.x for p in T.PATH):.1f}..{max(p.x for p in T.PATH):.1f}, y {min(p.y for p in T.PATH):.1f}..{max(p.y for p in T.PATH):.1f}")
    bad = 0
    for key in HOUSES:
        a, b, c, d, top = lt_box(key)
        hit = [p for p in T.GEO if a - 1.3 < p.x < b + 1.3 and c - 1.3 < p.y < d + 1.3 and p.z - 1.2 < top]
        if hit:
            print("CHECK track near house", key, tuple(round(v, 1) for v in hit[0]), len(hit))
            bad += 1
    worst = 99.0
    n = T.N
    for i in range(0, n, 2):
        for j in range(i + 24, n):
            if n - (j - i) < 24:
                continue
            dd = (T.GEO[i] - T.GEO[j]).length
            if dd < worst:
                worst, where = dd, (tuple(round(v, 1) for v in T.GEO[i]), tuple(round(v, 1) for v in T.GEO[j]))
    print(f"CHECK coaster min self distance {worst:.1f} at {where}")
    for p in T.GEO:
        if p.x > 99.0 or p.x < 44.5 or p.y > 103 or p.y < -21:
            print("CHECK track outside the land", tuple(p))
            bad += 1
            break
    from collections import Counter
    c = Counter(m["kind"] for m in nk._manifest)
    print("CHECK marks", dict(c))
    import re
    old = re.compile(r"roxy|riot|voss|aurelia|carmine|\brue\b|nyra|keel|rosalind|bellefleur|tamsin|ardent|willa|\bdane\b", re.I)
    for m in nk._manifest:
        text = " ".join(str(v) for v in [m["id"] if m["kind"] == "SIGN" else ""] + [m["props"].get("name", ""), m["props"].get("sub", "")])
        if old.search(text):
            print("CHECK old cast name in", m["kind"], m["id"], m["props"].get("name", ""))
            bad += 1
    print("CHECK problems:", bad)


ground_details()
structure()
buildings()
CAP = nk.capture("legacy/build_circuit.py")
coaster()
station()
bridge()
coil_arch()
legacy_pieces()
court()
green_room()
nooks()
garlands()
dressing()
planting()
yard()
nk.rim(8.0, mat=WALL, cap="chrome")
lanes()
checks()
nk.audit("circuit")

nk.export("circuit", preview=[
    ((35.5, 4, 4.8), (70, 4, 9)),            # through the Coil Arch
    ((52, 2, 4.2), (80, 4.5, 14)),           # the court, the stair, the stage and the heart
    ((58.2, 14, 4.2), (58.2, 50, 9)),        # up Neon Row under the track
    ((50, 74, 10.7), (80, 79.5, 9.5)),       # the cable bridge from the postern landing
    ((75, 9, 6.7), (75, 30, 7)),             # Claw Alley
    ((67, 40, 110), (67, 40.1, 0)),          # plan
])
