// Rings and foam, stamped analytically each frame into one small float target that follows the camera
// (64 m square). Every water shader and the reflection pass read it as a slope (rg) and a foam amount (b).
// Rings come from sources (the foot of a fall, where a jet lands), from anything tracked as it moves (the
// boats: lengths of wake whose two crests move apart as they age, which draws the V) and from ctx.water.ripple(x, z).
// rg slope, b foam to be broken up by the bubble noise, a foam drawn as it is (wakes).
import * as THREE from 'three';
import { shared } from './shared.js';

const WINDOW = 64;
const MAX = 384;

const VERT = /* glsl */`
attribute vec4 aA; // x, z, born, kind (0 ring, 1 foam, 2 a length of wake)
attribute vec4 aB; // ring: speed, life, height, width | foam: radius, life, strength, growth | wake: spread speed, life, strength, beam
attribute vec4 aC; // wake: heading x, z, length
uniform vec4 uWin; // centre x, z, 2 / size, time
varying vec2 vD; varying vec4 vP; // vP: ring radius, width, strength, kind
varying vec4 vW2; // wake: heading x, z, beam, age 0..1
void main() {
  float age = uWin.w - aA.z;
  float life = aB.y;
  float k = clamp(age / life, 0.0, 1.0);
  float R, half_;
  vW2 = vec4(0.0);
  if (aA.w > 1.5) {
    // A length of wake, laid where the hull has just been: two crests that move apart as it ages (each length
    // is older than the one ahead of it, so together they draw the V) and churned water between them.
    float out_ = aB.w * 0.5 + aB.x * age;
    float halfW = out_ + 0.9;
    vP = vec4(out_, 0.13 + 0.05 * age, aB.z * pow(1.0 - k, 1.3) * smoothstep(0.0, 0.04, k), 2.0);
    vW2 = vec4(aC.xy, aB.w, k);
    if (age < 0.0 || age > life) halfW = 0.0;
    vD = vec2(position.x * halfW, position.y * aC.z * 0.5);
    vec2 w = aA.xy + aC.xy * vD.y + vec2(-aC.y, aC.x) * vD.x;
    vec2 cw = (w - uWin.xy) * uWin.z;
    gl_Position = vec4(cw.x, cw.y, 0.0, 1.0);
    return;
  }
  if (aA.w < 0.5) {
    R = 0.15 + aB.x * age;
    half_ = R + aB.w * 2.6;
    vP = vec4(R, aB.w * (1.0 + k), aB.z * pow(1.0 - k, 1.5) * smoothstep(0.0, 0.08, k) / sqrt(0.6 + R), 0.0);
  } else {
    R = aB.x * (1.0 + aB.w * k);
    half_ = R * 2.2;
    vP = vec4(R, 0.0, aB.z * sin(3.14159 * sqrt(k)), 1.0);
  }
  if (age < 0.0 || age > life) half_ = 0.0;
  vD = position.xy * half_;
  vec2 c = (aA.xy + vD - uWin.xy) * uWin.z;
  gl_Position = vec4(c.x, c.y, 0.0, 1.0);
}`;
const FRAG = /* glsl */`
precision highp float;
varying vec2 vD; varying vec4 vP; varying vec4 vW2;
void main() {
  if (vP.w > 1.5) {
    float x = (abs(vD.x) - vP.x) / vP.y;
    float arm = exp(-x * x);
    float churn = exp(-vD.x * vD.x / (vW2.z * vW2.z * 0.5)) * max(0.0, 1.0 - vW2.w * 2.5);
    vec2 across = vec2(-vW2.y, vW2.x) * sign(vD.x);
    // slope of the two crests (rg) and their foam, clean of the bubble noise (a)
    gl_FragColor = vec4(across * (-2.0 * x * arm / vP.y) * vP.z * 0.022, 0.0, arm * vP.z * 0.55 + churn * vP.z * 0.4);
    return;
  }
  float r = length(vD);
  if (vP.w < 0.5) {
    // a short packet of waves riding the ring: its slope along the radius
    float x = (r - vP.x) / vP.y;
    float e = exp(-x * x);
    float slope = (-2.4 * sin(2.4 * x) - 2.0 * x * cos(2.4 * x)) * e / vP.y;
    vec2 dir = vD / max(r, 1e-3);
    gl_FragColor = vec4(dir * slope * vP.z * 0.05, exp(-x * x * 3.0) * vP.z * 0.05, 0.0);
  } else {
    float x = r / vP.x;
    gl_FragColor = vec4(0.0, 0.0, exp(-x * x * 1.6) * vP.z, 0.0);
  }
}`;

