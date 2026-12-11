# Sound polish (E1 to E3)

Nothing could be heard; everything below is measured (scripts in `tools/sound/`, run with `node tools/sound/loops.mjs`
or `tools/qa.sh eval tools/sound/<file>.js`). No picture changed; `tools/qa.sh smoke`: console clean, unreachable none.

| id | where | was | done | measured |
|---|---|---|---|---|
| E3 | `audio/ambience.js` renderLoop | loops scaled to rms 0.16 then hard-clipped at 0.95: lapping 66, crickets 34, wind 21 clipped samples per loop | peaks above 0.7 bent with tanh (ceiling 0.95) | `loops.mjs`: clipped samples 0 in all seven loops; rms still 0.160; loop seams are no larger than ordinary steps (crickets seam 0.000) |
| E1/E2 | `audio/ambience.js` layOut/update | beds of one type added without limit: 31 waterfall beds gave a mean of 0.92 in Hexwood and 0.57 in the Court against 0.01 in the Revue; no fountain bed at all (the data has no `fountain` emitters); Circuit and Revue had no signature (neon 0.02) | per-type cap on overlapping beds (waterfall 0.35, lapping 0.5, crowd 0.4, else the loudest bed of the type); a signature bed per land that follows the listener inside the land and fades over 28 m outside it (hub fountain, court wind, hexwood crickets+wind, circuit neon+crowd, lagoon lapping, revue neon+crowd) | `beds.js`, mean level by type on an 8 m grid: waterfall Hexwood 0.92 to 0.30, Court 0.57 to 0.22; Circuit neon 0.02 to 0.14; Revue neon 0.02 to 0.10; Lagoon lapping 0.35 to 0.46; sum of beds per land 0.56 (Revue) to 1.02 (Hexwood), before 0.5 to 1.4 |
| E1 | border | | beds are distance based, so lands cross over by themselves; sampled every 3.5 m on five gate transects the total changes by at most 0.15 a step, no jump | `beds.js` transects |
| E1 | `audio/music.js` Deck.fade | zone songs crossfaded linearly: two unlike songs dip about 3 dB in the middle | equal-power sin/cos curve | `crossfade.js` (hub to court, 3 s): rms in the fade 0.057 min before, 0.079 after; steady rms unchanged (hub about 0.07, court about 0.10) |
| E3 | all 24 SFX | looked for clicks | offline render: no first sample above 0.006, none hot (peak max 0.72), steps small; only `camera` has a hard step (0.46), which is the shutter | `sfx.js` |

Left, and what only an ear can judge
- Fire is not given its own sound (the data has smoke, steam and sparkle emitters only, no fire mark); steam hiss was not added.
- Stages and rides are heard through the music and the existing one-shots; I did not change their ranges.
- Whether the signature beds are pleasant, whether Hexwood is still too busy (it is the loudest by about 0.15), and whether
  the 9 s crowd and 5 s fountain loops are noticed, needs an ear. Music and voice levels were not touched.
- Voice over music: the existing duck (music to 0.3, ambience to 0.5) was not changed; not measured against real voice files.
