// Staying inside a phone's memory. A phone browser gives a page some 1 to 1.5 GB for everything (graphics card
// included) and kills the tab without a word when it goes over. On a phone or tablet (a coarse pointer; desktop is
// untouched by all of this):
//
//   capTextures(loader, max)   every texture a GLTFLoader reads is scaled down to max pixels as it is decoded,
//                              two at a time, so the full-size pictures never pile up
//   phoneFile(url)             the reduced copy of a VRM (tools/phone_vrm.py makes them; run it for a new one)
//   turns(n)                   at most n of these loads at once
//   keepInMemory(ctx)          a decoded picture is let go once the graphics card has it, and so are the vertex arrays
//                              of the lands, the buildings and the mascots (the card holds them; the page need not
//                              hold them a second time); and if the tab dies or
//                              the card gives up, the next start is SAFE: no VRM characters, no physics bodies
//
// ?safe=1 tries the safe start, ?safe=0 leaves it. ?vertices=keep keeps the vertex arrays (to measure what letting go saves). ?touch=1 gives a desktop browser the phone's loading.
import * as THREE from 'three';
import { ImageBitmapLoader } from 'three';
import { isTouch } from './touch.js';
import { hasCopy } from '../people/farbody.js';

export const PHONE = isTouch(); // as the page opened: a laptop's touch screen used later changes nothing here

const ALIVE = 'nk.alive', SAFE_UNTIL = 'nk.safeUntil';
const store = {
  get(k) { try { return +localStorage.getItem(k) || 0; } catch { return 0; } },
  set(k, v) { try { if (v) localStorage.setItem(k, v); else localStorage.removeItem(k); } catch { /* private mode */ } },
};
const DAY = 864e5;
const asked = new URLSearchParams(location.search).get('safe');
if (PHONE) {
  if (asked === '0') store.set(SAFE_UNTIL, 0);
  // the mark of a page that was open and on screen a moment ago, and never got to say goodbye
  else if (Date.now() - store.get(ALIVE) < 40000) store.set(SAFE_UNTIL, Date.now() + DAY);
  store.set(ALIVE, 0);
}
/** True after a crash (for a day): start with as little as makes a park. */
export const SAFE = PHONE && (asked === '1' || (asked !== '0' && store.get(SAFE_UNTIL) > Date.now()));

export const CHARACTER = SAFE ? 512 : 1024; // pixels along the longer side
export const SCENERY = 512;

/** -> run(job): at most n jobs at once on a phone, all of them at once elsewhere. */
export function turns(n) {
  if (!PHONE) return (job) => job();
  let busy = 0;
  const waiting = [];
  const next = () => { busy--; waiting.shift()?.(); };
  return async (job) => {
    if (busy >= n) await new Promise((r) => waiting.push(r));
    busy++;
    try { return await job(); } finally { next(); }
  };
}

const decoding = turns(2);

class SmallBitmaps extends ImageBitmapLoader {
  constructor(manager, max) { super(manager); this.max = max; }

  load(url, onLoad, onProgress, onError) {
    this.manager.itemStart(url);
    decoding(async () => {
      const blob = await (await fetch(this.manager.resolveURL((this.path || '') + url))).blob();
      const how = { ...this.options, colorSpaceConversion: 'none' };
      const full = await createImageBitmap(blob, how);
      const k = this.max / Math.max(full.width, full.height);
      if (k >= 1) return full;
      try {
        const small = await createImageBitmap(full, {
          ...how, resizeWidth: Math.max(1, Math.round(full.width * k)), resizeHeight: Math.max(1, Math.round(full.height * k)), resizeQuality: 'medium',
        });
        full.close();
        return small;
      } catch { return full; }
    }).then((b) => { onLoad?.(b); }, (e) => { onError?.(e); this.manager.itemError(url); }).finally(() => this.manager.itemEnd(url));
  }
}

/** A picture element scaled down to max pixels (a canvas), or itself when it is small enough or this is no phone. */
export function smaller(image, max) {
  const k = max / Math.max(image?.width || 0, image?.height || 0);
  if (!PHONE || !(k < 1)) return image;
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(image.width * k));
  c.height = Math.max(1, Math.round(image.height * k));
  c.getContext('2d').drawImage(image, 0, 0, c.width, c.height);
  return c;
}

export function capTextures(loader, max) {
  if (!PHONE) return loader;
  loader.register((parser) => {
    const was = parser.textureLoader;
    if (was.isImageBitmapLoader) {
      parser.textureLoader = new SmallBitmaps(was.manager, max);
    } else {
      // Safari before 17: picture elements
      const load = was.load.bind(was);
      was.load = (url, done, progress, fail) => load(url, (t) => { t.image = smaller(t.image, max); done?.(t); }, progress, fail);
    }
    return { name: 'nk_phone_textures' };
  });
  return loader;
}

export const phoneFile = (url) => (PHONE ? url.replace('assets/vrm/', 'assets/vrm/phone/') : url);

// ------------------------------------------------------------------ once the park is open

