# Polish: circuit (Velvet Circuit)

Files: `blender/scripts/build_circuit.py`, `blender/scripts/circuit_parts.py`. Measured with `tools/qa.sh walk|zfight --land circuit`
(zfight `--step 10`), and for the coplanar faces of the built land a script of my own reading `circuit.glb` (pairs of
same-facing faces in one plane within 12 mm and overlapping by 0.01 m2 or more: 2641 m2 in 284 pairs at the start of that
count with a 20 mm tolerance, 298 m2 in 157 pairs at 12 mm at the end; not a repo tool). Land triangles 245306 before, 244854 after.

## Fixed

| id | where | what was wrong | what I did |
|---|---|---|---|
| A1 | every stair (grand stair, gallery and balcony flights, Stack ramp, Ledge stair) | `nk.stairs` lays the tread sheet 2 mm over the step block's own top: they fought at every tread (brick/glass pairs on every flight) | own `cp.stairs` (copy of nk.stairs) with the tread sheet 2 cm up; all the land's `nk.stairs` calls go through it |
| A1 | the roofs of every low block (`tenement`) | roof sheet 1 cm over the cornice slab (gloss/slate, 1240 m2 of overlap) | roof sheet at 2 cm |
| A1 | every block of the kit (`asset_circuitblock`) | its door slabs and recess floors lie at the block's z = the street's z (asphalt/gloss 0 mm at the Cartridge Heart's door) | blocks are built `KIT_LIFT` = 2 cm up |
| A1/A2 | `cp.screen` (all screens, 8 of them on main streets) | screen sheet 5 mm over its bezel | 2 cm, pattern 4 cm |
| A1 | footbridge grates | grate box tops in the plane of the gallery deck at both ends | 2 cm up |
| A1 | retaining walls | wall top in the plane of its chrome cap's underside | wall 2 cm lower |
| A6 | all stairs | the walk ramp ran along the nosings: treads stood 8 to 16 cm over the feet (63 `sunk` places) | the walk plane goes through the middle of the treads (+2 cm for the lifted sheet) |
| A6 | the four footbridges (incl. the High Wire) | grate boxes only: `no-visible-floor` on 8 places, 103 cells | a dark plate under the grate |
| A4 | the grand stair's landing and upper flight | solid blocks with no collider: walkers entered them from the west (245 cells through brick) | colliders for the landing (z up to under the deck) and 4 slices under the upper flight, each ending under its lowest tread |
| A4 | the west row blocks | the tenement's parapet stood 25 cm into the gallery deck | footprint 0.3 m back from the deck's edge |
| A7/A6 | open stairs (`cp.flight`) | the wedge under a stair could be walked into with treads at chest height | `cp.under_flight`: colliders in slices under the part with less than 2.1 m, which a body on the treads passes over |
| A3/A8 | the grand stair landing | it met the west gallery only at a corner (56, 29.5) | the landing deck now starts at the gallery's own edge |
| A9 | lanes 2 to 6 | 116 cells blocked, 34 at the wrong height, lane 3 on the street under its own decks, lane 5 through two blocks and a stall, lane 4 through umbrellas and the fire stair | `cp.route`: the lanes keep their drawn waypoints and are led round the colliders of the build (0.6, 0.5, 0.4 m margins) on their own level; a few waypoints moved (lane 3's z levels, lane 5's loop, lane 4's rectangle) |
| A9/A5 | gallery and balcony | benches in mid-deck left 1 m; a planter and a bench side by side shut the North Deck; a lamp stood on the bridge's mouth | benches to the rail side, the one planter dropped, street lamps skipped where a bridge crosses |

## Numbers (before, after; `tools/qa.sh walk|zfight --land circuit`)

| check | before | after |
|---|---|---|
| z-fighting weight | 54614 (318 places) | 37918 (259 places); 27952 without the Smuggler's gate, which is shared (5209 before) |
| walk-through | 92 places / 857 cells | 86 / 563 |
| sunk | 77 / 211 | 59 / 136 |
| no-visible-floor | 8 / 103 | 0 |
| floating | 4 / 6 | 1 / 2 |
| head-hits | 47 / 171 | 43 / 130 |
| lane-blocked | 19 / 116 | 2 / 9 |
| lane-height | 5 / 34 | 0 |
| lane-through-object | 17 / 23 | 4 / 5 |
| trap | 0 | 0 |
| invisible-wall | 112 / 267 | 113 / 272 |

The zfight numbers move with which places are sampled: the walkable cells changed, so the views did too. smoke: no console
errors, `unreachable` empty.

## Left, and why

* A1 target (95 %) not reached. What is left: the Smuggler's gate (see handoff), window panes against brick at 20 to 36 mm
  seen at 25 to 55 m (kit windows: depth precision, B1), thin steel members of the coaster and yard lattices crossing
  each other (5 mm, 15 to 50 m away), the yard lamp at (64, 50.6) against the Amp Sugar's wall, `asphalt` against
  `water_wetground` (shared water sheet at 19 mm).
* A4/A5/A7 in the coaster yard and along the east cliff (97, 10, -52), (95, 4, -11), (92, 4, -22): coaster bents and
  steel grids (asset_coaster, partly shared), rock, stage curtains (cloth). Not touched. `Mesh/ShaderMaterial` walk-through
  hits (186 cells) are the fog and beam volumes, not solid: the check does not skip them (tool fault, see below).
* 113 invisible-wall places: mostly in the yard and on its steps; not looked at one by one.
* A10, A11, A12, A13, A14: only the main views were looked at (Beat Street from the gate, the canyon from both ends,
  the stair, Soundcheck Square, the gallery, the yard): nothing dark, floating or open in them. Not measured otherwise.
* I1: triangles unchanged (-0.2 %); no memory measurement made.
* The `tools/qa.sh` Chrome on port 9351 was down while I worked; I ran my own on another port (`NK_QA_CDP`).

## Tool notes

* `walk-through` counts the fog and beam volumes (`Mesh/Mesh:ShaderMaterial`) as solid; they should be skipped like `SOFT`.
* The lane check reads colliders, so a lane that crosses a rail only drawn (no collider) shows up only as
  `lane-through-object`.
