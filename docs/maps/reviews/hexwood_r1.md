# Hexwood Carnival: adversarial review, round 1

Target: `docs/maps/codex/hexwood.png`. Build: `build/v3/assets/glb/hexwood.glb` (built 15:51), seen in the game
on the scratch overlay. Screenshots (mine): `/tmp/claude-1005/s/946835803444/scratchpad/review-hexwood/r1/`.

* Matching aerial (sheet viewpoint, portrait): `r1/a1_sheet.jpg`. Side by side with the sheet:
  `/tmp/claude-1005/s/946835803444/scratchpad/review-hexwood/m/side.jpg`.
* Other aerials: `a2_east.jpg`, `a3_west.jpg`, `a4_down.jpg`, `a5_north.jpg`, `a6_hill_close.jpg`,
  `a7_south_close.jpg`, `a8_ravine.jpg`.
* Eye level, 35 shots `e01_gate_in.jpg` .. `e35_scale_third.jpg` (both gates, the Midway, ravine floor, covered
  and rope bridge, manor, West Ledge, Mile, Brim Alley, all five stairs, Shelf, Yard, postern, Hill, wheel, stage, moon).
* `__nk.world.reach()`: no hexwood mark unreachable (6118 cells).

Sheet positions below are fractions of the sheet (x from the left, y from the top). World coordinates are Blender
metres (x east, y north).

## Scores

| | score | why |
|---|---|---|
| Silhouette and landmarks | 4 | The wheel is edge-on from the south (a pink stick in `a1_sheet.jpg`), the manor is in the wrong corner and low, no big moon, the stage is a hut. |
| Terrain and verticality | 6 | 0 to +26 m is real and walkable, but it is five rectangular shelves and one ruler-straight trench; the sheet is a lumpy hill with a wandering ravine. |
| Layout fidelity | 4 | Spine, Hex Cross, Mile row and hilltop wheel are there; manor, ravine course, bridges count, tree circles, west-side houses and the stage bowl are not where or what the sheet shows. |
| Architecture and density | 3 | 11 pastel LanternTown houses with red tile roofs against about 25 crooked purple-striped houses on the sheet; reads as the Hub with tents. |
| Materials and colour | 4 | Roofs terracotta, walls cream/rose, tents red and white; the sheet has no red-and-white and no terracotta anywhere, everything is violet/magenta stripe with orange windows. |
| Light and mood | 5 | Lantern pools and garlands on the Midway are good; no visible mist at all, stairs unlit, the fall is a blown-out slab, green light spills over roofs. |
| Eye-level richness | 6 | Hex Cross, the Midway and the Mile are dressed; the Hill, the Shelf, every stair, the ravine floor and the rim are bare. |
| Walkability and scale | 7 | Everything reachable, stairs climb, widths fine; cobble texture smeared over vertical terrain faces, a foliage clump you can stand inside. |

## The modeller's three admissions, checked

* "Hill sparser than the sheet": true and understated. `a6_hill_close.jpg`: the 36 x 32 m top holds the wheel, a
  3-row seat bowl, two small tents, a moon seat and three trees; half of it is dark lawn. The sheet packs the same
  top with a full stage house, a seating bowl, three big tents, a carousel-roofed pavilion and lamp rings.
* "Waterfall reads as flat slabs": true. `e13_falls_foot.jpg`, `e11_ravine_north.jpg`: two or three opaque
  pale-green planks, emissive clipped to white, no motion, no spray, hard rectangular bottom edge.
* "Long stair dark and bare": true, and so are the other four. `e23_longstair.jpg`, `e21_weststair.jpg`,
  `e32_east1.jpg`, `e29_grandstair.jpg`: black treads between black walls, lamps that light nothing.

## Findings, most damaging first

1. **SYSTEM. The Violet Wheel is edge-on to every view that matters.** Sheet: the wheel faces south, a full
   circle about a third of the sheet wide at (0.40, 0.13), the land's signature. Build: axle (-77, 88), radius 18,
   plane north-south, so from the sheet viewpoint (`a1_sheet.jpg`), from Hex Cross (`e02_cross_north.jpg`), from
   the Midway (`e06_midway_mid.jpg`, `e35_scale_third.jpg`) and from the park picture's south viewpoint it is a 2 m
   wide vertical pink bar. It only reads as a wheel from the Court (`a2_east.jpg`). The modeller kept the plane
   because `web/src/rides/ferris.js` hard-codes it (`wheel.rotation.x = theta`, tori `rotation.y = PI/2`). Needs:
   ferris.js to honour the `yaw` of the `ferris_wheel` DYN / `ferris` RIDE mark (wrap wheel, lights and gondolas
   in a yawed group; boarding and camera offsets rotated the same way). Then the modeller turns the captured
   geometry 90 degrees so the plane runs east-west and moves the boarding platform to the south side.

