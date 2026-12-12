// The jobs of core/backroom.js. A worker knows nothing of the page's import map, so everything it pulls in names its
// files by path (vendor/three.module.js), never by 'three'.
import { scaleHere } from './backroom.js';
import { measureBody } from '../people/vrmMeasure.js';
import { retargetPlain } from '../people/vrmRetarget.js';
import { dropOnto } from './drops.js';
import { coarse } from '../people/coarse.js';

const sources = new Map(); // the clips of a motion file, sent once

const jobs = {
  picture: async ({ blob, how, max, quality }) => { const b = await scaleHere(blob, how, max, quality); return [b, [b]]; },
  measure: (d) => [measureBody(d)],
  drops: (d) => [dropOnto(d)],
  coarse: (d) => { const r = coarse(d); return [r, Object.values(r).filter((a) => a?.buffer).map((a) => a.buffer)]; },
  retarget({ key, source, rig, opts }) {
    if (source) sources.set(key, source);
    const r = retargetPlain(sources.get(key), rig, opts);
    return [r, [...new Set(Object.values(r.clips).flatMap((c) => c.tracks.flatMap((t) => [t.times.buffer, t.values.buffer])))]];
  },
};

self.onmessage = async ({ data: { id, name, data } }) => {
  try {
    const [result, transfer] = await jobs[name](data);
    self.postMessage({ id, result }, transfer || []);
  } catch (e) { self.postMessage({ id, error: String(e?.stack || e).slice(0, 400) }); }
};
