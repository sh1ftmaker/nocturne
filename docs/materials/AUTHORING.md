# Material authoring (lands, asset builders, texture and bake agents)

STATUS: v0.2, live by default (`?mat=0` switches the library off, `?mat=flat` keeps it but drops the
patterns, `?matbake=0` ignores the vertex bake, `?mattex=0` drops the painted tiles). The single source of
names, palettes and mappings is `web/src/materials/table.json`, read by both the runtime (`web/src/materials/`)
and Blender (`blender/scripts/nkmat.py`); why it is built this way: `docs/materials/RESEARCH.md`. Every family in
every palette: `web/materials_test.html` (`?row=cobble`). Names the library could not place are listed in the
browser at `__nk.materials.unknown`; they keep their GLB look.

## The rule

**Name the material, model the form.** A surface gets its look from the NAME of its material: the runtime
swaps every GLB material for a shared, shader-driven one of the same family (stone courses, planks, tiles,
veins, wear, moss, puddles, all in real metres, mapped in world space). So:

* No UV unwrapping is needed, ever. Stretch on steep faces cannot happen: the pattern is projected in world space.
* The base colour and roughness you give a material in Blender are only what Blender previews show. In the
  game the colour comes from the land's palette (below), unless you pass `color=`.
* Use few names. Two meshes with the same name are the same material and get merged into one draw call.
  Never make a material per object or per colour shade: variation (stone to stone, house to house, plank to
  plank) is made by the shader from world position and from vertex colour.
* Emissive conventions are unchanged and belong to the light module (`docs/light/AUTHORING.md`): names
  containing `window`, `neon`, `bulb`, `lamp`, `lantern`, `tungsten`, `candle`, `glow`, `screen`, `crt` are never
  touched by the material library. Water (`water`, `waterfall`, `*_foam`) belongs to `docs/water/AUTHORING.md`.

## Name grammar

    <family>[_<land>][_<variant>][__<params>]

* `family`: first column of the table below (`ashlar`, `cobble`, `rooftile` ...).
* `land`: `hub court hexwood circuit lagoon revue` pins that land's palette. Left out, the palette follows
  the place the surface stands in (it blends over 12 m at land seams): right for anything a land script builds.
  Kits that are placed in several lands but must keep ONE land's colours (a Hexwood gate in the hub wall) pin it.
* `variant`: a colour role of the family (`light dark shade warm cool red blue violet green gold` ..., see the
  table) or a pattern (`checker radial border plain stripe`).
* `params` after a double underscore, each a letter and an integer in hundredths, joined by `_`:
  `s` scale (unit size in metres: block length, plank width, stone size), `w` wear 0..1, `m` moss 0..1,
  `t` wet 0..1 (puddles on up-facing parts), `c` a custom colour `cRRGGBB`.
  Example: `ashlar_court_dark__s60_w30` = Court ashlar, dark role, 0.6 m blocks, wear 0.3.

Get names from `nkmat.get("ashlar", land="court", variant="dark", scale=0.6, wear=0.3)` (it registers the
Blender material and returns the name; pass it as `mat=` to any `nk` call). Names end up in the GLB as they
are; Blender's `.001` suffixes are ignored.

## Families

Unit = what `scale` means, with the default in metres. "Texture" = optional tileable set the family uses
when it exists in `web/assets/tex/` (every family also renders with none: the pattern is then procedural).

