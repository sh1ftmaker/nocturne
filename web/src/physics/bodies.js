// Physical characters in the park: which mascots, crowd guests and the guest's own body are simulated by the
// trained controllers (physics.js), how the game's own logic steers them, and the hand-back to the clips.
// Loaded by main.js as a module that updates before the mascots and the crowd; publishes ctx.physics.
//
// Mascots inside MASCOT_RANGE of the guest are in the trained controller's hands, balancing, whenever they are
// on the ground: standing, walking, running, talking, gesturing, in view or not. In a hold (a hug, a kidnap, hand in hand)
// she has no body: her clips and the hold's rig have her to themselves, and the guest hangs from her hands (limpPlayer).
// modules/mascots.js walk() hands the direction and speed to steer() instead of moving her, and her position
// follows the pelvis, checked against world.walk so she cannot go through walls or off ledges. Where a show or photo mode
// parks her ('held'), her body keeps to that place instead (follow). Nobody goes faster than the
// controller's own legs carry them (MASCOT_MAX, PLAYER_MAX). A gesture plays over her upper body (retarget.js upperTo)
// and her simulated arms are told to do the same (phys.arms), so the balance has to cope with them.
// Rides, long shows and sitting have her on the clips.
//
// Whole-body moves (moves.js): a wave, a bow, a laugh, a cheer or a dance that a mascot or a guest on a body starts is
// done by the body itself, legs and all, from a motion-captured clip (MOVE_FOR, startMove). What leads away from it (she
// walks, a hold, a knock) ends it, and everything without a trained move stays a gesture over the upper body. ?moves=0 is without.
//
// Crowd: the nearest guests (lane walkers and those standing about, not the seated) get a physical body inside
// CROWD_WARM, up to crowdMax; inside CROWD_RANGE, once that body is walking with them, the instance is swapped
// for a CPU-skinned figure of the same type (people/guestBody.js, pooled) on the body. The crowd logic keeps
// steering: walkers follow their lane point, the others stand where they were put; their clips (phone,
// drink, chat, clap) play over the upper body.
//
// The guest's body: core/player.js reads the controls and keeps the camera; the walking is done by this body
// (player.legs), the crowd's controller in a body that shoulders through (worker.js HERO). It is never on
// the clips while it is on its feet: what it trips over it trips over, and while it is down or getting up the
// controls wait. The guest's position is where the body has got to, as a walker would get there. Only a hold that has seized the guest, a ride and the photo mode pose the
// body themselves.
//
// Led by the hand (core/player.js autopilot) the guest has no body: the clips walk them along, always on their feet.
// Held (hugged, carried: the hold says which parts she has, holds/engine.js limp): the body goes limp and
// all but weightless and hangs from her hands (limpPlayer). Let go, it is set on its feet first (putDown).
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
const MASCOT_MAX = 2.9;        // m/s the mascot controller reaches upright (about 2.85 measured), as the guests'
const PLAYER_MAX = 3.5;        // the most a controller is asked for (it makes about 2.85 of it)
const CROWD_RANGE = 40;        // metres: a warm body is shown inside this
const CROWD_WARM = 44;         // ... and simulated (hidden, the instance drawn) inside this
const CROWD_MAX = 2.3;
const PLAYER_RADIUS = 0.4;     // as core/player.js
const DOWN_MAX = 7;            // seconds the guest may lie about before being stood up (it would block the game)
const STEP_MAX = 0.35;         // metres of ground change in one frame that no walker makes: hand back
const SHOW_SHOT = 12;          // seconds: a gesture asked to last longer than this is a show's
const BUSY = new Set(['held']);
const RADIUS = 0.45;           // walker radius for world.walk (as modules/mascots.js)
// crowd: per device, how many guests and how many bodies in all (mascots and the guest's own included)
const CAPS = { desktop: [22, 32], low: [10, 32], touch: [10, 22], care: [4, 14] }; // (nine mascots and the guest take ten of the bodies)
const touchCaps = () => (CARE ? CAPS.care : CAPS.touch);
const STAND_ROLES = new Set(['chat', 'queue', 'fan', 'audience']);
const LOOP_CLIPS = new Set(['idle', 'walk_f', 'walk_m']);
// the gestures that have whole-body clips, by what the clips are good for (physics/scripts/export_moves.py GAME_CLIPS)
const MOVE_FOR = { wave: ['wave'], bow: ['bow'], giggle: ['laugh'], laugh: ['laugh'], cheer: ['cheer'], happy: ['cheer'], dance: ['dance', 'sway'] };
const TALKING = new Set(['wave', 'bow']); // ... of those, what she does in the middle of a conversation
const AFTER_GESTURE = 1.2;     // seconds she is still helped with her balance once a gesture is over (sure())
const KNOCKED = 1.3;           // m/s
const STANDING = new Set(['play', 'errand', 'idle', 'follow', 'pause', 'notice', 'wait']);
const MOVES_AFTER = 10;        // seconds after the bodies are there that the clips are fetched
const CROWD_MOVES = 4;         // guests at it at a time
const ELBOW = 1.1;             // metres a guest wants to the next one before dancing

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
    px: 0, pz: 0, yaw: 0, speed: 0, down: false, ground: 0, sx: 0, sz: 0, wallT: 0, pin: 0, portT: 0, pace: 0, sentGround: NaN, sentSpeed: -1, sentYaw: 0,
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
  c.plane = null; // (the physics has it level again)
  c.sentSpeed = -1;
  c.slow = c.kick = 0;
  c.steady = false;
  c.move = null;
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
  c.plane = null; // (the physics has it level again)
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

