// Lightweight LanternTown-style lantern halo & warm glow system for Nocturne /procedural/.
//
// - 1 tiny 64x64 procedural radial CanvasTexture (bound only to this unlit pass; 0 texture slots on lit materials).
// - 1 single draw call for all lantern halos via InstancedBufferGeometry camera-facing billboards.
// - Additive blending, depthTest: true, depthWrite: false, gentle pull-forward so lamp brackets don't bisect halos.
// - Smooth near-fade (keeps lantern glass crisp up close) + far-fade (saves phone fillrate & avoids horizon wash).
// - Subtle organic warmth/flicker in the vertex shader (1 uniform update per frame, zero CPU matrix work).
// - HDR-safe intensities calibrated for Nocturne's half-float bloom (modules/post.js) & Afterglow baked lighting.
//
// Integration:
//   Copy to <overlay>/src/modules/halos.js and add 'halos' to MODULES in <overlay>/src/main.js
//   (anywhere after 'lights' / 'buildings', e.g. right after '../light/index').
import * as THREE from 'three';

const VERT = /* glsl */`
attribute vec4 aPosRad;   // xyz = world position, w = halo radius (metres)
attribute vec4 aColSeed;  // rgb = linear color * strength, w = per-lantern random seed (0..1)

uniform float uTime;
uniform float uStrength;
uniform vec4 uFade;       // x = nearStart, y = nearEnd, z = farStart, w = farEnd

varying vec2 vUv;
varying vec3 vCol;

void main() {
  vUv = uv;

  // View-space center of the lantern
  vec4 mv = modelViewMatrix * vec4(aPosRad.xyz, 1.0);
  float dist = -mv.z;

  // Cull behind camera or past far fade
  if (dist <= 0.1 || dist >= uFade.w) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    vCol = vec3(0.0);
    return;
  }

  // Smooth near & far distance fades (keeps lantern glass crisp up close, saves phone fillrate far away)
  float nearFade = mix(0.28, 1.0, smoothstep(uFade.x, uFade.y, dist));
  float farFade  = 1.0 - smoothstep(uFade.z, uFade.w, dist);
  float fade = nearFade * farFade * uStrength;

  // Subtle organic lantern breath / warm flicker (low amplitude so it feels calm, not strobing)
  float s = aColSeed.w;
  float breath = 0.93
    + 0.045 * sin(uTime * (1.7 + s * 1.4) + s * 37.0)
    + 0.025 * sin(uTime * (4.3 + s * 2.1) + s * 19.0);

  // Pull slightly toward the camera so lamp posts/brackets don't slice the halo in half
  float rad = aPosRad.w;
  mv.xyz -= normalize(mv.xyz) * min(dist * 0.25, rad * 0.22 + 0.12);

  // Camera-facing billboard expansion in view space
  mv.xy += position.xy * rad;

  vCol = aColSeed.rgb * (fade * breath);
  gl_Position = projectionMatrix * mv;
}
`;

const FRAG = /* glsl */`
uniform sampler2D tHalo;
varying vec2 vUv;
varying vec3 vCol;

void main() {
  float g = texture2D(tHalo, vUv).r;
  if (g < 0.004) discard;
  gl_FragColor = vec4(vCol * g, 1.0);
}
`;

