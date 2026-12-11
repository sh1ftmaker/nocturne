# Light authoring (lands and asset builders)

Runtime: `web/src/light/` (why it is built this way: `docs/light/RESEARCH.md`). Blender side:
`blender/scripts/nklight.py` (imports nothing until it writes a mark; do not edit `nk.py` for light).

## Material naming convention (asset builders: read this first)

The runtime finds emissive things BY MATERIAL NAME (the base name, `.001` suffixes ignored, any land or asset
prefix allowed: `hex_window_orange`, `circuit_neon_cyan`, `castle_window_gold`). Substring match:

| name contains | treated as | what you must model | what you get for free |
|---|---|---|---|
| `window` (not `window_dark`) | lit window | each window (or each strip of windows) is its own island of flat faces, not welded to its neighbours; emission colour = the tint, strength 2 to 3 | leaded panes, about 88 % lit at random per window and per 2.6 m bay of a long strip, a lamp on the back wall with parallax, bloom. Warm tints are pulled to amber `#ffb347` in every land and held under the white point (peak 1.3), so the glazing bars always read; green, magenta and cyan windows keep their hue |
| `neon` | neon tube / sign | thin tubes or flat strips (radius 0.03 to 0.08 m), emission colour = tube colour, strength 4 to 6 | bloom, a soft halo every 0.6 m along it, coloured light on walls and wet ground (up to 70 spill lights a land, biggest signs first). A SIGN (tubes of one colour that together span at least 1.5 x 1.5 m in one plane, up to 40 x 30 m) also gets a round wash 1.5 times its size on the wall behind it and a pool on the ground below when that is within 14 m: glow cards in the land's glow draw call, no lights; the 48 largest a land |
| `bulb`, `tungsten`, `candle` | point glow | one small closed shape per bulb (under 0.18 m across, not welded to the next), strength 6 to 9 | a twinkling halo sprite per bulb (up to 1 m), bloom |
| `lamp`, `lantern`, or a `bulb` shape 0.18 to 1.2 m across | lamp globe, lantern pane | one closed shape per globe or pane, strength 2 to 4 | the glass glows and blooms by itself; its halo is 0.6 m across at most, a third of a bulb's, `#ffd27a` (so a cluster of globes is never a white ball) |
| `glow`, `screen`, `crt`, or any other name with emission strength 1.5 or more | plain glow | anything | bloom in its own colour; islands under 0.45 m also get a halo |

Rules: emission strength below 1.5 does not bloom or halo (use that for "self-lit so it is not black": foliage,
sails). Names containing `water`, `fall`, `foam`, `beam`, `leaf`, `blossom`, `glass`, `mirror`, `puddle` are left
alone (water belongs to `web/src/water/`). Do not model light cones, glow cards or fog as geometry: ask for them
with marks. An asset builder that knows where light should go RETURNS it and lets the land place it:
bulb rows as polylines, beam fixtures as `(position, target)` or `(position, yaw_deg, pitch_deg)`.
Parts that move (under a `DYN__` node: wheels, carousels) keep their bulb halos; windows and spill do not move.

## Common mistakes

| mistake | what happens | do instead |
|---|---|---|
| Modelling every bulb as a mesh | thousands of triangles, no chase, halos double if a BULBS row is also there | one `L.bulbs(polyline, spacing)` mark per row; model at most a non-emissive bead |
| `L.searchlights` defaults on a stage (white, 60 m) | white bars that hide the land from the air | `length=15, colors=("#38d8ff", "#ff3aa8")`, or `L.stage_beams` |
| Emission strength above the cap (10, 20, 50) | nothing gained: emitted light rolls off to 3.6; older builds clipped to white discs | windows 2 to 3, panes and pumpkins 2 to 4, neon 4 to 6, bulbs 6 to 9 |
| Unlit backs: block rears, retaining walls, cliff feet with no lamp within 10 m | black faces; the top fill only reaches up-facing surfaces | `L.pool`, `L.stair_lights`, `pool=` on a bulb row, a `window` strip or a neon line on the back |
| Black or near-black base colours on roofs and rock | no light can show on them | roofs above about #4a4460; rock from `asset_rock.py` palettes (their feet and lips are lit by the runtime) |
| Welding windows into the wall or into each other, or windows under 0.3 m | one hash for the whole strip, or plain glow with no panes | one flat island per window or per strip; small ones are drawn as plain amber glow |
| A big coloured `nk.light` for mood | paints every roof and lawn in its sphere | `L.accent` (4 m) or `L.glow` (no light) |
| Modelling cones, glow cards or fog as geometry | hard wedges, no depth fade | `L.beam`, `L.follow_spot`, `L.glow_card`, `L.fog`, `L.fog_bed` |
| Fog with no lamp in it | dim violet, invisible from above | `L.fog_bed(poly, z_top, ...)` plus an `L.accent` in it |
| A fog box over open water | (now thinned by 80 % automatically) the water went lavender under white haze | fog only at the falls' feet and cave mouths (the runtime adds the falls' mist itself); `over_water=True` in the mark's props keeps a volume whole |
| A big coloured `nk.light` on a ride deck or platform to light the ride | used to paint the rock and water UNDER the deck; lamps above a deck or roof no longer reach what lies under it | light the underside with `L.pool` below the deck, or leave it to the water's glow |
| Glow cards behind big neon signs | doubles the automatic wash | nothing: every neon sign washes its wall and the ground by itself |

