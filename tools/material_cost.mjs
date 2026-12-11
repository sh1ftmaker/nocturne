#!/usr/bin/env node
// What the material library costs, as frame times at fixed cameras. Run it on an idle GPU.
//
//   sbg start mypreview -- python3 tools/overlay_server.py build/v3 <port> web
//   node tools/material_cost.mjs <port> [--frames 200] [--reps 5] [--size 1920x1080] [--at x,y,z,tx,ty,tz]
//
// Two page loads: `?mat=0` (the GLB materials and the old canvas textures) and the default (library on). In the
// second it also alternates, in the same session, full patterns against `__nk.materials.debug({ flat: true })`
// (same materials and draw calls, patterns off), which isolates the shader cost from the batching. Each sample
// is the median of <frames> frames drawn with gl.finish(); per view it prints the medians, the paired
// difference full - flat with its spread, draw calls and programs. Opens its own tab in the shared Chrome
// (CDP 127.0.0.1:9222 or $NK_CDP) and closes it again.
const args = process.argv.slice(2);
const port = args.find((a) => /^\d+$/.test(a));
const opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
if (!port) { console.error('usage: node tools/material_cost.mjs <port> [--frames 200] [--reps 5] [--size WxH] [--at x,y,z,tx,ty,tz]'); process.exit(2); }
const CDP = process.env.NK_CDP || 'http://127.0.0.1:9222';
const frames = Number(opt('--frames', 200)), reps = Number(opt('--reps', 5)), at = opt('--at', '');
const [W, H] = opt('--size', '1920x1080').split('x').map(Number);
const tab = await (await fetch(`${CDP}/json/new?${encodeURIComponent('about:blank')}`, { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = () => no(new Error('cannot reach the tab')); });
let seq = 0;
const waiting = new Map();
ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); } };
const send = (method, params = {}) => new Promise((r) => { const id = ++seq; waiting.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expression) => { const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text); return r.result?.result?.value; };
const PAGE = (paired) => `(async () => {
  const nk = window.__nk, gl = nk.renderer.getContext(), cam = nk.camera, w = nk.world, lay = w.layout;
  nk.player.lock && nk.player.lock('material_cost');
  if (nk.post) nk.post.adaptive = false;
  const at = ${JSON.stringify(at ? at.split(',').map(Number) : null)};
  const views = {};
  if (at) views.at = at;
  else { const byZone = {}; for (const c of w.reach().list) (byZone[w.zoneAt(c)] ||= []).push(c);
    for (const id of lay.order) { const cells = byZone[id] || []; if (!cells.length) continue;
      const mid = cells.reduce((s, c) => s.add(c), new nk.THREE.Vector3()).divideScalar(cells.length);
      let c0 = cells[0]; for (const c of cells) if (c.distanceTo(mid) < c0.distanceTo(mid)) c0 = c;
      views[id + '_air'] = [c0.x, c0.y + 70, c0.z + 60, c0.x, c0.y, c0.z]; views[id + '_eye'] = [c0.x, c0.y + 1.65, c0.z, c0.x, c0.y + 2.2, c0.z - 20]; } }
  const med = (a) => { a = a.slice().sort((p, q) => p - q); return a[a.length >> 1]; };
  const f = (x) => +x.toFixed(2);
  const out = { library: !!nk.materials?.enabled, materials: nk.materials?.stats.materials, texMB: nk.materials ? f(nk.materials.stats.texBytes / 1048576) : 0, views: {} };
  for (const [name, v] of Object.entries(views)) {
    const place = () => { cam.position.set(v[0], v[1], v[2]); cam.lookAt(v[3], v[4], v[5]); cam.updateMatrixWorld(true); };
    const sample = () => { const t = []; for (let i = 0; i < 12; i++) { place(); nk.step(1, 1 / 60); } gl.finish();
      for (let i = 0; i < ${frames}; i++) { const t0 = performance.now(); place(); nk.step(1, 1 / 60); gl.finish(); t.push(performance.now() - t0); } return med(t); };
    const full = [], flat = [], d = [];
    for (let r = 0; r < ${reps}; r++) {
      if (${paired}) { nk.materials.debug({ flat: true }); flat.push(sample()); nk.materials.debug({}); }
      full.push(sample()); if (${paired}) d.push(full[r] - flat[r]);
      await new Promise((ok) => setTimeout(ok, 0));
    }
    out.views[name] = { ms: f(med(full)), calls: nk.renderer.info.render.calls, programs: nk.renderer.info.programs.length };
    if (${paired}) Object.assign(out.views[name], { flat_ms: f(med(flat)), pattern_cost_ms: f(med(d)), cost_min: f(Math.min(...d)), cost_max: f(Math.max(...d)) });
  }
  return JSON.stringify(out);
})()`;
const load = async (query) => {
  await send('Page.navigate', { url: `http://127.0.0.1:${port}/?auto${query}` });
  const t0 = Date.now();
  for (;;) { if (await ev('!!(window.__nk&&__nk.started&&__nk.post)').catch(() => false)) break; if (Date.now() - t0 > 120000) throw new Error('the park did not start'); await new Promise((r) => setTimeout(r, 400)); }
  await new Promise((r) => setTimeout(r, 3000));
};
try {
  await send('Runtime.enable'); await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await load('&mat=0');
  const off = JSON.parse(await ev(PAGE(false)));
  await load('');
  const on = JSON.parse(await ev(PAGE(true)));
  console.log(`library: ${on.materials} materials, ${on.texMB} MB of tiles; ${W}x${H}, ${frames} frames x ${reps}`);
  for (const [k, v] of Object.entries(on.views)) {
    const o = off.views[k] || {};
    console.log(`${k.padEnd(14)} mat=0 ${String(o.ms).padStart(6)} ms ${String(o.calls).padStart(4)} calls | library ${String(v.ms).padStart(6)} ms ${String(v.calls).padStart(4)} calls ${v.programs} programs | flat ${String(v.flat_ms).padStart(6)} ms | patterns cost ${v.pattern_cost_ms} ms (${v.cost_min} to ${v.cost_max})`);
  }
} finally { ws.close(); await fetch(`${CDP}/json/close/${tab.id}`).catch(() => {}); }
