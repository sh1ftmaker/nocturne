// Full Walkable Controls (WASD + Mouse Look / Pointer Lock + Terrain Following) + Fly + Orbit + Land Teleports
import * as THREE from 'three/webgpu';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const EYE_HEIGHT = 1.68;
const WALK_SPEED = 9.0;
const SPRINT_MULT = 2.0;
const FLY_SPEED = 18.0;
const GRAVITY = 24.0;
const JUMP_VEL = 8.5;

export function createCameraController({ camera, domElement, sampleGroundHeight, onModeChange }) {
  const orbit = new OrbitControls(camera, domElement);
  orbit.enableDamping = true;
  orbit.dampingFactor = 0.08;
  orbit.maxDistance = 180;
  orbit.minDistance = 2;
  orbit.enabled = false;

  let mode = 'walk'; // 'walk' | 'fly' | 'orbit'
  let yaw = Math.PI;
  let pitch = -0.05;
  let velY = 0;
  let grounded = true;
  let isDragging = false;
  let lastMouseX = 0;
  let lastMouseY = 0;

  const keys = new Set();
  const forward = new THREE.Vector3();
  const right = new THREE.Vector3();
  const move = new THREE.Vector3();
  const euler = new THREE.Euler(0, 0, 0, 'YXZ');

  function syncAnglesFromLookAt(pos, lookAt) {
    const dir = new THREE.Vector3().subVectors(lookAt, pos).normalize();
    yaw = Math.atan2(-dir.x, -dir.z);
    pitch = Math.asin(THREE.MathUtils.clamp(dir.y, -0.95, 0.95));
    applyOrientation();
  }

  function applyOrientation() {
    euler.set(pitch, yaw, 0, 'YXZ');
    camera.quaternion.setFromEuler(euler);
  }

  function setMode(nextMode) {
    if (nextMode === mode) return;
    mode = nextMode;
    if (mode === 'orbit') {
      if (document.pointerLockElement === domElement) document.exitPointerLock();
      // Place orbit target 14m in front of camera
      const dir = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
      orbit.target.copy(camera.position).addScaledVector(dir, 14.0);
      orbit.enabled = true;
      orbit.update();
    } else {
      orbit.enabled = false;
      syncAnglesFromLookAt(camera.position, orbit.target);
      velY = 0;
    }
    if (onModeChange) onModeChange(mode);
  }

  function teleportToLand(land) {
    if (mode === 'orbit') {
      camera.position.set(...land.orbit.pos);
      orbit.target.set(...land.orbit.target);
      orbit.update();
    } else {
      const [sx, sy, sz] = land.spawn.pos;
      const gY = sampleGroundHeight ? sampleGroundHeight(sx, sz, sy - EYE_HEIGHT) : sy - EYE_HEIGHT;
      const finalY = mode === 'walk' ? gY + EYE_HEIGHT : Math.max(sy, gY + EYE_HEIGHT + 2.0);
      camera.position.set(sx, finalY, sz);
      syncAnglesFromLookAt(camera.position, new THREE.Vector3(...land.spawn.lookAt));
      velY = 0;
      grounded = true;
    }
  }

  // Keyboard listeners
  function onKeyDown(e) {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT')) return;
    keys.add(e.code);
    if (e.code === 'Space' && mode === 'walk' && grounded) {
      velY = JUMP_VEL;
      grounded = false;
    }
  }

  function onKeyUp(e) {
    keys.delete(e.code);
  }

  // Mouse look (supports BOTH Pointer Lock and smooth click-drag look!)
  function onMouseMove(e) {
    if (mode === 'orbit') return;
    if (document.pointerLockElement === domElement) {
      yaw -= e.movementX * 0.0022;
      pitch = THREE.MathUtils.clamp(pitch - e.movementY * 0.0022, -1.42, 1.42);
      applyOrientation();
    } else if (isDragging) {
      const dx = e.clientX - lastMouseX;
      const dy = e.clientY - lastMouseY;
      lastMouseX = e.clientX;
      lastMouseY = e.clientY;
      yaw -= dx * 0.004;
      pitch = THREE.MathUtils.clamp(pitch - dy * 0.004, -1.42, 1.42);
      applyOrientation();
    }
  }

  function onMouseDown(e) {
    if (mode === 'orbit' || e.button !== 0) return;
    isDragging = true;
    lastMouseX = e.clientX;
    lastMouseY = e.clientY;
  }

  function onMouseUp() {
    isDragging = false;
  }

  function requestPointerLock() {
    if (mode === 'orbit') setMode('walk');
    domElement.requestPointerLock?.();
  }

  window.addEventListener('keydown', onKeyDown);
  window.addEventListener('keyup', onKeyUp);
  window.addEventListener('mousemove', onMouseMove);
  domElement.addEventListener('mousedown', onMouseDown);
  window.addEventListener('mouseup', onMouseUp);

  function update(dt) {
    const clampedDt = Math.min(dt, 0.05);
    if (mode === 'orbit') {
      orbit.update();
      return;
    }

    const sprint = keys.has('ShiftLeft') || keys.has('ShiftRight');
    const speed = (mode === 'fly' ? FLY_SPEED : WALK_SPEED) * (sprint ? SPRINT_MULT : 1.0);

    const fIn = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0);
    const rIn = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);

    move.set(0, 0, 0);
    if (mode === 'walk') {
      forward.set(-Math.sin(yaw), 0, -Math.cos(yaw));
      right.set(Math.cos(yaw), 0, -Math.sin(yaw));
      move.addScaledVector(forward, fIn).addScaledVector(right, rIn);
      if (move.lengthSq() > 0) {
        move.normalize().multiplyScalar(speed * clampedDt);
        camera.position.x = THREE.MathUtils.clamp(camera.position.x + move.x, -94, 94);
        camera.position.z = THREE.MathUtils.clamp(camera.position.z + move.z, -94, 102);
      }

      // Smooth ground height following + jump gravity
      const floorY = sampleGroundHeight ? sampleGroundHeight(camera.position.x, camera.position.z, 0.0) : 0.0;
      const targetEyeY = floorY + EYE_HEIGHT;
      if (!grounded || camera.position.y > targetEyeY + 0.05) {
        velY -= GRAVITY * clampedDt;
        camera.position.y += velY * clampedDt;
        if (camera.position.y <= targetEyeY) {
          camera.position.y = targetEyeY;
          velY = 0;
          grounded = true;
        }
      } else {
        camera.position.y = THREE.MathUtils.lerp(camera.position.y, targetEyeY, Math.min(1, clampedDt * 14));
        grounded = true;
      }
    } else {
      // Free Fly mode
      forward.set(0, 0, -1).applyQuaternion(camera.quaternion);
      right.set(1, 0, 0).applyQuaternion(camera.quaternion);
      const uIn = (keys.has('KeyE') || keys.has('Space') ? 1 : 0) - (keys.has('KeyQ') || keys.has('KeyC') ? 1 : 0);
      move.addScaledVector(forward, fIn).addScaledVector(right, rIn);
      move.y += uIn;
      if (move.lengthSq() > 0) {
        move.normalize().multiplyScalar(speed * clampedDt);
        camera.position.add(move);
        camera.position.y = THREE.MathUtils.clamp(camera.position.y, 1.0, 90.0);
      }
    }
  }

  return {
    getMode: () => mode,
    setMode,
    teleportToLand,
    requestPointerLock,
    update,
  };
}
