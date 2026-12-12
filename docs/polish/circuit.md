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
| A1 | the Smuggler's gate sign, Puddle Square (largest pair, was handed to shared-geometry) | the gilt bands either side of the sign (1.52 x 0.12 m) were not the gate's: `nk.rim`'s piers stand either side of the only gap in this land's rim, 1.6 m wide, their gilt caps exactly in the plane of the gate's own wall face (0 mm, violet paint) | `nk.rim(..., pier=False)` from build_circuit.py: the gate brings its own piers, lights, colliders. Found by tracing `nk.add` callers, not by guessing at asset_gate. (`asset_gate`'s sign slabs at offset 0 are hidden back faces: lifting them changed nothing, dropped again) |
| A1 | Amp Sugar's back wall, head of the yard alley (64.13, 12.08, -50.15), 0 mm, seen 32x | the transplanted legacy stall lays a steel post flush with its brick | `lift_flush`: the faces of that post that look into the yard 2 cm out (the transplant itself is untouched) |
| A1 | window panes against brick and shop windows against shop interiors (about 14 places, 12 to 41 mm, seen at 20 to 50 m) | they were not depth precision of the kit but circuit_parts' own layers: panes of `tenement` and `windows_grid` 3 cm off the wall, shopfront layers (interior, glass tint, door, amber pane, plinth course) 1 to 1.5 cm apart | panes 7 cm out (`PANE`), shopfront layers 3 cm apart, the door 3 cm in front of the plinth course |
| A9 | lane 6 (the High Wire) | ended in The Green Room's nook (mesh, not collider) and began in roof clutter on the Stack: 2 places / 9 cells blocked | the lane runs the bridge only, from the Stack's roof edge to the Ledge's start, stopping short of the nook |
| A9/A5 | gallery and balcony | benches in mid-deck left 1 m; a planter and a bench side by side shut the North Deck; a lamp stood on the bridge's mouth | benches to the rail side, the one planter dropped, street lamps skipped where a bridge crosses |

## Numbers (before, after; `tools/qa.sh walk|zfight --land circuit`, zfight with `--step 10`)

| check | before | round 1 | round 2 (now) |
|---|---|---|---|
| z-fighting weight | 54614 (318 places) | 37918 (259) | 18596 (224) |
| walk-through | 92 places / 857 cells | 86 / 563 | 86 / 563 |
| sunk | 77 / 211 | 59 / 136 | 59 / 136 |
| no-visible-floor | 8 / 103 | 0 | 0 |
| floating | 4 / 6 | 1 / 2 | 1 / 2 |
| head-hits | 47 / 171 | 43 / 130 | 43 / 130 |
| lane-blocked | 19 / 116 | 2 / 9 | 0 |
| lane-height | 5 / 34 | 0 | 0 |
| lane-through-object | 17 / 23 | 4 / 5 | 3 / 4 |
| trap | 0 | 0 | 0 |
| invisible-wall | 112 / 267 | 113 / 272 | 113 / 272 (see below) |

The zfight numbers move with which places are sampled. smoke: no console errors, `unreachable` empty. Triangles 245306 at the
start, 244401 now. The z-fighting weight is 34 % of the start (A1 target, 95 % off, not reached).

## Left, and why

* A1: what is left in the top of the list: brick against a chrome cap at the yard stair's retaining wall (68, 10.01, -36.39,
  0 mm, seen 15x: a flicker picture of that view showed no red pixels), the shared water sheet against asphalt (20 and 35 mm,
  B5, shared-geometry), neon tubes crossing (52, 7.7, -23.4), thin steel members of the coaster and yard lattices (asset_coaster,
  attractions), the gate wall's own overlapping panels (65.1, 13.3, 21.2, in asset_gate), kit windows at 21 mm in the far
  canyon (asset_circuitblock, `RECESS` pane at the back of a reveal; I could not tell which neighbour it meets).
* A4/A5/A7 in the coaster yard and along the east cliff (97, 10, -52), (95, 4, -11), (92, 4, -22): coaster bents and
  steel grids (asset_coaster, attractions), rock, stage curtains (cloth). Not touched. `Mesh/ShaderMaterial` walk-through
  hits (186 cells) are the fog and beam volumes, not solid (tool fault, see below).
* A5, 113 invisible-wall places: looked at now. The top places (55, 8, -5), (55, 8, -26), (77, 8, -32) are gallery decks with
  a drawn rail along the edge (pictures with the camera at the edge show full rails): the check reads the rail's collider
  as a wall nothing draws. The ones in the yard (91, 10, -59), (82.9, 10, -58), (96, 10, -58) are not looked at.
* A9: lane 5 no longer has its east loop past the Amp Sugar stall (the router could not lead it round the stall and the
  blocks; that waypoint is on no lane, a question for navigation). Lane 5 still passes through a fog volume (tool fault) and a
  coaster member at (74.3, 10, -45); lane 4 has 1 hit at (81.35, 4, -4.15) (a fire stair member).
* A10, A11, A12, A13, A14: only the main views were looked at (Beat Street from the gate, the canyon from both ends, the
  stair, Soundcheck Square, the gallery, the yard, the Smuggler's gate from Puddle Square, a shopfront in Beat Street):
  nothing dark, floating or open in them. Not measured otherwise.
* I1: triangles -0.4 %; no memory measurement made.
* The `tools/qa.sh` Chrome on port 9351 went down more than once while I worked, and zfight takes 5 to 25 minutes on this
  machine when it is busy; I ran my own Chrome under `sbg` on 9351 when it was down.

## Tool notes

* `walk-through` counts the fog and beam volumes (`Mesh/Mesh:ShaderMaterial`) as solid; they should be skipped like `SOFT`.
* The lane check reads colliders, so a lane that crosses a rail only drawn (no collider) shows up only as
  `lane-through-object`.
