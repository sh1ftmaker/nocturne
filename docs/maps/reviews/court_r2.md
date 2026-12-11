# The Gilded Court: adversarial review, round 2

Target `docs/maps/codex/court.png`. Build `build/v3/assets/glb/court.glb` (14.6 MB, built 2026-12-10 16:30), served
with `tools/overlay_server.py build/v3 8872 web` (the live `web` tree loaded without errors, no fallback needed).
Screenshots: `/tmp/claude-1005/s/946835803444/scratchpad/review-court/r2/`.
Matching aerial (put this next to the sheet): `r2/x22_sheet_big.jpg` (same camera family as round 1's
`r1/a1_sheet.jpg`; `r2/a1_sheet.jpg` is the identical camera at 1280 x 720). Others: `a1b_sheet_low`, `a1c_sheet_wide`,
`a2_east`, `a3_west`, `a4_down`, `a5_castle`, `a7_upper_close`, `a8_west_garden`, `a9_east_close`; eye level `e01` to
`e37`, `y01` to `y12`; close inspection `x01` to `x22`.

Cost (`node tools/check_park.mjs 8872 --lands court`, automatic culling): gate 595k triangles / 454 draw calls,
centre 344k / 284, top 1056k / 734, aerial 1309k / 1430. `court.glb` itself holds 264.8k triangles in 146 meshes
(target 250k). `reach()` reports nothing of court unreachable (3479 cells); 0 console errors.

## Scores

| axis | r1 | r2 | why |
|---|---|---|---|
| silhouette and landmarks | 4 | 7 | Lit ivory castle on a crag with falls and four beams now closes the axis from the gate (`e02_gate_out.jpg`); crag is a bare dark purple stump with slab falls, no pines, no shoulder towers. |
| terrain and verticality | 6 | 7 | West +16 tier and the 28 m crag are real; the east half is still two broad shelves and the upper terrace is unsplit. |
| layout fidelity | 5 | 6 | One diagonal of two, five round fountains of six, five gazebos of nine, pergolas a third of the length and in the wrong place, seating turned its back to the axis. |
| architecture and density | 4 | 6 | Proscenium, gatehouse, turreted walls, gazebos read; retaining faces and the west tier are still blank marble, rotunda oculi are grey cards. |
| materials and colour | 5 | 6 | Gold is gold, walls ivory; terrace paving renders dark mauve where the sheet is pale gold, cypress are Christmas trees, gatehouse door is a flat gold slab. |
| light and mood | 6 | 7 | Bulbs on balustrades and domes carry the aerial; south curtain arcade is unlit navy, lantern bloom clips to white blobs, falls are the brightest thing in the land. |
| eye-level richness | 5 | 6 | Gate view, stage, fountains are good; west tier, Guild Dais, pergola corridors, east upper walk are bare or crude. |
| walkability and scale | 7 | 7 | Reach is clean and lions are right; PHOTO `court` is wedged in a slot, the axis dead-ends at the seating back, a plate overhangs at the diagonal stair head. |

## Round 1 findings, checked

1. Keep is the wrong building: **fixed**. LT keep gone, ivory gatehouse at y 101 (`e29b_gatehouse_far.jpg`,
   `x14_gatehouse_air.jpg`). Its door is a featureless gold slab (`e29_rampart_keep.jpg`), see finding 9.
2. Castle asset: **fixed**. Ivory, lit, gold caps, crimson banners (`x13_castle_close.jpg`). About 40 windows, not 150.
3. Crag and falls invisible: **fixed** for visibility (`e36_castle_from_mid.jpg`, `e32_rampart_north.jpg`; north wall
   is now a balustrade). Quality of crag and falls: findings 2 and 3.
4. Waterfall kit: **partly**. `nk.waterfall` exists with streaks and ledges; reads as lit slabs (finding 3). The two
   east-cliff falls are absent.
