import fs from 'fs';
import http from 'http';
import path from 'path';
// Phone memory profile of this checkout (iPhone emulation, tools/speed/inject.js counts textures, buffers, bitmaps).
//   tools/speed/run.sh '?auto' 40 [script.js] [shot.jpg]      (waits for a slot, like tools/qa.sh)
const WEB = path.resolve(import.meta.dirname, '../../web');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp' };
const server = http.createServer((req, res) => {
  const p = path.join(WEB, decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html');
  if (!p.startsWith(WEB) || !fs.existsSync(p) || !fs.statSync(p).isFile()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream', 'Cache-Control': 'no-store' }); fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const pss = () => { const o = {}; for (const p of fs.readdirSync('/proc')) { if (!/^\d+$/.test(p)) continue; try { const c = fs.readFileSync(`/proc/${p}/cmdline`, 'utf8'); if (!c.includes('chromium') ) continue; const type = /--type=([a-z-]+)/.exec(c)?.[1] || 'browser'; let q = p, mine = false; for (let i = 0; i < 6 && +q > 1; i++) { if (fs.readFileSync(`/proc/${q}/cmdline`, 'utf8').includes('remote-debugging-port=' + (process.env.NK_PORT || 9351))) { mine = true; break; } q = /PPid:\s+(\d+)/.exec(fs.readFileSync(`/proc/${q}/status`, 'utf8'))[1]; } if (!mine) continue; o[type] = (o[type] || 0) + +/Pss:\s+(\d+)/.exec(fs.readFileSync(`/proc/${p}/smaps_rollup`, 'utf8'))[1] / 1e3; } catch {} } return Object.entries(o).filter(([k]) => /renderer|gpu/.test(k)).map(([k, v]) => k + ' ' + Math.round(v)).join(' '); };
const [,, query, secs = '60', js = '', shot = ''] = process.argv; const port = +(process.env.NK_PORT || 9351);
const D = import.meta.dirname; const url = `http://127.0.0.1:${server.address().port}/${query}`;
const t = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json();
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const workers = new Map(); const sendTo = (sessionId, method, params = {}) => new Promise((r) => { const i = ++id; w.set(i, r); ws.send(JSON.stringify({ id: i, method, params, sessionId })); setTimeout(() => r(null), 5000); }); const w = new Map(); const logs = []; let net = 0;
const send = (method, params = {}) => new Promise((r) => { const i = ++id; w.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { w.get(d.id)?.(d.result || d.error); w.delete(d.id); } else if (d.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(d.params.type)) logs.push(d.params.type + ' ' + d.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 200)); else if (d.method === 'Network.loadingFinished') net += d.params.encodedDataLength; else if (d.method === 'Target.attachedToTarget') workers.set(d.params.sessionId, d.params.targetInfo.url); else if (d.method === 'Target.detachedFromTarget') workers.delete(d.params.sessionId); else if (d.method === 'Inspector.targetCrashed') logs.push('CRASHED'); };
const ev = async (e) => { const r = await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }); return r?.exceptionDetails ? 'EXC ' + (r.exceptionDetails.exception?.description || r.exceptionDetails.text) : r?.result?.value; };
for (const x of ['Page', 'Runtime', 'Network', 'Inspector']) await send(x + '.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 844, height: 390, deviceScaleFactor: 3, mobile: true });
await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
await send('Emulation.setUserAgentOverride', { userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1', platform: 'iPhone' });
await send('Page.addScriptToEvaluateOnNewDocument', { source: fs.readFileSync(D + '/inject.js', 'utf8') });
await send('Target.setAutoAttach', { autoAttach: true, waitForDebuggerOnStart: false, flatten: true }); await send('Page.navigate', { url }); const t0 = Date.now();
const mem = async (label) => { const h = await send('Runtime.getHeapUsage'); const m = JSON.parse((await ev('JSON.stringify(window.__mem?.total()||{})')) || '{}'); const f = (x) => Math.round((x || 0) / 1e6); console.log(`${((Date.now() - t0) / 1000).toFixed(0).padStart(4)}s ${label.padEnd(16)} heap ${f(h.usedSize)} arrays ${f(h.backingStorageSize)} | tex ${f(m.tex)} (${m.nTex}) buf ${f(m.buf)} (${m.nBuf}) rb ${f(m.rb)} peakGPU ${f(m.peak)} | bitmaps ${f(m.bitmapBytes)} closed ${f(m.closed)} | wasm ${f(m.wasm)} net ${f(net)} lost ${m.lost} | PSS ${pss()}`); };
while (Date.now() - t0 < 180000) { await new Promise((r) => setTimeout(r, 4000)); await mem('loading'); if (await ev('!!window.__nk?.started')) break; }
await new Promise((r) => setTimeout(r, +secs * 1000)); await mem('in park');
await send('HeapProfiler.collectGarbage'); await mem('after gc');
// ---- soak: the script once per lap, garbage collected after each, everything that could pile up counted
await send('Performance.enable');
const src = fs.readFileSync(js, 'utf8'); const LAPS = +(process.env.LAPS || 5);
console.log(await ev("(async () => { try { await __nk.audio.unlock(); } catch (e) { return 'audio ' + e; } return 'audio on, quality ' + __nk.post.quality + ' care ' + localStorage.getItem('nk.care'); })()"));
for (let lap = 0; lap <= LAPS; lap++) {
  const r = lap ? await ev(`window.__lap=${lap};` + src) : 'start';
  await new Promise((x) => setTimeout(x, 5000)); for (let k = 0; k < 3; k++) await send('HeapProfiler.collectGarbage');
  const h = await send('Runtime.getHeapUsage'), p = Object.fromEntries((await send('Performance.getMetrics')).metrics.map((x) => [x.name, x.value]));
  const m = JSON.parse(await ev('JSON.stringify(window.__mem.total())')), f = (x) => (x / 1e6).toFixed(0);
  let wk = ''; for (const [sid, url] of workers) { const a = await sendTo(sid, 'Runtime.getHeapUsage'); const pr = await sendTo(sid, 'Runtime.evaluate', { expression: 'WebAssembly.Memory.prototype' }), qo = await sendTo(sid, 'Runtime.queryObjects', { prototypeObjectId: pr?.result?.objectId }), b = await sendTo(sid, 'Runtime.callFunctionOn', { objectId: qo?.objects?.objectId, functionDeclaration: 'function () { return this.map((m) => Math.round(m.buffer.byteLength / 1e6)).join("+"); }', returnByValue: true }); wk += ` [${url.split('/').pop().slice(0, 14)} heap ${f(a?.usedSize || 0)} arrays ${f(a?.backingStorageSize || 0)} wasm ${b?.result?.value}]`; }
  const g = JSON.parse(await ev('(() => { const nk = __nk; let n = 0; nk.scene.traverse(() => n++); return JSON.stringify({ geo: nk.renderer.info.memory.geometries, tx: nk.renderer.info.memory.textures, prog: nk.renderer.info.programs.length, obj: n, scale: nk.post.scale, pics: nk.pictures && [nk.pictures.full, Math.round(nk.pictures.bytes / 1e6), nk.pictures.up, nk.pictures.down, nk.pictures.known].join("/"), size: nk.post.size.join("x"), phys: nk.physics?.list?.() && JSON.stringify(nk.physics.list()).length, crowd: nk.physics?.list?.().crowd }); })()'));
  console.log(`LAP ${lap} ${((Date.now() - t0) / 1000).toFixed(0)}s heap ${f(h.usedSize)} arrays ${f(h.backingStorageSize)} | GPU ${f(m.tex + m.buf + m.rb)} tex ${f(m.tex)} (${m.nTex}) buf ${f(m.buf)} (${m.nBuf}) rb ${f(m.rb)} peak ${f(m.peak)} | bitmaps ${f(m.bitmapBytes - m.closed)} | geo ${g.geo} tx ${g.tx} prog ${g.prog} obj ${g.obj} | dom ${p.Nodes} listeners ${p.JSEventListeners} audio ${p.AudioHandlers} | pics full/MB/up/down/known ${g.pics} | scale ${g.scale} ${g.size} crowd ${g.crowd} |${wk} | PSS ${pss()}\n    ${r}`);
}
console.log(await ev(`(() => { const top = (m, n) => [...m.values()].sort((a, b) => b.b - a.b).slice(0, n).map((v) => (v.b / 1e6).toFixed(1) + ' ' + (v.info || '')).join('\\n'); const by = {}; for (const v of __mem.tex.values()) { const k = (v.info || '').split(' @')[0]; (by[k] ||= [0, 0])[0]++; by[k][1] += v.b; } return 'TEX ' + Object.entries(by).sort((a, b) => b[1][1] - a[1][1]).slice(0, 18).map(([k, v]) => k + ' x' + v[0] + ' = ' + (v[1] / 1e6).toFixed(0)).join('\\n') + '\\nRB ' + top(__mem.rb, 8) + '\\nBUF ' + top(__mem.buf, 5); })()`));
if (shot) { const s = await send('Page.captureScreenshot', { format: 'jpeg', quality: 80 }); fs.writeFileSync(shot, Buffer.from(s.data, 'base64')); }
console.log('errs', await ev('JSON.stringify(__mem.errs.slice(0,8))'), logs.slice(0, 12).join('\n'));
await fetch(`http://127.0.0.1:${port}/json/close/${t.id}`); process.exit(0);
