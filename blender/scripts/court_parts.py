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

# the land's own materials: a bright, barely metallic gold that reads gold against a night sky (full metal
# reflects the dark sky and turns brown), a pale stone for the curtain walls, pale rock for the crag
GILT = nk.mat_def("court_gilt", "#f2c45c", rough=0.38, metal=0.2, emit="#d99a2a", strength=0.35)
IVORY = nk.mat_def("court_ivory", "#e8dccb", rough=0.75)
ROCK = nk.mat_def("court_rock", "#a9a1b0", rough=0.9)
PINE = nk.mat_def("court_pine", "#1f3a2c", rough=0.9)
CARPET = nk.mat_def("court_carpet", "#a3122a", rough=0.85)
# round 3: pale warm paving everywhere a guest walks, amber lantern glass that stays readable (no white bloom
# disc), dark cypress, a pale crag rock with a faint warm catch-light
def _lib(family, pattern, fallback):
    """A material of the shared library (docs/materials/AUTHORING.md) by its plain name."""
    try:
        import nkmat
        return nkmat.get(family, land="court", pattern=pattern)
    except Exception:
        return nk.mat_def(f"{family}_court_{pattern}", fallback, rough=0.5)


CHECKER = _lib("marble", "checker", "#e9dcc4")     # terrace fields: cream and warm-inlay squares
BORDER = _lib("marble", "border", "#efe2cb")       # the band along every face, wall and kerb
PAVING = BORDER
LAMP_GLASS = nk.mat_def("court_amber_glass", "#ffcf8a", rough=0.4, emit="#ffa850", strength=1.2)   # < 1.5: no bloom
CYPRESS = nk.mat_def("court_cypress", "#17301f", rough=0.95)
HEDGE = nk.mat_def("court_hedge", "#22482c", rough=0.95)
DOME_GLASS = nk.mat_def("court_amber_glass_dome", "#b5781c", rough=0.22, metal=0.35, emit="#c98420", strength=1.1)  # opaque gold glazing, no bloom
NICHE = nk.mat_def("court_window_niche", "#ffd9a0", rough=0.5, emit="#ffb860", strength=2.2)


def asset(name):
    """A hero asset module (docs/maps/ASSETS.md) if it exists yet, else None: every call site below falls back
    to the land's own primitive version, so swapping one in is automatic."""
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


BULB_PTS = []


def bulb(pos, s=1.0, group=None):
    """A small warm bulb (an 8-triangle bead, a closed island of `bulb` so the lighting gives it a halo): what makes
    every balustrade pier, merlon and arch glow. No light of its own."""
    x, y, z = pos
    r = 0.13 * s
    z += r
    if group is None:
        BULB_PTS.append((x, y, z, s))        # a BULBS mark at the end of the build (nklight), never a mesh
        return
    v = [(x + r, y, z), (x - r, y, z), (x, y + r, z), (x, y - r, z), (x, y, z + r * 1.3), (x, y, z - r)]
    nk.add(v, [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]], "bulb", group)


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
    nk.cyl(0.17 * s, 0.42 * s, (x, y, z + 0.1 * s), LAMP_GLASS, seg=6, r2=0.24 * s, caps=False)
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


def face_trim(a, b, z0, z1, out, pil=4.0, plinth="marble", cornice="marble", line="gold", pil_mat="marble", lift=0.0):
    """Dress a bare retaining face: a plinth course, a cornice with a gold line and pilasters.
    a, b = ends of the face (2D), out = unit normal pointing away from the wall. `lift` raises the plinth, cornice and
    line by that much: the caller gives faces running one way a small lift so that, where two faces meet at a
    corner, their overlapping courses are not in one plane (z-fighting). Pilasters keep half their width off
    the ends for the same reason."""
    ox, oy = out
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 0.5:
        return

    def seg(t, zb, zt, m):
        p = (a[0] + ox * t / 2, a[1] + oy * t / 2, 0)
        q = (b[0] + ox * t / 2, b[1] + oy * t / 2, 0)
        nk._wall_seg(p, q, t, zb, zb, zt, zt, m)
    seg(0.24, z0 - 0.1 + lift, z0 + 0.55 + lift, plinth)
    seg(0.30, z1 - 0.34 + lift, z1 - 0.1 + lift, cornice)
    seg(0.36, z1 - 0.1 + lift, z1 - 0.03 + lift, line)
    n = max(1, int(round(L / pil)))
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    yaw = math.atan2(ux, -uy) + PI / 2
    for k in range(n + 1):
        t = 0.26 + max(L - 0.52, 0.0) * k / n
        x, y = a[0] + ux * t + ox * 0.09, a[1] + uy * t + oy * 0.09
        nk.box((0.5, 0.18, z1 - z0 - 0.35), (x, y, z0), pil_mat, yaw=yaw)


def arcade_inset(length, bay):
    """How far in from each end of a face the first and the last niche surround of blind_arcade(length, bay) begin."""
    n = max(1, int(round(length / bay)))
    return max(0.0, length / n * 0.225 - 0.18)


def wall_guard(a, b, out, depth, z0, z1, inset=0.0):
    """Collider `depth` m deep along the face a-b on its `out` side (2D unit normal), between heights z0 and z1: whatever
    a face wears (plinth, pilasters, niche surrounds) is solid to walkers as well as drawn. `inset` keeps the collider that far
    off both ends (where the surrounds of a blind arcade begin): a collider that reaches past what is drawn is an invisible wall."""
    ox, oy = out
    L_ = math.hypot(b[0] - a[0], b[1] - a[1])
    if inset > 0 and L_ > 2 * inset + 0.3:
        ux, uy = (b[0] - a[0]) / L_, (b[1] - a[1]) / L_
        a = (a[0] + ux * inset, a[1] + uy * inset)
        b = (b[0] - ux * inset, b[1] - uy * inset)
        L_ -= 2 * inset
    mx, my = (a[0] + b[0]) / 2 + ox * depth / 2, (a[1] + b[1]) / 2 + oy * depth / 2
    nk.collider_box(mx, my, L_, depth, math.atan2(b[1] - a[1], b[0] - a[0]), z0=z0, z1=z1)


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


# =====================================================================================================
# New geometry for the terraced court (v3): pavilions, the carousel rotunda, the water stair, lions,
# angels, statues, braziers, banners, drum towers, balustrades. All world coordinates, base-centred.
# =====================================================================================================
def _yaw_of(dx, dy):
    """yaw of something whose FRONT faces the direction (dx, dy)."""
    return math.atan2(dx, -dy)


def balus(a, b, z, mat="marble", cap="gold", spacing=0.75, post=4.0, collide=True, h=1.0, bulbs=True):
    """A marble balustrade from a to b (2D) standing at height z: plinth, square balusters, handrail, piers."""
    L_ = math.hypot(b[0] - a[0], b[1] - a[1])
    if L_ < 0.3:
        return
    ux, uy = (b[0] - a[0]) / L_, (b[1] - a[1]) / L_
    yaw = math.atan2(uy, ux)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    nk.box((L_, 0.34, 0.16), (mx, my, z), mat, yaw=yaw)
    nk.box((L_ + 0.06, 0.36, 0.13), (mx, my, z + h - 0.13), mat, yaw=yaw)
    nk.box((L_ + 0.06, 0.12, 0.04), (mx, my, z + h), cap, yaw=yaw)
    n = max(1, int(L_ / spacing))
    for i in range(n):
        t = (i + 0.5) / n * L_
        nk.cyl(0.075, h - 0.29, (a[0] + ux * t, a[1] + uy * t, z + 0.16), mat, seg=4, r2=0.055, caps=False, smooth=False)
    m = max(1, round(L_ / post))
    for i in range(m + 1):
        t = i / m * L_
        x, y = a[0] + ux * t, a[1] + uy * t
        nk.box((0.42, 0.42, h + 0.08), (x, y, z), mat, yaw=yaw)
        if bulbs:
            bulb((x, y, z + h + 0.08))
        else:
            nk.cyl(0.13, 0.22, (x, y, z + h + 0.08), cap, seg=6, r2=0.02, smooth=False)
    if collide:
        nk.collider_box(mx, my, L_ + 0.2, 0.4, yaw, z0=z - 0.6, z1=z + h + 0.8)


def banner(x, y, z, yaw, w=1.3, h=4.6, cloth="velvet_red", emblem=True):
    """A long crimson banner hung flat on a wall face: (x, y, z) = top centre, front facing `yaw`."""
    f = Vector((math.sin(yaw), -math.cos(yaw), 0)) * 0.08
    r = Vector((math.cos(yaw), math.sin(yaw), 0))
    P = lambda u, v: Vector((x, y, z)) + f + r * u + Vector((0, 0, v))
    pts = [P(-w / 2, 0), P(w / 2, 0), P(w / 2, -h), P(0, -h + w * 0.42), P(-w / 2, -h)]
    nk.add(pts, [[0, 4, 3, 2, 1]], cloth)
    nk.add([p - f * 0.5 for p in pts], [[0, 1, 2, 3, 4]], cloth)
    nk.tube([P(-w / 2 - 0.15, 0.06), P(w / 2 + 0.15, 0.06)], 0.045, "gold", sides=5)
    nk.tube([P(-w / 2 + 0.07, -0.2), P(-w / 2 + 0.07, -h + 0.05), P(0, -h + w * 0.42 + 0.08), P(w / 2 - 0.07, -h + 0.05),
             P(w / 2 - 0.07, -0.2)], 0.025, "gold", sides=4)
    if emblem:
        L = legacy()
        M = Matrix.Translation(P(0, 0) + f * 0.6) @ Matrix.Rotation(yaw, 4, "Z")
        L.phoenix(0, -h * 0.42, w * 0.55, M, y=0.0)
        L.crown(0, -0.75, w * 0.45, M, y=0.0)


