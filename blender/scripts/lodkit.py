"""lodkit: what lt_lod.py and build_far.py share. GLB reading and writing with numpy, loose parts, vertex
clustering and stand-in shapes. No bpy in here, so it also runs under any Python that has numpy.

Everything is in glTF / three.js space (x east, y up, z = -north), metres.
"""
import json
import struct

import numpy as np

CTYPE = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
NORM = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}


# ---------------------------------------------------------------- reading

def read_glb(path):
    """-> (json, bin). Only the first binary chunk (what every file of this project has)."""
    with open(path, "rb") as f:
        d = f.read()
    if d[:4] != b"glTF":
        raise ValueError(f"{path}: not a GLB")
    jl = struct.unpack("<I", d[12:16])[0]
    doc = json.loads(d[20:20 + jl])
    off = 20 + jl
    blob = b""
    if off + 8 <= len(d):
        bl = struct.unpack("<I", d[off:off + 4])[0]
        blob = d[off + 8:off + 8 + bl]
    return doc, blob


def accessor(doc, blob, i, raw=False):
    a = doc["accessors"][i]
    v = doc["bufferViews"][a["bufferView"]]
    dt = np.dtype(CTYPE[a["componentType"]])
    n = NCOMP[a["type"]]
    start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = v.get("byteStride") or dt.itemsize * n
    count = a["count"]
    if stride == dt.itemsize * n:
        out = np.frombuffer(blob, dtype=dt, count=count * n, offset=start).reshape(count, n)
    else:
        rows = np.frombuffer(blob, dtype=np.uint8, count=(count - 1) * stride + dt.itemsize * n, offset=start)
        idx = (np.arange(count)[:, None] * stride + np.arange(dt.itemsize * n)[None, :]).ravel()
        out = rows[idx].view(dt).reshape(count, n)
    if raw:
        return out
    out = out.astype(np.float64)
    if a.get("normalized") and a["componentType"] in NORM:
        out = np.maximum(out / NORM[a["componentType"]], -1.0)
    return out


def node_matrices(doc):
    """World matrix of every node (4x4, column vectors)."""
    nodes = doc.get("nodes", [])
    local = []
    for n in nodes:
        if "matrix" in n:
            m = np.array(n["matrix"], dtype=np.float64).reshape(4, 4).T
        else:
            t = n.get("translation", [0, 0, 0])
            q = n.get("rotation", [0, 0, 0, 1])
            s = n.get("scale", [1, 1, 1])
            x, y, z, w = q
            r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            m = np.eye(4)
            m[:3, :3] = r * np.array(s)[None, :]
            m[:3, 3] = t
        local.append(m)
    world = [None] * len(nodes)
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i

    def get(i):
        if world[i] is None:
            world[i] = local[i] if i not in parent else get(parent[i]) @ local[i]
        return world[i]
    for i in range(len(nodes)):
        get(i)
    return world, parent


def primitives(doc, blob, skip=None):
    """Every triangle primitive in world space:
    {node, top (name of its top-level ancestor), top_matrix (its world matrix), material (the glTF material dict
    or {}), pos (n,3), nrm (n,3) or None, uv (n,2) raw or None, uvscale, col (n,3) or None, idx (m,3), extra}.
    skip(top_name) -> True leaves a subtree out."""
    world, parent = node_matrices(doc)
    nodes = doc.get("nodes", [])
    mats = doc.get("materials", [])

    def top(i):
        while i in parent:
            i = parent[i]
        return i
    out = []
    for i, n in enumerate(nodes):
        if "mesh" not in n:
            continue
        ti = top(i)
        t = nodes[ti].get("name", "")
        if skip and skip(t):
            continue
        m = world[i]
        rot = m[:3, :3]
        nmat = np.linalg.inv(rot).T
        flip = np.linalg.det(rot) < 0
        for p in doc["meshes"][n["mesh"]]["primitives"]:
            if p.get("mode", 4) != 4 or "POSITION" not in p["attributes"]:
                continue
            at = p["attributes"]
            pos = accessor(doc, blob, at["POSITION"]) @ rot.T + m[:3, 3]
            nrm = None
            if "NORMAL" in at:
                nrm = accessor(doc, blob, at["NORMAL"]) @ nmat.T
                nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
            uv = accessor(doc, blob, at["TEXCOORD_0"]) if "TEXCOORD_0" in at else None
            col = accessor(doc, blob, at["COLOR_0"])[:, :3] if "COLOR_0" in at else None
            if "indices" in p:
                idx = accessor(doc, blob, p["indices"], raw=True).astype(np.int64).reshape(-1, 3)
            else:
                idx = np.arange(len(pos), dtype=np.int64).reshape(-1, 3)
            if flip:
                idx = idx[:, ::-1]
            mat = mats[p["material"]] if "material" in p else {}
            uvscale = 1.0
            tex = (mat.get("pbrMetallicRoughness", {}).get("baseColorTexture") or mat.get("emissiveTexture") or {})
            tt = tex.get("extensions", {}).get("KHR_texture_transform")
            if tt:
                uvscale = float(tt.get("scale", [1, 1])[0])
            extra = {k: accessor(doc, blob, v) for k, v in at.items() if k.startswith("_")}
            out.append({"node": n.get("name", ""), "top": t, "top_matrix": world[ti], "material": mat, "pos": pos, "nrm": nrm, "uv": uv,
                        "uvscale": uvscale, "col": col, "idx": idx, "extra": extra})
    return out


