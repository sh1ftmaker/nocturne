"""asset_circuitblock: Velvet Circuit neon tenement / arcade block (dark violet brick, flat roof, lit windows).

    build(x, y, z, yaw=0.0, scale=1.0, group=None, preset=None, **opts) -> dict
    row(points, seed=1, side="left", presets=None, z=0.0, ...) -> [dict, ...]
    PRESETS  six named parameter sets with different silhouettes (see below)

Placement: (x, y, z) = centre of the footprint at street level. Facing follows nk: yaw 0 faces south (-Y);
the front's outward vector is (sin yaw, -cos yaw). Faces are named from someone looking at the front:
'front' (-Y local), 'back' (+Y), 'left' (-X), 'right' (+X).
Geometry only (no colliders, walk surfaces or marks): the returned dict carries what the land needs.

Options (ranges; every dimension inside is derived from them, bays are added, not stretched):
    width          frontage, 7 .. 26 m                                   (12)
    depth          8 .. 16 m                                             (10)
    storeys        3 .. 5 (ground floor included)                        (4)
    ground_h       ground storey height, 4.2 .. 5.5 m                    (4.6)  door clear 3.2 m
    storey_h       upper storey height, 3.2 .. 4.2 m                     (3.6)
    bays           window bays on the front, 2 .. 8                      (round(width / 3.2))
    ground         'arcade' (bays of roll shutters, glowing cabinets) | 'club' (3 m door, canopy, rope posts) |
                   'cafe' (glazed front, striped awning) | 'blank' (service door, posters)        ('club')
    awning         True / False (cafe striped awning, arcade steel canopy)            (by ground type)
    windows        'arched' | 'grid'                                     ('arched')
    lit            fraction of windows lit (per window, by seed), 0 .. 1  (0.85)
    window_mix     weights of (magenta, cyan, amber) lit panes            ((0.40, 0.15, 0.45))
    wall           'violet' | 'plum' | 'slate' | 'soot'                  ('violet')
    trim           'stone' (lighter bands) | 'dark'                      ('stone')
    neon           (cornice/arch colour, strip colour): assetkit colour names or '#hex'   (('pink', 'cyan'))
    neon_strips    'corners' | 'pilasters' | 'centre' | 'none'           ('corners')
    arch_neon      storeys (indices >= 1) whose front arches get a neon trace, or 'top' / 'none'  ('top')
    cornice        True / False (projecting cornice with neon tube)     (True)
    cornice_neon   'front' | 'all' | 'none'                              ('front')
    parapet_h      0.6 .. 1.4 m                                          (0.9)
    pediment       raised centre of the front parapet, 0 .. 4 m          (0)
    setback        top storey inset all round, 0 or 1.2 .. 3 m           (0)
    turret         None | 'left' | 'right': round corner turret rising above the roof        (None)
    fire_escape    None | 'left' | 'right'                               (None)
    fe_floors      landings, 1 .. storeys-1                              (storeys - 1)
    roof_kit       'auto' (by seed) or a tuple from 'tank' 'hvac' 'vent' 'billboard' 'antenna' 'skylight' 'hatch'
                   ('auto'; a roof hatch is added at lod 0)
    bulbs          gold bulb spacing along the parapet (m), 0 = none     (1.2)
    bead_storeys   also bead the front string courses with gold bulbs    (False)
    bulb_mesh      model the parapet / string-course bulbs as geometry (False: they are returned as
                   "bulb_rows" for nklight.bulbs, as docs/light/AUTHORING.md asks; previews use True)
    roof_deck      True: railing on the parapet, stair hut with a 3.0 x 3.2 m door, deck outline returned   (False)
    sockets        skybridge sockets {'left': [2], 'right': [2, 3], 'front': [], 'back': []} by storey (>= 1)
    socket_u       {'left': 1.5, ...} offset of the socket along its face from the face centre   ({})
    sign           None or a dict for asset_neonsign.draw plus at=(u, z) on the front (wall / blade / roof)
    seed           any int: window pattern, colours, roof clutter        (1)
    lod            0 full (~2.5k tris), 1 (~1.2k), 2 (~350: massing, panes, neon)

Returns {"preset", "footprint": (w, d), "corners": 4 world xy, "height": top z above base, "roof_z": world z of
the roof deck, "yaw", "collider": {cx, cy, sx, sy, yaw, z0, z1}, "doors": [{kind, pos, yaw, w, h}],
"deck": None | {"outline": world xy ring, "z", "obstacles": [world xy rings]}, "sockets": [{face, level, pos,
yaw, w, h}], "fascia": {pos, yaw, w, h} (a nk.sign / board slot over the shopfront), "billboard": None |
{pos, yaw, w, h}, "signs": [...], "lights": [{pos, color, radius}], "bulb_rows": [{points, spacing, closed}]
(feed each to nklight.bulbs), "tris": n, "sign_tris": n}.
lod 0 cuts real openings: windows sit RECESS (0.22 m) deep behind stone reveals with glazing bars, and the
club / cafe / arcade shopfronts open onto shallow lit interiors (back wall, counter or bar, shelves, cabinets).
Door / socket pos is the bottom centre of the opening on the wall plane; yaw is the outward facing.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assetkit as ak  # noqa: E402
import asset_neonsign  # noqa: E402
import nk  # noqa: E402
from mathutils import Vector as V  # noqa: E402

PI = math.pi

# ------------------------------------------------------------------ materials
WALLS = {
    "violet": nk.mat_def("circuit_brick_violet", "#45305f", 0.85, 0.0),
    "plum": nk.mat_def("circuit_brick_plum", "#522a4f", 0.85, 0.0),
    "slate": nk.mat_def("circuit_brick_slate", "#363452", 0.8, 0.05),
    "soot": nk.mat_def("circuit_brick_soot", "#2a2233", 0.85, 0.0),
}
TRIMS = {"stone": nk.mat_def("circuit_stone_band", "#8a76a0", 0.6, 0.0),
         "dark": nk.mat_def("circuit_stone_dark", "#564870", 0.6, 0.05)}
ROOF = nk.mat_def("circuit_roof_tar", "#3a3448", 0.7, 0.0)
STEEL = nk.mat_def("circuit_steel_dark", "#4a3f5c", 0.4, 0.8)
GLOSSBLK = nk.mat_def("circuit_black_gloss", "#0e0a14", 0.15, 0.4)
DARKWIN = nk.mat_def("circuit_window_dark", "#1a1226", 0.08, 0.5)
DOOR = nk.mat_def("circuit_door_dark", "#08060c", 0.5, 0.0)
SHUTTER = nk.mat_def("circuit_shutter", "#5a5468", 0.45, 0.7)
# lit windows: names contain "window" so the light runtime lights them (docs/light/AUTHORING.md); 3 tints only
WIN = {"m": nk.mat_def("circuit_window_magenta", "#ff3aa8", 0.4, 0.0, "#ff3aa8", 1.3),
       "c": nk.mat_def("circuit_window_cyan", "#3ad8ff", 0.4, 0.0, "#2ad4ff", 1.2),
       "w": nk.mat_def("circuit_window_amber", "#ffb040", 0.4, 0.0, "#ffa030", 1.4)}
INTERIOR = nk.mat_def("circuit_shop_interior", "#3a2230", 0.7, 0.0, "#8a3a3a", 0.45)   # self-lit, no bloom
SCR_B = nk.mat_def("circuit_screen_blue", "#7a78ff", 0.3, 0.0, "#4a3cff", 1.7)
SCR_P = nk.mat_def("circuit_screen_pink", "#ff74c8", 0.3, 0.0, "#ff2e9e", 1.5)
RECESS = 0.22          # window reveal depth (lod 0)
GLOW = nk.mat_def("circuit_arcade_glow", "#ff7ad6", 0.4, 0.0, "#d23cff", 1.6)
CAFE = nk.mat_def("circuit_cafe_glow", "#ffd9a0", 0.3, 0.0, "#ffb060", 2.4)
POSTER = (nk.mat_def("circuit_poster_red", "#a0183c", 0.6, 0.0, "#ff2050", 0.35),
          nk.mat_def("circuit_poster_violet", "#5a2a9a", 0.6, 0.0, "#8a3cff", 0.35))
AWN = ("velvet_red", "cloth_white")
LIGHT_HEX = {"m": "#ff3aa8", "c": "#2ad4ff", "w": "#ffaa48"}

# ------------------------------------------------------------------ presets
PRESETS = {
    # wide 4-storey hall, stepped pediment, club door, big neon heart on the front, fire escape left
    "heart_hall": dict(width=16, depth=11, storeys=4, bays=5, ground="club", windows="arched", wall="violet",
                       pediment=2.4, bead_storeys=True, neon=("pink", "violet"), neon_strips="pilasters", fire_escape="left",
                       roof_kit=("hvac", "hvac", "vent", "skylight"), seed=11,
                       sign=dict(shape="heart", size=3.4, color="pink", color2="red", mount="wall", at=(0, None), double=True)),
    # narrow 5-storey tower, grid windows, arcade, full-height fire escape, water tank, bolt blade sign
    "bolt_tower": dict(width=8.5, depth=10, storeys=5, bays=2, ground="arcade", windows="grid", wall="slate",
                       neon=("pink", "gold"), neon_strips="corners", fire_escape="right",
                       roof_kit=("tank", "vent", "antenna"), seed=23,
                       sign=dict(shape="bolt", size=4.2, color="pink", mount="wall", at=(0, None))),
    # 3-storey cafe house with a walkable roof deck (railing, stair hut) and a guitar blade sign
    "guitar_house": dict(width=12, depth=10, storeys=3, bays=4, ground="cafe", bead_storeys=True, windows="arched", wall="plum",
                         neon=("pink", "cyan"), neon_strips="centre", roof_deck=True, roof_kit=("hvac", "vent"),
                         seed=5, sign=dict(shape="guitar", size=5.0, color="pink", color2="cyan", mount="blade",
                                           at=(5.2, 5.0))),
    # long low 3-storey arcade, six bays, roof billboard, cyan strips
    "arcade_long": dict(width=22, depth=10, storeys=3, bays=6, ground="arcade", windows="grid", wall="soot",
                        neon=("cyan", "pink"), neon_strips="pilasters", cornice_neon="all",
                        roof_kit=("billboard", "hvac", "hvac", "vent"), seed=31),
    # corner tenement with a round turret on the right corner, club door, star on the roof
    "corner_turret": dict(width=11, depth=11, storeys=4, bays=3, ground="club", windows="arched", wall="violet",
                          turret="right", neon=("violet", "pink"), neon_strips="corners", fire_escape="left",
                          roof_kit=("tank", "hvac"), seed=47, arch_neon=(2, 3),
                          sign=dict(shape="star", size=3.0, color="gold", color2="pink", mount="roof",
                                    at=(-2.0, None), lift=0.8)),
    # 5-storey loft stack with a set-back top floor, skybridge sockets both flanks, antenna, blank ground
    "stack_loft": dict(width=10, depth=12, storeys=5, bays=3, ground="blank", windows="grid", wall="slate",
                       trim="dark", setback=1.8, neon=("cyan", "pink"), neon_strips="centre", fire_escape="left",
                       fe_floors=3, sockets={"right": [2]}, roof_kit=("antenna", "vent", "hvac"), seed=59,
                       lit=0.75, window_mix=(0.3, 0.4, 0.3)),
}

DEFAULTS = dict(width=12.0, depth=10.0, storeys=4, ground_h=4.6, storey_h=3.6, bays=None, ground="club", awning=None,
                windows="arched", lit=0.85, window_mix=(0.40, 0.15, 0.45), wall="violet", trim="stone",
                neon=("pink", "cyan"), neon_strips="corners", arch_neon="top", cornice=True, cornice_neon="front",
                parapet_h=0.9, bead_storeys=False, pediment=0.0, setback=0.0, turret=None, fire_escape=None, fe_floors=None,
                roof_kit="auto", bulbs=1.2, bulb_mesh=False, roof_deck=False, sockets=None, socket_u=None, sign=None, seed=1, lod=0)

FACE_YAW = {"front": 0.0, "right": PI / 2, "back": PI, "left": -PI / 2}


def _face(name, w, d):
    """-> origin (x, y), U (along face, viewer's left->right), N (outward), face length."""
    if name == "front":
        return V((0, -d / 2, 0)), V((1, 0, 0)), V((0, -1, 0)), w
    if name == "back":
        return V((0, d / 2, 0)), V((-1, 0, 0)), V((0, 1, 0)), w
    if name == "left":
        return V((-w / 2, 0, 0)), V((0, -1, 0)), V((-1, 0, 0)), d
    return V((w / 2, 0, 0)), V((0, 1, 0)), V((1, 0, 0)), d


class Face:
    def __init__(self, name, w, d, cx=0.0, cy=0.0):
        o, U, N, L = _face(name, w, d)
        self.name, self.o, self.U, self.N, self.L = name, o + V((cx, cy, 0)), U, N, L
        self.yaw = FACE_YAW[name]

    def p(self, u, z, off=0.0):
        q = self.o + self.U * u + self.N * off
        return (q.x, q.y, z)


# ------------------------------------------------------------------ facade parts
def _strip(kit, F, u0, u1, z0, z1, off, mat):
    kit.quad(F.p(u0, z0, off), F.p(u1, z0, off), F.p(u1, z1, off), F.p(u0, z1, off), mat)


def _fbox(kit, F, u, z, w, h, proud, mat, off=0.0):
    """Box on the face: centred at u, from z to z + h, projecting `proud` from off. Back and bottom open."""
    c = F.p(u, z, off + proud / 2)
    kit.box(c, (w, proud, h), mat, yaw=F.yaw, open_back=True)


def _arch_pts(u, zb, ww, wh, seg):
    r = ww / 2
    zs = zb + wh - r
    pts = [(u - r, zb), (u + r, zb)]
    pts += [(u + r * math.cos(PI * i / seg), zs + r * math.sin(PI * i / seg)) for i in range(seg + 1)]
    return pts, zs


def _wall_face(kit, F, z0, z1, holes, mat, split=None):
    """A wall face from z0 to z1 with openings cut out. holes: (u0, u1, hz0, hz1, arch) with arch None or
    (spring z, segments): the arched top's spandrels are filled here. split=(z, mat) uses mat below z."""
    L = F.L
    xs = sorted({-L / 2, L / 2} | {max(-L / 2, min(L / 2, h[k])) for h in holes for k in (0, 1)})

    def emit(a, b, za, zb_):
        if split and za < split[0] < zb_:
            _strip(kit, F, a, b, za, split[0], 0.0, split[1])
            za = split[0]
        _strip(kit, F, a, b, za, zb_, 0.0, split[1] if split and zb_ <= split[0] else mat)

    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-4:
            continue
        cov = sorted((h[2], h[3]) for h in holes if h[0] <= a + 1e-4 and h[1] >= b - 1e-4)
        z = z0
        for hz0, hz1 in cov:
            if hz0 > z + 1e-4:
                emit(a, b, z, min(hz0, z1))
            z = max(z, hz1)
        if z1 > z + 1e-4:
            emit(a, b, z, z1)
    for u0, u1, hz0, hz1, arch in holes:
        if not arch:
            continue
        zs, seg = arch
        r, uc = (u1 - u0) / 2, (u0 + u1) / 2
        arc = [(uc + r * math.cos(PI * i / seg), zs + r * math.sin(PI * i / seg)) for i in range(seg + 1)]
        half = seg // 2
        left = [arc[i] for i in range(seg, half - 1, -1)] + [(u0, hz1)]
        right = [(u1, zs), (u1, hz1)] + [arc[i] for i in range(half, 0, -1)]
        m = split[1] if split and hz1 <= split[0] else mat
        kit.poly([F.p(x, z, 0.0) for x, z in left], m)
        kit.poly([F.p(x, z, 0.0) for x, z in right], m)


def _recess(kit, F, u0, u1, z0, z1, depth, holes, back, ceil=INTERIOR, floor=GLOSSBLK, side=INTERIOR):
    """A shallow lit box behind an opening cut in the wall (shop interiors, lobbies)."""
    holes.append((u0, u1, z0, z1, None))
    _strip(kit, F, u0, u1, z0, z1, -depth, back)
    kit.quad(F.p(u0, z0, 0), F.p(u1, z0, 0), F.p(u1, z0, -depth), F.p(u0, z0, -depth), floor)
    kit.quad(F.p(u0, z1, -depth), F.p(u1, z1, -depth), F.p(u1, z1, 0), F.p(u0, z1, 0), ceil)
    kit.quad(F.p(u0, z0, 0), F.p(u0, z0, -depth), F.p(u0, z1, -depth), F.p(u0, z1, 0), side)
    kit.quad(F.p(u1, z0, -depth), F.p(u1, z0, 0), F.p(u1, z1, 0), F.p(u1, z1, -depth), side)


def _window(kit, F, u, zb, ww, wh, kind, mat, trim, lod, neon=None, holes=None, detail=True):
    off = 0.03
    if lod == 0 and holes is not None:
        # recessed: opening cut in the wall, stone reveals RECESS deep, pane and glazing bars at the back
        D = RECESS
        if kind == "arched":
            pts, zs = _arch_pts(u, zb, ww, wh, 4)
            holes.append((u - ww / 2, u + ww / 2, zb, zs + ww / 2, (zs, 4)))
        else:
            zs = zb + wh
            pts = [(u - ww / 2, zb), (u + ww / 2, zb), (u + ww / 2, zb + wh), (u - ww / 2, zb + wh)]
            holes.append((u - ww / 2, u + ww / 2, zb, zb + wh, None))
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            kit.quad(F.p(*a, 0.0), F.p(*b, 0.0), F.p(*b, -D), F.p(*a, -D), trim)
        kit.poly([F.p(x, z, -D) for x, z in pts], mat)
        mo = -D + 0.03
        if detail:      # glazing bars: 3 lights wide, 4 high (arched: 3 x 2 under a transom)
            for k in (-1, 1):
                _strip(kit, F, u + k * ww / 6 - 0.03, u + k * ww / 6 + 0.03, zb, zs, mo, STEEL)
            for t in ((0.25, 0.5, 0.75) if kind != "arched" else (0.5, 1.0)):
                zz = zb + (zs - zb) * t
                _strip(kit, F, u - ww / 2, u + ww / 2, zz - 0.03, zz + 0.03, mo, STEEL)
            _fbox(kit, F, u, zb - 0.14, ww + 0.4, 0.14, 0.22, trim)
        else:
            _strip(kit, F, u - 0.035, u + 0.035, zb, zs, mo, STEEL)
        if neon:
            if kind == "arched":
                ring = [F.p(u + (ww / 2 + 0.2) * math.cos(PI * i / 6), zs + (ww / 2 + 0.2) * math.sin(PI * i / 6), 0.14)
                        for i in range(7)]
                kit.tube([F.p(u + ww / 2 + 0.2, zb + 0.1, 0.14)] + ring + [F.p(u - ww / 2 - 0.2, zb + 0.1, 0.14)],
                         0.05, neon, sides=3)
            else:
                kit.tube([F.p(u - ww / 2 - 0.2, zb, 0.14), F.p(u - ww / 2 - 0.2, zb + wh + 0.2, 0.14),
                          F.p(u + ww / 2 + 0.2, zb + wh + 0.2, 0.14), F.p(u + ww / 2 + 0.2, zb, 0.14)], 0.05, neon, sides=3)
        return
    if kind == "arched":
        seg = 5 if lod == 0 else 4
        pts, zs = _arch_pts(u, zb, ww, wh, seg)
        kit.poly([F.p(a, b, off) for a, b in pts], mat)
        if lod == 0:
            t = 0.16
            outer, _ = _arch_pts(u, zb - 0.0, ww + 2 * t, wh + t, seg)
            # ring strip: left jamb up, arch, right jamb down (inner = pane edge)
            inn = [(u - ww / 2, zb)] + [pts[2 + seg - i] for i in range(seg + 1)] + [(u + ww / 2, zb)]
            out = [(u - ww / 2 - t, zb)] + [outer[2 + seg - i] for i in range(seg + 1)] + [(u + ww / 2 + t, zb)]
            for i in range(len(inn) - 1):
                kit.quad(F.p(*inn[i], 0.05), F.p(*out[i], 0.05), F.p(*out[i + 1], 0.05), F.p(*inn[i + 1], 0.05), trim)
            _strip(kit, F, u - 0.035, u + 0.035, zb, zs, 0.055, STEEL)
            _strip(kit, F, u - ww / 2, u + ww / 2, zs - 0.04, zs + 0.04, 0.056, STEEL)
            _fbox(kit, F, u, zb - 0.14, ww + 0.4, 0.14, 0.22, trim)
        elif lod == 1:
            _strip(kit, F, u - 0.04, u + 0.04, zb, zs, 0.05, STEEL)
        if neon:
            ring = [F.p(u + (ww / 2 + 0.2) * math.cos(PI * i / 6), zs + (ww / 2 + 0.2) * math.sin(PI * i / 6), 0.14)
                    for i in range(7)]
            kit.tube([F.p(u + ww / 2 + 0.2, zb + 0.1, 0.14)] + ring + [F.p(u - ww / 2 - 0.2, zb + 0.1, 0.14)],
                     0.05, neon, sides=3)
    else:  # grid: tall pane with a cross of glazing bars, frame, sill
        kit.quad(F.p(u - ww / 2, zb, off), F.p(u + ww / 2, zb, off), F.p(u + ww / 2, zb + wh, off),
                 F.p(u - ww / 2, zb + wh, off), mat)
        if lod == 0:
            t = 0.13
            _strip(kit, F, u - ww / 2 - t, u + ww / 2 + t, zb + wh, zb + wh + t, 0.05, trim)
            _strip(kit, F, u - ww / 2 - t, u - ww / 2, zb, zb + wh, 0.05, trim)
            _strip(kit, F, u + ww / 2, u + ww / 2 + t, zb, zb + wh, 0.05, trim)
            _strip(kit, F, u - 0.035, u + 0.035, zb, zb + wh, 0.055, STEEL)
            for k in (0.36, 0.7):
                _strip(kit, F, u - ww / 2, u + ww / 2, zb + wh * k - 0.03, zb + wh * k + 0.03, 0.056, STEEL)
            _fbox(kit, F, u, zb - 0.14, ww + 0.36, 0.14, 0.22, trim)
        elif lod == 1:
            _strip(kit, F, u - 0.04, u + 0.04, zb, zb + wh, 0.05, STEEL)
        if neon:
            kit.tube([F.p(u - ww / 2 - 0.2, zb, 0.14), F.p(u - ww / 2 - 0.2, zb + wh + 0.2, 0.14),
                      F.p(u + ww / 2 + 0.2, zb + wh + 0.2, 0.14), F.p(u + ww / 2 + 0.2, zb, 0.14)], 0.05, neon, sides=3)


class _Pick:
    """Seeded lit/dark pattern and colour, chosen per window."""

    def __init__(self, rnd, lit, mix):
        self.rnd, self.lit, self.mix = rnd, lit, mix
        self.cluster = {}

    def _col(self):
        r, acc = self.rnd.random() * sum(self.mix), 0.0
        for k, wgt in zip("mcw", self.mix):
            acc += wgt
            if r <= acc:
                return k
        return "w"

    def __call__(self, key):
        if self.rnd.random() > self.lit:
            return None
        return self._col()


# ------------------------------------------------------------------ ground floors
def _ground_front(kit, F, o, w, H0, rnd, neonA, neonB, trim, lod, res, holes=None):
    """Shopfront. lod 0 (holes given): openings are cut into the wall with a shallow lit interior behind."""
    deep = lod == 0 and holes is not None
    kind = o["ground"]
    awning = o["awning"] if o["awning"] is not None else kind in ("cafe", "arcade")
    W = w - 1.6
    fz0, fz1 = H0 - 0.95, H0 - 0.2           # fascia band
    if kind != "blank":
        _fbox(kit, F, 0, fz0, W + 0.3, fz1 - fz0, 0.18, GLOSSBLK)
        kit.tube([F.p(-W / 2, fz0 - 0.06, 0.22), F.p(W / 2, fz0 - 0.06, 0.22)], 0.045, neonA, sides=4)
        res["fascia"] = dict(u=0, z=(fz0 + fz1) / 2, off=0.2, w=W - 0.6, h=fz1 - fz0 - 0.12)
    door_u = 0.0
    if kind == "arcade":
        n = max(1, int(W / 3.6))
        bw = W / n
        oh = min(3.6, fz0 - 0.25)
        closed = rnd.randrange(n) if n > 1 else -1
        door_u = -W / 2 + bw * ((closed + 1) % n + 0.5) if n > 1 else 0.0
        for i in range(n + 1):                       # steel posts
            _fbox(kit, F, -W / 2 + bw * i, 0, 0.3, oh + 0.3, 0.2, STEEL)
        _fbox(kit, F, 0, oh, W + 0.3, 0.3, 0.2, STEEL)
        for i in range(n):
            u = -W / 2 + bw * (i + 0.5)
            if i == closed:                          # roll shutter down, ribbed
                _strip(kit, F, u - bw / 2 + 0.15, u + bw / 2 - 0.15, 0, oh, 0.04, SHUTTER)
                for k in range(1, 7 if lod == 0 else 3):
                    zz = oh * k / (7 if lod == 0 else 3)
                    _strip(kit, F, u - bw / 2 + 0.15, u + bw / 2 - 0.15, zz - 0.03, zz + 0.03, 0.05, STEEL)
                continue
            if deep:      # open bay: interior with a glowing ceiling, a row of cabinets facing the street
                Dp = 1.5
                _recess(kit, F, u - bw / 2 + 0.15, u + bw / 2 - 0.15, 0, oh, Dp, holes, INTERIOR, ceil=GLOW)
                _fbox(kit, F, u, oh - 0.55, bw - 0.3, 0.55, 0.28, SHUTTER, off=-0.3)   # rolled-up shutter drum
                nc = max(1, int((bw - 0.6) / 1.0))
                for c in range(nc):
                    cu = u - (nc - 1) * 0.5 + c * 1.0
                    kit.box(F.p(cu, 0, -Dp + 0.45), (0.72, 0.62, 1.85), GLOSSBLK, yaw=F.yaw, open_back=True)
                    kit.quad(F.p(cu - 0.25, 1.15, -Dp + 0.77), F.p(cu + 0.25, 1.15, -Dp + 0.77),
                             F.p(cu + 0.25, 1.6, -Dp + 0.77), F.p(cu - 0.25, 1.6, -Dp + 0.77), (SCR_B, SCR_P)[(c + i) % 2])
                continue
            _strip(kit, F, u - bw / 2 + 0.15, u + bw / 2 - 0.15, 0, oh, 0.02, GLOW)
            _fbox(kit, F, u, oh - 0.55, bw - 0.3, 0.55, 0.28, SHUTTER)   # rolled-up shutter drum
            if lod < 2:                                # cabinet silhouettes against the glow
                nc = max(1, int((bw - 0.6) / 1.0))
                for c in range(nc):
                    cu = u - (nc - 1) * 0.5 + c * 1.0
                    _fbox(kit, F, cu, 0, 0.72, 1.85, 0.1, GLOSSBLK, off=0.03)
                    m = (SCR_B, SCR_P)[(c + i) % 2]
                    _strip(kit, F, cu - 0.25, cu + 0.25, 1.15, 1.6, 0.14, m)
        kit.tube([F.p(-W / 2 - 0.2, 0.2, 0.25), F.p(-W / 2 - 0.2, oh + 0.35, 0.25), F.p(W / 2 + 0.2, oh + 0.35, 0.25),
                  F.p(W / 2 + 0.2, 0.2, 0.25)], 0.05, neonB, sides=4)
        if awning:                                     # flat steel canopy with bulbs
            kit.box(F.p(0, fz0 - 0.3, 0.75), (W + 0.4, 1.5, 0.18), STEEL, yaw=F.yaw)
            if lod == 0:
                kit.bulbs([F.p(-W / 2, fz0 - 0.36, 1.5), F.p(W / 2, fz0 - 0.36, 1.5)], 0.6, r=0.06)
        res["doors"].append(dict(kind="street", u=door_u, z=0.0, w=min(3.0, bw - 0.4), h=oh))
    elif kind == "club":
        dw, dh = 3.0, 3.3
        if deep:       # recessed lobby: glazed doors at the back (the black gloss skin is the wall split)
            _recess(kit, F, -dw / 2, dw / 2, 0, dh, 0.6, holes, DOOR, ceil=INTERIOR, side=STEEL)
            for s in (-1, 1):
                _strip(kit, F, s * dw / 4 - 0.45, s * dw / 4 + 0.45, 1.9, 3.0, -0.58, WIN["w"])
        else:
            _fbox(kit, F, 0, 0, W + 0.3, fz0 - 0.05, 0.08, GLOSSBLK)
            _strip(kit, F, -dw / 2, dw / 2, 0, dh, 0.1, DOOR)
            for s in (-1, 1):
                _strip(kit, F, s * dw / 4 - 0.45, s * dw / 4 + 0.45, 1.9, 3.0, 0.12, WIN["w"])
        for s in (-1, 1):
            _fbox(kit, F, s * (dw / 2 + 0.15), 0, 0.3, dh + 0.3, 0.2, STEEL, off=0.08)
            kit.tube([F.p(s * 0.25, 1.0, 0.16 if not deep else -0.5), F.p(s * 0.25, 2.1, 0.16 if not deep else -0.5)],
                     0.04, neonB, sides=4)
            pu = s * (dw / 2 + 1.6)
            if deep and abs(pu) + 0.8 < W / 2:          # bar windows: counter, bottle shelves, a pendant
                Dp = 1.2
                _recess(kit, F, pu - 0.7, pu + 0.7, 1.0, 3.0, Dp, holes, INTERIOR, floor="wood_dark")
                kit.box(F.p(pu, 1.0, -0.65), (1.4, 0.4, 0.3), GLOSSBLK, yaw=F.yaw, open_back=True)
                for zz, m in ((1.9, SCR_P), (2.4, SCR_B)):
                    _strip(kit, F, pu - 0.6, pu + 0.6, zz, zz + 0.05, -Dp + 0.02, "wood_dark")
                    _strip(kit, F, pu - 0.55, pu + 0.55, zz + 0.05, zz + 0.22, -Dp + 0.03, m)
                kit.bulb(F.p(pu, 2.7, -0.6), 0.09)
                kit.tube([F.p(pu - 0.78, 0.92, 0.16), F.p(pu - 0.78, 3.08, 0.16), F.p(pu + 0.78, 3.08, 0.16),
                          F.p(pu + 0.78, 0.92, 0.16)], 0.035, neonA, sides=3, closed=True)
            elif lod < 2 and not deep:                  # light boxes either side of the door
                pu = s * (dw / 2 + 1.6)
                if abs(pu) + 0.8 < W / 2:
                    _strip(kit, F, pu - 0.7, pu + 0.7, 1.0, 3.0, 0.12, POSTER[(s + 1) // 2])
                    kit.tube([F.p(pu - 0.78, 0.92, 0.16), F.p(pu - 0.78, 3.08, 0.16), F.p(pu + 0.78, 3.08, 0.16),
                              F.p(pu + 0.78, 0.92, 0.16)], 0.035, neonA, sides=3, closed=True)
        _fbox(kit, F, 0, dh, dw + 0.6, 0.3, 0.2, STEEL, off=0.08)
        # arched neon over the door and a canopy with bulbs
        kit.tube([F.p((dw / 2 + 0.45) * math.cos(PI * i / 8), dh + 0.35 + 0.6 * math.sin(PI * i / 8), 0.3)
                  for i in range(9)], 0.06, neonA, sides=4)
        kit.box(F.p(0, dh + 1.05, 1.1), (dw + 1.6, 2.2, 0.2), STEEL, yaw=F.yaw)
        if lod == 0:
            kit.bulbs([F.p(-dw / 2 - 0.8, dh + 1.0, 2.2), F.p(dw / 2 + 0.8, dh + 1.0, 2.2)], 0.45, r=0.06)
            for s in (-1, 1):                          # velvet rope posts
                kit.cyl(F.p(s * 2.3, 0, 1.2), 0.06, 1.0, "chrome", seg=6)
            kit.tube([F.p(-2.3, 0.85, 1.2), F.p(0, 0.6, 1.25), F.p(2.3, 0.85, 1.2)], 0.035, "velvet_red", sides=4)
        res["doors"].append(dict(kind="street", u=0.0, z=0.0, w=dw, h=dh))
    elif kind == "cafe":
        dw = 3.0
        du = W / 2 - dw / 2 - 0.2
        gw0, gw1 = -W / 2 + 0.2, du - dw / 2 - 0.4
        wz0, wz1 = 0.7, fz0 - 0.25
        _fbox(kit, F, (gw0 + gw1) / 2, 0, gw1 - gw0 + 0.3, wz0, 0.15, trim)        # stall riser
        if deep:       # shallow lit shop behind the glazing: counter, shelves with goods, pendant lamps
            Dp = 1.6
            _recess(kit, F, gw0, gw1, wz0, wz1, Dp, holes, INTERIOR, ceil=CAFE, floor="wood_dark")
            gw = gw1 - gw0
            kit.box(F.p((gw0 + gw1) / 2 + gw * 0.12, wz0, -1.0), (gw * 0.6, 0.5, 0.45), "wood_dark", yaw=F.yaw, open_back=True)
            for zz in (wz0 + 1.05, wz0 + 1.6):
                _strip(kit, F, gw0 + 0.2, gw1 - 0.2, zz, zz + 0.05, -Dp + 0.02, "wood_dark")
                _strip(kit, F, gw0 + 0.3, gw1 - 0.3, zz + 0.05, zz + 0.25, -Dp + 0.03, SCR_P if zz > wz0 + 1.2 else INTERIOR)
            for k in (0.3, 0.7):
                kit.bulb(F.p(gw0 + gw * k, wz1 - 0.45, -0.8), 0.1)
                kit.rod(F.p(gw0 + gw * k, wz1 - 0.4, -0.8), F.p(gw0 + gw * k, wz1, -0.8), 0.01, STEEL, sides=3)
        else:
            _strip(kit, F, gw0, gw1, wz0, wz1, 0.03, CAFE)
        nm = max(2, int((gw1 - gw0) / 1.4))
        for i in range(nm + 1):
            _strip(kit, F, gw0 + (gw1 - gw0) * i / nm - 0.05, gw0 + (gw1 - gw0) * i / nm + 0.05, wz0, wz1, 0.06, STEEL)
        _strip(kit, F, gw0, gw1, wz1 - 0.75, wz1 - 0.68, 0.06, STEEL)
        if deep:
            _recess(kit, F, du - dw / 2, du + dw / 2, 0, 3.3, 1.6, holes, CAFE, floor="wood_dark")
        else:
            _strip(kit, F, du - dw / 2, du + dw / 2, 0, 3.3, 0.03, CAFE)
        _strip(kit, F, du - 0.05, du + 0.05, 0, 3.3, 0.06, STEEL)
        _fbox(kit, F, du, 3.3, dw + 0.3, 0.25, 0.18, STEEL)
        if awning:                                      # striped awning with a valance
            ns = max(6, int(W / 0.7)) if lod == 0 else 2
            zt, zb, out = fz0 - 0.1, fz0 - 1.0, 1.9
            for i in range(ns):
                a, b = -W / 2 + W * i / ns, -W / 2 + W * (i + 1) / ns
                m = AWN[i % 2] if lod == 0 else AWN[0]
                kit.quad(F.p(a, zb, out), F.p(b, zb, out), F.p(b, zt, 0.05), F.p(a, zt, 0.05), m)
                kit.quad(F.p(a, zb - 0.3, out), F.p(b, zb - 0.3, out), F.p(b, zb, out), F.p(a, zb, out), m)
        res["doors"].append(dict(kind="street", u=du, z=0.0, w=dw, h=3.3))
    else:  # blank
        _fbox(kit, F, 0, 0, w, 0.6, 0.12, trim)
        du = -W / 2 + 1.7
        _strip(kit, F, du - 1.5, du + 1.5, 0, 3.2, 0.04, SHUTTER)
        for k in range(1, 6):
            _strip(kit, F, du - 1.5, du + 1.5, 3.2 * k / 6 - 0.03, 3.2 * k / 6 + 0.03, 0.05, STEEL)
        _fbox(kit, F, du, 3.2, 3.4, 0.35, 0.3, STEEL)
        np_ = max(1, int((W - 3.6) / 2.6))
        for i in range(np_):
            pu = du + 2.6 + i * 2.6
            _strip(kit, F, pu - 0.9, pu + 0.9, 0.9, 3.3, 0.04, POSTER[i % 2])
            kit.bulb(F.p(pu, 3.7, 0.35), 0.1)
            kit.rod(F.p(pu, 3.7, 0.0), F.p(pu, 3.7, 0.3), 0.03, STEEL)
        res["doors"].append(dict(kind="street", u=du, z=0.0, w=3.0, h=3.2))


# ------------------------------------------------------------------ fire escape
def _fire_escape(kit, F, zs, lod):
    L = min(F.L - 1.6, 5.0)
    u1 = F.L / 2 - 0.9
    u0 = u1 - L
    out = 1.3
    for i, z in enumerate(zs):
        kit.box(F.p((u0 + u1) / 2, z - 0.1, out / 2), (L, out, 0.1), STEEL, yaw=F.yaw, open_bottom=False)
        kit.tube([F.p(u0, z + 1.05, 0.05), F.p(u0, z + 1.05, out), F.p(u1, z + 1.05, out), F.p(u1, z + 1.05, 0.05)],
                 0.035, STEEL, sides=3)
        if lod == 0:
            kit.tube([F.p(u0, z + 0.5, out), F.p(u1, z + 0.5, out)], 0.025, STEEL, sides=3)
            for u in (u0, u1):
                kit.rod(F.p(u, z, out), F.p(u, z + 1.05, out), 0.03, STEEL, sides=3)
            # brackets under the landing
            for u in (u0 + 0.3, u1 - 0.3):
                kit.rod(F.p(u, z - 0.9, 0.0), F.p(u, z - 0.1, out - 0.1), 0.035, STEEL, sides=3)
        if lod == 0:
            kit.bulb(F.p(u1, z + 1.2, out), 0.09)
        if i == 0:   # drop ladder
            for s in (-0.3, 0.3):
                kit.rod(F.p(u0 + 0.6 + s, max(2.4, z - 2.4), out - 0.15), F.p(u0 + 0.6 + s, z, out - 0.15), 0.025, STEEL, sides=3)
            continue
        # flight from the landing below, alternating direction, on the outer half of the landing
        za = zs[i - 1]
        a, b = (u0 + 0.4, u1 - 1.0) if i % 2 else (u1 - 0.4, u0 + 1.0)
        n = 7 if lod == 0 else 1
        prof = []
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            prof += [(a + (b - a) * t0, za + (z - za) * t1), (a + (b - a) * t1, za + (z - za) * t1)]
        prof = [(a, za)] + prof
        lo = [(p[0], p[1] - 0.35) for p in prof]
        for k in range(len(prof) - 1):
            kit.quad(F.p(prof[k][0], prof[k][1], out - 0.05), F.p(prof[k + 1][0], prof[k + 1][1], out - 0.05),
                     F.p(prof[k + 1][0], prof[k + 1][1], out - 0.75), F.p(prof[k][0], prof[k][1], out - 0.75), STEEL)
        kit.rod(F.p(lo[0][0], lo[0][1] + 0.2, out - 0.05), F.p(lo[-1][0], lo[-1][1] + 0.2, out - 0.05), 0.05, STEEL)
        kit.rod(F.p(prof[0][0], prof[0][1] + 1.0, out - 0.05), F.p(prof[-1][0], prof[-1][1] + 1.0, out - 0.05), 0.03, STEEL, sides=3)


# ------------------------------------------------------------------ roof kit
def _tank(kit, x, y, z, lod, neon):
    r, h, legs = 1.25, 2.3, 2.0
    seg = 10 if lod == 0 else 6
    for k in range(4):
        a = PI / 4 + k * PI / 2
        kit.rod((x + r * 0.75 * math.cos(a), y + r * 0.75 * math.sin(a), z),
                (x + r * 0.7 * math.cos(a), y + r * 0.7 * math.sin(a), z + legs), 0.07, STEEL)
    kit.cyl((x, y, z + legs - 0.1), r + 0.15, 0.1, STEEL, seg=seg)
    kit.cyl((x, y, z + legs), r, h, "wood_dark", seg=seg, cap=False)
    kit.cyl((x, y, z + legs + h), r + 0.12, 0.9, "roof_purple", seg=seg, r2=0.05)
    if lod == 0:
        for zz in (0.5, 1.5):
            kit.cyl((x, y, z + legs + zz), r + 0.03, 0.08, STEEL, seg=seg, cap=False)
        kit.cyl((x, y, z + legs + 0.05), r + 0.05, 0.07, neon, seg=seg, cap=False)
    return 1.6, legs + h + 0.9


def _hvac(kit, x, y, z, lod, rot):
    kit.box((x, y, z), (1.8, 1.3, 0.95), STEEL, yaw=rot)
    kit.cyl((x, y, z + 0.95), 0.42, 0.14, "chrome", seg=8 if lod == 0 else 5)
    if lod == 0:
        kit.disc((x, y, z + 1.1), 0.34, DOOR, seg=8, normal="z+")
    return 1.0, 1.1


def _vent(kit, x, y, z, lod):
    kit.cyl((x, y, z), 0.22, 1.1, STEEL, seg=6, cap=False)
    kit.cyl((x, y, z + 1.1), 0.36, 0.28, STEEL, seg=6, r2=0.0)
    return 0.4, 1.4


def _antenna(kit, x, y, z, lod):
    kit.rod((x, y, z), (x, y, z + 6.5), 0.06, STEEL)
    for k, zz in enumerate((3.5, 5.0)):
        kit.rod((x - 0.7 + k * 0.2, y, z + zz), (x + 0.7 - k * 0.2, y, z + zz), 0.03, STEEL, sides=3)
    for a in range(3):
        aa = a * math.tau / 3
        kit.rod((x, y, z + 3.0), (x + 1.4 * math.cos(aa), y + 1.4 * math.sin(aa), z), 0.015, STEEL, sides=3)
    kit.bulb((x, y, z + 6.6), 0.14, "circuit_neon_red")
    return 0.4, 6.7


def _skylight(kit, x, y, z, lod):
    kit.box((x, y, z), (2.2, 3.0, 0.4), STEEL)
    kit.add([(x - 1.0, y - 1.4, z + 0.4), (x + 1.0, y - 1.4, z + 0.4), (x + 1.0, y + 1.4, z + 0.4), (x - 1.0, y + 1.4, z + 0.4),
             (x, y - 1.4, z + 1.0), (x, y + 1.4, z + 1.0)], [[0, 1, 4], [1, 2, 5, 4], [2, 3, 5], [3, 0, 4, 5]], WIN["w"])
    return 1.5, 1.0


def _billboard(kit, x, y, z, bw, lod, neonA, neonB, rnd):
    bh, lift = min(4.0, bw * 0.4), 1.6
    for k in range(3):
        xx = x - bw / 2 + 0.4 + (bw - 0.8) * k / 2
        kit.rod((xx, y, z), (xx, y, z + lift + bh), 0.08, STEEL, caps=True)
        kit.rod((xx, y + 1.8, z), (xx, y, z + lift + bh * 0.6), 0.06, STEEL)
    kit.slab([(x - bw / 2, z + lift), (x + bw / 2, z + lift), (x + bw / 2, z + lift + bh), (x - bw / 2, z + lift + bh)],
             y - 0.25, y - 0.1, asset_neonsign.BACK)
    # panel art: equaliser bars (never a blank emitter)
    nb = int(bw / 0.7) if lod == 0 else 4
    for i in range(nb):
        a, b = x - bw / 2 + 0.3 + (bw - 0.6) * i / nb, x - bw / 2 + 0.3 + (bw - 0.6) * (i + 0.8) / nb
        hgt = (bh - 0.6) * (0.25 + 0.75 * rnd.random())
        m = SCR_P if i % 3 else SCR_B
        kit.quad((a, y - 0.27, z + lift + 0.3), (b, y - 0.27, z + lift + 0.3), (b, y - 0.27, z + lift + 0.3 + hgt),
                 (a, y - 0.27, z + lift + 0.3 + hgt), m)
    kit.tube([(x - bw / 2, y - 0.3, z + lift), (x + bw / 2, y - 0.3, z + lift), (x + bw / 2, y - 0.3, z + lift + bh),
              (x - bw / 2, y - 0.3, z + lift + bh)], 0.07, neonA, sides=4, closed=True)
    if lod == 0:
        kit.bulbs([(x - bw / 2, y - 0.4, z + lift + bh + 0.1), (x + bw / 2, y - 0.4, z + lift + bh + 0.1)], 0.7, r=0.07)
    return dict(pos=(x, y - 0.32, z + lift + bh / 2), w=bw, h=bh)


# ------------------------------------------------------------------ the block
def _resolve(preset, opts):
    o = dict(DEFAULTS)
    if preset:
        if preset not in PRESETS:
            raise ValueError(f"asset_circuitblock: unknown preset {preset!r}; one of {sorted(PRESETS)}")
        o.update(PRESETS[preset])
    o.update(opts)
    o["storeys"] = max(3, min(5, int(o["storeys"])))
    o["width"] = max(7.0, float(o["width"]))
    o["depth"] = max(8.0, float(o["depth"]))
    if not o["bays"]:
        o["bays"] = max(2, min(8, round(o["width"] / 3.2)))
    if o["fe_floors"] is None:
        o["fe_floors"] = o["storeys"] - 1
    return o


def _draw(kit, o, res):
    w, d, n = o["width"], o["depth"], o["storeys"]
    H0, sh, lod = o["ground_h"], o["storey_h"], o["lod"]
    rnd = random.Random(o["seed"])
    wall, trim = WALLS.get(o["wall"], o["wall"]), TRIMS.get(o["trim"], o["trim"])
    neonA, neonB = ak.color(o["neon"][0]), ak.color(o["neon"][1])
    pick = _Pick(rnd, o["lit"], o["window_mix"])
    sb = o["setback"] if o["setback"] and o["setback"] > 0.5 else 0.0
    n_main = n - (1 if sb else 0)
    zs = [0.0] + [H0 + (k - 1) * sh for k in range(1, n + 1)]     # zs[k] = floor of storey k; zs[n] = roof
    Hm = zs[n_main]
    Ht = zs[n]
    ph = o["parapet_h"]
    sockets = {f: list(v) for f, v in (o["sockets"] or {}).items()}
    sock_u = o["socket_u"] or {}
    sign = dict(o["sign"]) if o["sign"] else None
    # where the sign covers the front (skip windows there)
    sign_box = None
    if sign and sign.get("mount", "wall") == "wall":
        sz = sign.get("size", 4.0)
        su, szz = sign.get("at", (0, None))
        if szz is None:
            szz = (zs[1] + Hm) / 2 - sz / 2 - 0.4
        sign["at"] = (su, szz)
        hw = sz * (0.62 if sign.get("shape") in ("heart", "broken_heart", "arrow") else 0.45)
        sign_box = (su - hw, su + hw, szz - 0.3, szz + sz + 0.6)

    # ---- massing: main body + optional set-back top
    bodies = [(w, d, 0.0, Hm, 0)] + ([(w - 2 * sb, d - 2 * sb, Hm, Ht, n_main)] if sb else [])
    deep = lod == 0
    holes = {}
    for bi, (bw_, bd_, z0, z1, k0) in enumerate(bodies):
        if not deep:
            kit.box((0, 0, z0), (bw_, bd_, z1 - z0), wall)
        kit.quad((-bw_ / 2, -bd_ / 2, z1 + 0.02), (bw_ / 2, -bd_ / 2, z1 + 0.02), (bw_ / 2, bd_ / 2, z1 + 0.02),
                 (-bw_ / 2, bd_ / 2, z1 + 0.02), ROOF)
        # string courses
        for k in range(max(1, k0 + 1 if k0 else 1), n + 1):
            zz = zs[k]
            if z0 < zz < z1 - 0.5 and (lod < 2 or k == 1):
                kit.box((0, 0, zz - 0.1), (bw_ + 0.14, bd_ + 0.14, 0.2), trim)
                if o["bead_storeys"] and lod == 0 and o["bulbs"] and k > 1:
                    row_ = [(-bw_ / 2 - 0.1, -bd_ / 2 - 0.12, zz + 0.16), (bw_ / 2 + 0.1, -bd_ / 2 - 0.12, zz + 0.16)]
                    res["_bulb_rows"].append((row_, o["bulbs"], False))
                    if o["bulb_mesh"]:
                        kit.bulbs(row_, o["bulbs"], r=0.07)
        # cornice
        if o["cornice"]:
            kit.box((0, 0, z1 - 0.45), (bw_ + 0.3, bd_ + 0.3, 0.2), trim)
            kit.box((0, 0, z1 - 0.25), (bw_ + 0.6, bd_ + 0.6, 0.3), trim)
            cn = o["cornice_neon"]
            if cn != "none":
                e = 0.36
                ring = [(-bw_ / 2 - e, -bd_ / 2 - e, z1 - 0.1), (bw_ / 2 + e, -bd_ / 2 - e, z1 - 0.1)]
                if cn == "all":
                    kit.tube(ring + [(bw_ / 2 + e, bd_ / 2 + e, z1 - 0.1), (-bw_ / 2 - e, bd_ / 2 + e, z1 - 0.1)],
                             0.06, neonA, sides=4, closed=True)
                else:
                    kit.tube([(-bw_ / 2 - e, -bd_ / 2 + 2.0, z1 - 0.1)] + ring + [(bw_ / 2 + e, -bd_ / 2 + 2.0, z1 - 0.1)],
                             0.06, neonA, sides=4)
        # parapet (+ pediment on the main front)
        t = 0.3
        ped = o["pediment"] if (k0 == 0 and not sb) or (k0 and sb) else 0.0
        for nm in ("front", "back", "left", "right"):
            F = Face(nm, bw_, bd_)
            L = F.L + (t * 2 if nm in ("front", "back") else 0)
            _fbox(kit, F, 0, z1, L, ph, t, wall, off=-t)
            if lod < 2:
                _fbox(kit, F, 0, z1 + ph, L + 0.12, 0.1, t + 0.12, trim, off=-t - 0.06)
            if nm == "front" and ped > 0.1:
                pw = min(F.L * 0.45, 7.0)
                _fbox(kit, F, 0, z1 + ph, pw, ped, t, wall, off=-t)
                _fbox(kit, F, 0, z1 + ph + ped, pw + 0.5, 0.18, t + 0.16, trim, off=-t - 0.08)
                for s in (-1, 1):
                    _fbox(kit, F, s * (pw / 2 + 0.6), z1 + ph, 1.2, ped * 0.45, t, wall, off=-t)
                kit.tube([F.p(-pw / 2, z1 + ph, 0.06), F.p(-pw / 2, z1 + ph + ped, 0.06), F.p(pw / 2, z1 + ph + ped, 0.06),
                          F.p(pw / 2, z1 + ph, 0.06)], 0.05, neonA, sides=4)
        if o["bulbs"] and lod == 0:
            e = 0.02
            ring = [(-bw_ / 2 - e, -bd_ / 2 - e, z1 + ph + 0.16), (bw_ / 2 + e, -bd_ / 2 - e, z1 + ph + 0.16),
                    (bw_ / 2 + e, bd_ / 2 + e, z1 + ph + 0.16), (-bw_ / 2 - e, bd_ / 2 + e, z1 + ph + 0.16)]
            res["_bulb_rows"].append((ring, o["bulbs"], True))
            if o["bulb_mesh"]:
                kit.bulbs(ring, o["bulbs"], r=0.075, closed=True)
        # facades
        bay_w = w / o["bays"]
        for nm in ("front", "right", "back", "left"):
            F = Face(nm, bw_, bd_)
            hl = holes.setdefault((bi, nm), []) if deep else None
            nb = o["bays"] if nm in ("front", "back") else max(2, round(bd_ / bay_w))
            if k0 and nm in ("front", "back"):
                nb = max(2, round(bw_ / bay_w))
            bwid = F.L / nb
            # pilasters on the front (main body)
            if nm == "front" and k0 == 0 and lod < 2:
                for i in range(nb + 1):
                    _fbox(kit, F, -F.L / 2 + bwid * i + (0.2 if i == 0 else -0.2 if i == nb else 0), H0 - 0.2,
                          0.42, Hm - H0 - 0.3, 0.12, trim)
            for k in range(max(1, k0), n_main if k0 == 0 else n):
                zb, zt = zs[k], zs[k + 1]
                if nm == "back" and lod == 2:
                    continue
                for i in range(nb):
                    u = -F.L / 2 + bwid * (i + 0.5)
                    if k in sockets.get(nm, []):
                        su = sock_u.get(nm, 0.0)
                        if abs(u - su) < bwid / 2 + 1.6:
                            continue
                    if nm == "front" and sign_box and sign_box[0] - 0.8 < u < sign_box[1] + 0.8 \
                            and zb + 0.75 < sign_box[3] and zb + 0.75 + (zt - zb) * 0.66 > sign_box[2]:
                        continue
                    if o["turret"] and nm in ("front", o["turret"]) and k0 == 0:
                        tu = F.L / 2 - 1.8 if (nm == "front") == (o["turret"] == "right") else -F.L / 2 + 1.8
                        if nm != "front":
                            tu = -F.L / 2 + 1.8
                        if abs(u - tu) < 2.0:
                            continue
                    c = pick((nm, k))
                    mat = WIN[c] if c else DARKWIN
                    ww = min(1.6, bwid * 0.5)
                    wh = (zt - zb) * 0.66
                    kindw = o["windows"] if nm != "back" else "grid"
                    wl = lod if (nm in ("front", "right", "left") or deep) else max(1, lod)
                    an = o["arch_neon"]
                    neon = None
                    if nm == "front" and lod < 2 and an != "none":
                        tops = (n_main - 1,) if an == "top" else tuple(an)
                        if k in tops and k0 == 0:
                            neon = neonA
                    _window(kit, F, u, zb + 0.75, ww, wh, kindw, mat, trim, wl, neon, holes=hl, detail=nm != "back")
            # ground floor (flanks / back: small high windows)
            if k0 == 0 and nm != "front" and lod < 2:
                for i in range(nb):
                    if rnd.random() < 0.55:
                        u = -F.L / 2 + bwid * (i + 0.5)
                        c = pick((nm, 0))
                        _window(kit, F, u, 2.0, min(1.3, bwid * 0.45), 1.4, "grid", WIN[c] if c else DARKWIN, trim,
                                0 if deep else 2, holes=hl, detail=False)

    # ---- vertical neon strips
    Ff = Face("front", w, d)
    ns = o["neon_strips"]
    if ns == "corners":
        for s in (-1, 1):
            kit.tube([(s * (w / 2 + 0.1), -d / 2 - 0.1, H0 - 0.4), (s * (w / 2 + 0.1), -d / 2 - 0.1, Hm - 0.5)], 0.07, neonB, sides=4)
    elif ns == "pilasters":
        nb = o["bays"]
        for i in range(0, nb + 1, 2):
            u = -w / 2 + w / nb * i + (0.2 if i == 0 else -0.2 if i == nb else 0)
            kit.tube([Ff.p(u, H0, 0.2), Ff.p(u, Hm - 0.6, 0.2)], 0.06, neonB, sides=4)
    elif ns == "centre":
        u = 0.0 if o["bays"] % 2 == 0 else w / o["bays"] / 2
        if sign and sign.get("mount") == "wall":
            u = w / 2 - 0.5
        kit.tube([Ff.p(u, H0, 0.15), Ff.p(u, Hm - 0.6, 0.15)], 0.08, neonB, sides=4)

    # ---- ground floor front
    _ground_front(kit, Ff, o, w, H0, rnd, neonA, neonB, trim, lod, res, holes.get((0, "front")) if deep else None)
    if deep:   # walls with their openings cut out (after the shopfront has added its openings)
        for bi, (bw_, bd_, z0, z1, k0) in enumerate(bodies):
            for nm in ("front", "right", "back", "left"):
                split = (H0 - 1.0, GLOSSBLK) if (bi == 0 and nm == "front" and o["ground"] == "club") else None
                _wall_face(kit, Face(nm, bw_, bd_), z0, z1, holes.get((bi, nm), []), wall, split)

    # ---- turret
    if o["turret"]:
        s = 1 if o["turret"] == "right" else -1
        cx, cy, r = s * (w / 2 - 1.2), -d / 2 + 1.2, 2.0
        seg = 12 if lod == 0 else 8
        kit.cyl((cx, cy, H0 - 0.6), r, Hm + ph + 2.2 - H0 + 0.6, wall, seg=seg, cap=False)
        kit.cyl((cx, cy, H0 - 1.2), r - 0.3, 0.6, wall, seg=seg, r2=r, cap=False)
        kit.cyl((cx, cy, Hm + ph + 2.2), r + 0.25, 0.3, trim, seg=seg)
        kit.cyl((cx, cy, Hm + ph + 2.5), r + 0.1, 3.2, "roof_purple", seg=seg, r2=0.05)
        kit.rod((cx, cy, Hm + ph + 5.6), (cx, cy, Hm + ph + 7.0), 0.05, STEEL)
        kit.bulb((cx, cy, Hm + ph + 7.05), 0.15, neonA)
        kit.cyl((cx, cy, Hm + ph + 2.15), r + 0.05, 0.08, neonA, seg=seg, cap=False)
        for k in range(1, n_main):
            for j in range(3 if lod == 0 else 2):
                a = -PI / 2 + s * (-0.75 + j * 0.75) * 0.9
                p = V((cx + (r + 0.02) * math.cos(a), cy + (r + 0.02) * math.sin(a)))
                tangent = V((-math.sin(a), math.cos(a)))
                z0 = zs[k] + 0.75
                c = pick(("turret", k))
                m = WIN[c] if c else DARKWIN
                q = [p - tangent * 0.45, p + tangent * 0.45]
                kit.quad((q[0].x, q[0].y, z0), (q[1].x, q[1].y, z0), (q[1].x, q[1].y, z0 + 2.0), (q[0].x, q[0].y, z0 + 2.0), m)
        if lod == 0:
            kit.bulbs([(cx + (r + 0.3) * math.cos(a / 12 * math.tau), cy + (r + 0.3) * math.sin(a / 12 * math.tau),
                        Hm + ph + 2.5) for a in range(13)], 0.9, r=0.07)

    # ---- fire escape
    fe = o["fire_escape"]
    if fe and lod < 2:
        F = Face(fe, w, d)
        top = min(n_main - 1, o["fe_floors"])
        _fire_escape(kit, F, [zs[k] for k in range(1, top + 1)], lod)

    # ---- skybridge sockets
    for nm, levels in sockets.items():
        bw_, bd_ = (w, d)
        F = Face(nm, bw_, bd_)
        for k in levels:
            if k < 1 or k >= n_main:
                continue
            su, zb = sock_u.get(nm, 0.0), zs[k]
            _strip(kit, F, su - 1.5, su + 1.5, zb, zb + 3.2, 0.04, DOOR)
            for s in (-1, 1):
                _fbox(kit, F, su + s * 1.68, zb, 0.36, 3.5, 0.3, STEEL)
            _fbox(kit, F, su, zb + 3.2, 3.7, 0.35, 0.3, STEEL)
            _fbox(kit, F, su, zb - 0.25, 3.7, 0.25, 0.6, STEEL)
            kit.tube([F.p(su - 1.85, zb + 3.7, 0.12), F.p(su + 1.85, zb + 3.7, 0.12)], 0.05, neonB, sides=4)
            res["sockets"].append(dict(face=nm, level=k, u=su, z=zb, yaw=F.yaw, F=F, w=3.0, h=3.2))

    # ---- roof: deck + hut + clutter
    rz = Ht
    rw, rd = (w - 2 * sb, d - 2 * sb)
    ix0, ix1, iy0, iy1 = -rw / 2 + 0.45, rw / 2 - 0.45, -rd / 2 + 0.45, rd / 2 - 0.45
    taken = []
    if o["turret"]:
        s = 1 if o["turret"] == "right" else -1
        taken.append((s * (w / 2 - 1.2) - 2.3, s * (w / 2 - 1.2) + 2.3, -d / 2 + 1.2 - 2.3, -d / 2 + 1.2 + 2.3))
    if sign and sign.get("mount") == "roof":
        sz = sign.get("size", 3.0)
        su = sign.get("at", (0, None))[0]
        taken.append((su - sz * 0.7, su + sz * 0.7, iy0, iy0 + sz * 0.6 + 1.5))
    if o["roof_deck"]:
        hw, hd, hh = 4.4, 3.6, 3.9
        hx = ix1 - hw / 2 - 0.2
        hy = iy1 - hd / 2
        kit.box((hx, hy, rz), (hw, hd, hh), wall)
        kit.box((hx, hy, rz + hh), (hw + 0.3, hd + 0.3, 0.25), trim)
        Fh = Face("front", hw, hd, hx, hy)
        _strip(kit, Fh, -1.5, 1.5, rz, rz + 3.2, 0.04, DOOR)
        for s in (-1, 1):
            _fbox(kit, Fh, s * 1.62, rz, 0.24, 3.4, 0.15, STEEL)
        _fbox(kit, Fh, 0, rz + 3.2, 3.5, 0.2, 0.15, STEEL)
        kit.tube([Fh.p(-1.6, rz + 3.55, 0.2), Fh.p(1.6, rz + 3.55, 0.2)], 0.05, neonA, sides=4)
        kit.bulb(Fh.p(0, rz + 3.75, 0.3), 0.12)
        res["doors"].append(dict(kind="roof", F=Fh, u=0.0, z=rz, w=3.0, h=3.2))
        taken.append((hx - hw / 2 - 0.3, hx + hw / 2 + 0.3, hy - hd / 2 - 2.0, hy + hd / 2 + 0.3))
        hut = (hx - hw / 2, hx + hw / 2, hy - hd / 2, hy + hd / 2)
        # guard rail on the parapet
        hr = rz + 1.2
        ring = [(ix0 - 0.3, iy0 - 0.3, hr), (ix1 + 0.3, iy0 - 0.3, hr), (ix1 + 0.3, iy1 + 0.3, hr), (ix0 - 0.3, iy1 + 0.3, hr)]
        kit.tube(ring, 0.04, STEEL, sides=4, closed=True)
        if lod == 0:
            for a, b in zip(ring, ring[1:] + ring[:1]):
                L = math.dist(a[:2], b[:2])
                m = max(1, int(L / 2.4))
                for i in range(m):
                    p = V(a).lerp(V(b), i / m)
                    kit.rod((p.x, p.y, rz + ph), (p.x, p.y, hr), 0.025, STEEL, sides=3)
            # a few planters and a lantern string across the deck
            kit.tube([(ix0, iy0, rz + 2.6), ((ix0 + hx) / 2, (iy0 + hy) / 2, rz + 2.2), (hx - 2.2, hy - hd / 2, rz + 2.8)],
                     0.012, STEEL, sides=3)
            kit.bulbs([(ix0, iy0, rz + 2.55), ((ix0 + hx) / 2, (iy0 + hy) / 2, rz + 2.15), (hx - 2.2, hy - hd / 2, rz + 2.75)],
                      0.9, r=0.08)
        res["deck"] = dict(outline=[(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)], z=rz)
    kitlist = o["roof_kit"]
    if kitlist == "auto":
        pool = ["hvac", "hvac", "vent", "vent", "tank", "antenna", "skylight", "billboard", "hvac", "vent"]
        rnd2 = random.Random(o["seed"] * 7 + 3)
        kitlist = ["hvac"] + rnd2.sample(pool, 2 + int(w * d / 50))
    kitlist = list(kitlist)
    if lod == 0 and "hatch" not in kitlist:
        kitlist.append("hatch")
    if lod == 1:
        kitlist = kitlist[:3]
    elif lod == 2:
        kitlist = [k for k in kitlist if k in ("tank", "billboard")][:1]
    obstacles = [hut] if o["roof_deck"] else []
    for item in kitlist:
        if item == "billboard":
            bwid = min(rw - 1.5, 9.0)
            y = iy1 - 1.0
            if any(a < bwid / 2 and b > -bwid / 2 and c < y + 1.0 and e > y - 2.0 for a, b, c, e in taken):
                continue
            bb = _billboard(kit, 0.0, y, rz, bwid, lod, neonA, neonB, rnd)
            taken.append((-bwid / 2, bwid / 2, y - 0.5, y + 2.0))
            obstacles.append((-bwid / 2, bwid / 2, y - 0.5, y + 2.0))
            res["billboard"] = bb
            continue
        rad = {"tank": 1.7, "hvac": 1.2, "vent": 0.5, "antenna": 0.6, "skylight": 1.7, "hatch": 0.8}[item]
        for _try in range(30):
            x = rnd.uniform(ix0 + rad, ix1 - rad) if ix1 - ix0 > 2 * rad else 0.0
            y = rnd.uniform(iy0 + rad, iy1 - rad) if iy1 - iy0 > 2 * rad else 0.0
            if o["roof_deck"] and y < (iy0 + iy1) / 2 and item != "vent":
                continue
            if all(x + rad < a or x - rad > b or y + rad < c or y - rad > e for a, b, c, e in taken):
                break
        else:
            continue
        if item == "tank":
            _tank(kit, x, y, rz, lod, neonB)
        elif item == "hvac":
            _hvac(kit, x, y, rz, lod, rnd.choice((0.0, PI / 2)))
        elif item == "vent":
            _vent(kit, x, y, rz, lod)
        elif item == "antenna":
            _antenna(kit, x, y, rz, lod)
        elif item == "skylight":
            _skylight(kit, x, y, rz, lod)
        elif item == "hatch":
            kit.box((x, y, rz), (1.2, 1.2, 0.6), trim)
            kit.bulb((x, y - 0.7, rz + 0.75), 0.08)
        taken.append((x - rad, x + rad, y - rad, y + rad))
        obstacles.append((x - rad, x + rad, y - rad, y + rad))
    res["_obstacles"] = obstacles
    res["_rz"] = rz
    res["_top"] = max(Ht + ph + (o["pediment"] or 0), (Hm + ph + 7.0) if o["turret"] else 0)

    # ---- sign
    if sign:
        mount = sign.get("mount", "wall")
        su, szz = sign.get("at", (0, None))
        before = kit.tris()
        sopt = {k: v for k, v in sign.items() if k != "at"}
        sopt.setdefault("lod", lod)
        if mount == "wall":
            kit.push(Ff.p(su, szz, 0.0), yaw=0.0)
        elif mount == "blade":
            zz = szz if szz is not None else zs[1] + 0.5
            kit.push(Ff.p(su, zz, 0.0), yaw=0.0)
            sopt.setdefault("backing", "panel")
        else:  # roof: stands on the main roof behind the front parapet
            kit.push((su, iy0 + 0.6, rz), yaw=0.0)
        info = asset_neonsign.draw(kit, **sopt)
        lp = kit.at(info["face"])
        kit.pop()
        res["sign_tris"] = kit.tris() - before
        res["_signs"].append(dict(shape=sign.get("shape"), face=tuple(lp), color=asset_neonsign.HEX.get(info["mat"], "#ff2e9e"),
                                  size=info["size"]))


def build(x, y, z, yaw=0.0, scale=1.0, group=None, preset=None, **opts):
    """Place one block. See the module docstring for options, ranges and the returned dict."""
    o = _resolve(preset, opts)
    kit = ak.Kit()
    res = dict(doors=[], sockets=[], deck=None, fascia=None, billboard=None, _signs=[], sign_tris=0, _bulb_rows=[])
    _draw(kit, o, res)
    tris, W = kit.flush(x, y, z, yaw, scale, group)
    w, d = o["width"], o["depth"]

    def wp(p):
        return ak.to_world(W, p)

    def anchor(F, u, zz, off=0.0):
        return wp(F.p(u, zz, off))

    out = {
        "preset": preset,
        "footprint": (round(w * scale, 2), round(d * scale, 2)),
        "corners": [wp((sx * w / 2, sy * d / 2, 0))[:2] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
        "height": round(res["_top"] * scale, 2),
        "roof_z": round(z + res["_rz"] * scale, 3),
        "yaw": yaw,
        "collider": dict(cx=x, cy=y, sx=round(w * scale, 2), sy=round(d * scale, 2), yaw=yaw, z0=z - 1.0,
                         z1=round(z + res["_rz"] * scale + 1.2, 2)),
        "doors": [], "sockets": [], "deck": None, "fascia": None, "billboard": None, "signs": [], "lights": [],
        "tris": tris - res["sign_tris"], "sign_tris": res["sign_tris"],
        "bulb_rows": [dict(points=[wp(p) for p in pts], spacing=round(sp * scale, 2), closed=cl)
                      for pts, sp, cl in res["_bulb_rows"]],
    }
    Ff = Face("front", w, d)
    for dr in res["doors"]:
        F = dr.get("F", Ff)
        out["doors"].append(dict(kind=dr["kind"], pos=anchor(F, dr["u"], dr["z"]), yaw=ak.yaw_world(F.yaw, yaw),
                                 w=round(dr["w"] * scale, 2), h=round(dr["h"] * scale, 2)))
    for s in res["sockets"]:
        out["sockets"].append(dict(face=s["face"], level=s["level"], pos=anchor(s["F"], s["u"], s["z"]),
                                   yaw=ak.yaw_world(s["yaw"], yaw), w=3.0 * scale, h=3.2 * scale))
    if res["fascia"]:
        f = res["fascia"]
        out["fascia"] = dict(pos=anchor(Ff, f["u"], f["z"], f["off"]), yaw=yaw, w=round(f["w"] * scale, 2),
                             h=round(f["h"] * scale, 2))
    if res["deck"]:
        out["deck"] = dict(outline=[wp((px, py, 0))[:2] for px, py in res["deck"]["outline"]],
                           z=round(z + res["deck"]["z"] * scale, 3),
                           obstacles=[[wp((a, c, 0))[:2], wp((b, c, 0))[:2], wp((b, e, 0))[:2], wp((a, e, 0))[:2]]
                                      for a, b, c, e in res["_obstacles"]])
    if res["billboard"]:
        bb = res["billboard"]
        out["billboard"] = dict(pos=wp(bb["pos"]), yaw=yaw, w=bb["w"] * scale, h=bb["h"] * scale)
    for s in res["_signs"]:
        out["signs"].append(dict(shape=s["shape"], face=wp(s["face"]), color=s["color"]))
        out["lights"].append(dict(pos=wp((s["face"][0], s["face"][1] - 1.5, s["face"][2])), color=s["color"],
                                  radius=round(max(6.0, s["size"] * 1.8) * scale, 1)))
    glow = {"arcade": "#d23cff", "club": "#ff2e9e", "cafe": "#ffb060"}.get(o["ground"])
    if glow:
        out["lights"].append(dict(pos=anchor(Ff, 0, 2.2, 1.5), color=glow, radius=round(7.0 * scale, 1)))
    return out


# ------------------------------------------------------------------ row
def row(points, seed=1, side="left", presets=None, z=0.0, width=(8.0, 16.0), depth=None, storeys=None,
        gap=0.3, alley=0.18, alley_w=3.0, setback=0.0, lod=0, group=None, **common):
    """Lay varied blocks along a street polyline [(x, y), ...] (the frontage line), fronts facing the street.

    side     'left' | 'right': which side of the direction of travel the blocks stand on.
    presets  names to draw from (default all six), each block jittered: width in `width`, storeys +-1 within
             3..5 (or from `storeys`=(lo, hi)), seed, lit pattern; `depth`=(lo, hi) overrides preset depth.
    z        number, or callable(x, y) -> z (e.g. nk.ground) sampled at each block's front centre.
    gap      metres between neighbours (0.3 avoids coplanar party walls); with probability `alley` an
             `alley_w` alley is left instead, and the block beside it gets a fire escape on that flank.
    setback  distance of the fronts behind the line. Inside corners are trimmed so blocks never overlap.
    common   extra build() options applied to every block (lod, bulbs, lit, ...).
    Returns the list of build() results (each with 'preset' set).
    """
    rnd = random.Random(seed)
    names = list(presets or PRESETS.keys())
    P = [V((p[0], p[1])) for p in points]
    sgn = 1 if side == "left" else -1
    out = []
    dmax = max(PRESETS[nm].get("depth", 10) for nm in names) if not depth else depth[1]
    for si, (a, b) in enumerate(zip(P, P[1:])):
        t = (b - a)
        L = t.length
        if L < 4:
            continue
        t.normalize()
        nrm = V((-t.y, t.x)) * sgn          # from the line towards the blocks
        trim0 = trim1 = 0.0
        if si > 0:
            tp = (P[si] - P[si - 1]).normalized()
            if (tp.x * t.y - tp.y * t.x) * sgn > 1e-3:
                trim0 = dmax + setback + 0.5
        if si < len(P) - 2:
            tn = (P[si + 2] - P[si + 1]).normalized()
            if (t.x * tn.y - t.y * tn.x) * sgn > 1e-3:
                trim1 = dmax + setback + 0.5
        s = trim0
        prev_alley = False
        while True:
            nm = rnd.choice([q for q in names if q != (out[-1]["preset"] if out else None)] or names)
            pr = dict(PRESETS[nm])
            wv = rnd.uniform(*width)
            remain = L - trim1 - s
            if remain < 7.0:
                break
            if wv > remain:
                wv = remain
            dv = rnd.uniform(*depth) if depth else pr.get("depth", 10)
            st = pr.get("storeys", 4)
            if storeys:
                st = rnd.randint(*storeys)
            else:
                st = max(3, min(5, st + rnd.choice((-1, 0, 0, 1))))
            opts = dict(pr)
            if rnd.random() < 0.4:
                opts.pop("sign", None)
            if opts.get("sign") and opts["sign"].get("mount") == "blade":
                sg = dict(opts["sign"])
                sg["at"] = (wv / 2 - 0.8, sg["at"][1])
                opts["sign"] = sg
            opts.update(width=wv, depth=dv, storeys=st, seed=rnd.randrange(1 << 30), lod=lod,
                        bays=max(2, round(wv / rnd.uniform(2.8, 3.6))))
            opts.pop("sockets", None)
            if opts.get("setback") and st < 4:
                opts["setback"] = 0
            is_alley = rnd.random() < alley
            opts["fire_escape"] = None
            if prev_alley:
                opts["fire_escape"] = "left" if sgn > 0 else "right"
            if is_alley:
                opts["fire_escape"] = "right" if sgn > 0 else "left"
            opts.update(common)
            c = a + t * (s + wv / 2) + nrm * (setback + dv / 2)
            yaw = math.atan2(-nrm.x, nrm.y)    # front faces -nrm (towards the street)
            fz = z(c.x - nrm.x * dv / 2, c.y - nrm.y * dv / 2) if callable(z) else z
            r = build(c.x, c.y, fz, yaw, group=group, **opts)
            r["preset"] = nm
            out.append(r)
            s += wv + (alley_w if is_alley else gap)
            prev_alley = is_alley
    return out


# ------------------------------------------------------------------ preview
def _ref(out, name, box):
    import subprocess
    p = os.path.join(out, f"ref_{name}.png")
    src = os.path.join(nk.ROOT, "docs", "maps", "codex", "circuit.png")
    try:
        subprocess.run(["magick", src, "-crop", box, "+repage", p], check=True)
    except Exception:
        return None
    return p


def _lamps(r, n=None):
    """Warm street-lamp stand-ins in front of a block (the land lights its streets)."""
    w = r["footprint"][0]
    return [((sx * w * 0.35, -9.0, 4.5), (1.0, 0.72, 0.4), 900) for sx in (-1, 1)] + \
           [((0.0, -14.0, 3.0), (1.0, 0.3, 0.7), 600)]


def _preview(out, which="all"):
    import bpy  # noqa: F401
    os.makedirs(out, exist_ok=True)
    report = []
    if which in ("all", "presets"):
        tiles = []
        for i, nm in enumerate(PRESETS):
            nk.reset()
            r = build(0, 0, 0, 0.0, preset=nm)
            rb = build(0, 0, 0, 0.0, preset=nm, bulb_mesh=True)["tris"]
            report.append(f"{nm}: {r['tris']} tris ({rb} with bulb_mesh) (+{r['sign_tris']} sign), h {r['height']} m, doors "
                          f"{len(r['doors'])}, sockets {len(r['sockets'])}, deck {'yes' if r['deck'] else 'no'}")
            for lod in (1, 2):
                nk.reset()
                rr = build(0, 0, 0, 0.0, preset=nm, lod=lod)
                report.append(f"   lod{lod}: {rr['tris']} tris")
            nk.reset()
            build(0, 0, 0, 0.0, preset=nm, bulb_mesh=True)
            ak.dusk_scene(res=(720, 720), lamps=_lamps(r))
            hgt = r["height"]
            p = ak.shot(os.path.join(out, f"block_{nm}_3q.png"), (-17, -26, hgt * 0.55 + 4), (0, 0, hgt * 0.45),
                        lens=30)
            tiles.append((p, nm))
            if which == "all" or nm == "heart_hall":
                ak.shot(os.path.join(out, f"block_{nm}_front.png"), (0, -30, 7), (0, 0, hgt * 0.45), lens=30)
                ak.ortho_top(os.path.join(out, f"block_{nm}_top.png"), (0, 0), max(r["footprint"]) + 8)
        refs = [(p, n) for p, n in ((_ref(out, "heart", "160x170+200+760"), "sheet: heart block"),
                                    (_ref(out, "bolt", "210x300+410+780"), "sheet: bolt block"),
                                    (_ref(out, "guitar", "340x240+80+1150"), "sheet: guitar pair")) if p]
        ak.montage(tiles + refs, os.path.join(out, "sheet_circuitblock_presets.png"), 3, tile="480x480")
    if which in ("all", "row"):
        # a 9 m canyon street running north with a kink, blocks on both sides facing it
        nk.reset()
        west = [(-4.5, -60), (-4.5, 0), (-10.5, 40)]
        east = [(-1.5, 40), (4.5, 0), (4.5, -60)]
        rs = row(west, seed=4, side="left") + row(east, seed=9, side="left")
        ntri = sum(r["tris"] + r["sign_tris"] for r in rs)
        report.append(f"row: {len(rs)} blocks, {ntri} tris: " + ", ".join(r["preset"] for r in rs))
        lamps = [((sx * 3.5, yy, 4.5), (1.0, 0.7, 0.4), 700) for sx in (-1, 1) for yy in range(-55, 40, 12)]
        ak.dusk_scene(res=(1280, 720), lamps=lamps)
        ak.shot(os.path.join(out, "row_street.png"), (0.5, -62, 2.2), (0, -20, 7), lens=24)
        ak.shot(os.path.join(out, "row_aerial.png"), (22, -88, 52), (0, -12, 4), lens=30, res=(720, 1080))
        refs = [p for p in (_ref(out, "boulevard", "260x560+250+560"),) if p]
        ak.montage([(os.path.join(out, "row_aerial.png"), "row aerial (sheet-like view)"),
                    (os.path.join(out, "row_street.png"), "row at eye level")]
                   + [(p, "sheet: boulevard") for p in refs],
                   os.path.join(out, "sheet_circuitblock_row.png"), 3, tile="640x640")
    with open(os.path.join(out, "circuitblock_report.txt"), "w") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    d = ak.preview_dir(sys.argv)
    if d:
        _preview(d, ak.arg(sys.argv, "--only", "all"))
