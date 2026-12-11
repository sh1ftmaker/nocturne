"""nkbake: baked surface detail for the park's flat-shaded low-poly lands (headless Blender 5.x, CPU only).

What it does, at export, with nothing for a land script to call (nk.export() calls hook() once, before
nk.build() merges the buckets into meshes):

  * COLOR_0 per face corner, linear, as docs/materials/AUTHORING.md asks:
        R  ambient occlusion      1 = open, 0 = a contact (AO_RANGE below: the whole 0..1 is used)
        G  curvature              0.5 flat, 1 convex edge, 0 concave
        B  height in the object   0 at its foot, 1 at its top
        A  free                   1
    A corner with NO bake is plain white (1, 1, 1): the runtime reads that as neutral (AO 1, curvature 0.5,
    height 0.5), and a material that takes COLOR_0 as a tint is not tinted by it.
  * R is normalised: raw occlusion (the distance-weighted share of the hemisphere that is blocked) of
    ao_toe = 0.04 or less stores 1.0, ao_full = 0.55 or more (a vertex at a plain wall foot) stores 0.0. Open
    ground, open roofs and open wall are exactly 1.0. Before, R ran 0.25..1 with a wall foot at 0.45, and a
    fifth of all vertices (corners buried in other geometry) held a constant 0.55 that smeared a grey film
    over every big face they belonged to; those corners are now open (nobody sees them).
  * AO is CONTACT occlusion: cosine-weighted rays over the hemisphere of every face corner against a BVH of
    the land's static geometry (plus boxes standing in for LanternTown houses), limited to CONFIG["distance"]
    metres and weighted (1 - d/distance) ** CONFIG["falloff"], so walls darken at their feet, under eaves,
    in arcades and between close buildings, while a deck 3 m overhead hardly counts (the light module's
    sky-visibility map does that broad shade; set falloff=1 in a land that wants it baked here too).
    The rays are cast in forked worker processes (mathutils BVHTree, about 0.25 M rays/s per core).
    The ray set is fixed per normal, so neighbouring corners agree and nothing is splotchy; the result is
    deterministic (no random numbers anywhere).
  * Large flat faces have too few vertices to hold a contact shadow, so long edges get extra vertices
    ("knots") where the AO along them is not linear: 0.5 and 1.6 m from each end and from the point where
    the edge runs into other geometry. A knot is decided per EDGE, so every face on that edge gets the
    same vertex (no T-junctions, no cracks); the faces are re-triangulated (constrained Delaunay). Big faces
    whose corners all sit in dark places also get points inside (0.7 m in from such a corner, or mid-face).
    Faces that look UP (ground, paving, decks, flat roofs) are different: their corners always take the value
    of the open face further in, and their contact shade is carried by CONTACT SKIRTS (see _skirt_plan):
    strips of the ground's own material, 0.02 m over it, along the foot of every wall that stands on it
    (walls of LanternTown houses included), with vertex rows on the contact line, 0.4 m and 1.2 m out.
    4 triangles per straight run of wall, 3 per outer corner; ordinary opaque geometry in the ground's own
    mesh (no texture, no draw call, nothing for the runtime to do). Knots and skirts share the budget.
    The budget is CONFIG["refine_budget"] x the static triangles (default 6 %), spent on the largest AO
    errors first; the count added is printed. A dark corner that gets no vertex is lifted, not smeared.
    Chosen over a sparse helper grid because the web shaders read plain vertex attributes: a grid would
    need a texture lookup and its own file, knots need nothing at run time.
  * The colours go into the buckets as b["c"], one RGBA per vertex (nk.build() carries that through its
    merge and exports it): vertices are split where the faces round them differ, as the glTF exporter does
    anyway for flat shading. After the export nk calls after_export(): the land GLB's COLOR_0 is packed
    from 16 to 8 bits. Far versions (far/<zone>.glb) are not baked and not touched.
  * Vertices buried in other geometry (walls sunk into the terrain, beams run into walls) are not sampled
    where they are (they would be black and smear down the whole face): the sample walks up the face
    until it is in the open.
  * Emissive and see-through materials, water and kit exports are left alone (no COLOR_0).
    DYN groups (rides) are occluded only by their own group, since they move.
  * The sky group (nk.sky(): castle, crag) is baked with the land as one scene, in the same layout; it gets
    colours only (never a vertex), and its triangles are not in the base the refine budget is a share of.
  * Nothing new can fail a build: if the skirts fail the land is baked without them, if the bake fails it is
    run again without the sky group and the skirts, and if that fails the land exports without COLOR_0.

Tuning (a land script, before nk.export):      import nkbake
    nkbake.configure(distance=3.0, strength=0.8)       # see CONFIG below for every knob
    with nkbake.exclude():                             # geometry added inside gets neutral colours
        nk.box(...)
    with nkbake.exclude(cast=False):                   # ... and does not darken its neighbours either
        nk.box(...)
    nkbake.configure(no_receive=("mymat_",), no_cast=("mymat_",))   # by material-name fragment
    NK_BAKE=0 in the environment (or nkbake.configure(enabled=False)) switches the whole bake off;
    NK_BAKE_REFINE=0 keeps the colours but adds no vertices (no knots, no skirts); NK_BAKE_SKIRT=0 no skirts.

Geometric helpers for asset authors and modellers (all parametric, all add geometry through nk.add, none
adds colliders; each returns {"tris": n, ...}): bevel_edges, add_beveled, inset_windows, quoins, strip,
plinth, string_course, cornice, eave. Triangle costs are in each docstring.

Inspect a GLB:   blender -b --factory-startup -P nkbake.py -- --inspect <file.glb>
Preview sheets:  blender -b --factory-startup -P nkbake.py -- --preview <file.glb> <out_dir> [--views x,y,z:x,y,z ...]
"""
import json
import math
import os
import struct
import sys
import time
import traceback

import numpy as np

import bpy
from mathutils import Vector
from mathutils import geometry as _geo
from mathutils.bvhtree import BVHTree

