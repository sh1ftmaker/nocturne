"""asset_stageshell: Velvet Circuit concert stage: half-barrel truss roof on truss towers, deck, lighting bars
with moving heads, LED back wall, PA towers, crowd barrier, drum riser and backline.

    build(x, y, z, yaw=0.0, scale=1.0, group=None, **opts) -> dict

Placement: (x, y, z) = centre of the stage footprint (between the towers) at audience floor level.
Facing follows nk: yaw 0 means the stage opens to the south (-Y, the audience side); the opening's outward
vector is (sin yaw, -cos yaw). Opening west: yaw = -pi/2. Opening east: yaw = pi/2.
Geometry only: no colliders, walk surfaces or marks (the dict has what a land needs to add them).

Options (ranges; every member is derived from these, counts add members rather than stretching them):
    span        width between the outer faces of the towers, 14 .. 40 m              (26)
    depth       front-to-back between tower faces, 8 .. 22 m                         (14)
    height      top of the arch above the audience floor, 8 .. 20 m                  (12)
    spring      height where the arch springs from the towers, fraction of height    (0.56)
    towers      4 | 6 | 8 truss towers (pairs spread front to back)                  (4)
    ribs        arch ribs front to back, 2 .. 8                                      (round(depth / 3.5) + 1)
    bars        lighting bars under the arch, 1 .. 4                                 (2)
    fixtures    moving heads per bar, 2 .. 16                                        (8)
    palette     'magenta' | 'cyan' | 'gold' | 'violet' or a (main, accent) pair of colour names / '#hex'  ('magenta')
    deck_h      stage floor height, 0.8 .. 2.4 m                                     (1.6)
    led         LED back wall on / off                                               (True)
    led_art     'eq' (equaliser bars) | 'heart' (pixel heart over bars)              ('heart')
    pa          PA towers on / off                                                   (True)
    pa_h        PA tower height, 4 .. 10 m                                           (8)
    barrier     crowd barrier on / off                                               (True)
    barrier_gap distance of the barrier in front of the deck, 1.5 .. 5 m             (2.6)
    backline    drum riser, amps, mic stands                                         (True)
    sky_beams   searchlight anchors: 4 on the tower heads, the rest along the back wall top, 0 .. 10  (6)
    seed        fixture colours, LED pattern                                         (1)
    lod         0 full (~6k tris), 1 (~3k), 2 (~900)

Returns {"footprint": (w, d), "height", "yaw", "deck": {"outline": world xy ring, "z": world top}, "performer":
world point (deck centre), "front_edge": [a, b] world points of the deck lip, "fixtures": [{"pos", "aim" (unit
vector, world), "target" (world point it lights), "color" hex, "bar"}], "sky": [{"pos", "aim", "color"}] (searchlight
anchors on the tower heads), "led": {"pos", "yaw", "w", "h"}, "pa": [{"pos", "w", "d", "h"}], "barrier": [a, b],
"towers": [world xy], "colliders": [{"kind": "box"/"circle", ...}], "tris"}.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assetkit as ak  # noqa: E402
import nk  # noqa: E402
from mathutils import Vector as V  # noqa: E402

PI = math.pi
TRUSS = nk.mat_def("circuit_truss", "#8a86a0", 0.3, 0.9)
STEEL = nk.mat_def("circuit_steel_dark", "#4a3f5c", 0.4, 0.8)
CANOPY = nk.mat_def("circuit_stage_canopy", "#2a1840", 0.2, 0.3, "#3a1060", 0.25, 0.55)
DECK = nk.mat_def("circuit_stage_deck", "#17121f", 0.2, 0.2)
SKIRT = nk.mat_def("circuit_stage_skirt", "#0d0a12", 0.9, 0.0)
CANOPY_GLOW = nk.mat_def("circuit_tower_glow", "#ff5ac0", 0.5, 0.0, "#c0209a", 0.9, 0.5)
CAB = nk.mat_def("circuit_speaker_black", "#141018", 0.5, 0.1)
CONE = nk.mat_def("circuit_speaker_cone", "#060508", 0.8, 0.0)
LED_OFF = nk.mat_def("circuit_led_off", "#0c0814", 0.3, 0.2)
LENS = {"pink": nk.mat_def("circuit_lens_pink", "#ff9ad8", 0.2, 0.0, "#ff3ab0", 8.0),
        "cyan": nk.mat_def("circuit_lens_cyan", "#a8f6ff", 0.2, 0.0, "#30e0ff", 8.0),
        "violet": nk.mat_def("circuit_lens_violet", "#d0a8ff", 0.2, 0.0, "#9a50ff", 8.0),
        "gold": nk.mat_def("circuit_lens_gold", "#ffe0a0", 0.2, 0.0, "#ffb040", 8.0),
        "white": nk.mat_def("circuit_lens_white", "#ffffff", 0.2, 0.0, "#fff0f8", 8.0)}
LED = {"pink": nk.mat_def("circuit_led_pink", "#ff6ac8", 0.3, 0.0, "#ff2aa8", 2.4),
       "cyan": nk.mat_def("circuit_led_cyan", "#6af0ff", 0.3, 0.0, "#20d0ff", 2.0),
       "violet": nk.mat_def("circuit_led_violet", "#b080ff", 0.3, 0.0, "#7a3cff", 2.2),
       "gold": nk.mat_def("circuit_led_gold", "#ffd080", 0.3, 0.0, "#ffa030", 2.4)}
HEX = {"pink": "#ff3ab0", "cyan": "#30e0ff", "violet": "#9a50ff", "gold": "#ffb040", "white": "#fff0f8"}
PALETTES = {"magenta": ("pink", "cyan"), "cyan": ("cyan", "pink"), "gold": ("gold", "pink"), "violet": ("violet", "cyan")}


def _box_truss(kit, a, b, half, lod, mat=TRUSS, bay=1.1):
    """Square box truss between points a and b (any direction): 4 chords + zig-zag lacing on 4 faces."""
    a, b = V(a), V(b)
    t = (b - a)
    L = t.length
    t.normalize()
    up = V((0, 0, 1)) if abs(t.z) < 0.9 else V((1, 0, 0))
    u = t.cross(up).normalized()
    v = t.cross(u)
    cs = [(u * su + v * sv) * half for su, sv in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    rch = 0.05 if lod == 0 else 0.06
    for c in cs:
        kit.rod(a + c, b + c, rch, mat, sides=4 if lod == 0 else 3)
    if lod >= 2:
        return
    n = max(1, int(L / (bay if lod == 0 else bay * 2)))
    faces = range(4) if lod == 0 else (0, 2)
    for f in faces:
        c0, c1 = cs[f], cs[(f + 1) % 4]
        for i in range(n):
            p, q = a + t * (L * i / n), a + t * (L * (i + 1) / n)
            if i % 2:
                kit.rod(p + c0, q + c1, 0.025, mat, sides=3)
            else:
                kit.rod(p + c1, q + c0, 0.025, mat, sides=3)


def _tri_truss(kit, a, b, half, lod, mat=TRUSS, bay=1.4):
    """Triangular truss (lighting bars): 3 chords + lacing on the two lower faces."""
    a, b = V(a), V(b)
    t = (b - a)
    L = t.length
    t.normalize()
    u = t.cross(V((0, 0, 1))).normalized()
    cs = [V((0, 0, half)), u * half - V((0, 0, half * 0.7)), -u * half - V((0, 0, half * 0.7))]
    for c in cs:
        kit.rod(a + c, b + c, 0.04, mat, sides=3)
    if lod >= 2:
        return cs
    n = max(1, int(L / (bay if lod == 0 else bay * 2.5)))
    for f in ((0, 1), (0, 2), (1, 2)) if lod == 0 else ((1, 2),):
        for i in range(n):
            p, q = a + t * (L * i / n), a + t * (L * (i + 1) / n)
            kit.rod(p + cs[f[i % 2]], q + cs[f[(i + 1) % 2]], 0.02, mat, sides=3)
    return cs


def _arc(span_half, hs, rise, n):
    """Elliptic arch points (x, z) from left spring to right spring."""
    return [(-span_half * math.cos(PI * i / n), hs + rise * math.sin(PI * i / n)) for i in range(n + 1)]


def _speaker(kit, cx, cy, z, w, d, h, ring, lod, cones=2):
    kit.box((cx, cy, z), (w, d, h), CAB, open_bottom=True)
    if lod >= 2:
        return
    seg = 10 if lod == 0 else 6
    fy = cy - d / 2 - 0.02
    sizes = [(h * 0.34, min(w, h) * 0.3), (h * 0.78, min(w, h) * 0.15)] if cones == 2 else [(h * 0.5, min(w, h) * 0.4)]
    for zz, r in sizes:
        o = [(cx + r * math.cos(i / seg * math.tau), fy, z + zz + r * math.sin(i / seg * math.tau)) for i in range(seg)]
        ii = [(cx + r * 0.8 * math.cos(i / seg * math.tau), fy, z + zz + r * 0.8 * math.sin(i / seg * math.tau)) for i in range(seg)]
        kit.add(o + ii, [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)], ring)
        if lod == 0:   # surround
            q = [(cx + r * 1.12 * math.cos(i / seg * math.tau), fy + 0.01, z + zz + r * 1.12 * math.sin(i / seg * math.tau)) for i in range(seg)]
            kit.add(q + o, [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)], STEEL)
        kit.add(ii + [(cx, fy + 0.25, z + zz)], [[(i + 1) % seg, i, seg] for i in range(seg)], CONE)


def build(x, y, z, yaw=0.0, scale=1.0, group=None, span=26.0, depth=14.0, height=12.0, spring=0.56, towers=4,
          ribs=None, bars=2, fixtures=8, palette="magenta", deck_h=1.6, led=True, led_art="heart", pa=True, pa_h=8.0,
          barrier=True, barrier_gap=2.6, backline=True, sky_beams=6, seed=1, lod=0):
    """Place the stage shell. See the module docstring for options, ranges and the returned dict."""
    rnd = random.Random(seed)
    span, depth, height = float(span), float(depth), float(height)
    main, acc = PALETTES.get(palette, palette) if isinstance(palette, str) else palette
    neonA, neonB = ak.color(main), ak.color(acc)
    lens_cols = [c for c in (main, acc, "violet", main, "white") if c in LENS] or ["pink", "cyan"]
    kit = ak.Kit()
    tw = max(0.9, min(1.8, span * 0.055))        # tower truss width
    xh = span / 2 - tw / 2                       # tower centre x
    y0, y1 = -depth / 2 + tw / 2, depth / 2 - tw / 2
    hs = height * spring
    rise = height - hs - 0.4
    ntw = max(2, int(towers) // 2)
    tys = [y0 + (y1 - y0) * i / (ntw - 1) for i in range(ntw)]
    nrib = ribs or (round(depth / 3.5) + 1)
    nrib = max(2, min(8, nrib))
    rys = [y0 + (y1 - y0) * i / (nrib - 1) for i in range(nrib)]
    nseg = (16, 10, 6)[min(2, lod)]
    out = dict(fixtures=[], sky=[], pa=[], towers=[], colliders=[])

    # ---- towers with sleeve blocks and ballast bases
    for sx in (-1, 1):
        for ty in tys:
            cx = sx * xh
            top = hs + 1.6
            _box_truss(kit, (cx, ty, 0.3), (cx, ty, top), tw / 2, lod, bay=tw * 1.2)
            kit.box((cx, ty, 0), (tw + 0.9, tw + 0.9, 0.3), STEEL)                # base plate
            kit.box((cx, ty, hs - 0.3), (tw + 0.3, tw + 0.3, 0.9), STEEL)        # sleeve block at the spring
            kit.box((cx, ty, top), (tw + 0.4, tw + 0.4, 0.6), STEEL)             # head block
            if lod < 2:   # glow inside the truss (magenta wash up the tower)
                kit.quad((cx - tw * 0.3, ty, 0.4), (cx + tw * 0.3, ty, 0.4), (cx + tw * 0.3, ty, top - 0.2),
                         (cx - tw * 0.3, ty, top - 0.2), CANOPY_GLOW)
            if lod == 0:
                kit.box((cx, ty, 2.0), (tw + 0.2, tw + 0.2, 0.5), STEEL)         # chain hoist sleeve
            out["towers"].append((cx, ty))
            out["colliders"].append(dict(kind="circle", x=cx, y=ty, r=(tw + 0.9) / 2))
        # neon up the front tower inner chords
        kit.tube([(sx * (xh - sx * tw / 2 - sx * 0.06), y0 - tw / 2 - 0.06, 0.4),
                  (sx * (xh - sx * tw / 2 - sx * 0.06), y0 - tw / 2 - 0.06, hs - 0.3)], 0.06, neonA, sides=4)
        if lod == 0:  # outrigger braces to the back towers
            kit.rod((sx * xh, y0, hs - 1.2), (sx * xh, y1, hs - 1.2), 0.08, TRUSS, sides=4)

    # ---- arch ribs (front and back as planar trusses), purlins, canopy skin
    arc = _arc(xh, hs + 0.3, rise, nseg)
    inner = _arc(xh - 0.05, hs + 0.3 - 0.7, rise - 0.1, nseg)
    for i, ry in enumerate(rys):
        full = i in (0, nrib - 1) or lod == 0
        kit.tube([(px, ry, pz) for px, pz in arc], 0.07, TRUSS, sides=4 if lod == 0 else 3)
        if full and lod < 2:
            kit.tube([(px, ry, pz) for px, pz in inner], 0.05, TRUSS, sides=3)
            for k in range(nseg):
                p = arc[k] if k % 2 else inner[k]
                q = inner[k + 1] if k % 2 else arc[k + 1]
                kit.rod((p[0], ry, p[1]), (q[0], ry, q[1]), 0.03, TRUSS, sides=3)
    pur = range(0, nseg + 1, 2 if lod == 0 else 4)
    for k in pur:
        px, pz = arc[k]
        kit.rod((px, rys[0], pz + 0.08), (px, rys[-1], pz + 0.08), 0.05, TRUSS, sides=3)
    for k in range(nseg):                         # translucent canopy over the ribs
        (ax_, az), (bx, bz) = arc[k], arc[k + 1]
        kit.quad((ax_, rys[0] - 0.4, az + 0.15), (bx, rys[0] - 0.4, bz + 0.15), (bx, rys[-1] + 0.2, bz + 0.15),
                 (ax_, rys[-1] + 0.2, az + 0.15), CANOPY)
    # front arch neon edge + gold bulbs
    fy = rys[0] - 0.12
    kit.tube([(px, fy, pz + 0.12) for px, pz in arc], 0.08, neonA, sides=4)
    if lod < 2:
        kit.tube([(px, fy, pz) for px, pz in inner], 0.05, neonB, sides=3)
        if lod == 0:
            kit.bulbs([(px, fy - 0.1, pz + 0.3) for px, pz in arc], 0.9, r=0.09)

    # ---- deck, skirt, stairs
    dx0, dx1 = -xh + tw / 2 + 0.2, xh - tw / 2 - 0.2
    dy0, dy1 = -depth / 2 + 0.2, depth / 2 - 1.0
    kit.boxmm((dx0, dy0, 0), (dx1, dy1, deck_h), DECK)
    kit.quad((dx0 - 0.02, dy0 - 0.03, 0), (dx1 + 0.02, dy0 - 0.03, 0), (dx1 + 0.02, dy0 - 0.03, deck_h - 0.1),
             (dx0 - 0.02, dy0 - 0.03, deck_h - 0.1), SKIRT)
    kit.tube([(dx0, dy0 - 0.06, deck_h - 0.05), (dx1, dy0 - 0.06, deck_h - 0.05)], 0.045, neonB, sides=4)
    if lod == 0:
        kit.bulbs([(dx0 + 0.3, dy0 - 0.08, deck_h * 0.5), (dx1 - 0.3, dy0 - 0.08, deck_h * 0.5)], 0.8, r=0.07)
        for sx in (-1, 1):    # wedge monitors on the lip
            for k in (0.18, 0.4):
                mx = sx * (dx1 - dx0) * k
                kit.add([(mx - 0.4, dy0 + 0.3, deck_h), (mx + 0.4, dy0 + 0.3, deck_h), (mx + 0.4, dy0 + 0.9, deck_h),
                         (mx - 0.4, dy0 + 0.9, deck_h), (mx - 0.4, dy0 + 0.9, deck_h + 0.45), (mx + 0.4, dy0 + 0.9, deck_h + 0.45)],
                        [[0, 1, 5, 4], [1, 2, 5], [3, 0, 4], [2, 3, 4, 5]], CAB)
    for sx in (-1, 1):        # side stairs at the back
        n = max(3, int(deck_h / 0.2))
        for k in range(n if lod == 0 else 1):
            hh = deck_h * (k + 1) / n if lod == 0 else deck_h
            kit.box((sx * (dx1 + 0.35 + 0.3 * (n - 1 - k)) if lod == 0 else sx * (dx1 + 0.9), dy1 - 1.2, 0),
                    (0.3 if lod == 0 else 1.2, 1.6, hh), STEEL)
    out["colliders"].append(dict(kind="box", x=0.0, y=(dy0 + dy1) / 2, sx=dx1 - dx0, sy=dy1 - dy0, z1=deck_h))

    # ---- back wall + LED wall
    by = depth / 2 - 0.6
    kit.boxmm((-xh + tw / 2, by, 0), (xh - tw / 2, by + 0.4, hs), SKIRT)
    if led:
        lw, lz0, lz1 = span - 2 * tw - 3.0, deck_h + 0.6, hs - 0.6
        ly = by - 0.05
        kit.boxmm((-lw / 2 - 0.25, ly - 0.15, lz0 - 0.25), (lw / 2 + 0.25, ly, lz1 + 0.25), STEEL)
        tile = (0.75, 1.1, 1.8)[min(2, lod)]
        cols, rows = max(4, int(lw / tile)), max(3, int((lz1 - lz0) / tile))
        tw_, th_ = lw / cols, (lz1 - lz0) / rows
        hearts = set()
        if led_art == "heart" and lod < 2:
            H = ["01100110", "11111111", "11111111", "11111111", "01111110", "00111100", "00011000"]
            hc0 = cols // 2 - 4
            hr0 = (rows - len(H)) // 2
            for r, line in enumerate(H):
                for c, ch in enumerate(line):
                    if ch == "1":
                        hearts.add((hc0 + c, hr0 + len(H) - 1 - r))
        levels = [rnd.uniform(0.15, 0.95) for _ in range(cols)]
        for c in range(cols):
            for r in range(rows):
                if (c, r) in hearts:
                    m = LED["pink"]
                elif r < levels[c] * rows:
                    m = LED[(acc if acc in LED else "cyan") if r < rows * 0.5 else ("violet" if r < rows * 0.75 else main if main in LED else "pink")]
                else:
                    m = LED_OFF
                a0, a1 = -lw / 2 + c * tw_ + 0.03, -lw / 2 + (c + 1) * tw_ - 0.03
                b0, b1 = lz0 + r * th_ + 0.03, lz0 + (r + 1) * th_ - 0.03
                kit.quad((a0, ly - 0.17, b0), (a1, ly - 0.17, b0), (a1, ly - 0.17, b1), (a0, ly - 0.17, b1), m)
        out["led"] = dict(pos=(0, ly - 0.17, (lz0 + lz1) / 2), w=lw, h=lz1 - lz0)

    # ---- lighting bars + fixtures
    nb = max(1, int(bars))
    nf = max(2, int(fixtures))
    zt = hs - 0.9
    bar_ys = [y0 + 0.9 + (y1 - y0 - 1.8) * i / max(1, nb - 1) for i in range(nb)] if nb > 1 else [y0 + 1.2]
    for bi, byy in enumerate(bar_ys):
        bz = zt - 0.3 * bi
        cs = _tri_truss(kit, (-xh + tw / 2, byy, bz), (xh - tw / 2, byy, bz), 0.25, lod)
        for j in range(nf):
            fx = -xh + tw / 2 + 1.0 + (span - tw - 2.0) * (j + 0.5) / nf
            hang = V((fx, byy, bz - 0.45))
            # aim: fan across the deck; the front bar also throws some onto the crowd
            tx = fx * 0.55 + rnd.uniform(-1.5, 1.5)
            if bi == 0 and j % 3 == 1:
                tgt = V((tx * 1.3, -depth / 2 - barrier_gap - 6.0, 0.0))
            else:
                tgt = V((tx, rnd.uniform(dy0 + 1.0, dy1 - 2.0), deck_h))
            aim = (tgt - hang).normalized()
            col = lens_cols[(j + bi) % len(lens_cols)]
            # yoke + head
            kit.rod((fx, byy, bz - 0.2), (fx, byy, bz - 0.05), 0.04, STEEL, sides=3)
            if lod < 2:
                for s in (-1, 1):
                    kit.rod((fx + s * 0.22, byy, bz - 0.2), (fx + s * 0.22, byy, bz - 0.55), 0.03, STEEL, sides=3)
                kit.rod((fx - 0.22, byy, bz - 0.2), (fx + 0.22, byy, bz - 0.2), 0.03, STEEL, sides=3)
            hb = hang - aim * 0.25
            he = hang + aim * 0.3
            kit.rod(hb, he, 0.17, CAB, sides=6 if lod == 0 else 4, caps=False)
            # lens on the head's front
            t = aim
            up = V((0, 0, 1)) if abs(t.z) < 0.95 else V((1, 0, 0))
            u = t.cross(up).normalized()
            v = t.cross(u)
            sides = 6 if lod == 0 else 4
            ring = [he + (u * math.cos((k + 0.5) / sides * math.tau) + v * math.sin((k + 0.5) / sides * math.tau)) * 0.16
                    for k in range(sides)]
            kit.poly(ring[::-1], LENS[col])
            kit.poly([hb + (r - he) for r in ring], CAB)
            out["fixtures"].append(dict(pos=hang, aim=aim, target=tgt, color=HEX[col], bar=bi))
    # tower-head searchlights (sky beams)
    for sx in (-1, 1):
        for ty in (tys[0], tys[-1]):
            p = V((sx * xh, ty, hs + 2.2))
            if lod < 2:
                kit.cyl((p.x, p.y, p.z - 0.1), 0.35, 0.5, CAB, seg=6)
                kit.disc((p.x, p.y, p.z + 0.42), 0.3, LENS["white"], seg=6, normal="z+")
            aim = V((sx * 0.35, -0.25 if ty == tys[0] else 0.2, 1.0)).normalized()
            out["sky"].append(dict(pos=p + V((0, 0, 0.45)), aim=aim, color=HEX["white"]))
    out["sky"] = out["sky"][:max(0, int(sky_beams))]
    extra = max(0, int(sky_beams) - 4)
    for k in range(extra):     # coloured up-lights along the back wall top
        px = -xh * 0.6 + (2 * xh * 0.6) * (k + 0.5) / extra
        p = V((px, depth / 2 - 0.4, hs + 0.1))
        if lod < 2:
            kit.cyl((p.x, p.y, p.z - 0.1), 0.3, 0.4, CAB, seg=6)
            kit.disc((p.x, p.y, p.z + 0.32), 0.25, LENS[lens_cols[k % len(lens_cols)]], seg=6, normal="z+")
        aim = V((px * 0.04, -0.35, 1.0)).normalized()
        out["sky"].append(dict(pos=p + V((0, 0, 0.35)), aim=aim, color=HEX[lens_cols[k % len(lens_cols)]]))

    # ---- PA towers (stacked cabinets either side, outside the towers)
    if pa:
        for sx in (-1, 1):
            cx, cy = sx * (span / 2 + 1.7), -depth / 2 + 1.2
            zz = 0.0
            nc = max(2, round(pa_h / 2.7))
            stack = [(2.5, 1.7, (pa_h - 0.25) / nc, 2)] * nc
            kit.box((cx, cy, 0), (2.8, 2.1, 0.25), STEEL)
            zz = 0.25
            for k, (sw, sd, sh, cones) in enumerate(stack):
                _speaker(kit, cx, cy, zz, sw, sd, sh - 0.04, neonA if k % 2 == 0 else ak.color("violet"), lod, cones)
                zz += sh
            kit.tube([(cx - sx * 1.15, cy - 0.85, 0.3), (cx - sx * 1.15, cy - 0.85, zz)], 0.05, neonB, sides=4)
            if lod == 0:
                kit.bulbs([(cx - 1.1, cy - 0.85, zz + 0.1), (cx + 1.1, cy - 0.85, zz + 0.1)], 0.5, r=0.08)
            out["pa"].append(dict(pos=(cx, cy, 0.0), w=2.6, d=2.0, h=zz))
            out["colliders"].append(dict(kind="box", x=cx, y=cy, sx=2.6, sy=2.0, z1=zz))

    # ---- crowd barrier
    if barrier:
        by_ = -depth / 2 - barrier_gap
        bx0, bx1 = dx0 - 1.0, dx1 + 1.0
        nseg_b = max(2, int((bx1 - bx0) / 2.0))
        for k in range(nseg_b):
            a, b = bx0 + (bx1 - bx0) * k / nseg_b + 0.04, bx0 + (bx1 - bx0) * (k + 1) / nseg_b - 0.04
            kit.rod((a, by_, 1.15), (b, by_, 1.15), 0.04, "chrome", sides=4 if lod == 0 else 3)
            if lod < 2:
                kit.quad((a, by_, 0.1), (b, by_, 0.1), (b, by_, 1.1), (a, by_, 1.1), STEEL)
                for xx in (a + 0.1, b - 0.1):
                    kit.rod((xx, by_, 0.0), (xx, by_, 1.15), 0.035, "chrome", sides=3)
                    kit.rod((xx, by_ - 0.7, 0.02), (xx, by_, 0.9), 0.03, "chrome", sides=3)
                kit.add([(a, by_ - 0.8, 0.02), (b, by_ - 0.8, 0.02), (b, by_, 0.02), (a, by_, 0.02)], [[0, 1, 2, 3]], STEEL)
        kit.tube([(bx0, by_ - 0.05, 1.22), (bx1, by_ - 0.05, 1.22)], 0.03, neonA, sides=3)
        out["barrier"] = [(bx0, by_), (bx1, by_)]

    # ---- backline: drum riser, kit, amps, mic stands
    if backline and lod < 2:
        ry = dy1 - 2.6
        kit.boxmm((-2.2, ry - 1.5, deck_h), (2.2, ry + 1.5, deck_h + 0.6), DECK)
        kit.tube([(-2.2, ry - 1.55, deck_h + 0.55), (2.2, ry - 1.55, deck_h + 0.55)], 0.03, neonA, sides=3)
        dz = deck_h + 0.6
        kit.rod((0, ry - 0.2, dz + 0.4), (0, ry + 0.3, dz + 0.4), 0.4, "cloth_white", sides=10 if lod == 0 else 6, caps=True)
        for k, (tx, ty, tr) in enumerate(((-0.6, ry - 0.6, 0.22), (0.6, ry - 0.6, 0.22), (1.0, ry + 0.2, 0.28))):
            kit.cyl((tx, ty, dz + 0.55), tr, 0.3, "cloth_white", seg=8)
        for sx in (-1, 1):
            kit.rod((sx * 1.2, ry - 0.9, dz), (sx * 1.2, ry - 0.9, dz + 1.3), 0.015, "chrome", sides=3)
            kit.cyl((sx * 1.2, ry - 0.9, dz + 1.3), 0.4, 0.02, "neon_gold", seg=8)
        for sx in (-1, 1):
            for k in range(2):
                ax = sx * (4.5 + k * 1.6)
                kit.box((ax, ry + 0.4, deck_h), (1.4, 0.8, 1.6 - k * 0.4), CAB)
                kit.quad((ax - 0.6, ry - 0.01, deck_h + 0.15), (ax + 0.6, ry - 0.01, deck_h + 0.15),
                         (ax + 0.6, ry - 0.01, deck_h + 1.2 - k * 0.4), (ax - 0.6, ry - 0.01, deck_h + 1.2 - k * 0.4), STEEL)
            mx = sx * 3.0
            kit.rod((mx, dy0 + 2.0, deck_h), (mx, dy0 + 2.0, deck_h + 1.55), 0.015, "chrome", sides=3)
        kit.rod((0, dy0 + 2.0, deck_h), (0, dy0 + 2.0, deck_h + 1.6), 0.015, "chrome", sides=3)

    tris, W = kit.flush(x, y, z, yaw, scale, group)
    wp = lambda p: ak.to_world(W, p)  # noqa: E731
    wd = lambda d: ak.dir_world(W, d)  # noqa: E731
    pa_w = (span / 2 + 3.0) * 2 if pa else span
    res = {
        "footprint": (round(pa_w * scale, 2), round((depth + barrier_gap + 1.0) * scale, 2)),
        "height": round((height + 0.3) * scale, 2),
        "yaw": yaw,
        "deck": dict(outline=[wp((a, b, 0))[:2] for a, b in ((dx0, dy0), (dx1, dy0), (dx1, dy1), (dx0, dy1))],
                     z=round(z + deck_h * scale, 3)),
        "performer": wp((0, (dy0 + dy1) / 2 - 1.0, deck_h)),
        "front_edge": [wp((dx0, dy0, deck_h)), wp((dx1, dy0, deck_h))],
        "fixtures": [dict(pos=wp(f["pos"]), aim=wd(f["aim"]), target=wp(f["target"]), color=f["color"], bar=f["bar"])
                     for f in out["fixtures"]],
        "sky": [dict(pos=wp(s["pos"]), aim=wd(s["aim"]), color=s["color"]) for s in out["sky"]],
        "led": dict(pos=wp(out["led"]["pos"]), yaw=yaw, w=round(out["led"]["w"] * scale, 2),
                    h=round(out["led"]["h"] * scale, 2)) if "led" in out else None,
        "pa": [dict(pos=wp(p["pos"]), w=p["w"] * scale, d=p["d"] * scale, h=round(p["h"] * scale, 2)) for p in out["pa"]],
        "barrier": [wp((a, b, 0))[:2] for a, b in out.get("barrier", [])],
        "towers": [wp((a, b, 0))[:2] for a, b in out["towers"]],
        "colliders": [],
        "tris": tris,
    }
    for c in out["colliders"]:
        q = wp((c["x"], c["y"], 0))
        if c["kind"] == "circle":
            res["colliders"].append(dict(kind="circle", x=q[0], y=q[1], r=round(c["r"] * scale, 2)))
        else:
            res["colliders"].append(dict(kind="box", x=q[0], y=q[1], sx=round(c["sx"] * scale, 2),
                                         sy=round(c["sy"] * scale, 2), yaw=yaw, z0=z - 1.0,
                                         z1=round(z + c["z1"] * scale, 2)))
    return res


# ------------------------------------------------------------------ preview
def _beams(res, length=14.0):
    """Preview only: thin emissive cones standing in for the lighting system's beams."""
    for f in res["fixtures"] + res["sky"]:
        p, a = V(f["pos"]), V(f["aim"])
        L = length if f in res["sky"] else (V(f.get("target", p + a * length)) - p).length
        hexc = f["color"]
        sky = f in res["sky"]
        if sky:
            L = 40.0
        m = nk.mat_def(f"preview_beam_{hexc[1:]}", hexc, 0.5, 0.0, hexc, 0.9 if sky else 1.4, 0.05 if sky else 0.08)
        u = a.cross(V((0, 0, 1)) if abs(a.z) < 0.95 else V((1, 0, 0))).normalized()
        v = a.cross(u)
        r = (0.035 if sky else 0.07) * L + 0.15
        n = 8
        e = p + a * L
        vs = [tuple(p)] + [tuple(e + (u * math.cos(k / n * math.tau) + v * math.sin(k / n * math.tau)) * r) for k in range(n)]
        nk.add(vs, [[0, 1 + k, 1 + (k + 1) % n] for k in range(n)], m)


