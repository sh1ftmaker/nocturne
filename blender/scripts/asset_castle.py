"""asset_castle: the floodlit fairytale castle on its crag at the summit of NOCTURNE (parametric).

Everything is a function of named parameters; every dimension inside is derived from them, and counts
(bays, windows, merlons, steps, facets) are ADDED as sizes grow, not stretched. Same seed, same model.
Local frame: origin at the base centre, the FRONT faces local -Y; yaw follows nk: yaw 0 = the front faces
SOUTH (-Y, toward the park entrance). No colliders, marks or walk surfaces: the land script decides those.

Public functions
----------------
build(x, y, z, yaw=0, scale=1, group=None, **opts)        the castle: a steep pyramid of slender towers in
    rising ranks round a dominant keep, on two terraces with stairs. (x, y, z) = centre of the main podium at its
    foot (z = summit level). Returns {footprint (incl. terraces), height, tris, front (origin to the lower stair
    foot), gate, stair_foot, windows, pennants, banners, spires, floodlights[{pos, aim}] (6 base anchors)}.
    width        42   width of the castle body, m (24..90); the lower terrace adds 3 m a side; ranks, bays,
                      lancets, merlons and steps are added as it grows
    height       45   tip of the keep's needle above the base, m (25..70)
    depth        None podium depth, m (default 0.42 * width)
    towers       12   slender rank towers, symmetric pairs, two per rank (0..24, even); each 14.5:1 or slimmer
    tower_heights None per pair, keep outward, as fractions of `height` (<= 1.5) or metres
    spire_frac   0.33 share of each tower's height taken by its spire (0.15..0.6)
    spire_pitch  None cone height / eave radius; None derives it from spire_frac (1.2 squat .. 5 needle)
    window_rows  None storeys of twin lancets on the palace (default from height, ~1 per 4.6 m)
    banners      6    long crimson banners on the front (0..8: gate pair, palace pair, curtain pair, inner pair)
    pennants     9    flying pennants on the tallest spires (0..25)
    roof_style   "mixed" "mixed" (cones, gold cupolas in the middle rank) | "cone" | "dome"
    bridges      True gallery bridges from the innermost towers to the keep
    palette      "ivory" a PALETTES key ("ivory", "rose", "moon", "gothic") or a dict of role -> material
    seed         7    jitter of tower heights
    lod          0    0 full (9k tris at the defaults), 1 far view (same silhouette, ~1.7k)
    shade        "auto" grey contact shade in the vertex colours: "auto" = in the sky group only (nkbake skips that
                      group; everywhere else the land's bake does it) | True | False. See "Contact shade" below.

build_crag(x, y, z, yaw=0, scale=1, group=None, **opts)   the mountain spur the castle grows out of. (x, y, z) =
    centre of the crag's footprint at the REFERENCE level (the Court's rampart, +24): the summit is at
    z + height, the last plunge basins sit on an apron at z, the rock goes `below` metres under z. Returns
    {footprint, top, plateau, lips[{fall, leap, pos, width, drop, yaw, basin, basin_r, strands[{pos, width}],
    style, tint}] (one per leap: a fall in three leaps gives three lip/drop pairs, each basin the next ledge's
    pool; width = the whole fall, strands = the channels it leaves the lip through), falls[{top, drop, yaw,
    leaps, id, seed, style, tint, spread, amount, mist}] (one per STRAND, first lip to last pool: each is a ready
    `nk.waterfall(f.pop("top"), f.pop("drop"), **f)`, or call mark_falls()), mist[(x, y, z)] (the foot of each
    fall), searchlights[(x, y, z)] (4, on flat pads), apron_front, back, materials{mid, top, base, moss, wet},
    tris}.
    width 90 (40..140), height 28 (8..45), depth 28 (16..60), falls 6 (0..10; pairs, odd adds a centre one),
    leaps (2, 3) (min, max leaps per fall), fall_width (2.0, 3.5) (the sheet's falls: narrow, white),
    strands (2, 3) (min, max strands a fall splits into, 1..4: each leaves the lip through its own carved
    channel, a rock tooth between; the first lip is a notch cut down from the rim, wet rock inside, no box),
    roughness 1.0 (0 smooth .. 2.5 shattered),
    seed 3, plateau None (summit width, default 0.62 * width), shoulder 0.72 (side shoulders' height as a
    fraction of height; they fall away outward), below 26, facet 1.8 (column width, m), taper 0.05 (flare per
    m of drop, unbedded rock only), crown None (castle footprint (half width, y0, y1): flat there, ringed by
    rock clumps),
    strata 2.9 (mean bed thickness, m, 1.5..6: the faces are modelled as beds, risers with pale shelves and dark
    undercuts between them, dipping, faulted and pinching out, and the material names carry the same bed size
    for the runtime's strata; 0 / None = the old smooth flaring mass),
    water None (no fall or pool meshes: the water runtime draws them from WATERFALL marks) | "preview"
    (stand-in pools for stills; falls="preview" is an alias),
    rock_palette "summit" = "court" (the sheet's moonlit grey-violet, #8a8496) | another asset_rock palette name
    | a dict of its colour keys; rock_color None | "#rrggbb" (replaces the face colour; shelves, undercuts and
    wet rock follow it). Names are rock_<land>__c<colour>_s<beds>: role-less, colour in the name.
    pines 40 (asset_garden crag pines at their lod 1, ~70 tris, on summit rim, shoulders, foothills),
    pine_seed 5, shoulder_towers "default" (two gold-domed towers) | [(x, y) crag-local] | None,
    lip_lamps 12 (bulbs on the first lips' cheeks), skirt 24 (m of foot round sides and back, 0 = none),
    skirt_drop 9, scree True (the foot is a talus bank in lobes with rock ribs, gullies, spurs and boulders,
    dropping out of sight; False = the old smooth skirt), shade "auto" (as build), palette, lod.
    Also returns shoulder_towers, lip_lamps, pines (world points).

mark_falls(crag, pools=True, **over)   the ONE function here that writes marks: a WATERFALL per strand (style
    `lilac`, the water doc's white moonlit water, tint #eef6ff, spread 0.5, amount 0.7, leaps at the ledges,
    mist 1.5) and a WATER sheet per plunge pool. Takes build_crag's or build_summit's result.

Contact shade: nkbake leaves the sky group unbaked and the web draws sky meshes with their GLB materials
    (core/world.js lifts SKY__ nodes out of the roots modules/surfaces.js upgrades), where COLOR_0 is a TINT:
    the (1, 0.5, 0.5) nkmat.consolidate() writes as "no bake" is what made the crag and castle salmon. So this
    module shades its own sky geometry: grey occlusion (v, v, v) per vertex (hemisphere rays, like nkbake), dark
    toward the crag's foot. Grey is a correct tint today and valid bake data (R = occlusion) once the library
    is applied to sky meshes.

build_summit(x, y, z, yaw=0, scale=1, group=None, crag=None, castle=None, lod=0)   both: the castle growing out of
    the summit, its lower stair foot 1 m behind the front edge. Returns {crag, castle, castle_pos}.

tower(x, y, z, r, h, yaw=0, scale=1, group=None, **opts)  ONE parametric tower anyone can call (gates, walls):
    r (0.6..8) radius / half-width, h (2..60) wall height to the eaves, shape "round"|"square", roof
    "cone"|"dome"|"flat" (crenellated, with corner turrets), pitch 3.0, rows None (window storeys), pennant
    None|angle (radians, local), finial True, palette, lod, shade "auto". Returns {top, eave, tris}.
wall_run(points, z, h, x=0, y=0, yaw=0, scale=1, group=None, **opts)   a crenellated wall along a polyline
    (points in the placement's local frame): thick 1.2, bay 3.4 (twin gold-framed lancets per bay and row), window_rows
    1, crenel True, cornice True, lamps 3.0 (bulb spacing under the cornice, 0 = none), side 1 (windows and
    lamps on the right of travel; -1 left), palette, lod. Returns {windows, tris}. (piers: buttresses with gold
    pinnacles at the bay lines, internal option used by the palace.)

Preview: blender -b --factory-startup -P blender/scripts/asset_castle.py -- --preview <dir>
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import assetkit as ak  # noqa: E402

PI, TAU = math.pi, math.tau

# ------------------------------------------------------------------ materials and palettes
# floodlit ivory (a faint warm self-glow so the walls read lit from every land), a gold that stays gold under a
# black sky (low metal, warm glow), navy slate cones, pale crag rock that catches the floodlights
WINDOW = nk.mat_def("castle_window_gold", "#ffd28a", 0.4, 0.0, "#ffb45a", 2.6)
IVORY = nk.mat_def("castle_ivory", "#f1e5cf", 0.55, 0.0, "#ffd9a6", 0.16)
GOLD = nk.mat_def("castle_gold", "#f4c55a", 0.3, 0.45, "#d08c1e", 0.55)
ROOF = nk.mat_def("castle_roof", "#2e3478", 0.42, 0.2, "#1c1f5a", 0.15)
DOOR = nk.mat_def("castle_doorglow", "#ffd48a", 0.4, 0.0, "#ffb54a", 2.2)
ROCK = nk.mat_def("castle_rock", "#9b93a3", 0.92, 0.0)
ROCK_DARK = nk.mat_def("castle_rock_dark", "#5d5566", 0.95, 0.0)
ROSE = nk.mat_def("castle_rose", "#f1c9d2", 0.55, 0.0, "#ffb0c8", 0.14)
NAVY = nk.mat_def("castle_navy", "#3a3f8c", 0.4, 0.2, "#2a2f7a", 0.2)

PALETTES = {
    "ivory": dict(wall=IVORY, trim=GOLD, roof=ROOF, window=WINDOW, banner="velvet_red", pennant="candy_red",
                  door=DOOR, rock=ROCK, rock_dark=ROCK_DARK, water="water", lamp="bulb", stair="marble"),
    "rose": dict(wall=ROSE, trim=GOLD, roof="roof_purple", window=WINDOW, banner="velvet_purple",
                 pennant="neon_pink", door=DOOR, rock=ROCK, rock_dark=ROCK_DARK, water="water", lamp="bulb",
                 stair="marble"),
    "moon": dict(wall="marble", trim="chrome", roof=NAVY, window="window_violet", banner="cloth_teal",
                 pennant="neon_cyan", door="window_violet", rock=ROCK, rock_dark=ROCK_DARK, water="water",
                 lamp="neon_cyan", stair="marble"),
    "gothic": dict(wall="stone_gothic", trim=GOLD, roof="roof_purple", window="window_violet", banner="velvet_red",
                   pennant="candy_red", door=DOOR, rock=ROCK_DARK, rock_dark="black", water="water",
                   lamp="neon_violet", stair="stone_castle"),
}


def _pal(p):
    if isinstance(p, dict):
        out = dict(PALETTES["ivory"])
        out.update(p)
        return out
    return PALETTES[p]


# ------------------------------------------------------------------ local primitives (Kit, local frame)
def _lathe(k, mat, cx, cy, z0, prof, seg, phase=0.0, cap_top=False):
    """Revolve [(r, dz)] bottom to top; r == 0 is an apex. Faces point outward."""
    rings = []
    for r, dz in prof:
        if r <= 1e-5:
            rings.append([(cx, cy, z0 + dz)])
        else:
            rings.append([(cx + r * math.cos(phase + i / seg * TAU), cy + r * math.sin(phase + i / seg * TAU), z0 + dz)
                          for i in range(seg)])
    verts, faces, base = [], [], []
    for ring in rings:
        base.append(len(verts))
        verts += ring
    for j in range(len(rings) - 1):
        a, b = base[j], base[j + 1]
        la, lb = len(rings[j]), len(rings[j + 1])
        if la == 1 and lb == 1:
            continue
        for i in range(seg):
            i2 = (i + 1) % seg
            if lb == 1:
                faces.append([a + i, a + i2, b])
            elif la == 1:
                faces.append([a, b + i2, b + i])
            else:
                faces.append([a + i, a + i2, b + i2, b + i])
    if cap_top and len(rings[-1]) > 1:
        faces.append([base[-1] + i for i in range(seg)])
    k.add(verts, faces, mat)


def _obox(k, mat, a, b, z0, z1, t, off=0.0, ext=0.0, top=True):
    """Box along the 2D segment a->b, thickness t, centred `off` to the right of the line, `ext` longer each end."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    ux, uy = dx / L, dy / L
    nx, ny = uy, -ux                       # right normal
    c0 = (a[0] - ux * ext + nx * off, a[1] - uy * ext + ny * off)
    c1 = (b[0] + ux * ext + nx * off, b[1] + uy * ext + ny * off)
    h = t / 2
    P = [(c0[0] + nx * h, c0[1] + ny * h), (c1[0] + nx * h, c1[1] + ny * h),
         (c1[0] - nx * h, c1[1] - ny * h), (c0[0] - nx * h, c0[1] - ny * h)]
    vs = [(p[0], p[1], z0) for p in P] + [(p[0], p[1], z1) for p in P]
    # P0 (right, a) P1 (right, b) P2 (left, b) P3 (left, a) runs counter-clockwise seen from above
    fs = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    if top:
        fs.append([4, 5, 6, 7])
    k.add(vs, fs, mat)


