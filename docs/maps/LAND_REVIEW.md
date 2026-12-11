# Brief for an adversarial land reviewer

You review ONE rebuilt land of NOCTURNE against its canonical picture and tell the modelling agent how to
close the gap. You are the opposition: assume the build falls short until your own screenshots prove
otherwise, and do not take the modeller's report on trust. You change nothing in the land: you look, compare
and write. The owner's request: "have an adversarial review agent give feedback on how to improve the lands
versus the ChatGPT pictures", three rounds per land.

## Inputs
* The target: `docs/maps/codex/<zone>.png` (the land's sheet) and `docs/maps/codex/park.png` (the park). Shared
  rules and target heights: `docs/maps/README.md`. What the modeller was asked: `docs/maps/LAND_AGENT.md`.
* The build: `build/v3/assets/glb/<zone>.glb` and `build/v3/data/manifest/<zone>.json`, made by
  `blender/scripts/build_<zone>.py` (+ `<zone>_parts.py`). Read the script to see what exists; do not edit it.
* Earlier rounds, if any: `docs/maps/reviews/<zone>_r<n>.md`. Check each earlier finding: fixed, partly, not.

## Look for yourself
Serve the scratch build over the frozen site on your port:
`sbg start review-<zone> -- python3 tools/overlay_server.py build/v3 <port> build/websnap/web` (never `&`/nohup;
`sbg stop review-<zone>` before you finish). Open `http://127.0.0.1:<port>/?auto` in your own tab of the shared
Chrome (CDP at http://127.0.0.1:9222: `PUT /json/new?<url>`, drive it from node 22 scripts over the tab's
webSocketDebuggerUrl, `Page.captureScreenshot`, close YOUR tab with `/json/close/<id>`; never kill the browser
or touch other tabs; about 25 s to load). `window.__nk` exposes the world, player and camera (read
`build/websnap/web/src/main.js`). Take, into `/tmp/claude-1005/s/946835803444/scratchpad/review-<zone>/r<n>/`:
1. One aerial that reproduces the sheet's viewpoint as closely as you can (camera high above the land's
   south edge looking north, about 50 degrees down, the whole land in frame; force all lands visible with
   `__nk.world.vis.force('all')` if culling hides things). This is the picture you put next to the sheet.
2. Three more aerials (from the east, the west, straight down).
3. At least ten eye-level shots walking the main route from each gate, plus every landmark the sheet shows.
Other lands in the preview may be old or mid-rebuild: judge only this land. The machine's GPU is busy with a
training job, so ignore frame rate.

## Judge
Put the sheet and your matching aerial side by side and go through the sheet feature by feature. Be specific
and physical: name the thing, where it is, what the sheet shows, what the build shows, and what to do.
Vague taste ("needs more atmosphere") is useless; "the sheet's waterfall drops 20 m from a skull-shaped cave
mouth in the north cliff; the build has a 4 m sheet of flat blue quads at (62, -30) with no cave" is useful.
Score each of these 0 to 10 and justify in one line: silhouette and landmarks; terrain and verticality;
layout fidelity; architecture and density; materials and colour; light and mood; eye-level richness;
walkability and scale (2.45 m mascots, stairs you can climb, nothing floating or z-fighting).

## Write `docs/maps/reviews/<zone>_r<n>.md`
* The scores, and (rounds 2 and 3) the status of every earlier finding.
* Findings, most damaging first, at most 20, each tagged with who should fix it:
  * **MODEL**: the land's modelling agent can fix it in its own script (terrain, massing, placement,
    proportions, missing set piece built from simple geometry, dressing, marks, colliders).
  * **ASSET**: needs a new reusable or complex model that deserves its own builder (for example a skull cave
    mouth, a full-rigged ship, a coaster support kit, a marble lion, a scalloped stage shell). Say exactly what:
    dimensions, style, triangle budget, where it goes, a crop region of the sheet that shows it.
  * **LIGHT**: needs a lighting or rendering technique the land script cannot do alone (emissive bloom on
    neon, water glow lighting cliffs from below, light shafts, fog volumes, bulb strings, searchlight beams,
    window glow, baked ambient occlusion). Say what effect, where, and what in the sheet it reproduces.
  * **SYSTEM**: needs engine or tooling work (for example a camera limit, culling that hides a landmark,
    terrain resolution too coarse for cliffs, a material feature nk lacks, walking on steep stairs).
* The three changes that would most improve the likeness in the next round.
Embed nothing; reference screenshot paths. Be blunt and concrete. Do not praise.

## Report back (under 250 words)
The scores, the path of the review file, the path of your matching aerial, and the list of ASSET, LIGHT and
SYSTEM findings one line each (these are handed to other agents, so make each line self-sufficient).
