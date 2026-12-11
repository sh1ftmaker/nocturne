"""asset_theatre: the parametric building family of THE VELVET REVUE (theatre fronts, supper clubs, the theatre
palace, the rotunda bar, and street rows of theatres). Cream stone, crimson, gold, warm white bulbs.

    theatre(x, y, z, yaw=0.0, scale=1.0, group=None, **params) -> dict
    supper_club(x, y, z, yaw=0.0, ...)                          -> dict
    palace(x, y, z, yaw=0.0, ...)                               -> dict
    rotunda(x, y, z, yaw=0.0, ...)                              -> dict
    row(points, z=0.0, seed=1, side="left", ...)                -> list of theatre dicts
    build(x, y, z, yaw=0.0, scale=1.0, group=None, kind="theatre", **params)  (ASSETS.md entry point)

Placement (nk convention): (x, y, z) = the centre of the FRONT wall line at street level (rotunda: the centre of
the drum). yaw 0 = the front faces SOUTH (-Y); yaw pi/2 faces east. The body runs back (+Y before yaw).
Geometry only through nk; no colliders, marks or walk surfaces: every result carries what the land needs to add
them ("walk" convex polygons for nk.walk / nk.deck, "stairs" runs foot/head/width for nk.walk, "rails" segments
for colliders, "footprint" polygon for the building collider, "doors", "posters" rectangles for BILLBOARD marks,
"blade" sign faces for nk.sign, "bulbs" polylines). All points are world (x, y, z); "yaw" fields are world yaws;
"aim" fields are world unit vectors.

Bulbs: small emissive tetrahedra on material "revue_bulb" (steady) or "revue_bulb_chase0/1/2" (marquee edges and
blade signs: consecutive bulbs cycle 0, 1, 2 so a lighting system can chase by animating the three materials).
Every run is also returned as a polyline: {"kind", "pts", "pitch", "chase"}.

Windows (the shared treatment, `window()`): a real recess cut in the wall (jambs, arched soffit, sill), an
architrave and sill ledge, a glazed back plane in three emissive bands (hot amber at the sill, orange, dark at the
head: "revue_pane_hot/mid/head"), gold mullions and fanlight bars, tied-back crimson curtains and a swagged
valance, sometimes a guest silhouette or a chandelier. Unlit windows (seeded, `lit` = fraction lit) get dark glass
"revue_pane_dark" and drawn curtains.

THEATRE parameters (ranges; bays are ADDED, never stretched):
  width 12..30 (18)   depth 18..40 (26)   storeys 2..4 (3)   ground_h 5.4..6.5 (5.8)   storey_h 3.6..4.6 (4.0)
  bay 3.0..4.2 (3.5)  target bay width; bays per side = round(free width / 2 / bay)
  entrance: centre bay 4.4 m, double doors 3.0 m clear x 3.2 m clear (mascots) under a lit fanlight
  marquee_bays 1|3|5 (3)  marquee_depth 2.4..4 (3.0)  marquee_shape "flat"|"bowed"|"chevron"  marquee_z 3.8..4.6
  blade_side -1|0|1 (1)  blade_h 5..14 (auto)  blade_shape "rect"|"pennant"|"arch"|"tower"  blade_out 1.4..2.4
  crest "fan"|"crown"|"mask"|"shell"|"none" (fan)   crest_size 0.6..1.5
  posters 0..4 (2) poster cases in the ground bays beside the doors
  roof "mansard"|"dome"|"flat" (mansard)   terrace bool (False): walkable roof over the front block (lobby)
  terrace_stair -1|0|1 (0): a dog-leg stair up the exposed side, flights stair_w wide (3.0, mascot clear)
  fly_extra 3..10 (6) fly tower height above the cornice   colour "crimson"|"pink"|"cream"|"black_gold"
  party (left_h, right_h) heights of abutting neighbours (0 = side exposed; row() fills it); party_d depths
  lit 0..1 (0.8)  bulb_pitch 0.3..0.6 (0.36)  seed  lod 0 (full, 3k..6k tris) | 1 (about 800)
SUPPER CLUB: width 14..40 (24) depth 8..16 (11) storeys 1..2 (1) bay 3.2..4.6 (3.8) barrels 1..6 (auto)
  terrace_frac 0.3..0.6 (0.45) tables 1..8 (auto) umbrellas bool, awning "scallop"|"flat", door_bays (centre)
PALACE: width 24..70 (58) depth 10..24 (12) terrace_z 6..14 (10) bay 3.2..4.5 (3.6)
  colonnade (u0, u1) local x range or None (default the middle 40%), colonnade_depth 2.5..4 (3.2)
  front_base [(u0, u1, dz)] facade stretches whose base is dz lower (a sunken yard in front)
  domes [(u, v, r)] local x, local y, radius (3 domes default, r 6.5 / 4.2 / 3.0; drum and dome from r)
  stair_u (local x of the grand stair), stair_w 3..6 (4.0), stair_base dz of its foot (0), stair_run (auto)
  niches 0..12 (auto) statue niches, mirrors bool, sockets 4..6 searchlight sockets
ROTUNDA: r 4..9 (7) storeys 1..2 (2) storey_h 4..5.5 (4.6) bays 8..16 (12) doors 1..3 (1) balcony bool
  dome_rise 0.7..1.3 (1.0) crown_n 12..32 (20) bulb crown spikes
ROW: points (street frontage polyline, 2D), side "left"|"right" (which side of travel the buildings stand),
  width (lo, hi), depth (lo, hi), storeys (lo, hi), seed; any theatre parameter as a default for all.
  Neighbours share party walls; no two neighbours share crest or colour.

Preview: blender -b --factory-startup -P blender/scripts/asset_theatre.py -- --preview <dir>
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import asset_common as A  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

PI, TAU = math.pi, math.tau
GILT = A.GILT

# ---------------------------------------------------------------- materials
IVORY = nk.mat_def("revue_ivory", "#efdcc4", 0.62, 0.0)
CRIMSON_ST = nk.mat_def("revue_crimson", "#8c1a2f", 0.55, 0.0)
ROSE = nk.mat_def("revue_rose", "#d98d9b", 0.6, 0.0)
NOIR = nk.mat_def("revue_noir", "#1b121b", 0.3, 0.2)
NOIR_ROOF = nk.mat_def("revue_roof_noir", "#231622", 0.35, 0.4)
LACQUER = nk.mat_def("revue_lacquer", "#a3122b", 0.28, 0.1)
PAVING = nk.mat_def("revue_paving", "#cdbba8", 0.4, 0.0)
PANE_HOT = nk.mat_def("revue_pane_hot", "#ffc27a", 0.35, 0.0, "#ffa040", 2.6)
PANE_MID = nk.mat_def("revue_pane_mid", "#e88a3c", 0.35, 0.0, "#e0702a", 1.5)
PANE_HEAD = nk.mat_def("revue_pane_head", "#a8401e", 0.35, 0.0, "#94301a", 0.7)
PANE_DARK = nk.mat_def("revue_pane_dark", "#2a1624", 0.08, 0.3, "#3a1022", 0.15)
SIL = nk.mat_def("revue_silhouette", "#1a0b12", 0.9, 0.0)
BULB = nk.mat_def("revue_bulb", "#fff3d6", 0.4, 0.0, "#ffd27a", 8.0)
CHASE = [nk.mat_def(f"revue_bulb_chase{i}", "#fff3d6", 0.4, 0.0, "#ffd27a", 8.0) for i in range(3)]
SOFFIT = nk.mat_def("revue_soffit", "#ffe4b8", 0.5, 0.0, "#ffbf6a", 1.6)
POSTER = nk.mat_def("revue_poster", "#f4dcc0", 0.5, 0.0, "#ffcf90", 1.0)
MIRROR = nk.mat_def("revue_mirror", "#dfe6f2", 0.04, 1.0, "#3a3550", 0.25)
LANTERN = nk.mat_def("revue_lantern", "#ffe0a0", 0.4, 0.0, "#ffc060", 4.0)
BOARD = nk.mat_def("revue_letterboard", "#fff2dc", 0.5, 0.0, "#ffe2b0", 1.3)

PALETTES = {
    #             body        pilaster   trim  accent (fascia, blade)  roof        base          reveal
    "crimson":    (CRIMSON_ST, IVORY,    GILT, LACQUER,  "roof_red", "marble_dark", IVORY),
    "pink":       (ROSE,       IVORY,    GILT, "velvet_red", "roof_red", "marble_dark", IVORY),
    "cream":      (IVORY,      "marble", GILT, LACQUER,  "roof_red", "marble_dark", "marble"),
    "black_gold": (NOIR,       GILT,     GILT, NOIR,     NOIR_ROOF,  NOIR,         GILT),
}
COLOURS = tuple(PALETTES)
CRESTS = ("fan", "crown", "mask", "shell")


class Pal:
    def __init__(self, name):
        self.name = name
        self.body, self.pil, self.trim, self.accent, self.roof, self.base, self.reveal = PALETTES[name]


# ---------------------------------------------------------------- build context
class Ctx:
    """Per-model state: seeded randomness, lod, and the bulb runs collected for the result."""

    def __init__(self, seed, lod=0, lit=0.8, pitch=0.36, level=0):
        self.rng = random.Random(seed)
        self.lod = lod
        self.lit = lit
        self.level = level                    # 0 full .. 5: detail stepped down to meet the triangle budget
        self.pitch = pitch * (1 + 0.2 * level)
        self.runs = []
        self.nbulbs = 0


_C = Ctx(1)


def _newell(P):
    n = Vector((0, 0, 0))
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def poly(pts, mat, out=None, smooth=False):
    """One convex polygon; if `out` is given the winding is fixed so the face looks along it."""
    P = [Vector(p) for p in pts]
    if out is not None and _newell(P).dot(Vector(out)) < 0:
        P = P[::-1]
    nk.add(P, [list(range(len(P)))], mat, None, smooth)


def prism(base_pts, h, mat, top=True, bottom=False):
    """Vertical prism over a convex CCW outline [(x, y, z)]."""
    n = len(base_pts)
    B = [Vector(p) for p in base_pts]
    T = [p + Vector((0, 0, h)) for p in B]
    faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    if top:
        faces.append(list(range(n, 2 * n)))
    if bottom:
        faces.append(list(range(n - 1, -1, -1)))
    nk.add(B + T, faces, mat)


# ---------------------------------------------------------------- bulbs
def bulb(p, r=0.1, mat=BULB):
    """A 4-triangle bulb: a bright point that blooms (tetrahedron, point up)."""
    x, y, z = p
    k = r * 0.94
    v = [(x, y, z + r), (x + k, y, z - r / 3), (x - k / 2, y + k * 0.866, z - r / 3), (x - k / 2, y - k * 0.866, z - r / 3)]
    nk.add(v, [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 3, 2]], mat)
    _C.nbulbs += 1


def gem(p, r, mat=BULB):
    """An 8-triangle octahedral bulb for accents (finials, star tips, jewels)."""
    x, y, z = p
    v = [(x + r, y, z), (x - r, y, z), (x, y + r, z), (x, y - r, z), (x, y, z + r * 1.3), (x, y, z - r * 1.3)]
    nk.add(v, [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]], mat)


def _resample(pts, step):
    P = [Vector(p) for p in pts]
    out, carry = [], step / 2
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        if L < 1e-6:
            continue
        s = carry
        while s < L - 1e-6:
            out.append(a.lerp(b, s / L))
            s += step
        carry = s - L
    return out


def bulbs(pts, kind="trim", pitch=None, r=0.1, chase=False, record=True, rel=1.0):
    """A run of bulbs along a polyline (local coordinates); records the run for the result. pitch in metres
    (stretched with the detail level), or rel x the model's base pitch."""
    pitch = (pitch * (1 + 0.2 * _C.level) if pitch else _C.pitch * rel) * (1.8 if _C.lod else 1.0)
    pts = [tuple(Vector(p)) for p in pts]
    for i, q in enumerate(_resample(pts, pitch)):
        bulb(q, r * (1.4 if _C.lod else 1.0), CHASE[i % 3] if chase else BULB)
    if record:
        _C.runs.append({"kind": kind, "pts": [tuple(round(c, 3) for c in p) for p in pts], "pitch": round(pitch, 3),
                        "chase": chase})


