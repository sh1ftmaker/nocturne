// Nocturne WebGPU Controls: Third-Person Avatar + Follow Camera + First-Person (V) + Fly (F) + Orbit + Colliders
import * as THREE from 'three/webgpu';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { LANDS } from './config.js';

const PLAYER_RADIUS = 0.4;
const EYE_HEIGHT = 1.66;
const WALK_SPEED = 4.2;
const RUN_SPEED = 7.5;
const FLY_SPEED = 16.0;
const FLY_SPRINT_MULT = 2.0;
const JUMP_VEL = 5.5;
const GRAVITY = 16.0;
const PITCH_MAX = 1.35;

// Third-person follow camera (distance = 4.6m, ~2.1m camera height at default pitch)
const THIRD_DIST = 4.6;
const THIRD_PIVOT_Y = 1.55;
const THIRD_SHOULDER = 0.35;
const DEFAULT_PITCH = -0.12;

// Park world bounds (matches Golden Checkpoint layout)
const BOUNDS = { x0: -98, x1: 98, z0: -102, z1: 98 };
const FALLBACK_SPAWN = { pos: [0, 0, 88], yaw: Math.PI };
const COLLIDER_CELL = 8;

const wrapAngle = (a) => Math.atan2(Math.sin(a), Math.cos(a));

/**
 * Spatial-hashed 2D collider grid supporting circle & oriented-box COLLIDER marks
 * from Golden Checkpoint land manifests (matches src/core/world.js push/collide).
 */
function createColliderIndex() {
  const grid = new Map();
  const key = (i, j) => (i + 512) * 1024 + (j + 512);
  let count = 0;

  function insert(c, ex, ez) {
    const i0 = Math.floor((c.x - ex) / COLLIDER_CELL);
    const i1 = Math.floor((c.x + ex) / COLLIDER_CELL);
    const j0 = Math.floor((c.z - ez) / COLLIDER_CELL);
    const j1 = Math.floor((c.z + ez) / COLLIDER_CELL);
    for (let i = i0; i <= i1; i++) {
      for (let j = j0; j <= j1; j++) {
        const k = key(i, j);
        let bucket = grid.get(k);
        if (!bucket) {
          bucket = [];
          grid.set(k, bucket);
        }
        bucket.push(c);
      }
    }
    count++;
  }

  function addCircle(x, z, r, y0 = -Infinity, y1 = Infinity) {
    insert({ box: false, x, z, r, y0, y1 }, r, r);
  }

  function addBox(x, z, w, d, yaw = 0, y0 = -Infinity, y1 = Infinity) {
    const c = Math.cos(yaw);
    const s = Math.sin(yaw);
    const hw = w * 0.5;
    const hd = d * 0.5;
    const ex = Math.abs(c) * hw + Math.abs(s) * hd;
    const ez = Math.abs(s) * hw + Math.abs(c) * hd;
    insert({ box: true, x, z, hw, hd, c, s, y0, y1 }, ex, ez);
  }

  function addFromMark(m) {
    if (!m || m.kind !== 'COLLIDER' || !Array.isArray(m.pos)) return;
    const p = m.props || {};
    const y0 = typeof p.y0 === 'number' ? p.y0 : -Infinity;
    const y1 = typeof p.y1 === 'number' ? p.y1 : Infinity;
    if (m.id === 'circle') {
      addCircle(m.pos[0], m.pos[2], p.r || 0.5, y0, y1);
    } else {
      addBox(m.pos[0], m.pos[2], p.w || 1, p.d || 1, m.yaw || 0, y0, y1);
    }
  }

  function push(pos, radius, c) {
    if (pos.y + 1.6 < c.y0 || pos.y + 0.35 > c.y1) return false;
    if (!c.box) {
      const dx = pos.x - c.x;
      const dz = pos.z - c.z;
      const min = c.r + radius;
      const d2 = dx * dx + dz * dz;
      if (d2 >= min * min) return false;
      const d = Math.sqrt(d2);
      if (d < 1e-5) {
        pos.x = c.x + min;
        return true;
      }
      pos.x = c.x + (dx / d) * min;
      pos.z = c.z + (dz / d) * min;
      return true;
    }
    const dx = pos.x - c.x;
    const dz = pos.z - c.z;
    let lx = dx * c.c - dz * c.s;
    let lz = dx * c.s + dz * c.c;
    const qx = Math.max(-c.hw, Math.min(c.hw, lx));
    const qz = Math.max(-c.hd, Math.min(c.hd, lz));
    const ex = lx - qx;
    const ez = lz - qz;
    const d2 = ex * ex + ez * ez;
    if (d2 >= radius * radius) return false;
    if (d2 > 1e-8) {
      const d = Math.sqrt(d2);
      lx = qx + (ex / d) * radius;
      lz = qz + (ez / d) * radius;
    } else if (c.hw - Math.abs(lx) < c.hd - Math.abs(lz)) {
      lx = (lx < 0 ? -1 : 1) * (c.hw + radius);
    } else {
      lz = (lz < 0 ? -1 : 1) * (c.hd + radius);
    }
    pos.x = c.x + lx * c.c + lz * c.s;
    pos.z = c.z - lx * c.s + lz * c.c;
    return true;
  }

  function collide(pos, radius = PLAYER_RADIUS) {
    if (count > 0) {
      for (let pass = 0; pass < 3; pass++) {
        let hit = false;
        const i0 = Math.floor((pos.x - radius) / COLLIDER_CELL);
        const i1 = Math.floor((pos.x + radius) / COLLIDER_CELL);
        const j0 = Math.floor((pos.z - radius) / COLLIDER_CELL);
        const j1 = Math.floor((pos.z + radius) / COLLIDER_CELL);
        for (let i = i0; i <= i1; i++) {
          for (let j = j0; j <= j1; j++) {
            const bucket = grid.get(key(i, j));
            if (!bucket) continue;
            for (const c of bucket) {
              if (push(pos, radius, c)) hit = true;
            }
          }
        }
        if (!hit) break;
      }
    }
    pos.x = THREE.MathUtils.clamp(pos.x, BOUNDS.x0 + radius, BOUNDS.x1 - radius);
    pos.z = THREE.MathUtils.clamp(pos.z, BOUNDS.z0 + radius, BOUNDS.z1 - radius);
    return pos;
  }

  const probe = new THREE.Vector3();
  function blocked(pos, radius = 0.22) {
    if (count === 0) return false;
    probe.copy(pos);
    collide(probe, radius);
    return Math.abs(probe.x - pos.x) + Math.abs(probe.z - pos.z) > 1e-4;
  }

  return { addFromMark, collide, blocked, get count() { return count; } };
}

