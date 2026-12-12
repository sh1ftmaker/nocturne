// Physical characters in the park: which mascots, crowd guests and the guest's own body are simulated by the
// trained controllers (physics.js), how the game's own logic steers them, and the hand-back to the clips.
// Loaded by main.js as a module that updates before the mascots and the crowd; publishes ctx.physics.
//
// Mascots inside MASCOT_RANGE of the guest are in the trained controller's hands, balancing, whenever they are
// on the ground: standing, walking, running, talking, gesturing, holding the guest, in view or not.
// modules/mascots.js walk() hands the direction and speed to steer() instead of moving her, and her position
// follows the pelvis, checked against world.walk so she cannot go through walls or off ledges. Where a hold moves
// her along itself (holds/engine.js), her body keeps up with that instead (follow). Faster than MASCOT_MAX she is
// carried along for the rest of the speed (phys.glide). A gesture plays over her upper body (retarget.js upperTo)
// and her simulated arms are told to do the same (phys.arms), so the balance has to cope with them.
// Rides, long shows and sitting have her on the clips.
//
// Crowd: the nearest guests (lane walkers and those standing about, not the seated) get a physical body inside
// CROWD_WARM, up to crowdMax; inside CROWD_RANGE, once that body is walking with them, the instance is swapped
// for a CPU-skinned figure of the same type (people/guestBody.js, pooled) on the body. The crowd logic keeps
// steering: walkers follow their lane point, the others stand where they were put; their clips (phone,
// drink, chat, clap) play over the upper body.
//
// The guest's body: core/player.js reads the controls and keeps the camera; the walking is done by this body
// (player.legs), the crowd's controller in a body that shoulders through (worker.js HERO, TRIP). It is never on
// the clips while it is on its feet: what it trips over it trips over, and while it is down or getting up the
// controls wait. The guest's position is where the body has got to, as a walker would get there. Speed the
// controller does not have is glide. Only a hold that has seized the guest, a ride and the photo mode pose the
// body themselves.
//
// ?physics=0 turns all of it off, ?physics=1 on (the default). Nothing is fetched before the park is entered.
import * as THREE from 'three';
import { OFF_DOWN, OFF_UP, OFF_VEL, STRIDE } from './physics.js';
import { rigActor, rigGuest, rigVrm } from './retarget.js';
import { createGuestBody } from '../people/guestBody.js';
import { isTouch } from '../core/touch.js';
import { CARE, SAFE } from '../core/phone.js';

const FADE = 0.3;              // seconds between clips and physics
const SETTLE = 0.4;            // seconds a character must stay eligible before it becomes physical again
const MASCOT_RANGE = 60;       // metres from the guest (she lets go at MASCOT_KEEP)
const MASCOT_KEEP = 66;
const MASCOT_MAX = 2.9;        // m/s the mascot controller reaches upright (about 2.85 measured); the rest is glide
const CROWD_RANGE = 40;        // metres: a warm body is shown inside this
const CROWD_WARM = 44;         // ... and simulated (hidden, the instance drawn) inside this
const CROWD_MAX = 2.3;
const GLIDE_UP = 9;            // m/s^2 the glide builds up with
const GLIDE_DOWN = 18;         // ... and goes away with
const GLIDE_MAX = 4.6;         // m/s of it along the way wanted
const PLAYER_RADIUS = 0.4;     // as core/player.js
const DOWN_MAX = 7;            // seconds the guest may lie about before being stood up (it would block the game)
const STEP_MAX = 0.35;         // metres of ground change in one frame that no walker makes: hand back
const SHOW_SHOT = 12;          // seconds: a gesture held longer than this is a show's
const BUSY = new Set(['hold', 'held']);
const RADIUS = 0.45;           // walker radius for world.walk (as modules/mascots.js)
// crowd: per device, how many guests and how many bodies in all (mascots and the guest's own included)
const CAPS = { desktop: [22, 32], low: [10, 32], touch: [10, 22], care: [4, 14] }; // (nine mascots and the guest take ten of the bodies)
const touchCaps = () => (CARE ? CAPS.care : CAPS.touch);
const STAND_ROLES = new Set(['chat', 'queue', 'fan', 'audience']);
const LOOP_CLIPS = new Set(['idle', 'walk_f', 'walk_m']);

