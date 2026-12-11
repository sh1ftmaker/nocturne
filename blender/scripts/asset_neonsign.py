"""asset_neonsign: giant neon sign shapes (no letters) as emissive tube on a steel backing frame.

    build(x, y, z, yaw=0.0, scale=1.0, group=None, **opts) -> dict
    draw(kit, **opts) -> dict            (draw into an existing assetkit.Kit in its current frame)

Facing: nk convention, yaw 0 faces south (-Y); the facing vector is (sin yaw, -cos yaw). The anchor (x, y, z)
depends on the mount:
    wall   a point on the wall surface (bottom centre of the sign); yaw = the wall's outward facing.
    blade  a point on the wall surface (bottom of the blade); the sign stands out perpendicular to the wall,
           readable from both street directions; yaw = the wall's outward facing.
    roof   a point on the roof (centre of the sign's foot); legs lift it `lift` m with raking back struts.
    pole   a point on the ground; one pole (two when the sign is wider than 5 m), `pole_h` m to the sign.

Options (ranges):
    shape       'heart' | 'broken_heart' | 'bolt' | 'guitar' | 'star' | 'arrow'      (default 'heart')
    size        sign height in metres, 1.5 .. 14                                        (default 6)
    tube_r      tube radius, 0.04 .. 0.3                                                 (default size * 0.018)
    color       main tube colour: 'pink' 'cyan' 'violet' 'gold' 'red' 'white' 'blue' 'teal' or '#rrggbb'
    color2      accent colour (crack, neck, inner star, arrow chaser)                    (default 'cyan')
    mount       'wall' | 'blade' | 'roof' | 'pole'                                       (default 'wall')
    backing     'panel' (dark plate + frame) | 'frame' (open steel ladder frame) | 'none' (default 'panel')
    standoff    gap between wall and backing, 0.1 .. 1.0                                 (default 0.3)
    lift        roof mount: height of the legs, 0.5 .. 6                                 (default 1.6)
    pole_h      pole mount: height of the sign's bottom, 2.5 .. 14                       (default 6)
    tilt        rotation of the shape in its plane, radians (guitar defaults to -0.5)
    direction   arrow only: pointing angle in the sign plane, radians, 0 = right          (default 0)
    double      second, thinner inner tube of color2 traced inside the outline           (default False)
    bulbs       gold bulb beading around the backing edge, spacing in m or 0              (default 0)
    lod         0 full (6-sided tube, ~40 samples per curve), 1 (4-sided, half), 2 (3-sided, quarter)
    seed        unused for now (kept for the family signature)

Returns {"footprint": (w, d), "height": top z above anchor, "face": world centre of the tube plane,
         "yaw": facing, "spill": {"pos", "color", "radius"} for the lighting system, "tris": n,
         "mount_points": world points where it bears on the structure}.
No colliders: the land decides (a pole sign wants collider_circle(pole, 0.3)).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assetkit as ak  # noqa: E402
import nk  # noqa: E402
from mathutils import Vector as V  # noqa: E402

PI = math.pi
STEEL = nk.mat_def("circuit_steel_dark", "#2b2536", 0.4, 0.8)
BACK = nk.mat_def("circuit_sign_back", "#120c1a", 0.55, 0.3)
HEX = {"neon_pink": "#ff2e9e", "neon_cyan": "#22e0ff", "neon_violet": "#8b3dff", "neon_gold": "#ffb020",
       "circuit_neon_red": "#ff1f3d", "circuit_neon_white": "#ffd8f2", "circuit_neon_blue": "#3c4cff",
       "circuit_neon_teal": "#18d8c0"}
SHAPES = ("heart", "broken_heart", "bolt", "guitar", "star", "arrow")


# ------------------------------------------------------------------ shapes in unit space (height 1, base at v=0)
def _heart(n):
    pts = []
    for i in range(n):
        t = i / n * math.tau
        hx = 16 * math.sin(t) ** 3
        hz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((hx / 32 * 1.08, (hz + 17) / 29.5))
    return pts


def _shape(shape, n):
    """-> [(points [(u, v)], closed, role)], role 'a' main colour, 'b' accent."""
    if shape == "heart":
        return [(_heart(n), True, "a")]
    if shape == "broken_heart":
        H = _heart(n + n // 2)
        out = []
        crack = [(0.0, 0.78), (0.09, 0.62), (-0.05, 0.47), (0.07, 0.3), (-0.02, 0.16), (0.0, 0.0)]
        for s in (-1, 1):
            half = [p for p in H if p[0] * s >= -1e-6]
            half.sort(key=lambda p: math.atan2(p[1] - 0.45, p[0] * s))
            gap = 0.06 * s
            pts = [(u + gap, v) for u, v in half] + [(u + gap, v) for u, v in crack[1:-1]][::1]
            out.append((pts, True, "a" if s < 0 else "b"))
        return out
    if shape == "bolt":
        poly = [(0.1, 1.0), (-0.36, 0.47), (-0.05, 0.47), (-0.22, 0.0), (0.38, 0.58), (0.06, 0.58), (0.34, 1.0)]
        return [(poly, True, "a")]
    if shape == "star":
        pts = []
        for i in range(10):
            a = PI / 2 + i * PI / 5
            k = 0.5 if i % 2 == 0 else 0.2
            pts.append((k * math.cos(a) * 1.05, 0.5 + k * math.sin(a) * 1.05))
        inner = [(u * 0.55, 0.5 + (v - 0.5) * 0.55) for u, v in pts]
        return [(pts, True, "a"), (inner, True, "b")]
    if shape == "arrow":
        poly = [(-0.75, 0.38), (0.25, 0.38), (0.25, 0.18), (0.75, 0.5), (0.25, 0.82), (0.25, 0.62), (-0.75, 0.62)]
        chaser = [(-0.65, 0.5), (0.45, 0.5)]
        return [(poly, True, "a"), (chaser, False, "b")]
    if shape == "guitar":   # an electric guitar: double-cut body, long neck, headstock, pickups
        body = [(0, 0), (0.12, 0.01), (0.175, 0.05), (0.185, 0.12), (0.15, 0.19), (0.125, 0.23), (0.15, 0.29),
                (0.175, 0.36), (0.15, 0.405), (0.1, 0.37), (0.06, 0.325), (0.035, 0.33), (-0.035, 0.33),
                (-0.065, 0.3), (-0.1, 0.31), (-0.14, 0.35), (-0.17, 0.325), (-0.155, 0.25), (-0.135, 0.21),
                (-0.165, 0.15), (-0.175, 0.07), (-0.12, 0.015)]
        body = _chaikin(body, 1)
        neck_l = [(-0.028, 0.33), (-0.028, 0.84)]
        neck_r = [(0.028, 0.33), (0.028, 0.84)]
        head = [(-0.032, 0.84), (-0.06, 0.99), (0.0, 1.0), (0.045, 0.95), (0.032, 0.84)]
        pick1 = [(-0.07, 0.2), (0.07, 0.2)]
        pick2 = [(-0.07, 0.25), (0.07, 0.25)]
        bridge = [(-0.08, 0.11), (0.08, 0.11)]
        return [(body, True, "a"), (neck_l, False, "b"), (neck_r, False, "b"), (head, True, "a"),
                (pick1, False, "b"), (pick2, False, "b"), (bridge, False, "b")]
    raise ValueError(f"asset_neonsign: unknown shape {shape!r}, one of {SHAPES}")


def _chaikin(pts, it=2):
    for _ in range(it):
        out = []
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            out += [(a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25), (a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75)]
        pts = out
    return pts


def _resample(pts, closed, step):
    P = [V((u, v)) for u, v in pts] + ([V(pts[0])] if closed else [])
    out = []
    for a, b in zip(P, P[1:]):
        k = max(1, int((b - a).length / step))
        out += [a.lerp(b, i / k) for i in range(k)]
    if not closed:
        out.append(P[-1])
    return [(p.x, p.y) for p in out]


def _bbox(strokes):
    us = [u for pts, _, _ in strokes for u, _ in pts]
    vs = [v for pts, _, _ in strokes for _, v in pts]
    return min(us), max(us), min(vs), max(vs)


# ------------------------------------------------------------------ drawing
def draw(kit, shape="heart", size=6.0, tube_r=None, color="pink", color2="cyan", mount="wall", backing="panel",
         standoff=0.3, lift=1.6, pole_h=6.0, tilt=None, direction=0.0, double=False, bulbs=0.0, lod=0, seed=0,
         **_):
    """Draw the sign into kit's current frame (anchor at origin, facing -Y). Returns local info."""
    size = max(0.5, float(size))
    r = tube_r if tube_r is not None else max(0.04, size * 0.018)
    sides = (6, 4, 3)[min(2, lod)]
    n = (44, 26, 14)[min(2, lod)]
    ma, mb = ak.color(color), ak.color(color2)
    strokes = _shape(shape, n)
    if tilt is None:
        tilt = -0.5 if shape == "guitar" else 0.0
    rot = tilt + (direction if shape == "arrow" else 0.0)
    if rot:
        c, s = math.cos(rot), math.sin(rot)
        strokes = [([((u * c - (v - 0.5) * s), 0.5 + u * s + (v - 0.5) * c) for u, v in pts], cl, ro)
                   for pts, cl, ro in strokes]
    u0, u1, v0, v1 = _bbox(strokes)
    k = size / (v1 - v0)
    W = (u1 - u0) * k
    um = (u0 + u1) / 2

    def P(u, v):  # unit -> sign-plane (x, z) with bottom at 0
        return ((u - um) * k, (v - v0) * k)

    pad = max(0.25, size * 0.06)
    bw, bh = W + 2 * pad, size + 2 * pad
    info = {}
    # where the sign plane sits in the kit frame for each mount
    if mount == "blade":
        # plane contains the outward axis (-Y); sign extends from the wall outwards
        out0 = standoff + 0.2
        kit.push((0, -(out0 + bw / 2), 0), yaw=PI / 2)   # local -Y of the sign now runs along kit +X
        base_z = 0.0
    elif mount == "roof":
        kit.push((0, 0, lift))
        base_z = 0.0
    elif mount == "pole":
        kit.push((0, 0, pole_h))
        base_z = 0.0
    else:
        kit.push((0, -standoff, 0))
        base_z = 0.0
    zc = base_z + pad
    yb = 0.0                           # backing front face
    yt = -(0.12 + r)                   # tube centre plane
    # backing
    if backing == "panel":
        kit.slab([(-bw / 2, base_z), (bw / 2, base_z), (bw / 2, base_z + bh), (-bw / 2, base_z + bh)],
                 yb, yb + 0.12, BACK, back=mount == "blade")
    if backing in ("panel", "frame"):
        fr = max(0.04, size * 0.008)
        yf = yb + (0.16 if backing == "panel" else 0.0)
        c = [(-bw / 2, yf, base_z), (bw / 2, yf, base_z), (bw / 2, yf, base_z + bh), (-bw / 2, yf, base_z + bh)]
        kit.tube(c, fr * 1.4, STEEL, sides=4, closed=True)
        nb = max(1, int(bw / 2.5))
        for i in range(1, nb + 1 if backing == "frame" else nb):
            x = -bw / 2 + bw * i / nb
            if abs(x) < bw / 2 - 0.01:
                kit.rod((x, yf, base_z), (x, yf, base_z + bh), fr, STEEL)
        if backing == "frame" and lod == 0:
            for i in range(nb):
                xa, xb = -bw / 2 + bw * i / nb, -bw / 2 + bw * (i + 1) / nb
                kit.rod((xa, yf, base_z), (xb, yf, base_z + bh), fr * 0.7, STEEL)
    # tubes (and the blade's second face)
    faces = [yt] + ([0.12 + 0.12 + r] if (mount == "blade" and backing == "panel") else [])
    for pts, closed, role in strokes:
        rs = pts
        m = ma if role == "a" else mb
        for yy in faces:
            kit.tube([(P(u, v)[0], yy, zc + P(u, v)[1]) for u, v in rs], r if role == "a" else r * 0.8, m,
                     sides=sides, closed=closed)
            if double and role == "a" and closed:
                cu = sum(p[0] for p in rs) / len(rs)
                cv = sum(p[1] for p in rs) / len(rs)
                inner = [(cu + (u - cu) * 0.82, cv + (v - cv) * 0.82) for u, v in rs]
                kit.tube([(P(u, v)[0], yy, zc + P(u, v)[1]) for u, v in inner], r * 0.55, mb, sides=max(3, sides - 2),
                         closed=True)
        if lod == 0:  # tube clips (stand-off pins) about every 1.6 m of tube
            run = 1e9
            for i, q in enumerate(rs):
                if i:
                    run += math.dist(P(*q), P(*rs[i - 1]))
                if run >= 1.6:
                    run = 0.0
                    x, z = P(*q)
                    kit.rod((x, yt + r, zc + z), (x, yb, zc + z), r * 0.35, STEEL, sides=3)
    if bulbs:
        kit.bulbs([(-bw / 2, yb - 0.05, base_z + bh), (bw / 2, yb - 0.05, base_z + bh)], bulbs, r=max(0.06, size * 0.012))
    kit.pop()
    # mount structure (kit frame)
    top = 0.0
    mpts = []
    if mount == "wall":
        for x in (-bw * 0.35, bw * 0.35):
            for z in (bh * 0.2, bh * 0.8):
                kit.rod((x, 0, z), (x, -standoff, z), 0.05, STEEL)
                mpts.append((x, 0, z))
        top = bh
        face = (0, -standoff + yt, bh / 2)
        foot = (bw, standoff + 0.3)
    elif mount == "blade":
        out0 = standoff + 0.2
        for z in (bh * 0.1, bh * 0.9):
            kit.rod((0, 0, z), (0, -out0 - bw, z), 0.06, STEEL)
            kit.rod((0, 0, z + (0.9 if z < bh / 2 else -0.9)), (0, -out0, z), 0.05, STEEL)
            mpts.append((0, 0, z))
        kit.box((0, 0, 0), (0.6, 0.12, bh), STEEL)          # wall plate
        top = bh
        face = (0, -(out0 + bw / 2), bh / 2)
        foot = (0.6, out0 + bw)
    elif mount == "roof":
        nl = max(2, int(bw / 3) + 1)
        for i in range(nl):
            x = -bw / 2 + bw * i / (nl - 1)
            kit.rod((x, 0.06, 0), (x, 0.06, lift + bh * 0.6), 0.07, STEEL, caps=True)
            kit.rod((x, 0.06 + lift * 0.9 + 0.4, 0), (x, 0.06, lift + bh * 0.5), 0.05, STEEL)
            kit.box((x, 0.3 + lift * 0.45, 0), (0.4, lift * 0.9 + 1.0, 0.12), STEEL)
            mpts += [(x, 0.06, 0), (x, 0.06 + lift * 0.9 + 0.4, 0)]
        kit.rod((-bw / 2, 0.06, lift * 0.5), (bw / 2, 0.06, lift * 0.5), 0.05, STEEL)
        top = lift + bh
        face = (0, yt, lift + bh / 2)
        foot = (bw, lift * 0.9 + 1.0)
    else:  # pole
        xs = [0.0] if bw <= 5 else [-bw * 0.3, bw * 0.3]
        for x in xs:
            kit.cyl((x, 0.2, 0), 0.22, pole_h + bh * 0.5, STEEL, seg=8)
            kit.cyl((x, 0.2, 0), 0.45, 0.35, STEEL, seg=8)
            mpts.append((x, 0.2, 0))
        top = pole_h + bh
        face = (0, yt, pole_h + bh / 2)
        foot = (max(0.9, bw if len(xs) > 1 else 0.9), 0.9)
    info.update(top=top, face=face, foot=foot, mpts=mpts, mat=ma, width=bw, size=size)
    return info


