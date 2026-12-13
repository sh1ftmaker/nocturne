# Brief for a land modelling agent

You rebuild ONE land of NOCTURNE (a three.js browser demo of a fictional adults-only night-time theme park;
content is flirtatious, never explicit) from scratch, as a headless Blender Python script, to match its
canonical map sheet. The owner's instructions: "make a canonical map for the theme park; and sub maps for each
area; and then have Opus model each area from scratch", "Reuse applicable geometries, make new ones that are
not applicable", "make sure the maps include some terrain variation and verticality", and the lands must be
consistent with each other and faithful to the maps.

## Read, in this order
1. `docs/maps/README.md` (shared rules, seam and target heights), then LOOK at `docs/maps/codex/park.png`,
   `docs/maps/codex/<zone>.png` (your sheet: study it closely, list its set pieces and levels before writing
   code) and `docs/maps/plan/<zone>_annotated.png` (measured old layout and the gameplay marks).
2. `docs/remodel_plan.md`: sections 1 to 3 and 5 to 7 (coordinates, RIM rules, the `nk` authoring calls, the
   runtime contract, the performance budget, the list of marks your land must keep). Its heights are out of
   date: `docs/maps/README.md` and `blender/scripts/park.py` are current. Its "keep the writer's sign wording"
   rule is void: signs carry plain names only (the shop, ride or street name), per `bible/v3/STYLE.md`.
