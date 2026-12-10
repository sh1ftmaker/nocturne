"""HEXWOOD CARNIVAL (zone "hexwood") - BLOCK-OUT.
Midway (+3) inside the gate, the manor on its rise (+5) to the west, the Crooked Mile shops and the paper-star
stage on the middle shelf (+6), the wheel on Gallows Hill (+10) in the north-west. The old land is
transplanted piece by piece; a land agent replaces this file with the final build (docs/remodel_plan.md).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402

PI = math.pi
ss = park.smoothstep
nk.begin("hexwood")


def height(x, y):
    south = 3.0 + 2.0 * ss(-74, -80, x)
    north = 6.0 + 4.0 * ss(59, 65, y)
    return south + (north - south) * ss(38, 42, y)


def material(x, y):
    return "cobble" if (y < 40 and x > -78) or 42 < y < 60 else "grass"


nk.terrain(height, material)
cap = nk.capture("legacy/build_hexwood.py")
skip = ("PATH",)
cap.take((-112, -70, -18, 36), (36, 4, 3), skip_kinds=skip)            # the midway: games, stalls, swinger, witch
cap.take((-138, -112, -26, 14), (38, 4, 5), skip_kinds=skip)           # the manor front and its ride door
cap.take((-104, -72, 42, 60), (6, 0, 6), skip_kinds=skip)              # the shops
cap.take((-152, -126, 8, 26), (82, 34, 6), skip_kinds=skip)            # the paper-star stage
cap.take((-146, -124, 30, 70), (62, 32, 10), skip_kinds=skip)          # the wheel (its plane stays north-south)
cap.take((-116, 28, 7.5), (64, 62, 10), skip_kinds=skip)               # the hex star mast
cap.take((-108.8, 53.1, 5), (17, 19, 10), skip_kinds=skip)             # the paper moon photo spot
print("HEXWOOD rescued", cap.rescue())
nk.clear_portals(("witch_walk", "west_postern"))
nk.rim(8.0)
nk.lane("lane_hexwood_1", [(-38, 2), (-70, 2), (-70, 30), (-42, 30), (-42, 8), (-38, 6)])
nk.lane("lane_hexwood_2", [(-62, -18), (-62, 0), (-84, 0), (-84, 8), (-66, 8), (-66, -18)])
nk.lane("lane_hexwood_3", [(-50, 36), (-50, 47), (-94, 47), (-94, 62), (-58, 80), (-48, 72), (-56, 60), (-56, 40)])
nk.date_spot("hexwood_nook_a", (-96, 30), PI / 2, style="swing")
nk.date_spot("hexwood_nook_b", (-96, 98), -PI * 0.75, style="lookout")
nk.put("bench", -96, 30, PI / 2)
nk.put("bench", -96, 98, -PI * 0.75)
nk.reground()
nk.audit("hexwood")
nk.export("hexwood", preview=[((-35, 4, 4.8), (-70, 10, 8)), ((-67, 40, 110), (-67, 40.1, 0))])
