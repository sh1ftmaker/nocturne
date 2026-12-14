// Manifest, zone geometry, marks, paths and 2D collision.
import * as THREE from 'three';
import { isTouch } from './touch.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { CHARACTER, capTextures, turns } from './phone.js';
import { lod, setLod, lodZone, NB } from './lod.js';

export const ZONES = ["arrival", "market", "foundry", "cyber", "garden"];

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

/** Pieces that never move and share a material become one mesh: the skyline is drawn in every view. */
function joinByMaterial(root, pieces) {
  const by = new Map(); root.updateMatrixWorld(true);
  for (const c of pieces) c.traverse((o) => { if (o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh && !Array.isArray(o.material) && !o.children.length) { const k = `${o.material.uuid}|${Object.keys(o.geometry.attributes).sort()}`; if (!by.has(k)) by.set(k, []); by.get(k).push(o); } });
  const v = new THREE.Vector3(), nm = new THREE.Matrix3();
  for (const list of by.values()) {
    if (list.length < 2) continue;
    const first = list[0], names = Object.keys(first.geometry.attributes), g = new THREE.BufferGeometry(), total = list.reduce((a, o) => a + o.geometry.attributes.position.count, 0);
    for (const name of names) {
      const n = first.geometry.attributes[name].itemSize, out = new Float32Array(total * n); let at = 0;
      for (const o of list) {
        const a = o.geometry.attributes[name]; nm.getNormalMatrix(o.matrixWorld);
        for (let i = 0; i < a.count; i++, at += n) {
          if (name === 'position' || name === 'normal' || name === 'tangent') {
            v.fromBufferAttribute(a, i); if (name === 'position') v.applyMatrix4(o.matrixWorld); else if (name === 'normal') v.applyMatrix3(nm).normalize(); else v.transformDirection(o.matrixWorld);
            out[at] = v.x; out[at + 1] = v.y; out[at + 2] = v.z; if (n > 3) out[at + 3] = a.getW(i);
          } else for (let k = 0; k < n; k++) out[at + k] = a.getComponent(i, k);
        }
      }
      g.setAttribute(name, new THREE.BufferAttribute(out, n));
    }
    const index = []; let base = 0;
    for (const o of list) { const ix = o.geometry.index, c = o.geometry.attributes.position.count, flip = o.matrixWorld.determinant() < 0; const m = ix ? ix.count : c; for (let i = 0; i < m; i += 3) { const a = ix ? ix.getX(i) : i, b = ix ? ix.getX(i + 1) : i + 1, d = ix ? ix.getX(i + 2) : i + 2; index.push(base + a, base + (flip ? d : b), base + (flip ? b : d)); } base += c; }
    g.setIndex(index);
    const m = new THREE.Mesh(g, first.material); m.name = first.name; m.castShadow = first.castShadow; m.receiveShadow = first.receiveShadow; Object.assign(m.userData, first.userData);
    for (const o of list) { o.removeFromParent(); o.geometry.dispose(); }
    root.add(m);
  }
}

