// The park's score. Each song has hand-written harmony and melody plus an arranger that
// re-orchestrates it on every pass (pass % 4), so a loop keeps developing.
// composePass(id, pass) -> { beats, events:[{beat, ch, inst, midi, dur, vel, o}] } sorted by beat.

import {
  parseChord, parseBar, voicing, bassNote, rootNote, fifthNote, chordTones, below,
  seeded, hashString,
} from './theory.js';

const section = (rows) => rows.map(([chords, melody]) => ({ chords, melody }));

// ---------------------------------------------------------------- shared patterns

/** Sustain every chord of the bar. */
function pad(b, ch, inst, center, n, vel, o) {
  for (const s of b.segs) {
    for (const m of voicing(s.chord, center, n)) b.add(ch, inst, s.start, m, s.len, vel, o);
  }
}

/** Play the written tune, optionally transposed / replaced instrument. */
function tune(b, ch, inst, vel, transpose = 0, o) {
  let prev = null;
  for (const n of b.melody) {
    const extra = inst === 'synthLead' && prev != null && b.rng() < 0.35 ? { from: prev + transpose } : o;
    b.add(ch, inst, n.beat, n.midi + transpose, n.dur, vel * (n.beat % 1 === 0 ? 1 : 0.9), extra);
    prev = n.midi;
  }
}

/** Ornamented variation: neighbour turns on long notes, passing grace notes on others. */
function ornament(b, ch, inst, vel, transpose = 0) {
  for (const n of b.melody) {
    const m = n.midi + transpose;
    const chord = b.chordAt(n.beat);
    if (n.dur >= 2 && b.rng() < 0.75) {
      const tones = chordTones(chord, m + 1, m + 9);
      const up = tones[0] ?? m + 2;
      b.add(ch, inst, n.beat, m, n.dur - 1, vel);
      b.add(ch, inst, n.beat + n.dur - 1, up, 0.5, vel * 0.8);
      b.add(ch, inst, n.beat + n.dur - 0.5, m, 0.5, vel * 0.85);
    } else if (n.dur >= 1 && b.rng() < 0.3) {
      b.add(ch, inst, n.beat, below(chord, m, 1), 0.25, vel * 0.6);
      b.add(ch, inst, n.beat + 0.25, m, n.dur - 0.25, vel);
    } else {
      b.add(ch, inst, n.beat, m, n.dur, vel);
    }
  }
}

/** Chord-tone harmony under the tune. */
function harmony(b, ch, inst, vel, transpose = 0) {
  for (const n of b.melody) {
    b.add(ch, inst, n.beat, below(b.chordAt(n.beat), n.midi + transpose, 3), n.dur, vel);
  }
}

/** Arpeggio across `step`-spaced slots following a shape of chord-tone indices. */
function arpeggio(b, ch, inst, lo, shape, step, vel, dur = step) {
  const count = Math.round(b.len / step);
  for (let i = 0; i < count; i++) {
    const beat = i * step;
    const tones = chordTones(b.chordAt(beat), lo, lo + 30);
    const midi = tones[shape[i % shape.length] % tones.length];
    b.add(ch, inst, beat, midi, dur, vel * (i === 0 ? 1.15 : i % 2 ? 0.78 : 0.92));
  }
}

/** Slow counter-line: one chord tone per chord, voice-led. */
function counter(b, ch, inst, center, vel) {
  for (const s of b.segs) {
    const v = voicing(s.chord, center, 3);
    b.add(ch, inst, s.start, v[1], s.len, vel);
  }
}

function roll(b, ch, inst, from, to, step, midi, v0, v1) {
  for (let x = from; x < to - 1e-6; x += step) {
    b.add(ch, inst, x, midi, step, v0 + (v1 - v0) * ((x - from) / (to - from)));
  }
}

function harpGliss(b, ch, from, len, lo, hi, vel) {
  const tones = chordTones(b.chordAt(from), lo, hi);
  tones.forEach((m, i) => b.add(ch, 'harp', from + (i / tones.length) * len, m, 1, vel * (0.7 + 0.3 * (i / tones.length))));
}

// ---------------------------------------------------------------- songs

const court = {
  bpm: 78, beats: 4, jitter: 0.012, level: 1.05,
  mix: {
    pad: { gain: 0.95, send: 0.55 }, bass: { gain: 0.8, send: 0.3 },
    harp: { gain: 0.9, pan: -0.35, send: 0.5 }, lead: { gain: 0.95, pan: 0.18, send: 0.55 },
    wind: { gain: 0.75, pan: 0.4, send: 0.6 }, perc: { gain: 0.8, send: 0.5 },
  },
  sections: {
    A: section([
      ['G', 'D5:2 B4:1 G5:1'], ['D/F#', 'F#5:3 A4:1'], ['Em', 'G5:1.5 F#5:0.5 E5:1 B4:1'], ['Bm', 'D5:4'],
      ['C', 'E5:2 G5:1 C6:1'], ['G/B', 'B5:2 D5:2'], ['Am7', 'C5:1 E5:1 A5:1.5 G5:0.5'], ['D7', 'F#5:2 r:2'],
    ]),
    B: section([
      ['Em', 'B5:2 G5:2'], ['B7', 'A5:1.5 G5:0.5 F#5:1 D#5:1'], ['Em', 'E5:1 G5:1 B5:2'], ['G7', 'D6:2 B5:1 F5:1'],
      ['C', 'E6:2 D6:1 C6:1'], ['G/B', 'D6:2 B5:2'], ['A7', 'C#6:1.5 B5:0.5 A5:1 G5:1'], ['D7sus4 D7', 'A5:2 F#5:1 D5:1'],
    ]),
  },
  form: ['A', 'B'],
  arrange(b) {
    const v = b.pass % 4;
    pad(b, 'pad', 'strings', 60, 4, v === 0 ? 0.55 : 0.72, { attack: 0.45, release: 0.9 });
    for (const s of b.segs) b.add('bass', 'cello', s.start, bassNote(s.chord, 36), s.len, 0.7);
    arpeggio(b, 'harp', 'harp', 55, v % 2 ? [0, 2, 3, 5, 6, 5, 3, 2] : [0, 1, 2, 3, 4, 3, 2, 1], 0.5, 0.55, 1.5);
    if (v === 0) tune(b, 'lead', 'violin', 0.72);
    else if (v === 1) { tune(b, 'wind', 'flute', 0.7); counter(b, 'lead', 'violin', 67, 0.35); }
    else if (v === 2) { ornament(b, 'lead', 'violin', 0.75); harmony(b, 'wind', 'clarinet', 0.35); }
    else {
      tune(b, 'lead', 'violin', 0.8);
      harmony(b, 'wind', 'horn', 0.45, 0);
      tune(b, 'wind', 'flute', 0.3, 12);
      if (b.i === 0 || b.i === 4) b.add('perc', 'timpani', 0, rootNote(b.chordAt(0), 40), 2, 0.55);
    }
    if (b.i === 0) b.add('perc', 'bell', 0, rootNote(b.chordAt(0), 72), 3, 0.25);
    if (b.sec === 'B' && b.i === 7) {
      harpGliss(b, 'harp', 3, 1, 62, 90, 0.5);
      if (v >= 2) roll(b, 'perc', 'timpani', 2, 4, 0.25, 38, 0.1, 0.4);
    }
  },
};

