"""nklight: light and atmosphere marks for NOCTURNE lands (the Blender side of web/src/light/).

    import nk, nklight as L
    L.bulbs(rail_points, spacing=0.5)                       # a row of bulbs on a polyline you already have
    L.festoon((0, 10, 6), (8, 10, 6), sag=0.8)              # a hanging string
    L.marquee((0, 20, 5), yaw=0, w=6, h=2, pattern="chase") # a chaser frame round a sign
    L.glow_card((0, 30, 3), yaw=0, w=3, h=4, color="#ffb45a")   # amber light in an arch
    L.neon_sign("heart", (40, 10, 6), yaw=PI/2, w=3, h=3, color="#ff2e9e")
    L.beam((30, 118, 42), pitch=70, yaw_deg=20, length=60, sweep=(14, 6))   # a searchlight
    L.fog((-70, 10, 0), size=(10, 3, 40), color="#8a6ad0", density=0.07)    # a fog bed (pos = centre of base)
    L.accent((-82, 64, 20.5), "#62ff7a")                    # coloured glow that does NOT paint the lawn

Everything here is a manifest mark; nothing is geometry. All positions are Blender coordinates (x east, y north,
z up, metres), angles in degrees unless a name says otherwise, colours "#rrggbb". Placement is derived from
geometry you already have: pass the same polyline / segment / ring you built the balustrade, cornice or stair
from, with a spacing; do not hand-list bulbs. Every helper takes `seed` where it randomises.
Reference: docs/light/AUTHORING.md. Do not edit nk.py for light: add here.
"""
import math

PI = math.pi
PATTERNS = ("steady", "twinkle", "chase", "alternate", "flicker", "pulse", "sparkle", "wave")
NEON_SHAPES = ("ring", "heart", "bolt", "star", "arrow", "note", "moon", "frame", "line", "zigzag")

# Tests and tools may set this to a list: marks are then appended to it instead of going to nk.
SINK = None


def _t3(p):
    """Blender (x, y, z) -> three.js (x, z, -y), as nk._t3."""
    return [round(float(p[0]), 3), round(float(p[2]), 3), round(float(-p[1]), 3)]


def _mark(kind, id, pos, yaw=0.0, **props):
    props = {k: v for k, v in props.items() if v is not None}
    if SINK is not None:
        SINK.append({"kind": kind, "id": id, "pos": _t3(pos), "yaw": round(yaw, 4), "props": props})
        return
    import nk
    nk.mark(kind, id, pos, yaw, **props)


def _r(v, n=3):
    return round(float(v), n)


# ---------------------------------------------------------------- bulbs

def bulbs(points, spacing=0.5, color="#ffcf7a", pattern="steady", size=0.35, intensity=1.0, speed=1.0, sag=0.0,
          closed=False, pool=0.0, lift=0.0, seed=0):
    """A row of glowing bulbs along a polyline [(x, y, z), ...], one every `spacing` metres (0.25 marquee,
    0.5 cornice, 1 to 4 balustrade lanterns). pattern: one of PATTERNS (chase runs along the row). size = halo
    radius in metres (0.35 a bulb, 0.6 a lantern). sag = metres each span hangs. pool = put a small real light
    under the row every `pool` metres (0 = none; 4 to 6 lights a stair cheaply). lift raises the whole row.
    Costs nothing per bulb: all the bulbs of a land are one draw call."""
    pts = [(p[0], p[1], p[2] + lift) for p in points]
    if len(pts) < 1:
        return
    _mark("BULBS", pattern, pts[0], points=[_t3(p) for p in pts], spacing=_r(spacing), color=color, pattern=pattern,
          size=_r(size), intensity=_r(intensity), speed=_r(speed), sag=_r(sag) or None, closed=closed or None,
          pool=_r(pool) or None, seed=seed or None)


