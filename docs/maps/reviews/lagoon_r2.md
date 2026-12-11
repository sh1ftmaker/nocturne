# Corsair Lagoon (`lagoon`): adversarial review, round 2

Target: `docs/maps/codex/lagoon.png`. Build: `build/v3/assets/glb/lagoon.glb`, 168,820 triangles in 379 meshes
(budget 250k, 81k spare). Served with `tools/overlay_server.py build/v3 8875 web` (the live `web` tree loaded;
no fallback needed). Screenshots: `/tmp/claude-1005/s/946835803444/scratchpad/review-lagoon/r2/` (`r2/` below).
Matching aerial: `r2/A1_south.jpg` (lower, closer to the sheet's framing: `r2/A5_sheet_low.jpg`); other aerials
`r2/A2_east.jpg`, `r2/A3_west.jpg`, `r2/A4_top.jpg`. Coordinates are Blender (x east, y north, z up).

`node tools/check_park.mjs 8875 --lands lagoon`: unreachable 0; console errors 0 in its run; one frame with the
whole park loaded costs 971k triangles / 735 draw calls at the gate, 1,386k / 1,023 at the centre, 1,030k / 647
at the top, 1,209k / 589 from the aerial. In my own tabs the console filled with
`THREE.BufferGeometry.computeBoundingBox(): Computed min/max have NaN values` (dozens per load); I did not trace
the source (water or light rebuild are the candidates), it is not counted against the land. The landmark title
card still says "Siren's Lagoon".

Verdict: the bowl now exists. From the street rail and the two stair heads the land finally looks down into
turquoise water with a galleon in it (`r2/e03_rail_s.jpg`, `r2/e05_stairhead_s.jpg`), which round 1 could not
do. What still separates it from the sheet: (a) the north-east quarter of the bowl is one purple masonry
fortress where the sheet has cliff, timber stairs and stilt houses; (b) the skull is a face 6 m high peering
from under the bridge with a 4 m fall, where the sheet's is the land's emblem over a 12 m fall; (c) the water
area is small and cluttered with seven bullseye floats and a glowing green cage; (d) rock-kit crests and
0.5 m pink octahedra stick up into walks and views; (e) masonry everywhere is one giant-block purple texture.

## Scores

| criterion | r1 | r2 | why |
|---|---|---|---|
| silhouette and landmarks | 4 | 6 | Galleon and swing ship are now real landmarks; lighthouse is the high point with a beam. Skull reads as two cyan dots from the promenade; wreck reads as a green cage. |
| terrain and verticality | 3 | 6 | 21 m of range (-6 to +15), three levels, look-down views. But the north-east wall is stepped masonry, the outside is a flat wall into a void, and the cliff is 14 m where the sheet's is 22 m or more. |
| layout fidelity | 4 | 5 | Compass placement right, promenade curved. Water is a 40 x 47 m rounded rectangle with a square neck; a 26 x 15 m bastion fills the north-east; gates open on stairs and walls. |
| architecture and density | 5 | 5 | Kit houses on the street and east quay are good; the six home-made mid-tier and west-quay houses are white boxes with static-noise windows; no timber boardwalk village. |
| materials and colour | 4 | 4 | Shards gone, but rock is smooth pale blue with no strata, every wall is the same purple 1.2 m block, bougainvillea is 0.5 m magenta gems, wreck is emissive green. |
| light and mood | 5 | 6 | Water glow reaches the cliffs, lantern ring reflects, beam present. Street and stairs are blown out pink-white, no mist beyond the fall's foot, no shadowing under decks. |
| eye-level richness | 6 | 7 | Promenade, east quay, swing platform, grotto interior all work. Bastion, north-east block, west quay and crag top are bare or blocked by rock. |
| walkability and scale | 6 | 6 | Everything reachable. Rock crests block two viewpoints and the bridge head, a dark panel cuts the eye line at the promenade centre, giant flowers lie in the walk. |

## Round 1 findings, checked in the running build

| # | r1 finding | status | evidence |
|---|---|---|---|
| 1 | Basin is a rectangle | partly | South, east and west edges curve (`r2/A4_top.jpg`). The north edge is still a straight line at y -59.5 from x 66.5 to 85.5 and a square notch at x 62.5; the outline is a rounded rectangle with a 15 m square neck, not an egg. |
| 2 | No height, no tiers | mostly fixed | Street +8, crag +15, mid tier +1, quay -5 (`r2/e39_prom_skull_far.jpg`, `r2/e05_stairhead_s.jpg`). Still 14 m at the skull; see finding 2. |
| 3 | Smuggler's Stair is a pier through the water | partly, and worse in one way | Open water now runs from the falls to the wreck. But the stair became a masonry bastion and shelf x 62.5..88, y -45..-59.5, three storeys of purple block with three arches (`r2/c6_bastion_air.jpg`, `r2/e20_landing_w.jpg`): bigger and blanker than the pier it replaced. |
| 4 | Cliffs are flat planes | partly | Rock-kit faceted cliffs on the west, the neck and the crag (`r2/b8_boat_westcliff.jpg`, `r2/b9_boat_eastcliff.jpg`). No strata, no texture, no talus at the waterline; north-east and the whole west bank above the ledge are masonry. |
| 5 | Turquoise shards | fixed | None found from any view. |
| 6 | Skull | partly | See finding 2. |
| 7 | Grotto has no roof | fixed | `r2/b4_grotto_in_s.jpg`, `r2/b5_grotto_up.jpg`: closed vault, stalactites, lit. |
| 8 | Mid tier of houses missing | partly | Three on the west ledge, three on the north-east block. They are low white boxes (`r2/e11_ledge_houses.jpg`, `r2/e37_block_houses.jpg`), none on stilts over the water. |
| 9 | Promenade a parade ground, sea wall blank | partly | Promenade is 7 m, curved, with lamp posts, bollards, chain, palms (`r2/e13_prom_w_n.jpg`, `r2/e16b_prom_along.jpg`). Inner wall: lanterns and anchors only. Outside: no rock foot, no flowers, no falls visible (`r2/A7_seawall_out.jpg`, `r2/c4_drain_w.jpg`, `r2/c5_drain_e.jpg`). |
| 10 | Lighthouse bluff is a 5 m box | mostly fixed | Crag at +15 with a railed stair (`r2/e30_cragstair_foot.jpg`, `r2/A3_west.jpg`). The view from the top is blocked by its own rock rim (`r2/e23_crag_top_sw.jpg`, `r2/e29_crag_photo.jpg`). |
| 11 | Piles in the walkway at the zigzag | fixed | Zigzag removed; landing is clear (`r2/e20_landing_w.jpg`). |
| 12 | Blank walls on home-made cottages | partly | Side windows exist; they render as black-and-white static (`r2/e12b_westquay_w.jpg`). The hub gate still opens on a white gable (`r2/e01_hubgate.jpg`). |
| 13 | West side does not match | mostly fixed | Swing platform is out over the water on braced piles with bulb strings (`r2/c7_westcliff_air.jpg`). West quay: two small houses and a stall on 20 m of bare paving. |
| 14 | Few boats, jetties, lamps | partly | Lamp posts every 3.5 m on every quay edge, five rowboats, two jetties, jellyfish visible. One crane. The water is now dominated by seven game targets. |
| 15 | Falls short and narrow | not fixed, worse | Manifest: lip 3.4 m wide, drop 4.1 m (r1: 6.5 m). Bridge moved to y -56, 11 m in front: that part is fixed. |
| 16 | Water glow on cliffs | mostly fixed | Teal light with caustics on rock, hulls and piles near the water (`r2/b9_boat_eastcliff.jpg`). |
| 17 | Beam, mist, bloom, AO | partly | Beam and lantern bloom present. Mist only inside the fall; no baked occlusion under decks. |
| 18 | Water rendering | partly | See finding 5. |
| 19 | Wreck | partly | Ship-kit wreck present; wrong size and colour, finding 6. |
| 20 | 1 m terrain cells | fixed | Basin is holed terrain filled with mesh; no stair-stepped edges. |

The modeller's admissions are all true: west-quay houses small, few boats, neither gate frames the basin, skull
too small. Not admitted: the bastion, the invisible drain falls and rock foot, the blocked crag view, the
static windows, the falls being shorter than in round 1.

## Findings, most damaging first

1. **MODEL. The north-east quarter is a stone fortress.** x 62.5..88, y -45..-59.5: bastion, shelf and grand
   stair are one mass of `stone_castle` 9 m high with three barred arches, and the block behind it is another
   (`r2/c6_bastion_air.jpg`, `r2/A5_sheet_low.jpg`, `r2/e20_landing_w.jpg`, `r2/e21_shelf_tideglass.jpg`). The
   sheet's north-east is rock with timber: a stair from the arch, three zigzag timber flights on trestles,
   boardwalk landings on piles over the water with palms, stilt houses above. Keep the walk surfaces and
   colliders; replace the masonry faces with rock-kit cliff (x 66.5..88 along y -52 and the bastion's west and
   south faces), pull the bastion's south face back from y -57.5 to y -53 and give the freed 4.5 m to water,
   carry the Smuggler's Stair's lower half and the mid-to-quay flight as timber on trestles standing in the
   water, and build the landing at y -57..-60 as a plank deck on piles, not a paved quay. Budget 25k triangles.

2. **ASSET + MODEL. The skull, and the wall it needs.** Today (`r2/c1_skull_front.jpg`,
   `r2/e39_prom_skull_far.jpg`, `r2/e07_bridge_mid_n.jpg`): the recognisable face (sockets, nose, teeth) sits
   between z -6 and about 0, 6 m wide; above it the "cranium" is a pale blue dome with random dark blotches
   that reads as a spotted boulder; the rope bridge at z +0.6 crosses exactly at the brow, so from the
   promenade the skull is two cyan dots under a plank line, about 1/12 of the frame width. From the air it is
   a white smear (`r2/A1_south.jpg`). The fall is 3.4 m wide and 4.1 m high and hides the mouth. In the sheet
   the skull is about 13 m wide and 15 m tall, sits in the UPPER half of the cliff with its crown just under
   the rim, and the fall drops a further skull-height from its mouth to the pool: about 25 m of wall.
   What the land must provide for the new carved skull:
   * A rock headland x 46..66, y -45..-39.5, top irregular at +16 to +17 (8 to 9 m above Harbour Street, 22 m
     above the water at -6). It takes the rail-side half of the street; the street keeps 5 m behind it
     (y -39.5..-34.5) and gains two belvederes at x 44..46 and x 66..68 looking along the wall. Raising the
     whole street is not needed.
   * Skull 13 m wide x 15 m tall x 5 to 6 m relief, centred x 56: chin at z 0, crown at z +15, face plane at
     y -45 with brow and cheekbones projecting to y -49. Sockets 2.6 m wide, 1.5 m deep, centres (53.2, +9)
     and (58.8, +9), dim teal emissive on the back wall only. Rock the colour of the cliff, bone only on worn
     edges, moss and vines from the crown.
   * Mouth: a cave 6 m wide x 5 m high, floor at z +0.5, the fall leaving the lower jaw at z +1, 5 m wide at the
     lip, widening to 8 m at the pool, dropping 7 m to the water (WATERFALL drop 7.0, mist 2).
   * Boat grotto: a separate low arch at the waterline under the chin, 5 m wide x 3.2 m high at y -45, hidden
     behind the fall, keeping today's 10 x 8 x 5.5 m chamber and Stolen Tide's path unchanged.
   * Bridge: stays at y -56, z +1. With the chin at z 0 the whole face is above the deck from every quay.
   Sheet crop: x 420..560, y 150..330 of the 1227 px sheet.

3. **MODEL. The water is too small and full of game furniture.** The sheet's lagoon covers nearly half the
   land; the build's is about 1,600 of 5,000 m2 (`r2/A4_top.jpg`). On it float seven bullseye targets on 2.5 m
   maroon rafts for Broadside of Roses (`r2/b2_boat_south_n.jpg`, `r2/b10_water_surface.jpg`); from above they
   are seven dark blots, from a boat they are the foreground of every view, and the sheet has none. Cut to
   three, half the size, dressed as barrel buoys, grouped at (58..66, -84..-88) in front of the cannon.
   Reclaim water: finding 1's 4.5 m at the bastion, pull the east quay edge from x 85.8 to 87 south of the
   ship, and round the two north corners (at (47.8, -45) and (85.5, -60)) with 5 m radii.

4. **MODEL. Rock crests and flowers intrude on walks and views.** (a) Crag photo spot "Lantern Water" at
   (94.6, -43.6, +15) looks into a rock rim 1.5 m higher than the rail (`r2/e29_crag_photo.jpg`): drop the
   crest below z +15.3 along the crag's south and west edge. (b) Bastion bridge head at (64.5, -56, +1): a
   rock fills the lower half of the view west (`r2/e06_bastion_w.jpg`). (c) Green and white rock tops poke
   through the street rail at x 50..58 and at (37..40, -44) by the hub gate, with a strip of bright green
   terrain across the paving (`r2/e02_street45_e.jpg`, `r2/e01b_hubgate_se.jpg`, `r2/e26_street80_w.jpg`).
   (d) `lp.flowers` and `lp.vine` glints are 0.3 to 0.6 m magenta octahedra; on the promenade a 2 m rock with
   them sits in the walk at about (57, -94) (`r2/e16b_prom_along.jpg`, `r2/e09_ledge_swing.jpg`). Make petals
   0.06 to 0.1 m in clusters of 40 to 80, or flat leaf cards. (e) At (61..64, -93.5..-95) eye height is behind
   a dark sloped panel of the Broadside stand (`r2/e14_prom_mid_n.jpg`): lift it to 3 m clear.

5. **SYSTEM (water). Opaque from above, no depth, blocky reflections, no falls outside.** From the quay and a
   boat the surface is good: ripples, lantern streaks, foam ring at the fall (`r2/b10_water_surface.jpg`,
   `r2/e13_prom_w_n.jpg`). From the air and the street it is one flat turquoise fill edge to edge
   (`r2/A4_top.jpg`, `r2/e03_rail_s.jpg`); the sheet's is clear at the edges (rocks, ribs and sand visible),
   dark blue in the middle and brightest on a shelf at the south. Needs depth-driven colour and transparency
   from the bed mesh (bed -10 centre, sand shelf at -7 along the promenade). Reflections of boats and lamps
   have staircase edges 10 to 20 px wide (`r2/c10_jelly.jpg`). The two drain falls `drain14` (51.7, -95.2)
   and `drain36` (81.9, -95.0) draw nothing from outside (`r2/c4_drain_w.jpg`, `r2/c5_drain_e.jpg`); they
   also coincide with the towers at 1/4 and 3/4 of the wall. The skull fall is a grainy white sheet with
   visible vertical streak tiling from inside the grotto (`r2/b4_grotto_in_s.jpg`); fine at distance.
   Jellyfish read well from the quay, as blurred white discs from above.

6. **ASSET (ship kit). The wreck is a glowing green cage.** Ribs rise to z -0.1, 6 m above the water, emissive
   green with caustics, taller than the rowboats' lamps and nearly as tall as the swing platform
   (`r2/b7_wreck.jpg`, `r2/b2_boat_south_n.jpg`); from the air its `ship_wreck_glow` disc is a mint boat
   shape (`r2/A4_top.jpg`). Sheet: dark weedy timber, ribs 3 m out of the water, on rocks at the SOUTH end
   near the promenade, glow in the water under it. Scale the ribs to 3 m, timber `wood_dark` with 20 % weed,
   move to (66, -84), drop the glow disc and let the water system light it.

7. **MODEL. Home-made houses: white boxes with static windows.** West ledge (3), north-east block (3), west
   quay (2): flat white plaster, flat dark roofs, windows that render as black-and-white noise
   (`r2/e12b_westquay_w.jpg`, `r2/e11_ledge_houses.jpg`, `r2/e37_block_houses.jpg`, `r2/c7_westcliff_air.jpg`).
   Next to the kit houses on the east quay (`r2/e19_eastquay_houses.jpg`) they look unfinished. Use kit
   buildings where the footprint allows (two `townhouse_*` on the west quay at (38, -84) and (38, -90), 3
   storeys), and for the ledge houses add crimson scalloped roofs, timber framing, a jettied upper floor and
   stilts out over the water at x 44..46. The noise is the `window_warm` material under the new lighting on
   these boxes: tag LIGHT if it is not the land's doing.

8. **MODEL. Sea wall: pleated curtain, giant blocks, nothing outside.** Outside, the 2 m segments meet at
   visible angles so the wall reads as vertical pleats, towers stop 1 m short of the ground plane, and the
   rock foot is below the outside ground (blobs at z -7..-10; only black triangles show)
   (`r2/A7_seawall_out.jpg`, `r2/b11_drainfall.jpg`). No crimson skull banners on any tower, inside or out
   (`r2/e40_seawall_inner.jpg`). `stone_castle` blocks are 1.2 x 0.6 m, twice a guest's shoulder width.
   Fix: weld the wall into one smooth curved strip, batter it 8 degrees, raise the rock foot to z -8..-3 with
   20 outcrops 3 to 5 m across, move the drains to the mid-spans at 3/8 and 5/8, hang a 1.2 x 3 m crimson
   banner on each of the five towers inside and out, and halve the masonry UV scale across the land.

9. **MODEL. Neither gate opens on the basin.** Hub gate: a white gable, a 4 m stair and bulb strings; the
   basin is behind the cottage at (36..44, -47) (`r2/e01_hubgate.jpg`). Remove or lower that cottage's roof
   ridge below z +5 and open the rail at (30..36, -44.6) so the swing ship and the water show at once.
   Smuggler's gate: a stone trench of stairs with sky at the top (`r2/e04_smuggler_gate_s.jpg`); drop the
   cheek walls to 1 m rails and put the lighthouse or the galleon's mast tops on the axis.

10. **MODEL. Cliff rock has no strata, texture or waterline talus.** Faces are 3 to 5 m smooth facets in pale
    blue-grey (`r2/b9_boat_eastcliff.jpg`, `r2/e32_bastion_skull.jpg`). The sheet's rock is dark purple-brown
    in thin horizontal beds with planted ledges. Use the kit's finer LOD on the neck and the crag, darken
    `lagoon_rock` towards #3f3550, and add 25 to 30 boulders 0.8 to 2 m breaking the waterline along the west
    ledge face, the crag foot and under the skull. Budget 15k.

11. **LIGHT. Street and stairs are blown out; decks cast no shade.** Harbour Street, the hub stair and the
    Smuggler's lane are near white-pink with mirror reflections (`r2/e02_street45_e.jpg`,
    `r2/e04_smuggler_gate_s.jpg`), flattening the paving; the swing platform's underside is flat magenta with
    no occlusion (`r2/b8_boat_westcliff.jpg`). Sheet: warm amber pools at each lamp, dark between. Lower the
    ambient on paving, keep lamp pools, bake or fake occlusion under the platform, bridge and jetties.