/**
 * The character's ground plane. Where its controller can walk on slopes the plane lies as the park does there; what is left, and
 * everything for the others, moves ground and character up and down together.
 */
function setGround(c, h) {
  c.ground = h;
  if (phys.slopes[c.kind]) { lay(c, h); return; }
  if (Math.abs(h - c.sentGround) < 0.01) return;
  phys.setGround(c.id, h);
  c.sentGround = h;
}
const SLOPE = { reach: 0.4, edge: 0.3, most: 0.1, stairs: 0.5 }; // m to either side; a step that is no slope (m); rise a metre (above `most` the rest is a lift)
function lay(c, h) {
  const p = c.plane || (c.plane = { h: NaN, x: 0, z: 0, sx: 0, sz: 0 });
  const R = SLOPE.reach, x = c.px, z = c.pz;
  if (h === p.h && Math.abs(x - p.atX) + Math.abs(z - p.atZ) < 0.05) return;
  p.atX = x; p.atZ = z;
  const side = (dx, dz) => { const d = ctx.world.floorAt(x + dx, z + dz, h) - h; return Math.abs(d) < SLOPE.edge ? d : NaN; }; // (NaN: no floor there)
  const along = (a, b) => (a === a && b === b ? (a - b) / (2 * R) : a === a ? a / R : b === b ? -b / R : 0);
  let sx = along(side(R, 0), side(-R, 0)), sz = along(side(0, R), side(0, -R));
  const s = Math.hypot(sx, sz);
  if (s > SLOPE.stairs) sx = sz = 0; else if (s > SLOPE.most) { sx *= SLOPE.most / s; sz *= SLOPE.most / s; }
  const off = h - (p.h + p.sx * (x - p.x) + p.sz * (z - p.z));
  if (Math.abs(off) < 0.01 && Math.abs(sx - p.sx) < 0.01 && Math.abs(sz - p.sz) < 0.01) return; // (NaN goes on)
  phys.setGround(c.id, h, x, z, sx, sz);
  p.h = h; p.x = x; p.z = z; p.sx = sx; p.sz = sz;
  c.sentGround = h;
}

/** Where she is drawn, off from where her body is: a hold needs her where it put her, and her legs are a step behind. */
function shift(c, x, z, dt, rate) {
  const k = Math.min(1, dt * rate);
  c.sx += (x - c.sx) * k; c.sz += (z - c.sz) * k;
  if (Math.abs(c.sx) + Math.abs(c.sz) < 1e-3) return;
  for (let i = 0; i < 15; i++) { c.buf[i * 7] += c.sx; c.buf[i * 7 + 2] += c.sz; }
}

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

const _edge = new THREE.Vector3(), _p2 = new THREE.Vector3();
/** Walks `at` towards x, z as a walker can. */
function stride(at, x, z, radius) {
  const w = ctx.world, dx = x - at.x, dz = z - at.z;
  if (!w.walk) { at.x = x; at.z = z; return; }
  const n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / 0.18));
  for (let i = 0; i < n; i++) w.walk(at, dx / n, dz / n, radius);
}

