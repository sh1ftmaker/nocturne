#!/usr/bin/env node
// Headless check of a park preview: reach, marks, console errors and the cost of four standard views per land.
//
//   sbg start mypreview -- python3 tools/overlay_server.py build/v3 <port> build/websnap/web
//   node tools/check_park.mjs <port> [--json] [--shots <dir>] [--force] [--breakdown] [--lands hub,court] [--no-sweep | --sweep-all]
//
// It opens http://127.0.0.1:<port>/?auto in a tab of its own in the shared Chrome (CDP on 127.0.0.1:9222, or
// $NK_CDP), drives it over the tab's webSocketDebuggerUrl and closes that tab again; it never touches the
// browser or anyone else's tabs. Needs node 22 (global fetch and WebSocket). Exit code 1 when a gameplay mark
// is unreachable, the page logged an error or a frame of the teleport sweep is over the triangle budget, 2 when
// the preview did not load.
//
// What it prints:
//   * __nk.world.reach().unreachable (every RIDE, SHOP, STALL, GAME, SHOW, PHOTO, STAMP, MASCOT and DATE mark a
//     walker cannot get within 3.5 m of from the spawn) and the walkable cells per land
//   * the marks of each land, counted by kind
//   * console errors, uncaught exceptions and warnings (the browser's autoplay notice is dropped)
//   * per land, triangles and draw calls of one frame from: gate (just inside its gate from The Promise; the
//     hub: the arrival), centre (eye level in the middle of its walkable ground), top (eye level on its highest
//     reachable point, looking over the land), aerial (the concept sheet's viewpoint: high above the south edge
//     looking north, 50 degrees down, the whole land in frame). Culling and LOD are left automatic, as a guest
//     gets them; --force draws every land in the aerial (what LAND_REVIEW.md's side-by-side picture uses).
//     --shots <dir> saves a JPEG of every view.
//   * --breakdown: per view, where the triangles of that frame come from (the renderer's own count, draw by
//     draw): the land the camera is in, every other land near (its own meshes), far (its far mesh) and as a shell, the
//     sky groups, catalogue buildings (full and reduced), props, rides, people, water, light and signs, and
//     what the passes other than the main camera's drew (shadow map, wet-ground and water targets).
//     With --json the same per land and tier under `breakdown`.
//   * the teleport sweep (skip it with --no-sweep): every one of those views is arrived at by a teleport from
//     the middle of two other lands (so every land from every other; --sweep-all: each view from all five),
//     and through each gate the camera walks from 45 m inside one land to 45 m inside the other and back.
//     EVERY frame is counted (the 60 after a teleport, all of a walk), all passes included, and the worst one
//     per view is printed with the frame it was and where the camera came from. A frame over BUDGET (1.5 M
//     triangles) fails the check and is listed with what it was made of: a view that is within budget once
//     settled may not cost more on the way there (lands swapping level of detail, both versions of a land
//     drawn at once, a one-off bake that shows every land in full), nor when the parade and the mascots, who
//     are where they happen to be, come into it.
import { writeFileSync, mkdirSync } from 'node:fs';

const args = process.argv.slice(2);
const port = args.find((a) => /^\d+$/.test(a));
const flag = (name) => args.includes(name);
const opt = (name) => (args.includes(name) ? args[args.indexOf(name) + 1] : null);
if (!port) {
  console.error('usage: node tools/check_park.mjs <port> [--json] [--shots <dir>] [--force] [--breakdown] [--lands a,b] [--no-sweep | --sweep-all]');
  process.exit(2);
}
const CDP = process.env.NK_CDP || 'http://127.0.0.1:9222';
const URL_ = `http://127.0.0.1:${port}/?auto`;
const shots = opt('--shots');
const only = opt('--lands')?.split(',');
const breakdown = flag('--breakdown');
const BUDGET = 1.5e6;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---------------------------------------------------------------- a tab of our own
const tab = await (await fetch(`${CDP}/json/new?${encodeURIComponent(URL_)}`, { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = () => no(new Error('cannot reach the tab')); });
let seq = 0;
const waiting = new Map();
const logs = [];
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && waiting.has(m.id)) {
    const [ok, no] = waiting.get(m.id);
    waiting.delete(m.id);
    if (m.error) no(new Error(m.error.message)); else ok(m.result);
  } else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning', 'assert'].includes(m.params.type)) {
    logs.push({ type: m.params.type, text: m.params.args.map((a) => a.value ?? a.description ?? a.type).join(' ') });
  } else if (m.method === 'Runtime.exceptionThrown') {
    const d = m.params.exceptionDetails;
    logs.push({ type: 'exception', text: `${d.exception?.description || d.text} (${d.url || ''}:${d.lineNumber})` });
  } else if (m.method === 'Log.entryAdded' && ['error', 'warning'].includes(m.params.entry.level)) {
    logs.push({ type: m.params.entry.level, text: `${m.params.entry.text} ${m.params.entry.url || ''}` });
  }
};
const send = (method, params = {}) => new Promise((ok, no) => {
  const id = ++seq;
  waiting.set(id, [ok, no]);
  ws.send(JSON.stringify({ id, method, params }));
});
const ev = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};
let closed = false;
const close = async () => {
  if (closed) return;
  closed = true;
  try { ws.close(); } catch { /* already gone */ }
  await fetch(`${CDP}/json/close/${tab.id}`).catch(() => {});
};
for (const sig of ['SIGINT', 'SIGTERM']) process.on(sig, () => close().then(() => process.exit(130)));

