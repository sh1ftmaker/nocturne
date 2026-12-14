// NOCTURNE water. Draws the park's water from the lands' marks (docs/water/AUTHORING.md):
//   WATER      a sheet of still water: depth colour, glow, mirrored lamps, shoreline foam, caustics, life
//   WATERFALL  falling water (and water stairs)
//   FOUNTAIN   basin, bowls that brim over, jets
//   WETGROUND  paving that mirrors the lamps
// and upgrades the water the lands modelled themselves (legacy.js). Quality follows modules/post.js.
import * as THREE from 'three';
import { shared, ensureNoise, TIERS, styleOf, STYLES } from './shared.js';
import { createSheet } from './sheet.js';
import { createGlow } from './glow.js';
import { createRipples } from './ripples.js';
import { createFall, createFallBatch, lineLip } from './waterfall.js';
import { createFountain, createJetBatch } from './fountain.js';
import { createLife } from './life.js';

let ctxRef = null, glow = null, ripples = null, fallBatch = null, jetBatch = null;
let tierName = null, enabled = true;
const sheets = [], falls = [], fountains = [], life = [], wet = [];
let lightCount = -1, lightTimer = 0, cullTimer = 0, baked = false, farDone = false, boatsFound = null, shipsDone = false;
const camPos = new THREE.Vector3();

const baseName = (n) => String(n || '').replace(/[._]\d{3}$/, '');
function inPoly(poly, x, z) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i], b = poly[j];
    if ((a[1] > z) !== (b[1] > z) && x < ((b[0] - a[0]) * (z - a[1])) / (b[1] - a[1]) + a[0]) inside = !inside;
  }
  return inside;
}

// The lands' own flat water meshes lie exactly where a sheet is drawn now: stop drawing those triangles.
// They stay in the scene under their material name, for the routes (dates/route.js) and the wet mask.
const unseen = new Map();
function invisible(material) {
  if (!unseen.has(material)) {
    const m = new THREE.MeshBasicMaterial({ name: material.name, visible: false });
    unseen.set(material, m);
  }
  return unseen.get(material);
}
function retire(ctx, isName, covered) {
  const v = new THREE.Vector3();
  for (const root of Object.values(ctx.world.zoneRoots || {})) {
    root.updateMatrixWorld(true);
    root.traverse((o) => {
      if (!o.isMesh || Array.isArray(o.material) || o.userData.nkWater) return;
      if (!isName(baseName(o.material?.name))) return;
      const g = o.geometry, pos = g.attributes.position;
      const idx = g.index ? Array.from(g.index.array) : Array.from({ length: pos.count }, (_, i) => i);
      const gone = [], kept = [];
      for (let i = 0; i < idx.length; i += 3) {
        let cx = 0, cy = 0, cz = 0, flat = true, y0 = 0;
        for (let k = 0; k < 3; k++) {
          v.fromBufferAttribute(pos, idx[i + k]).applyMatrix4(o.matrixWorld);
          cx += v.x / 3; cy += v.y / 3; cz += v.z / 3;
          if (k === 0) y0 = v.y; else if (Math.abs(v.y - y0) > 0.02) flat = false;
        }
        (covered(cx, cy, cz, flat) ? gone : kept).push(idx[i], idx[i + 1], idx[i + 2]);
      }
      if (!gone.length) return;
      if (!kept.length) { o.material = invisible(o.material); return; }
      const ng = g.clone();
      ng.setIndex([...gone, ...kept]);
      ng.clearGroups();
      ng.addGroup(0, gone.length, 0);
      ng.addGroup(gone.length, kept.length, 1);
      o.geometry = ng;
      o.material = [invisible(o.material), o.material];
    });
  }
}
// flat water under a WATER mark
function retireMeshes(ctx, marks) {
  retire(ctx, (name) => name === 'water' || /_water$/.test(name),
    (x, y, z, flat) => flat && marks.some((m) => Math.abs(y - m.y) < 0.2 && x > m.x0 - 0.4 && x < m.x1 + 0.4 && z > m.z0 - 0.4 && z < m.z1 + 0.4 && inPoly(m.poly, x, z)));
}
// modelled curtains and foam where a WATERFALL or FOUNTAIN mark now draws the water
function retireFalls(ctx) {
  const boxes = falls.map((f) => f.box.clone().expandByScalar(1.2));
  if (!boxes.length) return;
  const p = new THREE.Vector3();
  retire(ctx, (name) => /waterfall|_foam$/.test(name), (x, y, z) => boxes.some((b) => b.containsPoint(p.set(x, y, z))));
}

