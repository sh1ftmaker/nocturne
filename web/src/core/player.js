/**
 * The guest: walking, looking, the camera and the body.
 *
 * YAW CONVENTION: player.yaw is where the guest LOOKS, in the same convention as manifest marks
 * (rotation.y of a model that faces +Z):  forward = (sin yaw, 0, cos yaw).
 * yaw 0 = south (+Z), PI = north (-Z), PI/2 = east. Pitch positive = looking up.
 * The camera's own rotation is Euler(pitch, yaw + PI, 0, 'YXZ'). player.heading is where the BODY faces:
 * it turns towards the way you travel, so in third person you can look one way and walk another.
 *
 * Third person is the default: an over-the-shoulder boom that pulls back and rises when a mascot is close
 * (player.focus), and shortens before it would go through a wall. V switches to first person.
 *
 * While locked (player.lock(owner)) the core does not move the guest or touch the camera, but mouse look
 * keeps updating yaw / pitch so a ride or a hold can offer free look. lock(owner, { body: true }) keeps the
 * body on screen for whoever is now posing it (modules/together.js).
 */
import * as THREE from 'three';
import { createGuestBody } from '../people/guestBody.js';

const RADIUS = 0.4;
const EYE = 1.66;
const WALK = 4.2;
const RUN = 7.8;
const PITCH_MAX = 1.35;
const BOOM = 3.5;
export const BASE_FOV = 68;

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

