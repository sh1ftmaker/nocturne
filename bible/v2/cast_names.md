# Cast names

The cast was renamed on 2026-12-10 to Scheme A below (given name plus house name). The table that drives the
rename is `tools/cast_names.json`; `python3 tools/rename_cast.py tools/cast_names.json --write` applies it to
all display text, and editing the right-hand sides swaps to another set. Code ids did not change.

| id | was | now | called |
|---|---|---|---|
| knight | Dame Aurelia Voss | Dame Solina Varrow | Solina |
| roxy | Roxy Riot | Fenna Rask | Fenna |
| witch | Carmine Rue | Delyth Glynn | Delyth |
| pirate | Captain Nyra Keel | Captain Nima Corsen | Nima |
| princess | Princess Rosalind Bellefleur (Rosa) | Princess Marcella Rosemere | Marci |
| valkyrie | Tamsin Ardent | Revna Harth | Revna |
| darkness | Willa Dane | Orla Calder | Orla |

Venues: Varrow & Vow, Glynn's Ring Toss, Rask Wear, Corsen & Compass, Corsen's Locker.

The six cast posters in `web/assets/art/` still have the former names painted in; `retitled()` in
`web/src/modules/signs.js` lays a title plate over them at load. Redraw the art to remove that patch.

---

Grok's three proposals, as written:

## Scheme A
Classic high fantasy: a given name with French, Welsh, or Norse roots, plus a house name.

1. Knight: **Dame Solina Varrow** — Sol — gilded duel vow
2. Roxy: **Headliner Fenna Rask** — Fen — loud daring spark
3. Witch: **High Hex Delyth Glynn** — Delyth — dry crimson fortune
4. Pirate: **Captain Nima Corsen** — Nima — teal tide charm
5. Princess: **Princess Marcella Rosemere** — Marci — pink revue crown
6. Valkyrie: **Guildblade Revna Harth** — Revna — scarlet quiet blade
7. Darkness: **Vigil Orla Calder** — Orla — lone amber road

Venues: **Varrow and Vow**. **Glynn Ring Toss**. **Rask Wear**. **Corsen and Compass**.

## Scheme B
Saga style: a given name plus an epithet she earned, as a compound or an "of the" kenning.

1. Knight: **Dame Coris Goldmantle** — Cor — playful losing duel
2. Roxy: **Headliner Bex Neonmile** — Bex — loud pink voltage
3. Witch: **High Hex Vela Moonwick** — Vela — wicked fortune hush
4. Pirate: **Captain Tova of the Red Wake** — Tova — charming crimson wake
5. Princess: **Princess Galina Roseveil** — Gali — blush command encore
6. Valkyrie: **Guildblade Hessa Ironlamp** — Hessa — deadpan scarlet watch
7. Darkness: **Vigil Kestrel Amberwatch** — Kestrel — roving orange oath

Venues: **Goldmantle and Vow**. **Moonwick Ring Toss**. **Neonmile Wear**. **Red Wake and Compass**.

## Scheme C
Marquee surnames: a plain first name plus one real English word from her act, built to be shouted over a crowd.

1. Knight: **Dame Velin Dare** — Vel — gilded yielding duel
2. Roxy: **Headliner Dexi Volt** — Dex — neon guitar dare
3. Witch: **High Hex Onda Plume** — Onda — wide hat omen
4. Pirate: **Captain Bria Strand** — Bria — lagoon smile theft
5. Princess: **Princess Zuri Encore** — Zuri — pink self spotlight
6. Valkyrie: **Guildblade Wynn Glaive** — Wynn — flat red duty
7. Darkness: **Vigil Lark March** — Lark — road without post

Venues: **Dare and Vow**. **Plume Ring Toss**. **Volt Wear**. **Strand and Compass**.

Marci, Gali, and Zuri are the names those three use when they speak of themselves.
