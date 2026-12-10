// Hand in hand: a mascot offers her hand in conversation, leads you somewhere and shares a
// one-to-one moment there. Publishes ctx.dates. All text lives in data/dates.json.
import * as THREE from 'three';
import { button } from '../people/dialogueUI.js';
import { CAST, loadDialogue } from '../people/data.js';
import { clamp, damp, dampAngle, flatDist, webURL, wrapAngle, yawTo } from '../people/util.js';
import { createRouter } from '../dates/route.js';
import { createSpots } from '../dates/spots.js';
import { ArmLayer, SitLayer, GuestHand, aimLimb, restLimbs } from '../dates/hands.js';
import { createStage } from '../dates/scenes.js';
import { buildDateUI } from '../dates/ui.js';

const OWNER = 'dates';
const WALK = 1.9;
const HURRY = 3.8;

let ctx = null;
let data = null;
let ui = null;
let router = null;
let spots = null;
let hand = null;
let light = null;
let talk = null;      // the conversation kit while she is offering: { id, kit }
let session = null;   // { id, m, rig, dest, phase, ... }
let leaving = null;   // { m, rig, left } while she says goodbye
let line = null;      // typed line in a scene
let elapsed = 0;
const declined = new Set();
const keys = new Set();
const rigs = new Map();

const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _p = new THREE.Vector3();
const _dir = new THREE.Vector3();
const _hand = new THREE.Vector3();
const _look = new THREE.Vector3();
const _camPos = new THREE.Vector3();
const _camLook = new THREE.Vector3();

const T = (key, vars = {}) => String(data.ui[key] ?? key).replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? '');
const text = (lineId) => data.lines[lineId] || '';
const short = (id) => CAST[id].short;
const nameOf = (id) => CAST[id].name;
const sfx = (name, opts) => ctx.audio?.sfx?.(name, opts);

function rigOf(m) {
  let rig = rigs.get(m.id);
  if (!rig) {
    rig = { right: new ArmLayer(m.actor, 'Right'), left: new ArmLayer(m.actor, 'Left'), sit: new SitLayer(m.actor) };
    m.actor.layers.push(rig.sit, rig.right, rig.left);
    rigs.set(m.id, rig);
  }
  return rig;
}

/** Her call-out in the subtitle strip, voiced. */
function aside(m, lineId) {
  const words = text(lineId);
  if (!words) return;
  ctx.ui.subtitle(nameOf(m.id), words, clamp(words.length * 0.065, 3, 9));
  ctx.audio?.stopVoice?.();
  ctx.audio?.voice?.(lineId, { pos: m.actor.headPosition(new THREE.Vector3()) })?.catch?.(() => {});
}

// ---------------------------------------------------------------- destinations

function placeLabel(id, type) {
  const place = data.places[type];
  if (type === 'nook') return data.mascots[id]?.nook || place.label;
  return place.name || place.label;
}

function destinations(id) {
  spots.build();
  const cfg = data.mascots[id];
  const order = [cfg.favourite, ...cfg.places.filter((p) => p !== cfg.favourite)];
  return order.map((type) => spots.resolve(id, type, ctx.player.position)).filter(Boolean);
}

// ---------------------------------------------------------------- the offer, inside a conversation

const canOffer = (id) => data.mascots[id] && (ctx.affection.get(id) || 0) >= data.offerAt;

/** Called by the conversation after its own choices. */
function talkChoice(kit) {
  if (session || declined.has(kit.id) || !canOffer(kit.id)) return;
  kit.add(T('hand', { name: short(kit.id) }), () => offer(kit), true);
}

function talkFoot(kit) {
  if (session || !data.mascots[kit.id]) return;
  const ok = canOffer(kit.id);
  const b = button(ok ? T('foot') : T('footLocked', { n: data.offerAt }), () => offer(kit), kit.foot);
  b.disabled = !ok;
  kit.foot.insertBefore(b, kit.foot.querySelector('.nd-no'));
}

function offer(kit) {
  const m = ctx.mascots.get(kit.id);
  if (!m) return;
  rigOf(m);
  talk = { id: kit.id, kit, m };
  kit.hold();
  kit.say(`${kit.id}_date_offer`);
  sfx('magic', { volume: 0.5 });
  kit.clear();
  kit.add(T('take'), () => pick(kit), true);
  kit.add(T('notNow'), () => refuse(kit));
}

