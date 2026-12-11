"""asset_proscenium: a gold baroque proscenium stage shell (The Gilded Court, findings 9 and 10 of court_r1;
style="revue" gives the Revue's crimson, bulb-studded theatre front from the same generator).

    build(x, y, z, yaw=0.0, scale=1.0, group=None, **opts) -> dict

(x, y, z) = centre of the frame's footprint at ground level (the frame occupies y-depth/2 .. y+depth/2 before
yaw; the apron and footlights stand `apron` m further out in front). Facing (nk convention): yaw 0 = the stage
opens to the SOUTH (-Y), audience south of it; yaw pi opens north.

Parameters (ranges; every dimension inside derives from them, bays and lobes are added, never stretched):
  width        10..24   overall width, m (default 16)
  height       7..14    overall height to the top of the crown, m (default 10)
  depth        1.8..4   depth of the frame (piers, entablature), m (default 2.5)
  columns      1..3     gilded columns per side (each adds 0.85 m of pier; the opening gets narrower)
  lobes        5..15    scallops of the shell crown (default 9)
  openness     0..1     curtains: 0 closed, 1 drawn right back to the piers (default 0.75)
  swags        0 = auto (one per ~2.9 m of opening), else the number of valance swags
  floor_h      0.4..1.6 stage floor height above the base, m (default 1.1)
  apron        0..4     apron depth in front of the frame, m (default 1.5); its front edge is a shallow arc
  foot_spacing 0.3..1.2 footlight bulb spacing along the apron lip (0 = no footlights)
  bulb_spacing 0..1     bulbs studding the arch, entablature and crown (default 0 court, 0.45 revue)
  style        "court"  marble piers, gilt frame, scalloped gilt shell, crimson velvet
               "revue"  crimson lacquer frame, gilt trim, sunburst crown of crimson rays, bulb-studded arch
  pier_tops    "urn" (gilt urns) | "none" (bare pedestals: put court_parts.angel(..., s=2) on the anchors)
  seed, lod    seed jitters the curtain folds; lod 1/2 thins segment counts
Returns {"footprint": (w, d incl. apron), "height", "stage_floor": (x,y,z) centre of the floor top,
         "lip": front-centre of the apron at floor height, "opening": (clear w, clear h), "pier_tops": [L, R],
         "footlights": [a, b] ends of the footlight line, "curtain_line": (x,y,z), "tris"}.
No colliders, marks or walk surfaces: the land adds them (the floor is a deck at stage_floor z).
Triangles: about 4.4k court, 4.9k revue at the defaults.
Preview: blender -b --factory-startup -P blender/scripts/asset_proscenium.py -- --preview <dir>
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


def bulb(p, r=0.07, mat=A.BULB):
    """An 8-triangle bulb (octahedron): a bright point that blooms; cheap enough to stud whole arches."""
    x, y, z = p
    v = [(x + r, y, z), (x - r, y, z), (x, y + r, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]
    f = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
    nk.add(v, f, mat)


_ROWS = []


def bulb_row(points, spacing, r=0.075, mat=A.BULB):
    """Stud a polyline with bulbs every `spacing` m and remember it for the lighting system."""
    pts = _resample(points, spacing)
    for p in pts:
        bulb(tuple(p), r, mat)
    if pts:
        _ROWS.append([tuple(round(c, 3) for c in p) for p in pts])
    return pts


def _resample(pts, step):
    P = [Vector(p) for p in pts]
    out, carry = [], step / 2
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        s = carry
        while s < L:
            out.append(a.lerp(b, s / L))
            s += step
        carry = s - L
    return out


def opening_outline(w0, z0, zs, rc, seg):
    """Basket-arch opening seen from the front, as (x, z) from bottom left, up, across, down to bottom right."""
    pts = [(-w0 / 2, z0), (-w0 / 2, zs - rc)]
    for i in range(1, seg):
        a = PI - (PI / 2) * i / seg
        pts.append((-w0 / 2 + rc + rc * math.cos(a), zs - rc + rc * math.sin(a)))
    pts += [(-w0 / 2 + rc, zs), (w0 / 2 - rc, zs)]
    for i in range(1, seg):
        a = PI / 2 - (PI / 2) * i / seg
        pts.append((w0 / 2 - rc + rc * math.cos(a), zs - rc + rc * math.sin(a)))
    pts += [(w0 / 2, zs - rc), (w0 / 2, z0)]
    return pts


def _normals2(pts):
    """Outward (away from the opening) normals of an (x, z) polyline that runs clockwise round the opening."""
    out = []
    n = len(pts)
    for i in range(n):
        a = Vector(pts[max(0, i - 1)])
        b = Vector(pts[min(n - 1, i + 1)])
        t = (b - a).normalized()
        out.append(Vector((-t.y, t.x)))   # left of travel = away from the opening for this winding
    return out


def ribbon(pts, y, w, mat, off=0.0):
    """Flat band in the plane y (facing -Y) running outward from the outline by `off`..`off + w`."""
    N = _normals2(pts)
    verts = []
    for p, nv in zip(pts, N):
        verts.append((p[0] + nv.x * off, y, p[1] + nv.y * off))
        verts.append((p[0] + nv.x * (off + w), y, p[1] + nv.y * (off + w)))
    faces = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(pts) - 1)]
    nk.add(verts, faces, mat)
    return N


def _portal(w0, z0, zs, rc, ze, y0, y1, mat, seg):
    """The wall over the opening: a header from the arch to the entablature, with the arch's soffit."""
    pts = opening_outline(w0, z0, zs, rc, seg)
    arch = pts[1:-1]
    # front and back faces: each outline point joined to its projection on the header's top or side edge
    for y, flip in ((y0, False), (y1, True)):
        verts, faces = [], []
        for x, z in arch:
            verts.append((x, y, z))
            verts.append((x, y, ze))
        for i in range(len(arch) - 1):
            f = [2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]
            faces.append(f[::-1] if flip else f)
        nk.add(verts, faces, mat)
    # soffit
    verts = [(x, y0, z) for x, z in arch] + [(x, y1, z) for x, z in arch]
    n = len(arch)
    nk.add(verts, [[i, n + i, n + i + 1, i + 1] for i in range(n - 1)], A.MARBLE_SHADE)


