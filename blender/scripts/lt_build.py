"""Build NOCTURNE's LanternTown models (full detail only) into web/assets/glb/lt/.

    BL=/Applications/Blender.app/Contents/MacOS/Blender
    # materials first (once): $BL -b --factory-startup -P third_party/LanternTown/tools/bl_mat.py -- --mat a,b --res 1024
    $BL -b --factory-startup --python-exit-code 1 -P blender/scripts/lt_build.py -- --only name1,name2
    $BL -b --factory-startup --python-exit-code 1 -P blender/scripts/lt_build.py -- --finish    # textures + catalog

Upstream generators run unchanged through their own tk.final.finalize (merge, AO / weathering masks, weighted
normals). Their library materials only exist in their WebGPU runtime, so the GLBs are written here instead:
stock glTF 2.0 with KHR_mesh_quantization, KHR_texture_transform and KHR_materials_emissive_strength,
textures shared as external WebP files in lt/tex/, tint + occlusion + weathering folded into COLOR_0.
"""
import argparse
import json
import math
import os
import struct
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LT = os.path.join(ROOT, "third_party", "LanternTown")
OUT = os.path.join(ROOT, "web", "assets", "glb", "lt")
TEXDIR = os.path.join(OUT, "tex")
META = os.path.join(LT, "out", "lt_meta")
RAW = os.environ.get("LT_RAW") or os.path.join(LT, "out", "lt_raw")  # upstream's own export, unused
MATDIR = os.path.join(LT, "out", "mat")
sys.path.insert(0, HERE)
sys.path.insert(0, LT)

from lt_jobs import JOBS  # noqa: E402

TINT_K = 0.65          # mean linear brightness of a normalised (tintable) albedo texture
UV_Q = 1024.0          # int16 UV steps per texture tile
BIG_TEX = ("ashlar", "brick", "rubble", "roof", "wood_shingle", "plaster", "cobble", "sett", "flagstone",
           "wood_oak", "wood_planks", "wood_painted", "wood_weathered", "stone")
MASONRY = ("ashlar", "rubble", "brick", "stone", "plaster", "mortar")
FOLIAGE = ("leaf", "hedge")

CATALOG = None


def catalog():
    global CATALOG
    if CATALOG is None:
        with open(os.path.join(LT, "docs", "materials.json")) as f:
            CATALOG = {m["name"]: m for m in json.load(f)["materials"]}
    return CATALOG


_MATINFO = {}


def matinfo(lib):
    if lib not in _MATINFO:
        with open(os.path.join(MATDIR, lib, "mat.json")) as f:
            _MATINFO[lib] = json.load(f)
    return _MATINFO[lib]


