// The crowd: instanced faceless adults who stroll the lanes, chat, queue and watch.
// Hand-rigged and driven by Mixamo clips: one draw call per figure type, plus props and contact shadows.
import * as THREE from 'three';
import {
  attribute, instancedBufferAttribute, textureLoad,
  positionLocal, normalLocal, transformNormalToView,
  ivec2, float, int, mix, cross, normalize,
} from 'three/tsl';
import { loadFigures, GUEST_CLOTH } from '../people/figures.js';
import { dressCloth } from '../people/cloth.js';
import { createShade } from '../people/shade.js';
import { crowd as castCrowd } from '../people/cast.js';
import { CAST, MASCOT_IDS } from '../people/data.js';
import { SHOW_TIMES } from '../core/clock.js';
import { damp, dampAngle, pick, rand } from '../people/util.js';

const WALKERS = 291;
const DRAW_DISTANCE = 125; // metres from the camera (height counts: from far above nobody is drawn)
const DRAW_OTHER = 50; // ... in a land that is not near (world.vis.zoneVisible): the few a gate can frame
const BLEND = 0.35; // seconds of cross-fade between clips

let ctx = null;
let types = null;
let clips = null;
let fps = 30;
let meshes = []; // per type: { mesh, anim }
let cups = null;
let phones = null;
let shade = null;
const guests = [];
const lanes = [];
let activeShow = null;
let settles = 3, settleFrame = 0;
let riding = false;

const frustum = new THREE.Frustum();
const sphere = new THREE.Sphere(new THREE.Vector3(), 1.4);
const projection = new THREE.Matrix4();
const rootM = new THREE.Matrix4();
const partM = new THREE.Matrix4();
const handQ = new THREE.Quaternion();
const handV = new THREE.Vector3();
const q = new THREE.Quaternion();
const posV = new THREE.Vector3();
const scaleV = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);
const SHADOW = (d2) => Math.max(0, Math.min(1, (60 - Math.sqrt(d2)) / 15)); // the long part of a shadow is gone at 60 m
const probe = new THREE.Vector3();

// ---------------------------------------------------------------- lanes

function addLane(points, closed) {
  if (points.length < 2) return;
  const pts = points.map((p) => (p.isVector3 ? p.clone() : new THREE.Vector3(p[0], p[1], p[2])));
  const curve = new THREE.CatmullRomCurve3(pts, closed, 'centripetal');
  const length = curve.getLength();
  if (!(length > 4)) return;
  const n = Math.max(4, Math.ceil(length));
  const samples = curve.getSpacedPoints(n);
  lanes.push({ samples, step: length / n, length, closed });
}

function circle(cx, cz, r, n = 24) {
  return Array.from({ length: n }, (_, i) => {
    const a = (i / n) * Math.PI * 2;
    return [cx + Math.cos(a) * r, 0, cz + Math.sin(a) * r];
  });
}

function buildLanes() {
  const marks = (ctx.world.marks?.('PATH') || []).filter((m) => String(m.id).startsWith('lane_'));
  for (const mark of marks) {
    const path = ctx.world.path?.(mark.id);
    if (path?.curve) {
      const n = Math.max(4, Math.ceil(path.length));
      lanes.push({ samples: path.curve.getSpacedPoints(n), step: path.length / n, length: path.length, closed: path.closed });
    } else if (mark.props?.points) {
      addLane(mark.props.points, mark.props.closed);
    }
  }
  // the heart of the park is always busy, with or without hub lanes
  if (!marks.some((m) => String(m.id).startsWith('lane_hub')) && !ctx.world.hasGround) {
    addLane(circle(0, 0, 61.5, 40), true);
    addLane(circle(0, 0, 58, 40), true);
    addLane(circle(0, 0, 15.5), true);
    addLane([[-3, 0, 26], [-3, 0, 88], [3, 0, 88], [3, 0, 26]], true);
    addLane(circle(0, 115, 13), true);
  }
}

/** While the parade runs: the sideways shift that takes a walker at s on this lane off the route, or 0. */
function paradeKerb(lane, s) {
  if (lane.kerb === undefined) {
    // once per lane: for each sample, how far to step aside (signed along the lane's left) to clear the floats
    const route = ctx.world.path?.('parade');
    lane.kerb = null;
    if (route) {
      const pts = route.curve.getSpacedPoints(Math.ceil(route.length / 1.5));
      const clear = (route.props?.lateral ?? 3.05) + 1.5;
      const kerb = new Float32Array(lane.samples.length);
      let any = false;
      lane.samples.forEach((p, i) => {
        let best = null, d2 = clear * clear;
        for (const q of pts) {
          const e = (q.x - p.x) ** 2 + (q.z - p.z) ** 2;
          if (e < d2 && Math.abs(q.y - p.y) < 2) { d2 = e; best = q; }
        }
        if (!best) return;
        const a = lane.samples[Math.max(0, i - 1)], b = lane.samples[Math.min(lane.samples.length - 1, i + 1)];
        const tl = Math.hypot(b.x - a.x, b.z - a.z) || 1;
        const tx = (b.x - a.x) / tl, tz = (b.z - a.z) / tl;
        // which side of the route is this lane point on, measured along the lane's own left (-tz, tx)
        const off = (p.x - best.x) * -tz + (p.z - best.z) * tx;
        kerb[i] = (off >= 0 ? 1 : -1) * (clear - Math.abs(off));
        any = true;
      });
      if (any) lane.kerb = kerb;
    }
  }
  if (!lane.kerb) return 0;
  return lane.kerb[Math.min(lane.kerb.length - 1, Math.max(0, Math.round(s / lane.step)))];
}

