"""asset_garden: NOCTURNE's shared parametric planting and statuary kit (one look for every land).

Coordinates are park/Blender: +X east, +Y north, +Z up, metres; yaw 0 faces -Y (south), facing vector
(sin yaw, -cos yaw). Geometry goes in ONLY through nk.add (via assetkit.Kit); no colliders, lights, marks or
walk surfaces are added unless a parameter says so (scatter(collide=True), scatter(batch="prop")): every
function RETURNS what the land needs (collider circles/boxes, uplight anchors, lantern points).
Same seed + same parameters -> same model. Counts are added, never stretched: a taller pine grows more pads,
a longer hedge more stations, a bigger parterre keeps its hedge width and gains lobes if you ask for them.

Foliage is soft clumped masses (smooth-shaded low icospheres and lofts in 2-3 tones, no alpha cards, no
sparkle, nothing emissive but blooms at 0.15-0.3 so beds still read at night). Statues are smooth lofted
figures on flat-shaded plinths.

Every point asset has the ASSETS.md signature
    f(x, y, z=0.0, yaw=0.0, scale=1.0, group=None, palette="court", seed=1, lod=0, **opts)
and returns {kind, tris, pos, yaw, height, radius, footprint, collider (x, y, r), uplight {pos, aim, color},
+ anchors}. palette: court | hexwood | circuit | revue | lagoon | hub (or a dict overriding PALETTES["court"]
keys). lod: 0 full, 1 mid (trees < 80 tris), 2 far silhouette.

TREES (lod 0 / 1 / 2 triangles for the defaults)
  cypress(height=6 [4..8], width=None [0.6..1.6, default 0.17 h], irregular=0.5 [0..1], lean=0 [-0.12..0.12
          rad], trunk=0.35 [0..1 m bare stem], tufts=4 [0..6 upright boughs])                 298 / 34 / 20
  pine(height=8 [4..12], style="crag"|"fir" (|"cloud"|"lump": the old pad pine), windswept=0 [0..1],
       wind_dir=0 [rad, local, 0 = blown toward +X], tiers=None [3..9 cone tiers, default by height; pads=
       is the same count], spread=None [lowest tier radius, default 0.25 h crag / 0.2 h fir])
       a conifer of distinct drooping cone tiers on a bare trunk; crag = bent, looser, dragged downwind.
       Its green is pinned (foliage__c<hex>) so it holds colour at night and in the far version.
                                               crag 220..400 / 132 / 26, fir 246..282 / 156..180 / 26
  blossom(height=6 [4..8], spread=None [default 1.05 h: broad], forks=4 [2..5], petals=True, petal_r=None
          [default 1.1 canopy radius], fullness=1 [0.6..1.4])                          ~415 / 58 / 24
          fifteen overlapping clumps in three rings (lod 1 / 2: one lumpy umbrella painted in three pinks)
  dead_tree(height=7 [4..10], branches=5 [3..6], claw=0.6 [0..1], twist=0.5 [0..1], lean=0.08, roots=4
            [0..6], lanterns=0 [0..6], lantern_color=None|"#rrggbb", face=False)  375..430 (+36/lantern) / 62 / 40
      returns lanterns [(x, y, z)], face (pos) for the land's lights
  palm(height=7 [4..10], fronds=11 [6..12], curve=0.6 [0..1.2], droop=0.6 [0.2..1], coconuts=3 [0..5],
       frond_len=None [default 0.44 h])                                               300..490 / 73 / 29
SHAPED PLANTS (all < 200)
  topiary(shape="ball"|"cone"|"spiral"|"tiered", height=1.8 [0.8..4], width=None, tiers=3 [2..5],
          turns=2.5 [1.5..4], pot=True|False, stem=None)                              114..175 / 42..90 / ~40
  rose(form="bush"|"standard"|"climber", height=1.1 [bush 0.6..1.8, standard 1.4..2.2], width=None,
       blooms=12 [4..24], color=None|0|1|2, path=None, cover=None [0..0.8 share in bloom; None = the
       palette's: 0.3, revue 0.5 crimson and pink on a lighter leaf], trailing=None [0.5..3 m of flowering
       tails down the front of a wall head or planter: rose(trailing=2.0, width=2.4) ~560 / 190])
       a rounded mound with drifts of bloom and small flowers at every lod.
                                             bush 174 / 42 / 15, standard 173 / 48 / 21; climber below
  rose_climber(path, width=0.7 [0.3..1.2], density=1.0 [0.4..2], blooms=3.0 [per m, 0..6], drape=0.3
       [0..1 share of level stations trailing below the line], cover=None, z=0, seed, palette, lod, group)
       a continuous sleeve with 0.12 m leaves.                              ~95 / 12 / 6 tris per m
       path: WORLD polyline [(x, y, z)] or [(x, y)] + z (up a post, along a pergola beam, over a wall top).
  wisteria(x, y, z, yaw, width=2.4 [1.5..4], length=2.2 [1.5..3; alias drop], count=None [8..20 racemes,
       default 4.2 a metre; alias racemes], lit=False, depth=0.3, head=True, seed, palette, lod)
       hanging racemes, pale lilac to deep violet (lit=True: the violet band glows). (x, y, z) = the middle of
       the line it hangs from (underside of a beam, lip of an eave, a wall head), the line along local X,
       the cascade leaning out to local -Y. Returns beam [left, right], tip, top.     ~420 / ~165 / ~40
BEDS AND HEDGES (WORLD coordinates, z = number or ground callable f(x, y))
  hedge(path, height=1.2 [0.3..4], width=0.7 [0.25..2.5], closed=False, top="flat"|"round", bumps=0.04
        [0..0.15 m], step=1.6 [m between stations], z=0)             ~10 tris per station (6 at lod 1)
        returns colliders [(cx, cy, length, width, yaw)], length, path
  parterre(outline, pattern="knot"|"rings"|"quatrefoil"|"cross"|"petal", lobes=4 [3..8], rings=3 [2..5],
           border_h=0.5, border_w=0.45, inner_h=0.4, inner_w=0.36, hole=0 [m radius kept clear for a
           fountain or gazebo], centre=None|"ball"|"cone"|"spiral"|"tiered"|"urn"|"rose"|"cypress",
           accents=None|same, rot=0, gravel=True, tufts=1.0, z=0, adapt=True)
                                                                    r 5 m: 1.8k..2.7k / ~1.0k / ~0.6k
        SMALL BEDS (adapt=True; band = shortest centre-to-outline distance - border_w - hole):
        band >= 3.2 m the full pattern; 1.6..3.2 m "compact" (thin lines, fewer lobes; 6 x 6 m ~1.4k);
        < 1.6 m "frame": a 0.4 x 0.5 m border where it clears the hole, flowers and gravel between, accents
        in the corner pockets, never a filled block (Court 8.2 x 7 round a 3.4 m dais ~700 / 220; a
        3.6 x 2.8 m bed ~300). See parterre.__doc__; the mode used is returned as "mode".
        outline: (cx, cy, r) circle | (x0, y0, x1, y1) rectangle | [(x, y)...] star-shaped polygon; the
        pattern is mapped radially so it conforms to any of them. Returns centre, radius, outline,
        colliders (border boxes), features [(x, y, z)].
  flowerbed(outline, edge="stone"|"hedge"|None, edge_h=0.22, mound=0.3 [0..0.8], shrubs=0 [0..12],
            tufts=1.0, centre=None, z=0)                                                 ~430..470
  planter(shape="box"|"round"|"trough", width=1.3, depth=0.65, height=0.7, planting="flowers"|"rose"|"ball"
          |"cone"|"spiral"|"tiered"|"cypress"|"palm"|None)             220..570 (trough 3 m of roses 970)
  urn(height=1.5 [0.8..3], width=None, pedestal=0.5 [0..2], planting="flowers"|"rose"|"trailing"|"ball"|
      "flame"|None, handles=True)                                                 310..470; flame anchor
STATUES (lod 0 1k..2k, lod 1 ~45 %, lod 2 ~15 %); all take height (total, with plinth), plinth_h, plinth_w,
plinth_d, plinth="square"|"round"|"column"|"rock", material=None|"marble"|"gilt"|"bronze"|"verdigris"|
"darkstone"|"chrome", plaque=True, mirror=False (for flanking pairs); all return uplight + uplights (two
flanking), top, plaque.
  knight(height=5.0 [3..8, to the top of the plume], shield=False, cape=True, plume=True)
        marble, armet with a pointed visor, eye slit, comb and swept plume, both gauntlets on a
        greatsword, point down on the plinth                               1402 (shield 1446) / 584 / 340
  angel(height=4.0 [2.5..7, to the CROWN: raised wing tips reach ~1.35 x, returned as height],
        holds="trumpet"|"lantern"|"none", wing_raise=0.85 [0..1], wing_span=1.0 [0.7..1.4])
        gilt; returns lantern / bell anchors                                                1299 / 564 / 352
  statue(kind="nymph"|"jester"|"mermaid"|"raven"|"knight"|"angel", ...)
        nymph(pour=True -> spout anchor) 1097, jester(lantern=False) 1097, mermaid(holds="hair"|"shell"|
        "lantern", on a rock) 975, raven(wings="spread"|"folded", eyes=True glowing, on a column) 1164
        heads have a chin, brow and nose; hair is smooth masses.
SCATTER
  scatter(kind, region_or_path, count=None, spacing=None, seed=1, keepout=(), ground=None, routes=(),
          clear=3.0, size=(0.85, 1.15), yaw=None|"path"|rad, variants=3, offsets=(0,), jitter=0,
          passable=None, batch="auto"|"mesh"|"prop", merge="chunk"|"one", collide=False, palette, lod, **opts)
        count -> region (polygon, dart throwing), spacing -> path (stations every `spacing`, one row per
        offset: offsets=(-4, 4) is an avenue). keepout: polygons [(x, y)...] or circles (x, y, r).
        Clear-route rule (docs/maps/README.md "One scale", 3 m): no collider circle comes within clear/2 of a
        `routes` centreline, and (passable kinds: trees, statues, urns) two instances are never left with a
        gap a guest could enter but a 2.45 m mascot could not: the gap between collider circles is either
        >= clear or <= 0.5 m. Returns items, positions, colliders, uplights, tris, draws, batch.
        BATCHING: `variants` prototypes are modelled once; "mesh" stamps transformed copies into ONE nk.add
        per (material, 24 m chunk), so 70 cypress are 3 materials x the chunks they span (merge="one": 3 draw
        calls in all). "prop" emits nk PROP marks (the web's InstancedMesh path, one draw per prototype per
        chunk and no extra GLB bytes); it needs the prototype names (kit_names()) in nk.KIT_PROPS and built
        into kit.glb with kit_build(name): until the coordinator adds them "auto" uses "mesh".
  build(x, y, z, yaw=0, scale=1, group=None, kind="cypress", **opts): ASSETS.md entry point.

Preview: blender -b --factory-startup --python-exit-code 1 -P blender/scripts/asset_garden.py -- --preview <dir>
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import assetkit  # noqa: E402
from assetkit import Kit, to_world  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

V = Vector
PI, TAU = math.pi, math.tau
CLEAR_W = 3.0          # README "One scale": 3 m clear width for mascots
TIGHT = 0.5            # a gap this small reads as one solid mass (nobody tries to walk through)

# ------------------------------------------------------------------------------------------- palettes
# leaf*: broadleaf clumps; conifer*: cypress/pine; hedge*: clipped box; bloom: rose/flower colours (3);
# statue / metal: default statue materials; uplight: the colour a land should uplight planting with.
PALETTES = {
    "court": dict(leaf="#24552f", leaf_dark="#12301c", leaf_light="#4b8a45", conifer="#2a5a3c",
                  conifer_light="#44865a", hedge="#1c4627", hedge_light="#3c7a3c", bark="#3b2a22",
                  blossom="#f08cc0", blossom_light="#ffd2e8", blossom_deep="#c9488e",
                  bloom=("#d01f48", "#f77fb0", "#fff0f4"), petal="#ffc4de", soil="#2a1d1a",
                  gravel="#d9cbb8", stone="marble", pot="marble", statue="marble", metal="gilt",
                  lantern="#ffb45a", uplight="#ffc477"),
    "hexwood": dict(leaf="#1c2f2a", leaf_dark="#0c1514", leaf_light="#34503a", conifer="#234a3e",
                    conifer_light="#3a6e5a", hedge="#15261f", hedge_light="#2b4a30", bark="#17111c",
                    blossom="#8d4fc4", blossom_light="#c79aff", blossom_deep="#5a2a8a",
                    bloom=("#8b3dff", "#ff8a2a", "#d8ff6a"), petal="#b98ae8", soil="#120d14",
                    gravel="#3c3346", stone="stone_gothic", pot="iron", statue="darkstone", metal="verdigris",
                    lantern="#ff9a2e", uplight="#ff9a3c"),
    "circuit": dict(leaf="#15403c", leaf_dark="#0a1f22", leaf_light="#2b6e62", conifer="#28584e",
                    conifer_light="#40826e", hedge="#143634", hedge_light="#2a6258", bark="#1d1a26",
                    blossom="#ff4fb4", blossom_light="#ff9ad6", blossom_deep="#b0247c",
                    bloom=("#ff2e9e", "#22e0ff", "#b06bff"), petal="#ff8fd0", soil="#14121a",
                    gravel="#2c2a36", stone="marble_dark", pot="iron", statue="chrome", metal="chrome",
                    lantern="#ff4fb4", uplight="#ff5ac0"),
    "revue": dict(leaf="#1f4a30", leaf_dark="#0f2819", leaf_light="#3f7c44", conifer="#2a583a",
                  conifer_light="#428456", hedge="#1a4026", hedge_light="#37703a", bark="#33211d",
                  blossom="#e8457f", blossom_light="#ff9fc0", blossom_deep="#a81848",
                  bloom=("#c3122f", "#ff5a8a", "#ffd76a"), petal="#ff9fc0", soil="#261614",
                  gravel="#cdb9a2", stone="marble", pot="gilt", statue="gilt", metal="gilt",
                  lantern="#ffc060", uplight="#ffb866"),
    "lagoon": dict(leaf="#1f6044", leaf_dark="#0d2f26", leaf_light="#49a060", conifer="#2a6046",
                   conifer_light="#429068", hedge="#1b4f38", hedge_light="#3c8650", bark="#4a3526",
                   blossom="#ff6f9a", blossom_light="#ffc0d0", blossom_deep="#d63a6a",
                   bloom=("#ff5a7a", "#ff9a3a", "#fff2c0"), petal="#ffb0c4", soil="#2c2118",
                   gravel="#c9a87c", stone="rock", pot="terracotta", statue="verdigris", metal="bronze",
                   lantern="#ffb04a", uplight="#5ff0d0"),
    "hub": dict(leaf="#2a5c38", leaf_dark="#15331f", leaf_light="#57944c", conifer="#2c5c3e",
                conifer_light="#468a5c", hedge="#204c2c", hedge_light="#44803f", bark="#3e2b22",
                blossom="#f29ac6", blossom_light="#ffe0ee", blossom_deep="#9a6ad6",
                bloom=("#f06aa8", "#b48cf0", "#fff4e0"), petal="#ffd0e6", soil="#2a1d1a",
                gravel="#b9a7a0", stone="stone_castle", pot="stone_castle", statue="marble", metal="gilt",
                lantern="#ffb45a", uplight="#ffc477"),
}
# wisteria (deep, mid, pale) and how much of a rose's surface is bloom (rose(cover=None) reads this)
_EXTRA = {"court": dict(wisteria=("#6a3da5", "#9a6ad6", "#cdb0f2"), rose_cover=0.3, rose_leaf="leaf"),
          "hexwood": dict(wisteria=("#4b1d6b", "#7a48b8", "#b48ae8"), rose_cover=0.22, rose_leaf="leaf"),
          "circuit": dict(wisteria=("#7a2fb0", "#b06bff", "#e0b8ff"), rose_cover=0.3, rose_leaf="leaf"),
          "revue": dict(wisteria=("#6a3da5", "#9a6ad6", "#cdb0f2"), rose_cover=0.5, rose_leaf="leaf_light",
                        bloom=("#c0203c", "#e0558c", "#ff9fc0")),
          "lagoon": dict(wisteria=("#8a3aa8", "#c060c8", "#f0a8e0"), rose_cover=0.3, rose_leaf="leaf"),
          "hub": dict(wisteria=("#6a3da5", "#9a6ad6", "#cdb0f2"), rose_cover=0.32, rose_leaf="leaf")}
for _k, _v in _EXTRA.items():
    PALETTES[_k].update(_v)
STATUE_MATS = {
    "marble": "marble", "gilt": "gold", "chrome": "chrome", "iron": "iron",
    "bronze": nk.mat_def("garden_bronze", "#6a4526", 0.38, 0.9),
    "verdigris": nk.mat_def("garden_verdigris", "#4f9a84", 0.6, 0.35),
    "darkstone": nk.mat_def("garden_darkstone", "#3a3245", 0.8, 0.0),
    "terracotta": nk.mat_def("garden_terracotta", "#a8573a", 0.85, 0.0),
    "marble_dark": "marble_dark", "stone_gothic": "stone_gothic", "stone_castle": "stone_castle", "rock": "rock",
}
_MATS = {}
CLIP_S = "s40"         # leaf-pattern size of clipped forms (hedges, topiary), a material-library parameter: 0.40 m


def _hx(hexc):
    return hexc.lstrip("#").lower()


def _mul(hexc, f):
    h = _hx(hexc)
    return "#" + "".join(f"{max(0, min(255, round(int(h[i:i + 2], 16) * f))):02x}" for i in (0, 2, 4))


def mats(palette="court"):
    """Material names for a palette (name or dict of overrides on "court"): {key: nk material}.

    The names are the material library's (docs/materials/AUTHORING.md), so the game shades them as foliage and
    the export folds the tones of one plant into ONE draw (the tone is a role in the vertex colour):
      leaf / leaf_light / leaf_dark   foliage, foliage_light, foliage_dark   (the colour of the land they stand in)
      hedge / hedge_light             foliage_dark__s40, foliage__s40        (clipped: a broad, calm leaf pattern)
      conifer / conifer_light         foliage_dark__c<hex>, foliage__c<hex>  (pinned: a green that holds at night
                                      and in the far version of a land, which draws the base colour only)
      blossom, _light, _deep, petal   foliage__c<hex> and its light / dark roles
      bloom0..2, wisteria0..2         foliage__c<hex>, one name per flower colour
    The hex colours given here are also what the Blender previews show."""
    if isinstance(palette, dict):
        name = palette.get("name", "custom%x" % (hash(tuple(sorted((k, str(v)) for k, v in palette.items()))) & 0xffff))
        p = dict(PALETTES["court"], **palette)
    else:
        name, p = palette, PALETTES[palette]
    if name in _MATS:
        return _MATS[name]
    M = {"_p": p, "_name": name}

    def lib(key, lname, hexc, rough=0.85):
        M[key] = nk.mat_def(lname, hexc, rough, 0.0)

    def d(key, hexc, rough=0.85, metal=0.0, emit=None, strength=0.0):
        M[key] = nk.mat_def(f"garden_{name}_{key}", hexc, rough, metal, emit, strength)

    lib("leaf", "foliage", p["leaf"])
    lib("leaf_light", "foliage_light", p["leaf_light"])
    lib("leaf_dark", "foliage_dark", p["leaf_dark"])
    lib("hedge", f"foliage_dark__{CLIP_S}", p["hedge"])
    lib("hedge_light", f"foliage__{CLIP_S}", p["hedge_light"])
    cl = _hx(p["conifer_light"])
    lib("conifer", f"foliage_dark__c{cl}", p["conifer"])
    lib("conifer_light", f"foliage__c{cl}", p["conifer_light"])
    bl = _hx(p["blossom"])
    lib("blossom", f"foliage__c{bl}", p["blossom"], 0.8)
    lib("blossom_light", f"foliage_light__c{bl}", p["blossom_light"], 0.8)
    lib("blossom_deep", f"foliage_dark__c{bl}", p["blossom_deep"], 0.8)
    M["petal"] = M["blossom_light"]
    for i, c in enumerate(p["bloom"]):
        lib(f"bloom{i}", f"foliage__c{_hx(c)}", c, 0.7)
    for i, c in enumerate(p["wisteria"]):
        lib(f"wisteria{i}", f"foliage__c{_hx(c)}", c, 0.75)
    # self-lit florets for wisteria(lit=True): "glow" in the name keeps it out of the material library and the bake
    M["wisteria_lit"] = nk.mat_def(f"garden_{name}_wisteria_glow", p["wisteria"][2], 0.6, 0.0, p["wisteria"][1], 1.6)
    d("bark", p["bark"], 0.9)
    d("soil", p["soil"], 0.95)
    d("gravel", p["gravel"], 0.9)
    d("lantern", "#ffe2a8", 0.4, 0.0, p["lantern"], 5.0)
    d("flame", "#ffd070", 0.4, 0.0, "#ff8a1e", 7.0)
    M["stone"] = STATUE_MATS.get(p["stone"], p["stone"])
    M["pot"] = STATUE_MATS.get(p["pot"], p["pot"])
    _MATS[name] = M
    return M


def _smat(M, material, default_key="statue"):
    m = material or M["_p"][default_key]
    return STATUE_MATS.get(m, m)


# ------------------------------------------------------------------------------------------- kit
class GKit(Kit):
    """assetkit.Kit whose parts keyed ("~", material) are emitted smooth-shaded (foliage, figures)."""

    def flush(self, x, y, z, yaw=0.0, scale=1.0, group=None):
        W = self.transform(x, y, z, yaw, scale)
        for key, (vs, fs) in self.parts.items():
            if fs:
                soft = isinstance(key, tuple)
                nk.add([W @ v for v in vs], fs, key[1] if soft else key, group, smooth=soft)
        return self.tris(), W

    def mirror(self):
        """Mirror everything in local X (for flanking pairs)."""
        for key, (vs, fs) in self.parts.items():
            for v in vs:
                v.x = -v.x
            for f in fs:
                f.reverse()


def S(mat):
    """Smooth-shaded variant of a material key."""
    return ("~", mat)


def _sphere_table(kind):
    if kind[0] == "i":
        t = (1 + 5 ** 0.5) / 2
        vs = [V(p).normalized() for p in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
                                          (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
        fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
              (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11),
              (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    else:
        vs = [V(p) for p in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        fs = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    for _ in range(int(kind[1])):
        cache, nf = {}, []

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in cache:
                vs.append(((vs[a] + vs[b]) / 2).normalized())
                cache[key] = len(vs) - 1
            return cache[key]

        for a, b, c in fs:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        fs = nf
    out = []
    for a, b, c in fs:   # outward winding whatever the table says
        n = (vs[b] - vs[a]).cross(vs[c] - vs[a])
        out.append([a, b, c] if n.dot(vs[a] + vs[b] + vs[c]) > 0 else [a, c, b])
    return vs, out


_SPH = {k: _sphere_table(k) for k in ("o0", "o1", "i0", "i1", "o2")}   # 8, 32, 20, 80, 128 triangles


def blob(k, c, r, mat, R, kind="i0", jitter=0.12, flat=None, yaw=None, tilt=0.5):
    """A soft clump: jittered low sphere, r = radius or (rx, ry, rz); flat = fraction of rz kept below the
    centre (a pad with a flat underside)."""
    rx, ry, rz = (r, r, r) if isinstance(r, (int, float)) else r
    vs, fs = _SPH[kind]
    M = Matrix.Rotation(R.uniform(0, TAU) if yaw is None else yaw, 3, "Z") @ Matrix.Rotation(R.uniform(-tilt, tilt), 3, "X")
    cx, cy, cz = c
    out = []
    for v in vs:
        q = M @ v
        m = 1 + jitter * R.uniform(-1, 1)
        z = q.z * rz * m
        if flat is not None:
            z = max(z, -flat * rz)
        out.append((cx + q.x * rx * m, cy + q.y * ry * m, cz + z))
    k.add(out, fs, mat)


def limb(k, pts, radii, mat, sides=6, caps=(True, True), ell=1.0, ell_axis=None):
    """Tapered tube through points (trunks, branches, arms, tails). radii: number or one per point; a last
    radius of 0 closes to a point. ell squashes the section across ell_axis (kept as the wide axis)."""
    P = [V(p) for p in pts]
    n = len(P)
    if n < 2:
        return
    rad = [radii] * n if isinstance(radii, (int, float)) else list(radii)
    apex = rad[-1] <= 1e-6
    verts, u = [], None
    rings = n - 1 if apex else n
    for i in range(rings):
        t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        if t.length < 1e-9:
            t = V((0, 0, 1))
        t.normalize()
        if u is None:
            ref = V(ell_axis) if ell_axis else (V((0, 0, 1)) if abs(t.z) < 0.9 else V((1, 0, 0)))
            u = ref - t * ref.dot(t)
        else:
            u = u - t * u.dot(t)
        if u.length < 1e-6:
            u = t.orthogonal()
        u.normalize()
        w = t.cross(u)
        verts += [P[i] + (u * math.cos(j / sides * TAU) + w * math.sin(j / sides * TAU) * ell) * rad[i]
                  for j in range(sides)]
    faces = []
    for i in range(rings - 1):
        faces += [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j]
                  for j in range(sides)]
    b = (rings - 1) * sides
    if apex:
        verts.append(P[-1])
        faces += [[b + j, b + (j + 1) % sides, len(verts) - 1] for j in range(sides)]
    elif caps[1]:
        faces.append([b + j for j in range(sides)])
    if caps[0]:
        faces.append(list(range(sides - 1, -1, -1)))
    k.add(verts, faces, mat)


def loft(k, rings, mat, sides=8, caps=(False, True), nfold=0, phase=0.0, jit=None):
    """Stack of horizontal ellipses, ascending z. rings: (cx, cy, cz, rx, ry[, fold]); fold makes pleats
    (radius x (1 + fold cos(nfold a))). A last ring with rx <= 0 closes to a point. jit(i, j) -> radius factor."""
    n = len(rings)
    apex = rings[-1][3] <= 1e-6
    nr = n - 1 if apex else n
    verts = []
    for i in range(nr):
        cx, cy, cz, rx, ry = rings[i][:5]
        fold = rings[i][5] if len(rings[i]) > 5 else 0.0
        for j in range(sides):
            a = j / sides * TAU
            m = (1 + fold * math.cos(nfold * a + phase)) * (jit(i, j) if jit else 1.0)
            verts.append((cx + rx * m * math.cos(a), cy + ry * m * math.sin(a), cz))
    faces = []
    for i in range(nr - 1):
        faces += [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j]
                  for j in range(sides)]
    b = (nr - 1) * sides
    if apex:
        verts.append(tuple(rings[-1][:3]))
        faces += [[b + j, b + (j + 1) % sides, len(verts) - 1] for j in range(sides)]
    elif caps[1]:
        faces.append([b + j for j in range(sides)])
    if caps[0]:
        faces.append(list(range(sides - 1, -1, -1)))
    k.add(verts, faces, mat)


def sheet(k, verts, faces, mat, back=True):
    """Thin two-sided surface (capes, fronds, feathers): the faces plus their reverse. The reverse gets its own
    vertices: a face and its reverse on the same vertex indices are one face given twice to Blender, and glTF
    export flags the whole mesh as invalid ("may be exported wrongly")."""
    k.add(verts, list(faces), mat)
    if back:
        k.add(verts, [list(reversed(f)) for f in faces], mat)


def shell(k, verts, faces, fmat):
    """One surface whose faces carry different materials (fmat: one per face): blooms painted on a mound."""
    by = {}
    for f, m in zip(faces, fmat):
        vs, fs, ix = by.setdefault(m, ([], [], {}))
        g = []
        for i in f:
            if i not in ix:
                ix[i] = len(vs)
                vs.append(verts[i])
            g.append(ix[i])
        fs.append(g)
    for m, (vs, fs, _) in by.items():
        k.add(vs, fs, m)


def dome_mesh(c, r, h, sides=8, rings=2, R=None, jitter=0.0, base=0.0, lean=(0.0, 0.0), sink=0.0, close=False):
    """Vertices and faces of a rounded mound: `rings` rings from the foot to a top point, round in section
    (r = radius or (rx, ry)), h high. base lifts the widest ring (0 = widest at the foot, 0.3 = a ball-ish
    shape that tucks in underneath); sink starts the profile below the foot (hidden in what it sits on).
    Faces are listed ring by ring, foot first: [quads of ring 0..1], ..., [top fan]; close adds the underside."""
    rx, ry = (r, r) if isinstance(r, (int, float)) else r
    cx, cy, cz = c
    vs = []
    ph = R.uniform(0, TAU) if R else 0.0
    for i in range(rings):
        t = i / rings                                       # 0 at the foot, 1 at the top
        e = -math.asin(min(0.95, base)) + (PI / 2 + math.asin(min(0.95, base))) * t
        rr, zz = math.cos(e), (math.sin(e) + base) / (1 + base)
        for j in range(sides):
            a = ph + (j + 0.5 * (i % 2)) / sides * TAU
            m = 1 + (R.uniform(-jitter, jitter) if (R and jitter) else 0.0)
            vs.append((cx + lean[0] * zz + rx * rr * m * math.cos(a), cy + lean[1] * zz + ry * rr * m * math.sin(a), cz - sink + (h + sink) * zz))
    vs.append((cx + lean[0], cy + lean[1], cz + h))
    fs = []
    for i in range(rings - 1):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            if i % 2 == 0:
                fs += [[a, b, a + sides], [b, b + sides, a + sides]]
            else:
                fs += [[a, b, b + sides], [a, b + sides, a + sides]]
    b0 = (rings - 1) * sides
    fs += [[b0 + j, b0 + (j + 1) % sides, len(vs) - 1] for j in range(sides)]
    if close:
        fs.append(list(range(sides - 1, -1, -1)))
    return vs, fs


def dome(k, c, r, h, mat, sides=8, rings=2, R=None, jitter=0.0, base=0.0, lean=(0.0, 0.0), sink=0.0, close=False):
    """A rounded mound in one material (see dome_mesh). Triangles: sides * (2 * rings - 1) (+ sides - 2 closed)."""
    vs, fs = dome_mesh(c, r, h, sides, rings, R, jitter, base, lean, sink, close)
    k.add(vs, fs, mat)


def bud(k, p, n, s, mat, sides=4, spin=0.0, lift=0.75, sink=0.25, R=None, jitter=0.0):
    """A small bloom: a low pyramid of `sides` triangles seated on a surface at p with outward normal n
    (radius s). lift / sink (in radii) set how proud it stands: 0.75 / 0.25 a single flower, 0.3 / 0.15 a
    flat drift of bloom lying on a mound."""
    P, N = V(p), V(n)
    if N.length < 1e-6:
        N = V((0, 0, 1))
    N.normalize()
    u = N.orthogonal().normalized()
    w = N.cross(u)
    ring = [P - N * s * sink + (u * math.cos(spin + j / sides * TAU) + w * math.sin(spin + j / sides * TAU)) * s * (1 + (R.uniform(-jitter, jitter) if R else 0.0))
            for j in range(sides)]
    k.add(ring + [P + N * s * lift], [[j, (j + 1) % sides, sides] for j in range(sides)], mat)


# ------------------------------------------------------------------------------------------- 2D helpers
def _resample(P, step, closed=False):
    P = [tuple(p) for p in P]
    if closed:
        P = P + [P[0]]
    out = []
    for a, b in zip(P, P[1:]):
        L = math.dist(a[:2], b[:2])
        m = max(1, int(math.ceil(L / step - 1e-6)))
        out += [tuple(a[i] + (b[i] - a[i]) * j / m for i in range(len(a))) for j in range(m)]
    if not closed:
        out.append(P[-1])
    return out


def _pip(poly, x, y):
    inside, n = False, len(poly)
    for i in range(n):
        x0, y0 = poly[i][0], poly[i][1]
        x1, y1 = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


def _seg_d(a, b, x, y):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
    return math.hypot(x - ax - dx * t, y - ay - dy * t)


def _line_d(P, x, y, closed=False):
    n = len(P)
    return min(_seg_d(P[i], P[(i + 1) % n], x, y) for i in range(n if closed else n - 1))


def _area(P):
    return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))


def _is_num(v):
    return isinstance(v, (int, float))


def _outline(outline, seg=0.9):
    """(cx, cy, r) | (x0, y0, x1, y1) | [(x, y)...] -> counter-clockwise polygon."""
    if len(outline) == 3 and all(_is_num(v) for v in outline):
        cx, cy, r = outline
        n = max(16, int(TAU * r / seg))
        return [(cx + r * math.cos(i / n * TAU), cy + r * math.sin(i / n * TAU)) for i in range(n)]
    if len(outline) == 4 and all(_is_num(v) for v in outline):
        x0, y0, x1, y1 = outline
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    P = [(float(p[0]), float(p[1])) for p in outline]
    return P if _area(P) > 0 else P[::-1]


def _zf(z):
    return z if callable(z) else (lambda x, y, _z=float(z): _z)


class _Star:
    """Radial map of a star-shaped outline round its centroid: (u, theta) -> (x, y), u = 0 at `hole`
    metres from the centre and u = 1 at `inset` metres inside the outline."""

    def __init__(self, P, hole=0.0, inset=0.0):
        self.P = P
        A = _area(P) or 1e-9
        n = len(P)
        self.cx = sum((P[i][0] + P[(i + 1) % n][0]) * (P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1])
                      for i in range(n)) / (6 * A)
        self.cy = sum((P[i][1] + P[(i + 1) % n][1]) * (P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1])
                      for i in range(n)) / (6 * A)
        self.hole, self.inset = hole, inset
        self.corners = sorted(math.atan2(p[1] - self.cy, p[0] - self.cx) % TAU for p in P)
        self.rmean = sum(self.rout(i / 24 * TAU) for i in range(24)) / 24

    def rout(self, th):
        dx, dy = math.cos(th), math.sin(th)
        best, P, n = None, self.P, len(self.P)
        for i in range(n):
            ax, ay = P[i][0] - self.cx, P[i][1] - self.cy
            ex, ey = P[(i + 1) % n][0] - P[i][0], P[(i + 1) % n][1] - P[i][1]
            den = dx * ey - dy * ex
            if abs(den) < 1e-12:
                continue
            t = (ax * ey - ay * ex) / den
            s = (ax * dy - ay * dx) / den
            if t > 0 and -1e-9 <= s <= 1 + 1e-9 and (best is None or t < best):
                best = t
        return best or 0.0

    def at(self, u, th, inset=None):
        r1 = self.rout(th) - (self.inset if inset is None else inset)
        r = self.hole + (max(r1, self.hole) - self.hole) * u
        return (self.cx + r * math.cos(th), self.cy + r * math.sin(th))

    def thetas(self, step):
        n = max(12, int(TAU * self.rmean / step))
        th = sorted(set([round(i / n * TAU, 5) for i in range(n)] + [round(c, 5) for c in self.corners]))
        return th


# ------------------------------------------------------------------------------------------- registry
DRAW = {}          # kind -> draw(k, M, R, lod, **opts) -> info (asset-local)
_PROTO = {}        # prototype cache for scatter


def _kind(fn):
    DRAW[fn.__name__[3:]] = fn
    return fn


def _sub(k, M, R, lod, kind, pos, yaw=0.0, **opts):
    """Draw another kind inside this asset at a local position."""
    k.push(pos, yaw)
    info = DRAW[kind](k, M, R, lod, **opts)
    k.pop()
    return info


def _make(kind, palette, seed, lod, opts):
    M = mats(palette)
    k = GKit()
    mirror = opts.pop("mirror", False) if "mirror" in opts else False
    info = DRAW[kind](k, M, random.Random(seed * 7919 + sum(map(ord, kind))), max(0, min(2, int(lod))), **opts)
    if mirror:
        k.mirror()
        for key, v in list(info.get("anchors", {}).items()):
            info["anchors"][key] = _mx(v)
        info["up"] = tuple(_mx(p) for p in info["up"])
    return k, info, M


def _mx(v):
    if v and isinstance(v[0], (list, tuple, Vector)):
        return [(-p[0], p[1], p[2]) for p in v]
    return (-v[0], v[1], v[2])


def _result(kind, info, M, W, tris, x, y, z, yaw, scale):
    r = info.get("r", 0.5) * scale
    out = {"kind": kind, "tris": tris, "pos": (x, y, z), "yaw": yaw, "height": round(info["height"] * scale, 3),
           "radius": round(r, 3), "footprint": tuple(round(v * scale, 3) for v in info.get("footprint", (2 * r / scale,) * 2)),
           "collider": (round(x, 3), round(y, 3), round(info.get("cr", 0.3) * scale, 3))}
    up = info.get("up") or ((0, -(info.get("r", 0.5) + 0.6), 0.15), (0, 0, info["height"] * 0.55))
    out["uplight"] = {"pos": to_world(W, up[0]), "aim": to_world(W, up[1]), "color": M["_p"]["uplight"]}
    if "ups" in info:
        out["uplights"] = [{"pos": to_world(W, p), "aim": to_world(W, up[1]), "color": M["_p"]["uplight"]} for p in info["ups"]]
    for name, v in info.get("anchors", {}).items():
        out[name] = [to_world(W, p) for p in v] if (v and isinstance(v[0], (list, tuple, Vector))) else to_world(W, v)
    return out


def _place(kind, x, y, z, yaw, scale, group, palette, seed, lod, opts):
    k, info, M = _make(kind, palette, seed, lod, dict(opts))
    tris, W = k.flush(x, y, z, yaw, scale, group)
    return _result(kind, info, M, W, tris, x, y, z, yaw, scale)


def _public(kind, doc):
    def f(x, y, z=0.0, yaw=0.0, scale=1.0, group=None, palette="court", seed=1, lod=0, **opts):
        return _place(kind, x, y, z, yaw, scale, group, palette, seed, lod, opts)
    f.__name__ = kind
    f.__doc__ = doc
    return f


# =========================================================================================== trees
def teardrop(k, c, r, h, mat, R, sides=5, lean=(0.0, 0.0), jitter=0.12):
    """Upright soft lobe (a bough of a cypress): round shoulder low down, drawn out to a blunt tip."""
    cx, cy, cz = c
    prof = ((0.0, 0.5), (0.15, 0.95), (0.4, 1.0), (0.72, 0.7), (0.93, 0.3), (1.0, 0.0))
    jt = [1 + R.uniform(-jitter, jitter) for _ in range(sides)]
    loft(k, [(cx + lean[0] * t, cy + lean[1] * t, cz + h * t, r * f, r * f) for t, f in prof], mat, sides, caps=(True, False),
         jit=lambda i, j: jt[(j + i) % sides])


def mound(k, c, r, h, mat, R, sides=6, jitter=0.16, lean=(0.0, 0.0), prof=((0.0, 0.78), (0.3, 1.0), (0.72, 0.64), (1.0, 0.0))):
    """Soft dome with an uneven rim and a flat underside (a pine's cloud pad, a fir's drooping tier)."""
    cx, cy, cz = c
    jt = [[1 + R.uniform(-jitter, jitter) * (1.0 if i < 2 else 0.5) for _ in range(sides)] for i in range(len(prof))]
    loft(k, [(cx + lean[0] * t, cy + lean[1] * t, cz + h * t, r * f, r * f) for t, f in prof], mat, sides, caps=(True, True),
         jit=lambda i, j: jt[i][j])


@_kind
def _d_cypress(k, M, R, lod, height=6.0, width=None, irregular=0.5, lean=0.0, trunk=0.35, tufts=4):
    """Slender dark Italian cypress: a flame-shaped column, widest a third of the way up, built of a core
    and a few upright boughs that break the outline, the tip slightly off true. No sparkle, nothing emissive."""
    h = height
    w = width if width is not None else max(0.6, min(1.6, 0.17 * h))
    sides, nr = ((7, 8), (5, 4), (4, 3))[lod]
    ld = R.uniform(0, TAU)
    ph = R.uniform(0, TAU)
    tipa = R.uniform(0, TAU)

    def prof(t):   # 0 at the skirt, 1 at the tip
        return (0.55 + 0.45 * (t / 0.3) ** 0.7) if t < 0.3 else max(0.0, 1 - ((t - 0.3) / 0.7) ** 1.6) ** 0.9

    def centre(t):
        off = math.tan(lean) * h * t
        sw = irregular * 0.1 * w * math.sin(t * 5.0 + ph)
        tb = irregular * 0.22 * w * max(0.0, t - 0.75) / 0.25
        return (math.cos(ld) * off + sw + math.cos(tipa) * tb, math.sin(ld) * off + sw * 0.6 + math.sin(tipa) * tb)

    rings = []
    for i in range(nr):
        t = i / (nr - 1)
        cx, cy = centre(t)
        r = w / 2 * prof(t) * (1 + irregular * R.uniform(-0.14, 0.14)) if i else w / 2 * 0.5
        rings.append((cx, cy, trunk + (h - trunk) * t ** 1.05, r, r))
    rings[-1] = rings[-1][:3] + (0.0, 0.0)
    jt = [[1 + irregular * R.uniform(-0.22, 0.22) for _ in range(sides)] for _ in range(nr)]
    loft(k, rings, S(M["conifer"]), sides, caps=(True, False), jit=lambda i, j: jt[i][j])
    if lod == 0:
        nt = int(tufts)
        for i in range(nt):
            t = 0.04 + 0.62 * (i + R.uniform(0.15, 0.85)) / max(1, nt)
            a = i * 2.4 + R.uniform(-0.5, 0.5)
            cx, cy = centre(t)
            r = w / 2 * prof(t)
            tr = w * R.uniform(0.32, 0.42) * (1 - 0.3 * t)
            th = h * R.uniform(0.28, 0.4) * (1 - 0.3 * t)
            d = max(0.0, r - tr * 0.8)
            teardrop(k, (cx + math.cos(a) * d, cy + math.sin(a) * d, trunk + (h - trunk) * t), tr, th,
                     S(M["conifer_light" if i % 3 == 1 else "conifer"]), R, 5, lean=(-math.cos(a) * d * 0.7, -math.sin(a) * d * 0.7),
                     jitter=0.1 + 0.1 * irregular)
    if trunk > 0.02:
        k.cyl((0, 0, 0), 0.07 + 0.012 * h, trunk + 0.15, M["bark"], seg=(5, 3, 3)[lod], cap=False)
    return dict(height=h, r=w / 2, cr=max(0.22, w * 0.3), anchors={"top": (centre(1)[0], centre(1)[1], h)})


def _pine_cloud(k, M, R, lod, height=8.0, style="crag", windswept=0.0, wind_dir=0.0, pads=None, spread=None, tiers=None):
    """The first look of the pine (style="cloud" / "lump"): a leaning bare trunk carrying domed cloud pads, or
    a lumpy conifer mass of overlapping bells."""
    h = height
    sp = spread if spread is not None else (0.4 if style == "crag" else 0.24) * h
    wx, wy = math.cos(wind_dir), math.sin(wind_dir)
    ws = max(0.0, min(1.0, windswept))
    tr = 0.12 + 0.026 * h
    if style == "fir":
        nt = int(tiers) if tiers else max(3, min(6, round(1.6 + h / 2.6)))
        if lod:
            nt = 2 if lod == 1 else 1
        sides = (7, 5, 4)[lod]
        z0 = 0.13 * h
        k.cyl((0, 0, 0), tr * 0.7, z0 + 0.4, M["bark"], seg=(5, 3, 3)[lod], cap=False)

        def ctr(t):
            return (wx * ws * h * 0.16 * t * t, wy * ws * h * 0.16 * t * t)

        for i in range(nt):          # overlapping soft bells, each drooping over the one below
            t = i / nt
            zb = z0 + (h - z0) * t * 0.94
            th = (h - zb) if i == nt - 1 else min((h - z0) / nt * 2.2, (h - zb) * 0.8)
            r = sp * (1 - 0.7 * t) * R.uniform(0.84, 1.12)
            cx, cy = ctr(t)
            c2 = ctr(min(1.0, t + 2.2 / nt))
            prof = ((0.0, 0.88), (0.16, 1.0), (0.55, 0.66), (1.0, 0.0 if i == nt - 1 else 0.3)) if lod == 0 else ((0.0, 0.9), (0.25, 1.0), (1.0, 0.0 if i == nt - 1 else 0.3))
            mound(k, (cx + wx * ws * r * 0.25, cy + wy * ws * r * 0.25, zb), r, th, S(M["conifer" if i % 2 == 0 else "conifer_light"]), R, sides,
                  jitter=0.2, lean=(c2[0] - cx - wx * ws * r * 0.25, c2[1] - cy - wy * ws * r * 0.25), prof=prof)
        return dict(height=h, r=sp, cr=tr + 0.12, anchors={"top": (ctr(1)[0], ctr(1)[1], h)})
    # crag: trunk with an S bend, pads on side branches and one crown pad
    npad = int(pads) if pads else max(3, min(9, round(3 + h / 2)))
    lean = 0.1 + 0.3 * ws
    n = (5, 2, 2)[lod]
    hh = h * 0.86
    cl = []
    for i in range(n + 1):
        t = i / n
        off = math.tan(lean) * hh * t ** 1.5 + 0.05 * h * math.sin(t * TAU) * (1 - 0.5 * ws)
        cl.append(V((wx * off + (R.uniform(-0.03, 0.03) * h if 0 < i < n else 0), wy * off, hh * t)))
    limb(k, cl, [tr * (1 - 0.66 * i / n) for i in range(n + 1)], M["bark"], (6, 3, 3)[lod], caps=(False, True))

    def on_trunk(t):
        f = t * n
        i = min(n - 1, int(f))
        return cl[i].lerp(cl[i + 1], f - i)

    if lod:
        npad = 3 if lod == 1 else 2
    top = on_trunk(1.0)
    a0 = R.uniform(0, TAU)
    for i in range(npad):
        last = i == npad - 1
        t = 1.0 if last else 0.4 + 0.5 * i / max(1, npad - 1)
        p = on_trunk(t)
        a = (wind_dir + R.uniform(-0.9, 0.9)) if R.random() < 0.2 + 0.75 * ws else a0 + i * 2.4 + R.uniform(-0.4, 0.4)
        reach = 0.0 if last else sp * R.uniform(0.5, 1.0) * (1 - 0.45 * t)
        c = V((p.x + math.cos(a) * reach + wx * ws * sp * 0.35 * R.uniform(0.5, 1.2), p.y + math.sin(a) * reach + wy * ws * sp * 0.35,
               p.z + reach * 0.3 + (0.02 * h if last else R.uniform(-0.03, 0.03) * h)))
        pr = sp * (0.62 if last else R.uniform(0.36, 0.5)) * (1 - 0.2 * t) * (1.3 if lod else 1.0)
        if lod == 0 and not last:
            limb(k, [p, p.lerp(c, 0.55) + V((0, 0, reach * 0.12)), c], [tr * 0.34 * (1.2 - t), tr * 0.22, tr * 0.12],
                 M["bark"], 4 if npad <= 7 else 3, caps=(False, False))
        light = S(M["conifer_light"])
        dark = S(M["conifer"])
        ph_ = pr * 0.78
        if lod == 0:
            mound(k, (c.x, c.y, c.z - ph_ * 0.3), pr, ph_, light if (i % 3 == 0 or last) else dark, R, 6, jitter=0.18,
                  lean=(wx * ws * pr * 0.4, wy * ws * pr * 0.4))
        else:
            blob(k, c, (pr, pr, pr * 0.8), light if (i % 3 == 0 or last) else dark, R, "i0" if lod < 2 else "o0", jitter=0.12, flat=0.55, tilt=0.1)
        if lod == 0 and (last or npad <= 6):     # a second, smaller clump riding on the pad
            a2 = R.uniform(0, TAU)
            blob(k, (c.x + math.cos(a2) * pr * 0.55 + wx * ws * pr * 0.3, c.y + math.sin(a2) * pr * 0.55, c.z + pr * 0.1),
                 (pr * 0.62, pr * 0.62, pr * 0.46), dark if (i % 3 == 0 or last) else light, R, "i0", jitter=0.14, flat=0.4, tilt=0.15)
    return dict(height=h, r=sp, cr=tr + 0.1, anchors={"top": (top.x, top.y, h)})


def _tier(k, M, R, lod, c, r, h, droop, sides, top, wind=(0.0, 0.0, 0.0), last=False, phase=0.0):
    """One bough tier of a conifer: a skirt that leaves the trunk at `top`, swells to a jagged rim of radius r
    (alternate tips long and low, short and high) at height c.z, and tucks back under to the trunk.
    wind = (wx, wy, strength): the rim is dragged downwind and cut short upwind.
    Triangles: 4 * sides at lod 0 / 1 (crown tier 3 * sides), sides at lod 2 (the lowest tier 2 * sides)."""
    cx, cy, cz = c
    wx, wy, ws = wind
    dark, light = S(M["conifer"]), S(M["conifer_light"])
    rim, sh = [], []
    for j in range(sides):
        a = phase + j / sides * TAU
        ca, sa = math.cos(a), math.sin(a)
        along = ca * wx + sa * wy                           # +1 downwind
        m = (1.0 if j % 2 == 0 else 0.74) * (1 + R.uniform(-0.1, 0.1)) * (1 + ws * (0.55 * along if along > 0 else 0.45 * along))
        dz = -droop * (1.0 if j % 2 == 0 else 0.35) * (1 + 0.5 * ws * max(0.0, along))
        ox, oy = wx * ws * r * 0.3, wy * ws * r * 0.3
        rim.append((cx + ox + ca * r * m, cy + oy + sa * r * m, cz + dz))
        sh.append((cx + ox * 0.5 + ca * r * m * 0.5, cy + oy * 0.5 + sa * r * m * 0.5, cz + h * 0.42))
    apex = (top[0], top[1], top[2])
    under = (cx, cy, cz + h * 0.16)
    if lod == 2:
        k.add(rim + [apex], [[j, (j + 1) % sides, sides] for j in range(sides)], light if last else dark)
        return
    n = sides
    k.add(sh + [apex], [[j, (j + 1) % n, n] for j in range(n)], dark)
    k.add(sh + rim, [[n + j, n + (j + 1) % n, (j + 1) % n, j] for j in range(n)], light)
    k.add(rim + [under], [[(j + 1) % n, j, n] for j in range(n)], dark)


@_kind
def _d_pine(k, M, R, lod, height=8.0, style="crag", windswept=0.0, wind_dir=0.0, pads=None, spread=None, tiers=None):
    """Conifer of distinct cone tiers (jagged drooping skirts, dark with lighter tips; a green that still reads at
    night). style "crag": the windswept pine of the cliffs and spurs: bare lower trunk with a bend, fewer and
    looser tiers dragged downwind, a flagged top; "fir": an upright, full spire for hillsides and backdrops.
    windswept 0..1 bends the trunk and drags the tiers toward wind_dir. tiers (or pads, the old name) = how many
    tiers (fir 4..8, default 3.4 + 0.36 h; crag 3..7, default 2.5 + 0.3 h); spread = radius of the lowest tier
    (default 0.2 h fir, 0.25 h crag). style "cloud" (pads on a leaning trunk) and "lump" are the old looks."""
    if style in ("cloud", "lump"):
        return _pine_cloud(k, M, R, lod, height, "crag" if style == "cloud" else "fir", windswept, wind_dir, pads, spread, tiers)
    h = height
    crag = style != "fir"
    ws = max(0.0, min(1.0, windswept))
    wx, wy = math.cos(wind_dir), math.sin(wind_dir)
    sp = spread if spread is not None else (0.25 if crag else 0.2) * h
    want = tiers or pads
    if crag:
        nt = int(want) if want else max(3, min(7, round(2.5 + 0.3 * h)))
        z0 = h * (0.3 + 0.06 * ws)
    else:
        nt = int(want) if want else max(4, min(8, round(3.4 + 0.36 * h)))
        z0 = h * 0.13
    nt = max(2, min(9, nt))
    if lod == 2:
        nt = min(nt, 3)
    sides = (9, 6, 5)[lod]
    tr = 0.1 + 0.022 * h
    lean = (0.06 + 0.26 * ws) if crag else 0.12 * ws
    bend = (0.045 * h * (1 - 0.4 * ws)) if crag else 0.0
    bph = R.uniform(0, TAU)

    def ctr(t):                                             # trunk centreline, t = 0 foot .. 1 tip
        off = math.tan(lean) * h * t ** 1.6
        s_ = bend * math.sin(t * PI * 1.5 + bph) * (1 - t)
        return V((wx * off - wy * s_, wy * off + wx * s_, h * t))

    nseg = (5, 2, 1)[lod] if crag else (3, 2, 1)[lod]
    tsides = (6, 3, 3)[lod] if crag else (5, 3, 3)[lod]
    ttop = 0.94 if lod < 2 else 0.6
    limb(k, [ctr(ttop * i / nseg) for i in range(nseg + 1)], [tr * (1 - 0.8 * i / nseg) for i in range(nseg + 1)], M["bark"], tsides,
         caps=(False, False))
    gap = (h - z0) / nt
    w3 = (wx, wy, ws * (1.0 if crag else 0.6))
    for i in range(nt):
        t = i / nt
        last = i == nt - 1
        zb = z0 + (h - z0) * t ** (0.9 if crag else 1.0)
        r = sp * (1 - 0.8 * t ** (0.85 if crag else 1.0)) * R.uniform(0.9, 1.1) * ((1.0 if i % 2 == 0 else 0.82) if crag else 1.0)
        th = (h - zb) if last else gap * (1.9 if not crag else 1.6)
        p = ctr(zb / h)
        tp = ctr(min(1.0, (zb + th) / h))
        tp.z = zb + th
        _tier(k, M, R, lod, (p.x, p.y, zb), r, th, gap * (0.3 if crag else 0.22), sides, tp, w3, last, phase=R.uniform(0, TAU))
        if lod == 2 and i == 0:                             # close the lowest skirt (seen from below on a cliff)
            k.add([(p.x + math.cos(j / sides * TAU) * r * 0.8, p.y + math.sin(j / sides * TAU) * r * 0.8, zb) for j in range(sides)] + [(p.x, p.y, zb + th * 0.2)],
                  [[(j + 1) % sides, j, sides] for j in range(sides)], S(M["conifer"]))
    if crag and lod == 0:                                   # dead snags on the bare trunk
        for i in range(2):
            t = (0.3 + 0.3 * i) * z0 / h + 0.08
            p = ctr(t)
            a = wind_dir + PI + R.uniform(-1.2, 1.2)
            L = sp * R.uniform(0.35, 0.6)
            limb(k, [p, p + V((math.cos(a) * L * 0.6, math.sin(a) * L * 0.6, L * 0.25)), p + V((math.cos(a) * L, math.sin(a) * L, L * 0.2))],
                 [tr * 0.3, tr * 0.18, 0.0], M["bark"], 3, caps=(False, False))
    top = ctr(1.0)
    return dict(height=h, r=sp * (1 + 0.5 * ws), cr=tr + 0.1, anchors={"top": (top.x, top.y, h)})


@_kind
def _d_blossom(k, M, R, lod, height=6.0, spread=None, forks=4, petals=True, petal_r=None, fullness=1.0):
    """Pink cherry: short bole, forking limbs, a broad scalloped umbrella of fifteen overlapping clumps in
    three pinks (lod 1 / 2: one lumpy umbrella painted in the same pinks), and an optional ring of fallen
    petals on the ground."""
    h = height
    sp = (spread if spread is not None else 1.05 * h) / 2      # canopy radius
    forks = max(2, min(5, int(forks)))
    tr = 0.1 + 0.022 * h
    bole = h * R.uniform(0.3, 0.36)
    a0 = R.uniform(0, TAU)
    cz = h * 0.68
    pk = S(M["blossom"]), S(M["blossom_light"]), S(M["blossom_deep"])
    if lod:
        # one broad lumpy umbrella, its faces painted in the three pinks in clusters (reads as many clumps
        # for no triangles), closed underneath because guests walk under it
        limb(k, [(0, 0, 0), (R.uniform(-0.1, 0.1), R.uniform(-0.1, 0.1), bole), (0, 0, cz)][:: 1 if lod == 1 else 2], [tr, tr * 0.7, tr * 0.4][:: 1 if lod == 1 else 2],
             M["bark"], 3, caps=(False, False))
        sides, rings = ((8, 3), (5, 2))[lod - 1]
        zb = cz - 0.1 * h
        vs, fs = dome_mesh((0, 0, zb), sp * 0.98 * fullness ** 0.5, h - zb, sides, rings, R, 0.13 if lod == 1 else 0.06, 0.62, close=True)
        C = V((0, 0, zb + (h - zb) * 0.3))
        cents = [(sum((V(vs[i]) for i in f), V((0, 0, 0))) / len(f) - C).normalized() for f in fs[:-1]]
        seeds = [R.choice(cents) for _ in range(5)]
        fm = []
        for c in cents:
            j = max(range(5), key=lambda i: c.dot(seeds[i]))
            fm.append(pk[(1, 0, 1, 2, 0)[j]] if c.z > -0.1 else pk[2 if j % 2 else 0])
        shell(k, vs, fs, fm + [pk[2]])
        return dict(height=h, r=sp, cr=tr + 0.1, anchors={"canopy": (0, 0, cz)})
    base = [(0, 0, 0), (R.uniform(-0.08, 0.08), R.uniform(-0.08, 0.08), bole * 0.55), (R.uniform(-0.12, 0.12), R.uniform(-0.12, 0.12), bole)]
    limb(k, base, [tr * 1.25, tr * 0.9, tr * 0.8], M["bark"], 6, caps=(False, True))
    k.cyl((0, 0, 0), tr * 1.7, 0.22, M["bark"], seg=6, r2=tr * 1.2, cap=False)
    fork = V(base[-1])
    fl = fullness ** 0.5
    for i in range(forks):                                  # limbs reach into the middle of the canopy
        a = a0 + (i + R.uniform(-0.2, 0.2)) / forks * TAU
        reach = sp * R.uniform(0.4, 0.55)
        end = V((math.cos(a) * reach, math.sin(a) * reach, cz + R.uniform(0.0, 0.06) * h))
        midp = fork.lerp(end, 0.5) + V((math.cos(a + 0.6) * 0.1 * sp, math.sin(a + 0.6) * 0.1 * sp, 0.06 * h))
        limb(k, [fork, midp, end], [tr * 0.6, tr * 0.42, tr * 0.2], M["bark"], 3, caps=(False, False))
    # the canopy: fifteen overlapping clumps in three rings (rim, shoulder, crown), each about a third of the
    # canopy's radius, so the outline is a scalloped umbrella and no clump reads as a boulder
    for nring, rad, zc, rr_, cols in ((7, 0.7, -0.035, 0.34, (0, 2, 0, 1, 2, 0, 1)), (5, 0.4, 0.075, 0.37, (1, 0, 1, 0, 2)), (3, 0.14, 0.17, 0.36, (1, 0, 1))):
        ph = R.uniform(0, TAU)
        for i in range(nring):
            a = ph + (i + R.uniform(-0.25, 0.25)) / nring * TAU
            r = sp * rr_ * R.uniform(0.88, 1.14) * fl
            d = sp * rad * R.uniform(0.9, 1.08)
            blob(k, (math.cos(a) * d, math.sin(a) * d, cz + (zc + R.uniform(-0.02, 0.02)) * h), (r, r, r * R.uniform(0.6, 0.72)), pk[cols[i]], R, "i0",
                 jitter=0.1, tilt=0.3)
    if petals:
        pr = petal_r if petal_r is not None else sp * 1.1
        for i in range(9):
            a, d = R.uniform(0, TAU), pr * (0.25 + 0.75 * R.random() ** 0.6)
            s = R.uniform(0.14, 0.3) * (0.6 + 0.07 * h)
            c = (math.cos(a) * d, math.sin(a) * d, 0.02)
            nv = 5
            ring = [(c[0] + math.cos(a + j / nv * TAU) * s * R.uniform(0.6, 1.3), c[1] + math.sin(a + j / nv * TAU) * s * R.uniform(0.6, 1.3), 0.02)
                    for j in range(nv)]
            k.add(ring, [list(range(nv))], M["petal"])
    return dict(height=h, r=sp, cr=tr + 0.12, anchors={"canopy": (0, 0, cz), "petal_ring": (0, 0, 0.02)})


def _lantern(k, M, p, s=0.3, mat=None, hang=0.5, lod=0):
    """Small hanging lantern below point p: thread, cap, glowing body. Returns the light point."""
    x, y, z = p
    zb = z - hang - s
    if lod:
        k.cyl((x, y, zb), s * 0.26, s, mat or M["lantern"], seg=3, r2=s * 0.3)
        return (x, y, zb + s * 0.45)
    k.rod((x, y, z), (x, y, z - hang), 0.012, "iron", sides=3)
    k.cyl((x, y, zb + s * 0.86), s * 0.36, s * 0.3, "iron", seg=4, r2=0.02)
    k.cyl((x, y, zb + s * 0.1), s * 0.22, s * 0.76, mat or M["lantern"], seg=4, r2=s * 0.3, cap=False)
    k.cyl((x, y, zb), s * 0.26, s * 0.1, "iron", seg=4, bottom=True)
    return (x, y, zb + s * 0.45)


@_kind
def _d_dead_tree(k, M, R, lod, height=7.0, branches=5, claw=0.6, twist=0.5, lean=0.08, roots=4, lanterns=0,
                 lantern_color=None, face=False):
    """Hexwood's bare tree: gnarled leaning trunk, clawed branches that curl up and in like fingers,
    optional hanging lanterns and a glowing jack-o'-lantern face in the bole."""
    h = height
    tr = 0.15 + 0.034 * h
    ld = R.uniform(0, TAU)
    n = (5, 3, 2)[lod]
    sides = (6, 4, 3)[lod]
    th = h * 0.6                      # trunk height before it breaks into fingers
    cl = []
    for i in range(n + 1):
        t = i / n
        off = math.tan(lean) * th * t
        a = ld + twist * 2.2 * t
        g = twist * 0.07 * h * math.sin(t * PI * 1.5)
        cl.append(V((math.cos(ld) * off + math.cos(a + 1.5) * g, math.sin(ld) * off + math.sin(a + 1.5) * g, th * t)))
    rad = [tr * (1.0 - 0.55 * (i / n) ** 0.8) for i in range(n + 1)]
    rad[0] = tr * 1.25
    limb(k, cl, rad, M["bark"], sides, caps=(False, True))
    if lod == 0:
        for i in range(int(roots)):
            a = R.uniform(0, TAU) if roots < 3 else (i + R.uniform(-0.25, 0.25)) / roots * TAU
            limb(k, [(math.cos(a) * tr * 0.7, math.sin(a) * tr * 0.7, tr * 1.3), (math.cos(a) * tr * 1.7, math.sin(a) * tr * 1.7, tr * 0.35),
                     (math.cos(a + 0.3) * tr * 3.0, math.sin(a + 0.3) * tr * 3.0, -0.05)], [tr * 0.5, tr * 0.36, 0.0], M["bark"], 3,
                 caps=(False, False))
    nb = max(3, min(6, int(branches)))
    if lod == 2:
        nb = 3
    elif lod == 1:
        nb = min(nb, 4)
    tips, hang = [], []
    a0 = R.uniform(0, TAU)

    def finger(p, a, elev, length, r0, seg, sd, depth=0):
        """A branch that starts outward at `elev` and curls up/in with claw."""
        pts, rr = [V(p)], [r0]
        q = V(p)
        for s in range(seg):
            t = (s + 1) / seg
            e = elev + claw * 1.5 * t ** 1.3 + R.uniform(-0.12, 0.12)
            aa = a + twist * 0.5 * t + R.uniform(-0.18, 0.18)
            inward = -claw * 0.55 * max(0.0, t - 0.5)
            step = length / seg
            q = q + V((math.cos(aa) * math.cos(e) * step * (1 + inward), math.sin(aa) * math.cos(e) * step * (1 + inward),
                       math.sin(e) * step))
            pts.append(q.copy())
            rr.append(r0 * (1 - t) ** 0.8 if s < seg - 1 else 0.0)
        limb(k, pts, rr, M["bark"], sd, caps=(False, False))
        if depth == 0:
            tips.append(pts[-1])
            hang.append(pts[max(1, seg // 2)])
        if lod == 0 and depth == 0:
            for j in range(3 if seg >= 4 else 2):
                bp = pts[1 + j] if seg >= 3 else pts[1]
                finger(bp, a + (1 if j else -1) * R.uniform(0.6, 1.1), elev + R.uniform(0.0, 0.4), length * R.uniform(0.32, 0.45),
                       r0 * 0.4, 2, 3, 1)

    top = cl[-1]
    for i in range(nb):
        t = 0.6 + 0.4 * i / (nb - 1)
        f = t * n
        j = min(n - 1, int(f))
        p = cl[j].lerp(cl[j + 1], f - j) if i < nb - 1 else top
        a = a0 + i * 2.4 + R.uniform(-0.3, 0.3)
        up = i >= nb - 2
        finger(p, a, (0.9 if up else R.uniform(0.2, 0.5)), h * (0.42 if up else R.uniform(0.34, 0.46)), tr * (0.42 if up else 0.36),
               (4, 2, 2)[lod], (4, 3, 3)[lod])
    anchors = {"tips": [tuple(p) for p in tips]}
    if lanterns and lod < 2:
        lm = M["lantern"] if not lantern_color else nk.mat_def(f"garden_lantern_{lantern_color[1:]}", "#ffe2a8", 0.4, 0.0, lantern_color, 5.0)
        pts = []
        for i in range(int(lanterns)):
            p = hang[i % len(hang)]
            pts.append(_lantern(k, M, (p.x, p.y, p.z - 0.05), 0.3 + 0.012 * h, lm, hang=R.uniform(0.4, 1.1) + (0.5 if i >= len(hang) else 0), lod=lod))
        anchors["lanterns"] = pts
    if face and lod == 0:
        fz, fr = h * 0.2, tr * 1.02
        ax = -PI / 2      # the face looks toward -Y (the asset's front)
        c = cl[1].lerp(cl[0], 1 - (fz / th) * n) if th else cl[0]

        def onb(da, dz, push=1.0):
            return (c.x + math.cos(ax + da) * fr * push, c.y + math.sin(ax + da) * fr * push, fz + dz)

        e = tr * 0.3
        for sx in (-1, 1):
            k.add([onb(sx * 0.2, 0.3 * tr), onb(sx * 0.62, 0.42 * tr), onb(sx * 0.45, 0.8 * tr)] if sx > 0 else
                  [onb(sx * 0.62, 0.42 * tr), onb(sx * 0.2, 0.3 * tr), onb(sx * 0.45, 0.8 * tr)], [[0, 1, 2]], M["flame"])
        mouth = [onb(-0.7, -0.1 * tr), onb(-0.35, -0.42 * tr), onb(-0.12, -0.2 * tr), onb(0.12, -0.45 * tr), onb(0.35, -0.2 * tr),
                 onb(0.7, -0.1 * tr), onb(0.3, -0.75 * tr), onb(-0.3, -0.75 * tr)]
        k.add(mouth, [[0, 1, 7], [1, 2, 7], [2, 6, 7], [2, 3, 6], [3, 4, 6], [4, 5, 6]], M["flame"])
        anchors["face"] = (c.x, c.y - fr - 0.3, fz)
        del e
    return dict(height=h, r=h * 0.4, cr=tr * 1.3, anchors=anchors)


@_kind
def _d_palm(k, M, R, lod, height=7.0, fronds=11, curve=0.6, droop=0.6, coconuts=3, frond_len=None):
    """Lagoon palm: a ringed trunk leaning in a curve, a crown of broad folded fronds that arch and droop."""
    h = height
    fl = frond_len if frond_len is not None else 0.44 * h
    ld = R.uniform(0, TAU)
    n = (6, 2, 2)[lod]
    hh = h - fl * 0.3
    tr = 0.1 + 0.02 * h
    cl = [V((math.cos(ld) * curve * hh * 0.3 * (i / n) ** 2, math.sin(ld) * curve * hh * 0.3 * (i / n) ** 2, hh * i / n)) for i in range(n + 1)]
    rad = [tr * (1.35 if i == 0 else (1 - 0.35 * i / n) * (1.07 if i % 2 else 0.95)) for i in range(n + 1)]
    limb(k, cl, rad, M["bark"], (6, 3, 3)[lod], caps=(False, True))
    top = cl[-1]
    nf = max(6, min(12, int(fronds)))
    if lod:
        nf = 5 if lod == 1 else 4
    seg = (4, 3, 1)[lod]
    a0 = R.uniform(0, TAU)
    for i in range(nf):
        a = a0 + (i + R.uniform(-0.2, 0.2)) / nf * TAU
        L = fl * R.uniform(0.85, 1.1)
        rise = (R.uniform(0.7, 1.0) if i % 3 == 0 else R.uniform(0.3, 0.55)) if i % 2 == 0 else R.uniform(-0.05, 0.25)
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        vs, fs = [], []
        for s in range(seg + 1):
            t = s / seg
            c = top + V((dx * L * t * (1 - 0.18 * droop * t), dy * L * t * (1 - 0.18 * droop * t), L * (rise * t - droop * 1.7 * t * t) + 0.1))
            wv = L * (0.17 if lod == 0 else 0.2) * math.sin(PI * (0.12 + 0.88 * t) ** 0.8) * (1.0 if s < seg else 0.12)
            sag = wv * 0.55
            if lod == 0:
                vs += [c + V((px * wv, py * wv, -sag)), c, c + V((-px * wv, -py * wv, -sag))]
            else:
                vs += [c + V((px * wv, py * wv, 0)), c + V((-px * wv, -py * wv, 0))]
        w = 3 if lod == 0 else 2
        for s in range(seg):
            for j in range(w - 1):
                fs.append([s * w + j, s * w + j + 1, (s + 1) * w + j + 1, (s + 1) * w + j])
        sheet(k, vs, fs, M["leaf_light" if i % 3 == 0 else "leaf"])
    if lod == 0:
        blob(k, top + V((0, 0, 0.0)), tr * 1.1, S(M["leaf"]), R, "o0", jitter=0.05)
        for i in range(int(coconuts)):
            a = a0 + i * 2.1
            blob(k, top + V((math.cos(a) * tr * 1.2, math.sin(a) * tr * 1.2, -tr * 1.1)), tr * 0.62, M["bark"], R, "o0", jitter=0.05)
    return dict(height=h, r=fl * 0.9, cr=tr * 1.35, anchors={"crown": tuple(top)})


# =========================================================================================== shaped plants
def _pot(k, M, r, h, lod, mat=None):
    seg = (6, 4, 4)[lod]
    m = mat or M["pot"]
    k.cyl((0, 0, 0), r * 0.72, h * 0.85, m, seg=seg, r2=r * 0.95, cap=False)
    k.cyl((0, 0, h * 0.85), r * 1.06, h * 0.15, m, seg=seg, cap=False)
    k.disc((0, 0, h * 0.97), r * 1.0, M["soil"], seg=seg, normal="z+")
    return h


@_kind
def _d_topiary(k, M, R, lod, shape="ball", height=1.8, width=None, tiers=3, turns=2.5, pot=True, stem=None):
    """Clipped box topiary: ball on a stem, plump cone, spiral or tiered cake-stand, optionally in a pot."""
    h = height
    pot_h = min(0.5, 0.2 * h) if pot else 0.0
    w = width if width is not None else {"ball": 0.52, "cone": 0.42, "spiral": 0.42, "tiered": 0.5}[shape] * (h - pot_h)
    if pot:
        _pot(k, M, max(0.24, w * 0.4), pot_h, lod)
    z0 = pot_h * 0.95
    st = stem if stem is not None else {"ball": 0.34, "cone": 0.06, "spiral": 0.08, "tiered": 0.1}[shape] * (h - pot_h)
    g, gl = S(M["hedge"]), S(M["hedge_light"])
    if st > 0.03:
        k.cyl((0, 0, z0), 0.045 + 0.01 * h, st + 0.1, M["bark"], seg=(4, 3, 3)[lod], cap=False)
    zb, hb = z0 + st, h - z0 - st
    if shape == "ball":
        r = min(w / 2, hb / 2)
        if lod == 2:                                        # 16 triangles, upright: never a tilted diamond
            cz_, rz_ = zb + hb / 2, hb / 2
            bv = [(0, 0, cz_ - rz_)] + [(w * 0.45 * math.cos(q * PI / 2), w * 0.45 * math.sin(q * PI / 2), cz_ - rz_ * 0.42) for q in range(4)] + \
                 [(w * 0.45 * math.cos((q + 0.5) * PI / 2), w * 0.45 * math.sin((q + 0.5) * PI / 2), cz_ + rz_ * 0.42) for q in range(4)] + [(0, 0, cz_ + rz_)]
            bf = [[0, 1 + (q + 1) % 4, 1 + q] for q in range(4)] + [[5 + q, 5 + (q + 1) % 4, 9] for q in range(4)]
            for q in range(4):
                bf += [[1 + q, 1 + (q + 1) % 4, 5 + q], [1 + (q + 1) % 4, 5 + (q + 1) % 4, 5 + q]]
            k.add(bv, bf, gl)
        else:
            blob(k, (0, 0, zb + hb / 2), (w / 2, w / 2, hb / 2), gl, R, ("i1", "i0")[lod], jitter=0.0, tilt=0.0)
        del r
    elif shape == "cone":
        sides = (8, 5, 4)[lod]
        prof = ((0.0, 0.62), (0.1, 0.98), (0.3, 0.95), (0.58, 0.66), (0.84, 0.3), (1.0, 0.0)) if lod == 0 else \
            ((0.0, 0.75), (0.25, 1.0), (1.0, 0.0))
        loft(k, [(0, 0, zb + hb * t, w / 2 * f, w / 2 * f) for t, f in prof], gl, sides, caps=(True, False),
             jit=lambda i, j: 1 + 0.03 * math.sin(i * 3.1 + j * 1.7))
    elif shape == "tiered":
        nt = max(2, min(5, int(tiers)))
        if lod == 2:
            nt = 2
        zz = zb
        tot = sum(1 - 0.55 * i / nt for i in range(nt))
        k.cyl((0, 0, zb), 0.035 + 0.008 * h, hb * 0.9, M["bark"], seg=3, cap=False)
        for i in range(nt):
            f = 1 - 0.55 * i / nt
            th = hb * f / tot
            blob(k, (0, 0, zz + th * 0.5), (w / 2 * f, w / 2 * f, th * 0.4), gl if i % 2 == 0 else g, R, ("o1" if nt <= 4 else "i0", "i0", "o0")[lod],
                 jitter=0.0, tilt=0.0)
            zz += th
    else:   # spiral: a ribbon of hedge wound round a slim core, shrinking to the tip
        if lod:
            loft(k, [(0, 0, zb, w * 0.42, w * 0.42), (0, 0, zb + hb * 0.3, w * 0.5, w * 0.5), (0, 0, zb + hb, 0, 0)], gl, (5, 4)[lod - 1],
                 caps=(True, False), nfold=1, jit=lambda i, j: 1 + 0.12 * math.sin(j * 2.4 + i * 2.0))
        else:
            loft(k, [(0, 0, zb, w * 0.16, w * 0.16), (0, 0, zb + hb * 0.9, 0.02, 0.02)], g, 5, caps=(False, True))
            per = max(4, min(7, int(17 / turns)))
            n = int(turns * per)
            a0 = R.uniform(0, TAU)
            pts, rr = [], []
            for i in range(n + 1):
                t = i / n
                rad = w / 2 * (1 - 0.82 * t) * 0.72
                pts.append((math.cos(a0 + t * turns * TAU) * rad, math.sin(a0 + t * turns * TAU) * rad, zb + hb * (0.06 + 0.9 * t)))
                rr.append(max(0.03, w * 0.27 * (1 - 0.72 * t)))
            rr[-1] = 0.0
            limb(k, pts, rr, gl, 4, caps=(True, False), ell=1.25, ell_axis=(0, 0, 1))
    return dict(height=h, r=max(w / 2, 0.3), cr=max(w * 0.42, 0.3))


def _blooms(k, M, R, pts, size, lod, keys=("bloom0", "bloom1")):
    """Small single flowers at points (pots, urns): low 4-sided buds facing up and out."""
    for i, p in enumerate(pts):
        s = size * R.uniform(0.8, 1.25)
        bud(k, p, (R.uniform(-0.5, 0.5), R.uniform(-0.5, 0.5), 1.0), s, M[keys[0] if R.random() < 0.7 else keys[1]], 4 if lod == 0 else 3, R.uniform(0, TAU))


def _paint(R, cents, cover, nseed):
    """Which faces of a mound are bloom: `cover` of them, gathered round nseed random centres.
    cents: face centre directions (unit Vectors). Returns [None | 0 | 1 per face] (the bloom colour index)."""
    n = len(cents)
    want = int(round(n * max(0.0, min(0.9, cover))))
    if want <= 0 or not n:
        return [None] * n
    seeds = [R.choice(cents) for _ in range(max(1, nseed))]
    sc = []
    for c in cents:
        best = max(range(len(seeds)), key=lambda i: c.dot(seeds[i]))
        sc.append((c.dot(seeds[best]) + R.uniform(-0.12, 0.12), best))
    order = sorted(range(n), key=lambda i: -sc[i][0])
    out = [None] * n
    for i in order[:want]:
        out[i] = sc[i][1] % 2
    return out


def _rose_mound(k, M, R, lod, c, r, h, cover, nb, keys, leaf, sides=None, rings=None, base=None, bsize=None, close=False, paint=None):
    """A rounded rose mass: a smooth leaf mound, drifts of bloom lying on it (low rounded caps in the two
    bloom colours, enough of them to cover about `cover` of the surface) and nb small raised single flowers.
    Rounded at every lod: lod 1 keeps the mound and the drifts, lod 2 paints the drifts on the mound's faces."""
    sides = sides or (9, 6, 5)[lod]
    rings = rings or (3, 2, 2)[lod]
    if base is None:
        base = (0.22, 0.1, 0.0)[lod]
    if paint is None:                                       # share of the mound's own faces painted as bloom
        paint = (0.0, cover * 0.5 if cover >= 0.45 else 0.0, cover)[lod]
    vs, fs = dome_mesh(c, r, h, sides, rings, R, (0.06, 0.03, 0.0)[lod], base, close=close)
    rx, ry = (r, r) if isinstance(r, (int, float)) else r
    rr = min(rx, ry)
    C = V((c[0], c[1], c[2] + h * (0.25 + 0.5 * base)))
    lm = S(M[leaf])
    if paint > 0:                                           # mid and far: a drift of bloom painted on the mound's own faces
        nf = len(fs) - (1 if close else 0)
        cents = [(sum((V(vs[i]) for i in f), V((0, 0, 0))) / len(f) - C).normalized() for f in fs[:nf]]
        pt = _paint(R, cents, paint, 2 if paint > 0.4 else 1)
        shell(k, vs, fs, [lm if (i >= nf or pt[i] is None) else S(M[keys[pt[i]]]) for i in range(len(fs))])
    else:
        k.add(vs, fs, lm)

    def on(a, e):                                           # a point of the mound's surface and its normal
        d = V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        zz = (math.sin(e) + base) / (1 + base)
        q = V((c[0] + rx * math.cos(e) * math.cos(a), c[1] + ry * math.cos(e) * math.sin(a), c[2] + h * zz))
        n = V((d.x / max(rx, 1e-6), d.y / max(ry, 1e-6), d.z / max(h / (1 + base), 1e-6))).normalized()
        return q, n

    e0 = -math.asin(min(0.95, base)) * 0.5
    area = 2.6 * rr * (rr + h) * (1 + base)                 # roughly the visible surface, m2
    cmax = 0.2 + 0.4 * max(0.0, cover - 0.3)                # small drifts; broader ones only where most of it is bloom
    cr = max(0.11, min(cmax, 0.19 * (rr + h) / 1.1))        # radius of a drift
    ncap = int(round(cover * area / (2.2 * cr * cr)))
    ncap = max(1 if cover > 0 else 0, min(12, ncap)) if lod == 0 else 0
    a0 = R.uniform(0, TAU)
    for i in range(ncap):                                   # golden-angle spread from the crown down: even, not regular
        e = math.asin(max(math.sin(e0), 1 - (i + 0.6) / ncap * (1 - math.sin(e0)) * 0.92))
        q, n = on(a0 + i * 2.39996 + R.uniform(-0.25, 0.25), e)
        bud(k, q, n, cr * R.uniform(0.85, 1.2), S(M[keys[i % 2 if R.random() < 0.8 else (i + 1) % 2]]), 6, R.uniform(0, TAU), 0.34, 0.1, R, 0.16)
    bs = (bsize or (0.07 + 0.03 * min(rr, 1.0))) * (1.0, 1.7, 1.7)[lod]
    for i in range(nb):
        q, n = on(R.uniform(0, TAU), math.asin(R.uniform(max(-0.2, math.sin(e0)), 0.97)))
        bud(k, q + n * bs * 0.15, n, bs * R.uniform(0.85, 1.25), M[keys[(i + 1) % 2 if i % 3 else i % 2]], 4 if (lod == 0 and nb <= 16) else 3, R.uniform(0, TAU))


def _garland(k, M, R, lod, pts, rad, sides, cover, nbud, nleaf, keys, leaf, bsize=0.085, tip=True, paint=0.0, flat=1.0):
    """A lumpy leaf sleeve along 3D points (radius per point) carrying drifts of bloom (low rounded caps),
    small raised flowers and 0.12 m leaf sprigs: rose climbers, trailing tails. Ends close to a point.
    lod 2: the sleeve alone, its faces painted."""
    P = [V(p) for p in pts]
    n = len(P)
    if n < 2:
        return
    verts, u, frames = [], None, []
    for i in range(n):
        t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        t = t.normalized() if t.length > 1e-9 else V((0, 0, 1))
        if u is None:
            ref = V((0, 0, 1)) if abs(t.z) < 0.9 else V((1, 0, 0))
            u = ref - t * ref.dot(t)
        else:
            u = u - t * u.dot(t)
        if u.length < 1e-6:
            u = t.orthogonal()
        u.normalize()
        w = t.cross(u)
        frames.append((u.copy(), w))
        for j in range(sides):
            a = (j + 0.5 * (i % 2)) / sides * TAU
            m = rad[i] * (1 + (R.uniform(-0.2, 0.2) if lod < 2 else 0.0))
            verts.append(P[i] + (u * math.cos(a) + w * math.sin(a) * flat) * m)
    faces = []
    for i in range(n - 1):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            faces.append([a, b, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j])
    nq = len(faces)
    b0 = len(verts)
    verts += [P[0] - (P[1] - P[0]).normalized() * rad[0] * 0.8, P[-1] + (P[-1] - P[-2]).normalized() * rad[-1] * (1.6 if tip else 0.8)]
    e = (n - 1) * sides
    faces += [[(j + 1) % sides, j, b0] for j in range(sides)] + [[e + j, e + (j + 1) % sides, b0 + 1] for j in range(sides)]
    lm = S(M[leaf])
    share = cover if lod == 2 else paint
    if share > 0:
        pt = [None] * nq
        for f in R.sample(range(nq), int(round(nq * max(0.0, min(0.85, share))))):
            pt[f] = R.randrange(2)
        shell(k, verts, faces, [lm if (i >= nq or pt[i] is None) else S(M[keys[pt[i]]]) for i in range(len(faces))])
    else:
        k.add(verts, faces, lm)
    if lod == 2:
        return
    length = sum((P[i + 1] - P[i]).length for i in range(n - 1))

    def on(s_, a):                                          # point on the sleeve at arc fraction s_, angle a
        f = s_ * (n - 1)
        i = min(n - 2, int(f))
        t = f - i
        u0, w0 = frames[i]
        d = (u0 * math.cos(a) + w0 * math.sin(a)).normalized()
        return P[i].lerp(P[i + 1], t) + d * (rad[i] + (rad[i + 1] - rad[i]) * t) * 0.92, d

    rm = sum(rad) / n
    cr = max(0.1, min(0.22, rm * 0.95))
    ncap = int(round(cover * length * TAU * rm / (2.0 * cr * cr)))
    ncap = min(ncap, int(length * (4, 1.0)[lod]) + (1 if lod == 0 else 0)) if (cover > 0 and paint <= 0) else 0
    for i in range(ncap):
        q, d = on((i + R.uniform(0.15, 0.85)) / ncap, i * 2.39996 + R.uniform(-0.4, 0.4))
        bud(k, q, d, cr * R.uniform(0.8, 1.2), S(M[keys[i % 2 if R.random() < 0.75 else (i + 1) % 2]]), (6, 4)[lod], R.uniform(0, TAU), 0.4, 0.12, R, 0.16)
    for i in range(nbud):
        q, d = on(R.random(), R.uniform(0, TAU))
        bud(k, q + d * bsize * 0.2, d, bsize * R.uniform(0.85, 1.3), M[keys[i % 2]], 4 if lod == 0 else 3, R.uniform(0, TAU))
    lv, lf = [], []
    for i in range(nleaf if lod == 0 else 0):               # leaf sprigs: 0.12 m blades standing off the sleeve
        q, d = on(R.random(), R.uniform(0, TAU))
        side = Matrix.Rotation(R.uniform(0, TAU), 3, d) @ d.orthogonal().normalized()
        L = R.uniform(0.1, 0.15)
        b = len(lv)
        blade = [q - side * 0.045, q + side * 0.045, q + d * L * 0.9 + side * L * 0.5]
        lv += blade + blade                                 # two-sided: the back face on its own vertices
        lf += [[b, b + 1, b + 2], [b + 5, b + 4, b + 3]]
    if lf:
        k.add(lv, lf, M["leaf_light" if leaf != "leaf_light" else "leaf"])


def _rose_cover(M, cover):
    return M["_p"].get("rose_cover", 0.3) if cover is None else max(0.0, min(0.8, float(cover)))


def _rose_leaf(M, leaf=None):
    return leaf or M["_p"].get("rose_leaf", "leaf")


@_kind
def _d_rose(k, M, R, lod, form="bush", height=None, width=None, blooms=12, path=None, color=None, cover=None, trailing=None,
            **climb):
    """Rose: a rounded mound of leaf with drifts of bloom painted on it and small raised flowers (at every
    lod: lod 2 keeps the mound and the drifts), a standard (a ball on a staked stem) or a climber along a
    polyline given in the asset's local frame (see rose_climber for world polylines).
    blooms 4..24 = raised single flowers; cover = share of the surface in bloom, 0..0.8 (None = the palette's:
    0.3, revue 0.5 in crimson and pink on a lighter leaf); color 0..2 picks the palette's main bloom colour.
    trailing = metres (0.5..3): the bush stands on a wall head or planter rim and sends flowering tails that
    far down its front (local -Y), one per ~0.4 m of width: the Revue's 2 m trailing form is
    rose(trailing=2.0, width=2.4). Returns trail_end (the lowest tip) with it."""
    keys = ("bloom0", "bloom1") if color is None else (f"bloom{color}", f"bloom{(color + 1) % 3}")
    if form == "climber":
        P = [tuple(p) if len(p) > 2 else (p[0], p[1], 0.0) for p in (path or [(0, 0, 0), (0, 0, 2.2)])]
        info = _climber(k, M, R, lod, P, keys=keys, **climb)
        return dict(height=max(p[2] for p in P) + 0.3, r=0.4, cr=0.0, anchors={"end": P[-1]}, length=info["length"])
    cv = _rose_cover(M, cover)
    leaf = _rose_leaf(M)
    nb = max(0, int(blooms))
    nbud = (nb, min(8, nb), 0)[lod]
    anchors = {}
    if form == "standard":
        h = height or 1.8
        w = width or 0.8
        k.cyl((0, 0, 0), 0.03, h - w * 0.75, M["bark"], seg=(4, 3, 3)[lod], cap=False)
        if lod == 0:
            k.rod((0.07, 0, 0), (0.07, 0, h - w * 0.5), 0.014, "wood_dark", sides=3)
        _rose_mound(k, M, R, lod, (0, 0, h - w * 0.9), w * 0.5, w * 0.9, cv, min(nbud, 4) if lod else nbud, keys, leaf, sides=(9, 6, 5)[lod],
                    rings=(4, 3, 2)[lod], base=0.82)
    else:
        h = height or 1.1
        w = width or h * 1.15
        if lod == 0:                                        # a second, lower lobe so the outline is not one dome
            a = R.uniform(0, TAU)
            _rose_mound(k, M, R, 1, (math.cos(a) * w * 0.2, math.sin(a) * w * 0.2, 0.0), w * 0.36, h * 0.72, cv, 0, keys, leaf, sides=7, rings=2,
                        base=0.22, paint=0.0)
            _rose_mound(k, M, R, 0, (-math.cos(a) * w * 0.07, -math.sin(a) * w * 0.07, 0.0), (w * 0.44, w * 0.44), h, cv, nbud, keys, leaf,
                        rings=3 if nb <= 16 else 2)
        else:
            _rose_mound(k, M, R, lod, (0, 0, 0), w * 0.47, h, cv, nbud, keys, leaf)
        if trailing:
            L = max(0.3, float(trailing))
            nt = max(3, int(round(w / 0.4)))
            low = 0.0
            for i in range(nt):
                x = (i + 0.5) / nt * w * 0.86 - w * 0.43 + R.uniform(-0.08, 0.08)
                Li = L * R.uniform(0.62, 1.0) * (1.0 if i % 2 == 0 else 0.8)
                y0 = -w * 0.2
                out = 0.14 + 0.04 * Li + R.uniform(0, 0.08)
                pts = [(x, y0, h * 0.3), (x + R.uniform(-0.1, 0.1), y0 - out * 1.2, h * 0.08), (x + R.uniform(-0.14, 0.14), y0 - out * 1.5, -Li * 0.45),
                       (x + R.uniform(-0.18, 0.18), y0 - out * 1.3, -Li)]
                u_ = R.uniform(0.8, 1.2)
                rad = [0.2, 0.23 * u_, 0.2 * u_, 0.15]
                if lod:
                    pts, rad = [pts[0], pts[2], pts[3]], [0.2, 0.2 * u_, 0.15]
                _garland(k, M, R, lod, pts, rad, (4, 3, 3)[lod], min(0.85, cv * 1.3), (int(2 + Li * 3), int(1 + Li), 0)[lod],
                         int(Li * 2), keys, leaf, paint=min(0.7, cv), flat=0.6, tip=False)
                low = min(low, -Li)
            anchors["trail_end"] = (0, -w * 0.4, low)
    return dict(height=h, r=w / 2, cr=0.3 if form == "standard" else w * 0.42, anchors=anchors)


def _climber(k, M, R, lod, P, width=0.7, density=1.0, blooms=3.0, drape=0.3, keys=("bloom0", "bloom1"), cover=None):
    """A continuous leafy sleeve along a 3D polyline (kit-local) with drifts of bloom, small raised flowers,
    0.12 m leaf sprigs and, on level runs, flowering tails hanging below (drape).
    ~95 triangles a metre at lod 0, ~12 at lod 1, ~6 at lod 2."""
    length = sum(math.dist(a, b) for a, b in zip(P, P[1:]))
    step = (0.42, 1.0, 1.5)[lod]
    pts, vert = [], []
    for a, b in zip(P, P[1:]):
        L = math.dist(a, b)
        m = max(1, int(round(L / step)))
        v = abs(b[2] - a[2]) > 0.7 * L
        for j in range(m):
            pts.append(tuple(a[i] + (b[i] - a[i]) * j / m for i in range(3)))
            vert.append(v)
    pts.append(tuple(P[-1]))
    vert.append(vert[-1] if vert else False)
    r0 = width * 0.27 * max(0.4, min(2.0, density)) ** 0.5
    jit = width * 0.1 if lod < 2 else 0.0
    path = [(p[0] + R.uniform(-jit, jit), p[1] + R.uniform(-jit, jit), p[2] + R.uniform(-jit, jit) * 0.6 + (0.0 if v else r0 * 0.25)) for p, v in zip(pts, vert)]
    rad = [r0 * (0.7 if v else 1.0) * (R.uniform(0.72, 1.25) if lod < 2 else 1.0) for v in vert]
    cv = max(min(0.6, blooms * 0.1), _rose_cover(M, cover) * 0.8) if blooms > 0 else 0.0
    leaf = _rose_leaf(M)
    sides = (6, 3, 3)[lod]
    _garland(k, M, R, lod, path, rad, sides, cv, (int(length * blooms * 2.0), 0, 0)[lod], int(length * 5 * density), keys, leaf,
             tip=False)
    if lod == 0 and drape > 0:
        level = [i for i, v in enumerate(vert) if not v]
        for i in level:
            if R.random() < drape * (0.55 if lod == 0 else 0.3):
                p = path[i]
                hl = width * R.uniform(0.8, 1.6)
                dx, dy = R.uniform(-0.12, 0.12), R.uniform(-0.12, 0.12)
                tp = [(p[0], p[1], p[2] - rad[i] * 0.3), (p[0] + dx, p[1] + dy, p[2] - hl * 0.5), (p[0] + dx * 1.6, p[1] + dy * 1.6, p[2] - hl)]
                _garland(k, M, R, lod, tp, [rad[i] * 0.7, rad[i] * 0.55, rad[i] * 0.28], (4, 3)[lod], min(0.8, cv * 1.4), (3, 1)[lod], 2, keys, leaf)
    return {"length": round(length, 2)}


def rose_climber(path, width=0.7, density=1.0, blooms=3.0, drape=0.3, z=0.0, seed=1, palette="court", lod=0, group=None,
                 color=None, cover=None):
    """Climbing rose along a WORLD polyline (up a pergola post, along its beam, over a wall top): a
    continuous leafy sleeve `width` across (0.3..1.2) with drifts of bloom, small flowers and 0.12 m leaves.
    path: [(x, y, z)] or [(x, y)] with z = number or ground callable. blooms 0..6 (flowers a metre; it also
    sets the share of the sleeve in bloom, at least the palette's), density 0.4..2 (fullness), drape 0..1
    (share of level stations that send a tail down). ~95 / 12 / 6 triangles a metre at lod 0 / 1 / 2.
    Returns {tris, length, path}."""
    zf = _zf(z)
    P = [(p[0], p[1], p[2] if len(p) > 2 else zf(p[0], p[1])) for p in path]
    o = P[0]
    M = mats(palette)
    k = GKit()
    keys = ("bloom0", "bloom1") if color is None else (f"bloom{color}", f"bloom{(color + 1) % 3}")
    info = _climber(k, M, random.Random(seed * 7919 + 11), lod, [(p[0] - o[0], p[1] - o[1], p[2] - o[2]) for p in P], width, density,
                    blooms, drape, keys, cover)
    tris, _ = k.flush(o[0], o[1], o[2], 0.0, 1.0, group)
    return {"kind": "rose_climber", "tris": tris, "length": info["length"], "path": P}


@_kind
def _d_wisteria(k, M, R, lod, width=2.4, length=2.2, count=None, lit=False, depth=0.3, head=True, drop=None, racemes=None):
    """Wisteria cascade hanging from a beam, an eave, a wall head or a coping. The asset's origin (x, y, z) is the
    MIDDLE OF THE LINE IT HANGS FROM (the underside of the beam, the lip of the eave); the line runs along local
    X, `width` long (1.5..4 m), and the racemes fall from it and lean out to the front (local -Y: yaw 0 faces
    south, the wall behind it). On a free beam (a pergola) nothing needs a wall: it is modelled all round.
    length (alias drop) = the longest raceme, 1.5..3 m (the others 55..100 % of it); count (alias racemes)
    = number of racemes, 8..20 (default 4.2 a metre of width); depth = how far the cascade stands out, m;
    head=False leaves out the leafy head (when it hangs under a climber or a hedge of your own).
    Each raceme is a tapering lumpy cluster (the lumps are the 0.08 m florets massed, not single petals),
    pale lilac at the shoulder through violet to deep buds at the tip: materials wisteria2 / 1 / 0.
    lit=True: the violet band of every raceme is self-lit (garden_<palette>_wisteria_glow, emissive 1.6), for
    cascades that carry a land's second colour at night; no light is added.
    Triangles: 36 a raceme + ~55 for the head at lod 0 (width 2.4, 10 racemes: ~415), lod 1 two thirds of the
    racemes at 21 (~165), lod 2 a third at 9 (~40).
    Returns beam [(left end), (right end)] (the hanging line, world), tip (the lowest point), top."""
    L = max(0.6, float(drop if drop is not None else length))
    w = max(0.4, float(width))
    n = int(racemes if racemes is not None else (count if count is not None else round(w * 4.2)))
    n = max(2, min(28, n))
    n = (n, max(2, int(round(n * 0.67))), max(2, int(round(n * 0.34))))[lod]
    fat = (1.0, 1.25, 1.9)[lod]
    cols = [S(M["wisteria0"]), M["wisteria_lit"] if lit else S(M["wisteria1"]), S(M["wisteria2"])]
    # beaded: whorls of florets one under the other, each smaller than the last
    prof = (((0.0, 0.5), (0.14, 1.0), (0.38, 0.6), (0.6, 0.86), (0.85, 0.5)),
            ((0.0, 0.5), (0.2, 1.0), (0.5, 0.55), (0.78, 0.74)),
            ((0.0, 0.7), (0.4, 1.0)))[lod]
    band = ((2, 1, 1, 0), (2, 1, 0), (1,))[lod]             # colour of each ring of faces, shoulder to tip
    ns_ = (4, 3, 3)[lod]
    low = 0.0
    order = list(range(n))
    R.shuffle(order)
    for i in range(n):
        x = ((i + 0.5) / n - 0.5) * w * 0.94 + R.uniform(-0.3, 0.3) * w / n
        row = order[i] % 3                                  # three rows deep: back ones longer, front ones shorter
        y = -depth * (0.15 + 0.42 * row) + R.uniform(-0.04, 0.04)
        Li = L * (1.0, 0.8, 0.62)[row] * R.uniform(0.86, 1.0)
        if i in (0, n - 1) and n > 4:
            Li *= 0.72
        r0 = (0.1 + 0.035 * Li) * R.uniform(0.85, 1.15) * fat
        sway = (R.uniform(-0.1, 0.1), -R.uniform(0.02, 0.1) * Li)
        ph = R.uniform(0, TAU)
        vs, fs, fm = [], [], []
        m = len(prof)
        for j, (t, f) in enumerate(prof):
            for q in range(ns_):
                a = ph + (q + 0.5 * (j % 2)) / ns_ * TAU
                rr = r0 * f * (R.uniform(0.82, 1.2) if lod < 2 else 1.0)
                vs.append((x + sway[0] * t * t + rr * math.cos(a), y + sway[1] * t * t + rr * math.sin(a), -0.04 - Li * t))
        vs.append((x + sway[0], y + sway[1], -0.04 - Li))
        for j in range(m - 1):
            for q in range(ns_):
                a, b = j * ns_ + q, j * ns_ + (q + 1) % ns_
                fs += [[b, a, a + ns_], [b, a + ns_, b + ns_]] if j % 2 == 0 else [[b, a, b + ns_], [a, a + ns_, b + ns_]]
                for _ in range(2):                          # the colours run into each other: no hard bands
                    b_ = band[j] + (R.choice((-1, 1)) if (lod < 2 and R.random() < 0.3) else 0)
                    fm.append(cols[max(0, min(2, b_))])
        e = (m - 1) * ns_
        fs += [[e + (q + 1) % ns_, e + q, len(vs) - 1] for q in range(ns_)]
        fm += [cols[band[-1] if lod == 2 else 0]] * ns_
        shell(k, vs, fs, fm)
        if lod == 0 and n <= 8:                             # two single florets standing off the cluster
            for _ in range(2):
                t = R.uniform(0.15, 0.75)
                a = R.uniform(0, TAU)
                d = V((math.cos(a), math.sin(a), -0.3)).normalized()
                q = V((x + sway[0] * t * t, y + sway[1] * t * t, -0.04 - Li * t)) + d * r0 * 0.8
                bud(k, q, d, R.uniform(0.04, 0.055), M["wisteria2" if t < 0.45 else "wisteria1"], 3, R.uniform(0, TAU), 1.1, 0.3)
        low = min(low, -0.04 - Li)
    if head and lod < 2:                                    # the leafy head along the line
        ns = (max(3, int(round(w / 0.6))), 2)[lod]
        pts = [(-w / 2 + w * j / ns, -depth * 0.3 + R.uniform(-0.05, 0.05), 0.04 + R.uniform(-0.03, 0.05)) for j in range(ns + 1)]
        _garland(k, M, R, lod, pts, [0.17 * R.uniform(0.8, 1.2) for _ in pts], (4, 3)[lod], 0.0, 0, int(w * 3), ("wisteria1", "wisteria2"), "leaf",
                 tip=False)
    return dict(height=0.25, r=w / 2, cr=0.0, footprint=(w, depth * 2), up=((0, -1.6, low - 0.6), (0, -depth * 0.4, low * 0.45)),
                anchors={"beam": [(-w / 2, 0, 0), (w / 2, 0, 0)], "tip": (0, -depth * 0.5, low), "top": (0, 0, 0.25)})


# =========================================================================================== hedges and beds
def _hedge_run(k, pts, h, w, R, side_mat, top_mat, closed=False, top="flat", bumps=0.04, lod=0, step=1.6, caps=True):
    """Clipped hedge section along kit-local points [(x, y, zbase)]. Returns stations used."""
    P = _resample(pts, step * (1.0, 2.5, 6.0)[lod], closed)
    n = len(P)
    if n < 2:
        return 0
    if lod:
        prof = [(-1, 0), (-0.9, 1), (0.9, 1), (1, 0)]
    elif top == "round":
        prof = [(-1, 0), (-1, 0.68), (-0.62, 0.95), (0, 1.05), (0.62, 0.95), (1, 0.68), (1, 0)]
    else:
        prof = [(-1, 0), (-1, 0.8), (-0.72, 1), (0.72, 1), (1, 0.8), (1, 0)]
    m = len(prof)
    rows = []
    for i in range(n):
        a = P[(i - 1) % n] if (closed or i > 0) else P[i]
        b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        p = P[i]
        t1 = V((p[0] - a[0], p[1] - a[1]))
        t2 = V((b[0] - p[0], b[1] - p[1]))
        t1 = t1.normalized() if t1.length > 1e-9 else t2.normalized()
        t2 = t2.normalized() if t2.length > 1e-9 else t1
        t = (t1 + t2)
        t = t.normalized() if t.length > 1e-6 else t2
        mit = 1.0 / max(0.45, t.dot(t2))          # mitre so the width holds round corners
        nx, ny = -t.y * mit, t.x * mit
        row = []
        for o, zfrac in prof:
            jo = (R.uniform(-1, 1) * bumps if zfrac > 0 else 0.0)
            jz = (R.uniform(-1, 1) * bumps * 0.6 if zfrac > 0.75 else 0.0)
            d = o * w / 2 + (jo if abs(o) > 0.5 else 0.0) * (1 if o > 0 else -1)
            row.append((p[0] + nx * d, p[1] + ny * d, p[2] + h * zfrac + jz))
        rows.append(row)
    side_v, side_f, top_v, top_f = [], [], [], []
    for i in range(n if closed else n - 1):
        r0, r1 = rows[i], rows[(i + 1) % n]
        for j in range(m - 1):
            is_top = prof[j][1] > 0.75 and prof[j + 1][1] > 0.75
            vv, ff = (top_v, top_f) if is_top else (side_v, side_f)
            b = len(vv)
            vv += [r0[j], r1[j], r1[j + 1], r0[j + 1]]
            ff.append([b, b + 1, b + 2, b + 3])
    if caps and not closed:
        b = len(side_v)
        side_v += rows[0]
        side_f.append([b + j for j in range(m)])
        b = len(side_v)
        side_v += rows[-1]
        side_f.append([b + j for j in range(m - 1, -1, -1)])
    k.add(side_v, side_f, side_mat)
    k.add(top_v, top_f, top_mat)
    return n


def hedge(path, height=1.2, width=0.7, closed=False, top="flat", bumps=0.04, step=1.6, z=0.0, seed=1, palette="court",
          lod=0, group=None):
    """Clipped hedge along a WORLD polyline: chamfered (or rounded) top, mitred corners, slightly uneven
    faces, lighter top. height 0.3..4 m, width 0.25..2.5 m; stations are added every `step` m (never
    stretched). z: number or ground callable. Returns {tris, length, path, colliders [(cx, cy, len, width, yaw)]}."""
    zf = _zf(z)
    P = [(float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else zf(p[0], p[1])) for p in path]
    o = P[0]
    M = mats(palette)
    k = GKit()
    _hedge_run(k, [(p[0] - o[0], p[1] - o[1], p[2] - o[2]) for p in P], height, width, random.Random(seed * 7919 + 5), M["hedge"],
               M["hedge_light"], closed, top, bumps, lod, step)
    tris, _ = k.flush(o[0], o[1], o[2], 0.0, 1.0, group)
    return {"kind": "hedge", "tris": tris, "path": P, "height": height, "length": round(_plen(P, closed), 2),
            "colliders": _boxes(P, width, closed)}


def _plen(P, closed=False):
    Q = list(P) + ([P[0]] if closed else [])
    return sum(math.dist(a[:2], b[:2]) for a, b in zip(Q, Q[1:]))


def _boxes(P, width, closed=False):
    Q = list(P) + ([P[0]] if closed else [])
    out = []
    for a, b in zip(Q, Q[1:]):
        L = math.dist(a[:2], b[:2])
        if L > 1e-6:
            out.append((round((a[0] + b[0]) / 2, 3), round((a[1] + b[1]) / 2, 3), round(L + width, 3), round(width, 3),
                        round(math.atan2(b[1] - a[1], b[0] - a[0]), 4)))
    return out


class _Bed:
    """Carpet-bedding painter over a _Star map: bands of flowers, spot mounds, tufts."""

    def __init__(self, k, M, R, star, lod, tufts=1.0, budget=160):
        self.k, self.M, self.R, self.st, self.lod = k, M, R, star, lod
        self.tufts, self.left = tufts, budget
        self.ox, self.oy = star.cx, star.cy

    def loc(self, u, th):
        x, y = self.st.at(u, th)
        return x - self.ox, y - self.oy

    def band(self, u0, u1, th0, th1, mat, lift=0.08, mound=0.1, tuft_mat=None, zfun=None):
        f0 = u0 if callable(u0) else (lambda th, _v=u0: _v)
        f1 = u1 if callable(u1) else (lambda th, _v=u1: _v)
        arc = abs(th1 - th0) * self.st.rmean * 0.6
        n = max(3, int(arc / (0.8, 2.0, 4.0)[self.lod]))
        vs, fs = [], []
        for i in range(n + 1):
            th = th0 + (th1 - th0) * i / n
            a, b = f0(th), f1(th)
            for u, dz in ((a, 0.0), ((a + b) / 2, mound), (b, 0.0)):
                x, y = self.loc(u, th)
                vs.append((x, y, lift + dz + (zfun(u) if zfun else 0.0)))
        for i in range(n):
            for j in range(2):
                fs.append([i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j])
        self.k.add(vs, fs, mat)
        if self.lod == 0 and self.tufts > 0 and tuft_mat:
            area = arc * abs(f1((th0 + th1) / 2) - f0((th0 + th1) / 2)) * self.st.rmean
            for _ in range(min(self.left, int(area * 0.3 * self.tufts))):
                th = self.R.uniform(th0, th1)
                u = self.R.uniform(f0(th) * 0.85 + f1(th) * 0.15, f0(th) * 0.15 + f1(th) * 0.85)
                x, y = self.loc(u, th)
                s = self.R.uniform(0.1, 0.17)
                blob(self.k, (x, y, lift + mound * 0.8 + (zfun(u) if zfun else 0.0) + s * 0.3), (s, s, s * 0.7), tuft_mat, self.R, "o0",
                     jitter=0.15)
                self.left -= 1

    def spot(self, u, th, r, mat, lift=0.1):
        x, y = self.loc(u, th)
        n = 6 if self.lod else 8
        vs = [(x, y, lift + r * 0.35)] + [(x + math.cos(i / n * TAU) * r, y + math.sin(i / n * TAU) * r, lift) for i in range(n)]
        self.k.add(vs, [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)], mat)


_ACCENT = {"ball": ("topiary", dict(shape="ball", pot=False)), "cone": ("topiary", dict(shape="cone", pot=False)),
           "spiral": ("topiary", dict(shape="spiral", pot=False)), "tiered": ("topiary", dict(shape="tiered", pot=False)),
           "urn": ("urn", {}), "rose": ("rose", dict(form="standard")), "cypress": ("cypress", dict(height=4.0)),
           "palm": ("palm", dict(height=4.0))}


def _runs(flags):
    """Circular list of booleans -> [(first, last)] index runs that are True (last may exceed len: wraps);
    [(0, n)] closed when all are."""
    n = len(flags)
    if all(flags):
        return [(0, n)]
    if not any(flags):
        return []
    s0 = next(i for i in range(n) if not flags[i])
    out, i = [], 0
    while i < n:
        j = (s0 + i) % n
        if flags[j]:
            a = i
            while i < n and flags[(s0 + i) % n]:
                i += 1
            out.append((s0 + a, s0 + i - 1))
        else:
            i += 1
    return out


def _parterre_frame(k, M, R, P, lod, hole, bw, bh, iw, ih, n, rot, accents, accent_h, gravel, tufts):
    """The small-bed parterre: thin hedge lines wherever there is room for them, flowers between, gravel
    showing at both edges of every hedge. Nothing is ever filled in. Returns (features, border polyline)."""
    st0 = _Star(P)
    ox, oy = st0.cx, st0.cy
    m = max(32, int(TAU * st0.rmean / (0.5, 0.8, 1.2)[lod]))
    ths = sorted(set([round(i / m * TAU, 5) for i in range(m)] + [round(c, 5) for c in st0.corners]))
    nt = len(ths)
    ro = [st0.rout(th) for th in ths]
    GAP = 0.22                                              # gravel left between a hedge and the flowers
    can_b = [(r - hole) >= bw + (0.12 if hole > 0 else 0.5) for r in ro]
    can_r = [hole > 0 and (r - hole) >= bw + iw + 1.0 for r in ro]
    rb = [r - bw / 2 - 0.02 for r in ro]                    # border centreline (radial inset: mitres at corners follow)
    rr_ = hole + iw / 2 + 0.06

    def pt(i, r):
        th = ths[i % nt]
        return (r * math.cos(th), r * math.sin(th), 0.0)

    def arc_len(a, b_, r):
        return sum(math.dist(pt(i, r if r else rb[i % nt])[:2], pt(i + 1, r if r else rb[(i + 1) % nt])[:2]) for i in range(a, b_))

    for a, b_ in _runs(can_r):                              # an arc too short to read as a ring is left out
        if (a, b_) != (0, nt) and arc_len(a, b_, rr_) < 1.6:
            for i in range(a, b_ + 1):
                can_r[i % nt] = False
    for a, b_ in _runs(can_b):
        if (a, b_) != (0, nt) and arc_len(a, b_, None) < 0.9:
            for i in range(a, b_ + 1):
                can_b[i % nt] = False
    hm, hl = M["hedge"], M["hedge_light"]
    cset = set(round(c, 5) for c in st0.corners)

    def thin(idx, r, step, corners=False):                  # stations about `step` apart (and at the outline's corners)
        out, acc = [idx[0]], 0.0
        for a_, b2 in zip(idx, idx[1:]):
            acc += math.dist(pt(a_, r if r else rb[a_ % nt])[:2], pt(b2, r if r else rb[b2 % nt])[:2])
            if b2 == idx[-1] or acc >= step or (corners and ths[b2 % nt] in cset):
                out.append(b2)
                acc = 0.0
        return out

    for a, b_ in _runs(can_b):
        closed = (a, b_) == (0, nt)
        idx = list(range(a, b_ if closed else b_ + 1))
        if not closed and arc_len(a, b_, None) < 0.9:
            continue
        ii = thin(idx, None, 1.2, True)
        _hedge_run(k, [pt(i, rb[i % nt]) for i in ii], bh, bw, R, hm, hl, closed, "flat", 0.02, lod, 1.4)
    for a, b_ in _runs(can_r):
        closed = (a, b_) == (0, nt)
        if not closed and arc_len(a, b_, rr_) < 1.0:
            continue
        ii = thin(list(range(a, b_) if closed else range(a, b_ + 1)), rr_, (0.7, 1.2, 2.0)[lod])
        _hedge_run(k, [pt(i, rr_) for i in ii], ih, iw, R, hm, hl, closed, "round" if lod == 0 else "flat", 0.02, 0, 9.0)
    # flowers: a low mounded strip between the lines, in sectors of alternating colour
    lo = [hole + ((iw + 0.06 + GAP) if can_r[i] else (0.14 if hole > 0 else 0.0)) for i in range(nt)]
    hi = [ro[i] - ((bw + 0.02 + GAP) if can_b[i] else 0.14) for i in range(nt)]
    wide = [hi[i] - lo[i] for i in range(nt)]
    cols = (M["bloom0"], M["bloom1"], M["bloom2"])
    sec = TAU / max(3, n)
    for a, b_ in _runs([w >= 0.3 for w in wide]):
        closed = (a, b_) == (0, nt)
        cur, last = None, None
        for i in (list(range(a, b_ + 1)) if closed else list(range(a, b_ + 1))):
            j = i % nt
            ci = int(((ths[j] - rot) % TAU) / sec) % 2 if hole > 0 or wide[j] < 1.6 else 0
            if cur is None or ci != last:
                if cur and len(cur[0]) >= 6:
                    k.add(cur[0], cur[1], cols[cur[2]])
                prev = cur[0][-3:] if cur else []
                cur, last = ([], [], ci), ci
                cur[0].extend(prev)
            w_ = wide[j]
            taper = 1.0 if closed else min(1.0, (i - a + 0.5) / 2.0, (b_ - i + 0.5) / 2.0)
            mid = (lo[j] + hi[j]) / 2
            for r_, dz in ((lo[j] if lo[j] > 0 else 0.0, 0.0), (mid, min(0.16, 0.05 + 0.06 * w_) * taper), (hi[j], 0.0)):
                cur[0].append((r_ * math.cos(ths[j]), r_ * math.sin(ths[j]), 0.07 + dz))
            q = len(cur[0]) // 3
            if q >= 2:
                for t_ in range(2):
                    cur[1].append([(q - 2) * 3 + t_, (q - 2) * 3 + t_ + 1, (q - 1) * 3 + t_ + 1, (q - 1) * 3 + t_])
        if cur and len(cur[0]) >= 6:
            k.add(cur[0], cur[1], cols[cur[2]])
    # pockets (the corners of a bed round a dais, the middle of a bed without one): a scroll of hedge and an accent
    feats = []
    peaks = [i for i in range(nt) if wide[i] >= 1.0 and wide[i] >= wide[i - 1] and wide[i] > wide[(i + 1) % nt] and hole > 0]
    for i in peaks:
        mid = (lo[i] + hi[i]) / 2
        span = [j for j in range(i - nt // 4, i + nt // 4) if wide[j % nt] >= 0.85 * wide[i] and abs(j - i) <= nt // 10]
        if lod < 2 and wide[i] >= 1.5 and len(span) >= 3 and arc_len(span[0], span[-1], mid) >= 1.0:
            _hedge_run(k, [pt(j, mid) for j in thin(span, mid, 0.6)], ih, min(iw, 0.3), R, hm, hl, False, "round" if lod == 0 else "flat", 0.02, 0, 9.0)
            for sg in (-1, 1):                              # a bloom either side of the scroll
                r_ = mid + sg * wide[i] * 0.27
                c = (r_ * math.cos(ths[i]), r_ * math.sin(ths[i]), 0.2)
                if lod == 0:
                    bud(k, c, (0, 0, 1), 0.16, cols[2], 6, 0.0, 0.5, 0.3)
        feats.append((mid * math.cos(ths[i]) + ox, mid * math.sin(ths[i]) + oy, i))
    stb = _Star(P, 0.0, bw / 2)
    return feats, [stb.at(1.0, th) for th in stb.thetas(1.2)]


def parterre(outline, pattern="knot", lobes=4, rings=3, border_h=0.5, border_w=0.45, inner_h=0.4, inner_w=0.36, hole=0.0,
             centre=None, accents=None, accent_h=1.3, centre_h=2.2, rot=0.0, gravel=True, tufts=1.0, z=0.0, seed=1,
             palette="court", lod=0, group=None, adapt=True):
    """Knot-garden bed: clipped hedge lines on a gravel bed with carpet-bedding flowers in the palette's three
    bloom colours. Never a filled block: the pattern adapts to the room there is (adapt=True).
    outline: (cx, cy, r) | (x0, y0, x1, y1) | star-shaped polygon (WORLD). hole: radius kept clear in the middle
    (a fountain, a dais, a gazebo). pattern: knot (interlaced loops), rings (concentric), quatrefoil (one lobed
    curve), cross (spokes and rings, checker fill), petal (pointed leaves). lobes 3..8 and rings 2..5 are
    counts; hedge widths / heights are metres and do not scale with the bed.

    WHAT SIZE GIVES WHICH PATTERN. band = (shortest distance from the centre to the outline) - border_w - hole,
    i.e. the clear depth left for a pattern at the bed's narrowest point:
      band >= 3.2 m   FULL: the pattern as asked, border_w x border_h border, inner_w x inner_h lines
                      (a round bed of r >= 3.7 m, a 7.4 m square, r >= 5.7 m round a 2 m hole).
      1.6 .. 3.2 m    COMPACT: the same pattern in thin lines (border 0.4 wide, lines 0.3 wide and 0.4 high),
                      lobes reduced so that each keeps 2.6 m of arc, no small centre ring
                      (a 4.2 to 7.4 m square; a 9.4 m square round a 2 m hole).
      band < 1.6 m    FRAME: no pattern would fit, so: a thin border (0.4 wide, 0.5 high) wherever the outline
                      stands 0.5 m clear of the hole (it breaks where the hole comes too near), a thin ring
                      round the hole where 1 m of bed is left beside it, flowers between with 0.2 m of gravel
                      along every hedge, and in each pocket >= 1 m deep (the corners of a rectangle round a
                      dais) the accents= feature, and from 1.5 m a short hedge scroll with two blooms.
                      (the Court's 8.2 x 7 m bed round a 3.4 m dais; the hub's 3.6 x 2.8 m beds: border and
                      flowers.) Below 0.3 m of depth only gravel is left.
    adapt=False always draws the full pattern with the widths given. The mode used is returned as "mode".
    centre / accents: ball|cone|spiral|tiered|urn|rose|cypress|palm features (accents at the pattern's
    niches). Returns {tris, centre, radius, outline, colliders (border boxes), circle (x, y, r: one collider
    for a round bed), features, hole, mode, band}."""
    P = _outline(outline)
    st0 = _Star(P)
    zf = _zf(z)
    z0 = zf(st0.cx, st0.cy)
    M = mats(palette)
    R = random.Random(seed * 7919 + 3)
    k = GKit()
    ox, oy = st0.cx, st0.cy
    n = max(3, min(8, int(lobes)))
    rin = min(st0.rout(i / 96 * TAU) for i in range(96))
    band = rin - border_w - hole
    mode = "full" if (not adapt or band >= 3.2) else ("compact" if band >= 1.6 else "frame")
    if mode != "full":
        border_w, border_h = min(border_w, 0.4), min(border_h, 0.5)
        inner_w, inner_h = min(inner_w, 0.3 if mode == "compact" else 0.4), min(inner_h, 0.4)
        if rin < 1.7 and hole <= 0:                         # a bed under 3.4 m: slimmer still
            border_w, border_h = min(border_w, 0.3), min(border_h, 0.4)
    if mode == "compact":
        rmid = hole + (rin - hole) * 0.55
        n = max(3, min(n, int(TAU * rmid / 2.6)))
    sec = TAU / n
    # gravel bed and border
    if gravel:
        k.add([(p[0] - ox, p[1] - oy, 0.025) for p in P], [list(range(len(P)))], M["gravel"])
    if mode == "frame":
        fts, border = _parterre_frame(k, M, R, P, lod, hole, border_w, border_h, inner_w, inner_h, n, rot, accents, accent_h, gravel, tufts)
        features = []
        if accents and lod < 2:
            kind, o = _ACCENT[accents]
            for fx, fy, _i in fts:
                oo = dict(o)
                if kind in ("topiary", "rose", "urn"):
                    oo["height"] = min(accent_h, 1.1)
                _sub(k, M, R, lod, kind, (fx - ox, fy - oy, 0.03), **oo)
                features.append((round(fx, 3), round(fy, 3), round(z0, 3)))
        if centre and hole <= 0:
            kind, o = _ACCENT[centre]
            oo = dict(o)
            oo["height"] = min(centre_h, max(1.0, rin * 1.2)) if kind != "cypress" else max(4.0, centre_h)
            _sub(k, M, R, lod, kind, (0, 0, 0.03), **oo)
        tris, _ = k.flush(ox, oy, z0, 0.0, 1.0, group)
        return {"kind": "parterre", "tris": tris, "centre": (round(ox, 3), round(oy, 3), round(z0, 3)), "radius": round(st0.rmean, 3),
                "outline": P, "colliders": _boxes(border, border_w, True), "circle": (round(ox, 3), round(oy, 3), round(st0.rmean, 3)),
                "features": features, "hole": hole, "height": border_h, "mode": mode, "band": round(band, 2),
                "uplight": {"pos": (round(ox, 3), round(oy, 3), round(z0 + 0.2, 3)), "aim": (round(ox, 3), round(oy, 3), round(z0 + 2, 3)),
                            "color": M["_p"]["uplight"]}}
    small = mode == "compact"
    stb = _Star(P, 0.0, border_w / 2)
    ths = stb.thetas((1.2, 1.2, 2.6)[lod])
    border = [stb.at(1.0, th) for th in ths]
    _hedge_run(k, [(x - ox, y - oy, 0.0) for x, y in border], border_h, border_w, R, M["hedge"], M["hedge_light"], True, "flat",
               0.03, lod, 1.4)
    st = _Star(P, hole, border_w + 0.35)
    bed = _Bed(k, M, R, st, lod, tufts)
    hedges, feats = [], []
    b0, b1, b2 = M["bloom0"], M["bloom1"], M["bloom2"]

    def curve(fu, fth, m=28, closed=True):
        hedges.append(([(fu(i / m), fth(i / m)) for i in range(m + (0 if closed else 1))], closed))

    def ring(u, m=None):
        m = m or max(8, int(TAU * (hole + (st.rmean - hole) * u) / (0.9, 1.4, 2.6)[lod]))
        hedges.append(([(u, rot + i / m * TAU) for i in range(m)], True))

    if hole > 0:
        ring(0.0)
    if pattern == "rings":
        nr = max(2, min(5, int(rings)))
        for j in range(1, nr):
            ring(j / nr)
        cols = (b0, b1, b2)
        for j in range(nr):
            bed.band(j / nr + 0.03, (j + 1) / nr - 0.03, 0.0, TAU, cols[j % 3], tuft_mat=cols[(j + 1) % 2])
        feats = [(1.0 - 0.5 / nr, rot + (i + 0.5) * sec) for i in range(n)]
    elif pattern == "knot":
        dl = 0.66 * sec
        bed.band(0.03, 0.97, 0.0, TAU, b1, lift=0.07, mound=0.04)
        for i in range(n):
            th0 = rot + i * sec
            curve(lambda t: 0.52 + 0.41 * math.cos(t * TAU), lambda t, th0=th0: th0 + dl * math.sin(t * TAU), (26, 14, 8)[lod])
            de = dl * 0.6
            ext = lambda th, th0=th0: 0.25 * math.sqrt(max(0.0, 1 - ((th - th0) / de) ** 2))   # noqa: E731
            bed.band(lambda th, e=ext: 0.52 - e(th), lambda th, e=ext: 0.52 + e(th), th0 - de, th0 + de, b0 if i % 2 == 0 else b2,
                     lift=0.11, mound=0.12, tuft_mat=b1)
            feats.append((0.86, th0 + sec / 2))
        if hole <= 0 and not small:
            ring(0.1, 10)
    elif pattern == "quatrefoil":
        fq = lambda th: 0.62 + 0.3 * math.cos(n * (th - rot))   # noqa: E731
        hedges.append(([(fq(rot + i / (n * 14) * TAU), rot + i / (n * 14) * TAU) for i in range(n * 14)], True))
        bed.band(0.03, 0.97, 0.0, TAU, b1, lift=0.07, mound=0.04)
        bed.band(0.04, lambda th: fq(th) - 0.07, 0.0, TAU, b0, lift=0.11, mound=0.1, tuft_mat=b1)
        feats = [(0.8, rot + (i + 0.5) * sec) for i in range(n)]
        for i in range(n):
            bed.spot(0.72, rot + (i + 0.5) * sec, 0.55, b2, 0.1)
        if hole <= 0 and not small:
            ring(0.14, 10)
    elif pattern == "cross":
        if not small:
            ring(0.14, 10)
        ring(0.58)
        for i in range(n):
            th = rot + i * sec
            hedges.append(([(0.14 + (0.97 - 0.14) * j / 6, th) for j in range(7)], False))
            bed.band(0.17, 0.55, th + 0.04, th + sec - 0.04, b0 if i % 2 == 0 else b1, tuft_mat=b1 if i % 2 == 0 else b0)
            bed.band(0.61, 0.95, th + 0.03, th + sec - 0.03, b1 if i % 2 == 0 else b0, tuft_mat=b0 if i % 2 == 0 else b1)
            feats.append((0.78, th + sec / 2))
    elif pattern == "petal":
        bed.band(0.03, 0.97, 0.0, TAU, b1, lift=0.07, mound=0.04)
        for i in range(n):
            th0 = rot + i * sec
            wv = 0.4 * sec
            curve(lambda t: 0.53 + 0.42 * math.cos(t * TAU),
                  lambda t, th0=th0: th0 + wv * math.sin(t * TAU) * (0.35 + 0.65 * abs(math.sin(t * TAU))), (22, 12, 8)[lod])
            de = wv * 0.55
            ext = lambda th, th0=th0: 0.3 * max(0.0, 1 - abs(th - th0) / de)   # noqa: E731
            bed.band(lambda th, e=ext: 0.53 - e(th), lambda th, e=ext: 0.53 + e(th), th0 - de, th0 + de, b0, lift=0.11, mound=0.1,
                     tuft_mat=b2)
            bed.spot(0.62, th0 + sec / 2, 0.45, b2, 0.1)
            feats.append((0.84, th0 + sec / 2))
        if hole <= 0 and not small:
            ring(0.1, 10)
    else:
        raise ValueError(f"parterre pattern {pattern!r}")
    for pts, closed in hedges:
        loc = [bed.loc(u, th) + (0.0,) for u, th in pts]
        _hedge_run(k, loc, inner_h, inner_w, R, M["hedge"], M["hedge_light"], closed, "round" if lod == 0 else "flat", 0.02, lod, 1.2)
    features = []
    if accents and lod < 2:
        kind, o = _ACCENT[accents]
        for u, th in feats:
            x, y = bed.loc(u, th)
            oo = dict(o)
            if kind in ("topiary", "rose", "urn"):
                oo["height"] = accent_h
            _sub(k, M, R, lod, kind, (x, y, 0.03), **oo)
            features.append((round(x + ox, 3), round(y + oy, 3), round(z0, 3)))
    if centre and hole <= 0:
        kind, o = _ACCENT[centre]
        oo = dict(o)
        oo["height"] = centre_h if kind != "cypress" else max(4.0, centre_h)
        _sub(k, M, R, lod, kind, (0, 0, 0.03), **oo)
    tris, _ = k.flush(ox, oy, z0, 0.0, 1.0, group)
    return {"kind": "parterre", "tris": tris, "centre": (round(ox, 3), round(oy, 3), round(z0, 3)), "radius": round(st0.rmean, 3),
            "outline": P, "colliders": _boxes(border, border_w, True), "circle": (round(ox, 3), round(oy, 3), round(st0.rmean, 3)),
            "features": features, "hole": hole, "height": border_h, "mode": mode, "band": round(band, 2),
            "uplight": {"pos": (round(ox, 3), round(oy, 3), round(z0 + 0.2, 3)), "aim": (round(ox, 3), round(oy, 3), round(z0 + 2, 3)),
                        "color": M["_p"]["uplight"]}}


def flowerbed(outline, edge="stone", edge_h=0.22, mound=0.3, shrubs=0, tufts=1.0, centre=None, centre_h=1.8, z=0.0, seed=1,
              palette="court", lod=0, group=None):
    """Mounded flower bed in drifts of the palette's three bloom colours, with a stone kerb, a low hedge
    edge or none. outline as parterre(). shrubs 0..12 leaf clumps, centre = accent feature. Returns
    {tris, centre, radius, outline}."""
    P = _outline(outline)
    st0 = _Star(P)
    z0 = _zf(z)(st0.cx, st0.cy)
    M = mats(palette)
    R = random.Random(seed * 7919 + 4)
    k = GKit()
    ox, oy = st0.cx, st0.cy
    ew = 0.0
    if edge:
        ew = 0.2 if edge == "stone" else 0.4
        se = _Star(P, 0.0, ew / 2)
        loop = [se.at(1.0, th) for th in se.thetas(1.2)]
        sm, tm = (M["stone"], M["stone"]) if edge == "stone" else (M["hedge"], M["hedge_light"])
        _hedge_run(k, [(x - ox, y - oy, 0.0) for x, y in loop], edge_h if edge == "stone" else max(edge_h, 0.35), ew, R, sm, tm, True,
                   "flat", 0.0 if edge == "stone" else 0.03, max(lod, 1) if edge == "stone" else lod, 1.4)
    st = _Star(P, 0.0, ew + 0.03)
    bed = _Bed(k, M, R, st, lod, tufts, budget=60)
    p1, p2 = R.uniform(0, TAU), R.uniform(0, TAU)
    f1 = lambda th: 0.4 + 0.1 * math.sin(3 * th + p1)    # noqa: E731
    f2 = lambda th: 0.74 + 0.07 * math.sin(4 * th + p2)  # noqa: E731
    zfun = lambda u: mound * (1 - u * u)                 # noqa: E731
    bed.band(0.0, f1, 0.0, TAU, M["bloom2"], lift=0.1, mound=0.05, tuft_mat=M["bloom0"], zfun=zfun)
    bed.band(f1, f2, 0.0, TAU, M["bloom0"], lift=0.1, mound=0.06, tuft_mat=M["bloom1"], zfun=zfun)
    bed.band(f2, 1.0, 0.0, TAU, M["bloom1"], lift=0.1, mound=0.05, tuft_mat=M["bloom2"], zfun=zfun)
    for i in range(int(shrubs) if lod < 2 else 0):
        th = (i + R.uniform(0, 1)) / max(1, shrubs) * TAU
        x, y = bed.loc(R.uniform(0.45, 0.8), th)
        r = R.uniform(0.28, 0.45)
        blob(k, (x, y, 0.2 + r * 0.6), (r, r, r * 0.85), S(M["leaf" if i % 2 else "leaf_dark"]), R, "i0", jitter=0.14, flat=0.8)
    if centre:
        kind, o = _ACCENT[centre]
        oo = dict(o)
        oo["height"] = centre_h if kind != "cypress" else max(4.0, centre_h)
        _sub(k, M, R, lod, kind, (0, 0, 0.08 + mound * 0.8), **oo)
    tris, _ = k.flush(ox, oy, z0, 0.0, 1.0, group)
    return {"kind": "flowerbed", "tris": tris, "centre": (round(ox, 3), round(oy, 3), round(z0, 3)), "radius": round(st0.rmean, 3),
            "outline": P, "height": edge_h + mound}


def _flowers(k, M, R, lod, c, rx, ry, h=0.3, n=7, trailing=False):
    """Loose dome of leaves and blooms for pots (kit-local)."""
    blob(k, (c[0], c[1], c[2] + h * 0.35), (rx, ry, h * 0.75), S(M["leaf"]), R, "i0" if lod < 2 else "o0", jitter=0.12, flat=0.5)
    if lod == 2:
        return
    pts = []
    for i in range(n if lod == 0 else n // 2):
        a = R.uniform(0, TAU)
        d = R.uniform(0.2, 0.95)
        pts.append((c[0] + math.cos(a) * rx * d, c[1] + math.sin(a) * ry * d, c[2] + h * (0.95 - 0.5 * d * d)))
    _blooms(k, M, R, pts, 0.07 + 0.05 * min(rx, ry), lod)
    if trailing and lod == 0:
        for i in range(4):
            a = R.uniform(0, TAU)
            p = (c[0] + math.cos(a) * rx * 1.02, c[1] + math.sin(a) * ry * 1.02, c[2] - 0.02)
            blob(k, (p[0], p[1], p[2] - 0.22), (0.13, 0.13, 0.32), S(M["leaf_dark"]), R, "o0", jitter=0.1, tilt=0.15)


def _planting(k, M, R, lod, planting, pos, room, tall=1.5):
    if not planting:
        return 0.0
    if planting in ("flowers", "trailing"):
        _flowers(k, M, R, lod, pos, room[0], room[1], 0.32, 8, trailing=planting == "trailing")
        return 0.4
    if planting == "rose":
        k.push(pos)
        DRAW["rose"](k, M, R, lod, form="bush", height=0.75, width=min(room) * 2.1, blooms=9)
        k.pop()
        return 0.75
    if planting == "flame":
        blob(k, (pos[0], pos[1], pos[2] + 0.22), (room[0] * 0.75, room[1] * 0.75, 0.32), M["flame"], R, "i0" if lod == 0 else "o0", jitter=0.2)
        blob(k, (pos[0], pos[1], pos[2] + 0.55), (room[0] * 0.4, room[1] * 0.4, 0.34), M["flame"], R, "o0", jitter=0.2)
        return 0.9
    kind, o = _ACCENT[planting]
    oo = dict(o)
    oo["height"] = tall if kind in ("topiary", "rose") else max(2.5, tall * 1.6)
    k.push(pos)
    DRAW[kind](k, M, R, lod, **oo)
    k.pop()
    return oo["height"]


@_kind
def _d_planter(k, M, R, lod, shape="box", width=1.3, depth=0.65, height=0.7, planting="flowers", material=None, plant_h=1.5):
    """Stone planter (box, trough = long box with feet, or round tub) with planting on top."""
    m = STATUE_MATS.get(material, material) if material else M["pot"]
    w, d, h = width, depth, height
    if shape == "round":
        seg = (10, 6, 4)[lod]
        loft(k, [(0, 0, 0, w * 0.4, w * 0.4), (0, 0, h * 0.12, w * 0.43, w * 0.43), (0, 0, h * 0.2, w * 0.38, w * 0.38),
                 (0, 0, h * 0.86, w * 0.48, w * 0.48), (0, 0, h * 0.9, w * 0.52, w * 0.52), (0, 0, h, w * 0.52, w * 0.52)], m, seg, caps=(False, False))
        k.disc((0, 0, h * 0.94), w * 0.47, M["soil"], seg=seg, normal="z+")
        room = (w * 0.42, w * 0.42)
        d = w
    else:
        k.box((0, 0, 0), (w, d, h * 0.14), m)
        k.box((0, 0, h * 0.14), (w * 0.92, d * 0.86, h * 0.68), m)
        k.box((0, 0, h * 0.82), (w * 1.04, d * 1.08, h * 0.18), m)
        if lod == 0:
            for sx in (-1, 1):   # raised panels front and back
                k.box((0, sx * (d * 0.43 + 0.01), h * 0.24), (w * 0.72, 0.03, h * 0.48), m)
        k.quad((-w * 0.46, -d * 0.44, h * 1.003), (w * 0.46, -d * 0.44, h * 1.003), (w * 0.46, d * 0.44, h * 1.003), (-w * 0.46, d * 0.44, h * 1.003), M["soil"])
        room = (w * 0.44, d * 0.46)
    top = h
    if planting in ("flowers", "rose", "trailing") and shape != "round" and w > 1.6 * d:
        nseg = max(1, int(round(w / max(d, 0.6))))
        for i in range(nseg):
            x = (i + 0.5) / nseg * w * 0.9 - w * 0.45
            _planting(k, M, R, lod, planting, (x, 0, h), (w * 0.45 / nseg * 1.15, room[1]), plant_h)
        ph = 0.4
    else:
        ph = _planting(k, M, R, lod, planting, (0, 0, h), room, plant_h)
    return dict(height=top + ph, r=max(w, d) / 2, footprint=(w, d), cr=max(w, d) * 0.5)


@_kind
def _d_urn(k, M, R, lod, height=1.5, width=None, pedestal=0.5, planting="flowers", handles=True, material=None, plant_h=1.2):
    """Classical garden urn on a pedestal: foot, stem, gadrooned bowl, flared lip; planted, or burning
    (planting="flame": an emissive brazier, returns the flame anchor for a light)."""
    m = STATUE_MATS.get(material, material) if material else M["pot"]
    h = height
    uh = h - pedestal
    w = width if width is not None else uh * 0.72
    seg = (10, 6, 4)[lod]
    if pedestal > 0.02:
        pw = w * 0.62
        k.box((0, 0, 0), (pw * 1.2, pw * 1.2, pedestal * 0.16), m)
        k.box((0, 0, pedestal * 0.16), (pw, pw, pedestal * 0.68), m)
        k.box((0, 0, pedestal * 0.84), (pw * 1.16, pw * 1.16, pedestal * 0.16), m)
    prof = ((0.0, 0.3), (0.06, 0.3), (0.1, 0.16), (0.2, 0.13), (0.27, 0.2), (0.34, 0.4), (0.52, 0.5), (0.72, 0.42), (0.82, 0.34),
            (0.93, 0.44), (1.0, 0.5)) if lod == 0 else ((0.0, 0.3), (0.12, 0.14), (0.25, 0.18), (0.52, 0.5), (0.82, 0.34), (1.0, 0.5))
    rings = [(0, 0, pedestal + uh * t, w * f, w * f, 0.07 if 0.3 < t < 0.75 else 0.0) for t, f in prof]
    loft(k, rings, S(m), seg, caps=(False, False), nfold=seg // 2 if lod == 0 else 0)
    k.disc((0, 0, pedestal + uh * 0.96), w * 0.44, M["soil"] if planting != "flame" else "iron", seg=seg, normal="z+")
    if handles and lod == 0:
        for sx in (-1, 1):
            limb(k, [(sx * w * 0.43, 0, pedestal + uh * 0.6), (sx * w * 0.66, 0, pedestal + uh * 0.74), (sx * w * 0.6, 0, pedestal + uh * 0.9),
                     (sx * w * 0.4, 0, pedestal + uh * 0.86)], w * 0.045, S(m), 4, caps=(False, False))
    top = (0, 0, pedestal + uh * 0.96)
    ph = _planting(k, M, R, lod, planting, top, (w * 0.42, w * 0.42), plant_h)
    anchors = {"rim": top}
    if planting == "flame":
        anchors["flame"] = (0, 0, h + 0.4)
    return dict(height=h + ph, r=w / 2, cr=max(0.35, w * 0.45), anchors=anchors)


# =========================================================================================== statues
def _frust(k, a, b, mat):
    """Four-sided moulding between rectangles a = (w, d, z) and b = (w, d, z)."""
    (w0, d0, z0), (w1, d1, z1) = a, b
    vs = [(-w0 / 2, -d0 / 2, z0), (w0 / 2, -d0 / 2, z0), (w0 / 2, d0 / 2, z0), (-w0 / 2, d0 / 2, z0),
          (-w1 / 2, -d1 / 2, z1), (w1 / 2, -d1 / 2, z1), (w1 / 2, d1 / 2, z1), (-w1 / 2, d1 / 2, z1)]
    k.add(vs, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], mat)


def _rock_base(k, M, R, w, d, h, lod, mat=None):
    m = mat or M["stone"]
    blob(k, (0, 0, h * 0.42), (w * 0.5, d * 0.5, h * 0.58), m, R, ("o2", "i0", "o0")[lod], jitter=0.14, flat=0.75, tilt=0.2)
    if lod < 2:
        for i in range(6 if lod == 0 else 2):
            a = R.uniform(0, TAU)
            r = R.uniform(0.28, 0.42)
            blob(k, (math.cos(a) * w * 0.42, math.sin(a) * d * 0.42, h * r * 0.6), (w * r, d * r, h * r * 1.1), m, R, "i0", jitter=0.2,
                 flat=0.6)


def _plinth(k, M, R, w, d, h, style, lod, plaque=True, mat=None):
    """Statue base from z = 0 to z = h. Returns anchors."""
    m = mat or M["stone"]
    out = {}
    if style == "rock":
        _rock_base(k, M, R, w * 1.3, d * 1.3, h, lod, m)
        return out
    if style == "square":
        k.box((0, 0, 0), (w * 1.24, d * 1.24, h * 0.12), m)
        _frust(k, (w * 1.24, d * 1.24, h * 0.12), (w, d, h * 0.18), m)
        k.box((0, 0, h * 0.18), (w, d, h * 0.66), m)
        _frust(k, (w, d, h * 0.84), (w * 1.16, d * 1.16, h * 0.9), m)
        k.box((0, 0, h * 0.9), (w * 1.16, d * 1.16, h * 0.1), m)
        if lod == 0:
            for sy in (-1, 1):
                k.box((0, sy * (d / 2 + 0.012), h * 0.27), (w * 0.74, 0.04, h * 0.48), m)
            for sx in (-1, 1):
                k.box((sx * (w / 2 + 0.012), 0, h * 0.27), (0.04, d * 0.74, h * 0.48), m)
        face_y = -d / 2 - 0.035
    else:
        sides = (14, 8, 6)[lod]
        r = w / 2
        if style == "column":
            k.box((0, 0, 0), (w * 1.08, w * 1.08, h * 0.08), m)
            loft(k, [(0, 0, h * 0.08, r * 0.96, r * 0.96), (0, 0, h * 0.12, r * 1.0, r * 1.0), (0, 0, h * 0.16, r * 0.8, r * 0.8)], S(m), sides,
                 caps=(False, False))
            loft(k, [(0, 0, h * 0.16, r * 0.76, r * 0.76, 0.03), (0, 0, h * 0.5, r * 0.74, r * 0.74, 0.03), (0, 0, h * 0.86, r * 0.66, r * 0.66, 0.03)],
                 m if lod == 0 else S(m), sides, caps=(False, False), nfold=sides // 2 if lod == 0 else 0)
            loft(k, [(0, 0, h * 0.86, r * 0.7, r * 0.7), (0, 0, h * 0.89, r * 0.78, r * 0.78), (0, 0, h * 0.94, r * 1.04, r * 1.04)], S(m), sides,
                 caps=(False, False))
            k.box((0, 0, h * 0.94), (w * 1.12, w * 1.12, h * 0.06), m)
        else:
            loft(k, [(0, 0, 0, r * 1.25, r * 1.25), (0, 0, h * 0.1, r * 1.25, r * 1.25)], S(m), sides, caps=(False, False))
            loft(k, [(0, 0, h * 0.1, r * 1.25, r * 1.25), (0, 0, h * 0.14, r * 1.07, r * 1.07), (0, 0, h * 0.18, r, r)], m, sides, caps=(False, False))
            loft(k, [(0, 0, h * 0.18, r, r), (0, 0, h * 0.84, r, r)], S(m), sides, caps=(False, False))
            loft(k, [(0, 0, h * 0.84, r, r), (0, 0, h * 0.88, r * 1.1, r * 1.1), (0, 0, h * 0.92, r * 1.18, r * 1.18)], m, sides, caps=(False, False))
            loft(k, [(0, 0, h * 0.92, r * 1.18, r * 1.18), (0, 0, h, r * 1.18, r * 1.18)], m, sides, caps=(False, True))
        face_y = -(r * (0.78 if style == "column" else 1.0)) - 0.03
    if plaque:
        if lod == 0:
            k.box((0, face_y, h * 0.42), (min(w * 0.5, 1.2), 0.03, h * 0.16), "gold")
        out["plaque"] = (0, face_y - 0.03, h * 0.5)
    return out


def _stat(M, height, plinth_h, plinth_w, plinth_d, plinth, frac, wfrac):
    ph = plinth_h if plinth_h is not None else height * frac
    H = height - ph
    pw = plinth_w if plinth_w is not None else max(0.6, H * wfrac)
    pd = plinth_d if plinth_d is not None else pw
    return ph, H, pw, pd


def _stat_info(k, M, R, lod, H, ph, pw, pd, plinth, plaque, top, anchors, stone=None):
    anchors.update(_plinth(k, M, R, pw, pd, ph, plinth, lod, plaque, stone))
    half = max(pw, pd) * 0.62
    anchors["top"] = (0, 0, top)
    return dict(height=top, r=half * 1.15, footprint=(pw * 1.24, pd * 1.24), cr=half * (1.42 if plinth == "square" else 1.05),
                anchors=anchors, up=((0, -(pd * 0.62 + 0.45 * (ph + H)), 0.12), (0, 0, ph + H * 0.62)),
                ups=[(-pw * 0.62 - 0.3 * (ph + H), -(pd * 0.62 + 0.3 * (ph + H)), 0.12), (pw * 0.62 + 0.3 * (ph + H), -(pd * 0.62 + 0.3 * (ph + H)), 0.12)])


def _sc(H, z0=0.0):
    return lambda p: (p[0] * H, p[1] * H, p[2] * H + z0)


def _arm(k, sc, H, sh, el, wr, mat, s, R, r=(0.042, 0.035, 0.027), hand=0.03, joint=0.0):
    limb(k, [sc(sh), sc(el), sc(wr)], [v * H for v in r], S(mat), s, caps=(True, True))
    if joint:
        blob(k, sc(el), joint * H, S(mat), R, "o1" if s >= 8 else "o0", jitter=0.0, tilt=0.0, yaw=0.3)
    if hand:
        blob(k, sc(wr), hand * H, S(mat), R, "o1" if s >= 8 else "o0", jitter=0.0, tilt=0.0, yaw=0.2)


def faceted(k, verts, faces, mat, centre):
    """Flat faces wound so that each looks away from `centre` (visors, beaks, small wedges)."""
    C = V(centre)
    P = [V(v) for v in verts]
    out = []
    for f in faces:
        n = (P[f[1]] - P[f[0]]).cross(P[f[2]] - P[f[0]])
        q = sum((P[i] for i in f), V((0, 0, 0))) / len(f)
        out.append(list(f) if n.dot(q - C) >= 0 else list(reversed(f)))
    k.add(P, out, mat)


def _head(k, sc, H, c, mat, R, s, rr=(0.052, 0.06, 0.066), nose=True):
    """A statue's head, looking along local -Y: an egg that narrows to a chin set forward of the neck, a
    brow line, a nose and (close up) a hint of mouth, so that it reads as a face at eye level and not as a
    ball. c = centre (figure units), rr = half width, half depth, half height. s = the figure's side count
    (>= 8 full, >= 6 mid, else far)."""
    x, y, z = sc(c)
    rx, ry, rz = (v * H for v in rr)
    if s < 6:
        blob(k, (x, y, z), (rx, ry, rz), S(mat), R, "o0", jitter=0.0, tilt=0.0, yaw=0.0)
        return
    full = s >= 8
    # (height, width, depth, forward shift) in half-sizes, chin to crown
    prof = ((-1.0, 0.3, 0.3, 0.3), (-0.72, 0.62, 0.64, 0.2), (-0.3, 0.87, 0.89, 0.06), (0.2, 0.98, 1.0, -0.01), (0.72, 0.76, 0.8, -0.06),
            (1.0, 0.0, 0.0, -0.05)) if full else \
           ((-1.0, 0.32, 0.32, 0.28), (-0.4, 0.84, 0.86, 0.08), (0.4, 0.94, 0.98, -0.03), (1.0, 0.0, 0.0, -0.05))
    loft(k, [(x, y - ry * f, z + rz * t, rx * a, ry * b) for t, a, b, f in prof], S(mat), 8 if full else 5, caps=(False, False))
    if not nose:
        return
    fy = y - ry                                             # the face plane
    nz = z - rz * 0.12
    if full:
        faceted(k, [(x - rx * 0.2, fy + ry * 0.1, nz - rz * 0.2), (x + rx * 0.2, fy + ry * 0.1, nz - rz * 0.2), (x, fy - ry * 0.26, nz - rz * 0.22),
                    (x, fy + ry * 0.04, nz + rz * 0.36)], [[0, 2, 3], [2, 1, 3], [1, 2, 0]], mat, (x, y, z))
        for sx in (-1, 1):                                  # brow: a short ridge over each eye, meeting over the nose
            faceted(k, [(x, fy + ry * 0.02, nz + rz * 0.34), (x + sx * rx * 0.62, fy + ry * 0.22, nz + rz * 0.4), (x + sx * rx * 0.5, fy + ry * 0.2, nz + rz * 0.2),
                        (x + sx * rx * 0.3, fy - ry * 0.06, nz + rz * 0.42)], [[0, 1, 3], [0, 3, 2], [3, 1, 2]], mat, (x, y, z))
    else:
        faceted(k, [(x - rx * 0.24, fy + ry * 0.14, nz - rz * 0.2), (x + rx * 0.24, fy + ry * 0.14, nz - rz * 0.2), (x, fy - ry * 0.24, nz - rz * 0.2),
                    (x, fy + ry * 0.06, nz + rz * 0.4)], [[0, 2, 3], [2, 1, 3], [1, 2, 0]], mat, (x, y, z))


def _hair(k, sc, H, parts, mat, R, lod, n1=1):
    """Hair as a few smooth masses (cap, knot, fall): parts = ((centre), (rx, ry, rz)) in figure units; lod 1
    keeps the first n1."""
    if lod == 2:
        return
    for c, r in parts[: len(parts) if lod == 0 else n1]:
        r3 = (r, r, r) if isinstance(r, (int, float)) else r
        blob(k, sc(c), tuple(v * H for v in r3), S(mat), R, "i0", jitter=0.0, tilt=0.0, yaw=0.0)


def _wing(k, H, z0, sx, root, a, b, a1, a2, nf, flen, mat, R, lod, sweep=0.05, width=1.3):
    """Feathered wing: a two-part bone rising from the back (angles a1, a2 from horizontal), long feathers
    fanning from hanging (root) to along the tip, a shorter covert row in front. sx = +-1 side."""
    r0 = V((root[0] * H, root[1] * H, root[2] * H + z0))
    p1 = r0 + V((sx * math.cos(a1) * a, sweep * 0.4, math.sin(a1) * a)) * H
    p2 = p1 + V((sx * math.cos(a2) * b, sweep * 0.6, math.sin(a2) * b)) * H
    limb(k, [r0, p1, p2], [0.03 * H, 0.024 * H, 0.008 * H], S(mat), (5, 4, 3)[lod], caps=(True, True))
    fa = a / (a + b)

    def bone(s):
        return r0.lerp(p1, s / fa) if s < fa else p1.lerp(p2, (s - fa) / (1 - fa))

    def feather(s, lf):
        phi = -1.66 + (a2 - 0.2 + 1.66) * s ** 1.15
        return V((sx * math.cos(phi), 0, math.sin(phi))), flen * H * (0.6 + 0.5 * s ** 0.7) * lf

    layers = [(nf if lod < 2 else max(3, nf // 2), 1.0, 0.0)]
    if lod == 0:
        layers.append((max(4, nf - 2), 0.52, -0.018))
    for n, lf, dy in layers:      # one continuous surface per layer, scalloped along the trailing edge
        B, Mi, N, T = [], [], [], []
        for j in range(n + 1):
            s = j / n
            p = bone(s) + V((0, dy * H, 0))
            d, L = feather(s, lf)
            back = V((0, sweep * H * 0.6 * s, 0))
            B.append(p)
            Mi.append(p + d * L * 0.55 + back * 0.5)
            N.append(p + d * L * (0.9 + R.uniform(-0.015, 0.015)) + back * 0.85)
        for i in range(n):
            s = (i + 0.5) / n
            d, L = feather(s, lf)
            T.append(bone(s) + V((0, dy * H, 0)) + d * L + V((0, sweep * H * 0.6 * s, 0)))
        vs = B + Mi + N + T
        o1, o2, o3 = n + 1, 2 * (n + 1), 3 * (n + 1)
        fs = []
        for i in range(n):
            fs += [[i, i + 1, o1 + i + 1, o1 + i], [o1 + i, o1 + i + 1, o2 + i + 1, o2 + i], [o2 + i, o2 + i + 1, o3 + i]]
        k.add(vs, fs, S(mat))
        k.add([v + V((0, 0.012 * H, 0)) for v in vs], [f[::-1] for f in fs], S(mat))
    return p2


@_kind
def _d_knight(k, M, R, lod, height=5.0, plinth_h=None, plinth_w=None, plinth_d=None, plinth="square", material=None,
              shield=False, cape=True, plume=True, plaque=True):
    """Marble knight in full plate standing guard: great helm with a plume, pauldrons, fauld, cape, both
    gauntlets on the pommel of a greatsword whose point rests on the plinth (shield=True: the left hand holds
    a kite shield at his side instead)."""
    ph, H, pw, pd = _stat(M, height, plinth_h, plinth_w, plinth_d, plinth, 0.28, 0.42)
    if plume:
        H /= 1.06                      # the stated height is to the top of the plume
        pw = plinth_w if plinth_w is not None else max(0.6, H * 0.42)
        pd = plinth_d if plinth_d is not None else pw
    mat = _smat(M, material)
    sm = S(mat)
    s = (10, 6, 4)[lod]
    sc = _sc(H, ph)
    # legs
    for sx in (-1, 1):
        limb(k, [sc((sx * 0.05, 0, 0.5)), sc((sx * 0.062, -0.008, 0.39)), sc((sx * 0.072, -0.014, 0.27)), sc((sx * 0.08, 0.004, 0.17)),
                 sc((sx * 0.085, 0.0, 0.045))], [v * H for v in (0.064, 0.06, 0.046, 0.047, 0.036)], sm, s, caps=(False, True))
        limb(k, [sc((sx * 0.085, 0.04, 0.03)), sc((sx * 0.09, -0.04, 0.032)), sc((sx * 0.1, -0.125, 0.012))], [0.036 * H, 0.04 * H, 0.0], sm,
             max(4, s - 2), caps=(True, False), ell=0.7, ell_axis=(1, 0, 0))
        if lod < 2:
            blob(k, sc((sx * 0.072, -0.03, 0.275)), (0.04 * H, 0.035 * H, 0.045 * H), sm, R, "o1" if lod == 0 else "o0", jitter=0.0, tilt=0.0, yaw=0.0)
    # fauld (skirt of plates), torso, gorget
    loft(k, [(0, 0, ph + 0.43 * H, 0.13 * H, 0.105 * H, 0.05), (0, 0, ph + 0.52 * H, 0.112 * H, 0.088 * H, 0.03), (0, 0, ph + 0.6 * H, 0.086 * H, 0.068 * H, 0.0)],
         sm, s, caps=(True, False), nfold=s // 2)
    tor = [(0, 0, 0.58, 0.084, 0.066), (0, 0, 0.615, 0.08, 0.063), (0, -0.005, 0.68, 0.104, 0.08), (0, -0.012, 0.745, 0.126, 0.092),
           (0, -0.006, 0.8, 0.122, 0.078), (0, 0, 0.835, 0.07, 0.056), (0, 0, 0.86, 0.05, 0.05)]
    loft(k, [(c[0] * H, c[1] * H, ph + c[2] * H, c[3] * H, c[4] * H) for c in tor], sm, s, caps=(False, True))
    if lod == 0:
        loft(k, [(0, 0, ph + 0.596 * H, 0.09 * H, 0.072 * H), (0, 0, ph + 0.622 * H, 0.09 * H, 0.072 * H)], mat, s, caps=(True, True))
        loft(k, [(0, 0, ph + 0.835 * H, 0.082 * H, 0.07 * H), (0, 0, ph + 0.862 * H, 0.06 * H, 0.06 * H)], mat, s, caps=(True, True))
    # helm: an armet with a pointed visor, an eye slit, a comb and a swept plume
    helm = [(0.85, 0.06, 0.062), (0.864, 0.052, 0.056), (0.884, 0.064, 0.07), (0.914, 0.069, 0.077), (0.948, 0.066, 0.074),
            (0.974, 0.053, 0.06), (0.992, 0.029, 0.033), (1.0, 0.0, 0.0)]
    if lod:
        helm = [(0.85, 0.058, 0.06), (0.884, 0.064, 0.07), (0.93, 0.068, 0.076), (0.975, 0.05, 0.056), (1.0, 0.0, 0.0)]
    if lod == 2:
        helm = [(0.85, 0.058, 0.06), (0.9, 0.067, 0.074), (0.955, 0.062, 0.07), (1.0, 0.0, 0.0)]
    loft(k, [(0, 0, ph + zz * H, a_ * H, b_ * H) for zz, a_, b_ in helm], sm, s, caps=(False, False))
    vz = ((-0.07, -0.026, 0.934), (0.07, -0.026, 0.934), (-0.068, -0.03, 0.872), (0.068, -0.03, 0.872), (0.0, -0.082, 0.946), (0.0, -0.128, 0.902),
          (0.0, -0.08, 0.86))
    faceted(k, [sc(p) for p in vz], [[0, 4, 5], [4, 1, 5], [0, 5, 2], [5, 1, 3], [2, 5, 6], [5, 3, 6]], mat, sc((0, 0, 0.9)))
    for sx in ((-1, 1) if lod < 2 else ()):                 # the eye slit: a dark slot on each upper face of the visor
        A_, T_, P_ = V(vz[0 if sx < 0 else 1]), V(vz[4]), V(vz[5])
        mid = T_.lerp(P_, 0.5)
        n_ = (T_ - A_).cross(P_ - A_)
        n_ = n_.normalized() * (0.003 if n_.y < 0 else -0.003)
        d_ = (T_ - P_).normalized() * 0.0065
        a1, a2 = A_.lerp(mid, 0.2) + n_, A_.lerp(mid, 0.94) + n_
        faceted(k, [sc(a1 + d_), sc(a2 + d_ * 0.8), sc(a2 - d_ * 0.8), sc(a1 - d_)], [[0, 1, 2, 3]], "iron", sc((0, 0, 0.9)))
    if lod == 0:
        k.push(sc((0, 0.004, 0.0)))                         # comb along the crown
        k.slab([(-0.006 * H, 0.94 * H), (0.006 * H, 0.94 * H), (0.006 * H, 1.004 * H), (-0.006 * H, 1.004 * H)], -0.07 * H, 0.066 * H, mat)
        k.pop()
    top = ph + H
    if plume and lod < 2:                                   # a feather plume rising from the crown and sweeping back
        pl = ((0.0, 0.01, 0.985), (0.0, 0.012, 1.03), (0.0, 0.05, 1.058), (0.0, 0.11, 1.045), (0.0, 0.16, 0.99), (0.0, 0.18, 0.92))
        pr = (0.012, 0.026, 0.04, 0.042, 0.03, 0.0)
        if lod:
            pl, pr = pl[::2] + pl[-1:], (0.014, 0.04, 0.034, 0.0)
        limb(k, [sc(p_) for p_ in pl], [v * H for v in pr], sm, (6, 4)[lod], caps=(True, False), ell=0.55, ell_axis=(0, 0, 1) if lod else None)
        top = ph + 1.06 * H
    # arms, pauldrons, gauntlets
    hands = []
    for sx in (-1, 1):
        if shield and sx == 1:
            el, wr = (0.2, -0.01, 0.655), (0.215, -0.075, 0.535)
        else:
            el, wr = (sx * 0.205, -0.035, 0.66), (sx * 0.026, -0.158, 0.64)
        _arm(k, sc, H, (sx * 0.14, 0, 0.795), el, wr, mat, s, R, r=(0.046, 0.04, 0.032), hand=0.036, joint=0.044 if lod < 2 else 0.0)
        hands.append(wr)
        blob(k, sc((sx * 0.152, 0, 0.812)), (0.074 * H, 0.068 * H, 0.056 * H), sm, R, ("o1", "i0", "o0")[lod], jitter=0.0, tilt=0.0, yaw=0.0)
        if lod == 0:
            limb(k, [sc((wr[0] + (el[0] - wr[0]) * 0.28, wr[1] + (el[1] - wr[1]) * 0.28, wr[2] + (el[2] - wr[2]) * 0.28)), sc(wr)],
                 [0.048 * H, 0.034 * H], sm, s, caps=(True, False))
    # sword
    sy = -0.168
    if lod < 2:
        blob(k, sc((0, sy, 0.668)), 0.024 * H, sm, R, "o1" if lod == 0 else "o0", jitter=0.0, tilt=0.0, yaw=0.0)
    limb(k, [sc((0, sy, 0.655)), sc((0, sy, 0.575))], 0.013 * H, sm, max(4, s - 4), caps=(False, False))
    k.box(sc((0, sy, 0.557)), (0.21 * H, 0.028 * H, 0.022 * H), mat)
    limb(k, [sc((0, sy, 0.565)), sc((0, sy, 0.09)), sc((0, sy, 0.002))], [0.026 * H, 0.021 * H, 0.0], mat, 4, caps=(True, False), ell=0.26,
         ell_axis=(1, 0, 0))
    if cape and lod < 2:
        nc, nr = (6, 5) if lod == 0 else (3, 3)
        vs = []
        for i in range(nr + 1):
            v = i / nr
            for j in range(nc + 1):
                u = j / nc * 2 - 1
                vs.append(sc((u * (0.135 + 0.075 * v), 0.068 + 0.1 * v - 0.035 * u * u * (1 - 0.5 * v) + 0.02 * v * math.cos(u * 7.5 + 1.0), 0.835 - 0.76 * v)))
        fs = [[i * (nc + 1) + j, i * (nc + 1) + j + 1, (i + 1) * (nc + 1) + j + 1, (i + 1) * (nc + 1) + j] for i in range(nr) for j in range(nc)]
        k.add(vs, fs, sm)                                   # outside (faces +Y)
        k.add([(p[0], p[1] - 0.012 * H, p[2]) for p in vs], [f[::-1] for f in fs], sm)
    if shield:
        w, hh = 0.2 * H, 0.46 * H
        k.push(sc((0.225, -0.085, 0.0)), yaw=0.5)
        out = [(-w / 2, hh), (-w / 2, hh * 0.55), (-w * 0.3, hh * 0.25), (0, 0), (w * 0.3, hh * 0.25), (w / 2, hh * 0.55), (w / 2, hh)]
        k.slab(out, -0.03 * H, 0.0, mat)
        if lod == 0:
            k.box((0, -0.04 * H, hh * 0.3), (0.03 * H, 0.012 * H, hh * 0.6), mat)
            k.box((0, -0.04 * H, hh * 0.66), (w * 0.7, 0.012 * H, 0.03 * H), mat)
        k.pop()
    anchors = {"sword_tip": (0, sy * H, ph), "hands": sc(hands[0])}
    return _stat_info(k, M, R, lod, H, ph, pw, pd, plinth, plaque, top, anchors)


def _robe(k, H, z0, rings, mat, s, nfold=7, phase=0.4):
    loft(k, [(c[0] * H, c[1] * H, z0 + c[2] * H, c[3] * H, c[4] * H, c[5] if len(c) > 5 else 0.0) for c in rings], S(mat), s, caps=(True, False),
         nfold=nfold, phase=phase)


def _torso(k, H, z0, rings, mat, s):
    loft(k, [(c[0] * H, c[1] * H, z0 + c[2] * H, c[3] * H, c[4] * H) for c in rings], S(mat), s, caps=(False, True))


@_kind
def _d_angel(k, M, R, lod, height=4.0, plinth_h=None, plinth_w=None, plinth_d=None, plinth="round", material=None,
             holds="trumpet", wing_raise=0.85, wing_span=1.0, plaque=True):
    """Gilt angel in a long pleated robe, wings raised, sounding a long trumpet (or lifting a lantern, or
    hands joined)."""
    ph, H, pw, pd = _stat(M, height, plinth_h, plinth_w, plinth_d, plinth, 0.25, 0.36)
    mat = _smat(M, material, "metal")
    sm = S(mat)
    s = (12, 6, 4)[lod]
    sc = _sc(H, ph)
    _robe(k, H, ph, [(0, 0.012, 0.0, 0.132, 0.112, 0.16), (0, 0.014, 0.2, 0.112, 0.096, 0.13), (0, 0.008, 0.4, 0.093, 0.079, 0.08),
                     (0, 0, 0.55, 0.078, 0.062, 0.03), (0, 0, 0.615, 0.069, 0.055, 0.0)], mat, s, nfold=max(2, s // 2))
    _torso(k, H, ph, [(0, 0, 0.6, 0.07, 0.056), (0, -0.004, 0.68, 0.084, 0.066), (0, -0.008, 0.745, 0.097, 0.072), (0, -0.003, 0.8, 0.094, 0.06),
                      (0, 0, 0.835, 0.045, 0.042), (0, 0, 0.868, 0.033, 0.036)], mat, s)
    if lod == 0:
        loft(k, [(0, 0, ph + 0.606 * H, 0.076 * H, 0.062 * H), (0, 0, ph + 0.632 * H, 0.074 * H, 0.06 * H)], mat, s, caps=(True, True))
    _head(k, sc, H, (0, -0.006, 0.925), mat, R, s)
    _hair(k, sc, H, (((0, 0.022, 0.948), (0.059, 0.058, 0.05)), ((0, 0.075, 0.957), 0.03), ((0, 0.05, 0.89), (0.05, 0.034, 0.05))), mat, R, lod, 1)
    anchors = {}
    if holds == "trumpet":
        _arm(k, sc, H, (-0.105, 0, 0.8), (-0.2, -0.07, 0.79), (-0.07, -0.19, 0.9), mat, max(4, s // 2 + 1), R, r=(0.036, 0.038, 0.024))
        _arm(k, sc, H, (0.105, 0, 0.8), (0.18, -0.01, 0.68), (0.2, -0.08, 0.57), mat, max(4, s // 2 + 1), R, r=(0.036, 0.038, 0.024))
        horn = [(0.0, -0.066, 0.916), (-0.03, -0.3, 0.955), (-0.055, -0.5, 0.99), (-0.062, -0.575, 1.003), (-0.066, -0.61, 1.01)]
        limb(k, [sc(p) for p in horn], [v * H for v in (0.008, 0.011, 0.02, 0.042, 0.075)], sm, (8, 5, 4)[lod], caps=(True, True))
        anchors["bell"] = sc(horn[-1])
    elif holds == "lantern":
        _arm(k, sc, H, (-0.105, 0, 0.8), (-0.21, -0.04, 0.9), (-0.26, -0.09, 1.05), mat, max(4, s // 2 + 1), R, r=(0.036, 0.038, 0.024))
        _arm(k, sc, H, (0.105, 0, 0.8), (0.15, -0.05, 0.68), (0.03, -0.1, 0.74), mat, max(4, s // 2 + 1), R, r=(0.036, 0.038, 0.024))
        anchors["lantern"] = _lantern(k, M, sc((-0.26, -0.09, 1.04)), 0.085 * H, None, hang=0.05 * H)
    else:
        for sx in (-1, 1):
            _arm(k, sc, H, (sx * 0.105, 0, 0.8), (sx * 0.145, -0.035, 0.675), (sx * 0.014, -0.115, 0.76), mat, max(4, s // 2 + 1), R,
                 r=(0.036, 0.038, 0.024))
    a1 = math.radians(15 + 50 * wing_raise)
    a2 = math.radians(-12 + 92 * wing_raise)
    tip_z = ph + H
    for sx in (-1, 1):
        tip = _wing(k, H, ph, sx, (sx * 0.035, 0.07, 0.775), 0.24 * wing_span, 0.32 * wing_span, a1, a2, (12, 7, 5)[lod], 0.32 * wing_span, mat, R, lod)
        tip_z = max(tip_z, tip.z + 0.25 * H * wing_span * math.sin(max(0.0, a2 - 0.25)))
    return _stat_info(k, M, R, lod, H, ph, pw, pd, plinth, plaque, tip_z, anchors)


@_kind
def _d_nymph(k, M, R, lod, height=3.2, plinth_h=None, plinth_w=None, plinth_d=None, plinth="round", material=None, pour=True,
             plaque=True):
    """Draped nymph in contrapposto carrying an amphora on her shoulder, tipped to pour (spout anchor for a
    water jet)."""
    ph, H, pw, pd = _stat(M, height, plinth_h, plinth_w, plinth_d, plinth, 0.22, 0.4)
    mat = _smat(M, material)
    sm = S(mat)
    s = (14, 6, 4)[lod]
    sc = _sc(H, ph)
    _robe(k, H, ph, [(0, 0, 0.0, 0.125, 0.105, 0.17), (0.004, 0, 0.12, 0.108, 0.092, 0.15), (0.008, 0, 0.26, 0.094, 0.08, 0.12),
                     (0.014, 0, 0.42, 0.09, 0.073, 0.07), (0.018, 0, 0.5, 0.092, 0.072, 0.03), (0.018, 0, 0.545, 0.086, 0.068, 0.0)], mat, s,
          nfold=max(2, s // 2), phase=1.1)
    _torso(k, H, ph, [(0.018, 0, 0.53, 0.087, 0.069), (0.012, 0, 0.6, 0.064, 0.051), (0.002, -0.004, 0.68, 0.074, 0.06), (-0.004, -0.01, 0.745, 0.084, 0.068),
                      (-0.008, -0.004, 0.795, 0.08, 0.054), (-0.009, 0, 0.83, 0.036, 0.036), (-0.01, 0, 0.868, 0.029, 0.031)], mat, s)
    if lod == 0:      # girdle and a stole falling from the shoulder across the hip
        loft(k, [(0.012 * H, 0, ph + 0.592 * H, 0.07 * H, 0.057 * H), (0.012 * H, 0, ph + 0.616 * H, 0.068 * H, 0.055 * H)], mat, s, caps=(True, True))
        limb(k, [sc((-0.07, -0.02, 0.8)), sc((-0.02, -0.07, 0.7)), sc((0.05, -0.068, 0.6)), sc((0.1, -0.03, 0.5)), sc((0.115, 0.0, 0.3))],
             [v * H for v in (0.018, 0.024, 0.026, 0.03, 0.02)], sm, 5, caps=(True, True), ell=0.45, ell_axis=(0, 1, 0))
    _head(k, sc, H, (-0.016, -0.01, 0.925), mat, R, s)
    _hair(k, sc, H, (((-0.015, 0.016, 0.95), (0.057, 0.058, 0.048)), ((-0.013, 0.082, 0.94), 0.034), ((-0.014, 0.05, 0.89), (0.044, 0.03, 0.04))),
          mat, R, lod, 1)
    sa = max(4, s // 2 + 1)
    _arm(k, sc, H, (0.078, 0, 0.795), (0.19, -0.02, 0.775), (0.16, -0.04, 0.895), mat, sa, R, r=(0.03, 0.026, 0.02), hand=0.024)
    _arm(k, sc, H, (-0.092, 0, 0.795), (-0.125, -0.005, 0.665), (-0.105, -0.06, 0.55), mat, sa, R, r=(0.03, 0.026, 0.02), hand=0.024)
    for sx in (-1, 1):     # toes under the hem
        blob(k, sc((sx * 0.045 + 0.01, -0.1, 0.012)), (0.026 * H, 0.04 * H, 0.016 * H), sm, R, "o0", jitter=0.0, tilt=0.0, yaw=0.0)
    a = V((0.135, 0.09, 0.855)) if pour else V((0.13, 0.03, 0.84))
    b = V((0.115, -0.13, 0.905)) if pour else V((0.13, 0.0, 1.04))
    prof = ((0.0, 0.014), (0.08, 0.034), (0.36, 0.058), (0.62, 0.05), (0.82, 0.022), (0.93, 0.022), (1.0, 0.036))
    limb(k, [sc(a.lerp(b, t)) for t, _ in prof], [r * H for _, r in prof], sm, (8, 5, 4)[lod], caps=(True, True))
    if lod == 0:
        ax = (b - a).normalized()
        sd = ax.cross(V((0, 0, 1))).normalized()
        for sg in (-1, 1):
            limb(k, [sc(a.lerp(b, 0.62) + sd * sg * 0.045), sc(a.lerp(b, 0.75) + sd * sg * 0.075), sc(a.lerp(b, 0.9) + sd * sg * 0.022)], 0.008 * H, sm, 4,
                 caps=(False, False))
    return _stat_info(k, M, R, lod, H, ph, pw, pd, plinth, plaque, ph + (1.0 if pour else 1.05) * H, {"spout": sc(b), "spout_dir": sc(b + (b - a) * 0.5)})


@_kind
def _d_jester(k, M, R, lod, height=3.2, plinth_h=None, plinth_w=None, plinth_d=None, plinth="round", material=None, lantern=False,
              plaque=True):
    """Capering jester: three-horned cap with gilt bells, ruff, dagged tunic, one leg kicked across, a
    marotte held high (lantern=True hangs a lantern from the other hand)."""
    ph, H, pw, pd = _stat(M, height, plinth_h, plinth_w, plinth_d, plinth, 0.24, 0.4)
    mat = _smat(M, material, "metal")
    sm = S(mat)
    s = (12, 6, 4)[lod]
    sc = _sc(H, ph)
    bell = "gold" if mat != "gold" else "bulb"
    # standing leg (+X), kicked leg (-X)
    limb(k, [sc((0.05, 0, 0.5)), sc((0.055, -0.01, 0.27)), sc((0.05, 0, 0.045))], [0.058 * H, 0.042 * H, 0.03 * H], sm, s, caps=(False, True))
    limb(k, [sc((-0.05, 0, 0.5)), sc((-0.13, -0.15, 0.4)), sc((-0.035, -0.21, 0.24))], [0.058 * H, 0.044 * H, 0.03 * H], sm, s, caps=(False, True))
    for heel, mid, toe, tipp in (((0.05, 0.03, 0.03), (0.055, -0.09, 0.025), (0.06, -0.15, 0.05), (0.06, -0.15, 0.095)),
                                 ((-0.035, -0.2, 0.215), (-0.0, -0.27, 0.17), (0.02, -0.31, 0.19), (0.02, -0.305, 0.235))):
        limb(k, [sc(heel), sc(mid), sc(toe), sc(tipp)], [0.032 * H, 0.03 * H, 0.016 * H, 0.0], sm, max(4, s - 4), caps=(True, False))
        if lod < 2:
            blob(k, sc(tipp), 0.016 * H, bell, R, "o0", jitter=0.0)
    loft(k, [(0.01 * H, 0, ph + 0.42 * H, 0.125 * H, 0.1 * H, 0.22), (0.01 * H, 0, ph + 0.5 * H, 0.098 * H, 0.078 * H, 0.08),
             (0.012 * H, 0, ph + 0.6 * H, 0.072 * H, 0.058 * H, 0.0)], sm, max(6, s), caps=(True, False), nfold=max(3, s // 2), phase=0.5)
    _torso(k, H, ph, [(0.012, 0, 0.58, 0.072, 0.058), (0.014, -0.004, 0.68, 0.086, 0.066), (0.018, -0.008, 0.745, 0.098, 0.072),
                      (0.02, -0.003, 0.8, 0.094, 0.06), (0.02, 0, 0.84, 0.04, 0.04)], mat, s)
    loft(k, [(0.02 * H, 0, ph + 0.838 * H, 0.105 * H, 0.1 * H, 0.26), (0.02 * H, 0, ph + 0.868 * H, 0.04 * H, 0.04 * H, 0.0)], sm, max(6, s), caps=(True, True),
         nfold=max(3, s // 2))
    _head(k, sc, H, (0.022, -0.01, 0.925), mat, R, s)
    horns = [((-0.02, 0, 0.965), (-0.11, 0.0, 1.03), (-0.2, -0.01, 1.0), (-0.24, -0.02, 0.93)),
             ((0.06, 0, 0.965), (0.14, 0.01, 1.04), (0.23, 0.0, 1.03), (0.28, -0.02, 0.97)),
             ((0.022, 0.02, 0.975), (0.03, 0.09, 1.07), (0.02, 0.17, 1.075), (0.0, 0.2, 1.01))]
    blob(k, sc((0.022, 0.0, 0.96)), (0.058 * H, 0.066 * H, 0.04 * H), sm, R, "i0" if lod < 2 else "o0", jitter=0.0, tilt=0.0, yaw=0.0)
    for hp in horns[: 3 if lod < 2 else 2]:
        limb(k, [sc(p) for p in hp], [0.04 * H, 0.03 * H, 0.018 * H, 0.007 * H], sm, max(4, s - 4), caps=(False, True))
        blob(k, sc(hp[-1]), 0.02 * H, bell, R, "o0", jitter=0.0)
    sa = max(4, s // 2 + 1)
    _arm(k, sc, H, (-0.09, 0, 0.8), (-0.21, -0.04, 0.86), (-0.275, -0.08, 0.98), mat, sa, R, r=(0.036, 0.032, 0.024))
    _arm(k, sc, H, (0.125, 0, 0.8), (0.22, -0.02, 0.7), (0.31, -0.08, 0.63), mat, sa, R, r=(0.036, 0.032, 0.024))
    k.rod(sc((-0.27, -0.085, 0.9)), sc((-0.3, -0.07, 1.14)), 0.009 * H, mat, sides=4)
    blob(k, sc((-0.302, -0.07, 1.165)), 0.034 * H, sm, R, "i0" if lod == 0 else "o0", jitter=0.0)
    if lod == 0:
        for dx in (-0.045, 0.045):
            limb(k, [sc((-0.302, -0.07, 1.18)), sc((-0.302 + dx, -0.07, 1.22)), sc((-0.302 + dx * 1.6, -0.07, 1.2))], [0.018 * H, 0.012 * H, 0.0], sm, 4,
                 caps=(False, False))
            blob(k, sc((-0.302 + dx * 1.6, -0.07, 1.2)), 0.012 * H, bell, R, "o0", jitter=0.0)
    anchors = {"marotte": sc((-0.302, -0.07, 1.165))}
    if lantern:
        anchors["lantern"] = _lantern(k, M, sc((0.31, -0.08, 0.62)), 0.08 * H, None, hang=0.06 * H)
    return _stat_info(k, M, R, lod, H, ph, pw, pd, plinth, plaque, ph + 1.23 * H, anchors)


@_kind
def _d_mermaid(k, M, R, lod, height=3.5, plinth_h=None, plinth_w=None, plinth_d=None, plinth="rock", material=None, holds="hair",
               plaque=False):
    """Mermaid seated on a rock, tail curling down and round to a raised fluke, one hand on the rock, the
    other at her hair (or holding out a glowing shell / lantern)."""
    ph = plinth_h if plinth_h is not None else height * 0.42
    L = (height - ph) / 0.48               # body unit: seat to crown is 0.48 L
    pw = plinth_w if plinth_w is not None else max(1.2, L * 0.62)
    pd = plinth_d if plinth_d is not None else pw
    mat = _smat(M, material)
    sm = S(mat)
    s = (14, 6, 4)[lod]
    sc = _sc(L, ph)
    _torso(k, L, ph, [(0, 0, -0.01, 0.088, 0.072), (0, 0.006, 0.09, 0.066, 0.052), (0, 0.012, 0.17, 0.08, 0.062), (0, 0.018, 0.235, 0.09, 0.066),
                      (0, 0.022, 0.29, 0.086, 0.054), (0, 0.022, 0.325, 0.036, 0.036), (0, 0.02, 0.358, 0.03, 0.032)], mat, s)
    _head(k, sc, L, (0, 0.012, 0.415), mat, R, s, rr=(0.05, 0.058, 0.064))
    tail = [(0, 0.03, 0.0), (0, -0.14, 0.012), (0.04, -0.28, -0.05), (0.12, -0.38, -0.17), (0.22, -0.4, -0.27), (0.32, -0.33, -0.3),
            (0.385, -0.235, -0.24)]
    rad = [0.092, 0.086, 0.07, 0.052, 0.036, 0.024, 0.014]
    if lod == 2:
        tail, rad = tail[::2], rad[::2]
    limb(k, [sc(p) for p in tail], [r * L for r in rad], sm, s, caps=(True, True), ell=0.85, ell_axis=(1, 0, 0))
    e = V(sc(tail[-1]))
    d = (V(sc(tail[-1])) - V(sc(tail[-2]))).normalized()
    side = d.cross(V((0, 0, 1))).normalized()
    for sg in (-1, 1):
        tipv = e + (d * 0.16 + side * sg * 0.12 + V((0, 0, 0.05))) * L
        midv = e + (d * 0.09 + side * sg * 0.1) * L
        sheet(k, [e - side * sg * 0.008 * L, e + d * 0.07 * L, tipv, midv], [[0, 1, 2, 3]], mat)
    if lod == 0:      # hip fins and a low dorsal crest along the tail
        for sg in (-1, 1):
            b0 = V(sc((sg * 0.07, -0.1, 0.02)))
            sheet(k, [b0, b0 + V((sg * 0.02, -0.1, 0.0)) * L, b0 + V((sg * 0.12, -0.07, -0.03)) * L, b0 + V((sg * 0.07, 0.02, -0.01)) * L], [[0, 1, 2, 3]], mat)
        for i in range(2, 5):
            p0, p1 = V(sc(tail[i])), V(sc(tail[i + 1]))
            sheet(k, [p0 + V((0, 0, rad[i] * L * 0.8)), p1 + V((0, 0, rad[i + 1] * L * 0.8)), p0.lerp(p1, 0.4) + V((0, 0, (rad[i] + 0.05) * L))], [[0, 1, 2]], mat)
    _hair(k, sc, L, (((0, 0.036, 0.437), (0.056, 0.052, 0.046)), ((0.012, 0.074, 0.37), (0.05, 0.034, 0.07)), ((0.03, 0.092, 0.27), (0.04, 0.03, 0.075)),
                     ((0.042, 0.1, 0.17), (0.032, 0.026, 0.07)), ((0.046, 0.024, 0.395), (0.02, 0.034, 0.05))), mat, R, lod, 3)
    sa = max(4, s // 2 + 1)
    _arm(k, sc, L, (0.085, 0.022, 0.29), (0.15, 0.1, 0.17), (0.175, 0.16, 0.02), mat, sa, R, r=(0.032, 0.028, 0.022), hand=0.028)
    anchors = {}
    if holds == "hair":
        _arm(k, sc, L, (-0.085, 0.022, 0.29), (-0.17, -0.02, 0.35), (-0.075, 0.0, 0.435), mat, sa, R, r=(0.032, 0.028, 0.022), hand=0.028)
    else:
        hp = (-0.1, -0.21, 0.26)
        _arm(k, sc, L, (-0.085, 0.022, 0.29), (-0.15, -0.08, 0.2), hp, mat, sa, R, r=(0.032, 0.028, 0.022), hand=0.028)
        if holds == "lantern":
            anchors["lantern"] = _lantern(k, M, sc((hp[0], hp[1], hp[2] - 0.01)), 0.07 * L, None, hang=0.04 * L)
        else:
            c = V(sc((hp[0], hp[1], hp[2] + 0.03)))
            fan = [c] + [c + V((math.cos(a) * 0.07 * L, -0.02 * L, math.sin(a) * 0.07 * L + 0.02 * L)) for a in (0.3, 0.9, 1.57, 2.24, 2.84)]
            sheet(k, fan, [[0, i, i + 1] for i in range(1, 5)], mat)
            blob(k, c + V((0, -0.02 * L, 0.03 * L)), 0.018 * L, M["lantern"], R, "o0", jitter=0.0)
            anchors["lantern"] = tuple(c + V((0, -0.02 * L, 0.03 * L)))
    info = _stat_info(k, M, R, lod, L * 0.48, ph, pw, pd, plinth, plaque, height, anchors)
    info["up"] = ((0, -(pd * 0.8 + 0.45 * height), 0.12), (0, 0, ph + 0.2 * L))
    return info


@_kind
def _d_raven(k, M, R, lod, height=3.2, plinth_h=None, plinth_w=None, plinth_d=None, plinth="column", material=None, wings="spread",
             eyes=True, plaque=False):
    """Great raven on a column, mantling with wings half-raised (or folded), heavy beak, ragged throat,
    glowing eyes (palette lantern colour)."""
    ph = plinth_h if plinth_h is not None else height * 0.5
    spread = wings == "spread"
    Hb = (height - ph) / (1.32 if spread else 0.95)
    pw = plinth_w if plinth_w is not None else max(0.6, Hb * 0.55)
    pd = plinth_d if plinth_d is not None else pw
    mat = _smat(M, material)
    sm = S(mat)
    s = (12, 6, 4)[lod]
    sc = _sc(Hb, ph)
    body = [(0, 0.34, 0.36), (0, 0.24, 0.4), (0, 0.1, 0.48), (0, -0.04, 0.58), (0, -0.12, 0.68), (0, -0.17, 0.78)]
    limb(k, [sc(p) for p in body], [r * Hb for r in (0.05, 0.13, 0.19, 0.185, 0.13, 0.085)], sm, s, caps=(True, True), ell=0.92, ell_axis=(1, 0, 0))
    blob(k, sc((0, -0.2, 0.845)), (0.088 * Hb, 0.105 * Hb, 0.086 * Hb), sm, R, ("i1", "i0", "o0")[lod], jitter=0.0, tilt=0.0, yaw=0.0)
    limb(k, [sc((0, -0.27, 0.855)), sc((0, -0.39, 0.835)), sc((0, -0.455, 0.79)), sc((0, -0.475, 0.755))], [0.046 * Hb, 0.034 * Hb, 0.016 * Hb, 0.0], sm,
         (6, 4, 3)[lod], caps=(False, False), ell=0.75, ell_axis=(1, 0, 0))
    if lod == 0:
        for c in ((0, -0.2, 0.745), (-0.05, -0.17, 0.72), (0.05, -0.17, 0.72), (0, -0.14, 0.67), (0, 0.0, 0.42)):
            blob(k, sc(c), (0.05 * Hb, 0.05 * Hb, 0.075 * Hb), sm, R, "i0", jitter=0.12, tilt=0.3)
    anchors = {}
    if eyes and lod < 2:
        for sx in (-1, 1):
            blob(k, sc((sx * 0.062, -0.265, 0.872)), 0.017 * Hb, M["lantern"], R, "o0", jitter=0.0)
        anchors["eyes"] = sc((0, -0.3, 0.872))
    # tail fan
    for i in range((5, 3, 1)[lod]):
        n = (5, 3, 1)[lod]
        u = 0.0 if n == 1 else i / (n - 1) * 2 - 1
        b0 = V(sc((u * 0.04, 0.3, 0.385)))
        tipv = V(sc((u * 0.16, 0.66, 0.2 + 0.03 * abs(u))))
        wv = 0.045 * Hb * (2.2 if n == 1 else 1.0)
        sheet(k, [b0 - V((wv, 0, 0)), b0 + V((wv, 0, 0)), b0.lerp(tipv, 0.7) + V((wv * 1.2, 0, 0)), tipv, b0.lerp(tipv, 0.7) - V((wv * 1.2, 0, 0))],
              [[0, 1, 2, 3, 4]], mat)
    # legs and feet
    for sx in (-1, 1):
        blob(k, sc((sx * 0.085, 0.03, 0.36)), (0.062 * Hb, 0.07 * Hb, 0.115 * Hb), sm, R, "i0" if lod < 2 else "o0", jitter=0.06, tilt=0.1)
        if lod < 2:
            k.rod(sc((sx * 0.085, 0.02, 0.27)), sc((sx * 0.09, -0.03, 0.02)), 0.018 * Hb, mat, sides=4)
            for a in ((-0.5, 0.0, 0.5, PI) if lod == 0 else (0.0, PI)):
                limb(k, [sc((sx * 0.09, -0.03, 0.025)), sc((sx * 0.09 + math.sin(a) * 0.07, -0.03 - math.cos(a) * 0.09, 0.02)),
                         sc((sx * 0.09 + math.sin(a) * 0.1, -0.03 - math.cos(a) * 0.13, -0.02))], [0.016 * Hb, 0.012 * Hb, 0.0], mat, 3, caps=(False, False))
    top = ph + 0.94 * Hb
    if spread:
        for sx in (-1, 1):
            tip = _wing(k, Hb, ph, sx, (sx * 0.13, 0.02, 0.66), 0.34, 0.5, math.radians(38), math.radians(52), (11, 7, 5)[lod], 0.42, mat, R, lod,
                        sweep=0.1, width=1.45)
            top = max(top, tip.z + 0.22 * Hb)
    else:
        for sx in (-1, 1):
            limb(k, [sc((sx * 0.17, -0.07, 0.66)), sc((sx * 0.2, 0.08, 0.56)), sc((sx * 0.16, 0.26, 0.42)), sc((sx * 0.07, 0.5, 0.27))],
                 [0.05 * Hb, 0.12 * Hb, 0.1 * Hb, 0.02 * Hb], sm, max(5, s), caps=(True, True), ell=0.3, ell_axis=(0, 0, 1))
            if lod == 0:
                for c in ((0.19, -0.02, 0.62), (0.2, 0.08, 0.57), (0.19, 0.17, 0.5)):
                    blob(k, sc((sx * c[0], c[1], c[2])), (0.035 * Hb, 0.09 * Hb, 0.07 * Hb), sm, R, "i0", jitter=0.08, tilt=0.15, yaw=0.0)
                for i in range(4):
                    b0 = V(sc((sx * (0.17 - 0.02 * i), 0.2 + 0.05 * i, 0.42 - 0.03 * i)))
                    tipv = V(sc((sx * (0.1 - 0.02 * i), 0.56 + 0.04 * i, 0.26 - 0.02 * i)))
                    wv = V((0, 0, 0.03 * Hb))
                    sheet(k, [b0 - wv, b0 + wv, tipv], [[0, 1, 2]], mat)
    info = _stat_info(k, M, R, lod, Hb, ph, pw, pd, plinth, plaque, top, anchors)
    return info


STATUES = ("knight", "angel", "nymph", "jester", "mermaid", "raven")

# =========================================================================================== public API
cypress = _public("cypress", _d_cypress.__doc__)
pine = _public("pine", _d_pine.__doc__)
blossom = _public("blossom", _d_blossom.__doc__)
dead_tree = _public("dead_tree", _d_dead_tree.__doc__)
palm = _public("palm", _d_palm.__doc__)
topiary = _public("topiary", _d_topiary.__doc__)
rose = _public("rose", _d_rose.__doc__)
wisteria = _public("wisteria", _d_wisteria.__doc__)
planter = _public("planter", _d_planter.__doc__)
urn = _public("urn", _d_urn.__doc__)
knight = _public("knight", _d_knight.__doc__)
angel = _public("angel", _d_angel.__doc__)
nymph = _public("nymph", _d_nymph.__doc__)
jester = _public("jester", _d_jester.__doc__)
mermaid = _public("mermaid", _d_mermaid.__doc__)
raven = _public("raven", _d_raven.__doc__)


def statue(x, y, z=0.0, yaw=0.0, scale=1.0, group=None, kind="nymph", palette="court", seed=1, lod=0, **opts):
    """Any statue by name: kind = nymph | jester | mermaid | raven | knight | angel. Options are the kind's
    own (see the module docstring); all share height, plinth_h/w/d, plinth, material, plaque, mirror."""
    if kind not in STATUES:
        raise ValueError(f"statue kind {kind!r}: one of {STATUES}")
    return _place(kind, x, y, z, yaw, scale, group, palette, seed, lod, opts)


def build(x, y, z=0.0, yaw=0.0, scale=1.0, group=None, kind="cypress", **opts):
    """ASSETS.md entry point: any point asset of the kit by kind (see DRAW)."""
    return _place(kind, x, y, z, yaw, scale, group, opts.pop("palette", "court"), opts.pop("seed", 1), opts.pop("lod", 0), opts)


# =========================================================================================== scatter
PASSABLE = {"cypress", "pine", "blossom", "dead_tree", "palm", "urn", "planter"} | set(STATUES)
KIT_KINDS = ("cypress", "pine", "blossom", "dead_tree", "palm", "topiary", "rose")


def kit_name(kind, palette, variant):
    return f"garden_{kind}_{palette}_{variant}"


def kit_names(kinds=KIT_KINDS, palettes=tuple(PALETTES), variants=3):
    """Prototype names scatter(batch="prop") emits. To switch the instanced path on, add them to
    nk.KIT_PROPS and call kit_build(name) for each from build_kit.py's BUILDERS."""
    return [kit_name(kd, p, v) for kd in kinds for p in palettes for v in range(variants)]


def kit_build(name, lod=0):
    """Model one scatter prototype round the origin as a KIT group (for build_kit.py)."""
    _, kind, rest = name.split("_", 2) if not name.startswith("garden_dead_tree") else ("garden", "dead_tree", name[len("garden_dead_tree_"):])
    palette, v = rest.rsplit("_", 1)
    k, info, _ = _make(kind, palette, 1 + int(v), lod, {})
    g = nk.group(name, (0, 0, 0), kind="KIT")
    return k.flush(0, 0, 0, 0.0, 1.0, g)[0]


def _proto(kind, palette, seed, lod, opts):
    pname = palette if isinstance(palette, str) else repr(sorted(palette.items()))
    key = (kind, pname, seed, lod, repr(sorted(opts.items(), key=lambda kv: kv[0])))
    if key not in _PROTO:
        k, info, M = _make(kind, palette, seed, lod, dict(opts))
        _PROTO[key] = ({mk: (vs, fs) for mk, (vs, fs) in k.parts.items() if fs}, info, M, k.tris())
    return _PROTO[key]


def scatter(kind, region_or_path, count=None, spacing=None, seed=1, keepout=(), ground=None, routes=(), clear=CLEAR_W,
            size=(0.85, 1.15), yaw=None, variants=3, offsets=(0.0,), jitter=0.0, passable=None, min_gap=0.15, batch="auto",
            merge="chunk", collide=False, palette="court", lod=0, group=None, z=0.0, vis=None, closed=False, **opts):
    """Place many of one kind (or a weighted mix: [("cypress", 3), ("pine", 1)]) with varied size and yaw.

    count -> region: region_or_path is a polygon / (cx, cy, r) / (x0, y0, x1, y1); points are thrown at
    random and kept if they pass the rules. spacing -> path: a polyline, one station every `spacing` m and
    one instance per entry of offsets (metres left of the direction of travel: offsets=(-4, 4) is an avenue),
    moved by up to `jitter`; count then caps the number.
    keepout: polygons or (x, y, r) circles nothing may stand in or touch. routes: guest route centrelines
    (polylines): no collider within clear / 2 of one. passable (default by kind: trees, urns, statues):
    never leave a gap between two colliders wider than 0.5 m but narrower than `clear`. Non-passable kinds
    (roses, topiary: bed planting) only keep min_gap apart.
    ground(x, y) -> z (default the constant z). size = (min, max) uniform scale. yaw: None random, "path"
    facing the path / region centre, or radians. variants: how many differently seeded prototypes are mixed.
    batch / merge: see the module docstring. collide=True also adds nk.collider_circle for each.
    Returns {items [{kind, x, y, z, yaw, scale, variant, height, r}], positions, colliders [(x, y, r)],
    uplights, tris, draws, batch, placed, wanted, rejected}."""
    R = random.Random(seed * 9973 + 17)
    kinds = [(kind, 1.0)] if isinstance(kind, str) else [(kd, 1.0) if isinstance(kd, str) else (kd[0], float(kd[1])) for kd in kind]
    names, weights = [kd for kd, _ in kinds], [w for _, w in kinds]
    pname = palette if isinstance(palette, str) else None
    if batch == "auto":
        batch = "prop" if (pname and not opts and all(kit_name(kd, pname, v) in nk.KIT_PROPS for kd in names for v in range(variants))) else "mesh"
    if batch == "prop" and (opts or not pname):
        raise ValueError("scatter(batch='prop') instances the default kit prototypes: no per-kind options or custom palettes")
    gz = ground or (lambda x, y, _z=z: _z)
    keep = [tuple(kp) if (len(kp) == 3 and all(_is_num(v) for v in kp)) else [(p[0], p[1]) for p in kp] for kp in keepout]
    routes = [[(p[0], p[1]) for p in rt] for rt in routes]
    placed, rejected = [], {"keepout": 0, "route": 0, "gap": 0, "outside": 0}

    def ok(x, y, cr, pas):
        for kp in keep:
            if isinstance(kp, tuple):
                if math.hypot(x - kp[0], y - kp[1]) < kp[2] + cr:
                    rejected["keepout"] += 1
                    return False
            elif _pip(kp, x, y) or _line_d(kp, x, y, True) < cr:
                rejected["keepout"] += 1
                return False
        for rt in routes:
            if _line_d(rt, x, y) - cr < clear / 2:
                rejected["route"] += 1
                return False
        for it in placed:
            gap = math.hypot(x - it["x"], y - it["y"]) - cr - it["r"]
            if gap < (0.0 if pas else min_gap) or (pas and it["pas"] and TIGHT < gap < clear):
                rejected["gap"] += 1
                return False
        return True

    def pick():
        kd = R.choices(names, weights)[0]
        v = R.randrange(max(1, int(variants)))
        sc = R.uniform(*size)
        parts, info, M, tris = _proto(kd, palette, (1 + v) if batch == "prop" else seed * 31 + v, lod, opts)
        return kd, v, sc, parts, info, M, tris

    def put(x, y, kd, v, sc, info, tris, yw):
        placed.append({"kind": kd, "x": round(x, 3), "y": round(y, 3), "z": round(gz(x, y), 3), "yaw": round(yw, 4), "scale": round(sc, 3),
                       "variant": v, "height": round(info["height"] * sc, 3), "r": round(info.get("cr", 0.3) * sc, 3),
                       "pas": (kd in PASSABLE) if passable is None else bool(passable), "tris": tris})

    wanted = count
    if spacing:
        P = [(float(p[0]), float(p[1])) for p in region_or_path]
        if closed:
            P = P + [P[0]]
        L = _plen(P)
        nst = int(L / spacing + 1e-6) + (0 if closed else 1)
        wanted = nst * len(offsets) if count is None else min(count, nst * len(offsets))
        start = (L - (nst - 1) * spacing) / 2 if not closed else 0.0
        for i in range(nst):
            sdist, acc = start + i * spacing, 0.0
            for a, b in zip(P, P[1:]):
                sl = math.dist(a, b)
                if acc + sl >= sdist - 1e-6 and sl > 1e-9:
                    t = (sdist - acc) / sl
                    tx, ty = (b[0] - a[0]) / sl, (b[1] - a[1]) / sl
                    for off in offsets:
                        if len(placed) >= wanted:
                            break
                        kd, v, sc, parts, info, M, tris = pick()
                        x = a[0] + (b[0] - a[0]) * t - ty * off + R.uniform(-jitter, jitter)
                        y = a[1] + (b[1] - a[1]) * t + tx * off + R.uniform(-jitter, jitter)
                        pas = (kd in PASSABLE) if passable is None else bool(passable)
                        if not ok(x, y, info.get("cr", 0.3) * sc, pas):
                            continue
                        if yaw == "path":
                            dx, dy = (ty, -tx) if off >= 0 else (-ty, tx)     # face the centreline
                            yw = math.atan2(dx, -dy)
                        else:
                            yw = R.uniform(0, TAU) if yaw is None else float(yaw)
                        put(x, y, kd, v, sc, info, tris, yw)
                    break
                acc += sl
    else:
        if count is None:
            raise ValueError("scatter needs count (region) or spacing (path)")
        poly = _outline(region_or_path)
        x0, x1 = min(p[0] for p in poly), max(p[0] for p in poly)
        y0, y1 = min(p[1] for p in poly), max(p[1] for p in poly)
        cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
        tries = 0
        while len(placed) < count and tries < count * 80:
            tries += 1
            x, y = R.uniform(x0, x1), R.uniform(y0, y1)
            kd, v, sc, parts, info, M, tris = pick()
            cr = info.get("cr", 0.3) * sc
            if not _pip(poly, x, y) or _line_d(poly, x, y, True) < cr:
                rejected["outside"] += 1
                continue
            pas = (kd in PASSABLE) if passable is None else bool(passable)
            if not ok(x, y, cr, pas):
                continue
            yw = math.atan2(cxm - x, -(cym - y)) if yaw == "path" else (R.uniform(0, TAU) if yaw is None else float(yaw))
            put(x, y, kd, v, sc, info, tris, yw)
    # ---- emit
    acc, total = {}, 0
    ups = []
    for it in placed:
        parts, info, M, tris = _proto(it["kind"], palette, (1 + it["variant"]) if batch == "prop" else seed * 31 + it["variant"], lod, opts)
        total += tris
        W = Matrix.Translation(V((it["x"], it["y"], it["z"]))) @ Matrix.Rotation(it["yaw"], 4, "Z") @ Matrix.Scale(it["scale"], 4)
        if batch == "prop":
            props = {"scale": it["scale"]}
            if vis:
                props["vis"] = vis
            nk.mark("PROP", kit_name(it["kind"], pname, it["variant"]), (it["x"], it["y"], it["z"]), it["yaw"], **props)
        else:
            cell = (math.floor(it["x"] / nk.CHUNK), math.floor(it["y"] / nk.CHUNK)) if merge == "chunk" else None
            for mk, (vs, fs) in parts.items():
                b = acc.setdefault((mk, cell), [[], []])
                n = len(b[0])
                b[0].extend(W @ v for v in vs)
                b[1].extend([n + i for i in f] for f in fs)
        up = info.get("up") or ((0, -(info.get("r", 0.5) + 0.6), 0.15), (0, 0, info["height"] * 0.55))
        ups.append({"pos": to_world(W, up[0]), "aim": to_world(W, up[1]), "color": M["_p"]["uplight"]})
        if collide and it["r"] > 0:
            nk.collider_circle(it["x"], it["y"], it["r"], z0=it["z"] - 0.8, z1=it["z"] + 2.4)
    for (mk, cell), (vs, fs) in acc.items():
        soft = isinstance(mk, tuple)
        nk.add(vs, fs, mk[1] if soft else mk, group, smooth=soft)
    draws = len({(mk[1] if isinstance(mk, tuple) else mk, cell) for mk, cell in acc}) if batch == "mesh" else \
        len({(it["kind"], it["variant"], math.floor(it["x"] / nk.CHUNK), math.floor(it["y"] / nk.CHUNK)) for it in placed})
    if wanted and len(placed) < wanted:
        print(f"GARDEN scatter {names}: placed {len(placed)} of {wanted} (rejected {rejected})")
    for it in placed:
        it.pop("pas")
    return {"kind": names if len(names) > 1 else names[0], "items": placed, "positions": [(it["x"], it["y"], it["z"]) for it in placed],
            "colliders": [(it["x"], it["y"], it["r"]) for it in placed if it["r"] > 0], "uplights": ups, "tris": total, "draws": draws,
            "batch": batch, "placed": len(placed), "wanted": wanted, "rejected": rejected}


# =========================================================================================== preview
def _preview(out, only=None):
    import bpy
    nk.reset()
    tiles_dir = os.path.join(out, "tiles")
    os.makedirs(tiles_dir, exist_ok=True)
    lights, shots, stats = [], [], []

    def up(res, e=1.0, color=None):
        u = res["uplight"]
        en = e * (13 if "uplights" in res else 26) * max(1.0, res["height"]) ** 2
        lights.append((u["pos"], u["aim"], color or u["color"], en, True))
        for u2 in res.get("uplights", []):
            lights.append((u2["pos"], u2["aim"], color or u2["color"], en * 0.5, False))

    def glow(p, color, e=60.0):
        lights.append((p, None, color, e, False))

    def guest(x, y, z=0.0):
        k = GKit()
        k.cyl((0, 0, 0), 0.2, 1.45, "velvet_purple", seg=8, r2=0.17)
        blob(k, (0, 0, 1.62), 0.15, S("skin_guest"), random.Random(1), "i0", jitter=0.0)
        k.flush(x, y, z)

    X = [0.0]

    def nx():
        X[0] += 400.0
        return X[0]

    def tile(name, items, per=5, lens=35, elev=0.0):
        """items: (label, width, fn(x, y) -> result or list of results); split into rows of `per`."""
        if only and not any(o in name for o in only):
            return
        for ci in range(0, len(items), per):
            X0 = nx()
            x, hm, labels = X0, 1.0, []
            nm = name if len(items) <= per else f"{name}_{ci // per + 1}"
            for label, width, fn in items[ci:ci + per]:
                res = fn(x + width / 2, 0.0)
                rs = res if isinstance(res, list) else [res]
                for r in rs:
                    if "uplight" in r and r.get("kind") not in ("parterre",):
                        up(r)
                    for pnt in r.get("lanterns", []):
                        glow(pnt, PALETTES["hexwood"]["lantern"], 25)
                    for key in ("lantern", "flame", "face", "eyes"):
                        if key in r:
                            glow(r[key], "#ff9a3c" if key != "eyes" else "#9dff5a", (18 if key != "flame" else 60) if key != "eyes" else 3)
                    hm = max(hm, r.get("height", 1.0))
                t = sum(r["tris"] for r in rs)
                labels.append(f"{label} {t}t")
                stats.append(f"{nm}: {label}: {t} tris")
                x += width + 0.5
            guest(X0 - 0.9, -0.4)
            hm = max(hm, 1.9)
            wd = x - X0 + 1.6
            cx = X0 - 1.3 + wd / 2
            if elev:
                dist = wd * 0.9 + 2.0
                lights.append(((cx, -3.0, 9.0), (cx, 3, 0), "#ffc98a", 90 * wd, False))
                shots.append((nm, (cx, -dist * math.cos(elev), dist * math.sin(elev) + 1.0), (cx, 2.5, 0.3), lens, "  |  ".join(labels)))
            else:
                dist = max(wd * 0.95, hm * 1.75) + 0.6
                shots.append((nm, (cx, -dist, 1.5 + hm * 0.1), (cx, 0, hm * 0.47), lens, "  |  ".join(labels)))

    P = lambda fn, **kw: (lambda x, y: fn(x, y, 0.0, **kw))   # noqa: E731
    tile("trees_cypress", [
        ("h4", 2.5, P(cypress, height=4, seed=1)), ("h6", 2.5, P(cypress, seed=2)), ("h8", 3, P(cypress, height=8, seed=3)),
        ("h7 irregular 1", 3, P(cypress, height=7, irregular=1.0, seed=4)), ("h6 irregular 0 w1.5", 3, P(cypress, irregular=0.0, width=1.5, tufts=0, seed=5)),
        ("lean .1", 3, P(cypress, height=6.5, lean=0.1, seed=6)), ("hexwood", 2.5, P(cypress, palette="hexwood", seed=7)),
        ("lod1", 2.5, P(cypress, lod=1, seed=2)), ("lod2", 2.5, P(cypress, lod=2, seed=2))])
    tile("trees_pine", [
        ("crag h5", 5, P(pine, height=5, seed=1)), ("crag h8", 7, P(pine, seed=2)), ("crag h10 windswept .8", 9, P(pine, height=10, windswept=0.8, seed=3)),
        ("crag h12 pads 9", 10, P(pine, height=12, pads=9, seed=4)), ("fir h7", 5, P(pine, height=7, style="fir", seed=5)),
        ("fir h11 windswept .6", 7, P(pine, height=11, style="fir", windswept=0.6, seed=6)), ("hexwood crag", 7, P(pine, palette="hexwood", windswept=0.5, seed=7)),
        ("crag lod1", 6, P(pine, lod=1, seed=2)), ("fir lod1", 5, P(pine, height=7, style="fir", lod=1, seed=5)), ("lod2", 6, P(pine, lod=2, seed=2))])
    tile("trees_blossom", [
        ("h4.5", 5.5, P(blossom, height=4.5, seed=1)), ("h6", 7, P(blossom, seed=2)), ("h8 forks 5", 9, P(blossom, height=8, forks=5, seed=3)),
        ("h6 spread 9 no petals", 9.5, P(blossom, spread=9, petals=False, seed=4)), ("circuit", 7, P(blossom, palette="circuit", seed=5)),
        ("hub", 7, P(blossom, palette="hub", seed=6)), ("lod1", 7, P(blossom, lod=1, seed=2)), ("lod2", 7, P(blossom, lod=2, seed=2))])
    tile("trees_dead", [
        ("h5", 5, P(dead_tree, height=5, palette="hexwood", seed=1)), ("h7", 6, P(dead_tree, palette="hexwood", seed=2)),
        ("h9 claw 1 lanterns 4 face", 8, P(dead_tree, height=9, claw=1.0, lanterns=4, face=True, palette="hexwood", seed=3)),
        ("h8 branches 6 twist 1", 7, P(dead_tree, height=8, branches=6, twist=1.0, palette="hexwood", seed=4)),
        ("h7 claw 0 lanterns 2 green", 6, P(dead_tree, claw=0.0, lanterns=2, lantern_color="#6dff7a", palette="hexwood", seed=5)),
        ("lod1", 6, P(dead_tree, lod=1, palette="hexwood", seed=2)), ("lod2", 6, P(dead_tree, lod=2, palette="hexwood", seed=2))])
    tile("trees_palm", [
        ("h5", 4.5, P(palm, height=5, palette="lagoon", seed=1)), ("h7", 6, P(palm, palette="lagoon", seed=2)),
        ("h9 curve 1.1", 7, P(palm, height=9, curve=1.1, palette="lagoon", seed=3)), ("h8 fronds 12 droop .9", 7, P(palm, height=8, fronds=12, droop=0.9, palette="lagoon", seed=4)),
        ("h6 curve 0 fronds 6", 5, P(palm, height=6, curve=0.0, fronds=6, palette="lagoon", seed=5)),
        ("lod1", 6, P(palm, lod=1, palette="lagoon", seed=2)), ("lod2", 6, P(palm, lod=2, palette="lagoon", seed=2))])
    tile("shaped_topiary", [
        ("ball", 1.4, P(topiary, shape="ball")), ("cone", 1.4, P(topiary, shape="cone")), ("spiral", 1.4, P(topiary, shape="spiral")),
        ("tiered", 1.4, P(topiary, shape="tiered")), ("ball h1.1", 1.2, P(topiary, shape="ball", height=1.1)),
        ("cone h3", 1.8, P(topiary, shape="cone", height=3.0)), ("spiral h3 turns 4", 1.8, P(topiary, shape="spiral", height=3.0, turns=4)),
        ("tiered 5 h2.8 no pot", 1.8, P(topiary, shape="tiered", tiers=5, height=2.8, pot=False)),
        ("hexwood", 1.4, P(topiary, shape="spiral", palette="hexwood")), ("lod1 x4", 5.5, lambda x, y: [
            topiary(x - 2 + i * 1.3, y, 0, shape=s, lod=1) for i, s in enumerate(("ball", "cone", "spiral", "tiered"))])])
    tile("shaped_rose", [
        ("bush", 1.6, P(rose)), ("bush h1.6 blooms 20", 2.2, P(rose, height=1.6, blooms=20, seed=2)), ("standard", 1.3, P(rose, form="standard")),
        ("standard h2.2 white", 1.4, P(rose, form="standard", height=2.2, color=2, seed=3)),
        ("climber post+beam 5.6 m", 3.6, lambda x, y: (assetkit.Kit().box((0, 0, 0), (0, 0, 0), "marble"), _prev_pergola(x - 1.5, y, 3.0, 1),
                                                       rose(x - 1.5, y, 0, form="climber", path=[(0, -0.12, 0), (0, -0.12, 2.6), (3.0, -0.12, 2.6)]))[2]),
        ("revue bush", 1.6, P(rose, palette="revue", seed=4)), ("hexwood bush", 1.6, P(rose, palette="hexwood", seed=5)),
        ("lagoon standard", 1.3, P(rose, form="standard", palette="lagoon", seed=6)),
        ("lod1 bush", 1.6, P(rose, lod=1)), ("lod1 standard", 1.3, P(rose, form="standard", lod=1)),
        ("lod2 bush", 1.6, P(rose, lod=2)), ("revue lod1", 1.6, P(rose, palette="revue", lod=1, seed=4)),
        ("revue trailing 2 m", 3.4, lambda x, y: (assetkit.Kit().box((3.0, 1.0, 2.2), (x, y + 0.3, 0), "marble"),
                                                  rose(x, y, 2.2, palette="revue", trailing=2.0, width=2.4, blooms=24, seed=7))[1]),
        ("revue trailing lod1", 3.4, lambda x, y: (assetkit.Kit().box((3.0, 1.0, 2.2), (x, y + 0.3, 0), "marble"),
                                                   rose(x, y, 2.2, palette="revue", trailing=2.0, width=2.4, blooms=24, seed=7, lod=1))[1])])
    tile("beds_hedge", [
        ("h1.2 w.7 10 m", 10, lambda x, y: hedge([(x - 5, y), (x + 5, y)], 1.2, 0.7)),
        ("L h1.8 round", 7, lambda x, y: hedge([(x - 3, y - 2), (x + 3, y - 2), (x + 3, y + 4)], 1.8, 0.9, top="round", seed=2)),
        ("closed h.5 w.4", 5, lambda x, y: hedge([(x - 2, y - 2), (x + 2, y - 2), (x + 2, y + 2), (x - 2, y + 2)], 0.5, 0.4, closed=True, seed=3)),
        ("h3 w1.2 curve", 9, lambda x, y: hedge([(x - 4 + i, y + 3 - 3 * math.cos(i / 8 * PI)) for i in range(9)], 3.0, 1.2, seed=4)),
        ("hexwood h1.5 bumps .12", 6, lambda x, y: hedge([(x - 3, y), (x + 3, y + 1)], 1.5, 0.8, bumps=0.12, palette="hexwood", seed=5)),
        ("lod1", 6, lambda x, y: hedge([(x - 3, y), (x + 3, y)], 1.2, 0.7, lod=1))], per=3, elev=0.3)
    pats = ("knot", "rings", "quatrefoil", "cross", "petal")
    tile("beds_parterre_round", [
        (f"{p} r5", 11, (lambda p: lambda x, y: parterre((x, y + 3, 5.0), p, centre=("spiral", None, "tiered", "urn", "cone")[pats.index(p)],
                                                          accents=("cone", None, "ball", None, "ball")[pats.index(p)], hole=2.0 if p == "rings" else 0.0,
                                                          seed=pats.index(p)))(p)) for p in pats], per=3, elev=0.6)
    tile("shaped_wisteria", [
        ("w2.4 l2.2", 5, lambda x, y: wisteria(x, y, 3.2, palette="hub")),
        ("w4 l3 count 20", 6, lambda x, y: wisteria(x, y, 3.4, width=4.0, length=3.0, count=20, palette="hub", seed=2)),
        ("w1.5 l1.5 lit", 4, lambda x, y: wisteria(x, y, 3.0, width=1.5, length=1.5, lit=True, palette="hub", seed=3)),
        ("lod1", 5, lambda x, y: wisteria(x, y, 3.2, palette="hub", lod=1)),
        ("lod2", 5, lambda x, y: wisteria(x, y, 3.2, palette="hub", lod=2)),
        ("lagoon lit", 5, lambda x, y: wisteria(x, y, 3.2, palette="lagoon", lit=True, seed=5))], per=3)
    tile("beds_parterre_small", [
        ("court 8.2x7 hole 3.4 (frame)", 11, lambda x, y: parterre((x - 4.1, y, x + 4.1, y + 7), "knot", hole=3.4, accents="cone")),
        ("hub 3.6x2.8 (frame)", 6, lambda x, y: parterre((x - 1.8, y + 2, x + 1.8, y + 4.8), "knot", palette="hub")),
        ("6x6 (compact)", 9, lambda x, y: parterre((x - 3, y, x + 3, y + 6), "knot", centre="ball")),
        ("9.4x9.4 hole 2 (compact)", 12, lambda x, y: parterre((x - 4.7, y, x + 4.7, y + 9.4), "quatrefoil", hole=2.0, accents="ball")),
        ("r 2.2 hole 1.2 (frame)", 7, lambda x, y: parterre((x, y + 3, 2.2), "rings", hole=1.2)),
        ("court lod1", 11, lambda x, y: parterre((x - 4.1, y, x + 4.1, y + 7), "knot", hole=3.4, accents="cone", lod=1))], per=3, elev=0.6)
    tile("beds_parterre_shapes", [
        ("knot 6 lobes r7", 15, lambda x, y: parterre((x, y + 5, 7.0), "knot", lobes=6, centre="cypress", accents="cone")),
        ("cross rect 12x8", 13, lambda x, y: parterre((x - 6, y, x + 6, y + 8), "cross", lobes=4, centre="urn")),
        ("quatrefoil hexagon revue", 11, lambda x, y: parterre([(x + 5 * math.cos(i / 6 * TAU), y + 4 + 5 * math.sin(i / 6 * TAU)) for i in range(6)],
                                                              "quatrefoil", lobes=6, centre="rose", palette="revue")),
        ("petal 8 hexwood", 11, lambda x, y: parterre((x, y + 4, 5.0), "petal", lobes=8, centre="tiered", palette="hexwood")),
        ("knot lod1", 11, lambda x, y: parterre((x, y + 4, 5.0), "knot", centre="spiral", accents="cone", lod=1)),
        ("knot lod2", 11, lambda x, y: parterre((x, y + 4, 5.0), "knot", centre="spiral", accents="cone", lod=2))], per=3, elev=0.6)
    tile("beds_planters", [
        ("flowerbed r2.5", 6, lambda x, y: flowerbed((x, y + 1, 2.5), shrubs=4)),
        ("flowerbed hedge edge + cone", 7, lambda x, y: flowerbed((x - 3, y - 1, x + 3, y + 3), edge="hedge", centre="cone", seed=2)),
        ("planter flowers", 1.6, P(planter)), ("trough 3 m roses", 3.4, P(planter, shape="trough", width=3.0, planting="rose")),
        ("round + spiral", 1.6, P(planter, shape="round", width=1.1, planting="spiral")), ("box + cypress", 1.6, P(planter, width=1.0, depth=1.0, planting="cypress")),
        ("urn flowers", 1.4, P(urn)), ("urn h2.4 trailing", 1.8, P(urn, height=2.4, pedestal=1.0, planting="trailing")),
        ("urn flame", 1.4, P(urn, planting="flame")), ("hexwood urn", 1.4, P(urn, palette="hexwood", planting="rose")),
        ("lagoon palm tub", 2.0, P(planter, shape="round", width=1.4, planting="palm", palette="lagoon"))], per=6)
    tile("statues_knight", [
        ("5 m", 4, P(knight)), ("shield, mirror", 4, P(knight, shield=True, mirror=True)), ("h7 round plinth no cape", 5, P(knight, height=7, plinth="round", cape=False)),
        ("3.5 m plinth_h .6 gilt", 3.5, P(knight, height=3.5, plinth_h=0.6, material="gilt")), ("hexwood darkstone", 4, P(knight, palette="hexwood")),
        ("lod1", 4, P(knight, lod=1)), ("lod2", 4, P(knight, lod=2))], per=4)
    tile("statues_angel", [
        ("4 m trumpet", 5, P(angel)), ("lantern, mirror", 5, P(angel, holds="lantern", mirror=True)),
        ("column plinth_h 2.4 h6", 6, P(angel, height=6, plinth="column", plinth_h=2.4)), ("wing_raise .3 hands joined", 6, P(angel, holds="none", wing_raise=0.3)),
        ("marble span 1.3", 6, P(angel, material="marble", wing_span=1.3)), ("lod1", 5, P(angel, lod=1)), ("lod2", 5, P(angel, lod=2))], per=4)
    tile("statues_others", [
        ("nymph", 3, P(nymph)), ("jester revue", 3.6, P(jester, palette="revue")), ("mermaid lagoon", 4.5, P(mermaid, palette="lagoon")),
        ("raven hexwood", 5, P(raven, palette="hexwood")), ("raven folded", 3, P(raven, wings="folded", palette="hexwood")),
        ("mermaid shell marble", 4.5, P(mermaid, holds="shell", material="marble", palette="lagoon")), ("jester hexwood lantern", 3.6, P(jester, palette="hexwood", lantern=True)),
        ("nymph circuit chrome", 3, P(nymph, palette="circuit")), ("lod1 x4", 13, lambda x, y: [
            statue(x - 5 + i * 3.4, y, 0, kind=kd, lod=1, palette=pl) for i, (kd, pl) in enumerate((("nymph", "court"), ("jester", "revue"), ("mermaid", "lagoon"), ("raven", "hexwood")))])])
    tile("statues_close", [
        ("knight 5 m", 4.5, P(knight)), ("angel 4 m", 5, P(angel)), ("nymph", 3, P(nymph)), ("jester", 3.6, P(jester, palette="revue")),
        ("mermaid", 4.5, P(mermaid, palette="lagoon")), ("raven", 4.5, P(raven, palette="hexwood"))], per=2, lens=50)
    tile("palettes", [
        (pl, 17, (lambda pl: lambda x, y: [
            cypress(x - 7, y + 2, 0, palette=pl, seed=3), pine(x - 4, y + 3, 0, height=7, palette=pl, seed=3, windswept=0.4),
            blossom(x + 1.5, y + 3, 0, height=5, palette=pl, seed=3), rose(x - 5.5, y - 1, 0, palette=pl), topiary(x - 3.5, y - 1, 0, shape="spiral", palette=pl),
            hedge([(x - 2, y - 1), (x + 2, y - 1)], 0.9, 0.6, palette=pl), urn(x + 3.4, y - 1, 0, palette=pl),
            statue(x + 6, y + 0.5, 0, kind={"court": "knight", "hexwood": "raven", "circuit": "nymph", "revue": "jester", "lagoon": "mermaid", "hub": "angel"}[pl],
                   palette=pl, height=4.0)])(pl)) for pl in PALETTES], per=2)

    # ---- Court-style garden
    if not only or any("court" in o for o in only):
        ox = nx()
        nk.add([(ox - 40, -14, 0.0), (ox + 40, -14, 0.0), (ox + 40, 60, 0.0), (ox - 40, 60, 0.0)], [[0, 1, 2, 3]], "plaza_stone")
        nk.box((80, 1.2, 5.0), (ox, 46, 0), "marble")
        nk.box((80.4, 1.6, 0.4), (ox, 46, 5.0), "marble")
        for i in range(-12, 13):
            nk.box((0.5, 0.3, 3.4), (ox + i * 3.2, 45.3, 0.6), "stone_castle")
        nk.box((9, 6, 0.9), (ox, 42, 0), "marble")             # the head of the walk: a low dais and steps
        nk.box((11, 8, 0.45), (ox, 41.5, 0), "marble")
        walk = [(ox, -12), (ox, 38)]
        avenue = [(ox, -12), (ox, 14)]
        nk.add([(ox - 2.6, -14, 0.02), (ox + 2.6, -14, 0.02), (ox + 2.6, 38, 0.02), (ox - 2.6, 38, 0.02)], [[0, 1, 2, 3]], "velvet_red")
        beds = [[(ox - 21, 4), (ox - 6, 4), (ox - 6, 22), (ox - 21, 22)], [(ox + 6, 4), (ox + 21, 4), (ox + 21, 22), (ox + 6, 22)]]
        s1 = scatter("cypress", avenue, spacing=5.0, offsets=(-4.4, 4.4), seed=5, routes=[walk], size=(0.9, 1.2), height=6.5)
        s1b = scatter("cypress", [(ox - 36, 43.6), (ox + 36, 43.6)], spacing=6.0, seed=6, keepout=[(ox, 42, 14.5)], size=(0.9, 1.25), height=7.0)
        for u in s1b["uplights"]:
            lights.append((u["pos"], u["aim"], u["color"], 700, False))
        for u in s1["uplights"]:
            lights.append((u["pos"], u["aim"], u["color"], 700, False))
        pr = parterre((ox - 13.5, 13, 6.4), "knot", lobes=4, centre="spiral", accents="cone", seed=2)
        pr2 = parterre((ox + 7.5, 6.5, ox + 20.5, 19.5), "quatrefoil", lobes=4, centre="urn", accents="ball", seed=3)
        for p_ in (pr, pr2):
            lights.append(((p_["centre"][0], p_["centre"][1], 4.5), None, "#ffc98a", 500, False))
        for sx in (-1, 1):
            hedge([(ox + sx * 3.2, -10), (ox + sx * 3.2, 2.0)], 0.7, 0.5, seed=4 + sx)
            hedge([(ox + sx * 3.2, 24.5), (ox + sx * 3.2, 36)], 0.7, 0.5, seed=7 + sx)
            up(knight(ox + sx * 5.2, 34.0, 0.0, mirror=sx > 0, seed=2, shield=True), 1.0)
            up(angel(ox + sx * 9.0, 41.0, 0.0, yaw=-sx * 0.25, mirror=sx > 0, height=6.4, plinth="column", plinth_h=3.2), 1.0)
            r_ = urn(ox + sx * 3.4, -11.5, 0.0, planting="flame", height=1.7)
            glow(r_["flame"], "#ff9a3c", 160)
            r_ = urn(ox + sx * 3.4, 23.2, 0.0, planting="flame", height=1.7)
            glow(r_["flame"], "#ff9a3c", 160)
            # rose pergola line along the back of each bed
            x0p, x1p = (ox - 21, ox - 6) if sx < 0 else (ox + 6, ox + 21)
            _prev_pergola(x0p, 27.5, x1p - x0p, 5)
            n = 5
            for i in range(n):
                xa, xb = x0p + (x1p - x0p) * i / n, x0p + (x1p - x0p) * (i + 1) / n
                rose_climber([(xa, 27.3, 0), (xa, 27.3, 2.75), (xb, 27.3, 2.8)], seed=10 + i + (sx > 0) * 10, blooms=4.0)
            lights.append((((x0p + x1p) / 2, 24.5, 0.2), ((x0p + x1p) / 2, 27.5, 2.5), "#ffc98a", 900, False))
            s2 = scatter("rose", [(x0p, 23.2), (x1p, 23.2)], spacing=1.9, seed=8 + sx, size=(0.9, 1.2), keepout=[(ox, 23, 4.2)])
            del s2
        up(blossom(ox + 27, 30, 0, height=7, seed=4), 0.8)
        up(blossom(ox - 28, 9, 0, height=6, seed=6), 0.8)
        for i in range(6):
            for sx in (-1, 1):
                glow((ox + sx * 2.9, -9 + i * 9, 3.2), "#ffc477", 140)
        guest(ox + 1.2, 9.0)
        shots.append(("scene_court_eye", (ox + 0.9, -3.5, 1.75), (ox - 0.2, 32, 3.4), 24, f"Court garden, eye level: scatter {s1['placed']} cypress "
                      f"{s1['tris']}t in {s1['draws']} draws; knot parterre {pr['tris']}t; quatrefoil {pr2['tris']}t"))
        shots.append(("scene_court_parterre", (ox - 3.0, 16.5, 1.75), (ox - 13, 27, 1.6), 22, "Court garden: parterre from the walk, pergola roses beyond"))
        shots.append(("scene_court_high", (ox - 26, -24, 24), (ox + 1, 20, 0), 28, "Court garden, the sheet's angle"))
        stats.append(f"scene_court: scatter cypress {s1['placed']} placed, {s1['tris']} tris, {s1['draws']} draws ({s1['batch']})")

    # ---- Hexwood-style grove
    if not only or any("hex" in o for o in only):
        ox = nx()
        nk.add([(ox - 50, -20, 0.0), (ox + 50, -20, 0.0), (ox + 50, 70, 0.0), (ox - 50, 70, 0.0)], [[0, 1, 2, 3]], mats("hexwood")["soil"])
        path = [(ox + 1, -16), (ox - 1, -2), (ox + 3, 10), (ox - 2, 24), (ox + 1, 40)]
        k = GKit()
        Pp = _resample(path, 2.0)
        for a, b in zip(Pp, Pp[1:]):
            t = V((b[0] - a[0], b[1] - a[1])).normalized()
            n_ = V((-t.y, t.x)) * 1.8
            k.quad((a[0] - n_.x, a[1] - n_.y, 0.02), (a[0] + n_.x, a[1] + n_.y, 0.02), (b[0] + n_.x, b[1] + n_.y, 0.02), (b[0] - n_.x, b[1] - n_.y, 0.02), "cobble")
        k.flush(0, 0, 0)
        s1 = scatter("dead_tree", (ox - 22, -6, ox + 22, 44), count=22, seed=4, palette="hexwood", routes=[path], size=(0.8, 1.3))
        heroes = [dead_tree(ox - 5.5, 6, 0, yaw=0.5, height=9, claw=1.0, lanterns=4, face=True, palette="hexwood", seed=3),
                  dead_tree(ox + 6.5, 15, 0, yaw=-0.6, height=8, lanterns=3, lantern_color="#6dff7a", twist=1.0, palette="hexwood", seed=8),
                  dead_tree(ox - 6, 27, 0, height=10, branches=6, lanterns=5, palette="hexwood", seed=11)]
        for r_ in heroes:
            for p_ in r_.get("lanterns", []):
                glow(p_, "#ff9a3c" if r_ is not heroes[1] else "#6dff7a", 45)
            if "face" in r_:
                glow(r_["face"], "#ff8a1e", 30)
            up(r_, 0.5, "#b06bff")
        rv = raven(ox + 5.0, 3.5, 0, yaw=0.5, palette="hexwood", height=4.2)
        up(rv, 0.9, "#7dffb0")
        glow(rv["eyes"], "#9dff5a", 6)
        js = jester(ox - 4.8, 18, 0, yaw=-0.7, palette="hexwood", lantern=True, height=3.4)
        up(js, 0.8, "#ff9a3c")
        glow(js["lantern"], "#ff9a3c", 40)
        for i, (px_, py_) in enumerate(((ox - 16, 36), (ox + 15, 34), (ox + 20, 20), (ox - 20, 16))):
            up(pine(px_, py_, 0, height=9 + i, windswept=0.7, wind_dir=0.4, palette="hexwood", seed=20 + i), 0.3, "#b06bff")
        hedge([(ox - 3.2, -14), (ox - 4.4, -3)], 1.1, 0.8, bumps=0.12, palette="hexwood", seed=2)
        hedge([(ox + 3.6, -14), (ox + 2.6, -4)], 1.1, 0.8, bumps=0.12, palette="hexwood", seed=3)
        s2 = scatter("rose", (ox - 12, -4, ox + 12, 30), count=14, seed=6, palette="hexwood", routes=[path], keepout=[(c[0], c[1], c[2] + 0.6) for c in s1["colliders"]])
        for u in s1["uplights"][::2]:
            lights.append((u["pos"], u["aim"], "#b06bff", 900, False))
        guest(ox + 0.6, 4.0)
        del s2
        shots.append(("scene_hexwood_eye", (ox + 0.4, -12.5, 1.75), (ox + 0.2, 14, 4.4), 24, f"Hexwood grove, eye level: scatter {s1['placed']} dead trees "
                      f"{s1['tris']}t in {s1['draws']} draws"))
        shots.append(("scene_hexwood_high", (ox - 22, -26, 22), (ox, 14, 2), 28, "Hexwood grove, the sheet's angle"))
        stats.append(f"scene_hexwood: scatter {s1['placed']} placed, {s1['tris']} tris, {s1['draws']} draws ({s1['batch']})")

    tris = assetkit.dusk_scene(ground=60000.0, res=(1280, 720))
    sc = bpy.context.scene
    try:
        sc.eevee.use_raytracing = False
        sc.eevee.taa_render_samples = 24
    except Exception:
        pass
    lobs = []
    for i, (pos, aim, col, energy, shadow) in enumerate(lights):
        L = bpy.data.lights.new(f"up{i}", "SPOT" if aim else "POINT")
        L.energy, L.color = energy, nk._lin(col)
        L.shadow_soft_size = 0.25
        L.use_shadow = shadow
        if aim:
            L.spot_size, L.spot_blend = 2.2, 0.7
        ob = bpy.data.objects.new(f"up{i}", L)
        ob.location = pos
        if aim:
            ob.rotation_euler = (V(aim) - V(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(ob)
        lobs.append(ob)
    paths = {}
    for name, cam, tgt, lens, label in shots:
        for ob in lobs:                       # only the lights of this tile (the shadow atlas is finite)
            ob.hide_render = abs(ob.location.x - tgt[0]) > 150
        paths[name] = (assetkit.shot(os.path.join(tiles_dir, f"{name}.png"), cam, tgt, lens=lens), label)
    for fam in ("trees", "shaped", "beds", "statues", "palettes"):
        tl = [(p, f"{n}: {lab}") for n, (p, lab) in paths.items() if n.startswith(fam)]
        if tl:
            _sheet(tl, os.path.join(out, f"sheet_{fam}.png"))
    for n, (p, lab) in paths.items():
        if n.startswith("scene"):
            _sheet([(p, lab)], os.path.join(out, f"{n}.png"))
    with open(os.path.join(out, "garden_stats.txt"), "a" if only else "w") as fh:
        fh.write("\n".join(stats) + f"\nscene total {tris}\n")
    print("\n".join(stats))


def _sheet(tiles, out):
    """Stack labelled 1280 x 720 tiles into one sheet (ImageMagick)."""
    import subprocess
    args = ["magick", "montage", "-background", "#120c1a", "-fill", "#f0d8ff", "-pointsize", "17"]
    try:      # ImageMagick's default font draws nothing here: name a real one
        font = subprocess.run(["fc-match", "-f", "%{file}", "sans"], capture_output=True, text=True).stdout.strip()
        if font:
            args += ["-font", font]
    except Exception:
        pass
    for path, label in tiles:
        words, lines, cur = label.split("  |  "), [], ""
        for w in words:
            if len(cur) + len(w) > 125:
                lines.append(cur)
                cur = ""
            cur = (cur + "  |  " if cur else "") + w
        args += ["-label", "\n".join(lines + [cur]), path]
    args += ["-tile", "1x", "-geometry", "1280x720+4+6", out]
    try:
        subprocess.run(args, check=True)
        print("ASSET sheet", out)
    except Exception as e:
        print("asset_garden: montage failed", e)


def _prev_pergola(x, y, length, bays):
    """Preview only: marble posts and a beam for the climbers."""
    for i in range(bays + 1):
        nk.box((0.26, 0.26, 2.7), (x + length * i / bays, y, 0), "marble")
    nk.box((length + 0.5, 0.3, 0.22), (x + length / 2, y, 2.7), "marble")
    return {"tris": 0}


if __name__ == "__main__" and "--preview" in sys.argv:
    _argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv
    _d = _argv[_argv.index("--preview") + 1] if _argv.index("--preview") + 1 < len(_argv) else os.path.join(nk.PREVIEW_DIR, "asset_garden")
    _preview(_d, only=_argv[_argv.index("--only") + 1].split(",") if "--only" in _argv else None)
