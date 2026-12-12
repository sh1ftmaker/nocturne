# Polish: the Gilded Court

Files: `blender/scripts/build_court.py`, `blender/scripts/court_parts.py`. Measured with `tools/qa.sh walk|zfight --land court
--step 10` (baseline files in the polish scratch dir, `walk_court.json`, `zfight_court.json`). Rebuild
`cd blender/scripts && NK_OUT=<checkout>/web blender -b --factory-startup -P build_court.py -- --no-preview`.

## Numbers (court only; before -> after, same commands)

| check | before | after |
|---|---|---|
| z-fighting places / weight | 163 / 42532 | 107 / 12557 (-70 % weight) |
| walk-through | 58 places, 741 cells | 38 places, 315 cells |
| sunk | 82 places, 329 cells | 31 places, 43 cells |
| head-hits | 31 places, 92 cells | 15 places, 44 cells |
| low-for-mascots | 18 places, 72 cells | 10 places, 20 cells |
| invisible-wall | 37 places, 73 cells | 40 places, 78 cells (worse by 3 places, see left) |
| floating | 9 places, 13 cells | 0 |
| lane-blocked | 10 places, 56 cells | 5 places, 10 cells |
| lane-through-object | 5 places, 6 cells | 5 places, 5 cells |
| triangles (build log) | 265032 | 264059 (-0.4 %) |

`tools/qa.sh smoke`: console clean, no unreachable marks. The zfight places are re-sampled by the tool from the walkable cells, so the
number of pictures differs a little between runs (360 before, 336 after); the weight is the tool's own.

## Found and done

**A1 / A2 z-fighting (all by cause, one fix each, nothing in a shared file)**
* Rotunda plinth: the last tread (k = 2) was exactly in the terrace's plane (z 13.0) and fought the checker over a 11 m ring, the worst
  places of the land (weight 42532 -> 24755 with that one line). The last tread is now 2 cm proud (`rotunda()` in `middle()`).
* `nk.stairs` lays a tread polygon 2 mm over every step box of the same stone: z-fight on every step of every flight and its water-stair
  copy. `court_parts.stairs` (own copy, boxes only; two-material flights still call `nk.stairs`) and the water stair's decal polygon is
  dropped. Step boxes no longer overlap by 2 cm (that put the side faces of neighbours in one plane).
* Wall caps: the side walls, the south curtain and the north wall were a box to the top and a marble cap in the same top plane. The wall
  stops under the cap now (`walls()`), and the north cap starts at `YN` (it overlapped the keep walk's paving by 10 cm).
* `face_trim`: plinth, cornice and gold line of faces running one way lifted 1.5 cm (`lift`), so the courses of two faces that meet at a
  corner are not in one plane; pilasters keep half their width off the ends of a face. The trim is no longer laid inside whatever stands
  against the face (flights, pavilion backs, the water stair): `TRIM_SKIP` and `clear_runs` in `faces()`.
* Pavilions: the entablature's front fascia and its box shared a front plane and a top (`parts.pavilion`), the roof's gold end caps and
  its plaza-stone slab shared the back plane and the top. Column capitals: the gold cap and the abacus shared a top plane (`parts.column`).
* Cut coping and threshold slabs 1.2 cm over the paving -> 2 cm. The court's wall ends 3 cm inside the border (`seam_gap`): the
  circuit's wall end was flush with it (`circuit brick <> court ashlar`, 16 views).

**A4 / A5 / A6 / A7 walkability**
* Everything the land's faces wear stands proud of them (plinth 24 cm, pilasters 18 cm, niche surrounds 37 cm) and was walkable
  through: `parts.wall_guard` puts a 42 cm collider along every dressed face (`face_guard`), and the wall colliders include the niche
  surrounds on both sides of the curtain and inside the side walls; the gatehouse front too. (walk-through, sunk and head-hits all fell after it.)
* Paving under the straight flights stood inside the step blocks (a place to stand in stone, `sunk` -0.5 to -0.9 m): `under_flight()` makes
  the whole 1 m cells under a flight holes. Flights are only partly aligned with the cells, so part of the flank cells are left (see left).
* Stair walk ramps ran along the foot of the treads (feet up to a whole rise, 17 cm, in the stone): `court_parts.stairs` lifts the ramp by
  half a rise, so the error is at most 8.5 cm either way.
* Gazebo walk discs were 16-gons over a drawn round of 11 or 18 sides: floor under the feet at the corners. They use the kit's own
  segment count and yaw now.
* The carousel's own platform (10.1 m across) hid the first tread of the rotunda plinth and the walk surface there lay 24 cm under it:
  `rotunda_apron` (1.4 m) widens the flat top, two treads of 0.4 m reach the same outer radius as before.

**A9 / A10 lanes** (`lane_court_2` moved off the benches and lamps, `lane_court_4` east leg out of the first rose-tunnel post and its
west leg 0.4 m off the throne's collider, ring lamps skipped where `lane_court_5` passes).

**A11** the two pavilion flanks that look into each side flight's gap were blank slabs 8 m tall: lit niches (`pavilion_flank_niches`).

## Checked and left

* **Chrome / measuring note** the shared qa Chrome (9351) was stopped several times by other sessions (`sbg stop --all` shares one
  session id), `tools/qa.sh` then dies with `fetch failed` or, under load, `timeout 900` kills `zfight` and leaves an empty file. Use
  `NK_QA_TIMEOUT=3000`.
* **Grain is not z-fighting** `flicker` paints the stone relief (ashlar, window niche, marble) red on walls seen close; it is the 'grainy
  by themselves' list of `zfight` and belongs to shared-geometry (B4).
* **walk-through, sunk, head-hits that remain** are mostly `Mesh/Mesh:ShaderMaterial` at the keep walk (y 96 to 97) and the west corner of
  the upper terrace (x -36, y 92): runtime meshes the tool names without a source (kit props, planting), and the partly covered cells at
  the flanks of the flights. Not traced to a line of this land's scripts.
* **invisible-wall** rose from 37 to 40 places: cells beside the new 42 cm face guards are now refused where a rail is not drawn that far
  out. Not looked at one by one. Those at x -25.45 and -12.55 on the upper terrace: the throne carried over from the hub scene brings a 12.1 x 8.8 m
  collider box, wider than what is drawn. The throne is 12 m across and fills the corner between the rose tunnel and the f3 face; I
  could not fit a better collider without moving it (not allowed: plan). A handoff to attractions (H3).
* **Show glow pools** (`show_changing/Mesh <> velvet_crimson`, weight about 1900 at the beginning): `createChanging` lays its glow pools 8 cm over `place.floor()`, which does not know the
  seating's low steps, so they cut through the steps. Runtime code (stages.js), not this land.
* **Carousel** its own flagstone floor and rim are 12 mm apart (`flagstone <> marble`, about 900): ride model, not this land.
* The remaining z-fight places are small (one to a few hundred weight each): `marble <> marble_court_border` along the cut copings of the
  diagonal flights, `ashlar_court__s40` pairs on the walls, gilt lines on the pavilions' back roofs.

## Handoffs
* shared-geometry: `nk.stairs` puts the tread polygon 2 mm over the step box (every land that builds stairs of one stone, and its walk ramp runs
  along the foot of the treads); stone relief grain (B4) on every wall seen close.
* attractions: carousel platform vs rim (12 mm); throne collider (H3); glow pools of the Changing of the Charm vs the seating steps.