function pick(kit) {
  const list = destinations(kit.id);
  const cfg = data.mascots[kit.id];
  kit.hold();
  kit.say(`${kit.id}_date_yes`);
  ctx.mascots.burst(kit.id, 10);
  sfx('heart');
  kit.clear();
  for (const dest of list) {
    const fav = dest.type === cfg.favourite;
    kit.add(`${data.places[dest.type].icon} ${placeLabel(kit.id, dest.type)}${fav ? ` · ${T('favourite')}` : ''}`, () => {
      talk = null;
      kit.close();
      begin(kit.id, dest);
    }, fav);
  }
  kit.add(T('notAfterAll'), () => refuse(kit));
}

function refuse(kit) {
  talk = null;
  declined.add(kit.id);
  kit.say(`${kit.id}_date_no`);
  kit.act('curtsy');
  kit.back();
}

// ---------------------------------------------------------------- walking there

function begin(id, dest) {
  if (session) return false;
  const m = ctx.mascots.take(id);
  if (!m) return false;
  if (leaving?.m === m) leaving = null;
  const rig = rigOf(m);
  const from = ctx.player.position.clone();
  const path = router.find(from, dest.goal.clone());
  session = {
    id, m, rig, dest, path, phase: 'walk',
    s: Math.min(1.1, path.length), t: 0, heading: yawTo(from, path.at(1.5, _a)), ahead: 0.9,
    said: 0, nextSay: 2.5, idle: 0, lookYaw: ctx.player.yaw, lookPitch: ctx.player.pitch,
    last: from.clone(), stuck: 0,
  };
  keys.clear();
  ctx.player.autopilot = pilot;
  ui.walk.show(`${short(id)} · ${placeLabel(id, dest.type)}`, T('walkHint'), [
    [T('letGo'), letGo],
    [T('skip'), skip],
  ]);
  ctx.ui.toast(T('holding', { name: short(id) }));
  ctx.bus.emit('date:start', { id, type: dest.type });
  return true;
}