// ---------------------------------------------------------------- what runs in the page
const VIEWS = `(() => {
  const nk = window.__nk, T = nk.THREE, w = nk.world, lay = w.layout;
  const reach = w.reach();
  const byZone = {};
  for (const c of reach.list) (byZone[w.zoneAt(c)] ||= []).push(c);
  const out = {};
  for (const id of lay.order) {
    const cells = byZone[id] || [];
    const rects = lay.zones[id].rects;
    const x0 = Math.min(...rects.map((r) => r[0])), x1 = Math.max(...rects.map((r) => r[1]));
    const z0 = Math.min(...rects.map((r) => r[2])), z1 = Math.max(...rects.map((r) => r[3]));
    const mid = cells.reduce((s, c) => s.add(c), new T.Vector3()).divideScalar(cells.length || 1);
    if (!cells.length) mid.set((x0 + x1) / 2, 0, (z0 + z1) / 2);
    // the walkable cell nearest the middle of the land's walkable ground, and its highest one
    let centre = null, top = null, best = Infinity;
    for (const c of cells) {
      const d = Math.hypot(c.x - mid.x, c.z - mid.z) + Math.abs(c.y - mid.y);
      if (d < best) { best = d; centre = c; }
      if (!top || c.y > top.y) top = c;
    }
    centre ||= mid; top ||= mid;
    const eye = (c) => [c.x, c.y + 1.65, c.z];
    // the gate: a few steps inside the portal from the hub; the hub's is its arrival
    let gate, gateLook;
    const portal = lay.portals.find((p) => p.zones.includes('hub') && p.zones.includes(id) && id !== 'hub');
    if (portal) {
      const [x, y, z] = portal.pos;
      const dx = Math.abs(x) > 1 ? Math.sign(x) * 4 : 0, dz = dx ? 0 : -4;
      gate = [x + dx, w.ground(x + dx, z + dz, y) + 1.65, z + dz];
      gateLook = [x + dx * 6, gate[1], z + dz * 6];
    } else {
      const s = lay.spawn;
      gate = [s.pos[0], w.ground(s.pos[0], s.pos[2], s.pos[1]) + 1.65, s.pos[2]];
      gateLook = [gate[0] + Math.sin(s.yaw ?? Math.PI) * 20, gate[1], gate[2] + Math.cos(s.yaw ?? Math.PI) * 20];
    }
    const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, cy = centre.y;
    const D = Math.max(x1 - x0, z1 - z0) * 1.15, a = 50 * Math.PI / 180;
    out[id] = {
      gate: { at: gate, look: gateLook },
      centre: { at: eye(centre), look: [centre.x, centre.y + 1.65, centre.z - 20] },
      top: { at: eye(top), look: [mid.x, mid.y + 1.65, mid.z] },
      aerial: { at: [cx, cy + Math.sin(a) * D, cz + Math.cos(a) * D], look: [cx, cy, cz], feet: eye(centre) },
    };
  }
  // the gates, for the walks of the teleport sweep: the place and the horizontal axis from the first land into the second
  const inZone = (z, x, y) => lay.zones[z].rects.some(([x0, x1, z0, z1]) => x >= x0 && x <= x1 && y >= z0 && y <= z1);
  const gates = [];
  for (const g of lay.portals || []) {
    if (g.zones.length !== 2) continue;
    const axis = [[1, 0], [-1, 0], [0, 1], [0, -1]].find(([ax, az]) => inZone(g.zones[1], g.pos[0] + ax * 3, g.pos[2] + az * 3)
      && !inZone(g.zones[1], g.pos[0] - ax * 3, g.pos[2] - az * 3));
    if (axis) gates.push({ zones: g.zones, pos: g.pos, axis });
  }
  const marks = {};
  for (const m of w.manifest) { const z = (marks[m.zone] ||= {}); z[m.kind] = (z[m.kind] || 0) + 1; }
  return { unreachable: reach.unreachable, cells: reach.cells, cellsByZone: reach.cellsByZone, marks, views: out, order: lay.order, gates };
})()`;

