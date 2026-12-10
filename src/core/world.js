// Manifest, zone geometry, marks, paths and 2D collision.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

export const ZONES = ['hub', 'court', 'hexwood', 'circuit', 'lagoon', 'revue'];

// three space: x east, z = -north. Footprints, portals and the culling table come from data/layout.json,
// which blender/scripts/park.py writes (docs/remodel_plan.md).
const BOUNDS = { x0: -100, x1: 100, z0: -104, z1: 100 };
const CELL = 8;
const WALK_CELL = 4;
// A walker climbs a ledge up to STEP, will not walk off a drop deeper than DROP, and treats a collider with a
// height range as solid only where the range overlaps the body (feet + 0.35 .. feet + 1.6).
export const STEP = 0.55;
export const DROP = 1.25;
// Thin things zones place with nk.prop() get a small collider of their own.
const PROP_RADIUS = {
  lamp: 0.24, lamp_double: 0.26, banner: 0.18, tree_blossom: 0.34, tree_wisteria: 0.34, tree_pine: 0.45,
  barrel: 0.38, flower_urn: 0.38, signpost: 0.22, candelabra: 0.22, rope_post: 0.14, bin: 0.3,
  tree_oak: 0.5, tree_willow: 0.45, tree_birch: 0.25, tree_maple: 0.4, topiary_cone: 0.45, topiary_ball: 0.4,
  rock_large: 1.0,
};

