# NOCTURNE, the City of Enchantment — creative and technical brief

## The pitch
An adults-only (21+) night-time theme park. Its stars are oversized anime-girl plushie mascots
(big sculpted anime heads, soft fleece "skin", real fabric costumes) who flirt with, court and
charm adult guests. Tone: glamorous, playful, theatrical, romantic. A burlesque-cabaret wink,
never explicit. Every character and every guest is an adult. Every mascot respects a "no" and
every interaction is consensual (park rule: the Velvet Rope Code).

## Visual direction (from the user's reference art)
- Perpetual twilight: violet-blue sky, warm gold lantern light, magenta neon.
- Gilded wrought-iron arches, hanging purple banners with gold emblems, wisteria and blossom,
  cobblestone that reflects light, a floodlit fairytale castle on a hill, a central fountain
  with a golden winged statue.
- Zones seen in the art: entrance plaza with signpost, The Gilded Court (white marble and gold,
  "Adults Only" banners), Hexwood Carnival (gothic carnival, haunted manor, ferris wheel,
  ring toss booth), Velvet Circuit (neon arcade district, "Heartbreaker Express" coaster,
  Love Byte Cafe), Siren's Lagoon (turquoise water, pirate ship, waterfall, waterfront
  restaurant "The Siren's Kiss"), The Velvet Revue (marquee cabaret theatre).

## The five headline mascots (these get full 3D models)
1. Blonde lady knight: huge golden side ponytail, red ribbons, white-and-gold armour, red cape.
   Home: The Gilded Court. Appears in the references more than anyone: the park's face.
2. Pink punk rockstar "Fenna Rask": spiked hot-pink hair, goggles, black leather, fishnets.
   Home: Velvet Circuit.
3. Crimson-haired witch: wide purple witch hat with gold filigree, purple gown.
   Home: Hexwood Carnival.
4. Teal-haired pirate captain: tricorn hat, crimson long coat, gold epaulettes.
   Home: Siren's Lagoon.
5. Pink princess with ringlet curls and jewelled crown, pink-and-cream ballgown (short front).
   Home: The Velvet Revue (headline performer).

Supporting cast (2D posters, billboards, merch and mentions only): the succubus Luna Vex,
a navy-blue-haired station captain, a purple-haired mad scientist, a silver-haired vampire
hostess, a white-and-gold celestial queen.

## The demo (web, runs locally in a desktop browser)
Walk the park; meet and be courted by the five mascots (branching voiced dialogue, affection
meter, keepsakes); ride a coaster, a ferris wheel and a lagoon boat; play ring toss and other
booths; visit shops and food stalls; watch a cabaret show, a lantern parade and fireworks;
take a selfie photo with a mascot; park map, showtimes, passport stamps.

## Production constraints
- Park geometry is authored in Blender 5.3 by Python scripts and exported to glTF.
- Web runtime: three.js. No server logic; static files.
- The five mascots: reference art from Gemini image generation, then Tripo (quad topology,
  textured, rigged). Tripo credits are precious: one good pass each.
- Guests are simple, faceless, indistinct low-poly people modelled in Blender.
- Machine: Apple M5, 24 GB.
