// The VRM mascots: one entry each. To add one, put the file in assets/vrm/ and add
//   vrm({ id, name, age, model })
// to VRM_CAST; everything else below has a default. Sizes are not written here: people/vrmActor.js measures
// her at load and people/vrmFit.js turns that into where her hands, knees and the guest go in each hold.
// Her words live in data/vrm/<persona>.json (optional; without it she is wordless). Adults only, 21 or over.
//
// post: 'witch' and so on gives her the place of one of the six clip mascots: her spot, corner, shows, quests and pin on
// the map. The park goes on calling that place by the old id; her name, words, body and memory are her own
// (people/recast.js). ready: false keeps an entry out of the park until her file is there (tools/add_vrm.py).
// In the address: ?cast=<id> brings in one who is not ready, ?post=witch:erza puts anyone on any post for a look,
// ?post=witch:none puts the old one back.
import { SAFE } from '../core/phone.js';

const DEFAULTS = {
  title: 'Wanderer', color: '#f3d98a',
  motion: 'assets/glb/mascot_knight.glb', // whose baked clips are retargeted onto her
  armDrop: 0,
  start: 22,        // metres from the gate she starts the evening at, without a beat
  beat: null,       // { x, z, r }: she walks round here (the start of a land, a stretch of the promenade); null: the whole park
  data: null,       // her greeting and call-outs (the wanderer.json format), if not in her words file
  words: null,      // her words file
  persona: null,    // two files that are the same character share one: lines, memory and temperament
  // 0 to 1. bold: how soon she walks up and how long she holds a gaze. shy: how often a look flusters her.
  // playful: winks, laughs, smug faces.
  temper: { bold: 0.5, shy: 0.3, playful: 0.5 },
  hug: 'kneel',     // 'kneel': down on both knees; 'lift': picks you up into it; 'stand': bends to you
  grip: 'bridal',   // how she carries you: bridal, shoulder or armpits (holds/modes/carry.js)
  hurry: 2.6,       // metres a second she carries you at
  // what she does on her own initiative, and how close you have to be first (heart.tier), as in director.js
  holds: [['hug', 0], ['place', 0], ['drag', 1], ['carry', 1], ['selfie', 1], ['dance', 1]],
  // what she does about it: walkedOff, ignored, jealous, wave, offer, touch
  react: { walkedOff: 'hug', ignored: 'hug', stage: 'place' },
  takes: ['view', 'nook'], // where a carry ends: a viewpoint, a quiet corner nobody is using
  eager: 5,         // seconds of the guest's company before she has ideas of her own
  fine: [],         // names of meshes drawn only close up (shell fur)
  // how plush she is, by material name ('*' for all of them): { Outfit: { cloth, nap, fuzz, face } } (people/cloth.js)
  cloth: {},
  // count: so many bodies of her, as a crew who share one file and one mind (people/crew.js); land: the one they
  // keep to. Their ids are <id>_1, <id>_2 and so on.
  count: 0, land: null,
  ways: {},         // { pin: { lines: 3 } }: her own way of doing a hold, over what fits her size (a mode's `styles` are for the clip mascots)
  same: false,      // with post: she is the one who always had it, in a new body. Name, words, memory and voice stay the post's
  shape: null,      // 'clip' with same: her body is the clip mascot's own, bone for bone. Then her holds, what she does about things and
                    // the hold cameras are the ones made for that body (the modes' styles, director.js, views.js), nothing is fitted
  spare: false,     // with post: somebody else has the place. ?post=knight:solina shows her there
  post: null,       // the clip mascot whose place she has taken: knight, roxy, witch, pirate, princess or valkyrie
  ready: true,
  views: {},        // { hug: { yaw, back, up, pitch } }: another side for the hold camera if her hair or hat hides the faces (holds/views.js)
  crown: null,      // metres from her soles to the top of her head in the file, if a hat or horns hide it
  rides: null,      // ride ids she drags you to, favourites first; null: whichever is near
};

/** An entry with the gaps filled in. */
export function vrm(def) {
  if (!def.id || !def.name || !def.model || !(def.age >= 21)) throw new Error(`vrmCast: ${def.id || 'an entry'} needs id, name, model and an age of 21 or over`);
  return {
    ...DEFAULTS, short: def.name.split(' ')[0], persona: def.id, ...def,
    temper: { ...DEFAULTS.temper, ...def.temper },
    ...(def.shape === 'clip' ? { holds: null, react: null, views: null } : { react: { ...DEFAULTS.react, ...def.react } }),
  };
}

