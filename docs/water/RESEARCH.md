# Water: what the research said and what was chosen

Fetched 2026-12-10. Target: three.js r170, classic `WebGLRenderer` (WebGL2, GLSL), the park's own HDR chain
(`modules/post.js`: scene colour + depth texture -> resolve with screen-space reflections -> bloom -> grade)
and its clustered light grid (`core/lighting.js`). Not WebGPU/TSL, so the current three.js water work
(`WaterMesh`, `webgpu_backdrop_water`, `webgpu_ocean`, `webgpu_volume_caustics`) can only be mined for ideas.

## Where the state of the art is

The best stylised browser water today is one surface that reads depth for colour, refraction and foam, moves
with scrolled or flow-mapped normals, mirrors with one planar pass or SSR plus a fallback, and takes stamped
ripples. Realistic/FFT water has moved to WebGPU. Worth opening: madebyevan.com/webgl-water,
jeantimex.github.io/threejs-water, elysium.thebenezer.com, glowbitgames.com/games/plip-plop,
stylized-water.vercel.app.

## Decisions

| Question | Options found | Chosen, and why |
|---|---|---|
| Reflections | Planar (`Water.js`, drei `MeshReflectorMaterial`): one full scene pass per water level. `SSRPass`: 2 to 3 extra scene passes. Probe/sky. Lagarde's order: planar, SSR, cube, sky. | No extra scene pass. The park has about 30 sheets at a dozen heights and already owns an SSR resolve: the wet mask now stores surface height, so SSR works on water (and paving) at every level. Under it, analytic sky + moon, and the 4/10/16 nearest lamps mirrored as slope-space Gaussian lobes: Lagarde's point that long vertical streaks sell a wet night and Blinn-Phong under-stretches them. Streaks never fall off screen, SSR adds the silhouettes. |
| Depth colour, shoreline foam | Scene depth minus surface depth (Ameye; three.js backdrop water; Mugen87's foam). Problems reported: banding on mobile, foam vanishing at steep angles, cost with MSAA and transparency (Codrops 2025 dropped it); the Elysium thread's fix: a top-down "vertical depth" texture rendered once. | The once-rendered top-down picture, per sheet: lit bed colour + water column depth + a parity pass (back faces minus front faces) that finds solids standing in the water. View-independent foam, true depth colour, fake refraction by parallax into the picture, zero per-frame cost, works with MSAA. Shore distance is that mask blurred (1 m for foam, 7 m as an "open water is deeper" cue over flat beds). |
| Waves | Gerstner sums (GPU Gems 1, Catlike "Waves"), FFT (jbouny), scrolled normals, flow maps (Catlike "Texture Distortion", `Water2.js`). GPU Gems: sines/normal detail suit calm ponds. | Three rotated scales of one tileable slope texture; no vertex displacement (ponds, canals, a sheltered lagoon). Flow maps were not needed: falling water has its own UVs. |
| Caustics | Wallace: project the refracted light front, brightness = old area / new area (dFdx/dFdy), needs a caustics pass per pool; Renou's ports. | The idea, not the pass: light gathers on the borders of a warped cell lattice, baked into the noise texture's blue channel; two scrolled samples combined with `min` give the moving web. Used on the bed (fading with depth) and, from the glow map, on walls for 2 m above the waterline. |
| Glow on the land | Volume raymarch (`webgpu_volume_caustics`), emissive gradients, extra lights. | A 512 px park-wide map (blurred accent colour + surface height of nearby water) read by every lit material through one hook in the light engine: one lookup, falls off with height, strongest on walls and undersides. |
| Ripples, wakes | Ping-pong heightfield (`webgl_gpgpu_water`, 128 px, 2 passes); analytic rings (Plip Plop: up to 32); top-down additive stamp target. Kelvin wake half-angle 19.5 degrees. | Analytic rings and foam blobs, up to 224, instanced into one 256/512 px float target that follows the camera (64 m, texel-snapped). A boat dropping a ring every 0.45 m draws its own V. One small pass, skipped when nothing is alive. |
| Waterfalls | Savakis (CC0): stretched scrolling noise, banding, bottom foam. Season: separate foam/body/highlight shells, V raised to a power for acceleration, eroded splash cards. Roodhuizen: gradient-driven whitening, extra shells. | Shells on a ballistic ribbon whose V is time since the lip (so streaks stretch as it accelerates), glass at the lip breaking to white, ragged eroded sides, a churning skirt, GPU-animated mist and drops, an accent light at the foot, rings and foam stamped into the pool. Painterly (no banding), HDR so it blooms from 150 m. |
| Wet ground | Lagarde "Observe rainy world": darker diffuse, brighter specular, puddles, streaks. | Already in the park (puddle mask + SSR); generalised to every height and opened up with a `WETGROUND` mark. One system only. |

## Sources that mattered most

1. Sebastien Lagarde, "Water drop 4a: reflecting wet world" and "Observe rainy world" (reflection fallback order; streaks): seblagarde.wordpress.com/2013/09/08/water-drop-4a-reflecting-wet-world/ , seblagarde.wordpress.com/2012/12/10/observe-rainy-world/
2. Elysium thread (depth-foam failure modes, top-down depth fix): discourse.threejs.org/t/elysium-the-most-beautiful-stylized-world-on-the-web/55541 ; with Alexander Ameye's recipe for what depth should drive: ameye.dev/notes/stylized-water-shader
3. "How we made waterfall in Season" (shells, acceleration, eroded splashes): realtimevfx.com/t/how-we-made-waterfall-in-season-a-letter-to-the-future/23420 ; Hali Savakis, "Unlit waterfall" (CC0): halisavakis.com/my-take-on-shaders-unlit-waterfall-part-1/

Also read: evanw/webgl-water (MIT header in renderer.js) and martinRenou/threejs-caustics, threejs-water (BSD-3);
jeantimex/threejs-water (MIT); three.js r170 `Water.js`, `Water2.js`, `webgl_gpgpu_water`, `webgpu_backdrop_water`,
`SSRPass` (MIT); thaslle/stylized-water (MIT, Codrops March 2025); 0beqz/realism-effects (MIT); pmndrs drei
`MeshReflectorMaterial` (MIT); Catlike Coding "Waves", "Texture Distortion" (code MIT-0); GPU Gems ch. 1; Plip Plop
thread (analytic rings); Sea of Thieves SIGGRAPH 2018 talk. No code was copied from any of them: all shaders
here are written for this park. Not verified: Wallace's Medium caustics article (403; technique read from his
source), Three.js Journey "Raging Sea" (paywalled); no good write-up was found for fountains, thin sheets on
steps or Kelvin wakes in games.

## Cost model

Per frame: the water's own pixels, one 256/512 px ripple pass (medium/high, only while rings live), one
texture lookup in lit materials for the glow (medium/high). Once, when the scenery settles: two small
top-down renders per sheet and four blurs. No planar pass, no depth pre-pass, no copy of the frame.
