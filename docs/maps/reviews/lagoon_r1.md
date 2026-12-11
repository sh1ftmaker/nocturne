# Siren's Lagoon (`lagoon`): adversarial review, round 1

Target: `docs/maps/codex/lagoon.png`. Build: `build/v3/assets/glb/lagoon.glb` (113,849 triangles measured in
the running scene, budget 250k). Screenshots: `/tmp/claude-1005/s/946835803444/scratchpad/review-lagoon/r1/`
(called `r1/` below). Matching aerial: `r1/A1_south.jpg` (lower variant `r1/A5_sheet_low.jpg`); other aerials
`r1/A2_east.jpg`, `r1/A3_west.jpg`, `r1/A4_top.jpg`. Coordinates are Blender (x east, y north, z up).
`__nk.world.reach().unreachable` returned `[]`.

Verdict: the sheet is a deep, oval, cliff-ringed bowl with a village stacked in three tiers up its north and
east walls. The build is a rectangular swimming pool, 37 x 43 m, sunk 10 m into a flat town square, with a
stone pier down its middle. Individual pieces (ship, swing, stair-head view) hold up at eye level; the land
as a shape does not resemble the picture.

## Scores

| criterion | score | why |
|---|---|---|
| silhouette and landmarks | 4 | Ship, swing, lighthouse, skull and wreck all exist, but the skull is a 6 m toy mask, the lighthouse sits on a 5 m step, and no cliff-top skyline reads from anywhere. |
| terrain and verticality | 3 | 14 m of range (-5 to +9), all in axis-aligned 1 m-cell boxes: every "cliff" is a straight vertical wall on x = 29, 48, 85, 91 or y = -45, -88. |
| layout fidelity | 4 | Compass placement of the landmarks is right; the basin outline, the pier in the middle of the water, the missing mid-tier village and the 11 m deep south promenade are wrong. |
| architecture and density | 5 | Harbour Street and the east quay are furnished; the cliff faces, the sea wall and the west bank carry nothing. Five home-made `facade_house` boxes have blank windowless sides. |
| materials and colour | 4 | Rock is a smooth purple noise texture on flat planes; `lagoon_bed` turquoise is exposed as flat emissive shards above the waterline; the skull is mint plastic. |
| light and mood | 5 | Turquoise water and gold lanterns are present; the sheet's hundreds of quay-edge lanterns, cliff glow, mist and beam are not. Under-deck areas are black. |
| eye-level richness | 6 | Promenade, east quay and street are good (`r1/e13_prom_w_n.jpg`, `r1/e18_eastquay_n.jpg`); west quay, bluff top, landing under the zigzag and south-east corner are bare or blocked. |
| walkability and scale | 6 | Everything reachable, 3 m stairs. Grotto has no roof from inside, the zigzag landing is a forest of piles, turquoise shards poke through the rock. |

## The modeller's admissions, checked

* "Basin reads shallower than the sheet": true and understated. Street to water is 10 m over a 37 m wide pool
  (ratio 0.27). In the sheet the north wall is roughly as tall as half the lagoon's width.
* "Cliffs look flat": true. They are extruded planes (`r1/c2_cliff_west.jpg`, `r1/c8_cyan_shards.jpg`).
* "Skull fills the view from the rope bridge": true (`r1/e07_bridge_mid_n.jpg`), but the real fault is the
  reverse: from everywhere else it is too small (`r1/c9_skull_from_prom.jpg`, `r1/A1_south.jpg`). The bridge
  is simply 7 m from it.
* "Quay under the zigzag is cramped and dark": true (`r1/e20_under_zigzag.jpg`, `r1/e21_landing_cave.jpg`).
* "Beams left out": true, the lighthouse has no beam (`r1/c3_bluff_from_quay.jpg`).
* "114k of 250k used": true (113,849).

## Findings, most damaging first

1. **MODEL. The basin is a rectangle; the sheet's is an oval bowl.** Water is the box x 48..85, y -88..-45
   with dead-straight edges and square corners (`r1/A4_top.jpg`). The sheet's lagoon is egg-shaped: widest at
   the south, narrowing to a 12 m neck at the falls, with a curved south promenade and a curved sea wall.
   Replace the rectangle tests in `cell()` with a signed distance to a closed curve (an ellipse about
   (64, -68), radii about 24 x 26, pinched towards (56, -47)), and give the quay edge, the west ledge, the
   east quay and the sea wall the same curve. Jitter cliff lines by 1 to 3 m so no edge follows a grid line.

