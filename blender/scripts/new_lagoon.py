"""SIREN'S LAGOON (zone "lagoon") - BLOCK-OUT.
Harbour Street (+3) along the top of the cliff, the swing ship on its headland, and the SUNKEN lagoon six
metres below (-3): boats, the Night Watch stage and the falls, reached by two cliff stairs. The old land is
transplanted in two bands; a land agent replaces this file with the final build (docs/remodel_plan.md).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402

PI = math.pi
TOP, LOW = 3.0, -3.0
CLIFF = -47.0
HEAD = (88.0, -61.0, 13.0)      # the swing ship's headland
STAIRS = (36.0, 72.0)
nk.begin("lagoon")


def high(x, y):
    return y >= CLIFF or math.hypot(x - HEAD[0], y - HEAD[1]) < HEAD[2]


def height(x, y):
    return TOP if high(x, y) else LOW - 0.06


def material(x, y):
    return "cobble" if high(x, y) else "sand"


def hole(x, y):
    return any(abs(x - sx) < 1.5 and CLIFF - 0.01 < y < CLIFF + 1 for sx in STAIRS)


nk.terrain(height, material, seam=2.0)
for sx in STAIRS:
    nk.stairs((sx, CLIFF - 12, LOW), (sx, CLIFF + 1.0, TOP), 3.0, "stone_castle", side="stone_castle")
    nk.rail([(sx - 1.6, CLIFF - 12, LOW), (sx - 1.6, CLIFF + 1.0, TOP)], 1.0)
    nk.rail([(sx + 1.6, CLIFF - 12, LOW), (sx + 1.6, CLIFF + 1.0, TOP)], 1.0)
xs = [26.5, STAIRS[0] - 1.7, STAIRS[0] + 1.7, STAIRS[1] - 1.7, STAIRS[1] + 1.7, HEAD[0] - HEAD[2] + 1]
for a, b in zip(xs[::2], xs[1::2]):
    nk.rail([(a, CLIFF + 0.3, TOP), (b, CLIFF + 0.3, TOP)], 1.05)
nk.rail([(HEAD[0] + 12.5, CLIFF + 0.3, TOP), (99.5, CLIFF + 0.3, TOP)], 1.05)
nk.rail([(HEAD[0] + HEAD[2] * math.cos(a), HEAD[1] + HEAD[2] * math.sin(a), TOP)
         for a in [math.radians(d) for d in range(205, 336, 10)]], 1.05)

cap = nk.capture("legacy/build_lagoon.py")
cap.take((52, 126, -71, -44), (-26, 22, TOP))                           # Harbour Street
cap.take((140, -55, 12.5), (HEAD[0] - 140, HEAD[1] + 55, TOP))          # the swing ship
cap.take((72, 146, -126, -71), (-46, 26, LOW))                          # the lagoon itself
print("LAGOON rescued", cap.rescue())
nk._manifest[:] = [m for m in nk._manifest if not (m["kind"] == "PATH" and m["id"].startswith("lane_"))]
nk.rim(11.0)
nk.lane("lane_lagoon_1", [(30, -41.5), (96, -41.5), (96, -38), (30, -38)])
nk.lane("lane_lagoon_2", [(36, -44.5), (36, -60), (44, -64), (70, -62), (72, -60), (72, -44.5), (66, -43), (42, -43)],
        start_z=TOP, step=1.5)
nk.lane("lane_lagoon_3", [(62, -24), (66, -36), (88, -36), (90, -52), (86, -52), (84, -38), (66, -38)])
nk.date_spot("lagoon_nook_a", (31, -96), 0.0, style="quay")
nk.date_spot("lagoon_nook_b", (96, -26), -PI / 2, style="balcony")
nk.put("bench", 31, -96, 0.0)
nk.put("bench", 96, -26, -PI / 2)
nk.reground()
nk.audit("lagoon")
nk.export("lagoon", preview=[((27, -40, 4.8), (70, -46, 3)), ((63, -61, 120), (63, -60.9, 0))])
