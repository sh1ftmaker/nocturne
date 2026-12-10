// The HDR pipeline and the quality presets (button bottom right, or G).
//
//   scene (linear half float, MSAA, depth texture)
//     -> resolve: reflections on wet ground and water (screen-space march, only where the baked wet mask
//                 says the ground is glossy) and height fog tinted by the lights nearby
//     -> bloom:   13-tap downsample chain / tent upsample, soft knee, no hard threshold
//     -> final:   exposure, ACES tone curve, twilight grade, dither
//
// The wet mask is a top-down picture of the park's ground (which paving is glossy, where water is), drawn
// once whenever the fixed scenery changes. Resolution follows measured GPU time when the browser offers a
// timer query, and frame time otherwise.
import * as THREE from 'three';
import { GRID } from '../core/lighting.js';

const QUALITY = {
  high: { ratio: 2, samples: 4, lights: 16, ssr: 28, grow: 1.26, shadow: 4096, bloom: 6, label: 'High' },
  medium: { ratio: 1.25, samples: 4, lights: 8, ssr: 16, grow: 1.46, shadow: 4096, bloom: 6, label: 'Medium' },
  low: { ratio: 1, samples: 0, lights: 6, ssr: 0, grow: 1.5, shadow: 2048, bloom: 5, label: 'Low' },
};
const DEFAULT = 'medium';
const WET_SIZE = 2048;
const PARK = { x0: GRID.x0, z0: GRID.z0, w: GRID.w * GRID.cell, h: GRID.h * GRID.cell };

const VERT = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';

