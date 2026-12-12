# Park polish checklist

Started 2026-12-11. Every item is closed by a reviewer who did not write the fix, not by its author. Numbers come from
`tools/qa.sh` (see the top of `tools/qa.mjs`). One file per area, `docs/polish/<area>.md`, holds what was found, fixed and left.

## Where it stands (paused 2026-12-11)

Every area had at least one round of fixes, and most one or two hostile reviews. Passed review: sound, attractions, speed. Measured over the six
lands together after the merge, against the baseline below (same commands, `zfight --step 10`):

| land | z-fighting weight | walk-through (cells) | sunk (places) | traps |
|---|---|---|---|---|
| hub | 92163 > 16461 | 844 > 317 | 49 > 31 | 1 > 0 |
| court | 42532 > 2300 | 741 > 348 | 82 > 34 | 0 |
| hexwood | 52487 > 5324 | 1012 > 897 | 170 > 134 | 4 > 0 |
| circuit | 54614 > 10585 | 857 > 564 | 77 > 59 | 0 |
| lagoon | 83953 > 8311 | 279 > 205 | 42 > 14 | 0 |
| revue | 138788 > 10530 | 1759 > 1345 | 114 > 87 | 8 > 0 |

Merged without a review: navigation (all of it), the last rounds of court, hexwood, life and shared geometry (relief), the second
pass of revue, and round 2 of light-air (its night floor was too strong and flat: turned down by hand when merging). To do:
A11 to A14 (look and ambience) in every land, invisible walls (A5 hardly moved), walk-through and lanes in hexwood and revue,
D1 walls drawn without a collider, views while held. No box below is ticked: none has been closed by a reviewer in all lands.

## Baseline (places, before any polish)

| check | hub | court | hexwood | circuit | lagoon | revue |
|---|---|---|---|---|---|---|
| z-fighting places | 279 | 163 | 243 | 318 | 192 | 259 |
| z-fighting weight | 92163 | 42532 | 52487 | 54614 | 83953 | 138788 |
| trap | 1 | 0 | 4 | 0 | 0 | 8 |
| walk-through | 67 | 58 | 97 | 92 | 35 | 176 |
| invisible-wall | 83 | 37 | 102 | 112 | 66 | 36 |
| no-visible-floor | 0 | 0 | 6 | 8 | 3 | 0 |
| sunk | 49 | 82 | 170 | 77 | 42 | 114 |
| floating | 0 | 9 | 0 | 4 | 1 | 8 |
| head-hits | 35 | 31 | 62 | 47 | 18 | 72 |
| low-for-mascots | 24 | 18 | 48 | 22 | 18 | 26 |
| lane-blocked | 3 | 10 | 30 | 19 | 24 | 25 |
| lane-through-object | 5 | 5 | 52 | 17 | 27 | 30 |
| lane-height | 0 | 0 | 10 | 5 | 1 | 8 |
| lane-no-floor | 0 | 0 | 2 | 0 | 0 | 0 |

## A. Every land (hub, court, hexwood, circuit, lagoon, revue: one owner each)

Z-fighting
- [ ] A1 No two surfaces in one plane: paving on paving, trim on walls, soffits, stair treads, gates on walls. Target: weight down 95 %, and nothing that can be seen from a main street.
- [ ] A2 Signs, posters, carpets, inlays and decals stand 1.5 cm or more proud of what they lie on.

Walkability
- [ ] A3 No traps: every place one can get into has a way out.
- [ ] A4 Nothing solid can be walked through (walls, pillars, counters, stairs' flanks, rock, rails).
- [ ] A5 No invisible walls on open floor; where a way is closed, something to be seen closes it.
- [ ] A6 Feet stand on the floor that is drawn (3 cm on streets, 8 cm on stairs), never in it or over it.
- [ ] A7 Headroom 2.0 m everywhere one can walk, 3.2 m on lanes and in places the mascots use.
- [ ] A8 Stairs, ramps, kerbs and thresholds are climbed without snagging, up and down, at a run.

Navigation data
- [ ] A9 Guest lanes: on the floor, 0.5 m clear on both sides, round furniture and not through it, joined to each other and to every gate.
- [ ] A10 Every ride, shop, stall, game, show, photo and date mark can be reached and has room to stand.

Look and ambience
- [ ] A11 No pitch-dark dead corner, and no blank wall or bare box, where a guest can stand or look from a main street.
- [ ] A12 Lamps look like lamps (no plain white boxes), windows sit in their walls, nothing floats, pokes through or ends in the air.
- [ ] A13 No gap through which the sky or the underside of the land is seen.
- [ ] A14 The land's own colour of light, particles and sound are felt at its gate, its centre and its far end.

## B. Shared geometry and depth (`shared-geometry`)
- [ ] B1 Depth precision: near plane and depth format give no shimmer at 100 m that a 2 cm gap should survive.
- [ ] B2 Gates, kit props, rocks and houses do not fight with themselves or with the walls they join.
- [ ] B3 Change of detail (full, reduced, far, shell): no double drawing that flickers, no popping, no holes.
- [ ] B4 The stone relief does not turn to grain when the camera is near a wall.
- [ ] B5 Water meets quays, steps and boats without flicker.

## C. Navigation (`navigation`)
- [ ] C1 Guests do not walk through each other, the player, mascots or furniture, and do not stand inside one another.
- [ ] C2 Roaming mascots and the crew never get stuck, jitter, walk on the spot or cut corners through walls; they recover if they do.
- [ ] C3 Carries, drags and hand-in-hand walks find a way from anywhere to anywhere, at mascot width, and set the guest down on free floor.
- [ ] C4 Gates and stairs do not jam when groups meet.

## D. Player and camera (`player-camera`)
- [ ] D1 The camera does not go into walls, awnings, lamp posts, hair or the ground, walking or held.
- [ ] D2 Sliding along walls and round posts is smooth; no jitter in corners, no bounce on stairs.
- [ ] D3 The player can never fall out of the park or get stuck; if it happens anyway, they are put back.

## E. Sound (`sound`)
- [ ] E1 Each land has its own bed of sound, with a smooth change at its border.
- [ ] E2 Water, rides, fires, crowds and stages are heard where they are and fade with distance.
- [ ] E3 No clicks, sudden jumps, or loops one notices; voices stay clear over music.

## F. Life (`life`)
- [ ] F1 Guests do things that fit where they are: queue, sit, look, dance at the stage, watch the show.
- [ ] F2 Crowds are varied and evenly spread; no empty main street, no clump; chairs and benches are used properly.
- [ ] F3 Petals, fireflies, mist, sparks, steam and birds suit each land and do not pass through roofs.

## G. Light and air (`light-air`)
- [ ] G1 No blown-out or black patches on main routes; faces can be read at 3 m.
- [ ] G2 Lamps light the ground beneath them; glow and light agree; no light leaks through walls.
- [ ] G3 Fog and beams do not wash a street out or end in a hard edge; the sky has no seam.

## H. Rides, shops, games, shows (`attractions`)
- [ ] H1 Boarding, riding and leaving every ride puts nobody in a wall or over a drop.
- [ ] H2 Cars, horses and gondolas do not pass through scenery, floors or people.
- [ ] H3 Stalls, counters, stages and date nooks are dressed, and nothing intersects them.

## I. The whole park (`speed`, then the final review)
- [ ] I1 No view over 1.5 M triangles; no new stall; phone memory no higher than after PR #21 (526 MB at the entrance, 820 MB after a tour).
- [ ] I2 A start-to-finish walk through all six lands by a hostile reviewer finds nothing above minor.
