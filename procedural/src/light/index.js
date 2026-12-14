// NOCTURNE's light and atmosphere. docs/light/RESEARCH.md says why it is built this way, docs/light/AUTHORING.md
// how a land asks for it. Registered in main.js just before 'post'.
//
//   glow.js        bulbs, halos, festoons, marquee chasers, glow cards   (instanced sprites, 1 draw call a land)
//   emissive.js    lit windows, and halos / spill for what already glows in the lands' GLBs and LanternTown
//   neon.js        tube and sign shapes with spill light                 (NEON marks)
//   volumes.js     beams and fog volumes in the air                      (BEAM, FOGVOL marks; drawn by post.js)
//   atmosphere.js  per-land ambient, fog and grade; the mist sea
//
// Marks: BULBS, GLOW, NEON, BEAM, FOGVOL (and LIGHT, EMITTER mist, which it dresses). ?light=0 turns it all off.
import * as THREE from 'three';
import { GRID } from '../core/lighting.js';
import { createGlow } from './glow.js';
import { createEmissive, baseOf } from './emissive.js';
import { createNeon } from './neon.js';
import { createVolumes } from './volumes.js';
import { createAtmosphere, LANDS } from './atmosphere.js';
import { createSkyVis } from './skyvis.js';
import { MOON_DIR } from '../core/lighting.js';

let ctxRef = null, glow = null, emissive = null, neon = null, volumes = null, atmosphere = null, skyvis = null;
let tier = '', buildingsSeen = 0, scanTimer = 0, hasFlood = false, farMats = null;
const OFF = /[?&]light=0\b/.test(globalThis.location?.search || '');

// what each quality preset buys (modules/post.js QUALITY, key G)
const TIERS = {
  high: { knee: [0.85, 2.4], bloom: 0.4, parallax: 0.55, sea: 1, shade: 0.62 },
  medium: { knee: [0.85, 2.4], bloom: 0.4, parallax: 0.55, sea: 1, shade: 0.62 },
  low: { knee: [0.9, 2.4], bloom: 0.36, parallax: 0, sea: 1, shade: 0 },
};

const V3 = (p) => new THREE.Vector3(p[0], p[1], p[2]);
const num = (v, d) => (typeof v === 'number' && Number.isFinite(v) ? v : d);

// ---------------------------------------------------------------- marks
function bulbsFromMark(m) {
  const p = m.props;
  const batch = glow.land(m.zone);
  let pts = (p.points && p.points.length ? p.points : [[m.pos.x, m.pos.y, m.pos.z]]).map(V3);
  const pattern = p.pattern || m.id || 'steady';
  const spacing = Math.max(0.08, num(p.spacing, 0.5));
  const common = { color: p.color || '#ffcf7a', size: num(p.size, 0.35), intensity: num(p.intensity, 1), pattern, speed: num(p.speed, 1) };
  const seed0 = num(p.seed, (m.pos.x * 0.131 + m.pos.z * 0.717) % 1);
  if (pts.length === 1 || p.mode === 'points') {
    pts.forEach((q, i) => glow.add(batch, { ...common, pos: q, index: i, seed: (seed0 + i * 0.618) % 1 }));
    return pts.length;
  }
  if (p.closed) pts = [...pts, pts[0].clone()];
  const sag = num(p.sag, 0);
  let index = 0, carry = 0, poolCarry = num(p.pool, 0) / 2;
  const q = new THREE.Vector3();
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i], L = a.distanceTo(b);
    if (L < 1e-4) continue;
    let s = carry;
    for (; s <= L + 1e-6; s += spacing) {
      const u = s / L;
      q.copy(a).lerp(b, u);
      if (sag) q.y -= sag * 4 * u * (1 - u); // a hanging string between two fixings
      glow.add(batch, { ...common, pos: q.clone(), index, seed: (seed0 + index * 0.618) % 1 });
      index++;
    }
    carry = s - L;
    if (p.pool > 0) {
      // a small real light under the row every `pool` metres: stairs and balustrades read without a lamp each
      let t = poolCarry;
      for (; t <= L; t += p.pool) {
        q.copy(a).lerp(b, t / L);
        ctxRef.lights.add({ pos: { x: q.x, y: q.y - sag * 0.5 + 0.1, z: q.z }, color: common.color, intensity: num(p.poolIntensity, 0.32), radius: num(p.poolRadius, 5.5) });
      }
      poolCarry = t - L;
    }
  }
  return index;
}

