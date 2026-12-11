"""Material library, Blender side. Docs: docs/materials/AUTHORING.md. Runtime: web/src/materials/.

    import nkmat
    wall = nkmat.get("ashlar", land="court", variant="dark", scale=0.6, wear=0.3)   # -> "ashlar_court_dark__s60_w30"
    nk.box(..., mat=wall)
    floor = nkmat.get("marble", land="court", pattern="radial", center=(x, y))      # rings round a plaza centre
    roof = nkmat.get("shingles", land="lagoon")                                     # the land's roof colour
    tent = nkmat.get("canvas", color="violet")                                      # cream with violet stripes

A material's NAME is all the game reads: family, land palette, variant and parameters are spelled in it and
the runtime builds the surface (courses, planks, tiles, wear, moss, puddles) in world space, in metres. The
colour registered here is only what Blender previews show. Old names (`stone_castle`, `roof_red`,
`rock_lagoon_top` ...) are mapped by the same table, web/src/materials/table.json: `canonical()`.

`consolidate()` is called by nk.export() just before the merge: names that are the same material in the game
(they differ by a tint the shader makes itself) are folded into ONE material name, with the tint kept per vertex
as a role in the alpha of the vertex colour. Fewer names = fewer draw calls. NK_MATMERGE=0 switches it off.
Imports bpy / nk only inside the functions that need them, so the table can be read from plain Python.
"""
import json
import math
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
TABLE_PATH = os.path.join(_HERE, "..", "..", "web", "src", "materials", "table.json")
_T = None


def table():
    global _T
    if _T is None:
        with open(TABLE_PATH) as f:
            _T = json.load(f)
        _T["_aliases"] = [(re.compile(rx), to) for rx, to in _T["aliases"]]
        _T["_skip"] = re.compile(_T["skip"])
    return _T


def families():
    return list(table()["families"])


def _base(name):
    return re.sub(r"[._]\d{3}$", "", name or "")


def parse(name):
    """A name in the grammar -> dict(family, land, role, tokens, params, key), or None."""
    T = table()
    head, _, par = name.partition("__")
    t = head.split("_")
    fam = T["families"].get(t[0])
    if not fam:
        return None
    spec = dict(family=t[0], land=None, role=0, tokens=[], params={})
    for tok in t[1:]:
        if tok in T["lands"] or tok in fam.get("pal", {}):
            if spec["land"]:
                return None
            spec["land"] = tok
        elif tok in fam["roles"]:
            spec["role"] = fam["roles"].index(tok) + 1
        elif tok in T["colors"] or tok in T["patterns"]:
            spec["tokens"].append(tok)
        else:
            return None
    if par:
        for p in par.split("_"):
            m = re.fullmatch(r"c([0-9a-f]{6})", p)
            if m:
                spec["params"]["c"] = m.group(1)
                continue
            m = re.fullmatch(r"(px|pz|s|w|m|t)(-?\d+)", p)
            if not m:
                return None
            spec["params"][m.group(1)] = int(m.group(2))
    pk = ["c" + v if k == "c" else f"{k}{v}" for k, v in sorted(spec["params"].items())]
    spec["key"] = "_".join([x for x in [spec["family"], spec["land"], *spec["tokens"]] if x]) + ("__" + "_".join(pk) if pk else "")
    return spec


def canonical(name, zone=None):
    """Old or new material name -> (the name the game's material has, role 0..3), or None when the library
    leaves the name alone (emissive, water, unknown). Same rules as web/src/materials/library.js specOf()."""
    T = table()
    name = _base(name)
    if T["_skip"].search(name):
        return None
    for rx, to in T["_aliases"]:
        m = rx.search(name)
        if not m:
            continue
        target = to if isinstance(to, str) else (to.get(zone) or to["*"])
        spec = parse(target.replace("$1", m.group(1) if m.groups() else ""))
        return (spec["key"], spec["role"]) if spec else None
    spec = parse(name)
    return (spec["key"], spec["role"]) if spec else None