CONFIG = {
    "enabled": os.environ.get("NK_BAKE", "1") != "0",
    # ---- ambient occlusion (R)
    "distance": 4.0,        # metres: nothing further than this occludes
    "falloff": 2.0,         # occlusion weight (1 - d/distance) ** falloff; 1 = broad shade, 2 = contact only
    "ao_toe": 0.04,         # raw occlusion (share of the hemisphere, distance-weighted) that still stores R = 1 ...
    "ao_full": 0.55,        # ... and the raw occlusion that stores R = 0: a plain wall foot (see AO_RANGE below)
    "strength": 1.0,        # R = 1 - strength * normalised occlusion
    "floor": 0.0,           # R never goes below this
    "rays": 32,             # rays per face corner
    "bias": 0.06,           # metres: samples start this far off the surface
    "buried": 1.0,          # raw visibility given to a corner that is buried however far the sample walks: nobody
                            #   sees it, and whatever it holds is smeared over the visible part of its face, so it
                            #   must be "open" (it was 0.55, a mid grey over a fifth of all vertices)
    # ---- extra vertices on long edges
    "refine": os.environ.get("NK_BAKE_REFINE", "1") != "0",
    "refine_budget": 0.06,  # extra triangles allowed, as a share of the static triangles; largest AO errors first
    "lift": 0.85,           # how far a dark corner of a big face is raised to its open interior when no vertex holds it
    "refine_min_edge": 2.4,  # metres: shorter edges are never split
    "refine_knots": (0.5, 1.6),  # metres from each contact
    "refine_tol": 0.06,     # AO error (0..1) of the straight interpolation that justifies a knot
    # ---- contact skirts: strips laid on ground, decks, roofs and paving along the feet of walls (see _skirt)
    "skirt": os.environ.get("NK_BAKE_SKIRT", "1") != "0",
    "skirt_share": 0.5,     # share of the refine budget (triangles) the skirts may take; the knots get the rest
    "skirt_rings": (0.4, 1.2),  # metres out from the contact line: the shade is held at each, and ends at the last
    "skirt_gain": 1.6,      # the rows of a skirt hold the occlusion of their place times this (the real shade of a
                            #   wall on the ground is metres wide and faint; a skirt is 1.2 m and has to read)
    "skirt_lift": 0.02,     # metres over the surface they lie on
    "skirt_min_wall": 0.6,  # metres: lower things (kerbs, steps) get none
    "skirt_min_len": 0.45,  # metres along the wall: narrower faces (posts, round columns) get none
    "skirt_step": 4.0,      # metres between stations on a long wall (the ground under a strip must be flat between them)
    "skirt_path": 12.0,     # metres: contacts this near a PATH count up to three times as much when the budget is short
    # ---- curvature (G) and height (B)
    "curv_ref": 0.28,       # normal spread that counts as a full edge (a 90 degree arris is 0.29)
    "wear_width": 0.25,     # metres: faces wider than this fade to neutral G (a vertex cannot hold an edge
                            #   line across a big face; bevel the edge and the bevel strip carries it)
    "height_cell": 2.0,     # metres: how far round a vertex its foot (ground) and top are looked for
    # ---- what takes part
    "no_receive": ("water", "fall", "foam", "window", "neon", "bulb", "lamp", "lantern", "tungsten", "candle",
                   "glow", "screen", "crt", "glass"),
    "no_cast": ("water", "fall", "foam", "glass"),
    "lt_proxies": True,     # LanternTown houses occlude the ground and walls round them (as boxes)
    "workers": max(1, min(16, (os.cpu_count() or 2) // 2)),
}
_DEFAULTS = dict(CONFIG)
_STATE = {"live": False, "stats": None}
# What R means, and the ONE place it is defined (docs/materials/AUTHORING.md quotes it): R is stored over the
# whole 0..1 range. 1.0 = open (raw occlusion <= ao_toe), 0.0 = a contact (raw occlusion >= ao_full, what a
# vertex at a plain wall foot gets), linear between. A reader uses occlusion = 1 - R as it is: no rescale.
AO_RANGE = (0.0, 1.0)
# A corner that is NOT baked (emissive, see-through, excluded, a failed bake) is plain white. The runtime takes
# plain white as "no data" (AO 1, curvature 0.5, height 0.5), and on a material that knows nothing about the
# bake white is no tint at all. The old (1, 0.5, 0.5) rendered salmon wherever COLOR_0 was read as a colour.
NEUTRAL = (1.0, 1.0, 1.0, 1.0)


def configure(**kw):
    """Change bake settings for this build (see CONFIG). no_receive / no_cast are ADDED to the defaults."""
    for k, v in kw.items():
        if k not in CONFIG:
            raise KeyError(f"nkbake.configure: no setting '{k}' (have: {', '.join(sorted(CONFIG))})")
        CONFIG[k] = tuple(CONFIG[k]) + tuple(v) if k in ("no_receive", "no_cast") else v


def _nk():
    return sys.modules["nk"]


class exclude:
    """with nkbake.exclude(): ...   geometry added inside keeps neutral colours (receive=False) and, with
    cast=False, does not occlude anything else. exclude(receive=True, cast=False) = shaded but casts nothing."""

    def __init__(self, receive=False, cast=True):
        self.receive, self.cast = receive, cast

    def __enter__(self):
        self.mark = {k: len(b["f"]) for k, b in _nk()._buckets.items()}
        return self

    def __exit__(self, *exc):
        for k, b in _nk()._buckets.items():
            n0 = self.mark.get(k, 0)
            if len(b["f"]) > n0:
                b.setdefault("nkbake_x", []).append((n0, len(b["f"]), self.receive, self.cast))
        return False


# ====================================================================================== ray casting
_SCENES = []          # BVH trees, made before the workers are forked


def _local_dirs(n):
    i = np.arange(n) + 0.5
    r = np.sqrt(i / n)
    phi = i * 2.399963229728653
    return np.stack([r * np.cos(phi), r * np.sin(phi), np.sqrt(np.maximum(1 - r * r, 0))], 1)


def _job_hemi(scene, O, N, sl):
    """Per sample: (occlusion 0..1, share of rays that hit a back face, 1 if straight up is a back face)."""
    bvh = _SCENES[scene]
    rc = bvh.ray_cast
    dist, p, R = CONFIG["distance"], CONFIG["falloff"], CONFIG["rays"]
    L = _local_dirs(R)
    O, N = O[sl], N[sl]
    m = len(O)
    out = np.zeros((m, 3))
    up = (0.0, 0.0, 1.0)
    for s in range(0, m, 4096):
        n = N[s:s + 4096]
        ref = np.where(np.abs(n[:, 2:3]) < 0.9, [[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]])
        t = np.cross(ref, n)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
        b = np.cross(n, t)
        D = (L[None, :, 0, None] * t[:, None, :] + L[None, :, 1, None] * b[:, None, :]
             + L[None, :, 2, None] * n[:, None, :]).tolist()
        ol = O[s:s + 4096].tolist()
        for i, o in enumerate(ol):
            occ, back = 0.0, 0
            for d in D[i]:
                loc, nr, _idx, ds = rc(o, d, dist)
                if loc is not None:
                    w = 1.0 - ds / dist
                    occ += w * w if p == 2.0 else w ** p
                    if nr[0] * d[0] + nr[1] * d[1] + nr[2] * d[2] > 0.0:
                        back += 1
            loc, nr, _idx, ds = rc(o, up, 80.0)
            out[s + i] = (occ / R, back / R, 1.0 if loc is not None and nr[2] > 0.0 else 0.0)
    return out


def _job_rays(scene, O, D, M, sl):
    """Per ray: distance to the first hit, or -1."""
    rc = _SCENES[scene].ray_cast
    out = []
    for o, d, m in zip(O[sl].tolist(), D[sl].tolist(), M[sl].tolist()):
        out.append(rc(o, d, m)[3] if m > 1e-6 else None)
    return np.array([-1.0 if v is None else v for v in out], dtype=np.float64).reshape(-1, 1)


def _pmap(fn, m, cols):
    """fn(slice) -> (k, cols) array, run over m items in forked workers (strided, so the load is even)."""
    W = CONFIG["workers"]
    if m == 0:
        return np.zeros((0, cols))
    if W <= 1 or m < 3000 or not hasattr(os, "fork"):
        return fn(slice(0, m, 1))
    sys.stdout.flush()
    sys.stderr.flush()
    kids = []
    try:
        for w in range(W):
            r, wr = os.pipe()
            pid = os.fork()
            if pid == 0:
                code = 1
                try:
                    os.close(r)
                    res = np.ascontiguousarray(fn(slice(w, m, W)), dtype=np.float64)
                    with os.fdopen(wr, "wb") as f:
                        f.write(res.tobytes())
                    code = 0
                except BaseException:  # noqa: BLE001
                    traceback.print_exc()
                finally:
                    os._exit(code)
            os.close(wr)
            kids.append((pid, r))
    except OSError:
        for pid, r in kids:
            os.close(r)
            os.waitpid(pid, 0)
        return fn(slice(0, m, 1))
    out = np.zeros((m, cols))
    bad = False
    for w, (pid, r) in enumerate(kids):
        with os.fdopen(r, "rb") as f:
            buf = f.read()
        _pid, st = os.waitpid(pid, 0)
        k = len(range(w, m, W))
        if st != 0 or len(buf) != k * cols * 8:
            bad = True
            continue
        out[w::W] = np.frombuffer(buf, dtype=np.float64).reshape(k, cols)
    if bad:
        raise RuntimeError("nkbake: a ray worker failed")
    return out


# ====================================================================================== geometry
def _pk(P):
    q = np.round(P * 1000.0).astype(np.int64)
    return (q[:, 0] * np.int64(1000003) + q[:, 1]) * np.int64(998244353) + q[:, 2]


def _sk(P, N):
    qn = np.round(N * 24.0).astype(np.int64) + 24
    return _pk(P) * np.int64(117659) + (qn[:, 0] * 49 + qn[:, 1]) * 49 + qn[:, 2]


def _unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def _match(mat, words):
    return any(w in mat for w in words)


def _mat_flags(nk, mat):
    d = nk._custom.get(mat) or nk.PALETTE.get(mat)
    emissive = bool(d) and bool(d[3]) and d[4] > 0.5
    alpha = bool(d) and d[5] < 1
    recv = not (emissive or alpha or _match(mat, CONFIG["no_receive"]))
    cast = not (emissive or alpha or _match(mat, CONFIG["no_cast"]))
    return recv, cast


def _prepare(nk, b, mat):
    """Per-face side data of a bucket: receive, cast, and the face's own width (for G), kept through refine."""
    nf = len(b["f"])
    recv, cast = _mat_flags(nk, mat)
    R, C = [recv] * nf, [cast] * nf
    for n0, n1, r, c in b.get("nkbake_x", ()):
        for i in range(n0, min(n1, nf)):
            R[i] = R[i] and r
            C[i] = C[i] and c
    b["nkbake_m"] = {"recv": R, "cast": C, "dim": None}


class Soup:
    """Numpy view of a list of buckets: vertices, loops (face corners), faces."""

    def __init__(self, items):
        self.items = items
        P, lv, fl, fb, sm, rc, cs = [], [], [], [], [], [], []
        self.voff, self.loff, self.foff = [0], [0], [0]
        nv = nl = 0
        for bi, (_key, b) in enumerate(items):
            P.append(np.array([v[:] for v in b["v"]], dtype=np.float64).reshape(-1, 3))
            lens = np.fromiter((len(f) for f in b["f"]), dtype=np.int64, count=len(b["f"]))
            flat = np.fromiter((i for f in b["f"] for i in f), dtype=np.int64, count=int(lens.sum()))
            lv.append(flat + nv)
            fl.append(lens)
            fb.append(np.full(len(lens), bi, dtype=np.int64))
            sm.append(np.array(b["s"], dtype=bool))
            rc.append(np.array(b["nkbake_m"]["recv"], dtype=bool))
            cs.append(np.array(b["nkbake_m"]["cast"], dtype=bool))
            nv += len(b["v"])
            nl += len(flat)
            self.voff.append(nv)
            self.loff.append(nl)
            self.foff.append(self.foff[-1] + len(lens))
        cat = lambda a, dt: np.concatenate(a) if a else np.zeros(0, dtype=dt)  # noqa: E731
        self.P = np.concatenate(P) if P else np.zeros((0, 3))
        self.lv, self.flen, self.fb = cat(lv, np.int64), cat(fl, np.int64), cat(fb, np.int64)
        self.fsm, self.frecv, self.fcast = cat(sm, bool), cat(rc, bool), cat(cs, bool)
        self.nf, self.nl = len(self.flen), len(self.lv)
        self.fstart = np.concatenate([[0], np.cumsum(self.flen)]).astype(np.int64)
        self.lf = np.repeat(np.arange(self.nf), self.flen)
        self.nxt = np.arange(self.nl) + 1
        self.prv = np.arange(self.nl) - 1
        if self.nf:
            self.nxt[self.fstart[1:] - 1] = self.fstart[:-1]
            self.prv[self.fstart[:-1]] = self.fstart[1:] - 1
        p, pn = self.P[self.lv], self.P[self.lv[self.nxt]]
        s0 = self.fstart[:-1]
        if self.nf:
            cr = np.add.reduceat(np.cross(p, pn), s0, axis=0)
            self.fc = np.add.reduceat(p, s0, axis=0) / self.flen[:, None]
            self.elen = np.linalg.norm(pn - p, axis=1)
            self.fmaxe = np.maximum.reduceat(self.elen, s0)
        else:
            cr, self.fc, self.elen, self.fmaxe = np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0), np.zeros(0)
        self.farea = 0.5 * np.linalg.norm(cr, axis=1)
        self.fn = _unit(cr)
        # corner normals: the face's, or the smooth vertex normal
        self.cn = self.fn[self.lf].copy()
        sl = self.fsm[self.lf]
        if sl.any():
            vn = np.zeros_like(self.P)
            np.add.at(vn, self.lv[sl], cr[self.lf[sl]])
            self.cn[sl] = _unit(vn[self.lv[sl]])
        d = self.fc[self.lf] - p
        self.cdist = np.linalg.norm(d, axis=1)
        self.cin = d / np.maximum(self.cdist, 1e-9)[:, None]

    def weld_key(self):
        """Vertices at one place in one bucket (one material) are one vertex for curvature and height."""
        vb = np.repeat(np.arange(len(self.items)), np.diff(self.voff))
        return _pk(self.P) * np.int64(4099) + vb

    def polys(self):
        """(vertex list, cast faces) for the BVH."""
        faces = []
        k = 0
        for _key, b in self.items:
            off, C = self.voff[k], b["nkbake_m"]["cast"]
            faces.extend([off + i for i in f] for f, c in zip(b["f"], C) if c and len(f) >= 3)
            k += 1
        return self.P.tolist(), faces


class Sampler:
    """AO at (position, normal) samples of one scene, each computed once."""

    def __init__(self, scene):
        self.scene = scene
        self.k = np.zeros(0, dtype=np.int64)
        self.v = np.zeros((0, 3))
        self.rays = 0
        self.flipped = 0

    def blend(self, P, N, target, w=0.65):
        """Raise the visibility stored for samples (position, normal) towards target (never lowers it)."""
        if not len(P) or not len(self.k):
            return
        k = _sk(P, N)
        i = np.minimum(np.searchsorted(self.k, k), len(self.k) - 1)
        ok = self.k[i] == k
        np.maximum.at(self.v[:, 0], i[ok], (1 - w) * self.v[i[ok], 0] + w * target[ok])

    def _run(self, O, N, raw=False):
        self.rays += len(O) * (CONFIG["rays"] + 1)
        r = _pmap(lambda sl: _job_hemi(self.scene, O, N, sl), len(O), 3)
        bur = ((r[:, 2] > 0) & (r[:, 1] >= 0.25)) | (r[:, 1] >= 0.6)
        return (1.0 - r[:, 0], bur, r[:, 2] > 0) if raw else (1.0 - r[:, 0], bur)

    def _eval(self, p, n, inw, d):
        eps = CONFIG["bias"]
        nud = inw * np.minimum(0.04, 0.25 * d)[:, None]
        vis, bur = self._run(p + n * eps + nud, n)
        # a face that looks into its own solid (inside-out winding, or a card seen from behind) is black for
        # no visible reason: if its other side is in the open, that is the side people see, so use it
        ii = np.nonzero(~bur & (vis < 0.35))[0]
        if len(ii):
            vf, bf, uf = self._run(p[ii] - n[ii] * eps + nud[ii], -n[ii], raw=True)
            ok = ~bf & ~uf & (vf > vis[ii] + 0.3)
            vis[ii[ok]] = vf[ok]
            self.flipped += int(ok.sum())
        bur0 = bur.copy()
        lo = np.zeros(len(p))                              # furthest step known to be buried
        hi = np.full(len(p), -1.0)                         # nearest step known to be in the open
        for frac in (0.15, 0.4, 0.75):
            ii = np.nonzero(bur)[0]
            if not len(ii):
                break
            v2, b2 = self._run(p[ii] + n[ii] * eps + inw[ii] * (frac * d[ii])[:, None], n[ii])
            ok = ~b2
            vis[ii[ok]] = v2[ok]
            bur[ii[ok]] = False
            hi[ii[ok]] = frac
            lo[ii[~ok]] = frac
        # a vertex sunk into the ground or a wall: close in on where its face comes out into the open, so
        # that it carries the contact shadow of that place (not the brightness further up the face)
        ii = np.nonzero(bur0 & ~bur & (hi * d > 0.12))[0]
        for _ in range(4):
            if not len(ii):
                break
            mid = (lo[ii] + hi[ii]) / 2
            v2, b2 = self._run(p[ii] + n[ii] * eps + inw[ii] * (mid * d[ii])[:, None], n[ii])
            lo[ii] = np.where(b2, mid, lo[ii])
            hi[ii] = np.where(b2, hi[ii], mid)
            vis[ii[~b2]] = v2[~b2]
            ii = ii[(hi[ii] - lo[ii]) * d[ii] > 0.1]
        vis[bur] = CONFIG["buried"]
        return np.stack([vis, bur0.astype(np.float64), bur.astype(np.float64)], 1)

    def get(self, P, N, inw, dist):
        """-> (m, 3): visibility 0..1, buried where it stands, still buried after walking."""
        if not len(P):
            return np.zeros((0, 3))
        keys = _sk(P, N)
        uk, first, inv = np.unique(keys, return_index=True, return_inverse=True)
        res = np.zeros((len(uk), 3))
        hit = np.zeros(len(uk), dtype=bool)
        if len(self.k):
            i = np.minimum(np.searchsorted(self.k, uk), len(self.k) - 1)
            hit = self.k[i] == uk
            res[hit] = self.v[i[hit]]
        miss = np.nonzero(~hit)[0]
        if len(miss):
            cnt = np.bincount(inv, minlength=len(uk)).astype(np.float64)
            s = np.stack([np.bincount(inv, weights=inw[:, c], minlength=len(uk)) for c in range(3)], 1)
            dm = np.bincount(inv, weights=dist, minlength=len(uk)) / cnt
            ln = np.linalg.norm(s, axis=1)
            s = np.where((ln > 0.2 * cnt)[:, None], s / np.maximum(ln, 1e-9)[:, None], 0.0)
            val = self._eval(P[first[miss]], N[first[miss]], s[miss], dm[miss])
            res[miss] = val
            k = np.concatenate([self.k, uk[miss]])
            v = np.concatenate([self.v, val])
            o = np.argsort(k, kind="stable")
            self.k, self.v = k[o], v[o]
        return res[inv]


# ====================================================================================== refinement
def _knots(L, da, db):
    k1, k2 = CONFIG["refine_knots"]
    cs, ts = [0.0, L], []
    for c in ((da if da > 0 else None), (L - db if db > 0 else None)):
        if c is not None and 0.15 < c < L - 0.15 and all(abs(c - x) > 0.3 for x in cs[2:]):
            cs.append(c)
            ts += [c - 0.08, c + 0.08]
    for c in cs:
        ts += [c - k1, c + k1]
        if L >= 5.0:
            ts += [c - k2, c + k2]
    out = []
    for t in sorted(t for t in ts if 0.3 <= t <= L - 0.3):
        if not out or t - out[-1] >= 0.3 or (out and t - out[-1] >= 0.12 and t - out[-1] <= 0.2):
            out.append(t)
    return out


def _fill(v, bz):
    """Buried entries take the value of the nearest entry in the open (the one before; else the one after)."""
    last = None
    for i in range(len(v)):
        if not bz[i]:
            last = v[i]
        elif last is not None:
            v[i] = last
    first = next((v[i] for i in range(len(v)) if not bz[i]), None)
    for i in range(len(v)):
        if not bz[i]:
            break
        v[i] = first
    return v


def _refine(S, sampler, cvis, budget_tris, split=None):
    """Decide knots on long edges and rebuild the faces round them. Returns (knots, triangles added).
    Faces of the sky group (S.fsky) never get a vertex: a dark corner of theirs is lifted instead.
    split, if given, is filled with {(bucket, face): [the faces it was cut into]}."""
    tol = CONFIG["refine_tol"]
    fsky = getattr(S, "fsky", None)
    if fsky is None:
        fsky = np.zeros(S.nf, dtype=bool)
    a, b = S.lv, S.lv[S.nxt]
    ll = np.nonzero(S.elen >= CONFIG["refine_min_edge"])[0]
    if not len(ll):
        return 0, 0
    vk = _pk(S.P)
    ka, kb = vk[a[ll]], vk[b[ll]]
    swap = ka > kb
    ek = np.where(swap, kb, ka) * np.int64(1000033) + np.where(swap, ka, kb)
    ue, first, einv = np.unique(ek, return_index=True, return_inverse=True)
    E = len(ue)
    fa, fb_ = a[ll[first]], b[ll[first]]
    fs = swap[first]
    A = S.P[np.where(fs, fb_, fa)]
    B = S.P[np.where(fs, fa, fb_)]
    L = np.linalg.norm(B - A, axis=1)
    U = (B - A) / np.maximum(L, 1e-9)[:, None]
    recv_l = S.frecv[S.lf[ll]] & ~fsky[S.lf[ll]]
    cand = np.bincount(einv, weights=recv_l, minlength=E) > 0
    # where does the edge run into other geometry? (a ray along it, just outside the solid)
    off = np.stack([np.bincount(einv, weights=S.fn[S.lf[ll], c], minlength=E) for c in range(3)], 1)
    ln = np.linalg.norm(off, axis=1)
    off = np.where((ln > 0.3)[:, None], off / np.maximum(ln, 1e-9)[:, None], S.fn[S.lf[ll[first]]]) * 0.03
    ce = np.nonzero(cand)[0]
    O = np.concatenate([A[ce] + off[ce] + U[ce] * 0.02, B[ce] + off[ce] - U[ce] * 0.02])
    D = np.concatenate([U[ce], -U[ce]])
    M = np.concatenate([L[ce], L[ce]]) - 0.04
    hit = _pmap(lambda sl: _job_rays(sampler.scene, O, D, M, sl), len(O), 1)[:, 0]
    sampler.rays += len(O)
    da = np.full(E, -1.0)
    db = np.full(E, -1.0)
    da[ce] = np.where(hit[:len(ce)] >= 0, hit[:len(ce)] + 0.02, -1.0)
    db[ce] = np.where(hit[len(ce):] >= 0, hit[len(ce):] + 0.02, -1.0)
    kts = [[] for _ in range(E)]
    Ll, dal, dbl = L.tolist(), da.tolist(), db.tolist()
    for e in ce.tolist():
        kts[e] = _knots(Ll[e], dal[e], dbl[e])
    K = np.fromiter((len(k) for k in kts), dtype=np.int64, count=E)
    koff = np.concatenate([[0], np.cumsum(K)])
    kt = np.fromiter((t for k in kts for t in k), dtype=np.float64, count=int(K.sum()))
    # AO at every knot, for every receiving face on the edge
    rl = np.nonzero(recv_l & (K[einv] > 0))[0]          # indices into ll
    if not len(rl):
        return 0, 0
    re_ = einv[rl]
    rep = K[re_]
    soff = np.concatenate([[0], np.cumsum(rep)])
    Mtot = int(soff[-1])
    owner = np.repeat(np.arange(len(rl)), rep)
    kidx = np.repeat(koff[re_], rep) + (np.arange(Mtot) - np.repeat(soff[:-1], rep))
    eo = re_[owner]
    pos = A[eo] + U[eo] * kt[kidx][:, None]
    lo = ll[rl][owner]                                   # the loop each sample belongs to
    fo = S.lf[lo]
    nrm = S.fn[fo].copy()
    smf = S.fsm[fo]
    if smf.any():
        sw = swap[rl][owner]
        nA = np.where(sw[:, None], S.cn[S.nxt[lo]], S.cn[lo])
        nB = np.where(sw[:, None], S.cn[lo], S.cn[S.nxt[lo]])
        w = (kt[kidx] / L[eo])[:, None]
        nrm[smf] = _unit(nA * (1 - w) + nB * w)[smf]
    c = S.fc[fo] - pos
    c -= np.sum(c * U[eo], axis=1, keepdims=True) * U[eo]
    cd = np.linalg.norm(c, axis=1)
    val = sampler.get(pos, nrm, c / np.maximum(cd, 1e-9)[:, None], cd)
    kv, kb_ = val[:, 0], val[:, 2] > 0
    # the two ends of each receiving loop, in the edge's own direction
    lr = ll[rl]
    sw = swap[rl]
    endA = np.where(sw, S.nxt[lr], lr)
    endB = np.where(sw, lr, S.nxt[lr])
    va, vb = cvis[endA, 0], cvis[endB, 0]
    ba, bb = cvis[endA, 1] > 0, cvis[endB, 1] > 0
    # quick reject: every knot within tol of both ends and no end buried
    dev = np.where(kb_, 0.0, np.maximum(np.abs(kv - va[owner]), np.abs(kv - vb[owner])))
    emax = np.zeros(E)
    np.maximum.at(emax, eo, dev)
    eb = np.zeros(E)
    np.maximum.at(eb, re_, (ba | bb).astype(np.float64))
    todo = (emax > tol) | ((eb > 0) & (emax > tol * 0.5))
    order = np.argsort(re_, kind="stable")
    bounds = np.concatenate([[0], np.nonzero(np.diff(re_[order]))[0] + 1, [len(order)]])
    kvl, kbl = kv.tolist(), kb_.tolist()
    val_, vbl, bal, bbl = va.tolist(), vb.tolist(), ba.tolist(), bb.tolist()
    sol = soff.tolist()
    kept = []                                            # (score, edge, t)
    for gi in range(len(bounds) - 1):
        js = order[bounds[gi]:bounds[gi + 1]].tolist()
        e = int(re_[js[0]])
        if not todo[e]:
            continue
        ts = kts[e]
        T = [0.0] + ts + [Ll[e]]
        profs, opens = [], [False] * len(T)
        for j in js:
            v = [val_[j]] + kvl[sol[j]:sol[j + 1]] + [vbl[j]]
            bz = [bal[j]] + kbl[sol[j]:sol[j + 1]] + [bbl[j]]
            if all(bz):
                continue
            for i, z in enumerate(bz):
                if not z:
                    opens[i] = True
            profs.append(_fill(v, bz))
        if not profs:
            continue
        idx = [0] + [i for i in range(1, len(T) - 1) if opens[i]] + [len(T) - 1]
        stack = [(0, len(idx) - 1)]
        while stack:
            i0, i1 = stack.pop()
            if i1 - i0 < 2:
                continue
            best, bi = 0.0, -1
            t0, t1 = T[idx[i0]], T[idx[i1]]
            for m in range(i0 + 1, i1):
                w = (T[idx[m]] - t0) / (t1 - t0)
                dv = max(abs(p[idx[m]] - (p[idx[i0]] * (1 - w) + p[idx[i1]] * w)) for p in profs)
                if dv > best:
                    best, bi = dv, m
            if best > tol:
                kept.append((best, e, T[idx[bi]]))
                stack.append((i0, bi))
                stack.append((bi, i1))
    inner_c = _inner_candidates(S, sampler, cvis)
    if not kept and not inner_c:
        return 0, 0
    # budget: a knot costs one triangle in every face on its edge
    faces_on = np.bincount(einv, minlength=E)
    kept.sort(key=lambda k: (-k[0], k[1], k[2]))
    if os.environ.get("NK_BAKE_DEBUG"):
        sc = np.array([k[0] for k in kept])
        print(f"NKBAKE debug: {len(inner_c)} inner points wanted; "
              f"{E} long edges, {len(ce)} candidates, {int(todo.sum())} profiled, {len(kept)} knots wanted "
              f"(cost {sum(int(faces_on[k[1]]) for k in kept)} tris, budget {budget_tris}); score pct 10/50/90 "
              f"{np.percentile(sc, [10, 50, 90]).round(3) if len(sc) else 0}; pierced {int((da > 0).sum())}")
    chosen, inner, cost = {}, {}, 0
    # candidates: a knot (one triangle in every face on its edge), a mid-face point (2), or ALL the corner
    # insets of one face together (2 each): a face with only some of its dark corners held shows a fan
    cands = [(k[0], int(faces_on[k[1]]), 0, k[1], k[2]) for k in kept]
    cands += [(k[0], 2, 1, k[1], k[2]) for k in inner_c if k[3] < 0]
    byface = {}
    for k in inner_c:
        if k[3] >= 0:
            byface.setdefault(k[1], []).append(k)
    cands += [(max(k[0] for k in ks), 2 * len(ks), 2, f, ks) for f, ks in byface.items()]
    cands.sort(key=lambda k: (-k[0], k[2], k[3]) + ((k[4],) if k[2] < 2 else ()))
    lost = []
    for score, c, kind, e, t in cands:
        if cost + c > budget_tris or (kind and fsky[e]):
            if kind == 2:
                lost += [(k[3], k[4]) for k in t]
            continue
        cost += c
        if kind == 0:
            chosen.setdefault(e, []).append(t)
        elif kind == 1:
            inner.setdefault(e, []).append(t)
        else:
            inner.setdefault(e, []).extend(k[2] for k in t)
    if lost:   # no vertex to hold the open interior: lift the dark corner instead of smearing it over the face
        li = np.array([k[0] for k in lost])
        sampler.blend(S.P[S.lv[li]], S.cn[li], np.array([k[1] for k in lost]), CONFIG["lift"])
    if not chosen and not inner:
        return 0, 0
    for e in chosen:
        chosen[e].sort()
    # rebuild every face that has a chosen edge or an inner point
    has = np.fromiter((e in chosen for e in range(E)), dtype=bool, count=E)
    tl = np.nonzero(has[einv])[0]                         # indices into ll
    loop_edge = dict(zip(ll[tl].tolist(), zip(einv[tl].tolist(), swap[tl].tolist())))
    touched = sorted(set(S.lf[ll[tl]].tolist()) | set(inner))
    Al, Ul = A.tolist(), U.tolist()
    newv = {}                                             # (bucket, edge, k) -> local vertex index
    added = nknots = 0
    fstart, lvl, fbl, fnl = S.fstart.tolist(), S.lv.tolist(), S.fb.tolist(), S.fn
    for f in touched:
        bi = fbl[f]
        b = S.items[bi][1]
        voff, lf0 = S.voff[bi], f - S.foff[bi]
        poly, pts = [], []
        for li in range(fstart[f], fstart[f + 1]):
            v = lvl[li] - voff
            poly.append(v)
            pts.append(b["v"][v])
            le = loop_edge.get(li)
            if le is None:
                continue
            e, sw_ = le
            ks = range(len(chosen[e]))
            for k in (reversed(ks) if sw_ else ks):
                key = (bi, e, k)
                nv = newv.get(key)
                if nv is None:
                    t = chosen[e][k]
                    co = Vector((Al[e][0] + Ul[e][0] * t, Al[e][1] + Ul[e][1] * t, Al[e][2] + Ul[e][2] * t))
                    nv = newv[key] = len(b["v"])
                    b["v"].append(co)
                    nknots += 1
                poly.append(nv)
                pts.append(b["v"][nv])
        nb = len(poly)
        for co in inner.get(f, ()):
            poly.append(len(b["v"]))
            b["v"].append(Vector(co))
            pts.append(b["v"][-1])
            nknots += 1
        n = Vector(fnl[f])
        u = (pts[1] - pts[0])
        u = (u - n * u.dot(n)).normalized()
        w = n.cross(u)
        p2 = [Vector(((p - pts[0]).dot(u), (p - pts[0]).dot(w))) for p in pts]
        tris = None
        try:
            ov, _oe, of, orig_v, _a, _b = _geo.delaunay_2d_cdt(p2, [], [list(range(nb))], 1, 1e-5)
            if len(ov) == len(p2) and all(len(o) == 1 for o in orig_v):
                mp = [o[0] for o in orig_v]
                tris = [[poly[mp[i]] for i in t] for t in of if len(t) == 3]
                if len(tris) != nb - 2 + 2 * (len(poly) - nb):
                    tris = None
        except Exception:  # noqa: BLE001
            tris = None
        if tris is None:
            tris = [[poly[0], poly[i], poly[i + 1]] for i in range(1, nb - 1)]
        old = len(b["f"][lf0]) - 2
        m = b["nkbake_m"]
        b["f"][lf0] = tris[0]
        for t in tris[1:]:
            b["f"].append(t)
            b["s"].append(b["s"][lf0])
            m["recv"].append(m["recv"][lf0])
            m["cast"].append(m["cast"][lf0])
            m["dim"].append(m["dim"][lf0])
        added += len(tris) - old
        if split is not None:
            nf1 = len(b["f"])
            split[(bi, lf0)] = [lf0] + list(range(nf1 - (len(tris) - 1), nf1))
    return nknots, added


def _inner_candidates(S, sampler, cvis):
    """Points INSIDE big flat faces. A corner that sits in an occluded place (under a cap, at the ground, in
    an angle) would smear its darkness across the whole face, so an 'inset' point 0.7 m in from such a corner
    holds the open value there; a grid point holds a face whose middle differs from all of that.
    -> [(score, face, (x, y, z), corner loop or -1, visibility there), ...]"""
    tol = CONFIG["refine_tol"] * 1.5
    dim = np.where(S.flen == 3, 2.0, 1.0) * S.farea / np.maximum(S.fmaxe, 1e-9)
    bigm = S.frecv & ~S.fsm & (S.farea >= 2.0) & (dim >= 0.9)
    big = np.nonzero(bigm)[0]
    if not len(big):
        return []
    # corner insets
    cl = np.nonzero(bigm[S.lf])[0]
    # ground, decks and flat roofs (faces that look up): their contact shade is carried by the skirts, so a
    # corner in a dark place takes the value of the open face further in, always (whatever the budget)
    upf = S.fn[S.lf[cl], 2] > 0.7
    step = np.where(upf, np.minimum(2.0, 0.45 * S.cdist[cl]), np.minimum(0.7, 0.35 * S.cdist[cl]))
    ipos = S.P[S.lv[cl]] + S.cin[cl] * step[:, None]
    fs, P, lv, fn = S.fstart.tolist(), S.P, S.lv, S.fn
    pos, owner = [], []
    for f in big.tolist():
        pts = P[lv[fs[f]:fs[f + 1]]]
        n = fn[f]
        e = np.roll(pts, -1, axis=0) - pts
        ln = np.linalg.norm(e, axis=1)
        u = e[int(np.argmax(ln))] / max(float(ln.max()), 1e-9)
        w = np.cross(n, u)
        x, y = (pts - pts[0]) @ u, (pts - pts[0]) @ w
        x0, x1, y0, y1 = x.min(), x.max(), y.min(), y.max()
        nx = int(min(3, max(1, round((x1 - x0) / 3.5))))
        ny = int(min(3, max(1, round((y1 - y0) / 3.5))))
        xn, yn = np.roll(x, -1), np.roll(y, -1)
        el = np.maximum(np.hypot(xn - x, yn - y), 1e-9)
        for i in range(nx):
            for j in range(ny):
                px, py = x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny
                d = ((xn - x) * (py - y) - (yn - y) * (px - x)) / el     # signed distance to every side
                if d.min() < 0.9:                                         # outside (or concave), or too near
                    continue
                pos.append(pts[0] + u * px + w * py)
                owner.append(f)
    gpos = np.array(pos).reshape(-1, 3)
    gown = np.array(owner, dtype=np.int64)
    allp = np.concatenate([ipos, gpos])
    alln = np.concatenate([fn[S.lf[cl]], fn[gown]])
    val = sampler.get(allp, alln, np.zeros_like(allp), np.ones(len(allp)))
    iv, gv = val[:len(cl)], val[len(cl):]
    out = []
    # an inset is wanted where the open interior is brighter than its corner
    cv = cvis[cl, 0].copy()
    iok = (iv[:, 2] == 0) & (iv[:, 1] == 0)
    sc = np.where(iok, iv[:, 0] - cv, 0.0)
    bu = np.nonzero(bigm & (S.fn[:, 2] > 0.7))[0]
    if len(bu):                                            # ... or of its middle, if that is more open still
        cval = sampler.get(S.fc[bu], S.fn[bu], np.zeros((len(bu), 3)), np.ones(len(bu)))
        mid = np.zeros(S.nf)
        mid[bu] = np.where(cval[:, 1] == 0, cval[:, 0], 0.0)
        if len(gown):                                      # the middle may be under something that stands on the face
            np.maximum.at(mid, gown, np.where((gv[:, 1] == 0) & (gv[:, 2] == 0) & (S.fn[gown, 2] > 0.7), gv[:, 0], 0.0))
        tgt = np.maximum(np.where(iok, iv[:, 0], 0.0), mid[S.lf[cl]])
        lf_ = upf & (tgt - cv > 0.02)
        if lf_.any():
            sampler.blend(S.P[S.lv[cl[lf_]]], S.cn[cl[lf_]], tgt[lf_], 1.0)
            cvis[cl[lf_], 0] = tgt[lf_]
    for i in np.nonzero((sc > tol) & ~upf)[0].tolist():
        out.append((float(sc[i]), int(S.lf[cl[i]]), tuple(ipos[i].tolist()), int(cl[i]), float(iv[i, 0])))
    # a grid point is wanted where the middle differs from what the insets (else the corners) say
    num = np.bincount(S.lf[cl], weights=np.where(iok, iv[:, 0], cv), minlength=S.nf)
    ref = num / np.maximum(np.bincount(S.lf[cl], minlength=S.nf), 1)
    if len(gown):
        dev = np.abs(gv[:, 0] - ref[gown])
        ok = (gv[:, 2] == 0) & (gv[:, 1] == 0) & (dev > tol)
        for i in np.nonzero(ok)[0].tolist():
            out.append((float(dev[i]), int(gown[i]), tuple(gpos[i].tolist()), -1, float(gv[i, 0])))
    return out


# ====================================================================================== contact skirts
# Vertex AO needs a vertex where the shade is. A wall has them at its foot; the ground it stands on does not:
# a 40 m paving quad, a deck or a flat roof has its corners somewhere else entirely. Cutting loops into those
# faces costs 8 to 12 triangles per wall segment (the face must be re-triangulated round every inserted point,
# every neighbour sharing a cut edge needs the same point, and where a strip crosses several faces each one
# pays), several times what the refine budget holds, and a mistake cracks the ground. So the contact shade of
# the ground is carried by a SKIRT instead: strips of the ground's own material laid skirt_lift above it along
# the foot of every wall, with a vertex row on the contact line and one at each of skirt_rings (0.4 and 1.2 m).
# The rows hold the true AO of their place; the last row holds exactly what the ground under it shows there,
# so the strip's rim cannot be seen. Materials are procedural in world space, so the strip shows the pattern
# of the ground it covers. It is ordinary opaque geometry in the ground's own static mesh: no texture, no new
# draw call, no blending or sorting, nothing for the runtime to know. 4 triangles per straight run of wall
# (2 with one ring), 3 per outer corner. The ground is never cut, so it cannot crack.
_DOWN = (0.0, 0.0, -1.0)
_UP = (0.0, 0.0, 1.0)


def _job_skirt(scene, A, rings, nfm, fmap, okg, fmat, sl):
    """Per station (a point on the foot line of a wall face): where the wall meets a surface, and the surface
    under each ring. Row: [points found (0 = no contact), offset from the wall, then (z, soup face) per point]."""
    rc = _SCENES[scene].ray_cast
    minw = CONFIG["skirt_min_wall"]
    npt = 1 + len(rings)
    rows = A[sl].tolist()
    out = np.zeros((len(rows), 2 + 2 * npt))
    fmap, okg, fmat = fmap.tolist(), okg.tolist(), fmat.tolist()

    def surface(px, py, z, reach, mat):
        """The ground-like face under (px, py) within reach of z, in the open: (z, soup face) or None."""
        loc, nr, idx, _d = rc((px, py, z + 0.3), _DOWN, 0.3 + reach)
        if loc is None or nr[2] <= 0.5 or idx >= nfm:
            dbg[0 if loc is None else 1 if nr[2] <= 0.5 else 2] += 1
            return None
        f = fmap[idx]
        if not okg[f] or (mat is not None and fmat[f] != mat):
            dbg[3 if not okg[f] else 4] += 1
            return None
        l2, n2, _i, _d = rc((px, py, loc[2] + 0.04), _UP, 80.0)
        if l2 is not None and n2[2] > 0.0:                 # under the skin of a solid: nobody sees it
            dbg[5] += 1
            return None
        return loc[2], f

    dbg = [0] * 6

    for i, (x, y, nx, ny, zlo, zhi, k) in enumerate(rows):
        zend = zlo - 0.06
        done = None
        why = 0
        for off in (0.03, 0.18, 0.4):                      # a plinth or base course may stand in front of the foot
            ox, oy = x + nx * off, y + ny * off
            z = zhi - 0.02
            for _ in range(6):
                if z <= zend:
                    break
                loc, nr, idx, _d = rc((ox, oy, z), _DOWN, z - zend)
                if loc is None:
                    why = max(why, 1)
                    break
                zc = loc[2]
                why = max(why, 2 if nr[2] <= 0.5 else 3 if zhi - zc < minw else 4 if idx >= nfm else 5 if not okg[fmap[idx]] else 6)
                if nr[2] > 0.5 and zhi - zc >= minw and idx < nfm and okg[fmap[idx]]:
                    f0 = fmap[idx]
                    l2, n2, _i, _d = rc((ox, oy, zc + 0.04), _UP, 80.0)
                    if l2 is not None and n2[2] > 0.0:
                        why = max(why, 7)
                        break                              # inside a solid: try further out
                    sh = k * (zc - zlo)                    # a leaning wall: its foot line moves with the height
                    pts = [(zc, f0)]
                    for r in rings:
                        dd = off - 0.02 + r
                        s = surface(x + nx * (dd + sh), y + ny * (dd + sh), zc, 0.08 + 0.3 * r, fmat[f0])
                        if s is None or abs(s[0] - zc) > 0.08 + 0.3 * r:
                            break
                        pts.append(s)
                    if len(pts) >= 2:
                        done = (off, pts)
                    break
                z = zc - 0.01
            if done:
                break
        if done:
            off, pts = done
            out[i, 0], out[i, 1] = len(pts), off
            for j, (zz, f) in enumerate(pts):
                out[i, 2 + 2 * j], out[i, 3 + 2 * j] = zz, f
        else:
            out[i, 1] = why
    if os.environ.get("NK_BAKE_DEBUG") and sl.start == 0:
        print("NKBAKE debug skirt ring failures (no hit, steep, lt, not ground, other material, buried):", dbg)
        sys.stdout.flush()
    return out


def _path_points(nk):
    """Points every 2 m along the land's PATH marks (Blender coordinates), or None."""
    out = []
    for m in nk._manifest:
        if m.get("kind") != "PATH":
            continue
        pts = [(p[0], -p[2]) for p in (m.get("props") or {}).get("points", ()) if len(p) >= 3]
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 2.0))
            out += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n)]
        out += pts[-1:]
    return np.array(out, dtype=np.float64) if out else None