def strip(a, b, mat=BULB, w=0.12, kind="trim"):
    """lod: a thin emissive bar standing in for a bulb run (seen from afar)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    nk.box((d.length, w, w), (a + b) / 2 - Vector((0, 0, w / 2)), mat, yaw=math.atan2(d.y, d.x))
    _C.runs.append({"kind": kind, "pts": [tuple(a), tuple(b)], "pitch": 0.0, "chase": False})


def arc_pts(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


# ---------------------------------------------------------------- facade frames
class Fac:
    """A wall plane: u along it (viewer's right when facing it), d INTO the wall (face at d=0, outside d<0), z up."""

    def __init__(self, M):
        self.M = M
        self.yaw = M.to_euler().z
        self.out = (M.to_3x3() @ Vector((0, -1, 0)))

    def p(self, u, d, z):
        return self.M @ Vector((u, d, z))

    def face(self, uz, d, mat, smooth=False):
        """Polygon from (u, z) points at depth d, facing out of the wall."""
        poly([self.p(u, d, z) for u, z in uz], mat, self.out, smooth)

    def box(self, u, d, z, su, sd, sz, mat):
        """Box with its base centred at (u, d, z), su along the wall, sd in depth."""
        nk.box((su, sd, sz), self.p(u, d, z), mat, yaw=self.yaw)

    def bar(self, u0, z0, u1, z1, d, t=0.05, th=0.06, mat=GILT, sides=False):
        """A slim glazing bar or rod: its front face (and two sides if asked)."""
        a, b = Vector((u0, z0)), Vector((u1, z1))
        L = (b - a).length
        if L < 1e-4:
            return
        n = Vector((-(b.y - a.y), b.x - a.x)) / L * t
        q = [a - n, b - n, b + n, a + n]
        self.face([(v.x, v.y) for v in q], d - th, mat)
        for e0, e1 in ((q[0], q[1]), (q[2], q[3])) if sides else ():
            poly([self.p(e0.x, d - th, e0.y), self.p(e1.x, d - th, e1.y), self.p(e1.x, d, e1.y), self.p(e0.x, d, e0.y)], mat)

    def slab(self, uz, d0, d1, mat, edge=None):
        """Prism from a convex (u, z) outline between depths d0 (front) and d1."""
        n = len(uz)
        F = [self.p(u, d0, z) for u, z in uz]
        B = [self.p(u, d1, z) for u, z in uz]
        poly(F, mat, self.out)
        poly(B, mat, -self.out)
        c = sum(F, Vector()) / n
        for i in range(n):
            j = (i + 1) % n
            q = [F[i], F[j], B[j], B[i]]
            mid = (F[i] + F[j]) / 2
            poly(q, edge or mat, mid - c)


def facade(x, y, z, yaw):
    return Fac(Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z"))


FRONT = None


def opening(uc, w, sill, spring, kind="arch", seg=6):
    """Outline (u, z) of an opening: up the left jamb, over the head, down the right jamb."""
    ul, ur = uc - w / 2, uc + w / 2
    if kind == "rect":
        return [(ul, sill), (ul, spring), (ur, spring), (ur, sill)]
    pts = [(ul, sill), (ul, spring)]
    pts += [(uc + w / 2 * math.cos(PI - PI * k / seg), spring + w / 2 * math.sin(PI - PI * k / seg)) for k in range(1, seg)]
    return pts + [(ur, spring), (ur, sill)]


def wall_with_hole(F, u0, u1, z0, z1, ol, mat):
    """The wall of one bay-storey cell with an opening cut in it (all quads)."""
    ul, sill = ol[0]
    ur = ol[-1][0]
    spring = ol[1][1]
    if sill > z0 + 1e-3:
        F.face([(u0, z0), (u1, z0), (u1, sill), (u0, sill)], 0, mat)
    if ul > u0 + 1e-3:
        F.face([(u0, sill), (ul, sill), (ul, spring), (u0, spring)], 0, mat)
        F.face([(u0, spring), (ul, spring), (ul, z1), (u0, z1)], 0, mat)
    if u1 > ur + 1e-3:
        F.face([(ur, sill), (u1, sill), (u1, spring), (ur, spring)], 0, mat)
        F.face([(ur, spring), (u1, spring), (u1, z1), (ur, z1)], 0, mat)
    head = ol[1:-1]
    for a, b in zip(head, head[1:]):
        if z1 - max(a[1], b[1]) > 1e-3:
            F.face([a, b, (b[0], z1), (a[0], z1)], 0, mat)


def window(F, uc, w, sill, spring, cell=None, wall=IVORY, reveal=IVORY, frame=GILT, kind="arch", lit=None,
           depth=0.38, detail=2, curtains=True, chandelier=None, seg=8):
    """The Revue window: recess, architrave, banded emissive glass, mullions, curtains, silhouettes.
    cell = (u0, u1, z0, z1) also builds the wall around the opening. detail 2 full, 1 no drapes, 0 flat."""
    rng = _C.rng
    if lit is None:
        lit = rng.random() < _C.lit
    if _C.lod:
        detail = 0
    lv = _C.level
    upper = sill > 3.0
    nosil = lv >= 2 and upper
    if nosil or lv >= 3:
        chandelier = False
    if (lv >= 5 and upper) or lv >= 6:
        detail = min(detail, 1)
    seg = (seg if lv < 7 else min(seg, 6)) if detail else 4
    r = w / 2
    ol = opening(uc, w, sill, spring, kind, seg)
    ul, ur = uc - r, uc + r
    apex = spring + (r if kind != "rect" else 0.0)
    if cell:
        wall_with_hole(F, *cell, ol, wall)
    D = depth if detail else 0.12
    # the reveal: jambs, soffit and the sill, facing into the opening
    loop = ol + [ol[0]]
    for a, b in zip(loop, loop[1:]):
        poly([F.p(a[0], 0, a[1]), F.p(a[0], D, a[1]), F.p(b[0], D, b[1]), F.p(b[0], 0, b[1])], reveal)
    # the glass in three bands (hot at the sill, dark at the head)
    if lit:
        hb = sill + 0.5 * (spring - sill)
        F.face([(ul, sill), (ur, sill), (ur, hb), (ul, hb)], D, PANE_HOT)
        F.face([(ul, hb), (ur, hb), (ur, spring), (ul, spring)], D, PANE_MID)
        if kind != "rect":
            F.face([(ur, spring)] + ol[-3:1:-1] + [(ul, spring)], D, PANE_HEAD)
    else:
        F.face([(ul, sill), (ur, sill), (ur, spring), (ul, spring)], D, PANE_DARK)
        if kind != "rect":
            F.face([(ur, spring)] + ol[-3:1:-1] + [(ul, spring)], D, PANE_DARK)
    # architrave: a raised band round the head and jambs, a keystone, a sill ledge
    fw = 0.15 if w < 2.6 else 0.2
    outer = [(ul - fw, sill), (ul - fw, spring)]
    if kind != "rect":
        outer += [(uc + (r + fw) * math.cos(PI - PI * k / seg), spring + (r + fw) * math.sin(PI - PI * k / seg)) for k in range(1, seg)]
    outer += [(ur + fw, spring), (ur + fw, sill)]
    inner = ol
    for k in range(len(inner) - 1):
        a, b, c, d = inner[k], inner[k + 1], outer[k + 1], outer[k]
        F.face([d, c, b, a], -0.035, frame)
    if detail:
        su0, su1 = uc - r - 0.25, uc + r + 0.25
        F.face([(su0, sill - 0.14), (su1, sill - 0.14), (su1, sill), (su0, sill)], -0.2, frame)
        poly([F.p(su0, -0.2, sill), F.p(su1, -0.2, sill), F.p(su1, 0, sill), F.p(su0, 0, sill)], frame, (0, 0, 1))
        if kind != "rect" and w >= 1.4:
            F.face([(uc - 0.16, apex - 0.05), (uc + 0.16, apex - 0.05), (uc + 0.24, apex + fw + 0.24), (uc - 0.24, apex + fw + 0.24)],
                   -0.08, frame)
    if detail == 0:
        F.bar(uc, sill, uc, apex, D, 0.04, 0.02)
        return lit
    # mullions and fanlight bars
    dm = D - 0.02
    F.bar(uc, sill, uc, apex, dm)
    F.bar(ul, spring, ur, spring, dm)
    if kind != "rect":
        for a in (PI / 4, 3 * PI / 4):
            F.bar(uc, spring, uc + r * math.cos(a), spring + r * math.sin(a), dm, 0.035)
    if w > 2.3:
        for s in (-1, 1):
            F.bar(uc + s * r / 2, sill, uc + s * r / 2, spring + (r * 0.866 if kind != "rect" else 0), dm, 0.04)
    else:
        F.bar(ul, sill + (spring - sill) * 0.45, ur, sill + (spring - sill) * 0.45, dm, 0.03)
    if detail < 2 or not curtains:
        return lit
    # curtains: tied back when lit, drawn when dark; a swagged valance at the springing
    dc = D - 0.12
    hr = spring - sill
    if lit:
        for s in (-1, 1):
            e = uc + s * r
            F.face([(e, sill), (e - s * 0.13 * w, sill), (e - s * 0.34 * w, spring + 0.05), (e, spring + 0.05)], dc, "velvet_red")
    else:
        F.face([(ul, sill), (uc, sill), (uc, spring + 0.1), (ul, spring + 0.1)], dc, "velvet_red")
        F.face([(uc, sill), (ur, sill), (ur, spring + 0.1), (uc, spring + 0.1)], dc, "velvet_red")
    if kind != "rect":
        zt = spring + 0.32 * r
        hw = r * 0.94
        sag = [(uc - hw + 2 * hw * i / 4, spring - 0.05 - 0.22 * r * math.sin(PI * i / 4)) for i in range(5)]
        F.face(sag + [(uc + hw, zt), (uc - hw, zt)], dc - 0.02, "velvet_red")
    if not lit:
        return lit
    roll = rng.random()
    if chandelier or (chandelier is None and w >= 2.2 and roll < 0.75):
        cz = spring + 0.1 * r
        dz = D - 0.28
        ring = [(uc + 0.32 * w * math.cos(TAU * i / 6), dz + 0.12 * math.sin(TAU * i / 6)) for i in range(6)]
        for u, dd in ring:
            bulb(F.p(u, dd, cz - 0.35), 0.06)
        gem(F.p(uc, dz, cz - 0.6), 0.07)
        F.bar(uc, cz - 0.3, uc, apex, dz, 0.015, 0.015)
    elif roll < 0.4 and not nosil:
        # a guest silhouette against the glow
        su = uc + rng.uniform(-0.25, 0.25) * w
        sh = sill + min(0.55, hr * 0.4)
        F.face([(su - 0.2, sill), (su + 0.2, sill), (su + 0.26, sh), (su - 0.26, sh)], D - 0.05, SIL)
        hz = sh + 0.22
        F.face([(su + 0.11 * math.cos(TAU * i / 6), hz + 0.13 * math.sin(TAU * i / 6)) for i in range(6)], D - 0.05, SIL)
    return lit


def door(F, uc, cell, pal, w=3.0, h=3.2, fan=True, seg=6):
    """A glazed double door 3.0 m clear x 3.2 m clear (mascots) under a lit fanlight, in a recess. Its sill is
    the bottom of `cell`."""
    z0 = cell[2]
    if abs(z0) > 1e-6:
        G = Fac(F.M @ Matrix.Translation((0, 0, z0)))
        return door(G, uc, (cell[0], cell[1], 0.0, cell[3] - z0), pal, w, h, fan, seg)
    spring = h + 0.12
    ol = opening(uc, w, 0.0, spring, "arch" if fan else "rect", seg)
    wall_with_hole(F, *cell, ol, pal.body)
    D = 0.5 if not _C.lod else 0.15
    loop = ol
    for a, b in zip(loop, loop[1:]):
        poly([F.p(a[0], 0, a[1]), F.p(a[0], D, a[1]), F.p(b[0], D, b[1]), F.p(b[0], 0, b[1])], pal.reveal)
    r = w / 2
    for s in (-1, 1):
        a, b = uc + s * 0.02, uc + s * r
        F.face(sorted([(a, 0), (b, 0)]) + sorted([(a, h), (b, h)], reverse=True), D, "wood_dark" if pal.name != "black_gold" else NOIR)
        if not _C.lod:
            m0, m1 = min(a, b) + 0.22, max(a, b) - 0.22
            F.face([(m0, 1.1), (m1, 1.1), (m1, h - 0.3), (m0, h - 0.3)], D - 0.02, PANE_HOT)
            F.bar(m0, 2.15, m1, 2.15, D - 0.03, 0.03, 0.02)
            F.bar(uc + s * 0.12, 0.95, uc + s * 0.12, 1.45, D - 0.05, 0.03, 0.04)
    F.face([(uc - r, h), (uc + r, h), (uc + r, spring), (uc - r, spring)], D - 0.01, GILT)
    if fan:
        F.face([(uc + r, spring)] + ol[-3:1:-1] + [(uc - r, spring)], D, PANE_HOT)
        if not _C.lod:
            for k in range(1, 6):
                a = PI * k / 6
                F.bar(uc, spring, uc + r * math.cos(a), spring + r * math.sin(a), D - 0.02, 0.03)
    # architrave
    fw = 0.22
    outer = [(uc - r - fw, 0)] + ([(uc + (r + fw) * math.cos(PI - PI * k / seg), spring + (r + fw) * math.sin(PI - PI * k / seg))
                                   for k in range(seg + 1)] if fan else [(uc - r - fw, spring + fw), (uc + r + fw, spring + fw)])
    outer += [(uc + r + fw, 0)]
    inner = [ol[0]] + ol[1:-1] + [ol[-1]]
    if len(inner) == len(outer):
        for k in range(len(inner) - 1):
            F.face([outer[k], outer[k + 1], inner[k + 1], inner[k]], -0.08, pal.trim)


# ---------------------------------------------------------------- small set pieces
def finial(p, s=1.0, mat=GILT):
    """A gilt urn with a bulb flame."""
    x, y, z = p
    if _C.lod:
        gem((x, y, z + 0.4 * s), 0.14 * s)
        return
    nk.lathe([(0.2 * s, 0), (0.1 * s, 0.14 * s), (0.26 * s, 0.4 * s), (0.08 * s, 0.68 * s)], (x, y, z), mat, seg=6)
    gem((x, y, z + 0.86 * s), 0.12 * s)


def star_pts(cx, cz, r, n=5, inner=0.45):
    return [(cx + (r if i % 2 == 0 else r * inner) * math.cos(PI / 2 + i * PI / n),
             cz + (r if i % 2 == 0 else r * inner) * math.sin(PI / 2 + i * PI / n)) for i in range(2 * n)]


def star(F, cx, cz, r, d, mat=GILT):
    """A five-point star slab (split into five convex kites)."""
    pts = star_pts(cx, cz, r)
    for i in range(5):
        a, b, c = pts[(2 * i - 1) % 10], pts[2 * i], pts[2 * i + 1]
        F.slab([(cx, cz), c, b, a][::-1], d - 0.06, d + 0.06, mat)


def balustrade(a, b, z, mat=IVORY, cap=GILT, pitch=0.5, lamps=4.0, h=1.0, solid=False, rails=None, lamp_kind="globe"):
    """A rail from a to b (local 2D) on z: plinth, balusters (3-sided), handrail, gilt cap; piers with lamps.
    Appends the segment to `rails` (for the land's colliders)."""
    A2, B2 = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
    d = B2 - A2
    L = d.length
    if L < 0.3:
        return
    yaw = math.atan2(d.y, d.x)
    mid = (A2 + B2) / 2
    if rails is not None:
        rails.append((tuple(A2), tuple(B2)))
    if solid or _C.lod:
        nk.box((L, 0.3, h * 0.92), mid, mat, yaw=yaw)
    else:
        nk.box((L, 0.32, 0.16), mid, mat, yaw=yaw)
        n = max(1, int(L / pitch))
        u = d / L
        sd = Vector((-u.y, u.x, 0))
        for i in range(n):
            p = A2 + d * ((i + 0.5) / n)
            tri = [p + (u * math.cos(k * TAU / 3) + sd * math.sin(k * TAU / 3)) * 0.065 for k in range(3)]
            P0 = [p + (t - p) * 1.4 + Vector((0, 0, 0.16)) for t in tri]
            P2 = [t + Vector((0, 0, h - 0.14)) for t in tri]
            for k in range(3):
                j = (k + 1) % 3
                nk.add([P0[k], P0[j], P2[j], P2[k]], [[0, 1, 2, 3]], mat)
    nk.box((L + 0.04, 0.34, 0.12), mid + Vector((0, 0, h - 0.14)), mat, yaw=yaw)
    nk.box((L, 0.12, 0.05), mid + Vector((0, 0, h - 0.02)), cap, yaw=yaw)
    if lamps:
        m = max(1, int(round(L / lamps)))
        for i in range(m + 1):
            p = A2 + d * (i / m)
            nk.box((0.4, 0.4, h + 0.08), p, mat, yaw=yaw)
            if _C.lod:
                continue
            if lamp_kind == "globe" and i % 2 == 0:
                nk.cyl(0.035, 0.9, p + Vector((0, 0, h + 0.08)), cap, seg=3, smooth=False, caps=False)
                for k in (-1, 0, 1):
                    q = p + Vector((0.22 * k * math.cos(yaw), 0.22 * k * math.sin(yaw), h + 0.98 + (0.14 if k == 0 else 0)))
                    bulb(q, 0.14)
            else:
                bulb(p + Vector((0, 0, h + 0.26)), 0.13)


def steps(foot, head, width, tread_mat, riser_mat, rise=0.16, solid_to=None, cheeks=(True, True), cheek_mat=IVORY,
          out=None, cheek_bulbs=True, slab=None):
    """A straight flight from foot (x, y, z) to head (x, y, z): treads, risers, a solid body, cheek walls with
    gilt rails and bulbs. Records {"foot", "head", "width"} and its walk quad into `out`."""
    a, b = Vector(foot), Vector(head)
    flat = Vector((b.x - a.x, b.y - a.y, 0))
    L = flat.length
    dv = flat / L
    sv = Vector((-dv.y, dv.x, 0)) * (width / 2)
    n = max(1, int(round((b.z - a.z) / rise)))
    run, h = L / n, (b.z - a.z) / n
    zb = a.z - 0.3 if solid_to is None else solid_to
    if _C.lod:
        poly([a - sv, a + sv, b + sv, b - sv], tread_mat, (0, 0, 1))
    else:
        for i in range(n):
            p0 = a + dv * (run * i)
            p1 = p0 + dv * run
            z0, z1 = a.z + h * i, a.z + h * (i + 1)
            poly([Vector((p0.x, p0.y, z0)) - sv, Vector((p0.x, p0.y, z0)) + sv, Vector((p0.x, p0.y, z1)) + sv,
                  Vector((p0.x, p0.y, z1)) - sv], riser_mat, -dv)
            poly([Vector((p0.x, p0.y, z1)) - sv, Vector((p0.x, p0.y, z1)) + sv, Vector((p1.x, p1.y, z1)) + sv,
                  Vector((p1.x, p1.y, z1)) - sv], tread_mat, (0, 0, 1))
    if slab:
        # a flying flight: a sloped slab `slab` thick with a gilt string along its soffit edge
        dz = Vector((0, 0, slab))
        for s in (-1, 1):
            e = sv * s
            poly([a + e - dz, b + e - dz, b + e, a + e], cheek_mat, e)
            nk.tube([a + e * 1.02 - dz * 0.9, b + e * 1.02 - dz * 0.9], 0.05, GILT, sides=3)
        poly([a - sv - dz, a + sv - dz, b + sv - dz, b - sv - dz], cheek_mat, (0, 0, -1))
    else:
        # the solid body: two side faces (sawtooth simplified to the pitch line) and the back
        for s in (-1, 1):
            e = sv * s
            poly([Vector((a.x, a.y, zb)) + e, Vector((b.x, b.y, zb)) + e, Vector((b.x, b.y, b.z)) + e, Vector((a.x, a.y, a.z)) + e],
                 cheek_mat, e)
        poly([Vector((b.x, b.y, zb)) - sv, Vector((b.x, b.y, zb)) + sv, b + sv, b - sv], cheek_mat, dv)
    for s, on in zip((-1, 1), cheeks):
        if not on:
            continue
        e = sv * s * (1 + 0.16 / (width / 2))
        p, q = a + e, b + e
        # sloped parapet: a prism along the flight
        t = 0.28
        o = sv.normalized() * s * t / 2
        lo_a, lo_b = Vector((p.x, p.y, a.z - 0.05)), Vector((q.x, q.y, b.z - 0.05))
        hi_a, hi_b = lo_a + Vector((0, 0, 1.0)), lo_b + Vector((0, 0, 1.0))
        poly([lo_a + o, lo_b + o, hi_b + o, hi_a + o], cheek_mat, o)
        poly([lo_a - o, lo_b - o, hi_b - o, hi_a - o], cheek_mat, -o)
        poly([hi_a - o, hi_a + o, hi_b + o, hi_b - o], GILT, (0, 0, 1))
        if cheek_bulbs:
            bulbs([hi_a + Vector((0, 0, 0.1)), hi_b + Vector((0, 0, 0.1))], "stair", 0.5)
        if out is not None:
            out["rails"].append((tuple(p), tuple(q)))
    if out is not None:
        out["stairs"].append({"foot": tuple(a), "head": tuple(b), "width": width, "risers": n})
        out["walk"].append([tuple(a - sv), tuple(a + sv), tuple(b + sv), tuple(b - sv)])
    return n


def dome(c, r, z, drum_h=None, rise=None, ribs=None, windows=None, pal=None, lantern=True, pennant=True,
         columns=True, crown_n=0, wdetail=1, rec=None, cheap=False):
    """A drum with arched lit windows and paired columns, a ribbed crimson dome with bulb-lined gold ribs, a gilt
    lantern and a pennant. c = (x, y) centre, r = drum radius, z = base. Returns the top z."""
    pal = pal or Pal("cream")
    x, y = c
    drum_h = drum_h or r * 0.85
    rise = rise or r * 1.1
    ribs = ribs or max(8, int(r * 2.2) // 2 * 2)
    windows = windows or max(6, int(r * 1.8))
    lod = _C.lod
    nseg = windows if lod else windows * 2
    nk.cyl(r + 0.35, 0.6, (x, y, z), pal.base if pal.name != "cream" else "marble", seg=max(8, windows), smooth=False)
    z0 = z + 0.6
    # the drum: one wall cell per window on a polygon
    for i in range(windows):
        a0, a1 = TAU * i / windows, TAU * (i + 1) / windows
        am = (a0 + a1) / 2
        chord = 2 * r * math.sin(PI / windows)
        mx, my = x + r * math.cos(PI / windows) * math.cos(am), y + r * math.cos(PI / windows) * math.sin(am)
        F = facade(mx, my, z0, am + PI / 2)
        ww = min(1.6, chord * 0.48)
        sill = drum_h * 0.18
        spring = drum_h - 0.55 - ww / 2
        if lod:
            F.face([(-chord / 2, 0), (chord / 2, 0), (chord / 2, drum_h), (-chord / 2, drum_h)], 0, pal.pil)
            F.face(opening(0, ww, sill, spring, "arch", 4), -0.02, PANE_HOT)
        else:
            window(F, 0, ww, sill, spring, cell=(-chord / 2, chord / 2, 0, drum_h), wall=pal.pil, reveal=pal.reveal,
                   frame=GILT, detail=wdetail, depth=0.3)
            if columns:
                for s in (-1, 1):
                    q = F.p(chord / 2 + s * 0.24, -0.34, 0)
                    nk.cyl(0.13 + r * 0.008, drum_h - 0.3, q, "marble", seg=6, smooth=False, caps=False)
                    if _C.level < 2:
                        nk.cyl(0.22, 0.25, q + Vector((0, 0, drum_h - 0.3)), GILT, seg=4, smooth=False, caps=False)
    zt = z0 + drum_h
    nk.cyl(r + 0.45, 0.42, (x, y, zt), pal.pil, seg=nseg, smooth=False)
    nk.cyl(r + 0.55, 0.14, (x, y, zt + 0.42), GILT, seg=nseg, smooth=False)
    if True:
        bulbs([(x + (r + 0.6) * math.cos(TAU * i / 32), y + (r + 0.6) * math.sin(TAU * i / 32), zt + 0.6) for i in range(33)],
              "dome_ring", 0.45)
    zb = zt + 0.56
    prof = [(r * 1.0, 0.0), (r * 1.02, 0.16), (r * 0.97, 0.38), (r * 0.82, 0.6), (r * 0.58, 0.8), (r * 0.3, 0.94), (r * 0.12, 1.0)]
    prof = [(rr, zz * rise) for rr, zz in prof]
    nk.lathe(prof, (x, y, zb), pal.roof, seg=ribs * (1 if lod else 2), smooth=True)
    for i in range(ribs):
        a = TAU * i / ribs
        line = [(x + (rr + 0.05) * math.cos(a), y + (rr + 0.05) * math.sin(a), zb + zz) for rr, zz in prof]
        if not lod and not cheap:
            nk.tube(line, 0.07 + r * 0.006, GILT, sides=4)
        elif not lod:
            nk.tube(line[:-2], 0.07, GILT, sides=3)
        bulbs(line, "dome_rib", 0.5 if r > 4 else 0.42)
    top = zb + rise
    if lantern:
        lr = max(0.5, r * 0.16)
        nk.cyl(lr * 1.3, 0.2, (x, y, top - 0.05), GILT, seg=8, smooth=False)
        nk.cyl(lr, lr * 1.6, (x, y, top + 0.15), LANTERN, seg=8, smooth=False)
        for i in range(8 if not lod else 0):
            a = TAU * i / 8
            nk.cyl(0.05, lr * 1.6, (x + lr * 1.05 * math.cos(a), y + lr * 1.05 * math.sin(a), top + 0.15), GILT, seg=4, smooth=False)
        nk.lathe([(lr * 1.35, 0), (lr * 1.1, lr * 0.5), (lr * 0.4, lr * 1.0), (0.04, lr * 1.6)], (x, y, top + 0.15 + lr * 1.6),
                 pal.roof, seg=8)
        top += 0.15 + lr * 3.2
    if crown_n:
        cz = zb + rise * 0.82
        cr = r * 0.62
        for i in range(crown_n):
            a = TAU * i / crown_n
            hh = r * 0.22 * (1.0 + 0.6 * (i % 2))
            p = (x + cr * math.cos(a), y + cr * math.sin(a), cz)
            q = (p[0], p[1], cz + hh)
            if not lod:
                nk.tube([p, q], 0.04, GILT, sides=3)
            bulbs([p, q], "crown", 0.28)
            gem((q[0], q[1], q[2] + 0.12), 0.12, BULB)
        nk.torus(cr, 0.07, (x, y, cz), GILT, seg=24, sides=4)
    nk.lathe([(0.12, 0), (0.05, 0.3), (0.14, 0.5), (0.03, 1.2)], (x, y, top), GILT, seg=6)
    gem((x, y, top + 1.3), 0.13, BULB)
    if pennant:
        h = max(1.6, r * 0.45)
        nk.cyl(0.04, h, (x, y, top + 1.2), GILT, seg=4, smooth=False)
        poly([(x, y, top + 1.2 + h), (x + h * 0.7, y + 0.1, top + 1.0 + h * 0.8), (x, y, top + 1.2 + h * 0.6)], "velvet_red")
        poly([(x, y, top + 1.2 + h), (x + h * 0.7, y + 0.1, top + 1.0 + h * 0.8), (x, y, top + 1.2 + h * 0.6)][::-1], "velvet_red")
        top += 1.2 + h
    return top


# ---------------------------------------------------------------- crests
def make_crest(F, kind, cz, Rc, pal, d=-0.1):
    """The crest over the entrance bay, standing on the attic at height cz (facade frame)."""
    if kind == "none":
        return cz
    lod = _C.lod
    t0, t1 = d - 0.14, d + 0.14
    if kind in ("fan", "shell"):
        n = 9 if kind == "fan" else 11
        for j in range(n):
            a0, a1 = PI * j / n, PI * (j + 1) / n
            k = 2 if lod else 3
            if kind == "fan":
                rim = [(Rc * math.cos(a0 + (a1 - a0) * t / k), cz + Rc * math.sin(a0 + (a1 - a0) * t / k)) for t in range(k + 1)]
                mat = pal.accent if j % 2 else pal.pil
                F.slab([(0, cz)] + rim, t0 + (0.0 if j % 2 else -0.05), t1, mat, edge=GILT)
            else:
                am = (a0 + a1) / 2
                lobe = [(Rc * math.cos(am) + Rc * math.sin((a1 - a0) / 2) * math.cos(am + b),
                         cz + Rc * math.sin(am) + Rc * math.sin((a1 - a0) / 2) * math.sin(am + b))
                        for b in [-PI / 2 + PI * i / k for i in range(k + 1)]]
                F.slab([(0, cz), (Rc * 0.98 * math.cos(a0), cz + Rc * 0.98 * math.sin(a0))] + lobe +
                       [(Rc * 0.98 * math.cos(a1), cz + Rc * 0.98 * math.sin(a1))], t0 + (0.08 if j % 2 else 0.0), t1,
                       pal.pil if j % 2 else pal.accent, edge=GILT)
            if not lod:
                F.bar(0, cz, Rc * math.cos(a0), cz + Rc * math.sin(a0), t0 - 0.02, 0.06, 0.05)
        if kind == "fan" and not lod:
            for j in range(n):
                am = PI * (j + 0.5) / n
                cx_, cz_ = (Rc + 0.18) * math.cos(am), cz + (Rc + 0.18) * math.sin(am)
                F.slab([(cx_ + 0.42 * math.cos(am + b), cz_ + 0.42 * math.sin(am + b)) for b in [-PI / 2 + PI * i / 4 for i in range(5)]],
                       d - 0.08, d + 0.08, GILT)
        out = Rc + (0.75 if kind == "fan" else 0.35)
        bulbs([F.p(out * math.cos(PI * i / 24), d - 0.22, cz + out * math.sin(PI * i / 24)) for i in range(25)], "crest", 0.34)
        bulbs([F.p(Rc * 0.42 * math.cos(PI * i / 12), d - 0.22, cz + Rc * 0.42 * math.sin(PI * i / 12)) for i in range(13)], "crest", 0.3)
        if kind == "fan":
            star(F, 0, cz + Rc + 1.2, 0.55, d)
            top = cz + Rc + 1.8
        else:
            F.slab([(-0.9, cz - 0.1), (0.9, cz - 0.1), (0.6, cz + 0.5), (-0.6, cz + 0.5)], t0 - 0.1, t1, GILT)
            gem(F.p(0, d - 0.3, cz + Rc + 0.45), 0.2)
            top = cz + Rc + 0.7
        gem(F.p(0, d - 0.35, cz + Rc * 0.2), 0.26, "neon_pink")
        return top
    if kind == "crown":
        w = Rc * 1.7
        hb = Rc * 0.38
        F.slab([(-w / 2, cz), (w / 2, cz), (w / 2, cz + hb), (-w / 2, cz + hb)], t0, t1, GILT)
        pts = 5
        tips = []
        for i in range(pts):
            u0 = -w / 2 + w * i / pts
            u1 = u0 + w / pts
            um = (u0 + u1) / 2
            ht = Rc * (0.95 if i % 2 == 0 else 0.62) * (1.15 if i == pts // 2 else 1.0)
            F.slab([(u0, cz + hb), (u1, cz + hb), (um, cz + hb + ht)], t0 + 0.04, t1 - 0.04, GILT if i % 2 == 0 else pal.accent, edge=GILT)
            tips.append((um, cz + hb + ht))
            gem(F.p(um, d - 0.2, cz + hb + ht + 0.16), 0.17)
        F.slab([(-w / 2 - 0.1, cz + hb * 0.3), (w / 2 + 0.1, cz + hb * 0.3), (w / 2 + 0.1, cz + hb * 0.7), (-w / 2 - 0.1, cz + hb * 0.7)],
               t0 - 0.06, t0 + 0.02, pal.accent)
        for i in range(5):
            gem(F.p(-w / 2 + w * (i + 0.5) / 5, t0 - 0.1, cz + hb * 0.5), 0.13, "neon_pink" if i % 2 else BULB)
        bulbs([F.p(-w / 2, t0 - 0.08, cz + hb + 0.02), F.p(w / 2, t0 - 0.08, cz + hb + 0.02)], "crest", 0.3)
        bulbs([F.p(-w / 2, t0 - 0.08, cz + 0.06), F.p(w / 2, t0 - 0.08, cz + 0.06)], "crest", 0.3)
        nk.lathe([(0.22, 0), (0.08, 0.3), (0.2, 0.5), (0.04, 0.9)], F.p(0, d, max(t[1] for t in tips) + 0.25), GILT, seg=6)
        return max(t[1] for t in tips) + 1.2
    if kind == "mask":
        # a crimson fan backing with a bulb rim, the comedy and tragedy masks crossed over it
        k = 6 if not lod else 4
        rim = [(Rc * math.cos(PI * t / k), cz + Rc * math.sin(PI * t / k)) for t in range(k + 1)]
        F.slab([(0, cz)] + rim[::-1][::-1], t0 + 0.12, t1 + 0.1, pal.accent, edge=GILT)
        bulbs([F.p((Rc + 0.25) * math.cos(PI * i / 20), d - 0.1, cz + (Rc + 0.25) * math.sin(PI * i / 20)) for i in range(21)], "crest", 0.34)
        mh, mw = Rc * 0.62, Rc * 0.46
        for s, tilt, smile in ((-1, 0.25, 1), (1, -0.25, -1)):
            mc = (s * mw * 0.62, cz + Rc * 0.46)
            ring = []
            for i in range(10):
                a = TAU * i / 10
                up = math.sin(a) > 0
                rx, rz = mw * 0.5 * (1.0 if up else 0.72), mh * 0.5 * (0.85 if up else 1.25)
                u, v = rx * math.cos(a), rz * math.sin(a)
                ring.append((mc[0] + u * math.cos(tilt) - v * math.sin(tilt), mc[1] + u * math.sin(tilt) + v * math.cos(tilt)))
            F.slab(ring, t0 - 0.1 + (0.0 if s < 0 else 0.06), t0 + 0.06, GILT if s < 0 else pal.pil)
            def tp(u, v):
                return (mc[0] + u * math.cos(tilt) - v * math.sin(tilt), mc[1] + u * math.sin(tilt) + v * math.cos(tilt))
            fz = t0 - 0.14 + (0.0 if s < 0 else 0.06)
            for e in (-1, 1):
                eu = e * mw * 0.2
                F.face([tp(eu + mw * 0.1 * math.cos(TAU * i / 5), mh * 0.12 + mh * 0.06 * math.sin(TAU * i / 5) * (1 if smile > 0 else -1)) for i in range(5)],
                       fz, SIL)
            mouth = [tp(mw * 0.28 * (i / 4 - 0.5) * 2, -mh * 0.18 - smile * mh * 0.12 * math.sin(PI * i / 4)) for i in range(5)]
            for a_, b_ in zip(mouth, mouth[1:]):
                F.bar(a_[0], a_[1], b_[0], b_[1], fz, 0.05, 0.02, SIL)
            if not lod:
                rib = [F.p(*(lambda q: (q[0], fz - 0.02, q[1]))(tp(-mw * 0.5, mh * 0.1))),
                       F.p(mc[0] + s * mw * 0.2, fz - 0.05, mc[1] - mh * 0.9), F.p(mc[0] + s * mw * 0.45, fz - 0.05, mc[1] - mh * 1.2)]
                nk.tube(rib, 0.05, "velvet_red", sides=4)
        star(F, 0, cz + Rc + 0.7, 0.42, d)
        return cz + Rc + 1.2
    return cz


# ---------------------------------------------------------------- marquee, blade sign, poster case
def marquee(F, mw, md, zu, pal, shape="flat", fh=1.1, res=None):
    """A projecting canopy (facade frame) with a lit soffit studded with bulbs and a bulb-studded fascia."""
    bow = {"flat": 0.0, "bowed": 0.7, "chevron": 0.8}[shape]
    n = 8 if shape != "flat" else 1
    front = []
    for i in range(n + 1):
        u = -mw / 2 + mw * i / n
        t = (u / (mw / 2))
        off = bow * (1 - t * t) if shape == "bowed" else bow * (1 - abs(t)) if shape == "chevron" else 0.0
        front.append((u, -md - off))
    plan = [(-mw / 2, 0.0)] + front + [(mw / 2, 0.0)]
    # soffit (down), top (up), fascia (out)
    poly([F.p(u, dd, zu) for u, dd in plan], SOFFIT, (0, 0, -1))
    poly([F.p(u, dd, zu + fh) for u, dd in plan], pal.accent if pal.name != "black_gold" else NOIR, (0, 0, 1))
    edge = [(-mw / 2, 0.0)] + front + [(mw / 2, 0.0)]
    for (u0, d0), (u1, d1) in zip(edge, edge[1:]):
        q = [F.p(u0, d0, zu), F.p(u1, d1, zu), F.p(u1, d1, zu + fh), F.p(u0, d0, zu + fh)]
        mid = F.p((u0 + u1) / 2, (d0 + d1) / 2, zu)
        poly(q, pal.accent, mid - F.p(0, -md / 2, zu))
        # gilt bands top and bottom
        for zz in (zu - 0.06, zu + fh - 0.02):
            poly([F.p(u0, d0 - 0.06, zz), F.p(u1, d1 - 0.06, zz), F.p(u1, d1 - 0.06, zz + 0.14), F.p(u0, d0 - 0.06, zz + 0.14)], GILT,
                 mid - F.p(0, -md / 2, zu))
    # bulbs: fascia rows (chase), the crest row on top, soffit rows (steady)
    # the lit letter board across the front (the land hangs the theatre's name on it with nk.sign)
    bz0, bz1 = zu + 0.3, zu + fh - 0.3
    for (u0, d0), (u1, d1) in zip(front, front[1:]):
        poly([F.p(u0 + (0.3 if u0 <= -mw / 2 + 1e-6 else 0), d0 - 0.04, bz0), F.p(u1 - (0.3 if u1 >= mw / 2 - 1e-6 else 0), d1 - 0.04, bz0),
              F.p(u1 - (0.3 if u1 >= mw / 2 - 1e-6 else 0), d1 - 0.04, bz1), F.p(u0 + (0.3 if u0 <= -mw / 2 + 1e-6 else 0), d0 - 0.04, bz1)],
             BOARD, F.out)
    for zz in (zu + 0.15, zu + fh - 0.15):
        bulbs([F.p(u, dd - 0.1, zz) for u, dd in edge], "marquee_edge", rel=0.9, chase=True)
    bulbs([F.p(u, dd + 0.15, zu + fh + 0.2) for u, dd in front], "marquee_crest", rel=0.8, r=0.09)
    nrow = max(2, int(md / (1.0 + 0.2 * _C.level)))
    for k in range(nrow):
        f = (k + 0.5) / nrow
        bulbs([F.p(u, dd * f, zu - 0.05) for u, dd in front], "marquee_soffit", 0.55, r=0.07)
    # tie rods to the facade
    if not _C.lod:
        for s in (-1, 1):
            nk.tube([F.p(s * (mw / 2 - 0.5), -md + 0.3, zu + fh), F.p(s * (mw / 2 - 0.5), 0, zu + fh + 2.2)], 0.045, GILT, sides=4)
        for s in (-1, 1):
            finial(F.p(s * (mw / 2 - 0.2), front[0 if s < 0 else -1][1] + 0.2, zu + fh), 0.8)
    if res is not None:
        dmax = min(dd for _, dd in front)
        res["marquee"] = {"soffit_z": zu, "top_z": zu + fh, "width": mw, "depth": md,
                          "front": [tuple(F.p(u, dd, zu + fh / 2)) for u, dd in front],
                          "sign": {"pos": tuple(F.p(0, dmax - 0.08, (bz0 + bz1) / 2)), "yaw": F.yaw, "w": round(mw - 0.8, 2),
                                   "h": round(bz1 - bz0, 2)}}


def blade(F, ub, zb, bh, out, pal, shape="rect", res=None):
    """A vertical blade sign standing out of the facade at u = ub (no letters: a field for nk.sign)."""
    t = 0.42
    if shape == "pennant":
        ol = [(0, 0.6), (out / 2, -out * 0.5), (out, 0.6), (out, bh), (0, bh)]
    elif shape == "arch":
        ol = [(0, 0), (out, 0), (out, bh - out / 2)] + [(out / 2 + out / 2 * math.cos(PI * k / 6), bh - out / 2 + out / 2 * math.sin(PI * k / 6))
                                                         for k in range(1, 6)] + [(0, bh - out / 2)]
    else:
        ol = [(0, 0), (out, 0), (out, bh), (0, bh)]
    # sign plane: s = distance out from the wall (-d), z up; faces look along +-u
    def P(s, z, side):
        return F.p(ub + side * t / 2, -0.3 - s, zb + z)
    for side in (-1, 1):
        n = F.M.to_3x3() @ Vector((side, 0, 0))
        poly([P(s, z, side) for s, z in ol], pal.accent, n)
    c = F.p(ub, -0.3 - out / 2, zb + bh / 2)
    for (s0, z0), (s1, z1) in zip(ol + ol[:1], ol[1:] + ol[:1]):
        q = [P(s0, z0, -1), P(s1, z1, -1), P(s1, z1, 1), P(s0, z0, 1)]
        m = (q[0] + q[1]) / 2
        poly(q, GILT, m - c)
    # a gilt border ribbon on both faces and a bulb run round the outer edge (chase)
    edge = [(s, z) for s, z in ol if s > 0.01 or True]
    run = [F.p(ub, -0.3 - s - 0.0, zb + z) for s, z in ol[1:]]
    bulbs([F.p(ub, -0.3 - s - 0.1 * (1 if s > 0.01 else 0), zb + z + (0.1 if z >= bh - 0.01 else -0.1 if z <= 0.61 else 0))
           for s, z in ol[1:]], "blade_edge", rel=0.85, r=0.1, chase=True)
    if shape == "tower" and not _C.lod:
        F.box(ub, -0.3 - out / 2, zb + bh, t + 0.1, out * 0.6, 0.6, GILT)
        nk.lathe([(out * 0.22, 0), (out * 0.12, 0.6), (0.03, 1.4)], F.p(ub, -0.3 - out / 2, zb + bh + 0.6), pal.roof, seg=6)
        gem(F.p(ub, -0.3 - out / 2, zb + bh + 2.1), 0.14)
    else:
        gem(F.p(ub, -0.3 - out / 2, zb + bh + 0.45 if shape != "arch" else zb + bh + 0.3), 0.2)
    if not _C.lod:
        for zz in (0.5, bh - 0.6):
            nk.tube([F.p(ub, 0.0, zb + zz), F.p(ub, -0.35, zb + zz)], 0.06, GILT, sides=4)
    # the sign field on each face
    s0, s1 = 0.28, out - 0.28
    z0 = (0.9 if shape == "pennant" else 0.35)
    z1 = bh - (out / 2 + 0.15 if shape == "arch" else 0.35)
    faces = []
    for side in (-1, 1):
        rect = [tuple(P(s0, z0, side) + F.M.to_3x3() @ Vector((side * 0.02, 0, 0))), tuple(P(s1, z0, side)),
                tuple(P(s1, z1, side)), tuple(P(s0, z1, side))]
        cen = P((s0 + s1) / 2, (z0 + z1) / 2, side) + F.M.to_3x3() @ Vector((side * 0.03, 0, 0))
        faces.append({"pos": tuple(cen), "yaw": F.yaw + side * PI / 2, "w": round(s1 - s0, 2), "h": round(z1 - z0, 2), "rect": rect})
    if res is not None:
        res["blade"] = {"faces": faces, "shape": shape}


def poster_case(F, uc, zc, pw, ph, res):
    """A gilt, lit poster case on the wall; its glass rectangle goes into res["posters"]."""
    F.box(uc, -0.09, zc - ph / 2 - 0.14, pw + 0.28, 0.18, ph + 0.28, GILT)
    F.face([(uc - pw / 2, zc - ph / 2), (uc + pw / 2, zc - ph / 2), (uc + pw / 2, zc + ph / 2), (uc - pw / 2, zc + ph / 2)], -0.19, POSTER)
    if not _C.lod:
        F.slab([(uc - pw / 2 - 0.25, zc + ph / 2 + 0.14), (uc + pw / 2 + 0.25, zc + ph / 2 + 0.14), (uc, zc + ph / 2 + 0.6)], -0.2, 0.0, GILT)
        bulbs([F.p(uc - pw / 2 - 0.1, -0.24, zc + ph / 2 + 0.12), F.p(uc + pw / 2 + 0.1, -0.24, zc + ph / 2 + 0.12)], "poster", 0.3)
    res["posters"].append({"pos": tuple(F.p(uc, -0.2, zc)), "yaw": F.yaw, "w": pw, "h": ph})


# ---------------------------------------------------------------- results
def _new_result():
    return {"walk": [], "stairs": [], "rails": [], "doors": [], "posters": [], "anchors": {}}


def _to_world(d, M, yaw):
    R3 = M.to_3x3()
    if isinstance(d, dict):
        out = {}
        for k, v in d.items():
            if k == "yaw" and isinstance(v, (int, float)):
                out[k] = round(v + yaw, 4)
            elif k == "aim" and isinstance(v, (list, tuple)):
                w = (R3 @ Vector(v)).normalized()
                out[k] = (round(w.x, 3), round(w.y, 3), round(w.z, 3))
            elif k in ("pitch", "w", "h", "width", "depth", "risers", "r", "kind", "shape", "chase", "colour", "crest", "tris",
                       "height", "soffit_z", "top_z", "params"):
                out[k] = v if k not in ("soffit_z", "top_z", "height") else round(v * M.to_scale().z + M.translation.z, 3)
            else:
                out[k] = _to_world(v, M, yaw)
        return out
    if isinstance(d, (list, tuple)) and len(d) == 3 and all(isinstance(c, (int, float)) for c in d):
        w = M @ Vector(d)
        return (round(w.x, 3), round(w.y, 3), round(w.z, 3))
    if isinstance(d, (list, tuple)):
        return [_to_world(v, M, yaw) for v in d]
    return d


def _place(model, x, y, z, yaw, scale, group, seed, lod, lit, pitch, budget=None, **p):
    """Build the model in local coordinates; if it is over `budget` triangles, rebuild with detail stepped
    down (bulb pitch, drapes on upper windows, side windows) until it fits. Then place it."""
    global _C
    level = 0
    while True:
        _C = Ctx(seed, lod, lit, pitch, level)
        with A.capture() as cap:
            res = model(**p)
        if lod or not budget or A.tris(cap) <= budget or level >= 8:
            break
        level += 1
    res.setdefault("params", {})["detail_level"] = level
    M = A.frame(x, y, z, yaw, scale)
    A.emit(cap, M, False, group)
    res["bulbs"] = _C.runs
    out = _to_world(res, M, yaw)
    out["tris"] = A.tris(cap)
    out["bulb_count"] = _C.nbulbs
    return out


# ================================================================ THEATRE
def _bays(W, c, We, bay):
    avail = W - 2 * c - We
    n = max(1, int(round(avail / 2 / bay)))
    while n > 1 and avail / (2 * n) < 2.6:
        n -= 1
    bw = avail / (2 * n)
    left = [-W / 2 + c + i * bw for i in range(n + 1)]
    right = [W / 2 - c - (n - i) * bw for i in range(n + 1)]
    return n, bw, left + right


def _theatre_model(width=18.0, depth=26.0, storeys=3, ground_h=5.8, storey_h=4.0, bay=3.5, marquee_bays=3,
                   marquee_depth=3.0, marquee_shape="flat", marquee_z=4.0, blade_side=1, blade_h=None, blade_shape="rect",
                   blade_out=1.8, crest="fan", crest_size=1.0, posters=2, roof="mansard", terrace=False, terrace_stair=0,
                   stair_w=3.0, fly_extra=6.0, colour="cream", party=(0.0, 0.0), party_d=(0.0, 0.0), side_windows=True):
    W, D = float(width), float(depth)
    pal = Pal(colour)
    lod = _C.lod
    res = _new_result()
    S = int(storeys)
    H = ground_h + (S - 1) * storey_h
    c = 0.9
    We = 4.4
    n, bw, E = _bays(W, c, We, bay)
    Fd = min(10.0, max(6.0, D * 0.3))
    Dm = D - Fd
    Lb = min(7.0, Dm * 0.4)
    Fw = min(W - 1.0, max(9.0, W * 0.72))
    exposed = [party[0] <= 0.0, party[1] <= 0.0]
    F = facade(0, 0, 0, 0.0)
    # ---- the front: bays per storey; entrance in the middle
    zs = [0.0, ground_h] + [ground_h + storey_h * k for k in range(1, S)]
    ent = (E[n], E[n + 1])
    ground_bays = [(E[i], E[i + 1]) for i in range(n)] + [(E[n + 1 + i], E[n + 2 + i]) for i in range(n)]
    order = sorted(range(len(ground_bays)), key=lambda i: abs((ground_bays[i][0] + ground_bays[i][1]) / 2))
    poster_bays = set(order[:int(posters)])
    for i, (u0, u1) in enumerate(ground_bays):
        uc = (u0 + u1) / 2
        if i in poster_bays:
            F.face([(u0, 0), (u1, 0), (u1, ground_h), (u0, ground_h)], 0, pal.body)
            pw = min(1.5, bw - 1.1)
            poster_case(F, uc, 2.15, pw, pw * 1.45, res)
            continue
        w = min(2.2, bw - 1.0)
        spring = min(ground_h - 0.75 - w / 2, marquee_z - 0.4 - w / 2 if abs(uc) < We / 2 + bw * (marquee_bays // 2) else 99)
        window(F, uc, w, 0.85, max(spring, 1.9), cell=(u0, u1, 0, ground_h), wall=pal.body, reveal=pal.reveal, frame=pal.trim)
    door(F, 0.0, (ent[0], ent[1], 0, ground_h), pal)
    res["doors"].append({"pos": tuple(F.p(0, -0.3, 0)), "yaw": 0.0, "w": 3.0, "h": 3.2})
    for s in range(1, S):
        z0, z1 = zs[s], zs[s + 1]
        for (u0, u1) in [(E[i], E[i + 1]) for i in range(2 * n + 1)]:
            uc = (u0 + u1) / 2
            big = abs(uc) < 0.01
            w = min(2.8 if big else 2.0, (u1 - u0) - (1.3 if big else 1.0))
            sill = z0 + 0.75
            spring = z1 - 0.55 - w / 2
            if spring - sill < 0.9:
                w = max(1.0, 2 * (z1 - 0.55 - sill - 0.9))
                spring = z1 - 0.55 - w / 2
            window(F, uc, w, sill, spring, cell=(u0, u1, z0, z1), wall=pal.body, reveal=pal.reveal, frame=pal.trim)
    # corner piers, pilasters, base course, string course
    for s in (-1, 1):
        F.box(s * (W / 2 - c / 2), -0.15, 0, c, 0.3 + 0.0, H, pal.pil)
        F.box(s * (W / 2 - c / 2), -0.2, H - 0.8, c + 0.2, 0.5, 0.45, pal.trim)
        F.box(s * (W / 2 - c / 2), -0.22, 0, c + 0.2, 0.5, 0.7, pal.base)
    for u in E[1:-1]:
        F.box(u, -0.13, 0.0, 0.62, 0.26, ground_h - 0.25, pal.pil)
        if not lod:
            F.box(u, -0.18, 0.0, 0.76, 0.36, 0.6, pal.base)
        if S > 1:
            F.box(u, -0.11, ground_h + 0.12, 0.55, 0.22, H - ground_h - 0.9, pal.pil)
            if not lod:
                F.box(u, -0.18, H - 0.85, 0.78, 0.36, 0.32, pal.trim)
                F.box(u, -0.15, ground_h + 0.1, 0.7, 0.3, 0.26, pal.pil)
    for s in (-1, 1):
        u0, u1 = (-W / 2, ent[0] - 0.25) if s < 0 else (ent[1] + 0.25, W / 2)
        F.box((u0 + u1) / 2, -0.2, 0, u1 - u0 + 0.2, 0.4, 0.55, pal.base)
    F.box(0, -0.2, ground_h - 0.22, W + 0.2, 0.4, 0.26, pal.trim)
    # cornice (the roof slab overhangs exposed sides), gold band, cornice bulbs
    ovl = 0.45 if exposed[0] else 0.0
    ovr = 0.45 if exposed[1] else 0.0
    xa, xb = -W / 2 - ovl, W / 2 + ovr
    nk.box((xb - xa, Dm + 0.45, 0.45), ((xa + xb) / 2, (Dm - 0.45) / 2, H), pal.pil)
    nk.box((xb - xa - 0.3, Dm + 0.2, 0.2), ((xa + xb) / 2, (Dm - 0.2) / 2, H - 0.2), pal.trim)
    bulbs([(xa + 0.1, -0.52, H + 0.2), (xb - 0.1, -0.52, H + 0.2)], "cornice")
    zr = H + 0.45
    # ---- the body: sides and back
    for s in (-1, 1):
        idx = 0 if s < 0 else 1
        xs = s * W / 2
        Fs = facade(xs, Dm / 2, 0, s * PI / 2)          # side wall, u runs front -> back for s=+1
        uf, ub_ = (-Dm / 2, Dm / 2) if s > 0 else (Dm / 2, -Dm / 2)
        ph, pd = (party[idx], party_d[idx])
        if exposed[idx]:
            nb = max(1, int((Dm - 1.0) / 4.6))
            sw = Dm / nb
            for k in range(nb):
                a0, a1 = -Dm / 2 + k * sw, -Dm / 2 + (k + 1) * sw
                for st in range(S):
                    z0, z1 = zs[st], zs[st + 1]
                    if st == 0 or not side_windows or lod or _C.level >= 4:  # side windows go first
                        Fs.face([(a0, z0), (a1, z0), (a1, z1), (a0, z1)], 0, pal.body)
                    else:
                        w = min(1.6, sw - 1.6)
                        window(Fs, (a0 + a1) / 2, w, z0 + 0.8, z1 - 0.6 - w / 2, cell=(a0, a1, z0, z1), wall=pal.body,
                               reveal=pal.reveal, frame=pal.trim, detail=1)
                if not lod:
                    Fs.box(a0 if s > 0 else a1, -0.1, 0, 0.5, 0.2, H, pal.pil)
            Fs.box(0, -0.2, ground_h - 0.22, Dm, 0.3, 0.24, pal.trim)
            Fs.box(0, -0.15, 0, Dm, 0.3, 0.55, pal.base)
        else:
            def uy(t):                      # facade u of the point t metres back from the front
                return (-Dm / 2 + t) if s > 0 else (Dm / 2 - t)
            pdd = min(Dm, pd) if pd > 0 else Dm
            if H > ph + 0.05:
                a, b = sorted((uy(0), uy(pdd)))
                Fs.face([(a, ph), (b, ph), (b, H), (a, H)], 0, pal.body)
            if pdd < Dm:
                a, b = sorted((uy(pdd), uy(Dm)))
                Fs.face([(a, 0), (b, 0), (b, H), (a, H)], 0, pal.body)
    Fb = facade(0, Dm, 0, PI)
    Fb.face([(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)], 0, pal.body)
    # ---- the attic, crest and roof
    attic_h = 1.2
    rails = res["rails"]
    if roof == "flat" or terrace:
        za = zr
        balustrade((-W / 2 + 0.3, -0.25), (W / 2 - 0.3, -0.25), za, pal.pil, pal.trim, 0.42, max(2.0, bw), rails=rails)
        for s in (-1, 1):
            if exposed[0 if s < 0 else 1] and not (terrace and terrace_stair == s):
                balustrade((s * (W / 2 - 0.15), -0.25), (s * (W / 2 - 0.15), Lb if terrace and roof != "flat" else Dm - 0.3), za,
                           pal.pil, pal.trim, 0.6, 4.0, solid=True, rails=rails)
            elif terrace and terrace_stair == s:
                balustrade((s * (W / 2 - 0.15), 0.3 + stair_w), (s * (W / 2 - 0.15), Lb if roof != "flat" else Dm - 0.3), za, pal.pil, pal.trim, 0.6, 4.0, solid=True,
                           rails=rails)
        crest_base = za + 1.0
    else:
        F.box(0, 0.05, zr, W - 0.2, 0.5, attic_h, pal.body if pal.name != "cream" else pal.pil)
        F.box(0, 0.0, zr + attic_h, W + 0.1, 0.62, 0.2, pal.trim)
        if not lod:
            for u in E[1:-1]:
                F.box(u, -0.2, zr, 0.55, 0.2, attic_h, pal.pil)
        crest_base = zr + attic_h + 0.2
    for s in (-1, 1):
        finial(F.p(s * (W / 2 - c / 2), -0.1, crest_base), 1.1)
    if crest != "none":
        Rc = max(2.2, min(4.8, 0.2 * W + 0.4)) * crest_size
        F.box(0, -0.05, crest_base - 0.1, min(We + 0.6, Rc * 2 + 0.4), 0.7, 0.45, pal.trim)
        top = make_crest(F, crest, crest_base + 0.35, Rc, pal)
    else:
        top = crest_base
    if terrace:
        yb = Lb if roof != "flat" else Dm - 0.3
        res["walk"].append([(-W / 2 + 0.3, 0.05, zr), (W / 2 - 0.3, 0.05, zr), (W / 2 - 0.3, yb, zr), (-W / 2 + 0.3, yb, zr)])
        res["anchors"]["terrace"] = (0.0, yb / 2, zr)
        if roof != "flat":
            F2 = facade(0, Lb, 0, 0.0)
            F2.face([(-W / 2 + 0.3, zr), (W / 2 - 0.3, zr), (W / 2 - 0.3, zr + 1.0), (-W / 2 + 0.3, zr + 1.0)], 0, pal.body)
            rails.append(((-W / 2 + 0.3, Lb, zr), (W / 2 - 0.3, Lb, zr)))
            for k in range(max(2, int(W / 4.5))):
                u = -W / 2 + 1.0 + (W - 2.0) * k / max(1, int(W / 4.5) - 1)
                if not lod:
                    nk.cyl(0.05, 2.6, (u, Lb - 0.2, zr), GILT, seg=4, smooth=False)
                    gem((u, Lb - 0.2, zr + 2.75), 0.12)
            pts = [(-W / 2 + 1.0 + (W - 2.0) * k / 10, Lb - 0.2 - 0.0, zr + 2.6 - 0.45 * math.sin(PI * (k % 5) / 5) ** 0.7)
                   for k in range(11)]
            bulbs(pts, "string_lights", 0.45)
    r_y0 = Lb if terrace else 0.6
    if roof == "mansard":
        x0, x1 = -W / 2 + 0.35, W / 2 - 0.35
        y0, y1 = r_y0 + 0.2, Dm - 0.35
        hm, ins = 2.8, 1.3
        lo = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        hi = [(x0 + ins, y0 + ins), (x1 - ins, y0 + ins), (x1 - ins, y1 - ins), (x0 + ins, y1 - ins)]
        for i in range(4):
            j = (i + 1) % 4
            q = [(*lo[i], zr), (*lo[j], zr), (*hi[j], zr + hm), (*hi[i], zr + hm)]
            poly(q, pal.roof, ((lo[i][0] + lo[j][0]) / 2, (lo[i][1] + lo[j][1]) / 2 - (y0 + y1) / 2, 0.6))
        hr = min(1.4, (hi[1][0] - hi[0][0]) * 0.18)
        k = min(hi[1][0] - hi[0][0], hi[2][1] - hi[1][1]) / 2 * 0.95
        tops = [(hi[0][0] + k, hi[0][1] + k), (hi[1][0] - k, hi[1][1] + k), (hi[2][0] - k, hi[2][1] - k), (hi[3][0] + k, hi[3][1] - k)]
        for i in range(4):
            j = (i + 1) % 4
            poly([(*hi[i], zr + hm), (*hi[j], zr + hm), (*tops[j], zr + hm + hr), (*tops[i], zr + hm + hr)], pal.roof,
                 ((hi[i][0] + hi[j][0]) / 2, (hi[i][1] + hi[j][1]) / 2 - (y0 + y1) / 2, 2.0))
        if tops[0] != tops[1]:
            poly([(*t, zr + hm + hr) for t in tops], pal.roof, (0, 0, 1))
        curb = [(*h, zr + hm + 0.08) for h in hi] + [(*hi[0], zr + hm + 0.08)]
        if not lod:
            nk.tube(curb, 0.07, GILT, sides=4, closed=False)
        bulbs(curb[:2], "roof_curb", 0.42)
        # dormers on the front slope, one per upper bay
        if not terrace and not lod and _C.level < 1:
            for (u0, u1) in [(E[i], E[i + 1]) for i in range(2 * n + 1)]:
                uc = (u0 + u1) / 2
                if abs(uc) < We / 2 + 0.5 and crest != "none":
                    continue
                dy = y0 + ins * 0.45
                dz = zr + hm * 0.45
                Fd_ = facade(uc, dy, 0, 0.0)
                Fd_.box(0, 0.6, zr + 0.2, 1.3, 1.4, hm * 0.45 + 0.9 - 0.2, pal.pil)
                window(Fd_, 0, 0.8, dz - 0.1, dz + 0.45, wall=pal.pil, reveal=pal.reveal, frame=pal.trim, detail=1, depth=0.18, seg=4)
                Fd_.slab([(-0.8, dz + 0.9), (0.8, dz + 0.9), (0, dz + 1.45)], -0.1, 1.4, pal.roof, edge=pal.roof)
        top = max(top, zr + hm + hr)
    elif roof == "dome":
        cy = r_y0 + (Dm - r_y0) / 2
        rd = max(2.6, min(4.8, min(W - 2.0, Dm - r_y0 - 1.0) * 0.32))
        nk.box((W - 0.6, Dm - r_y0 - 0.4, 0.5), (0, cy, zr), pal.roof)
        t = dome((0, cy), rd, zr + 0.5, drum_h=rd * 0.6, rise=rd * 1.05, ribs=8 if rd < 4 else 10, windows=8, pal=pal,
                 wdetail=0, columns=False, pennant=True, cheap=True)
        top = max(top, t)
    else:
        nk.box((W - 0.6, Dm - 0.8, 0.12), (0, Dm / 2, zr), PAVING if terrace else pal.roof)
    # ---- the fly tower at the back
    Hf = H + fly_extra
    yf0, yf1 = Dm - 0.4, D
    for s in (-1, 1):
        q = facade(s * Fw / 2, (yf0 + yf1) / 2, 0, s * PI / 2)
        q.face([(-(yf1 - yf0) / 2, H - 0.5), ((yf1 - yf0) / 2, H - 0.5), ((yf1 - yf0) / 2, Hf), (-(yf1 - yf0) / 2, Hf)], 0, pal.body)
        if exposed[0 if s < 0 else 1] or Fw < W - 0.5:
            q.face([(-(yf1 - yf0) / 2, 0), ((yf1 - yf0) / 2, 0), ((yf1 - yf0) / 2, H - 0.5), (-(yf1 - yf0) / 2, H - 0.5)], 0, pal.body)
    Ff = facade(0, yf0, 0, 0.0)
    Ff.face([(-Fw / 2, zr), (Fw / 2, zr), (Fw / 2, Hf), (-Fw / 2, Hf)], 0, pal.body)
    Fbk = facade(0, yf1, 0, PI)
    Fbk.face([(-Fw / 2, 0), (Fw / 2, 0), (Fw / 2, Hf), (-Fw / 2, Hf)], 0, pal.body)
    if not lod:
        npil = max(2, int(Fw / 3.5))
        for k in range(npil + 1):
            Ff.box(-Fw / 2 + 0.3 + (Fw - 0.6) * k / npil, -0.1, zr, 0.5, 0.2, Hf - zr - 0.3, pal.pil)
        Ff.face([(-1.6, Hf - 4.6), (1.6, Hf - 4.6), (1.6, Hf - 1.2), (-1.6, Hf - 1.2)], -0.12, pal.accent)
        star(Ff, 0, Hf - 2.9, 1.2, -0.2)
    nk.box((Fw + 0.7, yf1 - yf0 + 0.7, 0.4), (0, (yf0 + yf1) / 2, Hf), pal.pil)
    nk.box((Fw + 0.4, yf1 - yf0 + 0.4, 0.16), (0, (yf0 + yf1) / 2, Hf - 0.16), pal.trim)
    bulbs([(-Fw / 2 - 0.3, yf0 - 0.36, Hf + 0.2), (Fw / 2 + 0.3, yf0 - 0.36, Hf + 0.2)], "fly_cornice")
    hrf = min(2.2, Fw * 0.16)
    kk = min(Fw, yf1 - yf0) / 2 * 0.9
    lo = [(-Fw / 2, yf0), (Fw / 2, yf0), (Fw / 2, yf1), (-Fw / 2, yf1)]
    hi = [(-Fw / 2 + kk, yf0 + kk), (Fw / 2 - kk, yf0 + kk), (Fw / 2 - kk, yf1 - kk), (-Fw / 2 + kk, yf1 - kk)]
    for i in range(4):
        j = (i + 1) % 4
        poly([(*lo[i], Hf + 0.4), (*lo[j], Hf + 0.4), (*hi[j], Hf + 0.4 + hrf), (*hi[i], Hf + 0.4 + hrf)], pal.roof,
             ((lo[i][0] + lo[j][0]) / 2, (lo[i][1] + lo[j][1]) / 2 - (yf0 + yf1) / 2, 0.8))
    bulbs([(hi[0][0], hi[0][1], Hf + 0.5 + hrf), (hi[1][0], hi[1][1], Hf + 0.5 + hrf)], "ridge", 0.45)
    top = max(top, Hf + 0.4 + hrf)
    # ---- marquee and blade sign
    mw = min(W - 2 * c, We + 2 * bw * (int(marquee_bays) // 2) + 0.6)
    marquee(F, mw, marquee_depth, marquee_z, pal, marquee_shape, res=res)
    if blade_side:
        bh = blade_h or min(H + attic_h - ground_h - 0.4, max(5.0, (S - 1) * storey_h + 1.6))
        blade(F, blade_side * (W / 2 - c / 2), ground_h + 0.1, bh, blade_out, pal, blade_shape, res)
        top = max(top, ground_h + 0.1 + bh + 1.0)
    # ---- terrace stair (dog-leg on an exposed side)
    if terrace and terrace_stair and exposed[0 if terrace_stair < 0 else 1]:
        s = terrace_stair
        x_in = s * (W / 2 + 0.45 + stair_w / 2)
        x_out = s * (W / 2 + 0.45 + 1.5 * stair_w + 0.3)
        zt = zr
        h2 = zt / 2
        n2 = int(math.ceil(h2 / 0.16))
        run = n2 * 0.32
        ld = stair_w
        y_head = 0.3 + ld
        y_mid = y_head + run
        steps((x_out, y_head, 0.0), (x_out, y_mid, h2), stair_w, pal.accent if pal.name != "black_gold" else "velvet_red",
              pal.pil, solid_to=-0.3, cheeks=(s > 0, s < 0), cheek_mat=pal.pil, out=res)
        steps((x_in, y_mid, h2), (x_in, y_head, zt), stair_w, pal.accent if pal.name != "black_gold" else "velvet_red",
              pal.pil, cheeks=(s < 0, s > 0), cheek_mat=pal.pil, out=res, slab=0.9)
        xa_, xb_ = sorted((s * (W / 2 + 0.45), s * (W / 2 + 0.45 + 2 * stair_w + 0.3 + 0.15)))
        land = [(xa_, y_mid, h2), (xb_, y_mid, h2), (xb_, y_mid + ld, h2), (xa_, y_mid + ld, h2)]
        prism([(p[0], p[1], -0.3) for p in land], h2 + 0.3, pal.pil)
        poly(land, PAVING, (0, 0, 1))
        xa2, xb2 = sorted((s * (W / 2 + 0.45), s * (W / 2 + 0.45 + stair_w)))
        head = [(xa2, 0.3, zt), (xb2, 0.3, zt), (xb2, y_head, zt), (xa2, y_head, zt)]
        prism([(p[0], p[1], zt - 0.9) for p in head], 0.9, pal.pil, bottom=True)
        poly(head, PAVING, (0, 0, 1))
        xc_ = s * (W / 2 + 0.45 + stair_w - 0.35)
        for yy in (0.65, y_head - 0.35):
            nk.box((0.6, 0.6, 0.5), (xc_, yy, 0), pal.base)
            nk.cyl(0.24, zt - 1.6, (xc_, yy, 0.5), pal.pil, seg=8, r2=0.2)
            nk.cyl(0.36, 0.25, (xc_, yy, zt - 1.15), GILT, seg=8, smooth=False)
            if not lod:
                bulbs([(xc_ + s * 0.3, yy, 1.0), (xc_ + s * 0.3, yy, zt - 1.3)], "column", 0.45)
        res["walk"] += [land, head, [(s * (W / 2 - 0.3), 0.3, zt), (s * (W / 2 + 0.45), 0.3, zt),
                                     (s * (W / 2 + 0.45), y_head, zt), (s * (W / 2 - 0.3), y_head, zt)]]
        xo = s * (W / 2 + 0.45 + stair_w + 0.1)
        balustrade((xo, 0.3), (xo, y_head), zt, pal.pil, pal.trim, 0.5, 3.0, rails=rails)
        balustrade((s * (W / 2 + 0.6), 0.3), (xo, 0.3), zt, pal.pil, pal.trim, 0.5, 3.0, rails=rails)
        balustrade((s * (W / 2 + 0.45), y_mid + ld - 0.15), (xb_ if s > 0 else xa_, y_mid + ld - 0.15), h2, pal.pil, pal.trim, 0.5,
                   3.0, rails=rails)
        xe = xb_ if s > 0 else xa_
        balustrade((xe - s * 0.15, y_mid), (xe - s * 0.15, y_mid + ld), h2, pal.pil, pal.trim, 0.5, 3.0, rails=rails)
        res["anchors"]["stair_foot"] = (x_out, y_head - 0.5, 0.0)
    res["footprint"] = [(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2, Dm, 0), (Fw / 2, Dm, 0), (Fw / 2, D, 0), (-Fw / 2, D, 0),
                        (-Fw / 2, Dm, 0), (-W / 2, Dm, 0)]
    res["height"] = top
    res["anchors"].update(front=(0.0, 0.0, 0.0), mascot=(0.0, -marquee_depth - 1.2, 0.0), cornice=(0.0, -0.5, H),
                          crest=(0.0, -0.3, crest_base + 1.0))
    res["params"] = {"width": W, "depth": D, "storeys": S, "H": H, "bays": 2 * n + 1, "bay_w": round(bw, 2), "colour": colour,
                     "crest": crest, "roof": roof}
    return res


def _theatre_lod(width=18.0, depth=26.0, storeys=3, ground_h=5.8, storey_h=4.0, bay=3.5, marquee_bays=3, marquee_depth=3.0,
                 marquee_z=4.0, blade_side=1, blade_h=None, crest="fan", crest_size=1.0, roof="mansard", fly_extra=6.0,
                 colour="cream", **_):
    """About 800 triangles: masses, flat lit windows, emissive strips for the bulb runs."""
    W, D = float(width), float(depth)
    pal = Pal(colour)
    res = _new_result()
    S = int(storeys)
    H = ground_h + (S - 1) * storey_h
    n, bw, E = _bays(W, 0.9, 4.4, bay)
    Fd = min(10.0, max(6.0, D * 0.3))
    Dm = D - Fd
    Fw = min(W - 1.0, max(9.0, W * 0.72))
    F = facade(0, 0, 0, 0.0)
    nk.box((W, Dm, H), (0, Dm / 2, 0), pal.body)
    nk.box((W + 0.6, Dm + 0.4, 0.45), (0, Dm / 2 - 0.2, H), pal.pil)
    nk.box((Fw, Fd + 0.4, H + fly_extra), (0, Dm + Fd / 2 - 0.2, 0), pal.body)
    for u in E:
        F.box(u, -0.12, 0, 0.6, 0.24, H, pal.pil)
    zs = [0.0, ground_h] + [ground_h + storey_h * k for k in range(1, S)]
    for s in range(S):
        for i in range(2 * n + 1):
            uc = (E[i] + E[i + 1]) / 2
            if s == 0 and i == n:
                F.face(opening(0, 3.0, 0.0, 3.3, "arch", 3), -0.02, PANE_HOT)
                continue
            w = min(2.0, E[i + 1] - E[i] - 1.0)
            sill = zs[s] + 0.8
            spring = zs[s + 1] - 0.6 - w / 2
            lit = _C.rng.random() < _C.lit
            F.face(opening(uc, w, sill, spring, "arch", 3), -0.02, PANE_HOT if lit else PANE_DARK)
            oi, oo = opening(uc, w, sill, spring, "arch", 3), opening(uc, w + 0.36, sill, spring, "arch", 3)
            for k in range(len(oi) - 1):
                F.face([oo[k], oo[k + 1], oi[k + 1], oi[k]], -0.05, pal.trim)
    mw = min(W - 1.8, 4.4 + 2 * bw * (int(marquee_bays) // 2) + 0.6)
    nk.box((mw, marquee_depth, 1.1), (0, -marquee_depth / 2, marquee_z), pal.accent)
    F.face([(-mw / 2 + 0.3, marquee_z + 0.3), (mw / 2 - 0.3, marquee_z + 0.3), (mw / 2 - 0.3, marquee_z + 0.8),
            (-mw / 2 + 0.3, marquee_z + 0.8)], -marquee_depth - 0.03, BOARD)
    nk.box((mw - 0.3, marquee_depth - 0.3, 0.05), (0, -marquee_depth / 2, marquee_z - 0.05), SOFFIT)
    for zz in (marquee_z + 0.3, marquee_z + 0.85):
        strip((-mw / 2, -marquee_depth - 0.06, zz), (mw / 2, -marquee_depth - 0.06, zz), kind="marquee_edge")
    strip((-W / 2, -0.5, H + 0.25), (W / 2, -0.5, H + 0.25), kind="cornice")
    strip((-Fw / 2, Dm - 0.5, H + fly_extra + 0.2), (Fw / 2, Dm - 0.5, H + fly_extra + 0.2), kind="fly_cornice")
    F.box(0, -0.2, ground_h - 0.22, W + 0.2, 0.4, 0.26, pal.trim)
    for s in (-1, 1):
        F.box(s * (W / 2 - 0.45), -0.2, H - 0.8, 1.1, 0.5, 0.45, pal.trim)
        gem(F.p(s * (W / 2 - 0.45), -0.1, H + 0.9), 0.2)
    if blade_side:
        bh = blade_h or max(5.0, (S - 1) * storey_h + 1.6)
        ub = blade_side * (W / 2 - 0.45)
        nk.box((0.4, 1.8, bh), (ub, -1.2, ground_h + 0.1), pal.accent)
        strip((ub, -2.15, ground_h + 0.1), (ub, -2.15, ground_h + 0.1 + bh), kind="blade_edge")
    top = H + fly_extra + 1.5
    if roof == "mansard":
        hip = [(-W / 2 + 0.3, 0.6), (W / 2 - 0.3, 0.6), (W / 2 - 0.3, Dm - 0.3), (-W / 2 + 0.3, Dm - 0.3)]
        ins = 1.3
        z0 = H + 0.45
        hi = [(-W / 2 + 0.3 + ins, 0.6 + ins), (W / 2 - 0.3 - ins, 0.6 + ins), (W / 2 - 0.3 - ins, Dm - 0.3 - ins), (-W / 2 + 0.3 + ins, Dm - 0.3 - ins)]
        for i in range(4):
            j = (i + 1) % 4
            poly([(*hip[i], z0), (*hip[j], z0), (*hi[j], z0 + 2.8), (*hi[i], z0 + 2.8)], pal.roof,
                 ((hip[i][0] + hip[j][0]) / 2, (hip[i][1] + hip[j][1]) / 2 - Dm / 2, 0.6))
        poly([(*h, z0 + 2.8) for h in hi], pal.roof, (0, 0, 1))
    elif roof == "dome":
        rd = max(2.6, min(6.2, (min(W - 2.0, Dm - 1.6)) * 0.34))
        nk.cyl(rd, rd * 0.6, (0, Dm / 2, H + 0.45), pal.pil, seg=10, smooth=False)
        nk.lathe([(rd, 0), (rd * 0.85, rd * 0.55), (rd * 0.45, rd * 0.92), (0.05, rd * 1.05)], (0, Dm / 2, H + 0.45 + rd * 0.6), pal.roof, seg=10)
    if crest != "none":
        Rc = max(2.2, min(4.8, 0.2 * W + 0.4)) * crest_size
        cz = H + 0.9
        k = 7
        for t in range(k):
            a0, a1 = PI * t / k, PI * (t + 1) / k
            F.slab([(0, cz), (Rc * math.cos(a0), cz + Rc * math.sin(a0)), (Rc * math.cos(a1), cz + Rc * math.sin(a1))],
                   -0.25, 0.05, pal.accent if t % 2 else pal.pil, edge=GILT)
        strip((-Rc, -0.3, cz + 0.1), (Rc, -0.3, cz + 0.1), kind="crest")
        for t in range(k):
            a0, a1 = PI * t / k, PI * (t + 1) / k
            strip((Rc * 1.08 * math.cos(a0), -0.3, cz + Rc * 1.08 * math.sin(a0)), (Rc * 1.08 * math.cos(a1), -0.3, cz + Rc * 1.08 * math.sin(a1)),
                  kind="crest")
    res["doors"].append({"pos": tuple(F.p(0, -0.3, 0)), "yaw": 0.0, "w": 3.0, "h": 3.2})
    res["footprint"] = [(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2, D, 0), (-W / 2, D, 0)]
    res["height"] = top
    return res


def theatre(x, y, z, yaw=0.0, scale=1.0, group=None, seed=1, lod=0, lit=0.8, bulb_pitch=0.36, budget=5900, **params):
    """A street-front theatre. See the module docstring for parameters. Returns a dict (world coordinates):
    footprint, height, doors, posters (BILLBOARD rectangles), blade (sign faces), marquee, bulbs (polylines),
    walk / stairs / rails (terrace and its stair), anchors, params, tris."""
    model = _theatre_lod if lod else _theatre_model
    return _place(model, x, y, z, yaw, scale, group, seed, lod, lit, bulb_pitch, budget, **params)


# ================================================================ SUPPER CLUB
def _supper_model(width=24.0, depth=11.0, storeys=1, ground_h=5.0, storey_h=3.8, bay=4.2, barrels=None, terrace_frac=0.45,
                  tables=None, umbrellas=True, awning="scallop", colour="cream", door_bays=None, posts=4.5):
    W, D = float(width), float(depth)
    pal = Pal(colour)
    lod = _C.lod
    res = _new_result()
    res["tables"] = []
    S = int(storeys)
    H = ground_h + (S - 1) * storey_h
    c = 0.8
    n = max(2, int(round((W - 2 * c) / bay)))
    bw = (W - 2 * c) / n
    E = [-W / 2 + c + i * bw for i in range(n + 1)]
    doors = set(door_bays) if door_bays is not None else {n // 2} if n % 2 else {n // 2 - 1, n // 2}
    F = facade(0, 0, 0, 0.0)
    for i in range(n):
        u0, u1 = E[i], E[i + 1]
        uc = (u0 + u1) / 2
        if i in doors and bw >= 3.5:
            door(F, uc, (u0, u1, 0, ground_h), pal)
            res["doors"].append({"pos": tuple(F.p(uc, -0.3, 0)), "yaw": 0.0, "w": 3.0, "h": 3.2})
        else:
            w = bw - 0.9
            window(F, uc, w, 0.45, ground_h - 0.55 - w / 2, cell=(u0, u1, 0, ground_h), wall=pal.body, reveal=pal.reveal,
                   frame=pal.trim, chandelier=True if w > 2.0 else None, lit=True if i in doors else None)
        # the awning: striped canopy with a scalloped valance and a bulb edge
        if awning and not lod:
            za, dp = ground_h - 0.35, 1.5
            k = 6
            for j in range(k):
                a0, a1 = u0 + 0.15 + (bw - 0.3) * j / k, u0 + 0.15 + (bw - 0.3) * (j + 1) / k
                poly([F.p(a0, -0.05, za), F.p(a1, -0.05, za), F.p(a1, -dp, za - 0.7), F.p(a0, -dp, za - 0.7)],
                     "velvet_red" if j % 2 else "cloth_white", (0, -0.6, 1))
                if awning == "scallop":
                    m = (a0 + a1) / 2
                    poly([F.p(a0, -dp, za - 0.7), F.p(a1, -dp, za - 0.7), F.p(m, -dp, za - 0.98)],
                         "velvet_red" if j % 2 else "cloth_white", F.out)
            bulbs([F.p(u0 + 0.15, -dp - 0.05, za - 0.72), F.p(u1 - 0.15, -dp - 0.05, za - 0.72)], "awning", 0.4)
    for st in range(1, S):
        z0, z1 = ground_h + (st - 1) * storey_h, ground_h + st * storey_h
        for i in range(n):
            u0, u1 = E[i], E[i + 1]
            w = min(2.0, bw - 1.2)
            window(F, (u0 + u1) / 2, w, z0 + 0.7, z1 - 0.5 - w / 2, cell=(u0, u1, z0, z1), wall=pal.body, reveal=pal.reveal,
                   frame=pal.trim)
    for u in E:
        F.box(u, -0.14, 0, 0.6 if 0 < u + W / 2 < W else c, 0.28, H, pal.pil)
        if not lod:
            F.box(u, -0.2, H - 0.75, 0.8, 0.4, 0.3, pal.trim)
    F.box(0, -0.2, 0, W + 0.2, 0.4, 0.4, pal.base)
    # sides and back
    for s in (-1, 1):
        Fs = facade(s * W / 2, D / 2, 0, s * PI / 2)
        Fs.face([(-D / 2, 0), (D / 2, 0), (D / 2, H), (-D / 2, H)], 0, pal.body)
        if not lod and D > 6:
            for k in range(int(D / 4.5)):
                u = -D / 2 + 2.6 + k * 4.5
                if u + 1.0 < D / 2:
                    window(Fs, u, 1.4, 1.0, H - 1.4, wall=pal.body, reveal=pal.reveal, frame=pal.trim, detail=1)
    facade(0, D, 0, PI).face([(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)], 0, pal.body)
    nk.box((W + 0.8, D + 0.6, 0.45), (0, D / 2 - 0.1, H), pal.pil)
    nk.box((W + 0.5, D + 0.3, 0.18), (0, D / 2 - 0.1, H - 0.18), pal.trim)
    bulbs([(-W / 2 - 0.3, -0.45, H + 0.2), (W / 2 + 0.3, -0.45, H + 0.2)], "cornice")
    zr = H + 0.45
    # the roof: a terrace in front, barrel vaults behind
    ty = D * terrace_frac
    nk.box((W - 0.4, ty - 0.2, 0.06), (0, ty / 2, zr), PAVING)
    res["walk"].append([(-W / 2 + 0.35, 0.0, zr), (W / 2 - 0.35, 0.0, zr), (W / 2 - 0.35, ty, zr), (-W / 2 + 0.35, ty, zr)])
    rails = res["rails"]
    balustrade((-W / 2 + 0.25, -0.15), (W / 2 - 0.25, -0.15), zr, pal.pil, pal.trim, 0.48, posts, rails=rails)
    for s in (-1, 1):
        balustrade((s * (W / 2 - 0.15), -0.15), (s * (W / 2 - 0.15), ty), zr, pal.pil, pal.trim, 0.48, posts, rails=rails)
    nb = barrels or max(1, int(round(W / 7.0)))
    sp = W / nb
    for k in range(nb):
        xc = -W / 2 + sp * (k + 0.5)
        r = sp / 2 - 0.1
        hh = min(r, 3.2)
        seg = 6 if lod else 10
        arc = [(xc + r * math.cos(PI - PI * i / seg), hh * math.sin(PI - PI * i / seg)) for i in range(seg + 1)]
        verts = []
        for (x0, z0) in arc:
            verts += [Vector((x0, ty, zr + z0)), Vector((x0, D + 0.25, zr + z0))]
        faces = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(seg)]
        f0 = [verts[i] for i in faces[0]]
        if _newell(f0).dot(f0[0] - Vector((xc, f0[0].y, zr))) < 0:
            faces = [f[::-1] for f in faces]
        nk.add(verts, faces, pal.roof, None, True)
        Fg = facade(0, ty, zr, 0.0)
        Fg.face([(xc + r, 0)] + arc[-2:0:-1] + [(xc - r, 0)], 0, pal.pil)
        facade(0, D + 0.25, zr, PI).face([(-xc + r, 0)] + [(-x0, z0) for x0, z0 in arc[-2:0:-1]] + [(-xc - r, 0)], 0, pal.pil)
        # lunette window, gilt rim and a bulb arch: the bulb-lined gable
        lr = r * 0.55
        Fg.face([(xc + lr, 0.3)] + [(xc + lr * math.cos(PI * i / 6), 0.3 + lr * 0.8 * math.sin(PI * i / 6)) for i in range(1, 6)] +
                [(xc - lr, 0.3)], -0.05, PANE_HOT if _C.rng.random() < 0.85 else PANE_MID)
        if not lod:
            for i in range(1, 4):
                a = PI * i / 4
                Fg.bar(xc, 0.3, xc + lr * math.cos(a), 0.3 + lr * 0.8 * math.sin(a), -0.08, 0.035)
            nk.tube([Fg.p(x0, -0.12, z0) for x0, z0 in arc], 0.08, GILT, sides=4)
            for t in (0.5,):
                yy = ty + (D - ty) * t
                nk.tube([(x0, yy, zr + z0 + 0.04) for x0, z0 in arc], 0.05, GILT, sides=4)
        bulbs([Fg.p(xc + (r + 0.12) * math.cos(PI - PI * i / 16), -0.2, (hh + 0.12) * math.sin(PI - PI * i / 16)) for i in range(17)],
              "gable", 0.36)
        bulbs([(xc, ty + 0.2, zr + hh + 0.1), (xc, D, zr + hh + 0.1)], "ridge", 0.5)
        finial((xc, ty - 0.1, zr + hh), 0.9)
    # tables for two, umbrellas, string-light posts
    nt = tables or max(1, int((W - 2) / 4.2))
    for k in range(nt):
        x = -W / 2 + W * (k + 0.5) / nt
        yv = ty * 0.5
        nk.lathe([(0.3, 0), (0.06, 0.06), (0.05, 0.7), (0.4, 0.74), (0.4, 0.78)], (x, yv, zr + 0.06), GILT, seg=8)
        nk.cyl(0.42, 0.03, (x, yv, zr + 0.8), "cloth_white", seg=8, smooth=False)
        gem((x, yv, zr + 0.9), 0.06, LANTERN)
        seats = []
        for s in (-1, 1):
            px = x + s * 0.8
            if not lod:
                nk.box((0.46, 0.46, 0.08), (px, yv, zr + 0.44), "velvet_red")
                nk.box((0.08, 0.46, 0.55), (px + s * 0.22, yv, zr + 0.5), GILT)
                for dx in (-0.18, 0.18):
                    for dy in (-0.18, 0.18):
                        nk.cyl(0.02, 0.44, (px + dx, yv + dy, zr + 0.06), GILT, seg=3, smooth=False)
            seats.append({"pos": (px, yv, zr + 0.06), "yaw": PI / 2 if s < 0 else -PI / 2, "seat_height": 0.46})
        res["tables"].append({"pos": (x, yv, zr + 0.06), "seats": seats})
        if umbrellas and not lod:
            uh, ur = 2.5, 1.5
            nk.cyl(0.035, uh, (x, yv, zr + 0.8), GILT, seg=4, smooth=False)
            for j in range(8):
                a0, a1 = TAU * j / 8, TAU * (j + 1) / 8
                poly([(x, yv, zr + 0.8 + uh + 0.4), (x + ur * math.cos(a0), yv + ur * math.sin(a0), zr + 0.8 + uh - 0.1),
                      (x + ur * math.cos(a1), yv + ur * math.sin(a1), zr + 0.8 + uh - 0.1)], "velvet_red" if j % 2 else "cloth_white",
                     (0, 0, 1))
    m = max(2, int(round(W / posts)))
    front = [(-W / 2 + 0.6 + (W - 1.2) * i / m, -0.05) for i in range(m + 1)]
    back = [(p[0], ty - 0.3) for p in front]
    for p in front + back:
        nk.cyl(0.05, 3.0, (p[0], p[1], zr), GILT, seg=4, smooth=False)
        gem((p[0], p[1], zr + 3.15), 0.12)
    for i in range(m):
        for a, b in ((front[i], back[i + 1]), (back[i], front[i + 1]), (front[i], front[i + 1])):
            pa, pb = Vector((a[0], a[1], zr + 2.95)), Vector((b[0], b[1], zr + 2.95))
            cat = [pa.lerp(pb, t / 8) - Vector((0, 0, 0.5 * 4 * (t / 8) * (1 - t / 8))) for t in range(9)]
            bulbs(cat, "string_lights", 0.42)
    res["footprint"] = [(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2, D, 0), (-W / 2, D, 0)]
    res["height"] = zr + 3.3
    res["anchors"].update(terrace=(0.0, ty / 2, zr), front=(0.0, 0.0, 0.0), counter=(0.0, -2.2, 0.0))
    res["params"] = {"width": W, "depth": D, "bays": n, "barrels": nb, "tables": nt}
    return res


def supper_club(x, y, z, yaw=0.0, scale=1.0, group=None, seed=1, lod=0, lit=0.85, bulb_pitch=0.36, budget=8000, **params):
    """A lower supper club: an arcade of lit bays with awnings, a roof terrace (balcony) with tables for two and
    string-light posts, crimson barrel vaults with bulb-lined gables behind. Returns walk (terrace), rails, doors,
    tables [{pos, seats: [{pos, yaw}, {pos, yaw}]}], bulbs, footprint, height, tris."""
    return _place(_supper_model, x, y, z, yaw, scale, group, seed, lod, lit, bulb_pitch, budget, **params)


# ================================================================ PALACE
def statue(p, yaw, s=1.0, mat=GILT):
    """A muse on a plinth, arms raised with a star."""
    x, y, z = p
    nk.box((0.8 * s, 0.8 * s, 0.6 * s), (x, y, z), "marble")
    b = z + 0.6 * s
    nk.lathe([(0.34 * s, 0), (0.3 * s, 0.5 * s), (0.17 * s, 1.15 * s), (0.22 * s, 1.45 * s), (0.15 * s, 1.75 * s), (0.06 * s, 1.85 * s)],
             (x, y, b), mat, seg=6)
    nk.sphere(0.15 * s, (x, y, b + 2.0 * s), mat, seg=6, rings=4)
    f = Vector((math.sin(yaw), -math.cos(yaw), 0))
    sd = Vector((math.cos(yaw), math.sin(yaw), 0))
    for k in (-1, 1):
        sh = Vector((x, y, b + 1.65 * s)) + sd * (k * 0.18 * s)
        nk.tube([sh, sh + sd * (k * 0.3 * s) + Vector((0, 0, 0.4 * s)) + f * 0.05, sh + sd * (k * 0.25 * s) + Vector((0, 0, 0.85 * s)) + f * 0.1],
                0.05 * s, mat, sides=4)
    gem(Vector((x, y, b + 2.75 * s)) + f * 0.12, 0.16 * s, BULB)


def mirror(F, uc, z0, w, h, d=-0.12):
    """A dressing-room mirror ringed with bulbs on a wall (facade frame)."""
    F.box(uc, d / 2, z0 - 0.15, w + 0.36, abs(d), h + w / 2 + 0.3, GILT)
    F.face([(uc - w / 2, z0), (uc + w / 2, z0), (uc + w / 2, z0 + h)] +
           [(uc + w / 2 * math.cos(PI * k / 8), z0 + h + w / 2 * math.sin(PI * k / 8)) for k in range(1, 8)] + [(uc - w / 2, z0 + h)],
           d - 0.01, MIRROR)
    ring = [(uc - w / 2 - 0.12, z0)] + [(uc + (w / 2 + 0.12) * math.cos(PI - PI * k / 10), z0 + h + (w / 2 + 0.12) * math.sin(PI - PI * k / 10))
                                        for k in range(11)] + [(uc + w / 2 + 0.12, z0)]
    bulbs([F.p(u, d - 0.05, z) for u, z in ring], "mirror", 0.24, r=0.06)


def _palace_model(width=58.0, depth=12.0, terrace_z=10.0, bay=4.0, colonnade=None, colonnade_depth=3.2, front_base=(),
                  domes=None, stair_u=None, stair_w=4.0, stair_base=0.0, stair_run=None, niches=None, mirrors=True, sockets=4,
                  colour="cream", back_windows=False):
    W, Dp, T = float(width), float(depth), float(terrace_z)
    pal = Pal(colour)
    lod = _C.lod
    res = _new_result()
    rails = res["rails"]
    c = 1.2
    n = max(3, int(round((W - 2 * c) / bay)))
    bw = (W - 2 * c) / n
    E = [-W / 2 + c + i * bw for i in range(n + 1)]
    if colonnade is None:
        colonnade = (-W * 0.2, W * 0.2)
    cu0, cu1 = colonnade if colonnade else (0.0, 0.0)
    su = stair_u if stair_u is not None else -W / 2 + c + bw
    sw = stair_w

    def base_dz(u):
        for a, b, dz in front_base:
            if a <= u <= b:
                return dz
        return 0.0
    F = facade(0, 0, 0, 0.0)
    nniche = niches if niches is not None else 99
    niche_count = 0
    stair_bays = set()
    for i in range(n):
        u0, u1 = E[i], E[i + 1]
        if u1 > su - sw / 2 - 0.2 and u0 < su + sw / 2 + 0.2:
            stair_bays.add(i)
    for i in range(n):
        u0, u1 = E[i], E[i + 1]
        uc = (u0 + u1) / 2
        zb = base_dz(uc)
        in_col = cu0 <= uc <= cu1
        ns = max(1, int(round((T - zb) / 4.6)))
        sh = (T - zb) / ns
        for st in range(ns):
            z0, z1 = zb + st * sh, zb + (st + 1) * sh
            if i in stair_bays and z0 < T - 0.1:
                F.face([(u0, z0), (u1, z0), (u1, z1), (u0, z1)], 0, pal.body)
                continue
            if st == 0 and in_col:
                if i % 2 == 0:
                    door(F, uc, (u0, u1, z0, z1), pal, w=min(3.0, bw - 0.8)) if bw >= 3.6 else \
                        window(F, uc, bw - 1.0, z0 + 0.4, z1 - 0.6 - (bw - 1.0) / 2, cell=(u0, u1, z0, z1), wall=pal.body,
                               reveal=pal.reveal, frame=GILT)
                    if bw >= 3.6:
                        res["doors"].append({"pos": tuple(F.p(uc, -0.3, z0)), "yaw": 0.0, "w": 3.0, "h": 3.2})
                else:
                    F.face([(u0, z0), (u1, z0), (u1, z1), (u0, z1)], 0, pal.body)
                    if mirrors:
                        mirror(F, uc, z0 + 0.5, min(1.4, bw - 1.4), min(2.2, sh - 2.2))
                continue
            w = min(2.2, bw - 1.1)
            is_niche = (not in_col) and st == ns - 1 and i % 3 == 1 and niche_count < nniche and not lod
            if is_niche:
                niche_count += 1
                ol = opening(uc, w, z0 + 0.5, z1 - 0.6 - w / 2, "arch", 6)
                wall_with_hole(F, u0, u1, z0, z1, ol, pal.body)
                loop = ol + [ol[0]]
                for a, b in zip(loop, loop[1:]):
                    poly([F.p(a[0], 0, a[1]), F.p(a[0], 0.6, a[1]), F.p(b[0], 0.6, b[1]), F.p(b[0], 0, b[1])], pal.reveal)
                F.face([(ol[-1][0], ol[-1][1])] + ol[-2:0:-1] + [ol[0]], 0.6, pal.accent)
                bulbs([F.p(u, -0.08, z) for u, z in ol], "niche", 0.32)
                statue(F.p(uc, 0.3, z0 + 0.5), 0.0, min(1.0, (z1 - z0 - 1.5) / 3.0))
                continue
            window(F, uc, w, z0 + (0.5 if st == 0 and zb < 0 else 0.8), z1 - 0.6 - w / 2, cell=(u0, u1, z0, z1), wall=pal.body,
                   reveal=pal.reveal, frame=GILT)
        F.face([(u0, zb - 0.6), (u1, zb - 0.6), (u1, zb), (u0, zb)], 0, pal.base)
    for k, u in enumerate(E):
        zb = min(base_dz(u - 0.1), base_dz(u + 0.1))
        F.box(u, -0.15, zb - 0.6, 0.7 if 0 < k < n else c, 0.3, T - zb + 0.6, pal.pil)
        if not lod:
            F.box(u, -0.22, T - 1.1, 0.95 if 0 < k < n else c + 0.2, 0.44, 0.36, GILT)
    # cornice, terrace slab
    nk.box((W + 0.8, Dp + 0.8, 0.5), (0, Dp / 2, T - 0.5), pal.pil)
    nk.box((W + 0.5, Dp + 0.5, 0.2), (0, Dp / 2, T - 0.72), GILT)
    nk.box((W, Dp, 0.04), (0, Dp / 2, T), PAVING)
    bulbs([(-W / 2 - 0.35, -0.42, T - 0.25), (W / 2 + 0.35, -0.42, T - 0.25)], "cornice", 0.4)
    # sides and back
    for s in (-1, 1):
        Fs = facade(s * W / 2, Dp / 2, 0, s * PI / 2)
        zb = min(base_dz(s * W / 2 - s * 0.5), 0.0)
        m = max(1, int(Dp / 4.0))
        sp = Dp / m
        for k in range(m):
            a0, a1 = -Dp / 2 + k * sp, -Dp / 2 + (k + 1) * sp
            ns = max(1, int(round((T - zb) / 4.6)))
            sh = (T - zb) / ns
            for st in range(ns):
                z0, z1 = zb + st * sh, zb + (st + 1) * sh
                w = min(1.8, sp - 1.4)
                window(Fs, (a0 + a1) / 2, w, z0 + 0.8, z1 - 0.6 - w / 2, cell=(a0, a1, z0, z1), wall=pal.body, reveal=pal.reveal,
                       frame=GILT, detail=1)
        Fs.face([(-Dp / 2, zb - 0.6), (Dp / 2, zb - 0.6), (Dp / 2, zb), (-Dp / 2, zb)], 0, pal.base)
    Fb = facade(0, Dp, 0, PI)
    zbm = min([0.0] + [dz for _, _, dz in front_base])
    if back_windows:
        for i in range(n):
            u0, u1 = E[i], E[i + 1]
            window(Fb, (u0 + u1) / 2, min(2.0, bw - 1.2), T - 4.0, T - 1.6, cell=(u0, u1, zbm - 0.6, T), wall=pal.body,
                   reveal=pal.reveal, detail=1)
    else:
        Fb.face([(-W / 2, zbm - 0.6), (W / 2, zbm - 0.6), (W / 2, T), (-W / 2, T)], 0, pal.body)
    # the colonnade: giant columns carrying the terrace's edge, its deck walkable at T
    if colonnade:
        cd = colonnade_depth
        cols = [u for u in E if cu0 - 0.01 <= u <= cu1 + 0.01]
        zc = min(base_dz(u) for u in cols) if cols else 0.0
        for u in cols:
            zb = base_dz(u)
            h = T - 0.95 - zb
            r = 0.42
            p = F.p(u, -cd + 0.5, zb)
            nk.box((r * 2.8, r * 2.8, 0.45), p, "marble")
            nk.cyl(r * 1.15, 0.2, p + Vector((0, 0, 0.45)), GILT, seg=10, smooth=False)
            nk.cyl(r, h - 1.3, p + Vector((0, 0, 0.65)), "marble", seg=10 if not lod else 6, r2=r * 0.88)
            nk.cyl(r * 0.9, 0.5, p + Vector((0, 0, h - 0.65)), GILT, seg=10, r2=r * 1.5, smooth=False)
            nk.box((r * 3.0, r * 3.0, 0.16), p + Vector((0, 0, h - 0.15)), GILT)
            if not lod:
                bulbs([p + Vector((0, -0.48, 1.0)), p + Vector((0, -0.48, h - 1.0))], "column", 0.45)
        ua, ub = cols[0] - 0.8, cols[-1] + 0.8
        nk.box((ub - ua, cd + 0.2, 0.95), ((ua + ub) / 2, -cd / 2 + 0.1, T - 0.95), pal.pil)
        nk.box((ub - ua + 0.2, 0.3, 0.3), ((ua + ub) / 2, -cd - 0.05, T - 0.75), GILT)
        nk.box((ub - ua - 0.2, cd - 0.2, 0.04), ((ua + ub) / 2, -cd / 2, T), PAVING)
        poly([(ua, -cd + 0.1, T - 0.95), (ub, -cd + 0.1, T - 0.95), (ub, 0, T - 0.95), (ua, 0, T - 0.95)], SOFFIT, (0, 0, -1))
        bulbs([(ua, -cd - 0.25, T - 0.45), (ub, -cd - 0.25, T - 0.45)], "colonnade", 0.36)
        res["walk"].append([(ua + 0.2, -cd + 0.1, T), (ub - 0.2, -cd + 0.1, T), (ub - 0.2, 0.0, T), (ua + 0.2, 0.0, T)])
        res["walk"].append([(ua + 0.4, -cd + 0.3, zc), (ub - 0.4, -cd + 0.3, zc), (ub - 0.4, -0.3, zc), (ua + 0.4, -0.3, zc)])
        res["anchors"]["colonnade"] = ((ua + ub) / 2, -cd / 2, zc)
        balustrade((ua + 0.1, -cd + 0.15), (ub - 0.1, -cd + 0.15), T, pal.pil, GILT, 0.5, 4.0, rails=rails)
        for s, uu in ((-1, ua), (1, ub)):
            balustrade((uu - s * 0.1, -cd + 0.15), (uu - s * 0.1, -0.2), T, pal.pil, GILT, 0.5, rails=rails, lamps=0)
    # the terrace balustrade, with a gap for the grand stair head
    yf = 0.25
    front_runs = [(-W / 2 + 0.25, W / 2 - 0.25)]
    cuts = [(su - sw / 2, su + sw / 2)]
    if colonnade:
        cuts.append((cu0 - 0.8 - 0.1, cu1 + 0.8 + 0.1))
    for a, b in sorted(cuts):
        nxt = []
        for x0, x1 in front_runs:
            if b <= x0 or a >= x1:
                nxt.append((x0, x1))
                continue
            if a > x0:
                nxt.append((x0, a))
            if b < x1:
                nxt.append((b, x1))
        front_runs = nxt
    for x0, x1 in front_runs:
        balustrade((x0, yf), (x1, yf), T, pal.pil, GILT, 0.52, 4.0, rails=rails)
    for s in (-1, 1):
        balustrade((s * (W / 2 - 0.25), yf), (s * (W / 2 - 0.25), Dp - 0.25), T, pal.pil, GILT, 0.52, 4.0, rails=rails)
    balustrade((-W / 2 + 0.25, Dp - 0.25), (W / 2 - 0.25, Dp - 0.25), T, pal.pil, GILT, 0.6, 4.0, rails=rails)
    # the grand stair: from the forecourt straight up to the terrace edge, a landing half way
    if sw > 0:
        zf = stair_base
        rise = T - zf
        nr = int(math.ceil(rise / 0.16))
        run = stair_run or nr * 0.34
        y_head = 0.0
        if rise > 4.0:
            ld = 2.4
            r1 = run / 2
            mid_z = zf + rise / 2
            y_foot = -run - ld
            steps((su, y_foot, zf), (su, y_foot + r1, mid_z), sw, "velvet_red", pal.pil, solid_to=zf - 0.3, cheek_mat=pal.pil, out=res)
            land = [(su - sw / 2, y_foot + r1, mid_z), (su + sw / 2, y_foot + r1, mid_z), (su + sw / 2, y_foot + r1 + ld, mid_z),
                    (su - sw / 2, y_foot + r1 + ld, mid_z)]
            prism([(p[0], p[1], zf - 0.3) for p in land], mid_z - zf + 0.3, pal.pil, top=False)
            poly(land, "velvet_red", (0, 0, 1))
            res["walk"].append(land)
            for s in (-1, 1):
                ux = su + s * (sw / 2 + 0.16)
                nk.box((0.5, 0.5, 1.3), (ux, y_foot + r1 + ld / 2, mid_z), pal.pil)
                finial((ux, y_foot + r1 + ld / 2, mid_z + 1.3), 1.0)
                rails.append(((ux, y_foot + r1, mid_z), (ux, y_foot + r1 + ld, mid_z)))
            steps((su, y_foot + r1 + ld, mid_z), (su, y_head, T), sw, "velvet_red", pal.pil, solid_to=zf - 0.3, cheek_mat=pal.pil, out=res)
        else:
            y_foot = -run
            steps((su, y_foot, zf), (su, y_head, T), sw, "velvet_red", pal.pil, solid_to=zf - 0.3, cheek_mat=pal.pil, out=res)
        for s in (-1, 1):
            ux = su + s * (sw / 2 + 0.16)
            nk.box((0.6, 0.6, 1.4), (ux, y_foot + 0.3, zf), pal.pil)
            statue((ux, y_foot + 0.3, zf + 1.4 - 0.6), 0.0, 0.8) if not lod else finial((ux, y_foot + 0.3, zf + 1.4), 1.2)
        res["anchors"]["stair_foot"] = (su, y_foot - 0.6, zf)
    # the terrace: walkable strips around the domes
    if domes is None:
        domes = [(W * 0.3, Dp / 2, min(6.5, Dp / 2 - 0.4)), (-W * 0.3, Dp / 2, min(4.2, Dp / 2 - 1.0)),
                 (0.0, Dp / 2, min(3.0, Dp / 2 - 2.0))]
    cut = sorted([(u - r - 0.8, u + r + 0.8, v, r) for u, v, r in domes])
    xs = -W / 2 + 0.5
    for a, b, v, r in cut:
        if a > xs:
            res["walk"].append([(xs, 0.5, T), (a, 0.5, T), (a, Dp - 0.5, T), (xs, Dp - 0.5, T)])
        if v - r - 0.8 > 0.5:
            res["walk"].append([(a, 0.5, T), (b, 0.5, T), (b, v - r - 0.8, T), (a, v - r - 0.8, T)])
        if v + r + 0.8 < Dp - 0.5:
            res["walk"].append([(a, v + r + 0.8, T), (b, v + r + 0.8, T), (b, Dp - 0.5, T), (a, Dp - 0.5, T)])
        xs = max(xs, b)
    if xs < W / 2 - 0.5:
        res["walk"].append([(xs, 0.5, T), (W / 2 - 0.5, 0.5, T), (W / 2 - 0.5, Dp - 0.5, T), (xs, Dp - 0.5, T)])
    tops = []
    for k, (u, v, r) in enumerate(domes):
        tops.append(dome((u, v), r, T, drum_h=r * (0.95 if k == 0 else 0.8), rise=r * 1.1, pal=pal,
                         windows=max(8, int(r * 1.8)), crown_n=0, wdetail=1 if r > 4 else 0))
    res["domes"] = [{"pos": (u, v, T), "r": r} for u, v, r in domes]
    # searchlight sockets on the terrace corners (and more along the back if asked)
    socks = [(-W / 2 + 1.4, 1.4), (W / 2 - 1.4, 1.4), (-W / 2 + 1.4, Dp - 1.4), (W / 2 - 1.4, Dp - 1.4)]
    for k in range(max(0, int(sockets) - 4)):
        socks.append((-W / 2 + W * (k + 1) / (int(sockets) - 3), Dp - 1.4))
    res["sockets"] = []
    for (sx, sy) in socks[:max(1, int(sockets))]:
        nk.cyl(0.8, 0.5, (sx, sy, T), pal.pil, seg=10, smooth=False)
        nk.cyl(0.9, 0.12, (sx, sy, T + 0.5), GILT, seg=10, smooth=False)
        nk.cyl(0.45, 0.25, (sx, sy, T + 0.62), "iron", seg=8, smooth=False)
        ox, oy = (1 if sx > 0 else -1), (-1 if sy < Dp / 2 else 1)
        aim = Vector((ox * 0.28, oy * 0.22, 1.0)).normalized()
        res["sockets"].append({"pos": (sx, sy, T + 0.87), "aim": tuple(aim)})
    res["footprint"] = [(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2, Dp, 0), (-W / 2, Dp, 0)]
    res["height"] = max(tops + [T])
    res["anchors"].update(terrace=(0.0, Dp / 2, T), great_dome=(domes[0][0], domes[0][1], tops[0]))
    res["params"] = {"width": W, "depth": Dp, "terrace_z": T, "bays": n, "bay_w": round(bw, 2)}
    return res


def palace(x, y, z, yaw=0.0, scale=1.0, group=None, seed=1, lod=0, lit=0.85, bulb_pitch=0.38, budget=19500, **params):
    """The grand theatre palace: a colonnade with mirrors, statue niches, three domes, a roof terrace with a
    balustrade and a grand stair, searchlight sockets. Returns walk (terrace strips, colonnade deck and floor,
    landings and flights), stairs (runs), rails, sockets [{pos, aim}], domes, doors, bulbs, footprint, height, tris."""
    return _place(_palace_model, x, y, z, yaw, scale, group, seed, lod, lit, bulb_pitch, budget, **params)


# ================================================================ ROTUNDA
def _rotunda_model(r=7.0, storeys=2, storey_h=4.6, bays=12, doors=1, balcony=True, dome_rise=1.0, crown_n=20, colour="cream"):
    pal = Pal(colour)
    lod = _C.lod
    res = _new_result()
    rails = res["rails"]
    bays = int(bays)
    chord = 2 * r * math.sin(PI / bays)
    apo = r * math.cos(PI / bays)
    door_set = {0}
    for k in range(1, int(doors)):
        door_set.add(((1 if k % 2 else -1) * ((k + 1) // 2) * max(1, bays // 4)) % bays)
    # bay 0 faces the front (-Y); bays run counter-clockwise seen from above
    zs = [0.0]
    for st in range(int(storeys)):
        zs.append(zs[-1] + (storey_h if st == 0 else storey_h * 0.8))
    rr = r
    for st in range(int(storeys)):
        z0, z1 = zs[st], zs[st + 1]
        rad = r if st == 0 else (r - 1.4 if balcony else r)
        ch = 2 * rad * math.sin(PI / bays)
        ap = rad * math.cos(PI / bays)
        for i in range(bays):
            a = TAU * i / bays - PI / 2
            F = facade(ap * math.cos(a), ap * math.sin(a), 0, a + PI / 2)
            if st == 0 and i in door_set and ch >= 3.5:
                door(F, 0, (-ch / 2, ch / 2, z0, z1), pal, w=3.0)
                res["doors"].append({"pos": tuple(F.p(0, -0.3, z0)), "yaw": F.yaw, "w": 3.0, "h": 3.2})
            else:
                w = min(2.4, ch - 0.9)
                window(F, 0, w, z0 + (0.5 if st == 0 else 0.7), z1 - 0.5 - w / 2, cell=(-ch / 2, ch / 2, z0, z1), wall=pal.body,
                       reveal=pal.reveal, frame=GILT, chandelier=(st == 0 and w > 1.8) or None)
            if not lod:
                F.box(ch / 2, -0.12, z0, 0.45, 0.24, z1 - z0, pal.pil)
                if _C.level < 2:
                    F.box(ch / 2, -0.18, z1 - 0.6, 0.6, 0.36, 0.26, GILT)
        rr = rad
        nk.cyl(rad + 0.5, 0.4, (0, 0, z1), pal.pil, seg=bays * 2, smooth=False)
        nk.cyl(rad + 0.6, 0.12, (0, 0, z1 - 0.12), GILT, seg=bays * 2, smooth=False)
        bulbs([((rad + 0.62) * math.cos(TAU * k / (bays * 3)), (rad + 0.62) * math.sin(TAU * k / (bays * 3)), z1 + 0.25) for k in range(bays * 3 + 1)],
              "cornice", 0.38)
        if st == 0 and balcony and storeys > 1:
            # the ring balcony on the lower drum's roof
            zb = z1 + 0.4
            ro = r + 0.45
            ri = r - 1.4
            nseg = bays * 2
            for k in range(nseg):
                a0, a1 = TAU * k / nseg, TAU * (k + 1) / nseg
                q = [(ri * math.cos(a0), ri * math.sin(a0), zb), (ro * math.cos(a0), ro * math.sin(a0), zb),
                     (ro * math.cos(a1), ro * math.sin(a1), zb), (ri * math.cos(a1), ri * math.sin(a1), zb)]
                poly(q, PAVING, (0, 0, 1))
                if k % 2 == 0:
                    a2 = TAU * (k + 2) / nseg
                    res["walk"].append([(ri * math.cos(a0), ri * math.sin(a0), zb), (ro * math.cos(a0), ro * math.sin(a0), zb),
                                        (ro * math.cos(a1), ro * math.sin(a1), zb), (ro * math.cos(a2), ro * math.sin(a2), zb),
                                        (ri * math.cos(a2), ri * math.sin(a2), zb)])
            for k in range(bays):
                a0, a1 = TAU * k / bays, TAU * (k + 1) / bays
                balustrade((ro * math.cos(a0), ro * math.sin(a0)), (ro * math.cos(a1), ro * math.sin(a1)), zb, pal.pil, GILT, 0.5,
                           chord, rails=rails)
            res["anchors"]["balcony"] = (0.0, -(ri + ro) / 2, zb)
    ztop = zs[-1] + 0.4
    # the dome directly on the top cornice (no drum)
    zb = ztop
    rise = rr * dome_rise
    prof = [(rr * 1.0, 0.0), (rr * 0.98, 0.2), (rr * 0.88, 0.45), (rr * 0.66, 0.7), (rr * 0.36, 0.9), (rr * 0.1, 1.0)]
    prof = [(a, b * rise) for a, b in prof]
    ribs = max(10, bays)
    nk.lathe(prof, (0, 0, zb), pal.roof, seg=ribs * (1 if lod else 2))
    for i in range(ribs):
        a = TAU * i / ribs
        line = [((q + 0.05) * math.cos(a), (q + 0.05) * math.sin(a), zb + h) for q, h in prof]
        if not lod:
            nk.tube(line, 0.07, GILT, sides=4)
        bulbs(line, "dome_rib", 0.45)
    # the bulb crown round the lantern
    cz = zb + rise * 0.86
    cr = rr * 0.4
    for i in range(int(crown_n)):
        a = TAU * i / crown_n
        hh = 0.7 + 0.8 * (1 + math.cos(a * 5)) / 2
        p = (cr * math.cos(a), cr * math.sin(a), cz)
        q = (p[0], p[1], cz + hh)
        if not lod:
            nk.tube([p, q], 0.04, GILT, sides=3)
        bulbs([p, q], "crown", 0.26)
        gem((q[0], q[1], q[2] + 0.14), 0.13, "neon_pink" if i % 4 == 0 else BULB)
    nk.torus(cr, 0.08, (0, 0, cz), GILT, seg=24, sides=4)
    nk.torus(cr, 0.05, (0, 0, cz + 0.7), GILT, seg=24, sides=4)
    nk.cyl(0.5, 1.2, (0, 0, zb + rise - 0.1), LANTERN, seg=8, smooth=False)
    nk.lathe([(0.7, 0), (0.5, 0.4), (0.12, 0.9), (0.03, 1.8)], (0, 0, zb + rise + 1.1), GILT, seg=8)
    gem((0, 0, zb + rise + 3.0), 0.18)
    nk.cyl(r + 0.6, 0.45, (0, 0, -0.45), pal.base, seg=bays * 2, smooth=False)
    res["footprint"] = [(r * math.cos(TAU * k / 16), r * math.sin(TAU * k / 16), 0) for k in range(16)]
    res["height"] = zb + rise + 3.2
    res["anchors"].update(counter=(0.0, -r - 1.8, 0.0), centre=(0.0, 0.0, 0.0), crown=(0.0, 0.0, cz))
    res["params"] = {"r": r, "storeys": storeys, "bays": bays}
    return res


def rotunda(x, y, z, yaw=0.0, scale=1.0, group=None, seed=1, lod=0, lit=0.9, bulb_pitch=0.36, budget=7500, **params):
    """A small round bar pavilion: arched bays glowing all round, a ring balcony, a ribbed crimson dome with a
    bulb crown. (x, y, z) = drum centre at ground; the main door faces yaw. Returns doors, walk (balcony ring
    pieces), rails, anchors (counter, balcony, crown), footprint, bulbs, height, tris."""
    return _place(_rotunda_model, x, y, z, yaw, scale, group, seed, lod, lit, bulb_pitch, budget, **params)


# ================================================================ SHOPFRONT
def _shop_layout(W, c, door_side):
    """Ground bays (u0, u1, kind) for a narrow front: a 3.8 m door bay always, display bays in what is left."""
    inner = W - 2 * c
    rest = inner - 3.8
    nd = 0 if rest < 1.1 else 1 if rest < 4.6 else 2
    if nd == 0:
        return [(-W / 2 + c, W / 2 - c, "door")]
    dw = rest / nd
    if nd == 2:
        u = -W / 2 + c
        return [(u, u + dw, "display"), (u + dw, u + dw + 3.8, "door"), (u + dw + 3.8, W / 2 - c, "display")]
    if door_side < 0:
        return [(-W / 2 + c, -W / 2 + c + 3.8, "door"), (-W / 2 + c + 3.8, W / 2 - c, "display")]
    return [(-W / 2 + c, W / 2 - c - 3.8, "display"), (W / 2 - c - 3.8, W / 2 - c, "door")]


def _shopfront_model(width=8.0, depth=9.0, storeys=2, ground_h=5.2, storey_h=3.5, canopy="awning", door_side=1,
                     crest="fan", roof="mansard", colour="cream", party=(0.0, 0.0), party_d=(0.0, 0.0), **_):
    W, D = float(width), float(depth)
    pal = Pal(colour)
    lod = _C.lod
    res = _new_result()
    S = int(storeys)
    H = ground_h + (S - 1) * storey_h
    c = 0.5
    exposed = [party[0] <= 0.0, party[1] <= 0.0]
    F = facade(0, 0, 0, 0.0)
    bays = _shop_layout(W, c, door_side)
    edges = sorted({b[0] for b in bays} | {b[1] for b in bays})
    if lod:
        nk.box((W, D, H), (0, D / 2, 0), pal.body)
        nk.box((W + 0.4, D + 0.3, 0.35), (0, D / 2 - 0.15, H), pal.pil)
        for u0, u1, kind in bays:
            uc = (u0 + u1) / 2
            if kind == "door":
                F.face(opening(uc, 3.0, 0.0, 3.3, "arch", 3), -0.02, PANE_HOT)
            else:
                F.face([(u0 + 0.3, 0.5), (u1 - 0.3, 0.5), (u1 - 0.3, 3.4), (u0 + 0.3, 3.4)], -0.02, PANE_HOT)
        nu = max(1, int(round((W - 2 * c) / 2.6)))
        for st in range(1, S):
            z0 = ground_h + (st - 1) * storey_h
            for k in range(nu):
                uc = -W / 2 + c + (W - 2 * c) * (k + 0.5) / nu
                w = min(1.5, (W - 2 * c) / nu - 0.9)
                F.face(opening(uc, w, z0 + 0.7, z0 + storey_h - 0.5 - w / 2, "arch", 3),
                       -0.02, PANE_HOT if _C.rng.random() < _C.lit else PANE_DARK)
        for u in (-W / 2 + c / 2, W / 2 - c / 2):
            F.box(u, -0.1, 0, c, 0.2, H, pal.pil)
        nk.box((W - 0.4, 1.4, 0.12), (0, -0.7, 3.7), pal.accent)
        strip((-W / 2 + 0.3, -1.45, 3.7), (W / 2 - 0.3, -1.45, 3.7), kind="canopy")
        strip((-W / 2, -0.45, H + 0.2), (W / 2, -0.45, H + 0.2), kind="cornice")
        if roof == "mansard":
            lo = [(-W / 2 + 0.3, 0.4), (W / 2 - 0.3, 0.4), (W / 2 - 0.3, D - 0.3), (-W / 2 + 0.3, D - 0.3)]
            for i in range(4):
                j = (i + 1) % 4
                poly([(*lo[i], H + 0.35), (*lo[j], H + 0.35), ((lo[j][0]) * 0.6, lo[j][1] * 0.8 + D * 0.1, H + 2.4),
                      ((lo[i][0]) * 0.6, lo[i][1] * 0.8 + D * 0.1, H + 2.4)], pal.roof,
                     ((lo[i][0] + lo[j][0]) / 2, (lo[i][1] + lo[j][1]) / 2 - D / 2, 0.6))
        for u0, u1, kind in bays:
            if kind == "door":
                res["doors"].append({"pos": tuple(F.p((u0 + u1) / 2, -0.3, 0)), "yaw": 0.0, "w": 3.0, "h": 3.2})
        res["footprint"] = [(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2, D, 0), (-W / 2, D, 0)]
        res["height"] = H + 2.5
        res["params"] = {"width": W, "depth": D, "storeys": S, "H": H, "colour": colour, "crest": crest, "kind": "shopfront"}
        return res
    # ---- ground storey: the door bay and display windows with drapes
    for u0, u1, kind in bays:
        uc = (u0 + u1) / 2
        if kind == "door":
            door(F, uc, (u0, u1, 0, ground_h), pal)
            res["doors"].append({"pos": tuple(F.p(uc, -0.3, 0)), "yaw": 0.0, "w": 3.0, "h": 3.2})
        else:
            w = u1 - u0 - 0.5
            window(F, uc, w, 0.55, ground_h - 0.75 - (min(w, 2.4) / 2 if w < 2.4 else 0.0),
                   cell=(u0, u1, 0, ground_h), wall=pal.body, reveal=pal.reveal, frame=pal.trim,
                   kind="arch" if w < 2.4 else "rect", lit=True, chandelier=w > 1.6, depth=0.45)
            if w > 1.2:
                F.box(uc, 0.2, 0.55, w * 0.6, 0.5, 0.5, "velvet_red")         # the display plinth
                for k in range(max(1, int(w / 0.9))):
                    gem(F.p(uc - w * 0.3 + w * 0.6 * (k + 0.5) / max(1, int(w / 0.9)), 0.2, 1.22), 0.12, "neon_pink" if k % 2 else LANTERN)
    # ---- upper storeys: arched windows
    nu = max(1, int(round((W - 2 * c) / 2.6)))
    ue = [-W / 2 + c + (W - 2 * c) * k / nu for k in range(nu + 1)]
    for st in range(1, S):
        z0, z1 = ground_h + (st - 1) * storey_h, ground_h + st * storey_h
        for k in range(nu):
            u0, u1 = ue[k], ue[k + 1]
            w = min(1.6, u1 - u0 - 0.9)
            window(F, (u0 + u1) / 2, w, z0 + 0.7, z1 - 0.45 - w / 2, cell=(u0, u1, z0, z1), wall=pal.body, reveal=pal.reveal,
                   frame=pal.trim, seg=6)
    # ---- piers, pilasters, string course, base
    for s in (-1, 1):
        F.box(s * (W / 2 - c / 2), -0.12, 0, c, 0.24, H, pal.pil)
        F.box(s * (W / 2 - c / 2), -0.16, H - 0.6, c + 0.15, 0.34, 0.3, pal.trim)
    for u in edges[1:-1]:
        F.box(u, -0.1, 0, 0.4, 0.2, ground_h - 0.25, pal.pil)
    for u in ue[1:-1]:
        if S > 1:
            F.box(u, -0.09, ground_h, 0.36, 0.18, H - ground_h - 0.4, pal.pil)
    F.box(0, -0.17, ground_h - 0.22, W + 0.1, 0.34, 0.24, pal.trim)
    for u0, u1, kind in bays:
        if kind != "door":
            F.box((u0 + u1) / 2, -0.15, 0, u1 - u0, 0.3, 0.5, pal.base)
    # ---- the canopy: a small bulb marquee over the door, or a striped awning across the front
    if canopy == "bulb":
        du = [(u0 + u1) / 2 for u0, u1, k in bays if k == "door"][0]
        G = Fac(F.M @ Matrix.Translation((du, 0, 0)))
        marquee(G, 4.0 if W >= 5.6 else W - 2 * c, 1.6, 3.8, pal, "bowed" if W >= 7 else "flat", fh=0.75, res=res)
    elif canopy:
        za, dp = 4.45, 1.4
        k = max(4, int((W - 0.6) / 0.6))
        for j in range(k):
            a0, a1 = -W / 2 + 0.3 + (W - 0.6) * j / k, -W / 2 + 0.3 + (W - 0.6) * (j + 1) / k
            m = "velvet_red" if j % 2 else "cloth_white"
            poly([F.p(a0, -0.05, za), F.p(a1, -0.05, za), F.p(a1, -dp, za - 0.75), F.p(a0, -dp, za - 0.75)], m, (0, -0.6, 1))
            poly([F.p(a0, -dp, za - 0.75), F.p(a1, -dp, za - 0.75), F.p((a0 + a1) / 2, -dp, za - 1.0)], m, F.out)
        bulbs([F.p(-W / 2 + 0.3, -dp - 0.05, za - 0.77), F.p(W / 2 - 0.3, -dp - 0.05, za - 0.77)], "awning", 0.36)
        res["anchors"]["awning_z"] = (0.0, -dp, za - 1.0)
    # ---- the sides, back and cornice
    for s in (-1, 1):
        idx = 0 if s < 0 else 1
        Fs = facade(s * W / 2, D / 2, 0, s * PI / 2)
        def uy(t):
            return (-D / 2 + t) if s > 0 else (D / 2 - t)
        ph, pd = party[idx], party_d[idx]
        if exposed[idx]:
            Fs.face([(-D / 2, 0), (D / 2, 0), (D / 2, H), (-D / 2, H)], 0, pal.body)
            if S > 1 and D > 5:
                window(Fs, uy(D * 0.5), 1.2, H - storey_h + 0.7, H - 0.5 - 0.6, wall=pal.body, reveal=pal.reveal,
                       frame=pal.trim, detail=1, seg=6)
        else:
            pdd = min(D, pd) if pd > 0 else D
            if H > ph + 0.05:
                a, b = sorted((uy(0), uy(pdd)))
                Fs.face([(a, ph), (b, ph), (b, H), (a, H)], 0, pal.body)
            if pdd < D:
                a, b = sorted((uy(pdd), uy(D)))
                Fs.face([(a, 0), (b, 0), (b, H), (a, H)], 0, pal.body)
    facade(0, D, 0, PI).face([(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)], 0, pal.body)
    ovl, ovr = (0.3 if exposed[0] else 0.0), (0.3 if exposed[1] else 0.0)
    xa, xb = -W / 2 - ovl, W / 2 + ovr
    nk.box((xb - xa, D + 0.35, 0.36), ((xa + xb) / 2, (D - 0.35) / 2, H), pal.pil)
    nk.box((xb - xa - 0.2, D + 0.2, 0.16), ((xa + xb) / 2, (D - 0.2) / 2, H - 0.16), pal.trim)
    bulbs([(xa + 0.1, -0.42, H + 0.18), (xb - 0.1, -0.42, H + 0.18)], "cornice")
    zr = H + 0.36
    top = zr
    if roof == "mansard":
        x0, x1, y0, y1 = -W / 2 + 0.25, W / 2 - 0.25, 0.35, D - 0.3
        hm, ins = min(2.2, W * 0.3), min(0.9, W * 0.12)
        lo = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        hi = [(x0 + ins, y0 + ins), (x1 - ins, y0 + ins), (x1 - ins, y1 - ins), (x0 + ins, y1 - ins)]
        for i in range(4):
            j = (i + 1) % 4
            poly([(*lo[i], zr), (*lo[j], zr), (*hi[j], zr + hm), (*hi[i], zr + hm)], pal.roof,
                 ((lo[i][0] + lo[j][0]) / 2, (lo[i][1] + lo[j][1]) / 2 - (y0 + y1) / 2, 0.6))
        poly([(*h, zr + hm) for h in hi], pal.roof, (0, 0, 1))
        bulbs([(hi[0][0], hi[0][1], zr + hm + 0.08), (hi[1][0], hi[1][1], zr + hm + 0.08)], "roof_curb", 0.4)
        top = zr + hm
        crest_z, crest_d = zr + 0.1, -0.15
    else:
        F.box(0, 0.05, zr, W - 0.1, 0.4, 0.8, pal.body if pal.name != "cream" else pal.pil)
        F.box(0, 0.0, zr + 0.8, W, 0.5, 0.14, pal.trim)
        crest_z, crest_d = zr + 0.94, -0.1
    for s in (-1, 1):
        finial(F.p(s * (W / 2 - c / 2), -0.08, crest_z if roof != "mansard" else zr), 0.8)
    if crest != "none":
        Rc = max(1.0, min(1.8, W * 0.16))
        F.box(0, crest_d + 0.1, crest_z - 0.05, Rc * 2 + 0.3, 0.5, 0.3, pal.trim)
        top = max(top, make_crest(F, crest, crest_z + 0.25, Rc, pal, d=crest_d - 0.1))
    res["footprint"] = [(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2, D, 0), (-W / 2, D, 0)]
    res["height"] = top
    res["anchors"].update(front=(0.0, 0.0, 0.0), shop=(res["doors"][0]["pos"][0], -2.2, 0.0), cornice=(0.0, -0.4, H))
    res["params"] = {"width": W, "depth": D, "storeys": S, "H": H, "colour": colour, "crest": crest, "roof": roof,
                     "kind": "shopfront", "bays": [k for _, _, k in bays]}
    return res


def shopfront(x, y, z, yaw=0.0, scale=1.0, group=None, seed=1, lod=0, lit=0.85, bulb_pitch=0.34, budget=3000, **params):
    """A narrow Revue shop, 5..12 m: one 3.0 x 3.2 m clear door bay (always), 0..2 display bays with drapes,
    a striped awning (canopy="awning") or a small bulb marquee (canopy="bulb"), arched upper windows, a small crest,
    roof mansard|flat. Parameters: width 5..12 (8), depth 6..12 (9), storeys 1..3 (2), ground_h 5.0..5.8 (5.2),
    storey_h 3.2..4 (3.5), door_side -1|1 (where the door goes when there is one display bay), crest, colour,
    party / party_d as theatre(). Returns the same data as theatre() (doors, bulbs, marquee if any, footprint,
    height, anchors.shop = the SHOP mark spot, params, tris). 1.5k..3k triangles; lod 1 under 500."""
    return _place(_shopfront_model, x, y, z, yaw, scale, group, seed, lod, lit, bulb_pitch, budget, **params)


# ================================================================ ROW
def row(points, z=0.0, seed=1, side="left", width=(12.0, 22.0), depth=(20.0, 28.0), storeys=(2, 4), lod=0, gap=0.0,
        terrace_ends=False, mix=0.0, shop_width=(5.0, 10.0), shop_depth=(7.0, 11.0), shop_storeys=(1, 3), **common):
    """Lay a varied run of theatres (and shopfronts, a fraction `mix` 0..1 of the sites) along a frontage polyline
    [(x, y), ...]. side = which side of the direction of travel the buildings stand on (their fronts face the
    street). Neighbours abut with shared party walls; no two neighbours share crest or colour. `common` holds
    parameters for every building (theatre-only keys are ignored by shopfronts). Returns the list of results;
    each has "params" (with "kind": theatre | shopfront) and "yaw"."""
    rng = random.Random(seed)
    out, plans = [], []
    for a, b in zip(points, points[1:]):
        a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
        d = b - a
        L = d.length
        lo = min(width[0], shop_width[0]) if mix > 0 else width[0]
        if L < lo:
            continue
        u = d / L
        nrm = Vector((-u.y, u.x, 0))
        face = -nrm if side == "left" else nrm
        yaw = math.atan2(face.x, -face.y)
        right = Vector((math.cos(yaw), math.sin(yaw), 0))   # the building's local +X
        s = 0.0
        while L - s >= lo - 1e-6:
            rem = L - s
            kind = "shopfront" if rng.random() < mix else "theatre"
            rng_w = shop_width if kind == "shopfront" else width
            if rem < rng_w[0]:
                kind, rng_w = ("shopfront", shop_width) if kind == "theatre" else ("theatre", width)
                if rem < rng_w[0]:
                    break
            w = round(rng.uniform(*rng_w) * 2) / 2
            if rem - w < lo:
                w = rem if rem <= rng_w[1] else min(rng_w[1], rem - lo)
            w = max(rng_w[0], min(w, rem))
            c = a + u * (s + w / 2)
            plans.append({"pos": c, "yaw": yaw, "w": w, "right": right, "kind": kind})
            s += w + gap
    prev = None
    for pl in plans:
        p = dict(common)
        if "colour" not in common:
            p["colour"] = rng.choice([cc for cc in COLOURS if not prev or cc != prev["colour"]])
        if "crest" not in common:
            p["crest"] = rng.choice([cc for cc in CRESTS if not prev or cc != prev["crest"]])
        p["width"] = pl["w"]
        if pl["kind"] == "shopfront":
            p.setdefault("depth", round(rng.uniform(*shop_depth)))
            p.setdefault("storeys", rng.randint(*shop_storeys))
            p.setdefault("roof", rng.choice(("mansard", "flat")))
            p.setdefault("canopy", rng.choice(("awning", "bulb")))
            p.setdefault("door_side", rng.choice((-1, 1)))
            pl["H"] = p.get("ground_h", 5.2) + (p["storeys"] - 1) * p.get("storey_h", 3.5)
            pl["D"] = p["depth"]
        else:
            p.setdefault("depth", round(rng.uniform(*depth)))
            p.setdefault("storeys", rng.randint(storeys[0], storeys[1]))
            p.setdefault("roof", rng.choice(("mansard", "mansard", "dome", "flat")))
            p.setdefault("blade_side", rng.choice((-1, 1)))
            p.setdefault("blade_shape", rng.choice(("rect", "pennant", "arch", "tower")))
            p.setdefault("marquee_shape", rng.choice(("flat", "bowed", "chevron")))
            p.setdefault("marquee_bays", 3 if pl["w"] >= 15 else 1)
            p.setdefault("posters", 2)
            pl["H"] = p.get("ground_h", 5.8) + (p["storeys"] - 1) * p.get("storey_h", 4.0)
            pl["D"] = p["depth"] - min(10.0, max(6.0, p["depth"] * 0.3))
        pl["params"] = p
        prev = p
    # party walls: a neighbour whose end touches this one's left / right end
    for i, pl in enumerate(plans):
        party, party_d = [0.0, 0.0], [0.0, 0.0]
        for j in (i - 1, i + 1):
            if 0 <= j < len(plans):
                q = plans[j]
                gapd = (q["pos"] - pl["pos"]).length - (q["w"] + pl["w"]) / 2
                if abs(gapd) < 0.05 and abs(q["yaw"] - pl["yaw"]) < 1e-3:
                    k = 1 if (q["pos"] - pl["pos"]).dot(pl["right"]) > 0 else 0
                    party[k] = q["H"]
                    party_d[k] = q["D"]
        p = dict(pl["params"])
        p["party"] = tuple(party)
        p["party_d"] = tuple(party_d)
        if pl["kind"] == "shopfront":
            r = shopfront(pl["pos"].x, pl["pos"].y, z, pl["yaw"], seed=seed * 101 + i, lod=lod, **p)
        else:
            if terrace_ends and (party[0] == 0.0 or party[1] == 0.0) and p.get("terrace") is None:
                p["terrace"] = True
                p["terrace_stair"] = -1 if party[0] == 0.0 else 1
            r = theatre(pl["pos"].x, pl["pos"].y, z, pl["yaw"], seed=seed * 101 + i, lod=lod, **p)
        r["params"].update({k: v for k, v in p.items() if isinstance(v, (int, float, str, tuple))})
        r["params"]["kind"] = pl["kind"]
        r["yaw"] = round(pl["yaw"], 4)
        out.append(r)
    return out


def build(x, y, z, yaw=0.0, scale=1.0, group=None, kind="theatre", **opts):
    """ASSETS.md entry point: kind = theatre | shopfront | supper_club | palace | rotunda."""
    return {"theatre": theatre, "shopfront": shopfront, "supper_club": supper_club, "palace": palace, "rotunda": rotunda}[kind](
        x, y, z, yaw, scale, group, **opts)


# ================================================================ preview
def _preview(outdir):
    import bpy
    os.makedirs(outdir, exist_ok=True)

    def scene():
        sc = bpy.context.scene
        w = bpy.data.worlds.new("dusk")
        sc.world = w
        w.use_nodes = True
        nt = w.node_tree
        bg = nt.nodes["Background"]
        sky = nt.nodes.new("ShaderNodeTexGradient") if False else None
        bg.inputs["Color"].default_value = (0.11, 0.07, 0.2, 1)
        bg.inputs["Strength"].default_value = 1.0
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.color = 1.6, (1.0, 0.62, 0.72)
        sun.rotation_euler = (math.radians(78), 0, math.radians(-35))
        sc.collection.objects.link(sun)
        moon = bpy.data.objects.new("moon", bpy.data.lights.new("moon", "SUN"))
        moon.data.energy, moon.data.color = 0.5, (0.6, 0.62, 1.0)
        moon.rotation_euler = (math.radians(40), 0, math.radians(150))
        sc.collection.objects.link(moon)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        sc.render.engine = "BLENDER_EEVEE"
        try:
            sc.use_nodes = True
        except Exception:  # noqa: BLE001
            pass
        try:
            sc.eevee.taa_render_samples = 32
        except AttributeError:
            pass
        sc.view_settings.view_transform = "AgX"
        try:
            sc.view_settings.look = "AgX - Punchy"
        except TypeError:
            pass
        # bloom through the compositor (Blender 5: a compositor node group on the scene)
        try:
            tree = bpy.data.node_groups.new("bloom", "CompositorNodeTree")
            rl = tree.nodes.new("CompositorNodeRLayers")
            gl = tree.nodes.new("CompositorNodeGlare")
            out = tree.nodes.new("NodeGroupOutput")
            tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            try:
                gl.inputs["Type"].default_value = "Bloom"
            except Exception:  # noqa: BLE001
                gl.glare_type = "BLOOM"
            for nm, v in (("Threshold", 1.2), ("Strength", 0.55), ("Size", 0.6)):
                try:
                    gl.inputs[nm].default_value = v
                except Exception:  # noqa: BLE001
                    pass
            tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
            tree.links.new(gl.outputs["Image"], out.inputs[0])
            sc.compositing_node_group = tree
        except Exception as e:  # noqa: BLE001
            print("no bloom:", e)
        return sc, cam

    def lamp(p, e=600, col=(1.0, 0.72, 0.42), size=0.3):
        L = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
        L.data.color, L.data.energy, L.data.shadow_soft_size = col, e, size
        L.location = p
        bpy.context.scene.collection.objects.link(L)

    def shoot(cam, pos, target, name, lens=35, res=(1600, 900)):
        sc = bpy.context.scene
        sc.render.resolution_x, sc.render.resolution_y = res
        cam.data.lens = lens
        cam.location = pos
        cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(outdir, name)
        bpy.ops.render.render(write_still=True)
        bloom(sc.render.filepath)
        print("ASSET preview", sc.render.filepath)

    def bloom(path):
        """Preview-only bloom (the web runtime has its own): blur the highlights and screen them back on."""
        import subprocess
        try:
            subprocess.run(["magick", path, "-alpha", "off", "(", "-clone", "0", "-level", "60%,100%", "-blur", "0x5", ")",
                            "(", "-clone", "0", "-level", "68%,100%", "-blur", "0x18", ")", "-background", "black",
                            "-compose", "screen", "-flatten", path], check=True)
        except Exception as e:  # noqa: BLE001
            print("bloom post failed", e)

    def ground(x0, x1, y0, y1, mat=PAVING):
        nk.box((x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, -0.1), mat)

    def light_marquees(results):
        for r in results:
            m = r.get("marquee")
            if m:
                f = m["front"]
                c = Vector(f[len(f) // 2])
                lamp((c.x, c.y, m["soffit_z"] - 0.4), 900)
            for d in r.get("doors", []):
                p = Vector(d["pos"])
                lamp((p.x, p.y, p.z + 2.0), 250)

    report = {}
    # ---- 1. four theatres from different parameter sets
    nk.reset()
    sets = [
        ("cream fan mansard 18 m, 3 storeys", dict(width=18, depth=26, storeys=3, crest="fan", roof="mansard", colour="cream",
                                                   blade_side=1, blade_shape="rect", seed=3)),
        ("crimson crown dome 26 m, 4 storeys", dict(width=26, depth=32, storeys=4, crest="crown", roof="dome", colour="crimson",
                                                    blade_side=-1, blade_shape="tower", marquee_bays=5, marquee_shape="bowed", seed=5)),
        ("pink mask flat+terrace 14 m, 2 storeys", dict(width=14, depth=22, storeys=2, crest="mask", roof="flat", terrace=True,
                                                        terrace_stair=1, colour="pink", blade_side=-1, blade_shape="pennant",
                                                        marquee_bays=1, marquee_shape="chevron", seed=7)),
        ("black-and-gold shell mansard 30 m, 3 storeys", dict(width=30, depth=34, storeys=3, crest="shell", roof="mansard",
                                                              colour="black_gold", blade_side=1, blade_shape="arch", marquee_bays=5,
                                                              posters=4, seed=9)),
    ]
    xs, res4 = 0.0, []
    for label, p in sets:
        W = p["width"]
        r = theatre(xs + W / 2, 0, 0, 0.0, **p)
        res4.append(r)
        report[label] = (r["tris"], r["bulb_count"])
        lr = theatre(xs + W / 2, 300, 0, 0.0, lod=1, **p)
        report[label + " lod1"] = (lr["tris"],)
        xs += W + 10 + (8 if p.get("terrace_stair") else 0)
    ground(-10, xs + 10, -30, 80)
    ground(-10, xs + 10, 270, 350)
    nk.build()
    sc, cam = scene()
    light_marquees(res4)
    mid = xs / 2
    shoot(cam, (mid, -112, 14), (mid, 0, 10), "theatre_sheet.png", lens=35, res=(2400, 900))
    for i, r in enumerate(res4):
        c = Vector(r["doors"][0]["pos"])
        W = sets[i][1]["width"]
        d = 18 + W * 0.9
        shoot(cam, (c.x + d * 0.45, c.y - d, 6.0), (c.x, c.y + 4, 9.0 + W * 0.12), f"theatre_{i}_34.png", lens=30, res=(1200, 900))
    try:
        import subprocess
        args = ["magick", "montage", "-background", "#140d1c", "-fill", "#ffd9a0", "-pointsize", "22"]
        for i, (label, _p) in enumerate(sets):
            args += ["-label", f"{label}  [{res4[i]['tris']} tris, {res4[i]['bulb_count']} bulbs]",
                     os.path.join(outdir, f"theatre_{i}_34.png")]
        args += ["-tile", "4x1", "-geometry", "+6+6", os.path.join(outdir, "theatre_four_sets.png")]
        subprocess.run(args, check=True)
    except Exception as e:  # noqa: BLE001
        print("montage failed", e)
    shoot(cam, (mid, 300 - 112, 14), (mid, 300, 10), "theatre_lod_sheet.png", lens=35, res=(2400, 900))
    # ---- 2. a street row from guest eye level
    nk.reset()
    pts = [(0, 0), (60, 0), (95, -14)]
    rr = row(pts, z=0.0, seed=4, side="left", width=(12, 20), terrace_ends=False)
    report["row"] = [(r["params"]["width"], r["params"]["colour"], r["params"]["crest"], r["tris"]) for r in rr]
    rr2 = row([(95, -32), (0, -32)], z=0.0, seed=8, side="left", width=(13, 19))
    ground(-20, 120, -60, 40)
    nk.build()
    sc, cam = scene()
    light_marquees(rr + rr2)
    shoot(cam, (-6, -6.5, 1.7), (40, -2.0, 5.0), "row_eye.png", lens=24)
    shoot(cam, (50, -24, 1.7), (10, -6, 5.5), "row_eye_back.png", lens=24)
    shoot(cam, (48, -75, 38), (48, -8, 6), "row_aerial.png", lens=30)
    # ---- 2b. a mixed street of shopfronts and theatres from eye level
    nk.reset()
    mr = row([(0, 0), (75, 0)], z=0.0, seed=3, side="left", mix=0.55, width=(12, 16))
    mr2 = row([(75, -16), (0, -16)], z=0.0, seed=12, side="left", mix=0.6, width=(12, 15))
    report["mixed_row"] = [(r["params"]["kind"], r["params"]["width"], r["params"]["colour"], r["params"]["crest"], r["tris"])
                           for r in mr + mr2]
    ground(-20, 95, -40, 30)
    nk.build()
    sc, cam = scene()
    light_marquees(mr + mr2)
    for r in mr + mr2:
        if r["params"]["kind"] == "shopfront":
            p_ = Vector(r["anchors"]["front"])
            lamp((p_.x, p_.y - 2.0 * (1 if p_.y < -8 else -1) * -1, 3.2), 220)
    shoot(cam, (-4, -5.5, 1.7), (40, -1.5, 4.5), "row_mixed_eye.png", lens=24)
    # ---- 3. the palace from the theatre bowl
    nk.reset()
    pr = palace(0, 0, 0, 0.0, width=58, depth=12, terrace_z=10, colonnade=(-10, 12), stair_u=-21.0, stair_w=4.0, seed=2)
    report["palace"] = (pr["tris"], pr["bulb_count"])
    report["palace sockets"] = pr["sockets"]
    plr = palace(0, 80, 0, 0.0, width=58, depth=12, terrace_z=10, colonnade=(-10, 12), stair_u=-21.0, lod=1, seed=2)
    report["palace lod1"] = (plr["tris"],)
    ground(-50, 50, -60, 20)
    nk.build()
    sc, cam = scene()
    for u in (-20, -5, 10, 22):
        lamp((u, -6, 3.0), 700)
    shoot(cam, (8, -46, 5.5), (2, 0, 10), "palace_from_bowl.png", lens=26)
    shoot(cam, (-40, -42, 24), (0, 4, 8), "palace_34.png", lens=30)
    # ---- 4. the supper club (and the rotunda)
    nk.reset()
    sr = supper_club(0, 0, 0, 0.0, width=26, depth=11, storeys=1, seed=3)
    report["supper_club"] = (sr["tris"], sr["bulb_count"])
    sr2 = supper_club(34, 0, 0, 0.0, width=18, depth=10, storeys=2, colour="pink", seed=6, awning="flat")
    report["supper_club 2 storeys"] = (sr2["tris"],)
    ro = rotunda(-22, -4, 0, 0.0, r=7.0, storeys=2, bays=12, seed=4)
    report["rotunda"] = (ro["tris"], ro["bulb_count"])
    ro2 = rotunda(58, -4, 0, 0.0, r=5.0, storeys=1, bays=10, seed=4, colour="crimson")
    report["rotunda small"] = (ro2["tris"],)
    report["supper seats"] = sr["tables"][0]
    ground(-40, 75, -40, 25)
    nk.build()
    sc, cam = scene()
    light_marquees([sr, sr2, ro])
    for u in (-10, 0, 10, 30, 40):
        lamp((u, -4, 2.5), 400)
    shoot(cam, (6, -24, 9), (4, 3, 4.5), "supper_club.png", lens=28)
    shoot(cam, (-42, -30, 9), (-21, -3, 8.5), "rotunda.png", lens=30)
    shoot(cam, (16, -52, 30), (16, 0, 3), "club_rotunda_aerial.png", lens=30)
    import json
    with open(os.path.join(outdir, "report.json"), "w") as f:
        json.dump(report, f, indent=1, default=str)
    for k, v in report.items():
        print("REPORT", k, v)


if __name__ == "__main__":
    d = A.preview_dir()
    if d:
        _preview(d)
