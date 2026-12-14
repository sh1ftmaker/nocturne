// Web Worker: builds procedural street tree meshes for a land's kit in the background.
import { buildTreeGeo } from './treeGen.js';

self.onmessage = (e) => {
  const { id, specs } = e.data;
  try {
    const out = specs.map((s) => buildTreeGeo(s));
    const xfer = [];
    for (const o of out) xfer.push(o.pos.buffer, o.nrm.buffer, o.nkm.buffer, o.kit.buffer, o.idx.buffer);
    self.postMessage({ id, out }, xfer);
  } catch (err) {
    self.postMessage({ id, error: err?.message || String(err) });
  }
};
