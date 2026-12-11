# The Velvet Revue: adversarial review, round 2

Target `docs/maps/codex/revue.png`. Build `build/v3/assets/glb/revue.glb` (12.4 MB, 2026-12-10 16:37), served with
`tools/overlay_server.py build/v3 8876 web` (the LIVE `web` tree loaded without errors, so the new light and
backdrop systems are in every shot). Screenshots: `/tmp/claude-1005/s/946835803444/scratchpad/review-revue/r2/`.
Matching aerial (put this next to the sheet): `r2/a1_sheet.jpg` (1312 x 1227, the sheet's format). Others:
`a1b_sheet_close`, `a2_east`, `a3_west`, `a4_down`, `a5_north`, `a6_stage_low`, `a7_row_low`, `a8_supper_low`,
`a9_palace`, `a10_south_cliff`, `a11_west_cliff`, `a12_stage_3q`, `a13_north_skyline`, `a14_east_block`,
`a15_sw_corner`; eye level `e01`..`e42` (round 1's positions), `f01`..`f38` (new route from both gates and every
new landmark), `g1`..`g8` (the hub gate). Contact sheets in `../cs2/`. Cameras that ended up inside new geometry
and must be ignored: `e02`, `e03`, `e20`, `e36`, `e39`, `f22`, `f27`, `f31`.

`check_park.mjs 8876 --lands revue`: 0 console errors, `reach()` 0 unreachable revue cells (4,320 cells, round 1
4,121); frame cost gate 576k triangles / 675 draw calls, centre 585k / 657, top 528k / 590, sheet aerial
1,829k / 2,326. Marks: 1,486 (565 SEAT, 171 BULBS, 63 SIGN, 103 PROP, 29 LIGHT).

**Bulb marks render.** The live light system reads the 171 `BULBS` marks (133 steady, 38 chase): warm strings
with halos on every cornice, rib, tier front and rail (`a6_stage_low.jpg`, `a13_north_skyline.jpg`).

## Scores

| axis | r1 | r2 | why |
|---|---|---|---|
| silhouette and landmarks | 4 | 7 | Fan shell, great dome (+29.8), second dome, rotunda and three crested fronts all read from the sheet view. Lost points: a 12 m blank ivory slab stands in the hub gate (finding 1); every roof is black-maroon from the air where the sheet's are bright crimson. |
| terrain and verticality | 5 | 6 | +13 belvedere, +9.2 club roof and the upper bank (+8) add three levels. South and west edges are still one vertical wall on a 10 m dark rock band; no stepped terraces, no +7 end. |
| layout fidelity | 5 | 7 | Two banks with a cross-walk, free-standing rotunda, club range, Encore pavilions: the sheet's plan is there. Missing: the serpentine swagged promenade between house and clubs, the west terraces, the two-row east block. |
| architecture and density | 4 | 6 | All LanternTown houses gone; arcades on the palace, clubs and pavilions. But one pavilion is built inside-out across the gate, four Encore pavilions are identical, club and palace outer faces and the pavilions' west gables are blank. |
| materials and colour | 6 | 6 | Ivory / crimson / gold everywhere now. Roofs render near black, glazing is clipped cream-white instead of amber, the park wall is still lilac masonry. |
| light and mood | 5 | 7 | Bulb strings, soft sky beams, wet paving, mist and a lit horizon. Lamp globes bloom into 1.5 m white balls that erase the fronts behind them; windows cast nothing. |
| eye-level richness | 6 | 7 | Row, bowl, Supper Row, yard and terrace are full. The first view from the hub gate is a blank wall; south-east garden, the stage's red side box and the wall faces are bare. |
| walkability and scale | 7 | 6 | Everything reachable, but guests walk THROUGH a 12 m solid wall at the main gate (collider depth -11), and the Witch Walk still frames Hexwood's wheel. |

## Round 1 findings, checked

| # | finding | status | evidence |
|---|---|---|---|
| 1 | gold scalloped proscenium | fixed, with a remainder | 22 m shell, 10 lobes, clears the terrace rail (`a6_stage_low.jpg`, `f25_crosswalk_stage.jpg`). It is striped crimson and gold petals, not a gold shell; back is stepped blocks (`f11_terrace_shell.jpg`). |
| 2 | bulbs do not blaze (LIGHT) | fixed | `a13_north_skyline.jpg`, `e04_marquee_main.jpg`. |
| 3 | replace seven LT buildings | fixed, one broken | no LT building left in the manifest; the perfumery replacement is finding 1 below. |
| 4 | searchlights and follow spots (LIGHT) | partly | sky beams are thin and soft (`a13`, `a10_south_cliff.jpg`); stage spots are still pale wedges crossing the proscenium (`e14_floor_stage.jpg`, `f25`). |
| 5 | north skyline | partly | fronts 16 / 14 / 17 m; the gap over the Witch Walk shows Hexwood's wheel and green neon (`a13`, `f06_row_screen_up.jpg`). |
| 6 | palace slab | partly | +13 belvedere, arcaded east faces, yard balcony (`f23_yard_palace.jpg`, `f08_belv_bowl.jpg`); no +7 south end (admitted); west face blank (`a11_west_cliff.jpg`). |
| 7 | great dome (ASSET) | fixed | `f09_belv_dome.jpg`, `a3_west.jpg`. |
| 8 | upper seating bank (ASSET) | fixed | `a12_stage_3q.jpg`, `f26_crosswalk_upper.jpg`; its flank walls and the wall behind it are bare (finding 6). |
| 9 | windows recessed, curtains, chandeliers | partly | curtains, mullions, chandeliers yes (`f21_footlight.jpg`); glazing is cream-white at clip, not amber. |
| 10 | window glow (LIGHT) | not fixed | no gradient, no spill on paving (`f16_supper_from_east.jpg`). |
| 11 | south edge blank wall | partly | clubs 11 m with roofs, roof terrace sees over (`f14_club_roof_s.jpg`); from outside it is still 80 m of lilac wall and blank ivory backs (`a10_south_cliff.jpg`). |
| 12 | cliffs (ASSET) | partly | a 10 m dark faceted band, 8 cypresses; no crag relief, roses, lit vaults (`a10`, `a11`). |
| 13 | rotunda | fixed | `f17_rotunda.jpg`, `a8_supper_low.jpg`. |
| 14 | east side and gate | partly | pavilions and lamps yes (`a14_east_block.jpg`); no full-length carpet, hub wall face still crenellated lilac with ivy (`f20_se_garden.jpg`). |
| 15 | cypresses, roses, blossom | fixed | 36 cypresses, 47 rose bushes, 9 blossom trees; roses still read as small shrubs, not masses. |
| 16 | lamps | fixed, made things worse | about 90 standards; their globes now over-bloom (finding 2). |
| 17 | theatre names | fixed | `e04_marquee_main.jpg`, `e42_blade.jpg`, `f36_lyric_front.jpg`. |
| 18 | stage details | partly | crimson drop with sunburst, skirted spot towers (`f34`, `e14`); a plain red 4 m box stands at the stage's south side (`e17_yard.jpg`, `e18_yard_up.jpg`). |
| 19 | Crown Rail | partly | looks west along the Row now (`e29_crown_rail_w.jpg`), but straight at the back of the slab of finding 1. |
| 20 | backdrop (SYSTEM) | fixed | mist plane, far hills with lights, moon (`a10`, `e34_terrace_west.jpg`). |

## Findings (most damaging first)

1. **MODEL** The perfumery is extruded the wrong way and walls off the hub gate. `marquee_row()` passes
   `d=ROW_N - SEAM_Y - 0.4` = -11.0 to `rp.pavilion`, so its ivory body (x -34.4..-26.6, 7.8 m wide, top +16.4)
   runs SOUTH from the Row front y -33 to y -44 instead of north to the border: a windowless slab across Marquee
   Row and the gate lane (y -41.6). From the hub the arch is filled with beige (`g8_hub_side.jpg`); inside, the
   stamp stand faces a wall (`g1_gate_x27.jpg`, `g2_gate_x31.jpg`, `f02_east_inside.jpg`); from the west the Row
   ends in a 12 m blank plane (`g7_gate_air_w.jpg`, `a1_sheet.jpg` right of The Velvet Revue). Its collider has
   `d: -11.0`, so `reach()` passes and guests walk through it. Fix: `d = SEAM_Y - ROW_N - 0.4` (10.2), check the
   collider is positive, then re-shoot the gate: the first view must be the Row's marquees with the shell beyond.
2. **LIGHT** Lamp globes over-bloom. Every triple-globe standard and tall lamp renders as a white ball 1 to
   2 m across that hides the architecture behind it (`e05_row_mid_west.jpg`, `e10_grand_stair.jpg`,
   `e11_rim_stage.jpg`, `f28_encore_top.jpg`, `f30_encore_up.jpg`, `f13_club_roof_n.jpg`). The sheet's globes are
   0.3 m warm points with a small halo. Cap the halo sprite of lamp glow at about 0.6 m and lower its intensity
   to a third, tint #ffd27a; with 90 standards at 4 m pitch the present value white-outs the rim walk. Modeller's
   stopgap: halve the globe emissive in `rp.pier_lamp`.
3. **MODEL** Roofs read black. The barrel roofs of the clubs, the four Encore pavilions, the stage house and the
   theatre roofs are `roof_red` and render dark maroon-brown, the largest dark areas in `a1_sheet.jpg` and
   `a4_down.jpg`. The sheet's roofs are saturated crimson-magenta (#b0183a) with a sheen and gold ribs every
   1.5 m. Lighten `roof_red` to about #a8203c with emissive 0.15 of the same hue, and double the rib count.
4. **LIGHT** Windows are white cards with a grid. Every arcade bay clips to cream-white (`f21_footlight.jpg`,
   `f19_supper_from_west.jpg`, `e04_marquee_main.jpg`); the sheet's are deep amber with a crimson interior and
   visible chandeliers, and they light the paving. Needs the shared window treatment: amber #e08a2e at the sill
   fading to #7a2a14 at the head, exposure below clip, and a warm spill quad 3 m deep in front of each bay.
   Modeller's part (MODEL): change the back plane colour from near-white to #c8641e now.
5. **MODEL** South and west outer faces. From outside (`a10_south_cliff.jpg`, `a11_west_cliff.jpg`,
   `a15_sw_corner.jpg`) the land is an 80 m lilac masonry wall, blank ivory club backs with scalloped tops, and a
   60 x 12 m blank ivory palace face. Sheet (crop x 0..1100, y 780..1227): two storeys of glowing arched vaults,
   balustraded terraces with umbrellas, the rotunda's bowed front. Do: repeat the `arcade()` bays (3.2 m, lit)
   along the wall's outer face at z -2..+3 (24 bays south, 18 west), put windows in the club backs, and corbel
   three 8 x 5 m balconied terraces off the west face at +6, +3 and 0 with a gazebo and umbrellas each.
6. **MODEL** Blank backs facing the house. Seen from the stage, terrace and rim, the wall behind the upper bank
   is mauve with flat pale cards, and behind it the four Encore pavilions show unlit pink semicircular gable ends
   (`a13_north_skyline.jpg` right, `e15_stage_out.jpg`); the bank's two flank walls are 5 m blank ivory
   (`f26_crosswalk_upper.jpg`). Give the west gables the same bulb arch and fan crest as the east ones, recess
   and light the back-wall bays, and panel the flanks with swagged crimson drapes as the lower cheeks have.
7. **MODEL** The Witch Walk gap. Between The Lyric and The Bijou (x -69.4..-58.6) the attic screen is open
   (`lintel=False`), so Hexwood's wheel, purple tents and green neon sit dead centre of the north skyline
   (`a13_north_skyline.jpg`, `f06_row_screen_up.jpg`). The sheet has a triumphal arch there, the tallest thing on
   the Row. Close the screen over the alley from +12 to +20 with a bulb-lined arch, a fan crest 6 m wide and two
   pennant masts, on our side of the border behind Hexwood's gate.
8. **ASSET** (`asset_proscenium.py`, style "revue") Shell finish. The lobes are separate flat-faceted petals
   striped half crimson, half gold, and from behind they are stepped boxes (`f11_terrace_shell.jpg`,
   `e32_terrace_bowl.jpg`). Sheet (crop x 230..420, y 250..470): one continuous gold shell, flutes converging on
   the keystone, crimson only inside the grooves, a gold cartouche at the crown. Make gold the dominant face
   (70 %), smooth the lobes (8 segments each), close the back with a smooth quarter-dome in `roof_red`; +3k
   triangles.
9. **MODEL** The promenade between house and clubs. Sheet (crop x 300..1000, y 520..700): an S-curved terrace
   edge with a balustrade hung with crimson swags and a lamp on every pier, stepping down twice. Build: a
   straight retaining wall at y -80.5 and flat paving. Bow the wall head 3 m south between x -70 and -50, add a
   +2 intermediate landing 4 m deep, and hang `rp.curtain` swags between all piers of the rim and this rail
   (about 40).
10. **MODEL** South-east garden and Encore Walk's east side. A blank dark orange billboard panel 5 x 3 m, the
    hub's crenellated lilac wall with ivy and a black spot tower (`f20_se_garden.jpg`, `e24_se_garden.jpg`,
    `a14_east_block.jpg`). Face the wall's inner side with lit arcade bays (x -26.8, y -48..-98, 15 bays), fill
    or remove the empty billboard, lay the red carpet the full length of the Walk.