const measure = (v, force) => `(() => {
  const nk = window.__nk, cam = nk.camera;
  nk.player.lock('check_park');
  nk.world.vis.force(${force ? "'all'" : 'null'});
  const place = () => { cam.position.set(${v.at.join(',')}); cam.lookAt(${v.look.join(',')}); cam.updateMatrixWorld(true); };
  // enough frames for the culling timer, the LOD cross-fades and the light pool to settle on this view
  for (let i = 0; i < 24; i++) { place(); nk.step(1, 1 / 20); }
  place(); nk.step(1, 1 / 60);
  const r = nk.renderer.info.render;
  const out = { triangles: r.triangles, calls: r.calls };
  if (${breakdown}) {
    // one more frame with every draw attributed: renderBufferDirect is the one door all draws go through
    const R = nk.renderer, direct = R.renderBufferDirect, w = nk.world;
    const owner = new Map();
    for (const c of w.vis.chunks) for (const m of c.meshes) m.traverse((o) => owner.set(o, c));
    const cache = new Map();
    const classify = (o) => {
      if (cache.has(o)) return cache.get(o);
      let kind = 'other', zone = '';
      const c = owner.get(o);
      const names = [];
      for (let q = o; q; q = q.parent) names.push(q.name || '');
      const top = names[names.length - 2] || names[0], all = names.join('/');
      const zr = /^zone_([a-z]+?)(_sky)?$/.exec(top);
      if (c?.zone) zone = c.zone; else if (zr) zone = zr[1];
      if (/^far_/.test(names[0])) kind = 'far';
      else if (/^shell_/.test(names[0])) kind = 'shell';
      else if (zr?.[2] || c?.sky) kind = 'sky';
      else if (top === 'buildings') kind = /^ltmid_/.test(names[0]) ? 'ltmid' : 'lt';
      else if (top === 'props') kind = 'props';
      else if (/DYN__/.test(all) || /^rides_/.test(top)) kind = 'rides';
      else if (zr) kind = 'land';
      else if (/^(mascot_|guests?_|player_avatar)/.test(top)) kind = 'people';
      else if (/^water_/.test(top)) kind = 'water';
      else if (/^(glow_|neon_|particles_|contact_shadows)/.test(top) || o.isSprite || o.isPoints) kind = 'light';
      else if (top === 'signs') kind = 'signs';
      else if (/^date_nook/.test(top)) kind = 'nooks';
      const k = [kind, zone];
      cache.set(o, k);
      return k;
    };
    const rows = {}, info = R.info.render;
    R.renderBufferDirect = function (camera, scene, geometry, material, object, group) {
      const t = info.triangles, n = info.calls;
      direct.call(this, camera, scene, geometry, material, object, group);
      const [kind, zone] = classify(object);
      const key = (camera === cam || camera.parent === cam ? '' : 'pass:') + kind + (zone ? ':' + zone : '');
      const row = rows[key] || (rows[key] = [0, 0]);
      row[0] += info.triangles - t; row[1] += info.calls - n;
    };
    try { place(); nk.step(1, 1 / 60); } finally { R.renderBufferDirect = direct; }
    out.breakdown = rows;
    out.here = w.zoneAt(cam.position);
  }
  return out;
})()`;
// What a frame of the sweep was made of, for the lines about frames over the budget: every draw is booked on
// the top-level object it hangs under (and, for the far meshes and the houses, on the mesh), all passes.
const TRACK = `
  const direct = nk.renderer.renderBufferDirect;
  let rows = {};
  nk.renderer.renderBufferDirect = function (camera, scene, geometry, material, object, group) {
    const t = info.triangles;
    direct.call(this, camera, scene, geometry, material, object, group);
    let top = object;
    while (top.parent && top.parent !== scene) top = top.parent;
    let name = (top.name || top.type).replace(/_\\d+$/, '');
    if (name === 'far_lands' || name === 'buildings') name = (object.name || name).replace(/_land$|_water$/, '');
    rows[name] = (rows[name] || 0) + info.triangles - t;
  };
  const made = (r) => Object.entries(r).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, v]) => k + ' ' + Math.round(v / 1000)).join(', ');
`;
// The teleport sweep. One arrival: settle at `from`, then teleport (the player's feet, so that everything that
// follows the player's land changes hands too) and hold the camera at `to`; every frame of the first 60 counts.
const arrive = (from, to) => `(() => {
  const nk = window.__nk, cam = nk.camera, T = nk.THREE, info = nk.renderer.info.render;
  nk.player.lock('check_park');
  nk.world.vis.force(null);
  const go = (v) => {
    const feet = v.feet || v.at;
    nk.player.teleport(new T.Vector3(feet[0], feet[1] - 1.65, feet[2]));
    return () => { cam.position.set(v.at[0], v.at[1], v.at[2]); cam.lookAt(v.look[0], v.look[1], v.look[2]); cam.updateMatrixWorld(true); };
  };
  let place = go(${JSON.stringify(from)});
  for (let i = 0; i < 8; i++) { place(); nk.step(1, 1 / 8); }
  place = go(${JSON.stringify(to)});
  let worst = 0, frame = 0, last = 0, what = {};
  ${TRACK}
  try {
    for (let i = 0; i < 60; i++) {
      rows = {};
      place(); nk.step(1, 1 / 60);
      last = info.triangles;
      if (last > worst) { worst = last; frame = i; what = rows; }
    }
  } finally { nk.renderer.renderBufferDirect = direct; }
  return { worst, frame, settled: last, what: made(what) };
})()`;
// One walk through a gate, there and back, at 6 m/s and 15 frames a second, looking where it goes.
const walk = (g) => `(() => {
  const nk = window.__nk, cam = nk.camera, T = nk.THREE, w = nk.world, info = nk.renderer.info.render;
  nk.player.lock('check_park');
  w.vis.force(null);
  const [x, y, z] = ${JSON.stringify(g.pos)}, [ax, az] = ${JSON.stringify(g.axis)};
  let worst = 0, frame = 0, at = 0, n = 0, gy = y;
  const stepTo = (s, dir) => {
    const px = x + ax * s, pz = z + az * s;
    gy = w.ground(px, pz, gy);
    nk.player.teleport(new T.Vector3(px, gy, pz));
    cam.position.set(px, gy + 1.65, pz); cam.lookAt(px + ax * dir * 10, gy + 1.65, pz + az * dir * 10); cam.updateMatrixWorld(true);
  };
  for (let i = 0; i < 8; i++) { stepTo(-45, 1); nk.step(1, 1 / 8); }
  let what = {};
  ${TRACK}
  try {
    for (const dir of [1, -1]) {
      for (let s = -45; s <= 45; s += 0.4) {
        rows = {};
        stepTo(s * dir, dir); nk.step(1, 1 / 15);
        if (info.triangles > worst) { worst = info.triangles; frame = n; at = s * dir; what = rows; }
        n++;
      }
    }
  } finally { nk.renderer.renderBufferDirect = direct; }
  return { worst, frame, at, frames: n, what: made(what) };
})()`;
// the view stays held (player locked) until this, so that a screenshot shows it
const RELEASE = "__nk.world.vis.force(null); __nk.player.release('check_park');";

