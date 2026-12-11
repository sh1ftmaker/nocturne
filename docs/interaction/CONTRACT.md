# The guest and the mascots: what exists

No dialogue box, no hearts meter, no "E · Meet". She talks by her head, the guest answers with the body,
and at intervals she takes the guest's body away from them (a hold). Shops, stalls, games, the ride boarding
sheet, map, journal and photo mode keep their own sheets; during play nothing else is written on screen
(see "Text on screen" below).

## Controls

| Desktop | Touch | Does |
|---|---|---|
| Mouse | right thumb, drag | look; a quick nod or shake of the view answers yes or no |
| W A S D, Shift | left thumb stick, pushed past 85 % of its ring | walk, run |
| E, or left click with the mouse captured | tap on the right of the screen | the one action (`core/interact.js` `act()`) |
| Esc | ☰ | the pause sheet |

Y and N still nod and shake (not listed; for anyone who cannot make the mouse gesture). Map, journal, photo
mode, first / third person, picture quality, the show times and stepping off a ride are on the pause sheet.

The action, in order:

1. On a ride: the ride's own action (`ctx.rides.action()`: the brass ring, the curtain, skip the room, ...).
2. A mascot looked at (gaze within 9 m), the one holding you, the one talking to you, one within 3 m, or one
   the guest faces (within about 25 degrees, 9 m):
   a gesture chosen by distance: within 1.6 m **touch** (reach out), within 3 m **offer a hand**, further
   **bow** while one of her lines waits for an answer, **wave** otherwise. In a hold it is always **wave**
   (a yes to her question, and it wakes her on the smush bench). A mascot looked at wins over a
   stall behind her; a stall in reach wins over a mascot only standing near, or looked at but further off.
3. A shop, stall, ride, game, show seat, stamp lectern or photo spot within reach: use it. While one is in
   reach a small ring shows at the middle of the view; there is no label.
4. Nothing: reach out (`touch`, which she answers if she is close).

## Files

| File | What it is |
|---|---|
| `web/src/core/player.js` | The guest: third person by default (V switches), velocity with acceleration, body turns to travel, over-the-shoulder boom that pulls back for a mascot within about 4 m, `lock/release`, `autopilot`, `boomCamera`, `onLook` |
| `web/src/people/guestBody.js` | The guest's body (guests.glb + guests_anim): walk / idle / run, named poses (`POSES`), emotes, arm IK, `point(name)` |
| `web/src/people/mascotRig.js`, `ik.js` | Her body on top of her clips: both arms by IK, bend, lean, twist, crouch, kneel |
| `web/src/core/interact.js` | The one action (`act(how)`), and what is in reach |
| `web/src/core/touch.js`, `web/touch.css` | Touch screens: stick, look, tap, ☰ (below) |
| `web/src/talk/caption.js` | One line at a time by her head, timed by length; nod / shake marks under the first three questions of a session |
| `web/src/talk/gestures.js` | Reads the guest: nod, shake (mouse, or Y / N), gaze; wave, offer, bow, touch arrive by `verb()` from the action; `answer(m)` for a line that waits |
| `web/src/talk/heart.js` | `ctx.heart`: warmth, times met, deeds, walked off, per mascot, in the save under `heart`; `tier(id)` 0-3; `sentence(id)` for the journal |
| `web/src/talk/converse.js` | `ctx.talk`: plays `data/dialogue.json` as yes / no beats; she picks the topic |
| `web/src/holds/engine.js` | `ctx.holds`: runs a mode on a mascot; guest attach, her movement, camera, struggle, lines |
| `web/src/holds/director.js` | Who starts a hold and when |
| `web/src/holds/modes/*.js` | The modes (below) |
| `web/src/holds/modes/crew.js` | Holds that take several of a crew at once (below) |
| `web/src/holds/views.js` | Per-mascot camera offsets for each hold, so hair and skirts do not hide the pair |
| `web/src/holds/embrace.js` | Her arms round the guest (hug, rise, cling, an arm round the shoulders): hand and elbow targets in the guest's frame, each hand on its own side; `around()` gives the rig the guest's torso, head and arms to keep her arms out of |
| `web/src/holds/props.js` | Cape / coat wrap, the giant hat, a tricorn |
| `web/src/holds/route.js`, `spots.js` | Walking routes; her corner (the DATE nook marks) |
| `web/src/modules/together.js` | Builds all of the above; publishes `ctx.together`, `ctx.heart`, `ctx.holds`, `ctx.talk` |
| `web/src/people/vrmCast.js` | The VRM mascots, one entry each: file, words, temperament, what she does and how (see Adding a VRM mascot) |
| `web/src/people/vrmLoad.js`, `vrmActor.js` | Reads a .vrm once however many bodies it has, compiles its shaders a mesh a frame; plays the park's clips on it, measures it (`actor.body`), hair springs, blinking, gaze, mouth, fingers |
| `web/src/people/vrmFeel.js` | What her face and head do about the guest: the moods and when each comes |
| `web/src/people/vrmFit.js`, `vrmPlaces.js` | Each hold's numbers worked out from her measurements; where she takes the guest |
| `web/src/people/wanderer.js`, `roam.js` | Her evening: walking the lanes, noticing, coming over, talking |
| `web/src/people/crew.js` | Several bodies of one character: who walks with whom, who comes round the guest, one no for all |
| `web/data/vrm/*.json` | Her words: `moments` (as in `moments.json`), `lines`, `barks`, `greeting` |
| `web/data/moments.json` | Her lines for holds and reactions: `{ mascot: { situation: [lines] } }`, linted with `bible/v3/lint_lines.py` |

