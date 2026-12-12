#!/usr/bin/env node
// tools/check_park.mjs against this checkout's web/, with a static server of its own and Chrome on :9351 (not :9222).
//   tools/speed/slot.sh node tools/speed/budget.mjs [check_park options]      (slot.sh waits for a QA slot)
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { spawn } from 'node:child_process';
const WEB = path.resolve(import.meta.dirname, '../../web');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp' };
const server = http.createServer((req, res) => {
  const p = path.join(WEB, decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html');
  if (!p.startsWith(WEB) || !fs.existsSync(p) || !fs.statSync(p).isFile()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream', 'Cache-Control': 'no-store' }); fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const child = spawn('node', [path.resolve(import.meta.dirname, '../check_park.mjs'), String(server.address().port), ...process.argv.slice(2)], { stdio: 'inherit', env: { ...process.env, NK_CDP: process.env.NK_CDP || 'http://127.0.0.1:' + (process.env.NK_PORT || 9351) } });
child.on('exit', (code) => { server.close(); process.exit(code ?? 1); });