def lantern(pos, s=1.0):
    """The park's little gold lantern (same shape as the hub's gate piers)."""
    x, y, z = pos
    nk.cyl(0.22 * s, 0.1 * s, (x, y, z), "gold", seg=8)
    nk.cyl(0.17 * s, 0.42 * s, (x, y, z + 0.1 * s), LAMP_GLASS, seg=6, r2=0.24 * s, caps=False)
    nk.cyl(0.34 * s, 0.3 * s, (x, y, z + 0.52 * s), "gold", seg=8, r2=0.04)
    nk.sphere(0.07 * s, (x, y, z + 0.88 * s), "gold", seg=6, rings=4)


def column(x, y, z, h, r=0.32, mat="marble", seg=10):
    nk.box((r * 2.6, r * 2.6, 0.3), (x, y, z), mat)
    nk.cyl(r * 1.15, 0.14, (x, y, z + 0.3), "gold", seg=seg)
    nk.cyl(r, h - 0.8, (x, y, z + 0.44), mat, seg=seg, r2=r * 0.88, caps=False)
    nk.cyl(r * 0.9, 0.24, (x, y, z + h - 0.36), "gold", seg=seg, r2=r * 1.35)   # stops at the abacus: no shared top plane
    nk.box((r * 2.8, r * 2.8, 0.12), (x, y, z + h - 0.12), mat)


def dome(x, y, z, r, mat=None, ribs=8, seg=20, finial=True, drum=1.2, drum_mat="marble", windows=True):
    """Drum + onion-shouldered dome + lantern finial. z = base of the drum."""
    mat = mat or GILT
    if drum > 0:
        nk.cyl(r, drum, (x, y, z), drum_mat, seg=seg)
        nk.cyl(r + 0.12, 0.16, (x, y, z + drum - 0.16), "gold", seg=seg)
        if windows:
            for i in range(ribs):
                a = (i + 0.5) / ribs * TAU
                nk.box((0.42 * r / 2, 0.08, drum * 0.55), (x + r * math.cos(a), y + r * math.sin(a), z + drum * 0.2),
                       "window_warm", yaw=a + PI / 2)
    zb = z + drum
    prof = [(r * 1.02, 0), (r * 1.04, r * 0.25), (r * 0.96, r * 0.55), (r * 0.78, r * 0.8), (r * 0.5, r * 1.0),
            (r * 0.18, r * 1.14), (0.0, r * 1.2)]
    nk.lathe(prof, (x, y, zb), mat, seg=seg)
    if ribs:
        for i in range(ribs):
            a = i / ribs * TAU
            nk.tube([(x + (rr + 0.04) * math.cos(a), y + (rr + 0.04) * math.sin(a), zb + zz) for rr, zz in prof[:-1]],
                    0.05 * max(1.0, r / 2), "marble" if mat in ("gold", GILT) else "gold", sides=4)
    if finial:
        zt = zb + r * 1.2
        nk.cyl(r * 0.16, r * 0.3, (x, y, zt - 0.05), "gold", seg=8)
        nk.sphere(r * 0.12, (x, y, zt + r * 0.38), "neon_gold", seg=8, rings=5)
        nk.cyl(0.04 * max(1, r), r * 0.6, (x, y, zt + r * 0.45), "gold", seg=5, r2=0.0)


def pavilion(x0, x1, y0, y1, z, h=7.2, dome_r=2.6, accent="velvet_red", door=True, loggia=2.6):
    """A colonnaded marble pavilion whose front (an open loggia) faces south at y0, dome on top.
    The loggia is walkable; the hall behind is solid (collider + occluder). Returns the loggia's back line y."""
    L = legacy()
    cx = (x0 + x1) / 2
    W = x1 - x0
    yb = y0 + loggia
    top = z + h + 1.3
    nk.box((W, y1 - yb, top - z + 0.5), (cx, (yb + y1) / 2, z - 0.5), "marble")
    nk.collider_box(cx, (yb + y1) / 2, W, y1 - yb, z0=z - 1, z1=top + 3)
    nk.occluder((x0 + 0.3, yb + 0.6), (x1 - 0.3, yb + 0.6), z - 0.5, top)
    nk.occluder((cx, yb + 0.4), (cx, y1 - 0.4), z - 0.5, top)
    # entablature over the loggia, cornice and roof balustrade
    nk.box((W, loggia - 0.5, 0.5), (cx, y0 + 0.5 + (loggia - 0.5) / 2, z + h - 0.5), "marble")   # behind the front fascia: no shared plane
    nk.box((W + 0.2, 0.5, 1.0), (cx, y0 + 0.25, z + h - 1.0), "marble")
    nk.box((W + 0.5, loggia + 0.4, 0.22), (cx, y0 + loggia / 2 - 0.05, z + h), "gold")
    nk.box((W + 0.4, 0.6, 1.05), (cx, y0 + 0.3, z + h + 0.22), "marble")
    nk.box((W + 0.6, 0.8, 0.14), (cx, y0 + 0.3, z + h + 1.27), "gold")
    for xx in (x0, x1):
        nk.box((0.4, y1 - y0, 0.12), (xx, (y0 + y1) / 2, top), "gold")
    nk.box((W - 0.5, y1 - yb, 0.05), (cx, (yb + y1) / 2, top), "plaza_stone")
    # columns and arches
    nb = max(2, int(round(W / 3.3)))
    step = W / nb
    for i in range(nb + 1):
        x = x0 + 0.35 + (W - 0.7) * i / nb
        column(x, y0 + 0.45, z, h - 1.0, r=0.3)
        nk.collider_circle(x, y0 + 0.45, 0.42, z0=z - 1, z1=z + h)
    for i in range(nb):
        xc = x0 + step * (i + 0.5)
        wa = step - 0.9
        L.arch_band(wa / 2, z + h - 1.0 - wa / 2 - 0.25, wa / 2, 0.22, 0.5, "marble", L.frame((xc, y0 + 0.45, 0)), seg=10)
        nk.tube([(xc + (wa / 2 + 0.24) * math.cos(PI * k / 10), y0 + 0.17, z + h - 1.25 - wa / 2 + (wa / 2 + 0.24) * math.sin(PI * k / 10))
                 for k in range(11)], 0.04, "gold", sides=4)
        # back wall of the loggia: an arched window (or the door) per bay, lit warm
        Mw = L.frame((xc, yb - 0.02, 0))
        if door and i == nb // 2:
            L.arched_panel(min(2.4, step * 0.6), 2.4, "wood_dark", Mw, z0=z)
            L.arch_band(min(1.2, step * 0.3), z + 2.4, min(1.2, step * 0.3), 0.14, 0.14, "gold", Mw, seg=10)
        else:
            L.arched_panel(step * 0.42, 2.3, "window_warm" if i % 2 == 0 else "window_violet", Mw, z0=z + 0.9)
            L.arch_band(step * 0.21, z + 3.2, step * 0.21, 0.12, 0.12, "gold", Mw, seg=8)
            nk.box((step * 0.5, 0.25, 0.12), (xc, yb - 0.1, z + 0.78), "gold")
        # hanging lantern in each arch
        nk.cyl(0.015, 0.7, (xc, y0 + 1.3, z + h - 1.2), "gold", seg=4)
        L.ico((xc, y0 + 1.3, z + h - 1.45), 0.17, "window_warm", scale=(1, 1, 1.4))
    # long crimson banners on the front piers of the end bays
    for xx in (x0 + 0.35, x1 - 0.35):
        banner(xx, y0 + 0.05, z + h - 1.1, 0.0, w=0.75, h=3.4, cloth=accent)
    # roof: balustrade round the edge, the dome on its drum, urns at the corners
    for a, b in (((x0 + 0.2, y0 + 0.2), (x1 - 0.2, y0 + 0.2)),):
        balus(a, b, top, collide=False, h=0.8, spacing=0.6)
    for xx, yy in ((x0 + 0.3, y0 + 0.3), (x1 - 0.3, y0 + 0.3), (x0 + 0.3, y1 - 0.3), (x1 - 0.3, y1 - 0.3)):
        nk.cyl(0.22, 0.5, (xx, yy, top + 0.8), "gold", seg=8, r2=0.32)
        L.ico((xx, yy, top + 1.45), 0.26, "leaf")
    if dome_r:
        dc = (cx, (yb + y1) / 2 + 0.3)
        nk.cyl(dome_r + 0.6, 0.6, (dc[0], dc[1], top), "marble", seg=16)
        dome(dc[0], dc[1], top + 0.6, dome_r, None, ribs=8, seg=20, drum=1.6)
    return yb


