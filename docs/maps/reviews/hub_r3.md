# The Promise (hub): adversarial review, round 3 (final)

Target: `docs/maps/codex/hub.png` (and the first view of `docs/maps/codex/park.png`). Build reviewed:
`build/v3/assets/glb/hub.glb` of 2026-12-10 17:58 (192,096 triangles in 74 meshes, 71 material names, 13 LanternTown
houses, 196 props, 36 lights), served with `tools/overlay_server.py build/v3 8871 build/websnap/web`.
Screenshots (mine): `/tmp/claude-1005/s/946835803444/scratchpad/review-hub-r3/r3/`.
Matching aerial to put beside the sheet: `/tmp/claude-1005/s/946835803444/scratchpad/review-hub-r3/r3/a0_sheet_match.jpg`
(portrait 760 x 1400, the land filling the frame; sheet, this and a wider one side by side:
`/tmp/claude-1005/s/946835803444/scratchpad/review-hub-r3/side2.jpg`). Whole-park portrait as in round 2:
`r3/a1_sheet_portrait.jpg`. Other aerials: `a1_sheet.jpg`, `a2_east.jpg`, `a3_west.jpg`, `a4_down.jpg`,
`a5_north_half.jpg`, `a6_south_half.jpg`, `a7_canal_close.jpg`, `a8_nw_corner.jpg`, `a9_gate_out.jpg`,
`a10_gate_out_eye.jpg`, `a11_quad_w.jpg`, `a12_axis_tele.jpg`, `a13_revue_gate_above.jpg`, `a14_ck_above.jpg`,
`a15_backrow_e.jpg`, `a17_plaza_ring.jpg`, `a18_revue_gate_behind.jpg`, `a19_bridge_side.jpg`, `a20_sideyard_w.jpg`,
`a21_gate_caps.jpg`. Eye level: `e01_spawn.jpg` to `e21_spawn_third.jpg` (63 shots, round 2's positions) and
`x01` to `x17` (close-ups and views out of the land). Aerials are forced (`vis.force('all')`); every `e` and `x`
shot is under automatic culling, as a guest gets it; `*_full.jpg` is the same view forced, `*_nobake.jpg` the same
view with `?matbake=0`. The standard guest views of `check_park.mjs`: `r3/check/`, numbers in
`/tmp/claude-1005/s/946835803444/scratchpad/review-hub-r3/check.txt`.
`__nk.world.reach()`: 0 unreachable marks, 5,843 walkable hub cells; 0 console errors.
`__nk.materials.unknown`: `shanty_doorway_dim`, `shanty_doorway_warm` (the Lagoon's, not the hub's).

Verdict in one sentence: round 2's list was worked through and the land is now a dressed, walkable, gold-lit town
with a real canal end, but beside the sheet it is the wrong colour of gold everywhere at once: every wall the hub
built reads as orange brick where the sheet has pale grey-cream stone, the ground is blown out to cream where the
sheet has dark amber setts with pools of light, the roofs are scarlet and royal blue where the sheet has brown
terracotta and grey-violet slate, and the flanks of the Row are still open paved courts where the sheet has
stepped lanes packed with roofs and trees.

## Scores

| aspect | r1 | r2 | r3 | why |
|---|---|---|---|---|
| silhouette and landmarks | 5 | 7 | 8 | Three-arch bridge, finished clock tower, grand stair, gatehouse, castle on the axis. Still: gate towers carry 6.6 m blue cones that are the biggest objects in the land from the sheet's viewpoint; the five land gates are plain crenellated curtain walls. |
| terrain and verticality | 5 | 7 | 7 | Unchanged. The Row's flanks are flat two-level terraces, not the sheet's stepped lanes. |
| layout fidelity | 6 | 7 | 7 | Water 9.2 m (was 7.8); the sheet's is about 12 m and runs the land's full width. Flank strips are courts, not streets. |
| architecture and density | 4 | 5 | 6 | Own houses now have reveals, frames, doors, stone ground storeys, jetties, turrets. From the air the Row still reads as 4 to 5 large roofs a side, and most own gables and side walls are blank. |
| materials and colour | 5 | 5 | 6 | The material library is on every surface and holds up at 2 m. It is also what now makes the land orange: brick-proportioned honey ashlar, 0.3 m crazy-paving for cobble, blotched plaster, self-lit scarlet roofs. |
| light and mood | 5 | 7 | 7 | Warm and festive. Windows blow out to white, paving blows out to cream, there is no violet shadow anywhere between the lamps, and the baked contact shade changes nothing you can see. |
| eye-level richness | 6 | 6 | 8 | Row, Cross Keys, plaza, quay, bridge, stair, bank and gardens are all dressed. Left: blank gables, shard-like wisteria and climbers, popcorn blossom trees. |
| walkability and scale | 6 | 7 | 8 | Everything reachable, the quay is clear, stairs climb. A dark slot runs across the portal's threshold; my teleports at two places produced single frames of 5.1 and 7.8 million triangles. |

## The first view (`e01_spawn.jpg`, `e21_spawn_third.jpg`, `x15_gate_tele.jpg`, `e03_row_70.jpg`, `x11_upper_row_castle.jpg`, `check/hub_gate.jpg`)

The best it has been: a compass rose under the feet, a tower house each side, turrets, garlands only on the lower
Row, the castle visible down to its terraces. Against `park.png`:
1. The castle is still about 100 px wide in a 1280 px frame (8 %), the same as round 2. Clearing the garlands
   exposed its foot; nothing made it bigger. In `park.png` it fills the top third. This is the Court's and the
   camera's to fix, not the hub's (finding 17).
2. From 15 m up the Row the paving loses its pattern and becomes a flat peach ramp to the fountain
   (`x15_gate_tele.jpg`, `e01_spawn.jpg` centre). The sheet's Row is dark amber sett with a paler centre lane and a
   lamp pool every few metres.
3. Four pairs of stanchions and ropes still fence the foreground left and right of the rose.
4. Both edges are 6 m of crenellated orange wall behind a kiosk (`e02b_court_west.jpg`, `x17_spawn_east.jpg`).

## Status of round 2's findings

| # | finding | status | evidence |
|---|---|---|---|
| 1 | Own houses are cardboard | mostly fixed | Reveals, frames, mullions, doors with steps and lamps, rusticated ground storeys, flower boxes (`e05e_ck_back_nw.jpg`, `e05f_ck_back_ne.jpg`, `x02_own_gable.jpg`). Left: blank gables and side walls, and the two Row-mouth corner houses (finding 5). |
| 2 | Smooth orange plaster on every wall | fixed, and replaced by a new fault | All of it is coursed ashlar now and arches are round. It reads as orange brick (finding 1). |
| 3 | Draw calls 1,050 to 1,300 | fixed | 74 meshes. `check_park`: gate 1,355k / 561, centre 1,182k / 498, top 1,428k / 512, aerial 894k / 411 (budget 1,500k / 900). |
| 4 | Castle's foot buried in garland glare | fixed | `e01_spawn.jpg`, `x11_upper_row_castle.jpg`. |
| 5 | Water 7.8 m | partly | 9.2 m, 12.2 m in the end basins (`a7_canal_close.jpg`, `e15_quay_e.jpg`). Sheet about 12 m throughout (finding 14). |
| 6 | Blank mustard arrival paving | fixed | Flag lane, cobble sides, bands, compass rose (`e01_spawn.jpg`). Stanchions not reduced. |
| 7 | Revue gate looks bricked up | fixed | The Revue's street shows through it (`e20_revue_gate_in.jpg`, `e05b_crosskeys_w.jpg`). |
| 8 | Row rhythm and turrets | partly | Turrets at the alley mouths and the gate, jetties (`e01_spawn.jpg`, `e03_row_70.jpg`). From the air still 4 to 5 broad roofs a side (`a0_sheet_match.jpg`, `a14_ck_above.jpg`); finding 3. |
| 9 | Bare white plinths | fixed | Ashlar perrons with steps, rails and urns (`e03_row_70.jpg`, `e04_row_alley_w.jpg`). |
| 10 | Gold half-discs above the bank | fixed | Niche crowns sit under the coping (`e12_terrace_n.jpg`, `e14d_stair_foot.jpg`). |
| 11 | Bridge: one arch, black portholes | fixed | Centre arch and two lit side arches over the quay and ledge, lantern piers (`e15d_quay_bridge.jpg`, `a19_bridge_side.jpg`, `x12_quay_under_bridge.jpg`). |
| 12 | Bank and canal ends bare | mostly fixed | Benches, lamps, wisteria along the coping, blind bays and water gates at the ends (`e15c_quay_w_end.jpg`, `e17b_bank_e.jpg`). The bank is still mostly open paving with two cypresses a side. |
| 13 | Clock tower shaft blank | fixed | String courses, quoins, two-light windows, banner, a house at its foot (`e08_clock.jpg`, `x14_clock_base.jpg`). |
| 14 | Quay blocked by the date booth | fixed | Quay clear end to end (`e15_quay_e.jpg`); booth moved to the bank's west nook (`e17_bank_w.jpg`). |
| 15 | Carpet | partly | Plain with a thin gold edge, no wave (`e05_crosskeys_n.jpg`, `a14_ck_above.jpg`). It renders bright scarlet; the sheet's is deep magenta with a patterned gold border. |
| 16 | Gardens end at blank walls, one light each | partly | Houses face the terraces; statues, parterres, pergolas, lamps added (`e19_hush.jpg`, `e19b_lantern.jpg`, `a20_sideyard_w.jpg`). Walls beside the booths are still blank blotched plaster (`e19c_hush_upper.jpg`). |
| 17 | Forecourt outside the gate | mostly fixed | Flag lane on cobble, cypresses, wall-foot lamps, wisteria (`a9_gate_out.jpg`). The two rocks are smooth domes and a dark slot crosses the threshold (finding 9). |
| 18 | LIGHT waterfalls are white static | partly | Now a teal sheet with foam at the foot (`x13_quay_fall_w.jpg`, `e15b_quay_fall.jpg`). Still a hard rectangle; finding 13. |
| 19 | LIGHT half the windows dark | partly | Nearly all lit. Most of them are now white, not amber (finding 6). |
| 20 | SYSTEM cobble; far versions | (a) partly, (b) fixed | (a) Warm and no longer a mirror, but the stones are still about 0.3 m (finding 7). (b) Far versions are current and drawn: see "The shared systems". |

Round 2's "where a fix made things worse" list: all four reversed (water wider, draw calls halved, arrival paved,
plinths faced).