def _column(x, y, zb, zt, r, shaft, cap, base_mat, seg):
    nk.box((r * 2.7, r * 2.7, 0.35), (x, y, zb), base_mat)
    nk.cyl(r * 1.25, 0.14, (x, y, zb + 0.35), cap, seg=seg, caps=False)
    nk.cyl(r, zt - zb - 1.05, (x, y, zb + 0.49), shaft, seg=seg, r2=r * 0.88, caps=False)
    nk.cyl(r * 0.98, 0.1, (x, y, zb + 0.49 + (zt - zb - 1.05) * 0.33), cap, seg=seg, caps=False)   # astragal
    nk.cyl(r * 0.88, 0.42, (x, y, zt - 0.56), cap, seg=seg, r2=r * 1.45, caps=False)              # bell of the capital
    for k in range(4):                                                                             # volutes
        a = PI / 4 + k * PI / 2
        bulb((x + math.cos(a) * r * 1.3, y + math.sin(a) * r * 1.3, zt - 0.25), 0.13, cap)
    nk.box((r * 3.0, r * 3.0, 0.14), (x, y, zt - 0.14), cap)


def _drape(x_out, x_top_in, x_tie, x_foot, ztop, zfloor, y, folds, rnd, mat, nu=11, nv=8, vt=0.58):
    """One side curtain, gathered to a tie-back: x_* are the outer edge and the inner edge at top/tie/floor."""
    verts = []
    ph = rnd.uniform(0, TAU)
    full = abs(x_out - x_top_in)
    for j in range(nv):
        v = j / (nv - 1)
        if v <= vt:
            t = math.sqrt(v / vt)
            xin = x_top_in + (x_tie - x_top_in) * t
        else:
            xin = x_tie + (x_foot - x_tie) * (v - vt) / (1 - vt)
        width = abs(x_out - xin)
        amp = 0.07 + 0.2 * max(0.0, 1 - width / max(full, 1e-3))
        for i in range(nu):
            u = i / (nu - 1)
            x = x_out + (xin - x_out) * u
            zt_ = ztop(x) if callable(ztop) else ztop
            z = zt_ - v * (zt_ - zfloor)
            verts.append((x, y - amp * math.sin(u * folds * PI + ph) - 0.05 * (1 - v), z))
    faces = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            a, b = j * nu + i, (j + 1) * nu + i
            f = [a, a + 1, b + 1, b]
            faces.append(f if x_out < x_top_in else f[::-1])
    nk.add(verts, faces, mat, None, True)


def _swag(xa, xb, ztop, sag, y, mat, trim, nu=9):
    verts = []
    for j, frac in enumerate((0.0, 0.55, 1.0)):
        for i in range(nu):
            u = i / (nu - 1)
            x = xa + (xb - xa) * u
            drop = sag * math.sin(u * PI) * frac + 0.12 * frac
            verts.append((x, y - 0.18 * math.sin(u * PI) * frac - 0.06 * math.sin(u * PI * 3) * frac, ztop - drop))
    faces = [[j * nu + i + 1, j * nu + i, (j + 1) * nu + i, (j + 1) * nu + i + 1] for j in range(2) for i in range(nu - 1)]
    nk.add(verts, faces, mat, None, True)
    nk.tube([verts[2 * nu + i] for i in range(nu)], 0.05, trim, sides=4)