2. **ASSET. The houses are the wrong town.** Sheet (crop 0.15..0.80 x 0.27..0.42 for the Mile row, 0.60..0.88 x
   0.45..0.70 for the east cluster): every building is a leaning timber house with a tall swept purple roof in
   light/dark violet stripes, curled or witch-hat ridge, finials, orange-lit windows on every floor, striped
   awning at street level. Build: `house_stone_rose`, `shop_perfume`, `townhouse_mint`, `townhouse_rose`,
   `house_timber_herringbone`, `shop_keepsakes`, `shop_tailor_harlequin`, `townhouse_blue`, `townhouse_cream`
   straight from the Hub catalog with terracotta roofs and cream/pink plaster (`e18_mile_east.jpg`,
   `e19_mile_west.jpg`, `e07_midway_back.jpg`, `a7_south_close.jpg`). Needed: a Hexwood house kit, 5 variants,
   footprints about 7x8, 9x8, 6x7, 8x10 (shop with awning) and 10x9 (double gable), 11 to 15 m to the ridge, walls
   leaning 3 to 6 degrees, jettied upper floor, steep concave roof in two-violet stripes with a bent tip, emissive
   orange windows, dark timber on plum plaster, 2.5k to 4k triangles each, blank back and sides allowed. They go
   on the Mile (y 48.6 fronts), the east side of the Midway (x -44, y -19..22), the West Ledge and the Manor Rise.

3. **MODEL. Until that kit exists, the density is half the sheet's.** Sheet: about 25 buildings and 12 tents.
   Build: 11 BUILDING marks, 6 tents. Missing by position: (a) the west flank (sheet 0.03..0.22 x 0.44..0.82):
   three large buildings stacked down the west edge (round striped pavilion with a tree through it, a witch-hat
   tower house, a big striped hall); the build has one `tower_house_slate` at (-95, 33), one tent at (-92, 25) and
   empty grass from y -16 to 19 west of x -90 (`a4_down.jpg`, `a3_west.jpg`). (b) the east cluster (sheet 0.60..0.88
   x 0.45..0.70) is six houses round a yard; build has two houses and a blank 18 m of rim wall between y 24 and
   40 east of x -44 (`e07_midway_back.jpg` right side shows the Court bastion instead). (c) the Mile has a 12 m
   bare end at x -62..-54 and nothing on its south side. Add at least 8 more house plots and 6 more tents/booths.