2. **MODEL. Not enough height, and no tiers.** The sheet shows four levels on the north wall: quay, a
   boardwalk tier, a mid tier of houses on a ledge (left of the skull), and the rim village above. The build
   has one street at +4 and a 10 m drop. The README levels are a floor, not a ceiling ("at least 12 m"). Keep
   the gates at +4 with their 4 m aprons, then raise the land away from them: Harbour Street climbing by
   ramps and stairs to +9 or +10 behind the skull (x 45..75), the bluff to +15, a continuous mid ledge at 0
   to +1 round the north and east walls, and the bed lowered to -10. That gives a 15 m north face and makes
   the "look down into it from everywhere" claim true. Today the only look-down views are the two stair
   heads; the street rail at (50, -42.5) looks into the back of a rock blob (`r1/e03_street50_rail_s.jpg`).

3. **MODEL. The Smuggler's Stair is a stone pier through the middle of the lagoon.** The stair, its landing
   and the `PAD`/`WALK` slab run from y -45 to y -67 at x 63..70.6, and the zigzag adds a second deck to
   x 78: together they split the north half of the water into a 15 m pool and a slot (`r1/A4_top.jpg`,
   `r1/c1_cliff_north.jpg`). In the sheet the grand stair from the north arch comes down INSIDE the cliff
   line on the north-east, and all timber stairs and landings hug the north-east wall, leaving open water
   from the falls to the wreck. Turn the stair to run along the cliff (east-west, switchback, against
   y = -45) or recess it into a cut in the cliff, and move the landing quay to the foot of the wall.

4. **MODEL. Cliffs are flat planes with a noise texture.** `rockwall` gives a slightly bulged sheet; the
   west ledge face (x = 48), the west bank (x = 29) and the bluff (x = 91, y = -45) are single slabs
   (`r1/c2_cliff_west.jpg`, `r1/c3_bluff_from_quay.jpg`). The sheet's cliffs are stacked, fractured strata
   with overhangs, ledges, buttresses, boulders at the waterline, hanging vines, bougainvillea and small
   waterfalls. Spend 60 to 80k triangles here: build each face from 3 or 4 offset strata bands with 1 to 2 m
   steps in and out, vertical clefts every 5 to 8 m, faceted (flat-shaded) rock, talus boulders breaking the
   waterline, planted shelves. Also dress the rock corner at (29..31, -99..-45), which is bare.

5. **MODEL. Turquoise shards on the cliff faces.** Flat, fully emissive cyan polygons stick out of the rock
   above the water at about (48, -52), (48, -60), (50, -46), (62, -46) and beside the grotto
   (`r1/c8_cyan_shards.jpg`, `r1/c2_cliff_west.jpg`, `r1/e26_stairfoot_skull.jpg`, `r1/e14_prom_mid_n.jpg`).
   They are terrain slope faces from BED up to LEDGE/TOP painted `lagoon_bed` because `surface()` returns the
   bed material for the low cell, and the rockwall in front does not cover them. Return `rock` for any bed
   cell whose neighbour is more than 1 m higher, and make the rockwalls start below the water.

6. **ASSET. The skull cave mouth.** Present: a 6 x 7 m mint-green sphere with box jaw and cone teeth stuck on
   the wall at (56, -46.6), jaw at z 0.7, crown at the street rail (`r1/e07_bridge_mid_n.jpg`). Sheet (crop
   about x 420..560, y 150..300 of the 1227 px sheet): a skull carved out of the cliff itself, about a
   quarter of the cliff's width and two thirds of its height, weathered grey-green rock the colour of the
   cliff, deep eye sockets with a dim teal glow inside, cracked brow, moss and vines over the crown, the
   mouth a real cave the boats can enter, the fall leaving the upper teeth. Needed: a dedicated builder, 12 m
   wide x 14 m tall x 5 m relief, 15 to 20k triangles, sculpted or displaced rock with the cliff material
   plus bone-coloured highlights, hollow mouth 6 m wide x 4 m high that joins the grotto, sockets as recessed
   cavities with emissive inside (not white bulbs on the surface). Goes in the raised north wall at x 56.

