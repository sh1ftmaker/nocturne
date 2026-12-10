# NOCTURNE architecture (decisions)

## 1. World layout

**Convention.** Author in Blender: +X east, +Y north, +Z up, metres, origin = fountain centre. glTF export with `export_yup=True` gives three.js `(x, y, z) = (bx, bz, -by)`; yaw about Blender Z equals `rotation.y` in three. Models face Blender -Y (three +Z). All transforms applied, scale 1. **The manifest is written in three.js coordinates by one function (`nk.to_three`)**; nobody else converts. This document uses Blender (x, y).

Plot 320 x 340 m, entrance south, castle north. Ground height is `nk.terrain.height(x, y)` (castle hill +10 m, lagoon basin -1.5 m), exported as a 2 m grid `ground.bin` for the web.

| Place | Centre (x, y) | Notes |
|---|---|---|
| Gate + ticket arch | (0, -150) | player spawn (0, -140) facing north |
| Entrance Plaza + signpost | (0, -115) | r 25 |
| Promenade | (0, -90) to (0, -22) | 10 m wide, banners, wisteria arches |
| Hub plaza + fountain | (0, 0) | plaza r 22, fountain r 7, statue 9 m |
| Ring road (parade route) | r 60 around hub | 8 m wide, 4 spokes N/E/S/W |
| **Gilded Court** (knight) | (0, 80) | marble forecourt 60 x 50 |
| Castle | (0, 135), base z 10 | 45 m tall; fireworks launchers (0, 175) |
| **Hexwood Carnival** (witch) | (-105, 25) | ferris wheel (-135, 55) dia 40; manor (-130, -10); ring toss (-85, 15); 3 more booths along (-95, 30..45) |
| **Velvet Circuit** (Fenna) | (105, 25) | Heartbreaker Express footprint 90 x 60 at (135, 55), station (100, 45); Love Byte Cafe (85, 5); arcade (115, -5) |
| **Siren's Lagoon** (pirate) | (95, -85) | water ellipse 90 x 60; ship (112, -88); waterfall (145, -100); The Siren's Kiss (68, -62); boat dock (80, -75) |
| **Velvet Revue** (princess) | (-95, -85) | open-fronted proscenium theatre at (-112, -95), stage faces NE, 120-seat amphitheatre; marquee. No interior scene. |
| Shops | hub rim at angles 45/135/225/315 deg, r 30 | plus one per zone |

Each zone script may only place geometry inside its polygon (outside r 68, listed in `world_plan.json`). The hub script owns everything inside r 68, the promenade, gate, terrain and castle.

## 2. Web architecture

**No build step.** ES modules plus an import map, served with `python3 -m http.server --bind 127.0.0.1` from Bash (the preview launcher cannot read ~/Desktop). Copy `dance-demo/vendor` (three, GLTFLoader, BufferGeometryUtils, FBXLoader, BVHLoader) and add the matching-revision postprocessing addons (EffectComposer, RenderPass, UnrealBloomPass, OutputPass) via `npm pack three@<same revision>`. No Draco/KTX decoders: textures are WebP inside GLB. three-vrm is not used.

```
web/index.html            import map, canvas, #ui root
web/src/main.js           boot order, frame loop (integrator only)
web/src/contracts.js      event names, manifest kinds, ctx typedefs (integrator only)
web/src/core/             engine.js world.js player.js assets.js state.js bus.js audio.js clock.js
web/src/modules/          one file per feature, one owner each
web/data/                 world.json ground.bin dialogue/*.json shops.json shows.json strings.json
web/assets/               glb/ tex/ audio/ ui/
web/vendor/
```

**Module contract** (every file in `modules/`):
```js
export default { id, deps: [], async init(ctx) {}, update(dt, t) {}, onEvent?: {} }
```
`ctx = { THREE, scene, camera, renderer, world, assets, player, bus, state, audio, clock, ui }`
- `world.find(kind, id?)` returns manifest entries `{kind, id, pos:[x,y,z], yaw, props}`; `world.heightAt(x,z)`; `world.collide(pos, r)`.
- `assets.glb(name)`, `assets.instance(propName, entries)`.
- `bus.emit/on(name, payload)`; names live only in `contracts.js` (e.g. `interact:start`, `ride:board`, `affection:change`, `stamp:earned`, `show:start`, `time:phase`).
- `state.get/set(path)` backed by localStorage; modules namespace by id.
- `ui.panel(id)` returns a DOM node; modules never touch another module's DOM or scene nodes. `player.lock(cameraRig)` / `player.release()` for rides, dialogue and photo mode.

