# Velvet Circuit (`circuit`): adversarial review, round 1

Target: `docs/maps/codex/circuit.png`. Build reviewed: `build/v3/assets/glb/circuit.glb` of Dec 10 15:56
(`blender/scripts/build_circuit.py`, `circuit_parts.py`). All screenshots are mine, in
`/tmp/claude-1005/s/946835803444/scratchpad/review-circuit/r1/` (called `r1/` below).

* Matching aerial: `r1/aer_sheet.jpg` (portrait 720x1280, camera (69, -52, 108) looking at (69, 40, 8)).
  Sheet and build side by side: `r1/cmp_sheet_vs_build.jpg`.
* Other aerials: `r1/aer_east.jpg`, `r1/aer_west.jpg`, `r1/aer_top.jpg`, `r1/aer_south_low.jpg`,
  `r1/aer_north_half.jpg`, `r1/aer_south_half.jpg`.
* Eye level: `r1/eye_01_hubgate_in.jpg` to `r1/eye_42_square_to_cliff.jpg` (42 shots; contact sheets in `r1/m/`).
* Note for other reviewers: the brief's serve command lists a directory; the base must be `build/websnap/web`.

## Verdict in one paragraph

Side by side, the sheet is a solid block of light: twenty-odd dark flat-roofed blocks packed wall to wall,
every roof edge, rail and wall cap beaded with gold lanterns, a forest of coaster steel lit cyan from below,
and a roofed stage throwing cones of light. The build from the same viewpoint is a black rectangle with one
bright pink line drawn on it (the track) and ten European plaster townhouses scattered inside. The track tube
and the tube signs do glow and bloom; nearly everything else the sheet lights is unlit or absent. At eye level
the south half (Beat Street, Puddle Square, the cafe, the square) is passable; the north half and all the
edges are bare boxes, blank panels and plain walls.

## Scores

| aspect | score | why |
|---|---|---|
| silhouette and landmarks | 4 | Track, broken heart and halo towers read; no loops, no steel forest, no stage shell, no elevated glass station on a viaduct, flat black roofs instead of the sheet's lit roofscape. |
| terrain and verticality | 6 | +4 / +8 / +12 / +10 / +16 all exist and connect; but the sheet's canyon (narrow street between 15 to 20 m walls, crossed by three bridges) is a 19 m wide open road with one footbridge. |
| layout fidelity | 5 | Gates, boulevard, square, stage, bus, cafe, grand stair, tunnel are in the right quarters; coaster field has one tenth of the sheet's structure and the sheet's mid-field station and viaduct are missing. |
| architecture and density | 3 | 10 LanternTown houses (cream plaster, terracotta gables) plus 6 untextured dark boxes against the sheet's ~25 purple-slate flat-roofed neon blocks; the yard (x 52..100, y 37..104) is almost empty asphalt. |
| materials and colour | 4 | Magenta/cyan/violet palette is right; the sheet's gold is nearly absent; plaster and timber houses, pale castle-stone walls washed pink, flat blank "screens", lilac paint-spill puddles. |
| light and mood | 5 | Bloom on tubes works. No lantern beading, no beams, no cyan uplight haze, no sign spill on walls, no wet reflection; from above the land reads dark. |
| eye-level richness | 5 | Beat Street, cafe terrace, square are busy enough; Postern Ramp, the Gap, the Cellar pocket, the yard, the east wall and the arcade under the station are bare. |
| walkability and scale | 7 | `reach()` leaves no circuit mark unreachable; stairs and decks are walkable. Waterfall quads float above the crags; first view at the head of the grand stair is a stall's blank back. |

## The modeller's admissions, checked

* No vertical loop: true, and worse than stated. The sheet's coaster signature is two nested arches (outer
  about 40 m, inner about 28 m) plus a pretzel helix on the east side. The build has no inversion, no helix and
  no nested arch; in `r1/aer_sheet.jpg` the track is a single loose S.
* Puddles not reflective: true, and they are actively wrong. They are opaque matte lilac low-poly polygons
  lighter than the road (`r1/eye_40_puddle_close.jpg`, `r1/eye_02_beat_street.jpg`): spilled paint.
* No glowing banners: true. The only banners are the two on Smuggler's Gate.
* Postern Ramp is a dark plain corridor: true (`r1/eye_32_ramp_foot.jpg`, `r1/eye_33_ramp_mid_down.jpg`): a
  bare pale castle wall on the west, a black box 4 m high on the east, one thin cyan strip, one lamp glow.
  The four "screens" on the east side are not visible from the ramp at all.
