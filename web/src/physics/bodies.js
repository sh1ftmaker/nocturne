// Physical characters in the park: which mascots, crowd guests and the guest's own body are simulated by the
// trained controllers (physics.js), how the game's own logic steers them, and the hand-back to the clips.
// Loaded by main.js as a module that updates before the mascots and the crowd; publishes ctx.physics.
//
// Mascots (the six and the wanderer) inside MASCOT_RANGE of the guest are physical whenever they are on the
// ground: standing, walking, talking, gesturing, in view or not. modules/mascots.js walk() hands the direction
// and speed to steer() instead of moving her, and her position follows the pelvis, checked against
// world.walk so she cannot go through walls or off ledges; steps and slopes move her ground plane with her.
// A gesture plays over her upper body (retarget.js upperTo) while the simulated legs keep her standing.
// Holds, rides, shows, sitting and walking faster than MASCOT_MAX for a while hand her back to the clips;
// MIN_ON and SETTLE keep her from switching back and forth.
//
// Crowd: the nearest guests (lane walkers and those standing about, not the seated) get a physical body inside
// CROWD_WARM, up to crowdMax; inside CROWD_RANGE, once that body is walking with them, the instance is swapped
// for a CPU-skinned figure of the same type (people/guestBody.js, pooled) on the body. The crowd logic keeps
// steering: walkers follow their lane point, the others stand where they were put; their clips (phone,
// drink, chat, clap) play over the upper body.
//
// The guest's body: core/player.js keeps the position, camera and controls. While the guest stands or moves
// slower than PLAYER_MAX and nothing holds them, the body is a physical guest that walks after the player's
// position on a short leash; knocked over, the guest's feet stay with the body until it is up again.
//
// Bumps: walking into a physical mascot or guest pushes their torso, harder the faster the guest closes in.
//
// ?physics=0 turns all of it off, ?physics=1 on (the default). Nothing is fetched before the park is entered.
import * as THREE from 'three';
import { OFF_DOWN, OFF_UP, OFF_VEL, STRIDE } from './physics.js';
import { rigActor, rigGuest, rigVrm } from './retarget.js';
import { createGuestBody } from '../people/guestBody.js';
import { isTouch } from '../core/touch.js';

const FADE = 0.3;              // seconds between clips and physics
const MIN_ON = 2;              // seconds a mascot stays physical before a soft reason (speed) hands her back
const SETTLE = 1;              // seconds a character must stay eligible before it becomes physical again
const MASCOT_RANGE = 60;       // metres from the guest (she lets go at MASCOT_KEEP)
const MASCOT_KEEP = 66;
const MASCOT_MAX = 2.9;        // m/s the mascot controller reaches upright (about 2.85 measured); faster for OVER_TIME: clips
const OVER_TIME = 0.6;
const CROWD_RANGE = 40;        // metres: a warm body is shown inside this
const CROWD_WARM = 44;         // ... and simulated (hidden, the instance drawn) inside this
const CROWD_MAX = 2.3;
const PLAYER_MAX = 2.3;
const PLAYER_DRIFT = 0.8;      // metres between the body and the guest's position before the body lets go,
const PLAYER_LAG = 1.3;        // ... and while the guest walks (and a second after): the body starts slower
const LEASH = 0.3;             // metres of lag the body may have before it is drawn after the guest
const LEASH_RATE = 5;          // of the lag beyond LEASH taken up per second
const FEET_SPEED = 5;          // m/s the guest's feet follow a knocked-about body
const STEP_MAX = 0.35;         // metres of ground change in one frame that no walker makes: hand back
const SHOW_SHOT = 12;          // seconds: a gesture held longer than this is a show's
const BUSY = new Set(['hold', 'held']);
const RADIUS = 0.45;           // walker radius for world.walk (as modules/mascots.js)
// crowd: per device, how many guests and how many bodies in all (mascots and the guest's own included)
const CAPS = { desktop: [22, 32], low: [10, 32], touch: [6, 14] };
const STAND_ROLES = new Set(['chat', 'queue', 'fan', 'audience']);
const LOOP_CLIPS = new Set(['idle', 'walk_f', 'walk_m']);