## Status of round 1's findings

| # | finding | status now |
|---|---|---|
| 1 | House count and continuity | partly: roofs continuous, fronts still broad (finding 3) |
| 2 | Lawns | fixed |
| 3 | Grand stair | fixed |
| 4 | Canal and north bank | mostly fixed: two-tier lit arcade, ledge, 9 m bank; water 9.2 m of about 12 |
| 5 | Gatehouse a block | fixed (proportion and doors: finding 9) |
| 6 | Dark keep on the axis | fixed |
| 7 | ASSET gilded gate front | fixed (`asset_gate`) |
| 8 | Clock tower | fixed |
| 9 | LIGHT violet cast | fixed, overshot into orange (findings 1, 2) |
| 10 | LIGHT window glow and bloom | partly: lit, bloom on lamps; windows white (finding 6) |
| 11 | Fountain and plaza colour | partly: fountain gold-white; the disc reads polished pink-lilac at eye level (`e07_promise_in.jpg`), finding 2 |
| 12 | Row fronts | mostly fixed: wisteria, banners, perrons; three or four awnings where the sheet has one on nearly every shop |
| 13 | Narrow the Row | fixed |
| 14 | North bank clogged | fixed |
| 15 | Waterfalls | partly (finding 13) |
| 16 | Canal corners | fixed |
| 17 | Raised gardens | partly: two levels and dressing; still courts, not stepped lanes (finding 4) |
| 18 | Quay stairwells | fixed |
| 19 | Overlapping houses | fixed |
| 20 | Small set pieces | mostly fixed: bridge, boats, smoke, arrival; carpet colour left |