/** Runs inside the player's update: moves her, and says where the guest should be. */
function pilot(dt) {
  const s = session;
  if (!s || s.phase !== 'walk') return null;
  const { m, path, rig } = s;
  const player = ctx.player;
  const paused = ctx.ui.isModalOpen();
  s.t += dt;

  const linger = paused || keys.has('KeyS') || keys.has('ArrowDown');
  let speed = linger ? 0 : keys.has('ShiftLeft') || keys.has('ShiftRight') ? HURRY : WALK;
  speed *= clamp((path.length - s.s) / 1.6, 0.4, 1);

  // she steps into place first, then walks the line
  path.at(s.s, _a);
  const gap = flatDist(m.pos, _a);
  if (gap < 0.7) s.s = Math.min(path.length, s.s + speed * dt);
  path.at(s.s, _a);
  const dx = _a.x - m.pos.x;
  const dz = _a.z - m.pos.z;
  const d = Math.hypot(dx, dz);
  const step = Math.min(d, Math.max(speed * 1.4, 1.8) * dt);
  if (d > 1e-4) {
    m.pos.x += (dx / d) * step;
    m.pos.z += (dz / d) * step;
  }
  m.pos.y = damp(m.pos.y, _a.y + 0.04, 12, dt);
  const moved = dt > 0 ? step / dt : 0;
  m.dateSpeed = moved > 0.25 ? moved : 0;

  path.at(s.s + 1.4, _b);
  path.at(s.s - 0.8, _p);
  if (flatDist(_p, _b) > 0.3) s.heading = dampAngle(s.heading, yawTo(_p, _b), 6, dt);
  // standing still she half turns to you
  const turned = m.dateSpeed ? 0 : clamp(wrapAngle(yawTo(m.pos, player.position) - s.heading), -0.9, 0.9);
  m.yaw = dampAngle(m.yaw, s.heading + turned, 7, dt);

  // the guest: half a step behind and to her right, single file where it is tight
  const first = player.view === 'first';
  s.ahead = damp(s.ahead, first ? 1.4 : 0.8, 3, dt);
  const rx = -Math.cos(s.heading);
  const rz = Math.sin(s.heading);
  let side = 0.98;
  for (; side > 0.05; side -= 0.28) {
    path.at(s.s - s.ahead, _p);
    _p.x += rx * side;
    _p.z += rz * side;
    if (router.free(_p.x, _p.y, _p.z, 0.34)) break;
  }
  if (side <= 0.05) path.at(s.s - s.ahead - 0.5, _p);

  // free look; the view only drifts back after you leave it alone
  if (Math.abs(player.yaw - s.lookYaw) + Math.abs(player.pitch - s.lookPitch) > 1e-4) s.idle = 0;
  else s.idle += dt;
  if (s.idle > 2.2) {
    const k = Math.min(1, dt * 1.6);
    player.yaw += wrapAngle(s.heading + (first ? 0.16 : 0.08) - player.yaw) * k;
    player.pitch += ((first ? -0.17 : -0.14) - player.pitch) * k;
  }
  s.lookYaw = player.yaw;
  s.lookPitch = player.pitch;

  // she glances back over her shoulder
  if (s.t % 7 < 2.4 || !m.dateSpeed) {
    s.look = (s.look || new THREE.Vector3()).set(
      m.pos.x + Math.sin(m.yaw - 1.05) * 2, m.pos.y + 1.7, m.pos.z + Math.cos(m.yaw - 1.05) * 2);
    m.dateLook = s.look;
  } else m.dateLook = null;

  // where the hands meet: her near shoulder, yours, and somewhere between
  const near = flatDist(player.position, m.pos) < 2.3;
  rig.right.shoulder(_a);
  const lx = Math.cos(s.heading);
  const lz = -Math.sin(s.heading);
  _b.set(player.position.x + lx * 0.23, player.position.y + 1.4, player.position.z + lz * 0.23);
  _hand.lerpVectors(_b, _a, first ? 0.62 : 0.5);
  _hand.y = first ? player.position.y + 1.18 : Math.min(_b.y - 0.34, _a.y - 0.3);
  _b.copy(_hand).sub(_a);
  const reach = rig.right.reach() * 0.96;
  if (_b.length() > reach) _hand.copy(_a).add(_b.setLength(reach));
  rig.right.target.copy(_hand);
  rig.right.want = near ? 1 : 0;

  // walking chatter
  const k = s.s / (path.length || 1);
  s.nextSay -= dt;
  if (s.said < 3 && s.nextSay <= 0 && k > [0, 0.35, 0.68][s.said]) {
    aside(m, `${s.id}_date_walk${s.said + 1}`);
    s.said++;
    s.nextSay = 9;
  }

  if (s.s >= path.length - 0.03 && gap < 0.35) arrive();
  return _p;
}

/** Stop leading and put the guest back in charge of their own feet. */
function stopWalking() {
  ctx.player.autopilot = null;
  ui.walk.hide();
  restLimbs(ctx.player.limbs);
  hand.show(false);
  if (session) {
    session.rig.right.want = 0;
    session.m.dateSpeed = 0;
    session.m.dateLook = null;
  }
}

/** Give her back to the park, after a moment. */
function farewell(m, rig, seconds, anim) {
  rig.right.want = rig.left.want = 0;
  m.dateSpeed = 0;
  m.dateLook = null;
  if (anim) m.actor.play(anim);
  leaving = { m, rig, left: seconds };
}

function letGo() {
  const s = session;
  if (!s || s.phase !== 'walk') return;
  stopWalking();
  session = null;
  aside(s.m, `${s.id}_date_letgo`);
  s.m.yaw = yawTo(s.m.pos, ctx.player.position);
  farewell(s.m, s.rig, 4, 'curtsy');
  sfx('close');
  ctx.bus.emit('date:end', { id: s.id, completed: false });
}

/** Something else took over (a ride, a map jump): end without a word. */
function abort() {
  talk = null;
  const s = session;
  if (!s) return;
  if (s.phase === 'scene') endScene();
  else stopWalking();
  ui.fade(false);
  session = null;
  farewell(s.m, s.rig, 0.1);
  ctx.bus.emit('date:end', { id: s.id, completed: false });
}

function skip() {
  const s = session;
  if (!s || s.phase !== 'walk') return;
  arrive(true);
}

