# Velvet Circuit (`circuit`): adversarial review, round 3 (final)

Target: `docs/maps/codex/circuit.png`. Build reviewed: `build/v3/assets/glb/circuit.glb` of Dec 10 17:59
(`blender/scripts/build_circuit.py`, `circuit_parts.py`, `asset_circuitblock.py`), served with
`tools/overlay_server.py build/v3 8874 build/websnap/web`. All screenshots are mine, in
`/tmp/claude-1005/s/946835803444/scratchpad/review-circuit-r3/r3/` (called `r3/` below; contact sheets in `r3/m/`).

* Matching aerial: `r3/aer_sheet.jpg` (portrait 720x1280, camera (69, -52, 108) looking at (69, 40, 8), the same
  as rounds 1 and 2). Sheet and build side by side: `r3/cmp_sheet_vs_build.jpg`.
* Other aerials: `r3/aer_east.jpg`, `aer_west.jpg`, `aer_top.jpg`, `aer_top_close.jpg`, `aer_east_close.jpg`,
  `aer_west_close.jpg`, `aer_yard.jpg`, `aer_yard_low.jpg`, `aer_yard_floor.jpg`, `aer_roofs_low.jpg`,
  `aer_stage.jpg`, `aer_stage_top.jpg`, `aer_stage_west.jpg`, `aer_square.jpg`, `aer_loop.jpg`, `aer_falls.jpg`,
  `aer_cliff_south.jpg`, `aer_cliff_face.jpg`, `aer_grid_north.jpg`, `aer_tunnel_N.jpg`, `aer_tunnel_S2.jpg`,
  `aer_canyon.jpg`, `aer_coaster_side.jpg`, `aer_north_half.jpg`, `aer_south_half.jpg`, `aer_south_low.jpg`.
* Eye level: `r3/eye_01_hubgate_in.jpg` to `r3/eye_94_bus.jpg` (94 shots). Shots 14, 26, 28, 31, 46 to 49, 52
  and 56 reuse round 2's standing points, which now lie inside new walls; ignore those frames.
* System A/B (same seven views each): `r3/ab_on_*.jpg` (default), `r3/ab_nobake_*.jpg` (`?matbake=0`),
  `r3/ab_nomat_*.jpg` (`?mat=0`); side by side in `r3/m/ab_A.jpg`, `r3/m/ab_B.jpg`.
* Far versions, automatic culling: `r3/far_*.jpg` (`r3/m/far_0.jpg`, `far_1.jpg`).
* `node tools/check_park.mjs 8874 --lands circuit`: 0 unreachable marks, 0 console errors, 6414 walkable cells.
  One frame, triangles / draw calls: gate 1031k / 423, centre 799k / 298, top 1104k / 430, aerial 815k / 338
  (round 2: aerial 1817k / 2172).
