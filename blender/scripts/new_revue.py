"""THE VELVET REVUE (zone "revue") - BLOCK-OUT.
Marquee Row (+3) from the hub gate and the Witch Walk, stepping down to the sunken theatre court (+1) in the
south-west. The old land is transplanted in three blocks; a land agent replaces this file with the final
build (docs/remodel_plan.md).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402

PI = math.pi
ss = park.smoothstep
nk.begin("revue")


def height(x, y):
    return 1.0 + 2.0 * ss(-57, -51, y)


nk.terrain(height, lambda x, y: "plaza_stone" if y < -57 else "cobble")
cap = nk.capture("legacy/build_revue.py")
skip = ("PATH",)
cap.take((-141, -90, -137, -84), (41, 37, 1), skip_kinds=skip)          # the theatre, stage and mirrors
cap.take((-80, -45, -70, -41), (19, 12, 3), skip_kinds=skip)            # marquee, princess, passport
cap.take((-106, -72, -100, -69), (6, 47, 3), skip_kinds=skip)           # the shops and stalls
print("REVUE rescued", cap.rescue())
nk.clear_portals(("witch_walk",))
nk.rim(8.0)
nk.lane("lane_revue_1", [(-30, -41.5), (-62, -41.5), (-62, -26), (-66, -26), (-66, -38), (-30, -38)])
nk.lane("lane_revue_2", [(-58, -44), (-58, -62), (-92, -62), (-92, -58), (-62, -58), (-62, -44)])
nk.lane("lane_revue_3", [(-70, -30), (-96, -30), (-96, -48), (-70, -48)])
nk.date_spot("revue_nook_a", (-96, -26), -PI / 2, style="balcony")
nk.date_spot("revue_nook_b", (-31, -96), -PI / 4, style="bench")
nk.put("bench", -96, -26, -PI / 2)
nk.put("bench", -31, -96, -PI / 4)
nk.reground()
nk.audit("revue")
nk.export("revue", preview=[((-27, -40, 4.8), (-60, -50, 5)), ((-63, -61, 120), (-63, -60.9, 0))])