export async function createWorld({ scene, onProgress = () => {} }) {
  const loader = capTextures(new GLTFLoader(), CHARACTER);
  const oneByOne = turns(1); // on a phone a land is read before the next one is fetched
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
  const lodOff = !isTouch() || /[?&]lod=0\b/.test(globalThis.location?.search || '');
  const farIndex = lodOff ? null
    : fetch('assets/glb/far/index.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  await Promise.all(ZONES.map(async (z) => {
    const [gltf, stamp] = await oneByOne(() => loadStamped(`assets/glb/${z}.glb`));
    if (stamps[z]) stamps[z].glb = stamp;
    step('Building the lands');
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
    joinByMaterial(skyRoot, lift.filter((c) => c.name.startsWith('SKY__')));
    scene.add(skyRoot);
  }));
  if (!lodOff) {
    const index = await farIndex;
    const same = (a, b) => Array.isArray(a) && Array.isArray(b) && a[0] === b[0] && a[1] === b[1];
    const stale = [];
    await Promise.all(ZONES.map(async (z) => {
      const e = index?.zones?.[z];
      if (!zoneRoots[z]) return;
      if (!(e && same(stamps[z]?.glb, e.source?.glb))) { stale.push(z); return; }
      // loaded here, before anything is built on it: a land either has its far version or is left alone
      const gltf = await oneByOne(() => loader.loadAsync(`assets/glb/far/${e.file}?v=${e.built || 0}`)).catch(() => null);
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
  let noFloor = false; // the last ground() found nothing to stand on
  /**
   * Height of the walkable surface at (x, z) for someone whose feet are at y (omit y for the topmost).
   * Where there is no surface at all (a hole in a land's terrain with no walk triangle over it: open water,
   * the air beside a ledge, the inside of a cliff) it answers y itself, or 0 without one, so that a camera or
   * a prop asking there stays level; walkers are kept out by walk(), and hasFloor() tells the two apart.
   */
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
    noFloor = cand.length === 0;
    if (noFloor) return y ?? 0;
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
    return 'promise';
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
    if (noFloor) return false; // nothing to stand on: the edge of a holed basin is an edge at any height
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
  /** Is there any walkable surface at (x, z)? False in a terrain hole that no walk triangle covers. */
  function hasFloor(x, z) {
    ground(x, z);
    return !noFloor;
  }
  /** ground() and hasFloor() at once: the height under somebody at height y, or NaN where there is no floor. */
  function floorAt(x, z, y) {
    const h = ground(x, z, y);
    return noFloor ? NaN : h;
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
    // A cell is a 1 m column AND the surface stood on there: the height ground() gives at the column's centre
    // for feet at the walker's height (its own height where the centre has no floor). Heights are compared
    // as they are, never put in buckets: a stair's first treads 0.3 m over a deck are cells of their own
    // exactly when walk() treats them as another surface, at whatever height the deck lies.
    const columns = new Map(); // "x,z" -> heights seen
    const cellsSeen = [];
    const visit = (q) => {
      const cx = Math.round(q.x), cz = Math.round(q.z), k = `${cx},${cz}`;
      const at = ground(cx, cz, q.y);
      const h = noFloor || Math.abs(at - q.y) > STEP ? q.y : at;
      let list = columns.get(k);
      if (!list) columns.set(k, list = []);
      for (const y of list) if (Math.abs(y - h) < 0.05) return false;
      list.push(h);
      cellsSeen.push(q.clone());
      return true;
    };
    visit(start);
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
        if (!visit(p)) continue;
        queue.push(p.clone());
      }
    }
    const cells = cellsSeen;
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
  // A land the camera is not in steps down by the camera's distance from its border (core/lod.js NB): its own
  // far boundary shrinks to nothing within some 25 m, and beyond that boundary its far mesh gives way to its
  // shell, so from the middle of another land it costs about 12,000 triangles. From up high (`high`) and
  // while a ride forces lands on, the distance counts as less or as none; so it does for a land whose gate
  // the camera is looking through (throughGate below).
  // A land without a current far version falls back to the old rule: its street scenery is drawn only when
  // the camera is in it, within its `reveal` metres, or it is listed under `sees`. See docs/remodel_plan.md.
  const zoneInfo = layout?.zones || {};
  const chunks = [];
  const zoneShown = {};
  const farReady = new Set(); // lands whose far mesh is in the scene
  const shellReady = new Set(); // ... and whose shell is
  const camPos = new THREE.Vector3();
  const culledAt = new THREE.Vector3(1e9, 0, 0); // where the camera was at the last culling
  const lastPos = new THREE.Vector3(1e9, 0, 0), livePos = new THREE.Vector3(); // ... and in the last frame
  const LEAP = 4; // metres in one frame: nobody walks or rides that
  let liveCamera = null;
  // A land's own meshes come as one mesh per material and 24 m cell. three culls those by their bounding
  // spheres, which around a camera that stands a few metres from them always reach into the picture: the land
  // BEHIND the camera at a gate was drawn whole (some 200,000 triangles of the Court while looking back into
  // the hub). So every chunk that has a box (land cells, far cells, props, buildings) is also tested as a box
  // against the camera's frustum, every frame (a turn of the head is faster than the culling timer), for the
  // main camera only: the bakes that look from elsewhere call showAll() first.
  const viewFrustum = new THREE.Frustum(), viewMatrix = new THREE.Matrix4();
  const FRUSTUM_TIERS = new Set(['zone', 'far', 'prop', 'full', 'mid']); // what stands still in a box of its own
  // The same pass holds a building to its level. A house is its full model up to D1 from its centre and its
  // reduced one from W1 + 1 m before that (core/lod.js, the shader's tests on the instance's place): outside
  // those distances every pixel of the other model is discarded, but its triangles were drawn, for as long as
  // the 10 Hz culling's margins said "perhaps" (a house of 140,000 triangles standing 33 m away, 0.8 m past D1).
  const viewPos = new THREE.Vector3();
  function frustumPass(camera) {
    viewFrustum.setFromProjectionMatrix(viewMatrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    camera.getWorldPosition(viewPos);
    const { d1, w1 } = lod;
    for (const c of chunks) {
      if (!FRUSTUM_TIERS.has(c.tier) || !c.box || c.sky || !c.on) continue;
      let inView = viewFrustum.intersectsBox(c.box);
      if (inView && c.points) {
        // (a metre to spare: a pass that looks from beside the camera measures a little differently)
        if (c.tier === 'mid') inView = furthest(c.points, viewPos) > d1 - w1 - 2;
        else if (c.hasMid) inView = nearest(c.points, viewPos) < d1 + 1;
      }
      if (inView === c.inView) continue;
      c.inView = inView;
      for (const m of c.meshes) m.visible = inView;
    }
  }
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
  // ---- gates. A gate frames a view into the next land, and that slice has to be the land itself: while the
  // camera looks through one of a land's gates from within NB.gate0 metres (fading out to NB.gate1), that
  // land counts as nearer than it is, up to "the camera is in it". 1 = looking straight through, 0 = not.
  // (From further off the gateway is some 80 pixels wide and shows the land's shell, which keeps the lit
  // fronts behind it: from 40 m and more the two could not be told apart, and the land was 100,000 to
  // 300,000 triangles.)
  const ramp = (x, a, b) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const inZone = (z, x, y) => (zoneInfo[z]?.rects || []).some(([x0, x1, z0, z1]) => x >= x0 && x <= x1 && y >= z0 && y <= z1);
  const gates = {}; // zone -> [{ x, y, z, ax, az }]: the gate and the way into the land through it
  for (const g of layout?.portals || []) {
    for (const z of g.zones) {
      const axis = [[1, 0], [-1, 0], [0, 1], [0, -1]].find(([ax, az]) => inZone(z, g.pos[0] + ax * 3, g.pos[2] + az * 3)
        && !inZone(z, g.pos[0] - ax * 3, g.pos[2] - az * 3));
      if (axis) (gates[z] ||= []).push({ x: g.pos[0], y: g.pos[1] + 2, z: g.pos[2], ax: axis[0], az: axis[1] });
    }
  }
  const camDir = new THREE.Vector3(), lookPoint = new THREE.Vector3();
  function throughGate(zone, p, dir) {
    let best = 0;
    for (const g of gates[zone] || []) {
      const dx = g.x - p.x, dy = g.y - p.y, dz = g.z - p.z;
      const flat = Math.hypot(dx, dz), d = Math.hypot(flat, dy);
      if (flat > NB.gate1 || flat < 1e-3) continue;
      const inView = ramp((dx * dir.x + dy * dir.y + dz * dir.z) / d, 0.45, 0.65); // the gate is in the picture
      const square = ramp((dx * g.ax + dz * g.az) / flat, 0.6, 0.85); // seen through, not along its wall
      best = Math.max(best, inView * square * (1 - ramp(flat, NB.gate0, NB.gate1)));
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

  // Draws the scene's shadow maps without drawing the scene: three renders them inside render(), before the
  // camera's own pass, so the camera here looks at nothing, into a target of one pixel.
  let blindCam = null, blindRT = null;
  function bakeShadows(renderer) {
    // WebGPURenderer updates shadow maps natively inside the main render pass; avoid WebGLRenderTarget blind pass.
    if (renderer?.isWebGPURenderer) return;
    if (!blindCam) {
      blindCam = new THREE.OrthographicCamera(-0.01, 0.01, 0.01, -0.01, 0.01, 0.02);
      blindCam.position.set(0, -9000, 0);
      blindCam.updateMatrixWorld(true);
      blindRT = new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false });
    }
    const target = renderer.getRenderTarget(), bg = scene.background;
    // what is drawn wherever the camera looks (frustumCulled = false: sprites, people, sheets) is not a caster
    const undo = [];
    scene.traverse((o) => {
      if (o.visible && o.frustumCulled === false && (o.isMesh || o.isPoints || o.isLine || o.isSprite) && !o.castShadow && !o.children.length) { o.visible = false; undo.push(o); }
    });
    scene.background = null;
    try {
      renderer.setRenderTarget(blindRT);
      renderer.render(scene, blindCam);
    } finally {
      scene.background = bg;
      for (const o of undo) o.visible = true;
      renderer.setRenderTarget(target);
    }
  }

  const nearest = (points, p) => { let m = Infinity; for (const q of points) m = Math.min(m, q.distanceTo(p)); return m; };
  const furthest = (points, p) => { let m = 0; for (const q of points) m = Math.max(m, q.distanceTo(p)); return m; };
  const farthest = (box, p) => Math.hypot(
    Math.max(Math.abs(p.x - box.min.x), Math.abs(p.x - box.max.x)),
    Math.max(Math.abs(p.y - box.min.y), Math.abs(p.y - box.max.y)),
    Math.max(Math.abs(p.z - box.min.z), Math.abs(p.z - box.max.z)));
  const vis = {
    chunks, zoneShown, lod, lodOff,
    /** how a land the camera is not in steps down (core/lod.js NB); debugging: change it from the console */
    nb: NB,
    /** lands that have a current far version: Map zone -> entry of assets/glb/far/index.json */
    farZones,
    /**
     * meshes: Object3D[]; zone; box (THREE.Box3) or centre (Vector3); sky = always drawn.
     * tier: 'full' | 'mid' | 'far' | 'shell' | 'zone' | 'prop' picks the distance rule (see update); without a tier,
     * `limit` in metres is all there is. hasMid: a full chunk that has a reduced one, both then with
     * points: Vector3[], the centres of their buildings. small: street furniture.
     * tier 'dyn': { node, local (centre in the node's space), radius } for something that moves.
     */
    register(c) { chunks.push(c); visTimer = 0; return c; },
    /** null = automatic; 'all' or a list of zone ids = draw exactly these (rides with a view use it) */
    force(v) { forced = v; visTimer = 0; },
    zoneVisible: (z) => zoneShown[z] !== false,
    /** modules/far.js: the far meshes of these lands are in the scene, so everything else may give way to them */
    enableFar(zones, shells = []) {
      for (const z of zones) farReady.add(z);
      for (const z of shells) shellReady.add(z);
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
        c.inView = undefined;
        for (const m of c.meshes) m.visible = true;
      }
    },
    update(dt, camera, renderer) {
      if (!layout) return;
      const p = camera.getWorldPosition(camPos);
      liveCamera = camera;
      // a camera that leapt (a teleport, a cut) has nothing to dissolve from: the lands take their new level
      // at once, or the far mesh AND the shell of every land that changed are drawn for the length of a fade
      const leapt = p.distanceToSquared(lastPos) > LEAP * LEAP;
      lastPos.copy(p);
      const above = Math.max(0, p.y - ground(p.x, p.z));
      const high = Math.max(0, above - 9) * 7; // from up high you see over the roofs
      // every frame, so that the boundaries glide: each land's own far boundary and shell share
      camera.getWorldDirection(camDir);
      // where a camera that looks down looks at (on the ground, roughly): the lands round that point are its subject
      const lookAt = camDir.y < -0.08 ? lookPoint.copy(p).addScaledVector(camDir, (p.y - ground(p.x, p.z)) / -camDir.y) : null;
      for (const z of farReady) {
        const flat = rectDistance(z, p);
        let away = forced === 'all' || forced?.includes(z) ? 0 : Math.max(0, flat - high);
        // a gate brings the land's own scenery back (its far boundary below), not its far mesh: what lies
        // beyond that boundary in the few degrees a gate frames stays the shell, like the skyline over the
        // wall beside it. (The far mesh of a whole land for one gateway was 100,000 triangles and more.)
        const apart = away;
        if (away > 0) away *= 1 - throughGate(z, p, camDir);
        const own = lodZone(z);
        // from up high a land counts as near, but not one that is far off however it is measured and is not
        // what the camera looks down at (from a wheel or an aerial view, the lands across the park): that
        // one stays its shell
        own.remote = !forced && Math.hypot(flat, above) > (own.remote ? NB.remote0 : NB.remote1)
          && !(lookAt && rectDistance(z, lookAt) < (own.remote ? NB.subject : NB.subject + 10));
        if (own.remote) away = flat;
        // far mesh or shell beyond that boundary: decided with hysteresis (shell from NB.shell1 metres away,
        // far mesh again from NB.shell0), then dissolved over NB.fade seconds, so that standing still never
        // shows a mix of the two
        own.asShell = shellReady.has(z) && (own.remote ? flat : apart) > (own.asShell ? NB.shell0 : NB.shell1);
        own.mix = leapt ? (own.asShell ? 1 : 0)
          : Math.min(1, Math.max(0, (own.mix ?? (own.asShell ? 1 : 0)) + (own.asShell ? dt : -dt) / NB.fade));
        own.set((vis.open?.get(z) ?? 1) * Math.max(0, lod.d2 - NB.slope * Math.max(0, away - NB.grace)), own.mix * own.mix * (3 - 2 * own.mix));
        // a boundary that leapt outwards (the camera swung round to a gate): the chunks follow in this frame
        if (own.d2 > (own.seen ?? 0) + MARGIN) visTimer = 0;
      }
      // The moon's shadow map needs every land shown in full, the picture must not get that: the map is drawn
      // here, by a camera that sees nothing, and the culling below then runs in this same frame.
      if (renderer?.shadowMap.needsUpdate) { vis.showAll(); bakeShadows(renderer); }
      visTimer -= dt;
      // a camera that leapt (teleport, a ride's cut, the photo camera) is culled for in this frame: the margins
      // only cover what someone walks between two updates
      if (visTimer > 0 && !allShown && p.distanceToSquared(culledAt) < MARGIN * MARGIN * 0.25) { frustumPass(camera); return; }
      visTimer = 0.1;
      allShown = false;
      culledAt.copy(p);
      const here = zoneAt(p);
      for (const z of ZONES) {
        // "near": the land is close enough for its small and living things (guests, actors, street furniture).
        // That is what zoneVisible() answers, as it always did.
        let near;
        if (forced === 'all' || !isTouch()) near = true;
        else if (forced) near = forced.includes(z);
        else near = z === here || (zoneInfo[here]?.sees || []).includes(z) || rectDistance(z, p) < (zoneInfo[z]?.reveal ?? 30) + high;
        zoneShown[z] = near;
        // a land with a far version is always drawn, at some level of detail
        if (zoneRoots[z]) zoneRoots[z].visible = near || farReady.has(z);
      }
      const useOcc = occOn && occluders.length > 0 && forced !== 'all';
      if (useOcc) buildHorizon(p);
      vis.hidden = 0;
      const { d1, w1, w2, small } = lod;
      for (const z of farReady) lodZone(z).seen = lodZone(z).d2;
      for (const c of chunks) {
        if (c.tier === 'left') continue;
        const far = farReady.has(c.zone); // beyond D2 this land is its far mesh, or its shell
        const own = far ? lodZone(c.zone) : null;
        // the land's own far boundary; the margin is wider where that boundary moves with the camera
        const d2 = own ? own.d2 : lod.d2, margin = own && own.d2 < lod.d2 ? MARGIN * 2 : MARGIN;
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
            // a heavy one that stands in its land's shell gives way to that once the shell is all there is
            // (beyond its land's far boundary, that is: through a gate the land itself comes back up to there)
            const dd = box.distanceToPoint(p);
            show = dd < Math.max(50, r * 170) * lod.scale && !(c.inShell && own && own.shell >= 1 && dd > own.d2 - w2);
          } else {
            const d = box ? box.distanceToPoint(p) : Math.hypot(c.centre.x - p.x, c.centre.z - p.z);
            const cap = far ? d2 + margin : (c.limit ?? Infinity);
            switch (c.tier) {
              // buildings step from full to reduced by the distance of their centres (c.points)
              case 'full': show = c.hasMid ? d < cap && nearest(c.points, p) < d1 + MARGIN / 2 : d < cap; break;
              case 'mid': show = d < cap && furthest(c.points, p) > d1 - w1 - 1 - MARGIN / 2; break;
              case 'far': show = far && own.shell < 1 && farthest(box, p) > d2 - w2 - margin; break;
              case 'shell': show = far && own.shell > 0 && farthest(box, p) > d2 - w2 - margin; break;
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
          c.inView = undefined;
          for (const m of c.meshes) m.visible = show;
        }
      }
      frustumPass(camera);
    },
    hidden: 0,
    /**
     * Is something of radius r and height h standing at pos (its feet) hidden behind the OCCLUDER marks, seen
     * from where the camera was at the last update? For things that draw themselves (mascots). Errs towards no.
     */
    behind(pos, r = 1.5, h = 3) {
      if (!occOn || !occluders.length || forced === 'all') return false;
      // asked before this frame's update, right after a leap: the horizon is the one round the OLD place and
      // would answer "in plain sight" for everything round the new one. Draw it round where the camera is now.
      if (liveCamera && liveCamera.getWorldPosition(livePos).distanceToSquared(camPos) > LEAP * LEAP) {
        camPos.copy(livePos);
        buildHorizon(camPos);
      }
      dynBox.min.set(pos.x - r, pos.y, pos.z - r);
      dynBox.max.set(pos.x + r, pos.y + h, pos.z + r);
      return occluded(dynBox, camPos);
    },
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
    zoneRoots, loader, addCircle, addBox, ground, hasFloor, floorAt, walk, inWater, reach, vis, layout, hasGround, bounds: BOUNDS,
  };
}