const _p = new THREE.Vector3();
const _q = new THREE.Vector3();
const _quat = new THREE.Quaternion();
const _feet = new THREE.Vector3();

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const flat = (ax, az, bx, bz) => Math.hypot(ax - bx, az - bz);

let ctx = null;
let phys = null;
let loading = false;
let enabled = true;
let maxBodies = 32;
let crowdMax = 22;
let alive = 0;
let state = null;
let selectTimer = 0;
const mascots = new Map();     // mascot record -> character
const crowd = new Map();       // crowd guest -> character
const pool = new Map();        // figure type -> spare crowd figures (null: the type cannot be built)
const building = new Set();    // figure types with a figure being built
let player = null;
const playerPrev = new THREE.Vector3();
const playerVel = { x: 0, z: 0 };
let piloting = null;           // the autopilot function set while the guest's body is down

// ---------------------------------------------------------------- one physical character

function character(kind, extra) {
  return {
    kind, id: 0, rig: null, buf: new Float32Array(STRIDE), have: false, on: false, pending: false,
    px: 0, pz: 0, yaw: 0, speed: 0, down: false, ground: 0, sentGround: NaN, sentSpeed: -1, sentYaw: 0,
    ok: 0, onFor: 0, slow: 0, kick: 0, bump: 0, wantSpeed: 0, wantYaw: null, moved: 0, last: new THREE.Vector3(),
    ...extra,
  };
}

function spawn(c, pos, yaw) {
  if (alive >= maxBodies) return false;
  c.id = phys.spawn(c.kind, { pos: [pos.x, pos.y, pos.z], yaw });
  alive++;
  c.have = false;
  c.ground = c.sentGround = pos.y;
  c.sentSpeed = -1;
  c.slow = c.kick = 0;
  c.px = pos.x; c.pz = pos.z; c.yaw = yaw;
  return true;
}

function drop(c) {
  if (!c.id) return;
  phys.despawn(c.id);
  alive--;
  c.id = 0;
  c.have = false;
}

function reset(c, pos, yaw) {
  phys.reset(c.id, [pos.x, pos.y, pos.z], yaw);
  c.ground = c.sentGround = pos.y;
  c.sentSpeed = -1;
  c.have = false; // wait for a step that has it there
  c.px = pos.x; c.pz = pos.z; c.yaw = yaw;
}

/** Copy this frame's row; false while the body has no row yet. */
function read(c) {
  const r = c.id ? state.row(c.id) : -1;
  if (r < 0) return false;
  const o = r * STRIDE;
  const d = state.data;
  for (let i = 0; i < STRIDE; i++) c.buf[i] = d[o + i];
  const b = c.buf;
  c.px = b[0]; c.pz = b[2];
  c.down = b[OFF_DOWN] > 0 || b[OFF_UP] > 0;
  // pelvis heading (its +X); kept when the pelvis points up or down
  _p.set(1, 0, 0).applyQuaternion(_quat.fromArray(b, 3));
  if (_p.x * _p.x + _p.z * _p.z > 0.09) c.yaw = Math.atan2(_p.x, _p.z);
  c.speed = Math.hypot(b[OFF_VEL], b[OFF_VEL + 2]);
  c.have = true;
  return true;
}

function command(c, speed, yaw, dt) {
  // about one in seven guests started from standing keeps a slow shuffle or does not start: a short hurry fixes it
  if (speed > 0.6 && !c.down && c.speed < 0.45) c.slow += dt; else c.slow = 0;
  if (c.slow > 1.2) { c.kick = 0.35; c.slow = 0; }
  if (c.kick > 0) { c.kick -= dt; speed = 2.5; }
  if (Math.abs(speed - c.sentSpeed) < 0.04 && Math.abs(wrap(yaw - c.sentYaw)) < 0.03) return;
  phys.command(c.id, { speed, yaw });
  c.sentSpeed = speed;
  c.sentYaw = yaw;
}

