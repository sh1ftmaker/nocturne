// Synthesised instruments and percussion. Every voice is
//   play(kit, destination, time, midi, durationSeconds, velocity, opts)
// and cleans itself up when its sources stop. Envelopes always start from zero (no clicks).

import { mtof } from './theory.js';

export function makeKit(ctx) {
  const sr = ctx.sampleRate;
  const noise = ctx.createBuffer(1, Math.floor(sr * 2), sr);
  const nd = noise.getChannelData(0);
  for (let i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1;

  const wave = (partials) => {
    const real = new Float32Array(partials.length + 1);
    const imag = new Float32Array(partials.length + 1);
    partials.forEach((a, i) => { imag[i + 1] = a; });
    return ctx.createPeriodicWave(real, imag);
  };

  return {
    ctx,
    noise,
    plucks: new Map(),
    waves: {
      organ: wave([1, 0.7, 0.45, 0.5, 0.05, 0.28, 0, 0.18]),
      reed: wave([1, 0.55, 0.7, 0.35, 0.4, 0.18, 0.2, 0.08, 0.1]),
      flute: wave([1, 0.18, 0.07, 0.02]),
      clarinet: wave([1, 0.03, 0.42, 0.04, 0.2, 0.02, 0.1]),
      pulse: wave([1, 0.72, 0.38, 0.05, -0.2, -0.25, -0.1, 0.05]),
      tuba: wave([1, 0.6, 0.36, 0.2, 0.1, 0.05]),
    },
  };
}

// ---------------------------------------------------------------- building blocks

function osc(k, type, freq, t, end, dest, detune = 0) {
  const o = k.ctx.createOscillator();
  if (typeof type === 'string') o.type = type;
  else o.setPeriodicWave(type);
  o.frequency.setValueAtTime(freq, t);
  if (detune) o.detune.setValueAtTime(detune, t);
  o.connect(dest);
  o.start(t);
  o.stop(end);
  return o;
}

function noiseSrc(k, t, end, dest) {
  const s = k.ctx.createBufferSource();
  s.buffer = k.noise;
  s.loop = true;
  s.connect(dest);
  s.start(t, Math.random() * 1.5);
  s.stop(end);
  return s;
}

function filter(k, type, freq, q, dest) {
  const f = k.ctx.createBiquadFilter();
  f.type = type;
  f.frequency.value = Math.min(freq, k.ctx.sampleRate * 0.45);
  f.Q.value = q;
  f.connect(dest);
  return f;
}

/** Attack / decay-to-sustain / release. Returns the gain node and the time it is silent. */
export function adsr(k, dest, t, dur, peak, a, d, s, r) {
  const g = k.ctx.createGain();
  g.gain.value = 0;
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(peak, t + a);
  g.gain.setTargetAtTime(peak * s, t + a, Math.max(0.002, d / 3));
  const rel = Math.max(t + dur, t + a + 0.005);
  g.gain.setTargetAtTime(0, rel, Math.max(0.003, r / 4));
  g.connect(dest);
  return { g, end: rel + r * 1.8 };
}

/** Struck envelope: fast attack, exponential decay. */
export function perc(k, dest, t, peak, decay, attack = 0.003) {
  const g = k.ctx.createGain();
  const p = Math.max(0.0002, peak);
  g.gain.value = 0;
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(p, t + attack);
  g.gain.exponentialRampToValueAtTime(p * 0.001, t + attack + decay);
  g.gain.linearRampToValueAtTime(0, t + attack + decay + 0.012);
  g.connect(dest);
  return { g, end: t + attack + decay + 0.02 };
}

function done(source, node) {
  source.onended = () => node.disconnect();
}

function vibrato(k, targets, t, end, rate, cents, delay = 0.18) {
  const depth = k.ctx.createGain();
  depth.gain.value = 0;
  depth.gain.setValueAtTime(0, t);
  depth.gain.setValueAtTime(0, t + delay);
  depth.gain.linearRampToValueAtTime(cents, t + delay + 0.25);
  const lfo = osc(k, 'sine', rate, t, end, depth);
  for (const o of targets) depth.connect(o.detune);
  return lfo;
}

/** Karplus-Strong plucked string, rendered once per pitch and cached. */
function pluckBuffer(k, midi, bright) {
  const key = `${midi}:${bright}`;
  let hit = k.plucks.get(key);
  if (hit) return hit;
  const sr = k.ctx.sampleRate;
  const f = mtof(midi);
  const N = Math.max(2, Math.floor(sr / f - 0.5));
  const seconds = midi < 60 ? 2.2 : 1.7;
  const len = Math.floor(sr * seconds);
  const buf = k.ctx.createBuffer(1, len, sr);
  const y = buf.getChannelData(0);
  let lp = 0;
  let mean = 0;
  for (let i = 0; i < N; i++) {
    lp += bright * (Math.random() * 2 - 1 - lp);
    y[i] = lp;
    mean += lp / N;
  }
  for (let i = 0; i < N; i++) y[i] -= mean;
  const g = Math.pow(10, -3 / (f * (midi < 60 ? 2.6 : 1.8)));
  for (let i = N; i < len; i++) y[i] = g * 0.5 * (y[i - N] + (i - N - 1 >= 0 ? y[i - N - 1] : 0));
  let peak = 0;
  for (let i = 0; i < len; i++) peak = Math.max(peak, Math.abs(y[i]));
  const norm = peak > 0 ? 1 / peak : 1;
  const fadeIn = Math.floor(sr * 0.002);
  const fadeOut = Math.floor(sr * 0.15);
  for (let i = 0; i < len; i++) {
    let w = norm;
    if (i < fadeIn) w *= i / fadeIn;
    if (i > len - fadeOut) w *= (len - i) / fadeOut;
    y[i] *= w;
  }
  hit = { buf, rate: f / (sr / (N + 0.5)), seconds };
  k.plucks.set(key, hit);
  return hit;
}

function pluck(bright, level, cutoff) {
  return (k, out, t, midi, dur, vel) => {
    const p = pluckBuffer(k, midi, bright);
    const g = k.ctx.createGain();
    g.gain.value = vel * level;
    g.connect(out);
    const s = k.ctx.createBufferSource();
    s.buffer = p.buf;
    s.playbackRate.value = p.rate;
    s.connect(cutoff ? filter(k, 'lowpass', cutoff, 0.5, g) : g);
    s.start(t);
    s.stop(t + p.seconds / p.rate);
    done(s, g);
  };
}

/** Sum of decaying sine partials: bells, boxes, bars. partials = [ratio, gain, decayScale] */
function struck(partials, level, decay) {
  return (k, out, t, midi, dur, vel, o = {}) => {
    const f = mtof(midi);
    const dec = (o.decay ?? decay) * Math.min(1.4, Math.max(0.55, 700 / f + 0.35));
    const bus = k.ctx.createGain();
    bus.connect(out);
    let last = null;
    let longest = 0;
    for (const [ratio, gain, scale] of partials) {
      if (f * ratio > 11000) continue;
      const e = perc(k, bus, t, vel * level * gain, dec * scale, 0.004);
      const src = osc(k, 'sine', f * ratio, t, e.end, e.g);
      if (e.end > longest) { longest = e.end; last = src; }
    }
    if (last) done(last, bus);
  };
}

// ---------------------------------------------------------------- pitched instruments

const musicbox = struck([[1, 1, 1], [3.01, 0.24, 0.35], [5.98, 0.1, 0.14], [2, 0.12, 0.5]], 0.2, 1.5);
const celesta = struck([[1, 1, 1], [2, 0.3, 0.55], [4.02, 0.14, 0.2]], 0.2, 1.3);
const glock = struck([[1, 1, 1], [2.76, 0.3, 0.3], [5.4, 0.1, 0.12]], 0.13, 1.1);
const bellTone = struck([[0.5, 0.35, 1], [1, 1, 0.8], [1.19, 0.4, 0.6], [1.5, 0.3, 0.5], [2, 0.45, 0.45], [2.74, 0.25, 0.3], [4.07, 0.12, 0.2]], 0.15, 3.2);
const marimba = struck([[1, 1, 1], [3.93, 0.28, 0.15]], 0.24, 0.55);

function vibes(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, Math.min(dur + 0.2, 2.4), vel * 0.2, 0.006, 1.8, 0.2, 0.5);
  const trem = k.ctx.createGain();
  trem.gain.value = 0.82;
  trem.connect(e.g);
  const depth = k.ctx.createGain();
  depth.gain.value = 0.18;
  depth.connect(trem.gain);
  osc(k, 'sine', 5.2, t, e.end, depth);
  const main = osc(k, 'sine', f, t, e.end, trem);
  const hi = perc(k, trem, t, 0.18, 0.22);
  osc(k, 'sine', f * 4, t, hi.end, hi.g);
  done(main, e.g);
}

