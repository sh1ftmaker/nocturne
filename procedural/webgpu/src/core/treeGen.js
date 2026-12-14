// Browser-side procedural street tree generator: JS port of parkgen/trees.py (ez-tree algorithm) + street_tree.py + leaves.py.
// Runs in a Web Worker to generate tree geometry (Int16 pos, Int8 nrm/nkm, Uint8 kit, Uint32 idx) from tiny JSON specs.

const TAU = Math.PI * 2;
const HANG = ['strand', 'garland'];

const SPRAYS = {
  blossom_a: { card: [[40,127,0.0293,-0.0044],[64,67,0.1701,0.3477],[0,70,-0.2054,0.3301],[13,122,-0.1292,0.025]], cover: 0.672, area: 0.0879 },
  blossom_b: { card: [[101,127,0.0203,-0.0051],[127,91,0.1971,0.2397],[89,68,-0.0613,0.3961],[64,108,-0.2313,0.1241]], cover: 0.723, area: 0.0907 },
  blossom_big: { card: [[159,254,-0.0065,-0.0092],[190,229,0.3772,0.3002],[156,190,-0.0436,0.7828],[128,235,-0.3901,0.2259]], cover: 0.739, area: 0.3052 },
  broad_a: { card: [[16,63,-0.1964,-0.0026],[58,62,0.2574,0.0082],[56,5,0.2358,0.624],[0,28,-0.3692,0.3755]], cover: 0.461, area: 0.2757 },
  broad_b: { card: [[79,63,-0.1814,-0.0028],[127,62,0.3783,0.0088],[117,17,0.2617,0.5336],[64,25,-0.3564,0.4403]], cover: 0.494, area: 0.2926 },
  broad_big: { card: [[164,190,0.0806,-0.0038],[190,155,0.4902,0.5475],[173,130,0.2224,0.9413],[127,149,-0.5022,0.642]], cover: 0.844, area: 0.4757 },
  garland_a: { card: [[88,127,0.1298,-0.0111],[92,193,0.1895,0.9729],[67,206,-0.1833,1.1668],[69,133,-0.1534,0.0784]], cover: 0.513, area: 0.342 },
  garland_b: { card: [[120,128,0.134,0.0034],[127,198,0.228,0.9436],[97,205,-0.1749,1.0376],[99,128,-0.1481,0.0034]], cover: 0.519, area: 0.3397 },
  garland_big: { card: [[247,64,0.1642,-0.0049],[254,121,0.304,1.1334],[223,113,-0.3151,0.9737],[228,64,-0.2152,-0.0049]], cover: 0.561, area: 0.5268 },
  needle_a: { card: [[131,127,-0.1257,0.0033],[157,122,0.1392,0.0543],[148,64,0.0475,0.6453],[138,72,-0.0544,0.5637]], cover: 0.717, area: 0.1063 },
  needle_b: { card: [[187,127,0.1254,0.0028],[179,64,0.0455,0.6316],[168,73,-0.0643,0.5418],[161,124,-0.1342,0.0328]], cover: 0.773, area: 0.1052 },
  needle_big: { card: [[245,253,0.3601,0.0119],[233,192,0.1872,0.8907],[214,191,-0.0865,0.9051],[193,252,-0.389,0.0263]], cover: 0.611, area: 0.4504 },
  oval_a: { card: [[160,63,-0.0015,-0.0016],[190,19,0.1967,0.2891],[132,0,-0.1865,0.4146],[130,49,-0.1997,0.0909]], cover: 0.703, area: 0.1008 },
  oval_b: { card: [[212,64,-0.0469,-0.0086],[254,28,0.2439,0.2406],[238,0,0.1331,0.4345],[190,9,-0.1992,0.3722]], cover: 0.791, area: 0.11 },
  oval_big: { card: [[216,190,-0.0528,-0.0028],[254,163,0.388,0.3104],[252,127,0.3648,0.728],[190,137,-0.3545,0.612]], cover: 0.745, area: 0.3343 },
  strand_a: { card: [[3,128,-0.1281,0.0028],[28,128,0.1481,0.0028],[31,237,0.1813,1.207],[0,227,-0.1612,1.0965]], cover: 0.372, area: 0.3554 },
  strand_b: { card: [[61,128,0.1313,0.0027],[64,217,0.1632,0.9486],[32,235,-0.1769,1.1399],[33,128,-0.1663,0.0027]], cover: 0.42, area: 0.3331 },
  strand_big: { card: [[215,64,0.1563,-0.0044],[222,124,0.2832,1.0834],[191,124,-0.2789,1.0834],[194,64,-0.2245,-0.0044]], cover: 0.471, area: 0.5128 },
};

const STRIPS = {
  furrow: { box: [65, 208, 94, 252], size: [0.4262, 0.6467] },
  patch: { box: [97, 208, 125, 252], size: [0.5291, 0.8315] },
  ring: { box: [2, 240, 62, 252], size: [1.8898, 0.378] },
};