function sampleLane(lane, s, out) {
  const f = s / lane.step;
  const i = Math.min(lane.samples.length - 2, Math.max(0, Math.floor(f)));
  const a = lane.samples[i];
  const b = lane.samples[i + 1];
  const k = Math.min(1, Math.max(0, f - i));
  const dx = b.x - a.x;
  const dz = b.z - a.z;
  const len = Math.hypot(dx, dz) || 1;
  out.x = a.x + dx * k;
  out.y = a.y + (b.y - a.y) * k;
  out.z = a.z + dz * k;
  out.tx = dx / len;
  out.tz = dz / len;
}

const lanePoint = { x: 0, y: 0, z: 0, tx: 0, tz: 1 };

// ---------------------------------------------------------------- population

const TINTS = ['#ffffff', '#d9cce8', '#f0d4d0', '#c9d8e6', '#e8dcc0', '#cfe0d4', '#b8a8c8', '#f2c8e0'];

function make(extra) {
  const g = {
    type: Math.floor(Math.random() * types.length),
    scale: rand(0.94, 1.05),
    tint: new THREE.Color(pick(TINTS)),
    x: 0, y: 0, z: 0, yaw: rand(-Math.PI, Math.PI),
    ox: 0, oz: 0, cheer: 0, seed: rand(0, 100), slowTo: Infinity,
    clip: 'idle', t: rand(0, 6), prev: null, prevT: 0, fade: 0, hold: rand(0, 4), once: false, pause: 0,
    kind: 'stand', role: 'chat', face: null, show: null,
    ...extra,
  };
  guests.push(g);
  if (g.kind !== 'sit') ctx.nav?.body(g);
  return g;
}

function placeWalkers() {
  if (!lanes.length) return;
  const total = lanes.reduce((n, l) => n + l.length, 0);
  let made = 0;
  for (const lane of lanes) {
    const quota = Math.floor((WALKERS * lane.length) / total + Math.random());
    let here = 0;
    while (here < quota) {
      const size = Math.min(quota - here, pick([1, 1, 2, 2, 2, 3, 4]));
      const s = rand(0, lane.length);
      const dir = Math.random() < 0.5 ? 1 : -1;
      const speed = rand(0.7, 1.35), party = {};
      const side = rand(-0.8, 0.8);
      for (let i = 0; i < size; i++) {
        make({
          kind: 'walk', role: 'walk', lane, dir, speed, party,
          s: (s + (i > 1 ? -1.1 : rand(-0.2, 0.2)) + lane.length) % lane.length,
          lateral: side + ((i % 2) - (size > 1 ? 0.5 : 0)) * 0.75,
        });
      }
      here += size;
      made += size;
    }
  }
  return made;
}

/** True when a standing or seated guest is already on this spot (walkers move on, so they do not count). */
function crowded(x, z, y) {
  for (const o of guests) {
    if (o.kind === 'walk' || Math.abs(o.y - y) > 1) continue;
    if ((o.x - x) ** 2 + (o.z - z) ** 2 < 0.5 * 0.5) return true;
  }
  return false;
}

/** A standing guest, nudged out of colliders; dropped if the spot is solid. Never on top of another guest. */
function stander(x, z, extra, y) {
  // y = the level they should stand on (a mark's height); without it, the topmost ground there
  const level = (px, pz) => (ctx.world.ground ? ctx.world.ground(px, pz, y ?? 1e6) : y ?? 0);
  // the spot asked for, then a ring of nearby ones when it is taken (a counter's edge, a pinched alley)
  for (let k = 0; k < 9; k++) {
    const a = k * 2.4, r = k ? 0.55 + 0.1 * k : 0;
    probe.set(x + Math.sin(a) * r, 0, z + Math.cos(a) * r);
    probe.y = level(probe.x, probe.z);
    ctx.world.collide?.(probe, 0.35);
    if (Math.hypot(probe.x - x, probe.z - z) > 1.5 + r) continue;
    if (Number.isNaN(ctx.world.floorAt(probe.x, probe.z, (y ?? 1e6) + 0.3))) continue; // no street there
    const gy = level(probe.x, probe.z);
    if (y !== undefined && Math.abs(gy - y) > (k ? 0.25 : 0.8)) continue; // off the edge of that level (no stepping onto a stage to find room)
    if (ctx.world.inWater?.(probe.x, probe.z, gy)) continue;
    if (crowded(probe.x, probe.z, gy)) continue;
    return make({ x: probe.x, y: gy, z: probe.z, ...extra });
  }
  return null;
}

const yawToward = (x, z, target) => Math.atan2(target.x - x, target.z - z);

function mascotSpot(id) {
  const mark = ctx.world.mark?.('MASCOT', id);
  if (mark) return { pos: mark.pos, yaw: mark.yaw };
  const [bx, by, yaw] = CAST[id].spot;
  return { pos: new THREE.Vector3(bx, 0, -by), yaw };
}

function placeChats() {
  // knots of people beside the lanes, wherever the park's layout puts them: one per ~80 m of lane
  const centres = [];
  for (const lane of lanes) {
    const n = Math.floor(lane.length / 90 + Math.random());
    for (let i = 0; i < n; i++) {
      sampleLane(lane, rand(0, lane.length), lanePoint);
      const side = (Math.random() < 0.5 ? -1 : 1) * rand(2.3, 3.4);
      centres.push([lanePoint.x - lanePoint.tz * side, lanePoint.z + lanePoint.tx * side, lanePoint.y]);
    }
  }
  for (const [cx, cz, cy] of centres) knot(cx, cz, cy, pick([2, 3, 3, 4]));
}