| family | looks like | unit (default m) | variants | texture slot | old names upgraded to it |
|---|---|---|---|---|---|
| `ashlar` | coursed dressed stone, staggered, fine joints, chipped arrises | block length 0.60 (course 0.30) | `light dark shade warm` | `plaster` (face) | `stone_castle`, `gate_ashlar*`, `gate_sandstone*`, `castle_ivory`, `court_ivory`, `revue_ivory`, `hex_stone_pale`, `circuit_stone_band`, `rock_hub_dressed` |
| `rubble` | irregular fieldstone, deep mortar | stone 0.32 | `light dark` | `rubble` | `stone_gothic`, `gate_crookstone*`, `hexhouse_chimney`, `coaster_footing` |
| `brick` | running bond, soot, odd dark bricks | brick length 0.22 (course 0.075) | `red dark slate soot` | `plaster` (face) | `brick`, `circuit_brick_*`, `circuit_wall*` |
| `plaster` | lime stucco: trowel mottling, stains under eaves, cracks, patches showing brick at the foot | mottle 1.0 | `light warm rose plum dark` | `plaster` | `plaster`, `hex_plaster_*`, `hex_plum`, `hex_lilac` |
| `planks` | wall boards (vertical), grain, nail heads, gaps | board width 0.18 | `light dark red teal` | `woodgrain` | `wood`, `wood_dark`, `gate_timber*`, `ship_timber`, `ship_hull`, `hex_door_wood` |
| `halftimber` | plaster panels in a dark timber frame (posts, rails, braces) | bay 1.20 | `light warm plum` | `plaster` + `woodgrain` | (new: use it for house fronts instead of flat plaster) |
| `shingles` | scalloped timber or tile shingles in courses down the slope | exposed length 0.28 | `red crimson violet stripe blue green` | none | `roof_red`, `roof_purple`, `hexhouse_roof_*`, `hex_roof_*` |
| `rooftile` | clay pan tiles: rounded rows down the slope, odd pale and dark tiles | tile width 0.30 | `red terracotta crimson` | none | (new; LanternTown `lt:terracotta`, `lt:roof_tile_clay` are tinted to match) |
| `slate` | rectangular slates, cool sheen | slate width 0.30 | `blue violet grey` | none | `roof_blue`, `castle_roof`, `circuit_roof_tar` |
| `metalroof` | standing-seam or ribbed metal, patina streaks | seam spacing 0.45 | `copper lead gold crimson` | none | `lagoon_dome`, `circuit_stage_canopy` |
| `cobble` | small setts, dark joints, damp sheen | sett 0.11 | `light dark` | `cobble` | `cobble`, `lt:cobble*` |
| `flagstone` | large squared flags in random courses | flag 0.70 | `light dark` | `flagstone` | `plaza_stone`, `court_paving`, `circuit_pave_wet` |
| `marble` | polished veined slabs | slab 1.00 | `plain checker radial border dark warm` | `marble` | `marble`, `marble_dark`, `court_marble_warm`, `gate_marble_warm`, `court_basin_tile` |
| `boardwalk` | deck planks with gaps and worn middles | plank width 0.16 | `light dark teal` | `woodgrain` | `ship_deck`, `ship_wreck_wood`, `circuit_stage_deck` |
| `velvet` | velvet, carpet, plush: nap, soft sheen at grazing angles | weave 1.0 | `red purple pink teal white black` | none | `velvet_*`, `court_carpet`, `cloth_*`, `plush_*`, `ship_sail_*` |
| `gilt` | gold leaf: burnished highlights, darker hollows | 1.0 | `bright antique brass` | none | `gold`, `court_gilt`, `gate_gilt`, `castle_gold`, `hub_promise_gold`, `hub_brass`, `gate_brass` |
| `iron` | wrought iron: dark, hammered, faint rust | 1.0 | `black rust` | none | `iron`, `black`, `gate_steel_dark`, `circuit_steel_dark` |
| `paintmetal` | painted or bare steel: chipped edges, rivet rows, streaks | panel 1.0 | `steel chrome pink violet midnight red white mint` | none | `chrome`, `steel_pink`, `circuit_steel`, `circuit_truss`, `coaster_midnight`, `gate_steel`, `candy_*`, `revue_lacquer*` |
| `canvas` | awning and tent cloth, two-colour stripes, weave | stripe width 0.30 | `red violet teal cream` (+ `plain`) | none | `hexhouse_awning_*`, `lt:stripe_*`, `lt:canvas` |
| `rock` | natural rock: strata, facets, moss on ledges, dark wet band at the waterline, pale tops | stratum 0.9 | `top base moss dark` (old kit names) | `rock_strata`, `rock_facet`, `moss` | every `rock_*` palette of `asset_rock.py`, `rock`, `hex_rock*`, `lagoon_rock`, `court_crag` |
| `foliage` | leaf clumps, lighter tips, self-lit a little | leaf 0.12 | `leaf dark pine blossom wisteria` | `moss` | `leaf`, `grass`, `court_cypress`, `court_pine`, `court_hedge`, `revue_cypress`, `hex_leaf_night`, `hex_moss`, `rock_vine`, `blossom_pink`, `wisteria`, `lagoon_bougain` |
| `sand` | sand or fine gravel, ripples, pebbles | 1.0 | `sand gravel` | `gravel` | `sand`, `lagoon_sand` |
| `asphalt` | dark aggregate, patches, cracks, mirror puddles | 1.0 | `plain` | `gravel` | (Circuit ground; shared `cobble` inside the Circuit reads as wet asphalt setts) |
| `glass` | dark glazing that picks up neon and lamps | 1.0 | `dark rose amber` | none | `circuit_win_dark`, `circuit_gloss`, `circuit_black_gloss`, `revue_mirror` |

A name the library does not know is left exactly as the GLB has it (and reported once in the console:
`__nk.materials.unknown`).

