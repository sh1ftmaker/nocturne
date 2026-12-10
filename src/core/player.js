/**
 * Walking, looking and the camera.
 *
 * YAW CONVENTION: player.yaw is the heading the player FACES, in the same convention as manifest
 * marks (rotation.y of a model that faces +Z):  forward = (sin yaw, 0, cos yaw).
 * yaw 0 = south (+Z), PI = north (-Z), PI/2 = east. Pitch positive = looking up.
 * The camera's own rotation is Euler(pitch, yaw + PI, 0, 'YXZ').
 *
 * While locked (player.lock(owner)) the core does not move the player or touch the camera, but
 * mouse look keeps updating player.yaw / player.pitch so a ride can offer free look.
 */
import * as THREE from 'three';

const RADIUS = 0.4;
const EYE = 1.66;
const WALK = 4.4;
const RUN = 8.6;
const PITCH_MAX = 1.35;
export const BASE_FOV = 68;

export function createPlayer({ camera, canvas, scene, world, ui, audio, state, isActive }) {
  const position = new THREE.Vector3(0, 0, 140);
  const velocity = new THREE.Vector3();
  const owners = new Set();
  const keys = new Set();
  const fwd = new THREE.Vector3();
  const head = new THREE.Vector3();
  const dir = new THREE.Vector3();
  const side = new THREE.Vector3();
  const want = new THREE.Vector3();
  const probe = new THREE.Vector3();

  let yaw = Math.PI, pitch = 0;
  let view = state.get('view', 'first') === 'third' ? 'third' : 'first';
  let drag = null;
  let pilot = null; // (dt) => where to stand, while somebody leads you by the hand
  let stride = 0, bob = 0, boom = 4.2;
  let viewY = 0; // the camera follows the ground a little softly, so steps and kerbs do not jolt

  // ------------------------------------------------------------ avatar (third person)
  const avatar = new THREE.Group();
  avatar.name = 'player_avatar';
  const limbs = {};
  const coat = new THREE.MeshStandardMaterial({ color: 0x2a1c44, roughness: 0.55, metalness: 0.2 });
  const trim = new THREE.MeshStandardMaterial({ color: 0xe6b455, roughness: 0.3, metalness: 1 });
  const skin = new THREE.MeshStandardMaterial({ color: 0xb98a74, roughness: 0.8 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x14101c, roughness: 0.7 });
  function buildAvatar() {
    const part = (geo, mat, x, y, z, parent = avatar) => {
      const m = new THREE.Mesh(geo, mat);
      m.position.set(x, y, z);
      parent.add(m);
      return m;
    };
    part(new THREE.CapsuleGeometry(0.21, 0.5, 4, 12), coat, 0, 1.17, 0);
    part(new THREE.CylinderGeometry(0.2, 0.31, 0.45, 14, 1, true), coat, 0, 0.88, 0);
    part(new THREE.TorusGeometry(0.215, 0.018, 6, 20), trim, 0, 0.98, 0).rotation.x = Math.PI / 2;
    part(new THREE.SphereGeometry(0.14, 16, 12), skin, 0, 1.65, 0);
    part(new THREE.SphereGeometry(0.152, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.56), dark, 0, 1.665, -0.012);
    for (const [name, x, y, len, r, mat] of [
      ['legL', 0.11, 0.9, 0.72, 0.085, dark], ['legR', -0.11, 0.9, 0.72, 0.085, dark],
      ['armL', 0.27, 1.42, 0.55, 0.06, coat], ['armR', -0.27, 1.42, 0.55, 0.06, coat],
    ]) {
      const g = new THREE.Group();
      g.position.set(x, y, 0);
      part(new THREE.CapsuleGeometry(r, len - r, 3, 8), mat, 0, -len / 2 - 0.02, 0, g);
      avatar.add(g);
      limbs[name] = g;
    }
  }
  buildAvatar();
  // swap in one of the park's guest figures when guests.glb is there
  world.load('assets/glb/guests.glb').then((gltf) => {
    const find = (n) => gltf?.scene.getObjectByName(n);
    const parts = ['body_0', 'legL_0', 'legR_0', 'armL_0', 'armR_0'].map(find);
    if (parts.some((p) => !p)) return;
    avatar.clear();
    const [body, legL, legR, armL, armR] = parts;
    const ox = body.position.x, oz = body.position.z;
    for (const p of parts) { p.position.x -= ox; p.position.z -= oz; avatar.add(p); }
    Object.assign(limbs, { legL, legR, armL, armR });
  });
  avatar.visible = false;
  scene.add(avatar);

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
    yaw = THREE.MathUtils.euclideanModulo(yaw - dx * sens + Math.PI, Math.PI * 2) - Math.PI;
    pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, pitch - dy * sens));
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

  // ------------------------------------------------------------ update
  function placeCamera(dt) {
    camera.up.set(0, 1, 0);
    camera.rotation.set(pitch, yaw + Math.PI, 0, 'YXZ');
    if (view === 'first') {
      camera.position.set(position.x, viewY + EYE + bob, position.z);
      return;
    }
    head.set(position.x, viewY + 1.7, position.z);
    dir.set(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
    side.set(-Math.cos(yaw), 0, Math.sin(yaw)).multiplyScalar(0.45);
    let reach = 4.2;
    for (let d = 0.7; d <= 4.2; d += 0.35) {
      probe.copy(head).addScaledVector(dir, -d).add(side);
      if (world.blocked(probe, 0.18)) { reach = Math.max(0.6, d - 0.35); break; }
    }
    boom += (reach - boom) * Math.min(1, dt * (reach < boom ? 18 : 4));
    camera.position.copy(head).addScaledVector(dir, -boom).add(side);
    camera.position.y = Math.max(world.ground(camera.position.x, camera.position.z, head.y) + 0.35, camera.position.y);
  }

  function update(dt) {
    if (owners.size) return;
    let ix = 0, iz = 0;
    if (isActive() && !ui.isModalOpen()) {
      if (keys.has('KeyW') || keys.has('ArrowUp')) iz += 1;
      if (keys.has('KeyS') || keys.has('ArrowDown')) iz -= 1;
      if (keys.has('KeyD') || keys.has('ArrowRight')) ix += 1;
      if (keys.has('KeyA') || keys.has('ArrowLeft')) ix -= 1;
    }
    const run = keys.has('ShiftLeft') || keys.has('ShiftRight');
    want.set(Math.sin(yaw) * iz - Math.cos(yaw) * ix, 0, Math.cos(yaw) * iz + Math.sin(yaw) * ix);
    if (want.lengthSq() > 0) want.normalize().multiplyScalar(run ? RUN : WALK);
    velocity.lerp(want, 1 - Math.exp(-dt * 12));

    const sx = position.x, sz = position.z;
    const led = pilot?.(dt);
    if (led && dt > 0) {
      // looking around stays free; only the feet follow
      position.lerp(led, Math.min(1, dt * 9));
      world.collide(position, RADIUS);
      position.y = world.ground(position.x, position.z, Math.max(position.y, led.y ?? position.y));
      velocity.set((position.x - sx) / dt, 0, (position.z - sz) / dt);
    }
    const dist = led || pilot ? 0 : velocity.length() * dt;
    if (dist > 1e-4) {
      const steps = Math.max(1, Math.ceil(dist / 0.18));
      for (let i = 0; i < steps; i++) {
        world.walk(position, velocity.x * dt / steps, velocity.z * dt / steps, RADIUS);
      }
    }
    if (!world.hasGround) position.y = 0;
    const gap = position.y - viewY;
    viewY = Math.abs(gap) > 3 ? position.y : viewY + gap * Math.min(1, dt * 14);

    const moved = Math.hypot(position.x - sx, position.z - sz);
    const speed = dt > 0 ? moved / dt : 0;
    if (speed > 0.4) {
      const before = Math.floor(stride / Math.PI);
      stride += moved * (run ? 2.0 : 2.5);
      if (Math.floor(stride / Math.PI) !== before) audio.sfx('step_stone', { volume: run ? 0.3 : 0.18 });
    }
    const amp = Math.min(1, speed / WALK);
    bob += (Math.sin(stride * 2) * 0.028 * amp - bob) * Math.min(1, dt * 14);

    avatar.visible = view === 'third';
    if (avatar.visible) {
      avatar.position.copy(position);
      const heading = speed > 0.4 ? Math.atan2(velocity.x, velocity.z) : yaw;
      const diff = THREE.MathUtils.euclideanModulo(heading - avatar.rotation.y + Math.PI, Math.PI * 2) - Math.PI;
      avatar.rotation.y += diff * Math.min(1, dt * 10);
      const swing = Math.sin(stride) * 0.6 * amp;
      limbs.legL.rotation.x = swing;
      limbs.legR.rotation.x = -swing;
      limbs.armL.rotation.x = -swing * 0.7;
      limbs.armR.rotation.x = swing * 0.7;
    }
    placeCamera(dt);
  }

  return {
    position,
    avatar,
    get yaw() { return yaw; },
    set yaw(v) { yaw = v; },
    get pitch() { return pitch; },
    set pitch(v) { pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, v)); },
    get view() { return view; },
    get limbs() { return limbs; },
    get autopilot() { return pilot; },
    set autopilot(fn) { pilot = fn || null; velocity.set(0, 0, 0); },
    set view(v) { view = v === 'third' ? 'third' : 'first'; },
    radius: RADIUS,
    eyeHeight: EYE,
    forward(out) { return (out || fwd).set(Math.sin(yaw), 0, Math.cos(yaw)); },
    lock(owner = 'anon') {
      owners.add(owner);
      keys.clear();
      velocity.set(0, 0, 0);
      avatar.visible = false;
      ui.hud.classList.add('locked');
    },
    release(owner = 'anon') {
      owners.delete(owner);
      if (owners.size) return;
      ui.hud.classList.remove('locked');
      camera.removeFromParent();
      if (camera.fov !== BASE_FOV) { camera.fov = BASE_FOV; camera.updateProjectionMatrix(); }
      world.collide(position, RADIUS);
      position.y = viewY = world.ground(position.x, position.z, position.y);
      placeCamera(1);
    },
    isLocked: () => owners.size > 0,
    teleport(p, newYaw) {
      position.copy(p);
      if (typeof newYaw === 'number') { yaw = newYaw; avatar.rotation.y = newYaw; pitch = 0; }
      velocity.set(0, 0, 0);
      world.collide(position, RADIUS);
      // p.y picks the level where surfaces overlap (a mark's own height); a bare y of 0 lands on the ground
      position.y = viewY = world.ground(position.x, position.z, p.y);
      if (!owners.size) placeCamera(1);
    },
    update,
  };
}
