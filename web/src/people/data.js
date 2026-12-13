// Character facts (from the park bible) and dialogue.json loading with a small fallback.
import { webURL } from './util.js';
import { newcomerOf as postOf } from './vrmCast.js';
import { recastDialogue } from './recast.js';

// spot = Blender (x, y, yaw) from the contract, used only if the MASCOT mark is missing.
export const CAST = {
  knight: {
    name: 'Dame Valentine', short: 'Valentine', title: 'Knight of the Court', age: 29, color: '#e6b455',
    spot: [0, 72, 0], favourite: /cocoa|almond|pear|toast/i, courtAnim: 'curtsy', showAnim: ['changing', 'bow'],
    farewell: 'Goodnight. I\'ll be on the steps, not waiting. Waiting.',
    gift: 'For me? I\'ll guard it with my life.',
  },
  roxy: {
    name: 'Cogs', short: 'Cogs', title: 'The Engineer', age: 26, color: '#ff4fb4',
    spot: [82, 24, -1.3], favourite: /sour|popping|strap|citrus/i, courtAnim: 'blowkiss', showAnim: ['soundcheck', 'dance'],
    farewell: "Off you go. Come back before I rebuild something.",
    gift: "Snacks? You've just been promoted.",
  },
  witch: {
    name: 'Velvet', short: 'Velvet', title: 'High Hex', age: 32, color: '#a35cff',
    spot: [-82, 22, 1.35], favourite: /caramel|violet|toffee|apple/i, courtAnim: 'bow', showAnim: ['paperstar', 'pose'],
    farewell: 'Goodnight. You\'ll dream about the hat.',
    gift: 'Caramel. Somebody\'s been asking about me.',
  },
  pirate: {
    name: 'Captain Misty', short: 'Misty', title: 'Siren of the Lagoon', age: 30, color: '#29c6c9',
    spot: [60, -52, -0.85], favourite: /chocolate|peach|yuzu|citrus|shortbread/i, courtAnim: 'bow', showAnim: ['watch', 'bow'],
    farewell: 'Away with you. I\'ve kept something of yours.',
    gift: 'For me? I was about to pinch it.',
  },
  princess: {
    name: 'Queen Seraphina', short: 'Seraphina', title: 'The Queen', age: 27, color: '#ff8fc4',
    spot: [-66, -56, 0.85], favourite: /rose|puff|champagne|macaron|pistachio/i, courtAnim: 'curtsy', showAnim: ['cabaret', 'dance'],
    farewell: 'You may go. Walk backwards. Bowing. Good.',
    gift: 'For me? Obviously for me. Give, give, give.',
  },
  valkyrie: {
    name: 'Ember', short: 'Ember', title: 'The Guard', age: 28, color: '#d2452f',
    spot: [-18.5, 103, 0.6], favourite: /almond|honey|violet/i, courtAnim: 'bow', showAnim: ['changing', 'cheer'],
    farewell: 'Goodnight. I\'ll be here. I\'m always here.',
    gift: 'For me. I need to face the wall for a moment.',
  },
};

// whoever has taken over a post tonight (people/vrmCast.js `post`): the spot and the show are the post's, the rest is hers
for (const id of Object.keys(CAST)) {
  const her = postOf(id);
  if (!her) continue;
  const { name, short, title, age, color, favourite, farewell, gift } = her;
  Object.assign(CAST[id], { name, short, title, age, color, farewell: farewell || 'See you later.', gift: gift || 'For me? Thank you.' });
  if (favourite) CAST[id].favourite = favourite;
}

export const MASCOT_IDS = Object.keys(CAST);

// The roaming VRM mascots are not in CAST (no post, no dialogue tree, no dates): people/vrmCast.js.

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
      .then(recastDialogue)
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
