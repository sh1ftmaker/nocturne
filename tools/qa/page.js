// Runs in the page (tools/qa.mjs): helpers shared by the checks. The park is stopped (no animation frames); frames
// are made by hand with nk.step, so two renders of the same moment differ only in what the check changed.
window.__qa = (() => {
  const nk = window.__nk, T = nk.THREE, w = nk.world, scene = nk.scene, cam = nk.camera;
  const zoneOf = (p) => w.zoneAt(p);
  const r2 = (v) => Math.round(v * 100) / 100;
  const top = (o) => { while (o.parent && o.parent !== scene) o = o.parent; return o.name || o.type; };
  const people = /^(mascot_|guest|player_avatar|physics_guest|crowd|contact_shadows|glow_|particles_|neon_|sky)/;
  const matName = (m) => String((Array.isArray(m) ? m[0] : m)?.name || (Array.isArray(m) ? m[0] : m)?.type || '');
  const label = (o) => `${top(o)}/${o.name || o.type}:${matName(o.material)}`;

  function place(at, look) {
    nk.player.lock('qa');
    nk.player.teleport(new T.Vector3(at[0], at[1] - 1.65, at[2]));
    const set = () => { cam.position.set(...at); cam.lookAt(...look); cam.updateMatrixWorld(true); };
    for (let i = 0; i < 6; i++) { set(); nk.step(1, 1 / 8); }
    set(); nk.step(1, 1 / 60); set();
  }

  // ---------------------------------------------------------------- views: eye level on walkable ground
  function views(land, step) {
    const cells = w.reach().list.filter((c) => !land || zoneOf(c) === land), seen = new Set(), out = [];
    for (const c of cells) {
      const k = [Math.round(c.x / step), Math.round(c.z / step), Math.round(c.y / 3)].join();
      if (seen.has(k) || w.blocked(c, 0.6)) continue;
      seen.add(k);
      out.push([r2(c.x), r2(c.y + 1.65), r2(c.z)]);
    }
    return out;
  }

  // ---------------------------------------------------------------- z-fighting
  // The same moment drawn with the near plane at 0.1 and at 0.1037: the depth values round differently, so where
  // two surfaces lie (nearly) in one plane the winner changes from pixel to pixel and everything else stays.
  const gl = nk.renderer.getContext();
  function grab(near) {
    cam.near = near; cam.updateProjectionMatrix();
    nk.engine.render(0);
    const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, px = new Uint8Array(W * H * 4);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px);
    return { px, W, H };
  }
  const ray = new T.Raycaster(), ndc = new T.Vector2();
  const found = new Map(); // key -> finding
  const grain = new Map(); // surfaces that flicker by themselves
  function fight(view, yaw) {
    const look = [view[0] + Math.sin(yaw) * 10, view[1] - 0.6, view[2] + Math.cos(yaw) * 10];
    place(view, look);
    const near = cam.near;
    const hidden = [];
    scene.traverse((o) => { if (o.visible && (o.isPoints || o.isSprite || o.isSkinnedMesh || (o.parent === scene && people.test(o.name)))) { o.visible = false; hidden.push(o); } });
    const a = grab(near), b = grab(near * 1.037), c = grab(near), d = grab(near * 1.081);
    cam.near = near; cam.updateProjectionMatrix();
    const { W, H } = a, B = 12, gw = Math.ceil(W / B), hits = new Map();
    const far = (p, q, i) => Math.max(Math.abs(p.px[i] - q.px[i]), Math.abs(p.px[i + 1] - q.px[i + 1]), Math.abs(p.px[i + 2] - q.px[i + 2]));
    let n = 0;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const i = (y * W + x) * 4;
      if (far(a, c, i) > 3 || Math.max(far(a, b, i), far(a, d, i)) < 22) continue;
      n++;
      const k = Math.floor(y / B) * gw + Math.floor(x / B), h = hits.get(k) || [0, x, y];
      h[0]++; hits.set(k, h);
    }
    const blocks = [...hits.values()].filter((h) => h[0] >= 10).sort((p, q) => q[0] - p[0]).slice(0, 24);
    let named = 0;
    for (const [count, x, y] of blocks) {
      if (named >= 8) break;
      ndc.set(((x + 0.5) / W) * 2 - 1, ((y + 0.5) / H) * 2 - 1);
      ray.setFromCamera(ndc, cam); ray.far = 260;
      const list = [];
      scene.traverseVisible((o) => { if (o.isMesh && !o.isSkinnedMesh && o.geometry?.attributes?.position) { try { o.raycast(ray, list); } catch { /* no geometry to test */ } } });
      list.sort((p, q) => p.distance - q.distance);
      // what the level-of-detail shaders leave out at that distance (core/lod.js) is not there to fight
      const { d1, w1, d2, w2 } = w.vis.lod;
      for (let i = list.length - 1; i >= 0; i--) {
        const { object: o, distance: t } = list[i];
        if ((/^(far_|shell_)/.test(o.name) && t < d2 - w2 - 2) || (/^ltmid_/.test(o.name) && t < d1 - w1 - 12)) list.splice(i, 1);
      }
      if (!list.length) continue;
      const first = list[0]; if (!first) continue;
      let pair = null;
      for (let i = 0; i + 1 < Math.min(list.length, 12) && !pair; i++) {
        const gap = list[i + 1].distance - list[i].distance;
        if (gap < 0.01 + list[i].distance * 0.001) pair = [list[i], list[i + 1], gap];
      }
      // one surface only: not z-fighting but a grainy shader (the stones' relief seen from very near)
      if (!pair) { const g = `${zoneOf(first.point)} ${matName(first.object.material)}`; grain.set(g, (grain.get(g) || 0) + count); continue; }
      named++;
      const p = (pair ? pair[0] : first).point, dist = (pair ? pair[0] : first).distance;
      const names = pair ? [label(pair[0].object), label(pair[1].object)].sort() : [label(first.object), 'unresolved'];
      const key = names.join(' | ') + '|' + [p.x, p.y, p.z].map((v) => Math.round(v / 4)).join();
      const old = found.get(key);
      const item = { land: zoneOf(p), names, at: [r2(p.x), r2(p.y), r2(p.z)], dist: r2(dist), gap_mm: pair ? Math.round(pair[2] * 1000) : null, pixels: count, view, look: look.map(r2), seen: 1 };
      if (!old) found.set(key, item); else { old.seen++; if (item.pixels > old.pixels) Object.assign(old, { ...item, seen: old.seen }); }
    }
    for (const o of hidden) o.visible = true;
    nk.player.release?.('qa');
    return n;
  }

  // ---------------------------------------------------------------- triangles of everything solid that is drawn
  let solid = null;
  const SOFT = /leaf|leaves|foliage|hedge|ivy|petal|grass|flower|banner|cloth|drape|curtain|bunting|rope|water|glass|glow|neon|bulb|fog|mist|smoke|beam|card|festoon|wisteria|shadow/i;
  function triangles() {
    if (solid) return solid;
    const G = 2, grid = new Map(), pos = [], who = [], names = [], ids = new Map();
    const a = new T.Vector3(), b = new T.Vector3(), c = new T.Vector3(), m = new T.Matrix4();
    scene.updateMatrixWorld(true);
    scene.traverse((o) => {
      if (!o.isMesh || o.isSkinnedMesh || !o.geometry?.attributes?.position) return;
      const t = top(o), mat = Array.isArray(o.material) ? o.material[0] : o.material;
      if (people.test(t) || /^(far_|shell_|ltmid_|water_|wet)/.test(o.name) || t === 'far_lands' || /DYN__/.test(o.name) || mat?.transparent || mat?.visible === false) return;
      for (let q = o; q; q = q.parent) if (/^DYN__|^SKY__|_sky$/.test(q.name || '')) return;
      const l = label(o); if (!ids.has(l)) { ids.set(l, names.length); names.push(l); }
      const id = ids.get(l), P = o.geometry.attributes.position, I = o.geometry.index, n = I ? I.count : P.count;
      for (let k = 0; k < (o.isInstancedMesh ? o.count : 1); k++) {
        if (o.isInstancedMesh) { o.getMatrixAt(k, m); m.premultiply(o.matrixWorld); } else m.copy(o.matrixWorld);
        for (let i = 0; i + 2 < n; i += 3) {
          a.fromBufferAttribute(P, I ? I.getX(i) : i).applyMatrix4(m); b.fromBufferAttribute(P, I ? I.getX(i + 1) : i + 1).applyMatrix4(m); c.fromBufferAttribute(P, I ? I.getX(i + 2) : i + 2).applyMatrix4(m);
          const y0 = Math.min(a.y, b.y, c.y); if (y0 > 34) continue;
          const t0 = who.length; who.push(id); pos.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z);
          for (let x = Math.floor(Math.min(a.x, b.x, c.x) / G); x <= Math.floor(Math.max(a.x, b.x, c.x) / G); x++) {
            for (let z = Math.floor(Math.min(a.z, b.z, c.z) / G); z <= Math.floor(Math.max(a.z, b.z, c.z) / G); z++) {
              const key = (x + 512) * 1024 + z + 512; let g = grid.get(key); if (!g) grid.set(key, g = []); g.push(t0);
            }
          }
        }
      }
    });
    return (solid = { G, grid, pos: new Float32Array(pos), who, names });
  }
  /** Nearest hit of a ray (ox,oy,oz)+(dx,dy,dz)*[0..len], d a unit vector -> { t, name, ny } */
  function cast(ox, oy, oz, dx, dy, dz, len, soft = true) {
    const s = triangles(), { G, grid, pos, who, names } = s;
    let best = len, hit = -1, ny = 0;
    const x0 = Math.floor(Math.min(ox, ox + dx * len) / G), x1 = Math.floor(Math.max(ox, ox + dx * len) / G);
    const z0 = Math.floor(Math.min(oz, oz + dz * len) / G), z1 = Math.floor(Math.max(oz, oz + dz * len) / G);
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
      const g = grid.get((x + 512) * 1024 + z + 512); if (!g) continue;
      for (const t of g) {
        if (!soft && SOFT.test(names[who[t]])) continue;
        const i = t * 9, ax = pos[i], ay = pos[i + 1], az = pos[i + 2];
        const ux = pos[i + 3] - ax, uy = pos[i + 4] - ay, uz = pos[i + 5] - az, vx = pos[i + 6] - ax, vy = pos[i + 7] - ay, vz = pos[i + 8] - az;
        const px = dy * vz - dz * vy, py = dz * vx - dx * vz, pz = dx * vy - dy * vx, det = ux * px + uy * py + uz * pz;
        if (Math.abs(det) < 1e-12) continue;
        const tx = ox - ax, ty = oy - ay, tz = oz - az, u = (tx * px + ty * py + tz * pz) / det; if (u < 0 || u > 1) continue;
        const qx = ty * uz - tz * uy, qy = tz * ux - tx * uz, qz = tx * uy - ty * ux, v = (dx * qx + dy * qy + dz * qz) / det; if (v < 0 || u + v > 1) continue;
        const d = (vx * qx + vy * qy + vz * qz) / det;
        if (d >= 0 && d < best) { best = d; hit = t; const nx = uy * vz - uz * vy, nn = uz * vx - ux * vz, nz = ux * vy - uy * vx; ny = Math.abs(nn) / (Math.hypot(nx, nn, nz) || 1); }
      }
    }
    return hit < 0 ? null : { t: best, name: names[who[hit]], ny };
  }

  // ---------------------------------------------------------------- walking
  function walk(land) {
    const out = [], add = (check, p, detail, extra) => out.push({ check, land: zoneOf(p), at: [r2(p.x), r2(p.y), r2(p.z)], detail, ...extra });
    const reach = w.reach(), all = reach.list;
    for (const u of reach.unreachable) out.push({ check: 'unreachable-mark', land: u.split(' ')[1], at: null, detail: u });
    const at = new Map(); // column -> cells
    all.forEach((c, i) => { const k = `${Math.round(c.x)},${Math.round(c.z)}`; if (!at.has(k)) at.set(k, []); at.get(k).push(i); });
    const DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
    const edges = all.map(() => []), back = all.map(() => []), p = new T.Vector3();
    all.forEach((c, i) => {
      const mine = !land || zoneOf(c) === land;
      for (const [dx, dz] of DIRS) {
        p.copy(c); const tx = Math.round(c.x) + dx, tz = Math.round(c.z) + dz;
        for (let s = 0; s < 6; s++) { const ex = tx - p.x, ez = tz - p.z, d = Math.hypot(ex, ez); if (d < 0.05) break; const st = Math.min(0.3, d); w.walk(p, (ex / d) * st, (ez / d) * st, 0.4); }
        const ok = Math.hypot(tx - p.x, tz - p.z) <= 0.45;
        if (ok) {
          const j = (at.get(`${tx},${tz}`) || []).find((q) => Math.abs(all[q].y - p.y) < 0.6);
          if (j !== undefined) { edges[i].push(j); back[j].push(i); }
        }
        if (!mine || (dx && dz)) continue;
        if (ok) {
          // something solid and drawn between two places one can walk between
          const len = Math.hypot(p.x - c.x, p.z - c.z); if (len < 0.3) continue;
          for (const h of [0.75, 1.35]) {
            const hit = cast(c.x, c.y + h, c.z, (p.x - c.x) / len, (p.y - c.y) / len, (p.z - c.z) / len, len, false);
            if (hit && hit.ny < 0.5) { add('walk-through', c, hit.name, { h }); break; }
          }
        } else {
          // refused, though there is floor beyond at a height one could step to, and nothing to be seen in the way
          const g = w.ground(tx, tz, c.y);
          if (!w.hasFloor(tx, tz) || Math.abs(g - c.y) > 0.4 || w.inWater(tx, tz, g) || zoneOf({ x: tx, z: tz }) !== zoneOf(c)) continue;
          let seen = null;
          for (const h of [0.2, 0.5, 0.95, 1.5]) for (const side of [-0.35, 0, 0.35]) {
            if (!seen) seen = cast(c.x - dz * side, c.y + h, c.z + dx * side, dx, 0, dz, 1.5);
          }
          if (!seen) add('invisible-wall', c, `towards ${dx},${dz}`);
        }
      }
      if (!mine) return;
      const down = cast(c.x, c.y + 0.9, c.z, 0, -1, 0, 3.4);
      if (!down) add('no-visible-floor', c, 'nothing drawn under the feet');
      else { const d = down.t - 0.9; if (Math.abs(d) > 0.13) add(d > 0 ? 'floating' : 'sunk', c, down.name, { by: r2(d) }); }
      const up = cast(c.x, c.y + 0.9, c.z, 0, 1, 0, 1.7, false);
      if (up && up.t + 0.9 < 2.5) add(up.t + 0.9 < 1.85 ? 'head-hits' : 'low-for-mascots', c, up.name, { clear: r2(up.t + 0.9) });
    });
    // places one can get into and not out of
    const home = new Uint8Array(all.length), stack = [0]; home[0] = 1;
    while (stack.length) for (const j of back[stack.pop()]) if (!home[j]) { home[j] = 1; stack.push(j); }
    all.forEach((c, i) => { if (!home[i] && (!land || zoneOf(c) === land)) add('trap', c, 'no way back to the entrance'); });
    // the guests' lanes
    for (const m of w.manifest) {
      if (m.kind !== 'PATH' || !/^lane_/.test(m.id) || (land && m.zone !== land)) continue;
      const path = w.path(m.id); if (!path) continue;
      const n = Math.ceil(path.length / 0.5), q = new T.Vector3(), last = new T.Vector3();
      for (let i = 0; i <= n; i++) {
        path.curve.getPointAt(i / n, q);
        const g = w.ground(q.x, q.z, q.y + 0.3);
        if (!w.hasFloor(q.x, q.z)) add('lane-no-floor', q, m.id);
        else if (Math.abs(g - q.y) > 0.35) add('lane-height', q, m.id, { by: r2(q.y - g) });
        q.y = g;
        if (w.blocked(q, 0.3)) add('lane-blocked', q, m.id);
        if (w.inWater(q.x, q.z, g)) add('lane-in-water', q, m.id);
        if (i) { const len = Math.hypot(q.x - last.x, q.z - last.z); if (len > 0.05) { const hit = cast(last.x, last.y + 0.9, last.z, (q.x - last.x) / len, (q.y - last.y) / len, (q.z - last.z) / len, len, false); if (hit && hit.ny < 0.5) add('lane-through-object', q, `${m.id} ${hit.name}`); } }
        last.copy(q);
      }
    }
    // neighbours with the same complaint are one finding
    const groups = [];
    for (const f of out) {
      const g = f.at && groups.find((e) => e.check === f.check && e.detail === f.detail && e.at && e.all.some((v) => Math.hypot(v[0] - f.at[0], v[2] - f.at[2]) < 2.3 && Math.abs(v[1] - f.at[1]) < 1.5));
      if (g) { g.count++; g.all.push(f.at); if (Math.abs(f.by ?? 0) > Math.abs(g.by ?? 0)) { g.by = f.by; g.at = f.at; } } else groups.push({ ...f, count: 1, all: f.at ? [f.at] : [] });
    }
    return { cells: reach.cells, cellsByZone: reach.cellsByZone, findings: groups.map(({ all: _, ...g }) => g) };
  }
  /** The flickering pixels of one view in red over the picture, as a JPEG data URL. */
  function mark(at, look) {
    place(at, look);
    const near = cam.near, a = grab(near), b = grab(near * 1.037), d = grab(near * 1.081); cam.near = near; cam.updateProjectionMatrix();
    const c = document.createElement('canvas'); c.width = a.W; c.height = a.H; const g = c.getContext('2d'), im = g.createImageData(a.W, a.H); let n = 0;
    for (let y = 0; y < a.H; y++) for (let x = 0; x < a.W; x++) {
      const i = (y * a.W + x) * 4, j = ((a.H - 1 - y) * a.W + x) * 4; let m = 0;
      for (let k = 0; k < 3; k++) m = Math.max(m, Math.abs(a.px[i + k] - b.px[i + k]), Math.abs(a.px[i + k] - d.px[i + k]));
      const bad = m >= 22; n += bad; for (let k = 0; k < 3; k++) im.data[j + k] = bad ? (k ? 0 : 255) : a.px[i + k] * 0.6; im.data[j + 3] = 255;
    }
    g.putImageData(im, 0, 0);
    return [n, c.toDataURL('image/jpeg', 0.85)];
  }
  return { views, fight, found, walk, place, cast, mark, grain };
})();