def _skirt_plan(nk, S, scene, fmap, budget, houses=()):
    """Decide the strips. Nothing is changed here. -> None, or {"verts": [(x, y, z, soup face under it, edge)],
    "faces": [[vertex, ...]], "tris": n, ...}"""
    rings = tuple(sorted(float(r) for r in CONFIG["skirt_rings"] if r > 0.05))
    if budget < 4 or not rings or not S.nf:
        return None
    lift, step = CONFIG["skirt_lift"], max(0.5, CONFIG["skirt_step"])
    npt = 1 + len(rings)
    rdist = (0.0,) + rings
    fsky = getattr(S, "fsky", np.zeros(S.nf, dtype=bool))
    names = sorted({k[1] for k, _b in S.items})
    mid = {n: i for i, n in enumerate(names)}
    fmat = np.array([mid[k[1]] for k, _b in S.items], dtype=np.int64)[S.fb]
    okg = S.frecv & ~fsky & (S.fn[:, 2] > 0.5)
    s0 = S.fstart[:-1]
    z = S.P[S.lv, 2]
    zmin, zmax = np.minimum.reduceat(z, s0), np.maximum.reduceat(z, s0)
    nh = np.hypot(S.fn[:, 0], S.fn[:, 1])
    ux, uy = -S.fn[:, 1] / np.maximum(nh, 1e-9), S.fn[:, 0] / np.maximum(nh, 1e-9)
    sl = S.P[S.lv, 0] * ux[S.lf] + S.P[S.lv, 1] * uy[S.lf]
    smin, smax = np.minimum.reduceat(sl, s0), np.maximum.reduceat(sl, s0)
    wall = (S.fcast & (np.abs(S.fn[:, 2]) < 0.12) & (zmax - zmin >= CONFIG["skirt_min_wall"])
            & (smax - smin >= CONFIG["skirt_min_len"]) & (S.farea > 0.2))
    wf = np.nonzero(wall)[0]
    # ---- stations: both ends of each wall face and every `step` metres between
    fs, lvl = S.fstart.tolist(), S.lv
    rows, owner, spos = [], [], []
    for f in wf.tolist():
        pts = S.P[lvl[fs[f]:fs[f + 1]]]
        u = (float(ux[f]), float(uy[f]))
        n = (float(S.fn[f, 0] / nh[f]), float(S.fn[f, 1] / nh[f]))
        s = pts[:, 0] * u[0] + pts[:, 1] * u[1]
        zz = pts[:, 2]
        a, b = float(s.min()), float(s.max())
        d0 = float((pts[:, 0] * n[0] + pts[:, 1] * n[1]).mean())      # the wall plane, at its mean height
        zm = float(zz.mean())
        k = -float(S.fn[f, 2]) / float(nh[f])
        m = max(1, int(math.ceil((b - a) / step - 1e-6)))
        sn, zn = np.roll(s, -1), np.roll(zz, -1)
        for j in range(m + 1):
            sj = a + (b - a) * j / m
            sq = min(max(sj, a + 0.02), b - 0.02)                      # just inside the face, for its height there
            cr = (s - sq) * (sn - sq) <= 0
            cr &= np.abs(sn - s) > 1e-9
            if cr.sum() < 2:
                continue
            zc = zz[cr] + (sq - s[cr]) * (zn[cr] - zz[cr]) / (sn[cr] - s[cr])
            zlo, zhi = float(zc.min()), float(zc.max())
            if zhi - zlo < CONFIG["skirt_min_wall"]:
                continue
            dd = d0 + k * (zlo - zm)
            rows.append((u[0] * sj + n[0] * dd, u[1] * sj + n[1] * dd, n[0], n[1], zlo, zhi, k))
            owner.append(f)
            spos.append(sj)
    # the walls of LanternTown houses (they are not in this file, but they stand on its ground)
    for hi_, (x, y, zf, c, s_, (x0, x1, y0, y1), h, solid) in enumerate(houses):
        if not solid:
            continue
        cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for side in range(4):
            (ax, ay), (bx, by) = cs[side], cs[(side + 1) % 4]
            L = math.hypot(bx - ax, by - ay)
            if L < CONFIG["skirt_min_len"]:
                continue
            ex, ey = (bx - ax) / L, (by - ay) / L
            nx, ny = ey, -ex                               # outward, for corners that run anticlockwise
            m = max(1, int(math.ceil(L / step - 1e-6)))
            for j in range(m + 1):
                lx, ly = ax + ex * L * j / m, ay + ey * L * j / m
                rows.append((x + lx * c - ly * s_, y + lx * s_ + ly * c, nx * c - ny * s_, nx * s_ + ny * c,
                             zf - 0.3, zf + min(h, 4.0), 0.0))
                owner.append(-1 - (hi_ * 4 + side))
                spos.append(L * j / m)
    if not rows:
        return None
    A = np.array(rows, dtype=np.float64)
    fml = fmap
    R = _pmap(lambda q: _job_skirt(scene, A, rings, len(fml), fml, okg, fmat, q), len(A), 2 + 2 * npt)
    cnt = R[:, 0].astype(np.int64)
    rc = _SCENES[scene].ray_cast
    if os.environ.get("NK_BAKE_DEBUG"):
        lt_ = np.array(owner) < 0
        print(f"NKBAKE debug skirt LT stations {int(lt_.sum())}: points {np.bincount(cnt[lt_], minlength=npt + 1).tolist()}, "
              f"why not {np.bincount(R[lt_ & (cnt == 0), 1].astype(np.int64), minlength=8).tolist()}")
        print(f"NKBAKE debug skirt: faces {S.nf}, cast&vertical {int((S.fcast & (np.abs(S.fn[:, 2]) < 0.12)).sum())}, "
              f"tall {int((S.fcast & (np.abs(S.fn[:, 2]) < 0.12) & (zmax - zmin >= CONFIG['skirt_min_wall'])).sum())}, "
              f"walls {len(wf)}, stations {len(A)}, points found per station "
              f"{np.bincount(cnt, minlength=npt + 1).tolist()}, why not {np.bincount(R[cnt == 0, 1].astype(np.int64), minlength=8).tolist()} (nothing, steep/back, low, lt, not ground, rings, buried), offsets {np.unique(R[cnt > 0, 1], return_counts=True)}")

    def point(i, j):
        """World position of ring j at station i (on the surface, not lifted)."""
        zc = R[i, 2]
        dd = (R[i, 1] - 0.02) + rdist[j] + A[i, 6] * (zc - A[i, 4])
        return (A[i, 0] + A[i, 2] * dd, A[i, 1] + A[i, 3] * dd, R[i, 2 + 2 * j])

    def flat(pa, pb, pc, pd, mat):
        """Is the surface under the quad pa pb pc pd (inner a b, outer d c) the plane of the quad, in one material?"""
        for t, w in ((0.5, 0.5), (0.2, 0.75), (0.8, 0.75), (0.5, 0.15)):
            p = [(pa[c] * (1 - t) + pb[c] * t) * (1 - w) + (pd[c] * (1 - t) + pc[c] * t) * w for c in range(3)]
            loc, nr, idx, _d = rc((p[0], p[1], p[2] + 0.3), _DOWN, 0.6)
            if loc is None or abs(loc[2] - p[2]) > 0.012 or idx >= len(fml) or fmat[fml[idx]] != mat or nr[2] <= 0.5:
                return False
        return True

    # ---- strips between neighbouring stations of one face; straight runs are merged
    strips = []                                            # [station a, station b, points per station, length, wall height]
    n = len(A)
    i = 0
    own = owner
    while i < n - 1:
        j = i + 1
        if own[j] != own[i] or cnt[i] < 2 or cnt[j] < 2:
            i += 1
            continue
        c = int(min(cnt[i], cnt[j]))
        mat = fmat[int(R[i, 3])]
        ds = spos[j] - spos[i]
        ok = (ds > 0.2 and fmat[int(R[j, 3])] == mat and abs(R[i, 2] - R[j, 2]) <= 0.05 + 0.5 * ds
              and abs(R[i, 1] - R[j, 1]) < 1e-6
              and flat(point(i, 0), point(j, 0), point(j, c - 1), point(i, c - 1), mat))
        if not ok:
            i += 1
            continue
        # extend while the next station lies on the same straight line of ground
        e = j
        while e + 1 < n and own[e + 1] == own[i] and cnt[e + 1] >= c and fmat[int(R[e + 1, 3])] == mat \
                and abs(R[e + 1, 1] - R[i, 1]) < 1e-6:
            t = (spos[e] - spos[i]) / (spos[e + 1] - spos[i])
            if any(abs(R[e, 2 + 2 * q] - (R[i, 2 + 2 * q] * (1 - t) + R[e + 1, 2 + 2 * q] * t)) > 0.006 for q in range(c)):
                break
            if not flat(point(e, 0), point(e + 1, 0), point(e + 1, c - 1), point(e, c - 1), mat):
                break
            e += 1
        h = min(A[i, 5] - R[i, 2], A[e, 5] - R[e, 2])
        strips.append([i, e, c, spos[e] - spos[i], float(h)])
        i = e
    if not strips:
        return None
    # ---- the same strip found from two coplanar faces is laid once
    seen, uniq = set(), []
    for st in strips:
        pa, pb = point(st[0], 0), point(st[1], 0)
        key = tuple(sorted((tuple(round(v * 25) for v in pa), tuple(round(v * 25) for v in pb))))
        if key not in seen:
            seen.add(key)
            uniq.append(st)
    strips = uniq
    # ---- priority: long, under a tall wall, near a path
    mids = np.array([[(point(st[0], 0)[c] + point(st[1], 0)[c]) / 2 for c in range(2)] for st in strips])
    near = np.zeros(len(strips))
    pp = _path_points(nk)
    if pp is not None and len(pp):
        for q in range(0, len(mids), 2048):
            d = np.sqrt(((mids[q:q + 2048, None, :] - pp[None, :, :]) ** 2).sum(-1)).min(1)
            near[q:q + 2048] = np.clip(1.0 - d / max(CONFIG["skirt_path"], 1e-6), 0, 1)
    score = [st[3] * min(st[4], 3.0) * (1.0 + 2.0 * float(near[q])) for q, st in enumerate(strips)]
    order = sorted(range(len(strips)), key=lambda q: (-round(score[q], 4), strips[q][0]))
    want = sum(2 * (st[2] - 1) for st in strips)
    picked, cost = [], 0
    reserve = int(budget * 0.85)                           # the rest is for the corners of what was picked
    for q in order:
        c = 2 * (strips[q][2] - 1)
        if cost + c > reserve:
            continue
        cost += c
        picked.append(q)
    if not picked:
        return None
    picked.sort()
    # ---- geometry
    verts, vidx, faces = [], {}, []

    def vert(i, j, edge):
        key = (i, j, edge)
        v = vidx.get(key)
        if v is None:
            p = point(i, j)
            v = vidx[key] = len(verts)
            sh = shift.get(i, (0.0, 0.0))
            verts.append((p[0], p[1], p[2] + lift, int(R[i, 3 + 2 * j]), edge, p[0] + sh[0], p[1] + sh[1]))
        return v

    # A row at the end of a wall stands at its corner, where half the wall is missing from its sky: the shade
    # measured there is far lighter than along the wall, and it would be drawn out over the whole strip. So
    # an end row is MEASURED a little way along its wall (it stays where it is).
    shift = {}

    ends = {}                                              # corner of the wall plan -> [(strip, station, other station)]
    for q in picked:
        a, b, c, _l, _h = strips[q]
        for st_, ot in ((a, b), (b, a)):
            key = (round(A[st_, 0] * 12.5), round(A[st_, 1] * 12.5))
            ends.setdefault(key, []).append((q, st_, ot))
    partner = {}                                           # (strip, station) -> (strip, station) round an outer corner
    cont = set()                                           # ends where a strip carries straight on
    for key in sorted(ends):
        cand = [e for dx in (-1, 0, 1) for dy in (-1, 0, 1) for e in ends.get((key[0] + dx, key[1] + dy), ())]
        for (q1, s1, o1) in ends[key]:
            for (q2, s2, o2) in cand:
                if q1 == q2 or abs(R[s1, 2] - R[s2, 2]) > 0.05 or math.hypot(A[s1, 0] - A[s2, 0], A[s1, 1] - A[s2, 1]) > 0.06:
                    continue
                dot = A[s1, 2] * A[s2, 2] + A[s1, 3] * A[s2, 3]
                if dot > 0.95:
                    cont.add((q1, s1))
                    continue
                # an outer corner: the other wall runs away behind this wall's face
                back = (A[o2, 0] - A[s1, 0]) * A[s1, 2] + (A[o2, 1] - A[s1, 1]) * A[s1, 3]
                back2 = (A[o1, 0] - A[s2, 0]) * A[s2, 2] + (A[o1, 1] - A[s2, 1]) * A[s2, 3]
                if dot > -0.5 and back < -0.05 and back2 < -0.05 and strips[q1][2] == strips[q2][2] \
                        and fmat[int(R[s1, 3])] == fmat[int(R[s2, 3])] and (q1, s1) not in partner \
                        and (q2, s2) not in partner:
                    partner[(q1, s1)] = (q2, s2)
                    partner[(q2, s2)] = (q1, s1)
    for q in picked:
        a, b, c, ln_, _h = strips[q]
        for st_, ot in ((a, b), (b, a)):
            if (q, st_) not in cont and ln_ > 1e-6:
                k_ = min(0.75, 0.3 * ln_) / math.hypot(A[ot, 0] - A[st_, 0], A[ot, 1] - A[st_, 1])
                shift[st_] = ((A[ot, 0] - A[st_, 0]) * k_, (A[ot, 1] - A[st_, 1]) * k_)
    for q in picked:
        a, b, c, _l, _h = strips[q]
        row = {}
        for st_ in (a, b):
            free = (q, st_) not in partner and (q, st_) not in cont   # a loose end: the shade fades out along it
            row[st_] = [vert(st_, j, bool(j == c - 1 or (free and j > 0))) for j in range(c)]
        for j in range(c - 1):
            faces.append([row[a][j], row[a][j + 1], row[b][j + 1], row[b][j]])
    for (q1, s1) in sorted(partner):
        q2, s2 = partner[(q1, s1)]
        if (q2, s2) < (q1, s1) and partner.get((q2, s2)) == (q1, s1):
            continue                                       # the pair is laid once
        c = strips[q1][2]
        add = 1 + 2 * (c - 2)
        if cost + add > budget:
            continue
        r1 = [vert(s1, j, j == c - 1) for j in range(c)]
        r2 = [vert(s2, j, j == c - 1) for j in range(c)]
        p0, p1, p2 = verts[r1[0]], verts[r1[1]], verts[r2[1]]
        up = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0]) > 0
        fan = [[r1[0], r1[1], r2[1]]] + [[r1[j], r1[j + 1], r2[j + 1], r2[j]] for j in range(1, c - 1)]
        faces += fan if up else [f[::-1] for f in fan]
        cost += add
    # what the first pass left goes to more strips (no corners for those)
    if cost < budget:
        have = set(picked)
        for q in order:
            c = 2 * (strips[q][2] - 1)
            if q in have or cost + c > budget:
                continue
            a, b, cc, _l, _h = strips[q]
            ra = [vert(a, j, j > 0) for j in range(cc)]
            rb = [vert(b, j, j > 0) for j in range(cc)]
            for j in range(cc - 1):
                faces.append([ra[j], ra[j + 1], rb[j + 1], rb[j]])
            cost += c
            have.add(q)
        picked = sorted(have)
    return {"verts": verts, "faces": faces, "tris": sum(len(f) - 2 for f in faces), "strips": len(picked),
            "found": len(strips), "want": want, "walls": int(len(wf)), "stations": int(len(A)),
            "metres": float(sum(strips[q][3] for q in picked)), "metres_all": float(sum(st[3] for st in strips)),
            "corners": len(partner)}