def rotunda(cx, cy, z, r=10.0, h=8.6, n=16, gap=PI, mat="marble", ribs=16, rib_w=0.25, oculi=16):
    """A domed marble rotunda: ring of columns (one bay left open towards `gap`), entablature, drum and a
    glass-and-gold dome with a lantern. Nothing inside: the carousel turns under it."""
    for i in range(n):
        a = (i + 0.5) / n * TAU + gap
        if i in (n - 1, 0) and False:
            continue
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        column(x, y, z, h, r=0.42, seg=10)
        nk.collider_circle(x, y, 0.55, z0=z - 1, z1=z + h)
    # the entablature ring (inner and outer faces), gold bands and a balustraded walk on top
    zr = z + h
    nk.lathe([(r - 0.75, 0), (r + 0.75, 0), (r + 0.75, 1.05), (r + 0.95, 1.2), (r + 0.95, 1.4), (r - 0.75, 1.4), (r - 0.75, 0)],
             (cx, cy, zr), mat, seg=28, smooth=False)
    nk.torus(r + 0.78, 0.06, (cx, cy, zr + 0.55), "gold", seg=28, sides=3)
    nk.torus(r + 0.97, 0.05, (cx, cy, zr + 1.42), "gold", seg=28, sides=3)
    for i in range(28):
        a = i / 28 * TAU
        nk.cyl(0.08, 0.7, (cx + (r + 0.6) * math.cos(a), cy + (r + 0.6) * math.sin(a), zr + 1.4), mat, seg=4, smooth=False)
        if i % 4 == 0:
            nk.box((0.4, 0.4, 0.95), (cx + (r + 0.6) * math.cos(a), cy + (r + 0.6) * math.sin(a), zr + 1.4), mat,
                   yaw=a)
            nk.sphere(0.2, (cx + (r + 0.6) * math.cos(a), cy + (r + 0.6) * math.sin(a), zr + 2.55), "bulb", seg=6, rings=4)
    nk.torus(r + 0.6, 0.07, (cx, cy, zr + 2.12), mat, seg=28, sides=3)
    # drum with round windows
    zd = zr + 1.4
    nk.cyl(r - 0.6, 2.0, (cx, cy, zd), mat, seg=28, caps=False)
    for i in range(oculi):
        a = (i + 0.5) / oculi * TAU
        ro = r - 0.6
        Mo = Matrix.Translation((cx + ro * math.cos(a), cy + ro * math.sin(a), zd + 1.0)) @ Matrix.Rotation(a + PI / 2, 4, "Z")
        # a lit pane just proud of the drum inside a deep gilt ring: every oculus the same warm glass
        ring = [(math.cos(k / 8 * TAU + PI / 8), math.sin(k / 8 * TAU + PI / 8)) for k in range(8)]
        nk.add([Mo @ Vector((0.5 * c, -0.03, 0.5 * s_)) for c, s_ in ring], [list(range(8))], "window_warm")
        v = [Mo @ Vector((q * c, y, q * s_)) for q, y in ((0.5, -0.03), (0.52, -0.2), (0.68, -0.2), (0.72, 0.0)) for c, s_ in ring]
        nk.add(v, [[j * 8 + k, (j + 1) * 8 + k, (j + 1) * 8 + (k + 1) % 8, j * 8 + (k + 1) % 8] for j in range(3) for k in range(8)], GILT)
    nk.torus(r - 0.5, 0.1, (cx, cy, zd + 2.0), "gold", seg=28, sides=3)
    # the dome: deep gold glass between broad gilt ribs
    zb = zd + 2.0
    R0 = r - 0.6
    prof = [(R0 * math.cos(t), R0 * 0.72 * math.sin(t)) for t in [k / 9 * (PI / 2 - 0.16) for k in range(10)]]
    nk.lathe(prof, (cx, cy, zb), DOME_GLASS, seg=28, smooth=True)
    hw = rib_w / 2
    for i in range(ribs):
        a = i / ribs * TAU
        ca, sa = math.cos(a), math.sin(a)
        v = []
        for rr, zz in prof:
            for q, lift in ((-hw, 0.02), (-hw * 0.6, 0.12), (hw * 0.6, 0.12), (hw, 0.02)):
                v.append((cx + (rr + lift) * ca - q * sa, cy + (rr + lift) * sa + q * ca, zb + zz + lift * 0.4))
        nk.add(v, [[k * 4 + j, k * 4 + j + 1, (k + 1) * 4 + j + 1, (k + 1) * 4 + j] for k in range(len(prof) - 1) for j in range(3)], GILT)
    for k in (3, 6):
        rr, zz = prof[k]
        nk.torus(rr + 0.06, 0.09, (cx, cy, zb + zz), GILT, seg=28, sides=3)
    # lantern on the crown
    rt, zt = prof[-1]
    zt += zb
    nk.cyl(rt + 0.25, 0.3, (cx, cy, zt - 0.1), GILT, seg=16)
    for i in range(8):
        a = i / 8 * TAU
        nk.cyl(0.13, 1.6, (cx + rt * 0.85 * math.cos(a), cy + rt * 0.85 * math.sin(a), zt + 0.2), GILT, seg=5)
    nk.cyl(rt * 0.7, 1.4, (cx, cy, zt + 0.25), "window_warm", seg=8, caps=False)
    dome(cx, cy, zt + 1.8, rt * 0.95, None, ribs=8, seg=16, drum=0.0)
    return zt


def stairs(a, b, width, mat="marble", rise=0.17, side=None, cheek=None, cheek_h=0.9):
    """nk.stairs for this land. nk.stairs lays a tread polygon 2 mm over the top of every step box, which is a
    z-fight at any distance when the tread and the box are the same stone (all of this land's flights but the box
    stair). Here a flight whose tread and box are one material is boxes only; with two materials it is nk.stairs."""
    if side is not None and side != mat:
        return nk.stairs(a, b, width, mat, rise=rise, side=side, cheek=cheek, cheek_h=cheek_h)
    a, b, d, s, L = nk._span(a, b, width)
    if b.z < a.z:
        a, b = b, a
        d = -d
        s = -s
    n = max(1, int(round((b.z - a.z) / rise)))
    run, h = L / n, (b.z - a.z) / n
    yaw = math.atan2(d.x, -d.y) + math.pi
    foot = min(nk.terrain_height(a.x, a.y) or a.z, a.z) - 0.3
    for i in range(n):
        c = a + d * (run * (i + 0.5))
        z1 = a.z + h * (i + 1)
        nk.box((width, run, z1 - foot), (c.x, c.y, foot), mat, yaw=yaw)   # no overlap: neighbouring side faces share no area
    # the walk ramp runs through the middle of the treads (half a rise up), so that a foot is never more than half a rise
    # (8.5 cm) in a tread or over a riser: from the foot of the ramp the nk.stairs way (feet up to a whole rise in) is 17 cm
    lift = Vector((0, 0, h / 2))
    nk.walk([a - s + lift, a + s + lift, b + s + lift, b - s + lift])
    if cheek:
        for k in (-1, 1):
            p, q = a + s * k * (1 + 0.14 / (width / 2)), b + s * k * (1 + 0.14 / (width / 2))
            nk._wall_seg(p, q, 0.28, foot, foot, p.z + cheek_h + h, q.z + cheek_h, cheek)
            m = (p + q) / 2
            nk.collider_box(m.x, m.y, 0.3, L, yaw, z0=a.z - 0.5, z1=b.z + cheek_h + 0.6)
    return n


def water_stair(x0, x1, ya, za, yb, zb, steps=10, pool_end=True, id="stair"):
    """A stepped cascade from (ya, za) at the foot up to (yb, zb) at the head between x0 and x1: marble steps with
    gold lips and side kerbs; the water itself is a runtime mark (nk.water_stair). Not walkable (collider)."""
    W = x1 - x0
    cx = (x0 + x1) / 2
    run = (yb - ya) / steps
    rise = (zb - za) / steps
    for k in range(steps):
        y0_, y1_ = ya + run * k, ya + run * (k + 1)
        ztop = za + rise * k
        nk.box((W, abs(y1_ - y0_), ztop - za + 0.3), (cx, (y0_ + y1_) / 2, za - 0.3), "marble")
        nk.box((W - 0.3, 0.08, 0.05), (cx, y0_ + 0.04, ztop), "gold")
    for xx in (x0 - 0.18, x1 + 0.18):
        nk._wall_seg((xx, ya, 0), (xx, yb, 0), 0.36, za - 0.3, zb - 0.3, za + 0.55, zb + 0.55, "marble")
        nk._wall_seg((xx, ya, 0), (xx, yb, 0), 0.42, za + 0.55, zb + 0.55, za + 0.62, zb + 0.62, "gold")
    # the sheet: lip at the head, falling south down every step to the pool at the foot
    nk.water_stair(((x0 + 0.15, yb, zb), (x1 - 0.15, yb, zb)), zb - za, yb - ya, steps, id=id)
    nk.collider_box(cx, (ya + yb) / 2, W + 0.6, abs(yb - ya), z0=min(za, zb) - 1, z1=max(za, zb) + 2)


