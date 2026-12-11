"""asset_ship: one parametric wooden-hull generator for Siren's Lagoon (and the hub's canal).

    ship(x, y, z, yaw=0.0, scale=1.0, group=None, **params)          -> dict   full-rigged galleon, walkable decks
    wreck(x, y, z, yaw=0.0, scale=1.0, group=None, **params)         -> dict   the same hull, half sunk and broken
    rowboat(x, y, z, yaw=0.0, scale=1.0, group=None, **params)       -> dict   4..6 m rowing boat
    lantern_boat(x, y, z, yaw=0.0, scale=1.0, group=None, **params)  -> dict   flat canal boat under paper lanterns
    build(x, y, z, yaw=0.0, scale=1.0, group=None, kind="ship", **params)     the ASSETS.md entry point
    register(info)   optional: turn a ship's returned walk data into nk.walk surfaces and colliders

(x, y, z): z is ALWAYS THE WATERLINE (water surface), (x, y) midships. Facing (nk convention): yaw 0 = the
BOW points SOUTH (-Y); yaw pi = bow north (the Lagoon's east quay). Local +X is the PORT side (the viewer's
right looking at the bow), so with yaw pi the starboard side faces east. Nothing here adds colliders, marks
or walk surfaces: ship() RETURNS them (world coordinates) and register(info) is there for the land to use.

ship() parameters (ranges; every dimension below derives from them, counts add parts rather than stretch):
  length 18..44 (32)       hull length stem to transom at the rail, without beakhead and bowsprit
  beam   L/4.2..L/2.8 (L/3.4)   draught 1..0.12L (0.09L)   freeboard 1.6..3.6 (2.6): waist deck above water
  sheer 0..1.5 (0.6)       rise of the wales and rails towards the ends (m)
  tumble 0..0.35 (0.2)     tumblehome: how much the sides lean in above the widest point (castles more)
  bow_rake 0..0.12L, stern_rake 0..0.08L     overhang of stem and counter
  qd_len 0.2..0.4L (0.3L), qd_h 1.8..2.8 (2.3)       quarterdeck length and rise above the waist
  poop_len 0 | 0.08..0.2L (0.14L), poop_h 1.6..2.4 (2.0)  galleon poop (stern castle top; crew only)
  fc_len 0 | 0.12..0.26L (0.2L), fc_h 1.5..2.6 (2.0)      forecastle
  stair_w 1.2..3.6 (3.0)   width of the waist<->quarterdeck and waist<->forecastle stairs (show + mascot)
  bulwark 0.9..1.4 (1.1)   rail height above each deck
  beakhead 0..0.16L (0.1L), bowsprit 0.15..0.4L (0.34L; the jibboom adds 42 %), figurehead "siren" | None
  ports 0..14 per side (8), ports_open True|False, port_glow True|False (lit gun deck)
  masts 1..4 (3), mast_h 0.55..1.0L (0.8L): main truck above water; mast_heights: explicit tuple bow->stern
  yards 2..4 (3) square yards on fore and main (mizzen gets yards-2 plus a spanker)
  sails "set" | "furled" | "tattered" | "none" (set), sail_color "#9c1a33" (crimson), brace -30..30 deg (12)
  emblem "skull" | None (painted on the main course, both faces; no letters), flag "jolly" | "crimson" | None
  crows_nest True, ratlines True (lod 0 only), hatches 0..3 (2), capstan True, wheel True
  gangway ("starboard",) | ("port",) | ("starboard", "port") | (): entry ports cut in the waist bulwark
  gangway_at 0..1 (0.18) position along the free waist, gangway_w 2.0..3.2 (2.6)
  seed (any int), lod 0 (about 25k tris) | 1 (about 8k) | 2 (about 2k): same silhouette
Returns (world coordinates, metres):
  waterline z; waterline_poly 2D hull outline at the waterline; footprint (w, l); height; bounds
  decks [{name, z, poly (3D, convex, fan from poly[0]), guest}]  waist, quarterdeck, forecastle guest=True; poop crew
  stairs [{name, foot, head, width, risers, rise, walk (sloped 3D quad)}]
  rails [{a, b, z0, z1, thick}]  bulwarks (gaps at entry ports), break bulkheads + balustrades, stair cheeks
  posts [{x, y, r, z0, z1}]      masts, capstan, wheel, deck clutter
  gangways {side: {deck, sill, out (2D unit, outward), width, open}}  stage {waist, qd_front}
  stern_lanterns, lanterns [3D glass centres: put lights here], figurehead {pos, facing}, emblem {pos, normal, size}
  crows_nest, mast_tops, bow_tip (bowsprit end), stern (taffrail centre), light_hints, tris
wreck() parameters: length 8..20 (14), beam (L/3.1), pairs 6..12 (9) rib pairs, rib 0.2..0.4 (0.3) thick,
  sunk 0..1 (0.68) fraction of hull depth under water, broken 0..1 (0.5), list_deg -30..30 (8) roll to port,
  heel_deg -12..12 (4) bow-down settling, bed 0.3..3 (0.7) depth of the bed below the water, mast True,
  rocks True, glow False (default: dark, non-emissive timber, the water system lights it; True = opt-in pale
  self-lit timber plus a teal glow disc inside the hull, under the surface), seed, lod 0|1(|2 = 1) -> about 6k | 2k tris
  returns {waterline, footprint, height, ribs_top, mast_top, glow, tris}
rowboat() parameters: length 4..6 (4.6), beam (0.34L), oars "shipped" | "rowing" | None, lantern True,
  bench_for_two False (cushioned stern bench with a back), trim "crimson" | "gold" | material, seed, lod
  -> {lantern (glass centre), seats [..], bow, stern, waterline, footprint, tris}   about 500..750 tris
lantern_boat() parameters: length 4..6.5 (5.2), beam (0.3L), lanterns 2..7 (5) paper lanterns on a bowed cane,
  colors tuple of hex, seat material, seed, lod  -> {lanterns [..], seat, footprint, tris}   about 500..800 tris
Preview: blender -b --factory-startup -P blender/scripts/asset_ship.py -- --preview <dir>
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import asset_common as A  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

V = Vector
PI, TAU = math.pi, math.tau
Z = V((0, 0, 1))

# ------------------------------------------------------------------ materials
HULL = nk.mat_def("ship_hull", "#1f2236", 0.6, 0.0)               # tarred, navy-black topsides
BOTTOM = nk.mat_def("ship_bottom", "#3b2b22", 0.85, 0.0)           # weathered underbody
TIMBER = nk.mat_def("ship_timber", "#7a5c44", 0.8, 0.0)            # weathered planking, bulwark insides
DECKM = nk.mat_def("ship_deck", "#9a7d60", 0.85, 0.0)              # salt-bleached deck planks
SPAR = nk.mat_def("ship_spar", "#5e4130", 0.7, 0.0)
DARK = "wood_dark"
CRIMSON = nk.mat_def("ship_crimson", "#9b1b32", 0.55, 0.0)
GOLD = "gold"
IRON = "iron"
BLACK = "black"
PANE = nk.mat_def("ship_gallery_pane", "#ffd690", 0.4, 0.0, "#ffa94a", 4.0)   # lit stern / cabin windows
LAMP = nk.mat_def("ship_lantern_glass", "#fff0c8", 0.3, 0.0, "#ffc060", 8.0)
PORTGLOW = nk.mat_def("ship_port_glow", "#ff9a4a", 0.6, 0.0, "#ff7a2a", 1.6)
TAR = nk.mat_def("ship_tarred_rope", "#2a2018", 0.9, 0.0)
ROPE = nk.mat_def("ship_rope", "#a88a60", 0.9, 0.0)
BONE = nk.mat_def("ship_emblem_bone", "#efe4cc", 0.6, 0.0, "#efe4cc", 0.12)
FLAGBLACK = nk.mat_def("ship_flag_black", "#141018", 0.9, 0.0)
# wreck timber: dark, waterlogged and NOT emissive (lagoon review r2 finding 6: "a glowing green cage").
# The game colours a surface from its NAME (docs/materials/AUTHORING.md), not from the colour given here. The old
# names were mapped by web/src/materials/table.json to pale tints (ship_wreck_wood -> boardwalk_lagoon_weathered,
# ship_barnacle -> plain__c596f5a, a grey mint), so the wreck rendered as mint-green planks. It now uses the
# hull's own dark timber family (the `dark` role of planks_lagoon; the crusted part mossy and worn).
def _wreck_mat(moss=None, wear=None):
    try:
        import nkmat
        return nkmat.get("planks", land="lagoon", variant="dark", moss=moss, wear=wear)
    except Exception:  # noqa: BLE001
        return nk.mat_def("planks_lagoon_dark" + ("__m%d_w%d" % (round(moss * 100), round(wear * 100)) if moss else ""),
                          "#33261f", 0.92, 0.0)


WRECKWOOD = _wreck_mat()                                                 # tarry oak above the water
BARNACLE = _wreck_mat(moss=0.55, wear=0.7)                               # blackened, weedy, crusted timber at and under it
BARNPALE = nk.mat_def("ship_barnacle_pale", "#8f8a78", 0.9, 0.0)
WEED = nk.mat_def("ship_weed", "#1f3d2c", 0.9, 0.0)
# opt-in (glow=True): the old pale, faintly self-lit timber and the teal disc of lit water inside the hull
WRECKWOOD_LIT = nk.mat_def("ship_wreck_wood_lit", "#6b6248", 0.92, 0.0, "#2a6a52", 0.25)
BARNACLE_LIT = nk.mat_def("ship_barnacle_lit", "#58705a", 0.95, 0.0, "#1f7a5c", 0.35)
WEED_LIT = nk.mat_def("ship_weed_lit", "#2e6a48", 0.85, 0.0, "#1c5a3a", 0.5)
GLOW = nk.mat_def("ship_wreck_glow", "#3fd8d0", 0.4, 0.0, "#2bd0c8", 0.9)
CUSHION = "velvet_red"


def sail_mat(color):
    c = color.lstrip("#").lower()
    return nk.mat_def(f"ship_sail_{c}", "#" + c, 0.88, 0.0, "#" + c, 0.16)


def paper_mat(color):
    c = color.lstrip("#").lower()
    return nk.mat_def(f"ship_paper_{c}", "#" + c, 0.6, 0.0, "#" + c, 3.5)


# ------------------------------------------------------------------ local helpers
def P(u, v, z):
    """Ship frame -> asset local: u forward (toward the bow = local -Y), v to port (+X), z up from the waterline."""
    return V((v, -u, z))


def _ss(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _lerp(a, b, t):
    return a + (b - a) * t


def _mesh(vs, faces, mat, smooth=False, two=False):
    if not faces:
        return
    nk.add(vs, faces, mat, None, smooth)
    if two:
        nk.add(vs, [f[::-1] for f in faces], mat, None, smooth)


def _newell(vs, f):
    n = V((0, 0, 0))
    for i in range(len(f)):
        p, q = vs[f[i]], vs[f[(i + 1) % len(f)]]
        n.x += (p.y - q.y) * (p.z + q.z)
        n.y += (p.z - q.z) * (p.x + q.x)
        n.z += (p.x - q.x) * (p.y + q.y)
    return n


def poly(pts, mat, out=None, two=False):
    vs = [V(p) for p in pts]
    f = list(range(len(vs)))
    if out is not None and _newell(vs, f).dot(V(out)) < 0:
        f = f[::-1]
    _mesh(vs, [f], mat, False, two)


def grid(G, mat, out=None, two=False, smooth=False, matfn=None, skip=None):
    """Quads between consecutive rows/cols of G; out = fixed vector or fn(i, j, centre) to orient the faces."""
    rows, cols = len(G), len(G[0])
    vs = [V(p) for r in G for p in r]
    by = {}
    for i in range(rows - 1):
        for j in range(cols - 1):
            if skip and skip(i, j):
                continue
            f = [i * cols + j, (i + 1) * cols + j, (i + 1) * cols + j + 1, i * cols + j + 1]
            n = (vs[f[2]] - vs[f[0]]).cross(vs[f[3]] - vs[f[1]])
            if n.length < 1e-9:
                continue
            c = (vs[f[0]] + vs[f[2]]) * 0.5
            if out is not None:
                o = out(i, j, c) if callable(out) else V(out)
                if n.dot(o) < 0:
                    f = f[::-1]
            by.setdefault(matfn(i, j, c) if matfn else mat, []).append(f)
    for m, fs in by.items():
        _mesh(vs, fs, m, smooth, two)


def line(pts, r, mat=TAR, sides=3):
    nk.tube([V(p) for p in pts], r, mat, sides=sides)


def ribbon(a, b, h, mat=TAR):
    """A flat vertical strip between two points (ratlines, battens): 2 tris each side."""
    a, b = V(a), V(b)
    d = V((0, 0, h / 2))
    poly([a - d, b - d, b + d, a + d], mat, two=True)


def spar(pts, radii, mat=SPAR, sides=8):
    A.loft([tuple(p) for p in pts], radii, mat, sides=sides, caps=False, smooth=sides > 5)


def panel(c, t, n, w, h, mat, off=0.03, two=False):
    """Rectangle centred on c in the plane spanned by t (horizontal) and z-ish, pushed off along n."""
    c, t, n = V(c), V(t).normalized(), V(n).normalized()
    up = n.cross(t).normalized()
    if up.z < 0:
        up = -up
    q = c + n * off
    poly([q - t * w / 2 - up * h / 2, q + t * w / 2 - up * h / 2, q + t * w / 2 + up * h / 2, q - t * w / 2 + up * h / 2],
         mat, out=n, two=two)


def glint(p, r=0.07, mat="bulb"):
    p = V(p)
    v = [p + V(d) * r for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    nk.add(v, [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]], mat)


def lantern(p, s=1.0, lod=0, glass=LAMP):
    """A ship's lantern standing on p. Returns the glass centre."""
    p = V(p)
    if lod >= 2:
        glint(p + V((0, 0, 0.3 * s)), 0.16 * s, glass)
        return p + V((0, 0, 0.3 * s))
    seg = 6 if lod == 0 else 4
    nk.cyl(0.17 * s, 0.07 * s, p, DARK, seg=seg)
    nk.cyl(0.12 * s, 0.36 * s, p + V((0, 0, 0.07 * s)), glass, seg=seg, r2=0.14 * s, caps=False)
    nk.cyl(0.19 * s, 0.17 * s, p + V((0, 0, 0.43 * s)), GOLD, seg=seg, r2=0.03 * s, caps=False)
    if lod == 0:
        glint(p + V((0, 0, 0.66 * s)), 0.05 * s, GOLD)
    return p + V((0, 0, 0.25 * s))


DET = {
    0: dict(st=44, bow=8, jb=4, jmid=2, jtop=2, wale=4, wales=2, sail=(8, 5), shrouds=5, ratline=0.45, tshrouds=3, lanterns=True,
            baluster=0.34, cannons=True, figure=2, spar=8, win=2, steps=True, anchors=True, gallery=2, flag=(5, 3),
            rail_lamp=4.6),
    1: dict(st=22, bow=4, jb=3, jmid=1, jtop=1, wale=3, wales=1, sail=(4, 3), shrouds=3, ratline=0, tshrouds=2, lanterns=False,
            baluster=0, cannons=False, figure=1, spar=6, win=1, steps=True, anchors=True, gallery=1, flag=(3, 2),
            rail_lamp=0),
    2: dict(st=11, bow=2, jb=2, jmid=0, jtop=1, wale=0, wales=0, sail=(2, 2), shrouds=2, ratline=0, tshrouds=0, lanterns=False,
            baluster=0, cannons=False, figure=0, spar=4, win=0, steps=False, anchors=False, gallery=0, flag=(1, 1),
            rail_lamp=0),
}