## Land palettes (the colours the library uses; a `land`-less name takes the palette of where it stands)

| land | stone (ashlar / rubble) | plaster | timber | roofs | paving | metal and accent |
|---|---|---|---|---|---|---|
| hub | warm honey limestone `#c9a878`, rubble `#8f7a63` | cream `#e6d2b0` | dark oak `#4a3326` | terracotta `#b4553a`, some slate blue `#4c5a8c` | honey setts `#a8906c` | gilt, black iron |
| court | ivory `#ece0cc`, shade `#cdbfa8` | ivory `#efe6d4` | walnut `#5a4032` | gilded lead `#c9a24e`, royal blue slate `#3d4a94` | cream marble `#eee3cf`, warm inlay `#c9a070` | gold, crimson velvet |
| hexwood | plum-grey `#6a5878`, tar rubble `#3d3348` | plum `#5a3a5e`, mulberry `#70406c` | tarred black-brown `#2c2028` | two-violet stripe `#8b4fc8` / `#3a1f5c` | plum-grey setts `#6f6180` | iron, pumpkin amber |
| circuit | slate-violet `#5d5576`, band `#8a78a2` | soot `#3a3148` | charred `#2a2230` | lavender slate `#6a5c8c` | wet asphalt `#3c3850` | steel violet, magenta / cyan |
| lagoon | sandstone `#b39670`, sea-worn `#7d6c5c` | salt-white `#d9cdb8` | weathered teal `#3f6a68`, driftwood `#7a644c` | crimson shingle `#a8283e`, rust `#9a4f30` | sandstone flags `#a89274` | rust, rope, verdigris |
| revue | ivory `#f0e2cc`, rose shade `#d9c0b4` | ivory `#f2e6d2` | mahogany `#5a2a24` | crimson `#b0183a` with gold ribs | rose-cream stone `#d8c0b0`, crimson carpet `#a01c34` | gold, crimson lacquer |

## Texture slots (for the texture agent)

Optional. Each set is found by its stem in `web/assets/tex/manifest.json`; anything missing falls back to the
procedural pattern. **v0.2: the runtime reads only `<stem>_a.webp`** (neutral near-grey albedo: it multiplies
the palette colour, and its luminance is the height the bump is taken from). The `_n` normals are not
loaded: lossy WebP with roughness in blue degrades them, as the texture author said, and a height taken from the
albedo costs no second fetch. So no AO slot and no normal slot are needed; if a set needs true relief, put a
height in the ALPHA of `_a` (lossless alpha) rather than shipping `_n`. Loaded today (12 MB on the GPU with
mips): `painterly`, `plaster`, `woodgrain`, `gravel`, `moss`, `rock_strata`. `cobble` and `rubble` are painted
but not switched on (`"texMode": "struct"` on the family in table.json turns one on); the 14 procedural
`extras` are unused because the shader draws those courses itself in exact metres. `rock_facet` is not used
(baked light direction); rock uses its own strata and facet shading, and broad noise at 29 m breaks the 4 m tile.

`tile_m` = metres one tile covers in the world; `mean` = mean linear luminance (the runtime divides by it).

| stem | used by | tile_m | must show | orientation |
|---|---|---|---|---|
| `cobble` | cobble | 1.6 | setts about 0.11 m, dark joints | any |
| `flagstone` | flagstone | 3.0 | flags 0.5 to 0.9 m | any |
| `rubble` | rubble | 2.0 | stones 0.2 to 0.45 m, recessed mortar | any |
| `rock_strata` | rock (steep faces) | 4.0 | horizontal ledges and bands 0.3 to 1.2 m thick | strata along U (horizontal) |
| `rock_facet` | rock (tops, boulders) | 4.0 | chunky facets 0.5 to 1.5 m | any |
| `moss` | rock moss, foliage | 1.5 | leaf and moss clumps | any |
| `plaster` | plaster, halftimber panels, faces of ashlar and brick | 2.0 | trowel marks, hairline cracks, NO joints | any |
| `marble` | marble | 2.0 | flowing veins, NO joints (slab joints are procedural) | any |
| `woodgrain` | planks, boardwalk, halftimber beams | 1.0 | straight grain, a few knots, NO plank gaps (gaps are procedural) | grain along V (vertical) |
| `gravel` | sand, asphalt | 1.5 | fine pebbles and grain | any |
| `painterly` | every family, as a 6 m world-space brush overlay | 6.0 | broad soft strokes, mean exactly 50 % grey, low contrast | any |

Courses that must be exact in metres (ashlar, brick, planks, shingles, roof tiles, slates, seams, stripes,
checker and radial marble) stay procedural; do not paint joints into `plaster`, `marble` or `woodgrain`.