// ---------------------------------------------------------------- the moment

function arrive() {
  const s = session;
  s.phase = 'arriving';
  stopWalking();
  ui.fade(true);
  ctx.player.lock(OWNER);
  setTimeout(() => {
    if (session !== s) return;
    startScene();
    ui.fade(false);
  }, 420);
}

function startScene() {
  const s = session;
  const { m, dest, id } = s;
  const stage = createStage({ ctx, router, m, right: s.rig.right, left: s.rig.left, sit: s.rig.sit, hand }, dest);
  if (!stage) {
    ctx.ui.toast(T('busy'));
    ctx.player.release(OWNER);
    session = null;
    farewell(m, s.rig, 0.5);
    return;
  }
  s.phase = 'scene';
  s.stage = stage;
  s.script = data.mascots[id].scenes[dest.type];
  // in the plaza's bower she cannot very well call it her own
  if (dest.nook?.key === 'plaza' && data.mascots[id].plaza && dest.nook.key !== id) s.script = { ...s.script, arrive: data.mascots[id].plaza };
  s.fov = ctx.camera.fov;
  s.view = null;
  s.override = null;
  s.snapped = true;
  s.warmed = new Set();
  hand.show(true);
  stage.update(0, elapsed, 'arrive');
  ui.scene.show(nameOf(id), placeLabel(id, dest.type), CAST[id].color);
  ui.card(placeLabel(id, dest.type), data.places[dest.type].blurb);
  sfx(dest.type === 'boat' ? 'splash' : 'magic', { volume: 0.5 });
  ctx.audio?.duck?.(true);
  if (dest.type === 'dance') ctx.audio?.music?.('ride', { fade: 1.5 });
  go('arrive');
}

function say(lineId) {
  const words = text(lineId) || '…';
  const mine = {};
  line = { words, n: 0, cps: 36, mine };
  ui.scene.setText(words, 0);
  ui.text.scrollTop = 0;
  ctx.audio?.stopVoice?.();
  ctx.audio?.voice?.(lineId, { pos: session.m.actor.headPosition(new THREE.Vector3()) })?.catch?.(() => {});
}

function footer() {
  ui.scene.foot([
    [T('camera'), cycleCamera],
    [T('stepBack'), stepBack, 'nd-no'],
  ]);
}

/** step: arrive | snap | beat0 | reply0 | beat1 | reply1 | close */
function go(step, reply) {
  const s = session;
  const { script, m, dest } = s;
  s.step = step;
  s.override = null;
  s.view = step === 'arrive' ? 'wide' : step.startsWith('reply') ? 'her' : step === 'beat1' && dest.type === 'wheel' ? 'view' : 'two';
  if (dest.type === 'photo' && (step === 'arrive' || step === 'snap')) s.view = 'two';
  const seated = s.rig.sit.on;
  const anim = (name) => { if (!seated && dest.type !== 'dance' && dest.type !== 'photo') m.actor.play(name); };
  footer();
  if (step === 'arrive') {
    say(script.arrive);
    anim('giggle');
    ui.scene.choices([[T('goOn'), () => go(dest.type === 'photo' ? 'snap' : 'beat0')]]);
  } else if (step === 'snap') {
    snapPhoto();
  } else if (step.startsWith('beat')) {
    const beat = script.beats[Number(step.slice(4))];
    say(beat.line);
    anim('beckon');
    ui.scene.choices(beat.choices.map((c) => [c.text, () => {
      sfx('click');
      if (!s.warmed.has(step)) {
        s.warmed.add(step);
        ctx.affection.add(s.id, 2);
      }
      ctx.mascots.burst(s.id, 8);
      go(`reply${step.slice(4)}`, c.line);
    }]));
  } else if (step.startsWith('reply')) {
    say(reply);
    anim('giggle');
    const next = Number(step.slice(5)) + 1;
    ui.scene.choices([[T('goOn'), () => go(script.beats[next] ? `beat${next}` : 'close')]]);
  } else {
    say(script.close);
    anim('blowkiss');
    ui.scene.choices([[T('done'), finish, true]]);
  }
}

