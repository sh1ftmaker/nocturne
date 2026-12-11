"""build_far: the cheap far version of every land -> web/assets/glb/far/<zone>.glb + far/index.json.

nk.export runs it for the land it has just written. To rebuild far versions by hand (after a change to this
script, or when the console says "no current far version of ..."), ONE command, from the repo root; it reads
only built outputs (each land's GLB and manifest), never a land script, and writes only far/:

    NK_WEB=build/v3 blender -b --factory-startup --python-exit-code 1 -P blender/scripts/build_far.py -- --stale

  NK_WEB      the tree whose lands to read: <NK_WEB>/assets/glb/<zone>.glb and data/manifest/<zone>.json
              (default: web/). The kit and the LanternTown catalogue always come from web/assets/glb.
  --stale     only the lands whose far version was made from other files than the land has now (what the
              runtime would ignore); without it, every land named, or all six.
  zone names  hub court hexwood circuit lagoon revue: only these.
  NK_FAR_OUT  write the far files somewhere else than <NK_WEB>/assets/glb/far (for trying things out).
              FAR_VERBOSE=1 prints where each shell's triangles went; FAR_SHELL_PLAIN=1 leaves the simple
              shapes out and FAR_SHELL_TRIS=0 the whole shell (both for side-by-side pictures).
A land whose GLB is being written at that moment (its length is not what its header says, or it changes while
it is read) is waited for, up to 40 s, then skipped with a line "FAR <zone>: ... skipped"; run the command
again. About 4 s a land. (Blender is only used for its Python with numpy and to read the WebP textures.)

What a far land is (web/src/modules/far.js draws it beyond the far distance, cross-faded per pixel):
  * the land's own GLB without its DYN__ (rides stay live) and SKY__ nodes, per material: loose parts under
    0.45 m go (lights that small become a 4-triangle lamp instead, every second one of a string), parts under
    1.1 m become their box, foliage a cloud of octahedra, everything else is vertex-clustered to 0.45 m with
    one vertex per facing, which keeps pipes, rails and neon as thin prisms. Terrain (1 m cells) comes
    through as it is, so levels, stairs and water do not move.
  * every kit prop that is not street furniture (trees, lamps, stalls, banners, arches), the same way.
  * every LanternTown building, from its reduced model (lt/<name>.lod.glb, else the full one), with materials
    baked to a colour per vertex (texture mean x COLOR_0) and its lit windows, lamps and signs as light.
The land is cut into CHUNK-metre cells so the runtime can cull by frustum, distance and occlusion.

The same file also holds the land's SHELL (node "shell_<zone>", SHELL_TRIS triangles at most): what is drawn of
a land while the camera is in another one and not at its border (core/world.js `vis`, tier 'shell'). It is
the silhouette and the light, nothing else, in two parts.
  * What clustering cannot keep and the skyline is made of is redrawn as simple shapes, whatever the
    coarseness (shell_fixed; each kind has a share of the triangles and fills it with what counts most: size,
    light, height over the ground):
      - lit panes of 0.6 m and more as their rectangle (2 triangles; windows, screens, posters);
      - neon and other lit tubes of 1.5 m and more as a three-sided tube along their line (hoops, hearts and
        rings as a loop); lit bodies that are turned (a glass dome, a lantern house) as their outline;
      - thin members of 2.5 m and more (masts, lattice chords and braces, ribs, rails, columns, track in
        pieces) as three-sided tubes, never thinner than 0.2 m;
      - what is turned about an upright axis (towers, drums, domes, spires, finials, round tree crowns): its
        outline, eight-sided, in as few steps as it needs;
      - small parts high up (0.8 m and more, 7 m over the ground) as a box, or a spire where they narrow.
    All of them keep the NAME of their material, so far.js gives lit windows and neon their own light.
  * The rest (shell_parts): structures that are SHELL_SIZE or more across and either stand SHELL_TALL or more
    over the ground or are 6 m wide, clustered coarsely and flattened (loose parts are measured across
    materials); the ground as a few large faces; foliage as a few blobs; lit surfaces too large or too bent
    for the shapes above; the buildings as a few hundred triangles each; the moving part of a ride of
    SHELL_DYN triangles or more, at rest (the runtime hides the real one while the shell stands in). The
    coarseness is raised until the land fits.
No street furniture, no bulbs or lamps (those are the lighting system's sprites, drawn at every distance).
index.json records a stamp of what each far land was made from (of the GLB its length and a hash of a sample
of its bytes; of the manifest the props and buildings, the only marks used here). The runtime ignores a far
land whose sources are not those any more (and says so once in the console), so a land that was installed
without re-running this simply behaves as it did before.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WEB = os.environ.get("NK_WEB") or os.path.join(ROOT, "web")
GLB = os.path.join(WEB, "assets", "glb")
LTDIR = os.path.join(ROOT, "web", "assets", "glb", "lt")
FAR = os.environ.get("NK_FAR_OUT") or os.path.join(GLB, "far")
sys.path.insert(0, HERE)

import lodkit as lk  # noqa: E402

ZONES = ["hub", "court", "hexwood", "circuit", "lagoon", "revue"]
CHUNK = 34.0          # metres
CELL = 0.45           # clustering cell of land geometry
GAIN = 8.0            # light is stored as colour / GAIN in 16 bits
SHELL_TRIS = int(os.environ.get("FAR_SHELL_TRIS", 13000))   # a land's shell, buildings included
SHELL_SIZE = 2.2      # metres across: smaller loose parts are not in the shell
SHELL_TALL = 2.5      # metres over the ground: what ends lower is ground detail
SHELL_DYN = 3000      # triangles: a ride's moving part of this size stands in the shell (listed in the node's extras)
# street furniture: too small to matter beyond the far distance (web/src/modules/props.js fades these out)
SMALL = {"cafe_chair", "cafe_table", "bin", "crate", "rope_post", "barrel", "fence", "bench", "candelabra",
         "flower_urn", "planter", "grass_tuft", "fern", "lily_pads", "rock_small", "reeds", "flowerbed",
         "bush_round", "bush_flower", "bush_rose", "ivy_wall", "vine_hang", "topiary_ball", "balloon_cluster"}
FOLIAGE = ("leaf", "blossom", "wisteria", "bougain", "hedge", "maple", "rose", "lily", "reed", "ivy", "vine")
LUMA = np.array([0.2126, 0.7152, 0.0722])


def s2l(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def strip(name):
    """Blender's .001 suffix"""
    n = str(name or "")
    return n[:-4] if len(n) > 4 and n[-4] in "._" and n[-3:].isdigit() else n


def emissive(mat):
    e = np.array(mat.get("emissiveFactor", [0, 0, 0]), dtype=np.float64)
    return e * float(mat.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1.0))


