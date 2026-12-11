// Physics worker: one PhysX scene, one ONNX Runtime session per character kind, 30 Hz control with 4 x 120 Hz
// physics substeps. Driven by physics.js; see the protocol there. Everything here is in the physics frame
// (Z-up) except the pose records sent back, which are already in the game frame.
import { extractOnnxMetadata, buildModel } from './model.js';
import { createWorld, createCharacter, CONTROL_DT, DT, SUBSTEPS, GROUND_GROUPS } from './character.js';
import { createPuppet, DRIVE } from './puppet.js';
import { calcHeading } from './model.js';

// Pose record per character: previous and current step, each 15 x (pos3, quat4) + root velocity 3, then flags.
const NB = 15, POSE = NB * 7 + 3, REC = 2 * POSE + 2;
// Catch-up limit per tick: beyond this the worker falls behind real time instead of stalling.
const MAX_STEPS_PER_TICK = 4;
// Down: root below this share of the standing root height. Up again: above UP_FRAC with an upright torso for UP_TIME.
const DOWN_FRAC = 0.5, UP_FRAC = 0.85, UP_TIME = 0.3;

let ort = null, world = null;
let maxBodies = 32, characterCollision = true;
const kinds = {};            // kind -> { model, session, inName, outName, live: [], pool: [], obs }
const byId = new Map();      // id -> character
const puppets = new Set();   // characters with a puppet body (the guest's own)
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
  post({ type: 'ready', kinds: info });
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

// The guest's own body: 'puppet' (the parts follow the game's pose), 'ragdoll' (the trained controller has it:
// knocked about, falling, getting up) or 'off' (nothing in the scene: a hold or a ride poses the guest).
function setMode(c, mode) {
  if (c.mode === mode) return;
  const k = kinds[c.kind];
  if (c.mode === 'ragdoll') {
    c.removeFromScene();
    k.live.splice(k.live.indexOf(c), 1);
  }
  if (c.mode === 'puppet') c.puppet.remove();
  if (mode === 'ragdoll') {
    // the controller starts standing where the parts are, moving as they moved (and as the hit sent them)
    const m = c.puppet.centre();
    const q = c.puppet.parts[0].actor.getGlobalPose().get_q();
    const heading = calcHeading([q.get_x(), q.get_y(), q.get_z(), q.get_w()]);
    const kick = c.kick || [0, 0];
    c.addToScene(c.group);
    c.reset(m[0], m[1], c.groundH, heading);
    c.articulation.setRootLinearVelocity(new world.PhysX.PxVec3(m[3] + kick[0], m[4] + kick[1], 0), true);
    c.kick = null;
    k.live.push(c);
  }
  if (mode === 'puppet' && c.puppet.has) c.puppet.add(simTime);
  c.mode = mode;
  c.fresh = true;
}

function applyOp(o) {
  if (o.op === 'spawn' && o.puppet) {
    const k = kinds[o.kind];
    if (!k) throw new Error(`unknown kind ${o.kind}`);
    const c = createCharacter(world, k.model, characterCollision);
    c.id = o.id; c.kind = o.kind;
    c.prev = new Float32Array(POSE); c.cur = new Float32Array(POSE);
    c.puppet = createPuppet(world, k.model);
    c.group = pickGroup(o.x, o.y);
    groupCount[c.group]++;
    c.groundH = o.h;
    c.ground.cx = o.x; c.ground.cy = o.y; c.ground.group = c.group;
    c.knock = o.knock || 1e9; c.brace = o.brace || 0;
    c.tickJ = [0, 0, 0]; c.tickPeak = 0; c.knocked = false; c.block = [0, 0];
    c.mode = 'off';
    byId.set(o.id, c);
    puppets.add(c);
    setMode(c, 'puppet');
    return;
  }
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
    k.live.push(c);
    byId.set(o.id, c);
    return;
  }
  if (o.op === 'resetStats') { for (const key in stats) stats[key] = 0; return; }
  if (o.op === 'tune') { Object.assign(DRIVE, o.drive || {}); Object.assign(TRIP, o.trip || {}); Object.assign(HEAVY, o.heavy || {}); return; }
  const c = byId.get(o.id);
  if (!c) return;
  if (c.puppet) {
    if (o.op === 'despawn') {
      setMode(c, 'off');
      groupCount[c.group]--;
      byId.delete(o.id);
      puppets.delete(c);
      return;
    }
    if (o.op === 'drive') {
      c.puppet.setTarget(o.d, o.t);
      if (c.mode === 'puppet' && !c.puppet.inScene) c.puppet.add(simTime);
      return;
    }
    if (o.op === 'mode') { setMode(c, o.mode); return; }
    if (o.op === 'ground') c.groundH = o.h;
    // only the controller's body is steered, pushed or moved; the puppet follows its pose
    if (c.mode !== 'ragdoll') return;
  }
  switch (o.op) {
    case 'despawn': {
      c.removeFromScene();
      groupCount[c.ground.group]--;
      const k = kinds[c.kind];
      k.live.splice(k.live.indexOf(c), 1);
      k.pool.push(c);
      byId.delete(o.id);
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
    case 'ground': c.setGround(o.h); break;
    case 'teleport': c.teleport(o.x, o.y, o.h, o.heading); break;
    case 'reset': c.reset(o.x, o.y, o.h, o.heading); break;
  }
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
  const t2 = performance.now();
  for (let j = 0; j < kl.length; j++) {
    const k = kl[j];
    if (!outs[j]) continue;
    const act = outs[j][k.outName].data, A = k.model.act_dim;
    for (let i = 0; i < k.live.length; i++) {
      const c = k.live[i];
      if (c.limp > 0) { c.limp--; c.relax(); } else c.applyActions(act, i * A);
    }
  }
  const t3 = performance.now();
  const scene = world.scene;
  for (const c of puppets) c.puppet.clear();
  const near = nearPuppets();
  for (let s = 0; s < SUBSTEPS; s++) {
    for (const c of byId.values()) {
      if (s === 0 && c.impulses.length) c.applyImpulses();
      if (c.pushes.length) c.applyForces();
    }
    const ts = simTime - CONTROL_DT + (s + 1) * DT;
    for (const c of puppets) if (c.puppet.inScene) c.puppet.drive(ts);
    heavyBefore(near);
    scene.simulate(DT);
    scene.fetchResults(true);
    for (const c of puppets) if (c.puppet.inScene) c.puppet.measure();
    heavyAfter(near);
  }
  for (const c of puppets) if (c.puppet.inScene) hits(c);
  const t4 = performance.now();
  for (const c of byId.values()) {
    if (c.puppet && c.mode !== 'ragdoll') { record(c); continue; }
    c.endStep();
    const h = c.rootHeight();
    if (!(h > -1 && h < 50)) {
      // left the world (or NaN): start again standing where its ground is
      c.reset(c.ground.cx, c.ground.cy, c.ground.h, 0);
      stats.resets++;
    }
    c.followGround();
    flags(c);
    record(c);
  }
  stats.steps++;
  stats.obs += t1 - t0; stats.infer += t2 - t1; stats.apply += t3 - t2; stats.physics += t4 - t3; stats.total += t4 - t0;
}

