# The guest and the mascots: what exists

No dialogue box, no hearts meter, no "E · Meet". She talks by her head, the guest answers with the body,
and at intervals she takes the guest's body away from them (a hold). Shops, stalls, games, rides, map,
journal and photo mode keep their own UI.

## Files

| File | What it is |
|---|---|
| `web/src/core/player.js` | The guest: third person by default (V switches), velocity with acceleration, body turns to travel, over-the-shoulder boom that pulls back for a mascot within about 4 m, `lock/release`, `autopilot`, `boomCamera`, `onLook` |
| `web/src/people/guestBody.js` | The guest's body (guests.glb + guests_anim): walk / idle / run, named poses (`POSES`), emotes, arm IK, `point(name)` |
| `web/src/people/mascotRig.js`, `ik.js` | Her body on top of her clips: both arms by IK, bend, lean, twist, crouch, kneel |
| `web/src/talk/caption.js` | One line at a time by her head, timed by length; nod / shake marks under the first three questions of a session |
| `web/src/talk/gestures.js` | Reads the guest: nod, shake, wave, offer, bow, touch, gaze; `answer(m)` for a line that waits |
| `web/src/talk/heart.js` | `ctx.heart`: warmth, times met, deeds, walked off, per mascot, in the save under `heart`; `tier(id)` 0-3; `sentence(id)` for the journal |
| `web/src/talk/converse.js` | `ctx.talk`: plays `data/dialogue.json` as yes / no beats; she picks the topic |
| `web/src/holds/engine.js` | `ctx.holds`: runs a mode on a mascot; guest attach, her movement, camera, struggle, lines |
| `web/src/holds/director.js` | Who starts a hold and when |
| `web/src/holds/modes/*.js` | The modes (below) |
| `web/src/holds/views.js` | Per-mascot camera offsets for each hold, so hair and skirts do not hide the pair |
| `web/src/holds/props.js` | Cape / coat wrap, the giant hat, a tricorn |
| `web/src/holds/route.js`, `spots.js` | Walking routes; her corner (the DATE nook marks) |
| `web/src/modules/together.js` | Builds all of the above; publishes `ctx.together`, `ctx.heart`, `ctx.holds`, `ctx.talk` |
| `web/data/moments.json` | Her lines for holds and reactions: `{ mascot: { situation: [lines] } }`, linted with `bible/v3/lint_lines.py` |

## The guest's answers

| The guest does | It means |
|---|---|
| Nod: mouse down then up, quickly (or Y) | yes |
| Shake: mouse left, right, left, quickly (or N) | no |
| Step towards her | yes |
| Step back | no |
| Walk away (7 m) | ends it; she says so, and may come after you |
| Stand and look at her | go on |
| Q, F, B | wave, offer a hand, bow |
| Left click within reach | reach out |

Standing within about 3 m of her, or looking at her for a second or two within 6 m, starts a conversation.

## Holds

`ctx.holds.start(kind, id, opts)` resolves to `{ ok, kind, id, ... }`. A mode is `{ kind, warmth, styles,
can?, run(h) }`; `run` is an async script on game time (it stops while the pause sheet is open). Movement
keys are "struggling": she reacts, they never free the guest except where a mode says so.

| Kind | Who | Ends when |
|---|---|---|
| `carry` | all six, four grips | she sets you down in her corner |
| `hug` | all six | her count is up; struggling restarts or extends it for some |
| `smush` | valkyrie, pirate, princess on the bench in their corner; anyone, standing | she gets up |
| `pin` | all (valkyrie, knight, witch have their own) | she has finished talking; valkyrie also waits for you to stop walking |
| `place` | all | she has put you where she wants you |
| `wrap` | knight, witch, pirate | the walk is over; knight lets you out after two steps back |
| `drag` | all | you are at her ride (and on it), her show or her board |
| `block` | roxy, witch, princess | you answer; yes and no each lead to another hold |
| `tug` | any two | one of them has you over the line; she then hugs you |
| `rise` | knight | she has turned once and counted to five |
| `armrest` | roxy | three remarks and a headlock |
| `hat` | witch | about ten seconds; step out and it comes down again |
| `cling` | pirate | she has stopped being scared |
| `preen` | princess | you have looked at her for long enough |
| `inspect` | valkyrie | she has turned you round once |
| `selfie`, `dance` | all | the picture is taken; the dance is over |
| `evening` | all | the scene from `data/dates.json` has played; grants its keepsake and the `date_<id>_<place>` stamp |

The director starts one on her initiative (by `heart.tier`), as a reaction (walked off mid-line, ignored
twice, looked at somebody else, stood on her stage, waved, offered a hand, reached out, her own words
said she would), or because of where you are (her ride, her bench). Roughly one every minute or two near
mascots, never within 22 s of the last (walking off on her mid-line is answered after 4 s), never on a ride, in a game, in photo mode or in front of a show.

## Trying things

`__nk.hold(kind, id, opts)` in the console, or `?hold=kind:id` in the address, puts any hold on any
mascot. `__nk.together.director.next = seconds` moves her next idea.

## One piece of text at a time

`core/ui.js` queues land titles, toasts and spoken lines from shows, rides and the announcer
(`ui.subtitle`), shows them one at a time, and holds them all back while a mascot's caption is up, a
conversation is on or a hold is active; anything that has waited 20 s is dropped. Spoken lines use the
caption style and sit by the speaker's head when the speaker is a mascot. There is no name plate and no
subtitle strip. Receipts inside a shop or game sheet show at once.

## Where a physics body plugs in

All contact is procedural today. A physics-driven body would replace three things and nothing else:

| Seam | Today | What the body would have to drive |
|---|---|---|
| Where the guest is | `h.attach(fn)`, `h.carry(offset, up, front)`, `h.stand(pos, yaw)` in `holds/engine.js` write `tr.pos` / `tr.quat` each frame; `placeGuest` copies them onto `guest.root` and puts `player.position` under the hips | the same call sites, read as targets: `tr` is the pose the guest should be held at; the body reports back hips position so `player.position` still follows |
| What her hands hold | `rig.R.to(point)`, `rig.L.to(point)`, `rig.want.{bend,lean,twist,crouch,kneel}` in `people/mascotRig.js`; grips are named points on the guest from `guest.point(name)` (`GRIPS` in `modes/carry.js`: hips offset, up, front, pose, R, L) | the same grip table as constraints: hand to named guest point, hips at offset in her frame |
| The guest's limbs | `guest.setPose(name)` (`POSES` in `people/guestBody.js`), `guest.arm(side, target)`, `guest.squash` | pose names as limp / braced / seated targets; `squash` goes away |

Release conditions stay in the modes (`run(h)` ends on her timer, her route, an answer, or
`h.struggle`): the body only needs to tell the engine when a grip has actually closed or let go, which
would replace the fixed waits after `rig.R.to(...)`. `h.struggle.level` (movement keys) is the input a
physics guest would turn into forces. Camera, lines and the director do not touch bodies.

## Not used yet
## Not used yet

`animations/mixamo_raw/xbot/` holds about 60 Mixamo clips (carrying, kneeling, sitting, partner dances) that
nothing plays. The holds use the thirteen baked clips plus IK. The wanderer (VRM) talks by caption and
gesture but has no holds: her skeleton is not mapped in `mascotRig.js`. Both are left for the physics body.
