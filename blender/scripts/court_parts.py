"""Helpers for build_court.py (THE GILDED COURT). Nothing here builds anything on import.

  legacy()            the old court script loaded as a library: its sculpting helpers (horse, swan, stall,
                      dress_shop, board, adults_banner, fountain, lectern ...) build on the old flat ground
  placed(z, fn, ...)  run one of those helpers and lift what it made to height z (marks and colliders too)
  take_to(...)        Capture.take() phrased as "this old point goes to that new point, turned by yaw"
  arch_wall(...)      a wall with arched openings (doors, windows with sills)
  lantern, plaque, face_trim, crenels: small set dressing used all over the land
"""
import importlib.util
import math
import os

import nk
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PI, TAU = math.pi, math.tau
_legacy = None


def legacy():
    global _legacy
    if _legacy is None:
        spec = importlib.util.spec_from_file_location("legacy_court_lib", os.path.join(HERE, "legacy", "build_court.py"))
        _legacy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_legacy)
    return _legacy


def placed(z, fn, *a, **kw):
    """Call a helper that builds at z=0 and lift everything it emitted (geometry, marks, colliders) by z."""
    n0 = {k: len(b["v"]) for k, b in nk._buckets.items()}
    m0 = len(nk._manifest)
    out = fn(*a, **kw)
    for k, b in nk._buckets.items():
        for v in b["v"][n0.get(k, 0):]:
            v.z += z
    for m in nk._manifest[m0:]:
        m["pos"][1] = round(m["pos"][1] + z, 3)
        if m["kind"] == "COLLIDER":
            p = m["props"]
            p["y0"] = round(p.get("y0", -1.0) + z, 2)
            p["y1"] = round(p.get("y1", 7.0) + z, 2)
    return out


def take_to(cap, region, old, new, yaw=0.0, z=0.0, **kw):
    """cap.take(region) so that the old point `old` lands on `new` after turning by `yaw` about the region centre."""
    if len(region) == 3:
        cx, cy = region[0], region[1]
    else:
        cx, cy = (region[0] + region[1]) / 2, (region[2] + region[3]) / 2
    c, s = math.cos(yaw), math.sin(yaw)
    dx, dy = old[0] - cx, old[1] - cy
    px, py = cx + c * dx - s * dy, cy + s * dx + c * dy
    return cap.take(region, (new[0] - px, new[1] - py, z), yaw=yaw, **kw)


def arch_wall(a, b, z0, z1, mat, thick=0.5, doors=(), seg=10, trim=None, collide=True, sill=None):
    """A wall from a to b (2D) between heights z0 and z1 with arched openings.
    doors = [(distance from a to the opening's centre, width, height of the jambs, sill height or 0)].
    The front (the face on the right-hand side walking a -> b) is at -thick/2."""
    ax, ay = a
    L = math.hypot(b[0] - ax, b[1] - ay)
    ux, uy = (b[0] - ax) / L, (b[1] - ay) / L
    nx, ny = -uy, ux
    h = thick / 2
    yaw = math.atan2(ux, -uy) + PI / 2

    def P(u, t, z):
        return (ax + ux * u + nx * t, ay + uy * u + ny * t, z)

    def slab(u0, u1, za, zb, m=mat, solid=True):
        if u1 - u0 < 1e-3 or zb - za < 1e-3:
            return
        v = [P(u0, -h, za), P(u1, -h, za), P(u1, h, za), P(u0, h, za), P(u0, -h, zb), P(u1, -h, zb), P(u1, h, zb), P(u0, h, zb)]
        nk.add(v, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], m)
        if collide and solid:
            c = P((u0 + u1) / 2, 0, 0)
            nk.collider_box(c[0], c[1], u1 - u0, thick, yaw, z0=za - 0.6, z1=zb + 0.3)
    u = 0.0
    for d in sorted(doors):
        uc, w, spring = d[0], d[1], d[2]
        sl = d[3] if len(d) > 3 else 0.0
        r = w / 2
        slab(u, uc - r, z0, z1)
        zs = z0 + spring
        pts = [(uc - r * math.cos(PI * i / seg), zs + r * math.sin(PI * i / seg)) for i in range(seg + 1)]
        for (u0, za), (u1, zb) in zip(pts, pts[1:]):
            nk.add([P(u0, -h, za), P(u1, -h, zb), P(u1, -h, z1), P(u0, -h, z1)], [[0, 1, 2, 3]], mat)
            nk.add([P(u0, h, za), P(u1, h, zb), P(u1, h, z1), P(u0, h, z1)], [[3, 2, 1, 0]], mat)
            nk.add([P(u0, -h, za), P(u0, h, za), P(u1, h, zb), P(u1, -h, zb)], [[0, 1, 2, 3]], trim or mat)
        for uu, order in ((uc - r, [0, 1, 2, 3]), (uc + r, [3, 2, 1, 0])):
            nk.add([P(uu, -h, z0), P(uu, h, z0), P(uu, h, zs), P(uu, -h, zs)], [order], trim or mat)
        nk.add([P(uc - r, -h, z1), P(uc + r, -h, z1), P(uc + r, h, z1), P(uc - r, h, z1)], [[0, 1, 2, 3]], mat)
        if sl:
            slab(uc - r, uc + r, z0, z0 + sl, sill or mat)
        u = uc + r
    slab(u, L, z0, z1)


