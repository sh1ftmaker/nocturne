# NOCTURNE, the City of Enchantment

A fictional, adults-only night-time theme park you can walk around in a browser. Six giant plush
mascots with anime-girl heads flirt with and court the guest (you). Rides, games, shops, food
stalls, shows, a lantern parade, fireworks, a photo mode and hand-in-hand dates.

Everyone in the park is an adult. The tone is flirtatious and romantic and never explicit.

**Play it:** https://sh1ftmaker.github.io/nocturne/ (desktop browser, about 290 MB of assets).

## Run it locally

```bash
python3 -m http.server 8830 --bind 127.0.0.1 --directory web
```

Then open http://127.0.0.1:8830/. Add `?auto&fps` to skip the title screen and show a frame counter.
`G` cycles the quality preset; `Esc` opens the pause sheet (quality, view, keys, reset).

## What is here

| Folder | Contents |
|---|---|
| `web/` | The demo: three.js, no build step. `web/assets/glb` holds the built park and mascots |
| `blender/scripts/` | Headless Blender scripts that build the park, mascots and guests and export glTF |
| `bible/` | The park bible (world, characters, tone), written with Grok |
| `docs/` | Design notes |
| `tools/` | Image generation and cast-renaming helpers |
| `art/` | Generated concept and hero art |

Raw source material is not in the repository: Mixamo FBX downloads, raw Tripo model downloads, the
LanternTown checkout, reference images and Blender preview renders. The demo does not need them.

## Credits and licences

- **Buildings:** high-detail models from [LanternTown](https://github.com/zalo/LanternTown) by
  Johnathon Selstad, MIT licence. Its licence and third-party notices are copied into
  `web/assets/glb/lt/`.
- **Rendering:** [three.js](https://threejs.org), MIT licence (`web/vendor/LICENSE`).
- **Whole-body moves** (`web/assets/physics/moves_*`): controllers trained on motion capture, retargeted to the
  park's bodies and cut to length. From the [CMU Graphics Lab Motion Capture Database](http://mocap.cs.cmu.edu),
  created with funding from NSF EIA-0196217; and from [100STYLE](https://www.ianxmason.com/100style/) by Ian Mason,
  Sebastian Starke and Taku Komura, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Mascot models:** generated with Tripo from generated reference art, then rigged and skinned in
  Blender by the scripts here.
- **Animation:** motion from Adobe Mixamo, retargeted and baked into the shipped models. The raw
  Mixamo files are not redistributed.
- **Writing:** Grok, edited for the park's content line.
- **Music, ambience and sound effects:** synthesised in the browser with Web Audio. There is no recorded
  speech: every line is text.