/** A few people standing together, talking. */
function knot(cx, cz, cy, size) {
  const turn = rand(0, 6.28);
  const centre = new THREE.Vector3(cx, cy, cz);
  for (let i = 0; i < size; i++) {
    const a = turn + (i / size) * Math.PI * 2 + rand(-0.2, 0.2);
    const x = cx + Math.sin(a) * 0.68;
    const z = cz + Math.cos(a) * 0.68;
    stander(x, z, { role: 'chat', face: centre, yaw: yawToward(x, z, centre) }, cy);
  }
}

function placeQueues() {
  // eight stalls with a line, taken round the lands in turn so that no land is left without one
  const byLand = new Map();
  for (const m of [...(ctx.world.marks?.('STALL') || [])].sort(() => Math.random() - 0.5)) {
    const land = ctx.world.zoneAt?.(m.pos);
    if (!byLand.has(land)) byLand.set(land, []);
    byLand.get(land).push(m);
  }
  const stalls = [];
  for (let round = 0; stalls.length < 8 && round < 8; round++) {
    for (const list of byLand.values()) if (list[round] && stalls.length < 8) stalls.push(list[round]);
  }
  const rides = ctx.world.marks?.('RIDE') || [];
  for (const mark of [...stalls, ...rides]) {
    const fx = Math.sin(mark.yaw);
    const fz = Math.cos(mark.yaw);
    const size = mark.kind === 'RIDE' ? 5 : Math.floor(rand(2, 4.9));
    // the line stands to one side so the player's own spot stays free
    for (let i = 0; i < size; i++) {
      const back = 0.5 + i * 0.78;
      const x = mark.pos.x + fx * back + fz * 1.5;
      const z = mark.pos.z + fz * back - fx * 1.5;
      stander(x, z, { role: 'queue', front: i === 0 && mark.kind === 'STALL', yaw: mark.yaw + Math.PI + rand(-0.25, 0.25) }, mark.pos.y);
    }
  }
}

function placeWatchers() {
  for (const id of MASCOT_IDS) {
    const { pos, yaw } = mascotSpot(id);
    // where each of them starts the night (people/minds.js): two knots of people either side, the front open
    for (const k of [-1, 1]) { const a = yaw + k * rand(0.7, 1.3), r = rand(4.6, 6.4); knot(pos.x + Math.sin(a) * r, pos.z + Math.cos(a) * r, pos.y, k < 0 ? 3 : 2); }
  }
}

function placeAudiences() {
  for (const mark of ctx.world.marks?.('SHOW') || []) {
    if (!(mark.id in SHOW_TIMES)) { // nothing to watch: people stand about there in threes
      if (mark.id !== 'fireworks' && mark.id !== 'parade') for (const k of [-1, 1]) knot(mark.pos.x + Math.cos(mark.yaw) * 2.6 * k, mark.pos.z - Math.sin(mark.yaw) * 2.6 * k, mark.pos.y, 3);
      continue;
    }
    const stage = ctx.world.mark?.('STAGE', mark.id);
    const face = stage ? stage.pos
      : new THREE.Vector3(mark.pos.x + Math.sin(mark.yaw) * 8, 0, mark.pos.z + Math.cos(mark.yaw) * 8);
    let dx = mark.pos.x - face.x;
    let dz = mark.pos.z - face.z;
    const len = Math.hypot(dx, dz) || 1;
    dx /= len;
    dz /= len;
    for (let i = 0; i < 9; i++) {
      const side = (i % 2 ? 1 : -1) * rand(1.2, 4.2);
      const back = rand(-0.4, 3.2);
      const x = mark.pos.x + dx * back - dz * side;
      const z = mark.pos.z + dz * back + dx * side;
      stander(x, z, { role: 'audience', show: mark.id, face, yaw: yawToward(x, z, face) }, mark.pos.y);
    }
  }
  // parade watchers line the kerbs of the route, wherever it runs
  const route = 'parade' in SHOW_TIMES && ctx.world.path?.('parade');
  if (route) {
    const clear = (route.props?.lateral ?? 3.05) + 2.6;
    const pt = new THREE.Vector3();
    const tan = new THREE.Vector3();
    for (let i = 0; i < 26; i++) {
      const u = Math.random();
      route.curve.getPointAt(u, pt);
      route.curve.getTangentAt(u, tan);
      const side = (i % 2 ? 1 : -1) * rand(clear, clear + 1.1);
      const x = pt.x - tan.z * side;
      const z = pt.z + tan.x * side;
      const face = new THREE.Vector3(pt.x, pt.y, pt.z);
      stander(x, z, { role: 'audience', show: 'parade', face, yaw: yawToward(x, z, face) }, pt.y);
    }
  }
}

/** People actually using the furniture: benches and cafe chairs. */
function placeSitters() {
  const props = ctx.world.marks?.('PROP') || [];
  const seats = props.filter((m) => m.id === 'bench' || m.id === 'cafe_chair');
  const tables = props.filter((m) => m.id === 'cafe_table');
  for (const mark of seats) {
    if (Math.random() > (mark.id === 'bench' ? 0.55 : 0.5)) continue;
    let yaw = mark.yaw;
    if (mark.id === 'cafe_chair') {
      // at a cafe table one sits facing it, whichever way the chair was set down
      let near = null, best = 1.6 * 1.6;
      for (const t of tables) {
        const d = (t.pos.x - mark.pos.x) ** 2 + (t.pos.z - mark.pos.z) ** 2;
        if (d < best && Math.abs(t.pos.y - mark.pos.y) < 0.6) { best = d; near = t; }
      }
      if (near) yaw = yawToward(mark.pos.x, mark.pos.z, near.pos);
    }
    const fx = Math.sin(yaw);
    const fz = Math.cos(yaw);
    const places = mark.id === 'bench' ? pick([[-0.42], [0.42], [-0.42, 0.42]]) : [0];
    for (const side of places) {
      // the sit clip drops the hips behind the feet's spot, so stand the figure just forward of the seat
      make({
        kind: 'sit', role: 'sit', clip: 'sit', yaw, y: mark.pos.y,
        x: mark.pos.x + fx * 0.12 + fz * side, z: mark.pos.z + fz * 0.12 - fx * side,
      });
    }
  }
}

