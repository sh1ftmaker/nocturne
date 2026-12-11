// Character facts (from the park bible) and dialogue.json loading with a small fallback.
import { webURL } from './util.js';

// spot = Blender (x, y, yaw) from the contract, used only if the MASCOT mark is missing.
export const CAST = {
  knight: {
    name: 'Dame Solina Varrow', short: 'Solina', title: 'Knight-Consort', age: 29, color: '#e6b455',
    spot: [0, 72, 0], favourite: /cocoa|almond|pear|toast/i, courtAnim: 'curtsy', showAnim: ['changing', 'bow'],
    farewell: 'Goodnight. Come back to the steps any time.',
    gift: 'For me? Thank you. That was very kind.',
  },
  roxy: {
    name: 'Fenna Rask', short: 'Fenna', title: 'Headliner', age: 26, color: '#ff4fb4',
    spot: [82, 24, -1.3], favourite: /sour|popping|strap|citrus/i, courtAnim: 'blowkiss', showAnim: ['soundcheck', 'dance'],
    farewell: "See you later. Come to the soundcheck.",
    gift: "You brought me a snack? Better than flowers.",
  },
  witch: {
    name: 'Delyth Glynn', short: 'Delyth', title: 'High Hex', age: 32, color: '#a35cff',
    spot: [-82, 22, 1.35], favourite: /caramel|violet|toffee|apple/i, courtAnim: 'bow', showAnim: ['paperstar', 'pose'],
    farewell: 'Off you go. I\'ll be here.',
    gift: 'For me? Fine. I\'ll eat it.',
  },
  pirate: {
    name: 'Captain Nima Corsen', short: 'Nima', title: 'Mistress of the Lagoon', age: 30, color: '#29c6c9',
    spot: [60, -52, -0.85], favourite: /chocolate|peach|yuzu|citrus|shortbread/i, courtAnim: 'bow', showAnim: ['watch', 'bow'],
    farewell: 'Fair winds. Come back for a boat ride.',
    gift: 'Dessert? We\'re sharing it.',
  },
  princess: {
    name: 'Princess Marcella Rosemere', short: 'Marcella', title: 'Prima', age: 27, color: '#ff8fc4',
    spot: [-66, -56, 0.85], favourite: /rose|puff|champagne|macaron|pistachio/i, courtAnim: 'curtsy', showAnim: ['cabaret', 'dance'],
    farewell: 'Bye for now. Come and see the show.',
    gift: 'For Marci? Thank you, darling.',
  },
  valkyrie: {
    name: 'Revna Harth', short: 'Revna', title: 'Guildblade of the Lantern Guild', age: 28, color: '#d2452f',
    spot: [-18.5, 103, 0.6], favourite: /almond|honey|violet/i, courtAnim: 'bow', showAnim: ['changing', 'cheer'],
    farewell: 'Dismissed. Come back when you\'ve done a quest.',
    gift: 'A gift. Thank you. I mean it.',
  },
};

export const MASCOT_IDS = Object.keys(CAST);

// ---- hook: the roaming VRM mascot (people/wanderer.js). She is not in CAST on purpose: no post, no
// courtship tree, no dates. Her name and lines live in data/wanderer.json; these are the fall-backs.
export const WANDERER = {
  id: 'darkness',
  name: 'Orla Calder', short: 'Orla', title: 'Wandering Vigil', age: 31, color: '#f3d98a',
  model: 'assets/vrm/darkness.vrm',
  // the 13 baked clips are borrowed from a plush mascot and retargeted onto her humanoid at load
  motion: 'assets/glb/mascot_knight.glb',
  armDrop: 0,
  data: 'data/wanderer.json',
};

// Two more roaming VRMs, the same avatar with two hair builds (hair cards and modelled hair), sharing the
// wanderer's brain and clips. No lines of their own yet: they walk, pause, look and gesture, and stay quiet.
export const WANDERERS = [
  WANDERER,
  { ...WANDERER, id: 'erza', name: 'Erza', short: 'Erza', title: 'Wanderer', color: '#e0553f',
    model: 'assets/vrm/erza.vrm', data: null, start: 14 },
  { ...WANDERER, id: 'erza_sculpted', name: 'Erza', short: 'Erza', title: 'Wanderer', color: '#e0553f',
    model: 'assets/vrm/erza-sculpted.vrm', data: null, start: 30 },
];

/** What she has to say if data/dialogue.json did not load: her name, and nothing to answer. */
function fallbackFor(id) {
  const c = CAST[id];
  return {
    entry: {
      name: c.name, title: c.title, color: c.color, age: c.age,
      barks: [],
      start: 'hello',
      nodes: { hello: { line: `${id}_hello`, anim: c.courtAnim, choices: [] } },
      levels: [],
    },
    lines: { [`${id}_hello`]: `Hello. I'm ${c.short}.` },
  };
}

let cache = null;

/** Resolves to the dialogue.json object, with gaps filled from the fallback. */
export function loadDialogue() {
  if (!cache) {
    cache = fetch(webURL('data/dialogue.json'))
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
      .catch((e) => {
        console.warn('[people] dialogue.json unavailable, using fallback lines:', e.message);
        return {};
      })
      .then((json) => {
        const out = { ...json, lines: { ...(json.lines || {}) } };
        for (const id of MASCOT_IDS) {
          const entry = out[id];
          const usable = entry && entry.nodes && entry.nodes[entry.start];
          const fb = fallbackFor(id);
          if (!usable) {
            out[id] = fb.entry;
            Object.assign(out.lines, fb.lines);
          } else {
            out[id] = { ...fb.entry, ...entry };
            if (!entry.barks || !entry.barks.length) out[id].barks = [];
          }
        }
        return out;
      });
  }
  return cache;
}