/**
 * Where the pelvis went, as a walker would get there from c.last (walls, ledges, water, steps up and down): moves `safe`
 * there (y on the ground), and tells the physics about the edge a little ahead of the body, which stops it there (phys.wall).
 * What is seen here is some steps old, so nothing here may push by it: pushes would pile up and throw the body.
 * False when it is too far off for that.
 */
const AHEAD = 0.2; // seconds of its way that are looked at
function keepOut(c, safe, dt, radius = RADIUS) {
  safe.copy(c.last);
  stride(safe, c.px, c.pz, radius);
  const err = Math.hypot(safe.x - c.px, safe.z - c.pz);
  if ((c.wallT -= dt) <= 0) {
    c.wallT = 1 / 30;
    const tx = c.px + c.buf[OFF_VEL] * AHEAD, tz = c.pz + c.buf[OFF_VEL + 2] * AHEAD;
    stride(_edge.copy(safe), tx, tz, radius);
    const ex = _edge.x - tx, ez = _edge.z - tz, e = Math.hypot(ex, ez);
    if (e > 0.03) {
      const nx = ex / e, nz = ez / e;
      // something solid behind that edge (not a ledge or water) is there to bump into
      const solid = phys.slopes[c.kind] && ctx.world.blocked(_p2.set(_edge.x - nx * 0.2, _edge.y, _edge.z - nz * 0.2), radius);
      phys.wall(c.id, _edge.x, _edge.z, nx, nz, solid ? radius : 0);
      c.walled = true;
    } else if (c.walled) { phys.wall(c.id, null); c.walled = false; }
  }
  return err <= 0.9;
}

// ---------------------------------------------------------------- whole-body moves

/** Play a clip for this gesture with the whole body. Its length in seconds, or 0 if there is none to play. */
function startMove(c, gesture) {
  const list = phys.moves[c.kind], as = MOVE_FOR[gesture];
  if (!list || !as || c.down || c.pending || c.speed > 0.6) return 0;
  const fit = list.filter((x) => as.includes(x.as) && x.name !== c.lastMove);
  const pick = fit[Math.floor(Math.random() * fit.length)];
  if (!pick) return 0;
  phys.move(c.id, pick.name);
  c.move = c.lastMove = pick.name;
  c.moveT = pick.seconds;
  return pick.seconds;
}

function endMove(c) {
  if (!c.move) return;
  c.move = null;
  if (c.id) phys.move(c.id, null);
}

/** Her gestures: one that has a whole-body move becomes it, and lasts as long as that does. */
function mascotMove(m, c, dt) {
  const shot = m.actor.shot;
  if (c.move && ((c.moveT -= dt) <= 0 || shot !== c.shot || c.down || c.wantYaw !== null)) endMove(c);
  if (c.move || !shot || shot === c.shot) return;
  c.shot = shot; // (asked once)
  if (c.wantYaw !== null || (shot.asked && shot.left > SHOW_SHOT) || c.onFor < 0.6) return;
  if (m.state === 'talk' ? !TALKING.has(shot.name) : !STANDING.has(m.state)) return;
  const s = startMove(c, shot.name);
  if (s) shot.left = s;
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
      if (!c.on || (c.down && BUSY.has(m.state))) return false; // (sure())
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
  if (m.state === 'hold') return !(c.why = 'hold');
  if (m.state === 'game') return !(c.why = 'game'); // in step, or behind a bin (people/crewGames.js)
  if (m.play?.hands) return !(c.why = 'arms full'); // a guest of the crowd in them (people/pastimes.js)
  // just out of a hold: not while the guest is being set on their feet, nor from inside them
  if (!c.on && (player?.held || flat(p.x, p.z, m.pos.x, m.pos.z) < 0.8)) return !(c.why = 'beside the guest');
  if (m.crew && !m.crew.physical(m)) return !(c.why = 'crew'); // only so many of a crew at once (people/crew.js)
  const range = c.on ? MASCOT_KEEP : MASCOT_RANGE;
  if (flat(p.x, p.z, m.pos.x, m.pos.z) > range || Math.abs(p.y - m.pos.y) > 8) return !(c.why = 'far');
  if (m.root.rotation.z || m.root.rotation.x) return !(c.why = 'tilted'); // lying or leaning in a hold's own way
  if (m.actor.anim === 'sit') return !(c.why = 'sit');
  if (m.actor.shot?.asked && m.actor.shot.left > SHOW_SHOT && !c.move) return !(c.why = 'show');
  if (ctx.rides?.active) return !(c.why = 'ride');
  if (!m.actor.vrm && !m.actor.holder) return !(c.why = 'unloaded');
  return true;
}