const _p = new THREE.Vector3();
const _q = new THREE.Vector3();
const _quat = new THREE.Quaternion();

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
let framed = false;            // this tick's state has been taken (the guest's body needs it before the modules run)

// ---------------------------------------------------------------- one physical character

function character(kind, extra) {
  return {
    kind, id: 0, rig: null, buf: new Float32Array(STRIDE), have: false, on: false, pending: false,
    px: 0, pz: 0, yaw: 0, speed: 0, down: false, ground: 0, fx: 0, fz: 0, gx: 0, gz: 0, sentGx: 0, sentGz: 0, sentGround: NaN, sentSpeed: -1, sentYaw: 0,
    ok: 0, onFor: 0, slow: 0, kick: 0, wantSpeed: 0, wantYaw: null, moved: 0, last: new THREE.Vector3(),
    ...extra,
  };
}

function spawn(c, pos, yaw) {
  if (alive >= maxBodies) return false;
  c.id = phys.spawn(c.kind, { pos: [pos.x, pos.y, pos.z], yaw, hero: c === player });
  alive++;
  c.have = false;
  c.ground = c.sentGround = pos.y;
  c.sentSpeed = -1;
  c.slow = c.kick = 0;
  c.gx = c.gz = c.sentGx = c.sentGz = c.fx = c.fz = 0;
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
  c.gx = c.gz = c.sentGx = c.sentGz = c.fx = c.fz = 0;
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

/** The character's ground plane; it goes up and down with it. */
function setGround(c, h) {
  c.ground = h;
  if (Math.abs(h - c.sentGround) < 0.01) return;
  phys.setGround(c.id, h);
  c.sentGround = h;
}

/** Ease the glide to (x, z) m/s and add what brings the body back from where a walker cannot be (keepOut). */
function glide(c, x, z, dt, hurry = 1) {
  const dx = x - c.gx, dz = z - c.gz, d = Math.hypot(dx, dz);
  const step = (x * x + z * z > c.gx * c.gx + c.gz * c.gz ? GLIDE_UP : GLIDE_DOWN) * hurry * dt;
  const k = d > step ? step / d : 1;
  c.gx += dx * k; c.gz += dz * k;
  const gx = c.gx + c.fx, gz = c.gz + c.fz;
  if (Math.abs(gx - c.sentGx) < 0.03 && Math.abs(gz - c.sentGz) < 0.03 && (gx || gz || (!c.sentGx && !c.sentGz))) return;
  phys.glide(c.id, gx, gz);
  c.sentGx = gx; c.sentGz = gz;
}
/** The body's own speed, without the glide: [x, z]. */
const own = (c) => [c.buf[OFF_VEL] - c.sentGx, c.buf[OFF_VEL + 2] - c.sentGz];

/** Her (or a guest's) arms do what the clip's arms do while the upper body is the clip's. */
function arms(c, on, dt) {
  const rig = c.rig || c.fig?.rig;
  if (!on) { if (c.armsOn) { phys.arms(c.id, null); c.armsOn = false; rig.armsOut = null; } return; }
  if (!rig.armsOut) { rig.armsOut = c.arms || (c.arms = new Float32Array(8)); c.armsT = 0; return; } // read by the next apply()
  if ((c.armsT -= dt) > 0) return;
  c.armsT = 1 / 30;
  phys.arms(c.id, c.arms);
  c.armsOn = true;
}

/**
 * Where the pelvis went, as a walker would get there from c.last (walls, ledges, water, steps up and down):
 * moves `safe` there (y on the ground) and has a body that went where a walker cannot glide back to it.
 * False when it is too far off for that.
 */
function keepOut(c, safe, radius = RADIUS) {
  safe.copy(c.last);
  const w = ctx.world;
  const dx = c.px - safe.x, dz = c.pz - safe.z;
  if (w.walk) {
    const n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / 0.18));
    for (let i = 0; i < n; i++) w.walk(safe, dx / n, dz / n, radius);
  } else { safe.x = c.px; safe.z = c.pz; }
  const ex = safe.x - c.px, ez = safe.z - c.pz, err = Math.hypot(ex, ez);
  const k = err > 0.04 ? 7 : 0;
  c.fx = ex * k; c.fz = ez * k;
  return err <= 0.9;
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
    c = character('mascot', { m, at: new THREE.Vector3(), vx: 0, vz: 0 });
    // called by modules/mascots.js walk(): true when the body takes the step
    c.steer = (ux, uz, len, speed, dt) => {
      if (!c.on) return false;
      if (c.pending) { m.stuck = 0; return true; }
      // round whatever is in the way, as world.walk would slide her
      _q.copy(m.pos);
      let yaw = Math.atan2(ux, uz);
      if (ctx.world.walk) {
        ctx.world.walk(_q, ux * 0.6, uz * 0.6, RADIUS);
        if (flat(_q.x, _q.z, m.pos.x, m.pos.z) > 0.2) yaw = Math.atan2(_q.x - m.pos.x, _q.z - m.pos.z);
      }
      c.wantSpeed = Math.min(speed, 0.45 + len * 1.6);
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
  if (m.crew && !m.crew.physical(m)) return !(c.why = 'crew'); // only so many of a crew at once (people/crew.js)
  const range = c.on ? MASCOT_KEEP : MASCOT_RANGE;
  if (flat(p.x, p.z, m.pos.x, m.pos.z) > range || Math.abs(p.y - m.pos.y) > 8) return !(c.why = 'far');
  if (m.root.rotation.z || m.root.rotation.x) return !(c.why = 'tilted'); // lying or leaning in a hold's own way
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
  const want = mascotEligible(m, c, p);
  c.ok = want ? c.ok + dt : 0;
  // a gesture (a wave, a dance, her lines): the clip's upper body over her own legs
  if (c.rig) {
    c.rig.upperTo(m.actor.shot || BUSY.has(m.state) ? 1 : 0, 0.3);
    // out of view her actor is not posed, so nothing eases the rig: it is where it is going
    if (c.rig.runs === c.runs) { c.rig.weight = c.rig.target; c.rig.upper = c.rig.upperTarget; }
    c.runs = c.rig.runs;
  }
  if (c.id) read(c);

  if (!c.on) {
    if (c.id) {
      // a body left behind (she walks on her clips, a hold took her): let it go; standing still, it waits for her
      if (!c.have || flat(c.px, c.pz, m.pos.x, m.pos.z) > 0.5 || flat(p.x, p.z, m.pos.x, m.pos.z) > MASCOT_KEEP + 6) drop(c);
      else { command(c, 0, m.yaw, dt); setGround(c, m.pos.y); }
    }
    if (want && c.ok > SETTLE && mascotRig(m, c)) {
      if (!c.id) { if (!spawn(c, m.pos, m.yaw)) return; } else if (!c.have || flat(c.px, c.pz, m.pos.x, m.pos.z) > 0.3) reset(c, m.pos, m.yaw);
      c.on = true;
      c.pending = true;
      c.onFor = 0;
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
    c.pending = true;
    c.last.copy(m.pos);
    return;
  }
  arms(c, !!m.actor.shot && !c.down, dt);
  if (BUSY.has(m.state) && c.wantYaw === null) { follow(m, c, dt); return; }
  // her position follows the pelvis, where a walker could be; her ground goes up and down steps with her
  if (!keepOut(c, _p) || Math.abs(_p.y - c.last.y) > STEP_MAX * 3) { reset(c, c.last, m.yaw); c.pending = true; return; }
  c.moved = flat(_p.x, _p.z, c.last.x, c.last.z);
  m.pos.copy(_p);
  c.last.copy(_p);
  setGround(c, _p.y);
  c.rig.ground = c.ground;

  // steering asked for by last frame's walk(), else stand and face the way the brain wants
  let gx = 0, gz = 0;
  if (c.wantYaw !== null) {
    command(c, Math.min(c.wantSpeed, MASCOT_MAX), c.wantYaw, dt);
    if (c.wantSpeed > MASCOT_MAX && !c.down) {
      const [vx, vz] = own(c);
      const ux = Math.sin(c.wantYaw), uz = Math.cos(c.wantYaw), along = vx * ux + vz * uz;
      if (along > 1) { const g = Math.min(GLIDE_MAX, c.wantSpeed - along); gx = ux * g; gz = uz * g; }
    }
  } else command(c, 0, m.yaw, dt);
  glide(c, gx, gz, dt);
  c.at.copy(m.pos); c.vx = c.vz = 0;
  c.wantYaw = null;
  c.wantSpeed = 0;
}

/** A hold moves her along itself: the body walks where she is put, the glide makes up the rest. */
function follow(m, c, dt) {
  if (dt > 0) {
    const k = Math.min(1, dt * 8);
    c.vx += ((m.pos.x - c.at.x) / dt - c.vx) * k;
    c.vz += ((m.pos.z - c.at.z) / dt - c.vz) * k;
  }
  c.at.copy(m.pos);
  c.last.copy(m.pos);
  setGround(c, m.pos.y);
  c.rig.ground = c.ground;
  c.fx = c.fz = 0;
  const v = Math.hypot(c.vx, c.vz);
  if (v > 0.4) command(c, Math.min(v, MASCOT_MAX), Math.atan2(c.vx, c.vz), dt);
  else command(c, 0, m.yaw, dt);
  const [ox, oz] = own(c);
  const far = v > 0.4 ? 8 : 4;
  let gx = (m.pos.x - c.px) * far, gz = (m.pos.z - c.pz) * far;
  if (v > 0.4) { gx += c.vx - ox; gz += c.vz - oz; }
  const g = Math.hypot(gx, gz);
  if (g > 7) { gx *= 7 / g; gz *= 7 / g; }
  glide(c, gx, gz, dt, 4);
  if (flat(m.pos.x, m.pos.z, c.px, c.pz) > 1.5) { reset(c, m.pos, m.yaw); c.pending = true; }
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
  const caps = isTouch() ? touchCaps() : ctx.post?.quality === 'low' ? CAPS.low : CAPS.desktop;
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
  let free = maxBodies - alive - (player?.id ? 0 : 1) - [...mascots.values()].filter((c) => !c.id && !c.never && !(c.m.crew && !c.m.crew.physical(c.m))).length;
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
  glide(c, 0, 0, dt);

  const dx = tx - c.px, dz = tz - c.pz;
  const dist = Math.hypot(dx, dz);
  // bumped (moving faster than they were asked to) or knocked over: the lane waits for them to find their
  // feet, however far they went
  if (c.fig && c.speed > Math.max(0, c.sentSpeed) + 1) c.hit = 3;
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

/** The worker's latest poses, once a tick, whoever needs them first. */
function takeFrame() {
  if (framed) return;
  framed = true;
  state = phys.frame(performance.now());
}

const taken = () => ctx.player.isLocked() || !!ctx.rides?.active || !!ctx.photo?.active;

const legs = {
  yaw: 0,
  low: 0,
  foot: [true, true],

  /** core/player.js: go this way at this speed. Moves the guest's position to where the body has got to. */
  walk(v, dt, { face }) {
    const c = player, p = ctx.player.position;
    if (!c || c.never || !phys || !enabled || ctx.pause?.active) return false;
    if (!c.id && !spawn(c, p, ctx.player.heading)) return false;
    if (!c.on) { c.on = true; c.pending = true; c.last.copy(p); c.downFor = 0; }
    takeFrame();
    // put somewhere else (a teleport, the end of a hold): the body starts again there
    if (flat(p.x, p.z, c.last.x, c.last.z) > 0.6) { reset(c, p, ctx.player.heading); c.pending = true; c.last.copy(p); }
    if (!read(c)) return false;
    if (c.pending) {
      if (flat(c.px, c.pz, p.x, p.z) > 0.8) { c.last.copy(p); return false; }
      c.pending = false;
      c.last.copy(p);
      c.rig.fadeTo(1, 0.2);
    }
    if (!keepOut(c, _p, PLAYER_RADIUS) || (c.downFor = c.down ? c.downFor + dt : 0) > DOWN_MAX) {
      reset(c, c.last, c.yaw);
      c.pending = true;
      return false;
    }
    p.copy(_p);
    c.last.copy(_p);
    setGround(c, _p.y);
    c.rig.ground = c.ground;
    this.yaw = c.yaw;
    this.low = c.down ? Math.max(0, Math.min(1, 1.25 - (c.buf[1] - c.ground) / 0.75)) : 0;

    // along a wall rather than into it
    let vx = v.x, vz = v.z, speed = Math.hypot(vx, vz);
    if (speed > 0.3) {
      const ahead = 0.15 + speed * 0.1;
      _q.copy(p);
      ctx.world.walk(_q, (vx / speed) * ahead, (vz / speed) * ahead, PLAYER_RADIUS);
      vx = (_q.x - p.x) * (speed / ahead); vz = (_q.z - p.z) * (speed / ahead);
      speed = Math.hypot(vx, vz);
    }
    let gx = 0, gz = 0;
    const [ox, oz] = own(c);
    if (c.down) command(c, 0, c.yaw, dt);
    else if (speed > 0.3) {
      command(c, speed, Math.atan2(vx, vz), dt);
      // what the legs do not do of it yet, or cannot
      const ux = vx / speed, uz = vz / speed;
      const along = Math.max(0, Math.min(GLIDE_MAX, speed - (ox * ux + oz * uz)));
      const side = Math.max(-1, Math.min(1, -(ox * uz - oz * ux) * 0.5));
      gx = ux * along + uz * side; gz = uz * along - ux * side;
    } else {
      command(c, 0, face ? Math.atan2(face.x - p.x, face.z - p.z) : c.yaw, dt);
      gx = -ox * 0.4; gz = -oz * 0.4; // stopping
    }
    glide(c, gx, gz, dt);
    return true;
  },

  /** After the clips: the body's pose over the skeleton. True when a foot comes down. */
  pose(dt) {
    const c = player;
    const busy = ctx.player.body.gesture && !c.down;
    c.rig.upperTo(busy ? 1 : 0, 0.2);
    arms(c, busy, dt);
    c.rig.apply(dt);
    let step = false;
    for (let i = 0; i < 2; i++) {
      const on = c.buf[(i ? 14 : 11) * 7 + 1] - c.ground < 0.11;
      if (on && !this.foot[i]) step = true;
      this.foot[i] = on;
    }
    return step && c.speed > 0.4;
  },
};

function updatePlayer() {
  const pl = ctx.player;
  if (!pl.body || !ctx.started) return;
  if (!player) {
    player = character('guest', { rig: null, downFor: 0 });
    try {
      player.rig = rigGuest(pl.body, 'guest178');
      player.rig.set(player.buf, 0, OFF_DOWN);
      pl.legs = legs;
    } catch (e) {
      player.never = true;
      console.warn('[physics] the guest has no body:', e.message);
    }
  }
  // somebody else poses the body
  if (player.on && taken()) {
    player.on = false;
    drop(player);
    player.armsOn = false;
    player.rig.armsOut = null;
    player.rig.weight = 0;
    player.rig.fadeTo(0, 0);
  }
}

// ---------------------------------------------------------------- loading

async function start() {
  if (loading || phys) return;
  loading = true;
  const caps = isTouch() ? touchCaps() : CAPS.desktop;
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
    enabled = flag !== '0' && !(SAFE && flag !== '1');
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
    const had = framed;
    framed = false;
    // the physics clock stops while the game is paused or the tab is hidden
    if (ctx.pause?.active || document.hidden) return;
    if (!had) { takeFrame(); framed = false; }
    const p = ctx.player.position;
    const list = ctx.mascots?.list?.() || [];
    for (let i = 0; i < list.length; i++) updateMascot(list[i], dt, p);
    if ((selectTimer -= dt) <= 0) { selectTimer = 0.5; selectCrowd(p); }
    for (const [g, c] of crowd) updateGuest(g, c, dt, p);
    updatePlayer();
  },
};