const RESOLVE = /* glsl */`
uniform sampler2D tColor; uniform sampler2D tDepth; uniform sampler2D tWet; uniform sampler2D tAmb; uniform sampler2D tNoise;
uniform mat4 uProjInv; uniform mat4 uCamWorld; uniform mat4 uViewProj;
uniform vec3 uCamPos; uniform vec2 uNearFar; uniform vec4 uPark; uniform vec4 uFog; uniform vec3 uFogColor;
uniform vec3 uSsr; // steps, growth, strength
uniform float uTime;
varying vec2 vUv;

float linearZ(float d) {
  float z = d * 2.0 - 1.0;
  return 2.0 * uNearFar.x * uNearFar.y / (uNearFar.y + uNearFar.x - z * (uNearFar.y - uNearFar.x));
}
vec3 worldAt(vec2 uv, float d) {
  vec4 v = uProjInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0);
  return (uCamWorld * vec4(v.xyz / v.w, 1.0)).xyz;
}
vec2 parkUv(vec2 xz) { return (xz - uPark.xy) * uPark.zw; }

vec3 fog(vec3 col, vec3 P) {
  vec3 d = P - uCamPos;
  float L = length(d);
  float b = uFog.y, py = max(P.y, -12.0);
  float dy = py - uCamPos.y;
  float k = abs(dy) > 0.05 ? (exp(-b * uCamPos.y) - exp(-b * py)) / (b * dy) : exp(-b * uCamPos.y);
  float a = 1.0 - exp(-uFog.x * L * k);
  // the air glows where there are lamps: sample the bounce map along the way
  vec3 glow = texture2D(tAmb, parkUv(P.xz)).rgb * 0.5 + texture2D(tAmb, parkUv(uCamPos.xz + d.xz * 0.5)).rgb * 0.5;
  return mix(col, uFogColor + glow * uFog.z, a * uFog.w);
}

vec3 reflection(vec3 P, vec2 uv) {
  vec4 wet = texture2D(tWet, vec2(parkUv(P.xz).x, 1.0 - parkUv(P.xz).y));
  float glossy = max(wet.r, wet.g);
  if (glossy < 0.03 || uSsr.x < 1.0) return vec3(0.0);
  vec3 V = normalize(P - uCamPos);
  // the same puddles the paving shader draws (surfaces.js)
  float na = texture2D(tNoise, P.xz / 37.0).r, nb = texture2D(tNoise, P.xz / 9.0 + 0.37).r;
  float pool = smoothstep(0.52, 0.64, na * 0.65 + nb * 0.35);
  vec2 bump;
  if (wet.g > 0.5) {
    vec2 q = P.xz * 0.11 + vec2(uTime * 0.016, uTime * 0.011);
    bump = (vec2(texture2D(tNoise, q).r, texture2D(tNoise, q.yx + 0.31).r) - 0.5) * 0.16;
  } else {
    bump = (vec2(texture2D(tNoise, P.xz * 0.61).r, texture2D(tNoise, P.zx * 0.61 + 0.5).r) - 0.5) * 0.10 * (1.0 - pool * 0.85);
  }
  vec3 N = normalize(vec3(bump.x, 1.0, bump.y));
  vec3 R = reflect(V, N);
  if (R.y < 0.02) R = normalize(vec3(R.x, 0.02, R.z));
  float cosT = max(dot(-V, N), 0.0);
  float fres = mix(0.045, 1.0, pow(1.0 - cosT, 3.5));
  float strength = fres * mix(wet.r * (0.32 + 0.68 * pool), 0.85, step(0.5, wet.g)) * uSsr.z;
  if (strength < 0.004) return vec3(0.0);

  float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  float t = 0.14 * (1.0 + jitter * 0.6), prev = 0.0;
  vec2 hit = vec2(-1.0);
  bool onScreen = true;
  for (int i = 0; i < 32; i++) {
    if (float(i) >= uSsr.x) break;
    vec4 c = uViewProj * vec4(P + R * t, 1.0);
    if (c.w < 0.05) { onScreen = false; break; }
    vec2 q = c.xy / c.w * 0.5 + 0.5;
    if (q.x < 0.0 || q.x > 1.0 || q.y < 0.0 || q.y > 1.0) { onScreen = false; break; }
    hit = q;
    float sz = linearZ(texture2D(tDepth, q).r);
    float gap = c.w - sz;
    if (gap > 0.0) {
      float step = t - prev;
      if (gap < step * 2.5 + 0.6 + sz * 0.06) {
        // refine between the last two samples
        float lo = prev, hi = t;
        for (int j = 0; j < 4; j++) {
          float mid = 0.5 * (lo + hi);
          vec4 m = uViewProj * vec4(P + R * mid, 1.0);
          vec2 mq = m.xy / m.w * 0.5 + 0.5;
          if (m.w > linearZ(texture2D(tDepth, mq).r)) hi = mid; else lo = mid;
        }
        vec4 m = uViewProj * vec4(P + R * hi, 1.0);
        hit = m.xy / m.w * 0.5 + 0.5;
        break;
      }
    }
    prev = t;
    t = t * uSsr.y + 0.04;
  }
  if (!onScreen && hit.x < 0.0) return vec3(0.0);
  float edge = smoothstep(0.0, 0.07, hit.x) * smoothstep(1.0, 0.93, hit.x) * smoothstep(1.0, 0.9, hit.y);
  if (!onScreen) edge *= 0.5;
  // wet stone smears reflections down the screen; puddles and water keep them sharp
  float s = mix(0.022, 0.004, max(pool, step(0.5, wet.g)));
  vec3 col = texture2D(tColor, hit).rgb * 2.0
    + texture2D(tColor, hit + vec2(0.0, s)).rgb + texture2D(tColor, hit - vec2(0.0, s * 0.7)).rgb
    + texture2D(tColor, hit + vec2(s * 0.35, s * 2.0)).rgb + texture2D(tColor, hit + vec2(-s * 0.35, s * 0.4)).rgb;
  col = min(col / 6.0, vec3(6.0));
  return col * strength * edge;
}

void main() {
  vec3 col = min(texture2D(tColor, vUv).rgb, vec3(48.0));
  if (!(col.r + col.g + col.b < 1e6)) col = vec3(0.0); // NaN or infinity from a degenerate highlight
  float d = texture2D(tDepth, vUv).r;
  if (d < 1.0) {
    vec3 P = worldAt(vUv, d);
    if (P.y > -0.4 && P.y < 0.3) col += reflection(P, vUv);
    col = fog(col, P);
  }
  gl_FragColor = vec4(max(col, vec3(0.0)), 1.0);
}`;

