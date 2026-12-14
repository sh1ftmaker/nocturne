// A few module workers that share a queue. GitHub Pages cannot send the headers SharedArrayBuffer needs, so results
// come back as transferred buffers (moved, not copied). Where a worker will not start, `fallback` does the job here.
import { PHONE } from './phone.js';
export const THREADS = Math.max(1, Math.min(PHONE ? 1 : 6, (navigator.hardwareConcurrency || 4) - 1));
export function pool(url, { size = THREADS, fallback = null } = {}) {
  const idle = [], queue = [], all = [], jobs = new Map(); let next = 1, dead = false;
  const local = async (j) => { try { if (!fallback) throw new Error('no worker'); j.ok(await fallback(j.msg)); } catch (e) { j.no(e); } };
  const pump = () => { while (queue.length && idle.length) { const w = idle.pop(), j = queue.shift(); w.job = j; jobs.set(j.id, j); w.postMessage({ ...j.msg, id: j.id }, j.give); } };
  const fail = () => { dead = true; for (const w of all) w.terminate(); for (const j of [...jobs.values(), ...queue.splice(0)]) local(j); jobs.clear(); };
  try {
    for (let i = 0; i < size; i++) {
      const w = new Worker(url, { type: 'module' });
      w.onmessage = ({ data }) => { const j = jobs.get(data.id); jobs.delete(data.id); idle.push(w); if (j) data.error ? j.no(new Error(data.error)) : j.ok(data.out); pump(); };
      w.onerror = (e) => { e.preventDefault?.(); if (!dead) { console.warn('[pool] worker failed, working on the page instead:', e.message); fail(); } };
      all.push(w); idle.push(w);
    }
  } catch { dead = true; }
  return {
    size: all.length,
    run: (msg, give = []) => new Promise((ok, no) => { const j = { id: next++, msg, give: dead ? [] : give, ok, no }; if (dead) local(j); else { queue.push(j); pump(); } }),
    close() { for (const w of all) w.terminate(); dead = true; },
  };
}