/** The character's ground plane; a change of more than 5 cm (a step) carries it up or down with it. */
function setGround(c, h) {
  c.ground = h;
  if (Math.abs(h - c.sentGround) < 0.01) return;
  phys.setGround(c.id, h);
  c.sentGround = h;
}

/**
 * Where the pelvis went, as a walker would get there from c.last (walls, ledges, water, steps up and down):
 * moves `safe` there (y on the ground) and nudges a body that went where a walker cannot back to it.
 * False when it is too far off to nudge.
 */
function keepOut(c, safe) {
  safe.copy(c.last);
  const w = ctx.world;
  if (w.walk) w.walk(safe, c.px - safe.x, c.pz - safe.z, RADIUS);
  else { safe.x = c.px; safe.z = c.pz; }
  const err = flat(safe.x, safe.z, c.px, c.pz);
  if (err > 0.6) return false;
  if (err > 0.04) {
    phys.teleport(c.id, [safe.x, safe.y, safe.z], c.yaw);
    c.px = safe.x; c.pz = safe.z;
  }
  return true;
}

// ---------------------------------------------------------------- mascots

function mascotRig(m, c) {
  if (c.rig || c.never) return c.rig;
  try {
    const a = m.actor;
    if (a.vrm) c.rig = rigVrm(a, 'mascot');
    else if (a.holder && !a.standin) c.rig = rigActor(a, 'mascot');
    else throw new Error('no skeleton');
    const rig = c.rig;
    // first and early: before her head turns to look (people/actor.js), and under the hold layers
    a.layers.unshift({ early: true, restore: () => rig.restore(), apply: (dt) => rig.apply(dt) });
    rig.set(c.buf, 0, OFF_DOWN);
  } catch (e) {
    c.never = true;
    console.warn(`[physics] ${m.id} stays on her clips:`, e.message);
  }
  return c.rig;
}

function mascotFor(m) {
  let c = mascots.get(m);
  if (!c) {
    c = character('mascot', { m, fast: 0, over: 0 });
    // called by modules/mascots.js walk(): true when the body takes the step
    c.steer = (ux, uz, len, speed, dt) => {
      if (!c.on) return false;
      // a little faster than the controller walks well is fine for a moment; longer, the clips catch up
      c.over = speed > MASCOT_MAX ? c.over + dt : 0;
      if (c.over > OVER_TIME && c.onFor > MIN_ON) { c.fast = 1.2; return false; }
      if (c.pending) { m.stuck = 0; return true; }
      // round whatever is in the way, as world.walk would slide her
      _q.copy(m.pos);
      let yaw = Math.atan2(ux, uz);
      if (ctx.world.walk) {
        ctx.world.walk(_q, ux * 0.6, uz * 0.6, RADIUS);
        if (flat(_q.x, _q.z, m.pos.x, m.pos.z) > 0.2) yaw = Math.atan2(_q.x - m.pos.x, _q.z - m.pos.z);
      }
      c.wantSpeed = Math.min(speed, MASCOT_MAX, 0.45 + len * 1.2);
      c.wantYaw = yaw;
      if (c.down) m.stuck = 0;
      else m.stuck = c.moved < Math.min(speed, MASCOT_MAX) * dt * 0.35 ? m.stuck + dt : Math.max(0, m.stuck - dt);
      return true;
    };
    m.phys = c;
    mascots.set(m, c);
  }
  return c;
}

// c.why: the last reason she was on her clips (console debugging)
function mascotEligible(m, c, p) {
  if (c.never || !ctx.started) return !(c.why = 'never');
  if (c.fast > 0) return !(c.why = 'fast');
  const range = c.on ? MASCOT_KEEP : MASCOT_RANGE;
  if (flat(p.x, p.z, m.pos.x, m.pos.z) > range || Math.abs(p.y - m.pos.y) > 8) return !(c.why = 'far');
  if (BUSY.has(m.state)) return !(c.why = 'hold');
  if (m.actor.anim === 'sit') return !(c.why = 'sit');
  if (m.actor.shot && m.actor.shot.left > SHOW_SHOT) return !(c.why = 'show');
  if (ctx.rides?.active) return !(c.why = 'ride');
  if (!m.actor.vrm && !m.actor.holder) return !(c.why = 'unloaded');
  return true;
}

