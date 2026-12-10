# Interaction rewrite: who owns what, and the seam between the two halves

Goal (the user's words): "add more immersive interactivity features, moments, and scenarios between the
player and the mascots." Today the mascots are a proximity state machine plus a menu-driven
visual-novel box with one 0-100 affection number. That is being replaced from scratch by two layers.

| Layer | Owner | Lives in | Is responsible for |
|---|---|---|---|
| **Heart** | Fable agent "Heart" | `web/src/heart/**`, `web/data/story/**`, then `modules/mascots.js`, `modules/dialogue.js`, `people/dialogueUI.js`, `people/data.js` | Who she is to you: relationship state and memory, what she notices, the director that makes mascots start things, the moment runner (scripted interactive scenes), conversation, the night's five acts, the content and voice pipeline |
| **Touch** | Fable agent "Touch" | `web/src/together/**`, `core/player.js`, `people/actor.js`, `dates/**` and `modules/dates.js` (after hand-over), `modules/photo.js`, companion hooks in `rides/*.js` and `play/games/*.js`, clip lists in `blender/scripts/build_mascots.py` and `bake_guest_anim.py` | Bodies: what the guest can physically do, what the two bodies do together, companion on rides and games, cameras for those |
| Park remodel | Fable lead + land agents | `blender/scripts/**` (not the clip lists above), `web/data/manifest/**`, `web/data/layout.json`, `core/world.js`, scenery modules | The place. Rides and nooks are found through manifest marks, never fixed coordinates |

Rule of thumb: **Touch never decides, Heart never animates.** Touch exposes verbs and paired actions and
reports what the guest did. Heart decides whether, when and why, and scripts moments out of Touch's
primitives. Touch asks `ctx.heart.allows(id, kind)` before any contact it would start on its own.

Content line for both: everyone is an adult; flirtatious, heated, romantic, consent-forward; never
explicit (no nudity, no sex acts, no anatomy talk). A "no" always works and is always taken with style.

## `ctx.together` (Touch publishes)

Everything asynchronous returns a Promise of `{ ok, reason }` and takes `{ signal }` (AbortSignal) so a
moment can cancel it. Unsupported things resolve `{ ok:false, reason:'unsupported' }`, never throw.

```js
// What the guest does (bus events, also readable as state)
bus 'guest:verb'  { verb, target, pos }     // verb: wave bow offerHand blowKiss clap cheer point nod shake
                                            //       shrug heart sit stand; target = mascot id or null
bus 'guest:gaze'  { id, kind, seconds }     // fired at 1 s, 3 s, 6 s of steady looking; kind: mascot|prop|ride|sign
bus 'guest:space' { id, band, was }         // band: far(>8 m) social(8-3) close(3-1.2) touch(<1.2)
bus 'guest:pace'  { state }                 // still | strolling | running | spinning
together.gaze()            -> { id, kind, seconds } | null
together.band(id)          -> 'far' | 'social' | 'close' | 'touch'
together.waitVerb(verbs, { target, timeout, signal }) -> { ok, verb }   // lets a moment wait for a real gesture
together.prompt(verbs, { target, text })  // shows the verb hints for the gestures a moment is waiting for

// What the two of you do (paired, IK-fitted to a 2.45 m mascot and a 1.78 m guest)
together.can(kind, id)     -> boolean
together.pair(id, kind, opts) -> Promise    // holdHands armInArm hug headPat handKiss cheekKiss highFive
                                            // slowDance sitBeside lean shelter(cape|hat|coat) feed toast
                                            // selfie carry twirl kneel(she kneels to your height) pinkyPromise
together.release(id)                         // end whatever pair is active, gracefully
together.active()          -> { id, kind } | null
together.lead(id, dest, opts) -> Promise    // she takes your hand and leads you; dest = mark id or Vector3
together.companion(id, on)                  // walks at your side until released; boards rides and joins games with you
together.companionOf()     -> id | null
together.camera(shot, opts)                 // twoShot over-shoulder closeUp wide orbit seat; restore with 'free'

// Rides and games with her beside you
bus 'together:ride' { ride, id, beat }      // beat: board lift drop top dark splash unload (ride-specific)
bus 'together:game' { game, id, beat, score }  // beat: start miss hit win lose
together.react(id, beat)                    // physical reaction on the seat/at the booth; Heart supplies the line
```

## `ctx.heart` (Heart publishes)

```js
heart.rel(id)        -> { stage, stageName, warmth, spark, trust, mood, flags, memory }
heart.allows(id, kind) -> boolean           // consent and stage gate for a paired action
heart.note(event)                           // anyone may report a deed: { type, id?, ... }
heart.play(momentId, { id }) -> Promise     // run a scripted moment
heart.busy()         -> boolean             // a moment or conversation holds the guest
heart.favourite()    -> id | null
bus 'heart:stage' { id, stage, was }   bus 'heart:mood' { id, mood }
bus 'heart:moment' { id, moment, phase }    // phase: start | end | cancelled
bus 'heart:line' { id, text, voice }        // every spoken line, for subtitles and lip-flap
```

Existing `ctx.affection`, `ctx.dialogue`, `ctx.mascots` and `ctx.dates` keep working (as thin adapters
if need be) until every caller has moved, so shows, shops, journal, quests and photo never break.

## Working rules

- The demo must load and run at every moment: build beside the old code, switch over when the new path
  works, delete the old path last.
- Requests to the other layer go at the bottom of this file under "Requests" (date, from, what, why).
  Check that section whenever you start a new piece of work.
- `docs/interaction/STATUS.md` says which older agents have finished and handed their files over.
- Text is written by Grok (`grok --prompt-file <file> --disable-web-search > out`) from the bible in
  `bible/v2/`, voices are Kokoro through `tools/make_voices.mjs`. Never ship a line you wrote yourself
  as a placeholder without marking it `"draft": true`.
- Mixamo source clips live in `animations/mixamo_raw/`. New ones are downloaded by the main session on
  request: list what you need under "Requests".

## Requests

(none yet)