5. Domes brown: **fixed** (`a1b_sheet_low.jpg`). New inconsistency: the postern asset's domes on the west wall are
   flat lemon yellow beside metallic gold ones (`a8_west_garden.jpg`, left edge).
6. Too few tiers: **partly**. West tier +16 exists (`x06_west_tier_air.jpg`); upper +18/+21 split not done; east half
   unchanged.
7. Diagonal stairs: **partly**. West one built (`e14b_diag_foot.jpg`, `x03_diag_side.jpg`); east one missing.
8. Round fountains: **partly**, 5 of 6 (two lower, two middle at (±16, 64.9), one upper west). None north-east above
   the rotunda, none in the west garden.
9. Stage: **fixed** as an object (`e21_upper_stage_far.jpg`); the seating that came with it is a regression (finding 1).
10. Proscenium asset: **not needed**, the box build carries it.
11. Gazebos and pergolas: **partly**. 5 gazebos (`e23b_gazebo_fountain.jpg`, `e33b_rampart_gazebo.jpg`); pergolas
    are 9 m long, not 25 m, and pressed against the rampart face (finding 7).
12. Bulbs on balustrade piers: **mostly fixed** (`e14c_diag_top.jpg`, `a7_upper_close.jpg`). Side wall merlons still dark.
13. Window and arch glow: **partly**. Gatehouse and some bays lit; the south curtain's inner arcade is dark navy
    (`y12_gate_side_w.jpg`, `e04_lower_west.jpg`); retaining faces have no arches at all (`y07_tier_wall.jpg`).
14. Side walls: **fixed**. Ivory, a gold-domed turret per step, domed posterns (`a1b_sheet_low.jpg`).
15. Planting: **not fixed, slightly worse**. Manifest has 118 props (122 in round 1): 36 `topiary_cone`,
    23 `bush_rose`, 6 `hedge`, 6 `flowerbed`. Sheet has 60+ cypress and rose masses at every corner.
16. Lions and knights: lions **fixed** (4 m, on 2.5 m plinths, `e09b_lion.jpg`). Knights at scale 2 are crude white
    torsos with a red disc (`x14_gatehouse_air.jpg`): **partly**.
17. Carousel plinth: **fixed** (`e12_rotunda_close.jpg`).
18. Nook and photo: **fixed** (`e16_pocket.jpg`, `e30_rampart_photo.jpg`), but a new bad photo spot appeared (finding 1).
19. Searchlights and moon: beams **fixed** (4, `a5_castle.jpg`); moon is small and high on the axis, not huge and low
    to the right: **not fixed**.
20. Review tooling: serve command in the brief **fixed**; date furniture preview not checked.

## Where a fix made things worse

* The banked seating rises AWAY from the stage and has no centre aisle, so the top of the main stair now faces a
  1.3 m red wall where round 1 had an open view of the stage (`r1/e20_upper_stage.jpg` against `r2/e20_upper_stage.jpg`,
  `y05_stairhead.jpg`, `x20_aisle_top.jpg`).
* Prop count fell while triangles rose to 265k; the top view costs 1.06M triangles and 734 draw calls.
* Lanterns on piers bloom to white discs that hide what is behind them (`e15c_tier_look_s.jpg`, `e31_rampart_e_south.jpg`).

## Findings (most damaging first)

1. **MODEL** Seating blocks the axis. `parts.seating` at centre (0, 91.55), r 7.7 to 11.9, arc 130, rows stepping up
   outward, aisles only at ±1/3 arc. The sheet (crop x 590..820, y 290..340) shows five low red steps rising TOWARD
   the stage, open to the terrace. PHOTO `court` at (0, 80.2) stands in a 0.5 m slot between the stair-head pool
   kerb and the seating back: looking north the bottom third is red wall, looking south it is a marble kerb
   (`e25_upper_look_south.jpg`). Fix: cut a 3.5 m aisle on the axis (270 degrees), drop the back row riser so the
   outer rim is no more than 0.5 m over the terrace, shorten the stair-head pool to y 76..78, move the PHOTO to
   (0, 79) once the view is open.