## Quick start (ten lines)

```python
import nk, nklight as L                                   # in your land script; positions are Blender coords
L.bulbs(rail_polyline, spacing=4.0, size=0.6, pool=8.0)  # lanterns along a balustrade you already built (+ light pools)
L.bulbs(cornice_polyline, spacing=0.45, pattern="chase") # roofline / marquee bulbs; all of a land's bulbs = 1 draw call
L.festoon(post_a, post_b, sag=0.8)                        # a hanging string between two fixings
L.glow_card(arch_centre, yaw, w=3, h=4, color="#ffb45a")  # amber light inside a pavilion arch or doorway
L.neon_sign("heart", pos, yaw, w=3, h=3, color="#ff2e9e") # or L.neon(polyline, color=...): tube + halo + wall spill
L.searchlights(crag_points, length=60)                    # or L.beam(origin, target=...), L.lighthouse(pos), L.stage_beams(fixtures)
L.fog_along(ravine_centreline, width=10, height=3.5, color="#b9a6ff", density=0.1)   # fog you can see from 100 m
L.accent(pos, "#62ff7a")                                  # coloured glow that does NOT paint the lawn (not nk.light)
# windows, neon, bulbs modelled as geometry: just NAME THE MATERIAL right (table below) and they light themselves
```

Preview: `python3 tools/overlay_server.py build/v3 <port> build/websnap/web`; `?light=0` turns the whole
module off for a before/after; `__nk.light.stats` in the console says what it found.

## Bulb rows (the polyline format)

A row of bulbs is ONE mark, not geometry: `nklight.bulbs(points, spacing=0.5, color="#ffcf7a", pattern="steady", ...)`
with `points` a polyline in Blender coordinates `[(x, y, z), ...]` (world space, metres: the line the bulbs sit
on, 5 to 10 cm outside the surface). An asset builder returns such polylines (a list of lists of points, plus
optionally a pattern name per row) and the land passes each to `nklight.bulbs`. The mark it writes:

    {"kind": "BULBS", "id": "<pattern>", "pos": <first point, three space>, "props": {
       "points": [[x, y, z], ...] (three space), "spacing": 0.5, "color": "#ffcf7a", "size": 0.35,
       "intensity": 1, "pattern": "steady|twinkle|chase|alternate|flicker|pulse|sparkle|wave", "speed": 1,
       "sag": 0, "closed": false, "pool": 0, "seed": 0, "mode": "points" (a bulb AT each point instead)}}

`sag` (metres) hangs each span (festoons); `pool` (metres) puts a small real light under the row every so many
metres (stairs, balustrades). Either mark a row with BULBS or model its bulbs as small shapes with a `bulb`
material: geometry bulbs get a halo each automatically but cannot chase. Never both for one row, or the glow
doubles. A visible glass bead under a BULBS row wants a NON-emissive material.

## Marks and helpers

All helpers are in `nklight.py` with docstrings; everything is parametric (spacing, counts, colours, patterns,
seeds) and takes the geometry you already have (a polyline, a segment, a ring), never hand-listed bulbs.

