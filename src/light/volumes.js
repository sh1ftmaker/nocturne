// Light you can see in the air: beams (searchlights, stage cones, the lighthouse, moon shafts) and local fog
// volumes. Neither is geometry with a texture on it (that is what reads as a flat slab): each pixel of a
// volume's bounding shape finds where its view ray enters and leaves the cone or box, stops at the scenery
// (scene depth), and adds up the light scattered along that stretch. Drawn by modules/post.js after the fog
// resolve and before bloom, into a target without a depth buffer, so the scene's depth texture can be read.
// All beams are one draw call, all fog volumes another.
import * as THREE from 'three';

const COMMON = /* glsl */`
uniform sampler2D tDepth; uniform sampler2D tNoise; uniform sampler2D tAmb;
uniform mat4 uProjInv; uniform mat4 uCamWorld; uniform vec3 uCamPos; uniform vec4 uPark;
uniform vec2 uRes; uniform float uTime;
vec3 worldAt(vec2 uv, float d) {
  vec4 v = uProjInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0);
  return (uCamWorld * vec4(v.xyz / v.w, 1.0)).xyz;
}
float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
`;

// ---------------------------------------------------------------- beams
const BEAM_VERT = /* glsl */`
attribute vec4 aA; // origin, length
attribute vec4 aB; // yaw, pitch, radius at the lamp, radius at the end
attribute vec4 aC; // colour * intensity, noise
attribute vec4 aD; // sweep in yaw, sweep in pitch, speed, phase
attribute vec2 aE; // spin (radians a second), unused
uniform float uTime;
varying vec3 vO; varying vec3 vAx; varying vec4 vL; varying vec4 vC;
void main() {
  float yaw = aB.x + aE.x * uTime + aD.x * sin(uTime * aD.z + aD.w);
  float pitch = aB.y + aD.y * sin(uTime * aD.z * 0.73 + aD.w * 1.7);
  vec3 ax = vec3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch));
  vec3 side = normalize(cross(abs(ax.y) > 0.99 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0), ax));
  vec3 up = cross(ax, side);
  // unit cylinder along +y, 0..1: the hull of the cone, a little fat
  float s = position.y;
  float r = mix(aB.z, aB.w, s) * 1.08 + 0.05;
  vec3 p = aA.xyz + ax * (s * aA.w * 1.02 - 0.01 * aA.w) + (side * position.x + up * position.z) * r;
  vO = aA.xyz; vAx = ax; vL = vec4(aA.w, aB.z, aB.w, aC.w); vC = vec4(aC.rgb, 1.0);
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;

const beamFrag = (steps, noise) => /* glsl */`
${COMMON}
uniform float uBeamGain;
varying vec3 vO; varying vec3 vAx; varying vec4 vL; varying vec4 vC;
void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  vec3 P = worldAt(uv, texture2D(tDepth, uv).r);
  vec3 rd = P - uCamPos;
  float tScene = length(rd);
  rd /= tScene;
  float L = vL.x, r0 = vL.y, k = (vL.z - vL.y) / vL.x;
  vec3 o = uCamPos - vO;
  float s0 = dot(o, vAx), sd = dot(rd, vAx);
  // the cone: distance from the axis = r0 + k s
  float od = dot(o, rd), R0 = r0 + k * s0;
  float A = 1.0 - sd * sd - k * k * sd * sd;
  float B = 2.0 * (od - s0 * sd - k * sd * R0);
  float C = dot(o, o) - s0 * s0 - R0 * R0;
  float ta = 0.0, tb = tScene;
  float disc = B * B - 4.0 * A * C;
  if (disc < 0.0 && A > 0.0) discard;
  float sq = sqrt(max(disc, 0.0));
  if (A > 1e-4) { ta = max(ta, (-B - sq) / (2.0 * A)); tb = min(tb, (-B + sq) / (2.0 * A)); }
  else if (A < -1e-4 && disc > 0.0) {
    // looking almost along the beam: inside from one root on
    float t1 = (-B + sq) / (2.0 * A), t2 = (-B - sq) / (2.0 * A);
    if (sd > 0.0) ta = max(ta, t2); else tb = min(tb, t1);
  }
  // between the lamp and the end
  if (abs(sd) > 1e-4) {
    float u0 = -s0 / sd, u1 = (L - s0) / sd;
    ta = max(ta, min(u0, u1)); tb = min(tb, max(u0, u1));
  } else if (s0 < 0.0 || s0 > L) discard;
  if (tb <= ta) discard;
  float len = tb - ta;
  float j = ign(gl_FragCoord.xy);
  float sum = 0.0;
  for (int i = 0; i < ${steps}; i++) {
    float t = ta + (float(i) + j) / ${steps}.0 * len;
    vec3 p = o + rd * t;
    float s = dot(p, vAx);
    float R = r0 + k * s;
    float x = length(p - vAx * s) / R;
    float u = clamp(s / L, 0.0, 1.0);
    // bright core, soft edge; thins out along its length and dies before the end
    float d = exp(-x * x * 3.2) * pow(r0 / R, 0.85) * (1.0 - smoothstep(0.35, 1.0, u)) / (1.0 + u * 3.0);
    ${noise ? `vec3 w = p + vO;
    float n = texture2D(tNoise, w.xz * 0.045 + vec2(uTime * 0.012, w.y * 0.03)).r * texture2D(tNoise, vec2(w.y * 0.05 - uTime * 0.02, (w.x + w.z) * 0.04)).r;
    d *= mix(1.0, 0.35 + n * 3.2, vL.w);` : ''}
    sum += d;
  }
  sum *= len / ${steps}.0;
  vec3 col = vC.rgb * (1.0 - exp(-sum * 0.55)) * uBeamGain;
  gl_FragColor = vec4(col, 0.0);
}`;

// ---------------------------------------------------------------- fog volumes
const FOG_VERT = /* glsl */`
attribute vec4 aA; // centre, yaw
attribute vec4 aB; // half size, shape (0 box, 1 ellipsoid, 2 a layer lying on the ground: aD.x = its depth in metres)
attribute vec4 aC; // colour, density (per metre)
attribute vec4 aD; // height falloff, edge softness, noise, glow from lamps
varying vec3 vCtr; varying vec4 vH; varying vec4 vC; varying vec4 vD; varying vec2 vRot;
void main() {
  float c = cos(aA.w), s = sin(aA.w);
  vec3 q = position * aB.xyz;
  vec3 p = aA.xyz + vec3(q.x * c + q.z * s, q.y, -q.x * s + q.z * c);
  vCtr = aA.xyz; vH = aB; vC = aC; vD = aD; vRot = vec2(c, s);
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;

const fogFrag = (steps, noise) => /* glsl */`
${COMMON}
uniform vec3 uFogLight; uniform sampler2D tGround; uniform float uWaterCut;
varying vec3 vCtr; varying vec4 vH; varying vec4 vC; varying vec4 vD; varying vec2 vRot;
void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  vec3 P = worldAt(uv, texture2D(tDepth, uv).r);
  vec3 rdw = P - uCamPos;
  float tScene = length(rdw);
  rdw /= tScene;
  // into the volume's own space, scaled so it is the unit cube
  vec3 ow = uCamPos - vCtr;
  vec3 o = vec3(ow.x * vRot.x - ow.z * vRot.y, ow.y, ow.x * vRot.y + ow.z * vRot.x) / vH.xyz;
  vec3 rd = vec3(rdw.x * vRot.x - rdw.z * vRot.y, rdw.y, rdw.x * vRot.y + rdw.z * vRot.x) / vH.xyz;
  vec3 inv = 1.0 / (abs(rd) + 1e-6) * sign(rd + 1e-9);
  vec3 t0 = (-1.0 - o) * inv, t1 = (1.0 - o) * inv;
  vec3 tn = min(t0, t1), tf = max(t0, t1);
  float ta = max(max(tn.x, tn.y), max(tn.z, 0.0)), tb = min(min(tf.x, tf.y), min(tf.z, tScene));
  if (tb <= ta) discard;
  float shp = mod(vH.w, 4.0), wet = uWaterCut * (1.0 - step(3.5, vH.w));
  // a layer on the ground is thin: where the ray ends on the scenery, only its last stretch can be in it
  if (shp > 1.5 && tb >= tScene - 0.01) ta = max(ta, tb - min(70.0, 3.5 * vD.x / max(abs(rdw.y), 0.03)));
  float len = tb - ta;
  float j = ign(gl_FragCoord.xy + 17.0);
  float tau = 0.0;
  vec3 lit = vec3(0.0);
  float soft = max(vD.y, 0.02);
  for (int i = 0; i < ${steps}; i++) {
    float t = ta + (float(i) + j) / ${steps}.0 * len;
    vec3 p = o + rd * t;
    float e;
    if (shp > 0.5 && shp < 1.5) e = 1.0 - smoothstep(1.0 - soft, 1.0, length(p));
    else { vec2 q = abs(p.xz); e = (1.0 - smoothstep(1.0 - soft, 1.0, q.x)) * (1.0 - smoothstep(1.0 - soft, 1.0, q.y)); }
    float h = p.y * 0.5 + 0.5;
    // thick at the bottom, thinning upwards, never a hard lid
    float d = e * exp(-h * vD.x) * (1.0 - smoothstep(0.7, 1.0, h));
    vec3 w = uCamPos + rdw * t;
    if (shp > 1.5 || wet > 0.0) {
      // light/index.js groundTex: r = height of the walkable ground (-60 = none), g = 1 over open water
      vec4 gr = texture2D(tGround, (w.xz - uPark.xy) * uPark.zw);
      if (shp > 1.5) { float up = w.y - gr.r; d = e * exp(-max(up, 0.0) / vD.x) * step(-1.5, up) * step(up, 40.0); }
      // fog thins out over open water, so the water keeps its colour and its reflections (falls' mist excepted)
      d *= 1.0 - wet * gr.g;
    }
    ${noise ? `float n = texture2D(tNoise, w.xz * 0.035 + vec2(uTime * 0.011, uTime * 0.006)).r * 0.65 + texture2D(tNoise, w.xz * 0.11 - vec2(uTime * 0.017, w.y * 0.05)).r * 0.35;
    d *= mix(1.0, smoothstep(0.25, 0.75, n) * 1.9, vD.z);` : ''}
    tau += d;
    lit += d * texture2D(tAmb, (w.xz - uPark.xy) * uPark.zw).rgb;
  }
  vec3 glow = lit / max(tau, 1e-4);
  // a fog bed is a few metres deep: seen from above it would vanish, so rays that dive through it count for more
  tau *= vC.w * len / ${steps}.0 * (1.0 + 3.0 * abs(rdw.y));
  // thin fog stays as authored; a thick bank (the yard haze under the coaster) is compressed above 0.45 so that it never
  // hides more than 0.62 of what is behind it
  float a = 1.0 - exp(-tau);
  a = a < 0.45 ? a : 0.45 + 0.17 * (1.0 - exp(-(a - 0.45) / 0.17));
  // its own colour under the sky, plus whatever lamps stand in it
  vec3 col = vC.rgb * (uFogLight + glow * vD.w * 2.2) + glow * vD.w * 0.25;
  gl_FragColor = vec4(col * a, a);
}`;

const TIER = { high: [8, true, 6, true], medium: [6, true, 4, true], low: [3, false, 2, false] };

export function createVolumes(ctx) {
  const scene = new THREE.Scene();
  const shared = {
    tDepth: { value: null }, tNoise: { value: null }, tAmb: { value: null }, tGround: { value: null }, uWaterCut: { value: 0 },
    uProjInv: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() }, uCamPos: { value: new THREE.Vector3() },
    uPark: { value: new THREE.Vector4(0, 0, 1, 1) }, uRes: { value: new THREE.Vector2(1, 1) }, uTime: { value: 0 },
    uFogLight: { value: new THREE.Color(0.5, 0.45, 0.7) },
    uBeamGain: { value: 1 }, // light/index.js turns beams down from the air, where they would hide the land
  };
  const blend = {
    transparent: true, depthTest: false, depthWrite: false, side: THREE.BackSide,
    blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  };
  const mats = {};
  for (const [tier, [bs, bn, fs, fn]] of Object.entries(TIER)) {
    mats[tier] = {
      beam: new THREE.ShaderMaterial({ vertexShader: BEAM_VERT, fragmentShader: beamFrag(bs, bn), uniforms: shared, ...blend }),
      fog: new THREE.ShaderMaterial({ vertexShader: FOG_VERT, fragmentShader: fogFrag(fs, fn), uniforms: shared, ...blend }),
    };
  }
  let tier = 'medium';
  const beams = [], fogs = [];
  let beamMesh = null, fogMesh = null, dirty = false;
  const col = new THREE.Color();

  function instanced(base, list, names, sizes, material, order) {
    const g = new THREE.InstancedBufferGeometry();
    g.index = base.index;
    g.setAttribute('position', base.attributes.position);
    names.forEach((n, k) => {
      const a = new Float32Array(list.length * sizes[k]);
      list.forEach((item, i) => a.set(item[n], i * sizes[k]));
      g.setAttribute(n, new THREE.InstancedBufferAttribute(a, sizes[k]));
    });
    g.instanceCount = list.length;
    const m = new THREE.Mesh(g, material);
    m.frustumCulled = false;
    m.renderOrder = order;
    return m;
  }
  const cyl = new THREE.CylinderGeometry(1, 1, 1, 14, 1, false).translate(0, 0.5, 0);
  const cube = new THREE.BoxGeometry(2, 2, 2);

  function rebuild() {
    dirty = false;
    for (const m of [beamMesh, fogMesh]) if (m) { scene.remove(m); m.geometry.dispose(); }
    beamMesh = fogMesh = null;
    const vis = ctx.world.vis;
    const shownF = fogs.filter((f) => !f.zone || vis.zoneVisible(f.zone) || f.far);
    const shownB = beams.filter((b) => !b.zone || vis.zoneVisible(b.zone) || b.far);
    if (shownF.length) scene.add(fogMesh = instanced(cube, shownF, ['aA', 'aB', 'aC', 'aD'], [4, 4, 4, 4], mats[tier].fog, 1));
    if (shownB.length) scene.add(beamMesh = instanced(cyl, shownB, ['aA', 'aB', 'aC', 'aD', 'aE'], [4, 4, 4, 4, 2], mats[tier].beam, 2));
    api.shown = [shownB.length, shownF.length];
  }

  let seenKey = '';
  const api = {
    scene, shared, beams, fogs, shown: [0, 0],
    /**
     * A beam of light in the air. origin (three space), yaw (0 = towards +z / south, as marks), pitch (radians up
     * from level), length, r0 / r1 = radius at the lamp and at the far end, sweep = [yaw, pitch] swing in radians,
     * speed, phase, spin = full turns in radians a second (a lighthouse), noise 0..1, far = seen from other lands.
     */
    beam({ origin, yaw = 0, pitch = 1.2, length = 15, r0 = 0.35, r1, color = '#dfe6ff', intensity = 1, sweep = [0, 0], speed = 0.25,
      phase = 0, spin = 0, noise = 0.6, zone = null, far = true }) {
      col.set(color);
      const k = intensity * 1.6;
      const b = {
        aA: [origin.x, origin.y, origin.z, length], aB: [yaw, pitch, r0, r1 ?? Math.max(r0 * 2, length * 0.055)],
        aC: [col.r * k, col.g * k, col.b * k, noise], aD: [sweep[0] || 0, sweep[1] || 0, speed, phase], aE: [spin, 0], zone, far,
      };
      beams.push(b);
      dirty = true;
      return b;
    },
    /**
     * A bank of fog. centre (three space), size [w, h, d] metres, yaw, color, density (per metre: 0.02 thin haze,
     * 0.08 a fog bed you cannot see the floor through), falloff (how fast it thins with height: 0 even, 3 a low
     * bed), soft (0..1 edge), noise 0..1, glow (how much nearby lamps colour it), shape 'box' | 'ball' |
     * 'ground' (a layer that follows the walkable ground inside the box, terraces and stairs included: falloff is
     * then its depth in metres). overWater: keep its full density over open water (the mist at a fall's foot);
     * every other volume thins there by shared.uWaterCut.
     */
    fog({ centre, size = [10, 3, 10], yaw = 0, color = '#8a78c8', density = 0.05, falloff = 2.2, soft = 0.5, noise = 0.7, glow = 1,
      shape = 'box', zone = null, far = false, overWater = false }) {
      col.set(color);
      const f = {
        aA: [centre.x, centre.y, centre.z, yaw], aB: [size[0] / 2, size[1] / 2, size[2] / 2, (shape === 'ball' ? 1 : shape === 'ground' ? 2 : 0) + (overWater ? 4 : 0)],
        aC: [col.r, col.g, col.b, density], aD: [falloff, soft, noise, glow], zone, far,
      };
      fogs.push(f);
      dirty = true;
      return f;
    },
    setTier(t) { if (TIER[t] && t !== tier) { tier = t; dirty = true; } },
    get active() { return !!(beamMesh || fogMesh); },
    /** modules/post.js calls this with the resolved frame bound as the render target. */
    render(renderer, camera, depthTexture, width, height, env) {
      const key = ctx.world.vis.zoneShown ? Object.values(ctx.world.vis.zoneShown).join() : '';
      if (key !== seenKey) { seenKey = key; dirty = true; }
      if (dirty) rebuild();
      if (!beamMesh && !fogMesh) return;
      shared.tDepth.value = depthTexture;
      shared.tNoise.value = env.noise;
      shared.tAmb.value = env.amb;
      shared.uPark.value.copy(env.park);
      shared.uProjInv.value.copy(camera.projectionMatrixInverse);
      shared.uCamWorld.value.copy(camera.matrixWorld);
      shared.uCamPos.value.setFromMatrixPosition(camera.matrixWorld);
      shared.uRes.value.set(width, height);
      const auto = renderer.autoClear;
      renderer.autoClear = false;
      renderer.render(scene, camera);
      renderer.autoClear = auto;
    },
  };
  return api;
}
