// Lights in the water: jellyfish that pulse and drift (a glass bell standing out of the surface, tentacles and
// glow seen through it) and floating lily lamps. One draw call per sheet that has any.
import * as THREE from 'three';
import { shared, WAVES } from './shared.js';

const VERT = /* glsl */`
attribute vec4 aA; // x, z, size, seed
attribute vec4 aC; // r, g, b, kind (0 jellyfish, 1 lily)
attribute float aPart; // 0 the card lying in the water, 1 the bell that stands out of it
uniform float uWTime; uniform float uY;
varying vec2 vQ; varying vec3 vC; varying float vKind; varying float vSeed; varying vec3 vW; varying vec3 vN; varying float vPart;
void main() {
  float t = uWTime, s = aA.w;
  // a slow wandering loop of its own
  float ang = t * (0.05 + 0.05 * fract(s * 7.3)) * (fract(s * 3.1) > 0.5 ? 1.0 : -1.0) + s * 40.0;
  float rad = aC.w < 0.5 ? 1.5 + 2.5 * fract(s * 5.7) : 0.3;
  vec2 c = aA.xy + vec2(cos(ang), sin(ang * 0.83 + s)) * rad;
  vec2 head = normalize(vec2(-sin(ang), cos(ang * 0.83 + s) * 0.83) + 1e-4);
  vec2 q = position.xy;
  vQ = q; vC = aC.rgb; vKind = aC.w; vSeed = s;
  vec2 p = c + (head * q.y + vec2(head.y, -head.x) * q.x) * aA.z;
  vW = vec3(p.x, uY, p.y);
  vPart = aPart; vN = vec3(0.0, 1.0, 0.0);
  if (aPart > 0.5) {
    // the bell: a dome with thickness, squeezing as it swims, its crown just out of the water
    float pulse = 0.5 + 0.5 * sin(t * 1.6 + s * 30.0);
    float wide = (0.3 + 0.05 * pulse) * aA.z, tall = (0.3 - 0.06 * pulse) * aA.z;
    vec2 bc = c + head * 0.42 * aA.z;
    vec3 d = position;
    vW = vec3(bc.x + (head.x * d.z + head.y * d.x) * wide, uY - 0.09 * aA.z + d.y * tall + 0.03 * sin(t * 0.9 + s * 12.0), bc.y + (head.y * d.z - head.x * d.x) * wide);
    vN = normalize(vec3((head.x * d.z + head.y * d.x) / wide, d.y / tall, (head.y * d.z - head.x * d.x) / wide));
    if (aC.w > 0.5) vW = vec3(c.x, uY - 1.0, c.y); // lilies have none
  }
  gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0);
}`;
const FRAG = /* glsl */`
precision highp float;
varying vec2 vQ; varying vec3 vC; varying float vKind; varying float vSeed; varying vec3 vW; varying vec3 vN; varying float vPart;
uniform float uGlow;
${WAVES}
void main() {
  vec3 toP = vW - cameraPosition;
  float dist = length(toP);
  if (vPart > 0.5) {
    // glass lit from inside: bright where it turns away, veined, brighter at the crown
    float pulse = 0.5 + 0.5 * sin(uWTime * 1.6 + vSeed * 30.0);
    vec3 N = normalize(vN);
    float rim = pow(1.0 - abs(dot(N, -toP / dist)), 1.6);
    float ribs = 0.75 + 0.25 * cos(atan(N.z, N.x) * 8.0);
    float g = (0.16 + 0.85 * rim * ribs + 0.25 * N.y * N.y) * (0.7 + 0.4 * pulse) * uGlow / (1.0 + dist * dist * 0.00008);
    gl_FragColor = vec4(mix(vC, vec3(1.0), rim * 0.45) * g * 0.9, 0.0);
    return;
  }
  vec2 slope = nkWaveSlope(vW.xz, 0.5, dist);
  vec2 q = vQ + slope * 0.9;
  float t = uWTime;
  float a;
  vec3 col = vC;
  if (vKind < 0.5) {
    // bell: a soft dome with a bright rim that squeezes; tentacles trail behind it
    float pulse = 0.5 + 0.5 * sin(t * 1.6 + vSeed * 30.0);
    vec2 b = (q - vec2(0.0, 0.42)) / vec2(0.34 + 0.05 * pulse, 0.3 - 0.04 * pulse);
    float r = length(b);
    float bell = smoothstep(1.0, 0.55, r) * 0.55 + smoothstep(0.25, 0.0, abs(r - 0.82)) * 0.9 + smoothstep(0.5, 0.0, r) * 0.35;
    float tent = 0.0;
    for (int i = 0; i < 4; i++) {
      float fi = float(i);
      float x0 = (fi - 1.5) * 0.13;
      float wob = sin(q.y * 7.0 + t * 1.8 + fi * 1.7 + vSeed * 9.0) * 0.05 * (0.5 - q.y);
      float d = abs(q.x - x0 - wob);
      tent += smoothstep(0.035, 0.0, d) * smoothstep(-0.95, -0.2, q.y) * smoothstep(0.35, 0.15, q.y);
    }
    float halo = exp(-dot(q - vec2(0.0, 0.2), q - vec2(0.0, 0.2)) * 3.5) * 0.3;
    a = bell * 0.35 + tent * 0.6 + halo;
    col = mix(vC, vec3(1.0), smoothstep(0.9, 1.6, bell)) * (0.75 + 0.35 * pulse);
  } else {
    float r = length(q);
    float petals = 0.5 + 0.5 * cos(atan(q.y, q.x) * 6.0 + vSeed * 5.0);
    a = smoothstep(0.42 + 0.1 * petals, 0.3, r) * 0.9 + exp(-r * r * 5.0) * 0.6;
    col = mix(vC, vec3(1.0, 0.92, 0.7), smoothstep(0.2, 0.0, r)) * (0.85 + 0.15 * sin(t * 2.3 + vSeed * 50.0));
  }
  float nv = max(-toP.y / dist, 0.0);
  a *= mix(mix(0.3, 1.0, smoothstep(0.03, 0.4, nv)), 1.0, vKind) * uGlow / (1.0 + dist * dist * 0.00008);
  gl_FragColor = vec4(col * a * 1.5, 0.0);
}`;