// 6/8: one "beat" here is an eighth note.
const hexwood = {
  bpm: 300, beats: 6, jitter: 0.012, level: 1.0,
  mix: {
    organ: { gain: 0.75, pan: -0.2, send: 0.4 }, bass: { gain: 0.85, send: 0.2 },
    box: { gain: 1.0, pan: 0.22, send: 0.55 }, lead: { gain: 0.85, send: 0.5 },
    pad: { gain: 0.55, pan: -0.4, send: 0.65 }, perc: { gain: 0.7, pan: 0.3, send: 0.4 },
  },
  sections: {
    A: section([
      ['Am', 'A5:1 C6:1 E6:1 A6:2 E6:1'], ['Am', 'C6:1 E6:1 C6:1 A5:3'], ['Dm', 'D6:1 F6:1 A6:1 F6:2 D6:1'], ['Am', 'E6:3 C6:3'],
      ['E7', 'B5:1 D6:1 E6:1 G#6:2 F6:1'], ['E7', 'E6:1 D6:1 B5:1 G#5:3'], ['Am', 'A5:1 B5:1 C6:1 E6:2 A5:1'], ['E7', 'B5:3 G#5:2 r:1'],
    ]),
    B: section([
      ['F', 'A5:2 C6:1 F6:2 E6:1'], ['C', 'E6:2 C6:1 G5:3'], ['Dm', 'F5:2 A5:1 D6:2 F6:1'], ['Am', 'E6:6'],
      ['Bb', 'D6:2 F6:1 A#6:2 A6:1'], ['F', 'A6:2 F6:1 C6:3'], ['Bdim7', 'D6:1 F6:1 B5:1 D6:1 F6:1 G#6:1'], ['E7', 'E6:3 r:3'],
    ]),
  },
  form: ['A', 'A', 'B'],
  arrange(b) {
    const v = b.pass % 4;
    const c0 = b.chordAt(0);
    b.add('bass', 'upright', 0, bassNote(c0, 40), 2.4, 0.8);
    b.add('bass', 'upright', 3, fifthNote(c0, 40) - (b.bar % 2 ? 12 : 0), 2.4, 0.6);
    for (const beat of [2, 5]) {
      for (const m of voicing(b.chordAt(beat), 62, 3)) b.add('organ', 'organ', beat, m, 0.8, v === 0 ? 0.35 : 0.55);
    }
    for (const beat of [1, 4]) {
      for (const m of voicing(b.chordAt(beat), 62, 3)) b.add('organ', 'organ', beat, m, 0.6, 0.28);
    }
    if (v === 0) tune(b, 'box', 'musicbox', 0.85);
    else if (v === 1) { tune(b, 'lead', 'organ', 0.8, -12); arpeggio(b, 'box', 'musicbox', 76, [0, 1, 2, 3, 2, 1], 1, 0.28); }
    else if (v === 2) { tune(b, 'box', 'musicbox', 0.8); counter(b, 'pad', 'choir', 64, 0.4); harmony(b, 'lead', 'clarinet', 0.32, -12); }
    else {
      tune(b, 'lead', 'organ', 0.75, -12);
      tune(b, 'box', 'glock', 0.5);
      b.add('perc', 'tamb', 2, 0, 1, 0.35);
      b.add('perc', 'tamb', 5, 0, 1, 0.45);
      b.add('perc', 'kick', 0, 0, 1, 0.35);
    }
    if (b.sec === 'B') counter(b, 'pad', 'strings', 57, 0.5);
    if (b.i === 7) {
      // creaky wind-up before the phrase turns over
      for (let i = 0; i < 3; i++) b.add('perc', 'wood', 3 + i, 76 + i * 3, 0.5, 0.4);
    }
    if (b.i === 0 && b.sec === 'A') b.add('pad', 'bell', 0, 45, 6, 0.4);
  },
};

