"""asset_court_kit: parametric set pieces for The Gilded Court (findings 8, 9, 11, 14 of court_r1) that the Revue
reuses with colors="revue" (findings 7 and 8 of revue_r1).

Every piece has the same signature and returns a dict of WORLD anchors plus "footprint", "height" and "tris":

    fountain(x, y, z, yaw=0.0, scale=1.0, group=None, **opts)   round tiered basin (no water: anchors for it)
    gazebo(...)       domed marble gazebo / tempietto
    pergola(...)      rose pergola run along local X (parametric length: bays are added)
    turret(...)       gold-domed wall turret (corbelled out of a wall top)
    dome(...)         ribbed dome on a drum: the generator behind the palace dome, the gazebo and turret caps
    postern_dome(...) dome() on a square attic with corner pinnacles, to cap a gate between two towers
    seating(...)      banked curved seating: rows, aisles, benches, optional arcaded back wall
    build(x, y, z, ..., kind="fountain", **opts) dispatches to the above (the ASSETS.md entry point).

Facing (nk convention): yaw 0 = the piece's front faces SOUTH (-Y). (x, y, z) is the base centre except where
noted (seating: the FOCUS point the audience looks at). colors: "court" (white marble and gold), "revue" (crimson
and gold, bulbs on ribs and risers), "ivory" (marble dome, gold ribs). Bulbs are emissive octahedra on material
"bulb"; their rows are returned as polylines under "bulb_rows" for the lighting system. No colliders, marks or
walk surfaces are made: the returned polygons say where the land should put them.
Preview: blender -b --factory-startup -P blender/scripts/asset_court_kit.py -- --preview <dir> [kind ...]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import asset_common as A  # noqa: E402
from mathutils import Vector  # noqa: E402

PI, TAU = math.pi, math.tau
LACQUER = nk.mat_def("revue_lacquer", "#a3122b", 0.28, 0.1)
LACQUER_DARK = nk.mat_def("revue_lacquer_dark", "#5e0a1a", 0.4, 0.0)
BASIN = nk.mat_def("court_basin_tile", "#5fc4cf", 0.25, 0.0, "#1b6f7c", 0.25)
IRON = "iron"


def _pal(colors):
    if colors == "revue":
        return dict(shell=LACQUER, rib=A.GILT, body=A.MARBLE, trim=A.GILT, accent=A.CRIMSON, shade=LACQUER_DARK,
                    bulbs=0.5)
    if colors == "ivory":
        return dict(shell=A.MARBLE, rib=A.GILT, body=A.MARBLE, trim=A.GILT, accent=A.CRIMSON, shade=A.MARBLE_SHADE,
                    bulbs=0.0)
    return dict(shell=A.GILT, rib=A.MARBLE, body=A.MARBLE, trim=A.GILT, accent=A.CRIMSON, shade=A.MARBLE_SHADE,
                bulbs=0.0)


def _finish(model, x, y, z, yaw, scale, group, keep=()):
    out, t = A.place(model, x, y, z, yaw, scale, False, group)
    res = {}
    for k, v in out.items():
        if k in ("footprint", "height") or k in keep:
            res[k] = (tuple(round(c * scale, 2) for c in v) if isinstance(v, tuple) else
                      round(v * scale, 2) if isinstance(v, (int, float)) else v)
        else:
            res[k] = A.anchors_to_world(v, x, y, z, yaw, scale)
    res["tris"] = t
    return res


# ================================================================ dome (generator)

def _dome_model(diameter=9.0, drum_h=None, ribs=16, windows=12, columns="paired", dome_h=None, profile="onion",
                lantern=True, pennant=True, colors="court", bulb_spacing=None, attic=None, drum_mat=None, lod=0,
                _rows=None):
    pal = _pal(colors)
    bs = pal["bulbs"] if bulb_spacing is None else bulb_spacing
    rows = _rows if _rows is not None else []
    R = diameter / 2
    drum_h = diameter * 0.5 if drum_h is None else drum_h
    dome_h = diameter * 0.57 if dome_h is None else dome_h
    seg = A.segs(max(16, ribs * 2 if diameter < 6 else ribs * 3 if diameter < 10 else ribs * 4), lod)
    body = drum_mat or pal["body"]
    z = 0.0
    out = {}
    if attic:
        aw, ad, ah = attic
        nk.box((aw, ad, ah), (0, 0, 0), body)
        nk.box((aw + 0.3, ad + 0.3, 0.25), (0, 0, ah - 0.25), pal["trim"])
        nk.box((aw + 0.1, ad + 0.1, 0.3), (0, 0, 0), pal["shade"])
        for sx in (-1, 1):                     # blind arch panels, lit, on the two long faces
            for sy in (-1, 1):
                nk.box((aw * 0.18, 0.06, ah * 0.5), (sx * aw * 0.3, sy * (ad / 2 + 0.02), ah * 0.2), A.WINDOW)
            for sy in (-1, 1):                 # corner pinnacles with little gilt domes
                px, py = sx * (aw / 2 - 0.3), sy * (ad / 2 - 0.3)
                nk.cyl(0.32, 1.2, (px, py, ah), body, seg=8)
                nk.lathe([(0.36, 0), (0.36, 0.15), (0.3, 0.4), (0.12, 0.7), (0.0, 0.85)], (px, py, ah + 1.2),
                         pal["shell"], seg=8)
                nk.cyl(0.03, 0.5, (px, py, ah + 2.0), pal["trim"], seg=4, r2=0.0)
        z = ah
        out["attic_top"] = (0.0, 0.0, ah)
    if drum_h > 0:
        nk.cyl(R + 0.25, 0.4, (0, 0, z), pal["shade"], seg=seg)
        nk.cyl(R, drum_h, (0, 0, z + 0.4), body, seg=seg, caps=False)
        nk.cyl(R + 0.3, 0.35, (0, 0, z + drum_h + 0.05), pal["trim"], seg=seg)
        nk.cyl(R + 0.12, 0.25, (0, 0, z + drum_h - 0.2), body, seg=seg, caps=False)
        wh = drum_h * 0.55
        ww = min(2 * PI * R / max(windows, 1) * 0.38, wh * 0.5)
        for i in range(windows):
            a = (i + 0.5) / windows * TAU
            c, s = math.cos(a), math.sin(a)
            yaw = a + PI / 2
            zb = z + 0.4 + drum_h * 0.18
            # an arched lit window: a slab and a semicircular head, framed in gilt
            px, py = c * (R + 0.03), s * (R + 0.03)
            nk.box((ww, 0.08, wh - ww / 2), (px, py, zb), A.WINDOW, yaw=yaw)
            head = [(px, py, zb + wh - ww / 2)] + [(px + math.cos(yaw) * ww / 2 * math.cos(PI * k / 6),
                                                   py + math.sin(yaw) * ww / 2 * math.cos(PI * k / 6),
                                                   zb + wh - ww / 2 + ww / 2 * math.sin(PI * k / 6)) for k in range(7)]
            hv = [(p[0] + c * 0.05, p[1] + s * 0.05, p[2]) for p in head]
            nk.add(hv, [[0, k + 1, k + 2] for k in range(6)], A.WINDOW)
            nk.tube([(hv[k + 1][0] + c * 0.04, hv[k + 1][1] + s * 0.04, hv[k + 1][2]) for k in range(7)],
                    0.05 * max(1, R / 3), pal["trim"], sides=3)
            if columns != "none" and diameter >= 4:
                # (paired) engaged columns between the windows
                a2 = i / windows * TAU
                n = 2 if columns == "paired" else 1
                cr = min(0.22, R * 0.035)
                for k in range(n):
                    off = (k - (n - 1) / 2) * cr * 3.2 / R
                    cx, cy = math.cos(a2 + off) * (R + cr), math.sin(a2 + off) * (R + cr)
                    nk.cyl(cr, drum_h - 0.7, (cx, cy, z + 0.4), body, seg=6, caps=False)
                    nk.cyl(cr, 0.3, (cx, cy, z + drum_h - 0.3), pal["trim"], seg=6, r2=cr * 1.5, caps=False)
        if diameter >= 8:      # a balustraded gallery round the top of a great drum
            nb = int(TAU * (R + 0.2) / 0.35)
            for k in range(nb):
                a = k / nb * TAU
                nk.cyl(0.06, 0.6, (math.cos(a) * (R + 0.18), math.sin(a) * (R + 0.18), z + drum_h + 0.4), body, seg=4,
                       r2=0.04, caps=False, smooth=False)
            nk.torus(R + 0.18, 0.07, (0, 0, z + drum_h + 1.02), pal["trim"], seg=seg, sides=4)
        z += drum_h + 0.4
    # the shell
    H = dome_h
    if profile == "round":
        prof = [(R * math.cos(t), H * math.sin(t)) for t in [PI / 2 * k / 7 for k in range(8)]]
    elif profile == "pointed":
        prof = [(R * (1 - (k / 7) ** 1.6), H * math.sin(PI / 2 * k / 7) ** 0.8) for k in range(8)]
    else:  # onion-shouldered, the Court's domes
        prof = [(R * 1.02, 0), (R * 1.05, H * 0.2), (R * 1.0, H * 0.42), (R * 0.85, H * 0.62), (R * 0.6, H * 0.8),
                (R * 0.32, H * 0.92), (R * 0.12, H * 0.98), (0.0, H)]
    prof = [(r, zz + z) for r, zz in prof]
    A.lathe_mod(prof[:-1] + [(max(prof[-1][0], 0.001), prof[-1][1])], (0, 0, 0), pal["shell"], seg=seg)
    rr = 0.045 * max(1.0, R / 1.5)
    for i in range(ribs):
        a = i / ribs * TAU
        pts = [((r + rr * 0.6) * math.cos(a), (r + rr * 0.6) * math.sin(a), zz) for r, zz in prof[:-1]]
        nk.tube(pts, rr, pal["rib"], sides=4)
        if bs > 0:
            A.bulb_row(rows, [(p[0] + math.cos(a) * rr, p[1] + math.sin(a) * rr, p[2] + rr * 0.5) for p in pts], bs,
                       0.06 * max(1, R / 3))
    if bs > 0 and drum_h > 0:
        A.bulb_row(rows, [((R + 0.45) * math.cos(TAU * k / 48), (R + 0.45) * math.sin(TAU * k / 48), z - 0.05)
                          for k in range(49)], bs, 0.06 * max(1, R / 3))
    zt = z + H
    if lantern:
        lr = max(0.18, R * 0.16)
        lh = max(0.5, diameter * 0.25 * 0.55)
        nk.cyl(lr * 1.15, 0.12 * lr / 0.3, (0, 0, zt - 0.08), pal["trim"], seg=8)
        nk.cyl(lr * 0.7, lh, (0, 0, zt), A.WINDOW, seg=8, caps=False)
        for k in range(6):
            a = k / 6 * TAU
            nk.cyl(lr * 0.12, lh, (math.cos(a) * lr, math.sin(a) * lr, zt), pal["trim"], seg=4, caps=False)
        nk.lathe([(lr * 1.2, 0), (lr * 1.1, lr * 0.4), (lr * 0.6, lr * 0.9), (0.0, lr * 1.2)], (0, 0, zt + lh),
                 pal["shell"], seg=8)
        zt += lh + lr * 1.2
    fh = max(0.4, diameter * 0.1)
    nk.sphere(max(0.08, diameter * 0.022), (0, 0, zt + fh * 0.25), "neon_gold", seg=6, rings=4)
    nk.cyl(max(0.025, diameter * 0.006), fh, (0, 0, zt), pal["trim"], seg=4, r2=0.0)
    out["finial"] = (0.0, 0.0, zt + fh)
    if pennant:
        ph = max(0.8, diameter * 0.18)
        nk.cyl(max(0.02, diameter * 0.004), ph, (0, 0, zt + fh * 0.5), IRON, seg=4)
        fl = ph * 0.55
        v = [(0, 0.0, zt + fh * 0.5 + ph), (0, 0.0, zt + fh * 0.5 + ph * 0.72), (fl, 0.05, zt + fh * 0.5 + ph * 0.86)]
        nk.add(v, [[0, 1, 2]], pal["accent"])
        nk.add(v, [[0, 2, 1]], pal["accent"])
        zt += fh * 0.5 + ph
    else:
        zt += fh
    out["height"] = round(zt, 2)
    out["drum_base"] = (0.0, 0.0, (attic[2] if attic else 0.0))
    out["footprint"] = ((attic[0], attic[1]) if attic else (diameter + 0.5, diameter + 0.5))
    out["bulb_rows"] = rows
    return out


def dome(x, y, z, yaw=0.0, scale=1.0, group=None, **opts):
    """Ribbed dome on a drum. (x, y, z) = centre of the drum base (or of the attic base).
    diameter 2..20 (drum outer diameter, default 9), drum_h (default diameter/2, 0 = none), ribs 6..24 (16),
    windows 0..24 (12) arched lit windows in the drum, columns "paired"|"single"|"none", dome_h (diameter*0.57),
    profile "onion"|"round"|"pointed", lantern, pennant, colors, bulb_spacing (revue 0.5), attic (w, d, h) or None.
    At diameter 14, drum_h 7, dome_h 8 the finial is 20 m above the drum base. Returns finial, drum_base, bulb_rows."""
    return _finish(lambda: _dome_model(**opts), x, y, z, yaw, scale, group)


def postern_dome(x, y, z, yaw=0.0, scale=1.0, group=None, width=9.6, depth=3.8, attic_h=2.6, diameter=4.4, **opts):
    """A gate cap: square attic (width along local X = along the wall, depth through it) with lit blind panels and
    four gilt-capped pinnacles, a windowed drum and a gold dome. (x, y, z) = centre of the attic base."""
    kw = dict(diameter=diameter, drum_h=diameter * 0.38, ribs=8, windows=8, columns="single", dome_h=diameter * 0.62,
              attic=(width, depth, attic_h), pennant=True)
    kw.update(opts)
    return dome(x, y, z, yaw, scale, group, **kw)


# ================================================================ turret

def turret(x, y, z, yaw=0.0, scale=1.0, group=None, radius=1.4, shaft_h=4.0, corbel=1.2, windows=3, colors="court",
           ribs=8, battlement=True, lod=0, **opts):
    """Gold-domed wall turret. (x, y, z) = where its base sits (a wall top). radius 0.8..2.5, shaft_h 1.5..10,
    corbel 0..2 (height of the corbelled cone below z: it hangs over the wall face, 0 = stands on the ground),
    windows 0..8 lit slits, ribs, battlement (a ring of merlons under the dome), colors.
    Returns top (base of the dome), finial."""
    def model2():
        pal = _pal(colors)
        seg = A.segs(14, lod)
        rows = []
        if corbel > 0:
            nk.cyl(radius * 0.45, corbel, (0, 0, -corbel), pal["body"], seg=seg, r2=radius, caps=False)
            n = max(6, int(TAU * radius / 0.55))
            for k in range(n):
                a = k / n * TAU
                nk.box((0.16, 0.3, 0.35), (math.cos(a) * radius * 0.95, math.sin(a) * radius * 0.95, -0.35),
                       pal["shade"], yaw=a + PI / 2)
        nk.cyl(radius, shaft_h, (0, 0, 0), pal["body"], seg=seg, caps=False)
        nk.cyl(radius + 0.06, 0.15, (0, 0, shaft_h * 0.3), pal["trim"], seg=seg, caps=False)
        for i in range(windows):
            a = -PI / 2 + (i - (windows - 1) / 2) * (TAU / max(windows, 4))
            nk.box((0.26, 0.1, shaft_h * 0.34), (math.cos(a) * radius, math.sin(a) * radius, shaft_h * 0.45),
                   A.WINDOW, yaw=a + PI / 2)
        zt = shaft_h
        nk.cyl(radius + 0.22, 0.3, (0, 0, zt), pal["trim"], seg=seg)
        zt += 0.3
        if battlement:
            n = max(6, int(TAU * radius / 0.8))
            for k in range(n):
                a = k / n * TAU
                nk.box((0.38, 0.28, 0.45), (math.cos(a) * (radius + 0.06), math.sin(a) * (radius + 0.06), zt),
                       pal["body"], yaw=a + PI / 2)
                A.bulb((math.cos(a) * (radius + 0.06), math.sin(a) * (radius + 0.06), zt + 0.55), 0.07)
        with A.capture() as dc:
            sub = _dome_model(diameter=radius * 1.75, drum_h=0.0, ribs=ribs, windows=0, columns="none",
                              dome_h=radius * 1.3, profile="onion", lantern=False, pennant=radius >= 1.2,
                              colors=colors, lod=lod, _rows=rows)
        A.emit(dc, A.frame(0, 0, zt))
        rows[:] = [[(p[0], p[1], p[2] + zt) for p in r] for r in rows]
        return {"top": (0.0, 0.0, zt), "finial": (0.0, 0.0, zt + sub["finial"][2]),
                "footprint": (radius * 2 + 0.5, radius * 2 + 0.5), "height": zt + sub["height"], "bulb_rows": rows}
    return _finish(model2, x, y, z, yaw, scale, group)


# ================================================================ gazebo

def gazebo(x, y, z, yaw=0.0, scale=1.0, group=None, diameter=5.0, columns=8, col_h=3.2, steps=2, entrances=1,
           balustrade=True, dome_h=None, profile="onion", colors="court", lod=0, seed=1, **opts):
    """Marble tempietto with a gold dome (sheet: about nine, 4 to 5 m across, on terrace corners and in gardens).
    diameter 3..8 (platform), columns 6..12, col_h 2.4..4.5, steps 0..4 round steps, entrances 0..columns
    (open bays without balustrade, the first faces the front), balustrade, dome_h, profile, colors.
    Returns floor (centre of the floor top), entrance (front step centre), finial."""
    def model():
        pal = _pal(colors)
        seg = A.segs(max(16, columns * 3), lod)
        R = diameter / 2
        rows = []
        zf = 0.0
        for k in range(steps, 0, -1):
            nk.cyl(R + k * 0.35, 0.18, (0, 0, zf), pal["shade"] if k == steps else pal["body"], seg=seg)
            zf += 0.18
        nk.cyl(R, 0.25, (0, 0, zf), pal["body"], seg=seg)
        nk.cyl(R + 0.04, 0.05, (0, 0, zf + 0.2), pal["trim"], seg=seg, caps=False)
        zf += 0.25
        rc = R - 0.35
        cr = min(0.2, rc * 0.09)
        for i in range(columns):
            a = -PI / 2 + (i + 0.5) / columns * TAU
            cx, cy = math.cos(a) * rc, math.sin(a) * rc
            nk.box((cr * 2.6, cr * 2.6, 0.25), (cx, cy, zf), pal["body"])
            nk.cyl(cr, col_h - 0.55, (cx, cy, zf + 0.25), pal["body"], seg=8, r2=cr * 0.88, caps=False)
            nk.cyl(cr * 0.9, 0.3, (cx, cy, zf + col_h - 0.3), pal["trim"], seg=8, r2=cr * 1.5, caps=False)
        # open bays: the entrances, starting at the front (-Y) and spread evenly
        open_bays = set()
        if entrances:
            for e in range(entrances):
                open_bays.add(int(round(columns * 0.75 + e * columns / entrances)) % columns)
        if balustrade:
            for i in range(columns):
                a0 = -PI / 2 + (i + 0.5) / columns * TAU
                a1 = a0 + TAU / columns
                am = (a0 + a1) / 2
                if abs(((am + PI / 2 + PI) % TAU) - PI) < PI / columns and entrances:
                    continue                         # the front bay is the way in
                if i in open_bays and entrances > 1:
                    continue
                p0 = (math.cos(a0) * rc, math.sin(a0) * rc)
                p1 = (math.cos(a1) * rc, math.sin(a1) * rc)
                L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) - cr * 2.6
                yaw_b = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
                mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                nk.box((L, 0.25, 0.12), (mx, my, zf), pal["body"], yaw=yaw_b)
                nk.box((L, 0.28, 0.1), (mx, my, zf + 0.85), pal["trim"], yaw=yaw_b)
                nb = max(2, int(L / 0.28))
                for k in range(nb):
                    t = (k + 0.5) / nb - 0.5
                    bx, by = mx + math.cos(yaw_b) * t * L, my + math.sin(yaw_b) * t * L
                    nk.cyl(0.06, 0.73, (bx, by, zf + 0.12), pal["body"], seg=4, r2=0.04, caps=False, smooth=False)
        ze = zf + col_h
        nk.cyl(rc + cr * 1.6, 0.4, (0, 0, ze), pal["body"], seg=seg)
        nk.cyl(rc + cr * 1.6 + 0.12, 0.14, (0, 0, ze + 0.4), pal["trim"], seg=seg)
        # bulbs along the cornice (the sheet's gazebos glow at the rim)
        A.bulb_row(rows, [((rc + cr * 1.6 + 0.2) * math.cos(TAU * k / 24), (rc + cr * 1.6 + 0.2) * math.sin(TAU * k / 24),
                           ze + 0.62) for k in range(25)], 0.55, 0.06)
        with A.capture() as dc:
            sub = _dome_model(diameter=(rc + cr) * 2, drum_h=0.0, ribs=columns, windows=0, columns="none",
                              dome_h=dome_h or rc * 1.35, profile=profile, lantern=True, pennant=False, colors=colors,
                              lod=lod, _rows=rows)
        A.emit(dc, A.frame(0, 0, ze + 0.54))
        nk.lathe([(0.35, 0), (0.25, 0.3), (0.1, 0.5), (0.0, 0.52)], (0, 0, ze - 0.55), pal["trim"], seg=8)
        nk.sphere(0.16, (0, 0, ze - 0.7), A.BULB, seg=6, rings=4)            # a lantern hanging inside
        return {"floor": (0.0, 0.0, zf), "entrance": (0.0, -(R + steps * 0.35), 0.0),
                "finial": (0.0, 0.0, ze + 0.54 + sub["finial"][2]),
                "footprint": (diameter + steps * 0.7, diameter + steps * 0.7),
                "height": ze + 0.54 + sub["height"], "bulb_rows": rows}
    return _finish(model, x, y, z, yaw, scale, group)


# ================================================================ pergola

def pergola(x, y, z, yaw=0.0, scale=1.0, group=None, length=24.0, bay=3.0, width=3.2, height=3.2, arched=True,
            roses=1.0, colors="court", seed=2, lod=0, **opts):
    """Rose pergola over a path running along local X (yaw 0: east-west). (x, y, z) = centre of the path.
    length 3..60 (bays of `bay` m are ADDED: n = round(length / bay)), bay 2.4..4, width 2.4..5, height 2.6..4,
    arched (gilt hoops over each frame) or flat beams, roses 0..2 (density of the pink rose masses), colors, seed.
    Returns ends [west, east] (path centre at each end), path (polygon of the walkable strip), lamps (one per frame)."""
    def model():
        pal = _pal(colors)
        rnd = random.Random(seed)
        n = max(1, int(round(length / bay)))
        L = n * bay
        rows = []
        cr = 0.17
        lamps = []
        for i in range(n + 1):
            px = -L / 2 + i * bay
            for sy in (-1, 1):
                py = sy * width / 2
                nk.box((0.5, 0.5, 0.45), (px, py, 0), pal["shade"])
                nk.cyl(cr, height - 0.75, (px, py, 0.45), pal["body"], seg=8, r2=cr * 0.9, caps=False)
                nk.cyl(cr * 0.9, 0.3, (px, py, height - 0.3), pal["trim"], seg=8, r2=cr * 1.5)
            if arched:
                pts = [(px, -width / 2 * math.cos(PI * k / 8), height + width * 0.42 * math.sin(PI * k / 8))
                       for k in range(9)]
                nk.tube(pts, 0.07, pal["trim"], sides=4)
            else:
                nk.box((0.22, width + 0.6, 0.25), (px, 0, height), pal["body"])
            lamps.append((px, 0.0, height + (width * 0.42 if arched else 0.25) - 0.35))
            A.bulb(lamps[-1], 0.09)
        for sy in (-1, 1):
            nk.box((L + 0.6, 0.24, 0.3), (0, sy * width / 2, height - 0.02), pal["body"])
            nk.box((L + 0.6, 0.26, 0.05), (0, sy * width / 2, height + 0.28), pal["trim"])
        # cross laths along the top and the crown line
        for k in (-1, 0, 1):
            yy = k * width * 0.3
            zz = height + (width * 0.42 * math.sqrt(max(0, 1 - (2 * yy / width) ** 2)) if arched else 0.27)
            nk.box((L, 0.08, 0.08), (0, yy, zz), IRON if colors == "court" else pal["trim"])
        # roses: clumps on the hoops and along the beams
        nr = int(n * 3.5 * roses)
        for k in range(nr):
            px = rnd.uniform(-L / 2, L / 2)
            t = rnd.uniform(-1, 1)
            py = t * width / 2
            pz = height + (width * 0.42 * math.sqrt(max(0, 1 - t * t)) if arched else 0.3) + rnd.uniform(-0.1, 0.15)
            r = rnd.uniform(0.35, 0.6)
            nk.sphere(r, (px, py, pz), "leaf", seg=5, rings=3, scale=(1.4, 1, 0.75))
            nk.sphere(r * 0.75, (px + rnd.uniform(-0.2, 0.2), py + rnd.uniform(-0.15, 0.15), pz + r * 0.35),
                      "blossom_pink", seg=5, rings=3, scale=(1.3, 1, 0.8))
        # cascades down every other column
        for i in range(0, n + 1, 2):
            for sy in (-1, 1):
                if rnd.random() < 0.7 * roses:
                    px, py = -L / 2 + i * bay, sy * width / 2
                    nk.sphere(0.32, (px, py - sy * 0.1, height * 0.55), "blossom_pink", seg=5, rings=4,
                              scale=(0.9, 0.9, 1.6))
        return {"ends": [(-L / 2, 0.0, 0.0), (L / 2, 0.0, 0.0)],
                "path": [(-L / 2, -width / 2 + 0.3, 0.0), (L / 2, -width / 2 + 0.3, 0.0), (L / 2, width / 2 - 0.3, 0.0),
                         (-L / 2, width / 2 - 0.3, 0.0)],
                "lamps": lamps, "footprint": (L + 0.6, width + 0.6),
                "height": height + (width * 0.42 if arched else 0.3) + 0.6, "bays": str(n), "bulb_rows": rows}
    return _finish(model, x, y, z, yaw, scale, group, keep=("bays",))


# ================================================================ fountain

def fountain(x, y, z, yaw=0.0, scale=1.0, group=None, diameter=6.0, tiers=2, profile="round", lobes=8,
             ring_jets=8, kerb_h=0.6, colors="court", lod=0, **opts):
    """Round tiered marble fountain: basin with a moulded kerb, bowls on a baluster stem, no water.
    diameter 3..14 (basin outside), tiers 0..4 (bowls above the basin, each smaller and higher), profile
    "round" | "lobed" (quatrefoil-ish scallops, `lobes` 4..12) | "octagon", ring_jets 0..16 nozzles on the basin
    floor, kerb_h 0.4..0.9 (sittable rim height), colors.
    Returns rim {centre, z (water level), r (inner radius)}, bowls [{centre, z, r}] (overflow lips, bottom up),
    jet (the top nozzle), ring_jets [nozzles], footprint, height. Water itself is the water system's."""
    def model():
        pal = _pal(colors)
        R = diameter / 2
        if profile == "octagon":
            seg, radfn, smooth = 8, None, False
        elif profile == "lobed":
            seg = A.segs(lobes * 6, lod)
            radfn = (lambda a: 0.9 + 0.1 * abs(math.cos(lobes * a / 2)))
            smooth = True
        else:
            seg, radfn, smooth = A.segs(32, lod), None, True
        # basin: outer plinth, kerb with a rounded rim, inner wall, tiled floor
        kh = kerb_h
        prof = [(R + 0.2, 0.0), (R + 0.2, 0.12), (R, 0.18), (R, kh - 0.12), (R + 0.06, kh - 0.06), (R + 0.02, kh),
                (R - 0.4, kh), (R - 0.44, kh - 0.08), (R - 0.44, 0.15)]
        A.lathe_mod(prof, (0, 0, 0), pal["body"], seg=seg, radfn=radfn, smooth=smooth)
        A.lathe_mod([(R + 0.03, kh - 0.18), (R + 0.06, kh - 0.12)], (0, 0, 0), pal["trim"], seg=seg, radfn=radfn,
                    smooth=smooth)
        A.lathe_mod([(R - 0.44, 0.15), (0.0, 0.15)], (0, 0, 0), BASIN, seg=seg, radfn=radfn, smooth=False)
        out = {"rim": {"centre": (0.0, 0.0, kh - 0.12), "r": round(R - 0.44, 2)}}
        jets = []
        for k in range(ring_jets):
            a = k / ring_jets * TAU
            p = (math.cos(a) * (R - 0.44) * 0.72, math.sin(a) * (R - 0.44) * 0.72, 0.15)
            nk.cyl(0.08, 0.22, p, pal["trim"], seg=6, r2=0.05)
            jets.append((p[0], p[1], 0.37))
        out["ring_jets"] = jets
        # tiers: stem + bowl, each smaller and higher
        zb = 0.15
        bowls = []
        rb = R * 0.48
        stem_h = max(0.8, kh + 0.6)
        bseg = A.segs(28 if profile != "octagon" else 8, lod)
        for t in range(tiers):
            sr = max(0.18, rb * 0.22)
            nk.lathe([(sr * 1.6, 0), (sr * 1.5, 0.15), (sr, 0.3), (sr * 0.8, stem_h * 0.5), (sr * 1.15, stem_h * 0.7),
                      (sr * 0.75, stem_h), (sr * 1.2, stem_h + 0.05)], (0, 0, zb), pal["body"], seg=10)
            z0 = zb + stem_h
            bh = max(0.35, rb * 0.32)
            bprof = [(sr * 1.2, 0), (rb * 0.55, bh * 0.35), (rb * 0.92, bh * 0.85), (rb, bh), (rb - 0.12, bh),
                     (rb - 0.14, bh * 0.75), (0.0, bh * 0.55)]
            A.lathe_mod(bprof, (0, 0, z0), pal["body"], seg=bseg, radfn=radfn if profile == "lobed" else None)
            A.lathe_mod([(rb + 0.03, bh - 0.1), (rb + 0.05, bh - 0.02)], (0, 0, z0), pal["trim"], seg=bseg,
                        radfn=radfn if profile == "lobed" else None)
            # lion-mask spouts / scallops on the bowl rim
            for k in range(6):
                a = k / 6 * TAU
                nk.sphere(0.1 * max(1, rb), (math.cos(a) * rb, math.sin(a) * rb, z0 + bh * 0.8), pal["trim"],
                          seg=5, rings=3)
            bowls.append({"centre": (0.0, 0.0, z0 + bh - 0.05), "r": round(rb - 0.1, 2)})
            zb = z0 + bh * 0.55
            rb *= 0.55
            stem_h *= 0.8
        # finial: a gilt pinecone with the nozzle
        nk.lathe([(0.2, 0), (0.26, 0.2), (0.2, 0.45), (0.08, 0.65), (0.0, 0.72)], (0, 0, zb), pal["trim"], seg=8)
        out["jet"] = (0.0, 0.0, zb + 0.72)
        out["bowls"] = bowls
        out["footprint"] = (diameter + 0.4, diameter + 0.4)
        out["height"] = zb + 0.72
        return out
    return _finish(model, x, y, z, yaw, scale, group)


