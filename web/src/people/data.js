// Character facts (from the park bible) and dialogue.json loading with a small fallback.
import { webURL } from './util.js';

// spot = Blender (x, y, yaw) from the contract, used only if the MASCOT mark is missing.
export const CAST = {
  knight: {
    name: 'Dame Solina Varrow', short: 'Solina', title: 'Knight-Consort', age: 29, color: '#e6b455',
    spot: [0, 72, 0], favourite: /cocoa|almond|pear|toast/i, courtAnim: 'curtsy', showAnim: ['changing', 'bow'],
    farewell: 'Still yours, only farther off. Go well, Ser. I keep the grin on duty.',
    court: 'Ser. One knee, glove open, all the time you wish. Will you stay, or shall I rise?',
    gift: 'A tribute. Rise, Keeper of This Treat. My oaths hold, and so does my delight.',
  },
  roxy: {
    name: 'Fenna Rask', short: 'Fenna', title: 'Headliner', age: 26, color: '#ff4fb4',
    spot: [82, 24, -1.3], favourite: /sour|popping|strap|citrus/i, courtAnim: 'blowkiss', showAnim: ['soundcheck', 'dance'],
    farewell: "All received, hotshot. The bit ends, the night does not. Go cause trouble.",
    court: "Empty bridge, nobody in it. Be the somebody, or heckle me.",
    gift: "Green room, and you came bearing snacks. That is a louder compliment than roses.",
  },
  witch: {
    name: 'Delyth Glynn', short: 'Delyth', title: 'High Hex', age: 32, color: '#a35cff',
    spot: [-82, 22, 1.35], favourite: /caramel|violet|toffee|apple/i, courtAnim: 'bow', showAnim: ['paperstar', 'pose'],
    farewell: 'Off you wander. I leave a wicked light on for your sort.',
    court: 'A hat-tip spills paper stars. Keep a fortune, or give it back.',
    gift: 'For me? I prepared a rhyme. It fainted on arrival. I accept.',
  },
  pirate: {
    name: 'Captain Nima Corsen', short: 'Nima', title: 'Mistress of the Lagoon', age: 30, color: '#29c6c9',
    spot: [60, -52, -0.85], favourite: /chocolate|peach|yuzu|citrus|shortbread/i, courtAnim: 'bow', showAnim: ['watch', 'bow'],
    farewell: 'Fair winds, then. The dock keeps its honest view without us.',
    court: 'Board, or stay on the planks. I am greedy for the company either way.',
    gift: 'A shared dessert outranks every charted treasure. Your half waits.',
  },
  princess: {
    name: 'Princess Marcella Rosemere', short: 'Marcella', title: 'Prima', age: 27, color: '#ff8fc4',
    spot: [-66, -56, 0.85], favourite: /rose|puff|champagne|macaron|pistachio/i, courtAnim: 'curtsy', showAnim: ['cabaret', 'dance'],
    farewell: 'A clean cue, kept beautifully. Marci saves the rest for another evening.',
    court: 'The next dance belongs to Marci. May Marci lead? Waiting looks gorgeous too.',
    gift: 'Marci accepts, curtsy and all. Care in the choosing was the real compliment.',
  },
  valkyrie: {
    name: 'Revna Harth', short: 'Revna', title: 'Guildblade of the Lantern Guild', age: 28, color: '#d2452f',
    spot: [-18.5, 103, 0.6], favourite: /almond|honey|violet/i, courtAnim: 'bow', showAnim: ['changing', 'cheer'],
    farewell: 'Dismissed, warmly. Come spoil my paperwork again sometime.',
    court: 'Spare line on the quest board. Sign if the terms suit your nerve.',
    gift: 'A gift, unforced. I accept, and the deadpan develops a crack. Thank you.',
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

function fallbackFor(id) {
  const c = CAST[id];
  const L = (k) => `${id}_${k}`;
  const lines = {
    [L('bark_1')]: c.court,
    [L('hello')]: c.court,
    [L('stay')]: 'One song\'s length of evening, ours. How would you like it spent?',
    [L('compliment')]: 'You noticed. Aim like that and the compliment lands.',
  };
  const back = { text: 'Thank you, no. Go shine.', next: null, affection: 0, min: 0, action: 'end' };
  return {
    entry: {
      name: c.name, title: c.title, color: c.color, age: c.age,
      barks: [L('bark_1')],
      start: 'hello',
      nodes: {
        hello: {
          line: L('hello'), anim: c.courtAnim,
          choices: [
            { text: 'I\'d stay. Make it count.', next: 'stay', affection: 4, min: 0, action: null },
            back,
          ],
        },
        stay: {
          line: L('stay'), anim: 'giggle',
          choices: [
            { text: 'Your costume came to flirt.', next: 'compliment', affection: 5, min: 0, action: null },
            { text: 'A photo, if you dare?', next: 'hello', affection: 2, min: 0, action: 'selfie' },
            { text: 'Show me a dance?', next: 'stay', affection: 3, min: 0, action: 'dance' },
            { text: 'Walk with me a while.', next: null, affection: 3, min: 10, action: 'follow' },
            back,
          ],
        },
        compliment: {
          line: L('compliment'), anim: 'shy',
          choices: [
            { text: 'May I linger a while longer?', next: 'stay', affection: 2, min: 0, action: null },
            back,
          ],
        },
      },
      levels: [
        { at: 25, title: 'Filed, fondly', keepsake: { id: `${id}_keepsake_1`, name: `${c.short}'s bright ribbon`, icon: '🎀', desc: `A keepsake from ${c.name}. Yours.` } },
        { at: 60, title: 'The Favourite Guest', keepsake: { id: `${id}_keepsake_2`, name: `${c.short}'s best pin`, icon: '💎', desc: `${c.name} asked, then pinned it on you herself. In that order.` } },
      ],
    },
    lines,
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
