# Polish: revue (A1 to A14, I1)

Measured with `tools/qa.sh zfight --land revue --step 10` (baseline files in the polish baseline folder), `walk --land revue`, `smoke`.

## A1, A2 z-fighting (done, mostly)
- Where: whole land (balustrade joints, wall panels, carpets, gilt trim on marble, stage floors, soffits).
- Wrong: faces of one facing lying in one plane (259 places, weight 138788). Causes found: a post given twice at every rail joint
  (590 duplicate faces); two storeys of `arcade_face` stacked with a 0.5 m overlap on the Encore Walk hub wall (`foot` now 0 for the upper one);
  trim, carpet and panels laid exactly on the face they decorate.
- Done: `rp.drop_duplicate_faces()` and `rp.lift_coplanar()` (revue_parts.py), run before export in build_revue.py. The second finds same-facing
  overlapping coplanar faces of different pieces (a piece = faces joined by shared vertices) and stands the smaller piece 2 cm per layer proud, along
  its own normals (a slab with both faces covered grows by 2 cm instead). Up to 3 passes. Generic: it applies to anything the land adds.
- Measured: z-fighting places 259 -> 111, weight 138788 -> 19045 (-86 %, target was -95 %). Triangles 238386 -> 237663.
  Walk: sunk 114 -> 118, floating 8 -> 8, everything else unchanged. Smoke: no console errors, nothing unreachable. Pictures of Marquee Row, stage, palace terrace, belvedere read clean.
- Left: pairs of gilt/lacquer at 12 m show at a 2 cm gap (depth precision, B1 of shared-geometry); the flagstone and marble "self" pairs at +4.02 (-55,32.7) are not
  coplanar faces in any bucket (only one plaza_stone layer exists there): they come from the baked stone relief (B4, shared); revue_window oculi on the south
  outer wall are coplanar with the shared `stone_castle` cliff wall (seen from outside only); undersides of the stage floors (wood/court_gilt/lacquer_dark at -0.83) are
  coplanar but hidden.

## Not done in this pass (measured, unchanged)
A3 traps 8, A4 walk-through 173, A5 invisible walls 36, A6 sunk 118 (velvet_crimson tier seats and aisle carpets, -0.85 m), A7 head-hits 72
(stage-side gilt/plank rails at -2 m, 1.1 m clear), A8, A9 lane-blocked 25 / through-object 30 / height 8, A10, A11 to A14 (plain white lamp boxes remain).

## Tools
`REVUE_DBG=1` prints the layer histogram of lift_coplanar. `rp.lift_coplanar(dry=True)` with `rp.FOUND` lists remaining pairs without moving anything.