/**
 * Stylized third-person player figure matching Nocturne's guest silhouette:
 * head + dark hair cap, cream shirt torso, dark trousers legs, arms with subtle swing.
 * Local space: feet at y = 0, facing +Z.
 */
function buildPlayerAvatar() {
  const root = new THREE.Group();
  root.name = 'player_avatar';

  const skinMat = new THREE.MeshStandardMaterial({ color: 0xe6bfa0, roughness: 0.65, metalness: 0.02 });
  const hairMat = new THREE.MeshStandardMaterial({ color: 0x26212c, roughness: 0.78, metalness: 0.04 });
  const shirtMat = new THREE.MeshStandardMaterial({ color: 0xf0e6d2, roughness: 0.74, metalness: 0.02 });
  const collarMat = new THREE.MeshStandardMaterial({ color: 0xd9cbb2, roughness: 0.78, metalness: 0.02 });
  const trouserMat = new THREE.MeshStandardMaterial({ color: 0x232838, roughness: 0.82, metalness: 0.04 });
  const shoeMat = new THREE.MeshStandardMaterial({ color: 0x171922, roughness: 0.6, metalness: 0.08 });

  const bodyRig = new THREE.Group();
  root.add(bodyRig);

  // Pelvis / hips
  const hips = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.14, 0.2), trouserMat);
  hips.position.set(0, 0.86, 0);
  bodyRig.add(hips);

  // Torso (cream shirt)
  const torso = new THREE.Group();
  torso.position.set(0, 0.93, 0);
  bodyRig.add(torso);

  const chest = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.48, 0.22), shirtMat);
  chest.position.set(0, 0.24, 0);
  torso.add(chest);

  const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.1, 0.05, 12), collarMat);
  collar.position.set(0, 0.49, 0);
  torso.add(collar);

  // Neck & Head
  const headGroup = new THREE.Group();
  headGroup.position.set(0, 0.52, 0);
  torso.add(headGroup);

  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.058, 0.08, 10), skinMat);
  neck.position.set(0, 0.03, 0);
  headGroup.add(neck);

  const head = new THREE.Mesh(new THREE.SphereGeometry(0.135, 16, 12), skinMat);
  head.scale.set(0.95, 1.05, 0.98);
  head.position.set(0, 0.17, 0);
  headGroup.add(head);

  const hair = new THREE.Mesh(
    new THREE.SphereGeometry(0.142, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.62),
    hairMat,
  );
  hair.position.set(0, 0.185, -0.012);
  hair.rotation.x = -0.18;
  headGroup.add(hair);

  // Arms (pivoted at shoulders)
  function makeArm(sideSign) {
    const pivot = new THREE.Group();
    pivot.position.set(sideSign * 0.23, 0.43, 0);
    const sleeve = new THREE.Mesh(new THREE.CapsuleGeometry(0.052, 0.22, 6, 10), shirtMat);
    sleeve.position.set(0, -0.14, 0);
    pivot.add(sleeve);

    const forearm = new THREE.Mesh(new THREE.CapsuleGeometry(0.042, 0.2, 6, 10), skinMat);
    forearm.position.set(0, -0.37, 0.01);
    pivot.add(forearm);

    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.044, 10, 8), skinMat);
    hand.position.set(0, -0.5, 0.015);
    pivot.add(hand);

    torso.add(pivot);
    return pivot;
  }

  const armL = makeArm(1);
  const armR = makeArm(-1);

  // Legs (pivoted at hips)
  function makeLeg(sideSign) {
    const pivot = new THREE.Group();
    pivot.position.set(sideSign * 0.095, 0.82, 0);

    const thigh = new THREE.Mesh(new THREE.CapsuleGeometry(0.068, 0.3, 6, 10), trouserMat);
    thigh.position.set(0, -0.2, 0);
    pivot.add(thigh);

    const shin = new THREE.Mesh(new THREE.CapsuleGeometry(0.056, 0.3, 6, 10), trouserMat);
    shin.position.set(0, -0.56, 0);
    pivot.add(shin);

    const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.08, 0.2), shoeMat);
    shoe.position.set(0, -0.78, 0.035);
    pivot.add(shoe);

    bodyRig.add(pivot);
    return pivot;
  }

  const legL = makeLeg(1);
  const legR = makeLeg(-1);

  let walkPhase = 0;
  let idleTime = 0;

  function animate(dt, speed, running, airborne) {
    idleTime += dt;
    const moveBlend = THREE.MathUtils.clamp(speed / WALK_SPEED, 0, 1.35);

    if (airborne) {
      legL.rotation.x = THREE.MathUtils.lerp(legL.rotation.x, 0.28, Math.min(1, dt * 10));
      legR.rotation.x = THREE.MathUtils.lerp(legR.rotation.x, -0.22, Math.min(1, dt * 10));
      armL.rotation.x = THREE.MathUtils.lerp(armL.rotation.x, -0.45, Math.min(1, dt * 10));
      armR.rotation.x = THREE.MathUtils.lerp(armR.rotation.x, -0.45, Math.min(1, dt * 10));
      bodyRig.position.y = THREE.MathUtils.lerp(bodyRig.position.y, 0.04, Math.min(1, dt * 10));
      torso.rotation.x = THREE.MathUtils.lerp(torso.rotation.x, 0.06, Math.min(1, dt * 10));
      return;
    }

    if (speed > 0.15) {
      walkPhase += dt * (running ? 11.2 : 7.8) * Math.min(1.25, Math.max(0.55, moveBlend));
      const swing = Math.sin(walkPhase);
      const legAmp = (running ? 0.62 : 0.42) * Math.min(1, moveBlend);
      const armAmp = (running ? 0.56 : 0.34) * Math.min(1, moveBlend);

      legL.rotation.x = swing * legAmp;
      legR.rotation.x = -swing * legAmp;
      armL.rotation.x = -swing * armAmp;
      armR.rotation.x = swing * armAmp;
      armL.rotation.z = 0.06;
      armR.rotation.z = -0.06;

      bodyRig.position.y = Math.abs(Math.sin(walkPhase)) * (running ? 0.05 : 0.028);
      torso.rotation.x = THREE.MathUtils.lerp(torso.rotation.x, running ? 0.1 : 0.04, Math.min(1, dt * 10));
      torso.rotation.y = Math.cos(walkPhase) * 0.05 * Math.min(1, moveBlend);
    } else {
      const k = Math.min(1, dt * 10);
      legL.rotation.x = THREE.MathUtils.lerp(legL.rotation.x, 0, k);
      legR.rotation.x = THREE.MathUtils.lerp(legR.rotation.x, 0, k);
      armL.rotation.x = THREE.MathUtils.lerp(armL.rotation.x, Math.sin(idleTime * 1.4) * 0.025, k);
      armR.rotation.x = THREE.MathUtils.lerp(armR.rotation.x, -Math.sin(idleTime * 1.4) * 0.025, k);
      armL.rotation.z = 0.05;
      armR.rotation.z = -0.05;
      bodyRig.position.y = Math.sin(idleTime * 1.9) * 0.008;
      torso.rotation.x = THREE.MathUtils.lerp(torso.rotation.x, 0, k);
      torso.rotation.y = THREE.MathUtils.lerp(torso.rotation.y, 0, k);
    }
  }

  return { root, animate };
}

