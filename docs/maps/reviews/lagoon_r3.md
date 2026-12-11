# Siren's Lagoon (`lagoon`): adversarial review, round 3 (final)

Target: `docs/maps/codex/lagoon.png`. Build: `build/v3/assets/glb/lagoon.glb`, 232,589 triangles in the file
(233,317 counted in the running scene; budget 250k, 17k spare), served with
`tools/overlay_server.py build/v3 8875 build/websnap/web`. Screenshots (97):
`/tmp/claude-1005/s/946835803444/scratchpad/review-lagoon-r3/r3/` (`r3/` below). Matching aerial:
`r3/A1_south.jpg` (lower, closer to the sheet's framing: `r3/A5_sheet_low.jpg`); other aerials `r3/A2_east.jpg`,
`r3/A3_west.jpg`, `r3/A4_top.jpg`, `r3/h2_water_top.jpg`. Coordinates are Blender (x east, y north, z up).
`__nk.world.reach().unreachable` returned `[]`; `__nk.materials.unknown` returned `{}`.

Not checked: frame rate (ignored as instructed); the cost per frame beyond the triangle counts my shots logged
(0.5 to 1.5 million with the park loaded; two single frames logged 27 and 30 million triangles in 7,600 and
8,700 draw calls, `e11b_landing_e` and `A2_east`, cause not traced). One of my page loads, made while five
other reviewers were loading in the same browser, ended with `[materials] library shader failed to compile; the
original materials are restored` and then drew nothing at all (white screen, 0 triangles); the next load was
clean. I did not reproduce it on demand.

Verdict: this is the first round where single frames can be mistaken for the sheet
(`r3/c10_north_cliff.jpg`, `r3/h4_ne_from_prom_high.jpg`, `r3/e16_swing_e.jpg`). The kit village, the skull in
its headland and the timber hillside carry it. What still separates it: (a) every rock face crawls with
pixel static; (b) the north-east hillside is one zigzag and two houses where the sheet has a web; (c) both
gates still open on rock, not on the basin; (d) timber legs, braces and the galleon's bow stand in three
walks; (e) the water has gone from turquoise to lavender-blue under a white haze; (f) all masonry reads as
red-brown brick.

## Scores

| criterion | r1 | r2 | r3 | why |
|---|---|---|---|---|
| silhouette and landmarks | 4 | 6 | 7 | Skull, galleon, swing ship and lighthouse all read from the quays and the water. Skull is edge-on from the hub gate; the Circuit's pink coaster and heart sit above the skull and the tavern in every north view; crag pines are black hexagonal slabs. |
| terrain and verticality | 3 | 6 | 7 | -6 to +17.6, three tiers, look-down views from five places. East and south are a flat quay against a straight wall; outside is a wall into a flat violet plane. |
| layout fidelity | 4 | 5 | 6 | Compass placement right, hillside in the right corner. Open water is a 30 x 45 m rounded rectangle, about a quarter of the land where the sheet's is nearly half; gates face rock. |
| architecture and density | 5 | 5 | 7 | The kit is the biggest gain of the three rounds. North-east cluster and the tier left of the skull are thin (2 houses each; sheet 5 to 8). |
| materials and colour | 4 | 4 | 5 | Planks, shingles and decks are good. Rock aliases to static, ashlar is brick-red, plaster and canvas carry giant blotches, door openings are flat orange boxes, water is lavender. |
| light and mood | 5 | 6 | 7 | Lantern pools, bulb strings, beam, fall mist all present. White haze over the whole water from boat height; rock under the swing platform is flat magenta. |
| eye-level richness | 6 | 7 | 8 | East quay, west quay, promenade, bridge, tavern front all furnished. Harbour Street's south side is 18 m of bare rock back. |
| walkability and scale | 6 | 6 | 6 | Everything reachable. Trestle legs on the shelf walk, watchtower braces across the block, galleon bow over the boardwalk, bench and telescope in two lookouts. |

## The shared systems, first seen this round

* **Material system.** Timber (`planks`, `boardwalk`, `shanty_*`) and `shingles` hold up at 1 m
  (`r3/e10_tavern.jpg`, `r3/e11_landing_s.jpg`, `r3/e32_lighthouse.jpg`). Failures:
  `rock`: strata and facet lines are not filtered, so every face more than 5 m away or seen at a slant breaks
  into horizontal dashes of gold, white and black pixels (`r3/e03b_belv_w_skull.jpg`, `r3/e06_lane_s.jpg`,
  `r3/c6_under_swing.jpg`, `r3/c8d_rock_close.jpg`, `r3/e02_stairtop_e.jpg`); it is the first thing seen from
  both gates. `ashlar` in the lagoon palette (`stone #b09470`) under warm lamps is pink-red brick
  (`r3/e23_seawall_inner.jpg`, `r3/e21_prom_along_e.jpg`, `r3/b11_drain_w.jpg`); the sheet's wall is grey-violet
  stone with gold lamp wash. `plaster` patches are 0.1 to 0.3 m brown blots at 40 % cover, a giraffe hide
  (`r3/e15_ledge_houses.jpg`); `canvas` awnings carry the same blotch as red and cream camouflage
  (`r3/e15_ledge_houses.jpg`, `r3/e18_westquay_ne.jpg`). Crag-top rock is pale lilac with yellow scribbles
  (`r3/e31_crag_photo.jpg`). The mermaid is emerald with black blots (`r3/c8d_rock_close.jpg`).
* **Baked contact shading.** Works under decks and stairs (`r3/c6_under_swing.jpg`, `r3/e28_shelf_e.jpg`).
  Not visible where houses, crates and walls meet the quay paving (`r3/e24_eastquay_n.jpg`,
  `r3/e18c_westquay_row.jpg`): no dark line at any wall foot.
* **Wall normals.** No inverted or wrongly lit wall found on any kit building.
* **Far versions.** Hub, Court and Circuit fill the skyline from the crag and the promenade
  (`r3/f1_crag_n.jpg`, `r3/f2_crag_w.jpg`). The Circuit's coaster shows as a stippled lattice in mid-fade
  (`r3/f2_crag_w.jpg` right, `r3/f1_crag_n.jpg` top). From the sheet's own viewpoint the lagoon's tavern,
  lighthouse and headland are in screen-door fade (`r3/A1_south.jpg`): the near-to-far boundary falls inside
  the land at 60 m. The lagoon's far mesh is 95,420 triangles, 41 % of the near one.
* **Pirate-port kit.** Houses, tavern, warehouse, lighthouse, watchtower all read as one port
  (`r3/h4_ne_from_prom_high.jpg`). Faults: every open door shows a flat orange emissive box
  (`r3/e18_westquay_ne.jpg`, `r3/e10_tavern.jpg`, `r3/b9_boat_hillside.jpg`); rope rails are saturated red
  0.08 m tubes; trestle bents ignore the walks under them (finding 4).

## Round 2 findings, checked in the running build

| # | r2 finding | status | evidence |
|---|---|---|---|
| 1 | North-east quarter is a stone fortress | mostly fixed | Timber hillside, boardwalk on piles, rock faces (`r3/A6_ne_hillside.jpg`, `r3/c3_hillside_close.jpg`). Ashlar remains on the upper stair's cheeks and piers over the shelf (`r3/e28_shelf_e.jpg`, `r3/e28b_shelf_w.jpg`) and the east rim wall behind the block (`r3/e29_block.jpg`). |
| 2 | Skull and its wall | mostly fixed | 14 x 16 m skull in a headland to +17.6, fall 5 m wide, 7 m drop, boat arch under the chin (`r3/c1_skull_front.jpg`, `r3/b4_grotto_in_s.jpg`). Left: finding 6. |
| 3 | Water small, game furniture | partly | Targets cut to three on barrels. No water reclaimed: a row of houses on piles, Corsen's Locker on a jetty and the hillside boardwalk now stand in it (`r3/h2_water_top.jpg`). |
| 4 | Rock crests and flowers | partly | (a) Crag lookout open, crest still fills the lower third and a 2 m gold telescope the right (`r3/e31_crag_photo.jpg`). (b) bridge head clear (`r3/e12_bridgehead_w.jpg`). (c) no rock through the street rail. (d) petals are small now; vines are strings of 0.16 m dark octahedra hanging in the air (`r3/e03_belv_w.jpg`, `r3/e08_belv_e_sw.jpg`). (e) stand panel gone. |
| 5 | Water: opaque, no depth, no falls outside | partly, colour regressed | Finding 5. Drain falls draw as a few faint threads (`r3/b11b_drain_w_close.jpg`). |
| 6 | Wreck is a glowing green cage | partly | Moved to (66, -84), ribs about 2.5 m, glow disc gone. Still pale mint planks with black stripes (`r3/b2_boat_south_n.jpg`, `r3/e20_prom_mid_n.jpg`); sheet: dark weedy timber. |
| 7 | Home-made white houses | fixed | All replaced by the kit. |
| 8 | Sea wall | partly | Banners on every tower, drains at mid-spans, 0.6 m blocks. Outer face still shades as vertical pleats (`r3/b11_drain_w.jpg`, `r3/A7_seawall_out.jpg`); rock foot is 14 egg-shaped boulders on a flat violet plane. |
| 9 | Neither gate opens on the basin | not fixed | Findings 3 and 7 (`r3/f6_hub10_to_lagoon.jpg`, `r3/e01_hubgate.jpg`, `r3/e05_smuggler_gate_s.jpg`, `r3/e06_lane_s.jpg`). |
| 10 | Rock: no strata, no talus | partly | Strata come from the material and alias (finding 2); boulders at the waterline exist (`r3/c8d_rock_close.jpg`). |
| 11 | Street blown out, no shade under decks | mostly fixed | Street is pale peach gloss, no longer white (`r3/e09_street80_w.jpg`); decks shade. |
| 12 | Mist and fog | fixed, overdone | Five FOGVOL marks; pool mist good (`r3/c10_north_cliff.jpg`). Haze over the open water: finding 5. |
| 13 | West quay and street bare | fixed | `r3/e18c_westquay_row.jpg`, `r3/h5_westquay_air.jpg`, `r3/e09_street80_w.jpg`. |
| 14 | Boats | fixed | Three lantern boats adrift, moored boats on every quay (`r3/b10_wakes.jpg`). |

## Round 1 findings

| # | r1 finding | status |
|---|---|---|
| 1 | Basin is a rectangle | partly: rounded rectangle, square neck (`r3/h2_water_top.jpg`) |
| 2 | No height, no tiers | fixed |
| 3 | Stair is a pier through the water | fixed |
| 4 | Cliffs are flat planes | mostly fixed (geometry yes, shading no: finding 2) |
| 5 | Turquoise shards | fixed |
| 6 | Skull | mostly fixed (finding 6) |
| 7 | Grotto has no roof | fixed (`r3/b4_grotto_in_s.jpg`) |
| 8 | Mid tier of houses missing | partly: 2 on the west ledge, 2 on the block, 2 in the hillside; sheet 6 to 8 left of the skull alone |
| 9 | Promenade and sea wall | mostly fixed inside; outside poor |
| 10 | Lighthouse bluff a box | fixed |
| 11 | Piles in the walkway | regressed: finding 4 |
| 12 | Blank walls | fixed |
| 13 | West side | mostly fixed; the hub arch is still on the street, not on a ledge |
| 14 | Boats, jetties, lamps | fixed |
| 15 | Falls short and narrow | mostly fixed: 5 m x 7 m; sheet about 12 m, white |
| 16 | Water glow on cliffs | fixed |
| 17 | Beam, mist, bloom, occlusion | mostly fixed |
| 18 | Water rendering | partly (finding 5) |
| 19 | Wreck | partly |
| 20 | 1 m terrain cells | fixed |

## The known gaps, assessed

* North-east hillside builds two houses and two flights: true, and it is the largest remaining gap in the
  sheet's most intricate corner (finding 1).
* Trestle legs crowd the shelf walk: true, and worse than reported: a post stands on the centre line
  (`r3/e28_shelf_e.jpg`); same fault at the watchtower and the galleon's bow (finding 4).
* Cliff detail cut to pay for the port: the geometry is adequate; the loss is hidden by a larger fault, the
  rock shader's static (finding 2). Do not spend triangles on cliffs.
* Skull edge-on from the hub gate: true. From the gate the land is a stair and a grey rock lump
  (`r3/f6_hub10_to_lagoon.jpg`).
* Drain falls may not draw: they draw, as threads too faint to see from 12 m (`r3/b11_drain_w.jpg`).
* Boat wakes faint: none visible from 12 m or 38 m above (`r3/b10_wakes.jpg`, `r3/h2_water_top.jpg`).

## Findings, most damaging first

1. **MODEL. North-east hillside is a quarter of the sheet's.** x 66.7..91.1, y -61.7..-47.5: one quay house,
   one stilt house, one zigzag of two flights, then the stone upper stair (`r3/A6_ne_hillside.jpg`,
   `r3/c3_hillside_close.jpg`). Sheet (crop x 560..900, y 180..520 of 1227): five or six flights, four
   landings with palms, a boardwalk on two levels, four to five houses stacked to the rim, a second stair on
   the east. See top ten, item 1.

2. **SYSTEM (materials). Rock breaks into pixel static.** Every `rock_lagoon_dusk*` face: unfiltered strata
   and facet lines plus specular sparkle. Worst on the headland's back along Harbour Street, on both gate
   axes, under the swing platform, in the grotto (`r3/e03b_belv_w_skull.jpg`, `r3/e06_lane_s.jpg`,
   `r3/c6_under_swing.jpg`, `r3/b4_grotto_in_s.jpg`). 50,000 of the land's triangles wear this material.

3. **MODEL. Hub gate opens on a stair and the headland's end.** From (14..27.5, -40) looking east: stair,
   grey rock lump with palms, the hip roof of the one-storey ledge house across the lower right
   (`r3/f6_hub10_to_lagoon.jpg`, `r3/e01_hubgate.jpg`, `r3/e01b_hubgate_se.jpg`). No water, no skull, half a
   swing ship. The sheet's west arch looks straight onto the swing ship and the lagoon.

4. **MODEL + ASSET. Timber in three walks.** (a) Shelf walk x 68..86, y -48..-51, z +1: trestle posts and
   X-braces of the zigzag stand on the walking line (`r3/e28_shelf_e.jpg`, `r3/e28b_shelf_w.jpg`). (b) Block
   at (93, -51..-54, +1): the watchtower's diagonal braces cross the walk at head height (`r3/e29_block.jpg`).
   (c) Boardwalk at (79..83, -59..-61.7, -5): the Mutiny's stem lies 1.5 m over the 3 m deck with the
   bowsprit rigging through the rail (`r3/h1_bow_top.jpg`, `r3/e27b_ne_boardwalk_w.jpg`). (d) West belvedere
   (44.6, -43.4): a bench back fills the lower half of the look-down (`r3/e03_belv_w.jpg`); crag lookout: a
   2 m telescope prism (`r3/e31_crag_photo.jpg`).

5. **SYSTEM (water) + LIGHT. Water is lavender-blue under white haze.** From above: steel blue with pink
   4 m blots and a bright teal strip only along the promenade (`r3/h2_water_top.jpg`, `r3/A4_top.jpg`); the
   sheet's is saturated turquoise, dark blue in the middle. From a boat and the promenade a white haze hides
   the far quays' feet (`r3/b2_boat_south_n.jpg`, `r3/b8_boat_westcliff.jpg`, `r3/e20_prom_mid_n.jpg`). A 22 m
   ring of plus-shaped dither marks sits on the surface round (64, -66) (`r3/b10_wakes.jpg`,
   `r3/h2_water_top.jpg`). The skull fall is an opaque teal sheet (`r3/c1_skull_front.jpg`); the sheet's is
   white with blue shadow. No wakes. Drain falls are threads.

6. **ASSET (asset_rock skull). Squat block with a square black mouth.** `r3/c1_skull_front.jpg`,
   `r3/e13_bridge_mid_n.jpg`: the face is as wide as tall with a flat crenellated crown; the mouth is a 6 x 5 m
   black rectangle; the sockets light only a 0.8 m cyan chip in each inner corner, invisible from the bridge
   below; no vines over the crown, no cracks. Sheet (crop x 420..560, y 150..300): taller than wide, domed
   cranium, arched mouth, sockets filled with dim teal, greenery over the brow.

7. **MODEL. Smuggler's gate looks down a stone trench at the headland's back.** From (64, -24) and
   (64, -34): ashlar cheeks, then 9 m of blank rock where the lane meets the street
   (`r3/e05_smuggler_gate_s.jpg`, `r3/e06_lane_s.jpg`). Along Harbour Street the headland's back is 18 m of
   bare rock opposite the kit row (`r3/e04_street55_e.jpg`).

8. **MODEL. Foliage is solids.** Vines: 0.16 m octahedra 0.3 m apart with no stem (`r3/e03_belv_w.jpg`,
   `r3/e08_belv_e_sw.jpg`); 3,768 triangles of them on the headland. Crag pines: stacks of 2 m black hexagonal
   slabs, the land's top silhouette (`r3/c10_north_cliff.jpg`, `r3/f1_crag_n.jpg`, `r3/e20_prom_mid_n.jpg`).
   Street planters: 1 m green dodecahedra (`r3/e07_stairhead_s.jpg`).

9. **SYSTEM (materials) + MODEL. Masonry is red-brown brick; outside is unfinished.** Sea wall, towers, stair
   cheeks, rim walls (`r3/e23_seawall_inner.jpg`, `r3/e17_ledge_s.jpg`, `r3/c9_east_out.jpg`). Arrow-slit
   lights are white boxes standing 0.3 m proud of the towers (`r3/e23_seawall_inner.jpg`). Outside the south
   wall: boulders like eggs on a flat violet plane (`r3/b11_drain_w.jpg`); outside the east wall: 60 m of
   blank wall over a void (`r3/c9_east_out.jpg`, `r3/A2_east.jpg`).

10. **MODEL. Tier left of the skull and the north skyline.** West ledge: two houses, one a single storey
    (`r3/e15_ledge_houses.jpg`, `r3/A3_west.jpg`); sheet: six to eight red roofs between the west arch and the
    skull. North skyline above the skull and the tavern is the Circuit's coaster and pink heart
    (`r3/c10_north_cliff.jpg`, `r3/h4_ne_from_prom_high.jpg`); sheet: the land's own roofs and flags.

11. **ASSET (ship kit). Wreck is mint green.** Finding r2-6. Pale planks with black stripes, foreground of
    every promenade view (`r3/b2_boat_south_n.jpg`).

12. **MODEL. Thin tubes eat the budget.** `gilt` 22,163 and `iron` 17,034 triangles, of which 11,900 are the
    promenade's lamp posts, wall lanterns, anchors and chain, and 9,300 the galleon; `canvas_plain_rope` and
    `shanty_rope` 15,100. None of it reads beyond 15 m.

13. **ASSET (kit). Door openings are flat orange boxes.** Every open kit door and the tavern
    (`r3/e18_westquay_ne.jpg`, `r3/e10_tavern.jpg`, `r3/b9_boat_hillside.jpg`).

14. **LIGHT. Magenta rock under the swing platform.** The west ledge face under the platform is flat bright
    magenta (`r3/c6_under_swing.jpg`, `r3/b8_boat_westcliff.jpg`); the sheet's is dark with turquoise from the
    water.

15. **SYSTEM. Title card and zone label still say "Siren's Lagoon"** where round 2's header called the land
    Corsair Lagoon; pick one.

## The ten changes for the last pass, in priority order

1. **MODEL. Thicken the north-east hillside, paid for by thinning tubes.** In `PARAMS["cluster"]` set
   `houses=4` (first landing, quay, stacked, last landing: keep only the top-landing site off). Add two
   `AS.shanty` stilt houses, 5.5 x 5 m, 2 storeys, lod 0, budget (1500, 2000), backs on the shelf's rock face
   at (72, -53.5) and (85, -53.5), floors at +1, piles to the bed. Add one `AS.trestle_stair` from the
   boardwalk's east end (89, -60.2, -4.95) to the block (91, -56, +1), 3 m wide, one landing. Set
   `block_houses=3`. Cost about 13k. Pay: halve `seg` and `sides` on `lp.post_lantern`, `lp.lantern` and the
   promenade chain (saves about 6k of the 11.9k there), delete the headland's `lp.vine` beads (3.8k), cut
   `lp.rope_rail` and kit rope to 3 sides (about 4k).

2. **SYSTEM. Filter the rock shader.** In `web/src/materials/shader.js`, `rock` family: fade strata and
   facet line contrast by `fwidth` of the world-space pattern coordinate (to zero when a stratum line is under
   2 px), and clamp the rock's specular so lamp highlights cannot exceed the diffuse term. Check on
   `r3/e03b_belv_w_skull.jpg`'s viewpoint: walk (44.6, -43.4, 8) yaw 1.3.

3. **MODEL. Open the hub gate onto the basin.** Set `ledge_houses=1` (keep The Siren's Kiss, drop the
   one-storey house at x 31..37, y -49). In its place build a timber deck at gate level +4, x 30.5..37,
   y -44.6..-50, on piles to the ledge, rope rail, two lanterns, so the first step through the gate shows the
   swing ship, the water and the galleon. Then swing the headland's face 15 degrees towards the west: face
   path from (45.5, -47.0) to (63.8, -42.2) instead of both ends at y -44.6, so the skull shows in
   three-quarter from that deck, the west ledge and the swing platform.

4. **MODEL + ASSET. Clear the three walks.** (a) `asset_shanty._flight` / `cluster`: add a `keep_clear`
   list of world rectangles; a bent whose leg falls inside one becomes a 4.2 m portal (legs at y -47.6 and
   -51.8 for the shelf strip x 68..86, y -48..-51, lowest brace above z +4.3). (b) Move the watchtower from
   (92.0, -54.6) to (97.2, -55.4). (c) `ship=(80.5, -76.0)`, `ship_len=22.5`: stem at y -64.75, 3 m clear of
   the boardwalk. (d) Turn the belvedere bench at (44.6, -43.4) to face the rail from 2 m back; shrink the
   crag telescope to 1.2 m and move it to the rail's east end.

5. **SYSTEM (water). Turquoise back, haze down.** Lagoon water style: body colour to about #18c2b4 at the
   edges and #0b3f6e at the centre by bed depth (bed -10 centre, -7 shelf); halve the surface haze and keep
   mist only within 6 m of the fall; remove the 22 m dither ring at (64, -66); skull fall white (#e8fbff) with
   teal only in its shadow; a wake trail 0.6 m wide, 6 m long, behind each Stolen Tide boat; drain falls
   `amount` 0.6 to 1.5 and width 1.2 to 2.0.

6. **ASSET (asset_rock skull opening).** Height to width 1.3 (width 12.5, height 16); domed crown without
   the flat crenellated cap; mouth an arch (semicircular head, 6 m wide, 5 m to the crown) with a dim teal
   emissive back wall 3 m in; each socket's whole back wall emissive at a third of today's chip brightness;
   three cracks from the brow; 6 to 8 hanging vine cards 2 to 4 m long from the crown. Same triangle count.

7. **MODEL. Smuggler's axis and the street side of the headland.** Chamfer the headland's north-east corner:
   back outline from (63.8, -39.5) to (60.4, -39.5) to (63.8, -43.2), so the lane's centre line x 64 runs out
   to the stairhead rail with the galleon's masts behind. Drop the lane's ashlar cheeks to 1 m with rope rail
   above. Against the headland's back, x 47..59, y -39.5: two `AS.shanty` lean-tos (kind `net_loft`, 5 x 3 m,
   1 storey, lod 0, budget 1500) and a 6 m drying net between them.

8. **MODEL. Replace the solid foliage.** `lp.vine`: one 0.02 m stem tube plus 10 flat leaf cards 0.12 m,
   material `foliage_bougain`; `garden()`: swap `G.scatter("pine", ...)` for the garden kit's palm at lod 0
   (4 on the headland, 3 on the crag, 5 to 6.5 m); street planters: the kit's pot plant instead of the
   dodecahedron.

9. **SYSTEM (materials table) + MODEL. Stone colour and the wall.** `table.json` `palettes.lagoon.stone`
   from #b09470 to about #7f7688, `paving` from #a48e72 to about #8f7f78; plaster patch size 0.6 m at 8 %
   cover; canvas with no blotch layer. Sea wall: one smoothed normal across segments on the outer face;
   arrow-slit lights recessed 0.1 m, not proud; rock foot `rock_foot` 14 to 22, sizes 3 to 5 m with `sink`
   0.45 so they read as outcrops, not eggs.

10. **MODEL. Roofs left of the skull and on the skyline.** West ledge: with the gate deck of item 3 taking
    x 30.5..37, put three shanties where one stands: two side by side in x 37.5..45.1 at +1, each 3.6 m wide, 3 storeys,
    and one `AS.shanty` on stilts over the water at (46.5, -50), 4.5 x 4.5 m, 2 storeys. North row: `north_row["storeys"]=(3, 4)` and `tavern["storeys"]=3`, each with a flagpole and a
    1.2 x 0.8 m crimson pennant on the ridge, so the land's own roofs cover the Circuit's coaster from the
    promenade. Cost about 6k: take it from the galleon's `gilt` tubes (4 sides to 3, saves about 2k) and the
    remaining spare.
