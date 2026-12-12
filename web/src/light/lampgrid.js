// The light grid (core/lighting.js) as arithmetic without three.js, so it runs in light/bake.worker.js: which lamps
// light which 4 m cell. With the baked lamp maps it also knows which cells a lamp cannot reach at all (behind a wall,
// under a deck) and leaves it out, so a fragment loops over fewer lamps and the ones it has are the ones that count.
export const LIST_W = 512;
/** direction -> place in a lamp's map (0..1); the middle is straight down */
export function octUv(x, y, z) { const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let u = x / s, v = z / s; if (y > 0) { const a = u; u = (1 - Math.abs(v)) * (a >= 0 ? 1 : -1); v = (1 - Math.abs(a)) * (v >= 0 ? 1 : -1); } return [u * 0.5 + 0.5, v * 0.5 + 0.5]; }
const reach = new Map(); // lamp tile -> Map cell -> share of it the lamp sees
function share(l, tile, atlas, g, i, j) {
  let m = reach.get(tile.key); if (!m) reach.set(tile.key, (m = new Map())); const k = j * g.w + i, had = m.get(k); if (had !== undefined) return had;
  let seen = 0, all = 0; const r2 = l.r * l.r;
  for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) { const dx = g.x0 + (i + (a + 0.5) / 4) * g.cell - l.x, dz = g.z0 + (j + (b + 0.5) / 4) * g.cell - l.z; for (let dy = -l.r; dy <= l.r; dy += 1) { const d2 = dx * dx + dy * dy + dz * dz; if (d2 > r2) continue; all++; const [u, v] = octUv(dx, dy, dz), px = tile.x + Math.min(tile.res - 1, Math.floor(u * tile.res)), py = tile.y + Math.min(tile.res - 1, Math.floor(v * tile.res)); if (Math.sqrt(d2) < (atlas.data[py * atlas.w + px] / 255) * l.r + 0.6) seen++; } }
  const s = all ? seen / all : 0; m.set(k, s); return s;
}
/** lamps: f32 x 8 each (x y z radius, r g b x power, luma x power); g = grid; per = most lamps a cell */
export function buildGrid(lamps, g, per, atlas = null, soft = 0) { // soft: 1 or 2 = the volume in use holds the light of the lamps with this bit
  const { x0, z0, cell, w, h } = g, buckets = new Array(w * h), n = lamps.length / 8, codes = new Float32Array(n); let dropped = 0, given = 0;
  for (let q = 0; q < n; q++) {
    const o = q * 8, l = { x: lamps[o], y: lamps[o + 1], z: lamps[o + 2], r: lamps[o + 3] }, lum = lamps[o + 7]; if (lum <= 0) continue;
    const tile = atlas?.tiles.get(`${Math.round(l.x * 20)},${Math.round(l.y * 20)},${Math.round(l.z * 20)}`) || null; if (tile) codes[q] = tile.code;
    if (tile && tile.minor & soft) { given++; continue; }
    const i0 = Math.max(0, Math.floor((l.x - l.r - x0) / cell)), i1 = Math.min(w - 1, Math.floor((l.x + l.r - x0) / cell)), j0 = Math.max(0, Math.floor((l.z - l.r - z0) / cell)), j1 = Math.min(h - 1, Math.floor((l.z + l.r - z0) / cell));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const cx = Math.max(x0 + i * cell, Math.min(l.x, x0 + (i + 1) * cell)), cz = Math.max(z0 + j * cell, Math.min(l.z, z0 + (j + 1) * cell)), d2 = (cx - l.x) ** 2 + (cz - l.z) ** 2; if (d2 >= l.r * l.r) continue;
      let s = 1; if (tile && Math.abs(tile.r - l.r) < 0.2) { s = share(l, tile, atlas, g, i, j); if (s < 0.012) { dropped++; continue; } }
      const win = 1 - (d2 / (l.r * l.r)) ** 2; (buckets[j * w + i] ||= []).push([q, (lum * win * win * Math.sqrt(s)) / (d2 + 4)]);
    }
  }
  let entries = 0, fullest = 0; for (const b of buckets) if (b) { entries += Math.min(per, b.length); fullest = Math.max(fullest, b.length); }
  const listH = Math.max(1, Math.ceil((entries * 2) / LIST_W)), list = new Float32Array(LIST_W * listH * 4), cells = new Float32Array(w * h * 4); let e = 0;
  for (let k = 0; k < w * h; k++) { const b = buckets[k]; cells[k * 4] = e; if (!b) continue; b.sort((p, q) => q[1] - p[1]); const m = Math.min(per, b.length); cells[k * 4 + 1] = m; for (let i = 0; i < m; i++, e++) { const o = b[i][0] * 8, t = e * 8; for (let c = 0; c < 7; c++) list[t + c] = lamps[o + c]; list[t + 7] = codes[b[i][0]]; } }
  // the old flat bounce: still what lands outside the baked volume and the fog use
  let amb = new Float32Array(w * h * 3);
  for (let q = 0; q < n; q++) { const o = q * 8; if (lamps[o + 7] <= 0) continue; const x = lamps[o], y = lamps[o + 1], z = lamps[o + 2], br = lamps[o + 3] * 1.5, bh = 9 + y * y; const a0 = Math.max(0, Math.floor((x - br - x0) / cell)), a1 = Math.min(w - 1, Math.floor((x + br - x0) / cell)), b0 = Math.max(0, Math.floor((z - br - z0) / cell)), b1 = Math.min(h - 1, Math.floor((z + br - z0) / cell)); for (let j = b0; j <= b1; j++) for (let i = a0; i <= a1; i++) { const dx = x0 + (i + 0.5) * cell - x, dz = z0 + (j + 0.5) * cell - z, d2 = dx * dx + dz * dz; if (d2 >= br * br) continue; const win = 1 - d2 / (br * br), k = (j * w + i) * 3, f = (win * win) / (d2 + bh); for (let c = 0; c < 3; c++) amb[k + c] += lamps[o + 4 + c] * f; } }
  for (let pass = 0; pass < 2; pass++) { const t = new Float32Array(amb.length); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) for (let c = 0; c < 3; c++) { let s = 0, m = 0; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { const ii = i + di, jj = j + dj; if (ii < 0 || jj < 0 || ii >= w || jj >= h) continue; s += amb[(jj * w + ii) * 3 + c]; m++; } t[(j * w + i) * 3 + c] = s / m; } amb = t; }
  return { cells, list, listH, amb, stats: { lights: n, entries, fullest, dropped, given, mapped: codes.reduce((a, c) => a + (c > 0 ? 1 : 0), 0) } };
}
export function readAtlas(buf) {
  const v = new DataView(buf.buffer, buf.byteOffset), w = v.getUint32(0, true), h = v.getUint32(4, true), n = v.getUint32(8, true), tiles = new Map();
  for (let i = 0; i < n; i++) { const o = 16 + i * 24, f = (k) => v.getFloat32(o + k * 4, true), at = v.getUint32(o + 16, true), res = v.getUint32(o + 20, true) & 65535, minor = v.getUint32(o + 20, true) >> 16, key = `${Math.round(f(0) * 20)},${Math.round(f(1) * 20)},${Math.round(f(2) * 20)}`; tiles.set(key, { key, x: (at % 64) * 64, y: Math.floor(at / 64) * 64, res, minor, r: f(3), code: 1 + at + (res === 128 ? 8192 : 0) }); }
  const data = buf.slice(16 + n * 24); for (let j = 0; j < h; j++) { let a = 0; for (let i = j * w, e = i + w; i < e; i++) data[i] = a = (a + data[i]) & 255; }
  return { w, h, tiles, data };
}