def _preview(out):
    os.makedirs(out, exist_ok=True)
    rep = []
    for lod in (0, 1, 2):
        nk.reset()
        r = build(0, 0, 0, 0.0, lod=lod)
        rep.append(f"stage default lod{lod}: {r['tris']} tris, {len(r['fixtures'])} fixtures")
    for o in (dict(span=34, depth=16, height=15, towers=6, bars=3, fixtures=10, palette="cyan"),
              dict(span=18, depth=10, height=9, bars=1, fixtures=6, palette="gold", pa_h=6)):
        nk.reset()
        r = build(0, 0, 0, 0.0, **o)
        rep.append(f"stage {o}: {r['tris']} tris")
    print("\n".join(rep))
    tiles = []
    nk.reset()
    r = build(0, 0, 0, 0.0)
    _beams(r)
    lamps = [((sx * 10, -22, 5), (1.0, 0.7, 0.4), 1500) for sx in (-1, 1)] + [((0, 0, 8), (1.0, 0.3, 0.8), 4000)]
    ak.dusk_scene(res=(960, 640), lamps=lamps)
    tiles.append((ak.shot(os.path.join(out, "stage_audience.png"), (0, -30, 2.2), (0, 0, 6.5), lens=22), "from the audience"))
    tiles.append((ak.shot(os.path.join(out, "stage_3q.png"), (-30, -34, 20), (0, 0, 5), lens=28), "three-quarter"))
    tiles.append((ak.shot(os.path.join(out, "stage_sheetview.png"), (-22, -48, 46), (0, 0, 3), lens=30), "sheet viewpoint"))
    tiles.append((ak.ortho_top(os.path.join(out, "stage_top.png"), (0, -2), 48), "top"))
    nk.reset()
    r = build(0, 0, 0, 0.0, span=34, depth=16, height=15, towers=6, bars=3, fixtures=10, palette="cyan")
    _beams(r)
    ak.dusk_scene(res=(960, 640), lamps=lamps)
    tiles.append((ak.shot(os.path.join(out, "stage_variant_big.png"), (-32, -40, 18), (0, 0, 6), lens=28),
                  "span 34, 6 towers, 3 bars, cyan"))
    nk.reset()
    r = build(0, 0, 0, 0.0, span=18, depth=10, height=9, bars=1, fixtures=6, palette="gold", pa_h=6)
    _beams(r)
    ak.dusk_scene(res=(960, 640), lamps=lamps)
    tiles.append((ak.shot(os.path.join(out, "stage_variant_small.png"), (-22, -28, 12), (0, 0, 4), lens=28),
                  "span 18, 1 bar, gold"))
    import subprocess
    ref = os.path.join(out, "ref_stage.png")
    try:
        subprocess.run(["magick", os.path.join(nk.ROOT, "docs", "maps", "codex", "circuit.png"), "-crop",
                        "340x320+580+780", "+repage", "-resize", "960x640", ref], check=True)
        tiles.insert(1, (ref, "sheet: Soundcheck stage"))
    except Exception:
        pass
    ak.montage(tiles, os.path.join(out, "sheet_stageshell.png"), 3, tile="640x427")
    with open(os.path.join(out, "stageshell_report.txt"), "w") as f:
        f.write("\n".join(rep) + "\n")


if __name__ == "__main__":
    d = ak.preview_dir(sys.argv)
    if d:
        _preview(d)
