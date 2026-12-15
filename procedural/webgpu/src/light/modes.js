// WebGPU + TSL Graphics Mixer: independent mix-and-match toggles & live strength sliders for
// baked shadows, baked path-traced GI, puddle SSR, real-time SSGI, depth-only TSL GTAO,
// atmospheric fog scatter, volumetric fog, god-rays (light shafts), anamorphic neon glare, HDR bloom, exposure, character shadows/SSGI, and lantern halos.

const GI_PRESETS = {
  off:   { volume: false, bounce: 0.60, spec: 2.2, sky: 1.00 },
  moody: { volume: true,  bounce: 0.20, spec: 3.2, sky: 1.25 },
  full:  { volume: true,  bounce: 0.95, spec: 2.2, sky: 1.00 },
};

const BOOL_KEYS = new Set([
  'bakedShadows',
  'puddles',
  'ssgi',
  'gtao',
  'fogScatter',
  'volFog',
  'godRays',
  'glare',
  'charShadows',
  'charSsgi',
  'halos',
]);

const NUM_KEYS = {
  puddleStrength:     { min: 0,    max: 2.0,  def: 1.0 },
  puddleCoverage:     { min: 0.10, max: 0.80, def: 0.42 },
  ssgiStrength:       { min: 0,    max: 1.5,  def: 0.45 },
  gtaoStrength:       { min: 0,    max: 1.5,  def: 0.78 },
  fogScatterStrength: { min: 0,    max: 1.5,  def: 0.55 },
  volFogStrength:     { min: 0,    max: 1.5,  def: 0.60 },
  godRaysStrength:    { min: 0,    max: 1.5,  def: 0.65 },
  glareStrength:      { min: 0,    max: 1.0,  def: 0.35 },
  bloomStrength:      { min: 0,    max: 0.8,  def: 0.24 },
  exposure:           { min: 0.65, max: 1.35, def: 0.90 },
};