// ---------------------------------------------------------------- run
let code = 0;
try {
  await send('Runtime.enable');
  await send('Log.enable');
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
  const t0 = Date.now();
  let loaded = false;
  while (Date.now() - t0 < 240000) {
    loaded = await ev('!!(window.__nk && __nk.started && __nk.modules && __nk.world && __nk.world.layout)').catch(() => false);
    if (loaded) break;
    await sleep(1000);
  }
  if (!loaded) throw Object.assign(new Error(`${URL_} did not finish loading in 240 s`), { code: 2 });
  const loadSeconds = (Date.now() - t0) / 1000;
  await ev('__nk.step(20, 1 / 30)');

  const park = await ev(VIEWS);
  const cost = {};
  if (shots) mkdirSync(shots, { recursive: true });
  for (const id of park.order) {
    if (only && !only.includes(id)) continue;
    cost[id] = {};
    for (const [name, v] of Object.entries(park.views[id])) {
      cost[id][name] = await ev(measure(v, name === 'aerial' && flag('--force')));
      if (shots) {
        await sleep(120);
        const pic = await send('Page.captureScreenshot', { format: 'jpeg', quality: 80 });
        writeFileSync(`${shots}/${id}_${name}.jpg`, Buffer.from(pic.data, 'base64'));
      }
      await ev(RELEASE);
    }
  }
  // ---- the teleport sweep
  let sweep = null;
  if (!flag('--no-sweep')) {
    sweep = { budget: BUDGET, arrivals: {}, walks: [], over: [] };
    for (const id of park.order) {
      if (only && !only.includes(id)) continue;
      sweep.arrivals[id] = {};
      for (const [name, v] of Object.entries(park.views[id])) {
        let worst = { worst: 0 };
        // two origins a view, turning through the other lands: every land is arrived at from every other
        const others = park.order.filter((z) => z !== id);
        const nth = Object.keys(park.views[id]).indexOf(name) * 2;
        for (const from of flag('--sweep-all') ? others : [others[nth % others.length], others[(nth + 1) % others.length]]) {
          const r = await ev(arrive(park.views[from].centre, v));
          if (r.worst > BUDGET) sweep.over.push(`${from} > ${id} ${name}: ${Math.round(r.worst / 1000)}k at frame ${r.frame} (settled ${Math.round(r.settled / 1000)}k): ${r.what}`);
          if (r.worst > worst.worst) worst = { ...r, from };
        }
        sweep.arrivals[id][name] = worst;
        await ev(RELEASE);
      }
    }
    for (const g of park.gates) {
      if (only && !g.zones.some((z) => only.includes(z))) continue;
      const r = await ev(walk(g));
      await ev(RELEASE);
      sweep.walks.push({ gate: g.zones.join(' - '), ...r });
      if (r.worst > BUDGET) sweep.over.push(`walk ${g.zones.join(' - ')}: ${Math.round(r.worst / 1000)}k at frame ${r.frame} (${r.at.toFixed(1)} m past the gate): ${r.what}`);
    }
  }
  const noise = /AudioContext was not allowed to start/;
  const problems = logs.filter((l) => !noise.test(l.text));
  const errors = problems.filter((l) => l.type !== 'warning');
  const warnings = [...new Set(problems.filter((l) => l.type === 'warning').map((l) => l.text))];

  if (flag('--json')) {
    console.log(JSON.stringify({ url: URL_, loadSeconds, unreachable: park.unreachable, cells: park.cells,
      cellsByZone: park.cellsByZone, marks: park.marks, cost, sweep, errors, warnings }, null, 1));
  } else {
    const kinds = [...new Set(Object.values(park.marks).flatMap((z) => Object.keys(z)))].sort();
    const pad = (s, n) => String(s).padStart(n);
    console.log(`park check  ${URL_}  (loaded in ${loadSeconds.toFixed(0)} s)`);
    console.log(`\nreach: ${park.cells} cells   ${park.order.map((z) => `${z} ${park.cellsByZone[z] || 0}`).join('  ')}`);
    console.log(`unreachable (${park.unreachable.length}):`);
    for (const u of park.unreachable) console.log(`  ${u}`);
    if (!park.unreachable.length) console.log('  none');
    console.log(`\nmarks by kind\n${'kind'.padEnd(10)}${park.order.map((z) => pad(z, 9)).join('')}`);
    for (const k of kinds) console.log(`${k.padEnd(10)}${park.order.map((z) => pad(park.marks[z]?.[k] || 0, 9)).join('')}`);
    console.log(`${'total'.padEnd(10)}${park.order.map((z) => pad(Object.values(park.marks[z] || {}).reduce((a, b) => a + b, 0), 9)).join('')}`);
    console.log(`\ncost of one frame: triangles (thousands) / draw calls${flag('--force') ? '   [aerial: every land forced on]' : ''}`);
    console.log(`${'land'.padEnd(10)}${['gate', 'centre', 'top', 'aerial'].map((v) => pad(v, 15)).join('')}`);
    for (const [id, c] of Object.entries(cost)) {
      console.log(`${id.padEnd(10)}${['gate', 'centre', 'top', 'aerial'].map((v) => pad(`${Math.round(c[v].triangles / 1000)}k / ${c[v].calls}`, 15)).join('')}`);
    }
    if (breakdown) {
      // thousands of triangles; own = the land the camera stands in, nb = the other five together
      const cols = ['own', 'nb near', 'far', 'shell', 'sky', 'lt own', 'lt nb', 'props', 'rides', 'people', 'water', 'light', 'other', 'passes'];
      console.log(`\ntriangles by source (thousands). own / nb near: the own meshes of the land the camera is in / of the others; far, shell: far meshes and shells of all lands; lt: catalogue buildings, full + reduced; passes: everything not drawn by the main camera\n${'view'.padEnd(16)}${cols.map((c) => pad(c, 8)).join('')}`);
      const detail = [];
      for (const [id, c] of Object.entries(cost)) {
        for (const v of ['gate', 'centre', 'top', 'aerial']) {
          const b = c[v].breakdown, here = c[v].here, sum = Object.fromEntries(cols.map((k) => [k, 0])), per = {};
          for (const [key, [t]] of Object.entries(b)) {
            const [a, bb, cc] = key.split(':');
            if (a === 'pass') { sum.passes += t; continue; }
            const own = bb === here;
            if (a === 'land') sum[own ? 'own' : 'nb near'] += t;
            else if (a === 'far' || a === 'shell') sum[a] += t;
            else if (a === 'lt' || a === 'ltmid') sum[own ? 'lt own' : 'lt nb'] += t;
            else if (a === 'signs' || a === 'nooks') sum.other += t;
            else sum[a in sum ? a : 'other'] += t;
            if (bb && ['land', 'far', 'shell', 'lt', 'ltmid', 'props'].includes(a)) (per[bb] ||= {})[a] = Math.round(t / 1000);
            void cc;
          }
          console.log(`${`${id} ${v}`.padEnd(16)}${cols.map((k) => pad(Math.round(sum[k] / 1000), 8)).join('')}`);
          detail.push(`${`${id} ${v}`.padEnd(16)}${Object.entries(per).map(([z, o]) => `${z}${z === here ? '*' : ''} ${Object.entries(o).map(([k, t]) => `${k} ${t}`).join(' ')}`).join(' | ')}`);
        }
      }
      console.log(`\nper land (* = the camera's): land = its own meshes, far = its far mesh, shell = its shell, lt / ltmid = full / reduced catalogue buildings\n${detail.join('\n')}`);
    }
    if (sweep) {
      console.log(`\nteleport sweep: the worst single frame (thousands of triangles, all passes) of the 60 after arriving at a view from the middle of each other land: worst @frame <origin\n${'land'.padEnd(10)}${['gate', 'centre', 'top', 'aerial'].map((v) => pad(v, 22)).join('')}`);
      for (const [id, c] of Object.entries(sweep.arrivals)) {
        console.log(`${id.padEnd(10)}${['gate', 'centre', 'top', 'aerial'].map((v) => pad(`${Math.round(c[v].worst / 1000)}k @${c[v].frame} <${c[v].from}`, 22)).join('')}`);
      }
      console.log('walks through the gates, there and back (worst frame, metres past the gate):');
      for (const k of sweep.walks) console.log(`  ${k.gate.padEnd(20)}${pad(`${Math.round(k.worst / 1000)}k`, 7)} at ${k.at.toFixed(1)} m (${k.frames} frames)`);
      console.log(`frames over ${BUDGET / 1e6} M (${sweep.over.length}):`);
      for (const o of sweep.over) console.log(`  ${o}`);
      if (!sweep.over.length) console.log('  none');
    }
    console.log(`\nconsole errors (${errors.length}):`);
    for (const e of errors) console.log(`  [${e.type}] ${e.text.slice(0, 400)}`);
    if (!errors.length) console.log('  none');
    console.log(`console warnings (${warnings.length}):`);
    for (const t of warnings) console.log(`  ${t.slice(0, 400)}`);
  }
  if (park.unreachable.length || errors.length || sweep?.over.length) code = 1;
} catch (e) {
  console.error(`check_park: ${e.message}`);
  code = e.code || 2;
} finally {
  await close();
}
process.exit(code);