const circuit = {
  bpm: 104, beats: 4, jitter: 0, level: 0.95,
  delay: { beats: 0.75, feedback: 0.34 },
  mix: {
    kick: { gain: 0.9 }, snare: { gain: 0.8, send: 0.35 }, hat: { gain: 0.75, pan: 0.25, send: 0.1 },
    bass: { gain: 0.85 }, pad: { gain: 0.9, send: 0.4 },
    arp: { gain: 0.7, pan: -0.35, send: 0.2, delay: 0.35 },
    lead: { gain: 0.95, pan: 0.08, send: 0.3, delay: 0.3 }, fx: { gain: 0.7, send: 0.4 },
  },
  sections: {
    A: section([
      ['Em', 'B4:1.5 E5:1.5 G5:1'], ['Cmaj7', 'G5:1.5 E5:0.5 r:0.5 E5:0.5 G5:1'], ['G', 'D5:3 B4:1'], ['D', 'A4:1.5 D5:1.5 F#5:1'],
      ['Em', 'E5:1.5 G5:1.5 B5:1'], ['Cmaj7', 'C6:2 B5:1 G5:1'], ['G', 'B5:3 G5:1'], ['D', 'A5:2 F#5:1 D5:1'],
    ]),
    B: section([
      ['Am7', 'C6:1 B5:1 A5:2'], ['Em', 'B5:1 G5:1 E5:2'], ['Cmaj7', 'E5:1 G5:1 C6:1.5 D6:0.5'], ['B7', 'B5:3 r:1'],
      ['Am7', 'A5:0.5 C6:0.5 E6:1 D6:1 C6:1'], ['Em', 'B5:2 G5:1 B5:1'], ['Cmaj7', 'C6:1 D6:1 E6:2'], ['B7', 'D#6:2 F#6:1 B5:1'],
    ]),
  },
  form: ['A', 'B'],
  arrange(b) {
    const v = b.pass % 4;
    const breakdown = v === 3 && b.sec === 'A' && b.i < 4;
    if (!breakdown) {
      for (let x = 0; x < 4; x++) {
        b.add('kick', 'kick', x, 0, 0.5, 0.85);
        b.add('pad', 'pump', x, 0, 1, 0.45);
      }
      b.add('snare', 'gsnare', 1, 0, 0.5, 0.8);
      b.add('snare', 'gsnare', 3, 0, 0.5, 0.85);
    }
    for (let x = 0; x < 16; x++) {
      if (v === 0 && x % 2) continue;
      b.add('hat', x % 4 === 2 && v >= 2 ? 'ohat' : 'hat', x * 0.25, 0, 0.25, x % 4 === 0 ? 0.55 : x % 2 ? 0.32 : 0.75);
    }
    for (let x = 0; x < 8; x++) {
      const root = rootNote(b.chordAt(x * 0.5), 28);
      b.add('bass', 'synthBass', x * 0.5, root + (x % 2 ? 12 : 0), 0.5, x % 2 ? 0.65 : 0.9);
    }
    pad(b, 'pad', 'synthPad', 60, 4, 0.75);
    arpeggio(b, 'arp', 'arp', 64, v % 2 ? [0, 2, 4, 1, 3, 5, 2, 4] : [0, 1, 2, 3], 0.25, breakdown ? 0.75 : v === 0 ? 0.6 : 0.45);
    if (v === 1) tune(b, 'lead', 'synthLead', 0.8);
    else if (v === 2) { tune(b, 'lead', 'synthLead', 0.8); harmony(b, 'arp', 'synthLead', 0.28); }
    else if (v === 3) {
      if (breakdown) tune(b, 'lead', 'celesta', 0.6);
      else { ornament(b, 'lead', 'synthLead', 0.8); counter(b, 'fx', 'choir', 69, 0.35); }
    } else if (b.sec === 'B') counter(b, 'lead', 'synthLead', 71, 0.45);
    if (b.i === 0) b.add('fx', 'crash', 0, 0, 2, 0.45);
    if (b.i === 7) {
      [52, 50, 47, 45].forEach((m, i) => b.add('snare', 'tom', 3 + i * 0.25, m, 0.25, 0.55 + i * 0.1));
      b.add('fx', 'swell', 2, 0, 2, 0.6);
    }
  },
};

const promenade = { // written for the Lagoon, moved to the promenade (the visitors liked it best there)
  bpm: 94, beats: 4, swing: 0.63, jitter: 0.014, level: 1.05,
  mix: {
    bass: { gain: 0.85, send: 0.15 }, gtr: { gain: 0.85, pan: -0.35, send: 0.35 },
    vib: { gain: 0.85, pan: 0.32, send: 0.5 }, lead: { gain: 0.9, send: 0.35 },
    perc: { gain: 0.75, pan: 0.2, send: 0.25 }, pad: { gain: 0.6, send: 0.55 },
  },
  sections: {
    A: section([
      ['Dm9', 'A4:1 D5:1.5 D5:0.5 E5:1'], ['G9', 'F5:1 E5:1 D5:1 B4:1'], ['Dm9', 'A4:1 D5:1.5 E5:0.5 F5:1'], ['G9', 'G5:3 A4:1'],
      ['Bbmaj7', 'F5:1.5 F5:0.5 A5:1 F5:1'], ['C7', 'E5:1.5 G5:0.5 E5:1 C5:1'], ['Dm', 'D5:2 F5:1 D5:1'], ['A7', 'E5:2 C#5:1 r:1'],
    ]),
    B: section([
      ['Fmaj7', 'C6:2 A5:1 F5:1'], ['C/E', 'G5:2 E5:1 G5:1'], ['Dm7', 'A5:1.5 G5:0.5 F5:1 D5:1'], ['Am7', 'E5:3 r:1'],
      ['Bbmaj7', 'D5:1 F5:1 A5:1.5 A#5:0.5'], ['Fmaj7', 'A5:2 F5:2'], ['Gm7', 'A#5:1 A5:1 G5:1 F5:1'], ['A7', 'E5:2 A4:1 r:1'],
    ]),
  },
  form: ['A', 'B'],
  arrange(b) {
    const v = b.pass % 4;
    const c0 = b.chordAt(0);
    b.add('bass', 'upright', 0, bassNote(c0, 36), 1.4, 0.85);
    b.add('bass', 'upright', 1.5, fifthNote(c0, 36), 0.5, 0.55);
    b.add('bass', 'upright', 2, rootNote(c0, 36) + 12, 1, 0.7);
    b.add('bass', 'upright', 3, fifthNote(b.chordAt(3), 36), 1, 0.65);
    // strummed island guitar
    for (const [beat, vel] of [[1, 0.5], [2.5, 0.35], [3, 0.5], [3.5, 0.3]]) {
      voicing(b.chordAt(beat), 62, 4).forEach((m, i) => b.add('gtr', 'guitar', beat + i * 0.025, m, 0.5, vel));
    }
    for (let x = 0; x < 8; x++) b.add('perc', 'shaker', x * 0.5, 0, 0.5, x % 2 ? 0.75 : 0.4);
    b.add('perc', 'brush', 1, 0, 1, 0.5);
    b.add('perc', 'brush', 3, 0, 1, 0.55);
    if (v >= 2) { b.add('perc', 'kick', 0, 0, 1, 0.4); b.add('perc', 'wood', 2.5, 79, 0.5, 0.45); }
    if (v === 0) {
      tune(b, 'vib', 'vibes', 0.85);
    } else if (v === 1) {
      tune(b, 'lead', 'accordion', 0.85);
      for (const m of voicing(c0, 70, 3)) b.add('vib', 'vibes', 0, m, 3, 0.25);
    } else if (v === 2) {
      ornament(b, 'lead', 'flute', 0.7, 0);
      arpeggio(b, 'vib', 'vibes', 65, [0, 2, 1, 3], 1, 0.28, 1.5);
    } else {
      tune(b, 'lead', 'accordion', 0.85);
      harmony(b, 'lead', 'accordion', 0.45);
      tune(b, 'vib', 'vibes', 0.35);
      counter(b, 'pad', 'choir', 57, 0.45);          // crew humming along
    }
    if (b.i === 0) b.add('pad', 'bell', 0, 69, 3, 0.22);   // ship's bell
    pad(b, 'pad', 'strings', 60, 3, 0.22);
  },
};