// ---------------------------------------------------------------- room to stand

const SEP = 0.62;      // metres between the centres of two guests: closer than this they stand inside one another
const GIVE = 0.9;      // walkers start to give way to one another at this distance (they close at two or three metres a second)
const BODY = 0.3;      // a guest's radius for walls
const hash = new Map();
const cellKey = (x, z) => (Math.floor(x) + 512) * 1024 + Math.floor(z) + 512;

/** Everyone who is on his feet, by the square metre they stand in (rebuilt once a frame). */
function fillHash() {
  for (const list of hash.values()) list.length = 0;
  for (const g of guests) {
    if (g.kind === 'sit') continue;
    const k = cellKey(g.x + g.ox, g.z + g.oz);
    let list = hash.get(k);
    if (!list) hash.set(k, list = []);
    list.push(g);
  }
}

/** Walkers push on one another and on whoever stands about; the ones who stand are moved only by this at placing. */
function neighbours(g, out) {
  const x = g.x + g.ox, z = g.z + g.oz;
  const cx = Math.floor(x), cz = Math.floor(z);
  out.fx = out.fz = 0;
  out.slow = Infinity;
  const walker = g.kind === 'walk';
  const hx = Math.sin(g.yaw), hz = Math.cos(g.yaw);
  for (let i = -1; i <= 1; i++) {
    for (let j = -1; j <= 1; j++) {
      const list = hash.get((cx + i + 512) * 1024 + cz + j + 512);
      if (!list) continue;
      for (const h of list) {
        if (h === g || Math.abs(h.y - g.y) > 1.2) continue;
        const dx = x - (h.x + h.ox), dz = z - (h.z + h.oz);
        const d2 = dx * dx + dz * dz;
        const hw = h.kind === 'walk';
        const reach = walker ? (hw ? GIVE : 0.75) : SEP;
        if (d2 >= reach * reach) continue;
        const d = Math.sqrt(d2);
        // who gives way: a walker to anyone standing, two walkers half each; two who stand not at all
        if (!walker) continue;
        const push = (reach - d) * (hw ? 0.5 : 1);
        let ux = d > 1e-3 ? dx / d : hz, uz = d > 1e-3 ? dz / d : -hx;
        // each steps to his own right as well, so that two who meet head on pass instead of pushing along the lane
        ux += hz * 0.9; uz -= hx * 0.9;
        const n = Math.hypot(ux, uz) || 1;
        out.fx += (ux / n) * push;
        out.fz += (uz / n) * push;
      }
      // someone just ahead and slower: keep behind
      for (const h of list) {
        if (h === g || !walker || h.kind !== 'walk' || h.dir !== g.dir || h.lane !== g.lane) continue;
        const rx = h.x + h.ox - x, rz = h.z + h.oz - z;
        const ahead = rx * hx + rz * hz;
        if (ahead > 0 && ahead < 1.2 && Math.abs(rx * hz - rz * hx) < 0.5 && h.speed < g.speed) out.slow = Math.min(out.slow, h.speed * 0.95);
      }
    }
  }
}
const nb = { fx: 0, fz: 0, slow: Infinity };

/**
 * Standing guests: out of colliders, then out of one another (a few rounds of pushing), so that nobody stands inside
 * a wall or a neighbour. `drop`: whoever still has no room is taken out (only before the meshes are made).
 */
function settle(drop = false) {
  const still = guests.filter((g) => g.kind !== 'walk' && g.kind !== 'sit');
  const grid = new Map();
  still.forEach((g, i) => { g.nth = i; });
  for (let pass = 0; pass < 8; pass++) {
    grid.clear();
    for (const g of still) {
      const k = cellKey(g.x, g.z);
      let l = grid.get(k); if (!l) grid.set(k, l = []);
      l.push(g);
    }
    let moved = 0;
    for (const g of still) {
      for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
        for (const h of grid.get((Math.floor(g.x) + i + 512) * 1024 + Math.floor(g.z) + j + 512) || []) {
          if (h === g || Math.abs(h.y - g.y) > 1.2) continue;
          const dx = g.x - h.x, dz = g.z - h.z, d = Math.hypot(dx, dz);
          if (d >= SEP) continue;
          const k = (SEP - d) / 2 + 0.01;
          const ux = d > 1e-3 ? dx / d : Math.cos(g.seed), uz = d > 1e-3 ? dz / d : Math.sin(g.seed);
          g.x += ux * k; g.z += uz * k;
          moved++;
        }
      }
      probe.set(g.x, g.y, g.z);
      ctx.world.collide?.(probe, BODY + 0.02);
      if (probe.x !== g.x || probe.z !== g.z) { g.x = probe.x; g.z = probe.z; moved++; }
    }
    if (!moved) break;
  }
  for (const g of still) {
    // the floor under the new place, and not off the edge of the level or in water
    const y = ctx.world.ground ? ctx.world.ground(g.x, g.z, g.y + 0.3) : g.y;
    if (Math.abs(y - g.y) < 0.8) g.y = y; else g.bad = true;
    if (ctx.world.inWater?.(g.x, g.z, g.y)) g.bad = true;
    probe.set(g.x, g.y, g.z);
    if (ctx.world.blocked?.(probe, BODY - 0.05)) g.bad = true;
    // still inside another after all the pushing (a corner too tight for two): the later one goes
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      for (const h of grid.get((Math.floor(g.x) + i + 512) * 1024 + Math.floor(g.z) + j + 512) || []) {
        if (h !== g && !h.bad && h.nth < g.nth && Math.abs(h.y - g.y) < 1.2 && Math.hypot(h.x - g.x, h.z - g.z) < SEP * 0.8) g.bad = true;
      }
    }
  }
  if (drop) for (let i = guests.length - 1; i >= 0; i--) if (guests[i].bad) guests.splice(i, 1);
}

