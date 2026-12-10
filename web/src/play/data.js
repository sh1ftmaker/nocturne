// Fallback park data (used when web/data/park.json is missing or partial) and layout fallbacks.
// Menus follow the park bible.

const slug = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
  .replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');

const items = (list) => list.map(([name, price, icon, desc]) => ({ id: slug(name), name, price, icon, desc }));
const place = (name, zone, blurb, list) => ({ name, zone, blurb, items: items(list) });

export const MASCOTS = {
  knight: { name: 'Dame Solina Varrow', short: 'Solina', zone: 'court', color: '#e8c35a' },
  roxy: { name: 'Fenna Rask', short: 'Fenna', zone: 'circuit', color: '#ff4fb4' },
  witch: { name: 'Delyth Glynn', short: 'Delyth', zone: 'hexwood', color: '#a566e0' },
  pirate: { name: 'Captain Nima Corsen', short: 'Nima', zone: 'lagoon', color: '#2fc4c9' },
  princess: { name: 'Princess Marcella Rosemere', short: 'Marci', zone: 'revue', color: '#f6a5c0' },
  valkyrie: { name: 'Revna Harth', short: 'Revna', zone: 'court', color: '#d2452f' },
};

export const FALLBACK = {
  currency: 'Glimmers',
  zones: {
    hub: { name: 'Entrance Plaza', tagline: 'Six banners up. Each one waits on your yes.' },
    court: { name: 'The Gilded Court', tagline: 'Bow if it amuses you. A clean no outranks it.' },
    hexwood: { name: 'Hexwood Carnival', tagline: 'This manor haunts you with better options.' },
    circuit: { name: 'Velvet Circuit', tagline: 'Hold on. Mean it. The neon files a report.' },
    lagoon: { name: "Siren's Lagoon", tagline: 'Come aboard is a question. Answer richly.' },
    revue: { name: 'The Velvet Revue', tagline: 'Watching is the whole ticket. Blushing is free.' },
  },
  shops: {
    first_glance: place('First Glance', 'hub', 'Arrive looking accidental. Maps, passport covers and charms know you meant it.', [
      ['Illuminated Map', 6, '🗺️', 'Every lamp in the park, gilded.'],
      ['Passport Cover', 9, '📕', 'Plum velvet with a gold Promise.'],
      ['Camera Charm', 7, '📷', 'A tiny lens on a ribbon. Point it only where someone wanted to be seen.']]),
    exchange: place('The Exchange of Glances', 'hub', 'Spare ribbons, velvet earplugs, and mercy in a size you can pocket.', [
      ['Spare Wrist Ribbon', 4, '🎀', 'Gold-clasped violet. For the moment your wrist runs out of plan.'],
      ['Velvet Earplugs', 3, '🌙', 'Fireworks, soundchecks, compliments with a horn section. Velvet wins.']]),
    armoury: place('Armoury Atelier', 'court', 'Ribbon clips, half-capes, silk-and-foam gauntlets: armour that knows the dance.', [
      ['Red Ribbon Clip', 6, '🎀', "Solina's red."],
      ['Silk-and-Foam Gauntlet', 14, '🧤', 'For open-palm offers.'],
      ['Gauntlet Pin', 8, '📌', 'Gold, very small, very brave.']]),
    voss_vow: place('Varrow & Vow', 'court', 'Varrow & Vow stocks oath cards, sealing wax and pens for promises with a spine.', [
      ['Oath Card', 4, '💌', 'Blank, for a vow of one song.'],
      ['Red Sealing Wax', 6, '🕯️', 'Red wax, stamped with a tiny lance. Even a grocery list leaves in triumph.'],
      ['Encore Fountain Pen', 16, '🖋️', 'Gold nib, violet ink. Love letters prefer their second draft in this.']]),
    filigree_brim: place('Filigree & Brim', 'hexwood', 'Hats, pins, umbrellas with perfect manners. No brim gets knocked. Ever.', [
      ['Miniature Hat', 10, '🎩', 'Gold filigree, thimble sized.'],
      ['Defendant Pin', 6, '📌', 'Wear the pin and plead charming. The bench is already smiling.'],
      ['Hat-Safe Umbrella', 15, '☂️', 'Extra wide. Built for brims, and for opinions that also take up weather.']]),
    charm_cabinet: place('The Charm Cabinet', 'hexwood', 'Perfume, candied violets, ribbon spun with stars. The cabinet plays favorites.', [
      ['Defendant Perfume', 18, '🧪', 'Smells like a plea of delight.'],
      ['Candied Violets', 5, '🌸', 'Sugared petals, tucked in a paper drawer like a secret with a sweet tooth.'],
      ['Fortune Slips', 3, '📜', 'All of them kind.']]),
    riot_wear: place('Rask Wear', 'circuit', 'Jackets, goggle replicas, setlists that left the green room at a run.', [
      ['FRONT ROW Stub', 4, '🎫', 'Proof you were there.'],
      ['Setlist Card', 5, '🎼', 'Signed with a lipstick R.']]),
    cartridge_heart: place('Cartridge Heart', 'circuit', 'Pins, rhythm tokens, poster tubes. Hardware for a crush still in mint condition.', [
      ['Goggle Pin', 6, '📌', 'Goggles up.'],
      ['Poster Tube', 8, '📦', 'Luna Vex, rolled with care.']]),
    keel_compass: place('Corsen & Compass', 'lagoon', 'Charts, toy telescopes, and buttons that deserted a very good coat.', [
      ['Lagoon Chart', 6, '🗺️', 'The waterfall, the ship, the long way home. Ink that admits you might linger.'],
      ['Toy Telescope', 12, '🔭', 'Aim at captains, desserts, or shooting stars. Staring is the whole instrument.'],
      ['Coat-Button Studs', 9, '🔘', 'Small gold anchors, bright enough to close a coat and pry a conversation open.']]),
    pearl_counter: place('Pearl Counter', 'lagoon', 'Resin pearls, tide-glass, passes for the night watch. Pocket the water\'s gossip.', [
      ['Resin Pearl', 8, '🦪', 'Catches turquoise light.'],
      ['Tide-Glass', 11, '🔷', 'Sea-worn and cool.'],
      ['Watch Pass', 5, '🎫', "Join Nima's watch."]]),
    wig_crown: place('Wig & Crown', 'revue', 'Combs, programme covers, candy tins dressed up as lash cases. Backstage in a bag.', [
      ['Crown Comb', 12, '👑', 'Jewelled, for ringlets.'],
      ['Programme Cover', 6, '📔', 'Rose leather-look. For evenings worth keeping flat, uncreased, and quoted.'],
      ['Lash-Case Candy Tin', 5, '🍬', 'Looks like a lash case from backstage. Tastes, rudely, of strawberry.']]),
    encore_perfume: place('Encore Perfume', 'revue', 'Overture, Intermission, Taxi. Three scents. One evening, caught at different hours.', [
      ['Overture', 14, '🧴', 'Pink pepper and anticipation. The curtain is late. You are not.'],
      ['Intermission', 14, '🧴', 'Orange peel and powder. A stolen minute, still warm from the wings.'],
      ['Taxi', 14, '🧴', 'Rain, leather seats, a lovely goodnight. The meter approves of lingering.']]),
  },
  stalls: {
    gate_cup: place('Gate Cup', 'hub', 'Warm cups for the first stroll, while the evening is still introducing itself.', [['Twilight Cocoa', 4, '☕', 'Dark cocoa under a cap of violet cream. Overdressed, and correct.'], ['Violet Fizz', 4, '🥤', 'Sparkling, floral, very forward. Violet Fizz has never heard of a soft open.'], ['Almond Cloud', 3, '🍨', 'Steamed almond milk. Light as a first compliment, and just as carefully aimed.']]),
    banner_crepe: place('Banner Crêpe', 'hub', 'Crêpes folded like little banners. Carry one and you are in the parade.', [['Lemon-Sugar Crêpe', 6, '🥞', 'Bright, crisp-edged, and hostile to graceful eating. Commit anyway.'], ['Rose-Butter Crêpe', 7, '🥞', 'Butter, rose, gold-sugar dust. It finishes like a bow held one beat too long.'], ['Plain and Perfect', 5, '🥞', 'No filling. No speech. The crêpe considers itself complete, and it is right.']]),
    last_sun: place('The Last Sun', 'hub', 'Sweets in the colour of a sunset that refused to leave and got away with it.', [['Orange-Peel Candy', 3, '🍊', 'A hard twist of orange peel. Sunlight, captured, slightly smug about it.'], ['Warm Spice Nuts', 4, '🥜', 'Warm spice nuts in a paper cone. Hold on. Both hands forget the cold.'], ['Sparkling Apple', 5, '🥂', 'Crisp bubbles in a stemmed glass. Sparkling apple, zero-proof, full of opinions.']]),
    marble_kiosk: place('Marble Kiosk', 'court', 'Courtly refreshments from a white marble counter cool enough to judge your composure.', [['Gilded Pear Tart', 7, '🥧', 'Pear in a fan, gold leaf, buttery pastry. Modesty was never on the ticket.'], ["Knight's Cocoa", 5, '☕', 'Cocoa with a sugar shield on top. Sip. Heraldry is delicious and temporary.'], ['Honeyed Almonds', 4, '🥜', 'Sticky golden almonds. Share them. Solitude makes the honey look like a scheme.']]),
    swan_step: place('Swan Step', 'court', 'Macarons and toasts beside the stair. Ascend sugared, or not at all.', [['Rose Macaron Trio', 8, '🍬', 'Three pink rounds. Yours, theirs, and the one you will negotiate like diplomats.'], ['The Toast', 9, '🥂', 'Sparkling cider, zero-proof, made for raising. The words can wobble. The glass will not.'], ['White Lance Biscuit', 6, '🍪', 'A long iced biscuit. Offer the joust. Winner takes crumbs and glory.']]),
    fountain_cups: place('Fountain Cups', 'court', 'Cool cups beside gold-dust shortbread. The shimmer is edible. Try not to gasp.', [['Violet Lemonade', 5, '🥤', 'Violet until squeezed, then pink as a blush that arrived ahead of schedule.'], ['Gold-Dust Shortbread', 4, '🍪', 'Crumbly, shimmering shortbread. One bite and your evening is visibly gilded.'], ['Bergamot Cup', 4, '🍵', 'Bergamot tea, fragrant enough to talk your pulse into a steadier tempo.']]),
    candy_hex: place('Candy Hex', 'hexwood', 'Sweets under a harmless curse. The flavour lingers. So does the grin.', [['Sour Ribbon Apple', 6, '🍎', 'Sharp apple in a candy ribbon. Sweet at a distance. Honest up close.'], ['Salted Caramel Hex', 5, '🍮', 'Delyth recommends this against bad poetry: salt, caramel, end of verse.'], ['Violet Toffee', 4, '🍬', 'Chewy violet toffee. A defendant may start a speech. They will not finish it.']]),
    madams_pour: place("Madam's Pour", 'hexwood', 'Warm pours, dark cups, every one of them zero-proof. The mood still shows up.', [['Spiced Pear', 5, '🍵', 'Hot pear cider with clove, zero-proof. Clove stays after the sip, like a well-timed aside.'], ['Midnight Oil', 5, '🥤', 'Slow cold brew, black as the manor windows at the hour worth being awake.'], ['Hot Blackcurrant', 4, '☕', 'Deep purple, hot, and comfortable as a coat you did not have to request.']]),
    ring_rind: place('Ring & Rind', 'hexwood', 'Orange things, posted by the ring toss. Near-misses dine better than champions here.', [['Orange Cake Bite', 5, '🍰', 'Zesty orange cake, tender in the middle. It consoles a near-miss without lying.'], ['Candied Peel', 3, '🍊', 'Sugared strips of orange peel. Bright, stubborn, and louder than the toss.'], ['Cream Soda Float', 6, '🍨', 'One scoop, afloat in cream-soda fizz, in no hurry to be rescued or finished.']]),
    love_byte: place('Love Byte Cafe', 'circuit', 'Neon drinks and shortcake with a pulse. Subtlety saw the menu and left.', [['Neon Latte', 6, '☕', 'Pink foam heart, glowing cup. The latte picked a side. It picked you.'], ['Heartbeat Shortcake', 7, '🍰', 'Strawberries stacked at one hundred beats a minute. The shortcake kept the count.'], ['Electric Citrus', 6, '🥤', 'Sparkling citrus with the volume up. It does not do a quiet sip.']]),
    amp_sugar: place('Amp Sugar', 'circuit', 'Sugar with the dial past sense. Around here, that counts as tuned.', [['Sour Strap Bouquet', 4, '🍭', 'Sour straps, bunched as a bouquet. It flirts by fighting back. Bring a palate.'], ['Popping Peach', 5, '🍑', 'Peach ice under crackling candy. Ignore it and it applauds itself anyway.'], ['Pretzel "The Riff"', 5, '🥨', 'Salty solo.']]),
    noodles: place('Afterparty Noodles', 'circuit', 'Steaming bowls for the hunger that only arrives once the encore is over.', [['Chili Night Noodles', 9, '🍜', 'Hot enough to steam your goggles. The chili considers that a courtesy.'], ['Sesame Cucumber', 4, '🥒', 'Cool sesame cucumber. Crunch first, relief second, chili\'s ego never.'], ['Iced Barley', 4, '🥤', 'Toasty barley tea poured over ice. A cooldown that still has something to say.']]),
    sirens_kiss: place("The Siren's Kiss", 'lagoon', 'Waterfront treats beside the falls. The mist is free. The sugar charges admission.', [['Citrus Kiss Cup', 6, '🥤', 'Tart, sunny, sealed with a sugar rim. A kiss that kept its gloves on.'], ['Salted Chocolate Shell', 7, '🍫', 'Dark chocolate in a shell, salt sparkling across it. The tide sent this one dressed.'], ['Grilled Peach Skewer', 8, '🍑', 'Charred peach, sweet at the center, on a skewer meant for two and a little rivalry.']]),
    dock_salt: place('Dock Salt', 'lagoon', 'Honest food, honest dock. No legend on the menu that the plate cannot cash.', [['Fries in a Paper Boat', 5, '🍟', 'Fries in a paper boat. Seaworthy for about four minutes. Then the tide wins.'], ['Lemon Aioli', 2, '🥣', 'First mate to any fry: lemon aioli, which the fries obey without a meeting.'], ['Cucumber Cooler', 4, '🥤', 'Cucumber cooler. Calm seas, poured. The glass means it even if you do not.']]),
    tideglass: place('Tideglass', 'lagoon', 'Sparkle, warmth, lantern light. Three conspirators. You are the fourth.', [['Sparkling Yuzu', 6, '🥂', 'Bright yuzu bubbles in blue glass. Stare through it. The lanterns stare back.'], ['Story Toddy', 7, '🍵', 'Warm citrus, zero-proof. The tall tale is on the house. The cup is the cover.'], ['Shortbread Compass', 4, '🍪', 'A shortbread compass. It points north faithfully, until you eat the heading.']]),
    stage_door: place('Stage Door Supper', 'revue', 'Little suppers sized for the pause between songs. Do not let the next number start without you.', [['Smoked Salmon Blin', 9, '🥞', 'A tiny pancake, smoked salmon, dill performing a curtsy. You may answer it.'], ['Cucumber Ribbon', 5, '🥒', 'Cucumber in ribbons. Crisp, cool, poised. The front row could take notes.'], ['Matinee Cider', 8, '🥂', 'Sparkling, golden, zero-proof. A matinee that kept the lights and lost the afternoon.']]),
    powder_sweet: place('Powder Sweet', 'revue', 'Pink confections, dusted the way a dressing table dusts a whole reputation.', [['Rose Cream Puff', 6, '🧁', 'Marci calls it a very small ballgown. The cream agrees. So should you.'], ['Pistachio Chocolate', 4, '🍫', 'Pistachio, a green jewel set in dark chocolate. Velvet with a snap.'], ['Champagne Sorbet', 5, '🍧', 'All the sparkle, none of the headache. The night stays yours, and clear.']]),
    orange_peel: place('Orange Peel Bar', 'revue', 'Zest and cold tea by the marquee. Bitter on purpose. Bright because it can be.', [['Peel Spritz', 6, '🥤', 'Bitter-orange fizz, zero-proof. Sharp at the first sip, charming by the third.'], ['Cold Tea "Notes"', 4, '🍵', 'Quiet.'], ['Dark Chocolate Coin', 3, '🪙', 'Dark chocolate coin, currency of the heart. It melts in a pocket. Spend warmly.']]),
  },
  rides: {
    carousel: { name: 'Oath Carousel', zone: 'court', blurb: 'Twelve white horses in gold barding. Press MAY I and choose the one already watching you.' },
    ferris: { name: 'The Violet Wheel', zone: 'hexwood', blurb: 'Slow lantern cabins over the whole city. The curtain closes from the inside. The skyline can wait.' },
    manor: { name: 'Manor of Maybe', zone: 'hexwood', blurb: 'Three theatrical frights, each with a gold door marked SKIP. Use it and the ghost sends thanks.' },
    coaster: { name: 'Heartbreaker Express', zone: 'circuit', blurb: 'A launch coaster over the neon roofs. Snug and comfortable? Then hold on. The drop noticed you.' },
    boat: { name: 'Stolen Tide', zone: 'lagoon', blurb: 'A slow boat past the waterfall and the crimson ship. Quiet is allowed to stay quiet. The oars can gossip.' },
    swingship: { name: 'The Crimson Excuse', zone: 'lagoon', blurb: 'A swinging ship with opinions. The front row is the boast. The middle gets called wise, and smirks.' },
  },
  games: {
    wish: { name: 'Fountain of Small Oaths', zone: 'hub', price: 1, blurb: 'Toss a glimmer and speak your wish. The Promise hears whispers and pretends to be discreet.' },
    ringtoss: { name: "Glynn's Ring Toss", zone: 'hexwood', price: 4, blurb: 'Three rings and a hat with loyalties. Near-misses delight Delyth. Walking away delights her more.' },
    highstriker: { name: 'The Swooning Bell', zone: 'hexwood', price: 5, blurb: 'Swing the mallet and make the bell sigh. Timing beats muscle. The bell has a favourite.' },
    claw: { name: 'Heart Claw', zone: 'circuit', price: 6, blurb: 'A neon claw over a pile of plush hearts. Bring your steadiest hand and your worst poker face.' },
    rhythm: { name: 'Downbeat', zone: 'circuit', price: 6, blurb: 'Hit the lights in time. Fenna approves of an honest off-beat and tells the whole band.' },
    cannon: { name: 'Broadside of Roses', zone: 'lagoon', price: 6, blurb: 'Fire soft rose cannons at floating targets. Nobody gets hurt. Several swoon, which is half the design.' },
  },
  shows: {
    soundcheck: { name: 'Soundcheck for One City', zone: 'circuit', blurb: 'Fenna Rask warms up the Circuit stage, and a guest may call the key. She treats that like fame.', duration: 60 },
    changing: { name: 'Changing of the Charm', zone: 'court', blurb: 'Dame Solina hands paper orders to three volunteers on the castle steps. The ribbons pick favourites.', duration: 55 },
    paperstar: { name: 'Paper Star Reading', zone: 'hexwood', blurb: 'Delyth Glynn reads three fortunes on the manor lawn. Revoke any from your seat. She will call the exit a classic.', duration: 50 },
    watch: { name: 'Watch, If You Please', zone: 'lagoon', blurb: 'Captain Nima names the falls, the ship, and any guest who asked to be bowed to. Attendance is shameless.', duration: 55 },
    cabaret: { name: 'One More Bow', zone: 'revue', blurb: 'Princess Marcella\'s cabaret: three songs, one willing partner, and a curtsy to all. Chandeliers take notes.', duration: 80 },
    parade: { name: 'Lantern Parade', zone: 'hub', blurb: 'The company walks the ring road behind a river of lanterns. Wave, or let them work for the applause.', duration: 110 },
    fireworks: { name: 'Fireworks in the Key of Gold', zone: 'court', blurb: 'Gold and magenta over Castle Encore. Look up. The sky rehearsed this for you.', duration: 55 },
  },
  quests: [
    { id: 'q_first_wish', title: 'A Small Oath', desc: 'Make a wish at the fountain.', type: 'game', target: 'wish', count: 1, reward: 10 },
    { id: 'q_districts', title: 'Five Banners', desc: 'Stamp your passport in all six districts.', type: 'stamp', target: 'zones', count: 6, reward: 60 },
    { id: 'q_company', title: 'Meet the Company', desc: 'Meet all the stars.', type: 'stamp', target: 'mascots', count: Object.keys(MASCOTS).length, reward: 50 },
    { id: 'q_rides', title: 'Thrill of Asking', desc: 'Ride three different rides.', type: 'ride', target: 'any', count: 3, reward: 30 },
    { id: 'q_games', title: 'Booth Darling', desc: 'Play five different booth games.', type: 'game', target: 'any', count: 5, reward: 40 },
    { id: 'q_taste', title: 'A Moving Feast', desc: 'Buy five different treats.', type: 'item', target: 'food', count: 5, reward: 25 },
    { id: 'q_shows', title: 'Front Row', desc: 'Watch three shows.', type: 'stamp', target: 'shows', count: 3, reward: 35 },
    { id: 'q_devoted', title: 'A Favourite', desc: 'Reach 50 affection with any star.', type: 'affection', target: 'any', count: 50, reward: 40 },
  ],
};

