// node perf2.mjs <port> [view] : cost of each part of the light module, toggled in one tab, interleaved
const [, , PORT, VIEW = 'court'] = process.argv;
const tab = await (await fetch(`http://127.0.0.1:9222/json/new?${encodeURIComponent(`http://127.0.0.1:${PORT}/?auto`)}`, { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
let id = 0; const pend = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
await new Promise((r) => (ws.onopen = r));
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expr) => { const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) console.log('ERR', JSON.stringify(r.result.exceptionDetails).slice(0, 400)); return r.result?.result?.value; };
await send('Runtime.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { await sleep(1000); if (await ev('!!(window.__nk && window.__nk.started && window.__nk.modules)')) break; }
await sleep(9000);
const VIEWS = {
  gate: `p.teleport(new T.Vector3(0,0,95), Math.PI); p.pitch = 0.1;`,
  court: `p.teleport(new T.Vector3(0,8,-44), Math.PI); p.pitch = 0.3;`,
  circuit: `p.teleport(new T.Vector3(70,__nk.world.ground(70,-3.6),-3.6), -Math.PI/2); p.pitch = 0.15;`,
  hexwood: `p.teleport(new T.Vector3(-64,__nk.world.ground(-64,10),10), Math.PI); p.pitch = 0.2;`,
};
console.log(await ev(`JSON.stringify({ batches: __nk.light.glow.batches.size, glows: __nk.light.glow.count, beams: __nk.light.volumes.beams.length, fogs: __nk.light.volumes.fogs.length, lights: __nk.lights.count, shade: __nk.light.skyvis?.baked })`));
const out = await ev(`(async () => { const T = __nk.THREE, p = __nk.player, L = __nk.light, U = __nk.lights.uniforms; __nk.post.adaptive = false; p.view = 'first'; ${VIEWS[VIEW]}
  const gl = __nk.renderer.getContext(); const px = new Uint8Array(4);
  const glowMeshes = () => [...L.glow.batches.values()].map((b) => b.mesh).filter(Boolean);
  const neonMeshes = () => __nk.scene.children.filter((o) => o.name.startsWith('neon_'));
  const CFG = {
    all: () => {},
    noVolumes: () => { L.volumes.scene.visible = false; },
    noGlow_: () => { for (const m of glowMeshes()) m.layers.set(7); for (const m of neonMeshes()) m.layers.set(7); },
    noShade_: () => { U.uNkTone.value.w = 0; },
    noAmbientTone_: () => { U.uNkTone.value.z = 0; U.uNkTone.value.x = 1000; U.uNkTone.value.y = 2000; },
    none: () => { CFG.noVolumes(); CFG.noGlow_(); CFG.noShade_(); CFG.noAmbientTone_(); },
  };
  const reset = (q) => { L.volumes.scene.visible = true; for (const m of glowMeshes()) m.layers.set(0); for (const m of neonMeshes()) m.layers.set(0); U.uNkTone.value.set(1.1, 2.4, 1, q === 'low' ? 0 : 0.62); };
  const res = {};
  for (const q of ['low', 'medium', 'high']) {
    __nk.post.setQuality(q); __nk.step(30); gl.finish();
    for (let round = 0; round < 24; round++) for (const [name, fn] of Object.entries(CFG)) { if (name.endsWith('_')) continue;
      reset(q); fn(); __nk.step(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      const t0 = performance.now(); for (let i = 0; i < 10; i++) { __nk.step(1); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }
      const ms = (performance.now() - t0) / 10;
      const k = q + ' ' + name; (res[k] ||= []).push(ms); res[k].calls = __nk.renderer.info.render.calls;
    }
    reset(q);
  }
  return JSON.stringify(Object.fromEntries(Object.entries(res).map(([k, v]) => [k, { med: v.slice().sort((a, b) => a - b)[Math.floor(v.length / 2)], min: Math.min(...v), calls: v.calls }])));
})()`);
const r = JSON.parse(out);
for (const q of ['low', 'medium', 'high']) {
  const base = r[q + ' none'];
  for (const [k, v] of Object.entries(r)) if (k.startsWith(q + ' ')) console.log(k.padEnd(24), 'median', v.med.toFixed(1), 'min', v.min.toFixed(1), 'ms', v.calls, 'calls', ' vs none x' + (v.med / base.med).toFixed(2), '(min x' + (v.min / base.min).toFixed(2) + ')');
}
await fetch(`http://127.0.0.1:9222/json/close/${tab.id}`); process.exit(0);