export async function createWorld({ scene, onProgress = () => {} }) {
  const loader = new GLTFLoader();
  const manifest = [];
  const nodes = new Map();
  const zoneRoots = {};
  const paths = new Map();
  let done = 0;
  let layout = null;
  try {
    const r = await fetch('data/layout.json', { cache: 'no-cache' });
    if (r.ok) layout = await r.json();
  } catch (e) { console.warn('[world] layout.json unreadable', e); }
  if (layout?.bounds) [BOUNDS.x0, BOUNDS.x1, BOUNDS.z0, BOUNDS.z1] = layout.bounds;
  const REGIONS = [];
  for (const z of layout?.order || []) {
    for (const [x0, x1, z0, z1] of layout.zones[z].rects) REGIONS.push([z, x0, x1, z0, z1]);
  }
  const total = ZONES.length * 2;
  const step = (label) => onProgress(++done / total, label);

  const lists = await Promise.all(ZONES.map(async (z) => {
    try {
      const r = await fetch(`data/manifest/${z}.json`, { cache: 'no-cache' });
      if (!r.ok) throw new Error(`${r.status}`);
      const j = await r.json();
      return j.map((m) => ({ ...m, zone: z }));
    } catch (e) {
      console.warn(`[world] manifest "${z}" missing (${e.message})`);
      return [];
    } finally {
      step('Reading tonight\'s programme');
    }
  }));
  for (const l of lists) for (const m of l) manifest.push(m);

  function load(url) {
    return loader.loadAsync(url).catch((e) => {
      console.warn(`[world] could not load ${url}: ${e?.message || e}`);
      return null;
    });
  }

  await Promise.all(ZONES.map(async (z) => {
    const gltf = await load(`assets/glb/${z}.glb`);
    step('Raising the night scenery');
    if (!gltf) return;
    const root = gltf.scene;
    root.name = `zone_${z}`;
    root.userData.zone = z;
    scene.add(root);
    zoneRoots[z] = root;
    root.traverse((o) => { if (o.name && !nodes.has(o.name)) nodes.set(o.name, o); });
    // skyline pieces stay drawn when the land itself is culled (nk.sky(), or a DYN group with vis="sky")
    const skyRoot = new THREE.Group();
    skyRoot.name = `zone_${z}_sky`;
    skyRoot.userData.zone = z;
    const lift = [];
    for (const c of root.children) {
      const dyn = c.name.startsWith('DYN__') && manifest.find((m) => m.kind === 'DYN' && m.zone === z && `DYN__${m.id}` === c.name);
      if (c.name.startsWith('SKY__') || dyn?.props?.vis === 'sky') lift.push(c);
    }
    for (const c of lift) skyRoot.add(c);
    scene.add(skyRoot);
  }));

  // ------------------------------------------------------------ marks
  const byKind = new Map();
  for (const m of manifest) {
    if (!byKind.has(m.kind)) byKind.set(m.kind, []);
    byKind.get(m.kind).push(m);
  }
  const view = (m) => ({
    kind: m.kind, id: m.id, pos: new THREE.Vector3(...m.pos), yaw: m.yaw || 0, props: m.props || {}, zone: m.zone,
  });
  const marks = (kind, id) => (byKind.get(kind) || []).filter((m) => id === undefined || m.id === id).map(view);
  const mark = (kind, id) => {
    const m = (byKind.get(kind) || []).find((x) => id === undefined || x.id === id);
    return m ? view(m) : null;
  };

  // ------------------------------------------------------------ colliders
  const grid = new Map();
  const key = (i, j) => (i + 512) * 1024 + (j + 512);
  function insert(c, ex, ez) {
    for (let i = Math.floor((c.x - ex) / CELL); i <= Math.floor((c.x + ex) / CELL); i++) {
      for (let j = Math.floor((c.z - ez) / CELL); j <= Math.floor((c.z + ez) / CELL); j++) {
        const k = key(i, j);
        if (!grid.has(k)) grid.set(k, []);
        grid.get(k).push(c);
      }
    }
  }
  function addCircle(x, z, r, y0 = -Infinity, y1 = Infinity) { insert({ box: false, x, z, r, y0, y1 }, r, r); }
  function addBox(x, z, w, d, yaw, y0 = -Infinity, y1 = Infinity) {
    const c = Math.cos(yaw), s = Math.sin(yaw), hw = w / 2, hd = d / 2;
    insert({ box: true, x, z, hw, hd, c, s, y0, y1 }, Math.abs(c) * hw + Math.abs(s) * hd, Math.abs(s) * hw + Math.abs(c) * hd);
  }
  for (const m of byKind.get('COLLIDER') || []) {
    const p = m.props || {};
    if (m.id === 'circle') addCircle(m.pos[0], m.pos[2], p.r || 0.5, p.y0, p.y1);
    else addBox(m.pos[0], m.pos[2], p.w || 1, p.d || 1, m.yaw || 0, p.y0, p.y1);
  }
  for (const m of byKind.get('PROP') || []) {
    const r = PROP_RADIUS[m.id];
    if (r) addCircle(m.pos[0], m.pos[2], r * (m.props?.scale || 1), m.pos[1] - 0.8, m.pos[1] + 2.6);
  }

  // ------------------------------------------------------------ ground
  // Each land exports a height field over its footprint (GROUND mark) plus walkable triangles for decks,
  // stairs, ramps and bridges. ground(x, z, y) is the highest surface not more than STEP above y.
  const fields = [];
  const walkGrid = new Map();
  const walks = [];
  for (const m of byKind.get('GROUND') || []) {
    const p = m.props || {};
    if (p.heights) fields.push({ x0: p.x0, n0: p.north0, nx: p.nx, ny: p.ny, cell: p.cell || 1, h: Int16Array.from(p.heights), holes: new Set(p.holes || []) });
    for (const t of p.walks || []) {
      const i = walks.length;
      walks.push(t);
      const xs = [t[0], t[3], t[6]], zs = [t[2], t[5], t[8]];
      for (let a = Math.floor(Math.min(...xs) / WALK_CELL); a <= Math.floor(Math.max(...xs) / WALK_CELL); a++) {
        for (let b = Math.floor(Math.min(...zs) / WALK_CELL); b <= Math.floor(Math.max(...zs) / WALK_CELL); b++) {
          const k = key(a, b);
          if (!walkGrid.has(k)) walkGrid.set(k, []);
          walkGrid.get(k).push(i);
        }
      }
    }
  }
  const hasGround = fields.length > 0 || walks.length > 0;
  function fieldHeight(x, z) {
    for (const f of fields) {
      const u = (x - f.x0) / f.cell, v = (-z - f.n0) / f.cell;
      if (u < 0 || v < 0 || u > f.nx - 1 || v > f.ny - 1) continue;
      const i = Math.min(f.nx - 2, Math.floor(u)), j = Math.min(f.ny - 2, Math.floor(v));
      if (f.holes.has(j * (f.nx - 1) + i)) continue;
      const h00 = f.h[j * f.nx + i], h10 = f.h[j * f.nx + i + 1], h11 = f.h[(j + 1) * f.nx + i + 1], h01 = f.h[(j + 1) * f.nx + i];
      if (h00 === -32768 || h10 === -32768 || h11 === -32768 || h01 === -32768) continue;
      const a = u - i, b = v - j;
      return (a >= b ? h00 + a * (h10 - h00) + b * (h11 - h10) : h00 + a * (h11 - h01) + b * (h01 - h00)) / 100;
    }
    return null;
  }
  const cand = [];
  /** Height of the walkable surface at (x, z) for someone whose feet are at y (omit y for the topmost). */
  function ground(x, z, y) {
    cand.length = 0;
    const t = fieldHeight(x, z);
    if (t !== null) cand.push(t);
    const cell = walkGrid.get(key(Math.floor(x / WALK_CELL), Math.floor(z / WALK_CELL)));
    if (cell) {
      for (const i of cell) {
        const w = walks[i];
        const d = (w[5] - w[8]) * (w[0] - w[6]) + (w[6] - w[3]) * (w[2] - w[8]);
        if (Math.abs(d) < 1e-9) continue;
        const a = ((w[5] - w[8]) * (x - w[6]) + (w[6] - w[3]) * (z - w[8])) / d;
        const b = ((w[8] - w[2]) * (x - w[6]) + (w[0] - w[6]) * (z - w[8])) / d;
        const c = 1 - a - b;
        if (a < -1e-6 || b < -1e-6 || c < -1e-6) continue;
        cand.push(a * w[1] + b * w[4] + c * w[7]);
      }
    }
    if (!cand.length) return 0;
    let best = -Infinity, low = Infinity;
    const top = y === undefined ? Infinity : y + STEP;
    for (const h of cand) {
      if (h <= top && h > best) best = h;
      if (h < low) low = h;
    }
    return best === -Infinity ? low : best;
  }

  function push(pos, radius, c) {
    if (pos.y + 1.6 < c.y0 || pos.y + 0.35 > c.y1) return false;
    if (!c.box) {
      const dx = pos.x - c.x, dz = pos.z - c.z, min = c.r + radius;
      const d2 = dx * dx + dz * dz;
      if (d2 >= min * min) return false;
      const d = Math.sqrt(d2);
      if (d < 1e-5) { pos.x = c.x + min; return true; }
      pos.x = c.x + (dx / d) * min;
      pos.z = c.z + (dz / d) * min;
      return true;
    }
    const dx = pos.x - c.x, dz = pos.z - c.z;
    let lx = dx * c.c - dz * c.s;
    let lz = dx * c.s + dz * c.c;
    const qx = Math.max(-c.hw, Math.min(c.hw, lx));
    const qz = Math.max(-c.hd, Math.min(c.hd, lz));
    const ex = lx - qx, ez = lz - qz;
    const d2 = ex * ex + ez * ez;
    if (d2 >= radius * radius) return false;
    if (d2 > 1e-8) {
      const d = Math.sqrt(d2);
      lx = qx + (ex / d) * radius;
      lz = qz + (ez / d) * radius;
    } else if (c.hw - Math.abs(lx) < c.hd - Math.abs(lz)) {
      lx = (lx < 0 ? -1 : 1) * (c.hw + radius);
    } else {
      lz = (lz < 0 ? -1 : 1) * (c.hd + radius);
    }
    pos.x = c.x + lx * c.c + lz * c.s;
    pos.z = c.z - lx * c.s + lz * c.c;
    return true;
  }

  function collide(pos, radius = 0.4) {
    for (let pass = 0; pass < 3; pass++) {
      let hit = false;
      const i0 = Math.floor((pos.x - radius) / CELL), i1 = Math.floor((pos.x + radius) / CELL);
      const j0 = Math.floor((pos.z - radius) / CELL), j1 = Math.floor((pos.z + radius) / CELL);
      for (let i = i0; i <= i1; i++) {
        for (let j = j0; j <= j1; j++) {
          const cell = grid.get(key(i, j));
          if (cell) for (const c of cell) hit = push(pos, radius, c) || hit;
        }
      }
      if (!hit) break;
    }
    pos.x = Math.max(BOUNDS.x0 + radius, Math.min(BOUNDS.x1 - radius, pos.x));
    pos.z = Math.max(BOUNDS.z0 + radius, Math.min(BOUNDS.z1 - radius, pos.z));
    return pos;
  }

  const probe = new THREE.Vector3();
  function blocked(pos, radius = 0.2) {
    probe.copy(pos);
    collide(probe, radius);
    return Math.abs(probe.x - pos.x) + Math.abs(probe.z - pos.z) > 1e-4;
  }

  function path(id) {
    if (paths.has(id)) return paths.get(id);
    const m = (byKind.get('PATH') || []).find((x) => x.id === id);
    const pts = m?.props?.points;
    if (!pts || pts.length < 2) return null;
    const closed = !!m.props.closed;
    const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), closed, 'centripetal');
    curve.arcLengthDivisions = Math.max(200, pts.length * 12);
    const out = { curve, closed, length: curve.getLength(), props: m.props };
    paths.set(id, out);
    return out;
  }

  function zoneAt(p) {
    for (const [id, x0, x1, z0, z1] of REGIONS) {
      if (p.x >= x0 && p.x <= x1 && p.z >= z0 && p.z <= z1) return id;
    }
    return 'hub';
  }

  /**
   * Walk: move pos by (dx, dz) on the ground. Refuses a step that climbs more than a walker can (walls, steep
   * banks, kerbs over STEP) or drops off a ledge deeper than DROP, and slides along instead. pos.y is set to
   * the ground. Returns true if it moved. Everyone who walks freely (player, mascots) should use this.
   */
  const trial = new THREE.Vector3();
  function tryStep(pos, dx, dz, radius) {
    trial.set(pos.x + dx, pos.y, pos.z + dz);
    collide(trial, radius);
    const g = ground(trial.x, trial.z, pos.y);
    const run = Math.hypot(trial.x - pos.x, trial.z - pos.z);
    if (g - pos.y > Math.min(STEP, 0.14 + run * 1.3) || pos.y - g > DROP) return false;
    if (waters.length && inWater(trial.x, trial.z, g) && !inWater(pos.x, pos.z, pos.y)) return false;
    pos.set(trial.x, g, trial.z);
    return true;
  }
  // WATER marks: sheets nobody wades into (props.poly = [[x, z]...], pos.y = the surface)
  const waters = (byKind.get('WATER') || []).map((m) => {
    const poly = m.props.poly;
    return { poly, y: m.pos[1], x0: Math.min(...poly.map((q) => q[0])), x1: Math.max(...poly.map((q) => q[0])),
      z0: Math.min(...poly.map((q) => q[1])), z1: Math.max(...poly.map((q) => q[1])) };
  });
  function inWater(x, z, y) {
    for (const w of waters) {
      if (x < w.x0 || x > w.x1 || z < w.z0 || z > w.z1 || y > w.y - 0.25 || y < w.y - 30) continue;
      let inside = false;
      for (let i = 0, j = w.poly.length - 1; i < w.poly.length; j = i++) {
        const a = w.poly[i], b = w.poly[j];
        if ((a[1] > z) !== (b[1] > z) && x < ((b[0] - a[0]) * (z - a[1])) / (b[1] - a[1]) + a[0]) inside = !inside;
      }
      if (inside) return true;
    }
    return false;
  }
  function walk(pos, dx, dz, radius = 0.4) {
    if (!hasGround) { pos.x += dx; pos.z += dz; collide(pos, radius); return true; }
    return tryStep(pos, dx, dz, radius) || (Math.abs(dx) > 1e-6 && tryStep(pos, dx, 0, radius))
      || (Math.abs(dz) > 1e-6 && tryStep(pos, 0, dz, radius));
  }

  /**
   * Debugging (window.__nk.world.reach()): flood-fills everywhere a walker can get to from the spawn on a 1 m
   * grid, across levels, then says which gameplay marks nobody can reach. Run it after every land build.
   * Returns { cells, unreachable: ['KIND:id zone (x, north, y)'], cellsByZone }.
   */
  function reach(from, kinds = ['RIDE', 'SHOP', 'STALL', 'GAME', 'SHOW', 'PHOTO', 'STAMP', 'MASCOT', 'DATE'], near = 3.5) {
    const start = from || new THREE.Vector3(...(layout?.spawn.pos || [0, 0, 0]));
    start.y = ground(start.x, start.z, start.y);
    const key = (x, z, y) => `${Math.round(x)},${Math.round(z)},${Math.round(y / 1.5)}`;
    const seen = new Map([[key(start.x, start.z, start.y), start.clone()]]);
    const queue = [start.clone()];
    const p = new THREE.Vector3();
    const DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
    while (queue.length) {
      const c = queue.pop();
      for (const [dx, dz] of DIRS) {
        p.copy(c);
        const tx = Math.round(c.x) + dx, tz = Math.round(c.z) + dz;
        for (let i = 0; i < 6; i++) {
          const ex = tx - p.x, ez = tz - p.z, d = Math.hypot(ex, ez);
          if (d < 0.05) break;
          const st = Math.min(0.3, d);
          walk(p, (ex / d) * st, (ez / d) * st, 0.4);
        }
        if (Math.hypot(tx - p.x, tz - p.z) > 0.45) continue;
        const k = key(p.x, p.z, p.y);
        if (seen.has(k)) continue;
        seen.set(k, p.clone());
        queue.push(p.clone());
      }
    }
    const cells = [...seen.values()];
    const unreachable = [];
    for (const kind of kinds) {
      for (const m of byKind.get(kind) || []) {
        const ok = cells.some((c) => Math.abs(c.x - m.pos[0]) < near && Math.abs(c.z - m.pos[2]) < near && Math.abs(c.y - m.pos[1]) < 1.2);
        if (!ok) unreachable.push(`${kind}:${m.id} ${m.zone} (${m.pos[0].toFixed(0)}, ${(-m.pos[2]).toFixed(0)}, ${m.pos[1].toFixed(1)})`);
      }
    }
    const cellsByZone = {};
    for (const c of cells) { const z = zoneAt(c); cellsByZone[z] = (cellsByZone[z] || 0) + 1; }
    return { cells: cells.length, unreachable, cellsByZone, list: cells };
  }

  // ------------------------------------------------------------ culling
  // The park is dense and its buildings are full-detail, so only the land the camera is in (plus lands it is
  // about to enter) draws its street-level scenery. Skyline pieces are always drawn. See docs/remodel_plan.md.
  const zoneInfo = layout?.zones || {};
  const chunks = [];
  const zoneShown = {};
  const camPos = new THREE.Vector3();
  let visTimer = 0, forced = null, allShown = false;
  function rectDistance(z, p) {
    let best = Infinity;
    for (const [x0, x1, z0, z1] of zoneInfo[z]?.rects || []) {
      best = Math.min(best, Math.hypot(Math.max(x0 - p.x, 0, p.x - x1), Math.max(z0 - p.z, 0, p.z - z1)));
    }
    return best;
  }
  // ---- occlusion. OCCLUDER marks are upright opaque rectangles (house blocks, walls, cliffs). Every update
  // they are drawn into a horizon buffer around the camera: per compass bin, up to OK entries of
  // (distance, tangent of the top, tangent of the bottom). A chunk whose every bin holds a nearer entry
  // covering its whole height is hidden. Everything errs towards drawing.
  const occluders = (byKind.get('OCCLUDER') || []).map((m) => ({
    zone: m.zone, ax: m.props.a[0], az: m.props.a[1], bx: m.props.b[0], bz: m.props.b[1], y0: m.props.y0, y1: m.props.y1,
  }));
  const OB = 900, OK = 6, OSTEP = (Math.PI * 2) / OB, OCC_RANGE = 140;
  const occD = new Float32Array(OB * OK), occTop = new Float32Array(OB * OK), occBot = new Float32Array(OB * OK);
  const occN = new Uint8Array(OB);
  let occOn = true;
  function buildHorizon(p) {
    occN.fill(0);
    for (const o of occluders) {
      if (zoneShown[o.zone] === false || p.y > o.y1 - 0.3) continue;
      let ax = o.ax - p.x, az = o.az - p.z, bx = o.bx - p.x, bz = o.bz - p.z;
      const ex = bx - ax, ez = bz - az, L2 = ex * ex + ez * ez;
      const t = Math.max(0, Math.min(1, -(ax * ex + az * ez) / L2));
      if (Math.hypot(ax + ex * t, az + ez * t) > OCC_RANGE) continue;
      let a0 = Math.atan2(az, ax), d = Math.atan2(bz, bx) - a0;
      if (d > Math.PI) d -= Math.PI * 2; else if (d < -Math.PI) d += Math.PI * 2;
      if (d < 0) { a0 += d; d = -d; }
      const i0 = Math.ceil(a0 / OSTEP) + 1, i1 = Math.floor((a0 + d) / OSTEP) - 1;
      const den0 = ax * ez - az * ex; // cross(a, e)
      for (let i = i0; i <= i1; i++) {
        const th = i * OSTEP, cx = Math.cos(th), cz = Math.sin(th);
        const den = cx * ez - cz * ex;
        if (Math.abs(den) < 1e-6) continue;
        const dist = (den0 / den) * 1.04;
        if (dist < 0.6) continue;
        const bin = ((i % OB) + OB) % OB, n = occN[bin];
        let k = n;
        const tan = (o.y1 - p.y) / dist;
        if (n === OK) { // full: keep the entries that reach highest
          let low = 0;
          for (let j = 1; j < OK; j++) if (occTop[bin * OK + j] < occTop[bin * OK + low]) low = j;
          if (occTop[bin * OK + low] >= tan) continue;
          k = low;
        } else occN[bin] = n + 1;
        occD[bin * OK + k] = dist; occTop[bin * OK + k] = (o.y1 - p.y) / dist; occBot[bin * OK + k] = (o.y0 - p.y) / dist;
      }
    }
  }
  function occluded(box, p) {
    const dx = Math.max(box.min.x - p.x, 0, p.x - box.max.x), dz = Math.max(box.min.z - p.z, 0, p.z - box.max.z);
    const dmin = Math.hypot(dx, dz);
    if (dmin < 2) return false;
    const mx = (box.min.x + box.max.x) / 2 - p.x, mz = (box.min.z + box.max.z) / 2 - p.z;
    const mid = Math.atan2(mz, mx);
    let lo = 0, hi = 0, dmax = 0;
    for (let c = 0; c < 4; c++) {
      const x = (c & 1 ? box.max.x : box.min.x) - p.x, z = (c & 2 ? box.max.z : box.min.z) - p.z;
      let a = Math.atan2(z, x) - mid;
      if (a > Math.PI) a -= Math.PI * 2; else if (a < -Math.PI) a += Math.PI * 2;
      if (a < lo) lo = a; if (a > hi) hi = a;
      dmax = Math.max(dmax, Math.hypot(x, z));
    }
    const top = (box.max.y - p.y) / (box.max.y > p.y ? dmin : dmax), bot = (box.min.y - p.y) / (box.min.y < p.y ? dmin : dmax);
    const i0 = Math.floor((mid + lo) / OSTEP) - 1, i1 = Math.ceil((mid + hi) / OSTEP) + 1;
    for (let i = i0; i <= i1; i++) {
      const bin = ((i % OB) + OB) % OB, n = occN[bin];
      let ok = false;
      for (let j = 0; j < n && !ok; j++) {
        const k = bin * OK + j;
        ok = occD[k] < dmin && occTop[k] >= top && occBot[k] <= bot;
      }
      if (!ok) return false;
    }
    return true;
  }

  const vis = {
    chunks, zoneShown,
    /** meshes: Object3D[]; zone; box (THREE.Box3) or centre (Vector3); limit in metres; sky = always drawn */
    register(c) { chunks.push(c); visTimer = 0; return c; },
    /** null = automatic; 'all' or a list of zone ids = draw exactly these (rides with a view use it) */
    force(v) { forced = v; visTimer = 0; },
    zoneVisible: (z) => zoneShown[z] !== false,
    showAll() {
      allShown = true;
      for (const z of ZONES) { if (zoneRoots[z]) zoneRoots[z].visible = true; }
      for (const c of chunks) for (const m of c.meshes) m.visible = true;
    },
    update(dt, camera, renderer) {
      if (!layout) return;
      if (renderer?.shadowMap.needsUpdate) { vis.showAll(); return; } // the moon's shadow map needs everything
      visTimer -= dt;
      if (visTimer > 0 && !allShown) return;
      visTimer = 0.1;
      allShown = false;
      const p = camera.getWorldPosition(camPos);
      const here = zoneAt(p);
      const high = Math.max(0, p.y - ground(p.x, p.z) - 9) * 7; // from up high you see over the roofs
      for (const z of ZONES) {
        let show;
        if (forced === 'all') show = true;
        else if (forced) show = forced.includes(z);
        else show = z === here || (zoneInfo[here]?.sees || []).includes(z) || rectDistance(z, p) < (zoneInfo[z]?.reveal ?? 30) + high;
        zoneShown[z] = show;
        if (zoneRoots[z]) zoneRoots[z].visible = show;
      }
      const useOcc = occOn && occluders.length > 0 && forced !== 'all';
      if (useOcc) buildHorizon(p);
      vis.hidden = 0;
      for (const c of chunks) {
        let show = c.sky || zoneShown[c.zone] !== false;
        if (show && c.limit !== undefined && c.limit !== Infinity) {
          const d = c.box ? c.box.distanceToPoint(p) : Math.hypot(c.centre.x - p.x, c.centre.z - p.z);
          show = d < c.limit;
        }
        if (show && useOcc && c.box && occluded(c.box, p)) { show = false; vis.hidden++; }
        for (const m of c.meshes) m.visible = show;
      }
    },
    hidden: 0,
    occ: { occluders, occD, occTop, occBot, occN, OB, OK, occluded },
    /** debugging: vis.occlusion(false) draws everything the zone rules allow */
    occlusion(on) { occOn = on; visTimer = 0; },
  };

  return {
    manifest, marks, mark, node: (name) => nodes.get(name) || null, path, collide, blocked, zoneAt, load,
    zoneRoots, loader, addCircle, addBox, ground, walk, inWater, reach, vis, layout, hasGround, bounds: BOUNDS,
  };
}