function stopMascot(m, c) {
  c.on = false;
  c.pending = false;
  c.ok = 0;
  c.rig?.fadeTo(0, FADE);
  if (c.have) m.yaw = c.yaw;
}

function updateMascot(m, dt, p) {
  const c = mascotFor(m);
  c.fast -= dt;
  c.bump -= dt;
  const want = mascotEligible(m, c, p);
  c.ok = want ? c.ok + dt : 0;
  // a gesture (a wave, a dance, her lines): the clip's upper body over her own legs
  if (c.rig) {
    c.rig.upperTo(m.actor.shot ? 1 : 0, 0.3);
    // out of view her actor is not posed, so nothing eases the rig: it is where it is going
    if (c.rig.runs === c.runs) { c.rig.weight = c.rig.target; c.rig.upper = c.rig.upperTarget; }
    c.runs = c.rig.runs;
  }
  if (c.id) read(c);

  if (!c.on) {
    if (c.id) {
      // a body left behind (she walks on her clips, a hold took her): let it go; standing still, it waits for her
      if (BUSY.has(m.state) || !c.have || flat(c.px, c.pz, m.pos.x, m.pos.z) > 0.5 || flat(p.x, p.z, m.pos.x, m.pos.z) > MASCOT_KEEP + 6) drop(c);
      else { command(c, 0, m.yaw, dt); setGround(c, m.pos.y); }
    }
    if (want && c.ok > SETTLE && mascotRig(m, c)) {
      if (!c.id) { if (!spawn(c, m.pos, m.yaw)) return; } else if (!c.have || flat(c.px, c.pz, m.pos.x, m.pos.z) > 0.3) reset(c, m.pos, m.yaw);
      c.on = true;
      c.pending = true;
      c.onFor = 0;
      c.over = 0;
      c.last.copy(m.pos);
    }
    return;
  }
  if (!want) { stopMascot(m, c); return; }
  c.onFor += dt;
  if (!c.have) { c.pending = true; return; }

  if (c.pending) {
    // the body is there once a step puts it where she stands
    if (flat(c.px, c.pz, m.pos.x, m.pos.z) > 0.5) { command(c, 0, m.yaw, dt); return; }
    c.pending = false;
    c.last.copy(m.pos);
    c.rig.fadeTo(1, FADE);
  }
  // something else moved her (teleport, rescue, a show's mark): the body starts again there
  if (flat(m.pos.x, m.pos.z, c.last.x, c.last.z) > 0.5) {
    reset(c, m.pos, m.yaw);
    c.rig.weight = 0;
    c.rig.fadeTo(0, 0);
    c.pending = true;
    c.last.copy(m.pos);
    return;
  }
  // her position follows the pelvis, where a walker could be; her ground goes up and down steps with her
  if (!keepOut(c, _p)) { m.pos.copy(_p); c.why = 'wall'; stopMascot(m, c); return; }
  c.moved = flat(_p.x, _p.z, c.last.x, c.last.z);
  if (Math.abs(_p.y - c.last.y) > STEP_MAX) { c.why = 'drop'; stopMascot(m, c); return; }
  m.pos.copy(_p);
  c.last.copy(_p);
  setGround(c, _p.y);
  c.rig.ground = c.ground;

  // steering asked for by last frame's walk(), else stand and face the way the brain wants
  if (c.wantYaw !== null) command(c, c.wantSpeed, c.wantYaw, dt);
  else command(c, 0, m.yaw, dt);
  c.wantYaw = null;
  c.wantSpeed = 0;
}

// ---------------------------------------------------------------- crowd

