# Polish: revue (A1 to A14, I1)

Measured with `tools/qa.sh zfight --land revue --step 10` (baseline files in the polish baseline folder), `walk --land revue`, `smoke`.

## A1, A2 z-fighting (done, mostly)
- Where: whole land (balustrade joints, wall panels, carpets, gilt trim on marble, stage floors, soffits).
- Wrong: faces of one facing lying in one plane (259 places, weight 138788). Causes found: a post given twice at every rail joint
  (590 duplicate faces); two storeys of `arcade_face` stacked with a 0.5 m overlap on the Encore Walk hub wall (`foot` now 0 for the upper one);
  trim, carpet and panels laid exactly on the face they decorate.
- Done: `rp.drop_duplicate_faces()` and `rp.lift_coplanar()` (revue_parts.py), run before export in build_revue.py. The second finds same-facing
  overlapping coplanar faces of different pieces (a piece = faces joined by shared vertices) and stands the smaller piece 2 cm per layer proud (layers capped at 4, so 8 cm at most; the histogram of a build: 1987 pieces at 1 layer, 543 at 2, 74 at 3, 25 at 4, 11 deeper and capped, 129 at 0), along
  its own normals (a slab with both faces covered grows by 2 cm instead). Up to 3 passes. Generic: it applies to anything the land adds.
- Measured: z-fighting places 259 -> 111, weight 138788 -> 19045 (-86 %, target was -95 %). Triangles 238386 -> 237663.
  Walk: sunk 114 -> 118, floating 8 -> 8, everything else unchanged. Smoke: no console errors, nothing unreachable. Pictures of Marquee Row, stage, palace terrace, belvedere read clean.
- Left: pairs of gilt/lacquer at 12 m show at a 2 cm gap (depth precision, B1 of shared-geometry); the flagstone and marble "self" pairs at +4.02 (-55,32.7) are not
  coplanar faces in any bucket (only one plaza_stone layer exists there): they come from the baked stone relief (B4, shared); revue_window oculi on the south
  outer wall are coplanar with the shared `stone_castle` cliff wall (seen from outside only); undersides of the stage floors (wood/court_gilt/lacquer_dark at -0.83) are
  coplanar but hidden.

## Round 2 (review answers, measured)
- I1: triangles drawn at three revue viewpoints (renderer.info via `tools/qa.sh eval`, same far files, before / after): 777195 / 770687, 410599 / 414975, 698979 / 696958; none near 1.5 M.
  Textures 294 / 294, geometries 1236 / 1236 (1237 / 1237, 1243 / 1243). JS heap 514/528/512 MB before, 514/525/537 MB after (noise of the run, no texture or geometry added).
  GLB size 16220908 -> 16164712 bytes (-0.35 %), far 2606580 -> 2616472 (+0.4 %). Not measured: the phone preset (526 / 820 MB) itself; no tool here runs it, so I1 stays open for a reviewer with a phone run.
  The lift cap is min(layer, 4) * 2 cm = 8 cm for the 112 pieces at layer 3 or deeper, 4 cm or less for 2556 of the 2769 moved pieces (earlier text said 6 cm: wrong).
- Walk regression at the stage-side rail (-82,-2,52) "-0.45 -> -0.86": a measurement artefact, not a sink. The ray of the walk check runs exactly in the plane x = -82.0 and
  grazes the edge of a vertical crimson triangle of the stage side wall (x = -82.0, z -2.02 to 3.35). Lifting changed the triangulation of that wall (old triangle (-82,-51.9,-2)-(-82,-51.5,-0.66),
  new (-82,-51.48,-0.68)), so the grazing ray now hits its edge at -1.14. Rays at the neighbouring cells hit the rail top at -1.61 (was -1.55: that piece is an underside of the stage, hidden, moved 6 cm down by the lift).
  Nothing drawn above the walk surface there changed by more than the lift; colliders and walk surfaces are unchanged.
- The other sunk cells (flagstone -0.17 -> -0.21 at (-86,-2,76), velvet -0.16 -> -0.20 at (-40,3.01,65.1)) are 2 to 5 cm worse by design: the lifted piece (carpet, flagstone relief) now stands 2 to 4 cm proud, A2 asks for 1.5 cm or more.
  All were already past the 13 cm threshold. Findings diffed by (check, at): 9 new, 7 gone, all of them the same objects whose cluster centre moved by one cell (walk 493 -> 495 clusters; sunk 114 -> 118 as before);
  the new revue_window walk-through at (-92,0,91) replaces one at (-92,0,90). Not fixed: they are caused by walk surfaces that sit under drawn carpets, a job for A6.
- Remaining z-fight pairs (flagstone at (-55.4,4.02,32.7) from the baked relief, gilt/crimson at (-82.5,1.34,53.1)) are in shared code (B4, B1); handed off, as before.
- A3 to A14 not worked on in this round either; walk counts for them equal the baseline.

## Not done in this pass (measured, unchanged)
A3 traps 8, A4 walk-through 173, A5 invisible walls 36, A6 sunk 118 (velvet_crimson tier seats and aisle carpets, -0.85 m), A7 head-hits 72
(stage-side gilt/plank rails at -2 m, 1.1 m clear), A8, A9 lane-blocked 25 / through-object 30 / height 8, A10, A11 to A14 (plain white lamp boxes remain).

## Tools
`REVUE_DBG=1` prints the layer histogram of lift_coplanar. `rp.lift_coplanar(dry=True)` with `rp.FOUND` lists remaining pairs without moving anything.