def _window(k, mat, c, n, w, h, arch=True, frame=None):
    """Arched window on a face: c = (x, y, z) bottom centre ON the face, n = outward 2D normal. frame = material
    of a gold surround drawn just behind it."""
    nx, ny = n
    tx, ty = -ny, nx
    for o, e, m in ((0.04, 0.17, frame), (0.07, 0.0, mat)):
        if m is None:
            continue
        x, y, z = c[0] + nx * o, c[1] + ny * o, c[2] - e
        ww, hh = w + 2 * e, h + e
        pts = [(x - tx * ww / 2, y - ty * ww / 2, z), (x + tx * ww / 2, y + ty * ww / 2, z),
               (x + tx * ww / 2, y + ty * ww / 2, z + hh)]
        if arch:
            pts.append((x, y, z + hh + ww * 0.5))
        pts.append((x - tx * ww / 2, y - ty * ww / 2, z + hh))
        k.add(pts, [list(range(len(pts)))], m)


def _cloth(k, mat, pts):
    """Two-sided flat polygon (banners, pennants)."""
    n = len(pts)
    k.add(pts, [list(range(n))], mat)
    k.add([(p[0], p[1] + 0.03, p[2]) for p in pts], [list(range(n - 1, -1, -1))], mat)


def _ribbon(k, mat, p, d, L, w, seed):
    """A pennant flying from point p in 2D direction d: tapering, waving, double-sided."""
    rng = random.Random(seed)
    ph = rng.uniform(0, TAU)
    m = 6
    vs = []
    for i in range(m + 1):
        s = i / m
        hw = w * (1 - 0.75 * s) / 2
        lat = math.sin(ph + s * 5.0) * 0.12 * L * s
        x = p[0] + d[0] * L * s - d[1] * lat
        y = p[1] + d[1] * L * s + d[0] * lat
        z = p[2] - 0.12 * L * s * s + math.sin(ph + s * 4.0) * 0.05 * L
        vs += [(x, y, z + hw), (x, y, z - hw)]
    ox, oy = -d[1] * 0.03, d[0] * 0.03
    back = [(v[0] + ox, v[1] + oy, v[2]) for v in vs]
    fs, fb = [], []
    for i in range(m):
        a = 2 * i
        fs.append([a, a + 2, a + 3, a + 1])
        fb.append([a + 1, a + 3, a + 2, a])
    k.add(vs, fs, mat)
    k.add(back, fb, mat)


def _banner(k, pal, cx, yface, ztop, w, h, lod):
    """A long crimson banner hung on a south (-Y) face, gold rod and gold emblem."""
    y = yface - 0.12
    pts = [(cx - w / 2, y, ztop), (cx - w / 2, y, ztop - h), (cx, y, ztop - h + w * 0.45),
           (cx + w / 2, y, ztop - h), (cx + w / 2, y, ztop)]
    _cloth(k, pal["banner"], pts)
    _obox(k, pal["trim"], (cx - w / 2 - 0.25, y), (cx + w / 2 + 0.25, y), ztop - 0.05, ztop + 0.18, 0.18)
    if lod == 0:
        e, ez = w * 0.32, ztop - h * 0.38
        ye = y - 0.05
        k.add([(cx, ye, ez - e * 1.3), (cx + e, ye, ez), (cx, ye, ez + e * 1.3), (cx - e, ye, ez)],
              [[0, 1, 2, 3]], pal["trim"])
        k.add([(cx - w * 0.38, ye, ztop - 0.5), (cx + w * 0.38, ye, ztop - 0.5),
               (cx + w * 0.38, ye, ztop - 0.75), (cx - w * 0.38, ye, ztop - 0.75)][::-1], [[0, 1, 2, 3]], pal["trim"])


def _hip_roof(k, mat, cx, cy, a, b, z, rh, ov=0.4):
    a, b = a + ov, b + ov
    if a >= b:
        r = [(cx - (a - b), cy, z + rh), (cx + (a - b), cy, z + rh)]
        vs = [(cx - a, cy - b, z), (cx + a, cy - b, z), (cx + a, cy + b, z), (cx - a, cy + b, z)] + r
        fs = [[0, 1, 5, 4], [1, 2, 5], [2, 3, 4, 5], [3, 0, 4]]
    else:
        r = [(cx, cy - (b - a), z + rh), (cx, cy + (b - a), z + rh)]
        vs = [(cx - a, cy - b, z), (cx + a, cy - b, z), (cx + a, cy + b, z), (cx - a, cy + b, z)] + r
        fs = [[0, 1, 4], [1, 2, 5, 4], [2, 3, 5], [3, 0, 4, 5]]
    k.add(vs, fs, mat)


def _prism_yz(k, mat, x0, x1, Q, closed=True):
    """Prism across x0..x1 of a profile Q [(y, z)] that runs front-bottom, up, back, down (clockwise seen from
    +X): the x0 face looks -X, the x1 face +X, every edge face outward."""
    m = len(Q)
    vs = [(x0, y, z) for y, z in Q] + [(x1, y, z) for y, z in Q]
    fs = [list(range(m)), list(range(2 * m - 1, m - 1, -1))]
    for j in range(m if closed else m - 1):
        j2 = (j + 1) % m
        fs.append([j, m + j, m + j2, j2])
    k.add(vs, fs, mat)


def _stair(k, mat, x0, x1, y0, z0, z1, tread=0.36, rise=0.2):
    """A flight rising toward +Y from (y0, z0) to z1: steps added, not stretched. Returns its far y."""
    n = max(1, round((z1 - z0) / rise))
    r = (z1 - z0) / n
    P = [(y0, z0 - 0.4), (y0, z0)]
    for i in range(n):
        P += [(y0 + i * tread, z0 + (i + 1) * r), (y0 + (i + 1) * tread, z0 + (i + 1) * r)]
    P.append((y0 + n * tread, z0 - 0.4))
    _prism_yz(k, mat, x0, x1, P)
    return y0 + n * tread


# ------------------------------------------------------------------ parametric tower and wall
def _tower(k, pal, x, y, z, r, h, pitch=3.0, shape="round", roof="cone", rows=None, pennant=None, finial=True,
           lod=0, seed=0, windows=True, corbel=True, wtop=None):
    """One tower in the Kit's local frame. Returns (top z, eave z, windows placed, pennant flown)."""
    sq = shape == "square"
    seg = 4 if sq else ((16 if r > 1.2 else 10) if lod == 0 else 6)
    phase = PI / 4 if sq else 0.0
    rs = r * math.sqrt(2) if sq else r
    ze = z + h
    _lathe(k, pal["wall"], x, y, z, [(rs, 0), (rs, h)], seg, phase)
    nwin = 0
    # windows: storeys of arched lit windows all round
    if windows:
        hw_ = min(h, wtop - z) if wtop is not None else h
        nrows = rows if rows is not None else max(1, int((hw_ - 2.5) / 4.4))
        ww = min(0.85, max(0.45, 0.36 * r))
        wh = ww * 2.6
        fr = pal["trim"] if lod == 0 else None
        span = max(0.0, hw_ - 2.8 - wh)
        for j in range(nrows):
            zr = z + 1.6 + (span * (j + 0.5) / nrows if nrows > 1 else span * 0.55)
            if sq:
                faces = [(0, -1), (1, 0), (0, 1), (-1, 0)] if lod == 0 else [(0, -1)]
                per = max(1, int(2 * r / 2.8)) if lod == 0 else 1
                for nx, ny in faces:
                    for i in range(per):
                        t = (i + 0.5) / per * 2 * r - r
                        cx, cy = x + nx * r + (-ny) * t, y + ny * r + nx * t
                        _window(k, pal["window"], (cx, cy, zr), (nx, ny), ww, wh, lod == 0, fr)
                        nwin += 1
            else:
                per = max(3, min(8, round(TAU * r / 2.6))) if lod == 0 else 2
                off = (j % 2) * PI / per if lod == 0 else 0.0
                for i in range(per):
                    a = -PI / 2 + off + i / per * TAU if lod == 0 else -PI / 2 + (i - 0.5) * 0.9
                    nx, ny = math.cos(a), math.sin(a)
                    rr = r * math.cos(PI / seg)          # sit on the flat facet, not the corner
                    _window(k, pal["window"], (x + nx * rr, y + ny * rr, zr), (nx, ny), ww, wh, lod == 0, fr)
                    nwin += 1
    if roof == "flat":
        # crenellated gold-corniced top with four corner turrets (a keep, a gatehouse tower)
        _lathe(k, pal["trim"], x, y, ze - 0.45, [(rs * 1.07, 0), (rs * 1.07, 0.45)], seg, phase)
        if lod == 0:
            per = max(2, int(2 * r / 1.6))
            for nx, ny in [(0, -1), (1, 0), (0, 1), (-1, 0)] if sq else []:
                for i in range(per):
                    t = (i + 0.5) / per * 2 * r - r
                    cx, cy = x + nx * (r - 0.3) + (-ny) * t, y + ny * (r - 0.3) + nx * t
                    k.box((cx, cy, ze), (0.7, 0.7, 0.9), pal["wall"], open_bottom=True)
        tr = max(0.6, r * 0.16)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            _tower(k, pal, x + sx * (r - tr * 0.3), y + sy * (r - tr * 0.3), ze - 1.0, tr, max(2.5, r * 0.55),
                   pitch, "round", "cone", rows=0, lod=lod, seed=seed, windows=False, corbel=False)
        return ze, ze, nwin, False
    re = rs * 1.22 if not sq else rs * 1.12
    if corbel and lod == 0:
        _lathe(k, pal["trim"], x, y, ze - 0.9, [(rs, 0), (rs * 1.14, 0.55), (rs * 1.14, 0.9)], seg, phase)
    if roof == "dome":
        rh = re * 1.45
        prof = [(re, 0), (re * 1.08, re * 0.35), (re * 0.92, re * 0.8), (re * 0.45, re * 1.15), (re * 0.12, rh)]
        if lod:
            prof = [(re, 0), (re * 0.95, re * 0.7), (re * 0.2, rh)]
        _lathe(k, pal["trim"], x, y, ze, prof, seg, phase, cap_top=True)
        nd = re * 1.2
    else:
        rh = pitch * re
        prof = [(re, 0), (re * 0.8, rh * 0.18), (0, rh)] if lod == 0 else [(re, 0), (0, rh)]
        _lathe(k, pal["roof"], x, y, ze, prof, seg, phase)
        if lod == 0:   # gold eave band
            _lathe(k, pal["trim"], x, y, ze - 0.05, [(re * 1.02, 0), (re * 1.02, 0.32)], seg, phase)
        nd = 0.32 * rh
    top = ze + rh
    if finial:
        b0 = top - (0.1 * rh if roof != "dome" else 0)
        _lathe(k, pal["trim"], x, y, b0, [(max(0.12, re * 0.11), 0), (0, nd + top - b0)], 6 if lod == 0 else 3)
        if lod == 0:
            k.bulb((x, y, top + nd * 0.3), max(0.18, re * 0.13), pal["trim"])
        top += nd
    flown = False
    if pennant is not None:
        L = max(3.0, 0.75 * rh)
        _ribbon(k, pal["pennant"], (x, y, top - 0.15), (math.cos(pennant), math.sin(pennant)), L,
                max(0.6, L * 0.2), seed)
        flown = True
    return top, ze, nwin, flown


def _wall_run(k, pal, pts, z, h, thick=1.2, bay=3.4, window_rows=1, crenel=True, cornice=True, side=1, lod=0,
              skip=None, lamps=3.0, piers=False):
    """Crenellated wall along a local polyline. skip(x) -> True keeps a stretch clear of windows (a gate)."""
    nwin = 0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.2:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = (uy * side, -ux * side)
        _obox(k, pal["wall"], a, b, z, z + h, thick, ext=thick / 2 * 0.0)
        if cornice:
            _obox(k, pal["trim"], a, b, z + h - 0.4, z + h, thick + 0.3)
        bays = max(1, int(L / bay))
        if lod == 0 and lamps:   # a string of lit bulbs under the cornice: the sheet's sparkle
            nl = max(1, int(L / lamps))
            for i in range(nl):
                s_ = (i + 0.5) / nl * L
                k.bulb((a[0] + ux * s_ + nx * (thick / 2 + 0.25), a[1] + uy * s_ + ny * (thick / 2 + 0.25),
                        z + h - 0.7), 0.2, pal["lamp"])
        if lod == 0 and crenel:
            mer = max(2, int(L / 1.7))
            for i in range(mer):
                s = (i + 0.25) / mer * L
                c = (a[0] + ux * s, a[1] + uy * s)
                d = (c[0] + ux * L / mer * 0.5, c[1] + uy * L / mer * 0.5)
                _obox(k, pal["wall"], c, d, z + h, z + h + 0.95, thick * 0.9)
        if lod == 0 and piers:   # buttresses at the bay lines, each with a gold pinnacle
            for i in range(bays + 1):
                s = i / bays * L
                px, py = a[0] + ux * s + nx * (thick / 2 + 0.22), a[1] + uy * s + ny * (thick / 2 + 0.22)
                k.box((px, py, z), (0.55, 0.55, h - 0.4), pal["wall"], yaw=math.atan2(uy, ux))
                _lathe(k, pal["trim"], px, py, z + h, [(0.32, 0), (0, 1.6)], 4, PI / 4 + math.atan2(uy, ux))
        rows = window_rows
        if rows <= 0:
            continue
        ww = 1.6
        wh = 2.6
        rh = (h - 1.0) / rows
        if rh < wh + 1.2:
            rows = max(1, int((h - 1.0) / (wh + 1.2)))
            rh = (h - 1.0) / rows
        for j in range(rows):
            zr = z + 0.8 + j * rh + (rh - wh - ww * 0.5) * 0.5
            for i in range(bays):
                s = (i + 0.5) / bays * L
                cx, cy = a[0] + ux * s, a[1] + uy * s
                if skip and skip(cx, cy):
                    continue
                if lod and ny > -0.9:
                    continue
                fx, fy = cx + nx * thick / 2, cy + ny * thick / 2
                if lod:
                    _window(k, pal["window"], (fx, fy, zr), (nx, ny), ww, wh, False)
                    nwin += 1
                    continue
                for o in (-0.42, 0.42):   # twin lancets in a gold surround
                    _window(k, pal["window"], (fx - ny * o, fy + nx * o, zr), (nx, ny), 0.6, wh,
                            True, pal["trim"])
                    nwin += 1
    return nwin