function readMarks(ctx) {
  const W = ctx.world;
  const out = { bulbs: 0, glows: 0, neon: 0, beams: 0, fog: 0 };
  for (const m of W.marks('BULBS')) out.bulbs += bulbsFromMark(m);
  for (const m of W.marks('GLOW')) {
    const p = m.props, batch = glow.land(m.zone);
    const common = { pos: m.pos, color: p.color || '#ffb45a', intensity: num(p.intensity, 1), pattern: p.pattern || 'steady', speed: num(p.speed, 1), seed: num(p.seed, 0) };
    if (m.id === 'card' || p.w) glow.card(batch, { ...common, yaw: m.yaw, w: num(p.w, 2), h: num(p.h, 2), flat: !!p.flat });
    else glow.add(batch, { ...common, size: num(p.size, 1.2) });
    // light = how much real light it gives its surroundings (0 = none: the glow stays on itself)
    if (p.light > 0) ctx.lights.add({ pos: m.pos, color: common.color, intensity: p.light, radius: num(p.radius, 5) });
    out.glows++;
  }
  for (const m of W.marks('NEON')) {
    const p = m.props;
    neon.add(m.zone, {
      pos: m.pos, yaw: m.yaw, points: p.points || null, shape: p.points ? null : (p.shape || m.id), w: num(p.w, 2), h: num(p.h, 2), color: p.color || '#ff2e9e',
      radius: num(p.radius, 0.05), intensity: num(p.intensity, 1), spill: num(p.spill, 1), flicker: num(p.flicker, 0.3), closed: !!p.closed, smooth: !!p.smooth,
      off: num(p.off, 0.5), seed: num(p.seed, (m.pos.x * 0.37 + m.pos.y * 0.11 + m.pos.z * 0.53) % 1),
    });
    out.neon++;
  }
  for (const m of W.marks('BEAM')) {
    const p = m.props;
    const length = num(p.length, p.moon ? 40 : 15);
    let origin = m.pos, yaw = m.yaw, pitch = num(p.pitch, 1.2);
    if (p.moon) { // a moon shaft: comes down the moon's way and lands on pos
      origin = m.pos.clone().addScaledVector(MOON_DIR, length * 0.92);
      yaw = Math.atan2(-MOON_DIR.x, -MOON_DIR.z);
      pitch = -Math.asin(MOON_DIR.y);
    }
    volumes.beam({
      origin, yaw, pitch, length, r0: num(p.r0, p.moon ? 2.2 : 0.35), r1: p.r1, color: p.color || (p.moon ? '#b9c2ff' : '#e6e9ff'),
      intensity: num(p.intensity, p.moon ? 0.35 : 1), sweep: p.sweep || [0, 0], speed: num(p.speed, 0.25), phase: num(p.phase, (m.pos.x + m.pos.z) * 0.7),
      spin: num(p.spin, 0), noise: num(p.noise, 0.6), zone: m.zone, far: p.far !== false,
    });
    // the lamp itself
    if (!p.moon && p.flare !== false) glow.add(glow.land(m.zone), { pos: m.pos, color: p.color || '#e6e9ff', size: Math.max(0.9, num(p.r0, 0.35) * 3.5), intensity: 1.6 * num(p.intensity, 1) });
    out.beams++;
  }
  for (const m of W.marks('FOGVOL')) {
    const p = m.props, size = p.size || [num(p.w, 10), num(p.h, 3), num(p.d, 10)];
    volumes.fog({
      centre: new THREE.Vector3(m.pos.x, m.pos.y + size[1] / 2, m.pos.z), size, yaw: m.yaw, color: p.color || '#8a78c8', density: num(p.density, 0.05),
      falloff: num(p.falloff, 2.2), soft: num(p.soft, 0.5), noise: num(p.noise, 0.7), glow: num(p.glow, 1), shape: p.shape || m.id, zone: m.zone, far: !!p.far,
      overWater: !!p.over_water,
    });
    out.fog++;
  }
  return out;
}