export function createRipples(ctx) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  geometry.setIndex([0, 1, 2, 0, 2, 3]);
  const a = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4).fill(-1e6), 4);
  const b = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4), 4);
  a.setUsage(THREE.DynamicDrawUsage);
  b.setUsage(THREE.DynamicDrawUsage);
  const c = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4), 4);
  c.setUsage(THREE.DynamicDrawUsage);
  geometry.setAttribute('aC', c);
  geometry.setAttribute('aA', a);
  geometry.setAttribute('aB', b);
  geometry.instanceCount = MAX;
  const uWin = { value: new THREE.Vector4(0, 0, 2 / WINDOW, 0) };
  const mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    vertexShader: VERT, fragmentShader: FRAG, uniforms: { uWin }, depthTest: false, depthWrite: false, transparent: true, side: THREE.DoubleSide,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
    blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor,
  }));
  mesh.frustumCulled = false;
  const scene = new THREE.Scene();
  scene.add(mesh);
  const cam = new THREE.Camera();
  let target = null, size = 0, next = 0, now = 0, lastBorn = -100, dirty = false;
  const sources = new Set();
  const tracked = new Map();
  const centre = new THREE.Vector2();
  const fwd = new THREE.Vector3(), wp = new THREE.Vector3();

  function put(x, z, kind, p0, life, p2, p3, hx = 0, hz = 0, len = 0) {
    const i = next;
    c.setXYZW(i, hx, hz, len, 0);
    next = (next + 1) % MAX;
    a.setXYZW(i, x, z, now, kind);
    b.setXYZW(i, p0, life, p2, p3);
    dirty = true;
    lastBorn = Math.max(lastBorn, now + life);
  }
  const near = (x, z, margin = 4) => Math.abs(x - centre.x) < WINDOW / 2 + margin && Math.abs(z - centre.y) < WINDOW / 2 + margin;

  const api = {
    get active() { return size > 0; },
    /** One ring spreading from (x, z). */
    ring(x, z, { speed = 0.9, life = 3.5, height = 1, width = 0.22 } = {}) {
      if (size && near(x, z)) put(x, z, 0, speed, life, height, width);
    },
    /** A patch of foam that swells and fades. */
    foam(x, z, { radius = 0.8, life = 1.6, strength = 1, growth = 0.6 } = {}) {
      if (size && near(x, z)) put(x, z, 1, radius, life, strength, growth);
    },
    /**
     * Water that keeps arriving: points [Vector3] (rings start at random ones), rings per second, their height,
     * foam (strength of the standing foam along the points, 0 = none), reach (radius of that foam).
     */
    source(s) {
      const src = { rate: 2, height: 0.8, foam: 0, reach: 1, speed: 0.8, life: 3, acc: Math.random(), foamAcc: 0, ...s };
      src.cx = src.points.reduce((t, p) => t + p.x, 0) / src.points.length;
      src.cz = src.points.reduce((t, p) => t + p.z, 0) / src.points.length;
      sources.add(src);
      return { remove: () => sources.delete(src) };
    },
    /** Something that floats and moves: leaves a wake. */
    track(object, { height = 1, every = 0.5, beam = 1.2, spread = 0.38, life = 8 } = {}) {
      if (!tracked.has(object)) tracked.set(object, { last: null, height, every, beam, spread, life });
    },
    untrack(object) { tracked.delete(object); },
    setSize(n) {
      if (n === size) return;
      size = n;
      target?.dispose();
      target = null;
      if (n) {
        target = new THREE.WebGLRenderTarget(n, n, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false });
        target.texture.colorSpace = THREE.NoColorSpace;
        shared.tWRipple.value = target.texture;
      }
      shared.uWRipple.value.w = n ? 1 : 0;
    },
    update(dt, t, camera) {
      now = t;
      if (!size) return;
      // the window looks ahead of the camera, and moves in whole texels so the rings do not swim
      camera.getWorldDirection(fwd);
      camera.getWorldPosition(wp);
      const texel = WINDOW / size;
      const ahead = WINDOW * 0.3 * Math.hypot(fwd.x, fwd.z);
      const len = Math.hypot(fwd.x, fwd.z) || 1;
      centre.set(Math.round((wp.x + (fwd.x / len) * ahead) / texel) * texel, Math.round((wp.z + (fwd.z / len) * ahead) / texel) * texel);

      for (const s of sources) {
        if (!near(s.cx, s.cz, 12)) continue;
        s.acc += dt * s.rate;
        while (s.acc >= 1) {
          s.acc -= 1;
          const p = s.points[Math.floor(Math.random() * s.points.length)];
          const j = s.reach * 0.5;
          put(p.x + (Math.random() - 0.5) * j, p.z + (Math.random() - 0.5) * j, 0, s.speed * (0.8 + 0.4 * Math.random()), s.life, s.height, 0.16 + 0.1 * Math.random());
        }
        if (s.foam > 0) {
          // standing foam: overlapping patches, renewed before they fade
          s.foamAcc += dt * s.points.length * 0.9;
          while (s.foamAcc >= 1) {
            s.foamAcc -= 1;
            const p = s.points[Math.floor(Math.random() * s.points.length)];
            put(p.x + (Math.random() - 0.5) * s.reach * 0.6, p.z + (Math.random() - 0.5) * s.reach * 0.6, 1, s.reach * (0.7 + 0.6 * Math.random()), 2.2, s.foam * 0.6, 0.7);
          }
        }
      }
      for (const [o, tr] of tracked) {
        if (!o.parent || !o.visible) { if (!o.parent) tracked.delete(o); continue; }
        o.getWorldPosition(wp);
        if (!tr.last) { tr.last = wp.clone(); continue; }
        const moved = Math.hypot(wp.x - tr.last.x, wp.z - tr.last.z);
        if (moved < tr.every) continue;
        if (moved < 6 && near(wp.x, wp.z)) {
          // one length of wake from where it was to where it is
          const hx = (wp.x - tr.last.x) / moved, hz = (wp.z - tr.last.z) / moved;
          put((wp.x + tr.last.x) / 2, (wp.z + tr.last.z) / 2, 2, tr.spread, tr.life, tr.height, tr.beam, hx, hz, moved * 1.04);
        }
        tr.last.copy(wp);
      }
      if (dirty) { a.needsUpdate = true; b.needsUpdate = true; c.needsUpdate = true; dirty = false; }

      const u = shared.uWRipple.value;
      u.set(centre.x, centre.y, 1 / WINDOW, 1);
      uWin.value.set(centre.x, centre.y, 2 / WINDOW, t);
      const { renderer } = ctx;
      const prev = renderer.getRenderTarget();
      const clear = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
      renderer.setRenderTarget(target);
      renderer.setClearColor(0x000000, 0);
      renderer.clear();
      // nothing alive: the cleared target is the answer
      if (t < lastBorn + 0.1) renderer.render(scene, cam);
      renderer.setRenderTarget(prev);
      renderer.setClearColor(clear, alpha);
    },
  };
  return api;
}
