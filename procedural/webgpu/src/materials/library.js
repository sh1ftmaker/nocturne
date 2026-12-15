// WebGPU + TSL material library: one shared MeshStandardNodeMaterial per (family, palette, variant, parameters),
// found by material NAME. Names, families, palettes and aliases live in table.json.
// Uses world-space triplanar/planar TSL LanternTown PBR + storage-buffer park lighting (0 WebGL onBeforeCompile hooks).
import * as THREE from 'three';
import {
  uniform, float, vec2, vec3, texture, bumpMap,
  positionWorld, positionLocal, normalWorld, normalLocal,
  mix, clamp, smoothstep, abs, max, min, dot, select,
} from 'three/tsl';
import { applyNocturneLightNode } from '../core/lighting.js';
import { createPbrLoader, makePbrUniforms } from './pbrPatch.js';
import { createCatalogue } from './catalogue.js';
import { SCENERY, smaller } from '../core/phone.js';

const baseName = (n) => String(n || '').replace(/[._]\d{3}$/, '');
const lin = (hex) => new THREE.Color(hex.startsWith('#') ? hex : `#${hex}`);
const ratio = (c, a) => new THREE.Vector3(c.r / Math.max(a.r, 0.004), c.g / Math.max(a.g, 0.004), c.b / Math.max(a.b, 0.004));
const v3 = (a) => new THREE.Vector3(a[0], a[1], a[2]);

export function reportShaderTelemetry() {
  // No-op in WebGPU (legacy WebGL sampler telemetry not applicable)
}

