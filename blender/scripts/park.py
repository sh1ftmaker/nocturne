"""park: the master layout of Nocturne (remodel). ONE source of truth for land footprints, the seam height,
portals and the visibility table. Pure Python (no bpy), so it also runs under python3:

    python3 blender/scripts/park.py        # rewrites web/data/layout.json

Blender coordinates: +X east, +Y north, +Z up, metres. Origin = the fountain of The Promise.
See docs/remodel_plan.md. FROZEN after phase 1: land scripts read this file, they never edit it.
"""
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Park interior. The outer wall stands on this line; backdrop may sit up to 40 m beyond it.
BOUNDS = (-100.0, 100.0, -100.0, 104.0)  # x0, x1, y0, y1

# Each land is a union of axis-aligned rectangles (x0, x1, y0, y1) on whole metres. They tile BOUNDS exactly.
ZONES = {
    "hub": [(-26, 26, -100, -22), (-34, 34, -22, 40)],
    "court": [(-44, 44, 40, 104)],
    "hexwood": [(-100, -34, -22, 40), (-100, -44, 40, 104)],
    "circuit": [(34, 100, -22, 40), (44, 100, 40, 104)],
    "lagoon": [(26, 100, -100, -22)],
    "revue": [(-100, -26, -100, -22)],
}
ORDER = ["hub", "court", "hexwood", "circuit", "lagoon", "revue"]


def smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def base(x, y):
    """THE SEAM HEIGHT. Every land's terrain equals this on every border it shares with another land, so the
    lands meet without a step wherever they touch. It depends on northing only: the park climbs north, steeply
    (22 m from the gate to the north wall; inside its borders a land is free to rise or sink far more).
      y <= -80: 0 (arrival)      -46..22: +4 (The Promise)      36..44: +8      72: +16      >= 100: +22"""
    return (4.0 * smoothstep(-80, -46, y) + 4.0 * smoothstep(22, 36, y)
            + 8.0 * smoothstep(44, 72, y) + 6.0 * smoothstep(76, 100, y))


# Openings between lands: the ONLY places a guest crosses a border. pos is the middle of the opening on the
# border line, z = base there, width in metres. Both lands keep a flat apron 4 m deep at z on their side and
# leave the opening clear; everywhere else each land closes its own side of the border (see RIM in the plan).
PORTALS = [
    # id,              zones,                 x,   y,  width
    ("revue_gate", ("hub", "revue"), -26, -40, 7),
    ("lagoon_gate", ("hub", "lagoon"), 26, -40, 7),
    ("hexwood_gate", ("hub", "hexwood"), -34, 4, 7),
    ("circuit_gate", ("hub", "circuit"), 34, 4, 7),
    ("court_gate", ("hub", "court"), 0, 40, 10),
    ("witch_walk", ("hexwood", "revue"), -64, -22, 6),
    ("smuggler_stair", ("circuit", "lagoon"), 64, -22, 6),
    ("west_postern", ("court", "hexwood"), -44, 72, 6),
    ("east_postern", ("court", "circuit"), 44, 72, 6),
]

# Culling (web/src/core/world.js `vis`). A land's street-level scenery is drawn when the camera is inside
# the land, in a land that lists it under SEES, or within REVEAL metres of its footprint. SKY pieces
# (nk.sky / vis="sky") are always drawn.
REVEAL = {"hub": 34, "court": 26, "hexwood": 26, "circuit": 26, "lagoon": 26, "revue": 26}
SEES = {"hub": [], "court": [], "hexwood": [], "circuit": [], "lagoon": [], "revue": []}

SPAWN = (0.0, -95.0, math.pi)  # x, y, yaw (faces north)


def portal(pid):
    for p in PORTALS:
        if p[0] == pid:
            return {"id": p[0], "zones": p[1], "x": p[2], "y": p[3], "z": base(p[2], p[3]), "width": p[4]}
    raise KeyError(pid)


def zone_at(x, y):
    for z in ORDER:
        for x0, x1, y0, y1 in ZONES[z]:
            if x0 <= x <= x1 and y0 <= y <= y1:
                return z
    return None


def inside(zone, x, y, margin=0.0):
    return any(x0 - margin <= x <= x1 + margin and y0 - margin <= y <= y1 + margin for x0, x1, y0, y1 in ZONES[zone])


def _edges(rect):
    x0, x1, y0, y1 = rect
    return [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]


def _overlap(e, f):
    """Shared part of two axis-aligned segments, or None."""
    (ax, ay), (bx, by) = e
    (cx, cy), (dx, dy) = f
    if ax == bx and cx == dx and ax == cx:
        lo, hi = max(min(ay, by), min(cy, dy)), min(max(ay, by), max(cy, dy))
        return ((ax, lo), (ax, hi)) if hi - lo > 1e-6 else None
    if ay == by and cy == dy and ay == cy:
        lo, hi = max(min(ax, bx), min(cx, dx)), min(max(ax, bx), max(cx, dx))
        return ((lo, ay), (hi, ay)) if hi - lo > 1e-6 else None
    return None


_seams = {}


def seams(zone):
    """Border segments this land shares with another land: [((x, y), (x, y), other_zone)]."""
    if zone not in _seams:
        out = []
        for r in ZONES[zone]:
            for e in _edges(r):
                for other, rects in ZONES.items():
                    if other == zone:
                        continue
                    for q in rects:
                        for f in _edges(q):
                            o = _overlap(e, f)
                            if o:
                                out.append((o[0], o[1], other))
        _seams[zone] = out
    return _seams[zone]


def seam_distance(zone, x, y):
    """Distance from (x, y) to the nearest border shared with another land."""
    best = 1e9
    for (ax, ay), (bx, by), _ in seams(zone):
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
        best = min(best, math.hypot(x - ax - dx * t, y - ay - dy * t))
    return best


def layout():
    """The same data for the web (three space: x east, z = -north)."""
    def rect3(r):
        x0, x1, y0, y1 = r
        return [x0, x1, -y1, -y0]  # x0, x1, z0, z1
    return {
        "bounds": rect3(BOUNDS),
        "order": ORDER,
        "zones": {z: {"rects": [rect3(r) for r in ZONES[z]], "reveal": REVEAL[z], "sees": SEES[z]} for z in ORDER},
        "portals": [{"id": p[0], "zones": list(p[1]), "pos": [p[2], round(base(p[2], p[3]), 3), -p[3]], "width": p[4]}
                    for p in PORTALS],
        "spawn": {"pos": [SPAWN[0], round(base(SPAWN[0], SPAWN[1]), 3), -SPAWN[1]], "yaw": SPAWN[2]},
    }


def write_layout():
    path = os.path.join(ROOT, "web", "data", "layout.json")
    with open(path, "w") as f:
        json.dump(layout(), f, indent=1)
    return path


if __name__ == "__main__":
    print("wrote", write_layout())
    for z in ORDER:
        print(z, [(a, b, o) for a, b, o in seams(z)])
