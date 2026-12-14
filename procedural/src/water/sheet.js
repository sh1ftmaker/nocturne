// Still and slow water: one flat mesh per WATER mark, drawn opaque-with-a-soft-edge over a picture of its own
// bed taken once from straight above (colour, depth of the water column, where the shore and the solid things
// standing in the water are). No per-frame pass: depth colour, refraction, shoreline foam and caustics all
// come from that picture; reflections are the sky, the moon and the nearest lanterns mirrored analytically
// (slope-space lobes, which is what stretches them into streaks), and post.js adds screen-space reflections
// of whatever is on screen.
import * as THREE from 'three';
import { MOON_DIR } from '../core/lighting.js';
import { shared, WAVES, SKY, blackTexture } from './shared.js';

export const MAX_LIGHTS = 16;
const ABOVE = 0.3;     // the bed camera hangs this far over the surface: what crosses the waterline is "shore"
const DEEP = 14;       // and sees this far down

const VERT = /* glsl */`
varying vec3 vW;
void main() {
  vec4 w = modelMatrix * vec4(position, 1.0);
  vW = w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
}`;

const FRAG = /* glsl */`
precision highp float;
varying vec3 vW;
uniform vec4 uBox;            // x0, z0, 1 / w, 1 / h of the bed picture
uniform sampler2D tBed;       // rgb the bed as lit at night, a depth of the water over it (<= 0: shore)
uniform sampler2D tShore;     // r nearness of a shore or of something standing in the water
uniform vec4 uP;              // wave height, slope spread, glow, has a bed picture
uniform vec4 uQ;              // enclosure, mirror strength, foam amount, default depth
uniform vec3 uShallow; uniform vec3 uMid; uniform vec3 uDeep; uniform vec3 uFoam; uniform vec3 uAccent;
uniform vec4 uLPos[ ${MAX_LIGHTS} ]; uniform vec3 uLCol[ ${MAX_LIGHTS} ]; uniform int uLCount;
uniform vec3 uMoon; uniform vec4 uD; // metres of extra apparent depth in open water
${WAVES}
${SKY}
vec2 bedUv(vec2 p) { vec2 q = (p - uBox.xy) * uBox.zw; return vec2(q.x, 1.0 - q.y); }
void main() {
  vec3 toP = vW - cameraPosition;
  float dist = length(toP);
  vec3 V = toP / dist;
  #if NK_WQ > 0
    vec4 rip = nkRipple(vW.xz);
  #else
    vec4 rip = vec4(0.0);
  #endif
  vec2 slope = nkWaveSlope(vW.xz, uP.x * 0.55, dist) + rip.rg;
  vec3 N = normalize(vec3(-slope.x, 1.0, -slope.y));
  float t = uWTime;

  // ---- the column under this pixel
  vec2 uv0 = bedUv(vW.xz);
  vec4 bed = vec4(0.0, 0.0, 0.0, uQ.w);
  float d0 = uQ.w, shore = 0.0, open = 0.0;
  vec2 bedAt = vW.xz;
  if (uP.w > 0.5) {
    bed = texture2D(tBed, uv0);
    d0 = bed.a;
    #if NK_WQ > 0
      // Beside a hull or a rock the picture steps from the water's depth to "solid" in one texel: take the
      // depth of the water next to it, so the colour does not staircase along the hull (the smooth shore
      // decides where the water stops).
      vec2 bt = 1.3 / vec2(textureSize(tBed, 0));
      vec4 b1 = texture2D(tBed, uv0 + vec2(bt.x, bt.y)), b2 = texture2D(tBed, uv0 + vec2(-bt.x, bt.y));
      vec4 b3 = texture2D(tBed, uv0 + vec2(bt.x, -bt.y)), b4 = texture2D(tBed, uv0 - vec2(bt.x, bt.y));
      if (b1.a > bed.a) bed = b1;
      if (b2.a > bed.a) bed = b2;
      if (b3.a > bed.a) bed = b3;
      if (b4.a > bed.a) bed = b4;
    #endif
    vec2 sh = texture2D(tShore, uv0).rg;
    shore = sh.r;
    // open water reads deeper than its edges even over a flat bed
    open = smoothstep(0.42, 0.0, sh.g);
    #if NK_WQ > 0
      // where the bent line of sight meets the bed
      vec3 Rf = refract(V, N, 0.75);
      vec2 off = Rf.xz / max(-Rf.y, 0.35) * clamp(d0, 0.0, 5.0);
      vec4 bedFar = texture2D(tBed, bedUv(vW.xz + off));
      if (bedFar.a > 0.0) { bed = bedFar; bedAt = vW.xz + off; }
    #endif
  }
  float d = max(bed.a, 0.0);
  d += open * uD.x * smoothstep(0.0, 0.6, d);
  float path = d / max(-V.y * 0.75 + 0.25, 0.3);

  // ---- light from within: pale in the shallows, the land's colour in the middle, dark in the deep
  float k1 = 1.0 - exp(-d * 1.6), k2 = (1.0 - exp(-d * 0.42)) * 0.92;
  vec3 body = mix(mix(uShallow, uMid, k1), uDeep, k2);
  float drift = texture2D(tWNoise, vW.xz * 0.013 + vec2(t * 0.004, -t * 0.003)).a;
  // brightest half a metre to a metre down, thin at the very edge, dim in the deep
  float lum = uP.z * (0.3 + 0.24 * drift) * (0.5 + 0.5 * exp(-d * 0.33));
  // clear at the edges: a hand's depth of water has no colour of its own yet, the bed and the rock feet show
  float thick = 1.0 - exp(-d * 1.1);
  vec3 under = body * lum * thick + uShallow * uP.z * 0.16 * exp(-d * 0.8) * smoothstep(0.0, 0.25, d);
  // the bed seen through it (a bed that was modelled glowing must not blow the water out), and the web of
  // light on it
  vec3 bedCol = bed.rgb / max(1.0, dot(bed.rgb, vec3(0.3, 0.5, 0.2)) / 0.16);
  vec3 seen = (bedCol * 2.4 + vec3(0.012, 0.014, 0.02)) * exp(-path * vec3(0.8, 0.24, 0.28));
  #if NK_WQ > 0
    vec2 cq = bedAt + slope * 2.0;
    float c1 = texture2D(tWNoise, cq * 0.19 + vec2(t * 0.017, t * 0.011)).b;
    float c2 = texture2D(tWNoise, cq.yx * 0.153 + vec2(-t * 0.013, t * 0.019) + 0.37).b;
    float caustic = min(c1, c2) * 2.2 + c1 * c2 * 1.2;
    seen += uShallow * uP.z * caustic * (0.012 + 0.5 * exp(-d * 0.9)) * step(0.02, d) / (1.0 + dist * 0.012);
  #endif
  under += seen;

  // ---- what it mirrors
  float nv = max(dot(-V, N), 0.0);
  // a land may hold the mirror back, so that its water keeps its own colour at a grazing view (uD.y)
  float F = min(0.02 + 0.98 * pow(1.0 - nv, 5.0), uD.y);
  vec3 R = reflect(V, N);
  R.y = abs(R.y);
  vec3 sky = nkSky(R) * (1.0 - uQ.x * smoothstep(0.5, 0.04, R.y));
  float inv2s2 = 0.5 / (uP.y * uP.y);
  vec3 spec = vec3(0.0);
  // each lantern: a lobe in slope space round the half vector (a streak towards the viewer on screen)
  for (int i = 0; i < ${MAX_LIGHTS}; i++) {
    if (i >= uLCount) break;
    vec3 Ld = uLPos[i].xyz - vW;
    float dl = length(Ld);
    vec3 H = Ld / dl - V;
    if (H.y < 0.02) continue;
    vec2 ds = H.xz / H.y + slope * 1.25;
    spec += uLCol[i] * exp(-dot(ds, ds) * inv2s2) / (1.0 + dl * dl * 0.0004);
  }
  vec3 Hm = uMoon - V;
  vec2 dm = Hm.xz / max(Hm.y, 0.02) + slope;
  float moon = exp(-dot(dm, dm) * inv2s2 * 1.6);
  // lamps stay visible from straight above, as they do in the concept paintings
  vec3 col = under * (1.0 - F) + sky * F + spec / (1.0 + 0.35 * max(spec.r, spec.g)) * uQ.y * max(F * 2.2, 0.14) * 6.0 + vec3(1.7, 1.55, 1.9) * moon * max(F, 0.06) * 2.5;

  // ---- foam: a line that laps at the shore, and whatever was stamped (falls, jets, wakes)
  float bub = texture2D(tWNoise, vW.xz * 0.23 + vec2(t * 0.012, t * 0.008) + slope * 0.6).a;
  float bub2 = texture2D(tWNoise, vW.zx * 0.61 - vec2(t * 0.02, -t * 0.015)).a;
  float lap = 0.5 + 0.5 * sin(shore * 9.0 - t * 0.9 + bub * 5.0);
  // the edge of the foam wanders on a smooth field (the cell noise alone cuts it into shards) and only its
  // inside is broken into bubbles
  float soft = texture2D(tWNoise, vW.xz * 0.19 + vec2(t * 0.011, -t * 0.008)).r + texture2D(tWNoise, vW.zx * 0.47 + vec2(-t * 0.017, t * 0.012)).g - 1.0;
  float band = smoothstep(0.5, 0.93, shore + soft * 0.7 + (bub - 0.5) * 0.12);
  float foam = band * (0.4 + 0.6 * smoothstep(0.2, 0.75, bub * 0.5 + bub2 * 0.5 + band * 0.35))
    + smoothstep(0.25, 0.5, shore) * smoothstep(0.8, 0.97, lap) * smoothstep(0.3, 0.7, soft + 0.5) * 0.4;
  foam = foam * uQ.z + smoothstep(0.1, 0.75, rip.b * (0.35 + bub * 1.1)) + smoothstep(0.03, 0.45, rip.a) * (0.7 + 0.3 * bub2);
  foam = clamp(foam, 0.0, 1.0);
  vec3 foamCol = uFoam * (0.3 + 0.25 * bub2) + uAccent * uP.z * 0.3 + spec * 0.4;
  col = mix(col, foamCol, foam * 0.9);

  float a = uP.w > 0.5 ? smoothstep(-0.03, 0.04, max(d0, bed.a)) * smoothstep(0.7, 0.58, shore) : 1.0;
  gl_FragColor = vec4(min(col, vec3(48.0)), a);
}`;

