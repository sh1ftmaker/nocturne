// Sound effects. Each is (kit, out, t) => void; `out` is already positioned and scaled.
// Crowd sounds are rendered once into buffers and cached.

import { INSTRUMENTS, adsr, perc, osc, noiseSrc, filter } from './instruments.js';
import { mtof } from './theory.js';

const rand = (a, b) => a + Math.random() * (b - a);

/** Noise through a filter whose frequency moves, with a smooth swell envelope. */
function sweep(k, out, t, dur, from, to, level, { type = 'bandpass', q = 1.4, attack = 0.05, release = 0.15 } = {}) {
  const e = adsr(k, out, t, dur, level, attack, dur, 0.7, release);
  const f = filter(k, type, from, q, e.g);
  f.frequency.setValueAtTime(from, t);
  f.frequency.exponentialRampToValueAtTime(to, t + dur);
  noiseSrc(k, t, e.end, f).onended = () => e.g.disconnect();
}

function tone(k, out, t, type, from, to, dur, level, attack = 0.004) {
  const e = perc(k, out, t, level, dur, attack);
  const o = osc(k, type, from, t, e.end, e.g);
  if (to !== from) o.frequency.exponentialRampToValueAtTime(to, t + dur);
  o.onended = () => e.g.disconnect();
}

function burstNoise(k, out, t, type, freq, q, level, decay, attack = 0.001) {
  const e = perc(k, out, t, level, decay, attack);
  noiseSrc(k, t, e.end, filter(k, type, freq, q, e.g)).onended = () => e.g.disconnect();
}

const note = (name, k, out, t, midi, dur, vel, o) => INSTRUMENTS[name](k, out, t, midi, dur, vel, o);

// ---------------------------------------------------------------- rendered crowd buffers

const cache = new WeakMap();

function cached(k, name, make) {
  let m = cache.get(k);
  if (!m) cache.set(k, (m = new Map()));
  let b = m.get(name);
  if (!b) m.set(name, (b = make(k.ctx)));
  return b;
}

/** Add one hand clap (a short filtered noise burst) into `data`. */
function addClap(data, sr, at, amp) {
  const start = Math.floor(at * sr);
  const len = Math.floor(sr * 0.035);
  const f = rand(900, 2600);
  const r = 0.86;
  const c = 2 * r * Math.cos((2 * Math.PI * f) / sr);
  let y1 = 0;
  let y2 = 0;
  for (let i = 0; i < len && start + i < data.length; i++) {
    const env = Math.exp(-i / (sr * 0.006)) * Math.min(1, i / (sr * 0.0006));
    const y = (Math.random() * 2 - 1) * env + c * y1 - r * r * y2;
    y2 = y1;
    y1 = y;
    data[start + i] += y * amp * 0.12;
  }
}

/** One excited "woo!" voice: harmonics shaped by two vowel formants. */
function addWhoop(data, sr, at, dur, f0, amp) {
  const start = Math.floor(at * sr);
  const len = Math.floor(dur * sr);
  const f1 = rand(450, 800);
  const f2 = rand(1000, 1900);
  const rise = rand(1.15, 1.6);
  const vr = rand(4, 7);
  const weights = new Float32Array(9);
  let phase = 0;
  for (let i = 0; i < len && start + i < data.length; i++) {
    const x = i / len;
    const f = f0 * (1 + (rise - 1) * Math.sin(x * Math.PI * 0.8)) * (1 + 0.015 * Math.sin((2 * Math.PI * vr * i) / sr));
    phase += (2 * Math.PI * f) / sr;
    if (i % 128 === 0) {
      for (let h = 1; h <= 8; h++) {
        const hf = f * h;
        weights[h] = Math.exp(-(((hf - f1) / 220) ** 2)) + 0.6 * Math.exp(-(((hf - f2) / 320) ** 2)) + 0.12 / h;
      }
    }
    // harmonics by recurrence: one sine and cosine per sample instead of eight sines
    const c2 = 2 * Math.cos(phase);
    let prev = 0;
    let cur = Math.sin(phase);
    let s = 0;
    for (let h = 1; h <= 8; h++) {
      s += weights[h] * cur;
      const next = c2 * cur - prev;
      prev = cur;
      cur = next;
    }
    data[start + i] += s * amp * Math.sin(Math.PI * Math.min(1, x * 1.05)) ** 0.7 * (x < 0.98 ? 1 : 0);
  }
}

