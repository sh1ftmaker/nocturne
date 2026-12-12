# Speed (I1): phone memory, stalls, triangles

Measured with `tools/speed/run.sh '?auto' 20 tools/speed/tour.js` (iPhone emulation in headless Chrome, 844x390 at 3x, three laps of the six
lands; `inject.js` counts GPU textures/buffers/bitmaps). `NK_PORT` picks the Chrome (default 9351). `&vertices=keep` is the old behaviour.
`tools/speed/stalls.js` (frames over 50 ms) and `tools/speed/budget.mjs` (check_park on port 9351/NK_PORT, not 9222) are the other two.

## I1-a  Vertex arrays held twice  (fixed)
Where: core/phone.js (`freeVertices`), people/farbody.js (`hasCopy`).
Wrong: every land, building and mascot mesh kept its position/normal/uv/index arrays in the page after the graphics card had its copy:
243 MB of typed arrays (zones 111 MB, buildings 45, far meshes 27, mascots 36).
Done: on a phone only, three's `BufferAttribute.onUploadCallback` notes each uploaded static attribute; the 4 s sweep in `keepInMemory`
(after boot, from the second sweep) nulls the arrays of the lands' static meshes (not DYN__ parts, water, skinned bodies without a far copy).
Bounds are computed first. Result (same tour, `&vertices=keep` vs default): arrays held 250 MB -> 103 MB at the end of lap 3, V8 "arrays"
286-312 MB -> 159-165 MB, JS heap 390-520 MB -> 245-330 MB. Frame rates equal (45-60 fps in this software GPU), no console errors.

## I1-b  Wet-ground map kept its depth buffer  (fixed, all devices)
modules/post.js `bakeWet`: the 2048x2048 map was drawn into a target that kept a 16.8 MB depth renderbuffer for good. Now drawn into a
temporary target with depth, copied 1:1 into a colour-only one, temporary freed. Desktop shots at three viewpoints before/after look the same
(only the crowd differs).

## Stalls over 50 ms (tools/speed/stalls.js, phone, after start)
First sight of each of six lands and each of the seven shows forced to start at its mark: 3 frames over 50 ms in all (50, 67, 67 ms, first
sight of the Court). Nothing to fix.

## Triangles per view (tools/speed/budget.mjs, desktop)
Worst settled view 1.36 M (hub top), worst frame of the teleport sweep 1.37 M, of the gate walks 1.33 M; none over 1.5 M. Not changed.

## Left
* ~100 MB of vertex arrays still held: catalogue buildings (45 MB) of models not yet drawn (their upload has not happened; freed once seen).
* 1024-pixel Tripo prop textures (map, normal, specularIntensity, 5.6 MB GPU each, 4 MB decoded) in the mascots' props; capping them at 512 or
  dropping the specular map would change the look: not done.
* Shadow map 2048x2048 (33 MB) and the 1024 character textures are the next largest GPU items; physics wasm was not loaded in these runs
  (`wasm 0`), so its heap is unmeasured.
* The 4 s sweep is time based: lands that are drawn first thing are freed some 8 s after boot.
* Files outside the list touched by one hunk each: modules/post.js (I1-b). Real-device memory (PSS) is not measurable here: the shared headless
  Chrome's numbers include other agents' tabs.

## Round 2 (review)
* Heap claim (minor): agreed, heap readings swing with garbage collection. The claim now rests on the arrays figures after gc as measured in round 2 (same tour, one run each, after gc): arrays 164-165 MB with the fix against 283 MB with `&vertices=keep` (reviewer: 162-168 vs 308). The I1-a heap figures (245-330 against 390-520 MB) are withdrawn: the ranges overlap near 430 MB. The keep run of the second pair hung in the tour script on this loaded machine and was killed, so only one pair was repeated.
* bakeWet transient (minor): true. During the one blit the 2048 colour+depth target (33 MB) and the resident colour map (16.8 MB) exist together: peak 50 MB for one frame, against 33 MB before; resident 16.8 MB afterwards, against 33 MB before. It cannot be avoided without keeping the depth buffer (the old state), so it stays; the bake happens once per static light change, not per frame.
* freeVertices hand-off (minor): reproduced with three alone (BoxGeometry with skin attributes, arrays nulled): `SkinnedMesh.computeBoundingSphere()` threw "Cannot read properties of null (reading '0')" on the mesh and on its clone. The reviewer could not hit it because bodies are parsed with their own geometry today. Fixed in core/phone.js: on phones `SkinnedMesh.prototype.computeBoundingSphere` copies the geometry's sphere when the arrays are gone. people/vrmActor.js (one line) skips the floor/top scan of a geometry without arrays instead of throwing.

## Hitches while things stream in (desktop, profiled)
Frames while the gate opens and the mascots arrive, 15 to 18 s each. The first run shared the machine with another test, so its numbers are
somewhat too high; what took the time was read from the profile, not from the difference.

| | over 34 ms | over 50 ms | over 100 ms | worst |
|---|---|---|---|---|
| before | 107 | 51 | 11 | 341 ms |
| after | 6 | 0 | 0 | 43 ms |