// Where the wanderers walk: one at the start of each land, two along the promenade, so there is somebody wherever
// the guest goes. (A carry or a drag takes her anywhere; she strolls back.)
const BEATS = {
  gate: { x: 0, z: 70, r: 24 }, promenade: { x: 0, z: 14, r: 26 },
  court: { x: 0, z: -54, r: 20 }, hexwood: { x: -48, z: -4, r: 22 }, circuit: { x: 50, z: -4, r: 28 },
  steps: { x: 15.6, z: -52, r: 13 }, hex: { x: -55, z: -8.5, r: 13 }, // some 8 m from Solina and from Delyth: she starts in the middle of it
  lagoon: { x: 40, z: 42, r: 22 }, revue: { x: -40, z: 42, r: 22 },
};

const ERZA = {
  persona: 'erza', name: 'Erza', title: 'Wanderer', age: 27, color: '#e0553f', words: 'data/vrm/erza.json',
  temper: { bold: 0.9, shy: 0.25, playful: 0.45 },
  hug: 'lift', grip: 'shoulder', hurry: 3.4,
  holds: [['place', 0], ['hug', 0], ['pin', 0], ['drag', 0], ['carry', 1], ['selfie', 1], ['dance', 2]],
  react: { walkedOff: 'carry', ignored: 'pin', jealous: 'carry' },
  rides: ['coaster', 'swingship', 'carousel'],
  // her armour is painted on; the one without a number is her head
  cloth: { 'tripo_mat_01a25232.002': { steel: 0.85 }, 'tripo_mat_01a25232.003': { steel: 0.85 }, tripo_mat_01a25232: { nap: 0.32, face: 0.9 } },
};

