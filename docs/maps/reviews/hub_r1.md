# The Promise (hub): adversarial review, round 1

Target: `docs/maps/codex/hub.png`. Build reviewed: `build/v3/assets/glb/hub.glb` (114,564 triangles, 19 LanternTown
houses, 353 props, 29 lights) from `blender/scripts/build_hub.py` as it stood on 2026-12-10 15:54.
Screenshots (mine): `/tmp/claude-1005/s/946835803444/scratchpad/review-hub/r1/`.
Matching aerial to put beside the sheet: `/tmp/claude-1005/s/946835803444/scratchpad/review-hub/r1/a1_sheet.jpg`.
Other aerials: `a2_east.jpg`, `a3_west.jpg`, `a4_down.jpg`, `a5_north_half.jpg`, `a6_south_half.jpg`,
`a7_canal_close.jpg`, `a8_nw_corner.jpg`. Eye level: `e01_spawn.jpg` to `e21_spawn_third.jpg` (43 shots).
`__nk.world.reach()` reports no unreachable hub mark.

Verdict in one sentence: the street plan is the sheet's (gate, Row, Cross Keys, round plaza, canal, bridge, Court
gate), but the sheet is a packed gold-lit medieval town and the build is a sparse one: half the houses, lawns
where the sheet has roofs, a canal a third as generous, a stub of a stair, and a violet cast where the sheet is
gold.

## Scores

| aspect | score | why |
|---|---|---|
| silhouette and landmarks | 5 | Fountain statue, clock tower, bridge and gatehouse exist, but the gatehouse is a plain block, the clock tower a blank ashlar slab, and the grand stair and two-tier arcade are missing. |
| terrain and verticality | 5 | -1.6 to +12 on paper, but the visitor's main route is one ramp and one 10-riser stair; the sheet's side lanes with flights of steps and the tiered north bank are not there. |
| layout fidelity | 6 | Axis and the order of spaces are right; proportions are off (Row 13 m wide against about 8 m drawn, canal 8.7 m of water against about 12 m, north bank 6 m against about 10 m). |
| architecture and density | 4 | 19 houses where the sheet draws about 35; 3.6 m gaps, one or two houses per side on the upper Row, the plaza ring 40 % open. |
| materials and colour | 5 | Pale rim stone and plaza paving read lilac-pink; roofs go near-black; no wisteria or awnings on fronts; dark stone plinths under every Row house. |
| light and mood | 5 | Garlands are good; overall cast is violet-magenta, the fountain glows magenta, canal arches are dark blue, the gardens and the gatehouse's outer face are unlit. |
| eye-level richness | 6 | Arrival court, Cross Keys and the fountain are dressed; the bank, the two gardens, the quay wall and the gatehouse's inner face are bare or blocked. |
| walkability and scale | 6 | Everything is reachable; the bank is clogged by 2.1-scale topiary and willows the camera clips through, the quay stairwells are blind 3 m slots, two houses interpenetrate at the Row mouth. |

## The first view from the spawn (`e01_spawn.jpg`, `e01b_spawn_up.jpg`, `e21_spawn_third.jpg`)

It is the best eye-level picture in the land and still not the sheet's. What is wrong with it, in order:
1. The bottom 40 % of the frame is the 18 x 10.5 m dark-marble "welcome mat" (`ground_details`, y -96.5 to -86): a
   near-black violet mirror. The sheet's arrival is warm gold cobble from the gate arch onward.
2. The vista has no terminus. The Promise statue is 95 m away, about 25 px tall, gold on a gold-lit background,
   and directly behind it stands the Court's dark-brown `tower_keep_royal` (court manifest, x 0, y 104), which
   hides the white castle's centre. The eye lands on a dark stick. (The keep is the Court agent's; see finding 6.)
3. The Row is 13 m between fronts and its houses are two to three storeys, so it reads as a wide road with houses
   beside it. The sheet's Row is a canyon: about 8 m wide, fronts continuous, jettied upper storeys, awnings.
4. Nothing marches up the Row. The sheet has a crimson banner pole or lamp every few metres on both kerbs plus
   lamp pairs down the middle near the carpet. The build has a lamp every 8 m and no banners between y -80 and -47.
