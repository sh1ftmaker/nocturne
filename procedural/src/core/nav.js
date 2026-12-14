// The navmesh of a generated park (parkgen/nav.py): where a guest can walk, as convex polygons with links, all lands in one
// graph. Strollers, crews, mascots and couples find their way on it; without the files everybody keeps to the old lanes.
//
//   nav.find(from, to, path)      a way from point to point (A* over polygons, then the string pulled tight); true when found
//   nav.points(from, to)          the same as an array of Vector3, for code that wants a list
//   nav.nearest(pos, out, reach)  the nearest point of the mesh, or null
//   nav.isWalkable(pos)           is there mesh under this point?
//   nav.random(out, opts)         a place to go: { near, min, max, land, areas }
//   nav.stroll(g, speed, dt)      moves one of the crowd (modules/guests.js) and its party
//   nav.steer(m, target)          where to head first when something stands between a mascot and her target
//
// Searches for the crowd wait in a queue and take at most BUDGET ms of a frame. Nothing here makes garbage while walking.
// ?nav draws the mesh and the ways, ?nav=0 leaves the mesh out (to compare).
import * as THREE from 'three';

const BUDGET = 0.7;        // ms of path searching in one frame
const CORNERS = 40;        // longest way kept, in corners; whoever gets to the end of it asks again
const BUCKET = 4;          // metres
const PAD = 0.22;          // how far ways keep from the ends of an opening, on top of the mesh's own distance
const ROOM = 0.72;         // strollers keep this far from one another
const AREAS = ['pavement', 'road', 'square', 'gate', 'yard'];
const COST = [1, 1.7, 1, 1, 3.5];
const DRAW = [3, 0.5, 2, 0.15, 0];   // where the crowd likes to go, per square metre
const COLOR = [0x4fc3e8, 0x8a86a8, 0xf0b050, 0xff4fa0, 0x58a860];

export class Path {
  constructor() { this.x = new Float32Array(CORNERS); this.y = new Float32Array(CORNERS); this.z = new Float32Array(CORNERS); this.n = 0; this.i = 0; this.whole = true; }
}

export async function createNav(ctx, lands) {
  const want = new URLSearchParams(location.search).get('nav');
  let files;
  try {
    files = await Promise.all(lands.map(async (l) => {
      const r = await fetch(`data/nav/${l}.json`, { cache: 'no-cache' });
      if (!r.ok) throw new Error(`data/nav/${l}.json: ${r.status}`);
      return r.json();
    }));
  } catch (e) {
    console.warn('[nav] no navmesh, everybody keeps to the lanes:', e.message);
    return null;
  }
  const nav = build(ctx, files);
  if (want === '0') { ctx.navUnused = nav; return null; }      // only tools/nav_check.mjs looks at it
  if (want !== null) nav.debug(true);
  return nav;
}