function stopMascot(m, c) {
  endMove(c);
  c.on = false;
  c.pending = false;
  c.ok = 0;
  if (m.state === 'hold') { // the hold has her from this frame on, where and as it likes: nothing of the body stays about
    c.rig?.fadeTo(0, 0.15);
    c.wantYaw = null;
    drop(c);
    return;
  }
  c.rig?.fadeTo(0, FADE);
  if (c.have) m.yaw = c.yaw;
}

function updateMascot(m, dt, p) {
  const c = mascotFor(m);
  const want = mascotEligible(m, c, p);
  c.ok = want ? c.ok + dt : 0;
  // a gesture (a wave, a dance, her lines): the clip's upper body over her own legs
  if (c.rig) {
    c.rig.upperTo(!c.move && (m.actor.shot || BUSY.has(m.state)) ? 1 : 0, 0.3);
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
  mascotMove(m, c, dt);
  if (!sure(m, c, dt)) return;
  if (BUSY.has(m.state) && c.wantYaw === null) { follow(m, c, dt); return; }
  c.pin = 0;
  // something else moved her (teleport, rescue, a show's mark): the body starts again there
  if (flat(m.pos.x, m.pos.z, c.last.x, c.last.z) > 0.5) {
    reset(c, m.pos, m.yaw);
    c.pending = true;
    c.last.copy(m.pos);
    return;
  }
  arms(c, !!m.actor.shot && !c.down && !c.move, dt);
  // her position follows the pelvis, where a walker could be; her ground goes up and down steps with her
  if (!keepOut(c, _p, dt) || Math.abs(_p.y - c.last.y) > STEP_MAX * 3) { reset(c, c.last, m.yaw); c.pending = true; return; }
  c.moved = flat(_p.x, _p.z, c.last.x, c.last.z);
  m.pos.copy(_p);
  c.last.copy(_p);
  setGround(c, _p.y);
  c.rig.ground = c.ground;

  // steering asked for by last frame's walk(), else stand and face the way the brain wants
  if (c.wantYaw !== null) {
    command(c, Math.min(c.wantSpeed, MASCOT_MAX), c.wantYaw, dt);
  } else command(c, 0, m.yaw, dt);
  shift(c, 0, 0, dt, 4);
  c.at.copy(m.pos); c.vx = c.vz = 0;
  c.wantYaw = null;
  c.wantSpeed = 0;
}

/**
 * Parked by a show or photo mode she is sure of her feet: the body is kept upright (phys.steady), and if it is down all the
 * same it starts again standing, with her on her clips till it does. False while there is no body to use.
 */
function sure(m, c, dt) {
  const busy = BUSY.has(m.state);
  // clapping, dancing and waving throw her off her feet far more than walking does: help with the balance while she is at
  // it and for a moment after
  c.gestT = m.actor.shot || c.move ? AFTER_GESTURE : Math.max(0, (c.gestT || 0) - dt);
  // (not against the guest running into her: a standing body this fast has been hit)
  c.hitT = c.wantYaw === null && c.speed > KNOCKED ? 1.5 : Math.max(0, (c.hitT || 0) - dt);
  const steady = busy || (c.gestT > 0 && !c.down && !(c.hitT > 0));
  if (c.steady !== steady) { c.steady = steady; phys.steady(c.id, steady); }
  const clips = busy && c.down;
  if (c.rig.target !== (clips ? 0 : 1)) c.rig.fadeTo(clips ? 0 : 1, c.down ? 0.15 : FADE);
  c.riseT = (c.riseT || 0) - dt;
  if (!busy || !c.down) return true;
  if (c.riseT <= 0) { c.riseT = 0.4; reset(c, m.pos, m.yaw); }
  c.at.copy(m.pos);
  c.last.copy(m.pos);
  c.pin = 0;
  // her walk is the clips' meanwhile (modules/mascots.js walk())
  c.wantYaw = null;
  return false;
}

/** A hold moves her along itself: the body walks after where she is put, and is drawn there. */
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
  const dx = m.pos.x - c.px, dz = m.pos.z - c.pz;
  const wx = c.vx + dx * 2, wz = c.vz + dz * 2;
  if (Math.hypot(c.vx, c.vz) > 0.4) command(c, Math.min(Math.hypot(wx, wz), PLAYER_MAX), Math.atan2(wx, wz), dt);
  else command(c, 0, m.yaw, dt);
  // too far behind: put the body there as it is, in mid-step. (It shows up a few frames later; since she is drawn from
  // wherever it is, nobody sees it. Starting again standing would draw her where she was for a moment.)
  const off = wrap(m.yaw - c.yaw);
  if ((c.portT -= dt) <= 0 && (Math.hypot(dx, dz) > 0.6 || Math.abs(off) > 1.2)) { phys.teleport(c.id, [m.pos.x, m.pos.y, m.pos.z], m.yaw); c.portT = 0.25; }
  c.pin = Math.min(1, c.pin + dt * 4);
  // knocked round: drawn no more than a little off the heading the hold (and the guest in her arms) goes by
  const turn = Math.sign(off) * Math.max(0, Math.abs(off) - 0.2) * c.pin;
  if (turn) spin(c, turn);
  shift(c, dx, dz, 1, c.pin);
}
/** Turn what is drawn of a body about the upright through its pelvis. */
function spin(c, angle) {
  const b = c.buf, s = Math.sin(angle), k = Math.cos(angle);
  _turn.set(0, Math.sin(angle / 2), 0, Math.cos(angle / 2));
  for (let i = 0; i < 15; i++) {
    const o = i * 7, x = b[o] - c.px, z = b[o + 2] - c.pz;
    b[o] = c.px + x * k + z * s;
    b[o + 2] = c.pz - x * s + z * k;
    _quat.fromArray(b, o + 3).premultiply(_turn).toArray(b, o + 3);
  }
}
const _turn = new THREE.Quaternion();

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
  endMove(c);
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
    if ((g.kind !== 'walk' && !STAND_ROLES.has(g.role)) || g.task?.held) continue;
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

