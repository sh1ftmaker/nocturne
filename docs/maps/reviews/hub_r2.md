# The Promise (hub): adversarial review, round 2

Target: `docs/maps/codex/hub.png` and the first view of `docs/maps/codex/park.png`. Build reviewed:
`build/v3/assets/glb/hub.glb` of 2026-12-10 16:40 (153,941 triangles in 574 meshes, 15 LanternTown houses, 200 props,
28 lights), served with `tools/overlay_server.py build/v3 8871 web` (the live `web` tree loaded without errors; no
fallback to the snapshot was needed). Screenshots (mine): `/tmp/claude-1005/s/946835803444/scratchpad/review-hub/r2/`.
Matching aerial to put beside the sheet: `/tmp/claude-1005/s/946835803444/scratchpad/review-hub/r2/a1_sheet_portrait.jpg`
(portrait, same framing as the sheet; `a1_sheet.jpg` is the landscape version). Other aerials: `a2_east.jpg`,
`a3_west.jpg`, `a4_down.jpg`, `a5_north_half.jpg`, `a6_south_half.jpg`, `a7_canal_close.jpg`, `a8_nw_corner.jpg`,
`a9_gate_out.jpg`, `a10_gate_out_eye.jpg`, `a11_quad_w.jpg`, `a12_axis_tele.jpg`, `a13_revue_gate_above.jpg`,
`a14_ck_above.jpg`, `a15_backrow_e.jpg`, `a17_plaza_ring.jpg`, `a18_revue_gate_behind.jpg`. Eye level: `e01_spawn.jpg`
to `e21_spawn_third.jpg` (63 shots). The standard guest views of `check_park.mjs` are in `r2/check/`.
All aerials and eye shots except `r2/check/*` were taken with `vis.force('all')`.
`__nk.world.reach()`: 0 unreachable marks, 6,017 walkable hub cells; 0 console errors.

Verdict in one sentence: the big moves of round 1 were made and they work (gold not violet, a real gatehouse, a
grand stair, a lit arcade, no lawn, a 10 m Row with the castle at its end), and what now separates the land from
the sheet is surface, not plan: 18 cardboard houses standing next to catalogue houses at the two busiest corners,
fondant-smooth orange plaster on every wall the hub built itself, a canal whose water got narrower, and a draw-call
count that the hub exceeds on its own.

## Scores

| aspect | r1 | r2 | why |
|---|---|---|---|
| silhouette and landmarks | 5 | 7 | Twin-towered gilded gatehouse, slim clock tower, grand stair, two-tier arcade, castle on the axis. Still: one-arch bridge with black portholes, gold half-discs poking above the bank, land gates as orange curtain walls. |
| terrain and verticality | 5 | 7 | Quay +1, plaza +4, bridge +4.6, two-flight stair to +8, Rose Walk +11, Belvedere +12, two-level gardens. The Row's flanks are still flat yards, not the sheet's stepped lanes. |
| layout fidelity | 6 | 7 | Row 10 m, stair and arcade where the sheet has them. Water is 7.8 m wide (20.8 to 28.6), narrower than round 1's 8.7 m and about two thirds of the sheet's. |
| architecture and density | 4 | 5 | Roofs roughly doubled and continuous from the air. But the Row still has 4 to 5 fronts a side where the sheet has 9, and the 18 own houses are flat boxes (finding 1). |
| materials and colour | 5 | 5 | Fountain and paving are gold now; against that, every hub-built wall is untextured orange plaster, own-house windows are white quads, the cobble is lilac with 0.6 m stones, the carpet is a red wave pattern, the arrival mat is mustard sand. |
| light and mood | 5 | 7 | The land reads warm gold at eye level and from the air. Left over: pink unlit rim walls, half the catalogue windows dark, waterfalls as white static, garland glare over the castle's foot. |
| eye-level richness | 6 | 6 | Row, quay, bridge, stair and gardens gained; Cross Keys and the Row mouth lost to blank own-house walls, the bank is now bare. |
| walkability and scale | 6 | 7 | Everything reachable, stair climbs, bank is clear. A date booth fills the 3 m quay, cypresses stand in the stairwell heads, the Revue gate looks walled up. |

