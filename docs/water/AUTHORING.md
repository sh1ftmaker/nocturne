# Water authoring (lands and asset builders)

STATUS: v1.2 (v1 plus optional additions), stable. Mark kinds, prop names and the `nk` signatures below will not change; later versions only
add optional props. Runtime: `web/src/water/` (research and reasons: `docs/water/RESEARCH.md`).

## The rule

**Model the stone, not the water.** The GLB carries the bed, the banks, the basin wall, the bowls, the steps and
the rock behind a fall. The runtime draws every drop from marks: surface, depth colour, glow on the cliffs,
lamp reflections, shoreline foam, caustics, falling shells, mist, jets, rings, wakes. Do not model foam cards,
mist cards, waterfall quads or jet cones, and do not give anything the materials `waterfall` or `*_foam` any
more (old builds that do still get upgraded automatically, they just look less good than a mark).

Everything is parametric: every helper takes sizes, counts, colours and a `seed`; nothing else is needed.
All helpers are in `blender/scripts/nk.py`, take Blender coordinates (x east, y north, z up) and convert.

## 1. Still water: `nk.water(poly, z, ...)`  ->  mark `WATER`

```python
nk.water(poly, z, mat="water", style=None, glow=None, depth=None, tint=None, wave=None, foam=None,
         life=None, light=None, mesh=True, id="sheet")
```
`poly` 2D outline at height `z` (the surface). It may be generous: let it run under quays and into the banks,
the runtime finds the real shoreline itself (it photographs the bed from above once: whatever rises through
the surface, slope, pile, hull, rock or wall, becomes shore and gets foam). So:

* **Build a bed.** Any geometry below the surface: the deeper, the darker and bluer the water; shallows over
  pale sand or rock glow brightest. Shape it: a bowl, ledges, boulders, a wreck. 0.3 to 10 m deep all works.
  Without a bed the water is `depth` metres deep everywhere and has no shoreline (flat, dull: avoid).
* Things standing in the water (piles, hull, rocks) should be closed solids crossing the surface.
* Bed materials: anything ordinary (`sand`, `rock`, `stone_*`). Do NOT make the bed emissive ("lagoon_bed"
  turquoise): the glow is the runtime's.
* `mesh=True` still adds the old flat stand-in mesh (the runtime hides it). Use `mesh=False` for a concave outline.

| arg | meaning | default |
|---|---|---|
| `style` | `lagoon` (teal, luminous) · `canal` · `pool` (calm, mirrors gold lamps) · `poison` (witch green) · `fountain` · `neon` (magenta) · `moat` (dark) · `moon` | by land: lagoon=lagoon, hexwood=poison, court=pool, hub=canal, circuit=neon, revue=pool |
| `tint` | `"#rrggbb"` replaces the style's accent | style |
| `glow` | 0..2, how luminous | 1 |
| `light` | 0..2, how much of that glow lands on cliffs, quays, hulls within about 5 m (falls off by +6 m height, caustic shimmer in the first 2 m) | 1 |
| `depth` | metres where there is no bed | 1.6 |
| `wave` | 0 glass .. 1 open lagoon (calmer = sharper reflections) | style |
| `foam` | 0..1 shoreline foam | 1 |
| `life` | `"jellyfish"`, `"lilies"` or `{"jellyfish": 6, "lilies": 12}` | none |

Raw-mark only (no nk argument yet, pass through `nk.mark` if needed): `deepen` metres of extra apparent depth in
open water over a flat bed (default grows with the sheet's size, up to 4).

Reflections of lamps come from the park's real lights (every `LIGHT` mark, lamp prop and lit window within 45 m,
the 16 brightest): put lanterns along the edge of the water and they streak across it. Boats of the lagoon
ride leave wakes without asking.

## 2. Falls: `nk.waterfall(top, drop, ...)`  ->  mark `WATERFALL`

```python
nk.waterfall(top, drop, width=None, yaw=None, out=None, bow=0.0, cave=0.0, amount=1.0, style=None,
             tint=None, glow=None, mist=None, skirt=None, light=None, seed=None, id="fall")   # returns (a, b)
```
`top` is the lip: either two ends `((x, y, z), (x, y, z))` (what a rock or castle kit returns as its lip line)
or the centre `(x, y, z)` with `width=` and `yaw=` (nk yaw, 0 = falls towards the south). With two ends and no
`yaw` it falls to the right of a -> b. `drop` = metres down to where it lands (pool surface or ground).

`out` metres forward at the foot (default 0.4 to 2.5 by drop) · `bow` metres the middle bulges forward (curved
lip) · `cave` metres of stream drawn behind the lip (emerging from a cave or a skull's jaw: leave that much
floor clear behind the lip, 0.1 m under it) · `amount` 0..1 · `mist` 0..2 · `skirt=False`, `light=False` to drop
the foam at the foot / the accent light (intensity about 0.35 + drop/20, radius about drop).

