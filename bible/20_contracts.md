# NOCTURNE build contract (binding for every agent)

Root: the `nocturne` project folder. Read this, then `00_brief.md`.
`10_architecture.md` is background; **where it differs from this file, this file wins**
(the ground is FLAT everywhere at z=0: there is no height grid and no ground.bin).
`grok_park_bible.md` holds names, lore, menus, signage copy.

## Rules for everyone
- Write ONLY the files you own. Never edit `blender/scripts/nk.py` (report bugs in your reply).
- Do not spawn agents, do not install packages, do not download anything, do not call Tripo.
- All characters and guests are adults. Flirtation is playful and consensual, never explicit.
- No file that ships under `web/` may contain `/Users/`.

## IDs (use exactly these)
Zones: `hub court hexwood circuit lagoon revue`
Mascots: `knight` (court, Dame Solina Varrow), `roxy` (circuit, Fenna Rask), `witch` (hexwood,
Delyth Glynn), `pirate` (lagoon, Captain Nima Corsen), `princess` (revue, Princess Marcella Rosemere)
Shops: hub `first_glance exchange`; court `armoury voss_vow`; hexwood `filigree_brim charm_cabinet`;
circuit `riot_wear cartridge_heart`; lagoon `keel_compass pearl_counter`; revue `wig_crown encore_perfume`
Food stalls: hub `gate_cup banner_crepe last_sun`; court `marble_kiosk swan_step fountain_cups`;
hexwood `candy_hex madams_pour ring_rind`; circuit `love_byte amp_sugar noodles`;
lagoon `sirens_kiss dock_salt tideglass`; revue `stage_door powder_sweet orange_peel`
Rides: `carousel` (court), `ferris` `manor` (hexwood), `coaster` (circuit), `boat` `swingship` (lagoon)
Games: `wish` (hub fountain), `ringtoss` `highstriker` (hexwood), `claw` `rhythm` (circuit), `cannon` (lagoon)
Shows (id, start second inside a repeating 600 s park cycle): `soundcheck` 60 (circuit),
`changing` 150 (court), `paperstar` 210 (hexwood), `watch` 270 (lagoon), `cabaret` 330 (revue),
`parade` 420 (ring road), `fireworks` 540 (castle)
Billboard art ids: `key_art poster_knight poster_roxy poster_witch poster_pirate poster_princess
poster_luna poster_indigo poster_violette poster_argent poster_astraea zone_court zone_hexwood
zone_circuit zone_lagoon zone_revue menu_board`

## Layout (Blender x east, y north, metres; origin = fountain)
| What | Where |
|---|---|
| Park wall | rectangle x -168..168, y -165..118 (castle hill beyond y 118) |
| Gate arch | (0,-150); player spawn (0,-140) |
| Entrance plaza | centre (0,-115) r 25: signpost, hub shops and stalls |
| Promenade | x -6..6, y -90..-22 |
| Hub plaza, fountain, winged gold statue | (0,0), plaza r 22, fountain r 7 |
| Ring road (parade) | circle r 60, width 8; spokes to the hub N, S, E, W |
| Castle on a 10 m hill with grand stair | centre (0,150), about 45 m tall (scenery) |
| court region | x -40..40, y 66..116 |
| hexwood region | x -165..-68, y -30..90 |
| circuit region | x 68..165, y -30..95 |
| lagoon region | x 45..165, y -145..-40 |
| revue region | x -165..-45, y -145..-40 |

Mascot spots (x, y, yaw): knight (0,72,0), witch (-82,22,1.35), roxy (82,24,-1.3),
pirate (60,-52,-0.85), princess (-66,-56,0.85). Keep a clear 4 m circle around each.
yaw 0 faces south; facing vector = (sin yaw, -cos yaw).