function finish(buf, level) {
  for (let c = 0; c < buf.numberOfChannels; c++) {
    const d = buf.getChannelData(c);
    let peak = 0;
    for (let i = 0; i < d.length; i++) peak = Math.max(peak, Math.abs(d[i]));
    const g = peak > 0 ? level / peak : 0;
    const fade = Math.min(d.length >> 1, Math.floor(buf.sampleRate * 0.02));
    for (let i = 0; i < d.length; i++) {
      let w = g;
      if (i < fade) w *= i / fade;
      if (i > d.length - fade) w *= (d.length - i) / fade;
      d[i] *= w;
    }
  }
  return buf;
}

function applauseBuffer(ctx) {
  const sr = 22050;
  const dur = 3.6;
  const buf = ctx.createBuffer(2, Math.floor(sr * dur), sr);
  for (let c = 0; c < 2; c++) {
    const d = buf.getChannelData(c);
    for (let n = 0; n < 650; n++) {
      const at = rand(0, dur - 0.05);
      const env = Math.min(1, at / 0.5) * Math.min(1, (dur - at) / 1.6);
      addClap(d, sr, at, env * rand(0.3, 1));
    }
  }
  return finish(buf, 0.5);
}

function cheerBuffer(ctx) {
  const sr = 22050;
  const dur = 2.4;
  const buf = ctx.createBuffer(2, Math.floor(sr * dur), sr);
  for (let c = 0; c < 2; c++) {
    const d = buf.getChannelData(c);
    for (let v = 0; v < 9; v++) addWhoop(d, sr, rand(0, 0.45), rand(0.8, 1.7), rand(180, 430), rand(0.05, 0.11));
    for (let n = 0; n < 220; n++) {
      const at = rand(0.1, dur - 0.05);
      addClap(d, sr, at, Math.min(1, (dur - at) / 1.2) * rand(0.2, 0.7));
    }
  }
  return finish(buf, 0.5);
}

function playBuffer(k, out, t, buf, level, rate = 1) {
  const g = k.ctx.createGain();
  g.gain.value = level;
  g.connect(out);
  const s = k.ctx.createBufferSource();
  s.buffer = buf;
  s.playbackRate.value = rate;
  s.connect(g);
  s.start(t);
  s.onended = () => g.disconnect();
}

function crackles(k, out, t, count, span, level) {
  for (let i = 0; i < count; i++) {
    const at = t + Math.random() ** 1.4 * span;
    burstNoise(k, out, at, 'highpass', rand(2500, 6500), 0.7, level * rand(0.3, 1), rand(0.008, 0.03));
  }
}

// ---------------------------------------------------------------- the effects

