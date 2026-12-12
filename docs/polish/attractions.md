# Polish: attractions (H1 to H3)

Probes (all in `tools/polish/`, run through `tools/qa.sh eval` or `shoot.py`):
`ride_probe.js` rides every ride (and every choice) start to finish with `__nk.step`, samples the camera and tests it with
`__qa.cast` against the scenery and the floor; `mover_probe.js` tests every moving mesh of a ride (cars, gondolas, horses)
with six rays from its centre; `marks_probe.js` measures every ride, shop, stall, game, date, photo, stage and show mark
and the parade route (float box 3.8 x 6.4 x 5 m); `shows_fight.js` forces each show and looks for z-fighting around it
(`__qa.fight`); `shoot.py` + `shoot_pre.js` take pictures from an eval (`__shots`).

## Fixed

| id | where | what was wrong | what was done | measured |
|---|---|---|---|---|
| H3 | Court, Changing of the Charm: the two glow pools under the guard files (`web/src/shows/stages.js`) | pools lay at ground + 8 cm on the step carpet (`velvet_crimson`, top at the same height): z-fighting, 0 mm gap, 144 px seen 28 times from the seats | pools lifted to + 10 cm; `glowPool` (`web/src/rides/kit.js`) now has a polygon offset, so every pool (parade floats, coaster platform, wake, manor, stages) wins its depth test against what it lies on | `shows_fight.js`: before 3 pairs `show_changing <> velvet_crimson` (144, 144, 37 px) and one `<> marble_court`; after 0 |
| H3 | Revue, Cabaret curtain (`stages.js`) | the show's pleated curtain stood in the plane of the land's own wing drape (`velvet_red001`, gap 10 mm, 16 px at -82.0, 2.6, 68.9) | hinge 6 cm forward on a land with its own stage | `shows_fight.js` after: 0 pairs in cabaret (before 1, 16 px) |
| H3 | Circuit, Soundcheck (`stages.js`) | the laser ribbons (additive shader, depth tested) ended in the boardwalk: `show_soundcheck` <> `boardwalk_circuit`, 11 mm, 10 px at (89.9, 5.8, -2.2) (also seen at 90.4, 5.2, -1.25 once), and ribbons against each other (8 mm, 106 px; additive without depth write, so it does not flicker, only the detector sees it) | polygon offset on the laser material, as for the glow pools | `/tmp/nk-qa/attr_r2/sc.js`, 5 forced runs x 80 views: before 2 of 5 runs had a `show_soundcheck` pair, after 0 |

After the fixes: `tools/qa.sh smoke`: 27447 cells, unreachable [], console clean. `shows_fight.js`: changing 0, cabaret 0, paperstar 0,
watch 0, parade 0, fireworks 0; soundcheck: see the next row.

## Measured and clean

* H1: every ride started and ridden to its end. Camera never inside scenery except where listed below, no jump larger
  than 4 m (the only jumps are the step-off at the end), player is put back exactly where they boarded
  (distance 0.00 on all rides). Rides ridden: coaster (81 s), ferris (113 s), boat both choices (129 s), carousel all
  three choices (80 s), swing ship both choices (77 s), manor (109 s; the camera goes to a pocket at y -418 and back).
* The camera hits named `Mesh/Mesh:ShaderMaterial` and `Group/Mesh:MeshBasicMaterial` in the probe are glow halos and the
  manor's pocket set, not scenery.
