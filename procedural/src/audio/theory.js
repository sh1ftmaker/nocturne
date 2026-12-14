// Small music-theory helpers: note names, chords, voicings, a melody mini-notation.

const STEP = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };

const QUALITY = {
  '': [0, 4, 7], m: [0, 3, 7], 7: [0, 4, 7, 10], maj7: [0, 4, 7, 11], m7: [0, 3, 7, 10],
  6: [0, 4, 7, 9], m6: [0, 3, 7, 9], 9: [0, 4, 7, 10, 14], m9: [0, 3, 7, 10, 14],
  maj9: [0, 4, 7, 11, 14], add9: [0, 4, 7, 14], dim: [0, 3, 6], dim7: [0, 3, 6, 9],
  sus4: [0, 5, 7], '7sus4': [0, 5, 7, 10],
};

export const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);

function pitchClass(letter, acc) {
  return (STEP[letter] + (acc === '#' ? 1 : acc === 'b' ? -1 : 0) + 12) % 12;
}

export function noteToMidi(name) {
  const m = /^([A-G])([#b]?)(-?\d)$/.exec(name);
  if (!m) throw new Error(`bad note "${name}"`);
  return (Number(m[3]) + 1) * 12 + STEP[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0);
}

export function parseChord(name) {
  const m = /^([A-G])([#b]?)([^/]*)(?:\/([A-G])([#b]?))?$/.exec(name);
  if (!m || !(m[3] in QUALITY)) throw new Error(`bad chord "${name}"`);
  const root = pitchClass(m[1], m[2]);
  return {
    name,
    root,
    bass: m[4] ? pitchClass(m[4], m[5]) : root,
    intervals: QUALITY[m[3]],
    pcs: QUALITY[m[3]].map((i) => (root + i) % 12),
  };
}

/** Close voicing of about n notes around `center`; nearest-octave placement keeps voice leading smooth. */
export function voicing(chord, center = 60, n = 4) {
  const pcs = chord.pcs.slice();
  if (pcs.length > n) pcs.shift();                 // rootless when the bass has the root
  while (pcs.length > n) pcs.splice(1, 1);
  const out = pcs.map((pc) => center + ((((pc - center) % 12) + 18) % 12) - 6);
  for (let i = 0; out.length < n; i++) out.push(out[i] + 12);
  return out.sort((a, b) => a - b);
}

export function bassNote(chord, low = 36) {
  return low + ((((chord.bass - low) % 12) + 12) % 12);
}

export function rootNote(chord, low = 36) {
  return low + ((((chord.root - low) % 12) + 12) % 12);
}

export function fifthNote(chord, low = 36) {
  return rootNote(chord, low) + (chord.intervals[2] ?? 7);
}

/** Every chord tone between lo and hi inclusive, ascending. */
export function chordTones(chord, lo, hi) {
  const out = [];
  for (let m = lo; m <= hi; m++) if (chord.pcs.includes(((m % 12) + 12) % 12)) out.push(m);
  return out;
}

/** Highest chord tone at least `gap` semitones below `midi` (used for harmony lines). */
export function below(chord, midi, gap = 3) {
  for (let m = midi - gap; m > midi - gap - 12; m--) {
    if (chord.pcs.includes(((m % 12) + 12) % 12)) return m;
  }
  return midi - 12;
}

/** "F#5:2 r:0.5 A5:0.5" -> {notes:[{beat,midi,dur}], length} */
export function parseBar(text) {
  const notes = [];
  let beat = 0;
  for (const tok of text.trim().split(/\s+/)) {
    const [n, d] = tok.split(':');
    const dur = Number(d);
    if (!(dur > 0)) throw new Error(`bad duration in "${tok}"`);
    if (n !== 'r') notes.push({ beat, midi: noteToMidi(n), dur });
    beat += dur;
  }
  return { notes, length: beat };
}

export function seeded(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function hashString(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}