def _hex_mul(hexstr, mul):
    h = hexstr.lstrip("#")
    return "#" + "".join(f"{max(0, min(255, round(int(h[i:i + 2], 16) * m))):02x}" for i, m in zip((0, 2, 4), mul))


def preview(name, zone=None):
    """(colour hex, roughness, metalness) to show in Blender for a library name."""
    T = table()
    spec = parse(name)
    fam = T["families"][spec["family"]]
    land = spec["land"] or zone or "hub"
    tok = next((t for t in spec["tokens"] if t in T["colors"]), None)
    rough = fam["rough"]
    if "c" in spec["params"]:
        col = "#" + spec["params"]["c"]
    elif tok and not (spec["family"] == "canvas" and "plain" not in spec["tokens"]):
        col = T["colors"][tok]
    elif "pal" in fam:
        p = fam["pal"].get(land) or fam["pal"]["park"]
        col, rough = p[{0: "A", 1: "top", 2: "base", 3: "moss"}[spec["role"]]], p["rough"]
    elif "slot" in fam:
        col = _hex_mul(T["palettes"][land if land in T["palettes"] else "hub"][fam["slot"]], fam.get("mul", [1, 1, 1]))
    else:
        col = fam.get("color", "#888888")
    if spec["role"] and "pal" not in fam:
        col = _hex_mul(col, [min(m, 2.0) ** 0.45 for m in fam["roleMul"][spec["role"] - 1]])  # ratios are linear light
    return col, rough, fam["metal"]


def get(family, land=None, variant=None, scale=None, wear=None, moss=None, wet=None, color=None, pattern=None,
        center=None):
    """Name of a library material (registered with nk for Blender previews). See docs/materials/AUTHORING.md.

    family   one of families() ("ashlar", "cobble", "rooftile", "rock" ...)
    land     "hub" "court" "hexwood" "circuit" "lagoon" "revue": pin that land's palette. None = the palette of
             the place the surface stands in (right for anything a land script builds)
    variant  a role of the family ("light" "dark" "warm", rock: "top" "base" "moss") or a named colour
             ("crimson" "violet" "teal" ...; see "colors" in table.json), or several joined by "_"
    pattern  marble: "checker" "radial" "border"; shingles: "stripe"; planks: "lap" (boards lie level);
             canvas: "plain"; metalroof: "ribs" (broad gilt ribs)
    scale    unit size in metres (block length, plank width, sett size ...); wear, moss, wet: 0..1
    color    "#rrggbb" replaces the palette colour (canvas: a NAME from "colors" = the stripe colour)
    center   (x, y) Blender coordinates of the centre of a radial marble pattern
    """
    T = table()
    if family not in T["families"]:
        raise ValueError(f"nkmat: no family {family!r}; have {', '.join(T['families'])}")
    parts = [family]
    if land:
        parts.append(land)
    for v in (variant, pattern):
        if v:
            parts.extend(str(v).split("_"))
    if color and not str(color).startswith("#"):
        parts.append(color)
        color = None
    par = []
    if color:
        par.append("c" + color.lstrip("#").lower())
    for k, v in (("m", moss), ("s", scale), ("t", wet), ("w", wear)):
        if v is not None:
            par.append(f"{k}{round(v * 100)}")
    if center is not None:  # three space: x east, z south, in decimetres
        par.append(f"px{round(center[0] * 10)}")
        par.append(f"pz{round(-center[1] * 10)}")
    name = "_".join(parts) + ("__" + "_".join(par) if par else "")
    spec = parse(name)
    if not spec:
        raise ValueError(f"nkmat: {name!r} is not a material name (unknown variant, colour or pattern?)")
    # the name keeps its role token (a different Blender material per role); consolidate() folds roles at export
    try:
        import nk
        col, rough, metal = preview(name, nk._state.get("zone"))
        nk.mat_def(name, col, rough, metal)
    except ImportError:
        pass
    return name