def _shell(cx, y0, zc, a, b, lobes, depth, mat, trim, seg_mult, back_mat):
    """Scalloped, fluted gilt half-shell standing on the entablature, convex toward the audience."""
    nth = lobes * 3 * seg_mult // 1
    nth = max(lobes * 2, int(nth))
    rings = 4
    verts = [(cx, y0 - depth, zc)]
    rim = []
    for r in range(1, rings + 1):
        rho = r / rings
        for i in range(nth + 1):
            th = PI * i / nth
            s = 0.88 + 0.12 * abs(math.sin(lobes * th))
            fl = 0.82 + 0.18 * abs(math.sin(lobes * th))
            bul = depth * math.sqrt(max(0.0, 1 - rho * rho)) * fl
            p = (cx + a * rho * s * math.cos(th), y0 - bul, zc + b * rho * s * math.sin(th))
            verts.append(p)
            if r == rings:
                rim.append(p)
    faces = []
    for i in range(nth):
        faces.append([0, 1 + i + 1, 1 + i])
    for r in range(rings - 1):
        A0, B0 = 1 + r * (nth + 1), 1 + (r + 1) * (nth + 1)
        faces += [[A0 + i, A0 + i + 1, B0 + i + 1, B0 + i] for i in range(nth)]
    nk.add(verts, faces, mat, None, True)
    nk.add(verts, [f[::-1] for f in faces], back_mat, None, False)   # the back, seen from the rampart walk
    nk.tube(rim, 0.07, trim, sides=4)
    # flute ribs along the cusps, from the hinge out to the rim
    for k in range(1, lobes):
        th = PI * k / lobes
        pts = []
        for r in range(0, rings + 1):
            rho = max(r / rings, 0.12)
            bul = depth * math.sqrt(max(0.0, 1 - rho * rho)) * 0.82
            pts.append((cx + a * rho * 0.88 * math.cos(th), y0 - bul - 0.03, zc + b * rho * 0.88 * math.sin(th)))
        nk.tube(pts, 0.035, trim, sides=3)
    return rim


def _sunburst(cx, y0, zc, a, b, rays, mat, alt, trim):
    """Revue crown: a fan of alternating crimson and gilt rays."""
    n = rays * 2
    for i in range(n):
        t0, t1 = PI * i / n, PI * (i + 1) / n
        tm = (t0 + t1) / 2
        L = 1.0 if i % 2 == 0 else 0.86
        p0 = (cx, y0, zc)
        p1 = (cx + a * 0.25 * math.cos(t0), y0, zc + b * 0.25 * math.sin(t0))
        p2 = (cx + a * L * math.cos(tm), y0 - 0.05, zc + b * L * math.sin(tm))
        p3 = (cx + a * 0.25 * math.cos(t1), y0, zc + b * 0.25 * math.sin(t1))
        m = mat if i % 2 == 0 else alt
        nk.add([p1, p2, p3], [[0, 2, 1]], m)
        nk.add([p1, p2, p3], [[0, 1, 2]], m)
        nk.add([p0, p1, p3], [[0, 2, 1]], trim)
        nk.add([p0, p1, p3], [[0, 1, 2]], trim)
    nk.torus(a * 0.25, 0.08, (cx, y0 - 0.05, zc), trim, seg=16, sides=4, rot=(PI / 2, 0, 0), arc=PI)


def _crown(x, y, z, s, mat, jewel):
    """A small royal crown: band, five points with pearls, an orb and cross."""
    nk.cyl(0.42 * s, 0.32 * s, (x, y, z), mat, seg=10, r2=0.46 * s)
    for k in range(5):
        a = PI * (k + 0.5) / 5 - PI           # points across the front half
        px, py = x + math.cos(a) * 0.44 * s, y + math.sin(a) * 0.44 * s
        nk.cyl(0.09 * s, 0.38 * s, (px, py, z + 0.3 * s), mat, seg=4, r2=0.0)
        nk.sphere(0.06 * s, (px, py, z + 0.7 * s), jewel, seg=5, rings=3)
    nk.sphere(0.36 * s, (x, y, z + 0.38 * s), A.CRIMSON, seg=8, rings=5, scale=(1, 1, 0.8))
    nk.sphere(0.13 * s, (x, y, z + 0.78 * s), mat, seg=6, rings=4)
    nk.box((0.05 * s, 0.05 * s, 0.32 * s), (x, y, z + 0.88 * s), mat)
    nk.box((0.2 * s, 0.05 * s, 0.05 * s), (x, y, z + 1.04 * s), mat)


def _urn(x, y, z, s, mat, seg):
    nk.lathe([(0.18 * s, 0), (0.12 * s, 0.12 * s), (0.34 * s, 0.35 * s), (0.4 * s, 0.6 * s), (0.22 * s, 0.85 * s),
              (0.3 * s, 0.95 * s), (0.0, 1.0 * s)], (x, y, z), mat, seg=seg)
    nk.sphere(0.1 * s, (x, y, z + 1.08 * s), A.BULB, seg=5, rings=3)