* Note for whoever screenshots next: the shared Chrome's GPU process lost its contexts twice during this
  session (several land tabs plus the training job). After a loss Chrome refuses WebGL to that origin ("Web
  page caused context loss and was blocked"), and after the second loss to every origin for about two
  minutes. Loading `http://localhost:8874/` instead of `127.0.0.1` gets past the first; the second only
  passes with time. Check `renderer.getContext().isContextLost()` between batches or the shots come out white.

## Verdict in one paragraph

At street level this is now the sheet's district and the best it has been: canyon, three bridges, galleries,
stage under a skinned truss shell, wet asphalt, a real cliff with falls, a loop and a helix, braced steel 30 m
high. Next to the sheet from the sheet's own viewpoint it is still the wrong colour and the wrong brightness.
The sheet is a gold picture with magenta accents (mean colour of the land's area R 134, G 87, B 125); the
build is a magenta and violet picture with gold dots (R 93, G 53, B 97), about 70 percent as bright, and every
flat roof is still a near-black rectangle with a dotted outline. The new shared systems do little for that
view: with the material library switched off the aerial is indistinguishable (`r3/m/ab_B.jpg`, third row).
What remains is mostly light and glass, not geometry: black roofs, two thirds of all lit glass folded into one
blown-out white-pink material, too little warm light, black blob trees on the skyline, and a stage whose
front is hidden behind the cafe's trees.

## Scores

| aspect | r1 | r2 | r3 | why |
|---|---|---|---|---|
| silhouette and landmarks | 4 | 5 | 7 | Loop (12 m, over Puddle Square), helix, two 30 m steel grids, broken heart, halo towers, skinned stage shell, cliff and falls all read. No nested standing arches; cliff trees are black stacked blobs; cave mouth is a 5 m ring. |
| terrain and verticality | 6 | 7 | 8 | +4 / +8 / +12 / +10 / +16 all in use, canyon with three bridges, a continuous 22 to 32 m east cliff. |
| layout fidelity | 5 | 6 | 7 | Quarters are right. The loop stands where the sheet has the cafe plaza; the cafe terrace sits on the stage's centre line, so Soundcheck Square is not an open square. |
| architecture and density | 3 | 6 | 7 | Circuit blocks everywhere, no LanternTown houses left, backs dressed. Ground floors are white grids; roofs are bare. |
| materials and colour | 4 | 5 | 5 | Brick is right at 5 to 30 m. Roofs black, glass white-pink, steel covered in leopard-spot chipping, brick turns to wedges within 2 m, cream Court wall on the ramp. |
| light and mood | 5 | 6 | 6 | Street level is rich; beams, haze and shafts now exist. From above: 70 percent of the sheet's brightness, magenta where the sheet is gold, roofs unlit, big signs still light nothing. |
| eye-level richness | 5 | 7 | 8 | Canyon, Beat Street, galleries, yard under the steel, station, Ledge are dense. Weak: stage frontage, ramp west side, Amp Hall face at the gate. |
| walkability and scale | 7 | 7 | 7 | 0 unreachable, stairs and decks walk. The stage cannot be seen whole from any point of the square (`r3/eye_91_stage_from_sq_W.jpg`, `eye_10`, `eye_61`). |

## The new shared systems, judged on this land

**Material library (`docs/materials/AUTHORING.md`).** `r3/m/ab_A.jpg`, `ab_B.jpg` (left: on, right: `?mat=0`).
* `brick_circuit`: the one clear gain. Without it walls are flat maroon and orange; with it they are violet
  coursed brick with stone bands (`ab_on_gate.jpg` against `ab_nomat_gate.jpg`). It fails close up: within
  about 2 m, and on any wall seen at a grazing angle, each brick is shaded as a tilted wedge with a black
  triangular shadow, so the wall reads as louvres or roof shingles (`r3/eye_86_neon_row_back.jpg` left third,
  `eye_91_stage_from_sq_W.jpg` left third, `eye_92`, `eye_31`, `eye_48`). The relief and joint darkness are
  about twice too strong at that range.
* `paintmetal_*` (coaster legs, columns, rails, benches; 85k triangles, the land's largest family): every
  member is covered in 0.3 to 0.6 m chipped patches with bright serrated edges. On a cyan-lit column it is a
  leopard print (`ab_on_yardblk.jpg`, `ab_on_blvd.jpg`, `eye_06_blvd_mid_north.jpg`, `eye_79`). The sheet's
  steel is clean and dark with light only on its edges. Wear 0.25 is wrong for this land.
* `slate_circuit` (all flat roofs): no slate pattern and no colour can be seen from any aerial; roofs render
  about #0c0816 (`r3/aer_yard_floor.jpg`, `aer_top_close.jpg`). The palette says #5c5080 and the family carries
  "self 0.12"; neither survives, because nothing lights an up-facing surface here. The table's own entry
  "roofs black-maroon from the air: any roof family" is not true for this land.
* `asphalt`: good (cracks, puddles, reflections: `r3/eye_78_asphalt_feet.jpg`). On the Postern Ramp the wet
  layer still smears into oil-slick marbling (`eye_32_ramp_foot.jpg`).
* `glass` on `circuit_gloss` (decks, grand stair, stage skin): reads as dark glossy plate; acceptable.
* `rock_circuit`: strata and facets are there (`aer_cliff_south.jpg`), but near any lamp or tube the face
  breaks into gold and pink sparkle noise (`eye_71_ledge_to_tunnel.jpg`, `eye_69`), and the whole cliff is so
  dark that it merges with the sky from the sheet viewpoint.
* `foliage_pine`: black. See finding 6.
* From the air the library changes nothing visible (`ab_on_roofs.jpg` against `ab_nomat_roofs.jpg`): its
  author's rating of this land as among the weakest is correct, and the cause is light, not pattern.

**Baked contact shading.** The data is in the GLB (brick: mean occlusion 0.72, half the vertices under 0.8).
On screen `?matbake=0` differs only in where the paint chips fall and a slightly lighter gallery soffit
(`ab_on_*` against `ab_nobake_*`). No wall foot, reveal or corner reads darker. On surfaces this dark, lit by
unshadowed neon, the bake buys nothing; it does no harm.

**Wall normals.** No wall lit from the wrong side, no black or inverted face in about 130 frames. Passed.

**Far versions.** Neighbours seen from inside (through both gates, from the High Wire, the station and the
balcony: `r3/m/far_0.jpg`) hold up; no holes, no wrong colours. The Circuit seen from outside is weaker: from
the Court (`far_from_court_high.jpg`) and the Lagoon (`far_from_lagoon.jpg`) it is one pink track line, the
heart, two halo towers and a row of black blob trees; the 30 m steel grids and every lit window are gone, so
the land's signature mass disappears exactly where it should dominate the skyline. In forced aerials the
cross-fade leaves a visible stipple on roofs and rock (`aer_sheet.jpg`, lower third and right edge).

**The `static_circuit_gloss` "not valid" warning.** Investigated in the GLB: 3581 vertices, 2205 triangles,
no NaN, no index out of range, normals unit length. Nothing glossy is missing on screen: the grand stair,
the decks, the crown boards and the stage skin all draw, the skin from above and below (`aer_stage_top.jpg`,
`eye_62_stage_under_up.jpg`). The warning has three causes, all harmless but worth one line each:
1. `stage_dress()` (`build_circuit.py`, the `nk.add(..., [[0, 1, 2, 3], [3, 2, 1, 0]], GLOSS)` loop) adds each of
   ten skin quads twice with opposite winding on the same four vertices. Blender's validation rejects faces
   that share all vertices and drops one of each pair. `cp.stage_shell` already skins the shell
   (`circuit_parts.py`, "roof skin, dark, between the ribs"), so delete the loop in `stage_dress()`.
2. Degenerate triangles on the line x 56.0, y 29.5 to 33.2, z 8.0 (the west edge of the stair landing deck
   where it meets the gallery): a zero-width side strip.
3. Bevel slivers on a 5.0 x 2.8 m box at x 45.3 to 50.3, z 13.4 to 16.2, y 23.07 (a board on the Stack's
   south face): bevel larger than the box edge allows.

## Earlier findings, verified

Round 1:

| # | finding | status | evidence |
|---|---|---|---|
| 1 | Dark from above, no gold beading | **partly** | Beads are gold and everywhere; roofs still black, land still 70 percent of the sheet's brightness. Finding 1. |
| 2 | Wrong building stock | **fixed** | All Circuit blocks (`eye_02`, `eye_13`, `eye_65_cafe_front.jpg`). |
| 3 | Block kit | **fixed** | |
| 4 | Coaster supports and loop | **fixed** | Loop over Puddle Square, helix at (89.5, 51), braced bents, two 30 m grids (`aer_loop.jpg`, `eye_68_helix.jpg`, `aer_grid_north.jpg`). No nested arches. |
| 5 | Stage shell | **fixed** | `eye_62`, `aer_stage_west.jpg`. Hidden from the square: finding 4. |
| 6 | Stage beams | **fixed** | Short cyan and magenta cones. New: orange hairline fans, finding 14. |
| 7 | Wet ground, puddles | **fixed** | |
| 8 | Neon lights nothing | **partly** | Yard haze and cyan shafts exist (`eye_74_grid_north.jpg`). Signs still wash no wall: finding 8. |
| 9 | Blank panels | **fixed** | |
| 10 | Hub gate board | **fixed** | |
| 11 | Boulevard not a canyon | **fixed** | Three bridges (`eye_80_blvd_canyon_up.jpg`). |
| 12 | Yard empty | **fixed** | Blocks, catwalks, steam, lamps (`aer_yard_low.jpg`). |
| 13 | Stair head looks at backs | **fixed** | |
| 14 | Rock | **fixed** | Continuous cliff (`aer_cliff_south.jpg`). Trees: finding 6. |
| 15 | Waterfall | **partly** | Falls now drop from the crest with mist (`aer_falls.jpg`). Finding 11. |
| 16 | Postern Ramp | **partly** | East side dressed; west side: finding 9. |
| 17 | Banners, blossom | **fixed** | |
| 18 | Cellar pocket, the Gap | **fixed** | |
| 19 | Signs not reaching the renderer | **fixed** | |
| 20 | Tunnel mouth | **partly** | Finding 10. |

Round 2:

| # | finding | status | evidence |
|---|---|---|---|
| 1 | Roofs and yard floor black | **partly** | Yard floor is lit and hazed; skylights and tube rings added; roof decks themselves still black. |
| 2 | Coaster a line, not a forest | **fixed** | From inside and above. Lost again in the far version (see systems). |
| 3 | Three LanternTown houses | **fixed** | |
| 4 | Waterfall a floating pagoda | **fixed** | Pagoda gone. Remaining: finding 11. |
| 5 | East cliff sawtooth pencils | **fixed** | |
| 6 | Every lit window the same pale pink slab | **not fixed** | Cause found: finding 2. |
| 7 | Block backs, retaining walls dead | **fixed** | `eye_86_neon_row_back.jpg`, `eye_73`. Stage's north flank is road cases against bare wall (`eye_51`): acceptable. |
| 8 | Yard lacks its middle layer | **fixed** | Catwalks, steam, third bridge. |
| 9 | Stage shell without roof | **fixed** | |
| 10 | Beams and haze wrong | **fixed** | |
| 11 | Lava-crack veins on wet ground | **partly** | Gone from decks and squares; marbling on the ramp (`eye_32`). |
| 12 | Beads white, not gold | **fixed** | |
| 13 | Ramp's west side a blown-out cream wall | **not fixed** | `eye_32_ramp_foot.jpg`, `eye_33_ramp_mid_down.jpg`. Finding 9. |
| 14 | First view half blank | **partly** | Left side strong; Amp Hall's north face is still brick, one lit window and one dark arch (`eye_02_beat_street.jpg`). |
| 15 | Blossom | **fixed** | |
| 16 | Draw cost | **fixed** | 815k / 338 aerial; far version current. |

## Findings, most damaging first

1. **MODEL + LIGHT. Every flat roof is a black rectangle; the sheet's are lit lavender slate.** About 20 block
   roofs, the Stack, the depot and the viaduct canopy flanks render near #0c0816 with one 2.8 m skylight and
   one tube ring each (`r3/aer_yard_floor.jpg`, `aer_top_close.jpg`, `aer_sheet.jpg`). Sheet: roofs about
   #6a5c8c, lighter than the streets, with units casting soft shapes. The material cannot fix this alone
   (see systems). Do in `roof_lights()`: lay one flat glow card per roof with the call `yard_lamps()` already
   uses, `L.glow_card((cx, cy, rz + 0.05), 0.0, 0.8 * (x1 - x0), 0.8 * (y1 - y0), color="#8a78c8",
   intensity=0.5, flat=True)`; add a second skylight on roofs longer than 10 m; give each HVAC box a 0.3 m
   amber `L.glow` on its side. And SYSTEM, finding 5.

2. **MODEL. Two thirds of the land's lit glass is one blown-out white-pink material.** `FOLD` in
   `build_circuit.py` maps `circuit_window_rose` and `circuit_cafe_glow` to `window_warm`, which the runtime
   draws at emissive 3 (`surfaces.js`). Result: 1596 triangles of `window_warm` against 121 amber, 59 magenta
   and 32 cyan; every ground-floor shopfront is a white 3 x 3 grid round a black door, and most upper windows
   clip to white (`eye_86_neon_row_back.jpg`, `eye_77_brick_close.jpg`, `eye_25_yard_from_stair.jpg`,
   `eye_09`, `eye_58`). Sheet: small-paned windows, about half amber and half magenta, ground floors showing a
   darker interior with awnings. Do: delete both entries from `FOLD`; fold `circuit_window_rose` into
   `circuit_window_magenta` and `circuit_cafe_glow` into `circuit_window_amber` (emissive 1.3 to 1.4, as
   `asset_circuitblock.WIN` defines them); set the window mix to 45 percent amber, 40 magenta, 15 cyan; and
   build the canyon's, Beat Street's and the yard's ground floors at lod 0 so the kit cuts its deep lit
   interiors (`_recess` with `INTERIOR`) instead of the flat `_strip`.

3. **MODEL. The sheet is gold; the build is magenta.** Mean colour of the land from the sheet viewpoint:
   sheet R 134 G 87 B 125, build R 93 G 53 B 97. The sheet has a street lantern about every 4 m on both kerbs
   of every street, on every gallery and along the whole east and north wall cap, each with a visible warm
   pool on wet ground. The build has lamps at `lamp_spacing` 8.0 and 3 m pools at intensity 0.6 to 0.7 that
   do not register from above (`aer_canyon.jpg`, `aer_roofs_low.jpg`). Do: `lamp_spacing` 8.0 to 4.5; ground
   `glow_card` under every lamp 3.0 to 5.0 m at intensity 1.0; a 0.35 m lantern with an amber `L.glow`
   (size 1.2, intensity 1.0) every 6 m on the wall cap along x 100, y -22 to 104 and along y 104, x 44 to 100;
   every fourth parapet bead enlarged to a 0.3 m lantern.

4. **MODEL. The stage cannot be seen from its own square.** The cafe terrace (`cafe_terrace` 4.4) reaches
   y 3.2 and its two blossom trees stand at (75.2, 3.4) and (83.2, 3.4), on the stage's centre line
   (`stage_y` 3.6); with the back row of umbrellas they hide the shell from the square, from the east gallery
   and from Beat Street's axis (`r3/eye_91_stage_from_sq_W.jpg`, `eye_93_stage_from_gallery.jpg`,
   `eye_10_soundcheck_stage.jpg`, `eye_61_stage_front.jpg`, `aer_stage_west.jpg`). Sheet: an open wet square
   in front of the shell, the cafe off to the south-west. Do: delete both trees; `cafe_terrace` 4.4 to 2.4
   and keep only the front row of three umbrellas; leave x 69 to 84, y 1.5 to 13 clear and cover it with
   `nk.wet_ground` (amount 0.9, puddle) so the beams reflect.

5. **SYSTEM. No light reaches up-facing surfaces in this land.** Roofs, deck tops and catwalks receive only
   the dim night ambient; the Hub and Court next door read bright because their stone is pale. A per-land
   top fill is needed: a hemisphere or broad directional, violet #8a78c8, intensity about 0.25, weighted to
   normals within 30 degrees of up, limited to the circuit's zone rectangle; or raise the `self` of the
   roof families to about 0.4 where the land's palette luminance is under 0.15. Without it finding 1 is a
   workaround per roof.

6. **ASSET. The cliff's trees are black stacked hexagons and they own the skyline.** `tree("pine", ...)` on
   the ledges and crest draws three or four black blobs on a stick; from the Lagoon and the Court they are
   the land's most visible outline (`r3/far_from_lagoon.jpg`, `far_from_court_high.jpg`, `aer_cliff_south.jpg`,
   `aer_east_close.jpg`). Sheet (crop x 840..953, y 100..1300): slender dark-green conifers and pink blossom
   on the ledges. Needed: a conifer style for the garden kit's `pine` (5 to 7 stacked cone tiers, 6 to 10 m,
   about 180 triangles, `foliage_pine` lifted to about #2e4a40 with a cool rim), and the crest line cut from
   24 trees to 12 with 6 blossom trees between.

7. **SYSTEM. `paintmetal` chipping is wrong for the Circuit.** See systems. Set wear for the Circuit's
   `paintmetal_midnight`, `_violet`, `_chrome` and `_steel` to about 0.05 and shrink the patch size to under
   0.1 m, in `table.json`. MODEL fallback if the table is not changed: name the coaster and trestle steel
   with the wear parameter, `__w05`.

8. **LIGHT. The big signs still light nothing.** The bolt and heart on Cartridge Heart's west face (71, 17 to
   27), the guitars, the 10 m Broken Heart (89.5, 62.5, 44) and the stage's name arch bloom but leave their
   walls and the ground as dark as elsewhere (`eye_13_bolt.jpg`, `eye_18_footbridge_N.jpg`,
   `aer_stage_top.jpg`). Sheet: a magenta or amber wash 1.5 times the sign's size on the wall and a streak on
   the wet street below. The land script can place it with the existing calls: behind each sign
   `L.glow_card` on the wall, 1.5 times the sign's width and height, the sign's colour, intensity 0.5; below
   it `L.pool` r 4, intensity 0.6. If cards on walls show as rectangles, the light module needs a soft-edged
   wall wash.