const DOWN = /* glsl */`
uniform sampler2D tMap; uniform vec2 uTexel; uniform float uFirst;
varying vec2 vUv;
vec3 tap(vec2 o) { return min(texture2D(tMap, vUv + o * uTexel).rgb, vec3(48.0)); }
float karis(vec3 c) { return 1.0 / (1.0 + max(c.r, max(c.g, c.b))); }
void main() {
  vec3 a = tap(vec2(-2, 2)), b = tap(vec2(0, 2)), c = tap(vec2(2, 2));
  vec3 d = tap(vec2(-2, 0)), e = tap(vec2(0, 0)), f = tap(vec2(2, 0));
  vec3 g = tap(vec2(-2, -2)), h = tap(vec2(0, -2)), i = tap(vec2(2, -2));
  vec3 j = tap(vec2(-1, 1)), k = tap(vec2(1, 1)), l = tap(vec2(-1, -1)), m = tap(vec2(1, -1));
  vec3 col;
  if (uFirst > 0.5) {
    // weight each box by its brightness so one hot pixel does not flicker
    vec3 g0 = (j + k + l + m) * 0.25, g1 = (a + b + d + e) * 0.25, g2 = (b + c + e + f) * 0.25;
    vec3 g3 = (d + e + g + h) * 0.25, g4 = (e + f + h + i) * 0.25;
    float w0 = karis(g0) * 0.5, w1 = karis(g1) * 0.125, w2 = karis(g2) * 0.125, w3 = karis(g3) * 0.125, w4 = karis(g4) * 0.125;
    col = (g0 * w0 + g1 * w1 + g2 * w2 + g3 * w3 + g4 * w4) / (w0 + w1 + w2 + w3 + w4);
    // soft knee: dim surfaces add almost nothing, lamps and neon everything
    float br = max(col.r, max(col.g, col.b));
    col *= smoothstep(0.25, 1.6, br);
  } else {
    col = e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125;
  }
  gl_FragColor = vec4(col, 1.0);
}`;

const UP = /* glsl */`
uniform sampler2D tMap; uniform sampler2D tBase; uniform vec2 uTexel; uniform float uScatter;
varying vec2 vUv;
void main() {
  vec2 t = uTexel;
  vec3 s = texture2D(tMap, vUv).rgb * 4.0
    + (texture2D(tMap, vUv + vec2(t.x, 0.0)).rgb + texture2D(tMap, vUv - vec2(t.x, 0.0)).rgb
     + texture2D(tMap, vUv + vec2(0.0, t.y)).rgb + texture2D(tMap, vUv - vec2(0.0, t.y)).rgb) * 2.0
    + texture2D(tMap, vUv + t).rgb + texture2D(tMap, vUv - t).rgb
    + texture2D(tMap, vUv + vec2(t.x, -t.y)).rgb + texture2D(tMap, vUv + vec2(-t.x, t.y)).rgb;
  gl_FragColor = vec4(mix(texture2D(tBase, vUv).rgb, s / 16.0, uScatter), 1.0);
}`;

const FINAL = /* glsl */`
uniform sampler2D tColor; uniform sampler2D tBloom; uniform vec3 uLook; // exposure, bloom, vignette
varying vec2 vUv;
// ACES fit by Stephen Hill (as in three.js ACESFilmicToneMapping)
vec3 rrtOdt(vec3 v) { vec3 a = v * (v + 0.0245786) - 0.000090537; vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081; return a / b; }
vec3 aces(vec3 c) {
  const mat3 inM = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777);
  const mat3 outM = mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602);
  return clamp(outM * rrtOdt(inM * (c / 0.6)), 0.0, 1.0);
}
void main() {
  vec3 c = texture2D(tColor, vUv).rgb + texture2D(tBloom, vUv).rgb * uLook.y;
  vec2 q = vUv - 0.5;
  c *= 1.0 - dot(q, q) * uLook.z;
  c = aces(c * uLook.x);
  c = mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = mix(vec3(l), c, 1.14);                                           // richer
  c = mix(c, c * c * (3.0 - 2.0 * c), 0.16);                           // gentle contrast
  c += vec3(0.014, 0.003, 0.032) * (1.0 - smoothstep(0.0, 0.45, l));   // violet shadows
  c *= mix(vec3(1.0), vec3(1.04, 0.995, 0.95), smoothstep(0.4, 1.0, l)); // warm lights
  c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
  gl_FragColor = vec4(c, 1.0);
}`;

let ctxRef = null;
let level = DEFAULT;
let button = null;
let sceneRT = null, resolveRT = null, wetRT = null;
let downs = [], ups = [];
let scale = 1;              // dynamic resolution, 0.6..1 of the preset
let width = 1, height = 1;
const quadCam = new THREE.Camera();
const tri = new THREE.BufferGeometry();
tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
const pass = (fragmentShader, uniforms) => {
  const m = new THREE.Mesh(tri, new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader, uniforms, depthTest: false, depthWrite: false }));
  m.frustumCulled = false;
  return m;
};
const black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
black.needsUpdate = true;