const DEFAULTS = {
  seed: 0, type: 'deciduous', levels: 3,
  angle: [0, 70, 60, 60], children: [7, 7, 5],
  force: { direction: [0, 1, 0], strength: 0.01 },
  gnarliness: [0.15, 0.2, 0.3, 0.02], length: [20, 20, 10, 1], radius: [1.5, 0.7, 0.7, 0.7],
  sections: [12, 10, 8, 6], segments: [8, 6, 4, 3],
  start: [0, 0.4, 0.3, 0.3], taper: [0.7, 0.7, 0.7, 0.7], twist: [0, 0, 0, 0],
  leaves: { angle: 10, count: 1, start: 0, size: 2.5, variance: 0.7 },
};

const SPECIES = {
  plane: {
    grow: { levels: 2, length: [20, 18, 9], radius: [1.5, 0.6, 0.6], children: [9, 6], angle: [0, 50, 50], start: [0, 0.45, 0.3], gnarliness: [0.06, 0.16, 0.22], force: { strength: 0.01 }, sections: [8, 8, 6], segments: [8, 6, 4], leaves: { count: 18, angle: 50, start: 0.1 } },
    sprays: ['broad_a', 'broad_b'], cards: [1150, 380, 195], cover: 1.3, lie: { up: 0.3, out: 0.55, roll: 0.6, bend: 0.35 }, clear: 0.38, wide: 1.0, bark: 'patch', part: 1.0,
  },
  ash: {
    grow: { levels: 2, length: [24, 14, 8], radius: [1.3, 0.55, 0.6], children: [12, 5], angle: [0, 40, 46], start: [0, 0.4, 0.2], gnarliness: [0.04, 0.1, 0.2], force: { strength: 0.02 }, sections: [8, 8, 6], segments: [8, 5, 3], leaves: { count: 17, angle: 40, start: 0.1 } },
    sprays: ['oval_a', 'oval_b'], cards: [1150, 380, 195], cover: 1.25, lie: { up: 0.5, out: 0.4, roll: 0.65, bend: 0.3 }, clear: 0.34, wide: 0.8, bark: 'furrow', part: 1.0,
  },
  cherry: {
    grow: { levels: 2, length: [10, 20, 10], radius: [1.6, 0.66, 0.55], children: [8, 7], angle: [0, 52, 50], start: [0, 0.5, 0.3], gnarliness: [0.1, 0.2, 0.3], force: { strength: 0.006 }, sections: [8, 9, 6], segments: [8, 6, 4], leaves: { count: 18, angle: 55, start: 0.05 } },
    sprays: ['blossom_a', 'blossom_b'], cards: [1150, 380, 195], cover: 1.2, lie: { up: 0.15, out: 0.6, roll: 0.6, bend: 0.3 }, clear: 0.33, wide: 1.0, bark: 'ring', part: 1.0,
  },
  willow: {
    grow: { levels: 2, length: [16, 17, 9], radius: [1.7, 0.6, 0.5], children: [9, 6], angle: [0, 45, 55], start: [0, 0.5, 0.3], gnarliness: [0.12, 0.2, 0.25], force: { strength: 0.004 }, sections: [8, 9, 6], segments: [8, 6, 3], leaves: { count: 8, angle: 60, start: 0.2 } },
    sprays: ['strand_a', 'strand_b'], cards: [500, 390, 200], cover: 1.2, lie: { up: 0.1, out: 0.7, roll: 0.8, bend: 0.12 }, clear: 0.36, wide: 1.0, bark: 'furrow', part: 0.88,
  },
  garland: {
    grow: { levels: 2, length: [12, 18, 9], radius: [1.6, 0.6, 0.5], children: [8, 6], angle: [0, 50, 55], start: [0, 0.55, 0.3], gnarliness: [0.1, 0.2, 0.3], force: { strength: 0.004 }, sections: [8, 9, 6], segments: [8, 6, 3], leaves: { count: 8, angle: 60, start: 0.1 } },
    sprays: ['garland_a', 'garland_b'], cards: [500, 408, 200], cover: 1.1, lie: { up: 0.1, out: 0.7, roll: 0.8, bend: 0.1 }, clear: 0.34, wide: 1.0, bark: 'ring', part: 0.88,
  },
  cypress: {
    grow: { type: 'evergreen', levels: 1, length: [46, 9], radius: [1.2, 0.35], children: [112], angle: [0, 19], start: [0, 0.02], gnarliness: [0.02, 0.05], force: { strength: 0.06 }, sections: [10, 5], segments: [7, 3], leaves: { count: 11, angle: 20, start: 0 } },
    sprays: ['needle_a', 'needle_b'], cards: [1150, 410, 152], cover: 2.7, lie: { up: 1.8, out: 0.2, roll: 0.6, bend: 0.1, profile: [0.5, 0.95, 1.2, 1.6, 2.3] }, clear: 0.05, wide: 0.42, bark: 'furrow', part: 0.4,
  },
};

function mergeOpt(over) {
  const out = structuredClone(DEFAULTS);
  for (const [k, v] of Object.entries(over)) {
    if (Array.isArray(v)) out[k] = [...v, ...out[k].slice(v.length)];
    else if (v && typeof v === 'object') Object.assign(out[k], v);
    else out[k] = v;
  }
  return out;
}

