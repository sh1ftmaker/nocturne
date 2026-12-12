"""asset_gate: the park's parametric GATE FAMILY (main gatehouse frontispiece + the nine gates between lands).

    import asset_gate
    g = asset_gate.build(0, -100.75, 0, 0.0, style="main", depth=6.5)              # hub gatehouse, both faces
    g = asset_gate.build(-34, 4, 4, -math.pi / 2, style="hub", style_b="hexwood")    # a two-faced land gate
    asset_gate.register(g)          # optional: colliders, occluders, lights (the land decides)

Placement (nk convention, see asset_common): (x, y, z) = centre of the portal floor on the border line; yaw 0 =
FACE A looks SOUTH (-Y), facing vector (sin yaw, -cos yaw); FACE B looks the other way (yaw + pi). A guest who
walks through from face A to face B walks along (-sin yaw, cos yaw). Local +X is the viewer's right when looking at
face A. Geometry goes only through nk (adds no colliders, marks or lights unless register()/lights=True).

Two-faced: `style` dresses face A, `style_b` face B (default: the same). The wall body, towers and roofs are split
down the middle, so each half wears its own land's stone, trim, arch form, parapet, crest, door glow, banners and
lanterns. Shared structure (sizes, flank kind, roof kind, door count, portcullis, stubs) comes from `style`.

PARAMETERS (all metres; None = derived from the style preset and the portal)
  style, style_b   "main" | "hub" | "court" | "hexwood" | "circuit" | "lagoon" | "revue"      (STYLES below)
  portal_w         clear portal width, >= 3.0 (mascot clearance). Default 7 (main), else 7; use park PORTALS width
  portal_h         height to the arch apex/lintel, >= 3.2; auto-raised until a 3.0 x 3.2 m box (3.4 under tracery or
                   a raised portcullis) fits. Default 9.0 main, else 2.0 + 0.85 * portal_w
  width            frontispiece width between the flanks, 6..40. Default from portal + side doors (17 for main)
  height           wall-top height (coping; parapet sits above), portal_h + 1.5 .. 30. Default portal_h + 2.0
  depth            wall thickness 0.6..12 (1.2 frontispiece; 6.5 = a gatehouse with a vaulted passage)
  arch, arch_b     "pointed" | "round" | "horseshoe" | "flat" per face; point = 1.0..1.8 (pointed rise / half width)
  orders           0..4 stepped archivolt rings round the portal (gold-edged)
  flank            "round" | "drum" | "square" | "none";  flank_r 0.8..4.5;  flank_h (>= height) default height + 3.5
  roof             "cone" | "witch" | "dome" | "pyramid" | "flat" | "crenel";  roof_h 0..12 (default 2.4 * flank_r)
  tower_style      None | "a" | "b" | a style name: whose towers the flanks are. None = auto: a two-faced gate with
                   ONE court face has the Court's towers (both halves: ribbed gilt dome with finial, and above the
                   rim wall-walk height `stub_h` an ivory ashlar drum with the crenel ring and gilt merlon caps; below
                   it each face keeps its own stone); every other gate is as "a". "a" = the old behaviour (roof kind
                   from `style`, each half in its own face's materials). Sizes, positions, colliders, anchors and
                   the returned height never depend on it.
  tracery          0..4 density of the gold tracery hung in the portal head and the blind tracery on the wall
  crest, crest_b   "moon" | "crown" | "hat" | "bolt" | "anchor" | "mask" | "star" | None;  crest_r 0.4..1.6
  gable            0..6 height of the ogee gable (crocketed hood) above the wall top; 0 = a crest pediment
  side_doors       0..3 glowing doors each side;  door_w 1.2..3.5;  door_h >= 2.2 (default 0.5 * portal_h)
  banners          True -> banner brackets (anchors returned);  lanterns  True -> lantern brackets (anchors)
  sign             True -> keep a sign board zone over the portal (its rectangle is returned); sign_w, sign_h
  portcullis       "open" | "raised" | "down" (down blocks the portal: a collider is returned)
  stub, stub_l, stub_r   wall stub each side (0..40) to meet the rim wall;  stub_h 2..12 (rim 6), stub_t 0.4..1.5
  dress            True -> also hang banners and lanterns in the brackets (preview / quick use)
  lights           True -> nk.light at the suggested light anchors
  gilt, stone, trim, roof   '#rrggbb' colour overrides of the style's gold, wall stone, moulding stone and roof
                   (roof takes a kind OR a colour; roof_color too). gilt_b, stone_b, trim_b, roof_b for face B
                   (default = face A's). Defaults per style: STYLES
  seed             int: crooked stones, leaning towers, witch-hat bend, plank jitter.   lod 0 | 1 | 2
Every dimension inside is derived from these: wider gates get more merlons, rings, planks and bulbs, not stretched.

RETURNS (world coordinates; yaw in nk convention)
  footprint [4 (x, y)], height, tris, params (resolved), facing {a: yaw, b: yaw}
  portal {a: [(x,y,z)..] outline on face A, b: .., width, height, spring, clear: (3.0, 3.2)}
  apron {a: [4 (x, y)], b: [...]}  flat 4 m apron each side;  passage [4 (x, y)] the floor through the gate
  colliders [{type: box, cx, cy, sx, sy, yaw, z0, z1} | {type: circle, cx, cy, r, z0, z1}]  piers, towers, stubs,
            closed portcullis
  occluders [{a: (x, y), b: (x, y), z0, z1}] inside the solid wall, towers and stubs (never across the portal)
  banners [{face, pos (top centre), yaw, w, h}];  lanterns [{face, pos (hang point), yaw}]
  sign {a: {pos, yaw, w, h}, b: ...} or None;  crest {a: (x,y,z), b: ...};  lights [{pos, color, intensity, radius}]

Standalone preview: blender -b --factory-startup -P blender/scripts/asset_gate.py -- --preview <dir>
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import park  # noqa: E402
import asset_common as A  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.geometry import tessellate_polygon  # noqa: E402

PI, TAU = math.pi, math.tau
# docs/maps/README.md "One scale": mascots 2.45 m need 3 m clear width and 3.2 m clear height
CLEAR_W, CLEAR_H = getattr(park, "MASCOT_CLEAR", (3.0, 3.2))
HANG_CLEAR = CLEAR_H + 0.2          # nothing hangs lower than this over the clear box (tracery, portcullis)

# ---------------------------------------------------------------- materials
GILT = nk.mat_def("gate_gilt", "#e3ad55", 0.28, 1.0, "#7a4a14", 0.55)   # warm metallic gold (self-lit < 1.5: no bloom)
ASHLAR = nk.mat_def("gate_ashlar", "#eadcc6", 0.62, 0.0)
ASHLAR_SH = nk.mat_def("gate_ashlar_shade", "#d2c0a8", 0.66, 0.0)
LAPIS = nk.mat_def("gate_lapis", "#1d2a6e", 0.35, 0.2)
SAND = nk.mat_def("gate_sandstone", "#d8b48a", 0.6, 0.0)
SAND_DK = nk.mat_def("gate_sandstone_dark", "#b08a64", 0.62, 0.0)
MARBLE_W = nk.mat_def("gate_marble_warm", "#e2d6c8", 0.3, 0.0)
CROOK = nk.mat_def("gate_crookstone", "#4d4456", 0.88, 0.0)
CROOK_DK = nk.mat_def("gate_crookstone_dark", "#2f2836", 0.9, 0.0)
WITCH = nk.mat_def("gate_witchlight_glow", "#9dff7a", 0.4, 0.0, "#3dff4a", 4.0)
WITCH_LANTERN = nk.mat_def("gate_lantern_witch", "#9dff7a", 0.4, 0.0, "#3dff4a", 7.0)
PUMPKIN = nk.mat_def("gate_window_pumpkin", "#ffa040", 0.4, 0.0, "#ff7a1a", 3.0)
STEEL = nk.mat_def("gate_steel", "#5a5d70", 0.35, 0.75)
STEEL_DK = nk.mat_def("gate_steel_dark", "#2a2c3a", 0.4, 0.7)
TIMBER = nk.mat_def("gate_timber", "#8a6a50", 0.9, 0.0)
TIMBER_DK = nk.mat_def("gate_timber_dark", "#4a3427", 0.88, 0.0)
ROPE = nk.mat_def("gate_rope", "#c9a877", 0.95, 0.0)
BRASS = nk.mat_def("gate_brass", "#c09048", 0.35, 0.85)
TURQ = nk.mat_def("gate_turquoise_glow", "#7ff6ea", 0.4, 0.0, "#22e3d0", 3.0)
CRIMSON = nk.mat_def("gate_crimson", "#9a1d33", 0.5, 0.0)
CRIMSON_DK = nk.mat_def("gate_crimson_dark", "#5c0f1f", 0.55, 0.0)
AMBER = nk.mat_def("gate_amber_glow", "#ffd08a", 0.4, 0.0, "#ffa63a", 3.2)
WHITEGOLD = nk.mat_def("gate_whitegold_glow", "#fff1cc", 0.4, 0.0, "#ffd27a", 3.0)
WARMWHITE = nk.mat_def("gate_warmwhite_glow", "#fff6e0", 0.4, 0.0, "#ffe2a8", 3.6)
MAGENTA = nk.mat_def("gate_magenta_glow", "#ff7ad0", 0.4, 0.0, "#ff2ea8", 3.0)
LAMP = nk.mat_def("gate_lantern", "#ffe0a0", 0.3, 0.0, "#ffb050", 7.0)
GOLD_CLOTH = nk.mat_def("gate_cloth_gold", "#e0aa3e", 0.7, 0.3)
# the Court's stone: ivory ashlar, by names the material library places (docs/materials/AUTHORING.md); the colours
# here are only what Blender previews show
COURT_ASHLAR = nk.mat_def("ashlar_court", "#ece0cc", 0.7, 0.0)
COURT_DRESS = nk.mat_def("ashlar_court__s40", "#e2d4bc", 0.7, 0.0)          # mouldings: the same ivory, finer courses
DOME_GILT = nk.mat_def("gilt", "#e8b84a", 0.3, 0.8, "#8a5a14", 0.6)           # dome gores; the ribs are the brighter gate_gilt

# ---------------------------------------------------------------- style presets
_BASE = dict(
    wall=ASHLAR, dress=ASHLAR_SH, soffit=ASHLAR_SH, trim=GILT, roof="roof_blue", roof_trim=GILT, glow=AMBER,
    lamp=LAMP, cloth="velvet_red", crest_mat=GILT, crest_back=LAPIS, window="window_warm", grille=GILT,
    arch="pointed", point=1.2, orders=2, flank="round", roof_kind="cone", parapet="battlement", merlon_cap=None,
    tracery=2, crest="moon", gable=0.0, buttress=False, voussoirs=False, keystone=False, bulbs=False, neon=None,
    timber=False, lean=0.0, portcullis="open", lantern="gothic", gallery=False, crenel_ring=False,
    ribs=8, sunburst=False, color="#ffc477",
)
STYLES = {
    # the showpiece: gilded gothic, pale ashlar, pointed portal with three gold orders, tracery, ogee gable
    "main": dict(orders=3, tracery=3, gable=3.2, buttress=True, parapet="pierced", sunburst=True, gallery=True,
                 point=1.3, color="#ffb86a"),
    # warm sandstone and gold, round arch with voussoirs, terracotta cones, amber
    "hub": dict(wall=SAND, dress=SAND_DK, soffit=SAND_DK, roof="roof_red", arch="round", orders=1, voussoirs=True,
                keystone=True, tracery=1, merlon_cap="marble", color="#ffb86a"),
    # ivory ashlar, battlements with gold caps, round arch, gold keystone, drum towers with ribbed gilt domes, crimson
    "court": dict(wall=COURT_ASHLAR, dress=COURT_DRESS, soffit=COURT_DRESS, roof=GILT, roof_trim=GILT, arch="round",
                  orders=2, voussoirs=True, keystone=True, tracery=2, crest="crown", flank="drum", roof_kind="dome",
                  crenel_ring=True, merlon_cap=GILT, glow=WHITEGOLD, crest_back=CRIMSON, color="#ffe2a0"),
    # black iron and crooked stone, witch-light: steep pointed arch, leaning towers with bent witch hats
    "hexwood": dict(wall=CROOK, dress=CROOK_DK, soffit=CROOK_DK, trim="iron", roof="roof_purple", roof_trim="iron",
                    glow=WITCH, lamp=WITCH_LANTERN, crest_mat=WITCH, crest_back="iron", window=PUMPKIN.__str__(),
                    grille="iron", arch="pointed", point=1.55, orders=1, voussoirs=True, tracery=2, crest="hat",
                    roof_kind="witch", parapet="spikes", lean=0.035, portcullis="raised", lantern="witch",
                    cloth="velvet_purple", ribs=0, color="#7dff6a"),
    # steel and neon coil: horseshoe arch wrapped in a neon helix, square steel piers with masts
    "circuit": dict(wall=STEEL, dress=STEEL_DK, soffit=STEEL_DK, trim="chrome", roof=STEEL_DK, roof_trim="neon_cyan",
                    glow=MAGENTA, lamp="neon_cyan", crest_mat="neon_cyan", crest_back=STEEL_DK, window="neon_violet",
                    grille="neon_pink", arch="horseshoe", orders=1, tracery=0, crest="bolt", flank="square",
                    roof_kind="flat", parapet="neon", neon=("neon_pink", "neon_cyan"), lantern="neon",
                    cloth="steel_pink", ribs=0, color="#ff4fb4"),
    # weathered timber and rope, ship's lantern: flat lintel, plank faces, rope-bound posts, brass anchor
    "lagoon": dict(wall=TIMBER, dress=TIMBER_DK, soffit=TIMBER_DK, trim=BRASS, roof="roof_red", roof_trim=ROPE,
                   glow=TURQ, crest_mat=BRASS, crest_back=TIMBER_DK, grille=ROPE, arch="flat", orders=0, tracery=0,
                   crest="anchor", flank="square", roof_kind="pyramid", parapet="rail", timber=True, lantern="ship",
                   cloth="cloth_teal", ribs=0, color="#ffb050"),
    # crimson, bulb-studded round arch, drum towers with gilt domes, theatre mask
    "revue": dict(wall=CRIMSON, dress=CRIMSON_DK, soffit=CRIMSON_DK, roof=GILT, roof_trim=GILT, glow=WARMWHITE,
                  crest_back=CRIMSON_DK, arch="round", orders=2, tracery=0, crest="mask", flank="drum",
                  roof_kind="dome", parapet="bulbs", bulbs=True, cloth=GOLD_CLOTH, lantern="bulb",
                  color="#fff0c8"),
}
for _k, _v in STYLES.items():
    STYLES[_k] = dict(_BASE, **_v)
STYLES["hexwood"]["window"] = PUMPKIN

ARCHES = ("pointed", "round", "horseshoe", "flat")
FLANKS = ("round", "drum", "square", "none")
ROOFS = ("cone", "witch", "dome", "pyramid", "flat", "crenel")
CRESTS = ("moon", "crown", "hat", "bolt", "anchor", "mask", "star")
LAND_CREST = {"hub": "moon", "court": "crown", "hexwood": "hat", "circuit": "bolt", "lagoon": "anchor",
              "revue": "mask"}


def _shade(hexstr, k):
    h = hexstr.lstrip("#")
    return "#" + "".join(f"{int(int(h[i:i + 2], 16) * k):02x}" for i in (0, 2, 4))


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ================================================================ low-level geometry (local coordinates)
def _area(loop):
    return 0.5 * sum(loop[i][0] * loop[(i + 1) % len(loop)][1] - loop[(i + 1) % len(loop)][0] * loop[i][1]
                     for i in range(len(loop)))


def _dedup(loop, eps=1e-4):
    out = []
    for p in loop:
        if not out or abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) < eps and abs(out[0][1] - out[-1][1]) < eps:
        out.pop()
    return out


def prism(loops, O, U, V, N, t, mat, side=None, front=True, back=True, skip_ground=False, tags=None):
    """Extrude planar loops [(u, v)] (first = outer, rest = holes) from plane O + U*u + V*v along N by t.
    The cap at w = t faces +N (front), the cap at w = 0 faces -N (back). tags[i][k] = material of edge k of loop i
    (None -> `side` or `mat`). skip_ground drops side faces lying on v = 0."""
    O, U, V, N = Vector(O), Vector(U), Vector(V), Vector(N).normalized()
    side = side or mat
    L = []
    T = []
    for i, lp in enumerate(loops):
        lp = _dedup(lp)
        tg = list(tags[i]) if tags and tags[i] else [None] * len(lp)
        tg = (tg + [None] * len(lp))[:len(lp)]
        a = _area(lp)
        if (i == 0 and a < 0) or (i > 0 and a > 0):
            lp = lp[::-1]
            tg = tg[::-1]
            tg = tg[1:] + tg[:1]   # edge k ran k -> k+1; after reversing it runs from index n-2-k
        L.append(lp)
        T.append(tg)
    P = lambda u, v, w: O + U * u + V * v + N * w  # noqa: E731
    flat = [p for lp in L for p in lp]
    if front or back:
        tris = tessellate_polygon([[Vector((u, v, 0)) for u, v in lp] for lp in L])
        for w, want, on in ((t, 1.0, front), (0.0, -1.0, back)):
            if not on:
                continue
            verts = [P(u, v, w) for u, v in flat]
            faces = []
            for a, b, c in tris:
                n = (verts[b] - verts[a]).cross(verts[c] - verts[a])
                faces.append([a, b, c] if n.dot(N) * want >= 0 else [a, c, b])
            nk.add(verts, faces, mat)
    if t <= 1e-6:
        return
    bym = {}
    for lp, tg in zip(L, T):
        n = len(lp)
        for k in range(n):
            (u0, v0), (u1, v1) = lp[k], lp[(k + 1) % n]
            if skip_ground and v0 <= 1e-4 and v1 <= 1e-4:
                continue
            q = [P(u0, v0, 0), P(u1, v1, 0), P(u1, v1, t), P(u0, v0, t)]
            out = U * (v1 - v0) - V * (u1 - u0)
            nn = (q[1] - q[0]).cross(q[3] - q[0])
            if nn.dot(out) < 0:
                q = q[::-1]
            m = tg[k] or side
            b = bym.setdefault(m, ([], []))
            s = len(b[0])
            b[0].extend(q)
            b[1].append([s, s + 1, s + 2, s + 3])
    for m, (vs, fs) in bym.items():
        nk.add(vs, fs, m)


def panel(loops, O, U, V, N, mat):
    prism(loops, O, U, V, N, 0.0, mat, back=False)


def ring_stack(shape, rings, mat, base=(0, 0, 0), top=False):
    """Surface through stacked copies of an open/closed 2D shape [(x, y)] (CCW around the axis).
    rings = [(dx, dy, scale, z)]. top=True closes the last ring with a fan from its centre."""
    bx, by, bz = base
    n = len(shape)
    verts = [(bx + dx + sx * s, by + dy + sy * s, bz + z) for dx, dy, s, z in rings for sx, sy in shape]
    faces = []
    for k in range(len(rings) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n - 1):
            if rings[k + 1][2] <= 1e-6:
                faces.append([a + i, a + i + 1, b + i])
            elif rings[k][2] <= 1e-6:
                faces.append([a + i, b + i + 1, b + i])
            else:
                faces.append([a + i, a + i + 1, b + i + 1, b + i])
    if top and rings[-1][2] > 1e-6:
        dx, dy, s, z = rings[-1]
        c = len(verts)
        verts.append((bx + dx, by + dy, bz + z))
        last = (len(rings) - 1) * n
        faces += [[last + i, last + i + 1, c] for i in range(n - 1)]
    nk.add(verts, faces, mat, None, n > 6)


def half_circle(face, seg):
    """Unit half circle on the face's side: face 0 = y < 0 (angles pi..2pi), face 1 = y > 0 (0..pi)."""
    a0 = PI if face == 0 else 0.0
    return [(math.cos(a0 + PI * i / seg), math.sin(a0 + PI * i / seg)) for i in range(seg + 1)]