def file_stamp(path):
    """[length, FNV-1a of a sample of the bytes]. KEEP IN STEP with stampOf() in web/src/core/world.js."""
    with open(path, "rb") as f:
        b = f.read()
    h = 0x811C9DC5
    for x in b[::max(1, len(b) // 65536)]:
        h = ((h ^ x) * 0x01000193) & 0xFFFFFFFF
    return [len(b), h]


def marks_stamp(manifest):
    """[count, FNV-1a] of the marks a far land holds. KEEP IN STEP with marksStamp() in web/src/core/world.js."""
    h, n = 0x811C9DC5, 0
    for m in manifest:
        if m.get("kind") not in ("PROP", "BUILDING"):
            continue
        p = m.get("props") or {}
        numbers = [math.floor(float(v) * 1000 + 0.5) for v in list(m["pos"]) + [m.get("yaw") or 0, p.get("scale") or 1]]
        text = "|".join([m["kind"], str(m["id"]), str(p.get("vis") or "")] + [str(int(v)) for v in numbers])
        for ch in text:
            h = ((h ^ ord(ch)) * 0x01000193) & 0xFFFFFFFF
        n += 1
    return [n, h]


def soup(prims):
    """Join primitives -> pos, nrm, idx (+ per-vertex arrays named in each prim's 'attr' dict)."""
    pos, nrm, idx, off = [], [], [], 0
    for p in prims:
        pos.append(p["pos"])
        nrm.append(p["nrm"] if p["nrm"] is not None else np.zeros_like(p["pos"]))
        idx.append(p["idx"] + off)
        off += len(p["pos"])
    return np.concatenate(pos), np.concatenate(nrm), np.concatenate(idx)


# ---------------------------------------------------------------- the reduction rules

def blobs(pos, idx, attrs, cell=2.1):
    """Foliage as a cloud of octahedra: one per occupied cell, sized by the leaf area in it."""
    tri = pos[idx]
    cen = tri.mean(1)
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
    key = np.floor(cen / cell).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    k = int(inv.max()) + 1
    A = np.bincount(inv, weights=area, minlength=k)
    C = np.zeros((k, 3))
    np.add.at(C, inv, cen * area[:, None])
    C /= np.maximum(A, 1e-9)[:, None]
    keep = A > 0.9
    half = np.clip(0.4 * np.sqrt(A[keep]), 0.5, 1.4)
    p, n, i = lk.octahedra(C[keep], np.repeat(half[:, None], 3, axis=1) * np.array([1.0, 0.85, 1.0]))
    out = []
    for a in attrs:
        m = np.zeros((k,) + a.shape[1:])
        np.add.at(m, inv, a[idx[:, 0]] * area.reshape((-1,) + (1,) * (a.ndim - 1)))
        m /= np.maximum(A, 1e-9).reshape((-1,) + (1,) * (a.ndim - 1))
        out.append(np.repeat(m[keep], 6, axis=0))
    return p, n, i, out


def planar(pos, nrm, idx, attrs, angle=5.0):
    """Flat stretches become single polygons again (Blender's limited dissolve) and are cut into as few
    triangles as they need. Nothing moves: only vertices that lie inside a flat face or on a straight edge go.
    Colour borders are kept. Without Blender's bmesh the mesh comes back as it is."""
    try:
        import bmesh
    except ImportError:
        return pos, nrm, idx, attrs
    if len(idx) < 48:
        return pos, nrm, idx, attrs
    _, first, inv = np.unique(np.round(pos / 2e-4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pos[first].tolist()]
    col = attrs[0] if attrs else None
    fcol = []
    spare = []                                     # triangles bmesh will not take (doubles)
    for t in idx.tolist():
        a, b, c = int(inv[t[0]]), int(inv[t[1]]), int(inv[t[2]])
        if a == b or b == c or a == c:
            continue
        try:
            f = bm.faces.new((vs[a], vs[b], vs[c]))
        except ValueError:
            spare.append(t)
            continue
        f.index = len(fcol)
        fcol.append(col[t].mean(0) if col is not None else None)
    if col is not None:
        for e in bm.edges:
            lf = e.link_faces
            if len(lf) == 2 and np.abs(fcol[lf[0].index] - fcol[lf[1].index]).max() > 0.05:
                e.seam = True
    bm.normal_update()
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(angle), verts=bm.verts[:], edges=bm.edges[:],
                             delimit={"SEAM"} if col is not None else set())
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    # every corner takes normal and colour from the old vertex at its place that faced most nearly the same way
    order = np.argsort(inv, kind="stable")
    start = np.searchsorted(inv[order], np.arange(len(first) + 1))
    for n, v in enumerate(bm.verts):
        v.index = n
    old_of = np.full(len(first), -1, dtype=np.int64)   # vertex after the dissolve -> welded vertex before
    for n, v in enumerate(vs):
        if v.is_valid:
            old_of[v.index] = n
    pick, memo = [], {}
    for f in bm.faces:
        fn = np.array(f.normal)
        q = (round(fn[0] * 8), round(fn[1] * 8), round(fn[2] * 8))
        for v in f.verts:
            w = int(old_of[v.index])
            k = (w, q)
            if k not in memo:
                cand = order[start[w]:start[w + 1]]
                memo[k] = int(cand[np.argmax(nrm[cand] @ fn)]) if len(cand) > 1 else int(cand[0])
            pick.append(memo[k])
    bm.free()
    tri = np.array(pick, dtype=np.int64).reshape(-1, 3)
    if spare:
        tri = np.concatenate([tri, np.array(spare, dtype=np.int64)])
    p2, t2, a2 = lk.compact(pos, tri, [nrm] + list(attrs))
    return p2, a2[0], t2, a2[1:]


def reduce_parts(pos, nrm, idx, kind, cell=CELL, attrs=(), group=None, drop=0.45, box=1.1, lamp=0.45, thin=1):
    """kind: 'solid' | 'light' | 'leaf'. attrs: per-vertex arrays carried along (averaged).
    solid: loose parts under `drop` metres go, under `box` become their box, the rest is clustered to `cell`.
    light: parts under `lamp` become a tetrahedron (never smaller than a bulb seen from afar), the rest is clustered.
    leaf: a cloud of octahedra.
    -> pos, nrm, idx, attrs"""
    if not len(idx):
        return pos[:0], pos[:0], idx[:0], [a[:0] for a in attrs]
    if kind == "leaf":
        return blobs(pos, idx, attrs)
    lab, k = lk.components(pos, idx)
    mn, mx, cnt, _area = lk.comp_stats(pos, idx, lab, k)
    size = (mx - mn).max(1)
    out_p, out_n, out_i, out_a = [], [], [], [[] for _ in attrs]
    off = 0

    def emit(p, n, i, a):
        nonlocal off
        if not len(i):
            return
        out_p.append(p)
        out_n.append(n)
        out_i.append(i + off)
        for dst, src in zip(out_a, a):
            dst.append(src)
        off += len(p)

    def comp_mean(a, sel):
        s = np.zeros((k,) + a.shape[1:])
        c = np.zeros(k)
        np.add.at(s, lab, a[idx[:, 0]])
        np.add.at(c, lab, 1)
        return (s / np.maximum(c, 1).reshape((-1,) + (1,) * (a.ndim - 1)))[sel]

    none = np.zeros(k, dtype=bool)
    if kind == "light":
        tet, gone, bx = (size < lamp) & (cnt > 4), none, none
    else:
        tet, gone, bx = none, size < drop, (size >= drop) & (size < box) & (cnt > 12)
    if thin > 1 and tet.sum() > 40:
        # every `thin`-th bulb of the many, a little larger: a string of lights stays a string
        order = np.flatnonzero(tet)
        skip = order[np.arange(len(order)) % thin != 0]
        tet = tet.copy()
        tet[skip] = False
        gone = gone | np.isin(np.arange(k), skip)
    if tet.any():
        h = np.maximum((mx[tet] - mn[tet]) / 2, 0.11 if thin == 1 else 0.15)
        p, n, i = lk.tetrahedra((mn[tet] + mx[tet]) / 2, h)
        emit(p, n, i, [np.repeat(comp_mean(a, tet), 4, axis=0) for a in attrs])
    if bx.any():
        p, n, i = lk.boxes(mn[bx], mx[bx])
        emit(p, n, i, [np.repeat(comp_mean(a, bx), 8, axis=0) for a in attrs])
    rest = ~(tet | gone | bx)
    t = idx[rest[lab]]
    if len(t):
        p, t2, a2 = lk.compact(pos, t, [nrm] + list(attrs) + ([group] if group is not None else []))
        g2 = np.round(a2[-1]).astype(np.int64) if group is not None else None
        a2 = a2[:len(attrs) + 1]
        cp, ci, ca, cn = lk.cluster(p, t2, cell, attrs=a2[1:], nrm=a2[0], facet=True, group=g2)
        cp, cn, ci, ca = planar(cp, cn, ci, ca)
        emit(cp, cn, ci, ca)
    if not out_p:
        return pos[:0], pos[:0], idx[:0], [a[:0] for a in attrs]
    return (np.concatenate(out_p), np.concatenate(out_n), np.concatenate(out_i), [np.concatenate(a) for a in out_a])


def ground_of(manifest):
    """The land's terrain as a function (x[], z[]) -> height, nan where it has none (GROUND marks)."""
    fields = []
    for m in manifest:
        p = m.get("props") or {}
        if m.get("kind") == "GROUND" and p.get("heights"):
            h = np.array(p["heights"], dtype=np.float64).reshape(p["ny"], p["nx"])
            h[h <= -32768] = np.nan
            # holes: cells without terrain (basins, the sea side of a wall; core/world.js fieldHeight)
            hole = np.zeros((p["ny"] - 1) * (p["nx"] - 1), dtype=bool)
            hole[np.array(p.get("holes") or [], dtype=np.int64)] = True
            fields.append((p["x0"], p["north0"], p["nx"], p["ny"], float(p.get("cell", 1.0)), h / 100.0,
                           hole.reshape(p["ny"] - 1, p["nx"] - 1)))

    def ground(x, z):
        out = np.full(len(x), np.nan)
        for x0, n0, nx, ny, cell, h, hole in fields:
            u, v = (x - x0) / cell, (-z - n0) / cell
            ok = (u >= 0) & (v >= 0) & (u <= nx - 1) & (v <= ny - 1)
            ok &= ~hole[np.clip(np.floor(v), 0, ny - 2).astype(np.int64), np.clip(np.floor(u), 0, nx - 2).astype(np.int64)]
            i = np.clip(np.round(u), 0, nx - 1).astype(np.int64)
            j = np.clip(np.round(v), 0, ny - 1).astype(np.int64)
            out = np.where(ok & np.isnan(out), h[j, i], out)
        return out
    return ground


def _groups(lab, k):
    """Triangles by loose part: order, start (the triangles of part i are order[start[i]:start[i + 1]])."""
    order = np.argsort(lab, kind="stable")
    return order, np.searchsorted(lab[order], np.arange(k + 1))


def _frame(pts):
    """Principal axes of a point set: centre, axes (rows, longest first), coordinates along them."""
    c = pts.mean(0)
    if len(pts) < 3:
        return c, np.eye(3), pts - c
    _w, v = np.linalg.eigh(np.cov((pts - c).T) + np.eye(3) * 1e-12)
    ax = v[:, ::-1].T
    return c, ax, (pts - c) @ ax.T


def _on_line(q, path, closed, length):
    """Do the points lie along the line (nine in ten within a hand of it, for its length)?"""
    a = path if not closed else np.concatenate([path, path[:1]])
    d = np.full(len(q), 1e9)
    for p0, p1 in zip(a[:-1], a[1:]):
        v = p1 - p0
        t = np.clip(((q - p0) @ v) / max(float(v @ v), 1e-12), 0, 1)
        d = np.minimum(d, np.linalg.norm(q - (p0 + t[:, None] * v), axis=1))
    return float(np.quantile(d, 0.9)) <= max(0.3, 0.035 * length)


def stick_path(pts, min_len=2.0):
    """The centre line of a thin part (a tube, a rail, a rib, a ring of neon) -> (points (m,3), closed) or None
    when it has no single line (a helix, a lattice, lettering in several strokes)."""
    c, ax, q = _frame(pts)
    lo, hi = q.min(0), q.max(0)
    e = hi - lo
    if e[0] < min_len:
        return None
    if e[1] > 0.55 * e[0]:
        if e[2] > 0.4 * e[1] or e[1] < 1.5:
            return None
        # a ring or a loop (a hoop, a heart, a wheel rim): one point per sector round its middle
        mid = (lo + hi) / 2
        ang = np.arctan2(q[:, 1] - mid[1], q[:, 0] - mid[0])
        n = 12 if e[0] > 6 else 8
        b = np.floor((ang + math.pi) / (2 * math.pi) * n).astype(np.int64) % n
        cnt = np.bincount(b, minlength=n)
        if (cnt == 0).sum() > 1:
            return None
        s = np.zeros((n, 3))
        np.add.at(s, b, q)
        closed = bool((cnt > 0).all())
        path = s[cnt > 0] / cnt[cnt > 0][:, None]
        return (path @ ax + c, closed) if _on_line(q, path, closed, e[0]) else None
    # a line, straight or bent: points along its long axis
    n = 1 if e[1] <= max(0.3, 0.05 * e[0]) else int(np.clip(math.ceil(math.sqrt(e[1] / 0.25)), 2, 6))
    t = (q[:, 0] - lo[0]) / e[0] * n
    path = []
    for i in range(n + 1):
        near = np.abs(t - i) < (0.5 if 0 < i < n else 0.22)
        if near.any():
            path.append(q[near].mean(0))
    if len(path) < 2:
        return None
    path = np.array(path)
    path[0, 0], path[-1, 0] = lo[0], hi[0]
    return (path @ ax + c, False) if _on_line(q, path, False, e[0]) else None


def prisms(paths):
    """[(points (m,3), closed, radius)] -> three-sided tubes along the lines: pos, nrm, idx (6 triangles a segment)."""
    P, N, I, off = [], [], [], 0
    for pts, closed, r in paths:
        m = len(pts)
        d = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0) if closed else np.gradient(pts, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        ref = np.array([0.0, 1.0, 0.0]) if abs(float(np.mean(d[:, 1]))) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(d, ref)
        u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9)
        v = np.cross(d, u)
        ring = [u * math.cos(a) + v * math.sin(a) for a in (0.5, 0.5 + 2.0944, 0.5 + 4.1888)]
        n = np.stack(ring, axis=1).reshape(-1, 3)                # (m*3, 3): point i, corner j at i * 3 + j
        P.append(np.repeat(pts, 3, axis=0) + n * r)
        N.append(n)
        seg = m if closed else m - 1
        i0 = np.arange(seg)[:, None] * 3 + np.arange(3)[None, :]                     # (seg, 3)
        i1 = ((np.arange(seg)[:, None] + 1) % m) * 3 + np.arange(3)[None, :]
        j0, j1 = i0, np.roll(i0, -1, axis=1)
        k0, k1 = i1, np.roll(i1, -1, axis=1)
        I.append(np.concatenate([np.stack([j0, k0, k1], axis=2), np.stack([j0, k1, j1], axis=2)]).reshape(-1, 3) + off)
        off += m * 3
    if not P:
        z = np.zeros((0, 3))
        return z, z, np.zeros((0, 3), dtype=np.int64)
    pos, nrm, idx = np.concatenate(P), np.concatenate(N), np.concatenate(I)
    # outwards: every face looks the way its corners stand off the line
    fn = np.cross(pos[idx[:, 1]] - pos[idx[:, 0]], pos[idx[:, 2]] - pos[idx[:, 0]])
    flip = (fn * (nrm[idx[:, 0]] + nrm[idx[:, 1]] + nrm[idx[:, 2]])).sum(1) < 0
    idx[flip] = idx[flip][:, ::-1]
    return pos, nrm, idx


def pane_quad(pts, nrm_mean):
    """A lit pane as its rectangle -> pos (4 or 8, 3), nrm, idx (2 triangles; 4 when it has no facing of its
    own: a slab that is lit on both sides), or None when it is not flat."""
    c, ax, q = _frame(pts)
    lo, hi = q.min(0), q.max(0)
    e = hi - lo
    if e[2] > max(0.3, 0.3 * e[1]) or e[1] < 0.15:
        return None
    w = ax[2]
    corners = np.array([[lo[0], lo[1]], [hi[0], lo[1]], [hi[0], hi[1]], [lo[0], hi[1]]])
    base = c + corners[:, :1] * ax[0] + corners[:, 1:] * ax[1] + w * (lo[2] + hi[2]) / 2
    if np.cross(ax[0], ax[1]) @ w < 0:
        base = base[::-1]
    quad = np.array([[0, 1, 2], [0, 2, 3]])
    lift = e[2] / 2 + 0.05
    f = float(nrm_mean @ w)
    if abs(f) > 0.35:
        sgn = 1.0 if f > 0 else -1.0
        return base + w * sgn * lift, np.tile(w * sgn, (4, 1)), quad if sgn > 0 else quad[:, ::-1]
    return (np.concatenate([base + w * lift, base - w * lift]), np.concatenate([np.tile(w, (4, 1)), np.tile(-w, (4, 1))]),
            np.concatenate([quad, quad[:, ::-1] + 4]))


def lathe_profile(pts):
    """Is this part turned about an upright axis (a tower, a drum, a dome, a spire, a finial, a round crown)?
    -> (x, z of the axis, [(height, radius), ...] bottom to top, as few steps as its outline needs) or None."""
    lo, hi = pts.min(0), pts.max(0)
    h = hi[1] - lo[1]
    ex, ez = hi[0] - lo[0], hi[2] - lo[2]
    if len(pts) < 12 or h < 0.3 or min(ex, ez) < 0.7 * max(ex, ez):
        return None
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    rho = np.hypot(pts[:, 0] - cx, pts[:, 2] - cz)
    r_max = float(rho.max())
    if r_max < 0.3:
        return None
    octant = np.floor((np.arctan2(pts[:, 2] - cz, pts[:, 0] - cx) + math.pi) / (2 * math.pi) * 8).astype(np.int64) % 8
    reach = np.zeros(8)
    np.maximum.at(reach, octant, rho)
    if reach.min() < 0.74 * r_max:                 # a box reaches its corners only
        return None
    t = (pts[:, 1] - lo[1]) / h
    prof = []
    for lv in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        near = np.abs(t - lv) < (0.1 if 0 < lv < 1 else 0.06)
        if near.any():
            prof.append([lo[1] + lv * h, float(np.quantile(rho[near], 0.9))])
    if len(prof) < 2:
        return None
    # a surface of revolution has its points ON the outline, not inside it
    rr = np.interp(pts[:, 1], [x[0] for x in prof], [x[1] for x in prof])
    if (rho > 0.7 * rr - 0.05).mean() < 0.7:
        return None
    while len(prof) > 2:                           # drop the steps the outline does not need
        err = [abs(prof[i][1] - np.interp(prof[i][0], [prof[i - 1][0], prof[i + 1][0]], [prof[i - 1][1], prof[i + 1][1]]))
               for i in range(1, len(prof) - 1)]
        i = int(np.argmin(err))
        if err[i] > 0.07 * r_max:
            break
        prof.pop(i + 1)
    return cx, cz, prof


def lathes(items):
    """[(x, z, profile)] -> eight-sided turned shapes, closed on top where they end wide: pos, nrm, idx."""
    P, N, I, off = [], [], [], 0
    ang = np.arange(8) / 8 * 2 * math.pi + 0.3927
    ca, sa = np.cos(ang), np.sin(ang)
    for cx, cz, prof in items:
        n = len(prof)
        hs = np.array([x[0] for x in prof])
        rs = np.maximum(np.array([x[1] for x in prof]), 0.02)
        slope = -np.gradient(rs, hs) if n > 1 else np.zeros(n)
        pos = np.stack([cx + rs[:, None] * ca[None, :], np.repeat(hs[:, None], 8, axis=1), cz + rs[:, None] * sa[None, :]], axis=2).reshape(-1, 3)
        nrm = np.stack([np.repeat(ca[None, :], n, axis=0), np.repeat(slope[:, None], 8, axis=1), np.repeat(sa[None, :], n, axis=0)], axis=2).reshape(-1, 3)
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        a0 = np.arange(n - 1)[:, None] * 8 + np.arange(8)[None, :]
        a1 = np.arange(n - 1)[:, None] * 8 + (np.arange(8)[None, :] + 1) % 8
        tri = [np.stack([a0, a0 + 8, a1 + 8], axis=2).reshape(-1, 3), np.stack([a0, a1 + 8, a1], axis=2).reshape(-1, 3)]
        if rs[-1] > 0.25:
            top = (n - 1) * 8
            tri.append(np.array([[top, top + j + 1, top + j] for j in range(1, 7)]))
        P.append(pos); N.append(nrm); I.append(np.concatenate(tri) + off)
        off += len(pos)
    if not P:
        z = np.zeros((0, 3))
        return z, z, np.zeros((0, 3), dtype=np.int64)
    pos, nrm, idx = np.concatenate(P), np.concatenate(N), np.concatenate(I)
    fn = np.cross(pos[idx[:, 1]] - pos[idx[:, 0]], pos[idx[:, 2]] - pos[idx[:, 0]])
    flip = (fn * (nrm[idx[:, 0]] + nrm[idx[:, 1]] + nrm[idx[:, 2]])).sum(1) < 0
    idx[flip] = idx[flip][:, ::-1]
    return pos, nrm, idx


def lathe_cost(prof):
    return 16 * (len(prof) - 1) + (6 if prof[-1][1] > 0.25 else 0)


def solids_small(mn, mx, taper):
    """Small parts that stand on the skyline (finials, lanterns, turret caps, chimneys) as their box, or as a
    four-sided spire where they narrow upwards -> pos, nrm, idx."""
    P, N, I, off = [], [], [], 0
    if (~taper).any():
        p, n, i = lk.boxes(mn[~taper], mx[~taper])
        P.append(p); N.append(n); I.append(i); off = len(p)
    for a, b in zip(mn[taper], mx[taper]):
        cx, cz = (a[0] + b[0]) / 2, (a[2] + b[2]) / 2
        v = np.array([[a[0], a[1], a[2]], [b[0], a[1], a[2]], [b[0], a[1], b[2]], [a[0], a[1], b[2]], [cx, b[1], cz]])
        t = np.array([[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]])
        n = v - np.array([cx, a[1] + (b[1] - a[1]) * 0.3, cz])
        P.append(v); N.append(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)); I.append(t + off)
        off += 5
    if not P:
        z = np.zeros((0, 3))
        return z, z, np.zeros((0, 3), dtype=np.int64)
    return np.concatenate(P), np.concatenate(N), np.concatenate(I)


