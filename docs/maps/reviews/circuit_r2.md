# Velvet Circuit (`circuit`): adversarial review, round 2

Target: `docs/maps/codex/circuit.png`. Build reviewed: `build/v3/assets/glb/circuit.glb` of Dec 10 16:30
(`blender/scripts/build_circuit.py`, `circuit_parts.py`, `asset_circuitblock.py`), served over the LIVE `web`
tree (`tools/overlay_server.py build/v3 8874 web`; it loaded without errors, no fallback needed). All
screenshots are mine, in `/tmp/claude-1005/s/946835803444/scratchpad/review-circuit/r2/` (called `r2/` below).

* Matching aerial: `r2/aer_sheet.jpg` (portrait 720x1280, camera (69, -52, 108) looking at (69, 40, 8), same as
  round 1). Sheet and build side by side: `r2/cmp_sheet_vs_build.jpg`. Round 1's for comparison: `r1/aer_sheet.jpg`.
* Other aerials: `r2/aer_east.jpg`, `aer_west.jpg`, `aer_top.jpg`, `aer_top_close.jpg`, `aer_east_close.jpg`,
  `aer_west_close.jpg`, `aer_yard.jpg`, `aer_stage.jpg`, `aer_canyon.jpg`, `aer_south_low.jpg`,
  `aer_north_half.jpg`, `aer_south_half.jpg`, `aer_tunnel_S.jpg`, `aer_coaster_side.jpg`.
* Eye level: `r2/eye_01_hubgate_in.jpg` to `r2/eye_60_tunnel_N_from_yard.jpg` (60 shots; contact sheets `r2/m/`).
* `node tools/check_park.mjs 8874 --lands circuit`: no circuit mark unreachable, 0 console errors. Cost of one
  frame, triangles / draw calls: gate 630k / 674, centre 522k / 598, top 814k / 955, aerial 1817k / 2172.
  Marks: 758 (27 LIGHT, 2 FOGVOL, 4 WETGROUND, 6 WATERFALL, 3 BUILDING, 14 SIGN).

## Verdict in one paragraph

At eye level the land is a different place from round 1 and now reads as the sheet's district: Beat Street,
the canyon with its two galleries and two bridges, the stage under a truss arch, wet reflective asphalt,
patterned screens, banners. From the air it is still the wrong picture. The sheet is as bright as the Hub
beside it, a carpet of gold points on lavender-slate roofs under a steel forest. The build from the sheet's
viewpoint is a set of pure black rectangles outlined with white dots, with one pink line on top; it is the
darkest patch of the whole park (`r2/aer_west.jpg`, `r2/aer_top_close.jpg`). The beading was added but the
surfaces it outlines emit and receive nothing. The coaster is still a line, not a structure; the east edge is
still a row of pencils; the waterfall is now a floating purple pagoda.

## Scores

| aspect | r1 | r2 | why |
|---|---|---|---|
| silhouette and landmarks | 4 | 5 | Stage arch, heart, halos, water tank read at eye level. From the air and from the Hub the coaster is one low hump (`r2/aer_coaster_side.jpg`); no nested arches, no steel mass; stage shell is a wire arc with no roof. |
| terrain and verticality | 6 | 7 | Canyon is now 9.6 m with galleries both sides and two bridges; +8/+12/+10/+16 all used. East cliff is still not a cliff. |
| layout fidelity | 5 | 6 | Canyon, east row, yard blocks, north row, viaduct arcade are where the sheet has them. Yard is still mostly open; third bridge and the sheet's mid-field blocks stack absent. |
| architecture and density | 3 | 6 | 16 real Circuit blocks with arched windows, fire escapes, awnings. About 25 in the sheet; three LanternTown houses with terracotta/timber remain and are the most visible roofs from above; block backs are dead. |
| materials and colour | 4 | 5 | Brick and steel are right at eye level. Roofs render black; every window is the same blown-out pale pink; sheet's amber/gold is still a minority; cream Court wall on the ramp; purple water. |
| light and mood | 5 | 6 | Wet reflections, beads, banners, white beams work at street level. From above the land is dark; no cyan uplight haze in the yard; beams are white only. |
| eye-level richness | 5 | 7 | Canyon, Beat Street, square, stage, ramp are rich. Yard backs, the landing's retaining wall and the ground-floor "white pane" shopfronts are not. |
| walkability and scale | 7 | 7 | All marks reachable, decks and stairs walk. Waterfall tiers float; the shot point behind the stage (90, 12) is a black void. |