3. `blender/scripts/nk.py` (the library), `blender/scripts/build_hub.py` (a worked example), your land's current
   `blender/scripts/build_<zone>.py` and `<zone>_parts.py` if present, and `bible/v3/lands.md` (your land's entry).

## Rules
* You own `blender/scripts/build_<zone>.py` and `blender/scripts/<zone>_parts.py` (put all new helpers and
  new geometry generators there). Do not edit `nk.py`, `park.py`, `build_kit.py`, other lands' files or
  anything under `web/`. If `nk` lacks something, write it in your parts file. Do not commit or push.
* Build ONLY to the shared scratch root: `NK_OUT=/bigdata/agent-tom/projects/nocturne/build/v3`. It writes
  `build/v3/assets/glb/<zone>.glb` and `build/v3/data/manifest/<zone>.json`. Never build into the live `web/`.
  Command (about 5 to 30 s):
  `cd blender/scripts && NK_OUT=/bigdata/agent-tom/projects/nocturne/build/v3 blender -b --factory-startup --python-exit-code 1 -P build_<zone>.py -- --no-preview`
  (Blender here is 5.2 LTS.) The other five lands are being rebuilt by other agents into the same root at
  the same time; their files appear and change while you work.
* Start from an empty land: new terrain function, new street plan drawn from your sheet inside your true
  footprint. Reuse LanternTown buildings (`nk.lt`), kit props, and rides or moving groups rescued from the
  legacy script (`nk.capture` on `legacy/build_<zone>.py`: rides are data driven by their RIDE/DYN/PATH marks,
  so re-lay them by moving marks and groups; do not edit ride code). Model new geometry for everything else
  the sheet shows: cliffs, terraces, retaining walls, grand stairs, bridges, decks, caves, signature set
  pieces. New meshes need proper normals, sensible materials (reuse nk's material names where they fit so
  lands match; add land materials in your parts file), and colliders/walk surfaces through the nk calls so
  the guest can actually walk every stair and deck you draw.
* Keep every gameplay mark listed for your land in remodel_plan section 6 (`nk.audit(zone)` must report
  nothing lost), two DATE nooks named as in `bible/v3/lands.md`, guest lanes `lane_<zone>_<n>` covering all
  your main streets and levels, PHOTO marks at your best views, and the MASCOT marks. Put each mascot's
  corner (her DATE nook) somewhere worth being carried to.
* Stay inside the budget (section 5): about 250k triangles of your own geometry, 12 LanternTown houses in
  any one view, 40 lights, 400 props; break long sightlines; walls 3 m and up get OCCLUDERs.
* Scale: mascots are 2.45 m tall and wide; 3 m clear width and 3.2 m headroom on everything walkable.
* Parametric: read `docs/maps/PARAMETRIC.md`. One PARAMS block at the top of your script defines the land;
  everything else is generated from it.

## Seeing your work (do this constantly; a land you have not looked at is not done)
* Blender previews: `nk.export(name, preview=[(camera_xyz, target_xyz), ...])` renders stills when the build
  is run WITHOUT `--no-preview`; read how `export` does it and where it writes. Fast, good for massing.
* In the game: serve the scratch root over a frozen copy of the site on YOUR port:
  `sbg start land-<zone> -- python3 tools/overlay_server.py build/v3 <port> build/websnap/web` (never `&`/nohup;
  `sbg stop land-<zone>` when you finish). Open `http://127.0.0.1:<port>/?auto` in your own tab of the shared
  Chrome (CDP at http://127.0.0.1:9222: `PUT /json/new?<url>`, drive it over the tab's webSocketDebuggerUrl
  from node 22 scripts, `Page.captureScreenshot`, close YOUR tab with `/json/close/<id>` when done; never
  kill the browser or touch other tabs). Loading takes about 25 s. `window.__nk` exposes the world and
  player: teleport the player to your land (read `web/src/main.js` and `core/player.js` in `build/websnap` for
  what is exposed), take screenshots along every street and from high and low points, and run
  `__nk.world.reach().unreachable` (must be empty for your marks). The other lands in this preview may be
  missing, old or mid-rebuild and will not meet yours at the border until all six are done: judge your own.
  Keep scripts and screenshots in `/tmp/claude-1005/s/946835803444/scratchpad/land-<zone>/`.
* Compare your screenshots with your sheet side by side, feature by feature, and keep going until a person
  shown both would say "that is the place in the picture": the same big shapes, the same level changes, the
  same landmark silhouettes, the same colour of light. Then walk it at eye level and fix what is empty,
  floating, z-fighting, unlit, unreachable or too narrow for a mascot.

## Preview server and park check
* An `sbg` service lives as long as the session `sbg` finds: the NEAREST ancestor process named claude/codex.
  From an agent shell that can be a short-lived process, and the server dies with it. Bind it to the outermost
  session instead (this is the command that works from any agent shell):

      SBG_SESSION_PID=$(p=$$; s=; while [ "${p:-1}" -gt 1 ] 2>/dev/null; do tr '\0' ' ' </proc/$p/cmdline | grep -Eq '(^|/)(claude|codex|opencode|hermes)( |$)' && s=$p; p=$(awk '{print $4}' /proc/$p/stat); done; echo $s) \
        sbg start land-<zone> -- python3 tools/overlay_server.py build/v3 <port> build/websnap/web

  The third argument is `build/websnap/web` (not `build/websnap`, which serves a directory listing).
  `sbg ls` shows whether it is still up; stop it by the same name when you finish.
* `node tools/check_park.mjs <port>` runs the whole-park check headless in its own Chrome tab (about 20 s):
  `reach().unreachable`, marks per land by kind, console errors, and triangles / draw calls of each land from
  four standard views (gate, centre, highest point, the sheet's aerial). `--shots <dir>` saves the 24 views,
  `--lands hexwood` limits the views, `--json` for scripts. Exit code 1 = an unreachable mark or a console error.

## What the game builds at a DATE mark (leave room for it)
Blender previews do not show it, so a nook that looks free can be blocked in the game. At EVERY `nk.date_spot`
mark the runtime (`build/websnap/web/src/dates/spots.js`, `buildNook`) puts the same canopied bench; `style`
(bench, balcony, quay, alcove, lookout, yard, alley ...) is NOT read by the runtime and changes nothing, only
the colours and the crest differ (by `mascot`: knight shields, roxy neon heart, witch moon and candles, pirate
helm, princess chandelier, valkyrie notice board; a nook without a mascot gets the plaza roses).
In the mark's own frame (origin = the mark, on the floor; z = metres towards the front, the way `yaw` faces;
x = metres across; the furniture is symmetric left to right):

| piece | where (x across, z along the front; metres) | height |
|---|---|---|
| rug | disc of radius 2.35 round the mark | floor +0.06 |
| bench for two | 2.3 wide, from z -0.26 to -1.06 behind the mark, facing front | back rail 1.3 |
| four posts | x ±1.95 at z -1.4 and z +0.35 | 3.5 |
| canopy arch and bulbs | half circle of radius 1.95 over the back posts (z -1.4) | 3.3 to 5.3 (crest to 5.45) |
| drapes | back wall at z -1.42 (open 1.5 m in the middle), both sides x ±1.97 from z -1.4 to +0.35 | 3.3 |
| two floor lanterns | x ±1.72, z +0.85 | 0.65 |
| colliders | box 2.4 x 0.9 at z -0.75 (bench), box 4.0 x 0.2 at z -1.45 (back), circles r 0.24 at the lanterns | ALL heights |
| lights | warm at (0, +2.5, z +0.7), accent at (0, +2.3, z -1.0), radius 8 and 6 | |
| where the pair arrives | z +1.9 in front of the mark, at the mark's height | must be walkable |

So: keep a flat, empty square 4.8 m wide and 4.8 m deep centred on the mark (2.4 m each way), 5.5 m of clear
height, floor level within a few centimetres over the rug, nothing of yours inside it (your own bench, table,
rail, wall, tree or lamp there will intersect the canopy or stand inside the drapes), and an open, walkable
approach at least 2 m wide from the front (z +0.35 to +3). Put the back (z -1.45) against your wall or hedge,
not across a path: the drapes are a 4 m wide curtain, and the colliders have no height range, so a nook on a
balcony also blocks the walkway directly underneath it. Dress the nook AROUND that square (walls, planting,
lamps beyond 2.5 m). Twelve nooks measured in the preview are all 4.7 x 4.7 m and 5.3 to 5.45 m tall.

## Basins, ravines and cliffs (do not model them with the terrain grid)
The terrain is a 1 m square-cell height field: a step in it is a straight, axis-aligned vertical face in the
cell's ground material. A basin, moat, ravine, quay wall or crag modelled as terrain heights comes out as
stepped boxes with leaking bed material. Build them as mesh in a hole instead:
1. `nk.terrain(height, material, hole=lambda x, y: <inside the basin outline>)`. A holed cell has no mesh and
   no ground. Make the hole a little LARGER than the rim you will model (0.5 to 1 m), so the terrain edge is
   hidden under your rim/coping mesh; holes are whole 1 m cells, your mesh gives the real outline.
2. Model walls, cliffs, tiers and the bed with `nk.add`/`nk.box`/`nk.extrude`/rock assets, in any shape and
   material. Mesh alone is scenery: nobody can stand on it.
3. Give a walk surface only where guests go: `nk.deck(poly, z, mat)` (convex outline, flat),
   `nk.terrace(...)`, `nk.ramp(a, b, width, mat)`, `nk.stairs(foot, head, width)`, `nk.bridge(...)`, or
   `nk.walk([p0, p1, p2, ...])` for a planar polygon over mesh of your own (convex, 3D points, any tilt).
   Levels may overlap (a ledge over the bed, a bridge over a path): a walker stands on the highest surface
   not more than 0.55 m above the feet.
4. Join every level to the rim with stairs or a ramp whose ends OVERLAP the surfaces they join by 0.2 m or
   more (a gap of bare hole between two walk polygons is a wall to walkers), and keep every step between
   adjoining surfaces under 0.55 m up, 1.25 m down.
5. Only then place marks, props and lanes: `nk.ground(x, y, ref)` / `nk.at` and `nk.lane(..., start_z=)` read
   the walk surfaces that exist at that moment (give `ref`/`start_z` where levels overlap). `nk.ground`
   answers 0.0 over bare hole, so a lane point or a prop there ends up at height 0: keep lanes on surfaces.
6. Water: `nk.water(poly, z)` in the hole. Nobody wades: a walk surface more than 0.25 m below a water
   surface inside its outline cannot be entered, so a bed needs no walk surface and no rail; a deck, quay or
   stepping stone above the water is walkable as usual.
What the runtime does with it (`web/src/core/world.js`, checked with a 20 x 20 m test basin with floors at
three levels): where a holed cell has no walk surface there is NO floor, and `world.walk` refuses the step at
any height, so every edge of a ledge, bed or rim over bare hole is safe without a collider or a rail (rails
are for looks). A drop of more than 1.25 m to a lower surface is refused as well. `reach()` floods all levels
through ramps and stairs. The camera is not pushed about over bare hole. Guests keep to lanes and join them
only where `world.walk` gets through.
Avoid: walk surfaces on scenery guests should not reach (the flood fill will find them); a walk polygon that
pokes through a wall (walk surfaces do not collide: add `nk.collider_box` with `z0`/`z1` for walls, and
under a ledge lower than 3.2 m so nobody walks through its underside); non-planar or concave `nk.walk`
polygons (split them); leaving a hole with no mesh under it (you see the sky box through it); a nook, mark or
prop within 0.5 m of a ledge edge. After the build run `node tools/check_park.mjs <port>`: unreachable must
be empty and your land's cell count should grow by about the area of the new floors.

## The coaster track (loops, corkscrews, helices)
The ride is the PATH `coaster` (closed), boarding at RIDE `coaster`, the car model DYN `coaster_car`. The web
(`web/src/rides/coaster.js`) keeps cars, riders and camera on the rails through any inversion if the PATH says,
per point, how the car sits. Build the track with `blender/scripts/asset_coaster.py` and pass everything
`ride_path` returns:

    rp = ac.ride_path(path["points"], path["up"], None, True)
    nk.path("coaster", rp["points"], closed=True, bank=rp["bank"], up=rp["up"], length=rp["length"],
            lifts=[[s0, s1], ...])        # optional: metres along the path of each chain lift

* `up` (preferred): the car's up vector per point, in WEB space (x, up, south), as `ride_path` writes it.
* `bank`: radians per point, roll about the direction of travel from the upright frame, + leans the car's up
  to its left, pi = upside down. Where the track is within about 18 degrees of vertical the value is ignored
  and the up is carried over from the neighbouring points without twisting. Either `up` or `bank` is enough.
* `roll` (hand-laid tracks only): radians per point from the untwisted frame that starts upright at point 0.
* The array must have exactly one value per PATH point or it is ignored (console warning). Points about 2 m
  apart; an inverting element needs at least 12 points.
* Speed is unchanged: launch, gravity, drag, never under 6 m/s, chain at 7 m/s on a slow climb, capped at
  27 m/s; `ac.validate()` mirrors it, so believe its speed report (a 22 m loop wants about 23 m/s at entry).
  `lifts` only says where the chain clanks.
* A PATH that stands on end with none of the three rides with an untwisted frame and warns in the console.

## Draw calls (budget: 900 per `check_park` view, aerials 1,200)
`nk.export` batches for you; do not batch by hand.
* **Static geometry is merged at export** (`nk.py`, "export-time batching" at `build()`): per material, one
  mesh for the land if it has 6,000 triangles or fewer, else one per 80 m block, else per 40 m cell. The
  build line says `static 585 -> 133 merged`. Not merged: `DYN` groups, the sky group (`nk.sky()`), water /
  waterfall / foam, see-through materials.
* **Stop doing:** setting `nk.CHUNK`, re-keying or joining `nk._buckets` yourself, and running `build_far.py`
  by hand. `nk.export` now rebuilds your land's far version itself (a land with a stale far version is drawn
  in full from everywhere: that was 400 to 540 extra draws per view). `NK_FAR=0` skips it, `NK_MERGE=0` or
  `nk.MERGE = False` turns the merge off for a comparison.
