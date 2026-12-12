# Player and camera (D1 to D3)

Files: `web/src/core/player.js` (changed), `web/src/holds/views.js` (not changed, see D1 held views).
Scripts (new): `tools/qa/player_walk.js` + `tools/qa/pw.sh` (walks with real key events, measures camera and feet),
`tools/qa/player_lost.js` (D3), `tools/qa/hold_views.js`, `tools/qa/hold_search.js` (held views).
Run: `tools/qa/pw.sh all 70 150` (n walks, frames; 4th arg `true` = running, 5th `true` = first person), then read the JSON.
Walks start on random cells of `world.reach()` in a fixed order, so two builds see the same walks. `OVER=<dir with an old
src/core/player.js> tools/qa/pw.sh ...` measures an old build. Field of view, speed and mouse look are untouched.

## What was measured (70 walks of 150 frames walking, 50 running, all lands, third person; B = before, N = after)

| measure (places / frames) | B walk | N walk | B run | N run |
|---|---|---|---|---|
| jerk: camera moves >3x the body in one frame (the boom snaps in) | 15 / 83 | 10 / 59 | 13 / 60 | 3 / 5 |
| bounce: camera height 2nd difference > 2.5 cm | 6 / 26 | 5 / 18 | 5 / 19 | 4 / 12 |
| close: camera within 12 cm of a surface | 15 / 340 | 17 / 253 | 14 / 230 | 12 / 224 |
| behind: head-to-camera ray through a surface | 16 / 848 | 19 / 901 | 16 / 637 | 17 / 646 |
| back (player moves against its own motion) | 1 | 2 | 1 | 1 |

First person, 30 walks: no jerk, bounce or behind; 5 places where a wall is within 12 cm of the eye (body radius 0.4 m,
near plane 0.1 m: this is the wall itself, nothing to fix in the player).
Per-frame cost of the boom search: 1.3 us a call after, 0.6 us before (2000 calls, `boomReach`, ~nothing).

## D1 camera in geometry
Found: (1) the boom probe asked `world.blocked()` at the camera's height, but that call reads a point as somebody's feet
(it looks 0.35 to 1.6 m above it), so a low collider under the lens counted and an awning above the lens counted, while a
thin one at lens height could be missed; (2) it sampled every 0.3 m, so the reach jumped by 0.3 m while sliding a wall;
(3) when a wall or post was on the shoulder side the whole boom shrank to 0.35 m (the 1.1 m jumps in the jerk rows, seen
in the picture at circuit 70.9,-15.7 yaw 3.44: the camera collapsed onto the head beside a bollard and the shop front).
Done: the lens is asked twice, from below and from above, and only a collider reaching both bands counts; reach is found by
a 0.2 m scan then 5 halvings (exact to 2 cm), with 0.45 m kept from the wall; when the shoulder side is shut the boom moves to
the other shoulder or over the head (eased, 12 per s) instead of shrinking. Picture after: camera stays 3 m out in the street;
before: on the head. Floor clamp is eased (see D2) with a 0.2 m hard minimum.
Left: 20 of the 26 "behind" places have no collider where the ray hits (a wall that is drawn but not solid, e.g. hub
`ashlar_hub__s90_w15` at -32.8,8,-35.4 and 24.8,0.7,71.3; both pictures looked at): the guest walks through them too and
the camera follows. Handoff to navigation (walk-through list). "close" rows are also against drawn-but-not-solid geometry
or soil/marble drawn above the walk surface.
Held views: `views.js` was not changed. With `tools/qa/hold_views.js` only `hug` can be started this way (other kinds
gave 0 frames in 14 s, not investigated). Hug, both faces in 90 % of the picture and unblocked: knight, witch, princess,
valkyrie 100 % before and after; the old boom put the camera 0.5 m from the guest for the pirate at the lagoon dock
(both faces 3 to 4 %, lens inside geometry 100 %), after the player change the same spot gave 100 % with all tried
yaw/back/up. A pirate hug at lagoon -5 m (86.9,-5,68.9) was still seen with both faces 0 % and the camera blocked by drawn
geometry without collider (one run, not reproduced in the next three); erza, erza_sculpted, darkness gave 36 to 65 % in some
runs and 100 % in others (mascots roam, the spot differs every run), so no view number was tuned: I could not tie the
failures to yaw/back/up. The hold camera needs a real ray against drawn geometry; handoff.

## D2 sliding and stairs
Found: reach jumped in 0.3 m steps; floor clamp under the camera (`ground + 0.3`) was hard, so stair treads ticked
through the view; the shoulder collapse above produced 0.8 to 1.1 m camera jumps within five frames.
Done: continuous reach; the lift over the ground is eased (up 18 per s, down 6 per s); the boom moves inwards at 16 per s
instead of 20. Result in the table (jerk and bounce down; running: jerk 60 to 5 frames). No change to speed or look.
Not changed: pushing straight into a wall for a second shows as "snag" (5 places); it is a wall, not a snag.

## D3 never lost
Found: nothing put the guest back if they stood where there is no floor, inside a solid, outside the world or boxed in.
Done: `watch()` in `player.js`. The guest is sampled once a second where they stand freely (floor and not inside a
collider); after 0.6 s without floor or inside something, non-finite or below -40 m, or 2.5 s of asking to move in a spot
where all eight 0.3 m steps fail, they are put back at the place from about 3 s earlier (or the spawn), with speed and
boom reset and one `console.info`. Not active while a ride or a hold has the guest.
Measured with `tools/qa/player_lost.js`: no floor (water hole at -82,-19), inside a solid, y=-300, NaN, and a 0.9 m box
around the guest with W held: each put back once, to a floor, not inside a solid. No put-back in the 120 walks above
(info line counted by the walk test would show; none in the smoke run either: console clean).

## Checks
`tools/qa.sh smoke`: 27447 cells, no unreachable marks, console clean (after the change).
Handoffs: navigation (walls drawn but not solid, list above); shared-geometry or speed (a cheap ray against drawn geometry for
the hold camera swing); attractions/holds (pirate hug at the lagoon dock; hold kinds other than `hug` not startable from
`__nk.hold` in 14 s).
