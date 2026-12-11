"""asset_hexhouse: parametric crooked witch-hat houses for Hexwood Carnival.

One generator makes the whole family: leaning plum-plaster timber houses with jettied, slightly twisted upper
floors, steep concave roofs in two violet stripes with bent tips, orange-lit crooked windows, a 3 m door,
a hanging lantern, and optional shop front, porch, outside stair and corner turret.

    import asset_hexhouse as hh
    info = hh.build(x, y, z, yaw, seed=7, **hh.preset("crone"))
    info = hh.build(x, y, z, yaw, seed=3)                       # a random house from the seed
    houses = hh.row([(x0, y0), (x1, y1)], seed=5, ground=nk.ground, side="left")

FRAME. (x, y, z) is the MIDDLE OF THE FRONT WALL'S BASE (the street line, at the floor of the plinth).
The house body runs back from there by `depth`; jetties, porch and awning project forward over the street.
yaw follows nk: the front faces (sin yaw, -cos yaw), so yaw 0 faces south (-Y). Local +x is to the right
as seen from the street. `scale` scales everything about the origin (keep 1.0 for real door clearance).
Geometry only, through nk.add, into `group` (None = static). No colliders, marks or walk surfaces: the
returned dict gives what a land script needs to add them.

PARAMETERS (all optional; anything not given is drawn from `seed`, so same seed = same house)
  width        6 .. 10 m     ground-storey frontage. Window bays are counted from it (added, never stretched)
  depth        7 .. 10 m     ground-storey depth
  ridge        11 .. 15 m    height of the ridge / hat apex above the base (finials go higher)
  storeys      1 .. 4        default: as many as fit under `ridge` with a steep roof
  ground_h     4.4 .. 4.9 m  ground storey incl. plinth (door needs >= 4.4)
  storey_h     2.7 .. 3.3 m  upper storeys
  lean         0 .. 7 deg    the whole house leans (a shear: floors stay level)
  lean_dir     deg           0 = towards the street, 90 = towards local +x, 180 = back, -90 = local -x
  bow          0 .. 0.6      lean grows with height (banana curve)
  twist        -4 .. 4 deg   extra yaw of each storey over the one below (roof follows the top storey)
  jetty        0 .. 0.7 m    each upper storey steps out this far over the street
  jetty_side   0 .. 0.4 m    and this far sideways (0 on party-wall and stair sides)
  roof         gable | hat | double      front gable, witch hat, or two front gables side by side
  curve        1.3 .. 2.4    concavity of the roof sweep (1 = straight)
  sag          0 .. 0.14     swayback of a gable ridge (its ends kick up)
  beak         0 .. 1.4 m    the gable's front edge pushes forward at the ridge
  tip_bend     0 .. 2.5 m    how far the hat tip / gable finial bends over
  tip_dir      deg           direction of the bend (default = lean_dir + 40)
  overhang     0.3 .. 0.9 m  eaves
  flare        0 .. 0.6 m    upward kick of the eave edge (doubled at the front corners)
  dormers      0 .. 2        little gabled dormers on the side slopes of gable roofs
  ridge_shift  -0.15 .. 0.15 off-centre ridge, as a fraction of the width
  stripe       0.6 .. 1.1 m  roof stripe width (stripes are added, not stretched)
  roof_detail  1.0 .. 2.0    roof mesh density at lod 0 (the budget pass raises it for small houses)
  chimneys     0 .. 3        crooked stacks on the roof
  crook        0 .. 1        chimney crookedness
  windows      1 .. 4        front windows per upper storey (default from width)
  side_windows 0 .. 3        per storey on each open side
  window_style lancet | square | round
  frame_crook  0 .. 8 deg    random tilt of each window frame
  shutters     0 .. 1        share of windows with a pair of crooked shutters
  oriel        bool          three-sided bay window on a corbel, middle of the first-floor front
  hat_band     bool          a hat roof wears a band with a buckle
  door_x       -1.5 .. 1.5 m door offset along the front (clamped to fit)
  door_depth   0.5 .. 4 m    depth of the lit doorway recess; >= 1.6 shows the two leaves folded open
  shop         bool          shop windows, fascia and a striped awning on the ground floor
  awning       bool          striped scalloped awning (default = shop)
  porch        bool          stone porch slab and, without awning, a striped canopy on two posts
  stair        None | left | right   outside stair to a first-floor door on that side
  lantern      left | right | None   iron bracket and hanging lantern beside the door
  turret       None | left | right   front-corner turret with its own witch hat
  hat_windows  0 .. 2        round "eye" windows in a hat roof
  palette      plum | damson | mulberry
  party        (left, right) bools: that side is a shared party wall (blank, flush, no side jetty or overhang)
  foot         0 .. 6 m      stone footing below the base (stepped bases on slopes)
  back_detail  bool          windows and timber on the back too
  lod          0 = full (2.5k..4k tris), 1 = far (~400..650 tris)
  seed         int
  budget       (lo, hi) tris at lod 0, default (2500, 4000): dry runs add or drop optional dressing (shutters,
               oriel, dormers, side windows, chimneys, porch, back windows, turret, stair) to land inside.
               Parameters you pass yourself are never changed (unless tune_all=True). None = off.

RETURNS dict (world coordinates, metres):
  footprint (w, d), corners [4 xy] of the ground storey, collider (cx, cy, sx, sy, yaw) for nk.collider_box,
  height (top incl. finials, above z), ridge, storeys, eave,
  door {pos (threshold centre, front face), inside (back of recess), yaw (facing), width 3.0, height 3.2,
        floor (z of threshold)}, upper_door {pos, yaw} or None,
  lantern (centre of the lantern glass) or None, lantern_light (suggested nk.light position),
  porch (x, y, w, d, yaw) or None, tris, params (resolved).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

# ------------------------------------------------------------------ materials
PALETTES = {
    "plum": ("#7a3a6a", "#a052d6", "#331650"),
    "damson": ("#64305f", "#8c48cc", "#2a1246"),
    "mulberry": ("#86406a", "#b05cd8", "#3a1858"),
}
PLASTER, ROOF_A, ROOF_B = {}, {}, {}
for _k, (_p, _a, _b) in PALETTES.items():
    PLASTER[_k] = nk.mat_def(f"hexhouse_plaster_{_k}", _p, 0.88)
    ROOF_A[_k] = nk.mat_def(f"hexhouse_roof_light_{_k}", _a, 0.55, 0.05)
    ROOF_B[_k] = nk.mat_def(f"hexhouse_roof_dark_{_k}", _b, 0.55, 0.05)
TIMBER = "wood_dark"
STONE = "stone_gothic"
IRON = "iron"
WINDOW = nk.mat_def("hexhouse_window", "#ff9a30", 0.4, 0.0, "#ff6a00", 2.6)
GLOW = nk.mat_def("hexhouse_doorglow", "#6a2c14", 0.6, 0.0, "#ff5a08", 0.45)
LAMP = nk.mat_def("hexhouse_lantern", "#ffc878", 0.4, 0.0, "#ff9a30", 7.0)
CHIM = nk.mat_def("hexhouse_chimney", "#463243", 0.92)
AWN_A = nk.mat_def("hexhouse_awning_light", "#b04fc0", 0.85)
AWN_B = nk.mat_def("hexhouse_awning_dark", "#3d1a5c", 0.85)
BAND = nk.mat_def("hexhouse_hatband", "#8e2a63", 0.7)
SHOPBOARD = nk.mat_def("hexhouse_fascia", "#2a1238", 0.5, 0.1)

DOOR_W, DOOR_H = 3.0, 3.2       # clear opening: a 2.45 m mascot passes with room to spare
PLINTH = 0.3                    # floor level above the base; the walker climbs up to 0.55
ROOF_T = 0.14                   # roof thickness at the eaves

PRESETS = {
    # tall narrow front gable, big beak and curled finial, porch with striped canopy
    "crone": dict(width=7.0, depth=8.0, ridge=14.5, storeys=2, storey_h=2.9, roof="gable", curve=2.0,
                  overhang=0.7, flare=0.45, dormers=1,
                  sag=0.10, beak=1.1, tip_bend=1.4, lean=5.0, lean_dir=-35, bow=0.4, twist=2.0, jetty=0.45,
                  jetty_side=0.2, chimneys=2, crook=0.8, windows=2, side_windows=2, window_style="lancet",
                  porch=True, stair=None, shop=False, awning=False, lantern="right", turret=None, palette="plum",
                  shutters=0.7, oriel=True),
    # squat two-storey body under one enormous witch hat with a flopped tip and an eye window
    "warlock": dict(width=9.0, depth=8.0, ridge=15.0, storeys=2, ground_h=4.4, storey_h=2.7, overhang=0.45, roof="hat", curve=1.9, tip_bend=2.2,
                    tip_dir=60, lean=3.5, lean_dir=20, bow=0.2, twist=-2.5, jetty=0.35, jetty_side=0.3,
                    chimneys=1, crook=0.6, windows=3, side_windows=2, window_style="round", hat_windows=2,
                    stair=None, porch=True, shop=False, awning=False, turret=None, lantern="right",
                    palette="damson", shutters=0.0, oriel=False),
    # thin three-storey tower house, steep bent hat and a corner turret
    "spire": dict(width=6.0, depth=7.0, ridge=15.0, storeys=3, storey_h=2.7, ground_h=4.4, roof="hat", curve=2.3,
                  tip_bend=1.6, tip_dir=-100, lean=6.0, lean_dir=70, bow=0.5, twist=3.0, jetty=0.3,
                  jetty_side=0.0, overhang=0.4, chimneys=0, windows=1, side_windows=1, window_style="lancet",
                  turret="left", lantern="left", palette="mulberry", stair=None, porch=False, shop=False,
                  awning=False, shutters=0.5, oriel=False),
    # deep shop with fascia, awning and a gable; leans back, crooked chimneys
    "shop": dict(width=8.0, depth=10.0, ridge=12.5, storeys=2, roof="gable", curve=1.6, dormers=2, flare=0.3, sag=0.06, beak=0.6,
                 tip_bend=0.9, lean=3.0, lean_dir=150, twist=1.5, jetty=0.6, jetty_side=0.25, chimneys=2,
                 crook=1.0, windows=3, side_windows=2, window_style="square", shop=True, awning=True,
                 lantern="left", turret="right", palette="plum", stair=None, porch=False, shutters=0.0,
                 oriel=True),
    # wide double front gable, unequal peaks, outside stair and three chimneys
    "twins": dict(width=10.0, depth=9.0, ridge=13.5, storeys=2, roof="double", dormers=0, flare=0.4, curve=1.8, sag=0.08,
                  beak=0.7, tip_bend=1.0, lean=4.0, lean_dir=-80, bow=0.3, twist=-1.5, jetty=0.4,
                  jetty_side=0.2, chimneys=3, crook=0.7, windows=4, side_windows=1, window_style="lancet",
                  porch=False, stair="right", lantern="left", palette="damson", shop=False, awning=False,
                  turret=None, shutters=0.4, oriel=False),
}


def preset(name):
    """Parameters of a named house: crone | warlock | spire | shop | twins. build(..., **preset(n))."""
    return dict(PRESETS[name])


# ------------------------------------------------------------------ parameters

def _resolve(p):
    seed = p.get("seed", 1)
    r = random.Random(seed * 7919 + 17)
    u = r.uniform
    # draw everything first, in a fixed order, so overriding one value never reshuffles the rest
    d = dict(
        width=round(u(6.0, 10.0), 2), depth=round(u(7.0, 10.0), 2), ridge=round(u(11.0, 15.0), 2),
        storeys=None, ground_h=u(4.45, 4.8), storey_h=u(2.75, 3.15),
        lean=u(1.5, 6.0), lean_dir=u(-180, 180), bow=u(0.0, 0.5), twist=u(-3.0, 3.0),
        jetty=u(0.15, 0.6), jetty_side=u(0.0, 0.3),
        roof=r.choice(["gable", "gable", "hat", "double"]), curve=u(1.5, 2.2), sag=u(0.03, 0.12),
        beak=u(0.3, 1.2), tip_bend=u(0.6, 2.0), tip_dir=None, overhang=u(0.5, 0.9),
        ridge_shift=u(-0.12, 0.12), stripe=u(0.7, 0.95),
        chimneys=r.choice([0, 1, 1, 2, 2, 3]), crook=u(0.3, 1.0), flare=u(0.2, 0.5), dormers=r.choice([0, 1, 1, 2]), shutters=u(0.0, 0.6), oriel=r.random() < 0.35, hat_band=True,
        windows=None, side_windows=r.choice([0, 1, 1, 2]), window_style=r.choice(["lancet", "lancet", "square", "round"]),
        frame_crook=u(2.0, 6.0), door_x=u(-0.8, 0.8), door_depth=1.6,
        shop=r.random() < 0.3, awning=None, porch=r.random() < 0.35,
        stair=r.choice([None, None, None, "left", "right"]), lantern=r.choice(["left", "right"]),
        turret=r.choice([None, None, None, "left", "right"]), hat_windows=r.choice([1, 2]),
        palette=r.choice(list(PALETTES)), party=(False, False), foot=0.3, back_detail=False, lod=0, seed=seed,
        budget=(2500, 4000), tune_all=False, roof_detail=1.0,
    )
    for k, v in p.items():
        if k not in d:
            raise TypeError(f"asset_hexhouse.build: unknown parameter {k!r}")
        if v is not None or k in ("stair", "turret", "lantern", "storeys", "windows", "awning", "tip_dir"):
            d[k] = v
    d["width"] = min(10.5, max(6.0, d["width"]))
    d["depth"] = min(10.5, max(6.5, d["depth"]))
    d["ground_h"] = max(4.4, d["ground_h"])
    if d["awning"] is None:
        d["awning"] = bool(d["shop"])
    if d["tip_dir"] is None:
        d["tip_dir"] = d["lean_dir"] + 40
    pl, pr = d["party"]
    if (d["stair"] == "left" and pl) or (d["stair"] == "right" and pr):
        d["stair"] = None
    if (d["turret"] == "left" and pl) or (d["turret"] == "right" and pr):
        d["turret"] = None
    return d


# ------------------------------------------------------------------ geometry core

def _newell(vs):
    n = Vector((0, 0, 0))
    for i in range(len(vs)):
        a, b = vs[i], vs[(i + 1) % len(vs)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


class _House:
    def __init__(self, P, x, y, z, yaw, scale, group):
        self.P, self.group, self.lod = P, group, P["lod"]
        self.M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(scale, 4)
        self.yaw, self.scale = yaw, scale
        self.Mi = self.M.inverted()
        self.dry = False
        t = math.tan(math.radians(P["lean"]))
        a = math.radians(P["lean_dir"])
        self.lx, self.ly = math.sin(a) * t, -math.cos(a) * t
        self.bow = P["bow"]
        self.cy = P["depth"] / 2
        self.tris = 0
        self.ztop = 0.0
        self.rng = random.Random(P["seed"] * 31 + 5)
        pal = P["palette"]
        self.WALL, self.RA, self.RB = PLASTER[pal], ROOF_A[pal], ROOF_B[pal]

    # local -> world: twist about the storey centre, lean as a (bowed) shear, then place
    def T(self, p, tw=0.0):
        x, y, z = p
        if tw:
            c, s = math.cos(tw), math.sin(tw)
            dx, dy = x, y - self.cy
            x, y = dx * c - dy * s, self.cy + dx * s + dy * c
        zz = max(z, 0.0)
        k = zz * (1.0 + self.bow * zz / 12.0)
        return self.M @ Vector((x + self.lx * k, y + self.ly * k, z))

    def E(self, verts, faces, mat, tw=0.0, out_dir=None, out_from=None, out_to=None, smooth=False):
        V = [Vector(v) for v in verts]
        if out_dir is not None or out_from is not None or out_to is not None:
            F = []
            for f in faces:
                fv = [V[i] for i in f]
                n = _newell(fv)
                c = sum(fv, Vector()) / len(fv)
                ref = Vector(out_dir) if out_dir is not None else (
                    c - Vector(out_from) if out_from is not None else Vector(out_to) - c)
                F.append(list(reversed(f)) if n.dot(ref) < 0 else list(f))
            faces = F
        self.tris += sum(len(f) - 2 for f in faces)
        if self.dry:
            return
        W = [self.T(v, tw) for v in V]
        Mi = self.Mi
        for w in W:
            self.ztop = max(self.ztop, (Mi @ w).z)
        nk.add(W, faces, mat, self.group, smooth)

    # ---- primitives (local coordinates)
    def box(self, lo, hi, mat, tw=0.0, rz=0.0, skip=()):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if rz:
            c, s = math.cos(rz), math.sin(rz)
            V = [(cx + (vx - cx) * c - (vy - cy) * s, cy + (vx - cx) * s + (vy - cy) * c, vz) for vx, vy, vz in V]
        F = {"-z": [3, 2, 1, 0], "+z": [4, 5, 6, 7], "-y": [0, 1, 5, 4], "+x": [1, 2, 6, 5],
             "+y": [2, 3, 7, 6], "-x": [3, 0, 4, 7]}
        self.E(V, [f for k, f in F.items() if k not in skip], mat, tw, out_from=(cx, cy, (z0 + z1) / 2))

    def bar(self, a, b, w, d, n, mat, tw=0.0, ends=True, back=False):
        """Square timber from a to b lying on a surface with outward normal n: width w, standing out d."""
        a, b, n = Vector(a), Vector(b), Vector(n).normalized()
        t = b - a
        if t.length < 1e-4:
            return
        sd = t.normalized().cross(n)
        if sd.length < 1e-4:
            sd = Vector((1, 0, 0)).cross(n)
        sd = sd.normalized() * (w / 2)
        o = n * d
        V = [a - sd, a + sd, b + sd, b - sd, a - sd + o, a + sd + o, b + sd + o, b - sd + o]
        F = [[4, 5, 6, 7], [1, 2, 6, 5], [3, 0, 4, 7]]      # face and the two long sides
        if ends:
            F += [[0, 1, 5, 4], [2, 3, 7, 6]]
        if back:
            F.append([0, 1, 2, 3])
        self.E(V, F, mat, tw, out_from=(a + b) / 2 + o / 2)

    def horn(self, pts, r0, r1, sides, mat, tw=0.0):
        """Tapered tube along pts (finials, bent tips, lantern arms)."""
        P = [Vector(p) for p in pts]
        n = len(P)
        V, prev = [], None
        for i in range(n):
            t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
            if prev is None:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                uu = t.cross(ref).normalized()
            else:
                uu = (prev - t * prev.dot(t)).normalized()
            prev = uu
            vv = t.cross(uu)
            r = r0 + (r1 - r0) * i / (n - 1)
            V += [P[i] + (uu * math.cos(j / sides * math.tau) + vv * math.sin(j / sides * math.tau)) * r
                  for j in range(sides)]
        F = []
        for i in range(n - 1):
            F += [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides,
                   (i + 1) * sides + j] for j in range(sides)]
        self.E(V, F, mat, tw, smooth=True)

    # ---- walls
    @staticmethod
    def wall(x0, x1, y0, y1, face):
        if face == "front":
            return dict(o=Vector((x0, y0, 0)), u=Vector((1, 0, 0)), n=Vector((0, -1, 0)), L=x1 - x0)
        if face == "right":
            return dict(o=Vector((x1, y0, 0)), u=Vector((0, 1, 0)), n=Vector((1, 0, 0)), L=y1 - y0)
        if face == "left":
            return dict(o=Vector((x0, y1, 0)), u=Vector((0, -1, 0)), n=Vector((-1, 0, 0)), L=y1 - y0)
        return dict(o=Vector((x1, y1, 0)), u=Vector((-1, 0, 0)), n=Vector((0, 1, 0)), L=x1 - x0)

    @staticmethod
    def wp(wl, s, z, off=0.0):
        return wl["o"] + wl["u"] * s + Vector((0, 0, z)) + wl["n"] * off

    def window(self, wl, s, zc, w, h, style, tw, crook=None, frame=True):
        if crook is None:
            crook = math.radians(self.rng.uniform(-1, 1) * self.P["frame_crook"])
        hw, hh = w / 2, h / 2
        lod = self.lod
        if style == "square":
            pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
        elif style == "round":
            pts = [(-hw, -hh), (hw, -hh), (hw, hh - hw)]
            steps = 2 if lod else 4
            pts += [(hw * math.cos(math.pi * i / steps), hh - hw + hw * math.sin(math.pi * i / steps))
                    for i in range(1, steps)]
            pts += [(-hw, hh - hw)]
        else:
            a = min(w * 0.75, h * 0.45)
            pts = ([(-hw, -hh), (hw, -hh), (hw, hh - a), (0, hh), (-hw, hh - a)] if lod else
                   [(-hw, -hh), (hw, -hh), (hw, hh - a), (hw * 0.6, hh - a * 0.3), (0, hh),
                    (-hw * 0.6, hh - a * 0.3), (-hw, hh - a)])
        c, sn = math.cos(crook), math.sin(crook)

        def W3(px, pz, off):
            return self.wp(wl, s + px * c - pz * sn, zc + px * sn + pz * c, off)

        n = wl["n"]
        pane = [W3(x, z, 0.04) for x, z in pts]
        self.E(pane, [list(range(len(pane)))], WINDOW, tw, out_dir=n)
        if lod or not frame:
            return
        fw = 0.13
        k = len(pts)
        sx, sz = (hw + fw) / hw, (hh + fw) / hh
        outer = [(x * sx, z * sz) for x, z in pts]
        V = ([W3(x, z, 0.0) for x, z in outer] + [W3(x, z, 0.13) for x, z in outer] +
             [W3(x, z, 0.13) for x, z in pts] + [W3(x, z, 0.04) for x, z in pts])
        ctr = W3(0, 0, 0.06)
        front = [[k + i, k + (i + 1) % k, 2 * k + (i + 1) % k, 2 * k + i] for i in range(k)]
        side = [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)]
        rev = [[2 * k + i, 2 * k + (i + 1) % k, 3 * k + (i + 1) % k, 3 * k + i] for i in range(k)]
        self.E(V, front, TIMBER, tw, out_dir=n)
        self.E(V, side, TIMBER, tw, out_from=ctr)
        self.E(V, rev, TIMBER, tw, out_to=ctr)
        self.bar(W3(-hw - 0.22, -hh - fw - 0.06, 0), W3(hw + 0.22, -hh - fw - 0.06, 0), 0.12, 0.2, n, TIMBER, tw)
        if self.rng.random() < self.P["shutters"]:
            sw = hw * 0.85
            for sg in (-1, 1):
                kx = sg * (hw + fw + 0.05 + sw / 2)
                tilt = self.rng.uniform(-0.12, 0.12)
                self.bar(W3(kx - tilt, -hh, 0.02), W3(kx + tilt, hh - 0.1 * w, 0.02), sw, 0.06, n, ROOF_B[self.P["palette"]], tw)
        if w > 0.95 and style != "square":
            self.bar(W3(0, -hh, 0.04), W3(0, hh - 0.1, 0.04), 0.07, 0.06, n, TIMBER, tw, ends=False)
            self.bar(W3(-hw, hh * 0.15, 0.04), W3(hw, hh * 0.15, 0.04), 0.07, 0.06, n, TIMBER, tw, ends=False)
        elif style == "square":
            self.bar(W3(0, -hh, 0.04), W3(0, hh, 0.04), 0.07, 0.06, n, TIMBER, tw, ends=False)
            self.bar(W3(-hw, 0.1, 0.04), W3(hw, 0.1, 0.04), 0.07, 0.06, n, TIMBER, tw, ends=False)

    def timber(self, wl, zb, zt, spans, tw):
        """Half-timbering on a wall: rails, corner posts, studs between openings, braces in the end panels."""
        if self.lod:
            return
        r, n, L = self.rng, wl["n"], wl["L"]
        jz = lambda: r.uniform(-0.06, 0.06)  # noqa: E731
        bw, bd = 0.2, 0.09
        self.bar(self.wp(wl, 0, zb + 0.1 + jz()), self.wp(wl, L, zb + 0.1 + jz()), bw, bd, n, TIMBER, tw)
        self.bar(self.wp(wl, 0, zt - 0.12 + jz()), self.wp(wl, L, zt - 0.12 + jz()), bw, bd, n, TIMBER, tw)
        for s in (0.1, L - 0.1):
            self.bar(self.wp(wl, s, zb + 0.2), self.wp(wl, s + r.uniform(-0.05, 0.05), zt - 0.22), bw, bd + 0.02,
                     n, TIMBER, tw, ends=False)
        sp = sorted(spans)
        edges = [0.2] + [v for a, b in sp for v in (a, b)] + [L - 0.2]
        gaps = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]
        for gi, (a, b) in enumerate(gaps):
            g = b - a
            if g < 0.35:
                continue
            first, last = gi == 0, gi == len(gaps) - 1
            if (first or last) and g > 0.8:
                if first:
                    p0, p1 = self.wp(wl, a + 0.05, zb + 0.25), self.wp(wl, b - 0.12, zt - 0.3)
                else:
                    p0, p1 = self.wp(wl, b - 0.05, zb + 0.25), self.wp(wl, a + 0.12, zt - 0.3)
                self.bar(p0, p1, 0.17, bd, n, TIMBER, tw, ends=False)
            if not (first or last) or g > 1.7:
                m = (a + b) / 2 + r.uniform(-0.1, 0.1)
                self.bar(self.wp(wl, m, zb + 0.2), self.wp(wl, m + r.uniform(-0.08, 0.08), zt - 0.22), 0.17, bd,
                         n, TIMBER, tw, ends=False)


# ------------------------------------------------------------------ roofs

def _g(u, p, a=0.28):
    """Concave roof profile: u = 0 at the ridge, 1 at the wall line, > 1 over the eaves."""
    if u <= 1.0:
        return a * (1 - u) + (1 - a) * (1 - u) ** p
    return -a * (u - 1) * 0.8


def _gable(h, xa, xb, ya, yb, ze, H, tw, ovl, ovr, ovf, ovb, xr, front=True, chimney_spots=(), dormer_spots=()):
    P = h.P
    p, sag, beak, lod = P["curve"], P["sag"], P["beak"], h.lod
    M = 4 if lod else round(9 * P["roof_detail"])
    Dd = yb - ya
    vf, vb = -ovf / Dd, 1 + ovb / Dd
    span = (vb - vf) * Dd
    N = max(2, round(span / (P["stripe"] * (1.7 if lod else 1.0))))

    def Hv(v):
        return H * (1 - sag * math.sin(math.pi * v))

    def Pt(side, v, u, edge=None):
        xw = xa if side < 0 else xb
        half = abs(xw - xr)
        x = xr + side * half * u
        y = ya + v * Dd
        ue = 1 + (ovl if side < 0 else ovr) / half
        if edge == "f":
            y -= beak * max(0.0, 1 - u / ue) ** 2
        elif edge == "b":
            y += 0.35 * beak * max(0.0, 1 - u / ue) ** 2
        z = ze + Hv(v) * _g(u, p)
        if u > 1.0:  # swept eaves: the edge kicks up, most at the front corners
            cb = 1.0 + (1.6 * min(1.0, -v * Dd / max(ovf, 0.1)) if v < 0 else 0.0)
            z += P["flare"] * ((u - 1) / (ue - 1)) ** 2 * cb
        return Vector((x, y, z))

    for side in (-1, 1):
        xw = xa if side < 0 else xb
        half = abs(xw - xr)
        ue = 1 + (ovl if side < 0 else ovr) / half
        us = [ue * (j / M) ** 0.9 for j in range(M + 1)]
        for i in range(N):
            v0, v1 = vf + (vb - vf) * i / N, vf + (vb - vf) * (i + 1) / N
            V = ([Pt(side, v0, u, "f" if i == 0 else None) for u in us] +
                 [Pt(side, v1, u, "b" if i == N - 1 else None) for u in us])
            F = [[j, j + 1, M + 2 + j, M + 1 + j] for j in range(M)]
            h.E(V, F, h.RA if i % 2 == 0 else h.RB, tw, out_dir=(0, 0, 1))
        if lod:
            continue
        # eave fascia + soffit along the side
        dz = Vector((0, 0, -ROOF_T))
        vs = [vf + (vb - vf) * i / N for i in range(N + 1)]
        top = [Pt(side, v, ue, "f" if i == 0 else ("b" if i == N else None)) for i, v in enumerate(vs)]
        low = [t + dz for t in top]
        wal = [Vector((xw, ya + v * Dd, ze - 0.05)) for v in vs]
        V = top + low + wal
        k = N + 1
        fas = [[i, i + 1, k + i + 1, k + i] for i in range(N)]
        sof = [[k + i, k + i + 1, 2 * k + i + 1, 2 * k + i] for i in range(N)]
        h.E(V, fas, h.RB, tw, out_dir=(side, 0, 0))
        h.E(V, sof, TIMBER, tw, out_dir=(0, 0, -1))
        # front and back verge: bargeboard ribbon and soffit
        for v, edge, yw, sgn in ((vf, "f", ya, -1), (vb, "b", yb, 1)):
            top = [Pt(side, v, u, edge) for u in us]
            low = [t + Vector((0, 0, -0.3)) for t in top]
            wal = [Vector((t.x, yw, ze + Hv(0 if edge == "f" else 1) * _g(u, p) - ROOF_T)) for t, u in zip(top, us)]
            V = top + low + wal
            k = M + 1
            h.E(V, [[i, i + 1, k + i + 1, k + i] for i in range(M)], TIMBER, tw, out_dir=(0, sgn, 0))
            h.E(V, [[k + i, k + i + 1, 2 * k + i + 1, 2 * k + i] for i in range(M)], TIMBER, tw, out_dir=(0, 0, -1))

    # gable end walls (fan from the middle of the eave line: the concave shape is star-shaped from there)
    for yw, v, is_front in ((ya, 0.0, True), (yb, 1.0, False)):
        prof = []
        for side in (-1, 1):
            xw = xa if side < 0 else xb
            half = abs(xw - xr)
            us = [j / M for j in range(M + 1)]
            pts = [Vector((xr + side * half * u, yw, ze + Hv(v) * _g(u, p) - ROOF_T * 0.6)) for u in us]
            prof += (list(reversed(pts)) if side < 0 else pts[1:])
        c = Vector((xr, yw, ze))
        V = [c] + prof
        F = [[0, i, i + 1] for i in range(1, len(prof))]
        h.E(V, F, h.WALL, tw, out_dir=(0, -1 if is_front else 1, 0))
        if not is_front:
            continue
        # attic window and king post on the front gable
        wl = dict(o=Vector((xr, ya, 0)), u=Vector((1, 0, 0)), n=Vector((0, -1, 0)), L=0)
        half = min(xr - xa, xb - xr)
        ww = min(1.3, half * 0.7)
        wh = min(2.2, H * 0.38)
        zc = ze + 0.35 + wh / 2
        gst = P["window_style"] if P["window_style"] != "square" else "lancet"
        if half >= 3.1:  # wide gable: a pair below and a small one up in the point
            for sg in (-1, 1):
                h.window(wl, sg * half * 0.36, zc, ww * 0.85, wh, gst, tw, crook=math.radians(h.rng.uniform(-3, 3)))
            wh2 = min(1.3, H * 0.2)
            z2 = zc + wh / 2 + 0.45 + wh2 / 2
            if Hv(0) * _g(0.25, p) > z2 - ze + wh2 / 2 + 0.3:
                h.window(wl, 0, z2, ww * 0.55, wh2, gst, tw, crook=math.radians(h.rng.uniform(-4, 4)))
            ww = half * 0.36 * 2 - ww * 0.85 - 0.9
        elif Hv(0) * _g(ww / 2 / half + 0.08, p) > wh + 0.5:
            h.window(wl, 0, zc, ww, wh, gst, tw, crook=math.radians(h.rng.uniform(-3, 3)))
        if not lod:
            n = Vector((0, -1, 0))
            h.bar((xa + 0.05, ya, ze + 0.12), (xb - 0.05, ya, ze + 0.12), 0.2, 0.09, n, TIMBER, tw)
            zk = ze + 0.35 + wh + 0.35
            if zk < ze + H * 0.8:
                h.bar((xr, ya, zk), (xr + h.rng.uniform(-0.1, 0.1), ya, ze + Hv(0) * 0.9), 0.18, 0.09, n, TIMBER, tw,
                      ends=False)
            for side in (-1, 1):
                xw = xa if side < 0 else xb
                h.bar((xw - side * 0.35, ya, ze + 0.25), (xr + side * (ww / 2 + 0.35), ya, ze + H * 0.42), 0.16,
                      0.09, n, TIMBER, tw, ends=False)
        # curled finial on the front end of the ridge
        tip = Pt(1, vf, 0, "f")
        bend = P["tip_bend"]
        a = math.radians(P["tip_dir"])
        d = Vector((math.sin(a), -math.cos(a), 0))
        L = 1.0 + 0.4 * bend
        pts = [tip + Vector((0, 0, -0.2)), tip + Vector((0, 0, L * 0.45)) + d * bend * 0.08,
               tip + Vector((0, 0, L * 0.8)) + d * bend * 0.35, tip + Vector((0, 0, L)) + d * bend * 0.75,
               tip + Vector((0, 0, L * 0.92)) + d * bend * 1.0]
        if lod:
            pts = pts[::2]
        h.horn(pts, 0.11, 0.015, 4 if lod else 6, IRON, tw)

    # ridge roll
    vs = [vf + (vb - vf) * i / N for i in range(N + 1)]
    ridge_pts = [Pt(1, v, 0, "f" if i == 0 else ("b" if i == N else None)) + Vector((0, 0, 0.04))
                 for i, v in enumerate(vs)]
    h.horn(ridge_pts if not lod else ridge_pts[::max(1, N // 2)], 0.1, 0.1, 4, h.RB, tw)
    # dormers on the side slopes: a little gabled box with a window, its back buried in the roof
    for side, v in dormer_spots:
        xw = xa if side < 0 else xb
        half = abs(xw - xr)
        uf, ui = 0.7, 0.18
        yc = ya + v * Dd
        dw = min(1.6, Dd * 0.22)
        zf = ze + Hv(v) * _g(uf, p)
        zde = zf + 1.35
        zdr = zde + dw * 0.75
        if ze + Hv(v) * _g(ui, p) < zdr + 0.25:
            continue
        xf, xi = xr + side * half * uf, xr + side * half * ui
        y0d, y1d = yc - dw / 2, yc + dw / 2
        V = [(xf, y0d, zf - 0.3), (xf, y1d, zf - 0.3), (xf, y1d, zde), (xf, yc, zdr), (xf, y0d, zde)]
        h.E(V, [[0, 1, 2, 3, 4]], h.WALL, tw, out_dir=(side, 0, 0))
        for yy, sg in ((y0d, -1), (y1d, 1)):
            V = [(xf, yy, zf - 0.3), (xi, yy, zf - 0.3), (xi, yy, zde), (xf, yy, zde)]
            h.E(V, [[0, 1, 2, 3]], h.WALL, tw, out_dir=(0, sg, 0))
        ns = 1 if lod else 3
        xo = xf + side * 0.3
        for sg in (-1, 1):
            for k in range(ns):
                xa_, xb_ = xo + (xi - xo) * k / ns, xo + (xi - xo) * (k + 1) / ns
                ye = yc + sg * (dw / 2 + 0.25)
                V = [(xa_, yc, zdr + 0.05), (xb_, yc, zdr + 0.05), (xb_, ye, zde - 0.2), (xa_, ye, zde - 0.2)]
                h.E(V, [[0, 1, 2, 3]], h.RA if k % 2 == 0 else h.RB, tw, out_dir=(0, sg, 1))
        wl = dict(o=Vector((xf, yc, 0)), u=Vector((0, -side, 0)), n=Vector((side, 0, 0)), L=0)
        h.window(wl, 0, zf + 0.75, min(0.75, dw * 0.5), 1.0, "lancet", tw, frame=not lod)

    out = []
    for side, u, v in chimney_spots:
        xw = xa if side < 0 else xb
        half = abs(xw - xr)
        out.append((xr + side * half * u, ya + v * Dd, ze + Hv(v) * _g(u, p)))
    return out


def _hat(h, cx, cy, rx, ry, ze, H, tw, sq=4.0, sectors=16, rows=7, bend=None, eyes=0, wall_rect=None, band=False):
    """Witch hat: a squircle skirt that rounds off as it rises, concave sweep, bent and flopped tip."""
    P = h.P
    p, lod = 1 + (P["curve"] - 1) * 0.55, h.lod
    S = max(6, sectors // 2 if lod else round(sectors * P["roof_detail"]))
    S += S % 2
    R = max(3, rows - 3 if lod else round(rows * P["roof_detail"]))
    bvec = bend if bend is not None else Vector((0, 0, 0))
    req = (rx + ry) / 2

    def ring_pt(th, t):
        c, s = math.cos(th), math.sin(th)
        qx = rx * math.copysign(abs(c) ** (2 / sq), c)
        qy = ry * math.copysign(abs(s) ** (2 / sq), s)
        w = min(1.0, t * 2.2)
        bx, by = qx + (req * c - qx) * w, qy + (req * s - qy) * w
        k = (1 - t) ** p
        off = bvec * (t ** 3)
        z = ze - 0.25 * (1 - t) ** 3 + H * t - bvec.length * 0.25 * t ** 6
        return Vector((cx + bx * k + off.x, cy + by * k + off.y, z))

    ts = [j / R for j in range(R + 1)]
    for i in range(S):
        th0, th1 = math.tau * i / S - math.pi / 2, math.tau * (i + 1) / S - math.pi / 2
        V = []
        for t in ts[:-1]:
            V += [ring_pt(th0, t), ring_pt(th1, t)]
        V.append(ring_pt(0, 1.0))
        F = [[2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2] for j in range(R - 1)]
        F.append([2 * (R - 1), 2 * (R - 1) + 1, 2 * R])
        thm = (th0 + th1) / 2
        h.E(V, F, h.RA if i % 2 == 0 else h.RB, tw, out_dir=(math.cos(thm), math.sin(thm), 0.4))
    if not lod and wall_rect is not None:
        hx, hy = wall_rect
        V, F = [], []
        for i in range(S + 1):
            th = math.tau * i / S - math.pi / 2
            c, s = math.cos(th), math.sin(th)
            f = min(hx / abs(c) if abs(c) > 1e-6 else 1e9, hy / abs(s) if abs(s) > 1e-6 else 1e9)
            e = ring_pt(th, 0.0)
            V += [Vector((e.x, e.y, e.z - ROOF_T)), Vector((cx + c * f, cy + s * f, ze - 0.05))]
        F = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(S)]
        h.E(V, F, TIMBER, tw, out_dir=(0, 0, -1))
    # a hat band with a buckle, low on the crown
    if band and not lod:
        tb0, tb1 = 0.1, 0.17
        V, F = [], []
        for i in range(S + 1):
            th = math.tau * i / S - math.pi / 2
            a0, a1 = ring_pt(th, tb0), ring_pt(th, tb1)
            rad = Vector((math.cos(th), math.sin(th), 0)) * 0.07
            V += [a0 + rad, a1 + rad, a0, a1]
        for i in range(S):
            q = 4 * i
            F += [[q, q + 4, q + 5, q + 1], [q + 2, q + 6, q + 4, q], [q + 1, q + 5, q + 7, q + 3]]
        h.E(V, F, BAND, tw, out_from=(cx, cy, ring_pt(0, tb0).z - 3))
        th = -math.pi / 2 + 0.5
        c0, c1 = ring_pt(th, tb0 - 0.01), ring_pt(th, tb1 + 0.01)
        nrm = Vector((math.cos(th), math.sin(th), 0))
        tang = Vector((-math.sin(th), math.cos(th), 0))
        bw_ = (c1 - c0).length * 0.6
        for a_, b_ in ((c0 - tang * bw_, c0 + tang * bw_), (c1 - tang * bw_, c1 + tang * bw_),
                       (c0 - tang * bw_, c1 - tang * bw_), (c0 + tang * bw_, c1 + tang * bw_)):
            h.bar(a_ + nrm * 0.07, b_ + nrm * 0.07, 0.14, 0.08, nrm, "gold", tw)
    # tip: a short iron horn continuing the bend, and a bead
    apex = ring_pt(0, 1.0)
    pre = ring_pt(0, 0.93)
    d = (apex - pre).normalized()
    side = bvec.normalized() if bvec.length > 1e-3 else Vector((1, 0, 0))
    pts = [pre, apex, apex + d * 0.5 + side * 0.15, apex + d * 0.75 + side * 0.45 + Vector((0, 0, -0.25))]
    h.horn(pts, 0.07, 0.012, 4 if lod else 5, IRON, tw)
    # round eye windows on the front of the hat
    for e in range(eyes if not lod else 0):
        th = -math.pi / 2 + (0 if eyes == 1 else (-0.32 if e == 0 else 0.32))
        t = 0.24
        c = ring_pt(th, t)
        du = ring_pt(th + 0.02, t) - ring_pt(th - 0.02, t)
        dv = ring_pt(th, t + 0.02) - ring_pt(th, t - 0.02)
        n = du.cross(dv).normalized()
        if n.dot(Vector((math.cos(th), math.sin(th), 0))) < 0:
            n = -n
        uu = du.normalized()
        vv = n.cross(uu).normalized()
        if vv.z < 0:
            vv = -vv
        r = min(0.7, H * 0.08)
        ring = [c + (uu * math.cos(k / 10 * math.tau) + vv * math.sin(k / 10 * math.tau)) * r for k in range(10)]
        h.E([q + n * 0.12 for q in ring], [list(range(10))], WINDOW, tw, out_dir=n)
        ro = [c + (uu * math.cos(k / 10 * math.tau) + vv * math.sin(k / 10 * math.tau)) * (r + 0.16) for k in range(10)]
        V = [q + n * 0.02 for q in ro] + [q + n * 0.2 for q in ro] + [q + n * 0.2 for q in ring]
        F = [[k, (k + 1) % 10, 10 + (k + 1) % 10, 10 + k] for k in range(10)]
        F += [[10 + k, 10 + (k + 1) % 10, 20 + (k + 1) % 10, 20 + k] for k in range(10)]
        h.E(V, F, TIMBER, tw, out_from=c - n)
        # a little hood over the eye
        h.bar(c + vv * (r + 0.2) - uu * (r + 0.2), c + vv * (r + 0.32) + uu * (r + 0.2), 0.16, 0.35, n, h.RB, tw)

    def zat(x, y):
        ratio = min(0.98, math.hypot((x - cx) / rx, (y - cy) / ry))
        t = 1 - ratio ** (1 / p)
        return ze + H * t
    return apex, zat


# ------------------------------------------------------------------ the house

_UP = [  # (key, applies?, change) tried in order while a full-detail house is under budget
    ("shutters", lambda P: P["shutters"] < 0.6, lambda P: P.update(shutters=0.8)),
    ("oriel", lambda P: not P["oriel"], lambda P: P.update(oriel=True)),
    ("dormers", lambda P: P["roof"] != "hat" and P["dormers"] < 2, lambda P: P.update(dormers=P["dormers"] + 1)),
    ("side_windows", lambda P: P["side_windows"] < 2, lambda P: P.update(side_windows=P["side_windows"] + 1)),
    ("hat_windows", lambda P: P["roof"] == "hat" and P["hat_windows"] < 2, lambda P: P.update(hat_windows=2)),
    ("chimneys", lambda P: P["chimneys"] < 2, lambda P: P.update(chimneys=P["chimneys"] + 1)),
    ("porch", lambda P: not P["porch"], lambda P: P.update(porch=True)),
    ("back_detail", lambda P: not P["back_detail"], lambda P: P.update(back_detail=True)),
    ("stripe", lambda P: P["stripe"] > 0.66, lambda P: P.update(stripe=0.62)),
    ("roof_detail", lambda P: P["roof_detail"] < 1.9, lambda P: P.update(roof_detail=P["roof_detail"] + 0.3)),
]
_DOWN = [  # ... and while it is over
    ("back_detail", lambda P: P["back_detail"], lambda P: P.update(back_detail=False)),
    ("turret", lambda P: P["turret"], lambda P: P.update(turret=None)),
    ("stair", lambda P: P["stair"], lambda P: P.update(stair=None)),
    ("side_windows", lambda P: P["side_windows"] > 1, lambda P: P.update(side_windows=P["side_windows"] - 1)),
    ("shutters", lambda P: P["shutters"] > 0, lambda P: P.update(shutters=0.0)),
    ("chimneys", lambda P: P["chimneys"] > 1, lambda P: P.update(chimneys=P["chimneys"] - 1)),
    ("dormers", lambda P: P["dormers"] > 0, lambda P: P.update(dormers=P["dormers"] - 1)),
    ("roof_detail", lambda P: P["roof_detail"] > 1.0, lambda P: P.update(roof_detail=1.0)),
    ("stripe", lambda P: P["stripe"] < 1.0, lambda P: P.update(stripe=1.05)),
    ("side_windows", lambda P: P["side_windows"] > 0, lambda P: P.update(side_windows=0)),
    ("oriel", lambda P: P["oriel"], lambda P: P.update(oriel=False)),
]


def build(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """Build one crooked Hexwood house. See the module docstring for parameters, frame and return value."""
    P = _resolve(params)
    lo, hi = P["budget"] or (0, 1 << 30)
    if P["lod"] == 0 and P["budget"]:
        fixed = set() if P["tune_all"] else set(params)
        for _ in range(12):  # dry runs: count triangles, then add or drop optional dressing
            t = _build(P, x, y, z, yaw, scale, group, dry=True)["tris"]
            steps = _UP if t < lo else _DOWN if t > hi else ()
            step = next((s for s in steps if s[0] not in fixed and s[1](P)), None)
            if step is None:
                break
            step[2](P)
    return _build(P, x, y, z, yaw, scale, group)


def _build(P, x, y, z, yaw, scale, group, dry=False):
    h = _House(P, x, y, z, yaw, scale, group)
    h.dry = dry
    r = h.rng
    lod = P["lod"]
    W, D = P["width"], P["depth"]
    hg, sh = P["ground_h"], P["storey_h"]
    pl, pr = P["party"]
    jf = P["jetty"]
    js = P["jetty_side"]
    jl = 0.0 if (pl or P["stair"] == "left") else js
    jr = 0.0 if (pr or P["stair"] == "right") else js
    ov = P["overhang"]
    form = P["roof"]

    # ---- storeys: as many as fit under the ridge with a steep roof (floors are added, never stretched)
    def top_rect(n):
        k = n - 1
        return (-W / 2 - jl * k, W / 2 + jr * k, -jf * k, D)

    def min_roof(n):
        x0, x1, _, _ = top_rect(n)
        half = (x1 - x0) / 2
        if form == "double":
            half /= 2
        return (1.6 if form != "hat" else 1.6) * half + (0.3 if form == "hat" else 0)

    n = P["storeys"]
    if n is None:
        n = 1
        while n < 4 and hg + n * sh + min_roof(n + 1) <= P["ridge"] + 0.3:
            n += 1
    n = max(1, min(4, int(n)))
    ze = hg + (n - 1) * sh
    H = max(P["ridge"] - ze, min(min_roof(n), max(P["ridge"], 15.0) - ze))   # steep, but never over 15 m unasked
    ridge = ze + H
    twist = math.radians(P["twist"])
    tws = [twist * k for k in range(n)]
    twr = tws[-1]

    # ---- plinth / footing
    foot = P["foot"]
    h.box((-W / 2 - 0.1, -0.1, -foot), (W / 2 + 0.1, D + 0.1, PLINTH), STONE, skip=("-z",))

    # ---- door geometry on the ground front
    dx = max(-W / 2 + DOOR_W / 2 + 0.65, min(W / 2 - DOOR_W / 2 - 0.65, P["door_x"]))
    dl, dr = dx - DOOR_W / 2 - 0.1, dx + DOOR_W / 2 + 0.1   # 3.0 m stays clear between the open leaves
    dtop = PLINTH + DOOR_H
    ddep = max(0.4, min(D - 1.0, P["door_depth"]))
    arch_h = max(0.0, min(0.85, hg - dtop - 0.3))

    walls_info = []
    for k in range(n):
        x0, x1, y0, y1 = top_rect(k + 1)
        zb = PLINTH if k == 0 else hg + (k - 1) * sh
        zt = hg + k * sh
        tw = tws[k]
        skip = ["+z"]
        if k == 0:
            skip += ["-z", "-y"]
        h.box((x0, y0, zb), (x1, y1, zt), h.WALL, tw, skip=skip)
        walls_info.append((k, x0, x1, y0, y1, zb, zt, tw))

    # ground front wall with the door opening and its lit recess
    x0, x1 = -W / 2, W / 2
    V = [(x0, 0, PLINTH), (dl, 0, PLINTH), (dl, 0, hg), (x0, 0, hg),
         (dr, 0, PLINTH), (x1, 0, PLINTH), (x1, 0, hg), (dr, 0, hg),
         (dl, 0, dtop), (dr, 0, dtop)]
    h.E(V, [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 7, 2]], h.WALL, 0, out_dir=(0, -1, 0))
    V = [(dl, 0, PLINTH), (dl, ddep, PLINTH), (dl, ddep, dtop), (dl, 0, dtop),
         (dr, 0, PLINTH), (dr, ddep, PLINTH), (dr, ddep, dtop), (dr, 0, dtop)]
    h.E(V, [[0, 1, 2, 3]], h.WALL, 0, out_dir=(1, 0, 0))
    h.E(V, [[4, 5, 6, 7]], h.WALL, 0, out_dir=(-1, 0, 0))
    h.E(V, [[3, 2, 6, 7]], TIMBER, 0, out_dir=(0, 0, -1))
    h.E(V, [[1, 5, 6, 2]], GLOW, 0, out_dir=(0, -1, 0))
    if ddep >= 1.6:  # the two leaves stand open against the reveals, outside the 3.0 m clear width
        for x_, sg in ((dl, 1), (dr, -1)):
            xa_, xb_ = sorted((x_ - sg * 0.0, x_ + sg * 0.09))
            h.box((xa_, 0.12, PLINTH), (xb_, 1.55, dtop - 0.04), "wood", skip=("-z",))
            if not lod:
                for zz in (PLINTH + 0.7, dtop - 0.7):
                    h.bar((x_ + sg * 0.09, 0.15, zz), (x_ + sg * 0.09, 1.3, zz), 0.1, 0.03, Vector((sg, 0, 0)), IRON,
                          ends=False)
    nrm = Vector((0, -1, 0))
    front0 = h.wall(x0, x1, 0, D, "front")
    if arch_h > 0.2:
        h.E([(dl + 0.15, -0.03, dtop), (dr - 0.15, -0.03, dtop), (dx, -0.03, dtop + arch_h)], [[0, 1, 2]], WINDOW,
            0, out_dir=nrm)
    lean_d = r.uniform(-0.04, 0.04)
    for s in (dl - 0.11, dr + 0.11):
        h.bar((s, 0, PLINTH), (s + lean_d, 0, dtop + 0.05), 0.22, 0.14, nrm, TIMBER, 0, ends=not lod)
    if arch_h > 0.2:
        h.bar((dl - 0.15, 0, dtop), (dx, 0, dtop + arch_h + 0.12), 0.2, 0.14, nrm, TIMBER)
        h.bar((dr + 0.15, 0, dtop), (dx, 0, dtop + arch_h + 0.12), 0.2, 0.14, nrm, TIMBER)
    else:
        h.bar((dl - 0.2, 0, dtop + 0.08), (dr + 0.2, 0, dtop + 0.08), 0.22, 0.14, nrm, TIMBER)
    h.box((dl - 0.3, -0.55, 0), (dr + 0.3, -0.05, PLINTH * 0.5), STONE, skip=("-z",))

    # ---- ground floor openings (windows or shop front) and timbering
    ground_spans = [(dl - 0.35 - x0, dr + 0.35 - x0)]
    zones = [(0.35, dl - 0.45 - x0), (dr + 0.45 - x0, W - 0.35)]
    if P["shop"]:
        for a, b in zones:
            if b - a < 0.9:
                continue
            zl, zh = PLINTH + 0.75, dtop - 0.15
            h.E([front0["o"] + Vector((a, -0.04, zl)), front0["o"] + Vector((b, -0.04, zl)),
                 front0["o"] + Vector((b, -0.04, zh)), front0["o"] + Vector((a, -0.04, zh))], [[0, 1, 2, 3]],
                WINDOW, 0, out_dir=nrm)
            h.box((x0 + a - 0.1, -0.22, PLINTH), (x0 + b + 0.1, 0, zl), TIMBER, skip=("-z", "+y"))
            nm = max(1, round((b - a) / 0.75))
            for i in range(nm + 1):
                s = a + (b - a) * i / nm
                h.bar(front0["o"] + Vector((s, 0, zl)), front0["o"] + Vector((s, 0, zh)), 0.12 if 0 < i < nm else 0.2,
                      0.12, nrm, TIMBER, 0, ends=not lod)
            h.bar(front0["o"] + Vector((a, 0, zh + 0.05)), front0["o"] + Vector((b, 0, zh + 0.05)), 0.18, 0.12, nrm,
                  TIMBER, 0)
            ground_spans.append((a - 0.1, b + 0.1))
        h.box((x0 + 0.15, -0.25, dtop + 0.12), (x1 - 0.15, 0, min(hg - 0.15, dtop + 0.75)), SHOPBOARD,
              skip=("+y",))
    else:
        gw, gh = 0.95, 1.7
        for a, b in zones:
            m = int((b - a + 0.3) // (gw + 0.7))
            for i in range(m):
                s = a + (b - a) * (i + 0.5) / m
                h.window(front0, s, PLINTH + 1.0 + gh / 2 + r.uniform(-0.06, 0.06), gw, gh, P["window_style"], 0)
                ground_spans.append((s - gw / 2 - 0.2, s + gw / 2 + 0.2))
    if not P["shop"]:
        h.timber(front0, PLINTH, hg, ground_spans, 0)

    # ---- upper storeys: windows, timber, jetty brackets
    for (k, x0k, x1k, y0k, y1k, zb, zt, tw) in walls_info:
        faces = ["front"] if k else []
        if not pl:
            faces.append("left")
        if not pr:
            faces.append("right")
        if P["back_detail"]:
            faces.append("back")
        for face in faces:
            wl = h.wall(x0k, x1k, y0k, y1k, face)
            L = wl["L"]
            if face == "front":
                m = P["windows"] or max(1, int((L - 0.6) // 2.2))
                m = max(1, min(m, int((L - 0.4) // 1.25)))
            else:
                m = P["side_windows"]
                m = max(0, min(m, int((L - 0.4) // 1.6)))
            if face == "left" and P["stair"] == "left" and k <= 1:
                m = 0
            if face == "right" and P["stair"] == "right" and k <= 1:
                m = 0
            fh = zt - zb
            ww = min(1.25, L / max(m, 1) * 0.5)
            wh = min(fh * 0.6, ww * 2.2) if k else 1.7
            spans = []
            oriel = P["oriel"] and k == 1 and face == "front" and L >= 5.5
            if oriel:
                ow = min(2.4, L * 0.32)
                _oriel(h, wl, L / 2, zb, zt, ow, tw)
                spans.append((L / 2 - ow / 2 - 0.15, L / 2 + ow / 2 + 0.15))
            for i in range(m):
                s = L * (i + 0.5) / m + r.uniform(-0.12, 0.12)
                if oriel and abs(s - L / 2) < ow / 2 + ww / 2 + 0.35:
                    continue
                zc = (zb + fh * 0.52 if k else PLINTH + 1.0 + wh / 2) + r.uniform(-0.07, 0.07)
                h.window(wl, s, zc, ww, wh, P["window_style"], tw)
                spans.append((s - ww / 2 - 0.2, s + ww / 2 + 0.2))
            if face == "front" or not lod:
                h.timber(wl, zb, zt, spans, tw)
        if k and jf > 0.15 and not lod:
            pw = walls_info[k - 1]
            for s in (x0k + 0.25, x1k - 0.25) + ((0.0,) if x1k - x0k > 8 else ()):
                s = max(pw[1] + 0.2, min(pw[2] - 0.2, s))
                h.bar((s, pw[3], zb - 0.9), (s, y0k + 0.05, zb), 0.18, 0.14, Vector((0, -1, 0.6)), TIMBER, pw[7])

    # ---- roof
    tx0, tx1, ty0, ty1 = top_rect(n)
    ovl = 0.0 if pl else ov
    ovr = 0.0 if pr else ov
    chim_xy = []
    nch = P["chimneys"]
    open_sides = [sd for sd, party in ((-1, pl), (1, pr)) if not party]
    nd = P["dormers"] if form != "hat" and open_sides else 0
    dsp = []
    for i in range(nd):
        sd = open_sides[i % len(open_sides)] if nd > 1 else r.choice(open_sides)
        dsp.append((sd, (0.5 if nd == 1 else (0.35 if i == 0 else 0.62)) + r.uniform(-0.06, 0.06)))
    spots = []
    for _ in range(nch):
        sd, uu, vv = r.choice((-1, 1)), r.uniform(0.3, 0.55), r.uniform(0.25, 0.85)
        if any(sd == d and abs(vv - dv) < 0.25 for d, dv in dsp):
            sd = -sd
        spots.append((sd, uu, vv))
    a = math.radians(P["tip_dir"])
    bdir = Vector((math.sin(a), -math.cos(a), 0))
    if form == "gable":
        xr = (tx0 + tx1) / 2 + P["ridge_shift"] * (tx1 - tx0)
        chim_xy = _gable(h, tx0, tx1, ty0, ty1, ze, H, twr, ovl, ovr, ov + 0.15, ov * 0.6, xr, chimney_spots=spots,
                       dormer_spots=dsp)
    elif form == "double":
        xm = (tx0 + tx1) / 2 + P["ridge_shift"] * 0.5 * (tx1 - tx0)
        Hb = H * 0.8
        tall_left = r.random() < 0.5
        Hl, Hr = (H, Hb) if tall_left else (Hb, H)
        sl = [s for s in spots[: (nch + 1) // 2]]
        sr = [s for s in spots[(nch + 1) // 2:]]
        chim_xy = _gable(h, tx0, xm, ty0, ty1, ze, Hl, twr, ovl, 0.0, ov + 0.15, ov * 0.6, (tx0 + xm) / 2,
                         chimney_spots=sl, dormer_spots=[d for d in dsp if d[0] < 0])
        save = P["beak"]
        P["beak"] = save * 0.7
        chim_xy += _gable(h, xm, tx1, ty0, ty1, ze, Hr, twr, 0.0, ovr, ov, ov * 0.6, (xm + tx1) / 2,
                          chimney_spots=sr, dormer_spots=[d for d in dsp if d[0] > 0])
        P["beak"] = save
    else:
        cx, cy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
        rx, ry = (tx1 - tx0) / 2 + ov + 0.2, (ty1 - ty0) / 2 + ov + 0.2
        _, zat = _hat(h, cx, cy, rx, ry, ze, H, twr, sq=4.0, sectors=28, rows=11, bend=bdir * P["tip_bend"],
                      eyes=P["hat_windows"], wall_rect=((tx1 - tx0) / 2, (ty1 - ty0) / 2), band=P["hat_band"])
        for side, u, v in spots:
            px = cx + side * rx * 0.45 * (0.6 + u)
            py = cy + (v - 0.5) * ry * 0.9
            chim_xy.append((px, py, zat(px, py)))

    # ---- chimneys: stacked crooked segments, cap and pot
    for (cxp, cyp, zr) in chim_xy:
        ch = r.uniform(1.4, 2.4)
        cr = P["crook"]
        segs = 1 if lod else 3
        z0 = zr - 0.7
        hs = (ch + 0.7) / segs
        ox = oy = 0.0
        rz = 0.0
        for sgi in range(segs):
            w = 0.75 - 0.07 * sgi
            h.box((cxp + ox - w / 2, cyp + oy - w / 2 * 0.8, z0), (cxp + ox + w / 2, cyp + oy + w / 2 * 0.8, z0 + hs + 0.02),
                  CHIM, twr, rz=rz, skip=("-z",) + (("+z",) if sgi < segs - 1 else ()))
            z0 += hs
            ox += r.uniform(-0.18, 0.18) * cr
            oy += r.uniform(-0.12, 0.12) * cr
            rz += r.uniform(-0.25, 0.25) * cr
        h.box((cxp + ox - 0.5, cyp + oy - 0.42, z0), (cxp + ox + 0.5, cyp + oy + 0.42, z0 + 0.16), STONE, twr, rz=rz,
              skip=("-z",) if lod else ())
        if not lod:
            for pi in range(2 if r.random() < 0.5 else 1):
                px = cxp + ox + (pi - 0.5) * 0.35 * (1 if pi else -1) * 0.5
                h.box((px - 0.1, cyp + oy - 0.1, z0 + 0.16), (px + 0.1, cyp + oy + 0.1, z0 + 0.16 + r.uniform(0.3, 0.55)),
                      CHIM, twr, rz=r.uniform(-0.3, 0.3) + rz, skip=("-z",))

    # ---- turret at a front corner
    if P["turret"]:
        sg = -1 if P["turret"] == "left" else 1
        rt = 1.25
        tcx = (tx0 if sg < 0 else tx1) + sg * rt * 0.25
        tcy = ty0 - rt * 0.15
        zt0 = hg + 0.2
        zt1 = ze + 1.6
        seg = 6 if lod else 10
        prof = [(rt * 0.45, zt0 - 0.7), (rt, zt0), (rt, zt1)]
        V, F = [], []
        for zi, (rr, zz) in enumerate(prof):
            V += [(tcx + rr * math.cos(i / seg * math.tau), tcy + rr * math.sin(i / seg * math.tau), zz) for i in range(seg)]
        for zi in range(len(prof) - 1):
            F += [[zi * seg + i, zi * seg + (i + 1) % seg, (zi + 1) * seg + (i + 1) % seg, (zi + 1) * seg + i]
                  for i in range(seg)]
        F.append(list(range(seg - 1, -1, -1)))
        h.E(V[:2 * seg], F[:seg], TIMBER, twr, out_from=(tcx, tcy, zt0))
        h.E(V, F[seg:2 * seg], h.WALL, twr, out_from=(tcx, tcy, zt0 + 1))
        for ang in ((-90,) if lod else (-90 + sg * 40, -90 - sg * 25)):
            th = math.radians(ang)
            wl = dict(o=Vector((tcx + rt * math.cos(th), tcy + rt * math.sin(th), 0)),
                      u=Vector((-math.sin(th), math.cos(th), 0)), n=Vector((math.cos(th), math.sin(th), 0)), L=0)
            for zc in ((zt1 - 1.2,) if lod else (zt1 - 1.2, zt1 - 3.6)):
                if zc - 0.6 > zt0:
                    h.window(wl, 0, zc, 0.6, 1.15, "lancet", twr, frame=not lod)
        hb = Vector((math.sin(a + 0.7), -math.cos(a + 0.7), 0))
        _hat(h, tcx, tcy, rt + 0.35, rt + 0.35, zt1, max(3.4, H * 0.62), twr, sq=2.0, sectors=12, rows=6,
             bend=hb * (0.6 + P["tip_bend"] * 0.4), wall_rect=None)

    # ---- awning or porch canopy
    porch_info = None
    if P["porch"]:
        pw0, pw1 = dl - 0.9, dr + 0.9
        pd = 1.8
        h.box((pw0, -pd, -foot * 0.5), (pw1, -0.05, PLINTH), STONE, skip=("-z", "+y"))
        porch_info = ((pw0 + pw1) / 2, -pd / 2, pw1 - pw0, pd)
    if P["awning"]:
        _awning(h, -W / 2 + 0.15, W / 2 - 0.15, hg - 0.3, 1.7, 0.75)
    elif P["porch"]:
        zt = hg - 0.15
        zl = max(dtop + 0.45, zt - 0.6)
        for s in (pw0 + 0.15, pw1 - 0.15):
            h.bar((s, -pd + 0.15, PLINTH), (s + r.uniform(-0.06, 0.06), -pd + 0.15, zl), 0.18, 0.18,
                  Vector((0, -1, 0)), TIMBER, 0, ends=False, back=True)
        _awning(h, pw0 - 0.15, pw1 + 0.15, zt, pd + 0.3, zt - zl + 0.05, valance=False)

    # ---- outside stair to a first-floor door
    upper = None
    if P["stair"] and n >= 2:
        upper = _stair(h, -1 if P["stair"] == "left" else 1, W, D, hg, tws[1])

    # ---- lantern bracket
    lantern = lantern_light = None
    if P["lantern"]:
        sg = -1 if P["lantern"] == "left" else 1
        s = (dl - 0.75) if sg < 0 else (dr + 0.75)
        s = max(-W / 2 + 0.3, min(W / 2 - 0.3, s))
        zb = hg - 0.55
        arm = 1.0
        if lod:
            h.bar((s, 0, zb), (s, -arm, zb), 0.06, 0.06, Vector((0, 0, 1)), IRON)
            h.box((s - 0.15, -arm - 0.15, zb - 0.75), (s + 0.15, -arm + 0.15, zb - 0.3), LAMP)
        else:
            h.horn([(s, 0.02, zb), (s, -arm * 0.5, zb + 0.06), (s, -arm, zb), (s, -arm - 0.12, zb + 0.12),
                    (s, -arm - 0.05, zb + 0.22)], 0.04, 0.02, 4, IRON)
            h.bar((s, 0, zb - 0.6), (s, -arm * 0.6, zb), 0.04, 0.04, Vector((sg, 0, 0)), IRON, ends=False, back=True)
            h.bar((s, -arm, zb), (s, -arm, zb - 0.2), 0.02, 0.02, Vector((1, 0, 0)), IRON, ends=False, back=True)
            V = [(s + 0.17 * math.cos(i / 6 * math.tau), -arm + 0.17 * math.sin(i / 6 * math.tau), zz)
                 for zz in (zb - 0.72, zb - 0.3) for i in range(6)]
            F = [[i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i] for i in range(6)] + [[5, 4, 3, 2, 1, 0]]
            h.E(V, F, LAMP, 0, out_from=(s, -arm, zb - 0.5))
            V = [(s + 0.24 * math.cos(i / 6 * math.tau), -arm + 0.24 * math.sin(i / 6 * math.tau), zb - 0.3)
                 for i in range(6)] + [(s + 0.04, -arm, zb - 0.06)]
            h.E(V, [[i, (i + 1) % 6, 6] for i in range(6)] + [[5, 4, 3, 2, 1, 0]], IRON, 0,
                out_from=(s, -arm, zb - 0.25))
            h.box((s - 0.12, -arm - 0.12, zb - 0.8), (s + 0.12, -arm + 0.12, zb - 0.72), IRON)
        lantern = h.T((s, -arm, zb - 0.51))
        lantern_light = h.T((s, -arm - 0.3, zb - 0.6))

    # ---- result
    corners = [h.T((cx_, cy_, 0)) for cx_, cy_ in ((-W / 2, 0), (W / 2, 0), (W / 2, D), (-W / 2, D))]
    ctr = h.T((0, D / 2, 0))
    door_pos = h.T((dx, -0.05, PLINTH))
    door_in = h.T((dx, ddep, PLINTH))
    res = dict(
        footprint=(W * scale, D * scale),
        corners=[(c.x, c.y) for c in corners],
        collider=(ctr.x, ctr.y, W * scale, D * scale, yaw),
        height=h.ztop * scale, ridge=ridge * scale, eave=ze * scale, storeys=n,
        door=dict(pos=tuple(door_pos), inside=tuple(door_in), yaw=yaw, width=DOOR_W * scale,
                  height=DOOR_H * scale, floor=door_pos.z),
        upper_door=upper, lantern=tuple(lantern) if lantern else None,
        lantern_light=tuple(lantern_light) if lantern_light else None,
        porch=None, tris=h.tris, params=P,
    )
    if porch_info:
        pc = h.T((porch_info[0], porch_info[1], PLINTH))
        res["porch"] = (pc.x, pc.y, porch_info[2] * scale, porch_info[3] * scale, yaw)
    return res


def _oriel(h, wl, s, zb, zt, ow, tw):
    """A three-sided bay window jutting from an upper front wall, on a corbel, under a striped cap."""
    lod = h.lod
    o, u, n = wl["o"], wl["u"], wl["n"]
    dep = 0.65
    z0, z1 = zb + 0.35, zt - 0.15
    pts = [(-ow / 2, 0.0), (-ow / 2 + 0.4, dep), (ow / 2 - 0.4, dep), (ow / 2, 0.0)]
    P3 = lambda a, d, z: o + u * (s + a) + n * d + Vector((0, 0, z))  # noqa: E731
    ctr = P3(0, dep * 0.4, (z0 + z1) / 2)
    for i in range(3):
        (a0, d0), (a1, d1) = pts[i], pts[i + 1]
        V = [P3(a0, d0, z0), P3(a1, d1, z0), P3(a1, d1, z1), P3(a0, d0, z1)]
        h.E(V, [[0, 1, 2, 3]], h.WALL, tw, out_from=ctr)
        fn = (P3(a1, d1, 0) - P3(a0, d0, 0)).cross(Vector((0, 0, 1))).normalized()
        if fn.dot(P3((a0 + a1) / 2, (d0 + d1) / 2, 0) - P3(0, 0, 0)) < 0:
            fn = -fn
        fl = dict(o=P3(a0, d0, 0), u=(P3(a1, d1, 0) - P3(a0, d0, 0)).normalized(), n=fn,
                  L=(P3(a1, d1, 0) - P3(a0, d0, 0)).length)
        fw = fl["L"]
        h.window(fl, fw / 2, (z0 + z1) / 2 + 0.05, min(0.85, fw * 0.6), (z1 - z0) * 0.62, "lancet", tw,
                 crook=0.0, frame=not lod)
    # corbel below (fan down to a point on the wall) and a striped cap above
    tip = P3(0, 0, z0 - 0.9)
    V = [P3(a, d, z0) for a, d in pts] + [tip]
    h.E(V, [[0, 1, 4], [1, 2, 4], [2, 3, 4]], TIMBER, tw, out_dir=(0, 0, -1))
    top = P3(0, -0.02, z1 + 0.75)
    ring = [P3(a * 1.12, d * 1.25, z1 - 0.05) for a, d in pts]
    for i in range(3):
        h.E([ring[i], ring[i + 1], top], [[0, 1, 2]], h.RA if i % 2 == 0 else h.RB, tw, out_dir=Vector((0, 0, 1)) + n)
    if not lod:
        h.bar(P3(-ow / 2 - 0.1, 0, z0 - 0.05), P3(ow / 2 + 0.1, 0, z0 - 0.05), 0.16, 0.1, n, TIMBER, tw)


def _awning(h, xa, xb, zw, out, drop, valance=True):
    """Striped awning on the ground-floor front: wall line at z = zw, `out` metres deep, `drop` lower at the edge."""
    lod = h.lod
    L = xb - xa
    n = max(2, round(L / (0.55 if not lod else 1.6)))
    for i in range(n):
        s0, s1 = xa + L * i / n, xa + L * (i + 1) / n
        mat = AWN_A if i % 2 == 0 else AWN_B
        sag = lambda s: 0.06 * math.sin(math.pi * (s - xa) / L)  # noqa: E731
        a, b = (s0, -0.02, zw), (s1, -0.02, zw)
        c, d = (s1, -out, zw - drop - sag(s1)), (s0, -out, zw - drop - sag(s0))
        mid = (s0 + s1) / 2
        h.E([a, b, c, d], [[0, 1, 2, 3]], mat, 0, out_dir=(0, -0.6, 1))
        if lod:
            continue
        h.E([a, b, c, d], [[3, 2, 1, 0]], mat, 0)
        if valance:
            e, f = (s1, -out, zw - drop - 0.25 - sag(s1)), (s0, -out, zw - drop - 0.25 - sag(s0))
            g = (mid, -out, zw - drop - 0.48 - sag(mid))
            h.E([d, c, e, g, f], [[0, 1, 2, 3, 4]], mat, 0, out_dir=(0, -1, 0))
    if not lod:
        for s in (xa + 0.2, xb - 0.2):
            h.bar((s, 0, zw - 0.9), (s, -out + 0.1, zw - drop - 0.03), 0.05, 0.05, Vector((1, 0, 0)), IRON, ends=False,
                  back=True)


def _stair(h, sg, W, D, hg, tw1):
    """Outside stair hugging the ground-storey side wall, from the front up to a first-floor door."""
    lod = h.lod
    xs = sg * W / 2
    sw = 1.15
    xin, xout = xs, xs + sg * sw
    nst = math.ceil(hg / 0.22)
    rise = hg / nst
    land = 1.3
    y0 = 0.4
    tread = min(0.3, (D - y0 - land - 0.2) / (nst - 1))
    if tread < 0.18:
        return None
    ylan = y0 + (nst - 1) * tread
    lo, hi = min(xin, xout), max(xin, xout)
    if lod:
        a = (0.5 * (lo + hi), y0, 0)
        V = [(lo, y0, 0), (hi, y0, 0), (hi, ylan, hg), (lo, ylan, hg)]
        h.E(V, [[0, 1, 2, 3]], "wood", 0, out_dir=(0, -0.5, 1))
        h.box((lo, ylan, hg - 0.2), (hi, ylan + land, hg), "wood")
    else:
        for i in range(nst - 1):
            zt = (i + 1) * rise
            h.box((lo, y0 + i * tread, zt - 0.07), (hi, y0 + (i + 1) * tread + 0.03, zt), "wood",
                  rz=h.rng.uniform(-0.03, 0.03), skip=("-x",) if sg > 0 else ("+x",))
        h.box((lo, ylan, hg - 0.18), (hi, ylan + land, hg), "wood")
        n = Vector((sg, 0, 0))
        h.bar((xout, y0 - 0.1, -0.05), (xout, ylan + 0.05, hg - 0.05), 0.3, 0.08, n, TIMBER)
        for yy in (ylan + 0.1, ylan + land - 0.1):
            h.bar((xout - sg * 0.1, yy, 0), (xout - sg * 0.1, yy, hg - 0.18), 0.14, 0.14, n, TIMBER, ends=False, back=True)
        posts = [(y0 + 0.1, rise * 1), (y0 + (nst - 1) * tread * 0.5, hg * 0.5), (ylan + 0.1, hg), (ylan + land - 0.1, hg)]
        for yy, zz in posts:
            h.bar((xout - sg * 0.05, yy, zz), (xout - sg * 0.05, yy, zz + 1.0), 0.08, 0.08, n, TIMBER, ends=False, back=True)
        h.horn([(xout - sg * 0.05, y0 + 0.1, rise + 1.0), (xout - sg * 0.05, ylan + 0.1, hg + 1.0),
                (xout - sg * 0.05, ylan + land - 0.1, hg + 1.0)], 0.05, 0.05, 4, TIMBER)
    # upper door on the first-floor side wall
    yd = ylan + land / 2
    wl = h.wall(-W / 2, W / 2, 0, D, "left" if sg < 0 else "right")
    s = (yd - 0) if sg > 0 else (D - yd)
    nrm = wl["n"]
    V = [h.wp(wl, s - 0.55, hg + 0.02, 0.03), h.wp(wl, s + 0.55, hg + 0.02, 0.03),
         h.wp(wl, s + 0.55, hg + 2.1, 0.03), h.wp(wl, s, hg + 2.45, 0.03), h.wp(wl, s - 0.55, hg + 2.1, 0.03)]
    h.E(V, [[0, 1, 2, 3, 4]], "wood", tw1, out_dir=nrm)
    h.E([h.wp(wl, s - 0.2, hg + 1.5, 0.05), h.wp(wl, s + 0.2, hg + 1.5, 0.05), h.wp(wl, s + 0.2, hg + 1.9, 0.05),
         h.wp(wl, s - 0.2, hg + 1.9, 0.05)], [[0, 1, 2, 3]], WINDOW, tw1, out_dir=nrm)
    if not lod:
        for a_, b_ in ((V[0], V[4]), (V[1], V[2]), (V[4], V[3]), (V[2], V[3])):
            h.bar(a_ - nrm * 0.03, b_ - nrm * 0.03, 0.14, 0.12, nrm, TIMBER, tw1)
    p = h.T((0.5 * (xin + xout), yd, hg), tw1)
    return dict(pos=tuple(p), yaw=h.yaw + (-math.pi / 2 if sg < 0 else math.pi / 2),
                stair_foot=tuple(h.T((0.5 * (xin + xout), y0 - 0.3, 0))))


# ------------------------------------------------------------------ rows

def row(points, seed=1, ground=None, side="left", count=None, gap=0.0, lod=0, group=None, names=None,
        z=0.0, lean_max=5.0, **common):
    """A run of varied party-walled houses whose fronts stand on the polyline `points` [(x, y), ...].

    side    "left" | "right": the houses stand on that side of the line as walked from points[0], facing it.
    ground  callback (x, y) -> z (e.g. nk.ground). Each house's floor sits at the ground under its door and
            its stone footing reaches down to the lowest corner, so a slope gives stepped bases. None = flat z.
    count   stop after this many houses (default: fill the line).
    gap     metres between houses (0 = shared party walls; neighbours lose side windows, side jetty, overhang).
    names   preset names to draw from (default all five); each house varies its preset by the seed.
    common  parameters forced on every house (e.g. palette="plum", lod=1 is `lod`).
    Houses in one run share their sideways lean so party walls stay together; they differ in forward lean,
    width, depth, ridge, roof and dressing. Returns the list of build() dicts in order along the line.
    """
    rng = random.Random(seed * 1009 + 3)
    names = list(names or PRESETS)
    gfun = ground or (lambda _x, _y: z)
    side_lean = rng.uniform(-1, 1) * lean_max * 0.45
    out = []
    plan = []
    for si in range(len(points) - 1):
        a, b = Vector((*points[si], 0)), Vector((*points[si + 1], 0))
        L = (b - a).length
        if L < 6.0:
            continue
        t = (b - a) / L
        s = 0.0
        seg_plan = []
        prev_ridge = None
        while L - s >= 6.0:
            if count is not None and len(plan) + len(seg_plan) >= count:
                break
            name = names[rng.randrange(len(names))]
            p = preset(name)
            w = rng.uniform(6.0, 9.5) if name != "twins" else rng.uniform(8.5, 10.0)
            if L - s - w < 6.0:
                w = min(10.0, L - s) if L - s <= 10.0 else w
            p.update(width=round(w, 2), depth=round(rng.uniform(7.0, 10.0), 2))
            ridge = rng.uniform(11.2, 15.0)
            if prev_ridge is not None and abs(ridge - prev_ridge) < 1.0:
                ridge = ridge + 1.3 if ridge < 13.5 else ridge - 1.3
            prev_ridge = ridge
            fwd = rng.uniform(-0.6, 1.0) * lean_max
            sl = side_lean if side == "left" else -side_lean
            lean = math.hypot(fwd, sl)
            p.update(ridge=round(ridge, 2), storeys=None, lean=lean, lean_dir=math.degrees(math.atan2(sl, fwd)),
                     twist=rng.uniform(-2.0, 2.0), seed=rng.randrange(1 << 20),
                     palette=rng.choice(list(PALETTES)), tip_dir=rng.uniform(-180, 180),
                     door_x=rng.uniform(-0.6, 0.6), lantern=rng.choice(["left", "right"]))
            if rng.random() < 0.35 and name != "shop":
                p["roof"] = rng.choice(["gable", "hat", "double"] if w >= 8.5 else ["gable", "hat"])
            if p["roof"] == "double" and w < 8.5:
                p["roof"] = "gable"
            p["_name"] = name
            p["tune_all"] = True
            p.update(common)
            seg_plan.append((a, t, s, w, p))
            s += w + gap
        plan.append(seg_plan)
    for seg_plan in plan:
        m = len(seg_plan)
        for i, (a, t, s, w, p) in enumerate(seg_plan):
            c = a + t * (s + w / 2)
            if side == "left":
                f = Vector((t.y, -t.x, 0))
                prev_side, next_side = 0, 1
            else:
                f = Vector((-t.y, t.x, 0))
                prev_side, next_side = 1, 0
            yaw = math.atan2(f.x, -f.y)
            party = [False, False]
            if gap <= 0.01:
                party[prev_side] = i > 0
                party[next_side] = i < m - 1
            p["party"] = tuple(party)
            p.pop("_name", None)
            if p["roof"] == "hat" and party[0] and party[1]:
                p["roof"] = "gable"   # a hat skirt would cut into both neighbours
            if p.get("stair") and party[0 if p["stair"] == "left" else 1]:
                p["stair"] = None
            if p.get("turret") and party[0 if p["turret"] == "left" else 1]:
                p["turret"] = None
            # stepped base: floor at the ground under the door, footing down to the lowest corner
            back = -f * p["depth"]
            half = t * (w / 2)
            zs = [gfun(q.x, q.y) for q in (c - half, c + half, c - half + back, c + half + back)]
            zf = gfun(c.x, c.y)
            p["foot"] = max(0.3, zf - min(zs) + 0.4)
            p["lod"] = p.get("lod", lod) if "lod" in common else lod
            out.append(build(c.x, c.y, zf, yaw, 1.0, group, **p))
    return out


# ------------------------------------------------------------------ standalone preview

def _preview(outdir, lod=0):
    """Five presets in a line at y = 0 and a seeded row of eight on a slope at y = 100, under a violet dusk."""
    import bpy
    os.makedirs(outdir, exist_ok=True)
    nk.reset()
    names = list(PRESETS)
    info = {}
    for nm, xx in zip(names, (-40, -20, 0, 20, 40)):
        info[nm] = build(xx, 0, 0, 0.0, seed=11, lod=lod, **preset(nm))
    slope = lambda x, y: max(0.0, (x + 34) * 0.1) if y > 60 else 0.0  # noqa: E731  ~6 deg climbing east
    rowres = row([(-32, 100), (40, 100)], seed=4, ground=slope, side="left", count=8, lod=lod)
    V, F = [], []
    ys = (-40, 60, 60.01, 125)
    for yy in ys:
        for i in range(51):
            xx = -75 + i * 3
            V.append((xx, yy, slope(xx, yy)))
    for jj in range(len(ys) - 1):
        for i in range(50):
            a = jj * 51 + i
            F.append([a, a + 1, a + 52, a + 51])
    nk.add(V, F, "cobble")
    tris = nk.build()
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w")
    sc.world = w
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.42, 0.13, 0.42, 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.05, 0.025, 0.14, 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    for rot, e, col in (((60, 0, 25), 1.1, (1.0, 0.7, 0.9)), ((70, 0, -130), 0.6, (0.5, 0.55, 1.0))):
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.color = e, col
        sun.rotation_euler = [math.radians(v) for v in rot]
        sc.collection.objects.link(sun)
    for i in list(info.values()) + rowres:
        if i["lantern_light"]:
            L = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT"))
            L.data.energy, L.data.color = 150, (1.0, 0.6, 0.25)
            L.location = i["lantern_light"]
            sc.collection.objects.link(L)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1920, 820
    tag = f"_lod{lod}" if lod else ""
    views = {
        "front": ((0, -70, 5), (0, 0, 8.5), 24),
        "three_quarter": ((-48, -50, 14), (2, 2, 7), 30),
        "top": ((0, 2, 110), (0, 2.01, 0), 36),
        "row": ((-26, 80, 3.5), (6, 100, 11), 20),
        "row_front": ((0, 38, 9), (0, 100, 13), 30),
        "silhouette": ((0, -100, 1.0), (0, 0, 10), 50),
    }
    for vname, (pos, tgt, lens) in views.items():
        cam.location = pos
        cam.data.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(outdir, f"hexhouse_{vname}{tag}.png")
        bpy.ops.render.render(write_still=True)
    lines = []
    for nm in names:
        i = info[nm]
        lines.append(f"{nm}: {i['tris']} tris, {i['footprint'][0]:.1f}x{i['footprint'][1]:.1f} m, "
                     f"ridge {i['ridge']:.2f}, top {i['height']:.2f}, storeys {i['storeys']}, door {i['door']['pos']}, "
                     f"lantern {i['lantern']}")
    for k, i in enumerate(rowres):
        lines.append(f"row{k}: {i['tris']} tris, {i['footprint'][0]:.1f}x{i['footprint'][1]:.1f}, "
                     f"ridge {i['ridge']:.2f}, roof {i['params']['roof']}, party {i['params']['party']}, "
                     f"foot {i['params']['foot']:.2f}, floor {i['door']['floor']:.2f}")
    lines.append(f"scene total {tris}")
    with open(os.path.join(outdir, f"hexhouse_stats{tag}.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__" and "--preview" in sys.argv:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv
    d = argv[argv.index("--preview") + 1] if argv.index("--preview") + 1 < len(argv) else os.path.join(
        nk.PREVIEW_DIR, "hexhouse")
    _preview(d, lod=int(argv[argv.index("--lod") + 1]) if "--lod" in argv else 0)