2. **MODEL** The crag is a bare dark stump. From the sheet camera it is a purple-black block with a flat top
   (`x22_sheet_big.jpg`, `a2_east.jpg`); the sheet's crag is mid-grey rock catching warm light, with 40+ pines on
   its ledges, lamps along its lip and two small gold-domed towers on its shoulders (crop x 240..1180, y 30..200).
   Lighten the `rock` to about twice its albedo, scatter 40 pines (3 to 6 m) on ledges and along the lip, add a
   domed `drum_tower(r=1.8, h=7)` at each shoulder about (±38, 112, +34), and 12 lamps on the lip.
3. **ASSET** Falls read as LED panels. Six flat rectangular sheets 5 to 7 m wide with square stepped ledges and cyan
   pads at the foot, brighter than the castle (`e33_rampart_castle.jpg`, `x08_falls_close.jpg`, `y09_falls_from_walk.jpg`).
   Sheet falls are 2 to 5 m wide, irregular, splitting into 2 or 3 strands round rock, with white mist at the foot
   and no cyan. Waterfall kit needs: tapered and split strand variants, an irregular lip, emissive cut by about
   half, cyan foot glow replaced by a soft white mist emitter, ledges as rock not boxes.
4. **MODEL** Terrace paving is dark mauve. Middle, west and upper terraces and the keep walk render as wet
   purple-grey slabs (`a7_upper_close.jpg`, `e15b_tier_east.jpg`, `e23b_gazebo_fountain.jpg`); only the axis is ivory.
   The sheet's ground is pale warm stone everywhere. Use the axis `marble` (or a cream tile at 0.7+ albedo) for all
   walk surfaces and keep the dark tile only as 0.5 m borders.
5. **MODEL** Retaining faces and the west tier are blank. Faces f1, f2, the tier face at y 70 and the diagonal
   stair cheeks are plain marble with pilasters (`y07_tier_wall.jpg`, `e14_guild_dais.jpg`, `e13_mid_west.jpg`). The
   sheet has a lit arched niche every 3 m on every face, a banner every second bay. Run
   `blind_arcade(lit=True, bay=3.0)` on every face over 2 m high and set the south curtain's inner arcade to lit.
6. **MODEL** Cypress are Christmas trees and too few. `topiary_cone` renders as a fat bright-green cone with
   sparkles in a white pot (`e03_inside_gate.jpg`, `e04_lower_west.jpg`); two stand IN the stair-head pool basin
   (`x20_aisle_top.jpg`). Sheet: dark slender columns 5 to 6 m tall, about 1 m wide, 60+ of them in pairs. Build a
   `cypress` (0.5 m radius, 5.5 m, dark green, no lights, under 60 triangles), place 70: pairs at every stair foot
   and head, every 6 m along faces f1, f2, f3 and both side walls. Add 40 `bush_rose` in masses of 3 to 5 at
   terrace corners.
7. **MODEL** Pergolas are corridors against a wall. Both run 9 m at y 92.6 hard against the rampart face, 3 m wide,
   with pink ellipsoids stuck to the wall and green blobs hanging from beams (`e23c_pergola_w.jpg`, `e24b_pergola_e.jpg`).
   Sheet (crops x 240..450, y 230..300 and x 960..1130, y 230..300): free-standing arched rose tunnels 25 m long at
   the FRONT of the upper terrace. Move to y 80, x -38..-14 and x 18..40, 8 arches each, each arch wrapped in a
   continuous rose mass.
8. **MODEL** East half is unfinished. No east diagonal stair, no fountain above the rotunda, upper east is a
   stall and a 9 m pergola (`x04_upper_east.jpg`, `y03_upper_e_walk.jpg`). Add the mirror flight from about (9, 78, +18)
   down to (14, 68, +13) as far as the rotunda plinth allows, a `round_fountain(r=2.4)` at (32, 90, +18), gazebos at
   (20, 64, +13) and (-36, 80, +18).