# ---------------------------------------------------------------- geometry

def tri_area(pos, idx):
    a, b, c = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
    return np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2


def face_normals(pos, idx):
    a, b, c = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
    n = np.cross(b - a, c - a)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)


def weld_ids(pos, tol=0.002):
    """Id per vertex, equal for vertices at the same place."""
    q = np.round(pos / tol).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    return inv.reshape(-1)


def components(pos, idx, tol=0.002):
    """Loose parts: label per triangle (0..k-1) by shared (welded) vertices."""
    if not len(idx):
        return np.zeros(0, dtype=np.int64), 0
    wid = weld_ids(pos, tol)
    t = wid[idx]
    n = int(wid.max()) + 1
    parent = np.arange(n)
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]]])
    while True:
        a, b = parent[edges[:, 0]], parent[edges[:, 1]]
        lo = np.minimum(a, b)
        before = parent.copy()
        np.minimum.at(parent, a, lo)
        np.minimum.at(parent, b, lo)
        while True:
            nxt = parent[parent]
            if np.array_equal(nxt, parent):
                break
            parent = nxt
        if np.array_equal(parent, before):
            break
    lab = parent[t[:, 0]]
    _, lab = np.unique(lab, return_inverse=True)
    lab = lab.reshape(-1)
    return lab, int(lab.max()) + 1


def comp_stats(pos, idx, lab, k):
    """Per loose part: bounding box (k,3) x2, triangle count, area."""
    mn = np.full((k, 3), 1e30)
    mx = np.full((k, 3), -1e30)
    for c in range(3):
        p = pos[idx[:, c]]
        np.minimum.at(mn, lab, p)
        np.maximum.at(mx, lab, p)
    count = np.bincount(lab, minlength=k)
    area = np.bincount(lab, weights=tri_area(pos, idx), minlength=k)
    return mn, mx, count, area


_OCT_V = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], dtype=np.float64)
_OCT_T = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
_BOX_V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], dtype=np.float64)
_BOX_Q = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])


_TET_V = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], dtype=np.float64)
_TET_T = np.array([[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]])


def _solids(centre, half, verts, tris):
    """(k,3) centres and half sizes -> closed shapes with shared corners and smooth normals: pos, nrm, idx."""
    k, nv = len(centre), len(verts)
    pos = (centre[:, None, :] + verts[None, :, :] * half[:, None, :]).reshape(-1, 3)
    nrm = np.tile(verts / np.linalg.norm(verts, axis=1, keepdims=True), (k, 1))
    idx = (np.arange(k)[:, None, None] * nv + tris[None, :, :]).reshape(-1, 3)
    return pos, nrm, idx


def octahedra(centre, half):
    """8 triangles, 6 corners each"""
    return _solids(centre, half, _OCT_V, _OCT_T)


def tetrahedra(centre, half):
    """4 triangles, 4 corners each (a point of light)"""
    return _solids(centre, half, _TET_V, _TET_T)


