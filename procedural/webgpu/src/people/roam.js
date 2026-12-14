// A walking graph for someone who roams the whole park by herself. Everything comes from the loaded world:
// PATH marks named lane_* (the guests' loops, with their heights), joined wherever world.walk() really gets a
// walker from one to the other (so stairs, ramps, kerbs, water and colliders are all honoured), RIDE marks
// to keep clear of, and the marks worth stopping at. Nothing here knows where anything is.
//
// The joins are tested a few at a time (step(ms)) so building the graph never costs a visible frame.
import * as THREE from 'three';

const SPACING = 2.5;   // metres between nodes along a lane
const LINK = 11;       // lanes closer than this are joined when the way is walkable
const RADIUS = 0.45;   // her collision radius
const STRIDE = 0.35;   // step of the walk test
const RIDE_CLEAR = 7;  // nodes this close to a ride's boarding point are passed through, never stopped at
const INTEREST = ['PHOTO', 'STALL', 'SHOP', 'SHOW', 'GAME', 'STAMP'];

class Heap {
  constructor() { this.k = []; this.v = []; }
  get size() { return this.k.length; }
  push(key, value) {
    const { k, v } = this;
    let i = k.length;
    k.push(key); v.push(value);
    while (i > 0) {
      const up = (i - 1) >> 1;
      if (k[up] <= key) break;
      k[i] = k[up]; v[i] = v[up]; i = up;
    }
    k[i] = key; v[i] = value;
  }
  pop() {
    const { k, v } = this;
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
        k[i] = k[c]; v[i] = v[c]; i = c;
      }
      k[i] = lk; v[i] = lv;
    }
    return out;
  }
}