5. Both frame edges are blank lilac block wall (the garden terraces' retaining walls and the rim).
6. The first house on the west (shop_keepsakes) is a plain plaster gable with three lit windows; the east side's
   tower house is right. The west side needs an equal anchor.

## Findings, most damaging first

1. **MODEL. House count and continuity (whole land).** Sheet: about 9 roofs each side of the Row south of Cross
   Keys, 5 each side north of it, 8 to 10 round the plaza, plus a second row of roofs behind, no ground visible
   between them. Build: 4 west and 3 east on the lower Row with 3.6 m gaps and bare terraces behind, 1 west and 2
   east on the upper Row, 5 on the ring, 4 on the alleys (`a4_down.jpg`, `a1_sheet.jpg`). The 12-houses-per-view
   cap limits LanternTown models, not your own geometry, and you have used 114k of 250k triangles. Do: (a) close
   the 3.6 m gaps to 3.0 m alley mouths bridged by an arch or an oversailing room; (b) add a fourth and fifth house
   per side on the lower Row and a second on the west upper Row; (c) build a cheap "back row" generator in
   `hub_parts.py` (gabled box, 200 to 400 triangles, roof in LanternTown terracotta or slate, emissive windows,
   chimney) and stand 20 to 25 of them behind the fronts and behind the plaza ring so every roof has roofs behind it.

2. **MODEL. Lawns where the sheet has town.** `material()` falls through to `"grass"`, so the four plaza quadrants
   and every back yard are flat dark-green lawn, plainly visible in `a4_down.jpg`, `a5_north_half.jpg` and at eye
   level in `e07_promise_in.jpg`, `e09_row_back.jpg` (grass strips beside the Row mouth). The sheet has no lawn
   anywhere: cobble, paving, planters, trees in tree pits. Make the default cobble, and fill the quadrants at
   (+-22, +-14) with houses or paved cafe courts.

3. **MODEL. The grand stair is a doorstep.** Sheet: from the bridge's north end a stair as wide as the bridge
   climbs between the two arcade wings for roughly the depth of the canal, 30-plus steps, to the Court gate.
   Build: bridge climbs +4 to +6.4, then 10 risers (y 33.6 to 37, +6.4 to +8) hidden between 1 m cheek walls
   (`e14_bridge_n.jpg`, `a7_canal_close.jpg`). Do: keep the bridge nearly level (land it at +4.6), end it on a pier
   at about y 28, and run the stair from y 28 to y 35.6 (the Court gate keeps its 4 m apron): 3.4 m of rise, 21
   risers of 0.16 on 0.36 treads, 7.4 m wide, one mid landing with lantern piers, the flanking walls stepped down
   with the flight instead of level at +9 so the stair is seen from the plaza.

4. **MODEL. Canal and north bank are too thin, and the north wall is a blank cliff.** Sheet: a broad canal with
   promenades on both sides, and a two-storey lit arcade on the north (glowing arches at water level, a
   balustraded terrace above with lamps, cypresses and wisteria). Build: 3.4 m south quay, 8.7 m of water, then a
   7.5 m sheer wall of plain block with five 2.4 m blind arches whose panels render dark blue (`e15_quay_e.jpg`,
   `e15b_quay_fall.jpg`), and a 6 m bank. The terrace between the plaza disc and the cut (y 16.5 to 20.5) is 4 m of
   dead paving. Do: move `CUT_S` to about 18 and `CUT_N` to about 30: water 21.5 to 30, bank 9.6 m deep. Make the
   north wall two tiers: a lower arcade of real recessed arches 3 m wide, 4 m to the crown, back panels warm amber
   emissive, a lamp bracket on each pier, with a 2 m north quay at +1 in front (reached from the stair pier); a
   string course and balustrade at +8 above.

5. **MODEL. Gatehouse is a block, not the sheet's gilded gate.** Sheet: a tall pointed gilded portal with tracery
   and a crest, two smaller glowing arched doors beside it, round towers with slate cones, crimson banners,
   wisteria spilling over the wall, lamps along the wall foot, a lit cobbled forecourt outside with cypresses and
   rock. Build (`e02_gate_back.jpg`, `a6_south_half.jpg`): flat pale wall, round arch, shut dark doors, flat
   banners, one star roundel, a bare marble roof slab, and an outer face that is entirely unlit against a black
   void. Until the ASSET in finding 7 exists: give the inner face depth (buttress piers 0.8 m proud, a moulded gold
   archivolt in three orders, a gable over the portal), light the outer face with two warm lights and lamp props,
   lay a lit cobbled apron 12 m south with lamps, cypresses and rocks, and hang `vine_hang` wisteria from the wall
   heads each side.

6. **MODEL (Court agent, flagged here because it spoils the hub's first view).** `tower_keep_royal` at (0, 104)
   is dark brown and sits exactly on the Row axis in front of the white castle (`e01_spawn.jpg`, `e03_row_70.jpg`).
   The sheet and `park.png` end the axis on a white-gold castle. It should be white-gold and lit, or moved off axis.

7. **ASSET. Gilded gate frontispiece.** A reusable gothic gate front for the hub gatehouse, both faces: 17 m wide,
   12 m high, 1.2 m deep; pointed central portal 7 m wide, 9 m to the apex, with gold tracery in the head and a
   crest above; two side doors 2.2 m wide with pointed heads and emissive amber infill; a pierced gold parapet;
   two banner brackets. Pale ashlar and gold, about 8,000 triangles. Sheet crop: x 300 to 620, y 1380 to 1600 of
   `hub.png` (920 x 1700).

8. **MODEL. Clock tower is the wrong building.** Sheet: slim (about 4 m) stone-and-timber tower rising out of the
   houses on the plaza's east side, slate spire with corner pinnacles, glowing dial, one crimson banner. Build:
   a 5.4 m square, 19 m blank pale-ashlar shaft standing free on a lawn at (16.5, 12.4), reading as a piece of
   castle wall (`e07_promise_in.jpg`, `a5_north_half.jpg`). Do: 4.2 m square, warm stone below and timber-framed
   belfry stage above with open arched louvres, emissive dial with a gold rim, spire 8 m, string courses every
   4 m, lit windows up the shaft, and butt a house against each side.

9. **LIGHT. The land reads violet-magenta; the sheet is gold.** In every eye-level shot the pale stone (rim
   walls, canal walls, bridge, plaza paving, gatehouse) takes the violet ambient and goes lilac-pink
   (`e02b_court_west.jpg`, `e15_quay_e.jpg`, `e08b_promise_west.jpg`). The sheet's stone is warm cream-gold with
   violet only in shadow and on distant roofs. Needed: a warm fill for the hub (lower violet ambient on hub
   materials or a baked warm light map / vertex tint on walls and paving near lamps), since 40 lights cannot
   cover roughly 70 lamp props.

10. **LIGHT. Window glow and bloom.** The sheet lights every window gold and each lamp has a halo. The LanternTown
    fronts show about a third of their windows lit and upper storeys dark (`e04_row_alley_w.jpg`,
    `e09_row_back.jpg`). Needed: about 90 % lit windows in the hub with emissive strong enough to bloom, and bloom on
    lamp glass and garland bulbs.

11. **MODEL. Fountain and plaza glow the wrong colour.** The legacy fountain has magenta strip lights round its
    plinth and the plaza cobble reads purple (`e07_promise_in.jpg`, `e08_clock.jpg`). The hub's one accent is amber.
    Swap the strip material to warm gold, add two more warm lights low on the fountain, and repave the disc in
    warm `plaza_stone` rings (the sheet shows concentric pale-gold bands, not cobble).

12. **MODEL. Row fronts: dark plinths, no wisteria, no awnings, no banners.** Each Row house sits on a
    `stone_gothic` plinth that forms a 1 to 2 m near-black band at eye level on both sides (`e03_row_70.jpg`). The
    sheet's fronts meet the cobble with shop windows, red and cream awnings, flower boxes, and at least ten purple
    wisteria cascades from eaves and corner turrets. Do: plinth in warm stone with door steps and planters,
    `vine_hang` wisteria at scale 1.5 to 2 on eight or more fronts, an awning generator (3 m wide, striped) over
    every shop window, and crimson banner poles every 6 m on both kerbs from y -80 to -20.

13. **MODEL. Narrow the Row.** `ROW_X` 6.5 gives 13 m. Take the fronts to +-5 (10 m: parade lanes at +-2.7 with
    2.25 m lateral still fit) and let awnings and jetties oversail another metre each side.

14. **MODEL. North bank is clogged.** On a 6 m terrace the script puts four topiary cones at scale 2.1, two
    willows, benches, lamps and flowerbeds. At eye level the camera is inside foliage (`e17_bank_w.jpg`,
    `e17b_bank_e.jpg`, `e17c_bank_gate.jpg`) and the view over the canal to the fountain, the best high view in
    the land, is blocked. Remove the willows, put slim cypresses (scale 1.2) only against the rim wall, keep the
    balustrade side clear. Widening the bank (finding 4) is the real cure.

15. **MODEL. Waterfalls: right place, undersized, unframed.** Sheet: two falls about 3.5 m wide at roughly
    x +-12, each in a recessed arched bay of the upper tier, landing in a foaming basin. Build: 2.4 m sheets at
    x +-15.25 from a 3 m marble lip with a gold ball, falling down a flat wall (`e15b_quay_fall.jpg`,
    `a8_nw_corner.jpg`). Do: 3.5 m wide, in a 5 m wide, 1 m deep arched niche with pilasters and a gold mask, a
    semicircular basin kerb at the foot. **LIGHT**: how the sheet of water, foam and mist are drawn is the water
    agent's; it should glow pale turquoise-white and light the niche.

16. **MODEL. North-west and north-east corners of the canal.** The canal ends each side in a blank block wall
    with a portcullis arch, and at the north-west the rim wall slopes away over a black gap between the tunnel
    wall and the corner tower (`a8_nw_corner.jpg`, `e15c_quay_w_end.jpg`). Do: close the gap with wall to full
    height, make each tunnel mouth a proper arched water gate (gold archivolt, lamp each side, warm light inside,
    not blue), and put a small landing with a moored boat and steps at the west end.

17. **MODEL. The two raised gardens are dark slabs.** Hush Garden and Lantern Garden are flat 9 x 22 m paved
    rectangles; the Lantern Garden is nearly unlit dark slate (`e19b_lantern.jpg`, `e19_hush.jpg`). The sheet's
    flanks are stepped lanes: flights of stairs, small terraces at two or three heights, cypresses, wisteria trees,
    a house or two, gilded arches in the wall. Split each slab into two or three levels (for example +3, +4.5, +6)
    joined by short flights, add a back-row house on each, six lamps, and warm lights.

18. **MODEL. Quay stairwells are blind slots.** The flights at x +-10.5 are 3.0 m wide between cheek walls that
    rise 4 m above the lower steps; inside, the view is wall (`e13_terrace_ne.jpg`, `e13b_terrace_nw.jpg`). Widen
    to 4.5 m, drop the canal-side cheek to a stepped balustrade.

19. **MODEL. Overlapping houses at the Row mouth.** `shop_corner_charms` (ring 230 deg) runs into
    `cafe_gallery_default`, and `house_stone_gable` (310 deg) into `townhouse_mint`: roofs interpenetrate
    (`a4_down.jpg`, `a5_north_half.jpg`, `e07b_mouth_w.jpg`). Move the ring pair to 222 and 318 deg or shorten the
    upper Row by one bay; `check_overlaps()` must print nothing.

20. **MODEL. Small set-piece misses.** Bridge is one arch; the sheet's has a wide centre arch and two side
    arches with six lantern piers (add pierced side arches over the quays). Boats are four 5 m skiffs; the sheet has
    two canopied lantern barges about 8 m long. The Cross Keys carpet is a wavy red stripe; the sheet's is
    deep magenta with a gold patterned border. Chimney smoke emitters are absent. The arrival mat should be warm
    paving with a brass ring, not dark marble.

## The three changes that would most improve the likeness next round

1. Double the roofs: close the gaps, add houses, add a cheap back row, and delete every lawn (findings 1, 2, 13).
2. Rebuild the north end: wider canal and bank, two-tier lit arcade, framed waterfalls, a real 21-riser grand
   stair seen from the plaza (findings 3, 4, 14, 15).
3. Make the arrival the sheet's: a gilded gatehouse front, warm paving instead of the dark mat, banner poles,
   awnings and wisteria up a narrower Row, and gold rather than violet-magenta on stone and fountain
   (findings 5, 11, 12; LIGHT findings 9 and 10 for the engine side).
