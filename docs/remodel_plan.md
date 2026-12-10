# Nocturne remodel: master plan

Status: phase 1 (foundation, whole-park block-out, The Promise built as the exemplar) is done and runs from a
scratch overlay. It is NOT yet installed over the live park: see "Installing" at the end.

The old park was a flat disc 336 m across with a 60 m ring road: gate to a land took over a minute, nothing
rose or fell, and every land could be seen from every other. The new park is a walled 200 x 204 m city that
climbs 12 m from the gate to the castle, with streets instead of lawns and one landmark revealed at a time.

Source of truth for every number below: `blender/scripts/park.py` (frozen: land scripts read it, never edit it).

## 1. Coordinates and the shape of the park

Blender: +X east, +Y north, +Z up, metres, origin = the fountain of The Promise. three.js: (x, z_up, -north).
All positions in this document are Blender (x, y) unless marked.

```
 y=104 +-----------------+-----------------+-----------------+   castle on its crag at y~128 (skyline)
       |  HEXWOOD north  |   GILDED COURT  |  CIRCUIT north  |
       |  Gallows Hill   |   upper  +9     |  coaster yard   |   +12 at the north wall
       |  +10            |   ------stair-- |  +5 (.. +9 at   |
       |  Crooked Mile +6|   lower  +5     |   the postern)  |
  y=40 +----+       west postern (-44,72) / east postern (44,72)   +----+
       |    +------------+--court gate-----+-------------+        |
       | HEXWOOD south   |  canal +0.35 / bank +5        | CIRCUIT south
       | midway +3       |  THE PROMISE  +3  (fountain)  | boulevard +3
       | manor rise +5   |  hexwood gate / circuit gate  |
 y=-22 +------witch walk-+-+                           +-+-smuggler's stair-+
       |  VELVET REVUE     |  Cross Keys  +3           |  SIREN'S LAGOON    |
       |  Marquee Row +3   =revue gate     lagoon gate=   Harbour Street +3 |
       |  theatre court +1 |  Lantern Row 0 -> +3      |  sunken lagoon -3  |
       |                   |  arrival court 0, gate    |                    |
y=-100 +-------------------+-----------+---------------+--------------------+
      x=-100             -26           0              26                  100
```

| land | footprint (x0, x1, y0, y1) | levels |
|---|---|---|
| hub "The Promise" | (-26, 26, -100, -22) + (-34, 34, -22, 40) | arrival 0, Lantern Row ramps 0 to +3, plaza +3, quay +0.9, water +0.35, north bank +5 |
| court | (-44, 44, 40, 104) | lower +5, upper +9, keep and castle rise behind |
| hexwood | (-100, -34, -22, 40) + (-100, -44, 40, 104) | midway +3, manor rise +5, Crooked Mile +6, Gallows Hill +10 |
| circuit | (34, 100, -22, 40) + (44, 100, 40, 104) | boulevard +3, Neon Row and coaster yard +5, ramp to +9 at the postern |
| lagoon | (26, 100, -100, -22) | Harbour Street and headland +3, sunken lagoon -3 |
| revue | (-100, -26, -100, -22) | Marquee Row +3, sunken theatre court +1 |

Walking times at 4.4 m/s from the spawn (0, -95): Revue and Lagoon gates 19 s, the fountain 22 s, Hexwood and
Circuit gates 31 s, Court gate 32 s. Running (8.6 m/s) halves these.

### The seam height (the one rule that lets six people build at once)

`park.base(x, y)` depends on northing only:
`3*ss(-80,-46,y) + 2*ss(22,36,y) + 4*ss(44,72,y) + 3*ss(76,100,y)` (ss = smoothstep), i.e. 0 at the arrival,
+3 from y -46 to 22, +5 at y 36..44, +9 at y 72, +12 from y 100.
`nk.terrain()` blends every land's own height function to `base` within 3 m of any border shared with another
land. So lands always meet without a step, whatever they do inside.

