// Builds houses off the main thread. { id, spec, seed, house, detail, place } -> the arrays, transferred.
import { HOUSES } from './houses.js';
import { building } from './building.js';
self.onmessage = (e) => {
  const { id, name, seed, house, detail } = e.data;
  try {
    const out = building(HOUSES[name], { seed, house, detail });
    self.postMessage({ id, out }, [out.pos, out.uv, out.nor, out.col, out.mat, out.index].map((a) => a.buffer));
  } catch (err) { self.postMessage({ id, error: String(err?.stack || err) }); }
};
