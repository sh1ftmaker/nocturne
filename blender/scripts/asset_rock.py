"""asset_rock: NOCTURNE's shared parametric rock and cliff kit (one look for the whole park).

Coordinates are park/Blender: +X east, +Y north, +Z up, metres. Every generator adds geometry ONLY through
nk.add (flat-shaded, bucketed per material and 24 m chunk) and returns a dict of anchors. No colliders, walk
surfaces, marks or lights are added (except nk.occluder when occlude=True): the land registers what it needs
from the returned polygons. Same seed + same parameters -> same rock. All relief is a WORLD-SPACE field
(Voronoi rock columns in plan x strata bands in z x noise), so two cliffs drawn with the same seed meet
seamlessly, any length tiles, closed loops have no seam and concave/convex corners are continuous.

Faces: a cliff faces the RIGHT of its direction of travel (side="right") or the left (side="left").
For a counter-clockwise basin outline seen from inside use side="left" (basin() works this out itself).
nk yaw convention for the standalone helpers and build(): facing vector = (sin yaw, -cos yaw), yaw 0 faces -Y.

Triangle cost (res = 0.2 * 2**lod metres grid; flat-shaded):
    lod 0 ~ 55-60 tris per m^2 of visible face, lod 1 ~ 14 (a quarter), lod 2 ~ 3.5 (backdrops, skirts).

Palettes (palette=): "lagoon" wet grey-teal, "hexwood" purple-black + moss, "court" pale ivory,
"circuit" dark basalt, "hub" warm sandstone, "park" neutral grey-violet for skirts under any land, "revue"
(alias "pale") lighter grey-violet #6e6878 whose names carry the colour (rock_revue__c6e6878, ..._top__c6e6878:
the game colours rock by name, so this is what makes it lighter there too); or a dict
overriding any of base/mid/top/moss/dressed/mortar colours (+ "name"). Materials: rock_<pal>_base (dark,
foot, wet), rock_<pal> (face), rock_<pal>_top (lit crest, shelves, skull bone), rock_<pal>_moss,
rock_<pal>_dressed / _mortar (walls), rock_cave (near-black depth), rock_vine, rock_bloom, rock_glow_<hex>.

Public API (all keyword arguments optional unless noted; ranges are the tested ones):

cliff(path, height=10, z0=0, closed=False, side="right", anchor="foot", seed=1, palette="lagoon",
      batter=0.08 (-0.3..0.6, m back per m up), overhang=0 (0..3 m outward bulge near top),
      strata=None (band count) | strata_thickness=2.4 (0.8..5 m), strata_dip=0.1 (0..0.3),
      ledges=0.1 (0..0.6 share of blocks with a ledge), ledge_depth=0.9 (0.3..3 m),
      cracks=0.3 (0..1), crack_depth=0.55, facet=4.0 (1.5..8 m column/block width), relief=0.8 (0..2 m),
      noise=0.08 (0..0.6 m), noise_scale=3.0 (0.8..8 m), buttress=11 (0 or 6..20 m between buttress
      columns), fissure=1.3 (0..3 m deep vertical clefts between them), shade="flat" (painterly facets; "smooth"
      for big close walls: tilted strata never stair-step; basin() defaults to smooth), top_rough=None (m the crest rises),
      cap=1.5 (m of top behind the crest, 0 = none), sink=0.8, talus=0.5, smooth=0 (Chaikin passes),
      back=False (also build the rear face), moss=None, vines=0 (0..1), openings=[...], lod=0, res=None,
      group=None, occlude=False, planted=None, ledge_width=2.2)
    ledges as a LIST (or planted=[...]) = planted ledges: ledges=[-5, -11] cuts two continuous benches 5 and
    11 m below the top (z < 0 below the top, z >= 0 above the foot; dicts {"z", "width" 1.2..3 (ledge_width),
    "span" (s0, s1), "level" True}): soil top, broken rock kerb, corbel; ~7 tris/m (lod 2), ~10 (lod 0/1).
    Planting anchors come back as result["planting"] (see _planted_ledges). A number keeps its old meaning.
    path: [(x, y)] or [(x, y, z)]; z (or z0: number, list per vertex or f(x, y)) is the FOOT, or the TOP when
    anchor="top" (a skirt hanging below a wall line). height: number, list per vertex or f(x, y).
    openings: dicts {"kind": "skull"|"cave"|"portal"|"stair", "s": arclength m, "z": m above foot, ...}
    (see _SkullOp, _CaveOp, _StairOp). Returns {tris, crest, top_edge, foot, ledges[{pos, normal, length,
    depth, points}], openings[...], occluders, length, frame, planting[{z, width, length, span, points, normal,
    polygon, segments}] (one per planted ledge; [] when none)}.
basin(outline, depth=10, floor=0, tiers=[{"z", "width", "span"}], openings=[...], **cliff_kw)
    closed oval/any outline at the floor; depth number or f(x, y); tiers = walkable shelves (width >= 3 m)
    over the whole ring or an arclength span; returns walls, shelves (polygons + z), rim, floor outline.
crag(x, y, z=0, width=14, depth=None, height=40, shape="spire"|"mesa"|"shoulder", peaks=3, taper=None, ...)
outcrop(x, y, z=0, width=16, depth=None, height=8, shape="shoulder", boulders=6, ...)
boulder(x, y, z, size=1.5, shape=None (0 block, 1 slab, 2 shard, 3 split, 4 lump), sink=0.25, ...)
boulders(points=None | area=(x0, y0, x1, y1), count=12, size=(0.6, 2.5), sink=0.25, ground=None, ...)
cave_mouth(x, y, z, yaw=0, width=6, height=5, depth=10, skull=False, ...): standalone panel with an opening.
rock_arch(a, b, width=4, thick=2.2, rise=8, ...): natural arch from foot a to foot b (3D points).
tunnel(path, width=3.6, height=3.8, shell=2.0, ...): rock tunnel, >= 3.0 x 3.2 m clear (mascots 2.45 m).
stair_cut(x, y, z_low, z_high, yaw=0, width=3.2, ...): standalone panel with steps hewn into it.
retaining_wall(path, height=4, side="right", buttress=6.0, coping=0.35, palette="hub", ...)
build(x, y, z, yaw=0, scale=1, group=None, kind="crag", **opts): ASSETS.md entry point.

Preview: blender -b --factory-startup -P blender/scripts/asset_rock.py -- --preview <dir>
"""
import bisect
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402

PI, TAU = math.pi, math.tau
CHUNK = nk.CHUNK
CLEAR_W, CLEAR_H, MASCOT_H = 3.0, 3.2, 2.45   # README "One scale": 3 m clear width, 3.2 m clear height
RISE, GOING = 0.16, 0.32                     # README stairs: 0.16 m risers

# ------------------------------------------------------------------------------------------- palettes
PALETTES = {
    # base: foot / wet / shade, mid: the face, top: lit crests and shelves, rb/rm: roughness base/mid
    "lagoon": dict(base="#1c2d33", mid="#3e5a5f", top="#8fb0aa", moss="#2f5c44", dressed="#7b8f8c",
                   mortar="#18232a", rb=0.18, rm=0.45, moss_default=0.25),
    "hexwood": dict(base="#120d18", mid="#2e2438", top="#5f4f6e", moss="#3f5f2a", dressed="#4a3f55",
                    mortar="#0f0b14", rb=0.6, rm=0.8, moss_default=0.45),
    "court": dict(base="#8b8379", mid="#c6bcaa", top="#efe7d5", moss="#62703f", dressed="#e2d8c6",
                  mortar="#7a7268", rb=0.7, rm=0.7, moss_default=0.08),
    "circuit": dict(base="#0f0e15", mid="#25232f", top="#4f4a5f", moss="#36452f", dressed="#3a3744",
                    mortar="#0c0b10", rb=0.4, rm=0.7, moss_default=0.1),
    "hub": dict(base="#5a3c2a", mid="#9c7450", top="#d8b688", moss="#4e5b2e", dressed="#c9a67b",
                mortar="#47311f", rb=0.8, rm=0.85, moss_default=0.12),
    "park": dict(base="#2a2531", mid="#5a5464", top="#958ea0", moss="#3b4d33", dressed="#8a8294",
                 mortar="#211d27", rb=0.6, rm=0.8, moss_default=0.15),
    # lighter grey-violet for big outer faces that go plum under the night ambient (Revue's south cliff). The
    # game colours rock by NAME, so a palette with "tint" writes its face colour into the names
    # (rock_revue__c6e6878, rock_revue_top__c6e6878, ...: docs/materials/AUTHORING.md name grammar).
    "revue": dict(name="revue", tint="#6e6878", base="#39343f", mid="#6e6878", top="#b4acbf", moss="#4b6140",
                  dressed="#a79fb2", mortar="#2c2832", rb=0.6, rm=0.8, moss_default=0.18),
}
PALETTES["pale"] = PALETTES["revue"]


def mats(palette="lagoon"):
    """Register the palette's materials with nk and return their names."""
    if isinstance(palette, dict):
        P = dict(PALETTES["park"])
        P.update(palette)
        key = P.get("name", "custom")
    else:
        P = PALETTES[palette]
        key = P.get("name", palette)
    pre = f"rock_{key}"
    sfx = "__c" + P["tint"].lstrip("#").lower() if P.get("tint") else ""
    nk.mat_def(pre + "_base" + sfx, P["base"], P["rb"])
    nk.mat_def(pre + sfx, P["mid"], P["rm"])
    nk.mat_def(pre + "_top" + sfx, P["top"], 0.85)
    nk.mat_def(pre + "_moss" + sfx, P["moss"], 0.95)
    nk.mat_def(pre + "_dressed", P["dressed"], 0.8)
    nk.mat_def(pre + "_mortar", P["mortar"], 0.9)
    nk.mat_def("rock_cave", "#040306", 0.95)
    nk.mat_def("rock_vine", "#203d29", 0.85)
    nk.mat_def("rock_bloom", "#e0479a", 0.8, emit="#e0479a", strength=0.35)
    return dict(base=pre + "_base" + sfx, mid=pre + sfx, top=pre + "_top" + sfx, moss=pre + "_moss" + sfx,
                dressed=pre + "_dressed", mortar=pre + "_mortar", cave="rock_cave", vine="rock_vine",
                bloom="rock_bloom", moss_default=P.get("moss_default", 0.15), key=key, pal=P)


def glow_mat(color="#40ffd0", strength=6.0, tag=""):
    """Emissive rock-glow material (the name holds 'glow': the light module blooms it, the material library
    leaves it alone). tag = a suffix for a second brightness of the same colour ("dim", "cave")."""
    name = "rock_glow_" + color.lstrip("#").lower() + ("_" + tag if tag else "")
    nk.mat_def(name, color, 0.4, emit=color, strength=strength)
    return name


def _res(lod, res=None):
    return res if res else 0.25 * (2 ** lod)


# ------------------------------------------------------------------------------------------- noise
_MASK = 0xffffffff


def _hash(a, b, c, s):
    h = (a * 0x8da6b343 + b * 0xd8163841 + c * 0xcb1ab31f + s * 0x165667b1 + 0x9e3779b9) & _MASK
    h ^= h >> 15
    h = (h * 0x2c1b3c6d) & _MASK
    h ^= h >> 12
    h = (h * 0x297a2d39) & _MASK
    h ^= h >> 15
    return h / 4294967296.0


def _vn(x, y, z, s):
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    ux, uy, uz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    h = _hash
    a = h(ix, iy, iz, s)
    b = h(ix + 1, iy, iz, s)
    c = h(ix, iy + 1, iz, s)
    d = h(ix + 1, iy + 1, iz, s)
    e = h(ix, iy, iz + 1, s)
    f = h(ix + 1, iy, iz + 1, s)
    g = h(ix, iy + 1, iz + 1, s)
    k = h(ix + 1, iy + 1, iz + 1, s)
    x0 = a + (b - a) * ux
    x1 = c + (d - c) * ux
    x2 = e + (f - e) * ux
    x3 = g + (k - g) * ux
    y0 = x0 + (x1 - x0) * uy
    y1 = x2 + (x3 - x2) * uy
    return y0 + (y1 - y0) * uz


def _fbm(x, y, z, s, octaves=3):
    amp, tot, norm = 1.0, 0.0, 0.0
    for o in range(octaves):
        tot += amp * (_vn(x, y, z, s + o * 101) * 2 - 1)
        norm += amp
        amp *= 0.5
        x, y, z = x * 2.03, y * 2.03, z * 2.03
    return tot / norm


_sites = {}


def _site(cx, cy, s):
    k = (cx, cy, s)
    v = _sites.get(k)
    if v is None:
        v = _sites[k] = (cx + 0.1 + 0.8 * _hash(cx, cy, 7, s), cy + 0.1 + 0.8 * _hash(cx, cy, 13, s))
    return v


def _vor(x, y, cell, s):
    """Voronoi cell id in plan and the distance (m) to the nearest cell edge."""
    gx, gy = x / cell, y / cell
    ix, iy = math.floor(gx), math.floor(gy)
    d1 = d2 = 1e9
    best = sec = (ix, iy)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            px, py = _site(ix + dx, iy + dy, s)
            d = (px - gx) ** 2 + (py - gy) ** 2
            if d < d1:
                d2, d1, sec, best = d1, d, best, (ix + dx, iy + dy)
            elif d < d2:
                d2, sec = d, (ix + dx, iy + dy)
    return best, (math.sqrt(d2) - math.sqrt(d1)) * cell * 0.5, sec


def _ss(e0, e1, x):
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


class Field:
    """World-space rock relief: offset (m, + = out of the face) at a world point. Rock columns are Voronoi
    cells in plan (the sheets' vertical jointing), grouped into buttresses every ~'buttress' m with deep
    vertical fissures between them; strata are dipping, faulted world-z bands (each buttress shifts them),
    blocks are (column, band) pairs with their own offset and tilt, edges bevelled so nothing aliases; some
    blocks carry a ledge of varying depth. Same parameters -> same field everywhere: calls join seamlessly."""

    def __init__(self, seed=1, facet=4.0, relief=0.8, strata_thickness=2.4, strata_dip=0.1, groove=0.18,
                 ledges=0.1, ledge_depth=0.9, cracks=0.3, crack_depth=0.55, noise=0.22, noise_scale=1.8,
                 buttress=11.0, fissure=1.3):
        self.s = int(seed)
        self.facet, self.relief, self.th = max(0.5, facet), relief, max(0.3, strata_thickness)
        self.groove, self.ledges, self.ledge_depth = groove, ledges, ledge_depth
        self.cracks, self.crack_depth, self.noise, self.ns = cracks, crack_depth, noise, max(0.3, noise_scale)
        self.bcell, self.fissure = buttress, fissure
        R = random.Random(self.s * 7919 + int(self.th * 1000))
        z, b = -500.0 + R.random() * self.th, []
        while z < 1200:
            b.append(z)
            z += self.th * R.uniform(0.6, 1.45)
        self.bounds = b
        a = R.uniform(0, TAU)
        self.dx, self.dy = strata_dip * math.cos(a), strata_dip * math.sin(a)

    def band(self, x, y, z, shift=0.0):
        zw = z + shift + self.dx * x + self.dy * y + 0.6 * self.th * _fbm(x / 7.0, y / 7.0, z / 20.0, self.s + 5, 2)
        k = bisect.bisect_right(self.bounds, zw) - 1
        return k, zw

    def _block(self, cell, k, x, y, zw):
        """Offset of one rock block (column cell x strata band): a tilted, turned plane."""
        s, rl = self.s, self.relief
        cx, cy = cell
        lo, hi = self.bounds[k], self.bounds[k + 1]
        f = (zw - lo) / (hi - lo)
        d = rl * 1.3 * (_hash(cx, cy, 0, s + 3) - 0.5) * 2          # whole column
        d += rl * 0.45 * (_hash(cx, cy, k, s) - 0.5) * 2           # block
        sx, sy = _site(cx, cy, s)
        gx = (_hash(cx, cy, k // 2, s + 6) - 0.5) * 1.2
        gy = (_hash(cx, cy, k // 2, s + 7) - 0.5) * 1.2
        d += rl * 0.9 * ((x / self.facet - sx) * gx + (y / self.facet - sy) * gy) * 2
        d += rl * 0.5 * (_hash(cx, cy, k, s + 1) - 0.5) * (f - 0.5) * 2
        return d

    def __call__(self, x, y, z):
        """-> (offset, on_ledge_lip, band index)"""
        s = self.s
        rl = self.relief
        shift, d = 0.0, 0.0
        if self.bcell > 0:
            bc, eb, _ = _vor(x, y, self.bcell, s + 50)
            hb = _hash(bc[0], bc[1], 5, s)
            shift = self.th * 1.1 * (hb - 0.5)                                       # faulted strata
            d += rl * 1.6 * _ss(0.2, 3.0, eb) * (0.4 + 0.6 * _hash(bc[0], bc[1], 6, s))  # buttress column
            d -= self.fissure * _ss(1.0, 0.0, eb)                                    # fissure between
        cell, edge, cell2 = _vor(x, y, self.facet, s)
        k, zw = self.band(x, y, z, shift)
        lo, hi = self.bounds[k], self.bounds[k + 1]
        th = hi - lo
        f = (zw - lo) / th
        # large form: bays and bellies 10-20 m across, so no wall is a plane
        d += 1.8 * rl * _fbm(x / 13.0, y / 13.0, z / 17.0, s + 1, 2)
        # blocks, bevelled: blend with the neighbour band / cell within wb / wc of the joint
        wb, wc = 0.5, 0.4
        kn, tb = k, 1.0
        if f * th < wb:
            kn, tb = k - 1, 0.5 + 0.5 * f * th / wb
        elif (1 - f) * th < wb:
            kn, tb = k + 1, 0.5 + 0.5 * (1 - f) * th / wb

        def col(c):
            v = self._block(c, k, x, y, zw)
            return v if tb >= 1.0 else self._block(c, kn, x, y, zw) + (v - self._block(c, kn, x, y, zw)) * tb
        v = col(cell)
        if edge < wc:
            tc = 0.5 + 0.5 * edge / wc
            v2 = col(cell2)
            v = v2 + (v - v2) * tc
        d += v
        if f * th < 0.35 and _hash(k, 0, 1, s + 8) < 0.25:
            d -= self.groove * (1 - f * th / 0.35)
        cx, cy = cell
        if edge < 0.3 and _hash(cx, cy, k, s + 4) < self.cracks:
            d -= self.crack_depth * (1 - edge / 0.3)
        lip = False
        if _hash(cx, cy, k, s + 2) < self.ledges and th > 0.7:
            depth = self.ledge_depth * (0.45 + 1.1 * _hash(cx, cy, k, s + 12))
            lt = min(0.5, (0.4 + 0.6 * _hash(cx, cy, k, s + 13)) / th)
            ramp = min(0.35, 0.8 / th)
            top = _ss(0.0, 1.0, (1 - f) * th / 0.55)   # bevel the shelf edge over ~2 rows (no aliasing)
            if f > 1 - lt:
                d += depth * top
                lip = top > 0.5
            elif f > 1 - lt - ramp:
                e = (f - (1 - lt - ramp)) / ramp
                d += depth * e * e * (3 - 2 * e)
        if self.noise:
            n = self.ns
            d += self.noise * _fbm(x / n, y / n, z / n, s + 9, 3)
        return d, lip, k


def _nearest_on(P, x, y):
    """Nearest point on closed polygon P to (x, y)."""
    best, bp, n = 1e18, (x, y), len(P)
    for i in range(n):
        x1, y1 = P[i]
        x2, y2 = P[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy or 1e-12
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
        qx, qy = x1 + t * dx, y1 + t * dy
        d = (x - qx) ** 2 + (y - qy) ** 2
        if d < best:
            best, bp = d, (qx, qy)
    return bp


def _densify(P, step):
    out, n = [], len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        m = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step)))
        out += [(a[0] + (b[0] - a[0]) * k / m, a[1] + (b[1] - a[1]) * k / m) for k in range(m)]
    return out


# ------------------------------------------------------------------------------------------- mesh accumulator
def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _nrm(p, q, r):
    n = _cross(_sub(q, p), _sub(r, p))
    L = math.sqrt(_dot(n, n)) or 1.0
    return (n[0] / L, n[1] / L, n[2] / L)


class Acc:
    """Vertex list + triangles bucketed per (material, chunk); flush() hands them to nk.add."""

    def __init__(self, group=None):
        self.V, self.B, self.group, self.tris = [], {}, group, 0
        self.sm = False          # smooth-shade what is added while set (cliff grids); lofts, teeth stay flat

    def v(self, p):
        self.V.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.V) - 1

    def tri(self, a, b, c, mat):
        p = self.V[a]
        key = (mat, (math.floor(p[0] / CHUNK), math.floor(p[1] / CHUNK)), self.sm)
        self.B.setdefault(key, []).append((a, b, c))
        self.tris += 1

    def tri_out(self, a, b, c, mat, ref, inward=False):
        """Orient the triangle so its normal points away from ref (towards it when inward)."""
        P, Q, R = self.V[a], self.V[b], self.V[c]
        n = _cross(_sub(Q, P), _sub(R, P))
        cen = ((P[0] + Q[0] + R[0]) / 3, (P[1] + Q[1] + R[1]) / 3, (P[2] + Q[2] + R[2]) / 3)
        if (_dot(n, _sub(cen, ref)) < 0) != inward:
            b, c = c, b
        self.tri(a, b, c, mat)

    def quad_out(self, a, b, c, d, mat, ref, inward=False):
        self.tri_out(a, b, c, mat, ref, inward)
        self.tri_out(a, c, d, mat, ref, inward)

    def flush(self):
        for (mat, _, sm), F in self.B.items():
            remap, verts, faces = {}, [], []
            for f in F:
                ff = []
                for i in f:
                    j = remap.get(i)
                    if j is None:
                        j = remap[i] = len(verts)
                        verts.append(self.V[i])
                    ff.append(j)
                faces.append(ff)
            nk.add(verts, faces, mat, self.group, sm)
        self.B.clear()
        return self.tris


def _convex(acc, pts, mat, faces=None):
    """A small convex solid from 8 corner points (box order: bottom 0-3, top 4-7), normals outward."""
    ids = [acc.v(p) for p in pts]
    c = tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))
    F = faces or [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for f in F:
        acc.quad_out(ids[f[0]], ids[f[1]], ids[f[2]], ids[f[3]], mat, c)


def _octa(acc, p, r, mat):
    pts = [(p[0] + r, p[1], p[2]), (p[0] - r, p[1], p[2]), (p[0], p[1] + r, p[2]), (p[0], p[1] - r, p[2]),
           (p[0], p[1], p[2] + r * 0.8), (p[0], p[1], p[2] - r * 0.6)]
    ids = [acc.v(q) for q in pts]
    for a, b in ((0, 2), (2, 1), (1, 3), (3, 0)):
        acc.tri_out(ids[a], ids[b], ids[4], mat, p)
        acc.tri_out(ids[a], ids[b], ids[5], mat, p)


# ------------------------------------------------------------------------------------------- paths and frame
def _pick(v, i):
    if callable(v):
        return float("nan")
    if isinstance(v, (list, tuple)):
        return float(v[min(i, len(v) - 1)])
    return float(v)


def _chaikin(P, n, closed):
    for _ in range(n):
        Q, m = [], len(P)
        if not closed:
            Q.append(P[0])
        for i in range(m if closed else m - 1):
            a, b = P[i], P[(i + 1) % m]
            Q.append(tuple(a[k] * 0.75 + b[k] * 0.25 for k in range(len(a))))
            Q.append(tuple(a[k] * 0.25 + b[k] * 0.75 for k in range(len(a))))
        if not closed:
            Q.append(P[-1])
        P = Q
    return P


def _resample(P, step, closed):
    Q = list(P) + [P[0]] if closed else list(P)
    out = []
    for a, b in zip(Q, Q[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / step)))
        for k in range(n):
            t = k / n
            out.append(tuple(a[m] + (b[m] - a[m]) * t for m in range(len(a))))
    if not closed:
        out.append(Q[-1])
    return out


