// Where the one-to-one moments happen, and the private nooks themselves.
//
// Everything is read from the manifest, so it moves with the park:
//   DATE  {id, pos, yaw, props:{mascot?, type:'nook'}}   a private spot; pos is its floor centre,
//         yaw the way its open front (and the bench) faces; keep about 3.5 m clear around it
//   RIDE ferris | carousel | boat, STALL <id>, PHOTO <id>, MASCOT <id>
// Only a mascot without a DATE mark falls back to dates.json "fallbackSpots" (used if that spot
// is still clear), and after that to a search for open ground near her.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { glowSprite, glowPoints, heartPoint } from '../rides/kit.js';

const RIDES = { wheel: 'ferris', carousel: 'carousel', boat: 'boat' };
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const front = (yaw, out = V()) => out.set(Math.sin(yaw), 0, Math.cos(yaw));

// ---------------------------------------------------------------- building a nook

function builder() {
  const parts = new Map();
  const mats = new Map();
  const m = new THREE.Matrix4();
  const q = new THREE.Quaternion();
  const e = new THREE.Euler();
  const one = V(1, 1, 1);
  return {
    mat(color, { rough = 0.7, metal = 0, glow = 0 } = {}) {
      const key = `${color}|${rough}|${metal}|${glow}`;
      if (!mats.has(key)) {
        const mat = glow
          ? new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(glow) })
          : new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, side: THREE.DoubleSide });
        mats.set(key, mat);
      }
      return mats.get(key);
    },
    add(geo, mat, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
      const g = geo.index ? geo.toNonIndexed() : geo;
      g.applyMatrix4(m.compose(V(x, y, z), q.setFromEuler(e.set(rx, ry, rz)), one));
      if (!parts.has(mat)) parts.set(mat, []);
      parts.get(mat).push(g);
    },
    finish(group) {
      for (const [mat, list] of parts) {
        const merged = mergeGeometries(list, false);
        if (!merged) continue;
        const mesh = new THREE.Mesh(merged, mat);
        mesh.userData.nkCast = !mat.isMeshBasicMaterial;
        group.add(mesh);
      }
    },
  };
}

/** A hanging drape with soft folds, gathered at the tie-back. */
function drape(width, height, gather, side) {
  const g = new THREE.PlaneGeometry(width, height, 24, 20);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const y = p.getY(i);
    const t = (y + height / 2) / height; // 0 floor, 1 rail
    const pinch = gather * Math.exp(-(((t - 0.42) / 0.2) ** 2));
    const outer = (side * width) / 2;
    p.setXYZ(i, outer + (x - outer) * (1 - pinch), y, Math.sin((x / width) * Math.PI * 9) * 0.07 * (1 - pinch * 0.5));
  }
  g.computeVertexNormals();
  return g;
}

const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
const cyl = (a, b, h, n = 10) => new THREE.CylinderGeometry(a, b, h, n);
const ball = (r, n = 10) => new THREE.SphereGeometry(r, n, Math.max(6, n - 2));

