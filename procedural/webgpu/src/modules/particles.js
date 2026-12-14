// GPU particles (all motion in the vertex shader) for EMITTER marks, plus petals drifting round the
// player. Types: fountain steam fireflies petals sparkle mist bubbles smoke.
import * as THREE from 'three';
import {
  attribute as tslAttr, uniform, varying, select,
  float, vec2, vec3, vec4,
  sin, cos, pow, exp, length, dot, abs, max, clamp, fract, floor, mod, smoothstep,
  positionLocal, cameraPosition, cameraViewMatrix, cameraProjectionMatrix,
} from 'three/tsl';
import { attribute, job } from '../core/backroom.js';
import { dropOnto } from '../core/drops.js';

const uTime = uniform(0);
// the ambient petals follow the floor the camera is over, and thin out where it is under a roof
const uFloor = uniform(0);
const uOpen = uniform(1);
const uTone = uniform(new THREE.Color(1, 1, 1));

const ADDITIVE = new Set(['fountain', 'fireflies', 'sparkle', 'bubbles']);

function material(type) {
  const aA = tslAttr('aA', 'vec3');
  const aB = tslAttr('aB', 'vec4');
  const aC = tslAttr('aC', 'vec4');
  const aSeed = tslAttr('aSeed', 'vec4');
  const aColor = tslAttr('aColor', 'vec3');

  let p;
  let size = aC.x;
  let alpha = float(1.0);
  let spin = float(0.0);
  let squash = float(1.0);

  if (type === 'fountain') {
    const t = fract(uTime.div(aB.w).add(aSeed.x)).mul(aB.w);
    p = aA.add(vec3(aB.x.mul(t), aB.y.mul(t).sub(t.mul(t).mul(4.9)), aB.z.mul(t)));
    size = aC.x.mul(float(0.7).add(aSeed.y.mul(0.9)));
    const frac = t.div(aB.w);
    alpha = smoothstep(0.0, 0.08, frac).mul(float(1.0).sub(smoothstep(0.78, 1.0, frac)));
  } else if (type === 'steam' || type === 'smoke') {
    const k = fract(uTime.div(aB.w).add(aSeed.x));
    const isSmoke = type === 'smoke';
    const ox = aSeed.y.sub(0.5).mul(aB.x).add(sin(k.mul(isSmoke ? 6.0 : 5.0).add(aSeed.z.mul(6.0))).mul(isSmoke ? 0.25 : 0.18).mul(k));
    const oz = aSeed.z.sub(0.5).mul(aB.z).add(cos(k.mul(isSmoke ? 5.0 : 4.0).add(aSeed.y.mul(6.0))).mul(isSmoke ? 0.25 : 0.18).mul(k));
    p = aA.add(vec3(isSmoke ? ox.add(k.mul(k).mul(1.4)) : ox, k.mul(aB.y), oz));
    size = aC.x.mul(float(isSmoke ? 0.4 : 0.35).add(k.mul(isSmoke ? 1.8 : 1.1)));
    alpha = smoothstep(0.0, isSmoke ? 0.1 : 0.15, k).mul(float(1.0).sub(k));
  } else if (type === 'fireflies') {
    const t = uTime.mul(aB.w).mul(float(0.4).add(aSeed.w));
    const px = aA.x.add(aSeed.x.sub(0.5).mul(2.0).mul(aB.x)).add(sin(t.mul(0.7).add(aSeed.y.mul(20.0))).mul(0.9));
    const py = max(aA.y.add(aSeed.y.sub(0.5).mul(2.0).mul(aB.y)).add(sin(t.mul(1.1).add(aSeed.z.mul(20.0))).mul(0.5)), aC.y.add(0.25));
    const pz = aA.z.add(aSeed.z.sub(0.5).mul(2.0).mul(aB.z)).add(cos(t.mul(0.9).add(aSeed.x.mul(20.0))).mul(0.9));
    p = vec3(px, py, pz);
    size = aC.x;
    alpha = pow(float(0.5).add(sin(uTime.mul(float(1.2).add(aSeed.w.mul(2.0))).add(aSeed.x.mul(40.0))).mul(0.5)), float(2.0));
  } else if (type === 'sparkle') {
    const cycle = uTime.mul(float(0.35).add(aSeed.w.mul(0.4))).add(aSeed.x.mul(10.0));
    const n = floor(cycle);
    const k = fract(cycle);
    const r = fract(aSeed.xyz.add(vec3(0.6180, 0.4142, 0.7320).mul(n)));
    const rawP = aA.add(r.sub(0.5).mul(2.0).mul(aB.xyz));
    p = vec3(rawP.x, max(rawP.y, aC.y.add(0.2)), rawP.z);
    size = aC.x.mul(float(0.6).add(aSeed.y));
    alpha = pow(max(float(0.0), sin(k.mul(3.14159))), float(6.0));
  } else if (type === 'mist') {
    const t = uTime.mul(0.05).mul(float(0.5).add(aSeed.w));
    p = aA.add(vec3(
      aSeed.x.sub(0.5).mul(2.0).mul(aB.x).add(sin(t.mul(3.0).add(aSeed.y.mul(30.0))).mul(1.6)),
      aSeed.y.mul(aB.y),
      aSeed.z.sub(0.5).mul(2.0).mul(aB.z).add(cos(t.mul(2.3).add(aSeed.x.mul(30.0))).mul(1.6))
    ));
    size = aC.x.mul(float(0.7).add(aSeed.w.mul(0.7)));
    alpha = float(0.6).add(sin(uTime.mul(0.4).add(aSeed.z.mul(20.0))).mul(0.4));
  } else if (type === 'bubbles') {
    const k = fract(uTime.div(aB.w).add(aSeed.x));
    p = aA.add(vec3(
      aSeed.y.sub(0.5).mul(2.0).mul(aB.x).add(sin(k.mul(12.0).add(aSeed.z.mul(9.0))).mul(0.25)),
      k.mul(aB.y),
      aSeed.z.sub(0.5).mul(2.0).mul(aB.z).add(cos(k.mul(10.0).add(aSeed.y.mul(9.0))).mul(0.25))
    ));
    size = aC.x.mul(float(0.5).add(aSeed.w));
    alpha = smoothstep(0.0, 0.1, k).mul(float(1.0).sub(smoothstep(0.85, 1.0, k)));
  } else if (type === 'petals') {
    const k = fract(uTime.div(aB.w.mul(float(0.7).add(aSeed.w.mul(0.6)))).add(aSeed.x));
    const px = aA.x.add(aSeed.y.sub(0.5).mul(2.0).mul(aB.x)).add(sin(uTime.mul(0.9).add(aSeed.x.mul(30.0))).mul(0.6)).add(k.mul(1.2));
    const py = max(aA.y.sub(k.mul(aB.y)), aC.y.add(0.09));
    const pz = aA.z.add(aSeed.z.sub(0.5).mul(2.0).mul(aB.z)).add(cos(uTime.mul(0.7).add(aSeed.y.mul(30.0))).mul(0.6));
    p = vec3(px, py, pz);
    size = aC.x.mul(float(0.7).add(aSeed.y.mul(0.6)));
    alpha = smoothstep(0.0, 0.08, k).mul(float(1.0).sub(smoothstep(0.9, 1.0, k)));
    spin = uTime.mul(float(1.0).add(aSeed.w.mul(2.0))).add(aSeed.x.mul(20.0));
    squash = float(0.35).add(abs(sin(uTime.mul(1.7).mul(float(0.5).add(aSeed.z)).add(aSeed.y.mul(9.0)))).mul(0.65));
  } else {
    // ambient petals wrapped around camera
    const box = vec3(36.0, 11.0, 36.0);
    const drift = vec3(
      uTime.mul(0.55).add(sin(uTime.mul(0.6).add(aSeed.x.mul(30.0))).mul(0.7)),
      uTime.mul(float(0.35).add(aSeed.w.mul(0.35))).negate(),
      uTime.mul(0.18).add(cos(uTime.mul(0.5).add(aSeed.y.mul(30.0))).mul(0.7))
    );
    const centre = vec3(cameraPosition.x, uFloor, cameraPosition.z);
    const q = mod(aSeed.xyz.mul(box).add(drift).sub(centre), box);
    p = centre.add(q).sub(vec3(18.0, 0.0, 18.0));
    size = aC.x.mul(float(0.7).add(aSeed.y.mul(0.6)));
    alpha = uOpen
      .mul(smoothstep(0.1, 1.2, p.y.sub(uFloor)))
      .mul(float(1.0).sub(smoothstep(13.0, 18.0, length(p.xz.sub(cameraPosition.xz)))));
    spin = uTime.mul(float(0.8).add(aSeed.w.mul(2.0))).add(aSeed.x.mul(20.0));
    squash = float(0.35).add(abs(sin(uTime.mul(1.5).mul(float(0.5).add(aSeed.z)).add(aSeed.y.mul(9.0)))).mul(0.65));
  }

  const corner = positionLocal.xy;
  const cs = cos(spin);
  const sn = sin(spin);
  const cx = corner.x.mul(squash);
  const cy = corner.y;
  const offX = cs.mul(cx).sub(sn.mul(cy)).mul(size);
  const offY = sn.mul(cx).add(cs.mul(cy)).mul(size);

  const mvBase = cameraViewMatrix.mul(vec4(p, 1.0));
  const d = mvBase.z.negate();
  const mv = vec4(mvBase.x.add(offX), mvBase.y.add(offY), mvBase.z, float(1.0));
  const vAlphaVert = alpha.mul(smoothstep(0.25, size.mul(1.5).add(0.8), d)).mul(float(1.0).sub(smoothstep(130.0, 200.0, d)));
  const clipPos = select(vAlphaVert.greaterThan(0.002), cameraProjectionMatrix.mul(mv), vec4(2.0, 2.0, 2.0, 1.0));

  const vUv = varying(corner.mul(2.0), 'vPartUv');
  const vCol = varying(type === 'ambient' ? aColor.mul(uTone) : aColor, 'vPartCol');
  const vAlpha = varying(vAlphaVert, 'vPartAlpha');

  const r = length(vUv);
  let shapeAlpha;
  let shapeCol = vCol;

  if (type === 'fountain') {
    shapeAlpha = exp(r.mul(r).mul(-3.5));
    shapeCol = vCol.mul(float(0.7).add(shapeAlpha.mul(0.6)));
  } else if (type === 'steam') {
    shapeAlpha = pow(max(float(0.0), float(1.0).sub(r)), float(1.6)).mul(0.2);
  } else if (type === 'smoke') {
    shapeAlpha = pow(max(float(0.0), float(1.0).sub(r)), float(1.4)).mul(0.28);
  } else if (type === 'mist') {
    shapeAlpha = pow(max(float(0.0), float(1.0).sub(r)), float(1.8)).mul(0.11);
  } else if (type === 'fireflies') {
    shapeAlpha = exp(r.mul(r).mul(-40.0)).add(exp(r.mul(r).mul(-5.0)).mul(0.35));
    shapeCol = vCol.mul(2.0);
  } else if (type === 'sparkle') {
    const s1 = max(float(0.0), float(1.0).sub(abs(vUv.x).mul(14.0)).sub(abs(vUv.y)));
    const s2 = max(float(0.0), float(1.0).sub(abs(vUv.y).mul(14.0)).sub(abs(vUv.x)));
    shapeAlpha = clamp(s1.add(s2).add(exp(r.mul(r).mul(-30.0))), 0.0, 1.0);
    shapeCol = vCol.mul(2.2);
  } else if (type === 'bubbles') {
    const ring = smoothstep(0.62, 0.82, r).mul(float(1.0).sub(smoothstep(0.86, 1.0, r)));
    const hiVec = vUv.sub(vec2(-0.3, 0.35));
    shapeAlpha = ring.add(exp(dot(hiVec, hiVec).mul(-30.0)));
    shapeCol = vCol.mul(1.35);
  } else {
    // petals & ambient
    const pq = vec2(vUv.x.mul(1.7), vUv.y);
    const notch = max(float(0.0), vUv.y.sub(0.55)).mul(max(float(0.0), float(1.0).sub(abs(vUv.x).mul(3.0))));
    shapeAlpha = float(1.0).sub(smoothstep(0.82, 1.0, length(pq).add(notch.mul(2.0))));
    shapeCol = vCol.mul(float(0.65).add(smoothstep(-1.0, 1.0, vUv.y).mul(0.45)));
  }

  const mat = new THREE.MeshBasicNodeMaterial({
    name: `nk_particles_${type}`,
    transparent: true,
    depthWrite: false,
    blending: ADDITIVE.has(type) ? THREE.AdditiveBlending : THREE.NormalBlending,
    side: THREE.DoubleSide,
  });
  mat.vertexNode = clipPos;
  mat.colorNode = shapeCol;
  mat.opacityNode = clamp(shapeAlpha.mul(vAlpha), 0.0, 1.0);
  return mat;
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
