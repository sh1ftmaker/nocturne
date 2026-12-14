// What the air and the dark are made of, land by land.
//  - Ambient: a picture of the park from above (one texel per cell of the light grid) holds each land's fill
//    light; every lit material reads it (core/lighting.js). It may be negative, to take the sky's violet out
//    of a land that should read gold. Seams blur over about 12 m, so it changes as you walk.
//  - Fog: a second picture holds each land's fog colour and density for the height fog in modules/post.js.
//  - Grade: lift / gain / saturation of the final image follow the land the camera stands in.
//  - The mist sea outside the walls (modules/post.js mistSea).
import * as THREE from 'three';
import { GRID } from '../core/lighting.js';

/**
 * ambient: fill light [r, g, b] (irradiance; the sky's own is about [0.25, 0.24, 0.40]); below: 0..1 how much of
 * it arrives from below (lights undersides and walls, not floors). fog: colour as a multiple of the park's
 * violet fog, fogDensity likewise. lift / gain: shadows and lights of the final picture. sat: saturation.
 * ground: tint of the shared cobble and plaza stone (a multiple of their neutral grey).
 * window: tint and lit fraction of lit windows. bloom: this land's bloom strength (1 = park default).
 * top: fill light [r, g, b] on UP-facing surfaces only (roofs, decks, floors), in the land's colour, so that they
 * read from above and from a balcony. haze: the same, but laid on whatever the albedo (for lands whose roofs are
 * near black: a radiance, keep it under 0.1). floor: 0..1, how much of each lamp's light the land's floors lose
 * (pale paving under rows of lamps: 0.4). farDim / farTint: seen from INSIDE this land, the far versions and
 * shells of the other lands are multiplied by these (a dark land must not be out-shone by its neighbours);
 * night: gain of the night floor in core/lighting.js (default 1): a radiance in the land's own colour laid on every
 * face so that none falls to pure black; the dark lands (hexwood, circuit, lagoon) take more.
 * flood: likewise the castle's floodlights (it stays the landmark: keep above 0.5).
 * groundFog: null, or { height, density, color } = a thin fog that lies on the ground of the whole land
 * (a land switches it on with nklight.ground_fog(); see light/index.js).
 */
export const LANDS = {
  hub: { ground: [1.15, 0.98, 0.74], ambient: [0.12, 0.06, -0.04], below: 0, fog: [1.25, 1.0, 0.8], fogDensity: 0.9, lift: [0.012, 0.004, -0.006], gain: [1.03, 1.0, 0.95], sat: 1.0, window: ['#ffc070', 0.9], bloom: 1, top: [0.05, 0.04, 0.05], haze: [0, 0, 0], floor: 0.4, farDim: 1, farTint: '#ffffff', flood: 1 },
  court: { ground: [1.3, 1.2, 1.02], ambient: [0.12, 0.135, 0.04], below: 0, fog: [1.2, 1.05, 0.9], fogDensity: 0.8, lift: [0.012, 0.006, 0.0], gain: [1.03, 1.005, 0.96], sat: 0.98, window: ['#ffd08a', 0.92], bloom: 1.05, top: [0.05, 0.05, 0.05], haze: [0, 0, 0], floor: 0.42, farDim: 1, farTint: '#ffffff', flood: 1 },
  hexwood: { ground: [0.78, 0.66, 0.9], ambient: [0.02, 0.05, 0.06], below: 0, fog: [0.85, 1.05, 1.1], fogDensity: 1.5, lift: [0.0, 0.01, 0.012], gain: [0.99, 1.0, 1.02], sat: 1.04, window: ['#ff9a3c', 0.85], bloom: 1.1, top: [0.05, 0.09, 0.11], haze: [0.004, 0.007, 0.009], floor: 0, farDim: 0.35, farTint: '#6a5a9a', night: 0.9, flood: 0.6 },
  circuit: { ground: [0.42, 0.42, 0.54], ambient: [0.09, 0.0, 0.12], below: 0.3, fog: [1.25, 0.7, 1.2], fogDensity: 1.5, lift: [0.012, -0.004, 0.02], gain: [1.02, 0.98, 1.04], sat: 1.1, window: ['#ff6ad0', 0.75], bloom: 1.25, top: [0.2, 0.15, 0.42], haze: [0.023, 0.018, 0.048], floor: 0, farDim: 0.8, farTint: '#d8c8ff', night: 1.1, flood: 0.85 },
  lagoon: { ground: [1.12, 0.98, 0.78], ambient: [-0.01, 0.13, 0.13], below: 0.75, fog: [0.6, 1.4, 1.15], fogDensity: 1.2, lift: [-0.004, 0.012, 0.014], gain: [0.985, 1.01, 1.02], sat: 1.05, window: ['#ffb866', 0.85], bloom: 1.05, top: [0.02, 0.1, 0.11], haze: [0.002, 0.008, 0.009], floor: 0, farDim: 0.8, farTint: '#d0e8ff', night: 0.6, flood: 0.85 },
  revue: { ground: [1.12, 0.88, 0.9], ambient: [0.2, 0.09, 0.04], below: 0, fog: [1.35, 0.85, 0.8], fogDensity: 0.85, lift: [0.016, 0.002, 0.002], gain: [1.04, 0.995, 0.96], sat: 1.03, window: ['#ffd9a0', 0.92], bloom: 1.1, top: [0.08, 0.045, 0.05], haze: [0, 0, 0], floor: 0.3, farDim: 1, farTint: '#ffffff', flood: 1 },
};
LANDS['promise'] ||= { ...LANDS.hub }; LANDS['revue'] ||= { ...LANDS.revue }; LANDS['market'] ||= { ...LANDS.revue }; LANDS['cyber'] ||= { ...LANDS.circuit }; LANDS['circuit'] ||= { ...LANDS.circuit }; LANDS['hexwood'] ||= { ...LANDS.hexwood }; LANDS['frost'] ||= { ...LANDS.lagoon }; LANDS['garden'] ||= { ...LANDS.hexwood }; LANDS['lagoon'] ||= { ...LANDS.lagoon }; LANDS['court'] ||= { ...LANDS.court }; LANDS['arrival'] ||= { ...LANDS.hub };
const ORDER = ["promise", "revue", "market", "cyber", "circuit", "hexwood", "frost", "garden", "lagoon", "court", "arrival"];
const NEUTRAL = { lift: [0, 0, 0], gain: [1, 1, 1], sat: 1, bloom: 1 };
const tintC = new THREE.Color();

