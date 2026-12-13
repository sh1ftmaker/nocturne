// Physics worker: one PhysX scene, one ONNX Runtime session per character kind, 30 Hz control with 4 x 120 Hz
// physics substeps. Driven by physics.js; see the protocol there. Everything here is in the physics frame
// (Z-up) except the pose records sent back, which are already in the game frame.
import { extractOnnxMetadata, buildModel } from './model.js';
import { parseMoves, share } from './moves.js';
import { createWorld, createCharacter, CONTROL_DT, DT, SUBSTEPS, GROUND_GROUPS } from './character.js';

// Pose record per character: previous and current step, each 15 x (pos3, quat4) + root velocity 3, then flags.
const NB = 15, POSE = NB * 7 + 3, REC = 2 * POSE + 2;
// Catch-up limit per tick: beyond this the worker falls behind real time instead of stalling.
const MAX_STEPS_PER_TICK = 4;
// Down: root below this share of the standing root height. Up again: above UP_FRAC with an upright torso for UP_TIME.
const MOVERS = 12; // characters of a kind that can play a clip at a time
const DOWN_FRAC = 0.5, UP_FRAC = 0.85, UP_TIME = 0.3;

let ort = null, world = null;
let maxBodies = 32, characterCollision = true;
const kinds = {};            // kind -> { model, session, inName, outName, live: [], pool: [], obs }
const byId = new Map();      // id -> character
const heroes = new Set();    // the guest's own body: the same controller as the crowd, harder to stop (heroBefore)
const groupCount = new Int32Array(GROUND_GROUPS);
let simTime = 0;
const stats = { steps: 0, obs: 0, infer: 0, apply: 0, physics: 0, total: 0, resets: 0 };
const spare = [];
const queue = [];
let running = false;

function post(msg, transfer) { self.postMessage(msg, transfer || []); }