## Vertex colour (for the bake agent): `COLOR_0`, linear, 8 bits are enough

| channel | meaning | neutral (no data) |
|---|---|---|
| R | ambient occlusion over the WHOLE range: 1.0 = open (open ground, roof, wall), 0.0 = a contact (a wall foot, a crevice, under an eave); see "The range of R" below | 1 |
| G | curvature: 0.5 = flat, 1 = sharp convex edge (gets wear, chipped paint, a lighter arris), 0 = concave corner (gets dirt, moss, damp) | 0.5 |
| B | height in the object: 0 at its foot, 1 at its top (foot grime, splash-back, sun-bleached tops) | 0.5 |
| A | ROLE, written by `nkmat.consolidate()` at export, not by the bake: `1 - role / 4`, role 0 to 3 | 1 |

A mesh with no `COLOR_0`, or a vertex left plain white, renders as neutral (the runtime builds one packed
attribute, `aNkm`, so baked and unbaked meshes share one material). "No data" is plain WHITE (1, 1, 1),
from the bake and from `nkmat` alike: the library reads it as neutral, and a material that takes `COLOR_0`
as a tint (the library off, a viewer, a mesh the library does not own) is not tinted by it. A baked vertex
is never exactly white (the bake keeps B at 253/255 or less where all three would be). The sky group
(castle, crag) is baked like the land, in this same layout: never grey (R = G = B), never a tint.

### The range of R (one constant: `nkbake.AO_RANGE = (0.0, 1.0)`)

R is stored over the full 0 to 1 and needs NO rescale: `occlusion = 1 - R`.

| R | what it is |
|---|---|
| 1.0 | open: raw occlusion (the share of the hemisphere blocked within 4 m, weighted `(1 - d/4)^2`) of 0.04 or less |
| 0.0 | a contact: raw occlusion of 0.55 or more, which is what a vertex at a plain wall foot gets; inner corners and crevices clamp here |
| between | linear in raw occlusion: `R = 1 - (raw - 0.04) / (0.55 - 0.04)` |

Until round 4 the data ran 0.25 to 1.0 with a wall foot at about 0.45 and big open faces near 0.78, and the
shader rescaled for it (`( 1.0 - AO ) / 0.5`). The reasons it never reached the ends: R was the raw
occlusion with a floor of 0.25; a fifth of all vertices (corners buried in other geometry) held a constant
0.55 that was interpolated over the visible part of every face they belonged to; and ground, deck and roof
faces took their corners' contact shade for their whole area. Measured after the change (share of area per
tenth of R, 0 to 1; hidden faces included): circuit 8 4 5 8 7 8 12 9 9 28, lagoon 16 6 7 9 7 7 9 8 8 24,
hub 13 6 7 10 7 7 11 7 7 26; faces that look up hold 38 to 47 % of their area at 0.9 or more (27 % before). R darkens toward violet at wall feet and in corners, G lightens arrises and chips paint, B adds
foot grime and moss. LanternTown models keep their own `COLOR_0` meaning; the bake must not touch `lt/`.

## Roles: why fewer names is fewer draw calls

The export merges static meshes per material NAME per cell, so two names that differ only by tint cost two
draws. `nk.export()` therefore calls `nkmat.consolidate()` (after the bake, before the merge): every name that
maps to the same library material is folded into it and its tint becomes a role in alpha (`light`, `dark`,
`warm` for walls; `top`, `base`, `moss` for rock; see `roles` per family in table.json). `NK_MATMERGE=0`
switches it off. Measured on scratch builds of all six lands, names per land without and with folding: hub 96 to
71, court 66 to 46, hexwood 69 to 52, circuit 54 to 48, lagoon 68 to 56, revue 62 to 51.

A fold is refused where it would ADD meshes: into a see-through or water name (the export never merges those),
or where light names (one mesh each for the whole land) would become one heavy name cut into 80 m blocks; the
build log says `NKMAT <land>: not folded, it would add meshes: ...`.

## LanternTown catalogue (`web/assets/glb/lt/`)

