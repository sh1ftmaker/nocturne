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
| `web/src/talk/gestures.js` | Reads the guest: nod, shake (mouse, or Y / N), gaze; a tap arrives by `verb()` from the action; `answer(m)` for a line that waits |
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
| `web/src/talk/voices.js`, `mouths.js` | The recordings and what her mouth does in each (`assets/audio/mouth/`). `actor.lips(line)` goes by the clock of the sound; `actor.speak(text, seconds)` is the guess from the letters, for lines without a recording. After new recordings: `python voice/lipsync.py` (voice/RUN.md, step 7) |
| `web/src/people/vrmFeel.js` | What her face and head do about the guest: the moods and when each comes |
| `web/src/people/vrmFit.js`, `vrmPlaces.js` | Each hold's numbers worked out from her measurements; where she takes the guest |
| `web/src/people/wanderer.js`, `roam.js` | Her evening: walking the lanes, noticing, coming over, talking |
| `web/src/people/crew.js` | Several bodies of one character: who walks with whom, who comes round the guest, one no for all |
| `web/data/vrm/*.json` | Her words: `moments` (as in `moments.json`), `lines`, `barks`, `greeting` |
| `web/data/moments.json` | Her lines for holds and reactions: `{ mascot: { situation: [lines] } }`, linted with `bible/v3/lint_lines.py` |

## The guest's answers

Three things can be said to a mascot, and they mean the same everywhere (`talk/gestures.js`):

| The guest does | On a touch screen | Verb | It means |
|---|---|---|---|
| Click, or E | a tap | `tap` | positive: yes to a question; otherwise hello, and she comes over or starts talking. It never starts a hold |
| Nod: mouse down then up, quickly (or Y) | right thumb flicks down-up | `nod` | enthusiastic: yes to a question, and an invitation to be held (below) |
| Shake: mouse left, right, left, quickly (or N) | right thumb flicks left-right-left | `shake` | negative: no to a question, ends a hold or a conversation, and keeps her hands off for 75 s |

Not answering is possible too: standing there looking at her is "go on", looking away is being ignored, walking off (7 m)
ends it, and she may come after you. Steps towards or away from her are no answers.

`bus 'guest:verb' { verb, how, id }`: `id` is whom it was for (`gestures.target()`: who holds the guest or waits for an
answer, else the one looked at, the one talking, the nearest). Only she reacts. `answer(m)` resolves to yes (tap), love (nod),
no (shake), leave, goon or ignored; a tap or shake given while she is still speaking is kept for her question.
Nothing is read during a sheet, a ride, photo mode or a booth game.

The VRM mascots take the same answers. After a shake she starts no hold for 75 seconds; walking away
ends it as it does with the six, and one of them alone may come after you (a crew does not).

A crew takes one no for all of them: whoever it was given to, all give the guest room (about 3 m) and none of them
starts a hold for 75 seconds. A step back from the ring or walking off from it is a no even when nothing was asked.
Walking hand in hand with them, pulling back (S twice) is a no as well.

**A nod at a mascot is an invitation** (`holds/director.js` `invitation`): the one talking to the guest, or the one they
face within 9 m, does the next thing in her order (below). It
needs no warmth and no waiting. Nodding to a question of hers is a yes first; she then does the same, if the last hold was
over 6 s ago, and carries on talking. An evening out or a thing she has offered to do stays just that.

**A shake of the head ends any hold** (`h.no`): she says `let_go`, puts the guest on their feet, and starts nothing for 75
seconds unless asked (a nod or a tap). Modes marked `lets` (hug, carry, drag, hands and the crew's) watch
`h.no` and end their own way; the others are cut short and end in the engine's `letGo()`. Modes marked `asks` (block,
evening), and any open question, take the shake as an answer. In a hold a slower, sloppier shake will do.

Standing within about 3 m of her, or looking at her for a second or two within 6 m, starts a conversation.

## Holds

`ctx.holds.start(kind, id, opts)` resolves to `{ ok, kind, id, ... }`. A mode is `{ kind, warmth, styles,
can?, run(h) }`; `run` is an async script on game time (it stops while the pause sheet is open). Movement
keys are "struggling": she reacts, they never free the guest except where a mode says so; a shake of the head does. On a touch screen the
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
| `tug` | any two, with up to two more behind each | one of them has you over the line; she then hugs you (a crew all together) |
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

**The order of the big ones** (`ORDER`, `ORDERS` in `holds/director.js`): a hug, a walk by the hand, a dance, then a carry, round and round,
always the hug first and the hand second; after that some carry before they dance. It moves on whenever one starts, whoever asked. Until she has hugged
the guest that night, anything else she would do (a reaction, her ride, her bench) becomes the hug. She does not pick the guest up
(`carry`, `groupcarry`, `place`) before they have walked by her hand since the last carry; a reaction or a block that would have becomes the
hand. Exceptions: her own words in a conversation, an evening out, a tug of war and The Hunt; being put off her stage, once hugged. Three times in ten she does one of her other things in between.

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