async function snapPhoto() {
  const s = session;
  const alive = () => session === s && s.step === 'snap';
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  ui.scene.visible(false);
  line = null;
  for (const label of [T('chinUp'), '3', '2', '1']) {
    if (!alive()) return;
    ui.count.textContent = label;
    sfx(label === '3' || label === '2' || label === '1' ? 'click' : 'magic');
    await wait(label === T('chinUp') ? 900 : 700);
  }
  if (!alive()) return;
  ui.count.textContent = '';
  let url = null;
  try {
    // draw and read back in one task; the album listener composes from the same frame
    ctx.renderer.setRenderTarget(null);
    ctx.engine.render(0);
    url = ctx.renderer.domElement.toDataURL('image/jpeg', 0.9);
    ctx.bus.emit('photo:selfie', { id: s.id });
  } catch (e) {
    console.warn('[dates] photo failed', e);
  }
  sfx('camera');
  ui.snap();
  s.dismiss = ui.photo(url, `nocturne_${s.id}.jpg`, { alt: T('photoAlt'), save: T('save'), keep: T('lovely') }, () => {
    if (!alive()) return;
    s.dismiss = null;
    ui.scene.visible(true);
    go('beat0');
  });
}

function cycleCamera() {
  const s = session;
  if (!s || s.phase !== 'scene' || s.step === 'snap') return;
  const list = s.stage.shots;
  const now = s.override || s.view;
  s.override = list[(list.indexOf(now) + 1) % list.length];
  ctx.ui.toast(T(`shot_${s.override}`));
}

function reward() {
  const s = session;
  const key = `${s.id}_${s.dest.type}`;
  const done = ctx.state.get('dates.done', []);
  if (done.includes(key)) {
    ctx.affection.add(s.id, 2);
    return;
  }
  done.push(key);
  ctx.state.set('dates.done', done);
  ctx.affection.add(s.id, s.dest.type === data.mascots[s.id].favourite ? 12 : 8);
  const keep = s.script.keepsake;
  const item = { id: `date_${key}`, name: keep.name, icon: keep.icon, desc: keep.desc, kind: 'keepsake' };
  ctx.inventory.add(item);
  ui.keepsake(T('keepsake', { name: short(s.id) }), item);
  ctx.passport.stamp(`date_${key}`);
  sfx('win');
}

function endScene() {
  const s = session;
  line = null;
  ui.scene.hide();
  s.stage?.dispose();
  s.stage = null;
  s.dismiss = null;
  light.intensity = 0;
  ctx.camera.fov = s.fov ?? ctx.camera.fov;
  ctx.camera.updateProjectionMatrix();
  ctx.audio?.duck?.(false);
  if (s.dest.type === 'dance') ctx.audio?.music?.(null, { fade: 1.5 });
}

/** Back on the ground at the place you walked to, facing each other. */
function leaveScene(completed) {
  const s = session;
  s.phase = 'leaving';
  ui.fade(true);
  setTimeout(() => {
    if (session !== s) return;
    endScene();
    const { m, dest } = s;
    const goal = dest.goal;
    const front = dest.mark || dest.nook ? dest.yaw : yawTo(goal, s.path.at(Math.max(0, s.path.length - 3), _a));
    const mine = _a.set(goal.x + Math.sin(front) * 2.2, goal.y, goal.z + Math.cos(front) * 2.2);
    ctx.world.collide(mine, 0.4);
    ctx.player.teleport(mine, yawTo(mine, goal));
    m.pos.set(goal.x, goal.y + 0.04, goal.z);
    ctx.world.collide(m.pos, 0.45);
    m.yaw = yawTo(m.pos, ctx.player.position);
    ctx.player.release(OWNER);
    session = null;
    farewell(m, s.rig, 5, completed ? 'wave' : 'curtsy');
    ui.fade(false);
    ctx.bus.emit('date:end', { id: s.id, completed });
  }, 420);
}

function finish() {
  if (!session || session.phase !== 'scene') return;
  reward();
  leaveScene(true);
}

function stepBack() {
  const s = session;
  if (!s || s.phase !== 'scene') return;
  if (s.step === 'close') {
    finish();
    return;
  }
  aside(s.m, `${s.id}_date_letgo`);
  leaveScene(false);
}

// ---------------------------------------------------------------- per frame