function strings(k, out, t, midi, dur, vel, o = {}) {
  const f = mtof(midi);
  const a = o.attack ?? 0.28;
  const e = adsr(k, out, t, dur, vel * 0.055, a, 0.6, 0.85, o.release ?? 0.55);
  const lp = filter(k, 'lowpass', Math.min(5200, f * 3.5 + 900), 0.4, e.g);
  const a1 = osc(k, 'sawtooth', f, t, e.end, lp, -8);
  const a2 = osc(k, 'sawtooth', f, t, e.end, lp, 7);
  vibrato(k, [a1, a2], t, e.end, 5.1, 7, 0.3);
  done(a1, e.g);
}

function violin(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.96, vel * 0.085, 0.09, 0.5, 0.8, 0.3);
  const lp = filter(k, 'lowpass', Math.min(6000, f * 4 + 600), 0.8, e.g);
  const a = osc(k, 'sawtooth', f, t, e.end, lp, -3);
  const b = osc(k, 'triangle', f, t, e.end, lp, 4);
  vibrato(k, [a, b], t, e.end, 5.6, 14, 0.16);
  done(a, e.g);
}

function cello(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.95, vel * 0.11, 0.1, 0.5, 0.8, 0.4);
  const lp = filter(k, 'lowpass', 520 + f * 2, 0.5, e.g);
  const a = osc(k, 'sawtooth', f, t, e.end, lp);
  osc(k, 'sine', f, t, e.end, lp);
  vibrato(k, [a], t, e.end, 4.8, 8, 0.3);
  done(a, e.g);
}