## The guest's answers

| The guest does | On a touch screen | It means |
|---|---|---|
| Nod: mouse down then up, quickly (or Y) | right thumb flicks down-up (one stroke or two flicks) | yes |
| Shake: mouse left, right, left, quickly (or N) | right thumb flicks left-right-left | no |
| Step towards her | stick towards her | yes |
| Step back | stick back | no |
| Walk away (7 m) | the same | ends it; she says so, and may come after you |
| Stand and look at her | the same | go on |
| The action, 3 m or more from her with no question waiting, or in any hold | a tap, the same | wave (yes, if a line waits; knight, princess and pirate answer it with a hug; it wakes her on the smush bench) |
| The action, 3 m or more from her, a question waiting | a tap, the same | bow (yes) |
| The action, 1.6 to 3 m from her | a tap, the same | offer a hand (yes; the knight picks you up at tier 1) |
| The action, within 1.6 m | a tap, the same | reach out / touch (yes; every one of them answers it with a hug) |

The action goes through `gestures.verb(name, how)`, which obeys the same quiet rules as the Y / N keys
(nothing during a sheet, a ride, photo mode or a booth game). Every verb that existed before (nod, shake,
wave, offer, bow, touch) is still reachable; wave, offer, bow and touch are now picked by distance rather
than by their own keys.

The VRM mascots take the same answers. After a shake or a step back she starts no hold for 75 seconds; walking away
ends it as it does with the six, and one of them alone may come after you (a crew does not). She stands still while a question is open, so a step back or closer is the guest's and not hers.

A crew takes one no for all of them: whoever it was given to, all give the guest room (about 3 m) and none of them
starts a hold for 75 seconds. A step back from the ring or walking off from it is a no even when nothing was asked.
For a crew only, a shake during a hold is a no as well: they let go as soon as they decently can. Walking hand
in hand, so is pulling back (S twice).

Standing within about 3 m of her, or looking at her for a second or two within 6 m, starts a conversation.

## Holds

`ctx.holds.start(kind, id, opts)` resolves to `{ ok, kind, id, ... }`. A mode is `{ kind, warmth, styles,
can?, run(h) }`; `run` is an async script on game time (it stops while the pause sheet is open). Movement
keys are "struggling": she reacts, they never free the guest except where a mode says so. On a touch screen the
stick presses W A S D while a hold has the guest, so wiggling it is struggling and pulling it back is a step back.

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
| `grouphug` | a crew, two or three of them | the first one's count is up, or a no; the others close in from the sides, the guest's back stays open |
| `groupcarry` | a crew, two to four of them | they set the guest down in a corner, or a no; two carry the guest overhead, the rest run alongside |
| `hands` | a crew, one or two of them | 45 m of their lanes walked, or a no; the guest walks in the middle on their own legs and can look round |
| `evening` | all | the scene from `data/dates.json` has played; grants its keepsake and the `date_<id>_<place>` stamp |

The director starts one on her initiative (by `heart.tier`), as a reaction (walked off mid-line, ignored
twice, looked at somebody else, stood on her stage, waved, offered a hand, reached out, her own words
said she would), or because of where you are (her ride, her bench). Roughly one every minute or two near
mascots, never within 22 s of the last (walking off on her mid-line is answered after 4 s), never on a ride, in a game, in photo mode or in front of a show.

A VRM mascot starts one herself once the guest has kept her company for `eager` seconds, from the list in her entry
(`holds`), and reacts as her entry says (`react`). With others of her crew within 14 m she asks them to join in four times
out of five: a hug becomes `grouphug`, a carry `groupcarry`. While a crew stands round the guest it may start one
40 s after the last hold, whoever's that was, and the six do not walk up.

`h.also(other)` brings another mascot into a hold and returns her rig; `h.crowd(dt)` is run every frame after
`h.tick` for what the others do; `h.no` is set by a crew's no and every long mode a crew uses has to end on it
(the selfie does not: it is over in a few seconds).