## The shared systems that landed since round 2

* **Material library.** It works as built: courses are in metres, nothing stretches, a wall holds up from 2 m
  (`e14_bridge_n.jpg` is a wall filling the frame and it is convincing stone). It fails next to the sheet in five
  specific ways, all in finding 7: the hub's ashlar is honey-orange with dark bevelled joints at 0.6 x 0.3 m, so
  gatehouse, rim, canal and gates read as brick; `cobble` draws irregular polygons about 0.3 m across, not 0.13 m
  setts (`x01_cobble_down.jpg`); `plaster` scatters rust-coloured "brick showing through" patches over whole
  gables up to the ridge (`a14_ck_above.jpg`, `a15_backrow_e.jpg`, `e19c_hush_upper.jpg`); `rooftile` and `slate`
  glow scarlet and royal blue from above (`a0_sheet_match.jpg`); `flagstone` loses its joints beyond about 20 m.
* **Baked contact shading.** I shot four views with and without it (`x02_own_gable.jpg` / `_nobake`,
  `e05e_ck_back_nw.jpg` / `_nobake`, `e03_row_70.jpg` / `_nobake`, `e15_quay_e.jpg` / `_nobake`). I cannot tell the
  pairs apart except for a slightly darker quay wall. Under jetties, under eaves, in alley mouths, at house feet
  and inside arcade bays the hub is as bright as its open walls. The sheet's depth is exactly that: violet-brown
  under every eave and in every lane. Finding 10.
