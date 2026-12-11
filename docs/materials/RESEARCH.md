# Materials: what was looked at, what was taken, what was decided

Constraints that drove every choice: three.js r170, no build step, a 900 draw-call budget with little headroom
(the export merges per material NAME per cell), no extra full-screen pass, few textures, materials shared and
never cloned, per-object variation only from vertex attributes or world position.

The sources below are named from memory of well-known articles and talks; the links were not re-fetched while
writing this, so check a URL before quoting it.

| technique | source | taken | left |
|---|---|---|---|
| World-space and triplanar mapping | Ben Golus, "Normal Mapping for a Triplanar Shader" (bgolus.medium.com); Inigo Quilez, "biplanar mapping" (iquilezles.org/articles/biplanar) | mapping in metres from world position, so merged meshes need no UVs and a course is the same size everywhere | three or two lookups per sample: instead ONE projection on the face plane taken from the screen-space derivatives of world position (u along the wall, v up it), which also keeps courses level on slopes |
| Stochastic and hex tiling | Heitz and Neyret, "High-Performance By-Example Noise using a Histogram-Preserving Blending Operator" (2018); Mikkelsen, "Practical Real-Time Hex-Tiling" (JCGT 2022) | the idea that repetition is broken by per-cell randomness: every block, sett, tile and plank gets its own hash for tone | three texture taps per sample; not needed once the courses are procedural |
| Macro variation | Unreal "macro texture variation" practice; Sea of Thieves art talks | one 256 px four-channel noise read at 29 m and at pattern scale: warm and cool drift, value drift, so a 60 m wall is not one colour | detail-texture stacks |
| Procedural patterns versus textures or arrays | Inigo Quilez, "voronoi edges", "filtering the checkerboard" (iquilezles.org); The Book of Shaders | courses, setts, tiles, slates, planks, checker and radial marble drawn in the shader in exact metres, faded to their mean colour as the pixel footprint grows (no shimmer, no mips needed) | a texture array per family: 25 families of 1024 px with mips would be roughly 140 MB; five small painted tiles are 6.7 MB |
| Trim sheets | Insomniac "ultimate trim" (Morten Olsen, GDC) | nothing at runtime | needs unwrapped, hand-laid UVs; the lands are generated and merged |
| Vertex-colour AO | Sea of Thieves, Alba, low-poly practice generally | R channel as contact shade, tinted violet instead of black to stay in the night palette | lightmaps |
| Curvature edge wear | Substance-style generators; Blender bevel and pointiness bakes | G channel lightens arrises and drives chipped paint and plaster | screen-space curvature (a pass) |
| Height-blended moss and grime | Unreal height-lerp; Sea of Thieves rock | moss where noise, up-facing normal, concavity and low height agree; foot grime from B | per-texel height blending between two full sets |
| Gradient tint | Sable and Alba (flat tone plus gradient), Genshin ramp shading | land palette looked up by world position from one small array texture, blending across land seams; per-vertex roles for light, dark and warm parts | ramp textures per material |
| Wetness | Sebastien Lagarde, "Water drop" series (seblagarde.wordpress.com) | darken albedo, drop roughness, flatten the bump in puddles; `wet` is a plain input so the water module owns where | rain ripples, flow maps |
| Stylised specular and rim | Genshin Impact GDC 2021 talk; Sea of Stars lighting talks | gilt and velvet keep the standard BRDF with roughness shaped by the pattern; roofs get a little self light so they read from the air | a custom toon BRDF: it would fight the light grid in `core/lighting.js` |
| Painterly reference | Ghibli background paintings; Bruno Simon's folio; pmndrs examples | a 6 m world-space brush overlay multiplied over every family; strong value grouping, warm lit sides | outline or kuwahara passes |

## Decisions

1. One `MeshStandardMaterial` per (family, palette, variant, parameters), found by NAME, patched with
   `onBeforeCompile`; one program per family (25), uniforms per material. Nothing is cloned.
2. Variation comes from world position and one packed vertex attribute (AO, curvature, height, role). Names
   that differ only by tint fold into one material with roles: this is the draw-call win.
3. Patterns are procedural and in metres; painted tiles add only surface feel (plaster, grain, gravel, moss,
   brush). No normal maps, no AO maps.
4. A shader that fails to compile restores the original materials and logs once (`?mat=break` tests this).