// ---------------------------------------------------------------- render set-up

function guestNodeMaterial(pose, animAttr) {
  const poseTex = pose.texture;
  poseTex.minFilter = THREE.NearestFilter;
  poseTex.magFilter = THREE.NearestFilter;
  poseTex.generateMipmaps = false;

  const aBones = attribute('aBones', 'vec3');
  const aAnim = instancedBufferAttribute(animAttr);

  const nkTurn = (q, v) => {
    const qxyz = q.xyz;
    const t = cross(qxyz, v).add(v.mul(q.w));
    return v.add(cross(qxyz, t).mul(2.0));
  };

  const nkBone = (boneIdx, rowIdx, v, isPoint) => {
    const rot = textureLoad(poseTex, ivec2(boneIdx.mul(2), rowIdx));
    const pos = textureLoad(poseTex, ivec2(boneIdx.mul(2).add(1), rowIdx)).xyz;
    return nkTurn(rot, v).add(pos.mul(isPoint));
  };

  const nkAt = (rowIdx, v, isPoint) => {
    const b0 = int(aBones.x);
    const b1 = int(aBones.y);
    return mix(nkBone(b0, rowIdx, v, isPoint), nkBone(b1, rowIdx, v, isPoint), aBones.z);
  };

  const nkSkin = (v, isPoint) => {
    const p0 = nkAt(int(aAnim.x), v, isPoint);
    const p1 = nkAt(int(aAnim.y), v, isPoint);
    return mix(p0, p1, aAnim.z);
  };

  const mat = new THREE.MeshStandardNodeMaterial({
    vertexColors: true,
    roughness: 0.92,
    metalness: 0,
  });
  mat.positionNode = nkSkin(positionLocal, float(1.0));
  mat.normalNode = transformNormalToView(normalize(nkSkin(normalLocal, float(0.0))));
  return dressCloth(mat, GUEST_CLOTH);
}

function buildMeshes() {
  meshes = types.map((type, t) => {
    const count = Math.max(1, guests.filter((g) => g.type === t).length);
    const anim = new THREE.InstancedBufferAttribute(new Float32Array(count * 3), 3);
    anim.setUsage(THREE.DynamicDrawUsage);
    type.geometry.setAttribute('aAnim', anim);
    const mesh = new THREE.InstancedMesh(type.geometry, guestNodeMaterial(type.pose, anim), count);
    mesh.name = `guests_${t}`;
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.frustumCulled = false; // culled per guest below
    mesh.setColorAt(0, new THREE.Color('#ffffff'));
    mesh.count = 0;
    ctx.scene.add(mesh);
    castCrowd(mesh, anim, type.pose);
    return { mesh, anim };
  });

  const held = (geometry, material, name) => {
    const mesh = new THREE.InstancedMesh(geometry, material, guests.length || 1);
    mesh.name = name;
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.frustumCulled = false;
    mesh.count = 0;
    ctx.scene.add(mesh);
    return mesh;
  };
  cups = held(new THREE.CylinderGeometry(0.038, 0.03, 0.12, 10),
    new THREE.MeshStandardNodeMaterial({ color: '#ff9ac8', roughness: 0.35, emissive: '#5a1838' }), 'guest_cups');
  phones = held(new THREE.BoxGeometry(0.075, 0.15, 0.012),
    new THREE.MeshStandardNodeMaterial({ color: '#15121c', roughness: 0.3, emissive: '#6d86c8', emissiveIntensity: 0.9 }), 'guest_phones');

  shade = createShade(ctx, guests.length || 1, 'guest_shadows');
}

// ---------------------------------------------------------------- behaviour