def tower(x, y, z, r=2.0, h=12.0, yaw=0.0, scale=1.0, group=None, pitch=3.0, shape="round", roof="cone",
          rows=None, pennant=None, finial=True, palette="ivory", lod=0, seed=0, shade="auto"):
    """Public: one parametric tower (castle, wall corners, gates) placed in park coordinates."""
    k = ak.Kit()
    top, ze, _n, _f = _tower(k, _pal(palette), 0, 0, 0, r, h, pitch, shape, roof, rows, pennant, finial, lod, seed)
    t, W = _flush(k, x, y, z, yaw, scale, group, shade, dist=4.0)
    return {"top": ak.to_world(W, (0, 0, top)), "eave": ak.to_world(W, (0, 0, ze)), "tris": t}


def wall_run(points, z, h, x=0.0, y=0.0, yaw=0.0, scale=1.0, group=None, thick=1.2, bay=3.4, window_rows=1,
             crenel=True, cornice=True, side=1, palette="ivory", lod=0, lamps=3.0):
    """Public: a crenellated, corniced wall with arched lit windows along a polyline (points in the placement's
    local frame; with x = y = yaw = 0 they are park coordinates). z = wall foot level."""
    k = ak.Kit()
    n = _wall_run(k, _pal(palette), points, z, h, thick, bay, window_rows, crenel, cornice, side, lod, lamps=lamps)
    t, _W = k.flush(x, y, 0.0, yaw, scale, group)
    return {"windows": n, "tris": t}


# ------------------------------------------------------------------ the castle
def _spire(tot, r, frac, pitch, roof):
    """Body height and roof pitch for a tower `tot` metres tall whose spire takes `frac` of it."""
    re = r * 1.22
    if roof == "dome":
        return max(3.0, tot - re * 2.65), pitch or 3.0
    if pitch is None:
        rh = frac * tot / 1.32
        pitch = rh / re
    else:
        rh = pitch * re
    return max(3.0, tot - 1.32 * rh), pitch


def layout(width=42.0, height=45.0, depth=None, **_):
    """Derived main dimensions (local). front = distance from the origin to the foot of the lower stair,
    back / side = extent of the lower terrace behind and to each side."""
    W, H = width, height
    D = depth or 0.42 * W
    hp = max(1.6, 0.07 * H)
    hp0 = round(hp * 0.45, 2)
    run2 = math.ceil((hp - hp0) / 0.2) * 0.36
    run1 = math.ceil(hp0 / 0.2) * 0.36
    land = 2.0
    t0f = -D / 2 - run2 - land
    return {"W": W, "H": H, "D": D, "hp": hp, "hp0": hp0, "run1": run1, "run2": run2, "t0f": t0f,
            "foot": t0f - run1, "front": -(t0f - run1), "back": D / 2 + 1.0, "side": W / 2 + 3.0}


def _bridge(k, pal, a, b, z, h, t, lod):
    """A roofed gallery bridge between two towers: lit arcade both sides, gold cornice and soffit."""
    _obox(k, pal["wall"], a, b, z, z + h, t)
    _obox(k, pal["trim"], a, b, z + h - 0.35, z + h + 0.05, t + 0.3)
    _obox(k, pal["trim"], a, b, z - 0.3, z, t + 0.2)
    if lod:
        return 0
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    n = max(1, int(L / 1.6))
    cnt = 0
    for sd in (1, -1):
        nx, ny = uy * sd, -ux * sd
        for i in range(n):
            s = (i + 0.5) / n * L
            _window(k, pal["window"], (a[0] + ux * s + nx * t / 2, a[1] + uy * s + ny * t / 2, z + 0.5), (nx, ny),
                    0.8, h - 1.6, True, pal["trim"])
            cnt += 1
    return cnt


def _balustrade(k, pal, a, b, z, lod, lamp=2.4):
    _obox(k, pal["wall"], a, b, z, z + 0.85, 0.35)
    _obox(k, pal["trim"], a, b, z + 0.85, z + 1.0, 0.45)
    if lod == 0:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(L / lamp))
        for i in range(n + 1):
            s = i / n
            k.bulb((a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, z + 1.25), 0.22, pal["lamp"])


