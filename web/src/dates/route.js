// Walking routes for two. Everything comes from the loaded park: PATH marks (lanes, with their
// heights), the colliders behind world.collide / world.blocked, and the water meshes. Nothing
// here knows where anything is, so it follows the park when the park moves.
import * as THREE from 'three';

const CELL = 0.8;      // grid step of the local search
const NODE = 2;        // spacing of lane graph nodes
const LINK = 12;       // lanes closer than this are joined directly when the way is clear
const WIDE = 0.8;      // half width two people hand in hand would like
const NARROW = 0.45;   // and what they accept in a tight spot

const _p = new THREE.Vector3();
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

  /** Ground height near a point, given the height we expect there. */
  function ground(x, z, hint) {
    const y = ctx.world.heightAt?.(x, z, hint);
    return Number.isFinite(y) && Math.abs(y - hint) < 1.6 ? y : hint;
  }

  function clearLine(a, b, r) {
    const n = Math.max(1, Math.ceil(flat(a, b) / 0.4));
    for (let i = 1; i < n; i++) {
      const k = i / n;
      if (!free(a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k, a.z + (b.z - a.z) * k, r)) return false;
    }
    return true;
  }

  // ------------------------------------------------------------ local grid search

  function gridPath(from, to, r, margin = 24, limit = 60000) {
    const x0 = Math.min(from.x, to.x) - margin;
    const z0 = Math.min(from.z, to.z) - margin;
    const w = Math.ceil((Math.abs(from.x - to.x) + 2 * margin) / CELL) + 1;
    const h = Math.ceil((Math.abs(from.z - to.z) + 2 * margin) / CELL) + 1;
    const total = w * h;
    const g = new Float32Array(total).fill(Infinity);
    const parent = new Int32Array(total).fill(-1);
    const state = new Uint8Array(total); // 0 unknown, 1 free, 2 solid
    const closed = new Uint8Array(total);
    const dx = to.x - from.x;
    const dz = to.z - from.z;
    const len2 = dx * dx + dz * dz || 1;
    const heightOf = (x, z) => {
      const k = Math.max(0, Math.min(1, ((x - from.x) * dx + (z - from.z) * dz) / len2));
      return ground(x, z, from.y + (to.y - from.y) * k);
    };
    const open = (i) => {
      if (!state[i]) {
        const x = x0 + (i % w) * CELL;
        const z = z0 + Math.floor(i / w) * CELL;
        // the two ends may sit against a counter or a boarding rail
        const near = Math.min(Math.hypot(x - from.x, z - from.z), Math.hypot(x - to.x, z - to.z)) < 1.6;
        state[i] = free(x, heightOf(x, z), z, near ? 0.25 : r) ? 1 : 2;
      }
      return state[i] === 1;
    };
    const index = (p) => Math.round((p.z - z0) / CELL) * w + Math.round((p.x - x0) / CELL);
    const start = index(from);
    const goal = index(to);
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
      seen++;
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
          if (closed[j] || (j !== goal && !open(j))) continue;
          if (ox && oz && (!open(cz * w + x) || !open(z * w + cx))) continue;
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
      out.push(new THREE.Vector3(x, heightOf(x, z), z));
    }
    out.reverse();
    return [from.clone(), ...out, to.clone()];
  }

  const search = (from, to, margin) => gridPath(from, to, WIDE, margin) || gridPath(from, to, NARROW, margin);

  // ------------------------------------------------------------ lane graph

  function buildGraph() {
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
    marks.forEach((mark, lane) => {
      const path = ctx.world.path?.(mark.id);
      if (!path?.curve) return;
      const count = Math.max(2, Math.ceil(path.length / NODE));
      const pts = path.curve.getSpacedPoints(count);
      let first = null;
      let prev = null;
      for (let i = 0; i < pts.length - (path.closed ? 1 : 0); i++) {
        const n = add(pts[i], lane);
        if (prev) join(prev, n, flat(prev.p, n.p));
        else first = n;
        prev = n;
      }
      if (path.closed && first && prev !== first) join(prev, first, flat(prev.p, first.p));
    });

    // short hops between lanes
    for (const a of nodes) {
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
    graph = { nodes };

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
    const tried = new Set();
    for (let round = 0; round < 40; round++) {
      const { label, n } = group();
      if (n < 2) break;
      let best = null;
      for (let i = 0; i < nodes.length; i += 2) {
        for (let j = 1; j < nodes.length; j += 2) {
          const a = nodes[i];
          const b = nodes[j];
          if (label[a.i] === label[b.i] || tried.has(`${a.i}:${b.i}`)) continue;
          const d = flat(a.p, b.p) + Math.abs(a.p.y - b.p.y) * 4;
          if (!best || d < best.d) best = { a, b, d };
        }
      }
      if (!best) break;
      tried.add(`${best.a.i}:${best.b.i}`);
      const via = search(best.a.p, best.b.p, 30);
      if (via) join(best.a, best.b, lengthOf(via) * 1.1, via);
    }
  }

  function lengthOf(pts) {
    let n = 0;
    for (let i = 1; i < pts.length; i++) n += pts[i - 1].distanceTo(pts[i]);
    return n;
  }

  /** Reach the lanes from p: the nearest few nodes, first one that can be walked to. */
  function enter(p) {
    const order = graph.nodes
      .map((n) => [flat(n.p, p) + Math.abs(n.p.y - p.y) * 6, n])
      .sort((a, b) => a[0] - b[0]);
    let tries = 0;
    let last = -Infinity;
    for (const [d, n] of order) {
      if (d - last < 2) continue;
      last = d;
      if (clearLine(p, n.p, NARROW)) return { node: n, lead: [p.clone(), n.p.clone()] };
      const lead = search(p, n.p, 14);
      if (lead) return { node: n, lead };
      if (++tries > 6) break;
    }
    return null;
  }

  function lanePath(from, to) {
    if (!graph) buildGraph();
    if (!graph.nodes.length) return null;
    const a = enter(from);
    const b = enter(to);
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
      for (let k = 1; k <= n; k++) out.push(pts[i - 1].clone().lerp(pts[i], k / n));
    }
    return out;
  }

  function smooth(pts) {
    const mid = new THREE.Vector3();
    for (let pass = 0; pass < 6; pass++) {
      for (let i = 1; i < pts.length - 1; i++) {
        mid.copy(pts[i - 1]).add(pts[i + 1]).multiplyScalar(0.25).addScaledVector(pts[i], 0.5);
        if (free(mid.x, mid.y, mid.z, NARROW)) pts[i].copy(mid);
      }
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

  return {
    free,
    ground,
    clearLine,
    /** A walk from `from` to `to` ({points, length, at}). Straight if nothing better can be found. */
    find(from, to) {
      let pts = null;
      if (flat(from, to) < 26 && Math.abs(from.y - to.y) < 1) pts = search(from, to, 16);
      if (!pts) pts = lanePath(from, to);
      if (!pts) pts = search(from, to, 60);
      let direct = false;
      if (!pts) {
        console.warn('[dates] no walking route, going straight');
        pts = [from.clone(), to.clone()];
        direct = true;
      }
      const path = measure(smooth(resample(shortcut(pts, 9))));
      path.direct = direct;
      return path;
    },
    /** Forget cached geometry (after the park is reloaded). */
    reset() { water = null; graph = null; },
  };
}