# ------------------------------------------------------------------ the hull form (shared by ship and wreck)
class Hull:
    """Half-breadth, keel, sheer, decks and rake of one hull, all as functions of u (m forward of midships)
    and z (m above the waterline)."""

    def __init__(self, length=32.0, beam=None, draught=None, freeboard=2.6, sheer=0.6, tumble=0.2, bow_rake=None,
                 stern_rake=None, bulwark=1.1, stern_width=0.7, bow_bluff=0.6, qd_len=None, qd_h=2.3, poop_len=None,
                 poop_h=2.0, fc_len=None, fc_h=2.0, z_max=0.35, port_z=None):
        L = float(length)
        self.L, self.L2 = L, L / 2
        self.B = beam or L / 3.4
        self.D = draught or 0.09 * L
        self.fb, self.sheer, self.tumble, self.bulwark = freeboard, sheer, tumble, bulwark
        self.bow_rake = 0.07 * L if bow_rake is None else bow_rake
        self.stern_rake = 0.045 * L if stern_rake is None else stern_rake
        self.stern_w, self.bow_bluff, self.zm = stern_width, bow_bluff, z_max
        self.qd_len = 0.3 * L if qd_len is None else qd_len
        self.poop_len = 0.14 * L if poop_len is None else poop_len
        self.fc_len = 0.2 * L if fc_len is None else fc_len
        if self.qd_len <= 0:
            self.poop_len = 0.0
        self.poop_len = min(self.poop_len, self.qd_len * 0.6)
        self.qd_h, self.poop_h, self.fc_h = qd_h, poop_h, fc_h
        self.z_w = freeboard
        self.z_qd = freeboard + qd_h
        self.z_poop = self.z_qd + poop_h
        self.z_fc = freeboard + fc_h
        self.u_qd = -self.L2 + self.qd_len
        self.u_poop = -self.L2 + self.poop_len
        self.u_fc = self.L2 - self.fc_len
        self.ref = freeboard + bulwark
        self.port_z = max(0.55, freeboard - 1.35) if port_z is None else port_z

    # decks
    def deck(self, u):
        if self.poop_len > 0 and u < self.u_poop:
            return self.z_poop
        if self.qd_len > 0 and u < self.u_qd:
            return self.z_qd
        if self.fc_len > 0 and u > self.u_fc:
            return self.z_fc
        return self.z_w

    def deck_s(self, u, e=0.3):
        z = self.z_w
        if self.qd_len > 0:
            z += self.qd_h * _ss((self.u_qd - u) / (2 * e) + 0.5)
        if self.poop_len > 0:
            z += self.poop_h * _ss((self.u_poop - u) / (2 * e) + 0.5)
        if self.fc_len > 0:
            z += self.fc_h * _ss((u - self.u_fc) / (2 * e) + 0.5)
        return z

    def top(self, u):
        t = u / self.L2
        return self.deck_s(u) + self.bulwark + self.sheer * t * t

    def keel(self, u):
        t = u / self.L2
        if t > 0.55:
            return -self.D * (1 - ((t - 0.55) / 0.45) ** 2 * 0.92)
        if t < -0.8:
            return -self.D * (1 - 0.1 * (-t - 0.8) / 0.2)
        return -self.D

    def half(self, u, z):
        t = max(-1.0, min(1.0, u / self.L2))
        kz = self.keel(u)
        if z <= self.zm:
            h = max(0.0, (z - kz) / (self.zm - kz))
            w = 0.1 + 0.9 * math.sin(PI / 2 * h) ** 0.6
        else:
            r = (z - self.zm) / (self.ref - self.zm)
            w = 1 - self.tumble * (r ** 1.5 if r < 1 else 1 + 0.42 * (r - 1))
            w = max(w, 0.42)
        rz = max(0.0, min(1.0, (z - kz) / (self.ref - kz)))
        if t > 0:
            p = 1.8 + 2.2 * self.bow_bluff * rz
            bf = max(0.0, 1 - t ** p) ** 0.5
        else:
            taper = 0.88 - (0.88 - (1 - self.stern_w)) * rz
            bf = 1 - taper * (-t) ** 2.4
        return self.B / 2 * w * bf

    def uoff(self, u, z):
        t = u / self.L2
        kz = self.keel(u)
        rz = max(0.0, (z - kz) / (self.ref - kz))
        if t > 0.6:
            return u + self.bow_rake * ((t - 0.6) / 0.4) ** 2 * min(rz, 1.4) ** 1.2
        if t < -0.72:
            return u - self.stern_rake * ((-t - 0.72) / 0.28) ** 2 * min(rz, 1.6)
        return u

    def pt(self, u, s, z, inset=0.0):
        return P(self.uoff(u, z), s * max(0.02, self.half(u, z) - inset), z)

    def normal(self, u, s, z):
        """Outward horizontal normal of the hull side at (u, z) on side s."""
        a, b = self.pt(u - 0.25, s, z), self.pt(u + 0.25, s, z)
        t = (b - a)
        n = V((t.y, -t.x, 0)) if s > 0 else V((-t.y, t.x, 0))
        if n.length < 1e-6:
            return V((s, 0, 0))
        n.normalize()
        if n.x * s < 0:
            n = -n
        return n

    def tangent(self, u, s, z):
        a, b = self.pt(u - 0.25, s, z), self.pt(u + 0.25, s, z)
        t = b - a
        t.z = 0
        return t.normalized() if t.length > 1e-6 else V((0, -1, 0))

    def levels(self, u, det, band=True):
        """Girth samples (same count at every station): keel .. waterline .. port band .. deck line .. rail."""
        kz, ds, tz = self.keel(u), self.deck_s(u), self.top(u)
        jb = det["jb"]
        zs = [kz * (1 - k / jb) ** 1.25 for k in range(jb)] + [0.0, 0.14]
        hi = ds - 0.13
        if band:
            lo2, hi2 = self.port_z - 0.22, self.port_z + 0.86
            zs += [lo2, hi2]
            lo = hi2
        else:
            lo = 0.14
        for k in range(det["jmid"]):
            zs.append(_lerp(lo, hi, (k + 1) / (det["jmid"] + 1)))
        zs.append(hi)
        for k in range(det["jtop"]):
            zs.append(_lerp(hi, tz, (k + 1) / det["jtop"]))
        return zs

    def stations(self, n, nbow, extra=(), coarse=False):
        us = [-self.L2 + self.L * i / n for i in range(n + 1)]
        us += [self.L2 * (0.8 + 0.2 * (k + 0.5) / nbow) for k in range(nbow)]
        for ub in (self.u_qd if self.qd_len > 0 else None, self.u_poop if self.poop_len > 0 else None,
                   self.u_fc if self.fc_len > 0 else None):
            if ub is not None:
                us += [ub - 0.3, ub + 0.3] if coarse else [ub - 0.3, ub, ub + 0.3]
        us += list(extra)
        us = sorted({round(max(-self.L2, min(self.L2, u)), 4) for u in us})
        return us


# ------------------------------------------------------------------ ship
def _layout(H, p):
    """Derived deck layout: stairs, free waist, masts, furniture positions (u values)."""
    lay = {}
    tread = 0.28

    def flight(dz):
        n = max(2, int(math.ceil(dz / 0.19)))
        return n, dz / n, (n - 1) * tread

    lay["qd_stair"] = flight(H.qd_h) if H.qd_len > 0 else None
    lay["fc_stair"] = flight(H.fc_h) if H.fc_len > 0 else None
    foot_q = H.u_qd + lay["qd_stair"][2] if lay["qd_stair"] else -H.L2 + 1.0
    foot_f = H.u_fc - lay["fc_stair"][2] if lay["fc_stair"] else H.L2 - 3.0
    lay["free"] = (foot_q, foot_f)
    fr = lambda k: _lerp(foot_q, foot_f, k)  # noqa: E731
    fore = H.u_fc + 0.42 * H.fc_len if H.fc_len > 0 else H.L2 * 0.58
    main = fr(0.5)
    if H.poop_len > 0:
        mizzen = H.u_poop + 0.9
    elif H.qd_len > 0:
        mizzen = -H.L2 + 0.42 * H.qd_len
    else:
        mizzen = -H.L2 * 0.62
    bonav = -H.L2 + 0.45 * H.poop_len if H.poop_len > 0 else -H.L2 * 0.84
    n = max(1, min(4, p["masts"]))
    us = {1: [main], 2: [fore, main], 3: [fore, main, mizzen], 4: [fore, main, mizzen, bonav]}[n]
    mh = p["mast_h"]
    ratios = {1: [1.0], 2: [0.92, 1.0], 3: [0.9, 1.0, 0.74], 4: [0.9, 1.0, 0.76, 0.6]}[n]
    hs = list(p["mast_heights"]) if p.get("mast_heights") else [mh * r for r in ratios]
    lay["masts"] = [(u, hs[i] if i < len(hs) else hs[-1]) for i, u in enumerate(us)]
    lay["gangway"] = fr(p["gangway_at"])
    lay["hatch"] = fr(0.9)
    lay["capstan"] = fr(0.7)
    back = H.u_poop if H.poop_len > 0 else -H.L2
    lay["wheel"] = H.u_qd - min(2.3, 0.45 * (H.u_qd - back)) if H.qd_len > 0 else -H.L2 + 2.0
    return lay


def _hull_body(H, det, lay, p, info, rnd):
    lod = p["lod"]
    th = 0.16
    gw = p["gangway_w"]
    gsides = {"port": 1, "starboard": -1}
    gaps = [(gsides[s], lay["gangway"] - gw / 2, lay["gangway"] + gw / 2) for s in p["gangway"] if s in gsides]
    extra = []
    for _, a, b in gaps:
        extra += [a - 0.01, a, b, b + 0.01]
    us = H.stations(det["st"], det["bow"], extra, coarse=lod >= 2)
    band = lod < 2 and H.port_z + 0.86 < H.z_w - 0.3

    def in_gap(u, s):
        return any(s == gs and a <= u <= b for gs, a, b in gaps)

    def top_s(u, s):
        return H.deck(u) + 0.04 if in_gap(u, s) else H.top(u)

    def hull_mat(i, j, c):
        u = -c.y
        if c.z < 0.07:
            return BOTTOM
        ds = H.deck_s(u)
        if ds - 0.14 < c.z < ds + (0.47 if lod == 0 else 9.0):
            return CRIMSON
        return HULL

    # outer shell
    for s in (1, -1):
        rows = []
        for u in us:
            tz = top_s(u, s)
            rows.append([H.pt(u, s, min(z, tz)) for z in H.levels(u, det, band)])
        grid(rows, HULL, out=V((s, 0, 0)), smooth=True, matfn=hull_mat)
    # transom
    lv = H.levels(-H.L2, det, band)
    ring = [H.pt(-H.L2, 1, z) for z in lv] + [H.pt(-H.L2, -1, z) for z in lv[::-1]]
    poly(ring, HULL, out=(0, 1, 0))
    # keel (under water: lod 0/1 only)
    if lod < 2:
        nk.tube([H.pt(u, 1, H.keel(u) - 0.12, inset=10) for u in us if u < H.L2 * 0.97] +
                [P(H.uoff(H.L2, H.keel(H.L2)), 0, H.keel(H.L2) + 0.1)], 0.16, DARK, sides=4)

    # decks, inner bulwarks
    regions = []
    if H.poop_len > 0:
        regions.append(("poop", -H.L2, H.u_poop, H.z_poop))
    if H.qd_len > 0:
        regions.append(("quarterdeck", H.u_poop if H.poop_len > 0 else -H.L2, H.u_qd, H.z_qd))
    regions.append(("waist", H.u_qd if H.qd_len > 0 else -H.L2, H.u_fc if H.fc_len > 0 else H.L2, H.z_w))
    if H.fc_len > 0:
        regions.append(("forecastle", H.u_fc, H.L2, H.z_fc))
    info["_regions"] = regions
    for name, ua, ub, zd in regions:
        uu = [u for u in us if ua - 1e-6 <= u <= ub + 1e-6]
        if uu[0] > ua + 1e-6:
            uu.insert(0, ua)
        if uu[-1] < ub - 1e-6:
            uu.append(ub)
        stern_end = ua <= -H.L2 + 1e-6

        def du(u):
            return th if (stern_end and u <= -H.L2 + 1e-6) else 0.0
        rows = [[P(H.uoff(u, zd) + du(u), -max(0.02, H.half(u, zd) - th), zd),
                 P(H.uoff(u, zd) + du(u), max(0.02, H.half(u, zd) - th), zd)] for u in uu]
        grid(rows, DECKM, out=Z)
        for s in (1, -1):
            rows = []
            for u in uu:
                tz = top_s(u, s)
                zmid = (zd + tz) / 2
                rows.append([H.pt(u, s, zd, th) + V((0, -du(u), 0)), H.pt(u, s, zmid, th) + V((0, -du(u), 0)),
                             H.pt(u, s, max(tz, zd), th) + V((0, -du(u), 0))])
            grid(rows, TIMBER, out=V((-s, 0, 0)))
        poly_ = [P(H.uoff(u, zd) + du(u), max(0.02, H.half(u, zd) - th), zd) for u in uu] + \
                [P(H.uoff(u, zd) + du(u), -max(0.02, H.half(u, zd) - th), zd) for u in uu[::-1]]
        info["decks"].append({"name": name, "z": zd, "poly": poly_, "guest": name != "poop"})
        # rail colliders along both sides (every ~2 m), skipping entry ports
        m_ = max(1, int(round((ub - ua) / 2.0)))
        samp = [_lerp(ua, ub, k / m_) for k in range(m_ + 1)]
        samp = sorted(set(samp + [e for _, a, b in gaps for e in (a, b) if ua < e < ub]))
        for s in (1, -1):
            for a, b in zip(samp, samp[1:]):
                if in_gap((a + b) / 2, s):
                    continue
                pa = P(H.uoff(a, zd), s * (H.half(a, zd) - th - 0.12), zd)
                pb = P(H.uoff(b, zd), s * (H.half(b, zd) - th - 0.12), zd)
                info["rails"].append({"a": pa, "b": pb, "z0": zd - 0.6, "z1": zd + H.bulwark + 0.3, "thick": 0.3})
        if stern_end:
            zt = H.top(-H.L2)
            a, b = H.pt(-H.L2, 1, zd, th) + V((0, -th, 0)), H.pt(-H.L2, -1, zd, th) + V((0, -th, 0))
            c, d = H.pt(-H.L2, -1, zt, th) + V((0, -th, 0)), H.pt(-H.L2, 1, zt, th) + V((0, -th, 0))
            poly([a, b, c, d], TIMBER, out=(0, -1, 0))
            poly([d, c, H.pt(-H.L2, -1, zt), H.pt(-H.L2, 1, zt)], DARK, out=Z)
            info["rails"].append({"a": a + V((0, -0.15, 0)), "b": b + V((0, -0.15, 0)), "z0": zd - 0.6,
                                  "z1": zd + H.bulwark + 0.3, "thick": 0.3})
    # rail cap and the gold moulding on it
    for s in (1, -1):
        rows = [[H.pt(u, s, top_s(u, s), th), H.pt(u, s, top_s(u, s), -0.03)] for u in us]
        grid(rows, DARK, out=Z)
        if det["wale"]:
            nk.tube([H.pt(u, s, top_s(u, s) - 0.04, -0.05) for u in us], 0.06, GOLD, sides=det["wale"])
    # entry-port cheeks
    for s, a, b in gaps:
        for u in (a, b):
            zd = H.deck(u)
            tz = H.top(u)
            poly([H.pt(u, s, zd, th), H.pt(u, s, zd, 0), H.pt(u, s, tz, 0), H.pt(u, s, tz, th)], DARK, two=True)
            q = H.pt(u, s, tz, th / 2)
            nk.box((0.22, 0.22, 0.5), q, DARK)
            nk.sphere(0.13, q + V((0, 0, 0.6)), GOLD, seg=6, rings=4)
            if det["lanterns"]:
                info["lanterns"].append(lantern(q + V((0, 0, 0.5)), 0.8, lod))
    info["_gaps"] = gaps
    info["_us"] = us

    # gold studs along the crimson frieze (lod 0)
    if lod == 0:
        for s in (1, -1):
            u = -H.L2 + 0.9
            while u < H.L2 * 0.88:
                if not in_gap(u, s):
                    z = H.deck_s(u) + 0.16
                    c = H.pt(u, s, z, -0.03)
                    t, nn = H.tangent(u, s, z), H.normal(u, s, z)
                    poly([c - t * 0.16, c - V((0, 0, 0.13)), c + t * 0.16, c + V((0, 0, 0.13))], GOLD, out=nn)
                u += 1.45
    # wales: dark rubbing strake at the water, gold mouldings round the port band, gold deck lines that step
    if det["wale"]:
        for s in (1, -1):
            sl = [u for u in us if u < H.L2 * 0.985]

            def sh(u):
                return H.sheer * 0.5 * (u / H.L2) ** 2
            if det["wales"] > 1:
                nk.tube([H.pt(u, s, 0.38 + sh(u), -0.06) for u in sl], 0.11, DARK, sides=det["wale"])
            if band and det["wales"] > 1:
                for zz in (H.port_z - 0.26, H.port_z + 0.9):
                    nk.tube([H.pt(u, s, zz + sh(u), -0.04) for u in sl], 0.055, GOLD, sides=det["wale"])
            nk.tube([H.pt(u, s, H.deck_s(u) - 0.16, -0.05) for u in sl], 0.075, GOLD, sides=det["wale"])
    return us, gaps