// The harbour: the promenade's easy swing a fourth up, in G minor. Waves instead of steps: the bass line walks
// down, the second tune rises and falls back, and the sirens have the last eight bars to themselves.
const LAGOON_A = [
  ['Gm9', 'D5:1.5 C5:0.5 D5:0.5 Bb4:1.5'], ['F6', 'C5:1.5 Bb4:0.5 C5:0.5 A4:1.5'], ['Ebmaj7', 'Bb4:1 G4:0.5 Bb4:0.5 D5:2'], ['Bb/D', 'F5:2 D5:1 r:1'],
  ['Cm7', 'Eb5:1.5 D5:0.5 Eb5:0.5 G5:1.5'], ['Gm7', 'F5:1.5 D5:0.5 Bb4:2'],
];
const lagoon = {
  bpm: 90, beats: 4, swing: 0.63, jitter: 0.014, level: 1.16,
  mix: {
    bass: { gain: 0.85, send: 0.15 }, gtr: { gain: 0.85, pan: -0.35, send: 0.35 },
    vib: { gain: 0.85, pan: 0.32, send: 0.5 }, lead: { gain: 0.9, send: 0.4 },
    perc: { gain: 0.75, pan: 0.2, send: 0.25 }, pad: { gain: 0.6, send: 0.6 },
  },
  sections: {
    A: section([...LAGOON_A, ['C9', 'E5:1.5 D5:0.5 C5:1 Bb4:1'], ['D7', 'A4:1.5 Bb4:0.5 A4:1 r:1']]),
    B: section([
      ['Ebmaj7', 'G5:1 Bb5:2 G5:1'], ['F', 'A5:1 F5:1 C5:2'], ['Bbmaj7', 'F5:1 A5:2 F5:1'], ['Gm7', 'G5:1 D5:1 Bb4:2'],
      ['Cm7', 'Eb5:1 G5:2 Eb5:1'], ['F7', 'F5:1 Eb5:1 C5:2'], ['Ebmaj7', 'D5:1 Eb5:1 G5:1 Bb5:1'], ['D7', 'A5:2 F#5:1 r:1'],
    ]),
    H: section([...LAGOON_A, ['Cm7 D7', 'Eb5:1.5 C5:0.5 A4:1 F#4:1'], ['Gm', 'G4:3 r:1']]),   // the first tune, coming home
    S: section([                                                                                // the sirens
      ['Gm9', 'D5:1 A5:2.5 G5:0.5'], ['Abmaj7', 'G5:3 Eb5:1'], ['Gm9', 'D5:1 A5:2.5 Bb5:0.5'], ['Abmaj7', 'C6:2 G5:2'],
      ['Cm7', 'Bb5:2 G5:1 Eb5:1'], ['Ebmaj7', 'D5:2 G5:2'], ['F7', 'A5:1.5 G5:0.5 F5:1 Eb5:1'], ['D7sus4 D7', 'D5:2 F#5:1 r:1'],
    ]),
  },
  form: ['A', 'B', 'H', 'S'],
  arrange(b) {
    const v = b.pass % 4;
    const c0 = b.chordAt(0);
    const sirens = b.sec === 'S';
    // bass: root, fifth, and a push into the next bar
    b.add('bass', 'upright', 0, bassNote(c0, 36), sirens ? 2.2 : 1.4, 0.85);
    if (!sirens) b.add('bass', 'upright', 1.5, fifthNote(c0, 36), 0.5, 0.5);
    b.add('bass', 'upright', sirens ? 2.5 : 2, fifthNote(b.chordAt(2), 36), 1.2, 0.68);
    b.add('bass', 'upright', 3.5, rootNote(b.chordAt(3.5), 36), 0.5, 0.5);
    // island guitar on the off-beats, thinner while the sirens sing
    const strums = sirens ? [[1, 0.36], [3, 0.36]] : b.i % 2 ? [[1, 0.5], [1.5, 0.28], [3, 0.5], [3.5, 0.32]] : [[1, 0.5], [2.5, 0.35], [3, 0.46]];
    for (const [beat, vel] of strums) {
      voicing(b.chordAt(beat), 62, 4).forEach((m, i) => b.add('gtr', 'guitar', beat + i * 0.025, m, 0.5, vel));
    }
    for (let x = 0; x < 8; x++) b.add('perc', 'shaker', x * 0.5, 0, 0.5, (x % 2 ? 0.7 : 0.4) * (sirens ? 0.7 : 1));
    b.add('perc', 'brush', 1, 0, 1, sirens ? 0.3 : 0.5);
    b.add('perc', 'brush', 3, 0, 1, sirens ? 0.35 : 0.55);
    if (v % 2 && !sirens) { b.add('perc', 'kick', 0, 0, 1, 0.4); b.add('perc', 'wood', 1.5, 74, 0.5, 0.35); b.add('perc', 'wood', 2, 79, 0.5, 0.4); }

    if (sirens) {
      // their voices carry the tune; water runs under it and one friend ashore plays along
      tune(b, 'lead', 'choir', 0.95);
      arpeggio(b, 'vib', 'vibes', 62, b.i % 2 ? [4, 3, 2, 1] : [0, 1, 2, 3], 1, 0.3, 0.8);
      if (v === 1) tune(b, 'lead', 'flute', 0.4);
      else if (v === 2) harmony(b, 'lead', 'accordion', 0.4);
      else if (v === 3) harmony(b, 'lead', 'flute', 0.35);
      if (b.i % 4 === 2) b.add('perc', 'swell', 0, 0, 4, 0.35);                                 // a wave comes in
    } else if (v === 0) {
      if (b.sec === 'B') { tune(b, 'lead', 'accordion', 0.95); for (const m of voicing(c0, 70, 3)) b.add('vib', 'vibes', 0, m, Math.min(3, b.segs[0].len), 0.22); }
      else tune(b, 'vib', 'vibes', 0.85);
    } else if (v === 1) {
      tune(b, 'lead', 'flute', 0.62);
      arpeggio(b, 'vib', 'vibes', 62, [0, 2, 3, 1], 1, 0.28, 0.8);
    } else if (v === 2) {
      if (b.sec === 'B') { tune(b, 'vib', 'vibes', 0.8); counter(b, 'pad', 'choir', 57, 0.4); }
      else { ornament(b, 'lead', 'accordion', 0.95); for (const m of voicing(c0, 70, 3)) b.add('vib', 'vibes', 0, m, Math.min(3, b.segs[0].len), 0.22); }
    } else {
      tune(b, 'lead', 'accordion', 0.82);
      harmony(b, 'lead', 'accordion', 0.42);
      tune(b, 'vib', 'vibes', 0.35);
      if (b.sec !== 'H' || b.i < 7) counter(b, 'pad', 'choir', 57, 0.45);   // crew humming along, hushed for the sirens
    }
    if (b.i === 0 && b.sec !== 'B') { b.add('pad', 'bell', 0, 67, 3, 0.22); b.add('pad', 'bell', 0.5, 67, 3, 0.14); }   // ship's bell, two strokes
    pad(b, 'pad', 'strings', 60, 3, 0.22);
  },
};

