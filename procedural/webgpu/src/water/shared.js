// Shared by everything wet: the quality tiers, the per-land styles, one tileable noise texture and the GLSL
// that turns it into a moving surface. docs/water/RESEARCH.md says why it is built this way.
import * as THREE from 'three';
import { GRID } from '../core/lighting.js';

export { MOON_DIR } from '../core/lighting.js';
export const MAX_LIGHTS = 12;
export const PARK = { x0: GRID.x0, z0: GRID.z0, w: GRID.w * GRID.cell, h: GRID.h * GRID.cell };

/**
 * What each quality preset (modules/post.js, key G) buys.
 * lights: mirrored lantern streaks per sheet. ripples: size of the ring target (0 = no pass). glow: the park
 * glow map lights the cliffs and quays. layers: shells of a waterfall. mist: particles per fall (x its size).
 * life: jellyfish and lily lights. bed: size limit of a sheet's baked bed picture.
 */
export const TIERS = {
  low: { q: 0, lights: 4, ripples: 0, glow: 0, layers: 1, mist: 0, life: 0, bed: 256 },
  medium: { q: 1, lights: 10, ripples: 256, glow: 1, layers: 2, mist: 0.6, life: 1, bed: 512 },
  high: { q: 2, lights: 16, ripples: 512, glow: 1, layers: 3, mist: 1, life: 1, bed: 1024 },
};

// shallow / mid / deep colours of the lit water column, the accent everything nearby is lit with, how strongly
// it glows, wave height (1 = open lagoon), slope spread of the mirror streaks, how much the surroundings shut
// out the sky, extra strength of mirrored lamps.
export const STYLES = {
  lagoon: { shallow: '#8dffe6', mid: '#0fe0cc', deep: '#087a9c', accent: '#27f0d6', foam: '#e6fff8', glow: 1.15, wave: 1, sigma: 0.055, enclosure: 0.92, mirror: 1.15, fresnel: 0.5 },
  canal: { shallow: '#74e6dc', mid: '#149aa8', deep: '#082c50', accent: '#2ccfe0', foam: '#dff6ff', glow: 0.85, wave: 0.55, sigma: 0.042, enclosure: 0.8, mirror: 1.25 },
  pool: { shallow: '#8ff0ea', mid: '#1fb0c2', deep: '#0c3a68', accent: '#49e0e8', foam: '#fff6e0', glow: 0.7, wave: 0.3, sigma: 0.032, enclosure: 0.35, mirror: 1.7 },
  poison: { shallow: '#d8ff7a', mid: '#5cf03c', deep: '#0c5a28', accent: '#7dff3a', foam: '#f3ffe9', glow: 1.15, wave: 0.45, sigma: 0.045, enclosure: 0.9, mirror: 0.8 },
  fountain: { shallow: '#c8f6ff', mid: '#45cbe6', deep: '#125f96', accent: '#7fe4ff', foam: '#ffffff', glow: 0.8, wave: 0.7, sigma: 0.05, enclosure: 0.3, mirror: 1.3 },
  neon: { shallow: '#ff9ae6', mid: '#b23cff', deep: '#2a0a5c', accent: '#e052ff', foam: '#ffe0ff', glow: 0.9, wave: 0.5, sigma: 0.05, enclosure: 0.6, mirror: 1.5 },
  moat: { shallow: '#5fb8c8', mid: '#16607c', deep: '#061c3a', accent: '#2b9fc0', foam: '#d8ecff', glow: 0.3, wave: 0.7, sigma: 0.07, enclosure: 0.6, mirror: 1.3 },
  lilac: { shallow: '#efe4ff', mid: '#b79cf2', deep: '#34246e', accent: '#cdb6ff', foam: '#f7f1ff', glow: 0.7, wave: 0.5, sigma: 0.05, enclosure: 0.7, mirror: 1 },
  moon: { shallow: '#cfe4ff', mid: '#6f9cf0', deep: '#1a2a78', accent: '#a8c4ff', foam: '#ffffff', glow: 0.55, wave: 0.8, sigma: 0.07, enclosure: 0.3, mirror: 1 },
};
const ZONE_STYLE = { lagoon: 'lagoon', hexwood: 'poison', court: 'pool', hub: 'canal', circuit: 'neon', revue: 'pool' };