11. **MODEL** The red box. A plain 4 x 4 x 4 m `velvet_red` cube stands at the stage's south-east corner toward
    the yard (`e17_yard.jpg`, `e18_yard_up.jpg`, `f23_yard_palace.jpg`). Make it a stage-door porch: ivory, an
    arched door, a "Stage Door" marquee sign and a lamp, or remove it.
12. **MODEL** Encore pavilions are four clones. Same width, height, two bays, one barrel each
    (`a14_east_block.jpg`, `a4_down.jpg`). The sheet's east block has two long buildings with cross-gables and a
    carpet stair between them. Merge lots 1+2 and 3+4 into two pavilions 13 m wide with three vaults and a taller
    centre gable (12 m), and run a 3 m carpet stair between them up to the cross-walk.
13. **MODEL** Small dome drums and the great drum have flat window cards, some dark grey
    (`e30_terrace_n.jpg`, `f10_terrace_south.jpg`). Recess them 0.3 m, amber back plane, gold surround.
14. **MODEL** Roses and pennants. Roses are single 1 m bushes at wall feet; the sheet has pink and crimson
    masses 3 to 5 m wide spilling over every wall head and the cliff top. Add 12 clusters of 5 `bush_rose` at
    scale 1.6 hung over the south wall head, the west rail and the retaining wall; add 10 crimson pennants on
    4 m masts on the theatre crests, dome lanterns and pylons (the sheet shows about 12).