* **Wall normals.** No streaked, inverted or faceted wall in about 120 shots; round towers and arch soffits shade
  smoothly. Nothing to report.
* **Far versions.** From the hub the neighbours are drawn as shells of 12 to 13 thousand triangles each (gate
  view: all five; centre: three), and from the bank the Court and the Circuit come in near. Side by side with
  the forced views (`x10_plaza_n_far.jpg` / `_full`, `e08b_promise_west.jpg` / `_full`, `x07_belv_east_far.jpg` /
  `_full`, `x08_rose_west_far.jpg` / `_full`, `x16_ck_lagoon.jpg` / `_full`, `x17_spawn_east.jpg` / `_full`) the
  skyline is the same: wheel, coaster, tents, Revue domes. Two faults: the Court's gold dome behind the Court gate
  is a flat cream disc in the shell and a ribbed dome in the full land (`x10_plaza_n_far.jpg` against `_full`,
  right of the fountain statue); and two teleports gave single frames of 5,130k / 1,674 (`e17_bank_w`, bank at
  (-6, 35) looking west) and 7,765k / 2,454 (`x15_gate_tele`, (0, -88) looking north), the second visibly
  rendered at reduced resolution (log: `review-hub-r3/log_b.txt`). Each is one frame read 2.5 s after a teleport
  and I did not re-test them; every other frame was 0.8 to 1.5 million. My guess, unproven: a tier swap drawing
  two versions of a land at once. Finding 18.
* **Garden kit.** Knights and angels on the arrival plinths and the garden statues are right in scale and read
  as statues (`x03_knight.jpg`, `e02_gate_back.jpg`, `a20_sideyard_w.jpg`). The planting does not: blossom trees
  are two or three pink speckled boulders on a stick (`e19_hush.jpg`, `e19b_lantern.jpg`), topiary balls are
  twelve-sided solids with a pixel-noise skin (`x04_garden_statue_w.jpg`), the rose climber's leaves are flat
  green and red quads about 0.5 m across (`x08_rose_west_far.jpg`), cypresses are flat dark blades
  (`a9_gate_out.jpg`). Finding 8.
* **Gates.** The main gatehouse from `asset_gate` is the land's best object (`a9_gate_out.jpg`,
  `a10_gate_out_eye.jpg`). The five land gates are a round arch in a crenellated wall with a dark sign
  (`e10_hex_alley.jpg`, `e11b_circ_gate.jpg`, `e20c_revue_gate.jpg`, `e20d_lagoon_gate.jpg`); the sheet draws each
  side gate as a gilded, glowing arched frontispiece. Finding 12.