export const SFX = {
  click(k, out, t) {
    tone(k, out, t, 'sine', 1900, 1300, 0.05, 0.16, 0.002);
    burstNoise(k, out, t, 'highpass', 5000, 0.7, 0.05, 0.012);
  },
  open(k, out, t) {
    sweep(k, out, t, 0.16, 600, 3200, 0.07, { attack: 0.04 });
    note('celesta', k, out, t + 0.02, 74, 0.2, 0.55);
    note('celesta', k, out, t + 0.09, 81, 0.3, 0.6);
  },
  close(k, out, t) {
    sweep(k, out, t, 0.14, 2800, 500, 0.06, { attack: 0.02 });
    note('celesta', k, out, t + 0.01, 81, 0.15, 0.45);
    note('celesta', k, out, t + 0.07, 74, 0.25, 0.45);
  },
  coin(k, out, t) {
    note('glock', k, out, t, 95, 0.1, 0.8, { decay: 0.25 });
    note('glock', k, out, t + 0.075, 100, 0.4, 0.9, { decay: 0.7 });
    tone(k, out, t, 'square', mtof(83), mtof(83), 0.06, 0.025);
    tone(k, out, t + 0.075, 'square', mtof(88), mtof(88), 0.22, 0.025);
  },
  cheer(k, out, t) {
    playBuffer(k, out, t, cached(k, 'cheer', cheerBuffer), 0.75, rand(0.95, 1.05));
  },
  applause(k, out, t) {
    playBuffer(k, out, t, cached(k, 'applause', applauseBuffer), 0.8, rand(0.96, 1.04));
  },
  win(k, out, t) {
    [72, 76, 79].forEach((m, i) => note('brass', k, out, t + i * 0.11, m, 0.12, 0.8));
    for (const m of [72, 76, 79, 84]) note('brass', k, out, t + 0.36, m, 0.55, 0.65);
    [96, 100, 103, 108].forEach((m, i) => note('glock', k, out, t + 0.36 + i * 0.07, m, 0.4, 0.7));
    INSTRUMENTS.crash(k, out, t + 0.36, 0, 1, 0.45);
  },
  lose(k, out, t) {
    [[63, 0], [62, 0.28], [61, 0.56], [60, 0.84]].forEach(([m, at], i) => {
      note('horn', k, out, t + at, m, i === 3 ? 0.8 : 0.24, 0.65);
    });
    note('pizz', k, out, t + 1.5, 43, 0.4, 0.5);
  },
  ring_clink(k, out, t) {
    for (const [at, v] of [[0, 1], [0.11, 0.55], [0.19, 0.3]]) {
      for (const [f, g, d] of [[2093, 0.09, 0.4], [3322, 0.06, 0.3], [4978, 0.045, 0.18], [1320, 0.04, 0.2]]) {
        tone(k, out, t + at, 'sine', f * rand(0.99, 1.01), f, d, g * v, 0.001);
      }
    }
  },
  bell(k, out, t) {
    note('bell', k, out, t, 72, 2, 1);
    note('bell', k, out, t + 0.004, 84, 1, 0.35);
  },
  whoosh(k, out, t) {
    sweep(k, out, t, 0.28, 300, 2600, 0.22, { attack: 0.2, release: 0.05, q: 1.1 });
    sweep(k, out, t + 0.26, 0.3, 2600, 400, 0.16, { attack: 0.02, release: 0.2, q: 1.1 });
  },
  launch(k, out, t) {
    sweep(k, out, t, 1.5, 120, 3800, 0.2, { attack: 1.0, release: 0.45 });
    sweep(k, out, t, 1.4, 90, 500, 0.3, { type: 'lowpass', q: 0.7, attack: 0.5, release: 0.4 });
    const e = adsr(k, out, t, 1.4, 0.07, 0.6, 0.5, 0.8, 0.3);
    const o = osc(k, 'sawtooth', 55, t, e.end, filter(k, 'lowpass', 900, 1, e.g));
    o.frequency.exponentialRampToValueAtTime(330, t + 1.4);
    for (let i = 0; i < 6; i++) INSTRUMENTS.wood(k, out, t + i * (0.11 - i * 0.01), 62, 0.05, 0.6);
  },
  splash(k, out, t) {
    sweep(k, out, t, 0.7, 5200, 500, 0.28, { type: 'lowpass', q: 0.6, attack: 0.012, release: 0.35 });
    burstNoise(k, out, t, 'bandpass', 350, 0.8, 0.28, 0.2, 0.005);
    for (let i = 0; i < 14; i++) {
      const f = rand(500, 1800);
      tone(k, out, t + rand(0.12, 0.85), 'sine', f, f * rand(1.4, 2.2), rand(0.03, 0.07), rand(0.015, 0.05));
    }
  },
  firework_launch(k, out, t) {
    const dur = 1.15;
    const e = adsr(k, out, t, dur, 0.07, 0.15, 1, 0.5, 0.2);
    const o = osc(k, 'sine', 600, t, e.end, e.g);
    o.frequency.exponentialRampToValueAtTime(rand(2100, 2700), t + dur);
    const depth = k.ctx.createGain();
    depth.gain.value = 45;
    depth.connect(o.detune);
    osc(k, 'sine', 14, t, e.end, depth);
    sweep(k, out, t, dur, 900, 4500, 0.07, { attack: 0.08, release: 0.2 });
    burstNoise(k, out, t, 'lowpass', 400, 0.7, 0.25, 0.18, 0.004);
  },
  firework_burst(k, out, t) {
    tone(k, out, t, 'sine', rand(95, 130), 34, 0.9, 0.5, 0.004);
    burstNoise(k, out, t, 'lowpass', 900, 0.6, 0.42, 1.1, 0.003);
    burstNoise(k, out, t, 'bandpass', 2800, 0.7, 0.16, 0.25, 0.002);
    crackles(k, out, t + 0.18, 42, 1.5, 0.11);
  },
  crackle(k, out, t) {
    crackles(k, out, t, 36, 0.9, 0.14);
  },
  heart(k, out, t) {
    tone(k, out, t, 'sine', 120, 55, 0.14, 0.28);
    tone(k, out, t + 0.16, 'sine', 100, 50, 0.18, 0.2);
    [76, 80, 83, 88].forEach((m, i) => note('celesta', k, out, t + 0.1 + i * 0.085, m, 0.5, 0.7));
  },
  stamp(k, out, t) {
    tone(k, out, t, 'sine', 170, 55, 0.18, 0.45, 0.002);
    burstNoise(k, out, t, 'lowpass', 1800, 0.7, 0.3, 0.07);
    note('glock', k, out, t + 0.16, 91, 0.6, 0.6);
    note('glock', k, out, t + 0.23, 98, 0.6, 0.5);
  },
  camera(k, out, t) {
    burstNoise(k, out, t, 'highpass', 3000, 0.7, 0.28, 0.025);
    tone(k, out, t, 'square', 800, 300, 0.02, 0.08, 0.001);
    sweep(k, out, t + 0.02, 0.07, 1800, 1200, 0.05, { attack: 0.01, release: 0.03, q: 3 });
    burstNoise(k, out, t + 0.1, 'bandpass', 2400, 1, 0.25, 0.035);
    tone(k, out, t + 0.1, 'square', 500, 180, 0.025, 0.07, 0.001);
  },
  step_stone(k, out, t) {
    burstNoise(k, out, t, 'bandpass', rand(650, 1100), 0.9, 0.16, rand(0.045, 0.07), 0.003);
    tone(k, out, t, 'sine', rand(130, 175), 70, 0.05, 0.08, 0.002);
    burstNoise(k, out, t + rand(0.015, 0.03), 'highpass', 4200, 0.7, 0.025, 0.025, 0.002);
  },
  coaster_clank(k, out, t) {
    burstNoise(k, out, t, 'bandpass', 1900, 2, 0.24, 0.05);
    for (const [f, g, d] of [[233, 0.1, 0.16], [587, 0.055, 0.12], [1487, 0.035, 0.09]]) {
      tone(k, out, t, 'square', f * rand(0.97, 1.03), f, d, g * 0.7, 0.001);
    }
    tone(k, out, t, 'sine', 90, 55, 0.1, 0.2, 0.002);
  },
  drumroll(k, out, t) {
    const dur = 2.2;
    for (let x = 0, i = 0; x < dur; x += 0.048, i++) {
      INSTRUMENTS.snare(k, out, t + x + rand(-0.004, 0.004), 0, 0.05, (0.2 + 0.55 * (x / dur) ** 1.5) * (i % 2 ? 0.8 : 1));
    }
    INSTRUMENTS.crash(k, out, t + dur, 0, 1, 1);
    INSTRUMENTS.kick(k, out, t + dur, 0, 0.3, 1);
    INSTRUMENTS.timpani(k, out, t + dur, 43, 1, 0.7);
  },
  horn(k, out, t) {
    // ship's horn: two low reeds a fifth apart
    for (const [f, g] of [[110, 0.11], [165, 0.07], [220.8, 0.035]]) {
      const e = adsr(k, out, t, 1.3, g, 0.12, 0.4, 0.85, 0.35);
      const lp = filter(k, 'lowpass', 900, 0.8, e.g);
      osc(k, 'sawtooth', f, t, e.end, lp, -7).onended = () => e.g.disconnect();
      osc(k, 'sawtooth', f, t, e.end, lp, 8);
    }
  },
  magic(k, out, t) {
    const scale = [72, 76, 79, 83, 86, 88, 91, 95, 98];
    scale.forEach((m, i) => note('celesta', k, out, t + i * 0.05, m, 0.5, 0.4 + i * 0.05));
    for (let i = 0; i < 12; i++) note('glock', k, out, t + rand(0.25, 1.0), scale[Math.floor(rand(3, 9))] + 12, 0.3, rand(0.15, 0.4), { decay: 0.35 });
    sweep(k, out, t, 0.9, 2500, 9000, 0.045, { attack: 0.35, release: 0.4 });
  },
};