def model(width=None, height=None, depth=None, opening=None, columns=2, lobes=None, openness=0.75, swags=0,
          floor_h=1.1, apron=1.5, foot_spacing=0.5, bulb_spacing=None, style="court", crown=None, pier_tops="urn",
          seed=3, lod=0):
    rnd = random.Random(seed)
    revue = style == "revue"
    crown = crown or ("fan" if revue else "shell")
    fan = crown == "fan"
    if fan:
        W = width or 24.0
        H = height or (floor_h + 17.0)
        D = depth or 9.0
        lobes = lobes or 10
        if opening is None and width is None:
            opening = (16.0, 10.0)
    else:
        W = width or 16.0
        H = height or 10.0
        D = depth or 2.5
        lobes = lobes or 9
    if bulb_spacing is None:
        bulb_spacing = 0.45 if revue else 0.0
    body = LACQUER if revue else A.MARBLE
    shade = LACQUER_DARK if revue else A.MARBLE_SHADE
    gilt = A.GILT
    sm = 1.0 if not lod else 0.6
    seg = A.segs(10, lod)
    yF, yB = -D / 2, D / 2
    col_r = 0.27 if W < 20 else 0.36
    pitch = col_r * 3.15
    if opening:
        W0, H0 = opening
    else:
        P = columns * pitch + 0.55                  # pier width grows with its columns
        W0 = W - 2 * P
        H0 = None
    P = (W - W0) / 2
    del _ROWS[:]
    out = {}

    # ---- stage floor and apron (front edge a shallow arc), footlights
    nk.box((W, D, floor_h), (0, 0, 0), shade)
    nk.box((W + 0.06, D + 0.06, 0.08), (0, 0, floor_h - 0.08), gilt)
    nk.box((W0 + 0.2, D - 0.1, 0.02), (0, 0.02, floor_h), "wood")
    if apron > 0:
        n = A.segs(14, lod)
        bulge = min(apron * 0.6, W0 * 0.08)
        front = [(-W0 / 2 + W0 * i / n, yF - (apron - bulge) - bulge * math.sin(PI * i / n)) for i in range(n + 1)]
        poly = front + [(W0 / 2, yF + 0.01), (-W0 / 2, yF + 0.01)]
        A.ngon_box([(x, y) for x, y in poly], 0, floor_h - 0.08, shade)
        A.ngon_box([(x, y) for x, y in poly], floor_h - 0.08, floor_h, "wood")
        nk.tube([(x, y - 0.03, floor_h - 0.05) for x, y in front], 0.06, gilt, sides=4)
        lip_y = yF - apron
        inset = [(x, y + 0.28) for x, y in front]
        nk.tube([(x, y, floor_h + 0.09) for x, y in inset], 0.05, gilt, sides=4)
        strip = []
        for (x, y) in inset:
            strip += [(x, y + 0.08, floor_h + 0.01), (x, y + 0.08, floor_h + 0.1)]
        nk.add(strip, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(inset) - 1)], A.FOOT)
        if foot_spacing > 0:
            bulb_row([(x, y + 0.14, floor_h + 0.1) for x, y in inset], foot_spacing, 0.075, A.FOOT)
        out["footlights"] = [(inset[0][0], inset[0][1], floor_h + 0.1), (inset[-1][0], inset[-1][1], floor_h + 0.1)]
    else:
        lip_y = yF
        out["footlights"] = []
    out["lip"] = (0.0, lip_y, floor_h)
    out["stage_floor"] = (0.0, (lip_y + yB) / 2, floor_h)

    if fan:
        _fan_front(out, W, H, D, W0, H0 or 10.0, P, columns, col_r, pitch, lobes, openness, swags, floor_h,
                   bulb_spacing, body, shade, gilt, rnd, seg, lod)
    else:
        _shell_front(out, W, H, D, W0, H0, P, columns, col_r, pitch, lobes, openness, swags, floor_h, bulb_spacing,
                     body, shade, gilt, rnd, seg, sm, lod, pier_tops, revue)
    out["bulb_rows"] = [list(r) for r in _ROWS]
    out["footprint"] = (round(W + 0.5, 2), round(D + apron + 0.2, 2))
    return out


def _piers(out, W, D, W0, P, ztop, columns, col_r, pitch, floor_h, bulb_spacing, body, shade, gilt, seg, yF):
    for sx in (-1, 1):
        xc = sx * (W / 2 - P / 2)
        nk.box((P, D, ztop), (xc, 0, 0), body)
        nk.box((P + 0.2, D + 0.2, 0.45), (xc, 0, 0), shade, bevel=0.05)
        nk.box((0.12, D - 0.4, ztop - floor_h - 0.8), (sx * (W0 / 2), 0, floor_h + 0.4), gilt)      # gilt reveal
        span = P - 0.55
        for i in range(columns):
            cx = sx * (W0 / 2 + 0.3 + (i + 0.5) * span / columns)
            _column(cx, yF - col_r - 0.08, floor_h, ztop, col_r, gilt, gilt, body, seg)
            if bulb_spacing > 0:
                bulb_row([(cx, yF - col_r * 2 - 0.14, floor_h + 0.8), (cx, yF - col_r * 2 - 0.14, ztop - 0.7)],
                         bulb_spacing * 1.6, 0.07)