def s2l(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def l2s(c):
    c = np.clip(np.asarray(c, dtype=np.float64), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def lin(hexstr):
    h = hexstr.lstrip("#")
    return s2l([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def hexof(rgb):
    v = (l2s(rgb) * 255 + 0.5).astype(int)
    return "%02x%02x%02x" % (v[0], v[1], v[2])


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- material mapping

def material_spec(lib, tint, params):
    """(lib, linear tint | None, params) -> (spec, textures needed, colour mode).

    spec is a self-contained description of one glTF material; materials with the same spec["name"] are
    identical in every file, so the web runtime can share them."""
    cat = catalog()
    entry = cat.get(lib) or cat["plain"]
    p = params or {}
    tex = {}
    sp = {"name": None, "color": [1, 1, 1, 1], "metal": 0.0, "rough": 0.7, "alpha": "OPAQUE", "double": False,
          "tile": None, "albedo": None, "normal": None, "orm": None, "etex": None, "emissive": None,
          "strength": 1.0, "nscale": 1.0}

    def T(default):
        return np.array(tint[:3]) if tint is not None else lin(default)

    if entry["kind"] == "baked":
        info = matinfo(lib)
        scale = float(p.get("scale", 1.0))
        tile = [info["tile"][0] * scale, info["tile"][1] * scale]
        tintable = bool(entry.get("tintable"))
        leafy = float(p.get("leafy", 0) or 0)
        stripe = float(p.get("stripe", 0) or 0)
        rough = float(p.get("rough", 1.0))
        rough = 1.0 if rough >= 0.75 else (0.65 if rough >= 0.45 else 0.35)      # fewer materials = fewer draws
        bits = [lib]
        sp.update(metal=1.0, rough=min(1.0, rough), tile=tile, double=bool(p.get("double")))
        if leafy and lib in FOLIAGE:
            key = f"leafcard_{lib}_{int(round(leafy * 1000))}"
            tex[key] = {"kind": "leafcard", "lib": lib, "cell": leafy}
            sp.update(name=f"lt:leafcard:{lib}:{int(round(leafy * 1000))}", albedo=key, tile=[leafy, leafy],
                      alpha="MASK", double=True, metal=0.0, rough=min(1.0, 0.75 * rough))
            return sp, tex, "leaf"
        if stripe and lib == "canvas":
            t1 = T("#c8c0aa")
            t2 = lin(p["tint2"]) if p.get("tint2") else lin("#d9d2c0")
            key = f"stripe_{hexof(t1)}_{hexof(t2)}_{int(round(stripe * 100))}"
            tex[key] = {"kind": "stripe", "c1": [float(x) for x in t1], "c2": [float(x) for x in t2], "period": stripe}
            sp.update(name=f"lt:{key}", albedo=key, tile=[stripe, 0.25], metal=0.0, rough=min(1.0, 0.85 * rough),
                      double=True)
            return sp, tex, "plainweather"
        akey = f"{lib}_a"
        tex[akey] = {"kind": "albedo", "lib": lib, "tintable": tintable}
        tex[f"{lib}_n"] = {"kind": "normal", "lib": lib}
        tex[f"{lib}_orm"] = {"kind": "orm", "lib": lib}
        sp.update(albedo=akey, normal=f"{lib}_n", orm=f"{lib}_orm", nscale=float(p.get("bump", 1.0)))
        glow = float(p.get("glow", 0) or 0)
        if glow > 0.01:
            em = T("#808080") if tintable else np.array(info["preview"])
            sp.update(etex=akey, emissive=[float(x) for x in np.clip(em / (TINT_K if tintable else 1.0), 0, 1)],
                      strength=round(float(min(1.0, glow * 0.25) if lib.startswith(MASONRY + ("slate", "roof"))
                                           else min(2.5, glow * 0.6)), 2))
            bits += [hexof(em), f"g{sp['strength']}"]
        if rough != 1.0:
            bits.append(f"r{round(sp['rough'], 2)}")
        if sp["nscale"] != 1.0:
            bits.append(f"b{round(sp['nscale'], 2)}")
        if sp["double"]:
            bits.append("2s")
        sp["name"] = "lt:" + ":".join(bits)
        return sp, tex, "baked"

    rough = p.get("rough")
    if lib == "lit_pane":
        sp.update(name="lt:lit_pane", color=[0.12, 0.08, 0.04, 0.55], rough=0.1, alpha="BLEND",
                  emissive=[1.0, 0.5, 0.17], strength=2.0)
        return sp, tex, "none"
    if lib in ("plain", "metal_plain"):
        metal = float(p.get("metal", 1.0 if lib == "metal_plain" else 0.0))
        r = float(rough if rough is not None else (0.35 if lib == "metal_plain" else 0.7))
        r = round(min(1.0, r), 2)
        glow = float(p.get("glow", 0) or 0)
        sp.update(name=f"lt:plain:m{round(metal, 2)}:r{r}", metal=metal, rough=r, double=bool(p.get("double")))
        if glow > 0.01:
            c = T("#808080")
            sp.update(emissive=[float(x) for x in np.clip(c, 0, 1)], strength=round(float(min(2.5, glow * 0.3)), 2))
            sp["name"] += f":g{hexof(c)}x{sp['strength']}"
        if sp["double"]:
            sp["name"] += ":2s"
        return sp, tex, "plain"
    if lib in ("emissive", "neon"):
        c = np.clip(T("#ffb45a"), 0, 1)
        glow = float(p.get("glow", 8 if lib == "emissive" else 14))
        s = float(np.clip(glow * 0.3, 0.6, 5.5) if lib == "emissive" else np.clip(glow * 0.32, 1.2, 5.0))
        s = round(s * 2) / 2 or 0.5
        sp.update(name=f"lt:{lib}:{hexof(c)}:{s}", color=[0.02, 0.02, 0.02, 1], rough=0.4,
                  emissive=[float(x) for x in c], strength=s)
        return sp, tex, "none"
    if lib == "glass_frosted":
        c = np.clip(T("#efe6d2"), 0, 1)
        s = round(float(np.clip(p.get("glow", 3) * 0.6, 0, 3.2)), 1)
        sp.update(name=f"lt:globe:{hexof(c)}:{s}", color=[float(x) * 0.7 for x in c] + [1], rough=0.4,
                  emissive=[float(x) for x in c], strength=s)
        return sp, tex, "none"
    if lib == "glass_lantern":
        c = np.clip(T("#ffdca8"), 0, 1)
        glow = float(p.get("glow", 0.5))
        s = round(float(np.clip(1.2 + glow * 2.0, 0, 3.4)), 1) if glow > 0.02 else 0.0
        em = c * np.array([1.0, 0.62, 0.3])
        sp.update(name=f"lt:lantern:{hexof(c)}:{s}", color=[float(x) * 0.12 for x in c] + [1], rough=0.12)
        if s:
            sp.update(emissive=[float(x) for x in em], strength=s)
        else:
            sp.update(alpha="BLEND", double=True)
            sp["color"][3] = 0.25
        return sp, tex, "none"
    if lib == "glass_clear":
        c = np.clip(T("#b9c9c2"), 0, 1)
        op = round(float(p.get("opacity", 0.16)), 2)
        sp.update(name=f"lt:glass:{hexof(c)}:{op}", color=[float(x) * 0.08 for x in c] + [max(0.12, op)], rough=0.06,
                  alpha="BLEND", double=True)
        return sp, tex, "none"
    if lib == "glass_stained":
        c = np.clip(T("#c89a3c"), 0, 1)
        acc = lin(p.get("accent", "#7a1f1a"))
        pane = float(p.get("pane", 0.085))
        s = round(float(np.clip(p.get("glow", 1.6) * 0.8, 0, 3.0)), 1)
        key = f"stained_{hexof(c)}_{hexof(acc)}"
        tex[key] = {"kind": "stained", "c": [float(x) for x in c], "accent": [float(x) for x in acc]}
        sp.update(name=f"lt:{key}:{s}:{int(pane * 1000)}", color=[0.2, 0.2, 0.2, 1], rough=0.2, albedo=key,
                  etex=key, emissive=[1.0, 1.0, 1.0], strength=s, tile=[pane * 8, pane * 8])
        return sp, tex, "none"
    if lib == "window_lit":
        c = np.clip(T("#ffc27a"), 0, 1)
        s = 2.25 if p.get("glow", 2.4) * 0.85 >= 1.6 else 1.25
        c = s2l(np.round(l2s(c) * 4) / 4)
        tex["room"] = {"kind": "room"}
        sp.update(name=f"lt:window:{hexof(c)}:{s}", color=[0.012, 0.012, 0.016, 1], rough=0.08, etex="room",
                  emissive=[float(x) for x in c], strength=s, tile=[11.6, 5.4])
        return sp, tex, "window"
    if lib == "window_dark":
        sp.update(name="lt:window_dark", color=[0.014, 0.016, 0.026, 1], rough=0.07)
        return sp, tex, "none"
    if lib == "water":
        sp.update(name="lt:water", color=[0.012, 0.13, 0.16, 0.86], rough=0.04, alpha="BLEND",
                  emissive=[0.004, 0.07, 0.09], strength=1.0)
        return sp, tex, "none"
    if lib == "water_fall":
        sp.update(name="lt:water_fall", color=[0.45, 0.7, 0.9, 0.36], rough=0.1, alpha="BLEND", double=True,
                  emissive=[0.2, 0.45, 0.65], strength=0.35)
        return sp, tex, "none"
    sp.update(name="lt:plain:m0:r0.7")
    return sp, tex, "plain"


def vertex_colour(mode, lib, tint, params, mask, pos, nrm):
    """Linear COLOR_0 for loops: tint, occlusion and the upstream grime / wear / moss masks."""
    from tk.surf import _value_noise3
    cat = catalog()
    entry = cat.get(lib) or cat["plain"]
    ao, grime, wear, special = (mask[:, i].astype(np.float64) for i in range(4))
    n = len(ao)
    if mode == "window":
        seed = special
        level = 0.55 + 0.7 * ((seed * 13.37) % 1.0)
        return np.repeat(np.clip(level / 1.25, 0, 1)[:, None], 3, axis=1)
    n1 = _value_noise3(pos / 0.45, 3, 0.2, 0.8)
    n2 = _value_noise3(pos / 0.13, 11, 0.2, 0.8)
    occl = 1.0 - 0.62 * (1.0 - ao)
    if mode == "leaf":
        info = matinfo(lib)
        c1 = np.array(tint[:3]) if tint is not None else np.array(info["preview"])
        C = np.repeat(c1[None, :], n, axis=0)
        if params.get("tint2"):
            k = smoothstep(0.38, 0.62, special * 0.75 + n2 * 0.25)[:, None]
            C = C * (1 - k) + lin(params["tint2"])[None, :] * k
        C = C * ((n2 - 0.5) * 0.4 + 1)[:, None] * (1 - 0.55 * wear)[:, None]
        return np.clip(C * (0.5 + 0.5 * ao)[:, None] / TINT_K, 0, 1)
    if mode == "plain":
        c = np.array(tint[:3]) if tint is not None else lin("#808080" if lib == "plain" else "#c9c9c9")
        C = np.repeat(c[None, :], n, axis=0)
        ref = np.ones(3)
    elif mode == "plainweather":
        C = np.ones((n, 3))
        ref = np.ones(3)
    else:
        mean = np.array(matinfo(lib)["preview"])
        tintable = bool(entry.get("tintable"))
        c = np.array(tint[:3]) if (tint is not None and tintable) else mean
        C = np.repeat(c[None, :], n, axis=0)
        ref = np.full(3, TINT_K) if tintable else np.maximum(mean, 0.004)

    def mixin(C, col, k):
        return C * (1 - k[:, None]) + col * k[:, None]

    g, w, s = entry.get("grime"), entry.get("wear"), entry.get("special")
    if lib in FOLIAGE:
        occl = 0.45 + 0.55 * ao
        if params.get("tint2"):
            C = mixin(C, lin(params["tint2"])[None, :], smoothstep(0.38, 0.62, special * 0.75 + n2 * 0.25))
            s = None
        w = None
    if w:
        gain = float(params.get("wear", 1.0))
        k = smoothstep(0.35, 0.8, wear * gain * 1.25 + (n2 - 0.5) * 0.5) * smoothstep(0.02, 0.2, wear * gain)
        C = mixin(C, lin(w["color"])[None, :], k * 0.35)
    if s and s.get("kind") not in (None, "none"):
        gain = float(params.get("special", 1.0))
        amt = special * gain
        gate = smoothstep(0.02, 0.2, amt)
        sc = lin(s["color"])
        if s["kind"] == "wet":
            C = C * (1 - 0.35 * smoothstep(0.15, 0.75, amt) * gate)[:, None]
        elif s["kind"] == "fade":
            k = smoothstep(0.2, 0.8, amt + (n1 - 0.5) * 0.4) * gate
            lum = (C @ np.array([0.2126, 0.7152, 0.0722]))[:, None]
            C = mixin(C, (lum * 0.75 + sc[None, :] * 0.25) * 1.25 + 0.02, k * 0.55)
        else:
            k = smoothstep(0.42, 0.62, amt * 1.15 + (n1 - 0.5) * 0.45 + (n2 - 0.5) * 0.35) * gate
            C = mixin(C, sc[None, :] * (n2 * 0.7 + 0.65)[:, None], k * 0.85)
    if g:
        gain = float(params.get("grime", 1.0))
        amt = grime * gain
        k = smoothstep(0.3, 0.85, amt * 1.3 + (n2 - 0.5) * 0.45 + (n1 - 0.5) * 0.3) * smoothstep(0.02, 0.2, amt)
        gc = lin(g["color"])[None, :]
        dirty = (C * gc * 2.2) * 0.55 + gc * 0.45
        C = C * (1 - (k * 0.7)[:, None]) + dirty * (k * 0.7)[:, None]
    if lib.startswith(MASONRY):
        wall = smoothstep(0.35, 0.8, 1 - np.abs(nrm[:, 2]))
        top = n1 * 0.9 + 0.3
        foot = np.clip((top - pos[:, 2]) / np.maximum(top * 0.88, 1e-6), 0, 1) * wall * 0.7
        gc = lin(g["color"]) if g else np.array([0.03, 0.027, 0.023])
        C = mixin(C, C * np.array([0.4, 0.42, 0.37]) + gc * 0.5, foot)
        C = C * (1 + (n1 - 0.5) * 0.14)[:, None]
    return np.clip(C * occl[:, None] / ref[None, :], 0, 1)


# ---------------------------------------------------------------- geometry extraction

def extract(obj):
    """Per-corner arrays of one merged object, world space."""
    me = obj.data
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tl = np.empty(nt * 3, dtype=np.int32)
    me.loop_triangles.foreach_get("loops", tl)
    tp = np.empty(nt, dtype=np.int32)
    me.loop_triangles.foreach_get("polygon_index", tp)
    mi = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("material_index", mi)
    lv = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get("vertex_index", lv)
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(np.float64)
    cn = np.empty(len(me.loops) * 3, dtype=np.float32)
    me.corner_normals.foreach_get("vector", cn)
    cn = cn.reshape(-1, 3).astype(np.float64)
    uv = np.zeros(len(me.loops) * 2, dtype=np.float32)
    if me.uv_layers:
        me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2).astype(np.float64)
    mask = np.zeros(len(me.vertices) * 4, dtype=np.float32)
    a = me.attributes.get("_mask")
    if a is not None:
        a.data.foreach_get("color", mask)
    mask = mask.reshape(-1, 4)
    bpy.context.view_layer.update()
    mw = np.array(obj.matrix_world, dtype=np.float64)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    mats = []
    for m in me.materials:
        mats.append((str(m.get("tsq_lib", "plain")), list(m["tsq_tint"]) if "tsq_tint" in m else None,
                     json.loads(m["tsq_params"]) if "tsq_params" in m else {}))
    v = lv[tl]
    return {"pos": co[v], "nrm": cn[tl], "uv": uv[tl], "mask": mask[v], "mat": np.repeat(mi[tp], 3), "mats": mats}


def shift_islands(uvt, pid):
    """Move every UV-connected island by whole tiles towards the origin. uvt (n,2) in tiles per corner,
    pid (n,) welded position id; corners come in triangles."""
    key = np.concatenate([pid[:, None], np.round(uvt * 4096).astype(np.int64)], axis=1)
    _, node = np.unique(key, axis=0, return_inverse=True)
    node = node.reshape(-1)
    parent = np.arange(node.max() + 1)
    tri = node.reshape(-1, 3)
    edges = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]]])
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
    isl = parent[node]
    _, isl = np.unique(isl, return_inverse=True)
    isl = isl.reshape(-1)
    mn = np.full((isl.max() + 1, 2), 1e30)
    mx = np.full((isl.max() + 1, 2), -1e30)
    np.minimum.at(mn, isl, uvt)
    np.maximum.at(mx, isl, uvt)
    return uvt - np.round((mn + mx) / 2)[isl]