The 56 models keep their textures, UVs, tint and instancing. `web/src/materials/catalogue.js` chains one edit
onto their existing shared materials by name (`lt:plaster_*`, `lt:ashlar_*`, `lt:stone_*`, `lt:brick_*`,
`lt:rubble_*`, `lt:wood_*`, `lt:terracotta`, `lt:roof_*`, `lt:slate`, `lt:leaf`, `lt:hedge`): the palette of the
land the copy stands in (relative to the hub's, which they were painted for), broad world-space variation, and
grime at the foot with a lift toward the eaves (one byte per vertex, 1.6 MB in all). No material is added.

## Contact shade and height

R (occlusion) darkens albedo toward the night's violet and cuts ambient light; it is deliberately strong
(`?matbake=0` shows the park without it). B (height) gives walls a grimy foot and a lighter top, and rock a
dark wet tide line at its foot and a lighter crest. Rock: keep `rock_*` names (the light module adds foot haze
and a rim to them); beds are 0.9 m (`__s`), moss sits on ledges and tops, `rock_strata` is laid over twice at
two sizes so the 4 m tile does not repeat.

## Round 3 changes to know about

- `smooth` is a pattern token: `ashlar_<land>_smooth` (hairline joints, no chips; the Revue's ashlar is always
  smooth) and `marble_<land>_smooth` (no veins, no joints: statues; names with `statue`, `sculpt`, `bust`,
  `figure`, `cherub` get it by themselves).
- A land's own meshes are pinned to that land's palette (sky groups included); only zone-less things (props,
  rides) take the palette of where they stand, so nothing is repainted across a seam.
- Contact shade WAS scaled to what the bake wrote in round 3 (a wall foot about 0.45, the maximum 0.78) and cubed
  toward the contact. Round 4: the bake writes the full range (see "The range of R"), so the shader must use
  `occlusion = 1 - R` with no `/ 0.5`. And the ground has its vertices now: the bake lays contact skirts
  (strips of the ground's own material with vertex rows on the contact line, 0.4 m and 1.2 m out) along wall
  feet on paving, decks and roofs; they are ordinary faces of the ground's mesh and need nothing at run time.
- Roofs are dark and desaturated (no self light); gilt reflects a made-up evening; cobble is 0.13 m coursed setts
  whatever `__s` says; rock beds are 0.75 and 1.5 m and filter to broad tone bands with distance.

## Using it from a build script

    import nkmat
    wall = nkmat.get("ashlar", land="court", scale=0.6, wear=0.3)      # returns the material name
    floor = nkmat.get("marble", land="court", pattern="radial", center=(0, -42))
    nkmat.canonical("roof_red", "lagoon")                               # what an old name becomes, and its role

Old names need no change: `aliases` in table.json maps them (per land where the same name means different
things), then `keywords` catches the rest by word (`roof`, `plank`, `hedge`, ...) and keeps the GLB colour.

## Do and do not

- DO pick the family for what the thing IS and let the land palette colour it; pass a colour only for an accent.
- DO give sizes in metres (`scale`): setts 0.11 to 0.14, bricks 0.22, ashlar courses 0.3 to 0.6, flags 0.6 to 0.9.
- DO model reveals, sills, plinths, quoins and eaves: the material gives a wall its skin, not its depth.
- DO NOT invent a name per tint (`wall_cream2`): use a role or a land palette, or you add a draw per cell.
- DO NOT clone, UV-unwrap or scale for texture density: mapping is world space; UVs are ignored.
- DO NOT put `window`, `neon`, `bulb`, `lamp` or `lantern` in a surface name: those belong to lighting and the
  library leaves them alone (this is why `court_window_niche` is not mapped: rename it `ashlar_court_niche`).
- DO NOT use a paving family for a wall to get a stone look: on faces steeper than 60 degrees paving turns into
  coursed kerb stone on purpose (this is what ended the stretched cobble on steep faces).

## Mistakes the reviews found, and the name that fixes each

| seen | cause | use |
|---|---|---|
| smooth orange plaster on every wall | one flat `plaster` name everywhere | `ashlar` plinth and quoins, `plaster` above, `halftimber` upstairs |
| 1.2 m masonry blocks | pattern scaled by object size | `ashlar__s45` (metres, world space) |
| lilac glossy 0.6 m cobble | old canvas texture and a wet sheen everywhere | `cobble` (0.13 m, land palette; puddles only where `wet`) |
| smooth pale-blue rock | flat colour | `rock_<land>` (strata on steep faces, facets on tops, moss, waterline) |
| roofs black-maroon from the air | dark albedo, sky light only | any roof family: palettes are lifted and roofs carry a little self light |
| dark mauve paving where the picture has cream marble | `paving` name in the Court | `marble_court`, `marble_court_checker`, `_radial`, `_border` |
| blank mustard paving | flat `plain` floor | `flagstone` or `cobble` |
| cardboard house fronts | no contact shade, no depth | keep the bake on (R channel) and model the reveals |
| parterre reads as a solid green slab | one box with `foliage` | foliage is a surface, not a volume: model clipped hedge rows with gaps and beds of `sand_gravel` between |