// ---------------------------------------------------------------- the bed picture
const PACK = /* glsl */`
uniform sampler2D tColor; uniform sampler2D tDepth; uniform sampler2D tSolid; uniform vec2 uTexel; uniform vec3 uRange; // above, deep, default
varying vec2 vUv;
float depthAt(vec2 uv) {
  if (texture2D(tSolid, uv).r > 0.5) return -uRange.x;
  float z = texture2D(tDepth, uv).r;
  return z >= 0.9999 ? 1e3 : z * (uRange.x + uRange.y) - uRange.x;
}
void main() {
  float d = depthAt(vUv);
  vec3 col = texture2D(tColor, vUv).rgb;
  if (d > 900.0) {
    // nothing under the water here. Next to something real it is ground overhanging the water (shore); a
    // sheet with no bed at all gets the default depth everywhere.
    float near = 1e3;
    for (int j = -3; j <= 3; j++) for (int i = -3; i <= 3; i++) near = min(near, depthAt(vUv + vec2(float(i), float(j)) * uTexel));
    d = near < 900.0 ? -0.05 : uRange.z;
    col = vec3(0.0);
  }
  if (!(col.r + col.g + col.b < 1e4)) col = vec3(0.0);
  gl_FragColor = vec4(min(col, vec3(4.0)), d);
}`;
const BLUR = /* glsl */`
uniform sampler2D tMap; uniform vec2 uStep; uniform float uFirst;
varying vec2 vUv;
// r: the shore within about a metre; g: within about seven (how far out in open water this is)
vec2 tap(vec2 o, float wide) { vec4 s = texture2D(tMap, vUv + o * mix(1.0, 6.0, wide)); return uFirst > 0.5 ? vec2(step(s.a, 0.02)) : s.rg; }
float gauss(float wide) {
  vec2 m = vec2(1.0 - wide, wide);
  return dot(m, tap(vec2(0.0), wide)) * 0.2270 + dot(m, tap(uStep, wide) + tap(-uStep, wide)) * 0.1945
    + dot(m, tap(uStep * 2.0, wide) + tap(-uStep * 2.0, wide)) * 0.1216
    + dot(m, tap(uStep * 3.0, wide) + tap(-uStep * 3.0, wide)) * 0.0541 + dot(m, tap(uStep * 4.0, wide) + tap(-uStep * 4.0, wide)) * 0.0162;
}
void main() { gl_FragColor = vec4(gauss(0.0), gauss(1.0), 0.0, 1.0); }`;
const QUAD_VERT = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const tri = new THREE.BufferGeometry();
tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
const quadCam = new THREE.Camera();
export function fullscreen(fragmentShader, uniforms, extra = {}) {
  const m = new THREE.Mesh(tri, new THREE.ShaderMaterial({ vertexShader: QUAD_VERT, fragmentShader, uniforms, depthTest: false, depthWrite: false, ...extra }));
  m.frustumCulled = false;
  return m;
}
export function drawQuad(renderer, quad, target) {
  renderer.setRenderTarget(target);
  renderer.render(quad, quadCam);
}
const pack = fullscreen(PACK, {
  tColor: { value: null }, tDepth: { value: null }, tSolid: { value: null }, uTexel: { value: new THREE.Vector2() },
  uRange: { value: new THREE.Vector3(ABOVE, DEEP, 2) },
});
const blur = fullscreen(BLUR, { tMap: { value: null }, uStep: { value: new THREE.Vector2() }, uFirst: { value: 0 } });
// +1 for every back face, -1 for every front face under the camera: more than zero means the camera hangs
// inside something solid (a quay wall, a pile, a hull, a rock that breaks the surface)
const parity = new THREE.ShaderMaterial({
  vertexShader: `
    void main() {
      vec4 p = vec4(position, 1.0);
      #ifdef USE_INSTANCING
        p = instanceMatrix * p;
      #endif
      gl_Position = projectionMatrix * modelViewMatrix * p;
    }`,
  fragmentShader: 'void main() { gl_FragColor = vec4(gl_FrontFacing ? -1.0 : 1.0, 0.0, 0.0, 1.0); }',
  side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true,
  blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation,
});