const revue = {
  bpm: 124, beats: 4, swing: 0.665, jitter: 0.01, level: 0.9,
  mix: {
    bass: { gain: 0.9, send: 0.12 }, keys: { gain: 0.85, pan: -0.3, send: 0.3 },
    lead: { gain: 0.9, pan: 0.1, send: 0.35 }, brass: { gain: 0.7, pan: 0.35, send: 0.35 },
    drums: { gain: 0.85, pan: 0.12, send: 0.22 },
  },
  sections: {
    A: section([
      ['Cm6', 'G4:0.5 C5:0.5 D#5:1 G5:1.5 F#5:0.5'], ['Cm6', 'G5:1 D#5:1 C5:1 r:1'], ['Ab7', 'G#4:0.5 C5:0.5 D#5:1 F#5:1.5 F5:0.5'], ['G7', 'D5:2 B4:1 r:1'],
      ['Cm', 'C5:0.5 D#5:0.5 G5:1 C6:1.5 A#5:0.5'], ['Fm7', 'G#5:1 F5:1 C5:1 G#4:1'], ['D7', 'A4:0.5 C5:0.5 D5:0.5 F#5:0.5 A5:1 G#5:1'], ['G7', 'G5:2 r:2'],
    ]),
    B: section([
      ['Eb', 'A#5:1.5 G5:0.5 A#5:1 C6:1'], ['C7', 'A#5:2 E5:1 G5:1'], ['Fm7', 'G#5:1.5 F5:0.5 G#5:1 C6:1'], ['Bb7', 'A#5:2 D5:1 F5:1'],
      ['Ebmaj7', 'G5:1 A#5:1 D6:2'], ['Ab7', 'C6:1.5 G#5:0.5 F#5:2'], ['D7', 'F#5:1 A5:1 C6:1 D6:1'], ['G7', 'B5:1 G5:1 r:2'],
    ]),
  },
  form: ['A', 'B'],
  arrange(b) {
    const v = b.pass % 4;
    // walking bass: root, chord tone, chord tone, chromatic approach to the next bar
    const c = b.chordAt(0);
    const r = rootNote(c, 36);
    const walk = [r, r + c.intervals[1], r + c.intervals[2], rootNote(b.next, 36) + (b.rng() < 0.5 ? 1 : -1)];
    if (b.bar % 2) walk[1] = r + c.intervals[2], walk[2] = r + (c.intervals[3] ?? 9);
    walk.forEach((m, i) => b.add('bass', 'upright', i, m, 1, i % 2 ? 0.68 : 0.85));
    for (const [beat, vel] of b.bar % 2 ? [[0.5, 0.45], [2.5, 0.55]] : [[0, 0.55], [1.5, 0.45]]) {
      for (const m of voicing(b.chordAt(beat), 62, 4)) b.add('keys', 'epiano', beat, m, 0.45, vel);
    }
    for (const x of [0, 1, 1.5, 2, 3, 3.5]) b.add('drums', 'ride', x, 0, 0.5, x % 1 ? 0.55 : 0.85);
    b.add('drums', 'hat', 1, 0, 0.25, 0.8);
    b.add('drums', 'hat', 3, 0, 0.25, 0.85);
    b.add('drums', 'brush', 1, 0, 0.5, 0.5);
    b.add('drums', 'brush', 3, 0, 0.5, 0.6);
    for (let x = 0; x < 4; x++) b.add('drums', 'kick', x, 0, 0.5, 0.2);
    if (v === 0) tune(b, 'lead', 'clarinet', 0.85);
    else if (v === 1) { tune(b, 'lead', 'brass', 0.62); }
    else if (v === 2) {
      // piano chorus: loose solo built from chord tones
      let m = 72;
      for (let x = 0; x < 8; x++) {
        if (b.rng() < 0.22) continue;
        const tones = chordTones(b.chordAt(x * 0.5), 65, 86);
        const near = tones.filter((n) => Math.abs(n - m) <= 6 && n !== m);
        m = near.length ? near[Math.floor(b.rng() * near.length)] : tones[Math.floor(tones.length / 2)];
        b.add('lead', 'epiano', x * 0.5, m, 0.5, 0.55 + b.rng() * 0.25);
      }
    } else { ornament(b, 'lead', 'clarinet', 0.82); harmony(b, 'brass', 'horn', 0.4); }
    if (v >= 1 && b.i % 4 === 3) {
      for (const m of voicing(b.chordAt(3.5), 67, 3)) b.add('brass', 'brass', 3.5, m, 0.4, 0.7);
    }
    if (b.i === 7) [0, 0.5, 1].forEach((x, i) => b.add('drums', 'snare', 2.5 + x, 0, 0.3, 0.35 + i * 0.15));
    if (b.i === 0) b.add('drums', 'crash', 0, 0, 2, 0.3);
  },
};

