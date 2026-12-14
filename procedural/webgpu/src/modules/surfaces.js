// Procedural canvas textures applied by material NAME and wet cobbles. Water and waterfalls: web/src/water.
// Other modules may call ctx.surfaces.apply(object3d) or ctx.surfaces.material(name).
import * as THREE from 'three';
import {
  float, vec2, vec3, color, texture, positionWorld, normalWorld,
  mix, smoothstep, abs, min, max, floor, fract, sin, dot, exp, select,
} from 'three/tsl';
import { applyNocturneLightNode } from '../core/lighting.js';
import { upgradeWater, upgradeWaterfall } from '../water/legacy.js';

// mirrors blender/scripts/nk.py: name: [colour, roughness, metalness, emissive, strength, alpha]
const PALETTE = {
  cobble: ['#6d5f7a', 0.35, 0, null, 0, 1],
  plaza_stone: ['#b9a7a0', 0.3, 0, null, 0, 1],
  marble: ['#efe6dc', 0.18, 0, null, 0, 1],
  marble_dark: ['#3b2a4a', 0.18, 0.1, null, 0, 1],
  gold: ['#e6b455', 0.25, 1, null, 0, 1],
  iron: ['#1b1624', 0.45, 0.8, null, 0, 1],
  steel_pink: ['#e0448f', 0.3, 0.7, null, 0, 1],
  chrome: ['#cfd0e8', 0.12, 1, null, 0, 1],
  stone_gothic: ['#4a3f55', 0.85, 0, null, 0, 1],
  stone_castle: ['#d8c7d6', 0.7, 0, null, 0, 1],
  brick: ['#7a4150', 0.85, 0, null, 0, 1],
  plaster: ['#e7c9b3', 0.8, 0, null, 0, 1],
  wood: ['#6b4430', 0.6, 0, null, 0, 1],
  wood_dark: ['#35221c', 0.55, 0, null, 0, 1],
  velvet_red: ['#8d1530', 0.9, 0, null, 0, 1],
  velvet_purple: ['#4b1d6b', 0.9, 0, null, 0, 1],
  velvet_pink: ['#d2457f', 0.9, 0, null, 0, 1],
  cloth_white: ['#f4eee6', 0.85, 0, null, 0, 1],
  cloth_teal: ['#17727a', 0.85, 0, null, 0, 1],
  roof_blue: ['#34306e', 0.45, 0.2, null, 0, 1],
  roof_purple: ['#42215c', 0.5, 0.2, null, 0, 1],
  roof_red: ['#6e1c2c', 0.55, 0, null, 0, 1],
  leaf: ['#2f5c3c', 0.8, 0, null, 0, 1],
  blossom_pink: ['#f29ac6', 0.8, 0, '#f29ac6', 0.12, 1],
  wisteria: ['#9a6ad6', 0.8, 0, '#9a6ad6', 0.12, 1],
  grass: ['#25402f', 0.95, 0, null, 0, 1],
  sand: ['#c9a87c', 0.95, 0, null, 0, 1],
  rock: ['#7c7384', 0.9, 0, null, 0, 1],
  water: ['#18b4c8', 0.05, 0.1, '#0a5d6e', 0.5, 0.82],
  waterfall: ['#bfeaff', 0.1, 0, '#7fd4ff', 0.8, 0.7],
  glass: ['#ffd9a0', 0.08, 0, '#ffb860', 0.6, 0.55],
  window_warm: ['#ffd28a', 0.4, 0, '#ffb45a', 3, 1],
  window_violet: ['#c79aff', 0.4, 0, '#9d5cff', 2.5, 1],
  bulb: ['#fff0c8', 0.4, 0, '#ffcf6e', 7, 1],
  neon_pink: ['#ff4fb4', 0.4, 0, '#ff2e9e', 5, 1],
  neon_cyan: ['#69f0ff', 0.4, 0, '#22e0ff', 4.5, 1],
  neon_violet: ['#b06bff', 0.4, 0, '#8b3dff', 5, 1],
  neon_gold: ['#ffcf5a', 0.4, 0, '#ffb020', 4, 1],
  black: ['#0b0910', 0.6, 0, null, 0, 1],
  candy_white: ['#fdf6f0', 0.35, 0, null, 0, 1],
  candy_red: ['#d6203f', 0.3, 0, null, 0, 1],
  candy_mint: ['#8fe3c2', 0.35, 0, null, 0, 1],
  plush_black: ['#17131d', 0.95, 0, null, 0, 1],
  plush_pink: ['#f2a0c0', 0.95, 0, null, 0, 1],
  skin_guest: ['#b98a74', 0.8, 0, null, 0, 1],
};