export function createGraphicsMixer(ctx) {
  if (ctx?.graphics) {
    ctx.graphics.sync?.();
    return ctx.graphics;
  }

  const params = typeof location !== 'undefined' ? new URLSearchParams(location.search) : null;
  const bakeOff = params?.get('bake') === '0' || ctx?.lights?.baked?.want === false;
  const gtaoOff = params?.get('gtao') === '0' || params?.has('nogtao');
  const puddlesOff = params?.get('ssr') === '0' || params?.has('nossr') || params?.get('puddles') === '0';
  const volFogOff = params?.get('volfog') === '0' || params?.has('novolfog');
  const godRaysOff = params?.get('godrays') === '0' || params?.has('nogodrays');
  const halosOff = params?.get('halos') === '0';

  const state = {
    bakedShadows: !bakeOff,
    bakedGi: 'off',
    puddles: !puddlesOff,
    puddleStrength: NUM_KEYS.puddleStrength.def,
    puddleCoverage: NUM_KEYS.puddleCoverage.def,
    ssgi: true,
    ssgiStrength: NUM_KEYS.ssgiStrength.def,
    gtao: !gtaoOff,
    gtaoStrength: NUM_KEYS.gtaoStrength.def,
    fogScatter: true,
    fogScatterStrength: NUM_KEYS.fogScatterStrength.def,
    volFog: !volFogOff,
    volFogStrength: NUM_KEYS.volFogStrength.def,
    godRays: !godRaysOff,
    godRaysStrength: NUM_KEYS.godRaysStrength.def,
    glare: false,
    glareStrength: NUM_KEYS.glareStrength.def,
    bloomStrength: NUM_KEYS.bloomStrength.def,
    exposure: NUM_KEYS.exposure.def,
    charShadows: false,
    charSsgi: false,
    halos: !halosOff,
  };

  // Optional legacy ?lightmode= support for deep links
  const qp = params?.get('lightmode');
  if (qp === 'off') { state.bakedShadows = false; state.bakedGi = 'off'; }
  else if (qp === 'shadows') { state.bakedShadows = true; state.bakedGi = 'off'; }
  else if (qp === 'pt_moody') { state.bakedShadows = true; state.bakedGi = 'moody'; }
  else if (qp === 'pt_full' || qp === 'full') { state.bakedShadows = true; state.bakedGi = 'full'; }

  const listeners = new Set();

  function apply() {
    const gi = GI_PRESETS[state.bakedGi] || GI_PRESETS.off;
    const lamps = !!state.bakedShadows;
    const mode = state.bakedGi === 'moody'
      ? 'pt_moody'
      : state.bakedGi === 'full'
        ? 'pt_full'
        : lamps
          ? 'shadows'
          : 'off';

    const baked = ctx?.lights?.baked;
    if (baked?.configure) {
      baked.configure({
        mode,
        lamps,
        volume: gi.volume,
        bounce: gi.bounce,
        spec: gi.spec,
        sky: gi.sky,
        taps: lamps ? 2 : null,
      });
    } else if (baked?.setMode) {
      baked.setMode(gi.volume ? 'full' : lamps ? 'shadows' : 'off');
    }

    ctx?.post?.setGraphics?.({
      puddles: !!state.puddles,
      puddleStrength: state.puddleStrength,
      puddleCoverage: state.puddleCoverage,
      ssgi: !!state.ssgi,
      ssgiStrength: state.ssgiStrength,
      gtao: !!state.gtao,
      gtaoStrength: state.gtaoStrength,
      fogScatter: !!state.fogScatter,
      fogScatterStrength: state.fogScatterStrength,
      volFog: !!state.volFog,
      volFogStrength: state.volFogStrength,
      godRays: !!state.godRays,
      godRaysStrength: state.godRaysStrength,
      glare: !!state.glare,
      glareStrength: state.glareStrength,
      bloomStrength: state.bloomStrength,
      exposure: state.exposure,
      charSsgi: !!state.charSsgi,
    });

    ctx?.capsuleShadows?.setEnabled?.(!!state.charShadows);

    if (ctx?.halos?.setEnabled) {
      ctx.halos.setEnabled(!!state.halos);
    } else if (ctx?.halos?.mesh) {
      ctx.halos.mesh.visible = !!state.halos;
    } else if (ctx?.scene?.getObjectByName) {
      const haloMesh = ctx.scene.getObjectByName('lantern_halos');
      if (haloMesh) haloMesh.visible = !!state.halos;
    }
  }

  function notify(key, value) {
    for (const fn of listeners) {
      try { fn(state, key, value); } catch (e) { console.warn('[light/modes] onChange failed', e); }
    }
  }

  function setOne(key, value) {
    if (BOOL_KEYS.has(key)) {
      const next = !!value;
      if (state[key] === next) return false;
      state[key] = next;
      return true;
    }
    if (key === 'bakedGi') {
      const next = GI_PRESETS[value] ? value : null;
      if (!next || state.bakedGi === next) return false;
      state.bakedGi = next;
      return true;
    }
    const spec = NUM_KEYS[key];
    if (spec) {
      const raw = Number(value);
      if (!Number.isFinite(raw)) return false;
      const next = Math.min(spec.max, Math.max(spec.min, raw));
      if (Math.abs(state[key] - next) < 1e-6) return false;
      state[key] = next;
      return true;
    }
    return false;
  }

  const api = {
    state,
    set(key, value) {
      if (key && typeof key === 'object') {
        let anyChanged = false;
        for (const [k, v] of Object.entries(key)) {
          if (setOne(k, v)) anyChanged = true;
        }
        apply();
        if (anyChanged) notify(null, state);
        return state;
      }
      const changed = setOne(key, value);
      apply();
      if (changed) notify(key, state[key]);
      return state;
    },
    sync() {
      apply();
      return state;
    },
    onChange(fn) {
      if (typeof fn !== 'function') return () => {};
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
  };

  if (ctx) ctx.graphics = api;
  apply();
  return api;
}

export const createLightModes = createGraphicsMixer;