Modules (owner = one agent each): `mascots`, `dialogue`, `guests`, `ride_coaster`, `ride_ferris`, `ride_boat`, `games`, `shops`, `shows` (cabaret, parade, fireworks), `photo`, `hud` (map, showtimes, passport, affection), `ambience` (sky, particles, zone music), `post` (bloom, grading).

**Blender to web.** Named empties `KIND__id` with custom properties, exported by `export_manifest.py` to `world.json`. Kinds: `SPAWN, MASCOT, PROP (kit instance), LAMP, COLLIDER (circle or box, 2D), TRIGGER, SHOP, STALL, GAME, SEAT, PHOTO, AUDIO, FIREWORK, PATH (sampled curve: guest lanes, parade, coaster, boat)`. Moving parts are separate glTF nodes named `DYN__name` (wheel, gondolas, ship sway). Kit props are **not** baked into zone GLBs; they are placed as `PROP__` empties and instanced at runtime from `kit.glb`. Collision is 2D circles/boxes plus the height grid; no physics engine.

## 3. Blender work split

`blender/scripts/nk/` (shared Python package, owned by the kit agent, frozen before zone agents start): `materials.py` (palette of 24 named materials: gold, marble, cobble_wet, velvet, neon_magenta, fleece...), `props.py` (lamp, banner, arch, bench, stall, wisteria, booth, bin, fence, signpost, tree), `terrain.py`, `place.py` (empty helpers), `export.py` (GLB + manifest fragment, WebP, path scrub).

| Script | Output | Owner |
|---|---|---|
| `build_kit.py` | `kit.glb`, `kit.blend` | A1 |
| `build_hub.py` | `hub.glb` (terrain, hub, promenade, gate, fountain, castle) | A2 |
| `build_court.py`, `build_hexwood.py`, `build_circuit.py`, `build_lagoon.py`, `build_revue.py` | `zone_*.glb` + `manifest/zone_*.json` | A3-A7 |
| `build_guests.py` | `guests.glb` (3 faceless body types, 600 tris each, flat pastel) | A8 |
| `export_manifest.py` | merges fragments to `web/data/world.json`, `ground.bin` | integrator |

Each script is idempotent, headless, writes only its own files, and renders two preview PNGs.

**Budgets (60 fps at 1440p, bloom on):** whole park 2.0 M triangles, 350 draw calls in view; per zone 300 k; hub 350 k; kit prop 0.3-3 k; mascot 40 k with one 2K base colour + one 1K normal; guests 150 instances via InstancedMesh. Textures: kit atlas 2 x 2K, each zone 2 x 2K, tiling 1K materials, all WebP; under 600 MB GPU. Lighting: no baked lightmaps; hemisphere + one moon directional (single 2048 shadow map, 60 m range), lamps are emissive meshes plus additive ground-glow decals plus **vertex-colour light pools painted by `nk` from lamp positions**; at most 8 real point lights assigned to the lamps nearest the player. Zones beyond 180 m swap to a merged low-LOD silhouette node (`LOD__zone`).

## 4. Mascot pipeline

Mascot-suit anatomy removes work: head about 1/3 of height, **mitten hands, no fingers**, sculpted fixed face, no blendshapes. Emotion comes from head tilt, body acting, heart sprites and voice.