function buildFigure(type) {
  if (building.has(type) || pool.get(type) === null) return;
  building.add(type);
  const root = new THREE.Group();
  root.name = 'physics_guest';
  createGuestBody(ctx.world, root, { type, paint: false }).then((body) => {
    // the crowd's own material (modules/guests.js figureMaterial), tinted per guest
    const material = body.mesh.material;
    material.defines = {};
    material.roughness = 0.82;
    material.emissive.set('#140c1e');
    material.needsUpdate = true;
    body.mesh.castShadow = false; // the crowd has contact shadows (modules/guests.js), not shadow-map ones
    body.update(0);
    const rig = rigGuest(body, 'guest178');
    root.visible = false;
    ctx.scene.add(root);
    if (!pool.has(type)) pool.set(type, []);
    pool.get(type)?.push({ type, root, body, rig, scale0: rig.scale, hand: body.bones[10] });
  }).catch((e) => {
    console.warn('[physics] no crowd figure:', e.message);
    pool.set(type, null);
  }).finally(() => building.delete(type));
}

/** A spare figure of this type, or null (one is being built for next time). */
function figureFor(type) {
  const spare = pool.get(type);
  if (spare?.length) return spare.pop();
  buildFigure(type);
  return null;
}

/** A few figures of every type the crowd has, ahead of need, one at a time. */
async function warmFigures() {
  const types = new Map();
  for (const g of ctx.guests?.list || []) types.set(g.type, (types.get(g.type) || 0) + 1);
  const total = [...types.values()].reduce((a, b) => a + b, 0) || 1;
  for (const [type, n] of types) {
    const want = Math.min(crowdMax, Math.ceil((crowdMax * n) / total) + 1);
    while ((pool.get(type)?.length || 0) < want && pool.get(type) !== null) {
      buildFigure(type);
      while (building.has(type)) await new Promise((r) => setTimeout(r, 30));
    }
  }
}

function hideFigure(c) {
  const fig = c.fig;
  if (!fig) return;
  fig.root.visible = false;
  fig.rig.weight = 0;
  fig.rig.fadeTo(0, 0);
  pool.get(fig.type)?.push(fig);
  c.fig = null;
  c.g.phys = null;
  c.on = false;
}

function release(g, c) {
  hideFigure(c);
  drop(c);
  g.phys = null;
  crowd.delete(g);
}

function selectCrowd(p) {
  const list = ctx.guests?.list;
  if (!list) return;
  const caps = isTouch() ? CAPS.touch : ctx.post?.quality === 'low' ? CAPS.low : CAPS.desktop;
  crowdMax = caps[0];
  const near = [];
  for (const g of list) {
    if (g.kind !== 'walk' && !STAND_ROLES.has(g.role)) continue;
    const d = flat(g.x + g.ox, g.z + g.oz, p.x, p.z);
    const keep = crowd.has(g) ? CROWD_WARM + 4 : CROWD_WARM;
    if (d < keep && Math.abs(g.y - p.y) < 2) near.push([d, g]);
  }
  near.sort((a, b) => a[0] - b[0]);
  const chosen = new Set(near.slice(0, crowdMax).map((n) => n[1]));
  for (const [g, c] of crowd) if (!chosen.has(g)) c.leaving = true;
  if (ctx.rides?.active) return;
  // the mascots and the guest's own body come first
  let free = maxBodies - alive - (player?.id ? 0 : 1) - [...mascots.values()].filter((c) => !c.id && !c.never).length;
  for (const g of chosen) {
    if (crowd.has(g)) { crowd.get(g).leaving = false; continue; }
    if (free <= 0) break;
    _p.set(g.x + g.ox, g.y, g.z + g.oz);
    const c = character('guest', { g, fig: null, leaving: false, warm: 0 });
    if (!spawn(c, _p, g.yaw)) break;
    free--;
    c.last.copy(_p);
    crowd.set(g, c);
  }
}

/** Show the figure on the body, starting from the instance's own clip and place so nothing jumps. */
function showFigure(g, c) {
  const fig = figureFor(g.type);
  if (!fig) return;
  c.fig = fig;
  c.on = true;
  g.phys = c;
  fig.rig.set(c.buf, 0, OFF_DOWN);
  fig.body.mesh.material.color.copy(g.tint);
  fig.root.scale.setScalar(g.scale);
  fig.rig.scale = fig.scale0 * g.scale;
  fig.root.position.set(g.x + g.ox, g.y + 0.02, g.z + g.oz);
  fig.root.rotation.y = g.yaw;
  fig.body.play(g.clip, { fade: 0, restart: true, time: g.t });
  fig.rig.weight = 0;
  fig.rig.fadeTo(1, 0.4);
  fig.root.visible = true;
}