def _skirt_apply(S, plan, split):
    """Add the planned strips to the buckets of the ground they lie on. S is the soup the plan was made on;
    split = {(bucket, face): [faces it became in refine]}. -> per added face corner
    (bucket, face, corner, bucket under, face under, w0, w1, w2, edge)."""
    tess = _geo.tessellate_polygon
    tri_of = {}

    def tris_under(f):
        """The triangles soup face f is made of now, as local face indices of its bucket (cut up if need be)."""
        bi = int(S.fb[f])
        lf0 = f - S.foff[bi]
        got = tri_of.get(f)
        if got is not None:
            return bi, got
        b = S.items[bi][1]
        m = b["nkbake_m"]
        out = []
        for lf in split.get((bi, lf0), [lf0]):
            face = b["f"][lf]
            if len(face) == 3:
                out.append(lf)
                continue
            tt = [[face[i] for i in t] for t in tess([[b["v"][i] for i in face]])]
            if len(tt) != len(face) - 2:
                tt = [[face[0], face[i], face[i + 1]] for i in range(1, len(face) - 1)]
            nrm = S.fn[f]
            fixed = []
            for t in tt:                                   # keep the face's winding
                a, c, d = b["v"][t[0]], b["v"][t[1]], b["v"][t[2]]
                if (c - a).cross(d - a).dot(Vector(nrm)) < 0:
                    t = [t[0], t[2], t[1]]
                fixed.append(t)
            b["f"][lf] = fixed[0]
            out.append(lf)
            for t in fixed[1:]:
                out.append(len(b["f"]))
                b["f"].append(t)
                b["s"].append(b["s"][lf])
                m["recv"].append(m["recv"][lf])
                m["cast"].append(m["cast"][lf])
                m["dim"].append(m["dim"][lf])
        tri_of[f] = out
        return bi, out

    def locate(x, y, f):
        bi, cand = tris_under(f)
        b = S.items[bi][1]
        best = None
        for lf in cand:
            p0, p1, p2 = (b["v"][i] for i in b["f"][lf])
            den = (p1.y - p2.y) * (p0.x - p2.x) + (p2.x - p1.x) * (p0.y - p2.y)
            if abs(den) < 1e-12:
                continue
            w0 = ((p1.y - p2.y) * (x - p2.x) + (p2.x - p1.x) * (y - p2.y)) / den
            w1 = ((p2.y - p0.y) * (x - p2.x) + (p0.x - p2.x) * (y - p2.y)) / den
            w2 = 1.0 - w0 - w1
            mn = min(w0, w1, w2)
            if best is None or mn > best[0]:
                best = (mn, lf, w0, w1, w2)
        if best is None:
            raise ValueError("no triangle under a skirt vertex")
        w = [max(0.0, v) for v in best[2:]]
        sw = sum(w) or 1.0
        return bi, best[1], w[0] / sw, w[1] / sw, w[2] / sw

    under = [locate(v[0], v[1], v[3]) for v in plan["verts"]]
    vnew = {}
    out = []
    for face in plan["faces"]:
        bi = under[face[0]][0]                             # the bucket of the ground under its first vertex
        b = S.items[bi][1]
        m = b["nkbake_m"]
        loc = []
        for v in face:
            i = vnew.get((bi, v))
            if i is None:
                i = vnew[(bi, v)] = len(b["v"])
                b["v"].append(Vector(plan["verts"][v][:3]))
            loc.append(i)
        lf = len(b["f"])
        b["f"].append(loc)
        b["s"].append(False)
        m["recv"].append(True)
        m["cast"].append(False)
        m["dim"].append(1.0)
        for k, v in enumerate(face):
            u = under[v]
            pv = plan["verts"][v]
            out.append((bi, lf, k, u[0], u[1], u[2], u[3], u[4], 1.0 if pv[4] else 0.0, pv[5], pv[6], pv[2]))
    return out


