# The Velvet Revue: adversarial review, round 3 (final)

Target `docs/maps/codex/revue.png`. Build `build/v3/assets/glb/revue.glb` (17.4 MB, 2026-12-10 17:59; 253,803
triangles, which is 3,800 over the 250k budget), served with `tools/overlay_server.py build/v3 8876 build/websnap/web`
(material library, vertex bake and far versions all live). Screenshots:
`/tmp/claude-1005/s/946835803444/scratchpad/review-revue-r3/r3/`; contact sheets in `../cs/` (`e1..e3`, `f1..f3`,
`n`, `x`). Matching aerial (put this next to the sheet): `r3/a1_sheet.jpg` (1312 x 1227). Others: `a1b_sheet_close`,
`a2_east`, `a3_west`, `a4_down`, `a5_north`, `a6`..`a15`, `g6`..`g8`; eye level `e01`..`e42`, `f01`..`f38`, `g1`..`g5`
(the positions of rounds 1 and 2), `w1`..`w15` (outer faces, shell, Witch arch), `x1`..`x11` (club roof, terrace,
lamps), `n1`..`n10` (culling NOT forced, so neighbours are their far versions). Ignore: `w6` and `x11` (camera inside
the shell), `e34`, `f12` (against a column and a cypress), `e35` and `w1` (the browser lost its GL context: white).

`reach()`: 0 unreachable, 4,517 revue cells (round 2: 4,320). Marks 1,713 (565 SEAT, 273 BULBS, 60 GLOW, 32 LIGHT).

## Scores

| axis | r1 | r2 | r3 | why |
|---|---|---|---|---|
| silhouette and landmarks | 4 | 7 | 8 | Gold shell, three domes, rotunda, crested fronts and the Witch arch all read; roofs are crimson. Lost: two blank ashlar gables 9 m high at the south-west corner (finding 1), the tallest masonry in the sheet view. |
| terrain and verticality | 5 | 6 | 6 | Unchanged levels. West face has three corbelled terraces; south face still one vertical plane; no stepped terraces down the cliff. |
| layout fidelity | 5 | 7 | 7 | Plan matches. The house-to-clubs promenade is still a near-straight wall; the east block is two buildings and a stair now. |
| architecture and density | 4 | 6 | 7 | Gate fixed, outer arcades (24 south, 18 west), back windows, merged Encore pavilions. Upper 5 m of the south face and the theatres' side walls are blank. |
| materials and colour | 6 | 6 | 6 | Roofs and windows fixed, but the new stone turns every ivory wall into dark-jointed mauve brick in shade, gold renders orange-brown, two buildings are salmon pink. |
| light and mood | 5 | 7 | 7 | Amber windows, spill on paving, soft beams. Lamp globes are still 1.5 to 2 m white balls; marquee soffits clip to white at 5 m. |
| eye-level richness | 6 | 7 | 8 | Gate view, Row, bowl, Supper Row, yard, terrace all full. The club roof terrace now looks at a wall. |
| walkability and scale | 7 | 6 | 8 | Gate slab gone, everything reachable. Club roof view lost; 28 solids inside out. |

## The 28 inside-out solids (found by re-running the winding audit per piece; list in `../inside_out.json`)

Both groups come from `rp.slab()` (`revue_parts.py:186`), which trusts the caller's outline order.

* **15 x `revue_ivory`, 2.44 m3 each: the corbel brackets under the three west terraces**
  (`rp.corbel_terrace`, `revue_parts.py:1464`, called from `outer_walls`, `build_revue.py:909`). Five triangular
  brackets 0.4 m thick, 4.7 m out, 2.6 m deep, per terrace: x -104.7..-100; y -36.8..-43.2 at z +2.95..+5.55;
  y -58.8..-65.2 at z -0.05..+2.55; y -86.8..-93.2 at z -3.05..-0.45. Seen: dark violet-grey wedges under a
  pink-lit slab (`w4_corbel_under.jpg`, `w2_corbel_mid.jpg`).
* **13 x `gold`, 0.054 m3 each: the rays of the sunburst on the upstage drop** (`stage_house`,
  `build_revue.py:424`), x -86.42..-86.35, y -65.6..-56.4, z +3.2..+8.0. Hidden while the house curtain is shut;
  dark when it opens.

