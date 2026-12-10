"""VELVET CIRCUIT (zone "circuit") - BLOCK-OUT.
The boulevard, stage, arcade and cafe terrace on the gate level (+3); Neon Row and the coaster yard on the
upper deck (+5), climbing to the Court's east postern (+9). The old land is transplanted in two blocks; the
coaster still overhangs the east wall by 34 m (see the plan: the Circuit agent re-lays its PATH inside the
park, coaster.js follows whatever PATH "coaster" says).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402

PI = math.pi
ss = park.smoothstep
nk.begin("circuit")


def height(x, y):
    h = 3.0 + 2.0 * ss(27, 31, y)
    return h + 4.0 * ss(60, 46, x) * (1 - ss(5, 9, abs(y - 72))) * ss(40, 44, y)


nk.terrain(height, lambda x, y: "cobble")
g = nk.sky()
nk.add([(100, 28, 4.9), (142, 28, 4.9), (142, 106, 4.9), (100, 106, 4.9)], [[0, 1, 2, 3]], "cobble", g)   # coaster apron
nk.sky(False)
cap = nk.capture("legacy/build_circuit.py")
skip = ("PATH",)
ride = ("lane_",)
cap.take((66, 92, -22, 30), (-32, -2, 3), skip_kinds=())
cap.take((92, 131, -22, 19), (-32, -2, 3), skip_kinds=())
cap.take((70, 92, 30, 93), (-26, 12, 5), skip_kinds=())
cap.take((92, 166, 19, 93), (-26, 12, 5), skip_kinds=())
for old, new in (((141, -21), (95, -16)), ((158, 6), (96, 6)), ((132.5, 15), (94, 22))):   # the halo towers
    cap.take((old[0], old[1], 8), (new[0] - old[0], new[1] - old[1], 3), skip_kinds=())
print("CIRCUIT rescued", cap.rescue())
nk._manifest[:] = [m for m in nk._manifest if not (m["kind"] == "PATH" and m["id"].startswith("lane_"))]
for m in nk._manifest:
    if m["kind"] == "DYN" and m["id"].startswith("spin_h"):
        m["props"]["vis"] = "sky"
nk.clear_portals(("smuggler_stair", "east_postern"))
nk.rim(8.0, skip=[(99, 101, 29, 105)])
nk.lane("lane_circuit_1", [(38, 2), (84, 2), (84, 8), (38, 6)])
nk.lane("lane_circuit_2", [(52, 14), (52, 80), (60, 80), (60, 14)])
nk.lane("lane_circuit_3", [(54, -20), (82, -20), (82, -2), (54, -2)])
nk.date_spot("circuit_nook_a", (38, 36), -PI / 2, style="balcony")
nk.date_spot("circuit_nook_b", (96, 36), PI / 2, style="lookout")
nk.put("bench", 38, 36, -PI / 2)
nk.put("bench", 96, 36, PI / 2)
nk.reground()
nk.audit("circuit")
nk.export("circuit", preview=[((35, 4, 4.8), (70, 4, 8)), ((67, 40, 120), (67, 40.1, 0))])
