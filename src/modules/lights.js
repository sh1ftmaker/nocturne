// Fills the light grid (core/lighting.js) from the park's data: LIGHT marks, the lamps of every placed
// LanternTown model (lt/catalog.json), neon and marquee signs, and the small lit kit props.
// Lamp posts and candelabra register their own heads in props.js.
import * as THREE from 'three';

const SIGN_LIGHT = {
  neon_pink: ['#ff3fae', 1.3, 13],
  neon_cyan: ['#3fe2ff', 1.2, 13],
  marquee: ['#ffc56e', 1.0, 11],
  gold: ['#ffc77a', 0.35, 7],
  gothic: ['#b98cff', 0.45, 8],
};
const PROP_LIGHT = {
  lantern_string: ['#ffb866', 0.7, 10, 3.2],
  market_stall: ['#ffbe78', 0.8, 9, 2.3],
  food_cart: ['#ffc680', 0.7, 8, 2.1],
};

// Soft contact shadows under the mascots and the player's figure (guests draw their own). The moon's shadow
// map only holds fixed scenery, so this is what seats a character on the ground.
const BLOBS = 8;
let blobs = null;
let ctxRef = null;
function buildBlobs(scene) {
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying vec2 vUv; void main() { float r = length(vUv); float a = pow(max(0.0, 1.0 - r), 1.6) * 0.62; gl_FragColor = vec4(0.012, 0.004, 0.03, a); }',
  });
  blobs = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), material, BLOBS);
  blobs.frustumCulled = false;
  blobs.renderOrder = 1;
  blobs.count = 0;
  blobs.name = 'contact_shadows';
  scene.add(blobs);
}

export default {
  id: 'lights',
  update() {
    if (!blobs || !ctxRef) return;
    const m4 = buildBlobs.m || (buildBlobs.m = new THREE.Matrix4());
    let n = 0;
    const put = (p, size) => {
      if (n >= BLOBS || !p) return;
      m4.makeScale(size, 1, size).setPosition(p.x, Math.max(0, p.y) + 0.035, p.z);
      blobs.setMatrixAt(n++, m4);
    };
    for (const m of ctxRef.mascots?.list?.() || []) {
      const root = m.actor?.root;
      if (root && root.visible !== false) put(root.position, 1.5);
    }
    const avatar = buildBlobs.avatar || (buildBlobs.avatar = ctxRef.scene.getObjectByName('player_avatar'));
    if (avatar?.visible) put(avatar.position, 1.1);
    blobs.count = n;
    blobs.instanceMatrix.needsUpdate = true;
  },
  async init(ctx) {
    ctxRef = ctx;
    buildBlobs(ctx.scene);
    const L = ctx.lights;
    if (!L) return;
    const Y = new THREE.Vector3(0, 1, 0);

    for (const m of ctx.world.marks('LIGHT')) {
      const p = m.props;
      L.add({ pos: m.pos, color: p.color || '#ffc477', intensity: (p.intensity ?? 1) * 1.5, radius: (p.radius ?? 14) * 1.25 });
    }

    const catalog = ctx.buildings?.catalog;
    if (catalog) {
      for (const m of ctx.world.marks('BUILDING')) {
        const entry = catalog[m.id];
        if (!entry?.lights) continue;
        const scale = m.props.scale || 1;
        entry.lights.forEach((p, i) => {
          const info = entry.light_info?.[i] || {};
          const pos = new THREE.Vector3(p[0], p[1], p[2]).multiplyScalar(scale).applyAxisAngle(Y, m.yaw).add(m.pos);
          L.add({
            pos, color: info.color || '#ffbf6a',
            intensity: Math.min(0.9, (info.intensity ?? 8) / 14) * scale,
            radius: Math.max(6, (info.range ?? 5) * 1.6) * scale,
          });
        });
      }
    }

    for (const m of ctx.world.marks('SIGN')) {
      const def = SIGN_LIGHT[m.props.style || 'gold'];
      if (!def) continue;
      const w = m.props.w || 2, h = m.props.h || 0.5;
      const size = Math.min(1.6, 0.45 + Math.sqrt(w * h) * 0.38);
      if (def[1] * size < 0.3 || m.pos.y < 1.2) continue;
      // a little in front of the board, so the wall behind and the ground below both catch it
      const pos = m.pos.clone().add(new THREE.Vector3(Math.sin(m.yaw), 0, Math.cos(m.yaw)).multiplyScalar(0.9));
      L.add({ pos, color: def[0], intensity: def[1] * size, radius: def[2] * (0.75 + size * 0.35) });
    }
    for (const m of ctx.world.marks('BILLBOARD')) {
      const pos = m.pos.clone().add(new THREE.Vector3(Math.sin(m.yaw), 0, Math.cos(m.yaw)).multiplyScalar(1.2));
      pos.y = Math.max(pos.y, 1.6);
      L.add({ pos, color: '#ffd0a8', intensity: 0.6, radius: 9 });
    }

    for (const m of ctx.world.marks('PROP')) {
      const def = PROP_LIGHT[m.id];
      if (!def) continue;
      const s = m.props.scale || 1;
      L.add({ pos: new THREE.Vector3(m.pos.x, m.pos.y + def[3] * s, m.pos.z), color: def[0], intensity: def[1], radius: def[2] });
    }
    console.info(`[lights] ${L.count} lights in the grid`);
  },
};