def _breaks(H, det, lay, p, info):
    """Bulkheads at the deck breaks, their balustrades, and the stairs between decks."""
    lod = p["lod"]
    th = 0.16
    sw = p["stair_w"]
    out = []
    if H.qd_len > 0:
        out.append(("qd", H.u_qd, H.z_w, H.z_qd, -1, lay["qd_stair"]))
    if H.poop_len > 0:
        out.append(("poop", H.u_poop, H.z_qd, H.z_poop, -1, None))
    if H.fc_len > 0:
        out.append(("fc", H.u_fc, H.z_w, H.z_fc, 1, lay["fc_stair"]))
    for name, ub, zl, zh, face, flight in out:
        # face = -1: the wall faces the bow (forward = -Y local); +1 faces the stern
        nrm = V((0, -1, 0)) if face < 0 else V((0, 1, 0))
        hl, hh = H.half(ub, zl) - th, H.half(ub, zh) - th
        wall = [P(ub, -hl, zl), P(ub, hl, zl), P(ub, hh, zh), P(ub, -hh, zh)]
        poly(wall, TIMBER, out=nrm)
        nk.tube([P(ub, -hh, zh - 0.06) + nrm * 0.05, P(ub, hh, zh - 0.06) + nrm * 0.05], 0.07, GOLD, sides=4)
        # doors and lit windows either side of the stair (or a centre door on the poop bulkhead)
        doors = [0.0] if flight is None else [-(sw / 2 + 0.95), sw / 2 + 0.95]
        wins = ([-1.3, 1.3, -2.5, 2.5] if flight is None else [-(sw / 2 + 2.25), sw / 2 + 2.25])
        dh = min(2.0, zh - zl - 0.25)
        for v in doors:
            if abs(v) + 0.6 > hl:
                continue
            c = P(ub, v, zl + dh / 2)
            panel(c + V((0, 0, 0.02)), V((1, 0, 0)), nrm, 1.24, dh + 0.12, GOLD, off=0.02)
            panel(c, V((1, 0, 0)), nrm, 1.0, dh - 0.02, DARK, off=0.04)
            if lod < 2:
                panel(c + V((0, 0, dh * 0.28)), V((1, 0, 0)), nrm, 0.5, 0.36, PANE, off=0.05)
        for v in wins:
            if abs(v) + 0.45 > hl or zh - zl < 1.6:
                continue
            c = P(ub, v, zl + (zh - zl) * 0.55)
            panel(c, V((1, 0, 0)), nrm, 0.78, 0.88, GOLD, off=0.02)
            panel(c, V((1, 0, 0)), nrm, 0.6, 0.7, PANE, off=0.04)
        # balustrade on the upper deck edge with the stair opening
        segs = [(-hh, hh)] if flight is None else [(-hh, -sw / 2), (sw / 2, hh)]
        for a, b in segs:
            if b - a < 0.2:
                continue
            pa, pb = P(ub, a, zh), P(ub, b, zh)
            nk.tube([pa + V((0, 0, 1.0)), pb + V((0, 0, 1.0))], 0.06, GOLD, sides=4 if lod < 2 else 3)
            if det["baluster"]:
                nk.tube([pa + V((0, 0, 0.12)), pb + V((0, 0, 0.12))], 0.05, DARK, sides=4)
                n = max(1, int((b - a) / det["baluster"]))
                for k in range(n + 1):
                    q = pa.lerp(pb, k / n)
                    nk.cyl(0.045, 0.9, q + V((0, 0, 0.1)), DARK, seg=4, caps=False)
            else:
                poly([pa, pb, pb + V((0, 0, 0.95)), pa + V((0, 0, 0.95))], DARK, two=True)
            for q in ((pa, pb) if lod < 2 else ()):
                nk.box((0.16, 0.16, 1.08), q, DARK)
                if lod == 0:
                    nk.sphere(0.1, q + V((0, 0, 1.18)), GOLD, seg=6, rings=4)
                elif lod == 1:
                    glint(q + V((0, 0, 1.18)), 0.1, GOLD)
            info["rails"].append({"a": pa, "b": pb, "z0": zl - 0.6, "z1": zh + 1.0, "thick": 0.3})
        if det["lanterns"]:
            for v in (-hh + 0.05, hh - 0.05):
                info["lanterns"].append(lantern(P(ub, v, zh + 1.08), 0.75, lod))
        if flight is None:
            continue
        # the stair: foot on the lower deck, head flush with the upper deck edge
        n, rise, run = flight
        dirn = -face          # +1: foot lies forward of the break (larger u)
        foot_u = ub + dirn * run
        if det["steps"]:
            for k in range(n - 1):
                top = zl + (k + 1) * rise
                d0, d1 = (n - 2 - k) * 0.28, (n - 1 - k) * 0.28
                c = P(ub + dirn * (d0 + d1) / 2, 0, zl)
                nk.box((sw, 0.29, top - zl), c, DECKM)
                if lod == 0:
                    nk.box((sw, 0.05, 0.04), P(ub + dirn * d1 - dirn * 0.03, 0, top - 0.03), GOLD)
        else:
            poly([P(foot_u, -sw / 2, zl), P(foot_u, sw / 2, zl), P(ub, sw / 2, zh), P(ub, -sw / 2, zh)], DECKM, out=Z)
        for s in (1, -1):
            v = s * (sw / 2 + 0.07)
            poly([P(foot_u, v, zl), P(ub, v, zl), P(ub, v, zh + 0.15), P(foot_u, v, zl + 0.25)], DARK, two=True)
            nk.tube([P(foot_u, v, zl + 1.0), P(ub, v, zh + 1.0)], 0.05, GOLD, sides=4 if lod < 2 else 3)
            for q in ((P(foot_u, v, zl), P((foot_u + ub) / 2, v, (zl + zh) / 2)) if lod < 2 else ()):
                nk.box((0.12, 0.12, 1.02), q, DARK)
            if lod == 0:
                nk.sphere(0.09, P(foot_u, v, zl + 1.08), GOLD, seg=6, rings=4)
            info["rails"].append({"a": P(foot_u, v, zl), "b": P(ub, v, zl), "z0": zl - 0.6, "z1": zh + 1.0,
                                  "thick": 0.25})
        w2 = sw / 2 - 0.05
        info["stairs"].append({"name": {"qd": "waist-quarterdeck", "fc": "waist-forecastle"}[name],
                               "foot": P(foot_u, 0, zl), "head": P(ub, 0, zh), "width": sw, "risers": n,
                               "rise": round(rise, 3),
                               "walk": [P(foot_u, -w2, zl), P(foot_u, w2, zl), P(ub, w2, zh), P(ub, -w2, zh)]})
    # poop access for crew: two narrow ladders (not guest routes)
    if H.poop_len > 0 and lod < 2:
        hh = H.half(H.u_poop, H.z_poop) - th
        for s in (1, -1):
            a, b = P(H.u_poop + 0.9, s * (hh - 0.6), H.z_qd), P(H.u_poop + 0.05, s * (hh - 0.6), H.z_poop)
            for o in (-0.25, 0.25):
                line([a + V((o, 0, 0)), b + V((o, 0, 0))], 0.04, DARK, 4)
            for k in range(1, 7):
                q = a.lerp(b, k / 7)
                line([q - V((0.25, 0, 0)), q + V((0.25, 0, 0))], 0.025, DARK, 3)


def _side_dressing(H, det, lay, p, info, rnd):
    """Gun ports, cabin windows along the castles, chain channels, anchors."""
    lod = p["lod"]
    n = p["ports"]
    if n > 0:
        u0, u1 = -H.L2 * 0.66, H.L2 * 0.7
        for s in (1, -1):
            for k in range(n):
                u = _lerp(u0, u1, (k + 0.5) / n)
                z = H.port_z + 0.32
                c = H.pt(u, s, z)
                t, nn = H.tangent(u, s, z), H.normal(u, s, z)
                if lod >= 2:
                    panel(c, t, nn, 0.62, 0.55, PORTGLOW if p["port_glow"] and p["ports_open"] else CRIMSON, off=0.04)
                    continue
                panel(c, t, nn, 0.84, 0.76, GOLD, off=0.03)
                if not p["ports_open"]:
                    panel(c, t, nn, 0.68, 0.6, CRIMSON, off=0.05)
                    continue
                panel(c, t, nn, 0.66, 0.58, PORTGLOW if p["port_glow"] else BLACK, off=0.05)
                # the lid, hinged at the top, propped open
                up = V((0, 0, 1))
                a, b = c + nn * 0.06 + up * 0.32 - t * 0.34, c + nn * 0.06 + up * 0.32 + t * 0.34
                d = (nn * math.sin(1.0) + up * math.cos(1.0)) * 0.62
                poly([a, b, b + d, a + d], CRIMSON, two=True)
                if det["cannons"]:
                    spar([c - nn * 0.2, c + nn * 0.55, c + nn * 0.95], [0.17, 0.13, 0.11], IRON, sides=8)
                    spar([c + nn * 0.88, c + nn * 1.0], [0.15, 0.15], IRON, sides=8)
    # cabin windows along the castle sides
    if det["win"]:
        rows = []
        if H.qd_len > 0:
            rows.append((-H.L2 + 1.6, H.u_qd - 0.7, H.z_w + 1.05, 1.25))
        if H.poop_len > 0:
            rows.append((-H.L2 + 1.4, H.u_poop - 0.5, H.z_qd + 0.95, 1.2))
        if H.fc_len > 0:
            rows.append((H.u_fc + 0.7, H.u_fc + H.fc_len * 0.55, H.z_w + 1.0, 1.3))
        for ua, ub, z, step in rows:
            m = max(1, int((ub - ua) / step))
            for k in range(m + 1):
                u = _lerp(ua, ub, k / m) if m else ua
                for s in (1, -1):
                    c = H.pt(u, s, z)
                    t, nn = H.tangent(u, s, z), H.normal(u, s, z)
                    panel(c, t, nn, 0.74, 0.92, GOLD, off=0.03)
                    panel(c, t, nn, 0.56, 0.74, PANE, off=0.05)
                    if det["win"] > 1:
                        panel(c + V((0, 0, 0.55)), t, nn, 0.86, 0.12, GOLD, off=0.07)
    # chain channels under the shrouds + deadeyes
    if lod < 2:
        for u_m, _h in lay["masts"]:
            for s in (1, -1):
                ua, ub = u_m - 2.1, u_m + 0.9
                um = (ua + ub) / 2
                z = H.top(um) - 0.45
                c = H.pt(um, s, z, -0.2)
                t = H.tangent(um, s, z)
                yaw = math.atan2(-t.x, t.y)
                nk.box((0.4, ub - ua, 0.1), c - V((0, 0, 0.05)), DARK, yaw=yaw)
    # anchors at the bow
    if det["anchors"]:
        u = H.L2 * 0.78
        for s in (1, -1):
            z = H.deck(u) + 0.2
            c = H.pt(u, s, z, -0.55)
            nn = H.normal(u, s, z)
            nk.box((0.22, 0.22, 0.22), H.pt(u, s, z, -0.2), DARK)
            line([c, c - V((0, 0, 2.2))], 0.07, IRON, 4)
            line([c - V((0, 0, 0.2)) - V((0, 0.55, 0)), c - V((0, 0, 0.2)) + V((0, 0.55, 0))], 0.06, IRON, 4)
            arm = [c - V((0, 0, 2.2)) + V((0, math.sin(a) * 0.7, (1 - math.cos(a)) * 0.45)) + nn * 0.05
                   for a in (-1.2, -0.6, 0.0, 0.6, 1.2)]
            line(arm, 0.06, IRON, 4)