function buildNook(theme) {
  const group = new THREE.Group();
  const b = builder();
  const gold = b.mat('#e6b455', { rough: 0.28, metal: 0.85 });
  const wood = b.mat('#3a1c2c', { rough: 0.5 });
  const velvet = b.mat(theme.drape, { rough: 0.9 });
  const cushion = b.mat(theme.cushion, { rough: 0.85 });
  const rug = b.mat(theme.rug, { rough: 0.95 });
  const warm = b.mat('#ffc98a', { glow: 1.7 });
  const accent = b.mat(theme.accent, { glow: 1.6 });

  // rug with a gold hem
  b.add(new THREE.CircleGeometry(2.35, 48), rug, 0, 0.055, 0, -Math.PI / 2);
  b.add(new THREE.RingGeometry(2.28, 2.35, 64), gold, 0, 0.062, 0, -Math.PI / 2);

  // bench for two
  b.add(box(2.3, 0.1, 0.72), wood, 0, 0.45, -0.62);
  b.add(box(2.18, 0.1, 0.66), cushion, 0, 0.54, -0.6);
  b.add(box(2.3, 0.7, 0.1), wood, 0, 0.9, -1.02, -0.1);
  b.add(box(2.1, 0.5, 0.07), cushion, 0, 0.94, -0.955, -0.1);
  b.add(cyl(0.035, 0.035, 2.34), gold, 0, 1.27, -1.06, 0, 0, Math.PI / 2);
  for (const x of [-1.15, 1.15]) {
    b.add(cyl(0.05, 0.04, 0.42), gold, x, 0.21, -0.35);
    b.add(cyl(0.05, 0.04, 0.42), gold, x, 0.21, -0.9);
    b.add(box(0.12, 0.1, 0.72), wood, x, 0.78, -0.62);
    b.add(cyl(0.025, 0.025, 0.24), gold, x, 0.63, -0.32);
  }

  // canopy frame
  for (const x of [-1.95, 1.95]) {
    for (const z of [-1.4, 0.35]) {
      b.add(cyl(0.055, 0.07, 3.35), gold, x, 1.68, z);
      b.add(ball(0.11), gold, x, 3.42, z);
    }
    b.add(cyl(0.04, 0.04, 1.75), gold, x, 3.3, -0.52, Math.PI / 2);
  }
  b.add(new THREE.TorusGeometry(1.95, 0.05, 8, 48, Math.PI), gold, 0, 3.32, -1.4);
  b.add(cyl(0.04, 0.04, 3.9), gold, 0, 3.32, -1.4, 0, 0, Math.PI / 2);

  // curtains: tied back at the rear corners, drawn along the sides, a scalloped valance on top
  for (const side of [-1, 1]) {
    b.add(drape(1.15, 3.2, 0.55, side), velvet, side * 1.36, 1.66, -1.42);
    b.add(drape(1.7, 3.2, 0.2, side), velvet, side * 1.97, 1.66, -0.52, 0, Math.PI / 2);
    b.add(new THREE.TorusGeometry(0.16, 0.035, 8, 20), gold, side * 1.78, 1.4, -1.38);
  }
  for (let i = 0; i < 7; i++) {
    b.add(new THREE.CircleGeometry(0.29, 16, Math.PI, Math.PI), velvet, -1.65 + i * 0.55, 3.28, -1.36);
  }

  // floor lanterns at the open corners, little ones hung from the rail
  for (const x of [-1.72, 1.72]) {
    b.add(cyl(0.17, 0.2, 0.08), gold, x, 0.1, 0.85);
    b.add(cyl(0.12, 0.12, 0.34, 8), warm, x, 0.31, 0.85);
    for (let k = 0; k < 4; k++) {
      const a = (k / 4) * Math.PI * 2;
      b.add(cyl(0.012, 0.012, 0.36, 5), gold, x + Math.cos(a) * 0.13, 0.31, 0.85 + Math.sin(a) * 0.13);
    }
    b.add(new THREE.ConeGeometry(0.19, 0.16, 8), gold, x, 0.56, 0.85);
  }
  const bulbs = [];
  for (let i = 1; i < 28; i++) {
    const a = (i / 28) * Math.PI;
    bulbs.push(V(Math.cos(a) * 1.9, 3.32 + Math.sin(a) * 1.9, -1.34));
  }
  for (const x of [-1.95, 1.95]) for (let i = 0; i <= 6; i++) bulbs.push(V(x, 3.24 - Math.sin((i / 6) * Math.PI) * 0.18, -1.4 + i * 0.29));
  group.add(glowPoints(bulbs, 0xffd08a, 0.2, 0.95));
  [-1.2, -0.4, 0.4, 1.2].forEach((x, i) => {
    const y = 2.85 - (i % 2) * 0.2;
    b.add(cyl(0.006, 0.006, 3.32 - y, 4), gold, x, (3.32 + y) / 2, -1.3);
    b.add(ball(0.1), i % 2 ? accent : warm, x, y, -1.3);
    const halo = glowSprite(i % 2 ? theme.accent : 0xffb060, 0.75, 0.55);
    halo.position.set(x, y, -1.28);
    group.add(halo);
  });

  extras(theme.motif, { b, group, gold, wood, accent, warm });
  b.finish(group);
  return group;
}