function build(ctx, files) {
  // ------------------------------------------------------------ the mesh in flat arrays
  let N = 0, E = 0, C = 0;
  const base = {};
  for (const f of files) {
    base[f.land] = N;
    C += f.v.length / 3;
    for (let i = 0; i < f.p.length; i += 2 + 2 * f.p[i + 1]) { N++; E += f.p[i + 1]; }
  }
  const VX = new Float32Array(C), VY = new Float32Array(C), VZ = new Float32Array(C);
  const first = new Int32Array(N + 1), EV = new Int32Array(E), EN = new Int32Array(E);
  const area = new Uint8Array(N), land = new Uint8Array(N), size = new Float32Array(N);
  const CX = new Float32Array(N), CZ = new Float32Array(N), PA = new Float32Array(N), PB = new Float32Array(N), PC = new Float32Array(N);
  const x0 = new Float32Array(N), x1 = new Float32Array(N), z0 = new Float32Array(N), z1 = new Float32Array(N);
  const names = files.map((f) => f.land);
  let p = 0, e = 0, v = 0;
  for (let l = 0; l < files.length; l++) {
    const f = files[l], b = v, start = p;
    for (let i = 0; i < f.v.length; i += 3, v++) { VX[v] = f.v[i] * f.cell; VZ[v] = f.v[i + 1] * f.cell; VY[v] = f.v[i + 2] / 100; }
    for (let i = 0; i < f.p.length; i += 2 + 2 * f.p[i + 1], p++) {
      first[p] = e;
      area[p] = AREAS.indexOf(f.areas[f.p[i]]);
      land[p] = l;
      for (let k = 0; k < f.p[i + 1]; k++, e++) { EV[e] = b + f.p[i + 2 + 2 * k]; EN[e] = f.p[i + 3 + 2 * k] < 0 ? -1 : start + f.p[i + 3 + 2 * k]; }
    }
    first[p] = e;
    for (const [q, k, other, r] of f.x) if (other in base) EN[first[start + q] + k] = base[other] + r;
  }
  const next = (q, i) => (i + 1 === first[q + 1] ? first[q] : i + 1);
  let bx0 = Infinity, bz0 = Infinity, bx1 = -Infinity, bz1 = -Infinity;
  for (let q = 0; q < N; q++) {
    x0[q] = z0[q] = Infinity; x1[q] = z1[q] = -Infinity;
    const n = first[q + 1] - first[q];
    let nx = 0, ny = 0, nz = 0, sx = 0, sy = 0, sz = 0;
    for (let i = first[q]; i < first[q + 1]; i++) {
      const a = EV[i], c = EV[next(q, i)];
      x0[q] = Math.min(x0[q], VX[a]); x1[q] = Math.max(x1[q], VX[a]); z0[q] = Math.min(z0[q], VZ[a]); z1[q] = Math.max(z1[q], VZ[a]);
      sx += VX[a]; sy += VY[a]; sz += VZ[a];
      nx += (VY[a] - VY[c]) * (VZ[a] + VZ[c]); ny += (VZ[a] - VZ[c]) * (VX[a] + VX[c]); nz += (VX[a] - VX[c]) * (VY[a] + VY[c]);
    }
    CX[q] = sx / n; CZ[q] = sz / n; size[q] = Math.abs(ny) / 2;
    PA[q] = -nx / ny; PB[q] = -nz / ny; PC[q] = sy / n - PA[q] * CX[q] - PB[q] * CZ[q];   // height = PA x + PB z + PC
    bx0 = Math.min(bx0, x0[q]); bz0 = Math.min(bz0, z0[q]); bx1 = Math.max(bx1, x1[q]); bz1 = Math.max(bz1, z1[q]);
  }
  const height = (q, x, z) => PA[q] * x + PB[q] * z + PC[q];
  // seen in the web's (x, z) the corners run clockwise: inside is where this is <= 0
  const side = (i, j, x, z) => (VX[j] - VX[i]) * (z - VZ[i]) - (VZ[j] - VZ[i]) * (x - VX[i]);

  // buckets of polygons by place
  const gw = Math.ceil((bx1 - bx0) / BUCKET) + 1, gh = Math.ceil((bz1 - bz0) / BUCKET) + 1;
  const bucket = (x, z) => Math.min(gh - 1, Math.max(0, Math.floor((z - bz0) / BUCKET))) * gw + Math.min(gw - 1, Math.max(0, Math.floor((x - bx0) / BUCKET)));
  const gridStart = new Int32Array(gw * gh + 1);
  const spread = (f) => { for (let q = 0; q < N; q++) for (let j = Math.floor((z0[q] - bz0) / BUCKET); j <= Math.floor((z1[q] - bz0) / BUCKET); j++) for (let i = Math.floor((x0[q] - bx0) / BUCKET); i <= Math.floor((x1[q] - bx0) / BUCKET); i++) f(j * gw + i, q); };
  spread((b) => { gridStart[b + 1]++; });
  for (let b = 0; b < gw * gh; b++) gridStart[b + 1] += gridStart[b];
  const gridPoly = new Int32Array(gridStart[gw * gh]), fill = gridStart.slice();
  spread((b, q) => { gridPoly[fill[b]++] = q; });

  function inside(q, x, z, eps = 4e-3) {                // metres of tolerance
    if (x < x0[q] - eps || x > x1[q] + eps || z < z0[q] - eps || z > z1[q] + eps) return false;
    for (let i = first[q]; i < first[q + 1]; i++) { const a = EV[i], c = EV[next(q, i)]; if (side(a, c, x, z) > eps * (Math.abs(VX[c] - VX[a]) + Math.abs(VZ[c] - VZ[a]))) return false; }
    return true;
  }
  /** The polygon under a point, the one nearest in height where levels lie over each other; -1 if none. */
  function locate(x, y, z, dy = 1.6) {
    if (x < bx0 || x > bx1 || z < bz0 || z > bz1) return -1;
    const b = bucket(x, z);
    let best = -1, d = dy;
    for (let k = gridStart[b]; k < gridStart[b + 1]; k++) {
      const q = gridPoly[k], t = Math.abs(height(q, x, z) - y);
      if (t < d && inside(q, x, z)) { d = t; best = q; }
    }
    return best;
  }
  const near = { q: -1, x: 0, z: 0, d: 0 };
  function closest(q, x, z) {                          // nearest point of polygon q, kept in `near` if it beats it
    for (let i = first[q]; i < first[q + 1]; i++) {
      const a = EV[i], c = EV[next(q, i)], ex = VX[c] - VX[a], ez = VZ[c] - VZ[a];
      const t = Math.min(1, Math.max(0, ((x - VX[a]) * ex + (z - VZ[a]) * ez) / (ex * ex + ez * ez || 1)));
      const px = VX[a] + ex * t, pz = VZ[a] + ez * t, d = Math.hypot(px - x, pz - z);
      if (d < near.d) { near.d = d; near.q = q; near.x = px; near.z = pz; }
    }
  }
  /** Snap a point to the mesh: the polygon (or -1), its place in `near`. */
  function snap(x, y, z, reach = 2.5, dy = 1.6) {
    const q = locate(x, y, z, dy);
    near.q = q; near.x = x; near.z = z; near.d = 0;
    if (q >= 0) return q;
    near.d = reach;
    if (reach > 12) {
      for (let k = 0; k < N; k++) if (Math.abs(height(k, CX[k], CZ[k]) - y) < dy && Math.max(x0[k] - x, x - x1[k], z0[k] - z, z - z1[k]) < near.d) closest(k, x, z);
      return near.q;
    }
    for (let gz = z - reach; gz < z + reach + BUCKET; gz += BUCKET) {
      for (let gx = x - reach; gx < x + reach + BUCKET; gx += BUCKET) {
        const b = bucket(Math.min(gx, x + reach), Math.min(gz, z + reach));
        for (let k = gridStart[b]; k < gridStart[b + 1]; k++) if (Math.abs(height(gridPoly[k], x, z) - y) < dy) closest(gridPoly[k], x, z);
      }
    }
    return near.q;
  }

  /** Walk over the mesh in a straight line: the polygon at the far end, or -1 when an edge of the mesh is in the way. */
  function line(q, ax, az, bx, bz) {
    let from = -1;
    for (let guard = 0; guard < 80; guard++) {
      if (inside(q, bx, bz)) return q;
      let out = -1, best = Infinity, miss = Infinity, round = -1;
      for (let i = first[q]; i < first[q + 1]; i++) {
        const a = EV[i], c = EV[next(q, i)];
        const t = side(a, c, bx, bz);
        if (t <= 0 || (EN[i] === from && from >= 0)) continue;   // the far end is on the inner side of this edge
        const s = side(a, c, ax, az);
        if (s > 1e-3 * (Math.abs(VX[c] - VX[a]) + Math.abs(VZ[c] - VZ[a]))) { if (EN[i] >= 0) round = i; continue; }   // only where the line runs through a corner
        const k = Math.max(0, s / (s - t));
        if (k > best + 1e-4) continue;
        // several edges in one line (or a corner hit exactly): the one the crossing really lies on
        const ex = VX[c] - VX[a], ez = VZ[c] - VZ[a], u = ((ax + (bx - ax) * k - VX[a]) * ex + (az + (bz - az) * k - VZ[a]) * ez) / (ex * ex + ez * ez || 1);
        const o = Math.max(0, -u, u - 1) * (Math.abs(ex) + Math.abs(ez)) + (EN[i] < 0 ? 1e-3 : 0);
        if (k < best - 1e-4 || o < miss) { best = k; miss = o; out = i; }
      }
      if (out < 0) out = round;
      if (out < 0 || EN[out] < 0) return -1;
      from = q;
      q = EN[out];
    }
    return -1;
  }

  // ------------------------------------------------------------ A* over the polygons
  const G = new Float32Array(N), back = new Int32Array(N), seen = new Uint32Array(N), shut = new Uint32Array(N);
  const ox = new Float32Array(N), oz = new Float32Array(N);       // where the way enters a polygon
  const hk = new Float32Array(N * 4), hv = new Int32Array(N * 4);
  let stamp = 0, heap = 0;
  function push(k, q) {
    if (heap >= hv.length) return;
    let i = heap++;
    while (i > 0) { const up = (i - 1) >> 1; if (hk[up] <= k) break; hk[i] = hk[up]; hv[i] = hv[up]; i = up; }
    hk[i] = k; hv[i] = q;
  }
  function pop() {
    const out = hv[0], k = hk[--heap], q = hv[heap];
    let i = 0;
    for (;;) {
      let c = 2 * i + 1;
      if (c >= heap) break;
      if (c + 1 < heap && hk[c + 1] < hk[c]) c++;
      if (hk[c] >= k) break;
      hk[i] = hk[c]; hv[i] = hv[c]; i = c;
    }
    hk[i] = k; hv[i] = q;
    return out;
  }
  const trail = new Int32Array(Math.max(N, 2048));    // also for the fine grid below
  const closed = new Uint8Array(E);                    // openings that people who stand about leave no room in
  let shunX = 1e9, shunZ = 1e9;                        // somebody who stands in the way: the next search goes round them
  let last = 0;                                        // polygons looked at by the last search
  function search(a, ax, az, b, bx, bz, keep) {
    stamp++;
    heap = last = 0;
    G[a] = 0; back[a] = -1; seen[a] = stamp; ox[a] = ax; oz[a] = az;
    push(Math.hypot(bx - ax, bz - az), a);
    while (heap) {
      const q = pop();
      if (shut[q] === stamp) continue;
      shut[q] = stamp;
      last++;
      if (q === b) return true;
      for (let i = first[q]; i < first[q + 1]; i++) {
        const r = EN[i];
        if (r < 0 || shut[r] === stamp) continue;
        const s = EV[i], t = EV[next(q, i)], ex = VX[t] - VX[s], ez = VZ[t] - VZ[s], l2 = ex * ex + ez * ez || 1;
        // cross the opening where the straight line from here to the goal comes nearest to it
        const da = side(s, t, ox[q], oz[q]), db = side(s, t, bx, bz);
        let k;
        if ((da < 0) !== (db < 0) && da !== db) { const u = da / (da - db), px = ox[q] + (bx - ox[q]) * u, pz = oz[q] + (bz - oz[q]) * u; k = ((px - VX[s]) * ex + (pz - VZ[s]) * ez) / l2; }
        else k = ((ox[q] - VX[s]) * ex + (oz[q] - VZ[s]) * ez) / l2;
        const pad = Math.min(0.5, PAD / Math.sqrt(l2));
        k = Math.min(1 - pad, Math.max(pad, k));
        const px = VX[s] + ex * k, pz = VZ[s] + ez * k;
        const c = G[q] + (Math.hypot(px - ox[q], pz - oz[q]) * COST[area[q]] + closed[i] * 20) * (keep >= 0 && land[q] !== keep ? 8 : 1) + ((px - shunX) * (px - shunX) + (pz - shunZ) * (pz - shunZ) < 5 ? 25 : 0);
        if (seen[r] === stamp && c >= G[r]) continue;
        seen[r] = stamp; G[r] = c; back[r] = i; ox[r] = px; oz[r] = pz;
        push(c + Math.hypot(bx - px, bz - pz), r);
      }
    }
    return false;
  }
  const owner = new Int32Array(E);                     // edge -> its polygon
  for (let q = 0; q < N; q++) for (let i = first[q]; i < first[q + 1]; i++) owner[i] = q;

  /** Pull the string through the openings between a and b (the funnel algorithm) into a path. */
  function pull(a, ax, az, b, bx, bz, path) {
    let n = 0;
    for (let q = b; back[q] >= 0; q = owner[back[q]]) trail[n++] = back[q];
    path.n = path.i = 0;
    path.whole = true;
    const put = (x, y, z) => {
      if (path.n && Math.hypot(path.x[path.n - 1] - x, path.z[path.n - 1] - z) < 0.05) return true;
      if (path.n === CORNERS) { path.whole = false; return false; }
      path.x[path.n] = x; path.y[path.n] = y; path.z[path.n++] = z;
      return true;
    };
    const ay = height(a, ax, az), by = height(b, bx, bz);          // heights come along: there may be several levels
    let px = ax, pz = az, lx = ax, lz = az, rx = ax, rz = az, li = n, ri = n, ly = ay, ry = ay;
    const cross = (ox_, oz_, ux, uz, wx, wz) => (ux - ox_) * (wz - oz_) - (uz - oz_) * (wx - ox_);
    let guard = 0;
    for (let k = n - 1; k >= -1 && guard < 4000; k--, guard++) {
      let nlx = bx, nlz = bz, nrx = bx, nrz = bz, nly = by, nry = by;
      if (k >= 0) {
        const i = trail[k], s = EV[i], t = EV[next(owner[i], i)], ex = VX[t] - VX[s], ez = VZ[t] - VZ[s];
        const pad = Math.min(0.45, PAD / (Math.hypot(ex, ez) || 1));
        nlx = VX[s] + ex * pad; nlz = VZ[s] + ez * pad; nrx = VX[t] - ex * pad; nrz = VZ[t] - ez * pad;
        nly = VY[s] + (VY[t] - VY[s]) * pad; nry = VY[t] - (VY[t] - VY[s]) * pad;
      }
      // `l` is the end of the opening that lies at the positive side of the way
      if (cross(px, pz, rx, rz, nrx, nrz) >= 0 || (rx === px && rz === pz)) {
        if ((rx === px && rz === pz) || cross(px, pz, lx, lz, nrx, nrz) <= 0) { rx = nrx; ry = nry; rz = nrz; ri = k; }
        else {
          if (!put(lx, ly, lz)) return;
          px = lx; pz = lz; k = li; rx = px; ry = ly; rz = pz; lx = px; lz = pz; ri = li;
          continue;
        }
      }
      if (cross(px, pz, lx, lz, nlx, nlz) <= 0 || (lx === px && lz === pz)) {
        if ((lx === px && lz === pz) || cross(px, pz, rx, rz, nlx, nlz) >= 0) { lx = nlx; ly = nly; lz = nlz; li = k; }
        else {
          if (!put(rx, ry, rz)) return;
          px = rx; pz = rz; k = ri; lx = px; ly = ry; lz = pz; rx = px; rz = pz; li = ri;
          continue;
        }
      }
    }
    put(bx, by, bz);
  }

  function find(from, to, path, { reach = 2.5, keep = -1 } = {}) {
    const a = snap(from.x, from.y, from.z, reach);
    if (a < 0) return false;
    const ax = near.x, az = near.z, b = snap(to.x, to.y, to.z, reach);
    if (b < 0) return false;
    const bx = near.x, bz = near.z;
    if (!search(a, ax, az, b, bx, bz, keep)) return false;
    pull(a, ax, az, b, bx, bz, path);
    return true;
  }

  // ------------------------------------------------------------ places to go
  const sum = new Float32Array(N);
  /** A random place, with luck depending on size and liking of the area. Returns the polygon or -1. */
  function choose(out, x, z, min, max, only = -1, like = DRAW) {
    let t = 0;
    for (let q = 0; q < N; q++) {
      const d = Math.hypot(CX[q] - x, CZ[q] - z);
      t += d < min || d > max || (only >= 0 && land[q] !== only) ? 0 : size[q] * like[area[q]];
      sum[q] = t;
    }
    if (!t) return -1;
    const pick = Math.random() * t;
    let a = 0, b = N - 1;
    while (a < b) { const m = (a + b) >> 1; if (sum[m] > pick) b = m; else a = m + 1; }
    // a point in it: corners weighted at random
    let w = 0, px = 0, pz = 0;
    for (let i = first[a]; i < first[a + 1]; i++) { const k = -Math.log(1 - Math.random() * 0.999); w += k; px += VX[EV[i]] * k; pz += VZ[EV[i]] * k; }
    out.x = px / w; out.z = pz / w; out.y = height(a, out.x, out.z);
    return a;
  }

  // ------------------------------------------------------------ bodies that keep apart
  const bodies = [], waiting = [];
  const cellHead = new Int32Array(gw * gh), LOOK = 2.4;
  let tick = 0, clock = 0;
  const stars = new Map();                             // the mascots and the player, whom people give more room
  function star(who, pos) {
    let b = stars.get(who);
    if (!b) { b = { x: 0, y: 0, z: 0, link: -1, wide: 1.5 }; stars.set(who, b); bodies.push(b); }
    b.x = pos.x; b.y = pos.y; b.z = pos.z;
  }
  let counted = 0;
  function count() {                                   // who stands about (chats, queues) is there to stay
    counted = bodies.length;
    closed.fill(0);
    const there = bodies.filter((b) => !b.way && !b.wide);
    for (const b of there) {
      for (let k = gridStart[bucket(b.x, b.z)]; k < gridStart[bucket(b.x, b.z) + 1]; k++) {
        const q = gridPoly[k];
        for (let i = first[q]; i < first[q + 1]; i++) {
          if (EN[i] < 0 || closed[i]) continue;
          const s = EV[i], t = EV[next(q, i)], l = Math.hypot(VX[t] - VX[s], VZ[t] - VZ[s]), m = Math.max(2, Math.ceil(l / 0.2));
          let run = 0, most = 0, met = false;          // the widest piece nobody stands in
          for (let u = 0; u <= m; u++) {
            const x = VX[s] + (VX[t] - VX[s]) * u / m, z = VZ[s] + (VZ[t] - VZ[s]) * u / m;
            if (there.some((o) => Math.hypot(o.x - x, o.z - z) < 0.65 && Math.abs(o.y - VY[s]) < 1.5)) { run = 0; met = true; } else most = Math.max(most, run += l / m);
          }
          if (met && most < 0.35) closed[i] = 1;
        }
      }
    }
  }
  function crowd() {
    if (bodies.length !== counted && tick % 30 === 2) count();
    star(ctx.player, ctx.player.position);
    const l = ctx.mascots?.list?.();
    if (l) for (let i = 0; i < l.length; i++) star(l[i], l[i].pos);
    cellHead.fill(-1);
    for (let i = 0; i < bodies.length; i++) { const b = bodies[i], c = bucket(b.x, b.z); b.link = cellHead[c]; cellHead[c] = i; }
  }
  /** Calls f(body, dx, dz, distance) for everybody but g within `reach` of a place. */
  const round = [], MANY = 24;
  function around(x, y, z, reach, g) {
    let n = 0;
    const i0 = Math.max(0, Math.floor((x - reach - bx0) / BUCKET)), i1 = Math.min(gw - 1, Math.floor((x + reach - bx0) / BUCKET));
    const j0 = Math.max(0, Math.floor((z - reach - bz0) / BUCKET)), j1 = Math.min(gh - 1, Math.floor((z + reach - bz0) / BUCKET));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) for (let k = cellHead[j * gw + i]; k >= 0 && n < MANY; k = bodies[k].link) {
      const o = bodies[k];
      if (o !== g && Math.abs(o.y - y) < 1.5 && Math.hypot(o.x - x, o.z - z) < reach) round[n++] = o;
    }
    return n;
  }
  const still = (o) => !o.way || Math.hypot(o.way.vx, o.way.vz) < 0.15;
  /** Is somebody standing so near a place that one cannot get to it? */
  function taken(x, y, z, g) {
    for (let k = around(x, y, z, 1.9, g) - 1; k >= 0; k--) { const o = round[k]; if ((!g.party || o.party !== g.party) && still(o) && Math.hypot(o.x - x, o.z - z) < (o.wide ? 1.9 : 0.75)) return true; }
    return false;
  }
  // ---- round people who stand in the way. They are no part of the mesh, so a way may run through them: then a fine grid of the
  // few metres about a walker finds the way past, and that piece goes into the way.
  const FINE = 0.25, HALF = 20, SIDE = 2 * HALF + 1, CELLS = SIDE * SIDE;
  const fg = new Float32Array(CELLS), fb = new Int32Array(CELLS), fs = new Uint32Array(CELLS), ff = new Int8Array(CELLS), fk = new Float32Array(CELLS * 4), fv = new Int32Array(CELLS * 4);
  const sx_ = new Float32Array(48), sz_ = new Float32Array(48), sr_ = new Float32Array(48), spare = new Path();
  let standing = 0, round_ = 0;
  function gather(g, reach) {                          // who stands within reach, with the room each takes
    standing = 0;
    for (let k = around(g.x, g.y, g.z, reach, g) - 1; k >= 0; k--) {
      const o = round[k];
      if ((o.party && o.party === g.party) || !still(o)) continue;
      sx_[standing] = o.x; sz_[standing] = o.z; sr_[standing++] = o.wide ? 1.8 : 0.66;
    }
    return standing;
  }
  function held(x, z, k) { for (let i = 0; i < standing; i++) { const a = x - sx_[i], b = z - sz_[i], r = sr_[i] * k; if (a * a + b * b < r * r) return true; } return false; }
  function heldLine(ax, az, bx, bz, k) {
    const ex = bx - ax, ez = bz - az, l2 = ex * ex + ez * ez || 1e-9;
    for (let i = 0; i < standing; i++) {
      const t = Math.min(1, Math.max(0, ((sx_[i] - ax) * ex + (sz_[i] - az) * ez) / l2)), a = ax + ex * t - sx_[i], b = az + ez * t - sz_[i], r = sr_[i] * k;
      if (a * a + b * b < r * r) return true;
    }
    return false;
  }
  /** Does the next bit of a walker's way run into people who stand? */
  function barred(w, far = 3.5) {
    const g = w.g, p = w.path;
    if (!gather(g, far + 1.8)) return false;
    let x = g.x, z = g.z, go = far;
    const k = w.squeeze * 0.85;
    for (let i = p.i; i < p.n && go > 0; i++) {
      const l = Math.hypot(p.x[i] - x, p.z[i] - z), t = Math.min(1, go / (l || 1)), nx = x + (p.x[i] - x) * t, nz = z + (p.z[i] - z) * t;
      // whoever stands too near already is left behind, not avoided
      if (heldLine(x, z, nx, nz, k) && !(i === p.i && held(x, z, k) && !held(nx, nz, k))) return true;
      go -= l; x = nx; z = nz;
    }
    return false;
  }
  /** Lead a walker's way past the people who stand on it. False when there is no room. */
  function past(w) {
    const g = w.g, p = w.path, R = HALF * FINE - 0.3;
    w.squeeze = 1;
    if (!p.n || !gather(g, R + 1.8)) return true;
    const y = height(w.q, g.x, g.z), x0_ = g.x - HALF * FINE, z0_ = g.z - HALF * FINE;
    for (const k of [1, 0.72, 0.5]) {                  // with less room if it must be
      // follow the way to the first free place behind them
      let x = g.x, z = g.z, met = false, at = -1, tx = 0, tz = 0, end = true;
      scan: for (let i = 0; i < p.n; i++) {
        const l = Math.hypot(p.x[i] - x, p.z[i] - z), n = Math.max(1, Math.ceil(l / 0.2));
        for (let u = 1; u <= n; u++) {
          const sx = x + (p.x[i] - x) * u / n, sz = z + (p.z[i] - z) * u / n;
          if (Math.abs(sx - g.x) > R || Math.abs(sz - g.z) > R) { end = false; break scan; }
          if (held(sx, sz, k)) { met = true; at = -1; } else if (met && at < 0) { at = i; tx = sx; tz = sz; }
        }
        x = p.x[i]; z = p.z[i];
      }
      if (!met) { w.squeeze = k; return true; }
      if (at < 0) {                                    // they stand at the very end of it: stop before them
        if (!end) continue;
        x = g.x; z = g.z;
        for (let i = 0; i < p.n; i++) {
          if (heldLine(x, z, p.x[i], p.z[i], k)) {
            const l = Math.hypot(p.x[i] - x, p.z[i] - z);
            let u = l;
            while (u > 0 && heldLine(x, z, x + (p.x[i] - x) * u / l, z + (p.z[i] - z) * u / l, k)) u -= 0.1;
            u = Math.max(0, u) / (l || 1);
            p.x[i] = x + (p.x[i] - x) * u; p.z[i] = z + (p.z[i] - z) * u; p.n = i + 1;
            w.squeeze = k;
            return true;
          }
          x = p.x[i]; z = p.z[i];
        }
      }
      // A* on the fine grid
      round_++;
      heap = 0;
      const open = (c) => {
        if (fs[c] !== round_) {
          fs[c] = round_; fg[c] = Infinity;
          const cx = x0_ + (c % SIDE) * FINE, cz = z0_ + Math.floor(c / SIDE) * FINE;
          ff[c] = !held(cx, cz, k) && locate(cx, y, cz) >= 0 ? 1 : 0;
        }
        return ff[c] > 0;
      };
      const a = HALF * SIDE + HALF, b = Math.round((tz - z0_) / FINE) * SIDE + Math.round((tx - x0_) / FINE);
      open(a); open(b);
      ff[a] = ff[b] = 1; fg[a] = 0; fb[a] = -1;
      let n = 1, found = false;
      fk[0] = 0; fv[0] = a;
      while (n) {
        let c = fv[0];
        const lk = fk[--n], lv = fv[n];                // pop
        for (let i = 0; ;) { let m = 2 * i + 1; if (m >= n) { fk[i] = lk; fv[i] = lv; break; } if (m + 1 < n && fk[m + 1] < fk[m]) m++; if (fk[m] >= lk) { fk[i] = lk; fv[i] = lv; break; } fk[i] = fk[m]; fv[i] = fv[m]; i = m; }
        if (c === b) { found = true; break; }
        if (ff[c] === 2) continue;
        ff[c] = 2;
        const ci = c % SIDE, cj = (c - ci) / SIDE;
        for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
          if ((!di && !dj) || ci + di < 0 || ci + di >= SIDE || cj + dj < 0 || cj + dj >= SIDE) continue;
          const e = c + dj * SIDE + di;
          if (!open(e) || ff[e] === 2 || (di && dj && (!open(c + di) || !open(c + dj * SIDE)))) continue;
          const cost = fg[c] + (di && dj ? 1.414 : 1);
          if (cost >= fg[e] || n >= fv.length) continue;
          fg[e] = cost; fb[e] = c;
          const h = cost + Math.hypot(ci + di - (b % SIDE), cj + dj - Math.floor(b / SIDE));
          let i = n++;                                 // push
          while (i > 0) { const up = (i - 1) >> 1; if (fk[up] <= h) break; fk[i] = fk[up]; fv[i] = fv[up]; i = up; }
          fk[i] = h; fv[i] = e;
        }
      }
      if (!found) continue;
      let m = 0;
      for (let c = b; c >= 0; c = fb[c]) trail[m++] = c;
      // the straight pieces of it
      const fx = (i) => (i === 0 ? tx : x0_ + (trail[i] % SIDE) * FINE), fz = (i) => (i === 0 ? tz : z0_ + Math.floor(trail[i] / SIDE) * FINE);
      spare.n = 0;
      x = g.x; z = g.z;
      let q = w.q;
      for (let i = m - 1; i > 0 && spare.n < CORNERS - 1;) {
        let j = i - 1;
        for (let t = 0; t < i - 1; t++) if (!heldLine(x, z, fx(t), fz(t), k * 0.97) && line(q, x, z, fx(t), fz(t)) >= 0) { j = t; break; }
        x = fx(j); z = fz(j);
        const at_ = locate(x, y, z);
        if (at_ >= 0) q = at_;
        spare.x[spare.n] = x; spare.z[spare.n] = z; spare.y[spare.n++] = height(q, x, z);
        i = j;
      }
      for (let i = at; i < p.n; i++) {
        if (spare.n === CORNERS) { p.whole = false; break; }
        spare.x[spare.n] = p.x[i]; spare.y[spare.n] = p.y[i]; spare.z[spare.n++] = p.z[i];
      }
      p.x.set(spare.x); p.y.set(spare.y); p.z.set(spare.z); p.n = spare.n; p.i = 0;
      w.squeeze = k;
      return true;
    }
    return false;
  }
  const TURNS = [0, -0.35, 0.35, -0.7, 0.7, -1.1, 1.1, -1.55, 1.55, -2.1, 2.1];   // radians; right before left
  /**
   * The heading towards (dx, dz) that gets past everybody: of a few directions the straightest in which nobody is run into
   * within AHEAD seconds. People who stand close together count as closed, so one goes round a group and not into it.
   * Sets w.hx, w.hz (the heading), w.slow (how much of the speed is left) and w.ax, w.az (apart, when already too close).
   */
  const AHEAD = 2.2;
  function avoid(w, dx, dz, go, d) {
    const g = w.g, n = around(g.x, g.y, g.z, LOOK + 0.8, g);
    let sx = 0, sz = 0;
    w.hx = dx; w.hz = dz; w.slow = 1;
    for (let k = 0; k < n; k++) {
      const o = round[k], ex = g.x - o.x, ez = g.z - o.z, e = Math.hypot(ex, ez), room = o.party && o.party === g.party ? 0.6 : 0.5;
      if (e < room) { const f = (room - e) * 2.6 / Math.max(e, 0.05); sx += e > 0.01 ? ex * f : Math.sin(w.seed) * 0.5; sz += e > 0.01 ? ez * f : Math.cos(w.seed) * 0.5; }
    }
    const s = Math.hypot(sx, sz), q = s > 0.9 ? 0.9 / s : 1;
    w.ax = sx * q; w.az = sz * q;
    if (go < 0.1 || !n) { w.turned = 0; return; }
    let best = Infinity;
    for (let t = 0; t < TURNS.length; t++) {
      const a = TURNS[t], c = Math.cos(a), e = Math.sin(a), hx = dx * c - dz * e, hz = dz * c + dx * e;
      let risk = 0;
      for (let k = 0; k < n; k++) {
        const o = round[k];
        if (o.party && o.party === g.party) continue;
        const px = o.x - g.x, pz = o.z - g.z, r = still(o) ? (o.wide ? 1.45 : 0.5) * w.squeeze : ROOM, now = Math.hypot(px, pz);   // the way itself leads past who stands
        const vx = hx * go - (o.way ? o.way.vx : 0), vz = hz * go - (o.way ? o.way.vz : 0), v2 = vx * vx + vz * vz;
        if (v2 < 0.01) continue;
        let when = (px * vx + pz * vz) / v2;
        if (when <= 0) continue;                       // behind, or getting away from them
        when = Math.min(when, AHEAD, now < d + r ? AHEAD : d / go);      // beyond the corner does not matter yet
        const miss = Math.hypot(px - vx * when, pz - vz * when);
        if (miss < r) risk += (1 - miss / Math.max(r, 0.01)) * (2.2 - 1.4 * when / AHEAD) * (now < r ? 0.6 : 1) + 0.25;
      }
      if (t) { const l = Math.min(0.9, d); if (line(w.q, g.x, g.z, g.x + hx * l, g.z + hz * l) < 0) risk += 2; }
      // keep to the side once chosen, or two people dance in front of each other
      const score = risk * 2.5 + Math.abs(a) * 0.55 + (w.turned && a && Math.sign(a) !== w.turned ? 0.5 : 0);
      if (score < best - 1e-6) { best = score; w.hx = hx; w.hz = hz; w.side = a ? Math.sign(a) : 0; w.slow = risk > 0.9 ? 0.55 : 1; }
      if (!t && risk === 0) break;                     // the way is free
    }
    w.turned = w.side;
  }
  /** Move a walker to (x, z) as far as the mesh lets it, sliding along the edge. */
  function slide(w, x, z) {
    let q = w.q;
    for (let guard = 0; guard < 12; guard++) {
      let worst = 1e-3, at = -1, miss = Infinity;
      for (let i = first[q]; i < first[q + 1]; i++) {
        const a = EV[i], c = EV[next(q, i)], ex = VX[c] - VX[a], ez = VZ[c] - VZ[a], l = Math.hypot(ex, ez) || 1, d = side(a, c, x, z) / l;
        if (d < 1e-3 || d < worst - 1e-4) continue;
        const u = ((x - VX[a]) * ex + (z - VZ[a]) * ez) / l, o = Math.max(0, -u, u - l);     // of edges in one line: the one it crosses
        if (d > worst + 1e-4 || o < miss) { worst = d; miss = o; at = i; }
      }
      if (at < 0) { w.q = q; w.g.x = x; w.g.z = z; return true; }
      if (EN[at] >= 0) { q = EN[at]; continue; }
      const a = EV[at], c = EV[next(q, at)], ex = VX[c] - VX[a], ez = VZ[c] - VZ[a], l = Math.hypot(ex, ez) || 1;
      x += (ez / l) * (worst + 2e-3); z -= (ex / l) * (worst + 2e-3);
    }
    return false;                                      // a corner too tight to slide round: stay where it was
  }

  // ------------------------------------------------------------ the crowd
  const goal = new THREE.Vector3(), here = new THREE.Vector3();
  const damp = (a, b, k, dt) => b + (a - b) * Math.exp(-k * dt);
  function turn(a, b, k, dt) { const d = Math.atan2(Math.sin(b - a), Math.cos(b - a)); return a + d * (1 - Math.exp(-k * dt)); }

  function enter(g) {
    const party = g.party || (g.party = {});
    party.who ||= [];
    let q = snap(g.x, g.y, g.z, 8, 2);
    if (q < 0) q = snap(g.x, g.y, g.z, 400, 50);
    const w = { g, q, path: new Path(), vx: 0, vz: 0, ax: 0, az: 0, seed: g.seed || Math.random() * 100, squeeze: 1, hx: 0, hz: 0, slow: 1, side: 0, turned: 0, rest: 0, asked: false, still: 0, mx: 0, mz: 0, check: Math.random() * 3, open: true, again: false, goal: new THREE.Vector3(),
      nth: party.who.length };
    if (q < 0) return null;
    g.x = near.x; g.z = near.z;
    party.who.push(w);
    return w;
  }
  function ask(w) { if (!w.asked) { w.asked = true; waiting.push(w); } }
  function answer(w) {                                 // a new way for one walker
    w.asked = false;
    const g = w.g, lead = w.g.party.who[0];
    here.set(g.x, height(w.q, g.x, g.z), g.z);
    if (lead !== w) goal.set(lead.g.x, height(lead.q, lead.g.x, lead.g.z), lead.g.z);
    else if (w.again) goal.copy(w.goal);
    else {
      for (let k = 0; k < 4; k++) {                    // not where somebody stands already
        if (choose(goal, g.x, g.z, 14, Math.random() < 0.25 ? 110 : 55, Math.random() < 0.8 ? land[w.q] : -1) < 0) return;
        if (!taken(goal.x, goal.y, goal.z, g)) break;
      }
    }
    w.again = false;
    w.goal.copy(goal);
    if (!find(here, goal, w.path)) { w.path.n = 0; return; }
    if (past(w)) return;
    // no room to get by: another way round whoever stands nearest, or another goal
    let e = 4;
    for (let i = 0; i < standing; i++) { const l = Math.hypot(sx_[i] - g.x, sz_[i] - g.z); if (l < e) { e = l; shunX = sx_[i]; shunZ = sz_[i]; } }
    const ok = find(here, goal, w.path);
    shunX = shunZ = 1e9;
    if (!ok || !past(w)) { w.path.n = w.path.i = 0; w.squeeze = 0.5; }
  }

  /** One frame of one of the crowd. Returns false when the mesh cannot take them: then they keep to their lane. */
  function stroll(g, speed, dt) {
    if (g.way === undefined) { g.x ||= 0; g.way = g.lane ? (seat(g), enter(g)) : null; }
    const w = g.way;
    if (!w) return false;
    // where the crowd module pushed them to make way for somebody counts as walked, as far as the mesh goes
    if (g.ox || g.oz) { const k = w.squeeze < 1 ? 0.15 : 1; slide(w, g.x + g.ox * k, g.z + g.oz * k); g.ox = g.oz = 0; }   // (hardly where it is narrow)
    const lead = g.party.who[0], path = w.path, look = ((tick + (w.seed * 13 | 0)) % 12) === 0;
    let tx = g.x, tz = g.z, go = 0;
    if (w === lead) {
      if (w.rest > 0) w.rest -= dt;
      else if (path.i >= path.n) { path.n = path.i = 0; ask(w); }
      else {
        go = speed;
        for (const o of g.party.who) if (o !== w && Math.hypot(o.g.x - g.x, o.g.z - g.z) > 3.2) { go *= 0.45; break; }   // nobody is left behind
        tx = path.x[path.i]; tz = path.z[path.i];
        // pushed aside so far that something stands between: the same goal, by a new way
        if (look && !w.asked && (line(w.q, g.x, g.z, tx, tz) < 0 || barred(w))) { w.again = true; ask(w); }
      }
    } else {
      // beside the one who leads, or a step behind
      const s = Math.sin(lead.g.yaw), c = Math.cos(lead.g.yaw), sideways = w.nth === 1 ? 0.8 : w.nth === 2 ? -0.1 : 0.75, behind = w.nth < 2 ? 0.05 : 1.05;
      tx = lead.g.x + c * sideways - s * behind; tz = lead.g.z - s * sideways - c * behind;
      const d = Math.hypot(tx - g.x, tz - g.z);
      if (look) {
        w.open = line(w.q, g.x, g.z, lead.g.x, lead.g.z) >= 0 && !(gather(g, 4) && Math.hypot(lead.g.x - g.x, lead.g.z - g.z) > 1 && heldLine(g.x, g.z, lead.g.x, lead.g.z, 0.6));
        w.fits = line(w.q, g.x, g.z, tx, tz) >= 0;
        if (!w.open) ask(w); else path.n = path.i = 0;
      }
      if (!w.open) {                                   // something is between them: round it
        if (path.i < path.n) { tx = path.x[path.i]; tz = path.z[path.i]; go = Math.min(1.9, speed * 1.4); }
      } else {
        if (w.fits === false) { tx = lead.g.x; tz = lead.g.z; }     // no room beside: behind
        const e = w.fits === false ? Math.hypot(tx - g.x, tz - g.z) - 1 : d;
        go = speed > 0 && e > 0.18 ? Math.min(Math.max(speed * 1.35, e > 2.5 ? 1.9 : 0), e * 1.6) : 0;
      }
    }
    let dx = tx - g.x, dz = tz - g.z;
    const d = Math.hypot(dx, dz);
    if (path.i < path.n) {
      const end = path.i === path.n - 1;
      if (d < (end ? 0.3 : 0.12) || (!end && d < 0.6 && line(w.q, g.x, g.z, path.x[path.i + 1], path.z[path.i + 1]) >= 0)) {
        path.i++;
        if (path.i >= path.n && w === lead && path.whole && Math.random() < 0.45) w.rest = 1 + Math.random() * 5;
      }
    }
    dx = d > 0.01 ? dx / d : 0; dz = d > 0.01 ? dz / d : 0;
    if (((tick + w.nth + (w.seed * 7 | 0)) & 3) === 0) avoid(w, dx, dz, go, d);
    else if (w.side === 0) { w.hx = dx; w.hz = dz; }   // nobody in the way: straight on, also between two looks
    dx = w.hx * go * w.slow; dz = w.hz * go * w.slow;
    if (speed > 0) { dx += w.ax; dz += w.az; }
    const v = Math.hypot(dx, dz), most = Math.max(go, 0.5) * 1.25;
    if (v > most) { dx *= most / v; dz *= most / v; }
    w.vx = damp(w.vx, dx, 6, dt); w.vz = damp(w.vz, dz, 6, dt);
    const bx = g.x, bz = g.z;
    slide(w, g.x + w.vx * dt, g.z + w.vz * dt);
    const moved = Math.hypot(g.x - bx, g.z - bz) / Math.max(dt, 1e-4);
    g.pace = moved;
    if (moved > 0.15) g.yaw = turn(g.yaw, Math.atan2(g.x - bx, g.z - bz), 7, dt);
    else if (w !== lead && go === 0) g.yaw = turn(g.yaw, lead.g.yaw, 2, dt);
    g.y = ctx.world.ground(g.x, g.z, height(w.q, g.x, g.z) + 0.5);
    // hardly any way made in three seconds of trying: another way, then another place
    if ((w.check -= dt) <= 0) {
      if (go > 0.3 && w.was && Math.hypot(g.x - w.mx, g.z - w.mz) < 0.5) { w.again = w === lead && ++w.still === 1; path.n = path.i = 0; ask(w); } else w.still = 0;
      w.was = go > 0.3; w.mx = g.x; w.mz = g.z; w.check = 3;
    }
    return true;
  }
  const seatP = { x: 0, z: 0 };
  function seat(g) {                                   // where their lane would have put them
    const l = g.lane, i = Math.min(l.samples.length - 1, Math.max(0, Math.round(g.s / l.step))), a = l.samples[i], b = l.samples[Math.min(l.samples.length - 1, i + 1)];
    const n = Math.hypot(b.x - a.x, b.z - a.z) || 1;
    seatP.x = a.x - ((b.z - a.z) / n) * g.lateral; seatP.z = a.z + ((b.x - a.x) / n) * g.lateral;
    g.x = seatP.x; g.y = a.y; g.z = seatP.z;
  }

  // ------------------------------------------------------------ mascots: round the corner first
  /** Null when the straight way to the target is free (or nobody knows better), else the corner to make for. */
  function steer(m, target) {
    const s = m.wayfind ||= { path: new Path(), via: new THREE.Vector3(), tx: 1e9, tz: 1e9, at: 0, free: true };
    if (target === s.via) return null;
    const gone = Math.hypot(target.x - s.tx, target.z - s.tz);
    if (clock > s.at || gone > 1.5) {
      s.at = clock + 0.35 + Math.random() * 0.15; s.tx = target.x; s.tz = target.z;
      const q = snap(m.pos.x, m.pos.y, m.pos.z, 1.2);
      if (q < 0) { s.free = true; return null; }
      const ax = near.x, az = near.z;
      s.free = Math.hypot(target.x - m.pos.x, target.z - m.pos.z) < 0.6;
      if (!s.free) {
        const b = snap(target.x, target.y, target.z, 1.6);
        s.free = b < 0 || line(q, ax, az, near.x, near.z) >= 0;
        if (!s.free) s.free = !find(m.pos, target, s.path, { reach: 1.6 }) || s.path.n < 2;
      }
    }
    if (s.free) return null;
    const p = s.path;
    while (p.i < p.n - 1 && Math.hypot(p.x[p.i] - m.pos.x, p.z[p.i] - m.pos.z) < 0.35) p.i++;
    if (p.i >= p.n - 1) return null;                   // the last bit is straight
    return s.via.set(p.x[p.i], m.pos.y, p.z[p.i]);
  }

  const one = new Path();
  const nav = {
    lands: names, polygons: N, bodies, walkers: () => bodies.filter((b) => b.way),
    find, stroll, steer, Path,
    get waiting() { return waiting.length; },
    get looked() { return last; },
    points(from, to, reach = 2.5) {
      if (!find(from, to, one, { reach })) return null;
      if (!one.whole) return null;
      const out = [from.clone()];
      let q = snap(from.x, from.y, from.z, reach), x = near.x, z = near.z;
      for (let i = 0; i < one.n; i++) {                // a point every metre, so that it follows stairs and bridges
        const n = Math.ceil(Math.hypot(one.x[i] - x, one.z[i] - z)), ax = x, az = z;
        for (let k = 1; k <= n; k++) {
          const nx = ax + (one.x[i] - ax) * k / n, nz = az + (one.z[i] - az) * k / n, r = line(q, x, z, nx, nz), prev = out[out.length - 1];
          if (r >= 0) q = r;
          x = nx; z = nz;
          if (Math.hypot(x - prev.x, z - prev.z) > 0.25) out.push(new THREE.Vector3(x, ctx.world.ground(x, z, height(q, x, z) + 0.5), z));
        }
      }
      if (Math.hypot(to.x - out[out.length - 1].x, to.z - out[out.length - 1].z) > 0.05 || out.length < 2) out.push(to.clone());
      return out;
    },
    nearest(pos, out = new THREE.Vector3(), reach = 4, dy = 1.6) {
      const q = snap(pos.x, pos.y, pos.z, reach, dy);
      if (q < 0) return null;
      return out.set(near.x, height(q, near.x, near.z), near.z);
    },
    isWalkable: (pos, dy = 1.6) => locate(pos.x, pos.y, pos.z, dy) >= 0,
    clear(a, b) { const q = snap(a.x, a.y, a.z, 0.8); return q >= 0 && line(q, near.x, near.z, b.x, b.z) >= 0; },
    landAt(pos) { const q = snap(pos.x, pos.y, pos.z, 30, 20); return q < 0 ? null : names[land[q]]; },
    areaAt(pos) { const q = locate(pos.x, pos.y, pos.z); return q < 0 ? null : AREAS[area[q]]; },
    random(out = new THREE.Vector3(), { near: n = null, min = 0, max = Infinity, land: l = null, areas = null } = {}) {
      const like = areas ? AREAS.map((a) => (areas.includes(a) ? 1 : 0)) : DRAW;
      return choose(out, n?.x ?? 0, n?.z ?? 0, n ? min : 0, n ? max : Infinity, l ? names.indexOf(l) : -1, like) < 0 ? null : out;
    },
    /** Somebody the crowd walks round: { x, y, z } that its owner keeps up to date. */
    body(b) { b.link = -1; bodies.push(b); return b; },
    update(dt) {
      tick++; clock += dt;
      crowd();
      const end = performance.now() + BUDGET;
      while (waiting.length && performance.now() < end) answer(waiting.shift());
      if (view) view.update(dt);
    },
    debug(on = true) { if (on && !view) view = draw(); else if (!on && view) { ctx.scene.remove(view.group); view = null; } },
    roam: () => roam(),
  };

  // ------------------------------------------------------------ the same for those who roam by a graph (people/roam.js)
  /** What people/roam.js makes of the lanes, made of the mesh instead: places to go as nodes, ways as corners. */
  function roam() {
    const nodes = [], taken = new Map(), key = (x, z) => `${Math.floor(x / 3.5)},${Math.floor(z / 3.5)}`;
    const marks = (k) => ctx.world.marks?.(k) || [];
    const rides = [...marks('RIDE').map((m) => m.pos), ...marks('DYN').filter((m) => /carousel|swing|coaster|boat|ferris|gondola|car\b/i.test(m.id)).map((m) => m.pos)];
    const sights = ['PHOTO', 'STALL', 'SHOP', 'SHOW', 'GAME', 'STAMP'].flatMap(marks);
    const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
    const node = (p, zone) => {
      const n = { i: -1, p, lane: 0, zone, edges: [1], ride: rides.some((r) => flat(r, p) < 7 && Math.abs(r.y - p.y) < 6), sight: null, tried: 0, main: true };
      let best = 9;
      for (const s of sights) { const d = flat(s.pos, p); if (d < best && d > 1.5 && Math.abs(s.pos.y - p.y) < 2.5) { best = d; n.sight = s.pos; } }
      return n;
    };
    for (let q = 0; q < N; q++) {
      if (area[q] > 2 || size[q] < 2) continue;         // pavement, road and squares
      const k = key(CX[q], CZ[q]);
      if (taken.has(k)) continue;
      const p = new THREE.Vector3(CX[q], 0, CZ[q]);
      p.y = ctx.world.ground(p.x, p.z, height(q, p.x, p.z) + 0.5);
      if (ctx.world.blocked?.(p, 0.45)) continue;
      taken.set(k, true);
      const n = node(p, names[land[q]]);
      n.i = nodes.length;
      nodes.push(n);
    }
    const way = new Path();
    const streets = {};
    const street = (l) => (streets[l] ||= nodes.filter((n) => n.zone === l));
    /** A beat ({ x, z, r }): the places round its middle, on the level of the one nearest to it, nearest first. */
    const around = (beat) => {
      if (beat.nodes) return beat.nodes;
      const d = (n) => Math.hypot(n.p.x - beat.x, n.p.z - beat.z);
      const all = nodes.filter((n) => !n.ride).sort((a, b) => d(a) - d(b));
      return (beat.nodes = all.filter((n, i) => (d(n) < beat.r || i < 4) && Math.abs(n.p.y - all[0].p.y) < 3));
    };
    return {
      nodes, street, around, ready: true, progress: 1, step: () => true,
      canWalk: (a, b) => nav.clear(a, b),
      nearest(pos, { maxDy = 1.6, max = 40 } = {}) {
        const p = nav.nearest(pos, new THREE.Vector3(), max, maxDy);
        if (!p) return null;
        p.y = ctx.world.ground(p.x, p.z, p.y + 0.5);
        return node(p, nav.landAt(p));
      },
      route(from, to, l = null) {
        if (!from || !to) return null;
        if (!find(from.p, to.p, way, { keep: l ? names.indexOf(l) : -1 })) return null;
        const out = [from];
        for (let i = 0; i < way.n; i++) {
          if (Math.hypot(way.x[i] - from.p.x, way.z[i] - from.p.z) < 0.3) continue;
          const p = new THREE.Vector3(way.x[i], ctx.world.ground(way.x[i], way.z[i], way.y[i] + 0.5), way.z[i]);
          out.push(i === way.n - 1 && way.whole ? to : { ...from, p, ride: rides.some((r) => flat(r, p) < 7), sight: null });
        }
        return out;
      },
      pick(from, recent = [], l = null, beat = null) {
        const least = beat ? 8 : l ? 14 : 25;
        const pool = (beat ? around(beat) : l ? street(l) : nodes).filter((n) => !n.ride && n !== from && (!from || flat(n.p, from.p) > least));
        let best = null, bs = -Infinity;
        for (let k = 0; k < 14 && pool.length; k++) {
          const n = pool[Math.floor(Math.random() * pool.length)];
          const s = (n.zone !== from?.zone ? 2 : 0) + (recent.includes(n.zone) ? 0 : 2) + (n.sight ? 1.5 : 0) + Math.random() * 3 - n.tried * 2;
          if (s > bs) { bs = s; best = n; }
        }
        return best;
      },
      report: () => ({ nodes: nodes.length, edges: 0, islands: 1, main: nodes.length, zones: Object.fromEntries(names.map((l) => [l, street(l).length])) }),
    };
  }

  // ------------------------------------------------------------ ?nav
  let view = null;
  function draw() {
    const group = new THREE.Group();
    group.name = 'nav_shell';
    const tris = [], tint = [], lines = [], c = new THREE.Color();
    for (let q = 0; q < N; q++) {
      c.setHex(COLOR[area[q]]).multiplyScalar(0.75 + 0.5 * ((q * 0.618) % 1));
      const a = EV[first[q]];
      for (let i = first[q]; i < first[q + 1]; i++) {
        const s = EV[i], t = EV[next(q, i)];
        lines.push(VX[s], VY[s] + 0.14, VZ[s], VX[t], VY[t] + 0.14, VZ[t]);
        if (i > first[q] && i < first[q + 1] - 1) for (const k of [a, s, t]) { tris.push(VX[k], VY[k] + 0.12, VZ[k]); tint.push(c.r, c.g, c.b); }
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(tris, 3));
    geo.setAttribute('color', new THREE.Float32BufferAttribute(tint, 3));
    const edges = new THREE.BufferGeometry();
    edges.setAttribute('position', new THREE.Float32BufferAttribute(lines, 3));
    const MAX = 6000, buf = new THREE.BufferGeometry(), pos = new THREE.BufferAttribute(new Float32Array(MAX * 3), 3);
    buf.setAttribute('position', pos);
    const flat = { transparent: true, depthWrite: false, toneMapped: false, fog: false };
    const ways = new THREE.LineSegments(buf, new THREE.LineBasicMaterial({ ...flat, color: 0xffff40, depthTest: false }));
    group.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ ...flat, vertexColors: true, opacity: 0.5, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 })),
      new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ ...flat, color: 0xffffff, opacity: 0.7 })), ways);
    for (const o of group.children) { o.frustumCulled = false; o.renderOrder = 5; }
    ctx.scene.add(group);
    let wait = 0;
    const run = (x, y, z, path, n) => {
      for (let i = path.i; i < path.n && n < MAX - 2; i++) {
        pos.setXYZ(n++, x, y, z);
        x = path.x[i]; z = path.z[i]; y = path.y[i] + 0.35;
        pos.setXYZ(n++, x, y, z);
      }
      return n;
    };
    return {
      group,
      update(dt) {
        if ((wait -= dt) > 0) return;
        wait = 0.2;
        let n = 0;
        for (const b of bodies) if (b.way) n = run(b.x, b.y + 0.3, b.z, b.way.path, n);
        for (const m of ctx.mascots?.list?.() || []) {
          const w = m.debug?.path?.();
          if (w) { let a = m.pos; for (const k of w) { if (n > MAX - 2) break; pos.setXYZ(n++, a.x, a.y + 0.35, a.z); pos.setXYZ(n++, k.p.x, k.p.y + 0.35, k.p.z); a = k.p; } }
          else if (m.wayfind && !m.wayfind.free) n = run(m.pos.x, m.pos.y + 0.35, m.pos.z, m.wayfind.path, n);
        }
        buf.setDrawRange(0, n);
        pos.needsUpdate = true;
      },
    };
  }
  return nav;
}