def _stern(H, det, lay, p, info):
    """Galleon stern castle: gallery windows on the transom, a stern walk, quarter galleries, crest, lanterns."""
    lod = p["lod"]
    u = -H.L2

    def tp(v, z, off=0.0):
        return P(H.uoff(u, z) - off, v, z)
    zt = H.top(u)
    up_dir = (tp(0, zt) - tp(0, H.z_w)).normalized()
    N = V((0, 1, 0))
    rows = [(H.z_w + 0.5, min(1.2, H.qd_h - 0.6))] if H.qd_len > 0 else [(H.z_w + 0.3, 0.9)]
    if H.poop_len > 0:
        rows.append((H.z_qd + 0.45, min(1.1, H.poop_h - 0.55)))
    # gold mouldings across the transom at each deck line, crimson panel between the rows
    for zz in [H.z_w - 0.15] + [z0 + h + 0.18 for z0, h in rows]:
        hw = H.half(u, zz) - 0.05
        nk.tube([tp(-hw, zz, 0.06), tp(hw, zz, 0.06)], 0.07, GOLD, sides=4)
    for k, (z0, h) in enumerate(rows):
        hw = H.half(u, z0 + h / 2) - 0.35
        if det["win"] == 0:
            poly([tp(-hw, z0, 0.04), tp(hw, z0, 0.04), tp(hw, z0 + h, 0.04), tp(-hw, z0 + h, 0.04)], PANE, out=N)
            continue
        m = max(2, int((2 * hw) / 0.82))
        for i in range(m):
            v = -hw + (i + 0.5) * 2 * hw / m
            zc = z0 + h / 2
            c = tp(v, zc)
            panel(c, V((1, 0, 0)), N, 0.72, h + 0.14, GOLD, off=0.03)
            panel(c, V((1, 0, 0)), N, 0.54, h - 0.06, PANE, off=0.05)
            if det["win"] > 1:
                # arched heads: a small gold half-disc over each light
                cc = c + V((0, 0.06, h / 2 + 0.02))
                pts = [cc + V((math.cos(a) * 0.3, 0, math.sin(a) * 0.18)) for a in (0, 0.8, 1.57, 2.35, PI)]
                poly(pts, GOLD, out=N)
        # stern walk below the upper row
        if k == len(rows) - 1 and det["gallery"] and len(rows) > 1:
            hb = H.half(u, z0 - 0.1) - 0.1
            zf = z0 - 0.12
            a = tp(0, zf, 0)
            nk.box((2 * hb, 0.85, 0.12), a + V((0, 0.42, 0)), DARK)
            nk.tube([tp(-hb, zf + 0.95, 0.82), tp(hb, zf + 0.95, 0.82)], 0.05, GOLD, sides=4)
            for s in (1, -1):
                nk.tube([tp(s * hb, zf + 0.95, 0.82), tp(s * hb, zf + 0.95, 0.0)], 0.05, GOLD, sides=4)
            if det["gallery"] > 1:
                nb = int(2 * hb / 0.3)
                for i in range(nb + 1):
                    q = tp(-hb + 2 * hb * i / nb, zf + 0.12, 0.8)
                    nk.cyl(0.035, 0.83, q, GOLD, seg=4, caps=False)
                for s in (-0.7, 0.0, 0.7):
                    line([tp(s * hb, zf - 0.7, 0.05), tp(s * hb, zf - 0.02, 0.75)], 0.06, GOLD, 4)
    # upper transom: a crimson panel in a gold frame between the last row and the taffrail
    if lod < 2:
        za = rows[-1][0] + rows[-1][1] + 0.32
        zb_ = zt - 0.2
        if zb_ - za > 0.35:
            hw = H.half(u, zb_) - 0.3
            pan = [tp(-hw, za, 0.04), tp(hw, za, 0.04), tp(hw * 0.92, zb_, 0.04), tp(-hw * 0.92, zb_, 0.04)]
            poly(pan, CRIMSON, out=N)
            nk.tube(pan + [pan[0]], 0.05, GOLD, sides=4)
            if lod == 0:
                for e in (-0.55, 0.0, 0.55):
                    c = tp(e * hw, (za + zb_) / 2, 0.07)
                    nk.torus(min(0.3, (zb_ - za) * 0.35), 0.04, c, GOLD, seg=10, sides=3, rot=(PI / 2, 0, 0))
        for s in (1, -1):    # gilded quarter pieces down the transom corners
            zz = [_lerp(H.z_w - 0.4, zt, k / 7) for k in range(8)]
            nk.tube([H.pt(u, s, z, 0.02) + V((0, 0.05, 0)) for z in zz], 0.09, GOLD, sides=4)
    # quarter galleries: lit bays on the stern corners
    if H.qd_len > 0 and det["gallery"] >= 1:
        ua, ub = -H.L2 + 0.35, -H.L2 + min(2.6, H.qd_len * 0.5)
        z0, z1 = H.z_w + 0.15, (H.z_poop - 0.25) if H.poop_len > 0 else H.z_qd + 0.35
        for s in (1, -1):
            zc = (z0 + z1) / 2
            q = [H.pt(ua, s, zc, 0.05), H.pt(ua + 0.5, s, zc, -0.55), H.pt(ub - 0.5, s, zc, -0.55), H.pt(ub, s, zc, 0.05)]
            for i in range(3):
                a, b = q[i], q[i + 1]
                quad = [V((a.x, a.y, z0)), V((b.x, b.y, z0)), V((b.x, b.y, z1)), V((a.x, a.y, z1))]
                poly(quad, HULL, out=V((s, 0, 0)))
            a, b = q[1], q[2]
            t = (b - a).normalized()
            nn = V((s, 0, 0))
            for zz in ([z0 + 0.35 + (z1 - z0) * 0.12, z0 + (z1 - z0) * 0.6] if H.poop_len > 0 else [z0 + 0.4]):
                for f in (0.3, 0.7):
                    c = a.lerp(b, f)
                    c = V((c.x, c.y, zz + 0.4))
                    panel(c, t, nn, 0.62, 0.86, GOLD, off=0.02)
                    panel(c, t, nn, 0.46, 0.7, PANE, off=0.04)
            ctr = (q[1] + q[2]) / 2
            # domed roof and a pendant finial
            nk.cyl(0.95, 0.55, V((ctr.x - s * 0.25, ctr.y, z1)), CRIMSON, seg=6 if lod else 8, r2=0.12)
            nk.sphere(0.12, V((ctr.x - s * 0.25, ctr.y, z1 + 0.65)), GOLD, seg=6, rings=4)
            nk.cyl(0.8, 0.9, V((ctr.x - s * 0.25, ctr.y, z0)), GOLD, seg=6, r2=0.05, rot=(PI, 0, 0))
            for zz in (z0, z1):
                nk.tube([V((pp.x, pp.y, zz)) for pp in q], 0.06, GOLD, sides=4)
    # taffrail crest and stern lanterns
    hw = H.half(u, zt) - 0.1
    ct = tp(0, zt, 0.02)
    crest = [ct + V((math.cos(a) * 1.25, 0, math.sin(a) * 0.95)) for a in [k / 8 * PI for k in range(9)]]
    poly(crest, CRIMSON, out=N, two=True)
    nk.tube(crest, 0.07, GOLD, sides=4)
    if lod < 2:
        glint(ct + V((0, 0.06, 0.45)), 0.22, GOLD)
    spots = [ct + V((0, 0, 0.95)), tp(-hw, zt, 0.0), tp(hw, zt, 0.0)]
    for i, q in enumerate(spots):
        if lod < 2:
            nk.cyl(0.07, 0.5 if i else 0.25, q, GOLD, seg=5)
        g = lantern(q + V((0, 0, 0.5 if i else 0.25)), 1.7 if i == 0 else 1.45, lod)
        info["stern_lanterns"].append(g)
    info["stern"] = tp(0, zt)
    info["light_hints"].append({"pos": tp(0, H.z_w + 1.2, -2.0), "color": "#ffb45a", "intensity": 1.4, "radius": 14})


def _bow(H, det, lay, p, info):
    lod = p["lod"]
    zs = H.z_fc if H.fc_len > 0 else H.z_w
    zb = H.z_w - 0.25
    u_st = H.uoff(H.L2, zb)
    beak = p["beakhead"]
    tip = P(u_st + beak, 0, zb + 0.15)
    if beak > 0.3:
        # knee of the head: a vertical slab from the stem at the water to the beak
        stem = [P(H.uoff(H.L2, z), 0, z) for z in (zb, zb * 0.5, 0.0)]
        lo = P(H.uoff(H.L2, -0.2), 0, -0.2)
        ctrl = P(H.uoff(H.L2, 0.3) + beak * 0.55, 0, 0.2)
        e = P(u_st + beak - 0.45, 0, zb - 0.75)
        curve = [e.lerp(ctrl, k / 4).lerp(ctrl.lerp(lo, k / 4), k / 4) for k in range(5)]
        prof = [stem[0]] + [tip, e] + curve[1:] + [stem[2]]
        for s in (1, -1):
            poly([q + V((s * 0.17, 0, 0)) for q in prof], HULL, out=V((s, 0, 0)))
        nk.tube([tip, e] + curve[1:], 0.07, GOLD, sides=4)
        # beakhead platform + head rails sweeping up to the forecastle
        hb = min(0.9, H.half(H.L2 * 0.92, zb))
        plat = [P(u_st - 0.4, -hb, zb + 0.1), P(u_st - 0.4, hb, zb + 0.1), tip + V((0, 0, -0.05))]
        poly(plat, DECKM, out=Z)
        for s in (1, -1):
            ua = H.L2 * 0.86
            a = H.pt(ua, s, H.top(ua) - 0.7, -0.05)
            m = P(u_st + beak * 0.45, s * hb * 0.75, zb + 0.75)
            line([a, m, tip + V((0, 0, 0.35))], 0.06, GOLD, 4 if lod < 2 else 3)
            line([a - V((0, 0, 0.5)), m - V((0, 0, 0.42)), tip + V((0, 0, 0.05))], 0.05, GOLD, 4 if lod < 2 else 3)
    # figurehead: a gilded siren leaning out over the water
    if p["figurehead"] and det["figure"]:
        f = tip
        fwd = V((0, -1, 0))

        def F(du, dz, dv=0.0):
            return f + fwd * du + V((dv, 0, dz))
        sides = 8 if det["figure"] > 1 else 5
        A.loft([F(0.0, 0.0), F(0.35, 0.55), F(0.55, 1.15), F(0.62, 1.55)], [(0.22, 0.2), (0.26, 0.22), (0.2, 0.17), (0.12, 0.1)],
               GOLD, sides=sides)
        nk.sphere(0.19, F(0.72, 1.78), GOLD, seg=sides, rings=5)
        A.loft([F(0.62, 1.9), F(0.4, 1.7), F(0.25, 1.25)], [(0.2, 0.1), (0.18, 0.08), (0.05, 0.04)], GOLD, sides=4)
        if det["figure"] > 1:
            for s in (1, -1):
                A.loft([F(0.55, 1.4, s * 0.15), F(0.85, 1.75, s * 0.3), F(1.05, 2.1, s * 0.22)], [0.06, 0.05, 0.04], GOLD,
                       sides=4, caps=False)
        A.loft([F(0.0, 0.0), F(-0.1, -0.5), F(0.15, -0.95), F(0.5, -1.0)], [(0.2, 0.18), (0.17, 0.15), (0.11, 0.1), (0.05, 0.05)],
               GOLD, sides=sides)
        fl = F(0.55, -1.0)
        poly([fl, fl + fwd * 0.35 + V((0.3, 0, 0.15)), fl + fwd * 0.25], GOLD, two=True)
        poly([fl, fl + fwd * 0.35 + V((-0.3, 0, 0.15)), fl + fwd * 0.25], GOLD, two=True)
    info["figurehead"] = {"pos": tip, "facing": V((0, -1, 0))}
    # bowsprit and jibboom
    a = P(H.L2 * 0.82, 0, zs + 0.5)
    d = V((0, -math.cos(math.radians(22)), math.sin(math.radians(22))))
    Lb = p["bowsprit"] if p["bowsprit"] is not None else 0.34 * H.L
    b = a + d * Lb
    c = b + d * (0.42 * Lb)
    r0 = 0.0072 * H.L + 0.03
    spar([a, a.lerp(b, 0.5), b], [r0, r0 * 0.9, r0 * 0.7], SPAR, det["spar"])
    spar([a.lerp(b, 0.75), b, c], [r0 * 0.5, r0 * 0.45, r0 * 0.3], SPAR, max(4, det["spar"] - 2))
    if lod < 2:
        nk.torus(r0 * 0.75, 0.05, b, GOLD, seg=8, sides=3, rot=(PI / 2 - math.radians(22), 0, 0))
        line([b - V((0, 0, 0.05)), tip + V((0, 0, 0.3)), c], 0.03, TAR, 3)    # bobstay
    info["_bowsprit"] = (a, b, c)
    info["bow_tip"] = c


def _deck_furniture(H, det, lay, p, info, rnd):
    lod = p["lod"]
    zw = H.z_w
    # hatch grating (flush, walkable: 0.12 coaming)
    if p["hatches"] > 0:
        spots = [(lay["hatch"], zw, 1.5, 1.3)]
        if p["hatches"] > 1 and H.fc_len > 0:
            spots.append((H.u_fc + H.fc_len * 0.18, H.z_fc, 1.0, 1.0))
        if p["hatches"] > 2 and H.qd_len > 0:
            spots.append((H.u_qd - 0.9, H.z_qd, 1.0, 1.4))
        for u, z, lu, lv in spots[:p["hatches"]]:
            nk.box((lv + 0.2, lu + 0.2, 0.12), P(u, 0, z), DARK)
            nk.box((lv, lu, 0.02), P(u, 0, z + 0.12), BLACK)
            if lod == 0:
                for k in range(1, 6):
                    line([P(u - lu / 2, -lv / 2 + lv * k / 6, z + 0.15), P(u + lu / 2, -lv / 2 + lv * k / 6, z + 0.15)],
                         0.03, TIMBER, 3)
                    line([P(u - lu / 2 + lu * k / 6, -lv / 2, z + 0.16), P(u - lu / 2 + lu * k / 6, lv / 2, z + 0.16)],
                         0.03, TIMBER, 3)
    # capstan
    if p["capstan"] and lod < 2:
        c = P(lay["capstan"], 0, zw)
        seg = 10 if lod == 0 else 6
        nk.cyl(0.55, 0.25, c, DARK, seg=seg)
        nk.cyl(0.4, 0.75, c + V((0, 0, 0.25)), TIMBER, seg=seg, r2=0.34)
        nk.cyl(0.52, 0.18, c + V((0, 0, 1.0)), DARK, seg=seg)
        nk.sphere(0.12, c + V((0, 0, 1.25)), GOLD, seg=6, rings=4)
        for k in range(6):
            a = k / 6 * TAU
            line([c + V((0, 0, 1.08)), c + V((math.cos(a) * 1.15, math.sin(a) * 1.15, 1.1))], 0.045, TIMBER, 4)
        info["posts"].append({"c": c, "r": 1.2, "z0": zw - 0.5, "z1": zw + 1.5})
    elif p["capstan"]:
        nk.cyl(0.5, 1.2, P(lay["capstan"], 0, zw), DARK, seg=6)
        info["posts"].append({"c": P(lay["capstan"], 0, zw), "r": 0.7, "z0": zw - 0.5, "z1": zw + 1.5})
    # ship's wheel on the quarterdeck, binnacle before it
    if p["wheel"] and H.qd_len > 0:
        u = lay["wheel"]
        z = H.z_qd
        c = P(u, 0, z)
        nk.box((0.5, 0.35, 0.9), c, DARK)
        hub = c + V((0, 0, 1.25))
        R = 0.72
        if lod < 2:
            nk.torus(R, 0.05, hub, SPAR, seg=16 if lod == 0 else 10, sides=4, rot=(PI / 2, 0, 0))
            for k in range(8):
                a = k / 8 * TAU
                line([hub, hub + V((math.cos(a) * (R + 0.22), 0, math.sin(a) * (R + 0.22)))], 0.03, SPAR, 4)
            nk.sphere(0.1, hub - V((0, 0.06, 0)), GOLD, seg=6, rings=4)
            nk.cyl(0.18, 1.05, c + V((0, 1.3, 0)), DARK, seg=6)
            nk.sphere(0.2, c + V((0, 1.3, 1.15)), GOLD, seg=8, rings=5)
        else:
            nk.cyl(R, 0.1, hub, SPAR, seg=8, rot=(PI / 2, 0, 0))
        info["posts"].append({"c": c, "r": 0.95, "z0": z - 0.5, "z1": z + 2.0})
    # barrels against the waist bulwark near the forecastle stair
    if lod == 0:
        u = lay["free"][1] - 0.7
        for s in (1, -1):
            v = s * (H.half(u, zw) - 0.65)
            for k in range(2):
                q = P(u - k * 0.75, v, zw)
                nk.cyl(0.32, 0.85, q, TIMBER, seg=8, r2=0.3)
                nk.torus(0.33, 0.025, q + V((0, 0, 0.2)), IRON, seg=8, sides=3)
                nk.torus(0.33, 0.025, q + V((0, 0, 0.65)), IRON, seg=8, sides=3)
            info["posts"].append({"c": P(u - 0.37, v, zw), "r": 0.85, "z0": zw - 0.5, "z1": zw + 1.2})
    # rail lanterns along the bulwarks
    if det["rail_lamp"]:
        for name, ua, ub, zd in info["_regions"]:
            m = int((ub - ua) / det["rail_lamp"])
            for k in range(1, m + 1):
                u = _lerp(ua, ub, k / (m + 1))
                for s in (1, -1):
                    if any(s == gs and a - 0.5 <= u <= b + 0.5 for gs, a, b in info["_gaps"]):
                        continue
                    info["lanterns"].append(lantern(H.pt(u, s, H.top(u), 0.08), 0.62, lod))
    # stage anchors
    fq, ff = lay["free"]
    info["stage"] = {"waist": P(_lerp(fq, ff, 0.22), 0, zw),
                     "qd_front": P(H.u_qd - 1.0, 0, H.z_qd) if H.qd_len > 0 else P(fq, 0, zw)}
    info["light_hints"].append({"pos": P(_lerp(fq, ff, 0.3), 0, zw + 4.0), "color": "#ffb45a", "intensity": 1.2,
                                "radius": 14})