def shell_fixed(prep, ground, room):
    """What a land's shell holds whatever its coarseness, because clustering cannot keep it and the skyline is
    made of it: lit panes as rectangles, neon and thin members (masts, lattice, ribs, rails) as three-sided
    tubes, small parts high up as boxes and spires. Each kind has a share of `room` triangles and fills it
    with what counts most (size, light, height over the ground); what does not fit is left to shell_parts or
    dropped. Marks what it took in prep (q["taken"]) -> [(material name, pos, nrm, idx)]."""
    out, used = [], {"panes": 0, "neon": 0, "sticks": 0, "small": 0}
    if os.environ.get("FAR_SHELL_PLAIN"):          # for comparisons: the clustered shell alone
        room = 0

    def height(cen, top):
        g = ground(cen[:, 0], cen[:, 2])
        return top - np.where(np.isnan(g), top, g)

    # ---- light: panes and tubes, the dearest first
    items = []                                     # (value / cost, cost, kind, material index, part, geometry)
    for qi, q in enumerate(prep["other"]):
        q["taken"] = np.zeros(len(q["size"]), dtype=bool)
        if q["kind"] != "light":
            continue
        order, start = _groups(q["lab"], len(q["size"]))
        high = 1.0 + np.clip(height((q["mn"] + q["mx"]) / 2, q["mx"][:, 1]), 0, 40) / 8.0
        for i in np.flatnonzero(q["size"] >= 0.6):
            tri = q["idx"][order[start[i]:start[i + 1]]]
            vid = np.unique(tri)
            pts = q["pos"][vid]
            _c, _ax, fq = _frame(pts)
            e = fq.max(0) - fq.min(0)
            # a pane fills its rectangle; a tube, a hoop or lettering does not
            pane = e[1] >= max(0.3, 0.15 * e[0]) and e[2] <= max(0.3, 0.3 * e[1]) and q["area"][i] >= 0.45 * e[0] * e[1]
            if not pane:
                if q["area"][i] > 0.4 * math.pi * e[0] * (2.2 if e[1] > 0.55 * e[0] else 1.0):
                    # no tube: a lit body (a glass dome, a lantern house, a globe)
                    turned = lathe_profile(pts) if q["size"][i] >= 1.0 else None
                    if turned:
                        cost = lathe_cost(turned[2])
                        items.append((q["area"][i] * high[i] / cost, cost, "round", qi, i, turned))
                    continue
                if q["size"][i] < 1.5:
                    continue
                path = stick_path(pts, 1.5)
                if path is None:
                    continue
                length = float(np.linalg.norm(np.diff(path[0], axis=0), axis=1).sum())
                r = float(np.clip(q["area"][i] / (2 * math.pi * max(length, 1e-3)), 0.07, 0.3))
                cost = 6 * (len(path[0]) - (0 if path[1] else 1))
                items.append((length * 0.25 * high[i] / cost, cost, "neon", qi, i, (path[0], path[1], r)))
            elif q["size"][i] < 6.0:
                fn = np.cross(q["pos"][tri[:, 1]] - q["pos"][tri[:, 0]], q["pos"][tri[:, 2]] - q["pos"][tri[:, 0]])
                quad = pane_quad(pts, fn.sum(0) / max(float(np.linalg.norm(fn, axis=1).sum()), 1e-9))
                if quad is None:
                    continue
                cost = len(quad[2])
                if cost >= len(tri) and len(tri) <= 4:
                    quad = lk.compact(q["pos"], tri, [q["nrm"]])      # it is that simple already
                    quad = (quad[0], quad[2][0], quad[1])
                    cost = len(tri)
                items.append((q["area"][i] * (0.5 if cost > 2 else 1.0) * high[i] / cost, cost, "panes", qi, i, quad))
    items.sort(key=lambda x: -x[0])
    share = {"panes": int(room * 0.12), "neon": int(room * 0.12)}
    geo = {}
    for _v, cost, kind, qi, i, g in items:
        pool = "panes" if kind == "round" else kind
        if used[pool] + cost > share[pool]:
            continue
        used[pool] += cost
        prep["other"][qi]["taken"][i] = True
        geo.setdefault((kind, qi), []).append(g)
    for (kind, qi), lst in geo.items():
        name = prep["other"][qi]["name"]
        if kind == "neon":
            p, n, i = prisms(lst)
        elif kind == "round":
            p, n, i = lathes(lst)
        else:
            off, P, N, I = 0, [], [], []
            for p, n, i in lst:
                P.append(p); N.append(n); I.append(i + off); off += len(p)
            p, n, i = np.concatenate(P), np.concatenate(N), np.concatenate(I)
        out.append((name, p, n, i))

    # ---- solid: thin members and small parts on the skyline
    q = prep["solid"]
    if q:
        k = q["k"]
        q["taken"] = np.zeros(k, dtype=bool)
        order, start = _groups(q["lab"], k)
        dia = q["area"] / (math.pi * np.maximum(q["size"], 1e-3))        # of a tube of that length and area
        tarea = lk.tri_area(q["pos"], q["idx"])

        def main_mat(sel):
            """the material a part shows most of"""
            return int(np.bincount(q["mat"][sel], weights=tarea[sel]).argmax())
        cand = np.flatnonzero(~q["flat"] & (q["size"] >= 2.5) & (dia < 1.3) & (q["top"] >= SHELL_TALL))
        value = q["size"][cand] * np.clip(dia[cand], 0.08, 0.6) * (1.0 + np.clip(q["top"][cand], 0, 40) / 6.0) ** 2
        sticks = {}
        for i in cand[np.argsort(-value)]:
            if used["sticks"] >= int(room * 0.13):
                break
            tri = q["idx"][order[start[i]:start[i + 1]]]
            path = stick_path(q["pos"][np.unique(tri)], 2.5)
            paths = [(path, q["area"][i])] if path is not None else []
            if path is None and q["size"][i] >= 10.0 and dia[i] < 0.5:
                # no single line, but long and thin (a welded rail, a track): piece by piece
                cell = np.floor(q["tcen"][order[start[i]:start[i + 1]]] / 7.0).astype(np.int64)
                _, inv = np.unique(cell, axis=0, return_inverse=True)
                inv = inv.reshape(-1)
                ta = lk.tri_area(q["pos"], tri)
                for j in range(int(inv.max()) + 1):
                    piece = stick_path(q["pos"][np.unique(tri[inv == j])], 2.5)
                    if piece is not None:
                        paths.append((piece, float(ta[inv == j].sum())))
            if not paths:
                continue
            q["taken"][i] = True
            m = main_mat(order[start[i]:start[i + 1]])
            for path, area in paths:
                length = float(np.linalg.norm(np.diff(path[0], axis=0), axis=1).sum())
                r = float(np.clip(area / (2 * math.pi * max(length, 1e-3)), 0.1, 0.65))
                used["sticks"] += 6 * (len(path[0]) - (0 if path[1] else 1))
                sticks.setdefault(m, []).append((path[0], path[1], r))
        # what is turned (towers, drums, domes, spires, round crowns of trees): its outline, eight-sided
        rock = np.array([n.startswith("rock") for n in q["names"]])
        cand = np.flatnonzero(~q["flat"] & ~q["taken"] & (q["size"] >= 1.0) & (q["top"] >= np.where(q["size"] >= SHELL_SIZE, SHELL_TALL, 6.0))
                              & (q["ext"].min(1) >= 0.5))
        value = q["size"][cand] ** 2 * (1.0 + np.clip(q["top"][cand], 0, 40) / 6.0)
        turned = {}
        used["round"] = 0
        for i in cand[np.argsort(-value)]:
            if used["round"] >= int(room * 0.16):
                break
            sel = order[start[i]:start[i + 1]]
            m = main_mat(sel)
            if rock[m]:
                continue
            prof = lathe_profile(q["pos"][np.unique(q["idx"][sel])])
            if prof is None:
                continue
            used["round"] += lathe_cost(prof[2])
            q["taken"][i] = True
            turned.setdefault(m, []).append(prof)
        for m, lst in turned.items():
            p, n, i = lathes(lst)
            out.append((q["names"][m], p, n, i))
        for m, lst in sticks.items():
            p, n, i = prisms(lst)
            out.append((q["names"][m], p, n, i))
        # small and high: what shell_parts will not keep (under its size) but stands on the skyline
        small = np.flatnonzero(~q["flat"] & ~q["taken"] & (q["size"] >= 0.8) & (q["size"] < SHELL_SIZE * 1.3)
                               & (q["top"] >= 7.0) & (dia >= 0.25) & (q["ext"].min(1) >= 0.3))
        value = q["ext"][small].prod(1) ** (1 / 3) * (1.0 + np.clip(q["top"][small], 0, 40) / 6.0)
        small = small[np.argsort(-value)][:int(room * 0.05) // 12]
        q["small"] = np.zeros(k, dtype=bool)
        q["small"][small] = True
        by_mat = {}
        for i in small:
            tri = q["idx"][order[start[i]:start[i + 1]]]
            pts = q["pos"][np.unique(tri)]
            lo, hi = pts.min(0), pts.max(0)
            hgt = max(hi[1] - lo[1], 1e-3)
            up = pts[pts[:, 1] > lo[1] + 0.7 * hgt]
            dn = pts[pts[:, 1] < lo[1] + 0.3 * hgt]
            taper = len(up) > 0 and len(dn) > 0 and (up[:, [0, 2]].max(0) - up[:, [0, 2]].min(0)).max() < 0.5 * (dn[:, [0, 2]].max(0) - dn[:, [0, 2]].min(0)).max()
            m = main_mat(order[start[i]:start[i + 1]])
            by_mat.setdefault(m, []).append((lo, hi, taper))
        for m, lst in by_mat.items():
            p, n, i = solids_small(np.array([x[0] for x in lst]), np.array([x[1] for x in lst]), np.array([x[2] for x in lst], dtype=bool))
            used["small"] += len(i)
            out.append((q["names"][m], p, n, i))
    return out, used


def shell_prepare(soups, ground):
    """soups: [(material name, kind, pos, nrm, idx)]. What shell_parts needs, worked out once: the loose parts
    and their measures. Solid materials are measured TOGETHER (a rock or a hull in four materials is one part,
    not four patches that each look small); lights and foliage per material."""
    out = {"solid": None, "other": []}
    solid = [x for x in soups if x[1] == "solid" and len(x[4])]
    for name, kind, pos, nrm, idx in soups:
        if kind != "solid" and len(idx):
            lab, k = lk.components(pos, idx)
            mn, mx, _cnt, area = lk.comp_stats(pos, idx, lab, k)
            # a tube (neon, a rail of light) against a pane: its area over the metre cells it passes through
            key = np.concatenate([lab[:, None], np.floor(pos[idx].mean(1)).astype(np.int64)], axis=1)
            _, first = np.unique(key, axis=0, return_index=True)
            thick = area / (np.maximum(np.bincount(lab[first], minlength=k), 1) * math.pi)
            out["other"].append({"name": name, "kind": kind, "pos": pos, "nrm": nrm, "idx": idx, "lab": lab,
                                 "size": (mx - mn).max(1), "tube": thick < 0.3, "mn": mn, "mx": mx, "area": area})
    if not solid:
        return out
    pos, nrm, idx = soup([{"pos": x[2], "nrm": x[3], "idx": x[4]} for x in solid])
    mat = np.concatenate([np.full(len(x[4]), i) for i, x in enumerate(solid)])
    lab, k = lk.components(pos, idx)
    mn, mx, _cnt, area = lk.comp_stats(pos, idx, lab, k)
    ext = mx - mn
    cen = (mn + mx) / 2
    g = ground(cen[:, 0], cen[:, 2])
    g = np.where(np.isnan(g), mn[:, 1], g)
    ta = lk.tri_area(pos, idx)
    faces_up = lk.face_normals(pos, idx)[:, 1] > 0.7
    up = np.bincount(lab, weights=ta * faces_up, minlength=k)
    foot = np.maximum(ext[:, 0], ext[:, 2])
    out["solid"] = {
        "names": [x[0] for x in solid], "mat": mat, "pos": pos, "nrm": nrm, "idx": idx, "lab": lab, "k": k,
        "size": ext.max(1), "ext": ext, "area": area, "foot": foot, "top": mx[:, 1] - g, "tcen": pos[idx].mean(1), "up": faces_up,
        # lies there like ground: wide, mostly facing up, not tall for its width (paving, lawns, decks, water)
        "flat": (foot >= 6.0) & (up > 0.8 * area) & (ext[:, 1] < np.maximum(3.0, 0.35 * foot))}
    return out


def shell_parts(prep, c):
    """A land's shell at coarseness c (1 = finest) -> [(material name, pos, nrm, idx)]."""
    out = []

    def run(name, pos, nrm, t, cell, facet=True):
        if not len(t):
            return
        p, t2, a = lk.compact(pos, t, [nrm])
        cp, ci, _ca, cn = lk.cluster(p, t2, cell, attrs=[], nrm=a[0], facet=facet)
        cp, cn, ci, _ = planar(cp, cn, ci, [], angle=9.0)
        if len(ci):
            out.append((name, cp, cn, ci))
    for q in prep["other"]:
        if q["kind"] == "leaf":
            p, n, i, _ = blobs(q["pos"], q["idx"], [], cell=3.4 * c)
            if len(i):
                out.append((q["name"], p, n, i))
        else:
            # lit surfaces: windows, marquees, neon of some length. Bulbs and lamps are sprites at every distance.
            # Panes keep their shape; a tube only has to keep its line.
            # (the panes and tubes that shell_fixed drew are q["taken"]: here is what is left, the large and the bent)
            keep = (q["size"] >= 1.6 * c) & ~q["taken"]
            run(q["name"], q["pos"], q["nrm"], q["idx"][(keep & ~q["tube"])[q["lab"]]], 0.8 * c)
            run(q["name"], q["pos"], q["nrm"], q["idx"][(keep & q["tube"] & (q["size"] >= 3.0 * c))[q["lab"]]], 2.2 * c)
    q = prep["solid"]
    if q:
        lab, k, cell = q["lab"], q["k"], 1.1 * c
        # how thick a part is: its area over the cells it passes through (a pipe: its diameter; a wall: 0.64 cell)
        key = np.concatenate([lab[:, None], np.floor(q["tcen"] / cell).astype(np.int64)], axis=1)
        _, first = np.unique(key, axis=0, return_index=True)
        cells = np.bincount(lab[first], minlength=k)
        thick = q["area"] / (np.maximum(cells, 1) * cell * math.pi)
        flat = q["flat"]
        # what stands: large enough, not a wire, and either tall or wide (a low wall, a stair, a quay)
        stand = ~flat & (q["size"] >= SHELL_SIZE * math.sqrt(c)) & (thick >= 0.2 * c) & ((q["top"] >= SHELL_TALL) | (q["foot"] >= 6.0))
        stand &= ~q["taken"] & ~q["small"]
        for m, name in enumerate(q["names"]):
            mine = q["mat"] == m
            # rock is all facets, which no flattening removes: coarser, and as one skin (a cluster per facing
            # would tear it into shards)
            rock = name.startswith("rock")
            # what is welded to the ground and is not ground (a sea wall with its towers, a kerbed terrace) stands too
            upright = flat[lab] & ~q["up"]
            run(name, q["pos"], q["nrm"], q["idx"][mine & (stand[lab] | upright)], cell * (1.8 if rock else 1.0), facet=not rock)
            run(name, q["pos"], q["nrm"], q["idx"][mine & flat[lab] & q["up"]], 3.0 * c)
    return out


def kind_of(mat):
    name = strip(mat.get("name", ""))
    if float(emissive(mat) @ LUMA) > 0.3:
        return "light"
    if any(w in name for w in FOLIAGE):
        return "leaf"
    return "solid"


# ---------------------------------------------------------------- LanternTown buildings

_tex_mean = {}


def tex_mean(uri):
    """Mean linear colour of a texture of lt/ (alpha-weighted)."""
    if uri not in _tex_mean:
        mean = np.array([0.5, 0.5, 0.5])
        try:
            import bpy
            img = bpy.data.images.load(os.path.join(LTDIR, uri))
            img.colorspace_settings.name = "Non-Color"
            w, h = img.size
            a = np.empty(w * h * 4, dtype=np.float32)
            img.pixels.foreach_get(a)
            bpy.data.images.remove(img)
            a = a.reshape(-1, 4)[::7]
            wgt = a[:, 3:4].astype(np.float64)
            mean = (s2l(a[:, :3]) * wgt).sum(0) / max(float(wgt.sum()), 1e-6)
        except Exception as e:  # noqa: BLE001
            print(f"FAR warning: texture {uri} unreadable ({e}); using mid grey")
        _tex_mean[uri] = mean
    return _tex_mean[uri]


_lt_cache = {}


def lt_model(name, catalog, lodcat, shell=False):
    """A building as two soups in its own space: solid (pos, nrm, idx, col, rme) and light (pos, nrm, idx, col).
    shell: the few hundred triangles of it that stand in a land's shell."""
    if (name, shell) in _lt_cache:
        return _lt_cache[(name, shell)]
    file = (lodcat.get(name) or catalog[name])["file"]
    doc, blob = lk.read_glb(os.path.join(LTDIR, file))
    images = doc.get("images", [])
    textures = doc.get("textures", [])

    def mean_of(info):
        if not info:
            return np.ones(3)
        t = textures[info["index"]]
        src = t.get("extensions", {}).get("EXT_texture_webp", {}).get("source", t.get("source"))
        return tex_mean(images[src]["uri"])
    solid, light = [], []
    for gi, p in enumerate(lk.primitives(doc, blob)):
        m = p["material"]
        nm = m.get("name", "")
        pbr = m.get("pbrMetallicRoughness", {})
        base = np.array(pbr.get("baseColorFactor", [1, 1, 1, 1]), dtype=np.float64)
        col = p["col"] if p["col"] is not None else np.ones_like(p["pos"])
        albedo = base[None, :3] * mean_of(pbr.get("baseColorTexture"))[None, :] * col
        em = emissive(m)[None, :] * mean_of(m.get("emissiveTexture"))[None, :] * np.ones_like(col)
        if nm.startswith("lt:window:"):
            em = em * col * 1.2                    # buildings.js windowGlow
        elif nm == "lt:lodglow":
            em = em * col                          # buildings.js vertexGlow
        lum = float((em @ LUMA).mean())
        if m.get("alphaMode") == "BLEND" and lum < 0.05 and base[3] < 0.5:
            continue                                # clear glass
        nrm = p["nrm"] if p["nrm"] is not None else np.zeros_like(p["pos"])
        if lum > 0.25:
            light.append({"pos": p["pos"], "nrm": nrm, "idx": p["idx"], "col": em + albedo * 0.05,
                          "g": np.full(len(p["pos"]), gi)})
            continue
        self_lit = 0.0
        if nm.startswith(("lt:leaf", "lt:hedge")):
            self_lit = 0.2 if nm.startswith("lt:leafcard") else 0.14
        elif nm.startswith("lt:brass"):
            self_lit = 0.1
        elif lum > 0.0:
            self_lit = min(1.0, lum / max(float((albedo @ LUMA).mean()), 1e-3))
        metal = 0.85 if nm.startswith(("lt:brass", "lt:iron", "lt:copper", "lt:bronze", "lt:lead", "lt:zinc", "lt:plain:m1")) else 0.0
        rme = np.tile(np.array([[0.55 if metal else 0.85, metal, self_lit]]), (len(p["pos"]), 1))
        if nm.startswith("lt:leafcard"):
            albedo = albedo * 0.75                  # a card is half holes: as a solid it must not read brighter
        solid.append({"pos": p["pos"], "nrm": nrm, "idx": p["idx"], "col": albedo, "rme": rme,
                      "g": np.full(len(p["pos"]), gi)})

    def join(lst, keys):
        if not lst:
            return None
        pos, nrm, idx = soup(lst)
        return [pos, nrm, idx] + [np.concatenate([p[k] for p in lst]) for k in keys]
    s, g = join(solid, ("col", "rme", "g")), join(light, ("col", "g"))
    target = int(np.clip(0.02 * catalog[name]["tris"], 300, 2200))
    cell = 0.32
    if shell:
        target, cell = int(np.clip(0.004 * catalog[name]["tris"], 90, 320)), 0.8
    out = None
    for _ in range(12 if shell else 8):
        res = {}
        if s is not None:
            p, n, i, a = reduce_parts(s[0], s[1], s[2], "solid", cell, attrs=[s[3], s[4]], group=s[5],
                                       drop=1.4 * cell, box=3.2 * cell)
            res["solid"] = (p, n, i, a[0], a[1])
        if g is not None:
            p, n, i, a = reduce_parts(g[0], g[1], g[2], "light", cell * 0.8, attrs=[g[3]], group=g[4], lamp=1.4 * cell)
            res["light"] = (p + n * 0.06, n, i, a[0])   # stand lit panes clear of the wall they sit in
        out = res
        if sum(len(r[2]) for r in res.values()) <= target:
            break
        cell *= 1.22
    _lt_cache[(name, shell)] = out
    return out


def place(pos, nrm, mark):
    """Model space -> the mark's place (three.js: rotation about +Y by yaw, uniform scale)."""
    s = float((mark.get("props") or {}).get("scale", 1.0) or 1.0)
    yaw = float(mark.get("yaw", 0.0) or 0.0)
    c, sn = math.cos(yaw), math.sin(yaw)
    r = np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]])
    return pos @ r.T * s + np.array(mark["pos"], dtype=np.float64), nrm @ r.T


