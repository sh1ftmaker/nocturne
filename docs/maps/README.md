# Park maps and the modelling brief

Every land is modelled from these sheets so the six lands read as one park.

| file | what it is | use it for |
|---|---|---|
| `codex/park.png` | THE canonical picture of the park (bird's-eye from the south) | overall look, how lands relate, skyline |
| `codex/<land>.png` | the canonical sheet of each land, same style | what to build: terrain, heights, architecture, colour, light, set pieces |
| `plan/<land>_annotated.png`, `plan/park_annotated.png` | measured top-down plans of the park as it stood before this rebuild (1 unit = 1 m, north up), with every gameplay mark named | true footprint, borders, gates, scale; the list of things that must still exist |
| `plan/<land>_clean.png` | the same without labels (it was the image model's layout reference) | |
| `painted/<land>.jpg` | a flat top-down painting of the old layout | street pattern reference only |

Sheets were drawn by an image model from the plan, so they are faithful in arrangement, not in metres. Where
a sheet and the footprint disagree, the footprint, gates and seam heights below win; inside those, build what
the sheet shows. Tools: `tools/park_plan.py` (plans), `tools/gen_maps.py` + `tools/map_prompts.json` (sheets).

## One park: rules all six lands share

* **Terrain is the point.** The old park was nearly flat. Every land now has at least 12 m between its lowest
  and highest walkable floor, reached by stairs, ramps, bridges, switchbacks, decks. Cliffs, retaining walls,
  ravines and terraces are modelled as real geometry, not implied.
* **Seam heights** (`blender/scripts/park.py`, `park.base(x, y)`, already steepened): 0 at the arrival,
  +4 from y -46 to 22, +8 at y 36..44, +16 at y 72, +22 from y 100. Gates: revue, lagoon, hexwood, circuit
  gates, witch walk and smuggler's stair at +4; court gate +8; west and east posterns +16. Each gate keeps a
  flat apron 4 m deep. `nk.terrain` blends your heights to the seam within 3 m of a shared border.
* **Target levels** (walkable floors, metres):
  hub: arrival 0, Lantern Row ramps to the plaza +4, canal water +0.5 in a cut with quays at +1, north bank +8.
  court: lower terrace +8, middle +13, upper +18, ramparts and keep walk +24, castle crag beyond.
  hexwood: midway +4 to +8, a foggy ravine down to 0 crossed by bridges, manor rise +12, Gallows Hill +26 (wheel).
  circuit: boulevard +4, skywalk decks +8 and +12, coaster yard +10, north end +16 at the postern.
  lagoon: harbour street +4 on the cliff top, ledges and boardwalks between, quays -5, deep water -6, cave fall from +4.
  revue: Marquee Row +4, the theatre bowl stepping down to a floor at -2, palace roof terrace +10.
* **One light.** Violet twilight sky, warm gold lantern pools (lamp every 8 m), each land adds ONE accent
  colour of its own: hub amber, court white-gold with crimson, hexwood poison green and pumpkin orange,
  circuit magenta and cyan, lagoon turquoise glow from the water, revue warm white bulbs on crimson.
* **One wall.** The park wall and gatehouses are pale stone with gold caps and round towers, the same on
  every land's rim (`nk.rim`), dressed per land only on its inner face.
* **One scale.** Mascots are 2.45 m and must pass every gate, door they use, stair and bridge: 3 m clear
  width, 3.2 m clear height on anything walkable. Guests are 1.78 m. Stairs: 0.16 m risers.
* **Reuse first.** Buildings come from the LanternTown catalog (`web/assets/glb/lt/catalog.json`, 56 models,
  `nk.lt`), props from the kit (`build_kit.py`), rides and moving groups from the legacy land scripts
  (`nk.capture`). Model new geometry in your own script only for what none of those give: terrain, cliffs,
  terraces, stairs, bridges, decks, caves, signature set pieces, land-specific dressing.

## Gates: who builds which (so no gate is built twice)

`blender/scripts/asset_gate.py` builds every gate (`portal_gate(portal_id, my_zone)` for a two-faced land gate:
each face wears the style of the land it looks into; `build(..., style="main")` for the entrance). The land
EARLIER in `park.ORDER` (hub, court, hexwood, circuit, lagoon, revue) owns a shared border and therefore its gate:

| gate | built by | the other land |
|---|---|---|
| main entrance (south wall) | hub | |
| revue_gate, lagoon_gate, hexwood_gate, circuit_gate, court_gate | hub | keeps a clear flat apron 4 m deep, builds no arch of its own there |
| west_postern, east_postern | court | hexwood / circuit: apron only |
| witch_walk | hexwood | revue: apron only |
| smuggler_stair | circuit | lagoon: apron only |

Use `lod=1` for land gates (they cost 8k to 10k triangles each at full detail); the entrance gets full detail.
Register colliders and occluders from what the call returns (`register(g)`), and put the land's name sign in
the returned sign rectangle on your own face.