function frameCamera(dt) {
  const s = session;
  const stage = s.stage;
  const cam = ctx.camera;
  const name = s.override || s.view;
  const player = ctx.player;
  let fov = 66;
  if (name === 'pov') {
    if (s.shot !== 'pov') {
      player.yaw = stage.povYaw();
      player.pitch = stage.povPitch;
      s.povRef = player.yaw;
    }
    const yaw = stage.povYaw() + wrapAngle(player.yaw - s.povRef);
    stage.povEye(cam.position);
    cam.rotation.set(player.pitch, yaw + Math.PI, 0, 'YXZ');
    s.snapped = true;
  } else {
    fov = stage.shot(name, _camPos, _camLook);
    if (stage.grounded) ctx.world.collide(_camPos, 0.25);
    _camPos.sub(stage.anchor);
    _camLook.sub(stage.anchor);
    const k = s.snapped ? 1 : 1 - Math.exp(-3.5 * dt);
    s.camPos = (s.camPos || new THREE.Vector3()).lerp(_camPos, k);
    s.camLook = (s.camLook || new THREE.Vector3()).lerp(_camLook, k);
    s.snapped = false;
    cam.position.copy(stage.anchor).add(s.camPos);
    cam.lookAt(_look.copy(stage.anchor).add(s.camLook));
  }
  s.shot = name;
  player.avatar.visible = name !== 'pov';
  hand.group.visible = hand.group.visible && s.dest.type !== 'carousel';
  cam.fov = name === 'pov' ? fov : damp(cam.fov, fov, 5, dt);
  cam.updateProjectionMatrix();

  // a soft key light from the camera's side
  if (light) {
    s.m.actor.headPosition(_a);
    _b.copy(cam.position).sub(_a).setY(0).normalize();
    light.position.copy(_a).addScaledVector(_b, 1.6);
    light.position.y += 0.5;
    light.intensity = damp(light.intensity, 0.16, 3, dt);
  }
}

function holdHands() {
  const s = session;
  const player = ctx.player;
  const { right } = s.rig;
  const on = right.weight > 0.55 && flatDist(player.position, s.m.pos) < 2.4;
  hand.show(on);
  if (!on) {
    player.limbs.armL?.scale.set(1, 1, 1);
    return;
  }
  const palm = right.palm;
  const lx = Math.cos(s.heading);
  const lz = -Math.sin(s.heading);
  const first = player.view === 'first';
  _a.set(
    player.position.x + lx * 0.3 + Math.sin(s.heading) * 0.12,
    player.position.y + (first ? 0.98 : 1.1),
    player.position.z + lz * 0.3 + Math.cos(s.heading) * 0.12);
  _b.copy(_a).sub(palm).setLength(0.025);
  hand.set(_a, _p.copy(palm).add(_b), { sleeve: first });
  if (!first) aimLimb(player.limbs.armL, palm);
}

function update(dt, t) {
  if (!ctx || !data) return;
  dt = Math.min(dt, 0.1);
  elapsed = t ?? elapsed + dt;
  spots.cull(ctx.camera);

  if (talk) {
    if (ctx.dialogue?.active !== talk.id) talk = null;
    else {
      const rig = rigOf(talk.m);
      rig.right.shoulder(_a);
      _b.copy(ctx.camera.position).sub(_a).setY(0).normalize();
      rig.right.target.copy(_a).addScaledVector(_b, rig.right.reach() * 0.86);
      rig.right.target.y = _a.y - 0.2;
      rig.right.want = 1;
    }
  }
  for (const [id, rig] of rigs) {
    if (talk?.id === id || session?.id === id) continue;
    rig.right.want = rig.left.want = 0;
  }
  if (leaving && (leaving.left -= dt) <= 0) {
    ctx.mascots.give(leaving.m.id);
    leaving = null;
  }

  const s = session;
  if (!s) return;
  if (s.phase === 'walk') {
    // someone else moved the guest (map travel, the finale): let her go quietly
    if (flatDist(ctx.player.position, s.last) > 5) {
      abort();
      return;
    }
    s.last.copy(ctx.player.position);
    if (!ctx.player.isLocked()) {
      holdHands();
      ui.walk.progress(s.s / (s.path.length || 1),
        `${short(s.id)} · ${placeLabel(s.id, s.dest.type)} · ${Math.max(0, Math.round(s.path.length - s.s))} m`);
    } else hand.show(false);
  } else if (s.stage) {
    hand.show(true);
    s.stage.update(dt, t, s.step);
    frameCamera(dt);
    if (line && line.n < line.words.length) {
      line.n = Math.min(line.words.length, line.n + line.cps * dt);
      ui.scene.setText(line.words, Math.floor(line.n));
    }
  }
}