# ---------------------------------------------------------------- GLB writer

class GLB:
    def __init__(self):
        self.bin = bytearray()
        self.views, self.accs = [], []
        self.images, self.textures, self.materials = [], [], []
        self._img = {}
        self.ext = set()

    def view(self, data, target, stride=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data), "target": target}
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

    def texture(self, key):
        if key not in self._img:
            self.images.append({"uri": f"tex/{key}.webp", "mimeType": "image/webp", "name": key})
            self.textures.append({"sampler": 0, "extensions": {"EXT_texture_webp": {"source": len(self.images) - 1}}})
            self.ext.add("EXT_texture_webp")
            self._img[key] = len(self.textures) - 1
        return self._img[key]

    def material(self, sp, uvscale):
        def tinfo(key):
            t = {"index": self.texture(key)}
            if uvscale:
                t["extensions"] = {"KHR_texture_transform": {"scale": [uvscale, uvscale]}}
                self.ext.add("KHR_texture_transform")
            return t
        pbr = {"baseColorFactor": [round(float(c), 4) for c in sp["color"]],
               "metallicFactor": sp["metal"], "roughnessFactor": sp["rough"]}
        m = {"name": sp["name"], "pbrMetallicRoughness": pbr}
        if sp["albedo"]:
            pbr["baseColorTexture"] = tinfo(sp["albedo"])
        if sp["orm"]:
            pbr["metallicRoughnessTexture"] = tinfo(sp["orm"])
            m["occlusionTexture"] = tinfo(sp["orm"])
        if sp["normal"]:
            m["normalTexture"] = tinfo(sp["normal"])
            if sp["nscale"] != 1.0:
                m["normalTexture"]["scale"] = sp["nscale"]
        if sp["emissive"] is not None:
            m["emissiveFactor"] = [round(float(min(1, c)), 4) for c in sp["emissive"]]
            if sp["etex"]:
                m["emissiveTexture"] = tinfo(sp["etex"])
            if sp["strength"] != 1.0:
                m["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": sp["strength"]}}
                self.ext.add("KHR_materials_emissive_strength")
        if sp["alpha"] != "OPAQUE":
            m["alphaMode"] = sp["alpha"]
            if sp["alpha"] == "MASK":
                m["alphaCutoff"] = 0.4
        if sp["double"]:
            m["doubleSided"] = True
        self.materials.append(m)
        return len(self.materials) - 1

    def save(self, path, name, prims, translation, scale):
        required = ["KHR_mesh_quantization"]
        doc = {"asset": {"version": "2.0", "generator": "NOCTURNE lt_build (models: zalo/LanternTown, MIT)"},
               "scene": 0, "scenes": [{"nodes": [0]}],
               "nodes": [{"name": name, "mesh": 0, "translation": translation, "scale": [scale] * 3}],
               "meshes": [{"name": name, "primitives": prims}],
               "materials": self.materials, "accessors": self.accs, "bufferViews": self.views,
               "buffers": [{"byteLength": len(self.bin)}]}
        if self.textures:
            doc["textures"], doc["images"] = self.textures, self.images
            doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
        doc["extensionsUsed"] = sorted(self.ext | set(required))
        doc["extensionsRequired"] = required + (["EXT_texture_webp"] if "EXT_texture_webp" in self.ext else [])
        js = json.dumps(doc, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        self.bin += b"\0" * (-len(self.bin) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(self.bin)))
            f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
            f.write(struct.pack("<II", len(self.bin), 0x004E4942) + bytes(self.bin))


