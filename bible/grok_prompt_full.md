You are the head writer for a fictional theme park in a video-game style web demo. Read the brief below and write the park bible. Do not use any tools; reply with the document only, as Markdown.

Audience: adults. Tone: witty, glamorous, flirtatious and romantic like a cabaret or a romance visual novel. NOT sexually explicit: no sex acts, no nudity, no graphic talk. Every character is an adult (give each an age between 24 and 34, as a performer persona). Consent is part of the charm.

Write:
1. Park lore (short), the Velvet Rope Code (guest rules), park currency name, a PA-announcer voice with 12 announcements.
2. The five headline mascots: name, title, age, zone, personality, speech quirks, a voice-casting note (pitch, pace, accent flavour), likes/dislikes, signature move, merch.
3. For each zone: 2 rides or attractions, 2 shops, 3 food/drink stalls with 3 menu items each and prices, 1 show with a showtime, 5 bits of signage copy.
4. The supporting cast: one paragraph each, with a poster tagline.

Keep it under 2500 words, concrete and specific.

--- BRIEF ---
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