// What the guest's parts received this step. Taking a hit head-on while moving is partly braced for (the
// share of the impulse against the guest's own motion, up to `brace` at 4 m/s and over); beyond `knock`
// (N s) the controller takes the body over, moving as the hit sent it.
function hits(c) {
  const p = c.puppet, j = p.j;
  c.tickJ[0] += j[0]; c.tickJ[1] += j[1]; c.tickJ[2] += j[2];
  c.tickPeak = Math.max(c.tickPeak, Math.hypot(j[0], j[1]));
  const v = p.vel, sp = Math.hypot(v[0], v[1]);
  let jx = j[0], jy = j[1];
  if (sp > 0.3) {
    const ux = v[0] / sp, uy = v[1] / sp;
    const against = -(jx * ux + jy * uy);
    if (against > 0) {
      const k = against * c.brace * Math.min(1, sp / 4);
      jx += ux * k; jy += uy * k;
    }
  }
  if (Math.hypot(jx, jy) > c.knock) {
    c.kick = [jx / p.mass, jy / p.mass];
    c.knocked = true;
    setMode(c, 'ragdoll');
    return;
  }
  trip(c, j, sp);
}

// Nobody is as easy to push as the guest's parts make them (they follow their pose whatever is in the way):
// of what a substep of contact with them changes of a character's pelvis, torso and head velocity away from
// the guest, only a share is kept, the rest taken straight back. The share grows with the guest's speed, from
// HEAVY[kind][0] at a walk (4.2 m/s) to [1] at a run (7.8 m/s): a mascot (110 kg) walked into sways, run
// into she staggers. What is taken back pushes the guest back as hard, so a mascot is not walked through.
// (Crowd guests keep all of it.)
const HEAVY = { guest: [1, 1], mascot: [0.2, 0.45], range: 2, min: 0.03, contact: 2 };
const HEAVY_LINKS = ['pelvis', 'torso', 'head'];
const nearList = [];
function nearPuppets() {
  nearList.length = 0;
  for (const c of puppets) {
    if (!c.puppet.inScene) continue;
    const pp = c.puppet.parts[0].actor.getGlobalPose().get_p();
    const v = c.puppet.vel;
    const t = Math.max(0, Math.min(1, (Math.hypot(v[0], v[1]) - 4.2) / 3.6));
    for (const o of byId.values()) {
      const share = HEAVY[o.kind];
      if (o.puppet || !o.inScene || !share) continue;
      const keep = share[0] + (share[1] - share[0]) * t;
      if (keep >= 1) continue;
      const q = o.links[0].getGlobalPose().get_p();
      const dx = q.get_x() - pp.get_x(), dy = q.get_y() - pp.get_y();
      if (dx * dx + dy * dy > HEAVY.range * HEAVY.range) continue;
      if (!o.heavyLinks) o.heavyLinks = HEAVY_LINKS.map((name) => o.linkByName[name]).filter(Boolean);
      const d = Math.hypot(dx, dy) || 1;
      nearList.push({ o, c, keep, ux: dx / d, uy: dy / d, v: new Float64Array(o.heavyLinks.length * 2) });
    }
  }
  return nearList;
}
function heavyBefore(list) {
  for (const n of list) {
    const links = n.o.heavyLinks;
    for (let i = 0; i < links.length; i++) {
      const v = links[i].getLinearVelocity();
      n.v[2 * i] = v.get_x(); n.v[2 * i + 1] = v.get_y();
    }
  }
}
function heavyAfter(list) {
  const E = world.E;
  for (const n of list) {
    if (n.c.puppet.sub < HEAVY.contact) continue; // no contact with the guest this substep
    const links = n.o.heavyLinks;
    for (let i = 0; i < links.length; i++) {
      const v = links[i].getLinearVelocity();
      const away = (v.get_x() - n.v[2 * i]) * n.ux + (v.get_y() - n.v[2 * i + 1]) * n.uy;
      if (away < HEAVY.min) continue;
      const j = links[i].getMass() * away * (1 - n.keep);
      n.c.block[0] -= n.ux * j; n.c.block[1] -= n.uy * j;
      const f = world.tmp.v2;
      f.set_x(-n.ux * j); f.set_y(-n.uy * j); f.set_z(0);
      links[i].addForce(f, E.F_IMPULSE, true);
    }
  }
}

