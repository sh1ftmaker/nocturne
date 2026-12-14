// Point glows by the thousand: bulbs, lantern halos, festoon strings, marquee chasers, glow cards.
// No light sources: each glow is one instanced quad (GTA V's "distant lights" trick), additive, with a hot core
// that the bloom picks up and a soft halo of its own. One draw call per batch; a batch is a land (static,
// world coordinates) or a moving node (a ride: local coordinates, the mesh is its child).
// Patterns run in the vertex shader: nothing is updated per frame but one time uniform.
import * as THREE from 'three';

export const PATTERNS = { steady: 0, twinkle: 1, chase: 2, alternate: 3, flicker: 4, pulse: 5, sparkle: 6, wave: 7 };

const VERT = /* glsl */`
attribute vec4 aPS;   // position, halo radius in metres
attribute vec4 aCI;   // linear colour * intensity, pattern
attribute vec4 aAN;   // index along its string, speed, seed, card (0 = billboard, else yaw + 10)
attribute vec2 aWH;   // cards: width and height in metres
uniform float uTime; uniform vec4 uView; // x pixels per metre at 1 m, y least radius in pixels, z size scale, w halo strength
varying vec2 vUv; varying vec3 vCol; varying float vCard; varying float vCore; varying float vSharp;

float hash(float n) { return fract(sin(n) * 43758.5453); }
void main() {
  float pat = aCI.w, idx = aAN.x, sp = aAN.y, seed = aAN.z;
  float t = uTime * sp;
  float k = 1.0;
  if (pat < 0.5) k = 1.0;
  else if (pat < 1.5) k = 0.72 + 0.28 * sin(t * (1.3 + hash(seed) * 2.1) + seed * 40.0) * sin(t * 0.37 + seed * 9.0);
  else if (pat < 2.5) { float ph = fract(idx / 6.0 - t * 0.45); k = 0.16 + 0.84 * smoothstep(0.0, 0.12, ph) * smoothstep(0.55, 0.2, ph); }
  else if (pat < 3.5) k = 0.2 + 0.8 * step(0.5, fract(idx * 0.5 + floor(t * 1.2) * 0.5 + 0.25));
  else if (pat < 4.5) k = 0.62 + 0.25 * sin(t * 11.0 + seed * 30.0) * sin(t * 7.3 + seed * 11.0) + 0.13 * sin(t * 23.0 + seed * 5.0);
  else if (pat < 5.5) k = 0.55 + 0.45 * sin(t * 1.6 + seed * 6.2832);
  else if (pat < 6.5) { float c = t * 0.5 + hash(seed) * 10.0; k = 0.12 + 0.88 * pow(max(0.0, sin(fract(c) * 3.14159)), 8.0) * step(0.4, hash(floor(c) + seed)); }
  else k = 0.45 + 0.55 * (0.5 + 0.5 * sin(idx * 0.55 - t * 2.4));

  vec4 mv = modelViewMatrix * vec4(aPS.xyz, 1.0);
  float dist = max(0.05, -mv.z);
  vCard = aAN.w;
  vCol = aCI.rgb * k;
  vUv = position.xy;
  if (aAN.w > 0.5) {
    // a card stands where it is put: yaw about the vertical, soft at the edges
    float yaw = aAN.w - 10.0;
    vec3 right = vec3(cos(yaw), 0.0, -sin(yaw));
    vec3 p = aPS.xyz + right * position.x * aWH.x * 0.5 + vec3(0.0, position.y * aWH.y * 0.5, 0.0);
    vec3 eye = cameraPosition - (modelMatrix * vec4(aPS.xyz, 1.0)).xyz;
    vec3 face = aPS.w < 0.0 ? vec3(0.0, 1.0, 0.0) : vec3(sin(yaw), 0.0, cos(yaw)), along = aPS.w < 0.0 ? vec3(sin(yaw), 0.0, cos(yaw)) : vec3(0.0, 1.0, 0.0);
    vCol *= smoothstep(0.3, 2.4, length(vec3(dot(eye, face), max(0.0, abs(dot(eye, right)) - aWH.x * 0.5), max(0.0, abs(dot(eye, along)) - aWH.y * 0.5))));
    if (aPS.w < 0.0) p = aPS.xyz + right * position.x * aWH.x * 0.5 + vec3(sin(yaw), 0.0, cos(yaw)) * position.y * aWH.y * 0.5; // lying flat
    mv = modelViewMatrix * vec4(p, 1.0);
    mv.xyz -= normalize(mv.xyz) * 0.06;
    // |aPS.w| = 2: a wash (round and soft to nothing at its edge) instead of a soft rectangle
    vCore = 0.0; vSharp = abs(aPS.w);
    gl_Position = projectionMatrix * mv;
    return;
  }
  float size = aPS.w * uView.z;
  float px = size * uView.x / dist;
  float grow = max(1.0, uView.y / max(px, 1e-3));
  // far away a bulb is kept a pixel or two wide and dimmed, most of the way to energy conserving
  vCol *= pow(grow, -1.6);
  // the hot core is the bulb itself (an eighth of the halo), never thinner than a pixel; as it widens to stay
  // a pixel it dims, so a far string is a row of fine points, not a white sausage
  float corePx = max(0.125 * px * grow, 0.85);
  vSharp = (px * grow / corePx) * (px * grow / corePx);
  vCol *= pow(min(1.0, 0.125 * px * grow / corePx), 1.2);
  vCore = clamp(px / 10.0, 0.0, 1.0);
  // close to, the lamp itself is on screen and blooms: the sprite steps back so the glass keeps its colour and shape
  vCol *= mix(1.0, 0.22, smoothstep(36.0, 170.0, px)) * smoothstep(0.3, 1.6, dist);
  // towards the eye, so the wall the bulb sits on does not cut the halo in half
  mv.xyz -= normalize(mv.xyz) * min(dist * 0.4, size * 0.55 + 0.04);
  mv.xy += position.xy * size * grow;
  gl_Position = projectionMatrix * mv;
}`;

