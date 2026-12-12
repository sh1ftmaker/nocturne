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

After the fixes: `tools/qa.sh smoke`: 27447 cells, unreachable [], console clean. `shows_fight.js`: changing 0, cabaret 0, paperstar 0,
watch 0, parade 0, fireworks 0; soundcheck 1 pair of 11 px (`show_soundcheck` glow shader against `boardwalk_circuit`, 13 mm,
at 90.4, 5.2, -1.25) that the first run did not show: left, not examined.

## Measured and clean

* H1: every ride started and ridden to its end. Camera never inside scenery except where listed below, no jump larger
  than 4 m (the only jumps are the step-off at the end), player is put back exactly where they boarded
  (distance 0.00 on all rides). Rides ridden: coaster (81 s), ferris (113 s), boat both choices (129 s), carousel all
  three choices (80 s), swing ship both choices (77 s), manor (109 s; the camera goes to a pocket at y -418 and back).
* The camera hits named `Mesh/Mesh:ShaderMaterial` and `Group/Mesh:MeshBasicMaterial` in the probe are glow halos and the
  manor's pocket set, not scenery.
* H3: stalls, shops, games, dates and photos: all have 0.7 m or more of room round the mark except the marks that
  stand inside their own furniture on purpose (STAMP posts, date benches, swan_step). Pictures of eight of them
  (swan_step, last_sun, riot_wear, high striker, hush_garden, excuses_shadow, wig_crown, sirens_kiss) show them dressed.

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
* Hub (parade): the route is two lanes 4.4 m apart (x = +2.2 northbound, x = -2.2 southbound). At s = 20 to 30 and
  172 to 186 (z 56 to 46, y 3 to 4) the 5 m top of a float is 0.3 to 0.5 m from `ashlar_hub` at lateral +1.9; the bearers'
  kerb line (lateral 3.05 right) is inside a collider along most of the street (`kerb1 blocked` at 40 of 108 samples).
  Not changed: it is the hub's path and colliders.

## Tool notes

* `qa.sh eval` loses output over a pipe when it is long (process.exit before stdout is flushed): `shoot.py` redirects to a file.
* The shared qa browser (port 9351) was down for 40 minutes; I ran my own on port 9361 (`NK_QA_CDP`).