* Dead-end pocket west of the Cellar: true (`r1/eye_03_beat_cellar_pocket.jpg`): a blank steel screen with one
  pink tube, filling the whole view.

## Findings, most damaging first

1. **MODEL. The land is dark from above; the sheet's gold lantern beading is absent.** The sheet has a gold
   lamp about every 3 to 4 m on every deck rail, stair cheek, roof parapet, bridge and on the whole east and
   north wall cap (several hundred points). The build has about 45 lamp posts and 5 garlands; roofs of the Amp
   Hall (34..41, -22..0), the Stack (36..52, 22..36), the bus depot (87..100, -22..-16), the yard shed and the
   station arcade are pure black rectangles in `r1/aer_sheet.jpg`. Do: run `nk.bulbs` (warm gold, 1.2 m
   spacing) along every `cp.guard`, every parapet of every `club_block`, both cable bridges, the yard's
   retaining wall top (y 36.6), the landing's walls and the rim wall cap from (100, -22) to (100, 104) and
   along y 104. Put roof kit (HVAC boxes, tanks, a lit skylight, a parapet tube) on every flat roof.

2. **MODEL. Wrong building stock, and far too little of it.** Sheet: about 25 blocks, 3 to 5 storeys, dark
   purple brick and slate, flat roofs, tall arched windows glowing magenta and amber, fire escapes on the
   flanks, shop awnings at street level. Build: 10 LanternTown houses in cream/orange plaster and timber
   with pitched terracotta roofs (`r1/eye_15_grand_stair.jpg`, `r1/eye_24_ledge_N.jpg`,
   `r1/eye_22_highwire_mid.jpg`) and six `club_block` boxes with no detail. `house_timber_herringbone` at
   (45.8, -15), `townhouse_cream`, `townhouse_rose`, `hotel_inn` are Hub buildings, not Circuit. Do: keep
   LanternTown only for the three shops that need their fronts (Rask Wear, Cartridge Heart, the cafe) and
   retint or re-roof them dark; replace the rest with a proper Circuit block generator (see finding 3) and
   add at least 10 more blocks: both sides of the boulevard y -14..22, the east side of Puddle Square, the
   south side of Soundcheck Square, a second row behind Neon Row, and along the yard's north wall.

3. **ASSET. A Velvet Circuit block kit.** `cp.club_block` is an untextured box. Needed: a parametric
   "neon tenement" builder, footprint 8 to 14 m by 8 to 12 m, 3 to 5 storeys of 3.6 m, dark violet brick with
   lighter stone bands, flat roof with 0.9 m parapet, ground-floor shopfront with awning and a lit window
   band, upper floors of tall arched windows (emissive magenta or amber panes with mullions, 70 percent lit),
   one steel fire escape with landings on a flank, a neon tube tracing each cornice and each arch, roof
   clutter (2 HVAC units, 1 water tank on legs, 1 stair hut). About 2.5k triangles per block, 6 variants.
   Reference crops of the sheet (953x1632 px): the heart building x 230..330, y 800..920; the bolt building
   x 430..540, y 870..1010; the guitar pair x 90..390, y 1190..1390; the yard blocks x 470..600, y 440..620.

4. **ASSET. Coaster support kit and the loop elements.** Sheet (crop x 420..900, y 110..760): the whole
   north-east half is a forest of steel bents and cross-braced trestle 20 to 40 m high under the track, with
   two nested arches and an east-side pretzel. Build: single inclined pipes and seven thin lattice masts
   (`r1/eye_27_yard_east_lift.jpg`, `r1/eye_38_yard_NE_corner.jpg`); from the sheet viewpoint the supports
   vanish. Needed: (a) a trestle bent generator: paired 0.35 m legs 4 m apart with X bracing every 4 m of
   height and horizontal ledgers linking neighbouring bents, one bent every 6 m of track wherever the rail is
   above 8 m and no walk is below, about 150 triangles per 10 m of bent, dark steel with a thin cyan tube up
   one leg; (b) track geometry for one vertical loop about 22 m across standing east-west at about (75, 92)
   and one helix of 1.5 turns, 16 m across, at about (92, 48), both on the yard at +10. The ride is driven by
   the PATH mark, so the path, the car's roll and the collider must follow.

