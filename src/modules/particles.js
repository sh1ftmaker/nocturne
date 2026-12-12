// GPU particles (all motion in the vertex shader) for EMITTER marks, plus petals drifting round the
// player. Types: fountain steam fireflies petals sparkle mist bubbles smoke.
import * as THREE from 'three';
import { attribute, job } from '../core/backroom.js';
import { dropOnto } from '../core/drops.js';

const uTime = { value: 0 };
// the ambient petals follow the floor the camera is over, and thin out where it is under a roof
const uFloor = { value: 0 };
const uOpen = { value: 1 };
const uTone = { value: new THREE.Color(1, 1, 1) };

const MOTION = {
  // aA = origin, aB = (vx, vy, vz, lifetime), aC = (size, -, -, -)
  fountain: `
    float t = fract(uTime / aB.w + aSeed.x) * aB.w;
    vec3 p = aA + vec3(aB.x * t, aB.y * t - 4.9 * t * t, aB.z * t);
    size = aC.x * (0.7 + aSeed.y * 0.9);
    alpha = smoothstep(0.0, 0.08, t / aB.w) * (1.0 - smoothstep(0.78, 1.0, t / aB.w));
  `,
  // aB = (radius, rise, radius, lifetime)
  steam: `
    float k = fract(uTime / aB.w + aSeed.x);
    vec3 p = aA + vec3((aSeed.y - 0.5) * aB.x + sin(k * 5.0 + aSeed.z * 6.0) * 0.18 * k,
                       k * aB.y,
                       (aSeed.z - 0.5) * aB.z + cos(k * 4.0 + aSeed.y * 6.0) * 0.18 * k);
    size = aC.x * (0.35 + k * 1.1);
    alpha = smoothstep(0.0, 0.15, k) * (1.0 - k);
  `,
  smoke: `
    float k = fract(uTime / aB.w + aSeed.x);
    vec3 p = aA + vec3((aSeed.y - 0.5) * aB.x + k * k * 1.4 + sin(k * 6.0 + aSeed.z * 6.0) * 0.25 * k,
                       k * aB.y,
                       (aSeed.z - 0.5) * aB.z + sin(k * 5.0 + aSeed.y * 6.0) * 0.25 * k);
    size = aC.x * (0.4 + k * 1.8);
    alpha = smoothstep(0.0, 0.1, k) * (1.0 - k);
  `,
  // aB = (half x, half y, half z, speed)
  fireflies: `
    float t = uTime * aB.w * (0.4 + aSeed.w);
    vec3 p = aA + vec3((aSeed.x - 0.5) * 2.0 * aB.x + sin(t * 0.7 + aSeed.y * 20.0) * 0.9,
                       (aSeed.y - 0.5) * 2.0 * aB.y + sin(t * 1.1 + aSeed.z * 20.0) * 0.5,
                       (aSeed.z - 0.5) * 2.0 * aB.z + cos(t * 0.9 + aSeed.x * 20.0) * 0.9);
    p.y = max(p.y, aC.y + 0.25);
    size = aC.x;
    alpha = pow(0.5 + 0.5 * sin(uTime * (1.2 + aSeed.w * 2.0) + aSeed.x * 40.0), 2.0);
  `,
  sparkle: `
    float cycle = uTime * (0.35 + aSeed.w * 0.4) + aSeed.x * 10.0;
    float n = floor(cycle), k = fract(cycle);
    vec3 r = fract(vec3(aSeed.x, aSeed.y, aSeed.z) + n * vec3(0.6180, 0.4142, 0.7320));
    vec3 p = aA + (r - 0.5) * 2.0 * aB.xyz;
    p.y = max(p.y, aC.y + 0.2);
    size = aC.x * (0.6 + aSeed.y);
    alpha = pow(sin(k * 3.14159), 6.0);
  `,
  // aB = (half x, drift y, half z, speed)
  mist: `
    float t = uTime * 0.05 * (0.5 + aSeed.w);
    vec3 p = aA + vec3((aSeed.x - 0.5) * 2.0 * aB.x + sin(t * 3.0 + aSeed.y * 30.0) * 1.6,
                       aSeed.y * aB.y,
                       (aSeed.z - 0.5) * 2.0 * aB.z + cos(t * 2.3 + aSeed.x * 30.0) * 1.6);
    size = aC.x * (0.7 + aSeed.w * 0.7);
    alpha = 0.6 + 0.4 * sin(uTime * 0.4 + aSeed.z * 20.0);
  `,
  bubbles: `
    float k = fract(uTime / aB.w + aSeed.x);
    vec3 p = aA + vec3((aSeed.y - 0.5) * 2.0 * aB.x + sin(k * 12.0 + aSeed.z * 9.0) * 0.25,
                       k * aB.y,
                       (aSeed.z - 0.5) * 2.0 * aB.z + cos(k * 10.0 + aSeed.y * 9.0) * 0.25);
    size = aC.x * (0.5 + aSeed.w);
    alpha = smoothstep(0.0, 0.1, k) * (1.0 - smoothstep(0.85, 1.0, k));
  `,
  // aB = (half x, fall height, half z, fall time)
  petals: `
    float k = fract(uTime / (aB.w * (0.7 + aSeed.w * 0.6)) + aSeed.x);
    vec3 p = aA + vec3((aSeed.y - 0.5) * 2.0 * aB.x + sin(uTime * 0.9 + aSeed.x * 30.0) * 0.6 + k * 1.2,
                       -k * aB.y,
                       (aSeed.z - 0.5) * 2.0 * aB.z + cos(uTime * 0.7 + aSeed.y * 30.0) * 0.6);
    p.y = max(p.y, aC.y + 0.09);
    size = aC.x * (0.7 + aSeed.y * 0.6);
    alpha = smoothstep(0.0, 0.08, k) * (1.0 - smoothstep(0.9, 1.0, k));
    spin = uTime * (1.0 + aSeed.w * 2.0) + aSeed.x * 20.0;
    squash = 0.35 + 0.65 * abs(sin(uTime * 1.7 * (0.5 + aSeed.z) + aSeed.y * 9.0));
  `,
  // petals that fill a box wrapped around the camera
  ambient: `
    vec3 box = vec3(36.0, 11.0, 36.0);
    vec3 drift = vec3(uTime * 0.55 + sin(uTime * 0.6 + aSeed.x * 30.0) * 0.7,
                      -uTime * (0.35 + aSeed.w * 0.35),
                      uTime * 0.18 + cos(uTime * 0.5 + aSeed.y * 30.0) * 0.7);
    vec3 centre = vec3(cameraPosition.x, uFloor, cameraPosition.z);
    vec3 q = mod(aSeed.xyz * box + drift - centre, box);
    vec3 p = centre + q - vec3(box.x * 0.5, 0.0, box.z * 0.5);
    size = aC.x * (0.7 + aSeed.y * 0.6);
    alpha = uOpen * smoothstep(0.1, 1.2, p.y - uFloor) * (1.0 - smoothstep(13.0, 18.0, length(p.xz - cameraPosition.xz)));
    spin = uTime * (0.8 + aSeed.w * 2.0) + aSeed.x * 20.0;
    squash = 0.35 + 0.65 * abs(sin(uTime * 1.5 * (0.5 + aSeed.z) + aSeed.y * 9.0));
  `,
};

