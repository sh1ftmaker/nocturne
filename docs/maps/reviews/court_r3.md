# The Gilded Court: adversarial review, round 3 (final)

Target `docs/maps/codex/court.png`. Build `build/v3/assets/glb/court.glb` (16.3 MB, built 2026-12-10 17:58; build log
258.6k triangles, 115 meshes, 805 marks), served with `tools/overlay_server.py build/v3 8872 build/websnap/web`.
Screenshots: `/tmp/claude-1005/s/946835803444/scratchpad/review-court/r3/`.
Matching aerial (put this next to the sheet): `r3/m1_sheet_match.jpg` (1430 x 1100, the same camera as
`r2/x22_sheet_big.jpg`). Others: `a1b_sheet_low`, `a1c_sheet_wide`, `a2_east`, `a3_west`, `a4_down`, `a5_castle`,
`a7_upper_close`, `a8_west_garden`, `a9_east_close`; eye level `e01` to `e37`, `y01` to `y12`, `n01` to `n22`; close
inspection `x01` to `x19`; neighbours under natural culling `f1_far_west`, `f2_far_east`, `f3_far_south`,
`f4_sheet_natural`; castle A/B with systems switched off `q_default`, `q_mat0`, `q_bake0`, `q_light0`.

`reach()`: nothing of court unreachable (3483 cells). Natural culling, eye level: 0.36M to 1.8M triangles, 159 to 620
draw calls. With `vis.force('all')` single frames spiked to 5.8M (`a1_sheet`) and 7.9M triangles / 2472 calls
(`a2_east`, `e34_carousel_from_upper`); not reproduced under natural culling, so not counted against the land.
Environment note, not a finding: the shared browser's GPU process crashed once during this review (card at
23.8 of 24.5 GB with the training job and seven review tabs); two shot runs came back white and were re-shot.

## Scores

| axis | r1 | r2 | r3 | why |
|---|---|---|---|---|
| silhouette and landmarks | 4 | 7 | 7 | Shapes are better (shoulder towers, pines, full castle), colour is worse: crag and castle render salmon-crimson, falls teal, pines black, gate towers brown brick with cones. |
| terrain and verticality | 6 | 7 | 7 | East diagonal adds a route; upper terrace still one 18 m shelf, east half still two shelves against the sheet's stack. |
| layout fidelity | 5 | 6 | 8 | Six fountains of six, both diagonals, seating open to the axis, pergolas free-standing; gazebos 6 of 9, west pergola 14 m of 25. |
| architecture and density | 4 | 6 | 7 | Lit arcades on every face, panelled gatehouse door, real knights and angels; niches are flat cards under a slab hood, rotunda oculi still cards. |
| materials and colour | 5 | 6 | 6 | Cream paving and coursed ashlar are right; marble veins are closed scribbles on every surface, roses are tilted cubes, parterre is a slab, the backdrop is the wrong colour. |
| light and mood | 6 | 7 | 7 | Arcades and bulbs carry the land; lower terrace floor clips to white, shaded marble goes mauve-pink, the crag gets no warm light at all. |
| eye-level richness | 5 | 6 | 7 | Gate view, stage, throne, carousel interior hold up; planting and flowers fall apart at 5 m. |
| walkability and scale | 7 | 7 | 7 | Reach clean; five cypress stand on the stage, cypress stand in the west tier walk, PHOTO `court` looks south into a fountain jet, the slab at the west diagonal head is still there. |

## Round 2 findings, checked

1. Seating blocks the axis: **fixed**. Low red steps rise to the stage with a centre aisle (`e20_upper_stage.jpg`,
   `a7_upper_close.jpg`). Looking north the PHOTO is good; looking south see finding 9.
2. Crag a bare dark stump: **partly, and regressed in colour**. Pines, shoulder towers and lip lamps exist
   (`m1_sheet_match.jpg`); the rock is now salmon-red and the pines black (finding 1).
