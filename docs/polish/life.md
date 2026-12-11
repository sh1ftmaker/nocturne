# Life (F1 to F3)

Measured with `tools/qa.sh eval tools/qa/life_guests.js` (guest stacking, queues per land, seat facing) and
`tools/qa.sh eval tools/qa/life_emitters.js` (particle volumes against drawn solids). Pictures in /tmp/nk-qa/life.

| id | where | was | done | measured |
|---|---|---|---|---|
| F2 | guests.js `stander` | Queue, chat and audience guests landed on the same spot (colliders pushed them to one point): 30 pairs closer than 0.45 m. | A spot already taken is skipped; up to 8 nearby ones are tried (same level within 25 cm, so nobody steps onto a stage). | pairs 30 -> 1 |
| F2 | guests.js `placeQueues` | 8 stalls drawn at random: hub 2 and revue 0 queuers, hexwood 18. | Stalls taken round the lands in turn. | queuers hub/court/hexwood/circuit/lagoon/revue 2/10/18/5/4/0 -> 5/8/12/7/13/3 |
| F1 | guests.js `placeSitters` | Cafe chairs were set down both ways round; about 14 of 58 sitters faced away from their table. | A sitter at a cafe table turns to the nearest table within 1.6 m. | facing the table 21 ok, 0 bad (of those within reach of a table); picture of a revue chair checked |
| F3 | particles.js | Petals, fireflies and sparkles were clamped to world y 0.09/0.25/0.2: those on terraces (court 25 m, revue 10 m) fell through floors to the ground below. Ambient petals filled a box from world y 0, so on a raised floor there were none. | Per-emitter floor (ground under the mark) goes in the instance data; ambient petals follow the floor under the camera, fade out when a walkable deck or roof is overhead, and take each land's colour. | emitters with floor hits below the volume: 18 before (lines in life_emitters.js output); court terrace picture now shows petals |

## Left
* 14 emitters (steam, smoke, mist, sparkle) have a drawn roof or rock within their rise (hub smoke -32,17.6,4; hub steam -10.6,2.1,81.8; court sparkles -36.9,22.8,-85.7 and -19,22,-88.4; hexwood mist x6 and steam -90.5,11.8,-33; circuit sparkle 75,21,-76 and smoke 97.7,11,-30.6). They need a lower `scale`/`h` or a moved mark in the land script (handoff to the land owners). Some of these may be a chimney cap seen from the origin; I did not look at each.
* Guest count moved from 569 to about 593 because retries now rescue spots that were refused before (sitters vary +-11 at random). Draw calls are unchanged.
* qa.sh needed a Chrome on 9351, which was not running; I started my own with sbg and stopped it afterwards.