const ALL = [
  vrm({
    id: 'darkness', beat: BEATS.gate, name: 'Orla Calder', title: 'Wandering Vigil', age: 31, color: '#f3d98a',
    model: 'assets/vrm/darkness.vrm', data: 'data/wanderer.json', words: 'data/vrm/orla.json',
    temper: { bold: 0.35, shy: 0.75, playful: 0.6 },
    hug: 'kneel', grip: 'bridal', hurry: 2.4,
    holds: [['hug', 0], ['selfie', 0], ['place', 0], ['drag', 1], ['dance', 1], ['carry', 1]],
    react: { walkedOff: 'hug', ignored: 'pin', jealous: 'hug' },
    rides: ['carousel', 'ferris', 'boat'],
    cloth: { tripo_mat_01a253aa: { nap: 0.4, face: 0.7 }, 'tripo_mat_01a253aa.001': { nap: 0.4, face: 0.7 } }, // her head
  }),
  // one character, two hair builds (hair cards and modelled hair)
  vrm({ ...ERZA, id: 'erza', beat: BEATS.court, model: 'assets/vrm/erza.vrm' }),
  vrm({ ...ERZA, id: 'erza_sculpted', beat: BEATS.hexwood, model: 'assets/vrm/erza-sculpted.vrm' }),
  // seven of her, in the Circuit.
  vrm({
    id: 'plush', beat: BEATS.circuit, name: 'Plush', title: 'Circuit Crew', age: 25, color: '#ff6fb8',
    model: 'assets/vrm/plush.vrm', words: 'data/vrm/plush.json',
    count: 7, land: 'circuit',
    temper: { bold: 1, shy: 0, playful: 0.95 }, eager: 2.5,
    hug: 'lift', grip: 'bridal', hurry: 3.2,
    // (not drag: her hair streams over the guest; not dance: her knees go through theirs)
    holds: [['hug', 0], ['carry', 0], ['grouphug', 0], ['groupcarry', 0], ['hands', 0], ['selfie', 0]],
    react: { walkedOff: null, ignored: 'hug' },
    rides: ['coaster'],
  }),

  // ---- on their way (2026-12): written from the drawings, waiting for their files. `python3 tools/add_vrm.py add <id>
  // <file.vrm>` brings the file in and takes `ready: false` away.
  // The laughing witch in the big hat. She walks near Delyth's spot in Hexwood, which was hers for a day.
  vrm({
    id: 'morwenna', beat: BEATS.hex, name: 'Morwenna Pyre', title: 'Second Hex', age: 34, color: '#b45cff',
    model: 'assets/vrm/morwenna.vrm', crown: 1.601, words: 'data/vrm/morwenna.json',
    favourite: /caramel|toffee|apple|violet/i,
    temper: { bold: 0.8, shy: 0.2, playful: 1 },
    hug: 'stand', grip: 'bridal', hurry: 2.4,
    holds: [['hug', 0], ['selfie', 0], ['place', 0], ['pin', 0], ['drag', 1], ['dance', 1], ['carry', 1]],
    react: { walkedOff: 'hug', ignored: 'pin', jealous: 'hug' },
    rides: ['ferris', 'carousel', 'swingship'],
  }),
  // The blonde knight with the red bows. She walks near Solina's steps at the Court.
  vrm({
    id: 'sunniva', beat: BEATS.steps, name: 'Dame Sunniva Brandt', short: 'Sunniva', title: 'Knight of the Gilded Court', age: 26, color: '#f0c24a',
    model: 'assets/vrm/sunniva.vrm', crown: 1.595, words: 'data/vrm/sunniva.json',
    favourite: /almond|cocoa|honey|toast/i,
    temper: { bold: 1, shy: 0.35, playful: 0.7 },
    hug: 'lift', grip: 'bridal', hurry: 4,
    views: { hug: { yaw: -2.4, back: 0.4, up: 0.1 } }, // the ponytail hangs on her left
    holds: [['hug', 0], ['carry', 0], ['place', 0], ['pin', 0], ['selfie', 0], ['drag', 1], ['dance', 1]],
    react: { walkedOff: 'carry', ignored: 'pin', jealous: 'carry' },
    rides: ['carousel', 'coaster', 'ferris'],
  }),
  // Revna herself, in a new body. Everything she says, remembers and is called stays where it was (CAST, data/*.json); what
  // she does is what she did (holds/director.js REPERTOIRE and REACT, the modes' styles), at her new size.
  vrm({
    id: 'revna', persona: 'valkyrie', name: 'Revna Harth', title: 'Guildblade of the Lantern Guild', age: 28, color: '#d2452f', post: 'valkyrie', same: true,
    model: 'assets/vrm/revna.vrm',
    temper: { bold: 0.6, shy: 0.45, playful: 0.2 },
    hug: 'stand', grip: 'armpits', hurry: 2.4,
    holds: [['pin', 0], ['inspect', 0], ['place', 0], ['hug', 1], ['smush', 1], ['drag', 1], ['carry', 2]],
    react: { walkedOff: 'pin', ignored: 'pin', jealous: 'hug', stage: 'carry' },
    views: { pin: { yaw: 0.6 } }, // from further in front: her hair hangs over the guest
    ways: {
      pin: { lines: 3, bend: 0.1, pats: 2, untilStill: true },
      smush: { how: 'lean', seconds: 24, lean: 0.42, slow: true, tries: 1, wake: true },
      hug: { seconds: 13, struggle: -2, pat: true },
    },
  }),
  // The other five of the old cast in new bodies: the same shapes with a face that moves, hair and cloth that swing.
  // Everything they say, remember, do and are called is the post's. 2.15 m to the top of the hair, as the old files were measured.
  vrm({
    id: 'fenna', persona: 'roxy', name: 'Fenna Rask', title: 'Headliner', age: 26, color: '#ff4fb4', post: 'roxy', same: true, shape: 'clip',
    model: 'assets/vrm/fenna.vrm', crown: 2.15,
    temper: { bold: 0.85, shy: 0.1, playful: 0.8 },
  }),
  vrm({
    id: 'nima', persona: 'pirate', name: 'Captain Nima Corsen', title: 'Mistress of the Lagoon', age: 30, color: '#29c6c9', post: 'pirate', same: true, shape: 'clip',
    model: 'assets/vrm/nima.vrm', crown: 2.15,
    temper: { bold: 0.8, shy: 0.35, playful: 0.75 },
  }),
  vrm({
    id: 'marcella', persona: 'princess', name: 'Princess Marcella Rosemere', title: 'Prima', age: 27, color: '#ff8fc4', post: 'princess', same: true, shape: 'clip',
    model: 'assets/vrm/marcella.vrm', crown: 2.15,
    temper: { bold: 0.75, shy: 0.2, playful: 0.7 },
  }),
  vrm({
    id: 'solina', persona: 'knight', name: 'Dame Solina Varrow', title: 'Knight-Consort', age: 29, color: '#e6b455', post: 'knight', same: true, shape: 'clip',
    model: 'assets/vrm/solina.vrm', crown: 2.15,
    temper: { bold: 0.6, shy: 0.5, playful: 0.35 },
  }),
  vrm({
    id: 'delyth', persona: 'witch', name: 'Delyth Glynn', title: 'High Hex', age: 32, color: '#a35cff', post: 'witch', same: true, shape: 'clip',
    model: 'assets/vrm/delyth.vrm', crown: 2.15, // (the file's own name is Anastasia)
    temper: { bold: 0.65, shy: 0.15, playful: 0.6 },
  }),
  // Horns and a crown of her own making: bets on everything.
  vrm({
    id: 'jezza', beat: BEATS.revue, name: 'Jezza Malvane', title: 'Undefeated, She Says', age: 29, color: '#e0359a',
    model: 'assets/vrm/jezza.vrm', words: 'data/vrm/jezza.json',
    temper: { bold: 1, shy: 0.2, playful: 0.9 }, eager: 3.5,
    hug: 'lift', grip: 'shoulder', hurry: 3.6,
    holds: [['hug', 0], ['pin', 0], ['place', 0], ['carry', 0], ['drag', 1], ['selfie', 1], ['dance', 2]],
    react: { walkedOff: 'carry', ignored: 'pin', jealous: 'carry' },
    rides: ['swingship', 'coaster', 'ferris'],
  }),
  // Silver hair, black hat, red tie.
  vrm({
    id: 'juno', beat: BEATS.promenade, name: 'Juno Ransom', title: 'Finds People', age: 31, color: '#c9d0de',
    model: 'assets/vrm/juno.vrm', crown: 1.56, words: 'data/vrm/juno.json',
    temper: { bold: 0.5, shy: 0.65, playful: 0.15 }, eager: 7,
    hug: 'stand', grip: 'bridal', hurry: 2.8,
    views: { hug: { yaw: -2.4, back: 0.4, up: 0.1 } },
    holds: [['pin', 0], ['place', 0], ['hug', 1], ['drag', 1], ['carry', 1], ['selfie', 1], ['dance', 2]],
    react: { walkedOff: null, ignored: 'place', jealous: 'pin' },
    rides: ['ferris', 'boat', 'carousel'],
  }),
  // Brown hair, red poncho.
  vrm({
    id: 'wren', beat: BEATS.lagoon, name: 'Wren Calloway', title: 'Passing Through', age: 28, color: '#c8763a',
    model: 'assets/vrm/wren.vrm', crown: 1.558, words: 'data/vrm/wren.json',
    temper: { bold: 0.6, shy: 0.1, playful: 0.75 }, eager: 6,
    hug: 'stand', grip: 'shoulder', hurry: 2.1,
    holds: [['hug', 0], ['pin', 0], ['place', 0], ['selfie', 0], ['drag', 1], ['carry', 1], ['dance', 1]],
    react: { walkedOff: null, ignored: 'pin', jealous: 'hug' },
    rides: ['boat', 'ferris', 'carousel'],
  }),
  // Crown, fur and a cape to the floor. There was no vote.
  vrm({
    id: 'ottoline', beat: BEATS.promenade, name: 'Ottoline Roux', title: 'Queen of the Park', age: 33, color: '#ff3f9f',
    ready: false, // her file is not here yet
    model: 'assets/vrm/ottoline.vrm', words: 'data/vrm/ottoline.json',
    temper: { bold: 0.95, shy: 0.3, playful: 0.85 }, eager: 4,
    hug: 'lift', grip: 'bridal', hurry: 2.5,
    holds: [['place', 0], ['pin', 0], ['hug', 0], ['selfie', 0], ['carry', 1], ['drag', 1], ['dance', 1]],
    react: { walkedOff: 'carry', ignored: 'pin', jealous: 'carry' },
    rides: ['carousel', 'ferris', 'swingship'],
  }),
];