// Generates a single 64x64 procedural radial halo texture with a warm soft inner aura
// and a wide, feather-smooth atmospheric skirt (no hard ring edge).
function makeHaloTexture() {
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  const img = ctx.createImageData(size, size);
  const data = img.data;
  const half = (size - 1) * 0.5;

  for (let y = 0; y < size; y++) {
    const dy = (y - half) / half;
    for (let x = 0; x < size; x++) {
      const dx = (x - half) / half;
      const r2 = dx * dx + dy * dy;
      let v = 0;
      if (r2 < 1.0) {
        const r = Math.sqrt(r2);
        // Two-lobe radial falloff: gentle warm core + wide atmospheric scatter skirt
        const edge = 1.0 - r;
        const inner = Math.exp(-r2 * 11.0) * 0.58;
        const skirt = Math.exp(-r2 * 3.1) * edge * edge * 0.52;
        v = Math.min(1.0, (inner + skirt) * (1.0 - r * r));
      }
      const b = Math.max(0, Math.min(255, Math.round(v * 255)));
      const i = (y * size + x) * 4;
      data[i] = b;
      data[i + 1] = b;
      data[i + 2] = b;
      data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(canvas);
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}

const isPhone = () =>
  typeof window !== 'undefined' &&
  (window.matchMedia?.('(pointer: coarse)').matches || (navigator.maxTouchPoints || 0) > 1);

const num = (v, fallback) => (typeof v === 'number' && Number.isFinite(v) ? v : fallback);

let state = null;

export default {
  id: 'halos',

  async init(ctx) {
    if (/[?&]halos=0\b/.test(globalThis.location?.search || '')) return;
    const W = ctx.world;
    if (!W?.marks) return;

    const entries = [];
    const seen = new Set();
    const tmpColor = new THREE.Color();
    const warmTint = new THREE.Color('#ffbe6b');

    // Spatial dedup key (~0.75 m cell) so stacked marks don't over-brighten bloom
    const addHalo = (x, y, z, hexColor, intensity, radius) => {
      const key = `${Math.round(x * 1.33)},${Math.round(y * 1.33)},${Math.round(z * 1.33)}`;
      if (seen.has(key)) return;
      seen.add(key);

      tmpColor.set(hexColor || '#ffc477');
      // Slightly warm-bias neutral/white lights for LanternTown atmosphere while preserving neon/accent hues
      const sat = Math.max(tmpColor.r, tmpColor.g, tmpColor.b) - Math.min(tmpColor.r, tmpColor.g, tmpColor.b);
      if (sat < 0.18) tmpColor.lerp(warmTint, 0.35);

      // Keep HDR values well-behaved (under bloom white-clipping threshold)
      const gain = Math.min(0.62, 0.18 + 0.18 * Math.sqrt(Math.max(0.1, intensity)));
      const seed = Math.abs(Math.sin(x * 12.9898 + y * 78.233 + z * 37.719) * 43758.5453) % 1;

      entries.push({
        x, y, z,
        r: Math.max(0.85, Math.min(3.4, radius)),
        cr: tmpColor.r * gain,
        cg: tmpColor.g * gain,
        cb: tmpColor.b * gain,
        seed,
      });
    };

    // 1. Primary source: LIGHT marks from the park manifests
    for (const m of W.marks('LIGHT')) {
      const p = m.props || {};
      if (p.halo === false || p.halo === 0) continue;
      const intensity = num(p.intensity, 1.0);
      if (intensity <= 0.05) continue;
      const lightRadius = num(p.radius, 14);
      const haloRadius = num(p.haloRadius, 1.15 + Math.min(1.5, lightRadius * 0.085));
      addHalo(m.pos.x, m.pos.y, m.pos.z, p.color || '#ffc477', intensity, haloRadius);
    }

    // 2. Secondary source: LanternTown BUILDING catalog lamps (when present)
    const catalog = ctx.buildings?.catalog;
    if (catalog) {
      const Y = new THREE.Vector3(0, 1, 0);
      const v = new THREE.Vector3();
      for (const m of W.marks('BUILDING')) {
        const entry = catalog[m.id];
        if (!entry?.lights?.length) continue;
        const scale = num(m.props?.scale, 1);
        entry.lights.forEach((lp, i) => {
          const info = entry.light_info?.[i] || {};
          v.set(lp[0], lp[1], lp[2]).multiplyScalar(scale).applyAxisAngle(Y, m.yaw).add(m.pos);
          const inten = Math.min(1.1, num(info.intensity, 8) / 11) * scale;
          addHalo(v.x, v.y, v.z, info.color || '#ffbf6a', inten, 1.25 * scale);
        });
      }
    }

    if (!entries.length) return;

    const count = entries.length;
    const posRad = new Float32Array(count * 4);
    const colSeed = new Float32Array(count * 4);
    const box = new THREE.Box3();
    const p = new THREE.Vector3();

    for (let i = 0; i < count; i++) {
      const e = entries[i];
      posRad[i * 4] = e.x;
      posRad[i * 4 + 1] = e.y;
      posRad[i * 4 + 2] = e.z;
      posRad[i * 4 + 3] = e.r;

      colSeed[i * 4] = e.cr;
      colSeed[i * 4 + 1] = e.cg;
      colSeed[i * 4 + 2] = e.cb;
      colSeed[i * 4 + 3] = e.seed;

      box.expandByPoint(p.set(e.x, e.y, e.z));
    }
    box.expandByScalar(4);

    const geo = new THREE.InstancedBufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2));
    geo.setIndex([0, 1, 2, 0, 2, 3]);
    geo.setAttribute('aPosRad', new THREE.InstancedBufferAttribute(posRad, 4));
    geo.setAttribute('aColSeed', new THREE.InstancedBufferAttribute(colSeed, 4));
    geo.instanceCount = count;
    geo.boundingBox = box;
    geo.boundingSphere = box.getBoundingSphere(new THREE.Sphere());

    const phone = isPhone();
    const tex = makeHaloTexture();
    const uniforms = {
      tHalo: { value: tex },
      uTime: { value: 0 },
      uStrength: { value: phone ? 0.85 : 1.0 },
      // nearStart, nearEnd, farStart, farEnd (metres)
      uFade: { value: new THREE.Vector4(1.2, 4.5, phone ? 48 : 75, phone ? 88 : 135) },
    };

    const mat = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: FRAG,
      uniforms,
      transparent: true,
      depthTest: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
    });

    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = 'lantern_halos';
    mesh.renderOrder = 7;
    mesh.frustumCulled = true;
    mesh.matrixAutoUpdate = false;
    mesh.userData.nkCast = false; // never cast moon shadows or enter baked geometry
    ctx.scene.add(mesh);

    state = { mesh, uniforms, count, time: 0, tex };
    ctx.halos = {
      get count() { return count; },
      get mesh() { return mesh; },
      setStrength(v) { uniforms.uStrength.value = Math.max(0, Number(v) || 0); },
      setFade(near0, near1, far0, far1) { uniforms.uFade.value.set(near0, near1, far0, far1); },
      setEnabled(on) { mesh.visible = !!on; },
    };

    console.info(`[halos] ${count} warm lantern halos (1 draw call, 64x64 procedural texture)`);
  },

  update(dt) {
    if (!state || !state.mesh.visible) return;
    state.time += Math.min(0.1, dt || 0);
    state.uniforms.uTime.value = state.time;
  },
};