def _shell_front(out, W, H, D, W0, H0, P, columns, col_r, pitch, lobes, openness, swags, floor_h, bulb_spacing,
                 body, shade, gilt, rnd, seg, sm, lod, pier_tops, revue):
    """Court form: piers, basket-arch portal, entablature, scalloped shell crest with a crown."""
    yF, yB = -D / 2, D / 2
    eh = 0.85
    if H0:
        zs = floor_h + H0
        ze = zs + 0.35
    else:
        ze = max(floor_h + 4.0, H * 0.63)
        zs = ze - 0.35
    zc = ze + eh
    rc = min(1.7, W0 * 0.15)
    _piers(out, W, D, W0, P, ze, columns, col_r, pitch, floor_h, bulb_spacing, body, shade, gilt, seg, yF)
    for sx in (-1, 1):
        xc = sx * (W / 2 - P / 2)
        ped_h = 0.75
        nk.box((P * 0.8, min(1.6, D * 0.6), ped_h), (xc, yF + 0.8, zc), body, bevel=0.05)
        nk.box((P * 0.85, min(1.7, D * 0.65), 0.12), (xc, yF + 0.8, zc + ped_h), gilt)
        top = (xc, yF + 0.8, zc + ped_h + 0.12)
        out.setdefault("pier_tops", []).append(top)
        if pier_tops == "urn":
            _urn(top[0], top[1], top[2], 1.3, gilt, A.segs(10, lod))
    aseg = A.segs(6, lod)
    _portal(W0, floor_h, zs, rc, ze, yF, yF + 0.6, body, aseg)
    outline = opening_outline(W0, floor_h, zs, rc, aseg)
    ribbon(outline, yF - 0.06, 0.34, gilt)
    nk.tube([(x, yF - 0.1, z) for x, z in outline], 0.08, gilt, sides=5)
    N = _normals2(outline)
    nk.tube([(x + nv.x * 0.36, yF - 0.1, z + nv.y * 0.36) for (x, z), nv in zip(outline, N)], 0.06, gilt, sides=4)
    if bulb_spacing > 0:
        bulb_row([(x + nv.x * 0.2, yF - 0.14, z + nv.y * 0.2) for (x, z), nv in zip(outline, N)], bulb_spacing)
    nk.sphere(0.55, (0, yF - 0.1, zs + 0.1), gilt, seg=8, rings=6, scale=(0.8, 0.3, 1.0))
    nk.sphere(0.36, (0, yF - 0.2, zs + 0.12), A.CRIMSON if not revue else gilt, seg=8, rings=5, scale=(0.7, 0.25, 0.95))
    out["opening"] = (round(W0, 2), round(zs - floor_h, 2))
    nk.box((W + 0.2, D + 0.1, 0.3), (0, 0, ze), body)
    nk.box((W + 0.1, D, 0.32), (0, 0, ze + 0.3), shade)
    nk.box((W + 0.5, D + 0.4, 0.23), (0, 0, ze + 0.62), gilt)
    for xx in _frange(-W / 2 + 0.6, W / 2 - 0.5, 1.1):
        bulb((xx, yF - 0.02, ze + 0.46), 0.13, gilt)
    if bulb_spacing > 0:
        bulb_row([(-W / 2 + 0.3, yF - 0.25, ze + 0.15), (W / 2 - 0.3, yF - 0.25, ze + 0.15)], bulb_spacing, 0.07)
        bulb_row([(-W / 2 + 0.3, yF - 0.28, ze + 0.85), (W / 2 - 0.3, yF - 0.28, ze + 0.85)], bulb_spacing, 0.07)
    a = W0 * 0.32
    b = max(1.2, H - zc - 0.75)
    y0 = yF + 0.55
    if revue:
        _sunburst(0, y0, zc, a, b, max(5, lobes), A.CRIMSON, LACQUER_DARK, gilt)
        rim = [(a * math.cos(t), y0 - 0.08, zc + b * math.sin(t)) for t in [PI * i / 40 for i in range(41)]]
        nk.tube(rim, 0.07, gilt, sides=4)
    else:
        rim = _shell(0, y0, zc, a, b, lobes, 0.85, gilt, gilt, sm, shade)
    if bulb_spacing > 0:
        bulb_row([Vector(p) + Vector((0, -0.1, 0.06)) for p in rim], bulb_spacing)
    for sx in (-1, 1):
        nk.torus(0.5, 0.09, (sx * (a + 0.35), y0 - 0.2, zc + 0.55), gilt, seg=A.segs(12, lod), sides=4,
                 rot=(PI / 2, 0, 0), arc=PI * 1.45, yaw=0 if sx > 0 else PI)
        nk.torus(0.32, 0.075, (sx * (a + 1.05), y0 - 0.2, zc + 0.3), gilt, seg=A.segs(10, lod), sides=4,
                 rot=(PI / 2, 0, 0), arc=PI * 1.3, yaw=PI if sx > 0 else 0)
        nk.tube([(sx * (a - 0.2), y0 - 0.3, zc + 0.05), (sx * (a + 0.8), y0 - 0.3, zc + 0.18),
                 (sx * (a + 1.6), y0 - 0.3, zc + 0.05)], 0.08, gilt, sides=4)
    _crown(0, y0 - 0.35, zc + b * 0.98 - 0.15, 1.2, gilt, A.BULB if revue else "marble")
    _curtains(out, W0, lambda x: zs - 0.05, floor_h, yF + 0.95, yB - 0.35, yF + 0.65, openness, swags, gilt, rnd, lod)
    nk.box((W0 + 0.2, 0.2, ze - floor_h), (0, yB - 0.1, floor_h), body)          # closed back wall
    out["height"] = round(max(H, zc + b + 1.1), 2)