const resolve = pass(RESOLVE, {
  tColor: { value: null }, tDepth: { value: null }, tWet: { value: black }, tAmb: { value: black }, tNoise: { value: black },
  uProjInv: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() }, uViewProj: { value: new THREE.Matrix4() },
  uCamPos: { value: new THREE.Vector3() }, uNearFar: { value: new THREE.Vector2(0.1, 1400) },
  uPark: { value: new THREE.Vector4(PARK.x0, PARK.z0, 1 / PARK.w, 1 / PARK.h) },
  // density at the ground, height falloff, glow from lights, overall amount
  uFog: { value: new THREE.Vector4(0.0034, 0.05, 0.3, 1) },
  uFogColor: { value: new THREE.Color(0.075, 0.035, 0.16) },
  uSsr: { value: new THREE.Vector3(16, 1.4, 1) }, uTime: { value: 0 },
});
const down = pass(DOWN, { tMap: { value: null }, uTexel: { value: new THREE.Vector2() }, uFirst: { value: 0 } });
const up = pass(UP, { tMap: { value: null }, tBase: { value: null }, uTexel: { value: new THREE.Vector2() }, uScatter: { value: 0.62 } });
const final = pass(FINAL, { tColor: { value: null }, tBloom: { value: null }, uLook: { value: new THREE.Vector3(1.0, 0.36, 0.55) } });

function target(w, h, extra = {}) {
  return new THREE.WebGLRenderTarget(Math.max(1, w), Math.max(1, h), {
    type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, ...extra,
  });
}

function build() {
  const { renderer } = ctxRef;
  const q = QUALITY[level];
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, q.ratio));
  renderer.setSize(window.innerWidth, window.innerHeight);
  const size = renderer.getDrawingBufferSize(new THREE.Vector2());
  width = Math.max(2, Math.round(size.x * scale));
  height = Math.max(2, Math.round(size.y * scale));
  for (const t of [sceneRT, resolveRT, ...downs, ...ups]) { t?.depthTexture?.dispose(); t?.dispose(); }
  const depth = new THREE.DepthTexture(width, height);
  depth.minFilter = depth.magFilter = THREE.NearestFilter;
  sceneRT = target(width, height, { samples: q.samples, depthBuffer: true, depthTexture: depth });
  resolveRT = target(width, height);
  downs = [];
  ups = [];
  let w = width, h = height;
  for (let i = 0; i < q.bloom; i++) {
    w = Math.max(2, w >> 1);
    h = Math.max(2, h >> 1);
    downs.push(target(w, h));
    if (i < q.bloom - 1) ups.push(target(w, h));
  }
  resolve.material.uniforms.uSsr.value.set(q.ssr, q.grow, 1);
  ctxRef.lights?.setQuality({ perPixel: q.lights, shadowSize: q.shadow });
}