const STATIC_ROOT = /^(zone_|buildings$|props$)/;
const WET_NAME = /water|foam/;
/** Hide everything that is not fixed scenery (and all water) while fn draws; then put it back. */
export function withBedScene(ctx, fn) {
  const { scene, renderer } = ctx;
  ctx.world?.vis?.showAll();
  const undo = [];
  const hide = (o) => { if (o.visible) { undo.push(o); o.visible = false; } };
  for (const c of scene.children) {
    if (c.isLight || c.type === 'Object3D' && !c.children.length) continue;
    if (!STATIC_ROOT.test(c.name)) { hide(c); continue; }
    c.traverse((o) => {
      if (o.name.startsWith('DYN__') || o.isPoints || o.isLine || o.isSprite) hide(o);
      else if (o.isMesh) {
        const m = Array.isArray(o.material) ? o.material[0] : o.material;
        if (WET_NAME.test(m?.name || '') || WET_NAME.test(o.name) || o.userData.nkWater) hide(o);
      }
    });
  }
  const auto = renderer.shadowMap.needsUpdate, target = renderer.getRenderTarget();
  const clear = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
  renderer.shadowMap.needsUpdate = false;
  try { fn(); } finally {
    scene.overrideMaterial = null;
    renderer.setRenderTarget(target);
    renderer.setClearColor(clear, alpha);
    renderer.shadowMap.needsUpdate = auto;
    for (const o of undo) o.visible = true;
  }
}

