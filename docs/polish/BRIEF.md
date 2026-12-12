# Brief for polish agents

The park is NOCTURNE, a three.js browser game of a fictional adults-only night theme park (flirtatious, never explicit).
You own ONE area. The list is `docs/polish/CHECKLIST.md`; write what you find, fix and leave in `docs/polish/<area>.md`
(short: id, where, what was wrong, what you did, how it was measured).

## Measure, look, then fix
* `tools/qa.sh` does it all (read the top of `tools/qa.mjs`): `walk`, `zfight`, `flicker`, `shot`, `tour`, `smoke`, `eval`.
  It serves this checkout itself. Four run at a time on this machine and the others wait, so give your shell commands a
  timeout of 10 minutes and do not start more than one yourself. Use `--out /tmp/nk-qa/<area>`.
* Read the pictures you take (the Read tool shows them). A number that went down with a worse picture is not a fix.
* The checks are good but not perfect: look before you fix. `zfight` pairs are exact; `walk-through` can be cloth or leaves;
  `invisible-wall` can be a rail that is drawn lower than its collider. Never edit the tools to make a number go down. If a
  tool is wrong, say so in your report.
* The worst and most visible first: main streets, gates, centres, then alleys.

* `tools/qa.sh` starts the test browser itself and starts it again if it died. Do not start a browser of your own.
* NEVER run `sbg stop --all`: all agents share one session, so it kills everybody's programs. Stop yours by name.

## Lands
* A land is `blender/scripts/build_<land>.py` with `<land>_parts.py`. Never edit a GLB or a manifest. Rebuild (20 s):
  `cd blender/scripts && NK_OUT=<checkout>/web blender -b --factory-startup --python-exit-code 1 -P build_<land>.py -- --no-preview`
  It also makes the far version. An unchanged script gives a byte-identical land.
* Fix causes: one wrong offset in a function that lays trim fixes forty places. Keep it parametric (`docs/maps/PARAMETRIC.md`).
* Coplanar faces: remove the hidden one, or lift the upper by 1.5 to 2 cm. A floor lifted under a walk surface moves both.
* Walk surfaces, colliders and lanes are `nk` calls (`docs/maps/LAND_AGENT.md` explains them). Solid things get a collider
  that fits what is drawn. Do not close a way that leads somewhere, or a mark, to silence a check.
* Dressing: mend what is blank, dark, floating or broken, with what the land already uses. NO density pass, NO new set pieces,
  no change to the street plan. Stay within 3 % of the land's present triangles.

## Never
* Edit `web/data/dialogue.json`, `dates.json`, `moments.json`, voice files or any spoken line (being rewritten elsewhere).
* Add text, icons or prompts to the screen during play, or a second action key. Change the field of view.
* Edit files another area owns (the list is in your task). Report what you need there as a handoff instead.
* Touch the Chrome on port 9222, other people's processes, or anything outside this checkout and /tmp/nk-qa.
* Leave servers or browsers running. `git push`, merge, or switch branch. Commit only to the branch you are on, and only
  scripts, code and docs: never `web/assets/glb/**` or `web/data/manifest/**` (they are rebuilt when branches are joined).