| mark | helpers | props (three space in the manifest) |
|---|---|---|
| `BULBS` | `bulbs`, `bulbs_rail(a, b, z)`, `bulbs_ring(centre, r)`, `bulbs_arch(a, b, z, rise)`, `festoon`, `festoons`, `marquee(pos, yaw, w, h)`, `bulb_points(points)`, `stair_lights(a, b)` | above |
| `GLOW` | `glow(pos, color, size)`, `accent(pos, color)`, `glow_card(pos, yaw, w, h)`, `window_spill(a, b, z)` (warm quads on the paving before lit bays), `follow_spot(origin, target)` (beam + disc + pool on the deck), `niche_light(pos)` (pale turquoise light and glow in a niche, a cave mouth or behind a fall) | `color, size, intensity, pattern, speed, light` (real light, 0 = none) `, radius`; id `card`: `w, h, flat` |
| `NEON` | `neon(points, color, radius)`, `neon_sign(shape, pos, yaw, w, h)` | `points` or `shape` (ring heart bolt star arrow note moon frame line zigzag) `, w, h, color, radius, intensity, spill, flicker, closed, smooth, off` |
| `BEAM` | `beam(origin, target=...)` or `beam(origin, yaw_deg=, pitch=)`, `searchlights(points)`, `stage_beams(fixtures)`, `lighthouse(pos)`, `moon_shaft(pos)`, `haze_shaft(pos)` | mark yaw + `pitch` (radians up), `length, r0, r1, color, intensity, sweep [yaw, pitch] (radians), speed, phase, spin (rad/s), noise, moon, flare, far` |
| `FOGVOL` | `fog(pos, size, yaw)`, `fog_along(polyline, width, height)`, `fog_bed(poly, z_top, color, density)` (a level bed in a ravine or basin, visible from above), `ground_fog(poly, z_low, z_high, depth, color, density)` (a thin layer ON the walkable ground: between houses, at terrace feet) | pos = centre of the base; `size [x, height, y], color, density, falloff, soft, noise, glow, far, over_water`; id `box`, `ball` or `ground` (then `falloff` = the layer's depth in metres) |
| `LIGHT` (existing `nk.light`) | `pool(pos, r)` | new optional prop `glow`: size of the faint halo it gets in the air (default 1.5, 0 = none) |

Existing content is dressed without changes: `bulb` / `neon` / `window` materials, `nk.light` marks (halo),
`mist` EMITTER marks (each becomes a fog ball that reads from 100 m), LanternTown lamps (halo) and windows
(lit ones brightened, about 88 % of the dark panes lit from behind), lamp props.

## Light budget, coloured accents, stairs

* Real lights go through the light grid: what a pixel pays for is the 6 / 8 / 16 brightest lights of its 4 m
  cell (Low / Medium / High), never the total. The "40 lights" budget in LAND_AGENT.md is for big `nk.light`
  marks (radius 10 and up). SMALL lights (radius up to 6 m: `pool=`, `L.pool`, `L.accent`, neon spill) are
  outside that budget; keep a land under about 250 of them and no more than 6 overlapping at one spot.
* Stairs, cliff feet, niches: `L.stair_lights(a, b)` per cheek, or `pool=` on a bulb row. Do not add `nk.light`s.
* Coloured accents (poison green, witch violet): `L.accent` (a glow plus a 4 m light) or `L.glow` (no light at
  all). A 13 m coloured `nk.light` paints every roof and lawn inside its sphere: lights do not stop at walls.
* Fog colour: fog takes the colour of the lamps inside it. Green fog = fog + `L.accent` in it.
* Each land's ambient tint, fog colour, grade and window tint live in `web/src/light/atmosphere.js` (`LANDS`):
  hub amber, court white-gold, hexwood poison green, circuit magenta/cyan, lagoon turquoise from below, revue
  warm white on crimson. They blend over about 12 m at the seams. Ask the light agent to change them.
  Also per land there: `top` (fill on up-facing surfaces only, in the land's colour: roofs, decks and floors
  read from above), `haze` (the same laid on whatever the albedo: the Circuit's tar roofs), `floor` (how much
  of each lamp's light its floors lose: 0.4 in the hub and the Court, so pale paving keeps its pattern between
  lamps), `farDim` / `farTint` (how the OTHER lands' far meshes and shells look from inside this one: Hexwood
  sees them at 0.35 in `#6a5a9a`), `flood` (the castle's floodlights from here: 0.6 from Hexwood).
* The castle and its crag (everything north of the park wall) are floodlit by the runtime: warm `#ffe2b8` on the
  south fronts from two banks at the castle's foot, nothing on sides and backs (the moon's), a third of it on the
  crag. Nothing to place; do not add `nk.light`s up there. For it to read ivory the castle's walls need a pale
  albedo and NO dark vertex bake on open wall (see `docs/materials/AUTHORING.md`: R = occlusion, G and B 0.5).
* The afterglow from the south-west (`#ff8a78`) and all lamps stop under decks, arcades and roofs (the same
  picture from above that shades the ambient), so the underside of a platform is dark and takes the water's glow.
* The moon is at 9 degrees east of north, 20 degrees up, 12 degrees across (`SKY_MOON` in `modules/sky.js`):
  just right of the castle from the park gate, over the northern skyline from every land. Put a landmark you want
  moonlit against the sky on a north-south sightline.
* Outside the walls: a mist sea lies below y = -4 (three space) everywhere outside the park bounds, and the sky
  has two ranges of mountains. Land scripts need do nothing; do not build a ground plane out there above -4.

## Who owns what next to water and wet ground

* Water surfaces, falls, their glow on nearby rock (the "water glow map" read by every lit material through
  `core/lighting.js` `extras`) and wet ground / puddles (`WETGROUND`, the wet mask, the SSR normal) belong to
  the water module (`web/src/water/`, `docs/water/`). ONE system: light adds none of its own.
* Light owns the bloom, the tone curve and the reflected-light roll-off. For the bloom to treat water well:
  emit turquoise as EMISSIVE (it is exempt from the roll-off) at 1.2 to 2.5 for glowing water and up to 4 for
  foam crests and fall cores; anything above 0.85 starts to bloom, 2.4 blooms fully. Mist at a fall's foot:
  `L.fog(pos, shape="ball")`; a light pool in a niche: `ctx.lights.add({ radius <= 6 })` or `L.pool`.
* Shade under decks, arcades and eaves: do NOT bake vertex AO in Blender. `web/src/light/skyvis.js` draws the
  park once from above (height of the topmost shadow-casting surface) and every lit material cuts its ambient
  where a roof stands more than 0.7 m over it. Anything that should shade must cast shadows (the default).

## Bloom rules (so nothing clips to a white disc)

* Reflected light is capped at 2.4, emitted light at 3.6 with its hue kept: a strength above about 4 buys
  nothing. Windows 2 to 3, lantern panes and pumpkins 2 to 4, neon 4 to 6, bulbs 6 to 9 (they are small).
* Halo sprites step back when the lamp fills the screen; lamp halos (kit lamp posts, `lamp` / `lantern`
  materials, globes) are at most 0.6 m across in `#ffd27a` at a third of a bulb's strength, bulb halos 1 m.
* Beams take their colour from the mark and default to 15 m (60 m is for `searchlights` on a castle or a
  theatre roof: pass `length=15, colors=("#38d8ff", "#ff3aa8")` for a stage). Aim a beam DOWN with `target=`
  and add `L.pool(target)` for the pool on the deck. Do not model cones as geometry.
* Warm spill on paving before a lit bay: `L.glow_card(pos, yaw, w=3, h=3, flat=True)`.
* Roofs and floors between lamps get a faint top fill, stronger from the air; it cannot colour a black
  albedo much, so keep roof base colours above about #4a4460.

## Ground and rock

* Ground and wall materials (cobble, plaza stone, rock albedo, strata, moss) belong to the materials system
  (`web/src/materials/`, `docs/materials/AUTHORING.md`); wet paving to the water module. Light only lights them.
  A per-land ground tint is on offer in `LANDS[...].ground` and `ctx.light.atmosphere.groundTex` (unused).
* Every `rock_*` material (all `asset_rock.py` palettes) gets, at run time: the colour of the place and of nearby
  lamps in the 4 m above its foot, a warm rim on lips, and the water's glow from the water module. Nothing to do
  in Blender; do not darken rock below its palette.

## Ground fog (a land switches it on with one call)

    L.ground_fog([(x0, y0), (x1, y1), ...], z_low, z_high, depth=1.5, color="#b9a6ff", density=0.05)

`poly` is the outline of the part of the land that gets it (its bounding box is used; the whole land is fine),
`z_low` / `z_high` the lowest and highest walkable level in it. The layer follows the walkable ground (height
field and walk triangles), so each terrace has it at its own foot and stairs carry it up; it thins to nothing
`depth` metres up, breaks into wisps, takes the colour of the lamps standing in it and is absent over open
water. It is one more volume in the land's one fog draw call (mark `FOGVOL`, id `ground`). density 0.03 wisps,
0.05 a veil at knee height, 0.09 hides your feet. Keep `fog_bed` for a ravine that should be filled.

## Measuring cost (when the GPU is idle)

    sbg start ab-new -- python3 tools/overlay_server.py build/v3 8882 build/websnap/web
    node tools/light_ab.mjs 8882            # same tab, same views, light module parts toggled, per tier
    sbg stop ab-new

Prints median and best ms per frame and draw calls for Low / Medium / High with everything on, without the
volumes pass, and with the module's shading and sprites off.