function updateGuest(g, c, dt, p) {
  c.bump -= dt;
  read(c);
  const fig = c.fig;
  const tx = g.x + g.ox, tz = g.z + g.oz;
  const gesture = !LOOP_CLIPS.has(g.clip) && g.clip !== 'shift';
  const near = flat(tx, tz, p.x, p.z) < CROWD_RANGE && !c.leaving;

  if (fig && (!near || c.out)) {
    // back to the instance: fade to its clip, at its place, then swap
    c.out = true;
    fig.rig.fadeTo(0, 0.4);
    if (fig.rig.weight <= 0) { hideFigure(c); c.out = false; } else {
      const k = Math.min(1, dt * 6);
      fig.root.position.x += (tx - fig.root.position.x) * k;
      fig.root.position.z += (tz - fig.root.position.z) * k;
      fig.root.rotation.y += wrap(g.yaw - fig.root.rotation.y) * k;
      fig.body.play(g.clip, { fade: 0, restart: true, time: g.t });
      fig.body.update(dt);
      fig.rig.apply(dt);
    }
  }
  if (c.leaving && !c.fig) { release(g, c); return; }
  if (!c.have) return;

  // the body follows where the crowd logic puts the guest, over steps and round walls
  if (!keepOut(c, _p) || Math.abs(_p.y - c.last.y) > STEP_MAX) {
    reset(c, _q.set(tx, g.y, tz), g.yaw);
    c.last.copy(_q);
    c.warm = 0;
    if (c.fig) c.out = true;
    return;
  }
  c.moved = flat(_p.x, _p.z, c.last.x, c.last.z);
  c.last.copy(_p);
  setGround(c, _p.y);

  const dx = tx - c.px, dz = tz - c.pz;
  const dist = Math.hypot(dx, dz);
  // bumped or knocked over: the lane waits for them to find their feet, however far they went
  c.hit = c.down ? Math.max(c.hit || 0, 1.5) : (c.hit || 0) - dt;
  if (c.hit > 0) g.pause = Math.max(g.pause, 0.4);
  if (c.down) {
    command(c, 0, c.yaw, dt);
  } else if (dist > (c.hit > 0 ? 8 : 2.5)) {
    // fell too far behind: start again where the guest is (behind the instance unless shown)
    if (c.fig) c.out = true;
    else { reset(c, _q.set(tx, g.y, tz), g.yaw); c.last.copy(_q); c.warm = 0; return; }
  } else {
    const lane = g.kind === 'walk' && g.pause <= 0 ? g.speed : 0;
    const fx = Math.sin(g.yaw), fz = Math.cos(g.yaw);
    if (lane > 0.1) {
      const along = dx * fx + dz * fz;
      command(c, Math.max(0, Math.min(CROWD_MAX, lane + along * 1.2)), Math.atan2(dx + fx * 0.8, dz + fz * 0.8), dt);
    } else if (dist > 0.4) command(c, Math.min(1, dist), Math.atan2(dx, dz), dt);
    else command(c, 0, g.yaw, dt);
  }
  // warm: walking with the guest, close to where the instance is drawn
  c.warm = dist < 0.6 && !c.down ? c.warm + dt : 0;
  if (!c.fig && near && c.warm > 0.8) showFigure(g, c);
  if (!c.fig || c.out) return;

  const f = c.fig;
  f.rig.ground = c.ground;
  f.rig.upperTo(gesture ? 1 : 0, 0.3);
  f.root.position.set(c.px, c.ground, c.pz);
  f.root.rotation.y = c.yaw;
  if (gesture || LOOP_CLIPS.has(g.clip) && g.kind !== 'walk') f.body.play(g.clip, { fade: 0.3 });
  else f.body.locomote(c.speed, dt);
  f.body.update(dt);
  f.rig.apply(dt);
  f.root.updateMatrixWorld(true); // the hand, for a cup or a phone (modules/guests.js)
}