function halfTarget(w, h, extra = {}) {
  const t = new THREE.WebGLRenderTarget(w, h, {
    type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, ...extra,
  });
  t.texture.colorSpace = THREE.NoColorSpace;
  return t;
}

// ---------------------------------------------------------------- a sheet
function flatGeometry(poly, y) {
  const contour = poly.map(([x, z]) => new THREE.Vector2(x, z));
  if (THREE.ShapeUtils.isClockWise(contour)) contour.reverse();
  const faces = THREE.ShapeUtils.triangulateShape(contour, []);
  const pos = new Float32Array(contour.length * 3);
  contour.forEach((p, i) => { pos[i * 3] = p.x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = p.y; });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  // counter-clockwise in (x, z) faces down in three space: turn the triangles over
  g.setIndex(faces.flatMap(([a, b, c]) => [a, c, b]));
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

let serial = 0;
/**
 * poly [[x, z]...], y = the surface. opts: zone, style (from shared.styleOf), depth (metres, used where the
 * land has no bed under the water), foam (0..1), bake (false: a bowl too small to be worth a picture).
 */
export function createSheet(ctx, { poly, y, zone, style, depth = 1.6, foam = 1, bake = true, deepen = 3, name }) {
  const xs = poly.map((p) => p[0]), zs = poly.map((p) => p[1]);
  const pad = 0.6;
  const box = { x0: Math.min(...xs) - pad, x1: Math.max(...xs) + pad, z0: Math.min(...zs) - pad, z1: Math.max(...zs) + pad };
  const w = box.x1 - box.x0, h = box.z1 - box.z0;
  const uniforms = {
    ...shared,
    uBox: { value: new THREE.Vector4(box.x0, box.z0, 1 / w, 1 / h) },
    tBed: { value: blackTexture }, tShore: { value: blackTexture },
    uP: { value: new THREE.Vector4(style.wave, style.sigma, style.glow, 0) },
    uQ: { value: new THREE.Vector4(style.enclosure, style.mirror, foam, depth) },
    uShallow: { value: style.shallow }, uMid: { value: style.mid }, uDeep: { value: style.deep },
    uFoam: { value: style.foam }, uAccent: { value: style.accent },
    uLPos: { value: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector4()) },
    uLCol: { value: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector3()) },
    uLCount: { value: 0 }, uMoon: { value: MOON_DIR }, uD: { value: new THREE.Vector4(deepen, style.fresnel ?? 1, 0, 0) },
  };
  const material = new THREE.ShaderMaterial({
    name: 'nk_water', vertexShader: VERT, fragmentShader: FRAG, uniforms, defines: { NK_WQ: 1 },
    transparent: true, depthWrite: true,
    // quays, boardwalks and steps are often modelled at the very level of the water: the solid wins such a tie
    polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 4,
  });
  const mesh = new THREE.Mesh(flatGeometry(poly, y), material);
  mesh.name = name || `water_sheet_${serial++}`;
  mesh.renderOrder = -2; // before every other see-through thing: it writes depth
  mesh.matrixAutoUpdate = false;
  mesh.userData.nkWater = true;
  mesh.userData.nkWaterY = y;
  mesh.userData.nkCast = false;

  let bedRT = null, shoreRT = null, tier = null;
  const sheet = {
    mesh, material, uniforms, poly, y, zone, style, box, depth, bakes: bake,
    centre: new THREE.Vector3((box.x0 + box.x1) / 2, y, (box.z0 + box.z1) / 2),
    radius: Math.hypot(w, h) / 2,
    get bed() { return bedRT; },
    setTier(next) {
      const resize = tier && tier.bed !== next.bed;
      tier = next;
      material.defines.NK_WQ = next.q;
      material.needsUpdate = true;
      uniforms.uLCount.value = Math.min(uniforms.uLCount.value, next.lights);
      if (resize && bedRT) sheet.bake();
    },
    /** The nearest, brightest lamps above this water: [{ x, y, z, color, power }] from core/lighting.js. */
    setLights(all, unit) {
      const scored = [];
      for (const l of all) {
        if (l.power <= 0 || l.y < y + 0.2 || l.nkWater) continue;
        const dx = Math.max(box.x0 - l.x, 0, l.x - box.x1), dz = Math.max(box.z0 - l.z, 0, l.z - box.z1);
        const d2 = dx * dx + dz * dz;
        if (d2 > 45 * 45) continue;
        const lum = (l.color.r * 0.2126 + l.color.g * 0.7152 + l.color.b * 0.0722) * l.power / unit;
        scored.push([lum / (1 + d2 * 0.02 + (l.y - y) * 0.15), l]);
      }
      scored.sort((a, b) => b[0] - a[0]);
      const n = Math.min(tier?.lights ?? MAX_LIGHTS, scored.length);
      for (let i = 0; i < n; i++) {
        const l = scored[i][1], k = Math.min(2.5, l.power / unit);
        uniforms.uLPos.value[i].set(l.x, l.y, l.z, l.radius);
        // a lamp's mirror image is as bright as the lamp looks, whatever its reach: even out the colour
        const m = Math.max(l.color.r, l.color.g, l.color.b, 1e-3);
        uniforms.uLCol.value[i].set(l.color.r / m, l.color.g / m, l.color.b / m).multiplyScalar(0.45 + 0.55 * k);
      }
      uniforms.uLCount.value = n;
    },
    /** Take the picture of the bed (the fixed scenery must be loaded). */
    bake() {
      if (!bake) return;
      const { renderer, scene } = ctx;
      const limit = tier?.bed ?? 512;
      const texel = Math.max(0.045, Math.max(w, h) / limit);
      const tw = Math.max(8, Math.round(w / texel)), th = Math.max(8, Math.round(h / texel));
      const depthTex = new THREE.DepthTexture(tw, th);
      depthTex.minFilter = depthTex.magFilter = THREE.NearestFilter;
      const colorRT = halfTarget(tw, th, { depthBuffer: true, depthTexture: depthTex, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
      const solidRT = halfTarget(tw, th, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
      const cam = new THREE.OrthographicCamera(-w / 2, w / 2, h / 2, -h / 2, 0, ABOVE + DEEP);
      cam.position.set(sheet.centre.x, y + ABOVE, sheet.centre.z);
      cam.up.set(0, 0, -1);
      cam.lookAt(sheet.centre.x, y - 10, sheet.centre.z);
      cam.updateMatrixWorld(true);
      withBedScene(ctx, () => {
        renderer.setClearColor(0x000000, 1);
        renderer.setRenderTarget(colorRT);
        renderer.clear();
        renderer.render(scene, cam);
        scene.overrideMaterial = parity;
        renderer.setRenderTarget(solidRT);
        renderer.clear();
        renderer.render(scene, cam);
        scene.overrideMaterial = null;
      });
      bedRT?.dispose();
      shoreRT?.dispose();
      bedRT = halfTarget(tw, th);
      const u = pack.material.uniforms;
      u.tColor.value = colorRT.texture; u.tDepth.value = depthTex; u.tSolid.value = solidRT.texture;
      u.uTexel.value.set(1 / tw, 1 / th);
      u.uRange.value.set(ABOVE, DEEP, depth);
      drawQuad(renderer, pack, bedRT);
      // nearness of the shore: the shore mask, blurred over about a metre
      const sw = Math.max(4, tw >> 1), sh = Math.max(4, th >> 1);
      const tmp = new THREE.WebGLRenderTarget(sw, sh, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false });
      shoreRT = new THREE.WebGLRenderTarget(sw, sh, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false });
      const reach = 0.3 / (texel * 2); // texels between taps: 4 taps each way, about 1.2 m
      const b = blur.material.uniforms;
      b.tMap.value = bedRT.texture; b.uFirst.value = 1; b.uStep.value.set(reach / sw, 0);
      drawQuad(renderer, blur, tmp);
      b.tMap.value = tmp.texture; b.uFirst.value = 0; b.uStep.value.set(0, reach / sh);
      drawQuad(renderer, blur, shoreRT);
      renderer.setRenderTarget(null);
      tmp.dispose(); colorRT.dispose(); solidRT.dispose(); depthTex.dispose();
      uniforms.tBed.value = bedRT.texture;
      uniforms.tShore.value = shoreRT.texture;
      uniforms.uP.value.w = 1;
      sheet.size = [tw, th];
    },
    get bed() { return bedRT; },
    dispose() { bedRT?.dispose(); shoreRT?.dispose(); mesh.geometry.dispose(); material.dispose(); mesh.removeFromParent(); },
  };
  return sheet;
}