## Round 1 findings, verified

| # | r1 finding | status | evidence |
|---|---|---|---|
| 1 | Dark from above, no gold beading | **partly** | Parapets, rails, wall caps are beaded (`r2/aer_sheet.jpg`), but beads are white-ish and outline black voids; the land is still the park's dark patch. See finding 1. |
| 2 | Wrong building stock, too little | **partly** | 16 Circuit blocks replace the townhouses. Rask Wear, Cartridge Heart, Love Byte Cafe keep cream plaster, timber and terracotta (`r2/eye_19_balcony_stage.jpg`, `eye_22_highwire_mid.jpg`, `aer_south_low.jpg`). Count is about two thirds of the sheet's. |
| 3 | Block kit (ASSET) | **fixed** | `asset_circuitblock.py`; `r2/eye_06_blvd_mid_north.jpg`, `eye_46_yard_blocks_mid.jpg`. |
| 4 | Coaster supports and loop | **partly** | Trestle bents exist under the lift and north turn (`r2/eye_27_yard_east_lift.jpg`, `eye_54_yard_steel.jpg`). From the sheet viewpoint they are still hairlines (`r2/aer_yard.jpg`). Loop/helix: with the systems agent, not re-reported. |
| 5 | Stage shell | **partly** | Truss arch, PA towers, lighting bar read well from the square (`r2/eye_10_soundcheck_stage.jpg`, `eye_50_stage_from_square_S.jpg`). From above it is a thin wire hoop with no roof skin (`r2/aer_stage.jpg`). |
| 6 | Stage beams (LIGHT) | **partly** | Soft white shafts fan up (`r2/aer_south_low.jpg`). No cyan/magenta cones down onto the stage floor. |
| 7 | Wet ground, puddles (LIGHT) | **fixed** | Reflections on the boulevard and squares (`r2/eye_04_puddle_sq_S.jpg`, `eye_06`); lilac puddles gone. New: an orange vein pattern on the asphalt, finding 11. |
| 8 | Neon lights nothing (LIGHT) | **partly** | Walls near tubes take some pink (`r2/eye_33_ramp_mid_down.jpg`, east wall in `eye_41`). No haze, no cyan uplight shafts in the yard, big signs still do not wash the walls they hang on (`r2/eye_13_bolt.jpg`). |
| 9 | Blank panels | **fixed** | Pixel hearts, equaliser, scan lines, wave (`r2/eye_29_arcade_under_viaduct.jpg`, `eye_32_ramp_foot.jpg`). |
| 10 | Hub gate board blank | **fixed** | "Velvet Circuit" on the arch (`r2/eye_01_hubgate_in.jpg`). |
| 11 | Boulevard a road, not a canyon | **fixed** | 9.6 m, east gallery, bridges at y 2 and 14.8 (`r2/eye_05_blvd_north.jpg`, `eye_44_bridge2_N.jpg`, `aer_canyon.jpg`). Sheet has a third bridge; east row is only 18 m long. |
| 12 | Yard empty | **partly** | Three yard blocks, north row, arcade under the viaduct. No catwalks (admitted), no steam, no water towers in the yard; 60 percent of the yard floor is still black asphalt (`r2/aer_yard.jpg`, `eye_55_yard_open.jpg`). |
| 13 | Grand stair looks at backs | **fixed** | Amp Sugar faces the stair between two block flanks (`r2/eye_15_grand_stair.jpg`, `eye_25_yard_from_stair.jpg`). |
| 14 | Rock (ASSET) | **not fixed** | Same sawtooth pencils (`r2/aer_east_close.jpg`, `eye_23_ledge_S.jpg`, `eye_56_falls.jpg`). Kit pending. |
| 15 | Waterfall floating rectangles | **worse** | Finding 4. |
| 16 | Postern Ramp | **fixed** | Banners, screens, a block front and awnings on the east (`r2/eye_32_ramp_foot.jpg`, `eye_49_ramp_east_view.jpg`). West side is the Court's cream wall, finding 13. |
| 17 | Banners, blossom | **partly** | Banners: yes, about 20. Blossom: two trees at the cafe, one on the landing; none on decks or terraces. |
| 18 | Cellar pocket, the Gap | **fixed** | Club door and screen (`r2/eye_03_cellar_front.jpg`); Gap holds the claw arcade and a closed vista (`r2/eye_14_gap.jpg`). |
| 19 | Signs not reaching the renderer (SYSTEM) | **fixed** | "Velvet Circuit", "Smuggler's Stair" render (`r2/eye_01`, `eye_04`). |
| 20 | Tunnel mouth | **not fixed** | 6.8 m pink ring between pale egg slabs, 10 m up, half hidden behind a truss (`r2/eye_60_tunnel_N_from_yard.jpg`, `aer_tunnel_S.jpg`, `eye_24_ledge_N.jpg`). Admitted; rock kit pending. |