/** A guest in a scene with a mascot (people/pastimes.js): goes to task.x, z, faces task.face or task.yaw, does task.clip. */
function atTask(g, dt) {
  const k = g.task;
  g.going = 0;
  g.fade = Math.max(0, g.fade - dt);
  if (g.prev) g.prevT += dt;
  const x = g.x + g.ox, z = g.z + g.oz;
  const up = !(g.phys && (g.phys.down || g.phys.hit > 0)); // (knocked over: not till they are back on their feet)
  if (!k.held && up && k.x !== undefined) {
    const dx = k.x - x, dz = k.z - z, d = Math.hypot(dx, dz);
    if (d > (k.on ? 0.15 : 0.4)) {
      const step = Math.min(k.speed || 1.3, 0.3 + d * 3) * dt;
      probe.set(x, g.y, z);
      ctx.world.walk?.(probe, (dx / d) * step, (dz / d) * step, BODY);
      const moved = Math.hypot(probe.x - x, probe.z - z);
      g.ox = probe.x - g.x; g.oz = probe.z - g.z; g.y = probe.y;
      g.yaw = dampAngle(g.yaw, Math.atan2(dx, dz), 8, dt);
      g.going = dt > 0 ? moved / dt : 0;
      k.on = true;
    } else k.on = false;
  }
  if (k.home && (!k.on || (k.home += dt) > 12)) { g.task = null; g.hold = 0; return; }
  if (g.going > 0.3) {
    play(g, 'walk_f', 1);
    const clip = clips.walk_f;
    g.t += (g.going * dt / (clip.stride * types[g.type].hipY * g.scale || 1.35)) * (clip.frames / fps);
    return;
  }
  if (!k.held && !k.on) {
    const yaw = k.face ? yawToward(x, z, k.face) : k.yaw;
    if (yaw !== undefined) g.yaw = dampAngle(g.yaw, yaw, 5, dt);
  }
  play(g, k.clip || 'idle', 1);
  g.t += dt;
}

/** The scene is over: back to where they stood, or to the nearest point of their own lane, on foot. */
function letGo(g) {
  if (!g.task) return;
  const x = g.x + g.ox, z = g.z + g.oz;
  g.lift = 0;
  if (g.kind === 'walk') {
    let best = Infinity, at = 0;
    g.lane.samples.forEach((p, i) => { const d = (p.x - x) ** 2 + (p.z - z) ** 2 + (p.y - g.y) ** 2 * 4; if (d < best) { best = d; at = i; } });
    const p = g.lane.samples[at];
    g.s = Math.min(g.lane.length, at * g.lane.step);
    g.x = p.x; g.z = p.z; g.ox = x - p.x; g.oz = z - p.z;
    g.shift = 0;
  }
  g.pause = 0;
  g.task = { x: g.x, z: g.z, speed: 1.2, clip: 'idle', on: true, home: 0.001 };
}

function simulate(g, dt, player, mascots, talking) {
  if (g.task) { atTask(g, dt); return; }
  let speed = 0;
  if (g.kind === 'walk') {
    // wait politely instead of walking into someone ahead
    const aheadX = player.x - g.x;
    const aheadZ = player.z - g.z;
    const blocked = aheadX * aheadX + aheadZ * aheadZ < 2.6 && aheadX * Math.sin(g.yaw) + aheadZ * Math.cos(g.yaw) > 0.5;
    speed = g.pause > 0 ? 0 : blocked ? g.speed * 0.2 : g.speed;
    if (g.slowTo < speed) speed = g.slowTo; // someone slower just ahead: stay behind him
    const lane = g.lane;
    if (ctx.nav?.stroll(g, speed, dt)) speed = g.pace;
    else {
    g.s += speed * g.dir * dt;
    if (lane.closed) {
      g.s = ((g.s % lane.length) + lane.length) % lane.length;
    } else if (g.s > lane.length || g.s < 0) {
      g.s = Math.min(lane.length, Math.max(0, g.s));
      g.dir *= -1;
    }
    sampleLane(lane, g.s, lanePoint);
    // during the parade, strollers keep to the kerbs of the ring road
    let lateral = g.lateral;
    if (activeShow === 'parade') {
      const kerb = paradeKerb(lane, g.s);
      if (kerb) lateral = kerb;
    }
    g.shift = damp(g.shift ?? lateral, lateral, 0.8, dt);
    g.x = lanePoint.x - lanePoint.tz * g.shift;
    g.z = lanePoint.z + lanePoint.tx * g.shift;
    g.y = ctx.world.ground ? ctx.world.ground(g.x, g.z, lanePoint.y + 0.5) : lanePoint.y; // kerbs beside the lane
    g.yaw = dampAngle(g.yaw, Math.atan2(lanePoint.tx * g.dir, lanePoint.tz * g.dir), 7, dt);
    }
  } else if (g.role === 'fan') {
    const m = mascots?.get(g.mascot);
    const target = m && Math.abs(m.pos.x - g.x) + Math.abs(m.pos.z - g.z) < 16 ? m.pos : g.face;
    g.yaw = dampAngle(g.yaw, yawToward(g.x, g.z, target), 3, dt);
  } else if (g.face) {
    g.yaw = dampAngle(g.yaw, yawToward(g.x, g.z, g.face), 2, dt);
  }

  if (g.kind === 'sit') return animate(g, dt, 0, mascots);

  // make way for the player and the mascots
  let wantX = 0;
  let wantZ = 0;
  const avoid = (px, pz, radius) => {
    const dx = g.x + g.ox - px;
    const dz = g.z + g.oz - pz;
    const d2 = dx * dx + dz * dz;
    if (d2 >= radius * radius || d2 < 1e-4) return;
    const d = Math.sqrt(d2);
    wantX += (dx / d) * (radius - d);
    wantZ += (dz / d) * (radius - d);
  };
  avoid(player.x, player.z, 1.25);
  if (mascots) for (const m of mascots.list()) avoid(m.pos.x, m.pos.z, talking === m.id ? 3.4 : 1.7);
  if (g.kind === 'walk') {
    neighbours(g, nb);
    g.slowTo = nb.slow;
    wantX += nb.fx;
    wantZ += nb.fz;
  }
  if (wantX || wantZ) {
    g.ox += wantX * Math.min(1, dt * 7);
    g.oz += wantZ * Math.min(1, dt * 7);
    const far = Math.hypot(g.ox, g.oz);
    if (far > 1.6) { g.ox *= 1.6 / far; g.oz *= 1.6 / far; }
    probe.set(g.x + g.ox, g.y, g.z + g.oz);
    ctx.world.collide?.(probe, BODY);
    g.ox = probe.x - g.x;
    g.oz = probe.z - g.z;
  } else if (g.kind === 'walk') {
    // a lane that brushes a post or a wall: whoever walks it keeps clear
    g.ox = damp(g.ox, 0, 0.9, dt);
    g.oz = damp(g.oz, 0, 0.9, dt);
    probe.set(g.x + g.ox, g.y, g.z + g.oz);
    ctx.world.collide?.(probe, BODY);
    g.ox = probe.x - g.x;
    g.oz = probe.z - g.z;
  } else if (g.ox || g.oz) {
    g.ox = damp(g.ox, 0, 0.9, dt);
    g.oz = damp(g.oz, 0, 0.9, dt);
    if (Math.abs(g.ox) + Math.abs(g.oz) < 0.01) g.ox = g.oz = 0;
  }

  // a wall across the lane: held back by it while the lane goes on without them, they turn round
  if (g.kind === 'walk' && (g.turned = (g.turned || 0) - dt) <= 0 && g.ox * g.ox + g.oz * g.oz > 1.8 * 1.8) { g.dir *= -1; g.turned = 4; }

  animate(g, dt, speed, mascots);
}

