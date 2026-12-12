// build/afterglow -> web/data/light/: each byte as the difference from its left neighbour, channel by channel, then gzip.
import fs from 'node:fs'; import zlib from 'node:zlib'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), src = path.join(root, 'build/afterglow'), out = path.join(root, 'web/data/light'); fs.mkdirSync(out, { recursive: true });
const put = (n, b) => { const z = zlib.gzipSync(b, { level: 9 }); fs.writeFileSync(path.join(out, n), z); console.log(n, (b.length / 1e6).toFixed(2), '->', (z.length / 1e6).toFixed(2), 'MB'); };
for (const step of [1, 2]) {
  const f = path.join(src, `volume_${step}.bin`); if (!fs.existsSync(f)) continue; const v = fs.readFileSync(f), W = 200 / step, n = v.length / 4, o = Buffer.alloc(v.length);
  for (let c = 0; c < 4; c++) for (let i = 0; i < n; i++) { const a = v[i * 4 + c], up = i % W ? v[(i - 1) * 4 + c] : 0; o[c * n + i] = (a - up) & 255; }
  put(`volume_${step}.bin`, o);
}
// lamps: tiles of 128 and 64 laid into one picture 4096 wide
const h = fs.readFileSync(path.join(src, 'lamps.head')), d = fs.readFileSync(path.join(src, 'lamps.bin')), n = h.length / 24, L = []; for (let i = 0; i < n; i++) L.push({ p: [0, 4, 8, 12].map((k) => h.readFloatLE(i * 24 + k)), res: h.readUInt32LE(i * 24 + 16), off: h.readUInt32LE(i * 24 + 20) });
const M = [1, 2].map((s) => fs.readFileSync(path.join(src, `minor_${s}.bin`)));
const A = 4096; let x = 0, y = 0; const order = L.map((l, i) => i).sort((a, b) => L[b].res - L[a].res || a - b); let last = 128;
for (const i of order) { const l = L[i]; if (l.res !== last) { if (x) { x = 0; y += last; } last = l.res; } l.x = x; l.y = y; x += l.res; if (x >= A) { x = 0; y += l.res; } }
const H = Math.ceil((y + (x ? last : 0)) / 64) * 64, img = Buffer.alloc(A * H), dl = Buffer.alloc(A * H);
for (const l of L) for (let j = 0; j < l.res; j++) d.copy(img, (l.y + j) * A + l.x, l.off + j * l.res, l.off + (j + 1) * l.res);
for (let j = 0; j < H; j++) for (let i = 0; i < A; i++) dl[j * A + i] = (img[j * A + i] - (i ? img[j * A + i - 1] : 0)) & 255;
const head = Buffer.alloc(16 + n * 24); head.writeUInt32LE(A, 0); head.writeUInt32LE(H, 4); head.writeUInt32LE(n, 8); L.forEach((l, i) => { l.p.forEach((v, k) => head.writeFloatLE(v, 16 + i * 24 + k * 4)); head.writeUInt32LE(l.x / 64 + (l.y / 64) * 64, 16 + i * 24 + 16); head.writeUInt32LE(l.res | (M[0][i] << 16) | (M[1][i] << 17), 16 + i * 24 + 20); });
put('lamps.bin', Buffer.concat([head, dl])); fs.writeFileSync(path.join(out, 'light.json'), JSON.stringify({ x0: -100, y0: -11, z0: -104, w: 200, h: 48, d: 204, lamps: n, stamp: Date.now() }));
