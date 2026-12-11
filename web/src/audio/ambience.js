// Positional ambience. Beds are seamless loops rendered on first use; an emitter only runs
// while the listener is in range. Positions are three.js space, taken from the world data (see placement).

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

export const LENGTH = { crowd: 9, fountain: 5, waterfall: 5, lapping: 11, neon: 4, crickets: 7, wind: 12 };

export function renderLoop(ctx, type) {
  const secs = LENGTH[type];
  const buf = ctx.createBuffer(1, SR * secs, SR);
  const d = buf.getChannelData(0);
  RECIPES[type](d, secs);
  let sum = 0;
  for (let i = 0; i < d.length; i++) sum += d[i] * d[i];
  const rms = Math.sqrt(sum / d.length) || 1;
  const g = 0.16 / rms;
  // peaks above 0.7 are bent smoothly (tanh) instead of cut flat: sparse beds (crickets, wind, lapping)
  // reached 1.2 after the rms is set and were clipped, which is a buzz on every chirp
  const knee = 0.7, room = 0.95 - knee;
  for (let i = 0; i < d.length; i++) {
    const v = d[i] * g, a = Math.abs(v);
    d[i] = a <= knee ? v : Math.sign(v) * (knee + room * Math.tanh((a - knee) / room));
  }
  return buf;
}

// ---------------------------------------------------------------- placement
// Nothing here holds a park coordinate. Once the world is loaded, every bed and one-shot is placed from the
// lands' own data: marks (EMITTER, WATER, SIGN, STALL, SHOP, GAME, SHOW, RIDE, DYN, STAGE), PATHs, the zone
// rectangles of data/layout.json, and the falling water in the lands' models. A source whose data is missing
// is simply not there. Levels and ranges are sound design, not places; the ranges were tuned for a park
// TUNED_FOR metres across and shrink with a smaller one.

const TUNED_FOR = 336;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// What each land sounds like underneath (bed type, level): the plaza is bright water and talk, the court is high
// stone air, the wood is crickets and wind, the circuit hums, the lagoon laps, the revue is a murmur with a faint hum.
const SIGNATURE = {
  hub: [['fountain', 0.1]],
  court: [['wind', 0.16]],
  hexwood: [['crickets', 0.12], ['wind', 0.1]],
  circuit: [['neon', 0.14], ['crowd', 0.06]],
  lagoon: [['lapping', 0.2]],
  revue: [['neon', 0.08], ['crowd', 0.12]],
};
// beds of one type add up where they overlap; the sum is held to this (default: the loudest single bed of the type)
export const TYPE_CAP = { waterfall: 0.35, lapping: 0.5, crowd: 0.4 };

let world = null;
/** Hand over the world (core/world.js) to place the ambience from. modules/shows.js does. */
export function placeAmbience(w) { world = w; }

/** Greedy clusters of marks: a mark joins the first cluster whose middle is within `reach` metres. */
function clusters(marks, reach) {
  const out = [];
  for (const m of marks) {
    let c = out.find((q) => Math.hypot(q.x - m.pos.x, q.z - m.pos.z) < reach);
    if (!c) out.push((c = { x: 0, y: 0, z: 0, n: 0 }));
    c.x = (c.x * c.n + m.pos.x) / (c.n + 1);
    c.y = (c.y * c.n + m.pos.y) / (c.n + 1);
    c.z = (c.z * c.n + m.pos.z) / (c.n + 1);
    c.n += 1;
  }
  return out;
}

/** Footprints of the falling water in the lands' models (meshes called static_waterfall*): [{ x0, x1, z0, z1, y0, y1 }]. */
function fallingWater(w) {
  const out = [];
  for (const root of Object.values(w.zoneRoots || {})) {
    root.updateWorldMatrix?.(true, true);
    root.traverse((o) => {
      if (!o.isMesh || !o.geometry || !/^static_waterfall/.test(o.name)) return;
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      const b = o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld);
      out.push({ x0: b.min.x, x1: b.max.x, z0: b.min.z, z1: b.max.z, y0: b.min.y, y1: b.max.y });
    });
  }
  return out;
}

