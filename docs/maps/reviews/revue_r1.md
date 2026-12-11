# The Velvet Revue: adversarial review, round 1

Target `docs/maps/codex/revue.png`. Build `build/v3/assets/glb/revue.glb` (9.4 MB) as served on 2026-12-10 16:04.
Screenshots: `/tmp/claude-1005/s/946835803444/scratchpad/review-revue/r1/`.
Matching aerial (put this next to the sheet): `r1/a1_sheet.jpg` (tighter, with a dialog box over the bottom:
`a1b_sheet_close.jpg`). Others: `a2_east.jpg`, `a3_west.jpg`, `a4_down.jpg`, `a5_north.jpg`, `a6_stage_low.jpg`,
`a7_row_low.jpg`, `a8_supper_low.jpg`, `a9_palace.jpg`; eye level `e01` to `e42` (contact sheets in `../cs/`).
`e20_rotunda.jpg` and `e39_south_wall_out.jpg` are my own bad camera placements (inside a stair, against a wall):
ignore them.

## Scores

| axis | score | why |
|---|---|---|
| silhouette and landmarks | 4 | Three fan-crested theatre fronts and the red bowl read. The sheet's two biggest shapes do not: the gold scalloped proscenium is a dark red half-dome lower than the wall behind it, and the great palace dome is three garden-kiosk domes. |
| terrain and verticality | 5 | -2 / 0 / +4 / +7 / +10 are real and walkable (12 m), but the bowl is a 6 m dip 23 m across, the palace is one flat slab, and the stacked cliff terraces of the sheet's south and west are a 9 m flat park wall with boulders outside. |
| layout fidelity | 5 | Row on the north, stage west, seats east of it, supper clubs south, promenade east: right. Wrong: one seating bank instead of two, half a rotunda against the wall instead of a free-standing one, no east gate pavilion, north range covers 48 m of 74 m. |
| architecture and density | 4 | 3 theatre boxes + 7 LanternTown houses + 1 arcade + half a rotunda in 5,800 m2. Seven of the eleven buildings are off-theme. Palace faces are 8 to 12 m blank ivory planes. |
| materials and colour | 6 | Crimson velvet, ivory, gold trim are right where they exist. Paving renders lilac-mauve, the south wall lilac stone, LT houses brown timber / mint / yellow stone; every lit window is a flat salmon card. |
| light and mood | 5 | Marquee fascias blaze at 5 m (`e04`, `e41`). From 30 m and from the air the bulbs are sparse white specks with no halo and no light on the paving; beams are flat lilac polygons. "Ten thousand bulbs" is not delivered. |
| eye-level richness | 6 | Row, stage and Grand Stair views are good. Wing and Stage Door Yard (`e16`, `e17`), Supper Row's north side, the south-east garden (`e24`) and the terrace's west side (`e34`) are bare walls. |
| walkability and scale | 7 | `reach()`: 0 unreachable, 4,121 revue cells; all stairs climbed. The Crown Rail deck is filled by its own nook; spot-tower heads are black boxes at head height from the rim. |

Counts from the manifest: 151 props of 400, 30 lights of 40, 7 LT buildings, 137k triangles of 250k claimed.
Nothing below is blocked by budget.

## The modeller's admissions, checked

* "The cluster by the hub gate uses off-theme timber buildings": true, and understated. Off-theme LT buildings
  are all seven, not four: `tower_house_slate`, `shop_tailor_harlequin`, `townhouse_rose`, `townhouse_mint`
  (Encore Walk, `e26`, `e27`, `a2_east.jpg`), `shop_perfume` (a half-timber stone house that is the FIRST thing on
  the left inside the gate, `e02_gate_in.jpg`), `hotel_inn` (yellow rusticated hotel, `e21`, `a8`) and
  `townhouse_cream` (`e19`). From the east aerial the land reads as a row of Flemish gables in front of a theatre.
* "Fewer cypresses and roses": true. 7 `topiary_cone` at 2 m, 19 `bush_rose`, 6 `tree_blossom`, 2 pines inside
  the land. The sheet has about 40 dark cypress columns 5 to 7 m tall and rose masses on every wall head.
* "Crown Rail nook cramped": true (`e28_crown_rail.jpg`, `e29_crown_rail_w.jpg`). The 6 x 5 m deck is filled by the
  bench, its pink drape frame and carpet disc; the view east is the back of the gate arch 3 m away.