const cabaret = {
  bpm: 152, beats: 4, swing: 0.58, jitter: 0.008, level: 1.1,
  mix: {
    bass: { gain: 0.85, send: 0.1 }, keys: { gain: 0.8, pan: -0.3, send: 0.25 },
    lead: { gain: 0.9, pan: 0.05, send: 0.35 }, brass: { gain: 0.75, pan: 0.35, send: 0.35 },
    wind: { gain: 0.7, pan: -0.4, send: 0.4 }, drums: { gain: 0.9, send: 0.2 },
  },
  sections: {
    A: section([
      ['F', 'C5:0.5 F5:0.5 A5:0.5 C6:0.5 A5:1 F5:1'], ['F', 'A5:0.5 G#5:0.5 A5:0.5 C6:0.5 D6:1 C6:1'],
      ['C7', 'A#5:0.5 A5:0.5 A#5:0.5 D6:0.5 C6:1 G5:1'], ['C7', 'E5:0.5 G5:0.5 A#5:0.5 C6:0.5 E6:1 r:1'],
      ['C7', 'D6:0.5 C6:0.5 A#5:0.5 G5:0.5 E5:1 G5:1'], ['C7', 'A#5:1 A5:0.5 G5:0.5 C6:1 A#5:1'],
      ['F', 'A5:1 F5:0.5 A5:0.5 C6:1 F6:1'], ['F7', 'D#6:1 C6:1 A5:1 r:1'],
    ]),
    B: section([
      ['Bb', 'D6:1.5 D6:0.5 A#5:1 D6:1'], ['Bdim7', 'D6:1.5 D6:0.5 B5:1 G#5:1'], ['F/C', 'C6:2 A5:1 F5:1'], ['D7', 'F#5:1 A5:1 C6:1 D6:1'],
      ['G7', 'B5:1.5 A5:0.5 G5:1 B5:1'], ['C7', 'E6:1.5 D6:0.5 C6:1 A#5:1'], ['F', 'A5:0.5 C6:0.5 F6:1 C6:0.5 A5:0.5 F5:1'], ['C7', 'G5:0.5 A5:0.5 A#5:0.5 B5:0.5 C6:2'],
    ]),
  },
  form: ['A', 'B'],
  arrange(b) {
    const v = b.pass % 4;
    for (let x = 0; x < 4; x++) {
      const c = b.chordAt(x);
      if (x % 2 === 0) {
        b.add('bass', 'tuba', x, x === 0 ? bassNote(c, 36) : fifthNote(c, 36) - 12, 1, 0.8);
        b.add('drums', 'kick', x, 0, 0.5, 0.65);
      } else {
        for (const m of voicing(c, 64, 3)) b.add('keys', 'epiano', x, m, 0.45, 0.65);
        b.add('drums', 'snare', x, 0, 0.5, 0.65);
        b.add('drums', 'tamb', x, 0, 0.5, 0.6);
      }
    }
    for (let x = 0; x < 8; x++) b.add('drums', 'hat', x * 0.5, 0, 0.25, x % 2 ? 0.7 : 0.35);
    if (v === 0) tune(b, 'lead', 'clarinet', 0.8);
    else if (v === 1) tune(b, 'lead', 'brass', 0.65);
    else if (v === 2) { tune(b, 'lead', 'brass', 0.65); harmony(b, 'brass', 'brass', 0.38); tune(b, 'wind', 'flute', 0.3, 12); }
    else { ornament(b, 'lead', 'clarinet', 0.8); harmony(b, 'brass', 'brass', 0.42); tune(b, 'wind', 'glock', 0.5, 0); }
    if (b.i % 2 === 1 && v >= 1) {
      for (const m of voicing(b.chordAt(3.5), 65, 3)) b.add('brass', 'brass', 3.5, m, 0.35, 0.55);
    }
    if (b.i === 7) {
      roll(b, 'drums', 'snare', 2, 4, 0.25, 0, 0.25, 0.8);
      b.add('drums', 'kick', 3.5, 0, 0.5, 0.8);
    }
    if (b.i === 0) b.add('drums', 'crash', 0, 0, 2, 0.55);
  },
};

const parade = {
  bpm: 114, beats: 4, jitter: 0.006, level: 1.2,
  mix: {
    tuba: { gain: 0.85, pan: 0.15, send: 0.2 }, horns: { gain: 0.8, pan: -0.3, send: 0.35 },
    lead: { gain: 0.9, send: 0.35 }, picc: { gain: 0.65, pan: 0.4, send: 0.45 },
    glock: { gain: 0.7, pan: -0.4, send: 0.5 }, drums: { gain: 0.85, send: 0.3 },
  },
  sections: {
    A: section([
      ['C', 'G4:1 C5:1 E5:0.75 E5:0.25 E5:1'], ['C', 'G5:1.5 E5:0.5 C5:2'], ['G7', 'D5:0.75 E5:0.25 F5:1 B4:1 D5:1'], ['C', 'E5:2 G4:1 r:1'],
      ['F', 'A5:1 A5:0.75 G5:0.25 F5:1 A5:1'], ['C', 'G5:1 E5:1 C6:2'], ['D7', 'A5:1 F#5:1 D5:1 A5:1'], ['G7', 'G5:2 F5:1 D5:1'],
    ]),
    B: section([
      ['F', 'C5:2 F5:1 A5:1'], ['F', 'C6:3 A5:1'], ['C7', 'A#5:2 G5:1 E5:1'], ['F', 'A5:3 r:1'],
      ['Bb', 'D6:2 C6:1 A#5:1'], ['F', 'C6:2 A5:2'], ['D7', 'A5:1 F#5:1 A5:1 C6:1'], ['G7', 'D6:2 B5:1 G5:1'],
    ]),
  },
  form: ['A', 'B'],
  arrange(b) {
    const v = b.pass % 4;
    const c = b.chordAt(0);
    b.add('tuba', 'tuba', 0, bassNote(c, 36), 1, 0.9);
    b.add('tuba', 'tuba', 2, fifthNote(c, 36) - 12, 1, 0.75);
    for (const x of [1, 3]) for (const m of voicing(b.chordAt(x), 60, 3)) b.add('horns', 'horn', x, m, 0.6, 0.55);
    b.add('drums', 'kick', 0, 0, 0.5, 0.9);
    b.add('drums', 'kick', 2, 0, 0.5, 0.75);
    // march cadence
    for (const [x, vel] of [[0, 0.5], [0.75, 0.25], [1, 0.65], [1.5, 0.3], [2, 0.5], [2.5, 0.3], [3, 0.65], [3.25, 0.25], [3.5, 0.35], [3.75, 0.4]]) {
      b.add('drums', 'snare', x, 0, 0.25, vel);
    }
    if (b.i % 4 === 0) b.add('drums', 'crash', 0, 0, 2, 0.5);
    if (v === 0) tune(b, 'lead', 'brass', 0.7);
    else if (v === 1) { tune(b, 'lead', 'brass', 0.65); tune(b, 'glock', 'glock', 0.55, 12); }
    else if (v === 2) { tune(b, 'lead', 'clarinet', 0.8); harmony(b, 'lead', 'horn', 0.45); arpeggio(b, 'picc', 'flute', 79, [0, 1, 2, 1], 0.5, 0.28); }
    else { tune(b, 'lead', 'brass', 0.68); harmony(b, 'horns', 'brass', 0.36); tune(b, 'picc', 'flute', 0.38, 12); tune(b, 'glock', 'glock', 0.35, 12); }
    if (b.i === 7) roll(b, 'drums', 'snare', 2, 4, 0.125, 0, 0.15, 0.6);
  },
};