export function createRoam(ctx) {
  if (ctx.nav) return ctx.nav.roam();
  const world = ctx.world;
  const nodes = [];
  const jobs = [];
  const probe = new THREE.Vector3();
  const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
  const groundAt = (x, z, y) => (world.ground ? world.ground(x, z, y) : y);
  const wet = (p) => !!world.inWater?.(p.x, p.z, p.y);

  /** Can a walker get from a to b in a more or less straight line? */
  function canWalk(a, b) {
    probe.copy(a);
    const n = Math.ceil(flat(a, b) / STRIDE) * 2 + 8; // room to slide round a post
    for (let i = 0; i < n; i++) {
      const dx = b.x - probe.x;
      const dz = b.z - probe.z;
      const d = Math.hypot(dx, dz);
      if (d < 0.3) return Math.abs(probe.y - b.y) < 0.8;
      const s = Math.min(STRIDE, d);
      if (world.walk) {
        if (!world.walk(probe, (dx / d) * s, (dz / d) * s, RADIUS)) return false;
      } else {
        probe.x += (dx / d) * s;
        probe.z += (dz / d) * s;
        const bx = probe.x, bz = probe.z;
        world.collide?.(probe, RADIUS);
        if (Math.hypot(probe.x - bx, probe.z - bz) > s * 0.8) return false;
      }
    }
    return false;
  }

  // ------------------------------------------------------------ nodes
  const rides = [
    ...(world.marks?.('RIDE') || []).map((m) => m.pos),
    ...(world.marks?.('DYN') || []).filter((m) => /carousel|swing|coaster|boat|ferris|gondola|car\b/i.test(m.id)).map((m) => m.pos),
  ];
  const sights = INTEREST.flatMap((kind) => world.marks?.(kind) || []);
  const lanes = (world.marks?.('PATH') || []).filter((m) => /^(lane|walk|route)/.test(m.id));
  lanes.forEach((mark, lane) => {
    const path = world.path?.(mark.id);
    if (!path?.curve) return;
    const count = Math.max(3, Math.round(path.length / SPACING));
    const pts = path.curve.getSpacedPoints(count);
    if (path.closed) pts.pop();
    let prev = null;
    let first = null;
    for (const pt of pts) {
      const p = new THREE.Vector3(pt.x, groundAt(pt.x, pt.z, pt.y + 0.2), pt.z);
      // lanes brush past lamp posts and planters (guests are thinner than she is): stand clear of them
      world.collide?.(p, RADIUS + 0.12);
      p.y = groundAt(p.x, p.z, p.y + 0.2);
      if (Math.abs(p.y - pt.y) > 1.2 || Math.hypot(p.x - pt.x, p.z - pt.z) > 1.6 || world.blocked?.(p, RADIUS) || wet(p)) { prev = null; continue; }
      const node = { i: nodes.length, p, lane, zone: world.zoneAt?.(p) || 'hub', edges: [], ride: false, sight: null, tried: 0, main: true };
      for (const r of rides) if (flat(r, p) < RIDE_CLEAR && Math.abs(r.y - p.y) < 6) node.ride = true;
      let best = 9;
      for (const s of sights) {
        const d = flat(s.pos, p);
        if (d < best && d > 1.5 && Math.abs(s.pos.y - p.y) < 2.5) { best = d; node.sight = s.pos; }
      }
      nodes.push(node);
      if (prev) jobs.push([prev, node]);
      else if (!first) first = node;
      first = first || node;
      prev = node;
    }
    if (path.closed && prev && first && prev !== first) jobs.push([prev, first]);
  });

  // short hops between lanes
  {
    const hash = new Map();
    const key = (x, z) => `${Math.floor(x / LINK)},${Math.floor(z / LINK)}`;
    for (const n of nodes) {
      const k = key(n.p.x, n.p.z);
      if (!hash.has(k)) hash.set(k, []);
      hash.get(k).push(n);
    }
    for (const a of nodes) {
      const cx = Math.floor(a.p.x / LINK);
      const cz = Math.floor(a.p.z / LINK);
      const best = new Map();
      for (let x = cx - 1; x <= cx + 1; x++) {
        for (let z = cz - 1; z <= cz + 1; z++) {
          for (const b of hash.get(`${x},${z}`) || []) {
            if (b.lane === a.lane || b.i < a.i) continue;
            const d = flat(a.p, b.p);
            if (d > LINK || Math.abs(a.p.y - b.p.y) > 3 || (best.get(b.lane)?.d ?? Infinity) <= d) continue;
            best.set(b.lane, { b, d });
          }
        }
      }
      for (const { b } of best.values()) jobs.push([a, b]);
    }
  }
  jobs.reverse(); // lanes first, then the hops
  const total = jobs.length;

  function link(a, b) {
    const cost = a.p.distanceTo(b.p) * (a.ride || b.ride ? 2.5 : 1) * (a.lane === b.lane ? 1 : 1.2);
    if (canWalk(a.p, b.p)) a.edges.push({ to: b.i, cost });
    if (canWalk(b.p, a.p)) b.edges.push({ to: a.i, cost });
  }

  /** Once every join is tested: which nodes belong to the connected park (stray scraps of lane do not). */
  function settle() {
    const label = new Int32Array(nodes.length).fill(-1);
    const rev = nodes.map(() => []);
    for (const n of nodes) for (const e of n.edges) rev[e.to].push(n.i);
    const sizes = [];
    for (const root of nodes) {
      if (label[root.i] >= 0) continue;
      const id = sizes.length;
      const stack = [root.i];
      label[root.i] = id;
      let size = 0;
      while (stack.length) {
        const i = stack.pop();
        size++;
        for (const e of nodes[i].edges) if (label[e.to] < 0) { label[e.to] = id; stack.push(e.to); }
        for (const j of rev[i]) if (label[j] < 0) { label[j] = id; stack.push(j); }
      }
      sizes.push(size);
    }
    const big = sizes.indexOf(Math.max(...sizes));
    for (const n of nodes) n.main = label[n.i] === big;
    return { label, sizes };
  }
  let settled = null;

  // ------------------------------------------------------------ routes
  /** `land`: keep inside that land where there is a way. */
  function route(from, to, land = null) {
    if (!from || !to) return null;
    if (from === to) return [from];
    const g = new Float32Array(nodes.length).fill(Infinity);
    const back = new Int32Array(nodes.length).fill(-1);
    const done = new Uint8Array(nodes.length);
    const heap = new Heap();
    g[from.i] = 0;
    heap.push(0, from.i);
    while (heap.size) {
      const i = heap.pop();
      if (done[i]) continue;
      done[i] = 1;
      if (i === to.i) break;
      for (const e of nodes[i].edges) {
        const cost = g[i] + e.cost * (land && nodes[e.to].zone !== land ? 8 : 1);
        if (cost >= g[e.to]) continue;
        g[e.to] = cost;
        back[e.to] = i;
        heap.push(cost + nodes[e.to].p.distanceTo(to.p), e.to);
      }
    }
    if (!done[to.i]) return null;
    const out = [];
    for (let i = to.i; i >= 0; i = back[i]) out.push(nodes[i]);
    return out.reverse();
  }

  function nearest(pos, { maxDy = 1.6, walkable = false, max = 40, main = false, tries = 8 } = {}) {
    const order = [];
    for (const n of nodes) {
      if (main && !n.main) continue;
      const dy = Math.abs(n.p.y - pos.y);
      if (dy > maxDy) continue;
      const d = flat(n.p, pos);
      if (d < max) order.push([d + dy * 3, n]);
    }
    order.sort((a, b) => a[0] - b[0]);
    if (!walkable) return order[0]?.[1] || null;
    for (let i = 0; i < Math.min(tries, order.length); i++) if (canWalk(pos, order[i][1].p)) return order[i][1];
    return null;
  }

  const streets = {};
  /** The connected nodes at street level in a land (no roofs, decks or platforms). */
  function street(land) {
    if (!streets[land]) {
      const all = nodes.filter((n) => n.main && n.zone === land && n.edges.length);
      const ys = all.map((n) => n.p.y).sort((a, b) => a - b);
      const y = ys[ys.length >> 1];
      const list = all.filter((n) => Math.abs(n.p.y - y) < 2.5);
      if (!settled) return list;
      streets[land] = list;
    }
    return streets[land];
  }

  /** The connected nodes of a beat, on the level of the one in the middle of it, nearest the middle first. */
  function around(beat) {
    if (beat.nodes) return beat.nodes;
    const d = (n) => Math.hypot(n.p.x - beat.x, n.p.z - beat.z);
    const all = nodes.filter((n) => n.main && n.edges.length && !n.ride && d(n) < beat.r).sort((a, b) => d(a) - d(b));
    const list = all.filter((n) => Math.abs(n.p.y - all[0].p.y) < 3);
    if (settled) beat.nodes = list;
    return list;
  }

  /** Somewhere to go next: another land for preference, never beside a ride, with something to look at. `land`: only there, on the street. `beat`: { x, z, r }, only round that point. */
  function pick(from, recent = [], land = null, beat = null) {
    const here = from?.zone;
    const least = beat ? 8 : land ? 14 : 25;
    const pool = (beat ? around(beat) : land ? street(land) : nodes).filter((n) => n.main && !n.ride && n.edges.length && n !== from && (!from || flat(n.p, from.p) > least));
    if (!pool.length) return null;
    const score = (n) => (n.zone !== here ? 2 : 0) + (recent.includes(n.zone) ? 0 : 2) + (n.sight ? 1.5 : 0) + Math.random() * 3 - n.tried * 2;
    let best = null;
    let bs = -Infinity;
    for (let k = 0; k < 14; k++) {
      const n = pool[Math.floor(Math.random() * pool.length)];
      const s = score(n);
      if (s > bs) { bs = s; best = n; }
    }
    return best;
  }

  return {
    nodes, canWalk, route, nearest, pick, street, around,
    get ready() { return jobs.length === 0; },
    get progress() { return total ? 1 - jobs.length / total : 1; },
    /** Test joins for up to `ms` milliseconds. Returns true when the graph is finished. */
    step(ms = 1.5) {
      const end = performance.now() + ms;
      while (jobs.length && performance.now() < end) {
        const [a, b] = jobs.pop();
        link(a, b);
      }
      if (!jobs.length && !settled) settled = settle();
      return jobs.length === 0;
    },
    /** Debugging: how the graph hangs together. */
    report() {
      const { sizes } = settled || settle();
      const zones = {};
      for (const n of nodes) if (n.main) zones[n.zone] = (zones[n.zone] || 0) + 1;
      return { nodes: nodes.length, edges: nodes.reduce((t, n) => t + n.edges.length, 0), islands: sizes.length, main: Math.max(...sizes), zones };
    },
  };
}