7. **MODEL. The grotto has no roof.** From the water inside the grotto the sky, the bulb strings and the
   cottages on Harbour Street are visible straight up (`r1/c6_grotto_up.jpg`, `r1/c4_grotto_in.jpg`): the
   ceiling quad at z -0.9 faces the wrong way or is culled, and the terrain above is single-sided. Stolen
   Tide passes through here. Give it a double-sided or downward-facing rock vault, stalactites, and close
   the side gaps.

8. **MODEL. The middle tier of houses is missing.** The sheet has six to eight red-roofed houses on a ledge
   half-way up the north-west wall (left of the skull, above the swing ship), another block on stilts over
   the north-east boardwalks, and a tavern with a balcony terrace right of the stair. The build has one
   cottage (The Siren's Kiss, 39, -47.4) and one stilted box at (45.6, -44.7). With finding 2's mid ledge, put
   a row of 4 to 5 narrow houses there with stilted fronts and balconies over the water, and a second
   terrace of 3 on the north-east.

9. **MODEL. South promenade is a parade ground; sea wall is a blank curtain.** The promenade is 11 m deep
   (y -99 to -88) and 57 m long with three palms, a few stalls and a cannon (`r1/A1_south.jpg`,
   `r1/e33_prom_se.jpg`). The sheet's is a 5 to 6 m walk hugging a curved wall, with a lantern post every 3 m
   on both edges, chain between bollards on the water side, barrel and crate groups, cannon on carriages at
   both corners, palms in planters, banners. Narrow it (give the width back to the water), curve it, and
   dress it. Outside, the sea wall is a flat face behind a row of identical pines (`r1/c5_seawall_out.jpg`);
   the sheet has a battered wall with anchors, crimson skull banners on the towers, lit arrow-slit windows,
   and a rock foot with bougainvillea and two waterfalls spilling out. Replace the pines with rock outcrops
   and add the wall dressing.

10. **MODEL. Lighthouse bluff is a 5 m box.** The bluff is a 9 x 20 m rectangle 5 m above the street with
    straight rock slabs and a plain wall behind (`r1/A2_east.jpg`, `r1/e23_lighthouse.jpg`,
    `r1/e22_bluff_sw.jpg`). The sheet's lighthouse stands on a separate crag, clearly the highest point of
    the land, reached by a railed stair and a short bridge. Raise it to +15, shape it as an irregular crag
    with a stepped path, and clear the view: from (94, -42) the south-west view is blocked by a rope frame
    and a cottage roof.

11. **MODEL. Zigzag landing and Tideglass cave: piles in the walkway.** At (82, -49, -5) the view is a wall
    of 0.4 m piles and cross-braces with the walk threading between them; at (72, -50) a pile stands in the
    centre of the path in front of the cave shop (`r1/e20_under_zigzag.jpg`, `r1/e21_landing_cave.jpg`). Piles
    must stand in water or against the wall, never on the 3 m walking line. Cantilever the upper flight off
    the cliff on brackets, or move the zigzag out over water, and put two lanterns under the deck.

12. **MODEL. Home-made cottages have blank walls.** `facade_house` boxes show windowless plaster sides and
    backs: the harbour-master's cottage at (93.5, -94.6) presents an 8 x 5 m blank wall to the promenade
    (`r1/e33_prom_se.jpg`); the cottages at (79, -43) and (45.6, -44.7) show blank gables to the lagoon
    (`r1/c1_cliff_north.jpg`, `r1/A1_south.jpg`). Every face seen from a walkable point needs windows,
    timbering, shutters, a lit window. The lagoon-facing side is the one that matters, and it is the back.

13. **MODEL. West side does not match.** Sheet: the west arch stands on a mid-height ledge with a lit road
    winding in from the rim; the swing ship sits on a round timber platform built out over the water on
    piles, with stairs down to a quay and red-roofed houses below it. Build: the hub gate is a flat arch on
    the street, the swing stands on a paved rectangle behind an iron fence 8 m back from the edge
    (`r1/e09_ledge_swing.jpg`), and the west quay is one warehouse in a 13 m notch
    (`r1/e12_westquay_ne.jpg`). Push the swing platform out over the water on visible piles with bulb strings
    on its edge; add two houses and a boat stair on the west quay.

14. **MODEL. Too few small boats, jetties and lamps on the water.** Sheet: three lit rowing boats, a boat
    landing with posts at the north-east, two jetties at the ship, a ring of lantern posts on every quay
    edge reflecting in the water, six or more jellyfish near the surface, a second crane with a cargo net
    beside the ship. Build: the ride boats, one jetty, jellyfish barely visible, one crane. Add lantern posts
    every 3 to 4 m along all quay edges (emissive only, no real lights) and raise the jellyfish to 0.3 m
    below the surface, bigger (0.8 to 1.2 m).

15. **MODEL. Falls are short and narrow.** The fall is 3.4 m wide at the lip and drops 6.5 m; the sheet's
    drops the full cliff height (at least 12 m after finding 2), is twice as wide as the skull's mouth at
    the pool, and passes BEHIND the bridge, which crosses 10 m in front of it and well above the pool. Move
    the bridge south and up so the skull and fall are framed behind it, not 7 m from the guest's face.
    (Placement and size only; the water shader is being replaced by another agent.)

16. **LIGHT. Water glow on the cliffs and under the decks.** The sheet's cliffs, pier piles and the ship's
    hull are lit turquoise from below, strongest at the falls pool and the wreck. The build has six point
    lights that produce bright cyan discs on the wall (`r1/c4_grotto_in.jpg`, `r1/e21_landing_cave.jpg`)
    and leave the rest purple. Needed: a vertical turquoise gradient (bright at the waterline, gone by +4 m)
    on every surface facing the water, as a height/distance-based emissive term or baked vertex colour,
    plus animated caustics on rock within 3 m of the water.

17. **LIGHT. Lighthouse beam, mist, lantern bloom.** (a) A volumetric cone from the lamp room at
    (95.8, -30.8, z about 24) sweeping, soft-edged and additive, as at the sheet's top right; the modeller's
    cone mesh read as a slab. (b) A mist volume at the foot of the falls and low fog in the neck of the
    basin (sheet: white haze round the pool and at the cliff feet). (c) Bloom and a warm ground pool for the
    emissive-only quay lanterns of finding 14, so 80 lamps do not cost 80 lights. (d) Baked ambient occlusion
    under decks, stairs and at cliff feet, which are flat-lit now (`r1/e20_under_zigzag.jpg`).

18. **LIGHT. Water rendering.** The surface is an opaque bright tiled caustic texture, uniform edge to edge
    (`r1/A4_top.jpg`). The sheet's water is transparent near the edges (rocks and the wreck's ribs visible
    below), darkening to deep blue in the middle, with a brighter turquoise shelf at the south and lantern
    reflections as vertical streaks. Needs depth-based colour and transparency, and reflections of emissive
    lamps.