// what each kind of guest gets up to, repeats weighting the odds
const MOODS = {
  chat: ['idle', 'talk', 'talk', 'talk', 'nod', 'happy', 'laugh', 'shift', 'drink'],
  queue: ['idle', 'idle', 'shift', 'shift', 'phone', 'phone', 'drink', 'nod'],
  counter: ['talk', 'talk', 'nod', 'happy', 'drink', 'drink'],
  fan: ['idle', 'shift', 'wave', 'wave', 'cheer', 'clap', 'phone', 'phone', 'laugh', 'dance'],
  audience: ['idle', 'idle', 'shift', 'nod', 'phone', 'drink'],
  showing: ['clap', 'clap', 'cheer', 'cheer', 'dance', 'wave', 'idle'],
  pause: ['phone', 'phone', 'drink', 'wave', 'happy'],
};
const ONCE = new Set(['wave', 'nod', 'happy']);

function play(g, name, seconds) {
  if (g.clip !== name) {
    g.prev = g.clip;
    g.prevT = g.t;
    g.fade = BLEND;
    g.clip = name;
    g.t = name.startsWith('walk') ? rand(0, 1) : 0;
  }
  g.once = ONCE.has(name);
  g.hold = seconds ?? (g.once ? clips[name].frames / fps - BLEND : rand(3.5, 9));
}

function animate(g, dt, speed, mascots) {
  g.cheer -= dt;
  g.hold -= dt;
  g.fade = Math.max(0, g.fade - dt);
  if (g.prev) g.prevT += dt;

  if (g.role === 'walk') {
    // strollers stop now and then to check a phone, sip, or wave
    if (g.pause > 0) {
      g.pause -= dt;
    } else if (Math.random() < dt * 0.012) {
      g.pause = rand(3, 7);
      play(g, pick(MOODS.pause), g.pause);
    }
    if (g.pause <= 0) {
      // Everyone uses the upright walk: 'walk_m' reads as hunched on these figures, so it is out of rotation.
      const walk = 'walk_f';
      if (speed > 0.3) {
        play(g, walk, 1);
        // advance by ground covered, so feet do not skate
        const clip = clips[walk];
        const cycle = clip.stride * types[g.type].hipY * g.scale || 1.35;
        g.t += (speed * dt / cycle) * (clip.frames / fps);
        return;
      }
      play(g, 'idle', 1);
    }
  } else if (g.role !== 'sit') {
    if (g.cheer > 0) {
      if (g.clip !== 'cheer' && g.clip !== 'clap') play(g, pick(['cheer', 'clap', 'clap']), g.cheer);
    } else if (g.hold <= 0) {
      let mood = g.role === 'queue' && g.front ? 'counter' : g.role;
      if (g.role === 'audience' && g.show === activeShow) mood = 'showing';
      if (g.role === 'fan' && mascots?.get(g.mascot)?.actor?.anim === 'dance') mood = 'showing';
      play(g, pick(MOODS[mood] || MOODS.queue));
    }
  }
  g.t += dt;
}

/** Row of the pose texture for a clip at time t. */
function row(name, t) {
  const clip = clips[name];
  const f = ((Math.floor(t * fps) % clip.frames) + clip.frames) % clip.frames;
  return clip.start + f;
}

/** Puts a cup or a phone in the right hand, wherever the pose has taken it. */
function hold(mesh, type, g, frame, offset) {
  const { data, bones } = type.pose;
  const at = (frame * bones + 10) * 8; // right hand
  handQ.set(data[at], data[at + 1], data[at + 2], data[at + 3]);
  handV.copy(type.joints[10]);
  handV.x += offset.x;
  handV.y += offset.y;
  handV.z += offset.z;
  handV.applyQuaternion(handQ);
  handV.x += data[at + 4];
  handV.y += data[at + 5];
  handV.z += data[at + 6];
  partM.makeRotationFromQuaternion(handQ);
  partM.setPosition(handV);
  partM.premultiply(rootM);
  mesh.setMatrixAt(mesh.count++, partM);
}

const CUP_AT = { x: 0.03, y: -0.07, z: 0.05 };
const PHONE_AT = { x: 0.03, y: -0.09, z: 0.05 };