def _curtains(out, W0, ztop, floor_h, yc, yback, yswag, openness, swags, gilt, rnd, lod):
    folds = max(6, int(W0 / 0.55))
    back = []
    nb = folds * 2
    for i in range(nb + 1):
        x = -W0 / 2 - 0.3 + (W0 + 0.6) * i / nb
        yy = yback - 0.12 * math.sin(i * PI / 2)
        back += [(x, yy, floor_h), (x, yy, ztop(max(-W0 / 2, min(W0 / 2, x))) + 0.3)]
    nk.add(back, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(nb)], A.CRIMSON, None, True)
    half = W0 / 2
    g = half * (0.14 + 0.86 * (1 - openness))
    for sx in (-1, 1):
        x_out = sx * (half + 0.35)
        x_tie = sx * (half - g)
        x_top_in = sx * max(0.0, half - (g + (half - g) * 0.6))
        x_foot = sx * (half - g * 1.25)
        _drape(x_out, x_top_in, x_tie, x_foot, lambda x: ztop(max(-half, min(half, x))), floor_h, yc,
               max(4, int(folds * 0.6)), rnd, A.CRIMSON, nu=A.segs(11, lod), nv=A.segs(8, lod))
        zt0 = ztop(x_tie)
        ztie = zt0 - 0.58 * (zt0 - floor_h)
        nk.torus(0.22, 0.05, (x_tie + sx * 0.15, yc - 0.15, ztie), gilt, seg=8, sides=4)
        nk.cyl(0.1, 0.4, (x_tie + sx * 0.05, yc - 0.3, ztie - 0.55), gilt, seg=6, r2=0.02)
    out["curtain_line"] = (0.0, yc, floor_h)
    n_sw = swags or max(3, int(round(W0 / 2.9)))
    sw = (W0 + 0.6) / n_sw
    for i in range(n_sw):
        xa = -W0 / 2 - 0.3 + i * sw
        za = ztop(max(-half, min(half, xa)))
        zb = ztop(max(-half, min(half, xa + sw)))
        _swag(xa, xa + sw, min(za, zb) + 0.05, min(1.3, sw * 0.38), yswag, A.CRIMSON, gilt, nu=A.segs(9, lod))
        if i:
            nk.cyl(0.11, 0.55, (xa, yswag - 0.15, za - 0.6), gilt, seg=6, r2=0.03)
            nk.sphere(0.1, (xa, yswag - 0.15, za - 0.02), gilt, seg=5, rings=3)