/** Per-effect mixing: reverb send, distance at full volume, minimum retrigger gap (s). */
export const SFX_MIX = {
  click: { send: 0 }, open: { send: 0.15 }, close: { send: 0.15 }, coin: { send: 0.18 },
  cheer: { send: 0.25, ref: 18 }, applause: { send: 0.25, ref: 18, gap: 0.4 },
  win: { send: 0.3 }, lose: { send: 0.3 }, ring_clink: { send: 0.25 },
  bell: { send: 0.45, ref: 25 }, whoosh: { send: 0.15 }, launch: { send: 0.2, ref: 20 },
  splash: { send: 0.25, ref: 12 }, firework_launch: { send: 0.3, ref: 120 },
  firework_burst: { send: 0.55, ref: 130, gap: 0.07 }, crackle: { send: 0.3, ref: 120, gap: 0.12 },
  heart: { send: 0.35 }, stamp: { send: 0.15 }, camera: { send: 0.08 },
  step_stone: { send: 0.06, gap: 0.09 }, coaster_clank: { send: 0.18, ref: 14, gap: 0.05 },
  drumroll: { send: 0.3, ref: 20, gap: 1 }, horn: { send: 0.5, ref: 35, gap: 0.5 },
  magic: { send: 0.45 },
};

export { tone, burstNoise, sweep };
