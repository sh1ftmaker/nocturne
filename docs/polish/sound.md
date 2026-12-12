# Sound polish (E1 to E3)

Nothing could be heard; everything below is measured (scripts in `tools/sound/`, run with `node tools/sound/loops.mjs`
or `tools/qa.sh eval tools/sound/<file>.js`). No picture changed; `tools/qa.sh smoke`: console clean, unreachable none.

| id | where | was | done | measured |
|---|---|---|---|---|
| E3 | `audio/ambience.js` renderLoop | loops scaled to rms 0.16 then hard-clipped at 0.95: lapping 66, crickets 34, wind 21 clipped samples per loop | peaks above 0.7 bent with tanh (ceiling 0.95) | `loops.mjs`: clipped samples 0 in all seven loops; rms still 0.160; loop seams are no larger than ordinary steps (crickets seam 0.000) |
| E1/E2 | `audio/ambience.js` layOut/update | beds of one type added without limit: 31 waterfall beds gave a mean of 0.92 in Hexwood and 0.57 in the Court against 0.01 in the Revue; no fountain bed at all (the data has no `fountain` emitters); Circuit and Revue had no signature (neon 0.02) | per-type cap on overlapping beds (waterfall 0.35, lapping 0.5, crowd 0.4, else the loudest bed of the type); a signature bed per land that follows the listener inside the land and fades over 12 m outside it (round 2: was 28 m, court wind 0.16 to 0.10; hub fountain, court wind, hexwood crickets+wind, circuit neon+crowd, lagoon lapping, revue neon+crowd) | `beds.js`, mean level by type on an 8 m grid: waterfall Hexwood 0.92 to 0.30, Court 0.57 to 0.22; Circuit neon 0.02 to 0.14; Revue neon 0.02 to 0.10; Lagoon lapping 0.35 to 0.46; sum of beds per land 0.56 (Revue) to 1.02 (Hexwood), before 0.5 to 1.4 (these are grid means; gate transects below are higher) |
| E1 | border | | beds are distance based, so lands cross over by themselves; sampled every 3.5 m on five gate transects the total changes by at most 0.15 a step, no jump | `beds.js` transects |
| E1 | `audio/music.js` Deck.fade | zone songs crossfaded linearly: two unlike songs dip about 3 dB in the middle | equal-power sin/cos curve | `crossfade.js` (runs now: `tools/qa.sh eval`; it builds the linear variant from music.js itself; round 1 script was broken): hub to court, 3 s, lowest 0.5 s rms inside the fade 0.061 linear, 0.076 equal power (the earlier 0.057/0.079 came from an older file and are withdrawn); steady rms unchanged (hub about 0.07, court about 0.10) |
| E3 | all 24 SFX | looked for clicks | offline render: no first sample above 0.006, none hot (peak max 0.72), steps small; only `camera` has a hard step (0.40), which is the shutter | `sfx.js`, run again in round 2 (own headless chromium on a spare CDP port via `NK_QA_CDP`; 4.5 min): 24 renders, peak max 0.69 (drumroll), max first sample 0.0025 |

Left, and what only an ear can judge
- Fire is not given its own sound (the data has smoke, steam and sparkle emitters only, no fire mark); steam hiss was not added.
- Stages and rides are heard through the music and the existing one-shots; I did not change their ranges.
- Whether the signature beds are pleasant, whether Hexwood is still too busy (it is the loudest by about 0.15), and whether
  the 9 s crowd and 5 s fountain loops are noticed, needs an ear. Music and voice levels were not touched.
- Voice over music: the existing duck (music to 0.3, ambience to 0.5) was not changed; not measured against real voice files.

Round 2 (review)
- crossfade.js was not valid JavaScript: rewritten, runs, numbers above replaced.
- Beds louder along the gates: true, the signatures add to the old beds. Cut by shortening their fade outside a land (28 to 12 m) and court wind to 0.10. Gate transects now (before round 1 / round 1 / now): hub>revue start 0.36 / 0.51 / 0.46, middle 0.55 / 0.64 / 0.62; hub>lagoon start 0.34 / 0.49 / 0.44; hub>court max 1.35 / 1.38 / 1.32. Still a little louder than before round 1 near Revue and Lagoon (the new beds are the point of E1); whether it is too busy under voice needs an ear. The "about 1.02" was a grid mean, not a transect maximum; corrected above.
- Lapping at (0,-25) to (0,-45): not wrong. `layOut` finds a real WATER sheet in the data there (x -35..35, z -31..-18, y 1, 70 x 13 m, lapping 0.5); the Court's own wind is separate. Left as is; the Court owner may check if that sheet is meant.
- SFX check repeated, see table. The qa server needs a Chromium on `NK_QA_CDP` (default port 9351); none was running for the reviewer.
- `tools/qa.sh smoke`: console clean, unreachable none.
