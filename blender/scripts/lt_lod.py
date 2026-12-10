"""Reduced LanternTown models for distance: web/assets/glb/lt/<name>.lod.glb + lt/lod.json (the list).

The geometry is LanternTown's OWN far level (its LOD2: authored where the generator models one, otherwise its
reducer, otherwise its decimated copy; whichever its picture gate picks, see third_party/LanternTown/docs/LOD.md).
This script only re-writes that level in NOCTURNE's GLB dialect, exactly as lt_build.py writes the full model:
same material names (so the runtime shares materials and textures with the full model), same origin, the same
COLOR_0 recipe, quantised attributes. Lit windows take their brightness from the full model's windows, so a
window does not change when the level does. To keep draws down, only the few materials that carry a model's
look keep their texture; the small rest is baked to one vertex-coloured material (lt:lodflat) and the small
lights to another (lt:lodglow). A level that is not under 30 % of the full model is not kept.

Two steps, both re-runnable (finished work is skipped):

    BL=/Applications/Blender.app/Contents/MacOS/Blender
    # 1. LanternTown builds its levels (about 1 to 6 minutes per model; 4 at a time)
    python3 blender/scripts/lt_lod.py --levels [--only name1,name2] [--jobs 4]
    # 2. convert to web/assets/glb/lt/<name>.lod.glb (next to the full model: they share lt/tex/)
    $BL -b --factory-startup --python-exit-code 1 -P blender/scripts/lt_lod.py -- [--only name1,name2]

Step 1 writes into LT_LOD_OUT (default third_party/LanternTown/out/lt_lod; nothing of it is shipped).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LT = os.path.join(ROOT, "third_party", "LanternTown")
OUT = os.path.join(ROOT, "web", "assets", "glb", "lt")
LEVELS = os.environ.get("LT_LOD_OUT") or os.path.join(LT, "out", "lt_lod")
BLENDER = os.environ.get("BLENDER") or "/Applications/Blender.app/Contents/MacOS/Blender"
sys.path.insert(0, HERE)

from lt_jobs import JOBS  # noqa: E402


def args_after_dashes():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]


def opt(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


# ---------------------------------------------------------------- step 1: LanternTown's levels

def run_levels(argv):
    from concurrent.futures import ThreadPoolExecutor
    only = set(opt(argv, "--only", "").split(",")) - {""}
    by = {}
    for name, asset, variant, ov in JOBS:
        if only and name not in only:
            continue
        if os.path.exists(os.path.join(LEVELS, asset, name + ".lod2.glb")):
            continue
        by.setdefault(asset, []).append({"name": name, "variant": variant, "params": ov})
    os.makedirs(LEVELS, exist_ok=True)

    def run(asset):
        jf = os.path.join(LEVELS, f"_jobs_{asset}.json")
        with open(jf, "w") as f:
            json.dump(by[asset], f)
        # PYTHONHASHSEED pinned as LanternTown's own tools/tsq does (set order decides the reducer's ties)
        p = subprocess.run([BLENDER, "--background", "--factory-startup", "--python-use-system-env", "--python",
                            os.path.join(LT, "tools", "bl_build.py"), "--", "--asset", asset, "--jobs", jf,
                            "--lods", "1", "--out", LEVELS],
                           cwd=LT, capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED="0"))
        rows = []
        for line in p.stdout.splitlines():
            if line.startswith("TSQ_RESULT "):
                r = json.loads(line[11:])
                rows.append(f"  {r.get('variant')}: {r.get('tris')} tris -> "
                            + (", ".join(f"{l['tris']} ({l['mode']})" for l in r.get("lods") or []) or "NO LEVELS")
                            + (" ERROR " + (r.get("error") or "")[-200:] if not r.get("ok") else ""))
        return asset, rows or ["  no result: " + (p.stdout + p.stderr)[-400:]]
    with ThreadPoolExecutor(int(opt(argv, "--jobs", "4"))) as ex:
        for asset, rows in ex.map(run, sorted(by, key=lambda a: -len(by[a]))):
            print(asset)
            print("\n".join(rows), flush=True)


# ---------------------------------------------------------------- step 2: convert

KEEP_SHARE, KEEP_MAX = 0.07, 5     # a material keeps its texture from this share of the surface on; at most so many
GLOW = 8.0                         # small lights: COLOR_0 = light / GLOW (web/src/modules/buildings.js, lt:lodglow)
LUMA = (0.2126, 0.7152, 0.0722)
_mean = {}


def tex_mean(key):
    """Mean linear colour of a shared texture (web/assets/glb/lt/tex/<key>.webp), alpha-weighted."""
    import numpy as np
    if key not in _mean:
        mean = np.array([0.5, 0.5, 0.5])
        try:
            import bpy
            img = bpy.data.images.load(os.path.join(OUT, "tex", key + ".webp"))
            img.colorspace_settings.name = "Non-Color"
            w, h = img.size
            a = np.empty(w * h * 4, dtype=np.float32)
            img.pixels.foreach_get(a)
            bpy.data.images.remove(img)
            a = a.reshape(-1, 4)[::7].astype(np.float64)
            rgb = np.where(a[:, :3] <= 0.04045, a[:, :3] / 12.92, ((a[:, :3] + 0.055) / 1.055) ** 2.4)
            mean = (rgb * a[:, 3:4]).sum(0) / max(float(a[:, 3].sum()), 1e-6)
        except Exception as e:  # noqa: BLE001
            print(f"LOD warning: texture {key} unreadable ({e}); using mid grey")
        _mean[key] = mean
    return _mean[key]


def flat_spec(name):
    sp = {"name": name, "color": [1, 1, 1, 1], "metal": 0.0, "rough": 0.8, "alpha": "OPAQUE",
          "double": name.endswith(":2s"), "tile": None, "albedo": None, "normal": None, "orm": None, "etex": None,
          "emissive": None, "strength": 1.0, "nscale": 1.0}
    if name == "lt:lodglow":
        sp.update(color=[0, 0, 0, 1], rough=1.0, emissive=[1.0, 1.0, 1.0], strength=GLOW)
    return sp


def convert_all(argv):
    import numpy as np
    import lodkit as lk
    keep = sys.argv
    sys.argv = [keep[0]]          # lt_build parses the command line on import
    try:
        import lt_build as lb
    finally:
        sys.argv = keep

    def blender(a):               # glTF (x, y, z) -> Blender (x, -z, y)
        return np.stack([a[:, 0], -a[:, 2], a[:, 1]], axis=1)

    def yup(a):
        return np.stack([a[:, 0], a[:, 2], -a[:, 1]], axis=1)

    def convert(name, asset):
        src = os.path.join(LEVELS, asset, name + ".lod2.glb")
        side = os.path.join(LEVELS, asset, name + ".json")
        full = os.path.join(OUT, name + ".glb")
        if not (os.path.exists(src) and os.path.exists(side) and os.path.exists(full)):
            return None
        with open(side) as f:
            info = json.load(f)
        doc, blob = lk.read_glb(src)
        mount = info["meta"].get("mount", "ground")
        if info["params"].get("mount") in ("hang", "wall", "ground", "wall_ground"):
            mount = info["params"]["mount"]
        mn, mx = np.array(info["bounds"]["min"]), np.array(info["bounds"]["max"])
        shift = np.array([-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, 0.0]) if mount == "ground" else np.zeros(3)

        # the full model's decision which small materials are drawn with a look-alike (lt_build.build_model)
        count = {}
        for mname, tris in info["stats"]["materials"].items():
            lib = info["stats"]["libs"].get(mname, "plain")
            count[lib] = count.get(lib, 0) + int(tris)
        alias = {"mortar": ("stone_smooth",), "wood_endgrain": ("wood_oak", "wood_painted"),
                 "wood_weathered": ("wood_oak",), "wood_planks": ("wood_oak",), "wood_oak": ("wood_painted",),
                 "plaster_rough": ("plaster_lime",), "zinc": ("lead",), "lead": ("zinc", "iron_wrought"),
                 "iron_rusty": ("iron_wrought",), "stone_rough": ("stone_smooth",), "slate": ("stone_smooth",),
                 "leather": ("canvas",), "bronze_aged": ("brass", "iron_wrought")}
        lamps = np.array([s["pos"] for s in info["sockets"] if s["kind"] == "light"]).reshape(-1, 3)

        groups, tris_in = {}, 0
        for p in lk.primitives(doc, blob):
            ex = p["material"].get("extras", {})
            lib = str(ex.get("tsq_lib", "plain"))
            tint = list(ex["tsq_tint"]) if "tsq_tint" in ex else None
            mp = ex.get("tsq_params", {})
            if isinstance(mp, str):
                mp = json.loads(mp)
            if count.get(lib, 0) < 1500 and not mp.get("glow"):
                for other in alias.get(lib, ()):
                    if count.get(other, 0) > count.get(lib, 0):
                        if lb.catalog()[other].get("tintable") and tint is None:
                            tint = [float(x) for x in lb.matinfo(lib)["preview"]]
                        lib = other
                        break
            c = p["idx"].ravel()
            tris_in += len(p["idx"])
            pos, nrm = blender(p["pos"])[c], blender(p["nrm"])[c]
            uv = p["uv"][c] if p["uv"] is not None else np.zeros((len(c), 2))
            uv = np.stack([uv[:, 0], 1.0 - uv[:, 1]], axis=1)
            mask = p["extra"]["_MASK"][c] if "_MASK" in p["extra"] else np.zeros((len(c), 4))
            sel = [(lib, tint, mp, np.ones(len(c), dtype=bool))]
            if lib in ("glass_clear", "glass_lantern") and len(lamps):
                # panes wrapped round a lamp glow (lt_build.build_model)
                tri = pos.reshape(-1, 3, 3)
                area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
                dist = np.linalg.norm(tri.mean(1)[:, None, :] - lamps[None, :, :], axis=2).min(1)
                near = np.repeat((dist < 0.34) & (area < 0.06), 3)
                if near.any():
                    sel = [(lib, tint, mp, ~near), ("lit_pane", None, {}, near)]
            for lib2, tint2, mp2, m in sel:
                if not m.any():
                    continue
                sp, _tex, mode = lb.material_spec(lib2, tint2, mp2)
                col = None
                if mode != "none":
                    col = lb.vertex_colour(mode, lib2, tint2, mp2, mask[m], pos[m], nrm[m])
                uvt = uv[m] / np.array(sp["tile"])[None, :] if sp["tile"] else None
                g = groups.setdefault(sp["name"], {"spec": sp, "mode": mode, "pos": [], "nrm": [], "uv": [], "col": []})
                g["pos"].append(pos[m] + shift)
                g["nrm"].append(nrm[m])
                g["uv"].append(uvt)
                g["col"].append(col)

        ntri = {k: sum(len(a) for a in g["pos"]) // 3 for k, g in groups.items()}
        for kind in (("lt:emissive:", "lt:neon:"), ("lt:globe:", "lt:lantern:"), ("lt:window:",)):
            names = sorted((k for k in groups if k.startswith(kind)), key=lambda k: -ntri[k])
            for k in names[1:]:
                if ntri[k] < 150:
                    for field in ("pos", "nrm", "uv", "col"):
                        groups[names[0]][field] += groups[k][field]
                    del groups[k]

        # lit windows: the brightness of the nearest window corner of the full model
        fdoc, fblob = lk.read_glb(full)
        wpos, wcol = [], []
        for p in lk.primitives(fdoc, fblob):
            if p["material"].get("name", "").startswith("lt:window:") and p["col"] is not None:
                wpos.append(p["pos"])
                wcol.append(p["col"])
        if wpos:
            wpos, wcol = np.concatenate(wpos), np.concatenate(wcol)
            for gname, g in groups.items():
                if not gname.startswith("lt:window:") or g["col"][0] is None:
                    continue
                q = yup(np.concatenate(g["pos"]))
                out = np.empty((len(q), 3))
                for a in range(0, len(q), 512):
                    d = ((q[a:a + 512, None, :] - wpos[None, :, :]) ** 2).sum(2)
                    out[a:a + 512] = wcol[d.argmin(1)]
                g["col"] = [out]

        # Fewer draws: the materials that carry the look keep their textures (the largest few by surface, lit
        # windows, leaf cards); the small rest becomes one vertex-coloured material, small lights another.
        def surface(g):
            t = np.concatenate(g["pos"]).reshape(-1, 3, 3)
            return float(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2)
        area = {k: surface(g) for k, g in groups.items()}
        total = sum(area.values()) or 1.0
        keep = set(sorted((k for k in groups if area[k] >= KEEP_SHARE * total), key=lambda k: -area[k])[:KEEP_MAX])
        keep |= {k for k in groups if k.startswith(("lt:window:", "lt:leafcard"))}
        flat = {}
        for k in sorted(groups):
            if k in keep:
                continue
            g = groups.pop(k)
            sp = g["spec"]
            col = np.concatenate([c if c is not None else np.ones((len(q), 3)) for c, q in zip(g["col"], g["pos"])])
            em = None
            if sp["emissive"] is not None:
                em = np.array(sp["emissive"][:3]) * sp["strength"] * (tex_mean(sp["etex"]) if sp["etex"] else 1.0)
            if em is not None and float(em @ np.array(LUMA)) > 0.25:
                key, c = "lt:lodglow", np.clip(np.tile(em / GLOW, (len(col), 1)), 0, 1)
            elif sp["alpha"] == "BLEND" and sp["color"][3] < 0.5:
                continue                              # a little clear glass
            else:
                key = "lt:lodflat:2s" if sp["double"] else "lt:lodflat"
                c = np.clip(np.array(sp["color"][:3]) * (tex_mean(sp["albedo"]) if sp["albedo"] else 1.0) * col, 0, 1)
            f = flat.setdefault(key, {"spec": flat_spec(key), "mode": "flat", "pos": [], "nrm": [], "uv": [None], "col": []})
            f["pos"] += g["pos"]
            f["nrm"] += g["nrm"]
            f["col"].append(c)
        groups.update(flat)

        allp = yup(np.concatenate([p for g in groups.values() for p in g["pos"]]))
        pmin, pmax = allp.min(0), allp.max(0)
        centre = (pmin + pmax) / 2
        scale = float(max((pmax - pmin).max() / 2, 1e-3))
        glb = lb.GLB()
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
                uvt = np.stack([uvt[:, 0], -uvt[:, 1]], axis=1)
                _, pid = np.unique(pq, axis=0, return_inverse=True)
                uvt = lb.shift_islands(uvt, pid.reshape(-1))
                if np.abs(uvt).max() * lb.UV_Q < 32700:
                    uvq = np.round(uvt * lb.UV_Q).astype(np.int16)
                    uvscale = 1.0 / lb.UV_Q
                    cols.append(uvq.astype(np.int32))
                else:
                    uvq = uvt.astype(np.float32)
                    cols.append(np.round(uvt * lb.UV_Q).astype(np.int32))
            cq = None
            if g["col"][0] is not None:
                cq = (np.concatenate(g["col"]) * 255 + 0.5).astype(np.uint8)
                cols.append(cq.astype(np.int32))
            key = np.concatenate(cols, axis=1)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            inv = inv.reshape(-1)
            order = np.argsort(first, kind="stable")
            rank = np.empty_like(order)
            rank[order] = np.arange(len(order))
            idx = rank[inv].reshape(-1, 3)
            good = (idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2])
            idx = idx[good].ravel()
            if not len(idx):
                continue
            first = first[order]
            matid = glb.material(sp, uvscale)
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
                prims.append({"attributes": attrs, "indices": glb.acc(v, 5123, len(local), "SCALAR"), "material": matid})
                tris += len(t)
                verts += nv
        path = os.path.join(OUT, name + ".lod.glb")
        glb.save(path, name, prims, [float(c) for c in centre], scale)
        mode = next((l.get("kind") for l in info.get("lod_pick", []) if l.get("level") == 2), None)
        return {"file": name + ".lod.glb", "tris": int(tris), "verts": int(verts), "draws": len(prims),
                "bytes": os.path.getsize(path), "source": mode or "lod2"}

    only = set(opt(argv, "--only", "").split(",")) - {""}
    cat_path = os.path.join(OUT, "lod.json")
    entries = {}
    if os.path.exists(cat_path):
        with open(cat_path) as f:
            entries = json.load(f)
    with open(os.path.join(OUT, "catalog.json")) as f:
        full = json.load(f)
    for name, asset, _variant, _ov in JOBS:
        if only and name not in only:
            continue
        if name not in full:
            continue
        e = convert(name, asset)
        if e is None:
            print(f"LOD {name}: no level built yet (run --levels)")
            continue
        # a level that saves little is not worth a second download and a swap
        if e["tris"] > 0.3 * full[name]["tris"]:
            os.remove(os.path.join(OUT, name + ".lod.glb"))
            entries.pop(name, None)
            print(f"LOD {name}: {e['tris']} of {full[name]['tris']} tris, not kept")
            continue
        entries[name] = e
        print(f"LOD {name}: {full[name]['tris']} -> {e['tris']} tris ({100 * e['tris'] / full[name]['tris']:.0f} %), "
              f"{e['bytes'] // 1024} KB, {e['draws']} draws, {e['source']}")
    with open(cat_path, "w") as f:
        json.dump(entries, f, indent=1)
    print(f"LOD: {len(entries)} models, {sum(e['tris'] for e in entries.values())} tris, "
          f"{sum(e['bytes'] for e in entries.values()) / 1e6:.1f} MB")


if __name__ == "__main__":
    argv = args_after_dashes()
    if "--levels" in argv:
        run_levels(argv)
    else:
        convert_all(argv)
