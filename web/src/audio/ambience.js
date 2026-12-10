// Positional ambience. Beds are seamless loops rendered on first use; an emitter only runs
// while the listener is in range. Positions are three.js space: (bx, bz, -by).

import { INSTRUMENTS } from './instruments.js';
import { tone, sweep } from './sfx.js';
import { spatialise } from './util.js';

const SR = 22050;
const rand = (a, b) => a + Math.random() * (b - a);

// ---------------------------------------------------------------- loop synthesis
// Everything is written circularly (index modulo length), so loops have no seam.

/** One-pole low-passed noise, run twice around so the filter state wraps cleanly. */
function loopNoise(n, cutoff) {
  const white = new Float32Array(n);
  for (let i = 0; i < n; i++) white[i] = Math.random() * 2 - 1;
  const out = new Float32Array(n);
  const a = 1 - Math.exp((-2 * Math.PI * cutoff) / SR);
  let y = 0;
  for (let pass = 0; pass < 2; pass++) {
    for (let i = 0; i < n; i++) {
      y += a * (white[i] - y);
      out[i] = y;
    }
  }
  return out;
}

function addBlip(d, at, freq, dur, amp, glide = 1) {
  const len = Math.floor(dur * SR);
  const start = Math.floor(at * SR);
  let phase = 0;
  for (let i = 0; i < len; i++) {
    const x = i / len;
    phase += (2 * Math.PI * freq * (1 + (glide - 1) * x)) / SR;
    d[(start + i) % d.length] += Math.sin(phase) * Math.sin(Math.PI * x) ** 2 * amp;
  }
}

const RECIPES = {
  crowd(d, secs) {
    // babble: hundreds of overlapping syllables around vowel formants
    for (let v = 0; v < 26; v++) {
      const pitch = rand(0.8, 1.35);
      let at = rand(0, secs);
      const phrase = Math.floor(rand(5, 14));
      for (let s = 0; s < phrase; s++) {
        const dur = rand(0.09, 0.24);
        const amp = rand(0.02, 0.07);
        const f1 = rand(260, 720) * pitch;
        addBlip(d, at, f1, dur, amp, rand(0.9, 1.12));
        addBlip(d, at, f1 * rand(1.9, 3.1), dur * 0.9, amp * 0.32, rand(0.92, 1.1));
        at += dur * rand(0.85, 1.5);
      }
    }
    const bed = loopNoise(d.length, 500);
    for (let i = 0; i < d.length; i++) d[i] += bed[i] * 0.22;
  },
  fountain(d, secs) {
    const hi = loopNoise(d.length, 6500);
    const lo = loopNoise(d.length, 900);
    for (let i = 0; i < d.length; i++) d[i] = (hi[i] - lo[i]) * 0.55 + lo[i] * 0.2;
    for (let n = 0; n < 520; n++) addBlip(d, rand(0, secs), rand(900, 3600), rand(0.008, 0.03), rand(0.015, 0.09), rand(1.1, 1.7));
  },
  waterfall(d, secs) {
    const a = loopNoise(d.length, 2200);
    const b = loopNoise(d.length, 260);
    for (let i = 0; i < d.length; i++) {
      const swell = 1 + 0.14 * Math.sin((2 * Math.PI * 3 * i) / d.length) + 0.08 * Math.sin((2 * Math.PI * 11 * i) / d.length);
      d[i] = (a[i] * 0.7 + b[i] * 1.8) * swell;
    }
    for (let n = 0; n < 180; n++) addBlip(d, rand(0, secs), rand(300, 1100), rand(0.02, 0.05), rand(0.02, 0.07), rand(1.2, 2));
  },
  lapping(d, secs) {
    const n = loopNoise(d.length, 900);
    for (let i = 0; i < d.length; i++) {
      const x = i / d.length;
      const wave = Math.max(0, Math.sin(2 * Math.PI * 3 * x)) ** 3 + 0.7 * Math.max(0, Math.sin(2 * Math.PI * 5 * x + 2)) ** 4;
      d[i] = n[i] * (0.14 + wave);
    }
    for (let k = 0; k < 60; k++) addBlip(d, rand(0, secs), rand(250, 700), rand(0.03, 0.09), rand(0.02, 0.07), rand(1.3, 2));
  },
  neon(d) {
    const secs = d.length / SR;
    const f = Math.round(100 * secs) / secs;       // whole cycles in the loop
    const grit = loopNoise(d.length, 3000);
    const flicker = loopNoise(d.length, 4);
    for (let i = 0; i < d.length; i++) {
      const t = i / SR;
      let s = 0;
      for (let h = 1; h <= 9; h++) s += Math.sin(2 * Math.PI * f * h * t) / h ** (h % 2 ? 0.9 : 1.6);
      const buzz = Math.max(0, Math.sin(2 * Math.PI * f * t)) ** 8;
      d[i] = (s * 0.22 + grit[i] * buzz * 0.9) * (1 + Math.max(-0.6, Math.min(0.6, flicker[i] * 9)));
    }
  },
  crickets(d, secs) {
    for (let c = 0; c < 4; c++) {
      const f = rand(3900, 4900);
      const period = secs / Math.round(secs / rand(0.55, 1.1));
      const offset = rand(0, period);
      const amp = rand(0.04, 0.12);
      for (let at = offset; at < secs; at += period) {
        for (let p = 0; p < 4; p++) addBlip(d, at + p * 0.032, f, 0.022, amp);
      }
    }
  },
  wind(d) {
    const a = loopNoise(d.length, 700);
    const b = loopNoise(d.length, 150);
    for (let i = 0; i < d.length; i++) {
      const x = i / d.length;
      const gust = 0.55 + 0.3 * Math.sin(2 * Math.PI * x) + 0.15 * Math.sin(2 * Math.PI * 3 * x + 1);
      d[i] = (a[i] - b[i]) * gust * gust;
    }
  },
};