class Rng {
  constructor(seed) {
    this.w = (123456789 + seed) | 0;
    this.z = (987654321 - seed) | 0;
  }
  random(hi = 1, lo = 0) {
    this.z = (36969 * (this.z & 65535) + (this.z >> 16)) | 0;
    this.w = (18000 * (this.w & 65535) + (this.w >> 16)) | 0;
    const u = (((this.z << 16) + (this.w & 65535)) >>> 0) / 4294967296;
    return (hi - lo) * u + lo;
  }
  gauss() {
    const u1 = Math.max(1e-7, this.random()), u2 = this.random();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(TAU * u2);
  }
  shuffled(n) {
    const a = Array.from({ length: n }, (_, i) => i);
    for (let k = n - 1; k > 0; k--) {
      const r = (this.random() * (k + 1)) | 0;
      const t = a[k]; a[k] = a[r]; a[r] = t;
    }
    return a;
  }
}

const mulQ = (a, b) => [
  a[0]*b[3] + a[3]*b[0] + a[1]*b[2] - a[2]*b[1],
  a[1]*b[3] + a[3]*b[1] + a[2]*b[0] - a[0]*b[2],
  a[2]*b[3] + a[3]*b[2] + a[0]*b[1] - a[1]*b[0],
  a[3]*b[3] - a[0]*b[0] - a[1]*b[1] - a[2]*b[2],
];
const axisQ = (x, y, z, ang) => { const s = Math.sin(ang * 0.5); return [x*s, y*s, z*s, Math.cos(ang * 0.5)]; };
const turnQ = (q, v) => {
  const [x, y, z] = v, [a, b, c, w] = q;
  const i = 2*(b*z - c*y), j = 2*(c*x - a*z), k = 2*(a*y - b*x);
  return [x + w*i + b*k - c*j, y + w*j + c*i - a*k, z + w*k + a*j - b*i];
};
const eulerQ = (e) => {
  const x = e[0]*0.5, y = e[1]*0.5, z = e[2]*0.5;
  const a = Math.cos(x), b = Math.cos(y), c = Math.cos(z);
  const i = Math.sin(x), j = Math.sin(y), k = Math.sin(z);
  return [i*b*c + a*j*k, a*j*c - i*b*k, a*b*k + i*j*c, a*b*c - i*j*k];
};
const anglesQ = (q) => {
  const [x, y, z, w] = q, m13 = 2*(x*z + w*y);
  const b = Math.asin(Math.min(1, Math.max(-1, m13)));
  if (Math.abs(m13) < 0.9999999) {
    return [Math.atan2(-2*(y*z - w*x), 1 - 2*(x*x + y*y)), b, Math.atan2(-2*(x*y - w*z), 1 - 2*(y*y + z*z))];
  }
  return [Math.atan2(2*(y*z + w*x), 1 - 2*(x*x + z*z)), b, 0];
};
const slerpQ = (a, b, t) => {
  if (t === 0) return a;
  if (t === 1) return b;
  let c = a[0]*b[0] + a[1]*b[1] + a[2]*b[2] + a[3]*b[3];
  let b0 = b[0], b1 = b[1], b2 = b[2], b3 = b[3];
  if (c < 0) { b0 = -b0; b1 = -b1; b2 = -b2; b3 = -b3; c = -c; }
  if (c >= 1) return a;
  const s2 = 1 - c*c;
  if (s2 <= 2.220446049250313e-16) {
    const m = [(1-t)*a[0]+t*b0, (1-t)*a[1]+t*b1, (1-t)*a[2]+t*b2, (1-t)*a[3]+t*b3];
    const n = Math.hypot(...m) || 1;
    return [m[0]/n, m[1]/n, m[2]/n, m[3]/n];
  }
  const s = Math.sqrt(s2), h = Math.atan2(s, c);
  const i = Math.sin((1-t)*h)/s, j = Math.sin(t*h)/s;
  return [a[0]*i + b0*j, a[1]*i + b1*j, a[2]*i + b2*j, a[3]*i + b3*j];
};
const unit3 = (a) => { const n = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0]/n, a[1]/n, a[2]/n]; };
const cross3 = (a, b) => [a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0]];
const mix3 = (a, b, t) => [a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t, a[2] + (b[2]-a[2])*t];
const dist3 = (a, b) => Math.hypot(a[0]-b[0], a[1]-b[1], a[2]-b[2]);
const isHang = (s) => HANG.some((h) => s.startsWith(h));

