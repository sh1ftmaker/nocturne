// Fallback park data (used when web/data/park.json is missing or partial) and the lists of expected marks.
// The fallback mirrors park.json; park.json wins wherever it has a value (play/common.js merge).

const slug = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
  .replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');

const items = (list) => list.map(([name, price, icon, desc, id]) => ({ id: id || slug(name), name, price, icon, desc }));
const place = (name, zone, blurb, list) => ({ name, zone, blurb, items: items(list) });

import { newcomerOf as postOf } from '../people/vrmCast.js';

export const MASCOTS = {
  knight: { name: 'Dame Solina Varrow', short: 'Solina', zone: 'court', color: '#e8c35a' },
  roxy: { name: 'Fenna Rask', short: 'Fenna', zone: 'circuit', color: '#ff4fb4' },
  witch: { name: 'Delyth Glynn', short: 'Delyth', zone: 'hexwood', color: '#a566e0' },
  pirate: { name: 'Captain Nima Corsen', short: 'Nima', zone: 'lagoon', color: '#2fc4c9' },
  princess: { name: 'Princess Marcella Rosemere', short: 'Marci', zone: 'revue', color: '#f6a5c0' },
  valkyrie: { name: 'Revna Harth', short: 'Revna', zone: 'court', color: '#d2452f' },
};

for (const id of Object.keys(MASCOTS)) { const her = postOf(id); if (her) Object.assign(MASCOTS[id], { name: her.name, short: her.short, color: her.color }); }