## Touch screens

`web/src/core/touch.js` and `web/touch.css`. On for `(pointer: coarse)` or the first `touchstart`; `?touch=1`
forces it on, `?touch=0` off; it marks `<html class="nk-touch">` and nothing changes without that class.

| Touch | What a desktop guest does |
|---|---|
| Left 45 % (50 % in portrait): a stick where the thumb lands; past 85 % of its ring runs | W A S D, Shift |
| Right side: drag | mouse look (`player.look`, the same path, so `gestures.js` reads nods and shakes; tuned for a thumb: strokes of 0.07 rad, reversal 0.02 rad) |
| Right side: tap | E / left click: `interact.act('tap')`, and a `click` on the canvas (the manor's doors) |
| ☰ (also on a ride and in a hold, not while led by the hand) | Esc |
| Stick while a hold, ride or photo mode has the guest | W A S D as synthetic key events (struggle; photo camera) |

Nothing else is on a touch screen: no action button, no ✋, no Yes / No.

Photo mode on touch: the left of the screen is the stick, the right looks, and the bar has Zoom, Up, Down,
Tilt. The map's first tap names a place and the second goes there. Booth games already take pointer events;
each has a `howtoTouch` line. Touch starts on the Low preset and never renders above 1.5 device pixels per CSS
pixel; full screen is requested on the first tap where the browser allows it (not iOS; `?fs=0` keeps the
bars). The stick and the look follow `touchstart`/`touchmove`/`touchend` per identifier, so both thumbs work
at once.

## Trying things

`__nk.hold(kind, id, opts)` in the console, or `?hold=kind:id` in the address, puts any hold on any
mascot. For a VRM mascot it waits until she has loaded; a crew's bodies are `<id>_1`, `<id>_2` (`?hold=grouphug:plush_1`).
`?cast=plush` fetches a crew at once instead of when the guest comes near its land. `?physics=0` turns the bodies off.
`__nk.together.director.next = seconds` moves her next idea.

## Text on screen

During play the only text is the control list at the start (once per browser session, about nine
seconds: five lines on a desktop, three on a touch screen, `KEYS` in `core/ui.js` and `TOUCH_KEYS` in
`core/touch.js`) and the mascots' own words (`talk/caption.js`: her lines, barks, hold lines, Revna's
muster, the wanderer). There are no land titles, toasts, announcer or show lines, ride titles or ride HUD,
stamp seals, quest rows or prompt labels. `ui.subtitle()` is a no-op kept for callers; `ui.toast()` prints
only inside an open sheet (a shop's or a game's receipt).

What is worth keeping goes to `ui.log(text)` and shows on the pause sheet under Recent: stamps, finished
quests, keepsakes from shows, stepping off a ride early, the finale. The pause sheet also has
Tonight (every show, "On now" or "in m:ss", and where, from `ctx.shows.tonight()`, updated each second) and
Progress (stamps out of the passport total, Glimmers).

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

`animations/mixamo_raw/xbot/` holds about 60 Mixamo clips (carrying, kneeling, sitting, partner dances) that
nothing plays. The holds use the thirteen baked clips plus IK. They are left for the physics body.

## Adding a VRM mascot

After adding or replacing a file in `web/assets/vrm/`, run `python3 tools/phone_vrm.py <name>`: it writes the
reduced copy that phones load (`web/assets/vrm/phone/`, see `web/src/core/phone.js`).

1. Put the file in `web/assets/vrm/`. The four there are VRM 1.0 (a 0.x file is turned
   round at load, but none has been tried), 54,000 to 84,000 triangles; the crew's is the lightest.
   Check that its licence allows redistribution: the file is public once it is pushed. Do not edit its licence fields.
2. Write her words in `web/data/vrm/<id>.json`, with the situations of the holds she has. Any that is missing is simply
   wordless. Without the file she says nothing at all.
3. Add an entry to `VRM_CAST` in `web/src/people/vrmCast.js`: `vrm({ id, name, age, model, words })`. The age must be 21 or
   over. Everything else has a default; `temper`, `hug`, `grip`, `holds` and `react` are what make her different. No sizes:
   she is scaled to park height and measured when she loads, and the grips follow from that.
4. Two files that are the same character share a `persona`: one memory, one set of lines.
5. For a crew, add `count` and `land`. The file is read once and the bodies share it.
6. Look at every hold in her list from two sides (`?hold=<kind>:<id>`), and take out of the list what does not fit her.
   Long hair is the usual trouble: a hold seen from behind her shows nothing else.
7. Try a shake, a step back and walking off while she asks, and wait a minute: she should leave it at that.