# ---------------------------------------------------------------- kit props

def load_kit():
    path = os.path.join(ROOT, "web", "assets", "glb", "kit.glb")
    if not os.path.exists(path):
        return {}
    doc, blob = lk.read_glb(path)
    kit = {}
    for p in lk.primitives(doc, blob):
        inv = np.linalg.inv(p["top_matrix"])
        p["pos"] = p["pos"] @ inv[:3, :3].T + inv[:3, 3]
        if p["nrm"] is not None:
            p["nrm"] = p["nrm"] @ np.linalg.inv(inv[:3, :3])
            p["nrm"] /= np.maximum(np.linalg.norm(p["nrm"], axis=1, keepdims=True), 1e-12)
        kit.setdefault(strip(p["top"]), []).append(p)
    return kit


# ---------------------------------------------------------------- one land

def read_land(gpath, mpath, patience=40.0):
    """A land's manifest, stamp and GLB, all of one state: lands are rebuilt while this runs, and a far version
    made from half a file, or stamped for another file than it was made from, is worse than none.
    -> (manifest, stamp, doc, blob), or None when the files would not hold still for `patience` seconds."""
    import struct
    t0 = time.time()
    while True:
        try:
            before = (os.path.getsize(gpath), os.path.getmtime(gpath), os.path.getmtime(mpath))
            with open(gpath, "rb") as f:
                head = f.read(12)
            whole = len(head) == 12 and head[:4] == b"glTF" and struct.unpack("<I", head[8:12])[0] == before[0]
            if whole and time.time() - max(before[1], before[2]) > 1.0:
                with open(mpath) as f:
                    manifest = json.load(f)
                stamp = {"glb": file_stamp(gpath), "manifest": marks_stamp(manifest)}
                doc, blob = lk.read_glb(gpath)
                after = (os.path.getsize(gpath), os.path.getmtime(gpath), os.path.getmtime(mpath))
                if after == before and stamp["glb"] == file_stamp(gpath):
                    return manifest, stamp, doc, blob
        except (OSError, ValueError, KeyError, struct.error):
            pass                                   # mid-write: not there, cut short, or not JSON yet
        if time.time() - t0 > patience:
            return None
        time.sleep(1.0)