// ------------------------------------------------------------------ wet mask
const wetMats = new Map();
const WET = [
  [/^cobble/, 1, 0], [/^plaza_stone/, 0.85, 0], [/^marble_dark/, 0.9, 0], [/^marble/, 0.5, 0],
  [/water$/, 0, 1], [/^lt:(cobble|paving|flag|street|quay)/, 0.9, 0],
];
function wetClass(material) {
  const m = Array.isArray(material) ? material[0] : material;
  const name = String(m?.name || '').replace(/[._]\d{3}$/, '');
  if (/waterfall/.test(name)) return null;
  for (const [re, r, g] of WET) if (re.test(name)) return [r, g];
  return null;
}
const SOFT = /tree|wisteria|festoon|banner|lamp|planter|signpost|clock|pergola|balustrade|marquee|lantern/;
function masksGround(o) {
  if (o.name.startsWith('lt_')) return !SOFT.test(o.name);
  if (o.name.startsWith('prop_')) return false;
  for (let p = o.parent; p; p = p.parent) if (p.name.startsWith('zone_')) return true;
  return false;
}
function flat(r, g) {
  const key = `${r}|${g}`;
  if (!wetMats.has(key)) wetMats.set(key, new THREE.MeshBasicMaterial({ color: new THREE.Color(r, g, 0), side: THREE.DoubleSide, toneMapped: false }));
  return wetMats.get(key);
}
function bakeWet() {
  const { renderer, scene } = ctxRef;
  if (!wetRT) {
    wetRT = new THREE.WebGLRenderTarget(WET_SIZE, WET_SIZE, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true });
    wetRT.texture.colorSpace = THREE.NoColorSpace;
  }
  // looking straight down from above the roofs: the topmost surface decides (the park has hills, bridges and
  // a sunken lagoon). Roofs and building bodies mask the ground under them; trees and street furniture do not.
  ctxRef.world?.vis?.showAll();
  const cam = new THREE.OrthographicCamera(-PARK.w / 2, PARK.w / 2, PARK.h / 2, -PARK.h / 2, 0, 110);
  cam.position.set(PARK.x0 + PARK.w / 2, 90, PARK.z0 + PARK.h / 2);
  cam.up.set(0, 0, -1);
  cam.lookAt(cam.position.x, 0, cam.position.z);
  cam.updateMatrixWorld(true);
  const undo = [];
  scene.traverse((o) => {
    if (!(o.isMesh || o.isPoints || o.isLine || o.isSprite)) return;
    const cls = o.isMesh ? wetClass(o.material) : null;
    const keep = o.isMesh && o.visible && (cls || (o.castShadow && masksGround(o)));
    undo.push([o, o.material, o.visible]);
    if (!keep) { o.visible = false; return; }
    o.material = cls ? flat(cls[0], cls[1]) : flat(0, 0);
  });
  const env = scene.environment, auto = renderer.shadowMap.needsUpdate;
  const clear = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
  renderer.shadowMap.needsUpdate = false; // not with half the park hidden
  renderer.setRenderTarget(wetRT);
  renderer.setClearColor(0x000000, 1);
  renderer.clear();
  renderer.render(scene, cam);
  renderer.setRenderTarget(null);
  renderer.setClearColor(clear, alpha);
  scene.environment = env;
  renderer.shadowMap.needsUpdate = auto;
  for (const [o, material, visible] of undo) { o.material = material; o.visible = visible; }
  resolve.material.uniforms.tWet.value = wetRT.texture;
}

// ------------------------------------------------------------------ frame
const gpu = { ext: null, query: null, pending: [], ms: 0 };
function render() {
  const { renderer, scene, camera, lights, surfaces } = ctxRef;
  const gl = renderer.getContext();
  let q = null;
  if (gpu.ext && gpu.pending.length < 3) {
    q = gl.createQuery();
    gl.beginQuery(gpu.ext.TIME_ELAPSED_EXT, q);
  }
  try { draw(renderer, scene, camera, lights, surfaces); } finally {
    if (q) {
      gl.endQuery(gpu.ext.TIME_ELAPSED_EXT);
      gpu.pending.push(q);
    }
  }
}

function draw(renderer, scene, camera, lights, surfaces) {
  renderer.setRenderTarget(sceneRT);
  renderer.render(scene, camera);

  const u = resolve.material.uniforms;
  u.tColor.value = sceneRT.texture;
  u.tDepth.value = sceneRT.depthTexture;
  u.tAmb.value = lights?.uniforms.uNkAmb.value || black;
  u.tNoise.value = surfaces?.uniforms.uPuddle.value || black;
  u.uProjInv.value.copy(camera.projectionMatrixInverse);
  u.uCamWorld.value.copy(camera.matrixWorld);
  u.uViewProj.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  u.uCamPos.value.setFromMatrixPosition(camera.matrixWorld);
  u.uNearFar.value.set(camera.near, camera.far);
  u.uTime.value = surfaces?.uniforms.uTime.value || 0;
  renderer.setRenderTarget(resolveRT);
  renderer.render(resolve, quadCam);

  let src = resolveRT;
  for (let i = 0; i < downs.length; i++) {
    down.material.uniforms.tMap.value = src.texture;
    down.material.uniforms.uTexel.value.set(1 / src.width, 1 / src.height);
    down.material.uniforms.uFirst.value = i === 0 ? 1 : 0;
    renderer.setRenderTarget(downs[i]);
    renderer.render(down, quadCam);
    src = downs[i];
  }
  for (let i = ups.length - 1; i >= 0; i--) {
    up.material.uniforms.tMap.value = src.texture;
    up.material.uniforms.tBase.value = downs[i].texture;
    up.material.uniforms.uTexel.value.set(1 / src.width, 1 / src.height);
    renderer.setRenderTarget(ups[i]);
    renderer.render(up, quadCam);
    src = ups[i];
  }
  final.material.uniforms.tColor.value = resolveRT.texture;
  final.material.uniforms.tBloom.value = src.texture;
  renderer.setRenderTarget(null);
  renderer.render(final, quadCam);
}