def basin(x0, x1, y0, y1, z, water_h=0.4, kerb=0.55, jets=(), id="pool", spout=1.8):
    """A raised rectangular pool on the paving: marble kerb with a gold line, water too deep to wade."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    t = 0.45
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), t, z - 0.2, z - 0.2, z + kerb, z + kerb, "marble")
        nk._wall_seg((a[0], a[1], 0), (b[0], b[1], 0), t + 0.1, z + kerb, z + kerb, z + kerb + 0.07, z + kerb + 0.07, "gold")
    nk.box((x1 - x0, y1 - y0, 0.02), (cx, cy, z + 0.01), "marble")
    nk.water([(x0 + t / 2, y0 + t / 2), (x1 - t / 2, y0 + t / 2), (x1 - t / 2, y1 - t / 2), (x0 + t / 2, y1 - t / 2)], z + water_h,
             id=id)
    nk.collider_box(cx, cy, x1 - x0 + 0.2, y1 - y0 + 0.2, z0=z - 1, z1=z + 2)
    for k, (jx, jy) in enumerate(jets):
        nk.cyl(0.35, 0.3, (jx, jy, z + water_h - 0.2), "gold", seg=10, r2=0.18)
        nk.fountain((jx, jy, z + water_h), 0.4, spout=spout, basin=False, id=f"{id}_jet{k}")


def lion(x, y, z, yaw, s=1.0, mat="gold", plinth=True):
    """A seated lion on a marble pedestal, facing `yaw`."""
    L = legacy()
    if plinth:
        nk.box((1.7 * s, 2.6 * s, 1.5 * s), (x, y, z), "marble", yaw=yaw, bevel=0.06)
        nk.box((1.9 * s, 2.8 * s, 0.18 * s), (x, y, z + 1.5 * s), "marble", yaw=yaw, bevel=0.04)
        nk.box((1.95 * s, 2.85 * s, 0.05 * s), (x, y, z + 1.66 * s), "gold", yaw=yaw)
        nk.collider_box(x, y, 1.9 * s, 2.8 * s, yaw, z0=z - 1, z1=z + 4)
        z += 1.68 * s
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(s, 4)
    P = lambda a, b, c: M @ Vector((a, b, c))
    L.loft([(0, 0.65, 0.35), (0, 0.25, 0.55), (0, -0.25, 0.95), (0, -0.45, 1.25)], [(0.42, 0.4), (0.4, 0.42), (0.36, 0.4), (0.3, 0.3)],
           mat, sides=10, M=M, side=(1, 0, 0))
    for sx in (-1, 1):
        L.ico(P(sx * 0.32, 0.55, 0.38), 0.36, mat, scale=(0.7, 1.1, 0.9))                     # haunch
        L.loft([(sx * 0.25, -0.35, 0.95), (sx * 0.24, -0.5, 0.45), (sx * 0.24, -0.55, 0.06)], [0.13, 0.11, 0.1], mat, sides=6, M=M)
        L.ico(P(sx * 0.25, -0.66, 0.08), 0.13, mat, scale=(1, 1.4, 0.6))                      # paw
        L.ico(P(sx * 0.32, 0.15, 0.08), 0.13, mat, scale=(1, 1.5, 0.6))
    for i in range(14):                                                                        # mane
        a = i / 14 * TAU
        L.ico(P(0.36 * math.cos(a), -0.5 + 0.1 * math.sin(a), 1.42 + 0.36 * math.sin(a)), 0.2, mat)
    L.ico(P(0, -0.66, 1.42), 0.27, mat, scale=(0.9, 1.0, 1.0))                                 # head
    L.ico(P(0, -0.9, 1.33), 0.15, mat, scale=(0.9, 1.0, 0.8))                                  # muzzle
    for sx in (-1, 1):
        L.ico(P(sx * 0.11, -0.88, 1.5), 0.04, "black")
    nk.tube([P(0, 0.8, 0.3), P(0.35, 0.95, 0.12), P(0.55, 0.6, 0.06), P(0.6, 0.3, 0.1)], 0.05, mat, sides=5)
    L.ico(P(0.6, 0.28, 0.12), 0.09, mat)


def angel(x, y, z, yaw, s=1.0, mat="gold"):
    """A gilt winged herald with a raised trumpet, standing on a ball, facing `yaw`."""
    L = legacy()
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(s, 4)
    P = lambda a, b, c: M @ Vector((a, b, c))
    L.ico(P(0, 0, 0.3), 0.3, mat)
    L.loft([(0, 0, 0.5), (0, 0, 1.2), (0, 0, 2.0), (0, 0, 2.5)], [(0.42, 0.34), (0.3, 0.24), (0.24, 0.18), (0.14, 0.12)], mat,
           sides=10, M=M, side=(1, 0, 0))
    L.ico(P(0, -0.02, 2.75), 0.19, mat)
    nk.torus(0.2, 0.025, P(0, 0.05, 3.02), mat, seg=12, sides=4)
    L.loft([(0.2, -0.05, 2.35), (0.35, -0.3, 2.65), (0.3, -0.6, 3.0)], [0.06, 0.05, 0.045], mat, sides=5, M=M)
    L.loft([(0.3, -0.6, 3.0), (0.32, -1.05, 3.25)], [0.035, 0.12], mat, sides=8, M=M)               # trumpet
    L.loft([(-0.2, -0.05, 2.35), (-0.3, -0.15, 1.9), (-0.25, -0.25, 1.6)], [0.06, 0.05, 0.04], mat, sides=5, M=M)
    for sx in (-1, 1):
        for k in range(6):
            a = 0.35 + k * 0.2
            ln = 1.0 + k * 0.22
            base = (sx * 0.12, 0.22, 2.25 + 0.05 * k)
            tip = (sx * (0.25 + ln * math.cos(a) * 0.75), 0.45 + 0.15 * k, 2.2 + ln * math.sin(a))
            mid = ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2, (base[2] + tip[2]) / 2 + 0.15)
            L.loft([base, mid, tip], [(0.04, 0.1), (0.03, 0.16), (0.004, 0.01)], mat, sides=4, M=M, side=(0, 1, 0), caps=False)


def statue(x, y, z, yaw, s=1.0, mat="marble"):
    """A knight in white marble on a plinth, hands on a sword: guards of the castle steps."""
    L = legacy()
    nk.box((1.3 * s, 1.3 * s, 1.6 * s), (x, y, z), "marble", yaw=yaw, bevel=0.05)
    nk.box((1.45 * s, 1.45 * s, 0.05), (x, y, z + 1.6 * s), "gold", yaw=yaw)
    nk.collider_box(x, y, 1.4 * s, 1.4 * s, yaw, z0=z - 1, z1=z + 6)
    z += 1.65 * s
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(s * 1.25, 4)
    P = lambda a, b, c: M @ Vector((a, b, c))
    nk.lathe([(0.34, 0), (0.3, 0.6), (0.22, 0.9), (0.27, 1.25), (0.3, 1.5), (0.18, 1.62), (0.0, 1.66)], P(0, 0, 0), mat, seg=10)
    L.ico(P(0, -0.02, 1.83), 0.16, mat, scale=(1, 1, 1.15))
    nk.cyl(0.17, 0.08, P(0, 0, 1.92), "gold", seg=10)
    nk.cyl(0.05, 0.4, P(0, 0, 1.98), "velvet_red", seg=5, r2=0.0)
    for sx in (-1, 1):
        L.loft([(sx * 0.3, 0, 1.45), (sx * 0.32, -0.15, 1.1), (sx * 0.1, -0.3, 0.95)], [0.08, 0.07, 0.06], mat, sides=5, M=M)
        L.ico(P(sx * 0.32, 0, 1.47), 0.12, mat)
    L.loft([(0, -0.36, 1.05), (0, -0.36, -0.0)], [(0.05, 0.015), (0.03, 0.01)], "chrome", sides=4, M=M, side=(1, 0, 0))
    nk.box((0.42, 0.06, 0.06), P(0, -0.36, 0.98), "gold", yaw=yaw)
    L.ico(P(0, -0.36, 1.12), 0.05, "gold")
    circ = [(0.4 * math.cos(i / 10 * TAU), 0.85 + 0.5 * math.sin(i / 10 * TAU)) for i in range(10)]
    L.slab(circ, 0.28, 0.36, "velvet_red", M @ Matrix.Translation((0.0, 0, 0)))


def brazier(x, y, z, s=1.0):
    """A gold tripod brazier with a bright flame (no light of its own; the flame glows)."""
    L = legacy()
    for i in range(3):
        a = i / 3 * TAU
        nk.tube([(x + 0.45 * s * math.cos(a), y + 0.45 * s * math.sin(a), z), (x + 0.2 * s * math.cos(a), y + 0.2 * s * math.sin(a), z + 0.9 * s),
                 (x + 0.38 * s * math.cos(a), y + 0.38 * s * math.sin(a), z + 1.25 * s)], 0.04 * s, "gold", sides=4)
    nk.lathe([(0.12 * s, 0.95 * s), (0.4 * s, 1.1 * s), (0.55 * s, 1.35 * s), (0.5 * s, 1.38 * s), (0.1 * s, 1.2 * s)], (x, y, z), "gold", seg=12)
    nk.cyl(0.4 * s, 0.7 * s, (x, y, z + 1.3 * s), "neon_gold", seg=7, r2=0.0, smooth=False)
    nk.cyl(0.25 * s, 1.0 * s, (x + 0.06 * s, y, z + 1.3 * s), "bulb", seg=5, r2=0.0, smooth=False)
    nk.collider_circle(x, y, 0.5 * s, z0=z - 1, z1=z + 2)


def drum_tower(x, y, z0, z1, r, cap=None, mat="marble", windows=3, battle=True, dome_cap=True):
    """A round tower: body, gold bands, lit slit windows, a crenellated crown and a gold dome."""
    sg = 18 if r > 2 else 10
    nk.cyl(r, z1 - z0, (x, y, z0), mat, seg=sg)
    for zz in (z0 + 0.6, z1 - 2.6):
        nk.cyl(r + 0.12, 0.22, (x, y, zz), "gold", seg=sg)
    for k in range(windows):
        zz = z0 + (z1 - z0) * (0.35 + 0.22 * k)
        for i in range(4):
            a = i / 4 * TAU + 0.4 * k + PI / 4
            nk.box((0.45, 0.1, 1.4), (x + r * math.cos(a), y + r * math.sin(a), zz), "window_warm", yaw=a + PI / 2)
    zt = z1
    nk.cyl(r + 0.45, 0.9, (x, y, zt - 0.4), mat, seg=sg)
    nb = 12 if r > 2 else 8
    if battle:
        for i in range(nb):
            a = i / nb * TAU
            nk.box((0.7, 0.4, 0.75), (x + (r + 0.3) * math.cos(a), y + (r + 0.3) * math.sin(a), zt + 0.5), mat, yaw=a + PI / 2)
            if i % 2 == 0:
                bulb((x + (r + 0.3) * math.cos(a), y + (r + 0.3) * math.sin(a), zt + 1.25), 0.8)
    if dome_cap:
        dome(x, y, zt + 0.5, r * 0.8, cap, ribs=6 if r > 2 else 0, seg=16 if r > 2 else 10, drum=1.0 if r > 2 else 0.5,
             windows=r > 2)
    nk.collider_circle(x, y, r + 0.1)
    nk.occluder((x - r * 0.7, y), (x + r * 0.7, y), z0 - 1, z1)
    nk.occluder((x, y - r * 0.7), (x, y + r * 0.7), z0 - 1, z1)


def niche(M, w, h, z0, pane, depth=0.25, band=0.12, seg=6, frame="marble", arch=None):
    """One arched niche in frame M (front = local -Y, the wall plane at y = 0): the pane lies ON the wall and a
    moulded surround stands `depth` proud of it, so the pane is recessed by `depth` with real reveals (the bake
    shades them); the surround's front is the gold archivolt, `band` wide. w, h = opening width and the height of
    its straight part from z0. About 55 triangles at seg 6."""
    arch = arch or GILT

    def ring(hw, top):
        return [(-hw, z0), (hw, z0)][1:] + [(hw * math.cos(PI * i / seg), z0 + h + top * math.sin(PI * i / seg)) for i in range(seg + 1)] \
            + [(-hw, z0)]
    inn = ring(w / 2, w / 2)                       # right foot, the arch right to left, left foot
    out = ring(w / 2 + band, w / 2 + band)
    n = len(inn)
    pv = [M @ Vector((x, -0.012, z)) for x, z in inn]
    nk.add(pv, [list(range(n))], pane)
    V3 = lambda pts, y: [M @ Vector((x, y, z)) for x, z in pts]
    v = V3(inn, 0.0) + V3(inn, -depth) + V3(out, -depth) + V3(out, 0.0)
    rev, front, side = [], [], []
    for i in range(n - 1):
        rev.append([i, n + i, n + i + 1, i + 1])                       # the reveal (faces into the opening)
        front.append([n + i, 2 * n + i, 2 * n + i + 1, n + i + 1])      # the archivolt
        side.append([2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1])
    nk.add(v, rev + side, frame)
    nk.add(v, front, arch)
    # the sill
    x0, x1 = -w / 2 - band - 0.06, w / 2 + band + 0.06
    sv = [M @ Vector(q) for q in ((x0, 0, z0 - 0.1), (x1, 0, z0 - 0.1), (x1, -depth - 0.05, z0 - 0.1), (x0, -depth - 0.05, z0 - 0.1),
                                  (x0, 0, z0), (x1, 0, z0), (x1, -depth - 0.05, z0), (x0, -depth - 0.05, z0))]
    nk.add(sv, [[3, 2, 6, 7], [4, 7, 6, 5], [0, 3, 7, 4], [2, 1, 5, 6], [0, 1, 2, 3]], frame)


def blind_arcade(a, b, z0, z1, out, bay=3.2, mat="marble", lit=False, depth=0.25, band=0.12, seg=5):
    """Dress a bare wall face with a row of arched niches: every bay a pane recessed `depth` m inside a moulded
    surround with a `band` m gold archivolt. lit="all": every pane glows; True: every second one, dark marble between."""
    L = legacy()
    ox, oy = out
    Lg = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / Lg, (b[1] - a[1]) / Lg
    yaw = _yaw_of(ox, oy)
    n = max(1, int(round(Lg / bay)))
    st = Lg / n
    hh = z1 - z0
    for i in range(n):
        t = st * (i + 0.5)
        x, y = a[0] + ux * t + ox * 0.02, a[1] + uy * t + oy * 0.02
        M = L.frame((x, y, 0), yaw)
        w = st * 0.55
        glow = lit == "all" or (lit and i % 2 == 0)
        niche(M, w, hh * 0.5, z0 + hh * 0.12, (NICHE if lit == "all" else "window_warm") if glow else "marble_dark", depth, band,
              seg=seg)


# =====================================================================================================
# Round 2 (review court_r1): set pieces of the sheet that were missing. Each one is one function so that a
# hero asset (docs/maps/ASSETS.md) can replace it in one line; asset(...) picks the asset up when it exists.
# =====================================================================================================
def round_fountain(x, y, z, r=3.0, jets=8, tiers=2, seed=0, id="fountain", lod=0):
    """A round tiered fountain on the paving: a marble kerb with a gold line, a floor, a stem with stacked bowls.
    r = outer kerb radius. The water (basin, brimming bowls, ring of jets, centre spout) is a runtime mark."""
    kit = asset("asset_court_kit")
    if kit and hasattr(kit, "fountain"):
        res = kit.fountain(x, y, z, diameter=2 * r, tiers=tiers, ring_jets=jets, seed=seed, lod=lod)
        rim = res["rim"]
        wz = rim["z"] if "z" in rim else rim["centre"][2]
        cx, cy = rim["centre"][0], rim["centre"][1]
        tiers_ = tuple((round(b_["centre"][2] - wz, 3), b_["r"]) for b_ in res.get("bowls", []))
        jz = res["jet"][2] if "jet" in res else wz + 2.0
        nk.fountain((cx, cy, wz), rim["r"], tiers=tiers_, jets=len(res.get("ring_jets", [])), spout=round(max(0.8, 1.2 + r * 0.2), 2),
                    id=id)
        nk.collider_circle(x, y, r + 0.05, z0=z - 1, z1=z + 2.5)
        return res
    seg = max(16, int(r * 8))
    k, wz = 0.6, 0.45
    nk.lathe([(r - 0.45, k), (r - 0.45, -0.2), (r, -0.2), (r, k), (r + 0.06, k + 0.06), (r - 0.5, k + 0.06)], (x, y, z), "marble",
             seg=seg, smooth=False)
    nk.torus(r + 0.02, 0.05, (x, y, z + k + 0.04), "gold", seg=seg, sides=4)
    nk.disc(r - 0.4, (x, y, z - 0.05), "marble_dark", seg=seg)
    zb = z
    bowls = []
    for t in range(tiers):
        rb = r * (0.42 - 0.16 * t)
        h = (1.0 if t == 0 else 0.0) + 0.9 + 0.3 * t
        nk.cyl(0.22 * (1 - 0.25 * t), h, (x, y, zb), "marble", seg=10)
        nk.lathe([(0.2, 0), (rb, 0.35), (rb + 0.08, 0.5), (rb - 0.08, 0.5), (0.1, 0.2)], (x, y, zb + h - 0.1), "marble", seg=16,
                 smooth=False)
        nk.torus(rb + 0.05, 0.04, (x, y, zb + h + 0.42), "gold", seg=16, sides=4)
        bowls.append((zb + h + 0.42 - (z + wz), rb - 0.05))
        zb += h + 0.4
    nk.fountain((x, y, z + wz), r - 0.45, tiers=tuple(bowls), jets=jets, spout=1.2 + r * 0.25, id=id)
    nk.collider_circle(x, y, r + 0.05, z0=z - 1, z1=z + 2.5)


def gazebo(x, y, z, r=2.2, n=8, h=4.0, roses=True, yaw=0.0):
    """A small open marble gazebo with a gold dome: n columns on a round step, entablature ring, dome."""
    kit = asset("asset_court_kit")
    if kit and hasattr(kit, "gazebo"):
        steps = 2
        res = kit.gazebo(x, y, z, yaw, diameter=2 * r, columns=n, col_h=h * 0.8, steps=steps, lod=0 if r >= 1.8 else 1)
        # walk surfaces: the round steps and the floor; colliders: the columns and the closed bays' balustrades
        # the walk discs are the kit's own polygons (its segment count, turned by the same yaw): a round of 11 sides drawn
        # under a 16-sided walk surface left floor 18 cm below the feet at the corners
        ns = asset("asset_common").segs(max(16, n * 3), 0 if r >= 1.8 else 1)
        for k, (rr, zz) in enumerate([(r + 0.7, 0.18), (r + 0.35, 0.36), (r, res["floor"][2] - z)]):
            nk.walk([(x + rr * math.cos(yaw + i / ns * TAU), y + rr * math.sin(yaw + i / ns * TAU), z + zz) for i in range(ns)])
        rc = r - 0.35
        for i in range(n):
            a0 = -PI / 2 + (i + 0.5) / n * TAU + yaw
            nk.collider_circle(x + rc * math.cos(a0), y + rc * math.sin(a0), 0.25, z0=z - 1, z1=z + h + 1)
            am = a0 + PI / n
            if abs(((am - yaw + PI / 2 + PI) % TAU) - PI) < PI / n:
                continue
            p0 = (x + rc * math.cos(a0), y + rc * math.sin(a0))
            p1 = (x + rc * math.cos(a0 + TAU / n), y + rc * math.sin(a0 + TAU / n))
            nk.collider_box((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, math.hypot(p1[0] - p0[0], p1[1] - p0[1]), 0.3,
                            math.atan2(p1[1] - p0[1], p1[0] - p0[0]), z0=z - 1, z1=z + 2)
        if roses:
            for i in (1, n // 2 + 1):
                a0 = (i + 0.5) / n * TAU + yaw
                nk.put("bush_rose", x + (r + 1.3) * math.cos(a0), y + (r + 1.3) * math.sin(a0), a0, 0.9)
        return res
    L = legacy()
    nk.lathe([(0, 0.2), (r + 0.45, 0.2), (r + 0.45, -0.3)], (x, y, z), "marble", seg=24, smooth=False)
    nk.torus(r + 0.45, 0.04, (x, y, z + 0.2), "gold", seg=24, sides=4)
    for i in range(n):
        a = (i + 0.5) / n * TAU
        cx, cy = x + r * math.cos(a), y + r * math.sin(a)
        column(cx, cy, z + 0.2, h, r=0.17, seg=8)
        nk.collider_circle(cx, cy, 0.25, z0=z - 1, z1=z + h)
    zr = z + 0.2 + h
    nk.lathe([(r - 0.35, 0), (r + 0.35, 0), (r + 0.35, 0.5), (r + 0.5, 0.6), (r + 0.5, 0.75), (r - 0.35, 0.75)], (x, y, zr), "marble",
             seg=24, smooth=False)
    nk.torus(r + 0.36, 0.05, (x, y, zr + 0.3), "gold", seg=24, sides=4)
    for i in range(n):
        a = (i + 0.5) / n * TAU
        bulb((x + (r + 0.42) * math.cos(a), y + (r + 0.42) * math.sin(a), zr + 0.75), 0.7)
    dome(x, y, zr + 0.75, r * 0.95, None, ribs=8, seg=16, drum=0.0)
    L.ico((x, y, zr - 0.5), 0.25, "window_warm", scale=(1, 1, 1.3))
    nk.cyl(0.015, 0.5, (x, y, zr - 0.3), "gold", seg=4)
    if roses:
        for i in (1, n // 2 + 1):
            a = (i + 0.5) / n * TAU
            nk.put("bush_rose", x + (r + 0.9) * math.cos(a), y + (r + 0.9) * math.sin(a), a, 0.9)


def seating(cx, cy, z, r0, rows=4, depth=1.1, rise=0.22, a0=200.0, a1=340.0, clip=None, seg=30):
    """Banked red-carpeted steps in a semicircle facing a stage at (cx, cy): row k is the ring r0 + k*depth ..
    r0 + (k+1)*depth at z + (k+1)*rise, between the angles a0..a1 (degrees). Walkable; marble risers, gold nosings.
    clip(x, y) -> (x, y) keeps ring vertices inside the terrace."""
    kit = asset("asset_court_kit")
    if kit and hasattr(kit, "seating"):
        res = kit.seating(cx, cy, z, PI, r0=r0, rows=rows, row_depth=depth, rise=rise, arc=a1 - a0, aisles=2)
        for poly in res["rows"] + [q for a_ in res["aisles"] for q in a_]:
            m = len(poly)
            if m == 4:
                nk.walk(poly)
                continue
            h = m // 2
            for i in range(h - 1):
                nk.walk([poly[i], poly[i + 1], poly[m - 2 - i], poly[m - 1 - i]])
        for k, st in enumerate(res["seats"]):
            if k % 3 == 0:
                nk.mark("SEAT", f"court_audience_{k}", st["pos"], st["yaw"])
        return res
    clip = clip or (lambda px, py: (px, py))
    for k in range(rows):
        ra, rb = r0 + k * depth, r0 + (k + 1) * depth
        zt = z + (k + 1) * rise
        for i in range(seg):
            t0 = math.radians(a0 + (a1 - a0) * i / seg)
            t1 = math.radians(a0 + (a1 - a0) * (i + 1) / seg)
            poly = [clip(cx + rr * math.cos(t), cy + rr * math.sin(t)) for rr, t in ((ra, t0), (rb, t0), (rb, t1), (ra, t1))]
            nk.deck(poly, zt, CARPET, thick=zt - z + 0.2, side="marble")
        pts = [clip(cx + ra * math.cos(math.radians(a0 + (a1 - a0) * i / seg)), cy + ra * math.sin(math.radians(a0 + (a1 - a0) * i / seg)))
               for i in range(seg + 1)]
        nk.tube([(px, py, zt + 0.01) for px, py in pts], 0.035, "gold", sides=4)


def proscenium(cx, y, z, w=16.0, h=10.0, pier=2.0, ent=1.5, angels=2.0, floor_h=0.4, apron=0.0):
    """The ceremonial stage's frame, facing south at y: two square marble piers faced in gold, a deep gold
    entablature with a broken pediment and a crown, side wings of blind arches, gilt angels on the shoulders."""
    a = asset("asset_proscenium")
    if a:
        res = a.build(cx, y, z, yaw=0.0, width=w, height=h, depth=2.5, floor_h=floor_h, apron=apron, pier_tops="none",
                      openness=0.8)
        garden = asset("asset_garden")
        for (px, py, pz), sx in zip(res["pier_tops"], (-1, 1)):
            if garden:
                st = garden.angel(px, py, pz, -sx * 0.35, height=angels, plinth="column", holds="trumpet")
                nk.light(st["uplight"]["pos"], st["uplight"]["color"], 0.8, 8)
            else:
                angel(px, py, pz, -sx * 0.35, angels)
        fw, fd = res["footprint"]
        for sx in (-1, 1):
            nk.collider_box(cx + sx * (w / 2 - 1.0), y, 2.0, 2.5, z0=z - 1, z1=z + h)
        return res
    L = legacy()
    half = w / 2
    for sx in (-1, 1):
        px = cx + sx * (half - pier / 2)
        nk.box((pier, pier, h - ent), (px, y, z), "marble", bevel=0.06)
        nk.box((pier * 0.7, 0.06, h - ent - 1.2), (px, y - pier / 2 - 0.02, z + 0.6), GILT)
        nk.box((pier + 0.3, pier + 0.3, 0.4), (px, y, z), "marble")
        nk.box((pier + 0.3, pier + 0.3, 0.12), (px, y, z + h - ent - 0.12), GILT)
        nk.collider_box(px, y, pier, pier, z0=z - 1, z1=z + h)
        # the wing: a lower wall of blind arches, lit, out to the side
        wx0, wx1 = sorted((cx + sx * half, cx + sx * (half + 5.0)))
        nk.box((wx1 - wx0, 1.2, h * 0.62), ((wx0 + wx1) / 2, y + 0.4, z), "marble")
        nk.box((wx1 - wx0 + 0.2, 1.4, 0.2), ((wx0 + wx1) / 2, y + 0.4, z + h * 0.62), GILT)
        nk.collider_box((wx0 + wx1) / 2, y + 0.4, wx1 - wx0, 1.2, z0=z - 1, z1=z + h)
        blind_arcade((wx0, y - 0.2), (wx1, y - 0.2), z + 0.4, z + h * 0.62 - 0.3, (0, -1), bay=2.5, lit=True)
        for k in range(3):
            bulb((wx0 + (wx1 - wx0) * (k + 0.5) / 3, y - 0.2, z + h * 0.62 + 0.2))
        # angels on the shoulders
        angel(cx + sx * (half - pier / 2), y - 0.2, z + h + 0.9, -sx * 0.35, angels)
    # entablature, deep and gold, with a broken pediment and the crown in the gap
    ze = z + h - ent
    nk.box((w + 0.6, ent + 0.6, ent), (cx, y, ze), GILT)
    nk.box((w + 1.0, ent + 0.9, 0.25), (cx, y, ze + ent), "marble")
    for sx in (-1, 1):
        x0 = cx + sx * (half * 0.25)
        x1 = cx + sx * (half + 0.3)
        v = [(x0, y - 0.5, ze + ent + 0.25), (x1, y - 0.5, ze + ent + 0.25), (x0, y - 0.5, ze + ent + 2.1),
             (x0, y + 0.6, ze + ent + 0.25), (x1, y + 0.6, ze + ent + 0.25), (x0, y + 0.6, ze + ent + 2.1)]
        f = [[0, 1, 2], [5, 4, 3], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]]
        if sx < 0:
            f = [list(reversed(q)) for q in f]
        nk.add(v, f, GILT)
    L.crown(cx, ze + ent + 1.0, 2.6, L.frame((cx, y - 0.1, 0)), y=0.0)
    L.phoenix(cx, ze + ent * 0.5, 1.4, L.frame((cx, y - ent / 2 - 0.32, 0)), y=-0.02)
    for k in range(int(w / 1.2) + 1):
        bulb((cx - half + k * w / int(w / 1.2), y - ent / 2 - 0.35, ze - 0.05), 0.8)
    return {"opening": w - 2 * pier, "top": ze + ent}


def lion_monument(x, y, z, yaw, s=2.2, plinth_h=2.5, plinth=(2.4, 4.2)):
    """A gilt seated lion (scale s, about 1.8*s long) on a tall marble plinth."""
    a = asset("asset_lion")
    if a:
        res = a.build(x, y, z, yaw=yaw, scale=s, plinth_h=plinth_h, mirror=x > 0, head_turn=0.35 if x > 0 else -0.35)
        fw, fl = res["footprint"]
        nk.collider_box(x, y, fw + 0.2, fl + 0.2, yaw, z0=z - 1, z1=z + res["height"])
        return res
    nk.box((plinth[0], plinth[1], plinth_h), (x, y, z), "marble", yaw=yaw, bevel=0.08)
    nk.box((plinth[0] + 0.3, plinth[1] + 0.3, 0.2), (x, y, z + plinth_h - 0.2), "marble", yaw=yaw, bevel=0.04)
    nk.box((plinth[0] + 0.34, plinth[1] + 0.34, 0.05), (x, y, z + plinth_h), GILT, yaw=yaw)
    nk.box((plinth[0] + 0.3, plinth[1] + 0.3, 0.35), (x, y, z), "marble", yaw=yaw)
    nk.collider_box(x, y, plinth[0] + 0.2, plinth[1] + 0.2, yaw, z0=z - 1, z1=z + plinth_h + 4)
    lion(x, y, z + plinth_h, yaw, s * 2.2, mat=GILT, plinth=False)


def fall(x, y, ztop, drop, w, lean=2.5):
    """A waterfall over a lip at (x, y, ztop), falling south `drop` metres: a lip stone here, the water a mark."""
    nk.box((w + 1.2, 1.4, 0.7), (x, y + 0.7, ztop - 0.7), ROCK, group=nk.sky())
    nk.waterfall((x, y, ztop), drop, width=w, yaw=0.0, out=lean)


def crag(x0, x1, y_front, y_back, z_top, z_foot, seed=3, group=None, step=4.0):
    """A pale faceted cliff: a steep face rising from z_foot at y_front to the plateau z_top (with noise), the
    plateau running back to y_back, the flanks dropping away beyond x0/x1. Returns h(x, y) of the plateau."""
    import random
    R = random.Random(seed)
    xs = [x0 - 16 + step * i for i in range(int((x1 - x0 + 32) / step) + 1)]
    ys = [y_front + k for k in (0, 2.5, 5.0, 8.0)] + [y_front + 8.0 + step * i for i in range(1, int((y_back - y_front - 8) / step) + 1)]
    noise = {(i, j): R.uniform(-1.0, 1.0) for i in range(len(xs)) for j in range(len(ys))}

    def h(i, j):
        x, y = xs[i], ys[j]
        t = min(1.0, (y - y_front) / 6.0)
        z = z_foot + (z_top - z_foot) * (t ** 0.45)
        edge = max(0.0, x0 - x, x - x1)
        z -= edge * 1.6
        z += noise[(i, j)] * (1.8 if t >= 1 else 1.2)
        if t >= 1 and abs(x) < 26:
            z += 2.0 * (1 - abs(x) / 26) * min(1.0, (y - y_front - 6) / 20)   # the castle's knoll
        return max(z_foot - 6, z)
    v = []
    for j in range(len(ys)):
        for i in range(len(xs)):
            v.append((xs[i] + noise[(i, j)] * 0.8, ys[j], h(i, j)))
    f = []
    W = len(xs)
    for j in range(len(ys) - 1):
        for i in range(W - 1):
            a, b, c, d = j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i
            f.append([a, b, c])
            f.append([a, c, d])
    nk.add(v, f, ROCK, group)
    # pines along the lip and on the flanks
    for k in range(40):
        px = R.uniform(x0 - 10, x1 + 10)
        py = R.uniform(y_front + 6.5, y_front + 22)
        if abs(px) < 24 and py < y_front + 20:
            continue
        i = min(W - 2, max(0, int((px - xs[0]) / step)))
        j = min(len(ys) - 1, max(0, next((jj for jj, yy in enumerate(ys) if yy >= py), len(ys) - 1)))
        pz = h(i, j) - 0.6
        hh = R.uniform(4.0, 8.0)
        nk.cyl(hh * 0.22, hh, (px, py, pz), PINE, seg=6, r2=0.0, group=group, smooth=False)
    return lambda x, y: z_top


def pergola(x0, x1, y, z, step=3.0):
    """A rose pergola over a path from x0 to x1 at y (kit piece, or rose_arch props)."""
    kit = asset("asset_court_kit")
    if kit and hasattr(kit, "pergola"):
        L_ = abs(x1 - x0)
        res = kit.pergola((x0 + x1) / 2, y, z, 0.0, length=L_, bay=step)
        n = int(res.get("bays", round(L_ / step)))
        Ln = n * step
        w = 3.2
        for i in range(n + 1):
            for sy in (-1, 1):
                nk.collider_circle((x0 + x1) / 2 - Ln / 2 + i * step, y + sy * (w / 2 - 0.2), 0.2, z0=z - 1, z1=z + 3)
        return res
    n = max(1, int(round(abs(x1 - x0) / step)))
    for k in range(n):
        nk.put("rose_arch", x0 + (x1 - x0) * (k + 0.5) / n, y, PI / 2, 1.15, solid=False)


def turret(x, y, z, yaw, r=1.4, z_low=None, lod=1):
    kit = asset("asset_court_kit")
    if kit and hasattr(kit, "turret"):
        return kit.turret(x, y, z, yaw, radius=r, shaft_h=2.6, corbel=0.0, windows=2, ribs=6, lod=lod)
    drum_tower(x, y, (z_low if z_low is not None else z - 2.0), z + 2.2, r, windows=1)


def postern_cap(x, y, z, yaw, width):
    kit = asset("asset_court_kit")
    if kit and hasattr(kit, "postern_dome"):
        return kit.postern_dome(x, y, z, yaw, width=width, depth=3.8)
    dome(x, y, z, 2.9, None, ribs=8, seg=20, drum=1.4)


# =====================================================================================================
# Round 3 (review court_r2)
# =====================================================================================================
def cypress(x, y, z, h=5.5, r=0.5, collide=True, group=None):
    """A dark slender Italian cypress: one 6-sided lathe, 48 triangles, no light, a trunk-sized collider."""
    prof = [(0.12, -0.2), (r * 0.8, h * 0.08), (r, h * 0.3), (r * 0.9, h * 0.55), (r * 0.55, h * 0.8), (0.0, h)]
    nk.lathe(prof, (x, y, z), CYPRESS, seg=6, smooth=True, group=group)
    if collide:
        nk.collider_circle(x, y, r * 0.8, z0=z - 1, z1=z + h)


def low_steps(cx, cy, z, r0, rows=5, depth=0.9, rise=0.08, a0=205.0, a1=335.0, gap=3.5, seg=8, seats=2.4, sid="court_audience"):
    """Shallow red-carpeted steps round a stage at (cx, cy) that RISE TOWARD it (the sheet's five low steps):
    ring k (0 = inner) is r0 + k*depth .. r0 + (k+1)*depth at z + rise*(rows - k), between a0 and a1 (degrees),
    with an open aisle `gap` metres wide on the 270 degree axis. Walkable; gold nosings; SEAT marks every `seats` m."""
    out = []
    n_seat = 0
    for k in range(rows):
        ra, rb = r0 + k * depth, r0 + (k + 1) * depth
        zt = z + rise * (rows - k)
        g = math.degrees(math.asin(min(0.95, (gap / 2) / ra)))
        for b0, b1 in ((a0, 270.0 - g), (270.0 + g, a1)):
            angs = [math.radians(b0 + (b1 - b0) * i / seg) for i in range(seg + 1)]
            inn = [(cx + ra * math.cos(t), cy + ra * math.sin(t)) for t in angs]
            ou = [(cx + rb * math.cos(t), cy + rb * math.sin(t)) for t in angs]
            v = [(px, py, zt) for px, py in inn] + [(px, py, zt) for px, py in ou]
            m = seg + 1
            nk.add(v, [[i, m + i, m + i + 1, i + 1] for i in range(seg)], CARPET)
            for i in range(seg):
                nk.walk([v[i], v[m + i], v[m + i + 1], v[i + 1]])
            # the riser on the outer edge (down to the next ring or the terrace) and a gold nosing on it
            zb = zt - rise if k < rows - 1 else z - 0.05
            vr = [(px, py, zt) for px, py in ou] + [(px, py, zb) for px, py in ou]
            nk.add(vr, [[i, m + i, m + i + 1, i + 1] for i in range(seg)], "marble")
            vg = [(px, py, zt + 0.004) for px, py in ou] + [(cx + (rb - 0.07) * math.cos(t), cy + (rb - 0.07) * math.sin(t), zt + 0.004)
                                                         for t in angs]
            nk.add(vg, [[i, i + 1, m + i + 1, m + i] for i in range(seg)], GILT)
            # the end faces at the aisle and at the arc's ends
            for t in (angs[0], angs[-1]):
                p0 = (cx + ra * math.cos(t), cy + ra * math.sin(t))
                p1 = (cx + rb * math.cos(t), cy + rb * math.sin(t))
                ef = [(p0[0], p0[1], z - 0.05), (p1[0], p1[1], z - 0.05), (p1[0], p1[1], zt), (p0[0], p0[1], zt)]
                nk.add(ef + ef, [[0, 1, 2, 3], [7, 6, 5, 4]], "marble")   # both faces, each on its own vertices
            if k >= 1 and seats:
                rm = (ra + rb) / 2
                arc = math.radians(b1 - b0) * rm
                ns = max(1, int(arc / seats))
                for j in range(ns):
                    t = math.radians(b0 + (b1 - b0) * (j + 0.5) / ns)
                    px, py = cx + rm * math.cos(t), cy + rm * math.sin(t)
                    nk.mark("SEAT", f"{sid}_{n_seat}", (px, py, zt), _yaw_of(cx - px, cy - py))
                    n_seat += 1
        out.append((ra, rb, zt))
    return out


def door_panels(M, w, h, z0, mat=None):
    """A panelled double door of width w, rectangular part h high from z0 in frame M (front = local -Y):
    a gold leaf, 2 x 4 raised panels, a dark centre seam and a row of studs on each rail."""
    L = legacy()
    mat = mat or GILT
    nk.box((w, 0.12, h), M @ Vector((0, 0.04, z0)), mat, yaw=_m_yaw(M))
    nk.box((0.08, 0.06, h - 0.1), M @ Vector((0, -0.05, z0 + 0.05)), "marble_dark", yaw=_m_yaw(M))
    pw, ph = w / 2 - 0.55, (h - 0.9) / 4 - 0.25
    for sx in (-1, 1):
        for j in range(4):
            zc = z0 + 0.45 + j * (ph + 0.25)
            nk.box((pw, 0.1, ph), M @ Vector((sx * w / 4, -0.06, zc)), mat, yaw=_m_yaw(M), bevel=0.06)
            for i in range(3):
                L.ico(M @ Vector((sx * (w / 4 - pw / 2 + pw * (i + 0.5) / 3), -0.06, zc + ph + 0.12)), 0.06, "gold")


def _m_yaw(M):
    """yaw of a frame matrix's local X axis."""
    return math.atan2(M[1][0], M[0][0])


def fanlight(M, r, zc, mat="window_warm", bars=7):
    """A lit half-round fanlight of radius r centred at height zc in frame M, with gold radial glazing bars."""
    n = 12
    v = [M @ Vector((0, -0.03, zc))] + [M @ Vector((r * math.cos(PI * i / n), -0.03, zc + r * math.sin(PI * i / n))) for i in range(n + 1)]
    nk.add([tuple(p) for p in v], [[0, i + 1, i + 2] for i in range(n)], mat)
    for i in range(1, bars + 1):
        a = PI * i / (bars + 1)
        nk.tube([M @ Vector((0, -0.07, zc)), M @ Vector((r * math.cos(a), -0.07, zc + r * math.sin(a)))], 0.035, "gold", sides=4)
    nk.tube([M @ Vector((r * math.cos(PI * i / n), -0.07, zc + r * math.sin(PI * i / n))) for i in range(n + 1)], 0.05, "gold", sides=4)


def hedge_run(pts, z, w=0.6, h=0.6):
    """A clipped box hedge along a polyline (2D points) standing at z: top and both sides, colliders per segment."""
    n = len(pts)
    L_, R_ = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        ux, uy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(ux, uy) or 1.0
        nx_, ny_ = -uy / d * w / 2, ux / d * w / 2
        L_.append((x + nx_, y + ny_))
        R_.append((x - nx_, y - ny_))
    v = [(x, y, z + h) for x, y in L_] + [(x, y, z + h) for x, y in R_] + [(x, y, z - 0.05) for x, y in L_] + \
        [(x, y, z - 0.05) for x, y in R_]
    f = []
    for i in range(n - 1):
        f.append([n + i, n + i + 1, i + 1, i])                     # top
        f.append([i, i + 1, 2 * n + i + 1, 2 * n + i])             # left side
        f.append([3 * n + i, 3 * n + i + 1, n + i + 1, n + i])     # right side
    f.append([0, 2 * n, 3 * n, n])
    f.append([n - 1 + n, 3 * n + n - 1, 2 * n + n - 1, n - 1])
    nk.add(v, f, HEDGE)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        nk.collider_box((ax + bx) / 2, (ay + by) / 2, math.hypot(bx - ax, by - ay) + 0.1, w, math.atan2(by - ay, bx - ax), z0=z - 1, z1=z + 1.2)


# ================================================================ coplanar faces (A1)
_ORDER = [0]


def track_order():
    """Number every face as it is added (bucket["o"]), so that resolve_coplanar() knows which of two faces in one plane was
    laid later: the later one is the detail (carpet, trim, cap), the earlier one is what it lies on."""
    if getattr(nk.add, "_court_tracked", False):
        return
    orig = nk.add

    def add(verts, faces, mat, group=None, smooth=False):
        before = {id(b): len(b["f"]) for b in nk._buckets.values()}
        orig(verts, faces, mat, group, smooth)
        for b in nk._buckets.values():
            n0 = before.get(id(b), 0)
            if len(b["f"]) > n0:
                o = b.setdefault("o", [])
                o.extend([0] * (n0 - len(o)))
                for _ in range(len(b["f"]) - n0):
                    _ORDER[0] += 1
                    o.append(_ORDER[0])
    add._court_tracked = True
    nk.add = add


def _clip(poly, a, b, keep_left=True):
    """Convex polygon (2D) clipped to the left (or right) of the directed line a->b."""
    out = []
    sg = 1.0 if keep_left else -1.0

    def side(p):
        return sg * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]))
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        sp, sq = side(p), side(q)
        if sp >= 0:
            out.append(p)
        if (sp >= 0) != (sq >= 0):
            t = sp / (sp - sq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def _area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) / 2 if len(poly) > 2 else 0.0


