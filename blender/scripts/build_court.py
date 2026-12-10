"""THE GILDED COURT (zone "court") - BLOCK-OUT.
Lower Court (+5) inside the gate, a grand stair, Upper Court (+9) with the carousel and the Changing of the
Guard, the keep on the north wall and the royal castle on its crag beyond. The old court is transplanted in
two bands onto the two terraces; a land agent replaces this file with the final build (docs/remodel_plan.md).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402

PI = math.pi
LOW, HIGH = 5.0, 9.0
ss = park.smoothstep

nk.begin("court")


def height(x, y):
    return LOW + (HIGH - LOW) * ss(63, 69, y) + 3.0 * ss(99, 103, y) * ss(8, 14, abs(x))


def material(x, y):
    if abs(x) < 7 or 60 < y < 72:
        return "plaza_stone"
    return "cobble" if y < 99 else "grass"


nk.terrain(height, material)
nk.stairs((0, 62.6, LOW), (0, 69.4, HIGH), 14.0, "marble", side="stone_castle")
nk.rail([(-7.2, 62.6, LOW), (-7.2, 69.4, HIGH)], 1.0)
nk.rail([(7.2, 62.6, LOW), (7.2, 69.4, HIGH)], 1.0)
for sx in (-1, 1):   # the terrace edge either side of the stair
    nk.wall([(sx * 7.4, 66), (sx * 43, 66)], 0.0, "stone_castle", 1.2, z=HIGH - 0.1, collide=False, sink=4.2)
    nk.rail([(sx * 7.6, 69.6, HIGH), (sx * 43, 69.6, HIGH)], 1.0)

cap = nk.capture("legacy/build_court.py")
skip = ("PATH",)
cap.take((-43, 43, 65.4, 88), (0, -24, LOW), skip_kinds=skip)
cap.take((-43, 43, 88, 121), (0, -20, HIGH), skip_kinds=skip)
print("COURT rescued", cap.rescue())

# skyline: the keep closes the axis from the gate; the castle stands on its crag outside the wall
g = nk.sky()
nk.cyl(32, 20, (0, 128, -6), "stone_castle", seg=9, r2=15, group=g)
nk.cyl(18, 14, (-26, 122, -6), "stone_castle", seg=7, r2=6, group=g)
nk.cyl(20, 16, (27, 124, -6), "stone_castle", seg=7, r2=7, group=g)
nk.sky(False)
nk.lt("castle_royal", 0, 128, 0, 1.0, z=13.5, plinth=None, collide=False, vis="sky")
nk.clear_portals(("west_postern", "east_postern"))
nk.rim(8.0)
for sx in (-1, 1):
    nk.lane(f"lane_court_{2 + (sx > 0)}", [(sx * 10, 44), (sx * 34, 44), (sx * 34, 60), (sx * 10, 60)])
nk.lane("lane_court_1", [(-3, 42), (-3, 96), (3, 96), (3, 42)], start_z=LOW)
nk.lane("lane_court_4", [(-30, 73), (30, 73), (30, 97), (-30, 97)])
nk.date_spot("court_nook_a", (-38, 46), PI / 2, name="", style="bench")
nk.date_spot("court_nook_b", (38, 94), -PI / 2, name="", style="balcony")
nk.put("bench", -38, 46, PI / 2)
nk.put("bench", 38, 94, -PI / 2)
nk.reground()
nk.audit("court")
nk.export("court", preview=[((0, 41, 6.8), (0, 80, 14)), ((0, 70, 80), (0, 70.1, 0))])