* **Every material name is a draw call** per land at least (lands have 48 to 88): reuse `nk` palette names and
  your existing land materials; never make a material per object, per colour variant or per instance.
* **Opt a piece out** only when the web must find or hide it by itself: `g = nk.solo("name")`, then
  `group=g` on its primitives (node `KEEP__name`, one mesh per material). Moving parts stay `nk.group()`.
* **Repeat things as marks, not mesh:** `nk.put` / `nk.prop` (kit props) and `nk.lt` (LanternTown) are
  instanced by the web; the same shape modelled 40 times with `nk.box` is triangles in every view.
* Copies of a `DYN` model made by the web (wheel cabins, coaster cars, boats) are instanced: keep such a
  model to plain meshes, one per material.
* Vertex colours: a bucket may carry `b["c"]` (one RGBA per vertex); it survives the merge as `COLOR_0`.

## Baked surface detail (`blender/scripts/nkbake.py`): on by default, nothing to call
Every `nk.export()` of a land bakes `COLOR_0` per face corner before the meshes are merged (one line in
`nk.export`; it adds 9 to 14 s to a build, 20 s when four lands build at once, uses forked CPU workers, is
deterministic (two builds give the same bytes), and never fails a build: if the contact skirts fail the land
is baked without them, if the bake fails it runs again without the sky group and the skirts, and if that
fails the land exports as before, each with a `NKBAKE WARNING`). Layout as `docs/materials/AUTHORING.md`:
**R** ambient occlusion over the whole range (1.0 open, 0.0 a contact: `nkbake.AO_RANGE`), **G** curvature
(0.5 flat, 1 convex edge, 0 concave), **B** height (0 foot, 1 top; 0.5 on ground sheets), **A** not baked (the
material table's role). A corner with no bake is plain white. 8 bits, about +1.5 MB a land.
* AO is contact shade: walls at their feet, under eaves and balconies, in arcades and arches, between
  close buildings, recessed windows; rays reach `distance` 4 m and count as `(1 - d/distance)^falloff`
  (falloff 2), so a deck 3 m overhead hardly darkens the floor (the light module's sky-visibility does
  that). Open ground, open roofs and open wall store exactly 1.0; a vertex at a plain wall foot stores 0.
  Emissive and see-through materials, water and the kit are left without colours; LanternTown houses shade
  the ground as boxes on their real wall lines (read from their models, not the catalogue box); a DYN group is
  shaded by itself only.
* The sky group (`nk.sky()`: castle, crag) is baked with the land, as one scene and in the same layout, so
  it shades the land and the land shades it. It gets colours only, never a vertex, and its triangles are not
  in the base the 6 % is a share of. Do not write your own colours into sky geometry: the bake replaces them.
* Ground contacts: **contact skirts**. Ground, paving, decks and flat roofs have no vertex where a wall
  stands on them, so the bake lays strips of the ground's own material 0.02 m over it along the foot of every
  wall face at least 0.6 m high and 0.45 m long (and round LanternTown houses), with vertex rows on the
  contact line, 0.4 m and 1.2 m out; the last row holds exactly what the ground under it shows, so the rim
  cannot be seen. 4 triangles per straight run of wall, 3 per outer corner: 1.0 to 1.9 k triangles a land for
  every wall foot found (0.4 to 1.0 km of them), taken OUT of the refine budget below, not added to it. They
  are ordinary opaque faces in the ground's own mesh: no draw call, no texture, nothing at run time. A strip
  is laid only where the ground under it is one flat face plane in one material (so not across a kerb, a
  step, or bumpy terrain) and not under another solid. What helps: let walls stand ON the paving or deck
  (or sink into it), not on a thin slab of another material; `nkbake.configure(skirt=False)` or
  `NK_BAKE_SKIRT=0` turns them off; `skirt_rings`, `skirt_gain`, `skirt_min_wall`, `skirt_share` tune them.
  Corners of faces that look up always take the value of the open face further in (a roof or a paving quad
  is never grey all over because its corners sit under a parapet or a house).
* Big flat faces get a few extra vertices where the shade needs them (on long edges 0.5 / 1.6 m from a
  contact, and inside faces whose corners are all in a dark place): at most `refine_budget` = 6 % more
  triangles in the static geometry (11 to 14 k a land, knots and skirts together), spent where the AO error
  is largest; the build prints the number (`NKBAKE <zone>: ... +N triangles: knots ..., contact skirts ...`)
  and the histogram of R by area. They are in the GLB and count against your
  triangle budget; `nkbake.configure(refine_budget=0.03)` halves it, `0` adds none. A dark corner of a big
  face that gets no vertex is lifted to its open interior, so nothing smears.
* Only the land GLB is baked. The far version (`far/<zone>.glb`) is made afterwards from the finished
  file and is neither baked nor rewritten by nkbake.
* Tune per land, before `nk.export` (put the values in PARAMS):
  `import nkbake; nkbake.configure(distance=3.0, strength=0.8, falloff=2.0, floor=0.0)`.
  `strength` scales the darkening, `floor` is the darkest R (default 0), `distance` its reach; `falloff=1` gives broad
  shade under decks as well. All knobs: `nkbake.CONFIG`.
* Opt out: `with nkbake.exclude(): nk.box(...)` (what is added inside keeps neutral colours),
  `with nkbake.exclude(cast=False): ...` (and casts no shade), `nkbake.configure(no_receive=("mymat",),
  no_cast=("mymat",))` by material-name fragment, `NK_BAKE=0` (or `configure(enabled=False)`) for the
  whole build, `NK_BAKE_REFINE=0` for colours without extra vertices (no knots, no skirts).
* Look at it: `blender -b --factory-startup -P blender/scripts/nkbake.py -- --inspect <glb>` (channel
  statistics) and `... -- --preview <glb> <dir> --views name:camx,camy,camz:tx,ty,tz ...` (albedo, albedo x
  AO, and R, G, B as grey; examples in `blender/previews/bake/`).
* What makes it work: model the overhang. A flat-topped box gets no eave shade and a window card on a
  wall gets no reveal. Helpers in `nkbake` (parametric, geometry only, no colliders; each returns
  `{"tris": n}`; see `blender/previews/bake/helpers_front_*.png`, cardboard house left, same house right):

  | helper | what | triangles |
  |---|---|---|
  | `inset_windows(a, b, z0, z1, mat, cols, rows, win, sill_h, storey, depth, frame, sill, mullions, ...)` | a wall skin with really recessed windows: reveals, glass set back, frame, sill, mullions. Stand it `depth` + 0.02 m in front of the building's box | about 75 a framed window with a cross, 24 unframed |
  | `plinth(footprint, z, mat, height, proud)` | projecting base course with a sloped top | 4 per footprint side |
  | `string_course(footprint, z, mat, height, proud)` | band at a floor line | 6 per side |
  | `cornice(footprint, z, mat, height, proud)` | stepped crowning moulding | 14 per side |
  | `eave(footprint, z, mat, overhang, thick, brackets)` | overhanging roof edge with soffit, optional corbels | 6 per side + 12 per bracket |
  | `quoins(corner, dir_a, dir_b, z0, z1, mat, long, short, course)` | alternating corner stones | 12 per course |
  | `strip(footprint, profile, mat, closed)` | any profile swept round a footprint, mitred (the generator of the four above) | 2 x (profile points - 1) per side |
  | `bevel_edges((verts, faces) or object, width, angle)` / `add_beveled(verts, faces, mat, width)` | chamfer hard edges so they catch light; the chamfer strip is what carries G (edge wear) | 2 per edge + 1 per corner (a box: 12 -> 44) |

  G can only show an edge where there is geometry for it: faces wider than 0.25 m stay near 0.5. Bevel
  what is seen from near (steps, plinths, door surrounds, balcony slabs), not whole walls.
* Wind your faces outwards (outlines counter-clockwise seen from above). `nk.export` warns
  `NK WARNING: N closed solids of '<material>' ... are INSIDE OUT` for every closed piece whose faces point
  inward: the game lights those from the wrong side and shows their far inner faces. Fix the vertex order;
  `nkbake.py -- --preview <glb> <dir> --cull` renders with back faces hidden, as the game draws. Single-sided
  cards seen from behind are shaded from their open side and counted (`NKBAKE <zone>: note: ...`).

## Triangles (budget: 1.5 M per `check_park` view)
`node tools/check_park.mjs <port> --breakdown` says where a view's triangles come from (own land, other lands
near / far / shell, sky groups, catalogue buildings, props, rides, people, water, light). The system keeps
other lands cheap; you keep your own land and its far versions honest.
* **Three versions of a land, all made by `nk.export`** (`build_far.py`; nothing to run by hand): its own
  meshes up to the far boundary (77 m at 720p), its far mesh beyond (about 100k triangles), and its **shell**
  (13,000 triangles at most, the build line says `shell 12440 tris (coarseness 1.41)`). A land the camera is
  NOT in gives way within about 25 m of its border and is then only its shell, unless the camera looks
  through one of its gates from within 40 m (`core/world.js` `throughGate`, the portals of `layout.json`):
  then it is drawn as if the camera stood in it. So what a guest sees through a gate is your land; what they
  see over a wall from another land is your shell.
