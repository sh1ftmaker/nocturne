# Hexwood Carnival: adversarial review, round 2

Target: `docs/maps/codex/hexwood.png`. Build: `build/v3/assets/glb/hexwood.glb` (built 16:34, 249,329 triangles,
385 meshes, 71 materials), seen in the game with the scratch build overlaid on the LIVE `web` tree (it loaded; no
fallback to the snapshot was needed). Screenshots (mine): `/tmp/claude-1005/s/946835803444/scratchpad/review-hexwood/r2/`.

* Matching aerial (sheet viewpoint, portrait): `r2/a1_sheet.jpg`. Side by side with the sheet: `r2/side.jpg`.
* Other aerials: `a2_east.jpg`, `a3_west.jpg`, `a4_down.jpg`, `a5_north.jpg`, `a6_hill_close.jpg`,
  `a7_south_close.jpg`, `a8_ravine.jpg`, `a1c_sheet_wide.jpg`, `f14_sheet_mid.jpg`; outside the rim:
  `x1_escarp_west.jpg`, `x2_escarp_nw.jpg`; close: `f1_manorfalls_air.jpg`, `f2_hillfalls_air.jpg`, `f4_yardcliff.jpg`.
* Eye level, 55 shots `e01_gate_in.jpg` .. `e36_manor_from_cross.jpg`, `f3`, `f6`, `f9`..`f13` (both gates, Hex Cross,
  Midway, east cluster, ravine rim, floor and all three bridges, Witch Rise, West Ledge, Mile, Brim Alley, every stair,
  Shelf, Hill, stage, wheel, Yard, postern, manor).
* `__nk.world.reach()`: no hexwood mark unreachable (5590 cells). `node tools/check_park.mjs 8873 --lands hexwood`:
  0 console errors; one frame costs 364k triangles / 467 draw calls at the gate, 566k / 556 at the centre,
  712k / 715 at the top, 1725k / 2150 from the sheet aerial (whole park in view). Marks: 725 (9 WATERFALL, 5 WATER,
  28 LIGHT, 17 EMITTER).

World coordinates are Blender metres (x east, y north, z up). Sheet positions are fractions (x from left, y from top).

## Scores

| | r1 | r2 | why |
|---|---|---|---|
| Silhouette and landmarks | 4 | 6 | The wheel now faces south and is the best thing in the land; a full moon sits behind it. The manor is on the north-east crag but built at 0.8 scale and the Court castle stands twice as high right behind it, so it reads as a chapel at the castle's foot. |
| Terrain and verticality | 6 | 6 | Ravine wanders and has bowls; crag at +30. But every other level is still a flat rectangle (the height grid has straight steps at y 57, y 69, x -62), the outer escarpment is a sheer 40 m box, and the Yard cliffs are black planes with cobble showing through. |
| Layout fidelity | 4 | 6 | Manor, wheel, stage, three bridges, Mile row, west-flank buildings are now where the sheet has them. Missing: the manor's own approach from the east (switchback stair and arched bridge), the east cluster's yard, houses on the hill side of the Mile. |
| Architecture and density | 3 | 6 | 16 crooked striped houses replace the pastel town; right silhouette. Still 16 against the sheet's about 25, far ones show blank flat gables at arm's length, the manor is a single facade. |
| Materials and colour | 4 | 6 | Roofs and tents are two-violet stripe. Walls are hot magenta and crimson instead of plum with dark timber; doors are flat orange rectangles; half the windows are white, not orange; the covered bridge is a brown shed with white panels. |
| Light and mood | 5 | 5 | Streets glow well. Every rock face is unlit black, the falls are lime neon tape, mist exists only on the ravine floor and the Shelf, pumpkins bloom to white, the Shelf and the Yard are dark holes. |
| Eye-level richness | 6 | 7 | Mile, Brim Alley, Hex Cross, Hill and wheel plaza are dressed. The Yard, the Shelf, the ravine walls, the West Ledge backs and the east rim alley are not. |
| Walkability and scale | 7 | 7 | All reachable, stairs climb. A tree stands in the seating bowl, a branch crosses the Midway at head height, rocks float in front of the falls, cobble slits on the Yard cliff. |

## Round 1 findings, checked in the running build