async function init(m) {
  maxBodies = m.maxBodies;
  characterCollision = m.characterCollision;
  const vendor = m.vendor;
  const [ortMod, physxMod] = await Promise.all([
    import(vendor + 'ort/ort.wasm.min.mjs'),
    import(vendor + 'physx/physx-js-webidl.mjs'),
  ]);
  ort = ortMod;
  ort.env.wasm.wasmPaths = vendor + 'ort/';
  ort.env.wasm.numThreads = 1;
  const physxReady = physxMod.default({ locateFile: () => vendor + 'physx/physx-js-webidl.wasm' });
  const entries = Object.entries(m.models);
  const bufs = await Promise.all(entries.map(async ([kind, url]) => {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${kind}: ${url}: HTTP ${r.status}`);
    return r.arrayBuffer();
  }));
  const PhysX = await physxReady;
  world = createWorld(PhysX);
  const info = {};
  for (let i = 0; i < entries.length; i++) {
    const kind = entries[i][0], buf = bufs[i];
    const meta = extractOnnxMetadata(buf);
    if (!meta) throw new Error(`${kind}: no mimickit_config in the ONNX file`);
    const model = buildModel(meta);
    const session = await ort.InferenceSession.create(buf, { executionProviders: ['wasm'] });
    const outName = session.outputNames.includes('action') ? 'action' : session.outputNames[0];
    kinds[kind] = { model, session, inName: session.inputNames[0], outName, live: [], pool: [], obs: new Float32Array(maxBodies * model.obs_dim) };
    info[kind] = kindInfo(model);
  }
  // a second controller of the same body, for slopes and for running into walls (onSlope); without it the first does everything
  await Promise.all(Object.entries(m.slopeModels || {}).map(async ([kind, url]) => {
    try {
      const r = await fetch(url);
      if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
      const k = kinds[kind], session = await ort.InferenceSession.create(await r.arrayBuffer(), { executionProviders: ['wasm'] });
      k.slope = { session, inName: session.inputNames[0], outName: session.outputNames.includes('action') ? 'action' : session.outputNames[0], obs: new Float32Array(maxBodies * k.model.obs_dim) };
    } catch (err) { report(err); }
  }));
  post({ type: 'ready', kinds: info });
}

// The whole-body clips of a kind (moves.js), fetched when the game asks for them, long after the start.
async function loadMoves(m) {
  for (const [kind, f] of Object.entries(m.files)) {
    const k = kinds[kind];
    if (!k || k.moves) continue;
    try {
      const [model, clips] = await Promise.all([f.model, f.clips].map(async (url) => {
        const r = await fetch(url);
        if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
        return r.arrayBuffer();
      }));
      const set = parseMoves(clips, k.model);
      const session = await ort.InferenceSession.create(model, { executionProviders: ['wasm'] });
      k.moves = { ...set, session, inName: session.inputNames[0], outName: session.outputNames[0], obs: new Float32Array(MOVERS * set.head.obs) };
      post({ type: 'moves', kind, list: set.list });
    } catch (err) { report(err); }
  }
}

// Body names, masses and collision geoms in the game frame, for debug drawing and the integrator.
function kindInfo(model) {
  const T = v => [v[0], v[2], -v[1]];
  return {
    standHeight: model.stand_z, mass: model.mass,
    speedMin: model.task_cfg.tar_speed_min ?? 0, speedMax: model.task_cfg.tar_speed_max ?? 3,
    bodies: model.bodies.map(b => ({
      name: b.name, mass: b.mass,
      geoms: b.geoms.map(g => {
        if (g.type === 'capsule' && g.fromto) return { type: 'capsule', radius: g.radius, from: T(g.fromto.slice(0, 3)), to: T(g.fromto.slice(3, 6)) };
        if (g.type === 'box') return { type: 'box', pos: T(g.pos), half: [g.halfExtents[0], g.halfExtents[2], g.halfExtents[1]] };
        return { type: 'sphere', radius: g.radius, pos: T(g.pos) };
      }),
    })),
  };
}

function pickGroup(x, y) {
  let best = 0, bestScore = -Infinity;
  for (let g = 0; g < GROUND_GROUPS; g++) {
    // fewest members first, then the group whose nearest member is farthest away
    let near = 1e9;
    if (groupCount[g] > 0) for (const c of byId.values()) {
      if (c.ground.group !== g) continue;
      near = Math.min(near, Math.hypot(c.ground.cx - x, c.ground.cy - y));
    }
    const score = -groupCount[g] * 1e6 + Math.min(near, 1e5);
    if (score > bestScore) { bestScore = score; best = g; }
  }
  return best;
}

function applyOp(o) {
  if (o.op === 'spawn') {
    const k = kinds[o.kind];
    if (!k) throw new Error(`unknown kind ${o.kind}`);
    const c = k.pool.pop() || createCharacter(world, k.model, characterCollision);
    c.id = o.id; c.kind = o.kind;
    c.prev = c.prev || new Float32Array(POSE); c.cur = c.cur || new Float32Array(POSE);
    const g = pickGroup(o.x, o.y);
    groupCount[g]++;
    c.addToScene(g);
    c.reset(o.x, o.y, o.h, o.heading, o.state);
    c.hero = !!o.hero;
    if (c.hero) heroes.add(c);
    k.live.push(c);
    byId.set(o.id, c);
    return;
  }
  if (o.op === 'resetStats') { for (const key in stats) stats[key] = 0; return; }
  if (o.op === 'tune') { Object.assign(HERO, o.hero || {}); return; }
  const c = byId.get(o.id);
  if (!c) return;
  switch (o.op) {
    case 'despawn': {
      c.removeFromScene();
      groupCount[c.ground.group]--;
      const k = kinds[c.kind];
      k.live.splice(k.live.indexOf(c), 1);
      k.pool.push(c);
      byId.delete(o.id);
      heroes.delete(c);
      break;
    }
    case 'command':
      c.task.tarSpeed = o.speed;
      c.task.tarDir = [Math.cos(o.heading), Math.sin(o.heading)];
      c.task.faceDir = c.task.tarDir;
      break;
    case 'push': {
      const link = c.linkByName[o.body];
      if (link) c.pushes.push({ link, f: o.f, steps: o.steps });
      break;
    }
    case 'impulse': {
      const link = c.linkByName[o.body];
      if (link) c.impulses.push({ link, f: o.f });
      break;
    }
    case 'shove': c.shove(o.x, o.y); break;
    case 'wall': c.wall = o.w && !c.held ? { w: o.w, left: 30 } : null; break; // (physics steps)
    case 'ground': c.setGround(o.h, o.x, o.y, o.sx, o.sy); break;
    case 'hold': {
      c.hold(o.points, o.firm);
      // whoever has hold of them does not bump into them
      for (const k of byId.values()) {
        const on = !!o.points && o.by.includes(k.id);
        if (k.holding !== on) { k.holding = on; k.setFilter(k.ground.group); }
      }
      break;
    }
    case 'move': {
      const set = kinds[c.kind].moves, clip = set?.clips.get(o.clip);
      c.move = clip && !c.held && !c.fallen ? { clip, k: 0 } : null;
      break;
    }
    case 'steady': c.steady = o.on; break;
    case 'arms': c.setArms(o.to, o.sides); break;
    case 'teleport': c.teleport(o.x, o.y, o.h, o.heading); break;
    case 'reset': c.reset(o.x, o.y, o.h, o.heading); break;
  }
}

// The controller trained on slopes walks them without falling, but on the level it only strolls or runs
// (physics/NOTES.md section 9), and so it does on gentle slopes, where the first one keeps its pace and its feet: it has
// those who are on a steep slope or going into a wall, the first one has everybody else.
function onSlope(c) {
  const s = Math.hypot(c.ground.sx, c.ground.sy), w = c.wall?.w;
  c.sloped = s > (c.sloped ? 0.055 : 0.07) || !!(w && w[4] && c.task.tarDir[0] * w[2] + c.task.tarDir[1] * w[3] < -0.5);
  return c.sloped;
}
async function slopeSteps(k, act) {
  const D = k.model.obs_dim, A = k.model.act_dim, K = k.slope, who = [];
  for (let i = 0; i < k.live.length; i++) if (onSlope(k.live[i])) { K.obs.set(k.obs.subarray(i * D, (i + 1) * D), who.length * D); who.push(i); }
  if (!who.length) return;
  const out = (await K.session.run({ [K.inName]: new ort.Tensor('float32', K.obs.subarray(0, who.length * D), [who.length, D]) }))[K.outName].data;
  who.forEach((i, n) => act.set(out.subarray(n * A, (n + 1) * A), i * A));
}

async function controlStep() {
  simTime += CONTROL_DT;
  const t0 = performance.now();
  const kl = Object.values(kinds);
  for (const k of kl) {
    const D = k.model.obs_dim;
    for (let i = 0; i < k.live.length; i++) k.live[i].buildObservation(k.obs, i * D);
  }
  const t1 = performance.now();
  const outs = await Promise.all(kl.map(k => k.live.length
    ? k.session.run({ [k.inName]: new ort.Tensor('float32', k.obs.subarray(0, k.live.length * k.model.obs_dim), [k.live.length, k.model.obs_dim]) })
    : null));
  for (let j = 0; j < kl.length; j++) if (outs[j] && kl[j].slope) await slopeSteps(kl[j], outs[j][kl[j].outName].data);
  for (let j = 0; j < kl.length; j++) if (outs[j]) await playMoves(kl[j], outs[j][kl[j].outName].data);
  const t2 = performance.now();
  for (let j = 0; j < kl.length; j++) {
    const k = kl[j];
    if (!outs[j]) continue;
    const act = outs[j][k.outName].data, A = k.model.act_dim;
    for (let i = 0; i < k.live.length; i++) {
      const c = k.live[i];
      if (c.held) continue;
      c.applyActions(act, i * A);
    }
  }
  const t3 = performance.now();
  const scene = world.scene;
  const near = nearHeroes();
  for (let s = 0; s < SUBSTEPS; s++) {
    for (const c of byId.values()) {
      if (s === 0 && c.impulses.length) c.applyImpulses();
      if (c.pushes.length) c.applyForces();
      c.carry();
      if (c.steady) c.brace();
      if (c.wall) c.fend(); else c.dropPanel();
    }
    heroBefore(near);
    scene.simulate(DT);
    scene.fetchResults(true);
    heroAfter(near);
  }
  const t4 = performance.now();
  for (const c of byId.values()) {
    c.endStep();
    const h = c.rootHeight();
    if (!(h > -1 && h < 50)) {
      // left the world (or NaN): start again standing where its ground is
      c.reset(c.ground.cx, c.ground.cy, c.ground.h, 0); // (h is its height right there)
      stats.resets++;
    }
    c.followGround();
    flags(c);
    record(c);
  }
  stats.steps++;
  stats.obs += t1 - t0; stats.infer += t2 - t1; stats.apply += t3 - t2; stats.physics += t4 - t3; stats.total += t4 - t0;
}

// Those who are playing a clip: the tracker's joint targets in place of the walking controller's, eased in and out.
// Somebody who is knocked over leaves off, and the walking controller gets them up as always.
async function playMoves(k, act) {
  const set = k.moves;
  if (!set) return;
  const D = k.model.obs_dim, A = k.model.act_dim, M = set.head.obs, own = M - set.head.tar;
  const who = [];
  for (let i = 0; i < k.live.length; i++) {
    const c = k.live[i], m = c.move;
    if (!m) continue;
    if (c.held || c.fallen || c.down || m.k >= m.clip.n) { c.move = null; continue; }
    if (who.length >= MOVERS) continue;
    const at = who.length * M;
    set.obs.set(k.obs.subarray(i * D, i * D + own), at);
    set.target(m.clip, m.k, set.obs, at + own);
    who.push(i);
  }
  if (!who.length) return;
  const out = await set.session.run({ [set.inName]: new ort.Tensor('float32', set.obs.subarray(0, who.length * M), [who.length, M]) });
  const to = out[set.outName].data;
  for (let n = 0; n < who.length; n++) {
    const i = who[n], m = k.live[i].move, w = share(m.k, m.clip.n);
    for (let a = 0; a < A; a++) act[i * A + a] += (to[n * A + a] - act[i * A + a]) * w;
    m.k++;
  }
}

// The guest among the others. The guest's body is one of the crowd's (67 kg, the same controller), so what it
// walks into and what walks into it is settled by the solver.
// One thing is added for pairs that touch: the guest shoulders through. Of what a contact takes from the guest's
// speed towards the other one, only a share (HERO.keep, per kind of the other) is kept, the rest given back,
// while the guest is on its feet. Nothing else is done to anybody: no
// trips, no going limp. Who falls has lost their balance, and everybody does what they can to keep it. A mascot is stout: she keeps only a share
// (HERO.stout) of what the guest running into her does to her, and the guest gets all of it.
const HERO = { keep: { guest: 0.2, mascot: 1 }, stout: 0.5, reach: { guest: 0.78, mascot: 0.95 }, min: 0.03 };
const HERO_LINKS = ['pelvis', 'torso', 'head'];
const nearList = [];
function nearHeroes() {
  nearList.length = 0;
  for (const c of heroes) {
    if (!c.inScene) continue;
    const pp = c.links[0].getGlobalPose().get_p();
    const x = pp.get_x(), y = pp.get_y(), z = pp.get_z();
    for (const o of byId.values()) {
      if (o === c || !o.inScene || o.holding) continue;
      const q = o.links[0].getGlobalPose().get_p();
      const dx = q.get_x() - x, dy = q.get_y() - y, d = Math.hypot(dx, dy) || 1e-3;
      if (d > (HERO.reach[o.kind] || 0.66) + 0.15 || Math.abs(q.get_z() - z) > 1.2) continue;
      // who holds their ground (who), against whom (from), and how much of it they keep
      const pair = { c, o, d, ux: dx / d, uy: dy / d };
      const stout = o.kind === 'mascot';
      pair.who = stout ? o : c; pair.sign = stout ? -1 : 1;
      pair.keep = stout ? HERO.stout : HERO.keep[o.kind] ?? 1;
      if (!pair.who.heavy) pair.who.heavy = HERO_LINKS.map((name) => pair.who.linkByName[name]).filter(Boolean);
      pair.v = new Float64Array(pair.who.heavy.length * 2);
      nearList.push(pair);
    }
  }
  return nearList;
}
function heroBefore(list) {
  for (const n of list) {
    const links = n.who.heavy;
    for (let i = 0; i < links.length; i++) {
      const v = links[i].getLinearVelocity();
      n.v[2 * i] = v.get_x(); n.v[2 * i + 1] = v.get_y();
    }
  }
}
function heroAfter(list) {
  const E = world.E;
  for (const n of list) {
    if (n.who.down || n.who.fallen || n.who.held) continue;
    const back = 1 - n.keep, ux = n.ux * n.sign, uy = n.uy * n.sign;
    const links = n.who.heavy;
    for (let i = 0; i < links.length; i++) {
      const v = links[i].getLinearVelocity();
      const lost = (n.v[2 * i] - v.get_x()) * ux + (n.v[2 * i + 1] - v.get_y()) * uy;
      if (lost < HERO.min) continue;
      const j = links[i].getMass() * lost * back;
      const f = world.tmp.v2;
      f.set_x(ux * j); f.set_y(uy * j); f.set_z(0);
      links[i].addForce(f, E.F_IMPULSE, true);
    }
  }
}

function flags(c) {
  if (c.held) { c.down = c.fallen = c.gettingUp = false; return; }
  const sz = c.model.stand_z, h = c.rootHeight();
  c.down = h < DOWN_FRAC * sz;
  if (c.down) { c.fallen = true; c.upTime = 0; }
  else if (c.fallen) {
    if (h > UP_FRAC * sz && c.torsoUp() > 0.8) { c.upTime += CONTROL_DT; if (c.upTime >= UP_TIME) c.fallen = false; }
    else c.upTime = 0;
  }
  c.gettingUp = c.fallen && !c.down;
}

function record(c) {
  const t = c.prev; c.prev = c.cur; c.cur = t;
  c.readPoses(c.cur, 0);
  if (c.fresh) { c.prev.set(c.cur); c.fresh = false; }
}

function sendState(m, steps) {
  const n = byId.size;
  const need = n * REC;
  let buf = null;
  while (spare.length) {
    const b = spare.pop();
    if (b.byteLength >= need * 4) { buf = b; break; }
  }
  if (!buf) buf = new ArrayBuffer(Math.max(need, maxBodies * REC) * 4);
  const f = new Float32Array(buf);
  const ids = new Int32Array(n);
  let i = 0;
  for (const c of byId.values()) {
    const o = i * REC;
    f.set(c.prev, o);
    f.set(c.cur, o + POSE);
    f[o + 2 * POSE] = c.down ? 1 : 0;
    f[o + 2 * POSE + 1] = c.gettingUp ? 1 : 0;
    ids[i++] = c.id;
  }
  post({ type: 'state', seq: m.seq, target: m.target, t: simTime, tPrev: simTime - CONTROL_DT, steps, n, ids, buf, stats: { ...stats } }, [buf, ids.buffer]);
}

function report(err) { post({ type: 'error', message: String(err && err.stack || err) }); }

// Every 'go' gets exactly one reply (state or idle), also after an error, so the main thread never waits forever.
async function handle(m) {
  if (m.buf) spare.push(m.buf);
  if (m.ops) for (const o of m.ops) { try { applyOp(o); } catch (err) { report(err); } }
  if (m.type === 'loadMoves') { loadMoves(m); return; } // (the steps go on meanwhile)
  if (m.type !== 'go') return;
  let steps = 0;
  if (m.advance) steps = m.advance;
  else if (m.target !== undefined) steps = Math.min(MAX_STEPS_PER_TICK, Math.floor((m.target - simTime) / CONTROL_DT + 1e-6));
  try {
    for (let i = 0; i < steps; i++) await controlStep();
  } catch (err) { report(err); }
  if (steps > 0 || m.advance !== undefined) sendState(m, steps);
  else post({ type: 'idle', seq: m.seq });
}

async function pump() {
  running = true;
  while (queue.length) {
    try { await handle(queue.shift()); } catch (err) { report(err); }
  }
  running = false;
}

self.onmessage = async e => {
  const m = e.data;
  if (m.type === 'init') {
    try { await init(m); } catch (err) { post({ type: 'error', message: String(err && err.stack || err) }); }
    return;
  }
  queue.push(m);
  if (!running) pump();
};