/** Every bed and one-shot the world's data gives: { beds, spots }. (Exported to be looked at from the console.) */
export function layOut(w) {
  const beds = [];
  const spots = [];
  const all = (kind, id) => { try { return w.marks(kind, id) || []; } catch (e) { return []; } };
  const k = clamp((w.bounds.x1 - w.bounds.x0) / TUNED_FOR, 0.5, 1);
  /** rect: the bed follows the listener inside it (y null = at the listener's own height) */
  const bed = (type, pos, level, ref, max, rect = null) => beds.push({ type, pos: { x: pos.x, y: pos.y, z: pos.z }, rect, level, ref, max, live: null });
  const spot = (pos, lift, max, every, play) => { if (pos) spots.push({ x: pos.x, y: pos.y + lift, z: pos.z, max: max * k, every, play }); };

  // fountains: each EMITTER "fountain" (the top of its jet), heard from the basin under it
  const fountains = all('EMITTER', 'fountain');
  for (const m of fountains) {
    const big = (m.props.radius || 0) >= 2;
    bed('fountain', { x: m.pos.x, y: w.ground(m.pos.x, m.pos.z, m.pos.y) + 2, z: m.pos.z }, big ? 0.55 : 0.3, big ? 8 : 3, (big ? 46 : 22) * k + 6);
  }

  // waterfalls: water falling in a land's model that is not one of those fountains; louder the higher it falls
  for (const f of fallingWater(w)) {
    const h = f.y1 - f.y0;
    if (h < 2 || fountains.some((m) => m.pos.x > f.x0 - 3 && m.pos.x < f.x1 + 3 && m.pos.z > f.z0 - 3 && m.pos.z < f.z1 + 3)) continue;
    const y = (f.y0 + f.y1) / 2;
    bed('waterfall', { x: (f.x0 + f.x1) / 2, y, z: (f.z0 + f.z1) / 2 }, clamp(0.3 + h * 0.04, 0.3, 0.8), clamp(h * 0.7, 3, 10), clamp(h * 4, 20, 70), { ...f, y });
  }

  // lapping water: along every WATER sheet, and at the boat dock
  for (const m of all('WATER')) {
    const poly = m.props.poly || [];
    if (poly.length < 3) continue;
    const xs = poly.map((q) => q[0]), zs = poly.map((q) => q[1]);
    const r = { x0: Math.min(...xs) + 1, x1: Math.max(...xs) - 1, z0: Math.min(...zs) + 1, z1: Math.max(...zs) - 1, y: m.pos.y };
    if (r.x1 <= r.x0 || r.z1 <= r.z0) continue;
    const wide = (r.x1 - r.x0) * (r.z1 - r.z0) > 400;
    bed('lapping', { x: (r.x0 + r.x1) / 2, y: r.y, z: (r.z0 + r.z1) / 2 }, wide ? 0.5 : 0.3, 4, wide ? 40 : 26, r);
  }
  for (const m of all('RIDE', 'boat')) bed('lapping', m.pos, 0.35, 5, 30);

  // crowd: a murmur all through each land (its rectangles), a real crowd where stalls, shops, games and
  // show seats cluster
  for (const z of Object.values(w.layout?.zones || {})) {
    for (const [x0, x1, z0, z1] of z.rects || []) {
      if (x1 - x0 < 14 || z1 - z0 < 14) continue;
      bed('crowd', { x: (x0 + x1) / 2, y: 0, z: (z0 + z1) / 2 }, 0.12, 6, 30, { x0: x0 + 6, x1: x1 - 6, z0: z0 + 6, z1: z1 - 6, y: null });
    }
  }
  const busy = ['STALL', 'SHOP', 'GAME', 'SHOW'].flatMap((kind) => all(kind));
  for (const c of clusters(busy, 30)) {
    if (c.n >= 2) bed('crowd', { x: c.x, y: c.y + 1.5, z: c.z }, Math.min(0.36, 0.2 + 0.04 * c.n), 14 * k + 4, 55 * k + 8);
  }

  // each land's own bed: it follows the listener inside the land's rectangles and fades out over 28 m beyond them,
  // so at a border the two lands' beds cross over (hub rectangles overlap; the type cap in update() keeps that level)
  for (const [id, z] of Object.entries(w.layout?.zones || {})) {
    for (const [type, level] of SIGNATURE[id] || []) {
      for (const [x0, x1, z0, z1] of z.rects || []) bed(type, { x: (x0 + x1) / 2, y: 0, z: (z0 + z1) / 2 }, level, 4, 28, { x0, x1, z0, z1, y: null });
    }
  }

  // neon: the big neon and marquee signs hum
  for (const c of clusters(all('SIGN').filter((m) => /neon|marquee/.test(m.props.style || '') && (m.props.w || 0) >= 4), 14)) {
    bed('neon', c, Math.min(0.14, 0.07 + 0.02 * c.n), 4, 28);
  }

  // crickets: wherever a land has fireflies
  for (const m of all('EMITTER', 'fireflies')) {
    const r = Math.max(5, m.props.radius || m.props.r || 6);
    bed('crickets', { x: m.pos.x, y: w.ground(m.pos.x, m.pos.z, m.pos.y) + 1, z: m.pos.z }, 0.15, r, r + 28);
  }

  // wind: at the pivots of rides that stand high above the ground, over the fireworks stage (the castle),
  // and round the manor
  for (const m of all('DYN')) {
    if (m.pos.y - w.ground(m.pos.x, m.pos.z) > 12) bed('wind', m.pos, 0.3, 14, 55 * k + 12);
  }
  for (const m of all('STAGE', 'fireworks')) bed('wind', m.pos, 0.22, 40 * k, 90 * k + 10);
  const manor = all('RIDE', 'manor')[0];
  if (manor) bed('wind', { x: manor.pos.x, y: manor.pos.y + 8, z: manor.pos.z }, 0.4, 20 * k, 70 * k);

  // one-shots that give each district a voice
  spot(manor?.pos, 8, 80, [9, 22], owl);
  const dock = all('RIDE', 'boat')[0];
  spot(dock?.pos, 5, 90, [11, 26], buoy);
  let crest = null; // the top of the coaster's track
  try { for (const p of w.path('coaster')?.curve.points || []) if (!crest || p.y > crest.y) crest = p; } catch (e) { /* no track */ }
  spot(crest, 0, 85, [14, 30], coasterPass);
  spot(all('STAGE', 'changing')[0]?.pos, 5, 80, [16, 34], chimes);
  const arcade = clusters([...all('GAME', 'claw'), ...all('GAME', 'rhythm')], 1e9)[0];
  spot(arcade, 1, 45, [4, 11], arcadeBlips);

  return { beds, spots };
}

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
    this.emitters = [];
    this.spots = [];
    this.placed = false;
    this.caps = new Map();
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

  /** Place the beds and one-shots, as soon as there is a world to place them from. */
  place() {
    const w = world || globalThis.__nk?.world;
    if (!w?.marks || !w.bounds) return;
    this.placed = true;
    try {
      const laid = layOut(w);
      this.emitters = laid.beds;
      this.caps = new Map();
      for (const b of laid.beds) this.caps.set(b.type, Math.max(this.caps.get(b.type) || 0, b.level));
      this.spots = laid.spots.map((s) => ({ ...s, wait: rand(2, s.every[1]) }));
    } catch (e) {
      console.warn('[ambience] could not be placed from the world data', e);
    }
  }

  update(listener, dt) {
    const ctx = this.kit.ctx;
    if (!this.placed) this.place();
    this.accum += dt;
    if (this.accum >= 0.08) {
      this.accum = 0;
      let started = false;
      const heard = new Map();       // gain by type, to hold overlapping beds to the cap
      const gains = this.emitters.map((e) => {
        if (e.rect) { // a bed that lies along something: it is heard from the nearest point of it
          e.pos.x = clamp(listener.x, e.rect.x0, e.rect.x1);
          e.pos.z = clamp(listener.z, e.rect.z0, e.rect.z1);
          e.pos.y = e.rect.y ?? listener.y;
        }
        const s = spatialise(listener, e.pos, e.ref, e.max);
        heard.set(e.type, (heard.get(e.type) || 0) + s.gain * e.level);
        return s;
      });
      const scale = (type) => {
        const cap = TYPE_CAP[type] ?? this.caps.get(type);
        return Math.min(1, cap / (heard.get(type) || 1));
      };
      let i = 0;
      for (const e of this.emitters) {
        const s = gains[i++];
        e.fit = scale(e.type);
        if (s.distance < e.max) {
          if (!e.live) {
            if (started && !this.buffers.has(e.type)) continue;   // render at most one loop per tick
            this.start(e);
            started = true;
          }
          e.live.gain.gain.setTargetAtTime(s.gain * e.level * e.fit, ctx.currentTime, 0.15);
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