| # | r1 finding | status | evidence |
|---|---|---|---|
| 1 | Wheel edge-on | **fixed** | `a1_sheet.jpg`, `e02_cross_north.jpg`, `e04_witchwalk_in.jpg`, `e24_hill_arrive.jpg`: full circle from the south gate, Hex Cross, Midway and the sheet view. |
| 2 | Wrong town (pastel houses) | **fixed**, colour partly | `e18_mile_east.jpg`, `e19b_mile_front.jpg`, `a8_ravine.jpg`: leaning, jettied, striped swept roofs. Wall colour and doors wrong, see finding 6. |
| 3 | Half the density | **partly** | 16 houses and about 12 tents (`a4_down.jpg`). West flank filled (hall, witch tower, pavilion); east cluster is 2 houses + 2 tents, not 6 round a yard; Mile has 5 + 2. |
| 4 | Manor in wrong place, no crag | **partly** | Moved to (-52, 92.5) at +30 (`e33_manor_front.jpg`). The "crag" is 4 m above the Hill, the manor is scaled 0.8 and is a front only (`e36_manor_from_cross.jpg`, `e16_rise_east.jpg`, `a5_north.jpg`). |
| 5 | Ravine a trench | **partly** | Centre line swings about 6 m, two bowls, mesh walls (`a8_ravine.jpg`, `a4_down.jpg`). Walls are smooth unlit flat-shaded planes; the ledges do not read; half the west wall is a block retaining wall (`e10b_ropebridge_s.jpg`, `e12_ravine_south.jpg`). |
| 6 | One fall, no outer cliff | **partly, and worse to look at** | 9 WATERFALL marks, but only 4 draw as falls (ravine and three escarpment); the Hill fall and both manor falls show a pool and no water (`f1_manorfalls_air.jpg`, `f2_hillfalls_air.jpg`, `e22b_hillfalls.jpg`, `e30b_manorfalls.jpg`), the bridge falls are a 0.3 m scrap (`f3_bridgefalls.jpg`). The escarpment is a flat dark box with three lime strips (`x1_escarp_west.jpg`, `x2_escarp_nw.jpg`, `a3_west.jpg`). |
| 7 | The fall itself | **partly** | Textured, animated, glowing, with spray (`e13_falls_foot.jpg`). Still one perfect 5 x 10 m rectangle with three boulders hanging in the air in front of it (`e10_ropebridge.jpg`). |
| 8 | No mist | **partly** | Reads on the ravine floor and the Shelf (`e11_ravine_north.jpg`, `e22_shelf.jpg`). Nothing from above (`a8_ravine.jpg`), nothing at cliff feet, nothing between houses, and outside the rim a flat purple plain (`a3_west.jpg`). |
| 9 | Red and white tents | **fixed** | `a4_down.jpg`, `e03_cross_west.jpg`. Two red/white striped stall awnings remain at (-47, 40) and (-55, -17). |
| 10 | Hill an empty lawn | **fixed** | 12 m gold proscenium, 5-row bowl, three tents, ring of lamps (`e25b_from_seats.jpg`, `a6_hill_close.jpg`). New fault: finding 12. |
| 11 | Stairs and cliffs black | **partly** | Bulb strings over every flight, treads readable (`e21_weststair.jpg`, `e23_longstair.jpg`, `e29_grandstair.jpg`). Bollard lamps are unlit pale cubes; cliffs are still black (`f4_yardcliff.jpg`). |
| 12 | Stretched cobble on steep faces | **not fixed** | `e30_yard.jpg`, `f4_yardcliff.jpg`, `f1_manorfalls_air.jpg`, `f6_postern_up.jpg`: three 1 m wide, 8 m tall slits of cobble between the black rock panels on the bastion face (x -56..-47, y 76..77) and one on the Yard's west cliff. |
| 13 | Terraces are rectangles | **not fixed** | `a4_down.jpg`: the Shelf, Hill, Yard and Mile back cliff are straight; a 1 m scallop on the Hill lip is invisible from above and from below. The long stair is now a dog-leg (fixed). |
| 14 | South gate | **partly** | Inner face has two dark turrets, iron arch, hat medallion, star strings (`e04b_southgate_inner.jpg`). Not four turrets, no striped spires, no banners, and the Revue's cream halls rise above it on both sides. |
| 15 | Tree circles, thin trees | **partly** | Hex Cross and hat tree have thick trunks, lit hollows and lanterns (`e01_gate_in.jpg`, `e05b_southeast.jpg`); Midway has two lamp rings (`a4_down.jpg`). All trunks and branches are still straight square-section beams. |
| 16 | Midway an empty field | **partly** | 6 m kerbed walk, lamps both sides, banners, bulb strings (`e06_midway_mid.jpg`, `e35_scale_third.jpg`). Outside the kerbs it is still 8 to 10 m of bare cobble each side up to y 30. |
| 17 | Green pollution on the Shelf | **fixed** | `e22_shelf.jpg`: green is a local glow now. The Shelf is instead nearly black. |
| 18 | No full moon | **fixed** | A full moon low in the north behind the wheel (`e04_witchwalk_in.jpg`, `e16_rise_east.jpg`). It is about a third of the sheet's size and pale grey. |
| 19 | Brim Alley blank | **fixed** | `e20_alley.jpg`: hat string, lit windows, date nook, signs. The vines are loose floating triangles. |
| 20 | Walk-in foliage clump at (-66.5, 27) | **fixed** | `e09_rim_falls.jpg`: the clump is gone. The spot now looks at a blank 4 m block wall and a post (the Bell Yard's back), and the falls are half hidden by it. |

## Where a fix made things worse

* The escarpment falls: three uniform lime strips on a flat dark box are the first thing seen from the west and north
  (`x1`, `x2`, `a3_west.jpg`) and look like tape. Round 1's plain wall was less wrong.
* The Yard: taking the manor's light and the old yard dressing away left the Court's first view of the land as a
  black cliff with cobble slits (`e31_postern_in.jpg`).
* `manor_scale` 0.8: moving the manor next to the Court castle and shrinking it made the land's second landmark
  smaller than a Mile house from Hex Cross (`e36_manor_from_cross.jpg`).
* The covered bridge and the two south stalls gained 2 m white window panels that are the brightest flat surfaces
  in the land (`e03_cross_west.jpg`, `e05_witchwalk_west.jpg`, `f13_ravine_ledges.jpg`).

## Paying for it (the land is at 249k of 250k)

Triangles by material in the GLB: `iron` 40.4k, `gold` 26.6k, `wood_dark` 18.6k, `hex_stone_pale` 16.5k, `bulb`
14.4k, `cobble` 13.0k, `hex_pumpkin` 9.0k, `black` 8.3k; all rock (`hex_rock` + `hex_rock_dark`) is 7.3k. The land
spends five times more on fence pickets than on cliffs. Cuts that cost nothing visible:
* Iron fences: one flat picket strip per span with posts every 3 m instead of modelled spikes: 40k to about 18k.
* Gold finials, tent trim and proscenium ornaments at 6 to 8 sides instead of 12 to 16: 26k to about 15k.
* Pumpkins 9k: 8-sided, 3 rings, and halve the count away from Hex Cross and the Mile: to about 3.5k.
* Bulbs 14k: octahedra (8 triangles) everywhere beyond 30 m from a path: to about 8k.
That frees about 45k: 20k for rock (findings 1, 3, 5), 12k for the manor, 8k for house fronts, 5k spare.

## Findings, most damaging first

1. **MODEL. The outer escarpment is a box, not a cliff.** Sheet (0.00..0.20 x 0.05..0.60): broken rock crags
   stepping down into fog, bare trees on the lips, wide white-violet falls in two or three leaps. Build
   (`x1_escarp_west.jpg`, `x2_escarp_nw.jpg`, `a3_west.jpg`, `a5_north.jpg`): a vertical dark wall with a block
   texture from z -22 to +26 along x -101 and y 105, a brick park wall on top, 20 black cone pines at its foot.
   Replace the box with a displaced rock mesh: 3 to 4 irregular buttresses per side pushing out 4 to 9 m, two
   ledges at about +8 and +16, the top edge broken (drop the brick parapet west of the Hill and Shelf for an iron
   fence on rock so the Hill reads open to the sky as on the sheet), `hex_rock` not block texture, 6 dead trees on
   the ledges. About 8k triangles, paid by the iron cut.

2. **SYSTEM. Five of nine waterfalls do not draw and the other four are flat strips.** `hill_falls` (-93, 70),
   `manor_falls_lower` (-58.4, 76.6), `manor_falls_upper` (-58.4, 89.7) show only their pools
   (`f1_manorfalls_air.jpg`, `f2_hillfalls_air.jpg`, `e30b_manorfalls.jpg`); `bridge_falls_upper/lower` (-86, 13.5)
   are a 0.3 m scrap (`f3_bridgefalls.jpg`). All have `drop` under 10 m; the ones that draw are 10 m and 40 m+.
   The escarpment falls draw as 1.2 m wide, 40 to 47 m long uniform lime ribbons with no taper, no break and no
   foam (`x2_escarp_nw.jpg`); the ravine fall is an exact rectangle (`e10_ropebridge.jpg`). Needed from the water
   system: short falls must render; width should vary down the drop (narrow lip, spreading 1.5 to 2x), an alpha
   edge that frays, breaks into 2 or 3 leaps where the mark gives ledge heights, white foam at each impact, and a
   colour option: the sheet's outer falls are white-violet, only the ravine and manor water is green.

3. **MODEL. The Postern Yard is the worst first view in the land.** From the Court postern (`e31_postern_in.jpg`,
   `e30_yard.jpg`, `f4_yardcliff.jpg`, `f6_postern_up.jpg`): a 10 m black cliff on two sides, three vertical slits
   of stretched cobble on the bastion face (x -56..-47, y 76.5) and one on the west cliff (x -62.5, y 66..72), one
   tree, one pool, no building, no sight of the manor or the wheel. (a) Close the slits: the rock panels must
   overlap by 0.5 m or the terrain behind must take the rock material. (b) Give the manor its sheet approach:
   a switchback stair up the bastion face from (-50, 75) at +16 to the manor forecourt at +26 in two flights with a
   lit landing, and the sheet's arched stone bridge (0.62..0.80 x 0.28..0.33) carrying the upper flight. (c) Two
   houses (lod 1) backed against the west cliff at (-60, 68) and (-60, 73) facing east, a tent at (-50, 66), lamp
   piers every 5 m.

4. **MODEL. The manor is too small and is only a front.** Sheet (0.58..0.80 x 0.00..0.22): the tallest building,
   four or five crooked towers with witch-hat roofs, green windows on three floors, its ridge above the wheel's
   hub. Build: one gabled facade about 13 m tall with two thin spires at scale 0.8, its top at about +45, below the
   wheel's hub (+47) and under half the Court castle behind it (`e36_manor_from_cross.jpg`, `e16_rise_east.jpg`,
   `e02_cross_north.jpg`, `a5_north.jpg` shows the back is a bare box). Set `manor_scale` to 1.15 or more, raise
   `L_CRAG` to +34, add a rear block 12 x 10 m with a leaning 26 m tower at the north-east corner and two lesser
   turrets (simple prisms and cones, green emissive windows, about 6k triangles), and put three large dead trees
   on the crag's west side to mask the castle wall behind. Target: manor tip at +66 or higher.