function extras(motif, { b, group, gold, wood, accent, warm }) {
  if (motif === 'shields') {
    for (const x of [-1.95, 1.95]) {
      b.add(new THREE.CircleGeometry(0.26, 6), gold, x * 0.985, 2.55, 0.38, 0, 0, Math.PI / 6);
      b.add(new THREE.CircleGeometry(0.17, 6), b.mat('#b3122f'), x * 0.985, 2.55, 0.39, 0, 0, Math.PI / 6);
    }
  } else if (motif === 'neon') {
    const pts = Array.from({ length: 41 }, (_, i) => {
      const [x, y] = heartPoint((i / 40) * Math.PI * 2, 0.55);
      return V(x, y, 0);
    });
    b.add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), 80, 0.035, 8, true), accent, 0, 4.15, -1.36);
  } else if (motif === 'moon') {
    b.add(new THREE.TorusGeometry(0.42, 0.11, 10, 32, Math.PI * 1.25), warm, 0.2, 4.35, -1.36, 0, 0, Math.PI * 0.55);
    for (const [x, y, z] of [[-1.5, 2.1, 0.2], [1.45, 2.35, -0.1], [-1.2, 2.55, -0.9], [1.1, 1.95, -1.05], [-1.62, 1.5, -0.7]]) {
      b.add(cyl(0.035, 0.035, 0.18, 8), b.mat('#f3e6d0'), x, y, z);
      const flame = glowSprite(0xffb85c, 0.28, 0.95);
      flame.position.set(x, y + 0.15, z);
      group.add(flame);
    }
  } else if (motif === 'helm') {
    b.add(new THREE.TorusGeometry(0.34, 0.04, 8, 28), wood, 0, 4.1, -1.36);
    b.add(ball(0.09), gold, 0, 4.1, -1.36);
    for (let k = 0; k < 8; k++) b.add(cyl(0.022, 0.022, 0.96, 6), wood, 0, 4.1, -1.36, 0, 0, (k / 8) * Math.PI);
  } else if (motif === 'chandelier') {
    b.add(new THREE.TorusGeometry(0.42, 0.025, 8, 32), gold, 0, 3.55, -0.7, Math.PI / 2);
    b.add(cyl(0.012, 0.012, 1.5, 5), gold, 0, 4.1, -1.05, 0.5);
    for (let k = 0; k < 10; k++) {
      const a = (k / 10) * Math.PI * 2;
      b.add(ball(0.045, 8), warm, Math.cos(a) * 0.42, 3.6, -0.7 + Math.sin(a) * 0.42);
      b.add(new THREE.OctahedronGeometry(0.05), b.mat('#ffd7ee', { rough: 0.1, metal: 0.3 }), Math.cos(a) * 0.42, 3.42, -0.7 + Math.sin(a) * 0.42);
    }
  } else if (motif === 'board') {
    b.add(box(0.06, 1.05, 1.15), wood, -1.88, 1.9, -0.35);
    const paper = b.mat('#efe3c4', { rough: 0.9 });
    [[2.15, -0.65, 0.05], [2.1, -0.15, -0.07], [1.7, -0.5, -0.04], [1.65, 0, 0.08]].forEach(([y, z, tilt]) => {
      b.add(box(0.02, 0.34, 0.3), paper, -1.84, y, z, tilt);
      b.add(ball(0.025, 6), b.mat('#b3122f'), -1.82, y + 0.13, z);
    });
  } else if (motif === 'roses') {
    const rose = b.mat('#e8528a', { rough: 0.8 });
    const leaf = b.mat('#1f5a3a', { rough: 0.9 });
    for (let i = 0; i <= 36; i++) {
      const a = (i / 36) * Math.PI;
      const jitter = Math.sin(i * 7.3) * 0.07;
      b.add(ball(0.09 + Math.abs(jitter) * 0.4, 8), i % 3 ? rose : leaf, Math.cos(a) * (1.95 + jitter), 3.32 + Math.sin(a) * (1.95 + jitter), -1.36);
    }
  }
}

// ---------------------------------------------------------------- resolving