* **Pirate-port kit.** Not used in the hub; nothing to judge here.

## Findings, most damaging first

1. **MODEL (with SYSTEM 7c). Every hub-built wall reads as orange brick.** Gatehouse and its towers, rim wall,
   canal walls, arcade, bridge, the five land gates, clock tower, garden walls (`a9_gate_out.jpg`,
   `e02_gate_back.jpg`, `e12_terrace_n.jpg`, `e15_quay_e.jpg`, `e10_hex_alley.jpg`, `a8_nw_corner.jpg`). Sheet: pale
   grey-cream stone, large blocks, joints barely drawn, gold only on trim. Cause: `wall="stone_castle"` maps to
   the hub's honey ashlar (`#c9a878`) at the 0.6 x 0.3 m default, and `gate_stone="#c9a878"`. Do: set
   `wall = nkmat.get("ashlar", land="hub", variant="light", scale=0.9, wear=0.15)` for gatehouse, rim, canal,
   arcade, bridge, land gates and tower; `gate_stone="#ddd2bd"`; keep the default ashlar only for house ground
   storeys and perrons so houses and town walls differ.

2. **MODEL (with LIGHT 6b). The ground is a blown-out cream sheet.** From the sheet's viewpoint the Row, Cross
   Keys, the plaza, the quay, the bank and both gardens are one pale cream surface with no pattern
   (`a0_sheet_match.jpg`, `a6_south_half.jpg`); at eye level the plaza disc is polished pink-lilac marble
   (`e07_promise_in.jpg`, `e08e_fountain.jpg`) and the Row beyond 20 m is flat peach (`x15_gate_tele.jpg`). Sheet:
   dark amber-brown setts everywhere, a slightly paler centre lane on the Row, pale-gold bands only in the plaza
   rings, lamp pools 4 to 5 m across with darker ground between. Do: `street` to the cobble family's `dark` role
   on the Row, alleys, Cross Keys and both gardens; `paving` to `flagstone_dark` on quay, bank and forecourt;
   rebuild the plaza disc as `cobble` (default role) with three 0.8 m `flagstone_light` rings at r 7, 11.5 and
   16; keep `marble` only for the arrival compass rose, balustrades and the fountain.

3. **MODEL. The roofscape is 10 big scarlet and blue slabs a side, not the sheet's 35 small brown and slate
   roofs.** `a0_sheet_match.jpg`, `a14_ck_above.jpg`, `a4_down.jpg`: plain gables 7 to 10 m long, no dormers on own
   houses, two colours at full saturation. Sheet: terracotta brown and grey-violet slate in roughly equal
   number, a dormer or cross-gable on almost every roof, a slate cone every second house, chimneys with smoke.
   Do: `roofs=(rooftile terracotta, rooftile terracotta, slate violet, slate grey, rooftile terracotta)` via
   `nkmat.get`; `back_w=(3.8, 5.6)` so the back rows split into more, smaller roofs; `dormer=True` on every own
   house with one dormer per 3 m of eaves; a 1.2 m cross-gable on every own roof longer than 7 m; eight more
   `hp.turret` cones (r 1.05, cone 3.4, slate): one on each of the four Cross Keys corner houses, one on each of
   the two Row-mouth corner houses and one on each of the two `alley_n` houses north of the plaza.

4. **MODEL. The Row's flanks are open paved courts.** Each garden is an 8.4 m deep terrace (|x| 16.8 to 25.2)
   on two levels (lower y -81 to -67.5, upper y -67.5 to -54) carrying parasol tables, a parterre, a pergola and
   one house at its north end (`a0_sheet_match.jpg` left and right of the lower Row, `a20_sideyard_w.jpg`,
   `x05_garden_e_overall.jpg`). From the sheet's viewpoint these are the two bright empty rectangles beside the
   Row. The sheet's same strips are the densest part of the picture: roofs, flights of steps, cypresses, wisteria
   trees. Do, each side: three more own houses (`detail=2`, 4.4 m along the terrace, 4.4 m deep, two storeys,
   `sides=(True, True)`, dormer, chimney) standing on the terrace's INNER edge (|x| 16.8 to 21.2, backs to the
   Row houses, doors toward the rim) at y -78 and -72 on the lower level and y -62 on the upper; that leaves the
   4 m by the rim for the existing flight and the walk. Move parterre, statue and pergola to the rim side, cut
   the parasol tables to two per garden, and plant five `cypress` (h 6) against the rim wall and three `blossom`
   (h 5.6) between the new houses.