1. **Reference art** (`agy`): one front view per mascot, A-pose with arms at 40 degrees, legs apart, hair/ponytail/cape clear of torso and shoulders, flat grey background. Pick 1 of 4 candidates. No Tripo credits, so iterate here.
2. **Gate 0 (before any spend):** user signed in to Tripo; reference passes the silhouette checklist; credit price per job read from the MCP and written into `characters/ledger.md`.
3. **Tripo:** one image-to-model job per mascot, **quad topology**, textured in the same call, face limit about 20 k quads. Download the native model from `model_url` (no export job). **No Tripo segmentation, UV, detail-texture, rig or retarget jobs.**
4. **Pilot first:** run the knight alone through to animated-in-browser before submitting the other four. Budget: 5 jobs ideal, 1 regeneration allowed per mascot at the bare-mesh gate, hard stop at 10 jobs, then ask the user.
5. **Gate 1 (mesh, in Blender renders):** legs separate, arms clear, hair not fused to shoulders, closed head, texture acceptable from front/back/below. Fail means fix the reference and use the one regeneration; never regenerate after rigging.
6. **Rig locally (decision):** one canonical 24-bone skeleton `NOC_Rig` with Mixamo names (`mixamorig:Hips` ...), fitted per mascot by 12 landmark positions, perfectly symmetric, hips x = 0, legs vertical. Weights: Blender automatic weights on a voxel-remeshed proxy, transferred to the quad mesh, then scripted clean-up (head, hat and hair 100% to Head; mitten to Hand). Gowns (witch, princess) are rigid bells weighted to Hips with feet peeking; the walk reads as a plush waddle. Cape, ponytail and coat tails get 2-3 bone chains driven by a tiny runtime spring. Tripo's rig costs a job each, came off-centre with converging legs last time, and five skeletons mean five retargets. Fallback for one failing mascot: one Tripo rig job, weights transferred onto `NOC_Rig`.
7. **Animation, baked offline once** onto `NOC_Rig` in Blender and exported as `anims.glb` (rotation tracks + normalised hips height), so every clip plays on all five mascots by bone name. Core set authored procedurally in Python (idle sway, wave, curtsy, blow kiss, giggle, beckon, shy, pose-for-photo, wave-goodbye): big plush heads look right with puppet-like motion. Mocap for walk and dances: Mixamo FBX if the user downloads them (Adobe login is theirs), otherwise CMU BVH and the Bandai Namco set already in `dance-demo/motion` (CC BY-NC, credit in the demo). `dance-demo/retarget.js` is VRM-specific; reuse only its bone-name map (`humanBoneFromName`) as reference for the baker.
8. Export `mascot_<id>.glb`; scan every GLB for `/Users/` before it ships.

## 5. Task breakdown and risks

**Wave 0 (orchestrator, serial):** `world_plan.json`, `contracts.js`, vendor, `nk` API stubs, dialogue JSON schema.
**Wave 1 (parallel Sonnet agents):** A1 kit; A8 guests; W1 core engine with a grey-box world built from `world_plan.json`; C1 dialogue and park copy via `grok` (5 mascots x about 40 lines, branching, Velvet Rope Code respected); C2 posters, signage, UI art, mascot references via `agy`; mascot pilot (orchestrator, not delegated).
**Wave 2 (after A1 and W1):** A2-A7 zones; W2-W10 feature modules against the grey-box; voices after C1; remaining four mascots after the pilot; animation baker.
**Wave 3:** manifest merge, integration, performance pass, browser screenshot QA per zone, credits page.

| Risk | Mitigation |
|---|---|
| Tripo output fused or ugly | reference checklist, pilot, one regeneration cap, plush style hides flaws |
| Auto weights fail | proxy remesh + transfer; Tripo rig fallback; rigid gowns |
| Agents collide | one file per owner, frozen `nk` and `contracts.js`, zone wedges |
| Frame rate | instancing, light cap, LOD silhouettes, budgets enforced by a triangle-count report in `export.py` |
| Mixamo needs login | procedural core set + CMU/Bandai |
| Voices | Kokoro through `kokoro-js` on node (one download), pre-rendered, converted with `afconvert`; fallback macOS `say` premium voices |
| Tone drift | every character and guest adult, flirtation only, a "no thanks" option in every dialogue |

## 6. Cheapest over-the-top wins

1. Bloom + warm/magenta colour grade + wet cobblestone (low roughness, twilight environment map).
2. Scheduled spectacle on a 10-minute park clock: lantern parade on the ring road, cabaret, fireworks over the castle (GPU point sprites) with a HUD countdown.
3. Procedural zone music cross-fading by position (reuse `dance-demo/music.js`) plus positional crowd, fountain and coaster audio.
4. Particles everywhere: petals, fireflies, fountain spray, neon flicker, floating hearts when affection rises.
5. Mascots notice you: head tracking, a voiced call-out when you pass, remembered name and keepsakes.
6. First-person coaster with FOV kick and wind; ferris wheel timed so fireworks are visible from the top.
7. Photo mode that composites a branded frame and saves a PNG; passport stamps with a stamp-thud animation.
8. Supporting cast as animated billboards and PA announcements.