def _square_sail(c, YD, BELLY, z_top, z_bot, w_top, w_bot, belly, state, det, mat, rnd):
    cols, rows = det["sail"]
    G = []
    for j in range(rows + 1):
        t = j / rows
        z = _lerp(z_top, z_bot, t)
        w = _lerp(w_top, w_bot, t)
        row = []
        for i in range(cols + 1):
            uu = i / cols * 2 - 1
            bulge = belly * (1 - uu * uu * 0.65) * math.sin(PI * (0.1 + 0.8 * t))
            lift = 0.18 * (z_top - z_bot) * (1 - uu * uu) * 0.35 if j == rows else 0.0
            if state == "tattered" and j == rows:
                lift += rnd.uniform(0.0, 0.3) * (z_top - z_bot)
            row.append(c + YD * (uu * w / 2) + BELLY * bulge + V((0, 0, z + lift)))
        G.append(row)
    holes = set()
    if state == "tattered":
        for j in range(1, rows):
            for i in range(cols):
                if rnd.random() < 0.16:
                    holes.add((j, i))
    grid(G, mat, out=BELLY, two=True, smooth=cols > 2, skip=(lambda j, i: (j, i) in holes) if holes else None)
    if det["sail"][0] > 4:
        line([q + BELLY * 0.03 for q in G[-1]], 0.03, ROPE, 3)
    mid = G[rows // 2][cols // 2] if rows > 1 else (G[0][cols // 2] + G[1][cols // 2]) / 2
    return G, mid


def _emblem(c, YD, N, size, lod=0):
    """Skull and crossbones (shapes only, no lettering) on both faces of a sail at c, normal N."""
    for sg, mat_off in ((1, 0.09 + 0.2 * lod), (-1, 0.09 + 0.2 * lod)):
        n = N * sg
        o = c + n * mat_off
        R = size
        sk = [o + YD * (math.cos(a) * R * 0.5) + V((0, 0, math.sin(a) * R * 0.56 + R * 0.15)) for a in
              [k / 12 * TAU for k in range(12)]]
        poly(sk, BONE, out=n)
        poly([o + YD * (-R * 0.28) + V((0, 0, -R * 0.38)), o + YD * (R * 0.28) + V((0, 0, -R * 0.38)),
              o + YD * (R * 0.32) + V((0, 0, -R * 0.1)), o + YD * (-R * 0.32) + V((0, 0, -R * 0.1))], BONE, out=n)
        for e in ((-1, 1) if lod < 2 else ()):
            q = o + n * 0.02 + YD * (e * R * 0.2) + V((0, 0, R * 0.18))
            poly([q + YD * (math.cos(a) * R * 0.13) + V((0, 0, math.sin(a) * R * 0.15)) for a in
                  [k / 6 * TAU for k in range(6)]], BLACK, out=n)
        q = o + n * 0.02 + V((0, 0, -R * 0.02))
        poly([q + YD * (-R * 0.06), q + YD * (R * 0.06), q + V((0, 0, R * 0.12))], BLACK, out=n)
        for e in (-1, 1):   # crossbones
            a = o + n * 0.01 + YD * (e * R * 0.85) + V((0, 0, -R * 0.95))
            b = o + n * 0.01 + YD * (-e * R * 0.85) + V((0, 0, -R * 0.2))
            d = (b - a).normalized()
            s = n.cross(d).normalized() * R * 0.07
            poly([a - s, b - s, b + s, a + s], BONE, out=n)
            for q in (a, b):
                for k in (-1, 1):
                    poly([q + s * k * 1.6 + d * math.cos(x) * R * 0.08 + s.normalized() * math.sin(x) * R * 0.08
                          for x in [i / 6 * TAU for i in range(6)]], BONE, out=n)


def _rig(H, det, lay, p, info, rnd):
    lod = p["lod"]
    smat = sail_mat(p["sail_color"])
    state = p["sails"]
    br = math.radians(p["brace"])
    YD = V((math.cos(br), math.sin(br), 0))
    BELLY = V((math.sin(br), -math.cos(br), 0))
    masts = []
    main_h = max(h for _, h in lay["masts"])
    nm = len(lay["masts"])
    for idx, (u, hz) in enumerate(lay["masts"]):
        zb = H.deck(u)
        span = hz - zb
        z1, z2 = zb + span * 0.5, zb + span * 0.78
        sc = span / (main_h - H.z_w)
        r0 = (0.009 * H.L + 0.04) * (0.6 + 0.4 * sc)
        base = P(u, 0, zb)
        role = {1: ["main"], 2: ["fore", "main"], 3: ["fore", "main", "mizzen"],
                4: ["fore", "main", "mizzen", "bonav"]}[nm][idx]
        is_main = role == "main"
        sd = det["spar"]
        spar([base - V((0, 0, 0.2)), base + V((0, 0, z1 + 0.9 - zb))], [r0, r0 * 0.78], SPAR, sd)
        spar([P(u, 0, z1 - 0.4), P(u, 0, z2 + 0.8)], [r0 * 0.6, r0 * 0.45], SPAR, max(4, sd - 2))
        spar([P(u, 0, z2 - 0.4), P(u, 0, hz)], [r0 * 0.35, r0 * 0.18], SPAR, max(4, sd - 2))
        if lod == 0:
            nk.sphere(r0 * 0.4, P(u, 0, hz + 0.05), GOLD, seg=6, rings=4)
        else:
            glint(P(u, 0, hz + 0.05), r0 * 0.4, GOLD)
        rt = 0.55 + 0.75 * sc
        nk.cyl(rt, 0.16, P(u, 0, z1), DARK, seg=10 if lod == 0 else 6)
        if lod < 2:
            nk.torus(rt, 0.05, P(u, 0, z1 + 0.5), GOLD, seg=10 if lod == 0 else 6, sides=3)
            for k in range(6 if lod == 0 else 0):
                a = k / 6 * TAU
                line([P(u, 0, z1 + 0.16) + V((math.cos(a) * rt, math.sin(a) * rt, 0)),
                      P(u, 0, z1 + 0.5) + V((math.cos(a) * rt, math.sin(a) * rt, 0))], 0.03, DARK, 3)
            nk.box((rt * 1.3, 0.12, 0.1), P(u, 0, z2), DARK)
            nk.box((0.12, rt * 1.1, 0.1), P(u, 0, z2), DARK)
        if lod == 0:
            nk.torus(r0 * 1.25, 0.05, base + V((0, 0, 0.05)), GOLD, seg=10, sides=3)
            for k in range(3):
                nk.torus(r0 * 0.85, 0.03, base + V((0, 0, 1.5 + k * 2.6)), IRON, seg=8, sides=3)
        info["posts"].append({"c": base, "r": r0 + 0.15, "z0": zb - 0.5, "z1": zb + 2.6})
        info["mast_tops"].append(P(u, 0, hz))
        if is_main and p["crows_nest"]:
            nk.cyl(0.72, 1.1, P(u, 0, z2), DARK, seg=10 if lod == 0 else 6, caps=False)
            nk.cyl(0.72, 0.05, P(u, 0, z2), DARK, seg=10 if lod == 0 else 6)
            if lod < 2:
                nk.torus(0.74, 0.06, P(u, 0, z2 + 1.1), GOLD, seg=10, sides=3)
                nk.torus(0.74, 0.05, P(u, 0, z2 + 0.4), IRON, seg=10, sides=3)
            info["crows_nest"] = P(u, 0, z2 + 0.05)
        masts.append(dict(u=u, zb=zb, z1=z1, z2=z2, hz=hz, r0=r0, rt=rt, sc=sc, role=role))

        # yards and square sails
        ny = p["yards"] if role in ("main", "fore") else (max(0, p["yards"] - 2) if role == "mizzen" else 0)
        if ny:
            zy = [z1 - 0.55, z2 - 0.45]
            if ny >= 3:
                zy.append(z2 + (hz - z2) * (0.72 if ny == 3 else 0.45))
            if ny >= 4:
                zy.append(hz - 0.55)
            zy = zy[:ny]
            if role == "mizzen":
                zy = [z2 - 0.45, z2 + (hz - z2) * 0.7][:ny]
            ws = [H.B * sc * f for f in (1.55, 1.22, 0.92, 0.68)]
            if role == "mizzen":
                ws = ws[1:]
            c0 = P(u, 0, 0) + BELLY * (r0 + 0.25)
            for k, z in enumerate(zy):
                w = ws[k]
                ry = 0.05 + 0.006 * w
                spar([c0 - YD * (w / 2 + 0.4) + V((0, 0, z)), c0 + V((0, 0, z)), c0 + YD * (w / 2 + 0.4) + V((0, 0, z))],
                     [ry * 0.5, ry, ry * 0.5], SPAR, max(4, sd - 2))
                if lod == 0:
                    for e in (-1, 1):
                        glint(c0 + YD * e * (w / 2 + 0.45) + V((0, 0, z - 0.1)), 0.08, GOLD)
                if state == "none":
                    continue
                if state == "furled":
                    A.loft([c0 + BELLY * 0.12 - YD * (w / 2) + V((0, 0, z - 0.2)), c0 + BELLY * 0.2 + V((0, 0, z - 0.28)),
                            c0 + BELLY * 0.12 + YD * (w / 2) + V((0, 0, z - 0.2))], [0.08, (0.26, 0.22), 0.08], smat,
                           sides=6 if lod == 0 else 4, caps=False)
                    continue
                if k == 0:
                    zbot = max(zb + 3.3, H.top(u) + 1.6) if role != "mizzen" else z1 + 0.3
                    wb = w * 1.08
                else:
                    zbot = zy[k - 1] + 0.3
                    wb = ws[k - 1] * 0.96
                G, mid = _square_sail(c0, YD, BELLY, z - 0.12, zbot, w, wb, 0.45 + 0.07 * (z - zbot), state, det, smat, rnd)
                if role == "main" and k == 0 and p["emblem"]:
                    size = min(w, z - zbot) * 0.28
                    _emblem(mid, YD, BELLY, size, lod)
                    info["emblem"] = {"pos": mid, "normal": V(BELLY), "size": size * 2.2}
                if lod < 2 and k == 0 and role != "mizzen":
                    for e in (0, -1):   # sheets from the clews down to the rail
                        q = G[-1][e]
                        uu = u - 2.5
                        line([q, H.pt(uu, 1 if (q.x > 0) else -1, H.top(uu))], 0.02, ROPE, 3)
        # fore-and-aft sail on the mizzen / bonaventure
        if role in ("mizzen", "bonav") and state != "none":
            th_ = P(u, 0, z1 - 0.3 if role == "mizzen" else zb + span * 0.62)
            aft = -H.L2 - H.stern_rake - 1.0
            gl = (u - aft) * 0.6
            peak = th_ + V((0, gl * math.cos(0.5), gl * math.sin(0.5)))
            bz = H.deck(u) + 2.95
            tack = P(u, 0, bz)
            clew = P(aft + 0.4, 0, bz + 0.6)
            spar([th_, peak], [0.12, 0.07], SPAR, max(4, sd - 2))
            spar([tack, clew], [0.13, 0.09], SPAR, max(4, sd - 2))
            if state == "furled":
                A.loft([tack + V((0, 0, 0.2)), (tack + clew) / 2 + V((0, 0, 0.25)), clew + V((0, 0, 0.2))],
                       [0.12, (0.25, 0.2), 0.1], smat, sides=6 if lod == 0 else 4, caps=False)
            else:
                cols, rows = det["sail"][0] // 2 + 1, max(1, det["sail"][1] - 1)
                G = []
                for j in range(rows + 1):
                    a_, b_ = th_.lerp(tack, j / rows), peak.lerp(clew, j / rows)
                    G.append([a_.lerp(b_, i / cols) + V((0.55 * math.sin(PI * i / cols) * math.sin(PI * (0.15 + 0.7 * j / rows)), 0, 0))
                              for i in range(cols + 1)])
                holes = {(j, i) for j in range(1, rows) for i in range(cols) if state == "tattered" and rnd.random() < 0.2}
                grid(G, smat, out=V((1, 0, 0)), two=True, smooth=lod < 2, skip=(lambda j, i: (j, i) in holes) if holes else None)
            if lod < 2:
                line([peak, P(-H.L2, 0, H.top(-H.L2))], 0.025, ROPE, 3)

    # standing rigging: shrouds + ratlines, topmast shrouds, stays
    for m in masts:
        u, zb, z1, z2, hz, rt = m["u"], m["zb"], m["z1"], m["z2"], m["hz"], m["rt"]
        ns = det["shrouds"]
        for s in (1, -1):
            feet, tops = [], []
            for k in range(ns):
                uu = u + _lerp(-1.9, 0.7, k / max(1, ns - 1)) * (0.7 + 0.3 * m["sc"])
                zt = H.top(uu)
                feet.append(H.pt(uu, s, zt - 0.4, -0.28))
                tops.append(P(u + _lerp(-0.35, 0.25, k / max(1, ns - 1)), s * rt * 0.78, z1 - 0.05))
            for a, b in zip(feet, tops):
                line([a, b], 0.03, TAR, 3)
                if lod == 0:
                    glint(a + V((0, 0, 0.25)), 0.09, DARK)
            if det["ratline"]:
                zlo = max(f.z for f in feet) + 0.5
                zhi = z1 - 0.7
                zz = zlo
                while zz < zhi:
                    pts = []
                    for a, b in zip(feet, tops):
                        t = (zz - a.z) / (b.z - a.z)
                        pts.append(a.lerp(b, t))
                    for a, b in zip(pts, pts[1:]):
                        ribbon(a, b, 0.035)
                    zz += det["ratline"]
            if det["tshrouds"]:
                tf = [P(u + _lerp(-0.4, 0.3, k / max(1, det["tshrouds"] - 1)), s * rt * 0.95, z1 + 0.18)
                      for k in range(det["tshrouds"])]
                tt = [P(u, s * 0.18, z2 - 0.1) for _ in tf]
                for a, b in zip(tf, tt):
                    line([a, b], 0.022, TAR, 3)
                if det["ratline"]:
                    zz = z1 + 0.6
                    while zz < z2 - 0.6:
                        pts = [a.lerp(b, (zz - a.z) / (b.z - a.z)) for a, b in zip(tf, tt)]
                        for a, b in zip(pts, pts[1:]):
                            ribbon(a, b, 0.03)
                        zz += det["ratline"]
                # backstays to the hull aft of the channels
                if lod == 0:
                    uu = u - 4.2
                    line([P(u, s * 0.2, z2 + 0.4), H.pt(uu, s, H.top(uu) - 0.3, -0.25)], 0.022, TAR, 3)
    # stays fore and aft
    a, b, c = info["_bowsprit"]
    for i, m in enumerate(masts):
        if i == 0:
            low, mid, high = a.lerp(b, 0.62), b, c
        else:
            f = masts[i - 1]
            low, mid, high = P(f["u"], 0, f["zb"] + 1.4), P(f["u"], 0, f["z1"] + 0.2), P(f["u"], 0, f["z2"] + 0.3)
        line([P(m["u"], 0, m["z1"] + 0.3), low], 0.035, TAR, 3)
        line([P(m["u"], 0, m["z2"] + 0.4), mid], 0.028, TAR, 3)
        if lod < 2:
            line([P(m["u"], 0, m["hz"] - 0.2), high], 0.022, TAR, 3)
    # head sails on the fore stays
    if masts and state in ("set", "tattered"):
        m = masts[0]
        for (top, low, k) in ((P(m["u"], 0, m["z2"] + 0.4), b, 0), (P(m["u"], 0, m["z1"] + 0.3), a.lerp(b, 0.62), 1)):
            head = top.lerp(low, 0.12)
            tack = top.lerp(low, 0.93)
            clew = tack.lerp(P(m["u"], 0, H.top(m["u"]) + 1.2), 0.55) + V((0, 0, 0.4))
            cols = max(1, det["sail"][0] // 2)
            G = []
            for j in range(cols + 1):
                t = j / cols
                a_ = head.lerp(tack, t)
                b_ = head.lerp(clew, t)
                G.append([a_.lerp(b_, i / 2) + V((0.35 * math.sin(PI * i / 2) * math.sin(PI * t), 0, 0)) for i in range(3)])
            grid(G, smat, out=V((1, 0, 0)), two=True)
    # flag and pennants
    for i, m in enumerate(masts):
        top = P(m["u"], 0, m["hz"] + 0.1)
        if m["role"] == "main" and p["flag"]:
            nk.cyl(0.04, 1.6, top, SPAR, seg=4)
            fc, fr = det["flag"]
            fw, fh = 2.6 * (H.L / 32), 1.7 * (H.L / 32)
            q = top + V((0, 0, 1.55))
            fd = (BELLY * 0.85 + V((0.5, 0, 0))).normalized()
            side = fd.cross(Z).normalized()
            G = [[q + fd * (fw * i / fc) - V((0, 0, fh * j / fr)) + side * (0.18 * math.sin(i / fc * 5.0 + j * 0.6) * i / fc)
                  for i in range(fc + 1)] for j in range(fr + 1)]
            grid(G, FLAGBLACK if p["flag"] == "jolly" else CRIMSON, out=side, two=True)
            if p["flag"] == "jolly" and lod < 2:
                cc = G[fr // 2][fc // 2] if fr > 1 else (G[0][fc // 2] + G[1][fc // 2]) / 2
                for sg in (1, -1):
                    o = cc + side * 0.12 * sg
                    poly([o + fd * math.cos(x) * fh * 0.2 + V((0, 0, math.sin(x) * fh * 0.22)) for x in
                          [k / 8 * TAU for k in range(8)]], BONE, out=side * sg)
            info["flag"] = q
        elif lod < 2:
            pl = 3.2 * m["sc"]
            fd = (BELLY * 0.8 + V((0.6, 0, 0))).normalized()
            pts = [top + V((0, 0, 0.35)) + fd * (pl * k / 3) + V((0, 0, -0.18 * k)) + fd.cross(Z) * 0.2 * math.sin(k * 1.8)
                   for k in range(4)]
            G = [[q + V((0, 0, 0.22 * (1 - k / 3))) for k, q in enumerate(pts)], [q - V((0, 0, 0.22 * (1 - k / 3))) for k, q in enumerate(pts)]]
            grid(G, CRIMSON, out=fd.cross(Z), two=True)
    info["_masts"] = masts


def _defaults_ship(o):
    L = float(o.get("length", 32.0))
    p = dict(length=L, beam=None, draught=None, freeboard=2.6, sheer=0.6, tumble=0.2, bow_rake=None, stern_rake=None,
             qd_len=None, qd_h=2.3, poop_len=None, poop_h=2.0, fc_len=None, fc_h=2.0, stair_w=3.0, bulwark=1.1,
             beakhead=0.1 * L, bowsprit=None, figurehead="siren", ports=8, ports_open=True, port_glow=True, masts=3, mast_h=0.8 * L,
             mast_heights=None, yards=3, sails="set", sail_color="#9c1a33", brace=12.0, emblem="skull", flag="jolly",
             crows_nest=True, ratlines=True, hatches=2, capstan=True, wheel=True, gangway=("starboard",),
             gangway_at=0.18, gangway_w=2.6, seed=1, lod=0)
    for k, v in o.items():
        if k not in p:
            raise TypeError(f"asset_ship.ship: unknown parameter {k!r}")
        p[k] = v
    if isinstance(p["gangway"], str):
        p["gangway"] = (p["gangway"],)
    return p


def _ship_model(p):
    det = dict(DET[p["lod"]])
    if not p["ratlines"]:
        det["ratline"] = 0
    rnd = random.Random(p["seed"])
    H = Hull(p["length"], p["beam"], p["draught"], p["freeboard"], p["sheer"], p["tumble"], p["bow_rake"], p["stern_rake"],
             p["bulwark"], qd_len=p["qd_len"], qd_h=p["qd_h"], poop_len=p["poop_len"], poop_h=p["poop_h"],
             fc_len=p["fc_len"], fc_h=p["fc_h"])
    lay = _layout(H, p)
    info = {"decks": [], "stairs": [], "rails": [], "posts": [], "lanterns": [], "stern_lanterns": [], "light_hints": [],
            "mast_tops": [], "emblem": None, "crows_nest": None, "flag": None}
    _hull_body(H, det, lay, p, info, rnd)
    _breaks(H, det, lay, p, info)
    _side_dressing(H, det, lay, p, info, rnd)
    _stern(H, det, lay, p, info)
    _bow(H, det, lay, p, info)
    _deck_furniture(H, det, lay, p, info, rnd)
    _rig(H, det, lay, p, info, rnd)
    # gangway anchors (both sides; open = an entry port was cut there)
    ug = lay["gangway"]
    info["gangways"] = {}
    for name, s in (("port", 1), ("starboard", -1)):
        zd = H.deck(ug)
        info["gangways"][name] = {"deck": H.pt(ug, s, zd, 0.6), "sill": H.pt(ug, s, zd + 0.04, -0.02),
                                  "out": V((s, 0, 0)), "width": p["gangway_w"], "open": name in p["gangway"]}
    wl = [H.pt(u, 1, 0.0) for u in info["_us"]] + [H.pt(u, -1, 0.0) for u in info["_us"][::-1]]
    info["waterline_poly"] = wl
    info["_H"] = H
    return info


def _world_info(info, x, y, z, yaw, scale, tris):
    def W(p):
        return A.to_world(tuple(p), x, y, z, yaw, scale)

    def W2(p):
        q = W(p)
        return (q[0], q[1])

    def D2(d):
        c, s = math.cos(yaw), math.sin(yaw)
        return (round(d[0] * c - d[1] * s, 4), round(d[0] * s + d[1] * c, 4))
    H = info["_H"]
    out = {"waterline": round(z, 3), "tris": tris,
           "waterline_poly": [W2(q) for q in info["waterline_poly"][::2]],
           "decks": [{"name": d["name"], "z": round(z + d["z"] * scale, 3), "poly": [W(q) for q in d["poly"]],
                      "guest": d["guest"]} for d in info["decks"]],
           "stairs": [{**{k: v for k, v in s.items() if k not in ("foot", "head", "walk")}, "foot": W(s["foot"]),
                       "head": W(s["head"]), "walk": [W(q) for q in s["walk"]]} for s in info["stairs"]],
           "rails": [{"a": W2(r["a"]), "b": W2(r["b"]), "z0": round(z + r["z0"] * scale, 3), "z1": round(z + r["z1"] * scale, 3),
                      "thick": r["thick"]} for r in info["rails"]],
           "posts": [{"x": W(q["c"])[0], "y": W(q["c"])[1], "r": round(q["r"] * scale, 3), "z0": round(z + q["z0"] * scale, 3),
                      "z1": round(z + q["z1"] * scale, 3)} for q in info["posts"]],
           "gangways": {k: {"deck": W(g["deck"]), "sill": W(g["sill"]), "out": D2(g["out"]), "width": g["width"],
                            "open": g["open"]} for k, g in info["gangways"].items()},
           "stage": {k: W(v) for k, v in info["stage"].items()},
           "stern_lanterns": [W(q) for q in info["stern_lanterns"]],
           "lanterns": [W(q) for q in info["lanterns"]],
           "figurehead": {"pos": W(info["figurehead"]["pos"]), "facing": D2(info["figurehead"]["facing"])},
           "emblem": ({"pos": W(info["emblem"]["pos"]), "normal": D2(info["emblem"]["normal"]),
                       "size": round(info["emblem"]["size"] * scale, 2)} if info["emblem"] else None),
           "crows_nest": W(info["crows_nest"]) if info["crows_nest"] else None,
           "flag": W(info["flag"]) if info["flag"] else None,
           "mast_tops": [W(q) for q in info["mast_tops"]],
           "bow_tip": W(info["bow_tip"]), "stern": W(info["stern"]),
           "light_hints": [{**h, "pos": W(h["pos"])} for h in info["light_hints"]],
           "length": H.L * scale, "beam": round(H.B * scale, 2), "draught": round(H.D * scale, 2)}
    return out


def ship(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """Full-rigged galleon; see the module docstring for parameters and the returned dict."""
    p = _defaults_ship(params)
    with A.capture() as cap:
        info = _ship_model(p)
    lo, hi = A._bounds(cap)
    A.emit(cap, A.frame(x, y, z, yaw, scale), group=group)
    out = _world_info(info, x, y, z, yaw, scale, A.tris(cap))
    out["footprint"] = (round((hi.x - lo.x) * scale, 2), round((hi.y - lo.y) * scale, 2))
    out["height"] = round(hi.z * scale, 2)
    out["bounds_local"] = (tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))
    return out


def register(info, walk=True, colliders=True, crew_decks=False):
    """Register a ship's returned decks and stairs as walk surfaces and its rails/posts as colliders."""
    if walk:
        for d in info["decks"]:
            if d["guest"] or crew_decks:
                nk.walk(d["poly"])
        for s in info["stairs"]:
            nk.walk(s["walk"])
    if colliders:
        for r in info["rails"]:
            (ax, ay), (bx, by) = r["a"], r["b"]
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy)
            if L < 1e-3:
                continue
            t = r["thick"]
            nk.collider_box((ax + bx) / 2, (ay + by) / 2, t, L + t * 0.5, math.atan2(dx, -dy), z0=r["z0"], z1=r["z1"])
        for q in info["posts"]:
            nk.collider_circle(q["x"], q["y"], q["r"], z0=q["z0"], z1=q["z1"])


# ------------------------------------------------------------------ wreck
def _defaults_wreck(o):
    L = float(o.get("length", 14.0))
    p = dict(length=L, beam=None, draught=None, pairs=9, rib=0.3, sunk=0.68, broken=0.5, list_deg=8.0, heel_deg=4.0,
             bed=0.7, mast=True, rocks=True, glow=False, seed=3, lod=0)
    p["lod"] = min(1, p["lod"])
    for k, v in o.items():
        if k not in p:
            raise TypeError(f"asset_ship.wreck: unknown parameter {k!r}")
        p[k] = v
    return p


def _wreck_model(p, M):
    """Model in the hull frame (z = the hull's own design waterline). M: hull frame -> placed frame (z 0 = water)."""
    lod = p["lod"]
    rnd = random.Random(p["seed"])
    L = p["length"]
    # dark dead timber by default; glow=True swaps in the self-lit set (shadows the module names below)
    WRECKWOOD, BARNACLE, WEED = ((WRECKWOOD_LIT, BARNACLE_LIT, WEED_LIT) if p["glow"]
                                 else (globals()["WRECKWOOD"], globals()["BARNACLE"], globals()["WEED"]))
    H = Hull(L, p["beam"] or L / 3.1, p["draught"] or 0.11 * L, freeboard=0.12 * L, sheer=0.05 * L, tumble=0.18,
             bulwark=0.06 * L, qd_len=0.3 * L, qd_h=0.1 * L, poop_len=0, fc_len=0, stern_width=0.7, bow_bluff=0.4)
    wz = lambda q: (M @ V(q)).z  # noqa: E731   height above the water once placed
    bed = -p["bed"]
    broken = p["broken"]
    sides = 8 if lod == 0 else 4
    r = p["rib"] / 2

    def wood_split(pts, radii, extra_tip=None):
        """Loft a member; the part under (water + 0.3) is barnacled, the rest weathered wood."""
        k = len(pts)
        cut = k
        for i, q in enumerate(pts):
            if wz(q) > 0.55:
                cut = i
                break
        if cut > 0:
            A.loft(pts[:min(k, cut + 1)], radii[:min(k, cut + 1)], BARNACLE, sides=sides, caps=False)
        if cut < k - 1:
            A.loft(pts[max(0, cut):], radii[max(0, cut):], WRECKWOOD, sides=sides, caps=True)
        return cut

    # keel line, stem post, stern post
    ks = [P(H.uoff(u, H.keel(u)), 0, H.keel(u) + 0.15) for u in [-H.L2 + H.L * k / 10 for k in range(11)]]
    wood_split(ks, [0.2] * len(ks))
    stem = [P(H.uoff(H.L2, z), 0, z) for z in (H.keel(H.L2), 0.0, H.z_w * 0.6, H.top(H.L2) - 0.3)]
    stem.append(stem[-1] + V((0, -0.5, 0.9)))
    stem.append(stem[-1] + V((0, 0.15, 0.7)))
    wood_split(stem, [0.2, 0.19, 0.18, 0.17, 0.13, 0.05])
    zt = H.top(-H.L2) * (1 - 0.35 * broken)
    spost = [P(H.uoff(-H.L2, z), 0, z) for z in (H.keel(-H.L2), 0.0, zt * 0.5, zt)]
    wood_split(spost, [0.2, 0.2, 0.18, 0.14])
    # ribs
    n = p["pairs"]
    us = [_lerp(-H.L2 * 0.78, H.L2 * 0.8, k / (n - 1)) for k in range(n)]
    tops = []
    for k, u in enumerate(us):
        tz = H.top(u)
        for s in (1, -1):
            if rnd.random() < broken * 0.14 and 0 < k < n - 1:
                continue      # rib gone entirely
            nseg = 10 if lod == 0 else 4
            pts, rad = [], []
            for j in range(nseg + 1):
                z = _lerp(H.keel(u) + 0.1, tz, j / nseg)
                pts.append(P(u, s * (H.half(u, z) - 0.12), z))
                rad.append(r * (1.4 - 0.4 * j / nseg))
            # the horn: continue up and curl in over the hull like a ribcage
            ext = (0.8 + 0.5 * rnd.random()) * (1.0 - 0.35 * (abs(u) / H.L2))
            last = pts[-1]
            for j, (dv, dz, rr) in enumerate(((0.0, 0.5, 0.85), (-0.22, 0.95, 0.65), (-0.6, 1.3, 0.42), (-1.05, 1.45, 0.16))):
                pts.append(last + V((s * dv * ext, 0, dz * ext)))
                rad.append(r * rr)
            keep = len(pts)
            if rnd.random() < broken * 0.55:
                keep = rnd.randint(4, len(pts) - 2)
                rad[keep - 1] = r * 0.85
            wood_split(pts[:keep], rad[:keep])
            tops.append(max(wz(q) for q in pts[:keep]))
            # barnacle clusters near the waterline
            if lod == 0:
                for q in pts[:keep]:
                    if -0.4 < wz(q) < 0.5 and rnd.random() < 0.55:
                        glint(q + V((s * r * 0.9, rnd.uniform(-0.1, 0.1), rnd.uniform(-0.15, 0.15))), rnd.uniform(0.06, 0.12),
                              BARNPALE)
                    if -0.1 < wz(q) < 0.35 and rnd.random() < 0.6:
                        a = q + V((s * r, 0, 0))
                        poly([a, a + V((s * 0.05, 0.12, 0)), a + V((s * 0.08, 0.04, -0.7 - rnd.random() * 0.4))], WEED,
                             two=True)
    # planking remnants: strakes between ribs, more of them aft, ragged ends
    stations = [-H.L2] + us + [H.L2 * 0.95]
    strake_h, gap = 0.42, 0.1
    for s in (1, -1):
        for k in range(len(stations) - 1):
            ua, ub = stations[k], stations[k + 1]
            aft = (ua + ub) / 2 < -H.L2 * 0.4
            keep = (1 - broken) * (1.4 if aft else 0.9)
            if rnd.random() > keep + 0.2:
                continue
            um = (ua + ub) / 2
            # the low hull survives round the waterline; the stern quarter stands higher
            lim = (1.4 + 1.2 * (1 - broken)) if aft else rnd.uniform(0.35, 0.9) * (1.3 - broken)
            z = H.keel(um) * 0.3
            while wz(H.pt(um, s, z + strake_h)) < lim and z + strake_h < H.top(um):
                if rnd.random() < 0.22 * (0.5 + broken):
                    z += strake_h + gap
                    continue
                a0 = ua + (rnd.uniform(0, 0.4) if rnd.random() < 0.3 else 0)
                b0 = ub - (rnd.uniform(0, 0.5) if rnd.random() < 0.3 else 0)
                m = 3 if lod == 0 else 1
                row = []
                for i in range(m + 1):
                    uu = _lerp(a0, b0, i / m)
                    row.append([H.pt(uu, s, z, -0.02), H.pt(uu, s, z + strake_h, -0.02)])
                mat = BARNACLE if wz(row[m // 2][1]) < 0.55 else WRECKWOOD
                grid(row, mat, out=V((s, 0, 0)), two=True)
                z += strake_h + gap
        # a broken gunwale over the after part
        if broken < 0.9:
            ua = -H.L2 + 0.4
            ub = _lerp(ua, H.L2 * 0.2, 1 - broken)
            pts = [H.pt(u, s, H.top(u) - 0.12, 0.1) for u in [_lerp(ua, ub, k / 5) for k in range(6)]]
            wood_split(pts, [0.12] * 6)
    # the bottom of the hull, sanded in and crusted, seen through the shallows
    if lod == 0:
        bs = [_lerp(-H.L2, H.L2 * 0.9, k / 12) for k in range(13)]
        for s in (1, -1):
            rows = [[H.pt(u, s, _lerp(H.keel(u), H.keel(u) * 0.25, j / 3), -0.03) for j in range(4)] for u in bs]
            grid(rows, BARNACLE, out=V((s, 0, 0)), two=True)
    # transom remnant aft (the sheet's stern stands highest)
    ztr = H.top(-H.L2) * (0.85 - 0.3 * broken)
    lv = [z for z in [H.keel(-H.L2) * 0.3 + (ztr - H.keel(-H.L2) * 0.3) * k / 4 for k in range(5)]]
    ring = [H.pt(-H.L2, 1, z) for z in lv] + [H.pt(-H.L2, -1, z) for z in lv[::-1]]
    poly(ring, WRECKWOOD, two=True)
    # deck beams, some snapped
    for k in range(1, n - 1, 2):
        u = us[k]
        z = H.z_w - 0.2
        hw = H.half(u, z) - 0.15
        if rnd.random() < broken * 0.6:
            a, b = P(u, -hw, z), P(u + rnd.uniform(-0.3, 0.3), -hw + hw * rnd.uniform(0.6, 1.2), z - rnd.uniform(0.2, 0.9))
        else:
            a, b = P(u, -hw, z), P(u, hw, z)
        wood_split([a, b], [0.12, 0.12])
    # broken mast with a yard fragment, a rag of sail and a ladder of ratlines
    mt = None
    if p["mast"]:
        um = -H.L2 * 0.42
        base = P(um, 0, H.keel(um) + 0.3)
        mh = H.top(um) + 3.2 * (1 - 0.3 * broken) + 1.2
        tilt = V((0.25, 0.32, 1.0)).normalized()
        topp = base + tilt * (mh - base.z)
        wood_split([base, base.lerp(topp, 0.5), topp], [0.22, 0.2, 0.17])
        for k in range(3):   # jagged break
            a = k / 3 * TAU
            q = topp + V((math.cos(a) * 0.12, math.sin(a) * 0.12, 0))
            nk.cyl(0.07, 0.35 + 0.25 * k, q, WRECKWOOD, seg=3, r2=0.0)
        mt = topp
        yc = base.lerp(topp, 0.72)
        ya = yc + V((-1.6, 0.4, -0.9))
        yb = yc + V((1.3, -0.2, 0.5))
        wood_split([ya, yc, yb], [0.08, 0.1, 0.08])
        G = []
        for j in range(3):
            row = []
            for i in range(4):
                q = ya.lerp(yc, i / 3) - V((0, 0, 0.55 * j)) + V((0, 0.12 * math.sin(i + j), 0))
                if j == 2:
                    q += V((0, 0, rnd.uniform(0, 0.35)))
                row.append(q)
            G.append(row)
        grid(G, sail_mat("#6a1f2a"), two=True, skip=lambda j, i: (j, i) == (1, 1))
        # ladder frame (rails + rungs) leaning on the mast
        if lod == 0:
            fa = base + V((0.0, -0.6, 0.0)) + V((0, 0, H.z_w))
            fb = topp - tilt * 0.8 + V((0, -0.35, 0))
            for o in (-0.28, 0.28):
                line([fa + V((o, 0, 0)), fb + V((o, 0, 0))], 0.05, WRECKWOOD, 4)
            for k in range(1, 9):
                q = fa.lerp(fb, k / 9)
                if rnd.random() > broken * 0.3:
                    line([q - V((0.28, 0, 0)), q + V((0.28, 0, 0))], 0.035, WRECKWOOD, 3)
            for s in (1, -1):
                line([topp - tilt * 1.2, H.pt(um - 1.5, s, H.top(um - 1.5) - 0.3, 0.1)], 0.025, TAR, 3)
    # glowing water caught inside the hull (sits just under the surface once placed)
    glow = None
    if p["glow"]:
        Mi = M.inverted()
        pts = []
        for k in range(12):
            a = k / 12 * TAU
            q = V((math.cos(a) * H.B * 0.36, -math.sin(a) * H.L2 * 0.78, 0))
            # project to the placed water plane (z = -0.12) then back to the hull frame
            w = M @ q
            w.z = -0.12
            pts.append(Mi @ w)
        poly(pts, GLOW, out=Mi.to_3x3() @ Z)
        glow = True
    # rocks round the hull on the bed
    if p["rocks"]:
        Mi = M.inverted()
        for k in range(7 if lod == 0 else 4):
            a = rnd.uniform(0, TAU)
            d = rnd.uniform(0.55, 0.95)
            w = V((math.cos(a) * H.B * 0.9 * d + rnd.uniform(-0.5, 0.5), math.sin(a) * H.L2 * 1.05 * d, bed))
            rr = rnd.uniform(0.5, 1.1)
            q = Mi @ w
            nk.sphere(rr, q, "rock", seg=6 if lod == 0 else 5, rings=4, scale=(1.0, rnd.uniform(0.7, 1.3), 0.6), smooth=False)
            if lod == 0 and rnd.random() < 0.6:
                nk.sphere(rr * 0.5, q + V((rr * 0.3, 0, rr * 0.3)), WEED, seg=5, rings=3, scale=(1, 1, 0.5), smooth=False)
    return {"H": H, "ribs_top": max(tops) if tops else 0.0, "mast_top": mt, "glow": glow}


def wreck(x, y, z, yaw=0.0, scale=1.0, group=None, **params):
    """The ribs of a sunken ship standing out of the shallows; see the module docstring."""
    p = _defaults_wreck(params)
    L = p["length"]
    Hd = Hull(L, p["beam"] or L / 3.1, p["draught"] or 0.11 * L, freeboard=0.12 * L, sheer=0.05 * L, bulwark=0.06 * L,
              qd_len=0.3 * L, qd_h=0.1 * L, poop_len=0, fc_len=0)
    depth = Hd.D + Hd.top(0)
    roll = Matrix.Rotation(math.radians(p["list_deg"]), 4, "Y")
    pitch = Matrix.Rotation(math.radians(-p["heel_deg"]), 4, "X")
    # the keel lands sunk * depth below the water
    M = Matrix.Translation((0, 0, -p["sunk"] * depth + Hd.D)) @ pitch @ roll
    with A.capture() as cap:
        res = _wreck_model(p, M)
    W = A.frame(x, y, z, yaw, scale) @ M
    A.emit(cap, W, group=group)
    lo, hi = A._bounds(cap)
    t = A.tris(cap)
    out = {"waterline": round(z, 3), "tris": t, "footprint": (round(Hd.B * scale, 2), round(L * scale, 2)),
           "ribs_top": round(z + res["ribs_top"] * scale, 2),
           "mast_top": A.to_world(tuple(M @ res["mast_top"]), x, y, z, yaw, scale) if res["mast_top"] else None,
           "glow": res["glow"], "bubbles": A.to_world((0, 0, 0), x, y, z, yaw, scale)}
    out["height"] = round(res["ribs_top"] * scale, 2)
    return out


# ------------------------------------------------------------------ small boats
def _small_hull(L, B, sheer, depth, rows_n, transom=True, inner=TIMBER, outer=HULL, flat=False):
    """A lapstrake-ish open boat, bow toward local -Y, z 0 = waterline. Returns (rows, ys, gunwale pts per side)."""
    ys = [_lerp(L / 2, -L / 2, k / (rows_n - 1)) for k in range(rows_n)]     # stern (+Y) .. bow (-Y)
    rows = []
    for y in ys:
        t = -y / (L / 2)          # +1 at the bow
        bf = max(0.04, (1 - max(0.0, t) ** 2.2) ** 0.6 * (1 - 0.35 * max(0.0, -t) ** 2.0)) if transom else \
            max(0.04, (1 - abs(t) ** 2.4) ** 0.55)
        top = depth * 0.55 + sheer * abs(t) ** 2.2
        keel = -depth * 0.45 * (1 - max(0.0, t) ** 3 * 0.8) if not flat else -depth * 0.3 * (1 - abs(t) ** 4)
        b = B / 2 * bf
        sec = [(0, keel), (b * (0.75 if flat else 0.55), keel * (0.95 if flat else 0.7)), (b * 0.97, top * 0.35),
               (b, top)]
        rows.append([(v, y, z) for v, z in sec])
    return rows, ys


def _boat_shell(rows, inner, outer, trim, lod):
    for s in (1, -1):
        G = [[V((s * v, y, z)) for v, y, z in r] for r in rows]
        grid(G, outer, out=V((s, 0, -0.2)), smooth=True)
        grid(G, inner, out=V((-s, 0, 0.3)), smooth=False)
        nk.tube([V((s * r[-1][0], r[-1][1], r[-1][2] + 0.02)) for r in rows], 0.05, trim, sides=3 if lod else 4)


def rowboat(x, y, z, yaw=0.0, scale=1.0, group=None, length=4.6, beam=None, oars="shipped", lantern=True,
            bench_for_two=False, trim="crimson", seed=1, lod=0):
    """A rowing boat, bow toward local -Y (yaw 0 = bow south); z = waterline."""
    L = max(3.0, length)
    B = beam or 0.34 * L
    rnd = random.Random(seed)
    trim_m = {"crimson": CRIMSON, "gold": GOLD}.get(trim, trim)
    res = {}

    def model():
        rows, ys = _small_hull(L, B, 0.28, 0.85, 7 if lod == 0 else 4)
        _boat_shell(rows, DECKM, TIMBER, trim_m, lod)
        if lod == 0:     # lapstrake lines, keel, rowlocks
            for s in (1, -1):
                for f in (0.35, 0.7):
                    nk.tube([V((s * (r[2][0] * f + r[3][0] * (1 - f)) * 1.01, r[2][1], r[2][2] * f + r[3][2] * (1 - f)))
                             for r in rows], 0.02, DARK, sides=3)
            nk.tube([V((0, r[0][1], r[0][2] - 0.04)) for r in rows], 0.05, DARK, sides=3)
        # transom
        st = rows[0]
        poly([V((-v, yy, zz)) for v, yy, zz in st][::-1] + [V((v, yy, zz)) for v, yy, zz in st][1:], TIMBER, out=(0, 1, 0), two=True)
        # stem post
        b0 = rows[-1]
        nk.tube([V((0, b0[0][1] + 0.1, b0[0][2])), V((0, b0[-1][1] - 0.05, b0[-1][2] + 0.18))], 0.06, DARK, sides=4)
        # floor boards and thwarts
        poly([V((-B * 0.28, L * 0.32, -0.12)), V((B * 0.28, L * 0.32, -0.12)), V((B * 0.22, -L * 0.3, -0.1)),
              V((-B * 0.22, -L * 0.3, -0.1))], DECKM, out=Z)
        seats = []
        for yy in (-L * 0.18, L * 0.08):
            nk.box((B * 0.86, 0.26, 0.06), V((0, yy, 0.18)), TIMBER)
            seats.append(V((0, yy, 0.24)))
        if bench_for_two:
            yb = L * 0.3
            hw = B * 0.36
            nk.box((hw * 2, 0.5, 0.1), V((0, yb, 0.2)), CUSHION)
            nk.box((hw * 2, 0.1, 0.55), V((0, yb + 0.25, 0.25)), CUSHION)
            if lod == 0:
                nk.tube([V((-hw, yb + 0.3, 0.82)), V((hw, yb + 0.3, 0.82))], 0.04, GOLD, sides=4)
            seats += [V((-hw / 2, yb, 0.3)), V((hw / 2, yb, 0.3))]
        else:
            nk.box((B * 0.6, 0.4, 0.06), V((0, L * 0.33, 0.2)), TIMBER)
            seats.append(V((0, L * 0.33, 0.26)))
        res["seats"] = seats
        # oars
        if oars:
            for s in (1, -1):
                if oars == "rowing":
                    pin = V((s * B * 0.47, -L * 0.02, 0.5))
                    a = pin - V((s * 0.9, -0.15, -0.25))
                    b = pin + V((s * 2.0, 0.5, -0.9))
                else:
                    a = V((s * B * 0.22, L * 0.36, 0.3))
                    b = V((s * B * 0.3, -L * 0.36, 0.33))
                d = (b - a).normalized()
                nk.tube([a, b], 0.035, TIMBER, sides=3)
                side = d.cross(Z).normalized() if oars == "shipped" else Z
                c = b - d * 0.45
                poly([c - side * 0.09, c + side * 0.09, b + d * 0.1 + side * 0.08, b + d * 0.1 - side * 0.08], TIMBER, two=True)
        # lantern on a crook at the bow
        if lantern:
            bow = rows[-1][-1]
            base = V((0, bow[1] + 0.35, bow[2] - 0.1))
            crook = [base, base + V((0, 0, 1.2)), base + V((0, -0.25, 1.42)), base + V((0, -0.42, 1.32))]
            nk.tube(crook, 0.035, GOLD, sides=3 if lod else 4)
            g = base + V((0, -0.42, 0.95))
            nk.cyl(0.12, 0.3, g, LAMP, seg=6 if lod == 0 else 4, r2=0.14, caps=False)
            nk.cyl(0.16, 0.12, g + V((0, 0, 0.3)), GOLD, seg=6 if lod == 0 else 4, r2=0.03)
            res["lantern"] = g + V((0, 0, 0.15))
        res["bow"] = V((0, -L / 2, 0.6))
        res["stern"] = V((0, L / 2, 0.5))

    _, t = A.place(model, x, y, z, yaw, scale, group=group)
    W = lambda q: A.to_world(tuple(q), x, y, z, yaw, scale)  # noqa: E731
    return {"tris": t, "waterline": round(z, 3), "footprint": (round(B * scale, 2), round(L * scale, 2)),
            "lantern": W(res["lantern"]) if "lantern" in res else None, "seats": [W(q) for q in res["seats"]],
            "bow": W(res["bow"]), "stern": W(res["stern"])}


def lantern_boat(x, y, z, yaw=0.0, scale=1.0, group=None, length=5.2, beam=None, lanterns=5,
                 colors=("#ff8a3a", "#ffcf5a", "#ff5a7a"), seat="velvet_red", seed=1, lod=0):
    """A flat, decorative canal boat with curled ends and a bowed cane of paper lanterns; bow toward local -Y."""
    L = max(3.5, length)
    B = beam or 0.3 * L
    rnd = random.Random(seed)
    res = {"lanterns": []}

    def model():
        rows, ys = _small_hull(L, B, 0.55, 0.55, 7 if lod == 0 else 5, transom=False, flat=True)
        _boat_shell(rows, TIMBER, CRIMSON if seed % 2 else HULL, GOLD, lod)
        # curled gold scrolls at both ends
        for e in (1, -1):
            end = rows[0] if e > 0 else rows[-1]
            p0 = V((0, end[-1][1], end[-1][2]))
            pts = [p0] + [p0 + V((0, e * (0.18 + 0.18 * math.sin(a)), 0.2 + 0.18 * (1 - math.cos(a)))) for a in (0.0, 1.2, 2.4, 3.6, 4.8)]
            nk.tube(pts, 0.06, GOLD, sides=3 if lod else 4)
        # deck, cushion seat with a back
        poly([V((-B * 0.36, L * 0.36, 0.0)), V((B * 0.36, L * 0.36, 0.0)), V((B * 0.36, -L * 0.36, 0.0)),
              V((-B * 0.36, -L * 0.36, 0.0))], DECKM, out=Z)
        nk.box((B * 0.66, 1.1, 0.22), V((0, L * 0.12, 0.0)), seat)
        nk.box((B * 0.66, 0.14, 0.45), V((0, L * 0.12 + 0.55, 0.15)), seat)
        res["seat"] = V((0, L * 0.12, 0.25))
        # the cane: a bowed pole from the stern post over the seat to the bow post, lanterns hanging from it
        a = V((0, L * 0.42, 0.0))
        b = V((0, -L * 0.42, 0.0))
        cane = [a.lerp(b, k / 8) + V((0, 0, 1.0 + 1.25 * math.sin(PI * k / 8))) for k in range(9)]
        nk.tube([a] + cane + [b], 0.035, GOLD, sides=3)
        n = max(1, lanterns)
        for k in range(n):
            t = (k + 0.5) / n
            q = a.lerp(b, t) + V((0, 0, 1.0 + 1.25 * math.sin(PI * t)))
            drop = 0.28 + 0.12 * rnd.random()
            nk.tube([q, q - V((0, 0, drop))], 0.008, TAR, sides=3) if lod == 0 else None
            c = q - V((0, 0, drop + 0.34))
            col = paper_mat(colors[k % len(colors)])
            seg = 6 if lod == 0 else 5
            nk.lathe([(0.04, 0.0), (0.17, 0.08), (0.22, 0.28), (0.17, 0.48), (0.04, 0.56)], c, col, seg=seg)
            if lod == 0:
                nk.cyl(0.06, 0.04, c + V((0, 0, 0.55)), GOLD, seg=5)
            res["lanterns"].append(c + V((0, 0, 0.28)))
        # stern lantern on a crook
        crook = [a + V((0, 0, 0.0)), a + V((0, 0, 1.9)), a + V((0, 0.3, 2.1))]
        nk.tube(crook, 0.035, GOLD, sides=3)
        g = a + V((0, 0.3, 1.62))
        nk.cyl(0.13, 0.34, g, LAMP, seg=6 if lod == 0 else 4, r2=0.16, caps=False)
        nk.cyl(0.19, 0.12, g + V((0, 0, 0.34)), GOLD, seg=6 if lod == 0 else 4, r2=0.03)
        res["lanterns"].append(g + V((0, 0, 0.17)))

    _, t = A.place(model, x, y, z, yaw, scale, group=group)
    W = lambda q: A.to_world(tuple(q), x, y, z, yaw, scale)  # noqa: E731
    return {"tris": t, "waterline": round(z, 3), "footprint": (round(B * scale, 2), round(L * scale, 2)),
            "lanterns": [W(q) for q in res["lanterns"]], "seat": W(res["seat"])}


def build(x, y, z, yaw=0.0, scale=1.0, group=None, kind="ship", **opts):
    """ASSETS.md entry point: kind = ship | wreck | rowboat | lantern_boat."""
    fn = {"ship": ship, "wreck": wreck, "rowboat": rowboat, "lantern_boat": lantern_boat}[kind]
    return fn(x, y, z, yaw, scale, group, **opts)


# ------------------------------------------------------------------ preview
def _preview_scene(res=(1600, 900), water=True, water_alpha=0.75, bed=None):
    import bpy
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
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.30, 0.10, 0.32, 1)
    cr.elements[1].position, cr.elements[1].color = 0.5, (0.03, 0.02, 0.09, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    for name, en, col, rot in (("moon", 1.4, (0.75, 0.7, 1.0), (55, 0, 160)), ("rim", 0.7, (1.0, 0.5, 0.7), (70, 0, -35))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        L.data.energy, L.data.color = en, col
        L.rotation_euler = tuple(math.radians(a) for a in rot)
        sc.collection.objects.link(L)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 3000
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    try:
        sc.eevee.taa_render_samples = 32
    except AttributeError:
        pass
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except TypeError:
        pass
    import assetkit
    assetkit._comp_bloom(sc, 0.7)
    return cam


def _water(cx, cy, size, z=0.0, alpha=0.78, mat=None):
    m = mat or nk.mat_def("ship_preview_water", "#0e7a86", 0.08, 0.0, "#0a6874", 0.6, alpha)
    s = size / 2
    nk.add([(cx - s, cy - s, z), (cx + s, cy - s, z), (cx + s, cy + s, z), (cx - s, cy + s, z)], [[0, 1, 2, 3]], m)


def _light(pos, color=(1.0, 0.7, 0.4), energy=800, size=0.4):
    import bpy
    L = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT"))
    L.data.color, L.data.energy, L.data.shadow_soft_size = color, energy, size
    L.location = pos
    bpy.context.scene.collection.objects.link(L)


def _shoot(cam, pos, target, path, lens=28):
    import bpy
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.location = pos
    cam.rotation_euler = (V(target) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("ASSET preview", path)
    return path


def _label(text, pos, size, rot=(math.pi / 2, 0, 0)):
    import bpy
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.size = size
    t = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(t)
    t.location = pos
    t.rotation_euler = rot
    cu.materials.append(nk._material("neon_gold"))


def _quay_lamps(x0, y0, y1, z):
    for yy in [y0 + k * 4.0 for k in range(int((y1 - y0) / 4.0) + 1)]:
        nk.cyl(0.1, 3.0, (x0, yy, z), DARK, seg=6)
        lantern((x0, yy, z + 3.0), 1.0)
        _light((x0, yy, z + 3.3), energy=120, size=0.2)


def preview(outdir, only=None):
    import bpy
    os.makedirs(outdir, exist_ok=True)
    shots = []
    stamp = {}

    def want(k):
        return only is None or k in only

    # 1. the default ship moored as at the east quay (bow north, starboard to the quay), dusk
    if want("ship"):
        nk.reset()
        info = ship(0, 0, 0, yaw=PI)
        stamp["ship"] = info["tris"]
        print("SHIP default", info["tris"], "tris; footprint", info["footprint"], "height", info["height"])
        qx = max(q[0] for q in info["waterline_poly"]) + 0.8
        nk.box((14, 60, 1.6), (qx + 7, 0, -0.6), "plaza_stone")
        _water(0, 0, 300)
        _quay_lamps(qx + 0.6, -26, 26, 1.0)
        nk.build()
        cam = _preview_scene()
        for q in info["stern_lanterns"][:1]:
            _light(q, energy=600, size=0.3)
        _light((0, -18, 5.5), energy=2500, size=1.0)
        _light((0, 4, 9), energy=2500, size=1.0)
        shots.append(_shoot(cam, (qx + 9.0, -13.0, 1.0 + 1.7), (0, 1.0, 7.5), os.path.join(outdir, "ship_quay_eye.png"), 18))
        shots.append(_shoot(cam, (-34, -62, 46), (2, -2, 5), os.path.join(outdir, "ship_sheet_view.png"), 36))
        shots.append(_shoot(cam, (14, -34, 9), (0, -10, 7), os.path.join(outdir, "ship_stern.png"), 30))
        shots.append(_shoot(cam, (-30, 22, 10), (0, 4, 8), os.path.join(outdir, "ship_bow.png"), 30))
        shots.append(_shoot(cam, (0, -0.01, 75), (0, 0, 0), os.path.join(outdir, "ship_top.png"), 32))
        shots.append(_shoot(cam, (2.2, -2.2, 2.6 + 1.7), (-0.3, 9.0, 4.2), os.path.join(outdir, "ship_on_deck_fwd.png"), 18))
        shots.append(_shoot(cam, (-1.8, 4.5, 2.6 + 1.7), (0.3, -7.0, 4.6), os.path.join(outdir, "ship_on_deck_aft.png"), 18))
        shots.append(_shoot(cam, (-9, 27, 5), (0, 17, 4), os.path.join(outdir, "ship_bow_close.png"), 30))
    # 2. lods side by side
    if want("lod"):
        nk.reset()
        xs = []
        for k, lod in enumerate((0, 1, 2)):
            i = ship(k * 50.0, 0, 0, yaw=PI / 2 + 0.35, lod=lod)
            xs.append((k * 50.0, i["tris"]))
            stamp[f"lod{lod}"] = i["tris"]
        _water(50, 0, 400)
        nk.build()
        for (x, t), lod in zip(xs, (0, 1, 2)):
            _label(f"lod {lod}: {t} tris", (x, -18, 0.2), 2.4)
        cam = _preview_scene()
        shots.append(_shoot(cam, (50, -150, 34), (50, 0, 9), os.path.join(outdir, "ship_lods.png"), 30))
        shots.append(_shoot(cam, (50, -400, 60), (50, 0, 10), os.path.join(outdir, "ship_lods_150m.png"), 60))
    # 3. four parameter sets
    if want("params"):
        nk.reset()
        sets = [
            ("default 32 m, 3 masts, set", dict()),
            ("24 m brig: 2 masts, furled, no poop, 4 ports closed", dict(length=24, masts=2, sails="furled", poop_len=0,
                                                                       ports=4, ports_open=False, flag="crimson", seed=2)),
            ("40 m, 4 masts, tattered, sheer 1.2", dict(length=40, masts=4, sails="tattered", sheer=1.2, yards=4, seed=3,
                                                      brace=-18, tumble=0.28)),
            ("28 m sloop: 1 mast, flush deck, teal sails", dict(length=28, masts=1, fc_len=0, poop_len=0, qd_len=8, qd_h=1.8,
                                                              sail_color="#1f6f78", emblem=None, beakhead=1.0,
                                                              figurehead=None, ports=6, gangway=("port", "starboard"),
                                                              stair_w=2.0, yards=4, seed=4)),
        ]
        x = 0.0
        labels = []
        for label, kw in sets:
            i = ship(x, 0, 0, yaw=PI / 2 + 0.3, **kw)
            labels.append((f"{label} [{i['tris']}]", x))
            x += 62.0
        _water(x / 2 - 31, 0, 700)
        nk.build()
        for t, xx in labels:
            _label(t, (xx, -22, 0.2), 1.6)
        cam = _preview_scene(res=(2400, 800))
        shots.append(_shoot(cam, (93, -215, 48), (93, 0, 10), os.path.join(outdir, "ship_params.png"), 34))
    # 4. the wreck in shallow water
    if want("wreck"):
        nk.reset()
        wi = wreck(0, 0, 0, yaw=0.45)                      # default: dark timber, no glow
        stamp["wreck"] = wi["tris"]
        print("WRECK", wi)
        wi2 = wreck(26, 0, 0, yaw=-0.3, sunk=0.35, broken=0.25, list_deg=-6, heel_deg=8, pairs=8, seed=7)
        wi3 = wreck(52, 0, 0, yaw=0.2, length=18, sunk=0.7, broken=0.85, list_deg=22, heel_deg=-3, pairs=11, seed=9,
                    glow=True)                              # the opt-in glow
        bedm = nk.mat_def("ship_preview_bed", "#1a8f92", 0.9, 0.0, "#12c4c0", 0.55)
        nk.add([(-60, -60, -0.7), (120, -60, -0.7), (120, 60, -0.7), (-60, 60, -0.7)], [[0, 1, 2, 3]], bedm)
        _water(30, 0, 300, alpha=0.45, mat=nk.mat_def("ship_preview_shallows", "#2fd0d0", 0.05, 0.0, "#12a0a8", 0.35, 0.42))
        nk.build()
        _label(f"default [{wi['tris']}]", (0, -12, 0.1), 1.2)
        _label(f"sunk .35 broken .25 [{wi2['tris']}]", (26, -12, 0.1), 1.2)
        _label(f"18 m sunk .7 broken .85 glow=True [{wi3['tris']}]", (52, -12, 0.1), 1.2)
        cam = _preview_scene()
        _light((0, 0, 2.0), (0.3, 1.0, 0.95), 300, 1.0)
        shots.append(_shoot(cam, (-12, -24, 13), (0, 0, 1.0), os.path.join(outdir, "wreck_sheet_view.png"), 32))
        shots.append(_shoot(cam, (26, -60, 26), (26, 0, 0.5), os.path.join(outdir, "wreck_variants.png"), 40))
        shots.append(_shoot(cam, (8, -9, 1.7), (0, 0, 1.6), os.path.join(outdir, "wreck_eye.png"), 24))
    # 5. small boats
    if want("boats"):
        nk.reset()
        r1 = rowboat(0, 0, 0, yaw=0.3)
        r2 = rowboat(4, 2, 0, yaw=-0.4, length=5.5, oars="rowing", bench_for_two=True, trim="gold", seed=2)
        r3 = rowboat(8, -1, 0, yaw=0.1, length=4.0, oars=None, lantern=True, seed=3)
        l1 = lantern_boat(3, -7, 0, yaw=PI / 2 + 0.1)
        l2 = lantern_boat(11, -6, 0, yaw=PI / 2 - 0.15, length=6.2, lanterns=7, colors=("#ff5a7a", "#ffcf5a"), seed=2)
        stamp.update(rowboat=r1["tris"], rowboat_bench=r2["tris"], lantern_boat=l1["tris"], lantern_boat_long=l2["tris"])
        print("BOATS", r1["tris"], r2["tris"], r3["tris"], l1["tris"], l2["tris"])
        _water(5, -3, 120)
        nk.build()
        cam = _preview_scene()
        for q in [r1["lantern"], r2["lantern"], r3["lantern"]] + l1["lanterns"][::2] + l2["lanterns"][::2]:
            _light(q, energy=40, size=0.1)
        shots.append(_shoot(cam, (-4, -19, 9), (5, -3, 0.3), os.path.join(outdir, "boats.png"), 32))
        shots.append(_shoot(cam, (5, -3.5, 30), (5, -3, 0), os.path.join(outdir, "boats_top.png"), 35))
    print("ASSET ship stamps", stamp)
    try:
        import subprocess
        subprocess.run(["magick", "montage", *shots, "-tile", "3x", "-geometry", "800x450+4+4", "-background", "#120c1a",
                        os.path.join(outdir, "ship_sheet.png")], check=True)
        print("ASSET sheet", os.path.join(outdir, "ship_sheet.png"))
    except Exception as e:  # noqa: BLE001
        print("montage failed", e)
    return shots


if __name__ == "__main__":
    out = A.preview_dir()
    if out:
        only = None
        a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        if "--only" in a:
            only = set(a[a.index("--only") + 1].split(","))
        preview(out, only)