export function createAtmosphere(ctx) {
  const { w, h, x0, z0, cell } = GRID;
  const B = ctx.world.bounds;
  // weight of each land per cell, blurred
  const weights = ORDER.map(() => new Float32Array(w * h));
  for (let j = 0; j < h; j++) {
    for (let i = 0; i < w; i++) {
      const p = { x: Math.max(B.x0 + 0.5, Math.min(B.x1 - 0.5, x0 + (i + 0.5) * cell)), z: Math.max(B.z0 + 0.5, Math.min(B.z1 - 0.5, z0 + (j + 0.5) * cell)) };
      const k = ORDER.indexOf(ctx.world.zoneAt(p));
      if (k >= 0) weights[k][j * w + i] = 1;
    }
  }
  const tmp = new Float32Array(w * h);
  for (const a of weights) {
    for (let pass = 0; pass < 3; pass++) {
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
        let s = 0, n = 0;
        for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
          const ii = i + di, jj = j + dj;
          if (ii < 0 || jj < 0 || ii >= w || jj >= h) continue;
          s += a[jj * w + ii]; n++;
        }
        tmp[j * w + i] = s / n;
      }
      a.set(tmp);
    }
  }
  const half = THREE.DataUtils.toHalfFloat;
  const ambData = new Uint16Array(w * 3 * h * 4), fogData = new Uint16Array(w * h * 4), groundData = new Uint16Array(w * h * 4);
  const tex = (data, cols = 1) => {
    const t = new THREE.DataTexture(data, w * cols, h, THREE.RGBAFormat, THREE.HalfFloatType);
    t.minFilter = t.magFilter = THREE.LinearFilter;
    return t;
  };
  // ambTex: three pictures side by side (ambient | top fill, floor | haze), read by core/lighting.js
  const ambTex = tex(ambData, 3), fogTex = tex(fogData), groundTex = tex(groundData);
  function bake() {
    for (let k = 0; k < w * h; k++) {
      const a = [0, 0, 0, 0], f = [0, 0, 0, 0], g = [0, 0, 0, 0], tp = [0, 0, 0, 0], hz = [0, 0, 0, 0];
      let sum = 0;
      ORDER.forEach((z, n) => {
        const wt = weights[n][k], L = LANDS[z];
        sum += wt;
        for (let c = 0; c < 3; c++) { a[c] += L.ambient[c] * wt; f[c] += L.fog[c] * wt; g[c] += L.ground[c] * wt; }
        a[3] += L.below * wt; f[3] += L.fogDensity * wt;
        if (L.top) for (let c = 0; c < 3; c++) tp[c] += L.top[c] * wt;
        if (L.haze) for (let c = 0; c < 3; c++) hz[c] += L.haze[c] * wt;
        tp[3] += (L.floor || 0) * wt;
        hz[3] += (L.night ?? 1) * wt;
      });
      const rest = Math.max(0, 1 - sum);
      hz[3] += rest;
      for (let c = 0; c < 4; c++) {
        const row = Math.floor(k / w), colm = k % w, o = (row * w * 3 + colm) * 4 + c;
        ambData[o] = half(a[c]);
        ambData[o + w * 4] = half(tp[c]);
        ambData[o + w * 8] = half(hz[c]);
        fogData[k * 4 + c] = half(f[c] + rest);
        groundData[k * 4 + c] = half(g[c] + rest);
      }
    }
    ambTex.needsUpdate = true;
    fogTex.needsUpdate = true;
    groundTex.needsUpdate = true;
  }
  bake();

  const cur = { lift: new THREE.Vector3(), gain: new THREE.Vector3(1, 1, 1), sat: 1, bloom: 1, far: new THREE.Color(1, 1, 1), flood: 1 };
  const wAt = new Float32Array(ORDER.length);
  function sample(x, z) {
    const u = Math.max(0, Math.min(w - 1.001, (x - x0) / cell - 0.5)), v = Math.max(0, Math.min(h - 1.001, (z - z0) / cell - 0.5));
    const i = Math.floor(u), j = Math.floor(v), fu = u - i, fv = v - j;
    for (let n = 0; n < ORDER.length; n++) {
      const a = weights[n];
      wAt[n] = (a[j * w + i] * (1 - fu) + a[j * w + i + 1] * fu) * (1 - fv) + (a[(j + 1) * w + i] * (1 - fu) + a[(j + 1) * w + i + 1] * fu) * fv;
    }
    return wAt;
  }

  const api = {
    LANDS, ambTex, fogTex, groundTex, weights: wAt, bake, current: cur,
    /** Blend the grade towards the land under the camera; high above the park it relaxes to neutral. */
    update(dt, camera) {
      const p = camera.position;
      const wt = sample(p.x, p.z);
      const up = Math.min(1, Math.max(0, (p.y - ctx.world.ground(p.x, p.z) - 30) / 40));
      const lift = [0, 0, 0], gain = [0, 0, 0];
      let sat = 0, bloom = 0, sum = 0, flood = 0;
      const far = [0, 0, 0];
      ORDER.forEach((z, n) => {
        const L = LANDS[z], k = wt[n] * (1 - up);
        sum += k;
        for (let c = 0; c < 3; c++) { lift[c] += L.lift[c] * k; gain[c] += L.gain[c] * k; }
        sat += L.sat * k; bloom += L.bloom * k;
        // what the neighbours look like from here (from the air: as they are)
        tintC.set(L.farTint || '#ffffff');
        tintC.multiplyScalar((L.farDim ?? 1) / Math.max(tintC.r, tintC.g, tintC.b, 1e-3)); // the tint's hue at full strength, times the dim
        far[0] += tintC.r * k; far[1] += tintC.g * k; far[2] += tintC.b * k;
        flood += (L.flood ?? 1) * k;
      });
      const rest = Math.max(0, 1 - sum);
      for (let c = 0; c < 3; c++) gain[c] += NEUTRAL.gain[c] * rest;
      sat += rest; bloom += rest; flood += rest;
      for (let c = 0; c < 3; c++) far[c] += rest;
      const a = 1 - Math.exp(-dt * 2.5);
      cur.lift.x += (lift[0] - cur.lift.x) * a; cur.lift.y += (lift[1] - cur.lift.y) * a; cur.lift.z += (lift[2] - cur.lift.z) * a;
      cur.gain.x += (gain[0] - cur.gain.x) * a; cur.gain.y += (gain[1] - cur.gain.y) * a; cur.gain.z += (gain[2] - cur.gain.z) * a;
      cur.sat += (sat - cur.sat) * a;
      cur.bloom += (bloom - cur.bloom) * a;
      cur.far.r += (far[0] - cur.far.r) * a; cur.far.g += (far[1] - cur.far.g) * a; cur.far.b += (far[2] - cur.far.b) * a;
      cur.flood += (flood - cur.flood) * a;
    },
  };
  return api;
}