Fix once: in `rp.slab`, compute the outline's signed area and reverse `poly` when it is clockwise.

## The new shared systems, judged against the sheet

* **Material library.** Roofs: crimson at last, but `shingles` scallops (`e32_terrace_bowl.jpg`, `a8_supper_low.jpg`);
  the sheet's barrels and domes are smooth ribbed metal with a sheen. Stone: `revue_ivory` -> `ashlar` gives 0.6 m
  blocks with dark joints on every surface, piers and balusters included; lit it reads cream block, in shade
  mauve brick (`w2`, `w10_south_face.jpg`, `x1`). The sheet's stone is smooth cream with carved mouldings and
  no visible joints. Gilt: flat orange-brown, no highlight (`w2` window surrounds, `e19`). Velvet: good.
  `plaster` in the pink role: a salmon granular surface like floral carpet (`e21_inn.jpg`, `e37_witch_from_hex.jpg`).
* **Baked contact shade.** Works under eaves and in arcades (`f17_rotunda.jpg`). On the outer faces it adds to the
  violet ambient and the whole 80 m wall goes plum (`a10_south_cliff.jpg`).
* **Wall normals.** Park walls are lit from the right side. The 28 pieces above are the remainder.
* **Far versions.** With culling unforced, Hexwood, the hub and the Court hold up from the rim, terrace and
  Crown Rail (`n6`, `n7`, `n8`), and the Revue from the hub and Hexwood (`n2`, `n5`). No popping seen in ten shots.
  One defect in view: dark flat fins standing in the mist west of Hexwood (`a3_west.jpg` bottom left).
* **Theatre and garden kits.** Theatre fronts, palace, rotunda: good. Garden roses are black-green blobs with a
  few red flecks (`e24`, `w10`); cypresses good; blossom trees are 6 flat-shaded pink boulders each.

## Round 2 findings, checked

| # | finding | status | evidence |
|---|---|---|---|
| 1 | perfumery walls off the gate | fixed | `g8_hub_side.jpg`, `f01_east_gate_first.jpg`: Row and marquees through the arch. |
| 2 | lamp globes over-bloom (LIGHT) | not fixed | `w13_witch_arch.jpg`, `e08`, `f28`, `f16`, `x7_lamp_close.jpg`. |
| 3 | roofs read black | fixed (colour); pattern wrong | finding 4 below. |
| 4 | windows white cards (LIGHT) | mostly fixed | amber with crimson reveals and spill (`a8`, `e19`); lower panes still clip pale yellow (`f21`). |
| 5 | south and west outer faces | partly | arcades, back windows, 3 west terraces (`a10`, `a11`); south face above +3 blank, no south terraces. |
| 6 | blank backs facing the house | fixed | lit bays behind the upper bank, crested west gables (`a13_north_skyline.jpg`, `x8`). |
| 7 | Witch Walk gap | fixed | arch, fan crest, masts to +24.7 (`w13`); Hexwood's wheel still tops it from the bowl (`a13`), acceptable. |
| 8 | shell finish (ASSET) | fixed | gold dominant, smooth back (`w12_shell_front.jpg`, `e32`). Crimson stripes remain on each lobe. |
| 9 | promenade S-curve, swags | partly | 36 swags (`x9`); wall still reads straight from the air, no +2 landing (`a1_sheet.jpg`). |
| 10 | south-east garden, hub wall face | fixed | arcade on the wall, statue (`f20_se_garden.jpg`, `x10`); spot tower still black lattice. |
| 11 | red box | fixed | Stage Door porch (`e17_yard.jpg`). |
| 12 | Encore clones | fixed | two pavilions, stair between (`a14_east_block.jpg`). |
| 13 | drum window cards | partly | great drum fixed; the small kiosk drum is flat facets with one dark card (`x6_small_drum.jpg`, `f10`). |
| 14 | roses and pennants | partly | 12 clusters, 10 pennants; roses are dark (see kits). |
| 15 | cliff band (ASSET) | partly | 16 to 18 m, six lit vault mouths (`w10`); still dark plum, no planted ledges. |
| 16 | stage follow spots (LIGHT) | fixed | no wedges across the proscenium (`f25`, `w12`). |