def _signed_area(P):
    return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))


def _tangents(X, Y, closed):
    n, T = len(X), []
    for i in range(n):
        a = (i - 1) % n if closed else max(0, i - 1)
        b = (i + 1) % n if closed else min(n - 1, i + 1)
        tx, ty = X[b] - X[a], Y[b] - Y[a]
        L = math.hypot(tx, ty) or 1.0
        T.append((tx / L, ty / L))
    return T


class Frame:
    """The cliff's curvilinear frame: u = arclength along the foot line, z = world height, c = metres out of
    the (battered, overhung) undisplaced face. surf(u, z, c) -> world point. Openings and lands build on it."""

    def __init__(self, S, closed, sgn, batter, overhang):
        self.closed, self.sgn, self.batter, self.overhang = closed, sgn, batter, overhang
        self.X = [p[0] for p in S]
        self.Y = [p[1] for p in S]
        self.ZF = [p[2] for p in S]
        self.H = [p[3] for p in S]
        T = _tangents(self.X, self.Y, closed)
        self.T = T
        self.N = [(sgn * t[1], -sgn * t[0]) for t in T]
        U, u = [0.0], 0.0
        for i in range(1, len(S)):
            u += math.hypot(self.X[i] - self.X[i - 1], self.Y[i] - self.Y[i - 1])
            U.append(u)
        self.U = U
        self.L = u + (math.hypot(self.X[0] - self.X[-1], self.Y[0] - self.Y[-1]) if closed else 0.0)

    def rel(self, u, s):
        a = u - s
        if self.closed:
            a = (a + self.L / 2) % self.L - self.L / 2
        return a

    def at(self, u):
        n = len(self.U)
        if self.closed:
            u %= self.L
        else:
            u = min(max(u, 0.0), self.U[-1])
        i = max(0, min(n - 1, bisect.bisect_right(self.U, u) - 1))
        j = (i + 1) % n if self.closed else min(n - 1, i + 1)
        u1 = self.U[j] if j > i else (self.L if self.closed else self.U[i])
        t = (u - self.U[i]) / (u1 - self.U[i]) if u1 > self.U[i] else 0.0

        def L(A):
            return A[i] + (A[j] - A[i]) * t
        nx = self.N[i][0] + (self.N[j][0] - self.N[i][0]) * t
        ny = self.N[i][1] + (self.N[j][1] - self.N[i][1]) * t
        nl = math.hypot(nx, ny) or 1.0
        return L(self.X), L(self.Y), L(self.ZF), L(self.H), nx / nl, ny / nl

    def prof(self, tz, H):
        return -self.batter * max(tz, 0.0) + self.overhang * _ss(0.55 * H, H, tz)

    def surf(self, u, z, c=0.0):
        x, y, zf, H, nx, ny = self.at(u)
        o = self.prof(z - zf, H) + c
        return (x + nx * o, y + ny * o, z)


# ------------------------------------------------------------------------------------------- openings
def _arch_outline(w, h, n_side=5, n_top=14, n_floor=6, p=2.0, spring=0.45):
    """Closed (a, b) outline: flat floor at b=0, walls to spring*h, superelliptic vault (p=2 round, 4 boxy).
    Point count is fixed by the n_* so outlines of different sizes can be lofted ring to ring."""
    hw, hs = w / 2, h * spring
    pts = []
    for k in range(n_floor):
        pts.append((-hw + w * k / n_floor, 0.0))
    for k in range(n_side):
        pts.append((hw, hs * k / n_side))
    for k in range(n_top + 1):
        ang = PI * k / n_top
        c, s = math.cos(ang), math.sin(ang)
        pts.append((hw * math.copysign(abs(c) ** (2 / p), c), hs + (h - hs) * abs(s) ** (2 / p)))
    for k in range(1, n_side):
        pts.append((-hw, hs * (1 - k / n_side)))
    return pts


