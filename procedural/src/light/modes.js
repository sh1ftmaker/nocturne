// Physical lighting modes (4096-ray Embree 5-bounce path-traced GI + 4-tap baked lamp shadows).
// Strictly zero extra scene material samplers (Apple Silicon MAX_TEXTURE_IMAGE_UNITS = 16 safe).

export const LIGHT_MODES = [
  { id: 'shadows',  label: 'Baked Shadows',         short: 'Shadows' },
  { id: 'pt_moody', label: 'Path-Traced (Moody)',   short: 'PT Moody' },
  { id: 'pt_full',  label: 'Path-Traced (Full GI)', short: 'PT Full' },
  { id: 'off',      label: 'Dynamic Only',          short: 'Off' },
];

const PRESETS = {
  shadows: {
    baked: { lamps: true, volume: false, bounce: 0.6, spec: 2.2, sky: 1.0, taps: 2 },
  },
  pt_moody: {
    baked: { lamps: true, volume: true, bounce: 0.20, spec: 3.2, sky: 1.25, taps: 2 },
  },
  pt_full: {
    baked: { lamps: true, volume: true, bounce: 0.95, spec: 2.2, sky: 1.0, taps: 2 },
  },
  off: {
    baked: { lamps: false, volume: false, bounce: 0.6, spec: 2.2, sky: 1.0, taps: null },
  },
};

const BY_ID = Object.fromEntries(LIGHT_MODES.map((m) => [m.id, m]));
const ALIASES = { full: 'pt_full' };

export function createLightModes(ctx) {
  if (ctx?.lightModes) {
    ctx.lightModes.sync?.();
    return ctx.lightModes;
  }

  const listeners = new Set();
  const qp = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('lightmode') : null;
  const fallback = ctx?.lights?.baked?.want === false ? 'off' : 'shadows';
  let activeId = (qp && BY_ID[qp]) ? qp : fallback;

  function apply(id) {
    const preset = PRESETS[id];
    if (!preset) return;
    const baked = ctx?.lights?.baked;
    if (baked?.configure) {
      baked.configure({ mode: id, ...preset.baked });
    } else if (baked?.setMode) {
      baked.setMode(preset.baked.volume ? 'full' : preset.baked.lamps ? 'shadows' : 'off');
    }
    ctx?.post?.setLook?.(preset.post);
  }

  const api = {
    list: LIGHT_MODES,
    get mode() { return activeId; },
    current() { return BY_ID[activeId]; },
    sync() { apply(activeId); return BY_ID[activeId]; },
    set(id) {
      const resolved = ALIASES[id] || id;
      if (!BY_ID[resolved]) return BY_ID[activeId];
      const changed = resolved !== activeId;
      activeId = resolved;
      apply(activeId);
      const obj = BY_ID[activeId];
      if (changed) {
        for (const fn of listeners) {
          try { fn(obj); } catch (e) { console.warn('[light/modes] onChange failed', e); }
        }
      }
      return obj;
    },
    next() {
      const idx = LIGHT_MODES.findIndex((m) => m.id === activeId);
      const nextMode = LIGHT_MODES[(idx + 1) % LIGHT_MODES.length];
      return api.set(nextMode.id);
    },
    onChange(fn) {
      if (typeof fn !== 'function') return () => {};
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
  };

  if (ctx) ctx.lightModes = api;
  apply(activeId);
  return api;
}