Round 1 findings: 1, 2, 3, 7, 8, 13, 15, 17, 20 fixed in round 2 and still fixed. Now also fixed: 4 (beams),
5 (north skyline), 9 and 10 (windows, bar the clipped lower panes), 14 (gate, Encore Walk), 19 (Crown Rail looks
down the Row, `f32`). Partly: 6 (palace: still no +7 south end), 11 (south edge: see finding 1 and 6), 12 (cliffs),
16 (lamps exist, bloom wrong), 18 (stage: spot-tower lattice still black, `e24`, `f20`).

## Findings (most damaging first)

1. **MODEL** The park wall climbs onto the club roof. `outer_walls()` calls `nk.wall(..., 9.0, WALL)` with no
   `z=`, so the wall follows `nk.ground()`, which is now +9.2 on the Stage Door Supper roof: from x -100 to -80
   (south) and y -100 to -80 (west) the wall head is at +18, with sloped wedges down to +9 either side and the
   tower in the middle (`a15_sw_corner.jpg`, `a10_south_cliff.jpg` left, `a1_sheet.jpg` bottom left). From the roof
   terrace the south and west views are 9 m of blank ashlar (`x1_club_roof_south.jpg`, `x2`, `x3_club_roof_wide.jpg`);
   round 2 saw over it. Pass `z=SUP` (0.0) to both 9 m `nk.wall` calls and put `rp.balustrade` on the roof's two
   outer edges.
2. **LIGHT** Lamp halos. Each triple-globe standard is a white ball 1.5 to 2 m across that erases the front
   behind it (`w13_witch_arch.jpg`: four of them cover the Lyric's and Bijou's marquees; `e08`, `f28`, `f16`). The
   globes themselves are 4-sided white kites (`x7_lamp_close.jpg`, `f25` foreground). Sheet: 0.3 m warm points.
   Halo sprite for names with `lamp`: cap at 0.6 m, intensity one third, tint #ffd27a.
3. **SYSTEM** Revue stone. `ashlar` in the revue palette needs a smooth variant: joint darkness at most 10 %,
   no chipped arrises, and the bake's violet tint capped so shaded ivory stays warm (#cdb8a8, not plum). Without
   it the outer faces and every shaded wall read as mauve brick (`w2_corbel_mid.jpg`, `w10_south_face.jpg`, `e19`).
4. **MODEL** Roof family. `rp.ROOF` maps to `shingles`. Use `nkmat.get("metalroof", land="revue",
   variant="crimson", scale=0.45)` for the club barrels, Encore pavilions, theatre roofs, stage house back, the
   three domes and the rotunda dome; keep the gold ribs (`a8_supper_low.jpg`, `e32_terrace_bowl.jpg`).
5. **MODEL** The 28 inside-out solids above: fix `rp.slab`.
6. **MODEL** South face above the arcade. From z +3.6 to +9 the wall is blank for 60 of 80 m with 16 small
   windows (`a10`, `w10`). Sheet (crop x 180..1000, y 700..1000): two storeys of bays and balustraded terraces
   with umbrellas. Add a second row of `rp.window_bay` (1.6 x 2.2 m, curtains) over every one of the 24 bays at
   z +5, and three `rp.corbel_terrace` at x -90, -70, -44, z +3.4, facing SOUTH.
7. **MODEL** Pink buildings. The Lyric (`colour="pink"`), The Footlight (`colour="pink"`) and the side walls of the
   Witch Walk render salmon granular plaster (`e21_inn.jpg`, `e37`, `f04`, `w13`). The sheet has none: set both to
   ivory with crimson lacquer panels, as The Velvet Revue front has.
8. **LIGHT** Exposure at the marquees. Under and in front of each marquee the frame clips to cream-white:
   fascia, soffit and doors lose all detail (`e04_marquee_main.jpg`, `e41`, `f37`). Halve the `LIGHT` marks at
   (-43, -36.5), (-55, -36), (-74.6, -36) or the soffit emissive.
9. **ASSET** (`asset_garden.py`, rose) Rose masses are near-black low-poly lumps with about 10 % red flecks
   (`e24_se_garden.jpg`, `w10` wall head, `f05`). Sheet (crop x 120..560, y 820..1100): pink and crimson
   masses 3 to 5 m wide. Wanted: blossom on 50 % of the surface, pink #e0558c and crimson #c0203c mixed, leaf
   #2f5a36 not #10201a, a trailing variant 2 m long for wall heads; same triangle budget.