function pollGpu() {
  if (!gpu.ext || !gpu.pending.length) return;
  const gl = ctxRef.renderer.getContext();
  const q = gpu.pending[0];
  if (!gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) return;
  gpu.pending.shift();
  const disjoint = gl.getParameter(gpu.ext.GPU_DISJOINT_EXT);
  if (!disjoint) {
    const ms = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6;
    gpu.ms = gpu.ms ? gpu.ms * 0.9 + ms * 0.1 : ms;
  }
  gl.deleteQuery(q);
}

// Resolution follows the load. With a GPU timer it can go back up; a step down that does not help (the
// scene is limited by geometry, not pixels) is undone.
const adaptState = { last: 0, warm: 6, frames: 0, spent: 0, over: 0, under: 0, before: 0, hold: 0 };
let adaptive = true;
function adapt() {
  pollGpu();
  if (!adaptive) return;
  const a = adaptState;
  const now = performance.now();
  const ms = now - a.last;
  a.last = now;
  if (!ctxRef?.started || document.hidden || ms > 250) return;
  if (a.warm > 0) { a.warm -= ms / 1000; return; }
  a.frames++;
  a.spent += ms;
  if (a.spent < 1000) return;
  const frame = a.spent / a.frames;
  a.frames = 0;
  a.spent = 0;
  if (a.hold > 0) { a.hold--; return; }
  const load = gpu.ms || frame;
  if (a.before) {
    // did the last step down buy anything?
    if (load > a.before * 0.93) { scale = Math.min(1, scale + 0.15); a.hold = 30; a.before = 0; a.warm = 2; build(); return; }
    a.before = 0;
  }
  const slow = gpu.ms ? gpu.ms > 14.5 : frame > 19.5;
  const fast = gpu.ms ? gpu.ms < 8.5 && frame < 17.5 : false;
  a.over = slow ? a.over + 1 : 0;
  a.under = fast ? a.under + 1 : 0;
  if (a.over >= 3 && scale > 0.61) {
    a.before = load;
    scale = Math.max(0.6, scale - 0.15);
    a.over = 0; a.warm = 2;
    build();
  } else if (a.under >= 5 && scale < 1) {
    scale = Math.min(1, scale + 0.15);
    a.under = 0; a.warm = 2;
    build();
  }
}

function setQuality(next) {
  if (!QUALITY[next]) return;
  level = next;
  scale = 1;
  Object.assign(adaptState, { warm: 3, over: 0, under: 0, before: 0, hold: 0 });
  ctxRef.state.set('quality2', level);
  if (button) button.textContent = `✦ Quality: ${QUALITY[level].label} (G)`;
  build();
}

export default {
  id: 'post',
  async init(ctx) {
    ctxRef = ctx;
    const saved = ctx.state.get('quality2', DEFAULT);
    level = QUALITY[saved] ? saved : DEFAULT;
    const gl = ctx.renderer.getContext();
    gpu.ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
    build();
    ctx.engine.render = render;
    ctx.engine.onResize(() => build());
    ctx.post = {
      setQuality,
      get quality() { return level; },
      get gpuMs() { return gpu.ms; },
      get scale() { return scale; },
      get size() { return [width, height]; },
      uniforms: { resolve: resolve.material.uniforms, final: final.material.uniforms, up: up.material.uniforms },
      bakeWet,
      presets: QUALITY,
      set adaptive(v) { adaptive = !!v; },
    };
    ctx.lights?.onStatic(bakeWet);

    button = document.createElement('button');
    button.className = 'nk-btn';
    button.textContent = `✦ Quality: ${QUALITY[level].label} (G)`;
    const cycle = () => setQuality({ high: 'medium', medium: 'low', low: 'high' }[level]);
    button.addEventListener('click', () => { cycle(); button.blur(); });
    ctx.ui.tools.append(button);
    window.addEventListener('keydown', (e) => {
      if (e.code === 'KeyG' && !e.repeat && !e.metaKey && !e.ctrlKey && ctx.started && !ctx.ui.isModalOpen()) {
        cycle();
        ctx.ui.toast(`Quality: ${QUALITY[level].label}`);
      }
    });
  },
  update() { adapt(); },
};
