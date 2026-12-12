// The back room: a worker for sums that would hold up a frame. A mascot who arrives while the guest is walking about
// brings some 300 ms of them (her clips worked out for her proportions, her measurements, her pictures made smaller);
// here they cost the park nothing but the handing over.
//
//   job(name, data)         -> promise of the answer (core/backroom.worker.js has the jobs); rejects when there is no
//                              worker, or it could not do it: whoever asks then does the sum itself
//   attribute(a)            a BufferAttribute as plain data for a job (copied when it is sent, the original stays)
//   scaledPicture(...)      a picture decoded and made smaller there
let worker = null, dead = typeof Worker === 'undefined' || /[?&]backroom=0\b/.test(globalThis.location?.search || '');
let last = 0;
const open = new Map(); // job number -> { resolve, reject }

function give(e) {
  if (!dead) console.warn('[backroom] closed, the sums are done in the park:', e?.message || e);
  dead = true;
  worker?.terminate();
  worker = null;
  for (const j of open.values()) j.reject(new Error('no back room'));
  open.clear();
}

export function job(name, data, transfer = []) {
  if (dead) return Promise.reject(new Error('no back room'));
  if (!worker) {
    try { worker = new Worker(new URL('./backroom.worker.js', import.meta.url), { type: 'module' }); } catch (e) { give(e); return Promise.reject(e); }
    worker.onmessage = ({ data: m }) => {
      const j = open.get(m.id);
      open.delete(m.id);
      if (m.error) j?.reject(new Error(m.error)); else j?.resolve(m.result);
    };
    worker.onerror = give; // (it could not be loaded: a module worker is too new for this browser)
  }
  const id = ++last;
  return new Promise((resolve, reject) => {
    open.set(id, { resolve, reject });
    try { worker.postMessage({ id, name, data }, transfer); } catch (e) { open.delete(id); reject(e); }
  });
}

const FULL = { Int8Array: 127, Uint8Array: 255, Uint8ClampedArray: 255, Int16Array: 32767, Uint16Array: 65535 };
export function attribute(a) {
  if (!a) return null;
  const inter = a.isInterleavedBufferAttribute, array = inter ? a.data.array : a.array;
  if (!array) return null;
  return { array, stride: inter ? a.data.stride : a.itemSize, offset: inter ? a.offset : 0, size: a.itemSize, count: a.count, unit: a.normalized ? 1 / (FULL[array.constructor.name] || 1) : 1 };
}

/** A picture file as an ImageBitmap of at most max pixels along the longer side. */
export async function scaledPicture(blob, how, max, quality = 'high') {
  try { return await job('picture', { blob, how, max, quality }); } catch { return scaleHere(blob, how, max, quality); }
}

export async function scaleHere(blob, how, max, quality) {
  const big = await createImageBitmap(blob, how);
  const k = max / Math.max(big.width, big.height);
  if (k >= 1) return big;
  const small = await createImageBitmap(big, { ...how, resizeWidth: Math.max(1, Math.round(big.width * k)), resizeHeight: Math.max(1, Math.round(big.height * k)), resizeQuality: quality });
  big.close();
  return small;
}
