// Fountains: a basin (a sheet like any other), bowls above it that brim over in a ring of falling water,
// jets as ballistic ribbons that face the camera, rings in the basin where everything lands, and a light.
import * as THREE from 'three';
import { shared } from './shared.js';
import { createSheet } from './sheet.js';
import { createFall, ringLip } from './waterfall.js';

const G = 9.8;
const JET_VERT = /* glsl */`
attribute vec3 aO; attribute vec3 aV; attribute vec4 aT; // flight time, width, seed, sway
attribute vec4 aJA; attribute vec3 aJB; // the land's colour times glow and the amount; foam colour
uniform float uWTime;
varying vec2 vQ; varying float vSeed; varying float vT; varying vec4 vJA; varying vec3 vJB;
void main() {
  float s = position.y;
  float tt = s * aT.x;
  // the jet breathes and leans a little
  float breathe = 1.0 + 0.05 * sin(uWTime * 1.7 + aT.z * 20.0) + 0.03 * sin(uWTime * 4.3 + aT.z * 7.0);
  vec3 v = aV * breathe + vec3(sin(uWTime * 0.9 + aT.z * 9.0), 0.0, cos(uWTime * 1.1 + aT.z * 5.0)) * aT.w;
  vec3 c = aO + v * tt + vec3(0.0, -${(G / 2).toFixed(2)} * tt * tt, 0.0);
  vec3 tangent = normalize(v + vec3(0.0, -${G.toFixed(1)} * tt, 0.0));
  vec3 side = normalize(cross(tangent, c - cameraPosition));
  float w = aT.y * (0.55 + 2.4 * s * s);
  vec3 p = c + side * position.x * w;
  vQ = vec2(position.x, s); vSeed = aT.z; vT = aT.x; vJA = aJA; vJB = aJB;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;
const JET_FRAG = /* glsl */`
precision highp float;
uniform sampler2D tWNoise; uniform float uWTime;
varying vec2 vQ; varying float vSeed; varying float vT; varying vec4 vJA; varying vec3 vJB;
void main() {
  float s = vQ.y;
  float n = texture2D(tWNoise, vec2(vSeed * 3.7 + vQ.x * 0.08, s * vT * 0.5 - uWTime * 0.55)).a;
  float n2 = texture2D(tWNoise, vec2(vSeed * 1.3 + vQ.x * 0.3, s * vT * 1.3 - uWTime * 1.2)).a;
  float core = pow(max(0.0, 1.0 - vQ.x * vQ.x), 1.5);
  // solid at the nozzle, tearing into drops on the way down
  float torn = mix(1.0, smoothstep(0.3, 0.75, n * 0.5 + n2 * 0.5), smoothstep(0.15, 0.9, s));
  float a = core * torn * smoothstep(0.0, 0.03, s) * (1.0 - smoothstep(0.9, 1.0, s) * 0.7) * vJA.a;
  vec3 col = vJB * (0.55 + 0.6 * n) + vJA.rgb * 0.3;
  gl_FragColor = vec4(col * a, a * 0.75);
}`;

/** Every jet of every fountain in one draw call. rebuild(fountains). */
export function createJetBatch(ctx) {
  const material = new THREE.ShaderMaterial({
    name: 'nk_water_jet', vertexShader: JET_VERT, fragmentShader: JET_FRAG, uniforms: { tWNoise: shared.tWNoise, uWTime: shared.uWTime },
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
  });
  let mesh = null;
  return {
    get mesh() { return mesh; },
    rebuild(fountains) {
      if (mesh) { mesh.geometry.dispose(); mesh.removeFromParent(); mesh = null; }
      const o = [], v = [], t = [], ja = [], jb = [];
      for (const f of fountains) {
        const st = f.style;
        for (const j of f.jets) {
          o.push(j.o.x, j.o.y, j.o.z);
          v.push(j.v.x, j.v.y, j.v.z);
          t.push(j.T, j.w, Math.random(), j.sway ?? 0.05);
          ja.push(st.accent.r * st.glow, st.accent.g * st.glow, st.accent.b * st.glow, f.amount);
          jb.push(st.foam.r, st.foam.g, st.foam.b);
        }
      }
      if (!t.length) return;
      const SEG = 14;
      const pos = [], index = [];
      for (let i = 0; i <= SEG; i++) pos.push(-1, i / SEG, 0, 1, i / SEG, 0);
      for (let i = 0; i < SEG; i++) index.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
      const g = new THREE.InstancedBufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setIndex(index);
      g.setAttribute('aO', new THREE.InstancedBufferAttribute(new Float32Array(o), 3));
      g.setAttribute('aV', new THREE.InstancedBufferAttribute(new Float32Array(v), 3));
      g.setAttribute('aT', new THREE.InstancedBufferAttribute(new Float32Array(t), 4));
      g.setAttribute('aJA', new THREE.InstancedBufferAttribute(new Float32Array(ja), 4));
      g.setAttribute('aJB', new THREE.InstancedBufferAttribute(new Float32Array(jb), 3));
      g.instanceCount = t.length / 4;
      mesh = new THREE.Mesh(g, material);
      mesh.name = 'water_jets';
      mesh.frustumCulled = false;
      mesh.renderOrder = 2;
      mesh.userData.nkWater = true;
      ctx.scene.add(mesh);
    },
  };
}

/** A jet from `from` that rises `rise` metres above it and comes down at `to` (which may be lower). */
function arc(from, to, rise, w, sway) {
  const vy = Math.sqrt(2 * G * rise);
  const fallen = Math.max(0.05, rise + (from.y - to.y));
  const T = vy / G + Math.sqrt((2 * fallen) / G);
  return { o: from.clone(), v: new THREE.Vector3((to.x - from.x) / T, vy, (to.z - from.z) / T), T, w, sway };
}

/**
 * opts: pos (centre, at the basin's water surface), r (basin radius), tiers [[height above the basin, radius]...]
 * lowest first, jets (how many in the ring), jet_r (radius of the ring), jet_h (how high they arc), spout
 * (height of the centre jet over the top bowl, 0 = none), basin (false: the land has its own WATER mark),
 * style, amount. The jets are drawn by createJetBatch, the veils by the falls' batch.
 */
export function createFountain(ctx, opts) {
  const { pos, r = 4, tiers = [], jets = 0, style, amount = 1 } = opts;
  const sheets = [], falls = [], sources = [];
  const circle = (cx, cz, rad, n = 28) => Array.from({ length: n }, (_, i) => [cx + Math.cos((i / n) * 6.2832) * rad, cz + Math.sin((i / n) * 6.2832) * rad]);
  if (opts.basin !== false) {
    sheets.push(createSheet(ctx, { poly: circle(pos.x, pos.z, r), y: pos.y, zone: opts.zone, style, depth: opts.depth ?? 0.6, foam: 0.7 }));
  }
  let below = 0, belowR = r;
  const top = new THREE.Vector3(pos.x, pos.y, pos.z);
  for (const [h, tr] of tiers) {
    const y = pos.y + h;
    sheets.push(createSheet(ctx, { poly: circle(pos.x, pos.z, tr * 0.97, 20), y, zone: opts.zone, style, depth: 0.25, foam: 0, bake: false }));
    const drop = h - below;
    falls.push(createFall(ctx, {
      lip: ringLip(new THREE.Vector3(pos.x, y, pos.z), tr, Math.max(14, Math.round(tr * 10))), closed: true, drop, out: Math.min(0.3, 0.08 + drop * 0.08),
      style, amount: 0.62 * amount, light: false, mist: drop > 2.5 ? 0.4 : false, white: 0.55,
    }));
    const land = tr + Math.min(0.3, 0.08 + drop * 0.08);
    if (land < belowR) {
      sources.push({ points: ringLip(new THREE.Vector3(pos.x, pos.y + below, pos.z), land, 12).map((l) => l.p), rate: 5 * amount, height: 0.5, foam: below === 0 ? 0.7 : 0, reach: 0.5, speed: 0.6, life: 2.2 });
    }
    below = h; belowR = tr;
    top.y = y;
  }
  const list = [];
  const jr = opts.jet_r ?? r * 0.78, jh = opts.jet_h ?? Math.max(1.2, r * 0.45);
  const landing = [];
  for (let i = 0; i < jets; i++) {
    const a = (i / jets) * Math.PI * 2 + 0.2;
    const from = new THREE.Vector3(pos.x + Math.cos(a) * jr, pos.y + 0.05, pos.z + Math.sin(a) * jr);
    // towards the middle, landing in the lowest bowl or the basin just short of it
    const lr = tiers.length ? tiers[0][1] * 0.6 : jr * 0.3;
    const to = new THREE.Vector3(pos.x + Math.cos(a) * lr, pos.y + (tiers.length && jh > tiers[0][0] ? tiers[0][0] : 0), pos.z + Math.sin(a) * lr);
    list.push(arc(from, to, jh, 0.045 + jh * 0.008, 0.04));
    if (to.y === pos.y) landing.push(to);
  }
  const spout = opts.spout ?? 0;
  if (spout > 0) {
    const n = 6;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      const rr = (belowR < r ? belowR : r * 0.3) * 0.55;
      list.push(arc(top.clone().setY(top.y + 0.05), new THREE.Vector3(top.x + Math.cos(a) * rr, top.y, top.z + Math.sin(a) * rr), spout * (0.82 + 0.18 * (i % 2)), 0.06 + spout * 0.012, 0.12));
    }
    list.push(arc(top.clone().setY(top.y + 0.05), top.clone(), spout, 0.09 + spout * 0.015, 0.1));
  }
  if (landing.length) sources.push({ points: landing, rate: 1.2 * landing.length * amount, height: 0.7, foam: 0.5, reach: 0.45, speed: 0.7, life: 2.6 });
  let light = null;
  if (opts.light !== false) {
    light = ctx.lights?.add({ pos: [pos.x, top.y + 1.2 + spout * 0.4, pos.z], color: style.accent, intensity: 0.8 * style.glow, radius: Math.max(8, r * 2.6) });
    if (light) light.light.nkWater = true;
  }
  return {
    sheets, falls, sources, pos, r, style, amount, jets: list, radius: r + 4 + (spout || 0),
    centre: new THREE.Vector3(pos.x, pos.y, pos.z),
    dispose() { light?.remove(); for (const s of sheets) s.dispose(); for (const f of falls) f.dispose(); },
  };
}