export function createPlayer({ camera, canvas, scene, world, ui, audio, state, isActive }) {
  const position = new THREE.Vector3(0, 0, 140);
  const velocity = new THREE.Vector3();
  const shove = new THREE.Vector3();
  const owners = new Map(); // owner -> keeps the body visible
  const keys = new Set();
  const lookers = new Set();
  const fwd = new THREE.Vector3();
  const pivot = new THREE.Vector3();
  const dir = new THREE.Vector3();
  const side = new THREE.Vector3();
  const want = new THREE.Vector3();
  const probe = new THREE.Vector3();
  const _d = new THREE.Vector3();

  let yaw = Math.PI, pitch = 0, heading = Math.PI;
  let view = state.get('view', 'third') === 'first' ? 'first' : 'third';
  let third = view === 'third' ? 1 : 0; // eased
  let drag = null;
  let pilot = null; // (dt) => where to stand, while somebody leads you by the hand
  let bob = 0, stride = 0, boom = BOOM, speed = 0, running = false;
  let viewY = 0; // the camera follows the ground a little softly, so steps and kerbs do not jolt
  let focus = null, focusAge = 9, near = 0; // a mascot to keep in frame
  let faceAt = null;
  const input = { x: 0, z: 0 };
  // a thumb stick (core/touch.js): x right, z ahead, each -1..1, and how far it is pushed
  const stick = { x: 0, z: 0, run: false, on: false };

  // ------------------------------------------------------------ body
  const avatar = new THREE.Group();
  avatar.name = 'player_avatar';
  avatar.visible = false;
  scene.add(avatar);
  let body = null;
  const ready = createGuestBody(world, avatar).then((b) => { body = b; return b; })
    .catch((e) => { console.error('[player] no body', e); return null; });

  // ------------------------------------------------------------ input
  const typing = (t) => t instanceof HTMLInputElement || t instanceof HTMLTextAreaElement || t?.isContentEditable;
  window.addEventListener('keydown', (e) => {
    if (typing(e.target) || e.metaKey || e.ctrlKey) return;
    keys.add(e.code);
    if (e.code === 'KeyV' && !e.repeat && isActive() && !owners.size && !ui.isModalOpen()) {
      view = view === 'first' ? 'third' : 'first';
      state.set('view', view);
    }
    if (e.code.startsWith('Arrow') && isActive() && !ui.isModalOpen()) e.preventDefault();
  });
  window.addEventListener('keyup', (e) => keys.delete(e.code));
  window.addEventListener('blur', () => { keys.clear(); drag = null; });

  function look(dx, dy, sens) {
    yaw = wrap(yaw - dx * sens);
    pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, pitch - dy * sens));
    for (const fn of lookers) fn(dx * sens, dy * sens);
  }
  canvas.addEventListener('mousedown', (e) => {
    if (e.button !== 0 || !isActive() || ui.isModalOpen()) return;
    if (!document.pointerLockElement) drag = { x: e.clientX, y: e.clientY, moved: 0 };
  });
  window.addEventListener('mousemove', (e) => {
    if (!isActive() || ui.isModalOpen()) return;
    if (document.pointerLockElement === canvas) {
      // Chrome now and then reports a huge jump on lock; drop it.
      if (Math.abs(e.movementX) < 400 && Math.abs(e.movementY) < 400) look(e.movementX, e.movementY, 0.0022);
    } else if (drag) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      drag.x = e.clientX;
      drag.y = e.clientY;
      drag.moved += Math.abs(dx) + Math.abs(dy);
      look(dx, dy, 0.0042);
    }
  });
  window.addEventListener('mouseup', () => {
    if (drag && drag.moved < 5) ui.captureMouse();
    drag = null;
  });
  ui.onModalChange((open) => { if (open) { keys.clear(); drag = null; } });

  // ------------------------------------------------------------ camera
  /**
   * Puts the camera `dist` behind `at`, looking along (lookYaw, lookPitch), pulled in before anything
   * solid. Holds use it too, with their own pivot.
   */
  /** How far a boom from `at` can run before something solid (up to dist). */
  function boomReach(at, lookYaw, lookPitch, dist, shoulder = 0) {
    dir.set(Math.sin(lookYaw) * Math.cos(lookPitch), Math.sin(lookPitch), Math.cos(lookYaw) * Math.cos(lookPitch));
    side.set(-Math.cos(lookYaw), 0, Math.sin(lookYaw)).multiplyScalar(shoulder);
    for (let d = 0.5; d <= dist; d += 0.3) {
      probe.copy(at).addScaledVector(dir, -d).addScaledVector(side, Math.min(1, d));
      if (world.blocked(probe, 0.2)) return Math.max(0.35, d - 0.4);
    }
    return dist;
  }

  function boomCamera(at, lookYaw, lookPitch, dist, dt, shoulder = 0) {
    const reach = boomReach(at, lookYaw, lookPitch, dist, shoulder);
    boom += (reach - boom) * Math.min(1, dt * (reach < boom ? 20 : 3.5));
    camera.up.set(0, 1, 0);
    camera.rotation.set(lookPitch, lookYaw + Math.PI, 0, 'YXZ');
    camera.position.copy(at).addScaledVector(dir, -boom).addScaledVector(side, Math.min(1, boom));
    const floor = world.ground(camera.position.x, camera.position.z, at.y) + 0.3;
    if (camera.position.y < floor) camera.position.y = floor;
    return boom;
  }

  function placeCamera(dt) {
    third += ((view === 'third' ? 1 : 0) - third) * Math.min(1, dt * 7);
    if (third < 0.02) {
      camera.up.set(0, 1, 0);
      camera.rotation.set(pitch, yaw + Math.PI, 0, 'YXZ');
      camera.position.set(position.x, viewY + EYE + bob, position.z);
      boom = 0.3;
      return 0;
    }
    // a mascot within about four metres: back off and rise so all 2.45 m of her fits
    focusAge += dt;
    let wantNear = 0;
    if (focus && focusAge < 0.3) {
      const d = Math.hypot(focus.x - position.x, focus.z - position.z);
      wantNear = THREE.MathUtils.smoothstep(4.6 - d, 0, 2.6);
    }
    near += (wantNear - near) * Math.min(1, dt * 2.5);
    pivot.set(position.x, viewY + 1.5 + 0.55 * near, position.z);
    return boomCamera(pivot, yaw, pitch, (BOOM + 1.9 * near) * third, dt, (0.62 - 0.1 * near) * third);
  }

  // ------------------------------------------------------------ update
  function update(dt) {
    if (owners.size) {
      // somebody else has the guest; the body still breathes if it is on show
      if (body && avatar.visible) body.update(dt);
      return;
    }
    let ix = 0, iz = 0;
    let amount = 1;
    if (stick.on && isActive() && !ui.isModalOpen()) {
      ix = stick.x;
      iz = stick.z;
      amount = Math.min(1, Math.hypot(ix, iz));
    } else if (isActive() && !ui.isModalOpen()) {
      if (keys.has('KeyW') || keys.has('ArrowUp')) iz += 1;
      if (keys.has('KeyS') || keys.has('ArrowDown')) iz -= 1;
      if (keys.has('KeyD') || keys.has('ArrowRight')) ix += 1;
      if (keys.has('KeyA') || keys.has('ArrowLeft')) ix -= 1;
    }
    input.x = ix;
    input.z = iz;
    running = keys.has('ShiftLeft') || keys.has('ShiftRight') || (stick.on && stick.run);
    want.set(Math.sin(yaw) * iz - Math.cos(yaw) * ix, 0, Math.cos(yaw) * iz + Math.sin(yaw) * ix);
    const moving = want.lengthSq() > 0;
    if (moving) want.normalize().multiplyScalar(running ? RUN : WALK * Math.max(0.35, amount));
    // speed builds and bleeds off; it never just appears
    _d.copy(want).sub(velocity);
    const step = (moving ? (running ? 20 : 26) : 32) * dt;
    if (_d.length() > step) _d.setLength(step);
    velocity.add(_d);
    shove.multiplyScalar(Math.exp(-5 * dt));

    const sx = position.x, sz = position.z;
    const led = pilot?.(dt);
    if (led && dt > 0) {
      // looking around stays free; only the feet follow
      position.lerp(led, Math.min(1, dt * 9));
      world.collide(position, RADIUS);
      position.y = world.ground(position.x, position.z, Math.max(position.y, led.y ?? position.y));
      velocity.set((position.x - sx) / dt, 0, (position.z - sz) / dt);
    }
    const vx = velocity.x + shove.x, vz = velocity.z + shove.z;
    const dist = led || pilot ? 0 : Math.hypot(vx, vz) * dt;
    if (dist > 1e-4) {
      const steps = Math.max(1, Math.ceil(dist / 0.18));
      for (let i = 0; i < steps; i++) world.walk(position, vx * dt / steps, vz * dt / steps, RADIUS);
    }
    if (!world.hasGround) position.y = 0;
    const gap = position.y - viewY;
    viewY = Math.abs(gap) > 3 ? position.y : viewY + gap * Math.min(1, dt * 14);

    const moved = Math.hypot(position.x - sx, position.z - sz);
    speed = dt > 0 ? moved / dt : 0;

    // the body turns towards the way it travels; standing in a conversation it turns to her
    let turnTo = null;
    if (third < 0.5) turnTo = yaw;
    else if (speed > 0.5) turnTo = Math.atan2(position.x - sx, position.z - sz);
    else if (faceAt) turnTo = Math.atan2(faceAt.x - position.x, faceAt.z - position.z);
    if (turnTo !== null) heading += wrap(turnTo - heading) * Math.min(1, dt * (speed > 0.5 ? 11 : 5));

    let footfall = false;
    if (body) {
      avatar.position.copy(position);
      avatar.rotation.set(0, heading, 0);
      footfall = body.locomote(speed, dt, running && speed > WALK + 0.5);
      body.update(dt);
    } else if (speed > 0.4) {
      const before = Math.floor(stride / Math.PI);
      stride += moved * 2.4;
      footfall = Math.floor(stride / Math.PI) !== before;
    }
    if (footfall) audio.sfx('step_stone', { volume: running ? 0.3 : 0.18 });
    // the view only bobs when it is your own eyes
    const amp = third < 0.5 ? Math.min(1, speed / WALK) : 0;
    stride += third < 0.5 ? moved * 2.4 : 0;
    bob += (Math.sin(stride * 2) * 0.028 * amp - bob) * Math.min(1, dt * 14);

    const far = placeCamera(dt);
    avatar.visible = !!body && far > 0.75;
  }

  function showBody() {
    let on = false;
    for (const keep of owners.values()) on = on || keep;
    avatar.visible = on && !!body;
  }

  return {
    position,
    avatar,
    ready,
    get body() { return body; },
    get yaw() { return yaw; },
    set yaw(v) { yaw = wrap(v); },
    get pitch() { return pitch; },
    set pitch(v) { pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, v)); },
    get heading() { return heading; },
    set heading(v) { heading = wrap(v); },
    get view() { return view; },
    set view(v) { view = v === 'first' ? 'first' : 'third'; },
    get speed() { return speed; },
    get running() { return running; },
    /** What the movement keys ask for right now: x right, z ahead, each -1..1. */
    get input() { return input; },
    keys,
    get autopilot() { return pilot; },
    set autopilot(fn) { pilot = fn || null; velocity.set(0, 0, 0); },
    /** A point (her feet) the third-person camera should make room for; set it every frame she is near. */
    set focus(p) { focus = p; focusAge = p ? 0 : 9; },
    /** A point the body turns to when it stands still, or null. */
    set face(p) { faceAt = p; },
    radius: RADIUS,
    eyeHeight: EYE,
    forward(out) { return (out || fwd).set(Math.sin(yaw), 0, Math.cos(yaw)); },
    /** fn(dYaw, dPitch) in radians for every mouse movement that turned the view. */
    onLook(fn) { lookers.add(fn); return () => lookers.delete(fn); },
    /** Turn the view by a pointer movement of (dx, dy) px at `sens` radians per px (the touch look uses it). */
    look,
    /** The thumb stick: { x, z, run, on }; while `on`, it walks the guest instead of the keys. */
    stick,
    /** A shove that dies away (bounced off somebody large). */
    push(x, z) { shove.set(x, 0, z); velocity.set(0, 0, 0); },
    boomCamera,
    boomReach,
    lock(owner = 'anon', { body: keep = false } = {}) {
      owners.set(owner, keep);
      keys.clear();
      velocity.set(0, 0, 0);
      shove.set(0, 0, 0);
      body?.play('idle');
      showBody();
      ui.hud.classList.add('locked');
    },
    release(owner = 'anon') {
      owners.delete(owner);
      if (owners.size) { showBody(); return; }
      ui.hud.classList.remove('locked');
      camera.removeFromParent();
      if (camera.fov !== BASE_FOV) { camera.fov = BASE_FOV; camera.updateProjectionMatrix(); }
      world.collide(position, RADIUS);
      position.y = viewY = world.ground(position.x, position.z, position.y);
      avatar.scale.set(1, 1, 1);
      body?.squash.scale.set(1, 1, 1);
      placeCamera(1);
    },
    isLocked: () => owners.size > 0,
    teleport(p, newYaw) {
      position.copy(p);
      if (typeof newYaw === 'number') { yaw = heading = wrap(newYaw); pitch = 0; }
      velocity.set(0, 0, 0);
      world.collide(position, RADIUS);
      // p.y picks the level where surfaces overlap (a mark's own height); a bare y of 0 lands on the ground
      position.y = viewY = world.ground(position.x, position.z, p.y);
      if (!owners.size) { boom = BOOM; placeCamera(1); }
    },
    update,
  };
}