function grow(opt) {
  const R = new Rng(opt.seed);
  const branches = [], leaves = [];
  const f = opt.force, last = opt.levels, L = opt.leaves;
  const fn = Math.hypot(...f.direction) || 1;
  const pull = f.direction.map((c) => c / fn);
  const green = opt.type === 'evergreen';
  const todo = [[[0, 0, 0], [0, 0, 0], opt.length[0], opt.radius[0], 0, opt.sections[0], opt.segments[0], null]];
  const along = (rings, count, start, angle) => {
    const out = [], offset = R.random(), step = (1 - start) / count, slot = R.shuffled(count), n = rings.length - 1;
    for (let i = 0; i < count; i++) {
      const t = start + (i + R.random()) * step;
      const k = Math.min(n, (t * n) | 0);
      const [pa, ea, ra] = rings[k], [pb, eb, rb] = rings[Math.min(k + 1, n)];
      const a = (t - k / n) * n;
      const q = eulerQ(anglesQ(slerpQ(eulerQ(eb), eulerQ(ea), a)));
      const turned = mulQ(axisQ(0, 1, 0, TAU * (offset + (slot[i] + R.random(0.5, -0.5)) / count)), axisQ(1, 0, 0, angle * Math.PI / 180));
      out.push([t, [pa[0]+(pb[0]-pa[0])*a, pa[1]+(pb[1]-pa[1])*a, pa[2]+(pb[2]-pa[2])*a], mulQ(q, turned), (1-a)*ra + a*rb]);
    }
    return out;
  };
  let head = 0;
  while (head < todo.length) {
    let [at, way, length, radius, level, count, sides, parent] = todo[head++];
    const me = branches.length, rings = [];
    for (let i = 0; i <= count; i++) {
      const r = (i === count && level === last) ? 0.001 : radius * (1 - (green ? 1 : opt.taper[level]) * (i / count));
      const q = eulerQ(way);
      rings.push([at, way, r]);
      const d = turnQ(q, [0, length / count, 0]);
      at = [at[0]+d[0], at[1]+d[1], at[2]+d[2]];
      const a = R.random(), b = R.random();
      if (i === count) break;
      const g = Math.max(1, 1 / Math.sqrt(r)) * opt.gnarliness[level];
      let nq = mulQ(eulerQ([way[0] + (2*g*a - g), way[1], way[2] + (2*g*b - g)]), axisQ(0, 1, 0, opt.twist[level]));
      const up = turnQ(nq, [0, 1, 0]);
      const x = cross3(up, pull);
      const s = Math.hypot(x[0], x[1], x[2]);
      if (s > 1e-6) {
        const full = Math.atan2(s, up[0]*pull[0] + up[1]*pull[1] + up[2]*pull[2]);
        const ang = Math.max(-full, Math.min(full, f.strength / r));
        nq = mulQ(axisQ(x[0]/s, x[1]/s, x[2]/s, ang), nq);
      }
      way = anglesQ(nq);
    }
    branches.push({ level, rings: rings.map(([p, e, r]) => [p, eulerQ(e), r]), sides, parent });
    if (!green) {
      const [p, e, r] = rings[rings.length - 1];
      if (level < last) todo.push([p, e, opt.length[level+1], r, level+1, count, sides, me]);
      else leaves.push([p, eulerQ(e), L.size * (1 + R.random(L.variance, -L.variance)), me]);
    }
    if (level === last) {
      for (const [, p, q] of along(rings, L.count, L.start, L.angle)) {
        leaves.push([p, eulerQ(anglesQ(q)), L.size * (1 + R.random(L.variance, -L.variance)), me]);
      }
    } else {
      const k = level + 1;
      for (const [t, p, q, r] of along(rings, opt.children[level], opt.start[k], opt.angle[k])) {
        todo.push([p, anglesQ(q), opt.length[k] * (green ? 1 - t : 1), opt.radius[k] * r, k, opt.sections[k], opt.segments[k], me]);
      }
    }
  }
  return { branches, leaves };
}

function sampleRings(branch, stride = 1, factor = 1) {
  const n = Math.max(3, (branch.sides * factor + 0.5) | 0), R = branch.rings;
  const keep = [];
  for (let i = 0; i < R.length; i += stride) keep.push(R[i]);
  if ((R.length - 1) % stride) keep.push(R[R.length - 1]);
  return keep.map(([p, q, r]) => {
    const loop = [];
    for (let j = 0; j < n; j++) {
      const ang = TAU * j / n;
      const d = turnQ(q, [r * Math.cos(ang), 0, r * Math.sin(ang)]);
      loop.push([p[0]+d[0], p[1]+d[1], p[2]+d[2]]);
    }
    return loop;
  });
}