def half_square(face):
    return [(-1, 0), (-1, -1), (1, -1), (1, 0)] if face == 0 else [(1, 0), (1, 1), (-1, 1), (-1, 0)]


# ---------------------------------------------------------------- arches
def arch_outline(form, w, h, off=0.0, point=1.2, n=8, cx=0.0):
    """Opening outline [(x, z)] from the left foot up and over to the right foot, offset outward by `off`.
    Returns dict(pts, spring (jamb top), apex, half (half width at the jambs))."""
    a = w / 2.0
    if form == "flat":
        c = min(0.45, 0.1 * w)
        A_, H = a + off, h + off
        pts = [(-A_, 0), (-A_, H - c - off * 0.4), (-A_ + c + off * 0.4, H), (A_ - c - off * 0.4, H),
               (A_, H - c - off * 0.4), (A_, 0)]
        zs, apex = H - c, H
    elif form == "round":
        zs = max(0.4, h - a)
        R = a + off
        pts = [(-R, 0)] + [(R * math.cos(PI - PI * i / (2 * n)), zs + R * math.sin(PI - PI * i / (2 * n)))
                           for i in range(2 * n + 1)] + [(R, 0)]
        A_, apex = R, zs + R
    elif form == "horseshoe":
        R = a * 1.16
        zc = max(0.8, h - R)
        Ro, A_ = R + off, a + off
        phi = math.acos(min(1.0, A_ / Ro))
        span = PI + 2 * phi
        arc = [(Ro * math.cos(PI + phi - span * i / (2 * n)), zc + Ro * math.sin(PI + phi - span * i / (2 * n)))
               for i in range(2 * n + 1)]
        pts = [(-A_, 0)] + arc + [(A_, 0)]
        zs, apex = arc[0][1], zc + Ro
    else:  # pointed (two-centred)
        rise = a * max(1.0, point)
        zs = max(0.4, h - rise)
        rise = h - zs if h - zs >= a else rise
        R = (rise * rise + a * a) / (2 * a)
        xc = R - a                      # left centre at x = -a + R = xc ... (right centre at -xc)
        Ro = R + off
        ta = math.acos(_clamp(-xc / Ro, -1, 1))
        left = [(xc + Ro * math.cos(PI - (PI - ta) * i / n), zs + Ro * math.sin(PI - (PI - ta) * i / n))
                for i in range(n + 1)]
        right = [(-x, z) for x, z in reversed(left[:-1])]
        pts = [(-(a + off), 0)] + left + right + [((a + off), 0)]
        A_, apex = a + off, left[-1][1]
    pts = [(x + cx, z) for x, z in pts]
    return dict(pts=pts, spring=zs, apex=apex, half=A_)


def ceiling(pts, x):
    """Highest z of the outline's top over position x (the clear height there)."""
    best = 0.0
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if abs(x1 - x0) < 1e-9:
            continue
        if min(x0, x1) - 1e-9 <= x <= max(x0, x1) + 1e-9:
            best = max(best, z0 + (z1 - z0) * (x - x0) / (x1 - x0))
    return best


def width_at(pts, z):
    """Half width of an outline at height z (largest |x| of a crossing, symmetric arches)."""
    best = 0.0
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if min(z0, z1) - 1e-9 <= z <= max(z0, z1) + 1e-9:
            x = x0 if abs(z1 - z0) < 1e-9 else x0 + (x1 - x0) * (z - z0) / (z1 - z0)
            best = max(best, abs(x))
    return best


def curve(o):
    """The arch part of an outline (no feet)."""
    return o["pts"][1:-1]


def bezier(p0, p1, p2, p3, n):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        out.append(tuple(mt ** 3 * a + 3 * mt * mt * t * b + 3 * mt * t * t * c + t ** 3 * d
                         for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


# ---------------------------------------------------------------- emblems (unit size, no letters)
def _circle(cx, cy, r, n, a0=0.0, a1=TAU):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n)]


def _star(cx, cy, ro, ri, k=5, rot=PI / 2):
    return [(cx + (ro if i % 2 == 0 else ri) * math.cos(rot + PI * i / k),
             cy + (ro if i % 2 == 0 else ri) * math.sin(rot + PI * i / k)) for i in range(2 * k)]


def emblem(shape, n=24):
    """[(loops, tag)] of unit-size planar shapes, plus [(kind, data)] 3D extras; tag 'hole' loops are holes of the
    preceding solid. Returned as list of solids, each solid = [outer, hole, ...]."""
    solids, extras = [], []
    if shape == "moon":
        c2, r1, r2 = (0.42, 0.16), 1.0, 0.8
        d = math.hypot(*c2)
        a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
        h = math.sqrt(max(0.0, r1 * r1 - a * a))
        bx, by = c2[0] * a / d, c2[1] * a / d
        px, py = -c2[1] / d, c2[0] / d
        up, dn = (bx + px * h, by + py * h), (bx - px * h, by - py * h)
        if up[1] < dn[1]:
            up, dn = dn, up
        t0 = math.atan2(up[1], up[0])
        t1 = math.atan2(dn[1], dn[0]) % TAU
        outer = [(math.cos(t0 + (t1 - t0) * i / n), math.sin(t0 + (t1 - t0) * i / n)) for i in range(n + 1)]
        u0 = math.atan2(dn[1] - c2[1], dn[0] - c2[0]) % TAU
        u1 = math.atan2(up[1] - c2[1], up[0] - c2[0]) % TAU
        inner = [(c2[0] + r2 * math.cos(u0 + (u1 - u0) * i / n), c2[1] + r2 * math.sin(u0 + (u1 - u0) * i / n))
                 for i in range(1, n)]
        solids.append([outer + inner])
        solids.append([_star(0.55, 0.12, 0.36, 0.15)])
    elif shape == "crown":
        solids.append([[(-0.95, -0.78), (0.95, -0.78), (1.0, -0.42), (1.12, 0.62), (0.56, 0.06), (0.0, 0.9),
                         (-0.56, 0.06), (-1.12, 0.62), (-1.0, -0.42)]])
        extras += [("ball", (x, z, 0.14)) for x, z in ((1.12, 0.72), (0.0, 1.02), (-1.12, 0.72))]
        extras += [("ball", (x, -0.6, 0.09)) for x in (-0.55, 0.0, 0.55)]
    elif shape == "hat":
        solids.append([[(-1.05, -0.5), (-0.5, -0.66), (0.5, -0.66), (1.05, -0.5), (0.95, -0.38), (0.42, -0.34),
                         (0.3, 0.1), (0.26, 0.42), (0.42, 0.7), (0.86, 0.86), (0.44, 0.94), (0.06, 0.66),
                         (-0.2, 0.2), (-0.42, -0.34), (-0.95, -0.38)]])
        extras.append(("band", [(-0.42, -0.34), (0.42, -0.34), (0.38, -0.16), (-0.37, -0.16)]))
    elif shape == "bolt":
        solids.append([[(-0.2, 1.0), (0.55, 1.0), (0.12, 0.22), (0.55, 0.22), (-0.4, -1.0), (-0.08, -0.12),
                         (-0.48, -0.12)]])
    elif shape == "anchor":
        extras += [("tube", [(0, -0.72), (0, 0.6)], 0.075), ("tube", [(-0.48, 0.42), (0.48, 0.42)], 0.07),
                   ("ring", (0, 0.76, 0.17), 0.05),
                   ("tube", [(0.86 * math.cos(a), 0.06 + 0.86 * math.sin(a))
                             for a in [PI + 0.35 + (PI - 0.7) * i / 8 for i in range(9)]], 0.07)]
        for s in (-1, 1):
            x, z = 0.86 * math.cos(PI / 2 - s * (PI / 2 - 0.35)) * 1, 0.06 + 0.86 * math.sin(PI + 0.35)
            x = s * 0.86 * math.cos(0.35)
            solids.append([[(x - 0.02 * s, z - 0.04), (x + s * 0.2, z + 0.06), (x + s * 0.02, z + 0.36)]])
    elif shape == "mask":
        face = [(0.85 * math.cos(a), 0.15 + 0.95 * math.sin(a) * (0.82 if math.sin(a) > 0 else 1.0))
                for a in [PI / 2 + TAU * i / n for i in range(n)]]
        eye = lambda s: [(s * 0.36 + 0.2 * math.cos(a), 0.38 + 0.1 * math.sin(a) + s * 0.06 * math.cos(a))  # noqa
                         for a in [TAU * i / 10 for i in range(10)]]
        mouth = [(0.45 * math.cos(a), -0.12 + 0.42 * math.sin(a)) for a in [PI + 0.25 + (PI - 0.5) * i / 8
                                                                              for i in range(9)]]
        mouth += [(0.36 * math.cos(a), -0.02 + 0.2 * math.sin(a)) for a in [TAU - 0.35 - (PI - 0.7) * i / 8
                                                                             for i in range(9)]]
        solids.append([face, eye(-1), eye(1), mouth])
        extras.append(("tube", [(-0.9, 0.62), (-1.25, 0.55), (-1.4, 0.2)], 0.05))
        extras.append(("tube", [(0.9, 0.62), (1.25, 0.55), (1.4, 0.2)], 0.05))
    else:  # star
        solids.append([_star(0, 0, 1.0, 0.42)])
    return solids, extras


