// Off the main thread: fetch and unpack the baked light (tools/afterglow/bake.cpp), and sort lamps into the light grid.
import { buildGrid, readAtlas } from './lampgrid.js';
import { unpackBricks } from './bricks.js';
let atlas = null;
const unpack = async (url) => { const r = await fetch(url); if (!r.ok) throw new Error(`${r.status} ${url}`); return new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); };
self.onmessage = async ({ data: m }) => {
  try {
    if (m.do === 'lamps') { atlas = readAtlas(await unpack(m.url)); const copy = atlas.data.slice(); self.postMessage({ id: m.id, out: { w: atlas.w, h: atlas.h, data: copy } }, [copy.buffer]); }
    else if (m.do === 'bricks') { const o = unpackBricks(await unpack(m.url)); self.postMessage({ id: m.id, out: o }, [o.data.buffer, o.glow.buffer]); }
    else if (m.do === 'volume') { const v = await unpack(m.url), n = v.length / 4, half = n / 2, data = new Uint8Array(n * 4), b = data.subarray(half * 4);
      for (let c = 0; c < 4; c++) { let s = 0; for (let i = 0; i < n; i++) { s = i % m.w ? (s + v[c * n + i]) & 255 : v[c * n + i]; data[i * 4 + c] = s; } }
      // how much light hangs in the air, on a 4 m grid: the page sets its exposure by it
      const k = 4 / m.step, gw = m.w / k, gh = 48 / 4, gd = 204 / 4, glow = new Float32Array(gw * gh * gd), h = 48 / m.step;
      for (let z = 0; z < gd; z++) for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) { let s = 0, c = 0; for (let dz = 0; dz < k; dz++) for (let dy = 0; dy < k; dy++) for (let dx = 0; dx < k; dx++) { s += (2 ** ((b[(((z * k + dz) * h + y * k + dy) * m.w + x * k + dx) * 4 + 3] / 255) * 10.3242) - 1) / 40; c++; } glow[(z * gh + y) * gw + x] = s / c; }
      self.postMessage({ id: m.id, out: { data, glow } }, [data.buffer, glow.buffer]); }
    else if (m.do === 'grid') { const g = buildGrid(m.lamps, m.grid, m.per, atlas, m.soft); self.postMessage({ id: m.id, out: g }, [g.cells.buffer, g.list.buffer, g.amb.buffer]); }
  } catch (e) { self.postMessage({ id: m.id, error: String(e?.message || e) }); }
};