/** The style of a mark: props.style, else the land's own; props.tint replaces the accent, props.glow scales it. */
export function styleOf(zone, props = {}, fallback) {
  const name = STYLES[props.style] ? props.style : (fallback && STYLES[fallback] ? fallback : ZONE_STYLE[zone] || 'canal');
  const s = { ...STYLES[name], name };
  const out = { name, wave: props.wave ?? s.wave, sigma: s.sigma, enclosure: s.enclosure, mirror: s.mirror, fresnel: s.fresnel ?? 1 };
  for (const k of ['shallow', 'mid', 'deep', 'accent', 'foam']) out[k] = new THREE.Color(s[k]);
  if (props.tint) {
    const t = new THREE.Color(props.tint);
    out.accent.copy(t);
    out.mid.lerp(t, 0.7);
    out.shallow.lerp(t.clone().lerp(new THREE.Color(1, 1, 1), 0.45), 0.7);
    out.deep.lerp(t.clone().multiplyScalar(0.25), 0.5);
  }
  out.glow = s.glow * (props.glow ?? 1);
  return out;
}

// ---------------------------------------------------------------- the noise texture
// 256 px, tiles. RG = slope of a soft height field (0.5 = flat), B = caustic web (cell borders), A = foam cells.
const hash = (x, y, s = 0) => {
  let h = (x * 374761393 + y * 668265263 + s * 1442695041) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};
const mod = (a, n) => ((a % n) + n) % n;
function vnoise(u, v, n, seed) {
  const x = u * n, y = v * n, ix = Math.floor(x), iy = Math.floor(y);
  let fx = x - ix, fy = y - iy;
  fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10);
  fy = fy * fy * fy * (fy * (fy * 6 - 15) + 10);
  const x0 = mod(ix, n), x1 = mod(ix + 1, n), y0 = mod(iy, n), y1 = mod(iy + 1, n);
  const a = hash(x0, y0, seed), b = hash(x1, y0, seed), c = hash(x0, y1, seed), d = hash(x1, y1, seed);
  return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}
function fbm(u, v, n, seed, oct) {
  let s = 0, a = 0.5, t = 0;
  for (let i = 0; i < oct; i++) { s += a * vnoise(u, v, n << i, seed + i); t += a; a *= 0.5; }
  return s / t;
}
// distance to the nearest and second nearest of n x n jittered points, wrapping
function cells(u, v, n, seed) {
  const x = u * n, y = v * n, ix = Math.floor(x), iy = Math.floor(y);
  let f1 = 9, f2 = 9;
  for (let j = -1; j <= 1; j++) {
    for (let i = -1; i <= 1; i++) {
      const cx = ix + i, cy = iy + j, mx = mod(cx, n), my = mod(cy, n);
      const d = Math.hypot(cx + hash(mx, my, seed) - x, cy + hash(mx, my, seed + 1) - y);
      if (d < f1) { f2 = f1; f1 = d; } else if (d < f2) f2 = d;
    }
  }
  return [f1, f2];
}

function noiseTexture() {
  const N = 256;
  const h = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) h[y * N + x] = fbm(x / N, y / N, 4, 11, 5);
  const data = new Uint8Array(N * N * 4);
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      const i = (y * N + x) * 4, u = x / N, v = y / N;
      const dx = (h[y * N + mod(x + 1, N)] - h[y * N + mod(x - 1, N)]) * 9;
      const dy = (h[mod(y + 1, N) * N + x] - h[mod(y - 1, N) * N + x]) * 9;
      data[i] = Math.max(0, Math.min(255, 127.5 + dx * 127.5));
      data[i + 1] = Math.max(0, Math.min(255, 127.5 + dy * 127.5));
      // light gathers along the borders of the cells of a warped lattice: thin bright lines, dark pools
      const wu = u + (vnoise(u, v, 6, 31) - 0.5) * 0.09, wv = v + (vnoise(u, v, 6, 32) - 0.5) * 0.09;
      const [f1, f2] = cells(wu, wv, 7, 41);
      const edge = Math.max(0, 1 - (f2 - f1) / 0.42);
      data[i + 2] = Math.min(255, (Math.pow(edge, 3.2) * 0.92 + Math.pow(1 - Math.min(1, f1 * 1.3), 2) * 0.08) * 255);
      // foam: small bubbles (cells) broken up by a larger cloud
      const [b1] = cells(u, v, 34, 51);
      const cloud = fbm(u, v, 6, 61, 4);
      data[i + 3] = Math.min(255, Math.max(0, (1 - b1 * 1.15) * 0.55 + cloud * 0.6 - 0.08) * 255);
    }
  }
  const t = new THREE.DataTexture(data, N, N, THREE.RGBAFormat);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