const FRAG = /* glsl */`
uniform vec4 uView;
varying vec2 vUv; varying vec3 vCol; varying float vCard; varying float vCore; varying float vSharp;
void main() {
  float a;
  if (vCard > 0.5) {
    vec2 q = abs(vUv);
    float e = (1.0 - smoothstep(0.35, 1.0, q.x)) * (1.0 - smoothstep(0.35, 1.0, q.y));
    a = e * e;
    if (vSharp > 1.5) { float r2 = dot(vUv, vUv); a = exp(-r2 * 2.6) * (1.0 - smoothstep(0.55, 1.0, r2)); }
  } else {
    float r2 = dot(vUv, vUv);
    if (r2 > 1.0) discard;
    float r = sqrt(r2);
    float halo = pow(1.0 - r, 3.0) * uView.w * (0.25 + 0.75 * vCore);
    a = exp(-r2 * vSharp) * 1.5 + halo * 0.16;
  }
  gl_FragColor = vec4(vCol * a, 1.0);
}`;

const quad = new THREE.BufferGeometry();
quad.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
quad.setIndex([0, 1, 2, 0, 2, 3]);

export function createGlow(ctx) {
  const uTime = { value: 0 };
  const uView = { value: new THREE.Vector4(600, 1.5, 1, 1) };
  const material = new THREE.ShaderMaterial({
    vertexShader: VERT, fragmentShader: FRAG, uniforms: { uTime, uView },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  });
  const batches = new Map(); // key -> { parent, zone, data: number[], mesh, dirty }
  const tmpC = new THREE.Color();

  function batch(key, parent, zone) {
    let b = batches.get(key);
    if (!b) {
      b = { key, parent, zone, ps: [], ci: [], an: [], wh: [], mesh: null, dirty: true, count: 0 };
      batches.set(key, b);
    }
    return b;
  }

  function rebuild(b) {
    b.dirty = false;
    const n = b.ps.length / 4;
    if (b.mesh) { b.mesh.geometry.dispose(); b.mesh.parent?.remove(b.mesh); b.mesh = null; }
    if (!n) return;
    const g = new THREE.InstancedBufferGeometry();
    g.index = quad.index;
    g.setAttribute('position', quad.attributes.position);
    g.setAttribute('aPS', new THREE.InstancedBufferAttribute(new Float32Array(b.ps), 4));
    g.setAttribute('aCI', new THREE.InstancedBufferAttribute(new Float32Array(b.ci), 4));
    g.setAttribute('aAN', new THREE.InstancedBufferAttribute(new Float32Array(b.an), 4));
    g.setAttribute('aWH', new THREE.InstancedBufferAttribute(new Float32Array(b.wh), 2));
    g.instanceCount = n;
    const box = new THREE.Box3();
    const p = new THREE.Vector3();
    for (let i = 0; i < n; i++) box.expandByPoint(p.set(b.ps[i * 4], b.ps[i * 4 + 1], b.ps[i * 4 + 2]));
    box.expandByScalar(3);
    g.boundingBox = box;
    g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
    const mesh = new THREE.Mesh(g, material);
    mesh.name = `glow_${b.key}`;
    mesh.renderOrder = 6;
    mesh.matrixAutoUpdate = false;
    mesh.userData.nkCast = false;
    b.parent.add(mesh);
    b.mesh = mesh;
    b.count = n;
    // a land's glows come and go with the land (core/world.js vis); a ride's follow the ride
    if (b.zone && !b.registered && b.parent === ctx.scene) {
      b.registered = ctx.world.vis.register({ meshes: [mesh], zone: b.zone, box });
    } else if (b.registered) {
      b.registered.meshes = [mesh];
      b.registered.box = box;
      mesh.visible = b.registered.on !== false;
    }
  }

  const api = {
    material, uTime, uView, batches,
    /** The batch of a land (static glows in world coordinates). */
    land(zone) { return batch(`land_${zone}`, ctx.scene, zone); },
    /** The batch of a moving node: positions are in the node's own space. */
    node(node, zone) { return batch(`node_${node.uuid}`, node, zone); },
    /**
     * One glow. size = halo radius in metres (a 7 cm bulb wants about 0.4), intensity ~1 = a bulb,
     * pattern = a PATTERNS name, index = place along its string (chase, alternate, wave), speed, seed.
     */
    add(b, { pos, color = '#ffcf7a', size = 0.4, intensity = 1, pattern = 'steady', index = 0, speed = 1, seed = 0 }) {
      tmpC.set(color);
      const k = intensity * 3.2;
      b.ps.push(pos.x ?? pos[0], pos.y ?? pos[1], pos.z ?? pos[2], size);
      b.ci.push(tmpC.r * k, tmpC.g * k, tmpC.b * k, PATTERNS[pattern] ?? 0);
      b.an.push(index, speed, seed, 0);
      b.wh.push(0, 0);
      b.dirty = true;
    },
    /** A soft rectangle of light standing at pos facing yaw (flat = lying on the ground): w x h metres. */
    card(b, { pos, yaw = 0, w = 2, h = 2, color = '#ffb45a', intensity = 1, pattern = 'steady', speed = 1, seed = 0, flat = false, wash = false }) {
      tmpC.set(color);
      const k = intensity * 1.2;
      b.ps.push(pos.x ?? pos[0], pos.y ?? pos[1], pos.z ?? pos[2], (flat ? -1 : 1) * (wash ? 2 : 1));
      b.ci.push(tmpC.r * k, tmpC.g * k, tmpC.b * k, PATTERNS[pattern] ?? 0);
      b.an.push(0, speed, seed, yaw + 10);
      b.wh.push(w, h);
      b.dirty = true;
    },
    /**
     * The light a big sign throws, with no light source: a round wash 1.5 times its size in its own plane (on
     * the wall behind it) and a pool on the ground under it. points = Vector3[] that span the sign (its tube, or
     * the corners of boxes round it); the plane is found from them. Returns its area, or 0 if the points do not
     * make a sign (a single strip, a pole, a knot of track). ground(x, z, y) = height of the ground there.
     */
    signWash(b, points, color, { intensity = 0.34, pool = 0.3, ground = null } = {}) {
      const n = points.length;
      if (n < 2) return 0;
      let mx = 0, mz = 0, y0 = Infinity, y1 = -Infinity;
      for (const q of points) { mx += q.x; mz += q.z; if (q.y < y0) y0 = q.y; if (q.y > y1) y1 = q.y; }
      mx /= n; mz /= n;
      let xx = 0, zz = 0, xz = 0;
      for (const q of points) { const dx = q.x - mx, dz = q.z - mz; xx += dx * dx; zz += dz * dz; xz += dx * dz; }
      // the long way of the sign seen from above
      const ang = 0.5 * Math.atan2(2 * xz, xx - zz), ux = Math.cos(ang), uz = Math.sin(ang);
      let a0 = Infinity, a1 = -Infinity, t0 = Infinity, t1 = -Infinity;
      for (const q of points) {
        const dx = q.x - mx, dz = q.z - mz, a = dx * ux + dz * uz, t = -dx * uz + dz * ux;
        if (a < a0) a0 = a; if (a > a1) a1 = a; if (t < t0) t0 = t; if (t > t1) t1 = t;
      }
      const w = a1 - a0, h = y1 - y0, thick = t1 - t0;
      if (w < 1.5 || h < 1.5 || w > 40 || h > 30 || thick > Math.max(1.0, 0.3 * Math.min(w, h))) return 0;
      const cx = mx + ux * (a0 + a1) / 2 - uz * (t0 + t1) / 2, cz = mz + uz * (a0 + a1) / 2 + ux * (t0 + t1) / 2;
      const yaw = Math.atan2(-uz, ux);
      api.card(b, { pos: { x: cx, y: (y0 + y1) / 2, z: cz }, yaw, w: w * 1.12 + 0.4, h: h * 1.12 + 0.4, color, intensity: intensity * 0.45, wash: true });
      if (pool > 0 && ground) {
        const g = ground(cx, cz, y0);
        const drop = y0 - g;
        if (Number.isFinite(g) && drop > -1 && drop < 14) {
          api.card(b, { pos: { x: cx, y: g + 0.07, z: cz }, yaw, w: w * 1.5 + 2, h: 5 + h * 0.6, color, intensity: pool * (1 - Math.max(0, drop) / 16), flat: true, wash: true });
        }
      }
      return w * h;
    },
    get count() { let n = 0; for (const b of batches.values()) n += b.ps.length / 4; return n; },
    update(t, camera, renderer, tier) {
      uTime.value = t;
      const h = renderer.getDrawingBufferSize(api.tmp || (api.tmp = new THREE.Vector2())).y;
      uView.value.x = h / (2 * Math.tan((camera.fov * Math.PI) / 360));
      uView.value.y = tier === 'low' ? 1.0 : 1.25;
      uView.value.w = tier === 'low' ? 0.6 : 1;
      for (const b of batches.values()) if (b.dirty) rebuild(b);
    },
  };
  return api;
}