5. **ASSET. The Soundcheck stage shell.** Sheet (crop x 600..900, y 800..1080): a half-barrel truss roof
   about 26 m wide, 14 m high, 12 m deep, on four truss towers; a lighting bar with about 16 fixtures under
   the arch; two PA towers of four cabinets each, 8 m high, flanking; a drum riser and backline; the whole
   arch edged in magenta tube. Build (`r1/eye_10_soundcheck_stage.jpg`, `r1/eye_11_stage_close.jpg`): a
   billboard of Roxy on a low riser under open sky, two 4 m speaker stacks, a thin name arch; the coaster
   rail crosses in front of the screen and the bus is parked against the stage's south end. From above the
   stage is not identifiable at all. Needed: the shell as its own model, about 6k triangles, opening west,
   centred (89, 3.6), floor +5.2, with the legacy screen and Roxy placed inside it. Move the track so it
   passes behind and over the shell (east of x 96), and move the bus to (88, -10) clear of the stage.

6. **LIGHT. Stage beams.** Sheet: eight to ten soft cones of cyan and magenta light fan up and out of the
   shell and four white searchlight shafts cross above it. Build: one-pixel laser lines
   (`r1/eye_42_square_to_cliff.jpg`). Needed: additive cone meshes with a falloff shader (soft edge, fading
   with length, slight sweep), 10 from the lighting bar down onto the stage floor and 6 up into the sky,
   plus a floor wash light on the stage.

7. **LIGHT. Wet ground and puddles.** The sheet's boulevard, Puddle Square and Soundcheck Square are a
   mirror: every sign and lamp is smeared down the asphalt in long streaks. The build's road shows only small
   specular dots under lamps (`r1/eye_16_stair_landing_S.jpg`) and the puddles are opaque lilac. Needed: the
   road material (`PAVE`/`GLOSS`) at roughness about 0.15 with the screen-space reflection pass actually
   sampling it (post.js has an `ssr` budget), and a puddle material that is darker than the road, roughness
   near 0, with a smooth irregular outline of 24+ points, not a 7-gon. Until then, MODEL: delete the lilac
   puddle fill.

8. **LIGHT. Neon does not light anything but itself.** Tubes bloom, but the 9 m guitars, hearts and bolts
   cast nothing on the walls they hang on (`r1/eye_14_gap.jpg`, `r1/eye_13_bolt.jpg`), and the land has 28
   lights for 126 m of length. The sheet's walls and street are soaked magenta around every sign and cyan
   under the coaster. Needed: a cheap sign-spill technique (emissive-tinted light cards or baked vertex tint
   on the wall and ground within 4 m of each big sign, or a per-zone light budget above 40) and haze: low
   magenta/violet fog volumes in the coaster yard and the Gap with the cyan uplights at each trestle foot
   visibly shafting through it (sheet crop x 430..880, y 380..760).

9. **MODEL. Blank panels read as unfinished.** `SCR_P`/`SCR_B` rectangles are flat uniform pink or lilac
   emitters with nothing on them: the Gap face of the Stack (`r1/eye_14_gap.jpg`), the four fronts of the
   arcade under the station (`r1/eye_29_yard_station_under.jpg`), the departure boards
   (`r1/eye_36_station.jpg`), the cartridges, the vending machines. Do: give each a drawn pattern (pixel
   hearts, equaliser bars, scan lines, a darker bezel) or replace with lit shop windows and awnings.

10. **MODEL. The hub gate's name board is a blank black slab.** `r1/eye_01_hubgate_in.jpg`: the 8 m board
    between the Coil Arch pylons shows no "Velvet Circuit" on its west face, and the manifest has no SIGN for
    "Velvet Circuit", "Heartbreaker Express" or "Smuggler's Stair" (the `NAMES` filter in `legacy_pieces`
    drops them, or they never register). The first thing a guest sees entering the land is an empty sign.
    The cracked coil heart above it is also cut off by the Hub's stone arch at eye level.

11. **MODEL. The boulevard is a road, not a canyon.** Sheet: the central street is about 8 m wide between
    continuous 4-storey walls, with deck walks stacked on both sides and three footbridges across (sheet
    y 520, 740, 1110). Build: `BLVD` is 19 m wide (x 52..71), the east side from y -7 to 17 is open to the
    square, and only one footbridge (y 14.6) crosses it (`r1/eye_05_blvd_north.jpg`). Do: narrow the
    carriageway to 9 m, put a row of blocks with a +8 gallery on the east side too (x 66..71, y -6..20),
    add a second bridge at y 2 and carry the High Wire's look (masts, gold bulbs) onto both.