5. **MODEL. Blank gables and the two Row-mouth corner houses.** Own houses show a finished street front and
   then a blank blotched wall on every other face a guest sees: the four Cross Keys corner houses toward the
   Row (`e05_crosskeys_n.jpg` right, `e05b_crosskeys_w.jpg` left, `e05c_crosskeys_e.jpg`), the alley arch walls on
   the Row (`x09_row_side_e.jpg`, `e04c_row_front_w.jpg`), the garden houses (`e19c_hush_upper.jpg`), the
   north-east plaza house (`e14b_bridge_e.jpg`, `a17_plaza_ring.jpg`). The ring houses at 243 and 297 degrees
   (`("own", 6.0, 4.4)`), which frame the fountain from the Row, are a narrow yellow box with two windows under a
   flat blue cap (`e07b_mouth_w.jpg`) and a plain brown one (`e07c_mouth_e.jpg`). Do: `sides=(True, True)` with two
   windows per storey on every own wall that faces a street, alley or terrace; `halftimber` above the first
   floor on those gables; `plaster__w0` (wear 0) on all own houses until 7a lands; replace the two ring corner
   houses with a `detail=2` front that has a shop window, an awning, a jetty and a corner turret toward the Row.

6. **LIGHT. Windows are white and the paving is overexposed.** (a) Catalogue and own windows burn out to pure
   white with the mullions lost (`e04_row_alley_w.jpg`, `e05f_ck_back_ne.jpg`, `e07c_mouth_e.jpg`,
   `x02_own_gable.jpg`); only the few leaded half-timber windows are amber (`e05e_ck_back_nw.jpg`). Sheet: every
   window deep amber-gold with its glazing bars visible. Needed: window emissive tinted `#ffb347` and capped so
   it tone-maps to amber, in the hub. (b) Lamp light on pale paving saturates the tone curve from the plaza to
   the gate (`a0_sheet_match.jpg`, `a6_south_half.jpg`, `e12_terrace_n.jpg`). Needed: either 40 % less lamp
   intensity on up-facing surfaces or a lower shoulder, so the ground between lamps falls to mid-tone.

7. **SYSTEM. Five faults in the material library that the hub cannot fix by naming.** (a) `plaster`: brick
   patches belong within 1.2 m of the foot and under 5 % of a wall; they now cover gables to the ridge. (b)
   `cobble`: make it rectangular setts 0.13 x 0.2 m in rows or fans; it draws 0.3 m irregular polygons
   (`x01_cobble_down.jpg`, `e03_row_70.jpg`). (c) Hub ashlar: move the palette from `#c9a878` toward `#d9cfbd` and
   halve the joint and bevel contrast. (d) Roofs: remove the self light and cut `rooftile` and `slate` saturation
   by about a third; a roof must be darker than the wall under it. (e) `flagstone`: joints vanish past about 20 m.