* "Fan window reads as a blank pale panel": true, and it is not one window. EVERY `revue_glow` panel in the land
  is a flat pale salmon card: three fan windows, palace windows, the club arcade, the retaining-wall niches, the
  rotunda bays (`e04`, `e17`, `e22`, `a6`, `a7`).
* "137k of 250k": plausible; props and lights are also far under budget. The land is under-built, not over budget.

## Findings (most damaging first)

1. **ASSET** (`asset_proscenium.py`, `style="revue"`) The stage shell is the wrong object. `rp.shell` is a
   half-dome of 12 gores skinned in `roof_red` outside and `velvet_red` inside, 19.2 m wide, apex at +8.4, which is
   1.6 m BELOW the palace terrace (+10) and its rail right behind it. From the sheet's viewpoint it is a dark red
   beetle shell lying in a pit (`a1_sheet.jpg`, `a4_down.jpg`); from the terrace you look down on its back (`e32`).
   The sheet (crop x 200..420, y 250..600) shows a GOLD scalloped fan, flutes radiating from the centre like a
   seashell, crimson only in the grooves, standing well above the wing behind, with a red barrel roof behind it
   and two gold statues on pylons. Wanted: opening 16 m wide x 10 m high, overall 24 m wide, 17 m to the crest
   (apex about +16, 5 m clear above the terrace rail), 9 m deep, 9 to 11 gold flutes each edged in bulbs, a
   double bulb arch on the front edge, 8k to 12k triangles. Place on the curtain line x -78.4, y -61, stage floor
   -0.8, opening east. Keep the two pylons and statues (they are good) but raise them to 12 m.
2. **LIGHT** Bulbs do not blaze. They are 12 to 18 cm white octahedra at 0.3 m pitch with no bloom, no halo and
   no light cast (`e42_blade.jpg`: white diamonds on red; `a1_sheet.jpg`: thin dotted lines). In the sheet every
   cornice, arch, stair cheek, balustrade, tier edge, dome rib and roof ridge is a continuous line of warm gold
   light that pools on the paving. Needs a bulb-string system: instanced emissive sprites with bloom, warm
   (#ffd27a, not white), a cheap ground-glow strip under each run, and a chase animation on marquee fascias and
   blade signs. Runs to light: the three theatre cornices and fan crests, marquees, blade signs, the shell arch
   and flutes, every balustrade of the +4 rim, +10 terrace and +7 club roof, both cheek walls of the bowl, each
   of the 12 tier fronts, the Grand Stair, the dome ribs, the gate arch, the south wall head.
3. **MODEL** Replace all seven LanternTown buildings (list above) with Revue buildings. The sheet's east block
   (crop x 840..1190, y 400..560) is two ivory pavilions with crimson barrel roofs, bulb-lined gables and a
   glowing arcade with red awnings; its south range (crop x 180..780, y 620..800) is one long ivory supper club
   with five crimson barrel roofs and arched bays. Build a `pavilion` variant of `rp.theatre` (ivory body, barrel
   or hip `roof_red`, gold cornice, 3 to 5 arched curtained bays, awning, bulb gable) and use it for: the four
   Encore Walk shops (x -48..-37.5, y -80..-46), the perfumery at (-29.9, -28), and the inn and townhouse sites
   on Supper Row (x -78..-64 and -47..-38, y -100..-91).
4. **LIGHT** Searchlights and follow spots. Two `spin_search_*` beams are 46 m opaque lilac cones with hard
   edges; one sticks out west over the void as a solid wedge (`a1_sheet.jpg` left, `a4_down.jpg`). The two
   follow spots are grey translucent polygons that cut across the proscenium (`e14_floor_stage.jpg`,
   `e11_rim_stage.jpg`). The sheet has four thin white beams fanning up from the north-west roofs, soft-edged and
   fading with height. Needs an additive beam shader (soft radial falloff, fade along length, no depth write),
   4 or 5 sky beams from the big dome at (-90, -28.6) and the theatre roofs, and stage spots that end in a warm
   pool on the stage floor instead of a visible cone base.
5. **MODEL** The north skyline has holes and no height. The sheet's north edge is an unbroken range of about
   eight fronts, a central triumphal arch, towers with pennants, all higher than anything else. The build has
   three fronts (15, 11 and 13 m; x -82..-34.5) with a 6.8 m gap; Hexwood's green neon, purple cathedral and
   timber houses show over and between them in every aerial and from the rim (`a1`, `a7_row_low.jpg`, `e13`).
   The theatres are also bare boxes on the sides and back (`a7`, `a2`). Do: raise the fronts to 17 / 14 / 16 m; turn
   the Witch Walk gap into the sheet's central arch (a 12 m gate block with two 20 m towers, cupolas and flags,
   alley passing through at 4.5 m clear); add an attic screen wall with bulbs along the whole north border behind
   the roofs to hide Hexwood; give the side walls pilasters, a cornice and lit windows.