12. **LIGHT. Mist and fog.** The sheet has white haze at the fall's pool, along every cliff foot and outside
    the sea wall. Build: a small mist inside the fall only. Add a FOGVOL at (56, -50, -5) 10 x 8 x 4 m and low
    fog bands at the cliff feet and outside the wall (the land has 0 FOGVOL marks).

13. **MODEL. West quay and street are under-furnished.** West quay x 32..46, y -78..-92: two houses, one
    stall, bare paving (`r2/e12_westquay_ne.jpg`). Harbour Street is 10 m of empty wet paving on the rail side
    (`r2/e26_street80_w.jpg`). Add on the quay a boat stair, a net rack, 3 barrel groups, a second crane with
    cargo net at (47, -84); on the street, stalls and benches every 8 m along the rail.

14. **MODEL. Boats.** Five rowboats, all moored at jetties or the cliff. Sheet: three lit boats out on open
    water plus moored ones. Put three with lanterns at (58, -68), (66, -72), (60, -82) and four more along
    the west and north-east quays. A translucent pale stone block floats at the north-east landing edge near
    (67, -60) (`r2/b9_boat_eastcliff.jpg`): give it the quay material.

## Where to spend the spare 81k triangles

North-east timber stairs, trestles and boardwalk village 25k; cliff LOD, strata and talus 15k; headland for
the skull 8k (skull itself is the asset's); sea wall rock foot and banners 10k; ledge and west-quay houses
10k; boats, crane, quay and street dressing 10k.

## The three changes that would most improve the likeness next round

1. Replace the north-east masonry bastion and shelf with rock, timber flights on trestles and a boardwalk
   landing, and give 4.5 m back to the water (findings 1, 3).
2. Build the headland to +16 at x 46..66 and mount the 13 x 15 m skull with its chin at z 0 over a 7 m fall;
   clear the water of targets and shrink, darken and move the wreck (findings 2, 3, 6).
3. Clean every view: drop rock crests below rails, shrink the flowers, fix the home-made houses and their
   windows, make the sea wall's outside rock foot, banners and drain falls actually visible, and open both
   gates onto the basin (findings 4, 7, 8, 9).