def bulbs_rail(a, b, z, spacing=2.0, inset=0.0, **kw):
    """Bulbs along the top of a straight rail, wall or step from a to b (2D points) at height z. inset pulls
    both ends in. For lanterns on balustrade piers use the pier spacing (court: 4.0)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L <= 2 * inset:
        return
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    bulbs([(a[0] + ux * inset, a[1] + uy * inset, z), (b[0] - ux * inset, b[1] - uy * inset, z)], spacing=spacing, **kw)


def bulbs_ring(centre, r, spacing=0.5, start_deg=0.0, sweep_deg=360.0, **kw):
    """Bulbs round a circle or arc (dome rib rings, carousel canopies, drum cornices)."""
    n = max(6, int(abs(sweep_deg) / 360.0 * 2 * PI * r / 0.5))
    pts = [(centre[0] + math.cos(math.radians(start_deg + sweep_deg * i / n)) * r,
            centre[1] + math.sin(math.radians(start_deg + sweep_deg * i / n)) * r, centre[2]) for i in range(n + 1)]
    bulbs(pts, spacing=spacing, **kw)


def bulbs_arch(a, b, z, rise, spacing=0.4, steps=16, **kw):
    """Bulbs over an arch from a to b (2D) springing at height z and rising `rise` at the crown."""
    pts = []
    for i in range(steps + 1):
        u = i / steps
        pts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, z + math.sin(u * PI) * rise))
    bulbs(pts, spacing=spacing, **kw)


def festoon(a, b, sag=0.7, spacing=0.45, **kw):
    """A hanging string of bulbs between two fixings (3D points)."""
    bulbs([a, b], spacing=spacing, sag=sag, **kw)


def festoons(points, sag=0.7, spacing=0.45, **kw):
    """Strings zig-zagging through a list of fixings (street garlands): one span per pair."""
    bulbs(points, spacing=spacing, sag=sag, **kw)


def marquee(pos, yaw, w, h, spacing=0.22, pattern="chase", color="#ffd98a", size=0.22, off=0.08, **kw):
    """A frame of chaser bulbs round a board w x h centred at pos and facing `yaw` (nk.sign's yaw, radians)."""
    rx, ry = math.cos(yaw), math.sin(yaw)          # along the board
    fx, fy = math.sin(yaw), -math.cos(yaw)         # out of it
    cx, cy, cz = pos[0] + fx * off, pos[1] + fy * off, pos[2]
    c = [(cx + rx * sx * w / 2, cy + ry * sx * w / 2, cz + sz * h / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bulbs(c, spacing=spacing, pattern=pattern, color=color, size=size, closed=True, **kw)


def bulb_points(points, color="#ffcf7a", pattern="twinkle", size=0.5, intensity=1.0, speed=1.0, seed=0):
    """A bulb at each given point (pier caps, finials, merlons): pass the points your builder already computed."""
    pts = list(points)
    if pts:
        _mark("BULBS", pattern, pts[0], points=[_t3(p) for p in pts], mode="points", color=color, pattern=pattern,
              size=_r(size), intensity=_r(intensity), speed=_r(speed), seed=seed or None)


# ---------------------------------------------------------------- glows

def glow(pos, color="#ffb45a", size=1.2, intensity=1.0, light=0.0, radius=5.0, pattern="steady", speed=1.0):
    """A soft ball of glow (no geometry): lantern hearts, wisps, pumpkins, a lit hollow. light > 0 also lights
    what is within `radius` metres (keep radius 3 to 6 so the colour stays where you put it)."""
    _mark("GLOW", "glow", pos, color=color, size=_r(size), intensity=_r(intensity), light=_r(light) or None,
          radius=_r(radius) if light else None, pattern=pattern if pattern != "steady" else None,
          speed=_r(speed) if speed != 1.0 else None)


def accent(pos, color, size=0.9, intensity=1.2, light=0.35, radius=4.0, pattern="pulse"):
    """Coloured accent light that stays put: a glow plus a tight real light (4 m). Use this, not nk.light, for
    poison green, witch violet and the like: a 13 m green light paints every roof below it."""
    glow(pos, color, size=size, intensity=intensity, light=light, radius=radius, pattern=pattern, speed=0.5)


def glow_card(pos, yaw, w, h, color="#ffb45a", intensity=1.0, pattern="steady", light=0.0, radius=6.0, flat=False):
    """A soft rectangle of light standing at pos (its centre) facing `yaw` (radians, as nk.sign): the amber
    inside a pavilion arch, a doorway, a stage mouth. Put it 0.2 m behind the opening. flat=True lays it on the
    ground instead (h = its depth): the warm spill on the paving in front of a lit bay, 5 cm above the floor."""
    _mark("GLOW", "card", pos, yaw, w=_r(w), h=_r(h), color=color, intensity=_r(intensity),
          pattern=pattern if pattern != "steady" else None, light=_r(light) or None, radius=_r(radius) if light else None,
          flat=True if flat else None)


def pool(pos, r=3.0, color="#ffc477", intensity=0.5):
    """A real pool of light on the ground and walls within r metres (stairs, niches, cliff feet), with no lamp
    drawn. Cheap: see "light budget" in docs/light/AUTHORING.md. pos = where the light hangs (1 to 2 m up)."""
    _mark("LIGHT", "light", pos, color=color, intensity=_r(intensity), radius=_r(r * 1.6), glow=0)


def stair_lights(a, b, spacing=3.0, height=1.1, color="#ffc477", intensity=0.45, bulbs_too=True, **kw):
    """Light a flight of stairs from a to b (3D points on the two ends of one cheek): a pool every `spacing`
    metres and, if bulbs_too, a lantern glow at each."""
    pa, pb = (a[0], a[1], a[2] + height), (b[0], b[1], b[2] + height)
    if bulbs_too:
        bulbs([pa, pb], spacing=spacing, size=0.55, color=color, pattern="flicker", pool=spacing, **kw)
    else:
        L = math.dist(pa, pb)
        n = max(1, int(L / spacing))
        for i in range(n + 1):
            u = i / n
            pool((pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u, pa[2] + (pb[2] - pa[2]) * u), spacing, color, intensity)


# ---------------------------------------------------------------- neon

def neon(points, color="#ff2e9e", radius=0.05, intensity=1.0, spill=1.0, flicker=0.3, closed=False, smooth=False,
         facing=None, off=0.5, seed=0):
    """A neon tube along a polyline [(x, y, z), ...] (or a list of polylines for one sign). spill = how strongly
    it lights the wall and ground (0 none). facing = yaw (radians, as nk.sign) of the wall it hangs on: the
    spill light is put `off` metres out from the wall that way."""
    many = points if points and isinstance(points[0][0], (list, tuple)) else [points]
    pts3 = [[_t3(p) for p in stroke] for stroke in many]
    _mark("NEON", "path", many[0][0], facing or 0.0, points=pts3 if len(pts3) > 1 else pts3[0], color=color,
          radius=_r(radius), intensity=_r(intensity), spill=_r(spill), flicker=_r(flicker), closed=closed or None,
          smooth=smooth or None, off=_r(off), seed=seed or None)


def neon_sign(shape, pos, yaw, w=2.0, h=2.0, color="#ff2e9e", radius=0.06, intensity=1.0, spill=1.0, flicker=0.3, seed=0):
    """A ready-made sign shape (NEON_SHAPES) w x h metres centred at pos, facing `yaw` (radians, as nk.sign)."""
    _mark("NEON", shape, pos, yaw, shape=shape, w=_r(w), h=_r(h), color=color, radius=_r(radius), intensity=_r(intensity),
          spill=_r(spill), flicker=_r(flicker), seed=seed or None)


# ---------------------------------------------------------------- beams

def _aim(origin, target):
    dx, dy, dz = target[0] - origin[0], target[1] - origin[1], target[2] - origin[2]
    return math.atan2(dx, -dy), math.atan2(dz, math.hypot(dx, dy)), math.sqrt(dx * dx + dy * dy + dz * dz)


def beam(origin, target=None, yaw_deg=0.0, pitch=70.0, length=15.0, r0=0.35, r1=None, color="#e6e9ff", intensity=1.0,
         sweep=(0.0, 0.0), speed=0.25, phase=None, spin=0.0, noise=0.6, flare=True):
    """A visible beam of light. Either aim it at `target` (3D point; length defaults to reach it) or give
    yaw_deg (compass: 0 = north, 90 = east) and pitch (degrees up from level). r0 / r1 = radius at the lamp and at
    the far end (r1 default: length * 0.055). sweep = (yaw, pitch) swing in degrees either side, speed in
    radians a second; spin = degrees a second of steady rotation (lighthouse: 20). noise 0..1 breaks it up."""
    if target is not None:
        yaw, pit, dist = _aim(origin, target)
        length = dist if length == 15.0 else length
    else:
        yaw, pit = PI - math.radians(yaw_deg), math.radians(pitch)
    _mark("BEAM", "beam", origin, yaw, pitch=_r(pit, 4), length=_r(length), r0=_r(r0), r1=_r(r1) if r1 else None,
          color=color, intensity=_r(intensity), sweep=[_r(math.radians(sweep[0]), 4), _r(math.radians(sweep[1]), 4)],
          speed=_r(speed), phase=_r(phase) if phase is not None else None, spin=_r(math.radians(spin), 4) or None,
          noise=_r(noise), flare=None if flare else False)


def searchlights(origins, lean=12.0, fan=25.0, length=60.0, color="#e9ecff", intensity=1.0, sweep=(12.0, 5.0), speed=0.22, seed=0, colors=None):
    """Sky searchlights at the given points, fanned out left to right (fan = degrees between the outermost and
    straight up; lean = degrees each tips back to the north), each swaying on its own phase. 60 m white is for
    a castle or a theatre roof; a stage wants length=15 and colors=("#38d8ff", "#ff3aa8") (cycled)."""
    n = len(origins)
    for i, o in enumerate(origins):
        u = (i / (n - 1) * 2 - 1) if n > 1 else 0.0
        tilt = math.radians(fan) * u
        tx = o[0] + math.sin(tilt) * length
        ty = o[1] + math.sin(math.radians(lean)) * length
        tz = o[2] + math.cos(tilt) * math.cos(math.radians(lean)) * length
        beam(o, target=(tx, ty, tz), length=length, color=colors[i % len(colors)] if colors else color, intensity=intensity, sweep=sweep, speed=speed * (0.85 + 0.3 * ((i * 37 + seed) % 10) / 10),
             phase=i * 1.7 + seed)


def stage_beams(fixtures, colors=("#ff3fae", "#3fe2ff"), length=None, r0=0.18, r1=1.6, intensity=1.0, sweep=(6.0, 4.0), speed=0.6):
    """Stage cones from fixtures [(position, target)] or [(position, yaw_deg, pitch_deg)] (what an asset builder
    returns), alternating colours. Beams aimed down end in a pool: add L.pool() at the target for the floor."""
    for i, f in enumerate(fixtures):
        c = colors[i % len(colors)]
        if len(f) == 2:
            beam(f[0], target=f[1], length=length or 15.0, r0=r0, r1=r1, color=c, intensity=intensity, sweep=sweep, speed=speed, phase=i * 0.9, noise=0.45)
        else:
            beam(f[0], yaw_deg=f[1], pitch=f[2], length=length or 14.0, r0=r0, r1=r1, color=c, intensity=intensity, sweep=sweep, speed=speed, phase=i * 0.9, noise=0.45)


def lighthouse(pos, length=70.0, spin=22.0, pitch=2.0, color="#fff0c0", intensity=1.2, twin=True):
    """The lamp room's turning beam (two opposite beams if twin). pos = the lamp."""
    beam(pos, yaw_deg=0, pitch=pitch, length=length, r0=0.5, r1=length * 0.07, color=color, intensity=intensity, spin=spin, noise=0.5)
    if twin:
        beam(pos, yaw_deg=180, pitch=pitch, length=length, r0=0.5, r1=length * 0.07, color=color, intensity=intensity, spin=spin, noise=0.5, flare=False)


def moon_shaft(pos, length=45.0, r=2.4, intensity=0.35, color="#b9c2ff"):
    """A shaft of moonlight landing on pos (through a gap, onto a grave, a fountain, the ravine floor)."""
    _mark("BEAM", "moon", pos, 0.0, moon=True, length=_r(length), r0=_r(r), r1=_r(r * 1.25), color=color, intensity=_r(intensity), noise=0.8)


# ---------------------------------------------------------------- fog

def fog(pos, size=(10.0, 3.0, 10.0), yaw=0.0, color="#8a78c8", density=0.05, falloff=2.2, soft=0.5, noise=0.7, glow=1.0,
        shape="box", far=False):
    """A bank of fog. pos = centre of its BASE; size = (along x, HEIGHT, along y) metres before `yaw` (radians,
    as nk.box). density per metre: 0.02 haze, 0.05 mist you see through, 0.1 a bed that hides the floor.
    falloff: 0 = even top to bottom, 2 to 3 = lies low. soft 0..1 edge. glow = how much lamps inside colour it
    (put an L.accent or nk.light in it for green or orange fog). shape "ball" for a rounded puff. far = also drawn
    when the land is seen from another land. Reads from 5 to 100 m; about 6 texture reads a pixel it covers."""
    _mark("FOGVOL", shape, pos, yaw, size=[_r(size[0]), _r(size[1]), _r(size[2])], color=color, density=_r(density, 4),
          falloff=_r(falloff), soft=_r(soft), noise=_r(noise), glow=_r(glow), far=far or None)


def fog_along(points, width=8.0, height=3.0, overlap=0.25, **kw):
    """Fog lying along a polyline [(x, y, z_floor), ...]: a ravine, a street, a cliff foot. One box per span,
    overlapping so the seams do not show; width may be a list (one per span) for a ravine that widens."""
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 0.5:
            continue
        w = width[i] if isinstance(width, (list, tuple)) else width
        fog(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, min(a[2], b[2])), size=(L * (1 + overlap) + w * 0.5, height, w), yaw=math.atan2(dy, dx), **kw)


def haze_shaft(pos, color="#3fe2ff", height=14.0, r=1.2, intensity=0.8):
    """An uplight standing in haze: a coloured shaft rising from pos (trestle feet, tree hollows, wells)."""
    beam(pos, yaw_deg=0, pitch=88.0, length=height, r0=r * 0.5, r1=r * 1.6, color=color, intensity=intensity, noise=0.8, sweep=(0, 0))


# ---------------------------------------------------------------- second pass: beds, spill, follow spots

def fog_bed(poly, z_top, color="#b9a6ff", density=0.09, depth=4.0, soft=0.35, noise=0.8, glow=1.0, far=False):
    """A level bed of fog filling a ravine or a basin: poly = its outline [(x, y), ...] (the box round it is
    used, so give the basin's own outline, not the land's), z_top = the level the fog stands to, depth = how far
    down it goes below that. Even from top to bottom, so it reads as a lid of mist from above and from 100 m."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    fog((cx, cy, z_top - depth), size=(max(xs) - min(xs), depth * 1.15, max(ys) - min(ys)), color=color, density=density,
        falloff=0.0, soft=soft, noise=noise, glow=glow, far=far)


def ground_fog(poly, z_low, z_high, depth=1.5, color="#b9a6ff", density=0.05, noise=0.9, glow=1.0, soft=0.3):
    """Thin fog that lies ON the ground: between houses, at terrace feet, on stairs. poly = outline [(x, y), ...]
    of the part of the land that gets it (the box round it is used; a whole land is fine), z_low / z_high = the
    lowest and highest walkable level inside it. The layer follows the walkable ground (the land's height field
    and walk triangles, so every terrace has it at its own foot), is `depth` metres deep, thins to nothing above
    that, breaks into wisps (noise) and is absent over open water and where nobody can stand. It takes the colour
    of the lamps in it (glow). density 0.03 = wisps, 0.05 = a veil at knee height, 0.09 = hides your feet.
    One call a land (ONE more fog volume in the land's fog draw call; several calls for different colours)."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    fog((cx, cy, z_low - 1.0), size=(max(xs) - min(xs), (z_high - z_low) + 3.0 * depth + 1.0, max(ys) - min(ys)), color=color,
        density=density, falloff=depth, soft=soft, noise=noise, glow=glow, shape="ground")


def niche_light(pos, color="#7fe8ff", r=4.5, intensity=0.7, size=1.6):
    """Light in a niche, a cave mouth or behind a fall: a small real light (radius r, outside the 40-light budget
    while r <= 6) and a soft glow in the air at `pos`, in pale turquoise by default. Put it 0.5 m off the back
    wall, a little above the water. For an arched opening seen from the front use glow_card(..., light=0.5)."""
    glow(pos, color=color, size=size, intensity=0.6, light=intensity, radius=r)


def window_spill(a, b, z, count=None, bay=3.0, depth=3.0, out=None, color="#ffb45a", intensity=0.5):
    """Warm light on the paving in front of a row of lit bays: a, b = the ends of the facade's foot (x, y), z the
    paving level, one soft quad per bay (count, or one every `bay` metres), reaching `depth` metres out. `out` =
    (x, y) direction the facade faces (default: to the left of a -> b). All of a land's quads are in its one
    glow draw call."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    n = count or max(1, int(round(length / bay)))
    ox, oy = out if out else (-dy / length, dx / length)
    yaw = math.atan2(ox, -oy)
    for i in range(n):
        t = (i + 0.5) / n
        glow_card((a[0] + dx * t + ox * depth * 0.5, a[1] + dy * t + oy * depth * 0.5, z + 0.05), yaw, length / n * 0.85, depth,
                  color=color, intensity=intensity, flat=True)


def follow_spot(origin, target, color="#fff1d6", r=1.4, intensity=0.9, sweep=(2.0, 1.0), speed=0.3, pool_light=0.6):
    """A soft follow spot from `origin` (the lamp) to `target` (a point ON the deck): the cone in the air, a soft
    disc of light on the deck and a real pool there. Replaces any modelled cone."""
    beam(origin, target=target, r0=0.12, r1=r, color=color, intensity=intensity, sweep=sweep, speed=speed, noise=0.35)
    glow_card((target[0], target[1], target[2] + 0.05), 0.0, r * 2.6, r * 2.6, color=color, intensity=0.55, flat=True)
    if pool_light:
        pool((target[0], target[1], target[2] + 1.5), r=r * 2.2, color=color, intensity=pool_light)
