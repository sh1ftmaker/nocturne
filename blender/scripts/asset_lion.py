"""asset_lion: a seated gilt lion on a marble plinth (The Gilded Court; finding 16 of court_r1).

    build(x, y, z, yaw=0.0, scale=1.0, group=None, **opts) -> dict
    pair(cx, y, z, half_gap, yaw=0.0, scale=1.0, **opts)   -> (left dict, right dict), mirrored, heads to the axis

(x, y, z) = centre of the plinth's base (or of the lion's footprint without a plinth). Facing (nk convention):
yaw 0 = the lion looks SOUTH (-Y); yaw pi looks north. +X local is the viewer's right when facing the lion.

Parameters (ranges):
  scale        0.5..2.0   1.0 = 4.0 m long, 3.0 m tall lion (sejant); everything derives from it
  pose         "sejant" (seated upright, the sheet's lions) | "couchant" (lying, head raised, 4.6 m long, 2.3 m tall)
  head_turn    -0.8..0.8  radians; + turns the head toward local +X (viewer's right)
  mane_tufts   8..24      tufts in the ring round the face (silhouette spikiness)
  plinth_h     0..4       metres (0 = no plinth); default 2.5 as on the sheet
  plinth_w     1.8..4     plinth width (local X) at scale 1; default 2.6
  plinth_l     3.5..6     plinth length (local Y) at scale 1; default 4.6
  mirror       bool       mirror image (the right-hand lion of a pair)
  mat          material of the beast (default court_gilt); plinth stays marble with gilt bands
  seed, lod    seed jitters the mane; lod 1/2 thins segment counts
Returns {"footprint": (w, l), "height", "top_of_plinth": (x,y,z), "head": (x,y,z), "tris"}.
No colliders, marks or walk surfaces: the land adds collider_box(footprint) itself.
Triangles: about 2.0k (sejant, with plinth).
Preview: blender -b --factory-startup -P blender/scripts/asset_lion.py -- --preview <dir>
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import asset_common as A  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

PI, TAU = math.pi, math.tau

POSES = {
    # every point is local, lion units at scale 1: front -Y, base z 0
    "sejant": dict(
        torso=([(0, 1.45, 0.7), (0, 1.1, 1.0), (0, 0.55, 1.38), (0, 0.0, 1.78), (0, -0.38, 2.08)],
               [(0.5, 0.45), (0.8, 0.82), (0.72, 0.78), (0.66, 0.72), (0.56, 0.58)]),
        thigh=((0.6, 0.85, 0.72), (0.4, 0.95, 0.74)),
        hind=[(0.7, 1.55, 0.24), (0.72, 0.8, 0.16), (0.72, 0.02, 0.13)],
        fore=[(0.42, -0.3, 1.85), (0.45, -0.72, 1.12), (0.45, -1.02, 0.48), (0.45, -1.26, 0.15)],
        paw=[(0.45, -1.15, 0.13), (0.45, -1.8, 0.13)],
        neck=(0, -0.62, 0.0),
        head_off=(0, 0, 0),
        tail=[(0.3, 1.7, 0.55), (0.72, 1.75, 0.2), (1.02, 1.05, 0.14), (1.02, 0.3, 0.14), (0.96, -0.15, 0.18)],
    ),
    "couchant": dict(
        torso=([(0, 2.0, 0.55), (0, 1.55, 0.78), (0, 0.7, 0.92), (0, -0.1, 1.05), (0, -0.55, 1.3)],
               [(0.5, 0.42), (0.78, 0.72), (0.74, 0.74), (0.7, 0.74), (0.58, 0.6)]),
        thigh=((0.62, 1.45, 0.6), (0.38, 0.9, 0.6)),
        hind=[(0.74, 2.05, 0.2), (0.76, 1.3, 0.15), (0.76, 0.6, 0.13)],
        fore=[(0.42, -0.5, 0.95), (0.45, -0.85, 0.42), (0.45, -1.35, 0.18), (0.45, -1.8, 0.14)],
        paw=[(0.45, -1.75, 0.13), (0.45, -2.4, 0.13)],
        neck=(0, -0.75, 0.0),
        head_off=(0, -0.2, -0.62),
        tail=[(0.3, 2.25, 0.4), (0.7, 2.3, 0.16), (1.0, 1.7, 0.14), (1.0, 0.95, 0.14), (0.95, 0.55, 0.18)],
    ),
}


def _beast(pose, head_turn, tufts, mat, seed, lod):
    P = POSES[pose]
    rnd = random.Random(seed)
    s10, s12 = A.segs(10, lod), A.segs(12, lod)
    sp, rr = P["torso"]
    A.loft(sp, rr, mat, sides=s12)
    (tx, ty, tz), (rx, ry, rz) = P["thigh"]
    for sx in (-1, 1):
        nk.sphere(1.0, (sx * tx, ty, tz), mat, seg=s10, rings=7, scale=(rx, ry, rz))
        A.loft([(sx * a, b, c) for a, b, c in P["hind"]], [0.21, 0.17, (0.22, 0.13)], mat, sides=A.segs(7, lod))
        A.loft([(sx * a, b, c) for a, b, c in P["fore"]], [(0.36, 0.42), (0.28, 0.3), (0.21, 0.21), (0.22, 0.16)], mat,
               sides=A.segs(8, lod))
        A.loft([(sx * a, b, c) for a, b, c in P["paw"]], [(0.23, 0.14), (0.25, 0.12)], mat, sides=A.segs(7, lod))
        px, py, pz = P["paw"][1]
        for k in (-1, 0, 1):        # toes
            nk.sphere(0.085, (sx * px + k * 0.12, py - 0.02, pz + 0.02), mat, seg=5, rings=4)
        hx, hy, hz = P["hind"][2]
        for k in (-1, 0, 1):
            nk.sphere(0.075, (sx * hx + k * 0.1, hy - 0.12, hz), mat, seg=5, rings=4)
    A.loft(P["tail"], [0.085, 0.075, 0.07, 0.065, 0.06], mat, sides=5, caps=False)
    ex, ey, ez = P["tail"][-1]
    nk.sphere(0.15, (ex, ey - 0.08, ez + 0.02), mat, seg=6, rings=5, scale=(1, 1.4, 1))

    # head + mane, built in sejant coordinates, shifted by the pose's head offset, then turned at the neck
    with A.capture() as head:
        _head(tufts, mat, rnd, lod)
    ox, oy, oz = P["head_off"]
    nx, ny, _ = P["neck"]
    M = Matrix.Translation((nx, ny, 0)) @ Matrix.Rotation(head_turn, 4, "Z") @ Matrix.Translation((-nx, -ny, 0)) \
        @ Matrix.Translation((ox, oy, oz))
    A.emit(head, M)
    f = M @ Vector(FACE)
    return tuple(f)


FACE = (0.0, -1.02, 2.45)


def _head(tufts, mat, rnd, lod):
    fx, fy, fz = FACE
    phase = rnd.uniform(0, TAU)
    # the mane: a heavy wavy hood wrapped round neck and shoulders, falling to a bib on the chest
    A.loft([(0, -0.5, 1.3), (0, -0.52, 1.75), (0, -0.5, 2.25), (0, -0.44, 2.7), (0, -0.36, 3.0), (0, -0.3, 3.08)],
           [(0.55, 0.5), (0.84, 0.78), (0.95, 0.86), (0.86, 0.74), (0.55, 0.45), (0.12, 0.1)], mat,
           sides=A.segs(14, lod), up=(0, 1, 0),
           mod=lambda i, j, a: 1.0 + 0.09 * math.cos(9 * a + phase + i * 1.7) * (1 if 0 < i < 5 else 0.4))
    # locks: flat wavy tresses hanging down and out round the back and sides (not across the face)
    n = tufts
    for k in range(n):
        a = -PI / 2 + (k + 0.5) / n * TAU          # 0 = local +X; the face is at -PI/2 (front)
        off = abs(((a + PI / 2 + PI) % TAU) - PI)    # angular distance from the front
        if off < 0.75:
            continue
        ca, sa = math.cos(a), math.sin(a)
        for layer, (z0, R, ln) in enumerate(((2.8, 0.74, 0.95), (2.3, 0.86, 0.9))):
            j = rnd.uniform(-0.06, 0.06)
            base = Vector((ca * R * 0.95, -0.47 + sa * R * 0.85, z0 + j))
            mid = base + Vector((ca * 0.22, sa * 0.2, -ln * 0.45))
            tip = base + Vector((ca * 0.3, sa * 0.28, -ln)) + Vector((rnd.uniform(-0.08, 0.08), 0, 0))
            A.loft([base, mid, tip], [(0.3, 0.1), (0.26, 0.09), (0.03, 0.02)], mat, sides=4, caps=False,
                   up=(ca, sa, 0), smooth=True)
    # the ruff round the face: short lobes radiating in the face plane, from cheek to cheek over the brow
    m = max(7, n // 2 + 3)
    for k in range(m):
        a = -0.35 + k / (m - 1) * (PI + 0.7)          # from below one cheek, over the top, to the other
        ca, sa = math.cos(a), math.sin(a)
        base = Vector((fx + ca * 0.55, fy + 0.1, fz + sa * 0.55))
        tip = Vector((fx + ca * 1.0, fy + 0.3, fz + sa * 0.95))
        A.loft([base, (base + tip) / 2, tip], [(0.22, 0.11), (0.19, 0.1), (0.03, 0.03)], mat, sides=4, caps=False,
               up=(0, -1, 0))
    # under-chin beard falling onto the bib
    A.loft([(fx, fy + 0.05, fz - 0.4), (fx, fy + 0.02, fz - 0.75), (fx, fy + 0.12, fz - 1.05)],
           [(0.3, 0.16), (0.26, 0.14), (0.05, 0.05)], mat, sides=5, caps=False)
    s10 = A.segs(10, lod)
    with A.capture() as face:        # the face, modelled at unit size round FACE and enlarged a little
        nk.sphere(0.41, (fx, fy, fz + 0.05), mat, seg=s10, rings=7, scale=(1.0, 1.0, 0.9))            # cranium
        A.loft([(fx, fy - 0.1, fz + 0.12), (fx, fy - 0.4, fz + 0.02), (fx, fy - 0.6, fz - 0.06)],
               [(0.2, 0.14), (0.16, 0.12), (0.12, 0.1)], mat, sides=6)                                  # nose bridge
        A.loft([(fx, fy - 0.12, fz - 0.1), (fx, fy - 0.42, fz - 0.15), (fx, fy - 0.62, fz - 0.2)],
               [(0.34, 0.28), (0.29, 0.24), (0.21, 0.17)], mat, sides=s10)                               # muzzle
        nk.sphere(0.12, (fx, fy - 0.64, fz - 0.06), mat, seg=6, rings=4, scale=(1.4, 0.8, 0.7))         # nose
        nk.sphere(0.17, (fx, fy - 0.4, fz - 0.38), mat, seg=6, rings=5, scale=(1, 1, 0.7))              # chin
        for sx in (-1, 1):
            nk.sphere(0.13, (fx + sx * 0.18, fy - 0.3, fz + 0.17), mat, seg=6, rings=4, scale=(1.2, 1, 0.6))   # brow
            nk.sphere(0.055, (fx + sx * 0.17, fy - 0.37, fz + 0.07), "marble_dark", seg=5, rings=3)            # eye
            nk.sphere(0.15, (fx + sx * 0.15, fy - 0.53, fz - 0.2), mat, seg=6, rings=4)                      # whisker pad
            nk.cyl(0.14, 0.22, (fx + sx * 0.34, fy + 0.1, fz + 0.36), mat, seg=5, r2=0.0)                    # ear
    k = 1.2
    A.emit(face, Matrix.Translation((fx, fy - 0.12, fz)) @ Matrix.Scale(k, 4) @ Matrix.Translation((-fx, -fy, -fz)))


def _aim(d):
    """rot=(rx, ry, rz) for nk primitives that turns +Z onto direction d."""
    d = d.normalized()
    q = Vector((0, 0, 1)).rotation_difference(d)
    e = q.to_euler("XYZ")
    # nk applies Rz @ Ry @ Rx: equivalent to an XYZ euler
    return (e.x, e.y, e.z)


def _plinth(w, l, h, cy):
    """Marble pedestal: moulded base, die with gilt-framed panels, cornice. Base centre (0, cy, 0)."""
    nk.box((w + 0.5, l + 0.5, 0.3), (0, cy, 0), A.MARBLE_SHADE, bevel=0.05)
    nk.box((w + 0.3, l + 0.3, 0.2), (0, cy, 0.3), A.MARBLE, bevel=0.06)
    dh = h - 0.85
    nk.box((w, l, dh), (0, cy, 0.5), A.MARBLE)
    # gilt panel frames on the four faces
    for sy in (-1, 1):
        y = cy + sy * (l / 2 + 0.01)
        _frame_rect((0, y), w - 0.5, dh - 0.5, 0.5 + 0.25, axis="x", out=sy)
    for sx in (-1, 1):
        _frame_rect((sx * (w / 2 + 0.01), cy), l - 0.6, dh - 0.5, 0.5 + 0.25, axis="y", out=sx)
    nk.box((w + 0.25, l + 0.25, 0.12), (0, cy, 0.5 + dh), A.GILT)
    nk.box((w + 0.45, l + 0.45, 0.23), (0, cy, 0.62 + dh), A.MARBLE, bevel=0.06)


def _frame_rect(c, a, b, z0, axis, out):
    t = 0.07
    cx, cy = c
    if axis == "x":
        nk.box((a, t, t), (cx, cy, z0), A.GILT)
        nk.box((a, t, t), (cx, cy, z0 + b - t), A.GILT)
        for s in (-1, 1):
            nk.box((t, t, b), (cx + s * (a / 2 - t / 2), cy, z0), A.GILT)
        nk.box((a - 0.2, 0.04, b - 0.2), (cx, cy, z0 + 0.1), A.MARBLE_SHADE)
    else:
        nk.box((t, a, t), (cx, cy, z0), A.GILT)
        nk.box((t, a, t), (cx, cy, z0 + b - t), A.GILT)
        for s in (-1, 1):
            nk.box((t, t, b), (cx, cy + s * (a / 2 - t / 2), z0), A.GILT)
        nk.box((0.04, a - 0.2, b - 0.2), (cx, cy, z0 + 0.1), A.MARBLE_SHADE)


def model(pose="sejant", head_turn=0.25, mane_tufts=14, plinth_h=2.5, plinth_w=2.6, plinth_l=4.6, mat=None,
          seed=1, lod=0):
    """Local model (origin = plinth base centre, front -Y). Returns local anchors."""
    mat = mat or A.GILT
    P = POSES[pose]
    ys = [p[1] for p in P["torso"][0]] + [P["paw"][1][1], P["tail"][0][1]]
    cy = (min(ys) + max(ys)) / 2
    h = max(0.0, plinth_h)
    if h > 0:
        _plinth(plinth_w, plinth_l, h, 0.0)
        with A.capture() as beast:
            face = _beast(pose, head_turn, mane_tufts, mat, seed, lod)
        A.emit(beast, Matrix.Translation((0, -cy, h)))
        face = (face[0], face[1] - cy, face[2] + h)
    else:
        with A.capture() as beast:
            face = _beast(pose, head_turn, mane_tufts, mat, seed, lod)
        A.emit(beast, Matrix.Translation((0, -cy, 0)))
        face = (face[0], face[1] - cy, face[2])
    top = 3.1 + P["head_off"][2] + h
    return {"footprint": (max(plinth_w + 0.5, 2.2) if h else 2.2, max(plinth_l + 0.5, 4.0) if h else 4.0),
            "height": round(top, 2), "top_of_plinth": (0.0, 0.0, h), "head": face}


def build(x, y, z, yaw=0.0, scale=1.0, group=None, mirror=False, **opts):
    out, t = A.place(lambda: model(**opts), x, y, z, yaw, scale, mirror, group)
    res = {"footprint": tuple(round(v * scale, 2) for v in out["footprint"]), "height": round(out["height"] * scale, 2),
           "top_of_plinth": A.to_world(out["top_of_plinth"], x, y, z, yaw, scale, mirror),
           "head": A.to_world(out["head"], x, y, z, yaw, scale, mirror), "tris": t}
    return res


def pair(cx, y, z, half_gap, yaw=0.0, scale=1.0, group=None, **opts):
    """Two lions at local x = -half_gap / +half_gap round (cx, y), mirrored, both heads turned toward the axis."""
    c, s = math.cos(yaw), math.sin(yaw)
    L = build(cx - c * half_gap, y - s * half_gap, z, yaw, scale, group, mirror=False, **opts)
    R = build(cx + c * half_gap, y + s * half_gap, z, yaw, scale, group, mirror=True, **opts)
    return L, R


if __name__ == "__main__":
    A.run_preview("lion", lambda: build(0, 0, 0), [
        ("default sejant", lambda x, y: build(x, y, 0)),
        ("mirrored, head -0.5", lambda x, y: build(x, y, 0, mirror=True, head_turn=0.5)),
        ("couchant, low plinth", lambda x, y: build(x, y, 0, pose="couchant", plinth_h=1.2, plinth_l=5.2, head_turn=0)),
        ("scale 0.6, no plinth, 22 tufts", lambda x, y: build(x, y, 0, scale=0.6, plinth_h=0, mane_tufts=22)),
        ("scale 1.4, tall plinth", lambda x, y: build(x, y, 0, scale=1.4, plinth_h=3.2, head_turn=-0.3, seed=4)),
    ])
