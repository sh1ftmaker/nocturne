# Hexwood polish (area owner: hexwood)

Measured with `tools/qa.sh zfight --land hexwood --step 10`, `walk --land hexwood`, `smoke` (own headless Chrome on a
private debug port, because the shared qa browser on 9351 was not running). Baseline = the files in
`polish/baseline/`; "now" = this branch, rebuilt. Triangles 246790 -> 245355 (-0.6 %).

## Numbers

| check | before | after |
|---|---|---|
| z-fighting places / weight | 243 / 52487 | 171 / 24746 |
| walk: sunk | 170 | 140 |
| walk: lane-through-object | 52 | 46 |
| walk: other checks | unchanged within +-2 | |
| smoke | clean, nothing unreachable | clean, nothing unreachable |

## Fixed

* **A1, stairs (hexwood_parts.stairs, used by build_hexwood.stairs).** `nk.stairs` drew every step as a full-height
  block (side faces of neighbouring blocks lying on each other), a tread 2 mm over the block top, and a cheek wall whose
  inner face lay in the blocks' side face. Replaced in our script by one stepped solid (every face once), the tread is the
  block top itself, the cheek stands 2 cm off. Biggest single source (stone_gothic against plaza_stone at all 11 flights).
* **A6, stair walk surface.** The ramp ran along the far edges of the treads (feet up to a riser, 17 cm, inside the
  stone). It now runs through the middle of the treads (+-8.5 cm).
* **A1, park wall on the Revue seam.** `nk.rim(thick=0.92)`: its inner face lay in the same plane as the Revue's marble
  (11 places, the worst pair on the list).
* **A1, landings and bridge heads in the terrain's plane.** The Yard switchback landing was cut to exactly its own
  height; cut 25 cm lower. A wrapper on `nk.deck` lifts any to-ground deck whose top is within 3 cm of the terrain by
  2.5 cm (bridge heads on the Midway, the long stair landing).
* **A1, swing ride.** Legacy chairs: pink seat and purple back share side and bottom planes (6 places, 5925 weight).
  `hp.sink_seats` shrinks the seat inside its own axes; no pair left.
* **A13/A6, rope bridge.** 7 cm gaps between planks showed the ravine; a tarred backing board under the planks
  (no-visible-floor on the bridge was 6 places).
* **A3, manor crag lip.** The crag floor (30 m) ends at x = -47.15 and falls 3.5 m per m to the court's seam height
  inside the park wall; the east half of the manor stair's top step opened onto that fall. Iron fence along the lip.

## Not fixed

* **Traps, 4 places / 45 cells (A3)**: the pit between the manor stair, the crag and the park wall (cells at x = -45,
  y 79..103, z 19..24) is still entered somewhere along the bastion edge and has no way back; the fence only moved the
  entry. The root is the seam rule: terrain is forced to the court's height on x = -44 (a 3.5 m/m slope under and beside
  the manor stair). Also (-99.6, 26, -94) (a strip outside the west fence on the Hill) and (-70, 8, -34) (a one-cell slot
  under the Midway Top rock). Needs the terrain function (shared) or a visible closure I could not place without the
  geometry in front of me.
* **Cliff skin against terrain** (rock_hexwood vs cobble/rock, ~2900 weight): `asset_rock.cliff` faces cut the terrain's
  steep rock slope at coincident planes. Shared asset.
* **Houses (LanternTown/asset_hexhouse)**: ashlar vs rubble (2492), gilt vs planks (1767), plaster vs window/planks
  (~1500). Not made by a call in this script (no face of ours within 3 cm of those points).
* **A4/A5 walk-through, invisible walls, sunk, head-hits, lanes (A7, A9)**: seat-bowl benches and many rocks have no
  collider that fits, 100 invisible walls; lanes cross the ravine path and the Hill stage. Not touched (no time left to
  look at each; counts above).
* A2, A8, A10, A11, A12, A14: not separately examined.

## Handoffs (shared-geometry)

* `nk.stairs`: tread 2 mm over block top, blocks overlapping in side faces, cheek inner face in the block's side plane,
  walk ramp along the tread edges. `hexwood_parts.stairs` is a drop-in that could replace it for every land.
* `nk.waterfall`: ribbons and proxy mesh in one plane (hexwood 1117).
* `nk.rail`: double posts at polyline joints (iron vs iron, 805).
* `nk.rim`: no inner-face offset against a neighbour's wall on a seam.
* `asset_hexhouse` windows/trim vs plaster; `asset_rock.cliff` against terrain.

## Round 2 (reviewer findings)

* **hexwood_parts.stairs docstring and `tread_lift`**: reproduced by reading the code; the docstring was wrong (the tread is
  the stepped block's own top, `tread_lift` was never used, only cheek colliders are laid). Fixed: argument removed (no
  caller passed it, grep), docstring rewritten. No change in geometry; `py_compile` clean.
* **Trap beside the manor stair (24 cells)**: not fixed here, as the reviewer says. The cause is the seam rule forcing
  terrain to the court's height at x = -44, in the terrain function (shared-geometry). Handed off. The other two traps,
  (-99.6, 26, -94) and (-70, 8, -34), also remain.
* **Walk counts (walk-through 97, invisible-wall 104, head-hits 59, lane-blocked 30, sunk 140), and A2, A8, A10, A11, A12,
  A14**: still not worked through. The reviewer's reading of the invisible-wall and lane figures (bucket shifts of old
  places, not new faults) matches what I see; I did not re-measure this round.
* **West stair on the Mile (pale tread strips left, dark cobble right)**: identical in the baseline, so not caused by
  this branch; looks like terrain showing over half the stair. Handed to shared-geometry (terrain/stair routine).
* **Remaining z-fights** (house kit, cliff skins, waterfall ribbons/proxy, doubled rail posts): shared modules, handed off
  as listed above; they still show on the zfight list.