// ---------------------------------------------------------------- input

function onKey(e) {
  if (!session || ctx.ui.isModalOpen()) return;
  if (e.metaKey || e.ctrlKey) return;
  if (session.phase === 'walk') {
    keys.add(e.code);
    if (e.code === 'KeyX') letGo();
    else if (e.code === 'KeyK') skip();
    return;
  }
  const eat = () => {
    e.preventDefault();
    e.stopImmediatePropagation();
  };
  const buttons = () => [...document.querySelectorAll('.nkd-scene .nd-choices button')];
  const digit = /^(?:Digit|Numpad)([1-9])$/.exec(e.code);
  if (e.code === 'Escape' || e.code === 'KeyX') {
    eat();
    if (session.dismiss) session.dismiss();
    else stepBack();
  } else if (digit) {
    eat();
    if (!e.repeat && session.step !== 'snap') buttons()[Number(digit[1]) - 1]?.click();
  } else if (e.code === 'Space' || e.code === 'Enter') {
    eat();
    if (session.dismiss) session.dismiss();
    else if (line && line.n < line.words.length) {
      line.n = line.words.length;
      ui.scene.setText(line.words, line.n);
    } else if (!e.repeat && buttons().length === 1) buttons()[0].click();
  } else if (e.code === 'KeyC') {
    eat();
    cycleCamera();
  } else if (/^(Key[WASDEVMJPQ]|Arrow\w+|Shift\w+)$/.test(e.code)) {
    eat();
  }
}

// ---------------------------------------------------------------- module

export default {
  id: 'dates',

  async init(c) {
    ctx = c;
    const response = await fetch(webURL('data/dates.json'), { cache: 'no-cache' });
    if (!response.ok) throw new Error(`dates.json ${response.status}`);
    data = await response.json();
    // conversations and call-outs look their words up in the dialogue table
    Object.assign((await loadDialogue()).lines, data.lines);
    router = createRouter(ctx);
    spots = createSpots(ctx, data, router);
    spots.build();
    ui = buildDateUI(ctx);
    hand = new GuestHand(ctx.scene);
    light = ctx.lights.dynamic({ color: '#ffd6c4', intensity: 0, radius: 7 });

    window.addEventListener('keydown', onKey, true);
    window.addEventListener('keyup', (e) => keys.delete(e.code));
    window.addEventListener('blur', () => keys.clear());
    ctx.bus.on('dialogue:start', () => declined.clear());
    ctx.bus.on('ride:start', abort);

    ctx.dates = {
      get active() { return !!session; },
      get state() {
        return session && { id: session.id, phase: session.phase, step: session.step, type: session.dest.type, s: session.s, length: session.path.length };
      },
      talkChoice,
      talkFoot,
      /** For tests and other modules: lead off straight away. */
      start(id, type) {
        const dest = destinations(id).find((x) => x.type === type);
        return dest ? begin(id, dest) : false;
      },
      destinations: (id) => destinations(id).map((d) => d.type),
      letGo,
      skip,
      rig: (id) => rigs.get(id) || null,
      route: (a, b) => router.find(a, b),
      nooks: () => [...spots.nooks.values()],
      stampName(stamp) {
        const m = /^date_([a-z]+)_([a-z]+)$/.exec(stamp);
        return m && CAST[m[1]] ? `${short(m[1])} · ${placeLabel(m[1], m[2])}` : null;
      },
      seal(stamp) {
        const m = /^date_([a-z]+)_([a-z]+)$/.exec(stamp);
        return m ? data.places[m[2]]?.icon || null : null;
      },
      passport() {
        return {
          title: T('passport'),
          ids: ctx.state.get('dates.done', []).map((k) => `date_${k}`),
          total: Object.values(data.mascots).reduce((n, cfg) => n + cfg.places.length, 0),
        };
      },
    };
  },

  update,
};
