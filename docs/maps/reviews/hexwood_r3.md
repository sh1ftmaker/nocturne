# Hexwood Carnival: adversarial review, round 3 (final)

Target: `docs/maps/codex/hexwood.png`. Build: `build/v3/assets/glb/hexwood.glb` (built 17:59, 228,830 triangles,
127 meshes, 52 materials, 93 of 127 primitives carry baked vertex colour), seen in the game with `build/v3` laid over
the frozen `build/websnap/web`, quality Medium (the default). Screenshots (mine):
`/tmp/claude-1005/s/946835803444/scratchpad/review-hexwood-r3/r3/`.

* Matching aerial (sheet viewpoint, portrait): `r3/a1_sheet.jpg`. Side by side with the sheet: `r3/side.jpg`.
  Closer: `a1c_sheet_close.jpg`.
* Other aerials: `a2_east.jpg`, `a3_west.jpg`, `a4_down.jpg`, `a4b_down_close.jpg`, `a4c_down_n.jpg`, `a5_north.jpg`,
  `a6_hill_close.jpg`, `a7_south_close.jpg`, `a8_ravine.jpg`; outside the rim `x1_escarp_west.jpg`,
  `x2_escarp_nw.jpg`, `x5_escarp_n.jpg`; low obliques `m01`..`m10`, `j35`..`j37`. Sheet crops used below:
  `crop_ravine.jpg`, `crop_manor.jpg`.
