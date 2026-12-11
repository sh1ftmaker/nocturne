"""asset_shanty: the parametric pirate-port kit of CORSAIR LAGOON (ramshackle timber waterfront, lantern-lit).

Buildings (all `(x, y, z, yaw=0.0, scale=1.0, group=None, **params) -> dict`):
    shanty       stacked timber waterfront house on piles or a stone foot (mascot door 3.0 x 3.2 m clear)
    tavern       big two-part inn: gabled block + wing with a lit bay window and a roof deck with seats
    warehouse    long gabled shed with loading doors, a hoist lucam and (optional) a quay crane
    lighthouse   striped or stone tower, gallery, lamp room (returns the beam anchor)
    watchtower   timber lookout on braced legs with ladder, roof and flag
    net_loft     open post-and-beam ground floor hung with nets under a closed loft
    boat_shed    open-fronted gabled shed with a rowboat on a cradle and a slip
    crane        treadwheel quay crane with a cargo net (also used by warehouse)
Walkways (WORLD coordinates, no placement arguments):
    boardwalk(path, width=3.2, z=None, piles_to=None, rail="rope", lanterns=8.0, ...)
    trestle_stair(a, b, width=3.0, via=(), ground=None, ...)   timber flights on trestles with landings
    switchback(a, z_top, yaw, flights=3, ...)                  points for a zigzag trestle_stair
    pier(a, b, ...), jetty(a, b, ...)                          decks out over the water
    rope_bridge(a, b, width=3.0, sag=0.6, ...)                 rigid, walkable plank bridge on ropes
Compositions:
    row(points, seed=1, ground=None, water_z=None, side="left", mix=None, ...)   a varied frontage
    cluster(x, y, z, yaw, width=26, depth=14.5, rise=13, ...)   hillside stack: zigzag trestle stair + shanties
    build(x, y, z, yaw, scale, group, kind="shanty", **opts)    ASSETS.md entry point

FRAME. Buildings: (x, y, z) is the MIDDLE OF THE FRONT WALL at FLOOR level (the level of the quay or boardwalk
in front of the door). The body runs back from there; jetties, balconies, awnings and dressing come forward.
yaw follows nk: yaw 0 faces south (-Y), the facing vector is (sin yaw, -cos yaw); local +x is to the right of
someone looking at the front. `piles` metres of cross-braced piles reach DOWN from the floor (z - piles is the
bed); with piles=0 a stone foot goes down `foot` metres. Keep scale 1.0 for true door clearance.
Geometry only, through nk.add (via assetkit.Kit) into `group`. NO colliders, marks, lights or walk surfaces are
written: every result carries what the land needs to add them.

RETURNS (every function; world coordinates, metres)
  tris, footprint (w, d), corners [4 xy] (buildings), height, top (world z of the highest point)
  collider (cx, cy, sx, sy, yaw): the main box;  colliders [(cx, cy, sx, sy, yaw, z0, z1)]: every box (main box,
      rails, stair cheeks) for nk.collider_box(cx, cy, sx, sy, yaw, z0=z0, z1=z1);  props [same]: barrels, crates
  doors [{pos, inside, yaw, width, height}]   mascot doors: 3.0 wide x 3.2 high clear (pos = threshold centre)
  walk [[(x, y, z), ...]]    convex polygons with a height per corner (flat decks, sloped stair quads): nk.walk
  lanterns [(x, y, z)]       glass centres of every modelled lantern: put nklight pools / halos there
  bulb_rows [[(x, y, z), ...]]   polylines for nklight.bulbs / festoon (string lights; NOT modelled as geometry)
  signs [{pos, yaw, w, h, emblem}]   hanging boards (both faces painted; add nk.sign text if wanted)
  anchors {name: ...}        per function: seats, deck, beam, lookout, flag, smoke, boat, hook, entry, exit ...
  params                     the resolved parameters

SHANTY parameters (anything not given is drawn from `seed`; same seed = same house; bays/storeys/piles are
ADDED, never stretched)
  width 5..12  depth 5..10  storeys 1..4  ground_h 3.9..4.6 (door needs 3.9)  storey_h 2.5..3.1
  piles 0..6 (2.0)  m of piles under the floor (bents every <= 3.2 m, X-braced in 3 m tiers); 0 = stone foot
  foot 0.3..3 (0.6) stone foot depth when piles = 0     porch 0..4 (0) plank deck in front (returned as walk)
  jetty 0..0.8 each upper storey steps out   shrink 0..0.4 each upper storey narrows   drift -1..1 to which side
  skew 0..6 deg yaw of each upper storey     tilt 0..3 deg lean of each upper storey
  roof gable | side | lean | lean_back | lean_left | lean_right | hip | sail   (sail = roof deck under sailcloth)
  pitch 0.3..1.2  overhang 0.3..0.9  sag 0..0.3  beak 0..0.8  ridge_shift -0.15..0.15  patch 0..0.4 (patched share)
  colors name or [name per storey]: teal | rust | ochre | tar     wall_style plank | clap | shingle (or a list)
  roof_color crimson | wine | rust | slate | tar     trim (shutters, door leaves) teal | rust | ochre | tar | bone
  windows 1..5 per upper storey front (default from width)   side_windows 0..3   crook 0..8 deg   shutters 0..1
  arch bool (pointed panes)   door_x m (clamped)   awning None | crimson | sail | teal | stripe (cloth over the door)
  balcony None | front (storey `balcony_storey`), rope rails   stair None | left | right (outside stair, 1.2 m,
  decorative)   ladder bool   lanterns 0..3   sign None | fish | anchor | mug | skull   sign_side -1 | 1
  nets 0..3  barrels 0..6  crates 0..5  chimney None | pipe | stack   back_detail bool
  party (left, right) bools: blank flush side, no overhang   mirror bool   lod 0 (2k..4k tris) | 1 (< 600)
  budget (lo, hi) = (2000, 4000) at lod 0: dressing is added or dropped to land inside (None = off)
TAVERN  width 12..20 (16) depth 9..14 (11) storeys 2..3 (2) ground_h 4.2..4.8 storey_h 2.8..3.3 wing 0.35..0.55
  bay_w 3.5..6 (4.6) lit bay window   tables 2..8 (auto) on the roof deck (seats returned)   stair None | side
  (3 m trestle flight up to the deck, returned as walk)   sign emblem (mug)   piles / foot / colors / roof_color
WAREHOUSE  width 12..24 (18; a loading bay per ~4.5 m) depth 8..12 (9) eave 4.6..6 (5.2) pitch 0.6..0.9
  doors 1..5 (auto)  open index of the open (mascot) door  loft bool (lucam + hoist beam)  crane None|left|right
LIGHTHOUSE height 8..20 (14)  style striped | stone | white  bands (auto, one per ~2.2 m)  base_r (auto)
  taper 0.5..0.8 (0.62)  foot 0..4 rock plinth  shed bool  -> anchors beam {pos, yaw}, gallery, circle (cx, cy, r)
WATCHTOWER height 6..14 (9) platform floor  top 2.6..4 (3.2)  splay 0.08..0.25  roof pyramid | sail | None
  ladder left | right | back  flag bool  -> anchors lookout, flag
NET_LOFT / BOAT_SHED  width 5..10  depth 5..10  clear 3.3..4 (open storey)  loft bool  roof  boat bool  nets
  slip 0..8 m of slip rails in front (boat_shed)  -> walk (the open floor), anchors boat
BOARDWALK path [(x, y) or (x, y, z)], width 3..8, z, piles_to (callable (x, y) -> bed z, or a z, None = no piles),
  rail rope | timber | None, sides (left, right), lanterns spacing m (6; 0 = none), ends (start, end) closed?,
  openings [(x, y)] rail left out within width/2 + 0.4 of each (where stairs and branches join)
TRESTLE_STAIR a, b (x, y, z); via [(x, y, z)]: equal z between neighbours = a landing deck, else a flight;
  without via, landings are inserted every `flight_rise` (3.6) m of height. width 3.0 (mascots 2.45), rise 0.17,
  ground callable / z / None (= foot level), rail, lanterns bool
ROPE_BRIDGE a, b, width 3.0, sag 0.3..1.5 (0.6), rail_h 1.1, portals bool
ROW points (2D frontage polyline), side left | right, ground (x, y) -> z, water_z, gap (lo, hi) party gaps,
  mix {"shanty": 1, "net_loft": .15, ...}, storeys (lo, hi), count; neighbours never share wall colour or roof
CLUSTER width 18..40, depth 12..24, rise 6..18, flights 2..4 (auto), houses, ground callable (local or world)

Preview: blender -b --factory-startup -P blender/scripts/asset_shanty.py -- --preview <dir> [--only a,b]

SECOND PASS (additive; old calls keep working, the default look changed):
  shanty  dormers 0..3 (seeded 0-2; gable / side roofs), half_timber None | False | "upper" | "all" (plaster infill
          with sill rails, studs and braces; seeded on ~45 %), strings True (bulb_rows along gable and eave),
          plants 0..n (pot plants and climbers from asset_garden when importable; out["plants"] = their tris, not
          counted against `budget`); roofs are steeper (pitch 1.2), overhang 0.6-1.0, ridges sag 0.2-0.42.
  tavern  balconies 0..3 (posted gallery, storey balcony, gable balcony), tower True (snug on the deck),
          half_timber True, dormers 2, bay_w None (= up to 6.4), plants.
  cluster density, stairs, budget, half_timber, plants, openings; returns stairs, houses, plants.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import assetkit as AK  # noqa: E402
from assetkit import Kit, to_world  # noqa: E402
from mathutils import Vector  # noqa: E402

V = Vector
PI, TAU = math.pi, math.tau
DOOR_W, DOOR_H = 3.0, 3.2          # mascot clearance (mascots are 2.45 m)
WALK_W = 3.0


# ------------------------------------------------------------------ materials
def _m(name, col, rough=0.85, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    """Preview-only materials (never in a land's GLB)."""
    return nk.mat_def("shanty_" + name, col, rough, metal, emit, strength, alpha)


# The kit uses NINE library names (docs/materials/AUTHORING.md) and two light names; tints are ROLES of a
# family (light / dark / ...), which nkmat.consolidate() folds into one material at export:
#   planks_lagoon, planks_lagoon_teal, planks_lagoon_rust, planks_lagoon_amber, shingles_lagoon, boardwalk_lagoon,
#   plaster_lagoon, rubble_lagoon, canvas_plain_crimson  +  window_warm, lantern   (rock_lagoon: previews only)
def _lib(family, variant=None, land="lagoon"):
    try:
        import nkmat
        return nkmat.get(family, land=land, variant=variant)
    except Exception:  # noqa: BLE001  (no table: still a valid library name)
        return "_".join(x for x in (family, land, variant) if x)


def _tri(family, color=None):
    """[base, light, dark] of a family (and colour): the 50 / 30 / 20 weathering mix."""
    return [_lib(family, "_".join(x for x in (color, role) if x) or None) for role in (None, "light", "dark")]


WALLS = {   # three weathered shades each: boards are picked 50 / 30 / 20
    "teal": _tri("planks", "teal"),
    "rust": _tri("planks", "rust"),
    "ochre": _tri("planks", "amber"),
    "tar": [_lib("planks", "dark"), _lib("planks"), _lib("planks", "dark")],
}
WALL_NAMES = tuple(WALLS)
_SH = {r: _lib("shingles", r) for r in (None, "light", "dark", "alt")}
ROOFS = {   # one family: the roof colours are role mixes of the land's crimson shingle
    "crimson": [_SH[None], _SH["light"], _SH["dark"]],
    "wine": [_SH["alt"], _SH[None], _SH["dark"]],
    "rust": [_SH["dark"], _SH[None], _SH["alt"]],
    "slate": [_SH["dark"], _SH["alt"], _SH["dark"]],
    "tar": [_SH["dark"], _SH["dark"], _SH["alt"]],
}
ROOF_NAMES = tuple(ROOFS)
TIMBER = _lib("planks", "dark")
BEAM = TIMBER
DECKS = _tri("boardwalk")
PALE = DECKS[1]
PILE = _lib("planks")
UNDER = TIMBER
ROPE = DECKS[1]
PLASTER = [_lib("plaster", "warm"), _lib("plaster"), _lib("plaster", "dark")]     # half-timber infill
CANVAS = [_lib("plaster", "light"), _lib("plaster"), _lib("plaster", "light")]    # salt-white sailcloth
_CR = [_lib("canvas", v, land=None) for v in ("plain_crimson", "plain_crimson_dark", "plain_crimson_light")]
CLOTH = {"sail": CANVAS, "crimson": _CR, "teal": WALLS["teal"], "stripe": [_CR[0], CANVAS[0], _CR[0]]}
STONE = _lib("rubble")
STONE_B = _lib("rubble", "light")
LIME = CANVAS[0]
TIN = _lib("rubble", "dark")
IRON = TIMBER
BONE = CANVAS[0]
NETM = STONE
CORK = WALLS["rust"][1]
BARREL = PILE
FLAGM = _CR[0]
ROCK = _lib("rock")
# lit by the runtime BY NAME (docs/light/AUTHORING.md): window = lit pane, lantern = point glow
WINDOW = WINDOW2 = LAMPROOM = "window_warm"                                    # nk's shared lit pane
LANTERN = nk.mat_def("lantern", "#ffe0a0", 0.4, 0.0, "#ffb450", 3.0)
DOORGLOW = WINDOW           # the lit back wall of a room seen through an open door
DOORDIM = INSIDE = TIMBER   # the dark of that room
TRIMS = {"teal": WALLS["teal"][1], "rust": WALLS["rust"][1], "ochre": WALLS["ochre"][1], "tar": WALLS["tar"][0], "bone": BONE}


def _lerp(a, b, t):
    return a + (b - a) * t


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _zfun(g, default=None):
    """A ground argument (callable (x, y) -> z, a number, or None) as a callable (or None)."""
    if g is None:
        return (lambda _x, _y: default) if default is not None else None
    if callable(g):
        return g
    return lambda _x, _y: float(g)


# ------------------------------------------------------------------ the kit: timber primitives
class K(Kit):
    """assetkit.Kit plus the shanty vocabulary. Records (colliders, doors, walk, lanterns, bulb rows, signs, anchors)
    are stored in asset-local coordinates through self.at() and converted once by _finish()."""

    def __init__(self, lod=0, seed=1):
        super().__init__()
        self.lod = lod
        self.roofdet = 1.0
        self.rnd = random.Random(int(seed) * 2654435761 % (1 << 31))
        self.res = dict(colliders=[], props=[], doors=[], walk=[], lanterns=[], bulb_rows=[], signs=[], anchors={})
        self.clear = []

    # -- keep_clear: walks no post may stand on
    def set_clear(self, zones, width=3.2):
        """zones: polygons [(x, y) or (x, y, z), ...] (3+ points) and / or centre lines (2 points, `width` clear)."""
        self.clear = []
        for zn in zones or ():
            pts = [tuple(float(v) for v in q) for q in zn]
            if len(pts) < 2:
                continue
            zz = max(q[2] for q in pts) if all(len(q) > 2 for q in pts) else None
            self.clear.append((len(pts) > 2, [(q[0], q[1]) for q in pts], zz, width / 2 + 0.15))

    def blocked(self, x, y, zdeck):
        for poly, pts, zz, hw in self.clear:
            if zz is not None and zdeck < zz + 0.3:
                continue        # that walk is not under this deck
            n = len(pts)
            inside, dmin = False, 1e9
            for i in range(n if poly else 1):
                (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
                if poly and ((y0 > y) != (y1 > y)) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
                    inside = not inside
                dx, dy = x1 - x0, y1 - y0
                t = _clamp(((x - x0) * dx + (y - y0) * dy) / max(1e-9, dx * dx + dy * dy), 0.0, 1.0)
                dmin = min(dmin, math.hypot(x - x0 - dx * t, y - y0 - dy * t))
            if inside or dmin < (0.25 if poly else hw):
                return True
        return False

    def foot(self, p, out, zdeck, inner=1.6, reach=9.0):
        """Where the pile under the deck point p may stand: p itself, or the nearest clear point along the bent
        line (`out` = unit vector away from the deck's middle; at most `inner` inwards, `reach` outwards).
        Returns (point or None, moved)."""
        if not self.clear or not self.blocked(p.x, p.y, zdeck):
            return p, False
        s_ = 0.25
        while s_ <= reach:
            for sg in (1, -1):
                if sg < 0 and s_ > inner:
                    continue
                q = p + out * (s_ * sg)
                if not self.blocked(q.x, q.y, zdeck):
                    return q, True
            s_ += 0.25
        return None, True

    # -- records
    def L(self, p):
        q = self.at(p)
        return (q.x, q.y, q.z)

    def rec_walk(self, pts):
        self.res["walk"].append([self.L(p) for p in pts])

    def rec_box(self, a, b, thick, z0, z1, key="colliders"):
        """A collider along the segment a-b (current frame)."""
        a, b = self.at(a), self.at(b)
        d = b - a
        if d.xy.length < 0.05:
            return
        self.res[key].append(((a.x + b.x) / 2, (a.y + b.y) / 2, d.xy.length, thick, math.atan2(d.y, d.x), z0, z1))

    def rec_rect(self, c, sx, sy, z0, z1, key="colliders", yaw=0.0):
        q = self.at((c[0], c[1], 0))
        self.res[key].append((q.x, q.y, sx, sy, yaw, z0, z1))

    def anchor(self, name, value):
        self.res["anchors"].setdefault(name, []).append(value)

    # -- basics
    def face(self, pts, mat):
        out = []
        for p in pts:
            p = V(p)
            if not out or (p - out[-1]).length > 1e-4:
                out.append(p)
        if len(out) > 2 and (out[0] - out[-1]).length <= 1e-4:
            out.pop()
        if len(out) >= 3:
            self.add(out, [list(range(len(out)))], mat)

    def timber(self, a, b, t=0.18, mat=TIMBER, caps=False):
        """Square timber of side t between two points."""
        self.rod(a, b, t * 0.7071, mat, 4, caps=caps)

    def pole(self, a, b, r=0.16, mat=PILE, caps=True):
        self.rod(a, b, r, mat, 4 if self.lod else 6, caps=caps and not self.lod)

    def rope(self, a, b, sag=0.15, r=0.028, mat=ROPE, n=4):
        a, b = V(a), V(b)
        if self.lod:
            return self.rod(a - V((0, 0, sag * 0.6)), b - V((0, 0, sag * 0.6)), r * 1.3, mat, 3)
        pts = [a.lerp(b, i / n) - V((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
        self.tube(pts, r, mat, 3)

    def rect(self, x0, x1, z0, z1, y, mat):
        """Flat panel in the local XZ plane at depth y, facing -y."""
        x0, x1 = min(x0, x1), max(x0, x1)
        self.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat)

    def lantern(self, p, size=1.0, hang=0.0, record=True):
        """A lantern hanging from p (the hook). Returns the glass centre (asset-local)."""
        x, y, z = p
        if hang and not self.lod:
            self.rod((x, y, z), (x, y, z - hang), 0.014, IRON, 3)
        z -= hang
        r, h = 0.15 * size, 0.36 * size
        zc = z - 0.1 * size - h / 2
        if self.lod:
            self.bulb((x, y, zc), r * 1.6, LANTERN)
        else:
            self.cyl((x, y, zc - h / 2), r * 0.85, h, LANTERN, seg=6, r2=r, cap=True, bottom=True)
            self.cyl((x, y, zc + h / 2), r * 1.55, 0.14 * size, IRON, seg=6, r2=0.0)
            self.cyl((x, y, zc - h / 2 - 0.04 * size), r, 0.04 * size, IRON, seg=6, cap=False, bottom=True)
        c = self.L((x, y, zc))
        if record:
            self.res["lanterns"].append(c)
        return c

    def bracket_lantern(self, p, out=0.9, side=0.0, size=1.0):
        """Iron bracket from the wall point p along -y (and `side` along x) with a hanging lantern."""
        x, y, z = p
        tip = (x + side, y - out, z)
        if not self.lod:
            self.rod(p, tip, 0.035, IRON, 4)
            self.rod((x, y, z - 0.45), (x + side * 0.7, y - out * 0.7, z), 0.025, IRON, 3)
        return self.lantern(tip, size, hang=0.12)

    def barrel(self, p, r=0.36, h=0.95, mat=BARREL):
        x, y, z = p
        seg = 5 if self.lod else 7
        self.cyl((x, y, z), r * 0.84, h / 2, mat, seg=seg, r2=r, cap=False)
        self.cyl((x, y, z + h / 2), r, h / 2, mat, seg=seg, r2=r * 0.84, cap=True)
        if not self.lod:
            self.cyl((x, y, z + h * 0.2), r * 0.97, 0.06, IRON, seg=seg, r2=r * 1.0, cap=False)
            self.cyl((x, y, z + h * 0.74), r * 1.0, 0.06, IRON, seg=seg, r2=r * 0.97, cap=False)

    def crate(self, p, s=0.8, yaw=0.0, mat=None):
        mat = mat or (PALE if self.rnd.random() < 0.5 else DECKS[1])
        self.box(p, (s, s, s * 0.8), mat, yaw=yaw)
        if not self.lod:
            self.box((p[0], p[1], p[2] + s * 0.8), (s * 1.06, s * 1.06, 0.05), DECKS[2], yaw=yaw)

    def props(self, x0, x1, y, z, barrels, crates, keep_out=()):
        """Barrels and crates scattered along the strip x0..x1 at depth y (their middle); keep_out [(xa, xb)]."""
        rnd = self.rnd
        todo = ["b"] * barrels + ["c"] * crates
        rnd.shuffle(todo)
        x = x0 + 0.5
        for kind in todo:
            for _ in range(8):
                hit = [k for k in keep_out if k[0] - 0.55 < x < k[1] + 0.55]
                if not hit:
                    break
                x = hit[0][1] + 0.6
            if x > x1 - 0.45:
                break
            yy = y + rnd.uniform(-0.12, 0.12)
            if kind == "b":
                self.barrel((x, yy, z), rnd.uniform(0.32, 0.4), rnd.uniform(0.85, 1.05))
                if rnd.random() < 0.3 and not self.lod:
                    self.barrel((x + 0.1, yy + 0.05, z + 0.98), 0.3, 0.8)
                sz = 0.8
            else:
                s = rnd.uniform(0.65, 0.95)
                self.crate((x, yy, z), s, rnd.uniform(-0.4, 0.4))
                if rnd.random() < 0.4 and not self.lod:
                    self.crate((x + 0.08, yy, z + s * 0.85), s * 0.7, rnd.uniform(-0.6, 0.6))
                sz = s + 0.1
            self.rec_rect((x, yy), sz, sz, z, z + 1.1, key="props")
            x += sz + rnd.uniform(0.05, 0.7)

    def net(self, a, b, drop=1.6, n=7, floats=True, out=(0, -0.05, 0)):
        """A fishing net draped from the line a-b, hanging `drop`, as a diamond lattice of thin strips."""
        if self.lod:
            return
        a, b, o = V(a), V(b), V(out)
        rnd = self.rnd

        def pt(u, v):   # u along, v down (0..1), scalloped bottom, bellied out
            q = a.lerp(b, u) - V((0, 0, drop * v * (0.78 + 0.22 * math.sin(PI * u)) + 0.25 * math.sin(PI * u) * (1 - v)))
            return q + o * (1 + 3 * math.sin(PI * v))
        wv = (b - a).normalized() * 0.022
        for i in range(-n, n):
            for d in (1, -1):
                u0, u1 = i / n, (i + n) / n
                if d < 0:
                    u0, u1 = u1, u0
                # clip the diagonal to 0..1
                t0 = max(0.0, (0 - u0) / (u1 - u0) if u1 != u0 else 0, (1 - u0) / (u1 - u0) if (u1 - u0) < 0 else 0)
                t1 = min(1.0, (1 - u0) / (u1 - u0) if (u1 - u0) > 0 else 1, (0 - u0) / (u1 - u0) if (u1 - u0) < 0 else 1)
                if t1 - t0 < 0.05:
                    continue
                p0, p1 = pt(_lerp(u0, u1, t0), t0), pt(_lerp(u0, u1, t1), t1)
                self.face([p0 - wv, p0 + wv, p1 + wv, p1 - wv], NETM)
        self.rope(a, b, 0.25, 0.022, ROPE, 3)
        if floats:
            for i in range(n + 1):
                if rnd.random() < 0.6:
                    self.bulb(pt(i / n, 1.0), 0.07, CORK)

    def sign(self, p, out=1.3, emblem="fish", w=1.1, h=0.75, mat=None):
        """A board hanging from an iron bracket that sticks out of the wall point p along -y; faces +-x."""
        x, y, z = p
        mat = mat or DECKS[2]
        yc, zb = y - out * 0.56, z - 0.2 - h
        if not self.lod:
            self.rod(p, (x, y - out, z), 0.04, IRON, 4)
            self.rod((x, y, z - 0.55), (x, y - out * 0.75, z), 0.028, IRON, 3)
            for dy in (-w * 0.38, w * 0.38):
                self.rod((x, yc + dy, z), (x, yc + dy, zb + h), 0.014, IRON, 3)
        self.box((x, yc, zb), (0.07, w, h), mat, open_bottom=False)
        zc = zb + h / 2
        su, sv = w * 0.4, h * 0.38
        shapes = {
            "fish": [[(-0.95, 0), (-0.5, 0.55), (0.2, 0.7), (0.7, 0.3), (0.5, 0), (0.7, -0.3), (0.2, -0.7), (-0.5, -0.55)],
                     [(0.5, 0), (1.0, 0.6), (0.85, 0), (1.0, -0.6)]],
            "anchor": [[(-0.1, -0.7), (0.1, -0.7), (0.1, 0.8), (-0.1, 0.8)], [(-0.5, 0.45), (0.5, 0.45), (0.5, 0.62), (-0.5, 0.62)],
                       [(-0.8, -0.2), (-0.6, -0.2), (0, -0.7), (0, -0.95)], [(0.8, -0.2), (0.6, -0.2), (0, -0.7), (0, -0.95)]],
            "mug": [[(-0.55, -0.8), (0.35, -0.8), (0.35, 0.5), (-0.55, 0.5)], [(0.35, 0.25), (0.8, 0.25), (0.8, -0.45), (0.35, -0.45)],
                    [(-0.65, 0.5), (0.45, 0.5), (0.3, 0.9), (-0.2, 0.95), (-0.6, 0.85)]],
            "skull": [[(-0.6, -0.1), (-0.35, -0.45), (0.35, -0.45), (0.6, -0.1), (0.6, 0.5), (0.3, 0.9), (-0.3, 0.9), (-0.6, 0.5)],
                      [(-0.3, -0.9), (0.3, -0.9), (0.3, -0.45), (-0.3, -0.45)]],
        }
        for sgn in (1, -1):
            for poly in shapes.get(emblem, shapes["fish"]):
                self.face([(x + sgn * 0.045, yc + sgn * u * su, zc + v * sv) for u, v in (poly if sgn > 0 else poly[::-1])], BONE)
            if emblem == "skull" and not self.lod:
                for ex in (-0.28, 0.28):
                    self.face([(x + sgn * 0.05, yc + (ex + du) * su, zc + (0.3 + dv) * sv)
                               for du, dv in ((-0.15, -0.18), (0.15, -0.18), (0.15, 0.18), (-0.15, 0.18))][::sgn], TIMBER)
        self.res["signs"].append(dict(pos=self.L((x, yc, zc)), yaw=PI / 2, w=w, h=h, emblem=emblem))

    # -- walls
    def wall(self, a, b, z0, z1, mats, style="plank", holes=(), top=None, cuts=(), ragged=0.08):
        """Boarded wall from a to b (x, y); the OUTSIDE is on the right of a -> b. holes [(u0, u1, z_lo, z_hi)] in
        metres along the wall; top: u -> z for a raked top (then boards are vertical); cuts: forced board joints."""
        ax, ay = a
        bx, by = b
        L = math.hypot(bx - ax, by - ay)
        if L < 0.05:
            return
        tx, ty = (bx - ax) / L, (by - ay) / L
        nx, ny = ty, -tx
        rnd = self.rnd

        def P(u, z, o=0.0):
            return (ax + tx * u + nx * o, ay + ty * u + ny * o, z)
        zt = top or (lambda _u: z1)
        fixed = sorted({0.0, L, *[_clamp(c, 0.0, L) for h in holes for c in h[:2]], *[_clamp(c, 0.0, L) for c in cuts]})

        def spans(u0, u1):
            um = (u0 + u1) / 2
            z, out = z0, []
            for h in sorted((h for h in holes if h[0] - 1e-6 <= um <= h[1] + 1e-6), key=lambda h: h[2]):
                if h[2] > z + 0.04:
                    out.append((z, h[2]))
                z = max(z, h[3])
            out.append((z, None))
            return out

        def col():
            r = rnd.random()
            return mats[0] if r < 0.5 else mats[1] if r < 0.8 else mats[2]
        if self.lod or style == "flat":
            for u0, u1 in zip(fixed, fixed[1:]):
                for q0, q1 in spans(u0, u1):
                    self.face([P(u0, q0), P(u1, q0), P(u1, zt(u1) if q1 is None else q1), P(u0, zt(u0) if q1 is None else q1)], mats[0])
            return
        if style == "plank" or top is not None:
            for f0, f1 in zip(fixed, fixed[1:]):
                n = max(1, round((f1 - f0) / rnd.uniform(0.36, 0.52)))
                for i in range(n):
                    u0, u1 = f0 + (f1 - f0) * i / n, f0 + (f1 - f0) * (i + 1) / n
                    o, m = rnd.uniform(0, 0.03), col()
                    for q0, q1 in spans(u0, u1):
                        lo = q0 - (rnd.uniform(0, ragged) if q0 == z0 else 0)
                        self.face([P(u0, lo, o), P(u1, lo, o), P(u1, zt(u1) if q1 is None else q1, o),
                                   P(u0, zt(u0) if q1 is None else q1, o)], m)
            return
        clap = style == "clap"
        rh = rnd.uniform(0.3, 0.38) if clap else rnd.uniform(0.4, 0.5)
        zc = sorted({z0, z1, *[c for h in holes for c in h[2:] if z0 < c < z1]})
        for q0, q1 in zip(zc, zc[1:]):
            nr = max(1, round((q1 - q0) / rh))
            for j in range(nr):
                r0, r1 = q0 + (q1 - q0) * j / nr, q0 + (q1 - q0) * (j + 1) / nr
                for f0, f1 in zip(fixed, fixed[1:]):
                    um = (f0 + f1) / 2
                    if any(h[0] - 1e-6 <= um <= h[1] + 1e-6 and h[2] - 1e-6 <= (r0 + r1) / 2 <= h[3] + 1e-6 for h in holes):
                        continue
                    n = max(1, round((f1 - f0) / (rnd.uniform(1.8, 3.2) if clap else rnd.uniform(0.7, 1.05))))
                    for i in range(n):
                        u0, u1 = f0 + (f1 - f0) * i / n, f0 + (f1 - f0) * (i + 1) / n
                        d = 0.0 if clap else rnd.uniform(0, 0.08)
                        self.face([P(u0, r0 - d, 0.05 if clap else 0.075), P(u1, r0 - d, 0.05 if clap else 0.075),
                                   P(u1, r1, 0.004), P(u0, r1, 0.004)], col())

    def window(self, a, b, u, zc, w=0.9, h=1.3, crook=0.0, shutters=0, arch=False, trim=None, mat=None):
        """A lit window on the wall a -> b (outside on the right) centred u metres along it at height zc.
        The pane is its own island of emissive faces (a `window` material: the runtime lights it)."""
        ax, ay = a
        L = math.hypot(b[0] - ax, b[1] - ay)
        tx, ty = (b[0] - ax) / L, (b[1] - ay) / L
        mat = mat or (WINDOW if self.rnd.random() < 0.65 else WINDOW2)
        trim = trim or TIMBER
        with self.push(pos=(ax + tx * u, ay + ty * u, zc), yaw=math.atan2(ty, tx), rot=(0, math.radians(crook), 0)):
            if self.lod:
                self.rect(-w / 2 - 0.09, w / 2 + 0.09, -h / 2 - 0.09, h / 2 + 0.09, -0.03, TIMBER)
                self.rect(-w / 2, w / 2, -h / 2, h / 2, -0.05, mat)
                return
            self.box((0, -0.05, -h / 2 - 0.1), (w + 0.2, 0.1, h + 0.2), TIMBER, open_back=True)
            y = -0.105
            if arch:
                s = 0.3 * w
                self.face([(-w / 2, y, -h / 2), (w / 2, y, -h / 2), (w / 2, y, h / 2 - s), (w * 0.28, y, h / 2 - 0.07 * w),
                           (0, y, h / 2), (-w * 0.28, y, h / 2 - 0.07 * w), (-w / 2, y, h / 2 - s)], mat)
            else:
                self.rect(-w / 2, w / 2, -h / 2, h / 2, y, mat)
            self.rect(-0.03, 0.03, -h / 2, h / 2, y - 0.012, TIMBER)
            self.rect(-w / 2, w / 2, h * 0.12, h * 0.12 + 0.05, y - 0.012, TIMBER)
            if w > 1.3:
                for xx in (-w / 4, w / 4):
                    self.rect(xx - 0.025, xx + 0.025, -h / 2, h / 2, y - 0.012, TIMBER)
            self.box((0, -0.13, -h / 2 - 0.2), (w + 0.4, 0.26, 0.08), BEAM, open_back=True)
            for sg in (-1, 1):
                if shutters <= 0 or (shutters == 1 and sg > 0):
                    continue
                x0 = sg * (w / 2 + 0.11)
                x1 = x0 + sg * w * 0.5
                droop = self.rnd.uniform(-0.12, 0.02)
                ya = -0.035 - (0.22 if self.rnd.random() < 0.3 else 0.0)
                pts = [(x0, -0.035, -h / 2), (x1, ya, -h / 2 + droop), (x1, ya, h / 2 + droop), (x0, -0.035, h / 2)]
                self.face(pts if sg > 0 else pts[::-1], trim)
                for zz in (-h * 0.3, h * 0.3):
                    q = [(x0, -0.05, zz - 0.04), (x1, ya - 0.015, zz - 0.04 + droop), (x1, ya - 0.015, zz + 0.04 + droop), (x0, -0.05, zz + 0.04)]
                    self.face(q if sg > 0 else q[::-1], TIMBER)

    def door(self, a, b, u, z0=0.0, w=DOOR_W, h=DOOR_H, depth=1.5, trim=None, record=True):
        """The mascot doorway (w x h CLEAR) in the wall a -> b at u (its middle): lit recess, folded leaves, frame.
        The wall itself must leave the hole (u - w/2, u + w/2, z0, z0 + h)."""
        ax, ay = a
        L = math.hypot(b[0] - ax, b[1] - ay)
        tx, ty = (b[0] - ax) / L, (b[1] - ay) / L
        trim = trim or PALE
        with self.push(pos=(ax + tx * u, ay + ty * u, z0), yaw=math.atan2(ty, tx)):
            depth = max(depth, 2.3)
            lx, lz0, lz1 = w / 2 - 0.55, 1.5, h - 0.45
            if self.lod:
                self.quad((-w / 2, 0.06, 0), (w / 2, 0.06, 0), (w / 2, 0.06, h), (-w / 2, 0.06, h), INSIDE)
                self.quad((-lx, 0.05, lz0), (lx, 0.05, lz0), (lx, 0.05, lz1), (-lx, 0.05, lz1), DOORGLOW)
            else:       # a dark room 2.3 m deep; only the top of its back wall is lit, a counter and shelves stand against it
                self.quad((-w / 2, depth, 0), (w / 2, depth, 0), (w / 2, depth, h), (-w / 2, depth, h), INSIDE)
                self.quad((-lx, depth - 0.02, lz0), (lx, depth - 0.02, lz0), (lx, depth - 0.02, lz1), (-lx, depth - 0.02, lz1), DOORGLOW)
                self.quad((-w / 2, 0, 0), (-w / 2, depth, 0), (-w / 2, depth, h), (-w / 2, 0, h), INSIDE)
                self.quad((w / 2, depth, 0), (w / 2, 0, 0), (w / 2, 0, h), (w / 2, depth, h), INSIDE)
                self.quad((-w / 2, 0, h), (-w / 2, depth, h), (w / 2, depth, h), (w / 2, 0, h), INSIDE)
                self.quad((-w / 2, 0, 0.012), (w / 2, 0, 0.012), (w / 2, depth, 0.012), (-w / 2, depth, 0.012), DECKS[2])
                self.box((0.25, depth - 0.75, 0), (w * 0.62, 0.5, 1.08), TIMBER)                 # the counter
                self.box((0.25, depth - 0.75, 1.08), (w * 0.68, 0.62, 0.07), DECKS[2])
                for zz, x0, x1 in ((1.85, -lx, lx * 0.35), (2.4, -lx * 0.5, lx)):                # shelves with jars, in silhouette
                    self.box(((x0 + x1) / 2, depth - 0.16, zz), (x1 - x0, 0.24, 0.06), TIMBER)
                    for j in range(3):
                        xx = x0 + (x1 - x0) * (j + 0.6) / 3.4
                        self.box((xx, depth - 0.16, zz + 0.06), (0.16, 0.16, 0.2 + 0.09 * ((j * 7) % 3)), TIMBER)
                self.box((-w / 2 + 0.5, depth - 0.45, 0), (0.7, 0.6, 0.75), TIMBER)              # a crate by the jamb
                for sg in (-1, 1):      # leaves folded back against the jambs, battened
                    x = sg * (w / 2 - 0.05)
                    q = [(x, 0.08, 0.05), (x, depth - 0.08, 0.05), (x, depth - 0.08, h - 0.08), (x, 0.08, h - 0.08)]
                    self.face(q if sg < 0 else q[::-1], trim)
                    for zz in (0.5, h - 0.6):
                        q = [(x - sg * 0.02, 0.08, zz), (x - sg * 0.02, depth - 0.08, zz), (x - sg * 0.02, depth - 0.08, zz + 0.14),
                             (x - sg * 0.02, 0.08, zz + 0.14)]
                        self.face(q if sg < 0 else q[::-1], TIMBER)
                    self.timber((sg * (w / 2 + 0.15), -0.04, 0), (sg * (w / 2 + 0.15), -0.04, h + 0.12), 0.28, BEAM)
                self.timber((-w / 2 - 0.55, -0.06, h + 0.17), (w / 2 + 0.55, -0.06, h + 0.17), 0.3, BEAM, caps=True)
            if record:
                self.res["doors"].append(dict(pos=self.L((0, -0.02, 0)), inside=self.L((0, depth, 0)), yaw=0.0, width=w, height=h))
                # where the room's light falls on the floor outside: L.window_spill(a, b, z) / a glow at pos
                self.anchor("door_spill", dict(pos=self.L((0, -1.1, 0.03)), a=self.L((-w / 2 + 0.2, -0.1, 0.03)),
                                               b=self.L((w / 2 - 0.2, -0.1, 0.03)), yaw=0.0, reach=2.2))

    # -- roofs
    def slope(self, e0, e1, r1, r0, mats, nu=4, nv=6, sag=0.12, dip=0.08, lift=0.07, ragged=0.12, patch=0.12,
              under=UNDER, stripe=False):
        """One roof plane as stepped shingle courses. e0-e1 is the eave, r0-r1 the ridge (r0 above e0); r0 == r1
        makes a hip triangle. Cells are coloured from `mats` with patched blocks; the eave is ragged."""
        e0, e1, r1, r0 = V(e0), V(e1), V(r1), V(r0)
        n = (e1 - e0).cross(r0 - e0)
        if n.length < 1e-6:
            return
        n.normalize()
        flip = n.z < 0
        if flip:
            n = -n
        if self.lod:
            nu, nv, lift, ragged = 1, 1, 0.0, 0.0
        else:
            nu, nv = max(1, round(nu * self.roofdet)), max(1, round(nv * self.roofdet))
        rnd = self.rnd
        down = ((e0 - r0) + (e1 - r1))
        down.normalize()

        def S(u, v):
            p = r0.lerp(r1, u).lerp(e0.lerp(e1, u), v)
            p.z -= sag * math.sin(PI * u) * (1 - 0.6 * v) + dip * math.sin(PI * v)
            return p
        blocks = {}
        for j in range(nv):
            v0, v1 = j / nv, (j + 1) / nv
            us = [i / nu for i in range(nu + 1)] if (j % 2 == 0 or nu < 2) else [0.0] + [(i + 0.5) / nu for i in range(nu)] + [1.0]
            for i in range(len(us) - 1):
                key = (int(us[i] * nu * 0.5 + 0.01), j // 2)
                if key not in blocks:
                    blocks[key] = rnd.choice(PATCHES) if rnd.random() < patch else None
                if stripe:
                    mat = mats[i % 2]
                else:
                    r = rnd.random()
                    mat = blocks[key] or (mats[0] if r < 0.5 else mats[1] if r < 0.8 else mats[2])
                tl, tr = S(us[i], v0), S(us[i + 1], v0)
                vo = v1 + (0.3 / nv if lift else 0.0)          # each course laps over the next: no gaps from above
                bl, br = S(us[i], vo) + n * lift, S(us[i + 1], vo) + n * lift
                if j == nv - 1 and ragged:
                    bl = bl + down * rnd.uniform(0, ragged)
                    br = br + down * rnd.uniform(0, ragged)
                q = [bl, br, tr, tl]
                self.face(q[::-1] if flip else q, mat)
        if under and not self.lod:      # the soffit follows the sag, a hand below the courses
            mu = max(2, min(nu, 5))
            for i in range(mu):
                for j in range(2):
                    q = [S(i / mu, (j + 1) / 2) - n * 0.09, S((i + 1) / mu, (j + 1) / 2) - n * 0.09,
                         S((i + 1) / mu, j / 2) - n * 0.09, S(i / mu, j / 2) - n * 0.09]
                    self.face(q if flip else q[::-1], under)

    # -- substructure
    def deck(self, x0, x1, y0, y1, z=0.0, thick=0.24, board=0.6):
        """Plank deck (boards run along y), with a fascia all round."""
        n = 1 if self.lod else max(1, round((x1 - x0) / board))
        for i in range(n):
            xa, xb = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            j0, j1 = (0, 0) if self.lod else (self.rnd.uniform(0, 0.1), self.rnd.uniform(0, 0.1))
            self.quad((xa, y0 - j0, z), (xb, y0 - j0, z), (xb, y1 + j1, z), (xa, y1 + j1, z), DECKS[self.rnd.randrange(3) if not self.lod else 0])
        zb = z - thick
        self.quad((x0, y0, zb), (x1, y0, zb), (x1, y0, z), (x0, y0, z), BEAM)
        self.quad((x1, y0, zb), (x1, y1, zb), (x1, y1, z), (x1, y0, z), BEAM)
        self.quad((x1, y1, zb), (x0, y1, zb), (x0, y1, z), (x1, y1, z), BEAM)
        self.quad((x0, y1, zb), (x0, y0, zb), (x0, y0, z), (x0, y1, z), BEAM)
        if not self.lod:
            self.quad((x0, y1, zb), (x1, y1, zb), (x1, y0, zb), (x0, y0, zb), UNDER)

    def xbrace(self, a, b, z_top, z_bot, tier=3.0, r=0.055, girt=True):
        """X-bracing between two uprights standing at a and b (x, y), from z_top down to z_bot, in tiers."""
        if self.lod or z_top - z_bot < 1.2:
            return
        n = max(1, round((z_top - z_bot) / tier))
        for i in range(n):
            za, zb = z_top - (z_top - z_bot) * i / n, z_top - (z_top - z_bot) * (i + 1) / n
            self.rod((a[0], a[1], za - 0.1), (b[0], b[1], zb + 0.1), r, BEAM, 4)
            self.rod((b[0], b[1], za - 0.1), (a[0], a[1], zb + 0.1), r, BEAM, 4)
            if girt and i < n - 1:
                self.timber((a[0], a[1], zb), (b[0], b[1], zb), 0.14, BEAM)

    def piles(self, x0, x1, y0, y1, depth, top=-0.2, spacing=3.2, bed=None):
        """Grid of leaning piles under a deck, X-braced round the perimeter in 3 m tiers. bed: (x, y) -> local z."""
        rnd = self.rnd
        nx = max(2, math.ceil((x1 - x0) / spacing) + 1)
        ny = max(2, math.ceil((y1 - y0) / spacing) + 1)
        if self.lod:
            nx = ny = 2
        xs = [x0 + (x1 - x0) * i / (nx - 1) for i in range(nx)]
        ys = [y0 + (y1 - y0) * j / (ny - 1) for j in range(ny)]
        zb = {}
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                if 0 < i < nx - 1 and 0 < j < ny - 1 and depth > 3.0:
                    continue        # interior piles of a tall stand are hidden by the braced perimeter
                z = (bed(x, y) if bed else -depth)
                zb[i, j] = z
                jx, jy = (0, 0) if self.lod else (rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1))
                self.pole((x + jx, y + jy, z - 0.5), (x, y, top), rnd.uniform(0.15, 0.2), PILE, caps=False)
        if self.lod:
            return
        for y in ys:
            self.timber((x0 - 0.15, y, top - 0.02), (x1 + 0.15, y, top - 0.02), 0.22, BEAM)
        for j in (0, ny - 1):
            for i in range(nx - 1):
                self.xbrace((xs[i], ys[j]), (xs[i + 1], ys[j]), top - 0.25, max(zb[i, j], zb[i + 1, j]) + 0.35)
        for i in (0, nx - 1):
            for j in range(ny - 1):
                self.xbrace((xs[i], ys[j]), (xs[i], ys[j + 1]), top - 0.25, max(zb[i, j], zb[i, j + 1]) + 0.35)

    def stonefoot(self, x0, x1, y0, y1, depth, batter=0.12):
        """Rubble stone foot from z 0 down, battered, with a few proud blocks."""
        b = batter * depth
        T = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
        B = [(x0 - b, y0 - b, -depth), (x1 + b, y0 - b, -depth), (x1 + b, y1 + b, -depth), (x0 - b, y1 + b, -depth)]
        rnd = self.rnd
        for i in range(4):
            j = (i + 1) % 4
            self.quad(B[i], B[j], T[j], T[i], STONE)
            if not self.lod:
                for _ in range(max(1, int(depth * 2))):
                    t, v = rnd.uniform(0.08, 0.85), rnd.uniform(0.1, 0.8)
                    p = V(T[i]).lerp(V(T[j]), t).lerp(V(B[i]).lerp(V(B[j]), t), v)
                    d = (V(T[j]) - V(T[i])).normalized()
                    o = V((d.y, -d.x, 0)) * 0.07
                    s, hh = rnd.uniform(0.5, 0.9), rnd.uniform(0.25, 0.4)
                    q = [p + o, p + o + d * s, p + o + d * s + V((0, 0, hh)), p + o + V((0, 0, hh))]
                    self.face(q, STONE_B)

    # -- rails
    def rail(self, pts, kind="rope", h=1.05, post=1.7, skip=(), rad=1.6, posted=(), collide=True, post_mat=PILE):
        """Posts with two sagging ropes (or two timber rails) along the 3D polyline pts (deck level, current
        frame). The parts within `rad` of a point in `skip` are cut out exactly (openings where stairs and
        branches join). posted: points that already have a post. Records one collider per straight run."""
        if not kind or len(pts) < 2:
            return
        P = [V(p) for p in pts]
        up = V((0, 0, 1))
        done = {(round(q[0], 1), round(q[1], 1)) for q in posted}

        def post_at(p):
            key = (round(p.x, 1), round(p.y, 1))
            if key in done:
                return
            done.add(key)
            self.timber(p - up * 0.25, p + up * (h + 0.08), 0.13 if not self.lod else 0.16, post_mat)
        for a, b in zip(P, P[1:]):
            d = (b - a)
            L = d.xy.length
            if L < 0.2:
                continue
            keep = [(0.0, 1.0)]
            for sp in skip:     # cut the chord of the circle (sp, rad) out of the segment
                fx, fy = a.x - sp[0], a.y - sp[1]
                qa = d.x * d.x + d.y * d.y
                qb = 2 * (fx * d.x + fy * d.y)
                qc = fx * fx + fy * fy - rad * rad
                disc = qb * qb - 4 * qa * qc
                if disc <= 0:
                    continue
                r = math.sqrt(disc)
                t0, t1 = (-qb - r) / (2 * qa), (-qb + r) / (2 * qa)
                nk_ = []
                for k0, k1 in keep:
                    if t1 <= k0 or t0 >= k1:
                        nk_.append((k0, k1))
                        continue
                    if t0 > k0:
                        nk_.append((k0, t0))
                    if t1 < k1:
                        nk_.append((t1, k1))
                keep = nk_
            for k0, k1 in keep:
                if (k1 - k0) * L < 0.35:
                    continue
                pa, pb = a.lerp(b, k0), a.lerp(b, k1)
                n = max(1, math.ceil((k1 - k0) * L / post))
                for i in range(n):
                    p, q = pa.lerp(pb, i / n), pa.lerp(pb, (i + 1) / n)
                    post_at(p)
                    post_at(q)
                    if kind == "rope":
                        sl = (q - p).length
                        self.rope(p + up * (h - 0.03), q + up * (h - 0.03), 0.055 * sl, 0.03, n=3 if sl < 2.2 else 4)
                        if not self.lod:
                            self.rope(p + up * (h * 0.52), q + up * (h * 0.52), 0.08 * sl, 0.024, n=2 if sl < 2.2 else 3)
                    else:
                        self.timber(p + up * h, q + up * h, 0.11, BEAM)
                        if not self.lod:
                            self.timber(p + up * h * 0.5, q + up * h * 0.5, 0.08, BEAM)
                if collide:
                    wa, wb = self.at(pa), self.at(pb)
                    self.rec_box(pa, pb, 0.2, min(wa.z, wb.z) - 0.1, max(wa.z, wb.z) + h + 0.1)


PATCHES = [PALE, CLOTH["teal"][0], DECKS[1], TIN, CANVAS[1]]


def _finish(k, x, y, z, yaw, scale, group, size, height, params=None, mirror=False, main=True, extra=None):
    """Emit the kit and convert the records to world coordinates."""
    if mirror:
        for mat, (vs, fs) in k.parts.items():
            for v in vs:
                v.x = -v.x
            fs[:] = [f[::-1] for f in fs]
    tris, M = k.flush(x, y, z, yaw, scale, group)
    mx = -1.0 if mirror else 1.0

    def tw(p):
        return to_world(M, (p[0] * mx, p[1], p[2]))

    def tyaw(a):
        return round(((a * mx + yaw + PI) % TAU) - PI, 4)

    def tbox(b):
        cx, cy, sx, sy, by, z0, z1 = b
        q = tw((cx, cy, 0))
        return (q[0], q[1], round(sx * scale, 3), round(sy * scale, 3), tyaw(by), round(z + z0 * scale, 3), round(z + z1 * scale, 3))
    R = k.res
    w, d = size
    out = dict(tris=tris, footprint=(round(w * scale, 3), round(d * scale, 3)), height=round(height * scale, 3),
               top=round(z + height * scale, 3), params=params or {})
    out["colliders"] = [tbox(b) for b in R["colliders"]]
    out["props"] = [tbox(b) for b in R["props"]]
    if main:
        c = tw((0, d / 2, 0))
        out["collider"] = (c[0], c[1], out["footprint"][0], out["footprint"][1], round(yaw, 4))
        out["corners"] = [tw(p)[:2] for p in ((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, d, 0), (-w / 2, d, 0))]
        out["colliders"].insert(0, out["collider"] + (round(z - 0.5, 3), out["top"]))
    out["doors"] = [dict(pos=tw(dd["pos"]), inside=tw(dd["inside"]), yaw=tyaw(dd["yaw"]), width=dd["width"] * scale,
                         height=dd["height"] * scale) for dd in R["doors"]]
    out["walk"] = [[tw(p) for p in (poly[::-1] if mirror else poly)] for poly in R["walk"]]
    out["lanterns"] = [tw(p) for p in R["lanterns"]]
    out["bulb_rows"] = [[tw(p) for p in row] for row in R["bulb_rows"]]
    out["signs"] = [dict(s, pos=tw(s["pos"]), yaw=tyaw(s["yaw"])) for s in R["signs"]]
    anchors = {}
    for name, vals in R["anchors"].items():
        conv = []
        for v in vals:
            if isinstance(v, dict):
                v = dict(v)
                for key in ("pos", "target", "a", "b"):
                    if key in v:
                        v[key] = tw(v[key])
                if "yaw" in v:
                    v["yaw"] = tyaw(v["yaw"])
                conv.append(v)
            elif isinstance(v, (list,)):
                conv.append([tw(p) for p in v])
            else:
                conv.append(tw(v))
        anchors[name] = conv
    out["anchors"] = anchors
    if extra:
        out.update(extra)
    return out


def _take(o, defaults, who):
    for key in o:
        if key not in defaults:
            raise TypeError(f"asset_shanty.{who}: unknown parameter {key!r}")
    p = dict(defaults)
    p.update(o)
    return p


# ------------------------------------------------------------------ roofs over a box
def _roof(k, w, d, zt, kind, mr, mw, P, party=(False, False), ov4=None, attic=True):
    """Roof over the box x -w/2..w/2, y 0..d whose wall tops are at zt (current frame). mr / mw: roof and wall
    shade triples. ov4 = (left, right, front, back) overhangs. Returns the peak height above zt."""
    ov = P.get("overhang", 0.6)
    sag, patch = P.get("sag", 0.15), P.get("patch", 0.12)
    lod = k.lod
    if kind == "side":      # ridge along x: a gable roof turned a quarter (its "front" is the house's right end)
        with k.push(pos=(w / 2, d / 2, 0), yaw=PI / 2):
            return _roof(k, d, w, zt, "gable", mr, mw, dict(P, beak=0.0, _dside=-1), ov4=(ov + 0.15, ov * 0.6, 0.12 if party[1] else ov * 0.7,
                                                                             0.12 if party[0] else ov * 0.7), attic=attic)
    if kind == "lean_back":
        with k.push(pos=(0, d, 0), yaw=PI):
            return _roof(k, w, d, zt, "lean", mr, mw, P, (party[1], party[0]))
    if kind == "lean_right":
        with k.push(pos=(w / 2, d / 2, 0), yaw=PI / 2):
            return _roof(k, d, w, zt, "lean", mr, mw, P, ov4=(ov * 0.7, ov * 0.5, 0.12 if party[1] else ov, 0.3))
    if kind == "lean_left":
        with k.push(pos=(-w / 2, d / 2, 0), yaw=-PI / 2):
            return _roof(k, d, w, zt, "lean", mr, mw, P, ov4=(ov * 0.5, ov * 0.7, 0.12 if party[0] else ov, 0.3))
    if kind == "hip" and d > w + 0.01:
        with k.push(pos=(w / 2, d / 2, 0), yaw=PI / 2):
            return _roof(k, d, w, zt, "hip", mr, mw, P)
    ovl, ovr, ovf, ovb = ov4 or (0.1 if party[0] else ov, 0.1 if party[1] else ov, ov + (0.3 if kind == "gable" else 0.2),
                                 ov * 0.6 if kind == "gable" else 0.3)
    if kind == "gable":
        p = P.get("pitch") or 1.2
        xr = P.get("ridge_shift", 0.0) * w
        H = min(p * w / 2, 5.2)
        beak = P.get("beak", 0.3)
        zl, zr = zt - ovl * H / (w / 2 + xr), zt - ovr * H / (w / 2 - xr)
        top = zt + H
        nu = max(2, round((d + ovf + ovb) / 1.5))
        nv = max(3, round(math.hypot(w / 2, H) / 0.7))
        k.slope((-w / 2 - ovl, -ovf, zl), (-w / 2 - ovl, d + ovb, zl), (xr, d + ovb, top), (xr, -ovf - beak, top), mr, nu, nv, sag, patch=patch)
        k.slope((w / 2 + ovr, d + ovb, zr), (w / 2 + ovr, -ovf, zr), (xr, -ovf - beak, top), (xr, d + ovb, top), mr, nu, nv, sag, patch=patch)
        ds = P.get("_dside")
        nd = int(P.get("dormers") or 0)
        if nd and not lod and H > 2.3 and d > 3.2:
            for j in range(nd):
                sgd = ds or (1 if j % 2 == 0 else -1)
                u = (j + 1) / (nd + 1)
                _dormer(k, xr, w / 2 - sgd * xr, zt, H, sgd, -ovf + (d + ovf + ovb) * u, mr, mw, sag * math.sin(PI * u) * 0.75, j)
        if P.get("strings", True):
            if ds:
                k.res["bulb_rows"].append([k.L((-w / 2 - ovl - 0.05, -ovf, zl - 0.12)), k.L((-w / 2 - ovl - 0.05, d + ovb, zl - 0.12))])
            else:
                k.res["bulb_rows"].append([k.L((-w / 2 - ovl, -ovf - 0.06, zl - 0.12)), k.L((xr, -ovf - beak - 0.06, top - 0.3)),
                                           k.L((w / 2 + ovr, -ovf - 0.06, zr - 0.12))])

        def tp(u):
            return zt + (H * u / (w / 2 + xr) if u < w / 2 + xr else H * (w - u) / (w / 2 - xr))
        k.wall((-w / 2, 0), (w / 2, 0), zt, zt, mw, "plank", top=tp, cuts=[w / 2 + xr], ragged=0)
        k.wall((w / 2, d), (-w / 2, d), zt, zt, mw, "plank", top=lambda u: tp(w - u), cuts=[w / 2 - xr], ragged=0)
        if not lod:
            yb = -ovf + 0.03
            k.timber((-w / 2 - ovl, yb, zl - 0.02), (xr, yb - beak, top - 0.04), 0.17, BEAM)
            k.timber((w / 2 + ovr, yb, zr - 0.02), (xr, yb - beak, top - 0.04), 0.17, BEAM)
            k.timber((xr, yb - beak - 0.02, top - 0.7), (xr, yb - beak - 0.02, top + 0.75), 0.11, BEAM, caps=True)
            k.timber((-w * 0.22 + xr, -0.04, zt + H * 0.56), (w * 0.22 + xr, -0.04, zt + H * 0.56), 0.14, BEAM)
            k.timber((xr, -0.04, zt + H * 0.56), (xr, -0.04, top - 0.1), 0.14, BEAM)
            if attic and H > 1.7:
                k.window((-w / 2, 0), (w / 2, 0), w / 2 + xr, zt + H * 0.3, 0.62, 0.72, k.rnd.uniform(-5, 5), 0, True)
        return H
    if kind == "lean":
        p = P.get("pitch_lean") or 0.45
        H = p * d
        k.slope((-w / 2 - ovl, -ovf, zt - ovf * p), (w / 2 + ovr, -ovf, zt - ovf * p), (w / 2 + ovr, d + ovb, zt + H + ovb * p),
                (-w / 2 - ovl, d + ovb, zt + H + ovb * p), mr, max(2, round(w / 1.5)), max(3, round(d / 0.8)), sag * 0.7, patch=patch)
        k.wall((w / 2, 0), (w / 2, d), zt, zt, mw, "plank", top=lambda u: zt + p * u, ragged=0)
        k.wall((-w / 2, d), (-w / 2, 0), zt, zt, mw, "plank", top=lambda u: zt + p * (d - u), ragged=0)
        k.wall((w / 2, d), (-w / 2, d), zt, zt + H, mw, "plank", ragged=0)
        return H
    if kind == "hip":
        p = P.get("pitch") or 1.0
        a = d / 2
        H = min(p * a, 4.2)
        ze = zt - ov * H / a
        A, B = (-(w / 2 - a), d / 2, zt + H), ((w / 2 - a), d / 2, zt + H)
        nv = max(3, round(math.hypot(a, H) / 0.7))
        k.slope((-w / 2 - ov, -ov, ze), (w / 2 + ov, -ov, ze), B, A, mr, max(2, round(w / 1.5)), nv, sag * 0.5, patch=patch)
        k.slope((w / 2 + ov, d + ov, ze), (-w / 2 - ov, d + ov, ze), A, B, mr, max(2, round(w / 1.5)), nv, sag * 0.5, patch=patch)
        k.slope((w / 2 + ov, -ov, ze), (w / 2 + ov, d + ov, ze), B, B, mr, max(2, round(d / 1.5)), nv, 0.0, patch=patch)
        k.slope((-w / 2 - ov, d + ov, ze), (-w / 2 - ov, -ov, ze), A, A, mr, max(2, round(d / 1.5)), nv, 0.0, patch=patch)
        return H
    if kind == "sail":      # a roof deck under a patched sail on poles
        cloth = CLOTH[P.get("sail_cloth", "sail")]
        hf, hb = 2.0, 2.9
        C = [(-w / 2 + 0.15, 0.15), (w / 2 - 0.15, 0.15), (w / 2 - 0.15, d - 0.15), (-w / 2 + 0.15, d - 0.15)]
        for (cx, cy), hh in zip(C, (hf, hf, hb, hb)):
            k.pole((cx, cy, zt), (cx, cy, zt + hh + 0.25), 0.07, BEAM)
        k.slope((-w / 2 - 0.3, -0.5, zt + hf), (w / 2 + 0.3, -0.5, zt + hf), (w / 2 + 0.3, d + 0.2, zt + hb), (-w / 2 - 0.3, d + 0.2, zt + hb),
                cloth, 3, 3, 0.4, dip=0.25, lift=0.0, ragged=0.25, patch=patch * 1.5, under=None)
        k.rail([(-w / 2 + 0.15, d - 0.15, zt), (-w / 2 + 0.15, 0.15, zt), (w / 2 - 0.15, 0.15, zt), (w / 2 - 0.15, d - 0.15, zt)],
               "rope", 0.95, 1.8, collide=False)
        if not lod:
            k.lantern((0, d * 0.4, zt + hf + 0.1), 0.9, hang=0.3)
            k.barrel((w * 0.2, d * 0.6, zt), 0.3, 0.8)
            k.crate((-w * 0.22, d * 0.7, zt), 0.6, 0.3)
        return hb + 0.2
    return 0.0


def _oface(k, pts, mat, toward):
    q = [V(v) for v in pts]
    n = (q[1] - q[0]).cross(q[2] - q[0])
    k.face(q if n.dot(V(toward)) >= 0 else q[::-1], mat)


def _dormer(k, xr, half, zt, H, sg, yc, mr, mw, drop, j=0):
    """A little gabled dormer with a lit window on the slope of a gable roof (ridge along y at x = xr, the slope
    running `half` metres out to the side sg)."""
    dw, hf, pk, f = 1.3, 1.0, 0.55, 0.6
    zb = zt + H * (1 - f) - drop
    room = zt + H - 0.3 - drop - zb
    if room < 0.9:
        return
    sc = min(1.0, room / (hf + pk))
    hf, pk = hf * sc, pk * sc

    def X(zz):
        return xr + sg * half * (1 - (zz + drop - zt) / H)
    xf, ze = X(zb), zb + hf
    zr = ze + pk
    y0, y1 = yc - dw / 2, yc + dw / 2
    a, b = ((xf, y0), (xf, y1)) if sg > 0 else ((xf, y1), (xf, y0))
    k.wall(a, b, zb - 0.2, ze, mw, "flat", ragged=0)
    _oface(k, [(xf, y0, ze), (xf, y1, ze), (xf, yc, zr)], mw[1], (sg, 0, 0))
    k.window(a, b, dw / 2, zb + hf * 0.5, 0.72, hf * 0.72, 0.0, 0, True)
    for ys, out in ((y0, -1), (y1, 1)):
        _oface(k, [(xf, ys, zb - 0.2), (xf, ys, ze), (X(ze), ys, ze)], mw[2], (0, out, 0))
        ye, xo = ys + out * 0.2, xf + sg * 0.28
        _oface(k, [(xo, ye, ze - 0.08), (xo, yc, zr), (X(zr), yc, zr)], mr[(j + (out > 0)) % 3], (0, 0, 1))
        _oface(k, [(xo, ye, ze - 0.08), (X(zr), yc, zr), (X(ze - 0.08), ye, ze - 0.08)], mr[(j + (out > 0)) % 3], (0, 0, 1))
    k.timber((xf + sg * 0.3, yc, zr - 0.02), (X(zr), yc, zr - 0.02), 0.1, BEAM)


def _ht_timbers(k, w, d, lo, h, wins, party_l, party_r, front=True):
    """Half-timber framing over plaster on a storey box (x -w/2..w/2, y 0..d): sill rails, studs, braces."""
    fr = [v for v in wins["front"]]
    zr = max(lo + 0.5, min([zc - hh / 2 for (_u, zc, _ww, hh, *_r) in fr] or [h * 0.5 - 0.7]) - 0.14)
    if front:
        k.timber((-w / 2, -0.04, zr), (w / 2, -0.04, zr), 0.14, BEAM)
        for (u, *_r) in fr:
            k.timber((u - w / 2, -0.035, lo), (u - w / 2, -0.035, zr), 0.11, BEAM)
        for sg in (-1, 1):
            k.timber((sg * (w / 2 - 0.1), -0.045, lo + 0.05), (sg * (w / 2 - min(1.1, w * 0.18)), -0.045, zr), 0.12, BEAM)
    k.timber((w / 2, d + 0.04, zr), (-w / 2, d + 0.04, zr), 0.13, BEAM)
    for sg, party in ((-1, party_l), (1, party_r)):
        if party:
            continue
        xx = sg * (w / 2 + 0.035)
        k.timber((xx, 0, zr), (xx, d, zr), 0.13, BEAM)
        k.timber((xx, 0.12, lo + 0.05), (xx, d * 0.5 - 0.1, zr), 0.12, BEAM)
        k.timber((xx, d - 0.12, lo + 0.05), (xx, d * 0.5 + 0.1, zr), 0.12, BEAM)
        k.timber((xx, d * 0.5 - 0.1, zr), (xx, d * 0.22, h - 0.1), 0.11, BEAM)
        k.timber((xx, d * 0.5 + 0.1, zr), (xx, d * 0.78, h - 0.1), 0.11, BEAM)


def _garden():
    try:
        import asset_garden as G        # optional: planters, palms and climbers
        return G
    except Exception:  # noqa: BLE001
        return None


def _plant_out(out, lod, group, seed, n=99, palette="lagoon"):
    """Pot plants on the recorded `plant_spots` and climbers along `vine_paths` (WORLD anchors), when
    asset_garden is there. Adds to out['tris'], sets out['plants'] = their triangles."""
    G = _garden()
    out["plants"] = 0
    if G is None or not n:
        return out
    r = random.Random(seed * 131 + 7)
    t = 0
    lod = lod + 1                       # dressing: one garden lod coarser than the building
    try:
        for i, q in enumerate(out["anchors"].get("plant_spots", [])[:n]):
            big = i % 3 == 2
            t += G.planter(q[0], q[1], q[2], r.uniform(0, TAU), 1.0, group, palette, r.randrange(999), min(lod, 2), shape="round",
                           width=0.75 if big else 0.55, height=0.6 if big else 0.45,
                           planting="ball" if big else "flowers")["tris"]
        for i, path in enumerate(out["anchors"].get("vine_paths", [])[:max(1, n // 2)]):
            t += G.rose_climber(path, width=0.5, density=0.8, blooms=2.5, drape=0.45, seed=r.randrange(999), palette=palette,
                                lod=min(lod, 2), group=group, color=i % 3)["tris"]
    except Exception as e:  # noqa: BLE001
        print("asset_shanty: plants skipped:", e)
    out["plants"] = t
    out["tris"] += t
    return out


def _chimney(k, kind, w, d, h, H, side=1):
    """Stovepipe up the outside of a side wall, or a limewashed stack up the back (top storey frame)."""
    if k.lod or not kind:
        return
    if kind == "pipe":
        x, y = side * (w / 2 + 0.24), d * 0.62
        top = h + H * 0.75 + 0.9
        k.rod((side * w / 2, y, h * 0.4), (x, y, h * 0.4 + 0.2), 0.11, TIN, 6)
        k.rod((x, y, h * 0.4 + 0.15), (x + side * 0.08, y + 0.05, h + 0.3), 0.11, TIN, 6)
        k.rod((x + side * 0.08, y + 0.05, h + 0.28), (x - side * 0.03, y, top), 0.1, TIN, 6)
        k.cyl((x - side * 0.03, y, top), 0.24, 0.2, TIN, seg=6, r2=0.0)
        k.anchor("smoke", (x - side * 0.03, y, top + 0.3))
    else:
        x, y = side * w * 0.22, d + 0.28
        top = h + H * 0.8 + 0.8
        k.box((x, y, -0.3), (0.9, 0.6, top + 0.3 - 0.5), LIME)
        k.box((x, y, top - 0.5), (1.06, 0.76, 0.16), STONE_B)
        for dx in (-0.2, 0.2):
            k.cyl((x + dx, y, top - 0.34), 0.13, 0.42, WALLS["rust"][0], seg=6, r2=0.1)
        k.anchor("smoke", (x, y, top + 0.3))


# ------------------------------------------------------------------ shanty
def _resolve_shanty(o):
    seed = int(o.get("seed", 1))
    r = random.Random(seed * 7919 + 11)
    d = dict(
        seed=seed, width=round(r.uniform(5.5, 9.5), 2), depth=round(r.uniform(5.5, 8.5), 2),
        storeys=r.choice([1, 2, 2, 2, 3, 3, 3, 4]), ground_h=round(r.uniform(4.0, 4.45), 2), storey_h=round(r.uniform(2.6, 3.0), 2),
        piles=2.0, foot=0.6, porch=0.0,
        jetty=round(r.uniform(0.25, 0.7), 2), shrink=round(r.uniform(0.05, 0.32), 2), drift=round(r.uniform(-1, 1), 2),
        skew=round(r.uniform(2.0, 5.0), 2), tilt=round(r.uniform(0.8, 2.2), 2),
        roof=r.choice(["gable", "gable", "gable", "side", "side", "lean", "hip", "sail", "lean_back"]),
        pitch=None, pitch_lean=None, overhang=round(r.uniform(0.6, 1.0), 2), sag=round(r.uniform(0.2, 0.42), 2),
        beak=round(r.uniform(0.1, 0.6), 2), ridge_shift=round(r.uniform(-0.1, 0.1), 3), patch=round(r.uniform(0.08, 0.2), 2),
        colors=None, wall_style=None, roof_color=r.choice(["crimson", "crimson", "crimson", "wine", "wine", "rust", "slate"]),
        trim=None, sail_cloth=r.choice(["sail", "sail", "crimson"]),
        windows=None, side_windows=r.choice([1, 1, 2]), crook=round(r.uniform(2.0, 6.0), 1), shutters=round(r.uniform(0.3, 0.8), 2),
        arch=r.random() < 0.45, door_x=None, awning=r.choice([None, None, "crimson", "crimson", "sail", "stripe", "teal"]),
        balcony=r.choice([None, "front", "front"]), balcony_storey=1, stair=r.choice([None, None, None, "left", "right"]),
        ladder=r.random() < 0.4, lanterns=r.choice([2, 3, 3, 3]), sign=r.choice([None, "fish", "anchor", "mug", "skull"]),
        sign_side=r.choice([-1, 1]), nets=r.choice([0, 1, 1, 2]), barrels=r.randint(0, 4), crates=r.randint(0, 3),
        chimney=r.choice([None, "pipe", "pipe", "stack"]), back_detail=True, party=(False, False), mirror=False, lod=0,
        budget=(2000, 4000), dormers=None, half_timber=None, strings=True, plants=0)
    P = _take(o, d, "shanty")
    r2 = random.Random(seed * 3571 + 1)     # second-pass options draw from their own stream: old seeds keep their plan
    nd, ht = r2.choice([0, 1, 1, 2]), ("upper" if r2.random() < 0.45 else False)
    if P["dormers"] is None:
        P["dormers"] = nd
    if P["half_timber"] is None:
        P["half_timber"] = ht
    P["storeys"] = int(_clamp(P["storeys"], 1, 4))
    P["width"], P["depth"] = _clamp(P["width"], 4.6, 12.0), _clamp(P["depth"], 4.5, 10.0)
    P["ground_h"] = max(3.9, P["ground_h"])
    P["party"] = tuple(bool(v) for v in P["party"])
    if P["storeys"] == 1:
        P["balcony"] = P["stair"] = None
    if P["stair"] and P["party"][0 if P["stair"] == "left" else 1]:
        P["stair"] = None
    return P


def _plan_shanty(P):
    """Everything that fixes the silhouette (so lod 0 and lod 1 agree): storey boxes, windows, door, colours."""
    r = random.Random(P["seed"] * 104729 + 5)
    W, D, n = P["width"], P["depth"], P["storeys"]
    cols = P["colors"]
    if isinstance(cols, str):
        cols = [cols] * n
    if not cols:
        cols = [r.choice(WALL_NAMES)]
        for _ in range(1, n):
            cols.append(cols[-1] if r.random() < 0.35 else r.choice([c for c in WALL_NAMES if c != cols[-1]]))
    cols = (list(cols) + [cols[-1]] * n)[:n]
    styles = P["wall_style"]
    if isinstance(styles, str):
        styles = [styles] * n
    if not styles:
        styles = [r.choice(["plank", "plank", "clap", "clap", "shingle"]) for _ in range(n)]
    styles = (list(styles) + [styles[-1]] * n)[:n]
    trim = P["trim"] or r.choice([c for c in ("teal", "rust", "ochre", "bone", "tar") if c != cols[0]])
    lim = W / 2 - DOOR_W / 2 - 0.45
    dx = P["door_x"]
    dx = r.uniform(-0.7, 0.7) * max(0.0, lim) if dx is None else dx
    door_u = W / 2 + (_clamp(dx, -lim, lim) if lim > 0 else 0.0)

    def win(u, zc, ww, hh):
        sh = 2 if r.random() < P["shutters"] else (1 if r.random() < 0.3 else 0)
        return (u, zc, ww, hh, r.uniform(-1, 1) * P["crook"], sh)
    S = []
    w, d, cx, fy, z = W, D, 0.0, 0.0, 0.0
    for i in range(n):
        h = P["ground_h"] if i == 0 else P["storey_h"] * r.uniform(0.94, 1.06)
        skew = rx = ry = jt = 0.0
        if i:
            f = 1.0 if r.random() < 0.2 else 1.0 - P["shrink"] * r.uniform(0.3, 1.7)
            nw = max(3.8, min(w, w * f))
            slack = (w - nw) / 2
            sgn = 1 if P["drift"] >= 0 else -1
            ncx = cx + slack * sgn * min(1.0, abs(P["drift"]) * r.uniform(0.7, 1.4))
            if i == 1 and P["stair"]:
                ncx = cx + (-1 if P["stair"] == "left" else 1) * slack
            jt = P["jetty"] * r.uniform(0.5, 1.2) if (r.random() < 0.8 or d < 5.5) else -r.uniform(0.9, 1.5)
            if i == P["balcony_storey"] and P["balcony"] == "front":
                jt = abs(jt) if jt > 0 else P["jetty"]
            nd = max(3.6, d * r.uniform(0.76, 1.0))
            if jt < 0:
                nd = min(nd, d + jt)
            fy -= jt
            cx, w, d = ncx, nw, nd
            skew = P["skew"] * r.uniform(-1, 1)
            rx, ry = P["tilt"] * r.uniform(-1, 1), P["tilt"] * r.uniform(-1, 1)
        wins = {"front": [], "left": [], "right": [], "back": []}
        if i == 0:
            for a, b in ((0.4, door_u - DOOR_W / 2 - 0.5), (door_u + DOOR_W / 2 + 0.5, W - 0.4)):
                span = b - a
                m = min(2, int(span / 1.45))
                for j in range(m):
                    wins["front"].append(win(a + span * (j + 0.5) / m, 2.15 + r.uniform(-0.15, 0.15), min(1.05, span / m - 0.45), 1.45))
        else:
            m = P["windows"] or max(1, min(5, int((w - 0.7) / 1.75)))
            for j in range(m):
                wins["front"].append(win(w * (j + 0.5) / m + r.uniform(-0.12, 0.12), h * 0.5 + r.uniform(-0.1, 0.1),
                                         min(r.uniform(0.75, 1.0), w / m - 0.5), min(1.5, h - 1.25) * r.uniform(0.85, 1.0)))
            if i == P["balcony_storey"] and P["balcony"] == "front":
                j = len(wins["front"]) // 2
                u = wins["front"][j][0]
                wins["front"][j] = (u, 1.12, 0.95, 1.95, r.uniform(-1.5, 1.5), 0)
        m = int(P["side_windows"])
        for side in ("left", "right"):
            if i == 0 and P["stair"] == side:
                continue
            for j in range(m):
                wins[side].append(win(d * (j + 0.5) / m + r.uniform(-0.2, 0.2), (2.2 if i == 0 else h * 0.5), r.uniform(0.7, 0.95),
                                      min(1.4, h - 1.3)))
        if P["back_detail"]:
            m = max(1, int(w / 2.8))
            for j in range(m):
                wins["back"].append(win(w * (j + 0.5) / m + r.uniform(-0.2, 0.2), (2.3 if i == 0 else h * 0.5), r.uniform(0.75, 1.0),
                                        min(1.4, h - 1.3)))
        S.append(dict(w=w, d=d, h=h, cx=cx, fy=fy, z=z, skew=skew, rx=rx, ry=ry, jt=jt, color=cols[i], style=styles[i], wins=wins))
        z += h
    return dict(S=S, trim=trim, door_u=door_u, bal_w=r.uniform(0.6, 0.9))


def _shanty_model(P):
    k = K(P["lod"], P["seed"])
    pl = P["_plan"]
    lod, rnd = k.lod, k.rnd
    W, D, S = P["width"], P["depth"], pl["S"]
    n = len(S)
    party_l, party_r = P["party"]
    cut = P.get("_cut", 0)
    k.roofdet = 1.0 if cut > -2 else (1.4 if cut == -2 else 1.8)
    trim = TRIMS[pl["trim"]]
    mroof = ROOFS[P["roof_color"]]
    stair = P["stair"]
    door_u = pl["door_u"]
    door_x = door_u - W / 2
    gh = S[0]["h"]
    # ---- substructure: deck on braced piles, or a stone foot
    sx0 = -W / 2 - (1.5 if stair == "left" else 0.0 if party_l else 0.3)
    sx1 = W / 2 + (1.5 if stair == "right" else 0.0 if party_r else 0.3)
    porch = max(0.0, P["porch"])
    if P["piles"] > 0.05:
        k.deck(sx0, sx1, -porch, D + 0.3)
        k.piles(sx0 + 0.25, sx1 - 0.25, -porch + 0.3, D + 0.05, P["piles"])
    else:
        k.stonefoot(sx0, sx1, -porch, D + 0.1, max(0.3, P["foot"]))
        k.deck(sx0, sx1, -porch, D + 0.1, thick=0.1)
    if porch > 0.3:
        k.rec_walk([(sx0, -porch, 0), (sx1, -porch, 0), (sx1, 0, 0), (sx0, 0, 0)])
        for xs, sg, party in ((sx0, 1, party_l), (sx1, -1, party_r)):
            if not party:
                k.rail([(xs + sg * 0.1, -porch + 0.1, 0), (xs + sg * 0.1, -0.1, 0)], "rope")
    top_z = 0.0
    for i, s in enumerate(S):
        w, d, h = s["w"], s["d"], s["h"]
        mw = WALLS[s["color"]]
        lo = -0.25 if i else 0.0
        style = s["style"]
        if cut >= 2 and style == "shingle":
            style = "clap"
        if cut >= 3:
            style = "plank"
        if cut <= -1 and i and style == "plank":
            style = "clap"
        if cut <= -2:
            style = "shingle"
        is_ht = bool(P["half_timber"]) and (i > 0 or P["half_timber"] == "all")
        if is_ht:
            mwall, style = PLASTER, "flat"
        else:
            mwall = mw
        with k.push(pos=(s["cx"], s["fy"], s["z"]), yaw=math.radians(s["skew"]), rot=(math.radians(s["rx"]), math.radians(s["ry"]), 0)):
            A, B, C, E = (-w / 2, 0), (w / 2, 0), (w / 2, d), (-w / 2, d)
            holes = [(door_u - DOOR_W / 2, door_u + DOOR_W / 2, 0.0, DOOR_H)] if i == 0 else ()
            k.wall(A, B, lo, h, mwall, style, holes=holes)
            k.wall(B, C, lo, h, mwall, "flat" if party_r else style)
            k.wall(C, E, lo, h, mwall, style if P["back_detail"] else "plank")
            k.wall(E, A, lo, h, mwall, "flat" if party_l else style)
            k.quad((-w / 2, 0, h), (w / 2, 0, h), (w / 2, d, h), (-w / 2, d, h), DECKS[2])
            if i == 0:
                k.door(A, B, door_u, 0.0, trim=trim)
            for side, (a, b) in (("front", (A, B)), ("right", (B, C)), ("back", (C, E)), ("left", (E, A))):
                if (side == "left" and party_l) or (side == "right" and party_r):
                    continue
                for (u, zc, ww, hh, cr, sh) in s["wins"][side]:
                    k.window(a, b, u, zc, ww, hh, cr, sh if cut < 3 else 0, P["arch"], trim)
            if not lod:
                if is_ht and cut < 3:
                    _ht_timbers(k, w, d, lo, h, s["wins"], party_l, party_r, front=i > 0)
                for (x, y) in ((-w / 2 - 0.02, -0.02), (w / 2 + 0.02, -0.02), (w / 2 + 0.02, d + 0.02), (-w / 2 - 0.02, d + 0.02)):
                    k.timber((x, y, lo), (x, y, h), 0.2, BEAM)
                k.timber((-w / 2 - 0.1, -0.04, h - 0.1), (w / 2 + 0.1, -0.04, h - 0.1), 0.2, BEAM)
                k.timber((w / 2 + 0.1, d + 0.04, h - 0.1), (-w / 2 - 0.1, d + 0.04, h - 0.1), 0.18, BEAM)
                if i:
                    k.timber((-w / 2 - 0.14, -0.05, 0.02), (w / 2 + 0.14, -0.05, 0.02), 0.24, BEAM, caps=True)
                for sg, party in ((-1, party_l), (1, party_r)):
                    if party:
                        continue
                    k.timber((sg * (w / 2 + 0.04), 0, h - 0.1), (sg * (w / 2 + 0.04), d, h - 0.1), 0.18, BEAM)
                    if i:
                        k.timber((sg * (w / 2 + 0.05), 0, 0.02), (sg * (w / 2 + 0.05), d, 0.02), 0.2, BEAM)
                    if cut <= 1:
                        k.timber((sg * (w / 2 + 0.03), d * 0.5, lo), (sg * (w / 2 + 0.03), d * 0.5, h), 0.14, BEAM)
                if i:
                    us = [0.0] + sorted(u for u, *_ in s["wins"]["front"]) + [w]
                    for a_, b_ in zip(us, us[1:]):
                        if b_ - a_ > 1.6:
                            um = (a_ + b_) / 2 - w / 2
                            k.timber((um, -0.03, lo), (um, -0.03, h), 0.14, BEAM)
                    if cut < 2:
                        for sg in (-1, 1):
                            k.timber((sg * (w / 2 - 0.06), -0.045, h * 0.5), (sg * (w / 2 - 1.0), -0.045, h - 0.14), 0.13, BEAM)
                    if s["jt"] > 0.2 and cut < 1:
                        m = max(2, round(w / 1.0))
                        for j in range(m + 1):
                            x = -w / 2 + 0.15 + (w - 0.3) * j / m
                            k.timber((x, s["jt"] + 0.06, -0.17), (x, -0.17, -0.17), 0.16, BEAM, caps=True)
                if cut <= -3:
                    for a_, b_ in ((B, C), (C, E), (E, A)):
                        L = math.hypot(b_[0] - a_[0], b_[1] - a_[1])
                        for j in range(1, int(L / 1.1)):
                            t = j / int(L / 1.1)
                            px, py = _lerp(a_[0], b_[0], t), _lerp(a_[1], b_[1], t)
                            nx, ny = (b_[1] - a_[1]) / L, -(b_[0] - a_[0]) / L
                            k.timber((px + nx * 0.03, py + ny * 0.03, lo), (px + nx * 0.03, py + ny * 0.03, h), 0.12, BEAM)
            # front balcony on brackets, rope railed
            if P["balcony"] == "front" and i == P["balcony_storey"] and i > 0:
                bw = w * pl["bal_w"]
                k.box((0, -0.62, -0.14), (bw, 1.3, 0.14), DECKS[0], open_bottom=False)
                if not lod:
                    for x in (-bw / 2 + 0.2, 0.0, bw / 2 - 0.2):
                        k.timber((x, -1.15, -0.14), (x, -0.02, -1.0), 0.12, BEAM)
                    k.timber((bw / 2 - 0.06, -1.2, 0), (bw / 2 - 0.06, -1.2, 2.05), 0.1, BEAM)
                    k.timber((bw / 2 - 0.06, -1.2, 2.0), (bw / 2 - 0.5, -1.2, 2.0), 0.07, BEAM)
                    k.lantern((bw / 2 - 0.5, -1.2, 1.98), 0.9, hang=0.1)
                k.rail([(-bw / 2 + 0.06, -0.05, 0), (-bw / 2 + 0.06, -1.2, 0), (bw / 2 - 0.06, -1.2, 0), (bw / 2 - 0.06, -0.05, 0)],
                       "rope", 0.95, 1.5, collide=False, post_mat=BEAM)
                k.res["bulb_rows"].append([k.L((-bw / 2, -1.25, 1.0)), k.L((bw / 2, -1.25, 1.0))])
                k.anchor("vine_paths", [k.L((-bw / 2 + 0.1, -1.22, 0.2)), k.L((-bw / 2 + 0.1, -1.22, 0.98)), k.L((bw / 2 - 0.3, -1.22, 0.98))])
                k.anchor("plant_spots", k.L((-bw / 2 + 0.45, -0.75, 0.0)))
            if i == n - 1:
                H = _roof(k, w, d, h, P["roof"], mroof, mw, P, (party_l, party_r))
                top_z = s["z"] + h + H + 0.8
                if P["roof"] == "gable" and P["lanterns"] >= 2 and not lod:
                    k.lantern((P["ridge_shift"] * w, -P["overhang"] - 0.25 - P["beak"], h + min(0.95 * w / 2, 4.4) * 0 + H - 0.5), 1.0, hang=0.45)
                side = -1 if (party_r or stair == "right") and not party_l else 1
                if not (party_l and party_r):
                    _chimney(k, P["chimney"], w, d, h, H, side)
        # ---- the exposed top of this storey beside the next one: skirt roofs, or a railed terrace in front
        if i < n - 1:
            u = S[i + 1]
            mu = WALLS[u["color"]]
            lx0, lx1 = u["cx"] - u["w"] / 2 - s["cx"], u["cx"] + u["w"] / 2 - s["cx"]
            uy0 = u["fy"] - s["fy"]
            uy1 = uy0 + u["d"]
            gl, gr, gf, gb = lx0 + w / 2, w / 2 - lx1, uy0, d - uy1

            def rise(g):
                return min(1.5, 0.3 + 0.55 * g)
            with k.push(pos=(s["cx"], s["fy"], s["z"])):
                if gl >= 0.8:
                    ovx = 0.06 if party_l else 0.45
                    k.slope((-w / 2 - ovx, -0.35, h - 0.12), (-w / 2 - ovx, d + 0.25, h - 0.12), (lx0 + 0.3, d + 0.25, h + rise(gl)),
                            (lx0 + 0.3, -0.35, h + rise(gl)), mroof, max(2, round(d / 1.6)), max(2, round(gl / 0.6)), 0.06, patch=P["patch"])
                    k.face([(-w / 2, 0, h), (lx0 + 0.3, 0, h), (lx0 + 0.3, 0, h + rise(gl) - 0.05)], mu[0])
                if gr >= 0.8:
                    ovx = 0.06 if party_r else 0.45
                    k.slope((w / 2 + ovx, d + 0.25, h - 0.12), (w / 2 + ovx, -0.35, h - 0.12), (lx1 - 0.3, -0.35, h + rise(gr)),
                            (lx1 - 0.3, d + 0.25, h + rise(gr)), mroof, max(2, round(d / 1.6)), max(2, round(gr / 0.6)), 0.06, patch=P["patch"])
                    k.face([(lx1 - 0.3, 0, h), (w / 2, 0, h), (lx1 - 0.3, 0, h + rise(gr) - 0.05)], mu[0])
                if gb >= 0.8:
                    k.slope((lx1 + 0.15, d + 0.4, h - 0.12), (lx0 - 0.15, d + 0.4, h - 0.12), (lx0 - 0.15, uy1 - 0.3, h + rise(gb)),
                            (lx1 + 0.15, uy1 - 0.3, h + rise(gb)), mroof, max(2, round(u["w"] / 1.6)), max(2, round(gb / 0.6)), 0.06, patch=P["patch"])
                if gf >= 0.8:       # a set-back storey leaves a terrace: plank it and rope it off
                    k.rail([(max(-w / 2 + 0.1, lx0), uy0 - 0.1, h), (max(-w / 2 + 0.1, lx0), 0.12, h), (min(w / 2 - 0.1, lx1), 0.12, h),
                            (min(w / 2 - 0.1, lx1), uy0 - 0.1, h)], "rope", 0.95, 1.6, collide=False, post_mat=BEAM)
                    if not lod:
                        k.barrel((lx0 + 0.6, uy0 * 0.5, h), 0.3, 0.8)
                        k.lantern((min(w / 2 - 0.1, lx1), 0.12, h + 1.55), 0.9)
                        k.timber((min(w / 2 - 0.1, lx1), 0.12, h), (min(w / 2 - 0.1, lx1), 0.12, h + 1.1), 0.1, BEAM)
    # ---- outside stair (decorative, 1.2 m) up the side to a first-floor door
    if stair and n > 1:
        sg = -1 if stair == "left" else 1
        xw, xo = sg * W / 2, sg * (W / 2 + 1.25)
        nst = math.ceil(gh / 0.21)
        tread = min(0.27, (D - 2.0) / nst)
        y_top = 1.5
        y_bot = y_top + nst * tread
        xa, xb = min(xw, xo), max(xw, xo)
        k.box(((xw + xo) / 2, 0.8, gh - 0.12), (1.25, 1.4, 0.12), DECKS[0], open_bottom=False)
        if lod:
            k.quad((xa, y_bot, 0), (xb, y_bot, 0), (xb, y_top, gh), (xa, y_top, gh), DECKS[0])
        else:
            for j in range(nst - 1):
                zz = gh * (j + 1) / nst
                ya, yb = y_bot - j * tread, y_bot - (j + 1) * tread
                k.quad((xa, yb - 0.02, zz), (xb, yb - 0.02, zz), (xb, ya, zz), (xa, ya, zz), DECKS[j % 3])
                k.quad((xb, ya, zz - gh / nst), (xa, ya, zz - gh / nst), (xa, ya, zz), (xb, ya, zz), BEAM)
            for xx in (xo - sg * 0.07, xw + sg * 0.07):
                k.timber((xx, y_bot, -0.02), (xx, y_top, gh - 0.14), 0.2, BEAM)
            for yy, z0 in ((0.15, 0.0), (1.45, 0.0), ((y_top + y_bot) / 2, 0.0)):
                zt = gh + 1.0 if yy < 1.5 else gh * 0.5 + 1.0
                k.timber((xo, yy, z0), (xo, yy, zt), 0.13, BEAM)
            k.rope((xo, y_bot, 1.0), (xo, (y_top + y_bot) / 2, gh * 0.5 + 1.0), 0.08)
            k.rope((xo, (y_top + y_bot) / 2, gh * 0.5 + 1.0), (xo, 1.45, gh + 1.0), 0.08)
            k.rope((xo, 1.45, gh + 1.0), (xo, 0.15, gh + 1.0), 0.06)
            k.rope((xo, 0.15, gh + 1.0), (xw, 0.15, gh + 1.0), 0.06)
            k.timber((xo, y_bot, 0), (xo, y_bot, 1.05), 0.13, BEAM)
            # the door it leads to
            q = [(xw + sg * 0.05, 0.3, gh), (xw + sg * 0.05, 1.3, gh), (xw + sg * 0.05, 1.3, gh + 2.0), (xw + sg * 0.05, 0.3, gh + 2.0)]
            k.face(q if sg < 0 else q[::-1], trim)
            q = [(xw + sg * 0.065, 0.55, gh + 1.25), (xw + sg * 0.065, 1.05, gh + 1.25), (xw + sg * 0.065, 1.05, gh + 1.75), (xw + sg * 0.065, 0.55, gh + 1.75)]
            k.face(q if sg < 0 else q[::-1], WINDOW)
        k.rec_rect((sg * (W / 2 + 0.7), (y_bot) / 2), 1.4, y_bot, -0.5, gh + 1.2)
    # ---- ground-floor dressing on the frontage
    sgn = P["sign_side"]
    aw = P["awning"]
    if aw:
        ax0, ax1 = max(-W / 2 + 0.1, door_x - 2.0), min(W / 2 - 0.1, door_x + 2.0)
        za, out, drop = gh - 0.22, 1.9, 0.7
        k.slope((ax0, -out, za - drop), (ax1, -out, za - drop), (ax1, -0.05, za), (ax0, -0.05, za), CLOTH[aw],
                max(3, round((ax1 - ax0) / 0.7)), 2, 0.16, dip=0.12, lift=0.0, ragged=0.1, patch=0.0 if aw == "stripe" else 0.15,
                under=None, stripe=aw == "stripe")
        if not lod:
            for xx in (ax0 + 0.05, ax1 - 0.05):
                k.timber((xx, -0.05, za - 1.0 + 0.3), (xx, -out + 0.05, za - drop), 0.09, BEAM)
            k.timber((ax0, -out + 0.03, za - drop - 0.02), (ax1, -out + 0.03, za - drop - 0.02), 0.08, BEAM)
    if P["lanterns"] >= 1:
        if aw:
            xx = door_x - sgn * 1.95
            xx = _clamp(xx, -W / 2 + 0.1, W / 2 - 0.1)
            k.lantern((xx, -1.82, gh - 0.98), 1.0, hang=0.1)
        else:
            xx = _clamp(door_x - sgn * (DOOR_W / 2 + 0.6), -W / 2 + 0.2, W / 2 - 0.2)
            k.bracket_lantern((xx, -0.03, 3.3), 0.85)
    if P["sign"]:
        xx = door_x + sgn * 2.35
        if abs(xx) > W / 2 - 0.2:
            xx = sgn * (W / 2 - 0.12)
        k.sign((xx, -0.03, gh - 0.3), 1.35, P["sign"], mat=WALLS[S[0]["color"]][2] if S[0]["color"] != "tar" else DECKS[2])
    if P["lanterns"] >= 3 or (P["lanterns"] == 2 and P["roof"] != "gable"):
        with k.push(pos=(W * 0.22, D, 0), yaw=PI):
            k.bracket_lantern((0, -0.03, 3.1), 0.8)
    if n > 1 and P["lanterns"] >= 2 and not lod:
        s1 = S[1]
        k.bracket_lantern((s1["cx"] - sgn * (s1["w"] / 2 - 0.25), s1["fy"] - 0.04, s1["z"] + 1.95), 0.7, size=0.9)
    for sgx in (-1, 1):
        k.anchor("plant_spots", (_clamp(door_x + sgx * (DOOR_W / 2 + 0.55), -W / 2 + 0.35, W / 2 - 0.35), -0.42, 0.0))
    if not (P["balcony"] == "front" and n > 1):
        k.anchor("vine_paths", [(-sgn * (W / 2 - 0.1), -0.12, 0.1), (-sgn * (W / 2 - 0.1), -0.12, gh - 0.3), (-sgn * (W / 2 - 2.2), -0.2, gh - 0.15)])
    if P["lanterns"] >= 3 and not lod:
        for sg, party in ((-1, party_l), (1, party_r)):
            if not party and stair != ("left" if sg < 0 else "right"):
                with k.push(pos=(sg * W / 2, D * 0.5, 0), yaw=sg * PI / 2):
                    k.bracket_lantern((0, -0.03, 3.2), 0.75, size=0.9)
    jt1 = -S[1]["fy"] if n > 1 else 0.3
    k.res["bulb_rows"].append([k.L((-W / 2 - 0.2, -max(0.3, jt1) - 0.25, gh - 0.1)), k.L((W / 2 + 0.2, -max(0.3, jt1) - 0.25, gh - 0.1))])
    nb, nc, nn = P["barrels"], P["crates"], P["nets"]
    if cut >= 1:
        nb, nc, nn = nb // 2, nc // 2, min(nn, 1)
    if cut >= 2:
        nn = 0
    if cut <= -1:
        nb, nc, nn = nb + 2, nc + 2, nn + 1
    if not lod:
        k.props(-W / 2 + 0.1, W / 2 - 0.1, -0.55, 0.0, nb, nc, keep_out=[(door_x - DOOR_W / 2 - 0.25, door_x + DOOR_W / 2 + 0.25)])
        free = [sg for sg, party in ((-1, party_l), (1, party_r)) if not party and stair != ("left" if sg < 0 else "right")]
        if nn >= 1 and free:
            sg = free[0]
            k.net((sg * (W / 2 + 0.07), D * 0.48, 3.25), (sg * (W / 2 + 0.07), D * 0.92, 3.1), 2.0, out=(sg * 0.04, 0, 0))
        if nn >= 2:
            k.net((-W * 0.4, D + 0.07, 3.0), (W * 0.05, D + 0.07, 3.2), 1.8, out=(0, 0.04, 0))
        if nn >= 3 and len(free) > 1:
            sg = free[1]
            k.net((sg * (W / 2 + 0.07), D * 0.1, 3.2), (sg * (W / 2 + 0.07), D * 0.42, 3.3), 1.7, out=(sg * 0.04, 0, 0))
        if P["ladder"]:
            sides = [sg for sg in free if True]
            if sides:
                sg = sides[-1]
                ya = D * 0.28
                a0, a1 = V((sg * (W / 2 + 1.0), ya, 0)), V((sg * (W / 2 + 0.12), ya, gh + 0.7))
                for dy in (-0.22, 0.22):
                    k.rod(a0 + V((0, dy, 0)), a1 + V((0, dy, 0)), 0.04, BEAM, 4)
                m = int((a1 - a0).length / 0.32)
                for j in range(1, m):
                    q = a0.lerp(a1, j / m)
                    k.rod(q - V((0, 0.22, 0)), q + V((0, 0.22, 0)), 0.024, BEAM, 3)
    return k, top_z


def shanty(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """A stacked timber waterfront house; see the module docstring. (x, y, z) = middle of the front wall, floor level."""
    P = _resolve_shanty(params)
    P["_plan"] = _plan_shanty(P)
    k, top = _shanty_model(P)
    if P["lod"] == 0 and P["budget"]:
        lo, hi = P["budget"]
        for _ in range(4):
            t = k.tris()
            if t > hi:
                P["_cut"] = P.get("_cut", 0) + 1
            elif t < lo and P.get("_cut", 0) > -3:
                P["_cut"] = P.get("_cut", 0) - 1
            else:
                break
            k, top = _shanty_model(P)
    W, D = P["width"], P["depth"]
    S = P["_plan"]["S"]
    out = _finish(k, x, y, z, yaw, scale, group, (W, D), top, mirror=P["mirror"],
                  params={kk: v for kk, v in P.items() if not kk.startswith("_")})
    out["storeys"] = len(S)
    out["colors"] = [s["color"] for s in S]
    out["door"] = out["doors"][0] if out["doors"] else None
    out["piles"] = P["piles"]
    if P["plants"]:
        _plant_out(out, P["lod"], group, P["seed"], int(P["plants"]) if P["plants"] is not True else 3)
    return out


# ------------------------------------------------------------------ walkways (kit-level cores)
def _path3(path, z=None):
    return [V((p[0], p[1], p[2] if len(p) > 2 else (0.0 if z is None else z))) for p in path]


def _deck_run(k, pts, width, piles_to=None, rail="rope", sides=(True, True), lanterns=0.0, ends=(False, False), skip=(),
              bent=3.0, lantern_h=3.1, stub=0.14, lantern_side=1):
    """Plank deck along the 3D polyline pts (current frame): boards, fascia, bents of two piles with cap beam and
    X-bracing, rail posts and ropes, lantern posts. sides = (left, right) of travel. Records walk, colliders,
    lanterns, a bulb row. Returns the length."""
    P = [V(p) for p in pts]
    n = len(P)
    hw = width / 2
    rnd, lod = k.rnd, k.lod
    fun = _zfun(piles_to)
    dirs = []
    for i in range(n - 1):
        d = (P[i + 1] - P[i]).xy
        dirs.append(d.normalized() if d.length > 1e-6 else V((1, 0)))

    def left(t):
        return V((-t.y, t.x))

    def nrm(i):
        if i == 0:
            return left(dirs[0])
        if i == n - 1:
            return left(dirs[-1])
        m = left(dirs[i - 1]) + left(dirs[i])
        if m.length < 1e-6:
            return left(dirs[i])
        m.normalize()
        return m / max(0.45, m.dot(left(dirs[i])))
    N = [nrm(i) for i in range(n)]
    v3 = lambda q: V((q.x, q.y, 0))  # noqa: E731
    Lp = [P[i] + v3(N[i]) * hw for i in range(n)]
    Rp = [P[i] - v3(N[i]) * hw for i in range(n)]
    stations, s_acc = [], 0.0
    for i in range(n - 1):
        a, b = P[i], P[i + 1]
        L = (b - a).xy.length
        if L < 0.05:
            continue
        k.rec_walk([Rp[i], Rp[i + 1], Lp[i + 1], Lp[i]])
        nb = 1 if lod else max(1, round(L / 0.62))
        for j in range(nb):
            t0, t1 = j / nb, (j + 1) / nb
            nv = v3(N[i].lerp(N[i + 1], (t0 + t1) / 2))
            jl, jr = (0, 0) if lod else (rnd.uniform(0, 0.09), rnd.uniform(0, 0.09))
            k.quad(Rp[i].lerp(Rp[i + 1], t0) - nv * jr, Rp[i].lerp(Rp[i + 1], t1) - nv * jr,
                   Lp[i].lerp(Lp[i + 1], t1) + nv * jl, Lp[i].lerp(Lp[i + 1], t0) + nv * jl, DECKS[0 if lod else rnd.randrange(3)])
        dz = V((0, 0, 0.13))
        for E in (Lp, Rp):
            k.timber(E[i] - dz, E[i + 1] - dz, 0.22, BEAM)
        m = max(1, math.ceil(L / bent))
        for j in range(m + (1 if i == n - 2 else 0)):
            t = j / m
            nv = N[i] if j == 0 else (N[i + 1] if j == m else left(dirs[i]))
            stations.append((a.lerp(b, t), nv, s_acc + L * t))
        s_acc += L
    lant = {}
    if lanterns and lanterns > 0:
        nxt, sd = min(lanterns * 0.5, s_acc * 0.5), lantern_side
        for idx, st in enumerate(stations):
            if st[2] >= nxt - 1e-6:
                on = sides[0] if sd > 0 else sides[1]
                lant[idx] = sd if on or not rail else -sd
                sd = -sd
                nxt = st[2] + lanterns
    edge = hw + 0.14
    R = hw + 0.1
    row, posted = [], []
    prev = None
    for idx, (c, nv, _s) in enumerate(stations):
        n3 = v3(nv)
        ends_z = []
        spans = False
        for sgn in (1, -1):
            p = c + n3 * (edge * sgn)
            near = any(math.hypot(p.x - q[0], p.y - q[1]) < R for q in skip)
            is_l = lant.get(idx) == sgn and not near
            if is_l:
                top = c.z + lantern_h - 0.55
            elif rail and (sides[0] if sgn > 0 else sides[1]) and not near:
                top = c.z + 1.13
            else:
                top = c.z - 0.03 if near else c.z + stub
            q, moved = k.foot(p, n3.normalized() * sgn, c.z, inner=max(0.5, 2 * edge - 1.2)) if fun else (p, False)
            spans = spans or moved
            if moved:       # the pile may not stand on a walk: it steps aside and a beam carries the deck over
                if top > c.z + 0.2:
                    k.pole((p.x, p.y, c.z - 0.4), (p.x, p.y, top), 0.14 if not is_l else 0.12, PILE, caps=True)
                if q is not None:
                    zq = min(fun(q.x, q.y) - 0.4, c.z - 0.3)
                    k.pole((q.x, q.y, zq), (q.x, q.y, c.z - 0.2), 0.17, PILE, caps=True)
                    k.timber((p.x, p.y, c.z - 0.36), (q.x, q.y, c.z - 0.36), 0.28, BEAM, caps=True)
                    ends_z.append((q, zq))
                else:
                    ends_z.append((p, c.z - 0.5))
            else:
                zb = (fun(p.x, p.y) - 0.4) if fun else c.z - 0.3
                zb = min(zb, c.z - 0.3)
                ends_z.append((p, zb))
                if fun is None and top <= c.z + 0.2:
                    continue
                jx, jy = (0, 0) if lod else (rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08))
                k.pole((p.x + jx, p.y + jy, zb), (p.x, p.y, top), 0.14 if not is_l else 0.12, PILE, caps=True)
            if top > c.z + 1.0:
                posted.append((p.x, p.y))
            if is_l:
                k.lantern((p.x, p.y, top + 0.55), 1.15)
                row.append(k.L((p.x, p.y, top)))
        if fun and not lod:
            (pl, zl), (pr, zr) = ends_z
            k.timber((pl.x, pl.y, c.z - 0.34), (pr.x, pr.y, c.z - 0.34), 0.2, BEAM)
            if not spans:
                k.xbrace((pl.x, pl.y), (pr.x, pr.y), c.z - 0.5, max(zl, zr) + 0.75)
            if prev and c.z - max(zl, zr) > 2.6 and not spans and not k.clear:
                sgn = 1 if idx % 2 else -1
                q0 = prev[0] + v3(prev[1]) * (edge * sgn)
                q1 = c + n3 * (edge * sgn)
                k.rod((q0.x, q0.y, prev[0].z - 0.5), (q1.x, q1.y, max(zl, zr) + 0.8), 0.055, BEAM, 4)
        prev = (c, nv)
    if rail:
        for sgn, on in ((1, sides[0]), (-1, sides[1])):
            if on:
                k.rail([c + v3(nv) * (edge * sgn) for c, nv, _ in stations], rail, 1.05, bent + 0.15, skip=skip, rad=R, posted=posted)
        for e, idx in ((ends[0], 0), (ends[1], -1)):
            if e and stations:
                c, nv, _ = stations[idx]
                k.rail([c + v3(nv) * edge, c - v3(nv) * edge], rail, 1.05, 1.6, skip=skip, rad=R, posted=posted)
    if len(row) >= 2:
        k.res["bulb_rows"].append(row)
    return s_acc


def _flight(k, a, b, width, ground=None, rail="rope", rise=0.17, bent=2.8, lantern=0):
    """One timber flight from a up to b (3D, current frame) on trestle bents. Records the sloped walk quad."""
    a, b = V(a), V(b)
    if b.z < a.z:
        a, b = b, a
    d = (b - a).xy
    run = d.length
    if run < 0.3:
        return
    t = d / run
    t3, m3 = V((t.x, t.y, 0)), V((-t.y, t.x, 0))
    hw, dz = width / 2, b.z - a.z
    n = max(1, round(dz / rise))
    tread, rz = run / n, dz / n
    lod = k.lod
    g = _zfun(ground, a.z)

    def pt(u, sd, z):
        return V((a.x + t.x * u + m3.x * sd, a.y + t.y * u + m3.y * sd, z))
    k.rec_walk([pt(0, -hw, a.z), pt(run, -hw, b.z), pt(run, hw, b.z), pt(0, hw, a.z)])
    if lod:
        k.quad(pt(0, -hw, a.z), pt(run, -hw, b.z), pt(run, hw, b.z), pt(0, hw, a.z), DECKS[0])
    else:
        for i in range(n):
            zt, u0, u1 = a.z + rz * (i + 1), tread * i, tread * (i + 1)
            k.quad(pt(u0 - 0.04, -hw, zt), pt(u1, -hw, zt), pt(u1, hw, zt), pt(u0 - 0.04, hw, zt), DECKS[i % 3])
            k.quad(pt(u0, hw, zt - rz), pt(u0, -hw, zt - rz), pt(u0, -hw, zt - 0.02), pt(u0, hw, zt - 0.02), BEAM)
        for sd in (-(hw - 0.1), 0.0, hw - 0.1):
            k.timber(pt(0, sd, a.z - 0.2), pt(run, sd, b.z - 0.2), 0.26, BEAM)
    m = max(1, math.ceil(run / bent))
    edge = hw + 0.14
    posted, st, prev, lrow = [], [], None, []
    for j in range(m + 1):
        u = _clamp(run * j / m, 0.2, run - 0.2)
        zc = a.z + dz * u / run
        zs = []
        spans = False
        for sd in (edge, -edge):
            p = pt(u, sd, zc)
            top = zc + 1.13
            is_l = lantern and ((j % 2 == 0) == (sd > 0))
            if is_l:
                top = zc + 2.55
            q, moved = k.foot(p, m3 * (1 if sd > 0 else -1), zc, inner=max(0.5, 2 * edge - 1.2))
            spans = spans or moved
            if moved:       # no pile on a walk: it steps aside and a beam carries the flight over
                k.pole((p.x, p.y, zc - 0.5), (p.x, p.y, top), 0.13, PILE, caps=True)
                if q is not None:
                    zb = min(g(q.x, q.y) - 0.4, zc - 0.5)
                    k.pole((q.x, q.y, zb), (q.x, q.y, zc - 0.28), 0.17, PILE, caps=True)
                    k.timber((p.x, p.y, zc - 0.44), (q.x, q.y, zc - 0.44), 0.28, BEAM, caps=True)
                    zs.append(zb)
                else:
                    zs.append(zc - 0.6)
            else:
                zb = min(g(p.x, p.y) - 0.4, zc - 0.5)
                zs.append(zb)
                k.pole((p.x, p.y, zb), (p.x, p.y, top), 0.13, PILE, caps=True)
            if is_l:
                k.lantern((p.x, p.y, top + 0.55), 1.15)
                lrow.append(k.L((p.x, p.y, top)))
            posted.append((p.x, p.y))
        st.append((u, zc))
        if not lod:
            k.timber(pt(u, edge, zc - 0.42), pt(u, -edge, zc - 0.42), 0.2, BEAM)
            pa, pb = pt(u, edge, 0), pt(u, -edge, 0)
            if not spans:
                k.xbrace((pa.x, pa.y), (pb.x, pb.y), zc - 0.6, max(zs) + 0.75)
            if prev and zc - max(zs) > 2.4 and not spans and not k.clear:
                sd = edge if j % 2 else -edge
                k.rod(pt(prev[0], sd, prev[1] - 0.55), pt(u, sd, max(zs) + 0.8), 0.055, BEAM, 4)
        prev = (u, zc)
    if len(lrow) >= 2:
        k.res["bulb_rows"].append(lrow)
    if rail:
        for sd in (edge, -edge):
            k.rail([pt(u, sd, zc) for u, zc in st], rail, 1.05, bent + 0.2, posted=posted)


def _stair_core(k, pts, width, ground, rail, rise, bent, lanterns, skip=(), ends=(False, False)):
    """Flights and landings along 3D vertices: equal z = landing deck, else a flight. Turning landings are
    lengthened by half a width and the flights that meet them shortened, so corners are covered once."""
    hw = width / 2
    segs = list(zip(pts, pts[1:]))
    flat = [abs(q.z - p.z) < 0.02 for p, q in segs]

    def turn(i, j):     # do segments i and j exist and meet at an angle?
        if j < 0 or j >= len(segs):
            return False
        a = (segs[i][1] - segs[i][0]).xy.normalized()
        b = (segs[j][1] - segs[j][0]).xy.normalized()
        return abs(a.x * b.y - a.y * b.x) > 0.3 or a.dot(b) < -0.5
    joins = list(skip)
    work = []
    for i, (p, q) in enumerate(segs):
        d = (q - p).xy
        if d.length < 0.05:
            continue
        t3 = V((d.x, d.y, 0)).normalized()
        p2, q2 = p.copy(), q.copy()
        sgn = 1 if flat[i] else -1          # landings grow, flights shrink
        if turn(i, i - 1) and (flat[i] != flat[i - 1]):
            p2 = p2 - t3 * (hw * sgn)
            if not flat[i]:
                joins.append((p2.x, p2.y))
        if turn(i, i + 1) and (flat[i] != flat[i + 1]):
            q2 = q2 + t3 * (hw * sgn)
            if not flat[i]:
                joins.append((q2.x, q2.y))
        work.append((i, p2, q2, p2 != p, q2 != q))
    for i, p2, q2, cp, cq in work:
        if flat[i]:
            L = (q2 - p2).xy.length
            _deck_run(k, [p2, q2], width, piles_to=ground, rail=rail, lanterns=(max(2.4, L * 0.6) if lanterns else 0),
                      ends=(cp or (i == 0 and ends[0]), cq or (i == len(segs) - 1 and ends[1])), skip=joins, bent=bent,
                      lantern_side=1 if i % 4 < 2 else -1)
        else:
            _flight(k, V((p2.x, p2.y, p2.z)), V((q2.x, q2.y, q2.z)), width, ground, rail, rise, bent,
                    lantern=bool(lanterns))


def _bbox_finish(k, group, extra=None):
    lo, hi = V((1e9, 1e9, 1e9)), V((-1e9, -1e9, -1e9))
    for _mat, (vs, _fs) in k.parts.items():
        for v in vs:
            lo.x, lo.y, lo.z = min(lo.x, v.x), min(lo.y, v.y), min(lo.z, v.z)
            hi.x, hi.y, hi.z = max(hi.x, v.x), max(hi.y, v.y), max(hi.z, v.z)
    out = _finish(k, 0, 0, 0, 0.0, 1.0, group, (hi.x - lo.x, hi.y - lo.y), hi.z, main=False, extra=extra)
    out["bounds"] = ((round(lo.x, 3), round(lo.y, 3), round(lo.z, 3)), (round(hi.x, 3), round(hi.y, 3), round(hi.z, 3)))
    out["rails"] = out["colliders"]
    return out


# ------------------------------------------------------------------ walkways (world API)
def boardwalk(path, width=3.2, z=None, piles_to=None, rail="rope", lanterns=6.0, sides=(True, True), ends=(False, False),
              openings=(), bent=3.0, seed=1, lod=0, group=None, keep_clear=None, clear_w=3.2):
    """keep_clear: walks under this deck that NO POST may stand on: a list of walk polygons [(x, y) or (x, y, z),
    ...] (3+ points, e.g. the `walk` lists this kit returns) and / or centre lines (2 points, kept `clear_w` =
    3.2 m wide). A pile that would land on one steps aside along its bent (to the nearest clear spot, inside or
    up to 9 m outside the deck) and a 0.28 m beam carries the deck over the walk; where no spot is clear the bent
    has no pile at all. Points with z only count while the deck is above that z. (Same on trestle_stair, pier,
    jetty and cluster.)

    Plank walk on piles along `path` [(x, y) or (x, y, z)] (WORLD). z: deck level when the path is 2D. piles_to:
    (x, y) -> bed z, or a z, or None for a deck lying on the ground. rail rope | timber | None on sides (left,
    right) of travel; ends (start, end) railed across; openings [(x, y)]: the rail is cut within width/2 + 0.1 of
    each. lanterns: spacing of lantern posts, alternating sides (0 = none).
    Returns walk (a quad per leg, heights per corner), rails = colliders (boxes with z0, z1), lanterns, bulb_rows
    (one zigzag over the walk from lantern post to lantern post), outline, length, tris."""
    k = K(lod, seed)
    k.set_clear(keep_clear, clear_w)
    pts = _path3(path, z)
    L = _deck_run(k, pts, max(2.0, width), piles_to, rail, sides, lanterns, ends, openings, bent)
    return _bbox_finish(k, group, dict(length=round(L, 3), width=width, path=[tuple(p) for p in pts]))


def trestle_stair(a, b, width=WALK_W, via=(), ground=None, rail="rope", rise=0.17, flight_rise=3.6, landing=None, lanterns=True,
                  bent=2.8, ends=(False, False), openings=(), seed=1, lod=0, group=None, keep_clear=None, clear_w=3.2):
    """keep_clear: walks under the stair that NO POST may stand on: walk polygons [(x, y) or (x, y, z), ...]
    (3+ points) and / or centre lines (2 points, kept `clear_w` = 3.2 m wide). A trestle leg that would land on one
    steps aside along its bent and a beam carries the flight over the walk (see boardwalk()).

    Timber flights on X-braced trestles from a to b (x, y, z) (WORLD). via [(x, y, z)]: vertices in between;
    neighbours at the same z are joined by a landing deck, others by a flight (see switchback()). Without via the
    line a-b is cut into flights of at most `flight_rise` metres with landings `landing` long (default = width).
    ground: (x, y) -> z, a z, or None (= the foot's level): where the trestle legs stand.
    Returns walk (sloped quads for flights, flat for landings), rails = colliders, lanterns, bulb_rows, slope, tris."""
    k = K(lod, seed)
    k.set_clear(keep_clear, clear_w)
    a, b = V(a), V(b)
    landing = landing or width
    if via:
        pts = [a] + [V(p) for p in via] + [b]
    else:
        dz = b.z - a.z
        d = (b - a).xy
        run = d.length
        nf = max(1, math.ceil(abs(dz) / flight_rise - 1e-6))
        while nf > 1 and run - (nf - 1) * landing < abs(dz) * 1.25:
            nf -= 1
        fr = (run - (nf - 1) * landing) / nf
        t3 = V((d.x, d.y, 0)).normalized()
        pts, cur = [a], a.copy()
        for i in range(nf):
            cur = cur + t3 * fr + V((0, 0, dz / nf))
            pts.append(cur.copy())
            if i < nf - 1:
                cur = cur + t3 * landing
                pts.append(cur.copy())
    g = _zfun(ground, min(a.z, b.z))
    _stair_core(k, pts, width, g, rail, rise, bent, lanterns, skip=openings, ends=ends)
    slopes = [abs(q.z - p.z) / max(0.01, (q - p).xy.length) for p, q in zip(pts, pts[1:]) if abs(q.z - p.z) > 0.02]
    return _bbox_finish(k, group, dict(width=width, vertices=[tuple(p) for p in pts], slope=round(max(slopes), 3) if slopes else 0.0,
                                      foot=tuple(a), head=tuple(b)))


def switchback(a, z_top, yaw=0.0, flights=3, run=None, width=WALK_W, gap=0.25, slope=0.58, first=1):
    """Vertices of a zigzag for trestle_stair: flights run along local x (first = +1 to the right of someone
    looking at the front, -1 to the left), each landing steps back (local +y, into the hill) by width + gap.
    a = (x, y, z): the foot of the first flight (its centreline). Returns (a, via, b)."""
    a = V(a)
    ex, ey = V((math.cos(yaw), math.sin(yaw), 0)), V((-math.sin(yaw), math.cos(yaw), 0))
    dz = (z_top - a.z) / flights
    run = run or abs(dz) / slope
    hw = width / 2
    pts, cur, sg = [], a - ex * (hw * first), first
    pts.append(cur.copy())
    for i in range(flights):
        cur = cur + ex * (sg * (run + 2 * hw)) + V((0, 0, dz))
        pts.append(cur.copy())
        if i < flights - 1:
            cur = cur + ey * (width + gap)
            pts.append(cur.copy())
            sg = -sg
    return tuple(pts[0]), [tuple(p) for p in pts[1:-1]], tuple(pts[-1])


def pier(a, b, width=4.0, z=None, bed=None, rail="rope", lanterns=6.0, head=(9.0, 4.0), ladder=True, barrels=3, crates=2,
         stub=0.14, seed=1, lod=0, group=None, keep_clear=None, clear_w=3.2):
    """keep_clear: walks (polygons or 2-point centre lines, `clear_w` wide) no pile may stand on; see boardwalk().

    A pier from a (landward, open) out to b over the water (WORLD; 2D points + z, or 3D). bed: (x, y) -> z or a z
    (default 2.5 m below the deck). head (length, depth): a T-head across the end, or None. Returns walk, rails,
    lanterns, bulb_rows, props (barrels and crates on the head), anchors ladder / moor."""
    k = K(lod, seed)
    k.set_clear(keep_clear, clear_w)
    a, b = _path3([a, b], z)
    bed = _zfun(bed, a.z - 2.5)
    d = (b - a).xy.normalized()
    t3, m3 = V((d.x, d.y, 0)), V((-d.y, d.x, 0))
    if head:
        hl, hd = head
        c = b + t3 * (hd / 2)
        _deck_run(k, [a, b], width, bed, rail, (True, True), lanterns, (False, False), [(b.x, b.y)], stub=stub)
        _deck_run(k, [c + m3 * (hl / 2), c - m3 * (hl / 2)], hd, bed, rail, (True, True), lanterns, (True, True),
                  [(b.x, b.y)] + ([(c.x + t3.x * hd / 2, c.y + t3.y * hd / 2)] if ladder else []), stub=stub)
        end = c + t3 * (hd / 2)
        if not lod:
            with k.push(pos=(c.x, c.y, c.z), yaw=math.atan2(m3.y, m3.x)):
                k.props(-hl / 2 + 0.3, hl / 2 - 0.3, -hd / 2 + 0.6, 0.0, barrels, crates, keep_out=[(-width / 2 - 0.3, width / 2 + 0.3)])
    else:
        _deck_run(k, [a, b], width, bed, rail, (True, True), lanterns, (False, not ladder), (), stub=stub)
        end = b
    if ladder and not lod:
        zb = bed(end.x, end.y)
        for sd in (-0.25, 0.25):
            k.rod(end + m3 * sd + t3 * 0.12 + V((0, 0, 1.0)), V((end.x + m3.x * sd + t3.x * 0.12, end.y + m3.y * sd + t3.y * 0.12, zb)), 0.045, BEAM, 4)
        nr = int((end.z - zb) / 0.32)
        for j in range(nr):
            zz = end.z - 0.2 - j * 0.32
            k.rod(V((end.x - m3.x * 0.25 + t3.x * 0.12, end.y - m3.y * 0.25 + t3.y * 0.12, zz)),
                  V((end.x + m3.x * 0.25 + t3.x * 0.12, end.y + m3.y * 0.25 + t3.y * 0.12, zz)), 0.026, BEAM, 3)
    k.anchor("ladder", tuple(end))
    k.anchor("moor", tuple(end - t3 * 1.5 + m3 * (width / 2 + (head[0] / 2 - width / 2 if head else 0) + 1.2)))
    k.anchor("moor", tuple(end - t3 * 1.5 - m3 * (width / 2 + (head[0] / 2 - width / 2 if head else 0) + 1.2)))
    return _bbox_finish(k, group, dict(width=width, foot=tuple(a), head=tuple(end)))


def jetty(a, b, width=WALK_W, z=None, bed=None, rail=None, lanterns=5.0, ladder=True, seed=1, lod=0, group=None,
          keep_clear=None, clear_w=3.2):
    """A plain boat jetty: no T-head, no rails by default (mooring posts 0.6 m proud instead), a ladder at the end.
    keep_clear: see boardwalk()."""
    return pier(a, b, width, z, bed, rail, lanterns, None, ladder, 0, 0, 0.6, seed, lod, group, keep_clear, clear_w)


def rope_bridge(a, b, width=WALK_W, sag=0.6, rail_h=1.1, portals=True, lanterns=True, ground=None, seed=1, lod=0, group=None):
    """A plank bridge hung on ropes from a to b (x, y, z) (WORLD): RIGID, walkable, `width` clear between the hand
    ropes, the deck sagging `sag` metres at mid-span (0.3 .. 1.5). portals: a pair of posts with a cross beam 3.4 m
    up at each end (ground: where the posts stand). Returns walk (a strip of sloped quads), rails = colliders (one
    box per side), lanterns, bulb_rows (the two hand ropes), tris."""
    k = K(lod, seed)
    a, b = V(a), V(b)
    d = (b - a).xy
    L = d.length
    t = d / L
    t3, m3, up = V((t.x, t.y, 0)), V((-t.y, t.x, 0)), V((0, 0, 1))
    hw = width / 2
    rnd = k.rnd

    def C(u):
        p = a.lerp(b, u)
        p.z -= sag * 4 * u * (1 - u)
        return p
    nseg = max(4, round(L / 2.0))
    for i in range(nseg):
        p, q = C(i / nseg), C((i + 1) / nseg)
        k.rec_walk([p - m3 * hw, q - m3 * hw, q + m3 * hw, p + m3 * hw])
    nb = nseg if lod else max(4, round(L / 0.55))
    for j in range(nb):
        g = 0.0 if lod else 0.07
        p, q = C((j + g) / nb), C((j + 1 - g) / nb)
        o = V((0, 0, 0)) if lod else V((0, 0, rnd.uniform(-0.02, 0.02)))
        ex = 0.0 if lod else rnd.uniform(0.0, 0.12)
        k.quad(p - m3 * (hw + ex) + o, q - m3 * (hw + ex) + o, q + m3 * (hw + ex * 0.5) + o, p + m3 * (hw + ex * 0.5) + o,
               PALE if (not lod and rnd.random() < 0.12) else DECKS[0 if lod else rnd.randrange(3)])
    ns = nseg if lod else max(6, round(L / 1.6))
    us = [i / ns for i in range(ns + 1)]
    rows = []
    for sd in (1, -1):
        e = m3 * (sd * (hw + 0.08))
        k.tube([C(u) + e - up * 0.1 for u in us], 0.06, ROPE, 3 if lod else 4)
        hand = [C(u) + e + up * (rail_h - 0.3 * 4 * u * (1 - u) * min(1.0, sag + 0.4)) for u in us]
        k.tube(hand, 0.045, ROPE, 3 if lod else 4)
        rows.append([k.L(p) for p in hand])
        if not lod:
            k.tube([C(u) + e + up * (rail_h * 0.5 - 0.15 * 4 * u * (1 - u)) for u in us], 0.028, ROPE, 3)
            for u, h in zip(us[1:-1], hand[1:-1]):
                k.rod(h, C(u) + e - up * 0.1, 0.016, ROPE, 3)
        pa, pb = a + e, b + e
        k.rec_box(pa, pb, 0.2, min(a.z, b.z) - sag - 0.2, max(a.z, b.z) + rail_h + 0.1)
    k.res["bulb_rows"] += rows
    if portals:
        g = _zfun(ground)
        for end, sgn in ((a, -1), (b, 1)):
            base = end + t3 * (0.35 * sgn)
            for sd in (1, -1):
                p = base + m3 * (sd * (hw + 0.3))
                zb = (g(p.x, p.y) - 0.3) if g else end.z - 0.6
                k.pole((p.x, p.y, min(zb, end.z - 0.6)), (p.x, p.y, end.z + 3.7), 0.15, PILE, caps=True)
                if not lod:
                    k.timber(p + up * 2.7, p - m3 * (sd * 0.8) + up * 3.45, 0.13, BEAM)
                    k.rope(p + up * 3.3, end - t3 * (sgn * 2.2) + m3 * (sd * (hw + 0.08)) + up * (rail_h - 0.1), 0.25, 0.03)
                if lanterns:
                    k.lantern((p.x + m3.x * sd * 0.02, p.y + m3.y * sd * 0.02, end.z + 3.7 + 0.6), 1.15)
            k.timber(base + m3 * (hw + 0.6) + up * 3.5, base - m3 * (hw + 0.6) + up * 3.5, 0.2, BEAM, caps=True)
    k.anchor("ends", tuple(a))
    k.anchor("ends", tuple(b))
    return _bbox_finish(k, group, dict(width=width, length=round(L, 3), sag=sag, low=round(min(a.z, b.z) - sag, 3)))


# ------------------------------------------------------------------ shared building bits
def _colors(P, r, n):
    cols = P.get("colors")
    if isinstance(cols, str):
        cols = [cols] * n
    if not cols:
        cols = [r.choice(WALL_NAMES)]
        while len(cols) < n:
            cols.append(r.choice([c for c in WALL_NAMES if c != cols[-1]]))
    return (list(cols) + [cols[-1]] * n)[:n]


def _base(k, x0, x1, y0, y1, piles, foot):
    """Deck on braced piles (piles > 0) or on a stone foot."""
    if piles > 0.05:
        k.deck(x0, x1, y0, y1)
        k.piles(x0 + 0.25, x1 - 0.25, y0 + 0.3, y1 - 0.25, piles)
    else:
        k.stonefoot(x0, x1, y0, y1, max(0.3, foot))
        k.deck(x0, x1, y0, y1, thick=0.1)


def _frame(k, w, d, lo, h, plates=True, mid=0.0):
    """Corner posts and wall plates of a box x -w/2..w/2, y 0..d (current frame); mid: stud spacing on the front."""
    if k.lod:
        return
    for (x, y) in ((-w / 2 - 0.02, -0.02), (w / 2 + 0.02, -0.02), (w / 2 + 0.02, d + 0.02), (-w / 2 - 0.02, d + 0.02)):
        k.timber((x, y, lo), (x, y, h), 0.22, BEAM)
    if plates:
        k.timber((-w / 2 - 0.1, -0.04, h - 0.1), (w / 2 + 0.1, -0.04, h - 0.1), 0.2, BEAM)
        k.timber((w / 2 + 0.1, d + 0.04, h - 0.1), (-w / 2 - 0.1, d + 0.04, h - 0.1), 0.18, BEAM)
        for sg in (-1, 1):
            k.timber((sg * (w / 2 + 0.04), 0, h - 0.1), (sg * (w / 2 + 0.04), d, h - 0.1), 0.18, BEAM)
    if mid:
        m = max(1, round(w / mid))
        for j in range(1, m):
            k.timber((-w / 2 + w * j / m, -0.03, lo), (-w / 2 + w * j / m, -0.03, h), 0.15, BEAM)


def _bay(k, c, bw, proj, sill, head, mw, mr):
    """A three-sided lit bay window on the wall y = 0, centred x = c (current frame, outside = -y)."""
    s = min(0.85, bw * 0.2)
    pts = [(c - bw / 2, 0.0), (c - bw / 2 + s, -proj), (c + bw / 2 - s, -proj), (c + bw / 2, 0.0)]
    up = V((0, 0, 1))
    for (a, b), npanes in zip(zip(pts, pts[1:]), (1, max(2, round((bw - 2 * s) / 0.95)), 1)):
        k.wall(a, b, 0.0, sill, mw, "plank", ragged=0.0)
        A, B = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        t = (B - A).normalized()
        nrm = V((t.y, -t.x, 0))
        L = (B - A).length
        for j in range(npanes):
            u0, u1 = L * j / npanes + 0.07, L * (j + 1) / npanes - 0.07
            for z0, z1, mat in ((sill + 0.1, head - 0.75, WINDOW), (head - 0.62, head - 0.08, WINDOW2)):
                if k.lod and mat is WINDOW2:
                    continue
                q = [A + t * u0 + nrm * 0.02 + up * z0, A + t * u1 + nrm * 0.02 + up * z0,
                     A + t * u1 + nrm * 0.02 + up * (z1 if not k.lod else head - 0.08), A + t * u0 + nrm * 0.02 + up * (z1 if not k.lod else head - 0.08)]
                k.face(q, mat)
            if not k.lod:
                k.timber(A + t * (L * j / npanes) + up * sill, A + t * (L * j / npanes) + up * head, 0.14, BEAM)
        k.face([A + up * sill, B + up * sill, B + up * head, A + up * head], TIMBER)
        if not k.lod:
            k.timber(A + nrm * 0.03 + up * sill, B + nrm * 0.03 + up * sill, 0.18, BEAM)
            k.timber(A + nrm * 0.03 + up * head, B + nrm * 0.03 + up * head, 0.18, BEAM)
            k.timber(A + nrm * 0.03 + up * (head - 0.68), B + nrm * 0.03 + up * (head - 0.68), 0.1, BEAM)
        k.face([A + nrm * 0.25 + up * head, B + nrm * 0.25 + up * head, V((b[0] * 0.9 + c * 0.1, 0.0, head + 0.8)),
                V((a[0] * 0.9 + c * 0.1, 0.0, head + 0.8))], mr[k.rnd.randrange(3)])
    k.face([V((pts[0][0], 0, 0.02)), V((pts[1][0], pts[1][1], 0.02)), V((pts[2][0], pts[2][1], 0.02)), V((pts[3][0], 0, 0.02))], DECKS[2])
    if not k.lod:
        k.timber((pts[1][0], -proj, sill), (pts[1][0], -proj, head), 0.16, BEAM)
        k.timber((pts[2][0], -proj, sill), (pts[2][0], -proj, head), 0.16, BEAM)


def _plank_door(k, x, y0, y1, z0, z1, sg, trim, pane=True):
    """A shut plank door in a wall plane x = const (facing sg along x)."""
    q = [(x + sg * 0.05, y0, z0), (x + sg * 0.05, y1, z0), (x + sg * 0.05, y1, z1), (x + sg * 0.05, y0, z1)]
    k.face(q if sg < 0 else q[::-1], trim)
    if pane and not k.lod:
        ym, zz = (y0 + y1) / 2, z0 + (z1 - z0) * 0.62
        q = [(x + sg * 0.065, ym - 0.25, zz), (x + sg * 0.065, ym + 0.25, zz), (x + sg * 0.065, ym + 0.25, zz + 0.5), (x + sg * 0.065, ym - 0.25, zz + 0.5)]
        k.face(q if sg < 0 else q[::-1], WINDOW)
        for yy in (y0 - 0.08, y1 + 0.08):
            k.timber((x + sg * 0.04, yy, z0), (x + sg * 0.04, yy, z1 + 0.1), 0.14, BEAM)
        k.timber((x + sg * 0.04, y0 - 0.2, z1 + 0.1), (x + sg * 0.04, y1 + 0.2, z1 + 0.1), 0.16, BEAM)


def _table(k, p, stools=3, lantern=True, yaw0=0.0):
    """A barrel table with stools; seats are recorded as anchors {pos, yaw (facing the table)}."""
    x, y, z = p
    k.barrel((x, y, z), 0.4, 0.95)
    if not k.lod:
        k.cyl((x, y, z + 0.95), 0.62, 0.06, DECKS[1], seg=8, cap=True, bottom=True)
        if lantern:
            k.lantern((x, y, z + 1.01 + 0.42), 0.6)
    for j in range(stools):
        a = yaw0 + j * TAU / stools
        sx, sy = x + 1.05 * math.cos(a), y + 1.05 * math.sin(a)
        if not k.lod:
            k.cyl((sx, sy, z), 0.2, 0.5, BARREL, seg=6, r2=0.22, cap=True)
        k.anchor("seats", dict(pos=k.L((sx, sy, z + 0.5)), yaw=math.atan2(-(x - sx), (y - sy)) + PI))


# ------------------------------------------------------------------ tavern
def tavern(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """The inn: a jettied gabled block with the mascot door, and a lower wing with a big lit bay window under a
    roof deck (rope rails, barrel tables with seats, sail awning, festoon posts) reached by a 3 m trestle flight.
    See the module docstring. Returns walk (deck, landing, flight), anchors seats / deck / deck_door."""
    seed = int(params.get("seed", 1))
    r = random.Random(seed * 6151 + 3)
    P = _take(params, dict(seed=seed, width=16.0, depth=11.0, storeys=2, ground_h=4.4, storey_h=3.0, wing=0.45, bay_w=None,
                           tables=None, stair="side", sign="mug", piles=0.0, foot=0.8, colors=None, roof_color="crimson",
                           trim=None, overhang=0.9, sag=0.3, patch=0.12, beak=0.55, pitch=1.1, ridge_shift=0.0, jetty=0.55,
                           crook=3.0, shutters=0.6, awning="crimson", banner=True, barrels=4, crates=2, mirror=False, lod=0,
                           balconies=2, tower=True, half_timber=True, dormers=2, strings=True, plants=0), "tavern")
    k = K(P["lod"], seed)
    lod, rnd = k.lod, k.rnd
    W, D = _clamp(P["width"], 12.0, 20.0), _clamp(P["depth"], 9.0, 14.0)
    gh, sh, n = max(4.2, P["ground_h"]), P["storey_h"], int(_clamp(P["storeys"], 2, 3))
    cols = _colors(P, r, 3)
    trim = TRIMS[P["trim"] or r.choice([c for c in ("teal", "bone", "rust", "ochre") if c != cols[0]])]
    mroof = ROOFS[P["roof_color"]]
    Wm = W * (1 - _clamp(P["wing"], 0.35, 0.55))
    xm = -W / 2 + Wm
    cxm, cxw, Ww = (-W / 2 + xm) / 2, (xm + W / 2) / 2, W - Wm
    stair = P["stair"] == "side"
    _base(k, -W / 2 - 0.3, W / 2 + (3.75 if stair else 0.3), 0.0, D + 0.3, P["piles"], P["foot"])
    gz = -P["piles"] if P["piles"] > 0.05 else 0.0
    # ---- main block
    mw0, mw1, mww = WALLS[cols[0]], WALLS[cols[1]], WALLS[cols[2]]
    with k.push(pos=(cxm, 0, 0)):
        A, B, C, E = (-Wm / 2, 0), (Wm / 2, 0), (Wm / 2, D), (-Wm / 2, D)
        du = Wm / 2
        k.wall(A, B, 0, gh, mw0, "clap", holes=[(du - DOOR_W / 2, du + DOOR_W / 2, 0, DOOR_H)])
        k.wall(C, E, 0, gh, mw0, "plank")
        k.wall(E, A, 0, gh, mw0, "clap")
        k.door(A, B, du, 0.0, trim=trim)
        _frame(k, Wm, D, 0, gh)
        span = du - DOOR_W / 2 - 0.9
        if span > 1.2:
            for sg in (-1, 1):
                k.window(A, B, du + sg * (DOOR_W / 2 + 0.5 + span / 2), 2.2, min(1.1, span - 0.3), 1.5, rnd.uniform(-3, 3), 2, True, trim)
        for j in range(2):
            k.window(E, A, D * (0.3 + 0.4 * j), 2.3, 1.0, 1.4, rnd.uniform(-3, 3), 2, False, trim)
            k.window(C, E, Wm * (0.3 + 0.4 * j), 2.3, 1.0, 1.4, rnd.uniform(-3, 3), 0, False, trim)
    zc, wj, fy = gh, Wm, 0.0
    fys = [0.0]
    mwu = PLASTER if P["half_timber"] else mw1
    ust = "flat" if P["half_timber"] else "clap"
    for i in range(1, n):
        fy -= P["jetty"] * (1.0 if i == 1 else 0.6)
        wj = Wm + 0.25
        with k.push(pos=(cxm - 0.12, fy, zc), yaw=math.radians(rnd.uniform(-1.5, 1.5)), rot=(math.radians(rnd.uniform(-1, 1)), math.radians(rnd.uniform(-1, 1)), 0)):
            d2 = D - fy - (0.0 if i == 1 else 0.6)
            A, B, C, E = (-wj / 2, 0), (wj / 2, 0), (wj / 2, d2), (-wj / 2, d2)
            k.wall(A, B, -0.25, sh, mwu, ust)
            k.wall(B, C, -0.25, sh, mwu, ust)
            k.wall(C, E, -0.25, sh, mw1, "plank")
            k.wall(E, A, -0.25, sh, mwu, ust)
            _frame(k, wj, d2, -0.25, sh)
            m = max(2, int(wj / 1.9))
            fys.append(fy)
            if P["half_timber"] and not lod:
                _ht_timbers(k, wj, d2, -0.25, sh, {"front": [(wj * (j + 0.5) / m, sh * 0.5, 0.95, 1.5) for j in range(m)]}, False, False)
            for j in range(m):
                k.window(A, B, wj * (j + 0.5) / m, sh * 0.5, 0.95, 1.5, rnd.uniform(-1, 1) * P["crook"], 2 if rnd.random() < P["shutters"] else 0, True, trim)
            for j in range(2):
                k.window(E, A, d2 * (0.28 + 0.44 * j), sh * 0.5, 0.9, 1.4, rnd.uniform(-1, 1) * P["crook"], 2, False, trim)
                k.window(C, E, wj * (0.28 + 0.44 * j), sh * 0.5, 0.9, 1.3, rnd.uniform(-3, 3), 0, False, trim)
            if i > 1 or not stair:
                k.window(B, C, d2 * 0.5, sh * 0.5, 0.9, 1.4, rnd.uniform(-3, 3), 2, False, trim)
            if not lod:
                k.timber((-wj / 2 - 0.14, -0.05, 0.02), (wj / 2 + 0.14, -0.05, 0.02), 0.26, BEAM, caps=True)
                mj = max(2, round(wj / 1.0))
                for j in range(mj + 1):
                    xx = -wj / 2 + 0.15 + (wj - 0.3) * j / mj
                    k.timber((xx, P["jetty"] + 0.06, -0.17), (xx, -0.17, -0.17), 0.17, BEAM, caps=True)
                for a_ in range(1, m):
                    k.timber((-wj / 2 + wj * a_ / m, -0.03, -0.25), (-wj / 2 + wj * a_ / m, -0.03, sh), 0.15, BEAM)
                for sg in (-1, 1):
                    k.timber((sg * (wj / 2 - 0.06), -0.045, sh * 0.5), (sg * (wj / 2 - 1.0), -0.045, sh - 0.14), 0.14, BEAM)
            if i == n - 1:
                H = _roof(k, wj, d2, sh, "gable", mroof, mwu, P)
                top = zc + sh + H + 0.8
                if not lod:
                    k.lantern((0, -P["overhang"] - 0.25 - P["beak"], sh + H - 0.5), 1.1, hang=0.5)
                    _chimney(k, "stack", wj, d2, sh, H, -1)
        zc += sh
    # ---- wing: bay window below, roof deck above
    zd = gh + 0.16
    with k.push(pos=(cxw, 0, 0)):
        A, B, C, E = (-Ww / 2, 0), (Ww / 2, 0), (Ww / 2, D), (-Ww / 2, D)
        bw = min(P["bay_w"] or 6.4, Ww - 1.2)
        k.wall(A, B, 0, gh, mww, "plank")
        k.wall(B, C, 0, gh, mww, "clap")
        k.wall(C, E, 0, gh, mww, "plank")
        _frame(k, Ww, D, 0, gh)
        _bay(k, 0.0, bw, 1.25, 0.8, 3.7, mww, mroof)
        for j in range(max(1, int(D / 4))):
            if not stair:
                k.window(B, C, D * (j + 0.5) / max(1, int(D / 4)), 2.3, 1.0, 1.4, rnd.uniform(-3, 3), 2, False, trim)
            k.window(C, E, Ww * (0.25 + 0.5 * j) if j < 2 else Ww * 0.5, 2.3, 1.0, 1.4, rnd.uniform(-3, 3), 0, False, trim)
    dx0, dx1, dy0, dy1 = xm + 0.05, W / 2 + 0.3, -1.4, D + 0.1
    nbal = int(_clamp(P["balconies"], 0, 3))
    tower = bool(P["tower"]) and Ww >= 5.2 and D >= 9.0
    tw_, td_ = 3.6, 3.8
    # ---- balcony tiers on the main block: a posted gallery at the deck's level, then one per storey, then the gable
    gx0, gx1 = -W / 2 - 0.15, xm + 0.05
    yg = fys[1] - 1.5
    if nbal >= 1:
        k.box(((gx0 + gx1) / 2, (yg + fys[1]) / 2, zd - 0.22), (gx1 - gx0, fys[1] - yg + 0.1, 0.22), DECKS[0], open_bottom=False)
        k.rail([(gx0 + 0.08, fys[1], zd), (gx0 + 0.08, yg + 0.08, zd), (gx1 - 0.05, yg + 0.08, zd), (gx1 - 0.05, dy0, zd)], "rope", 1.0, 1.7,
               collide=False, post_mat=BEAM)
        ptop = zd + (sh if (n == 3 and nbal >= 2) else 0.0)
        for j, px in enumerate((gx0 + 0.2, cxm - DOOR_W / 2 - 0.5, cxm + DOOR_W / 2 + 0.5, gx1 - 0.3)):
            k.timber((px, yg + 0.12, 0.0), (px, yg + 0.12, ptop - 0.1), 0.2, BEAM)
            if not lod:
                k.timber((px, yg + 0.12, zd - 1.1), (px, fys[1] - 0.2 if yg + 1.0 > fys[1] else yg + 1.0, zd - 0.24), 0.13, BEAM)
                k.timber((px, yg + 0.12, zd - 1.1), (px + (0.9 if j % 2 == 0 else -0.9), yg + 0.12, zd - 0.24), 0.13, BEAM)
            if j in (0, 3):
                k.lantern((px, yg - 0.12, zd - 0.45), 1.0, hang=0.15)
        k.timber((gx0, yg + 0.12, zd - 0.3), (gx1, yg + 0.12, zd - 0.3), 0.2, BEAM, caps=True)
        k.res["bulb_rows"].append([k.L((gx0, yg, zd + 1.05)), k.L((gx1, yg, zd + 1.05))])
        k.anchor("plant_spots", (gx0 + 0.55, yg + 0.5, zd))
        k.anchor("plant_spots", (gx1 - 0.7, yg + 0.5, zd))
        k.anchor("vine_paths", [(gx0 + 0.3, yg + 0.06, zd + 0.15), (gx0 + 0.3, yg + 0.06, zd + 1.0), (cxm, yg + 0.06, zd + 1.0)])
    tiers = []
    if nbal >= 2:
        if n == 3:
            tiers.append((gx0 + 0.25, gx1 - 0.2, fys[2], 1.3, gh + sh + 0.02))
        else:
            tiers.append((cxm - 2.0, cxm + 1.8, fys[-1], 1.2, gh + sh * (n - 1) + 0.02))
    if nbal >= 3 and n == 3:
        tiers.append((cxm - 2.0, cxm + 1.8, fys[-1], 1.2, gh + sh * 2 + 0.02))
    for (bx0, bx1, yw, dep, zb) in tiers:
        k.box(((bx0 + bx1) / 2, yw - dep / 2, zb - 0.16), (bx1 - bx0, dep + 0.05, 0.16), DECKS[1], open_bottom=False)
        k.rail([(bx0 + 0.06, yw - 0.05, zb), (bx0 + 0.06, yw - dep + 0.06, zb), (bx1 - 0.06, yw - dep + 0.06, zb), (bx1 - 0.06, yw - 0.05, zb)],
               "rope", 0.95, 1.5, collide=False, post_mat=BEAM)
        if not lod:
            for px in (bx0 + 0.25, (bx0 + bx1) / 2, bx1 - 0.25):
                k.timber((px, yw - dep + 0.1, zb - 0.16), (px, yw - 0.02, zb - 1.0), 0.12, BEAM)
            k.lantern((bx1 - 0.1, yw - dep + 0.06, zb + 1.75), 0.85)
            k.timber((bx1 - 0.1, yw - dep + 0.06, zb), (bx1 - 0.1, yw - dep + 0.06, zb + 1.3), 0.09, BEAM)
        k.res["bulb_rows"].append([k.L((bx0, yw - dep, zb + 1.0)), k.L((bx1, yw - dep, zb + 1.0))])
        k.anchor("plant_spots", (bx0 + 0.45, yw - dep + 0.45, zb))
        k.anchor("vine_paths", [(bx1 - 0.3, yw - dep + 0.05, zb + 0.95), (bx0 + 0.6, yw - dep + 0.05, zb + 0.95)])
    # ---- a snug tower at the back of the deck: steps the massing down from the gable to the deck
    if tower:
        with k.push(pos=(xm + 0.1 + tw_ / 2, D - td_, zd)):
            th = 3.2
            A, B, C, E = (-tw_ / 2, 0), (tw_ / 2, 0), (tw_ / 2, td_), (-tw_ / 2, td_)
            mt = PLASTER if P["half_timber"] else mw1
            k.wall(A, B, 0, th, mt, "flat" if P["half_timber"] else "clap")
            k.wall(B, C, 0, th, mt, "flat" if P["half_timber"] else "clap")
            k.wall(C, E, 0, th, mw1, "plank")
            _frame(k, tw_, td_, 0, th)
            k.window(A, B, tw_ * 0.5, 1.45, 1.3, 2.0, rnd.uniform(-2, 2), 0, True, trim)
            k.window(B, C, td_ * 0.5, 1.7, 0.95, 1.4, rnd.uniform(-3, 3), 2, False, trim)
            k.window(C, E, tw_ * 0.5, 1.7, 0.9, 1.3, rnd.uniform(-3, 3), 0, False, trim)
            if P["half_timber"] and not lod:
                k.timber((tw_ / 2 + 0.035, 0.1, 0.05), (tw_ / 2 + 0.035, td_ - 0.1, th * 0.45), 0.12, BEAM)
                k.timber((tw_ / 2 + 0.035, td_ - 0.1, th * 0.5), (tw_ / 2 + 0.035, 0.1, th - 0.1), 0.12, BEAM)
            Ht = _roof(k, tw_, td_, th, "hip", mroof, mt, dict(P, dormers=0, pitch=1.5, overhang=0.6, sag=0.1))
            k.bracket_lantern((tw_ * 0.5 - 0.3, -0.03, 2.75), 0.7, size=0.9)
            if not lod:
                k.timber((0, td_ / 2, th + Ht - 0.3), (0, td_ / 2, th + Ht + 1.3), 0.08, BEAM, caps=True)
        top = max(top, zd + 3.2 + Ht + 1.4)
    k.deck(dx0, dx1, dy0, dy1, zd, thick=0.3)
    k.rec_walk([(dx0, dy0, zd), (dx1, dy0, zd), (dx1, dy1, zd), (dx0, dy1, zd)])
    k.anchor("deck", [(dx0, dy0, zd), (dx1, dy0, zd), (dx1, dy1, zd), (dx0, dy1, zd)])
    if not lod:
        for xx in (dx0 + 0.3, (dx0 + dx1) / 2, dx1 - 0.3):
            k.timber((xx, dy0 + 0.1, zd - 0.3), (xx, 0.0, zd - 1.1), 0.16, BEAM)
    run = zd / 0.62
    y_top = D - 3.3
    y_foot = y_top - run
    xs = W / 2 + 0.3 + 0.14 + 1.5 + 0.08
    skip = [(dx1, y_top + 1.65)] if stair else []
    e = 0.12
    k.rail([(dx0 + e, dy0 + e, zd), (dx1 - e, dy0 + e, zd), (dx1 - e, dy1 - e, zd), (dx0 + e, dy1 - e, zd)], "rope", 1.05, 1.7, skip=skip, rad=1.7,
           post_mat=BEAM)
    # festoon posts with lanterns at the deck corners and mid-front
    fest = []
    for (px, py) in ((dx0 + e, dy0 + e), ((dx0 + dx1) / 2, dy0 + e), (dx1 - e, dy0 + e), (dx1 - e, (dy0 + y_top) / 2), (dx1 - e, dy1 - e)):
        k.timber((px, py, zd), (px, py, zd + 2.75), 0.12, BEAM)
        k.lantern((px, py, zd + 2.75 + 0.5), 1.0)
        fest.append(k.L((px, py, zd + 2.72)))
    k.res["bulb_rows"].append(fest)
    k.res["bulb_rows"].append([k.L((dx0 + e, dy0 + e, zd + 2.72)), k.L((dx1 - e, (dy0 + y_top) / 2, zd + 2.72))])
    # awning over the back of the deck
    if P["awning"]:
        ya, yb = D * 0.5, D - 0.2
        if tower:
            dx0 += tw_ + 0.25
        for (px, py) in ((dx0 + 0.4, ya), (dx1 - 0.5, ya)):
            k.timber((px, py, zd), (px, py, zd + 2.9), 0.12, BEAM)
        k.slope((dx0 + 0.1, ya - 0.4, zd + 2.85), (dx1 - 0.3, ya - 0.4, zd + 2.85), (dx1 - 0.3, yb, zd + 3.6), (dx0 + 0.1, yb, zd + 3.6),
                CLOTH[P["awning"]], max(3, round(Ww / 1.2)), 3, 0.3, dip=0.2, lift=0.0, ragged=0.15, patch=0.12, under=None,
                stripe=P["awning"] == "stripe")
        for px in (dx0 + 0.4, dx1 - 0.5):
            k.timber((px, yb, zd), (px, yb, zd + 3.65), 0.12, BEAM)
        if tower:
            dx0 -= tw_ + 0.25
    nt = P["tables"] or max(2, min(8, int(Ww * D / 20)))
    cols_n = 2 if Ww > 6.2 else 1
    rows_n = math.ceil(nt / cols_n)
    done = 0
    for j in range(rows_n):
        for i in range(cols_n):
            if done >= nt:
                break
            tx = dx0 + 1.6 + (dx1 - dx0 - 3.6) * (i / max(1, cols_n - 1) if cols_n > 1 else 0.3)
            ty = dy0 + 1.7 + (dy1 - dy0 - 3.4) * (j + 0.3 * (i % 2)) / max(1, rows_n - 0.4)
            if stair and tx > dx1 - 2.6 and y_top - 0.6 < ty < y_top + 3.9:
                tx = dx1 - 3.2
            if tower and tx < xm + tw_ + 1.3 and ty > D - td_ - 1.2:
                ty = D - td_ - 1.3 - 2.3 * (done % 2)
            _table(k, (tx, ty, zd), 3, True, rnd.uniform(0, TAU))
            k.rec_rect((tx, ty), 0.9, 0.9, zd, zd + 1.0, key="props")
            done += 1
    _plank_door(k, xm, 1.2, 2.5, zd, zd + 2.1, 1, trim)
    k.anchor("deck_door", (xm + 0.3, 1.85, zd))
    k.anchor("plant_spots", (dx1 - 0.55, dy0 + 0.55, zd))
    k.anchor("plant_spots", (xm + 0.6, dy0 + 0.55, zd))
    k.anchor("vine_paths", [(dx1 - 0.14, dy0 + 0.14, zd + 0.2), (dx1 - 0.14, dy0 + 0.14, zd + 2.6), (dx1 - 2.4, dy0 + 0.14, zd + 2.5)])
    if stair:
        _flight(k, (xs, y_foot, 0.0), (xs, y_top, zd), WALK_W, gz, "rope", 0.17, 2.8, lantern=1)
        k.deck(dx1, xs + 1.6, y_top, y_top + 3.3, zd, thick=0.3)
        k.rec_walk([(dx1, y_top, zd), (xs + 1.6, y_top, zd), (xs + 1.6, y_top + 3.3, zd), (dx1, y_top + 3.3, zd)])
        k.rail([(xs + 1.6 - e, y_top, zd), (xs + 1.6 - e, y_top + 3.3 - e, zd), (dx1, y_top + 3.3 - e, zd)], "rope", 1.05, 1.7, post_mat=BEAM)
        for (px, py) in ((xs + 1.5, y_top + 0.15), (xs + 1.5, y_top + 3.15), (dx1 + 0.3, y_top + 3.15)):
            k.pole((px, py, gz - 0.4), (px, py, zd - 0.2), 0.14, PILE)
        k.xbrace((xs + 1.5, y_top + 0.15), (xs + 1.5, y_top + 3.15), zd - 0.4, gz + 0.4)
        k.anchor("stair_foot", (xs, y_foot, 0.0))
    # ---- frontage dressing
    if P["sign"]:
        k.sign((-W / 2 + 0.25, fy - 0.03, gh + 1.75), 1.6, P["sign"], 1.5, 1.0, WALLS[cols[0]][2] if cols[0] != "tar" else DECKS[2])
    k.bracket_lantern((cxm - DOOR_W / 2 - 0.55, -0.03, 3.3), 0.85)
    k.bracket_lantern((cxm + DOOR_W / 2 + 0.55, -0.03, 3.3), 0.85)
    with k.push(pos=(cxm, D, 0), yaw=PI):
        k.bracket_lantern((0, -0.03, 3.2), 0.8)
    k.res["bulb_rows"].append([k.L((-W / 2 - 0.2, fy - 0.3, gh - 0.1)), k.L((xm, fy - 0.3, gh - 0.1))])
    if not lod:
        k.props(-W / 2 + 0.2, xm - 0.2, -0.6, 0.0, P["barrels"] // 2, P["crates"] // 2,
                keep_out=[(cxm - DOOR_W / 2 - 0.3, cxm + DOOR_W / 2 + 0.3)])
        k.props(xm + 0.2, W / 2 - 0.2, -1.55, 0.0, P["barrels"] - P["barrels"] // 2, P["crates"] - P["crates"] // 2,
                keep_out=[(cxw - bw / 2 + 0.2, cxw + bw / 2 - 0.2)])
        k.net((xm + 0.3, dy0 - 0.05, zd - 0.1), (xm + 0.3 + min(3.0, Ww * 0.4), dy0 - 0.05, zd - 0.15), 0.8, 6, out=(0, -0.03, 0))
    if P["banner"]:        # the big crimson skull banner between the block and the wing
        bx, by, bz = xm - 1.05, fy - 0.16, gh + sh - 0.35
        k.timber((bx - 0.85, by, bz), (bx + 0.85, by, bz), 0.1, BEAM, caps=True)
        k.face([(bx - 0.7, by, bz - 3.0), (bx, by, bz - 3.5), (bx + 0.7, by, bz - 3.0), (bx + 0.7, by, bz), (bx - 0.7, by, bz)], CLOTH["crimson"][0])
        for poly in ([(-0.36, -0.1), (-0.2, -0.3), (0.2, -0.3), (0.36, -0.1), (0.36, 0.3), (0.18, 0.5), (-0.18, 0.5), (-0.36, 0.3)],
                     [(-0.18, -0.55), (0.18, -0.55), (0.18, -0.3), (-0.18, -0.3)]):
            k.face([(bx + u, by - 0.012, bz - 1.5 + v) for u, v in poly], BONE)
        if not lod:
            for ex in (-0.16, 0.16):
                k.face([(bx + ex + du, by - 0.02, bz - 1.38 + dv) for du, dv in ((-0.09, -0.1), (0.09, -0.1), (0.09, 0.1), (-0.09, 0.1))], TIMBER)
            for a0, a1 in (((-0.5, -0.95), (0.5, -0.6)), ((-0.5, -0.6), (0.5, -0.95))):
                k.face([(bx + a0[0], by - 0.012, bz - 1.5 + a0[1] - 0.05), (bx + a1[0], by - 0.012, bz - 1.5 + a1[1] - 0.05),
                        (bx + a1[0], by - 0.012, bz - 1.5 + a1[1] + 0.05), (bx + a0[0], by - 0.012, bz - 1.5 + a0[1] + 0.05)], BONE)
    out = _finish(k, x, y, z, yaw, scale, group, (W, D), top, params=P, mirror=P["mirror"])
    out["door"] = out["doors"][0]
    out["deck_z"] = round(z + zd * scale, 3)
    if P["plants"]:
        _plant_out(out, P["lod"], group, seed, 8 if P["plants"] is True else int(P["plants"]))
    return out


# ------------------------------------------------------------------ crane
def _crane(k, height=7.0, reach=5.0, load="net"):
    """Treadwheel quay crane at the frame origin, jib towards -y."""
    lod = k.lod
    H = height
    for a0, a1 in (((-1.5, 0, 0.12), (1.5, 0, 0.12)), ((0, -1.3, 0.12), (0, 1.9, 0.12))):
        k.timber(a0, a1, 0.3, BEAM, caps=True)
    k.pole((0, 0, 0), (0, 0, H), 0.2, PILE)
    if not lod:
        for (sx, sy) in ((-1.4, 0), (1.4, 0), (0, 1.8)):
            k.timber((sx, sy, 0.2), (0, 0, H * 0.6), 0.16, BEAM)
    tip = V((0, -reach, H + 0.9))
    k.timber((0, 0.5, H * 0.33), tip, 0.24, BEAM, caps=True)
    k.rope((0, 0, H), tip, 0.1, 0.035, n=2)
    if not lod:
        k.timber((0, 0, H - 0.1), V((0, 0.5, H * 0.33)).lerp(tip, 0.55), 0.14, BEAM)
        # treadwheel behind the post
        cz, cy, R = 1.45, 1.25, 1.15
        for xx in (-0.45, 0.45):
            ring = [(xx, cy + R * math.cos(i / 10 * TAU), cz + R * math.sin(i / 10 * TAU)) for i in range(10)]
            k.tube(ring, 0.05, BEAM, 3, closed=True)
            for i in range(0, 10, 2):
                k.rod((xx, cy, cz), ring[i], 0.035, BEAM, 3)
        for i in range(10):
            k.rod((-0.45, cy + R * math.cos(i / 10 * TAU), cz + R * math.sin(i / 10 * TAU)),
                  (0.45, cy + R * math.cos(i / 10 * TAU), cz + R * math.sin(i / 10 * TAU)), 0.03, DECKS[1], 3)
        k.rod((-0.7, cy, cz), (0.7, cy, cz), 0.07, IRON, 5)
        for xx in (-0.65, 0.65):
            k.timber((xx, cy - 0.5, 0.15), (xx, cy, cz), 0.14, BEAM)
            k.timber((xx, cy + 0.5, 0.15), (xx, cy, cz), 0.14, BEAM)
        k.rod((0, cy, cz + R), (0, 0.05, H - 0.2), 0.02, ROPE, 3)
    zh = max(3.3, H * 0.5)
    k.rod(tip, (tip.x, tip.y, zh + 1.5), 0.022, ROPE, 3)
    if load:
        c = (tip.x, tip.y, zh)
        k.cyl(c, 0.35, 0.55, NETM, seg=6, r2=0.85, cap=False)
        k.cyl((c[0], c[1], zh + 0.55), 0.85, 0.95, NETM, seg=6, r2=0.08, cap=False)
        if not lod:
            k.crate((c[0] - 0.1, c[1], zh + 0.25), 0.7, 0.4)
            k.barrel((c[0] + 0.25, c[1] + 0.15, zh + 0.3), 0.26, 0.7)
    k.bracket_lantern((0, -0.2, 3.4), 0.7)
    k.anchor("hook", (tip.x, tip.y, zh + 1.5))
    k.rec_rect((0, 0.3), 3.0, 3.4, 0.0, H)
    return H + 1.2


def crane(x, y, z, yaw=0.0, scale=1.0, group=None, height=7.0, reach=5.0, load="net", seed=1, lod=0):
    """A treadwheel quay crane (height 5..10 to the post head, reach 3..7 of the jib towards the front) with a
    cargo net hanging at least 3.3 m up. Returns colliders, lanterns, anchors hook."""
    k = K(lod, seed)
    top = _crane(k, _clamp(height, 5, 10), _clamp(reach, 3, 7), load)
    out = _finish(k, x, y, z, yaw, scale, group, (3.0, 3.4), top, main=False, params=dict(height=height, reach=reach, load=load))
    out["collider"] = out["colliders"][0][:5]
    return out


# ------------------------------------------------------------------ warehouse
def warehouse(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """A long gabled shed: loading doors (one open, mascot size 3.2 x 3.4 clear), a hoist lucam with beam, rope
    and a crate in a sling, optional treadwheel crane at one end. See the module docstring."""
    seed = int(params.get("seed", 1))
    r = random.Random(seed * 4409 + 7)
    P = _take(params, dict(seed=seed, width=18.0, depth=9.0, eave=5.2, pitch=0.75, doors=None, open=None, loft=True, crane=None,
                           piles=0.0, foot=0.6, colors=None, roof_color=r.choice(["crimson", "wine", "rust", "slate"]),
                           wall_style="plank", trim=None, overhang=0.6, sag=0.24, patch=0.2, barrels=5, crates=5, mirror=False, lod=0),
              "warehouse")
    k = K(P["lod"], seed)
    lod, rnd = k.lod, k.rnd
    W, D, ev = _clamp(P["width"], 10.0, 24.0), _clamp(P["depth"], 7.0, 12.0), _clamp(P["eave"], 4.4, 6.0)
    cols = _colors(P, r, 1)
    mw, mroof = WALLS[cols[0]], ROOFS[P["roof_color"]]
    trim = TRIMS[P["trim"] or r.choice([c for c in ("teal", "bone", "rust", "ochre") if c != cols[0]])]
    nb = int(P["doors"] or max(1, round(W / 4.6)))
    bw = W / nb
    op = nb // 2 if P["open"] is None else int(_clamp(P["open"], 0, nb - 1))
    DW, DHH = 3.2, 3.4
    _base(k, -W / 2 - 0.3, W / 2 + 0.3, 0.0, D + 0.3, P["piles"], P["foot"])
    A, B, C, E = (-W / 2, 0), (W / 2, 0), (W / 2, D), (-W / 2, D)
    uo = bw * (op + 0.5)
    k.wall(A, B, 0, ev, mw, P["wall_style"], holes=[(uo - DW / 2, uo + DW / 2, 0, DHH)])
    k.wall(B, C, 0, ev, mw, P["wall_style"])
    k.wall(C, E, 0, ev, mw, "plank")
    k.wall(E, A, 0, ev, mw, P["wall_style"])
    k.door(A, B, uo, 0.0, DW, DHH, trim=trim)
    _frame(k, W, D, 0, ev)
    keep = []
    for j in range(nb):
        xc = -W / 2 + bw * (j + 0.5)
        keep.append((xc - DW / 2 - 0.3, xc + DW / 2 + 0.3))
        if not lod and j:
            k.timber((-W / 2 + bw * j, -0.03, 0), (-W / 2 + bw * j, -0.03, ev), 0.2, BEAM)
        if j != op:     # a shut sliding door on its rail
            nbd = 1 if lod else 7
            for bi in range(nbd):
                k.rect(xc - DW / 2 - 0.1 + (DW + 0.2) * bi / nbd, xc - DW / 2 - 0.1 + (DW + 0.2) * (bi + 1) / nbd, 0.06 - (0 if lod else rnd.uniform(0, 0.05)),
                       DHH + 0.1, -0.09, DECKS[rnd.randrange(3)] if (bi + j) % 5 else trim)
            if not lod:
                for zz in (0.35, DHH * 0.5, DHH - 0.2):
                    k.rect(xc - DW / 2 - 0.1, xc + DW / 2 + 0.1, zz, zz + 0.16, -0.11, TIMBER)
                k.timber((xc - DW / 2, -0.12, 0.4), (xc + DW / 2, -0.12, DHH - 0.15), 0.12, TIMBER)
                k.rod((xc - DW / 2 - 1.2, -0.13, DHH + 0.22), (xc + DW / 2 + 0.3, -0.13, DHH + 0.22), 0.035, IRON, 4)
        if j != op or not P["loft"]:
            k.window(A, B, bw * (j + 0.5), ev - 0.62, 1.1, 0.7, rnd.uniform(-3, 3), 0, False, trim)
    for j in range(2):
        k.window(B, C, D * (0.3 + 0.4 * j), ev * 0.55, 0.9, 1.2, rnd.uniform(-4, 4), 2, False, trim)
        k.window(E, A, D * (0.3 + 0.4 * j), ev * 0.55, 0.9, 1.2, rnd.uniform(-4, 4), 2, False, trim)
    for j in range(nb):
        k.window(C, E, bw * (j + 0.5), ev * 0.6, 1.0, 1.2, rnd.uniform(-4, 4), 0, False, trim)
    H = _roof(k, W, D, ev, "side", mroof, mw, dict(P, pitch=P["pitch"]))
    top = ev + H + 0.6
    xl = -W / 2 + uo
    if P["loft"]:       # the lucam over the open door, its hoist beam, rope and sling
        lw, lp, lz0, lz1 = 3.0, 1.15, ev - 0.9, ev + 1.5
        with k.push(pos=(xl, -lp, 0)):
            a_, b_, c_, e_ = (-lw / 2, 0), (lw / 2, 0), (lw / 2, lp + 0.2), (-lw / 2, lp + 0.2)
            k.wall(a_, b_, lz0, lz1, mw, "plank", ragged=0)
            k.wall(b_, c_, lz0, lz1, mw, "plank", ragged=0)
            k.wall(e_, a_, lz0, lz1, mw, "plank", ragged=0)
            k.face([(-lw / 2, lp + 0.2, lz0), (lw / 2, lp + 0.2, lz0), (lw / 2, 0, lz0), (-lw / 2, 0, lz0)], UNDER)
            k.rect(-0.8, 0.8, lz0 + 0.15, lz0 + 2.0, -0.04, trim)
            k.rect(-0.25, 0.25, lz0 + 1.2, lz0 + 1.7, -0.055, WINDOW)
            Hl = _roof(k, lw, 3.6, lz1, "gable", mroof, mw, dict(P, pitch=0.9, beak=0.3, sag=0.03, overhang=0.35), attic=False)
            zb = lz1 + Hl - 0.3
            if not lod:
                for sg in (-1, 1):
                    k.timber((sg * (lw / 2 - 0.15), 0.05, lz0), (sg * (lw / 2 - 0.15), lp, lz0 - 1.0), 0.18, BEAM)
                k.timber((0, 0.6, zb), (0, -1.9, zb), 0.24, BEAM, caps=True)
                k.cyl((0, -1.6, zb - 0.32), 0.14, 0.2, IRON, seg=6)
            zk = DHH + 0.35
            k.rod((0, -1.6, zb - 0.2), (0, -1.6, zk + 0.85), 0.022, ROPE, 3)
            k.crate((0, -1.6, zk), 0.85, 0.3)
            k.anchor("hook", (0, -1.6, zk + 0.85))
    if P["crane"]:
        sg = -1 if P["crane"] == "left" else 1
        with k.push(pos=(sg * (W / 2 + 2.6), 1.6, 0)):
            top = max(top, _crane(k, min(8.0, ev + 2.0), 4.5))
    for xx in (xl - DW / 2 - 0.6, xl + DW / 2 + 0.6):
        k.bracket_lantern((xx, -0.03, 3.35), 0.85)
    for xx in (-W / 2 + 0.3, W / 2 - 0.3):
        k.bracket_lantern((xx, -0.03, 3.6), 0.8)
    with k.push(pos=(0, D, 0), yaw=PI):
        k.bracket_lantern((0, -0.03, 3.4), 0.8)
    k.res["bulb_rows"].append([k.L((-W / 2 - 0.3, -P["overhang"] - 0.2, ev - 0.25)), k.L((W / 2 + 0.3, -P["overhang"] - 0.2, ev - 0.25))])
    if not lod:
        k.props(-W / 2 + 0.2, W / 2 - 0.2, -0.6, 0.0, P["barrels"], P["crates"], keep_out=keep)
    out = _finish(k, x, y, z, yaw, scale, group, (W, D), top, params=P, mirror=P["mirror"])
    out["door"] = out["doors"][0]
    out["bays"] = nb
    return out


# ------------------------------------------------------------------ lighthouse
def lighthouse(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """A harbour light: tapering 12-sided shaft in bands (striped limewash and crimson, plain white, or stone),
    lit slit windows spiralling up, a corbelled gallery with a rail, an 8-pane lamp room and a conical cap.
    (x, y, z) = the CENTRE of the base at ground level; the keeper's door faces the front. `height` 8..20 m is
    ground to the tip of the cap. Returns anchors beam [{pos, yaw}] (pass pos to nklight.lighthouse), gallery
    (z of the gallery floor), circle (cx, cy, r) for nk.collider_circle."""
    seed = int(params.get("seed", 1))
    P = _take(params, dict(seed=seed, height=14.0, style="striped", bands=None, base_r=None, taper=0.62, foot=1.0, shed=False,
                           door=True, roof_color="crimson", gallery=0.85, lamp_h=2.3, mirror=False, lod=0), "lighthouse")
    k = K(P["lod"], seed)
    lod, rnd = k.lod, k.rnd
    H = _clamp(P["height"], 8.0, 20.0)
    rb = P["base_r"] or 1.55 + 0.075 * H
    rt = rb * _clamp(P["taper"], 0.5, 0.8)
    lamp_h, cap_h = P["lamp_h"], 1.1 + 0.03 * H
    Hs = H - lamp_h - cap_h - 0.3
    seg = 8 if lod else 12
    nb = int(P["bands"] or max(3, round(Hs / 2.2)))
    mroof = ROOFS[P["roof_color"]]
    style = P["style"]

    def rad(zz):
        t = zz / Hs
        return _lerp(rb, rt, t) + 0.3 * (1 - t) ** 3

    def ring(zz, r=None, off=0.0):
        r = rad(zz) if r is None else r
        return [(r * math.cos((i + off) / seg * TAU), r * math.sin((i + off) / seg * TAU), zz) for i in range(seg)]
    if P["foot"] > 0.05:
        k.cyl((0, 0, -P["foot"]), rb + 0.9 + 0.3 * P["foot"], P["foot"], STONE, seg=10, r2=rb + 0.75, cap=True)
        k.cyl((0, 0, 0), rb + 0.72, 0.22, STONE_B, seg=10, r2=rb + 0.45, cap=True)
    for b in range(nb):
        z0, z1 = Hs * b / nb, Hs * (b + 1) / nb
        lo, hi = ring(z0), ring(z1)
        for i in range(seg):
            j = (i + 1) % seg
            if style == "striped":
                mat = LIME if b % 2 == 0 else mroof[0 if (i + b) % 3 else 2]
            elif style == "stone":
                mat = STONE if rnd.random() < 0.6 else STONE_B
            else:
                mat = LIME if rnd.random() < 0.8 else CANVAS[0]
            k.quad(lo[i], lo[j], hi[j], hi[i], mat)
        if not lod and b:
            k.cyl((0, 0, z0 - 0.07), rad(z0) + 0.07, 0.14, STONE_B if style != "stone" else STONE, seg=seg, cap=False)
        if b and not (b == nb - 1 and nb > 3):      # a slit window per band, climbing round the shaft
            a = -PI / 2 + b * 1.15
            zc = (z0 + z1) / 2
            rr = rad(zc) * math.cos(PI / seg) + 0.03
            tx, ty = -math.sin(a), math.cos(a)
            cx, cy = rr * math.cos(a), rr * math.sin(a)
            # the wall line runs so that its outside (right of travel) faces away from the axis
            k.window((cx + tx * 1.0, cy + ty * 1.0), (cx - tx * 1.0, cy - ty * 1.0), 1.0, zc, 0.5, 1.0, rnd.uniform(-2, 2), 0, True)
    if P["door"]:
        rr = rad(1.2) * math.cos(PI / seg) + 0.25
        k.box((0, -rr + 0.12, 0), (1.9, 0.5, 2.75), STONE_B if style != "stone" else LIME)
        k.rect(-0.62, 0.62, 0.05, 2.3, -rr - 0.14, DECKS[2])
        if not lod:
            k.rect(-0.2, 0.2, 1.45, 1.85, -rr - 0.155, WINDOW)
            k.box((0, -rr - 0.45, 0), (2.0, 0.7, 0.16), STONE)
        k.bracket_lantern((0, -rr - 0.14, 3.1), 0.6, size=0.9)
        k.anchor("keeper_door", (0, -rr - 0.5, 0))
    # gallery
    rg = rt + P["gallery"]
    k.cyl((0, 0, Hs - 0.55), rt + 0.05, 0.45, STONE_B if style != "stone" else STONE, seg=seg, r2=rg, cap=False)
    k.cyl((0, 0, Hs - 0.1), rg, 0.12, DECKS[0], seg=seg, cap=True)
    gp = [(rg - 0.08) * V((math.cos(i / seg * TAU), math.sin(i / seg * TAU), 0)) + V((0, 0, Hs)) for i in range(seg)]
    for q in gp:
        k.rod(q, q + V((0, 0, 1.0)), 0.035, IRON, 3 if lod else 4)
    k.tube([q + V((0, 0, 1.0)) for q in gp], 0.04, IRON, 3, closed=True)
    if not lod:
        k.tube([q + V((0, 0, 0.5)) for q in gp], 0.025, IRON, 3, closed=True)
    # lamp room
    rl = rt * 0.8
    z0, z1 = Hs + 0.55, Hs + lamp_h
    k.cyl((0, 0, Hs), rl + 0.06, 0.55, LIME if style != "stone" else STONE_B, seg=8, cap=False)
    for i in range(8):
        a0, a1 = (i + 0.06) / 8 * TAU, (i + 0.94) / 8 * TAU
        k.quad((rl * math.cos(a0), rl * math.sin(a0), z0), (rl * math.cos(a1), rl * math.sin(a1), z0),
               (rl * math.cos(a1), rl * math.sin(a1), z1), (rl * math.cos(a0), rl * math.sin(a0), z1), LAMPROOM)
        a = i / 8 * TAU
        k.rod(((rl + 0.03) * math.cos(a), (rl + 0.03) * math.sin(a), z0), ((rl + 0.03) * math.cos(a), (rl + 0.03) * math.sin(a), z1), 0.05, IRON, 4)
    if not lod:
        k.tube([((rl + 0.03) * math.cos(i / 8 * TAU), (rl + 0.03) * math.sin(i / 8 * TAU), (z0 + z1) / 2) for i in range(8)], 0.03, IRON, 3, closed=True)
    k.cyl((0, 0, z1 - 0.02), rl + 0.5, cap_h, mroof[0], seg=8, r2=0.0)
    k.cyl((0, 0, z1 - 0.1), rl + 0.55, 0.1, mroof[2], seg=8, cap=False)
    k.rod((0, 0, z1 + cap_h - 0.1), (0, 0, z1 + cap_h + 0.9), 0.03, IRON, 4)
    k.bulb((0, 0, z1 + cap_h + 0.1), 0.16, TIN)
    k.cyl((0, 0, (z0 + z1) / 2 - 0.22), 0.2, 0.44, LANTERN, seg=6, r2=0.2, cap=True, bottom=True)
    lens = (0, 0, (z0 + z1) / 2)
    k.res["lanterns"].append(lens)
    k.anchor("beam", dict(pos=lens, yaw=0.0, pitch=0.0))
    if P["shed"]:
        with k.push(pos=(rb + 1.2, -1.2, 0)):
            mw = WALLS["tar"]
            k.wall((-1.3, 0), (1.3, 0), 0, 2.5, mw)
            k.wall((1.3, 0), (1.3, 2.6), 0, 2.5, mw)
            k.wall((1.3, 2.6), (-1.3, 2.6), 0, 2.5, mw)
            k.wall((-1.3, 2.6), (-1.3, 0), 0, 2.5, mw)
            k.window((-1.3, 0), (1.3, 0), 1.3, 1.5, 0.7, 0.9, 3, 2)
            _roof(k, 2.6, 2.6, 2.5, "lean", mroof, mw, dict(overhang=0.3, sag=0.05, patch=0.2))
        k.rec_rect((rb + 1.2, 0.1), 2.6, 2.6, 0, 3.5)
    k.res["colliders"].insert(0, (0.0, 0.0, 2 * rb + 0.4, 2 * rb + 0.4, 0.0, -P["foot"], H))
    out = _finish(k, x, y, z, yaw, scale, group, (2 * rb, 2 * rb), H + 0.9, main=False, params=P, mirror=P["mirror"])
    out["collider"] = out["colliders"][0][:5]
    out["anchors"]["gallery"] = round(z + Hs * scale, 3)
    out["anchors"]["circle"] = (x, y, round((rb + 0.3) * scale, 3))
    out["beam"] = out["anchors"]["beam"][0]
    return out


# ------------------------------------------------------------------ watchtower
def watchtower(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """A timber lookout: four splayed legs X-braced in 3 m tiers, a railed platform `height` (6..14) up, a patched
    pyramid or sail roof on posts, a ladder, a lantern and a flag. (x, y, z) = the centre of the base.
    Returns anchors lookout (platform centre), flag (the pole tip)."""
    seed = int(params.get("seed", 1))
    P = _take(params, dict(seed=seed, height=9.0, top=3.2, splay=0.16, roof="pyramid", ladder="right", flag=True,
                           roof_color="crimson", barrel=True, mirror=False, lod=0), "watchtower")
    k = K(P["lod"], seed)
    lod = k.lod
    H, T = _clamp(P["height"], 6.0, 14.0), _clamp(P["top"], 2.6, 4.0)
    t = T / 2 - 0.25
    b = t + H * _clamp(P["splay"], 0.05, 0.3)
    C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    nt = max(2, round(H / 3.0))

    def leg(i, zz):
        f = zz / H
        return V((C[i][0] * _lerp(b, t, f), C[i][1] * _lerp(b, t, f), zz))
    for i in range(4):
        k.pole(leg(i, -0.4), leg(i, H), 0.16, PILE)
    if not lod:
        for j in range(nt):
            z0, z1 = H * j / nt + (0.3 if j == 0 else 0.0), H * (j + 1) / nt
            for i in range(4):
                i2 = (i + 1) % 4
                k.rod(leg(i, z0), leg(i2, z1 - 0.15), 0.055, BEAM, 4)
                k.rod(leg(i2, z0), leg(i, z1 - 0.15), 0.055, BEAM, 4)
                if j < nt - 1:
                    k.timber(leg(i, z1), leg(i2, z1), 0.14, BEAM)
    h2 = T / 2 + 0.35
    k.deck(-h2, h2, -h2, h2, H + 0.2, thick=0.2, board=0.5)
    lad = {"right": (1, 0), "left": (-1, 0), "back": (0, 1)}.get(P["ladder"], (1, 0))
    gap = [(lad[0] * h2, lad[1] * h2)]
    e = h2 - 0.1
    k.rail([(-e, -e, H + 0.2), (e, -e, H + 0.2), (e, e, H + 0.2), (-e, e, H + 0.2), (-e, -e, H + 0.2)], "rope", 1.0, 1.4, skip=gap, rad=0.75,
           collide=False, post_mat=BEAM)
    if P["ladder"] and not lod:
        a0 = V((lad[0] * (b + 1.1), lad[1] * (b + 1.1), 0))
        a1 = V((lad[0] * (h2 + 0.05), lad[1] * (h2 + 0.05), H + 1.1))
        side = V((-lad[1], lad[0], 0)) * 0.25
        for sg in (-1, 1):
            k.rod(a0 + side * sg, a1 + side * sg, 0.045, BEAM, 4)
        m = int((a1 - a0).length / 0.34)
        for j in range(1, m):
            q = a0.lerp(a1, j / m)
            k.rod(q - side, q + side, 0.026, BEAM, 3)
    zr = H + 0.2
    hr = 2.5
    top = zr + hr
    if P["roof"]:
        for i in range(4):
            k.timber((C[i][0] * (h2 - 0.15), C[i][1] * (h2 - 0.15), zr), (C[i][0] * (h2 - 0.15), C[i][1] * (h2 - 0.15), zr + hr), 0.13, BEAM)
        w = 2 * h2
        with k.push(pos=(0, -h2, 0)):
            if P["roof"] == "sail":
                k.slope((-h2 - 0.3, -0.4, zr + hr - 0.5), (h2 + 0.3, -0.4, zr + hr - 0.5), (h2 + 0.3, w + 0.3, zr + hr + 0.3), (-h2 - 0.3, w + 0.3, zr + hr + 0.3),
                        CANVAS, 3, 3, 0.3, dip=0.2, lift=0.0, ragged=0.2, patch=0.25, under=None)
                top = zr + hr + 0.4
            else:
                Hh = _roof(k, w, w, zr + hr, "hip", ROOFS[P["roof_color"]], WALLS["tar"], dict(overhang=0.45, sag=0.05, patch=0.22, pitch=0.85))
                top = zr + hr + Hh
        k.lantern((0, 0, zr + hr - 0.05), 1.0, hang=0.35)
    if P["barrel"] and not lod:
        k.barrel((-h2 + 0.6, h2 - 0.6, zr), 0.3, 0.8)
    tip = (0, 0, top + 2.6)
    if P["flag"]:
        k.rod((0, 0, top - 0.3), tip, 0.04, BEAM, 4)
        nfl = 1 if lod else 4
        fl, fh = 1.7, 1.0
        for i in range(nfl):
            u0, u1 = i / nfl, (i + 1) / nfl
            y0, y1 = 0.14 * math.sin(u0 * 5.0), 0.14 * math.sin(u1 * 5.0)
            k.face([(u0 * fl, y0, tip[2] - 0.1 - fh + 0.15 * u0), (u1 * fl, y1, tip[2] - 0.1 - fh + 0.15 * u1 + (0.25 if i == nfl - 1 else 0)),
                    (u1 * fl, y1, tip[2] - 0.1 - 0.1 * u1 - (0.25 if i == nfl - 1 else 0)), (u0 * fl, y0, tip[2] - 0.1)], FLAGM)
        if not lod:
            k.face([(0.55, -0.03, tip[2] - 0.75), (0.95, -0.03, tip[2] - 0.75), (0.95, -0.03, tip[2] - 0.4), (0.55, -0.03, tip[2] - 0.4)], BONE)
            k.face([(0.55, 0.12, tip[2] - 0.75), (0.95, 0.12, tip[2] - 0.75), (0.95, 0.12, tip[2] - 0.4), (0.55, 0.12, tip[2] - 0.4)], BONE)
    k.anchor("lookout", (0, 0, zr))
    k.anchor("flag", tip)
    k.res["colliders"].insert(0, (0.0, 0.0, 2 * b + 0.4, 2 * b + 0.4, 0.0, -0.4, top))
    out = _finish(k, x, y, z, yaw, scale, group, (2 * b, 2 * b), top + (2.6 if P["flag"] else 0), main=False, params=P, mirror=P["mirror"])
    out["collider"] = out["colliders"][0][:5]
    return out


# ------------------------------------------------------------------ net loft, boat shed
def _shed(kind, x, y, z, yaw, scale, group, params):
    seed = int(params.get("seed", 1))
    r = random.Random(seed * 3271 + 17)
    loft = kind == "net_loft"
    P = _take(params, dict(seed=seed, width=7.5 if loft else 6.0, depth=6.5 if loft else 8.0, clear=3.5, loft=loft, loft_h=2.6,
                           roof=None, piles=1.5, foot=0.5, colors=None, roof_color=r.choice(["crimson", "wine", "rust", "slate"]),
                           wall_style=r.choice(["plank", "clap", "shingle"]), trim=None, boat=True, nets=3 if loft else 1,
                           slip=0.0 if loft else 5.0, slip_drop=None, barrels=2, crates=2, overhang=0.6, sag=0.2, patch=0.2,
                           beak=0.4, pitch=None, ridge_shift=0.0, crook=4.0, party=(False, False), mirror=False, lod=0), kind)
    k = K(P["lod"], seed)
    lod, rnd = k.lod, k.rnd
    W, D, cl = _clamp(P["width"], 4.6, 10.0), _clamp(P["depth"], 5.0, 10.0), _clamp(P["clear"], 3.3, 4.2)
    cols = _colors(P, r, 2)
    mw, mroof = WALLS[cols[0]], ROOFS[P["roof_color"]]
    trim = TRIMS[P["trim"] or r.choice([c for c in ("teal", "bone", "rust", "ochre") if c != cols[0]])]
    roof = P["roof"] or ("gable" if not P["loft"] else r.choice(["gable", "side", "hip"]))
    _base(k, -W / 2 - 0.3, W / 2 + 0.3, 0.0, D + 0.3, P["piles"], P["foot"])
    k.rec_walk([(-W / 2 + 0.3, 0, 0), (W / 2 - 0.3, 0, 0), (W / 2 - 0.3, D - 0.3, 0), (-W / 2 + 0.3, D - 0.3, 0)])
    nbay = max(1, int(W / 3.7))
    xs = [-W / 2 + 0.13 + (W - 0.26) * i / nbay for i in range(nbay + 1)]
    ny = 2 if D < 6.5 else 3
    ys = [0.13 + (D - 0.26) * j / (ny - 1) for j in range(ny)]
    for j, yy in enumerate(ys):
        for i, xx in enumerate(xs):
            if 0 < i < nbay and 0 < j:
                continue
            k.timber((xx, yy, 0), (xx, yy, cl), 0.26, BEAM)
            if not lod and j == 0:
                for sg in (-1, 1):
                    if -W / 2 < xx + sg * 0.8 < W / 2:
                        k.timber((xx, yy, cl - 0.95), (xx + sg * 0.8, yy, cl - 0.12), 0.14, BEAM)
    A, B, C, E = (-W / 2, 0), (W / 2, 0), (W / 2, D), (-W / 2, D)
    k.wall(C, E, 0, cl, mw, "plank")
    k.window(C, E, W * 0.5, 2.2, 0.9, 1.2, rnd.uniform(-4, 4), 2, False, trim)
    for sg, (a, b) in ((1, (B, C)), (-1, (E, A))):
        if P["loft"]:           # open sides: a low plank dado and X-bracing
            k.wall(a, b, 0, 1.15, mw, "plank", ragged=0.0)
            if not lod:
                for j in range(ny - 1):
                    k.rod((sg * W / 2, ys[j], 1.15), (sg * W / 2, ys[j + 1], cl - 0.2), 0.05, BEAM, 4)
                    k.rod((sg * W / 2, ys[j + 1], 1.15), (sg * W / 2, ys[j], cl - 0.2), 0.05, BEAM, 4)
        else:
            k.wall(a, b, 0, cl, mw, P["wall_style"])
            k.window(a, b, D * 0.55, 2.2, 0.9, 1.2, rnd.uniform(-4, 4), 2, False, trim)
    if not lod:
        k.timber((-W / 2 - 0.15, 0.0, cl - 0.12), (W / 2 + 0.15, 0.0, cl - 0.12), 0.26, BEAM, caps=True)
        k.timber((-W / 2, D, cl - 0.12), (W / 2, D, cl - 0.12), 0.22, BEAM)
        for sg in (-1, 1):
            k.timber((sg * W / 2, 0, cl - 0.12), (sg * W / 2, D, cl - 0.12), 0.22, BEAM)
        mj = max(2, round(W / 1.3))
        for j in range(1, mj):
            k.timber((-W / 2 + W * j / mj, 0.1, cl - 0.02), (-W / 2 + W * j / mj, D - 0.1, cl - 0.02), 0.16, BEAM)
    zt = cl
    if P["loft"]:
        lh = P["loft_h"]
        w2, d2 = W + 0.4, D + 0.5
        with k.push(pos=(0, -0.45, cl), yaw=math.radians(rnd.uniform(-2, 2)), rot=(math.radians(rnd.uniform(-1.2, 1.2)), math.radians(rnd.uniform(-1.2, 1.2)), 0)):
            mw2 = WALLS[cols[1]]
            a2, b2, c2, e2 = (-w2 / 2, 0), (w2 / 2, 0), (w2 / 2, d2), (-w2 / 2, d2)
            for a, b in ((a2, b2), (b2, c2), (c2, e2), (e2, a2)):
                k.wall(a, b, -0.1, lh, mw2, P["wall_style"])
            k.face([(-w2 / 2, d2, 0.0), (w2 / 2, d2, 0.0), (w2 / 2, 0, 0.0), (-w2 / 2, 0, 0.0)], UNDER)
            _frame(k, w2, d2, -0.1, lh, mid=2.0)
            m = max(2, int(w2 / 1.8))
            for j in range(m):
                k.window(a2, b2, w2 * (j + 0.5) / m, lh * 0.52, 0.9, 1.3, rnd.uniform(-1, 1) * P["crook"], 2 if rnd.random() < 0.6 else 1, True, trim)
            for a, b, L in ((b2, c2, d2), (c2, e2, w2), (e2, a2, d2)):
                k.window(a, b, L * 0.5, lh * 0.52, 0.85, 1.2, rnd.uniform(-1, 1) * P["crook"], 2, False, trim)
            Hr = _roof(k, w2, d2, lh, roof, mroof, mw2, P, P["party"])
            if not lod:
                k.timber((0, 0.3, lh + Hr * 0.5), (0, -1.5, lh + Hr * 0.5), 0.18, BEAM, caps=True)     # net hoist
                k.rod((0, -1.3, lh + Hr * 0.5), (0, -1.3, lh - 0.6), 0.02, ROPE, 3)
        top = cl + lh + Hr + 0.6
    else:
        Hr = _roof(k, W, D, cl, roof, mroof, mw, P, P["party"])
        top = cl + Hr + 0.6
        k.face([(-W / 2, D, cl), (W / 2, D, cl), (W / 2, D, cl - 0.001), (-W / 2, D, cl - 0.001)], UNDER)
    # interior and dressing
    k.lantern((0.0, D * 0.45, zt - 0.14), 1.0, hang=max(0.1, zt - 0.14 - 3.25))
    k.bracket_lantern((xs[0] + 0.0, -0.13, 3.15), 0.7)
    boat = None
    if P["boat"]:
        bx = 0.0 if nbay == 1 else (xs[0] + xs[1]) / 2
        boat = (bx, D * 0.5 - 0.3, 0.62)
        if not lod:
            for yy in (boat[1] - 1.1, boat[1] + 1.1):
                k.timber((bx - 0.9, yy, 0.12), (bx + 0.9, yy, 0.12), 0.22, BEAM, caps=True)
                for sg in (-1, 1):
                    k.timber((bx + sg * 0.75, yy, 0.2), (bx + sg * 0.55, yy, 0.55), 0.12, BEAM)
        k.anchor("boat", boat)
        k.rec_rect((bx, boat[1]), 1.9, 5.0, 0.0, 1.4, key="props")
    if not lod:
        nn = int(P["nets"])
        if nn >= 1:
            k.net((xs[-1] - 0.1, 0.25, cl - 0.3), (xs[-1] - 0.1, D * 0.6, cl - 0.35), 1.9 if P["loft"] else 1.5, out=(-0.05, 0, 0))
        if nn >= 2:
            k.net((xs[0] + 0.5, D - 0.12, cl - 0.3), (xs[0] + 0.5 + W * 0.45, D - 0.12, cl - 0.4), 1.8, out=(0, -0.05, 0))
        if nn >= 3:
            k.net((xs[0] + 0.2, -0.16, cl - 0.25), (xs[0] + 0.2 + min(3.0, W * 0.4), -0.16, cl - 0.3), 0.75, 5, out=(0, -0.03, 0))
        k.props(W * 0.05, W / 2 - 0.5, D - 0.9, 0.0, P["barrels"], P["crates"])
        for j in range(2):      # oars leaning in the back corner
            k.rod((-W / 2 + 0.5 + 0.25 * j, D - 0.5, 0), (-W / 2 + 0.3 + 0.2 * j, D - 0.15, 3.0), 0.035, PALE, 4)
    sl = P["slip"]
    if sl > 0.5:
        drop = P["slip_drop"] if P["slip_drop"] is not None else (P["piles"] if P["piles"] > 0.05 else 1.0)
        bx = boat[0] if boat else 0.0
        for sg in (-1, 1):
            k.timber((bx + sg * 0.75, 0.2, 0.06), (bx + sg * 0.75, -sl, -drop), 0.2, BEAM, caps=True)
        if not lod:
            for j in range(1, int(sl / 1.2) + 1):
                f = j / (int(sl / 1.2) + 1)
                k.timber((bx - 1.0, 0.2 - (sl + 0.2) * f, 0.0 - (drop + 0.06) * f), (bx + 1.0, 0.2 - (sl + 0.2) * f, 0.0 - (drop + 0.06) * f), 0.14, BEAM)
            k.pole((bx - 0.75, -sl * 0.55, -drop - 0.4), (bx - 0.75, -sl * 0.55, -drop * 0.5), 0.12, PILE)
            k.pole((bx + 0.75, -sl * 0.55, -drop - 0.4), (bx + 0.75, -sl * 0.55, -drop * 0.5), 0.12, PILE)
    cw = (xs[1] - xs[0]) - 0.3
    k.res["doors"].append(dict(pos=(0.0 if nbay % 2 else (xs[nbay // 2] + xs[nbay // 2 + 1]) / 2, 0, 0), inside=(0, D * 0.5, 0), yaw=0.0,
                               width=cw, height=cl - 0.3))
    k.res["bulb_rows"].append([k.L((-W / 2 - 0.2, -0.3 - (0.45 if P["loft"] else 0), cl - 0.15)), k.L((W / 2 + 0.2, -0.3 - (0.45 if P["loft"] else 0), cl - 0.15))])
    out = _finish(k, x, y, z, yaw, scale, group, (W, D), top, params=P, mirror=P["mirror"])
    out["door"] = out["doors"][0]
    out["colors"] = cols
    if boat:        # the rowboat comes from the ship kit (its own geometry, same group)
        try:
            import asset_ship
            bp = out["anchors"]["boat"][0]
            bi = asset_ship.rowboat(bp[0], bp[1], bp[2], yaw=yaw, scale=scale, group=group, length=min(4.6, D - 2.2), lantern=False,
                                    seed=seed, lod=min(1, lod))
            out["tris"] += bi["tris"]
            out["boat_tris"] = bi["tris"]
        except Exception as e:  # noqa: BLE001
            print("asset_shanty: no rowboat", e)
    return out


def net_loft(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """An open post-and-beam ground floor (clear height `clear`, bays >= 3.3 m) hung with nets, a rowboat on a
    cradle, under a closed, lit, jettied loft. Returns walk (the open floor), doors (the open front bay)."""
    return _shed("net_loft", x, y, z, yaw, scale, group, params)


def boat_shed(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """An open-fronted gabled shed with a rowboat on a cradle and `slip` metres of slip rails down to the water."""
    return _shed("boat_shed", x, y, z, yaw, scale, group, params)


# ------------------------------------------------------------------ compositions
KINDS = {}


def _merge(items, extra=None):
    out = dict(items=items, tris=sum(i["tris"] for i in items))
    for key in ("colliders", "props", "doors", "walk", "lanterns", "bulb_rows", "signs"):
        out[key] = [v for i in items for v in i.get(key, [])]
    out["anchors"] = {}
    for i in items:
        for name, vals in i.get("anchors", {}).items():
            if isinstance(vals, list):
                out["anchors"].setdefault(name, []).extend(vals)
    xs = [c[0] for i in items for c in i.get("corners", [])] + [i["bounds"][j][0] for i in items if "bounds" in i for j in (0, 1)]
    ys = [c[1] for i in items for c in i.get("corners", [])] + [i["bounds"][j][1] for i in items if "bounds" in i for j in (0, 1)]
    if xs:
        out["footprint"] = (round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3))
        out["bounds2d"] = ((min(xs), min(ys)), (max(xs), max(ys)))
    out["top"] = max((i.get("top", 0.0) for i in items), default=0.0)
    if extra:
        out.update(extra)
    return out


def row(points, seed=1, ground=None, water_z=None, side="left", mix=None, gap=(0.5, 1.6), storeys=(1, 4), width=(5.5, 9.5),
        depth=(5.5, 8.5), count=None, z=0.0, clear=1.0, max_piles=6.0, festoons=True, lod=0, group=None, **common):
    """A varied waterfront frontage along the 2D polyline `points`: the buildings' fronts stand ON the line.

    side     "left" | "right": they stand on that side of the line as walked from points[0], facing it.
    ground   (x, y) -> z of the ground OR the bed under water (e.g. nk.ground). The floor of each building is the
             ground at the middle of its front, or water_z + clear where that is under water; piles reach down to
             the lowest ground under its four corners (capped at max_piles), and where the drop is under 0.45 m it
             stands on a stone foot instead. None = flat at z with the default 2 m piles.
    mix      weights of what gets built, e.g. {"shanty": 1, "net_loft": 0.15, "boat_shed": 0.15, "warehouse": 0.1,
             "tavern": 0.05} (default: shanties only). Big kinds are only used where the line has room.
    gap      (lo, hi) party gap between neighbours in metres (alleys, with a festoon strung across each).
    storeys  (lo, hi) for shanties: heights ALTERNATE low / high along the row.
    No two neighbours share a wall colour, a roof kind or a roof colour. `common` is forced on every shanty.
    Returns the merged lists (colliders, props, doors, walk, lanterns, bulb_rows, signs, tris) + items [dicts]."""
    rng = random.Random(seed * 1009 + 3)
    mix = dict(mix or {"shanty": 1.0})
    gfun = ground or (lambda _x, _y: z)
    sizes = {"shanty": width, "net_loft": (6.5, 8.5), "boat_shed": (5.5, 7.0), "warehouse": (12.0, 17.0), "tavern": (13.0, 17.0)}
    roofs = ["gable", "gable", "side", "lean", "hip", "sail", "lean_back", "side"]
    items, plan = [], []
    prev = dict(color=None, roof=None, rc=None, hi=rng.random() < 0.5, kind=None)
    for si in range(len(points) - 1):
        a, b = V((*points[si][:2], 0)), V((*points[si + 1][:2], 0))
        L = (b - a).length
        if L < 5.0:
            continue
        t = (b - a) / L
        s = rng.uniform(0.0, 0.4)
        while L - s >= 5.0:
            if count is not None and len(plan) >= count:
                break
            kinds = [kk for kk in mix if sizes[kk][0] <= L - s and not (kk == prev["kind"] and kk != "shanty")]
            if not kinds:
                kinds = ["shanty"]
            kind = rng.choices(kinds, [mix.get(kk, 1.0) for kk in kinds])[0]
            lo, hi = sizes[kind]
            w = min(rng.uniform(lo, hi), L - s)
            if L - s - w < 5.0 + gap[0]:        # do not leave a sliver: stretch by adding width (bays are recounted)
                w = min(hi + 2.0, L - s) if L - s <= hi + 2.0 else w
            p = dict(seed=rng.randrange(1 << 20), width=round(w, 2), lod=lod)
            color = rng.choice([c for c in WALL_NAMES if c != prev["color"]])
            rc = rng.choice([c for c in ("crimson", "crimson", "wine", "rust", "slate") if c != prev["rc"]] or ["crimson"])
            if kind == "shanty":
                high = not prev["hi"] if rng.random() < 0.85 else prev["hi"]
                mid = (storeys[0] + storeys[1]) // 2
                st = rng.randint(max(mid + 1, storeys[0]), storeys[1]) if high else rng.randint(storeys[0], max(storeys[0], mid))
                roof = rng.choice([q for q in roofs if q != prev["roof"]])
                upper = [rng.choice(WALL_NAMES) for _ in range(st - 1)]
                p.update(depth=round(rng.uniform(*depth), 2), storeys=st, roof=roof, roof_color=rc, colors=[color] + upper)
                p.update(common)
                prev.update(hi=high, roof=p["roof"])
            else:
                p.update(colors=[color, rng.choice(WALL_NAMES), rng.choice(WALL_NAMES)], roof_color=rc)
                if kind in ("net_loft", "boat_shed"):
                    p["depth"] = round(rng.uniform(6.0, 8.0), 2)
                prev.update(hi=kind in ("tavern", "warehouse"), roof=None)
            prev.update(color=color, rc=rc, kind=kind)
            plan.append((kind, a, t, s, w, p))
            s += w + rng.uniform(*gap)
    for kind, a, t, s, w, p in plan:
        c = a + t * (s + w / 2)
        f = V((t.y, -t.x, 0)) if side == "left" else V((-t.y, t.x, 0))
        yaw = math.atan2(f.x, -f.y)
        D = p.get("depth", 9.0 if kind == "warehouse" else 11.0 if kind == "tavern" else 7.0)
        back = -f * D
        half = t * (w / 2)
        zf = gfun(c.x, c.y)
        if water_z is not None and zf < water_z + 0.3:
            zf = water_z + clear
        if ground is not None:
            low = min(gfun(q.x, q.y) for q in (c - half, c + half, c - half + back, c + half + back, c + back))
            drop = zf - low
            if drop > 0.45:
                p["piles"] = round(min(max_piles, drop + 0.15), 2)
            else:
                p["piles"] = 0.0
                p["foot"] = round(max(0.4, drop + 0.4), 2)
        it = KINDS[kind](c.x, c.y, zf, yaw, 1.0, group, **p)
        it["kind"] = kind
        items.append(it)
    out = _merge(items)
    if festoons:
        for i0, i1 in zip(items, items[1:]):
            c0, c1 = i0["corners"], i1["corners"]
            p0, p1 = (c0[1] if side == "left" else c0[0]), (c1[0] if side == "left" else c1[1])
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 6.0:
                z0 = i0["doors"][0]["pos"][2] + 3.9 if i0["doors"] else i0["top"] - 3
                z1 = i1["doors"][0]["pos"][2] + 3.9 if i1["doors"] else i1["top"] - 3
                out["bulb_rows"].append([(p0[0], p0[1], round(z0, 3)), (p1[0], p1[1], round(z1, 3))])
    return out


def cluster(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """A hillside stack, dense like the Lagoon sheet: a quay boardwalk on piles along the front, a zigzag of 3 m
    trestle flights climbing `rise` metres into the hill (each flight one strip further back), and five or more
    shanties on staggered levels: a quay-level house beside the stair foot, a stilt house facing every landing,
    one at the top, and (stairs >= 2) a second route on the upper level: a pad off the second landing, a rope
    bridge over the first flight, and a pad in front of a house stacked on the roof of the first one.

    (x, y, z) = the middle of the FRONT (low, water) edge at the level of the quay boardwalk; the stack climbs
    back (away from the facing direction) to z + rise at the back edge `depth` metres in. scale must stay 1.0.
    width 18..40 (26)  depth 12..24 (14.5)  rise 6..18 (13)  flights 2..4 (auto: one per ~4.3 m)  walk 3.0
    ground   (x, y) -> z of the rock the legs stand on (WORLD); default: a plane from z - bed at the front edge up
             to z + rise at the back.   bed 1.5: depth of the water bed under the quay boardwalk
    density  0..1.5 (1): share of the house sites that get built (in order: first landing, last landing, quay,
             top, stacked, others)      houses: hard cap on that number
    stairs   1 = the zigzag only; 2 = + the upper route (pads, rope bridge, stacked house)
    storeys (lo, hi) = (1, 2)   front bool: build the quay boardwalk   lanterns: spacing on the boardwalks (5)
    budget (lo, hi) triangles per house (1500, 2600)   half_timber: forced on every house when given
    plants   None = pot plants, climbers and a palm when asset_garden is importable; False = none
    first -1 | 1: the first flight runs to the right (+1) or left (-1) seen from the front
    openings [(x, y)] WORLD: extra gaps in the quay boardwalk's rails (doors of a row() standing along it)
    keep_clear, clear_w: walks no stair or boardwalk post may stand on (see boardwalk()); house piles are not moved
    Returns the merged lists + items; anchors entry [(x, y, z)] (where the stair leaves the quay boardwalk),
    exit [(x, y, z)] (top landing at the back edge), landings [(x, y, z)] (every landing and pad); stairs
    [{kind, vertices, width, slope}] (the zigzag's polyline and the bridge); houses (count)."""
    seed = int(params.get("seed", 1))
    r = random.Random(seed * 5081 + 9)
    P = _take(params, dict(seed=seed, width=26.0, depth=14.5, rise=13.0, flights=None, walk=WALK_W, ground=None, bed=1.5, houses=None,
                           storeys=(1, 2), front=True, lanterns=5.0, first=1, slope=0.6, rail="rope", lod=0, density=1.0, stairs=2,
                           plants=None, budget=(1500, 2600), half_timber=None, openings=(), keep_clear=None,
                           clear_w=3.2), "cluster")
    kc = dict(keep_clear=P["keep_clear"], clear_w=P["clear_w"])
    W, D, rise, wk = P["width"], P["depth"], P["rise"], P["walk"]
    lod = P["lod"]
    nfl = int(P["flights"] or _clamp(round(rise / 4.3), 2, 4))
    ex, ey = V((math.cos(yaw), math.sin(yaw), 0)), V((-math.sin(yaw), math.cos(yaw), 0))
    O = V((x, y, z))

    def T(lx, ly, lz=0.0):
        q = O + ex * lx + ey * ly
        return (q.x, q.y, z + lz)
    if P["ground"]:
        g = P["ground"]
    else:
        def g(wx, wy):
            ly = (V((wx, wy, 0)) - V((x, y, 0))).dot(ey)
            return z - P["bed"] + (rise + P["bed"]) * _clamp((ly - wk) / max(1.0, D - wk - 2.0), 0.0, 1.0)
    hw = wk / 2
    pitch = wk + 0.3
    dz = rise / nfl
    run = dz / P["slope"]
    xs = run / 2
    first = 1 if P["first"] >= 0 else -1
    items = []
    # the zigzag: vertex k of the stair polyline, in local coordinates
    verts = [(-first * (xs + hw), wk, 0.0), (-first * (xs + hw), wk + pitch - hw, 0.0)]
    sg = first
    for i in range(nfl):
        yk = wk + pitch * (i + 1) - hw
        verts.append((sg * (xs + hw), yk, dz * (i + 1)))
        if i < nfl - 1:
            verts.append((sg * (xs + hw), yk + pitch, dz * (i + 1)))
            sg = -sg
    y_end = max(D, verts[-1][1] + hw + 1.0)
    verts.append((verts[-1][0], y_end, rise))
    entry = T(verts[0][0], verts[0][1], 0.0)
    # ---- house sites. side[i]: the side on which flight i ends (landing i + 1, or the top)
    side = [first * (-1) ** i for i in range(nfl)]
    avail = W / 2 - (xs + wk) - 0.15
    hdep = _clamp(avail - 0.2, 4.5, 8.0)
    z2 = 2 * dz
    link = P["stairs"] >= 2 and nfl >= 3 and 3.9 <= dz <= 5.2 and avail >= 4.7
    sites, landings = [], []
    for i in range(nfl - 1):
        landings.append(T(side[i] * (xs + hw), wk + pitch * (i + 1) - hw + pitch / 2, dz * (i + 1)))
    landings.append(T(side[-1] * (xs + hw), (pitch * nfl + y_end) / 2, rise))

    def site(key, sg_, y0, wid, zk, **kw):
        for o in sites:
            if o["sg"] == sg_ and o["kind"] == "landing" and not (y0 + wid < o["y0"] - 0.05 or y0 > o["y0"] + o["wid"] + 0.05) \
                    and kw.get("on") != o["key"]:
                return False
        sites.append(dict(key=key, sg=sg_, y0=y0, wid=wid, zk=zk, kind="landing", kw=kw))
        return True
    if avail >= 4.7:
        for i in range(nfl - 1):
            y_lo, y_hi = pitch * (i + 1), pitch * (i + 2) + wk
            if i == nfl - 2 and i > 0:      # the last landing's house stands at the back, the others at the front
                wid = min(5.0, y_hi - y_lo - 0.2)
                site("last", side[i], y_hi - wid, wid, dz * (i + 1))
            else:
                wid = min(5.5, y_hi - y_lo - 0.2)
                site("A" if i == 0 else f"L{i}", side[i], y_lo + 0.1, wid, dz * (i + 1))
        if y_end - pitch * nfl >= 4.4:
            site("top", side[-1], y_end - 0.1 - 4.7, 4.7, rise, storeys=1)
        if link:
            site("E", side[0], pitch + 0.25, 4.8, z2, on="A", piles=0.3, storeys=r.randint(1, 2))
    # the quay-level house beside the stair foot (on the side away from the first landing)
    back = min([o["y0"] for o in sites if o["sg"] == -first and o["kind"] == "landing"] or [D]) - 0.25
    qd = min(6.5, back - (wk + 0.17))
    if avail >= 4.9 and qd >= 4.4:
        sites.append(dict(key="quay", sg=-first, y0=wk + 0.17, wid=min(8.5, avail - 0.3), zk=0.0, kind="quay", kw=dict(depth=max(4.5, qd))))
    order = ["A", "last", "quay", "top", "E"]
    sites.sort(key=lambda o: order.index(o["key"]) if o["key"] in order else 9)
    nh = int(round(len(sites) * _clamp(P["density"], 0.0, 1.5) + 1e-6))
    if P["houses"] is not None:
        nh = min(nh, int(P["houses"]))
    sites = sites[:max(0, min(nh, len(sites)))]
    keys = {o["key"] for o in sites}
    link = link and "E" in keys and "A" in keys
    if "E" in keys and not link:
        sites = [o for o in sites if o["key"] != "E"]
    wcols = list(WALL_NAMES)
    r.shuffle(wcols)
    st_open, fw_open, pad_open = [], [entry[:2]] + [tuple(q[:2]) for q in P["openings"]], {}
    plants = P["plants"] if P["plants"] is not None else (_garden() is not None)
    for n_, o in enumerate(sites):
        kw = dict(o["kw"])
        kw.pop("on", None)
        sg_, zk, wid = o["sg"], o["zk"], o["wid"]
        col = wcols[n_ % len(wcols)]
        st = kw.pop("storeys", None) or r.randint(P["storeys"][0], P["storeys"][1])
        hp = dict(seed=r.randrange(1 << 20), width=round(wid, 2), storeys=st, stair=None, lod=lod, awning=None, barrels=1, crates=1,
                  roof=r.choice(["gable", "gable", "side", "side", "hip", "lean_back"]), roof_color=r.choice(["crimson", "crimson", "wine", "rust"]),
                  colors=[col] + [r.choice(WALL_NAMES) for _ in range(st - 1)], budget=P["budget"], ladder=False,
                  plants=1 if plants else 0)
        if P["half_timber"] is not None:
            hp["half_timber"] = P["half_timber"]
        if o["kind"] == "quay":
            cx_ = sg_ * (xs + wk + 0.3 + wid / 2)
            pos, hyaw, dep = T(cx_, o["y0"], 0.0), yaw, kw.pop("depth")
            cs = [T(cx_ + a_ * wid / 2, o["y0"] + b_) for a_ in (-1, 1) for b_ in (0.0, dep)]
            hp.update(awning=r.choice(["crimson", "sail", "stripe"]), barrels=2, nets=1)
            fw_open.append(T(cx_, wk)[:2])
        else:
            yc = o["y0"] + wid / 2
            fx = sg_ * (xs + wk + 0.17)
            dep = hdep - (0.7 if o["key"] == "E" else 0.0)
            pos, hyaw = T(fx, yc, zk), yaw + (-PI / 2 if sg_ > 0 else PI / 2)
            cs = [T(fx + sg_ * a_, yc + b_ * wid / 2) for a_ in (0.0, dep) for b_ in (-1, 1)]
            if o["key"] == "E":
                pad_open["E"] = T(sg_ * (xs + wk), yc)[:2]
            else:
                st_open.append(T(sg_ * (xs + wk), yc)[:2])
            if o["key"] == "A" and link:        # a flat-topped ground floor: the stacked house stands on it
                hp.update(storeys=1, ground_h=round(dz, 3), roof="flat", chimney=None, dormers=0, colors=[col], half_timber=False)
        low = min(g(q[0], q[1]) for q in cs)
        hp["depth"] = round(dep, 2)
        hp["piles"] = kw.pop("piles", round(max(0.6, zk + z - low + 0.2), 2))
        hp.update(kw)
        it = shanty(pos[0], pos[1], pos[2], hyaw, 1.0, group, **hp)
        it["kind"], it["site"] = "shanty", o["key"]
        items.append(it)
    # ---- the upper route: pad off the second landing, rope bridge over the first flight, pad at the stacked house
    runs = []
    if link:
        sA = side[0]
        yb = pitch + hw
        pa, qa = T(-sA * xs, yb, z2), T(sA * xs, yb, z2)
        st_open.append(T(-sA * (xs + hw), 2 * pitch)[:2])
        pad = boardwalk([T(-sA * (xs + hw), pitch, z2), T(-sA * (xs + hw), 2 * pitch + 0.02, z2)], wk, piles_to=g, rail=P["rail"],
                        lanterns=2.6, ends=(True, False), openings=[pa[:2]], seed=seed + 61, lod=lod, group=group, **kc)
        pad["kind"] = "boardwalk"
        qlen = 4.9
        pad2 = boardwalk([T(sA * (xs + hw), pitch, z2), T(sA * (xs + hw), pitch + qlen, z2)], wk, piles_to=None, rail=P["rail"],
                         lanterns=3.5, ends=(True, True), openings=[qa[:2], pad_open["E"]], seed=seed + 62, lod=lod, group=group)
        pad2["kind"] = "boardwalk"
        br = rope_bridge(pa, qa, wk, sag=0.4, portals=not lod, lanterns=True, ground=z + z2 - 0.2, seed=seed + 63, lod=lod, group=group)
        br["kind"] = "rope_bridge"
        ks = K(lod, seed)
        for yy in (pitch + 0.12, pitch + qlen - 0.12):       # the second pad hangs off the stacked house on beams and knee braces
            ks.timber((sA * (xs - 0.05), yy, z2 - 0.34), (sA * (xs + wk + 0.25), yy, z2 - 0.34), 0.22, BEAM, caps=True)
            if not lod:
                ks.timber((sA * (xs + 0.25), yy, z2 - 0.4), (sA * (xs + wk + 0.15), yy, z2 - 2.4), 0.16, BEAM)
        st_t, _M = ks.flush(x, y, z, yaw, 1.0, group)
        pad2["tris"] += st_t
        items += [pad, pad2, br]
        landings += [T(-sA * (xs + hw), pitch + hw, z2), T(sA * (xs + hw), pitch + qlen / 2, z2)]
        runs.append(dict(kind="rope_bridge", vertices=[pa, qa], width=wk, slope=0.0))
    a, b = T(*verts[0]), T(*verts[-1])
    st_it = trestle_stair(a, b, wk, via=[T(*v) for v in verts[1:-1]], ground=g, rail=P["rail"], lanterns=True, openings=st_open,
                          seed=seed, lod=lod, group=group, **kc)
    st_it["kind"] = "trestle_stair"
    items.append(st_it)
    runs.insert(0, dict(kind="trestle_stair", vertices=st_it["vertices"], width=wk, slope=st_it["slope"]))
    if P["front"]:
        fw = boardwalk([T(-W / 2, hw), T(W / 2, hw)], wk, z, piles_to=lambda wx, wy: min(g(wx, wy), z - P["bed"]), rail=P["rail"],
                       lanterns=P["lanterns"], sides=(True, True), openings=fw_open, seed=seed + 50, lod=lod, group=group, **kc)
        fw["kind"] = "boardwalk"
        items.append(fw)
    out = _merge(items, dict(params=P))
    out["plants"] = sum(i.get("plants", 0) for i in items)
    G = _garden() if plants else None
    if G is not None:           # a palm on the rock behind the top flight
        try:
            px, py = -side[-1] * xs * 0.4, min(y_end - 0.7, pitch * nfl + wk + 1.0)
            q = T(px, py)
            t = G.palm(q[0], q[1], g(q[0], q[1]) - 0.2, r.uniform(0, TAU), 1.0, group, "lagoon", seed, min(lod, 2), height=r.uniform(5.0, 6.5))["tris"]
            out["plants"] += t
            out["tris"] += t
        except Exception as e:  # noqa: BLE001
            print("asset_shanty: palm skipped:", e)
    out["anchors"]["entry"] = [entry]
    out["anchors"]["exit"] = [b]
    out["anchors"]["landings"] = landings
    out["stairs"] = runs
    out["houses"] = len(sites)
    return out


KINDS.update(shanty=shanty, tavern=tavern, warehouse=warehouse, lighthouse=lighthouse, watchtower=watchtower, net_loft=net_loft,
             boat_shed=boat_shed, crane=crane, cluster=cluster)


def build(x, y, z, yaw=0.0, scale=1.0, group=None, kind="shanty", **opts):
    """ASSETS.md entry point: kind = shanty | tavern | warehouse | lighthouse | watchtower | net_loft | boat_shed |
    crane | cluster. (boardwalk, trestle_stair, pier, jetty, rope_bridge and row take world paths: call them directly.)"""
    return KINDS[kind](x, y, z, yaw, scale, group, **opts)


# ------------------------------------------------------------------ standalone preview (dusk, lantern light, teal water)
PV_WATER = _m("preview_water", "#0c7f8a", 0.06, 0.0, "#0aa0a4", 0.55)
PV_BED = _m("preview_bed", "#0a4a55", 0.9)
PV_QUAY = _m("preview_quay", "#6a5a66", 0.5)


def _pv_rock(x0, x1, y0, y1, hfun, step=1.5, mat=ROCK):
    """A faceted rock heightfield for the previews."""
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    vs = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, hfun(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny))
          for j in range(ny + 1) for i in range(nx + 1)]
    fs = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            if (i + j) % 2:
                fs += [[a, a + 1, a + nx + 2], [a, a + nx + 2, a + nx + 1]]
            else:
                fs += [[a, a + 1, a + nx + 1], [a + 1, a + nx + 2, a + nx + 1]]
    nk.add(vs, fs, mat)


def _pv_bulbs(rows, sag=0.35, spacing=0.7, limit=900):
    """Preview only: string lights along the returned bulb_rows (the runtime draws them from marks)."""
    k = Kit()
    n = 0
    for row_ in rows:
        for a, b in zip(row_, row_[1:]):
            a, b = V(a), V(b)
            L = (b - a).length
            m = max(2, int(L / spacing))
            pts = [a.lerp(b, i / m) - V((0, 0, min(sag, L * 0.08) * 4 * (i / m) * (1 - i / m))) for i in range(m + 1)]
            k.tube(pts, 0.012, TIMBER, 3)
            for q in pts[1:-1]:
                if n < limit:
                    k.bulb(q - V((0, 0, 0.06)), 0.06, "bulb")
                    n += 1
    k.flush(0, 0, 0)


def _pv_scene(lanterns=(), res=(1280, 720), energy=160.0, moon=2.2, exposure=0.35, bloom=0.5, max_lights=140):
    """nk.build() + a violet dusk world, a cool moon, a magenta rim and a warm point light per lantern."""
    import bpy
    tris = nk.build()
    sc = bpy.context.scene
    w = bpy.data.worlds.new("dusk")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.36, 0.10, 0.34, 1)
    cr.elements[1].position, cr.elements[1].color = 0.5, (0.035, 0.02, 0.11, 1)
    e = cr.elements.new(0.14)
    e.color = (0.16, 0.05, 0.26, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    for name, en, col, rot in (("moon", moon, (0.62, 0.6, 1.0), (52, 0, 20)), ("rim", 0.5, (1.0, 0.45, 0.75), (72, 0, 200)),
                               ("fill", 0.35, (0.5, 0.75, 1.0), (60, 0, -70))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        L.data.energy, L.data.color = en, col
        L.rotation_euler = tuple(math.radians(a) for a in rot)
        sc.collection.objects.link(L)
    lan = list(lanterns)
    if len(lan) > max_lights:
        lan = lan[::math.ceil(len(lan) / max_lights)]
    for i, q in enumerate(lan):
        L = bpy.data.lights.new(f"lan{i}", "POINT")
        L.energy, L.color, L.shadow_soft_size = energy, (1.0, 0.58, 0.24), 0.25
        L.use_shadow = len(lan) <= 24
        ob = bpy.data.objects.new(f"lan{i}", L)
        ob.location = (q[0], q[1], q[2] - 0.25)
        sc.collection.objects.link(ob)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    try:
        sc.eevee.use_raytracing = True
        sc.eevee.taa_render_samples = 24
    except Exception:  # noqa: BLE001
        pass
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except TypeError:
        pass
    sc.view_settings.exposure = exposure
    AK._comp_bloom(sc, bloom)
    return tris


def _pv_water(x0, x1, y0, y1, z, bed=None):
    nk.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [[0, 1, 2, 3]], PV_WATER)
    if bed is not None:
        nk.add([(x0, y0, bed), (x1, y0, bed), (x1, y1, bed), (x0, y1, bed)], [[0, 1, 2, 3]], PV_BED)


def _pv_slab(x0, x1, y0, y1, z, down=3.0, mat=PV_QUAY):
    k = Kit()
    k.boxmm((x0, y0, z - down), (x1, y1, z), mat)
    k.flush(0, 0, 0)


def _sheet(tiles, out, cols, tile="640x360", title=None):
    """Labelled montage (ImageMagick)."""
    import subprocess
    args = ["magick", "montage", "-background", "#120c1a", "-fill", "#f0d8ff", "-font", "Adwaita-Sans", "-pointsize", "15"]
    for pth, name in tiles:
        args += ["-label", name, pth]
    args += ["-tile", f"{cols}x", "-geometry", f"{tile}+4+4"]
    if title:
        args += ["-title", title]
    args.append(out)
    try:
        subprocess.run(args, check=True)
        print("ASSET sheet", out)
    except Exception as e:  # noqa: BLE001
        print("asset_shanty: montage failed", e)


def _preview(outdir, only=None):
    import subprocess
    os.makedirs(outdir, exist_ok=True)
    tmp = os.path.join(outdir, "_tiles")
    os.makedirs(tmp, exist_ok=True)
    stats = []

    def want(name):
        return only is None or name in only

    def tile(name, label, make, cam, target, lens=28, water=-1.6, res=(960, 540), energy=160.0, ground=True):
        """One scene -> one still. make() builds and returns a list of result dicts."""
        nk.reset()
        items = make()
        lan = [q for it in items for q in it.get("lanterns", [])]
        _pv_bulbs([rw for it in items for rw in it.get("bulb_rows", [])])
        if water is not None:
            _pv_water(-300, 300, -300, 300, water, water - 3.0)
        elif ground:
            nk.add([(-300, -300, -0.01), (300, -300, -0.01), (300, 300, -0.01), (-300, 300, -0.01)], [[0, 1, 2, 3]], PV_QUAY)
        _pv_scene(lan, res, energy)
        path = os.path.join(tmp, name + ".png")
        if callable(cam):
            cam, target = cam(items)
        AK.shot(path, cam, target, lens)
        t = "/".join(str(it["tris"]) for it in items)
        stats.append(f"{name}: {label} [{t} tris]")
        return (path, f"{label}  [{t} tris]")

    def quay(x0, x1, depth=9.0):
        _pv_slab(x0, x1, -depth, 0.0, 0.0, 4.0)

    # ---- 1. shanty parameter sheet
    if want("shanty"):
        sets = [
            ("seed 3: 3 storeys, front gable, piles 2.5", dict(seed=3, piles=2.5)),
            ("5x5 one storey, hip roof, stone foot", dict(seed=9, width=5.2, depth=5.2, storeys=1, roof="hip", piles=0, foot=1.2)),
            ("12x8, 2 storeys, side gable, outside stair", dict(seed=5, width=12, depth=8, storeys=2, roof="side", stair="right", piles=1.5, porch=3.0)),
            ("4 storeys, lean-to, piles 6, tar and teal", dict(seed=2, storeys=4, roof="lean", piles=6.0, colors=["tar", "teal", "tar", "ochre"])),
            ("sail-cloth roof deck, shingle walls, balcony", dict(seed=12, roof="sail", wall_style="shingle", balcony="front", piles=2.0)),
            ("skew 6, tilt 3, jetty 0.8, patch 0.4, rust", dict(seed=21, storeys=3, skew=6, tilt=3, jetty=0.8, patch=0.4, colors="rust", roof="gable", pitch=1.15)),
        ]
        tiles = []
        for i, (label, kw) in enumerate(sets):
            wide = kw.get("width", 8)
            deep = kw.get("piles", 2.0)

            def make(kw=kw):
                quay(-30, 30)
                a = shanty(0, 0, 0, 0.0, **kw)
                b = shanty(0, -500, 0, 0.0, lod=1, **kw)
                make.lod1 = b["tris"]
                return [a]
            def cam(items, wide=wide, deep=deep):
                hh = items[0]["height"]
                dist = 9.5 + wide * 0.55 + (hh + deep) * 0.62
                return (wide * 0.5 + 4.5, -dist, 3.6), (0, 2.5, (hh - deep) * 0.47)
            p, lab = tile(f"shanty_{i}", label, make, cam, None, 28,
                          water=-max(1.0, deep) + 0.4)
            tiles.append((p, lab + f"  lod1 {make.lod1}"))
            stats[-1] += f" lod1 {make.lod1}"

        def make_l():
            quay(-40, 40)
            out = []
            for j, (label, kw) in enumerate(sets):
                out.append(shanty(-30 + j * 12, 0, 0, 0.0, lod=1, **kw))
            return out
        tiles.append(tile("shanty_lod1", "the same six at lod 1", make_l, (0, -52, 9), (0, 2, 4), 36, water=-1.6))

        def make_b():
            quay(-30, 30, 2.0)
            return [shanty(0, 0, 0, PI, seed=3, piles=2.5), shanty(11, 0, 0, PI, seed=21, storeys=3, piles=2.5, colors="rust")]
        tiles.append(tile("shanty_back", "backs over the water (seeds 3, 21)", make_b, (14, -22, 1.2), (5, -3, 4.5), 26, water=-2.1))
        _sheet(tiles, os.path.join(outdir, "sheet_shanty.png"), 3, tile="640x360", title="asset_shanty.shanty(): parameter sets")
    # ---- 2. the other buildings
    if want("buildings"):
        tiles = []

        def one(fn, lod1=True, **kw):
            def make():
                quay(-40, 40)
                a = fn(0, 0, 0, 0.0, **kw)
                if lod1:
                    make.lod1 = fn(0, -600, 0, 0.0, lod=1, **kw)["tris"]
                return [a]
            return make
        for name, label, mk, cam, tgt, lens in (
            ("tavern_a", "tavern 16x11: gallery + gable balcony, tower, plants", one(tavern, seed=2, plants=True), (15, -27, 7), (1.5, 3, 6), 28),
            ("tavern_b", "tavern 20x13, 3 storeys, balconies 3, mirror, piles 2", one(tavern, seed=5, width=20, depth=13, storeys=3, mirror=True, piles=2.0, awning="stripe", balconies=3),
             (-19, -33, 9), (-1.5, 3, 7.5), 28),
            ("warehouse_a", "warehouse 18x9, lucam hoist, crane", one(warehouse, seed=1, crane="right"), (12, -27, 6), (2, 2, 4), 28),
            ("warehouse_b", "warehouse 24x11, 5 doors, piles 2.5, teal", one(warehouse, seed=4, width=24, depth=11, colors="teal", piles=2.5, roof_color="crimson"),
             (-17, -30, 7), (0, 2, 4), 28),
            ("net_loft", "net_loft 7.5x6.5 (rowboat incl.)", one(net_loft, seed=1), (8, -14, 3.5), (0, 2, 4), 26),
            ("boat_shed", "boat_shed 6x8, slip 5 (rowboat incl.)", one(boat_shed, seed=3, piles=1.2), (-8, -14, 3.0), (0, 2, 2.8), 26),
        ):
            p, lab = tile(name, label, mk, cam, tgt, lens, water=-1.6 if "b" != name[-1] or "shed" in name else -2.2)
            tiles.append((p, lab + f"  lod1 {mk.lod1}"))
            stats[-1] += f" lod1 {mk.lod1}"

        def make_lh():
            _pv_rock(-30, 30, -12, 14, lambda x_, y_: -0.6 + 0.5 * math.sin(x_ * 0.7) * math.cos(y_ * 0.9))
            a = lighthouse(-11, 0, 0, 0.0, height=8, style="white", seed=1)
            b = lighthouse(0, 0, 0, 0.0, height=14, style="striped", seed=2)
            c = lighthouse(13, 0, 0, 0.0, height=20, style="stone", shed=True, seed=3)
            make_lh.lod1 = "/".join(str(lighthouse(40 * j, -600, 0, 0.0, lod=1, height=h)["tris"]) for j, h in enumerate((8, 14, 20)))
            return [a, b, c]
        p, lab = tile("lighthouse", "lighthouse 8 white / 14 striped / 20 stone + shed", make_lh, (4, -40, 9), (1, 0, 9), 30, water=-1.2)
        tiles.append((p, lab + f"  lod1 {make_lh.lod1}"))
        stats[-1] += f" lod1 {make_lh.lod1}"

        def make_wt():
            quay(-40, 40, 30)
            a = watchtower(-8, -6, 0, 0.3, height=6, roof="sail", seed=1)
            b = watchtower(0, -6, 0, -0.2, height=9, seed=2)
            c = watchtower(9, -6, 0, 0.1, height=14, top=4.0, ladder="left", seed=3)
            d = crane(17, -5, 0, -0.5)
            make_wt.lod1 = "/".join(str(watchtower(40 * j, -600, 0, 0.0, lod=1, height=h)["tris"]) for j, h in enumerate((6, 9, 14)))
            return [a, b, c, d]
        p, lab = tile("watchtower", "watchtower 6 sail / 9 / 14, crane", make_wt, (6, -40, 6), (4, -6, 8), 30, water=-1.6)
        tiles.append((p, lab + f"  lod1 {make_wt.lod1}"))
        stats[-1] += f" lod1 {make_wt.lod1}"
        _sheet(tiles, os.path.join(outdir, "sheet_buildings.png"), 3, tile="640x360", title="asset_shanty: tavern, warehouse, sheds, lighthouse, watchtower, crane")
    # ---- 3. walkways
    if want("walkways"):
        tiles = []
        bed = -3.0
        tiles.append(tile("boardwalk", "boardwalk 3.2 m, rope rail, lanterns 6 m, opening",
                          lambda: [boardwalk([(-16, 0), (0, 0), (8, 7), (20, 7)], 3.2, 0.0, piles_to=bed, openings=[(-8, 1.6)], ends=(True, False)),
                                   boardwalk([(-16, -9), (20, -9)], 4.5, 0.0, piles_to=bed, rail="timber", lanterns=5.0, seed=2)],
                          (-4, -30, 11), (2, 0, 0), 30, water=-1.4))
        tiles.append(tile("trestle_straight", "trestle_stair: 9 m rise, two landings, on a slope",
                          lambda: [_pv_rock(-12, 12, 2, 34, lambda x_, y_: -3 + max(0.0, y_ - 6) * 0.42 + 0.4 * math.sin(x_ * 0.8 + y_ * 0.5)) or
                                   trestle_stair((0, 0, 0), (0, 26, 9), ground=lambda x_, y_: -3 + max(0.0, y_ - 6) * 0.42)],
                          (22, -14, 9), (0, 12, 4), 30, water=-1.4))

        def make_sw():
            a, via, b = switchback((0, 0, 0), 13.0, 0.0, flights=3)
            return [trestle_stair(a, b, via=via, ground=bed), boardwalk([(-14, -1.6), (14, -1.6)], 3.2, 0.0, piles_to=bed, openings=[a[:2]])]
        tiles.append(tile("trestle_zigzag", "trestle_stair via switchback(): 13 m in 3 flights", make_sw, (20, -28, 10), (0, 3, 6), 30, water=-1.4))

        def make_kc():      # a lower walk passes under the stair: no leg may stand on it
            a, via, b = switchback((0, 0, 0), 13.0, 0.0, flights=3)
            walk = [(-13, 4.6, -1.0), (13, 4.6, -1.0), (13, 7.8, -1.0), (-13, 7.8, -1.0)]
            _pv_slab(-13, 13, 4.6, 7.8, -1.0, 2.2)
            return [trestle_stair(a, b, via=via, ground=bed, keep_clear=[walk]),
                    boardwalk([(-14, -1.6), (14, -1.6)], 3.2, 0.0, piles_to=bed, openings=[a[:2]])]
        tiles.append(tile("keep_clear", "keep_clear=[walk]: the bents span the lower walk on beams", make_kc, (17, -15, 0.6), (0, 6, 3.5), 24, water=-1.4))
        tiles.append(tile("pier", "pier 4 m with T-head / jetty 3 m",
                          lambda: [pier((-7, 0), (-7, -18), z=0, bed=bed), jetty((8, 0), (8, -13), z=0, bed=bed), _pv_slab(-30, 30, 0, 12, 0.0) or dict(tris=0)],
                          (22, -30, 9), (0, -9, 0), 30, water=-1.4))
        tiles.append(tile("rope_bridge", "rope_bridge 22 m, sag 0.8 / 12 m, sag 0.4",
                          lambda: [rope_bridge((-11, 0, 0), (11, 0, 1.5), sag=0.8), rope_bridge((-6, 9, 0), (6, 9, 0), sag=0.4, portals=False),
                                   _pv_slab(-30, -11.2, -6, 14, 0.0, 6) or dict(tris=0), _pv_slab(11.2, 30, -6, 14, 1.5, 7.5) or dict(tris=0)],
                          (-4, -22, 6), (0, 3, 0.5), 28, water=-4.0))

        def make_l1():
            a, via, b = switchback((0, 0, 0), 13.0, 0.0, flights=3)
            return [trestle_stair(a, b, via=via, ground=bed, lod=1), boardwalk([(-14, -1.6), (14, -1.6)], 3.2, 0.0, piles_to=bed, openings=[a[:2]], lod=1),
                    rope_bridge((-14, -12, 0), (8, -12, 0), sag=0.8, lod=1), pier((14, -3.2), (14, -18), z=0, bed=bed, lod=1)]
        tiles.append(tile("walk_lod1", "lod 1: stair / boardwalk / bridge / pier", make_l1, (20, -34, 12), (0, -2, 4), 30, water=-1.4))
        _sheet(tiles, os.path.join(outdir, "sheet_walkways.png"), 3, tile="640x360", title="asset_shanty: boardwalk, trestle_stair, pier, jetty, rope_bridge")
    # ---- 4. eye-level quay row over water
    if want("row"):
        def make_row():
            ground = lambda x_, y_: -5.0 if y_ <= 0.01 else -8.0  # noqa: E731
            _pv_slab(-40, 110, -14, 0.0, -5.0, 4.0)
            r_ = row([(0, 0), (72, 0)], seed=3, ground=ground, water_z=-6.0, side="left",
                     mix={"shanty": 1, "net_loft": 0.2, "boat_shed": 0.15})
            make_row.r = r_
            pr = pier((34, -14), (34, -30), z=-5.0, bed=-8.0, seed=2)
            bw = boardwalk([(-6, -15.6), (80, -15.6)], 3.2, -5.0, piles_to=-8.0, sides=(False, True), lanterns=7.0, openings=[(34, -17.2)])
            return [r_, pr, bw]
        nk.reset()
        items = make_row()
        _pv_bulbs([rw for it in items for rw in it["bulb_rows"]])
        _pv_water(-300, 300, -300, 300, -6.0, -8.5)
        _pv_scene([q for it in items for q in it["lanterns"]], (1280, 720))
        AK.shot(os.path.join(outdir, "quay_row_eye.png"), (9, -8.5, -3.3), (30, 0, -0.8), 19)
        AK.shot(os.path.join(outdir, "quay_row_front.png"), (36, -46, 2.5), (36, 0, -1.5), 24)
        AK.shot(os.path.join(outdir, "quay_row_back_from_water.png"), (58, 30, -4.6), (36, 2, -1.0), 22)
        r_ = make_row.r
        stats.append("row 72 m: " + ", ".join(f"{i['kind']} {i['tris']}" for i in r_["items"]) + f" = {r_['tris']} tris")
    # ---- 5. hillside cluster with trestle stairs; 6. the Lagoon mock-up next to crops of the sheet
    if want("cluster") or want("lagoon"):
        WZ, QZ, SZ = -6.0, -5.0, 8.0        # water, quay, Harbour Street (lagoon review r2)

        def hill(x_, y_):       # the north-east rock: from the bed at y -58 up to the street at y -45
            t = _clamp((y_ + 57.5) / 11.5, 0.0, 1.0)
            n_ = 0.9 * math.sin(x_ * 0.9 + y_ * 0.4) * math.sin(y_ * 0.8 - x_ * 0.3)
            base = -8.0 + (SZ + 8.0) * (t * t * (3 - 2 * t))
            return min(SZ, base + n_ * (1.0 - abs(2 * t - 1)) * 1.6) if y_ < -45.0 else SZ

        def crag(x_, y_):
            d_ = math.hypot(x_ - 97, y_ + 41)
            return max(hill(x_, y_), 15.0 - max(0.0, d_ - 5.0) * 2.4 + 0.5 * math.sin(x_ * 1.3) * math.cos(y_ * 1.1))

        def ground(x_, y_):
            if x_ < 46.0 and y_ < -45:
                return QZ if -94 < y_ < -64 else -8.0
            if y_ >= -45.0 or x_ > 88.0:
                return crag(x_, y_)
            if 62.0 < x_ <= 88.0 and y_ > -58.5:
                return hill(x_, y_)
            return -8.0

        def make_lagoon(full=True):
            items = []
            _pv_rock(20, 112, -45, -20, crag, 1.6)
            _pv_rock(88, 112, -100, -45, crag, 1.6)
            _pv_rock(60, 88.2, -59, -45, hill, 1.3)
            _pv_slab(20, 46, -94, -64, QZ, 4.0)
            _pv_rock(20, 46, -64, -45, lambda x_, y_: QZ + (SZ - QZ) * _clamp((y_ + 64) / 16, 0, 1) + 0.8 * math.sin(x_ + y_), 1.6)
            qrow = None
            if full == "quay":      # a row over the water along the cluster's quay, doors on its boardwalk
                qrow = row([(63.5, -59.55), (87.5, -59.55)], seed=6, ground=lambda *_: -8.0, water_z=WZ, side="right", storeys=(1, 2),
                           gap=(3.0, 5.0), depth=(5.0, 6.0), width=(5.5, 7.0), plants=1)
                items.append(qrow)
            items.append(cluster(75.25, -59.5, QZ, 0.0, width=25.5, depth=14.5, rise=SZ - QZ, ground=ground, seed=2,
                                 openings=[d_["pos"] for d_ in qrow["doors"]] if qrow else ()))
            make_lagoon.lod1 = cluster(75.25, -900, QZ, 0.0, width=25.5, depth=14.5, rise=SZ - QZ, seed=2, lod=1)["tris"]
            if full is True:
                items.append(row([(46, -93), (46, -65)], seed=4, ground=ground, water_z=WZ, side="right",
                                 mix={"shanty": 1, "net_loft": 0.25}))
                items.append(tavern(73, -33.5, SZ, 0.0, seed=2, width=17, plants=True))
                items.append(row([(40, -34), (62, -34)], seed=8, ground=lambda *_: SZ, side="right", storeys=(1, 3)))
                items.append(lighthouse(97, -41, 15.0, 0.3, height=14, seed=2))
                items.append(watchtower(57, -42.5, SZ, 0.0, height=6, seed=1))
                items.append(jetty((56, -45), (56, -53), z=QZ, bed=-8.0)) if False else None
                items.append(pier((46, -74), (58, -74), width=3.2, z=QZ, bed=-8.0, head=(7, 3.2), seed=3))
            return [i for i in items if i]
        nk.reset()
        items = make_lagoon(True)
        _pv_bulbs([rw for it in items for rw in it["bulb_rows"]], limit=1500)
        _pv_water(-100, 250, -250, 100, WZ, None)
        _pv_scene([q for it in items for q in it["lanterns"]], (1280, 720), max_lights=170)
        cl = items[0]
        stats.append("cluster 25.5 x 14.5, rise 13: " + ", ".join(f"{i['kind']} {i['tris']}" for i in cl["items"]) +
                     f" = {cl['tris']} tris (plants {cl['plants']}), lod1 {make_lagoon.lod1}, houses {cl['houses']}, "
                     f"walk polys {len(cl['walk'])}, lanterns {len(cl['lanterns'])}, bulb rows {len(cl['bulb_rows'])}")
        stats.append("lagoon mock-up total " + str(sum(i["tris"] for i in items)) + " tris")
        AK.shot(os.path.join(outdir, "hillside_cluster.png"), (62, -84, 6), (76, -52, 1.5), 24)
        AK.shot(os.path.join(outdir, "hillside_cluster_eye.png"), (64.5, -61.2, -3.3), (80, -52, 2.0), 17)
        AK.shot(os.path.join(outdir, "hillside_cluster_top.png"), (75.25, -52.0, 60), (75.25, -51.99, 0), 50)
        AK.shot(os.path.join(outdir, "lagoon_mock_aerial.png"), (52, -168, 82), (66, -60, 0), 36)
        AK.shot(os.path.join(outdir, "_tiles/cmp_ne.png"), (58, -100, 30), (77, -50, 2), 40, res=(960, 720))
        AK.shot(os.path.join(outdir, "_tiles/cmp_west.png"), (82, -108, 22), (44, -78, -2), 40, res=(720, 900))
        AK.shot(os.path.join(outdir, "_tiles/cmp_tavern.png"), (70, -72, 17), (80, -36, 11), 45, res=(960, 720))
        nk.reset()
        items = make_lagoon("quay")
        _pv_bulbs([rw for it in items for rw in it["bulb_rows"]], limit=1500)
        _pv_water(-100, 250, -250, 100, WZ, None)
        _pv_scene([q for it in items for q in it["lanterns"]], (1280, 720), max_lights=170)
        AK.shot(os.path.join(outdir, "cluster_quay_row.png"), (56, -92, 9), (76, -56, 0.5), 26)
        AK.shot(os.path.join(outdir, "cluster_quay_row_eye.png"), (64.0, -58.0, -3.3), (84, -57.6, -1.5), 17)
        stats.append("row on the cluster quay: " + ", ".join(f"{i['kind']} {i['tris']}" for i in items[0]["items"]))
        sheet = os.path.join(nk.ROOT, "docs", "maps", "codex", "lagoon.png")
        crops = [("crop_ne", "460x345+545+215"), ("crop_west", "330x412+0+525"), ("crop_tavern", "330x248+740+40"), ("crop_east", "250x560+977+330")]
        try:
            for nm, geo in crops:
                subprocess.run(["magick", sheet, "-crop", geo, "+repage", os.path.join(tmp, nm + ".png")], check=True)
            _sheet([(os.path.join(tmp, "crop_ne.png"), "sheet: north-east stairs"), (os.path.join(tmp, "cmp_ne.png"), "kit: cluster() + trestle_stair"),
                        (os.path.join(tmp, "crop_tavern.png"), "sheet: tavern and lighthouse"), (os.path.join(tmp, "cmp_tavern.png"), "kit: tavern(), lighthouse(), row()"),
                        (os.path.join(tmp, "crop_west.png"), "sheet: west quay houses"), (os.path.join(tmp, "cmp_west.png"), "kit: row() on the west quay"),
                        (os.path.join(tmp, "crop_east.png"), "sheet: east quay houses"), (os.path.join(outdir, "quay_row_eye.png"), "kit: row() at eye level")],
                       os.path.join(outdir, "compare_lagoon.png"), 2, tile="640x480", title="docs/maps/codex/lagoon.png (left) / asset_shanty (right)")
        except Exception as e:  # noqa: BLE001
            print("asset_shanty: compare sheet failed", e)
    with open(os.path.join(outdir, "stats.txt"), "a" if only else "w") as fh:
        fh.write("\n".join(stats) + "\n")
    print("\n".join(stats))


if __name__ == "__main__":
    _out = AK.preview_dir(sys.argv)
    if _out:
        _only = AK.arg(sys.argv, "--only")
        _preview(_out, set(_only.split(",")) if isinstance(_only, str) else None)