export function createSpots(ctx, data, router) {
  const world = ctx.world;
  const nooks = new Map(); // mascot id or 'plaza' -> {pos, yaw, group}
  let built = false;

  const homeOf = (id) => world.mark('MASCOT', id)?.pos || ctx.mascots?.get(id)?.home || null;
  const clearDisk = (c, r) => {
    for (let x = -r; x <= r; x += 0.6) {
      for (let z = -r; z <= r; z += 0.6) {
        if (x * x + z * z <= r * r && !router.free(c.x + x, c.y, c.z + z, 0.25)) return false;
      }
    }
    return true;
  };
  const taken = (p) => [...nooks.values()].some((n) => n.pos.distanceTo(p) < 7);

  function searchNear(home) {
    const lanes = (world.marks('PATH') || []).filter((m) => /^(lane|parade)/.test(m.id))
      .flatMap((m) => { const p = world.path(m.id); return p ? p.curve.getSpacedPoints(Math.ceil(p.length / 2)) : []; });
    const offLanes = (p, d) => lanes.every((q) => Math.hypot(q.x - p.x, q.z - p.z) > d);
    for (const [clear, lane] of [[2.8, 3.5], [2.4, 2], [2, 0]]) {
      for (let r = 8; r <= 34; r += 2) {
        for (let k = 0; k < 24; k++) {
          const a = (k / 24) * Math.PI * 2;
          const pos = V(home.x + Math.sin(a) * r, home.y, home.z + Math.cos(a) * r);
          pos.y = router.ground(pos.x, pos.z, home.y);
          if (taken(pos) || !offLanes(pos, lane) || !clearDisk(pos, clear)) continue;
          return { pos, yaw: Math.atan2(home.x - pos.x, home.z - pos.z) };
        }
      }
    }
    return null;
  }

  function place(key, spot) {
    const theme = data.themes[key] || data.themes.plaza;
    const group = buildNook(theme);
    group.name = `date_nook_${key}`;
    group.position.copy(spot.pos);
    group.rotation.y = spot.yaw;
    group.updateMatrixWorld(true);
    ctx.scene.add(group);
    const local = (x, y, z) => group.localToWorld(V(x, y, z));
    world.addBox?.(local(0, 0, -0.75).x, local(0, 0, -0.75).z, 2.4, 0.9, spot.yaw);
    world.addBox?.(local(0, 0, -1.45).x, local(0, 0, -1.45).z, 4, 0.2, spot.yaw);
    for (const x of [-1.72, 1.72]) world.addCircle?.(local(x, 0, 0.85).x, local(x, 0, 0.85).z, 0.24);
    ctx.lights.add({ pos: local(0, 2.5, 0.7), color: '#ffc58a', intensity: 0.55, radius: 8 });
    ctx.lights.add({ pos: local(0, 2.3, -1), color: theme.accent, intensity: 0.45, radius: 6 });
    nooks.set(key, { ...spot, group, local, key, name: data.places.nook.label });
  }

  /** Build every private spot (once the mascots know where they live). */
  function build() {
    if (built) return;
    built = true;
    const marks = (world.marks('DATE') || []).filter((m) => (m.props.type || 'nook') === 'nook');
    for (const mark of marks) {
      const key = data.mascots[mark.props.mascot] ? mark.props.mascot : mark.id.replace(/^(date|nook)_/, '');
      if (!nooks.has(key)) place(key, { pos: mark.pos.clone(), yaw: mark.yaw });
    }
    for (const key of [...Object.keys(data.mascots), 'plaza']) {
      if (nooks.has(key)) continue;
      const fb = data.fallbackSpots?.[key];
      const home = key === 'plaza' ? null : homeOf(key);
      let spot = null;
      if (fb) {
        const pos = V(fb.pos[0], fb.pos[1], fb.pos[2]);
        if ((!home || home.distanceTo(pos) < 90) && clearDisk(pos, 1.8) && !taken(pos)) spot = { pos, yaw: fb.yaw };
      }
      if (!spot && home) spot = searchNear(home);
      if (spot) place(key, spot);
    }
  }

  function nearest(kind, from, preferred) {
    if (preferred) {
      const m = world.mark(kind, preferred);
      if (m) return m;
    }
    let best = null;
    for (const m of world.marks(kind) || []) {
      const d = m.pos.distanceTo(from);
      if (!best || d < best.d) best = { m, d };
    }
    return best?.m || null;
  }

  /** The nook for this evening: hers, or the plaza one if that is where you both are. */
  function nookFor(id, from) {
    const own = nooks.get(id);
    const plaza = nooks.get('plaza');
    if (plaza && own && world.zoneAt(from) === world.zoneAt(plaza.pos) && own.pos.distanceTo(from) > 60) return plaza;
    return own || plaza || nooks.values().next().value || null;
  }

  /** {type, goal, yaw, ...} or null when the park has nowhere for it. */
  function resolve(id, type, from = homeOf(id)) {
    const cfg = data.mascots[id];
    if (type === 'nook' || type === 'dance') {
      const nook = nookFor(id, from);
      if (!nook) return null;
      return { type, nook, goal: nook.local(0, 0, 1.9).setY(nook.pos.y), yaw: nook.yaw };
    }
    if (RIDES[type]) {
      const mark = world.mark('RIDE', RIDES[type]);
      const ride = ctx.rides?.get?.(RIDES[type]);
      if (!mark || !ride?.companion) return null;
      return { type, ride, goal: mark.pos.clone(), yaw: mark.yaw };
    }
    const mark = type === 'treat' ? nearest('STALL', homeOf(id) || from, cfg.stall) : nearest('PHOTO', homeOf(id) || from, cfg.photo);
    return mark ? { type, mark, goal: mark.pos.clone(), yaw: mark.yaw } : null;
  }

  return {
    build,
    resolve,
    nooks,
    front,
    /** Nooks are only drawn when somebody could see them. */
    cull(camera) {
      for (const n of nooks.values()) n.group.visible = camera.position.distanceTo(n.pos) < 90;
    },
  };
}