const LENGTH = { crowd: 9, fountain: 5, waterfall: 5, lapping: 11, neon: 4, crickets: 7, wind: 12 };

function renderLoop(ctx, type) {
  const secs = LENGTH[type];
  const buf = ctx.createBuffer(1, SR * secs, SR);
  const d = buf.getChannelData(0);
  RECIPES[type](d, secs);
  let sum = 0;
  for (let i = 0; i < d.length; i++) sum += d[i] * d[i];
  const rms = Math.sqrt(sum / d.length) || 1;
  const g = 0.16 / rms;
  for (let i = 0; i < d.length; i++) d[i] = Math.max(-0.95, Math.min(0.95, d[i] * g));
  return buf;
}

// ---------------------------------------------------------------- placement

//        type        x     y    z     level ref  max
const PLACES = [
  ['fountain', 0, 2, 0, 0.55, 8, 46],
  ['waterfall', 150, 3, 122, 0.8, 10, 85],
  ['lapping', 112, 0, 100, 0.5, 34, 75],
  ['lapping', 74, 0, 92, 0.35, 5, 30],
  ['neon', 86, 3, 12, 0.1, 4, 28],
  ['neon', 112, 3, 16, 0.12, 4, 30],
  ['neon', 118, 3, -2, 0.08, 4, 26],
  ['neon', -78, 4, 70, 0.08, 4, 24],
  ['crowd', 0, 1.5, 115, 0.32, 14, 55],     // entrance plaza
  ['crowd', 0, 1.5, 0, 0.3, 16, 60],        // hub
  ['crowd', 0, 1.5, -76, 0.22, 14, 50],     // court
  ['crowd', -94, 1.5, -14, 0.32, 14, 55],   // hexwood booths
  ['crowd', 105, 1.5, -4, 0.36, 14, 58],    // circuit
  ['crowd', 68, 1.5, 68, 0.3, 8, 40],       // Siren's Kiss terrace
  ['crowd', -106, 1.5, 102, 0.3, 12, 48],   // revue seats
  ['crickets', -26, 1, -88, 0.16, 8, 38],
  ['crickets', 30, 1, -100, 0.14, 8, 36],
  ['crickets', 14, 1, 56, 0.12, 6, 28],
  ['crickets', -112, 1, -62, 0.18, 14, 55],
  ['wind', -136, 8, 8, 0.4, 20, 70],        // manor
  ['wind', -135, 21, -50, 0.3, 14, 55],     // ferris wheel
  ['wind', 0, 30, -140, 0.22, 40, 90],      // castle heights
];

// Occasional one-shots that give each district a voice.
const SPOTS = [
  { x: -128, y: 8, z: 2, max: 80, every: [9, 22], play: owl },
  { x: 112, y: 3, z: 96, max: 90, every: [11, 26], play: buoy },
  { x: 150, y: 12, z: -50, max: 85, every: [14, 30], play: coasterPass },
  { x: 0, y: 14, z: -118, max: 80, every: [16, 34], play: chimes },
  { x: 112, y: 3, z: 16, max: 45, every: [4, 11], play: arcadeBlips },
];

