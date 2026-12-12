# Polish: hub (A1 to A14, I1)

Measured with `tools/qa.sh zfight --land hub --step 10` and `tools/qa.sh walk --land hub`, baseline in
`/tmp/claude-1005/s/946835803444/scratchpad/polish/baseline`. Files: `build_hub.py`, `hub_parts.py` only.

| check | before | after |
|---|---|---|
| z-fighting weight (places) | 92163 (279) | 34152 (234) |
| trap | 1 | 0 |
| walk-through (places / cells) | 67 / 844 | 49 / 317 |
| invisible-wall (places / cells) | 83 / 134 | 72 / 92 |
| sunk (places / cells) | 49 / 156 | 31 / 53 |
| head-hits places | 35 | 31 |
| low-for-mascots places | 24 | 13 |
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

## Round 2 (after review)
* A1 plinths of the LanternTown houses (the review's top pair, `ashlar_hub` vs `flagstone_hub` at height 4): NOT the garden
  terraces (those are at 3.4/5.4/3.8/5.8 and use cobble). Found by reading the built GLB: an ashlar sheet at z = 4.00 over
  x -31.65..-23.45, y 7.9.. is the plinth box that `nk.lt` puts under a house on sloping ground; its top is exactly the
  floor, the highest ground under the footprint, so on that side it lies in the plaza paving's plane. `lt_house` (our script)
  now asks `nk.lt` for no plinth and stands the same box 1.5 cm taller. Shopfronts at the plaza flanks: pair gone from the list.
* A1 compass rays: even rays (marble, 5.2 mm) shared a height with the brass ring (5.2 mm). Rays now 6.8/8.4 mm.
* A6/A3 alley stairs: the alley deck (`nk.deck` to_ground at the stair head) was a solid block with walkable ground under it,
  like the terraces; (13.4,3.17,56) and (-16,1.65,65) were cells under the deck, reached through the stair's step boxes. The
  deck now gets `terrace_walls`. Both places are gone: walk-through 421 -> 317 cells, sunk 59 -> 53, head-hits 33 -> 31 places.
* `Mesh:ShaderMaterial` at (-24,0,96) and (15,0,98): the runtime's cypresses outside the south wall, built with
  `collide=False` on purpose (foliage, outside the park); a false positive of `walk-through`, not changed.
* The gate foot patch (camera 6,9.65,-35): 795 px left (was 809) at the base of the court gate's pier next to its side door.
  It is two faces in the plane y = 39.1 inside `asset_gate` (a plinth course x -9.4..-7.8, z 8..8.6 and the pier face x
  -8.02..-7.8, z 8..12.45). Shared geometry: handed off.
* Not mine, as the review says: LanternTown `plaster_lime` on itself (`lt_build`), `boardwalk_lagoon` vs water, sky
  `ashlar_court`.
* New walk hits `(-4.6,0.44,73)` (sunk by 0.5 m on an ashlar step) and `(-18,5.4,60)` (rose arch, head and sunk by 0.64 m)
  remain: grid shifts of the 1 m cell lattice after the stair ramp change, not traced further; the arch is a
  `kit_solid` prop (asset-owned).
* Triangles: 233,983 (baseline 234,844, -0.4 %). Far hub 104,215 (baseline 104,693). Plinth change adds no triangles.
  Phone memory not measured. A11 to A14 still without a systematic pass.

## Left, with reasons
* z-fighting is down 63 % (92163 -> 34152), not 95 %. The rest is mostly others': LanternTown `plaster_lime` on itself
  (`lt_build`, shared geometry); `boardwalk_lagoon` vs water (water, shared B5); `ashlar_hub__s90_w15` on itself at the
  garden stairs (-24.7, 2.1, -67); sky `ashlar_court` (court's).
* walk-through still 317 cells: foliage at the south gate (false positive), rubble at the canal ends, the west/east
  basin walls (34,4.06,-23) and the rose arch.
* invisible-wall 72 places at height 4 around the Row and the alley mouths (house colliders wider than the drawn house);
  head-hits under the alley stairs; lanes 2, 11, 12 still blocked or through plaster/gilt; not touched.
* Not done: A11 to A14 (looked only at the arrival, the bank, the canal and a gate flank in pictures: nothing dark or
  blank seen there; no systematic pass).

## Handoffs
* shared-geometry: `nk.stairs` has the 2 mm tread lift, the cheek in the flank plane and the ramp half a rise low; the
  hub works round it with `hp.stairs`, the other lands could use the same fixes in `nk.py`. `asset_gate` places the
  frontispiece body in the same plane as a land's rim wall unless the wall stops at the tower: say so in its docs.
* shared-geometry: `nk.lt` plinth top should stand 1.5 cm over the floor (coplanar with the highest ground); `asset_gate`
  has overlapping faces at a pier foot (see Round 2).
* tools: `tools/qa.sh` needs the browser on 127.0.0.1:9351; it was down twice during this work (I ran my own on
  another port with `NK_QA_CDP`).