3. Falls read as LED panels: **partly**. Translucent curtains with mist (`e32_rampart_north.jpg`); still 4 to 7 m
   rectangles, teal, with black box mouths (finding 2).
4. Terrace paving dark mauve: **fixed** (`a7_upper_close.jpg`, `n12_floor_low.jpg`); now clips to white (finding 8).
5. Retaining faces blank: **fixed** as coverage (`x05_pergola_w_air.jpg`, `f3_far_south.jpg`); quality of the niche in
   finding 10.
6. Cypress are Christmas trees: **fixed** as an object (dark, slender, 70 planted); placement faults in finding 4;
   rose masses are cubes (finding 5).
7. Pergolas are corridors against a wall: **mostly fixed**. Free-standing at (-22.6, 79.6) 14 m and (29.4, 88.2) 21 m
   (`n02_pergola_w_in.jpg`, `n03_pergola_e_in.jpg`); west one is 11 m short, roses are cubes.
8. East half unfinished: **mostly fixed**. East diagonal (`n04_diag_e_head.jpg`, `x15_east_diag_air.jpg`), east
   fountain (24, 91.9), gazebo (39, 84). Still no +18/+21 split.
9. Gatehouse door: **fixed** (`e29_rampart_keep.jpg`: 2 x 4 panels, studs, seam, lit fanlight).
10. Knight and angel statues: **fixed** as silhouettes (`n06_knight_w.jpg`, `e20_upper_stage.jpg`); the knight's head is
    a lumpy blob and marble scribble runs across the figure (finding 7).
11. West garden parterre: **not fixed**. Built, reads as a solid slab (finding 6).
12. Lantern bloom clips: **fixed** (`e09_landing_n.jpg`: lantern glass stays amber).
13. Unlit glazing: **partly**. South curtain arcade lit (`f3_far_south.jpg`); castle has more lit windows than round 2 (not counted); rotunda drum
    oculi still one white and one black octagon card (`e30_rampart_photo.jpg`).
14. Plate at the diagonal stair head: **not fixed** (`e14c_diag_top.jpg`, slab with a dark triangular gap, bottom centre).
15. Throne dais litter: **fixed** (`e23_throne.jpg`).
16. Postern dome colour: **fixed** (`f1_far_west.jpg`).
17. Budget: **not fixed**: 258.6k against 250k.
18. Moon: **partly**. Large now, but dead on the axis behind the castle (`a5_castle.jpg`); sheet has it low to the
    north-east.
19. Water on the water stair: **fixed** (`e02_gate_out.jpg`, `e09_landing_n.jpg`).
20. Crag in a void: **partly**. A mist bank exists; the crag still sits on a flat pink wedge with a straight edge
    (`a2_east.jpg`, `x19_crag_e.jpg`).

Round 1 leftovers: tiers (r1 6) partly; gazebos (r1 11) 6 of 9; searchlights fixed; everything else closed above.

## The new shared systems, judged against the sheet

* **Material system.** Ashlar on the curtain walls, turrets and gatehouse is the best surface in the land
  (`n11_wall_close.jpg`, `e29_rampart_keep.jpg`). `marble` fails: its veins are closed, map-contour loops about 0.5 to
  1 m across, identical on floors, walls, piers, kerbs and the knight (`n12_floor_low.jpg`, `e06_pavilion_w.jpg`,
  `n20_knight_front.jpg`); it reads as crazed plaster. The checker is in use and reads as 2 m cream and tan squares
  (`a7_upper_close.jpg`), acceptable. The library does nothing visible on the crag: `q_mat0.jpg` (`?mat=0`) and
  `q_default.jpg` are the same picture, and `sky_rock_court` carries neutral vertex colour (255, 128, 128), so no
  strata, moss or tide line where the sheet has its most textured rock.
* **Baked contact shading.** Reads well at wall feet in lamp light. In shade it pushes ivory marble to mauve-pink
  (`n15_west_face_f2.jpg`, `n04_diag_e_head.jpg` stair flight, `n07_far_west.jpg`); the sheet's shadows stay ivory
  with a lavender cast. The crag and castle have no bake at all.