Zone anchors: hexwood ferris hub (-135,50) wheel radius 18 axle height 21, wheel facing east;
manor (-138,-8) facing east; ring toss (-90,8). circuit coaster inside x 92..162, y 18..90, station
(94,44); Love Byte Cafe (86,-12); arcade (112,-16); soundcheck stage (118,2). lagoon water ellipse
centre (112,-100) radii 45 x 32; pirate ship (126,-102); waterfall (150,-122); The Siren's Kiss
(66,-66); boat dock (74,-92); swing ship (140,-55). revue open-air theatre stage at (-114,-110),
stage front facing north-east (yaw 2.356), seats in front of it, marquee near (-78,-70).
court carousel (24,92) r 8; marble forecourt around the knight; castle stair from (0,112).

Walkways must connect the ring road to every mark a player uses. The player is a 0.4 m circle.

## Blender zone scripts
`blender/scripts/build_<zone>.py` using `nk` (read nk.py: it is short). Run:
`/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P <script>`
Output comes from `nk.export("<zone>", preview=[...])`. LOOK at your preview renders (Read tool)
and iterate until the zone reads as lush, dense, theatrical and recognisably matches the user's
reference art in `art/refs/*.webp`. Budget per zone: 250k triangles, under 60 (group, material)
buckets. Put trees, lamps, benches, tables etc. down with `nk.prop()` (instanced kit); do not model
them yourself. The ground base is drawn by hub; zones add their own paving at z=0.02..0.05.
Water at z=0.06. Never place solid geometry on the ring road or outside your region.

Required marks, per zone, for every id listed above that belongs to it:
- `nk.mark("MASCOT", id, pos, yaw, zone=...)`
- `nk.mark("SHOP"|"STALL", id, pos, yaw, name=...)` where pos is the spot ON THE GROUND where the
  customer stands, and yaw is the direction the counter faces (toward the customer). Build the
  storefront/cart, its SIGN, and its colliders.
- `nk.mark("RIDE", id, boarding_pos)`, `nk.mark("GAME", id, standing_pos, yaw)`
- `nk.mark("SHOW", id, best_viewing_pos, yaw)` and `nk.mark("STAGE", id, performer_pos, yaw)` (stage
  top height in pos z)