// Falls the lands modelled as flat curtains (material `waterfall`, no WATERFALL mark): where such a curtain is a
// plain upright sheet it becomes a fall like any other (lip = its top edge, drop = its height) and the curtain
// is no longer drawn. Anything else (cascades over steps, bowls) keeps the upgraded material of legacy.js.
function adoptCurtains(ctx) {
  const v = new THREE.Vector3(), nA = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3();
  let adopted = 0;
  for (const [zone, root] of Object.entries(ctx.world.zoneRoots || {})) {
    root.updateMatrixWorld(true);
    const found = [];
    root.traverse((o) => { if (o.isMesh && !o.isInstancedMesh && !Array.isArray(o.material) && !o.userData.nkWater && baseName(o.material?.name) === 'waterfall') found.push(o); });
    for (const o of found) {
      const g = o.geometry, pos = g.attributes.position;
      if (!pos || pos.count > 20000) continue;
      const idx = g.index ? g.index.array : Array.from({ length: pos.count }, (_, i) => i);
      // islands: vertices at one place are one vertex
      const key = new Map(), id = new Int32Array(pos.count), P = [];
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
        const k = `${Math.round(v.x * 50)},${Math.round(v.y * 50)},${Math.round(v.z * 50)}`;
        if (!key.has(k)) { key.set(k, P.length); P.push(v.clone()); }
        id[i] = key.get(k);
      }
      const parent = P.map((_, i) => i);
      const find = (i) => { while (parent[i] !== i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
      for (let i = 0; i < idx.length; i += 3) { const a = find(id[idx[i]]); parent[find(id[idx[i + 1]])] = a; parent[find(id[idx[i + 2]])] = a; }
      const islands = new Map();
      for (let i = 0; i < idx.length; i += 3) {
        const r = find(id[idx[i]]);
        if (!islands.has(r)) islands.set(r, { pts: new Set(), n: new THREE.Vector3() });
        const isl = islands.get(r), a = P[id[idx[i]]], b = P[id[idx[i + 1]]], c = P[id[idx[i + 2]]];
        isl.pts.add(a).add(b).add(c);
        isl.n.add(nA.crossVectors(e1.subVectors(b, a), e2.subVectors(c, a))); // weighted by area
      }
      if (islands.size > 12) continue;
      let all = true;
      const made = [];
      for (const isl of islands.values()) {
        const pts = [...isl.pts];
        const y1 = Math.max(...pts.map((q) => q.y)), y0 = Math.min(...pts.map((q) => q.y)), h = y1 - y0;
        const n = isl.n.clone();
        const upright = Math.hypot(n.x, n.z) > Math.abs(n.y) * 2.5 && n.length() > 1e-4;
        n.setY(0).normalize();
        const along = new THREE.Vector3(-n.z, 0, n.x);
        const depth = pts.map((q) => q.dot(n)), side = pts.map((q) => q.dot(along));
        const flat = Math.max(...depth) - Math.min(...depth) < Math.max(0.5, h * 0.12);
        const s0 = Math.min(...side), s1 = Math.max(...side);
        if (!upright || !flat || h < 1 || s1 - s0 < 0.3 || falls.some((f) => f.box.clone().expandByScalar(1).containsPoint(v.set(0, 0, 0).addScaledVector(n, (Math.max(...depth) + Math.min(...depth)) / 2).addScaledVector(along, (s0 + s1) / 2).setY((y0 + y1) / 2)))) { all = false; continue; }
        const d = Math.max(...depth);
        const at = (sv) => [n.x * d + along.x * sv, y1, n.z * d + along.z * sv];
        made.push({ a: at(s0), b: at(s1), n, h });
      }
      if (!all || !made.length) continue; // part of it is something else: leave the whole mesh as it was
      for (const m of made) {
        const fall = createFall(ctx, { lip: lineLip(m.a, m.b, m.n, 0), drop: m.h, out: Math.min(0.5, 0.08 + m.h * 0.03), style: styleOf(zone, {}), amount: 1, spread: 0.12 });
        falls.push(fall);
        ripples.source({ points: fall.foot.map((f) => f.p), rate: Math.min(9, 1.5 + fall.width * 0.8), height: Math.min(1.6, 0.5 + m.h * 0.06), foam: Math.min(1, 0.5 + m.h * 0.04), reach: 0.8 + Math.sqrt(m.h) * 0.35, speed: 1.0, life: 3.2 });
        adopted++;
      }
      o.material = invisible(o.material);
    }
  }
  return adopted;
}

// How far behind the face of solid masonry a lip lies (0 = it is in the open): rays come back at it from 2.6 m in
// front, at two heights and three places along it, and all of them must strike something before they reach it.
const _ray = new THREE.Raycaster(), _box = new THREE.Box3(), _seg = new THREE.Box3(), _o = new THREE.Vector3(), _d = new THREE.Vector3();
function buried(root, a, b, facing, drop) {
  if (!root) return 0;
  const FAR = 2.6;
  root.updateWorldMatrix(true, true);
  _seg.makeEmpty();
  for (const q of [a, b]) {
    _seg.expandByPoint(_o.set(q[0], q[1] - Math.min(1.2, drop * 0.5), q[2]));
    _seg.expandByPoint(_o.set(q[0] + facing.x * FAR, q[1], q[2] + facing.z * FAR));
  }
  const near = [];
  root.traverse((o) => {
    if (!o.isMesh || !o.visible || o.isInstancedMesh || o.material?.transparent || /water/i.test(o.name) || o.userData.nkWater) return;
    const g = o.geometry;
    if (!g?.attributes?.position) return;
    if (!g.boundingBox) g.computeBoundingBox();
    if (_box.copy(g.boundingBox).applyMatrix4(o.matrixWorld).intersectsBox(_seg)) near.push(o);
  });
  if (!near.length) return 0;
  let least = Infinity;
  _d.copy(facing).negate();
  for (const h of [Math.min(0.35, drop * 0.2), Math.min(0.9, drop * 0.45)]) {
    for (const t of [0.25, 0.5, 0.75]) {
      _o.set(a[0] + (b[0] - a[0]) * t + facing.x * FAR, a[1] - h, a[2] + (b[2] - a[2]) * t + facing.z * FAR);
      _ray.set(_o, _d);
      _ray.near = 0; _ray.far = FAR - 0.02;
      const hit = _ray.intersectObjects(near, false)[0];
      if (!hit) return 0;
      least = Math.min(least, FAR - hit.distance);
    }
  }
  return Math.min(least, 2.2);
}

function polyOf(m) {
  const p = m.props.poly;
  if (Array.isArray(p) && p.length > 2) return p;
  if (m.props.r) return Array.from({ length: 28 }, (_, i) => [m.pos.x + Math.cos(i / 28 * 6.2832) * m.props.r, m.pos.z + Math.sin(i / 28 * 6.2832) * m.props.r]);
  return null;
}

function build(ctx) {
  const world = ctx.world;
  const waterMarks = [];
  for (const m of world.marks('WATER')) {
    const poly = polyOf(m);
    if (!poly) continue;
    const p = m.props;
    const style = styleOf(m.zone, p);
    const sheet = createSheet(ctx, { poly, y: m.pos.y, zone: m.zone, style, depth: p.depth ?? 1.6, foam: p.foam ?? 1, deepen: p.deepen ?? Math.min(4, Math.sqrt((Math.max(...poly.map((q) => q[0])) - Math.min(...poly.map((q) => q[0]))) * (Math.max(...poly.map((q) => q[1])) - Math.min(...poly.map((q) => q[1])))) * 0.12) });
    ctx.scene.add(sheet.mesh);
    sheets.push(sheet);
    glow.add(sheet, p.light ?? 1);
    waterMarks.push({ poly, y: m.pos.y, x0: sheet.box.x0, x1: sheet.box.x1, z0: sheet.box.z0, z1: sheet.box.z1 });
    const kinds = typeof p.life === 'string' ? { [p.life]: Math.round((sheet.box.x1 - sheet.box.x0) * (sheet.box.z1 - sheet.box.z0) / 110) } : p.life;
    if (kinds) life.push({ sheet, kinds, mesh: null });
  }
  retireMeshes(ctx, waterMarks);

  const lips = world.marks('WATERFALL').filter((m) => Array.isArray(m.props.top) && m.props.top.length === 2)
    .map((m) => ({ m, x: (m.props.top[0][0] + m.props.top[1][0]) / 2, z: (m.props.top[0][2] + m.props.top[1][2]) / 2, y: m.props.top[0][1], drop: m.props.drop }));
  for (const m of world.marks('WATERFALL')) {
    const p = m.props;
    const top = p.top;
    const tag = `[water] WATERFALL "${m.id}" (${m.zone})`;
    const bad = !Array.isArray(top) || top.length !== 2 || top.flat().some((v) => !Number.isFinite(v)) ? 'needs top [[x, y, z], [x, y, z]]'
      : !(p.drop > 0.05) ? `has no drop (${p.drop})`
        : Math.hypot(top[0][0] - top[1][0], top[0][2] - top[1][2]) < 0.05 ? 'has a lip with no width'
          : p.steps > 0 && !(p.run > 0) ? 'is a stair without a run' : null;
    if (bad) { console.warn(`${tag} ${bad}: nothing is drawn`, m); continue; }
    const style = styleOf(m.zone, p);
    const facing = new THREE.Vector3(Math.sin(m.yaw || 0), 0, Math.cos(m.yaw || 0));
    // A lip given the wrong way round would pour into the rock behind it. Where the other side is the one with
    // the pool or the open drop, the fall is turned round (and says so).
    const reach = (p.steps > 0 ? p.run : p.out ?? Math.min(2.5, 0.35 + p.drop * 0.07)) + 0.8;
    const cx = (top[0][0] + top[1][0]) / 2, cz = (top[0][2] + top[1][2]) / 2, ly = top[0][1];
    const lx = top[1][0] - top[0][0], lz = top[1][2] - top[0][2], ll = Math.hypot(lx, lz);
    const across = new THREE.Vector3(-lz / ll, 0, lx / ll);
    if (across.dot(facing) < 0) across.negate();
    const lands = (sign) => {
      const x = cx + across.x * reach * sign, z = cz + across.z * reach * sign;
      if (sheets.some((s) => Math.abs(s.y - (ly - p.drop)) < 1.5 && inPoly(s.poly, x, z))) return 2;
      // it would plunge through the surface of a pool that lies well above its foot: not the side it is meant for
      if (sheets.some((s) => s.y > ly - p.drop + 1.5 && s.y < ly + 0.5 && inPoly(s.poly, x, z))) return 0;
      if (lips.some((o) => o.m !== m && Math.abs(o.y - (ly - p.drop)) < 1 && Math.hypot(o.x - x, o.z - z) < 1.8)) return 2;
      // open air (or nothing known) beats a floor at the lip's own level; lower ground beats both
      if (!world.ground || (world.hasFloor && !world.hasFloor(x, z))) return 0.5;
      return world.ground(x, z, ly + 1) < ly - Math.min(1.5, p.drop * 0.4) ? 1 : 0;
    };
    // the second leap of a cascade goes on the way the first came
    const above = lips.find((o) => o.m !== m && Math.abs(o.y - o.drop - ly) < 1 && Math.hypot(o.x - cx, o.z - cz) < 3.5 && Math.hypot(o.x - cx, o.z - cz) > 0.3);
    const front = lands(1), back = lands(-1);
    if (p.steps > 0 ? false : back > front || (back === front && above && across.x * (cx - above.x) + across.z * (cz - above.z) < 0)) {
      console.warn(`${tag} faces the rock: its lip is given the wrong way round (it falls to the right of a -> b). Drawn turned round.`);
      facing.negate();
    }
    // A thread of water cannot be seen across a land: a fall is at least 1.6 m wide and never thinner than
    // three quarters full when it is narrow (stairs keep the width of their steps).
    let a = top[0], b = top[1], amount = p.amount ?? 1;
    if (!(p.steps > 0)) {
      if (ll < 1.6) {
        const k = (1.6 - ll) / 2 / ll;
        a = [top[0][0] - lx * k, top[0][1], top[0][2] - lz * k];
        b = [top[1][0] + lx * k, top[1][1], top[1][2] + lz * k];
      }
      if (ll < 2.5) amount = Math.max(amount, 0.75);
    }
    // A lip set back inside the masonry it pours from shows only where the water has travelled out of the wall:
    // it is brought forward to the face (and says so).
    if (!(p.steps > 0) && !(p.cave > 0)) {
      const sunk = buried(world.zoneRoots?.[m.zone], a, b, facing, p.drop);
      if (sunk > 0.04) {
        const k = sunk + 0.06;
        a = [a[0] + facing.x * k, a[1], a[2] + facing.z * k];
        b = [b[0] + facing.x * k, b[1], b[2] + facing.z * k];
        console.warn(`${tag} lip is ${sunk.toFixed(2)} m inside the wall it pours from: drawn at the face. Put the lip on the face (or pass cave= for water coming out of an opening).`);
      }
    }
    const fall = createFall(ctx, {
      lip: lineLip(a, b, facing, p.bow || 0), drop: p.drop, out: p.out, style, amount, cave: p.cave || 0, white: p.white,
      steps: p.steps || 0, run: p.run || 0, mist: p.mist, skirt: p.skirt, light: p.light, leaps: Array.isArray(p.leaps) ? p.leaps : [], spread: p.spread,
    });
    falls.push(fall);
    if (!fall.stair) world.zoneRoots?.[m.zone]?.add(fall.proxy());
    if (!fall.stair) {
      ripples.source({ points: fall.foot.map((f) => f.p), rate: Math.min(9, 1.5 + fall.width * 0.8) * fall.amount, height: Math.min(1.6, 0.5 + p.drop * 0.06), foam: Math.min(1, 0.5 + p.drop * 0.04), reach: 0.8 + Math.sqrt(p.drop) * 0.35, speed: 1.0, life: 3.6 });
    } else {
      ripples.source({ points: fall.foot.map((f) => f.p), rate: 2 + fall.width * 0.5, height: 0.45, foam: 0.5, reach: 0.5, speed: 0.6, life: 2.4 });
    }
  }

  for (const m of world.marks('FOUNTAIN')) {
    const p = m.props;
    const f = createFountain(ctx, { ...p, pos: m.pos, zone: m.zone, style: styleOf(m.zone, p, 'fountain') });
    fountains.push(f);
    for (const s of f.sheets) { ctx.scene.add(s.mesh); sheets.push(s); if (s.bakes) glow.add(s, 0.7); }
    for (const fall of f.falls) falls.push(fall);
    for (const s of f.sources) ripples.source(s);
  }

  jetBatch.rebuild(fountains);
  retireFalls(ctx);
  const adopted = adoptCurtains(ctx);
  if (adopted) console.info(`[water] ${adopted} modelled curtains drawn as falls`);

  // paving that mirrors: a flat patch only the wet mask sees (modules/post.js bakes layer 5 too)
  for (const m of world.marks('WETGROUND')) {
    const poly = polyOf(m);
    if (!poly) continue;
    const shape = new THREE.Shape(poly.map(([x, z]) => new THREE.Vector2(x, z)));
    const g = new THREE.ShapeGeometry(shape);
    g.rotateX(Math.PI / 2);
    const amount = Math.max(0, Math.min(1, m.props.amount ?? 0.9));
    const mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ name: 'nk_wetground', side: THREE.DoubleSide }));
    mesh.position.y = m.pos.y + 0.04;
    mesh.name = 'water_wetground';
    mesh.layers.set(5);
    mesh.userData.nkWet = [amount, m.props.puddle ? 1 : 0];
    mesh.userData.nkWater = true;
    ctx.scene.add(mesh);
    wet.push(mesh);
  }
}