5. **LIGHT. Rock is black everywhere.** Ravine walls (`e10b_ropebridge_s.jpg`, `e12_ravine_south.jpg`), the Mile's
   back cliff, the Shelf's back (`e22_shelf.jpg`), the Yard (`f4_yardcliff.jpg`), the escarpment: no light reaches
   them, so 7k triangles of rock read as holes. The sheet lights every cliff: violet-white from the fog below,
   green beside the water, warm on the lips from lamps. Needed: an emissive or vertex-colour gradient on rock
   (fog colour at the foot fading up 4 m), green bounce within 8 m of each WATER/WATERFALL mark, and a warm rim
   along cliff tops; or cheap non-shadowing fill lights that do not count against the land's 30.

6. **MODEL. House walls, doors and windows are the wrong colour.** Sheet: dark plum and brown timber walls that
   recede, every window warm orange, doors dark wood. Build: walls saturated magenta (#c8208c-like) on the Mile and
   crimson on the Witch Rise and east row (`e19b_mile_front.jpg`, `e17_ledge.jpg`, `e05b_southeast.jpg`,
   `f9_eastrim.jpg`); doors are flat unshaded orange-red rectangles 2.5 x 3 m with no frame, panel or handle; the
   lod-1 houses have white-cream window panes (`e05_witchwalk_west.jpg`, `e06b_eastcluster.jpg`,
   `e15b_westflank_n.jpg`). Walls to plum (#3a2140..#4a2a4e) with the timber kept darker; doors to dark wood with
   an orange fanlight or a 0.4 m lit gap; every pane to `window_warm` orange with a 2 x 2 mullion.

7. **MODEL. Low-detail houses are met at arm's length.** The lod-1 houses on the West Ledge, Witch Rise and east
   row show blank flat gables and sides 9 m wide to paths that pass within 2 m (`e17_ledge.jpg`,
   `e15_westflank_s.jpg`, `f9_eastrim.jpg`). Either turn them so the blank side faces the rim, or give each
   path-facing side two windows, one timber cross-brace set and a lean-to or a sign (about 150 triangles a side).

8. **MODEL. The covered bridge is a brown shed.** Sheet (0.25..0.37 x 0.52..0.57): a striped violet roof with a
   swept ridge and small orange windows, the land's fourth landmark. Build (y 2.6, `e03_cross_west.jpg`,
   `a8_ravine.jpg`, `f13_ravine_ledges.jpg`): plain dark gable roof, plank walls, nine white 2 x 2 m panels each
   side. Use the house roof material (two-violet stripe), sag the ridge 0.6 m, add two small cupolas with bent
   tips, and cut the windows to 0.8 x 1.2 m orange panes with shutters. Same for the two south stalls' white panels.

9. **MODEL. East cluster and Mile are short of the sheet by about nine houses.** Sheet (0.60..0.88 x 0.45..0.70):
   six houses round a tree yard east of the Midway; build: two houses and two tents on the east edge
   (x -41, y 24..32), the Court's pink bastion towers over them (`e06_midway_mid.jpg`, `e06b_eastcluster.jpg`).
   Add three lod-1 houses on the Midway's east side at (-46, 17), (-45, 36) and (-47, 40), tall ones (3 floors,
   15 m) so the Court wall is masked, and one tall house at the Mile's east end (-57, 52) to close the vista that
   now ends on the Court tower (`e18_mile_east.jpg`). Sheet (0.15..0.42 x 0.27..0.33): a second row of roofs
   behind the Mile on the Shelf's lip; add two lod-1 houses on the Shelf at (-88, 60.5) and (-74, 60.5). About
   900 triangles each at lod 1, paid by the pumpkin cut.