* **What is in the shell.** Two things. (1) Simple shapes for what makes a skyline, whatever the coarseness:
  lit panes of 0.6 m and more as their rectangle (windows, screens, posters: a lit window row survives as a
  row); neon and lit tubes of 1.5 m and more as a three-sided tube along their line (hoops and hearts as a
  loop); thin members of 2.5 m and more (masts, lattice chords and braces, ribs, rails, columns, track) as
  tubes at least 0.2 m thick; anything turned about an upright axis (towers, drums, domes, spires, finials,
  round crowns) as its eight-sided outline; small parts high up (0.8 m and more, 7 m over the ground) as a
  box or a spire. Each kind has a share of the 13,000 and keeps what counts most (size, light, height), so
  the 400th window or the shortest braces of a lattice are the ones that go. (2) The rest, clustered: loose
  parts 2.2 m and more across that either rise 2.5 m over the terrain or are 6 m wide, clustered to about
  1.2 m and flattened; ground as large faces; foliage as blobs; catalogue buildings at a few hundred
  triangles; a ride's moving part of 3,000 triangles or more, at rest. **Not in it:** bulbs and lamps (their
  glow sprites are drawn at every distance), street furniture, ornament under 0.8 m.
* **Materials keep their names in the shell**, so a lit window or a neon tube glows there exactly when its
  material glows in the land (emissive luminance over 0.3 in the GLB makes a part "light"): name lit glass
  and neon as such (`window_...`, `neon_...`, `<zone>_window_...`), do not fold them into a wall material.