- `nk.mark("STAMP", zone, pos)` one passport podium per zone (model a small gold lectern)
- `nk.mark("PHOTO", id, pos, yaw)` 1+ scenic selfie spot
- `nk.collider_box/circle` for every solid thing a walker could hit (buildings, rails, water edge)
- `nk.light()` 6-15 coloured light points; `nk.emitter()` for atmosphere
- `nk.path("lane_<zone>_<n>", [(x,y,0)...], closed=True)` 2-3 guest walking loops free of colliders
- `nk.sign()` generously (use the bible's signage copy) and 2-4 `nk.billboard()`s

Moving parts (`g = nk.group(id, pivot, **props)`, pass `group=g`):
- `ferris_wheel` pivot = axle centre, props radius=18, gondolas=12; the wheel lies in the Blender
  Y-Z plane. `gondola` (ONE cabin) built hanging BELOW its pivot, pivot = anywhere off-screen
  e.g. (-135,50,-30): the web clones it around the rim.
- `coaster_car` ONE car, built facing yaw 0 around its pivot (rail height at pivot z), pivot at the
  station. `nk.path("coaster", pts, closed=True)`: dense smooth 3D points (every 2-3 m), starting at
  the station, with a lift hill, drops, a banked turn and a loop-free but thrilling shape, max z 24.
  Model rails and supports along the same points.
- `boat` ONE rowboat/gondola built facing yaw 0, pivot at waterline; `nk.path("boat", ..., closed=True)`
- `carousel` rotating platform with horses and canopy, pivot at its centre on the ground
- `swing_ship` pivot = top axle, props axis="y"
- any `spin_<name>` (props speed=rad/s) turns about vertical; any `sway_<name>` sways gently
- hub: `nk.path("parade", ring points, closed=True)`, FIREWORK marks `nk.mark("FIREWORK","castle",pos)` x5
  near (0,170,10), SPAWN mark `nk.mark("SPAWN","player",(0,-140,0), 3.14159)`

## Kit (owner: kit agent)
`build_kit.py` -> `nk.export("kit", kit=True)`. One group per name in `nk.KIT_PROPS` with
`nk.group(name, (0,0,0), kind="KIT")`, geometry modelled around the origin, front toward -Y.
`lamp` ornate gilded iron street lamp 4.5 m with glowing glass; `banner` 5 m pole with hanging purple
banner and gold emblem; under 2.5k tris per prop. `build_guests.py` -> `web/assets/glb/guests.glb`:
three faceless adult figures (indistinct, smooth, muted clothes), each under 900 tris, each split
into separate nodes `body_<i>`, `legL_<i>`, `legR_<i>`, `armL_<i>`, `armR_<i>` with origins at hips
and shoulders so the web can swing limbs. Height 1.78 m, facing -Y, feet at z=0.

## Web (no build step; ES modules; import map: "three" -> ./vendor/three.module.js,
## "three/addons/" -> ./vendor/addons/ ). three.js r170 is already vendored.

Three.js space = (bx, bz, -by). Manifest files `web/data/manifest/<zone>.json` are arrays of
`{kind,id,pos:[x,y,z],yaw,props}` ALREADY in three space; yaw maps directly to rotation.y
(models face +Z at yaw 0). PATH marks carry `props.points` and `props.closed`.
Zone geometry: `web/assets/glb/<zone>.glb` (nodes `DYN__<id>`), props `kit.glb`, mascots
`mascot_<id>.glb`, guests `guests.glb`. Any file may be missing while others are still working:
log a warning and carry on.

Module: `web/src/modules/<name>.js` exports `default { id, async init(ctx) {}, update(dt, t) {} }`.
`main.js` loads the list in this order, isolating failures with try/catch:
`sky surfaces props signs particles mascots dialogue guests rides shows games shops journal photo post`

`ctx`:
- `THREE, scene, camera, renderer, manifest` (merged array)
- `world.marks(kind, id?)` -> `[{kind,id,pos:Vector3,yaw,props}]`; `world.mark(kind,id)` first or null;
  `world.node(name)` Object3D or null (e.g. `DYN__carousel`); `world.path(id)` ->
  `{curve: CatmullRomCurve3, closed, length}` or null; `world.collide(vec3, radius)` pushes it out
  of colliders in place; `world.zoneAt(vec3)` -> zone id; `world.load(url)` -> Promise<gltf|null>
- `player`: `position` (Vector3, feet), `yaw`, `pitch`, `lock(owner)` / `release(owner)` (while
  locked the core does not move the player or camera; the owner drives `ctx.camera`),
  `teleport(vec3, yaw)`, `view` ('first'|'third', V toggles). Camera yaw convention: the core
  documents it in `core/player.js`; use `player.forward()` for the horizontal facing vector.
- `interact.add({pos: Vector3 or () => Vector3, radius, label (string or fn), onUse, enabled? fn})`
  -> `{remove()}`; the core shows "E · label" for the nearest one and handles E / click on the prompt
- `bus.on(name, fn)`, `bus.emit(name, data)`. Events: `zone:enter {zone}`, `ride:start {id}`,
  `ride:end {id}`, `show:start {id}`, `show:end {id}`, `affection:change {id,value,delta}`,
  `stamp {id}`, `wallet:change {balance}`, `inventory:change`, `dialogue:start {id}`,
  `dialogue:end {id}`, `park:ready`, `pa {lineId, text}`
- `state.get(key, fallback)`, `state.set(key, value)` (localStorage, one JSON blob)
- `wallet.balance`, `wallet.spend(n)` -> bool, `wallet.earn(n)` (start 120 glimmers)
- `inventory.add({id,name,icon,desc,kind})`, `inventory.has(id)`, `inventory.list()`
- `passport.stamp(id)` -> bool new, `passport.has(id)`; stamp ids: zones, ride ids, show ids, mascot ids
- `affection.get(id)`, `affection.add(id, n)` (0..100)
- `clock.t` (seconds in the 600 s cycle), `clock.next(showId)` seconds until it starts,
  `clock.force(showId)` jumps the cycle so it starts now
- `ui.root`, `ui.panel(id, className?)` -> persistent div, `ui.modal({title, body (html|Node),
  actions:[{label, onClick, primary}], onClose, className})` -> `{el, close()}` (frees the mouse
  and pauses movement while open), `ui.toast(text)`, `ui.subtitle(name, text, seconds)`,
  `ui.isModalOpen()`
- `audio` (from `core/audio.js`): `audio.unlock()`, `audio.sfx(name, {pos, volume})`,
  `audio.voice(lineId, {pos})` -> Promise resolved when the line ends (resolves quietly if the file is
  missing), `audio.stopVoice()`, `audio.music(trackId, {fade})`, `audio.setZone(zone)`,
  `audio.duck(bool)`, `audio.update(dt, camera)`, `audio.setVolume(kind, 0..1)`
  sfx names: `click open close coin cheer win lose ring_clink bell whoosh launch splash firework_launch
  firework_burst crackle heart stamp camera step_stone coaster_clank applause drumroll horn magic`
  music ids: `title hub court hexwood circuit lagoon revue parade cabaret fireworks ride`

Mascot GLB (owner: mascot pipeline) has clips named `idle walk wave blowkiss curtsy beckon giggle
dance pose shy bow cheer`; any may be absent, fall back to `idle`.

Look: perpetual violet-blue twilight, warm gold lanterns, magenta neon, wet reflective cobbles,
bloom. UI: dark plum glass panels, gold hairline borders, serif display type (use the system fonts
"Didot", "Cochin", "Baskerville", Georgia fallbacks), magenta accents. 60 fps on an Apple M5.
Controls: click to capture mouse, WASD + mouse look, Shift run, E interact, V view, M map,
J passport/journal, P photo mode, Esc closes. Dragging also looks around when the mouse is not captured.

## Data (owner: writer agent; consumers: web agents)
`web/data/park.json`:
```
{ "currency": "Glimmers",
  "zones": {"court": {"name","tagline"}, ...},
  "shops": {"armoury": {"name","zone","blurb","items":[{"id","name","price","icon","desc"}]}},
  "stalls": { same shape },
  "rides": {"coaster": {"name","blurb","zone"}}, "games": {"ringtoss": {"name","blurb","price","zone"}},
  "shows": {"cabaret": {"name","blurb","zone","duration", "lines":["show_cabaret_1",...]}},
  "announcements": [{"id":"pa_01","text"}],
  "quests": [{"id","title","desc","type":"stamp|affection|item|ride|game","target","count","reward"}],
  "cast": [{"id":"luna","name","blurb","tagline"}] }
```
`web/data/dialogue.json`:
```
{ "knight": {"name","title","color":"#hex","age":29,
    "barks": ["knight_bark_1", ...],           // called out when you pass
    "start": "hello",
    "nodes": {"hello": {"line":"knight_hello","anim":"wave",
                "choices":[{"text":"...","next":"id"|null,"affection":3,"min":0,"action":null}]}},
    "levels": [{"at":25,"title":"...","keepsake":{"id","name","icon","desc"}}] },
  "lines": {"knight_hello": "Spoken text", "pa_01": "...", "show_cabaret_1": "..."} }
```
`action` is one of null, `"selfie"`, `"follow"` (she walks with you), `"unfollow"`, `"dance"`,
`"gift"` (offer an inventory food item), `"end"`. Every node offers a graceful way to decline.
Voice files: `web/assets/audio/voice/<lineId>.m4a` for every entry in `lines`.