// ---------------------------------------------------------------- the guest's own body

function updatePlayer(dt) {
  const pl = ctx.player;
  const body = pl.body;
  if (!body) return;
  if (!player) {
    player = character('guest', { rig: null });
    try {
      player.rig = rigGuest(body, 'guest178');
      player.rig.set(player.buf, 0, OFF_DOWN);
    } catch (e) {
      player.never = true;
      console.warn('[physics] the guest keeps the clips:', e.message);
    }
  }
  const c = player;
  if (c.never) return;
  const locked = pl.isLocked() || !!ctx.holds?.active || !!ctx.rides?.active || !!ctx.photo?.active;
  if (locked) {
    // holds pose the body themselves: no fade
    if (c.on || c.id) { c.on = false; c.pending = false; drop(c); }
    c.rig.weight = 0;
    c.rig.fadeTo(0, 0);
    c.ok = 0;
    freeFeet();
    return;
  }
  const p = pl.position;
  // the body starts again only while the guest stands still (it starts from standing)
  const want = ctx.started && pl.speed < (c.on ? PLAYER_MAX + 0.1 : 0.5);
  c.ok = want ? c.ok + dt : 0;
  c.slack = pl.speed > 0.3 ? 1 : (c.slack || 0) - dt;
  if (c.id) read(c);
  // shoved (moving much faster than it was asked to) or down: the body is left to fall or find its feet,
  // and the guest's feet follow it, until it has stood for a moment
  if (c.on && c.have && !c.pending && c.speed > Math.max(pl.speed, c.sentSpeed) + 1.8) c.hit = 1.5;
  c.hit = c.on && c.down ? Math.max(c.hit || 0, 1) : (c.hit || 0) - dt;
  const shoved = c.on && c.hit > 0 && flat(c.px, c.pz, p.x, p.z) < 6;

  const drift = c.slack > 0 ? PLAYER_LAG : PLAYER_DRIFT;
  if (c.on && !shoved && (!want || (c.have && !c.pending && flat(c.px, c.pz, p.x, p.z) > drift))) {
    c.on = false;
    c.pending = false;
    c.ok = 0;
    c.rig.fadeTo(0, FADE);
  }
  if (!c.on) {
    if (c.id && (!c.have || flat(c.px, c.pz, p.x, p.z) > 0.3)) drop(c);
    if (want && c.ok > 0.5) {
      if (!c.id) { if (!spawn(c, p, pl.heading)) return; } else reset(c, p, pl.heading);
      c.on = true;
      c.pending = true;
    }
    if (c.rig.weight > 0) c.rig.apply(dt);
    freeFeet();
    return;
  }
  if (!c.have) return;
  if (c.pending) {
    if (flat(c.px, c.pz, p.x, p.z) > 0.5) return;
    c.pending = false;
    c.rig.fadeTo(1, FADE);
  }
  const g = ctx.world.ground ? ctx.world.ground(c.px, c.pz, p.y) : p.y;
  setGround(c, g);
  c.rig.ground = c.ground;
  const dx = p.x - c.px, dz = p.z - c.pz;
  const dist = Math.hypot(dx, dz);
  if (shoved) {
    command(c, 0, c.yaw, dt);
    // knocked about: the guest's feet go where the body is, and the guest gets up where it fell
    if (!pl.autopilot) {
      // after the pelvis no faster than FEET_SPEED, so the camera does not jump with a flung body
      _feet.copy(p);
      piloting = (step) => {
        const fx = c.px - _feet.x, fz = c.pz - _feet.z;
        const d = Math.hypot(fx, fz);
        const k = d > 1e-4 ? Math.min(1, (FEET_SPEED * (step || 0)) / d) : 0;
        return _feet.set(_feet.x + fx * k, c.ground, _feet.z + fz * k);
      };
      pl.autopilot = piloting;
    }
  } else {
    freeFeet();
    // a body starting from standing is slower than the guest: draw it along on a short leash
    if (dist > LEASH) {
      const k = Math.min(1, LEASH_RATE * dt) * (dist - LEASH) / dist;
      c.px += dx * k;
      c.pz += dz * k;
      phys.teleport(c.id, [c.px, c.ground, c.pz], c.yaw);
    }
    // after a point a little ahead of the guest, at the guest's speed plus what closes the gap
    const lx = dx + playerVel.x * 0.4, lz = dz + playerVel.z * 0.4;
    const speed = dist < 0.12 && pl.speed < 0.2 ? 0 : Math.min(PLAYER_MAX, pl.speed + dist * 2.5);
    command(c, speed, Math.hypot(lx, lz) > 0.25 ? Math.atan2(lx, lz) : pl.heading, dt);
  }
  c.rig.apply(dt);
}

