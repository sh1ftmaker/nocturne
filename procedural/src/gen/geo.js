// Geometry writer for generated scenery. No three.js here: it runs in a worker as well as on the page.
// One vertex format for everything, so a whole house (walls, glass, iron, flowers) is one mesh, one draw call:
//   position f32x3 | normal i8x4 | uv f32x2, metres | color u8x4 (sRGB, a = wear) | aMat u8x4 (surface, ao, seed, house)
// What a surface looks like is decided per pixel from its id (gen/material.js).
export const M = {
  paint: 0, plaster: 1, brick: 2, rubble: 3, ashlar: 4, beam: 5, boards: 6, pantile: 7, tile: 8, slate: 9,
  window: 10, iron: 11, brass: 12, glow: 13, leaf: 14, canvas: 15, lead: 16, shop: 17, stone: 18, clay: 19,
};
export function rng(seed) {
  let a = (seed * 2654435761) >>> 0 || 1;
  const f = () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  f.in = (lo, hi) => lo + (hi - lo) * f();
  f.pick = (list) => list[Math.floor(f() * list.length)];
  return f;
}
export const hex = (h) => { const n = parseInt(h.replace('#', ''), 16); return [n >> 16, (n >> 8) & 255, n & 255]; };
export const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const len = (a) => Math.hypot(a[0], a[1], a[2]);
export const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
export const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);

/** A wall plane: o = a point at its foot, t = along it (to the right, seen from outside), n = outwards, up = y. */
export function plane(o, t, n, y = [0, 1, 0]) { return { o, t, n, y, at: (u, v, w = 0) => [o[0] + t[0] * u + y[0] * v + n[0] * w, o[1] + t[1] * u + y[1] * v + n[1] * w, o[2] + t[2] * u + y[2] * v + n[2] * w] }; }
export const shift = (F, u, v, w) => plane(F.at(u, v, w), F.t, F.n, F.y);