def _skirt_loops(S, rows):
    """The rows of _skirt_apply as loop indices of the final soup S."""
    r = np.array(rows, dtype=np.float64).reshape(-1, 12)
    foff = np.array(S.foff, dtype=np.int64)
    loop = S.fstart[foff[r[:, 0].astype(np.int64)] + r[:, 1].astype(np.int64)] + r[:, 2].astype(np.int64)
    u0 = S.fstart[foff[r[:, 3].astype(np.int64)] + r[:, 4].astype(np.int64)]
    return {"loop": loop, "under": np.stack([u0, u0 + 1, u0 + 2], 1), "w": r[:, 5:8], "edge": r[:, 8] > 0, "at": r[:, 9:12]}


# ====================================================================================== curvature, height
def _curvature(S):
    """Per loop: signed curvature -1 (concave) .. +1 (convex), before the face-width fade."""
    if not S.nl:
        return np.zeros(0)
    _u, wid = np.unique(S.weld_key(), return_inverse=True)
    lw = wid[S.lv]
    p = S.P[S.lv]
    e1 = _unit(S.P[S.lv[S.nxt]] - p)
    e0 = _unit(S.P[S.lv[S.prv]] - p)
    ang = np.arccos(np.clip(np.sum(e0 * e1, axis=1), -1, 1))
    n = S.fn[S.lf]
    nw = len(_u)
    s = np.stack([np.bincount(lw, weights=ang * n[:, c], minlength=nw) for c in range(3)], 1)
    w = np.bincount(lw, weights=ang, minlength=nw)
    mag = 1.0 - np.linalg.norm(s, axis=1) / np.maximum(w, 1e-9)
    nn = _unit(s)[lw]
    sg = np.bincount(lw, weights=-(np.sum(nn * e1, axis=1) + np.sum(nn * e0, axis=1)), minlength=nw)
    cur = np.clip(mag / CONFIG["curv_ref"], 0, 1) * np.where(sg >= 0, 1.0, -1.0)
    cur[w < 1e-6] = 0.0
    return cur[lw]


def _height(S):
    """Per loop: 0 at the foot of what the vertex belongs to, 1 at its top; 0.5 on ground-like sheets.
    Lands are one connected mass (terraces, walls, stairs), so 'the object' is taken locally: the foot is the
    ground sheet (terrain, paving, deck) under the vertex, the top is the highest thing standing within
    height_cell metres of it. A house runs 0..1 from its terrace to its roof, a lamp from the paving to its
    lantern, and the wall between two terraces from the lower one to its coping."""
    out = np.full(S.nl, 0.5)
    if not S.nl:
        return out
    _u, wid = np.unique(S.weld_key(), return_inverse=True)
    nw = len(_u)
    lab = np.arange(nw)
    a, b = wid[S.lv], wid[S.lv[S.nxt]]
    for _ in range(200):                                   # connected pieces by min-label propagation
        m = np.minimum(lab[a], lab[b])
        new = lab.copy()
        np.minimum.at(new, a, m)
        np.minimum.at(new, b, m)
        new = new[new]
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    _c, comp = np.unique(lab, return_inverse=True)
    nc = len(_c)
    vc = comp[wid]                                         # piece of every vertex
    P = S.P
    lo = np.full((nc, 3), np.inf)
    hi = np.full((nc, 3), -np.inf)
    np.minimum.at(lo, vc, P)
    np.maximum.at(hi, vc, P)
    ext = hi - lo
    area = ext[:, 0] * ext[:, 1]
    ground = (area > 9.0) & (ext[:, 2] < 0.25 * np.sqrt(np.maximum(area, 0)))
    cell = max(0.5, CONFIG["height_cell"])
    x0, y0 = P[:, 0].min(), P[:, 1].min()
    nx = int((P[:, 0].max() - x0) / cell) + 3
    ny = int((P[:, 1].max() - y0) / cell) + 3
    ci = (((P[:, 0] - x0) / cell).astype(np.int64) + 1) * ny + ((P[:, 1] - y0) / cell).astype(np.int64) + 1
    gv = ground[vc]
    glo = np.full(nx * ny, np.inf)
    ghi = np.full(nx * ny, -np.inf)
    top = np.full(nx * ny, -np.inf)
    bot = np.full(nx * ny, np.inf)
    np.minimum.at(glo, ci[gv], P[gv, 2])
    np.maximum.at(ghi, ci[gv], P[gv, 2])
    np.maximum.at(top, ci, P[:, 2])
    np.minimum.at(bot, ci, P[:, 2])

    def spread(g, fn):                                     # over the 3 x 3 cells round each cell
        g = g.reshape(nx, ny)
        o = g.copy()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                sh = np.roll(np.roll(g, dx, 0), dy, 1)
                o = fn(o, sh)
        return o.ravel()

    top3, bot3 = spread(top, np.maximum), spread(bot, np.minimum)
    glo3, ghi3 = spread(glo, np.minimum), spread(ghi, np.maximum)
    lv = S.lv
    z, c = P[lv, 2], ci[lv]
    g = np.where(ghi[c] <= z + 0.3, ghi[c], np.where(glo[c] <= z + 0.3, glo[c], -np.inf))
    g = np.where(np.isfinite(g), g, np.where(ghi3[c] <= z + 0.3, ghi3[c], np.where(glo3[c] <= z + 0.3, glo3[c], bot3[c])))
    ok = np.isfinite(g) & np.isfinite(top3[c])
    g = np.where(ok, np.minimum(g, z), z)
    h = np.clip((z - g) / np.maximum(np.where(ok, top3[c], z) - g, 0.5), 0, 1)
    return np.where(ground[vc[lv]] | ~ok, 0.5, h)


# ====================================================================================== the bake
_LT_FOOT = {}


def _lt_foot(nk, name):
    """Where the walls of a LanternTown house really stand, in its own footprint frame (x across, y deep,
    metres at scale 1): (x0, x1, y0, y1), or None for the catalogue box. The catalogue's width and depth are the
    box round everything (stoops, awnings, eaves), so a shade laid along it would float in front of the wall:
    this takes, per side, the outermost plane that holds real wall area in the lowest 1.2 m (the base course)."""
    if name in _LT_FOOT:
        return _LT_FOOT[name]
    out = None
    try:
        if name.startswith(tuple(getattr(nk, "SOLID_LT", ()))):
            import lodkit as lk
            cat = nk.catalog()[name]
            file = cat["file"]
            lodp = os.path.join(nk.GLB_DIR, "lt", "lod.json")
            if os.path.exists(lodp):
                with open(lodp) as f:
                    file = (json.load(f).get(name) or cat)["file"]
            doc, blob = lk.read_glb(os.path.join(nk.GLB_DIR, "lt", file))
            C, N = [], []
            for p in lk.primitives(doc, blob):
                pos, idx = np.asarray(p["pos"], dtype=np.float64), np.asarray(p["idx"], dtype=np.int64)
                if not len(idx):
                    continue
                a, b, c = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
                C.append((a + b + c) / 3.0)
                N.append(np.cross(b - a, c - a) / 2.0)
            C, N = np.concatenate(C), np.concatenate(N)
            ar = np.linalg.norm(N, axis=1)
            keep = (C[:, 1] > 0.1) & (C[:, 1] < 1.2) & (ar > 1e-6)
            C, N, ar = C[keep], N[keep], ar[keep]
            lo, hi = cat["min"], cat["max"]
            res = []
            for ax, sg in ((0, -1.0), (0, 1.0), (2, -1.0), (2, 1.0)):
                m = N[:, ax] * sg > 0.85 * ar
                if ar[m].sum() < 2.0:
                    res = None
                    break
                q = np.round(C[m, ax] / 0.1).astype(np.int64)
                w = np.bincount(q - q.min(), weights=ar[m])
                big = np.nonzero(w >= 0.3 * w.max())[0]     # the outermost plane that is a wall, not a step or a lamp
                k = int(big.max() if sg > 0 else big.min()) + int(q.min())
                sel = q == k
                res.append(float(np.clip((C[m, ax][sel] * ar[m][sel]).sum() / ar[m][sel].sum(), lo[ax], hi[ax])))
            if res and res[1] - res[0] > 0.3 * (hi[0] - lo[0]) and res[3] - res[2] > 0.3 * (hi[2] - lo[2]):
                out = (round(res[0], 3), round(res[1], 3), round(-res[3], 3), round(-res[2], 3))   # glTF -z = Blender +y
    except Exception as e:  # noqa: BLE001 - the catalogue box will do
        print(f"NKBAKE note: no wall line for LanternTown model {name} ({e!r}); using its box")
        out = None
    _LT_FOOT[name] = out
    return out