# ================================================================ seating

def seating(x, y, z, yaw=0.0, scale=1.0, group=None, r0=5.5, rows=5, row_depth=0.9, rise=0.32, z_first=None,
            arc=150.0, aisles=2, aisle_w=1.2, flank_aisles=False, seat_pitch=0.6, velvet=None, colors="court",
            back_wall=False, wall_h=3.2, wall_bay=3.4, bulb_spacing=None, nosing=True, lod=0, **opts):
    """Banked curved seating facing a focus. (x, y, z) = the FOCUS point (the stage lip centre) at the base level
    of the bank; the audience faces local -Y, so with yaw=pi the rows lie south of the focus and look north.
    r0 3..40 radius of the front edge of row 1; rows 1..16; row_depth 0.8..1.2; rise 0.15..0.7 per row;
    z_first (default = rise): height of row 1's tread above z (use it for an upper bank: z_first=4.5, rise=0.58 ...);
    arc 40..200 degrees; aisles 0..6 radial stairs inside the arc (aisle_w wide, 2 steps per row, red carpet);
    flank_aisles adds a stair at each end; seat_pitch 0.5..0.8 (seat anchors only: the bench is continuous);
    velvet (bench material, default velvet_red); colors "court" | "revue" (lacquer risers, bulbs on each riser);
    back_wall: an arcaded wall behind the top row (wall_h above it, a lit blind arch every wall_bay m);
    bulb_spacing (default 0 court, 0.6 revue); nosing: gilt line on every tread edge.
    Returns seats [{pos, yaw}] (one per seat; yaw faces the focus), rows [polygon (x,y,z) of each walkable tread
    strip, per block], aisles [[step polygons]], back (top-row back edge polyline), bulb_rows, focus."""
    velvet_m = velvet or A.CRIMSON
    pal = _pal(colors)
    bs = (0.6 if colors == "revue" else 0.0) if bulb_spacing is None else bulb_spacing
    riser = LACQUER if colors == "revue" else A.MARBLE
    tread = A.MARBLE if colors != "revue" else A.MARBLE
    zf = rise if z_first is None else z_first

    def model():
        R_rows = []
        mid = PI / 2                                   # rows lie toward local +Y
        a0, a1 = mid - math.radians(arc) / 2, mid + math.radians(arc) / 2
        # aisle centre angles
        cuts = []
        if flank_aisles:
            cuts.append(a0)
        for k in range(aisles):
            cuts.append(a0 + (a1 - a0) * (k + 1) / (aisles + 1))
        if flank_aisles:
            cuts.append(a1)
        seats, row_polys, aisle_polys, bulbrows = [], [], [], []

        def zt(k):
            return zf + k * rise

        def sweep(rr, za, zb_, b0, b1, mat, n, kind):
            """Vertical face (kind 'v': radius rr, za..zb_) or horizontal strip (kind 'h': radius za..zb_ at z=rr)."""
            verts, faces = [], []
            for i in range(n + 1):
                a = b0 + (b1 - b0) * i / n
                c, s = math.cos(a), math.sin(a)
                if kind == "v":
                    verts += [(rr * c, rr * s, za), (rr * c, rr * s, zb_)]
                else:
                    verts += [(za * c, za * s, rr), (zb_ * c, zb_ * s, rr)]
            for i in range(n):
                f = [2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1]
                faces.append(f if kind == "v" else f[::-1])
            nk.add(verts, faces, mat)
        for k in range(rows):
            ra, rb = r0 + k * row_depth, r0 + (k + 1) * row_depth
            ztop = zt(k)
            zlow = zt(k - 1) if k else 0.0
            # blocks between aisles at this radius
            half = [aisle_w / 2 / ra for _ in cuts]
            edges = [a0] + [v for c, h in zip(cuts, half) for v in (c - h, c + h)] + [a1]
            blocks = [(max(a0, edges[2 * i]), min(a1, edges[2 * i + 1])) for i in range(len(edges) // 2)]
            blocks = [(b0, b1) for b0, b1 in blocks if b1 - b0 > 1e-3]
            for b0, b1 in blocks:
                n = max(2, A.segs(int((b1 - b0) * rb / 1.3) + 1, lod))
                sweep(ra, zlow, ztop, b0, b1, riser, n, "v")                     # riser (faces the focus)
                sweep(ztop, ra, rb, b0, b1, tread, n, "h")                       # tread
                if nosing:
                    sweep(ztop + 0.02, ra - 0.01, ra + 0.06, b0, b1, A.GILT, n, "h")
                # bench: seat block and back
                rs0, rs1 = rb - 0.55, rb - 0.08
                sweep(rs0, ztop, ztop + 0.42, b0 + 0.04 / rb, b1 - 0.04 / rb, velvet_m, n, "v")
                sweep(ztop + 0.42, rs0, rs1, b0 + 0.04 / rb, b1 - 0.04 / rb, velvet_m, n, "h")
                sweep(rs1, ztop + 0.42, ztop + 0.85, b0 + 0.04 / rb, b1 - 0.04 / rb, velvet_m, n, "v")
                sweep(ztop + 0.85, rs1, rb, b0 + 0.04 / rb, b1 - 0.04 / rb, velvet_m, n, "h")
                # gold row ends
                for bb in (b0 + 0.04 / rb, b1 - 0.04 / rb):
                    c, s = math.cos(bb), math.sin(bb)
                    nk.box((0.1, 0.55, 0.9), ((rb - 0.3) * c, (rb - 0.3) * s, ztop), A.GILT, yaw=bb - PI / 2)
                # end walls of the block (close the solid at the aisle cut)
                for bb, flip in ((b0, False), (b1, True)):
                    c, s = math.cos(bb), math.sin(bb)
                    q = [(ra * c, ra * s, 0.0 if k == 0 else zlow), (rb * c, rb * s, 0.0), (rb * c, rb * s, ztop),
                         (ra * c, ra * s, ztop)]
                    q[0] = (ra * c, ra * s, 0.0)
                    nk.add(q, [[3, 2, 1, 0] if not flip else [0, 1, 2, 3]], riser)
                # seats along the bench
                rc = (rs0 + rs1) / 2
                ns = max(1, int((b1 - b0) * rc / seat_pitch))
                for i in range(ns):
                    a = b0 + (b1 - b0) * (i + 0.5) / ns
                    seats.append({"pos": (rc * math.cos(a), rc * math.sin(a), ztop + 0.42), "local_a": a})
                poly = [(ra * math.cos(b0 + (b1 - b0) * i / n), ra * math.sin(b0 + (b1 - b0) * i / n), ztop)
                        for i in range(n + 1)]
                poly += [(rs0 * math.cos(b1 - (b1 - b0) * i / n), rs0 * math.sin(b1 - (b1 - b0) * i / n), ztop)
                         for i in range(n + 1)]
                row_polys.append(poly)
                if bs > 0:
                    A.bulb_row(bulbrows, [(ra * math.cos(b0 + (b1 - b0) * i / n) * 0.995,
                                           ra * math.sin(b0 + (b1 - b0) * i / n) * 0.995, ztop - 0.08)
                                          for i in range(n + 1)], bs, 0.06)
            R_rows.append((ra, rb, ztop))
        # aisles: two steps per row, red carpet treads
        for c0 in cuts:
            steps = []
            for k in range(rows):
                ra, rb = r0 + k * row_depth, r0 + (k + 1) * row_depth
                zlow = zt(k - 1) if k else 0.0
                for h in (0, 1):
                    sa, sb = ra + h * row_depth / 2, ra + (h + 1) * row_depth / 2
                    zs = zlow + (zt(k) - zlow) * (h + 1) / 2
                    hw = aisle_w / 2 / sa
                    b0, b1 = max(a0, c0 - hw), min(a1, c0 + hw)
                    sweep(sa, zlow + (zt(k) - zlow) * h / 2, zs, b0, b1, riser, 2, "v")
                    sweep(zs, sa, sb, b0, b1, A.CARPET, 2, "h")
                    for bb, flip in ((b0, False), (b1, True)):
                        cc, ss = math.cos(bb), math.sin(bb)
                        q = [(sa * cc, sa * ss, 0.0), (sb * cc, sb * ss, 0.0), (sb * cc, sb * ss, zs), (sa * cc, sa * ss, zs)]
                        nk.add(q, [[3, 2, 1, 0] if not flip else [0, 1, 2, 3]], riser)
                    steps.append([(sa * math.cos(b0), sa * math.sin(b0), zs), (sa * math.cos(b1), sa * math.sin(b1), zs),
                                  (sb * math.cos(b1), sb * math.sin(b1), zs), (sb * math.cos(b0), sb * math.sin(b0), zs)])
            aisle_polys.append(steps)
            # a lamp at the top of each aisle
            rt = r0 + rows * row_depth
            A.bulb((rt * math.cos(c0), rt * math.sin(c0), zt(rows - 1) + 1.1), 0.12)
            nk.cyl(0.05, 1.0, (rt * math.cos(c0), rt * math.sin(c0), zt(rows - 1)), A.GILT, seg=5)
        rt = r0 + rows * row_depth
        top = zt(rows - 1)
        n = max(4, A.segs(int(math.radians(arc) * rt / 1.5), lod))
        back = [(rt * math.cos(a0 + (a1 - a0) * i / n), rt * math.sin(a0 + (a1 - a0) * i / n), top) for i in range(n + 1)]
        if back_wall:
            rw = rt + 0.3
            sweep(rt, 0.0, top + wall_h, a0, a1, pal["body"], n, "v")
            sweep(rw + 0.3, 0.0, top + wall_h, a1, a0, pal["body"], n, "v")
            sweep(top + wall_h, rt, rw + 0.3, a0, a1, pal["body"], n, "h")
            sweep(top + wall_h + 0.02, rt - 0.15, rw + 0.45, a0, a1, A.GILT, n, "h")
            nb = max(1, int(math.radians(arc) * rt / wall_bay))
            for i in range(nb):
                a = a0 + (a1 - a0) * (i + 0.5) / nb
                c, s = math.cos(a), math.sin(a)
                w = min(1.6, wall_bay * 0.5)
                hb = wall_h * 0.62
                p = ((rt - 0.02) * c, (rt - 0.02) * s, top + 0.5)
                nk.box((w, 0.06, hb - w / 2), p, A.WINDOW, yaw=a + PI / 2)
                arcp = [((rt - 0.08) * c - math.sin(a) * w / 2 * math.cos(PI * j / 6) * -1,
                         (rt - 0.08) * s + math.cos(a) * w / 2 * math.cos(PI * j / 6) * -1,
                         top + 0.5 + hb - w / 2 + w / 2 * math.sin(PI * j / 6)) for j in range(7)]
                ctr = ((rt - 0.04) * c, (rt - 0.04) * s, top + 0.5 + hb - w / 2)
                nk.add([ctr] + arcp, [[0, j + 2, j + 1] for j in range(6)], A.WINDOW)
                nk.tube(arcp, 0.07, A.GILT, sides=3)
                # pilaster between bays
                ap = a0 + (a1 - a0) * i / nb
                nk.box((0.5, 0.25, wall_h + 0.3), ((rt - 0.1) * math.cos(ap), (rt - 0.1) * math.sin(ap), top - 0.2),
                       pal["body"], yaw=ap + PI / 2)
            if bs > 0:
                A.bulb_row(bulbrows, [((rt - 0.2) * math.cos(a0 + (a1 - a0) * i / n),
                                       (rt - 0.2) * math.sin(a0 + (a1 - a0) * i / n), top + wall_h + 0.12)
                                      for i in range(n + 1)], bs, 0.07)
        else:
            sweep(rt, 0.0, top, a0, a1, riser, n, "v")
            sweep(rt + 0.25, 0.0, top + 0.9, a1, a0, pal["body"], n, "v")      # back parapet
            sweep(top + 0.9, rt, rt + 0.25, a0, a1, A.GILT, n, "h")
        return {"seats_local": seats, "rows": row_polys, "aisles": aisle_polys, "back": back, "bulb_rows": bulbrows,
                "focus": (0.0, 0.0, 0.0),
                "footprint": (2 * (rt + 0.6), rt + 0.6 - min(0.0, rt * math.sin(a0))),
                "height": top + (wall_h if back_wall else 0.9)}
    res = _finish(model, x, y, z, yaw, scale, group, keep=("seats_local",))
    fx, fy, _ = res["focus"]
    seats = []
    for s in res.pop("seats_local"):
        p = A.to_world(s["pos"], x, y, z, yaw, scale)
        seats.append({"pos": p, "yaw": round(math.atan2(fx - p[0], -(fy - p[1])), 4)})
    res["seats"] = seats
    return res


KINDS = {"fountain": fountain, "gazebo": gazebo, "pergola": pergola, "turret": turret, "dome": dome,
         "postern_dome": postern_dome, "seating": seating}


def build(x, y, z, yaw=0.0, scale=1.0, group=None, kind="fountain", **opts):
    return KINDS[kind](x, y, z, yaw, scale, group, **opts)


# ================================================================ previews

PREVIEWS = {
    "fountain": (lambda: fountain(0, 0, 0), [
        ("6 m, 2 tiers (court)", lambda x, y: fountain(x, y, 0)),
        ("lobed 8, 3 tiers", lambda x, y: fountain(x, y, 0, profile="lobed", tiers=3, diameter=7)),
        ("octagon 4 m, 1 tier", lambda x, y: fountain(x, y, 0, profile="octagon", diameter=4, tiers=1, ring_jets=4)),
        ("10 m, 2 tiers, 12 jets", lambda x, y: fountain(x, y, 0, diameter=10, ring_jets=12)),
    ]),
    "gazebo": (lambda: gazebo(0, 0, 0), [
        ("5 m, 8 columns", lambda x, y: gazebo(x, y, 0)),
        ("4 m, 6 col, round dome", lambda x, y: gazebo(x, y, 0, diameter=4, columns=6, profile="round")),
        ("7 m, 12 col, 3 steps, 4 doors", lambda x, y: gazebo(x, y, 0, diameter=7, columns=12, steps=3, entrances=4,
                                                               col_h=4)),
        ("revue 5 m", lambda x, y: gazebo(x, y, 0, colors="revue")),
    ]),
    "pergola": (lambda: pergola(0, 0, 0), [
        ("24 m, 8 bays", lambda x, y: pergola(x, y, 0)),
        ("9 m, flat beams", lambda x, y: pergola(x, y, 0, length=9, arched=False)),
        ("15 m, wide 4.5, roses 2", lambda x, y: pergola(x, y, 0, length=15, width=4.5, roses=2, seed=5)),
        ("6 m, bay 2.4, bare", lambda x, y: pergola(x, y, 0, length=6, bay=2.4, roses=0)),
    ]),
    "turret": (lambda: turret(0, 0, 1.2), [
        ("r 1.4, 4 m shaft", lambda x, y: turret(x, y, 1.2)),
        ("r 0.9, 2.5 m", lambda x, y: turret(x, y, 1.2, radius=0.9, shaft_h=2.5, ribs=6)),
        ("r 2.2, 7 m, 6 windows", lambda x, y: turret(x, y, 1.2, radius=2.2, shaft_h=7, windows=6)),
        ("revue r 1.4", lambda x, y: turret(x, y, 1.2, colors="revue")),
        ("ground, no battlement", lambda x, y: turret(x, y, 0, corbel=0, battlement=False)),
    ]),
    "dome": (lambda: dome(0, 0, 0, diameter=14, drum_h=7, dome_h=8), [
        ("court 14 m drum, 16 ribs", lambda x, y: dome(x, y, 0, diameter=14, drum_h=7, dome_h=8)),
        ("revue 14 m, bulb ribs", lambda x, y: dome(x, y, 0, diameter=14, drum_h=7, dome_h=8, colors="revue")),
        ("revue 9 m", lambda x, y: dome(x, y, 0, diameter=9, colors="revue")),
        ("ivory 6 m, round, 8 ribs", lambda x, y: dome(x, y, 0, diameter=6, ribs=8, windows=6, profile="round",
                                                        colors="ivory")),
        ("postern cap 9.6 x 3.8", lambda x, y: postern_dome(x, y, 0)),
    ]),
    "seating": (lambda: seating(0, 0, 0), [
        ("court 5 rows r5.5, 2 aisles", lambda x, y: seating(x, y, 0)),
        ("revue 12 rows r7.5", lambda x, y: seating(x, y, 0, r0=7.5, rows=12, row_depth=0.95, rise=0.46,
                                                     colors="revue", aisles=3, flank_aisles=True)),
        ("upper bank 7 rows r22, wall", lambda x, y: seating(x, y, 0, r0=22, rows=7, row_depth=1.0, rise=0.58,
                                                              z_first=4.5, arc=70, aisles=2, colors="revue",
                                                              back_wall=True)),
        ("3 rows r4, 100 deg, no aisles", lambda x, y: seating(x, y, 0, r0=4, rows=3, arc=100, aisles=0)),
    ]),
}


if __name__ == "__main__":
    out = A.preview_dir()
    if out:
        argv = sys.argv[sys.argv.index("--") + 1:]
        want = [a for a in argv if a in PREVIEWS] or list(PREVIEWS)
        for k in want:
            default, variants = PREVIEWS[k]
            A.preview(f"kit_{k}", out, default, variants)