function noiseTexture() {
  // Four independent tileable cloud channels: one lookup gives organic macro & damp variation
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

export function createLibrary(table, { anisotropy = 8 } = {}) {
  const lands = table.lands, slots = table.slots;
  const aliases = table.aliases.map(([re, to]) => [new RegExp(re), to]);
  const keywords = table.keywords.map(([re, to]) => [new RegExp(re), to]);
  const skip = new RegExp(table.skip);
  const white1 = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
  white1.needsUpdate = true;
  const landNone = new THREE.DataArrayTexture(new Uint8Array(slots.length * 4).fill(255), 1, 1, slots.length);
  landNone.needsUpdate = true;
  const sharedNoiseTex = noiseTexture();

  const shared = {
    uNkmNoise: { value: sharedNoiseTex },
    uNkmPuddle: { value: white1 },
    uNkmLand: { value: landNone },
    uNkmRect: { value: new THREE.Vector4(0, 0, 1, 1) },
    uNkmDbg: { value: new THREE.Vector4(0, 1, 1, 1) },
    uNkmBake: { value: 1 },
    uNkmPaint: { value: white1 },
  };

  const uDbgFlat = uniform(0.0);
  const uDbgRelief = uniform(1.0);
  const uDbgMacro = uniform(1.0);

  const materials = new Map(); // key -> MeshStandardNodeMaterial
  const resolved = new Map();  // name|zone|local -> { material, role } | null
  const unknown = new Set();
  const textures = {};         // stem -> { tex, tile, mean, relief }
  const pbr = createPbrLoader({ anisotropy, smaller, maxSize: SCENERY });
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
      // A roof too dark to take light reads black from the air: lift it, keep its hue
      if (['shingles', 'slate', 'rooftile', 'metalroof'].includes(f)) {
        const l = c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;
        if (l < 0.07) c.multiplyScalar(0.07 / Math.max(l, 0.004));
      }
      const hex = c.getHexString().replace(/[0-9a-f]/g, (d, i) => (i % 2 ? '8' : d));
      return parse(`${fam}__c${hex}`);
    }
    return null;
  }

  // ------------------------------------------------------------ materials (TSL MeshStandardNodeMaterial)
  function build(spec, local) {
    const fam = table.families[spec.family];
    const P = spec.params;
    const colorTok = spec.tokens.find((t) => table.colors[t]);
    let pattern = 0;
    for (const t of spec.tokens) if (table.patterns[t] !== undefined) pattern = Math.max(pattern, table.patterns[t]);
    if (spec.family === 'ashlar' && spec.land === 'revue') pattern = 4;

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
    } else {
      A = lin(fam.color || table.palettes.hub[fam.slot]);
    }

    if (spec.family === 'metalroof' && spec.tokens.includes('ribs')) {
      B = layer < 0 ? ratio(lin(table.colors.gold), A) : new THREE.Vector3(1.6, 1.3, 0.6);
    }

    const flat = layer >= 0
      ? lin(table.palettes.hub[fam.slot]).multiply(new THREE.Color(mul.x, mul.y, mul.z))
      : A.clone();

    const wetParam = P.t ?? fam.wet;
    const uniforms = {
      uNkmA: { value: new THREE.Vector3(A.r, A.g, A.b) },
      uNkmB: { value: B }, uNkmC2: { value: C }, uNkmD: { value: D },
      uNkmP: { value: new THREE.Vector4(P.s ?? fam.scale, P.w ?? fam.wear, P.m ?? moss, wetParam) },
      uNkmQ: { value: new THREE.Vector4(layer, fam.self, rough, fam.metal) },
      uNkmO: { value: new THREE.Vector4(P.px ?? 0, P.pz ?? 0, pattern, fam.relief) },
      uNkmV: { value: new THREE.Vector4(fam.macro ?? 1, 0, 0, 0) },
      uNkmR1: { value: v3(fam.roleMul[0]) }, uNkmR2: { value: v3(fam.roleMul[1]) }, uNkmR3: { value: v3(fam.roleMul[2]) },
      uNkmTexA: { value: white1 }, uNkmTex: { value: new THREE.Vector4(1, 1, 0, 0) },
      ...makePbrUniforms(white1),
    };

    const m = new THREE.MeshStandardNodeMaterial({
      name: spec.key,
      color: flat,
      roughness: rough,
      metalness: fam.metal,
    });
    const isWetPaving = wetParam >= 0.4 || fam.slot === 'paving' || spec.family === 'asphalt';
    m.envMapIntensity = fam.metal > 0.3
      ? 1.25
      : isWetPaving
        ? (spec.family === 'asphalt' ? 0.92 : spec.family === 'flagstone' ? 0.85 : 0.82)
        : 0.38;

    // TSL world-space (or local-space for moving rides) triplanar/planar UV projection
    const posNode = local ? positionLocal : positionWorld;
    const absN = local ? abs(normalLocal) : abs(normalWorld);
    const wallUv = select(absN.x.greaterThan(absN.z), vec2(posNode.z, posNode.y), vec2(posNode.x, posNode.y));
    const projUv = select(absN.y.greaterThan(max(absN.x, absN.z)), vec2(posNode.x, posNode.z), wallUv);

    // Per-material TSL uniforms updated by pbr.dress() / dress()
    const uPbrP = uniform(new THREE.Vector4(0.5, 1.0, 0.0, 0.0)); // 1/tile, 1/meanLum, albedoStr, normalStr
    const defaultWetSheen = wetParam > 0 ? Math.min(0.52, wetParam * 0.72) : 0.0;
    const uPbrR = uniform(new THREE.Vector4(0.0, defaultWetSheen, 0.0, 0.0)); // roughStr, wetSheen
    const uBaseCol = uniform(flat.clone());
    const uBaseRough = uniform(rough);

    const pbrUv = projUv.mul(uPbrP.x);
    const pbrTexNode = texture(white1, pbrUv);

    // Single crisp luminance-normalized LanternTown PBR ratio multiplied onto exact per-land palette A
    const pbrRatio = clamp(pbrTexNode.rgb.mul(uPbrP.y), vec3(0.25), vec3(2.2));
    const macroN = texture(sharedNoiseTex, posNode.xz.mul(float(0.045))).r;
    const macroAmp = float(0.18 * (fam.macro ?? 1)).mul(uDbgMacro);
    const macroK = float(1.0).add(macroN.sub(float(0.5)).mul(macroAmp));

    const texturedAlbedo = vec3(uBaseCol)
      .mul(mix(vec3(1.0), pbrRatio, uPbrP.z))
      .mul(macroK);

    // Real roughness from PBR alpha channel
    const baseRoughNode = mix(uBaseRough, clamp(pbrTexNode.a, float(0.12), float(0.98)), uPbrR.x);

    // Nocturnal damp-street sheen on upward-facing cobble / flagstone / asphalt surfaces
    const up = smoothstep(float(0.5), float(0.9), normalWorld.y);
    const dampN = texture(sharedNoiseTex, posNode.xz.div(float(19.0)).add(vec2(0.17, 0.53))).r;
    const wetPatch = smoothstep(
      float(0.28),
      float(0.70),
      dampN.mul(float(0.65)).add(float(1.0).sub(pbrTexNode.a).mul(float(0.35))),
    );
    const wetStrength = clamp(uPbrR.y.mul(float(2.15)), float(0.0), float(0.95));
    const damp = mix(float(0.28), float(1.0), wetPatch).mul(up).mul(wetStrength);

    const dampAlbedo = texturedAlbedo.mul(mix(float(1.0), float(0.72), damp.mul(float(0.65))));
    const albedoNode = mix(dampAlbedo, vec3(uBaseCol), uDbgFlat);
    // Crisp wet cobblestone, flagstone & asphalt roughness (~0.16..0.28 in wet patches)
    const wetRough = float(0.15).add(float(0.13).mul(pbrTexNode.a));
    const roughNode = mix(
      baseRoughNode,
      min(baseRoughNode, wetRough),
      damp,
    );

    // Zero-extra-sampler TSL micro-relief bump from luminance-normalized PBR albedo (0 when normal_strength == 0)
    const pbrLum = dot(pbrTexNode.rgb, vec3(0.299, 0.587, 0.114)).mul(uPbrP.y);
    const bumpGain = uPbrP.w.mul(float(0.075)).mul(uDbgRelief).mul(float(1.0).sub(damp.mul(float(0.45))));
    m.normalNode = bumpMap(pbrLum, bumpGain);

    m.colorNode = albedoNode;
    m.roughnessNode = roughNode;

    // Subtle nocturnal self-lit floor so dark roofs/foliage never crush to pure #000 without washing out shadows
    if (fam.self > 0.001) {
      m.emissiveNode = albedoNode.mul(float(fam.self * 0.30));
    }

    // Attach Nocturne's spatial-grid WebGPU lighting + real baked shadows/GI node
    applyNocturneLightNode(m, { albedoNode, roughnessNode: roughNode });

    const flags = { local, land: layer >= 0, tex: false, texs: false, paint: false, pbr: false, broken: false };
    m.userData.nkm = {
      spec,
      uniforms,
      family: spec.family,
      flags,
      tsl: { pbrTexNode, uPbrP, uPbrR, uBaseCol, uBaseRough },
    };
    if (wetParam > 0 && fam.wetClass) m.userData.nkWet = [fam.wetClass, 0];

    dress(m);
    return m;
  }

  // Textures arrive after or before the first materials: every family renders cleanly either way
  function dress(m) {
    const { family, uniforms, flags, tsl } = m.userData.nkm;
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
      if (tsl?.pbrTexNode) {
        tsl.pbrTexNode.value = t.tex;
        tsl.uPbrP.value.set(1 / t.tile, 1 / Math.max(t.mean || 0.25, 0.02), amount, t.relief);
      }
      changed = true;
    }
    if (changed) m.needsUpdate = true;
  }

  /**
   * Resolve a material name to a shared MeshStandardNodeMaterial, or null for emissive/transparent/unknown.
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

  /** Keep vertex bake attribute preparation compatible with surfaces.js. */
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
        if (!(r > 0.995 && gg > 0.995 && b > 0.995)) {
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

  // ------------------------------------------------------------ optional legacy painted tiles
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
    if (textures.painterly) { shared.uNkmPaint.value = textures.painterly.tex; shared.uNkmDbg.value.w = 1 / textures.painterly.mean; }
    for (const m of materials.values()) dress(m);
  }

  // WebGPU diagnostics & clean no-ops for WebGL program-link watchers
  const failHandlers = new Set();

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

  function diag() {
    const counts = pbrCounts();
    const report = { event: 'webgpu_summary', isWebGPU: true, ...counts };
    console.info('[materials/diag]', report);
    return report;
  }

  function watch() {}
  function check() { return true; }

  const lt = createCatalogue(table, shared);

  const api = {
    check,
    diag,
    reportShaderTelemetry,
    catalogue: (m, g, x) => (api.enabled ? lt.catalogue(m, g, x) : false),
    catalogueStats: lt.stats,
    watch,
    onFail: (fn) => failHandlers.add(fn),
    enabled: true,
    table,
    shared,
    stats,
    unknown,
    materials,
    resolve,
    prepare,
    setLands,
    loadTextures,
    loadPbr: (base) => pbr.load(base, materials, stats),
    parse,
    material: (name, zone) => resolve(name, zone)?.material || null,
    setPuddle(tex) { shared.uNkmPuddle.value = tex; },
    debug({ flat = false, relief = 1, macro = 1, bake = 1 } = {}) {
      shared.uNkmDbg.value.set(flat ? 1 : 0, relief, macro, shared.uNkmDbg.value.w);
      shared.uNkmBake.value = bake;
      uDbgFlat.value = flat ? 1.0 : 0.0;
      uDbgRelief.value = relief;
      uDbgMacro.value = macro;
    },
  };

  return api;
}