const fireworks = {
  bpm: 84, beats: 4, jitter: 0.008, level: 0.95,
  mix: {
    pad: { gain: 0.95, send: 0.6 }, bass: { gain: 0.8, send: 0.3 }, lead: { gain: 0.95, send: 0.5 },
    choir: { gain: 0.75, pan: -0.25, send: 0.65 }, harp: { gain: 0.75, pan: -0.4, send: 0.5 },
    high: { gain: 0.7, pan: 0.35, send: 0.6 }, perc: { gain: 0.9, send: 0.5 },
  },
  sections: {
    A: section([
      ['D', 'F#5:2 A5:2'], ['A/C#', 'E5:3 A5:1'], ['Bm', 'D6:2 C#6:1 B5:1'], ['G', 'B5:3 D5:1'],
      ['D/F#', 'F#5:1 A5:1 D6:2'], ['G', 'E6:2 D6:1 B5:1'], ['Em7', 'G5:1 B5:1 E6:2'], ['A', 'C#6:3 A5:1'],
    ]),
    B: section([
      ['Bm', 'F#6:3 E6:1'], ['F#m/A', 'C#6:2 A5:2'], ['G', 'D6:1.5 E6:0.5 F#6:1 G6:1'], ['D', 'F#6:3 D6:1'],
      ['Em7', 'E6:2 G6:2'], ['F#7', 'F#6:2 A#5:1 C#6:1'], ['G', 'B5:1 D6:1 G6:2'], ['A7sus4 A', 'E6:2 C#6:2'],
    ]),
  },
  form: ['A', 'B'],
  arrange(b) {
    const v = b.pass % 4;
    pad(b, 'pad', 'strings', 62, 4, 0.7, { attack: 0.2, release: 0.8 });
    for (const s of b.segs) {
      b.add('bass', 'cello', s.start, bassNote(s.chord, 36), s.len, 0.75);
      b.add('bass', 'tuba', s.start, bassNote(s.chord, 36) - 12, Math.min(1.5, s.len), 0.45);
    }
    // surging string ostinato
    arpeggio(b, 'harp', 'harp', 62, [0, 1, 2, 3, 4, 3, 2, 1], 0.5, 0.45, 1);
    tune(b, 'lead', v === 1 ? 'violin' : 'brass', v === 1 ? 0.85 : 0.68, v === 1 ? 0 : -12);
    tune(b, 'high', 'violin', 0.5);
    if (v >= 1 || b.sec === 'B') pad(b, 'choir', 'choir', 67, 3, 0.45);
    if (v >= 2) harmony(b, 'lead', 'horn', 0.45, -12);
    if (v === 3) tune(b, 'high', 'glock', 0.4);
    b.add('perc', 'timpani', 0, rootNote(b.chordAt(0), 40), 2, 0.65);
    b.add('perc', 'timpani', 2, fifthNote(b.chordAt(2), 33), 2, 0.4);
    b.add('perc', 'kick', 0, 0, 1, 0.5);
    if (b.sec === 'B') for (const x of [1, 3]) b.add('perc', 'snare', x, 0, 0.5, 0.4);
    if (b.i === 0 || b.i === 4) b.add('perc', 'crash', 0, 0, 3, 0.7);
    if (b.i === 7) {
      b.add('perc', 'swell', 1, 0, 3, 0.9);
      roll(b, 'perc', 'timpani', 2, 4, 0.125, 45, 0.12, 0.55);
      harpGliss(b, 'harp', 3, 1, 62, 93, 0.55);
    }
  },
};

const title = {
  bpm: 66, beats: 4, jitter: 0.015, level: 1.15,
  delay: { beats: 1.5, feedback: 0.3 },
  mix: {
    pad: { gain: 0.9, send: 0.65 }, bass: { gain: 0.7, send: 0.3 },
    box: { gain: 1.0, pan: 0.15, send: 0.6, delay: 0.28 }, harp: { gain: 0.8, pan: -0.3, send: 0.55 },
    choir: { gain: 0.6, send: 0.7 },
  },
  sections: {
    A: section([
      ['Fmaj7', 'A5:1.5 C6:0.5 E6:2'], ['Em7', 'D6:1 B5:1 G5:2'], ['Dm9', 'F5:1.5 A5:0.5 E6:2'], ['Cmaj7', 'D6:1 B5:3'],
      ['Bbmaj7', 'D6:1.5 F6:0.5 E6:2'], ['Am7', 'C6:1 G5:1 E5:2'], ['Gm9', 'A5:1.5 A#5:0.5 D6:2'], ['C7sus4', 'C6:4'],
    ]),
  },
  form: ['A'],
  arrange(b) {
    const v = b.pass % 4;
    pad(b, 'pad', 'strings', 60, 4, 0.6, { attack: 0.9, release: 1.4 });
    b.add('bass', 'cello', 0, bassNote(b.chordAt(0), 36), 4, 0.5);
    arpeggio(b, 'harp', 'harp', 55, [0, 2, 4, 6, 5, 3, 4, 2], 0.5, v === 0 ? 0.28 : 0.45, 2);
    if (v === 0 || v === 2) tune(b, 'box', 'musicbox', 0.85);
    else if (v === 1) { tune(b, 'box', 'celesta', 0.8); counter(b, 'choir', 'choir', 64, 0.45); }
    else { ornament(b, 'box', 'musicbox', 0.8); pad(b, 'choir', 'choir', 62, 3, 0.35); }
    if (b.i === 0) b.add('bass', 'bell', 0, 53, 4, 0.2);
  },
};