// Fallback standing spots in Blender metres [x east, y north], used only when the manifest lacks a mark.
export const SPOTS = {
  GAME: { wish: [0, -8.4], ringtoss: [-90, 8], highstriker: [-86, 36], claw: [108, -12], rhythm: [118, -12], cannon: [66, -82] },
  SHOP: {
    first_glance: [-17, -112], exchange: [17, -112], armoury: [-22, 74], voss_vow: [22, 74],
    filigree_brim: [-76, 40], charm_cabinet: [-76, 52], riot_wear: [76, 38], cartridge_heart: [100, -20],
    keel_compass: [52, -66], pearl_counter: [56, -78], wig_crown: [-60, -70], encore_perfume: [-70, -82],
  },
  STALL: {
    gate_cup: [-18, -124], banner_crepe: [18, -124], last_sun: [10, -98],
    marble_kiosk: [-30, 80], swan_step: [-30, 92], fountain_cups: [12, 74],
    candy_hex: [-74, 2], madams_pour: [-80, -14], ring_rind: [-96, 12],
    love_byte: [86, -12], amp_sugar: [80, 6], noodles: [92, 2],
    sirens_kiss: [66, -66], dock_salt: [70, -100], tideglass: [80, -52],
    stage_door: [-54, -62], powder_sweet: [-76, -60], orange_peel: [-90, -66],
  },
  STAMP: { hub: [8, -108], court: [-8, 70], hexwood: [-78, 14], circuit: [78, 18], lagoon: [58, -62], revue: [-62, -62] },
  MASCOT: { knight: [0, 72], witch: [-82, 22], roxy: [82, 24], pirate: [60, -52], princess: [-66, -56], valkyrie: [-18.5, 103] },
  RIDE: { carousel: [24, 82], ferris: [-126, 50], manor: [-126, -8], coaster: [92, 44], boat: [74, -92], swingship: [130, -55] },
  SHOW: { soundcheck: [112, 2], changing: [0, 100], paperstar: [-120, -8], watch: [96, -64], cabaret: [-100, -96], parade: [0, -60], fireworks: [0, 30] },
};