const ask = new URLSearchParams(globalThis.location?.search || '');
const asked = (ask.get('cast') || '').split(',');
const [askPost, askWho] = (ask.get('post') || '').split(':');
// whose place is whose tonight: post -> entry, with the post for an id. (After a phone has crashed twice the old
// bodies, which are light, stand in again: core/phone.js)
const POSTS = new Map();
if (!SAFE) {
  for (const c of ALL) if (c.post && !c.spare && (c.ready || asked.includes(c.id))) POSTS.set(c.post, c);
  const who = ALL.find((c) => c.id === askWho);
  if (who) POSTS.set(askPost, who); else if (askWho) POSTS.delete(askPost);
  for (const [post, c] of POSTS) POSTS.set(post, { ...c, id: post, post, own: c.id, same: c.same && c.post === post, count: 0, land: null });
}
/** Who has taken over a post: her entry (its id is the post's), or null. */
export const postOf = (id) => POSTS.get(id) || null;

/** The same, if she is somebody else than the one who had it: then the names and the words change too. */
export const newcomerOf = (id) => (POSTS.get(id)?.same ? null : postOf(id));

/** Those who walk the park. */
export const VRM_CAST = ALL.filter((c) => !c.post && (c.ready || asked.includes(c.id)) && ![...POSTS.values()].some((p) => p.own === c.id));

/** The bodies an entry stands for: itself, or a crew's. */
export const bodiesOf = (c) => (c.count ? Array.from({ length: c.count }, (_, i) => ({ ...c, id: `${c.id}_${i + 1}`, crew: c.id, nth: i })) : [c]);
const BODIES = VRM_CAST.flatMap(bodiesOf);
export const VRM_IDS = BODIES.map((c) => c.id);
const byId = new Map([...VRM_CAST, ...BODIES, ...POSTS.values()].map((c) => [c.id, c]));
export const vrmOf = (id) => byId.get(id) || null;
/** The key she is remembered under (talk/heart.js): her persona, or the id itself for everybody else. */
export const personaOf = (id) => byId.get(id)?.persona || id;
