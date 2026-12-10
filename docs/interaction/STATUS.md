# Hand-over status (kept by the main session)

**The interaction rewrite (Heart and Touch in CONTRACT.md) is ON HOLD by the user's instruction
(2026-12-09): "Dont rewrite mascot interactions yet; let grok and the existing kokoro job cook."
Nobody starts it until the user says so.**

| Older agent | Files it is still editing | State |
|---|---|---|
| Dates (hand-in-hand dates) | `web/src/modules/dates.js`, `web/src/dates/**`, `web/data/dates.json`, small hooks in `modules/mascots.js`, `modules/dialogue.js`, `people/dialogueUI.js` | **finished, handed over** (2026-12-09). Its date voice lines are still rendering: `pgrep -fl make_voices` before starting another render. Known loose ends: carousel horses too far apart, 'sit' clip use unconfirmed, only the witch's nook scene was played through in full |
| Writer (Grok rewrite of the old text, Kokoro voices) | `web/data/dialogue.json`, `web/data/park.json`, `tools/make_voices.mjs`, `tools/voice_direction.json`, `web/assets/audio/voice/**` | **still running** (rendering voices) |
| Park remodel lead | `blender/scripts/**`, `web/data/manifest/**`, `web/data/layout.json`, `core/world.js`, scenery modules | **running**; see `blender/scripts/park.py` and (when written) `docs/remodel_plan.md` |

Until a row says "finished, handed over", read those files but do not edit them.

## Bible

`bible/v2/00_spine.md` (tone, the six, the ladder, forty moment types), `bible/v2/char_<id>.md`
(one book per mascot), `bible/v2/land_<zone>.md`, `bible/v2/parkwide.md`. Written by Grok; files
appear as they finish. `bible/v2/prompts/facts.md` holds the fixed canon.
