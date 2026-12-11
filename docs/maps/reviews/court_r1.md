# The Gilded Court: adversarial review, round 1

Target `docs/maps/codex/court.png`. Build `build/v3/assets/glb/court.glb` (10.5 MB) as served on 2026-12-10.
Screenshots: `/tmp/claude-1005/s/946835803444/scratchpad/review-court/r1/`.
Matching aerial (put this next to the sheet): `r1/a1_sheet.jpg`. Others: `a1b_sheet_low.jpg`, `a2_east.jpg`,
`a3_west.jpg`, `a4_down.jpg`, `a5_castle.jpg`, `a6_front_low.jpg`; eye level `e01` to `e39`.

## Scores

| axis | score | why |
|---|---|---|
| silhouette and landmarks | 4 | Gate, rotunda dome and four pavilions read; the backdrop does not: a dark brown brick clock tower stands in front of a flat white toy castle on an invisible crag with invisible falls. |
| terrain and verticality | 6 | +8/+13/+18/+24 are real walls and real stairs; but it is 3 broad shelves where the sheet stacks 6 narrow ones, and the crag behind does not rise above the rampart. |
| layout fidelity | 5 | Axis, pools, pavilions, east rotunda, stage on axis are right; no diagonal stairs, no round fountains, no pergolas, no gazebo ring, west garden is a lawn. |
| architecture and density | 4 | About 1 structure per 600 m2 above the lower terrace; the sheet has one every 10 m. Retaining faces are blank marble with pilasters. |
| materials and colour | 5 | Marble and crimson are right; every "gold" dome renders dark copper-brown, the curtain walls render mauve-grey, the castle is untextured white with slate-blue cones. |
| light and mood | 6 | Warm pools around lamps work; balustrades, wall tops, domes and the castle are unlit, so the land is cream with dark caps, not gold. |
| eye-level richness | 5 | Gate view and carousel are good; the west half of the middle and upper terraces, the rampart walk and the keep door are bare. |
| walkability and scale | 7 | `reach()` reports nothing of court unreachable, all stairs climbed; two bad nook/photo placements, lions and statues undersized. |

## The modeller's claims, checked

* "Everything from the sheet is in": false. Missing outright: round tiered fountains (sheet has 6), rose pergolas
  (2 long ones), gold-domed gazebos (sheet has about 9, build has 1 green-roofed bandstand), diagonal stairs (2),
  banked red seating in front of the stage, the gold stage shell, the domed gate pavilions at the posterns, the
  step-towers along the side walls, the falls under the south wall, searchlight beams, a visible crag, visible
  waterfalls, lamps on balustrade piers.
* "Waterfalls are simple quads": true and worse than stated. `rampart()` draws 4 strips of 4 flat quads from
  z 23.5 down to z 2 at y 107 to 114. Their TOP is below the rampart floor (+24) and behind a 3.2 m wall plus
  crenels, so they cannot be seen from any walkable point in the land (`e32_rampart_north.jpg` is a blank wall;
  `e33_rampart_castle.jpg` shows none). They appear only from the air as four pale-blue rectangles (`a4_down.jpg`).
* "Cramped pocket nook": true (`e16_pocket.jpg`): the 6 x 7 m balcony is filled by the date settle with its red
  drapes; the view from the entrance is a black box.
* "Rampart view dominated by the stage arch crown": true (`e30_rampart_south.jpg`): PHOTO `court_rampart` at
  (6, 95) stands 1.5 m behind the arch of rings.
* "Only 3 LanternTown buildings": true (`bandstand_cupola`, `tower_keep_royal`, `castle_royal`). Two of the three
  are the worst-matching objects in the land (findings 1, 2).

## Findings (most damaging first)

1. **MODEL** The keep is the wrong building. `tower_keep_royal` at (0, 104) is a dark brown brick clock tower with
   stained glass (`e02_gate_out.jpg`, `a5_castle.jpg`, `e39_east_stair_rampart.jpg`); it is the first thing seen
   through the gate and it blocks the castle. The sheet's axis ends in an ivory and gold castle front: a 12 m wide
   stair, a 6 m gold arched door, two 9 m crimson banners, lit windows. Remove the LT keep; build an ivory
   gatehouse front (reuse `arch_wall`, `drum_tower`, `banner`, `blind_arcade(lit=True)`) about 22 m wide and 16 m
   high with a gold door, and a stair up to it from the keep walk.
2. **ASSET** The castle. `castle_royal` at (0, 136) is flat untextured white with slate-blue cone roofs and a
   few yellow window cards (`e33_rampart_castle.jpg`); the sheet's castle (crop x 440..1000, y 0..170 of the
   sheet) is ivory stone covered in lit gold windows with gold spire caps and crimson banners. Needs a "gilded
   castle" skin or model: about 50 m wide, 45 m tall, ivory `marble`/`stone_castle` walls, gold finials and
   cornices, 150+ emissive windows, 8 k to 15 k triangles, sky-visible, base at +42 on the crag (finding 3).