export function createCameraController({
  camera,
  scene = null,
  domElement,
  canvas = null,
  sampleGroundHeight = null,
  ground = null,
  colliders: initialColliders = null,
  lands = LANDS,
  onModeChange = null,
  onViewChange = null,
} = {}) {
  const el = domElement || canvas;
  const getGround = sampleGroundHeight || ground;

  const orbit = new OrbitControls(camera, el);
  orbit.enableDamping = true;
  orbit.dampingFactor = 0.08;
  orbit.maxDistance = 180;
  orbit.minDistance = 2;
  orbit.enabled = false;

  // Spatial-hashed COLLIDER index (populated from initialColliders + ../data/manifest/*.json)
  const colliderIndex = createColliderIndex();
  if (Array.isArray(initialColliders)) {
    for (const m of initialColliders) colliderIndex.addFromMark(m);
  }

  // Stylized third-person player avatar
  const avatarRig = buildPlayerAvatar();
  const avatar = avatarRig.root;
  let attachedScene = null;

  function attachToScene(targetScene) {
    if (!targetScene || attachedScene === targetScene) return;
    targetScene.add(avatar);
    attachedScene = targetScene;
  }
  if (scene) attachToScene(scene);

  // State
  let mode = 'walk'; // 'walk' | 'fly' | 'orbit'
  let view = 'third'; // 'third' | 'first' (default third-person matching /procedural/)
  let thirdBlend = 1.0;

  // Yaw convention matches /procedural/src/core/player.js & manifest marks:
  // forward = (sin(yaw), 0, cos(yaw)); yaw = PI faces North (-Z)
  let yaw = FALLBACK_SPAWN.yaw;
  let pitch = DEFAULT_PITCH;
  let heading = FALLBACK_SPAWN.yaw;
  let boom = THIRD_DIST;

  const playerPos = new THREE.Vector3(...FALLBACK_SPAWN.pos);
  const velocity = new THREE.Vector3();
  let velY = 0;
  let grounded = true;
  let viewY = playerPos.y;
  let hasMoved = false;
  let activeLandId = lands[0]?.id || 'arrival';

  // Exact SPAWN from arrival.json (fallback [0, 0, 88] facing north)
  let arrivalSpawn = { pos: [...FALLBACK_SPAWN.pos], yaw: FALLBACK_SPAWN.yaw };

  // Async load SPAWN (from arrival.json) and COLLIDER marks from all land manifests
  (async function loadManifestNavigationData() {
    try {
      await Promise.all(
        lands.map(async (land) => {
          if (!land.manifest) return;
          try {
            const res = await fetch(land.manifest);
            if (!res.ok) return;
            const items = await res.json();
            if (!Array.isArray(items)) return;
            for (const item of items) {
              if (item.kind === 'COLLIDER') {
                colliderIndex.addFromMark(item);
              } else if (item.kind === 'SPAWN' && land.id === 'arrival' && Array.isArray(item.pos)) {
                arrivalSpawn = {
                  pos: [item.pos[0], item.pos[1] || 0, item.pos[2]],
                  yaw: typeof item.yaw === 'number' ? item.yaw : Math.PI,
                };
              }
            }
          } catch {
            // Keep fallback if a manifest fetch fails
          }
        }),
      );
      // If still at initial arrival spawn and player hasn't walked yet, align to exact SPAWN mark
      if (!hasMoved && activeLandId === 'arrival' && mode === 'walk') {
        placePlayerAt(arrivalSpawn.pos, arrivalSpawn.yaw, DEFAULT_PITCH);
      } else {
        colliderIndex.collide(playerPos, PLAYER_RADIUS);
      }
    } catch {
      // Non-fatal: fallback spawn and bounds remain active
    }
  })();

  // Scratch vectors
  const keys = new Set();
  const want = new THREE.Vector3();
  const deltaVel = new THREE.Vector3();
  const camDir = new THREE.Vector3();
  const camSide = new THREE.Vector3();
  const pivot = new THREE.Vector3();
  const probe = new THREE.Vector3();
  const lensProbe = new THREE.Vector3();
  const flyFwd = new THREE.Vector3();
  const flyRight = new THREE.Vector3();
  const flyMove = new THREE.Vector3();
  const euler = new THREE.Euler(0, 0, 0, 'YXZ');

  let drag = null;

  function sampleFloor(x, z, fallback = 0) {
    return getGround ? getGround(x, z, fallback) : fallback;
  }

  function applyFirstPersonCamera() {
    euler.set(pitch, yaw + Math.PI, 0, 'YXZ');
    camera.quaternion.setFromEuler(euler);
  }

  function syncAnglesFromLookAt(fromPos, lookAtPos) {
    const dx = lookAtPos.x - fromPos.x;
    const dy = lookAtPos.y - fromPos.y;
    const dz = lookAtPos.z - fromPos.z;
    const len = Math.hypot(dx, dy, dz) || 1;
    yaw = wrapAngle(Math.atan2(dx, dz));
    pitch = THREE.MathUtils.clamp(Math.asin(THREE.MathUtils.clamp(dy / len, -0.95, 0.95)), -PITCH_MAX, PITCH_MAX);
  }

  function lensBlocked(p) {
    lensProbe.copy(p);
    lensProbe.y = p.y - 1.5;
    if (!colliderIndex.blocked(lensProbe, 0.25)) return false;
    lensProbe.y = p.y - 0.35;
    return colliderIndex.blocked(lensProbe, 0.25);
  }

  function computeBoomReach(at, lookYaw, lookPitch, dist, shoulder) {
    camDir.set(
      Math.sin(lookYaw) * Math.cos(lookPitch),
      Math.sin(lookPitch),
      Math.cos(lookYaw) * Math.cos(lookPitch),
    );
    camSide.set(-Math.cos(lookYaw), 0, Math.sin(lookYaw)).multiplyScalar(shoulder);
    if (colliderIndex.count === 0) return dist;

    let lo = 0;
    let hit = -1;
    for (let d = 0.4; d <= dist + 0.2; d += 0.25) {
      const dd = Math.min(d, dist);
      probe.copy(at).addScaledVector(camDir, -dd).addScaledVector(camSide, Math.min(1, dd / dist));
      if (lensBlocked(probe)) {
        hit = dd;
        break;
      }
      lo = dd;
      if (d >= dist) break;
    }
    if (hit < 0) return dist;
    for (let i = 0; i < 4; i++) {
      const mid = (lo + hit) * 0.5;
      probe.copy(at).addScaledVector(camDir, -mid).addScaledVector(camSide, Math.min(1, mid / dist));
      if (lensBlocked(probe)) hit = mid;
      else lo = mid;
    }
    return Math.max(0.45, Math.min(dist, lo - 0.25));
  }

  function placeWalkCamera(dt, instant = false) {
    const targetThird = view === 'third' ? 1 : 0;
    thirdBlend = instant
      ? targetThird
      : thirdBlend + (targetThird - thirdBlend) * Math.min(1, dt * 8);

    const eyeY = viewY + EYE_HEIGHT;
    if (thirdBlend < 0.02) {
      camera.position.set(playerPos.x, eyeY, playerPos.z);
      applyFirstPersonCamera();
      boom = 0.3;
      avatar.visible = false;
      return;
    }

    pivot.set(playerPos.x, viewY + THIRD_PIVOT_Y, playerPos.z);
    const wantDist = THIRD_DIST * thirdBlend;
    const shoulder = THIRD_SHOULDER * thirdBlend;
    const reach = computeBoomReach(pivot, yaw, pitch, wantDist, shoulder);

    boom = instant
      ? reach
      : boom + (reach - boom) * Math.min(1, dt * (reach < boom ? 16 : 5));

    camDir.set(
      Math.sin(yaw) * Math.cos(pitch),
      Math.sin(pitch),
      Math.cos(yaw) * Math.cos(pitch),
    );
    camSide.set(-Math.cos(yaw), 0, Math.sin(yaw)).multiplyScalar(shoulder);

    camera.position
      .copy(pivot)
      .addScaledVector(camDir, -boom)
      .addScaledVector(camSide, Math.min(1, boom / Math.max(THIRD_DIST, 0.01)));

    const camFloor = sampleFloor(camera.position.x, camera.position.z, viewY);
    if (camera.position.y < camFloor + 0.28) {
      camera.position.y = camFloor + 0.28;
    }

    euler.set(pitch, yaw + Math.PI, 0, 'YXZ');
    camera.quaternion.setFromEuler(euler);
    avatar.visible = boom > 0.75;
  }

  function placePlayerAt(posArr, newYaw, newPitch = DEFAULT_PITCH) {
    const [sx, sy, sz] = posArr;
    const floorY = sampleFloor(sx, sz, sy || 0);
    playerPos.set(sx, floorY, sz);
    colliderIndex.collide(playerPos, PLAYER_RADIUS);
    playerPos.y = sampleFloor(playerPos.x, playerPos.z, floorY);
    viewY = playerPos.y;
    velocity.set(0, 0, 0);
    velY = 0;
    grounded = true;
    yaw = wrapAngle(newYaw);
    heading = yaw;
    pitch = THREE.MathUtils.clamp(newPitch, -PITCH_MAX, PITCH_MAX);
    boom = THIRD_DIST;

    avatar.position.copy(playerPos);
    avatar.rotation.set(0, heading, 0);
    placeWalkCamera(0, true);
  }

  function setView(nextView) {
    const v = nextView === 'first' ? 'first' : 'third';
    if (v === view) return;
    view = v;
    if (onViewChange) onViewChange(view);
  }

  function toggleView() {
    setView(view === 'third' ? 'first' : 'third');
  }

  function setMode(nextMode) {
    if (nextMode === 'third' || nextMode === 'first') {
      setView(nextMode);
      nextMode = 'walk';
    }
    if (nextMode === mode) return;
    mode = nextMode;
    if (mode === 'orbit') {
      if (document.pointerLockElement === el) document.exitPointerLock?.();
      orbit.target.set(playerPos.x, playerPos.y + 1.5, playerPos.z);
      orbit.enabled = true;
      orbit.update();
      avatar.visible = true;
    } else if (mode === 'fly') {
      orbit.enabled = false;
      avatar.visible = false;
      velY = 0;
    } else {
      orbit.enabled = false;
      const gY = sampleFloor(camera.position.x, camera.position.z, playerPos.y);
      if (Math.hypot(camera.position.x - playerPos.x, camera.position.z - playerPos.z) > 12) {
        playerPos.set(camera.position.x, gY, camera.position.z);
        colliderIndex.collide(playerPos, PLAYER_RADIUS);
        playerPos.y = sampleFloor(playerPos.x, playerPos.z, gY);
        viewY = playerPos.y;
      }
      velY = 0;
      grounded = true;
      placeWalkCamera(0, true);
    }
    if (onModeChange) onModeChange(mode);
  }

  function resolveLand(landOrId) {
    if (!landOrId) return lands[0];
    if (typeof landOrId === 'string') {
      return lands.find((l) => l.id === landOrId) || lands[0];
    }
    return landOrId;
  }

  function teleportToLand(landOrId) {
    // Support raw [x, y, z] or Vector3 teleport as well
    if (Array.isArray(landOrId) || (landOrId && typeof landOrId.x === 'number')) {
      const p = Array.isArray(landOrId) ? landOrId : [landOrId.x, landOrId.y || 0, landOrId.z];
      hasMoved = true;
      placePlayerAt(p, yaw, pitch);
      return;
    }

    const land = resolveLand(landOrId);
    if (!land) return;
    activeLandId = land.id;

    if (mode === 'orbit' && land.orbit) {
      camera.position.set(...land.orbit.pos);
      orbit.target.set(...land.orbit.target);
      orbit.update();
      if (land.spawn?.pos) {
        const [sx, sy, sz] = land.spawn.pos;
        playerPos.set(sx, sampleFloor(sx, sz, sy || 0), sz);
        avatar.position.copy(playerPos);
      }
      return;
    }

    // Arrival uses the exact SPAWN mark from arrival.json when loaded
    const isArrival = land.id === 'arrival';
    const spawnPos = isArrival ? arrivalSpawn.pos : (land.spawn?.pos || FALLBACK_SPAWN.pos);
    let spawnYaw = isArrival ? arrivalSpawn.yaw : Math.PI;
    let spawnPitch = DEFAULT_PITCH;

    if (!isArrival && land.spawn?.lookAt) {
      const from = new THREE.Vector3(spawnPos[0], (spawnPos[1] || 0) + EYE_HEIGHT, spawnPos[2]);
      const target = new THREE.Vector3(...land.spawn.lookAt);
      syncAnglesFromLookAt(from, target);
      spawnYaw = yaw;
      spawnPitch = THREE.MathUtils.clamp(pitch, -0.35, 0.25);
    }

    if (mode === 'fly') {
      const floorY = sampleFloor(spawnPos[0], spawnPos[2], spawnPos[1] || 0);
      camera.position.set(spawnPos[0], floorY + EYE_HEIGHT + 3.0, spawnPos[2]);
      yaw = wrapAngle(spawnYaw);
      pitch = spawnPitch;
      applyFirstPersonCamera();
      playerPos.set(spawnPos[0], floorY, spawnPos[2]);
      avatar.visible = false;
    } else {
      placePlayerAt(spawnPos, spawnYaw, spawnPitch);
    }
  }

  function getPlayerPos(out) {
    if (out) return out.copy(playerPos);
    return playerPos.clone();
  }

  // Input handlers
  const isTyping = (t) =>
    t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable);

  function onKeyDown(e) {
    if (isTyping(e.target) || e.metaKey || e.ctrlKey) return;
    keys.add(e.code);
    if (e.code.startsWith('Arrow')) e.preventDefault();

    if (e.code === 'Space' && mode === 'walk' && grounded) {
      velY = JUMP_VEL;
      grounded = false;
      hasMoved = true;
    } else if (e.code === 'KeyV') {
      toggleView();
    }
  }

  function onKeyUp(e) {
    keys.delete(e.code);
  }

  function onBlur() {
    keys.clear();
    drag = null;
  }

  function look(dx, dy, sens) {
    yaw = wrapAngle(yaw - dx * sens);
    pitch = THREE.MathUtils.clamp(pitch - dy * sens, -PITCH_MAX, PITCH_MAX);
  }

  function onMouseDown(e) {
    if (mode === 'orbit' || e.button !== 0) return;
    if (document.pointerLockElement !== el) {
      drag = { x: e.clientX, y: e.clientY, moved: 0 };
    }
  }

  function onMouseMove(e) {
    if (mode === 'orbit') return;
    if (document.pointerLockElement === el) {
      // Guard against Chrome's occasional huge movement jump right after lock
      if (Math.abs(e.movementX) < 400 && Math.abs(e.movementY) < 400) {
        look(e.movementX, e.movementY, 0.0022);
      }
    } else if (drag) {
      const dx = e.clientX - drag.x;
      const dy = e.clientY - drag.y;
      drag.x = e.clientX;
      drag.y = e.clientY;
      drag.moved += Math.abs(dx) + Math.abs(dy);
      look(dx, dy, 0.0042);
    }
  }

  function onMouseUp() {
    // Clicking the canvas without dragging captures pointer lock (matches /procedural/player.js)
    if (drag && drag.moved < 5 && mode !== 'orbit') {
      requestPointerLock();
    }
    drag = null;
  }

  function requestPointerLock() {
    if (mode === 'orbit') setMode('walk');
    el?.requestPointerLock?.();
  }

  window.addEventListener('keydown', onKeyDown);
  window.addEventListener('keyup', onKeyUp);
  window.addEventListener('blur', onBlur);
  window.addEventListener('mousemove', onMouseMove);
  el?.addEventListener('mousedown', onMouseDown);
  window.addEventListener('mouseup', onMouseUp);

  // Initialize at fallback spawn until teleportToLand / arrival manifest arrives
  placePlayerAt(FALLBACK_SPAWN.pos, FALLBACK_SPAWN.yaw, DEFAULT_PITCH);

  function update(dt) {
    const clampedDt = Math.min(Math.max(dt || 0, 0), 0.05);

    // Auto-attach avatar if caller added camera to scene without passing scene
    if (!attachedScene && camera?.parent && camera.parent.isScene) {
      attachToScene(camera.parent);
    }

    if (mode === 'orbit') {
      orbit.update();
      avatarRig.animate(clampedDt, 0, false, false);
      return;
    }

    const sprint = keys.has('ShiftLeft') || keys.has('ShiftRight');
    const fIn = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0);
    const rIn = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);

    if (mode === 'walk') {
      // Relative to camera yaw (matches player.js: forward = (sin yaw, cos yaw), right = (-cos yaw, sin yaw))
      want.set(
        Math.sin(yaw) * fIn - Math.cos(yaw) * rIn,
        0,
        Math.cos(yaw) * fIn + Math.sin(yaw) * rIn,
      );
      const moving = want.lengthSq() > 0;
      if (moving) {
        hasMoved = true;
        want.normalize().multiplyScalar(sprint ? RUN_SPEED : WALK_SPEED);
      }

      // Smooth acceleration & braking
      deltaVel.copy(want).sub(velocity);
      const maxAccel = (moving ? (sprint ? 22 : 26) : 32) * clampedDt;
      if (deltaVel.length() > maxAccel) deltaVel.setLength(maxAccel);
      velocity.add(deltaVel);

      const prevX = playerPos.x;
      const prevZ = playerPos.z;
      const moveDist = Math.hypot(velocity.x, velocity.z) * clampedDt;
      if (moveDist > 1e-4) {
        const steps = Math.max(1, Math.ceil(moveDist / 0.18));
        const stepDx = (velocity.x * clampedDt) / steps;
        const stepDz = (velocity.z * clampedDt) / steps;
        for (let i = 0; i < steps; i++) {
          playerPos.x += stepDx;
          playerPos.z += stepDz;
          colliderIndex.collide(playerPos, PLAYER_RADIUS);
        }
      }

      // Ground height following + jump gravity
      const floorY = sampleFloor(playerPos.x, playerPos.z, playerPos.y);
      if (!grounded || playerPos.y > floorY + 0.08) {
        velY -= GRAVITY * clampedDt;
        playerPos.y += velY * clampedDt;
        if (playerPos.y <= floorY) {
          playerPos.y = floorY;
          velY = 0;
          grounded = true;
        }
      } else {
        playerPos.y = floorY;
        velY = 0;
        grounded = true;
      }

      const gap = playerPos.y - viewY;
      viewY = Math.abs(gap) > 3.0 ? playerPos.y : viewY + gap * Math.min(1, clampedDt * 14);

      // Speed & smooth avatar facing toward travel direction
      const moved = Math.hypot(playerPos.x - prevX, playerPos.z - prevZ);
      const horizSpeed = clampedDt > 1e-5 ? moved / clampedDt : 0;

      if (thirdBlend < 0.5) {
        heading += wrapAngle(yaw - heading) * Math.min(1, clampedDt * 14);
      } else if (horizSpeed > 0.35) {
        const travelYaw = Math.atan2(playerPos.x - prevX, playerPos.z - prevZ);
        heading += wrapAngle(travelYaw - heading) * Math.min(1, clampedDt * 11);
      }

      avatar.position.copy(playerPos);
      avatar.rotation.set(0, heading, 0);
      avatarRig.animate(clampedDt, horizSpeed, sprint && horizSpeed > WALK_SPEED + 0.4, !grounded);

      placeWalkCamera(clampedDt, false);
    } else {
      // Free Fly mode
      applyFirstPersonCamera();
      flyFwd.set(0, 0, -1).applyQuaternion(camera.quaternion);
      flyRight.set(1, 0, 0).applyQuaternion(camera.quaternion);
      const uIn = (keys.has('KeyE') || keys.has('Space') ? 1 : 0) - (keys.has('KeyQ') || keys.has('KeyC') ? 1 : 0);
      flyMove.set(0, 0, 0).addScaledVector(flyFwd, fIn).addScaledVector(flyRight, rIn);
      flyMove.y += uIn;
      if (flyMove.lengthSq() > 0) {
        hasMoved = true;
        flyMove.normalize().multiplyScalar(FLY_SPEED * (sprint ? FLY_SPRINT_MULT : 1.0) * clampedDt);
        camera.position.add(flyMove);
        camera.position.x = THREE.MathUtils.clamp(camera.position.x, BOUNDS.x0, BOUNDS.x1);
        camera.position.z = THREE.MathUtils.clamp(camera.position.z, BOUNDS.z0, BOUNDS.z1);
        camera.position.y = THREE.MathUtils.clamp(camera.position.y, 1.0, 90.0);
      }
      playerPos.set(
        camera.position.x,
        sampleFloor(camera.position.x, camera.position.z, 0),
        camera.position.z,
      );
      avatar.visible = false;
    }
  }

  return {
    get mode() { return mode; },
    get view() { return view; },
    getMode: () => mode,
    setMode,
    getView: () => view,
    setView,
    toggleView,
    teleport: teleportToLand,
    teleportToLand,
    getPlayerPos,
    requestPointerLock,
    avatar,
    attachToScene,
    update,
  };
}

export const createControls = createCameraController;