def build(x, y, z, yaw=0.0, scale=1.0, group=None, width=42.0, height=45.0, depth=None, towers=12,
          tower_heights=None, spire_pitch=None, spire_frac=0.33, window_rows=None, banners=6, pennants=9,
          roof_style="mixed", bridges=True, palette="ivory", seed=7, lod=0, shade="auto"):
    """The castle (see the module docstring for every parameter). Front faces local -Y (yaw 0 = south).
    A steep pyramid of slender towers in rising ranks round a dominant keep, on two terraces with stairs."""
    pal = _pal(palette)
    rng = random.Random(seed)
    Lo = layout(width, height, depth)
    W, H, D, hp, hp0 = Lo["W"], Lo["H"], Lo["D"], Lo["hp"], Lo["hp0"]
    k = ak.Kit()
    win = 0
    spires = []            # (top z, x, y) for pennants
    yf = -D / 2
    t0f, foot = Lo["t0f"], Lo["foot"]
    # ---- the two terraces and their stairs, balustrades with lamps
    k.boxmm((-Lo["side"], t0f, 0), (Lo["side"], Lo["back"], hp0), pal["wall"])
    _obox(k, pal["trim"], (-Lo["side"], t0f), (Lo["side"], t0f), hp0 - 0.25, hp0, 0.4)
    k.boxmm((-W / 2, yf, 0), (W / 2, D / 2, hp), pal["wall"])
    _obox(k, pal["trim"], (-W / 2, yf), (W / 2, yf), hp - 0.3, hp, 0.5)
    s1, s2 = 0.42 * W, 0.3 * W
    _stair(k, pal["stair"], -s1 / 2, s1 / 2, foot, 0.0, hp0)
    _stair(k, pal["stair"], -s2 / 2, s2 / 2, yf - Lo["run2"], hp0, hp)
    for sw, y0, y1, z0, z1 in ((s1, foot, t0f, 0.0, hp0), (s2, yf - Lo["run2"], yf, hp0, hp)):
        for sx in (-1, 1):
            cx = sx * (sw / 2 + 0.45)
            _prism_yz(k, pal["wall"], cx - 0.45, cx + 0.45, [(y0, z0), (y0, z0 + 0.9), (y1, z1 + 0.9), (y1, z0)])
            _prism_yz(k, pal["trim"], cx - 0.5, cx + 0.5, [(y0, z0 + 0.9), (y0, z0 + 1.05), (y1, z1 + 1.05),
                                                            (y1, z1 + 0.9)])
            if lod == 0:
                for t in (0.0, 1.0):
                    k.bulb((cx, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + 1.5), 0.3, pal["lamp"])
    for sx in (-1, 1):
        _balustrade(k, pal, (sx * (s1 / 2 + 0.9), t0f + 0.2), (sx * Lo["side"], t0f + 0.2), hp0, lod)
        _balustrade(k, pal, (sx * (s2 / 2 + 0.9), yf + 0.2), (sx * W / 2, yf + 0.2), hp, lod)
    floods = [(sx * (Lo["side"] - 1.0), t0f + 1.0, hp0) for sx in (-1, 1)]
    floods += [(sx * (s1 / 2 + 2.0), foot - 1.0, 0.0) for sx in (-1, 1)]
    floods += [(sx * (Lo["side"] - 1.0), 0.0, hp0) for sx in (-1, 1)]
    # ---- rank 0: slender corner drums and the low curtain wall between them
    hw = 0.16 * H
    tot0 = 0.42 * H
    rd = max(0.9, (tot0 - hp) / 14.5)
    xw, yc, yb = W / 2 - rd, yf + rd, D / 2 - rd
    for sy, tot in ((yc, tot0), (yb, tot0 * 1.1)):
        body, pt = _spire(tot - hp, rd, spire_frac, spire_pitch, "cone")
        for sx in (-1, 1):
            t, _e, n, _f = _tower(k, pal, sx * xw, sy, hp, rd, body, pt, lod=lod, seed=seed)
            win += n
            spires.append((t, sx * xw, sy))
    gw = 0.3 * W
    for sx in (-1, 1):
        win += _wall_run(k, pal, [(sx * gw / 2, yc), (sx * xw, yc)][::sx], hp, hw, lod=lod)
        win += _wall_run(k, pal, [(sx * xw, yc), (sx * xw, yb)][::sx], hp, hw, lod=lod)
    win += _wall_run(k, pal, [(xw, yb), (-xw, yb)], hp, hw, lod=lod)
    # ---- the palace: tall central block, buttressed, twin lancets, steep navy roof with a gold ridge
    pw, py0, py1 = 0.2 * W, -0.2 * D, 0.36 * D
    ph = 0.5 * H
    rows = window_rows if window_rows is not None else max(1, int((ph - hp) / 4.6))
    ring = [(-pw, py0), (pw, py0), (pw, py1), (-pw, py1), (-pw, py0)]
    win += _wall_run(k, pal, ring, hp, ph - hp, thick=1.0, bay=3.0, window_rows=rows, crenel=False, lod=lod,
                     piers=True)
    a_, b_ = pw, (py1 - py0) / 2
    rr = 0.95 * min(a_, b_)
    pcy = (py0 + py1) / 2
    _hip_roof(k, pal["roof"], 0, pcy, a_, b_, ph, rr)
    if a_ >= b_:
        _obox(k, pal["trim"], (-(a_ - b_), pcy), (a_ - b_, pcy), ph + rr + 0.2, ph + rr + 0.55, 0.35, ext=0.3)
    # ---- the keep: square, forward of the palace, rose window, crenellated crown, belfry, the high spire
    kw = 0.09 * W
    ky = py0 - 0.5 + kw
    kb = 0.62 * H
    R = kw * 0.66
    rz = kb - R - 1.6
    _t, _e, n, _f = _tower(k, pal, 0, ky, hp, kw, kb - hp, 3.0, shape="square", roof="flat", lod=lod,
                           seed=seed, wtop=rz - R - 0.6)
    win += n
    yr = ky - kw - 0.1
    seg = 16 if lod == 0 else 8
    ring_o = [(R * math.cos(i / seg * TAU), rz + R * math.sin(i / seg * TAU)) for i in range(seg)]
    ring_i = [(0.8 * px, rz + 0.8 * (pz - rz)) for px, pz in ring_o]
    k.add([(px, yr - 0.05, pz) for px, pz in ring_i], [list(range(seg))], pal["window"])
    vs = [(px, yr - 0.14, pz) for px, pz in ring_o] + [(px, yr - 0.14, pz) for px, pz in ring_i]
    k.add(vs, [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)], pal["trim"])
    if lod == 0:   # tracery: eight gold spokes and a gold boss
        for i in range(8):
            a = i / 8 * TAU
            c, s_ = math.cos(a), math.sin(a)
            px, pz = -s_ * 0.09, c * 0.09
            k.add([(px, yr - 0.1, rz + pz), (R * 0.8 * c + px, yr - 0.1, rz + R * 0.8 * s_ + pz),
                   (R * 0.8 * c - px, yr - 0.1, rz + R * 0.8 * s_ - pz), (-px, yr - 0.1, rz - pz)][::-1],
                  [[0, 1, 2, 3]], pal["trim"])
        k.bulb((0, yr - 0.12, rz), R * 0.16, pal["trim"])
    br = kw * 0.78
    bh = 0.08 * H
    budget = H - kb - bh + 1.0
    pk = max(1.2, budget / (1.32 * br * 1.22))
    t, _e, n, _f = _tower(k, pal, 0, ky, kb - 1.0, br, bh, pk, rows=1, pennant=0.0 if pennants else None, lod=lod,
                          seed=seed)
    win += n
    keep_top = t
    # ---- the gatehouse and the great arched gate
    gd = 0.14 * W
    gh = 0.36 * H
    gy0 = yf + 0.6
    k.boxmm((-gw / 2, gy0, hp), (gw / 2, gy0 + gd, gh), pal["wall"])
    _obox(k, pal["trim"], (-gw / 2, gy0), (gw / 2, gy0), gh - 0.5, gh, 0.6, ext=0.3)
    if lod == 0:
        per = max(3, int(gw / 1.7))
        for i in range(per):
            cx = -gw / 2 + (i + 0.25) / per * gw
            k.box((cx + gw / per * 0.25, gy0 + 0.35, gh), (gw / per * 0.5, 0.7, 1.0), pal["wall"])
        for sx in (-1, 1):
            _tower(k, pal, sx * (gw / 2 - 0.6), gy0 + 0.6, gh - 1.2, 0.8, 2.6, 3.0, rows=0, lod=lod, windows=False)
    gate_w = max(3.0, 0.13 * W)
    gz0, gate_h = hp, 0.2 * H
    spring = gate_h - gate_w / 2
    yg = gy0 - 0.06
    arc = [(gate_w / 2 * math.cos(a / 10 * PI), gz0 + spring + gate_w / 2 * math.sin(a / 10 * PI)) for a in range(11)]
    k.add([(-gate_w / 2, yg, gz0), (gate_w / 2, yg, gz0)] + [(px, yg, pz) for px, pz in arc], [list(range(13))],
          pal["door"])
    for fr, yv, mat in ((max(0.5, gate_w * 0.12), gy0 - 0.18, pal["trim"]), (max(0.9, gate_w * 0.2), gy0 - 0.1,
                                                                           pal["wall"])):
        inner = [(-gate_w / 2, gz0)] + [(px, pz) for px, pz in reversed(arc)] + [(gate_w / 2, gz0)]
        outer = [(-gate_w / 2 - fr, gz0)] + [((gate_w / 2 + fr) * math.cos((10 - a) / 10 * PI),
                                              gz0 + spring + (gate_w / 2 + fr) * math.sin((10 - a) / 10 * PI))
                                             for a in range(11)] + [(gate_w / 2 + fr, gz0)]
        vs = [(px, yv, pz) for px, pz in inner] + [(px, yv, pz) for px, pz in outer]
        m = len(inner)
        k.add(vs, [[i, i + 1, m + i + 1, m + i] for i in range(m - 1)], mat)
        if lod:
            break
    fr = max(0.5, gate_w * 0.12)
    cz = gz0 + gate_h + fr + 0.9
    k.add([(0, gy0 - 0.2, cz - 1.0), (1.1, gy0 - 0.2, cz), (0, gy0 - 0.2, cz + 1.5), (-1.1, gy0 - 0.2, cz)],
          [[0, 1, 2, 3]], pal["trim"])
    # twin slender towers flanking the gatehouse
    totg = 0.6 * H
    rg = max(1.0, (totg - hp) / 14.5)
    body, pt = _spire(totg - hp, rg, spire_frac, spire_pitch, "cone")
    for sx in (-1, 1):
        gx, gy = sx * (gw / 2 + rg * 0.6), gy0 + rg * 0.8
        t, _e, n, _f = _tower(k, pal, gx, gy, hp, rg, body, pt, lod=lod, seed=seed)
        win += n
        spires.append((t, gx, gy))
    # ---- ranks of slender towers rising toward the keep: a steep pyramid; gold cupolas in the middle rank
    nside = max(0, towers // 2)
    nr = max(1, math.ceil(nside / 2))
    inner_back = None
    for i in range(nside):
        q = nr - 1 - i // 2                   # 0 = outermost rank
        qq = q / (nr - 1) if nr > 1 else 1.0
        front = i % 2 == 1
        if tower_heights and i < len(tower_heights):
            th = tower_heights[i]
            tot = th * H if th <= 1.5 else th
        else:
            tot = H * (0.5 + 0.32 * qq) * (0.9 if front else 1.0) * (1 + rng.uniform(-0.04, 0.04))
        xq = W * (0.34 - 0.18 * qq) + (0.6 if front else 0.0)
        yq = py0 - 0.3 if front else 0.3 * D
        roof = roof_style
        if roof_style == "mixed":
            roof = "dome" if (front and 0 < qq < 1) or (nr == 2 and front and q == 0) else "cone"
        r = max(0.95, (tot - hp) / 14.5)
        body, pt = _spire(tot - hp, r, spire_frac, spire_pitch, roof)
        for sx in (-1, 1):
            t, _e, n, _f = _tower(k, pal, sx * xq, yq, hp, r, body, pt, roof=roof, lod=lod, seed=seed + i)
            win += n
            spires.append((t, sx * xq, yq))
        if q == nr - 1 and not front:
            inner_back = (xq, yq, r, tot)
    # ---- gallery bridges from the innermost back towers to the keep
    if bridges and inner_back:
        xq, yq, r, tot = inner_back
        zb = min(0.44 * H, tot * 0.55)
        for sx in (-1, 1):
            win += _bridge(k, pal, (sx * (xq - r * 0.7), yq), (sx * kw * 0.9, ky + kw * 0.5), zb, 3.0, 2.0, lod)
    # ---- pennants: the tallest spires, flying outward
    spires.sort(key=lambda s: -s[0])
    flown = []
    for t, sx, sy in spires[:max(0, pennants - 1)]:
        L = max(3.0, 0.09 * H)
        d = (1.0, 0.0) if sx >= 0 else (-1.0, 0.0)
        _ribbon(k, pal["pennant"], (sx, sy, t - 0.15), d, L, max(0.6, L * 0.2), seed + int(sx * 10))
        flown.append((sx, sy, t))
    # ---- long crimson banners on the front, in pairs of priority
    places = [(gw * 0.34, gy0, gh - 1.0, 0.28 * H), (pw * 0.72, py0 - 0.5, ph - 1.0, 0.3 * H),
              (W * 0.3, yc - 0.6, hp + hw - 0.5, 0.14 * H), (pw * 0.35, py0 - 0.5, ph - 1.0, 0.22 * H)]
    placed = 0
    for px, py, pz, bh2 in places:
        for sx in (-1, 1):
            if placed >= banners:
                break
            _banner(k, pal, sx * px, py, pz, max(1.4, 0.05 * W), min(bh2, pz - hp - 0.5), lod)
            placed += 1
    if banners < 1 and lod == 0:
        for sx in (-1, 1):
            for j in range(max(1, int((gh - hp - 3) / 4.5))):
                _window(k, pal["window"], (sx * gw * 0.36, gy0, hp + 2.0 + j * 4.5), (0, -1), 1.1, 2.6, True,
                        pal["trim"])
                win += 1
    tris, Wm = _flush(k, x, y, z, yaw, scale, group, shade, dist=4.0)
    s = scale
    aim = ak.to_world(Wm, (0, 0, 0.5 * H))
    return {"footprint": (2 * Lo["side"] * s, (Lo["front"] + Lo["back"]) * s), "height": keep_top * s,
            "tris": tris, "front": Lo["front"] * s, "gate": ak.to_world(Wm, (0, gy0, hp)),
            "stair_foot": ak.to_world(Wm, (0, foot, 0)), "windows": win,
            "pennants": [ak.to_world(Wm, p) for p in flown] + ([ak.to_world(Wm, (0, ky, keep_top))] if pennants else []),
            "banners": placed, "spires": len(spires) + 1,
            "floodlights": [{"pos": ak.to_world(Wm, p), "aim": aim} for p in floods]}


# ------------------------------------------------------------------ contact shade for skyline pieces
# Why this is here: nkbake leaves the sky group alone (bake(): `if gid == "sky": continue`, after it has cleared
# every bucket's colours), and the web never hands sky meshes to the material library (core/world.js lifts SKY__
# nodes into zone_<z>_sky roots that modules/surfaces.js does not walk). A sky mesh therefore keeps its GLB
# material, and three.js MULTIPLIES that by COLOR_0: the (1, 0.5, 0.5) "neutral" nkmat.consolidate() writes when
# it folds roles is what turned the crag and castle salmon. So the castle and crag shade themselves: grey
# occlusion (v, v, v) per vertex, which is a correct tint on a plain GLB material AND valid bake data (R = AO,
# G and B rising with openness: arris light, crest light, crevice and foot dark) once the library reads them.
_NO_SHADE = ("window", "bulb", "glow", "lamp", "neon", "water", "fall", "lantern")


class _Authored(dict):
    """An nk bucket whose authored colours survive nkbake's reset of every bucket's "c" (it bakes nothing on
    the sky group, so there is nothing to replace them with)."""

    def pop(self, key, *default):
        if key == "c":
            return dict.get(self, "c")
        return dict.pop(self, key, *default)


_RAYS = [(0.0, 0.0, 1.0)] + [(math.sin(t) * math.cos(a + o), math.sin(t) * math.sin(a + o), math.cos(t))
                             for t, o, m in ((0.7, 0.0, 6), (1.25, 0.5, 6)) for a in [i / m * TAU for i in range(m)]]


def _shade(k, dist=5.0, strength=0.9, floor=0.3, tone=None):
    """Grey contact shade per vertex of a Kit (asset-local, before placement): {material: [v, ...]}.
    Hemisphere rays of `dist` metres against the Kit's own geometry, weighted (1 - d / dist) ^ 1.5 like nkbake.
    tone(material, point) -> extra multiplier (the crag's dark foot)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    verts, polys, spans = [], [], {}
    for mat, (vs, fs) in k.parts.items():
        o = len(verts)
        verts += vs
        polys += [[o + i for i in f] for f in fs]
        spans[mat] = (o, len(vs))
    if not polys:
        return {}
    bvh = BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0)
    nrm = [Vector((0, 0, 0)) for _ in verts]
    for f in polys:
        n = Vector((0, 0, 0))
        for i in range(len(f)):
            a, b = verts[f[i]], verts[f[(i + 1) % len(f)]]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        for i in f:
            nrm[i] += n
    wsum = sum(d[2] for d in _RAYS)
    out = {}
    up, ex = Vector((0, 0, 1)), Vector((1, 0, 0))
    for mat, (o, cnt) in spans.items():
        if any(w in mat for w in _NO_SHADE):
            continue
        col = []
        for i in range(o, o + cnt):
            n = nrm[i]
            if n.length_squared < 1e-12:
                col.append(1.0)
                continue
            n = n.normalized()
            t = n.cross(up if abs(n.z) < 0.9 else ex).normalized()
            b = n.cross(t)
            p = verts[i] + n * 0.08
            occ = 0.0
            for dx, dy, dz in _RAYS:
                hit = bvh.ray_cast(p, t * dx + b * dy + n * dz, dist)
                if hit[0] is not None:
                    occ += dz * (1.0 - hit[3] / dist) ** 1.5
            v = max(floor, 1.0 - strength * occ / wsum)
            if tone:
                v *= tone(mat, verts[i])
            col.append(round(v, 3))
        out[mat] = col
    return out


def _flush(k, x, y, z, yaw, scale, group, shade="auto", tone=None, dist=5.0):
    """Kit.flush that also writes the contact shade into nk's buckets as vertex colours. shade: "auto" = only in
    the sky group (everywhere else the land's own bake does it), True = always, False = never."""
    on = (group == "sky") if shade == "auto" else bool(shade)
    cols = {}
    if on:
        try:
            cols = _shade(k, dist=dist, tone=tone)
        except Exception as e:  # noqa: BLE001 - shading must never fail a build
            print(f"CASTLE: contact shade skipped ({e!r})")
    W = k.transform(x, y, z, yaw, scale)
    for mat, (vs, fs) in k.parts.items():
        if not fs:
            continue
        wv = [W @ v for v in vs]
        if mat not in cols:
            nk.add(wv, fs, mat, group)
            continue
        chunk = (math.floor(wv[0].x / nk.CHUNK), math.floor(wv[0].y / nk.CHUNK)) if group in (None, "sky") else None
        key = (group, mat, chunk)
        n0 = len(nk._buckets[key]["v"]) if key in nk._buckets else 0
        nk.add(wv, fs, mat, group)
        b = nk._buckets[key]
        if not isinstance(b, _Authored):
            b = nk._buckets[key] = _Authored(b)
        c = list(b.get("c") or [])
        c += [(1.0, 1.0, 1.0, 1.0)] * (n0 - len(c))
        b["c"] = c[:n0] + [(v, v, v, 1.0) for v in cols[mat]]
    return k.tris(), W


# ------------------------------------------------------------------ the crag
def _outline(pts, spacing, coarse_above=None, coarse=3.0):
    """Resample a closed CCW polygon so no edge is longer than spacing (edges wholly behind y = coarse_above,
    the side nobody sees, get `coarse` times that)."""
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        sp = spacing * coarse if (coarse_above is not None and a[1] > coarse_above and b[1] > coarse_above) else spacing
        m = max(1, math.ceil(L / sp))
        for j in range(m):
            t = j / m
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _chamfer(cx, cy, hx, hy, c):
    return [(cx - hx + c, cy - hy), (cx + hx - c, cy - hy), (cx + hx, cy - hy + c), (cx + hx, cy + hy - c),
            (cx + hx - c, cy + hy), (cx - hx + c, cy + hy), (cx - hx, cy + hy - c), (cx - hx, cy - hy + c)]


def _face_reach(drop, rough):
    """The furthest a bedded face (_rock with beds=) stands out from its outline `drop` metres below its top:
    fall lips stay in front of this."""
    return 0.95 * rough + 0.25 * rough + 1.4 * (0.5 + 0.07 * drop)


def _rock(k, mat, outline, ztop, zbot, rng, rough, taper, lod, band=3.4, cap=True, keep_front=None, dark=None,
          topz=None, strata=True, capmat=None, beds=None):
    """A faceted cliff mass round a CCW outline: vertical columns (fluting), crevice columns in `dark`, an
    irregular top (topz(x, y), default flat at ztop; keep_front = y below which the top edge is not pushed
    outward). beds = mean bed thickness in metres: the face is built as STRATA, near-vertical risers with a
    shelf (in capmat, catching the light) or an undercut (in dark) between beds, stepping out as it goes down
    by no more than _face_reach(). Without beds: the older smooth mass flaring by `taper` per metre."""
    n = len(outline)
    nrm = []
    for i in range(n):
        a, b, c = outline[i - 1], outline[i], outline[(i + 1) % n]
        n1 = (b[1] - a[1], -(b[0] - a[0]))
        n2 = (c[1] - b[1], -(c[0] - b[0]))
        l1, l2 = math.hypot(*n1) or 1, math.hypot(*n2) or 1
        v = (n1[0] / l1 + n2[0] / l2, n1[1] / l1 + n2[1] / l2)
        lv = math.hypot(*v) or 1
        nrm.append((v[0] / lv, v[1] / lv))
    bedded = bool(beds) and zbot < 0 and lod == 0
    if bedded:
        col = [rng.uniform(-1, 1) * rough * 0.6 + (0.35 if i % 3 == 0 else -0.2) * rough for i in range(n)]
        # beds are not ruled lines: they dip and swell along the face, jump at faults, and their shelves pinch out
        knots = [(rng.uniform(-1, 1), rng.uniform(0, 1)) for _ in range(n // 5 + 2)]
        wave, pinch, fault = [], [], 0.0
        for i in range(n):
            u = i / 5.0
            a_, b_ = knots[int(u)], knots[(int(u) + 1) % len(knots)]
            t_ = u - int(u)
            t_ = t_ * t_ * (3 - 2 * t_)
            if rng.random() < 0.09:
                fault = rng.uniform(-0.9, 0.9)
            wave.append((a_[0] + (b_[0] - a_[0]) * t_) * 0.8 + fault)
            pinch.append(0.5 + 0.9 * (a_[1] + (b_[1] - a_[1]) * t_))
        zend = 0.0 if ztop > 2.0 else zbot * 0.8      # a mass that starts at the reference level is bedded all the way down
        prof = [(ztop, 0.0, "rim"), (ztop - 0.7, 0.0, "riser")]
        z, off = ztop - 0.7, 0.0
        while z > zend + 0.01:
            zb = z - beds * rng.uniform(0.55, 1.5)
            if zb < zend + 1.0:
                zb = zend
            lim = 0.5 + 0.07 * (ztop - zb)
            off = min(lim, off + 0.03 * (z - zb) + rng.uniform(-0.08, 0.2) * rough)
            prof.append((zb + (0.14 if zb > zend else 0.0), off, "riser"))
            if zb <= zend:
                break
            under = rng.random() < 0.24 and off > 0.5 * rough
            off = max(0.0, off - rng.uniform(0.3, 0.7) * rough) if under else min(lim, off + rng.uniform(0.35, 1.0) * rough)
            prof.append((zb - 0.14, off, "under" if under else "shelf"))
            z = zb - 0.14
        prof += [(zbot * 0.45, off + 0.6 * rough, "riser"), (zbot, off + 0.8 * rough, "riser")] if zend == 0.0 else \
            [(zbot, off + 0.5 * rough, "riser")]
        rings = []
        for j, (zz, o_, _kind) in enumerate(prof):
            ring = []
            for i, (px, py) in enumerate(outline):
                if j == 0:
                    o = min(col[i] * 0.4, 0.0) if (keep_front is not None and py < keep_front) else col[i] * 0.4
                    p2 = (px + nrm[i][0] * o, py + nrm[i][1] * o)
                    ring.append((p2[0], p2[1], topz(p2[0], p2[1]) if topz else zz))
                    continue
                o = col[i] + o_ * pinch[i] + rng.uniform(-0.25, 0.25) * rough
                dz = (wave[i] * min(1.0, rough) * min(1.0, (ztop - zz) / 3.0) + rng.uniform(-0.2, 0.2)) \
                    if (1 < j < len(prof) - 1 and zz > zbot * 0.4) else 0.0
                ring.append((px + nrm[i][0] * o, py + nrm[i][1] * o, zz + dz))
            rings.append(ring)
        verts = [p for ring in rings for p in ring]
        faces, fdark, ftop = [], [], []
        for j in range(len(rings) - 1):
            a, b = j * n, (j + 1) * n
            kind = prof[j + 1][2]
            for i in range(n):
                i2 = (i + 1) % n
                q = [b + i, b + i2, a + i2, a + i]
                if kind == "shelf" and capmat:
                    ftop.append(q)
                elif dark and (kind == "under" or (j > 0 and col[i] + col[i2] < -0.42 * rough)):
                    fdark.append(q)
                else:
                    faces.append(q)
        if cap:
            (ftop if capmat else faces).append(list(range(n)))
        k.add(verts, faces, mat)
        if ftop:
            k.add(verts, ftop, capmat)
        if fdark:
            k.add(verts, fdark, dark)
        return
    col = [rng.uniform(-1, 1) * rough * 0.9 + (0.45 if i % 3 == 0 else -0.2) * rough for i in range(n)]
    if zbot >= 0:
        zs = [ztop, ztop - 0.6, zbot] if lod == 0 else [ztop, zbot]
    elif lod == 0:
        zs = [ztop, ztop - 0.7]
        nb = max(1, round((ztop - 0.7) / band)) if ztop > 0.7 else 0
        zs += [ztop - 0.7 - (ztop - 0.7) * (j + 1) / nb for j in range(nb)] if nb else []
        if zs[-1] > 0.01:
            zs.append(0.0)
        zs += [zbot * 0.45, zbot]
    else:
        zs = [ztop, ztop * 0.5, zbot] if ztop > 1 else [ztop, zbot]
    zs = sorted(set(round(v, 3) for v in zs), reverse=True)
    strat = [0.0] + [(rng.uniform(-0.35, 0.65) * rough if strata and lod == 0 else 0.0) for _ in zs[1:]]
    rings = []
    step = 0.0
    for j, zz in enumerate(zs):
        if 0 < j < len(zs) - 1 and rng.random() < 0.35:
            step = min(step + rough * rng.uniform(0.3, 0.8), rough * 1.2)
        ring = []
        for i, (px, py) in enumerate(outline):
            if j == 0:
                o = min(col[i] * 0.4, 0.0) if (keep_front is not None and py < keep_front) else col[i] * 0.4
                p2 = (px + nrm[i][0] * o, py + nrm[i][1] * o)
                ring.append((p2[0], p2[1], topz(p2[0], p2[1]) if topz else zz))
                continue
            o = col[i] + rng.uniform(-0.5, 0.5) * rough + taper * (ztop - zz) + step + strat[j]
            dz = rng.uniform(-0.5, 0.5) * rough if j < len(zs) - 1 else 0.0
            ring.append((px + nrm[i][0] * o, py + nrm[i][1] * o, zz + dz))
        rings.append(ring)
    verts = [p for ring in rings for p in ring]
    faces, fdark = [], []
    for j in range(len(rings) - 1):
        a, b = j * n, (j + 1) * n       # a above, b below
        under = strat[j] - strat[j + 1] > 0.45 * rough if j > 0 else False   # an overhang's shadowed underside
        for i in range(n):
            i2 = (i + 1) % n
            crev = dark and j > 0 and (under or col[i] + col[i2] < -0.35 * rough)
            (fdark if crev else faces).append([b + i, b + i2, a + i2, a + i])
    if cap and capmat:
        k.add(verts, [list(range(n))], capmat)
    elif cap:
        faces.append(list(range(n)))
    k.add(verts, faces, mat)
    if fdark:
        k.add(verts, fdark, dark)


def _boulder(k, mat, capmat, cx, cy, r, z0, z1, rng, n=6, lean=0.25):
    """A broken block: an irregular n-gon swelling above its foot and closing to a tilted, smaller top."""
    a0 = rng.uniform(0, TAU)
    lx, ly = rng.uniform(-lean, lean) * r, rng.uniform(-lean, lean) * r
    h = z1 - z0
    rr = [rng.uniform(0.72, 1.18) for _ in range(n)]
    vs = []
    for s_, t_, sh in ((1.12, 0.0, 0.0), (1.0, rng.uniform(0.45, 0.7), 0.5), (rng.uniform(0.4, 0.7), 1.0, 1.0)):
        for i in range(n):
            a = a0 + i / n * TAU
            q = r * rr[i] * s_ * (rng.uniform(0.85, 1.1) if t_ else 1.0)
            vs.append((cx + q * math.cos(a) + lx * sh, cy + q * math.sin(a) + ly * sh,
                       z0 + h * t_ + (rng.uniform(-0.18, 0.18) * h if t_ == 1.0 else 0.0)))
    fs = []
    for j in range(2):
        fs += [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for i in range(n)]
    k.add(vs, fs, mat)
    k.add(vs, [list(range(2 * n, 3 * n))], capmat or mat)


def _hexmul(c, m):
    c = c.lstrip("#")
    return "#" + "".join(f"{max(0, min(255, round(int(c[i:i + 2], 16) * m))):02x}" for i in (0, 2, 4))


# moonlit grey-violet stone: lighter than the park's skirt rock, darker than the ivory castle (the sheet's crag)
SUMMIT_ROCK = dict(name="summit", base="#3a3342", mid="#8a8294", top="#c4bccd", moss="#34472f", dressed="#a59db0",
                   mortar="#2a2531", rb=0.5, rm=0.8, moss_default=0.12)
SUMMIT_GREY = "#8a8496"
WET = nk.mat_def("castle_wet_rock", "#26212c", 0.22, 0.1)


def _rockmats(rock_palette, pal, strata=2.9, rock_color=None):
    """Rock material names, in the material library's grammar so the runtime gives them strata:
    rock_<land>__c<colour>_s<bed metres>. The colour is carried IN the name (role-less, one name per tone): the
    same stone whether the web draws the GLB material or the library's, and nkmat.consolidate() has nothing to
    fold. rock_palette: "summit" / "court" (the sheet's grey-violet crag), any asset_rock palette name, or a dict
    of its colour keys; rock_color "#rrggbb" replaces the face colour (the other tones follow it)."""
    land, P = "court", None
    try:
        import asset_rock as AR
        if isinstance(rock_palette, dict):
            P = dict(AR.PALETTES["park"], **rock_palette)
            land = None
        elif rock_palette not in ("summit", "court"):
            P = AR.PALETTES[rock_palette]
            land = rock_palette
    except Exception:  # noqa: BLE001
        AR = None
    mid = rock_color or (P["mid"] if P else SUMMIT_GREY)
    tones = {"mid": mid, "top": (P["top"] if P and not rock_color else _hexmul(mid, 1.42)),
             "base": (P["base"] if P and not rock_color else _hexmul(mid, 0.42)),
             "moss": (P["moss"] if P else "#3d4f3a"), "wet": _hexmul(mid, 0.34)}
    try:
        import nkmat
        if land not in nkmat.table()["families"]["rock"]["pal"] and land not in nkmat.table()["lands"]:
            land = None
        return {key: nkmat.get("rock", land=land, scale=strata, color=c) for key, c in tones.items()}
    except Exception:  # noqa: BLE001 - no table: plain rock_ names, still upgraded by keyword
        return {key: nk.mat_def(f"rock_summit_{key}", c, 0.3 if key == "wet" else 0.85) for key, c in tones.items()}


def _hexo(cx, cy, r, rng, n=6):
    a0 = rng.uniform(0, TAU)
    return [(cx + r * rng.uniform(0.75, 1.15) * math.cos(a0 + i / n * TAU),
             cy + r * rng.uniform(0.75, 1.15) * math.sin(a0 + i / n * TAU)) for i in range(n)]


def _fin(k, mat, capmat, x0, x1, y0, y1, z0, zf, zb, rng):
    """A rock fin beside a water channel: from the lip (y0, height zf) back into the face (y1, height zb)."""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    j = lambda a: a + rng.uniform(-0.12, 0.12)   # noqa: E731
    base = [(x0, y0 + 0.05), (x1, y0 + 0.2), (x1 + 0.12, ym), (x1, y1), (x0, y1), (x0 - 0.12, ym)]
    hw = (x1 - x0) / 2
    top = [(xm - hw * 0.55, y0 + 0.3, zf), (xm + hw * 0.5, y0 + 0.45, zf * 0.9 + zb * 0.1), (xm + hw * 0.6, ym, (zf + zb) / 2 + 0.2),
           (xm + hw * 0.5, y1, zb), (xm - hw * 0.5, y1, zb * 0.95 + zf * 0.05), (xm - hw * 0.65, ym, (zf + zb) / 2)]
    vs = [(j(px), j(py), z0) for px, py in base] + [(j(px), j(py), j(pz)) for px, py, pz in top]
    k.add(vs, [[i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i] for i in range(6)], mat)
    k.add(vs, [[6, 7, 8, 9, 10, 11]], capmat or mat)


def _spout(k, rk, L, face, zrim, rng, lod, first):
    """The stone a leap leaves from: a corbelled outcrop whose level front edge is the lip, with one carved
    channel per strand (wet, dark) between rock fins. On the first leap the channels are cut down from the rim
    (zrim) through the face, so the water comes out of a notch in the rock, not out of a box."""
    x, yl, z, w = L["x"], L["y"], L["z"], L["w"]
    hx = w / 2 + 0.55
    yb = face + 2.2
    dep = 2.6 + 0.5 * L["j"]
    top = [(x - hx, yl + 0.55), (x - w / 2 - 0.1, yl), (x + w / 2 + 0.1, yl), (x + hx, yl + 0.55),
           (x + hx + 0.5, (yl + face) / 2), (x + hx + 0.3, yb), (x - hx - 0.3, yb), (x - hx - 0.5, (yl + face) / 2)]
    n = len(top)
    vs = [(px, py, z) for px, py in top]
    vs += [(px + rng.uniform(-0.2, 0.2), py + (0.45 if py < face else 0.0) + rng.uniform(-0.15, 0.15), z - rng.uniform(0.7, 1.1))
           for px, py in top]
    vs += [(x + (px - x) * 0.55, max(py, face - 0.2) + 0.2, z - dep - rng.uniform(0, 0.6)) for px, py in top]
    k.add(vs, [list(range(n))], rk["top"])
    k.add(vs, [[n + i, n + (i + 1) % n, (i + 1) % n, i] for i in range(n)], rk["mid"])
    k.add(vs, [[2 * n + i, 2 * n + (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], rk["base"])
    rise = max(0.0, zrim - z) if first else 0.0
    # channels: wet rock from the notch in the rim (first leap) or from the face down to the lip
    # the hollow the water runs in: wet rock, cut down from the rim on the first leap (a notch, narrower at the back)
    if first and rise > 0.4:
        ch = [(yb - 0.6, z + rise - 0.1, 0.55), (face - 0.2, z + rise * 0.42, 0.8), ((yl + face) / 2, z + rise * 0.1, 1.0),
              (yl + 0.02, z + 0.03, 1.0)]
    else:
        ch = [(face + 0.4, z + 0.5, 0.8), ((yl + face) / 2, z + 0.12, 1.0), (yl + 0.02, z + 0.03, 1.0)]
    cv = [(x + s_ * (w / 2 + 0.05) * q, cy_, cz_) for cy_, cz_, q in ch for s_ in (-1, 0, 1)]
    cv = [(px, py, pz - (0.18 if i % 3 == 1 and i < len(cv) - 3 else 0.0)) for i, (px, py, pz) in enumerate(cv)]
    k.add(cv, [[3 * i + 3 + c, 3 * i + 4 + c, 3 * i + 1 + c, 3 * i + c] for i in range(len(ch) - 1) for c in (0, 1)], rk["wet"])
    if lod:
        return
    # fins: a cheek each side and a tooth between strands, rising back to the rim on the first leap
    edges = [x - hx - 0.1] + [e for sx, sw in L["strands"] for e in (sx - sw / 2, sx + sw / 2)] + [x + hx + 0.1]
    for i in range(0, len(edges), 2):
        x0, x1 = edges[i], edges[i + 1]
        cheek = i == 0 or i == len(edges) - 2
        if x1 - x0 < 0.12:
            continue
        if not cheek:                                # a tooth: a low stone on the lip's edge that parts the water
            zt = z + rng.uniform(0.3, 0.55)
            _fin(k, rk["mid"], rk["top"], x0, x1, yl, yl + rng.uniform(0.7, 1.1), z - 0.2, zt, zt * 0.4 + z * 0.6 + 0.1, rng)
            continue
        if cheek:                                    # a cheek is a buttress, wider than the gap it closes
            x0, x1 = (x0 - rng.uniform(0.5, 1.0), x1) if i == 0 else (x0, x1 + rng.uniform(0.5, 1.0))
        zf = z + (rng.uniform(0.45, 0.8) if cheek else rng.uniform(0.2, 0.4))
        zb = z + (rise + rng.uniform(0.0, 0.4) if first and rise > 0.4 else rng.uniform(0.6, 1.1)) * (1.0 if cheek else 0.7)
        _fin(k, rk["mid"], rk["top"], x0, x1, yl, yb - 0.3 if first else face + 0.8, z - 0.4, zf, max(zf, zb), rng)


def _scree(k, rk, W, D, f, skirt, drop, below, seed, lod, rough, apron):
    """The crag's foot: no smooth skirt. A talus apron banked against the sides and back, its outer edge in lobes,
    broken by spurs and boulders, falling away below the reference level so no straight edge shows."""
    rng = random.Random(seed * 13 + 3)
    y_front = f - 6.0
    path = [p for p in _outline(_chamfer(0, (y_front + D / 2) / 2, W / 2 + 0.5, (D / 2 - y_front) / 2, 6.0),
                                4.5 if lod == 0 else 12.0) if p[1] > f - 1.5]
    path.sort(key=lambda p: math.atan2(p[1] - (f - 1.5), p[0]))        # east side, round the back, west side
    cy_ = (y_front + D / 2) / 2
    n = len(path)
    lobes = [rng.uniform(0.6, 1.3) for _ in range(n // 3 + 2)]
    rows = ((0.0, None), (0.28, -0.12), (0.62, -0.55), (1.0, -1.0), (1.3, None))
    rib = [0.0] * n                                   # rock ribs running down the slope, gullies between
    i = rng.randint(1, 3)
    while i < n and lod == 0:
        rib[i] = rng.uniform(2.5, 6.0)
        i += rng.randint(2, 3)
    grid = []
    for i, (px, py) in enumerate(path):
        dx_, dy_ = px, py - cy_
        L = math.hypot(dx_ / (W / 2), dy_ / ((D / 2 - y_front) / 2)) or 1.0
        ox, oy = dx_ / L, dy_ / L
        nl = math.hypot(ox, oy) or 1.0
        ox, oy = ox / nl, oy / nl
        u = i / 3.0
        lobe = lobes[int(u)] + (lobes[int(u) + 1] - lobes[int(u)]) * (u - int(u))
        fade = max(0.0, min(1.0, (py - (f - 1.5)) / 5.0))
        col = []
        for t, dz in rows:
            out = t * skirt * lobe * (0.25 + 0.75 * fade) + (rng.uniform(-1.2, 1.2) if 0 < t < 1.3 else 0.0)
            if dz is None and t == 0.0:
                zz = (rng.uniform(2.5, 6.0) + rib[i]) * (0.4 + 0.6 * fade) * min(1.0, rough + 0.3)     # banked up the face
            elif dz is None:
                zz = -max(drop * 1.6, below * 0.7)
            else:
                zz = dz * drop + rng.uniform(-1.3, 1.3) + rib[i] * (1.0 - t) ** 1.5
            col.append((px + ox * (out - (1.2 if t == 0.0 else 0.0)), py + oy * (out - (1.2 if t == 0.0 else 0.0)), zz))
        grid.append(col)
    vs = [p for col in grid for p in col]
    m = len(rows)
    parts = {"mid": [], "base": [], "moss": []}
    for i in range(n - 1):
        for j in range(m - 1):
            a, b = i * m + j, (i + 1) * m + j
            r_ = rng.random()
            ridge = rib[i] > 0 or rib[i + 1] > 0
            key = "base" if j == m - 2 else ("mid" if (ridge and r_ < 0.8) else "moss" if r_ < 0.4 else "mid" if r_ < 0.7 else "base")
            parts[key].append([a, a + 1, b + 1, b])
    for key, fs in parts.items():
        if fs:
            k.add(vs, fs, rk[key])
    if lod:
        return []
    placed = []
    for i in range(n):
        for _ in range(2 if i % 3 == 0 else 1):
            j = rng.choice((0, 1, 1, 2))
            t = rng.uniform(0.15, 0.85)
            a, b = grid[i][j], grid[i][j + 1]
            px, py, pz = (a[q] + (b[q] - a[q]) * t for q in range(3))
            spur = rng.random() < 0.3 and j < 2
            r = rng.uniform(2.6, 4.4) if spur else rng.uniform(0.9, 2.2)
            h = r * (rng.uniform(1.3, 2.4) if spur else rng.uniform(0.7, 1.3))
            _boulder(k, rk["mid"], rk["top"], px, py, r, pz - 0.5 * r, pz + h, rng, n=7 if spur else 5)
            placed.append((px, py, pz + h))
    return placed


def build_crag(x, y, z, yaw=0.0, scale=1.0, group=None, width=90.0, height=28.0, depth=28.0, falls=6,
               roughness=1.0, seed=3, plateau=None, shoulder=0.72, below=26.0, facet=1.8, taper=0.05,
               fall_width=(2.0, 3.5), leaps=(2, 3), crown=None, palette="ivory", rock_palette="summit", water=None,
               pines=40, pine_seed=5, shoulder_towers="default", lip_lamps=12, skirt=24.0, skirt_drop=9.0, lod=0,
               strands=(2, 3), strata=2.9, rock_color=None, scree=True, shade="auto"):
    """The crag (see the module docstring). Front faces local -Y. Models rock, fall lips, plunge ledges and
    basins only. crown = (half width, y0, y1) of the castle's footprint (crag-local): that part of the summit is
    flat and ringed by rock clumps the castle grows out of."""
    if falls == "preview":
        falls, water = 6, "preview"
    pal = _pal(palette)
    rk = _rockmats(rock_palette, pal, strata, rock_color)
    rng = random.Random(seed)
    frng = random.Random(seed * 7919 + 1)   # falls, summit and searchlight pads: identical at every lod
    drng = random.Random(seed * 104729 + 5)  # dressing (fins, boulders): never shifts the anchors
    W, Hc, D = width, height, depth
    pw = plateau or 0.62 * W
    sp = facet if lod == 0 else facet * 3.2
    f = -D / 2
    dark = rk["base"] if lod == 0 else None
    beds = strata if (strata and lod == 0) else None
    rough_m = roughness * 1.15
    k = ak.Kit()
    sw = (W - pw) / 2 + 6.0
    sh = Hc * shoulder
    fs = f + 2.0
    sd = 0.8 * D
    x_in = pw / 2 - 6.0                      # inner edge of a shoulder
    lights = [(sx * (pw / 2 - 3.0), f + 3.5, Hc) for sx in (-1, 1)]
    lights += [(sx * (pw / 2 + 4.5), fs + 4.0, sh - 0.3 * (4.5 + 6.0)) for sx in (-1, 1)]
    cr = crown or (0.4 * pw, f + 1.0, D / 2 - 2.0)
    bumps = [frng.uniform(0.0, 1.0) for _ in range(64)]
    if shoulder_towers == "default":
        shoulder_towers = [(sx * (W / 2 - sw / 2), fs + 0.6 * sd) for sx in (-1, 1)]
    towers_ = [(tx, ty, sh - 0.3 * max(0.0, abs(tx) - x_in)) for tx, ty in (shoulder_towers or ())]

    def near_light(px, py):
        return any(math.hypot(px - lx, py - ly) < 3.2 for lx, ly, _lz in lights)

    def tower_pad(px, py):
        for tx, ty, tz in towers_:
            if math.hypot(px - tx, py - ty) < 4.0:
                return tz
        return None

    def top_massif(px, py):
        if abs(px) <= cr[0] + 1.0 and cr[1] - 1.0 <= py <= cr[2] + 1.0:
            return Hc
        if near_light(px, py):
            return Hc
        return Hc - (0.4 + 2.4 * bumps[int(abs(px * 7.3 + py * 3.1)) % 64]) * roughness

    def top_shoulder(px, py):
        zz = sh - 0.3 * max(0.0, abs(px) - x_in)
        if near_light(px, py):
            return sh - 0.3 * (4.5 + 6.0)
        tp = tower_pad(px, py)
        if tp is not None:
            return tp
        return zz - 1.6 * bumps[int(abs(px * 5.1 + py * 2.7)) % 64] * roughness

    # the massif, the summit (flat only under the castle), and two lower, outward-falling shoulders: bedded rock
    back_y = D / 2 - 3.0
    m_out = _outline(_chamfer(0, 0, pw / 2, D / 2, min(4.0, 0.1 * pw)), sp, back_y)
    _rock(k, rk["mid"], m_out, Hc, -below, rng, rough_m, taper, lod, dark=dark, topz=top_massif,
          capmat=rk["top"], beds=beds)
    s_outs = []
    for sx in (-1, 1):
        cx = sx * (W / 2 - sw / 2)
        so = _outline(_chamfer(cx, fs + sd / 2, sw / 2, sd / 2, min(5.0, 0.25 * sw)), sp, fs + sd - 3.0)
        s_outs.append(so)
        _rock(k, rk["mid"], so, sh, -below, rng, rough_m, taper, lod, dark=dark, topz=top_shoulder,
              capmat=rk["top"], beds=beds)
    # gold-domed watch towers on the shoulders
    for tx, ty, tz in towers_:
        _tower(k, pal, tx, ty, tz - 0.8, 1.7, 7.0 + 0.18 * Hc, roof="dome", lod=lod, seed=seed)
    # the castle grows out of the summit: rock clumps round its sides and back
    if lod == 0 and crown is not None:
        hx, y0, y1 = cr
        pts = []
        ny = max(2, int((y1 - y0) / 6.0))
        for sx in (-1, 1):
            pts += [(sx * (hx + 0.8), y0 + 3.0 + (y1 - y0 - 3.0) * (j + 0.5) / ny) for j in range(ny)]
        nx_ = max(2, int(2 * hx / 7.0))
        pts += [(-hx + 2 * hx * (j + 0.5) / nx_, y1 + 0.8) for j in range(nx_)]
        crng = random.Random(seed * 31 + 7)
        for px, py in pts:
            rr = crng.uniform(2.0, 3.6)
            _rock(k, rk["mid"], _hexo(px, py, rr, crng), Hc + crng.uniform(0.9, 2.6), Hc - 1.2, rng,
                  roughness * 0.5, 0.2, lod, strata=False, capmat=rk["top"])
    if os.environ.get("NK_CRAG_DEBUG"):
        print("CRAG tris: massif, shoulders, towers, crown", k.tris())
    # the falls: pairs over the front (a centre one when odd), each in 1..3 leaps down plunge ledges, each split
    # into strands that leave the lip through their own carved channel
    xs = []
    nside = falls // 2
    for i in range(nside):
        t = (i + 0.5) / nside
        xi = W * (0.13 + 0.31 * t) + frng.uniform(-1.2, 1.2)
        if abs(xi - pw / 2) < 2.5:
            xi = pw / 2 + (2.5 if xi > pw / 2 else -2.5)
        xs += [-xi, xi]
    if falls % 2:
        xs.append(0.0)
    wz = 0.45
    seqs = []
    reach = 0.0
    for fi, xi in enumerate(sorted(xs)):
        on_massif = abs(xi) < pw / 2
        top = Hc if on_massif else top_shoulder(xi, fs) + 0.0
        face = f if on_massif else fs
        w = frng.uniform(*fall_width) * (W / 90.0) ** 0.5
        lz = top - (frng.uniform(1.2, 2.6) if on_massif else frng.uniform(1.0, 2.0))
        nl = frng.randint(leaps[0], leaps[1]) if lz - wz > 7.0 else 1
        tot = lz - wz
        zl = [lz]
        if nl == 2:
            zl.append(wz + tot * frng.uniform(0.35, 0.6))
        elif nl >= 3:
            zl += [wz + tot * frng.uniform(0.6, 0.75), wz + tot * frng.uniform(0.22, 0.4)]
        ns = max(1, min(4, frng.randint(strands[0], strands[1]), int(w / 0.85))) if w >= 1.6 else 1
        gap = min(0.5, 0.16 * w) if ns > 1 else 0.0     # no strand under 0.5 m: the water runtime's narrowest fall
        cut = [frng.uniform(0.8, 1.2) for _ in range(ns)]
        fr = [c / sum(cut) for c in cut]
        seq = []
        dx = 0.0
        for j, zj in enumerate(zl):
            prot = 0.9 + _face_reach((top if beds else Hc) - zj, rough_m) + 0.6 * j + frng.uniform(-0.2, 0.4) \
                if beds else 1.4 + 1.1 * roughness + taper * (Hc - zj) + 0.9 * j + frng.uniform(-0.4, 0.7)
            if j:
                prot = max(prot, seq[-1]["prot"] + 1.6)
                dx += frng.uniform(-0.8, 0.8)
            wj = w * (1 + 0.18 * j)
            gj = gap * (1 + 0.18 * j)
            st, x0 = [], xi + dx - wj / 2
            for q in fr:
                sw_ = (wj - gj * (ns - 1)) * q
                st.append((x0 + sw_ / 2, sw_))
                x0 += sw_ + gj
            seq.append({"x": xi + dx, "z": zj, "w": wj, "prot": prot, "y": face - prot, "face": face, "j": j,
                        "strands": st, "rim": top})
        reach = max(reach, -seq[-1]["y"] + f + 0.3 + max(2.5, 0.35 * seq[-1]["w"] + 0.8))
        seqs.append(seq)
    apron = reach + 0.5 if seqs else 0.0
    if apron > 0:
        _rock(k, rk["mid"], _outline([(-W / 2, f - apron), (W / 2, f - apron), (W / 2, f + 4.0), (-W / 2, f + 4.0)],
                                    sp * 1.5, f - apron + 1.0, 1.6), 0.0, -below, rng, roughness * 0.7, 0.0, lod, strata=False,
              capmat=rk["top"], dark=dark, beds=beds and beds * 2.2)
    # the foot: scree, spurs and boulders round the sides and back (was a smooth sloping skirt)
    if skirt and skirt > 0:
        if scree:
            _scree(k, rk, W, D, f, skirt, skirt_drop, below, seed, lod, roughness, apron)
        else:
            _skirt_smooth(k, rk, W, D, f, skirt, skirt_drop, seed, lod)
        if lod == 0:   # broken blocks stepping down at the apron's two ends, where the old skirt met it in a straight line
            for sx in (-1, 1):
                for q in range(4):
                    r_ = drng.uniform(2.0, 3.6)
                    _boulder(k, rk["mid"], rk["top"], sx * (W / 2 + drng.uniform(0.5, 2.5)), f + 3.0 - (apron + 3.0) * (q + drng.uniform(0.2, 0.8)) / 4,
                             r_, -2.5 - 1.2 * q, drng.uniform(0.6, 3.2) - 0.8 * q, drng, n=6)
    if os.environ.get("NK_CRAG_DEBUG"):
        print("CRAG tris: rock + scree", k.tris())
    lips = []
    lamps = []
    mist = []
    firsts = [seq[0] for seq in seqs]
    per_lip = math.ceil(lip_lamps / len(firsts)) if (lip_lamps and firsts) else 0
    for fi, seq in enumerate(seqs):
        for j, L in enumerate(seq):
            hx = L["w"] / 2 + 0.8
            yl, face = L["y"], L["face"]
            _spout(k, rk, L, face, L["rim"], drng, lod, j == 0)
            if j == 0 and per_lip and len(lamps) < lip_lamps:   # lamps on the lip's cheeks
                for q in range(per_lip):
                    if len(lamps) >= lip_lamps:
                        break
                    sx = -1 if q % 2 == 0 else 1
                    lp = (L["x"] + sx * (hx + 0.3), yl + 0.6 + 0.9 * (q // 2), L["z"] + 1.1)
                    k.bulb(lp, 0.22, pal["lamp"])
                    lamps.append(lp)
            if j + 1 < len(seq):
                N = seq[j + 1]
                # plunge pool on the next ledge, between its lip and the face, under this leap
                pz = N["z"] + 0.06
                px0, px1 = N["x"] - N["w"] / 2 * 0.9, N["x"] + N["w"] / 2 * 0.9
                py0, py1 = N["y"] + 0.4, min(face + 0.5, L["y"] + 1.0)
                if water == "preview":
                    k.add([(px0, py0, pz), (px1, py0, pz), (px1, py1, pz), (px0, py1, pz)], [[0, 1, 2, 3]],
                          pal["water"])
                bz, bpos, brad = N["z"], (L["x"], L["y"] - 0.3), (N["w"] / 2, (py1 - py0) / 2)
            else:
                bry = max(2.5, 0.35 * L["w"] + 0.8)
                brx = 0.5 * L["w"] + 1.2
                by = yl - 0.3
                _basin(k, dict(pal, rock=rk["mid"], rock_top=rk["top"]), L["x"], by, 0.0, brx, 12 if lod == 0 else 6,
                       lod, 1.0, bry / brx, pool=water == "preview", rng=drng)
                if lod == 0:   # broken rock round the plunge pool and talus banked against the face beside the fall
                    for sx in (-1, 1):
                        r_ = drng.uniform(0.7, 1.3)
                        _boulder(k, rk["mid"], rk["top"], L["x"] + sx * (brx + r_ * 0.8), by + drng.uniform(-0.6, 1.2), r_,
                                 -0.3, drng.uniform(0.7, 1.9), drng, n=5)
                        r_ = drng.uniform(1.6, 2.6)
                        _boulder(k, rk["mid"], rk["base"], L["x"] + sx * (hx + 1.6 + r_), face - 0.4, r_, -0.5,
                                 drng.uniform(2.2, 4.8), drng, n=6, lean=0.1)
                bz, bpos, brad = wz, (L["x"], by), (brx, bry)
                mist.append((L["x"], by, wz + 0.6))
            lips.append({"fall": fi, "leap": j, "x": L["x"], "y": yl, "z": L["z"], "w": L["w"], "bz": bz,
                         "bpos": bpos, "brad": brad, "strands": L["strands"]})

    def tone(mat, p):   # the rock darkens toward its foot (wet, in the mist) and where it runs under the reference level
        if "rock" not in mat:
            return 1.0
        t = max(0.0, min(1.0, (p.z + 3.0) / 12.0))
        return 0.55 + 0.45 * t * t * (3 - 2 * t)
    if os.environ.get("NK_CRAG_DEBUG"):
        print("CRAG tris: all but pines", k.tris())
    tris, Wm = _flush(k, x, y, z, yaw, scale, group, shade, tone, dist=6.0)
    s = scale
    # pines on the summit rim, the shoulders, and the foothills (asset_garden's crag pine if it exists)
    pine_pts = []
    shade_on = (group == "sky") if shade == "auto" else bool(shade)
    before = {key: len(b["v"]) for key, b in nk._buckets.items()} if (pines and shade_on) else None
    if pines:
        prng = random.Random(pine_seed)
        cand = []
        for (px, py) in m_out:
            if not (abs(px) <= cr[0] + 2.5 and cr[1] - 2.5 <= py <= cr[2] + 2.5) and not near_light(px, py):
                cand.append((px * 0.94, py * 0.9, top_massif(px, py) - 0.5, 1.0))
        for so in s_outs:
            cx_ = sum(p[0] for p in so) / len(so)
            cy_ = sum(p[1] for p in so) / len(so)
            for (px, py) in so:
                qx, qy = cx_ + (px - cx_) * 0.8, cy_ + (py - cy_) * 0.8
                if not near_light(qx, qy) and tower_pad(qx, qy) is None:
                    cand.append((qx, qy, top_shoulder(px, py) - 0.5, 1.2))
        if skirt:
            for t in range(24):
                a = t / 24 * PI
                cand.append(((W / 2 + skirt * 0.35) * math.cos(a), max(f + 2, (D / 2 + skirt * 0.35) * math.sin(a)),
                             -0.25 * skirt_drop, 1.6))
        prng.shuffle(cand)
        n_p = pines
        pine_pts = cand[:n_p]
        try:
            import asset_garden as AG
        except ImportError:
            AG = None
        for i, (px, py, pz, hs) in enumerate(pine_pts):
            h = prng.uniform(5.0, 9.0) * hs
            wpos = ak.to_world(Wm, (px, py, pz))
            if AG is not None:
                r_ = AG.pine(wpos[0], wpos[1], wpos[2], prng.uniform(0, TAU), scale, group, palette="court",
                             seed=pine_seed * 100 + i, lod=1, height=h, style="crag",
                             windswept=0.4, wind_dir=prng.uniform(0, TAU))
                tris += r_.get("tris", 0)
            else:
                kp = ak.Kit()
                kp.cyl((0, 0, 0), 0.18, h * 0.5, "wood_dark", seg=4)
                for j in range(3):
                    kp.cyl((0, 0, h * (0.3 + 0.22 * j)), h * (0.22 - 0.05 * j), h * 0.3, "leaf", seg=6, r2=0.0)
                t_, _w = kp.flush(wpos[0], wpos[1], wpos[2], 0.0, scale, group)
                tris += t_
    if before is not None:   # the pines come from asset_garden: neutral white, so nothing folds a tint into them
        for key in list(nk._buckets):
            b = nk._buckets[key]
            n0 = before.get(key, 0)
            if key[0] != group or len(b["v"]) <= n0:
                continue
            if not isinstance(b, _Authored):
                b = nk._buckets[key] = _Authored(b)
            c = list(b.get("c") or [])
            c += [(1.0, 1.0, 1.0, 1.0)] * (n0 - len(c))
            b["c"] = c[:n0] + [(1.0, 1.0, 1.0, 1.0)] * (len(b["v"]) - n0)
    out_lips = []
    falls_out = {}
    for L in lips:
        st = [{"pos": ak.to_world(Wm, (sx, L["y"], L["z"])), "width": round(sw_ * s, 2)} for sx, sw_ in L["strands"]]
        out_lips.append({"fall": L["fall"], "leap": L["leap"], "pos": ak.to_world(Wm, (L["x"], L["y"], L["z"])),
                         "width": round(L["w"] * s, 2), "drop": round((L["z"] - L["bz"]) * s, 2),
                         "yaw": ak.yaw_world(0.0, yaw), "basin": ak.to_world(Wm, (L["bpos"][0], L["bpos"][1], L["bz"])),
                         "basin_r": (round(L["brad"][0] * s, 2), round(L["brad"][1] * s, 2)),
                         "strands": st, "style": FALL_STYLE["style"], "tint": FALL_STYLE["tint"]})
        falls_out.setdefault(L["fall"], []).append(L)
    # one ready nk.waterfall() call per strand: from its channel in the first lip to the last pool, striking the ledges
    marks = []
    for fi, seq in sorted(falls_out.items()):
        seq.sort(key=lambda l_: l_["leap"])
        top_, last = seq[0], seq[-1]
        for si, (sx, sw_) in enumerate(top_["strands"]):
            a = ak.to_world(Wm, (sx - sw_ / 2, top_["y"], top_["z"]))
            b = ak.to_world(Wm, (sx + sw_ / 2, top_["y"], top_["z"]))
            marks.append(dict(top=(a, b), drop=round((top_["z"] - last["bz"]) * s, 2), yaw=ak.yaw_world(0.0, yaw),
                              leaps=[round((top_["z"] - l_["z"]) * s, 2) for l_ in seq[1:]] or None,
                              id=f"crag_fall_{fi}_{si}", seed=seed * 100 + fi * 10 + si, **FALL_STYLE))
    return {"footprint": (W * s, (D + apron) * s), "top": z + Hc * s, "tris": tris,
            "plateau": {"centre": ak.to_world(Wm, (0, 0, Hc)), "width": pw * s, "depth": D * s,
                        "front": ak.to_world(Wm, (0, f, Hc))},
            "lips": out_lips, "searchlights": [ak.to_world(Wm, p) for p in lights],
            "apron_front": ak.to_world(Wm, (0, f - apron, 0.0)), "back": ak.to_world(Wm, (0, D / 2, 0.0)),
            "shoulder_towers": [ak.to_world(Wm, (tx, ty, tz)) for tx, ty, tz in towers_],
            "lip_lamps": [ak.to_world(Wm, p) for p in lamps],
            "pines": [ak.to_world(Wm, (px, py, pz)) for px, py, pz, _h in pine_pts],
            "falls": marks, "mist": [ak.to_world(Wm, p) for p in mist],
            "materials": dict(rk)}


# what docs/water/AUTHORING.md gives white, moonlit falls: the `lilac` style, tinted to the sheet's blue-white,
# fanning and thinning as it drops so it ends in ropes and mist
FALL_STYLE = dict(style="lilac", tint="#eef6ff", spread=0.5, amount=0.7, mist=1.5)


def mark_falls(crag, pools=True, **over):
    """Write the crag's water marks (the one thing here that adds marks: call it or do not). One WATERFALL per
    strand from crag["falls"] (white `lilac` water, leaps at the ledges, plunge mist) and, with pools=True, one
    WATER sheet per plunge pool. crag = build_crag()'s result or build_summit()'s; over = nk.waterfall arguments
    that replace the defaults (style=, tint=, amount=, mist=, spread=)."""
    c = crag.get("crag", crag)
    for m in c["falls"]:
        kw = dict(m, **over)
        nk.waterfall(kw.pop("top"), kw.pop("drop"), **kw)
    if pools:
        for i, lip in enumerate(c["lips"]):
            bx, by, bz = lip["basin"]
            rx, ry = lip["basin_r"]
            nk.water([(bx + (rx - 0.6) * math.cos(a / 12 * TAU), by + (ry - 0.6) * math.sin(a / 12 * TAU))
                      for a in range(12)], bz, mesh=False, id=f"crag_pool_{i}")
    return len(c["falls"])


def _skirt_smooth(k, rk, W, D, f, skirt, skirt_drop, seed, lod):
    """The old foothills (scree=False): one smooth skirt sloping down and away round the sides and back."""
    y_front = f - 6.0
    ring = _outline(_chamfer(0, (y_front + D / 2) / 2, W / 2 + 0.5, (D / 2 - y_front) / 2, 6.0),
                    6.0 if lod == 0 else 14.0)
    cy_ = (y_front + D / 2) / 2
    hrng = random.Random(seed * 13 + 3)
    rings = []
    for t, dz in ((0.0, 0.4), (0.45, -0.35), (1.0, -1.0)):
        rr = []
        for px, py in ring:
            dx_, dy_ = px, py - cy_
            L = math.hypot(dx_ / (W / 2), dy_ / ((D / 2 - y_front) / 2)) or 1.0
            ox, oy = dx_ / L, dy_ / L
            nl = math.hypot(ox, oy) or 1.0
            out = t * skirt * (1.0 if py > f - 2.0 else max(0.0, (py - (f - 6.0)) / 4.0))
            zz = dz * skirt_drop + (hrng.uniform(-0.8, 0.8) if 0 < t < 1 else 0.0)
            rr.append((px + ox / nl * out, py + oy / nl * out, zz))
        rings.append(rr)
    n = len(ring)
    vs = [p for r_ in rings for p in r_]
    fs_ = []
    for j in range(2):
        a, b = j * n, (j + 1) * n
        fs_ += [[b + i, b + (i + 1) % n, a + (i + 1) % n, a + i] for i in range(n)
                if ring[i][1] > f - 1.5 and ring[(i + 1) % n][1] > f - 1.5]   # sides and back only
    k.add(vs, [[q[0], q[3], q[2], q[1]] for q in fs_], rk["moss"])


def _basin(k, pal, x, y, z, r, seg, lod, sx=1.0, sy=1.0, pool=True, rng=None):
    """A plunge pool's rim: a ring of broken rock (irregular when rng is given), bowl inside."""
    prof = [(r + 0.4, -0.3), (r + 0.5, 0.5), (r, 1.0), (r - 0.7, 0.9), (r - 0.8, 0.3)] if lod == 0 else \
        [(r + 0.4, -0.3), (r, 1.0), (r - 0.8, 0.3)]
    jr = [(rng.uniform(0.86, 1.2), rng.uniform(-0.3, 0.25)) if (rng and lod == 0) else (1.0, 0.0) for _ in range(seg)]
    rings = [[(x + (rr * (jr[i][0] if q < 3 else 1.0)) * math.cos(i / seg * TAU) * sx,
               y + (rr * (jr[i][0] if q < 3 else 1.0)) * math.sin(i / seg * TAU) * sy,
               z + dz + (jr[i][1] if 0 < q < 3 else 0.0)) for i in range(seg)]
             for q, (rr, dz) in enumerate(prof)]
    vs = [p for ring in rings for p in ring]
    fs, ft = [], []
    for j in range(len(rings) - 1):
        a, b = j * seg, (j + 1) * seg
        (ft if (lod == 0 and j == 1 and pal.get("rock_top")) else fs).extend(
            [[a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i] for i in range(seg)])
    k.add(vs, fs, pal["rock"])
    if ft:
        k.add(vs, ft, pal["rock_top"])
    if not pool:
        return
    k.add([(x + (r - 0.6) * math.cos(i / seg * TAU) * sx, y + (r - 0.6) * math.sin(i / seg * TAU) * sy, z + 0.45)
           for i in range(seg)], [list(range(seg))], pal["water"])


# ------------------------------------------------------------------ both together
def build_summit(x, y, z, yaw=0.0, scale=1.0, group=None, crag=None, castle=None, lod=0):
    """Crag at (x, y, z) (z = reference level, the Court's +24) and the castle growing out of its summit, the
    foot of its lower stair 1 m behind the plateau's front edge. crag / castle = dicts of their parameters."""
    cp = dict(crag or {})
    kp = dict(castle or {})
    cp.setdefault("lod", lod)
    kp.setdefault("lod", lod)
    Lo = layout(**kp)
    D = cp.get("depth", 28.0)
    ly = -D / 2 + 1.0 + Lo["front"]
    cp.setdefault("crown", (Lo["side"], ly - Lo["front"], ly + Lo["back"]))
    c = build_crag(x, y, z, yaw, scale, group, **cp)
    s, cy, sy = scale, math.cos(yaw), math.sin(yaw)
    px, py = x - sy * ly * s, y + cy * ly * s
    k = build(px, py, c["top"], yaw, scale, group, **kp)
    return {"crag": c, "castle": k, "castle_pos": (round(px, 3), round(py, 3), round(c["top"], 3))}


# ------------------------------------------------------------------ preview
def _show_shade():
    """Preview only: make Blender show the vertex colours (the game multiplies them in, or reads them as the bake)."""
    import bpy
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.data.materials:
            continue
        me = ob.data
        if not me.color_attributes:
            at = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
            at.data.foreach_set("color", [1.0] * (4 * len(me.vertices)))
        m = me.materials[0]
        if m is None or not m.use_nodes or m.get("nk_shade"):
            continue
        m["nk_shade"] = True
        bs = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or bs.inputs["Base Color"].is_linked:
            continue
        at = m.node_tree.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "Color"
        mx = m.node_tree.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs[0].default_value = 1.0
        mx.inputs[6].default_value = bs.inputs["Base Color"].default_value
        m.node_tree.links.new(at.outputs["Color"], mx.inputs[7])
        m.node_tree.links.new(mx.outputs[2], bs.inputs["Base Color"])


def _stand_in_water(crag, mist=True):
    """Preview only: white strands from each channel to its pool and pale mist at the foot, standing in for what
    the water runtime draws from mark_falls()."""
    fall = nk.mat_def("preview_fall_white", "#eef6ff", 0.3, 0.0, "#dfeaff", 0.9, 0.8)
    fog = nk.mat_def("preview_mist", "#e8eaff", 1.0, 0.0, "#cfd6ff", 0.5, 0.22)
    rng = random.Random(4)
    for m in crag["falls"]:
        (ax, ay, az), (bx, by, bz) = m["top"]
        zs = [0.0] + list(m["leaps"] or []) + [m["drop"]]
        for i in range(len(zs) - 1):
            z0, z1 = az - zs[i], az - zs[i + 1]
            g = 0.25 * i + 0.12 * (z0 - z1) ** 0.5
            y0 = ay - 0.15 - (0.9 * i if i else 0.0)
            nk.add([(ax - 0.1 * i, y0, z0), (bx + 0.1 * i, y0, z0), (bx + g, y0 - 0.5 - 0.06 * (z0 - z1), z1),
                    (ax - g, y0 - 0.5 - 0.06 * (z0 - z1), z1)][::-1], [[0, 1, 2, 3]], fall)
    if mist:
        for (mx, my, mz) in crag["mist"]:
            for _ in range(3):
                r = rng.uniform(1.6, 3.0)
                cx, cy, cz = mx + rng.uniform(-1.5, 1.5), my - rng.uniform(0.0, 1.5), mz + rng.uniform(0.2, 1.6)
                vs = [(cx + r * math.cos(a / 8 * TAU), cy, cz + 0.6 * r * math.sin(a / 8 * TAU)) for a in range(8)]
                nk.add(vs[::-1], [list(range(8))], fog)


COURT = dict(x=0.0, y=130.0, z=24.0)      # where the Court should put it: apron front at y 104.65, back at 144


def _preview(outdir):
    import bpy
    os.makedirs(outdir, exist_ok=True)
    nk.reset()
    stats = {}
    # 1. the default summit where the Court will place it, plus its lod 1 twin 400 m east
    g = build_summit(COURT["x"], COURT["y"], COURT["z"], group="sky", crag=dict(water="preview"))
    g1 = build_summit(COURT["x"] + 400, COURT["y"], COURT["z"], group="sky", lod=1, crag=dict(water="preview"))
    stats["lod0"] = (g["crag"]["tris"], g["castle"]["tris"], g["castle"]["windows"])
    stats["lod1"] = (g1["crag"]["tris"], g1["castle"]["tris"], g1["castle"]["windows"])
    # 2. four parameter sets side by side, 300 m west and beyond
    variants = [
        ("default", {}, {}),
        ("small rose, 6 towers, domes", dict(width=60, height=14, falls=4, roughness=0.6, seed=5),
         dict(width=34, height=36, towers=6, roof_style="dome", palette="rose", seed=2, banners=2)),
        ("wide moon, 16 towers, squat", dict(width=120, height=24, falls=8, roughness=1.8, seed=8, depth=40),
         dict(width=70, height=40, depth=30, towers=16, spire_pitch=2.0, palette="moon", window_rows=5,
              banners=8)),
        ("tall gothic needles", dict(width=70, height=30, falls=2, roughness=2.4, seed=11, shoulder=0.5),
         dict(width=40, height=62, towers=10, spire_pitch=4.8, palette="gothic", seed=9, pennants=12)),
    ]
    vx = []
    for i, (name, cp, kp) in enumerate(variants):
        vxi = -400 - i * 220
        r = build_summit(vxi, 0, 0, group="sky", crag=dict(cp, water="preview"), castle=kp)
        stats[name] = (r["crag"]["tris"], r["castle"]["tris"], r["castle"]["windows"])
        vx.append((vxi, name, r))
    # preview only: white strands and mist, standing in for what the water runtime draws from mark_falls()
    for res in [g, g1] + [r for _x, _n, r in vx]:
        _stand_in_water(res["crag"])
    ak.dusk_scene(ground=3000, ground_z=0.0, res=(1280, 720))
    _show_shade()
    sc = bpy.context.scene
    # floodlights: a warm low "sun" from the south stands in for the park's searchlights and floods
    flood = bpy.data.objects.new("flood", bpy.data.lights.new("flood", "SUN"))
    flood.data.energy, flood.data.color = 1.6, (1.0, 0.85, 0.65)
    flood.rotation_euler = (math.radians(70), 0, math.radians(10))
    sc.collection.objects.link(flood)
    cx, cy, cz = g["castle_pos"]
    out = []
    P = lambda n: os.path.join(outdir, n)
    out.append(ak.shot(P("castle_front.png"), (cx, cy - 120, cz + 12), (cx, cy, cz + 14), lens=40))
    out.append(ak.shot(P("castle_threequarter.png"), (cx + 80, cy - 95, cz + 25), (cx, cy - 5, cz + 8), lens=35))
    out.append(ak.ortho_top(P("castle_top.png"), (cx, cy - 12, 0), 110, height=200))
    out.append(ak.shot(P("castle_entrance.png"), (0, -95, 1.7), (0, cy, cz + 15), lens=50))
    out.append(ak.shot(P("castle_court_terrace.png"), (0, 76, 19.7), (0, cy, cz + 14), lens=24))
    out.append(ak.shot(P("castle_front_close.png"), (cx, cy - 45, cz + 2), (cx, cy, cz + 16), lens=24))
    out.append(ak.shot(P("castle_sheet_view.png"), (cx, cy - 115, cz + 43), (cx, cy - 8, cz - 10), lens=45))
    out.append(ak.shot(P("crag_falls_close.png"), (cx - 6, cy - 52, 40), (cx - 26, cy - 12, 38), lens=35))
    out.append(ak.shot(P("crag_foot_east.png"), (cx + 110, cy - 70, 50), (cx + 30, cy - 2, 34), lens=35))
    out.append(ak.shot(P("crag_foot_back.png"), (cx - 95, cy + 60, 60), (cx, cy + 5, 30), lens=35))
    out.append(ak.shot(P("castle_lod1_front.png"), (cx + 400, cy - 120, cz + 12), (cx + 400, cy, cz + 14), lens=40))
    out.append(ak.shot(P("castle_lod1_120m.png"), (cx + 400, cy - 120, cz - 10), (cx + 400, cy - 10, cz - 6), lens=35))
    out.append(ak.shot(P("castle_lod1_entrance.png"), (400, -95, 1.7), (400, cy, cz + 15), lens=50))
    tiles = []
    for vxi, name, r in vx:
        px, py, pz = r["castle_pos"]
        tiles.append((ak.shot(P(f"castle_var_{len(tiles)}.png"), (px + 55, py - 150, pz + 10),
                              (px, py, pz + 8), lens=32), name))
    ak.montage(tiles, P("castle_sheet.png"), 2, tile="960x540")
    for k_, v in stats.items():
        print(f"CASTLE {k_}: crag {v[0]} tris, castle {v[1]} tris, {v[2]} windows")
    print("CASTLE anchors", g["crag"]["lips"], g["crag"]["searchlights"], g["castle_pos"])


if __name__ == "__main__":
    d = ak.preview_dir(sys.argv)
    if d:
        _preview(d)
