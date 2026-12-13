// When a VRM mascot takes over the place of one of the six (people/vrmCast.js `post`), everything the park says about that
// place has to be about her. The place keeps its old id ('witch') in the code, the save and the land files; this swaps
// what shows: her name wherever the old one is written, and her own words for the old one's. Nobody else's files are
// edited, so data/dialogue.json, moments.json and dates.json stay as their writer left them.
//
// Her words file (data/vrm/<persona>.json) may hold, next to what every VRM mascot has:
//   talk   { title, barks: [text], start, nodes: { name: { line, anim, choices: [{ next, text?, min?, affection?, action? }] } }, levels }
//          the tree talk/converse.js plays, with the words themselves where dialogue.json has line ids
//   dates  { favourite, offer, yes, no, letgo, walk: [3 lines], scenes: { <place>: { arrive, close, keepsake,
//          beats: [{ line, choices: [[what the guest means, her answer], ...] }] } } }
// Without talk she has only a hello and a goodbye; without dates she asks nobody out.
import { newcomerOf as postOf } from './vrmCast.js';
import { webURL } from './util.js';

// as they are written in the park's texts, longest first
const WAS = {
  knight: ['Dame Solina Varrow', 'Solina Varrow', 'Solina'],
  roxy: ['Fenna Rask', 'Fenna'],
  witch: ['Delyth Glynn', 'Delyth'],
  pirate: ['Captain Nima Corsen', 'Nima Corsen', 'Nima'],
  princess: ['Princess Marcella Rosemere', 'Marcella Rosemere', 'Princess Marcella', 'Marcella', 'Marci'],
  valkyrie: ['Revna Harth', 'Revna'],
};
const names = new Map();
for (const [post, was] of Object.entries(WAS)) {
  const her = postOf(post);
  if (!her) continue;
  for (const w of was) names.set(w, w === was[0] || w.includes(' ') ? her.name : her.short);
  names.set(was[0].split(' ').pop(), her.name.split(' ').pop()); // over a shop door: "Glynn's Ring Toss"
  if (post === 'knight') names.set('Dame Solina', her.name);
  if (post === 'pirate') names.set('Captain Nima', her.name);
}
const rx = names.size ? new RegExp(`\\b(${[...names.keys()].sort((a, b) => b.length - a.length).join('|')})\\b`, 'g') : null;

/** The same text, list or object with the new names in it. */
export function recast(x) {
  if (!rx) return x;
  if (typeof x === 'string') return x.replace(rx, (w) => names.get(w));
  if (Array.isArray(x)) return x.map(recast);
  if (x && typeof x === 'object' && Object.getPrototypeOf(x) === Object.prototype) return Object.fromEntries(Object.entries(x).map(([k, v]) => [k, recast(v)]));
  return x;
}

const files = new Map();
/** Her words file, once. Resolves to {} if there is none. */
export function wordsOf(def) {
  if (!def?.words) return Promise.resolve({});
  if (!files.has(def.words)) {
    files.set(def.words, fetch(webURL(def.words), { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`)))).catch((e) => {
      console.warn(`[mascots] ${def.words} unavailable, she will be quieter:`, e.message);
      return {};
    }));
  }
  return files.get(def.words);
}

const POSTS = Object.keys(WAS);
const everyPost = (fn) => Promise.all(POSTS.filter(postOf).map(async (post) => fn(post, postOf(post), await wordsOf(postOf(post)))));

/** data/dialogue.json as it is tonight. */
export async function recastDialogue(json) {
  const out = recast(json);
  if (!rx) return out;
  out.lines = { ...out.lines };
  await everyPost((post, her, words) => {
    const id = (k) => `${post}_own_${k}`;
    const talk = words.talk || { start: 'hello', nodes: {
      hello: { line: `Hello. I'm ${her.short}.`, anim: 'wave', choices: [{ next: 'farewell' }] },
      farewell: { line: 'See you later.', anim: 'wave', choices: [{ action: 'end' }] },
    } };
    const nodes = {};
    for (const [k, n] of Object.entries(talk.nodes)) {
      out.lines[id(k)] = n.line;
      nodes[k] = { line: id(k), anim: n.anim || 'idle', choices: (n.choices || []).map((c) => ({ text: '', next: null, min: 0, affection: 0, action: null, ...c })) };
    }
    const barks = (talk.barks || []).map((text, i) => { out.lines[id(`bark_${i}`)] = text; return id(`bark_${i}`); });
    out[post] = { name: her.name, title: her.title, color: her.color, age: her.age, barks, start: talk.start || 'hello', nodes, levels: talk.levels || [] };
  });
  return out;
}

/** data/moments.json as it is tonight: hers, and nothing of the old one's. */
export async function recastMoments(json) {
  const out = { ...recast(json) };
  await everyPost((post, her, words) => { out[post] = { ...words.moments }; });
  return out;
}

/** data/dates.json as it is tonight. */
export async function recastDates(json) {
  const out = recast(json);
  if (!rx) return out;
  out.lines = { ...out.lines };
  out.mascots = { ...out.mascots };
  await everyPost((post, her, words) => {
    for (const k of Object.keys(out.lines)) if (k.startsWith(`${post}_date_`)) delete out.lines[k];
    const d = words.dates;
    if (!d) { delete out.mascots[post]; return; }
    const put = (k, text) => { if (text) out.lines[`${post}_date_${k}`] = text; return `${post}_date_${k}`; };
    for (const k of ['offer', 'yes', 'no', 'letgo']) put(k, d[k]);
    (d.walk || []).forEach((t, i) => put(`walk${i + 1}`, t));
    const scenes = {};
    for (const [place, s] of Object.entries(d.scenes)) {
      scenes[place] = {
        arrive: put(`${place}_arrive`, s.arrive), close: put(`${place}_close`, s.close), keepsake: s.keepsake,
        beats: s.beats.map((b, i) => ({ line: put(`${place}_b${i}`, b.line), choices: b.choices.map(([text, answer], j) => ({ text, line: put(`${place}_b${i}c${j}`, answer) })) })),
      };
    }
    // (the corner, the place for photographs and the stall belong to the post)
    out.mascots[post] = { ...out.mascots[post], favourite: d.favourite, places: Object.keys(d.scenes), scenes };
  });
  return out;
}