def _fan_front(out, W, H, D, W0, H0, P, columns, col_r, pitch, lobes, openness, swags, floor_h, bulb_spacing,
               body, shade, gilt, rnd, seg, lod):
    """Revue form: a band-shell. A fluted gold fan (crimson in the grooves, bulbs on every rib, a double bulb arch
    on its inner edge) frames an elliptic opening; a barrel hood runs back over the stage to the backdrop."""
    yF, yB = -D / 2, D / 2
    zsp = floor_h + H0 * 0.42                    # the arch springs here: piers stop, fan begins
    ai, bi = W0 / 2, floor_h + H0 - zsp           # inner ellipse = the opening's top
    ao, bo = W / 2, H - zsp                       # outer ellipse = the scalloped crest
    rec = min(2.2, D * 0.25)                      # the fan dishes back this far to the opening
    _piers(out, W, rec + 1.2, W0, P, zsp, columns, col_r, pitch, floor_h, bulb_spacing, body, shade, gilt, seg, yF)
    # stage-house side walls and back wall under the hood
    for sx in (-1, 1):
        nk.box((0.5, D - rec, zsp), (sx * (W0 / 2 + 0.25), (yF + rec + yB) / 2, 0), body)
    nseg, nr = 8, 6                               # segments across each lobe, rings from opening to crest
    nth = lobes * nseg

    def pt(th, rho):
        u = (th * lobes / PI) % 1.0                # position across the lobe, 0 and 1 at the creases
        if th >= PI - 1e-9:
            u = 1.0
        bump = math.sin(PI * u)
        s = 0.93 + 0.07 * math.sqrt(bump)          # each lobe ends in a round scallop
        rx = ai + (ao * s - ai) * rho
        rz = bi + (bo * s - bi) * rho
        # flute: a smooth concave channel down the lobe's middle, crisp ridge at the creases
        y = (yF + rec * (1 - rho) ** 1.3 - 0.45 * math.sin(PI * rho) + 0.32 * bump * math.sin(PI * min(1.0, rho * 1.15)))
        return (rx * math.cos(th), y, zsp + rz * math.sin(th))
    grid = [[pt(PI * i / nth, r / nr) for i in range(nth + 1)] for r in range(nr + 1)]
    # one patch per lobe (own vertices): smooth inside a lobe, creased between lobes. Gold dominates; crimson only
    # lines the bottom of each flute, inner two thirds (about 20 % of the face).
    for k in range(lobes):
        verts, gold, red = [], [], []
        for r in range(nr + 1):
            for i in range(nseg + 1):
                verts.append(grid[r][k * nseg + i])
        for r in range(nr):
            for i in range(nseg):
                a_, b_ = r * (nseg + 1) + i, (r + 1) * (nseg + 1) + i
                f = [a_, b_, b_ + 1, a_ + 1]
                (red if i in (3, 4) and r < nr * 0.7 else gold).append(f)
        nk.add(verts, gold, gilt, None, True)
        nk.add(verts, red, A.CRIMSON, None, True)
    # ribs at the creases, each studded with bulbs
    for k in range(lobes + 1):
        th = PI * k / lobes
        pts = [Vector(pt(th, r / nr)) + Vector((0, -0.1, 0)) for r in range(nr + 1)]
        nk.tube(pts, 0.12, gilt, sides=4)
        if bulb_spacing > 0:
            bulb_row([p + Vector((0, -0.14, 0)) for p in pts], bulb_spacing)
    rim = [Vector(p) + Vector((0, -0.05, 0)) for p in grid[nr]]
    nk.tube(rim, 0.12, gilt, sides=4)
    if bulb_spacing > 0:
        bulb_row([p + Vector((0, -0.16, 0.08)) for p in rim], bulb_spacing)
    # the closed back: a smooth quarter-dome from the scalloped crest down to the back wall (roof_red)
    yR = min(p[1] for p in grid[nr])
    nphi = A.segs(9, lod)
    dverts = []
    for j in range(nphi + 1):
        ph = (PI / 2) * j / nphi
        for i in range(nth + 1):
            th = PI * i / nth
            if j == 0:
                q = grid[nr][i]
                dverts.append((q[0], q[1] + 0.02, q[2]))
                continue
            dverts.append((ao * math.cos(th) * math.cos(ph), yR + (yB - yR) * math.sin(ph),
                           zsp + bo * math.sin(th) * math.cos(ph)))
    dfaces = [[j * (nth + 1) + i, j * (nth + 1) + i + 1, (j + 1) * (nth + 1) + i + 1, (j + 1) * (nth + 1) + i]
              for j in range(nphi) for i in range(nth)]
    nk.add(dverts, [f[::-1] for f in dfaces], "roof_red", None, True)
    for k in range(1, 4):                          # three gilt meridians with bulbs over the back
        th = PI * k / 4
        mer = [(ao * 1.01 * math.cos(th) * math.cos(PI / 2 * j / nphi), yR + (yB - yR) * math.sin(PI / 2 * j / nphi),
                zsp + bo * 1.01 * math.sin(th) * math.cos(PI / 2 * j / nphi)) for j in range(1, nphi + 1)]
        nk.tube(mer, 0.1, gilt, sides=4)
        if bulb_spacing > 0:
            bulb_row([Vector(p) * 1.0 + Vector((0, 0, 0.12)) for p in mer], bulb_spacing * 1.5)
    # the dome's skirt: its two base meridians carried down to the ground, closing the stage house
    for th in (0.0, PI):
        sk = []
        for j in range(nphi + 1):
            ph = (PI / 2) * j / nphi
            x_ = ao * math.cos(th) * math.cos(ph)
            y_ = yR + (yB - yR) * math.sin(ph)
            sk += [(x_, y_, 0.0), (x_, y_, zsp + 0.02)]
        fs = [[2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1] for j in range(nphi)]
        nk.add(sk, fs if th == 0.0 else [f[::-1] for f in fs], "roof_red")
        nk.tube([(p[0] * 1.005, p[1], zsp) for p in sk[1::2]], 0.1, gilt, sides=4)
    # the double bulb arch on the opening's edge, on a gilt band
    inner = [Vector(p) for p in grid[0]]
    nk.tube([p + Vector((0, -0.1, 0)) for p in inner], 0.16, gilt, sides=5)
    for off in (0.32, 0.62):
        ring = [Vector(((ai + off) * math.cos(PI * i / nth), 0, (bi + off) * math.sin(PI * i / nth))) for i in range(nth + 1)]
        pts = [Vector((q.x, pt(PI * i / nth, off / max(ao - ai, 1))[1] - 0.18, zsp + q.z)) for i, q in enumerate(ring)]
        nk.tube(pts, 0.05, gilt, sides=3)
        if bulb_spacing > 0:
            bulb_row([p + Vector((0, -0.08, 0)) for p in pts], bulb_spacing * 0.8)
    # the hood: an elliptic barrel from the fan's inner edge back to the back wall, crimson inside, red roof outside
    ne = A.segs(16, lod)
    y0 = yF + rec
    k_ = max(bi / bo, ai / ao)                     # the barrel must end inside the quarter-dome
    y1 = max(y0 + 1.5, yR + (yB - yR) * math.sqrt(max(0.0, 1 - k_ * k_)) - 0.4)
    ev = [(ai * math.cos(PI * i / 16), y1, zsp + bi * math.sin(PI * i / 16)) for i in range(17)]
    ev += [(-ai, y1, floor_h), (ai, y1, floor_h)]
    nk.add(ev + ev, [list(range(19)), list(range(37, 18, -1))], shade)  # end wall of the hood, both faces (own vertices)
    nb = max(2, int((y1 - y0) / 2.5))
    verts = []
    for j in range(nb + 1):
        y = y0 + (y1 - y0) * j / nb
        for i in range(ne + 1):
            th = PI * i / ne
            verts.append((ai * math.cos(th), y, zsp + bi * math.sin(th)))
    faces = [[j * (ne + 1) + i, j * (ne + 1) + i + 1, (j + 1) * (ne + 1) + i + 1, (j + 1) * (ne + 1) + i]
             for j in range(nb) for i in range(ne)]
    nk.add(verts, faces, A.CRIMSON, None, True)
    # gilt crest at the top of the fan
    _crown(0, yF - 0.3, H - 0.2, 1.6, gilt, A.BULB)
    out["opening"] = (round(W0, 2), round(bi + zsp - floor_h, 2))
    out["pier_tops"] = [(sx * (W / 2 - P / 2), yF + 0.6, zsp) for sx in (-1, 1)]
    _curtains(out, W0, lambda x: zsp + bi * math.sqrt(max(0.0, 1 - (x / ai) ** 2)) - 0.25, floor_h,
              y0 + 0.7, y1 - 0.3, y0 + 0.35, openness, swags, gilt, rnd, lod)
    out["height"] = round(H + 1.4, 2)