// What the lands already have, dressed: mist emitters become fog you can see from 100 m, LanternTown lamps
// get halos. (LIGHT marks are handled in modules/lights.js, lamp posts in modules/props.js.)
function dressExisting(ctx) {
  const W = ctx.world;
  let mist = 0, lamps = 0;
  for (const m of W.marks('EMITTER')) {
    if (m.id !== 'mist') continue;
    const p = m.props;
    const w = num(p.w, num(p.radius, 4) * 2), d = num(p.d, num(p.radius, 4) * 2);
    volumes.fog({
      centre: new THREE.Vector3(m.pos.x, m.pos.y + 1.3, m.pos.z), size: [w * 1.7 + 3, 3.2, d * 1.7 + 3], yaw: m.yaw, color: p.color || '#9a86d8',
      density: 0.06, falloff: 1.6, soft: 0.75, noise: 0.8, glow: 1, shape: 'ball', zone: m.zone, overWater: true,
    });
    mist++;
  }
  // white haze where a fall lands (the water module draws the spray; this is the standing mist round it)
  let falls = 0;
  for (const m of W.marks('WATERFALL')) {
    const p = m.props, top = p.top;
    if (!Array.isArray(top) || top.length !== 2 || !(p.drop > 2) || p.steps > 0) continue;
    const width = Math.hypot(top[1][0] - top[0][0], top[1][2] - top[0][2]);
    volumes.fog({
      centre: new THREE.Vector3((top[0][0] + top[1][0]) / 2, top[0][1] - p.drop + 1.0, (top[0][2] + top[1][2]) / 2),
      size: [width + 5, Math.min(5, 2.2 + p.drop * 0.2), width + 5], color: p.tint || '#d6ecff', density: 0.06, falloff: 1.4, soft: 0.8, noise: 0.85, glow: 1.2,
      shape: 'ball', zone: m.zone, overWater: true,
    });
    falls++;
  }
  // a mist bank round the foot of every big piece that stands outside the wall (the castle crag), lit by the park
  const banks = new Set();
  ctx.scene.traverse((o) => {
    if (!o.isMesh || !o.name.startsWith('sky_')) return;
    const b = new THREE.Box3().setFromObject(o);
    const sx = b.max.x - b.min.x, sz = b.max.z - b.min.z;
    if (b.max.x > -190 && b.min.x < 194 && b.max.z > -174 && b.min.z < 176 || sx < 30 || sz < 30 || b.min.y > 4 || b.max.y - b.min.y < 15) return;
    const key = `${Math.round((b.min.x + b.max.x) / 40)}_${Math.round((b.min.z + b.max.z) / 40)}`;
    if (banks.has(key)) return;
    banks.add(key);
    volumes.fog({
      centre: new THREE.Vector3((b.min.x + b.max.x) / 2, 4, (b.min.z + b.max.z) / 2), size: [sx + 60, 30, sz + 60], color: '#e6dcff',
      density: 0.11, falloff: 1.1, soft: 0.8, noise: 0.9, glow: 1.5, shape: 'box', zone: null, far: true,
    });
  });
  // a placed light with nothing to show for it gets a faint glow in the air (props.glow = its size; 0 = none)
  for (const m of W.marks('LIGHT')) {
    const g = num(m.props.glow, 0.6);
    if (g > 0) glow.add(glow.land(m.zone), { pos: m.pos, color: m.props.color || '#ffc477', size: g, intensity: 0.15 * Math.min(1.5, num(m.props.intensity, 1)) });
  }
  const catalog = ctx.buildings?.catalog;
  if (catalog) {
    const Y = new THREE.Vector3(0, 1, 0);
    for (const m of W.marks('BUILDING')) {
      const entry = ctx.buildings.entryOf?.(m) || catalog[m.id];
      if (!entry?.lights) continue;
      const scale = m.props.scale || 1;
      entry.lights.forEach((p, i) => {
        const info = entry.light_info?.[i] || {};
        const pos = new THREE.Vector3(p[0], p[1], p[2]).multiplyScalar(scale).applyAxisAngle(Y, m.yaw).add(m.pos);
        glow.add(glow.land(m.zone), { pos, color: info.color || '#ffbf6a', size: 0.6 * scale, intensity: 0.3, pattern: 'flicker', speed: 0.35, seed: (i * 0.37 + m.pos.x * 0.11) % 1 });
        lamps++;
      });
    }
  }
  return { banks: banks.size, falls, mist, lamps };
}

