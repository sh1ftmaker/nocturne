// The material library: one shared MeshStandardMaterial per (family, palette, variant, parameters), found by
// material NAME. Names, families, palettes and the mapping of old names live in table.json (also read by
// blender/scripts/nkmat.py). The shader is shader.js. Nothing here touches a mesh except prepare().
import * as THREE from 'three';
import { FAMILY, inject } from './shader.js';
import { createPbrLoader, applyPbrToShader, makePbrUniforms } from './pbrPatch.js';
import { createCatalogue } from './catalogue.js';
import { SCENERY, smaller } from '../core/phone.js';

const baseName = (n) => String(n || '').replace(/[._]\d{3}$/, '');
const lin = (hex) => new THREE.Color(hex.startsWith('#') ? hex : `#${hex}`);
const ratio = (c, a) => new THREE.Vector3(c.r / Math.max(a.r, 0.004), c.g / Math.max(a.g, 0.004), c.b / Math.max(a.b, 0.004));
const v3 = (a) => new THREE.Vector3(a[0], a[1], a[2]);

// Optional shader/sampler telemetry endpoint (coordinator can set default or pass ?telemetry=<url>)
const TELEMETRY_URL = (typeof location !== 'undefined' && location.hostname === 'terminal.sels.tech')
  ? `${location.pathname.replace(/\/procedural\/.*$/, '')}/telemetry`
  : '';
const FAMILY_NAME = Object.fromEntries(Object.entries(FAMILY).map(([k, v]) => [v, k]));

function resolveTelemetryUrl() {
  try { return new URLSearchParams(location.search).get('telemetry') || TELEMETRY_URL; } catch { return TELEMETRY_URL; }
}

/** Non-blocking, fail-silent telemetry POST (never throws or spams console if offline). */
export function reportShaderTelemetry(payload) {
  const url = resolveTelemetryUrl();
  if (!url) return;
  try {
    fetch(url, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }).catch(() => {});
  } catch { /* ignore */ }
}

function extractSamplers(src) {
  if (!src) return { count: 0, list: [] };
  const clean = src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '');
  const list = [];
  let count = 0;
  const re = /uniform\s+(?:(?:lowp|mediump|highp)\s+)?([iu]?sampler\w+)\s+(\w+)(?:\s*\[\s*(\d+)\s*\])?/g;
  for (const m of clean.matchAll(re)) {
    const [, type, name, arr] = m;
    const n = arr ? Math.max(1, Number(arr)) : 1;
    count += n;
    list.push(arr ? `${name}[${arr}]:${type}` : `${name}:${type}`);
  }
  return { count, list };
}

function getActiveSamplers(gl, program) {
  if (!gl || !program) return null;
  try {
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
    const samplerTypes = new Set([
      gl.SAMPLER_2D, gl.SAMPLER_CUBE, gl.SAMPLER_3D, gl.SAMPLER_2D_ARRAY,
      gl.SAMPLER_2D_SHADOW, gl.SAMPLER_CUBE_SHADOW, gl.SAMPLER_2D_ARRAY_SHADOW,
      gl.INT_SAMPLER_2D, gl.INT_SAMPLER_3D, gl.INT_SAMPLER_CUBE, gl.INT_SAMPLER_2D_ARRAY,
      gl.UNSIGNED_INT_SAMPLER_2D, gl.UNSIGNED_INT_SAMPLER_3D, gl.UNSIGNED_INT_SAMPLER_CUBE, gl.UNSIGNED_INT_SAMPLER_2D_ARRAY,
    ].filter(Boolean));
    const total = gl.getProgramParameter(program, gl.ACTIVE_UNIFORMS) || 0;
    const list = [];
    let count = 0;
    for (let i = 0; i < total; i++) {
      const u = gl.getActiveUniform(program, i);
      if (u && samplerTypes.has(u.type)) {
        const n = Math.max(1, u.size || 1);
        count += n;
        list.push(u.size > 1 ? `${u.name}(${u.size})` : u.name);
      }
    }
    return { count, list };
  } catch { return null; }
}

