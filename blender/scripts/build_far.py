"""build_far: the cheap far version of every land -> web/assets/glb/far/<zone>.glb + far/index.json.

Re-run it after a land is installed (its GLB or manifest changed); it reads only built outputs under web/:

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 \
        -P blender/scripts/build_far.py -- [hub court hexwood circuit lagoon revue]

(no names = all six; Blender is only used for its Python with numpy and to read the WebP textures.)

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
FAR = os.path.join(GLB, "far")
sys.path.insert(0, HERE)

import lodkit as lk  # noqa: E402

ZONES = ["hub", "court", "hexwood", "circuit", "lagoon", "revue"]
CHUNK = 34.0          # metres
CELL = 0.45           # clustering cell of land geometry
GAIN = 8.0            # light is stored as colour / GAIN in 16 bits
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


def lt_model(name, catalog, lodcat):
    """A building as two soups in its own space: solid (pos, nrm, idx, col, rme) and light (pos, nrm, idx, col)."""
    if name in _lt_cache:
        return _lt_cache[name]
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
    out = None
    for _ in range(8):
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
    _lt_cache[name] = out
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

def build_zone(zone, kit, catalog, lodcat):
    gpath = os.path.join(GLB, zone + ".glb")
    mpath = os.path.join(WEB, "data", "manifest", zone + ".json")
    if not (os.path.exists(gpath) and os.path.exists(mpath)):
        print(f"FAR {zone}: no GLB or manifest, skipped")
        return None
    with open(mpath) as f:
        manifest = json.load(f)
    stamp = {"glb": file_stamp(gpath), "manifest": marks_stamp(manifest)}
    doc, blob = lk.read_glb(gpath)
    by, mats, tris_in = {}, {}, 0
    for p in lk.primitives(doc, blob, skip=lambda t: t.startswith(("DYN__", "SKY__"))):
        name = strip(p["material"].get("name", "")) or "none"
        mats.setdefault(name, p["material"])
        by.setdefault(name, []).append(p)
        tris_in += len(p["idx"])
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

    w = lk.Writer("NOCTURNE build_far (buildings: zalo/LanternTown, MIT)")
    for (cx, cz) in sorted(cells):
        parts = cells[(cx, cz)]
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
        w.node(f"far_{zone}_{cx}_{cz}", prims, centre, scale,
               extras={"min": [round(float(v), 2) for v in lo], "max": [round(float(v), 2) for v in hi]})
    os.makedirs(FAR, exist_ok=True)
    path = os.path.join(FAR, zone + ".glb")
    size = w.save(path + ".tmp")
    os.replace(path + ".tmp", path)      # the demo may be loading it right now
    tris = tris_nk + tris_lt
    print(f"FAR {zone}: land {tris_in} + props {props_in} -> {tris_nk} tris, {n_lt} buildings -> {tris_lt} tris, "
          f"{len(cells)} chunks, {size // 1024} KB")
    if os.environ.get("FAR_VERBOSE"):
        for a, b, name, kind in sorted(report, reverse=True)[:14]:
            print(f"     {name:20s} {kind:6s} {a:7d} -> {b:6d}")
    return {"file": zone + ".glb", "tris": int(tris), "bytes": int(size), "chunks": len(cells), "source": stamp,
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