9. **MODEL. Postern Ramp's west side and the gate's right-hand wall.** (a) The Court's cream ashlar wall
   along x 44.0, y 42 to 64 clips to near white beside the dark ramp (`eye_32_ramp_foot.jpg`,
   `eye_33_ramp_mid_down.jpg`); unchanged since round 2. Face it with a 0.3 m skin of `brick_circuit_dark`
   from the ramp surface to +6 m, keeping the screens and banners. (b) Amp Hall's north face on Beat Street
   (x 34 to 41, y 0.6) is the first wall a guest sees and holds one lit window and one dark arch
   (`eye_02_beat_street.jpg`, `eye_53_gate_first.jpg`): hang a 6 m neon guitar from `asset_neonsign` on it
   and light both arches.

10. **MODEL. The cave mouth.** Sheet (crop x 760..880, y 600..760): a cave about 12 m across glowing magenta
    from inside, the track leaving it on a trestle. Build: at the south portal (96.6, 19.5) a 5 m pink-rimmed
    rock arch seen only from behind the stage (`aer_tunnel_S2.jpg`, `eye_60`); at the north portal (96.6,
    41.5) the track slides out from under a brick wall beside a heart sign with no mouth at all
    (`aer_tunnel_N.jpg`, `eye_69_tunnel_N.jpg`). Do: open the north portal to 9 m wide by 8 m high in the
    rock (`tunnel` width 4.2 stays as the clear profile; flare the last 6 m), line it with `rock_glow_ff3fb4`,
    raise the two portal lights from 1.2 to 3.0 and put an `L.fog` box (#ff3fb4, density 0.12, 8 x 6 x 6 m)
    in each mouth; remove the wall segment and heart that cover the north exit.

11. **MODEL. The falls are three pale flat sheets.** `falls` are 3.0, 1.6 and 3.0 m wide and drop in one leap
    to the wall cap; from the yard and the air each is a grey-white translucent rectangle, easily read as a
    light shaft (`aer_falls.jpg`, `aer_cliff_face.jpg`, `eye_67_falls_from_yard.jpg`). Sheet: two broad
    cascades in three steps, white-cyan, lighting the rock. Do: widths 5.0 and 3.5 (drop the 1.6 m one);
    `leaps` at 30 and 65 percent of the height with a rock lip under each; a cyan `nk.light` (#7fe8ff, 2.0,
    radius 16) at each foot and half way up.

12. **SYSTEM. Brick relief within 2 m.** See systems. Halve the normal strength and joint darkening of
    `brick` below about 3 m viewing distance, or clamp the relief at grazing angles.

13. **SYSTEM. The Circuit's far version drops the steel and the windows.** See systems. `build_far.py` should
    keep the two grids of `PARAMS["grids"]` as flat lattice cards (two crossed quads per bay, alpha-tested)
    and keep lit-window quads as emissive, so the land reads as a lit steel mass from the Court and the Hub.

14. **LIGHT. Orange hairline fans above the stage.** Two fans of about twelve one-pixel orange lines radiate
    from points near (84, -2) and (84, 9) across the roofs (`aer_stage_top.jpg`, `aer_stage.jpg`): legacy
    stage lasers. They read as debug lines from above. Remove them or give them the cones' width and falloff.

15. **MODEL. The loop is not the sheet's coaster shape.** The sheet's signature is two nested arches standing
    over the north field and a pretzel on the east side; the build has a 12 m loop over Puddle Square and
    flat ovals on top of the north grid (`aer_sheet.jpg`, `aer_north_half.jpg`). Within one pass: raise the
    north turn's control points from z 36 to z 42 and drop the lower arc (y 86.4 to 87) from z 31 to z 26, so
    two arcs separate by 16 m when seen from the south.

16. **MODEL. Rock sparkle and darkness.** The cliff face merges with the sky. Add six violet `nk.light`
    (#8a4ad0, 1.5, radius 22) at the foot of the cliff behind the wall cap, y 0 to 100 every 20 m, so the
    strata read; the sparkle itself is the material's (systems).

17. **MODEL. Clean the mesh warning.** Delete the duplicate skin loop in `stage_dress()` and the zero-width
    deck side at x 56.0, y 29.5 to 33.2 (systems, last item).

## The ten changes for the last pass, in priority order

1. **MODEL.** Light every roof: one flat `L.glow_card` per block in `roof_lights()`, 0.8 of the footprint,
   #8a78c8, intensity 0.5, at roof z + 0.05; second skylight on roofs over 10 m (finding 1).
2. **MODEL.** Unfold the glass: remove `circuit_window_rose` and `circuit_cafe_glow` from `FOLD` to
   `window_warm`; send them to `circuit_window_magenta` and `circuit_window_amber`; mix 45 / 40 / 15 amber /
   magenta / cyan; lod 0 ground floors with recessed interiors on the canyon, Beat Street and the yard
   (finding 2).
3. **MODEL.** Gold: `lamp_spacing` 8.0 to 4.5, lamp ground cards 5 m at intensity 1.0, a lantern with an
   amber glow every 6 m on the east and north wall caps, every fourth bead a 0.3 m lantern (finding 3).
4. **MODEL.** Open Soundcheck Square: delete the trees at (75.2, 3.4) and (83.2, 3.4), `cafe_terrace` 4.4 to
   2.4 with one row of umbrellas, wet ground over x 69 to 84, y 1.5 to 13 (finding 4).
5. **SYSTEM.** A top fill for the Circuit: violet #8a78c8 at about 0.25 on up-facing surfaces, or roof
   `self` 0.4 in dark palettes (finding 5).
6. **ASSET.** A conifer `pine` for the garden kit (cone tiers, 6 to 10 m, 180 triangles, dark green not
   black); 12 on the crest, 6 blossom between (finding 6).
7. **SYSTEM.** `paintmetal` wear 0.05 and patches under 0.1 m in the Circuit; fallback MODEL: `__w05` on
   coaster and trestle steel (finding 7).
8. **LIGHT.** Sign spill: a wall card 1.5 times each big sign in its colour at intensity 0.5 and an `L.pool`
   r 4 below it, for the bolt, the hearts, the guitars, the Broken Heart and the stage arch (finding 8).
9. **MODEL.** Skin the ramp's west wall (x 44.0, y 42 to 64, +6 m) in `brick_circuit_dark`; a 6 m neon
   guitar and two lit arches on Amp Hall's north face (x 34 to 41, y 0.6) (finding 9).
10. **MODEL.** The cave mouth and the falls: north portal 9 x 8 m with magenta lining, fog and lights at 3.0,
    covering wall and heart removed; falls 5.0 and 3.5 m wide in three leaps with cyan lights (findings 10, 11).