10. **SYSTEM** Gilt. `gilt` renders flat orange-brown on window surrounds, cornices and string courses
    (`w2`, `e19`, `f21`). It needs a bright specular lobe or a fake environment so it reads gold beside bulbs.
11. **ASSET** (`asset_rock.py`) Cliff. Lighter (#6e6878), two planted ledges at -5 and -11 carrying 10 cypresses
    and rose thickets along the 80 m south face (`w10`, `a10`). The six vault mouths are good.
12. **MODEL** Promenade. Bow the retaining wall head 3 m south between x -70 and -50 so it reads as an S from
    the air, with a +2 landing 4 m deep (round 2 finding 9; `a1_sheet.jpg`, sheet crop x 300..1000, y 520..700).
13. **MODEL** Spot towers: the two lattice towers are still black with black heads (`e24`, `f20_se_garden.jpg`,
    `a7_row_low.jpg`). Material `gold` for the lattice, `revue_lacquer` for the head.
14. **MODEL** The pink nooks (Crown Rail, Second Bow) are candy pink drapes and a pink floor disc
    (`e28_crown_rail.jpg`, `e33_second_bow.jpg`, `a9_palace.jpg`). Use `velvet_red` drapes with gold fringe.
15. **MODEL** Small kiosk drum at (-95.6, -75.6): flat facets, one dark card (`x6_small_drum.jpg`). Recess 0.3 m,
    amber back plane, gold surround, as the great drum has.
16. **MODEL** Blank block by the stamp stand: a 3 x 3 m plain ashlar pier under the Crown Rail at about
    (-34, -44) is the second thing seen inside the gate (`f02_east_inside.jpg`, `f03`, `g3`). Give it a poster
    frame and a bulb arch, or an arched lit niche.
17. **MODEL** Theatre side and rear walls are plain (`a5_north.jpg`, `a2_east.jpg`). Pilasters every 3.4 m and a
    gold cornice on the three theatres' side walls.
18. **MODEL** Budget: 253,803 triangles. Findings 6 and 17 add about 6k; take them from the 565 seats' backs
    (one quad each) or the tier bulbs.

## Ten changes for the last pass, in priority order

1. **MODEL** `outer_walls()`: add `z=0.0` to both `nk.wall(..., 9.0, WALL, ...)` calls; balustrade the club
   roof's south and west edges (y -99.6 and x -99.6, z +9.2). Removes the two 9 m gables and restores the view.
2. **LIGHT** Lamp halo: sprite at most 0.6 m, one third intensity, #ffd27a, for every `revue_lamp` globe.
   Stopgap in `rp.pier_lamp`: halve the globe emissive and make the globe 8-sided.
3. **MODEL** Roofs: `rp.ROOF = nkmat.get("metalroof", land="revue", variant="crimson", scale=0.45)` everywhere
   `rp.ROOF` and `roof_red` are used (the fold at `build_revue.py:1265` already funnels them).
4. **SYSTEM** A smooth revue stone: `ashlar_revue` joints at most 10 % darker, no chips, shade toward #cdb8a8.
   If it does not land, MODEL: use `plaster_revue_light` above a 1.2 m `ashlar` plinth on all building walls.
5. **MODEL** `rp.slab`: reverse clockwise outlines. Fixes the 15 corbel brackets and 13 sunburst rays.
6. **MODEL** South outer face: 24 more `rp.window_bay` at z +5 and three `rp.corbel_terrace(x, WALL_Y - 0.4, 3.4,
   SOUTH)` at x -90, -70, -44.
7. **MODEL** The Lyric and The Footlight: `colour="ivory"`; Witch Walk side walls `revue_ivory` with
   `revue_lacquer` panels.
8. **LIGHT** Halve the three marquee `LIGHT` marks at (-43, -36.5, 8), (-55, -36, 8), (-74.6, -36, 8) so
   fascias stop clipping.
9. **ASSET** `asset_garden` rose in the revue palette: 50 % blossom cover, pink and crimson, lighter leaf, a
   2 m trailing form; then re-run the 12 clusters and 39 bushes.
10. **MODEL** Small fixes in one sweep: gild the two spot towers; `velvet_red` for the two pink nooks; recess the
    kiosk drum windows at (-95.6, -75.6); poster and bulb arch on the pier at (-34, -44).