def is_current(zone, index):
    """Was the far version in the index made from the files the land has now? (what core/world.js asks)"""
    gpath = os.path.join(GLB, zone + ".glb")
    mpath = os.path.join(WEB, "data", "manifest", zone + ".json")
    try:
        src = index["zones"][zone]["source"]
        with open(mpath) as f:
            return (src["glb"] == file_stamp(gpath) and src["manifest"] == marks_stamp(json.load(f))
                    and os.path.exists(os.path.join(FAR, index["zones"][zone]["file"])))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def build_zone(zone, kit, catalog, lodcat):
    gpath = os.path.join(GLB, zone + ".glb")
    mpath = os.path.join(WEB, "data", "manifest", zone + ".json")
    if not (os.path.exists(gpath) and os.path.exists(mpath)):
        print(f"FAR {zone}: no GLB or manifest, skipped")
        return None
    got = read_land(gpath, mpath)
    if got is None:
        print(f"FAR {zone}: its GLB or manifest is being written, skipped (run build_far.py again)")
        return None
    manifest, stamp, doc, blob = got
    by, mats, tris_in = {}, {}, 0
    # the shell's own sources: the land without its props, and the heavy moving parts of rides, at rest
    sky_dyn = {"DYN__" + str(m["id"]) for m in manifest if m.get("kind") == "DYN" and (m.get("props") or {}).get("vis") == "sky"}
    shell_by, dyn_by, dyn_tris = {}, {}, {}
    for p in lk.primitives(doc, blob, skip=lambda t: t.startswith("SKY__") or t in sky_dyn):
        name = strip(p["material"].get("name", "")) or "none"
        mats.setdefault(name, p["material"])
        if p["top"].startswith("DYN__"):
            dyn_by.setdefault(p["top"], []).append((name, p))
            dyn_tris[p["top"]] = dyn_tris.get(p["top"], 0) + len(p["idx"])
            continue
        by.setdefault(name, []).append(p)
        tris_in += len(p["idx"])
    shell_dyn = sorted(t for t, n in dyn_tris.items() if n >= SHELL_DYN)
    props_in = 0
    for m in manifest:
        if m["kind"] != "PROP" or m["id"] in SMALL or m["id"] not in kit or (m.get("props") or {}).get("vis") == "sky":
            continue
        for p in kit[m["id"]]:
            name = strip(p["material"].get("name", "")) or "none"
            mats.setdefault(name, p["material"])
            pos, nrm = place(p["pos"], p["nrm"] if p["nrm"] is not None else np.zeros_like(p["pos"]), m)
            by.setdefault(name, []).append({"pos": pos, "nrm": nrm, "idx": p["idx"]})
            props_in += len(p["idx"])

    # the shell is made from the same sources (the props are filtered by size like everything else: a ship or
    # a tower that is placed as a prop stays, a lamp does not), plus the heavy ride parts
    shell_by = {name: list(lst) for name, lst in by.items()}
    for t in shell_dyn:
        for name, p in dyn_by[t]:
            shell_by.setdefault(name, []).append(p)

    # chunk -> list of (material dict | 'solid' | 'light', pos, nrm, idx, col, rme)
    cells = {}

    def scatter(key, pos, nrm, idx, col=None, rme=None):
        if not len(idx):
            return
        cen = pos[idx].mean(1)
        ci = np.floor(cen[:, [0, 2]] / CHUNK).astype(np.int64)
        for cx, cz in np.unique(ci, axis=0):
            t = idx[(ci[:, 0] == cx) & (ci[:, 1] == cz)]
            p, t2, a = lk.compact(pos, t, [nrm] + ([col] if col is not None else []) + ([rme] if rme is not None else []))
            cells.setdefault((int(cx), int(cz)), []).append(
                (key, p, a[0], t2, a[1] if col is not None else None, a[-1] if rme is not None else None))

    tris_nk = 0
    report = []
    for name in sorted(by):
        mat = mats[name]
        pos, nrm, idx = soup(by[name])
        kind = kind_of(mat)
        if name in ("water", "waterfall") or name.endswith("_water"):
            kind = "solid"
        p, n, i, _ = reduce_parts(pos, nrm, idx, kind, CELL if kind != "light" else 0.32, thin=2)
        tris_nk += len(i)
        report.append((len(idx), len(i), name, kind))
        scatter(name, p, n, i)

    tris_lt = n_lt = 0
    for m in manifest:
        if m["kind"] != "BUILDING" or m["id"] not in catalog or (m.get("props") or {}).get("vis") == "sky":
            continue
        model = lt_model(m["id"], catalog, lodcat)
        n_lt += 1
        if "solid" in model:
            p, n, i, c, r = model["solid"]
            p, n = place(p, n, m)
            scatter("far:solid", p, n, i, c, r)
            tris_lt += len(i)
        if "light" in model:
            p, n, i, c = model["light"]
            p, n = place(p, n, m)
            scatter("far:light", p, n, i, c)
            tris_lt += len(i)

    # ---- the shell: one node, coarsened until it fits
    shell, shell_tris, coarse = [], 0, 1.0
    for m in manifest:
        if m["kind"] != "BUILDING" or m["id"] not in catalog or (m.get("props") or {}).get("vis") == "sky":
            continue
        model = lt_model(m["id"], catalog, lodcat, shell=True)
        if "solid" in model:
            p, n, i, c, r = model["solid"]
            p, n = place(p, n, m)
            shell.append(("far:solid", p, n, i, c, r))
            shell_tris += len(i)
        if "light" in model:
            p, n, i, c = model["light"]
            p, n = place(p, n, m)
            shell.append(("far:light", p, n, i, c, None))
            shell_tris += len(i)
    ground = ground_of(manifest)
    soups = []
    for name in sorted(shell_by):
        pos, nrm, idx = soup(shell_by[name])
        kind = kind_of(mats[name])
        if name in ("water", "waterfall") or name.endswith("_water"):
            kind = "solid"
        soups.append((name, kind, pos, nrm, idx))
    prep = shell_prepare(soups, ground)
    room = max(2000, SHELL_TRIS - shell_tris)
    fixed, fixed_used = shell_fixed(prep, ground, room)
    room -= sum(len(x[3]) for x in fixed)
    for _ in range(28):
        land = shell_parts(prep, coarse)
        if sum(len(x[3]) for x in land) <= room:
            break
        coarse *= 1.09
    land = fixed + land
    if os.environ.get("FAR_VERBOSE"):
        print("     shell: " + ", ".join(f"{k} {v}" for k, v in fixed_used.items()) + f", clustered {sum(len(x[3]) for x in land) - sum(fixed_used.values())}")
        per = {}
        for name, _p, _n, i in land:
            per[name] = per.get(name, 0) + len(i)
        print("     shell: " + ", ".join(f"{n} {t}" for n, t in sorted(per.items(), key=lambda x: -x[1])[:16]))
    for name, p, n, i in land:
        if len(i):
            shell.append((name, p, n, i, None, None))
            shell_tris += len(i)

    w = lk.Writer("NOCTURNE build_far (buildings: zalo/LanternTown, MIT)")
    nodes = [(f"far_{zone}_{cx}_{cz}", cells[(cx, cz)], None) for (cx, cz) in sorted(cells)]
    if SHELL_TRIS <= 0:               # FAR_SHELL_TRIS=0: a far version without a shell, for comparisons
        shell, shell_tris, shell_dyn = [], 0, []
    if shell:
        nodes.append((f"shell_{zone}", shell, {"shell": True, "dyn": shell_dyn, "coarse": round(coarse, 2)}))
    for node_name, parts, more in nodes:
        allp = np.concatenate([q[1] for q in parts])
        lo, hi = allp.min(0), allp.max(0)
        centre, scale = (lo + hi) / 2, float(max((hi - lo).max() / 2, 1e-3))
        merged = {}
        for key, p, n, i, c, r in parts:
            merged.setdefault(key, []).append((p, n, i, c, r))
        prims = []
        for key in sorted(merged):
            lst = merged[key]
            off, P, N, I, C, R = 0, [], [], [], [], []
            for p, n, i, c, r in lst:
                P.append(p); N.append(n); I.append(i + off); off += len(p)
                if c is not None:
                    C.append(c)
                if r is not None:
                    R.append(r)
            P, N, I = np.concatenate(P), np.concatenate(N), np.concatenate(I)
            if key == "far:solid":
                mid = w.material({"name": "far:solid"})
                prims.append(w.prim(centre, scale, P, I, N, col=np.clip(np.concatenate(C), 0, 1),
                                    extra={"_RME": np.clip(np.concatenate(R), 0, 1)}, material=mid))
            elif key == "far:light":
                mid = w.material({"name": "far:light", "extras": {"gain": GAIN}})
                prims.append(w.prim(centre, scale, P, I, N, col16=np.clip(np.concatenate(C) / GAIN, 0, 1), material=mid))
            else:
                src = mats[key]
                m = {"name": key}
                for k in ("pbrMetallicRoughness", "emissiveFactor", "extensions", "alphaMode", "doubleSided"):
                    if k in src:
                        m[k] = json.loads(json.dumps(src[k]))
                m.get("pbrMetallicRoughness", {}).pop("baseColorTexture", None)
                m.get("pbrMetallicRoughness", {}).pop("metallicRoughnessTexture", None)
                if "KHR_materials_emissive_strength" in m.get("extensions", {}):
                    w.ext.add("KHR_materials_emissive_strength")
                m["extensions"] = {k: v for k, v in m.get("extensions", {}).items() if k == "KHR_materials_emissive_strength"}
                if not m["extensions"]:
                    del m["extensions"]
                prims.append(w.prim(centre, scale, P, I, N, material=w.material(m)))
        w.node(node_name, prims, centre, scale,
               extras={"min": [round(float(v), 2) for v in lo], "max": [round(float(v), 2) for v in hi], **(more or {})})
    os.makedirs(FAR, exist_ok=True)
    path = os.path.join(FAR, zone + ".glb")
    size = w.save(path + ".tmp")
    os.replace(path + ".tmp", path)      # the demo may be loading it right now
    tris = tris_nk + tris_lt
    print(f"FAR {zone}: land {tris_in} + props {props_in} -> {tris_nk} tris, {n_lt} buildings -> {tris_lt} tris, "
          f"{len(cells)} chunks, {size // 1024} KB; shell {shell_tris} tris (coarseness {coarse:.2f}"
          f"{', with ' + ', '.join(t[5:] for t in shell_dyn) if shell_dyn else ''})")
    if os.environ.get("FAR_VERBOSE"):
        for a, b, name, kind in sorted(report, reverse=True)[:14]:
            print(f"     {name:20s} {kind:6s} {a:7d} -> {b:6d}")
    return {"file": zone + ".glb", "tris": int(tris), "shell": int(shell_tris), "bytes": int(size), "chunks": len(cells), "source": stamp,
            "built": int(time.time())}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    zones = [z for z in argv if z in ZONES] or ZONES
    with open(os.path.join(LTDIR, "catalog.json")) as f:
        catalog = json.load(f)
    lodcat = {}
    lp = os.path.join(LTDIR, "lod.json")
    if os.path.exists(lp):
        with open(lp) as f:
            lodcat = json.load(f)
    kit = load_kit()
    os.makedirs(FAR, exist_ok=True)
    ipath = os.path.join(FAR, "index.json")
    if "--stale" in argv:
        try:
            with open(ipath) as f:
                index = json.load(f)
        except (OSError, ValueError):
            index = {}
        current = [z for z in zones if is_current(z, index)]
        zones = [z for z in zones if z not in current]
        print(f"FAR --stale: {', '.join(zones) or 'nothing'} to rebuild" + (f" ({', '.join(current)} current)" if current else ""))
    for z in zones:
        entry = build_zone(z, kit, catalog, lodcat)
        index = {"version": 1, "chunk": CHUNK, "gain": GAIN, "zones": {}}
        if os.path.exists(ipath):          # read again each time: another land's build may have written meanwhile
            try:
                with open(ipath) as f:
                    index = json.load(f)
            except Exception:  # noqa: BLE001
                pass
        index.update(version=1, chunk=CHUNK, gain=GAIN)
        if entry:
            index.setdefault("zones", {})[z] = entry
        with open(ipath + ".tmp", "w") as f:
            json.dump(index, f, indent=1)
        os.replace(ipath + ".tmp", ipath)
    for p in [os.path.join(FAR, f) for f in os.listdir(FAR)]:
        with open(p, "rb") as f:
            if b"/Users/" in f.read():
                raise SystemExit(f"FAR: {p} contains a local path")


main()