10. **MODEL. Terrace edges are still ruler-straight.** `a4_down.jpg`, `a1_sheet.jpg`: the Mile's back cliff (y 58.5),
    the Shelf lip, the Hill's south lip (1 m scallop), the Yard's west cliff (x -62.5) are straight lines 30 to
    40 m long. Raise `hill_lip` amplitude to 3.5 m with a 9 m wave, push two rock buttresses 4 m out of the Mile's
    back cliff at x -86 and x -66, taper the Shelf from 10 m deep at the west to 5 m at the east, and angle the
    Yard's west cliff 12 degrees.

11. **MODEL. Ravine walls and the fall's setting.** (a) Three boulders hang in mid-air in front of the fall and a
    black box sits on its lip (`e10_ropebridge.jpg`, `e13_falls_foot.jpg`): seat them on rock shelves that stick
    out of the back wall. (b) West wall under the stone bridge and the stair is a block retaining wall 30 m long
    (`e10b_ropebridge_s.jpg`, `e12_ravine_south.jpg`): face it with rock, leaving masonry only under the stair.
    (c) The ledges (`ledge_w` 2.4) do not read: widen to 3.5 m on the outside of each bend, put a lantern, a dead
    tree or a boulder pile on each, and add the sheet's clinging path with a rail on the east ledge from the south
    stair to the rope bridge.