## Tug of War

`holds/modes/tug.js`. A random event, from 90 s into a visit and at most once in 240 s (`TUG_GAP`, `TUG_ODDS` in `holds/director.js`): two different mascots within
8 m of the guest, or one who sees somebody else with them and comes over to claim them (`claim` in `people/minds.js`, up to 24 m; rivals four times as
readily). Anybody free within 12 m takes a side, a crew its own; up to nine guests gather. The guest leans with the movement keys, a shake ends it.
`tug:end { won, lost }` on the bus; the loser treats the winner as a rival for the rest of the night.
To try it: `__nk.hold('tug', 'roxy', { other: 'princess' })`.

## The crew's games

`people/crewGames.js`: Hide and Seek, and Seven-Step. Random events for the seven of the Circuit, first after 45 to 100 s in their land and then every
210 to 360 s, in turn; one of them has to be within 15 m and nobody may have said no. Their state is `game` and they have no physical body meanwhile.
Seven-Step needs a floor of about 6 by 6 m within 34 m (looked for once, `games.floors`); your part in it is the hold `sevenstep`.
A shake ends either. To try them: `?game=hide`, `?game=steps` (in the Circuit), `__nk.mascots.games.start('hide')`.

## Mimi is sly

`people/sly.js`: every 45 to 110 s near the Sisterhood one of them creeps up on you while you look the other way. Look at her and she stands still and
plays innocent (moment `caught`); keep looking for 6 s and she comes over openly. If she reaches you she does the next thing in her order. Tap or nod:
an invitation; shake: they all leave you be. To try it: `?sly`, `__nk.mascots.sly.start()`.

## What a mascot is up to

`web/src/people/minds.js`. No mascot has a post any more. Each starts the night in her own land (her `MASCOT` mark, or a roamer's beat) and always has
a wish, picked by her own weights (`WISHES`): `seek` (looks for the guest, asks people, comes over when she sees them), `trouble`
(three lots of guests in a row, `TROUBLE` says how), `mingle`, `patrol`, `wander`, `call` (visits another mascot; `RIVALS` compete). After two to four
of them she moves to another land; the crew stays in its own.

- A wish is a generator, stepped while her state is `'errand'`. Her brain (`mascots.js think`, `wanderer.js`) still decides how she takes the guest; afterwards she carries on.
- `m.home` is where she last was, not a place in the park. A carry or a drag goes to her own corner or ride within 70 m, else to one near by.
- Scenes for this in `people/pastimes.js`: `ask` (a guest points the way) and `steal` (carries a guest off a dozen metres).
- `__nk.mascots.minds.tell()` lists what everybody is doing; `.wish('pirate', 'trouble')` gives one an idea.

## Mascots and the other guests

`people/pastimes.js`: a mascot who has been idle for a while picks a scene with guests of the crowd near her (dance, chat,
photo, hug, swing, tag, boo, hex, stage, conga), by her own `TASTE`, anywhere within 120 m of the player. Her state is `play`
and her brain rests; a hold, a talk, a show or the player walking up to her ends it. A guest in a scene has `g.task`
(`modules/guests.js` atTask) and goes back to their lane or place with `ctx.guests.letGo(g)`. To try one from the console:
`__nk.mascots.pastimes.begin(__nk.mascots.get('knight'), 'swing')`.

## The Hunt

`web/src/people/hunt.js`. Each night (a clock cycle) has a one in seven chance (`ODDS`), at a random time between 8:30 PM and
1:50 AM. It waits until the guest is free (no hold, ride, game, sheet or photo). Nobody announces it: three bells, the light
goes down (`ctx.post.dim`), a horn, the song `hunt`. All mascots get the state `'hunt'` except the guest's companion and anybody in a hold.

- Each knows only what she saw, heard (running) or was told by another within 15 m. Standing still with three guests close by hides you.
- Four at a time run (slower than the guest, and they tire); the rest walk. Caught within 1.15 m: one of her holds, which ends the hunt. Any `hold:start` ends it. Free after 75 s: 150 Glimmers and a lantern.
- Bus: `hunt:start`, `hunt:end { how: 'caught' | 'free', by }`.
- To try it: `?hunt` in the address (20 s after the park is ready), or `__nk.mascots.hunt.start()`.

## No timed shows

`SHOW_TIMES` in `web/src/core/clock.js` is empty since 2026-12-12. A show that is put back there returns everywhere by itself: stage, seats,
audience, pause sheet, journal page and passport. The quest "Three Shows" was taken out of `park.json` and `play/data.js`.

## Text on screen

During play the only text is the park's time (top left), the control list at the start (once per browser session, about nine
seconds: five lines on a desktop, three on a touch screen, `KEYS` in `core/ui.js` and `TOUCH_KEYS` in
`core/touch.js`) and the mascots' own words (`talk/caption.js`: her lines, barks, hold lines, Revna's
muster, the wanderer). There are no land titles, toasts, show lines, ride titles or ride HUD,
stamp seals, quest rows or prompt labels. `ui.subtitle()` is a no-op kept for callers; `ui.toast()` prints
only inside an open sheet (a shop's or a game's receipt).