/** The crowd's gestures, the same way: one that has a whole-body move is done with the body where there is room for it. */
function guestMove(g, c, dt, dist) {
  if (c.move) {
    g.hold = Math.max(g.hold, 0.2); // the mood waits for the end of it
    if (g.pause > 0) g.pause = Math.max(g.pause, 0.2);
    if ((c.moveT -= dt) > 0 && !c.down && !c.out && !c.leaving) return;
    endMove(c);
    c.hit = 4; // some lead a step or two away: walk back, however far it is
    g.hold = 0;
    return;
  }
  if (g.clip === c.gesture) return;
  c.gesture = g.clip;
  if (!MOVE_FOR[g.clip] || !c.fig || c.out || c.leaving || c.down || dist > 0.8 || c.fig.rig.weight < 1) return;
  let busy = 0;
  for (const [, o] of crowd) {
    if (o.move) busy++;
    if (o !== c && g.clip === 'dance' && o.have && flat(o.px, o.pz, c.px, c.pz) < ELBOW) return;
  }
  if (busy < CROWD_MOVES) startMove(c, g.clip);
}

function updateGuest(g, c, dt, p) {
  read(c);
  const fig = c.fig;
  const tx = g.x + g.ox, tz = g.z + g.oz;
  const gesture = !LOOP_CLIPS.has(g.clip) && g.clip !== 'shift';
  if (g.task?.held) c.leaving = true; // at once: the arms are round the instance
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
  if (!keepOut(c, _p, dt) || Math.abs(_p.y - c.last.y) > STEP_MAX) {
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
  guestMove(g, c, dt, dist);
  // bumped (moving faster than they were asked to) or knocked over: the lane waits for them to find their
  // feet, however far they went
  if (c.fig && !c.move && c.speed > Math.max(0, c.sentSpeed) + 1) c.hit = 3;
  c.hit = c.down ? Math.max(c.hit || 0, 1.5) : (c.hit || 0) - dt;
  if (c.hit > 0) g.pause = Math.max(g.pause, 0.4);
  if (c.down || c.move) {
    command(c, 0, c.yaw, dt);
  } else if (dist > (c.hit > 0 ? 8 : 2.5)) {
    // fell too far behind: start again where the guest is (behind the instance unless shown)
    if (c.fig) c.out = true;
    else { reset(c, _q.set(tx, g.y, tz), g.yaw); c.last.copy(_q); c.warm = 0; return; }
  } else {
    const lane = g.task ? g.going : g.kind === 'walk' && g.pause <= 0 ? g.speed : 0;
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
  f.rig.upperTo(gesture && !c.move ? 1 : 0, 0.3);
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

const held = { points: [], by: [] };
const LINK = { pelvis: 0, torso: 1, right_hand: 5, left_hand: 8, right_shin: 10, left_shin: 13 };
const GRIP = { pelvis: 700, torso: 700, right_hand: 1100, left_hand: 1100, right_shin: 220, left_shin: 220 }; // stiffness of each hold
const SPINE = 0.236 * 1.07;    // metres from the pelvis' origin to the torso's
const FACING = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -Math.PI / 2); // a body faces +X, the guest +Z
const _hips = new THREE.Vector3();

/** The guest limp in somebody's hands: the clips' pose (core/player.js has just made it) says where those hands are. */
function limpPlayer(hold, dt) {
  const c = player, body = ctx.player.body, p = ctx.player.position;
  if (!c.id) { if (!spawn(c, p, ctx.player.heading)) return; c.last.copy(p); }
  if (!read(c)) return;
  c.setT = 0;
  if (!c.held) { c.pin = 0; c.held = true; c.on = true; c.pending = false; c.slip = new THREE.Vector3(); arms(c, false, dt); c.rig.upperTo(0, 0.15); c.rig.fadeTo(1, 0.15); }
  body.root.getWorldQuaternion(_quat).multiply(FACING);
  const turn = [_quat.x, _quat.y, _quat.z, _quat.w];
  body.point('hips', _hips);
  const pts = held.points;
  pts.length = 0;
  for (const link of hold.limp) {
    let q = null;
    if (link === 'pelvis') { _p.copy(_hips); q = turn; } else if (link === 'torso') {
      body.point('chest', _p).sub(_hips).normalize().multiplyScalar(SPINE).add(_hips);
      q = turn;
    } else {
      const side = link.startsWith('right') ? 'R' : 'L';
      if (link.endsWith('shin')) body.point('knee' + side, _p); else _p.copy(body.reach(side) || body.point('hand' + side, _q));
    }
    pts.push({ link, k: GRIP[link], q, p: [_p.x, _p.y, _p.z] });
  }
  held.by.length = 0;
  for (const id of hold.hands) { const m = ctx.mascots.get(id), b = m && mascots.get(m); if (b?.id) held.by.push(b.id); }
  phys.hold(c.id, pts, held.by);
  setGround(c, p.y);
  // drawn so that the first hand has hold of it exactly (the simulation is a step behind)
  const o = LINK[pts[0].link] * 7, t = pts[0].p;
  _p.set(t[0] - c.buf[o], t[1] - c.buf[o + 1], t[2] - c.buf[o + 2]);
  if (_p.length() > 2) _p.setLength(2);
  c.pin = Math.min(1, c.pin + dt * 4);
  c.slip.lerp(_p, c.pin);
  for (let i = 0; i < 15; i++) { c.buf[i * 7] += c.slip.x; c.buf[i * 7 + 1] += c.slip.y; c.buf[i * 7 + 2] += c.slip.z; }
  c.rig.ground = c.buf[1]; // (no scaling of heights)
  c.rig.apply(dt);
}
/** Let go: first set on its feet, standing (0.5 s), then its own again. True when it is. */
function putDown(dt) {
  const c = player, p = ctx.player.position;
  if (!read(c)) return false;
  c.setT = (c.setT || 0) + dt;
  const yaw = ctx.player.heading, q = _quat.setFromAxisAngle(_p.set(0, 1, 0), yaw).multiply(FACING);
  const turn = [q.x, q.y, q.z, q.w], y = p.y + phys.kinds.guest.standHeight;
  c.slip.multiplyScalar(Math.exp(-8 * dt));
  for (let i = 0; i < 15; i++) { c.buf[i * 7] += c.slip.x; c.buf[i * 7 + 1] += c.slip.y; c.buf[i * 7 + 2] += c.slip.z; }
  c.rig.ground = p.y;
  legs.yaw = yaw; legs.low = 0;
  setGround(c, p.y);
  if (c.setT < 0.5 || (c.setT < 1.2 && Math.hypot(c.px - p.x, c.buf[1] - y, c.pz - p.z) > 0.12)) {
    phys.hold(c.id, [{ link: 'pelvis', k: 300, q: turn, p: [p.x, y, p.z] }, { link: 'torso', k: 300, q: turn, p: [p.x, y + SPINE, p.z] }], held.by, true);
    return false;
  }
  c.held = false;
  c.setT = 0;
  phys.hold(c.id, null);
  c.last.copy(p);
  c.downFor = 0;
  return true;
}
const limpHold = () => { const a = ctx.holds?.active; return a?.limp && !ctx.rides?.active && !ctx.photo?.active ? a : null; };

const taken = () => ctx.player.isLocked() || !!ctx.player.autopilot || !!ctx.rides?.active || !!ctx.photo?.active;

const legs = {
  get held() { return !!player?.held; },
  walkSpeed: 2.1, // m/s, for core/player.js
  runSpeed: PLAYER_MAX,
  yaw: 0,
  low: 0,
  foot: [true, true],

  /** core/player.js: go this way at this speed. Moves the guest's position to where the body has got to. */
  walk(v, dt, { face }) {
    const c = player, p = ctx.player.position;
    if (ctx.player.autopilot) { legs.low = 0; return false; }
    if (c?.held) { if (limpHold()) return false; if (!putDown(dt)) return true; }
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
    if (!keepOut(c, _p, dt, PLAYER_RADIUS) || (c.downFor = c.down ? c.downFor + dt : 0) > DOWN_MAX) {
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
    if (c.down) command(c, 0, c.yaw, dt);
    else if (speed > 0.3) {
      // the controller falls short of what it is asked for now and then: ask for more
      c.pace += ((c.buf[OFF_VEL] * vx + c.buf[OFF_VEL + 2] * vz) / speed - c.pace) * Math.min(1, dt * 4);
      command(c, Math.min(PLAYER_MAX, speed + Math.max(0, Math.min(0.7, (speed - c.pace) * 0.6))), Math.atan2(vx, vz), dt);
    } else { command(c, 0, face ? Math.atan2(face.x - p.x, face.z - p.z) : c.yaw, dt); c.pace = 0; }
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

function updatePlayer(dt) {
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
  const hold = !player.never && limpHold();
  if (hold) { limpPlayer(hold, dt); return; }
  // somebody else poses the body
  if (player.on && taken()) {
    player.on = player.held = false;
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
    phys = await createPhysics({ maxBodies, slopes: CARE ? {} : undefined }); // (a phone short of memory: no second controller)
    ctx.physics.ready = true;
    warmFigures();
    // (not on a phone that is short of memory: another 5 MB of weights per kind)
    if (!CARE && new URLSearchParams(location.search).get('moves') !== '0') setTimeout(() => phys.loadMoves(), MOVES_AFTER * 1000);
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
      still: false, // set by core/bench.js: everybody stops where they are
      get enabled() { return enabled; },
      get bodies() { return alive; },
      get stats() { return phys?.stats || null; },
      list: () => ({
        mascots: [...mascots.values()].filter((x) => x.on).map((x) => x.m.id),
        crowd: [...crowd.values()].filter((x) => x.on).length,
        warm: crowd.size,
        player: !!player?.on,
      }),
      debug: { mascots, crowd, get player() { return player; }, get held() { return held.points; }, get phys() { return phys; } }, // console debugging
    };
    if (!enabled) return;
    ctx.bus.on('park:ready', () => { start(); });
  },

  update(dt) {
    if (!phys || !enabled) return;
    const had = framed;
    framed = false;
    // the physics clock stops while the game is paused or the tab is hidden
    if (ctx.pause?.active || document.hidden || ctx.physics.still) return;
    if (!had) { takeFrame(); framed = false; }
    const p = ctx.player.position;
    const list = ctx.mascots?.list?.() || [];
    for (let i = 0; i < list.length; i++) updateMascot(list[i], dt, p);
    if ((selectTimer -= dt) <= 0) { selectTimer = 0.5; selectCrowd(p); }
    for (const [g, c] of crowd) updateGuest(g, c, dt, p);
    updatePlayer(dt);
  },
};