// ---------------------------------------------------------------- tileable noise
const hash = (x, y, s = 0) => {
  let h = (x * 374761393 + y * 668265263 + s * 1442695041) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};
const mod = (a, n) => ((a % n) + n) % n;
function vnoise(u, v, nx, ny = nx, seed = 0) {
  const x = u * nx, y = v * ny, ix = Math.floor(x), iy = Math.floor(y);
  let fx = x - ix, fy = y - iy;
  fx = fx * fx * (3 - 2 * fx);
  fy = fy * fy * (3 - 2 * fy);
  const x0 = mod(ix, nx), x1 = mod(ix + 1, nx), y0 = mod(iy, ny), y1 = mod(iy + 1, ny);
  const a = hash(x0, y0, seed), b = hash(x1, y0, seed), c = hash(x0, y1, seed), d = hash(x1, y1, seed);
  return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}
const fbm = (u, v, n, seed = 0, oct = 4) => {
  let s = 0, a = 0.5;
  for (let i = 0; i < oct; i++) { s += a * vnoise(u, v, n << i, n << i, seed + i); a *= 0.5; }
  return s / (1 - Math.pow(0.5, oct));
};
const smooth = (a, b, x) => {
  const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const rgb = (hex) => [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)];

function dataTexture(size, data, srgb) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  c.getContext('2d').putImageData(new ImageData(data, size, size), 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// paint(u, v, out) fills out = [r, g, b, height 0..1, roughness 0..1]
function bake(size, tile, paint, { bump = 0, rough = false } = {}) {
  const albedo = new Uint8ClampedArray(size * size * 4);
  const heights = new Float32Array(size * size);
  const roughData = rough ? new Uint8ClampedArray(size * size * 4) : null;
  const out = [0, 0, 0, 0, 0.5];
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = y * size + x;
      paint(x / size, y / size, out);
      albedo[i * 4] = out[0];
      albedo[i * 4 + 1] = out[1];
      albedo[i * 4 + 2] = out[2];
      albedo[i * 4 + 3] = 255;
      heights[i] = out[3];
      if (rough) {
        roughData[i * 4] = roughData[i * 4 + 1] = roughData[i * 4 + 2] = out[4] * 255;
        roughData[i * 4 + 3] = 255;
      }
    }
  }
  const maps = { map: dataTexture(size, albedo, true) };
  if (rough) maps.roughnessMap = dataTexture(size, roughData, false);
  if (bump) {
    const n = new Uint8ClampedArray(size * size * 4);
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const i = y * size + x;
        const dx = (heights[y * size + mod(x + 1, size)] - heights[y * size + mod(x - 1, size)]) * bump;
        // the canvas is flipped on upload, so +v points up the canvas
        const dy = (heights[mod(y - 1, size) * size + x] - heights[mod(y + 1, size) * size + x]) * bump;
        const len = Math.hypot(dx, dy, 1);
        n[i * 4] = (-dx / len) * 127.5 + 127.5;
        n[i * 4 + 1] = (-dy / len) * 127.5 + 127.5;
        n[i * 4 + 2] = (1 / len) * 127.5 + 127.5;
        n[i * 4 + 3] = 255;
      }
    }
    maps.normalMap = dataTexture(size, n, false);
  }
  for (const t of Object.values(maps)) t.repeat.set(1 / tile, 1 / tile);
  return maps;
}

const paintColor = (out, c, k) => { out[0] = c[0] * k; out[1] = c[1] * k; out[2] = c[2] * k; };

function cobbleMaps(hex, cells, tile) {
  const base = rgb(hex);
  return bake(512, tile, (u, v, out) => {
    const wu = u + (vnoise(u, v, 24, 24, 3) - 0.5) * 0.018;
    const wv = v + (vnoise(u, v, 24, 24, 4) - 0.5) * 0.018;
    const px = wu * cells, py = wv * cells, ix = Math.floor(px), iy = Math.floor(py);
    let f1 = 9, f2 = 9, id = 0;
    for (let j = -1; j <= 1; j++) {
      for (let i = -1; i <= 1; i++) {
        const cx = ix + i, cy = iy + j, mx = mod(cx, cells), my = mod(cy, cells);
        const d = Math.hypot(cx + 0.15 + 0.7 * hash(mx, my, 1) - px, cy + 0.15 + 0.7 * hash(mx, my, 2) - py);
        if (d < f1) { f2 = f1; f1 = d; id = hash(mx, my, 5); } else if (d < f2) f2 = d;
      }
    }
    const edge = f2 - f1;
    const stone = smooth(0.03, 0.17, edge);
    const grain = fbm(u, v, 32, 9, 3);
    const warm = id > 0.72 ? 1.12 : 1;
    const k = (0.4 + 0.6 * stone) * (0.72 + 0.55 * id) * (0.82 + 0.36 * grain);
    out[0] = base[0] * k * warm;
    out[1] = base[1] * k;
    out[2] = base[2] * k * (id > 0.72 ? 0.94 : 1.04);
    out[3] = stone * (0.75 + 0.25 * smooth(0.0, 0.5, edge)) + grain * 0.12;
    out[4] = 0.07 + stone * (0.2 + 0.3 * grain);
  }, { bump: 5, rough: true });
}

