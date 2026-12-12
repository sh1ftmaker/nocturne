# Polish: lagoon

Scripts: `blender/scripts/build_lagoon.py`, `blender/scripts/lagoon_parts.py`. Measured with `tools/qa.sh walk|zfight --land lagoon`
(zfight `--step 10`, as the baseline) against a copy of the rebuilt land laid over `web/` (`--over`). Offline, a small script
read the GLB and listed every pair of up-facing horizontal triangles within 6 mm of each other (not part of the repo).

## Found, fixed (A1, A2, A6)

| id | where | wrong | done | measured |
|---|---|---|---|---|
| A1 | `house()`, `north_row`, `westquay_houses` | a kit house's floor deck lay in the plane of the quay, street and ledge it stands on: `boardwalk_lagoon` against `flagstone_lagoon` was 22 of the 192 places and 57 k of the 84 k weight (Harbour Street, both quays, the ledge) | one parameter `LIFT = 0.02`: houses are built 2 cm up, the kit rows get `ground = rock_z + LIFT` | offline pairs: 1120 + 243 + 147 + 227 triangle pairs on the streets and quays, 0 after |
| A1 | stair head, bridge head, gate deck, tavern terrace, crag bridge, lighthouse base | decks and the lighthouse's foot lay on the street / ledge / crag at the same height | `+ LIFT` on their z; the rock under the bridge head lowered 3 cm instead of raised 2 | same |
| A1 | `lp.masonry` | wall top in the plane of the ledge paving | wall body 3 cm under its cap | same |
| A1/A12 | boats | rowboats and lantern boats sat in the water sheet (`BOAT_LIFT = 0.04`) | lifted 4 cm | water/boat pairs gone offline |
| A1/A6 | all five `stairs()` | `nk.stairs` draws a block whose top is 2 mm under a second tread (fights at any distance) and lays the walkers' ramp through the treads' front edges (feet one full rise, 17 cm, in the stone at the back) | `lp.stairs`: the tread is the step's own top, risers and flanks only, ramp through the tread middles; kit flights (`kit_register`) get the same 8.5 cm | sunk 42 to 14 places; stair triangles 5124 to 3924 |
| A4/A6 | crag pillar | the rock pillar of the crag stair stood 0.7 to 1.0 m over its deck (cap 1.5 m: `lp.cliff` drops `cap=` and `relief=` keywords) | stops 0.3 m under the deck with the walk-edge kit like every wall under a walk | sunk -0.67 m at 87,15,30 gone |
| A4 | headland's back | its collider lay 0.3 m INTO the rock (sign of `lp.offset`) and the rock's relief stands 1 m out: 34 cells walked through rock at 59,8,38 | collider 1.2 m out on the street side; lane_lagoon_1 re-laid at y -36.9 (0.7 wide) | walk-through at the rock: 0 |
| A4 | west bank | the bank faces over the ledge used the full relief kit, the collider at +0.15 m | walk-face kit (as the street faces), collider +0.4 | walk-through 24 cells at 30,1.5,49 gone |

## Numbers