## The first view (`e01_spawn.jpg`, `e01b_spawn_up.jpg`, `e21_spawn_third.jpg`, `check/hub_gate.jpg`, `a9_gate_out.jpg`, `a10_gate_out_eye.jpg`, `e03_row_70.jpg`)

Better than round 1 by a wide margin: the dark mat is gone, the Row is a street not a road, banners and lamps march
up it, and a white-gold castle stands on the axis (it is drawn for a guest under automatic culling too:
`check/hub_gate.jpg`). Judged hard, it is still not `park.png`:
1. The castle is a postage stamp: about 110 px wide and 110 px tall in a 1280 x 720 frame at the spawn (8 % of
   the width), and only its top half shows. Its crag, its waterfalls and the Court's terraces are behind the Row's
   garlands, which seen end-on stack into one chandelier of bulbs exactly where the castle's base should be
   (crop: `cs/crop_spawn.jpg`). The castle floats on a cloud of bulbs. In `park.png` the castle and crag fill the
   top third of the picture above the Row.
2. The bottom 40 % of the frame is a featureless mustard "sand" field (the arrival paving, y -97 to -86) with one
   brass ring. It replaced the dark mat with a different blank.
3. Both frame edges are still blank pink walls (the garden retaining walls at x +-17, y -90 to -84), unlit.
4. West anchor: `shop_keepsakes` is still a plain plaster gable facing the east side's tower house.
5. From outside (`a10_gate_out_eye.jpg`) the portal's gold tracery fills the arch head down to about 5 m, so the
   castle is hidden until the guest is inside; from 25 m back and 9 m up (`a9_gate_out.jpg`) the castle sits nicely
   in the gable notch. The gate itself is the right shape but is smooth cream with no stone coursing, and the rim
   wall either side of it is unlit pink block.

## Status of round 1's findings