function freeFeet() {
  if (piloting && ctx.player.autopilot === piloting) ctx.player.autopilot = null;
  piloting = null;
}

// ---------------------------------------------------------------- bumps

function bumps(dt) {
  const p = ctx.player.position;
  if (dt > 0) {
    playerVel.x = (p.x - playerPrev.x) / dt;
    playerVel.z = (p.z - playerPrev.z) / dt;
  }
  playerPrev.copy(p);
  if (ctx.player.isLocked()) return;
  const hit = (c, scale) => {
    if (!c.on || c.pending || !c.have || c.bump > 0 || !c.id) return;
    const dx = c.px - p.x, dz = c.pz - p.z;
    const d = Math.hypot(dx, dz);
    if (d > 0.8 || d < 1e-3) return;
    const closing = (playerVel.x * dx + playerVel.z * dz) / d;
    if (closing < 0.8) return;
    // a brisk walk-in makes a guest stumble, a run-in can knock them over (impulse at the torso, N s)
    const j = 2.8 * Math.pow(closing, 2.4) * scale;
    phys.impulse(c.id, 'torso', [(dx / d) * j, 0, (dz / d) * j]);
    c.bump = 0.6;
    c.hit = 3;
  };
  for (const c of mascots.values()) hit(c, 0.12);
  for (const c of crowd.values()) if (c.fig && !c.out) hit(c, 1);
}

// ---------------------------------------------------------------- loading

async function start() {
  if (loading || phys) return;
  loading = true;
  const caps = isTouch() ? CAPS.touch : CAPS.desktop;
  maxBodies = caps[1];
  crowdMax = isTouch() ? caps[0] : ctx.post?.quality === 'low' ? CAPS.low[0] : caps[0];
  try {
    const { createPhysics } = await import('./physics.js');
    phys = await createPhysics({ maxBodies });
    ctx.physics.ready = true;
    warmFigures();
  } catch (e) {
    console.warn('[physics] characters stay on their clips:', e?.message || e);
    enabled = false;
  }
}

export default {
  id: 'physics',

  init(c) {
    ctx = c;
    const flag = new URLSearchParams(location.search).get('physics');
    enabled = flag !== '0';
    ctx.physics = {
      ready: false,
      get enabled() { return enabled; },
      get bodies() { return alive; },
      get stats() { return phys?.stats || null; },
      list: () => ({
        mascots: [...mascots.values()].filter((x) => x.on).map((x) => x.m.id),
        crowd: [...crowd.values()].filter((x) => x.on).length,
        warm: crowd.size,
        player: !!player?.on,
      }),
      debug: { mascots, crowd, get player() { return player; }, get phys() { return phys; } }, // console debugging
    };
    if (!enabled) return;
    ctx.bus.on('park:ready', () => { start(); });
  },

  update(dt) {
    if (!phys || !enabled) return;
    // the physics clock stops while the game is paused or the tab is hidden
    if (ctx.pause?.active || document.hidden) return;
    state = phys.frame(performance.now());
    const p = ctx.player.position;
    const list = ctx.mascots?.list?.() || [];
    for (let i = 0; i < list.length; i++) updateMascot(list[i], dt, p);
    if ((selectTimer -= dt) <= 0) { selectTimer = 0.5; selectCrowd(p); }
    for (const [g, c] of crowd) updateGuest(g, c, dt, p);
    updatePlayer(dt);
    bumps(dt);
  },
};