def _ccw(poly):
    s = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    return poly if s >= 0 else poly[::-1]


def _is_convex(poly):
    n, sg = len(poly), 0
    for i in range(n):
        a, b, c = poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
        z = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(z) < 1e-9:
            continue
        if sg and (z > 0) != (sg > 0):
            return False
        sg = 1 if z > 0 else -1
    return True


def resolve_coplanar(tol=0.0055, min_area=2e-4):
    """Two faces facing the same way in one plane (within tol) and overlapping fight in the depth buffer wherever both are seen.
    Of such a pair the later-laid face stays and the earlier loses the area they share (cut away, convex pieces kept). Faces
    that are tilted, or not convex, are left alone. Returns (pairs found, faces removed, faces cut)."""
    import collections
    recs = []
    for key, b in nk._buckets.items():
        o = b.get("o") or []
        V = b["v"]
        for fi, f in enumerate(b["f"]):
            if len(f) < 3:
                continue
            pts = [V[i] for i in f]
            nx = ny = nz = 0.0
            for i in range(len(pts)):
                p, q = pts[i], pts[(i + 1) % len(pts)]
                nx += (p.y - q.y) * (p.z + q.z)
                ny += (p.z - q.z) * (p.x + q.x)
                nz += (p.x - q.x) * (p.y + q.y)
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            if ln < 1e-9:
                continue
            n = (nx / ln, ny / ln, nz / ln)
            ax = max(range(3), key=lambda k: abs(n[k]))
            if abs(n[ax]) < 0.99995:
                continue
            ks = [k for k in range(3) if k != ax]
            d = sum(p[ax] for p in pts) / len(pts)
            if max(abs(p[ax] - d) for p in pts) > 1e-4:
                continue
            poly = [(p[ks[0]], p[ks[1]]) for p in pts]
            if not _is_convex(poly):
                continue
            recs.append((key, fi, ax, 1 if n[ax] > 0 else -1, d, poly, o[fi] if fi < len(o) else 0))
    groups = collections.defaultdict(list)
    for ri, r in enumerate(recs):
        groups[(r[2], r[3], math.floor(r[4] / tol))].append(ri)
    loser_of = collections.defaultdict(list)       # record -> records laid later that cover part of it
    pairs = 0
    for (ax, sg, bin_), lst in groups.items():
        cand = lst + groups.get((ax, sg, bin_ + 1), [])
        grid = collections.defaultdict(list)
        for ri in cand:
            xs = [p[0] for p in recs[ri][5]]
            ys = [p[1] for p in recs[ri][5]]
            for gx in range(math.floor(min(xs)), math.floor(max(xs)) + 1):
                for gy in range(math.floor(min(ys)), math.floor(max(ys)) + 1):
                    grid[(gx, gy)].append(ri)
        low = set(lst)
        seen = set()
        for cl in grid.values():
            for i in range(len(cl)):
                for j in range(i + 1, len(cl)):
                    a, c = cl[i], cl[j]
                    if (a not in low and c not in low) or (a, c) in seen:
                        continue
                    seen.add((a, c))
                    ra, rc = recs[a], recs[c]
                    if (ra[0], ra[1]) == (rc[0], rc[1]) or abs(ra[4] - rc[4]) > tol:
                        continue
                    if ra[6] == rc[6]:
                        continue
                    inter = _ccw(rc[5])
                    pa = _ccw(ra[5])
                    for k in range(len(inter)):
                        pa = _clip(pa, inter[k], inter[(k + 1) % len(inter)])
                        if not pa:
                            break
                    if _area(pa) < min_area:
                        continue
                    pairs += 1
                    early, late = (a, c) if ra[6] < rc[6] else (c, a)
                    loser_of[early].append(late)
    removed = cut = 0
    byface = {(r[0], r[1]): r for r in recs}
    edits = collections.defaultdict(dict)          # bucket key -> {face index: [pieces] }
    for ri, lates in loser_of.items():
        key, fi, ax, sg, d, poly, _o = recs[ri]
        pieces = [_ccw(poly)]
        for lt in lates:
            cutter = _ccw(recs[lt][5])
            nxt = []
            for pc in pieces:
                rest = pc
                for k in range(len(cutter)):
                    a_, b_ = cutter[k], cutter[(k + 1) % len(cutter)]
                    outside = _clip(rest, a_, b_, keep_left=False)
                    if len(outside) >= 3 and _area(outside) > 1e-6:
                        nxt.append(outside)
                    rest = _clip(rest, a_, b_, keep_left=True)
                    if not rest:
                        break
                if not rest or _area(rest) < 1e-9:
                    pass                      # nothing of it lies inside the cutter: pc survives whole (handled below)
            # pieces of pc outside the cutter; if pc does not touch the cutter at all the loop above yields pc itself
            pieces = nxt
        edits[key][fi] = [p for p in pieces if _area(p) > 1e-5]
    for key, ed in edits.items():
        b = nk._buckets[key]
        V = b["v"]
        nf, ns = [], []
        for fi, (f, sm) in enumerate(zip(b["f"], b["s"])):
            if fi not in ed:
                nf.append(f)
                ns.append(sm)
                continue
            r = byface[(key, fi)]
            ax, d = r[2], r[4]
            ks = [k for k in range(3) if k != ax]
            if not ed[fi]:
                removed += 1
                continue
            cut += 1
            flip = False
            # keep the facing of the original: pieces come out counter-clockwise in (ks[0], ks[1]); the original faced
            # +axis when its normal was positive, which for ks in cyclic order is counter-clockwise
            cyc = (ks[0], ks[1]) in ((0, 1), (1, 2), (2, 0))
            want_ccw = (r[3] > 0) == cyc
            for pc in ed[fi]:
                pc = pc if want_ccw else pc[::-1]
                ids = []
                for p2 in pc:
                    v = V[0].copy()
                    v[ks[0]], v[ks[1]], v[ax] = p2[0], p2[1], d
                    V.append(v)
                    ids.append(len(V) - 1)
                nf.append(ids)
                ns.append(sm)
        b["f"], b["s"] = nf, ns
        b.pop("o", None)
    return pairs, removed, cut