def _lt_houses(nk):
    """The LanternTown houses of the manifest: [(x, y, floor z, cos, sin, (x0, x1, y0, y1) local, height, solid)]."""
    out = []
    if not CONFIG["lt_proxies"]:
        return out
    for m in nk._manifest:
        if m.get("kind") != "BUILDING":
            continue
        try:
            sc = (m.get("props") or {}).get("scale", 1.0)
            w, d, h = nk.lt_size(m["id"], sc)
        except Exception:  # noqa: BLE001
            continue
        ft = _lt_foot(nk, m["id"])
        r = tuple(v * sc for v in ft) if ft else (-w / 2, w / 2, -d / 2, d / 2)
        yaw = m.get("yaw", 0.0)
        out.append((m["pos"][0], -m["pos"][2], m["pos"][1], math.cos(yaw), math.sin(yaw), r, h, ft is not None))
    return out


def _lt_boxes(nk, houses=None):
    """Boxes standing in for the LanternTown houses of the manifest: (verts, faces)."""
    V, F = [], []
    for x, y, z, c, s, (x0, x1, y0, y1), h, _solid in (_lt_houses(nk) if houses is None else houses):
        n = len(V)
        for dz in (0.0, h):
            for dx, dy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                V.append((x + dx * c - dy * s, y + dx * s + dy * c, z + dz))
        F += [[n + i for i in q] for q in ([3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6],
                                           [3, 0, 4, 7])]
    return V, F


def _scene(S, extra=None):
    V, F = S.polys()
    if extra and extra[0]:
        n = len(V)
        V = V + [list(v) for v in extra[0]]
        F = F + [[n + i for i in f] for f in extra[1]]
    if not F:
        V, F = [(0, 0, -1e6), (1, 0, -1e6), (0, 1, -1e6)], [[0, 1, 2]]
    _SCENES.append(BVHTree.FromPolygons(V, F, all_triangles=False, epsilon=0.0))
    return len(_SCENES) - 1


def _colours(S, sampler, over=None):
    """over: the corners of the contact skirts (see _skirt_loops): they take G, B and, on their rim, R from the
    ground they lie on.
    Colours per face corner of a soup, written into its buckets as b["c"] (one RGBA per VERTEX, the form
    nk.build() carries through its merge): vertices are split where the faces round them differ, which is
    what the glTF exporter does anyway for flat shading, so the GLB grows by the colours only."""
    rl = np.nonzero(S.frecv[S.lf])[0]
    col = np.empty((S.nl, 4), dtype=np.float32)
    col[:] = NEUTRAL
    care = np.ones(S.nl, dtype=bool)
    if len(rl):
        val = sampler.get(S.P[S.lv[rl]], S.cn[rl], S.cin[rl], S.cdist[rl])
        vis = val[:, 0]
        toe, full = CONFIG["ao_toe"], CONFIG["ao_full"]
        occ = np.clip((1.0 - vis - toe) / max(full - toe, 1e-6), 0.0, 1.0)      # AO_RANGE: 0 open .. 1 contact
        col[rl, 0] = np.clip(1.0 - CONFIG["strength"] * occ, CONFIG["floor"], 1.0)
        dim = np.concatenate([np.asarray(b["nkbake_m"]["dim"], dtype=np.float64) for _k, b in S.items])
        k = np.clip(CONFIG["wear_width"] / np.maximum(dim, 1e-6), 0, 1)[S.lf]
        col[rl, 1] = (0.5 + 0.5 * _curvature(S) * k)[rl]
        col[rl, 2] = _height(S)[rl]
        # corners nobody sees (buried, or the underside of something lying on the ground) do not get a
        # vertex of their own: they stay welded to their neighbours, so the mesh keeps its islands
        care[rl] = ~((val[:, 2] > 0) | ((S.fn[S.lf[rl], 2] < -0.7) & (vis < 0.3)))
        care &= ~_ground_huggers(S)[S.lf]
    bad = ~np.isfinite(col).all(axis=1)
    col[bad] = NEUTRAL
    sm = S.fsm[S.lf]
    if over is not None and len(over["loop"]):
        if sm.any():                                       # smooth faces show one colour per vertex: use that
            cnt = np.maximum(np.bincount(S.lv[sm], minlength=len(S.P)), 1)
            for i in range(4):
                col[sm, i] = (np.bincount(S.lv[sm], weights=col[sm, i], minlength=len(S.P)) / cnt)[S.lv[sm]]
        base = (col[over["under"]].astype(np.float64) * over["w"][:, :, None]).sum(1)
        ol = over["loop"]
        col[ol, 1:3] = base[:, 1:3]
        sv = sampler.get(over["at"], S.cn[ol], np.zeros((len(ol), 3)), np.ones(len(ol)))
        so = np.clip((1.0 - sv[:, 0] - CONFIG["ao_toe"]) / max(CONFIG["ao_full"] - CONFIG["ao_toe"], 1e-6), 0.0, 1.0)
        own = 1.0 - np.clip(np.where(sv[:, 2] > 0, 1.0 - col[ol, 0], so) * CONFIG["skirt_gain"], 0.0, 1.0)
        col[ol, 0] = np.where(over["edge"], base[:, 0], np.minimum(own, base[:, 0]))
        care[ol] = True
    q = np.round(np.clip(col, 0, 1) * 255.0).astype(np.int64)
    # plain white means "not baked" to the runtime: a baked corner that happens to be open, sharp and on top
    # stays just short of it
    wh = S.frecv[S.lf] & (q[:, :3] >= 254).all(axis=1)
    q[wh, 2] = 253
    col[wh, 2] = 253.0 / 255.0
    code = (q[:, 0] << 24) | (q[:, 1] << 16) | (q[:, 2] << 8) | q[:, 3]
    for bi, (_key, b) in enumerate(S.items):
        l0, l1 = S.loff[bi], S.loff[bi + 1]
        if not S.frecv[S.foff[bi]:S.foff[bi + 1]].any():
            dict.pop(b, "c", None)
            continue
        nv = len(b["v"])
        lv = S.lv[l0:l1] - S.voff[bi]
        c, cd, cr = col[l0:l1].astype(np.float64), code[l0:l1].copy(), care[l0:l1]
        s = sm[l0:l1]
        if s.any():                                        # smooth faces: one colour per vertex, never split
            cnt = np.maximum(np.bincount(lv[s], minlength=nv), 1)[:, None]
            mean = np.stack([np.bincount(lv[s], weights=c[s, i], minlength=nv) for i in range(4)], 1) / cnt
            c[s] = mean[lv[s]]
            cd[s] = 0
            cr = cr | s
        cd = np.where(cr, cd, 0)
        key = (lv << 33) | ((~cr).astype(np.int64) << 32) | cd
        uk, first, inv = np.unique(key, return_index=True, return_inverse=True)
        uv = uk >> 33
        fv = np.concatenate([[True], uv[1:] != uv[:-1]])
        lead = np.maximum.accumulate(np.where(fv, np.arange(len(uk)), 0))
        dont = ((uk >> 32) & 1) > 0
        new = ~fv & ~dont
        vid = np.where(fv, uv, 0)
        vid[new] = nv + np.arange(int(new.sum()))
        vid = np.where(~fv & dont, vid[lead], vid)
        vcol = np.empty((nv + int(new.sum()), 4))
        vcol[:] = NEUTRAL
        own = fv | new
        vcol[vid[own]] = c[first[own]]
        V = b["v"]
        V.extend(V[i].copy() for i in uv[new].tolist())
        flat = vid[inv].tolist()
        F, o = [], 0
        for f in b["f"]:
            n = len(f)
            F.append(flat[o:o + n])
            o += n
        b["f"][:] = F
        b["c"] = [tuple(x) for x in vcol.tolist()]
    return col


def _ground_huggers(S):
    """Faces that look down from 0.01 to 0.3 m over the ground: nobody sees them, and nk._audit_facing judges
    them by the island of faces they are welded to, so they must stay welded (never get vertices of their own)."""
    out = np.zeros(S.nf, dtype=bool)
    nk = _nk()
    if not (nk._state.get("terrain") or nk._state.get("walks")):
        return out
    fc = S.fc
    for f in np.nonzero(S.fn[:, 2] < -0.7)[0].tolist():
        try:
            g = nk.ground(fc[f, 0], fc[f, 1], fc[f, 2])
        except Exception:  # noqa: BLE001
            continue
        out[f] = 0.0 <= fc[f, 2] - g <= 0.35
    return out


def _dims(S):
    """The face's own width (area / longest edge; a triangle's height), stored per bucket before refining."""
    d = np.where(S.flen == 3, 2.0, 1.0) * S.farea / np.maximum(S.fmaxe, 1e-9)
    for bi, (_key, b) in enumerate(S.items):
        b["nkbake_m"]["dim"] = d[S.foff[bi]:S.foff[bi + 1]].tolist()


def _snap(items):
    return [(len(b["v"]), list(b["f"]), list(b["s"]), {k: list(v) for k, v in b["nkbake_m"].items()}) for _k, b in items]


def _unsnap(items, snap):
    for (_k, b), (nv, f, s_, m) in zip(items, snap):
        del b["v"][nv:]
        b["f"][:], b["s"][:] = f, s_
        b["nkbake_m"] = m


def bake(nk, name="land", sky=True, skirt=True):
    """Bake colours into nk's buckets (b["c"], one RGBA per vertex), add the AO knots and the contact skirts.
    sky: the sky group (nk.sky(): castle, crag) is baked with the land, as one scene, so each shades the
    other; it gets colours only (never a vertex, and its triangles are not in the base of the refine budget)."""
    t0 = time.time()
    del _SCENES[:]
    static, skyb, groups = [], [], {}
    for key, b in nk._buckets.items():
        gid, mat, _chunk = key
        if gid == "sky" and not sky:
            continue                                       # left as its author made it (colours included)
        dict.pop(b, "c", None)                             # (dict.pop: a bucket class may guard its colours)
        if not b["f"]:
            continue
        _prepare(nk, b, mat)
        kind = nk._groups.get(gid, (None, None))[1] if gid not in (None, "sky") else None
        if gid == "sky":
            skyb.append((key, b))
        elif gid is None or kind == "KEEP":
            static.append((key, b))
        else:
            groups.setdefault(gid, []).append((key, b))
    stats = {"zone": name, "tris0": sum(len(f) - 2 for _k, b in static for f in b["f"]), "knots": 0, "added": 0,
             "rays": 0, "samples": 0, "skirt": 0, "sky": sum(len(f) - 2 for _k, b in skyb for f in b["f"])}
    items = static + skyb

    def soup():
        S_ = Soup(items)
        S_.fsky = np.arange(S_.nf) >= S_.foff[len(static)]
        return S_

    if items:
        S = soup()
        _dims(S)
        fmap = np.nonzero(S.fcast & (S.flen >= 3))[0]
        houses = _lt_houses(nk)
        sm = Sampler(_scene(S, _lt_boxes(nk, houses)))
        over = None
        budget = int(stats["tris0"] * CONFIG["refine_budget"]) if CONFIG["refine"] else 0
        plan = None
        if skirt and CONFIG["skirt"] and budget > 0 and static:
            ts = time.time()
            try:
                plan = _skirt_plan(nk, S, sm.scene, fmap, int(budget * CONFIG["skirt_share"]), houses)
            except Exception:  # noqa: BLE001 - a land must build whatever happens here
                traceback.print_exc()
                print(f"NKBAKE WARNING: contact skirts of {name} failed (above); baking without them")
                plan = None
            stats["skirt_s"] = time.time() - ts
        split = {}
        if budget > 0:
            rl = S.frecv[S.lf]
            cvis = np.zeros((S.nl, 3))
            cvis[rl] = sm.get(S.P[S.lv[rl]], S.cn[rl], S.cin[rl], S.cdist[rl])
            stats["knots"], stats["added"] = _refine(S, sm, cvis, budget - (plan["tris"] if plan else 0), split)
        if plan:
            snap = _snap(items)
            try:
                rows = _skirt_apply(S, plan, split)
                S2 = soup()
                over = _skirt_loops(S2, rows)
                if len(over["loop"]) and (over["under"].max() >= S2.nl or (S2.flen[S2.lf[over["under"][:, 0]]] != 3).any()):
                    raise ValueError("skirt corners do not line up with the ground under them")
                stats["skirt"] = plan["tris"]
                stats["skirt_info"] = {k: v for k, v in plan.items() if k not in ("verts", "faces")}
            except Exception:  # noqa: BLE001
                traceback.print_exc()
                print(f"NKBAKE WARNING: contact skirts of {name} could not be laid (above); baking without them")
                _unsnap(items, snap)
                over = None
        if stats["added"] or over is not None:
            S = soup()
        col = _colours(S, sm, over)
        if os.environ.get("NK_BAKE_DEBUG"):
            dm = np.where(S.flen == 3, 2.0, 1.0) * S.farea / np.maximum(S.fmaxe, 1e-9)
            bf = np.nonzero(S.frecv & ~S.fsky & (S.fn[:, 2] > 0.7) & (dm >= 1.5))[0]
            if len(bf):
                tv = sm.get(S.fc[bf], S.fn[bf], np.zeros((len(bf), 3)), np.ones(len(bf)))
                tr = 1.0 - np.clip((1.0 - tv[:, 0] - CONFIG["ao_toe"]) / (CONFIG["ao_full"] - CONFIG["ao_toe"]), 0, 1)
                fmn = (np.add.reduceat(col[:, 0].astype(np.float64), S.fstart[:-1]) / S.flen)[bf]
                okc = tv[:, 1] == 0
                w = S.farea[bf] * okc
                print(f"NKBAKE debug: up-facing faces over 1.5 m wide: {w.sum():.0f} m2, R at the centre true {np.average(tr, weights=w):.3f}, "
                      f"stored (corner mean) {np.average(fmn, weights=w):.3f}, mean |error| {np.average(np.abs(tr - fmn), weights=w):.3f}, "
                      f"area with error over 0.25: {100 * w[np.abs(tr - fmn) > 0.25].sum() / w.sum():.1f} %")
        stats["rays"] += sm.rays
        stats["samples"] += len(sm.k)
        stats["flipped"] = sm.flipped
        r = col[S.frecv[S.lf], 0]
        if len(r):
            fm = np.add.reduceat(col[:, 0].astype(np.float64), S.fstart[:-1]) / S.flen
            st_ = S.frecv & ~S.fsky
            up = st_ & (S.fn[:, 2] > 0.7)
            stats["ao_mean"] = float((fm * S.farea)[st_].sum() / max(S.farea[st_].sum(), 1e-9))
            stats["ao_up"] = float((fm * S.farea)[up].sum() / max(S.farea[up].sum(), 1e-9))
            stats["hist"] = (np.histogram(np.minimum(fm[st_], 0.9999), np.linspace(0, 1, 11), weights=S.farea[st_])[0]
                             / max(S.farea[st_].sum(), 1e-9)).tolist()
    for gid in sorted(groups):
        S = Soup(groups[gid])
        _dims(S)
        sm = Sampler(_scene(S))
        _colours(S, sm)
        stats["rays"] += sm.rays
        stats["samples"] += len(sm.k)
    for _key, b in nk._buckets.items():
        b.pop("nkbake_m", None)
    del _SCENES[:]
    stats["seconds"] = time.time() - t0
    return stats


# ====================================================================================== export hooks
def _glb_read(path):
    with open(path, "rb") as f:
        data = f.read()
    jl = struct.unpack_from("<I", data, 12)[0]
    js = json.loads(data[20:20 + jl])
    bo = 20 + jl
    bl = struct.unpack_from("<I", data, bo)[0] if bo + 8 <= len(data) else 0
    return js, memoryview(data)[bo + 8:bo + 8 + bl]