// rows of staggered blocks
function blockMaps(hex, { cols, rows, tile, joint = 0.012, vary = 0.25, rough = null, bump = 3, size = 512 }) {
  const base = rgb(hex);
  return bake(size, tile, (u, v, out) => {
    const row = Math.floor(v * rows);
    const x = u * cols + (row % 2) * 0.5;
    const col = mod(Math.floor(x), cols);
    const fx = x - Math.floor(x), fy = v * rows - row;
    const e = Math.min(Math.min(fx, 1 - fx) / cols, Math.min(fy, 1 - fy) / rows);
    const face = smooth(joint * 0.25, joint, e);
    const id = hash(col, row, 7), grain = fbm(u, v, 16, 2, 5);
    paintColor(out, base, (0.52 + 0.48 * face) * (1 - vary / 2 + vary * id) * (0.8 + 0.4 * grain));
    out[3] = face * 0.8 + grain * 0.35;
    out[4] = rough === null ? 0.8 : 0.08 + face * (rough + 0.15 * grain);
  }, { bump, rough: rough !== null });
}

function marbleMaps(hex, veinHex, seamed) {
  const base = rgb(hex), vein = rgb(veinHex);
  return bake(512, 4, (u, v, out) => {
    const w = fbm(u, v, 5, 21, 5);
    const a = Math.pow(1 - Math.abs(Math.sin((u * 2 + v + w * 2.6) * Math.PI)), 14);
    const b = Math.pow(1 - Math.abs(Math.sin((u - v * 2 + fbm(u, v, 7, 31, 5) * 3.2) * Math.PI)), 28);
    const k = Math.min(1, a * 0.75 + b * 0.5) * (0.35 + 0.65 * fbm(u, v, 9, 41, 3));
    const cloud = 0.92 + 0.16 * fbm(u, v, 4, 51, 4);
    const seam = seamed && (mod(u * 2, 1) < 0.006 || mod(v * 2, 1) < 0.006) ? 0.68 : 1;
    for (let i = 0; i < 3; i++) out[i] = (base[i] * (1 - k) + vein[i] * k) * cloud * seam;
  });
}

function plankMaps(hex) {
  const base = rgb(hex);
  return bake(512, 2, (u, v, out) => {
    const p = Math.floor(u * 10), f = u * 10 - p;
    const grain = vnoise(u, v + hash(p, 0, 3), 160, 6, 8) * 0.6 + vnoise(u, v, 60, 12, 9) * 0.4;
    const gap = smooth(0.0, 0.06, Math.min(f, 1 - f));
    paintColor(out, base, (0.45 + 0.55 * gap) * (0.78 + 0.4 * hash(p, 1, 3)) * (0.72 + 0.56 * grain));
    out[3] = gap + grain * 0.25;
  }, { bump: 2 });
}

function shingleMaps(hex) {
  const base = rgb(hex);
  return bake(256, 1.6, (u, v, out) => {
    const rows = 7, cols = 8;
    let y = v * rows;
    let row = Math.floor(y);
    let x = u * cols + (row % 2) * 0.5;
    const fx = x - Math.floor(x) - 0.5;
    let fy = y - row;
    // scalloped lower edge: v grows upward
    const edge = 0.35 * (1 - Math.sqrt(Math.max(0, 1 - 4 * fx * fx)));
    if (fy < edge) { row -= 1; fy += 1; x += 0.5; }
    const id = hash(mod(Math.floor(x), cols), mod(row, rows), 4);
    const shade = 0.55 + 0.55 * smooth(0, 1.1, 1.2 - fy) + (id - 0.5) * 0.35;
    paintColor(out, base, shade * (0.85 + 0.3 * fbm(u, v, 24, 6, 3)));
    out[3] = 1 - fy * 0.8;
  }, { bump: 3.5 });
}