### Portals: the only crossings

| id | lands | (x, y) | z | width |
|---|---|---|---|---|
| revue_gate | hub, revue | (-26, -40) | 3 | 7 |
| lagoon_gate | hub, lagoon | (26, -40) | 3 | 7 |
| hexwood_gate | hub, hexwood | (-34, 4) | 3 | 7 |
| circuit_gate | hub, circuit | (34, 4) | 3 | 7 |
| court_gate | hub, court | (0, 40) | 5 | 10 |
| witch_walk | hexwood, revue | (-64, -22) | 3 | 6 |
| smuggler_stair | circuit, lagoon | (64, -22) | 3 | 6 |
| west_postern | court, hexwood | (-44, 72) | 9 | 6 |
| east_postern | court, circuit | (44, 72) | 9 | 6 |

Each land keeps a flat apron 4 m deep at z on its side and leaves the opening clear. The two rings
(hub - hexwood - court - circuit - hub and hub - revue - hexwood / hub - lagoon - circuit) mean no dead ends.

### RIM: who closes what

Nobody sees or walks out of a land except through a portal.
* The land EARLIER in `park.ORDER` (hub, court, hexwood, circuit, lagoon, revue) owns the wall on a shared
  border; the park's outer wall belongs to whoever touches `park.BOUNDS`. `nk.rim(h)` builds exactly that with
  portal gaps and piers. The hub closes all its own borders by hand (see build_hub `rim()`).
* Replace any stretch of wall with house backs, cliffs or planting. Walls 3 m or higher are OCCLUDERs.
* Backdrop may stand up to 40 m outside BOUNDS (the castle crag, the dark tree line south of the gate). Put it
  in the skyline (`nk.sky()` / `vis="sky"`) only if other lands must see it.

## 2. Design rules for every land

1. Enclose. Every walkable street has fronts or planting on both sides; nothing ends in a lawn.
2. Change level at least three times on the way through: stairs, a ramp, a bridge, a balcony or a sunk court.
3. One landmark per view. Bend or gate a street before the next big thing; the castle is the only thing
   visible from the arrival.
4. Eye level is dense: a lamp every 8 m, something to sit on every 15 m (guests sit on every `bench` and
   `cafe_chair` PROP mark for free), planters at house fronts, strings overhead above 7 m.
5. Places for two: benches for two, balconies, bridge crowns, quays. Each land has two DATE nooks (below).
6. Performance: stay inside the budget table in section 5.

### DATE nooks (new mark kind)