// Where the walkable ground is (r, metres; -60 where there is none) and where open water lies (g), 2 m a texel:
// fog layers follow the first and every fog volume thins over the second (light/volumes.js).
function groundPicture(ctx) {
  const W = ctx.world, n = 2, w = GRID.w * n, h = GRID.h * n, step = GRID.cell / n;
  const data = new Uint16Array(w * h * 4), half = THREE.DataUtils.toHalfFloat;
  // WATER marks: props.poly = [[x, z], ...], pos.y = the surface
  const waters = W.marks('WATER').filter((m) => Array.isArray(m.props?.poly) && m.props.poly.length > 2).map((m) => {
    const poly = m.props.poly;
    return { poly, y: m.pos.y, x0: Math.min(...poly.map((q) => q[0])), x1: Math.max(...poly.map((q) => q[0])), z0: Math.min(...poly.map((q) => q[1])), z1: Math.max(...poly.map((q) => q[1])) };
  });
  const wet = (x, z, floor) => {
    for (const wt of waters) {
      if (x < wt.x0 || x > wt.x1 || z < wt.z0 || z > wt.z1 || floor > wt.y + 0.3) continue; // (a quay or an island in it stands dry)
      let inside = false;
      for (let i = 0, j = wt.poly.length - 1; i < wt.poly.length; j = i++) {
        const a = wt.poly[i], b = wt.poly[j];
        if ((a[1] > z) !== (b[1] > z) && x < ((b[0] - a[0]) * (z - a[1])) / (b[1] - a[1]) + a[0]) inside = !inside;
      }
      if (inside) return true;
    }
    return false;
  };
  for (let j = 0; j < h; j++) {
    for (let i = 0; i < w; i++) {
      const x = GRID.x0 + (i + 0.5) * step, z = GRID.z0 + (j + 0.5) * step, k = (j * w + i) * 4;
      const floor = W.hasFloor(x, z) ? W.ground(x, z) : -60;
      const water = wet(x, z, floor);
      data[k] = half(water ? -60 : floor); // (no fog layer on a lake bed)
      data[k + 1] = half(water ? 1 : 0);
      data[k + 3] = half(1);
    }
  }
  const t = new THREE.DataTexture(data, w, h, THREE.RGBAFormat, THREE.HalfFloatType);
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}

// The castle (the Court's skyline group north of the wall) is the park's landmark: floodlit warm on its fronts
// (core/lighting.js uNkFlood), the moon on its sides and backs. Strength follows the land you stand in.
const FLOOD = 1.8;
function castleFlood(ctx) {
  const sky = ctx.scene.getObjectByName('zone_court_sky');
  if (!sky) return false;
  const box = new THREE.Box3();
  let any = false;
  sky.traverse((o) => {
    if (!o.isMesh || !/ashlar|castle|marble|gilt/.test(o.material?.name || '')) return;
    box.expandByObject(o); any = true;
  });
  if (!any || box.isEmpty()) return false;
  const L = ctx.lights.uniforms;
  L.uNkFlood.value.set(1.0, 0.78, 0.5, FLOOD);
  L.uNkFloodP.value.set(ctx.world.bounds.z0, box.min.y + 4, Math.max(20, box.max.y - box.min.y - 4), 0.32);
  return true;
}

function applyTier(ctx) {
  const t = TIERS[tier] || TIERS.medium;
  const post = ctx.post;
  if (post?.uniforms?.down) post.uniforms.down.uKnee.value.set(t.knee[0], t.knee[1]);
  emissive.uNkWin.value.w = t.parallax;
  volumes.setTier(tier);
  ctx.lights.uniforms.uNkTone.value.w = skyvis?.baked ? t.shade : 0;
  const res = post?.uniforms?.resolve;
  if (res?.uSea) res.uSea.value.x = 0.085 * t.sea;
}

