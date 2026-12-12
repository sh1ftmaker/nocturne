// Static server for web/ that also takes POST /__save/<name> into build/afterglow (the scene export for the baker).
//   node tools/afterglow/serve.mjs [port] [root]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
const port = +(process.argv[2] || 8841), root = path.resolve(process.argv[3] || path.join(here, '../../web')), out = path.join(here, '../../build/afterglow');
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.wasm': 'application/wasm', '.svg': 'image/svg+xml' };
http.createServer((q, s) => {
  const url = new URL(q.url, 'http://x');
  if (q.method === 'POST' && url.pathname.startsWith('/__save/')) {
    fs.mkdirSync(out, { recursive: true });
    const f = path.join(out, path.basename(url.pathname)); const w = fs.createWriteStream(f);
    q.pipe(w); w.on('finish', () => { s.end('ok'); }); return;
  }
  let f = path.join(root, decodeURIComponent(url.pathname));
  if (!f.startsWith(root)) { s.statusCode = 403; return s.end(); }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) {
    if (!url.pathname.endsWith('/')) { s.writeHead(301, { location: `${url.pathname}/${url.search}` }); return s.end(); }
    f = path.join(f, 'index.html');
  }
  if (!fs.existsSync(f)) { s.statusCode = 404; return s.end('no'); }
  s.writeHead(200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream', 'content-length': fs.statSync(f).size, 'cache-control': 'no-cache' });
  fs.createReadStream(f).pipe(s);
}).listen(port, '127.0.0.1', () => console.log(`http://127.0.0.1:${port}/ -> ${root}`));