15. **ASSET** (`asset_rock.py`) Cliff band. The skirt is a uniform dark 10 m faceted strip (`a10`, `a11`).
    Wanted: 15 to 18 m, ledges at two heights carrying cypresses and rose thickets, lighter grey (#6e6878) so
    it separates from the mist, 6 lit arched vault mouths at the foot of the south face.
16. **LIGHT** Stage follow spots are still translucent lilac wedges across the proscenium
    (`e14_floor_stage.jpg`, `f25_crosswalk_stage.jpg`): use the soft beam shader the sky beams now have, ending
    in a warm pool on the deck.

## Where the build beats round 1, and where a fix hurt

Better: shell, great dome, rotunda, upper bank, Supper Row arcades, palace east faces, names, bulbs, backdrop.
Worse: the perfumery replacement (finding 1) makes the main entrance worse than round 1's off-theme house; the
90 lamps (finding 16 of round 1) now white-out eye-level views (finding 2).

## The three changes that would most improve the likeness next round

1. Fix the perfumery's depth sign (finding 1): one line, and it restores the land's main entrance.
2. Tame the lamp bloom and turn windows amber, roofs crimson (findings 2, 3, 4): the picture's colour is
   crimson and amber, the build's is white and maroon.
3. Dress the outer south and west faces and the blank backs round the house (findings 5, 6, 7).