6. **MODEL** The palace is a flat slab with kiosks on it. Sheet (crop x 20..260, y 30..620): a rotunda with a
   crimson and gold dome about as wide as a theatre front, a second smaller domed tower below it, and terraces
   stepping down the west side with umbrellas, gazebos and roses. Build: one +10 terrace 12 m wide, three domes of
   radius 4.6, 3.0 and 2.4 m (`a9_palace.jpg`, `e30`, `e31`), and east faces toward the wing and yard that are 8 to
   12 m of blank ivory with a few 1.3 m cards and gold brackets (`a6_stage_low.jpg`, `e16_wing.jpg`, `e17_yard.jpg`).
   Do: split the terrace into +10 (north), +13 (a raised belvedere round the great dome) and +7 (south end, level
   with the club roof, replacing the bridge's drop); arcade the east faces with full-height arched bays (3.2 m
   wide, curtains, chandeliers, as `supper_row` does) and a balcony at +4 over the wing.
7. **ASSET** (`asset_court_kit.py` dome / turret) The great dome. Wanted at (-90, -28.6) on the palace roof:
   drum 14 m diameter x 7 m high with 12 arched lit windows and paired columns, crimson dome 8 m high with 16 gold
   ribs carrying bulbs, gold lantern and pennant, top at about +30; a second at 9 m diameter for (-95.6, -75.6).
   6k to 9k triangles each. Crop of the sheet: x 40..220, y 30..260.
8. **ASSET** (`asset_court_kit.py` banked curved seating tier) The house is half the sheet's size. Sheet (crop
   x 500..800, y 240..500): two banks of about 8 rows each, 22 to 25 m wide, separated by a 3 m cross-walk with a
   swagged, lamp-topped balustrade, red-carpet stairs down both flanks. Build: one fan, 12 rows, radius 7.5 to
   18.9 m, 279 seats, rising only to the +4 plateau. Wanted: keep the lower bank (-1.5 to +4), add an upper bank
   of 7 rows from radius 22 to 29 m rising +4.5 to +8 as a grandstand whose arcaded back wall replaces the backs
   of the Encore Walk houses (x -48); the rim walk becomes the cross-walk between them. Crimson seats, gold row
   ends, bulbs on each riser.
