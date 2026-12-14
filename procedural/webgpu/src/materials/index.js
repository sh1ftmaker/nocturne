// Material library module: every non-emissive surface of the park gets its look from its material NAME.
// docs/materials/AUTHORING.md (names), RESEARCH.md (why). modules/surfaces.js calls ctx.materials when it
// swaps GLB materials; if this module fails to load or is switched off (?mat=0) surfaces.js draws as before.
import { createLibrary } from './library.js';
import { GRID } from '../core/lighting.js';

const params = new URLSearchParams(location.search);

export default {
  id: 'materials',
  async init(ctx) {
    if (params.get('mat') === '0') return;
    const table = await (await fetch(new URL('./table.json', import.meta.url), { cache: 'no-cache' })).json();
    const lib = createLibrary(table, { anisotropy: Math.min(8, ctx.renderer.capabilities.getMaxAnisotropy()), breakShader: params.get('mat') === 'break' });
    const B = ctx.world.bounds;
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    lib.setLands((x, z) => ctx.world.zoneAt({ x: clamp(x, B.x0 + 0.5, B.x1 - 0.5), z: clamp(z, B.z0 + 0.5, B.z1 - 0.5) }), GRID);
    if (params.get('mattex') !== '0') {
      // Prioritize 1.5 MB LanternTown PBR textures ahead of GLB/kit models
      lib.pbrReady = lib.loadPbr(new URL('../../../assets/pbr/', import.meta.url).href).catch((e) => console.warn('[materials/pbr]', e));
      await lib.pbrReady;
      lib.dressed = lib.loadTextures(new URL('../../../../assets/tex/', import.meta.url).href).catch((e) => console.warn('[materials] textures', e));
    }
    if (params.get('mat') === 'flat') lib.debug({ flat: true });
    if (params.has('matbake')) lib.debug({ flat: params.get('mat') === 'flat', bake: Number(params.get('matbake')) }); // ?matbake=0: ignore baked AO / curvature / height
    lib.watch(ctx.renderer);
    // a compile can fail late (async link, a GPU under contention) or the context can be lost and restored: look
    // again after the first frames and after every restore, and fall back to the original materials if needed
    for (const ms of [1500, 5000, 15000]) setTimeout(() => { try { lib.check(ctx.renderer); } catch (e) { /* ignore */ } }, ms);
    ctx.renderer.domElement.addEventListener('webglcontextrestored', () => setTimeout(() => { try { lib.check(ctx.renderer); } catch (e) { /* ignore */ } }, 3000));
    ctx.materials = lib;
  },
};