function gpuInfo(renderer) {
  const gl = renderer?.getContext?.();
  let gpu = '';
  let maxCombinedTextureImageUnits = null;
  try {
    if (gl) {
      maxCombinedTextureImageUnits = gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS);
      const dbg = gl.getExtension('WEBGL_debug_renderer_info');
      gpu = (dbg && gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) || gl.getParameter(gl.RENDERER) || '';
    }
  } catch { /* ignore */ }
  return {
    userAgent: typeof navigator !== 'undefined' ? navigator.userAgent : '',
    maxTextures: renderer?.capabilities?.maxTextures ?? null,
    maxVertexTextures: renderer?.capabilities?.maxVertexTextures ?? null,
    maxCombinedTextureImageUnits,
    renderer: gpu,
  };
}

function shaderHint(fsrc) {
  const fm = /#define\s+NKM_FAMILY\s+(\d+)/.exec(fsrc || '');
  if (fm) {
    const id = Number(fm[1]);
    const tags = ['NKM_LAND', 'NKM_PBR', 'NKM_TEX', 'NKM_PAINT', 'NKM_LOCAL'].filter((d) => new RegExp(`#define\\s+${d}\\b`).test(fsrc));
    return `family:${FAMILY_NAME[id] ?? id}(${tags.join(',') || 'plain'})`;
  }
  if ((fsrc || '').includes('uNkmLt')) return `catalogue(${(fsrc || '').includes('#define NKM_LT_LAND') ? 'NKM_LT_LAND' : 'no-land'})`;
  return 'other';
}