* **So a landmark reads from other lands when it is** a separate loose part (not welded into a wall), with
  a clear line (a mast, a rib, a hoop) or a turned outline (a dome, a tower) or lit panes. A lattice whose
  members are all welded into one part, lettering in many strokes and bare branches still vanish: those belong
  in the sky group (`nk.sky()` / a `DYN` with `vis="sky"`), which is drawn in full from everywhere: keep a
  land's sky group under about 15,000 triangles, it is paid in every view of the park.
* **Coarseness over about 2 means the land is spending its shell on clutter** (many separate 2 to 4 m
  parts, faceted rock in a material not named `rock...`): everything else gets blunter to make room. Weld or
  join what belongs together, name rock materials `rock_<zone>...`.
* **Far versions by hand** (after `build_far.py` itself changed, or when the console says "no current far
  version of ..."), one command, about 4 s a land, reads only the built GLBs and manifests:
  `NK_WEB=build/v3 blender -b --factory-startup --python-exit-code 1 -P blender/scripts/build_far.py -- --stale`
  (`--stale`: only lands whose far version is out of date; a land whose GLB is being written is waited for,
  then skipped with a line saying so).
* **Every frame counts, not only the settled view.** `check_park` also arrives at each of the 24 views by a
  teleport from two other lands (`--sweep-all`: from all five) and walks through every gate there and back,
  counting every frame; one frame over 1.5 M fails it (exit code 1). The one-off bakes that show every land in full (the moon's shadow map, wet ground, water beds,
  sky visibility: some millions of triangles in ONE frame) run while the park loads and when the fixed
  scenery or the quality preset changes, never on a teleport or a change of land; do not call
  `ctx.lights.refreshShadows()` or `world.vis.showAll()` from anything a guest can trigger by walking.
* **What a gate and a height bring back.** Looked at through its gate from within 25 m (fading out to 40 m:
  `NB.gate0`, `NB.gate1`) a neighbour shows its own scenery up to its far boundary and its shell beyond that
  (not its far mesh: 100k and more for one gateway); from further off the gateway shows the shell, so what
  stands behind a gate should be in the shell (lit fronts, a sign, a tower: they are). From up high (a
  wheel, an aerial camera) the lands round the camera and the ones it looks down at are near; a land more
  than about 130 m away that is not looked at stays its shell (`NB.remote*`, `NB.subject` in `core/lod.js`).
  What is behind the camera is not drawn: land cells, far cells, props and houses are tested as boxes
  against the view every frame.
* **Movers.** A mascot is 25k to 85k triangles within 45 m and a lighter copy of herself (2 cm grid, made at
  load by `people/farbody.js`: same skeleton and materials, no morph targets) beyond; the parade is about
  90k. A catalogue house is its full model (100k to 150k) only within D1 of its centre, tested every frame.
* **Stop doing:** modelling "distant" or "skyline" copies of anything by hand: they are drawn on top of
  what the system already draws.
* **Sightlines into another land that are not a gate** (a gap, a low wall, a terrace looking over the
  border) show that land as its shell from 25 m away. Close them (walls 3 m and up, with OCCLUDERs) or make
  them a portal in `park.py`; do not rely on the neighbour's street detail being there.
* **Your own budget is unchanged** (about 250k of your own geometry, 12 catalogue houses in any one view:
  the hub's 13 are 580k of its 1.27 M arrival view, the largest single item in the park). People: guests of a
  land that is not near are drawn to 50 m, mascots (50k each) to 95 m and not behind OCCLUDERs.

## Report (under 350 words)
What you built (levels, set pieces, which sheet features are in and which are not), reused versus newly
modelled geometry, triangle/prop/light counts against budget, audit and reach results, the paths of your
six best screenshots and of the two that show the weakest areas, and anything the installer must know
(marks moved, ride re-laid, web code that assumes old positions).