def boxes(mn, mx):
    """12 triangles, 8 corners each"""
    quads = _BOX_Q
    tris = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    return _solids((mn + mx) / 2, (mx - mn) / 2, _BOX_V, tris)


def cluster(pos, idx, cell, attrs=(), nrm=None, facet=True, group=None):
    """Vertex clustering. Vertices that fall into one cell (and, with facet, face the same way; and, with
    group, belong to the same group id) become one vertex at their mean; triangles that lose a corner go.
    cell may be a number or one value per vertex. attrs: per-vertex arrays averaged the same way.
    -> pos, idx, [attrs...], nrm (area-weighted, from the new faces)."""
    if not len(idx):
        return pos[:0], idx[:0], [a[:0] for a in attrs], pos[:0]
    cell = np.broadcast_to(np.asarray(cell, dtype=np.float64), (len(pos),))
    q = np.floor(pos / cell[:, None]).astype(np.int64)
    cols = [q, np.round(cell * 1000).astype(np.int64)[:, None]]
    if facet:
        if nrm is None:
            fn = face_normals(pos, idx)
            vn = np.zeros_like(pos)
            for c in range(3):
                np.add.at(vn, idx[:, c], fn)
            nrm = vn
        ax = np.argmax(np.abs(nrm), axis=1)
        sg = (np.take_along_axis(nrm, ax[:, None], axis=1)[:, 0] < 0).astype(np.int64)
        cols.append((ax * 2 + sg)[:, None])
    if group is not None:
        cols.append(np.asarray(group, dtype=np.int64)[:, None])
    key = np.concatenate(cols, axis=1)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    n = int(inv.max()) + 1
    cnt = np.bincount(inv, minlength=n).astype(np.float64)

    def mean(a):
        out = np.zeros((n,) + a.shape[1:])
        np.add.at(out, inv, a)
        return out / cnt.reshape((-1,) + (1,) * (a.ndim - 1))
    npos = mean(pos)
    nattr = [mean(a) for a in attrs]
    t = inv[idx]
    good = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    t = t[good]
    if len(t):
        # the same triangle twice (two skins of a thin part that met) is drawn once
        s = np.sort(t, axis=1)
        _, first = np.unique(s, axis=0, return_index=True)
        t = t[np.sort(first)]
        t = t[tri_area(npos, t) > 1e-7]
    used, t2 = np.unique(t, return_inverse=True)
    t2 = t2.reshape(-1, 3)
    npos = npos[used]
    nattr = [a[used] for a in nattr]
    fn = np.cross(npos[t2[:, 1]] - npos[t2[:, 0]], npos[t2[:, 2]] - npos[t2[:, 0]]) if len(t2) else np.zeros((0, 3))
    vn = np.zeros_like(npos)
    for c in range(3):
        np.add.at(vn, t2[:, c], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-20)
    return npos, t2, nattr, vn


def compact(pos, idx, attrs=()):
    used, t = np.unique(idx, return_inverse=True)
    return pos[used], t.reshape(-1, 3), [a[used] for a in attrs]


# ---------------------------------------------------------------- writing