function organ(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.9, vel * 0.07, 0.022, 0.2, 0.9, 0.09);
  const lp = filter(k, 'lowpass', 3400, 0.4, e.g);
  const a = osc(k, k.waves.organ, f, t, e.end, lp, -6);
  const b = osc(k, k.waves.organ, f, t, e.end, lp, 6);
  vibrato(k, [a, b], t, e.end, 6.4, 9, 0.02);
  done(a, e.g);
}

function accordion(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.93, vel * 0.06, 0.055, 0.35, 0.82, 0.14);
  const lp = filter(k, 'lowpass', Math.min(4200, f * 4 + 800), 0.6, e.g);
  const a = osc(k, k.waves.reed, f, t, e.end, lp, -9);
  osc(k, k.waves.reed, f, t, e.end, lp, 8);
  done(a, e.g);
}

function flute(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.94, vel * 0.12, 0.055, 0.3, 0.85, 0.16);
  const a = osc(k, k.waves.flute, f, t, e.end, e.g);
  vibrato(k, [a], t, e.end, 5.3, 13);
  const breath = k.ctx.createGain();
  breath.gain.value = 0.09;
  breath.connect(e.g);
  noiseSrc(k, t, e.end, filter(k, 'bandpass', f * 2, 2.5, breath));
  done(a, e.g);
}