12. **MODEL. The coaster yard is empty asphalt.** x 52..100, y 37..72 at +10 holds one stall, three
    spools, five benches and painted violet lines (`r1/eye_25_yard_from_stair.jpg`,
    `r1/eye_41_east_wall.jpg`). The sheet fills the same ground with stacked blocks, water towers, catwalks
    between trestles, steam, and an elevated glass-vaulted station on a viaduct that crosses the whole field
    east to west (sheet crop x 330..760, y 250..330). Do: build the viaduct (+16 deck on steel arches from the
    landing at (58, 78) east to x 96), put catwalks at +13 between trestle bents, add three or four blocks
    and two more water towers in the yard, and face the arcade under the station with real shopfronts.

13. **MODEL. The head of the grand stair looks at backs.** Climbing the stair (`r1/eye_15_grand_stair.jpg`)
    the view is the windowless side wall of `townhouse_rose` and `hotel_inn` (they face north) and, at the
    top, the plain back box of Amp Sugar (`r1/eye_25_yard_from_stair.jpg`). The sheet shows the street
    running on north under a lit bridge. Do: face the Yard Row south or give it a dressed south front with a
    big sign, and turn Amp Sugar to face the stair.

14. **ASSET. Rock.** The backdrop crags are extruded sawtooth prisms with flat sides, lined up like pencils
    (`r1/aer_east.jpg`, `r1/eye_23_ledge_S.jpg`); the tunnel "boulders" are smooth eggs
    (`r1/eye_31_tunnel_mouth_S.jpg`). Sheet (crop x 840..953, y 100..1300): one continuous craggy cliff,
    dark grey-violet with ledges, pines and pink blossom on the ledges, mist at the foot. Needed: a cliff
    face kit (displaced, faceted strata panels about 12 m wide, 20 to 35 m high, 800 triangles each, tiling
    along y) and a boulder set (5 shapes, 150 triangles each), in the shared `rock` material.

15. **MODEL. The waterfall is two floating blue rectangles.** `nk.add` quads at x 103.6..103.8, y 56..63,
    z 4..46: they stand taller than the crags behind them and show as bare vertical strips above the wall
    (`r1/aer_west.jpg`, `r1/eye_27_yard_east_lift.jpg`). Sheet: two stepped cascades pouring from notches in
    the cliff with cyan glow and mist. Do: lower the top to the crag notch height, break each fall into two
    or three steps with a rock lip, add a pool ledge and mist at each step.

16. **MODEL. Postern Ramp.** See admissions. Do: dress the park wall side with the land's inner-face
    treatment (dark steel frame, posters, gold lamps every 8 m, crimson heart banners), open the east side
    as a railed edge looking down into the yard instead of a 4 m black box, and put the four screens where
    a guest on the ramp can see them.

17. **MODEL. Banners and pink blossom.** The sheet hangs crimson banners with a gold heart on lamp posts and
    wall towers along the whole west and north edges and on the boulevard blocks, and has pink blossom trees
    at both gates and on the terraces. Build: two banners, seven trees pushed against walls. Add about 16
    banners (velvet red, emissive gold heart) and blossom planters on the decks and the cafe terrace.

18. **MODEL. The Cellar pocket and the Gap.** Pocket: replace the blank screen at (34.4..40.8, 8.3) with a
    club door and a lit front, or wall it flush with the Cellar so there is no pocket. The Gap
    (`r1/eye_14_gap.jpg`) ends at the bare park wall behind an A-frame support: close the vista with a lit
    front or poster wall.

19. **SYSTEM. Signs made by `nk.sign` in the land script are not reaching the manifest/renderer** for the
    gate, the station and Smuggler's Gate (finding 10). Check whether the legacy `NAMES` filter or the sign
    module's allow-list is dropping new sign ids; land scripts need a way to add new plain-name signs.

20. **MODEL. Tunnel mouth.** The south portal (`r1/eye_31_tunnel_mouth_S.jpg`) is a pink ring behind egg
    boulders, 6 m across. The sheet's is a cave mouth about 12 m across glowing magenta from inside, with
    the track leaving it on a steel trestle bridge. Enlarge the portal, line the inside with emissive
    magenta, and carry the exit on a visible trestle.

## The three changes that would most improve the likeness next round

1. Light the mass: gold bulb beading on every rail, parapet, bridge and wall cap, lit roof clutter on every
   flat roof, and lit windows on every block (findings 1, 9). This alone changes the aerial from "a pink line
   on black" to a lit district.
2. Replace the Hub townhouses and bare boxes with dark flat-roofed neon blocks, double their number, and
   narrow the boulevard into a real canyon with a second bridge (findings 2, 3, 11, 12).
3. Give the coaster its steel and the stage its shell: trestle bents under all high track, one loop and one
   helix, the truss-arch stage with beams (findings 4, 5, 6).