| # | finding | status | evidence |
|---|---|---|---|
| 1 | House count and continuity | partly | Roofs continuous from the air (`a1_sheet_portrait.jpg`, `a4_down.jpg`), alley mouths bridged (`e04b_row_alley_e.jpg`). Row still 4 to 5 fronts a side; the added houses do not hold up at eye level (finding 1 below). |
| 2 | Lawns | fixed | No grass anywhere (`a4_down.jpg`, `a17_plaza_ring.jpg`). |
| 3 | Grand stair | fixed | Two flights with lantern piers, 7.4 m wide, seen from the plaza (`e12_terrace_n.jpg`, `e14d_stair_foot.jpg`, `e14e_stair_down.jpg`). |
| 4 | Canal and north bank | partly | Two-tier lit arcade, ledge, balustrade, 9 m bank: done (`a7_canal_close.jpg`, `e15_quay_e.jpg`). Water is 7.8 m, less than before. |
| 5 | Gatehouse | fixed | `a9_gate_out.jpg`, `e02_gate_back.jpg`. Surface is flat (finding 2). |
| 6 | Dark keep on the axis | fixed | White-gold castle on the axis (`e01_spawn.jpg`, `e16b_court_gate.jpg`). |
| 7 | ASSET gilded gate front | fixed in script | `hub_parts.gate_main` / `gate_front`. |
| 8 | Clock tower | partly | 4.2 m, belfry, dial, spire (`e08_clock.jpg`). Shaft is 12 m of blank plaster with three slit windows, no timber stage reads, no string courses visible, stands free (admitted). |
| 9 | Violet cast | mostly fixed | Stone reads cream-gold in all eye shots; cobble and unlit walls still lilac-pink (`e03_row_70.jpg`, `e02b_court_west.jpg`). |
| 10 | Window glow and bloom | partly | Lamps and garlands bloom. Catalogue fronts still show about half their windows dark (`e04c_row_front_w.jpg`, `e17c_bank_view.jpg`); own-house windows glow white, not amber. |
| 11 | Fountain and plaza colour | fixed | Gold-white fountain, banded disc (`e08e_fountain.jpg`, `a17_plaza_ring.jpg`). |
| 12 | Row fronts | partly | Banner poles, wisteria, a few awnings are there (`e03_row_70.jpg`, `e04_row_alley_w.jpg`). The dark plinths became bare white marble blocks 1 to 2 m high with no steps or planters on them (`e03_row_70.jpg` left and right edges). |
| 13 | Narrow the Row | fixed | 10 m. |
| 14 | North bank clogged | fixed | Clear view over the canal (`e17c_bank_view.jpg`); now under-dressed (finding 12). |
| 15 | Waterfalls | partly | 3.5 m falls in niches with basins (`e15b_quay_fall.jpg` is clipped by a booth; see `e15d_quay_bridge.jpg`, `a7_canal_close.jpg`). The water is a rectangle of white static. |
| 16 | Canal corners | partly | Gap closed, water gates exist (`e15c_quay_w_end.jpg`, `a8_nw_corner.jpg`); each is a 3 m arch in a 12 x 8 m blank plaster end wall. |
| 17 | Raised gardens | partly | Two levels, flights, pergola, parasol tables, trees, a house (`e19_hush.jpg`, `e19b_lantern.jpg`). The house shows guests a blank side wall (`e19c_hush_upper.jpg`, `e19d_lantern_upper.jpg`); one light each (admitted). |
| 18 | Quay stairwells | fixed | 4.5 m wide at x +-21, open to the canal (`e18c_rose_view.jpg`, `a8_nw_corner.jpg`). A cypress stands in front of each head (`e13_well_e.jpg`, `e13b_well_w.jpg`). |
| 19 | Overlapping houses | fixed | None seen in `a4_down.jpg`, `a17_plaza_ring.jpg`. |
| 20 | Small set pieces | partly | Canopied lantern boats: done. Chimney smoke: 25 emitters. Arrival mat: warm but blank. Bridge: still one arch, the oculi read as black portholes (`e15d_quay_bridge.jpg`). Carpet: still a wavy red stripe pattern with no gold border (`e05_crosskeys_n.jpg`). |

## Cost (budget 1.5 million triangles, 900 draw calls)

`node tools/check_park.mjs 8871 --lands hub`, automatic culling:

| view | triangles | draw calls |
|---|---|---|
| gate (arrival) | 1,463k | 1,309 |
| centre | 1,351k | 1,037 |
| top | 1,347k | 1,240 |
| aerial | 2,234k | 3,074 |

Triangles are now inside the budget in the three guest views (round 1: 1.7 to 1.95 million); draw calls are worse
(round 1: up to 1,126) and over budget in every view. The check also warns that no land has a current far version
(`build/v3/assets/glb/far/` is older than the lands), so lands are culled whole "as before".

The overrun is the hub's own. With only the hub drawn (`vis.force(['hub'])`) I measured 1,464k / 1,223 at the spawn,
1,390k / 1,050 at y -72 on the Row, 1,045k / 973 at Cross Keys, 908k / 804 south of the fountain: the automatic
figures are identical because no neighbour is drawn there. `hub.glb` is 574 separate meshes, plus 200 props and
15 catalogue houses. What each neighbour would add if it were drawn (it will be once far versions are current, at
whatever the far meshes cost):

| from | court | hexwood | circuit | lagoon | revue |
|---|---|---|---|---|---|
| spawn | +278k / +151 | +201k / +360 | +285k / +566 | +122k / +180 | +139k / +127 |
| Row y -72 | +292k / +168 | +202k / +350 | +207k / +506 | +26k / +42 | +83k / +75 |
| Cross Keys | +293k / +165 | +191k / +301 | +228k / +456 | +10k / +4 | +40k / +11 |
| plaza south | +303k / +175 | +151k / +227 | +186k / +334 | +2k / +2 | +2k / +1 |
| Belvedere (looking south) | +173k / +36 | +122k / +202 | +42k / +41 | +115k / +173 | +252k / +323 |
| Court gate (looking south) | +158k / +46 | +74k / +138 | +144k / +168 | +218k / +425 | +235k / +342 |