4. **MODEL. The manor is in the wrong place and has no crag.** Sheet (crop 0.58..0.80 x 0.00..0.22): the manor
   stands on the highest rock at the north-east corner, green-lit windows, bare trees, the moon behind it, a
   switchback stair and an arched bridge climbing to it, a green fall under it. Build: the manor front sits at
   (-86, 1.6) in the south-west on a +12 shelf, lower than the Mile houses' roofs, violet-lit, invisible from the
   Midway north of y 15; the north-east corner is the cobbled Postern Yard with two benches (`e30_yard.jpg`,
   `e31_postern_in.jpg`). Either move the manor to a new +28..30 crag over the bastion at about (-58, 92) (the
   hill there is already +26; the east stair's second flight becomes its approach) and put the West Ledge houses
   where it was, or, if the ride marks must stay, raise the Manor Rise to +16 with a real rock crag under it,
   add the manor's rear mass and towers (it is a front and one turret now, `a3_west.jpg`), and switch its windows
   to poison green. The first is what the sheet shows.

5. **MODEL. The ravine is a drainage trench.** Sheet (crop 0.05..0.42 x 0.40..0.80): a ravine 10 to 20 m wide
   that wanders, widens into misty bowls, with rock ledges, a path and stairs clinging to its sides, three bridges
   over it. Build: a slot of constant 6 m floor width, walls at a constant 9:1 batter, centre line wobbling only
   1.6 m, dead straight south to north for 47 m (`a4_down.jpg`, `a8_ravine.jpg`); from above it reads as a canal.
   Make the width vary 6 to 16 m (two bowls, at y 0 and y 28), swing the centre line by 6 m or more, break the
   walls into 2 or 3 stepped ledges with boulders and dead trees on them, and let the east rim's fence follow.

6. **MODEL. One waterfall where the sheet has four, and the land has no outer cliff.** Sheet: a tall fall
   off the west cliff at (0.07, 0.27), twin falls on the far north-west crag (0.10, 0.09), a fall under the stone
   bridge (0.33, 0.53), a green fall under the manor (0.67, 0.19); the whole west and north edge is a rock
   escarpment dropping into fog. Build: one 10 m fall at (-74, 37), and the west and north edges are a plain
   park wall with a row of cone pines (`a3_west.jpg`, `a5_north.jpg`). Add rock outcrops and falls outside/over
   the west rim at y 40..70 and at the north-west corner, and a fall from the Shelf (+18) or the Hill down the
   cliff behind the Mile.

7. **MODEL. The fall itself.** `e13_falls_foot.jpg`: 7 ribbons merge into 2 or 3 flat planks 1.5 m wide with
   straight edges; `hex_fall` is near-white with emission 1.1 so it clips. Use 14 to 20 ribbons 0.2 to 0.5 m wide
   at staggered depths (0.3 m apart in y), taper each to a point, darker base colour (#3fae6a) with lower
   emission, a rock lip that splits the flow, 3 rock shelves it breaks on, and a white foam ring in the pool
   instead of white leaf clumps.

8. **LIGHT. No mist is visible anywhere.** The sheet's most consistent feature is violet-white ground fog
   filling the ravine, lying on every cliff foot and drifting between houses. The manifest has 11 `mist`
   emitters; none of them shows in any of 43 screenshots, including from the ravine floor (`e11_ravine_north.jpg`,
   `e12_ravine_south.jpg`) and looking down into it (`a8_ravine.jpg`). Needed: fog volumes or dense soft-particle
   cards that actually read from 5 to 100 m: a fog bed filling the ravine to about +2, fog banks along the
   Shelf and the cliff feet, and a fog sea outside the west and north rim hiding the flat ground beyond.

9. **MODEL. Tents are red and white.** Sheet: every tent and awning is violet/magenta stripe with gold trim.
   Build: the four biggest tents, (-62, 12), (-92, 25), (-48, 37) region, (-41, 30) swing canopy, and the stall
   awnings are `velvet_red`/`cloth_white` (`a4_down.jpg`, `a1_sheet.jpg`), the Revue's colours. Switch to
   `velvet_purple` with magenta or lilac, gold scallop and bulb rim; keep red for pennants only.

10. **MODEL. Gallows Hill is an empty lawn with a hut for a stage.** Sheet (crop 0.15..0.40 x 0.15..0.26): a
    stage house with a gold proscenium about 12 m wide, red curtain, footlights, and a stone seating bowl of 6
    or more rows falling towards it, beside the wheel; right of the wheel three large striped tents (0.50..0.60 x
    0.15..0.25) and a ring road of lamps round the hill top. Build: the captured paper-star stage is about 4 m
    wide, the bowl is 3 rows 1.6 m deep (`e25_stage.jpg`, `a6_hill_close.jpg`); the north half and the west third
    of the top are unlit grass. Build a 12 m proscenium shell round the captured stage, 6 rows, three 5 m tents
    east of the wheel, a paved ring path with lamps every 6 m, and fence the whole lip with lantern piers.

11. **LIGHT. The stairs and cliff faces are black.** `e23_longstair.jpg`, `e21_weststair.jpg`, `e32_east1.jpg`:
    `stair_lamps` posts exist but carry no light, and the land is at its 30-light budget. Needed: lamp glow that
    lights treads and cheek walls without a real light each (baked or vertex light pools, or a cheap
    non-shadowing light type), plus the sheet's warm rim light on cliff tops. Modeller's part now: emissive tread
    nosing or lantern bollards every 3 m on both cheeks, pennant/bulb strings overhead along each flight, a
    lit landing niche half way up each of the two long flights.

12. **MODEL. Terrain steep faces wear stretched cobble.** `e30_yard.jpg` (cliff at x -62.5, y 60..72, and the
    bastion face at y 77.6), `e08_top_to_mile.jpg` (wedge left of the broad steps at about (-67, 42)): vertical
    terrain shows through or beside the rock faces with the cobble texture pulled into streaks and black
    triangles. Cover every terrain step with `rock_face` or `retain` walls end to end, or make the rock
    material rule win there (the slope test uses a 1 m baseline and misses these).

13. **MODEL. The terraces are rectangles.** `a4_down.jpg`: the Shelf, Hill, Yard and Manor Rise are axis-aligned
    boxes with straight fences; the sheet has no straight edge inside the land, its paths curl round rock
    knuckles. Curve the Hill's south and east lips (scallop them 3 to 5 m), let the Shelf taper, add 2 or 3 rock
    buttresses that push out through the fence lines, and bend the long stair into a dog-leg with a landing.

14. **MODEL. The south gate is not the sheet's gate.** Sheet (crop 0.25..0.85 x 0.84..0.98): a wide gatehouse
    on the south wall, two pairs of striped-spire turrets, an iron arch with a gold star, flanking banners, a
    spiked wall with lantern piers and pumpkins running the full width. Build: the Witch Walk gate at (-64, -20)
    is the old 3.4 m entrance arch between two red turrets (`a7_south_close.jpg`, `e04_witchwalk_in.jpg`), and
    the rest of the south edge is plain rim. Widen it to a four-turret gatehouse (inner pair 8 m, outer pair 6 m),
    iron arch 6 m high with the hex star, and dress the inner face of the whole south and east rim with lantern
    piers every 6 m and iron spikes.

15. **MODEL. Three tree circles on the sheet, bare trees too thin.** Sheet: lamp-ringed round plazas with a
    thick twisted tree at (0.46, 0.47), (0.68, 0.46), (0.55, 0.68), (0.70, 0.79), each trunk 1.5 to 2 m thick with
    a glowing hollow and 10+ lanterns. Build: two (Hex Cross, hat tree); trunks are 0.4 m square-section sticks
    (`e30_yard.jpg`, `e31_postern_in.jpg`). Add two circles on the Midway (y 18 and y 30, either side), give all
    signature trees a 1.2 m+ gnarled trunk with roots, a lit hollow, and 8 to 12 hanging lanterns.

16. **MODEL. The Midway is a 12 m wide empty cobble field.** `e06_midway_mid.jpg`, `e35_scale_third.jpg`,
    `e07_midway_back.jpg`: between booths the floor is open for 10 to 14 m. Sheet: the spine is about 5 m wide,
    lined both sides with lamp posts every 4 m and hanging banners, with booths hard against it. Narrow the walk
    to 6 m with kerbs, planters, pumpkin piles, barrels and a second row of booths; put the sheet's pennant banner
    poles down both sides from Hex Cross to the Mile.

17. **LIGHT. Green light pollution on the Shelf.** `e22_shelf.jpg`, `e28_hill_south.jpg`: the single #62ff7a
    light at (-82, 64, +20) paints the whole graveyard lawn and the Mile houses' roofs and gables acid green.
    The sheet uses green only as small glows in hollows, windows and water. Needed: green confined to
    emissive props (grave lanterns, wisps) or a light that does not reach the houses below.

18. **SYSTEM. No full moon.** Sheet: a huge full moon low in the north behind the wheel and manor, the anchor
    of the skyline. The game's sky has a small crescent high in the east (`e16_rise_east.jpg`). Needs a sky
    feature: a large full moon disc with glow fixed low over the park's north-west.

19. **MODEL. Brim Alley nook and house flanks are blank plaster.** `e20_alley.jpg`: two 9 m flat pastel walls
    and a flat grey back wall. Hang shop signs, shutters, a lit window pair, vines and a string of hats; face
    the back cliff with `rock_face`.

20. **MODEL. Foliage clump you can walk into at about (-66.5, 27) on the ravine's east rim.** `e09_rim_falls.jpg`:
    the camera stands inside a planter of 1 m flat yellow-green leaf quads against a retaining wall. Give it a
    collider and shrink the leaves (they are bright lime, unlit; nothing on the sheet is that colour).

## The three changes that would most improve the likeness next round

1. Turn the wheel to face south (finding 1; if ferris.js cannot be changed in time, say so and at least move
   the axle so the wheel is seen three-quarter from the Midway).
2. Re-skin and double the buildings: purple striped roofs, plum walls, orange windows, purple tents; fill the
   west flank, the east cluster and the hill (findings 2, 3, 9, 10).
3. Make the ravine and the edges into rock: a wandering, widening ravine with ledges and better falls, a west
   and north escarpment with falls, and fog that shows (findings 5, 6, 7, 8), with the manor on a real crag (4).