## Findings, most damaging first

1. **MODEL + LIGHT. Roofs and yard floor render pure black; from the air the land is outlines on a void.**
   `r2/aer_sheet.jpg`, `aer_top_close.jpg`, `aer_yard.jpg`: all 16 block roofs, the Stack, the depot, the
   viaduct canopy flanks and the yard asphalt are #000 rectangles. The roof kit (HVAC, tanks, skylights) exists
   but cannot be seen. The sheet's roofs are lit lavender slate (about #6a5c8c) with visible units, and the
   ground between blocks is lilac-wet with gold pools. MODEL: raise `circuit_roof_tar` from #3a3448 to about
   #5c5078 with a small emissive floor (violet, 0.12) so it survives without ambient; make every skylight
   2.8 x 1.8 m, amber, emissive 2.0; put one pink or cyan tube ring on each HVAC unit and tank; add a warm bulb
   (not just a bead) at each parapet corner; double the yard's lamp posts (one every 8 m on a 12 m grid in
   x 58..94, y 44..72) and give the yard asphalt the same wet material as the boulevard. LIGHT: the land needs
   a top fill (hemisphere or one broad violet directional, intensity about 0.25) so horizontal surfaces are
   not black; the Hub next door has it by virtue of pale stone.

2. **ASSET. The coaster is still a line, not a steel forest; as a silhouette it is one hump.**
   `r2/aer_coaster_side.jpg` (from the Hub): a single shallow arc behind the dome, 37 m at the peak, no
   structure visible under it. `r2/aer_yard.jpg`: bents are hairlines. The sheet's defining shape is a dense
   20 to 40 m cross-braced grid filling x 60..98, y 40..104 with the track tracing its outline. Without
   inversions this can still be built: (a) make trestle legs 0.5 m (not about 0.25), ledgers every 4 m, X
   bracing on both faces, and tie neighbouring bents into continuous bays; (b) add a free-standing structural
   grid, not only under track: 6 x 4 bays of 8 m, 30 m high, over x 62..94, y 84..102 (the north turn) and
   4 x 3 bays over x 84..98, y 40..70 (the lift), about 12k triangles total, dark steel with a cyan tube up
   every fourth leg and a cyan uplight at each foot; (c) raise the north turn to 34..38 m so two arcs stack
   when seen from the south (the sheet's nested arches), which needs no inversion.

3. **MODEL. Three LanternTown houses still break the palette and dominate from above.** The cafe's
   terracotta roof at (75, -15) is the largest warm object in `r2/aer_sheet.jpg` and `aer_south_low.jpg`;
   Cartridge Heart at (72, 22) shows half-timber and a dormered tile roof straight under the High Wire
   (`r2/eye_22_highwire_mid.jpg`, `eye_57_coaster_from_square.jpg`, with a "POTIONS" front); Rask Wear is cream
   plaster (`r2/eye_03`). Sheet: the cafe is a dark block with a crimson scalloped awning and umbrellas; no
   pitched roof anywhere. Do: replace all three with Circuit blocks (cafe 2 floors with a +4 terrace deck,
   awning 12 m wide, 6 umbrellas; Cartridge Heart 4 floors with the gold bolt on its west face; Rask 2 floors),
   keeping only the shop marks and name signs.

4. **MODEL (shape) + ASSET (water). The waterfall is a floating purple pagoda.** `r2/eye_56_falls.jpg`,
   `eye_41_east_wall_falls.jpg`: at (103..106, 56..63) three stacked slabs with a lilac quad between each,
   hanging in the air above the wall between two pencils, plus a detached slab 4 m to the north with nothing
   under it. It reads as a tiered cake, more wrong than round 1's strips. Sheet: two cascades fall 25 to 30 m
   down a continuous cliff face from notches, white-cyan, with mist. Do: back the steps with solid rock down
   to the wall cap (no sky visible under or between tiers), make each tier a rough lip 1.2 m proud instead of a
   5 m shelf, delete the orphan slab, tint the water cyan-white (#bff4ff, not lilac), add a second fall at
   y 70..73 and a mist emitter at each foot. The water surface itself is the water agent's.

5. **ASSET. East cliff: still sawtooth pencils.** `r2/aer_east_close.jpg`, `aer_top_close.jpg`: about 30
   identical tapered prisms in a row from y -24 to 108, gaps of sky between them, no ledges, no pines visible,
   no blossom. Not fixed from round 1 (finding 14) and the single largest silhouette error after the coaster.
   Needs the shared cliff kit: continuous face x 102..112, 22 to 36 m high, strata ledges every 6 to 8 m,
   12 pines and 8 pink blossom trees on the ledges, mist at the foot; and the tunnel portals rebuilt from the
   same kit as a 10 m cave mouth with magenta interior glow (r1 finding 20).

6. **MODEL. Every lit window is the same blown-out pale pink slab.** `r2/eye_46_yard_blocks_mid.jpg`,
   `eye_28_yard_north.jpg`, `eye_47_yard_north_row.jpg`: upper windows are 1.3 x 2.6 m flat panes clipping to
   near white; ground-floor shopfronts are white grids with black door rectangles and nothing behind them.
   The sheet's windows are small-paned, half amber (#ffb040) and half magenta, with the ground floor showing
   awnings, goods and a darker interior. Do: drop `circuit_win_magenta` emissive from 2.6 to about 1.2 and
   saturate it (#ff3aa8 base); make 45 percent of lit windows amber, 15 percent cyan; add mullion bars
   (3 x 4 panes) as geometry; replace the ground-floor white grids with a recessed dark interior card plus a
   lit sign band and one silhouette prop per bay.

7. **MODEL. Block backs and retaining walls in the yard are dead.** Neon Row's east face (x 61, y 41..59)
   shows unlit arched blanks and a cable spool (`r2/eye_26_yard_neon_row.jpg`); the landing's east retaining
   wall (x 58, y 64..74, 6 m high) is a featureless dark slab filling the left third of
   `r2/eye_28_yard_north.jpg`; the wall behind the stage at (88..95, 13..18) is bare pink masonry
   (`r2/eye_51_tunnel_S.jpg`, `eye_52`). Do: give Neon Row `sides=2` with lit windows and one shopfront on the
   yard side; put two patterned screens, a banner and a bead line on the landing wall; dress the stage's north
   flank with road cases, a truss ramp and a poster wall.

8. **MODEL. The yard still lacks its middle layer.** No catwalks (admitted), no steam, one water tower. Sheet
   crop x 430..640, y 420..640 stacks blocks, tanks and walkways between the trestles. Do: three catwalks at
   +13.6 (1.6 m wide, beaded rails): Yard Row roof (74, 43.5) to the middle block (79, 46.5); middle block
   (80, 53) to the lift trestle (88, 57); viaduct (75, 74.7) to the south yard block roof (70, 69). Two water
   towers on yard-block roofs, three steam emitters at roof vents, and a third canyon bridge at y -9.

9. **MODEL. The stage shell has no roof and no backline from above.** `r2/aer_stage.jpg`: the half-barrel is
   three thin hoops; the sheet's is a skinned truss vault with a visible lighting grid, drum riser and amps
   on a magenta floor, and a tour bus beside it (not identifiable in any aerial). Do: skin the top 60 percent
   of the arc with dark panels between the hoops (leave the west face open), thicken hoops to 0.5 m box truss,
   put a 3 x 2 m drum riser and 6 amp cabinets on the deck, floor emissive magenta wash 0.4, and give the bus
   roof a lit stripe so it reads at (88.8, -14).

10. **LIGHT. Beams and haze are the wrong colour and in the wrong place.** Beams: 8 white searchlights from
    the stage rise 60 m and are the brightest thing in every aerial (`r2/aer_top_close.jpg`); the sheet's are
    short cyan and magenta cones (about 15 m) fanning from the shell, plus down-cones on the stage floor.
    Halve their length, tint 4 cyan (#38d8ff) and 4 magenta (#ff3aa8), add 8 down-cones from the lighting bar.
    Haze: 2 FOGVOL marks exist but nothing is visible in the yard; the sheet's steel forest stands in
    violet mist with a cyan shaft at each trestle foot (crop x 430..880, y 380..760).

11. **LIGHT/SYSTEM. The wet-ground layer draws orange-pink "lava crack" veins on the asphalt.**
    `r2/eye_23_ledge_S.jpg`, `eye_35_postern_in.jpg`, `eye_07_cafe.jpg`: a glowing vein network on decks and
    squares, most obvious on the Ledge and the postern landing. The sheet's ground is smooth wet paving with
    joint lines. Remove or fade the vein term to under 10 percent, or restrict it to puddle edges.

12. **MODEL. Bead and lamp colour: white, not gold.** The parapet beads read cold white in every aerial; the
    sheet's are warm gold (#ffc060) lanterns with a visible glow disc on the ground. Tint the bead material
    gold, enlarge every fourth to a 0.35 m lantern, and drop a warm 3 m ground decal under each street lamp.

13. **MODEL. Postern Ramp's west side is a blown-out cream wall.** `r2/eye_32_ramp_foot.jpg`,
    `eye_33_ramp_mid_down.jpg`: the Court's castle wall clips to near white beside the dark Circuit. Face it
    on the Circuit side with a 0.3 m dark brick skin to +6 m above the ramp (x 44.0, y 42..64), keeping the
    screens and banners already there.

14. **MODEL. First view through the hub opening is half blank.** `r2/eye_53_gate_first.jpg`,
    `eye_02_beat_street.jpg`: the left of Beat Street is strong (equaliser screen, tubes); the right 8 m
    (Amp Hall north face, x 34..41, y 0.6) is plain brick with two dark arched blanks and one awning, and the
    vista ends on a stack of small signs. Do: put a 6 m neon guitar or heart on that face, light the arched
    windows, and terminate the axis at (65.6, 4) with one large sign (4 m) on the east gallery, as the sheet
    does with the bolt block.

15. **MODEL. Blossom and planting.** Sheet has pink blossom at both gates, on the cafe terrace, on the
    Stack's deck and along the south wall (about 14 trees). Build: 3. Add 10, in planters on the decks.

16. **SYSTEM. Draw cost.** 1.8M triangles / 2172 draw calls from the aerial view and 955 calls from the top
    point, before the steel in finding 2 is added. Beads and trestle members need instancing or merging per
    block, and the land needs a far version (`build_far.py` warning from `check_park`).

## Where round 2 beats round 1, and where it got worse

* Better: block architecture; the canyon; Beat Street and the hub entry; the stage at eye level; patterned
  screens; the ramp; wet reflections; banners; the head of the grand stair.
* Worse: the waterfall (floating tiers); the stage beams now out-shine the land from above; uniform
  over-bright windows flatten the new blocks; the vein pattern on wet ground.

## The three changes that would most improve the likeness next round

1. Make horizontal surfaces visible from above: lighter emissive-floored roofs, lit roof kit, gold beads,
   double the yard lamps, a top fill light (findings 1, 12).
2. Build the steel: thick braced bents plus free-standing structural grids over the north turn and the lift,
   and raise the north turn so two arcs stack (finding 2), with cyan uplights and haze (finding 10).
3. Finish the east edge: continuous cliff, grounded cyan cascades, cave-mouth portals (findings 4, 5), and
   replace the three LanternTown houses (finding 3).