* Eye level, about 110 usable shots: `e01`..`e36`, `f*` (round 2's route, HUD on), `h01`..`h40`, `j01`..`j34` (HUD off).
  Aerials were taken with every land forced to full detail; all eye-level shots WITHOUT forcing, so neighbours are
  drawn as the game draws them (far meshes and shells). Contact sheets of all of them: `r3/cs/*.jpg`.
* `__nk.world.reach()`: no hexwood mark unreachable (5315 cells). `node tools/check_park.mjs 8873 --lands hexwood`:
  0 console errors, 0 warnings; one frame costs 841k triangles / 367 draw calls at the gate, 531k / 284 at the
  centre, 738k / 369 at the top, 802k / 343 from the aerial (round 2: 364k / 467, 566k / 556, 712k / 715). Marks: 866
  (9 WATERFALL, 2 WATER, 58 LIGHT, 49 BULBS, 15 FOGVOL).
* About a third of the round-2 standing points now put the camera inside a house or a wall (the Shelf, the Yard, the
  east rim): that is new building, not a fault. The WebGL context was lost three times in seven page loads (white
  page, 0 triangles); the GPU is shared with a training job, so it is noted and not scored.

World coordinates are Blender metres (x east, y north, z up). Sheet positions are fractions (x from left, y from top).

## Scores

| | r1 | r2 | r3 | why |
|---|---|---|---|---|
| Silhouette and landmarks | 4 | 6 | 7 | Wheel, moon and a manor with a tower now stand where the sheet has them. The manor is still a dark chapel front beside a brighter, larger Court castle; no crooked multi-tower outline, no green falls under it. |
| Terrain and verticality | 6 | 6 | 6 | The outer escarpment is real stepped rock with falls and a fog sea. The gorge, the sheet's centre, reads as a 2 m pond of fog (floor at 0, east rim +4, fog top +2.6). Mile back cliff and west parapet are still straight. |
| Layout fidelity | 4 | 6 | 7 | Yard has its switchback stair, a house and a tent; Shelf and Hill have houses; shoulders filled. Missing: the clinging stair in the gorge, the arched bridge to the manor, the covered bridge is the southmost of three instead of the middle one. |
| Architecture and density | 3 | 6 | 7 | 20 houses plus pavilion and manor against the sheet's about 25. 8 of the 20 are lod-1 boxes with flat pentagon panes, and 5 of those stand within 5 m of a path. |
| Materials and colour | 4 | 6 | 6 | Plum plaster, timber, striped shingles and cobble read as materials now. But the land is indigo where the sheet is magenta-violet and gold, retaining walls wear 1 m crazy paving, rock sparkles like foil, two stalls still show white panels. |
| Light and mood | 5 | 5 | 6 | Fog in the gorge and outside the rim, white-violet escarpment falls with spray, lit rock in the gorge. The Shelf and the Yard are still black, the gorge fall is a lime rectangle, pumpkins bloom white, the Court out-shines everything north-east. |
| Eye-level richness | 6 | 7 | 7 | Mile, Hex Cross, Midway, Hill dressed; statues and clawed trees help. Shelf, Yard west side, Hill's west edge and the gorge floor are bare or blank-walled. |
| Walkability and scale | 7 | 7 | 7 | All reachable, stairs climb, bowl is clear. Pale cubes still sit on stair cheeks; the gorge floor is a fog bath you cannot see your feet in. |

## Round 2 findings, checked in the running build

| # | r2 finding | status | evidence |
|---|---|---|---|
| 1 | Escarpment is a box | **fixed, with leftovers** | `x1_escarp_west.jpg`, `x2_escarp_nw.jpg`: three tiers of rock, ledges, pad pines, buttresses, fog sea. Leftovers: a straight dark parapet 60 m long on top of the west face (y 0..58), flat-topped rectangular tiers, and 20 black 12 to 15 m cone "pines" standing out of the fog like stalagmites. |
| 2 | 5 of 9 falls do not draw, the rest are strips | **partly** | Escarpment falls now leap twice, white-violet, with spray (`x1`, `x2`). The gorge fall is still one lime rectangle 3 m x 10 m (`j15_ropebridge_falls.jpg`, `m10_falls_air.jpg`, `e13_falls_foot.jpg`). The two manor falls are gone from the manifest altogether (9 WATERFALL marks: 5 escarpment, ravine, 2 bridge, hill). `hill_falls` at (-93, 70.4) was not found drawing in `m01_shelf_air.jpg`, `m03_hill_air.jpg`, `a4c_down_n.jpg`. |
| 3 | Postern Yard worst first view | **partly** | Slits closed, switchback stair with bulb strings, one house, one tent, a lantern tree (`m02_yard_air.jpg`, `h07_yard_stair.jpg`, `h09_yard_south.jpg`, `j10_yard_west.jpg`). No arched bridge; the house is a lod-1 box met at 2 m (`h08_yard_house.jpg`); bastion rock is unlit. |
| 4 | Manor too small, only a front | **partly** | Scale 1.15, rear block, leaning tower, two turrets (`j35_manor_back_air.jpg`, `m09_manor_front_air.jpg`). Crag still +30, front still one dark gable with a flat 2D portal, one dead tree, Court castle bright beside it (`h31_cross_to_manor.jpg`, `j14_cross_to_manor.jpg`, `m08_crag_side.jpg`). |
| 5 | Rock black everywhere | **partly** | Gorge walls take green and violet (`j16_ropebridge_south.jpg`, `h21_rock_close.jpg`). Yard bastion, Shelf back and stair flanks stay near black (`h07_yard_stair.jpg`, `j09_yard_north.jpg`, `h01`..`h03`). |
| 6 | Wall, door, window colours | **fixed** on full houses (`j23_mile_east.jpg`, `e19b_mile_front.jpg`, `h20_wall_close.jpg`); lod-1 panes are unmullioned yellow pentagons. |
| 7 | Low-detail houses at arm's length | **not fixed, and more of them** | `h36_gate_out.jpg`, `h16_far_revue.jpg`, `m07_south_air.jpg` (SE row and SW house, 3 m from the Witch Walk), `h08_yard_house.jpg`, `m01_shelf_air.jpg` (Shelf), `j06_hill_east_far.jpg`. |
| 8 | Covered bridge a brown shed | **fixed** (`a8_ravine.jpg`, `j37_ravine_air_n.jpg`). The two stalls' white 2 x 2 m panels remain (`h15_far_court.jpg`, `j34_sw_corner.jpg`, `h36_gate_out.jpg`). |
| 9 | East cluster and Mile short by nine houses | **partly** | +8 houses (east row 3, Shelf 2, Hill 2, Yard 1, SW 1). East cluster is a row, not six round a yard (`m06_east_air.jpg`); Mile's east end still ends on the Court tower (`j23_mile_east.jpg`). |
| 10 | Terrace edges ruler-straight | **partly** | Hill lip scallops read (`a4c_down_n.jpg`), Yard cliff angled. Mile back cliff and the west parapet are straight (`a4b_down_close.jpg`, `x1`). |
| 11 | Gorge walls, fall setting, clinging path | **partly** | West wall rock-faced, boulders seated. Ledges do not read under the fog; no clinging path (the modeller's stated gap). |
| 12 | Things in the way | **fixed** for the bowl tree (`m03_hill_air.jpg`); the salmon awning strips on the Witch Rise were not seen (`j20`, `j21`). |
| 13 | Mist from above and at cliff feet | **fixed, overshot in the gorge** | `a8_ravine.jpg`, `j16`, `j37`, `x1`, `x2`. On the floor the fog is a wall at 6 m (`e11`, `e12`, `j18_floor_north.jpg`). Still nothing between houses. |
| 14 | Emissive props clip | **partly** | Lanterns amber. Pumpkins still flat orange blobs with a white bloom core (`e02_cross_north.jpg`, `h38_third_midway.jpg`, `j29_midway_mid.jpg`). |
| 15 | South gatehouse | **partly** | Four turrets, dark striped cones, hat medallion (`h36_gate_out.jpg`). No banners; cones top out at the Revue's cornice, so a grey ashlar wall with gold lamps fills the sky over the gate. |
| 16 | Midway shoulders | **fixed** (`h38_third_midway.jpg`, `m06_east_air.jpg`). |
| 17 | Stair bollards are pale cubes | **not fixed** (`e14b_stonebridge.jpg`: four pale pink boxes on the west stair's cheeks). |
| 18 | Trees are beams | **fixed in kind, not in size** | Garden-kit clawed trees with lanterns and faces (`h26_cross_tree.jpg`, `j10_yard_west.jpg`). Trunks about 0.4 m, 5 or 6 branches, no twigs: saplings next to the sheet's 1.5 to 2 m trunks. |
| 19 | Moon size, castle | **partly** | Moon about twice round 2's and on the manor's bearing (`h31`, `m08`). Castle unchanged: brightest object north-east. |
| 20 | Leftover red and white | **mostly fixed** | Stage piers dark. A red scalloped valance remains on the Mile shop (`e19b_mile_front.jpg`). |

## The new shared systems, next to the sheet

* **Materials.** Plaster (stains, patches), planks and striped shingles are a real gain (`j23`, `m04_mile_air.jpg`).
  Fails: (a) `rubble` on every retaining wall, stair cheek and tread draws stones 0.8 to 1.0 m across
  (`e21_weststair.jpg`, `j22_ledge_escarp.jpg`, `h40_west_escarp_in.jpg`): a giant's crazy paving, three times the
  0.32 m default; (b) `rock_hexwood` is a stretched scratch pattern with a bright speckle that glitters gold and
  white at grazing angles (`h07`, `h10_bastion_to_manor.jpg`, `e28b_hill_east.jpg`, `h21`): foil, not strata; (c) the
  Midway's flagstones are 1 m polished pink slabs (`h22_cobble_close.jpg`); the sheet's spine is small wet cobbles;
  (d) roofs are one indigo (#3a2aa0 to #5a40c8) everywhere; the sheet's stripes are plum against hot magenta-pink;
  (e) the palette blend at the seam repaints the Court: the west half of a Court tower's gold dome at about
  (-44, 62) is violet shingles (`m08_crag_side.jpg`, `m02_yard_air.jpg`).
* **Baked contact shading.** Visible as dark feet on Mile houses and under eaves (`j24_mile_west.jpg`, `h23`). On
  rock it is invisible, and on the Shelf and in the Yard, where no lamp reaches, it only deepens black.
* **Wall normals.** House fronts take lamp light correctly. Nothing to report.
* **Far versions of neighbours.** The distant skyline from the Hill is good (`j05_hill_south.jpg`, `j06`). The
  Court, 10 to 40 m away, is the problem: its crag is flat salmon facets with black blob trees and its ivory
  towers are twice as bright as anything in Hexwood (`m08`, `a5_north.jpg`, `h31`). The sheet puts a dark wall
  and fog between the two. Stepping down to shells was not tested in motion (teleports only).
* **Garden kit.** Statues are right (`h14_statue_jester.jpg`). Dead trees are too thin and too few (finding 7).
  Pad pines on the ledges read; the 20 cone pines at the foot do not belong to the kit and should go.

## The gorge: what the sheet shows, what to build

Sheet (`crop_ravine.jpg`, 0.22..0.42 x 0.47..0.80): rim to rim 12 to 16 m at the bridges, opening to about 22 m in
the southern bowl. Under the decks 10 to 14 m of rock and trestle are visible before the fog, and the floor is never
seen, only a green glow: it reads 20 m or deeper. Each bridge stands on timber trestles or a stone arch 8 m or more
tall. On the WEST wall a stair clings from the north bridge down past the covered bridge's abutment to the south
bridge in three flights of 10 to 12 steps with a lamp at each landing; the falls leap twice under the north bridge.
Build: rim to rim 14 to 20 m (right), floor at 0 with the east rim at +4 (south) to +8 and the west at +9, fog top at
+2.6, so 1.4 m of wall shows on the east side (`j37_ravine_air_n.jpg`, `a8_ravine.jpg`). Width is right; depth is a
third. The recipe is change 1 below.

## Findings, most damaging first

1. **MODEL. The gorge is a fog pond.** See above and change 1.
2. **MODEL. The manor is a chapel front, and its falls are gone.** Sheet (`crop_manor.jpg`): five crooked towers
   with bent witch-hat roofs, green windows on three floors, a dead tree taller than the roof on its east side,
   green falls in two leaps under it, a railed walk curling up from the west. Build: one gable with a rosette, a
   flat portal, a tower and two turrets behind that do not break the outline from the south (`h31`, `j14`, `m09`).
3. **MODEL. Eight lod-1 houses, five at arm's length.** SE row (-49, -15), (-41.4, -15); SW (-72.2, -14.8); Yard
   (69.2); Shelf (-90.2), (-84.0): blank plum boxes, flat yellow pentagons, no timber, no door (`h36`, `h08`, `m01`).
4. **LIGHT. The Court out-shines the land.** From Hex Cross, the Witch Rise, the Mile and the Hill the brightest
   and biggest thing is the Court's lit castle and ivory wall towers (`h31`, `j20_rise_north.jpg`, `j23`, `m08`).
5. **MODEL. The gorge fall is a lime rectangle.** 3 m wide, uniform, saturated #40ff40 (`j15`, `m10`, `e13`), while
   the escarpment falls 40 m away show what the water system can now do.
6. **MODEL. Trees are saplings.** Sheet: 12 or more massive dead trees, five on the west lip with crows, one each
   side of the manor, three ringed ones in plazas. Build: `dead_tree` at height about 6 to 7 with 5 branches.
7. **MODEL. Shelf and Yard are black.** `h01`..`h03`, `j01`..`j03`, `j09`: no pool light on the Shelf path, the
   graves, the bastion face or the Yard's west side.
8. **MODEL. Rubble at three times scale** on retaining walls, cheeks and treads (materials (a)).
9. **SYSTEM. Rock material glitters and has no strata** (materials (b)).
10. **MODEL. South gate is under a grey wall.** `h36`: turret cones end at the Revue cornice; no banners, no
    striped magenta, nothing of the sheet's 0.25..0.85 x 0.84..0.98 gatehouse outline against the sky.
11. **MODEL. West parapet and foot pines.** A straight dark wall 60 m long caps the west escarpment (`x1`), and 20
    black cones stand in the fog. The sheet's west edge is iron fence on broken rock with dead trees.
12. **MODEL. Colour is indigo, not magenta and gold.** Roof stripes, tent stripes and fog are all blue-violet
    (`a1c_sheet_close.jpg` against the sheet): no hot pink, far fewer gold points along fences.
13. **MODEL. White stall panels and white-core pumpkins** (`h15`, `j34`, `h36`, `e02`).
14. **SYSTEM. Seam palette blend repaints a Court dome violet** (materials (e)).
15. **MODEL. Pale cubes on stair cheeks** (`e14b_stonebridge.jpg`), third round running.
16. **MODEL. Covered bridge is the south bridge.** Sheet order north to south: open bridge over the falls,
    covered bridge, railed plank bridge. Build: rope (26.8), stone (12.0), covered (2.6).
17. **MODEL. Mile back cliff straight, Mile's east vista ends on a Court tower** (`a4b_down_close.jpg`, `j23`).
18. **LIGHT. No fog between houses.** The sheet has wisps on every terrace foot; the build has fog only in the
    gorge and outside the rim.
19. **MODEL. Hill's west edge is two lod-1 boxes and dark grass** (`a4c_down_n.jpg`, `h25`); the sheet rings the
    hill with a lamp-lined stair.
20. **MODEL. Midway paving is polished 1 m pink slabs** (`h22_cobble_close.jpg`).

## The ten changes for the last pass, in priority order

Budget: 21k triangles free (228.8k of 250k). Cut `iron` (32.7k) and `gilt` (25.4k) by a further 8k each if needed.

1. **MODEL. Sink the gorge 10 m and turn the present floor into the clinging path.** In `rav_profile`, keep z = 0
   only for a band 2.4 m wide against the EAST wall from y -5 to y 22.5 (the feet of the two existing
   `rav_stairs`, which stay as they are) and for a 5 m landing at y 25..29 under the rope bridge; everywhere else
   inside `rav_d <= 0` drop to a new `L_STREAM` = -10 with a 5:1 batter. Iron rail on the open side, a lantern
   every 6 m, `LX.pool` r 3 at each. West wall: sheer from +9 to -10 with two ledges at +3 and -4, one
   `dead_tree` on each. Fog: `fog_along` top from +2.6 to -6, density 0.12 to 0.07, and none over the path. Give
   the covered and stone bridges trestle legs or an arch down to -6. Walk surface and colliders shrink to the path.
2. **MODEL. Split the gorge fall and restore the manor's.** Ravine fall at (-76.6, 36.9): two `nk.waterfall`
   leaps like `escarpment_0` / `_0_low` (lip +10 to a rock shelf at 0, then 0 to -10), 1.6 m wide at the lip, 2.6 m
   at the foot, `tint="#9dffc8"`, `amount` 0.8, a rock nose splitting the upper leap. Put back two green leaps
   under the manor from the crag lip at (-58.4, 89.7, +30) to the Hill and from the bastion lip (-58.4, 76.6, +26)
   to the Yard pool (+16), same tint; each at least 10 m with `out` so they draw.
3. **MODEL. Give the manor the sheet's outline.** Raise `L_CRAG` 30 to 34 (lengthen `S_MANOR` to suit). Add with
   `manor_tower`: (-62, 92, h 20, spire 7), (-50.5, 91.5, h 24, spire 8, lean 0.08 east) flanking the front gable
   so three spires break the roof line from the south, and raise the existing (-46.6, 100.4) from 27 to 32. Bend
   every spire tip as the witch tower's hat does. Two `dead_tree` height 12, branches 8, at (-45, 92) and (-67, 96).
4. **MODEL. No lod-1 house within 6 m of a path.** Drop `lod=1` on the SE row (2), the SW house and the Yard house
   (about 3k triangles each); on the two Shelf and two Hill houses keep lod 1 but pass the pane a 2 x 2 mullion and
   add one timber cross-brace set and a door per path-facing side (150 triangles a side).
5. **LIGHT. Put a dark screen between Hexwood and the Court.** Engine side: seen from zone hexwood, multiply the
   Court far mesh and shell emissive and albedo by 0.35 and tint #6a5a9a (a per-viewer-zone uniform on the far
   materials). Land side: three `dead_tree` height 13 at (-43, 56), (-43, 78), (-42, 98) on the east rim and a
   `fog_along` 6 m high, density 0.08, along x -42 from y 50 to y 104.
6. **MODEL. Light the Shelf, the Yard and the bastion.** `LX.pool` r 3.5, #ffc477, 0.5 every 6 m along the Shelf
   path (y 64, x -96..-66) and the Yard's west side (x -58, y 62..74); `LX.glow` green #62ff7a size 1.0 on six of
   the 18 graves; `LX.stair_lights` on both switchback flights; two `LX.pool` r 5 violet #c79aff 0.4 at the
   bastion's foot (-56, 75.5) and (-49, 75.5). Replace every pale cheek cube with the amber lantern the Midway
   posts carry, or delete them.
7. **MODEL. Twelve big trees.** `AG.dead_tree(height=11..13, branches=8, claw=0.75, twist=0.8, lanterns=0)` at
   scale 1.5 on the west lip at y -8, 14, 36, 58, 82 (x -99.5), two crows each; raise the Hex Cross, hat, Yard,
   Shelf and gallows trees to height 10, branches 8, scale 1.4. Delete the 20 foot cones (`pines`: 0).
8. **MODEL. Rubble and paving scale, parapet.** Name retaining walls, cheeks and treads through
   `nkmat.get("rubble", land="hexwood", scale=0.32)` (treads: `flagstone` scale 0.45); Midway slabs to `cobble`
   scale 0.18 with wet 0.5. Replace the west parapet (y 0..58 and the Hill's west edge) with the iron rim fence on
   a broken rock lip, lantern piers every 6 m (`rim_pier_every` 12 to 6).
9. **SYSTEM. Rock and seam.** `rock`: remove the high-frequency specular speckle (clamp roughness to 0.85 or more,
   fade the detail normal beyond 8 m), add horizontal strata bands 0.6 to 1.5 m with darker joints and a moss
   gradient on up-facing ledges. Palette blend: a material whose name pins a land (`*_court*`) must not blend at
   the seam; today a Court dome at (-44, 62) turns violet shingle.
10. **MODEL. Colour and the south gate.** Roof and tent second stripe from lilac-blue to magenta (#b0338f on plum
    #3a1f4a) via the `shingles` `c` parameter; stall panels at (-55, -17) and (-47, 40) to plum boards with a
    0.8 x 1.2 m orange pane; pumpkin body emission 0.6, face 2.0. Gate: raise the four cones to 18 m and 14 m with
    magenta stripes, hang two 1.2 x 5 m hat banners beside the arch, and stand a 9 m `rubble` screen wall with
    iron spikes and lantern piers every 6 m across the full south edge to hide the Revue's ashlar.
