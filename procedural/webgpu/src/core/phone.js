// Staying inside a phone's memory. A phone browser gives a page some 1 to 1.5 GB for everything (graphics card
// included) and kills the tab without a word when it goes over. On a phone or tablet (a coarse pointer; desktop is
// untouched by all of this):
//
//   capTextures(loader, max)   every picture a GLTFLoader reads comes in small, two at a time, and gets its max pixels
//                              only while something near the camera shows it (core/pictures.js)
//   phoneFile(url)             the reduced copy of a VRM (tools/phone_vrm.py makes them; run it for a new one)
//   turns(n)                   at most n of these loads at once
//   keepInMemory(ctx)          a decoded picture is let go once the graphics card has it, and so are the vertex arrays
//                              of the lands, the buildings and the mascots (the card holds them; the page need not
//                              hold them a second time); and if the tab dies or
//                              the card gives up, the next start is lighter by one step (CARE):
//                              1: smaller pictures, no crews, few physical guests; 2 (SAFE): no VRM characters, no physics
//                              bodies. Three good minutes in the park take one step back, half an hour takes them all.
//
// ?safe=1 or 2 tries such a start, ?safe=0 leaves it. ?vertices=keep keeps the vertex arrays (to measure what letting go saves). ?touch=1 gives a desktop browser the phone's loading.
import * as THREE from 'three';
import { ImageBitmapLoader } from 'three';
import { isTouch } from './touch.js';
import { picture, startPictures, streamed } from './pictures.js';
import { hasCopy } from '../people/farbody.js';
import { each, inSlices } from './slices.js';

export const PHONE = isTouch(); // as the page opened: a laptop's touch screen used later changes nothing here

const EDITION = /\/(afterglow|hexwood|procedural)\//.exec(globalThis.location?.pathname || '')?.[1], HERE = EDITION ? `.${EDITION}` : ''; // (core/state.js)
const ALIVE = 'nk.alive', STEP = 'nk.care', UNTIL = 'nk.careUntil';
const store = {
  get(k) { try { return +localStorage.getItem(k + HERE) || 0; } catch { return 0; } },
  set(k, v) { try { if (v) localStorage.setItem(k + HERE, v); else localStorage.removeItem(k + HERE); } catch { /* private mode */ } },
};
const HALF_HOUR = 18e5;
const step = () => (store.get(UNTIL) > Date.now() ? Math.min(2, store.get(STEP)) : 0);
const setStep = (n) => { store.set(STEP, n); store.set(UNTIL, n ? Date.now() + HALF_HOUR : 0); };
const asked = new URLSearchParams(location.search).get('safe');
if (PHONE) {
  store.set('nk.safeUntil', 0); // (the old way: everything off for a day)
  if (asked === '0') setStep(0);
  // the mark of a page that was open and on screen a moment ago, and never got to say goodbye
  else if (Date.now() - store.get(ALIVE) < 40000) setStep(Math.min(2, step() + 1));
  store.set(ALIVE, 0);
}
/** 0, or how carefully to start after crashes: 1 lighter, 2 with as little as makes a park. */
export const CARE = !PHONE ? 0 : asked !== null ? Math.min(2, Math.max(0, +asked || 0)) : step();
export const SAFE = CARE === 2;

export const CHARACTER = CARE ? 512 : 1024; // pixels along the longer side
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
      return picture(blob, how, this.max); // small at first (core/pictures.js)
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

/** three.js knows Safari by "Version/..": Chrome and the others on an iPhone are the same Safari and do not say it. */
const MODERN = typeof createImageBitmap !== 'undefined' && Number(/(?:iPhone )?OS (\d+)_/.exec(navigator.userAgent)?.[1]) >= 17;