const ride = {
  bpm: 132, beats: 4, jitter: 0.004, level: 0.95,
  mix: {
    ost: { gain: 0.8, pan: -0.3, send: 0.3 }, pad: { gain: 0.8, send: 0.45 }, bass: { gain: 0.8 },
    lead: { gain: 0.95, send: 0.45 }, high: { gain: 0.65, pan: 0.35, send: 0.5 }, drums: { gain: 0.85, send: 0.25 },
  },
  sections: {
    A: section([
      ['G', 'D5:2 G5:1 B5:1'], ['A/G', 'A5:3 E5:1'], ['Em7', 'G5:1 B5:1 D6:2'], ['Cmaj7', 'B5:3 G5:1'],
      ['G', 'D5:1 G5:1 B5:1 D6:1'], ['A/G', 'E6:2 C#6:2'], ['C', 'C6:1.5 B5:0.5 G5:1 E5:1'], ['D', 'F#5:2 A5:2'],
    ]),
    B: section([
      ['Em', 'B5:1.5 B5:0.5 G5:1 B5:1'], ['C', 'C6:2 E5:2'], ['G', 'D6:1.5 D6:0.5 B5:1 D6:1'], ['D', 'A5:2 F#5:2'],
      ['Em', 'E6:1.5 D6:0.5 B5:2'], ['C', 'C6:1 G5:1 E6:2'], ['Am7', 'C6:1 B5:1 A5:1 G5:1'], ['D', 'A5:3 r:1'],
    ]),
  },
  form: ['A', 'B'],
  arrange(b) {
    const v = b.pass % 4;
    arpeggio(b, 'ost', 'marimba', 62, [0, 2, 1, 2, 3, 2, 1, 2], 0.5, 0.65);
    pad(b, 'pad', 'strings', 62, 3, 0.55, { attack: 0.12, release: 0.35 });
    for (let x = 0; x < 8; x++) {
      if (x === 3 || x === 7) continue;
      b.add('bass', 'synthBass', x * 0.5, rootNote(b.chordAt(x * 0.5), 31), 0.5, x % 4 === 0 ? 0.7 : 0.45);
    }
    b.add('drums', 'kick', 0, 0, 0.5, 0.8);
    b.add('drums', 'kick', 2, 0, 0.5, 0.65);
    b.add('drums', 'kick', 2.5, 0, 0.5, 0.45);
    if (v >= 1) { b.add('drums', 'snare', 1, 0, 0.5, 0.55); b.add('drums', 'snare', 3, 0, 0.5, 0.65); }
    for (let x = 0; x < 8; x++) b.add('drums', 'shaker', x * 0.5, 0, 0.5, x % 2 ? 0.7 : 0.45);
    tune(b, 'lead', v === 0 ? 'horn' : v === 2 ? 'violin' : 'brass', v === 2 ? 0.85 : 0.62, v === 2 ? 0 : -12);
    if (v === 1) tune(b, 'high', 'glock', 0.45);
    if (v === 3) { tune(b, 'high', 'violin', 0.5); harmony(b, 'lead', 'horn', 0.4, -12); }
    if (b.i === 0) b.add('drums', 'crash', 0, 0, 2, 0.5);
    if (b.i === 7) [50, 47, 45, 43].forEach((m, i) => b.add('drums', 'tom', 2 + i * 0.5, m, 0.5, 0.5 + i * 0.12));
  },
};

// The Hunt (people/hunt.js): a heart going, something low turning over, and a music box that has lost its tune.
const hunt = {
  bpm: 138, beats: 4, jitter: 0.004, level: 1.0,
  mix: {
    drums: { gain: 0.95, send: 0.15 }, bass: { gain: 0.95, send: 0.1 }, pad: { gain: 0.5, pan: -0.25, send: 0.6 },
    box: { gain: 0.6, pan: 0.35, send: 0.7 }, lead: { gain: 0.5, pan: 0.1, send: 0.4 },
  },
  sections: {
    A: section([
      ['Am', 'A5:1 r:1 C6:1 B5:1'], ['Am', 'A5:2 r:2'], ['Bb', 'A#5:1 r:1 D6:1 C6:1'], ['Am', 'A5:2 r:2'],
      ['F', 'C6:1 r:1 A5:1 F5:1'], ['E7', 'G#5:2 r:2'], ['Bdim7', 'D6:1 F6:1 G#5:1 B5:1'], ['E7', 'E6:3 r:1'],
    ]),
  },
  form: ['A'],
  arrange(b) {
    const v = b.pass % 4;
    // lub-dub
    for (const at of [0, 0.5, 2, 2.5]) b.add('drums', 'kick', at, 0, 0.5, at % 1 ? 0.5 : 0.85);
    for (let x = 0; x < 8; x++) b.add('bass', 'synthBass', x * 0.5, (x === 3 || x === 6 ? fifthNote : rootNote)(b.chordAt(x * 0.5), 31), 0.4, x % 2 ? 0.45 : 0.7);
    pad(b, 'pad', v % 2 ? 'choir' : 'strings', 57, 3, 0.5, { attack: 0.3, release: 0.4 });
    if (v !== 1) tune(b, 'box', 'musicbox', 0.7);
    if (v >= 1) for (let x = 0; x < 8; x++) b.add('drums', 'shaker', x * 0.5, 0, 0.5, x % 2 ? 0.6 : 0.35);
    if (v >= 2) tune(b, 'lead', 'violin', 0.55, -12);
    if (b.i === 7) [43, 43, 47, 50].forEach((m, i) => b.add('drums', 'tom', 2 + i * 0.5, m, 0.5, 0.5 + i * 0.12));
  },
};

export const SONGS = { hunt, title, hub: promenade, court, hexwood, circuit, lagoon, revue, parade, cabaret, fireworks, ride };

// ---------------------------------------------------------------- composition

const parsed = new Map();

function bars(song) {
  let list = parsed.get(song);
  if (list) return list;
  list = [];
  for (const sec of song.form) {
    song.sections[sec].forEach((row, i) => {
      const names = row.chords.split(' ');
      const len = song.beats / names.length;
      const mel = parseBar(row.melody);
      if (Math.abs(mel.length - song.beats) > 1e-6) {
        throw new Error(`bar ${sec}${i + 1} "${row.melody}" is ${mel.length} beats, expected ${song.beats}`);
      }
      list.push({ sec, i, melody: mel.notes, segs: names.map((n, j) => ({ chord: parseChord(n), start: j * len, len })) });
    });
  }
  parsed.set(song, list);
  return list;
}

function swingTime(x, s) {
  const whole = Math.floor(x + 1e-6);
  const f = Math.max(0, x - whole);
  return whole + (f < 0.5 ? f * (s / 0.5) : s + (f - 0.5) * ((1 - s) / 0.5));
}

export function composePass(id, pass = 0) {
  const song = SONGS[id];
  if (!song) return null;
  const list = bars(song);
  const rng = seeded(hashString(id) + (pass % 8) * 7919);
  const events = [];
  const spb = 60 / song.bpm;
  list.forEach((bar, index) => {
    const at = index * song.beats;
    const chordAt = (beat) => {
      let c = bar.segs[0].chord;
      for (const s of bar.segs) if (beat >= s.start - 1e-6) c = s.chord;
      return c;
    };
    song.arrange({
      pass, rng, bar: index, sec: bar.sec, i: bar.i, len: song.beats,
      melody: bar.melody, segs: bar.segs, chordAt,
      next: list[(index + 1) % list.length].segs[0].chord,
      add(ch, inst, beat, midi, dur, vel, o) {
        let start = at + beat;
        let end = start + dur;
        if (song.swing) {
          start = swingTime(start, song.swing);
          end = swingTime(end, song.swing);
        }
        const human = song.jitter ? (rng() - 0.5) * (song.jitter / spb) : 0;
        events.push({
          beat: Math.max(0, start + human), ch, inst, midi, o,
          dur: Math.max(0.05, end - start),
          vel: Math.max(0.02, Math.min(1, vel * (0.94 + rng() * 0.12))),
        });
      },
    });
  });
  events.sort((a, b) => a.beat - b.beat);
  return { beats: list.length * song.beats, events };
}