Looking north the Circuit costs most in draw calls (about 500) and the Court most in triangles (about 290k);
looking south from the bank it is the Revue and the Lagoon. Forced all-lands views run 2.1 to 2.8 million
triangles and 2,400 to 3,100 calls.

## Findings, most damaging first

1. **MODEL. The hub's own houses are cardboard wherever a guest stands next to them.** `hp.townhouse` gives a
   smooth plaster box, "timber" as thin black strips, windows as flat white emissive quads with a cross, dead
   black rectangles for shop windows, no door, no eaves depth, a white cube for a chimney. Next to a catalogue
   house the difference is total. Where it shows: Cross Keys, where six of the eight fronts are own
   (`e05b_crosskeys_w.jpg`, `e05c_crosskeys_e.jpg`, `e05d_ck_back_sw.jpg`, `e05e_ck_back_nw.jpg`,
   `e05f_ck_back_ne.jpg`, `e20_revue_gate_in.jpg`); the Row mouth, where the two ring corner houses (243 and 297
   deg) are blank towers with two windows framing the fountain view (`e07b_mouth_w.jpg`, `e07c_mouth_e.jpg`,
   `e06_row_upper.jpg`); the north-west "corner" house, which sits in the middle of the bank's best view
   (`e17c_bank_view.jpg`, `e18c_rose_view.jpg`, `a17_plaza_ring.jpg`); the garden houses. The back rows that are
   seen only as roofs are fine. Do: (a) move catalogue houses to the 12 guest-facing slots (Cross Keys both sides,
   Row mouth corners, plaza north-west) and push own houses to the second row only; the 12-per-view cap allows it
   if the Row keeps 4 a side; or (b) give `townhouse(detail=2)` a real front: 0.25 m deep window reveals with
   frames and 2 x 3 mullions in amber `window_warm` (not white), a door with a step and a lamp, a glazed shop
   front with an emissive interior instead of the black panel, 0.5 m eaves and a bargeboard, a brick chimney with
   pots, timber 0.18 m wide and 0.06 m proud in `wood_dark`, a stone ground storey. About 1,500 triangles each is
   affordable (the hub uses 154k of 250k).

2. **MODEL. Every wall the hub built is smooth orange plaster.** Gatehouse, five land gates, rim, canal end walls,
   clock tower shaft, garden walls and the alley arches all use untextured `plaster`, which under the warm lights
   reads as orange fondant (`e10c_alley_s_w.jpg`, `e11b_circ_gate.jpg`, `e17_bank_w.jpg`, `e02_gate_back.jpg`,
   `e15c_quay_w_end.jpg`). The sheet's walls are pale grey-cream ashlar with visible courses and gold trim. The
   arcade's back panels already use a coursed block material and look right (`e15_quay_e.jpg`): use that (or a
   pale ashlar) on gatehouse, gates, rim, canal walls and tower; keep plaster for houses. The land-gate and Court
   gate arches are 8-segment polygons (`e10d_alley_n_w.jpg`, `e16b_court_gate.jpg`): 16 segments minimum.

3. **MODEL. Draw calls: the hub alone is at 1,050 to 1,300 in its guest views.** `hub.glb` exports 574 meshes.
   Join static geometry by material and by street block (target under 120 meshes), instance the repeated lamp,
   banner pole, awning and cypress, and drop collider-only or hidden faces. Until this is done no neighbour can
   be shown from the hub inside the budget.

4. **MODEL. The castle's foot is buried in garland glare in the first view.** From the spawn the Row's zigzag
   garlands (8 m high, every 3.6 m, y -86 to -20) stack end-on into a solid band of bulbs between the Court gate
   and the castle's windows (`e01_spawn.jpg`, `cs/crop_spawn.jpg`). Do: zigzags only from y -80 to -50, every
   7 m, hung at 6.5 m; north of Cross Keys replace them with two straight kerb-side strings at x +-4.5 so the
   axis is open sky from the Court gate's crest up to the castle. Then the crag and its falls show.