* H3 marks (`marks_probe.js`, 96 marks of ride, shop, stall, game, date, photo, stage, show, stamp): `w.blocked(mark, 0.4)` is
  true for 28. It was wrong to say the rest "stand in their own furniture": 13 DATE marks and the STAMP marks stand on or in
  their own nook / stamp post (floor hit is `date_nook_*` at 0.94 m, ring of 8 rays at 1 m height finds no scenery within
  0.5 m, `near` 0). The others, by the same probe, are standing or camera marks whose collider covers the point:
  SHOP riot_wear (48.5, 4, -6.6) and STALL last_sun (13.9, 4, 10.8) 0.5 m from a free spot, DATE corsens_locker 1.5 m,
  PHOTO court_carousel (15.8, 13, -70.3) 1 m (`near` 2 rays, 0.18 m floor), STAGE changing and paperstar are camera/stage
  centres 3.5 to 3.75 m from free ground, STAGE fireworks (0, 75, -133.9) is a point in the sky (no floor, as it should
  be). Marks that are walked to are `unreachable []` in smoke. Not changed: none of them traps anyone (smoke) and the
  colliders belong to the lands.
* Ferris `underFloor` (47 samples in `ride_probe`): all hit the ride's own gondola roofs (`rides_ferris/gondola_shingles_*`,
  `gondola_gilt`, y 28 to 30), i.e. the rider's camera sits above its own gondola. Not scenery, not a fault.
* Mover probe: it found no moving mesh for swing ship and manor by its name filter; a generic scan (any mesh whose
  matrixWorld changes) finds `swing_ship_iron` and `swing_ship_planks`, whose only hits against lagoon static iron and planks
  are bounding-box contacts 0.04 to 0.25 m inside the box (d 4.41 against half 4.66; 3.14 against 3.18): not provable
  faults. The manor is covered by its camera path only. The mover check stays weak for those two.

## Left, with exact coordinates (handoffs)

* Hexwood (ferris): the Violet Wheel's gondolas pass through scenery at the east and west of the wheel, wheel plane
  z = -95 (axle x = -81). East: gondola centre (-68.8, 31.3, -95) inside `static_rubble_hexwood__s32005` (1.4 m away
  in +x with a 1.47 m half-width box), also `static_rock_hexwood006` 1.0 m below, `static_garden_hexwood_bark005` at
  (-66.8, 34.5, -95). West: (-90.9, 29.5, -95) against `static_hex_orange` (0.06 m), `static_planks003`,
  `static_plaster_hexwood`; (-90.2, 30.5, -95.5) `canvas_plain_violet`, `iron003`. The ride camera too touches rubble at
  (-67.5, 34.2, -94.7) at 0.13 m. Picture: the rim runs between the manor tower and the rubble and through a pine.
* Circuit (coaster): the ride camera passes within 0.73 m of foliage `static_foliage__cff4fb4` at (96.9, 13.6, -34.2)
  for 0.3 s (leaves, soft).
* Lagoon (boat): the boat camera passes 0.07 m from `static_gilt001` at (64.2, -4.6, 64.0) and `ship_paper_ffcf5a` at
  (64.1, -4.7, 63.9): the ship's trim stands on the boat's lane.
* Hub (parade), measured again with `marks_probe.js`: 71 of 108 samples report something. Float tops come within 0.08 to 0.6 m
  of `static_ashlar` at s = 22, 30, 172, 186, 190, 192, 204, 206; at s = 140 (-3.05, 4, 14.34) the float is 0.12 m from
  `static_iron` and 0.07 m from `static_gilt`; the kerb line is blocked at 60 samples. Not photographed. Earlier note: the route is two lanes 4.4 m apart (x = +2.2 northbound, x = -2.2 southbound). At s = 20 to 30 and
  172 to 186 (z 56 to 46, y 3 to 4) the 5 m top of a float is 0.3 to 0.5 m from `ashlar_hub` at lateral +1.9; the bearers'
  kerb line (lateral 3.05 right) is inside a collider along most of the street (`kerb1 blocked` at 40 of 108 samples).
  Not changed: it is the hub's path and colliders.

## Tool notes

* `qa.sh eval` loses output over a pipe when it is long (process.exit before stdout is flushed): `shoot.py` redirects to a file.
* The shared qa browser (port 9351) was down for 40 minutes; I ran my own on port 9361 (`NK_QA_CDP`).
