# Afterglow: the park with baked light and generated houses

Branch `afterglow`, served from `gh-pages:/afterglow/` next to the park (`tools/afterglow/publish.sh push`). Only `src`, the baked light
and an `index.html` with `<base href="../">` are published there; models, pictures, sounds and libraries are the park's own. It keeps its
own save (`nocturne.save.v1.afterglow`), started from a copy of the park's.

## Light

| What | Where it is made | Where it is used |
|---|---|---|
| Bounce of every lamp, window and the moon (5 bounces, path traced), with a direction; how open a place is to the sky; light in the air | `tools/afterglow/bake.cpp` (C++, Embree 4) -> `web/data/light/volume_1.bin` (1 m, desktop), `volume_2.bin` (2 m, phone) | `light/baked.js`, `core/lighting.js` (two 3D texture lookups) |
| Shadow of each of the 1218 lamps: distance in every direction, octahedral, 64 or 128 texels | same -> `lamps.bin` | `nkLampSeen` in `light/baked.js`: one lookup a lamp on phones, four on desktop |
| Which lamps shade per pixel ("key") and which give all their light to the volume | same: at most 6 key lamps in a 4 m cell (phone 4) wherever it can be done | `light/lampgrid.js`, in `light/bake.worker.js` |
| Haze round the lamps, contact shade (desktop), exposure that follows the light | at run time, from the volume and the depth | `modules/post.js` |

Lamps are matched to their shadow by position. A lamp that was moved or added after the bake simply has no shadow; nothing breaks, but
bake again. `?bake=0` switches all of it off.

Bake (about 50 s, after an export of 10 s; Embree's release archive unpacked in `$EMBREE`):

    node tools/afterglow/serve.mjs 8841 web          # serves the park and takes the export
    NK_CDP=9377 tools/afterglow/bake.sh              # export, bake, pack (bake.sh nopark: without a new export)

Generated houses must be in place when the scene is exported (they are, unless `?gen=0`).

## Generated houses

`web/src/gen/`: `houses.js` says what a house is (footprint, storeys, style, openings), `building.js` builds it, full and reduced, in workers
(`core/pool.js`), `material.js` is the one material for all their surfaces (patterns by surface number, rooms behind the glass), `place.js` puts
them where the BUILDING marks are. `?gen=0` brings the old models back. The large houses along the street are part of the hub's own GLB and
are not generated.

## Draw calls

Signs: shared pictures, one mesh each. Particles: one mesh a type. Halos (`glowSprite`): one mesh for the park. Skyline pieces: joined by material.

## Measuring

`shots.mjs` (fixed views: picture, ms, calls; `--phone`; fails when a shader takes more than the 16 textures an iPhone has: the library's materials
are AT 16, so a new texture in the shared lighting must replace another), `profile.mjs` (where a frame's time goes), `first.mjs` (first sight of each land),
`gpu.mjs` (the graphics chip's time for a picture; take five alternating runs, single ones scatter by 10% and more),
`houses.mjs` (close-ups of each generated house). All need a browser on `$NK_CDP`. Wait until the mascots are in before comparing times.
