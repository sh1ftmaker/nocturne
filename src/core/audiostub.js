// Silent stand-in used when core/audio.js is missing or broken, and a safety wrapper around the real one.
const stub = {
  unlock() {}, sfx() {}, voice() { return Promise.resolve(); }, stopVoice() {}, music() {},
  setZone() {}, duck() {}, update() {}, setVolume() {},
};

export function wrapAudio(real) {
  const out = {};
  const warned = new Set();
  const fail = (k, e) => {
    if (!warned.has(k)) { warned.add(k); console.warn(`[audio] ${k} failed`, e); }
  };
  for (const k of Object.keys(stub)) {
    out[k] = (...args) => {
      try {
        const fn = real && typeof real[k] === 'function' ? real[k] : stub[k];
        const r = fn.apply(real || stub, args);
        if (k === 'voice') return Promise.resolve(r).catch((e) => fail(k, e));
        if (r && typeof r.catch === 'function') r.catch((e) => fail(k, e));
        return r;
      } catch (e) {
        fail(k, e);
        return k === 'voice' ? Promise.resolve() : undefined;
      }
    };
  }
  out.silent = !real;
  out.raw = real || null;
  return out;
}

export async function loadAudio(ctx) {
  try {
    const m = await import('./audio.js');
    let a = m.default || m.audio || m.createAudio;
    if (typeof a === 'function') a = a(ctx);
    a = await a;
    if (!a) a = m;
    if (typeof a.init === 'function') await a.init(ctx);
    return wrapAudio(a);
  } catch (e) {
    console.warn('[audio] core/audio.js unavailable, running silent', e);
    return wrapAudio(null);
  }
}