class Plant {
  constructor(opt, R, levels, radius, height, clear, trunk, lie) {
    this.skel = grow(opt);
    this.radius = radius; this.height = height;
    this.bend = lie.bend ?? 0.3; this.soft = 0.55;
    this.lie = { up: lie.up ?? 0.2, out: lie.out ?? 0.5, roll: lie.roll ?? 0.7 };
    this.profile = lie.profile || null;
    const B = this.skel.branches;
    let minFork = Infinity, maxY = 1e-4;
    for (const b of B) {
      if (b.level === 1 && b.rings[0][0][1] > 0) minFork = Math.min(minFork, b.rings[0][0][1]);
      for (const [p] of b.rings) maxY = Math.max(maxY, p[1]);
    }
    this.fork = (minFork < Infinity ? minFork : 0) * 0.98;
    this.thick = trunk / B[0].rings[0][2];
    this.a = this.b = this.w = height / maxY;
    this.k = [0, 0];
    this.top = this.skel.leaves.reduce((m, l) => Math.max(m, l[0][1]), 1e-4);
    const twigs = new Map();
    for (const q of this.skel.leaves) {
      let arr = twigs.get(q[3]);
      if (!arr) { arr = []; twigs.set(q[3], arr); }
      arr.push(q);
    }
    for (const [bi, T] of twigs) {
      const origin = B[bi].rings[0][0];
      T.sort((a, b) => dist3(a[0], origin) - dist3(b[0], origin));
    }
    this.spots = {};
    const totalLeaves = this.skel.leaves.length || 1;
    for (const [name, d] of Object.entries(levels)) {
      const n = Math.min(d.cards, totalLeaves);
      const S = [], runs = [];
      let done = 0, given = 0;
      for (const T of twigs.values()) {
        done += T.length;
        const m = Math.max(1, Math.round(n * done / totalLeaves) - given);
        given += m;
        for (let i = 0; i < m; i++) {
          const a = Math.floor(T.length * i / m), b = Math.floor(T.length * (i + 1) / m);
          if (a < b) runs.push([T.slice(a, b), i === m - 1]);
        }
      }
      const hang = isHang(d.sprays[0]);
      for (let i = 0; i < runs.length; i++) {
        const [run, tip] = runs[i];
        let foot;
        if (tip && hang) foot = run[run.length - 1][0];
        else {
          let x = 0, y = 0, z = 0;
          for (const [p] of run) { x += p[0]; y += p[1]; z += p[2]; }
          foot = [x / run.length, y / run.length, z / run.length];
        }
        let wx = 0, wy = 0, wz = 0;
        for (const [, Q] of run) { const t = turnQ(Q, [0, 1, 0]); wx += t[0]; wy += t[1]; wz += t[2]; }
        S.push([foot, [wx, wy, wz], d.sprays[i % d.sprays.length], R.random(1.15, 0.85), R.gauss(), R.random() < 0.5, R.random(1, -1)]);
      }
      this.spots[name] = [S, d];
    }
    this.scale = {};
    const first = Object.keys(levels)[0];
    for (let i = 0; i < 6; i++) { this._size(); this._stretch(first, clear); }
    this._size();
    this.full = this._reach(first);
  }
  at(p, trunk = false) {
    const z = (trunk && p[1] < this.fork) ? p[1] * this.a : this.fork * this.a + (p[1] - this.fork) * this.b;
    let w = this.w;
    if (this.profile && p[1] > this.fork) {
      const t = Math.min(0.999, (p[1] - this.fork) / Math.max(1e-4, this.top - this.fork)) * (this.profile.length - 1);
      const i = t | 0, f = t - i;
      w *= this.profile[i] * (1 - f) + this.profile[i + 1] * f;
    }
    return [p[0] * w + this.k[0] * z, -p[2] * w + this.k[1] * z, z];
  }
  _size() {
    let lx = 9e9, ly = 9e9, lz = 9e9, hx = -9e9, hy = -9e9, hz = -9e9;
    for (const [p] of this.skel.leaves) {
      const q = this.at(p);
      if (q[0] < lx) lx = q[0]; if (q[0] > hx) hx = q[0];
      if (q[1] < ly) ly = q[1]; if (q[1] > hy) hy = q[1];
      if (q[2] < lz) lz = q[2]; if (q[2] > hz) hz = q[2];
    }
    this.mid = [(lx + hx) * 0.5, (ly + hy) * 0.5, (lz + hz) * 0.5];
    this.half = [Math.max(0.2, (hx - lx) * 0.5), Math.max(0.2, (hy - ly) * 0.5), Math.max(0.2, (hz - lz) * 0.5)];
    const a = this.radius, b = this.half[2];
    const around = 4 * Math.PI * Math.pow((Math.pow(a, 3.2) + 2 * Math.pow(a * b, 1.6)) / 3, 1 / 1.6);
    for (const [name, [S, d]] of Object.entries(this.spots)) {
      let sum = 0;
      for (const s of S) { const sp = SPRAYS[s[2]]; sum += sp.area * sp.cover * s[3] * s[3]; }
      this.scale[name] = Math.sqrt(d.cover * around / (sum || 1));
    }
  }
  _cards(name) {
    const [S, d] = this.spots[name], sc = this.scale[name], out = [];
    for (const [foot, way, spray, size, turned, flip, stray] of S) {
      let p = this.at(foot);
      const o = unit3([(p[0]-this.mid[0])/this.half[0], (p[1]-this.mid[1])/this.half[1], (p[2]-this.mid[2])/this.half[2]]);
      let along;
      if (isHang(spray)) along = unit3([o[0]*0.12 + 0.05*stray, o[1]*0.12, -1]);
      else {
        const w = unit3([way[0], -way[2], way[1]]);
        along = unit3([w[0] + o[0]*this.lie.out, w[1] + o[1]*this.lie.out, w[2] + o[2]*this.lie.out + this.lie.up]);
      }
      if (d.back) p = [p[0] - along[0]*d.back*sc*size, p[1] - along[1]*d.back*sc*size, p[2] - along[2]*d.back*sc*size];
      let n = cross3(cross3(along, o), along);
      n = (n[0]*n[0] + n[1]*n[1] + n[2]*n[2] > 1e-4) ? unit3(n) : unit3(cross3(along, [0.3, 1, 0.2]));
      const t = turned * (d.roll ?? this.lie.roll), s = cross3(along, n);
      const ct = Math.cos(t), st = Math.sin(t);
      out.push([spray, p, along, [n[0]*ct + s[0]*st, n[1]*ct + s[1]*st, n[2]*ct + s[2]*st], sc * size, flip]);
    }
    return out;
  }
  _reach(name) {
    const out = [[9e9, -9e9], [9e9, -9e9], [9e9, -9e9]];
    for (const [spray, foot, along, face, scale, flip] of this._cards(name)) {
      const side = cross3(along, face);
      for (const [, , cx, cy] of SPRAYS[spray].card) {
        const x = (flip ? -cx : cx) * scale, y = cy * scale;
        const z = -this.bend * (x*x + 0.35*y*y) / scale;
        for (let q = 0; q < 3; q++) {
          const v = foot[q] + side[q]*x + along[q]*y + face[q]*z;
          if (v < out[q][0]) out[q][0] = v;
          if (v > out[q][1]) out[q][1] = v;
        }
      }
    }
    return out;
  }
  _stretch(name, clear) {
    const [[x0, x1], [y0, y1], [z0, z1]] = this._reach(name);
    const wide = Math.max(x1 - x0, y1 - y0), f = this.fork;
    const ends = wide - 2 * Math.max(this.half[0], this.half[1]);
    this.w *= Math.max(0.3, Math.min(3, (2 * this.radius - ends) / Math.max(0.1, wide - ends)));
    const zm = this.mid[2] || 1;
    this.k = [this.k[0] - (x0 + x1) * 0.5 / zm, this.k[1] - (y0 + y1) * 0.5 / zm];
    const rise = Math.max(1e-3, this.top - f);
    this.b = Math.max(0.02, this.b + (this.height - z1) / rise);
    if (f > 0) {
      const a = Math.max(0.15 * this.height / this.top, this.a + (clear - z0) / f);
      this.b = Math.max(0.02, this.b - (a - this.a) * f / rise);
      this.a = a;
    }
  }
  open(p) {
    const x = (p[0]-this.mid[0])/this.half[0], y = (p[1]-this.mid[1])/this.half[1], z = (p[2]-this.mid[2])/this.half[2];
    const r = Math.hypot(x, y, z);
    return Math.max(0, Math.min(1, 1 - this.soft + this.soft * (Math.min(1, Math.max(0, (r - 0.35) / 0.7)) * 0.75 + 0.25 * Math.max(-1, Math.min(1, z)) + 0.12)));
  }
}

