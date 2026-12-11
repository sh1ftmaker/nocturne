"""Build the tileable texture library for docs/materials/AUTHORING.md.

    <venv>/bin/python tools/tex/build.py [STEM ...] [--check DIR] [--jobs N]

Writes web/assets/tex/<stem>_a.webp (albedo) and <stem>_n.webp (normal xy + roughness in blue),
web/assets/tex/manifest.json, and the contact sheets docs/materials/textures.jpg (albedo, 3x3 tiled) and
docs/materials/textures_lit.jpg (tinted, lit preview from the normal + roughness).

"sets" are the slots the runtime asks for: paintings from tools/tex/src/ (made by tools/tex/gen_sources.py from
tools/tex/prompts.json), light-flattened and made seamless here. "extras" are fully procedural, deterministic
sets for the coursed families the runtime draws in the shader (not loaded by it today; same file layout).
--check DIR also writes 4x4 tiled sheets of every albedo and lit preview to DIR for seam inspection.

Albedo: sRGB, near-neutral, mean 50 % grey, to be multiplied by the land palette. Normal: tangent space,
OpenGL (+Y up), x and y in R and G, ROUGHNESS in B (z is rebuilt from x and y by the shader).
"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from texlib import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "web", "assets", "tex")
SRC = os.path.join(HERE, "src")
SS = 2  # supersampling factor for the procedural sets

_cache = {}
JOINTED = {"cobble.codex.png": 0.06, "rubble.codex.png": 0.06, "flagstone.codex.png": 0.06}


def src(name, S):
    """A generated source painting, light-flattened and made seamless, S x S x 3."""
    key = (name, S)
    if key not in _cache:
        a = load_square(os.path.join(SRC, name), 0)
        a = flatten_light(a, a.shape[0] / 3)
        _cache[key], per = make_seamless(a, S, JOINTED.get(name, 0.0), fade_y=name.startswith("woodgrain"))
        _cache[name, "period"] = per
    return _cache[key]


def src_lum(name, S):
    """Zero-centred luminance detail of a source (about -0.5..0.5)."""
    l = lum_of(src(name, S))
    return l - l.mean()


def brush(S):
    return 0.3 * src_lum("painterly.agy.jpg", S)


def painted_face(ids, X, Y, T, tex, seed, tex_m=2.0, swap=False):
    """Give each block its own patch of a painted source so no two faces match."""
    ox = hashf(ids, seed) * tex_m
    oy = hashf(ids, seed + 7) * tex_m
    return sample(tex, Y, X, tex_m, oy, ox) if swap else sample(tex, X, Y, tex_m, ox, oy)


# ------------------------------------------------------------------ procedural families
def ashlar(S, T):
    X, Y = grid(S, T)
    Xw, Yw = warp(X, Y, T, 11, 0.004)
    ch, bl = T / 8, T / 4
    rng = np.random.default_rng(5)
    jit = rng.uniform(-0.05, 0.05, (8, 4))
    c = courses(Xw, Yw, T, [ch] * 8, lambda k: (k % 2) * bl / 2 + np.arange(4) * bl + jit[k])
    d = c["d"] + 0.002 * fbm(S, 12, 1.5, 8, 80)
    stone = src_lum("plaster.codex.png", S)
    face = painted_face(c["id"], X, Y, T, stone, 3) * 1.3 + 0.5 * brush(S)
    hv = hashf(c["id"], 1)
    j = 0.004
    body = smooth(j, j + 0.014, d)
    h = body * (0.72 + 0.2 * hv) + 0.25 * face * body + 0.03 * fbm(S, 13, 1.0, 20, 200) * body
    alb = (0.62 + 0.16 * (hv - 0.5) + 0.55 * face) * (0.5 + 0.5 * smooth(0.001, j + 0.006, d))
    alb += 0.06 * np.exp(-((d - j - 0.012) / 0.007) ** 2)
    rough = 0.9 - 0.2 * body + 0.1 * face
    return alb, h, rough


def brick(S, T):
    X, Y = grid(S, T)
    Xw, Yw = warp(X, Y, T, 21, 0.004)
    n, ch = 24, T / 24
    bl = T / 8
    rng = np.random.default_rng(6)
    jit = rng.uniform(-0.008, 0.008, (n, 8))
    c = courses(Xw, Yw, T, [ch] * n, lambda k: (k % 2) * bl / 2 + np.arange(8) * bl + jit[k])
    d = c["d"] + 0.002 * fbm(S, 22, 1.5, 10, 120)
    stone = src_lum("plaster.codex.png", S)
    face = painted_face(c["id"], X, Y, T, stone, 4) + 0.5 * brush(S)
    hv = hashf(c["id"], 2)
    j = 0.005
    body = smooth(j, j + 0.009, d)
    h = body * (0.7 + 0.25 * hv) + 0.2 * face * body + 0.04 * fbm(S, 23, 0.5, 30, 300) * body
    alb = (0.56 + 0.26 * (hv - 0.5) + 0.5 * face) * (0.5 + 0.5 * smooth(0.0, j + 0.006, d))
    alb += 0.2 * (1 - body) * (0.5 + 0.2 * fbm(S, 24, 1.0, 20, 200))  # pale mortar
    alb += 0.05 * np.exp(-((d - j - 0.007) / 0.004) ** 2)
    rough = 0.92 - 0.12 * body
    return alb, h, rough


def _wood(S):
    return src_lum("woodgrain.codex.png", S)


def timber_planks(S, T):
    """Vertical wall boards, 0.2 m wide."""
    X, Y = grid(S, T)
    Xw, Yw = warp(X, Y, T, 31, 0.004)
    n = 10
    rng = np.random.default_rng(7)
    ends = rng.uniform(0, T, n)
    c = courses(Yw, Xw, T, [T / n] * n, lambda k: [ends[k]])  # transposed: rows are boards
    d = c["d"] + 0.0015 * fbm(S, 32, 1.5, 10, 120)
    grain = painted_face(c["id"], Xw, Yw, T, _wood(S), 5, 1.0)
    hv = hashf(c["id"], 3)
    j = 0.004
    body = smooth(j, j + 0.008, d)
    h = body * (0.7 + 0.25 * hv) + 0.5 * grain * body
    alb = (0.5 + 0.2 * (hv - 0.5) + 1.1 * grain + 0.3 * brush(S)) * (0.35 + 0.65 * smooth(0, j + 0.006, d))
    alb += 0.05 * np.exp(-((d - j - 0.006) / 0.004) ** 2)
    return alb, h, 0.8 - 0.1 * body + 0.2 * grain


def boardwalk(S, T):
    """Horizontal deck planks, 0.143 m wide, open gaps, nail heads at the butt joints."""
    X, Y = grid(S, T)
    Xw, Yw = warp(X, Y, T, 41, 0.005)
    n = 12
    rng = np.random.default_rng(8)
    ends = []
    for _ in range(n):
        e = rng.uniform(0, T)
        ends.append([e, e + rng.uniform(0.6, T - 0.6)] if rng.random() < 0.4 else [e])
    c = courses(Xw, Yw, T, [T / n] * n, lambda k: ends[k])
    d = np.minimum(c["dy"], c["dx"] * 2.0) + 0.002 * fbm(S, 42, 1.5, 10, 120)
    grain = painted_face(c["id"], Xw, Yw, T, _wood(S), 6, 1.0, swap=True)
    hv = hashf(c["id"], 4)
    j = 0.007
    body = smooth(j, j + 0.01, d)
    # nails: 0.035 m in from each plank end, two per end
    ex = np.minimum(c["u"], 1 - c["u"]) * c["bw"]
    ny = np.minimum(np.abs(c["v"] - 0.25), np.abs(c["v"] - 0.75)) * c["bh"]
    nail = 1 - smooth(0.005, 0.009, np.hypot(ex - 0.035, ny))
    wear = 0.5 + 0.5 * np.clip(fbm(S, 43, 2.5, 1, 12) * 0.6, -1, 1)
    h = body * (0.68 + 0.25 * hv) + 0.55 * grain * body - 0.12 * nail
    alb = (0.52 + 0.22 * (hv - 0.5) + 1.2 * grain + 0.12 * (wear - 0.5) + 0.3 * brush(S))
    alb *= (0.25 + 0.75 * smooth(0, j + 0.008, d))
    alb = alb * (1 - 0.6 * nail) + 0.05 * np.exp(-((d - j - 0.008) / 0.005) ** 2)
    return alb, h, 0.85 - 0.15 * body + 0.2 * grain - 0.3 * nail


def half_timber(S, T):
    """Dark timber frame (posts and rails every bay, a brace in alternate panels) with plaster infill."""
    X, Y = grid(S, T)
    Xw, Yw = warp(X, Y, T, 51, 0.006)
    B, hw = T / 2, 0.075
    px = np.abs((Xw + B / 2) % B - B / 2)          # distance to the nearest post axis
    py = np.abs((Yw + B / 2) % B - B / 2)
    panel = (np.floor(Xw / B).astype(int) % 2) * 2 + (np.floor(Yw / B).astype(int) % 2)
    fx, fy = Xw % B, Yw % B
    br = np.full(X.shape, 9.0, np.float32)
    br = np.where(panel == 0, np.abs(fx + fy - B) / np.sqrt(2), br)
    br = np.where(panel == 3, np.abs(fx - fy) / np.sqrt(2), br)
    rough_edge = 0.004 * fbm(S, 52, 1.5, 6, 80)
    sd = np.minimum(np.minimum(px, py), br * 1.15) - hw + rough_edge   # < 0 inside a beam
    beam = 1 - smooth(-0.004, 0.004, sd)
    which = np.argmin(np.stack([px, py, br * 1.15]), 0)
    wood = _wood(S)
    gv = sample(wood, Xw, Yw, 1.2)
    gh = sample(wood, Yw, Xw, 1.2, 0.37, 0.11)
    grain = np.where(which == 1, gh, gv)
    plaster = src_lum("plaster.codex.png", S) * 1.4 + 0.4 * brush(S)
    inner = smooth(0.0, 0.02, -sd)
    h = beam * (0.7 + 0.25 * inner + 0.5 * grain) + (1 - beam) * (0.25 + 0.5 * plaster)
    occ = 0.6 + 0.4 * smooth(0.0, 0.035, sd)      # plaster darkens where it meets the frame
    alb = beam * (0.26 + 0.8 * grain + 0.04 * inner) + (1 - beam) * (0.76 + 0.6 * plaster) * occ
    return alb, h, beam * 0.75 + (1 - beam) * 0.92


def shingles(S, T):
    """Scalloped (fish-scale) shingles, 0.28 m wide, 0.28 m exposure, half-bond."""
    X, Y = grid(S, T)
    Xw, Yw = warp(X, Y, T, 71, 0.004)
    w = hgt = T / 6
    R = w / 2 * 0.97
    cy = hgt - R

    def cell(row):
        off = (row % 2) * w / 2
        col = np.floor((Xw - off) / w)
        xl = Xw - off - col * w - w / 2
        return col.astype(np.int64) % 6, xl

    r = np.floor(Yw / hgt).astype(np.int64)
    yl = Yw - r * hgt
    col, xl = cell(r)
    dist = np.hypot(xl, yl - cy)
    inside = (yl <= cy) | (dist <= R)
    col2, xl2 = cell(r + 1)
    ids = np.where(inside, (r % 6) * 100 + col, ((r + 1) % 6) * 100 + col2)
    d_in = np.where(yl <= cy, w / 2 - np.abs(xl), R - dist)
    d_out = dist - R
    ramp = np.where(inside, yl / hgt, (yl - hgt) / hgt)       # -0.5..1 down the tile
    hv = hashf(ids, 6)
    face = 0.6 * painted_face(ids, X, Y, T, src_lum("plaster.codex.png", S), 9) + 0.6 * painted_face(ids, Xw, Yw, T, _wood(S), 19, 1.2) + 0.5 * brush(S)
    edge = np.where(inside, smooth(0.0, 0.006, d_in), 1.0)
    h = (0.4 + 0.42 * ramp + 0.1 * (hv - 0.5) + 0.15 * face) * (0.85 + 0.15 * edge)
    under = np.where(inside, 1.0, 0.5 + 0.5 * smooth(0.0, 0.035, d_out))
    alb = (0.56 + 0.22 * (hv - 0.5) + 0.55 * face) * under * (0.75 + 0.25 * edge)
    alb += np.where(inside, 0.07 * np.exp(-((d_in - 0.012) / 0.007) ** 2) * (yl > cy), 0)
    return alb, h, 0.6 + 0.2 * face


def rooftile(S, T):
    """Clay pan tiles: rounded ribs 0.30 m apart running down the slope, tiles 0.375 m long, odd pale and
    dark tiles."""
    X, Y = grid(S, T)
    Xw, Yw = warp(X, Y, T, 75, 0.004)
    w, L = T / 5, T / 4
    c = courses(Xw, Yw, T, [L] * 4, lambda k: np.arange(5) * w)
    hv = hashf(c["id"], 16)
    odd = np.where(hv > 0.88, 0.05, np.where(hv < 0.12, -0.05, 0.0))
    rib = np.cos((c["u"] - 0.5) * np.pi) ** 0.8                   # 1 on the crown, 0 in the gutter
    vb = c["v"] * c["bh"] + 0.006 * (hashf(c["id"], 17) - 0.5)
    ramp = np.clip(vb / c["bh"], 0, 1)
    face = painted_face(c["id"], X, Y, T, src_lum("plaster.codex.png", S), 18) + 0.5 * brush(S)
    h = 0.12 + 0.55 * rib + 0.2 * ramp + 0.06 * (hv - 0.5) + 0.12 * face
    under = 0.6 + 0.4 * smooth(0.0, 0.03, vb)
    alb = (0.52 + 0.08 * (hv - 0.5) + odd + 0.5 * face) * under * (0.35 + 0.65 * smooth(0.0, 0.5, rib))
    alb += 0.06 * smooth(0.88, 1.0, ramp) * rib
    return alb, h, 0.7 + 0.2 * face


def slate(S, T):
    """Rectangular roof slates: 0.4 m wide, 0.2 m exposure, half-bond, chipped lower edges."""
    X, Y = grid(S, T)
    Xw, Yw = warp(X, Y, T, 81, 0.003)
    n, bl = 8, T / 6
    rng = np.random.default_rng(10)
    jit = rng.uniform(-0.02, 0.02, (n, 6))
    c = courses(Xw, Yw, T, [T / n] * n, lambda k: (k % 2) * bl / 2 + np.arange(6) * bl + jit[k])
    hv = hashf(c["id"], 7)
    chip = 0.006 * fbm(S, 82, 1.8, 6, 60) + 0.01 * (hv - 0.5)
    vb = c["v"] * c["bh"] + chip
    cleft = painted_face(c["id"], X, Y, T, src_lum("rock_strata.codex.png", S), 10, 4.0) * 0.8 + 0.5 * brush(S)
    side = smooth(0.0015, 0.005, c["dx"])
    ramp = np.clip(vb / c["bh"], 0, 1)
    h = (0.35 + 0.4 * ramp + 0.1 * (hv - 0.5) + 0.25 * cleft) * side
    under = smooth(0.0, 0.03, vb)
    alb = (0.5 + 0.2 * (hv - 0.5) + 0.7 * cleft) * (0.5 + 0.5 * under) * (0.45 + 0.55 * side)
    alb += 0.07 * smooth(0.86, 1.0, ramp)
    return alb, h, 0.55 + 0.3 * cleft


def marble_checker(S, T):
    """Marble paving, 0.5 m squares in two tones, each square cut from a different part of the veined slab."""
    X, Y = grid(S, T)
    n = 4
    c = courses(X, Y, T, [T / n] * n, lambda k: np.arange(n) * T / n)
    col = (c["id"] % 1000) % n
    dark = ((col + c["row"]) % 2).astype(np.float32)
    m = lum_of(src("marble.codex.png", S))
    m = m - m.mean()
    ox, oy = hashf(c["id"], 8) * 2.0, hashf(c["id"], 9) * 2.0
    flip = hashf(c["id"], 10) > 0.5
    vein = np.where(flip, sample(m, Y, X, 2.0, ox, oy), sample(m, X, Y, 2.0, ox, oy))
    j = smooth(0.0012, 0.004, c["d"])
    alb = (0.86 - 0.5 * dark + (1.0 - 0.35 * dark) * vein * 1.1 + 0.15 * brush(S)) * (0.55 + 0.45 * j)
    h = j * (0.8 + 0.15 * vein)
    return alb, h, 0.22 + 0.5 * (1 - j) - 0.2 * vein


def velvet(S, T):
    """Carpet / velvet pile: soft brushed patches, fine fibre speckle, no pattern."""
    pile = fbm(S, 101, 2.0, 5, 40, ax=1.0, ay=2.5)
    fine = fbm(S, 102, 0.6, 60, S // 3)
    alb = 0.5 + 0.03 * pile + 0.035 * fine + 0.25 * brush(S)
    h = 0.5 + 0.12 * pile + 0.18 * fine
    return alb, h, 0.95 - 0.05 * pile


def gilt(S, T):
    """Gilded / brushed gold: soft hand-burnished streaks over a faintly hammered ground."""
    streak = fbm(S, 111, 1.6, 1, S // 3, ax=14.0, ay=1.0)       # long vertical streaks
    hammer = fbm(S, 112, 3.2, 6, 26)
    wear = fbm(S, 113, 2.0, 4, 20)
    alb = 0.74 + 0.04 * streak + 0.02 * hammer + 0.02 * wear + 0.3 * brush(S)
    h = 0.5 + 0.1 * streak + 0.2 * hammer
    rough = 0.32 + 0.07 * streak + 0.07 * wear
    return alb, h, rough


def wrought_iron(S, T):
    """Forged iron: hammered facets, pitting, darker scale in the hollows."""
    X, Y = grid(S, T)
    rng = np.random.default_rng(12)
    pts = relax(rng.random((150, 2)) * T, T, 1, 3)
    v = voronoi(*warp(X, Y, T, 121, 0.01), T, pts)
    dimple = np.clip(v["r"] / 0.06, 0, 1) ** 2                     # hammer marks: shallow bowls
    hv = hashf(v["id"], 11)
    pit = smooth(1.6, 2.4, fbm(S, 122, 0.8, 30, 160))
    h = 0.45 + 0.3 * dimple + 0.15 * (hv - 0.5) - 0.3 * pit + 0.05 * fbm(S, 123, 1.0, 20, 200)
    h = blur(h, S / 400)
    alb = 0.33 + 0.1 * (dimple - 0.5) + 0.05 * (hv - 0.5) - 0.1 * pit + 0.3 * brush(S)
    return alb, h, 0.55 + 0.25 * pit - 0.1 * dimple


def canvas(S, T):
    """Tent canvas: light/dark stripes 0.30 m wide (value only: tint each with the land's two colours),
    plain weave, soft sag creases."""
    X, Y = grid(S, T)
    Xw, _ = warp(X, Y, T, 131, 0.004)
    ph = (Xw / (T / 2)) % 1.0
    edge = np.minimum(np.abs(ph - 0.5), np.minimum(ph, 1 - ph)) * (T / 2)     # metres to the stripe edge
    stripe = np.where(ph < 0.5, smooth(0, 0.004, edge) * 0.5 + 0.5, 0.5 - 0.5 * smooth(0, 0.004, edge))
    k = S // 4 * 2                                                        # threads per tile (even, integer)
    weave = np.sin(X / T * np.pi * k) * np.sin(Y / T * np.pi * k)
    crease = fbm(S, 132, 2.8, 1, 10, ax=4.0, ay=1.0)
    alb = 0.36 + 0.46 * stripe + 0.02 * weave + 0.04 * crease + 0.25 * brush(S)
    h = 0.5 + 0.12 * weave + 0.22 * crease
    return alb, h, 0.9 + 0.0 * alb


def asphalt(S, T):
    """Asphalt / tarmac: fine aggregate, pale chips, broad smooth patches that read wet under lamps."""
    agg = fbm(S, 141, 0.4, 40, S // 3)
    chips = smooth(1.5, 2.3, fbm(S, 142, 0.6, 25, 110))
    patch = fbm(S, 143, 2.2, 3, 12)
    worn = smooth(-0.2, 0.9, patch)
    alb = 0.3 + 0.05 * agg + 0.16 * chips + 0.02 * patch + 0.22 * brush(S)
    h = 0.5 + 0.2 * agg * (0.5 + 0.5 * worn) + 0.25 * chips + 0.1 * patch
    rough = 0.42 + 0.4 * worn + 0.06 * agg
    return alb, h, rough


# ------------------------------------------------------------------ generated families
# ------------------------------------------------------------------ generated sets
def generated(name, contrast=1.0, keep=0.2, rough=(0.85, -0.25), low=40):
    """rough = (base, slope): roughness = base + slope * (height - 0.5), so joints end up rougher than faces."""
    def f(S, T):
        rgb = src(name, S)
        lum = lum_of(rgb)
        rgb = desat(rgb, keep)
        rgb = (rgb - lum.mean()) * contrast + lum.mean()
        hgt = height_from_lum(lum, S * low / 1024)
        return rgb, hgt, rough[0] + rough[1] * (hgt - 0.5)
    f.src = name
    return f


def painterly(S, T):
    """World-space brush overlay: neutral, mean exactly 50 % grey, low contrast."""
    l = src_lum("painterly.agy.jpg", S)
    l = l / l.std() * 0.065
    return 0.5 + np.clip(l, -0.2, 0.2), None, None


painterly.src = "painterly.agy.jpg"

# stem: (function, tile metres, resolution px, relief metres, note)
SETS = {
    "cobble":      (generated("cobble.codex.png", 1.1, rough=(0.72, -0.3)), 1.6, 1024, 0.018, "setts about 0.11 m in rows, dark joints"),
    "flagstone":   (generated("flagstone.codex.png", 1.1, rough=(0.7, -0.25)), 3.0, 512, 0.014, "irregular flags 0.5-0.9 m"),
    "rubble":      (generated("rubble.codex.png", 1.1), 2.0, 512, 0.045, "fieldstones 0.2-0.45 m, recessed mortar"),
    "rock_strata": (generated("rock_strata.codex.png", 1.15), 4.0, 1024, 0.12, "horizontal ledges 0.3-0.6 m, strata along U"),
    "rock_facet":  (generated("rock_facet.codex.png", 1.1), 4.0, 512, 0.10, "angular crag facets 0.5-1.5 m"),
    "moss":        (generated("moss.codex.png", 1.15, keep=0.3, rough=(0.92, -0.1)), 1.5, 512, 0.03, "leaf and moss clumps, leaves 5-10 cm"),
    "plaster":     (generated("plaster.codex.png", 1.4, rough=(0.9, -0.1), low=60), 2.0, 512, 0.005, "trowel marks, no joints"),
    "marble":      (generated("marble.codex.png", 1.15, rough=(0.22, -0.15), low=80), 2.0, 512, 0.001, "flowing diagonal veins, no joints"),
    "woodgrain":   (generated("woodgrain.codex.png", 1.2, rough=(0.75, -0.2), low=30), 1.0, 512, 0.004, "straight grain along V, a few knots, no gaps"),
    "gravel":      (generated("gravel.agy.jpg", 1.4, rough=(0.92, 0.0), low=24), 1.5, 512, 0.006, "sand with fine pebbles"),
    "painterly":   (painterly, 6.0, 512, 0.0, "broad soft brush strokes, mean 50 % grey; albedo only"),
}
EXTRAS = {
    "ashlar":         (ashlar, 2.4, 512, 0.015, "8 courses of 0.30 m, blocks 0.60 m, running bond"),
    "brick":          (brick, 1.76, 512, 0.008, "24 courses of 0.0733 m, bricks 0.22 m, running bond"),
    "planks":         (timber_planks, 1.8, 512, 0.008, "vertical boards 0.18 m wide"),
    "halftimber":     (half_timber, 2.4, 512, 0.025, "0.15 m frame, 1.2 m bays, braces in alternate panels, plaster infill"),
    "shingles":       (shingles, 1.68, 512, 0.02, "scalloped, 0.28 m wide, 0.28 m exposed; V runs down the slope"),
    "rooftile":       (rooftile, 1.5, 512, 0.04, "pan tiles 0.30 m wide, 0.375 m long; V runs down the slope"),
    "slate":          (slate, 1.8, 512, 0.01, "slates 0.30 m wide, 0.225 m exposed; V runs down the slope"),
    "marble_checker": (marble_checker, 2.0, 512, 0.002, "0.5 m squares in two tones"),
    "boardwalk":      (boardwalk, 1.92, 512, 0.012, "planks 0.16 m wide along U, open gaps, nails"),
    "velvet":         (velvet, 1.0, 512, 0.002, "carpet / velvet pile, patternless"),
    "gilt":           (gilt, 1.0, 512, 0.001, "burnished gold leaf, streaks along V"),
    "iron":           (wrought_iron, 1.0, 512, 0.003, "hammered, pitted wrought iron"),
    "canvas":         (canvas, 1.2, 512, 0.004, "stripes 0.30 m light / 0.30 m dark across U"),
    "asphalt":        (asphalt, 2.0, 512, 0.004, "fine aggregate; low-roughness worn patches"),
}
ALL = {**SETS, **EXTRAS}
METAL = {"gilt", "iron"}

TINTS = {  # preview only (lit contact sheet): rough land palette colours, not shipped
    "cobble": "#a8906c", "flagstone": "#a89274", "rubble": "#8f7a63", "rock_strata": "#6a5878", "rock_facet": "#7d6c5c",
    "moss": "#4f8a3c", "plaster": "#e6d2b0", "marble": "#eee3cf", "woodgrain": "#7a644c", "gravel": "#c9a878",
    "painterly": "#b0b0b0", "ashlar": "#ece0cc", "brick": "#a8483a", "planks": "#5a4032", "halftimber": "#e6d2b0",
    "shingles": "#8b4fc8", "rooftile": "#b4553a", "slate": "#4c5a8c", "marble_checker": "#eee3cf",
    "boardwalk": "#7a644c", "velvet": "#a01c34", "gilt": "#d9a94a", "iron": "#3a3a44", "canvas": "#b0183a",
    "asphalt": "#3c3850",
}


def build(name):
    fn, T, res, relief, note = ALL[name]
    proc = name in EXTRAS
    S = res * SS if proc else res
    alb, h, rough = fn(S, T)
    if alb.ndim == 2:  # a breath of warm/cool drift so the neutral base is not dead grey
        drift = (0.005 * fbm(S, 999, 2.5, 1, 8)) if name != "painterly" else 0.0
        alb = np.stack([alb * (1.012 + drift), alb, alb * (0.988 - drift)], 2)
    alb = alb * (0.5 / lum_of(alb).mean())                    # mean 50 % grey, ratios kept
    hi = np.maximum(alb - 0.85, 0)
    alb = np.clip(alb - hi + 0.13 * np.tanh(hi / 0.13), 0.02, 0.98)  # soft shoulder instead of clipping
    alb = alb * (0.5 / lum_of(alb).mean())
    files, nr = {}, None
    if proc:
        alb = down(alb, SS)
    p = os.path.join(OUT, f"{name}_a.webp")
    Image.fromarray(to_u8(alb)).save(p, "WEBP", quality=82, method=6)
    files["a"] = os.path.basename(p)
    nbytes = os.path.getsize(p)
    if h is not None:
        h = np.clip(h, 0, 1).astype(np.float32)
        nrm = normal_from_height(blur(h, 0.7), T, relief)
        rough = np.clip(rough * np.ones_like(h), 0.04, 1)
        if proc:
            nrm, rough = down(nrm, SS), down(rough, SS)
        nr = np.dstack([nrm[..., :2], rough])
        p = os.path.join(OUT, f"{name}_n.webp")
        try:
            Image.fromarray(to_u8(nr)).save(p, "WEBP", quality=86, method=6, use_sharp_yuv=True)
        except TypeError:
            Image.fromarray(to_u8(nr)).save(p, "WEBP", quality=86, method=6)
        files["n"] = os.path.basename(p)
        nbytes += os.path.getsize(p)
    saved = np.asarray(Image.open(os.path.join(OUT, files["a"])).convert("RGB"), np.float32) / 255
    mean_lin = float(lum_of(srgb_to_linear(saved)).mean())
    sx, sy = seam_score(saved)
    entry = {"a": files["a"], "n": files.get("n"), "r": None, "nr_packed": "n" in files, "tile_m": T,
             "mean": round(mean_lin, 4), "px": res, "bytes": nbytes,
             "source": "procedural" if proc else "generated", "relief_m": relief, "note": note}
    if not proc:
        entry["painting"] = "tools/tex/src/" + fn.src
    if name in METAL:
        entry["metal"] = True
    msg = (f"{name:15s} {entry['source']:10s} {T:g} m  {res}px  seam {sx:.2f}/{sy:.2f}  {nbytes / 1024:.0f} KiB  "
           f"mean_lin {mean_lin:.3f}" + (f"  period {_cache.get((fn.src, 'period'))}" if not proc else ""))
    pv = lambda a: None if a is None else (down(a, a.shape[0] // 512) if a.shape[0] > 512 else a)
    return name, entry, pv(saved), pv(nr), msg


def lit(name, alb, nr):
    """Preview: albedo x palette colour, a warm key from the upper left plus fill, highlight from roughness."""
    t = TINTS.get(name, "#b0b0b0")
    tint = srgb_to_linear(np.array([int(t[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
    c = srgb_to_linear(alb) / lum_of(srgb_to_linear(alb)).mean() * tint
    if nr is None:
        return np.clip(c, 0, 1) ** (1 / 2.2)
    xy = nr[..., :2] * 2 - 1
    n = np.dstack([xy, np.sqrt(np.clip(1 - (xy ** 2).sum(2), 0, 1))])
    rough = nr[..., 2]
    L = np.array([-0.5, 0.55, 0.67]); L /= np.linalg.norm(L)
    ndl = np.clip((n * L).sum(2), 0, 1)
    Hh = L + np.array([0, 0, 1.0]); Hh /= np.linalg.norm(Hh)
    a2 = np.maximum(rough, 0.08) ** 2
    spec = np.clip((n * Hh).sum(2), 0, 1) ** (2 / a2) * (1 - rough) * 0.5
    out = c * (0.25 + 1.1 * ndl[..., None]) + spec[..., None] * (c * 4 if name in METAL else 1.0)
    return np.clip(out, 0, 1) ** (1 / 2.2)


def sheet(cells, path, cols=5, cell=510, tiles=3, quality=86):
    """cells: list of (label, HxWx3 float). Each is shown tiled tiles x tiles."""
    pad, lab = 10, 30
    rows = (len(cells) + cols - 1) // cols
    W, H = cols * (cell + pad) + pad, rows * (cell + pad + lab) + pad
    im = Image.new("RGB", (W, H), (24, 22, 30))
    dr = ImageDraw.Draw(im)
    try:
        font = ImageFont.load_default(size=19)
    except TypeError:
        font = ImageFont.load_default()
    for i, (label, a) in enumerate(cells):
        t = Image.fromarray(to_u8(a)).resize((cell // tiles, cell // tiles), Image.LANCZOS)
        x0, y0 = pad + (i % cols) * (cell + pad), pad + (i // cols) * (cell + pad + lab)
        for ty in range(tiles):
            for tx in range(tiles):
                im.paste(t, (x0 + tx * t.width, y0 + lab + ty * t.height))
        dr.text((x0 + 2, y0 + 3), label, fill=(240, 232, 215), font=font)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, quality=quality)


def main():
    args = sys.argv[1:]
    check, jobs = None, 8
    if "--check" in args:
        i = args.index("--check"); check = args[i + 1]; del args[i:i + 2]
    if "--jobs" in args:
        i = args.index("--jobs"); jobs = int(args[i + 1]); del args[i:i + 2]
    names = args or list(ALL)
    os.makedirs(OUT, exist_ok=True)
    mpath = os.path.join(OUT, "manifest.json")
    old = json.load(open(mpath)) if os.path.exists(mpath) else {}
    ent = {**old.get("sets", {}), **old.get("extras", {})}
    prev = {}
    with Pool(min(jobs, len(names))) as pool:
        for name, entry, alb, nr, msg in pool.imap_unordered(build, names):
            print(msg, flush=True)
            ent[name] = entry
            prev[name] = (alb, nr)
            if check:
                os.makedirs(check, exist_ok=True)
                sheet([(name + " albedo 4x4", alb), (name + " lit 4x4", lit(name, alb, nr))],
                      os.path.join(check, name + ".jpg"), cols=2, cell=1024, tiles=4)
    sets = {n: ent[n] for n in SETS if n in ent}
    extras = {n: ent[n] for n in EXTRAS if n in ent}
    gpu = lambda d: int(sum(e["px"] ** 2 * 4 * 4 / 3 * (2 if e["n"] else 1) for e in d.values()))
    man = {"version": 1,
           "channels": {"a": "albedo, sRGB, near-neutral, mean 50 % grey; 'mean' is its mean LINEAR luminance",
                        "n": "tangent normal x,y in R,G (OpenGL, +Y up), roughness in B; rebuild z"},
           "bytes": {"sets": sum(e["bytes"] for e in sets.values()), "extras": sum(e["bytes"] for e in extras.values())},
           "gpu_bytes_rgba8_mips": {"sets": gpu(sets), "extras": gpu(extras)},
           "sets": sets,
           "extras_note": "procedural sets for the coursed families the shader draws itself; same layout as sets, "
                          "not requested by docs/materials/AUTHORING.md, load only if wanted",
           "extras": extras}
    json.dump(man, open(mpath, "w"), indent=1)
    print(f"sets {len(sets)}: {man['bytes']['sets'] / 1e6:.2f} MB disk, {gpu(sets) / 1e6:.0f} MB GPU;  "
          f"extras {len(extras)}: {man['bytes']['extras'] / 1e6:.2f} MB disk, {gpu(extras) / 1e6:.0f} MB GPU")
    if len(names) == len(ALL):
        lab = lambda n: f"{n}  {ent[n]['tile_m']:g} m  {ent[n]['px']}px  {ent[n]['source'][:4]}"
        sheet([(lab(n), prev[n][0]) for n in ALL], os.path.join(ROOT, "docs", "materials", "textures.jpg"))
        sheet([(lab(n), lit(n, *prev[n])) for n in ALL], os.path.join(ROOT, "docs", "materials", "textures_lit.jpg"))


if __name__ == "__main__":
    main()