/** Lets go of the decoded pictures (ImageBitmaps) that the graphics card has its own copy of. */
function freePictures({ scene, renderer }, waiting) {
  const bySource = new Map();
  const seen = new Set();
  const note = (t) => {
    if (!t?.isTexture || seen.has(t)) return;
    seen.add(t);
    if (!(t.source?.data instanceof ImageBitmap) || t.source.nkFreed) return;
    if (!bySource.has(t.source)) bySource.set(t.source, []);
    bySource.get(t.source).push(t);
  };
  const mats = new Set();
  scene.traverse((o) => { for (const m of [].concat(o.material || [])) mats.add(m); });
  for (const m of mats) {
    for (const k in m) note(m[k]);
    for (const u of Object.values(m.uniforms || {})) note(u?.value);
  }
  for (const [source, textures] of bySource) {
    const there = textures.every((t) => { const p = renderer.properties.get(t); return p.__webglTexture && p.__version === t.version; });
    if (!there) { waiting.delete(source); continue; }
    if (!waiting.has(source)) { waiting.add(source); continue; } // seen twice: nobody is still changing it
    waiting.delete(source);
    source.nkFreed = true;
    source.data.close();
    // a later clone shares the uploaded copy; it must not ask for the picture again
    Object.defineProperty(source, 'needsUpdate', { set() {} });
  }
}

// ------------------------------------------------------------------ vertex arrays

// Every attribute the card has taken (core of three: BufferAttribute.onUploadCallback is called after each upload; the
// default does nothing). A phone only: the page keeps the lands' vertices, 190 MB of them, for nothing once the card
// has its own copy of each.
const uploaded = new Set();
if (PHONE) {
  THREE.BufferAttribute.prototype.onUploadCallback = function nkUploaded() {
    if (this.usage === THREE.StaticDrawUsage && this.array) uploaded.add(this);
  };
}
// what stands still and is never read again once drawn: the lands' own meshes, the catalogue buildings, the far meshes
// (modules/far.js); not their moving parts (DYN__), nor water (holds/route.js reads it, water/ reshapes it)
const STATIC_ROOT = /^(zone_|buildings$|far_lands$)/;
const KEEP = /water|foam|waterfall/i;

// A skinned mesh whose geometry has let go of its arrays (and a later clone of it) keeps the sphere it had: the stock method would read them.
if (PHONE) {
  const own = THREE.SkinnedMesh.prototype.computeBoundingSphere;
  THREE.SkinnedMesh.prototype.computeBoundingSphere = function () {
    const g = this.geometry;
    if (g.attributes.position && !g.attributes.position.array && g.boundingSphere) {
      this.boundingSphere = (this.boundingSphere || new THREE.Sphere()).copy(g.boundingSphere);
      return;
    }
    own.call(this);
  };
}

/** Lets go of the vertex arrays of everything the card has taken. Returns the bytes freed. */
function freeVertices({ scene }, ready) {
  if (!uploaded.size) return 0;
  let freed = 0;
  const geometries = new Set();
  const walk = (o, still) => {
    if (o.name.startsWith('DYN__')) still = false;
    const g = o.geometry;
    if (g && still && o.isMesh && !o.isSkinnedMesh && !o.userData.nkWater && !KEEP.test(o.name) && !(o.material && KEEP.test([].concat(o.material)[0]?.name || ''))) geometries.add(g);
    else if (g && o.isMesh && (o.isSkinnedMesh ? hasCopy(g) : /_farbody$/.test(o.name))) geometries.add(g);
    for (const c of o.children) walk(c, still);
  };
  for (const c of scene.children) walk(c, STATIC_ROOT.test(c.name));
  for (const g of geometries) {
    const list = [...Object.values(g.attributes)];
    if (g.index) list.push(g.index);
    if (!list.length || !list.every((a) => !a.array || uploaded.has(a))) continue;
    if (!list.some((a) => a.array)) continue;
    if (!g.boundingSphere) g.computeBoundingSphere();
    if (!g.boundingBox) g.computeBoundingBox();
    for (const a of list) {
      if (!a.array || a.isInterleavedBufferAttribute || a.isInstancedBufferAttribute) continue;
      freed += a.array.byteLength;
      uploaded.delete(a);
      a.array = null;
    }
  }
  for (const a of uploaded) if (!a.array) uploaded.delete(a);
  return freed;
}

export function keepInMemory(ctx) {
  if (!PHONE) return;
  const waiting = new Set();
  let calm = 0;
  const sweep = () => {
    if (document.hidden) return;
    freePictures(ctx, waiting);
    // once every module has read what it wants of the geometry (main.js sets ctx.modules last), and two sweeps on
    if (ctx.modules && ++calm > 1 && new URLSearchParams(location.search).get('vertices') !== 'keep') ctx.vertexBytesFreed = (ctx.vertexBytesFreed || 0) + freeVertices(ctx);
  };
  setInterval(sweep, 4000);

  const alive = () => store.set(ALIVE, document.hidden ? 0 : Date.now());
  alive();
  setInterval(alive, 10000);
  document.addEventListener('visibilitychange', alive);
  window.addEventListener('pagehide', () => store.set(ALIVE, 0));

  // The card gave up on the page (iOS does this before it kills a tab). Its pictures are gone, so start again, lighter.
  ctx.renderer.domElement.addEventListener('webglcontextlost', () => {
    if (document.hidden) { document.addEventListener('visibilitychange', () => location.reload(), { once: true }); store.set(ALIVE, 0); return; }
    store.set(SAFE_UNTIL, Date.now() + DAY);
    store.set(ALIVE, 0);
    if (!SAFE || performance.now() > 120000) { location.reload(); return; }
    // even the light start did not hold: say so rather than reload for ever
    const title = document.getElementById('title');
    title.style.display = '';
    title.classList.remove('gone', 'ready');
    title.querySelector('.load-label').textContent = 'This phone ran out of memory. Close other tabs and open the park again.';
  });
}