def lantern(pos, s=1.0):
    """The park's little gold lantern (same shape as the hub's gate piers)."""
    x, y, z = pos
    nk.cyl(0.22 * s, 0.1 * s, (x, y, z), "gold", seg=8)
    nk.cyl(0.17 * s, 0.42 * s, (x, y, z + 0.1 * s), "bulb", seg=6, r2=0.24 * s, caps=False)
    nk.cyl(0.34 * s, 0.3 * s, (x, y, z + 0.52 * s), "gold", seg=8, r2=0.04)
    nk.sphere(0.07 * s, (x, y, z + 0.88 * s), "gold", seg=6, rings=4)


def pier(x, y, z, h=3.0, w=0.9, mat="marble", lamp=1.2, light=None):
    """A square pier with a gold cap and a lantern on top."""
    nk.box((w, w, h), (x, y, z), mat, bevel=0.06)
    nk.box((w + 0.16, w + 0.16, 0.14), (x, y, z + h), "gold", bevel=0.03)
    if lamp:
        lantern((x, y, z + h + 0.14), lamp)
    if light:
        nk.light((x, y, z + h + 0.8), "#ffc477", light, 11)


def plaque(text, pos, yaw, w=2.2, h=0.42, sub="", style="gold", back="marble_dark"):
    """A small framed sign on a wall or a rail. pos = centre of its face."""
    f = Vector((math.sin(yaw), -math.cos(yaw), 0))
    r = Vector((math.cos(yaw), math.sin(yaw), 0))
    p = Vector(pos)
    c = p - f * 0.05
    nk.box((w + 0.16, 0.06, h + 0.14), (c.x, c.y, c.z - h / 2 - 0.07), back, yaw=yaw)
    pts = [p + r * (sx * (w / 2 + 0.05)) + Vector((0, 0, sz * (h / 2 + 0.05))) - f * 0.01
           for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    nk.tube(pts, 0.022, "gold", sides=4, closed=True)
    nk.sign(text, tuple(p + f * 0.012), yaw, w, h, style=style, sub=sub)


def post_plaque(text, x, y, z, yaw, w=2.0, h=0.4, sub="", style="gold"):
    """A plaque on a short gilt post (for places with no wall to hang it on)."""
    nk.cyl(0.045, 1.15, (x, y, z), "gold", seg=6)
    nk.cyl(0.16, 0.06, (x, y, z), "marble_dark", seg=8)
    plaque(text, (x + math.sin(yaw) * 0.06, y - math.cos(yaw) * 0.06, z + 1.3), yaw, w, h, sub=sub, style=style)
    nk.collider_circle(x, y, 0.2, z0=z - 0.5, z1=z + 2.0)


def face_trim(a, b, z0, z1, out, pil=4.0, plinth="marble", cornice="marble", line="gold", pil_mat="marble"):
    """Dress a bare retaining face: a plinth course, a cornice with a gold line and pilasters.
    a, b = ends of the face (2D), out = unit normal pointing away from the wall."""
    ox, oy = out
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 0.5:
        return

    def seg(t, zb, zt, m):
        p = (a[0] + ox * t / 2, a[1] + oy * t / 2, 0)
        q = (b[0] + ox * t / 2, b[1] + oy * t / 2, 0)
        nk._wall_seg(p, q, t, zb, zb, zt, zt, m)
    seg(0.24, z0 - 0.1, z0 + 0.55, plinth)
    seg(0.30, z1 - 0.34, z1 - 0.1, cornice)
    seg(0.36, z1 - 0.1, z1 - 0.03, line)
    n = max(1, int(round(L / pil)))
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    yaw = math.atan2(ux, -uy) + PI / 2
    for k in range(n + 1):
        t = L * k / n
        x, y = a[0] + ux * t + ox * 0.09, a[1] + uy * t + oy * 0.09
        nk.box((0.5, 0.18, z1 - z0 - 0.35), (x, y, z0), pil_mat, yaw=yaw)


def crenels(a, b, z, h=0.9, mat="stone_castle", cap="marble", step=1.9, thick=0.42, collide=True):
    """A battlemented parapet from a to b (2D) standing at height z."""
    nk.wall([a, b], h, mat, thick, cap=cap, z=z, sink=0.2, occlude=False, collide=collide)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(L / step))
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    yaw = math.atan2(ux, -uy) + PI / 2
    for k in range(n):
        t = (k + 0.5) * L / n
        nk.box((L / n * 0.5, thick, 0.4), (a[0] + ux * t, a[1] + uy * t, z + h + 0.1), mat, yaw=yaw)
        nk.box((L / n * 0.5 + 0.08, thick + 0.08, 0.07), (a[0] + ux * t, a[1] + uy * t, z + h + 0.5), cap, yaw=yaw)


