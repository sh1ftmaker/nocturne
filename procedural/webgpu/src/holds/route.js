// Walking routes for two. Everything comes from the loaded park: PATH marks (lanes, with their
// heights), the colliders behind world.collide / world.blocked, and the water meshes. Nothing
// here knows where anything is, so it follows the park when the park moves.
import * as THREE from 'three';
import { STEP } from '../core/world.js';

const CELLS = 0.8;     // grid step of the local search (0.4 to get out of a pocket)
const NODE = 2;        // spacing of lane graph nodes
const LINK = 12;       // lanes closer than this are joined directly when the way is clear
const WIDE = 0.8;      // half width two people hand in hand would like
const NARROW = 0.45;   // and what they accept in a tight spot
const EDGE = 0.35;     // metres kept from a ledge
const CLIMB = 0.5;     // metres up or down in 0.4 m of way: stairs, not a ledge
const TIGHT = 0.3;     // and, to get out of a pocket among chairs, the least

const _p = new THREE.Vector3(), _s = new THREE.Vector3();
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

class Heap {
  constructor() { this.k = []; this.v = []; }
  get size() { return this.k.length; }
  push(key, value) {
    const k = this.k;
    const v = this.v;
    let i = k.length;
    k.push(key);
    v.push(value);
    while (i > 0) {
      const up = (i - 1) >> 1;
      if (k[up] <= key) break;
      k[i] = k[up];
      v[i] = v[up];
      i = up;
    }
    k[i] = key;
    v[i] = value;
  }
  pop() {
    const k = this.k;
    const v = this.v;
    const out = v[0];
    const lk = k.pop();
    const lv = v.pop();
    const n = k.length;
    if (n) {
      let i = 0;
      for (;;) {
        let c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && k[c + 1] < k[c]) c++;
        if (k[c] >= lk) break;
        k[i] = k[c];
        v[i] = v[c];
        i = c;
      }
      k[i] = lk;
      v[i] = lv;
    }
    return out;
  }
}