3. **MODEL** The crag and falls do not exist visually. The rock is four dark cylinders whose tops sit at +24 or
   below, so nothing rises behind the rampart (`a1_sheet.jpg`: black behind the wall). The sheet's crag is a
   90 m wide grey cliff that climbs about 20 m ABOVE the rampart, with pines on it, and the castle on top. Raise
   the crag to +40..+44 across x -44..44 from y 106 back (faceted cliff, light grey `rock` so it catches light),
   put the castle on it, and let the falls start at the crag lip (+40) so 15 m of each fall shows over the north
   wall. Lower the north wall behind the rampart to a 1 m balustrade so the keep walk looks at the cliff.
4. **ASSET** Waterfall kit. Sheet shows 6 falls on the crag (3 each side, 5 to 9 m wide, 15 to 25 m drop, white
   foam streaks, mist at the foot) plus 6 small ones under the south wall and 2 on the east cliff (crops
   x 360..560, y 60..150 and x 880..1080, y 60..170; x 280..1180, y 1000..1060). Needs a reusable curved fall
   mesh with scrolling streak texture, lip and foam skirt, 300 to 600 triangles each, widths 3/6/9 m.
5. **MODEL** Domes are brown, not gold. All pavilion, tower and gate domes render dark copper with a hot
   highlight (`a1_sheet.jpg`, `e17_pocket_view.jpg`, `e16_pocket.jpg`). The sheet's domes are bright yellow gold
   with ribs and lit lunette windows. Use a lighter, less metallic gold (or `neon_gold`/emissive tint at low
   strength) for dome shells, add 8 marble or bright ribs, and make the drum windows emissive.
6. **MODEL** Too few tiers. The sheet has 6 visible steps between gate and rampart; the build has 3 shelves of
   14 to 18 m depth. Split the middle terrace west of the axis (x -38..-12) into +13 and +15.5 with a balustraded
   face at y 69, and split the upper terrace either side of the stage into +18 and +21 (a 6 m deep promenade
   against the rampart face at y 88..94, which also puts walkers level with the stage). Each new face gets a
   stair, an arcade of blind arches and banners.
7. **MODEL** No diagonal stairs. The sheet's strongest layout lines after the axis are two long straight flights
   running from the stage wings down and outward (north-centre to south-west and to south-east), crossing two
   tiers (sheet x 440..700, y 270..520 and its mirror). Add a 4 m wide flight from about (-9, 78, +18) to
   (-24, 64, +13) and its counterpart on the east as far as the rotunda allows, with balustrades and lamps on
   piers every 4 m.
8. **MODEL** Round fountains are missing. The sheet has six circular tiered basins (turquoise water, tall white
   central jet, ring of small jets): two on the lower terrace corners, two flanking the axis on the middle
   terrace, one in the west garden, one north-east above the rotunda. The build has only rectangular basins. Add
   `round_fountain(r=3.5..5)` (two stacked kerbs, a bowl on a stem, jets, WATER mark) at about (-31, 47) and
   (31, 47) (replacing the outer thirds of the long pools), (-27, 70), (16, 66), (-30, 84) and (32, 90).
9. **MODEL** The stage is a curtain between two posts. The sheet (crop x 590..820, y 170..330) shows a gold
   baroque proscenium about 16 m wide and 10 m high with a crest, swagged red velvet, two gold angels twice
   life size on the shoulders, and five or six banked red steps of seating in front. Build: `e20_upper_stage.jpg`,
   a 14 m curtain, 1.2 m piers, an arch of thin rings. Thicken it: 2 m square gilded piers, a 1.5 m deep gold
   entablature with a broken pediment and crown, side wings with blind arches, angels at scale 2, and a semicircle
   of four red-carpeted steps (y 80..85) in place of the flat marble.
10. **ASSET** Scalloped gold proscenium shell for finding 9 if simple boxes do not carry it: 16 m wide, 10 m high,
    2.5 m deep, gilt baroque scrollwork crest and fluted half-dome, 3 k to 5 k triangles, at (0, 93.5, +18)
    facing south. Sheet crop x 590..820, y 170..330.
11. **MODEL** Gazebos and pergolas. The sheet has about nine small marble gazebos with gold domes (4 to 5 m
    across) on terrace corners and in the gardens, and two rose pergolas about 25 m long on the upper terrace
    (crops x 240..450, y 230..300 and x 960..1130, y 230..300). The build has one green-roofed LT bandstand at
    (-17, 87.6). Replace it with `rotunda(r=2.4, h=4, n=8)` and place six more at about (-36, 80), (36, 91),
    (-14, 70), (20, 64), (38, 66), (-32, 47). Build each pergola as 8 `rose_arch` props at
    3 m spacing over a path at y 86, from x -38 to -14 and from x 18 to 40.