export class Geo {
  constructor(house = 0) { this.house = house; this.n = 0; this.cap = 4096; this.ni = 0; this.f = new Float32Array(this.cap * 5); this.b = new Uint8Array(this.cap * 12); this.s = new Int8Array(this.b.buffer); this.idx = new Uint32Array(12288); this.col = [200, 200, 200]; this.mat = 0; this.seed = 0; this.ao = 255; this.wear = 128; }
  use(mat, col, { seed = 0, ao = 1, wear = 0.5 } = {}) { this.mat = mat; if (col) this.col = typeof col === 'string' ? hex(col) : col; this.seed = Math.floor(seed * 255) & 255; this.ao = ao * 255; this.wear = wear * 255; return this; }
  vert(p, n, u, v, ao = this.ao) {
    if (this.n === this.cap) {
      this.cap *= 2; const f = new Float32Array(this.cap * 5); f.set(this.f); this.f = f;
      const b = new Uint8Array(this.cap * 12); b.set(this.b); this.b = b; this.s = new Int8Array(b.buffer);
    }
    const i = this.n++, a = i * 5, k = i * 12;
    this.f[a] = p[0]; this.f[a + 1] = p[1]; this.f[a + 2] = p[2]; this.f[a + 3] = u; this.f[a + 4] = v;
    this.s[k] = Math.round(n[0] * 127); this.s[k + 1] = Math.round(n[1] * 127); this.s[k + 2] = Math.round(n[2] * 127);
    this.b[k + 4] = this.col[0]; this.b[k + 5] = this.col[1]; this.b[k + 6] = this.col[2]; this.b[k + 7] = this.wear;
    this.b[k + 8] = this.mat; this.b[k + 9] = Math.max(0, Math.min(255, ao)); this.b[k + 10] = this.seed; this.b[k + 11] = this.house;
    return i;
  }
  tri(a, b, c) { if (this.ni + 3 > this.idx.length) { const t = new Uint32Array(this.idx.length * 2); t.set(this.idx); this.idx = t; } this.idx[this.ni++] = a; this.idx[this.ni++] = b; this.idx[this.ni++] = c; }
  /** convex polygon, counter-clockwise from outside; uv per point; aos optional per point */
  poly(pts, uvs, n, aos) {
    if (!n) { n = [0, 0, 0]; for (let i = 1; i + 1 < pts.length; i++) n = add(n, cross(sub(pts[i], pts[0]), sub(pts[i + 1], pts[0]))); n = norm(n); }
    const base = this.n;
    pts.forEach((p, i) => this.vert(p, n, uvs[i][0], uvs[i][1], aos ? aos[i] : this.ao));
    for (let i = 1; i + 1 < pts.length; i++) this.tri(base, base + i, base + i + 1);
  }
  /** quad a b c d (ccw), u along ab, v along ad, in metres from (u0, v0) */
  quad(a, b, c, d, u0 = 0, v0 = 0, aos) { const w = len(sub(b, a)), h = len(sub(d, a)); this.poly([a, b, c, d], [[u0, v0], [u0 + w, v0], [u0 + w, v0 + h], [u0, v0 + h]], null, aos); }
  /** box in a wall plane. chamfer: bevelled front edges; skip: letters of faces left out (l r t b f k) */
  box(F, u0, u1, v0, v1, w0, w1, { chamfer = 0, skip = 'k', along = u1 - u0 > v1 - v0 ? 'u' : 'v', off = 0 } = {}) {
    const P = F.at, has = (c) => !skip.includes(c), q = (a, b, c, d, lu, lv, u = 0, v = 0) => this.poly([a, b, c, d], along === 'u' ? [[u, v], [u + lu, v], [u + lu, v + lv], [u, v + lv]] : [[v, u], [v, u + lu], [v + lv, u + lu], [v + lv, u]]);
    const W = u1 - u0, H = v1 - v0, D = w1 - w0, k = Math.min(chamfer, W / 3, H / 3, D), m = w1 - k;
    const uv = (pts) => pts.map(([a, b]) => (along === 'u' ? [a + off, b] : [b + off, a]));
    if (has('f')) this.poly([P(u0 + k, v0 + k, w1), P(u1 - k, v0 + k, w1), P(u1 - k, v1 - k, w1), P(u0 + k, v1 - k, w1)], uv([[u0 + k, v0 + k], [u1 - k, v0 + k], [u1 - k, v1 - k], [u0 + k, v1 - k]]), F.n);
    if (k) {
      const e = (a, b, c, d, r) => this.poly([a, b, c, d], uv(r));
      e(P(u0, v0, m), P(u0 + k, v0 + k, w1), P(u0 + k, v1 - k, w1), P(u0, v1, m), [[u0, v0], [u0 + k, v0], [u0 + k, v1], [u0, v1]]);
      e(P(u1 - k, v0 + k, w1), P(u1, v0, m), P(u1, v1, m), P(u1 - k, v1 - k, w1), [[u1 - k, v0], [u1, v0], [u1, v1], [u1 - k, v1]]);
      e(P(u0 + k, v1 - k, w1), P(u1 - k, v1 - k, w1), P(u1, v1, m), P(u0, v1, m), [[u0, v1 - k], [u1, v1 - k], [u1, v1], [u0, v1]]);
      e(P(u0, v0, m), P(u1, v0, m), P(u1 - k, v0 + k, w1), P(u0 + k, v0 + k, w1), [[u0, v0], [u1, v0], [u1, v0 + k], [u0, v0 + k]]);
    }
    if (has('l')) this.poly([P(u0, v0, w0), P(u0, v0, m), P(u0, v1, m), P(u0, v1, w0)], along === 'u' ? [[0, v0], [D, v0], [D, v1], [0, v1]] : [[v0 + off, 0], [v0 + off, D], [v1 + off, D], [v1 + off, 0]]);
    if (has('r')) this.poly([P(u1, v0, m), P(u1, v0, w0), P(u1, v1, w0), P(u1, v1, m)], along === 'u' ? [[0, v0], [D, v0], [D, v1], [0, v1]] : [[v0 + off, 0], [v0 + off, D], [v1 + off, D], [v1 + off, 0]]);
    if (has('t')) this.poly([P(u0, v1, m), P(u1, v1, m), P(u1, v1, w0), P(u0, v1, w0)], along === 'u' ? [[u0 + off, 0], [u1 + off, 0], [u1 + off, D], [u0 + off, D]] : [[0, u0], [0, u1], [D, u1], [D, u0]]);
    if (has('b')) this.poly([P(u0, v0, w0), P(u1, v0, w0), P(u1, v0, m), P(u0, v0, m)], along === 'u' ? [[u0 + off, 0], [u1 + off, 0], [u1 + off, D], [u0 + off, D]] : [[0, u0], [0, u1], [D, u1], [D, u0]]);
    if (has('k') && !skip.includes('k')) this.poly([P(u1, v0, w0), P(u0, v0, w0), P(u0, v1, w0), P(u1, v1, w0)], uv([[u1, v0], [u0, v0], [u0, v1], [u1, v1]]));
    void q;
  }
  /** a straight beam on a wall plane from (u, v) to (u, v), bw wide, standing w0..w1 off it */
  beam(F, p, q, bw, w0, w1, chamfer = 0.012, off = 0) {
    const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy); if (L < 0.02) return;
    const cx = dx / L, cy = dy / L, D = [F.t[0] * cx + F.y[0] * cy, F.t[1] * cx + F.y[1] * cy, F.t[2] * cx + F.y[2] * cy], U = [F.y[0] * cx - F.t[0] * cy, F.y[1] * cx - F.t[1] * cy, F.y[2] * cx - F.t[2] * cy];
    this.box(plane(F.at(p[0], p[1], 0), D, F.n, U), 0, L, -bw / 2, bw / 2, w0, w1, { chamfer, off, along: 'u' });
  }
  /** round bar or cone between two points */
  rod(a, b, r0, r1 = r0, sides = 6, caps = true) {
    const d = norm(sub(b, a)), x = norm(cross(Math.abs(d[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0], d)), y = cross(d, x), L = len(sub(b, a)), base = this.n, C = (2 * Math.PI * Math.max(r0, r1));
    for (let i = 0; i <= sides; i++) { const t = (i / sides) * Math.PI * 2, n = add([x[0] * Math.cos(t), x[1] * Math.cos(t), x[2] * Math.cos(t)], y, Math.sin(t)); const N = norm(add(n, d, (r0 - r1) / L)); this.vert(add(a, n, r0), N, 0, (i / sides) * C); this.vert(add(b, n, r1), N, L, (i / sides) * C); }
    for (let i = 0; i < sides; i++) { const k = base + i * 2; this.tri(k, k + 2, k + 3); this.tri(k, k + 3, k + 1); }
    if (caps && r1 > 0.004) { const pts = []; for (let i = 0; i < sides; i++) { const t = (i / sides) * Math.PI * 2; pts.push(add(b, add([x[0] * Math.cos(t), x[1] * Math.cos(t), x[2] * Math.cos(t)], y, Math.sin(t)), r1)); } this.poly(pts, pts.map(() => [0, 0]), d); }
  }
  /** a turned profile round a vertical axis: [[radius, height], ...] from the foot up */
  lathe(c, prof, sides = 8, { uvScale = 1, phase = 0 } = {}) {
    for (let k = 0; k + 1 < prof.length; k++) {
      const [r0, y0] = prof[k], [r1, y1] = prof[k + 1], base = this.n, sl = Math.hypot(r1 - r0, y1 - y0) || 1, ny = (r0 - r1) / sl, nr = (y1 - y0) / sl;
      for (let i = 0; i <= sides; i++) { const t = phase + (i / sides) * Math.PI * 2, s = Math.sin(t), q = Math.cos(t), U = (i / sides) * 2 * Math.PI * Math.max(r0, r1) * uvScale; this.vert([c[0] + s * r0, c[1] + y0, c[2] + q * r0], [s * nr, ny, q * nr], U, y0); this.vert([c[0] + s * r1, c[1] + y1, c[2] + q * r1], [s * nr, ny, q * nr], U, y1); }
      for (let i = 0; i < sides; i++) { const b = base + i * 2; if (r0 > 1e-4) this.tri(b, b + 2, b + 3); if (r1 > 1e-4) this.tri(b, b + 3, b + 1); }
    }
  }
  /** a wall with openings: cells between all edges, cut to the convex outline pieces. ao(u, v) -> 0..1 */
  wall(F, pieces, holes = [], { cutsV = [], ao = null, uv = [0, 0] } = {}) {
    for (const piece of pieces) {
      const us = piece.map((p) => p[0]), vs = piece.map((p) => p[1]), u0 = Math.min(...us), u1 = Math.max(...us), v0 = Math.min(...vs), v1 = Math.max(...vs);
      const inside = (x, a, b) => x > a + 1e-4 && x < b - 1e-4, uniq = (a) => [...new Set(a.map((x) => +x.toFixed(4)))].sort((x, y) => x - y);
      const H = holes.filter((h) => h[0] < u1 && h[1] > u0 && h[2] < v1 && h[3] > v0);
      const cv = uniq([v0, v1, ...cutsV.filter((x) => inside(x, v0, v1)), ...H.flatMap((h) => [h[2], h[3]]).filter((x) => inside(x, v0, v1))]);
      for (let j = 0; j + 1 < cv.length; j++) {
        const a = cv[j], b = cv[j + 1], m = (a + b) / 2, row = H.filter((h) => h[2] < m && h[3] > m).sort((x, y) => x[0] - y[0]);
        let u = u0; const spans = [];
        for (const h of row) { if (h[0] > u + 1e-4) spans.push([u, h[0]]); u = Math.max(u, h[1]); }
        if (u < u1 - 1e-4) spans.push([u, u1]);
        for (const [s, e] of spans) {
          let pts = [[s, a], [e, a], [e, b], [s, b]];
          for (let i = 0; i < piece.length && pts.length; i++) { // clip by each edge of the piece (ccw)
            const p = piece[i], q = piece[(i + 1) % piece.length], side = (x) => (q[0] - p[0]) * (x[1] - p[1]) - (q[1] - p[1]) * (x[0] - p[0]), out = [];
            for (let k = 0; k < pts.length; k++) { const x = pts[k], y = pts[(k + 1) % pts.length], sx = side(x), sy = side(y); if (sx >= -1e-6) out.push(x); if ((sx > 1e-6 && sy < -1e-6) || (sx < -1e-6 && sy > 1e-6)) { const t = sx / (sx - sy); out.push([x[0] + (y[0] - x[0]) * t, x[1] + (y[1] - x[1]) * t]); } }
            pts = out;
          }
          if (pts.length > 2) this.poly(pts.map((p) => F.at(p[0], p[1], 0)), pts.map((p) => [p[0] + uv[0], p[1] + uv[1]]), F.n, ao ? pts.map((p) => ao(p[0], p[1]) * 255) : undefined);
        }
      }
    }
  }
  done() {
    const n = this.n, pos = new Float32Array(n * 3), uv = new Float32Array(n * 2), nor = new Int8Array(n * 4), col = new Uint8Array(n * 4), mat = new Uint8Array(n * 4);
    for (let i = 0; i < n; i++) { pos.set(this.f.subarray(i * 5, i * 5 + 3), i * 3); uv[i * 2] = this.f[i * 5 + 3]; uv[i * 2 + 1] = this.f[i * 5 + 4]; nor.set(this.s.subarray(i * 12, i * 12 + 4), i * 4); col.set(this.b.subarray(i * 12 + 4, i * 12 + 8), i * 4); mat.set(this.b.subarray(i * 12 + 8, i * 12 + 12), i * 4); }
    const index = n < 65536 ? new Uint16Array(this.idx.subarray(0, this.ni)) : this.idx.slice(0, this.ni);
    return { pos, uv, nor, col, mat, index };
  }
}