# ---------------------------------------------------------------- one model

def build_model(name, asset, variant, overrides):
    import tk
    from tk import core, asm, final
    mod = asm.load_asset(asset)
    core.clear_scene()
    params = asm.variant_params(mod, variant, overrides or None)
    core._reset_state(params["seed"])
    rng = core.Rng(f"{asset}/{params['seed']}")
    mod.build(core.P(params), rng)
    keep = {}
    meta = dict(getattr(mod, "META", {}))
    info = final.finalize(asset, name, params, meta, os.path.join(RAW, name + ".glb"), lods=False, _keep=keep)
    mount = keep["meta"].get("mount", "ground")
    parts = [extract(o) for o in keep["merged"]]

    mn = np.array(info["bounds"]["min"])
    mx = np.array(info["bounds"]["max"])
    # ground models: origin = centre of the footprint. Wall / hanging ones keep their fixing point.
    shift = np.array([-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, 0.0]) if mount == "ground" else np.zeros(3)
    lo, hi = mn + shift, mx + shift

    # a handful of triangles is not worth a draw call: hand them to a look-alike library material
    count = {}
    for part in parts:
        for mi, (lib, tint, mp) in enumerate(part["mats"]):
            count[lib] = count.get(lib, 0) + int((part["mat"] == mi).sum()) // 3
    alias = {"mortar": ("stone_smooth",), "wood_endgrain": ("wood_oak", "wood_painted"),
             "wood_weathered": ("wood_oak",), "wood_planks": ("wood_oak",), "wood_oak": ("wood_painted",),
             "plaster_rough": ("plaster_lime",), "zinc": ("lead",), "lead": ("zinc", "iron_wrought"),
             "iron_rusty": ("iron_wrought",), "stone_rough": ("stone_smooth",), "slate": ("stone_smooth",),
             "leather": ("canvas",), "bronze_aged": ("brass", "iron_wrought")}
    for part in parts:
        for mi, (lib, tint, mp) in enumerate(part["mats"]):
            if count[lib] < 1500 and not mp.get("glow"):
                for other in alias.get(lib, ()):
                    if count.get(other, 0) > count[lib]:
                        if catalog()[other].get("tintable") and tint is None:
                            tint = [float(x) for x in matinfo(lib)["preview"]]
                        part["mats"][mi] = (other, tint, mp)
                        break

    # Panes wrapped round a lamp glow: upstream draws the mantle's glare in its own shader, stock glTF cannot.
    lamps = np.array([s["pos"] for s in info["sockets"] if s["kind"] == "light"]).reshape(-1, 3)
    for part in parts:
        for mi, (lib, tint, mp) in enumerate(list(part["mats"])):
            if lib not in ("glass_clear", "glass_lantern") or not len(lamps):
                continue
            sel = np.flatnonzero(part["mat"] == mi)
            if not len(sel):
                continue
            tri = part["pos"][sel].reshape(-1, 3, 3)
            area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
            dist = np.linalg.norm(tri.mean(1)[:, None, :] - lamps[None, :, :], axis=2).min(1)
            near = (dist < 0.34) & (area < 0.06)
            if near.any():
                part["mats"].append(("lit_pane", None, {}))
                part["mat"][sel[np.repeat(near, 3)]] = len(part["mats"]) - 1

    # gather corners per output material
    groups, textures = {}, {}
    for part in parts:
        for mi, (lib, tint, mp) in enumerate(part["mats"]):
            sel = part["mat"] == mi
            if not sel.any():
                continue
            sp, tex, mode = material_spec(lib, tint, mp)
            textures.update(tex)
            pos, nrm = part["pos"][sel], part["nrm"][sel]
            col = None
            if mode != "none":
                col = vertex_colour(mode, lib, tint, mp, part["mask"][sel], pos, nrm)
            uv = None
            if sp["tile"]:
                uv = part["uv"][sel] / np.array(sp["tile"])[None, :]
            g = groups.setdefault(sp["name"], {"spec": sp, "pos": [], "nrm": [], "uv": [], "col": []})
            g["pos"].append(pos + shift)
            g["nrm"].append(nrm)
            g["uv"].append(uv)
            g["col"].append(col)

    # tiny lamp parts (a flame, a bead) join the model's biggest glow of the same kind
    ntri = {k: sum(len(a) for a in g["pos"]) // 3 for k, g in groups.items()}
    for kind in (("lt:emissive:", "lt:neon:"), ("lt:globe:", "lt:lantern:"), ("lt:window:",)):
        names = sorted((k for k in groups if k.startswith(kind)), key=lambda k: -ntri[k])
        for k in names[1:]:
            if ntri[k] < 150:
                for field in ("pos", "nrm", "uv", "col"):
                    groups[names[0]][field] += groups[k][field]
                del groups[k]

    # (x, y, z) Blender -> (x, z, -y) glTF
    def yup(a):
        return np.stack([a[:, 0], a[:, 2], -a[:, 1]], axis=1)

    allp = yup(np.concatenate([p for g in groups.values() for p in g["pos"]]))
    pmin, pmax = allp.min(0), allp.max(0)
    centre = (pmin + pmax) / 2
    scale = float(max((pmax - pmin).max() / 2, 1e-3))

    glb = GLB()
    prims = []
    tris = verts = 0
    for gname in sorted(groups):
        g = groups[gname]
        sp = g["spec"]
        pos = yup(np.concatenate(g["pos"]))
        nrm = yup(np.concatenate(g["nrm"]))
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
        pq = np.clip(np.round((pos - centre) / scale * 32767), -32767, 32767).astype(np.int16)
        nq = np.clip(np.round(nrm * 127), -127, 127).astype(np.int8)
        cols = [pq.astype(np.int32), nq.astype(np.int32)]
        uvq, uvscale = None, None
        if g["uv"][0] is not None:
            uvt = np.concatenate(g["uv"])
            uvt = np.stack([uvt[:, 0], -uvt[:, 1]], axis=1)  # glTF V runs down
            _, pid = np.unique(pq, axis=0, return_inverse=True)
            uvt = shift_islands(uvt, pid.reshape(-1))
            if np.abs(uvt).max() * UV_Q < 32700:
                uvq = np.round(uvt * UV_Q).astype(np.int16)
                uvscale = 1.0 / UV_Q
                cols.append(uvq.astype(np.int32))
            else:
                uvq = uvt.astype(np.float32)
                cols.append(np.round(uvt * UV_Q).astype(np.int32))
        cq = None
        if g["col"][0] is not None:
            cq = (np.concatenate(g["col"]) * 255 + 0.5).astype(np.uint8)
            cols.append(cq.astype(np.int32))
        key = np.concatenate(cols, axis=1)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        # keep triangle order for vertex-cache locality
        order = np.argsort(first, kind="stable")
        rank = np.empty_like(order)
        rank[order] = np.arange(len(order))
        idx = rank[inv].reshape(-1, 3)
        good = (idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2])
        idx = idx[good].ravel()
        first = first[order]
        matid = glb.material(sp, uvscale)
        # chunks of under 65535 vertices, so every index fits 16 bits
        todo = [idx.reshape(-1, 3)]
        while todo:
            t = todo.pop(0)
            used, local = np.unique(t, return_inverse=True)
            if len(used) >= 65535:
                todo = [t[:len(t) // 2], t[len(t) // 2:]] + todo
                continue
            pick = first[used]
            nv = len(pick)
            local = local.reshape(-1)
            pv = pq[pick]
            attrs = {}
            v = glb.view(np.concatenate([pv, np.zeros((nv, 1), np.int16)], axis=1).tobytes(), 34962, 8)
            attrs["POSITION"] = glb.acc(v, 5122, nv, "VEC3", True, pv.min(0).tolist(), pv.max(0).tolist())
            v = glb.view(np.concatenate([nq[pick], np.zeros((nv, 1), np.int8)], axis=1).tobytes(), 34962, 4)
            attrs["NORMAL"] = glb.acc(v, 5120, nv, "VEC3", True)
            if uvq is not None:
                if uvscale:
                    v = glb.view(uvq[pick].tobytes(), 34962, 4)
                    attrs["TEXCOORD_0"] = glb.acc(v, 5122, nv, "VEC2")
                else:
                    v = glb.view(uvq[pick].tobytes(), 34962, 8)
                    attrs["TEXCOORD_0"] = glb.acc(v, 5126, nv, "VEC2")
            if cq is not None:
                v = glb.view(np.concatenate([cq[pick], np.full((nv, 1), 255, np.uint8)], axis=1).tobytes(), 34962, 4)
                attrs["COLOR_0"] = glb.acc(v, 5121, nv, "VEC3", True)
            v = glb.view(local.astype(np.uint16).tobytes(), 34963)
            ia = glb.acc(v, 5123, len(local), "SCALAR")
            prims.append({"attributes": attrs, "indices": ia, "material": matid})
            tris += len(t)
            verts += nv

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".glb")
    glb.save(path, name, prims, [float(c) for c in centre], scale)

    lights, light_info = [], []
    for s in info["sockets"]:
        if s["kind"] != "light":
            continue
        x, y, z = np.array(s["pos"]) + shift
        lights.append([round(float(x), 3), round(float(z), 3), round(float(-y), 3)])
        pr = s.get("props", {})
        col = pr.get("color", "#ffbf6a")
        if not isinstance(col, str):
            col = "#" + hexof(col[:3])
        light_info.append({"color": col, "intensity": pr.get("intensity"), "range": pr.get("range")})

    size = hi - lo
    entry = {
        "file": name + ".glb", "width": round(float(size[0]), 2), "depth": round(float(size[1]), 2),
        "height": round(float(size[2]), 2), "tris": int(tris), "front": "-Y", "lights": lights,
        "light_info": light_info, "mount": mount, "asset": asset, "variant": variant or "default",
        # three.js local coordinates: x right, y up, +z = the front
        "min": [round(float(lo[0]), 2), round(float(lo[2]), 2), round(float(-hi[1]), 2)],
        "max": [round(float(hi[0]), 2), round(float(hi[2]), 2), round(float(-lo[1]), 2)],
        "bytes": os.path.getsize(path), "draws": len(prims), "verts": int(verts),
    }
    for k in ("passage_width", "passage_height"):
        if k in params:
            entry[k] = params[k]
    os.makedirs(META, exist_ok=True)
    with open(os.path.join(META, name + ".json"), "w") as f:
        json.dump({"entry": entry, "textures": textures, "warnings": info["warnings"], "errors": info["errors"]}, f)
    print(f"LT {name}: {tris} tris, {verts} verts, {entry['bytes'] // 1024} KB, {len(prims)} draws, "
          f"{entry['width']} x {entry['depth']} x {entry['height']} m, {len(lights)} lights")


# ---------------------------------------------------------------- textures

def load_png(path):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)          # row 0 = bottom (v = 0)