def _frange(a, b, step):
    n = max(1, int((b - a) / step) + 1)
    return [a + i * step for i in range(n)]


def build(x, y, z, yaw=0.0, scale=1.0, group=None, **opts):
    out, t = A.place(lambda: model(**opts), x, y, z, yaw, scale, False, group)
    res = A.anchors_to_world({k: v for k, v in out.items() if k not in ("footprint", "height", "opening")},
                             x, y, z, yaw, scale)
    res.update(footprint=tuple(round(v * scale, 2) for v in out["footprint"]), height=round(out["height"] * scale, 2),
               opening=tuple(round(v * scale, 2) for v in out["opening"]), tris=t)
    return res


if __name__ == "__main__":
    A.run_preview("proscenium", lambda: build(0, 0, 0), [
        ("court default 16x10", lambda x, y: build(x, y, 0)),
        ("12x8, 1 col, 7 lobes, closed", lambda x, y: build(x, y, 0, width=12, height=8, columns=1, lobes=7,
                                                             openness=0.0)),
        ("revue fan 24x18 (16x10 opening)", lambda x, y: build(x, y, 0, style="revue")),
        ("revue fan 16x12, 7 lobes, 1 col", lambda x, y: build(x, y, 0, style="revue", width=16, height=12,
                                                               depth=6, opening=(11, 7), lobes=7, columns=1)),
        ("court 22x13, 3 cols, 13 lobes, revue shell", lambda x, y: build(x, y, 0, width=22, height=13, columns=3,
                                                                          lobes=13, openness=1.0, apron=3,
                                                                          bulb_spacing=0.4)),
    ])
    if A.preview_dir():
        import bpy  # noqa: F401
        A.preview("proscenium_revue", A.preview_dir(), lambda: build(0, 0, 0, style="revue"), [])