def build(x, y, z, yaw=0.0, scale=1.0, group=None, **opts):
    """Place a neon sign. See the module docstring for options and the returned dict."""
    kit = ak.Kit()
    info = draw(kit, **opts)
    tris, W = kit.flush(x, y, z, yaw, scale, group)
    hexc = HEX.get(info["mat"], opts.get("color") if str(opts.get("color", "")).startswith("#") else "#ff2e9e")
    return {
        "footprint": (round(info["foot"][0] * scale, 2), round(info["foot"][1] * scale, 2)),
        "height": round(info["top"] * scale, 2),
        "face": ak.to_world(W, info["face"]),
        "yaw": yaw,
        "spill": {"pos": ak.to_world(W, (info["face"][0], info["face"][1] - 1.0, info["face"][2])),
                  "color": hexc, "radius": round(max(6.0, info["size"] * 1.6) * scale, 1)},
        "mount_points": [ak.to_world(W, p) for p in info["mpts"]],
        "tris": tris,
    }


# ------------------------------------------------------------------ preview
def _preview(out):
    import bpy
    os.makedirs(out, exist_ok=True)
    nk.reset()
    sets = [dict(shape="heart", color="pink", mount="pole", size=5, double=True),
            dict(shape="broken_heart", color="pink", color2="violet", mount="pole", size=5),
            dict(shape="bolt", color="gold", mount="pole", size=5, backing="frame"),
            dict(shape="guitar", color="pink", color2="cyan", mount="pole", size=6),
            dict(shape="star", color="cyan", color2="gold", mount="roof", size=4.5, bulbs=0.6),
            dict(shape="arrow", color="red", color2="gold", mount="pole", size=3, direction=0.0, bulbs=0.6)]
    res = []
    for i, o in enumerate(sets):
        r = build(-25 + i * 10, 0, 0, 0.0, **o)
        res.append(r)
        print("SIGN", o["shape"], r["tris"], "tris")
    # wall and blade on a test wall
    kit = ak.Kit()
    kit.box((0, 26, 0), (24, 4, 14), nk.mat_def("circuit_brick_violet", "#2e1d3f", 0.85, 0.0))
    kit.flush(0, 0, 0)
    a = build(-6, 24, 3, 0.0, shape="heart", mount="wall", size=7, color="pink")
    b = build(7, 24, 4, 0.0, shape="bolt", mount="blade", size=6, color="gold")
    print("SIGN wall", a["tris"], "blade", b["tris"])
    ak.dusk_scene()
    tiles = [(ak.shot(os.path.join(out, "neonsign_front.png"), (0, -52, 7), (0, 4, 6), lens=30), "front"),
             (ak.shot(os.path.join(out, "neonsign_3q.png"), (-30, -22, 12), (2, 6, 5), lens=30), "three-quarter"),
             (ak.ortho_top(os.path.join(out, "neonsign_top.png"), (5, 8, 0), 70), "top")]
    import subprocess
    src = os.path.join(nk.ROOT, "docs", "maps", "codex", "circuit.png")
    for nm, box in (("heart", "120x110+220+820"), ("bolt", "110x120+430+840"), ("guitar", "110x130+280+1190")):
        p = os.path.join(out, f"ref_sign_{nm}.png")
        try:
            subprocess.run(["magick", src, "-crop", box, "+repage", p], check=True)
            tiles.append((p, f"sheet: {nm}"))
        except Exception:
            pass
    ak.montage(tiles, os.path.join(out, "sheet_neonsign.png"), 3, tile="640x427")


if __name__ == "__main__":
    d = ak.preview_dir(sys.argv)
    if d:
        _preview(d)