9. **MODEL** Windows (the modeller's part of the blank-card problem). Recess every `revue_glow` bay 0.5 m, put a
   darker amber back plane (#c8641e, emissive 1.0) behind it, hang a tied-back pair of `rp.curtain` in each, a
   `rp.chandelier` in each bay over 2 m wide, and gold mullions on the palace windows. The fan windows need a
   lit amber field with a crimson valance, not `#ff9a8a` at 1.6 which clips to pink-white (`e04_marquee_main.jpg`).
10. **LIGHT** Window glow. Even after finding 9 the glazing needs a shared treatment: a vertical gradient
    emissive (hot at the sill, dark at the head), bloom, and a warm spill quad on the paving in front of every
    arcade bay. Reproduces the sheet's supper-club arcades (crop x 280..1000, y 700..1080) where the windows are
    the main light source of the south half.
11. **MODEL** The south edge is a blank wall. `outer_walls` puts a 9 m `stone_castle` wall along y -99.6; it
    renders lilac, stands 2 m above the club roof terrace so the terrace looks at masonry (`e36_club_roof.jpg`,
    `e35_bridge.jpg`), and is the largest single surface in the sheet-view aerial. The sheet's south edge is the
    club fronts themselves, two storeys of glowing bays with balconies over a cliff. Within the one-wall rule:
    raise the club range to 11 m with crimson roofs so it tops the wall from x -100 to -38, dress the wall's inner
    face between buildings with the `arcade()` treatment (lit niches, gold string course, balustrade and lamps
    on the wall head), and move the Stage Door roof terrace up to +9.2 so guests see over the wall.
12. **ASSET** (`asset_rock.py`) Cliffs. Outside the south wall are 12 `rock_large` and 12 pines in a line, the
    pines wearing fairy lights so they read as Christmas trees (`a1_sheet.jpg` bottom). The sheet (crop x 0..1100,
    y 1000..1227, and the west edge x 0..120) has a grey crag 15 to 20 m high with rose thickets, cypresses, lit
    arched vaults in the wall foot and mist. Wanted: a cliff band 80 m long along y -100..-108 from z -18 to 0,
    and one 78 m long down the west side x -100..-108 from z -18 to +6, 10k to 15k triangles together.
13. **MODEL** The rotunda. Sheet (crop x 800..1000, y 660..1000): a free-standing two-storey round supper club,
    crimson dome, curtained glowing bays all round, a ring balcony with umbrellas, and a curved terrace below it.
    Build: half a drum of radius 8 m glued to the south wall, 13.5 m high, lower than the wall towers
    (`a8_supper_low.jpg`). Make it a full circle centred about (-55, -92), radius 7, drum to +6, upper drum to +10,
    dome to +15 (it must clear the wall by 5 m), bays glowing on all sides.
14. **MODEL** The east side and the gate. Sheet (crop x 1150..1312, y 200..1000): a pale promenade about 10 m
    wide with lamp standards both sides every 5 m, a long red-carpet stair beside it, and a domed gate pavilion
    (arch between two cupola towers with flags). Build: pink cobble, the hub's crenellated lilac wall with ivy,
    benches, and a gate that is one gold arch band on two 6 m posts; from the hub side the gatehouse is plain
    lilac blocks (`e01_hub_approach.jpg`). Do: pave Encore Walk in `plaza_stone` with the carpet full length, face
    the hub wall's inner side with the arcade treatment, and build the gate as twin 12 m ivory towers with crimson
    cupolas (`rp.dome`, r 1.8) and the bulb arch between.
15. **MODEL** Cypresses, roses, blossom. Add about 35 cypresses 5 to 7 m tall (model a 10-sided dark cone in
    `revue_parts.py`; `topiary_cone` at scale 1.2 is a 2 m shrub) in pairs at every stair head, along the palace
    west rail, both sides of the bowl cheeks and the south wall head; about 40 more `bush_rose` massed in threes
    spilling over every retaining-wall head (south rim y -80, cluster wall x -48, palace rail); 6 more
    `tree_blossom` in magenta along the Row at x -38, -48, -58, -70, -78, -86 as the sheet's north terrace has.
16. **MODEL** Lamps. The sheet has a triple-globe standard on every balustrade pier, about every 4 m. Build: 22
    `lamp` props and 17 tall posts in the whole land; the rim walk has 5. Add about 60 emissive-only globe lamps
    (no `nk.light`) on the piers of the rim rail, terrace rail, Grand Stair, south wall head and Encore Walk.
17. **MODEL** No theatre has a name. Marquee fascias and blade signs are bulbs on blank red (`e04`, `e06`,
    `e42_blade.jpg`); the only lettering on the Row is "Witch Walk" and Hexwood's sign showing through it. Put
    `nk.sign(..., style="marquee")` names on each marquee front and vertical letters on each blade sign.
18. **MODEL** Stage details. A pale pink lobed cut-out about 5 m wide stands centre stage and reads as an
    unlit placeholder (`e14_floor_stage.jpg`, `e15`); make the upstage drop deep crimson with a gold sunburst. The
    two spot towers on the rim are black 1.9 m boxes on black lattice (`a7_row_low.jpg`): gild the lattice and
    give the platform a crimson skirt.
19. **MODEL** The Crown Rail. Enlarge the deck to 9 x 6 m (extend south to y -51) or turn the nook to face
    west down the Row, so the bench looks along the marquees instead of into the back of the gate arch.
20. **SYSTEM** Outside the west and south rim the world is a flat black plane to the horizon (`a9_palace.jpg`,
    `e34_terrace_west.jpg`, left half of `a1_sheet.jpg`). The sheet has violet mist lapping the cliff foot, far
    mountains and a moon. Needs a shared backdrop for all rim lands: a mist plane at about z -12 with soft fog
    and a lit horizon, so terraces that look outward have something to look at.

## The three changes that would most improve the likeness next round

1. Swap the shell for the gold scalloped proscenium standing 5 m above the palace rail (finding 1), and make
   the great dome a real landmark (findings 6, 7).
2. Remove all seven LanternTown buildings and close the north skyline (findings 3, 5): ivory, crimson and
   gold only, nothing of Hexwood visible from inside the land.
3. Light every edge (findings 2, 9, 16): until the lighting agent's bulb system lands, double the bulb radius,
   tint them warm, and put lamps on every balustrade pier so the aerial shows lines of light, not specks.