# ================================================================ the gate
class _Gate:
    def __init__(self, p):
        self.p = p
        # 2 cm deeper than the model says, so that its faces stand proud of the rim wall a land runs up to it (coplanar: z-fight)
        self.D = p["depth"] + 0.04
        self.out = dict(banners=[], lanterns=[], lights=[], colliders=[], occluders=[], sign={}, crest={})
        self.rng = random.Random(p["seed"])
        self.seg = {0: 1.0, 1: 0.6, 2: 0.35}[p["lod"]]

    def arch_n(self):
        """Segments per half arch: 8 (16 round the arch) at lod 0, 6 (12) at lod 1, 4 at lod 2."""
        return (8, 6, 4)[self.p["lod"]]

    def n(self, k, lo=3):
        return max(lo, int(round(k * self.seg)))

    # face helpers: face 0 = A (y < 0, looks -Y), face 1 = B (y > 0). u = viewer's right on that face.
    @staticmethod
    def sg(f):
        return -1.0 if f == 0 else 1.0

    def X(self, f, u):
        return u if f == 0 else -u

    def Y(self, f, o=0.0):
        return self.sg(f) * (self.D / 2 + o)

    def P(self, f, u, o, z):
        return Vector((self.X(f, u), self.Y(f, o), z))

    def fprism(self, f, loops, o0, o1, mat, **kw):
        """Prism on face f between offsets o0 < o1 from the face plane (outward), loops in (u, z)."""
        loops = [[(self.X(f, u), z) for u, z in lp] for lp in loops]
        tags = kw.pop("tags", None)
        prism(loops, (0, self.Y(f, o0), 0), (1, 0, 0), (0, 0, 1), (0, self.sg(f), 0), o1 - o0, mat, tags=tags, **kw)

    def ftube(self, f, pts_uz, o, r, mat, sides=4, closed=False):
        sides = 3 if r <= 0.06 else sides if self.p["lod"] == 0 else min(sides, 4)
        nk.tube([self.P(f, u, o, z) for u, z in pts_uz], r, mat, sides=sides, closed=closed)

    def fbox(self, f, size, u, o, z, mat, bevel=0.0):
        """Box on face f: size (along u, outward, up), base centre at (u, o + outward/2, z)."""
        nk.box(size, self.P(f, u, o + size[1] / 2, z), mat, bevel=bevel)

    def fring(self, f, u, o, z, R, r, mat, seg=16, sides=4):
        nk.torus(R, r, self.P(f, u, o, z), mat, seg=self.n(seg, 6), sides=sides if self.p["lod"] == 0 else 3,
                 rot=(PI / 2, 0, 0))

    def fdisc(self, f, u, o, z, R, t, mat, seg=20):
        loops = [_circle(u, z, R, self.n(seg, 8))]
        self.fprism(f, loops, o, o + t, mat, back=False)

    # ------------------------------------------------------------ palette
    def palette(self, st, f):
        """Apply the colour options (gilt, stone, trim, roof; *_b for face B) to a copy of a style."""
        st = dict(st)
        sfx = "" if f == 0 else "_b"
        st["gilt"] = GILT
        c = self.p.get("gilt" + sfx)
        if c:
            m = nk.mat_def("gate_gilt_" + c.lstrip("#").lower(), c, 0.3, 1.0, _shade(c, 0.28), 0.35)
            for k, v in list(st.items()):
                if v == GILT:
                    st[k] = m
            st["gilt"] = m
        c = self.p.get("stone" + sfx)
        if c:
            st["wall"] = nk.mat_def("gate_stone_" + c.lstrip("#").lower(), c, 0.62, 0.0)
        c = self.p.get("trim" + sfx)
        if c:
            st["dress"] = st["soffit"] = nk.mat_def("gate_trim_" + c.lstrip("#").lower(), c, 0.6, 0.0)
        c = self.p.get("roof_c" + sfx)
        if c:
            st["roof"] = nk.mat_def("gate_roof_" + c.lstrip("#").lower(), c, 0.5, 0.15)
        return st

    # ------------------------------------------------------------ layout
    def layout(self):
        p = self.p
        S = [STYLES[p["style"]], STYLES[p["style_b"]]]
        self.S = S = [self.palette(S[f], f) for f in (0, 1)]
        # the towers' own style above the rim wall-walk (tower_style); None = each half as its face
        ts = p.get("tower_style") or p["style"]
        if ts == p["style"]:
            self.TS = None
        else:
            self.TS = S[1] if ts == p["style_b"] else dict(STYLES[ts], gilt=GILT)
        pw, ph = p["portal_w"], p["portal_h"]
        self.arch = [p["arch"], p["arch_b"]]
        self.pt = [S[0]["point"], S[1]["point"]]
        # mascot clearance: a CLEAR_W x HANG_CLEAR box under every face's arch (and anything hung in it)
        hang = HANG_CLEAR if (p["tracery"] > 0 or p["portcullis"] != "open") else CLEAR_H
        for f in (0, 1):
            while ceiling(arch_outline(self.arch[f], pw, ph, 0, self.pt[f])["pts"], min(CLEAR_W / 2, pw / 2 - 1e-3)) \
                    < hang + 0.05:
                ph += 0.1
        p["portal_h"] = ph = round(ph, 2)
        self.O = [arch_outline(self.arch[f], pw, ph, 0, self.pt[f], self.arch_n()) for f in (0, 1)]
        # side doors
        dw, dn = p["door_w"], p["side_doors"]
        pin, pier, end = 1.2, 1.0, 0.6
        while dn > 0 and pw / 2 + pin + dn * (dw + pier) + end - pier > p["width"] / 2 + 1e-6:
            dn -= 1
        p["side_doors"] = dn
        self.doors = []
        for s in (-1, 1):
            for i in range(dn):
                self.doors.append(s * (pw / 2 + pin + dw / 2 + i * (dw + pier)))
        self.door_o = [arch_outline(self.arch[f], dw, p["door_h"], 0, self.pt[f], self.arch_n()) for f in (0, 1)]
        # buttress lines: between the portal and the doors, and between doors / at the wall ends
        bx = [pw / 2 + pin / 2] if dn else []
        for i in range(1, dn):
            bx.append(pw / 2 + pin + i * (dw + pier) - pier / 2)
        if dn:
            bx.append(pw / 2 + pin + dn * (dw + pier) - pier / 2 + 0.05)
        self.butt_x = [x for x in bx if x < p["width"] / 2 - 0.3]
        if not self.butt_x:
            self.butt_x = [min(p["width"] / 2 - 0.5, pw / 2 + 0.75)]
        # flanks
        W = p["width"]
        r = p["flank_r"]
        self.fx = W / 2 + (r * 0.55 if p["flank"] in ("round", "drum") else r * 0.75)
        if p["flank"] == "none":
            self.fx = W / 2
        self.outer_x = self.fx + (r if p["flank"] != "none" else 0)

    # ------------------------------------------------------------ wall body
    def body(self):
        p, D = self.p, self.D
        W, H = p["width"], p["height"]
        for f in (0, 1):
            st = self.S[f]
            ops = [self.O[f]] + [dict(pts=[(x + cx, z) for x, z in self.door_o[f]["pts"]]) for cx in self.doors]
            ops.sort(key=lambda o: o["pts"][0][0])
            loop, tags = [(-W / 2, 0.0)], ["w"]
            for o in ops:
                for k, q in enumerate(o["pts"]):
                    loop.append(q)
                    tags.append("w" if k == len(o["pts"]) - 1 else "s")
            loop += [(W / 2, 0.0), (W / 2, H), (-W / 2, H)]
            tags += ["w", "w", "w"]
            tg = [st["wall"] if t == "w" else st["soffit"] for t in tags]
            differ = (self.arch[0] != self.arch[1])
            prism([[(self.X(f, u), z) for u, z in loop]], (0, 0, 0), (1, 0, 0), (0, 0, 1), (0, self.sg(f), 0), D / 2,
                  st["wall"], tags=[tg], back=differ, skip_ground=True)
            # plinth and coping, broken by the openings
            spans = self._solid_spans(f, 0.6)
            for a, b in spans:
                self.fbox(f, (b - a, 0.12, 0.6), (a + b) / 2, -0.02, 0, st["dress"])
            g = self.top_gap(f, H - 0.62)
            for a, b in ((-W / 2 - 0.1, -g), (g, W / 2 + 0.1)) if g > 0 else ((-W / 2 - 0.1, W / 2 + 0.1),):
                if b - a > 0.3:
                    self.fbox(f, (b - a, 0.22, 0.32), (a + b) / 2, -0.1, H - 0.32, st["dress"])
                    if st["trim"] and not st["timber"]:
                        self.fbox(f, (b - a, 0.06, 0.12), (a + b) / 2, 0.0, H - 0.62, st["trim"])
            if st["timber"]:
                self.planks(f)

    def top_gap(self, f, z):
        """Half width kept clear at the wall top on face f (the gable hood or the crest pediment)."""
        g = self.gable_half(f, z)
        if g > 0:
            return g + 0.05
        _, cz = self.stack(f)
        if cz is not None and cz + self.p["crest_r"] + 0.35 > self.p["height"] + 0.2:
            return self.p["crest_r"] + 0.6
        if cz is not None and cz + self.p["crest_r"] * 1.35 > z:
            return self.p["crest_r"] * 1.4 + 0.1
        return 0.0

    def _solid_spans(self, f, z):
        W = self.p["width"]
        cuts = [(-self.O[f]["half"], self.O[f]["half"])] + [(c - self.p["door_w"] / 2, c + self.p["door_w"] / 2)
                                                            for c in self.doors]
        cuts.sort()
        spans, x = [], -W / 2
        for a, b in cuts:
            if a - x > 0.05:
                spans.append((x, a))
            x = b
        if W / 2 - x > 0.05:
            spans.append((x, W / 2))
        return spans

    def planks(self, f):
        """Weathered boards across the timber face (lagoon), skipping the openings."""
        st, H = self.S[f], self.p["height"]
        z, k = 0.7, 0
        step = 0.55 if self.p["lod"] == 0 else 1.1
        while z < H - 0.7:
            for a, b in self._solid_spans(f, z):
                lo, hi = a, b
                if hi - lo > 0.2:
                    jit = self.rng.uniform(-0.015, 0.02)
                    self.fbox(f, (hi - lo - 0.04, 0.05 + jit, 0.08), (lo + hi) / 2, 0.0, z, st["dress"])
            # above the openings: full boards between their tops
            z += step
            k += 1
        # boards across the top band over the portal
        top = self.O[f]["apex"] + 0.15
        zz = top + 0.3
        while zz < H - 0.7:
            self.fbox(f, (2 * self.O[f]["half"] + 0.2, 0.05, 0.08), 0, 0.0, zz, st["dress"])
            zz += step

    # ------------------------------------------------------------ portal dressing
    def gable_peak(self, f):
        return self.p["height"] + self.p["gable"][f]

    def hood(self, f):
        """The ogee hood moulding (gold) from the outer order's springing to the gable peak, or None."""
        if self.p["gable"][f] <= 0:
            return None
        p = self.p
        off = p["orders"] * 0.3 + 0.35
        o = arch_outline(self.arch[f], p["portal_w"], p["portal_h"], off, self.pt[f], self.arch_n())
        c = curve(o)
        left = c[:len(c) // 2 + 1]
        zcut = o["spring"] + 0.72 * (o["apex"] - o["spring"])
        part = [q for q in left if q[1] <= zcut]
        if len(part) < 2:
            part = left[:2]
        x0, z0 = part[-1]
        peak = self.gable_peak(f)
        dz = peak - z0
        tail = bezier((x0, z0), (x0 * 0.95, z0 + dz * 0.5), (x0 * 0.06, peak - dz * 0.32), (0.0, peak), self.n(7, 4))
        lh = part + tail[1:]
        return lh + [(-x, z) for x, z in reversed(lh[:-1])]

    def gable_half(self, f, z):
        h = self.hood(f)
        if not h:
            return 0.0
        return width_at(h, z)

    def portal(self):
        p = self.p
        for f in (0, 1):
            st = self.S[f]
            n = self.arch_n()
            orders = p["orders"] if p["lod"] < 2 else min(1, p["orders"])
            t = 0.3
            for k in range(1, orders + 1):
                inner = arch_outline(self.arch[f], p["portal_w"], p["portal_h"], (k - 1) * t, self.pt[f], n)
                outer = arch_outline(self.arch[f], p["portal_w"], p["portal_h"], k * t, self.pt[f], n)
                proud = 0.12 + 0.1 * (orders - k)
                ring = outer["pts"] + list(reversed(inner["pts"]))
                self.fprism(f, [ring], -0.02, proud, st["dress"], back=False, skip_ground=True)
                if st["trim"]:
                    edge = [(x, max(z, 0.5)) for x, z in inner["pts"]]
                    self.ftube(f, edge, proud + 0.01, 0.055, st["trim"])
            if st["voussoirs"] and p["lod"] < 2:
                self.voussoirs(f, orders * t)
            if st["bulbs"]:
                for k, off in enumerate((orders * t + 0.18, 0.12)):
                    o = arch_outline(self.arch[f], p["portal_w"], p["portal_h"], off, self.pt[f], 24)
                    self.bulb_line(f, curve(o), 0.42 if p["lod"] == 0 else 0.8, 0.3 if k == 0 else 0.25)
            if st["neon"]:
                self.neon_coil(f, orders * t + 0.15)
            if st["timber"]:
                self.timber_frame(f)
            h = self.hood(f)
            if h:
                self.ftube(f, h, 0.14, 0.09, st["trim"], sides=5)
                if p["lod"] == 0:     # crockets
                    for i in range(2, len(h) - 2, 2):
                        u, z = h[i]
                        nk.cyl(0.12, 0.28, self.P(f, u, 0.18, z + 0.05), st["trim"], seg=4, r2=0.0)
                peak = self.gable_peak(f)
                nk.cyl(0.16, 1.0, self.P(f, 0, -self.D / 4, peak - 0.1), st["trim"], seg=6, r2=0.04)
                nk.sphere(0.2, self.P(f, 0, -self.D / 4, peak + 1.05), st["lamp"], seg=8, rings=5)
                nk.cyl(0.05, 0.6, self.P(f, 0, -self.D / 4, peak + 1.2), st["trim"], seg=4, r2=0.0)
            if p["tracery"] > 0 and p["lod"] < 2:
                self.tracery(f)
        # raised gable walls (and crest pediments)
        for f in (0, 1):
            self.raised_wall(f)

    def voussoirs(self, f, off):
        p, st = self.p, self.S[f]
        o = arch_outline(self.arch[f], p["portal_w"], p["portal_h"], off, self.pt[f], 40)
        c = curve(o)
        # walk the curve, a block every ~0.75 m
        L = [0.0]
        for a, b in zip(c, c[1:]):
            L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        nb = max(5, int(L[-1] / 0.75) | 1)
        jit = 0.25 if st["lean"] else 0.0
        for i in range(nb):
            s = (i + 0.5) / nb * L[-1]
            k = max(1, next(j for j, v in enumerate(L) if v >= s - 1e-9))
            a, b = c[k - 1], c[k]
            t = (s - L[k - 1]) / max(1e-6, L[k] - L[k - 1])
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            tx, tz = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(tx, tz) or 1
            nx, nz = tz / ln, -tx / ln          # outward normal (outline runs left -> right over the top)
            if nx * x + nz * (z - o["spring"]) < 0:
                nx, nz = -nx, -nz
            key = st["keystone"] and i == nb // 2
            ln_r = (0.85 if i % 2 else 0.62) * (1.35 if key else 1.0) + self.rng.uniform(-jit, jit)
            wd = L[-1] / nb - 0.06
            mat = st["trim"] if key else st["dress"]
            phi = math.atan2(nx, nz) * (1 if f == 0 else -1)
            ang = self.rng.uniform(-jit, jit) * 0.3
            nk.box((wd * (1.25 if key else 1.0), 0.16 + (0.08 if key else 0), ln_r),
                   self.P(f, x - nx * 0.05, 0.08, z - nz * 0.05), mat, rot=(0, phi + ang, 0))

    def bulb_line(self, f, pts, spacing, o):
        P = [self.P(f, u, o, z) for u, z in pts]
        carry = 0.0
        for a, b in zip(P, P[1:]):
            L = (b - a).length
            s = carry
            while s < L:
                nk.sphere(0.085, a.lerp(b, s / L), "bulb", seg=5, rings=3)
                s += spacing
            carry = s - L

    def neon_coil(self, f, off):
        p, st = self.p, self.S[f]
        o = arch_outline(self.arch[f], p["portal_w"], p["portal_h"], off, self.pt[f], 40)
        c = [(x, max(z, 0.4)) for x, z in o["pts"]]
        # resample, then a helix round the ring in the plane normal / outward
        L = [0.0]
        for a, b in zip(c, c[1:]):
            L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        turns = L[-1] / (0.9 if p["lod"] == 0 else 1.8)
        N = int(turns * 8)
        pts = []
        j = 1
        for i in range(N + 1):
            s = L[-1] * i / N
            while j < len(L) - 1 and L[j] < s:
                j += 1
            a, b = c[j - 1], c[j]
            t = (s - L[j - 1]) / max(1e-6, L[j] - L[j - 1])
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            tx, tz = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(tx, tz) or 1
            nx, nz = -tz / ln, tx / ln
            ang = TAU * turns * i / N
            rr = 0.22
            pts.append((x + nx * rr * math.cos(ang), z + nz * rr * math.cos(ang), 0.25 + rr * math.sin(ang)))
        nk.tube([self.P(f, u, oo, z) for u, z, oo in pts], 0.05, st["neon"][f % 2 if False else 0], sides=4)
        # a second, straight neon line just inside
        self.ftube(f, [(x, max(z, 0.3)) for x, z in o["pts"]], 0.05, 0.04, st["neon"][1], sides=4)

    def timber_frame(self, f):
        """Lagoon: two rope-bound posts and a heavy lintel beam with brackets."""
        p, st = self.p, self.S[f]
        a, h = self.O[f]["half"], self.O[f]["apex"]
        for s in (-1, 1):
            self.fbox(f, (0.45, 0.3, h), s * (a + 0.22), -0.02, 0, st["dress"])
            # rope binding: a short helix at two heights
            for zb in (1.1, h - 1.3):
                pts = [(s * (a + 0.22) + 0.27 * math.cos(TAU * i / 8), zb + i * 0.035, 0.15 + 0.2 * math.sin(TAU * i / 8))
                       for i in range(self.n(24, 10))]
                nk.tube([self.P(f, u, oo, z) for u, z, oo in pts], 0.035, ROPE, sides=4)
            # knee brace
            self.ftube(f, [(s * (a - 0.0), h - 1.0), (s * (a - 0.7), h - 0.05)], 0.15, 0.09, st["dress"], sides=4)
        self.fbox(f, (2 * a + 1.6, 0.42, 0.55), 0, -0.02, h, st["dress"])
        # rope swag under the beam
        sw = [(-a + 0.2 + (2 * a - 0.4) * i / 10, h - 0.35 - 0.45 * math.sin(PI * i / 10)) for i in range(11)]
        self.ftube(f, sw, 0.35, 0.045, ROPE, sides=4)

    def tracery(self, f):
        """Gold tracery hung in the portal head: transom, lancets, oculus with foils, cusps and pendants."""
        p, st = self.p, self.S[f]
        d = p["tracery"] - (1 if p["lod"] == 1 else 0)
        if d <= 0:
            return
        O = self.O[f]
        pts = O["pts"]
        zt = max(O["spring"], HANG_CLEAR + 0.25)
        apex = O["apex"]
        if apex - zt < 1.0:
            return
        mat, r, o = st["grille"], 0.05, 0.12
        hw = width_at(pts, zt) - 0.02
        self.ftube(f, [(-hw, zt), (hw, zt)], o, r * 1.2, mat)
        # cusped edge following the arch: k round cusps per side, scalloped inward
        c = [q for q in curve(arch_outline(self.arch[f], p["portal_w"], p["portal_h"], -0.16, self.pt[f], 24))
             if q[1] >= zt]
        if len(c) > 3:
            L = [0.0]
            for q0, q1 in zip(c, c[1:]):
                L.append(L[-1] + math.hypot(q1[0] - q0[0], q1[1] - q0[1]))
            k = max(4, int(L[-1] / 0.9)) | 0
            per = 3 if p["lod"] == 0 else 2
            cus, j = [], 1
            for i in range(k * per + 1):
                s_ = L[-1] * i / (k * per)
                while j < len(L) - 1 and L[j] < s_:
                    j += 1
                q0, q1 = c[j - 1], c[j]
                t = (s_ - L[j - 1]) / max(1e-6, L[j] - L[j - 1])
                u, z = q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t
                tx, tz = q1[0] - q0[0], q1[1] - q0[1]
                ln = math.hypot(tx, tz) or 1
                nx, nz = tz / ln, -tx / ln
                if nx * u + nz * (z - zt) > 0:
                    nx, nz = -nx, -nz          # inward
                dep = 0.24 * math.sin(PI * (i % per) / per) if per > 1 else 0.0
                cus.append((u + nx * dep, z + nz * dep))
            self.ftube(f, cus, o, r, mat)
        if d >= 2:
            m = 2 if d < 4 or hw < 2.2 else 3
            lw = 2 * hw / m
            sub_apex = zt + (apex - zt) * 0.52
            for i in range(m):
                cx = -hw + lw * (i + 0.5)
                so = arch_outline("pointed" if self.arch[f] != "round" else "round", lw, sub_apex - zt, 0, 1.0,
                                  self.n(6, 3), cx)
                sc = [(x, z + zt) for x, z in curve(so)]
                self.ftube(f, sc, o, r, mat)
                if d >= 3:      # cusp inside each lancet
                    inner = [(cx + (x - cx) * 0.62, zt + (z - zt) * 0.78) for x, z in sc[1:-1]]
                    self.ftube(f, inner, o, r * 0.8, mat)
                    nk.cyl(0.08, 0.45, self.P(f, cx, o, zt - 0.45), mat, seg=5, r2=0.0, rot=(PI, 0, 0))
            for i in range(1, m):   # mullions + pendants
                x = -hw + lw * i
                self.ftube(f, [(x, zt), (x, sub_apex - (apex - zt) * 0.1)], o, r, mat)
                drop = max(HANG_CLEAR + 0.05, zt - 0.55)
                if abs(x) > CLEAR_W / 2 or drop >= HANG_CLEAR:
                    nk.sphere(0.12, self.P(f, x, o, drop + 0.1), mat, seg=6, rings=4)
                    self.ftube(f, [(x, zt), (x, drop + 0.2)], o, r * 0.7, mat)
            # oculus with foils
            top_in = ceiling(curve(arch_outline(self.arch[f], p["portal_w"], p["portal_h"], -0.3, self.pt[f], 24)), 0)
            zc = (sub_apex + top_in) / 2
            R = min((top_in - sub_apex) / 2 - 0.05, width_at(pts, zc) * 0.55)
            if R > 0.25:
                self.fring(f, 0, o, zc, R, r * 1.1, mat, seg=16, sides=3)
                if d >= 3:
                    k = 3 + (d >= 4)
                    for i in range(k):
                        a = PI / 2 + TAU * i / k
                        self.fring(f, R * 0.45 * math.cos(a), o, zc + R * 0.45 * math.sin(a), R * 0.42, r * 0.7, mat,
                                   seg=9, sides=3)
        # blind tracery: a quatrefoil roundel over each side door
        if d >= 2:
            for cx in self.doors:
                u = cx if f == 0 else -cx
                u = cx
                top = self.door_o[f]["apex"] + 0.5
                room = self.p["height"] - 0.9 - top
                R = min(0.75, room / 2 - 0.1, self.p["door_w"] / 2)
                if R > 0.3:
                    zc = top + room / 2
                    self.fring(f, u, 0.03, zc, R, 0.05, st["trim"], seg=14, sides=3)
                    qf = []      # a quatrefoil pierced through a gold plate, dark behind
                    for i in range(4):
                        a = TAU * i / 4
                        qf += [(u + R * 0.33 * math.cos(a) + R * 0.31 * math.cos(a + b),
                                zc + R * 0.33 * math.sin(a) + R * 0.31 * math.sin(a + b))
                               for b in [-PI * 0.7 + PI * 1.4 * j / 5 for j in range(6)]]
                    self.fdisc(f, u, 0.01, zc, R * 0.9, 0.0, st["crest_back"], seg=12)
                    self.fprism(f, [_circle(u, zc, R * 0.9, 12), qf], 0.02, 0.06, st["trim"], back=False)

    # ------------------------------------------------------------ doors, portcullis
    def side_doors(self):
        p = self.p
        for f in (0, 1):
            st = self.S[f]
            o = self.door_o[f]
            inset = min(0.3, self.D / 2 - 0.02)
            for cx in self.doors:
                loop = [(x + cx, z) for x, z in o["pts"]]
                # glow panel set back in the reveal, facing out of this face
                panel([[(self.X(f, u), z) for u, z in loop]], (0, self.sg(f) * (self.D / 2 - inset), 0), (1, 0, 0),
                      (0, 0, 1), (0, self.sg(f), 0), st["glow"])
                if p["lod"] < 2:
                    oo = -inset + 0.04
                    nb = 3
                    for i in range(1, nb + 1):
                        u = cx - p["door_w"] / 2 + p["door_w"] * i / (nb + 1)
                        self.ftube(f, [(u, 0.0), (u, ceiling(loop, u) - 0.02)], oo, 0.035, st["grille"], sides=4)
                    zz = o["spring"] * 0.55
                    self.ftube(f, [(cx - p["door_w"] / 2, zz), (cx + p["door_w"] / 2, zz)], oo, 0.035, st["grille"],
                               sides=4)
                    # one order round the door, gold edged
                    outer = arch_outline(self.arch[f], p["door_w"], p["door_h"], 0.22, self.pt[f], self.arch_n(), cx)
                    ring = outer["pts"] + list(reversed(loop))
                    self.fprism(f, [ring], -0.02, 0.1, st["dress"], back=False, skip_ground=True)
                    if st["trim"]:
                        self.ftube(f, [(x, max(z, 0.4)) for x, z in loop], 0.11, 0.04, st["trim"], sides=4)
                    if st["bulbs"]:
                        self.bulb_line(f, curve(outer), 0.45 if p["lod"] == 0 else 0.9, 0.14)

    def portcullis(self):
        p = self.p
        mode = p["portcullis"]
        if mode == "open":
            return
        O = self.O[0]
        hw = O["half"] - 0.05
        bot = 0.0 if mode == "down" else HANG_CLEAR + 0.1
        mat = "iron"
        nb = max(3, int(2 * hw / 0.45))
        for i in range(nb + 1):
            x = -hw + 2 * hw * i / nb
            top = min(ceiling(O["pts"], x), ceiling(self.O[1]["pts"], x)) - 0.03
            if top - bot < 0.15:
                continue
            nk.box((0.09, 0.09, top - bot), (x, 0, bot), mat)
            if p["lod"] < 2:
                nk.cyl(0.07, 0.25, (x, 0, bot), mat, seg=4, r2=0.0, rot=(PI, 0, 0))
        z = bot + 0.5
        while z < O["apex"] - 0.2:
            w = min(width_at(O["pts"], z), width_at(self.O[1]["pts"], z)) if z > O["spring"] else hw
            if w > 0.2:
                nk.box((2 * w - 0.06, 0.07, 0.08), (0, 0, z), mat)
            z += 0.7
        if mode == "down":
            self.out["colliders"].append(dict(type="box", cx=0.0, cy=0.0, sx=2 * hw, sy=0.4, z0=-0.5,
                                              z1=O["apex"]))

    # ------------------------------------------------------------ crest, sign, raised walls
    def stack(self, f):
        """z of the sign zone and the crest on face f."""
        p = self.p
        outer_apex = arch_outline(self.arch[f], p["portal_w"], p["portal_h"], p["orders"] * 0.3, self.pt[f])["apex"]
        z = outer_apex + 0.25
        sign = None
        if p["sign"]:
            sign = (z, z + p["sign_h"])
            z += p["sign_h"] + 0.2
        cr = p["crest_r"]
        crest = z + cr if p["crest"][f] else None
        return sign, crest

    def raised_wall(self, f):
        p, st = self.p, self.S[f]
        H = p["height"]
        h = self.hood(f)
        _, cz = self.stack(f)
        if h:
            poly = [q for q in h if q[1] >= H - 0.05]
            if len(poly) >= 3:
                x0 = width_at(h, H - 0.05)
                poly = [(-x0, H - 0.05)] + [q for q in poly if abs(q[0]) < x0] + [(x0, H - 0.05)]
                prism([[(self.X(f, u), z) for u, z in poly]], (0, 0, 0), (1, 0, 0), (0, 0, 1), (0, self.sg(f), 0),
                      self.D / 2, st["wall"], back=True)
            return
        if cz is None:
            return
        top = cz + p["crest_r"] + 0.35
        if top <= H + 0.2:
            return
        wpd = 2 * (p["crest_r"] + 0.55)
        o = arch_outline(self.arch[f], wpd, top - H + 0.3, 0, self.pt[f], self.n(8, 4))
        loop = [(x, z + H - 0.3) for x, z in o["pts"]]
        prism([[(self.X(f, u), z) for u, z in loop]], (0, 0, 0), (1, 0, 0), (0, 0, 1), (0, self.sg(f), 0),
              self.D / 2, st["wall"], back=True, skip_ground=False)
        self.ftube(f, [(x, z) for x, z in loop if z > H - 0.05], 0.03, 0.06, st["trim"], sides=4)

    def crests(self):
        p = self.p
        for f in (0, 1):
            st = self.S[f]
            sign, cz = self.stack(f)
            if sign:
                z0, z1 = sign
                w = p["sign_w"]
                self.fbox(f, (w + 0.3, 0.1, z1 - z0 + 0.3), 0, 0.0, z0 - 0.15, st["trim"])
                self.fbox(f, (w, 0.14, z1 - z0), 0, 0.0, z0, st["crest_back"])
                self.out["sign"]["ab"[f]] = dict(pos=self.P(f, 0, 0.17, (z0 + z1) / 2), face="ab"[f], w=w,
                                                 h=z1 - z0)
            shape = p["crest"][f]
            if not shape:
                continue
            r = p["crest_r"]
            self.out["crest"]["ab"[f]] = self.P(f, 0, 0.3, cz)
            # backing roundel and gold ring (sunburst on the showpiece)
            self.fdisc(f, 0, 0.02, cz, r * 1.3, 0.1, st["crest_back"], seg=24)
            self.fring(f, 0, 0.12, cz, r * 1.32, 0.07, st["trim"], seg=18, sides=3)
            if st["sunburst"] and p["lod"] < 2:
                k = 16
                rays = []
                for i in range(k):
                    a = TAU * i / k
                    L = r * (1.95 if i % 2 == 0 else 1.65)
                    rays.append([(r * 1.3 * math.cos(a - 0.09), cz + r * 1.3 * math.sin(a - 0.09)),
                                 (L * math.cos(a), cz + L * math.sin(a)),
                                 (r * 1.3 * math.cos(a + 0.09), cz + r * 1.3 * math.sin(a + 0.09))])
                for ray in rays:
                    self.fprism(f, [ray], 0.0, 0.06, st["trim"], back=False)
            if st["bulbs"] and p["lod"] < 2:
                ring = [(r * 1.5 * math.cos(TAU * i / 16), cz + r * 1.5 * math.sin(TAU * i / 16)) for i in range(17)]
                self.bulb_line(f, ring, 0.4, 0.1)
            solids, extras = emblem(shape, self.n(16, 8))
            for loops in solids:
                self.fprism(f, [[(u * r * 0.82, cz + v * r * 0.82) for u, v in lp] for lp in loops], 0.12, 0.26,
                            st["crest_mat"], back=False)
            for e in extras:
                if e[0] == "ball":
                    u, v, rr = e[1]
                    nk.sphere(rr * r * 0.82, self.P(f, u * r * 0.82, 0.26, cz + v * r * 0.82), st["crest_mat"], seg=8,
                              rings=5)
                elif e[0] == "band":
                    self.fprism(f, [[(u * r * 0.82, cz + v * r * 0.82) for u, v in e[1]]], 0.26, 0.3, st["glow"],
                                back=False)
                elif e[0] == "tube":
                    self.ftube(f, [(u * r * 0.82, cz + v * r * 0.82) for u, v in e[1]], 0.22, e[2] * r * 0.82,
                               st["crest_mat"], sides=6)
                elif e[0] == "ring":
                    u, v, R = e[1]
                    self.fring(f, u * r * 0.82, 0.22, cz + v * r * 0.82, R * r * 0.82, e[2] * r * 0.82,
                               st["crest_mat"], seg=12, sides=4)

    # ------------------------------------------------------------ buttresses, parapets
    def buttresses(self):
        p = self.p
        H = p["height"]
        for f in (0, 1):
            st = self.S[f]
            if not st["buttress"] or p["lod"] >= 2:
                continue
            for bxp in self.butt_x:
                for s in (-1, 1):
                    u = s * bxp
                    bw = 0.75
                    self.fbox(f, (bw, 0.55, H * 0.45), u, -0.02, 0, st["dress"])
                    self.fbox(f, (bw * 0.9, 0.38, H * 0.55 + 0.6), u, -0.02, H * 0.45, st["dress"])
                    self.fbox(f, (bw + 0.1, 0.62, 0.12), u, -0.04, H * 0.45 - 0.06, st["trim"])
                    # pinnacle above the parapet with a little gold lantern
                    zp = H + 0.6
                    self.fbox(f, (0.5, 0.5, 1.3), u, -0.25, zp, st["dress"])
                    nk.cyl(0.38, 1.5, self.P(f, u, 0.0, zp + 1.3), st["roof"] if st["roof"] != st["gilt"] else st["dress"],
                           seg=4, r2=0.0, rot=(0, 0, PI / 4))
                    nk.sphere(0.13, self.P(f, u, 0.0, zp + 2.9), st["trim"], seg=5, rings=3)
                    self.fbox(f, (0.56, 0.56, 0.08), u, -0.28, zp + 1.25, st["trim"])
                    if False:
                        for zz in (zp + 1.7, zp + 2.2):
                            for q in (-1, 1):
                                nk.cyl(0.07, 0.18, self.P(f, u + q * (0.35 - (zz - zp - 1.3) * 0.2), 0.0, zz),
                                       st["trim"], seg=4, r2=0.0)

    def parapet(self):
        p = self.p
        W, H = p["width"], p["height"]
        for f in (0, 1):
            st = self.S[f]
            kind = st["parapet"]
            g = self.top_gap(f, H + 0.3)
            runs = [(-W / 2, -g), (g, W / 2)] if g > 0 else [(-W / 2, W / 2)]
            o_in = -min(self.D / 2, 0.55)
            for a, b in runs:
                L = b - a
                if L < 0.4:
                    continue
                if kind in ("battlement", "pierced"):
                    nm = max(1, int(round(L / 1.35)))
                    step = L / nm
                    for i in range(nm):
                        u = a + step * (i + 0.5)
                        mw = step * 0.55
                        self.fbox(f, (mw, -o_in, 0.95), u, o_in, H, st["wall"])
                        if st["merlon_cap"]:
                            self.fbox(f, (mw + 0.08, -o_in + 0.08, 0.09), u, o_in - 0.04, H + 0.95, st["merlon_cap"])
                    if kind == "pierced":   # gold pierced band (rings) along the parapet foot
                        self.fbox(f, (L, 0.08, 0.08), (a + b) / 2, 0.0, H + 0.02, st["trim"])
                        if p["lod"] == 0:
                            nr = max(1, int(L / 1.1))
                            for i in range(nr):
                                self.fring(f, a + L * (i + 0.5) / nr, 0.02, H - 0.25, 0.17, 0.035, st["trim"], seg=6,
                                           sides=3)
                elif kind == "spikes":
                    self.fbox(f, (L, 0.12, 0.12), (a + b) / 2, -0.1, H + 0.9, st["trim"])
                    self.fbox(f, (L, 0.1, 0.1), (a + b) / 2, -0.1, H + 0.2, st["trim"])
                    ns = max(2, int(L / (0.45 if p["lod"] == 0 else 0.9)))
                    for i in range(ns + 1):
                        u = a + L * i / ns
                        tip = 1.25 + 0.25 * (i % 2) + self.rng.uniform(-0.08, 0.08)
                        nk.cyl(0.035, tip, self.P(f, u, -0.05, H), st["trim"], seg=4, r2=0.035)
                        nk.cyl(0.09, 0.3, self.P(f, u, -0.05, H + tip), st["trim"], seg=4, r2=0.0)
                elif kind == "bulbs":
                    self.fbox(f, (L, 0.3, 0.5), (a + b) / 2, -0.25, H, st["dress"])
                    self.fbox(f, (L, 0.34, 0.08), (a + b) / 2, -0.27, H + 0.5, st["trim"])
                    self.bulb_line(f, [(a + 0.2, H + 0.25), (b - 0.2, H + 0.25)], 0.5 if p["lod"] == 0 else 1.0,
                                   0.08)
                elif kind == "neon":
                    self.fbox(f, (L, 0.3, 0.35), (a + b) / 2, -0.25, H, st["dress"])
                    self.ftube(f, [(a + 0.05, H + 0.2), (b - 0.05, H + 0.2)], 0.07, 0.045, st["neon"][0], sides=4)
                    self.ftube(f, [(a + 0.05, H - 0.15), (b - 0.05, H - 0.15)], 0.05, 0.04, st["neon"][1], sides=4)
                elif kind == "rail":
                    npost = max(1, int(L / 1.8))
                    for i in range(npost + 1):
                        u = a + L * i / npost
                        self.fbox(f, (0.22, 0.22, 1.0), u, -0.25, H, st["dress"], bevel=0.02)
                    self.fbox(f, (L, 0.16, 0.12), (a + b) / 2, -0.22, H + 0.95, st["dress"])
                    if p["lod"] < 2:
                        for i in range(npost):
                            u0, u1 = a + L * i / npost, a + L * (i + 1) / npost
                            sw = [(u0 + (u1 - u0) * j / 6, H + 0.75 - 0.32 * math.sin(PI * j / 6)) for j in range(7)]
                            self.ftube(f, sw, -0.05, 0.035, ROPE, sides=4)
            # neon edge strips up the wall ends (circuit)
            if st["neon"]:
                for s in (-1, 1):
                    self.ftube(f, [(s * (W / 2 - 0.15), 0.3), (s * (W / 2 - 0.15), H - 0.1)], 0.05, 0.04, st["neon"][1],
                               sides=4)

    # ------------------------------------------------------------ flanks
    def flanks(self):
        p = self.p
        kind = p["flank"]
        if kind == "none":
            return
        r, h, rk, rh = p["flank_r"], p["flank_h"], p["roof"], p["roof_h"]
        seg = self.n(10 if kind != "square" else 4, 6)
        lean_dir = self.rng.uniform(0, TAU)
        for s in (-1, 1):
            cx = s * self.fx
            lean = self.S[0]["lean"] * (0.6 + 0.8 * self.rng.random())
            lx, ly = lean * math.cos(lean_dir + s), lean * math.sin(lean_dir + s) * 0.4
            off = lambda z: (lx * z, ly * z)  # noqa: E731
            for f in (0, 1):
                st = self.S[f]
                shape = half_square(f) if kind == "square" else half_circle(f, seg)
                rr = r if kind != "square" else r
                wall = st["wall"]
                ts = self.TS or st                      # the style of the tower's head (tower_style)
                rk = p["roof"] if self.TS is None else ts["roof_kind"]
                # plinth (battered), shaft, string courses, corbel ring
                ring_stack(shape, [(0, 0, rr + 0.3, 0), (0, 0, rr + 0.12, 0.9), (0, 0, rr, 1.0)], st["dress"],
                           (cx, 0, 0))
                zc = h - 1.1
                zs = min(max(p["stub_h"], 1.5), zc - 1.0)      # the rim wall-walk: the tower's own stone above it
                if ts is not st and ts["wall"] != wall and zs > 1.0:
                    ring_stack(shape, [(*off(1.0), rr, 1.0), (*off(zs), rr, zs)], wall, (cx, 0, 0))
                    ring_stack(shape, [(*off(zs), rr + 0.07, zs), (*off(zs + 0.22), rr + 0.07, zs + 0.22)], ts["dress"],
                               (cx, 0, 0))
                    ring_stack(shape, [(*off(zs), rr, zs), (*off(zc), rr, zc)], ts["wall"], (cx, 0, 0))
                else:
                    ring_stack(shape, [(*off(1.0), rr, 1.0), (*off(zc), rr, zc)], wall, (cx, 0, 0))
                if st["timber"] and p["lod"] < 2:
                    for zz in [0.9 + 0.6 * i for i in range(int((zc - 1) / 0.6))]:
                        ring_stack(shape, [(*off(zz), rr + 0.04, zz), (*off(zz), rr + 0.04, zz + 0.08)], st["dress"],
                                   (cx, 0, 0))
                for zz in (h * 0.42,):
                    ring_stack(shape, [(*off(zz), rr + 0.08, zz), (*off(zz + 0.18), rr + 0.08, zz + 0.18)],
                               st["trim"] if not st["timber"] else ROPE, (cx, 0, 0))
                # corbel / gallery
                ring_stack(shape, [(*off(zc), rr, zc), (*off(zc + 0.5), rr + 0.32, zc + 0.5),
                                   (*off(h), rr + 0.32, h)], ts["dress"], (cx, 0, 0))
                ring_stack(shape, [(*off(h - 0.05), rr + 0.36, h - 0.05), (*off(h + 0.1), rr + 0.36, h + 0.1)],
                           st["trim"] if st["trim"] else ts["dress"], (cx, 0, 0))
                ztop = h + 0.1
                if ts["gallery"] or kind == "round":
                    # a lit lantern stage under the roof (windows all round)
                    gh = 1.8 if ts["gallery"] else 0.0
                    if gh:
                        ring_stack(shape, [(*off(ztop), rr - 0.1, ztop), (*off(ztop + gh), rr - 0.1, ztop + gh)], ts["wall"],
                                   (cx, 0, 0))
                        nwin = 3 if kind != "square" else 2
                        for i in range(nwin):
                            a = (PI if f == 0 else 0.0) + PI * (i + 0.5) / nwin
                            self.tower_window(cx, a, rr - 0.1, ztop + 0.3, 0.5, 1.2, ts, off)
                        ztop += gh
                if (kind == "drum" or self.TS is not None) and (ts["crenel_ring"] or rk == "crenel") or rk == "crenel":
                    nm = max(4, int(PI * (rr + 0.3) / 1.1))
                    for i in range(nm):
                        a = (PI if f == 0 else 0.0) + PI * (i + 0.5) / nm
                        mx, my = off(ztop)
                        nk.box((0.6, 0.4, 0.8), (cx + mx + (rr + 0.15) * math.cos(a), my + (rr + 0.15) * math.sin(a),
                                                 ztop), ts["wall"], yaw=a + PI / 2)
                        if ts["merlon_cap"]:
                            nk.box((0.66, 0.46, 0.08), (cx + mx + (rr + 0.15) * math.cos(a),
                                                        my + (rr + 0.15) * math.sin(a), ztop + 0.8), ts["merlon_cap"],
                                   yaw=a + PI / 2)
                stage = ts["crenel_ring"] and (kind == "drum" or self.TS is not None) and zc > 6.5 and p["lod"] < 2
                if stage:
                    # the head's lantern stage: lit windows all round under the corbel
                    nw = 3
                    for i in range(nw):
                        a = (PI if f == 0 else 0.0) + PI * (i + 0.5) / nw
                        self.tower_window(cx, a, rr, zc - 2.0, 0.5, 1.3, ts, off)
                # windows on the shaft (both faces)
                floors = max(1, int((zc - 3.0) / 3.8))
                for k in range(floors):
                    zw = 2.6 + k * 3.8
                    if stage and zw + 1.3 > zc - 2.3:
                        continue
                    for a in ((-PI / 2,) if f == 0 else (PI / 2,)):
                        da = 0.0 if k % 2 == 0 else (0.55 if s > 0 else -0.55)
                        self.tower_window(cx, a + da, rr, zw, 0.45, 1.15, st, off)
                self.roof(cx, shape, rr, ztop, rk if rk != "crenel" else "flat",
                          rh if rk == p["roof"] else rr * {"cone": 2.2, "witch": 3.2, "dome": 1.8, "pyramid": 1.6}.get(rk, 0.0),
                          ts, f, off, seg)
            # banner and lantern anchors on the flank, both faces
            for f in (0, 1):
                st = self.S[f]
                yaw_f = 0.0 if f == 0 else PI
                zb = min(h * 0.42 - 0.3, h - 2.0)
                bw, bh = _clamp(r * 0.5, 0.7, 1.6), _clamp(h * 0.33, 1.6, 4.6)
                if p["banners"]:
                    mx, my = off(zb)
                    pos = Vector((cx + mx, self.sg(f) * (r + 0.12) + my, zb))
                    self.bracket(pos, f, bw, st)
                    self.out["banners"].append(dict(face="ab"[f], pos=pos, yaw=yaw_f, w=bw, h=bh))
                if p["lanterns"]:
                    a = (-PI / 2 if f == 0 else PI / 2) - s * (0.9 if f == 0 else -0.9)
                    mx, my = off(4.0)
                    base = Vector((cx + mx + (r + 0.02) * math.cos(a), my + (r + 0.02) * math.sin(a), 4.0))
                    dirv = Vector((math.cos(a), math.sin(a), 0))
                    self.lantern_arm(base, dirv, st, f)

    def tower_window(self, cx, a, r, z, w, h, st, off):
        n = Vector((math.cos(a), math.sin(a), 0))
        t = Vector((-math.sin(a), math.cos(a), 0))
        mx, my = off(z)
        O = Vector((cx + mx, my, 0)) + n * (r + 0.03)
        o = arch_outline("pointed" if st["arch"] in ("pointed",) else "round" if st["arch"] != "flat" else "flat",
                         w, h, 0, 1.1, 3)
        loop = [(x, zz + z) for x, zz in o["pts"]]
        panel([loop], O, t, (0, 0, 1), n, st["window"])
        if self.p["lod"] == 0:
            nk.box((w + 0.2, 0.15, 0.08), O + n * 0.05 + Vector((0, 0, z - 0.08)), st["trim"] or st["dress"],
                   yaw=a + PI / 2)

    def roof(self, cx, shape, r, z0, kind, rh, st, f, off, seg):
        mx, my = off(z0)
        base = (cx + mx, my, z0)
        re = r + 0.45
        mat = st["roof"]
        if kind in ("cone", "pyramid"):
            rr = r + 0.5 if kind == "cone" else r + 0.35
            ring_stack(shape, [(0, 0, rr, 0), (0, 0, rr * 0.82, rh * 0.12), (0, 0, 0.0, rh)], mat, base)
            ring_stack(shape, [(0, 0, rr + 0.02, -0.02), (0, 0, rr + 0.02, 0.12)], st["roof_trim"], base)
            if st["ribs"] and self.p["lod"] < 2 and kind == "cone":
                nrb = st["ribs"] // 2
                for i in range(nrb):
                    a = (PI if f == 0 else 0.0) + PI * (i + 0.5) / nrb
                    nk.tube([(base[0] + rr * 0.84 * math.cos(a), base[1] + rr * 0.84 * math.sin(a), z0 + rh * 0.12),
                             (base[0], base[1], z0 + rh)], 0.05, st["roof_trim"], sides=4)
            top = z0 + rh
            if f == 0:
                nk.cyl(0.05, 1.3, (base[0], base[1], top - 0.1), st["roof_trim"], seg=4)
                nk.sphere(0.22, (base[0], base[1], top + 0.35), st["roof_trim"], seg=6, rings=4)
                nk.cyl(0.08, 0.6, (base[0], base[1], top + 0.5), st["roof_trim"], seg=4, r2=0.0)
        elif kind == "witch":
            n = self.n(9, 5)
            bend = 0.32 * rh
            rings = []
            for i in range(n + 1):
                t = i / n
                rr = re * (1 - t) ** 1.15 * (1.0 if i else 1.06)
                rings.append((bend * t ** 2.4 * (1 if cx > 0 else -1), -bend * 0.4 * t ** 2.4, rr, rh * t))
            ring_stack(shape, rings, mat, base)
            ring_stack(shape, [(0, 0, re + 0.02, -0.02), (0, 0, re + 0.02, 0.12)], st["roof_trim"], base)
            if f == 0:
                tip = rings[-1]
                nk.sphere(0.14, (base[0] + tip[0], base[1] + tip[1], z0 + rh), st["lamp"], seg=6, rings=4)
        elif kind == "dome":
            # a ribbed (gored) dome on a collar: the gores swell between proud ribs so it reads ribbed from the air
            lod = self.p["lod"]
            dh = rh * 0.55
            nrb = (st["ribs"] or 0) // 2                                         # ribs on this half
            round_ = len(shape) > 4
            gilt = st.get("gilt", GILT)
            gore = DOME_GILT if (mat == gilt and nrb and round_ and lod < 2) else mat
            n = self.n(7, 4)
            if st["crenel_ring"] and round_:
                # inside a crenel ring: the dome stands back from the merlons on a short gilt-banded tambour
                rb, tb = r - 0.22, 0.5
                ring_stack(shape, [(0, 0, r + 0.05, 0.0), (0, 0, rb + 0.1, 0.02), (0, 0, rb + 0.1, tb - 0.12),
                                   (0, 0, rb + 0.2, tb - 0.06), (0, 0, rb + 0.2, tb + 0.04), (0, 0, rb, tb + 0.08)],
                           st["dress"], base)
                ring_stack(shape, [(0, 0, rb + 0.22, tb - 0.04), (0, 0, rb + 0.22, tb + 0.03)], gilt, base)
                base = (base[0], base[1], base[2] + tb - 0.08)
                z0 += tb - 0.08
                dh = max(dh, rb * 1.12)
            else:
                ring_stack(shape, [(0, 0, re, -0.1), (0, 0, re + 0.06, -0.04), (0, 0, re + 0.06, 0.1),
                                   (0, 0, re - 0.04, 0.16)], st["dress"], base)
                ring_stack(shape, [(0, 0, re + 0.08, 0.02), (0, 0, re + 0.08, 0.09)], gilt, base)
                rb = re - 0.06
            # profile: a slightly bulbous dome (widest a little above the collar) drawn in to a small neck
            prof = []
            for i in range(n + 1):
                t = i / n
                a = PI / 2 * t
                prof.append((rb * (math.cos(a) ** 0.85 * (1.0 + 0.07 * math.sin(PI * min(1.0, t * 2.2)))), 0.16 + dh * math.sin(a) ** 0.9))
            prof[-1] = (0.0, 0.16 + dh)
            if round_ and nrb and lod < 2:
                sub = 3 if lod == 0 else 2
                m = nrb * sub
                a0 = PI if f == 0 else 0.0
                verts, faces = [], []
                for (pr, pz) in prof:
                    for j in range(m + 1):
                        u = (j % sub) / sub
                        swell = 1.0 + 0.075 * math.sin(PI * u) if j % sub else 1.0
                        ang = a0 + PI * j / m
                        verts.append((base[0] + pr * swell * math.cos(ang), base[1] + pr * swell * math.sin(ang), z0 + pz))
                for k in range(n):
                    a_, b_ = k * (m + 1), (k + 1) * (m + 1)
                    for j in range(m):
                        if k == n - 1:
                            faces.append([a_ + j, a_ + j + 1, b_ + j])
                        else:
                            faces.append([a_ + j, a_ + j + 1, b_ + j + 1, b_ + j])
                nk.add(verts, faces, gore, None, False)
                # the ribs: proud gilt bands up the valleys (half ribs on the split line make whole ones with the other half)
                rw = 0.085 if lod == 0 else 0.1
                for j in range(nrb + 1):
                    ang = a0 + PI * j / nrb
                    c_, s_ = math.cos(ang), math.sin(ang)
                    pts = [(base[0] + (pr + 0.05) * c_, base[1] + (pr + 0.05) * s_, z0 + pz) for pr, pz in prof[:-1]]
                    pts.append((base[0] + 0.1 * c_, base[1] + 0.1 * s_, z0 + 0.16 + dh + 0.03))
                    if lod == 0:
                        nk.tube(pts, rw, gilt, sides=4)
                    else:
                        nk.tube(pts[::2] + ([pts[-1]] if (len(pts) - 1) % 2 else []), rw, gilt, sides=3)
            else:
                ring_stack(shape, [(0, 0, pr, pz) for pr, pz in prof], mat, base)
            if f == 0:
                top = z0 + 0.16 + dh
                tm = gilt if st["roof_trim"] == "marble" else st["roof_trim"]
                nk.cyl(0.26, 0.22, (base[0], base[1], top - 0.08), tm, seg=8, r2=0.16)
                nk.cyl(0.12, 0.3, (base[0], base[1], top + 0.12), tm, seg=6, r2=0.08)
                nk.sphere(0.27, (base[0], base[1], top + 0.62), tm, seg=8, rings=5)
                nk.sphere(0.13, (base[0], base[1], top + 0.98), tm, seg=6, rings=4)
                nk.cyl(0.06, 0.95, (base[0], base[1], top + 1.02), tm, seg=4, r2=0.0)
        else:  # flat (+ mast for neon styles)
            ring_stack(shape, [(0, 0, r + 0.2, 0), (0, 0, r + 0.2, 0.25)], st["dress"], base, top=True)
            if st["neon"]:
                ring_stack(shape, [(0, 0, r + 0.22, 0.08), (0, 0, r + 0.22, 0.16)], st["neon"][0], base)
                if f == 0:
                    nk.cyl(0.08, rh, (base[0], base[1], z0 + 0.25), "chrome", seg=6, r2=0.03)
                    for k in range(3):
                        nk.torus(0.3 - k * 0.07, 0.03, (base[0], base[1], z0 + 0.25 + rh * (0.45 + 0.18 * k)),
                                 st["neon"][k % 2], seg=12, sides=3)
                    nk.sphere(0.16, (base[0], base[1], z0 + 0.25 + rh), st["neon"][1], seg=8, rings=5)

    # ------------------------------------------------------------ fittings
    def bracket(self, pos, f, w, st):
        """Banner rod (gold) at the top of a banner slot; banner hangs below pos facing the face."""
        sg = self.sg(f)
        a = pos + Vector((-w / 2 - 0.12, 0, 0))
        b = pos + Vector((w / 2 + 0.12, 0, 0))
        nk.tube([a + Vector((0, sg * 0.12, 0.05)), b + Vector((0, sg * 0.12, 0.05))], 0.04,
                st["trim"] or st["dress"], sides=4)
        if self.p["lod"] == 0:
            for q in (a, b):
                nk.sphere(0.07, q + Vector((0, sg * 0.12, 0.05)), st["trim"] or st["dress"], seg=6, rings=4)

    def lantern_arm(self, base, dirv, st, f):
        tip = base + dirv * 0.6 + Vector((0, 0, 0.35))
        nk.tube([base, base + dirv * 0.3 + Vector((0, 0, 0.42)), tip], 0.035, "iron" if st["trim"] != BRASS else BRASS,
                sides=4)
        hang = tip - Vector((0, 0, 0.1))
        self.out["lanterns"].append(dict(face="ab"[f], pos=hang, yaw=0.0 if f == 0 else PI, kind=st["lantern"]))

    def face_fittings(self):
        """Lantern arms on the buttresses (or the portal jambs) and banner slots on the wall when no flanks."""
        p = self.p
        H = p["height"]
        for f in (0, 1):
            st = self.S[f]
            if p["lanterns"]:
                if st["buttress"]:
                    xs = [s * x for x in self.butt_x[:1] for s in (-1, 1)]
                    o = 0.55
                else:
                    a = self.O[f]["half"] + p["orders"] * 0.3 + 0.45
                    xs = [-a, a] if a < p["width"] / 2 - 0.2 else []
                    o = 0.05
                for u in xs:
                    zl = _clamp(self.O[f]["spring"] * 0.75, 2.8, 4.2) if st["lantern"] != "ship" else 2.9
                    base = self.P(f, u, o, zl)
                    self.lantern_arm(base, Vector((0, self.sg(f), 0)), st, f)
                if st["lantern"] == "ship":        # the ship's lantern hangs from the lintel
                    hz = self.O[f]["apex"] - 0.05
                    hang = self.P(f, 0, 0.45, hz - 0.35)
                    nk.tube([self.P(f, 0, 0.2, hz), self.P(f, 0, 0.45, hz), hang + Vector((0, 0, 0.05))], 0.03,
                            BRASS, sides=4)
                    self.out["lanterns"].append(dict(face="ab"[f], pos=hang, yaw=0.0 if f == 0 else PI, kind="ship",
                                                     big=True))
            if p["banners"] and p["flank"] == "none":
                spans = [s for s in self._solid_spans(f, 3.0) if s[1] - s[0] > 1.2]
                for a, b in (spans[0], spans[-1]) if spans else ():
                    u = (a + b) / 2
                    bw = _clamp((b - a) * 0.6, 0.7, 1.4)
                    pos = self.P(f, u, 0.06, H - 1.0)
                    self.bracket(pos, f, bw, st)
                    self.out["banners"].append(dict(face="ab"[f], pos=pos, yaw=0.0 if f == 0 else PI, w=bw,
                                                    h=_clamp(H * 0.4, 1.5, 4.0)))

    # ------------------------------------------------------------ stubs
    def stubs(self):
        p = self.p
        h, t = p["stub_h"], p["stub_t"]
        for s, L in ((-1, p["stub_l"]), (1, p["stub_r"])):
            if L <= 0:
                continue
            x0 = s * (self.fx if p["flank"] != "none" else p["width"] / 2 - 0.05)
            x1 = s * (self.outer_x + L)
            cx, w = (x0 + x1) / 2, abs(x1 - x0)
            nk.box((w, t, h), (cx, 0, 0), "stone_castle")
            nk.box((w, t + 0.14, 0.18), (cx, 0, h), "marble")
            nk.box((w, t + 0.18, 0.06), (cx, 0, h - 0.1), self.S[0]["gilt"])
            if p["lod"] < 2:
                nm = max(1, int(round(abs(x1 - self.outer_x * s) / 1.8)))
                lo = s * self.outer_x
                for i in range(nm):
                    u = lo + (x1 - lo) * (i + 0.5) / nm
                    nk.box((0.9, t, 0.85), (u, 0, h + 0.18), "stone_castle")
            self.out["colliders"].append(dict(type="box", cx=cx, cy=0.0, sx=w, sy=t + 0.1, z0=-0.5, z1=h + 1.1))
            if h >= 1.5:
                self.out["occluders"].append(dict(a=(x0 + s * 0.2, 0.0), b=(x1, 0.0), z0=0.0, z1=h))

    # ------------------------------------------------------------ dressing for previews
    def dress(self):
        for b in self.out["banners"]:
            st = self.S["ab".index(b["face"])]
            f = "ab".index(b["face"])
            sg = self.sg(f)
            w, h = b["w"], b["h"]
            pos = b["pos"]
            loop = [(-w / 2, 0), (w / 2, 0), (w / 2, -h), (0, -h + w * 0.45), (-w / 2, -h)]
            loop = [(x * (1 if f == 0 else -1), z) for x, z in loop]
            prism([loop], (pos.x, pos.y + sg * 0.1, pos.z), (1, 0, 0), (0, 0, 1), (0, sg, 0), 0.04, st["cloth"])
            em = [(0, -h * 0.42 + 0.3 * w), (0.22 * w, -h * 0.42), (0, -h * 0.42 - 0.3 * w), (-0.22 * w, -h * 0.42)]
            prism([em], (pos.x, pos.y + sg * 0.14, pos.z), (1, 0, 0), (0, 0, 1), (0, sg, 0), 0.03, st["trim"] or st["gilt"])
            nk.box((w + 0.04, 0.06, 0.1), (pos.x, pos.y + sg * 0.12, pos.z - 0.12), st["trim"] or st["gilt"])
        for L in self.out["lanterns"]:
            st = self.S["ab".index(L["face"])]
            q = L["pos"]
            big = 1.6 if L.get("big") else 1.0
            metal = BRASS if L["kind"] == "ship" else "iron" if L["kind"] in ("witch", "gothic") else "chrome"
            if L["kind"] == "neon":
                nk.cyl(0.09, 0.6, q - Vector((0, 0, 0.6)), st["lamp"], seg=6)
                continue
            if L["kind"] == "bulb":
                nk.sphere(0.2, q - Vector((0, 0, 0.25)), "bulb", seg=8, rings=5)
                continue
            nk.cyl(0.17 * big, 0.12, q - Vector((0, 0, 0.12)), metal, seg=6, r2=0.06)
            nk.cyl(0.15 * big, 0.42 * big, q - Vector((0, 0, 0.12 + 0.42 * big)), st["lamp"], seg=6)
            nk.cyl(0.19 * big, 0.08, q - Vector((0, 0, 0.2 + 0.42 * big)), metal, seg=6)

    # ------------------------------------------------------------ build
    def run(self):
        p = self.p
        self.layout()
        self.body()
        self.portal()
        self.side_doors()
        self.portcullis()
        self.crests()
        self.buttresses()
        self.parapet()
        self.flanks()
        self.face_fittings()
        self.stubs()
        if p["dress"]:
            self.dress()
        return self.results()

    def results(self):
        p, D = self.p, self.D
        W, H = p["width"], p["height"]
        a = self.O[0]["half"]
        bp = 0.6 if any(s["buttress"] for s in self.S) else 0.35
        out = self.out
        # colliders: the two solid wall piers (doors are closed glowing panels) and the flanks
        for s in (-1, 1):
            x0, x1 = s * (a + 0.05), s * W / 2
            out["colliders"].append(dict(type="box", cx=(x0 + x1) / 2, cy=0.0, sx=abs(x1 - x0), sy=D + 2 * bp,
                                         z0=-0.5, z1=H + 1.0))
            out["occluders"].append(dict(a=(x0 + s * 0.25, 0.0), b=(x1, 0.0), z0=0.0, z1=H - 0.2))
            if p["flank"] != "none":
                if p["flank"] == "square":
                    out["colliders"].append(dict(type="box", cx=s * self.fx, cy=0.0, sx=2 * p["flank_r"] + 0.6,
                                                 sy=2 * p["flank_r"] + 0.6, z0=-0.5, z1=p["flank_h"]))
                else:
                    out["colliders"].append(dict(type="circle", cx=s * self.fx, cy=0.0, r=p["flank_r"] + 0.3, z0=-0.5,
                                                 z1=p["flank_h"]))
                out["occluders"].append(dict(a=(s * (self.fx - p["flank_r"] * 0.6), 0.0),
                                             b=(s * (self.fx + p["flank_r"] * 0.6), 0.0), z0=0.0, z1=p["flank_h"] - 0.3))
        apex = max(self.O[0]["apex"], self.O[1]["apex"])
        if H - apex - 0.3 >= 1.5:
            out["occluders"].append(dict(a=(-a, 0.0), b=(a, 0.0), z0=apex + 0.2, z1=H - 0.2))
        for f in (0, 1):
            col = Vector((1, 0.75, 0.45))
            out["lights"].append(dict(pos=self.P(f, 0, 2.5, min(p["portal_h"] * 0.6, 5.5)), color=self.S[f]["color"],
                                      intensity=1.2, radius=16.0))
            for L in out["lanterns"]:
                if L["face"] == "ab"[f]:
                    out["lights"].append(dict(pos=L["pos"] - Vector((0, 0, 0.3)), color=self.S[f]["color"],
                                              intensity=0.7, radius=8.0))
            del col
        dep = D / 2 + bp + 0.4
        out["portal_local"] = {k: [(x, self.Y(f, 0.0), z) for x, z in (self.O[f]["pts"] if f == 0 else
                                                                       [(-x, z) for x, z in self.O[f]["pts"]])]
                               for f, k in ((0, "a"), (1, "b"))}
        out["apron_local"] = {"a": [(-a - 1, -dep), (a + 1, -dep), (a + 1, -dep - 4), (-a - 1, -dep - 4)],
                              "b": [(-a - 1, dep), (a + 1, dep), (a + 1, dep + 4), (-a - 1, dep + 4)]}
        out["passage_local"] = [(-a, -dep), (a, -dep), (a, dep), (-a, dep)]
        ox = self.outer_x + max(p["stub_l"], p["stub_r"])
        oy = max(D / 2 + bp, p["flank_r"] + 0.3 if p["flank"] != "none" else 0)
        out["footprint_local"] = [(-self.outer_x - p["stub_l"], -oy), (self.outer_x + p["stub_r"], -oy),
                                  (self.outer_x + p["stub_r"], oy), (-self.outer_x - p["stub_l"], oy)]
        del ox
        tops = [H + 1.0, p["flank_h"] + p["roof_h"] + 1.0 if p["flank"] != "none" else 0]
        tops += [H + g + 1.6 for g in p["gable"]]
        out["height_local"] = max(tops)
        return out


# ================================================================ parameters
def resolve(style="main", style_b=None, **kw):
    """Fill every parameter from the style presets and the portal; clamp to the documented ranges."""
    if style not in STYLES:
        raise ValueError(f"asset_gate: unknown style {style!r}; one of {sorted(STYLES)}")
    style_b = style_b or style
    if style_b not in STYLES:
        raise ValueError(f"asset_gate: unknown style_b {style_b!r}")
    S = STYLES[style]
    main = style == "main"
    params_given = set(kw)
    p = dict(style=style, style_b=style_b)
    pw = kw.pop("portal_w", None)
    p["portal_w"] = max(CLEAR_W, float(pw if pw is not None else 7.0))
    ph = kw.pop("portal_h", None)
    p["portal_h"] = max(CLEAR_H, float(ph if ph is not None else (9.0 if main else 2.0 + 0.85 * p["portal_w"])))
    p["arch"] = kw.pop("arch", None) or S["arch"]
    p["arch_b"] = kw.pop("arch_b", None) or (STYLES[style_b]["arch"] if style_b != style else p["arch"])
    for k in ("arch", "arch_b"):
        if p[k] not in ARCHES:
            raise ValueError(f"asset_gate: {k} must be one of {ARCHES}")
    p["side_doors"] = int(_clamp(kw.pop("side_doors", 1 if (main or p["portal_w"] >= 6.5) else 0), 0, 3))
    p["door_w"] = _clamp(float(kw.pop("door_w", 2.2 if main else 1.6)), 1.2, 3.5)
    dh = kw.pop("door_h", None)
    p["door_h"] = max(2.2, float(dh if dh is not None else max(2.6, 0.5 * p["portal_h"])))
    w = kw.pop("width", None)
    if w is None:
        w = p["portal_w"] + 2 * (1.2 + p["side_doors"] * (p["door_w"] + 1.0) + 0.6) if p["side_doors"] else \
            p["portal_w"] + 2 * 1.4
    p["width"] = _clamp(float(w), max(6.0, p["portal_w"] + 1.6), 40.0)
    p["sign"] = bool(kw.pop("sign", not main))
    p["sign_h"] = _clamp(float(kw.pop("sign_h", 0.9)), 0.5, 2.5)
    p["sign_w"] = _clamp(float(kw.pop("sign_w", min(p["portal_w"] * 0.8, 6.0))), 1.5, p["width"] - 1.0)
    p["orders"] = int(_clamp(kw.pop("orders", S["orders"]), 0, 4))
    p["crest_r"] = _clamp(float(kw.pop("crest_r", 0.95 if main else _clamp(p["portal_w"] * 0.1, 0.5, 1.0))), 0.4, 1.6)
    cr = kw.pop("crest", "default")
    crb = kw.pop("crest_b", "default")
    p["crest"] = [S["crest"] if cr == "default" else cr,
                  (STYLES[style_b]["crest"] if style_b != style else (S["crest"] if cr == "default" else cr))
                  if crb == "default" else crb]
    for c in p["crest"]:
        if c is not None and c not in CRESTS:
            raise ValueError(f"asset_gate: crest must be one of {CRESTS} or None")
    g = kw.pop("gable", None)
    p["gable"] = [_clamp(float(g if g is not None else S["gable"]), 0, 6),
                  _clamp(float(g if g is not None else STYLES[style_b]["gable"]), 0, 6)]
    # height: room for the portal, its orders, the sign and the crest (unless a gable takes the crest)
    h = kw.pop("height", None)
    if h is None:
        h = 11.0 if main else p["portal_h"] + 2.0 + (0.4 if p["sign"] else 0.0)
    p["height"] = _clamp(float(h), p["portal_h"] + 1.5, 30.0)
    p["depth"] = _clamp(float(kw.pop("depth", 1.2 if main else 1.6)), 0.6, 12.0)
    p["flank"] = kw.pop("flank", S["flank"])
    if p["flank"] not in FLANKS:
        raise ValueError(f"asset_gate: flank must be one of {FLANKS}")
    fr = kw.pop("flank_r", None)
    if fr is None:
        fr = 2.6 if main else _clamp(0.18 * p["height"], 1.3, 3.2) * (1.15 if p["flank"] == "drum" else 1.0)
        if p["flank"] == "square":
            fr *= 0.7
    if p["depth"] > 2.0 and p["flank"] in ("round", "drum") and "flank_r" not in params_given:
        fr = max(fr, p["depth"] / 2 + 0.4)
    p["flank_r"] = _clamp(float(fr), 0.8, 4.5)
    fh = kw.pop("flank_h", None)
    p["flank_h"] = max(p["height"] + 0.5, float(fh if fh is not None else
                                                p["height"] + (2.5 if main else 3.5 if p["flank"] != "drum" else 1.6)))
    rk = kw.pop("roof", None)
    roof_col = kw.pop("roof_color", None)
    if isinstance(rk, str) and rk.startswith("#"):      # roof="#rrggbb" is a colour, the kind stays the style's
        roof_col, rk = rk, None
    p["roof"] = rk or S["roof_kind"]
    if p["roof"] not in ROOFS:
        raise ValueError(f"asset_gate: roof must be one of {ROOFS}")
    rh = kw.pop("roof_h", None)
    p["roof_h"] = _clamp(float(rh if rh is not None else
                               p["flank_r"] * {"cone": 2.2, "witch": 3.2, "dome": 1.8, "pyramid": 1.6,
                                               "flat": 2.2 if S["neon"] else 0.0, "crenel": 0.0}[p["roof"]]), 0, 12)
    ts = kw.pop("tower_style", None)
    if ts is None:
        ts = "court" if (style != style_b and "court" in (style, style_b) and rk is None) else "a"
    ts = {"a": style, "b": style_b}.get(ts, ts)
    if ts not in STYLES:
        raise ValueError(f"asset_gate: tower_style must be None, 'a', 'b' or one of {sorted(STYLES)}")
    p["tower_style"] = ts
    p["tracery"] = int(_clamp(kw.pop("tracery", S["tracery"]), 0, 4))
    p["banners"] = bool(kw.pop("banners", True))
    p["lanterns"] = bool(kw.pop("lanterns", True))
    p["portcullis"] = kw.pop("portcullis", S["portcullis"])
    if p["portcullis"] not in ("open", "raised", "down"):
        raise ValueError("asset_gate: portcullis must be open | raised | down")
    stub = kw.pop("stub", 0.0)
    p["stub_l"] = _clamp(float(kw.pop("stub_l", stub)), 0, 40)
    p["stub_r"] = _clamp(float(kw.pop("stub_r", stub)), 0, 40)
    p["stub_h"] = _clamp(float(kw.pop("stub_h", 6.0)), 2, 12)
    p["stub_t"] = _clamp(float(kw.pop("stub_t", 0.8)), 0.4, 1.5)
    kw["roof_c"] = roof_col
    kw.setdefault("roof_c_b", kw.pop("roof_b", None))
    for k in ("gilt", "stone", "trim", "roof_c"):
        p[k] = kw.pop(k, None)
        p[k + "_b"] = kw.pop(k + "_b", p[k])
        for c in (p[k], p[k + "_b"]):
            if c is not None and not (isinstance(c, str) and c.startswith("#") and len(c) == 7):
                raise ValueError(f"asset_gate: {k} must be a '#rrggbb' colour")
    p["dress"] = bool(kw.pop("dress", False))
    p["lights"] = bool(kw.pop("lights", False))
    p["seed"] = int(kw.pop("seed", 0))
    p["lod"] = int(_clamp(kw.pop("lod", 0), 0, 2))
    if kw:
        raise TypeError(f"asset_gate: unknown parameters {sorted(kw)}")
    return p


# ================================================================ public API
def _w(M, v):
    w = M @ Vector(v)
    return (round(w.x, 3), round(w.y, 3), round(w.z, 3))


def build(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """Build a gate (see the module docstring for parameters, facing and returns)."""
    p = resolve(**params)
    g = _Gate(p)
    with A.capture() as cap:
        out = g.run()
    M = A.frame(x, y, z, yaw, scale)
    A.emit(cap, M, False, group)
    tris = A.tris(cap)
    W2 = lambda q: _w(M, q)                                   # noqa: E731
    W2d = lambda q: W2((q[0], q[1], 0))[:2]                   # noqa: E731
    sc = scale

    def col(c):
        cpos = W2d((c["cx"], c["cy"]))
        d = dict(c, cx=cpos[0], cy=cpos[1], z0=round(z + c["z0"] * sc, 3), z1=round(z + c["z1"] * sc, 3))
        if c["type"] == "box":
            d.update(sx=round(c["sx"] * sc, 3), sy=round(c["sy"] * sc, 3), yaw=round(yaw, 4))
        else:
            d["r"] = round(c["r"] * sc, 3)
        return d

    res = dict(
        tris=tris,
        height=round(out["height_local"] * sc, 2),
        facing=dict(a=round(yaw, 4), b=round(yaw + PI, 4)),
        footprint=[W2d(q) for q in out["footprint_local"]],
        portal=dict(a=[W2(q) for q in out["portal_local"]["a"]], b=[W2(q) for q in out["portal_local"]["b"]],
                    width=p["portal_w"] * sc, height=p["portal_h"] * sc,
                    spring=round(min(g.O[0]["spring"], g.O[1]["spring"]) * sc, 2), clear=(CLEAR_W, CLEAR_H)),
        apron={k: [W2d(q) for q in v] for k, v in out["apron_local"].items()},
        passage=[W2d(q) for q in out["passage_local"]],
        colliders=[col(c) for c in out["colliders"]],
        occluders=[dict(a=W2d(o["a"]), b=W2d(o["b"]), z0=round(z + o["z0"] * sc, 2), z1=round(z + o["z1"] * sc, 2))
                   for o in out["occluders"]],
        banners=[dict(b, pos=W2(b["pos"]), yaw=round(yaw + b["yaw"], 4), w=b["w"] * sc, h=b["h"] * sc)
                 for b in out["banners"]],
        lanterns=[dict(L, pos=W2(L["pos"]), yaw=round(yaw + L["yaw"], 4)) for L in out["lanterns"]],
        sign={k: dict(v, pos=W2(v["pos"]), yaw=round(yaw + (0 if k == "a" else PI), 4), w=v["w"] * sc, h=v["h"] * sc)
              for k, v in out["sign"].items()} or None,
        crest={k: W2(v) for k, v in out["crest"].items()},
        lights=[dict(L, pos=W2(L["pos"])) for L in out["lights"]],
        params=p,
    )
    if p["lights"]:
        for L in res["lights"]:
            nk.light(L["pos"], L["color"], L["intensity"], L["radius"])
    return res


def register(g, colliders=True, occluders=True, lights=False):
    """Convenience for land scripts: turn a build() result into nk colliders, occluders and lights."""
    if colliders:
        for c in g["colliders"]:
            if c["type"] == "box":
                nk.collider_box(c["cx"], c["cy"], c["sx"], c["sy"], c["yaw"], z0=c["z0"], z1=c["z1"])
            else:
                nk.collider_circle(c["cx"], c["cy"], c["r"], z0=c["z0"], z1=c["z1"])
    if occluders:
        for o in g["occluders"]:
            nk.occluder(o["a"], o["b"], o["z0"], o["z1"])
    if lights:
        for L in g["lights"]:
            nk.light(L["pos"], L["color"], L["intensity"], L["radius"])


def portal_gate(pid, side_a, **params):
    """A gate on a park.PORTALS opening: face A toward the land `side_a`, the other land's style on face B
    (styles named after lands). Width from PORTALS, z from park.base."""
    pt = park.portal(pid)
    za, zb = pt["zones"]
    other = zb if side_a == za else za
    # the border runs N-S when the two lands sit east/west of it, else E-W; face A looks into side_a
    cx, cy = pt["x"], pt["y"]
    probe = {(1, 0): (cx + 3, cy), (-1, 0): (cx - 3, cy), (0, 1): (cx, cy + 3), (0, -1): (cx, cy - 3)}
    d = next(k for k, v in probe.items() if park.inside(side_a, *v) and not park.inside(other, *v))
    yaw = math.atan2(d[0], -d[1])
    params.setdefault("portal_w", pt["width"])
    params.setdefault("style", side_a)
    params.setdefault("style_b", other)
    return build(cx, cy, pt["z"], yaw, **params)


# ================================================================ preview
def _preview(outdir):
    import bpy
    os.makedirs(outdir, exist_ok=True)
    report = []

    def setup(lo, hi, res, sky=1.0):
        """Dusk: dim violet sky, a cool moon key, a warm low rim from behind; the gate's own lights do the rest."""
        sc = bpy.context.scene
        w = bpy.data.worlds.new("w")
        sc.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (0.10, 0.06, 0.23, 1)
        bg.inputs["Strength"].default_value = 0.55 * sky
        for name, e, col, rot in (("moon", 0.55, (0.72, 0.7, 1.0), (52, 0, -28)),
                                  ("dusk", 0.5, (1.0, 0.55, 0.42), (78, 0, 160))):
            sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
            sun.data.energy, sun.data.color = e, col
            sun.rotation_euler = tuple(math.radians(v) for v in rot)
            sc.collection.objects.link(sun)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        sc.render.engine = "BLENDER_EEVEE"
        try:
            sc.eevee.taa_render_samples = 32
            sc.eevee.shadow_pool_size = "1024"
        except (AttributeError, TypeError):
            pass
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.view_settings.view_transform = "AgX"
        try:
            sc.view_settings.look = "AgX - Medium High Contrast"
        except Exception:  # noqa: BLE001
            pass
        return cam, (lo + hi) / 2, max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)

    def add_lights(res_list):
        sc = bpy.context.scene
        for r in res_list:
            for L in r["lights"]:
                ob = bpy.data.objects.new("gl", bpy.data.lights.new("gl", "POINT"))
                h = L["color"].lstrip("#")
                ob.data.color = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
                ob.data.energy = 650 * L["intensity"] * (L["radius"] / 14) ** 2
                ob.data.shadow_soft_size = 0.3
                ob.location = L["pos"]
                sc.collection.objects.link(ob)
            # the forecourt's lamp posts, both sides (lamp every 8 m in the park)
            for k in ("a", "b"):
                ap = r["apron"][k]
                for q in (ap[2], ap[3]):
                    ob = bpy.data.objects.new("fl", bpy.data.lights.new("fl", "POINT"))
                    ob.data.color = (1.0, 0.74, 0.45)
                    ob.data.energy = 350
                    ob.location = (q[0] + (q[0] - (ap[0][0] + ap[1][0]) / 2) * 0.6, q[1], 4.2)
                    sc.collection.objects.link(ob)

    def ground(lo, hi, pad):
        A._ground(lo, hi, pad)

    # 1) the showpiece: front (outside the park, face A) and back (inside, face B), 3/4, top, far
    nk.reset()
    with A.capture() as cap:
        r = build(0, 0, 0, 0.0, style="main", depth=1.2, stub=6.0, dress=True)
    lo, hi = A._bounds(cap)
    A.emit(cap, A.frame(0, 0, 0))
    report.append(("main", r["tris"]))
    print(f"GATE main: {r['tris']} tris, height {r['height']}")
    ground(lo, hi, 18.0)
    nk.build()
    cam, c, size = setup(lo, hi, (1600, 1000))
    add_lights([r])
    A._shoot(cam, (0, -30, 2.2), (0, 0, 6.8), os.path.join(outdir, "gate_main_front.png"), lens=30)
    A._shoot(cam, (0, 30, 2.2), (0, 0, 6.8), os.path.join(outdir, "gate_main_back.png"), lens=30)
    A._shoot(cam, (18, -24, 9), (0, 0, 6.5), os.path.join(outdir, "gate_main_threequarter.png"), lens=32)
    A._shoot(cam, (0, -9, 2.0), (0, 0, 7.5), os.path.join(outdir, "gate_main_close.png"), lens=24)
    A._shoot(cam, (0, -0.01, 60), (0, 0, 0), os.path.join(outdir, "gate_main_top.png"), lens=35)
    A._shoot(cam, (25, -140, 30), (0, 0, 7), os.path.join(outdir, "gate_main_far150m.png"), lens=50)

    # 2) the six land styles side by side (portal 7 m), face A
    def row(name, items, cam_back=1.0, two_sided=False):
        nk.reset()
        x = 0.0
        results = []
        allb = [Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))]
        labels = []
        for label, kw in items:
            with A.capture() as vc:
                rr = build(0, 0, kw.pop("_z", 0.0), 0.0, dress=True, **kw)
            vlo, vhi = A._bounds(vc)
            ox = x - vlo.x
            A.emit(vc, A.frame(ox, 0, 0))
            for L in rr["lights"]:
                L["pos"] = (L["pos"][0] + ox, L["pos"][1], L["pos"][2])
            rr["apron"] = {k: [(q[0] + ox, q[1]) for q in v] for k, v in rr["apron"].items()}
            results.append(rr)
            report.append((label, rr["tris"]))
            labels.append((f"{label}  {rr['tris']} tris", (ox + (vlo.x + vhi.x) / 2, vlo.y - 1.5, 0.1)))
            allb[0] = Vector((min(allb[0].x, vlo.x + ox), min(allb[0].y, vlo.y), 0))
            allb[1] = Vector((max(allb[1].x, vhi.x + ox), max(allb[1].y, vhi.y), max(allb[1].z, vhi.z)))
            x += (vhi.x - vlo.x) + 3.0
        ground(allb[0], allb[1], 12.0)
        nk.build()
        for text, pos in labels:
            A._label(text, pos, 0.9)
        cam, c, size = setup(allb[0], allb[1], (3000, 900), sky=1.5)
        add_lights(results)
        span = allb[1].x - allb[0].x
        d = span * 1.0 * cam_back
        A._shoot(cam, (c.x, -d, 6), (c.x, 0, allb[1].z * 0.42), os.path.join(outdir, f"gate_{name}.png"), lens=35)
        if two_sided:
            A._shoot(cam, (c.x, d, 6), (c.x, 0, allb[1].z * 0.42), os.path.join(outdir, f"gate_{name}_back.png"),
                     lens=35)

    # 1b) the hub gatehouse call itself: depth 6.5, vaulted passage
    nk.reset()
    with A.capture() as cap:
        r = build(0, 0, 0, 0.0, style="main", depth=6.5, dress=True)
    lo, hi = A._bounds(cap)
    A.emit(cap, A.frame(0, 0, 0))
    report.append(("main gatehouse depth 6.5", r["tris"]))
    ground(lo, hi, 18.0)
    nk.build()
    cam, c, size = setup(lo, hi, (1600, 1000))
    add_lights([r])
    A._shoot(cam, (-20, 26, 8), (0, 0, 6), os.path.join(outdir, "gate_main_gatehouse_back34.png"), lens=30)
    A._shoot(cam, (0, -2.5, 1.7), (0, 6, 3.5), os.path.join(outdir, "gate_main_gatehouse_passage.png"), lens=22)

    row("lands", [(s, dict(style=s)) for s in ("hub", "court", "hexwood", "circuit", "lagoon", "revue")])
    # 3) parameter sets: two-faced gates and family variety
    row("variants", [
        ("hub|hexwood two-faced", dict(style="hub", style_b="hexwood")),
        ("court gate 10 m, drum, 2 doors", dict(style="court", portal_w=10, side_doors=2)),
        ("postern 6 m square, flat", dict(style="hub", portal_w=6, flank="square", roof="pyramid", arch="flat")),
        ("circuit|lagoon, portcullis down", dict(style="circuit", style_b="lagoon", portal_w=6, portcullis="down")),
        ("revue 3x3.2 min, no flanks", dict(style="revue", portal_w=3, portal_h=3.2, flank="none", side_doors=0)),
        ("main lod 2", dict(style="main", lod=2)),
        ("hub|court (the park's court_gate), lod 1", dict(style="hub", style_b="court", portal_w=10, lod=1,
                                                         stone="#c9a878", stone_b=None)),
    ], two_sided=True)
    with open(os.path.join(outdir, "gate_tris.txt"), "w") as fh:
        for k, v in report:
            fh.write(f"{k}\t{v}\n")


if __name__ == "__main__":
    out = A.preview_dir()
    if out:
        _preview(out)
