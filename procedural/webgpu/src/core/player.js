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
const WALK = 4.2;         // without a physical body; with one, its own legs say (legs.walkSpeed, runSpeed)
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
  let legs = null; // the balancing body (physics/bodies.js) that does the walking: see `legs` below
  const eye = new THREE.Vector3(); // what the camera follows: the position without the sway of a real walk
  const drift = new THREE.Vector3(); // and how fast that is going
  let low = 0; // 0 standing .. 1 on the ground, for the camera's height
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
  // The colliders are boxes and posts with a height range, and world.blocked() reads a point as somebody's FEET (it
  // looks at what lies between 0.35 m and 1.6 m over it). A lens is a point at its own height, so it is asked twice,
  // once from below and once from above: only a collider that reaches both bands is round the lens. A counter
  // under the camera or an awning over it does not shorten the boom, a wall, a post or a thick awning does.
  const lens = new THREE.Vector3();
  function lensBlocked(p, r) {
    lens.copy(p);
    lens.y = p.y - 1.6;
    if (!world.blocked(lens, r)) return false;
    lens.y = p.y - 0.35;
    return world.blocked(lens, r);
  }
  const EDGE = 0.45; // what the boom keeps back from a wall: more than the lens's own 0.2 and the near plane
  function boomAt(at, d) {
    probe.copy(at).addScaledVector(dir, -d).addScaledVector(side, Math.min(1, d));
    return lensBlocked(probe, 0.25);
  }
  /** How far a boom from `at` can run before something solid (up to dist). It is exact to 2 cm, so a wall slid along never makes it jump. */
  function aim(lookYaw, lookPitch, shoulder) {
    dir.set(Math.sin(lookYaw) * Math.cos(lookPitch), Math.sin(lookPitch), Math.cos(lookYaw) * Math.cos(lookPitch));
    side.set(-Math.cos(lookYaw), 0, Math.sin(lookYaw)).multiplyScalar(shoulder);
  }
  function boomReach(at, lookYaw, lookPitch, dist, shoulder = 0) {
    aim(lookYaw, lookPitch, shoulder);
    let lo = 0, hit = -1;
    for (let d = 0.4; d <= dist + 0.2; d += 0.2) {
      if (boomAt(at, Math.min(d, dist))) { hit = Math.min(d, dist); break; }
      lo = Math.min(d, dist);
      if (d >= dist) break;
    }
    if (hit < 0) return dist;
    for (let i = 0; i < 5; i++) {
      const mid = (lo + hit) / 2;
      if (boomAt(at, mid)) hit = mid; else lo = mid;
    }
    return Math.max(0.35, Math.min(dist, lo - EDGE + 0.2));
  }

  let lift = 0; // how far the camera is held up over the ground, eased so a stair's treads do not tick through the view
  // The boom hangs over a shoulder. Walking along a wall on that side would press the lens into it and the boom
  // would shrink to nothing; so it moves to the other shoulder (or over the head) when that leaves more room.
  let shoulderNow = 0;
  const SIDES = [1, 0.5, 0, -0.5, -1];
  function pickShoulder(at, lookYaw, lookPitch, dist, shoulder) {
    if (Math.abs(shoulder) < 1e-3) return shoulder;
    let best = shoulder, bestReach = boomReach(at, lookYaw, lookPitch, dist, shoulder);
    if (bestReach >= dist * 0.9) return best;
    for (const k of SIDES.slice(1)) {
      const r = boomReach(at, lookYaw, lookPitch, dist, shoulder * k);
      if (r > bestReach + 0.25) { best = shoulder * k; bestReach = r; }
      if (r >= dist * 0.9) break;
    }
    return best;
  }
  function boomCamera(at, lookYaw, lookPitch, dist, dt, shoulder = 0) {
    const want = pickShoulder(at, lookYaw, lookPitch, dist, shoulder);
    shoulderNow = dt > 0 ? shoulderNow + (want - shoulderNow) * Math.min(1, dt * 12) : want;
    const reach = boomReach(at, lookYaw, lookPitch, dist, want); // the room that is wanted, the lens is on its way there
    aim(lookYaw, lookPitch, shoulderNow);
    boom += (reach - boom) * Math.min(1, dt * (reach < boom ? 16 : 3.5));
    camera.up.set(0, 1, 0);
    camera.rotation.set(lookPitch, lookYaw + Math.PI, 0, 'YXZ');
    camera.position.copy(at).addScaledVector(dir, -boom).addScaledVector(side, Math.min(1, boom));
    // over the ground: 0.3 m wanted, 0.2 m at the least; what is wanted comes and goes softly
    const g = world.ground(camera.position.x, camera.position.z, at.y);
    const need = Math.max(0, g + 0.3 - camera.position.y);
    lift += (need - lift) * Math.min(1, dt * (need > lift ? 18 : 6));
    if (!(dt > 0)) lift = need;
    camera.position.y += lift;
    if (camera.position.y < g + 0.2) camera.position.y = g + 0.2;
    return boom;
  }

  // A body that balances sways with every step: the camera goes the way it goes on average.
  function follow(dt, sx, sz) {
    const off = Math.hypot(position.x - eye.x, position.z - eye.z);
    if (!legs || !(dt > 0) || off > 2.5) { eye.copy(position); if (off > 2.5) drift.set(0, 0, 0); return; }
    const k = Math.min(1, dt * 7);
    drift.x += ((position.x - sx) / dt - drift.x) * k;
    drift.z += ((position.z - sz) / dt - drift.z) * k;
    const m = Math.min(1, dt * 6);
    eye.x += drift.x * dt; eye.z += drift.z * dt;
    eye.x += (position.x - eye.x) * m; eye.z += (position.z - eye.z) * m;
  }

  function placeCamera(dt) {
    if (!legs || !(dt > 0) || dt >= 1) eye.copy(position);
    third += ((view === 'third' ? 1 : 0) - third) * Math.min(1, dt * 7);
    if (third < 0.02) {
      camera.up.set(0, 1, 0);
      camera.rotation.set(pitch, yaw + Math.PI, 0, 'YXZ');
      camera.position.set(eye.x, viewY + (EYE + bob) * (1 - 0.62 * low), eye.z);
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
    pivot.set(eye.x, viewY + (1.5 + 0.55 * near) * (1 - 0.35 * low), eye.z);
    return boomCamera(pivot, yaw, pitch, (BOOM + 1.9 * near) * third, dt, (0.62 - 0.1 * near) * third);
  }

  // ------------------------------------------------------------ never lost
  // A guest who is somewhere with no floor, inside a solid, outside the world or boxed in with no way out is put
  // back where they last stood freely (a few seconds ago, before things went wrong). The world keeps walkers out of
  // all of these; this is for what gets through anyway (a ride that lets go badly, a collider moved by a build).
  const trail = []; // [x, y, z] stood freely, one a second, newest last
  const spot = new THREE.Vector3();
  const FREE = (p) => world.hasFloor(p.x, p.z) && !world.blocked(p, RADIUS - 0.05);
  let sampleT = 0, lostFor = 0, pushed = 0, pushedFrom = null;
  function trapped() {
    for (let i = 0; i < 8; i++) {
      const a = i * Math.PI / 4;
      spot.copy(position);
      if (world.walk(spot, Math.sin(a) * 0.3, Math.cos(a) * 0.3, RADIUS) && Math.hypot(spot.x - position.x, spot.z - position.z) > 0.15) return false;
    }
    return true;
  }
  function putBack(why) {
    const from = position.clone();
    if (!Number.isFinite(from.x + from.y + from.z)) from.set(0, 0, 0);
    const to = trail.length > 3 ? trail[trail.length - 4] : trail[0] || (world.layout?.spawn?.pos ?? [0, 0, 95]);
    position.set(to[0], to[1], to[2]);
    world.collide(position, RADIUS);
    position.y = viewY = world.ground(position.x, position.z, to[1]);
    velocity.set(0, 0, 0);
    shove.set(0, 0, 0);
    boom = BOOM;
    lostFor = pushed = 0;
    trail.length = 0;
    console.info(`[player] put back (${why}) from ${from.x.toFixed(1)},${from.y.toFixed(1)},${from.z.toFixed(1)}`);
  }
  function watch(dt, pushing) {
    if (!(dt > 0)) return;
    const bad = !Number.isFinite(position.x + position.y + position.z) || position.y < -40;
    if (bad) { trail.length = 0; putBack('lost'); return; }
    const free = FREE(position);
    lostFor = free ? 0 : lostFor + dt;
    if (lostFor > 0.6) { putBack('no floor or inside something'); return; }
    // asked to move for 2.5 s without getting anywhere, with every direction shut: stuck
    if (pushing) {
      if (!pushedFrom) pushedFrom = position.clone();
      pushed += dt;
      if (pushed > 2.5) {
        if (Math.hypot(position.x - pushedFrom.x, position.z - pushedFrom.z) < 0.4 && trapped()) { putBack('boxed in'); pushedFrom = null; return; }
        pushed = 0;
        pushedFrom = null;
      }
    } else { pushed = 0; pushedFrom = null; }
    sampleT += dt;
    if (sampleT >= 1 && free) {
      sampleT = 0;
      trail.push([position.x, position.y, position.z]);
      if (trail.length > 8) trail.shift();
    }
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
    if (moving) want.normalize().multiplyScalar(running ? legs?.runSpeed || RUN : (legs?.walkSpeed || WALK) * Math.max(0.35, amount));
    // speed builds and bleeds off; it never just appears
    _d.copy(want).sub(velocity);
    const step = (moving ? (running ? 20 : 26) : 32) * dt;
    if (_d.length() > step) _d.setLength(step);
    velocity.add(_d);
    shove.multiplyScalar(Math.exp(-5 * dt));

    const sx = position.x, sz = position.z;
    const led = pilot?.(dt);
    let carried = false;
    if (legs && dt > 0) {
      // led by the hand: the way there is what the legs are asked for
      if (led) {
        want.set(led.x - position.x, 0, led.z - position.z).multiplyScalar(3.5);
        if (want.length() > RUN) want.setLength(RUN);
        velocity.copy(want);
      } else if (pilot) velocity.set(0, 0, 0);
      _d.copy(velocity).add(shove);
      carried = legs.walk(_d, dt, { run: running, face: pilot ? null : faceAt });
      low += (legs.low - low) * Math.min(1, dt * 5);
    } else low = 0;
    if (carried) {
      // the feet are where the body has got to
    } else if (led && dt > 0) {
      // looking around stays free; only the feet follow
      position.lerp(led, Math.min(1, dt * 9));
      world.collide(position, RADIUS);
      position.y = world.ground(position.x, position.z, Math.max(position.y, led.y ?? position.y));
      velocity.set((position.x - sx) / dt, 0, (position.z - sz) / dt);
    }
    const vx = velocity.x + shove.x, vz = velocity.z + shove.z;
    const dist = led || pilot || carried ? 0 : Math.hypot(vx, vz) * dt;
    if (dist > 1e-4) {
      const steps = Math.max(1, Math.ceil(dist / 0.18));
      for (let i = 0; i < steps; i++) world.walk(position, vx * dt / steps, vz * dt / steps, RADIUS);
    }
    if (!world.hasGround) position.y = 0;
    else if (!led && !pilot) watch(dt, moving);
    const gap = position.y - viewY;
    viewY = Math.abs(gap) > 3 ? position.y : viewY + gap * Math.min(1, dt * 14);

    const moved = Math.hypot(position.x - sx, position.z - sz);
    speed = !(dt > 0) ? 0 : carried ? speed + (moved / dt - speed) * Math.min(1, dt * 12) : moved / dt;
    follow(dt, sx, sz);

    // the body turns towards the way it travels; standing in a conversation it turns to her
    let turnTo = null;
    if (carried) turnTo = legs.yaw;
    else if (third < 0.5) turnTo = yaw;
    else if (speed > 0.5) turnTo = Math.atan2(position.x - sx, position.z - sz);
    else if (faceAt) turnTo = Math.atan2(faceAt.x - position.x, faceAt.z - position.z);
    if (turnTo !== null) heading += wrap(turnTo - heading) * Math.min(1, dt * (speed > 0.5 ? 11 : 5));

    let footfall = false;
    if (body) {
      avatar.position.copy(position);
      avatar.rotation.set(0, heading, 0);
      footfall = body.locomote(speed, dt, running && speed > WALK + 0.5);
      body.update(dt);
      if (carried) footfall = legs.pose(dt);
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
    /**
     * The body that walks for the guest, or null (then the guest's position is moved and clips play the steps):
     * { walk(velocity, dt, { run, face }) moves `position` to where the body is and returns whether it has one,
     *   pose(dt) after the clips: lays the body's pose over the skeleton and returns whether a foot came down,
     *   yaw, low: 0 upright .. 1 lying }
     */
    set legs(l) { legs = l; },
    get legs() { return legs; },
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
    /** A small shove added to whatever the guest is doing (a body knocked into on the way). */
    nudge(x, z) { shove.x += x; shove.z += z; },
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
