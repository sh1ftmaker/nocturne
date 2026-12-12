// Minimal CDP page driver: const p = await open(url, {w,h}); await p.ev('...'); await p.shot(file); await p.close()
import fs from 'node:fs';
export async function open(url, { w = 1600, h = 900, port = process.env.NK_CDP || 9377, dpr = 1, touch = false } = {}) {
  const tab = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json();
  const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
  let id = 0; const P = new Map(), logs = [];
  ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { P.get(m.id)?.(m); P.delete(m.id); }
    else if (m.method === 'Runtime.consoleAPICalled') logs.push(m.params.type + ' ' + m.params.args.map((x) => x.value ?? x.description).join(' ').slice(0, 2500));
    else if (m.method === 'Runtime.exceptionThrown') logs.push('EXC ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 1500)); };
  const send = (method, params = {}) => new Promise((r) => { const i = ++id; P.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const ev = async (x) => { const r = await send('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw Error(r.result.exceptionDetails.exception?.description || 'eval'); return r.result?.result?.value; };
  for (const d of ['Page', 'Runtime', 'Network']) await send(`${d}.enable`);
  await send('Network.setCacheDisabled', { cacheDisabled: true });
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: dpr, mobile: touch });
  if (touch) await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await send('Page.navigate', { url }); await send('Page.bringToFront');
  return { ev, send, logs,
    wait: async (cond, ms = 120000) => { const t = Date.now(); while (Date.now() - t < ms) { if (await ev(`!!(${cond})`).catch(() => false)) return true; await new Promise((r) => setTimeout(r, 200)); } throw Error(`timeout: ${cond}\n${logs.slice(-12).join('\n')}`); },
    shot: async (f) => { const r = await send('Page.captureScreenshot', { format: 'jpeg', quality: 88 }); fs.writeFileSync(f, Buffer.from(r.result.data, 'base64')); },
    close: async () => { await fetch(`http://127.0.0.1:${port}/json/close/${tab.id}`); ws.close(); } };
}