def down(a, factor):
    if factor <= 1:
        return a
    h, w, c = a.shape
    return a[:h - h % factor, :w - w % factor].reshape(h // factor, factor, w // factor, factor, c).mean((1, 3))


def save_webp(key, rgb, quality, alpha=None):
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(key, w, h, alpha=alpha is not None)
    img.colorspace_settings.name = "Non-Color"
    a = np.ones((h, w, 4), dtype=np.float32)
    a[..., :3] = np.clip(rgb, 0, 1)
    if alpha is not None:
        a[..., 3] = np.clip(alpha, 0, 1)
    img.pixels.foreach_set(a.ravel())
    img.file_format = "WEBP"
    img.save(filepath=os.path.join(TEXDIR, key + ".webp"), quality=quality)
    bpy.data.images.remove(img)


def tile_sample(a, tile, w_m, h_m, res_x, res_y):
    """Sample a tiling texture (a, covering `tile` metres) over a w_m x h_m patch."""
    h, w = a.shape[:2]
    xs = ((np.arange(res_x) + 0.5) / res_x * w_m / tile[0] * w).astype(int) % w
    ys = ((np.arange(res_y) + 0.5) / res_y * h_m / tile[1] * h).astype(int) % h
    return a[ys[:, None], xs[None, :]]


def make_texture(key, spec):
    kind = spec["kind"]
    if kind in ("albedo", "normal", "orm"):
        lib = spec["lib"]
        a = load_png(os.path.join(MATDIR, lib, ("normal" if kind == "normal" else kind) + ".png"))
        target = 1024 if (kind != "orm" and lib.startswith(BIG_TEX)) else 512
        f = max(1, a.shape[1] // target)
        a = down(a, f)
        rgb = a[..., :3]
        if kind == "albedo" and spec["tintable"]:
            mean = np.maximum(np.array(matinfo(lib)["preview"]), 0.004)
            rgb = l2s(s2l(rgb) / mean * TINT_K)
        save_webp(key, rgb, {"albedo": 82, "normal": 88, "orm": 80}[kind])
        return
    if kind == "leafcard":
        lib, cell = spec["lib"], spec["cell"]
        info = matinfo(lib)
        alb = load_png(os.path.join(MATDIR, lib, "albedo.png"))
        nm = load_png(os.path.join(MATDIR, lib, "normal.png"))
        res = 256
        a = tile_sample(alb, info["tile"], cell, cell, res, res)[..., :3]
        hgt = tile_sample(nm, info["tile"], cell, cell, res, res)[..., 3]
        mean = np.maximum(np.array(info["preview"]), 0.004)
        rgb = l2s(s2l(a) / mean * TINT_K)
        yy, xx = np.mgrid[0:res, 0:res]
        d = np.hypot((xx + 0.5) / res * 2 - 1, (yy + 0.5) / res * 2 - 1)
        d = d + (np.random.default_rng(5).random((16, 16)).repeat(16, 0).repeat(16, 1) - 0.5) * 0.3
        alpha = (hgt > smoothstep(0.45, 1.0, d) * 0.8 + 0.3).astype(np.float32)
        save_webp(key, rgb, 85, alpha)
        return
    if kind == "stripe":
        info = matinfo("canvas")
        alb = load_png(os.path.join(MATDIR, "canvas", "albedo.png"))
        res = 256
        a = tile_sample(alb, info["tile"], 0.25, 0.25, res, res)[..., :3]
        detail = s2l(a) / np.maximum(np.array(info["preview"]), 0.004)
        x = (np.arange(res) + 0.5) / res
        band = smoothstep(0.47, 0.53, np.abs((x % 1.0) - 0.5) * 2)[None, :, None]
        col = np.array(spec["c1"]) * (1 - band) + np.array(spec["c2"]) * band
        save_webp(key, l2s(detail * col), 85)
        return
    if kind == "stained":
        res = 256
        yy, xx = np.mgrid[0:res, 0:res]
        px, py = (xx + 0.5) / res * 8, (yy + 0.5) / res * 8
        dx, dy = px + py, px - py
        cx, cy = np.floor(dx) % 8, np.floor(dy) % 8
        fx, fy = dx % 1.0, dy % 1.0
        edge = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy))
        lead = smoothstep(0.035, 0.09, edge)[..., None]
        h1 = (np.sin(cx * 127.1 + cy * 311.7) * 43758.5453) % 1.0
        h2 = (np.sin(cx * 269.5 + cy * 183.3) * 43758.5453) % 1.0
        base = np.array(spec["c"]) * (h1 * 0.7 + 0.55)[..., None]
        col = np.where((h2 > 0.82)[..., None], np.array(spec["accent"]), base)
        glow = 0.8 + 0.4 * np.sin(px * math.tau / 8)[..., None] * np.sin(py * math.tau / 8)[..., None]
        save_webp(key, l2s(col * lead * glow), 88)
        return
    if kind == "room":
        # Lit interiors seen through the glazing: 4 rooms x 2 storeys, 11.6 x 5.4 m.
        W, H = 1024, 512
        yy, xx = np.mgrid[0:H, 0:W]
        mx, my = (xx + 0.5) / W * 11.6, (yy + 0.5) / H * 5.4
        rng = np.random.default_rng(7)
        cx, cy = (mx // 2.9).astype(int), (my // 2.7).astype(int)
        fx, fy = (mx % 2.9) / 2.9, (my % 2.7) / 2.7
        r1, r2, r3 = rng.random((2, 4))[cy, cx], rng.random((2, 4))[cy, cx], rng.random((2, 4))[cy, cx]
        wall = np.array([0.55, 0.36, 0.17]) * (1 - r1[..., None]) + np.array([0.62, 0.44, 0.34]) * r1[..., None]
        wall = wall * (1 - 0.45 * smoothstep(0.35, 1.0, fy))[..., None]
        lx, ly = 0.2 + 0.6 * r1, 0.35 + 0.3 * r2
        d2 = ((fx - lx) * 2.9) ** 2 + ((fy - ly) * 2.7) ** 2
        room = wall * (0.5 + 1.3 * np.exp(-d2 * 1.4))[..., None]
        frame = (np.abs(fx - (lx + 0.4) % 1.0) * 2.9 < 0.28) & (np.abs(fy - 0.62) * 2.7 < 0.2)
        furn = (fy < 0.12 + 0.2 * r2) & (fx < 0.45)
        room = room * np.where(frame, 0.45, 1.0)[..., None] * np.where(furn, 0.28, 1.0)[..., None]
        px = mx % 1.45
        fold = 0.5 + 0.5 * np.sin(px * 55 + np.sin(px * 13) * 2)
        drape = smoothstep(0.34, 0.24, np.minimum(px, 1.45 - px) + 0.12 * (1 - fy) * r3)
        curcol = np.where((r3 > 0.6)[..., None], np.array([0.62, 0.17, 0.2]), np.array([0.8, 0.55, 0.32]))
        room = room * (1 - drape[..., None]) + curcol * (fold * 0.5 + 0.35)[..., None] * drape[..., None]
        save_webp(key, l2s(room * 0.85), 88)


def finish():
    os.makedirs(TEXDIR, exist_ok=True)
    textures, entries = {}, {}
    order = [j[0] for j in JOBS]
    for name in order:
        p = os.path.join(META, name + ".json")
        if not os.path.exists(p) or not os.path.exists(os.path.join(OUT, name + ".glb")):
            continue
        with open(p) as f:
            d = json.load(f)
        textures.update(d["textures"])
        entries[name] = d["entry"]
        if d["entry"].get("mount") == "wall":
            # a point light a few centimetres off a wall piece burns it out: stand the light clear of the wall
            d["entry"]["lights"] = [[x, y, max(z, 0.9)] for x, y, z in d["entry"]["lights"]]
    for key, spec in sorted(textures.items()):
        if not os.path.exists(os.path.join(TEXDIR, key + ".webp")):
            make_texture(key, spec)
    with open(os.path.join(OUT, "catalog.json"), "w") as f:
        json.dump(entries, f, indent=1)
    gb = sum(e["bytes"] for e in entries.values())
    tb = sum(os.path.getsize(os.path.join(TEXDIR, k + ".webp")) for k in textures)
    print(f"LT finish: {len(entries)} models, {sum(e['tris'] for e in entries.values())} tris, "
          f"geometry {gb / 1e6:.1f} MB, {len(textures)} textures {tb / 1e6:.1f} MB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--finish", action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if a.only:
        jobs = {j[0]: j for j in JOBS}
        for name in a.only.split(","):
            build_model(*jobs[name])
    if a.finish:
        finish()


main()