def _pip(P, x, y):
    c, n = False, len(P)
    for i in range(n):
        x1, y1 = P[i]
        x2, y2 = P[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _seg_dist(P, x, y):
    best, n = 1e9, len(P)
    for i in range(n):
        x1, y1 = P[i]
        x2, y2 = P[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy or 1e-9
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
        d = (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2
        if d < best:
            best = d
    return math.sqrt(best)


class _Op:
    """Base: an opening at arclength s, bottom z (m above the foot there). Hooks the cliff calls:
    holes: closed (a, b) polygons (a = arclength from s, b = z above the opening bottom) cut out of the face
    with their border vertices snapped onto the outline (clean edges, no stepping); cut(u, z) removes whole
    cells; fade(u, z) scales the cliff relief; extra(u, z) adds displacement (carving); mat(u, z, nz) can
    override the face material; capcut(u) removes the cap; flat(u) cancels the ragged crest. Before build()
    the cliff sets self.surface(u, z) -> (world point, offset c) of its displaced face."""
    reach = 10.0
    holes = ()

    def __init__(self, spec, frame):
        self.spec, self.F = spec, frame
        self.s = float(spec["s"])
        x, y, zf, H, nx, ny = frame.at(self.s)
        self.zf, self.H = zf, H
        self.zb = zf + float(spec.get("z", 0.0))

    def near(self, u):
        return abs(self.F.rel(u, self.s)) < self.reach

    def blocks_ledge(self, u, z):
        """True where a planted ledge at height z may not run past this opening. A cave or portal keeps only its
        own mouth clear (width + 1 m a side, from 1.6 m under its floor to its head + its rim + 1.2 m, so the
        bench's corbel never hangs in the arch); other openings keep their whole reach."""
        W, Hh = getattr(self, "W", None), getattr(self, "Hc", None)
        if self.spec.get("kind") not in ("cave", "portal") or W is None or Hh is None:
            return self.near(u)
        if abs(self.F.rel(u, self.s)) > W / 2 + 1.0:
            return False
        return self.zb - 1.6 < z < self.zb + Hh + getattr(self, "rw", 0.0) + 1.2 + 2.4

    def cut(self, u, z):
        return False

    def fade(self, u, z):
        return 1.0

    def extra(self, u, z):
        return 0.0

    def mat(self, u, z, nz):
        return None

    def mat2(self, u, z):
        """None, or (scalar, material where >= 0, material where < 0): quads are split along the zero line."""
        return None

    def capcut(self, u):
        return False

    def flat(self, u):
        return False

    def ring0(self, outline):
        """Outline (a, b) -> loft ring on the displaced face: [(a, z, c)]."""
        out = []
        for a, b in outline:
            _, c = self.surface(self.s + a, self.zb + b)
            out.append((a, self.zb + b, c))
        return out


def _loft(acc, F, s, rings, M, mats_by_ring, inward=True, close_back=None, axis_b=None, axis_a=0.0, back_mat=None):
    """Loft rings of local (a, z, c) points (same count) into a cavity shell, faces towards the axis."""
    V = [[acc.v(F.surf(s + a, zb, c)) for (a, zb, c) in ring] for ring in rings]
    n = len(rings[0])
    for r in range(len(rings) - 1):
        ra, rb = rings[r], rings[r + 1]
        cz = sum(p[1] for p in rb) / n
        ca_ = sum(p[0] for p in rb) / n if axis_a is None else axis_a
        cc = (sum(p[2] for p in ra) + sum(p[2] for p in rb)) / (2 * n)
        ref = F.surf(s + ca_, cz if axis_b is None else axis_b[r], cc)
        for k in range(n):
            k2 = (k + 1) % n
            a, b, c, d = V[r][k], V[r][k2], V[r + 1][k2], V[r + 1][k]
            for t in ((a, b, c), (a, c, d)):
                nn = _nrm(acc.V[t[0]], acc.V[t[1]], acc.V[t[2]])
                acc.tri_out(*t, mats_by_ring(r, nn), ref, inward)
    if close_back is not None:
        last = rings[-1]
        ca_ = sum(p[0] for p in last) / n
        cen = acc.v(F.surf(s + ca_, sum(p[1] for p in last) / n, close_back))
        ref = F.surf(s + ca_, sum(p[1] for p in last) / n, last[0][2] + 2.0)
        for k in range(n):
            acc.tri_out(V[-1][k], V[-1][(k + 1) % n], cen, back_mat or M["cave"], ref, inward)
    return V


class _CaveOp(_Op):
    """kind "cave" (or "portal" = interior=False): width (2..20), height (2..16), depth (0..40) behind the
    face, irregularity (0..0.3), rim (relief of the framing brow, m), interior=True. The opening is an exact
    outline in the face (no stepping), framed by a carved brow; the interior is lofted rings that shrink and
    go dark (rock_cave) with a closed back; the floor is flat at the opening bottom.
    Returns {center, normal, floor (polygon), outline, depth}."""

    def __init__(self, spec, frame, field, res, seed, M):
        super().__init__(spec, frame)
        self.W = float(spec.get("width", 6.0))
        self.Hc = float(spec.get("height", 5.0))
        self.depth = float(spec.get("depth", 10.0))
        self.irr = float(spec.get("irregularity", 0.12))
        self.interior = spec.get("interior", spec.get("kind") != "portal")
        self.rd = float(spec.get("rim", 0.5 + 0.06 * self.W))
        self.rw = 0.15 * self.W + 0.5
        self.seed, self.res, self.M, self.field = seed, res, M, field
        base = _arch_outline(self.W, self.Hc + 0.3, p=float(spec.get("p", 2.0)))
        cx = (self.s * 0.37 + seed) % 97
        out = []
        for (a, b) in base:
            if b <= 1e-6:
                out.append((a, -0.3))
                continue
            k = 1 + self.irr * _fbm(cx + a * 0.35, b * 0.35, 1.7, seed + 31, 2)
            out.append((a * k, (b * k if b > 0.5 else b) - 0.3))
        self.outline = out
        self.holes = [out]
        self.reach = self.W / 2 + 4.5 * self.rw + 1

    def _d(self, a, b):
        ins = _pip(self.outline, a, b)
        return (-1 if ins else 1) * _seg_dist(self.outline, a, b)

    def fade(self, u, z):
        a = self.F.rel(u, self.s)
        if abs(a) > self.reach:
            return 1.0
        return 0.35 + 0.65 * _ss(1.2 * self.rw, 4.0 * self.rw, self._d(a, z - self.zb))

    def extra(self, u, z):
        a = self.F.rel(u, self.s)
        if abs(a) > self.reach:
            return 0.0
        b = z - self.zb
        d = max(self._d(a, b), 0.0)
        return self.rd * (1 + 0.7 * _ss(0.3 * self.Hc, self.Hc, b)) * math.exp(-(d / self.rw) ** 2)

    def build(self, acc, sgn, lod):
        M = self.M
        x, y, zf, H, nx, ny = self.F.at(self.s)
        res = {"kind": self.spec.get("kind", "cave"), "center": self.F.surf(self.s, self.zb, 0.0),
               "normal": (nx, ny), "outline": [self.F.surf(self.s + a, self.zb + b, 0.0) for a, b in self.outline],
               "width": self.W, "height": self.Hc}
        r0 = self.ring0(self.outline)
        cmin = min(p[2] for p in r0)
        if not self.interior:
            ring1 = [(a, z, cmin - 1.2) for a, z, c in r0]
            _loft(acc, self.F, self.s, [r0, ring1], M, lambda r, n: M["base"], inward=True)
            return res
        K = max(3, int(self.depth / (1.2 * (2 ** lod))))
        rings = [r0]
        for r in range(1, K + 1):
            f = r / K
            sa, sb = 1 - 0.3 * f, 1 - 0.25 * f
            ring = []
            for (a, b) in self.outline:
                j = 0.0 if b <= -0.29 else 0.25 * _fbm(a * 0.6, b * 0.6, r * 0.7, self.seed + 41, 2)
                ring.append((a * sa * (1 + j * 0.2), self.zb + (b * sb + j if b > -0.29 else b),
                             cmin - 0.6 - self.depth * f))
            rings.append(ring)

        def mr(r, n):
            f = r / K
            if n[2] > 0.6:
                return M["base"] if f < 0.5 else M["cave"]
            return M["mid"] if f < 0.12 else (M["base"] if f < 0.35 else M["cave"])
        _loft(acc, self.F, self.s, rings, M, mr, inward=True, close_back=cmin - self.depth - 2.0, axis_a=None)
        left = [self.F.surf(self.s + r[0][0], self.zb + 0.02, r[0][2]) for r in rings[1:]]
        right = [self.F.surf(self.s + r[5][0], self.zb + 0.02, r[5][2]) for r in rings[1:]]
        res["floor"] = left + right[::-1]
        res["depth"] = self.depth
        return res


def _blob(a, b, ca, cb, rx, ry, dep, p=4.0):
    r2 = ((a - ca) / rx) ** 2 + ((b - cb) / ry) ** 2
    if r2 > 4.0:
        return 0.0
    return dep * math.exp(-1.2 * r2 ** (p / 2))


def _smax(x, y, k):
    h = max(k - abs(x - y), 0.0) / k
    return max(x, y) + h * h * k * 0.25


class _SkullOp(_Op):
    """kind "skull": a giant skull carved out of the cliff rock itself (a displacement of the face, merging
    into the rock at its edges), its open mouth the cave. Taller than wide, a domed cranium (an ellipsoid that
    dies into the face at the crown, so the cliff's crest is not pushed out into a flat cap), an arched mouth
    that glows from inside, sockets whose whole back wall glows. Parameters (defaults, ranges):
      skull_width 12.5 (8..40), skull_height 16 (10..48) m; relief/bulge 0.4 x width (2..10) m out of the face;
      width/height of the mouth (0.46 x / 0.31 x the skull; it is cut from 0.8 m below 'z' = the water) with a
      semicircular head (mouth_p 2.0; 5 = the old boxy head); the face above (nose, sockets, brow) is laid
      out between the mouth's head and the crown, whatever the mouth's height;
      socket 1.0 (0.6..1.4) socket size; socket_depth (default 0.3 x bulge + 0.9: shallow, so the lit back
      wall shows from below); tilt 12 (0..30) deg of the brows down to the nose; teeth 7 (0..12) upper teeth
      hanging from the arch; jaw_rocks 5 boulders at the waterline implying the lower jaw; cracks 3 (0..6)
      climbing from the brow over the dome (carved and dark); moss 0.5 (0..1) on the crown; vines 7 (0..16)
      hanging strands with leaves from the crown and brow, vine_length (2.0, 4.0) m; facet 2.2 (1.5..3) m hewn
      facets; grotto=(width, depth, height) roofed room behind the mouth or None for a cave of 'depth';
      glow colour ("#40ffd0") of the socket back walls (socket_glow 0.85 = emission strength) and of the
      mouth's back wall (mouth_glow 0.55 strength, None/0 = the old dark tapering cave; glow_depth 3.0 m in,
      never deeper than 'depth'; mouth_color overrides its colour); seed.
    The wall must be at least as tall as the skull crown. Returns {eyes[{pos, normal, r, rim}], lip
    (polyline across the front of the upper teeth: the fall leaves it), lip_z, drop, water_z, mouth
    (outline), grotto{floor (polygon at water level), roof_z, back, clear}, crown, glow (socket material),
    size; new: mouth_glow (material or None), mouth_light {pos, color, intensity, radius} (a light the land
    or the light system should place inside the mouth), eye_lights [{pos, color, intensity, radius}],
    vines [(x, y, z)] (hang points), cracks (count)}."""

    def __init__(self, spec, frame, field, res, seed, M):
        super().__init__(spec, frame)
        g = spec.get
        self.SW = float(g("skull_width", 12.5))
        self.SH = float(g("skull_height", 16.0))
        self.R = float(g("relief", g("bulge", min(10.0, max(2.0, 0.4 * self.SW)))))
        self.mw = float(g("width") or 0.46 * self.SW)
        self.mh = float(g("height") or 0.31 * self.SH)
        self.sock = float(g("socket", 1.0))
        self.sdepth = float(g("socket_depth", 0.3 * self.R + 0.9))
        self.nvines = int(g("vines", 7))
        self.vlen = tuple(g("vine_length", (2.0, 4.0)))
        self.sglow = float(g("socket_glow", 0.85))
        mg = g("mouth_glow", 0.55)
        self.mglow = float(mg) if mg else 0.0
        self.gdepth = float(g("glow_depth", 3.0))
        self.mcolor = g("mouth_color", None)
        self.mp = float(g("mouth_p", 2.0))
        self.tilt = math.radians(float(g("tilt", 12.0)))
        self.nteeth = int(g("teeth", 7))
        self.njaw = int(g("jaw_rocks", 5))
        self.ncracks = int(g("cracks", 3))
        self.moss = float(g("moss", 0.5))
        self.fl = float(g("facet", min(2.2, max(1.4, 0.11 * self.SW))))
        self.grotto = g("grotto", (max(14.0, self.mw + 6), 14.0, self.mh + 3.0))
        self.depth = float(g("depth", 10.0))
        self.glow = g("glow", "#40ffd0")
        self.seed, self.res, self.M, self.field = int(g("seed", seed)), res, M, field
        SW, SH, R = self.SW, self.SH, self.R
        self.b0 = b0 = -0.1 * SH
        self.top_b = b0 + SH

        def f(v):
            return b0 + v * SH
        X = SW / 2
        self.X = X
        mtop = self.mh
        # the face above the mouth is laid out between the mouth's head (fm) and the crown (1.0)
        self.fm = fm = min(0.6, max(0.2, (mtop - b0) / SH))
        sp = 1.0 - fm

        def fa(t):
            return f(fm + t * sp)
        self.fa = fa
        cb_, ry_ = fa(0.42), (1.0 - fm - 0.42 * sp) * SH
        self.dome = (0.0, cb_, 0.97 * X, ry_)
        # blobs: (a, b, rx, ry, depth[, "dome"]); super-gaussian so every edge melts into the rock, except the
        # cranium: an ellipsoid whose rim dies into the face (a dome in front and in profile)
        self.B = [
            (0, cb_, 0.97 * X, ry_, R, "dome"),                   # cranium
            (0, fa(0.61), 0.8 * X, 0.045 * SH, 1.06 * R),         # heavy brow ridge
            (-0.66 * X, fa(0.16), 0.24 * X, 0.07 * SH, 0.8 * R),  # cheekbones
            (0.66 * X, fa(0.16), 0.24 * X, 0.07 * SH, 0.8 * R),
            (0, mtop + 0.11 * SH, 0.55 * X, 0.12 * SH, 0.9 * R),  # maxilla round the nose
            (0, mtop + 0.03 * SH, 0.62 * X, 0.05 * SH, 0.85 * R),  # upper jaw: carries the teeth
            (-(self.mw / 2 + 0.1 * X), mtop * 0.45, 0.12 * X, 0.5 * mtop + 0.05 * SH, 0.6 * R),  # the jaw's sides
            ((self.mw / 2 + 0.1 * X), mtop * 0.45, 0.12 * X, 0.5 * mtop + 0.05 * SH, 0.6 * R),
            (0, f(0.02), 0.5 * X, 0.06 * SH, 0.45 * R),         # chin under the water
        ]
        self.env = (0.0, (b0 + self.top_b) / 2, 1.08 * X, SH * 0.56)
        # sockets: angular, deep, brows slanting down to the nose
        base = [(-1.0, 0.2), (-0.62, 0.78), (0.3, 0.96), (1.0, 0.5), (0.92, -0.38), (0.3, -0.95), (-0.62, -0.72)]
        ex, ey = 0.3 * SW * self.sock, min(0.2, 0.34 * sp) * SH * self.sock
        self.sock_top = fa(0.40) + 0.5 * ey
        self.eyes_c = [(-0.245 * SW, fa(0.40)), (0.245 * SW, fa(0.40))]
        self.sockets = []
        for k, (ca, cb) in enumerate(self.eyes_c):
            m = 1 if ca > 0 else -1
            th = self.tilt * m
            P = []
            for x, y in base:
                x, y = x * ex / 2 * m, y * ey / 2
                P.append((ca + x * math.cos(th) - y * math.sin(th), cb + x * math.sin(th) + y * math.cos(th)))
            self.sockets.append(_densify(P, max(0.25, res)))
        nb, nt = fa(0.07), fa(0.31)
        nw = 0.07 * SW
        self.nose_poly = _densify(_chaikin([(-nw, nb), (nw, nb), (0.18 * nw, nt), (-0.18 * nw, nt)], 1, True),
                                  max(0.25, res))
        hm = self.mh + 0.8
        self.spring = 0.7 if self.mp > 3.5 else min(0.8, max(0.15, (hm - self.mw / 2) / hm))
        self.mouth_poly = _arch_outline(self.mw, hm, n_side=4, n_top=12, n_floor=8, p=self.mp, spring=self.spring)
        self.mouth_poly = [(a, b - 0.8) for a, b in self.mouth_poly]
        self.holes = [self.mouth_poly] + self.sockets + [self.nose_poly]
        # cracks: jagged walks from the brow up over the dome (spread left, middle, right)
        Rr = random.Random(self.seed * 7 + 3)
        self.cracks = []
        for c in range(self.ncracks):
            t = (c + 0.5) / self.ncracks
            a = (-0.62 + 1.24 * t + Rr.uniform(-0.08, 0.08)) * X
            b = fa(0.64) + Rr.uniform(0.0, 0.03) * SH
            lean = (t - 0.5) * 0.5 + Rr.uniform(-0.12, 0.12)
            pts = [(a, b)]
            for _ in range(Rr.randint(4, 6)):
                a += (lean + Rr.uniform(-0.16, 0.16)) * 0.09 * SH
                b += Rr.uniform(0.035, 0.065) * SH
                if b > self.top_b - 0.02 * SH:
                    break
                pts.append((a, b))
            if len(pts) > 1:
                self.cracks.append(pts)
        # faceting lattice (rotated triangular, jittered values): planar facets ~fl m
        self.rot = Rr.uniform(0.2, 0.9)
        self.reach = X * 1.2 + 2
        if self.zb + self.top_b > self.zf + self.H + 0.5:
            raise ValueError(f"skull crown {self.zb + self.top_b:.1f} rises above the cliff top "
                             f"{self.zf + self.H:.1f}: lower z or skull_height, or raise the wall")
        self._cache = {}

    # --- shape
    def smooth_h(self, a, b):
        h = 0.0
        for bl in self.B:
            ca, cb, rx, ry, dep = bl[:5]
            if len(bl) > 5:
                r2 = ((a - ca) / rx) ** 2 + ((b - cb) / ry) ** 2
                v = dep * (1.0 - r2) ** 0.55 if r2 < 1.0 else 0.0
            else:
                v = _blob(a, b, ca, cb, rx, ry, dep)
            if v > 0:
                h = _smax(h, v, 1.2)
        for P in self.cracks:
            d = min(_seg_dist([p, q], a, b) for p, q in zip(P, P[1:]))
            if d < 0.6:
                h -= 0.7 * _ss(0.6, 0.0, d)
        return h

    def _lat(self, i, r):
        k = (i, r)
        v = self._cache.get(k)
        if v is None:
            L = self.fl
            px, py = (i + 0.5 * r) * L, r * L * 0.866
            cr, sr = math.cos(self.rot), math.sin(self.rot)
            a, b = px * cr - py * sr, px * sr + py * cr
            jh = 0.12 * self.R * (_hash(i, r, 3, self.seed) - 0.5)
            v = self._cache[k] = self.smooth_h(a, b) * (1 + 0.04 * (_hash(i, r, 4, self.seed) - 0.5)) + \
                (jh if self.smooth_h(a, b) > 0.3 else 0.0)
        return v

    def h(self, a, b):
        """Faceted height: barycentric interpolation over a rotated triangular lattice (hewn planes)."""
        L = self.fl
        cr, sr = math.cos(self.rot), math.sin(self.rot)
        px, py = a * cr + b * sr, -a * sr + b * cr
        r = py / (L * 0.866)
        i = px / L - 0.5 * r
        i0, r0 = math.floor(i), math.floor(r)
        fi, fr = i - i0, r - r0
        if fi + fr < 1:
            return self._lat(i0, r0) * (1 - fi - fr) + self._lat(i0 + 1, r0) * fi + self._lat(i0, r0 + 1) * fr
        return (self._lat(i0 + 1, r0 + 1) * (fi + fr - 1) + self._lat(i0, r0 + 1) * (1 - fi) +
                self._lat(i0 + 1, r0) * (1 - fr))

    def _q(self, a, b):
        ca, cb, ra, rb = self.env
        return math.sqrt(((a - ca) / ra) ** 2 + ((b - cb) / rb) ** 2)

    def extra(self, u, z):
        a = self.F.rel(u, self.s)
        if abs(a) > self.reach:
            return 0.0
        b = z - self.zb
        if b < self.b0 - 6 or b > self.top_b + 6:
            return 0.0
        return self.h(a, b)

    def fade(self, u, z):
        a = self.F.rel(u, self.s)
        if abs(a) > self.reach:
            return 1.0
        return 0.3 + 0.7 * _ss(0.8, 1.15, self._q(a, z - self.zb))

    def mat2(self, u, z):
        a = self.F.rel(u, self.s)
        if abs(a) > self.reach:
            return None
        b = z - self.zb
        if self._q(a, b) > 1.2:
            return None
        # bone against rock: above the jaw the rock round the skull is the face colour, never the wall's pale top
        # band, so the dome's outline reads; below it the wall keeps its own colour bands (None)
        return self.smooth_h(a, b) - 0.3 * self.R, self.M["top"], (self.M["mid"] if b > 0.5 * self.mh else None)

    def build(self, acc, sgn, lod):
        M, F, s, zb = self.M, self.F, self.s, self.zb
        glow = glow_mat(self.glow, self.sglow, "dim")
        mglow = glow_mat(self.mcolor or self.glow, self.mglow, "cave") if self.mglow > 0 else None
        x, y, zf, Hc, nx, ny = F.at(s)
        # sockets: lofted angular cavities, cave-dark, an emissive back wall deep inside
        eyes = []
        for k, (ca, cb) in enumerate(self.eyes_c):
            r0 = self.ring0(self.sockets[k])
            cmax = max(p[2] for p in r0)
            rings = [r0]
            prev = [c for (_, _, c) in r0]
            # a short dark throat, then a wide back wall that is all glow (it leans back at the top, so it
            # faces a little down to the quays and the bridge below)
            for scl, frac in ((0.95, 0.0), (0.88, 0.55), (0.8, 1.0)):
                cs = [min(pc - 0.35, cmax - frac * self.sdepth) for pc in prev]
                if frac >= 1.0:
                    cs = [c2 - 0.25 * self.sdepth * _ss(-0.5, 0.5, (z - zb - cb) / max(self.SH * 0.1, 0.5))
                          for (a, z, c), c2 in zip(r0, cs)]
                rings.append([(ca + (a - ca) * scl, cb * (1 - scl) + (z - zb) * scl + zb, c2)
                              for (a, z, c), c2 in zip(r0, cs)])
                prev = cs
            cback = sum(prev) / len(prev) - 0.15
            _loft(acc, F, s, rings, M, lambda r, n: M["base"] if r == 0 else M["cave"] if r == 1 else glow,
                  inward=True, close_back=cback, axis_a=None, back_mat=glow)
            eyes.append({"pos": F.surf(s + ca, zb + cb, cback + 0.3), "normal": (nx, ny),
                         "r": 0.2 * self.SW * self.sock, "rim": F.surf(s + ca, zb + cb, cmax)})
        r0 = self.ring0(self.nose_poly)
        cmax = max(p[2] for p in r0)
        ncx = sum(p[0] for p in self.nose_poly) / len(self.nose_poly)
        ncy = sum(p[1] for p in self.nose_poly) / len(self.nose_poly)
        rings = [r0, [(ncx + (a - ncx) * 0.8, zb + ncy + (z - zb - ncy) * 0.8, c - 0.8) for a, z, c in r0],
                 [(ncx + (a - ncx) * 0.45, zb + ncy + (z - zb - ncy) * 0.45, cmax - 0.45 * self.sdepth) for a, z, c in r0]]
        _loft(acc, F, s, rings, M, lambda r, n: M["base"] if r == 0 else M["cave"], inward=True,
              close_back=cmax - 0.55 * self.sdepth, axis_a=None)
        # moss patches draped over the dome (own polygons, so no stepped colour edges)
        Rm = random.Random(self.seed * 13 + 2)
        npatch = int(self.moss * 40 * (self.SW * self.SH) / 480)
        for _ in range(npatch):
            a = Rm.uniform(-0.8, 0.8) * self.X
            b = self.b0 + Rm.uniform(0.62, 0.98) * self.SH
            if self.smooth_h(a, b) < 0.35 * self.R:
                continue
            rad = Rm.uniform(0.6, 1.8) * (2 ** (lod * 0.5))
            ring = []
            for k in range(7):
                t = TAU * k / 7
                rr = rad * Rm.uniform(0.6, 1.0)
                p_, c_ = self.surface(s + a + rr * math.cos(t), zb + b + rr * 0.7 * math.sin(t))
                ring.append(F.surf(s + a + rr * math.cos(t), zb + b + rr * 0.7 * math.sin(t), c_ + 0.1))
            _, cc = self.surface(s + a, zb + b)
            ids = [acc.v(q) for q in ring]
            ci = acc.v(F.surf(s + a, zb + b, cc + 0.14))
            back = F.surf(s + a, zb + b, cc - 5.0)
            for k in range(7):
                acc.tri_out(ids[k], ids[(k + 1) % 7], ci, M["moss"], back)
        # cracks: a dark sliver lying in each carved groove, so they read from the far quay
        for P in self.cracks:
            Q = _resample(P, 0.6, False)
            m = len(Q)
            L_, R_ = [], []
            for k, (a, b) in enumerate(Q):
                a2, b2 = Q[min(k + 1, m - 1)]
                a1, b1 = Q[max(k - 1, 0)]
                ta, tb = a2 - a1, b2 - b1
                tl_ = math.hypot(ta, tb) or 1.0
                w = (0.05 + 0.2 * math.sin(PI * (k + 0.6) / (m + 0.2))) * (0.6 + 0.07 * self.SW / 2)
                _, c_ = self.surface(s + a, zb + b)
                L_.append(acc.v(F.surf(s + a - tb / tl_ * w, zb + b + ta / tl_ * w, c_ + 0.17)))
                R_.append(acc.v(F.surf(s + a + tb / tl_ * w, zb + b - ta / tl_ * w, c_ + 0.17)))
            back = F.surf(s + Q[m // 2][0], zb + Q[m // 2][1], -8.0)
            for k in range(m - 1):
                acc.quad_out(L_[k], R_[k], R_[k + 1], L_[k + 1], M["cave"], back)
        # hanging vines: a thin stem with paired leaves, from the crown's rim and from the brow over the sockets
        Rv = random.Random(self.seed * 17 + 5)
        vine_pts = []
        for k in range(self.nvines):
            t = (k + 0.5) / self.nvines
            Lv = Rv.uniform(self.vlen[0], self.vlen[1])
            if k % 3 != 2:       # over the crown, draped down the dome (never as far as a socket)
                a = (-0.85 + 1.7 * t + Rv.uniform(-0.06, 0.06)) * self.X
                dc, dcb, drx, dry = self.dome
                b = dcb + dry * math.sqrt(max(0.0, 1 - min(1.0, (a / drx) ** 2))) * Rv.uniform(0.86, 0.98)
                if 0.08 * self.SW < abs(a) < 0.42 * self.SW:
                    Lv = max(min(2.0, self.vlen[0]), min(Lv, b - self.sock_top + 0.7))
            else:                # from the temples, hanging free beside the sockets and down the cheeks
                a = (1 if k % 2 else -1) * Rv.uniform(0.8, 0.93) * self.X
                b = self.fa(0.5) + Rv.uniform(-0.02, 0.04) * self.SH
            segs = max(3, int(round(Lv / (0.7 * 2 ** (lod * 0.5)))))
            ph = Rv.uniform(0, TAU)
            c_prev, pts = None, []
            for q in range(segs + 1):
                bq = b - Lv * q / segs
                aq = a + 0.14 * math.sin(ph + q * 1.3) * (q / segs) * Lv * 0.3
                _, c_ = self.surface(s + aq, zb + bq)
                c_ += 0.14
                if c_prev is not None:
                    c_ = max(c_, c_prev - 0.22 * Lv / segs)       # a vine hangs: it never dives into a socket
                c_prev = c_
                pts.append((aq, bq, c_))
            vine_pts.append(F.surf(s + pts[0][0], zb + pts[0][1], pts[0][2]))
            ref = F.surf(s + a, zb + b - Lv / 2, pts[0][2] - 6.0)
            sw_ = 0.06 + 0.015 * Lv
            ids = [(acc.v(F.surf(s + aq - sw_, zb + bq, c_)), acc.v(F.surf(s + aq + sw_, zb + bq, c_)))
                   for aq, bq, c_ in pts]
            for q in range(segs):
                acc.quad_out(ids[q][0], ids[q][1], ids[q + 1][1], ids[q + 1][0], M["vine"], ref)
            nl = max(4, int(Lv / (0.3 * 2 ** lod)))
            for q in range(nl):
                tq = (q + 0.4) / nl
                i0 = min(segs - 1, int(tq * segs))
                ft = tq * segs - i0
                aq, bq, c_ = (pts[i0][m_] + (pts[i0 + 1][m_] - pts[i0][m_]) * ft for m_ in range(3))
                sd = 1 if q % 2 == 0 else -1
                ll = Rv.uniform(0.55, 0.95) * (1.0 - 0.3 * tq) * (1.3 if lod else 1.0)
                tipa, tipb = aq + sd * ll * 0.8, bq - ll * 0.8
                leaf = [(aq, bq, c_ + 0.03), (aq + sd * ll * 0.7, bq - ll * 0.08, c_ + 0.2),
                        (tipa, tipb, c_ + 0.12), (aq + sd * ll * 0.12, bq - ll * 0.6, c_ + 0.14)]
                li = [acc.v(F.surf(s + p_[0], zb + p_[1], p_[2])) for p_ in leaf]
                acc.quad_out(li[0], li[1], li[2], li[3], M["moss"] if q % 3 == 1 else M["vine"], ref)
        # upper teeth: large distinct hewn blocks hanging from the arch of the mouth
        mw, mh = self.mw, self.mh
        n = self.nteeth
        Rr = random.Random(self.seed * 5 + 1)
        lip = []
        hm_, hs_ = mh + 0.8, (mh + 0.8) * self.spring

        def head(a_):
            """Height of the mouth's head above the opening bottom at a_ (the arch)."""
            q_ = min(1.0, abs(a_) / (mw / 2))
            return hs_ + (hm_ - hs_) * (1 - q_ ** self.mp) ** (1 / self.mp) - 0.8
        if n:
            tw = mw / n
            for i in range(n):
                a = -mw / 2 + tw * (i + 0.5)
                edge = abs(a) / (mw / 2)
                tl = 0.075 * self.SH * (1.0 - 0.45 * edge ** 3) * Rr.uniform(0.85, 1.1)
                _, cf = self.surface(s + a, zb + mh + 0.2)
                cf += 0.1
                hw = tw * 0.43
                hd = min(head(a - hw), head(a + hw))
                top = max(hd, head(a)) + 0.45
                tip = hd - tl * (1.0 - 0.5 * edge)
                _, ct = self.surface(s + a, zb + top)
                ct = max(ct, cf - 0.4) + 0.1
                pts = [(a - hw, top, ct), (a + hw, top, ct), (a + hw, top, ct - 1.6), (a - hw, top, ct - 1.6),
                       (a - hw * 0.5, tip, ct - 0.2), (a + hw * 0.5, tip, ct - 0.2),
                       (a + hw * 0.4, tip + 0.3, ct - 1.1), (a - hw * 0.4, tip + 0.3, ct - 1.1)]
                _convex(acc, [F.surf(s + p[0], zb + p[1], p[2]) for p in pts], M["top"])
                lip.append(F.surf(s + a, zb + mh + 0.1, cf + 0.15))
        else:
            for k in range(7):
                a = -mw * 0.42 + mw * 0.84 * k / 6
                _, cf = self.surface(s + a, zb + mh + 0.2)
                lip.append(F.surf(s + a, zb + mh + 0.1, cf + 0.15))
        # lower jaw implied by rocks at the waterline
        if self.njaw:
            pts = []
            for k in range(self.njaw):
                t = (k + 0.5) / self.njaw
                a = (-1 + 2 * t) * (mw / 2 + 0.06 * self.SW)
                if abs(a) < mw * 0.18:
                    continue
                _, c = self.surface(s + a, zb)
                p = F.surf(s + a, zb - 0.4, max(c, 0.0) + Rr.uniform(0.5, 1.8))
                pts.append(p)
            boulders(points=pts, size=(0.09 * self.SW, 0.16 * self.SW), sink=0.35, seed=self.seed + 9,
                     palette={"name": M["key"], **M["pal"]}, lod=lod, _acc=acc)
        # mouth passage and grotto shell
        mouth = self.mouth_poly
        r0 = self.ring0(mouth)
        cmin = min(p[2] for p in r0)
        rings = [r0, [(a, z, cmin - 1.0) for a, z, c in r0]]
        gcol = self.mcolor or self.glow
        res = {"kind": "skull", "eyes": eyes, "glow": glow, "mouth_glow": mglow,
               "mouth": [F.surf(s + a, zb + b, 0.0) for a, b in mouth], "normal": (nx, ny),
               "mouth_light": {"pos": F.surf(s, zb + 0.55 * mh, cmin - 1.0 - min(1.5, 0.5 * self.gdepth)),
                               "color": gcol, "intensity": 1.2, "radius": round(1.6 * max(mw, mh), 1)},
               "eye_lights": [{"pos": e["pos"], "color": self.glow, "intensity": 0.6,
                               "radius": round(0.35 * self.SW, 1)} for e in eyes],
               "vines": vine_pts, "cracks": len(self.cracks)}
        if self.grotto:
            gw, gd, gh = self.grotto
            K = max(4, int(gd / (1.5 * 2 ** lod)))
            prof = [(a, b - 0.8) for a, b in _arch_outline(gw, gh + 0.8, n_side=4, n_top=12, n_floor=8, p=2.2,
                                                           spring=0.3)]
            for r in range(1, K + 1):
                f = r / K
                w = (0.25 + 0.75 * math.sin(min(1.0, f * 1.6) * PI / 2)) if f < 0.999 else 0.6
                ring = []
                for (a0, b0), (a1, b1) in zip(mouth, prof):
                    j = 0.0 if b1 <= -0.79 else 0.35 * _fbm(a1 * 0.4, b1 * 0.4, r, self.seed + 77, 2)
                    a = a0 + (a1 - a0) * w
                    b = b0 + (b1 - b0) * w + (j if b1 > -0.79 else 0)
                    ring.append((a * (1 + 0.05 * j), zb + b, cmin - 1.0 - gd * f))
                rings.append(ring)

            def mr(r, n):
                if n[2] > 0.6:
                    return M["base"]
                return M["mid"] if r < 2 else (M["base"] if r < 4 else M["cave"])
            _loft(acc, F, s, rings, M, mr, inward=True, close_back=cmin - 1.8 - gd, axis_a=None, back_mat=mglow)
            for _ in range(int(gw * gd / 5)):
                rr = Rr.randint(3, len(rings) - 2)
                k = Rr.randint(8 + 4 + 2, 8 + 4 + 10)
                a, zt, c = rings[rr][k]
                L = Rr.uniform(0.4, 1.6)
                rad = Rr.uniform(0.15, 0.4)
                tip = acc.v(F.surf(s + a, zt - L, c))
                base = [acc.v(F.surf(s + a + rad * math.cos(t), zt + 0.15, c + rad * math.sin(t)))
                        for t in [TAU * q / 5 for q in range(5)]]
                ref = F.surf(s + a, zt - L * 0.3, c)
                for q in range(5):
                    acc.tri_out(base[q], base[(q + 1) % 5], tip, M["base"], ref)
            floorL = [F.surf(s + ring[0][0], zb, ring[0][2]) for ring in rings[1:]]
            floorR = [F.surf(s + ring[7][0], zb, ring[7][2]) for ring in rings[1:]]
            res["grotto"] = {"floor": floorL + floorR[::-1], "roof_z": zb + gh * 0.92, "clear": (gw, gh),
                             "back": F.surf(s, zb, cmin - 1.0 - gd), "z": zb}
        elif mglow:
            # a short throat of rock (the light anchor lights it) closed by a glowing back wall glow_depth in
            gd = max(1.0, min(self.depth, self.gdepth))
            K = max(2, int(round(gd / 1.5)))
            for r in range(1, K + 1):
                f = r / K
                rings.append([(a * (1 - 0.12 * f), zb + (z - zb) * (1 - 0.1 * f), cmin - 1.0 - gd * f)
                              for a, z, c in r0])
            _loft(acc, F, s, rings, M, lambda r, n: M["mid"] if r < 1 else M["base"], inward=True,
                  close_back=cmin - 1.0 - gd - 0.5, axis_a=None, back_mat=mglow)
        else:
            K = max(3, int(self.depth / 1.5))
            for r in range(1, K + 1):
                f = r / K
                rings.append([(a * (1 - 0.3 * f), zb + (z - zb) * (1 - 0.25 * f), cmin - 1.0 - self.depth * f)
                              for a, z, c in r0])
            _loft(acc, F, s, rings, M, lambda r, n: M["mid"] if r < 2 else M["cave"], inward=True,
                  close_back=cmin - self.depth - 2.0, axis_a=None)
        res.update(lip=lip, lip_z=zb + mh + 0.1, drop=mh + 0.1, water_z=zb,
                   crown=self.surface(s, zb + self.top_b - 1.0)[0], size=(self.SW, self.SH, self.R))
        return res


class _StairOp(_Op):
    """kind "stair": steps hewn into the face, rising along the path (dir=+1 towards the path end, -1 back),
    from 'z' above the foot at s up to 'to' (default the cliff top there). width 3.2 (>= 3.0 for mascots),
    rise 0.16 (README), going 0.32. The notch above the flight is open to the sky; the inner cut face is a
    rock wall with its own cap. Returns {treads [4-point polygons], bottom, top, rail (outer edge), count}."""

    def __init__(self, spec, frame, field, res, seed, M):
        super().__init__(spec, frame)
        self.dir = 1 if spec.get("dir", 1) >= 0 else -1
        self.w = max(CLEAR_W, float(spec.get("width", 3.2)))
        self.rise_t = float(spec.get("rise", RISE))
        self.going = float(spec.get("going", GOING))
        self.field, self.res, self.seed, self.M = field, res, seed, M
        top = spec.get("to")
        ztop = self.zf + self.H if top is None else self.zf + float(top)
        for _ in range(3):
            n = max(1, int(math.ceil((ztop - self.zb) / self.rise_t)))
            run = n * self.going
            if top is None:
                _, _, zf2, H2, _, _ = frame.at(self.s + self.dir * run)
                ztop = zf2 + H2
        self.n, self.run, self.ztop = n, run, ztop
        self.rise = (ztop - self.zb) / n
        self.reach = run + 4
        top = ztop - self.zb + 60.0
        P = [(-0.05, -0.15), (run + 0.05, ztop - self.zb - 0.15), (run + 0.05, top), (-0.05, top)]
        self.holes = [[(a * self.dir, b) for a, b in P]]

    def _k(self, u):
        return self.F.rel(u, self.s) * self.dir

    def zline(self, k):
        return self.zb + (self.ztop - self.zb) * min(1.0, max(0.0, k / self.run))


    def fade(self, u, z):
        k = self._k(u)
        if -2.5 < k < self.run + 2.5:
            return 0.15 + 0.85 * _ss(0.0, 2.5, max(-k, k - self.run, 0.0))
        return 1.0

    def capcut(self, u):
        k = self._k(u)
        return -0.05 < k < self.run + 0.05

    def flat(self, u):
        k = self._k(u)
        return -2.0 < k < self.run + 2.0

    def build(self, acc, sgn, lod):
        F, M, s, d = self.F, self.M, self.s, self.dir
        w = self.w
        treads, rail = [], []
        for i in range(self.n):
            k0, k1 = i * self.going, (i + 1) * self.going
            z1 = self.zb + self.rise * (i + 1)
            zlo = self.zline(k0) - 0.6
            u0, u1 = s + d * k0, s + d * (k1 + 0.02)
            j = 0.03 * (_hash(i, 1, 2, self.seed) - 0.5)
            pts = [(u0, zlo, -w - 0.15), (u1, zlo, -w - 0.15), (u1, zlo, 0.3), (u0, zlo, 0.3),
                   (u0, z1 + j, -w - 0.15), (u1, z1 + j, -w - 0.15), (u1, z1, 0.3 + j), (u0, z1, 0.3 + j)]
            P = [F.surf(u, z, c) for u, z, c in pts]
            _convex(acc, P, M["base"] if i % 9 else M["mid"],
                    faces=[(4, 5, 6, 7), (2, 3, 7, 6), (0, 3, 7, 4)])
            tr = [F.surf(u0, z1, -w), F.surf(u1, z1, -w), F.surf(u1, z1, 0.3), F.surf(u0, z1, 0.3)]
            treads.append(tr)
            rail.append(F.surf((u0 + u1) / 2, z1, 0.25))
        # inner cut face: a rock wall from the treads to the top, then a cap back into the plateau
        rs = self.res * 1.2
        nu = max(2, int(math.ceil((self.run + 0.6) / rs)))
        top_h = 0.0
        cols = []
        for i in range(nu + 1):
            k = -0.3 + (self.run + 0.6) * i / nu
            u = s + d * k
            zlo = self.zline(k) - 0.3
            x, y, zf, H, nx, ny = F.at(u)
            ztop = zf + H
            m = max(2, int(math.ceil((ztop - zlo) / rs)))
            top_h = max(top_h, m)
            cols.append((u, zlo, ztop))
        R = int(top_h)
        G = []
        for (u, zlo, ztop) in cols:
            col = []
            for j in range(R + 1):
                z = zlo + (ztop - zlo) * j / R
                x, y, _ = F.surf(u, z, 0)
                fd, _, _ = self.field(x, y, z)
                col.append(acc.v(F.surf(u, z, -w - 0.2 - 0.25 * abs(fd))))
            col.append(acc.v(F.surf(u, ztop + 0.05, -w - 1.0)))
            col.append(acc.v(F.surf(u, ztop + 0.02, -w - 2.5)))
            G.append(col)
        for i in range(nu):
            for j in range(R + 2):
                q = (G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])
                tris = ((q[0], q[1], q[2]), (q[0], q[2], q[3]))
                for t in tris:
                    if (sgn * d) < 0:
                        t = (t[0], t[2], t[1])
                    n = _nrm(acc.V[t[0]], acc.V[t[1]], acc.V[t[2]])
                    acc.tri(*t, M["top"] if n[2] > 0.55 else (M["base"] if j < R * 0.3 else M["mid"]))
        x, y, zf, H, nx, ny = F.at(s)
        return {"kind": "stair", "treads": treads, "bottom": F.surf(s, self.zb, 0.3 - w / 2),
                "top": F.surf(s + d * self.run, self.ztop, -w / 2), "rail": rail, "count": self.n,
                "rise": self.rise, "going": self.going, "width": w, "normal": (nx, ny)}


_OPS = {"cave": _CaveOp, "portal": _CaveOp, "skull": _SkullOp, "stair": _StairOp}


# ------------------------------------------------------------------------------------------- cliff
def cliff(path, height=10.0, z0=0.0, closed=False, side="right", anchor="foot", seed=1, palette="lagoon",
          batter=0.08, overhang=0.0, strata=None, strata_thickness=2.4, strata_dip=0.1, ledges=0.1,
          ledge_depth=0.9, cracks=0.3, crack_depth=0.55, facet=4.0, relief=0.8, noise=0.08, noise_scale=3.0,
          buttress=11.0, fissure=1.3, shade="flat", top_rough=None, cap=1.5, sink=0.8, talus=0.5, smooth=0, back=False, moss=None, vines=0.0,
          openings=(), lod=0, res=None, group=None, occlude=False, flat_cap=False, planted=None, ledge_width=2.2,
          _acc=None):
    """A cliff face along a ground polyline. See the module docstring for parameters and ranges."""
    M = mats(palette)
    if isinstance(ledges, (list, tuple, dict)):       # ledges=[-5, -11]: planted benches, not the share of blocks
        planted, ledges = ([ledges] if isinstance(ledges, dict) else list(ledges)), 0.1
    elif planted is not None and not isinstance(planted, (list, tuple)):
        planted = [planted]
    res = _res(lod, res)
    moss = M["moss_default"] if moss is None else moss
    acc = _acc or Acc(group)
    t_start = acc.tris
    sgn = 1 if side == "right" else -1
    A = []
    for i, p in enumerate(path):
        zb = float(p[2]) if len(p) > 2 else _pick(z0, i)
        A.append((float(p[0]), float(p[1]), zb, _pick(height, i)))
    if smooth:
        A = _chaikin(A, int(smooth), closed)
    S = []
    for x, y, zb, h in _resample(A, res, closed):
        if math.isnan(h):
            h = float(height(x, y))
        if math.isnan(zb):
            zb = float(z0(x, y))
        if anchor == "top":
            zb -= h
        S.append((x, y, zb, max(0.0, h)))
    if closed and len(S) > 2 and math.hypot(S[0][0] - S[-1][0], S[0][1] - S[-1][1]) < 1e-6:
        S.pop()
    Hm = sum(p[3] for p in S) / len(S)
    th = Hm / strata if strata else strata_thickness
    field = Field(seed, facet, relief, th, strata_dip, 0.18, ledges, ledge_depth, cracks, crack_depth, noise,
                  noise_scale, buttress, fissure)
    F = Frame(S, closed, sgn, batter, overhang)
    ops = [_OPS[o["kind"]](o, F, field, res, seed, M) for o in openings]
    if top_rough is None:
        top_rough = 0.4 if anchor == "top" else min(4.0, 0.18 * Hm)
    n = len(S)
    Ht, cid_top = [], []
    for i, (x, y, zb, H) in enumerate(S):
        (cx, cy), e_, _ = _vor(x, y, facet * 1.4, seed + 77)
        rag = top_rough * _hash(cx, cy, 1, seed) * (0.7 + 0.3 * _vn(x * 0.3, y * 0.3, 0, seed)) * _ss(0.0, 1.2, e_)
        if H < 0.05 or any(op.near(F.U[i]) and op.flat(F.U[i]) for op in ops):
            rag = 0.0
        Ht.append(H + rag)
    Hsorted = sorted(p[3] for p in S)
    R = max(3, int(math.ceil((Hsorted[len(Hsorted) // 2] * 0.5 + Hsorted[-1] * 0.5 + sink) / res)))
    Kr = min(R - 1, int(math.ceil(top_rough / res)) + 3)
    # pass 1: the (u, z) grid; rows stay level across columns (strata never alias) and only the top rows
    # absorb the ragged crest
    UZ = []
    for i, (x, y, zf, H) in enumerate(S):
        jt = 0.0
        hh, rag = H + sink, Ht[i] - H
        zs = []
        for j in range(R + 1):
            z = zf - sink + hh * j / R + rag * _ss(1.0 - Kr / R, 1.0, j / R)
            zs.append(z)
        UZ.append((F.U[i] + jt, zs))
    # holes: vertices inside an opening's outline are dropped, those on its border snapped onto it
    INS, SNAP = {}, {}
    for op in ops:
        for P in op.holes:
            xs = [p[0] for p in P]
            ys = [p[1] for p in P]
            for i in range(n):
                u, zs = UZ[i]
                a = F.rel(u, op.s)
                if not min(xs) - 1 < a < max(xs) + 1:
                    continue
                for j, z in enumerate(zs):
                    b = z - op.zb
                    if min(ys) <= b <= max(ys) and _pip(P, a, b):
                        INS[i, j] = (op, P)
    for (i, j), (op, P) in INS.items():
        border = False
        for di in (-1, 0, 1):
            ii = i + di
            if closed:
                ii %= n
            elif not 0 <= ii < n:
                continue
            for dj in (-1, 0, 1):
                jj = j + dj
                if 0 <= jj <= R and (ii, jj) not in INS:
                    border = True
        if border:
            u, zs = UZ[i]
            a, b = _nearest_on(P, F.rel(u, op.s), zs[j] - op.zb)
            SNAP[i, j] = (op.s + a, op.zb + b)

    def surface(u, z, talus_=0.0, crest=False):
        x, y, zf, H, nx, ny = F.at(u)
        near = [op for op in ops if op.near(u)]
        fd = 1.0
        e = 0.0
        for op in near:
            fd = min(fd, op.fade(u, z))
            e += op.extra(u, z)
        d, lip, band = field(x, y, z)
        c = F.prof(z - zf, H) + d * fd + e + talus_ - (0.25 * relief if crest else 0.0)
        o = c
        return (x + nx * o, y + ny * o, z), c - F.prof(z - zf, H), lip and fd > 0.6, band
    for op in ops:
        op.surface = lambda u, z, _f=surface: _f(u, z)[:2]
    G, LIP, BAND, ZZ = [], [], [], []
    for i, (x, y, zf, H) in enumerate(S):
        u, zs = UZ[i]
        col, lips, bands = [], [], []
        for j, z in enumerate(zs):
            uu, zz = SNAP.get((i, j), (u, z))
            p, c, lip, band = surface(uu, zz, talus if j == 0 else 0.0, j == R)
            col.append(acc.v(p))
            lips.append(lip and 0 < j < R and (i, j) not in INS)
            bands.append(band)
        if cap > 0:
            nx, ny = F.N[i]
            bx, by = F.at(u)[:2]
            ztop = zs[-1]
            oc = F.prof(ztop - zf, H)
            p = acc.V[col[-1]]
            ocrest = (p[0] - bx) * nx + (p[1] - by) * ny
            o1 = ocrest - 0.45 * min(cap, 2.0)
            o2 = min(ocrest - 0.3, oc - cap)
            z1 = ztop + (0.0 if flat_cap else 0.1 + 0.15 * _hash(i, 1, 9, seed))
            z2 = zf + H + (0.0 if flat_cap else 0.06 * _hash(i, 2, 9, seed))
            col.append(acc.v((bx + nx * o1, by + ny * o1, z1)))
            col.append(acc.v((bx + nx * o2, by + ny * o2, z2)))
        G.append(col)
        LIP.append(lips)
        BAND.append(bands)
        ZZ.append(zs)
    rows = R + (2 if cap > 0 else 0)
    ncol = n if closed else n - 1
    acc.sm = shade == "smooth"
    # per-vertex upness (grid finite differences) so lit-top / shade boundaries are split smoothly
    NZ = []
    for i in range(n):
        ia = (i - 1) % n if closed else max(0, i - 1)
        ib = (i + 1) % n if closed else min(n - 1, i + 1)
        colz = []
        for j in range(R + 1):
            ja, jb = max(0, j - 1), min(R, j + 1)
            du = _sub(acc.V[G[ib][j]], acc.V[G[ia][j]])
            dv = _sub(acc.V[G[i][jb]], acc.V[G[i][ja]])
            nn = _cross(du, dv)
            L_ = math.sqrt(_dot(nn, nn)) or 1.0
            colz.append(sgn * nn[2] / L_)
        NZ.append(colz)
    for i in range(ncol):
        i1 = (i + 1) % n
        x, y, zf, H = S[i]
        um = F.U[i] + 0.5 * res
        near = [op for op in ops if op.near(um)]
        Hs = max(H, 0.5)
        for j in range(rows):
            if j < R:
                zm = (ZZ[i][j] + ZZ[i][j + 1]) / 2
                corners = ((i, j), (i1, j), (i1, j + 1), (i, j + 1))
                if any(cn in INS and cn not in SNAP for cn in corners):
                    continue
                hit = next((INS[cn] for cn in corners if cn in INS), None)
                if hit:
                    op_, P_ = hit
                    uv = [SNAP[cn] if cn in SNAP else (UZ[cn[0]][0], UZ[cn[0]][1][cn[1]]) for cn in corners]
                    am = sum(F.rel(q[0], op_.s) for q in uv) / 4
                    bm = sum(q[1] for q in uv) / 4 - op_.zb
                    if _pip(P_, am, bm):
                        continue
            elif any(op.capcut(um) for op in near):
                continue
            q = (G[i][j], G[i1][j], G[i1][j + 1], G[i][j + 1])
            V0, V1, V2, V3 = acc.V[q[0]], acc.V[q[1]], acc.V[q[2]], acc.V[q[3]]
            d02 = _sub(V2, V0)
            d13 = _sub(V3, V1)
            if _dot(d02, d02) < _dot(d13, d13):   # split along the shorter diagonal: follows creases
                tris = ((q[0], q[1], q[2]), (q[0], q[2], q[3]))
            else:
                tris = ((q[0], q[1], q[3]), (q[1], q[2], q[3]))
            hk = _hash(BAND[i][min(j, R)], 0, 3, seed)
            # one material per quad (per-triangle choice saw-tooths along level colour lines)
            qn = _cross(d02, d13)
            ql = math.sqrt(_dot(qn, qn)) or 1.0
            nz = sgn * qn[2] / ql
            zc = (V0[2] + V1[2] + V2[2] + V3[2]) / 4
            if j >= R or min(NZ[i][j], NZ[i1][j], NZ[i1][j + 1], NZ[i][j + 1]) > 0.55:
                bc_ = _vor(V0[0], V0[1], facet, seed)[0]
                mt = M["moss"] if moss and _hash(bc_[0], bc_[1], int(zc // 1.5), seed + 3) < moss * 0.9 else M["top"]
            else:
                t01 = (zc - zf) / Hs
                if t01 < 0.3 + 0.24 * (hk - 0.5):
                    mt = M["base"]
                elif t01 > 0.8 + 0.2 * (hk - 0.5):
                    mt = M["top"]
                else:
                    mt = M["mid"]
            if j < R:
                for op in near:
                    m2 = op.mat(um, zc, nz)
                    if m2:
                        mt = m2
                        break
                split = None
                for op in near:
                    corners = ((i, j), (i1, j), (i1, j + 1), (i, j + 1))
                    uv = [SNAP[cn] if cn in SNAP else (UZ[cn[0]][0], UZ[cn[0]][1][cn[1]]) for cn in corners]
                    fs = [op.mat2(uu, zz) for uu, zz in uv]
                    if any(f_ is None for f_ in fs):
                        continue
                    vals = [f_[0] for f_ in fs]
                    hi_, lo_ = fs[0][1], fs[0][2]
                    if lo_ is None:
                        t01_ = (zc - zf) / Hs
                        lo_ = M["base"] if t01_ < 0.3 else (M["top"] if t01_ > 0.8 else M["mid"])
                    if min(vals) >= 0:
                        mt = hi_
                    elif max(vals) < 0:
                        mt = lo_
                    else:
                        split = (vals, hi_, lo_)
                    break
                if split is None and mt not in (M["moss"],) and not any(op.mat2(um, zc) for op in near):
                    vals = [NZ[i][j] - 0.55, NZ[i1][j] - 0.55, NZ[i1][j + 1] - 0.55, NZ[i][j + 1] - 0.55]
                    t01 = (zc - zf) / Hs
                    band_m = M["base"] if t01 < 0.3 else (M["top"] if t01 > 0.8 else M["mid"])
                    if min(vals) < 0 <= max(vals):
                        split = (vals, M["top"], band_m)
                    elif min(vals) >= 0:
                        mt = M["top"] if mt != M["moss"] else mt
                    else:
                        # colour bands (dark foot / face / lit top) split along their exact contour
                        tv = [(ZZ[c_][r_] - S[c_][2]) / max(S[c_][3], 0.5) for c_, r_ in
                              ((i, j), (i1, j), (i1, j + 1), (i, j + 1))]
                        for thr, hi_b, lo_b in ((0.3, M["mid"], M["base"]), (0.8, M["top"], M["mid"])):
                            vv = [t_ - thr for t_ in tv]
                            if min(vv) < 0 <= max(vv):
                                split = (vv, hi_b, lo_b)
                                break
                        if split is None:
                            mt = band_m
                if split:
                    vals, hi_, lo_ = split
                    pos, neg = [], []
                    for k in range(4):
                        k2 = (k + 1) % 4
                        va, vb = vals[k], vals[k2]
                        (pos if va >= 0 else neg).append(q[k])
                        if (va >= 0) != (vb >= 0):
                            t_ = va / (va - vb)
                            A_, B_ = acc.V[q[k]], acc.V[q[k2]]
                            m_ = acc.v(tuple(A_[c] + (B_[c] - A_[c]) * t_ for c in range(3)))
                            pos.append(m_)
                            neg.append(m_)
                    for poly, mm in ((pos, hi_), (neg, lo_)):
                        for k in range(1, len(poly) - 1):
                            t = (poly[0], poly[k], poly[k + 1])
                            if sgn < 0:
                                t = (t[0], t[2], t[1])
                            acc.tri(*t, mm)
                    continue
            for t in tris:
                if sgn < 0:
                    t = (t[0], t[2], t[1])
                acc.tri(*t, mt)
    acc.sm = False
    # ledge anchors: lip vertices whose upper neighbour is not a lip -> shelf top
    groups = {}
    for i in range(n):
        for j in range(1, R):
            if LIP[i][j] and not LIP[i][j + 1]:
                key = (BAND[i][j], round(ZZ[i][j] / 1.5))
                groups.setdefault(key, []).append((i, j))
    ledges_out = []
    for key, L in groups.items():
        if len(L) * res < 1.0:
            continue
        outer = [acc.V[G[i][j]] for i, j in L]
        inner = [acc.V[G[i][j + 1]] for i, j in L]
        mid = [((o[0] + q[0]) / 2, (o[1] + q[1]) / 2, o[2]) for o, q in zip(outer, inner)]
        cx = sum(p[0] for p in mid) / len(mid)
        cy = sum(p[1] for p in mid) / len(mid)
        cz = sum(p[2] for p in mid) / len(mid)
        nx = sum(F.N[i][0] for i, _ in L) / len(L)
        ny = sum(F.N[i][1] for i, _ in L) / len(L)
        ledges_out.append({"pos": (cx, cy, cz), "normal": (nx, ny), "length": len(L) * res,
                           "depth": ledge_depth, "points": outer})
    ledges_out.sort(key=lambda a: a["pos"][2])
    # vines and blooms
    if vines > 0:
        Rv = random.Random(seed * 13 + 1)
        step = max(1, int(1.2 / res))
        starts = [(i, R) for i in range(0, n, step)]
        for lg in ledges_out:
            for p in lg["points"][::max(1, int(1.5 / res))]:
                starts.append(p)
        for st in starts:
            if Rv.random() > vines:
                continue
            if isinstance(st[0], int) and len(st) == 2:
                i = st[0]
                top = acc.V[G[i][R]]
            else:
                top = st
                i = min(range(n), key=lambda k: (S[k][0] - top[0]) ** 2 + (S[k][1] - top[1]) ** 2)
            x, y, zf, H = S[i]
            nx, ny = F.N[i]
            tx, ty = F.T[i]
            Lv = min(Rv.uniform(1.0, 4.5), max(0.5, top[2] - zf - 0.5))
            wv = Rv.uniform(0.3, 0.7)
            segs = 4
            pts = []
            for k in range(segs + 1):
                z = top[2] - Lv * k / segs
                d, _, _ = field(x, y, z)
                o = max(F.prof(z - zf, H) + d, (top[0] - x) * nx + (top[1] - y) * ny - 0.2 * k) + 0.12
                sway = 0.15 * math.sin(k * 1.7 + i)
                ww = wv * (1 - 0.5 * k / segs)
                cxp, cyp = top[0] + tx * sway, top[1] + ty * sway
                base_o = (cxp - x) * nx + (cyp - y) * ny
                cxp += nx * (o - base_o)
                cyp += ny * (o - base_o)
                pts.append(((cxp - tx * ww / 2, cyp - ty * ww / 2, z), (cxp + tx * ww / 2, cyp + ty * ww / 2, z)))
            ref = (x - nx * 5, y - ny * 5, top[2])
            ids = [(acc.v(a), acc.v(b)) for a, b in pts]
            for k in range(segs):
                acc.quad_out(ids[k][0], ids[k][1], ids[k + 1][1], ids[k + 1][0], M["vine"], ref)
            if Rv.random() < 0.6:
                p = pts[Rv.randint(0, 2)][0]
                _octa(acc, (p[0] + nx * 0.15, p[1] + ny * 0.15, p[2]), Rv.uniform(0.2, 0.4), M["bloom"])
    planting = _planted_ledges(acc, planted or (), ledge_width, F, S, ops, surface, M, seed, anchor, closed, lod)
    op_res = []
    for op in ops:
        t0 = acc.tris
        r_ = op.build(acc, sgn, lod)
        r_["tris"] = acc.tris - t0
        op_res.append(r_)
    crest = [acc.V[G[i][R]] for i in range(n)]
    top_edge = [acc.V[G[i][-1]] for i in range(n)]
    foot = [(S[i][0], S[i][1], S[i][2]) for i in range(n)]
    occ = []
    stp = max(1, int(6.0 / res))
    for i in range(0, n - 1, stp):
        j = min(n - 1, i + stp)
        z0_, z1_ = max(S[i][2], S[j][2]), min(S[i][2] + S[i][3], S[j][2] + S[j][3])
        a = (S[i][0] - F.N[i][0] * 1.2, S[i][1] - F.N[i][1] * 1.2)
        b = (S[j][0] - F.N[j][0] * 1.2, S[j][1] - F.N[j][1] * 1.2)
        if z1_ - z0_ > 3.0 and not any(op.near(F.U[i]) or op.near(F.U[j]) for op in ops):
            occ.append((a, b, z0_ + 0.3, z1_ - 0.5))
            if occlude:
                nk.occluder(a, b, z0_ + 0.3, z1_ - 0.5)
    if back:
        cliff(path, height, z0, closed, "left" if side == "right" else "right", anchor, seed, palette,
              batter=batter, overhang=overhang, strata=strata, strata_thickness=strata_thickness,
              strata_dip=strata_dip, ledges=ledges, ledge_depth=ledge_depth, cracks=cracks,
              crack_depth=crack_depth, facet=facet, relief=relief, noise=noise, noise_scale=noise_scale,
              buttress=buttress, fissure=fissure, top_rough=top_rough, cap=cap, sink=sink, talus=talus,
              smooth=smooth, moss=moss, vines=vines, lod=lod, res=res, group=group, flat_cap=flat_cap, _acc=acc)
    area = sum(math.hypot(S[(i + 1) % n][0] - S[i][0], S[(i + 1) % n][1] - S[i][1]) * S[i][3] for i in range(ncol))
    t_before = acc.tris - t_start
    tris = acc.tris if _acc else acc.flush()
    return {"tris": tris, "area": area, "tris_per_m2": round(t_before / max(area, 1.0), 1), "crest": crest, "top_edge": top_edge, "foot": foot, "ledges": ledges_out,
            "openings": op_res, "occluders": occ, "length": F.L, "frame": F, "res": res, "planting": planting}


def _planted_ledges(acc, specs, width0, F, S, ops, surface, M, seed, anchor, closed, lod):
    """Planted ledges (cliff(ledges=[-5, -11]) or planted=[...]): continuous benches corbelled out of the face,
    each a flat soil top (moss material) 1.5..3 m deep behind a broken kerb of rock, on a corbel that slopes back
    into the face. A spec is a number z or {"z", "width" (2.2), "span" (s0, s1 arclength m, default the whole
    face), "level" (True: one height, taken where the span starts; False: follows the top / foot line)}.
    z < 0 = metres below the cliff TOP, z >= 0 = above the foot (below the top line when anchor="top" either
    way round: -5 and 5 mean the same there). Benches break at openings and where the face is too low.
    Returns [{z, width, length, span, points [(x, y, z)] every ~2 m along the middle of the soil, normal,
    polygon (soil outline), segments [{points, polygon, span}]}], one per spec, in the order given."""
    out = []
    n = len(S)
    L = F.L
    step = 1.0 if lod < 2 else 1.5
    for q, sp_ in enumerate(specs):
        sp_ = dict(sp_) if isinstance(sp_, dict) else {"z": float(sp_)}
        zr = float(sp_.get("z", -5.0))
        w = min(3.0, max(1.2, float(sp_.get("width", width0))))
        s0, s1 = sp_.get("span", (0.0, L))
        s0, s1 = max(0.0, float(s0)), min(L, float(s1))
        level = sp_.get("level", True)
        below = zr < 0 or anchor == "top"

        def zl_at(u):
            _x, _y, zf, H, _nx, _ny = F.at(u)
            return (zf + H - abs(zr)) if below else zf + zr
        z_ref = zl_at(s0)
        m = max(2, int(round((s1 - s0) / step)))
        segs, cur = [], []
        for k in range(m + 1):
            u = s0 + (s1 - s0) * k / m
            x, y, zf, H, nx, ny = F.at(u)
            zl = z_ref if level else zl_at(u)
            ok = zf + 1.2 < zl < zf + H - 0.8 and not any(op.blocks_ledge(u, zl) for op in ops)
            if not ok:
                if len(cur) > 2:
                    segs.append(cur)
                cur = []
                continue
            cs = [surface(u, zl + dz)[1] for dz in (-1.0, -0.3, 0.3, 1.0, 1.8)]
            c_in = min(cs) - 0.35                        # buried in the rock behind
            hsh = _hash(int(u // 2.3), q, 1, seed + 61)
            hs2 = _hash(k, q, 2, seed + 62)
            c_out = max(cs[:3]) + w * (0.8 + 0.34 * hsh) + 0.55 * (hs2 - 0.5)
            cur.append((u, zl, zf, H, c_in, c_out, hsh, hs2))
        if len(cur) > 2:
            segs.append(cur)
        seg_out, all_pts, all_poly, length = [], [], [], 0.0
        nxs = nys = 0.0
        for seg in segs:
            rows = []
            for (u, zl, zf, H, c_in, c_out, hsh, hs2) in seg:
                kerb = 0.04 + 0.5 * hs2 * hs2 * (1.0 if hsh > 0.3 else 0.25)  # broken kerb stones stand proud
                drop = 0.55 + 0.5 * hsh
                under = min(zl - zf - 0.3, 1.2 + 1.1 * (c_out - c_in - 0.35) * (0.8 + 0.4 * hs2))
                P_ = F.surf
                zc = zl - 0.22 * (hs2 - 0.35)                             # the rim is not level
                rows.append((acc.v(P_(u, zl, c_in)),                       # 0 soil, back
                             acc.v(P_(u, zl, c_out - 0.5)),                # 1 soil, front
                             acc.v(P_(u, zc + kerb, c_out - 0.32)),        # 2 kerb top, inner
                             acc.v(P_(u, zc + kerb - 0.06, c_out)),        # 3 kerb top, outer
                             acc.v(P_(u, zl - drop, c_out - 0.12 * hs2)),  # 4 front face, bottom
                             acc.v(P_(u, zl - under, c_in + 0.2)),         # 5 corbel root in the face
                             P_(u, zl - 0.3, (c_in + c_out) / 2 - 0.2)))   # (a point inside the bench)
            mats_ = (M["moss"], M["top"], M["top"], M["mid"], M["base"])
            for a_, b_ in zip(rows, rows[1:]):
                ref = tuple((a_[6][c] + b_[6][c]) / 2 for c in range(3))
                for j in range(5):
                    acc.quad_out(a_[j], b_[j], b_[j + 1], a_[j + 1], mats_[j], ref)
            for r_, o_ in ((rows[0], rows[1]), (rows[-1], rows[-2])):      # closed ends
                for j in range(1, 5):
                    acc.tri_out(r_[0], r_[j], r_[j + 1], M["mid"], o_[6])
            back = [acc.V[r_[0]] for r_ in rows]
            front = [acc.V[r_[1]] for r_ in rows]
            mid = [((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2, a_[2]) for a_, b_ in zip(back, front)]
            st2 = max(1, int(round(2.0 / step)))
            pts = mid[st2 // 2::st2] or mid[:1]
            poly = back + front[::-1]
            sl = seg[-1][0] - seg[0][0]
            seg_out.append({"points": pts, "polygon": poly, "span": (seg[0][0], seg[-1][0]), "length": sl})
            all_pts += pts
            all_poly = all_poly or poly
            length += sl
            for (u, *_r) in seg:
                nx, ny = F.at(u)[4:6]
                nxs += nx
                nys += ny
        nl = math.hypot(nxs, nys) or 1.0
        out.append({"z": (seg_out and seg_out[0]["points"][0][2]) or z_ref, "width": w - 0.5, "length": length,
                    "span": (s0, s1), "points": all_pts, "normal": (nxs / nl, nys / nl), "polygon": all_poly,
                    "segments": seg_out})
    return out


# ------------------------------------------------------------------------------------------- basin
def _offset_loop(P, d, sgn_out):
    """Offset a closed loop by d[i] metres outward (sgn_out = +1: right of travel is outward)."""
    n = len(P)
    T = _tangents([p[0] for p in P], [p[1] for p in P], True)
    return [(P[i][0] + sgn_out * T[i][1] * d[i], P[i][1] - sgn_out * T[i][0] * d[i]) for i in range(n)]


def basin(outline, depth=10.0, floor=0.0, tiers=(), openings=(), seed=1, palette="lagoon", batter=0.12,
          step=1.0, ramp=6.0, lod=0, group=None, shelf_mat=None, **kw):
    """A sunk basin ringed by cliffs. outline: closed polygon at the FLOOR (water edge), any orientation.
    depth: number or f(x, y) (raise one wall for a skull). tiers: [{"z": height above floor, "width": >= 3 m,
    "span": (s0, s1) arclength along the outline or None for the whole ring}] sorted by z: walkable shelves
    stepping the wall back. ramp: metres over which a partial tier fades in. openings: cliff opening dicts
    with "s" measured along the OUTLINE and "wall": index of the wall run (0 = lowest) they belong to.
    Remaining kw go to cliff(). Returns {walls[cliff results], shelves[{polygon, z, width}], rim, floor,
    tris}. Walls face inward; caps run back over each shelf so the shelf rock is continuous."""
    M = mats(palette)
    P = _resample([(p[0], p[1]) for p in outline], step, True)
    if math.hypot(P[0][0] - P[-1][0], P[0][1] - P[-1][1]) < 1e-6:
        P.pop()
    ccw = _signed_area(P) > 0
    side, sgn_out = ("left", 1) if ccw else ("right", -1)
    n = len(P)
    U = [0.0]
    for i in range(1, n):
        U.append(U[-1] + math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]))
    Ltot = U[-1] + math.hypot(P[0][0] - P[-1][0], P[0][1] - P[-1][1])
    D = [float(depth(*p)) if callable(depth) else float(depth) for p in P]
    tiers = sorted(tiers, key=lambda t: t["z"])

    def mask(t, u):
        sp = t.get("span")
        if not sp:
            return 1.0
        s0, s1 = sp
        a = (u - s0) % Ltot
        Ls = (s1 - s0) % Ltot
        return _ss(0, ramp, a) * _ss(0, ramp, Ls - a) if a <= Ls else 0.0
    nt = len(tiers)
    Lv = [[0.0] * (nt + 2) for _ in range(n)]   # level k bottom of wall k
    Off = [[0.0] * (nt + 1) for _ in range(n)]
    for i in range(n):
        Lv[i][nt + 1] = D[i]
        for k in range(nt, 0, -1):
            m = mask(tiers[k - 1], U[i])
            Lv[i][k] = m * min(tiers[k - 1]["z"], D[i]) + (1 - m) * Lv[i][k + 1]
        for k in range(1, nt + 1):
            m = mask(tiers[k - 1], U[i])
            Off[i][k] = Off[i][k - 1] + batter * (Lv[i][k] - Lv[i][k - 1]) + tiers[k - 1]["width"] * m + 0.0
    acc = Acc(group)
    walls, shelves, tris = [], [], 0
    for k in range(nt + 1):
        path_k = _offset_loop(P, [Off[i][k] for i in range(n)], sgn_out)
        hk = [Lv[i][k + 1] - Lv[i][k] for i in range(n)]
        present = [h > 0.05 for h in hk]
        if not any(present):
            continue
        runs = []
        if all(present):
            runs.append((list(range(n)), True))
        else:
            start = next(i for i in range(n) if not present[i])
            cur = []
            for q in range(1, n + 1):
                i = (start + q) % n
                if present[i]:
                    cur.append(i)
                elif cur:
                    runs.append(([(cur[0] - 1) % n] + cur + [(cur[-1] + 1) % n], False))
                    cur = []
            if cur:
                runs.append(([(cur[0] - 1) % n] + cur + [(cur[-1] + 1) % n], False))
        for idx, closed in runs:
            ops = []
            for o in openings:
                if o.get("wall", 0) != k:
                    continue
                s = float(o["s"]) % Ltot
                i0 = min(range(n), key=lambda q: abs(((U[q] - s + Ltot / 2) % Ltot) - Ltot / 2))
                if i0 not in idx:
                    continue
                pos = idx.index(i0)
                ss = sum(math.hypot(path_k[idx[q]][0] - path_k[idx[q - 1]][0],
                                    path_k[idx[q]][1] - path_k[idx[q - 1]][1]) for q in range(1, pos + 1))
                oo = dict(o)
                oo["s"] = ss
                ops.append(oo)
            cap = (tiers[k]["width"] + 0.8) if k < nt else kw.get("cap", 1.5)
            cw = dict(kw)
            cw.pop("cap", None)
            cw.setdefault("shade", "smooth")
            if k < nt:
                cw.setdefault("top_rough", 0.25)
            r = cliff([(path_k[i][0], path_k[i][1], floor + Lv[i][k]) for i in idx], [hk[i] for i in idx],
                      closed=closed, side=side, seed=seed, palette=palette, batter=batter, openings=ops,
                      cap=cap, lod=lod, flat_cap=k < nt, _acc=acc, **cw)
            r["wall"] = k
            walls.append(r)
        if k < nt:
            t = tiers[k]
            front = _offset_loop(P, [Off[i][k] + batter * (Lv[i][k + 1] - Lv[i][k]) + 0.6 for i in range(n)], sgn_out)
            back_ = _offset_loop(P, [Off[i][k + 1] - 0.4 for i in range(n)], sgn_out)
            ids = [i for i in range(n) if mask(t, U[i]) > 0.98]
            if ids:
                # split into contiguous runs
                runs, cur = [], [ids[0]]
                for a, b in zip(ids, ids[1:]):
                    if b == a + 1:
                        cur.append(b)
                    else:
                        runs.append(cur)
                        cur = [b]
                runs.append(cur)
                if len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == n - 1:
                    runs[0] = runs.pop() + runs[0]
                z = floor + t["z"]
                for run in runs:
                    poly = [(front[i][0], front[i][1], z) for i in run] + [(back_[i][0], back_[i][1], z)
                                                                           for i in run[::-1]]
                    shelves.append({"polygon": poly, "z": z, "width": t["width"], "tier": k,
                                    "closed": len(run) == n})
    capw = kw.get("cap", 1.5)
    rim_xy = _offset_loop(P, [Off[i][nt] + batter * (D[i] - Lv[i][nt]) + capw for i in range(n)], sgn_out)
    rim = [(rim_xy[i][0], rim_xy[i][1], floor + D[i]) for i in range(n)]
    tris = acc.flush()
    return {"walls": walls, "shelves": shelves, "rim": rim, "floor": [(p[0], p[1], floor) for p in P],
            "tris": tris, "openings": [o for w in walls for o in w["openings"]]}


# ------------------------------------------------------------------------------------------- masses
def _footprint(x, y, w, d, seed, n=28, lobes=0.18):
    pts = []
    for k in range(n):
        t = TAU * k / n
        r = 1 + lobes * _fbm(math.cos(t) * 1.3 + seed, math.sin(t) * 1.3, 0.3, seed + 21, 2)
        pts.append((x + w / 2 * r * math.cos(t), y + d / 2 * r * math.sin(t), t))
    return pts


def _cap(acc, crest, apex_z, mode, M, seed, moss=0.2):
    """Close a crest ring with a cap: mode 'flat' (mesa), 'cone' (spire), 'dome' (shoulder)."""
    n = len(crest)
    cx = sum(p[0] for p in crest) / n
    cy = sum(p[1] for p in crest) / n
    zc = sum(p[2] for p in crest) / n
    rings = [crest]
    for k, f in enumerate((0.35, 0.65, 0.88)):
        ring = []
        for i, p in enumerate(crest):
            x = p[0] + (cx - p[0]) * f
            y = p[1] + (cy - p[1]) * f
            if mode == "flat":
                z = p[2] * (1 - f) + zc * f + 0.25 * _vn(x * 0.4, y * 0.4, k, seed)
            elif mode == "cone":
                z = p[2] + (apex_z - p[2]) * f ** 1.2 + 0.4 * (_vn(x * 0.5, y * 0.5, k, seed) - 0.5)
            else:
                z = p[2] + (apex_z - p[2]) * math.sin(f * PI / 2) + 0.4 * (_vn(x * 0.4, y * 0.4, k, seed) - 0.5)
            ring.append((x, y, z))
        rings.append(ring)
    ids = [[acc.v(p) for p in r] for r in rings]
    apex = acc.v((cx, cy, apex_z if mode != "flat" else zc + 0.2))
    for r in range(len(rings) - 1):
        for i in range(n):
            a, b, c, d = ids[r][i], ids[r][(i + 1) % n], ids[r + 1][(i + 1) % n], ids[r + 1][i]
            for t in ((a, b, c), (a, c, d)):
                P = [acc.V[q] for q in t]
                nn = _nrm(*P)
                if nn[2] < 0:
                    t = (t[0], t[2], t[1])
                    nn = (-nn[0], -nn[1], -nn[2])
                mt = M["moss"] if _vn(P[0][0] * 0.3, P[0][1] * 0.3, 1.1, seed) < moss else M["top"]
                acc.tri(*t, mt)
    for i in range(n):
        t = (ids[-1][i], ids[-1][(i + 1) % n], apex)
        if _nrm(*[acc.V[q] for q in t])[2] < 0:
            t = (t[0], t[2], t[1])
        acc.tri(*t, M["top"])
    return (cx, cy, max(acc.V[apex][2], zc))


def _mass(acc, x, y, z, w, d, h, shape, seed, palette, lod, taper=None, **kw):
    M = mats(palette)
    fp = _footprint(x, y, w, d, seed)
    r = (w + d) / 4
    if taper is None:
        taper = {"spire": 0.62, "mesa": 0.1, "shoulder": 0.3}[shape]
    th0 = _hash(seed, 3, 3, 3) * TAU
    if shape == "shoulder":
        hts = [h * (0.3 + 0.7 * ((1 + math.cos(p[2] - th0)) / 2) ** 1.4) for p in fp]
    else:
        hts = [h * (1 + 0.06 * _fbm(math.cos(p[2]), math.sin(p[2]), 2.0, seed, 2)) for p in fp]
    opts = dict(batter=taper * r / max(h, 1.0), top_rough=0.1 * h if shape == "spire" else 0.04 * h, cap=0,
                strata_thickness=max(1.6, h / 12), strata_dip=0.25, facet=max(2.0, min(5.0, r / 2.5)),
                relief=0.5 + 0.02 * h, ledges=0.08 if r > 6 else 0.03, ledge_depth=0.6 + 0.02 * h)
    opts.update(kw)
    res = cliff([(p[0], p[1], z) for p in fp], hts, closed=True, side="right", seed=seed, palette=palette,
                lod=lod, _acc=acc, **opts)
    top = max(p[2] for p in res["crest"])
    mode = {"spire": "cone", "mesa": "flat", "shoulder": "dome"}[shape]
    apex_z = top + (0.05 * h if shape == "spire" else 0.5)
    summit = _cap(acc, res["crest"], apex_z, mode, M, seed, kw.get("moss", M["moss_default"]))
    res["summit"] = summit
    res["footprint"] = [(p[0], p[1]) for p in fp]
    return res


def crag(x, y, z=0.0, width=14.0, depth=None, height=40.0, shape="spire", peaks=3, taper=None, seed=1,
         palette="court", lod=0, group=None, boulders_n=6, **kw):
    """Free-standing rock mass. shape: 'spire' (tapering needle, 15..80 m), 'mesa' (sheer sides, flat top for
    a castle), 'shoulder' (asymmetric dome). peaks: 1..5 masses clustered for real silhouette breakup
    (satellites 45..75 % height). taper: 0..0.9 share of the radius lost to the top. Extra kw -> cliff().
    Returns {tris, summit (x, y, z), footprint (main mass), masses [cliff results], ledges, boulders}."""
    acc = Acc(group)
    depth = depth or width * 0.85
    R = random.Random(seed * 101 + 7)
    masses = [_mass(acc, x, y, z, width, depth, height, shape, seed, palette, lod, taper, **kw)]
    for k in range(1, max(1, peaks)):
        ang = R.uniform(0, TAU)
        dist = R.uniform(0.35, 0.55) * width
        f = R.uniform(0.45, 0.75)
        sw = width * R.uniform(0.45, 0.65)
        shp = shape if shape != "mesa" else "shoulder"
        masses.append(_mass(acc, x + math.cos(ang) * dist, y + math.sin(ang) * dist * depth / width, z, sw,
                            sw * R.uniform(0.7, 1.0), height * f, shp, seed + 17 * k, palette, lod, taper, **kw))
    bl = []
    if boulders_n:
        pts = []
        for k in range(boulders_n):
            ang = R.uniform(0, TAU)
            pts.append((x + math.cos(ang) * width * R.uniform(0.6, 0.85), y + math.sin(ang) * depth * R.uniform(0.6, 0.85), z))
        bl = boulders(points=pts, size=(1.0, 2.8), seed=seed + 5, palette=palette, lod=lod, _acc=acc)
    tris = acc.flush()
    return {"tris": tris, "summit": masses[0]["summit"], "footprint": masses[0]["footprint"], "masses": masses,
            "ledges": [l for m in masses for l in m["ledges"]], "boulders": bl, "height": height}


def outcrop(x, y, z=0.0, width=16.0, depth=None, height=8.0, shape="shoulder", peaks=2, boulders=6, seed=1,
            palette="hexwood", lod=0, group=None, **kw):
    """A low knuckle of rock (wider than tall) with talus boulders: shapes as crag(). Returns as crag()."""
    return crag(x, y, z, width, depth or width * 0.7, height, shape, peaks, kw.pop("taper", None), seed, palette,
                lod, group, boulders_n=boulders, **kw)


# ------------------------------------------------------------------------------------------- boulders
_ICO = {}


def _icosphere(sub):
    if sub in _ICO:
        return _ICO[sub]
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    V = [tuple(c / math.sqrt(sum(q * q for q in v)) for c in v) for v in V]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    for _ in range(sub):
        mid, NF = {}, []

        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                p = [(V[a][i] + V[b][i]) / 2 for i in range(3)]
                L = math.sqrt(sum(q * q for q in p))
                V.append(tuple(q / L for q in p))
                mid[k] = len(V) - 1
            return mid[k]
        for a, b, c in F:
            ab, bc, ca = m(a, b), m(b, c), m(c, a)
            NF += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = NF
    _ICO[sub] = (V, F)
    return V, F


BOULDER_SHAPES = ("block", "slab", "shard", "split", "lump")


def boulder(x, y, z, size=1.5, shape=None, seed=1, sink=0.25, yaw=None, palette="lagoon", lod=0, group=None,
            moss=None, _acc=None):
    """One boulder of the five-shape family (shape 0..4 or name; None = by seed), size = longest extent
    (0.3..8 m), sunk 'sink' of its height into the ground at z. Planar cuts give flat chiselled facets.
    ~60 tris/m^2: 80 tris (< 1 m), 320 (1..3 m), 1280 (> 3 m); lod divides by 4.
    Returns {pos, size, shape, top, r}."""
    M = mats(palette)
    moss = M["moss_default"] if moss is None else moss
    acc = _acc or Acc(group)
    R = random.Random(seed * 977 + 13)
    if shape is None:
        shape = R.randrange(5)
    if isinstance(shape, str):
        shape = BOULDER_SHAPES.index(shape)
    sub = (1 if size < 1.0 else 2 if size < 3.0 else 3) - lod
    V, Fc = _icosphere(max(0, min(3, sub)))
    sc = [(1, 0.85, 0.7), (1.0, 0.8, 0.36), (0.5, 0.42, 1.0), (1, 0.85, 0.7), (1, 0.9, 0.75)][shape]
    ncut = [9, 6, 7, 8, 14][shape]
    cutd = [0.62, 0.7, 0.6, 0.62, 0.82][shape]
    yaw = R.uniform(0, TAU) if yaw is None else yaw
    planes = []
    for _ in range(ncut):
        th, ph = R.uniform(0, TAU), R.uniform(-0.5, 1.2)
        nrm = (math.cos(th) * math.cos(ph), math.sin(th) * math.cos(ph), math.sin(ph))
        planes.append((nrm, R.uniform(cutd, cutd + 0.18)))
    hr = size / 2

    def shape_pt(v, half=0):
        p = [v[0] * sc[0], v[1] * sc[1], v[2] * sc[2]]
        k = 1 + 0.06 * (_vn(v[0] * 2 + seed, v[1] * 2, v[2] * 2, seed) - 0.5)
        p = [q * k for q in p]
        for nrm, dd in planes:
            e = _dot(p, nrm) - dd
            if e > 0:
                p = [p[i] - nrm[i] * e for i in range(3)]
        if half:
            e = p[0] * half - 0.04
            if e < 0:
                p[0] -= half * e
        return p
    pieces = [(0, (0, 0))] if shape != 3 else [(1, (0.06, 0.0)), (-1, (-0.06, 0.02))]
    cy, sy = math.cos(yaw), math.sin(yaw)
    zmin = min(v[2] * sc[2] for v in V) * hr
    hgt = (max(v[2] * sc[2] for v in V) - min(v[2] * sc[2] for v in V)) * hr
    dz = z - zmin * 1.0 - sink * hgt
    top = z
    for half, (gx, gy) in pieces:
        P = []
        for v in V:
            p = shape_pt(v, half)
            px, py, pz = p[0] * hr + gx * size, p[1] * hr + gy * size, p[2] * hr
            if half:
                tilt = 0.08 * half
                px, pz = px * math.cos(tilt) - pz * math.sin(tilt), px * math.sin(tilt) + pz * math.cos(tilt)
            P.append((x + px * cy - py * sy, y + px * sy + py * cy, dz + pz))
        top = max(top, max(p[2] for p in P))
        ids = [acc.v(p) for p in P]
        cen = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P), sum(p[2] for p in P) / len(P))
        for a, b, c in Fc:
            pa, pb, pc = P[a], P[b], P[c]
            if max(pa[2], pb[2], pc[2]) < z - 0.15:
                continue
            nn = _nrm(pa, pb, pc)
            zc = (pa[2] + pb[2] + pc[2]) / 3
            if nn[2] > 0.6:
                mt = M["moss"] if _vn(pa[0] * 0.8, pa[1] * 0.8, 0, seed) < moss else M["top"]
            elif zc < z + 0.3 * (top - z):
                mt = M["base"]
            else:
                mt = M["mid"]
            acc.tri_out(ids[a], ids[b], ids[c], mt, cen)
    if not _acc:
        acc.flush()
    return {"pos": (x, y, z), "size": size, "shape": BOULDER_SHAPES[shape], "top": top, "r": size / 2}


def boulders(points=None, area=None, count=12, size=(0.6, 2.5), sink=0.25, ground=None, seed=1,
             palette="lagoon", shapes=None, lod=0, group=None, moss=None, _acc=None):
    """Scatter of the boulder family. points [(x, y[, z])] or area (x0, y0, x1, y1) + count; ground f(x, y)
    for z (default the point's z or 0); size range of the longest extent (log-distributed); shapes = list of
    allowed shape ids. Returns the list of boulder() results."""
    acc = _acc or Acc(group)
    R = random.Random(seed * 53 + 1)
    if points is None:
        x0, y0, x1, y1 = area
        points = [(R.uniform(x0, x1), R.uniform(y0, y1)) for _ in range(count)]
    out = []
    for k, p in enumerate(points):
        z = p[2] if len(p) > 2 else (ground(p[0], p[1]) if ground else 0.0)
        s = math.exp(R.uniform(math.log(size[0]), math.log(size[1])))
        shp = R.choice(shapes) if shapes else None
        out.append(boulder(p[0], p[1], z, s, shp, seed * 1000 + k, sink, None, palette, lod, group, moss, acc))
    if not _acc:
        acc.flush()
    return out


# ------------------------------------------------------------------------------------------- arch and tunnel
def rock_arch(a, b, width=4.0, thick=2.2, rise=8.0, flare=1.9, seed=1, palette="hexwood", lod=0, res=None,
              relief=0.4, group=None, moss=None, _acc=None):
    """Natural rock arch from foot a to foot b (3D centre points on the ground). rise: crown underside height
    above the higher foot (2..40 m); width across (2..12, walkable if >= 3), thick vertical (1..6); flare:
    how much fatter the feet are (1..3). Returns {tris, crown (top centre), clear_z (underside at crown),
    deck [top centre line], feet}."""
    M = mats(palette)
    moss = M["moss_default"] if moss is None else moss
    res = _res(lod, res) * 1.6
    acc = _acc or Acc(group)
    field = Field(seed, 2.5, relief, 1.1, 0.05, 0.12, 0.0, 0.0, 0.25, 0.3, 0.12, 1.8)
    ax, ay, az = a
    bx, by, bz = b
    span = math.hypot(bx - ax, by - ay)
    dx, dy = (bx - ax) / span, (by - ay) / span
    lx, ly = -dy, dx
    zc = max(az, bz) + rise + thick / 2

    def C(t):
        z0 = az + (bz - az) * t
        return (ax + (bx - ax) * t, ay + (by - ay) * t,
                z0 - 1.5 * (1 - math.sin(PI * t)) ** 4 + (zc - z0) * math.sin(PI * t) ** 0.7)
    L = span + 2 * rise
    nr = max(8, int(L / res))
    ns = 12
    rings, cens = [], []
    for r in range(nr + 1):
        t = r / nr
        p = C(t)
        q0, q1 = C(max(0, t - 0.01)), C(min(1, t + 0.01))
        tx, tz = (q1[0] - q0[0]) * dx + (q1[1] - q0[1]) * dy, q1[2] - q0[2]
        tl = math.hypot(tx, tz) or 1
        tx, tz = tx / tl, tz / tl
        ux, uz = -tz, tx   # in-plane normal (up at the crown)
        f = 1 + (flare - 1) * (1 - math.sin(PI * t)) ** 2
        ring = []
        for k in range(ns):
            ang = TAU * k / ns
            ca, sa = math.cos(ang), math.sin(ang)
            hw, hh = width / 2 * f, thick / 2 * f
            ex = ca * hw * (1 + 0.15 * abs(ca) ** 3)
            ez = sa * hh
            px = p[0] + lx * ex + dx * ux * ez
            py = p[1] + ly * ex + dy * ux * ez
            pz = p[2] + uz * ez
            d, _, _ = field(px, py, pz)
            rr = 1 + d / max(hw, hh) * 1.2
            ring.append((p[0] + (px - p[0]) * rr, p[1] + (py - p[1]) * rr, p[2] + (pz - p[2]) * rr))
        rings.append([acc.v(q) for q in ring])
        cens.append(p)
    for r in range(nr):
        for k in range(ns):
            k2 = (k + 1) % ns
            for t in ((rings[r][k], rings[r][k2], rings[r + 1][k2]), (rings[r][k], rings[r + 1][k2], rings[r + 1][k])):
                P = [acc.V[q] for q in t]
                nn = _nrm(*P)
                ref = cens[r]
                d = _dot(nn, _sub(P[0], ref))
                if d < 0:
                    nn = (-nn[0], -nn[1], -nn[2])
                mt = (M["moss"] if _vn(P[0][0] * 0.4, P[0][1] * 0.4, P[0][2] * 0.4, seed) < moss else M["top"]) \
                    if nn[2] > 0.55 else (M["base"] if nn[2] < -0.3 else M["mid"])
                acc.tri_out(*t, mt, ref)
    crown = C(0.5)
    deck = [(c[0], c[1], c[2] + thick / 2) for c in cens]
    tris = acc.tris if _acc else acc.flush()
    return {"tris": tris, "crown": (crown[0], crown[1], crown[2] + thick / 2), "clear_z": crown[2] - thick / 2,
            "deck": deck, "feet": (a, b)}


def tunnel(path, width=3.6, height=3.8, z0=0.0, seed=1, palette="circuit", shell=2.0, ends=(True, True),
           lod=0, res=None, floor_mat=None, relief=0.35, glow=None, group=None, skirt=True, _acc=None):
    """Rock tunnel along path [(x, y[, z floor])]. width x height = CLEAR profile (min 3.0 x 3.2 m: guests and
    2.45 m mascots); the rock never intrudes on it. shell: rock thickness of the outer mound (0 = interior
    only, e.g. where the tunnel runs inside a cliff: cut the portals with cliff openings kind "portal").
    glow: emissive colour for a crown strip (Circuit magenta). Returns {tris, floor (outline polygon at floor
    z), portals [(centre, direction out)], clear (w, h), centerline}."""
    if width < CLEAR_W or height < max(CLEAR_H, MASCOT_H):
        raise ValueError(f"tunnel {width} x {height} m is below the {CLEAR_W} x {CLEAR_H} m clear minimum")
    M = mats(palette)
    acc = _acc or Acc(group)
    res = _res(lod, res) * 1.5
    field = Field(seed, 2.2, relief, 1.0, 0.05, 0.1, 0.0, 0.0, 0.3, 0.3, 0.1, 1.5)
    pts = [(p[0], p[1], p[2] if len(p) > 2 else z0) for p in path]
    C = _resample(pts, res, False)
    T = _tangents([c[0] for c in C], [c[1] for c in C], False)
    hw, hs = width / 2, max(1.6, height - width / 2)
    prof = [(hw, 0.0)]
    nside = max(2, int(hs / res))
    prof += [(hw, hs * k / nside) for k in range(1, nside + 1)]
    ntop = max(8, int(PI * hw / res))
    prof += [(hw * math.cos(PI * k / ntop), hs + (height - hs) * math.sin(PI * k / ntop)) for k in range(1, ntop)]
    prof += [(-hw, hs * (1 - k / nside)) for k in range(0, nside + 1)]
    pn = []
    for k, (l, v) in enumerate(prof):
        if v <= hs + 1e-6 and abs(abs(l) - hw) < 1e-6:
            pn.append((math.copysign(1, l), 0.0))
        else:
            ang = math.atan2((v - hs) / (height - hs), l / hw)
            pn.append((math.cos(ang), math.sin(ang)))
    inner, outer, axis = [], [], []
    nC = len(C)
    for i, (x, y, z) in enumerate(C):
        rx, ry = T[i][1], -T[i][0]
        ri, ro = [], []
        for k, (l, v) in enumerate(prof):
            nl, nv = pn[k]
            px, py, pz = x + rx * l, y + ry * l, z + v
            d, _, _ = field(px, py, pz)
            e = 0.12 + max(0.0, d + relief * 0.4) * 0.8
            ri.append(acc.v((px + rx * nl * e, py + ry * nl * e, pz + nv * e)))
            if shell > 0:
                eo = e + shell + 0.8 * d + 0.5 * _fbm(px / 4, py / 4, pz / 4, seed + 3, 2)
                vv = pz + nv * eo
                if skirt and v < 0.01:
                    vv = z - 0.8
                ro.append(acc.v((px + rx * nl * eo, py + ry * nl * eo, vv)))
        inner.append(ri)
        outer.append(ro)
        axis.append((x, y, z + height * 0.45))
    nP = len(prof)
    for i in range(nC - 1):
        ref = ((axis[i][0] + axis[i + 1][0]) / 2, (axis[i][1] + axis[i + 1][1]) / 2, axis[i][2])
        dist_end = min(i, nC - 2 - i) * res
        for k in range(nP - 1):
            q = (inner[i][k], inner[i][k + 1], inner[i + 1][k + 1], inner[i + 1][k])
            mt = M["mid"] if dist_end < 4 else M["base"]
            acc.quad_out(*q, mt, ref, inward=True)
            if shell > 0:
                q = (outer[i][k], outer[i][k + 1], outer[i + 1][k + 1], outer[i + 1][k])
                P = acc.V[q[0]]
                nn = _nrm(acc.V[q[0]], acc.V[q[1]], acc.V[q[2]])
                mt = M["top"] if abs(nn[2]) > 0.6 else M["mid"]
                acc.quad_out(*q, mt, ref)
    for which, flag in ((0, ends[0]), (nC - 1, ends[1])):
        if flag and shell > 0:
            ref = (axis[which][0], axis[which][1], axis[which][2])
            dirx, diry = T[which]
            sgn = -1 if which == 0 else 1
            out_ref = (ref[0] - sgn * dirx * 5, ref[1] - sgn * diry * 5, ref[2])
            for k in range(nP - 1):
                acc.quad_out(inner[which][k], inner[which][k + 1], outer[which][k + 1], outer[which][k], M["mid"],
                             out_ref)
    fm = floor_mat or M["base"]
    left, right = [], []
    for i, (x, y, z) in enumerate(C):
        rx, ry = T[i][1], -T[i][0]
        right.append((x + rx * (hw + 0.1), y + ry * (hw + 0.1), z + 0.01))
        left.append((x - rx * (hw + 0.1), y - ry * (hw + 0.1), z + 0.01))
    for i in range(nC - 1):
        ids = [acc.v(p) for p in (left[i], right[i], right[i + 1], left[i + 1])]
        acc.quad_out(*ids, fm, (C[i][0], C[i][1], C[i][2] - 5))
    if glow:
        g = glow_mat(glow, 5.0)
        for i in range(nC - 1):
            x, y, z = C[i]
            x2, y2, z2 = C[i + 1]
            rx, ry = T[i][1], -T[i][0]
            w = 0.12
            ids = [acc.v((x - rx * w, y - ry * w, z + height + 0.05)), acc.v((x + rx * w, y + ry * w, z + height + 0.05)),
                   acc.v((x2 + rx * w, y2 + ry * w, z2 + height + 0.05)), acc.v((x2 - rx * w, y2 - ry * w, z2 + height + 0.05))]
            acc.quad_out(*ids, g, (x, y, z), inward=True)
    tris = acc.tris if _acc else acc.flush()
    floor = [(p[0], p[1], p[2] - 0.01) for p in left] + [(p[0], p[1], p[2] - 0.01) for p in right[::-1]]
    portals = [(C[0], (-T[0][0], -T[0][1])), (C[-1], T[-1])]
    return {"tris": tris, "floor": floor, "portals": portals, "clear": (width, height), "centerline": C}


# ------------------------------------------------------------------------------------------- standalone panels
def _panel(x, y, z, yaw, length, height, opening, **kw):
    fx, fy = math.sin(yaw), -math.cos(yaw)
    tx, ty = -fy, fx
    s = length / 2
    path = [(x - tx * s, y - ty * s, z), (x + tx * s, y + ty * s, z)]
    op = dict(opening)
    op["s"] = s + op.get("s", 0.0)
    return cliff(path, height, side="right", openings=[op], **kw)


def cave_mouth(x, y, z=0.0, yaw=0.0, width=6.0, height=5.0, depth=10.0, skull=False, panel=None, panel_h=None,
               irregularity=0.12, **kw):
    """Standalone: a cliff panel facing (sin yaw, -cos yaw) with a cave (or skull, skull=True; then width x
    height is the mouth and kw skull_width/skull_height/relief/grotto/glow apply) centred at (x, y), opening
    floor at z. Inside a land's own cliff, pass the same dict as cliff(openings=[...]) instead.
    Returns the cliff result with result['opening'] = the cave/skull anchors."""
    op = {"kind": "skull" if skull else "cave", "width": width, "height": height, "depth": depth,
          "irregularity": irregularity, "z": 0.0}
    for k in ("skull_width", "skull_height", "relief", "grotto", "glow", "teeth", "moss", "rim", "interior", "p",
              "vines", "vine_length", "cracks", "jaw_rocks", "socket", "socket_depth", "socket_glow", "mouth_glow",
              "glow_depth", "mouth_color", "mouth_p", "tilt", "facet"):
        if k in kw:
            op[k] = kw.pop(k)
    sh = op.get("skull_height", 16.0) if skull else height
    sw = op.get("skull_width", 12.5) if skull else width
    panel = panel or sw * 2.6
    panel_h = panel_h or (sh * 1.25 + 2)
    r = _panel(x, y, z - 1.0, yaw, panel, panel_h, dict(op, z=1.0), **kw)
    r["opening"] = r["openings"][0]
    return r


def stair_cut(x, y, z_low, z_high, yaw=0.0, width=3.2, rise=RISE, going=GOING, panel_extra=8.0, **kw):
    """Standalone: a cliff panel from z_low to z_high facing (sin yaw, -cos yaw) with a flight hewn into it,
    starting at (x, y) and climbing to the panel's left as you face it. Returns the cliff result with
    result['stair'] = {treads, bottom, top, rail, count}."""
    H = z_high - z_low
    n = int(math.ceil(H / rise))
    run = n * going
    L = run + 2 * panel_extra
    fx, fy = math.sin(yaw), -math.cos(yaw)
    tx, ty = -fy, fx
    path = [(x - tx * panel_extra, y - ty * panel_extra, z_low), (x + tx * (run + panel_extra), y + ty * (run + panel_extra), z_low)]
    r = cliff(path, H, side="right", openings=[{"kind": "stair", "s": panel_extra, "width": width, "rise": rise,
                                                "going": going}], **kw)
    r["stair"] = r["openings"][0]
    return r


# ------------------------------------------------------------------------------------------- retaining wall
def retaining_wall(path, height=4.0, z0=0.0, side="right", palette="hub", batter=0.06, course=0.5, block=1.1,
                   buttress=6.0, buttress_w=1.0, buttress_d=0.7, coping=0.35, coping_over=0.15, seed=1, lod=0,
                   group=None, rustic=0.03, _acc=None):
    """Dressed-stone wall (the built counterpart of cliff()): ashlar courses (course 0.3..0.8 m, block length
    0.6..2 m, staggered joints, rusticated bevelled faces), battered back by 'batter' per metre, buttresses
    every 'buttress' m (0 = none), coping that overhangs by coping_over. path [(x, y[, z foot])], height
    number or list; faces right/left of travel like cliff(). ~70 tris/m^2 at lod 0 (blocks 10 tris each).
    Returns {tris, top (coping top line), face (foot line), buttresses [(x, y)], normal per vertex}."""
    M = mats(palette)
    acc = _acc or Acc(group)
    sgn = 1 if side == "right" else -1
    P = [(p[0], p[1], p[2] if len(p) > 2 else z0) for p in path]
    Hs = [_pick(height, i) for i in range(len(P))]
    T = _tangents([p[0] for p in P], [p[1] for p in P], False)
    N = [(sgn * t[1], -sgn * t[0]) for t in T]
    course = course * (1.5 if lod else 1.0)
    block = block * (1.5 if lod else 1.0)
    bev = 0.04
    R = random.Random(seed)
    tops, bpos = [], []
    acc_len = 0.0
    for si in range(len(P) - 1):
        a, b = P[si], P[si + 1]
        Ls = math.hypot(b[0] - a[0], b[1] - a[1])
        if Ls < 1e-6:
            continue
        dx, dy = (b[0] - a[0]) / Ls, (b[1] - a[1]) / Ls
        nx, ny = sgn * dy, -sgn * dx
        h0, h1 = Hs[si], Hs[si + 1]

        def at(sx, z, c):
            zb = a[2] + (b[2] - a[2]) * sx / Ls
            o = c - batter * (z - zb)
            return (a[0] + dx * sx + nx * o, a[1] + dy * sx + ny * o, z)

        def zb_(sx):
            return a[2] + (b[2] - a[2]) * sx / Ls

        def h_(sx):
            return h0 + (h1 - h0) * sx / Ls
        # backing (mortar) face, slightly behind the blocks
        nseg = max(1, int(Ls / 2.0))
        for k in range(nseg):
            s0, s1 = Ls * k / nseg, Ls * (k + 1) / nseg
            q = [at(s0, zb_(s0) - 0.5, -0.02), at(s1, zb_(s1) - 0.5, -0.02), at(s1, zb_(s1) + h_(s1) - coping, -0.02),
                 at(s0, zb_(s0) + h_(s0) - coping, -0.02)]
            ids = [acc.v(p) for p in q]
            acc.quad_out(*ids, M["mortar"], (q[0][0] - nx * 3, q[0][1] - ny * 3, q[0][2]))
        # ashlar
        hmax = max(h0, h1)
        nco = int(math.ceil((hmax - coping + 0.5) / course))
        for ci in range(nco):
            zlo_rel = -0.5 + ci * course
            sx = -R.uniform(0, block) if ci % 2 else -block * 0.5 * R.random()
            while sx < Ls:
                bl = block * R.uniform(0.7, 1.3)
                s0, s1 = max(0.0, sx), min(Ls, sx + bl)
                sx += bl
                if s1 - s0 < 0.15:
                    continue
                z0b = zb_(s0) + zlo_rel
                ztop0 = zb_(s0) + h_(s0) - coping
                if z0b >= ztop0 - 0.05:
                    continue
                z1b = min(z0b + course, ztop0)
                g = 0.025
                pr = rustic * R.random() + 0.04
                back = [at(s0 + g, z0b + g, 0.0), at(s1 - g, z0b + g, 0.0), at(s1 - g, z1b - g, 0.0), at(s0 + g, z1b - g, 0.0)]
                front = [at(s0 + g + bev, z0b + g + bev, pr), at(s1 - g - bev, z0b + g + bev, pr + 0.01 * R.random()),
                         at(s1 - g - bev, z1b - g - bev, pr), at(s0 + g + bev, z1b - g - bev, pr)]
                ib = [acc.v(p) for p in back]
                ifr = [acc.v(p) for p in front]
                ref = at((s0 + s1) / 2, (z0b + z1b) / 2, -1.0)
                mt = M["dressed"] if R.random() > 0.12 else M["mid"]
                acc.quad_out(*ifr, mt, ref)
                for k in range(4):
                    acc.quad_out(ib[k], ib[(k + 1) % 4], ifr[(k + 1) % 4], ifr[k], mt, ref)
        # coping: a continuous bevelled cap per segment
        ext = 0.15
        cs = []
        for sxx in (-ext if si == 0 else 0.0, Ls + (ext if si == len(P) - 2 else 0.0)):
            zt = zb_(min(max(sxx, 0), Ls)) + h_(min(max(sxx, 0), Ls))
            cs.append([at(sxx, zt - coping, coping_over), at(sxx, zt - coping * 0.25, coping_over + 0.03),
                       at(sxx, zt, coping_over - 0.08), at(sxx, zt, -0.6), at(sxx, zt - coping, -0.6)])
        ids = [[acc.v(p) for p in c] for c in cs]
        ref = at(Ls / 2, zb_(Ls / 2) + h_(Ls / 2) - coping * 2, -0.3)
        for k in range(4):
            acc.quad_out(ids[0][k], ids[0][k + 1], ids[1][k + 1], ids[1][k], M["top"], ref)
        for e in (0, 1):
            if (e == 0 and si == 0) or (e == 1 and si == len(P) - 2):
                c = ids[e]
                for k in range(1, 4):
                    acc.tri_out(c[0], c[k], c[k + 1], M["top"], ref)
        tops.append(at(0, zb_(0) + h0, 0.0))
        # buttresses
        if buttress > 0:
            k0 = math.ceil((acc_len + 0.01) / buttress)
            while k0 * buttress - acc_len < Ls:
                sx = k0 * buttress - acc_len
                k0 += 1
                if sx < buttress_w or sx > Ls - buttress_w:
                    continue
                zb = zb_(sx)
                ht = h_(sx) - coping - 0.2
                hw = buttress_w / 2
                dd = buttress_d
                pts = [at(sx - hw, zb - 0.5, 0.0), at(sx + hw, zb - 0.5, 0.0), at(sx + hw, zb - 0.5, dd + 0.2),
                       at(sx - hw, zb - 0.5, dd + 0.2),
                       at(sx - hw * 0.85, zb + ht, 0.0), at(sx + hw * 0.85, zb + ht, 0.0),
                       at(sx + hw * 0.85, zb + ht - dd * 0.6, dd * 0.35), at(sx - hw * 0.85, zb + ht - dd * 0.6, dd * 0.35)]
                _convex(acc, pts, M["dressed"])
                bpos.append(at(sx, zb, dd)[:2])
        acc_len += Ls
    last = P[-1]
    tops.append((last[0], last[1], last[2] + Hs[-1]))
    tris = acc.tris if _acc else acc.flush()
    return {"tris": tris, "top": tops, "face": P, "buttresses": bpos, "normal": N}


# ------------------------------------------------------------------------------------------- ASSETS entry
def build(x, y, z=0.0, yaw=0.0, scale=1.0, group=None, kind="crag", **opts):
    """ASSETS.md entry: kind 'crag' | 'outcrop' | 'boulder' | 'cave' | 'skull' | 'stair' | 'arch'.
    Facing for panels: (sin yaw, -cos yaw) (nk convention, yaw 0 faces -Y). Sizes multiply by scale."""
    if kind in ("crag", "outcrop"):
        for k in ("width", "height", "depth"):
            if k in opts and opts[k]:
                opts[k] *= scale
        return (crag if kind == "crag" else outcrop)(x, y, z, group=group, **opts)
    if kind == "boulder":
        return boulder(x, y, z, opts.pop("size", 1.5) * scale, group=group, **opts)
    if kind in ("cave", "skull"):
        return cave_mouth(x, y, z, yaw, skull=kind == "skull", group=group, **opts)
    if kind == "stair":
        return stair_cut(x, y, z, opts.pop("z_high", z + 6), yaw, group=group, **opts)
    if kind == "arch":
        span = opts.pop("span", 16.0) * scale
        fx, fy = -math.cos(yaw), -math.sin(yaw)
        return rock_arch((x - fx * span / 2, y - fy * span / 2, z), (x + fx * span / 2, y + fy * span / 2, z),
                         group=group, **opts)
    raise ValueError(kind)


# ------------------------------------------------------------------------------------------- preview
def _lagoon_outline(cx, cy, rx, ry, seed=4, n=72):
    pts = []
    for k in range(n):
        t = TAU * k / n
        r = 1 + 0.05 * math.sin(3 * t + 1.0) + 0.03 * math.sin(5 * t + 2.0) + 0.02 * _fbm(math.cos(t) * 3, math.sin(t) * 3, 0, seed)
        pts.append((cx + rx * r * math.cos(t), cy + ry * r * math.sin(t)))
    return pts


def _ground_ring(acc, inner, R, z, mat, center=(0, 0)):
    """Fill ground from an inner closed line outward to a circle of radius R (preview only)."""
    n = len(inner)
    outer = []
    for p in inner:
        a = math.atan2(p[1] - center[1], p[0] - center[0])
        outer.append((center[0] + R * math.cos(a), center[1] + R * math.sin(a), z))
    for i in range(n):
        j = (i + 1) % n
        ids = [acc.v(inner[i]), acc.v(inner[j]), acc.v(outer[j]), acc.v(outer[i])]
        acc.quad_out(*ids, mat, (inner[i][0], inner[i][1], z - 10))


def _quad_ground(acc, x0, y0, x1, y1, z, mat):
    ids = [acc.v(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    acc.quad_out(*ids, mat, (x0, y0, z - 10))


def _poly_fill(acc, poly, mat, z_off=0.0, up=True):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    cz = sum(p[2] for p in poly) / len(poly)
    c = acc.v((cx, cy, cz + z_off))
    ids = [acc.v((p[0], p[1], p[2] + z_off)) for p in poly]
    for i in range(len(ids)):
        acc.tri_out(ids[i], ids[(i + 1) % len(ids)], c, mat, (cx, cy, cz - 50) if up else (cx, cy, cz + 50))


def preview(out_dir, quick=False):
    import time
    import bpy
    t0 = time.time()
    nk.reset()
    stats = {}
    nk.mat_def("rk_ground", "#2a2433", 0.9)
    nk.mat_def("rk_water", "#0d6f78", 0.05, emit="#0b5a66", strength=0.6, alpha=0.85)
    nk.mat_def("rk_fall", "#bfe9f5", 0.1, emit="#5fc8e8", strength=0.35, alpha=0.45)
    g = Acc()
    # 1. Lagoon basin: oval 50 x 60 m (here 60 x 50 + raised north), 10 m deep, 2 tiers, skull, stair
    floor = -10.0
    outline = _lagoon_outline(0, 0, 30, 25)

    def depth(x, y):
        return 10.0 + 16.0 * _ss(4, 20, y) * _ss(30, 12, abs(x))   # north wall raised to 26 m for the skull
    n_out = len(outline)
    per = sum(math.hypot(outline[i][0] - outline[i - 1][0], outline[i][1] - outline[i - 1][1]) for i in range(n_out))
    # arclength positions: outline starts east (t=0) and runs CCW: north at per/4, west at per/2
    tiers = [{"z": 3.5, "width": 4.0, "span": (per * 0.36, per * 0.98)},
             {"z": 7.0, "width": 3.5, "span": (per * 0.45, per * 0.72)}]
    B = basin(outline, depth, floor, tiers=tiers, seed=7, palette="lagoon", vines=0.25, lod=0,
              openings=[{"kind": "skull", "s": per * 0.25, "z": 1.0, "wall": 0},
                        {"kind": "stair", "s": per * 0.06, "z": 0.5, "wall": 0, "dir": 1, "width": 3.2}])
    stats["basin"] = B["tris"]
    sk = [o for o in B["openings"] if o["kind"] == "skull"][0]
    stats["skull_eyes"] = [tuple(round(c, 1) for c in e["pos"]) for e in sk["eyes"]]
    stats["skull_tris"] = sk["tris"]
    stats["basin_walls"] = [(w["wall"], w["tris_per_m2"]) for w in B["walls"]]
    stats["shelves"] = [(round(s_["z"], 1), len(s_["polygon"])) for s_ in B["shelves"]]
    # water, floor, falls, ground
    _poly_fill(g, [(p[0], p[1], floor + 1.0) for p in _lagoon_outline(0, 0, 31.5, 26.5)], "rk_water")
    _poly_fill(g, [(p[0], p[1], floor + 1.0) for p in sk["grotto"]["floor"]], "rk_water", 0.0)
    lip = sk["lip"][1:-1]
    for a, b in zip(lip, lip[1:]):
        ids = [g.v(a), g.v(b), g.v((b[0], b[1] - 0.8, floor + 1.0)), g.v((a[0], a[1] - 0.8, floor + 1.0))]
        g.quad_out(*ids, "rk_fall", (a[0], a[1] + 5, a[2]))
    for sh in B["shelves"]:
        pass
    rim = B["rim"]
    _ground_ring(g, [(p[0], p[1], p[2] - 0.05) for p in rim], 62, 0.0, "rk_ground")
    # 2. 40 m crag (court palette) east
    C = crag(105, 25, 0.0, width=22, height=40, shape="spire", peaks=4, seed=3, palette="court")
    stats["crag"] = C["tris"]
    # 3. Hexwood ravine with an arch, west
    wl = [(-115 + 3 * math.sin(k * 0.5), -45 + k * 6) for k in range(17)]
    wr = [(p[0] + 16 + 4 * math.sin(k * 0.7 + 1), p[1]) for k, p in enumerate(wl)]
    rl = cliff([(p[0], p[1], -12) for p in wl], 12, side="right", seed=11, palette="hexwood", vines=0.3,
               ledges=0.2, ledge_depth=1.4, smooth=2)
    rr = cliff([(p[0], p[1], -12) for p in wr], 12, side="left", seed=11, palette="hexwood", vines=0.3,
               ledges=0.2, ledge_depth=1.4, smooth=2)
    A = rock_arch((-117, 12, 0), (-96, 14, 0), width=4.0, thick=2.6, rise=5.0, seed=5, palette="hexwood")
    stats["ravine"] = rl["tris"] + rr["tris"]
    stats["arch"] = A["tris"]
    _quad_ground(g, -125, -50, -105, 55, -12, "rk_ground")
    _quad_ground(g, -200, -50, -118, 55, 0.0, "rk_ground")
    _quad_ground(g, -97, -50, -76, 55, 0.0, "rk_ground")
    # 4. five palettes side by side (south row), each a cliff + boulders + wall stub
    pals = ["lagoon", "hexwood", "court", "circuit", "hub"]
    for k, pal in enumerate(pals):
        x0 = -110 + k * 46
        cr = cliff([(x0, -100, 0), (x0 + 15, -101, 0), (x0 + 34, -99, 0)], 11, side="right", seed=20 + k,
                   palette=pal, vines=0.2 if pal in ("lagoon", "hexwood") else 0.0)
        boulders(area=(x0 + 2, -109, x0 + 32, -104), count=5, seed=k + 1, palette=pal)
        rw = retaining_wall([(x0 + 4, -118, 0), (x0 + 30, -118, 0)], 3.0, side="right", palette=pal, seed=k,
                            buttress=5.0)
        stats[f"pal_{pal}"] = (cr["tris"], cr["tris_per_m2"], rw["tris"])
    lo1 = cliff([(x0, -140, 0), (x0 + 34, -140, 0)], 11, side="right", seed=99, palette="hub", lod=1)
    stats["lod1_density"] = lo1["tris_per_m2"]
    _quad_ground(g, -130, -130, 130, -80, 0.0, "rk_ground")
    # 5. Circuit tunnel through an outcrop + hub canal cut
    T = tunnel([(60, -45, 0.5), (75, -40, 0.5), (92, -43, 0.5)], seed=9, palette="circuit", shell=2.5, glow="#ff3fb4")
    stats["tunnel"] = T["tris"]
    cw1 = retaining_wall([(40, -60, -4), (60, -62, -4), (80, -60, -4)], 4.5, side="right", palette="hub")
    cw2 = retaining_wall([(40, -70, -4), (60, -72, -4), (80, -70, -4)], 4.5, side="left", palette="hub")
    _quad_ground(g, 35, -71, 85, -61, -4.2, "rk_water")
    _quad_ground(g, 30, -80, 90, -70.2, 0.5, "rk_ground")
    _quad_ground(g, 30, -60.3, 128, -30, 0.5, "rk_ground")
    stats["canal"] = cw1["tris"] + cw2["tris"]
    # 6. revue skirt: outward run below a wall line, lod 2
    sk_r = cliff([(150, 60, -2), (150, 0, -2), (150, -60, -2)], 18, anchor="top", side="right", seed=31,
                 palette="park", lod=2, cap=0.6)
    stats["skirt_lod2"] = sk_r["tris"]
    _quad_ground(g, 128, -70, 149, 70, -2, "rk_ground")
    _quad_ground(g, 75, -30, 128, 70, 0.0, "rk_ground")
    g.flush()
    tris = nk.build()
    stats["total"] = tris
    stats["build_s"] = round(time.time() - t0, 1)
    print("ROCK stats", stats)
    # ---- scene
    sc = bpy.context.scene
    if os.environ.get("ROCK_CLAY") == "1":
        clay = bpy.data.materials.new("clay")
        for ob in sc.objects:
            if ob.type == "MESH":
                for k in range(len(ob.data.materials)):
                    ob.data.materials[k] = clay
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky") if False else None
    bg.inputs["Color"].default_value = (0.10, 0.06, 0.24, 1)
    bg.inputs["Strength"].default_value = 0.9
    sun = bpy.data.objects.new("moon", bpy.data.lights.new("moon", "SUN"))
    sun.data.energy, sun.data.color = 1.6, (0.78, 0.72, 1.0)
    sun.rotation_euler = (math.radians(58), 0, math.radians(-150))
    sc.collection.objects.link(sun)

    def uplight(pos, color, energy, size=6.0, target=None):
        L = bpy.data.lights.new("up", "SPOT")
        L.energy, L.color, L.spot_size = energy, color, math.radians(120)
        L.shadow_soft_size = size
        L.use_shadow = os.environ.get("ROCK_UPSHADOW") == "1"
        o = bpy.data.objects.new("up", L)
        o.location = pos
        from mathutils import Vector
        tgt = Vector(target) if target else Vector((pos[0], pos[1], pos[2] + 10))
        o.rotation_euler = (tgt - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)

    def point(pos, color, energy, r=1.0):
        L = bpy.data.lights.new("pt", "POINT")
        L.energy, L.color, L.shadow_soft_size = energy, color, r
        L.use_shadow = r > 0.35
        o = bpy.data.objects.new("pt", L)
        o.location = pos
        sc.collection.objects.link(o)
    teal, magenta, amber, green, violet = (0.2, 1.0, 0.85), (1.0, 0.25, 0.7), (1.0, 0.62, 0.25), (0.4, 1.0, 0.5), (0.6, 0.4, 1.0)
    # basin: teal from the water, amber lanterns on the rim
    for k in range(10):
        t = TAU * k / 10
        uplight((24 * math.cos(t), 20 * math.sin(t), floor + 1.4), teal, 9000,
                target=(31 * math.cos(t), 27 * math.sin(t), floor + 9))
    for e in sk["eyes"]:
        point(e["pos"], (0.3, 1.0, 0.85), 150, 0.4)
    point((sk["grotto"]["back"][0], sk["grotto"]["back"][1] - 4, floor + 3), teal, 800, 1.0)
    for k in range(16):
        t = TAU * (k + 0.5) / 16
        point((40 * math.cos(t), 35 * math.sin(t), 3.0), amber, 1500, 0.3)
    uplight((105, 2, 1), magenta, 60000, target=(105, 25, 25))
    uplight((88, 30, 1), violet, 40000, target=(105, 25, 20))
    for y in (-30, -5, 20, 45):
        uplight((-107, y, -11), green, 12000, target=(-115, y, -2))
        uplight((-107, y + 10, -11), magenta, 9000, target=(-99, y + 10, -2))
    for k, (pal, col) in enumerate(zip(pals, (teal, green, amber, magenta, amber))):
        x0 = -110 + k * 46
        uplight((x0 + 17, -111, 0.5), col, 30000, target=(x0 + 17, -100, 7))
    point((75, -46, 2), magenta, 2500, 0.5)
    uplight((60, -56, 0.5), magenta, 8000, target=(75, -45, 6))
    uplight((60, -65, -3.5), teal, 8000, target=(60, -61, 0))
    uplight((156, 0, -12), violet, 60000, target=(150, 0, -10))
    from mathutils import Vector
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 2000
    sc.render.engine = "BLENDER_EEVEE"
    try:
        sc.eevee.shadow_pool_size = "1024"
    except Exception:
        pass
    try:
        sc.eevee.taa_render_samples = 24 if quick else 48
    except Exception:
        pass
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.look = "None"
    sc.render.resolution_x, sc.render.resolution_y = (960, 540) if quick else (1280, 720)
    os.makedirs(out_dir, exist_ok=True)
    s0 = sk["crown"]
    views = [
        ("01_overview_aerial", (-30, -260, 160), (0, -20, -5), 32),
        ("02_basin_150m", (0, -150, 40), (0, 15, -4), 50),
        ("03_basin_60m_skull", (5, -42, 6), (0, 26, 0), 32),
        ("04_skull_close", (2, 2, -7.0), (0, 28, 2), 26),
        ("04b_skull_water_30m", (-4, -6, -8.2), (0, 28, 1.5), 30),
        ("05_grotto_inside", (0, 30, -7.5), (0, 45, -6), 18),
        ("06_stair_5m", (21, -6, -6.0), (29, 1, -6.5), 24),
        ("07_face_5m", (-21, 4, -3.0), (-30, 6, -5.0), 24),
        ("08_crag_150m", (-10, -90, 30), (105, 25, 18), 40),
        ("09_crag_5m", (98, 8, 3), (105, 20, 10), 24),
        ("10_ravine_arch", (-107, -40, -9), (-106, 13, 0), 26),
        ("11_ravine_150m", (-190, -110, 80), (-106, 0, -4), 40),
        ("12_palettes", (0, -185, 22), (0, -100, 4), 28),
        ("13_palettes_5m", (-25, -106, 2.0), (-20, -100, 4), 22),
        ("14_tunnel_canal", (95, -95, 22), (68, -55, -1), 32),
        ("14b_canal_5m", (52, -64.5, -2.4), (62, -61.5, -2), 22),
        ("15_top", (0, 0, 190), (0, 0.01, 0), 30),
        ("16_skirt", (185, -60, 25), (150, 0, -8), 30),
    ]
    only = os.environ.get("ROCK_VIEWS")
    for name, pos, tgt, lens in views:
        if only and not any(name.startswith(v) for v in only.split(",")):
            continue
        cam.location = pos
        cam.data.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out_dir, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("ROCK preview", sc.render.filepath)
    print("ROCK done", round(time.time() - t0, 1), "s")
    return stats


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        i = argv.index("--preview")
        d = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else os.path.join(
            nk.PREVIEW_DIR, "asset_rock")
        preview(d, quick="--quick" in argv)