function clarinet(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.9, vel * 0.11, 0.035, 0.3, 0.82, 0.12);
  const lp = filter(k, 'lowpass', Math.min(5000, f * 5 + 400), 0.8, e.g);
  const a = osc(k, k.waves.clarinet, f, t, e.end, lp);
  a.frequency.setValueAtTime(f * 0.975, t);
  a.frequency.exponentialRampToValueAtTime(f, t + 0.06);
  vibrato(k, [a], t, e.end, 5.4, 15, 0.22);
  done(a, e.g);
}

function brassLike(level, attack, bright) {
  return (k, out, t, midi, dur, vel) => {
    const f = mtof(midi);
    const e = adsr(k, out, t, dur * 0.9, vel * level, attack, 0.3, 0.78, 0.18);
    const lp = filter(k, 'lowpass', f * 1.5, 1.1, e.g);
    lp.frequency.setValueAtTime(f * 1.2, t);
    lp.frequency.linearRampToValueAtTime(Math.min(8000, f * bright), t + attack * 1.4);
    lp.frequency.setTargetAtTime(Math.min(6000, f * bright * 0.6), t + attack * 1.4, 0.18);
    const a = osc(k, 'sawtooth', f, t, e.end, lp, -5);
    const b = osc(k, 'sawtooth', f, t, e.end, lp, 6);
    vibrato(k, [a, b], t, e.end, 5.2, 9, 0.3);
    done(a, e.g);
  };
}

const brass = brassLike(0.075, 0.035, 6);
const horn = brassLike(0.085, 0.09, 3.2);

function epiano(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur, vel * 0.14, 0.005, 1.3, 0.15, 0.22);
  const car = osc(k, 'sine', f, t, e.end, e.g);
  const idx = k.ctx.createGain();
  idx.gain.setValueAtTime(f * (0.6 + vel * 0.9), t);
  idx.gain.setTargetAtTime(f * 0.12, t, 0.18);
  idx.connect(car.frequency);
  osc(k, 'sine', f, t, e.end, idx);
  const tine = perc(k, e.g, t, 0.12, 0.09);
  osc(k, 'sine', Math.min(9000, f * 7), t, tine.end, tine.g);
  done(car, e.g);
}

function synthLead(k, out, t, midi, dur, vel, o = {}) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.92, vel * 0.07, 0.016, 0.4, 0.75, 0.25);
  const lp = filter(k, 'lowpass', 2000, 2.2, e.g);
  lp.frequency.setValueAtTime(5200, t);
  lp.frequency.setTargetAtTime(2100, t, 0.2);
  const a = osc(k, 'sawtooth', f, t, e.end, lp, -9);
  const b = osc(k, 'square', f, t, e.end, lp, 8);
  if (o.from != null) {
    for (const v of [a, b]) {
      v.frequency.setValueAtTime(mtof(o.from), t);
      v.frequency.exponentialRampToValueAtTime(f, t + 0.07);
    }
  }
  vibrato(k, [a, b], t, e.end, 5.5, 14, 0.25);
  done(a, e.g);
}

function synthPad(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur, vel * 0.035, 0.3, 0.8, 0.85, 0.7);
  const lp = filter(k, 'lowpass', 900, 0.8, e.g);
  lp.frequency.setValueAtTime(700, t);
  lp.frequency.linearRampToValueAtTime(2100, t + dur * 0.8 + 0.05);
  const a = osc(k, 'sawtooth', f, t, e.end, lp, -13);
  osc(k, 'sawtooth', f, t, e.end, lp, 0);
  osc(k, 'sawtooth', f, t, e.end, lp, 12);
  done(a, e.g);
}

function synthBass(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.85, vel * 0.15, 0.006, 0.18, 0.7, 0.07);
  const lp = filter(k, 'lowpass', 300, 3, e.g);
  lp.frequency.setValueAtTime(1300, t);
  lp.frequency.setTargetAtTime(260, t, 0.07);
  const a = osc(k, 'sawtooth', f, t, e.end, lp);
  osc(k, 'square', f / 2, t, e.end, lp);
  done(a, e.g);
}