* **Wall normals.** No inverted or black faces found on any curtain wall, turret or retaining face.
* **Far versions of neighbours.** From the upper terrace and rampart, Hexwood, Circuit and the hub read as complete
  lands with no holes (`f1_far_west.jpg`, `f2_far_east.jpg`, `f3_far_south.jpg`). Failures next to the sheet: Circuit's
  trees are black flat-topped blobs on the skyline (`f2_far_east.jpg`), and the park stands on a featureless violet
  plane where the sheet has misty mountains.
* **Castle and crag at full detail.** Castle geometry is good (`x13_castle_close.jpg`). Both are the wrong colour:
  finding 1.
* **Garden kit.** Cypress: right silhouette, noisy pixel-crawl foliage up close (`y12_gate_side_w.jpg`). Rose bush at
  `garden_lod` 1: a hexagonal green block with three tilted coloured squares (`n11_wall_close.jpg`,
  `e14c_diag_top.jpg`). Rose climber: green and red cubes strung on the pergola beams (`n02_pergola_w_in.jpg`).
  Parterre: confirmed slab (`e14_guild_dais.jpg`, `x06b_parterre_down.jpg`). Knight: finding 7.

## Findings (most damaging first)

1. **LIGHT** Crag and castle are salmon-crimson. Sheet (crop x 240..1180, y 0..200): mid-grey rock catching warm
   light, ivory castle with gold caps. Build: every south face of both is flat salmon to crimson
   (`m1_sheet_match.jpg`, `e02_gate_out.jpg`, `x13_castle_close.jpg`, `x19_crag_e.jpg`), where round 2 had an ivory
   castle (`r2/x13_castle_close.jpg`). It is not the material library or the light module (`q_mat0.jpg`,
   `q_light0.jpg` are unchanged). The scene's key light (#b6b4ec, 1.0) comes from the north-east, so the faces every
   guest and the sheet camera see are lit only by the #ff8a78 fill at 0.35 from the south-west plus a violet
   hemisphere (my reading of the light rig, not confirmed by switching the fill off). Fix: give `sky_` meshes a
   warm-white front light: either a dedicated ivory flood (#ffe9c8, about 0.8) from the south at 30 degrees elevation
   affecting only the sky group, or self-light: `castle_ivory` emissive 0.16 to about 0.45 at #ffe2b8, and for
   `rock` `pal.court` in `web/src/materials/table.json` a neutral grey `A` about #8f8c98 with `self` 0.10. Raise
   `foliage_pine` self-light so the 40 pines read dark green, not black.
2. **ASSET** Falls are wide teal curtains hung from black boxes. Six sheets 4 to 7 m wide (`P["falls"]`), blue-green,
   each starting at a black `rock_cave` rectangle that reads as a hole in the picture (`m1_sheet_match.jpg`,
   `x13_castle_close.jpg`, `x08_falls_close.jpg`). Sheet (crops x 360..560, y 60..150 and x 880..1080, y 60..170):
   white, 2 to 4 m wide, splitting into 2 or 3 strands, mist at the foot. In `nk.waterfall`: tint white (#eef6ff),
   widths (3.5, 2.5, 2.0) per side, `spread` 0.5 with two `leaps` each so they break on ledges, `amount` 0.7; replace
   each black box with a recessed rock notch no wider than the fall. The two east-cliff falls are still absent.
3. **ASSET** Court gate towers. In the matching aerial the centre foreground is two brown brick drums with conical
   brick roofs (`m1_sheet_match.jpg`, `x11_south_wall_out.jpg`); the sheet's gate (crop x 540..890, y 780..960) is two
   ivory drums with ribbed GOLD DOMES, a gilt crested arch and crimson banners. `asset_gate.py` `court_gate` (built
   by the hub): swap the two cone roofs for the court's gold `dome` (r = tower radius, 8 ribs, finial) on both faces
   and make the tower drums `ashlar_court` above the hub wall-walk height.
4. **MODEL** Planting stands where it must not. Five cypress stand on the stage floor in front of the curtain
   (`n17_stage_cypress.jpg`, `e20_upper_stage.jpg`); cypress on the west tier (+16) stand in the walk, one filling
   the view at (-20, 74) (`y07_tier_wall.jpg`, `e15b_tier_east.jpg`); one more crowds the mid terrace walk near (14, 62)
   (`n21_mid_east_empty.jpg`, position approximate). In `plant()`: exclude the rectangle x -9..9, y 88..95 and anything within
   1.2 m of a face on a walk under 5 m wide; keep pairs at stair feet and heads only.
5. **ASSET** Roses are cubes. Every rose mass and both pergolas are tilted green and red or pink squares
   (`n02_pergola_w_in.jpg`, `n03_pergola_e_in.jpg`, `n11_wall_close.jpg`, `e13_mid_west.jpg`). Sheet: rounded pink
   masses on every corner, continuous rose tunnels. `asset_garden.rose` and `rose_climber` at lod 1 need a rounded
   mound (the kit's own `mound`, 8 sides) with 12 to 20 small blooms, under 150 triangles; until then the land should
   pass `lod=0` for roses and climbers and pay for it from the seating and turret domes.
6. **MODEL** Parterre is a slab. `GARDEN.parterre((-32.6, 62.6, -24.4, 69.6), "knot", hole=3.4)`: an 8.2 x 7 m box
   with a 3.4 m radius hole leaves 0.1 to 0.7 m of pattern, so it renders as one green block round the dais
   (`x06b_parterre_down.jpg`, `e14_guild_dais.jpg`). Sheet (crop x 230..420, y 440..560): clipped hedge scrolls with
   pale gravel between and rose beds. Widen to x -37.5..-20.5, y 62.4..69.6, hole 2.6, `rings=2`, `border_w` 0.4,
   `inner_w` 0.3, and check from the `x06b` camera that `garden_court_gravel` shows between rows.
7. **SYSTEM** Marble veins. See the material verdict above. Needs long, open, directional veins (one dominant
   direction per slab, 2 to 4 m runs, low contrast), slab joints kept; on vertical faces cut vein contrast by half.
   Statues should not take the slab pattern: give them `marble_court_plain`.
8. **LIGHT** Exposure and shade colour. The lower terrace floor and the gate arch clip to white
   (`e02_gate_out.jpg`, `n12_floor_low.jpg`, `a4_down.jpg`), so the checker and veins vanish where most guests enter;
   shaded marble turns mauve-pink (`n15_west_face_f2.jpg`). Sheet: floor is pale gold with visible paving, shadows
   ivory-lavender. Cut lamp intensity on the lower terrace by about a third or lower the paving albedo to 0.6, and
   move the bake's occlusion tint for the court from violet toward warm grey.
9. **MODEL** PHOTO `court` looks south into a jet. From (0, 78.5) the head-pool jet fills the middle third of the
   frame and hides the gate and the hub (`e25_upper_look_south.jpg`). Remove that jet (keep the pool) or move it to the
   two ends of the pool at x = +-1.8.
10. **MODEL** Niches and oculi are cards. Each lit niche is a flat cream pane with a painted grid under a 0.4 m thick
    gold slab hood, no reveal (`e13_mid_west.jpg`, `n20_knight_front.jpg`, `y07_tier_wall.jpg`); rotunda oculi are one
    white and one black octagon (`e30_rampart_photo.jpg`). Recess the pane 0.25 m, replace the hood with a 0.12 m
    gold archivolt, use `window_warm` for every drum oculus.
11. **MODEL** Stair carpets vanish from below. The crimson runner lies on treads only; climbing, the stairs read as
    bare marble with red slivers on the lowest steps (`e06_pavilion_w.jpg`, `e09_landing_n.jpg`), while from above
    they are solid red (`a7_upper_close.jpg`). Carpet the risers too.
12. **MODEL** Rotunda dome is a lampshade. Pale straw translucent shell with thin ribs (`m1_sheet_match.jpg`,
    `f2_far_east.jpg`); sheet (crop x 960..1230, y 330..480): deep gold glazed dome, heavy gold ribs, a gilt lantern.
    Use the amber glass at about half the lightness, ribs 0.25 m wide in `gilt`.
13. **MODEL** Upper terrace still one shelf. Sheet stacks two tiers between the stage level and the rampart; the
    build runs flat from y 76 to 94. A 6 m promenade at +21 against the rampart face (y 88..94, x -40..-10 and
    x 18..40) with one stair each side would add the missing step. Largest remaining structural gap; costly.
14. **MODEL** West pergola is 14 m. `P["pergolas"][0]` = 6 bays of 2.4 m; sheet about 25 m. Make it 10 bays from
    x -36 to -12.
15. **MODEL** Gazebos 6 of 9. Add (20, 64, mid), (-14, 70, mid) and (36, 91, up) at r 1.5.
16. **MODEL** Slab at the west diagonal head, (-11, 78, +18), still open underneath (`e14c_diag_top.jpg`).
17. **ASSET** Knight head. Body, cloak and sword read; the head is a knobbly ball with no helm or plume
    (`n06_knight_w.jpg`). Sheet crop x 580..860, y 80..150: closed helm with a plume. About 200 triangles.
18. **SYSTEM** Crag foot. Flat pink wedge with a straight edge to the east and west (`a2_east.jpg`, `x19_crag_e.jpg`);
    needs a scree skirt or the mist bank raised to cover the foot to +10.
19. **LIGHT** Moon on the axis behind the castle; sheet has it low to the north-east (`a5_castle.jpg`).
20. **MODEL** Budget 258.6k against 250k before any of the above.

## The ten changes for the last pass, in priority order

1. **LIGHT** Light the castle front and crag warm ivory and make the rock grey: flood or self-light on `sky_` meshes
   as in finding 1 (castle emissive about 0.45 #ffe2b8; `rock` `pal.court` A about #8f8c98, self 0.10; pine self-light up).
2. **ASSET** Falls: white tint, widths 3.5 / 2.5 / 2.0 m per side at x = +-34, +-24, +-16, `spread` 0.5, two `leaps`,
   black cave boxes replaced by rock notches (finding 2).
3. **ASSET** `asset_gate.py` `court_gate`: gold ribbed domes instead of brick cones, ivory ashlar drums (finding 3).
4. **MODEL** `plant()`: no cypress in x -9..9, y 88..95 (the stage), none within 1.2 m of a face on walks under 5 m
   (west tier y 70..76, mid terrace near (14, 62)) (finding 4).
5. **ASSET** Garden kit roses and climbers as rounded mounds with small blooms; land passes `lod=0` for them
   meanwhile (finding 5).
6. **MODEL** Parterre: region x -37.5..-20.5, y 62.4..69.6, hole 2.6, `rings=2`, narrower rows, gravel visible (finding 6).
7. **SYSTEM** Marble: open directional veins, half contrast on walls, `marble_court_plain` on statues (finding 7).
8. **LIGHT** Lower terrace exposure down a third (or paving albedo 0.6) and a warm-grey occlusion tint for the court
   (finding 8).
9. **MODEL** Glazing and carpets: recess the niche panes 0.25 m with a 0.12 m archivolt, `window_warm` on every
   rotunda drum oculus, carpet on stair risers (findings 10, 11).
10. **MODEL** Remove or split the jet in the pool at the head of the water stair (about (0, 77)) so PHOTO `court` sees the gate; deepen the rotunda dome
    to gold glass with 0.25 m gilt ribs (findings 9, 12).

Not in the ten because the cost is high for one pass: the +21 promenade (finding 13).
