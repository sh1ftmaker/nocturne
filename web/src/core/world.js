// Manifest, zone geometry, marks, paths and 2D collision.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { lod, setLod } from './lod.js';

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

  // Stamps of what a land's far version was made from, to tell whether that still is what the land is: of the
  // GLB its length and a hash of a sample of its bytes, of the manifest the number and a hash of the marks the
  // far version holds (props and buildings; a change to anything else in the manifest does not matter).
  // KEEP IN STEP with file_stamp() and marks_stamp() in blender/scripts/build_far.py.
  const stamps = {};
  const stampOf = (buffer) => {
    const b = new Uint8Array(buffer);
    const every = Math.max(1, Math.floor(b.length / 65536));
    let h = 0x811c9dc5;
    for (let i = 0; i < b.length; i += every) h = Math.imul(h ^ b[i], 0x01000193);
    return [b.length, h >>> 0];
  };
  const marksStamp = (list) => {
    let h = 0x811c9dc5, n = 0;
    for (const m of list) {
      if (m.kind !== 'PROP' && m.kind !== 'BUILDING') continue;
      const p = m.props || {};
      const numbers = [...m.pos, m.yaw || 0, p.scale || 1].map((v) => Math.floor(Number(v) * 1000 + 0.5));
      const text = [m.kind, m.id, p.vis || '', ...numbers].join('|');
      for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 0x01000193);
      n++;
    }
    return [n, h >>> 0];
  };
  const lists = await Promise.all(ZONES.map(async (z) => {
    try {
      const r = await fetch(`data/manifest/${z}.json`, { cache: 'no-cache' });
      if (!r.ok) throw new Error(`${r.status}`);
      const j = await r.json();
      stamps[z] = { manifest: marksStamp(j) };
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

  // A land's GLB is fetched here (not by the loader) so that its bytes can be stamped.
  async function loadStamped(url) {
    try {
      const r = await fetch(url);
      if (!r.ok) throw new Error(`${r.status}`);
      const bytes = await r.arrayBuffer();
      return [await loader.parseAsync(bytes, THREE.LoaderUtils.extractUrlBase(url)), stampOf(bytes)];
    } catch (e) {
      console.warn(`[world] could not load ${url}: ${e?.message || e}`);
      return [null, null];
    }
  }

  // The far versions of the lands (blender/scripts/build_far.py). One that is missing, or was made from other
  // files than the land has now, is ignored: that land is then culled the old way (see `vis` below).
  // ?lod=0 in the address: no levels of detail at all, everything culled by land as before (for comparison).
  const farZones = new Map();
  const lodOff = /[?&]lod=0\b/.test(globalThis.location?.search || '');
  const farIndex = lodOff ? null
    : fetch('assets/glb/far/index.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  await Promise.all(ZONES.map(async (z) => {
    const [gltf, stamp] = await loadStamped(`assets/glb/${z}.glb`);
    if (stamps[z]) stamps[z].glb = stamp;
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
  if (!lodOff) {
    const index = await farIndex;
    const same = (a, b) => Array.isArray(a) && Array.isArray(b) && a[0] === b[0] && a[1] === b[1];
    const stale = [];
    await Promise.all(ZONES.map(async (z) => {
      const e = index?.zones?.[z];
      if (!zoneRoots[z]) return;
      if (!(e && same(stamps[z]?.glb, e.source?.glb) && same(stamps[z]?.manifest, e.source?.manifest))) { stale.push(z); return; }
      // loaded here, before anything is built on it: a land either has its far version or is left alone
      const gltf = await loader.loadAsync(`assets/glb/far/${e.file}?v=${e.built || 0}`).catch(() => null);
      if (gltf) farZones.set(z, { ...e, gltf });
      else stale.push(z);
    }));
    if (stale.length) {
      console.warn(`[world] no current far version of ${stale.sort().join(', ')}: culled by land as before `
        + '(run blender/scripts/build_far.py after installing a land)');
    }
  }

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

  // ------------------------------------------------------------ culling and levels of detail
  // Every land is drawn from everywhere, at the detail its distance deserves (core/lod.js): full LanternTown
  // models up to D1, their reduced models up to D2, the land's far mesh beyond. The shaders cross-fade per
  // pixel; `vis` keeps a chunk drawn while any of it is on its side of a boundary, plus a margin. On top of
  // that: distance limits for small things and occlusion from OCCLUDER marks. Skyline pieces are always drawn.
  // A land without a current far version falls back to the old rule: its street scenery is drawn only when
  // the camera is in it, within its `reveal` metres, or it is listed under `sees`. See docs/remodel_plan.md.
  const zoneInfo = layout?.zones || {};
  const chunks = [];
  const zoneShown = {};
  const farReady = new Set(); // lands whose far mesh is in the scene
  const camPos = new THREE.Vector3();
  const dynBox = new THREE.Box3();
  const MARGIN = 5; // metres a chunk stays drawn past its boundary: more than anyone moves between two updates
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

  const nearest = (points, p) => { let m = Infinity; for (const q of points) m = Math.min(m, q.distanceTo(p)); return m; };
  const furthest = (points, p) => { let m = 0; for (const q of points) m = Math.max(m, q.distanceTo(p)); return m; };
  const farthest = (box, p) => Math.hypot(
    Math.max(Math.abs(p.x - box.min.x), Math.abs(p.x - box.max.x)),
    Math.max(Math.abs(p.y - box.min.y), Math.abs(p.y - box.max.y)),
    Math.max(Math.abs(p.z - box.min.z), Math.abs(p.z - box.max.z)));
  const vis = {
    chunks, zoneShown, lod, lodOff,
    /** lands that have a current far version: Map zone -> entry of assets/glb/far/index.json */
    farZones,
    /**
     * meshes: Object3D[]; zone; box (THREE.Box3) or centre (Vector3); sky = always drawn.
     * tier: 'full' | 'mid' | 'far' | 'zone' | 'prop' picks the distance rule (see update); without a tier,
     * `limit` in metres is all there is. hasMid: a full chunk that has a reduced one, both then with
     * points: Vector3[], the centres of their buildings. small: street furniture.
     * tier 'dyn': { node, local (centre in the node's space), radius } for something that moves.
     */
    register(c) { chunks.push(c); visTimer = 0; return c; },
    /** null = automatic; 'all' or a list of zone ids = draw exactly these (rides with a view use it) */
    force(v) { forced = v; visTimer = 0; },
    zoneVisible: (z) => zoneShown[z] !== false,
    /** modules/far.js: the far meshes of these lands are in the scene, so everything else may give way to them */
    enableFar(zones) {
      for (const z of zones) farReady.add(z);
      lod.far = farReady.size > 0;
      setLod();
      visTimer = 0;
    },
    showAll() {
      allShown = true;
      for (const z of ZONES) { if (zoneRoots[z]) zoneRoots[z].visible = true; }
      for (const c of chunks) {
        if (c.tier === 'left' || (c.tier === 'dyn' && c.on !== undefined && c.node.visible !== c.on)) continue;
        c.on = true;
        for (const m of c.meshes) m.visible = true;
      }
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
        // "near": the land is close enough for its small and living things (guests, actors, street furniture).
        // That is what zoneVisible() answers, as it always did.
        let near;
        if (forced === 'all') near = true;
        else if (forced) near = forced.includes(z);
        else near = z === here || (zoneInfo[here]?.sees || []).includes(z) || rectDistance(z, p) < (zoneInfo[z]?.reveal ?? 30) + high;
        zoneShown[z] = near;
        // a land with a far version is always drawn, at some level of detail
        if (zoneRoots[z]) zoneRoots[z].visible = near || farReady.has(z);
      }
      const useOcc = occOn && occluders.length > 0 && forced !== 'all';
      if (useOcc) buildHorizon(p);
      vis.hidden = 0;
      const { d1, w1, d2, w2, small } = lod;
      for (const c of chunks) {
        if (c.tier === 'left') continue;
        const far = farReady.has(c.zone); // beyond D2 this land is its far mesh
        let show = c.sky || far || zoneShown[c.zone] !== false;
        let box = c.box;
        if (show && !c.sky) {
          if (c.tier === 'dyn') {
            // a moving part of a ride: its sphere follows it. Drawn while it is more than a few pixels large.
            const e = c.node.matrixWorld.elements;
            const x = e[0] * c.local.x + e[4] * c.local.y + e[8] * c.local.z + e[12];
            const y = e[1] * c.local.x + e[5] * c.local.y + e[9] * c.local.z + e[13];
            const z = e[2] * c.local.x + e[6] * c.local.y + e[10] * c.local.z + e[14];
            const r = c.radius;
            box = dynBox;
            box.min.set(x - r, y - r, z - r);
            box.max.set(x + r, y + r, z + r);
            show = box.distanceToPoint(p) < Math.max(50, r * 170) * lod.scale;
          } else {
            const d = box ? box.distanceToPoint(p) : Math.hypot(c.centre.x - p.x, c.centre.z - p.z);
            const cap = far ? d2 + MARGIN : (c.limit ?? Infinity);
            switch (c.tier) {
              // buildings step from full to reduced by the distance of their centres (c.points)
              case 'full': show = c.hasMid ? nearest(c.points, p) < d1 + MARGIN / 2 : d < cap; break;
              case 'mid': show = d < cap && furthest(c.points, p) > d1 - w1 - 1 - MARGIN / 2; break;
              case 'far': show = far && farthest(box, p) > d2 - w2 - MARGIN; break;
              case 'prop': show = d < (c.small ? Math.min(small + MARGIN, cap) : cap); break;
              case 'zone': show = d < cap; break;
              default: show = c.limit === undefined || d < c.limit;
            }
          }
        }
        if (show && useOcc && box && occluded(box, p)) { show = false; vis.hidden++; }
        if (c.on !== show) {
          // something else hid or showed this object since: it is theirs, leave it alone
          if (c.tier === 'dyn' && c.on !== undefined && c.node.visible !== c.on) { c.tier = 'left'; continue; }
          c.on = show;
          for (const m of c.meshes) m.visible = show;
        }
      }
    },
    hidden: 0,
    occ: { occluders, occD, occTop, occBot, occN, OB, OK, occluded },
    /** debugging: vis.occlusion(false) draws everything the distance rules allow */
    occlusion(on) { occOn = on; visTimer = 0; },
    /** debugging: how many chunks of each tier are drawn right now, and their triangles */
    count() {
      const out = {};
      for (const c of chunks) {
        const k = c.tier || (c.sky ? 'sky' : 'plain');
        const o = out[k] || (out[k] = { chunks: 0, drawn: 0, tris: 0 });
        o.chunks++;
        if (!c.on) continue;
        o.drawn++;
        for (const m of c.meshes) {
          m.traverse((q) => {
            const g = q.geometry;
            if (g) o.tris += ((g.index ? g.index.count : g.attributes.position.count) / 3) * (q.isInstancedMesh ? q.count : 1);
          });
        }
      }
      return out;
    },
  };

  return {
    manifest, marks, mark, node: (name) => nodes.get(name) || null, path, collide, blocked, zoneAt, load,
    zoneRoots, loader, addCircle, addBox, ground, walk, inWater, reach, vis, layout, hasGround, bounds: BOUNDS,
  };
}