12. **LIGHT** Bulb-lamps on every balustrade pier. The sheet's glow comes from hundreds of small warm points
    along every balustrade, wall top and stair cheek (one every 3 to 4 m). The build's balustrades and wall
    crenels are dark. Needs an instanced emissive bulb/lantern (no real light) with bloom, placed on every
    `balus` pier and every second merlon; roughly 400 instances.
13. **LIGHT** Window and arch glow. Sheet: every blind arch on every retaining face and the whole south wall
    is a lit gold window; pavilion interiors glow amber through red drapes. Build: `blind_arcade(lit=True)` is
    used on only some faces, the east and west curtain walls have none, pavilion backs are dark
    (`a2_east.jpg`, `a3_west.jpg`). Needs emissive window material with bloom on all faces plus a cheap
    interior glow card in each pavilion arch.
14. **MODEL** Side walls are plain stepped grey walls (`a2_east.jpg`, `a3_west.jpg`). The sheet shows ivory
    walls with a small gold-capped turret at every step (about 8 per side), and each postern as a domed gate
    pavilion 10 m tall (crops x 60..180, y 330..480 and x 1250..1370, y 340..480). Add a `drum_tower(r=1.4)`
    at each step of the west and east walls, put a `dome` over each postern, and switch the wall body from
    `stone_castle` (reads mauve) to `marble` or a lighter stone on the inner face.
15. **MODEL** Planting is a fifth of the sheet's. Sheet: 60+ dark cypress in pairs along every face and stair,
    pink rose masses at every corner, box parterre in the west garden. Build: about 20 cypress, a striped lawn.
    Props are at 122 of 400: add about 50 `topiary_cone` (pairs at every stair foot and pilaster on the lower and
    middle terraces) and 40 `bush_rose`/`flowerbed`, and turn the Guild Dais lawn into a hedge parterre.
16. **MODEL** Lions and knights are undersized. Sheet lions (crop x 570..880, y 540..640) are gold, about 4 m
    long on 2.5 m plinths and dominate the middle of the picture; build lions are scale 1.1 beside 4 m stairs
    (`e09_landing_n.jpg`, barely visible in `a1_sheet.jpg`). Same for the marble knights at the keep. Scale both
    to 2.2 to 2.5 and put them on 2.5 m plinths. If the primitive lion does not hold up at that size: **ASSET**
    seated gilt lion, 4 m long, 3 m tall, 2 k triangles, two copies at (±9.2, 63, +13).
17. **MODEL** Carousel plinth. Sheet: the rotunda stands on three concentric steps with a ring of 12 lamp posts
    and crimson banners round it; build: a flat dark ring on the paving (`e11_mid_east_rotunda.jpg`). Add two
    0.3 m ring steps (r 11.2 and 12.4) with walk surfaces and lamps on the outer ring.
18. **MODEL** Nook and photo fixes. Postern Pocket (`e16_pocket.jpg`): widen to 8 x 9 m or move the date spot
    against the west wall facing east so the settle does not block the entrance. PHOTO `court_rampart`: move from
    (6, 95) to (20, 95) looking south-west so the stage arch crown is not in the lens (`e30_rampart_south.jpg`
    versus the clean view in `e39_east_stair_rampart.jpg`).
19. **LIGHT** Searchlight beams and moon. The sheet has four pale beams rising from the crag shoulders and a
    huge full moon low on the right behind the castle. Needs additive beam cones at about (±30, 118) and
    (±16, 122), 60 m tall, slowly swaying, and the sky's moon enlarged and placed north-east of this land.
20. **SYSTEM** Review tooling: the serve command in `LAND_REVIEW.md` is wrong (`build/websnap` serves a directory
    listing); it must be `tools/overlay_server.py build/v3 <port> build/websnap/web`. Also `teleport` into a date
    nook shows runtime date furniture that the land script cannot see in Blender previews; the modeller needs a
    way to preview `date_spot` furniture footprints.

## The three changes that would most improve the likeness next round

1. Replace the brown keep with an ivory and gold castle front, raise a pale crag to +42 behind the rampart with
   the castle on top and falls that start above the rampart (findings 1, 3; 2 and 4 when the assets land).
2. Make the gold gold and the walls glow: bright dome material with lit drums, lit blind arches on every face
   and wall, lantern on every balustrade pier (findings 5, 12, 13, 14).
3. Fill the terraces with the sheet's furniture: two diagonal stairs, six round fountains, seven gazebos, two
   pergolas, a real proscenium with banked seating, triple the cypress (findings 7, 8, 9, 11, 15).