8. **ASSET. Wisteria, and the planting kit's leaf scale.** `vine_hang` is a string of flat violet diamonds
   about 0.25 m across (`e07c_mouth_e.jpg` top right, `x12_quay_under_bridge.jpg`, `e14d_stair_foot.jpg`). The sheet
   has at least twenty soft cascades 2 to 3 m long on the Row's eaves and turrets, the gatehouse wall, the canal
   coping and the bridge: it is the land's second colour. Needed in `asset_garden`: `wisteria(width 1.5 to 4,
   drop 1.5 to 3, racemes 8 to 20, seed, lod)`: tapering racemes of overlapping 0.08 m florets in three violets
   with a leafy head, about 400 triangles at lod 0; it replaces every `vine_hang` in the hub (about 30). Sheet
   crop: x 200 to 330, y 640 to 760 and x 640 to 710, y 700 to 780. In the same kit: blossom canopies from six
   to eight overlapping clumps instead of two or three boulders, topiary without the pixel-noise skin, and the
   rose climber's leaf quads at 0.12 m, not 0.5 m.

9. **MODEL. Gatehouse: towers too fat, side doors blank, a slot at the threshold, smooth rocks.** (a) The
   towers are r 3.3 (`hp.gate_main(tower_r=3.3)`) with cones that oversail them; from the sheet's viewpoint the two blue cones are the largest
   things in the land (`a0_sheet_match.jpg`, `a21_gate_caps.jpg`). Sheet: slim towers about 4.5 m across with
   close-fitting slate cones no higher than the gable's finial. `tower_r=2.4`, cone 5.5 m, slate grey.
   (b) The two side doors are featureless white-glowing slabs (`a10_gate_out_eye.jpg`, `e02_gate_back.jpg`); the
   sheet's are glazed gold doors. Add a 3 x 5 gold mullion grid 0.06 m proud and use amber glow at half the
   strength. (c) A dark band about 0.5 m deep runs across the full portal at the foot of the outer face, y about
   -103.5 (`a9_gate_out.jpg`, `a10_gate_out_eye.jpg`, `a21_gate_caps.jpg`); bridge it with a `flagstone` sill.
   (d) The two outcrops at (+-17, about -110) are smooth pink domes with a pebble skin: `hp.outcrop` calls
   `asset_rock.outcrop(..., lod=1)` at width 11, height 4.5. Call it at `lod=0` with strata and facets on, as
   three crags a side (height 6, 4.5 and 3 at |x| 15, 20 and 25) in grey-violet, the sheet's foreground rock.

10. **SYSTEM. The baked contact shade is invisible in the hub.** See the four A/B pairs above. Needed: occlusion
    strong enough that the soffit of a 0.5 m jetty, the top 0.6 m of wall under an eave, the inside of a 3 m
    alley mouth and the first 0.3 m of wall above the ground are visibly darker and more violet than the open
    wall beside them; and the bake must see LanternTown houses as occluders for the hub's ground (the Row's
    cobble is as bright at a house foot as in mid-street, `e03_row_70.jpg`).

11. **MODEL. Awnings and cafe life are thin.** Three or four awnings on the Row (`e04_row_alley_w.jpg`,
    `x02_own_gable.jpg`); none round the plaza except two (`e08b_promise_west.jpg`). Sheet: a red or cream striped
    awning over nearly every ground-floor opening on the Row and cafe tables with parasols on the plaza's north
    side. Do: `hp.awning` (3 m, `canvas` red and cream alternating) over every own shopfront and every LanternTown
    shop window on the Row (about 12) and the ring (6); two groups of three parasol tables at (+-9, 14.5),
    between the disc's edge and the quay wall, clear of the parade ring.

12. **MODEL. Land gates are plain curtain walls.** `e10_hex_alley.jpg`, `e11b_circ_gate.jpg`, `e20c_revue_gate.jpg`,
    `e20d_lagoon_gate.jpg`. Sheet: each side gate is a gilded arched frame with a glowing gold field and a small
    pediment, flanked by lamps. Do, with `asset_gate`'s own options on the hub face of all four side gates:
    `tracery=True`, `crest=True`, a three-order gilt archivolt, a 1.2 m gable over the arch, and the sign moved
    into the tympanum so it stops covering the crenels.

13. **LIGHT. Waterfalls are a flat teal slab.** `x13_quay_fall_w.jpg`, `e15b_quay_fall.jpg`, `e15e_ledge.jpg`: a
    rectangle with a ruled top edge, the ashlar behind showing through as if the water were tinted glass, no
    light on the niche. Sheet: white-blue streaked falls, brightest thing on the north wall, lighting their bays.
    Needed: vertical streaks scrolling down, a soft feathered lip, opacity high enough to hide the courses, and
    a pale turquoise light in each niche.

14. **MODEL. Canal still narrower than drawn.** 9.2 m of water between a 3.0 m quay and a 1.4 m ledge. Sheet:
    about 12 m, the broadest feature of the north end. Do: `quay_w=2.2` (water 10.0 m), and extend the 12.2 m
    end basins inward from |x| 23.6 to |x| 14 by ending the quay at the bridge's side arches.

15. **MODEL. Carpet and stanchions.** Carpet at Cross Keys is bright scarlet `velvet_red`; use `velvet_purple`
    darkened toward magenta (`__cA0204E`) with a 0.4 m `gilt` border and a second 0.1 m inner line
    (`a14_ck_above.jpg`). Cut the arrival's four stanchion pairs to two (`e01_spawn.jpg`).

16. **MODEL. North bank planting.** `e17b_bank_e.jpg`, `e16_court_gate_in.jpg`: two cypresses a side on 9 m of
    paving. Sheet: a row of cypresses and wisteria along the whole upper terrace. Six cypresses (h 6.5) a side
    against the rim at 4 m centres and four planted urns a side on the balustrade piers.

17. **SYSTEM (Court agent and camera). The castle is 8 % of the first view's width.** `e01_spawn.jpg`,
    `x11_upper_row_castle.jpg`. `park.png` has it filling the top third. Either the Court's summit castle grows
    (it is 42 m wide at 230 m from the spawn) or the spawn view narrows its field of view.

18. **SYSTEM. Two frames of 5 and 8 million triangles; Court dome shell.** See "Far versions" above. Check
    whether a land's far mesh and full mesh are both drawn on the frame its tier changes, and give the Court's
    shell the dome's ribs and lantern.

## The ten changes for the last pass, in priority order

1. **MODEL. Pale stone.** `wall = nkmat.get("ashlar", land="hub", variant="light", scale=0.9, wear=0.15)` on
   gatehouse, rim, canal, arcade, bridge, land gates, clock tower; `gate_stone="#ddd2bd"` (finding 1).
2. **MODEL. Dark ground.** Cobble `dark` role on Row, alleys, Cross Keys, gardens; `flagstone_dark` on quay,
   bank, forecourt; plaza disc as cobble with three 0.8 m pale rings at r 7, 11.5, 16 (finding 2).
3. **MODEL. Roofs.** Terracotta and grey or violet slate by `nkmat.get`; `back_w=(3.8, 5.6)`; a dormer per 3 m
   of eaves on every own house; cross-gables on roofs over 7 m; eight more slate turret cones at Cross Keys and
   on the ring (finding 3).
4. **MODEL. Fill the flanks.** Three more own houses on the inner edge of each garden (|x| 16.8 to 21.2, at
   y -78, -72 and -62), five cypresses on the rim side and three blossom trees between them (finding 4).
5. **MODEL. Finish the walls guests see.** Windows and half-timber on every street-facing own gable and side;
   `plaster__w0`; rebuild the two ring corner houses at 243 and 297 degrees with shop, awning, jetty, turret
   (finding 5).
6. **LIGHT. Amber windows and a lower exposure on paving** (`#ffb347` window emissive that keeps its mullions;
   40 % less lamp light on up-facing surfaces) (finding 6).
7. **SYSTEM. Material library:** plaster patches to the foot only, cobble as 0.13 x 0.2 m setts, hub ashlar
   toward `#d9cfbd` with half the joint contrast, roofs without self light and a third less saturated, flagstone
   joints that survive distance (finding 7).
8. **ASSET. `asset_garden.wisteria`** (1.5 to 3 m racemes, about 400 triangles) replacing all 30 `vine_hang`,
   plus fuller blossom canopies and 0.12 m climber leaves (finding 8).
9. **MODEL. Gatehouse.** `hp.gate_main(tower_r=2.4)` with 5.5 m slate cones, mullioned amber side doors, a
   sill over the threshold slot at y -103.5, three faceted `asset_rock` crags a side at `lod=0` (finding 9).
10. **SYSTEM. Contact shade that shows:** under jetties and eaves, in alley mouths, at wall feet, with
    LanternTown houses occluding the hub's ground (finding 10).