def ribbon(a, b, sag=0.3, w=0.16, mat="velvet_red", n=8, twist=0.0):
    """A flat ribbon hanging between two 3D points."""
    a, b = Vector(a), Vector(b)
    pts = []
    for k in range(n + 1):
        t = k / n
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        pts.append(p)
    v, f = [], []
    for k, p in enumerate(pts):
        v += [p + Vector((0, 0, w / 2)), p - Vector((0, 0, w / 2))]
    for k in range(n):
        f.append([2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2])
        f.append([2 * k + 2, 2 * k + 3, 2 * k + 1, 2 * k])
    nk.add(v, f, mat)


def bow(pos, yaw=0.0, s=1.0, mat="velvet_red"):
    """A tied ribbon bow with two tails (Ribbon Rail, the Pocket's curtain ties)."""
    M = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(yaw, 4, "Z")
    for sx in (-1, 1):
        nk.add([M @ Vector((0, 0, 0)), M @ Vector((sx * 0.2 * s, 0, 0.1 * s)), M @ Vector((sx * 0.2 * s, 0, -0.06 * s))],
               [[0, 1, 2], [2, 1, 0]], mat)
        nk.add([M @ Vector((0, 0, 0)), M @ Vector((sx * 0.1 * s, 0.01, -0.36 * s)), M @ Vector((sx * 0.02 * s, 0.01, -0.3 * s))],
               [[0, 1, 2], [2, 1, 0]], mat)
    nk.box((0.06 * s, 0.05 * s, 0.07 * s), M @ Vector((0, 0, -0.035 * s)), "gold", yaw=yaw)