19. **ASSET. The wreck.** Present: a dozen thin curved tubes and one tilted mast (`r1/A1_south.jpg`, centre).
    Sheet (crop about x 560..780, y 780..960): a half-sunk hull 14 m long lying on rocks, a stem post, 8 to
    10 pairs of thick ribs with some planking left, a broken mast with a rag of sail, weed, glowing water
    inside. About 6k triangles, at (64, -76.5), ribs 0.3 m thick rising 3 m out of the water.

20. **SYSTEM. 1 m square-cell terrain cannot make this land.** The height table (highest of four cells,
    vertical step in one cell) forces axis-aligned staircase edges and vertical faces, which is why every
    cliff is a straight wall hidden behind a rockwall sheet, and why slope faces leak the bed material
    (finding 5). The modeller needs either terrain from an arbitrary heightfield with per-face materials on
    steep faces, or permission to hole the terrain over the whole basin and build cliffs, ledges and bed as
    mesh with `nk.walk` surfaces. Also: the brief's serve command points at `build/websnap`; the site is in
    `build/websnap/web` (the page 404s otherwise), and `sbg` started from an agent shell binds to a
    short-lived pid unless `SBG_SESSION_PID` is set.

## The three changes that would most improve the likeness next round

1. Reshape the basin: an oval bowl from a curve, not rectangles; north and east walls 15 m high with a mid
   ledge; the bluff a separate crag at +15; the bed at -10 (findings 1, 2, 10).
2. Take the Smuggler's Stair and the zigzag out of the water and fold them against the north-east wall, then
   put the tier of red-roofed houses on the mid ledge (findings 3, 8, 11).
3. Spend the spare 130k triangles on real cliff geometry and quay-edge dressing: strata, clefts, boulders,
   vines, a lantern post every 3 m, a narrower curved promenade, a dressed sea wall with rock and falls at
   its foot; remove the turquoise shards and roof the grotto (findings 4, 5, 7, 9, 14).
