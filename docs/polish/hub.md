# Polish: hub (A1 to A14, I1)

Measured with `tools/qa.sh zfight --land hub --step 10` and `tools/qa.sh walk --land hub`, baseline in
`/tmp/claude-1005/s/946835803444/scratchpad/polish/baseline`. Files: `build_hub.py`, `hub_parts.py` only.

| check | before | after |
|---|---|---|
| z-fighting weight (places) | 92163 (279) | 45780 (240) |
| trap | 1 | 0 |
| walk-through (places / cells) | 67 / 844 | 54 / 421 |
| invisible-wall (places / cells) | 83 / 134 | 72 / 92 |
| sunk (places / cells) | 49 / 156 | 33 / 59 |
| head-hits places | 35 | 33 |
| low-for-mascots places | 24 | 15 |
| lane-blocked / lane-through-object | 3 / 5 | 3 / 5 |
| smoke | clean | clean, unreachable empty |

Triangles after: 233,983 (hub land). I1 not measured by me beyond that.

## Fixed
* A1 gates on the rim wall (largest pair, 38791 of the 92163): the rim wall ran into each land gate's own wall body,
  faces in the same planes (gate stone vs `ashlar_hub__s90_w15`). `rim()` now builds the five land gates first and ends
  the wall at the centre of each gate's flank tower (`tower_gap`), inside the tower.
* A1 stairs: `hp.stairs` (new, in hub_parts) replaces `nk.stairs` in the hub: the tread sheet stands 1.5 cm over the
  step box (was 2 mm) and the cheek walls 2 cm outside the flanks (their inner face lay in the flank's plane).
* A1/A2 compass rose and rings: brass lines, discs and rays lifted to 5.2 mm / 6.8 mm / 8.4 mm over their bands (gold
  and marble rays no longer share one height at the centre).
* A1 quay and ledge kerbs: the marble kerb is 4 cm wider than the brick face it caps, so neither side is coplanar.
* A1 grand-stair inner retaining walls: top 4 cm over the bank instead of at its plane.
* A4/A5/A3/A7 terraces (`terrace_walls`): the garden and bank terraces are solid blocks, but the ground under them was
  still walkable, so guests could step into them (and into a pocket with a dark ceiling under the garden). A thin
  collider inside each face, ground to 0.4 m under the top. Walk-through cells halved, the trap at 24.8,3.17,56 gone.
* A6 stairs: the walk ramp runs half a rise higher (it ran along the lower edge of the nosings): sunk cells 156 -> 59.

## Left, with reasons
* z-fighting is down 50 %, not 95 %. Remaining top pairs: `ashlar_hub` vs `flagstone_hub` at height 4 near y 8 to 13,
  |x| 24 to 33 (not found in the time; the source is a house base or perron); LanternTown `plaster_lime` on itself
  (`lt_build`, shared geometry); `boardwalk_lagoon` vs water (water, shared B5); `ashlar_hub__s90_w15` on itself at the
  garden stairs (-24.7, 2.1, -67); sky `ashlar_court` (court's).
* walk-through still 421 cells: mostly the alley stairs (13.4,3.17,-56 and -16,1.65,-65: a wall 0.4 to 1 m beside the
  ramp), and the `Mesh:ShaderMaterial` at -24,0,96 (a tree or a canopy, probably leaves).
* invisible-wall 72 places at height 4 around the Row and the alley mouths (house colliders wider than the drawn house);
  head-hits under the alley stairs; lanes 2, 11, 12 still blocked or through plaster/gilt; not touched.
* Not done: A11 to A14 (looked only at the arrival, the bank, the canal and a gate flank in pictures: nothing dark or
  blank seen there; no systematic pass).

## Handoffs
* shared-geometry: `nk.stairs` has the 2 mm tread lift, the cheek in the flank plane and the ramp half a rise low; the
  hub works round it with `hp.stairs`, the other lands could use the same fixes in `nk.py`. `asset_gate` places the
  frontispiece body in the same plane as a land's rim wall unless the wall stops at the tower: say so in its docs.
* tools: `tools/qa.sh` needs the browser on 127.0.0.1:9351; it was down twice during this work (I ran my own on
  another port with `NK_QA_CDP`).