function setTier(name) {
  if (!TIERS[name]) return;
  tierName = name;
  const tier = TIERS[name];
  for (const s of sheets) s.setTier(tier);
  fallBatch.rebuild(falls, tier);
  ripples.setSize(enabled ? tier.ripples : 0);
  shared.uWGlow.value.x = enabled && tier.glow ? 1 : 0;
  for (const l of life) {
    if (tier.life && !l.mesh) l.mesh = createLife(ctxRef, l.sheet, l.kinds);
    if (l.mesh) l.mesh.visible = !!tier.life && enabled;
  }
  lightCount = -1;
  if (baked) bake();
}

function bake() {
  if (!sheets.length) return;
  for (const s of sheets) s.bake();
  glow.bake();
  baked = true;
}

function refreshLights() {
  const L = ctxRef.lights;
  if (!L?.all) return;
  lightCount = L.count;
  for (const s of sheets) s.setLights(L.all, L.unit || 62);
}

function setEnabled(on) {
  enabled = !!on;
  for (const s of sheets) s.mesh.visible = enabled;
  fallBatch.group.visible = enabled;
  if (jetBatch.mesh) jetBatch.mesh.visible = enabled;
  setTier(tierName);
}

export default {
  id: 'water',
  async init(ctx) {
    if (ctxRef === ctx) return; // a second init of the same park adds nothing
    ctxRef = ctx;
    ensureNoise();
    glow = createGlow(ctx);
    ripples = createRipples(ctx);
    fallBatch = createFallBatch(ctx);
    jetBatch = createJetBatch(ctx);
    build(ctx);
    setTier(ctx.post?.quality || ctx.state?.get?.('quality2', 'medium') || 'medium');
    refreshLights();
    ctx.lights?.onStatic(() => { bake(); refreshLights(); });
    ctx.water = {
      sheets, falls, fountains, ripples, shared, styles: STYLES, tiers: TIERS,
      get tier() { return tierName; },
      setTier, bake,
      /** A ring on the water at (x, z): { speed, life, height, width }. */
      ripple: (x, z, o) => ripples.ring(x, z, o),
      /** Leave a wake behind an Object3D that floats. */
      track: (o, opts) => ripples.track(o, opts),
      /** Everything the module draws, on or off (for measuring what it costs). */
      set enabled(v) { setEnabled(v); },
      get enabled() { return enabled; },
      get stats() {
        return { sheets: sheets.length, falls: falls.length, fountains: fountains.length, wet: wet.length, tier: tierName, ripplePass: ripples.active ? 1 : 0, baked };
      },
    };
    console.info(`[water] ${sheets.length} sheets, ${falls.length} falls, ${fountains.length} fountains, ${wet.length} wet patches`);
  },
  update(dt, t) {
    const ctx = ctxRef;
    if (!ctx) return;
    shared.uWTime.value = t;
    const q = ctx.post?.quality;
    if (q && q !== tierName) setTier(q);
    if (!enabled) return;
    if ((lightTimer -= dt) <= 0) {
      lightTimer = 1.5;
      if (ctx.lights && ctx.lights.count !== lightCount) refreshLights();
      // the far versions of the lands carry their own flat water: ours is drawn at every distance
      if (!farDone && ctx.far?.holder && sheets.length) {
        farDone = true;
        const zones = new Set(sheets.map((s) => s.zone));
        ctx.far.holder.traverse((o) => {
          const z = /^far_(\w+)_water$/.exec(o.name);
          if (z && zones.has(z[1])) o.material = invisible(o.material);
        });
      }
      // the boats of the lagoon ride leave wakes (rides/boat.js keeps them in a group of this name)
      const boats = ctx.scene.getObjectByName('rides_boat');
      if (boats && boats !== boatsFound) {
        boatsFound = boats;
        for (const b of boats.children) if (b.isGroup || b.isObject3D && b.children.length > 1) ripples.track(b, { height: 1, every: 0.5, beam: 1.3 });
      }
      // and anything big that sails (it only leaves a wake while it moves)
      if (!shipsDone && ctx.world?.started !== false) {
        shipsDone = true;
        let n = 0;
        ctx.scene.traverse((o) => { if (n < 4 && !o.isMesh && /galleon|pirate_?ship|ship_ride/i.test(o.name) && /^DYN__|ride/i.test(o.name + (o.parent?.name || ''))) { n++; ripples.track(o, { height: 1.2, every: 1, beam: 5, spread: 0.5, life: 10 }); } });
      }
    }
    // small water far away is not worth a draw call each: a bowl goes at about 70 m, a basin at 100, the lagoon never
    if ((cullTimer -= dt) <= 0) {
      cullTimer = 0.25;
      ctx.camera.getWorldPosition(camPos);
      for (const sh of sheets) sh.mesh.visible = Math.hypot(camPos.x - sh.centre.x, camPos.y - sh.y, camPos.z - sh.centre.z) < 60 + sh.radius * 10;
    }
    ripples.update(dt, t, ctx.camera);
  },
};