function arp(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = perc(k, out, t, vel * 0.075, Math.max(0.09, dur * 1.4), 0.004);
  const lp = filter(k, 'lowpass', 3000, 3, e.g);
  lp.frequency.setValueAtTime(4800, t);
  lp.frequency.setTargetAtTime(900, t, 0.06);
  done(osc(k, k.waves.pulse, f, t, e.end, lp), e.g);
}

function upright(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.85, vel * 0.25, 0.008, 0.5, 0.25, 0.1);
  const lp = filter(k, 'lowpass', 900, 0.8, e.g);
  lp.frequency.setValueAtTime(1400, t);
  lp.frequency.setTargetAtTime(380, t, 0.09);
  const a = osc(k, 'triangle', f, t, e.end, lp);
  a.frequency.setValueAtTime(f * 1.025, t);
  a.frequency.exponentialRampToValueAtTime(f, t + 0.05);
  osc(k, 'sine', f, t, e.end, e.g);
  done(a, e.g);
}

function tuba(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur * 0.7, vel * 0.19, 0.028, 0.2, 0.75, 0.1);
  done(osc(k, k.waves.tuba, f, t, e.end, filter(k, 'lowpass', 620, 0.7, e.g)), e.g);
}

function choir(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = adsr(k, out, t, dur, vel * 0.1, 0.4, 0.6, 0.9, 0.8);
  const mix = k.ctx.createGain();
  for (const [ff, q, g] of [[720, 5, 1], [1140, 7, 0.7], [2750, 9, 0.28]]) {
    const gn = k.ctx.createGain();
    gn.gain.value = g;
    gn.connect(e.g);
    mix.connect(filter(k, 'bandpass', ff, q, gn));
  }
  const a = osc(k, 'sawtooth', f, t, e.end, mix, -10);
  const b = osc(k, 'sawtooth', f, t, e.end, mix, 9);
  vibrato(k, [a, b], t, e.end, 5, 16, 0.1);
  done(a, e.g);
}

// ---------------------------------------------------------------- percussion

function noiseHit(type, freq, q, level, decay, attack = 0.002) {
  return (k, out, t, midi, dur, vel) => {
    const e = perc(k, out, t, vel * level, decay, attack);
    done(noiseSrc(k, t, e.end, filter(k, type, freq, q, e.g)), e.g);
  };
}

function kick(k, out, t, midi, dur, vel) {
  const e = perc(k, out, t, vel * 0.42, 0.28, 0.003);
  const o = osc(k, 'sine', 120, t, e.end, e.g);
  o.frequency.exponentialRampToValueAtTime(46, t + 0.11);
  done(o, e.g);
}

function snare(k, out, t, midi, dur, vel) {
  const n = perc(k, out, t, vel * 0.16, 0.17);
  done(noiseSrc(k, t, n.end, filter(k, 'highpass', 1500, 0.6, n.g)), n.g);
  const b = perc(k, out, t, vel * 0.12, 0.09);
  const o = osc(k, 'triangle', 215, t, b.end, b.g);
  o.frequency.exponentialRampToValueAtTime(160, t + 0.08);
  done(o, b.g);
}

function gatedSnare(k, out, t, midi, dur, vel) {
  const g = adsr(k, out, t, 0.2, vel * 0.15, 0.003, 0.25, 0.6, 0.03);
  done(noiseSrc(k, t, g.end, filter(k, 'bandpass', 1900, 0.6, g.g)), g.g);
  const b = perc(k, out, t, vel * 0.16, 0.12);
  const o = osc(k, 'sine', 230, t, b.end, b.g);
  o.frequency.exponentialRampToValueAtTime(150, t + 0.1);
  done(o, b.g);
}

