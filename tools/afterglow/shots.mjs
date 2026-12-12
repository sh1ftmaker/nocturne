// Fixed views of the park with timings, desktop or phone, for any checkout:
//   node tools/afterglow/shots.mjs <base url> <out dir> [--phone] [--q low|medium|high] [--views a,b] [--query x=1] [--eval js]
// CDP port in NK_CDP (default 9377). Writes <view>.jpg and report.json.
import fs from 'node:fs';
const a = process.argv.slice(2), base = a[0], out = a[1];
const opt = (k, d) => { const i = a.indexOf(`--${k}`); return i < 0 ? d : (a[i + 1]?.startsWith('--') || a[i + 1] === undefined ? true : a[i + 1]); };
const phone = opt('phone', false), q = opt('q', phone ? 'low' : 'medium'), port = process.env.NK_CDP || 9377;
fs.mkdirSync(out, { recursive: true });
// [eye x, eye height above the ground there, z], [look x, y, z]
export const VIEWS = {
  gate: [[0, 1.65, 92], [0, 8, 40]], row: [[0, 1.65, 62], [-6, 4, 40]], row2: [[2, 1.65, 46], [9, 4, 30]],
  plaza: [[0, 1.65, 26], [0, 6, -20]], court: [[0, 1.65, -44], [0, 14, -90]], hexwood: [[-64, 1.65, 10], [-64, 5, -20]],
  circuit: [[70, 1.65, -3.6], [50, 5, -8]], lagoon: [[62, 1.65, 40], [80, 3, 62]], revue: [[-62, 1.65, 50], [-82, 5, 66]], air: [[0, 46, 96], [0, 0, 10]],
};
const tab = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const P = new Map(), net = { bytes: 0, n: 0 }, logs = [];
ws.onmessage = (e) => { const m = JSON.parse(e.data);
  if (m.id) { P.get(m.id)?.(m); P.delete(m.id); } else if (m.method === 'Network.loadingFinished') { net.bytes += m.params.encodedDataLength; net.n++; }
  else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) logs.push(m.params.args.map((x) => x.value ?? x.description).join(' ').slice(0, 900));
  else if (m.method === 'Runtime.exceptionThrown') logs.push('EXC ' + (m.params.exceptionDetails.exception?.description || '').slice(0, 900)); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; P.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (x) => { const r = await send('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw Error(r.result.exceptionDetails.exception?.description || 'eval'); return r.result?.result?.value; };
const sleep = (t) => new Promise((r) => setTimeout(r, t));
let code = 0;
try {
  for (const d of ['Page', 'Runtime', 'Network']) await send(`${d}.enable`);
  await send('Network.setCacheDisabled', { cacheDisabled: true });
  if (phone) {
    await send('Emulation.setDeviceMetricsOverride', { width: 844, height: 390, deviceScaleFactor: 3, mobile: true });
    await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
    await send('Emulation.setUserAgentOverride', { userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1', platform: 'iPhone' });
    await send('Emulation.setCPUThrottlingRate', { rate: 4 });
  } else await send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false });
  const t0 = Date.now();
  await send('Page.navigate', { url: `${base}?auto&safe=0&${opt('query', '')}` }); await send('Page.bringToFront');
  while (Date.now() - t0 < 240000 && !(await ev('!!(window.__nk?.started && window.__nk.modules)').catch(() => false))) await sleep(300);
  const ready = (Date.now() - t0) / 1000; const atReady = net.bytes;
  let idle = net.n; for (let i = 0, calm = 0; i < 240 && calm < 20; i++) { await sleep(500); calm = net.n === idle ? calm + 1 : 0; idle = net.n; }
  const report = { base, phone: !!phone, q, readyS: ready, readyMB: atReady / 1e6, settledS: (Date.now() - t0) / 1000, totalMB: net.bytes / 1e6, views: {} };
  if (opt('eval')) console.log(JSON.stringify(await ev(opt('eval'))));
  await ev(`(()=>{const nk=__nk,T=nk.THREE; nk.post.adaptive=false; nk.post.setQuality('${q}'); nk.player.lock?.('qa');
    const raf=window.requestAnimationFrame; window.__hold=true; window.requestAnimationFrame=(f)=>window.__hold?(window.__next=f,0):raf(f);
    window.__at=(e,l)=>{const y=nk.world.ground(e[0],e[2]); nk.player.teleport(new T.Vector3(e[0],y,e[2])); window.__set=()=>{nk.camera.position.set(e[0],y+e[1],e[2]);nk.camera.lookAt(l[0],y+l[1],l[2]);nk.camera.updateMatrixWorld(true)};
      const orig=nk.engine.__r||(nk.engine.__r=nk.engine.render); nk.engine.render=(d)=>{window.__set();orig(d)}; nk.step(90,1/30);};
    window.__time=(n)=>{const g=nk.renderer.getContext(),b=new Uint8Array(4),sync=()=>g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,b); sync(); let cpu=0; const t=performance.now(); for(let i=0;i<n;i++){const c=performance.now();nk.step(1);cpu+=performance.now()-c;sync()} const all=(performance.now()-t)/n; return {frame:+all.toFixed(2),js:+(cpu/n).toFixed(2),calls:nk.renderer.info.render.calls,tris:nk.renderer.info.render.triangles}}; })()`);
  const want = opt('views'); const hide = opt('people') ? '' : `__nk.scene.traverse(o=>{if(o.isSkinnedMesh||/^(guest|physics_guest|crowd|contact_shadows|player_avatar)/.test(o.name))o.visible=false});`;
  for (const [name, [e, l]] of Object.entries(VIEWS)) {
    if (want && !want.split(',').includes(name)) continue;
    await ev(`__at(${JSON.stringify(e)},${JSON.stringify(l)});${hide}0`); await sleep(400);
    await ev(`__nk.step(20,1/30);${hide}__nk.engine.render(0);0`);
    report.views[name] = await ev('__time(30)');
    if (opt('probe')) console.log(name, await ev(fs.readFileSync(opt('probe'), 'utf8'))); // --probe file.js: run in each view
    const s = await ev(`(()=>{${hide}__nk.engine.render(0);return document.getElementById('gl').toDataURL('image/jpeg',.9)})()`);
    fs.writeFileSync(`${out}/${name}.jpg`, Buffer.from(s.split(',')[1], 'base64'));
  }
  report.mem = await ev('({geo:__nk.renderer.info.memory.geometries,tex:__nk.renderer.info.memory.textures,heap:Math.round((performance.memory?.usedJSHeapSize||0)/1e6)})');
  // textures a shader: an iPhone (and a Mac) has 16, the card here 32, so nothing else in this run would notice
  const units = await ev(`(()=>{const r=__nk.renderer,g=r.getContext(),S=[g.SAMPLER_2D,g.SAMPLER_CUBE,g.SAMPLER_3D,g.SAMPLER_2D_ARRAY,g.SAMPLER_2D_SHADOW,g.SAMPLER_CUBE_SHADOW,g.SAMPLER_2D_ARRAY_SHADOW];return r.info.programs.map(p=>{let c=0;for(let i=g.getProgramParameter(p.program,g.ACTIVE_UNIFORMS);i-->0;){const u=g.getActiveUniform(p.program,i);if(S.includes(u.type))c+=u.size}return [c,p.name]}).sort((a,b)=>b[0]-a[0])})()`);
  report.textures = { most: units[0], over: units.filter((x) => x[0] > 16).length, programs: units.length };
  if (report.textures.over) { code = 1; console.error(`TOO MANY TEXTURES for a phone in ${report.textures.over} shaders, e.g. ${units[0][1]}: ${units[0][0]} of 16`); }
  report.logs = [...new Set(logs)].slice(0, 20);
  fs.writeFileSync(`${out}/report.json`, JSON.stringify(report, null, 1)); console.log(JSON.stringify(report, null, 1));
} catch (e) { console.error(e.message, logs.slice(0, 10)); code = 1; } finally { await fetch(`http://127.0.0.1:${port}/json/close/${tab.id}`); ws.close(); }
process.exit(code);