export const FALLBACK = {
  currency: 'Glimmers',
  zones: {
    hub: { name: 'The Promise', tagline: 'The plaza and the fountain. Five arches lead to five lands.' },
    court: { name: 'The Gilded Court', tagline: 'The castle on the hill. Solina and Revna are on the steps.' },
    hexwood: { name: 'Hexwood Carnival', tagline: 'A carnival in the woods. Delyth runs the wheel and the ring toss.' },
    circuit: { name: 'Velvet Circuit', tagline: 'Arcades, neon and a coaster. Fenna plays the stage.' },
    lagoon: { name: "Siren's Lagoon", tagline: 'Boats, a waterfall and a pirate ship. Nima runs all of it.' },
    revue: { name: 'The Velvet Revue', tagline: 'An open-air theatre. Marci stars in the show.' },
  },
  shops: {
    first_glance: place('First Glance', 'hub', 'Maps, passport covers and camera charms, just inside the gate.', [
      ['Gilt-Edged Park Map', 6, '🗺️', 'A folding map of the plaza and five lands.', 'park_map'],
      ['Plum Passport Cover', 9, '📔', 'A plum velvet cover for your Night Passport.', 'passport_cover'],
      ['Camera Charm', 7, '📸', 'A tiny toy camera on a ribbon.'],
    ]),
    exchange: place('The Exchange of Glances', 'hub', 'Ribbons, earplugs and keepsake coins.', [
      ['Spare Wrist Ribbon', 5, '🎀', 'A violet ribbon with a gold clasp.', 'spare_ribbon'],
      ['Velvet Earplugs', 3, '🎧', "For the fireworks and Fenna's soundcheck."],
      ['Promise Keepsake Coin', 10, '🪙', 'A violet glass coin with gold leaf.', 'promise_coin'],
    ]),
    armoury: place('Armoury Atelier', 'court', "Ribbon clips, half-capes and soft gauntlets, all in Solina's style.", [
      ['Solina Ribbon Clip', 8, '🎀', 'A red silk ribbon, tied the way Solina ties hers.', 'ribbon_clip'],
      ['Red Half-Cape', 28, '🧣', 'A short red cape. It swishes.', 'half_cape'],
      ['Silk Gauntlet', 18, '🧤', 'A soft foam glove covered in silk.', 'foam_gauntlet'],
    ]),
    voss_vow: place('Varrow & Vow', 'court', 'Cards, sealing wax and pens, for writing to someone.', [
      ['Blank Oath Card', 4, '💌', 'One blank card. Write a promise on it.', 'oath_card'],
      ['Red Sealing Wax', 7, '🕯️', 'A stick of red wax with a small stamp.', 'sealing_wax'],
      ['Encore Fountain Pen', 22, '🖋️', 'A fountain pen with a gold nib and violet ink.', 'encore_pen'],
    ]),
    filigree_brim: place('Filigree & Brim', 'hexwood', 'Hats, pins and umbrellas. Delyth buys her hats here.', [
      ['Miniature Witch Hat', 16, '🎩', 'A small purple witch hat with gold trim.', 'mini_hat'],
      ['Defendant Pin', 6, '📌', 'A small enamel pin from Hexwood.'],
      ['Hat-Safe Umbrella', 20, '☂️', 'An extra wide umbrella. It fits over a big hat.', 'moon_umbrella'],
    ]),
    charm_cabinet: place('The Charm Cabinet', 'hexwood', 'Perfume, candied violets and star ribbon.', [
      ["Perfume 'Defendant'", 24, '🧴', 'Smells of plum and woodsmoke.', 'defendant_perfume'],
      ['Candied Violets', 6, '🪻', 'Sugared violet petals in a paper box.'],
      ['Star-Ribbon Spool', 8, '🌟', 'A metre of paper stars on a spool.', 'star_spool'],
    ]),
    riot_wear: place('Rask Wear', 'circuit', "Jackets, goggles and setlists. It's Fenna's merch stand.", [
      ['Studded Rask Jacket', 40, '🧥', 'A black studded jacket with a pink lining.', 'riot_jacket'],
      ['Replica Goggles', 18, '🥽', "A copy of Fenna's goggles. One size.", 'goggle_replica'],
      ['Printed Setlist', 5, '📄', "Tonight's song list, printed on card.", 'setlist_card'],
    ]),
    cartridge_heart: place('Cartridge Heart', 'circuit', 'Pins, game tokens and posters.', [
      ['Pixel Heart Pin', 5, '💗', 'A bright pink pixel heart pin.', 'heart_pin'],
      ['Rhythm Token', 4, '🎵', 'A souvenir token from the Downbeat machine.'],
      ['Poster and Tube', 12, '🖼️', 'A poster of whichever mascot you like best.', 'poster_tube'],
    ]),
    keel_compass: place('Corsen & Compass', 'lagoon', 'Charts, toy telescopes and gold coat buttons.', [
      ['Lagoon Chart', 8, '🧭', 'A map of the lagoon, the waterfall and the ship.'],
      ['Toy Telescope', 14, '🔭', 'A small brass telescope. It works.'],
      ['Coat-Button Studs', 11, '🔘', "Gold anchor buttons, the same as on Nima's coat.", 'button_studs'],
    ]),
    pearl_counter: place('Pearl Counter', 'lagoon', 'Resin pearls, glass pebbles and souvenir passes.', [
      ['Resin Pearl Drop', 13, '🦪', 'A resin pearl on a chain.', 'resin_pearl'],
      ['Tide-Glass Pebble', 5, '🫧', 'A smooth turquoise glass pebble.', 'tide_glass'],
      ['Night Watch Pass', 9, '🎟️', "A souvenir pass with Nima's signature on it.", 'watch_pass'],
    ]),
    wig_crown: place('Wig & Crown', 'revue', 'Crown combs, programme covers and candy tins.', [
      ['Little Crown Comb', 15, '👑', 'A small rhinestone crown on a comb.', 'crown_comb'],
      ['Programme Cover', 8, '📕', 'A pink cover for your show programme.'],
      ['Lash-Case Candy Tin', 6, '🍬', 'A tin of strawberry sweets.', 'lash_tin'],
    ]),
    encore_perfume: place('Encore Perfume', 'revue', 'Three scents, named Overture, Intermission and Taxi.', [
      ['Overture', 22, '🌸', 'Pink pepper, bright and sharp.', 'scent_overture'],
      ['Intermission', 22, '🍊', 'Orange peel and face powder.', 'scent_intermission'],
      ['Taxi', 18, '🚕', 'Rain and leather seats.', 'scent_taxi'],
    ]),
  },
  stalls: {
    gate_cup: place('Gate Cup', 'hub', 'Hot drinks to carry up the lantern street.', [
      ['Twilight Cocoa', 4, '☕', 'Dark cocoa with violet cream on top.'],
      ['Violet Fizz', 4, '🥤', 'A sparkling violet soda. Very sweet.'],
      ['Almond Cloud', 3, '🥛', 'Steamed almond milk, hot and light.'],
    ]),
    banner_crepe: place('Banner Crêpe', 'hub', 'Fresh crêpes, folded so you can eat while you walk.', [
      ['Lemon-Sugar Crêpe', 6, '🥞', 'Lemon and sugar. Messy to eat.'],
      ['Rose-Butter Crêpe', 7, '🌹', 'Butter, rose syrup and gold sugar.'],
      ['Plain and Perfect', 5, '🫓', 'No filling. Just a good crêpe.', 'plain_crepe'],
    ]),
    last_sun: place('The Last Sun', 'hub', 'Orange candy, spiced nuts and sparkling apple.', [
      ['Orange-Peel Candy', 3, '🍊', 'A hard candy twist of orange peel.', 'orange_candy'],
      ['Warm Spice Nuts', 4, '🥜', 'Warm spiced nuts in a paper cone.', 'spice_nuts'],
      ['Sparkling Apple', 5, '🍎', 'Sparkling apple juice in a stemmed glass. No alcohol.'],
    ]),
    marble_kiosk: place('Marble Kiosk', 'court', 'Tarts, cocoa and almonds from a marble counter. Revna eats here.', [
      ['Gilded Pear Tart', 7, '🥧', 'Sliced pear on butter pastry with gold leaf.', 'pear_tart'],
      ["Knight's Cocoa", 5, '☕', 'Cocoa with a sugar shield on top.', 'knights_cocoa'],
      ['Honeyed Almonds', 4, '🍯', 'Sticky honeyed almonds in a cone. Good for sharing.', 'honey_almonds'],
    ]),
    swan_step: place('Swan Step', 'court', 'Macarons, biscuits and sparkling cider by the stair.', [
      ['Rose Macaron Trio', 8, '🍬', 'Three pink macarons. Hard to share fairly.', 'macaron_trio'],
      ['The Toast', 9, '🥂', 'A glass of sparkling cider. No alcohol.'],
      ['White Lance Biscuit', 6, '🥖', 'A long iced biscuit. Snap it in two.', 'lance_biscuit'],
    ]),
    fountain_cups: place('Fountain Cups', 'court', 'Cold drinks and gold shortbread.', [
      ['Violet Lemonade', 5, '🍋', 'Violet lemonade. Squeeze the lemon and it turns pink.'],
      ['Gold-Dust Shortbread', 4, '🍪', 'Crumbly shortbread dusted with edible gold.', 'gold_shortbread'],
      ['Bergamot Cup', 4, '🍵', 'A cup of hot bergamot tea.'],
    ]),
    candy_hex: place('Candy Hex', 'hexwood', "Sour, salty and chewy sweets. Delyth's favourite stall.", [
      ['Sour Ribbon Apple', 6, '🍏', 'A sharp apple wrapped in a candy ribbon.', 'ribbon_apple'],
      ['Salted Caramel Hex', 5, '🍮', 'Salted caramel. Delyth always orders this.', 'caramel_hex'],
      ['Violet Toffee', 4, '🍬', 'Chewy violet toffee. Hard to talk through.'],
    ]),
    madams_pour: place("Madam's Pour", 'hexwood', 'Warm spiced drinks and cold brew. No alcohol.', [
      ['Spiced Pear', 5, '🍐', 'Hot pear cider with clove. No alcohol.'],
      ['Midnight Oil', 5, '☕', 'Slow cold brew coffee, very black.'],
      ['Hot Blackcurrant', 4, '🫖', 'Hot blackcurrant, deep purple.'],
    ]),
    ring_rind: place('Ring & Rind', 'hexwood', 'Orange cake and floats, next to the ring toss.', [
      ['Orange Cake Bite', 5, '🍰', 'A soft bite of orange cake.', 'orange_cake'],
      ['Candied Peel', 3, '🍊', 'Sugared strips of orange peel.'],
      ['Cream Soda Float', 6, '🍨', 'Cream soda with a scoop of ice cream.', 'soda_float'],
    ]),
    love_byte: place('Love Byte Cafe', 'circuit', "Glowing drinks and strawberry shortcake. Fenna's usually outside.", [
      ['Neon Latte', 6, '☕', 'A latte in a glowing cup with a foam heart.'],
      ['Heartbeat Shortcake', 7, '🍰', 'A tall stack of strawberries and cream.'],
      ['Electric Citrus', 6, '🍹', 'Very fizzy citrus soda.'],
    ]),
    amp_sugar: place('Amp Sugar', 'circuit', 'Sour straps, popping candy and pretzels.', [
      ['Sour Strap Bouquet', 4, '💐', "A bunch of sour straps. Fenna's favourite.", 'sour_bouquet'],
      ['Popping Peach', 5, '🍑', 'Peach ice with popping candy on top.'],
      ["Pretzel 'The Riff'", 5, '🥨', 'A big salted pretzel twist.', 'riff_pretzel'],
    ]),
    noodles: place('Afterparty Noodles', 'circuit', 'Hot noodle bowls for after the show.', [
      ['Chili Night Noodles', 9, '🍜', 'Spicy noodles. Hot enough to steam up your glasses.', 'chili_noodles'],
      ['Sesame Cucumber', 4, '🥒', 'Cold cucumber with sesame. Good after the chili.'],
      ['Iced Barley', 4, '🧋', 'Toasted barley tea over ice.'],
    ]),
    sirens_kiss: place("The Siren's Kiss", 'lagoon', 'Sweet things by the waterfall. Nima eats here.', [
      ['Citrus Kiss Cup', 6, '🍹', 'A tart citrus drink with a sugar rim.', 'citrus_kiss'],
      ['Salted Chocolate Shell', 7, '🐚', 'A dark chocolate shell with sea salt.', 'chocolate_shell'],
      ['Grilled Peach Skewer', 8, '🍑', 'Grilled peach on a skewer. Big enough for two.', 'peach_skewer'],
    ]),
    dock_salt: place('Dock Salt', 'lagoon', 'Fries and cold drinks on the dock.', [
      ['Fries in a Paper Boat', 5, '🍟', 'Fries in a paper boat. Eat them fast.', 'boat_fries'],
      ['Lemon Aioli', 2, '🍋', 'Lemon aioli for dipping fries.'],
      ['Cucumber Cooler', 4, '🥒', 'A cold cucumber drink.'],
    ]),
    tideglass: place('Tideglass', 'lagoon', 'Sparkling yuzu, a warm toddy and shortbread.', [
      ['Sparkling Yuzu', 6, '🫧', 'Fizzy yuzu in a blue glass.'],
      ['Story Toddy', 7, '🍵', 'A warm citrus toddy. No alcohol.'],
      ['Shortbread Compass', 4, '🧭', 'Shortbread shaped as a compass.', 'compass_shortbread'],
    ]),
    stage_door: place('Stage Door Supper', 'revue', 'Small plates to eat between songs.', [
      ['Smoked Salmon Blin', 9, '🥞', 'A small pancake with smoked salmon and dill.', 'salmon_blin'],
      ['Cucumber Ribbon', 5, '🥒', 'Thin ribbons of cold cucumber.'],
      ['Matinee Cider', 8, '🥂', 'Sparkling golden cider. No alcohol.'],
    ]),
    powder_sweet: place('Powder Sweet', 'revue', "Pink pastries and sorbet. Marci's favourite stall.", [
      ['Rose Cream Puff', 6, '🧁', "A rose cream puff. Marci's favourite.", 'rose_puff'],
      ['Pistachio Chocolate', 4, '🍫', 'Dark chocolate with a pistachio in the middle.'],
      ['Champagne Sorbet', 5, '🍧', 'Fizzy sorbet. No alcohol.'],
    ]),
    orange_peel: place('Orange Peel Bar', 'revue', 'Orange spritz and cold tea by the marquee.', [
      ['Peel Spritz', 6, '🍊', 'A bitter orange spritz. No alcohol.'],
      ["Cold Tea 'Notes'", 4, '🧊', "Plain cold tea. It's what the singers drink."],
      ['Dark Chocolate Coin', 3, '🍫', 'A dark chocolate coin. It melts in your pocket.', 'chocolate_coin'],
    ]),
  },
  rides: {
    carousel: { name: 'Oath Carousel', zone: 'court', blurb: 'Twelve white horses. Slow enough to hold hands across the gap.' },
    ferris: { name: 'The Violet Wheel', zone: 'hexwood', blurb: 'A slow wheel with gondolas for two. It stops at the top.' },
    manor: { name: 'Manor of Maybe', zone: 'hexwood', blurb: 'A haunted ride with three frights. Each has a door marked SKIP.' },
    coaster: { name: 'Heartbreaker Express', zone: 'circuit', blurb: 'A launch coaster over the rooftops, with one big drop.' },
    boat: { name: 'Stolen Tide', zone: 'lagoon', blurb: 'A slow rowing boat for two, past the waterfall and the ship.' },
    swingship: { name: 'The Crimson Excuse', zone: 'lagoon', blurb: 'A swinging pirate ship. The front row swings highest.' },
  },
  games: {
    wish: { name: 'Fountain of Small Oaths', zone: 'hub', price: 1, blurb: 'Throw a Glimmer at the target in the water and make a wish.' },
    ringtoss: { name: "Glynn's Ring Toss", zone: 'hexwood', price: 4, blurb: 'Throw three rings at a row of hats. Delyth watches.' },
    highstriker: { name: 'The Swooning Bell', zone: 'hexwood', price: 4, blurb: 'Swing the mallet and ring the bell. Timing beats strength.' },
    claw: { name: 'Heart Claw', zone: 'circuit', price: 5, blurb: 'A claw machine full of plush hearts.' },
    rhythm: { name: 'Downbeat', zone: 'circuit', price: 5, blurb: 'Hit the lights in time. Fenna has the high score.' },
    cannon: { name: 'Broadside of Roses', zone: 'lagoon', price: 4, blurb: 'Fire soft roses from a cannon at floating targets.' },
  },
  shows: {
    soundcheck: { name: 'Soundcheck for One City', zone: 'circuit', blurb: 'Fenna warms up on the Circuit stage. One guest picks the key.', duration: 75 },
    changing: { name: 'Changing of the Charm', zone: 'court', blurb: 'Solina gives three volunteers a paper order each on the castle steps.', duration: 55 },
    paperstar: { name: 'Paper Star Reading', zone: 'hexwood', blurb: 'Delyth reads three fortunes off paper stars on the manor lawn.', duration: 55 },
    watch: { name: 'Watch, If You Please', zone: 'lagoon', blurb: 'Nima shows off the waterfall and her ship, and bows if you wave.', duration: 55 },
    cabaret: { name: 'One More Bow', zone: 'revue', blurb: "Marci's cabaret. Three songs, and one guest joins her for the last.", duration: 80 },
    parade: { name: 'The Lantern Parade', zone: 'hub', blurb: 'All six walk the ring road with lanterns. Wave at them.', duration: 105 },
    fireworks: { name: 'Fireworks in the Key of Gold', zone: 'court', blurb: 'The finale, fired from behind the castle. Best seen from the steps.', duration: 55 },
  },
  quests: [
    { id: 'grand_tour', title: 'The Six-Stamp Tour', desc: 'Stamp your passport in all six districts.', type: 'stamp', target: 'zone', count: 6, reward: 40 },
    { id: 'meet_company', title: 'Meet All Six', desc: 'Say hello to all six mascots.', type: 'stamp', target: 'mascot', count: 6, reward: 30 },
    { id: 'curtain_call', title: 'Three Shows', desc: 'Watch three different shows.', type: 'stamp', target: 'show', count: 3, reward: 25 },
    { id: 'thrill_heart', title: 'Ride the Coaster', desc: 'Ride Heartbreaker Express. Fenna will want the front row.', type: 'ride', target: 'coaster', count: 1, reward: 15 },
    { id: 'slow_turn', title: 'Ride the Wheel', desc: 'Take one ride on the Violet Wheel.', type: 'ride', target: 'ferris', count: 1, reward: 10 },
    { id: 'quiet_water', title: 'Row the Lagoon', desc: 'Take the Stolen Tide boat across the lagoon.', type: 'ride', target: 'boat', count: 1, reward: 10 },
    { id: 'make_a_wish', title: 'Make a Wish', desc: 'Throw a Glimmer in the fountain and make a wish.', type: 'game', target: 'wish', count: 1, reward: 5 },
    { id: 'near_miss', title: 'Try the Ring Toss', desc: "Play Glynn's Ring Toss. You don't have to win.", type: 'game', target: 'ringtoss', count: 1, reward: 10 },
    { id: 'arcade_night', title: 'Play Downbeat', desc: 'Play Downbeat in Velvet Circuit. Fenna will watch.', type: 'game', target: 'rhythm', count: 1, reward: 10 },
    { id: 'sweet_tooth', title: "Marci's Rose Cream Puff", desc: "Buy a Rose Cream Puff. It's Marci's favourite.", type: 'item', target: 'rose_puff', count: 1, reward: 8 },
    { id: 'ribbon_bearer', title: 'Buy a Ribbon Clip', desc: 'Buy a Solina Ribbon Clip from the Armoury Atelier.', type: 'item', target: 'ribbon_clip', count: 1, reward: 10 },
    { id: 'knight_favour', title: 'Get to Know Solina', desc: 'Reach 25 affection with Dame Solina.', type: 'affection', target: 'knight', count: 25, reward: 20 },
    { id: 'riot_favour', title: 'Get to Know Fenna', desc: 'Reach 25 affection with Fenna.', type: 'affection', target: 'roxy', count: 25, reward: 20 },
    { id: 'witch_favour', title: 'Get to Know Delyth', desc: 'Reach 25 affection with Delyth.', type: 'affection', target: 'witch', count: 25, reward: 20 },
    { id: 'pirate_favour', title: 'Get to Know Nima', desc: 'Reach 25 affection with Captain Nima.', type: 'affection', target: 'pirate', count: 25, reward: 20 },
    { id: 'princess_favour', title: 'Get to Know Marci', desc: 'Reach 25 affection with Princess Marcella.', type: 'affection', target: 'princess', count: 25, reward: 20 },
    { id: 'guild_favour', title: 'Get to Know Revna', desc: 'Reach 25 affection with Revna.', type: 'affection', target: 'valkyrie', count: 25, reward: 20 },
    { id: 'devoted', title: "Somebody's Favourite", desc: 'Reach 85 affection with any one mascot.', type: 'affection', target: 'any', count: 85, reward: 60 },
  ],
};