const JELLY = ['#c58bff', '#ff8fe0', '#8fd0ff', '#b9a0ff', '#ffb0f0'];
const LILY = ['#ffd08a', '#ffb0c8', '#fff0c0'];

function inPoly(poly, x, z) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i], b = poly[j];
    if ((a[1] > z) !== (b[1] > z) && x < ((b[0] - a[0]) * (z - a[1])) / (b[1] - a[1]) + a[0]) inside = !inside;
  }
  return inside;
}
function edgeDistance(poly, x, z) {
  let best = Infinity;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[j], b = poly[i];
    const dx = b[0] - a[0], dz = b[1] - a[1];
    const t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1)));
    best = Math.min(best, Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t));
  }
  return best;
}

/** sheet (from createSheet), jellyfish and lilies: how many. Returns the mesh (or null). */
export function createLife(ctx, sheet, { jellyfish = 0, lilies = 0 } = {}) {
  const n = jellyfish + lilies;
  if (!n) return null;
  const a = [], c = [];
  const { box, poly } = sheet;
  let seed = 1 + sheet.centre.x * 13.7 + sheet.centre.z * 3.1;
  const rnd = () => { seed = Math.sin(seed * 12.9898 + 4.1) * 43758.5453; return seed - Math.floor(seed); };
  let made = 0;
  for (let tries = 0; made < n && tries < n * 60; tries++) {
    const x = box.x0 + rnd() * (box.x1 - box.x0), z = box.z0 + rnd() * (box.z1 - box.z0);
    const jelly = made < jellyfish;
    if (!inPoly(poly, x, z) || edgeDistance(poly, x, z) < (jelly ? 5 : 1.2)) continue;
    const col = new THREE.Color((jelly ? JELLY : LILY)[Math.floor(rnd() * (jelly ? JELLY : LILY).length)]);
    a.push(x, z, jelly ? 0.9 + rnd() * 0.9 : 0.32 + rnd() * 0.12, rnd());
    c.push(col.r, col.g, col.b, jelly ? 0 : 1);
    made++;
  }
  if (!made) return null;
  const g = new THREE.InstancedBufferGeometry();
  // the card, then a dome of 10 x 4 faces
  const pos = [-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], part = [0, 0, 0, 0], index = [0, 1, 2, 0, 2, 3];
  const SEG = 10, RINGS = 4;
  for (let j = 0; j <= RINGS; j++) {
    const el = (j / RINGS) * Math.PI * 0.5;
    for (let i = 0; i <= SEG; i++) {
      const az = (i / SEG) * Math.PI * 2;
      pos.push(Math.cos(az) * Math.cos(el), Math.sin(el), Math.sin(az) * Math.cos(el));
      part.push(1);
    }
  }
  for (let j = 0; j < RINGS; j++) for (let i = 0; i < SEG; i++) {
    const p0 = 4 + j * (SEG + 1) + i, p1 = p0 + 1, p2 = p0 + SEG + 1, p3 = p2 + 1;
    index.push(p0, p2, p1, p1, p2, p3);
  }
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('aPart', new THREE.Float32BufferAttribute(part, 1));
  g.setIndex(index);
  g.setAttribute('aA', new THREE.InstancedBufferAttribute(new Float32Array(a), 4));
  g.setAttribute('aC', new THREE.InstancedBufferAttribute(new Float32Array(c), 4));
  g.instanceCount = made;
  const mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({
    name: 'nk_water_life', vertexShader: VERT, fragmentShader: FRAG,
    uniforms: { ...shared, uY: { value: sheet.y + 0.025 }, uGlow: { value: 1 } },
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -1;
  mesh.userData.nkWater = true;
  ctx.scene.add(mesh);
  return mesh;
}