const SHAPE = {
  fountain: 'float a = exp(-r * r * 3.5); vec3 c = vColor * (0.7 + 0.6 * a);',
  steam: 'float a = pow(max(0.0, 1.0 - r), 1.6) * 0.2; vec3 c = vColor;',
  smoke: 'float a = pow(max(0.0, 1.0 - r), 1.4) * 0.28; vec3 c = vColor;',
  mist: 'float a = pow(max(0.0, 1.0 - r), 1.8) * 0.11; vec3 c = vColor;',
  fireflies: 'float a = exp(-r * r * 40.0) + exp(-r * r * 5.0) * 0.35; vec3 c = vColor * 2.4;',
  sparkle: 'float s = max(0.0, 1.0 - abs(uv.x) * 14.0 - abs(uv.y)) + max(0.0, 1.0 - abs(uv.y) * 14.0 - abs(uv.x)); float a = clamp(s + exp(-r * r * 30.0), 0.0, 1.0); vec3 c = vColor * 2.6;',
  bubbles: 'float a = smoothstep(0.62, 0.82, r) * (1.0 - smoothstep(0.86, 1.0, r)) + exp(-dot(uv - vec2(-0.3, 0.35), uv - vec2(-0.3, 0.35)) * 30.0); vec3 c = vColor * 1.4;',
  petals: 'vec2 q = vec2(uv.x * 1.7, uv.y); float notch = max(0.0, uv.y - 0.55) * max(0.0, 1.0 - abs(uv.x) * 3.0); float a = 1.0 - smoothstep(0.82, 1.0, length(q) + notch * 2.0); vec3 c = vColor * (0.65 + 0.45 * smoothstep(-1.0, 1.0, uv.y));',
};
SHAPE.ambient = SHAPE.petals;

