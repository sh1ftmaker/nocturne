#!/usr/bin/env node
// Measured checks of the park for polish work. Serves the files itself (no server to start) and uses a tab of its own.
//
//   tools/qa.sh walk   [--land hub]               walking: traps, walk-through objects, invisible walls, feet that
//                                                 float or sink, low ceilings, lanes through things
//   tools/qa.sh zfight [--land hub] [--step 9]    z-fighting seen at eye level from all over the walkable ground
//   tools/qa.sh shot   x,y,z lx,ly,lz [...]       pictures: camera, then what it looks at (three.js axes: y is up)
//   tools/qa.sh flicker x,y,z lx,ly,lz [...]      the same pictures with the z-fighting pixels painted red
//   tools/qa.sh tour   --land hub [--n 12]        eye-level pictures spread over a land
//   tools/qa.sh smoke                             does it start, errors, unreachable marks
//   tools/qa.sh cast   id[,id ...] [--holds a,b]  pictures of VRM mascots: all round, walking, and in every hold they have
//                                                 (add --query cast=<id> for one whose entry still says ready: false)
//   tools/qa.sh eval   file.js                    run a script in the loaded park (window.__nk, window.__qa)
//
//   --web <dir>    the site to check (default: web/ of this checkout)      --over <dir>  files laid over it (NK_OUT)
//   --out <dir>    where pictures and the full JSON go (default /tmp/nk-qa/<command>)
//   --q low|medium|high   quality preset (default medium)                  --query a=b   added to the address
// qa.sh waits for one of a few slots: the park takes some 3 GB, and the machine cannot hold a dozen of them.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const here = import.meta.dirname, args = process.argv.slice(2), cmd = args.shift();
const opts = {}, rest = [];
while (args.length) { const a = args.shift(); if (a.startsWith('--')) opts[a.slice(2)] = args.shift(); else rest.push(a); }
const WEB = path.resolve(opts.web || path.join(here, '../web')), OVER = opts.over && path.resolve(opts.over);
const OUT = path.resolve(opts.out || `/tmp/nk-qa/${cmd}`);
fs.mkdirSync(OUT, { recursive: true });
const CDP = process.env.NK_QA_CDP || 'http://127.0.0.1:9351';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp' };
const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html';
  for (const root of [OVER, WEB]) {
    const p = root && path.join(root, rel);
    if (!p || !p.startsWith(root) || !fs.existsSync(p) || !fs.statSync(p).isFile()) continue;
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
    fs.createReadStream(p).pipe(res); return;
  }
  res.writeHead(404); res.end();
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/?auto${/physics=/.test(opts.query || '') ? '' : '&physics=0'}${opts.query ? `&${opts.query}` : ''}`;

const tab = await (await fetch(`${CDP}/json/new?about:blank`, { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((r) => { ws.onopen = r; });
ws.onclose = () => { console.error('qa: the browser or its tab is gone, run this again'); process.exit(3); };
let seq = 0; const waiting = new Map(), logs = [];
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id) { waiting.get(m.id)?.(m.error ? { error: m.error } : m.result); waiting.delete(m.id); }
  else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) logs.push(`${m.params.type}: ${m.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 300)}`);
  else if (m.method === 'Runtime.exceptionThrown') logs.push(`exception: ${m.params.exceptionDetails.exception?.description?.slice(0, 400)}`);
};
const send = (method, params = {}) => new Promise((r) => { const id = ++seq; waiting.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (r?.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r?.result?.value;
};
const bye = async (code) => { await fetch(`${CDP}/json/close/${tab.id}`).catch(() => {}); process.exit(code); };
for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => bye(130));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const picture = async (file) => { const s = await send('Page.captureScreenshot', { format: 'jpeg', quality: 84 }); fs.writeFileSync(file, Buffer.from(s.data, 'base64')); console.log(file); };

try {
  for (const d of ['Page', 'Runtime']) await send(`${d}.enable`);
  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  const t0 = Date.now();
  while (!(await ev('!!(window.__nk?.started && __nk.modules && __nk.post)').catch(() => false))) { if (Date.now() - t0 > 150000) throw new Error('the park did not start in 150 s'); await wait(500); }
  await wait(5000);
  await ev(`__nk.post.adaptive = false; __nk.post.setQuality(${JSON.stringify(opts.q || 'medium')}); window.requestAnimationFrame = () => 0; __nk.step(20, 1 / 30)`);
  await ev(fs.readFileSync(path.join(here, 'qa/page.js'), 'utf8') + ';0');
  const land = opts.land ? JSON.stringify(opts.land) : 'null';

  if (cmd === 'walk') {
    const r = await ev(`__qa.walk(${land})`);
    fs.writeFileSync(`${OUT}/walk${opts.land ? `_${opts.land}` : ''}.json`, JSON.stringify(r, null, 1));
    console.log(`${r.cells} walkable cells ${JSON.stringify(r.cellsByZone)}`);
    const by = {}; for (const f of r.findings) ((by[f.check] ||= {})[f.land] ||= []).push(f);
    for (const [check, lands] of Object.entries(by)) for (const [z, list] of Object.entries(lands)) {
      console.log(`\n${check} in ${z}: ${list.length} places, ${list.reduce((s, f) => s + f.count, 0)} cells`);
      for (const f of list.sort((a, b) => b.count - a.count).slice(0, +(opts.top || 12))) console.log(`  ${f.at ? f.at.join(',') : '-'} x${f.count} ${f.detail}${f.by !== undefined ? ` by ${f.by} m` : ''}${f.clear !== undefined ? ` clear ${f.clear} m` : ''}`);
    }
    console.log(`\nfull list: ${OUT}/walk${opts.land ? `_${opts.land}` : ''}.json`);
  } else if (cmd === 'zfight') {
    const views = await ev(`__qa.views(${land}, ${+(opts.step || 9)})`);
    for (let i = 0; i < views.length; i += 4) await ev(`(() => { let n = 0; for (const [k, v] of ${JSON.stringify(views.slice(i, i + 4))}.entries()) for (let a = 0; a < 4; a++) n += __qa.fight(v, (a + ((k * 0.37) % 1)) * Math.PI / 2); return n; })()`);
    const list = (await ev('[...__qa.found.values()]')).filter((f) => !opts.land || f.land === opts.land).sort((a, b) => b.pixels * b.seen - a.pixels * a.seen);
    fs.writeFileSync(`${OUT}/zfight${opts.land ? `_${opts.land}` : ''}.json`, JSON.stringify(list, null, 1));
    const grain = await ev('[...__qa.grain].sort((a, b) => b[1] - a[1]).slice(0, 6).map(([k, v]) => `${k} ${v}`).join(", ")');
    console.log(`${views.length * 4} pictures from ${views.length} places: ${list.length} z-fighting places, weight ${list.reduce((s, f) => s + f.pixels * f.seen, 0)}`);
    console.log(`grainy by themselves (not z-fighting): ${grain || 'none'}`);
    for (const f of list.slice(0, +(opts.top || 30))) console.log(`  ${f.land} ${f.at.join(',')} gap ${f.gap_mm ?? '?'} mm, ${f.dist} m away, ${f.pixels} px, seen ${f.seen}x: ${f.names.join('  <>  ')}   [shot ${f.view.join(',')} ${f.look.join(',')}]`);
    console.log(`full list: ${OUT}/zfight${opts.land ? `_${opts.land}` : ''}.json`);
  } else if (cmd === 'shot') {
    for (let i = 0; i + 1 < rest.length; i += 2) { await ev(`__qa.place([${rest[i]}], [${rest[i + 1]}])`); await wait(150); await picture(`${OUT}/${opts.name || 'shot'}_${i / 2}.jpg`); }
  } else if (cmd === 'flicker') {
    for (let i = 0; i + 1 < rest.length; i += 2) {
      const [n, data] = await ev(`__qa.mark([${rest[i]}], [${rest[i + 1]}])`), file = `${OUT}/${opts.name || 'flicker'}_${i / 2}.jpg`;
      fs.writeFileSync(file, Buffer.from(data.split(',')[1], 'base64')); console.log(`${file}  ${n} flickering pixels (people and sparks count here too)`);
    }
  } else if (cmd === 'tour') {
    const views = await ev(`__qa.views(${land}, 7)`), n = Math.min(+(opts.n || 12), views.length);
    for (let i = 0; i < n; i++) {
      const v = views[Math.floor(((i + 0.5) * views.length) / n)];
      const yaw = await ev(`(() => { let b = 0, d = -1; for (let a = 0; a < 12; a++) { const y = a * Math.PI / 6, h = __qa.cast(${v.join(',')}, Math.sin(y), 0, Math.cos(y), 40), t = h ? h.t : 40; if (t > d) { d = t; b = y; } } return b; })()`);
      await ev(`__qa.place([${v}], [${v[0] + Math.sin(yaw) * 10}, ${v[1] - 0.5}, ${v[2] + Math.cos(yaw) * 10}])`); await wait(150);
      await picture(`${OUT}/${opts.land || 'park'}_${String(i).padStart(2, '0')}_${v.map((x) => x.toFixed(0)).join('_')}.jpg`);
    }
  } else if (cmd === 'eval') {
    const r = await ev(fs.readFileSync(rest[0], 'utf8')); console.log(typeof r === 'string' ? r : JSON.stringify(r, null, 1));
  } else if (cmd === 'cast') {
    for (const id of rest[0].split(',')) {
      const t1 = Date.now();
      while (!(await ev(`!!__nk.mascots.get('${id}')`))) { if (Date.now() - t1 > 60000) throw new Error(`${id} is not in the park`); await ev('__nk.step(5, 1 / 30)'); await wait(300); }
      const about = await ev(`(() => { const m = __nk.mascots.get('${id}'), a = m.actor; return { name: m.name, post: m.def?.post || null, holds: (m.def?.holds || []).map((h) => h[0]), measured: a.stats?.measured, body: a.stats?.body, barks: (__nk.together.dialogue[m.id]?.barks || []).length }; })()`);
      console.log(`${id}: ${JSON.stringify(about)}`);
      // all round: [name, turns round her, metres off, height of the lens, height it looks at, clip]
      for (const [name, turn, off, up, at, clip] of [['face', 0.12, 1.5, 2.15, 2.0, 'idle'], ['front', 0, 4.2, 1.5, 1.25, 'idle'], ['side', Math.PI / 2, 4.2, 1.5, 1.25, 'idle'], ['back', Math.PI, 4.2, 1.5, 1.25, 'idle'], ['walk', 0.7, 4.2, 1.4, 1.2, 'walk'], ['dance', 0.4, 4.2, 1.4, 1.2, 'dance']]) {
        await ev(`(() => { const nk = __nk, m = nk.mascots.get('${id}'), c = nk.camera; nk.holds.abort(); nk.mascots.hold('${id}', 'qa', {}); const p = m.pos, y = m.yaw; m.holdYaw = y;
          nk.player.lock('qa'); nk.player.teleport(new nk.THREE.Vector3(p.x + Math.sin(y) * 3.4, p.y, p.z + Math.cos(y) * 3.4));
          const set = () => { c.position.set(p.x + Math.sin(y + ${turn}) * ${off}, p.y + ${up}, p.z + Math.cos(y + ${turn}) * ${off}); c.lookAt(p.x, p.y + ${at}, p.z); c.updateMatrixWorld(true); };
          if ('${clip}' === 'dance') m.actor.play('dance', { seconds: 5 });
          for (let i = 0; i < 50; i++) { set(); if ('${clip}' === 'walk') m.actor.setBase('walk', 1); nk.step(1, 1 / 30); } set(); })()`);
        await wait(80); await picture(`${OUT}/${id}_0${name}.jpg`);
      }
      await ev(`__nk.mascots.release('${id}', 'qa'); __nk.player.unlock?.('qa')`);
      for (const kind of (opts.holds ? opts.holds.split(',') : about.holds)) {
        await ev('__nk.holds.abort(); __nk.step(10, 1 / 30)'); await wait(60); await ev('__nk.step(30, 1 / 30)'); await wait(60);
        await ev(`(() => { const nk = __nk; window.__h = null; nk.hold('${kind}', '${id}').then((r) => { window.__h = r; }, (e) => { window.__h = String(e); }); })()`);
        for (const [i, n] of [[0, 110], [1, 110]]) { for (let k = 0; k < n / 10; k++) { await ev('__nk.step(10, 1 / 30)'); } await picture(`${OUT}/${id}_${kind}_${i}.jpg`); }
        console.log(`  ${kind}: ${JSON.stringify(await ev('({ active: __nk.holds.active?.kind || null, ended: window.__h && (window.__h.reason || window.__h.ok || window.__h) })'))}`);
      }
      await ev('__nk.holds.abort(); __nk.step(20, 1 / 30)');
    }
  } else if (cmd === 'smoke') {
    console.log(await ev('(() => { const r = __nk.world.reach(); return JSON.stringify({ cells: r.cells, unreachable: r.unreachable, mascots: __nk.mascots.list().map((m) => m.id) }); })()'));
  } else throw new Error(`no such check: ${cmd}`);
  if (logs.length) console.log(`console (${logs.length}):\n  ${[...new Set(logs)].slice(0, 12).join('\n  ')}`); else console.log('console: clean');
  await bye(0);
} catch (e) { console.error(e.message, logs.slice(0, 8)); await bye(1); }