function owl(k, out, t) {
  for (const [at, dur] of [[0, 0.28], [0.45, 0.14], [0.66, 0.5]]) tone(k, out, t + at, 'sine', 395, 350, dur, 0.14, 0.05);
}
function buoy(k, out, t) {
  INSTRUMENTS.bell(k, out, t, 69, 2, 0.55);
  INSTRUMENTS.bell(k, out, t + 0.9, 69, 2, 0.35);
}
function coasterPass(k, out, t) {
  sweep(k, out, t, 2.4, 140, 700, 0.3, { type: 'lowpass', q: 0.8, attack: 1.4, release: 0.9 });
  for (let i = 0; i < 4; i++) tone(k, out, t + 1.1 + i * 0.13, 'triangle', rand(700, 900), rand(1000, 1300), 0.5, 0.018, 0.12);
}
function chimes(k, out, t) {
  const notes = [79, 83, 86, 91];
  for (let i = 0; i < 4; i++) INSTRUMENTS.celesta(k, out, t + i * rand(0.18, 0.4), notes[Math.floor(rand(0, 4))], 1, rand(0.25, 0.5));
}
function arcadeBlips(k, out, t) {
  const base = Math.floor(rand(72, 84));
  [0, 4, 7, 12].forEach((s, i) => tone(k, out, t + i * 0.07, 'square', 440 * 2 ** ((base + s - 69) / 12), 440 * 2 ** ((base + s - 69) / 12), 0.06, 0.03));
}

// ---------------------------------------------------------------- runtime

export class Ambience {
  constructor(kit, dest, reverb) {
    this.kit = kit;
    this.dest = dest;
    this.reverb = reverb;
    this.buffers = new Map();
    this.emitters = PLACES.map(([type, x, y, z, level, ref, max]) => ({ type, pos: { x, y, z }, level, ref, max, live: null }));
    this.spots = SPOTS.map((s) => ({ ...s, wait: rand(2, s.every[1]) }));
    this.accum = 1;
  }

  start(e) {
    const ctx = this.kit.ctx;
    let buf = this.buffers.get(e.type);
    if (!buf) {
      buf = renderLoop(ctx, e.type);
      this.buffers.set(e.type, buf);
    }
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.loop = true;
    const gain = ctx.createGain();
    gain.gain.value = 0;
    const pan = ctx.createStereoPanner ? ctx.createStereoPanner() : null;
    src.connect(gain);
    if (pan) {
      gain.connect(pan);
      pan.connect(this.dest);
    } else {
      gain.connect(this.dest);
    }
    src.start(ctx.currentTime, Math.random() * buf.duration);
    e.live = { src, gain, pan };
  }

  stop(e) {
    const { src, gain, pan } = e.live;
    src.onended = () => { gain.disconnect(); pan?.disconnect(); };
    gain.gain.setTargetAtTime(0, this.kit.ctx.currentTime, 0.1);
    src.stop(this.kit.ctx.currentTime + 0.8);
    e.live = null;
  }

  update(listener, dt) {
    const ctx = this.kit.ctx;
    this.accum += dt;
    if (this.accum >= 0.08) {
      this.accum = 0;
      let started = false;
      for (const e of this.emitters) {
        const s = spatialise(listener, e.pos, e.ref, e.max);
        if (s.distance < e.max) {
          if (!e.live) {
            if (started && !this.buffers.has(e.type)) continue;   // render at most one loop per tick
            this.start(e);
            started = true;
          }
          e.live.gain.gain.setTargetAtTime(s.gain * e.level, ctx.currentTime, 0.15);
          e.live.pan?.pan.setTargetAtTime(s.pan, ctx.currentTime, 0.1);
        } else if (e.live && s.distance > e.max + 4) {
          this.stop(e);
        }
      }
    }
    for (const spot of this.spots) {
      spot.wait -= dt;
      if (spot.wait > 0) continue;
      spot.wait = rand(spot.every[0], spot.every[1]);
      const s = spatialise(listener, spot, spot.max * 0.2, spot.max);
      if (s.gain < 0.02) continue;
      const g = ctx.createGain();
      g.gain.value = s.gain * 0.7;
      let out = g;
      if (ctx.createStereoPanner) {
        out = ctx.createStereoPanner();
        out.pan.value = s.pan;
        g.connect(out);
      }
      out.connect(this.dest);
      if (this.reverb) out.connect(this.reverb);
      spot.play(this.kit, g, ctx.currentTime + 0.05);
      setTimeout(() => { g.disconnect(); out.disconnect(); }, 7000);
    }
  }
}