Moved to a worker (`core/backroom.js`, jobs in `core/backroom.worker.js`; without a worker the same sums run in the page, `?backroom=0` tries it):
* fitting the clips to a mascot (`people/vrmRetarget.js` fitClips): 160 ms each, was one block
* measuring her (`people/vrmMeasure.js`), her coarse far body (`people/coarse.js`, 20-50 ms a part)
* decoding and shrinking her pictures (`people/vrmLoad.js`, `core/pictures.js`)
* the floor under petals and fireflies (`core/drops.js`): was rays through whole lands, 60-100 ms a frame

Compared for eight mascots (clips, measurements, picture sizes), four far bodies and all 81 emitters: the results are the same as before.

Spread over frames, not threaded: the route search (`holds/route.js`, `together.way()`), since it asks the live collision world at each step.
`together.route()` still answers at once; do not use it in play (worst case seen 1.5 s).

A worker has no import map: name files by path there (`vendor/three.module.js`). GitHub Pages sends no COOP/COEP headers, so there is no
SharedArrayBuffer. Phones let go of vertex arrays (`core/phone.js`): ask for everything a job needs before the first wait.

Left: first use of a texture or shader (5-8 ms each, several at once make one frame of 40-75 ms on entering a land). Not measured on a real phone.

## An ordinary frame, nothing loading (desktop, physics on, two runs each, median ms of a step)

| | before | after |
|---|---|---|
| hub, at the gate | 12.2, 10.4 | 10.5, 9.9 |
| Circuit with the crew | 10.9, 9.6 | 6.9, 8.8 |
| Court | 12.1, 12.1 | 9.9, 10.0 |

* `core/matrices.js`: the renderer's own matrix update skips what is hidden or, for a VRM mascot, outside the view (put right when shown, and at
  one picture in eight meanwhile). Was about 3 ms a frame, now about 1.3. `?matrices=all` switches it off.
* `people/swing.js`, `people/swing.worker.js`: hair and cloth in a worker, a frame late, half as often beyond 14 m, a quarter beyond 28. Compared with
  three-vrm over 150 frames and 1278 joints: within 0.11 degrees, once the library is given the true bone length. The library measures it to where the
  child was a step ago, so its tips stretch and shrink at a collider; ours do not. `?backroom=0` uses the library.
* `core/slices.js`: the looks at every object in the park (phone pictures twice a second, some 20 ms with the processor slowed four times; the phone's
  clean-up every 4 s; the shadow scan twice a second) are spread over frames.

## Numbers from a real device
`node tools/phone/serve.mjs --port <n>` serves web/ with `tools/phone/telemetry.js` in the page and writes down what it sends every 4 s: errors, frame
times by part of the frame, slow frames with what took the time, what the graphics card holds. Open it on the phone through the terminal's proxy
(`https://terminal.sels.tech/lp/<n>/`; same origin, behind the login); `?bench` also times the park without one thing after another
(`core/bench.js`, a minute and a half). `node tools/phone/read.mjs [visit|last]` reads it. A visit that ends without `closed` or `hidden` was killed,
crashed or lost its net. The published park has no telemetry.

### What an iPhone waits for (2026-12-12, two visits, low quality, 603 x 1026)
Cool, the park runs at 60; after a minute or so the same view at the gate went from 18 to 55 ms. Then, in the street: 47 ms as it is, 36 with
0.36 of the pixels, 19 with plain materials (`overrideMaterial`), 45 to 50 without mascots, crowd, physics, particles or buildings. So it is the
shading of each pixel, made worse by heat. The page's own work was 8 to 18 ms. Note that plain materials also lack the dissolve's `discard`
(core/lod.js), which can keep an Apple chip from skipping hidden pixels: which part of the shading it is, `?bench` now asks (`?bench=parts` is the old one).
A desktop card cannot answer it: it draws the view in 2 ms and the noise is larger than the differences.
What phones leave out since: 12 of 16 looks at the moon's shadow map, highlights of all but the brightest lamp of a cell, 3 of 4 looks for a roof
(`CUT` in core/lighting.js). The resolution no longer goes back up because a step down "did not help" while the chip is what the frame waits for.

### Shaders before the gate opens (2026-12-12)
All shaders used to be made by the first frame, which froze the page. A browser keeps them between visits, but by their text: any change to
core/lighting.js makes everybody's browser make them all again. A MacBook (M5, Chrome) needed 8 to 14 s for the shaders of one view. Now `main.js`
waits for `ctx.post.warm()` (compileAsync into the scene's own target, after the painted tiles have arrived, since those change the programs) with the
title's bar up, 30 s at most; `?nowarm` skips it. Nothing kept, desktop, twice: gate after 8.6 s and then a frame of 6.8 s, against gate after 3.6 to 3.9 s and a worst
frame of 0.8 s. So put changes to the shared shader text together rather than one a day.
The resolution also no longer goes down because the GPU timer reads over 14.5 ms while the frames arrive on time: a chip with time to spare clocks down
and fills the frame (that MacBook went to 0.7 at a steady 60).
