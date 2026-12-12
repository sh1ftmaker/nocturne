# light-air (G1 to G3)

Measured with `tools/qa.sh tour --land <l> --n 16` (same 16 eye-level views per land before and after) and
`tools/polish/hist.sh` (share of pixels under 10 % luma = "near black", over 95 % = "near white", mean luma).
The shared QA chrome on 9351 was down during the final run; a chromium of my own on 9381 was used (`NK_QA_CDP`).

| land | near black before -> after | views over 30 % black | near white |
|---|---|---|---|
| hub | 8.6 -> 7.6 | 0 -> 0 | 0.30 -> 0.31 |
| court | 5.2 -> 2.9 | 0 -> 0 | 0.13 -> 0.14 |
| hexwood | 29.2 -> 23.0 | 7 -> 6 | 0.13 -> 0.14 |
| circuit | 39.9 -> 38.2 | 10 -> 9 | 0.06 -> 0.06 |
| lagoon | 21.1 -> 16.1 | 3 -> 2 | 0.61 -> 0.61 |
| revue | 7.1 -> 5.5 | 0 -> 0 | 0.30 -> 0.30 |

Blown-out whites are not a problem anywhere (under 1 % of pixels in every land); the work was on the dark side.

## G1 black patches
* `web/src/core/lighting.js`: a "night floor" in every lit material, a small radiance in the colour of the place laid
  on whatever the albedo (near-black brick and tar have none to light), a little less under roofs and on down-facing
  faces. Hexwood alleys, Lagoon rock and the Circuit's walls now show their texture; lit areas and the violet mood
  look the same in the pictures (tours in /tmp/nk-qa/light-air/before and /after).
* Not fixed: Circuit tour views 01 (67,6,-36), 04 (74,12,-96) and 10 (95,6,-3) still read black or flat violet. The
  camera there stands 0.04 to 0.3 m from a face; a ray from the 01 position hits only `shell_circuit` (far.js's
  `far_land` material, which is not lit by this hook). Looks like a walkable cell inside a slot between blocks and
  the shell showing through. Needs a look by whoever owns far.js / the Circuit blocks (handoff).

## G3 fog
* `web/src/light/volumes.js`: a fog volume now hides at most a third of what is behind it (soft cap on alpha),
  where it used to saturate. The yard haze under the coaster (density 0.09, 14 m deep) is the case it is for.
  Seen in /tmp/nk-qa/light-air/f1.jpg: the steel and lamps behind stay readable. Not changed: the land scripts' densities.
* Sky: eight views up at 25 degrees round the hub, no seam seen (/tmp/nk-qa/light-air/sky.jpg).

## G2 lamps
Not worked on beyond looking at the tours: lamps in the six lands light the paving beneath them in the pictures. No
measurement was made, so G2 stays open.