class Writer:
    """A small GLB writer: quantised positions (int16 around the node), int8 normals, optional colours."""

    def __init__(self, generator):
        self.bin = bytearray()
        self.views, self.accs, self.materials, self.meshes, self.nodes = [], [], [], [], []
        self.images, self.textures, self.samplers = [], [], []
        self.ext, self.required = set(), set()
        self.generator = generator
        self._mat = {}

    def view(self, data, target=None, stride=None):
        self.bin += b"\0" * (-len(self.bin) % 4)
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if target:
            v["target"] = target
        if stride:
            v["byteStride"] = stride
        self.bin += data
        self.views.append(v)
        return len(self.views) - 1

    def acc(self, view, ctype, count, typ, normalized=False, mn=None, mx=None):
        a = {"bufferView": view, "componentType": ctype, "count": int(count), "type": typ}
        if normalized:
            a["normalized"] = True
        if mn is not None:
            a["min"], a["max"] = mn, mx
        self.accs.append(a)
        return len(self.accs) - 1

    def material(self, m):
        """m: a glTF material dict (copied as it is); the same name is written once."""
        key = m.get("name") or json.dumps(m, sort_keys=True)
        if key not in self._mat:
            self.materials.append(m)
            self._mat[key] = len(self.materials) - 1
        return self._mat[key]

    def indices(self, idx, nv):
        flat = np.asarray(idx).reshape(-1)
        if nv <= 65535:
            return self.acc(self.view(flat.astype(np.uint16).tobytes(), 34963), 5123, len(flat), "SCALAR")
        return self.acc(self.view(flat.astype(np.uint32).tobytes(), 34963), 5125, len(flat), "SCALAR")

    def prim(self, centre, scale, pos, idx, nrm=None, col=None, col16=None, extra=None, material=None):
        """One primitive. pos is quantised relative to (centre, scale) of the node that will carry it.
        col: 0..1 (uint8). col16: 0..1 (uint16, for light that needs the range). extra: {"_NAME": 0..1 (n,k) uint8}."""
        nv = len(pos)
        pq = np.clip(np.round((pos - centre) / scale * 32767), -32767, 32767).astype(np.int16)
        attrs = {}
        v = self.view(np.concatenate([pq, np.zeros((nv, 1), np.int16)], axis=1).tobytes(), 34962, 8)
        attrs["POSITION"] = self.acc(v, 5122, nv, "VEC3", True, pq.min(0).tolist(), pq.max(0).tolist())
        if nrm is not None:
            nq = np.clip(np.round(nrm * 127), -127, 127).astype(np.int8)
            v = self.view(np.concatenate([nq, np.zeros((nv, 1), np.int8)], axis=1).tobytes(), 34962, 4)
            attrs["NORMAL"] = self.acc(v, 5120, nv, "VEC3", True)
        if col is not None:
            cq = np.clip(np.round(col * 255), 0, 255).astype(np.uint8)
            v = self.view(np.concatenate([cq, np.full((nv, 1), 255, np.uint8)], axis=1).tobytes(), 34962, 4)
            attrs["COLOR_0"] = self.acc(v, 5121, nv, "VEC3", True)
        if col16 is not None:
            cq = np.clip(np.round(col16 * 65535), 0, 65535).astype(np.uint16)
            v = self.view(np.concatenate([cq, np.full((nv, 1), 65535, np.uint16)], axis=1).tobytes(), 34962, 8)
            attrs["COLOR_0"] = self.acc(v, 5123, nv, "VEC3", True)
        for name, a in (extra or {}).items():
            aq = np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
            pad = (-aq.shape[1]) % 4
            if pad:
                aq = np.concatenate([aq, np.zeros((nv, pad), np.uint8)], axis=1)
            v = self.view(aq.tobytes(), 34962, aq.shape[1])
            attrs[name] = self.acc(v, 5121, nv, {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}[a.shape[1]], True)
        p = {"attributes": attrs, "indices": self.indices(idx, nv)}
        if material is not None:
            p["material"] = material
        self.required.add("KHR_mesh_quantization")
        return p

    def node(self, name, prims, centre, scale, extras=None):
        self.meshes.append({"name": name, "primitives": prims})
        n = {"name": name, "mesh": len(self.meshes) - 1, "translation": [float(c) for c in centre], "scale": [float(scale)] * 3}
        if extras:
            n["extras"] = extras
        self.nodes.append(n)
        return len(self.nodes) - 1

    def save(self, path, extras=None):
        doc = {"asset": {"version": "2.0", "generator": self.generator},
               "scene": 0, "scenes": [{"nodes": list(range(len(self.nodes)))}],
               "nodes": self.nodes, "meshes": self.meshes, "accessors": self.accs, "bufferViews": self.views,
               "buffers": [{"byteLength": len(self.bin) + (-len(self.bin) % 4)}]}
        if self.materials:
            doc["materials"] = self.materials
        if self.textures:
            doc["textures"], doc["images"], doc["samplers"] = self.textures, self.images, self.samplers
        if extras:
            doc["scenes"][0]["extras"] = extras
        used = sorted(self.ext | self.required)
        if used:
            doc["extensionsUsed"] = used
        if self.required:
            doc["extensionsRequired"] = sorted(self.required)
        js = json.dumps(doc, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        self.bin += b"\0" * (-len(self.bin) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(self.bin)))
            f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
            f.write(struct.pack("<II", len(self.bin), 0x004E4942) + bytes(self.bin))
        return 28 + len(js) + len(self.bin)