// Pack a single procedural tree geo (one LOD) into flat typed arrays matching kitexport.py
export function buildTreeGeo(spec) {
  const S = SPECIES[spec.species] || SPECIES.plane;
  const R = new Rng(spec.seed);
  const height = spec.height, radius = spec.radius;
  const wide = radius * S.wide, trunk = 0.045 + 0.013 * height + 0.012 * radius;
  const near = S.sprays, big = near.map((s) => s.split('_')[0] + '_big');
  const lod = spec.lod; // 0 or 1
  const levels = {
    0: { cards: near[0].startsWith('strand') || near[0].startsWith('garland') ? S.cards[0] : Math.round(S.cards[0] * 0.85), sprays: near, cover: S.cover },
    1: { cards: S.cards[1], sprays: isHang(near[0]) ? near : big, cover: S.cover * 1.1, roll: S.lie.roll * 0.6, back: 0.32 },
  };
  const clear = spec.species !== 'cypress' ? Math.max(S.clear * height, Math.min(1.75, 0.56 * height)) : S.clear * height;
  const opt = mergeOpt({ ...S.grow, seed: (spec.seed * 2654435761) >>> 0 & 0xfffff });
  const plant = new Plant(opt, R, levels, wide, height, clear, trunk, S.lie);

  // Per-material vertex accumulators (park coords -> web coords: [x, z, -y])
  const buckets = new Map();
  const getB = (m) => {
    let b = buckets.get(m);
    if (!b) { b = { pos: [], nrm: [], nkm: [], idx: [], painted: false }; buckets.set(m, b); }
    return b;
  };

  // 1. Bark
  if (spec.barkMat >= 0) {
    const b = getB(spec.barkMat); b.painted = true;
    const strip = STRIPS[S.bark], [u0, v0, u1, v1] = strip.box, len = strip.size[1];
    const stride = lod === 0 ? [1, 2, 3] : [2, 4, 5];
    const factor = lod === 0 ? [1, 0.85, 0.7] : [0.7, 0.6, 0.5];
    const maxLvl = lod === 0 ? 2 : 1;
    const fold = (t) => Math.abs((((t + 1) % 2) + 2) % 2 - 1);
    for (const br of plant.skel.branches) {
      if (br.level > maxLvl) continue;
      const keepLen = br.level ? Math.max(2, Math.round(br.rings.length * S.part)) : br.rings.length;
      const own = { level: br.level, rings: br.rings.slice(0, keepLen), sides: br.sides };
      const q = Math.min(br.level, stride.length - 1), s = stride[q];
      const midsRaw = [];
      for (let i = 0; i < own.rings.length; i += s) midsRaw.push(own.rings[i]);
      if ((own.rings.length - 1) % s) midsRaw.push(own.rings[own.rings.length - 1]);
      const loopsRaw = sampleRings(own, s, factor[q]);
      const L = [], M = [];
      for (let k = 0; k < midsRaw.length; k++) {
        const [p] = midsRaw[k], loop = loopsRaw[k];
        const m = plant.at(p, br.level === 0);
        const tk = br.level === 0 ? plant.thick * (1 + 0.35 * Math.exp(-m[2] / 0.16)) : plant.thick;
        const P = [];
        for (let j = loop.length - 1; j >= 0; j--) {
          const v = loop[j];
          P.push([m[0] + (v[0]-p[0])*tk, m[1] - (v[2]-p[2])*tk, m[2] + (v[1]-p[1])*tk]);
        }
        L.push(P); M.push(m);
      }
      if (br.level || midsRaw[midsRaw.length - 1][2] * plant.thick < 0.006) L[L.length - 1] = [M[M.length - 1]];
      else { L.push([M[M.length - 1]]); M.push(M[M.length - 1]); }
      const n = L[0].length, half = Math.max(1, n >> 1);
      const sideU = [];
      for (let j = 0; j <= n; j++) sideU.push((u0 + (u1 - u0) * fold(j / half)) / 254);
      let way = 0;
      const rowAt = [];
      for (let k = 0; k < L.length; k++) {
        const step = k ? dist3(M[k], M[k - 1]) / len : 0;
        way = step < 0.7 ? way + step : Math.round(way) + 1;
        const va = (v0 + (v1 - v0) * fold(way)) / 254;
        const baseV = b.pos.length / 3;
        rowAt.push([baseV, va, L[k].length === 1]);
        for (let j = 0; j < L[k].length; j++) {
          const pt = L[k][j], mc = M[k];
          let dx = pt[0]-mc[0], dy = pt[1]-mc[1], dz = pt[2]-mc[2];
          let dl = Math.hypot(dx, dy, dz);
          if (dl < 1e-6) { dx = 0; dy = 0; dz = 1; dl = 1; }
          const op = pt[2] > plant.mid[2] - plant.half[2] ? plant.open(pt) : Math.min(1, 0.55 + pt[2] * 0.5);
          const u = sideU[j];
          b.pos.push(pt[0], pt[2], -pt[1]);
          b.nrm.push(dx/dl, dz/dl, -dy/dl);
          b.nkm.push(1 - op, u * 2 - 1, 0, va * 2 - 1);
        }
      }
      for (let k = 0; k < L.length - 1; k++) {
        const [a] = rowAt[k], [c, , tip] = rowAt[k + 1];
        for (let j = 0; j < n; j++) {
          const i = (j + 1) % n;
          if (tip) b.idx.push(a + j, a + i, c);
          else { b.idx.push(a + j, a + i, c + i, a + j, c + i, c + j); }
        }
      }
    }
  }

  // 2. Leaves
  const lvlName = String(lod);
  const reach = plant._reach(lvlName);
  const ownReg = [0, 1, 2].map((q) => [(plant.full[q][0]+plant.full[q][1])*0.5, (reach[q][0]+reach[q][1])*0.5, (plant.full[q][1]-plant.full[q][0])/Math.max(1e-6, reach[q][1]-reach[q][0])]);
  const cards = plant._cards(lvlName);
  const lMats = spec.leafMats;
  for (let i = 0; i < cards.length; i++) {
    const [spray, foot, along, face, scale, flip] = cards[i];
    const mi = lMats.length > 1 && (i % 3 === 0) ? lMats[1] : lMats[0];
    const b = getB(mi); b.painted = true;
    const side = cross3(along, face);
    const out = unit3([(foot[0]-plant.mid[0])/plant.half[0], (foot[1]-plant.mid[1])/plant.half[1], (foot[2]-plant.mid[2])/plant.half[2]]);
    const poly = SPRAYS[spray].card;
    const baseV = b.pos.length / 3;
    for (const [u, v, cx, cy] of poly) {
      const x = (flip ? -cx : cx) * scale, y = cy * scale;
      const z = -plant.bend * (x*x + 0.35*y*y) / scale;
      const p0 = [foot[0] + side[0]*x + along[0]*y + face[0]*z, foot[1] + side[1]*x + along[1]*y + face[1]*z, foot[2] + side[2]*x + along[2]*y + face[2]*z];
      const whole = unit3([(p0[0]-plant.mid[0])/plant.half[0], (p0[1]-plant.mid[1])/plant.half[1], (p0[2]-plant.mid[2])/plant.half[2]]);
      const tuft = unit3([p0[0]-foot[0]+0.45*out[0]*scale, p0[1]-foot[1]+0.45*out[1]*scale, p0[2]-foot[2]+0.45*out[2]*scale]);
      const ln = unit3(mix3(whole, tuft, 0.4));
      const op = plant.open(p0);
      const pr = [ownReg[0][0] + (p0[0]-ownReg[0][1])*ownReg[0][2], ownReg[1][0] + (p0[1]-ownReg[1][1])*ownReg[1][2], ownReg[2][0] + (p0[2]-ownReg[2][1])*ownReg[2][2]];
      b.pos.push(pr[0], pr[2], -pr[1]);
      b.nrm.push(ln[0], ln[2], -ln[1]);
      b.nkm.push(1 - op, (u / 254) * 2 - 1, 0, (v / 254) * 2 - 1);
    }
    for (let k = 1; k < poly.length - 1; k++) b.idx.push(baseV, baseV + k, baseV + k + 1);
  }

  // 3. Optional fairy bulbs / lanterns along level-1 limbs
  if (spec.lightMat >= 0 && spec.lights !== 'none') {
    const b = getB(spec.lightMat);
    const limbs = plant.skel.branches.filter((br) => br.level === 1).map((br) => br.rings.map(([p, , r]) => [plant.at(p), r * plant.thick]));
    const addTetra = (cx, cy, cz, rad) => {
      const baseV = b.pos.length / 3;
      const pts = [[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]];
      for (const [dx, dy, dz] of pts) {
        const wx = cx + dx*rad, wy = cy + dy*rad, wz = cz + dz*rad;
        const l = Math.hypot(dx, dy, dz);
        b.pos.push(wx, wz, -wy);
        b.nrm.push(dx/l, dz/l, -dy/l);
        b.nkm.push(0, 0, 0, 1);
      }
      b.idx.push(baseV, baseV+1, baseV+2, baseV, baseV+3, baseV+1, baseV, baseV+2, baseV+3, baseV+1, baseV+3, baseV+2);
    };
    if (spec.lights === 'fairy') {
      const lim = Math.min(limbs.length, 7), step = lod === 0 ? 1 : 4;
      for (let li = 0; li < lim; li++) {
        const l = limbs[li];
        for (let t = 0; t < 11; t += step) {
          const f = t / 11 * (l.length - 1), idx = Math.min(l.length - 2, f | 0), k = f - idx;
          const [a, ra] = l[idx], [c] = l[idx + 1], w = t * 1.9 + li;
          const rad = (ra + 0.03);
          addTetra(a[0]+(c[0]-a[0])*k + Math.cos(w)*rad, a[1]+(c[1]-a[1])*k + Math.sin(w)*rad, a[2]+(c[2]-a[2])*k + 0.5*Math.sin(w*0.7)*rad, lod === 0 ? 0.025 : 0.032);
        }
      }
    } else if (spec.lights === 'lanterns') {
      const lim = Math.min(limbs.length, 5);
      for (let li = 0; li < lim; li++) {
        const l = limbs[li], q = l[Math.min(l.length - 1, Math.round(l.length * 0.6))][0];
        addTetra(q[0], q[1], Math.max(q[2] - 0.42, height > 3.4 ? 2.0 : 1.6), 0.09);
      }
    }
  }

  // Pack all buckets into flat typed arrays
  let totalV = 0, totalI = 0, maxAbs = 0.05;
  for (const b of buckets.values()) {
    totalV += b.pos.length / 3;
    totalI += b.idx.length;
    for (let i = 0; i < b.pos.length; i++) { const a = Math.abs(b.pos[i]); if (a > maxAbs) maxAbs = a; }
  }
  const pos = new Int16Array(totalV * 4);
  const nrm = new Int8Array(totalV * 4);
  const nkm = new Int8Array(totalV * 4);
  const kit = new Uint8Array(totalV * 4);
  const idx = new Uint32Array(totalI);
  const parts = [];
  const nearB = Math.max(0, Math.min(255, Math.round(spec.n)));
  const farB = Math.max(0, Math.min(255, Math.round(spec.f)));
  const wB = spec.w || 0;
  const invK = 32767 / maxAbs;
  let vOff = 0, iOff = 0;
  for (const [m, b] of buckets) {
    const nv = b.pos.length / 3, ni = b.idx.length;
    if (!nv || !ni) continue;
    for (let i = 0; i < nv; i++) {
      const o = (vOff + i) * 4, p = i * 3, q = i * 4;
      pos[o] = Math.round(b.pos[p] * invK);
      pos[o+1] = Math.round(b.pos[p+1] * invK);
      pos[o+2] = Math.round(b.pos[p+2] * invK);
      nrm[o] = Math.max(-127, Math.min(127, Math.round(b.nrm[p] * 127)));
      nrm[o+1] = Math.max(-127, Math.min(127, Math.round(b.nrm[p+1] * 127)));
      nrm[o+2] = Math.max(-127, Math.min(127, Math.round(b.nrm[p+2] * 127)));
      nkm[o] = Math.max(-127, Math.min(127, Math.round(b.nkm[q] * 127)));
      nkm[o+1] = Math.max(-127, Math.min(127, Math.round(b.nkm[q+1] * 127)));
      nkm[o+2] = Math.max(-127, Math.min(127, Math.round(b.nkm[q+2] * 127)));
      nkm[o+3] = Math.max(-127, Math.min(127, Math.round(b.nkm[q+3] * 127)));
      kit[o] = nearB; kit[o+1] = farB; kit[o+2] = wB; kit[o+3] = 0;
    }
    for (let i = 0; i < ni; i++) idx[iOff + i] = b.idx[i] + vOff;
    parts.push([m, vOff, nv, iOff, ni]);
    vOff += nv; iOff += ni;
  }
  return { k: maxAbs, pos, nrm, nkm, kit, idx, parts };
}