export function capTextures(loader, max) {
  if (!PHONE) return loader;
  loader.register((parser) => {
    const was = parser.textureLoader;
    if (was.isImageBitmapLoader || MODERN) {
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
function* freePictures({ scene, renderer }, waiting) {
  const bySource = new Map();
  const seen = new Set();
  const note = (t) => {
    if (!t?.isTexture || seen.has(t)) return;
    seen.add(t);
    if (!(t.source?.data instanceof ImageBitmap) || t.source.nkFreed || streamed(t.source)) return;
    if (!bySource.has(t.source)) bySource.set(t.source, []);
    bySource.get(t.source).push(t);
  };
  const mats = new Set();
  yield* each(scene, null, (o) => { for (const m of [].concat(o.material || [])) mats.add(m); });
  for (const m of mats) {
    yield;
    for (const k in m) note(m[k]);
    for (const u of Object.values(m.uniforms || {})) note(u?.value);
  }
  yield;
  if (!renderer?.properties?.get) return;
  for (const [source, textures] of bySource) { // (in one go: what is closed must be what was just looked at)
    const there = textures.every((t) => { const p = renderer.properties.get(t); return p?.__webglTexture && p.__version === t.version; });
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

/** Normals of 12 bytes -> 4: the lands were exported with floats (the catalogue and the far meshes already come small). */
function slimNormals(g) {
  const n = g.attributes.normal;
  if (!(n?.array instanceof Float32Array) || n.itemSize !== 3 || n.isInterleavedBufferAttribute || n.usage !== THREE.StaticDrawUsage) return;
  const from = n.array, to = new Int8Array(n.count * 4);
  for (let i = 0, j = 0; i < from.length; i += 3, j += 4) {
    to[j] = Math.round(from[i] * 127); to[j + 1] = Math.round(from[i + 1] * 127); to[j + 2] = Math.round(from[i + 2] * 127);
  }
  g.dispose(); // what the card has of it goes, and it is sent again when next drawn
  uploaded.delete(n);
  g.setAttribute('normal', new THREE.BufferAttribute(to, 4, true));
}

/** Lets go of the vertex arrays of everything the card has taken. Returns the bytes freed. */
function* freeVertices({ scene }) {
  if (!uploaded.size) return 0;
  let freed = 0;
  const geometries = new Set(), lands = new Set();
  const visit = (o, still) => {
    if (o.name.startsWith('DYN__')) still = false;
    const g = o.geometry;
    if (g && still && o.isMesh && !o.isSkinnedMesh && !o.userData.nkWater && !KEEP.test(o.name) && !(o.material && KEEP.test([].concat(o.material)[0]?.name || ''))) { geometries.add(g); if (!o.isInstancedMesh) lands.add(g); }
    else if (g && o.isMesh && (o.isSkinnedMesh ? hasCopy(g) : /_farbody$/.test(o.name))) geometries.add(g);
    return still;
  };
  for (const c of [...scene.children]) yield* each(c, STATIC_ROOT.test(c.name), visit);
  let slimmed = 0;
  for (const g of lands) {
    if (g.nkSlim) continue;
    g.nkSlim = true;
    slimNormals(g);
    yield;
    if (++slimmed >= 40) break; // a few at a time
  }
  for (const g of geometries) {
    yield;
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
  startPictures(ctx);
  const waiting = new Set();
  let calm = 0;
  let busy = false;
  const sweep = async () => {
    if (document.hidden || busy) return;
    busy = true;
    try { await work(); } finally { busy = false; }
  };
  const work = async () => {
    await inSlices(freePictures(ctx, waiting));
    // once every module has read what it wants of the geometry (main.js sets ctx.modules last), and two sweeps on
    if (ctx.modules && ++calm > 1 && new URLSearchParams(location.search).get('vertices') !== 'keep') ctx.vertexBytesFreed = (ctx.vertexBytesFreed || 0) + await inSlices(freeVertices(ctx));
  };
  setInterval(sweep, 4000);

  const alive = () => store.set(ALIVE, document.hidden ? 0 : Date.now());
  alive();
  setInterval(alive, 10000);
  if (CARE && asked === null) {
    let good = 0; // seconds in the park, on screen
    const t = setInterval(() => { if (ctx.started && !document.hidden && (good += 5) >= 180) { setStep(CARE - 1); clearInterval(t); } }, 5000);
  }
  document.addEventListener('visibilitychange', alive);
  window.addEventListener('pagehide', () => store.set(ALIVE, 0));

  // The card gave up on the page (iOS does this before it kills a tab). Its pictures are gone, so start again, lighter.
  ctx.renderer.domElement.addEventListener('webglcontextlost', () => {
    if (document.hidden) { document.addEventListener('visibilitychange', () => location.reload(), { once: true }); store.set(ALIVE, 0); return; }
    setStep(Math.min(2, CARE + 1));
    store.set(ALIVE, 0);
    if (!SAFE || performance.now() > 120000) { location.reload(); return; }
    // even the light start did not hold: say so rather than reload for ever
    const title = document.getElementById('title');
    title.style.display = '';
    title.classList.remove('gone', 'ready');
    title.querySelector('.load-label').textContent = 'This phone ran out of memory. Close other tabs and open the park again.';
  });
}