9. **MODEL** Gatehouse door and statues. The door is an unbroken gold arch 6 x 9 m with a specular hotspot
   (`e29_rampart_keep.jpg`); the sheet's is panelled with a lit fanlight. Add 2 x 4 raised panels, a centre seam,
   studs and an emissive fanlight. The knights are torsos with a disc (`x14_gatehouse_air.jpg`).
10. **ASSET** Marble knight and gilt angel statues. Knights: 5 m, standing, sword point down, helm with plume,
    about 1.5k triangles, two at (±8.6, 97.6, +24). Angels on the proscenium shoulders are dark bronze cones with
    spike wings (`x14_gatehouse_air.jpg`, `e21_upper_stage_far.jpg`); sheet shows bright gold robed figures with
    feathered wings, 4 m. Sheet crops x 580..860, y 80..150 (knights) and x 600..820, y 185..250 (angels).
11. **MODEL** West garden parterre missing. Sheet x 230..420, y 440..560: circular clipped-hedge parterre with a
    gazebo at the centre and rose beds. Build has two box hedges on bare paving round the Guild Dais
    (`x06_west_tier_air.jpg`). Lay three concentric 0.6 m hedge rings (r 3, 5, 7) round (-28.6, 66.2) with four gaps.
12. **LIGHT** Lantern bloom clips. Pier lanterns flare to white discs 1 to 2 m across on screen at 5 to 10 m
    (`e15c_tier_look_s.jpg`, `e09b_lion.jpg`, `e31_rampart_e_south.jpg`). Cut their emissive or bloom threshold so the
    lantern glass stays amber and readable.
13. **LIGHT** Unlit glazing. South curtain inner arcade is dark navy (`y12_gate_side_w.jpg`); the rotunda drum's 16
    oculi are flat grey octagons (`e30_rampart_photo.jpg`, `y04_upper_e_south.jpg`); castle has about 40 lit windows
    where the sheet has 150+. All should be warm emissive.
14. **MODEL** Plate at the diagonal stair head. A thin marble slab with a visible triangular underside projects
    over the tier near (-11, 78, +18) (`e14c_diag_top.jpg`). Give it a skirt to the ground or trim it to the face.
15. **MODEL** Throne dais litter. Pink and white diamond shards are strewn on the dais steps (`e23_throne.jpg`) and
    on the proscenium arch; they read as broken crystal, not flowers. Replace with `flowerbed` or `flower_urn`.
16. **MODEL** Postern dome colour. The postern asset's domes are flat lemon yellow (`a8_west_garden.jpg`,
    `x22_sheet_big.jpg` west wall); pass the land's gold material.
17. **MODEL** Budget. 264.8k triangles against 250k, and the planting above adds more. Recover from the
    seating (47 SEAT rows of velvet), dome segment counts on the 16 wall turrets, and bulb geometry.
18. **LIGHT** Moon. Small and high on the axis (`a5_castle.jpg`); sheet has a huge full moon low to the north-east.
19. **SYSTEM** Water stair has no water on its treads: they render as dark navy marble with gold nosings
    (`x01_stairhead_seating.jpg`, `a7_upper_close.jpg`) while the landing pools are turquoise. Needs a thin flowing
    sheet over each tread and riser from the water system.
20. **SYSTEM** Crag stands in a flat purple void with no ground at its foot from the east and west
    (`a2_east.jpg`, `a3_west.jpg`). The park backdrop needs foothills or mist round the base of sky-group pieces.

## The three changes that would most improve the likeness next round

1. Open the stage to the axis (finding 1) and finish the east half (finding 8).
2. Make the ground pale and the faces lit: cream paving on every terrace, lit arcades on every retaining face
   and the south curtain (findings 4, 5, 13).
3. Dress the crag and plant the land: grey rock with pines and shoulder towers, narrower falls with mist, 70 dark
   cypress and rose masses, pergolas moved to the terrace front (findings 2, 3, 6, 7).