def _glb_write(path, js, blob):
    j = json.dumps(js, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    blob = bytes(blob) + b"\0" * (-len(blob) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j) + 8 + len(blob)))
        f.write(struct.pack("<I4s", len(j), b"JSON") + j)
        f.write(struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def pack_colours(path):
    """Rewrite a GLB's 16-bit COLOR_0 accessors as 8-bit (docs/materials/AUTHORING.md: 8 bits are enough).
    Returns (primitives with COLOR_0, primitives, colour bytes)."""
    js, blob = _glb_read(path)
    acc, views = js.get("accessors", []), js.get("bufferViews", [])
    prims = [p for m in js.get("meshes", []) for p in m["primitives"]]
    cols = {p["attributes"]["COLOR_0"] for p in prims if "COLOR_0" in p["attributes"]}
    used = {}
    for a in acc:
        if "bufferView" in a:
            used[a["bufferView"]] = used.get(a["bufferView"], 0) + 1
    conv = {}
    for ai in cols:
        a = acc[ai]
        if a.get("componentType") == 5123 and a.get("normalized") and used.get(a.get("bufferView")) == 1 \
                and not a.get("byteOffset") and "sparse" not in a:
            conv[a["bufferView"]] = a
    out = bytearray()
    nbytes = 0
    for vi, v in enumerate(views):
        o = v.get("byteOffset", 0)
        chunk = bytes(blob[o:o + v["byteLength"]])
        if vi in conv:
            a = conv[vi]
            ncomp = {"VEC3": 3, "VEC4": 4}[a["type"]]
            stride = v.get("byteStride", ncomp * 2)
            raw = np.frombuffer(chunk, dtype=np.uint8).reshape(-1, stride)[:a["count"], :ncomp * 2]
            u16 = np.ascontiguousarray(raw).view("<u2").astype(np.uint32)
            chunk = ((u16 * 255 + 32767) // 65535).astype(np.uint8).tobytes()
            a["componentType"] = 5121
            v.pop("byteStride", None)
            if ncomp == 3:
                v["byteStride"] = 4
                chunk = np.concatenate([np.frombuffer(chunk, np.uint8).reshape(-1, 3),
                                        np.full((a["count"], 1), 255, np.uint8)], 1).tobytes()
        out += b"\0" * (-len(out) % 4)
        v["byteOffset"] = len(out)
        v["byteLength"] = len(chunk)
        out += chunk
    for ai in cols:
        a = acc[ai]
        nbytes += a["count"] * {5121: 1, 5123: 2, 5126: 4}.get(a["componentType"], 4) * 4
    if conv:
        js["buffers"][0]["byteLength"] = len(out) + (-len(out) % 4)
        _glb_write(path, js, out)
    return sum(1 for p in prims if "COLOR_0" in p["attributes"]), len(prims), nbytes


def _after_export(path):
    before = os.path.getsize(path)
    n, total, nbytes = pack_colours(path)
    st = _STATE.get("stats") or {}
    st.update(prims=n, colour_bytes=nbytes, glb_bytes=os.path.getsize(path))
    print(f"NKBAKE {st.get('zone', '?')}: COLOR_0 (R ao, G curvature, B height; A is not ours) on {n} of {total} primitives, "
          f"{nbytes // 1024} KB of colour, packed to 8 bits ({before // 1024} KB -> {os.path.getsize(path) // 1024} KB)")
    if n == 0:
        print("NKBAKE WARNING: the buckets were coloured but the GLB has no COLOR_0")


def after_export(path):
    """Called by nk.export() right after the GLB is written (and before the far version is made from it):
    packs the land GLB's COLOR_0 to 8 bits and reports. Touches nothing but that one file; the far versions
    (far/<zone>.glb) are never baked or rewritten here."""
    if not _STATE["live"]:
        return
    _STATE["live"] = False
    try:
        _after_export(path)
    except Exception as e:  # noqa: BLE001
        print(f"NKBAKE WARNING: could not pack the colours of {os.path.basename(path)}: {e}")


def hook(nk, name, kit=False):
    """THE call from nk.export(), before nk.build(): bake into the buckets (b["c"], which build() carries
    through its merge and exports as COLOR_0). Never fails a build: on an error the land exports as before."""
    _STATE.update(live=False, stats=None)
    if kit or not CONFIG["enabled"]:
        return None
    snap = {k: (len(b["v"]), list(b["f"]), list(b["s"]), b.get("c")) for k, b in nk._buckets.items()}

    def undo():                                            # any half-done refinement, skirt or vertex split
        for k, b in nk._buckets.items():
            if k in snap:
                del b["v"][snap[k][0]:]
                b["f"][:], b["s"][:] = snap[k][1], snap[k][2]
            b.pop("c", None)
            if k in snap and snap[k][3] is not None and k[0] == "sky":
                b["c"] = snap[k][3]                        # what the sky group's author gave it
            b.pop("nkbake_m", None)

    try:
        st = bake(nk, name)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        undo()
        print(f"NKBAKE WARNING: bake of {name} failed (above); trying again without the sky group and the skirts")
        try:
            st = bake(nk, name, sky=False, skirt=False)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            undo()
            print(f"NKBAKE WARNING: bake of {name} failed (above); exporting without COLOR_0")
            return None
    _STATE.update(live=True, stats=st)
    tot = st["added"] + st.get("skirt", 0)
    print(f"NKBAKE {name}: AO {st['samples']} samples, {st['rays'] / 1e6:.1f} M rays, {st['seconds']:.1f} s "
          f"({CONFIG['workers']} workers); +{tot} triangles ({100.0 * tot / max(st['tris0'], 1):.1f} % of {st['tris0']}, "
          f"cap {100.0 * CONFIG['refine_budget']:.1f} %): knots +{st['knots']} vertices +{st['added']} triangles, "
          f"contact skirts +{st.get('skirt', 0)} triangles; sky group {st.get('sky', 0)} triangles baked, none added; "
          f"mean R by area {st.get('ao_mean', 1):.2f} (hidden faces included), up-facing {st.get('ao_up', 1):.2f}")
    if st.get("hist"):
        print(f"NKBAKE {name}: R by area, % per tenth from 0 (contact) to 1 (open): "
              + " ".join(f"{100 * v:.0f}" for v in st["hist"]))
    si = st.get("skirt_info")
    if si:
        print(f"NKBAKE {name}: contact skirts on {si['strips']} of {si['found']} wall feet, {si['metres']:.0f} of "
              f"{si['metres_all']:.0f} m ({si['corners'] // 2} outer corners), {si['tris']} triangles (all the feet found "
              f"would take {si['want']} and their corners); {si['walls']} wall faces, {si['stations']} stations, {st.get('skirt_s', 0):.1f} s")
    if st.get("flipped", 0) > 200:
        print(f"NKBAKE {name}: note: {st['flipped']} samples are on faces seen from behind (single-sided drapes and "
              f"ornaments, open shells, or faces wound the wrong way); they were shaded from their open side. "
              f"Closed solids that are inside out are listed by nk as 'INSIDE OUT' warnings")
    return st


# ====================================================================================== geometric helpers
def _is_obj(o):
    return hasattr(o, "data") and hasattr(o, "type")


def bevel_edges(obj, width=0.04, angle=30.0, segments=1):
    """Chamfer the hard edges of a piece so its silhouette catches light and its arrises carry G (curvature).

    obj: a (verts, faces) pair as for nk.add (returns a new (verts, faces) pair), or a Blender mesh object
    (bevelled in place, returned). width: metres across the chamfer face / 1.41 (the offset along each
    face); angle: only edges sharper than this many degrees between their faces are bevelled; segments: 1 =
    a flat chamfer, 2+ = rounder. Keep width at 0.02..0.08 for masonry and timber, up to 0.15 for plinth blocks.
    Cost: 2 triangles per bevelled edge and segment, plus 1 per corner (a box: 12 -> 44 triangles), so use
    it on what is seen from near (door surrounds, steps, plinths, balcony slabs, posts), not on whole walls.
    """
    import bmesh
    bm = bmesh.new()
    if _is_obj(obj):
        bm.from_mesh(obj.data)
    else:
        vs = [bm.verts.new(v) for v in obj[0]]
        for f in obj[1]:
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update()
    lim = math.radians(angle)
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > lim]
    if edges and width > 0:
        bmesh.ops.bevel(bm, geom=edges, offset=width, offset_type="OFFSET", segments=max(1, int(segments)),
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    if _is_obj(obj):
        bm.to_mesh(obj.data)
        bm.free()
        return obj
    bm.verts.index_update()
    out = [tuple(v.co) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return out


def add_beveled(verts, faces, mat, width=0.04, angle=30.0, segments=1, group=None):
    """nk.add() with bevel_edges() applied first. Returns {"tris": n}."""
    v, f = bevel_edges((verts, faces), width, angle, segments)
    _nk().add(v, f, mat, group=group)
    return {"tris": sum(len(x) - 2 for x in f)}


def _frame(a, b):
    """Wall frame from the base line a -> b (2D, left to right as seen from outside): origin, along, out, length."""
    ax, ay, bx, by = float(a[0]), float(a[1]), float(b[0]), float(b[1])
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    return (ax, ay), (ux, uy), (uy, -ux), L


def inset_windows(a, b, z0, z1, mat, cols=3, rows=1, win=(1.1, 1.6), sill_h=1.0, storey=3.0, margin=None,
                  depth=0.22, frame=0.09, proud=0.05, sill=0.14, mullions=(1, 1), frame_mat="marble",
                  glass_mat="window_warm", reveal_mat=None, dark_mat=None, lit=1.0, seed=1, openings=None,
                  returns=True, group=None):
    """A wall FACE with really recessed windows: the wall skin is cut round each opening, four reveal faces
    run `depth` back to the glass, and a frame, mullions and a projecting sill stand on it. Replaces the
    'coplanar card' window. It is a skin, not a solid: its outer face is the line a -> b, the glass is `depth`
    behind it, so put a -> b `depth` + 0.02 m in FRONT of the box that is your building (or pull that box back).

    a, b      base line of the wall face, 2D, left to right as seen from outside (so outside is to the right
              of a -> b; a wall facing south runs west to east)
    z0, z1    bottom and top of the skin
    cols      windows per row (spaced evenly; `margin` = clear wall at both ends, default half a gap)
    rows      rows of windows; row r has its sill at z0 + sill_h + r * storey
    win       (width, height) of an opening
    depth     recess 0.12..0.4 (0.22 reads at 30 m at dusk); frame = frame bar width (0 = none);
              proud = how far frame and sill stand off the wall; sill = sill projection (0 = none)
    mullions  (vertical bars, horizontal bars) across the glass
    lit       share of windows with glass_mat; the rest get dark_mat (default: frame_mat darkened is not
              made here, so pass a material) or glass_mat when dark_mat is None; seed picks which
    openings  instead of cols/rows: [(u, v, w, h), ...] = left edge along the wall, bottom above z0, size
    returns   close the skin's four outer edges back to the wall behind
    Cost: wall skin 2 x ((2c+1)(2r+1) - c r) triangles for a c x r grid, plus per window 8 (reveals) + 2 (glass)
    + 40 (frame) + 10 (sill) + 6 per mullion: about 75 a window framed with a cross, 24 unframed.
    Returns {"tris", "windows": [(x, y, z centre of each glass)], "out": (nx, ny)}.
    """
    nk = _nk()
    o, u, n, L = _frame(a, b)
    H = z1 - z0
    if openings is None:
        w, h = win
        cols = max(0, min(int(cols), int((L - 0.2) / (w + 0.2))))
        gap = (L - cols * w) / cols if cols else 0
        m = gap / 2 if margin is None else margin
        step = (L - 2 * m - w) / (cols - 1) if cols > 1 else 0
        openings = [(m + c * step if cols > 1 else (L - w) / 2, sill_h + r * storey, w, h)
                    for r in range(int(rows)) for c in range(cols) if sill_h + r * storey + h <= H - 0.05]
    openings = [q for q in openings if q[0] > 0.01 and q[0] + q[2] < L - 0.01 and q[1] > 0.01 and q[1] + q[3] < H - 0.01]
    P = lambda s, t, d=0.0: (o[0] + u[0] * s - n[0] * d, o[1] + u[1] * s - n[1] * d, z0 + t)  # noqa: E731
    tris = 0

    def quad(pts, m_):
        nonlocal tris
        nk.add(pts, [[0, 1, 2, 3]], m_, group=group)
        tris += 2

    def bar(s0, s1, t0, t1, d0, d1, m_, caps="lrbt"):
        """A bar standing from depth d0 (behind) out to d1 (negative = proud of the wall): front and four sides."""
        nonlocal tris
        v = [P(s0, t0, d1), P(s1, t0, d1), P(s1, t1, d1), P(s0, t1, d1), P(s0, t0, d0), P(s1, t0, d0), P(s1, t1, d0),
             P(s0, t1, d0)]
        f = [[0, 1, 2, 3]]
        if "b" in caps:
            f.append([4, 5, 1, 0])
        if "r" in caps:
            f.append([5, 6, 2, 1])
        if "t" in caps:
            f.append([6, 7, 3, 2])
        if "l" in caps:
            f.append([7, 4, 0, 3])
        nk.add(v, f, m_, group=group)
        tris += 2 * len(f)

    xs = sorted({0.0, L} | {round(q[0], 4) for q in openings} | {round(q[0] + q[2], 4) for q in openings})
    ts = sorted({0.0, H} | {round(q[1], 4) for q in openings} | {round(q[1] + q[3], 4) for q in openings})

    def inside(s, t):
        return any(q[0] - 1e-3 < s < q[0] + q[2] + 1e-3 and q[1] - 1e-3 < t < q[1] + q[3] + 1e-3 for q in openings)

    for i in range(len(xs) - 1):                           # wall skin, merged up each column of cells
        j = 0
        while j < len(ts) - 1:
            if inside((xs[i] + xs[i + 1]) / 2, (ts[j] + ts[j + 1]) / 2):
                j += 1
                continue
            k = j
            while k + 1 < len(ts) - 1 and not inside((xs[i] + xs[i + 1]) / 2, (ts[k + 1] + ts[k + 2]) / 2):
                k += 1
            quad([P(xs[i], ts[j]), P(xs[i + 1], ts[j]), P(xs[i + 1], ts[k + 1]), P(xs[i], ts[k + 1])], mat)
            j = k + 1
    if returns:
        quad([P(0, 0, depth), P(0, 0), P(0, H), P(0, H, depth)], mat)
        quad([P(L, 0), P(L, 0, depth), P(L, H, depth), P(L, H)], mat)
        quad([P(0, H), P(L, H), P(L, H, depth), P(0, H, depth)], mat)
    import random
    rnd = random.Random(seed)
    rm = reveal_mat or mat
    wins = []
    for (s, t, w, h) in openings:
        s1, t1 = s + w, t + h
        quad([P(s, t, depth), P(s1, t, depth), P(s1, t), P(s, t)], rm)             # sill reveal (faces up)
        quad([P(s1, t, depth), P(s1, t1, depth), P(s1, t1), P(s1, t)], rm)         # right reveal
        quad([P(s1, t1, depth), P(s, t1, depth), P(s, t1), P(s1, t1)], rm)         # head
        quad([P(s, t1, depth), P(s, t, depth), P(s, t), P(s, t1)], rm)             # left reveal
        g = glass_mat if (dark_mat is None or rnd.random() < lit) else dark_mat
        quad([P(s, t, depth), P(s1, t, depth), P(s1, t1, depth), P(s, t1, depth)], g)
        wins.append(P(s + w / 2, t + h / 2, depth))
        if frame > 0:
            fr = frame
            bar(s - fr, s1 + fr, t1, t1 + fr, 0.0, -proud, frame_mat)                 # head
            bar(s - fr, s, t, t1, 0.0, -proud, frame_mat, "lr")                       # jambs
            bar(s1, s1 + fr, t, t1, 0.0, -proud, frame_mat, "lr")
            bar(s - fr, s1 + fr, t - fr, t, 0.0, -proud, frame_mat)                   # apron under the sill
        if sill > 0:
            bar(s - frame - 0.04, s1 + frame + 0.04, t - 0.06, t, 0.0, -sill, frame_mat)
        mv, mh = mullions
        mw = 0.045
        for i in range(int(mv)):
            c = s + w * (i + 1) / (mv + 1)
            bar(c - mw / 2, c + mw / 2, t, t1, depth, depth - 0.05, frame_mat, "lr")
        for i in range(int(mh)):
            c = t + h * (i + 1) / (mh + 1)
            bar(s, s1, c - mw / 2, c + mw / 2, depth, depth - 0.05, frame_mat, "bt")
    return {"tris": tris, "windows": wins, "out": n}


def _ccw(pts):
    s = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return s > 0


def strip(footprint, profile, mat, closed=True, z=0.0, side=1, caps=True, group=None):
    """Sweep a 2D profile along a building footprint with mitred corners: the generator behind plinth,
    string_course, cornice and eave; call it with your own profile for anything else (a dado, a drip mould).

    footprint  2D points. closed=True: the outline of the building, either winding (the strip goes on the
               outside). closed=False: a run of wall, the strip goes to the RIGHT of the direction of travel
               (side=-1: to the left), ends capped when caps=True.
    profile    [(out, up), ...] from bottom to top: metres out from the wall and metres above z.
               It should start and end on the wall (out = 0) so no gap shows.
    Cost: 2 x (len(profile) - 1) triangles per footprint side (+ len(profile) - 2 per open end).
    Returns {"tris": n}.
    """
    nk = _nk()
    pts = [(float(p[0]), float(p[1])) for p in footprint]
    if closed and len(pts) > 2 and (pts[0][0] - pts[-1][0]) ** 2 + (pts[0][1] - pts[-1][1]) ** 2 < 1e-8:
        pts.pop()
    if closed and not _ccw(pts):
        pts.reverse()
    n = len(pts)
    if n < 2:
        return {"tris": 0}
    sgn = 1.0 if (closed or side >= 0) else -1.0

    def out_of(i, j):                                      # outward normal of the side i -> j
        dx, dy = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
        ln = math.hypot(dx, dy) or 1.0
        return dy / ln * sgn, -dx / ln * sgn

    mit = []
    for i in range(n):
        if closed or 0 < i < n - 1:
            n0, n1 = out_of((i - 1) % n, i), out_of(i, (i + 1) % n)
            mx, my = n0[0] + n1[0], n0[1] + n1[1]
            d = max(0.25, (mx * n1[0] + my * n1[1]))       # mitre, limited to 4 x the offset on needle corners
            mit.append((mx / d, my / d))
        else:
            mit.append(out_of(0, 1) if i == 0 else out_of(n - 2, n - 1))
    m = len(profile)
    V = [(pts[i][0] + mit[i][0] * o, pts[i][1] + mit[i][1] * o, z + up) for i in range(n) for (o, up) in profile]
    F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(m - 1):
            q = [i * m + k, j * m + k, j * m + k + 1, i * m + k + 1]
            F.append(q if sgn > 0 else q[::-1])
    tris = 2 * len(F)
    if not closed and caps and m > 2:
        F.append(list(range(m))[::-1] if sgn > 0 else list(range(m)))
        e = (n - 1) * m
        F.append([e + k for k in range(m)] if sgn > 0 else [e + k for k in range(m)][::-1])
        tris += 2 * (m - 2)
    nk.add(V, F, mat, group=group)
    return {"tris": tris}


def plinth(footprint, z, mat, height=0.6, proud=0.1, chamfer=None, closed=True, side=1, group=None):
    """A base course standing `proud` of the wall with a weathered (sloping) top: the building stops
    floating, and its foot gets an edge that catches light. z = ground level at the foot (sink it 0.3 m on a
    slope: pass z lower and height more). height 0.4..1.2, proud 0.06..0.2.
    Cost: 4 triangles per footprint side (a 4-sided house: 16)."""
    c = min(proud, height * 0.5) if chamfer is None else chamfer
    return strip(footprint, [(proud, 0.0), (proud, height - c), (0.0, height)], mat, closed, z, side, group=group)


def string_course(footprint, z, mat, height=0.18, proud=0.07, closed=True, side=1, group=None):
    """A horizontal band at a floor line (z = its middle): breaks a blank wall into storeys and throws a
    thin shadow line. height 0.12..0.3, proud 0.04..0.12. Top face slopes to shed light.
    Cost: 6 triangles per footprint side."""
    h = height / 2
    return strip(footprint, [(0.0, -h), (proud, -h), (proud, h * 0.6), (0.0, h)], mat, closed, z, side, group=group)


def cornice(footprint, z, mat, height=0.5, proud=0.35, closed=True, side=1, group=None):
    """A stepped crowning moulding under the roof line (z = its underside): three fascias stepping out,
    flat top. height 0.3..0.9, proud 0.2..0.6. Cost: 14 triangles per footprint side."""
    p, h = proud, height
    prof = [(0.0, 0.0), (p * 0.3, 0.0), (p * 0.3, h * 0.28), (p * 0.62, h * 0.5), (p * 0.62, h * 0.68),
            (p, h * 0.86), (p, h), (0.0, h)]
    return strip(footprint, prof, mat, closed, z, side, group=group)


def eave(footprint, z, mat, overhang=0.45, thick=0.12, brackets=0.0, bracket_mat=None, closed=True, side=1,
         group=None):
    """A roof edge overhanging the wall (z = the soffit, the underside): soffit, fascia and top, so the wall
    under it gets a real shadow and baked AO. overhang 0.25..0.9, thick 0.08..0.25. brackets = spacing in
    metres of corbels under the soffit (0 = none): each a 0.12 x overhang*0.7 x 0.22 block.
    Cost: 6 triangles per footprint side + 12 per bracket."""
    nk = _nk()
    r = strip(footprint, [(0.0, 0.0), (overhang, 0.0), (overhang, thick), (0.0, thick)], mat, closed, z, side,
              group=group)
    if brackets and brackets > 0:
        pts = [(float(p[0]), float(p[1])) for p in footprint]
        if closed and not _ccw(pts):
            pts.reverse()
        sg = 1.0 if (closed or side >= 0) else -1.0
        bw, bd, bh = 0.12, overhang * 0.7, 0.22
        for i in range(len(pts) if closed else len(pts) - 1):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            k = int(L / brackets)
            if k < 1:
                continue
            ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            ox, oy = uy * sg, -ux * sg
            for j in range(k):
                s = L * (j + 0.5) / k
                cx, cy = p[0] + ux * s + ox * bd / 2, p[1] + uy * s + oy * bd / 2
                nk.box((bw, bd, bh), (cx, cy, z - bh), bracket_mat or mat, yaw=math.atan2(uy, ux), group=group)
                r["tris"] += 12
    return r


def quoins(corner, dir_a, dir_b, z0, z1, mat, long=0.55, short=0.3, course=0.36, proud=0.04, gap=0.02, group=None):
    """Corner stones up a building corner, long and short faces alternating course by course.

    corner        the corner point (x, y) of the two walls
    dir_a, dir_b  2D directions along each wall AWAY from the corner (any length)
    z0, z1        from, to; course = block height; long / short = face lengths; proud = stand-off from both
                  walls; gap = the joint left between blocks
    Cost: 12 triangles per course (an 8 m corner at 0.36 m: 22 blocks, 264 triangles). Returns {"tris", "blocks"}.
    """
    nk = _nk()
    da = Vector((dir_a[0], dir_a[1])).normalized()
    db = Vector((dir_b[0], dir_b[1])).normalized()
    c = Vector((corner[0], corner[1]))
    # outward of each wall = away from the other wall's direction
    oa = (-db + da * db.dot(da)).normalized()
    ob = (-da + db * da.dot(db)).normalized()
    k = max(1, int(round((z1 - z0) / course)))
    h = (z1 - z0) / k
    tris = 0
    for i in range(k):
        la, lb = (long, short) if i % 2 == 0 else (short, long)
        # an L would cost more: a quad wrapping the corner reads the same from the street
        base = [c + oa * proud + ob * proud, c + da * la + oa * proud, c + da * la + db * lb, c + db * lb + ob * proud]
        b0, b1 = z0 + i * h + gap / 2, z0 + (i + 1) * h - gap / 2
        pts = [base[0], base[1], base[2], base[3]]
        cr = (pts[1] - pts[0]).cross(pts[3] - pts[0])
        if cr < 0:
            pts = [pts[0], pts[3], pts[2], pts[1]]
        V = [(p.x, p.y, b0) for p in pts] + [(p.x, p.y, b1) for p in pts]
        F = [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        nk.add(V, F, mat, group=group)
        tris += 12
    return {"tris": tris, "blocks": k}


# ====================================================================================== inspect / preview
def inspect(path):
    """Print what a GLB carries in COLOR_0."""
    js, blob = _glb_read(path)
    acc, views = js["accessors"], js["bufferViews"]
    prims = [(m.get("name", "?"), p) for m in js["meshes"] for p in m["primitives"]]
    n = tot = 0
    allc = []
    nb = 0
    for name, p in prims:
        tot += acc[p["attributes"]["POSITION"]]["count"]
        if "COLOR_0" not in p["attributes"]:
            continue
        a = acc[p["attributes"]["COLOR_0"]]
        v = views[a["bufferView"]]
        dt = {5121: np.uint8, 5123: np.dtype("<u2"), 5126: np.dtype("<f4")}[a["componentType"]]
        nc = {"VEC3": 3, "VEC4": 4}[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        arr = np.frombuffer(bytes(blob[o:o + a["count"] * nc * np.dtype(dt).itemsize]), dtype=dt).reshape(-1, nc)
        arr = arr.astype(np.float64) / (255 if a["componentType"] == 5121 else 65535 if a["componentType"] == 5123 else 1)
        allc.append(arr)
        nb += a["count"] * nc * np.dtype(dt).itemsize
        n += 1
    print(f"{os.path.basename(path)}: {os.path.getsize(path)} bytes, {len(prims)} primitives, {tot} vertices, "
          f"COLOR_0 on {n} ({nb} bytes)")
    if allc:
        c = np.concatenate(allc)
        for i, nm in enumerate("RGBA"[:c.shape[1]]):
            q = np.percentile(c[:, i], [0, 5, 25, 50, 75, 95, 100])
            print(f"  {nm}: mean {c[:, i].mean():.3f}  min/5/25/50/75/95/max " + " ".join(f"{x:.2f}" for x in q))
    return n, len(prims)


def preview(glb, out_dir, views, tag="", modes=("albedo", "albedo_ao", "ao", "curvature", "height"), res=(1280, 720),
            cull=False):
    """Render a GLB at dusk (Eevee): 'albedo' = as before the bake, 'albedo_ao' = albedo x R, and the three
    channels as greyscale. views = [(name, (cam xyz), (target xyz)), ...] in Blender coordinates.
    cull=True (--cull) hides back faces as the game does, which shows inside-out geometry."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    sc = bpy.context.scene
    os.makedirs(out_dir, exist_ok=True)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.color = (1.0, 0.72, 0.62)
    sun.data.angle = math.radians(6)
    sun.rotation_euler = (math.radians(68), 0, math.radians(40))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 22
    cam.data.clip_end = 2000
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    try:
        sc.view_settings.view_transform = "Standard"
    except Exception:  # noqa: BLE001
        pass
    for me in bpy.data.meshes:                             # no COLOR_0 = the neutral values, as at run time
        if not me.color_attributes:
            at = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
            at.data.foreach_set("color", list(NEUTRAL) * len(me.vertices))
    mats = [m for m in bpy.data.materials if m.use_nodes]
    for m in bpy.data.materials:                           # cull=True: back faces hidden, as the game draws
        m.use_backface_culling = bool(cull)
    base = {}
    for m in mats:
        b = m.node_tree.nodes.get("Principled BSDF")
        if not b:
            continue
        lk = b.inputs["Base Color"].links
        col = tuple(b.inputs["Base Color"].default_value)
        if lk and lk[0].from_node.type in ("MIX", "MIX_RGB"):   # importer: base colour factor x COLOR_0
            for i in lk[0].from_node.inputs:
                if i.type == "RGBA" and not i.is_linked:
                    col = tuple(i.default_value)
                    break
        base[m.name] = col

    def setup(m, mode):
        nt = m.node_tree
        b = nt.nodes.get("Principled BSDF")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not b or not out:
            return
        for n in [n for n in nt.nodes if n.name.startswith("nkb_")]:
            nt.nodes.remove(n)
        for lk in list(b.inputs["Base Color"].links):
            nt.links.remove(lk)
        b.inputs["Base Color"].default_value = base[m.name]
        nt.links.new(b.outputs[0], out.inputs["Surface"])
        if mode == "albedo":
            return
        at = nt.nodes.new("ShaderNodeVertexColor")
        at.name = "nkb_col"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.name = "nkb_sep"
        nt.links.new(at.outputs["Color"], sep.inputs[0])
        if mode == "albedo_ao":
            mx = nt.nodes.new("ShaderNodeMix")
            mx.name = "nkb_mix"
            mx.data_type = "RGBA"
            mx.blend_type = "MULTIPLY"
            mx.inputs[0].default_value = 1.0
            mx.inputs[6].default_value = base[m.name]
            nt.links.new(sep.outputs[0], mx.inputs[7])
            nt.links.new(mx.outputs[2], b.inputs["Base Color"])
            return
        em = nt.nodes.new("ShaderNodeEmission")
        em.name = "nkb_em"
        ch = {"ao": 0, "curvature": 1, "height": 2}[mode]
        pw = nt.nodes.new("ShaderNodeMath")                # so that the pixel value IS the channel value
        pw.name = "nkb_pow"
        pw.operation = "POWER"
        pw.inputs[1].default_value = 2.2
        nt.links.new(sep.outputs[ch], pw.inputs[0])
        nt.links.new(pw.outputs[0], em.inputs["Color"])
        nt.links.new(em.outputs[0], out.inputs["Surface"])

    done = []
    for mode in modes:
        lit = mode in ("albedo", "albedo_ao")
        bg.inputs["Color"].default_value = (0.20, 0.16, 0.42, 1) if lit else (0.02, 0.02, 0.02, 1)
        bg.inputs["Strength"].default_value = 1.6 if lit else 1.0
        sun.data.energy = 2.6 if lit else 0.0
        for m in mats:
            if m.name in base:
                setup(m, mode)
        for name, pos, target in views:
            cam.location = pos
            cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(out_dir, f"{tag}{name}_{mode}.png")
            bpy.ops.render.render(write_still=True)
            done.append(sc.render.filepath)
            print("NKBAKE preview", sc.render.filepath)
    return done


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if argv[:1] == ["--inspect"]:
        for p in argv[1:]:
            inspect(p)
    elif argv[:1] == ["--preview"]:
        vs = []
        tag = ""
        cull = False
        modes = ("albedo", "albedo_ao", "ao", "curvature", "height")
        rest = argv[3:]
        while rest:
            k = rest.pop(0)
            if k == "--views":
                while rest and not rest[0].startswith("--"):
                    nm, cpos, tpos = rest.pop(0).split(":")
                    vs.append((nm, tuple(float(x) for x in cpos.split(",")), tuple(float(x) for x in tpos.split(","))))
            elif k == "--tag":
                tag = rest.pop(0)
            elif k == "--modes":
                modes = tuple(rest.pop(0).split(","))
            elif k == "--cull":
                cull = True
        preview(argv[1], argv[2], vs or [("air", (0, -120, 90), (0, 0, 0))], tag, modes, cull=cull)
