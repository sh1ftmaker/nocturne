#!/usr/bin/env node
// The park for a phone, with telemetry: serves web/ and writes down what tools/phone/telemetry.js sends.
//   node tools/phone/serve.mjs --port 5190 [--web dir] [--log /tmp/nk-phone/log.jsonl]
// On 127.0.0.1 only; the terminal's proxy takes it to the phone. Files are asked for anew each time but not sent again unchanged.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const here = path.dirname(new URL(import.meta.url).pathname), opts = {};
for (let i = 2; i < process.argv.length; i += 2) opts[process.argv[i].slice(2)] = process.argv[i + 1];
const WEB = fs.realpathSync(opts.web || path.join(here, '../../web')), LOG = opts.log || '/tmp/nk-phone/log.jsonl';
fs.mkdirSync(path.dirname(LOG), { recursive: true });
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.m4a': 'audio/mp4', '.wav': 'audio/wav' };

http.createServer((req, res) => {
  const end = (code, head = {}) => { res.writeHead(code, head); res.end(); };
  let rel;
  try { rel = decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html'; } catch { return end(400); }
  if (req.method === 'POST') {
    if (rel !== 'telemetry') { req.resume(); return end(404); }
    const parts = []; let n = 0;
    req.on('data', (d) => { if ((n += d.length) > 131072) req.destroy(); else parts.push(d); });
    req.on('end', () => { try { fs.appendFileSync(LOG, JSON.stringify({ got: new Date().toISOString(), ...JSON.parse(Buffer.concat(parts)) }) + '\n'); end(204); } catch { end(400); } });
    req.on('error', () => {});
    return;
  }
  if (rel === 'telemetry.js') { res.writeHead(200, { 'Content-Type': TYPES['.js'], 'Cache-Control': 'no-store' }); return fs.createReadStream(path.join(here, 'telemetry.js')).pipe(res); }
  const file = path.join(WEB, rel);
  let st;
  try { st = fs.statSync(file); } catch { return end(404); }
  if (!file.startsWith(WEB + path.sep) || !st.isFile()) return end(404);
  const type = TYPES[path.extname(file)] || 'application/octet-stream';
  if (rel === 'index.html') {
    res.writeHead(200, { 'Content-Type': type, 'Cache-Control': 'no-store' });
    return res.end(fs.readFileSync(file, 'utf8').replace('<script type="importmap">', '<script src="telemetry.js"></script>\n  <script type="importmap">'));
  }
  const tag = `"${st.size.toString(36)}-${Math.round(st.mtimeMs).toString(36)}"`, head = { 'Content-Type': type, 'Cache-Control': 'no-cache', ETag: tag, 'Accept-Ranges': 'bytes' };
  if ((req.headers['if-none-match'] || '').includes(tag)) return end(304, head);
  const m = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range || ''); // (sound on iOS asks in pieces)
  if (m && +m[1] < st.size) {
    const from = +m[1], to = m[2] ? Math.min(+m[2], st.size - 1) : st.size - 1;
    res.writeHead(206, { ...head, 'Content-Range': `bytes ${from}-${to}/${st.size}`, 'Content-Length': to - from + 1 });
    return fs.createReadStream(file, { start: from, end: to }).pipe(res);
  }
  res.writeHead(200, { ...head, 'Content-Length': st.size });
  if (req.method === 'HEAD') return res.end();
  fs.createReadStream(file).pipe(res);
}).listen(+(opts.port || 5190), '127.0.0.1', () => console.log(`http://127.0.0.1:${opts.port || 5190}/  ->  ${LOG}`));