5. **MODEL. Water is 7.8 m wide, less than round 1.** `cut_s` 17 + wall 0.8 + quay 3.0 puts the water's south
   edge at 20.8; the ledge starts at 28.6. The sheet's basin is about 12 m with boats lying across it. Do: quay
   2.4 m, ledge 1.4 m, `cut_s` 16.6 (the plaza disc ends at 16.5), giving water 19.8 to 29.0 = 9.2 m; and widen
   the two basins east and west of the bridge visually by dropping the south quay to a 1.2 m kerb between x +-12
   and x +-19.

6. **MODEL. Arrival paving is a blank mustard field.** `e01_spawn.jpg`: 18 x 11 m of one sand texture. The sheet
   shows warm cobble with a paved centre lane. Do: cobble in `street` with a 6 m wide `plaza_stone` lane on the
   axis, two pale-gold bands across it at y -94 and -88, the brass ring inlaid 5 m across, and cut the
   stanchion-and-rope lines to two short pairs so they stop fencing the foreground.

7. **MODEL (Revue agent; it spoils the hub's Cross Keys).** Looking west along Cross Keys the Revue gate's
   opening is filled by a blank cream wall 6 m behind it (`e05b_crosskeys_w.jpg`, `e20c_revue_gate.jpg`,
   `a13_revue_gate_above.jpg`; from behind, `a18_revue_gate_behind.jpg`: a short dark-marble passage that turns).
   The gate looks bricked up. The Lagoon, Hexwood and Circuit gates all show their land. The Revue needs a view
   line from (-26, -40) west for at least 30 m, or a lit set piece (marquee, poster wall) on that wall.

8. **MODEL. Row rhythm: 4 to 5 wide fronts a side against the sheet's 9 narrow ones with turrets.** The lower Row
   (40 m) carries 8 to 10 m frontages. The sheet's fronts are about 5 m with a corner turret or bay every second
   house and conical slate caps punctuating the roofline; the build has one such tower (`tower_house_slate`).
   Do: add `hp.turret` (r 1.3, corbelled at first floor, 3.4 m slate cone) to six Row corners (both sides of each
   alley mouth and at Cross Keys), and jetty the first floors 0.6 m; give `shop_keepsakes` at the gate a turret
   and an awning so the west side answers the east tower.

9. **MODEL. Row plinths are bare white marble blocks.** Because the Row climbs 4 m, each house stands on a white
   slab up to 2 m high at its south end (`e03_row_70.jpg`, `e04b_row_alley_e.jpg`). Face them in the stone of the
   house's ground storey, add a 3-step stoop per door, a planter and a cellar hatch or barrel on each.

10. **MODEL. Fall niche heads stand above the bank as gold half-discs.** The two niche heads at x +-10.8 rise
    about 2.5 m above the +8 balustrade as 5 m wide blank gold-rimmed semicircles (`e12_terrace_n.jpg`,
    `e14_bridge_n.jpg`, `e17c_bank_view.jpg` foreground arc). Either keep the niche head below the string course,
    or make it an aedicule: two columns, a pediment, a gold mask, wisteria over.

11. **MODEL. Bridge.** One arch; the spandrel oculi are unlit black holes that read as cannon ports
    (`e15d_quay_bridge.jpg`, `e15e_ledge.jpg`). Make each a real 2.2 m side arch over the quay and the ledge
    (guests walk under them), with a warm light on the soffit, and stand six lantern piers on the parapet (the
    sheet's count); there are four.

12. **MODEL. Bank and canal ends are bare.** The +8 bank is 9 m of empty paving either side of the Court gate
    (`e17_bank_w.jpg`, `e17b_bank_e.jpg`); the canal's east and west end walls are 12 x 8 m blanks
    (`e15c_quay_w_end.jpg`). Bank: four benches facing south at the balustrade, six slim cypresses against the
    rim, four wisteria planters, a second lamp row. End walls: carry the arcade's last two bays round the corner
    and hang wisteria from the head.

13. **MODEL. Clock tower shaft.** 12 m of blank plaster with three slits (`e08_clock.jpg`, `e17c_bank_view.jpg`).
    String courses at +8, +12, +16, quoins, a two-light window per stage, the crimson banner on the plaza face,
    and one house against its east side (admitted as missing).

14. **MODEL. Quay blocked by the date booth.** The Kissing Bridge booth's red curtain at about (5.8, 19.6) spans
    the 3 m quay; the camera at (8, 19.5) is inside it (`e15b_quay_fall.jpg`, `e15d_quay_bridge.jpg`). Move it
    into an arcade bay on the north ledge or set it against the quay wall with 1.8 m clear. Also move the
    cypresses at (+-16, 13.5) off the stairwell heads.

15. **MODEL. Cross Keys carpet.** Still a wavy red stripe (`e05_crosskeys_n.jpg`). Sheet: deep magenta with a
    gold patterned border. Plain `velvet_red` darkened, 0.4 m gold border, corner tassels; no wave texture.

16. **MODEL. Gardens.** The upper terraces end at a blank own-house side wall (`e19c_hush_upper.jpg`,
    `e19d_lantern_upper.jpg`) and have one light each. Turn each garden house to face the terrace, add the
    second light, and light the pink retaining walls that frame the spawn view with two wall lamps each.

17. **MODEL. Forecourt outside the gate.** A straw-yellow strip on lilac cobble, fairy-lit spruces on the rocks
    and an unlit pink rim wall (`a9_gate_out.jpg`, `a6_south_half.jpg`). Sheet: lit cobbled approach, cypresses,
    wisteria over the wall, lamps along the wall foot. Replace the spruces with cypresses, pave the strip in
    `plaza_stone`, add six wall-foot lamps each side.

18. **LIGHT. Waterfalls are white static.** Both falls render as a hard-edged rectangle of sparkling white noise
    with a jagged top (`a7_canal_close.jpg`, `e15d_quay_bridge.jpg`, `e14_bridge_n.jpg`). Needed: a scrolling,
    streaked, semi-transparent turquoise-white sheet with a soft top and foam at the foot, lighting its niche;
    the sheet's falls glow pale blue.

19. **LIGHT. Windows.** About half the catalogue houses' windows are dark at any moment, upper storeys mostly
    (`e04c_row_front_w.jpg`, `e08c_promise_sw.jpg`, `e17c_bank_view.jpg`). The sheet lights every one. 90 % lit in
    the hub, amber, strong enough to bloom.

20. **SYSTEM. Cobble and far versions.** (a) The shared `cobble` renders lilac-pink with stones about 0.6 m
    across and a wet mirror finish (`e03_row_70.jpg`, `e09_row_back.jpg`); the sheet's is warm gold-brown, stones
    about 0.2 m. Halve the texture scale, warm the albedo, cut the gloss. (b) `build/v3/assets/glb/far/` is
    stale for all six lands, so from the hub every neighbour is culled whole; run `build_far.py` and re-measure.

## Where a fix made things worse

* Canal water: 8.7 m to 7.8 m (finding 5).
* Draw calls: up from at most 1,126 to 1,309, all of it the hub's own (finding 3).
* Dark welcome mat replaced by an equally blank mustard field (finding 6); dark plinths replaced by bare white
  ones (finding 9).
* Clearing the bank left it empty (finding 12).

## The three changes that would most improve the likeness next round

1. Put real fronts on every house a guest can touch: catalogue houses or a properly detailed `townhouse` at
   Cross Keys, the Row mouth and the plaza's north-west corner, and turrets on six Row corners (findings 1, 8).
2. Coursed pale ashlar instead of orange plaster on gatehouse, gates, rim, canal walls and tower, and merge the
   574 meshes (findings 2, 3).
3. Open the axis to the castle (garlands), widen the water to 9 m or more, and finish the bridge with real side
   arches (findings 4, 5, 11).