/** True when a guest would stand between the conversation camera and the mascot. */
function blocksShot(x, z, m, cam) {
  const ax = cam.x - m.pos.x;
  const az = cam.z - m.pos.z;
  const len2 = ax * ax + az * az || 1;
  const t = Math.max(0, Math.min(1.25, ((x - m.pos.x) * ax + (z - m.pos.z) * az) / len2));
  const dx = x - m.pos.x - ax * t;
  const dz = z - m.pos.z - az * t;
  return dx * dx + dz * dz < 3.2;
}

function draw() {
  const cam = ctx.camera;
  cam.updateMatrixWorld();
  projection.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
  frustum.setFromProjectionMatrix(projection);
  const talking = ctx.talk?.active || ctx.holds?.active?.id;
  const speaker = talking ? ctx.mascots?.get(talking) : null;
  for (const set of meshes) set.mesh.count = 0;
  cups.count = 0;
  phones.count = 0;
  shade.begin();

  const vis = ctx.world.vis, spot = { x: 0, z: 0 };
  const nearZone = (x, z) => { spot.x = x; spot.z = z; return vis.zoneVisible(ctx.world.zoneAt(spot)); };
  for (const g of guests) {
    const x = g.x + g.ox;
    const z = g.z + g.oz;
    const dx = x - cam.position.x;
    const dz = z - cam.position.z;
    const d2 = dx * dx + dz * dz;
    const dy = g.y - cam.position.y, d3 = d2 + dy * dy;
    if (d3 > DRAW_DISTANCE * DRAW_DISTANCE || d2 < 0.36) continue;
    if (d3 > DRAW_OTHER * DRAW_OTHER && !nearZone(x, z)) continue;
    sphere.center.set(x, g.y + 0.9, z);
    if (!frustum.intersectsSphere(sphere)) continue;
    if (speaker && blocksShot(x, z, speaker, cam.position)) continue;
    if (g.phys) { // drawn as a physical body (physics/bodies.js): its contact shadow, and a cup or phone in its hand
      shade.put(g.phys.px, g.phys.ground + 0.07, g.phys.pz, 1.78 * g.scale, 0.33, SHADOW(d2), g, { root: g.phys.fig?.root, body: g.phys.fig?.body.mesh });
      const hand = g.phys.fig?.hand;
      const prop = g.clip === 'drink' || (g.role === 'queue' && g.front) ? cups : g.clip === 'phone' ? phones : null;
      if (hand && prop && d2 < 40 * 40) {
        const at = prop === cups ? CUP_AT : PHONE_AT;
        partM.makeTranslation(at.x, at.y, at.z).premultiply(hand.matrixWorld);
        prop.setMatrixAt(prop.count++, partM);
      }
      continue;
    }

    const { mesh, anim } = meshes[g.type];
    const type = types[g.type];
    posV.set(x, g.y + (g.role === 'sit' ? 0 : 0.02) + (g.lift || 0), z);
    q.setFromAxisAngle(UP, g.yaw);
    scaleV.setScalar(g.scale);
    rootM.compose(posV, q, scaleV);

    const index = mesh.count++;
    mesh.setMatrixAt(index, rootM);
    mesh.setColorAt(index, g.tint);
    const frame = row(g.clip, g.t);
    const leaving = g.prev && g.fade > 0;
    anim.setXYZ(index, frame, leaving ? row(g.prev, g.prevT) : frame, leaving ? g.fade / BLEND : 0);
    if (d2 < 40 * 40) {
      if (g.clip === 'drink' || (g.role === 'queue' && g.front)) hold(cups, type, g, frame, CUP_AT);
      else if (g.clip === 'phone') hold(phones, type, g, frame, PHONE_AT);
    }
    if (d2 < 60 * 60) {
      shade.put(x, g.y + 0.07, z, (g.role === 'sit' ? 1.2 : 1.78) * g.scale, 0.33, SHADOW(d2), g, { mesh, index });
    }
  }

  for (const { mesh, anim } of meshes) {
    mesh.instanceMatrix.needsUpdate = true;
    mesh.instanceColor.needsUpdate = true;
    anim.needsUpdate = true;
  }
  cups.instanceMatrix.needsUpdate = true;
  phones.instanceMatrix.needsUpdate = true;
  shade.end();
}

// ---------------------------------------------------------------- module

export default {
  id: 'guests',

  async init(c) {
    ctx = c;
    ({ types, clips, fps } = await loadFigures(ctx.world));
    buildLanes();
    placeWalkers();
    placeChats();
    placeQueues();
    placeWatchers();
    placeAudiences();
    placeSitters();
    settle(true);
    buildMeshes();
    ctx.bus.on('show:start', (e) => { activeShow = e?.id || null; });
    ctx.bus.on('show:end', (e) => {
      if (e?.id !== activeShow) return;
      for (const g of guests) if (g.show === activeShow) g.cheer = rand(1.5, 4);
      activeShow = null;
    });
    ctx.bus.on('ride:start', () => { riding = true; });
    ctx.bus.on('ride:end', () => { riding = false; });
    ctx.guests = { count: guests.length, list: guests, letGo };
  },

  update(dt) {
    if (!shade) return;
    dt = Math.min(dt, 0.1);
    // on a ride the camera leaves the player's body behind, so nobody needs to make way
    const player = riding ? ctx.camera.position : ctx.player.position;
    const mascots = ctx.mascots || null;
    const talking = ctx.talk?.active || ctx.holds?.active?.id || null;
    if (settles > 0 && ++settleFrame % 90 === 2) { settles--; settle(false); } // colliders that came after the crowd
    fillHash();
    for (const g of guests) simulate(g, dt, player, mascots, talking);
    draw();
  },
};