Added in v1.1 (optional): `leaps=[d1, d2]` depths below the lip of ledges it strikes (foam and mist at each,
then it leaps again: model the ledges) · `spread` how far it fans out sideways as it falls (default 0.3, 0 =
straight sides) · style `lilac` (white-violet water: Hexwood's outer falls, moonlit water).

How a fall looks by default, with no tuning: a translucent body in the style's colour with streaks going down
at the speed it falls, an uneven lip, frayed sides, strands and gaps that open with height (a 20 m fall ends
as separate ropes in mist), white only at the lip, at the foot, at ledges and in tall falls, white mist, and a
light of the style's colour on the stone round the foot. All the falls of the park are two draw calls.

You model: the cliff or wall behind (keep it 0.3 m or more behind the lip line and clear of the falling
sheet, which leans `out` forward), a lip stone, and the pool (`nk.water`) or rocks where it lands. Nothing may
stand in front of the sheet within `out + 1` m. Any width 0.5 to 30 m, any drop 0.5 to 60 m. Readable from
150 m; do not hide it behind a parapet.

Added in v1.2:

* **Falls are white by default.** Every `WATERFALL` mark is drawn as white water with a blue shadow, broken into
  strands with gaps, feathered at the lip and misty at the foot, whatever the pool's style colour. Pass nothing
  to get it. `white=0` gives a sheet of the style's colour (the old look); values between mix. The accent light
  at the foot and the glow on the rock keep the style's colour. Fountain tiers use 0.55; water stairs 0.
* **Width.** 2 to 3.5 m per strand reads best; several narrow marks side by side beat one wide one (each gets
  its own seed, gaps and mist). A lip under 1.6 m is drawn 1.6 m wide and never under three quarters full, so
  drains and spouts are visible across a land.
* **Lip on the face.** A lip inside the masonry it pours from is moved out to the face with a console warning
  (`lip is 0.76 m inside the wall`): fix the mark, or pass `cave=` when the water really comes out of an opening.
* **Wakes** are a V of two foam crests and churned water, drawn behind the ride boats and any ship that moves.
  For anything else that floats and moves: `ctx.water.track(object, { beam, height, spread, life })` (beam =
  hull width in metres). Nothing to author in Blender.
* **Lagoon haze is not water.** With `?light=0` the Lagoon is deep turquoise with lantern streaks; the lavender
  wash and white haze come from the `FOGVOL` marks and haze of `docs/light/`. Keep fog volumes off open water
  (or under 0.3 density) where the water's colour matters.

## 3. Water stairs: `nk.water_stair(top, drop, run, steps, ...)`  ->  mark `WATERFALL` with `steps`

```python
nk.water_stair(top, drop, run, steps, width=None, yaw=None, amount=1.0, style=None, tint=None, glow=None,
               seed=None, id="stair")
```
A thin sheet 3.5 cm over steps you model (with a lip of foam at the foot of each riser): `steps` equal steps, total `drop` down and `run` forward, first riser at
the lip `top`. Give the steps side walls (the sheet is exactly the lip's width) and a pool at the foot.

## 4. Fountains: `nk.fountain(pos, r, ...)`  ->  mark `FOUNTAIN`

```python
nk.fountain(pos, r, tiers=(), jets=0, jet_r=None, jet_h=None, spout=0.0, basin=True, depth=None,
            amount=1.0, style=None, tint=None, glow=None, light=None, seed=None, id="fountain")
```
`pos` centre with z = water surface in the basin, `r` radius of that water. `tiers=((h, r), ...)` bowls, lowest
first: water surface `h` above `pos`, radius `r`; each brims over all round and falls to the level below.
`jets` in a ring of radius `jet_r` (default 0.78 r) arcing `jet_h` high towards the middle; `spout` = height of
the centre jet over the top bowl. You model the basin wall and floor (0.4 to 0.8 m under the surface), stem
and bowls (rim 2 cm under each tier's surface). `basin=False` if an `nk.water` sheet already fills the basin.
A kit that returns rim and jet anchors maps straight onto `tiers`, `jet_r`, `jets`.

## 5. Wet ground: `nk.wet_ground(poly, z, amount=0.9, puddle=False)`  ->  mark `WETGROUND`

Paving that mirrors the lamps, at any height, whatever its material. The materials `cobble`, `plaza_stone`,
`marble`, `marble_dark` and LanternTown paving are wet without asking. There is ONE wet-ground system in the
park: the wet mask of `web/src/modules/post.js` (screen-space reflections where the mask says so); this mark
and those material names are its only inputs. The lighting agent's lights reflect in it; it adds nothing else.

## Common mistakes (seen in the lands)

1. **The lip the wrong way round.** With two ends the water falls to the right of a -> b. Five of Hexwood's
   nine falls poured into the rock. The runtime now turns a fall round when the other side has the pool, the
   open drop or the next leap, and warns in the console (`[water] WATERFALL "id" faces the rock`): fix the mark.
2. **An emissive bed** (`lagoon_bed` turquoise, lime "poison" floors). The glow is the runtime's; an emissive bed
   blows out and hides the depth colour. Use sand or rock.
3. **Water meshes left under marks**: foam cards, `waterfall` quads, a second `water` plane 2 cm under the
   sheet. Flat ones are hidden for you, anything else z-fights or shows through. Delete them.
4. **A lip that is not level**, or `drop` that does not reach the pool (the foot hangs in the air or dives
   under the surface). `drop` = lip height minus pool surface height, both ends of `top` at one height.
5. **A fall with no rock behind it, or with rock in front of it.** The sheet leans `out` forward and fans out
   by `spread`: keep 0.3 m of wall behind the lip and nothing within `out + 1` m in front (Hexwood: boulders
   floating in the fall).
6. **`marble_dark` used to get wet ground.** Its gold veins read as glowing cracks under neon (the Circuit's
   decks). Use the material the ground should have and put `nk.wet_ground` over it.
7. **A stair that does not match its mark**: `steps`, `drop` and `run` must be the modelled steps', the first
   riser at the lip, and no dark plate on the treads (the sheet is clear: you see the tread through it).
8. **A tall fall as one piece.** Give drops over 12 m ledges and pass `leaps=`, or it is a long plain ribbon.
9. **A WATER outline that stops at the bank.** Run it under the quay and into the rock: the shoreline is found.
10. **A mark with no geometry** (no `top`, zero width, zero drop, a stair without `run`) draws nothing and
    warns in the console: read the console after a build (`node tools/check_park.mjs <port>` lists warnings).

## Old builds

A bare `WATER` mark gets all of section 1 with the land's default style. Flat `water` meshes under a mark are
hidden; `water` meshes without a mark (bowls, troughs) and `waterfall` meshes get a better material in place.
Where a `WATERFALL` or `FOUNTAIN` mark overlaps modelled `waterfall` / `*_foam` triangles, those triangles are
hidden, so you can add marks first and delete the old geometry in your next build. A `waterfall` mesh that is
a plain upright curtain with no mark is drawn as a fall by the runtime (lip = its top edge, drop = its height).

## Quality tiers (key G)

Draw calls: one per sheet in view, two for all falls, one for all jets, one per sheet with life.
Cost: `node tools/water_cost.mjs <port>` (frame-time deltas per tier against water off).
Low: 4 mirrored lamps, no rings, no glow on the land, one shell per fall, no mist, no jellyfish.
Medium (default): 10 lamps, 256 px rings, glow, two shells, mist. High: 16 lamps, 512 px rings, three shells.

## Who tints what (agreed split with `docs/light/`)

* Turquoise (or any accent) glow from water on nearby cliffs, piles, hulls, quay undersides, and the caustic
  shimmer above the waterline: **the water runtime**, from `WATER` marks (`glow`, `light`). Lands and the
  lighting system must NOT add emissive gradients, `GLOW` marks or coloured lights for it.
* The light at the foot of a fall and at a fountain: the water runtime (off with `light=False`).
* Everything else that shines (lamps, windows, neon, beams, fog): lighting.

## Raw marks (three.js space: x east, y up, z = -north)

```
WATER      pos=[cx, surfaceY, cz]  props {poly:[[x,z]..], style?, tint?, glow?, light?, depth?, wave?, foam?, life?}
WATERFALL  pos=lip centre, yaw=facing  props {top:[[x,y,z],[x,y,z]], drop, out?, bow?, cave?, amount?, mist?,
                                              skirt?, light?, style?, tint?, glow?, seed?, steps?, run?}
FOUNTAIN   pos=[cx, basinSurfaceY, cz]  props {r, tiers?:[[h, r]..], jets?, jet_r?, jet_h?, spout?, basin?, depth?,
                                               amount?, style?, tint?, glow?, light?, seed?}
WETGROUND  pos=[cx, y, cz]  props {poly:[[x,z]..], amount, puddle?}
```

## Checklist per land

1. Every body of water has a modelled bed and an `nk.water` with the right `style`.
2. Every fall is an `nk.waterfall` with clear air in front and stone behind; lands in a pool or on rocks.
3. Lanterns stand along every water edge (they are the reflections).
4. No `waterfall` / foam / mist geometry, no emissive bed, no extra turquoise lights.