// The trained controllers catch their balance with a step back from almost any shove, so a body the guest's
// parts have just hit hard while moving gets its feet taken as well: the torso on along the hit, the feet the
// other way. The hit is the impulse the parts received; the one hit is the nearest character to the pelvis.
// limp: control steps a guest run into goes limp for (the controller lets go, so they go over), and the
// chance a mascot does too
const TRIP = { min: 40, torso: 0.5, feet: 0.35, guest: 1, mascot: 0.25, from: 4.6, limp: 12, mascotLimp: 0.35 }; // N s; shares of the impulse; per kind
function trip(c, j, sp) {
  const jl = Math.hypot(j[0], j[1]);
  if (jl < TRIP.min || sp < TRIP.from) return;
  const pp = c.puppet.parts[0].actor.getGlobalPose().get_p();
  let best = null, bd = 1.4;
  for (const o of byId.values()) {
    if (o === c || o.puppet || !o.inScene) continue;
    const q = o.links[0].getGlobalPose().get_p();
    const d = Math.hypot(q.get_x() - pp.get_x(), q.get_y() - pp.get_y());
    if (d < bd) { bd = d; best = o; }
  }
  if (!best || best.tripT > simTime) return;
  best.tripT = simTime + 0.5;
  // none for a walk-in (4.2 m/s: a stumble), all of it for a run-in (7 m/s and up)
  const k = (TRIP[best.kind] ?? 1) * Math.min(1, (sp - TRIP.from) / (7 - TRIP.from));
  if (k <= 0) return;
  const ux = -j[0] / jl, uy = -j[1] / jl;
  const torso = best.linkByName.torso, feet = [best.linkByName.left_foot, best.linkByName.right_foot];
  // a run-in (k near 1) bowls a guest over, and now and then a mascot
  if (k > 0.6 * (TRIP[best.kind] ?? 1) && (best.kind !== 'mascot' || Math.random() < TRIP.mascotLimp)) best.limp = Math.round(TRIP.limp * k / (TRIP[best.kind] ?? 1));
  if (torso) best.impulses.push({ link: torso, f: [ux * jl * TRIP.torso * k, uy * jl * TRIP.torso * k, 0] });
  for (const f of feet) if (f) best.impulses.push({ link: f, f: [-ux * jl * TRIP.feet * k, -uy * jl * TRIP.feet * k, 0] });
}

function flags(c) {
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
  if (c.puppet && c.mode !== 'ragdoll') { c.puppet.readPoses(c.cur, 0); c.down = c.gettingUp = false; } else c.readPoses(c.cur, 0);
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
  // the guest's own bodies: mode, impulse received since the last state (game frame, N s), knocked over
  const pup = [];
  for (const c of puppets) {
    const j = c.tickJ;
    pup.push({ id: c.id, mode: c.mode, j: [j[0], j[2], -j[1]], block: [c.block[0], -c.block[1]], peak: c.tickPeak, knocked: c.knocked });
    j[0] = j[1] = j[2] = 0; c.tickPeak = 0; c.knocked = false; c.block[0] = c.block[1] = 0;
  }
  post({ type: 'state', seq: m.seq, target: m.target, t: simTime, tPrev: simTime - CONTROL_DT, steps, n, ids, buf, puppets: pup, stats: { ...stats } }, [buf, ids.buffer]);
}

function report(err) { post({ type: 'error', message: String(err && err.stack || err) }); }

// Every 'go' gets exactly one reply (state or idle), also after an error, so the main thread never waits forever.
async function handle(m) {
  if (m.buf) spare.push(m.buf);
  if (m.ops) for (const o of m.ops) { try { applyOp(o); } catch (err) { report(err); } }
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