export default {
  id: 'light',
  async init(ctx) {
    if (OFF) { console.info('[light] off (?light=0)'); return; }
    ctxRef = ctx;
    glow = createGlow(ctx);
    neon = createNeon(ctx, glow);
    volumes = createVolumes(ctx);
    atmosphere = createAtmosphere(ctx);
    const tintOf = (zone) => (LANDS[zone] ? new THREE.Color(LANDS[zone].window[0]).convertSRGBToLinear() : null);
    emissive = createEmissive(ctx, glow, tintOf);

    // reflected light rolls off at 1.1 and tops out at 2.4; emitters are free above that
    const L = ctx.lights.uniforms;
    L.uNkTone.value.set(1.1, 2.4, 1, 0);
    L.uNkLand.value = atmosphere.ambTex;
    // the shared paving takes each land's ground tint (modules/surfaces.js)
    const SU = ctx.surfaces?.uniforms;
    if (SU?.uGround) { SU.uGround.value = atmosphere.groundTex; SU.uGroundRect.value.set(GRID.x0, GRID.z0, 1 / (GRID.w * GRID.cell), 1 / (GRID.h * GRID.cell)); }
    // shade where the sky cannot reach, redrawn whenever the fixed scenery settles
    skyvis = createSkyVis(ctx);
    L.uNkTop.value = skyvis.texture;
    ctx.lights.onStatic(() => { skyvis.bake(); applyTier(ctx); });

    const stats = { marks: readMarks(ctx), dressed: dressExisting(ctx) };
    for (const [zone, root] of Object.entries(ctx.world.zoneRoots)) {
      try { emissive.scanZone(zone, root); } catch (e) { console.warn(`[light] could not search ${zone}`, e); }
      // skyline pieces (the castle, towers, big signs) live in their own root: the same names, the same dress
      const sky = ctx.scene.getObjectByName(`zone_${zone}_sky`);
      if (sky) { try { emissive.scanZone(zone, sky); } catch (e) { console.warn(`[light] could not search the skyline of ${zone}`, e); } }
    }
    try { volumes.shared.tGround.value = groundPicture(ctx); volumes.shared.uWaterCut.value = 0.8; } catch (e) { console.warn('[light] no ground picture: fog layers are off', e); }
    try { hasFlood = castleFlood(ctx); } catch (e) { console.warn('[light] castle floodlights', e); }
    stats.flood = hasFlood;
    stats.emissive = emissive.stats;

    ctx.light = {
      glow, neon, volumes, atmosphere, emissive, skyvis, LANDS, stats,
      /** After changing LANDS by hand (console): redraw the ambient and fog pictures. */
      rebake() { atmosphere.bake(); },
    };
    console.info(`[light] ${glow.count} glows, ${volumes.beams.length} beams, ${volumes.fogs.length} fog volumes, ${neon.stats.signs} neon signs`, JSON.stringify(stats));
  },
  update(dt, t) {
    const ctx = ctxRef;
    if (!ctx || !glow) return;
    const q = ctx.post?.quality || 'medium';
    if (q !== tier && ctx.post) { tier = q; applyTier(ctx); }
    // LanternTown houses arrive over a few seconds
    if ((scanTimer -= dt) <= 0) {
      scanTimer = 1;
      const holder = ctx.scene.getObjectByName('buildings');
      const n = holder ? holder.children.length : 0;
      if (holder && n !== buildingsSeen) { buildingsSeen = n; emissive.scanBuildings(holder); }
    }
    glow.update(t, ctx.camera, ctx.renderer, tier);
    neon.update(t);
    volumes.shared.uTime.value = t;
    volumes.shared.uBeamGain.value = 1 - 0.5 * Math.min(Math.max((ctx.camera.position.y - 20) / 40, 0), 1);
    emissive.uNkWin.value.z = t;
    atmosphere.update(dt, ctx.camera);
    // top fill: faint at eye level (it would flatten the street), full from the air
    const up = Math.min(Math.max((ctx.camera.position.y - 14) / 40, 0), 1);
    const upS = up * up * (3 - 2 * up);
    ctx.lights.uniforms.uNkFill.value.set(0.16, 0.13, 0.27, tier === 'low' ? 0.45 : 0.3 + 0.45 * upS);
    // the lands' own top fill and haze (LANDS[...].top, haze): most of it at eye level, all of it from the air
    ctx.lights.uniforms.uNkParams.value.z = 0.6 + 0.4 * upS;
    if (hasFlood) ctx.lights.uniforms.uNkFlood.value.w = FLOOD * atmosphere.current.flood;
    // the other lands' far versions and shells, as the land you stand in wants them (LANDS[...].farDim, farTint)
    if (!farMats && ctx.far?.holder) {
      farMats = new Map();
      for (const o of ctx.far.holder.children) {
        const z = /^(?:far|shell)_([a-z]+)/.exec(o.name)?.[1];
        const base = baseOf(o.material);
        if (z && base?.color && base.name === 'far_land') farMats.set(base, z);
      }
    }
    if (farMats) {
      const far = atmosphere.current.far, wt = atmosphere.weights;
      const order = Object.keys(LANDS);
      for (const [m, z] of farMats) {
        const own = Math.min(1, wt[order.indexOf(z)] || 0);
        m.color.setRGB(far.r + (1 - far.r) * own, far.g + (1 - far.g) * own, far.b + (1 - far.b) * own);
      }
    }
    const post = ctx.post?.uniforms;
    if (post) {
      const g = atmosphere.current, f = post.final, tcfg = TIERS[tier] || TIERS.medium;
      f.uLift.value.copy(g.lift);
      f.uGain.value.copy(g.gain);
      f.uGrade.value.x = g.sat;
      f.uLook.value.y = tcfg.bloom * g.bloom;
      const r = post.resolve;
      if (r.tLand.value !== atmosphere.fogTex) {
        r.tLand.value = atmosphere.fogTex;
        const B = ctx.world.bounds;
        r.uBounds.value.set(B.x0, B.x1, B.z0, B.z1);
        r.uSeaColor.value.setRGB(0.05, 0.036, 0.11);
      }
    }
  },
};