function mottleMaps(hex, { n = 6, amount = 0.3, tile = 3, bump = 1.5, speckle = 0, size = 256 }) {
  const base = rgb(hex);
  return bake(size, tile, (u, v, out) => {
    const a = fbm(u, v, n, 12, 5), b = vnoise(u, v, size / 2, size / 2, 13);
    paintColor(out, base, 1 - amount / 2 + amount * a + (b - 0.5) * speckle);
    out[3] = a + b * 0.15;
  }, { bump });
}

function velvetMaps(hex) {
  const base = rgb(hex);
  return bake(256, 1.1, (u, v, out) => {
    const fold = Math.sin(u * Math.PI * 8 + vnoise(u, v, 3, 3, 15) * 4);
    const nap = vnoise(u, v, 128, 128, 16);
    paintColor(out, base, 0.86 + fold * 0.2 + (nap - 0.5) * 0.28);
    out[3] = fold * 0.5 + 0.5 + nap * 0.06;
  }, { bump: 2.2 });
}

// clumps of leaves or blossom
function foliageTexture(hex, light, tile) {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  const base = rgb(hex), hi = rgb(light);
  g.fillStyle = `rgb(${base.map((x) => x * 0.45).join(',')})`;
  g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 1500; i++) {
    const t = hash(i, 1, 2), x = hash(i, 3, 4) * 256, y = hash(i, 5, 6) * 256;
    const col = base.map((b, k) => b + (hi[k] - b) * t * t);
    g.fillStyle = `rgb(${col.join(',')})`;
    for (const ox of [-256, 0, 256]) {
      for (const oy of [-256, 0, 256]) {
        if (x + ox < -10 || x + ox > 266 || y + oy < -10 || y + oy > 266) continue;
        g.beginPath();
        g.ellipse(x + ox, y + oy, 6.5, 3.4, hash(i, 7, 8) * 6.3, 0, 7);
        g.fill();
      }
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.repeat.set(1 / tile, 1 / tile);
  return t;
}

// leaded lights with warm life behind them
function windowTexture(glow, deep) {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = deep;
  g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 4; i++) {
    for (let j = 0; j < 3; j++) {
      const x = i * 64, y = j * 85.33;
      const r = g.createRadialGradient(x + 32, y + 60, 4, x + 32, y + 45, 62);
      r.addColorStop(0, '#ffffff');
      r.addColorStop(0.45, glow);
      r.addColorStop(1, deep);
      g.globalAlpha = 0.45 + 0.55 * hash(i, j, 33);
      g.fillStyle = r;
      g.fillRect(x + 3, y + 3, 58, 79);
      g.globalAlpha = 1;
      g.strokeStyle = 'rgba(30,10,20,0.8)';
      g.lineWidth = 1.6;
      g.beginPath();
      g.moveTo(x + 32, y + 3);
      g.lineTo(x + 61, y + 43);
      g.lineTo(x + 32, y + 82);
      g.lineTo(x + 3, y + 43);
      g.closePath();
      g.stroke();
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.repeat.set(1 / 1.3, 1 / 1.7);
  return t;
}

// ---------------------------------------------------------------- TSL puddles & tonal drift
const uniforms = { uTime: { value: 0 }, uPuddle: { value: null } };
const puddleNodes = [];

// Puddles and broad tonal drift in world space via TSL (no WebGL onBeforeCompile)
function wet(mat, amount) {
  if (!mat?.isNodeMaterial) return;
  const pTex = uniforms.uPuddle.value || (uniforms.uPuddle.value = puddleNoise());
  const wp = positionWorld;
  const nkUp = smoothstep(float(0.7), float(0.95), normalWorld.y);
  const pNodeA = texture(pTex, wp.xz.div(float(37.0)));
  const pNodeB = texture(pTex, wp.xz.div(float(9.0)).add(float(0.37)));
  const pNodeC = texture(pTex, wp.xz.div(float(91.0)));
  puddleNodes.push(pNodeA, pNodeB, pNodeC);

  const nkPool = smoothstep(
    float(0.52),
    float(0.64),
    pNodeA.r.mul(float(0.65)).add(pNodeB.r.mul(float(0.35))),
  ).mul(nkUp).mul(float(amount));

  const baseRough = mat.roughnessMap ? texture(mat.roughnessMap).g.mul(float(mat.roughness)) : float(mat.roughness);
  mat.roughnessNode = mix(baseRough, float(0.035), nkPool);

  const baseCol = mat.map ? texture(mat.map).rgb.mul(color(mat.color)) : color(mat.color);
  const drift = float(0.82).add(float(0.36).mul(pNodeC.r));
  mat.colorNode = baseCol.mul(mix(float(1.0), float(0.55), nkPool)).mul(drift);
}

// ---------------------------------------------------------------- material library
const materials = new Map();
let textures = {};

const EMIT_SCALE = {
  bulb: 0.42, neon_pink: 0.45, neon_cyan: 0.42, neon_violet: 0.55, neon_gold: 0.42,
  window_warm: 0.34, window_violet: 0.40, glass: 0.75, water: 0.55, waterfall: 0.60,
  blossom_pink: 1.0, wisteria: 1.3,
};

function textureFor(name) {
  if (textures[name]) return textures[name];
  const p = PALETTE[name];
  if (!p) return null;
  const hex = p[0];
  let t = null;
  switch (name) {
    case 'cobble': t = cobbleMaps('#7d6b88', 13, 2.6); break;
    case 'plaza_stone': t = blockMaps('#8f7f86', { cols: 5, rows: 7, tile: 3.6, joint: 0.008, vary: 0.3, rough: 0.22, bump: 2 }); break;
    case 'marble': t = marbleMaps('#d6cac6', '#93807a', true); break;
    case 'marble_dark': t = marbleMaps(hex, '#c79a5c', true); break;
    case 'stone_gothic': t = blockMaps(hex, { cols: 3, rows: 6, tile: 2.4, joint: 0.011, vary: 0.45, bump: 4 }); break;
    case 'stone_castle': t = blockMaps(hex, { cols: 3, rows: 6, tile: 3, joint: 0.007, vary: 0.18, bump: 2 }); break;
    case 'brick': t = blockMaps(hex, { cols: 5, rows: 12, tile: 2, joint: 0.008, vary: 0.45, bump: 3 }); break;
    case 'plaster': t = mottleMaps(hex, { n: 5, amount: 0.26, speckle: 0.07, bump: 1.4 }); break;
    case 'wood': case 'wood_dark': t = plankMaps(hex); break;
    case 'velvet_red': case 'velvet_purple': case 'velvet_pink': case 'cloth_teal': t = velvetMaps(hex); break;
    case 'cloth_white': case 'plush_black': case 'plush_pink': t = mottleMaps(hex, { n: 40, amount: 0.16, speckle: 0.14, tile: 1, bump: 2 }); break;
    case 'roof_blue': case 'roof_purple': case 'roof_red': t = shingleMaps(hex); break;
    case 'leaf': t = { map: foliageTexture(hex, '#6ca862', 1.2) }; break;
    case 'blossom_pink': t = { map: foliageTexture(hex, '#ffe3f1', 0.9) }; break;
    case 'wisteria': t = { map: foliageTexture(hex, '#e2c8ff', 0.9) }; break;
    case 'grass': t = mottleMaps(hex, { n: 12, amount: 0.6, speckle: 0.45, tile: 3, bump: 3 }); break;
    case 'sand': t = mottleMaps(hex, { n: 6, amount: 0.25, speckle: 0.3, tile: 2.5, bump: 2 }); break;
    case 'rock': t = mottleMaps(hex, { n: 5, amount: 0.75, speckle: 0.15, tile: 3.5, bump: 7 }); break;
    default: t = null;
  }
  if (t) textures[name] = t;
  return t;
}

// The material library (web/src/materials, docs/materials/AUTHORING.md) owns the look of every surface it
// knows by name; what it does not know, or everything if it is missing or fails, is drawn as below.
let lib = null;
const swapped = new Set(); // meshes drawn with a library material (their own is kept in userData.nkmOld)
// the library's shader did not compile on this machine: every mesh gets back what the GLB (or the old code) gave it
function restore() {
  lib = null;
  for (const o of swapped) {
    const back = (m) => { const hit = o.userData.nkmOld?.find((p) => p[0] === m); return hit ? (legacy(baseName(hit[1]?.name)) || hit[1]) : m; };
    o.material = Array.isArray(o.material) ? o.material.map(back) : back(o.material);
    delete o.userData.nkWet;
  }
  swapped.clear();
  // meshes other modules made with ctx.surfaces.material(name): the same surface, flat
  const plain = new Map();
  sceneRef?.traverse((o) => {
    if (!o.isMesh) return;
    const back = (m) => {
      if (!m?.userData?.nkm) return m;
      if (!plain.has(m)) plain.set(m, legacy(m.name) || new THREE.MeshStandardNodeMaterial({ name: m.name, color: m.color, roughness: m.roughness, metalness: m.metalness }));
      return plain.get(m);
    };
    o.material = Array.isArray(o.material) ? o.material.map(back) : back(o.material);
  });
}
let sceneRef = null;
function fromLibrary(name, zone, old, local) {
  if (!lib) return null;
  try { return lib.resolve(name, zone, old, local); } catch (e) {
    console.warn('[surfaces] material library switched off', e);
    lib = null;
    return null;
  }
}

function material(name, zone = null) {
  const hit = fromLibrary(name, zone, null, false);
  return hit ? hit.material : legacy(name);
}

function legacy(name) {
  let m = materials.get(name);
  if (m) return m;
  const p = PALETTE[name];
  if (!p) return null;
  const [colorHex, rough, metal, emit, strength, alpha] = p;
  m = new THREE.MeshStandardNodeMaterial({ name, color: colorHex, roughness: rough, metalness: metal });
  if (emit) {
    m.emissive.set(emit);
    m.emissiveIntensity = strength * (EMIT_SCALE[name] ?? 1);
  }
  const maps = textureFor(name);
  if (maps) {
    Object.assign(m, maps);
    m.color.set('#ffffff'); // colour lives in the texture
    if (maps.roughnessMap) m.roughness = 1;
  }
  if (name === 'cobble') { wet(m, 1); m.envMapIntensity = 0.45; m.normalScale.set(0.9, 0.9); }
  if (name === 'plaza_stone') { wet(m, 0.8); m.envMapIntensity = 0.4; }
  if (name === 'marble') { wet(m, 0.18); m.envMapIntensity = 0.35; m.roughness = 0.32; }
  if (name === 'marble_dark') { wet(m, 0.4); m.envMapIntensity = 0.5; }
  if (name === 'gold') { m.envMapIntensity = 1.6; m.emissive.set('#3a2408'); m.emissiveIntensity = 0.55; }
  if (name === 'chrome' || name === 'steel_pink') m.envMapIntensity = 1.5;
  if (name === 'window_warm') {
    m.emissiveMap = windowTexture('#ffc169', '#7a3414');
    m.emissive.set('#ffffff');
    m.color.set('#5a3420');
  }
  if (name === 'window_violet') {
    m.emissiveMap = windowTexture('#b47cff', '#2c1060');
    m.emissive.set('#ffffff');
    m.color.set('#2c1c4a');
  }
  if (maps && (name === 'blossom_pink' || name === 'wisteria')) { m.emissive.set('#ffffff'); m.emissiveMap = maps.map; m.emissiveIntensity = 0.22; }
  if (alpha < 1) {
    m.transparent = true;
    m.opacity = alpha;
    m.depthWrite = false;
    m.side = THREE.DoubleSide;
  }
  if (name === 'water') { upgradeWater(m); m.color.set('#0f7f96'); m.depthWrite = true; m.opacity = 0.9; m.envMapIntensity = 0.7; }
  if (name === 'waterfall') upgradeWaterfall(m);
  if (name !== 'water' && name !== 'waterfall') {
    applyNocturneLightNode(m);
  }
  materials.set(name, m);
  return m;
}

const baseName = (n) => String(n || '').replace(/[._]\d{3}$/, '');

// far scenery is drawn as haze, so it sits back in the sky instead of reading as black cut-outs
const HAZE = { hub_hill_far: '#3a2466', hub_silhouette: '#2c1b52' };
function haze(name) {
  if (!materials.has(name)) materials.set(name, new THREE.MeshBasicMaterial({ name, color: HAZE[name] }));
  return materials.get(name);
}

const convertedCache = new WeakMap();
const WINDOW_AMBER = new THREE.Color('#ffb347');

// World-space TSL leaded-pane & warm interior room shader for GLB shop windows without an emissiveMap.
// Replaces flat blown-out yellow rectangles with crisp dark glazing bars, warm amber lamp pools,
// curtains, and per-bay lit/unlit variation (matching WebGL2 light/emissive.js WINDOW_FRAG).
function makeWindowEmissiveNode(emCol, strength) {
  const absN = abs(normalWorld);
  const faceUv = select(
    absN.x.greaterThan(absN.z),
    vec2(positionWorld.z, positionWorld.y),
    vec2(positionWorld.x, positionWorld.y),
  );
  const bayPos = faceUv.div(vec2(2.2, 3.0));
  const bayId = floor(bayPos);
  const bayF = fract(bayPos);

  const h1 = fract(sin(dot(bayId, vec2(127.1, 311.7))).mul(float(43758.5453)));
  const h2 = fract(sin(dot(bayId, vec2(269.5, 183.3))).mul(float(43758.5453)));
  const isOn = smoothstep(float(0.14), float(0.18), h1);

  // Leaded glazing bars / mullions (~0.55 m x 0.75 m panes)
  const paneF = fract(faceUv.div(vec2(0.55, 0.75)));
  const paneEdge = min(paneF, float(1.0).sub(paneF));
  const lead = smoothstep(float(0.03), float(0.095), min(paneEdge.x, paneEdge.y));

  // Warm interior lamp blob + vertical room depth gradient + occasional curtains
  const lampPos = vec2(float(0.30).add(float(0.40).mul(h2)), float(0.44));
  const ld = bayF.sub(lampPos);
  const blob = exp(dot(ld, ld).negate().mul(float(4.5)));
  const room = float(0.46).add(float(0.68).mul(blob)).mul(float(0.75).add(float(0.40).mul(bayF.y)));
  const sideDist = min(bayF.x, float(1.0).sub(bayF.x));
  const curtain = mix(
    float(1.0),
    float(0.48),
    smoothstep(float(0.50), float(0.55), h2).mul(smoothstep(float(0.28), float(0.16), sideDist)),
  );

  const tint = color(emCol).mul(mix(vec3(1.0, 1.0, 1.0), vec3(1.12, 0.82, 0.54), h2.mul(float(0.75))));
  const gain = min(float(strength).mul(room).mul(curtain), float(0.92));
  const lit = tint.mul(gain).mul(float(0.16).add(float(0.84).mul(lead)));
  const dim = tint.mul(float(0.035)).mul(lead);
  return mix(dim, lit, isOn);
}

function calibrateWindowColor(em) {
  const c = em ? em.clone() : WINDOW_AMBER.clone();
  const m = Math.max(c.r, c.g, c.b, 1e-3);
  if (m > 0.01) {
    const nr = c.r / m, ng = c.g / m, nb = c.b / m;
    // Pull washed-out white/yellow shop windows into rich nocturnal amber; keep coloured windows (violet/cyan/green)
    if (Math.min(nr, ng, nb) > 0.65) c.copy(WINDOW_AMBER);
    else if (nr >= ng && ng >= nb) c.setRGB(nr, ng, nb).lerp(WINDOW_AMBER, 0.65);
  }
  return c;
}

function ensureNodeMaterial(old, zone) {
  if (!old || !old.isMeshStandardMaterial) return old;
  if (convertedCache.has(old)) return convertedCache.get(old);

  const lower = String(old.name || '').toLowerCase();
  const isWindow = /window|lit_pane/.test(lower) && !/window_dark|glass/.test(lower);
  const hasEm = Boolean(old.emissive && (old.emissive.r > 0.01 || old.emissive.g > 0.01 || old.emissive.b > 0.01) && (old.emissiveIntensity ?? 1) > 0.01);

  const emInt = isWindow
    ? Math.min(old.emissiveIntensity ?? 1, old.emissiveMap ? 1.05 : 0.92)
    : Math.min(old.emissiveIntensity ?? 1, 2.2);
  const vCol = (lib && zone && old.vertexColors) ? false : Boolean(old.vertexColors);

  if (old.isNodeMaterial) {
    if (old.emissiveIntensity > emInt) old.emissiveIntensity = emInt;
    if (isWindow && hasEm) {
      old.emissive.copy(calibrateWindowColor(old.emissive));
      if (!old.emissiveMap && !old.emissiveNode) {
        old.color?.multiplyScalar(0.25);
        old.emissiveNode = makeWindowEmissiveNode(old.emissive, emInt);
      }
    }
    if (lib && zone && old.vertexColors) { old.vertexColors = false; old.needsUpdate = true; }
    if (!old.transparent && old.blending === THREE.NormalBlending) applyNocturneLightNode(old);
    convertedCache.set(old, old);
    return old;
  }

  const baseCol = old.color ? old.color.clone() : new THREE.Color(0xffffff);
  if (isWindow && hasEm) baseCol.multiplyScalar(0.25);
  const emCol = (isWindow && hasEm)
    ? calibrateWindowColor(old.emissive)
    : (old.emissive ? old.emissive.clone() : new THREE.Color(0x000000));

  const nm = new THREE.MeshStandardNodeMaterial({
    name: old.name,
    color: baseCol,
    map: old.map || null,
    normalMap: old.normalMap || null,
    normalScale: old.normalScale ? old.normalScale.clone() : new THREE.Vector2(1, 1),
    roughness: old.roughness ?? 0.8,
    roughnessMap: old.roughnessMap || null,
    metalness: old.metalness ?? 0.0,
    metalnessMap: old.metalnessMap || null,
    aoMap: old.aoMap || null,
    aoMapIntensity: old.aoMapIntensity ?? 1.0,
    emissive: emCol,
    emissiveMap: old.emissiveMap || null,
    emissiveIntensity: emInt,
    transparent: Boolean(old.transparent),
    opacity: old.opacity ?? 1.0,
    alphaTest: old.alphaTest ?? 0,
    side: old.side ?? THREE.FrontSide,
    depthWrite: old.depthWrite ?? true,
    blending: old.blending ?? THREE.NormalBlending,
    envMapIntensity: old.envMapIntensity ?? 0.45,
    vertexColors: vCol,
  });
  if (old.userData) nm.userData = { ...old.userData };
  if (isWindow && hasEm && !old.emissiveMap) {
    nm.emissiveNode = makeWindowEmissiveNode(emCol, emInt);
  }
  if (!nm.transparent && nm.blending === THREE.NormalBlending) {
    applyNocturneLightNode(nm);
  }
  convertedCache.set(old, nm);
  return nm;
}

function apply(root, zone = null) {
  const visit = (o, local) => {
    if (o.name && o.name.startsWith('DYN__')) local = true; // moving parts keep their pattern in their own space
    if (o.isMesh) {
      const swap = (old) => {
        const name = baseName(old?.name);
        if (HAZE[name]) return haze(name);
        const hit = fromLibrary(name, zone, old, local);
        if (hit) {
          try { lib.prepare(o, hit.role); } catch (e) { console.warn('[surfaces] material library: vertex data', e); }
          swapped.add(o);
          (o.userData.nkmOld ||= []).push([hit.material, old]);
          if (hit.material.userData.nkWet && !o.userData.nkWet) o.userData.nkWet = hit.material.userData.nkWet; // modules/post.js wet mask
          return hit.material;
        }
        const m = legacy(name);
        if (m) return m;
        if (old && old.isMeshStandardMaterial) {
          return ensureNodeMaterial(old, zone);
        }
        return old;
      };
      o.material = Array.isArray(o.material) ? o.material.map(swap) : swap(o.material);
    }
    for (const c of o.children) visit(c, local);
  };
  visit(root, false);
  return root;
}

// Lantern pools and their reflections used to be painted here as sprites. They are now real: every lamp
// is a light (core/lighting.js) and wet ground mirrors the scene (modules/post.js).

function puddleNoise() {
  const size = 256;
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = (y * size + x) * 4;
      data[i] = data[i + 1] = data[i + 2] = fbm(x / size, y / size, 8, 77, 5) * 255;
      data[i + 3] = 255;
    }
  }
  const t = new THREE.DataTexture(data, size, size);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

export default {
  id: 'surfaces',
  async init(ctx) {
    uniforms.uPuddle.value ||= puddleNoise();
    for (const n of puddleNodes) n.value = uniforms.uPuddle.value;
    ctx.surfaces = { apply, material, uniforms, palette: PALETTE };
    sceneRef = ctx.scene;
    lib = ctx.materials?.enabled ? ctx.materials : null;
    try { lib?.onFail(restore); } catch (e) { lib = null; }
    try { lib?.setPuddle(uniforms.uPuddle.value); } catch (e) { lib = null; console.warn('[surfaces] material library switched off', e); }
    for (const [zone, root] of Object.entries(ctx.world.zoneRoots)) {
      apply(root, zone);
      // skyline pieces (nk.sky(): the Court crag, towers) live in their own root: the same names, the same materials
      const sky = ctx.scene.getObjectByName(`zone_${zone}_sky`);
      if (sky) { try { apply(sky, zone); } catch (e) { console.warn('[surfaces] sky group', zone, e); } }
      root.updateMatrixWorld(true);
      // freeze static geometry; anything under a DYN__ node stays live
      const freeze = (o) => {
        if (o.name.startsWith('DYN__')) return;
        o.matrixAutoUpdate = false;
        o.children.forEach(freeze);
      };
      root.children.forEach(freeze);
    }
    if (ctx.fallbackGround) apply(ctx.fallbackGround);
  },
  update(dt, t) { uniforms.uTime.value = t; },
};