export function createRouter(ctx) {
  let water = null;  // Map cell -> triangles
  let graph = null;

  // ------------------------------------------------------------ what is walkable

  function readWater() {
    water = new Map();
    const a = new THREE.Vector3();
    const b = new THREE.Vector3();
    const c = new THREE.Vector3();
    ctx.scene.updateMatrixWorld();
    ctx.scene.traverse((o) => {
      if (!o.isMesh || ![].concat(o.material).some((m) => m?.name === 'water')) return;
      const pos = o.geometry.attributes.position;
      const idx = o.geometry.index;
      if (!pos?.array || (idx && !idx.array)) return; // let go of on a phone (core/phone.js)
      const n = idx ? idx.count : pos.count;
      for (let i = 0; i + 2 < n; i += 3) {
        a.fromBufferAttribute(pos, idx ? idx.getX(i) : i).applyMatrix4(o.matrixWorld);
        b.fromBufferAttribute(pos, idx ? idx.getX(i + 1) : i + 1).applyMatrix4(o.matrixWorld);
        c.fromBufferAttribute(pos, idx ? idx.getX(i + 2) : i + 2).applyMatrix4(o.matrixWorld);
        const y = (a.y + b.y + c.y) / 3;
        if (Math.max(a.y, b.y, c.y) - Math.min(a.y, b.y, c.y) > 0.4) continue; // falls and jets
        const tri = [a.x, a.z, b.x, b.z, c.x, c.z, y];
        for (let x = Math.floor(Math.min(a.x, b.x, c.x) / 4); x <= Math.floor(Math.max(a.x, b.x, c.x) / 4); x++) {
          for (let z = Math.floor(Math.min(a.z, b.z, c.z) / 4); z <= Math.floor(Math.max(a.z, b.z, c.z) / 4); z++) {
            const key = `${x},${z}`;
            if (!water.has(key)) water.set(key, []);
            water.get(key).push(tri);
          }
        }
      }
    });
  }

  function wet(x, y, z) {
    if (!water) readWater();
    const list = water.get(`${Math.floor(x / 4)},${Math.floor(z / 4)}`);
    if (!list) return false;
    for (const t of list) {
      if (t[6] < y - 0.8 || t[6] > y + 1.2) continue; // a bridge above it, or a basin on another level
      const d1 = (x - t[2]) * (t[1] - t[3]) - (t[0] - t[2]) * (z - t[3]);
      const d2 = (x - t[4]) * (t[3] - t[5]) - (t[2] - t[4]) * (z - t[5]);
      const d3 = (x - t[0]) * (t[5] - t[1]) - (t[4] - t[0]) * (z - t[1]);
      if (!((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0))) return true;
    }
    return false;
  }

  function free(x, y, z, r) {
    _p.set(x, y, z);
    return !ctx.world.blocked(_p, r) && !wet(x, y, z);
  }

  /**
   * The floor at a point for somebody who comes from height `from`, or null when there is none within `most` of it: a
   * ledge, the face of a cliff, the far side of a drop. (Never the height that was hoped for: that put routes, and
   * whoever was carried along them, inside the rock under the upper streets.)
   */
  function level(x, z, from, most) {
    const w = ctx.world;
    if (!w.ground) return from;
    const y = w.floorAt(x, z, from);
    return Number.isFinite(y) && Math.abs(y - from) <= most ? y : null;
  }
  /** Up or down from one cell to the next (0.2 m at a time: stairs as steep as a walker takes them, no ledges): the height there, or null. */
  function climb(x0, z0, y0, x1, z1) {
    const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, z1 - z0) / 0.2));
    let y = y0;
    for (let i = 1; i <= n && y !== null; i++) y = level(x0 + ((x1 - x0) * i) / n, z0 + ((z1 - z0) * i) / n, y, CLIMB);
    return y;
  }
  /** Both feet on it: no ledge within a foot's width. */
  const firm = (x, y, z) => level(x + EDGE, z, y, CLIMB) !== null && level(x - EDGE, z, y, CLIMB) !== null && level(x, z + EDGE, y, CLIMB) !== null && level(x, z - EDGE, y, CLIMB) !== null;
  /** Ground height near a point, or the height we expect there. */
  const ground = (x, z, hint) => level(x, z, hint, 1.6) ?? hint;
  const floor = (x, z) => !ctx.world.hasFloor || ctx.world.hasFloor(x, z);

  function clearLine(a, b, r) {
    const n = Math.max(1, Math.ceil(flat(a, b) / 0.4));
    let y = a.y;
    for (let i = 1; i <= n; i++) {
      const k = i / n, x = a.x + (b.x - a.x) * k, z = a.z + (b.z - a.z) * k;
      y = level(x, z, y, CLIMB);
      if (y === null || (i < n && (!free(x, y, z, r) || !firm(x, y, z)))) return false;
    }
    return Math.abs(y - b.y) < STEP;
  }

  // ------------------------------------------------------------ local grid search

  // (a generator, as everything that calls it: it stops now and then, so that a long search can be spread over frames)
  function* gridPath(from, to, r, margin = 24, limit = 60000, CELL = CELLS) {
    const x0 = Math.min(from.x, to.x) - margin;
    const z0 = Math.min(from.z, to.z) - margin;
    const w = Math.ceil((Math.abs(from.x - to.x) + 2 * margin) / CELL) + 1;
    const h = Math.ceil((Math.abs(from.z - to.z) + 2 * margin) / CELL) + 1;
    const total = w * h;
    const g = new Float32Array(total).fill(Infinity);
    const parent = new Int32Array(total).fill(-1);
    const state = new Uint8Array(total); // 0 unknown, 1 free, 2 solid
    const closed = new Uint8Array(total);
    const hy = new Float32Array(total); // the floor height of a cell, found from the cell it was reached from
    // (the floor is read where the walker would stand: by the height of the neighbour it comes from, so that
    // stairs, ramps and a bridge over a street each give their own level)
    const open = (i, from) => {
      if (!state[i]) {
        const x = x0 + (i % w) * CELL;
        const z = z0 + Math.floor(i / w) * CELL;
        const y = climb(x0 + (from % w) * CELL, z0 + Math.floor(from / w) * CELL, hy[from], x, z);
        if (y === null) return false; // not from there; from another side it may be (the edge of a terrace)
        hy[i] = y;
        // the two ends may sit against a counter or a boarding rail
        const near = Math.min(Math.hypot(x - from.x, z - from.z), Math.hypot(x - to.x, z - to.z)) < 1.6;
        state[i] = floor(x, z) && free(x, y, z, near ? 0.25 : r) && (near || r <= TIGHT || firm(x, y, z)) ? 1 : 2;
      }
      return state[i] === 1;
    };
    const index = (p) => Math.round((p.z - z0) / CELL) * w + Math.round((p.x - x0) / CELL);
    const start = index(from);
    const goal = index(to);
    hy[start] = ground(from.x, from.z, from.y); state[start] = 1;
    hy[goal] = ground(to.x, to.z, to.y);
    const gx = goal % w;
    const gz = Math.floor(goal / w);
    const heap = new Heap();
    g[start] = 0;
    heap.push(0, start);
    let seen = 0;
    let found = false;
    while (heap.size && seen < limit) {
      const i = heap.pop();
      if (closed[i]) continue;
      closed[i] = 1;
      if (++seen % 24 === 0) yield;
      if (i === goal) { found = true; break; }
      const cx = i % w;
      const cz = Math.floor(i / w);
      for (let ox = -1; ox <= 1; ox++) {
        for (let oz = -1; oz <= 1; oz++) {
          if (!ox && !oz) continue;
          const x = cx + ox;
          const z = cz + oz;
          if (x < 0 || z < 0 || x >= w || z >= h) continue;
          const j = z * w + x;
          if (closed[j] || (j !== goal && !open(j, i))) continue;
          const there = climb(x0 + cx * CELL, z0 + cz * CELL, hy[i], x0 + x * CELL, z0 + z * CELL);
          if (there === null || Math.abs(there - hy[j]) > 0.3) continue; // (another floor over or under this one)
          if (ox && oz && (!open(cz * w + x, i) || !open(z * w + cx, i))) continue;
          const cost = g[i] + (ox && oz ? 1.414 : 1) * CELL;
          if (cost >= g[j]) continue;
          g[j] = cost;
          parent[j] = i;
          heap.push(cost + Math.hypot(x - gx, z - gz) * CELL * 1.05, j);
        }
      }
    }
    if (!found) return null;
    const out = [];
    for (let i = parent[goal]; i >= 0 && i !== start; i = parent[i]) {
      const x = x0 + (i % w) * CELL;
      const z = z0 + Math.floor(i / w) * CELL;
      out.push(new THREE.Vector3(x, hy[i], z));
    }
    out.reverse();
    return [from.clone(), ...out, to.clone()];
  }

  function* search(from, to, margin, limit) {
    for (const r of [WIDE, NARROW, TIGHT]) { const way = yield* gridPath(from, to, r, margin, limit); if (way) return way; }
    return null;
  }

  // ------------------------------------------------------------ lane graph

  /** The lane graph, built in pieces: `yield` between them lets warm() give the frame back. */
  function* buildSteps() {
    const nodes = [];
    const hash = new Map();
    const add = (p, lane) => {
      const n = { p, lane, i: nodes.length, edges: [] };
      nodes.push(n);
      const key = `${Math.floor(p.x / LINK)},${Math.floor(p.z / LINK)}`;
      if (!hash.has(key)) hash.set(key, []);
      hash.get(key).push(n);
      return n;
    };
    const join = (a, b, cost, via = null) => {
      a.edges.push({ to: b.i, cost, via });
      b.edges.push({ to: a.i, cost, via: via ? [...via].reverse() : null });
    };
    const marks = (ctx.world.marks?.('PATH') || []).filter((m) => /^(lane|walk|route|parade)/.test(m.id));
    // a lane brushes lamp posts and runs where a counter or a wall was put later: its nodes stand on the floor and
    // clear of colliders, and a stretch that cannot be walked is not joined (it is found another way below)
    const stand = (pt) => {
      const y = level(pt.x, pt.z, pt.y, 1.6);
      if (y === null) return null;
      const p = new THREE.Vector3(pt.x, y, pt.z);
      ctx.world.collide?.(p, NARROW + 0.05);
      const there = level(p.x, p.z, y, 0.8);
      if (there === null) return null;
      p.y = there;
      return flat(p, pt) < 1.6 && !ctx.world.blocked(p, NARROW) ? p : null;
    };
    const mend = function* (a, b) {
      if (clearLine(a.p, b.p, NARROW)) return { cost: flat(a.p, b.p), via: null };
      const via = flat(a.p, b.p) < 9 && (yield* search(a.p, b.p, 8));
      return via ? { cost: lengthOf(via) * 1.1, via } : null;
    };
    for (const [lane, mark] of marks.entries()) {
      yield;
      const path = ctx.world.path?.(mark.id);
      if (!path?.curve) continue;
      const count = Math.max(2, Math.ceil(path.length / NODE));
      const pts = path.curve.getSpacedPoints(count);
      let first = null;
      let prev = null;
      for (let i = 0; i < pts.length - (path.closed ? 1 : 0); i++) {
        yield;
        const sp = stand(pts[i]);
        if (!sp) { prev = null; continue; }
        const n = add(sp, lane);
        const e = prev && (yield* mend(prev, n));
        if (e) join(prev, n, e.cost, e.via);
        if (!first) first = n;
        prev = n;
      }
      if (path.closed && first && prev && prev !== first) { const e = yield* mend(prev, first); if (e) join(prev, first, e.cost, e.via); }
    }

    // short hops between lanes
    let hops = 0;
    for (const a of nodes) {
      if (++hops % 8 === 0) yield;
      const cx = Math.floor(a.p.x / LINK);
      const cz = Math.floor(a.p.z / LINK);
      const best = new Map(); // other lane -> nearest node with a clear way
      for (let x = cx - 1; x <= cx + 1; x++) {
        for (let z = cz - 1; z <= cz + 1; z++) {
          for (const b of hash.get(`${x},${z}`) || []) {
            if (b.lane === a.lane || b.i < a.i) continue;
            const d = flat(a.p, b.p);
            if (d > LINK || Math.abs(a.p.y - b.p.y) > 1 || (best.get(b.lane)?.d ?? Infinity) <= d) continue;
            best.set(b.lane, { b, d });
          }
        }
      }
      for (const { b, d } of best.values()) if (clearLine(a.p, b.p, NARROW)) join(a, b, d * 1.25);
    }

    // join whatever is still apart, going round things
    const group = () => {
      const label = new Int32Array(nodes.length).fill(-1);
      let n = 0;
      for (const root of nodes) {
        if (label[root.i] >= 0) continue;
        const stack = [root.i];
        label[root.i] = n;
        while (stack.length) {
          for (const e of nodes[stack.pop()].edges) {
            if (label[e.to] < 0) { label[e.to] = n; stack.push(e.to); }
          }
        }
        n++;
      }
      return { label, n };
    };
    const tried = []; // ways that were looked for and are not there: the next try is somewhere else
    for (let round = 0; round < 120; round++) {
      yield;
      const { label, n } = group();
      if (n < 2) break;
      let best = null;
      for (let i = 0; i < nodes.length; i += 2) {
        if (i % 64 === 0) yield;
        for (let j = 1; j < nodes.length; j += 2) {
          const a = nodes[i];
          const b = nodes[j];
          if (label[a.i] === label[b.i]) continue;
          const d = flat(a.p, b.p) + Math.abs(a.p.y - b.p.y) * 4;
          if ((!best || d < best.d) && !tried.some((t) => flat(t.a.p, a.p) < 5 && flat(t.b.p, b.p) < 5)) best = { a, b, d };
        }
      }
      if (!best) break;
      tried.push(best, { a: best.b, b: best.a });
      const via = yield* search(best.a.p, best.b.p, 30);
      if (via) join(best.a, best.b, lengthOf(via) * 1.1, via);
    }
    graph = { nodes };
  }

  let building = null;
  function buildGraph() {
    if (!building) building = buildSteps();
    while (!graph) building.next();
  }
  /** Build the lane graph a few milliseconds at a time (called once the park runs), so the first carry does not stall. */
  function warm() {
    if (graph) return;
    if (!building) building = buildSteps();
    const end = performance.now() + 3;
    while (!graph && performance.now() < end) building.next();
    if (!graph) setTimeout(warm, 24);
  }

  function lengthOf(pts) {
    let n = 0;
    for (let i = 1; i < pts.length; i++) n += pts[i - 1].distanceTo(pts[i]);
    return n;
  }

  /** Reach the lanes from p: the nearest nodes, first one that can be walked to (a straight line, then a search round things). */
  function* enter(at) {
    // a mark may stand inside the counter or the rail it belongs to: the way in starts from the nearest open floor
    let p = at;
    if (ctx.world.blocked(at, 0.3)) {
      p = at.clone();
      ctx.world.collide(p, 0.45);
      p.y = ground(p.x, p.z, at.y);
      if (ctx.world.blocked(p, 0.3)) { ctx.world.collide(p, 0.6); p.y = ground(p.x, p.z, at.y); }
    }
    const lead = (rest) => (p === at ? rest : [at.clone(), ...rest]);
    const order = graph.nodes
      .map((n) => [flat(n.p, p) + Math.abs(n.p.y - p.y) * 6, n])
      .filter((q) => q[0] < 70)
      .sort((a, b) => a[0] - b[0]);
    const pick = [];
    let last = -Infinity;
    for (const q of order) {
      if (q[0] - last < 2) continue; // neighbours on one lane tell nothing new
      last = q[0];
      pick.push(q[1]);
      if (pick.length >= 24) break;
    }
    for (const n of pick) if (clearLine(p, n.p, NARROW)) return { node: n, lead: lead([p.clone(), n.p.clone()]) };
    for (const [count, margin] of [[5, 14], [4, 34]]) {
      for (const n of pick.slice(0, count)) {
        const way = yield* search(p, n.p, margin);
        if (way) return { node: n, lead: lead(way) };
      }
    }
    // standing among chairs and counters: a finer grid, a short way, the narrowest body
    for (const n of pick.slice(0, 6)) {
      if (flat(n.p, p) > 14) break;
      const way = yield* gridPath(p, n.p, TIGHT, 6, 30000, 0.35);
      if (way) return { node: n, lead: lead(way) };
    }
    return null;
  }

  function* lanePath(from, to) {
    if (!building) building = buildSteps();
    while (!graph) { building.next(); yield; } // (wherever warm() has got to)
    if (!graph.nodes.length) return null;
    const a = yield* enter(from);
    const b = yield* enter(to);
    if (!a || !b) return null;
    const { nodes } = graph;
    const g = new Float32Array(nodes.length).fill(Infinity);
    const back = new Array(nodes.length);
    const done = new Uint8Array(nodes.length);
    const heap = new Heap();
    g[a.node.i] = 0;
    heap.push(0, a.node.i);
    while (heap.size) {
      const i = heap.pop();
      if (done[i]) continue;
      done[i] = 1;
      if (i === b.node.i) break;
      for (const e of nodes[i].edges) {
        const cost = g[i] + e.cost;
        if (cost >= g[e.to]) continue;
        g[e.to] = cost;
        back[e.to] = { from: i, via: e.via };
        heap.push(cost + flat(nodes[e.to].p, b.node.p), e.to);
      }
    }
    if (!done[b.node.i]) return null;
    const mid = [];
    for (let i = b.node.i; i !== a.node.i; i = back[i].from) {
      const { via } = back[i];
      if (via) for (let k = via.length - 1; k > 0; k--) mid.push(via[k].clone());
      else mid.push(nodes[i].p.clone());
    }
    mid.reverse();
    return [...a.lead, ...mid, ...[...b.lead].reverse()];
  }

  // ------------------------------------------------------------ tidy and measure

  function shortcut(pts, reach) {
    const out = [pts[0]];
    let i = 0;
    while (i < pts.length - 1) {
      let j = i + 1;
      let walked = pts[i].distanceTo(pts[j]);
      for (let k = i + 2; k < pts.length; k++) {
        walked += pts[k - 1].distanceTo(pts[k]);
        if (walked > reach) break;
        if (Math.abs(pts[k].y - pts[i].y) < 0.15 && clearLine(pts[i], pts[k], WIDE)) j = k;
      }
      out.push(pts[j]);
      i = j;
    }
    return out;
  }

  function resample(pts, step = 0.5) {
    const out = [pts[0].clone()];
    for (let i = 1; i < pts.length; i++) {
      const n = Math.max(1, Math.ceil(pts[i - 1].distanceTo(pts[i]) / step));
      for (let k = 1; k <= n; k++) {
        const p = pts[i - 1].clone().lerp(pts[i], k / n);
        p.y = level(p.x, p.z, out[out.length - 1].y, 0.6) ?? p.y;
        out.push(p);
      }
    }
    return out;
  }

  function smooth(pts) {
    const mid = new THREE.Vector3();
    for (let pass = 0; pass < 6; pass++) {
      for (let i = 1; i < pts.length - 1; i++) {
        mid.copy(pts[i - 1]).add(pts[i + 1]).multiplyScalar(0.25).addScaledVector(pts[i], 0.5);
        const y = level(mid.x, mid.z, pts[i].y, 0.4);
        if (y === null || !free(mid.x, y, mid.z, NARROW) || !firm(mid.x, y, mid.z)) continue;
        // (and no corner is cut across the edge of a terrace)
        if ([pts[i - 1], pts[i + 1]].every((q) => level((mid.x + q.x) / 2, (mid.z + q.z) / 2, y, 0.4) !== null)) pts[i].set(mid.x, y, mid.z);
      }
    }
    return pts;
  }

  /** Nobody is carried into a post: whatever point still touches a collider is pressed out of it. */
  function settle(pts) {
    for (const p of pts) {
      if (!ctx.world.blocked(p, 0.4)) continue;
      _s.copy(p);
      ctx.world.collide(_s, 0.42);
      const y = level(_s.x, _s.z, p.y, 0.5);
      if (y !== null) p.set(_s.x, y, _s.z);
    }
    return pts;
  }

  function measure(pts) {
    const at = [0];
    for (let i = 1; i < pts.length; i++) at.push(at[i - 1] + flat(pts[i - 1], pts[i]));
    const length = at[at.length - 1];
    let hint = 0;
    return {
      points: pts,
      length,
      /** Point at distance s along the walk; before the start it carries on backwards. */
      at(s, out, dir) {
        if (hint > pts.length - 2 || at[hint] > s) hint = 0;
        while (hint < pts.length - 2 && at[hint + 1] < s) hint++;
        const a = pts[hint];
        const b = pts[hint + 1] || a;
        const span = (at[hint + 1] ?? at[hint]) - at[hint] || 1;
        const k = Math.min(1, (s - at[hint]) / span);
        out.lerpVectors(a, b, k);
        if (dir) {
          dir.set(b.x - a.x, 0, b.z - a.z);
          if (dir.lengthSq() < 1e-8) dir.set(0, 0, 1);
          dir.normalize();
        }
        return out;
      },
    };
  }

  function* finding(from, to) {
    let pts = ctx.nav?.points(from, to) || null;
      if (!pts && flat(from, to) < 26 && Math.abs(from.y - to.y) < 1) pts = yield* search(from, to, 16);
    if (!pts) pts = yield* lanePath(from, to);
    if (!pts) pts = yield* search(from, to, 60, 12000);
    const direct = !pts;
    if (direct) {
      console.warn('[route] no walking route, going straight');
      pts = [from.clone(), to.clone()];
    }
    yield;
    const path = measure(settle(smooth(resample(shortcut(pts, 9)))));
    path.direct = direct;
    return path;
  }

  return {
    free,
    ground,
    clearLine,
    /** A walk from `from` to `to` ({points, length, at}). Straight if nothing better can be found. All at once: for
     *  anything that happens in the open use way(). */
    find(from, to) { const steps = finding(from, to); let r; do r = steps.next(); while (!r.done); return r.value; },
    /** The same, some milliseconds a frame: a promise of it. */
    async way(from, to) {
      const steps = finding(from, to);
      for (;;) {
        const end = performance.now() + 4;
        while (performance.now() < end) { const r = steps.next(); if (r.done) return r.value; }
        await new Promise((r) => setTimeout(r, 8));
      }
    },
    /** Read the water now, while its triangles are in memory (a phone lets go of some of them later). */
    readWater,
    warm,
    /** Debugging (the park's console): the lane graph and the way into it from a point. */
    debug: () => { buildGraph(); return { graph, clearLine, free }; },
    reset() { water = null; graph = null; building = null; },
  };
}