function noiseTexture() {
  // four independent tileable cloud channels: one lookup gives every pattern its randomness
  const size = 256, data = new Uint8Array(size * size * 4);
  const hash = (x, y, s) => {
    let h = (x * 374761393 + y * 668265263 + s * 1442695041) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  };
  for (let c = 0; c < 4; c++) {
    const f = new Float32Array(size * size);
    let amp = 0.5, total = 0;
    for (let o = 0; o < 5; o++) {
      const n = 8 << o;
      const grid = new Float32Array(n * n);
      for (let i = 0; i < n * n; i++) grid[i] = hash(i % n, (i / n) | 0, 31 * c + o);
      for (let y = 0; y < size; y++) {
        const gy = (y / size) * n, iy = Math.floor(gy);
        let fy = gy - iy; fy = fy * fy * (3 - 2 * fy);
        for (let x = 0; x < size; x++) {
          const gx = (x / size) * n, ix = Math.floor(gx);
          let fx = gx - ix; fx = fx * fx * (3 - 2 * fx);
          const x1 = (ix + 1) % n, y1 = (iy + 1) % n;
          const a = grid[iy * n + ix], b = grid[iy * n + x1], d = grid[y1 * n + ix], e = grid[y1 * n + x1];
          f[y * size + x] += amp * (a + (b - a) * fx + (d - a) * fy + (a - b - d + e) * fx * fy);
        }
      }
      total += amp; amp *= 0.5;
    }
    // stretch to the full range: the patterns threshold these
    let lo = 1, hi = 0;
    for (let i = 0; i < f.length; i++) { const v = f[i] / total; if (v < lo) lo = v; if (v > hi) hi = v; }
    for (let i = 0; i < f.length; i++) data[i * 4 + c] = Math.round(((f[i] / total - lo) / (hi - lo)) * 255);
  }
  const t = new THREE.DataTexture(data, size, size);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

export function createLibrary(table, { anisotropy = 8, breakShader = false } = {}) {
  const lands = table.lands, slots = table.slots;
  const aliases = table.aliases.map(([re, to]) => [new RegExp(re), to]);
  const keywords = table.keywords.map(([re, to]) => [new RegExp(re), to]);
  const skip = new RegExp(table.skip);
  const white1 = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
  white1.needsUpdate = true;
  const landNone = new THREE.DataArrayTexture(new Uint8Array(slots.length * 4).fill(255), 1, 1, slots.length);
  landNone.needsUpdate = true;
  const shared = {
    uNkmNoise: { value: noiseTexture() },
    uNkmPuddle: { value: white1 },
    uNkmLand: { value: landNone },
    uNkmRect: { value: new THREE.Vector4(0, 0, 1, 1) },
    uNkmDbg: { value: new THREE.Vector4(0, 1, 1, 1) },
    uNkmBake: { value: 1 },
    uNkmPaint: { value: white1 },
  };
  const materials = new Map(); // key -> material
  const resolved = new Map();  // name|zone -> { material, role } | null
  const unknown = new Set();
  const textures = {};         // stem -> { tex, tile, mean, relief }
  const pbr = createPbrLoader({ anisotropy, smaller, maxSize: SCENERY });
  let paint = false;
  const stats = { names: 0, materials: 0, unknown, textures, texBytes: 0 };

  // ------------------------------------------------------------ names
  function parse(name) {
    const [head, par] = name.split('__');
    const t = head.split('_');
    const fam = table.families[t[0]];
    if (!fam) return null;
    const spec = { family: t[0], land: null, role: 0, tokens: [], params: {} };
    for (const tok of t.slice(1)) {
      const r = fam.roles.indexOf(tok);
      if (lands.includes(tok) || fam.pal?.[tok]) { if (spec.land) return null; spec.land = tok; }
      else if (r >= 0) spec.role = r + 1;
      else if (table.colors[tok] || table.patterns[tok] !== undefined) spec.tokens.push(tok);
      else return null;
    }
    if (par) {
      for (const p of par.split('_')) {
        let m;
        if ((m = /^c([0-9a-f]{6})$/.exec(p))) spec.params.c = m[1];
        else if ((m = /^(px|pz|s|w|m|t)(-?\d+)$/.exec(p))) spec.params[m[1]] = Number(m[2]) / (m[1][0] === 'p' ? 10 : 100);
        else return null;
      }
    }
    const pk = Object.keys(spec.params).sort().map((k) => (k === 'c' ? `c${spec.params.c}` : `${k}${Math.round(spec.params[k] * (k[0] === 'p' ? 10 : 100))}`));
    spec.key = [spec.family, spec.land, ...spec.tokens].filter(Boolean).join('_') + (pk.length ? `__${pk.join('_')}` : '');
    return spec;
  }

  /** name (+ the land it stands in) -> canonical spec, or null when the library leaves it alone */
  function specOf(name, zone, old) {
    if (skip.test(name)) return null;
    for (const [re, to] of aliases) {
      const m = re.exec(name);
      if (!m) continue;
      const target = typeof to === 'string' ? to : (to[zone] || to['*']);
      return parse(target.replace('$1', m[1] || ''));
    }
    const direct = parse(name);
    if (direct) return direct;
    if (!old || !old.color) return null;
    for (const [re, fam] of keywords) {
      if (!re.test(name)) continue;
      const c = old.color.clone();
      const f = fam.split('_')[0];
      // a roof too dark to take light reads black from the air: lift it, keep its hue
      if (['shingles', 'slate', 'rooftile', 'metalroof'].includes(f)) {
        const l = c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;
        if (l < 0.07) c.multiplyScalar(0.07 / Math.max(l, 0.004));
      }
      const hex = c.getHexString().replace(/[0-9a-f]/g, (d, i) => (i % 2 ? '8' : d)); // 4 bits a channel: near colours share
      return parse(`${fam}__c${hex}`);
    }
    return null;
  }

  // ------------------------------------------------------------ materials
  function build(spec, local) {
    const fam = table.families[spec.family];
    const id = FAMILY[spec.family];
    const P = spec.params;
    const colorTok = spec.tokens.find((t) => table.colors[t]);
    let pattern = 0;
    for (const t of spec.tokens) if (table.patterns[t] !== undefined) pattern = Math.max(pattern, table.patterns[t]);
    if (spec.family === 'ashlar' && spec.land === 'revue') pattern = 4; // the Revue's stone is dressed smooth (review r3)
    let A, layer = -1, B = v3(fam.B), C = v3(fam.C), D = v3(fam.D), rough = fam.rough, moss = fam.moss;
    const mul = fam.mul ? v3(fam.mul) : new THREE.Vector3(1, 1, 1);
    if (P.c) A = lin(P.c);
    else if (spec.family === 'canvas' && colorTok && !spec.tokens.includes('plain')) {
      A = lin(fam.color);
      B = ratio(lin(table.colors[colorTok]), A);
    } else if (colorTok) A = lin(table.colors[colorTok]);
    else if (fam.pal) {
      const p = fam.pal[spec.land] || fam.pal.park;
      A = lin(p.A);
      B = ratio(lin(p.top), A); C = ratio(lin(p.base), A); D = ratio(lin(p.moss), A);
      rough = p.rough; moss = p.m;
    } else if (spec.land && fam.slot) {
      A = lin(table.palettes[spec.land][fam.slot]);
      A.setRGB(A.r * mul.x, A.g * mul.y, A.b * mul.z);
    } else if (fam.slot && !local) {
      layer = slots.indexOf(fam.slot);
      A = new THREE.Color(mul.x, mul.y, mul.z);
    } else A = lin(fam.color || table.palettes.hub[fam.slot]);
    if (spec.family === 'metalroof' && spec.tokens.includes('ribs')) B = layer < 0 ? ratio(lin(table.colors.gold), A) : new THREE.Vector3(1.6, 1.3, 0.6);
    const uniforms = {
      uNkmA: { value: new THREE.Vector3(A.r, A.g, A.b) },
      uNkmB: { value: B }, uNkmC2: { value: C }, uNkmD: { value: D },
      uNkmP: { value: new THREE.Vector4(P.s ?? fam.scale, P.w ?? fam.wear, P.m ?? moss, P.t ?? fam.wet) },
      uNkmQ: { value: new THREE.Vector4(layer, fam.self, rough, fam.metal) },
      uNkmO: { value: new THREE.Vector4(P.px ?? 0, P.pz ?? 0, pattern, fam.relief) },
      uNkmV: { value: new THREE.Vector4(fam.macro ?? 1, 0, 0, 0) },
      uNkmR1: { value: v3(fam.roleMul[0]) }, uNkmR2: { value: v3(fam.roleMul[1]) }, uNkmR3: { value: v3(fam.roleMul[2]) },
      uNkmTexA: { value: white1 }, uNkmTex: { value: new THREE.Vector4(1, 1, 0, 0) },
      ...makePbrUniforms(white1),
    };
    // .color is what the far lands and anything else that reads a plain colour get
    const flat = layer >= 0 ? lin(table.palettes.hub[fam.slot]).multiply(new THREE.Color(mul.x, mul.y, mul.z)) : A.clone();
    const m = new THREE.MeshStandardMaterial({ name: spec.key, color: flat, roughness: rough, metalness: fam.metal });
    m.envMapIntensity = fam.metal > 0.3 ? 1.3 : 0.4;
    // the switches are written into the shader text, not material.defines: a clone (the rides make some) drops
    // its defines but keeps this compile function, and must still get the family
    const flags = { local, land: layer >= 0, tex: false, texs: false, paint: false, pbr: false, broken: breakShader };
    m.userData.nkm = { spec, uniforms, family: spec.family, flags };
    const wet = uniforms.uNkmP.value.w;
    if (wet > 0 && fam.wetClass) m.userData.nkWet = [fam.wetClass, 0];
    m.onBeforeCompile = function (shader, renderer) {
      const compact = Boolean(this.isKitVariant && renderer && renderer.capabilities.maxTextures <= 16);
      const eff = compact ? { ...flags, land: false, tex: false, texs: false, paint: false, pbr: false } : flags;
      inject(shader, { ...shared, ...uniforms }, id, eff);
      if (eff.land) shader.fragmentShader = '#define NKM_LAND\n' + shader.fragmentShader;
      if (eff.pbr) applyPbrToShader(shader, uniforms, id, eff);
    };
    m.customProgramCacheKey = () => `nkm-${id}-${flags.local ? 1 : 0}${flags.land ? 1 : 0}${flags.tex ? 1 : 0}${flags.texs ? 1 : 0}${flags.paint ? 1 : 0}${flags.pbr ? 1 : 0}`;
    dress(m);
    return m;
  }

  // textures arrive after the first materials: every family renders without them
  function dress(m) {
    const { family, uniforms, flags } = m.userData.nkm;
    const fam = table.families[family];
    let changed = false;
    if (pbr.dress(m)) changed = true;
    const t = !flags.pbr && fam.tex && textures[fam.tex];
    const amount = fam.texMode === 'struct' ? 1 : fam.texAmt || 0;
    if (t && amount > 0 && !flags.tex && !flags.local) {
      flags.tex = true;
      flags.texs = fam.texMode === 'struct';
      flags.paint = false;
      uniforms.uNkmTexA.value = t.tex;
      uniforms.uNkmTex.value.set(1 / t.tile, 1 / t.mean, t.relief, amount);
      changed = true;
    }
    // Keep fragment samplers strictly <= 14: skip painterly overlay when PBR or structural/albedo texture is active
    if (paint && !flags.paint && !flags.pbr && !flags.tex && !flags.local) { flags.paint = true; changed = true; }
    if (changed) m.needsUpdate = true;
  }

  /**
   * The library material for a material name, or null when the name is not the library's (emissive, water,
   * see-through, unknown). zone: the land the mesh belongs to (some old names mean different things by land);
   * old: the GLB's own material (its colour is used for names known only by a keyword); local: the mesh moves
   * (a ride), so its pattern must stay in its own space.
   */
  function resolve(name, zone = null, old = null, local = false) {
    name = baseName(name);
    const key = `${name}|${zone || ''}|${local ? 1 : 0}`;
    if (resolved.has(key)) return resolved.get(key);
    let out = null;
    const glows = old && old.emissive && (old.emissiveIntensity ?? 1) * Math.max(old.emissive.r, old.emissive.g, old.emissive.b) >= 1.2;
    const sheer = old && (old.transparent || old.opacity < 1);
    let spec = glows || sheer ? null : specOf(name, zone, old);
    if (spec && zone && !spec.land && !local && lands.includes(zone) && !spec.params.c && table.families[spec.family].slot) {
      // only zone-less things (props, rides) take their palette from where they stand; a land's own meshes are pinned
      const pinned = parse(spec.key.replace(new RegExp(`^${spec.family}`), `${spec.family}_${zone}`));
      if (pinned && pinned.family === spec.family) { pinned.role = spec.role; spec = pinned; }
    }
    if (spec) {
      const mk = `${spec.key}|${local ? 1 : 0}`;
      let m = materials.get(mk);
      if (!m) { m = build(spec, local); materials.set(mk, m); stats.materials = materials.size; }
      out = { material: m, role: spec.role };
    } else if (old && name && !skip.test(name) && !glows && !sheer) unknown.add(name);
    resolved.set(key, out);
    stats.names = resolved.size;
    return out;
  }

  /** Give a mesh the vertex data the shader reads: COLOR_0 (bake) and the role of its old material name. */
  function prepare(mesh, role = 0) {
    const g = mesh.geometry;
    if (!g?.attributes?.position) return;
    const col = g.attributes.color;
    const tag = `${col ? 1 : 0}|${role}`;
    if (g.userData.nkm === tag || (!col && !role)) return;
    g.userData.nkm = tag;
    const n = g.attributes.position.count;
    const a = new Int8Array(n * 4);
    const w = Math.round((1 - role / 4) * 127);
    for (let i = 0; i < n; i++) {
      if (col) {
        const r = col.getX(i), gg = col.getY(i), b = col.getZ(i);
        const al = col.itemSize > 3 ? col.getW(i) : 1;
        if (!(r > 0.995 && gg > 0.995 && b > 0.995)) { // plain white = a part that was not baked
          a[i * 4] = Math.round((1 - r) * 127);
          a[i * 4 + 1] = Math.round((gg * 2 - 1) * 127);
          a[i * 4 + 2] = Math.round((b * 2 - 1) * 127);
        }
        a[i * 4 + 3] = role ? w : Math.round(al * 127);
      } else a[i * 4 + 3] = w;
    }
    g.setAttribute('aNkm', new THREE.BufferAttribute(a, 4, true));
  }

  // ------------------------------------------------------------ the land map
  /** zoneAt(x, z) -> land id; rect = { x0, z0, cell, w, h } (the light grid). Blends palettes over the seams. */
  function setLands(zoneAt, rect) {
    const { x0, z0, cell, w, h } = rect;
    const weights = lands.map(() => new Float32Array(w * h));
    for (let j = 0; j < h; j++) {
      for (let i = 0; i < w; i++) {
        const k = lands.indexOf(zoneAt(x0 + (i + 0.5) * cell, z0 + (j + 0.5) * cell));
        if (k >= 0) weights[k][j * w + i] = 1;
      }
    }
    const tmp = new Float32Array(w * h);
    for (const a of weights) {
      for (let pass = 0; pass < 2; pass++) {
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
    const data = new Uint16Array(w * h * slots.length * 4);
    const half = THREE.DataUtils.toHalfFloat;
    slots.forEach((slot, s) => {
      const cols = lands.map((l) => lin(table.palettes[l][slot]));
      for (let k = 0; k < w * h; k++) {
        let r = 0, g = 0, b = 0, sum = 0;
        for (let l = 0; l < lands.length; l++) { const wt = weights[l][k]; r += cols[l].r * wt; g += cols[l].g * wt; b += cols[l].b * wt; sum += wt; }
        if (sum < 1e-4) { r = cols[0].r; g = cols[0].g; b = cols[0].b; sum = 1; }
        const o = (s * w * h + k) * 4;
        data[o] = half(r / sum); data[o + 1] = half(g / sum); data[o + 2] = half(b / sum); data[o + 3] = half(1);
      }
    });
    const t = new THREE.DataArrayTexture(data, w, h, slots.length);
    t.format = THREE.RGBAFormat; t.type = THREE.HalfFloatType;
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    t.needsUpdate = true;
    if (shared.uNkmLand.value !== landNone) shared.uNkmLand.value.dispose();
    shared.uNkmLand.value = t;
    shared.uNkmRect.value.set(x0, z0, 1 / (w * cell), 1 / (h * cell));
  }

  // ------------------------------------------------------------ painted tiles (optional)
  async function loadTextures(base) {
    const r = await fetch(`${base}manifest.json`, { cache: 'no-cache' });
    if (!r.ok) return;
    const man = await r.json();
    const want = new Set(['painterly']);
    for (const f of Object.values(table.families)) if (f.tex && (f.texAmt > 0 || f.texMode === 'struct')) want.add(f.tex);
    const loader = new THREE.TextureLoader();
    await Promise.all([...want].map(async (stem) => {
      const set = man.sets?.[stem] || man.extras?.[stem];
      if (!set?.a) return;
      try {
        const tex = await loader.loadAsync(base + set.a);
        tex.image = smaller(tex.image, SCENERY);
        tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.anisotropy = anisotropy;
        textures[stem] = { tex, tile: set.tile_m || 2, mean: set.mean || 0.2, relief: set.relief_m || 0.01 };
        stats.texBytes += Math.round(tex.image.width * tex.image.height * 4 * 1.333);
      } catch (e) { console.warn(`[materials] texture ${stem} not loaded`, e); }
    }));
    if (textures.painterly) { shared.uNkmPaint.value = textures.painterly.tex; shared.uNkmDbg.value.w = 1 / textures.painterly.mean; paint = true; }
    for (const m of materials.values()) dress(m);
  }

  // A library shader that does not compile must never leave a surface undrawn: the renderer tells us, and
  // whoever swapped materials in (modules/surfaces.js) puts the originals back.
  const failHandlers = new Set();
  let failed = false;
  let diagSent = false;
  let errorTelemetrySent = false;

  function pbrCounts() {
    let pbrDressed = 0, texDressed = 0, landCount = 0;
    for (const m of materials.values()) {
      const f = m.userData?.nkm?.flags;
      if (!f) continue;
      if (f.pbr) pbrDressed++;
      if (f.tex) texDressed++;
      if (f.land) landCount++;
    }
    return { totalMaterials: materials.size, pbrDressed, texDressed, landCount };
  }

  function diag(renderer, { sendTelemetry = false } = {}) {
    const gl = renderer?.getContext?.();
    const info = gpuInfo(renderer);
    const counts = pbrCounts();
    const progs = [];
    let maxFsSamplers = 0;
    let maxActiveSamplers = 0;
    const hot = [];
    for (const p of renderer?.info?.programs || []) {
      const key = p.cacheKey || '';
      const isNkm = /nkm/.test(key);
      const actS = getActiveSamplers(gl, p.program);
      if (actS && actS.count > maxActiveSamplers) maxActiveSamplers = actS.count;
      if (actS && actS.count >= 15) {
        hot.push({ name: p.name || '', activeSamplers: actS.count, activeList: actS.list, key: key.slice(0, 60) });
      }
      if (!isNkm) continue;
      let fsrc = '';
      try { if (gl && p.fragmentShader) fsrc = gl.getShaderSource(p.fragmentShader) || ''; } catch { /* ignore */ }
      const fsS = extractSamplers(fsrc);
      if (fsS.count > maxFsSamplers) maxFsSamplers = fsS.count;
      progs.push({
        key: key.slice(0, 80),
        hint: shaderHint(fsrc),
        fsSamplers: fsS.count,
        activeSamplers: actS?.count ?? null,
        activeList: actS?.list ?? null,
      });
    }
    hot.sort((a, b) => b.activeSamplers - a.activeSamplers);
    const nk = typeof window !== 'undefined' ? window.__nk : null;
    const gfxDiag = nk ? {
      graphics: nk.graphics?.state || null,
      baked: nk.lights?.baked ? { hasLamps: nk.lights.baked.hasLamps, hasVolume: nk.lights.baked.hasVolume, mode: nk.lights.baked.mode } : null,
      capsules: nk.capsuleShadows ? { enabled: nk.capsuleShadows.enabled, count: nk.capsuleShadows.count } : null,
      postGfx: nk.post?.graphics || null,
    } : null;
    const report = { event: 'compile_summary', ...info, ...counts, maxFsSamplers, maxActiveSamplers, programCount: progs.length, over14: hot.slice(0, 20), gfxDiag };
    console.info('[materials/diag]', {
      maxTextures: info.maxTextures,
      maxCombined: info.maxCombinedTextureImageUnits,
      gpu: info.renderer,
      materials: counts.totalMaterials,
      pbrDressed: counts.pbrDressed,
      maxFsSamplers,
      maxActiveSamplers,
      over14: hot.slice(0, 20),
    });
    if (sendTelemetry) reportShaderTelemetry(report);
    return report;
  }

  function watch(renderer) {
    const prev = renderer.debug.onShaderError;
    renderer.debug.onShaderError = (gl, program, vs, fs) => {
      let ours = false, isCat = false, fsrc = '', vsrc = '';
      try {
        fsrc = gl.getShaderSource(fs) || '';
        vsrc = gl.getShaderSource(vs) || '';
        isCat = fsrc.includes('uNkmLt');
        ours = fsrc.includes('NKM_FAMILY') || vsrc.includes('aNkm');
      } catch { /* lost context */ }
      const log = (gl.getShaderInfoLog(fs) || gl.getShaderInfoLog(vs) || gl.getProgramInfoLog(program) || '').slice(0, 600);
      if (ours || isCat) {
        const info = gpuInfo(renderer);
        const fsSamplers = extractSamplers(fsrc);
        const activeSamplers = getActiveSamplers(gl, program);
        const hint = shaderHint(fsrc);
        console.error('[materials/diag] shader error', {
          material: hint,
          maxTextures: info.maxTextures,
          maxCombined: info.maxCombinedTextureImageUnits,
          gpu: info.renderer,
          fsSamplerCount: fsSamplers.count,
          fsSamplers: fsSamplers.list,
          activeSamplers,
          log,
        });
        if (!errorTelemetrySent) {
          errorTelemetrySent = true;
          reportShaderTelemetry({ event: 'shader_error', ...info, ...pbrCounts(), material: hint, fsSamplers, activeSamplers, log });
        }
      }
      if (isCat && !ours) {
        lt.disable();
        console.warn('[materials] catalogue shader failed to compile; catalogue overlay disabled.', log);
        return undefined;
      }
      if (!ours) {
        if (prev) return prev(gl, program, vs, fs);
        console.error('THREE.WebGLProgram: shader error', gl.getProgramInfoLog(program), gl.getShaderInfoLog(vs), gl.getShaderInfoLog(fs));
        return undefined;
      }
      if (failed) return undefined;
      failed = true;
      api.enabled = false;
      lt.disable();
      console.error('[materials] library shader failed to compile; the original materials are restored.', log);
      for (const fn of failHandlers) { try { fn(); } catch (e) { console.warn('[materials] restore failed', e); } }
      return undefined;
    };
  }

  const lt = createCatalogue(table, shared);
  /** look at the programs the renderer has linked: three reports a failed one here even when onShaderError never ran */
  function check(renderer) {
    if (!diagSent && (renderer?.info?.programs || []).some((p) => /nkm/.test(p.cacheKey || ''))) {
      diagSent = true;
      try { diag(renderer, { sendTelemetry: true }); } catch { /* ignore */ }
    }
    if (failed) return false;
    const programs = renderer.info.programs || [];
    const badCat = programs.find((p) => p.diagnostics && p.diagnostics.runnable === false && /nkmlt/.test(p.cacheKey || ''));
    if (badCat) {
      lt.disable();
      console.warn('[materials] a catalogue program did not link; catalogue overlay disabled.', (badCat.diagnostics.programLog || '').slice(0, 400));
    }
    const bad = programs.find((p) => p.diagnostics && p.diagnostics.runnable === false && /nkm-/.test(p.cacheKey || ''));
    if (!bad) return true;
    failed = true;
    api.enabled = false;
    lt.disable();
    const log = (bad.diagnostics.programLog || '').slice(0, 400);
    console.error('[materials] a library program did not link; the original materials are restored.', log);
    if (!errorTelemetrySent) {
      errorTelemetrySent = true;
      reportShaderTelemetry({ event: 'program_link_error', ...gpuInfo(renderer), ...pbrCounts(), cacheKey: bad.cacheKey || '', log });
    }
    for (const fn of failHandlers) { try { fn(); } catch (e) { console.warn('[materials] restore failed', e); } }
    return false;
  }
  const api = {
    check, diag, reportShaderTelemetry,
    catalogue: (m, g, x) => (api.enabled ? lt.catalogue(m, g, x) : false), catalogueStats: lt.stats,
    watch, onFail: (fn) => failHandlers.add(fn),
    enabled: true, table, shared, stats, unknown, materials,
    resolve, prepare, setLands, loadTextures, loadPbr: (base) => pbr.load(base, materials, stats), parse,
    material: (name, zone) => resolve(name, zone)?.material || null,
    setPuddle(tex) { shared.uNkmPuddle.value = tex; },
    /** cost A/B: flat(true) draws every library material as one flat colour, same draw calls */
    debug({ flat = false, relief = 1, macro = 1, bake = 1 } = {}) { shared.uNkmDbg.value.set(flat ? 1 : 0, relief, macro, shared.uNkmDbg.value.w); shared.uNkmBake.value = bake; },
  };
  return api;
}