What is worth keeping goes to `ui.log(text)` and shows on the pause sheet under Recent: stamps, finished
quests, keepsakes from shows, stepping off a ride early, the finale. The pause sheet also has
Tonight (every show, "On now" or its time on the park clock, and where, from `ctx.shows.tonight()`, updated each second) and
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

The short way, for somebody who already has an entry (Morwenna, Sunniva, Jezza, Juno, Wren, Ottoline):

    python3 tools/add_vrm.py check <file.vrm>        # what is in it and what would stop her
    python3 tools/add_vrm.py add <id> <file.vrm> [light.vrm]   # copies it in, makes the phone copy, sets her height, opens her entry
    tools/qa.sh cast <id>                            # pictures all round and in every hold she has (a post: cast witch)

`add` is also how a newer version of a file comes in. `?cast=<id>` shows one whose entry still says `ready: false`.

| Drawing | Entry | Who | In the park |
|---|---|---|---|
| knight | `sunniva` | Dame Marigold, 26. Rescues people who are in no danger, keeps count | roams near the steps at the Court |
| demon | `jezza` | Jezza Malvane, 29. Bets on everything, goes quiet when someone is kind | roams |
| cowgirl | `juno` | Juno Ransom, 31. Few words, all meant. A compliment ruins her | roams |
| ranger | `wren` | Wren Calloway, 28. Passing through since March. Tall tales, naps | roams |
| queen | `ottoline` | Ottoline Roux, 33. Queen of the park. There was no vote | roams |

A new character:

1. Check that her maker allows the file to be public: it is, once it is pushed. Do not edit its licence fields. Where the file
   was made: `docs/VRM_MODEL_WORKFLOW.md`, if it is here yet. VRM 1.0; the ones here have 50,000 to 84,000 triangles.
2. Write her words in `web/data/vrm/<persona>.json`: `moments` for the holds she has, and `lines`, `barks`, `greeting`. What is
   missing is simply not said. `python3 tools/add_vrm.py words <persona>` reads them against `bible/v3/STYLE.md`.
3. Add an entry to `web/src/people/vrmCast.js`: `vrm({ id, name, age, model, words })`, 21 or over, with `ready: false` until her
   file is there. `temper`, `hug`, `grip`, `holds` and `react` are what make her different. No sizes: she is scaled to park
   height and measured when she loads, and the grips follow from that.
4. Two files that are the same character share a `persona`: one memory, one set of lines. A crew has `count` and `land`.
5. `tools/qa.sh cast <id>`, and take out of `holds` what does not fit her. Hair or a hat in front of both faces: `views` in her
   entry puts the camera on the other side.
6. Try a shake, a step back and walking off while she asks, and wait a minute: she should leave it at that.

### Taking over a post

`post: 'witch'` in an entry gives her the place of one of the six clip mascots: the spot, corner, ride, shows, quests, prizes and
pin on the map. The code, the land files and the save go on calling the place `witch`; `web/src/people/recast.js` swaps what
shows. The old name becomes hers in every text as it is read, `dialogue.json`, `moments.json` and `dates.json` are not edited,
and none of the old one's conversation is left. She starts with no memory of the guest, and the old one's is kept in the save.

- Her words file then also has `talk` (the conversation, as a tree with the words in it) and `dates`. The shape is at the top of
  `recast.js`; `morwenna.json` is an example (she had a post once; now she roams and uses `greeting`). Without `talk` she says hello and goodbye, without `dates` she asks nobody out.
- `?post=witch:erza` puts any VRM mascot on any post for a look; `?post=witch:none` puts the old one back.
- `same: true` is for one of the six in a new body (Revna, 2026-12): nothing is swapped but the body. `persona` is then the post's id,
  so that she remembers the guest and keeps her recordings, and `holds`, `react` and `ways` say again what `director.js` and the modes'
  `styles` had for her, since those are not read for a VRM. Use `newcomerOf(id)` for names and words, `postOf(id)` for the body.
- The old one comes back by herself if the file does not load, and on a phone that has crashed twice (`core/phone.js`).
- Still the old one's: the painting on her poster (the name on it is right), the decoration of her parade float, and the
  recordings of her show. The new ones have no recordings yet, so they are captions only.
- `mascot_knight.glb` has the clips every VRM mascot moves with. Keep it when the six are gone.
