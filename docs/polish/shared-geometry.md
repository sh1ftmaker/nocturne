# Shared geometry and depth (B1 to B5)

Measured with `tools/qa.sh zfight --land <land> --step 10` (same views as the baseline, 106/90/148/138/85/115 places), all six
lands rebuilt (`build_<land>.py`, `kit.glb` not touched) after the changes. Total weight and places, before -> after:

| land | places | weight |
|---|---|---|
| hub | 279 -> 217 | 92163 -> 42343 |
| court | 163 -> 161 | 42532 -> 39129 |
| hexwood | 243 -> 203 | 52487 -> 51744 |
| circuit | 318 -> 299 | 54614 -> 39194 |
| lagoon | 192 -> 177 | 83953 -> 59062 |
| revue | 259 -> 236 | 138788 -> 121274 |

Nothing got worse. Most of what is left is gap 0 mm between two surfaces of a land's own script (paving on paving, trim on
walls): that is the land owners' A1, not a depth problem. `tools/qa.sh smoke`: console clean, unreachable [].

## Done
* B1 `web/src/core/engine.js`: near plane 0.1 -> 0.2 m. 24-bit depth steps at z are z^2/(near 2^24): 6 mm -> 3 mm at 100 m,
  24 -> 12 mm at 200 m. The body stays 0.4 m from walls (player.js), so the eye never needs less; rides.js still lowers it to
  0.08 for the ride camera. post.js, water and light/volumes read `camera.near` each frame, so no format change. A reversed or
  float depth buffer would have needed all three rebuilt; not done. NOTE for player-camera: the third-person boom must keep 0.2 m clear.
* B2 `blender/scripts/asset_gate.py`: every gate is 4 cm deeper than its `depth` (2 cm proud each side). The hub's rim wall
  ends inside the gate with its inner face in the gate's face plane: `gate_stone` against `ashlar_hub__s90_w15` was the worst
  pair of the baseline (weight 38791 over 18 places; at the gate towers a red flicker strip in `qa.sh flicker`). Gone after (picture
  /tmp/nk-qa/shared-geometry/s5/shot_0.jpg); the main gate and the other lands' gates have the same change.
* B3 `web/src/core/lod.js`: the farther representation of a cross-fade (mid house, far land, shell) is scaled 0.3 % (house) /
  0.15 % (far, shell) about the camera in the vertex shader: same picture, a few cm deeper, so where both are drawn in the
  margin (a pixel is drawn by both on purpose, "twice rather than not at all") the nearer one wins instead of a lottery.
  (polygonOffset is in depth units and means 1 mm at 30 m but 1 m at 1 km, so not used.)
* B4 `web/src/materials/shader.js`: the painted tile's height was bump-mapped from an 8-bit texture magnified by the sampler:
  within a metre of a wall each level step became a speck. The tile relief now fades out where one level over the pixel footprint
  is a slope above 0.15 (full below 0.03). Before/after: /tmp/nk-qa/shared-geometry/f3 (296688 flickering pixels at 0.25 m
  from a hub wall) and s3 vs s4 pictures: smooth stone instead of speckle on the wall facing the camera.
* B5 `web/src/water/sheet.js`: the sheet gets polygonOffset (1, 4) so a quay or boardwalk at exactly water level wins the tie.
  Baseline pair water_sheet vs boardwalk_lagoon (hub, 13x seen) is gone in hub; lagoon list has one water place left.

## Left
* `ltmid_house_*` against itself (hub, weight 7960 at baseline, still the largest of the buildings): the reduced model has
  coplanar plaster in the GLB itself. Needs `lt_lod.py` on sources that are not here; not rebuilt.
* lagoon `water_sheet_22` against `static_water002` (82.5,-6,65.6): a baked water mesh that `water/index.js retire()` did not
  take out; the sheet is under it. Not chased.
* "grainy by themselves" stays about as before in the list (ashlar_hub__s90_w15 55690): it is a tool count of one-surface
  pixels that change with the near plane at 3.7 %, mostly joint edges, and it is not what the 0.25 m picture showed. Remaining
  speckle at grazing angles on far walls was not touched.
* Kit props fighting themselves in circuit (prop_bench, prop_bush_flower, prop_lamp glow/solid, weight about 450 each) not
  fixed; kit.glb would have to be rebuilt (`build_kit.py`), and nothing here needed it.
* The shared QA chrome on :9351 died during the work; the numbers above were taken with an own chrome (NK_QA_CDP).
