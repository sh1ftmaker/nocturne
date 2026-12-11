#!/usr/bin/env node
// What the water costs per quality tier, as frame-time deltas against water switched off in the same session.
//
//   sbg start mypreview -- python3 tools/overlay_server.py build/v3 <port> build/websnap/web
//   node tools/water_cost.mjs <port> [--frames 200] [--reps 5] [--at x,y,z,tx,ty,tz] [--size 1920x1080]
//
// At a fixed camera (default: over the lagoon's largest sheet) it alternates water off / on, each sample the
// median of <frames> frame times (the frame is drawn and gl.finish() waited for), <reps> times per tier, and
// prints per tier the median off, the median on, the median of the paired differences and their spread, with
// the draw calls. On a shared GPU the spread says whether the difference means anything: run it when idle.
// Opens a tab of its own in the shared Chrome (CDP 127.0.0.1:9222 or $NK_CDP) and closes it again.
const args = process.argv.slice(2);
const port = args.find((a) => /^\d+$/.test(a));
const opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
if (!port) { console.error('usage: node tools/water_cost.mjs <port> [--frames 200] [--reps 5] [--at x,y,z,tx,ty,tz] [--size WxH]'); process.exit(2); }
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
const PAGE = `(async () => {
  const nk = window.__nk, gl = nk.renderer.getContext(), cam = nk.camera;
  nk.player.lock && nk.player.lock('water_cost');
  nk.post.adaptive = false;
  const at = ${JSON.stringify(at ? at.split(',').map(Number) : null)};
  const s = nk.water.sheets.filter((q) => q.zone === 'lagoon').sort((a, b) => b.radius - a.radius)[0] || nk.water.sheets[0];
  const v = at || [s.centre.x + s.radius * 0.5, s.y + 14, s.centre.z + s.radius * 1.1, s.centre.x, s.y, s.centre.z];
  const place = () => { cam.position.set(v[0], v[1], v[2]); cam.lookAt(v[3], v[4], v[5]); cam.updateMatrixWorld(true); };
  const med = (a) => { a = a.slice().sort((p, q) => p - q); return a[a.length >> 1]; };
  const sample = () => { const t = []; for (let i = 0; i < 12; i++) { place(); nk.step(1, 1 / 60); } gl.finish();
    for (let i = 0; i < ${frames}; i++) { const t0 = performance.now(); place(); nk.step(1, 1 / 60); gl.finish(); t.push(performance.now() - t0); } return med(t); };
  const out = { view: v, size: nk.post.size, frames: ${frames}, reps: ${reps}, tiers: {} };
  for (const q of ['low', 'medium', 'high']) {
    nk.post.setQuality(q);
    const off = [], on = [], d = [], calls = [0, 0];
    for (let r = 0; r < ${reps}; r++) {
      nk.water.enabled = false; const a = sample(); calls[0] = nk.renderer.info.render.calls;
      nk.water.enabled = true; const b = sample(); calls[1] = nk.renderer.info.render.calls;
      off.push(a); on.push(b); d.push(b - a);
      await new Promise((ok) => setTimeout(ok, 0));
    }
    const f = (x) => +x.toFixed(2);
    out.tiers[q] = { off_ms: f(med(off)), on_ms: f(med(on)), cost_ms: f(med(d)), cost_min: f(Math.min(...d)), cost_max: f(Math.max(...d)), calls_off: calls[0], calls_on: calls[1], ripple_pass: nk.water.stats.ripplePass };
  }
  nk.post.setQuality('medium');
  return JSON.stringify(out);
})()`;
try {
  await send('Runtime.enable'); await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: `http://127.0.0.1:${port}/?auto` });
  const t0 = Date.now();
  while (Date.now() - t0 < 180000) { if (await ev('!!(window.__nk&&__nk.started&&__nk.water&&__nk.post)').catch(() => false)) break; await new Promise((r) => setTimeout(r, 400)); }
  const out = JSON.parse(await ev(PAGE));
  console.log(`view ${out.view.map((x) => x.toFixed(1)).join(', ')}   ${out.size.join('x')}   median of ${out.frames} frames, ${out.reps} off/on pairs per tier`);
  console.log('tier     off ms    on ms   water ms (min .. max)     calls off / on   ripple pass');
  for (const [q, t] of Object.entries(out.tiers)) console.log(`${q.padEnd(8)}${String(t.off_ms).padStart(7)}${String(t.on_ms).padStart(9)}${String(t.cost_ms).padStart(10)}  (${t.cost_min} .. ${t.cost_max})`.padEnd(52) + `${t.calls_off} / ${t.calls_on}`.padEnd(17) + t.ripple_pass);
} finally {
  await fetch(`${CDP}/json/close/${tab.id}`).catch(() => {});
  ws.close();
}