function tom(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = perc(k, out, t, vel * 0.28, 0.32);
  const o = osc(k, 'sine', f * 1.5, t, e.end, e.g);
  o.frequency.exponentialRampToValueAtTime(f, t + 0.1);
  done(o, e.g);
}

function timpani(k, out, t, midi, dur, vel) {
  const f = mtof(midi);
  const e = perc(k, out, t, vel * 0.32, 1.3, 0.006);
  const o = osc(k, 'sine', f * 1.08, t, e.end, e.g);
  o.frequency.exponentialRampToValueAtTime(f, t + 0.12);
  const h = perc(k, out, t, vel * 0.09, 0.45);
  osc(k, 'sine', f * 1.5, t, h.end, h.g);
  const n = perc(k, out, t, vel * 0.08, 0.06);
  noiseSrc(k, t, n.end, filter(k, 'lowpass', 600, 0.7, n.g));
  done(o, e.g);
}

function cymbal(level, decay, attack, hp) {
  return (k, out, t, midi, dur, vel) => {
    const e = perc(k, out, t, vel * level, decay, attack);
    done(noiseSrc(k, t, e.end, filter(k, 'highpass', hp, 0.7, e.g)), e.g);
    const m = perc(k, out, t, vel * level * 0.35, decay * 0.6, attack);
    const bp = filter(k, 'bandpass', 8200, 1.5, m.g);
    for (const fq of [3120, 4170, 5430]) osc(k, 'square', fq, t, m.end, bp);
  };
}

/** Reverse-style swell that peaks after `dur` seconds. */
function swell(k, out, t, midi, dur, vel) {
  const e = adsr(k, out, t, dur, vel * 0.07, Math.max(0.2, dur), 0.4, 0.9, 0.9);
  done(noiseSrc(k, t, e.end, filter(k, 'highpass', 4200, 0.5, e.g)), e.g);
}

function ride(k, out, t, midi, dur, vel) {
  const e = perc(k, out, t, vel * 0.032, 0.6);
  const hp = filter(k, 'highpass', 5200, 0.7, e.g);
  done(noiseSrc(k, t, e.end, hp), e.g);
  const p = perc(k, out, t, vel * 0.018, 0.4);
  osc(k, 'square', 3150, t, p.end, filter(k, 'bandpass', 5300, 3, p.g));
}

function wood(k, out, t, midi, dur, vel) {
  const e = perc(k, out, t, vel * 0.13, 0.07);
  done(osc(k, 'sine', mtof(midi || 84), t, e.end, e.g), e.g);
}

const triangleHit = struck([[1, 1, 1], [1.51, 0.7, 0.8], [2.33, 0.45, 0.6]], 0.03, 1.1);

export const INSTRUMENTS = {
  strings, violin, cello, organ, accordion, flute, clarinet, brass, horn, epiano,
  synthLead, synthPad, synthBass, arp, upright, tuba, choir,
  harp: pluck(0.55, 0.2, 5200),
  guitar: pluck(0.35, 0.2, 2600),
  pizz: pluck(0.25, 0.24, 1700),
  musicbox, celesta, glock, bell: bellTone, marimba, vibes,
  kick, snare, gsnare: gatedSnare, tom, timpani, swell, ride, wood,
  hat: noiseHit('highpass', 7600, 0.8, 0.06, 0.045),
  ohat: noiseHit('highpass', 6800, 0.8, 0.055, 0.24),
  brush: noiseHit('bandpass', 2600, 0.7, 0.085, 0.16, 0.018),
  shaker: noiseHit('bandpass', 6400, 1.4, 0.065, 0.075, 0.02),
  tamb: noiseHit('bandpass', 8800, 2.5, 0.11, 0.13, 0.004),
  clap: noiseHit('bandpass', 1500, 1.1, 0.2, 0.11),
  crash: cymbal(0.085, 2.2, 0.004, 3600),
  triangle: (k, out, t, midi, dur, vel) => triangleHit(k, out, t, midi || 100, dur, vel),
};

export { osc, noiseSrc, filter };