| | before | after |
|---|---|---|
| z-fighting places / weight (`zfight --land lagoon --step 10`) | 192 / 83953 | 130 / 18201 (5.4 k of it is the Circuit's gate) |
| walk-through / sunk / low-for-mascots / head-hits | 35 / 42 / 18 / 18 | 31 / 14 / 9 / 12 |
| invisible-wall / lane-blocked / lane-through-object / trap | 66 / 24 / 27 / 0 | 69 / 22 / 24 / 0 |
| smoke | | console clean, nothing unreachable |
| lagoon triangles | 221168 | 219209 |

## Left (with reasons)

* `boardwalk_lagoon002` against itself at 96,-1.4,61 / 75,3.7,53 / 74,-4.2,56 and `planks_lagoon003` pairs: decks of kit
  houses on the hillside cluster and block lie in the plane of the landing under them. Inside `asset_shanty.cluster`/`build`:
  handoff shared-geometry.
* `nk.stairs` itself (2 mm second tread, ramp at the front edges) is still what the other five lands call: handoff shared-geometry.
* `gilt` against `planks_circuit` at 61 and 67, 11.8, -22.8 (the Circuit's portal gate, 5.4 k of the 18 k weight that is left): circuit.
* The Crimson Excuse: `planks_lagoon001`/`velvet_red` at 43,3.9,-49.5 coplanar, `paintmetal` 2.45 m clear at 43,1.1,50, and its
  collider box (x 35.9 to 46.1, y -52 to -73) lies across `lane_lagoon_5` (22 + 21 blocked cells): the lane runs through the ride.
  A way to the bridge exists only round the box; the ride and its fence belong to attractions, so the lane was left. Handoff.
* Rock/wall "grain" (ashlar, planks, 18 k): not z-fighting, it is B4 (shared).
* Invisible walls (69), the lanes through barrels/props on the quays, and foliage walk-through (palms at 94,15,27) were not
  worked through: not looked at one by one; "walk-through can be leaves".
* A11/A13/A14: tour pictures (14 places, `/tmp/nk-qa/lagoon_t2`) showed nothing dark, blank, floating or open to the sky; lamps
  are glowing lanterns. No change made.

## Round 2 (after the hostile review)

Measured with `tools/qa.sh walk --land lagoon --step 10` on the rebuilt land (the run before this round reproduced every
number the reviewer gave).

| finding | cause found | done | measured |
|---|---|---|---|
| lane_lagoon_1 blocked at 44.41,8,40.11 (4 cells) | `out_back` got its waypoints out of order: `STREET_STAIR[1] + 1` is x 45, then `HX0 - 4` is x 41.5, so the lane ran to 45, doubled back 4 m and went on: a hairpin whose far side lay in the headland collider's west chamfer. Not "the lane moved its fault": a wrong list | the list is in order now: stair head, a bend at x 43.5 into the lane along the back, `(HX0 - 1, yb)` | lane_lagoon_1 blocked 0 places (round 1: 2; baseline: 2) |
| lane_lagoon_1 blocked at 85.82,8,38.84 (4 cells), also in the baseline | its east end ended at `CRAG_X_AT - 4.5` = x 85.8, in the cheek of the crag stair (x 86.1 to 89.1, z 42 up) | ends 1.8 m short of the stair's west edge | gone |
| walk-through 9 cells at 88.69,12.78,34 (baseline 7) | the crag's west face (`cr[4], cr[5], cr[0]`) used the full relief kit (1 m out, talus) and stood into the crag stair's east edge (x 89.1) | the face gets the walk-face kit like every face along a walk | the 9 cells (and one head-hit, one lane-through-object on lane_6) gone |
| invisible walls on the headland's back, west end (44.7,8,38.85 x3, 48,8,37.9 x2) | the back's collider 1.2 m out was right for the full relief, but the face is drawn with the 0.5 m walk-face kit: air of 0.7 m | the last four points of the collider (the west half and chamfer) come in to 0.7 m, the straight east part stays at 1.2 m | no walk-through at the rock; the two places at 44.7 and 48 are 1 cell each (44.65,8,39.8; 49,8,38) |

The reviewer's report-accuracy point is right. Against the baseline the round-1 numbers hid 9 new findings; the review's
list was 44.7/48/65.4/93 invisible walls, three on the west bank (31,1,58/66/71) and the rock above. Now new against the
baseline, matched within 3 m: invisible-wall at 49,38 / 51,39 / 52,39 / 45,40 (the headland's collider, 1 cell each, air
gap of a few decimetres: the check walks a 1 m grid), 31,66 and 31,71 (west bank: its collider is 0.4 m out, face 0.5
relief: 1 cell each), 65,43 (1 cell, beside the east belvedere) and 93,57 (the quay's east edge). All eight are 1 cell.
Not changed to chase a number: these are 1-cell
slots between a collider and a drawn face a grid cell apart.

Totals now against the baseline (`walk --land lagoon --step 10`, places): invisible-wall 66 to 71, sunk 42 to 14,
walk-through 35 to 30, lane-through-object 27 to 22, lane-blocked 24 to 20, low-for-mascots 18 to 9, head-hits 18 to 11,
trap 0 to 0. The invisible-wall count is 5 worse (round 1: 3 worse); the cause is above; no one of them blocks a way.
z-fighting (`zfight --land lagoon --step 10`): 131 places, weight 18272 (baseline 192 / 83953). `tools/qa.sh smoke`: console
clean, `unreachable: []`. Triangles (NK lagoon log): 218990 against 221168 at the start (-1.0 %).

Still open, handed off, as in the review: `boardwalk_lagoon002` on itself at 96.3,-1.4,61.2 and 75.3,3.7,53.1 and the
`planks_lagoon003` pairs (shared-geometry, `asset_shanty.cluster`/`build`); `gilt` against `planks_circuit` at 61.25 and
66.67, 11.84, 22.8 (circuit); `planks_lagoon001` against `velvet_red` at 43.1,3.9,49.5 and `lane_lagoon_5` through the Crimson
Excuse's collider (22 + 21 cells; attractions).

## What was not measured (A11 to A14, I1)

A11 (dark corners), A13 (lamps), A14 (ambience) were judged only from 14 tour pictures (`/tmp/nk-qa/lagoon_t2`) and, this
round, from four more of the headland's west end and the crag stair, which look lit, open and whole. No tool in `tools/qa.sh`
measures a view triangle count (I1); the only number is the land's triangles: 218990 now, 221168 at the start, so the
lagoon's views did not get heavier, but "under the limit" itself was not measured.