const ADDITIVE = new Set(['fountain', 'fireflies', 'sparkle', 'bubbles']);

function material(type) {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: ADDITIVE.has(type) ? THREE.AdditiveBlending : THREE.NormalBlending,
    side: THREE.DoubleSide,
    uniforms: { uTime, uFloor, uOpen, uTone },
    vertexShader: `
      attribute vec3 aA; attribute vec4 aB; attribute vec4 aC; attribute vec4 aSeed; attribute vec3 aColor;
      uniform float uTime, uFloor, uOpen; uniform vec3 uTone;
      varying vec2 vUv; varying vec3 vColor; varying float vAlpha;
      void main() {
        float size = 0.1, alpha = 1.0, spin = 0.0, squash = 1.0;
        ${MOTION[type]}
        vec2 corner = position.xy;
        float cs = cos(spin), sn = sin(spin);
        vec2 off = mat2(cs, sn, -sn, cs) * vec2(corner.x * squash, corner.y);
        vec4 mv = viewMatrix * vec4(p, 1.0);
        float d = -mv.z;
        mv.xy += off * size;
        vUv = corner * 2.0;
        vColor = aColor * ${type === 'ambient' ? 'uTone' : 'vec3(1.0)'};
        vAlpha = alpha * smoothstep(0.25, size * 1.5 + 0.8, d) * (1.0 - smoothstep(130.0, 200.0, d));
        gl_Position = vAlpha > 0.002 ? projectionMatrix * mv : vec4(2.0, 2.0, 2.0, 1.0);
      }`,
    fragmentShader: `
      varying vec2 vUv; varying vec3 vColor; varying float vAlpha;
      void main() {
        vec2 uv = vUv;
        float r = length(uv);
        ${SHAPE[type]}
        a *= vAlpha;
        if (a < 0.004) discard;
        gl_FragColor = vec4(c, a);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

class Batch {
  constructor() { this.a = []; this.b = []; this.c = []; this.seed = []; this.color = []; this.n = 0; this.box = []; }
  push(a, b, size, color, floor = 0) {
    this.a.push(a.x, a.y, a.z);
    this.b.push(...b);
    this.c.push(size, floor, 0, 0);
    this.seed.push(Math.random(), Math.random(), Math.random(), Math.random());
    this.color.push(color.r, color.g, color.b);
    this.n++;
  }
  /** the numbers of one emitter, for its type's shared mesh (class Shared) */
  arrays() { return { n: this.n, data: [this.a, this.b, this.c, this.seed, this.color].map((d) => new Float32Array(d)) }; }
  mesh(type) {
    const quad = new THREE.PlaneGeometry(1, 1);
    const g = new THREE.InstancedBufferGeometry();
    g.index = quad.index;
    g.setAttribute('position', quad.getAttribute('position'));
    const attr = (name, data, n) => g.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(data), n));
    attr('aA', this.a, 3);
    attr('aB', this.b, 4);
    attr('aC', this.c, 4);
    attr('aSeed', this.seed, 4);
    attr('aColor', this.color, 3);
    g.instanceCount = this.n;
    const m = new THREE.Mesh(g, material(type));
    m.frustumCulled = false;
    m.renderOrder = 5;
    m.name = `particles_${type}`;
    return m;
  }
}

// Every emitter of a type is drawn by one mesh. Only those near the camera are in its buffers: when that set changes
// (at most every 0.3 s) they are copied together again, so what is far away costs neither a call nor a vertex.
const SIZES = [3, 4, 4, 4, 3];
class Shared {
  constructor(type, list) {
    this.list = list; this.shown = ''; this.dirty = true;
    const all = new Batch(), total = list.reduce((a, e) => a + e.n, 0);
    this.mesh = all.mesh(type); const g = this.mesh.geometry;
    this.attrs = ['aA', 'aB', 'aC', 'aSeed', 'aColor'].map((name, k) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(total * SIZES[k]), SIZES[k]).setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a; });
    this.mesh.visible = false;
  }
  show(cam) {
    const near = this.list.filter((e) => Math.hypot(e.pos.x - cam.x, e.pos.z - cam.z) < e.reach + 40), key = near.map((e) => e.no).join();
    if (key === this.shown && !this.dirty) return;
    this.shown = key; this.dirty = false;
    let at = 0;
    for (const e of near) { this.attrs.forEach((a, k) => a.array.set(e.data[k], at * SIZES[k])); at += e.n; }
    this.attrs.forEach((a, k) => { a.clearUpdateRanges(); a.addUpdateRange(0, at * SIZES[k]); a.needsUpdate = true; });
    this.mesh.geometry.instanceCount = at; this.mesh.visible = at > 0;
  }
}

const col = (hex) => new THREE.Color(hex);
const DEFAULTS = {
  fountain: '#bfe6ff', steam: '#e8d8f0', smoke: '#6a5a80', fireflies: '#d8ff8a',
  sparkle: '#ffe2a0', mist: '#9a86d0', bubbles: '#bfeeff', petals: '#ff9fce',
};

function buildEmitter(m, world) {
  const type = m.id;
  const p = m.props;
  const color = col(p.color || DEFAULTS[type]);
  const radius = p.radius ?? p.r;
  const hx = p.w ? p.w / 2 : radius;
  const hz = p.d ? p.d / 2 : radius;
  const scale = p.scale ?? 1;
  const rate = p.rate ?? 1;
  const batch = new Batch();
  const pos = m.pos;
  const tmp = new THREE.Vector3();
  // the floor under the emitter: what falls or drifts near the ground stops there, not at the world's zero
  const floor = world.hasFloor?.(pos.x, pos.z) ? Math.min(pos.y, world.ground(pos.x, pos.z, pos.y)) : 0;
  const count = (n) => Math.max(4, Math.round(p.count ?? n * rate));

  if (type === 'fountain') {
    const R = radius ?? 1.1;
    const drop = Math.max(0.6, Math.min(pos.y - 0.3, R > 2 ? pos.y - 1.2 : 1.6));
    const n = count(Math.min(1500, 260 + R * 300));
    const jets = R > 2 ? 12 : 8;
    for (let i = 0; i < n; i++) {
      const arc = i % 3 !== 0; // two thirds in arcs, one third in the central plume
      const a = arc ? (Math.floor(Math.random() * jets) / jets) * Math.PI * 2 + (Math.random() - 0.5) * 0.09 : Math.random() * Math.PI * 2;
      const vy = arc ? 2.4 * Math.sqrt(Math.min(2, R)) * (0.92 + Math.random() * 0.16) : (2 + Math.random() * 2.6) * Math.sqrt(Math.min(2, R) / 1.4);
      const T = (vy + Math.sqrt(vy * vy + 19.6 * drop)) / 9.8;
      const vh = ((arc ? 0.9 + Math.random() * 0.1 : Math.random() * 0.3) * R) / T;
      batch.push(pos, [Math.cos(a) * vh, vy, Math.sin(a) * vh, T], arc ? 0.085 : 0.12, color);
    }
  } else if (type === 'steam' || type === 'smoke') {
    const smoke = type === 'smoke';
    const r = radius ?? (smoke ? 0.8 : 0.25);
    const n = count(smoke ? 26 : 16);
    for (let i = 0; i < n; i++) {
      batch.push(pos, [r * 2, (smoke ? 4.5 : 1.8) * scale, r * 2, (smoke ? 7 : 3.2) * (0.8 + Math.random() * 0.4)], (smoke ? 1.3 : 0.6) * scale, color);
    }
  } else if (type === 'fireflies') {
    const x = hx ?? 4, z = hz ?? 4;
    const n = count(Math.min(110, 12 + x * z * 0.5));
    for (let i = 0; i < n; i++) batch.push(pos, [x, Math.min(2.2, pos.y - floor + 0.6), z, 1], 0.2 * scale, color, floor);
  } else if (type === 'sparkle') {
    const x = hx ?? 1.6, z = hz ?? 1.6;
    const n = count(Math.min(70, 14 + x * 7));
    for (let i = 0; i < n; i++) batch.push(pos, [x, Math.max(0.8, x * 0.55), z, 1], 0.32 * scale, color, floor);
  } else if (type === 'mist') {
    const x = hx ?? 4, z = hz ?? 4;
    const n = count(Math.max(10, Math.min(46, (x * z) / 3)));
    for (let i = 0; i < n; i++) batch.push(tmp.copy(pos), [x, 0.8, z, 1], Math.min(5, 1.6 + Math.min(x, z) * 0.45) * scale, color);
  } else if (type === 'bubbles') {
    const x = hx ?? 1, z = hz ?? 1;
    const n = count(30);
    for (let i = 0; i < n; i++) batch.push(pos, [x, 3.5 * scale, z, 5 * (0.7 + Math.random() * 0.6)], 0.13 * scale, color);
  } else if (type === 'petals') {
    const x = hx ?? 4, z = hz ?? 4;
    const n = count(Math.min(150, 24 + x * 9));
    const fall = Math.max(1.5, pos.y - floor);
    const alt = col(p.color || '#ffd0e8');
    for (let i = 0; i < n; i++) batch.push(pos, [x, fall, z, 3 + fall * 1.2], 0.14 * scale, i % 4 ? color : alt, floor);
  } else {
    return null;
  }
  return { ...batch.arrays(), pos, reach: 80 + (hx ?? 4) * 3, type, floor, hx, hz };
}

// what drifts in the air of each land: the pink petals are the hub's; elsewhere they take the land's own colours
const TONES = {
  hub: [1, 1, 1], court: [1.0, 0.86, 0.62], hexwood: [0.62, 0.95, 0.55],
  circuit: [0.45, 0.8, 1.0], lagoon: [0.82, 0.95, 1.0], revue: [1.0, 0.45, 0.5],
};
const toneNow = new THREE.Color(1, 1, 1);
const toneGoal = new THREE.Color(1, 1, 1);
const spot = { x: 0, z: 0 };

/** The floor under the camera and whether a deck or roof closes the sky above it: the air-borne petals follow. */
function ambientAir(dt, cam) {
  const world = ctxRef.world;
  const k = Math.min(1, dt * 4);
  let floor = uFloor.value, open = 1;
  if (world.hasFloor?.(cam.x, cam.z)) {
    floor = world.ground(cam.x, cam.z, cam.y);
    open = world.ground(cam.x, cam.z, 1e6) > floor + 2.5 ? 0 : 1; // something walkable overhead: a bridge, a stand
  }
  uFloor.value += (floor - uFloor.value) * (Math.abs(floor - uFloor.value) > 3 ? 1 : k);
  uOpen.value += (open - uOpen.value) * Math.min(1, dt * 2);
  spot.x = cam.x; spot.z = cam.z;
  const t = TONES[world.zoneAt?.(spot)] || TONES.hub;
  toneGoal.setRGB(t[0], t[1], t[2]);
  toneNow.lerp(toneGoal, Math.min(1, dt * 1.5));
  uTone.value.copy(toneNow);
}

const emitters = [], shared = [];
let timer = 0;
let ctxRef = null;

// The walkable floor is not always the drawn one: a boardwalk or a ledge may be solid to the eye and not to
// the feet. Petals, sparkles and fireflies stop on the first upward-facing drawn surface under the mark
// (centre and the four edges of the volume).
const SETTLE = new Set(['petals', 'fireflies', 'sparkle']);
const REACH = 30; // metres
let started = false, frames = 0;
const breath = () => new Promise((r) => setTimeout(r, 4));
/** Once the park stands, mesh by mesh: the triangles are gone through in the back room (core/drops.js). */
async function settleAll(scene) {
  const points = [], tops = []; // five to an emitter: x, y, z
  const those = emitters.filter((e) => SETTLE.has(e.type));
  for (const { pos, hx = 0, hz = 0 } of those) for (const [fx, fz] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) points.push(pos.x + fx * hx * 0.8, pos.y, pos.z + fz * hz * 0.8);
  const meshes = [], box = new THREE.Box3();
  scene.traverse((o) => { // not only the visible: the lands far from the camera are switched off at the start
    const mat = Array.isArray(o.material) ? o.material[0] : o.material;
    if (o.isMesh && !o.isSkinnedMesh && !o.isInstancedMesh && o.geometry?.attributes?.position && !mat?.transparent && !/^(particles_|far_|shell_|ltmid_|water_|wet)|DYN__|SKY__/.test(o.name)) meshes.push(o);
  });
  let t0 = performance.now();
  for (const o of meshes) {
    if (performance.now() - t0 > 2) { await breath(); t0 = performance.now(); }
    const g = o.geometry;
    if (!g.boundingBox) { if (!g.attributes.position.array && !g.attributes.position.data?.array) continue; g.computeBoundingBox(); }
    box.copy(g.boundingBox).applyMatrix4(o.matrixWorld);
    const under = [];
    for (let i = 0; i < points.length; i += 3) if (points[i] >= box.min.x && points[i] <= box.max.x && points[i + 2] >= box.min.z && points[i + 2] <= box.max.z && box.min.y <= points[i + 1]) under.push(i / 3);
    const position = under.length && attribute(g.attributes.position);
    if (!position) continue;
    const what = { position, index: g.index?.array || null, matrix: o.matrixWorld.toArray(), points: Float32Array.from(under.flatMap((i) => points.slice(i * 3, i * 3 + 3))), reach: REACH };
    const found = await job('drops', what).catch(() => dropOnto(what));
    under.forEach((i, k) => { if (!(found[k] <= (tops[i] ?? -Infinity)) && !Number.isNaN(found[k])) tops[i] = found[k]; });
    t0 = performance.now();
  }
  for (const [n, e] of those.entries()) {
    const hits = [0, 1, 2, 3, 4].map((k) => tops[n * 5 + k]).filter((h) => h !== undefined);
    if (hits.length) { rest(e, Math.max(e.floor, ...hits)); await breath(); }
  }
}
function rest(e, top) {
  const { pos } = e;
  if (top <= e.floor + 0.05) return;
  e.floor = top;
  const [, b, c] = e.data;
  const fall = e.type === 'petals' ? Math.max(1.5, pos.y - top) : e.type === 'fireflies' ? Math.min(2.2, pos.y - top + 0.6) : null;
  for (let i = 0; i < e.n; i++) {
    c[i * 4 + 1] = top;
    if (fall != null) { b[i * 4 + 1] = fall; if (e.type === 'petals') b[i * 4 + 3] = 3 + fall * 1.2; }
  }
  e.shared.dirty = true;
}

export default {
  id: 'particles',
  async init(ctx) {
    ctxRef = ctx;
    const unknown = new Set();
    for (const m of ctx.world.marks('EMITTER')) {
      const e = buildEmitter(m, ctx.world);
      if (!e) { unknown.add(m.id); continue; }
      e.no = emitters.length;
      emitters.push(e);
    }
    for (const type of new Set(emitters.map((e) => e.type))) {
      const one = new Shared(type, emitters.filter((e) => e.type === type));
      for (const e of one.list) e.shared = one;
      shared.push(one);
      ctx.scene.add(one.mesh);
    }
    if (unknown.size) console.warn('[particles] unknown emitter types:', [...unknown].join(', '));

    const ambient = new Batch();
    const zero = new THREE.Vector3();
    const tints = ['#ff9fce', '#ffc1df', '#c79aff', '#ff86bd'].map(col);
    for (let i = 0; i < 260; i++) ambient.push(zero, [0, 0, 0, 0], 0.09, tints[i % tints.length]);
    ctx.scene.add(ambient.mesh('ambient'));
  },
  update(dt, t) {
    uTime.value = t;
    if (ctxRef) ambientAir(dt, ctxRef.camera.position);
    if (ctxRef && !started && ++frames > 20) {
      started = true;
      settleAll(ctxRef.scene).catch((e) => console.warn('[particles] not settled:', e)).then(() => { ctxRef.lifeSettled = true; });
    }
    timer -= dt;
    if (timer > 0 || !ctxRef) return;
    timer = 0.3;
    const cam = ctxRef.camera.position;
    for (const one of shared) one.show(cam);
  },
};