12. **MODEL. Things in the way.** A tree stands inside the seating bowl at about (-97, 71); its trunk fills the
    top row and a branch crosses the stage (`e25b_from_seats.jpg`): move it to the rim at (-99.5, 68). A branch of
    the Midway tree at about (-51, 26) passes through head height on the kerb (`e06b_eastcluster.jpg`): raise the
    lowest branch above 3.2 m. Loose salmon-pink awning strips with no frame hang over the Witch Rise path at
    (-91, 6) (`e15_westflank_s.jpg`, `e15b_westflank_n.jpg`): make it a striped violet canopy with a valance.

13. **LIGHT. Mist does not read from above or at cliff feet.** `a8_ravine.jpg`, `e10b_ropebridge_s.jpg`,
    `a3_west.jpg`: the ravine from the bridges is clear air over a dark floor; the plain outside the rim is bare.
    Needed: a fog bed to +2.5 in the ravine visible from the bridges (layered soft cards or a height-fog volume),
    a fog bank 6 m deep at the escarpment's foot hiding the pines' bases and the flat ground for 40 m out, and
    wisps on the Shelf's back cliff and the Yard.

14. **LIGHT. Emissive props clip to white.** Pumpkins (`e06_midway_mid.jpg`, `e35_scale_third.jpg`,
    `e04b_southgate_inner.jpg`), lantern panes and the covered bridge panels bloom to flat white blobs; the sheet's
    pumpkins are orange with carved faces. Lower pumpkin emission to about 0.6 with the face only at 2.0, lantern
    panes to warm amber (#ffc070) not white.

15. **MODEL. South gatehouse.** `e04b_southgate_inner.jpg`: two plain dark turrets with slate cones. Sheet
    (0.25..0.85 x 0.84..0.98): four turrets with two-violet striped spires and red pennants, two banners with the
    hat crest beside the arch, a spiked wall with lantern piers running east and west. Add the outer pair at
    +/-9 m (they are in PARAMS but do not read as turrets from inside), stripe all four spires with the house roof
    material, hang two 1.2 x 5 m banners, and raise the spires to 16 m so they top the Revue halls' cornice.

16. **MODEL. Midway shoulders.** `e06_midway_mid.jpg`, `e07_midway_back.jpg`, `e35_scale_third.jpg`: outside the
    kerbs 8 to 10 m of empty cobble each side between y 12 and y 30. Fill with what is already instanced: two more
    booths at (-60, 21) and (-48, 20), barrel and crate stacks, planters, and the lamp-ringed tree circles' paving
    extended to the kerb.

17. **MODEL. Stair bollards are pale cubes.** `e14b_stonebridge.jpg`, `e29_grandstair.jpg`, `e21_weststair.jpg`:
    0.5 m light grey boxes on every cheek wall with no glow, the brightest unlit objects on the stairs. Make them
    small iron lanterns with an amber emissive pane (or drop every second one; they cost triangles).

18. **MODEL. Trees are beams.** Every signature tree is straight square-section members at fixed angles
    (`e01_gate_in.jpg`, `e30_yard.jpg`, `e22_shelf.jpg`). The sheet's trees are the land's second motif: twisted,
    tapering, many fine twigs. Give trunks 6 sides and a twist, taper branches to a point, add a third level of
    twigs on the five trees nearest paths (Hex Cross, hat tree, Yard, Shelf, Hill); keep the rest as they are.

19. **SYSTEM. Moon size and the castle.** The moon is about 4 degrees wide and grey (`e04_witchwalk_in.jpg`); the
    sheet's is three times that, violet-white, with the manor's towers cut against it. From Hexwood's south half
    the Court castle is the tallest and brightest object in the north-east (`e16_rise_east.jpg`,
    `e02_cross_north.jpg`). Needed: a moon about 12 degrees wide placed on the bearing from Hex Cross to the
    manor, and the Court's west-facing flood lighting dimmed or tinted violet as seen from Hexwood.

20. **MODEL. Leftover red and white.** Striped red/white awnings at about (-47, 40) and (-55, -17) and the
    stage's cream marble piers (`e25_stage.jpg`) are the Revue's and Court's materials. Awnings to violet/pink;
    piers to dark stone with the gold kept.

## The three changes that would most improve the likeness next round

1. Make the edges rock and the water water: a broken rock escarpment with real falls, rock that is lit, the Yard
   cliff closed and given the manor's stair (findings 1, 2, 3, 5), paid for by halving iron, gold, pumpkin and bulb
   triangles.
2. Make the manor the second landmark: scale it up, give it a body and towers, lift the crag, mask the castle
   (finding 4, 19).
3. Bring the houses to the sheet's colour and count: plum walls, orange windows, wood doors, a striped covered
   bridge, nine more low-detail houses on the east side, the Mile end and the Shelf lip (findings 6, 7, 8, 9).