`nk.date_spot(id, pos, yaw, mascot=None, name="", style="bench")` writes
`{kind: "DATE", id, pos, yaw, props: {type: "nook", mascot, name, style}}`: pos = centre of the floor, yaw = the
way the open front and bench face, about 3.5 m clear around it. The dates module builds the nook from the mark.
Wheel, carousel and boat dates use the RIDE marks, treats the nearest STALL, photos the nearest PHOTO.
Built so far: hub `hush_garden` (-21.4, -60.5) and `kissing_bridge` (5.6, 24.9 on the quay); two placeholder
nooks per land (`<zone>_nook_a/b`). Names are placeholders: take the final ones from bible/v2 (the spine names
the hub's "Dry Side of the Wing" and "The Late Landing").

## 3. The foundation

### Authoring (blender/scripts/nk.py; read build_hub.py top to bottom first)

| call | what it gives |
|---|---|
| `nk.begin(zone)` | start a land |
| `nk.terrain(height, material, hole)` | the ground mesh AND the exported 1 m height field. `hole(x, y)` opens a cell for a stairwell or pit |
| `nk.ground(x, y, ref)`, `nk.at(x, y, dz)` | walkable height (terrain or deck; `ref` picks the level) |
| `nk.pave`, `nk.disc_on`, `nk.road_on` | paving draped over slopes |
| `nk.deck`, `nk.terrace`, `nk.ramp`, `nk.stairs`, `nk.bridge` | walkable structures (exported as walk triangles); `bridge` returns `top(t)` |
| `nk.wall`, `nk.rail`, `nk.rim` | walls with colliders (height-ranged), balustrades, the land's edge |
| `nk.water(poly, z)` | a sheet of water plus a WATER mark: nobody wades where the bed is 0.25 m or more under it |
| `nk.lt(name, x, y, yaw)`, `nk.lt_size` | a LanternTown building on a plinth, collider, and OCCLUDERs from its measured profile |
| `nk.occluder(a, b, z0, z1)` | declare an opaque upright rectangle (cliff, terrace wall) |
| `nk.put`, `nk.row`, `nk.scatter` | kit props on the ground with their colliders |
| `nk.garland(a, b, sag)` | lantern strings |
| `nk.lane(id, points)` | PATH that follows slopes, stairs and bridges (guest lanes `lane_<zone>_<n>`, the parade route) |
| `nk.date_spot(...)` | a DATE nook |
| `nk.sky()` | geometry that stays drawn from other lands |
| `nk.capture(script)`, `cap.take(region, to=(dx, dy, dz), yaw)`, `cap.rescue()` | transplant pieces of a legacy land (geometry, marks with their ids, DYN groups) |
| `nk.carve`, `nk.clear_portals`, `nk.reground` | block-out tools |
| `nk.audit(zone)` | prints any gameplay mark of the pre-remodel manifest that the new script lost |

New kit props (kit.glb, 46k tris total): bush_round, bush_flower, bush_rose, fern, grass_tuft, flowerbed,
topiary_ball, topiary_cone, ivy_wall, vine_hang, tree_oak, tree_willow, tree_birch, tree_maple, reeds,
lily_pads, rock_small, rock_large, rose_arch. Sheet: `blender/previews/kit_sheet.png`.

Build to a scratch tree with `NK_OUT=<dir>` (writes `<dir>/assets/glb`, `<dir>/data/manifest`); without it the
script writes the live `web/`. Shipped files must not contain "/Users/" (checked: none).

### Runtime contract (web/src/core/world.js)

* GROUND mark per land: `{x0, north0, nx, ny, cell, heights (cm, -32768 outside), holes, walks}`.
* `world.ground(x, z, y)`: highest surface at or below y + 0.55, else the lowest. `world.walk(pos, dx, dz, r)`:
  moves on the ground, refuses climbs over min(0.55, 0.14 + 1.3 * run), drops over 1.25 m and deep water,
  slides along. Colliders may carry `y0`/`y1`. Player, camera, mascots (walk and teleport), guests, parade
  (floats, bearers, confetti) and fast travel use it.
* `world.vis`: land culling (a land's street scenery is drawn when the camera is in it, within its `reveal`
  metres, or the land is listed under `sees`; +7 m per metre the camera is more than 9 m above ground), distance
  limits per building or prop chunk, and occlusion culling from OCCLUDER marks (a horizon buffer; errs towards
  drawing). `vis.force('all' | [zones])` for rides with a view, `vis.occlusion(false)` to compare.
* `world.reach()`: flood-fills from the spawn and returns the gameplay marks nobody can get to. Run it in the
  console (`__nk.world.reach().unreachable`) after every build. Currently: none unreachable.
* `data/layout.json` (from park.py): bounds, land rectangles, reveal, portals, spawn. The map (play/map.js) and
  the zone table are drawn from it and from the manifest (lanes, WATER, tracks, RIDE/DYN marks).
* Guests (modules/guests.js): walkers take y from lanes; standers stand on `world.ground`; chat groups stand
  beside lanes (one per 80 m); parade watchers line the PATH `parade`; walkers step off the route while it
  runs. Nothing in it is tied to coordinates any more.
* Parade: PATH `parade` with `props.lateral` (bearers' offset). The hub's route climbs the Row on the east
  side, circles the fountain (r 12.5) and descends on the west side.

## 4. The Promise as built (the exemplar)

Arrival court (0) and the golden gate at y -86; Lantern Row (13 m between fronts, 11 LanternTown houses,
zigzag strings at +8) climbing to Cross Keys, the cross street to the Revue and Lagoon gates; the upper Row
through the wisteria arch into The Promise (r 17.5, ring of nine houses, crown of strings to the statue);
alleys west and east to Hexwood and the Circuit; the Moonwater canal across the north side with a quay 2 m
below the plaza (two stairwells, a walk under the bridge, grated tunnel mouths so the water seems to run on
into Hexwood and the Circuit); the humped Kissing Bridge from +3 to the bank at +5 and the Court gate. Behind
the west row, through a rose arch between two houses, the Hush Garden. All legacy hub marks are kept (ids in
section 6); the fountain, statue, wishing bowl, gate, crest arch, shop fascias, stalls, lectern, fingerpost and
way-signs are transplanted with their wording, arrows turned to the new geography.

## 5. Performance

Measured in the in-app browser, 836 x 773 buffer, quality Medium, 483 guests, occlusion on, frame time from 30
forced frames closed by a GPU sync (the pane was in the background, so treat the milliseconds as relative):

| view | triangles | calls | frame |
|---|---|---|---|
| old park, spawn (baseline before the work) | 5.91 M | 1093 | 42 fps on screen |
| spawn, looking up the Row | 2.64 M | 1168 | 7.1 ms |
| mid Row | 2.19 M | 1005 | 5.3 ms |
| The Promise, looking north | 0.78 M | 527 | 3.9 ms |
| The Promise, looking south down the Row | 1.94 M | 900 | 5.4 ms |
| bridge crown, looking south | 2.58 M | 1036 | 6.4 ms |
| quay | 1.29 M | 714 | 3.8 ms |
| Court gate / upper Court | 0.41 M / 0.20 M | 370 / 175 | 3.8 / 2.9 ms |
| Hexwood gate / Circuit gate | 1.50 M / 1.54 M | 792 / 696 | 5.3 / 5.0 ms |
| Lagoon gate / Revue gate | 1.28 M / 1.34 M | 575 / 650 | 4.6 / 4.7 ms |

An earlier on-screen run (pane visible, machine busy with other agents) gave 36-42 fps at the spawn, 55-59 on
the Row top and plaza, 60 in the Court. A clean on-screen fps pass on an idle machine is still owed.

The cost is the full-detail LanternTown houses (60k to 180k triangles each; they are 70 percent of the
spawn view). Budgets, per land, for any single view from a walkable spot:
* at most 12 LanternTown houses in the frustum, 1.5 M triangles, 900 draw calls;
* nk geometry of the land under 250k triangles, props under 400 marks, lights under 40;
* never more than one long straight street: break sightlines with a gate, a bend or a level change, and let
  `nk.lt` occluders do the rest (check with `__nk.world.vis.hidden` and `vis.occlusion(false)`).
The hub's two long views (spawn up the Row, bridge back down it) are over budget at 2.6 M: see section 8.

## 6. Marks every land must keep (ids of the pre-remodel manifests, `nk.audit` checks them)

* hub: GAME wish; SHOP first_glance, exchange; STALL gate_cup, banner_crepe, last_sun; STAMP hub;
  BILLBOARD menu_board, poster_luna, key_art, poster_astraea; SPAWN player; FIREWORK castle (x5);
  SHOW/STAGE parade, fireworks; PHOTO hub_promise, hub_arch, hub_stair; PATH parade, lane_hub_*.
* court: MASCOT knight, valkyrie; STAMP court; PHOTO court, court_valkyrie, court_throne, court_carousel;
  DYN/RIDE carousel; SEAT court; SHOW/STAGE changing; SHOP armoury, voss_vow; STALL marble_kiosk, swan_step,
  fountain_cups; BILLBOARD poster_knight, poster_astraea, zone_court.
* hexwood: RIDE manor, ferris; DYN ferris_wheel, gondola, spin_hexstar, spin_swinger; GAME ringtoss,
  highstriker; STALL candy_hex, madams_pour, ring_rind; SHOP filigree_brim, charm_cabinet; SHOW/STAGE
  paperstar; PHOTO hexwood_moon, hexwood_manor; STAMP hexwood; MASCOT witch; BILLBOARD poster_luna,
  zone_hexwood, poster_witch, poster_argent.
* circuit: RIDE coaster; DYN coaster_car, sway_claw, spin_halo_a, spin_halo_b, spin_heart; PATH coaster;
  SHOP riot_wear, cartridge_heart; STALL noodles, amp_sugar, love_byte; GAME claw, rhythm; SHOW/STAGE
  soundcheck; PHOTO circuit_wings, circuit_arch, circuit_lovebyte; MASCOT roxy; STAMP circuit; BILLBOARD
  poster_roxy, poster_indigo, zone_circuit, poster_violette.
* lagoon: RIDE boat, swingship; DYN boat, swing_ship; PATH boat; STALL sirens_kiss, dock_salt, tideglass;
  SHOP keel_compass, pearl_counter; SHOW/STAGE watch; GAME cannon; PHOTO lagoon_falls, lagoon_ship,
  lagoon_moon; STAMP lagoon; MASCOT pirate; BILLBOARD menu_board, zone_lagoon, poster_pirate, key_art.
* revue: SHOW/STAGE cabaret; DYN sway_spot_l, sway_spot_r, spin_search_l, spin_search_r; SEAT revue; PHOTO
  revue_mirrors, revue_marquee, revue_stage; SHOP wig_crown, encore_perfume; STALL powder_sweet, orange_peel,
  stage_door; MASCOT princess; STAMP revue; BILLBOARD poster_luna, poster_argent, poster_princess, zone_revue.
Plus, new in every land: two DATE nooks, guest lanes `lane_<zone>_<n>` that follow the ground, GROUND.

## 7. Work split for the land agents

One agent per land, one file each, no shared edits:

| agent | owns | reads |
|---|---|---|
| court | blender/scripts/build_court.py | bible/v2/land_court.md, legacy/build_court.py |
| hexwood | blender/scripts/build_hexwood.py | bible/v2/land_hexwood.md, legacy/build_hexwood.py |
| circuit | blender/scripts/build_circuit.py | bible/v2/land_circuit.md, legacy/build_circuit.py |
| lagoon | blender/scripts/build_lagoon.py | bible/v2/land_lagoon.md, legacy/build_lagoon.py |
| revue | blender/scripts/build_revue.py | bible/v2/land_revue.md, legacy/build_revue.py |
| hub polish (optional) | blender/scripts/build_hub.py | bible/v2/land_hub.md |

Frozen for all of them: park.py, nk.py (ask the coordinator for an nk addition rather than editing it),
build_kit.py, web/src/core, web/src/modules, lt_profile.json. Web files that hold old absolute coordinates
belong to ONE follow-up web agent, not to the land agents (section 8).

Brief for each land agent (fill in the land):

> Rebuild <LAND> of Nocturne to final quality in `blender/scripts/build_<zone>.py`. Read
> `docs/remodel_plan.md`, then `blender/scripts/build_hub.py` top to bottom (the exemplar), then your land book
> `bible/v2/land_<zone>.md`. Your footprint, levels, portals and border rules are in the plan and in `park.py`;
> do not edit park.py, nk.py or any other land. Keep the block-out's levels unless your land book needs
> otherwise, and keep `park.base` on every shared border (nk.terrain does it) and a flat 4 m apron at each
> portal. Replace the transplanted legacy scenery street by street with LanternTown buildings (high LOD only,
> `nk.lt`), terraces, stairs, bridges, planting and set dressing so every street is enclosed and changes level;
> keep every mark id in section 6 (`nk.audit` must print ok), re-lay rides by moving their marks/PATHs and DYN
> groups (ride code is data driven: do not edit web/src/rides), keep the writer's sign wording from the legacy
> script, name the two DATE nooks from your land book and make each a real place for two. Build with
> `NK_OUT=<scratch>` first and look at it through the overlay server; then verify in the browser console:
> `__nk.world.reach().unreachable` is empty, each view is inside the budget of section 5, no "/Users/" in the
> GLB or manifest. Do not use Tripo. Everyone is an adult; flirtatious, never explicit.

Land-specific notes:
* court: the two bands of the old court sit on the two terraces; the keep (tower_keep_royal) should close the
  axis at about (0, 99) and the castle_royal skyline piece is already on the crag at (0, 128, z 13.5). The
  FIREWORK and fireworks STAGE marks live in the hub script at the castle's position.
* hexwood: the wheel's plane must stay north-south (ferris code assumes it); its axle is now at about
  (-73, 82) on Gallows Hill (+10).
* circuit: the coaster PATH still overhangs the east wall by 34 m (x up to 134) over a non-walkable apron,
  and the east wall is left open there. Re-lay PATH `coaster` inside x <= 100 (66 x 68 m today; the yard is
  56 x 64) or stack it over Neon Row; coaster.js follows the PATH.
* lagoon: water is at -2.94 and the bed 0.12 m under it, so guests paddle across the old lagoon floor; build
  real quays and deep water (`nk.water` + a bed 0.25 m or more below). boat.js and stages.js (Night Watch)
  hold absolute landmarks (see section 8).
* revue: the theatre block is transplanted whole at +1 in the south-west; Marquee Row at +3.

## 8. Not finished

* Not installed: the live `web/` still serves the old flat park (with a legacy `data/layout.json` so it keeps
  working, map included). See below.
* The five lands are block-outs: transplanted legacy pieces on new terraces, placeholder nooks, plain rim
  walls, colliders carved only at portals and stairs.
* Hub: the plaza ring and the Row are over the triangle budget in the two long views; options are fewer or
  lighter houses on the Row's far half, a gatehouse that narrows the first view, or tightening occluders
  (the ring is one or two horizon bins from being hidden at the spawn). The gate is the old golden gate, not
  a LanternTown gatehouse. Two of the four hub BILLBOARD marks were not re-placed (key_art at the old gate,
  poster_astraea on the old castle). The hub's zone name still reads "Entrance Plaza" (web/data/park.json, writer's file).
* Web code still holding old absolute coordinates or y = 0: `rides/boat.js` (FALLS, SHIP, KISS, float and
  wake heights), `shows/stages.js` line 559 (SHIP) and the stage fallbacks, `rides/carousel.js` (centre
  fallback), `rides/coaster.js` (fallback track), `shows/finale.js` (sky writing at (0, 96, -140), still
  roughly over the castle), `audio/ambience.js` positions, ferris/swing-ship legs assuming ground 0. They work
  where a mark exists; the rest needs one web pass after the lands settle.
* Mascots are not culled by land (about 50k triangles each, always drawn); prop chunks have no boxes, so
  occlusion only hides buildings.
* On-screen fps on an idle machine was not measured (section 5).

## Installing the remodel over the live park

Everything new is in place except the six land scripts and their outputs. The pre-remodel scripts, manifests
and GLBs are preserved in `blender/scripts/legacy/` (`build_*.py`, `manifest/`, `glb/`).

```
cd blender/scripts
for z in hub court hexwood circuit lagoon revue; do cp new_$z.py build_$z.py; done
python3 park.py                                   # writes the new web/data/layout.json
for z in hub court hexwood circuit lagoon revue; do
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P build_$z.py -- --no-preview
done
```

Until then the remodel is viewable from a copy of the build kept in `remodel_preview/` (the six new GLBs,
manifests and the new layout.json): `python3 remodel_preview/overlay_server.py` serves them on top of the live
`web/` at http://127.0.0.1:8831/?auto . Delete `remodel_preview/` after installing.