def consolidate(report=True):
    """Fold the static buckets of nk whose names are one material in the game into one name; the role of each
    part goes into the alpha of its vertex colours (bucket["c"]; rgb stays what a bake wrote; unbaked = plain white, which the runtime reads as "no bake" and which cannot tint a mesh the library does not own).
    Called by nk.export() before build(). Returns {old name: new name}."""
    import nk
    if os.environ.get("NK_MATMERGE", "1") == "0":
        return {}
    zone = nk._state.get("zone")
    moved = {}
    plan = []
    for key in list(nk._buckets):
        gid, mat, chunk = key
        b = nk._buckets[key]
        if not b["f"] or nk._alpha(mat) or any(w in mat for w in nk._NO_MERGE):
            continue
        hit = canonical(mat, zone)
        if not hit:
            continue
        new, role = hit
        if new == mat and not role:
            continue
        if new != mat and (nk._alpha(new) or any(w in new for w in nk._NO_MERGE)):
            continue  # build() leaves see-through and water names unmerged: folding INTO one would add a mesh per piece
        plan.append((key, new, role))
    # A fold must not cost draw calls. build() keeps a material of MERGE_TRIS triangles or fewer as ONE mesh for
    # the whole land and cuts a heavier one into 80 m blocks: two light names folded into one heavy name can
    # therefore become MORE meshes than they were (the Circuit did). Count both ways and keep the names apart
    # where folding loses.
    block = nk.MERGE_CELL * nk.MERGE_TOP
    def meshes(keys):
        tris = sum(sum(len(f) - 2 for f in nk._buckets[k]["f"]) for k in keys)
        if tris <= nk.MERGE_TRIS:
            return 1
        return len({(math.floor(nk._buckets[k]["v"][0].x / block), math.floor(nk._buckets[k]["v"][0].y / block)) for k in keys})
    static = {}
    for key, new, role in plan:
        if key[0] is None:
            static.setdefault(new, {}).setdefault(key[1], []).append(key)
    refuse = set()
    for new, by_name in static.items():
        own = [k for k in nk._buckets if k[0] is None and k[1] == new and k[1] not in by_name and nk._buckets[k]["f"]]
        before = sum(meshes(keys) for keys in by_name.values()) + (meshes(own) if own else 0)
        after = meshes([k for keys in by_name.values() for k in keys] + own)
        if after > before:
            refuse.add(new)
    if report and refuse:
        print(f"NKMAT {zone}: not folded, it would add meshes: {', '.join(sorted(refuse))}")
    for key, new, role in plan:
        gid, mat, chunk = key
        b = nk._buckets[key]
        if gid is None and new in refuse:
            continue  # keeps its own name; the runtime still gives it the same material, with its role per mesh
        if new not in nk._custom and new not in nk.PALETTE:
            col, rough, metal = preview(new, zone)
            nk.mat_def(new, col, rough, metal)
        n = len(b["v"])
        c = list(b.get("c") or [])
        c = [(q[0], q[1], q[2], 1.0 - role / 4.0) for q in c[:n]] + [(1.0, 1.0, 1.0, 1.0 - role / 4.0)] * (n - len(c))
        if new == mat:
            b["c"] = c
            continue
        t = nk._buckets.setdefault((gid, new, chunk), {"v": [], "f": [], "s": []})
        if t["v"] and not t.get("c"):
            t["c"] = [(1.0, 1.0, 1.0, 1.0)] * len(t["v"])
        off = len(t["v"])
        t["v"].extend(b["v"])
        t["f"].extend([[off + i for i in f] for f in b["f"]])
        t["s"].extend(b["s"])
        t["c"] = list(t.get("c") or []) + c
        del nk._buckets[key]
        moved[mat] = new
    if report and moved:
        print(f"NKMAT {zone}: {len(moved)} material names folded into {len(set(moved.values()))}")
    return moved


if __name__ == "__main__":
    import sys
    for n in sys.argv[1:]:
        print(n, "->", canonical(n))