// The marks the park's tables expect of the lands, by kind (the lists journal, quests and map walk through).
// They hold no positions: where a thing stands is the land's mark and nothing else. Looking one up here means
// the manifest has no such mark (play/common.js spot() asks only then), so it says so once and answers null:
// the thing is simply left out until a land places it.
const warned = new Set();
const ids = (kind, list) => new Proxy(Object.fromEntries(list.split(' ').map((id) => [id, null])), {
  get(target, id) {
    if (typeof id === 'string' && id in target && !warned.has(`${kind}:${id}`)) {
      warned.add(`${kind}:${id}`);
      console.warn(`[park] no ${kind} mark "${id}" in the lands' data: it is left out (no fallback position)`);
    }
    return null;
  },
});
export const SPOTS = {
  GAME: ids('GAME', 'wish ringtoss highstriker claw rhythm cannon'),
  SHOP: ids('SHOP', 'first_glance exchange armoury voss_vow filigree_brim charm_cabinet riot_wear cartridge_heart '
    + 'keel_compass pearl_counter wig_crown encore_perfume'),
  STALL: ids('STALL', 'gate_cup banner_crepe last_sun marble_kiosk swan_step fountain_cups candy_hex madams_pour ring_rind '
    + 'love_byte amp_sugar noodles sirens_kiss dock_salt tideglass stage_door powder_sweet orange_peel'),
  STAMP: ids('STAMP', 'hub court hexwood circuit lagoon revue'),
  MASCOT: ids('MASCOT', 'knight witch roxy pirate princess valkyrie'),
  RIDE: ids('RIDE', 'carousel ferris manor coaster boat swingship'),
  SHOW: ids('SHOW', 'soundcheck changing paperstar watch cabaret parade fireworks'),
};