const black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
black.needsUpdate = true;

/** Uniforms every water shader (and the resolve pass, and the lit materials of the land) shares. */
export const shared = {
  uWTime: { value: 0 },
  tWNoise: { value: black },
  // rings and foam stamped around the camera: rg slope, b foam. uWRipple = centre x, z, 1 / size, on
  tWRipple: { value: black },
  uWRipple: { value: new THREE.Vector4(0, 0, 1 / 64, 0) },
  // the park from above: rgb = colour and strength of the water's glow near here, a = its surface height
  tWGlow: { value: black },
  // x strength of the glow on the land (0 = off, no lookup), y caustics on walls, z wave height used by the
  // screen-space reflections
  uWGlow: { value: new THREE.Vector4(0, 1, 0.6, 0) },
  uWPark: { value: new THREE.Vector4(PARK.x0, PARK.z0, 1 / PARK.w, 1 / PARK.h) },
};
export const blackTexture = black;
export function ensureNoise() {
  if (shared.tWNoise.value === black) shared.tWNoise.value = noiseTexture();
  return shared.tWNoise.value;
}

// ---------------------------------------------------------------- GLSL
/** Slope (dh/dx, dh/dz) of the moving surface at a world position: three scales of the noise, turned against
 * each other so the tiling never lines up, plus the stamped rings. */
// declared once however many chunks end up in one shader
export const NOISE_PARS = /* glsl */`
#ifndef NK_W_NOISE
#define NK_W_NOISE
uniform sampler2D tWNoise; uniform float uWTime;
#endif
`;
export const WAVES = /* glsl */`
${NOISE_PARS}
#ifndef NK_W_WAVES
#define NK_W_WAVES
uniform sampler2D tWRipple; uniform vec4 uWRipple;
vec4 nkRipple(vec2 p) {
  vec2 q = (p - uWRipple.xy) * uWRipple.z;
  vec2 e = smoothstep(vec2(0.5), vec2(0.44), abs(q));
  return uWRipple.w > 0.5 ? texture2D(tWRipple, q + 0.5) * e.x * e.y : vec4(0.0);
}
vec2 nkWaveSlope(vec2 p, float amp, float dist) {
  float t = uWTime;
  // big slow swell, the chop that carries the glitter, fine detail that fades with distance
  vec2 a = texture2D(tWNoise, p * 0.037 + vec2(t * 0.009, t * 0.006)).rg - 0.5;
  vec2 pb = vec2(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8);
  vec2 b = texture2D(tWNoise, pb * 0.113 + vec2(-t * 0.021, t * 0.014)).rg - 0.5;
  b = vec2(b.x * 0.8 + b.y * 0.6, -b.x * 0.6 + b.y * 0.8);
  vec2 pc = vec2(p.x * 0.28 + p.y * 0.96, -p.x * 0.96 + p.y * 0.28);
  vec2 c = texture2D(tWNoise, pc * 0.31 + vec2(t * 0.043, -t * 0.036)).rg - 0.5;
  c = vec2(c.x * 0.28 - c.y * 0.96, c.x * 0.96 + c.y * 0.28);
  float fine = 1.0 / (1.0 + dist * 0.03);
  return (a * 0.9 + b * 0.7 + c * 0.45 * fine) * amp;
}
#endif
`;

/** The twilight sky as the water sees it (modules/sky.js without stars and cloud) and the moon. */
export const SKY = /* glsl */`
#ifndef NK_W_SKY
#define NK_W_SKY
vec3 nkSky(vec3 d) {
  float h = max(d.y, 0.0);
  vec3 col = mix(vec3(0.52, 0.14, 0.33), vec3(0.14, 0.055, 0.28), smoothstep(0.0, 0.2, h));
  col = mix(col, vec3(0.036, 0.028, 0.165), smoothstep(0.14, 0.52, h));
  col = mix(col, vec3(0.007, 0.007, 0.052), smoothstep(0.48, 1.0, h));
  float west = max(0.0, dot(normalize(d.xz + 1e-5), vec2(-0.93, 0.36)));
  col += vec3(0.85, 0.30, 0.12) * pow(west, 3.0) * exp(-h * 9.0);
  return col;
}
#endif
`;
