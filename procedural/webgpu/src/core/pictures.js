// Pictures that come and go (phones only; core/phone.js hands every picture of a GLB or VRM to it).
//
// Each is first decoded small (MINI pixels) and that copy stays. Twice a second the scene is looked over: what is drawn
// near the camera gets its full picture (decoded again from the file's own bytes, which are kept: a tenth of its size
// on the card), nearest first, up to BUDGET bytes; what has been left behind goes back to the small one and the card's
// memory is freed. So a walk round the park costs no more than standing in one place.
import * as THREE from 'three';
import { scaledPicture } from './backroom.js';
import { each, inSlices } from './slices.js';

const MINI = 128;
const BUDGET = 130e6;
const NEAR = 42, LEFT = 60;              // metres to what it is on: gets its full picture / gives it back
const BODY_NEAR = 22, BODY_LEFT = 34;    // characters
const CHANGES = 2;                       // pictures decoded at once

const kept = new WeakMap(); // bitmap -> what is known of the picture
const known = new Set();
export const stats = { full: 0, bytes: 0, up: 0, down: 0 };

const scaled = (blob, how, max) => scaledPicture(blob, how, max, 'medium'); // (in a worker: core/backroom.js)

/** The small copy of a picture, remembered with all it takes to get the full one (max pixels) later. */
export async function picture(blob, how, max) {
  const mini = await scaled(blob, how, MINI);
  if (Math.max(mini.width, mini.height) < MINI) return mini; // it is no bigger than that: nothing to come back for
  kept.set(mini, { blob, how, max, mini, full: null, bytes: 0, busy: false, textures: new Set(), source: null, d: Infinity, body: false, closed: false });
  return mini;
}

export const streamed = (source) => !!source.nkPicture;

const _s = new THREE.Sphere();
function distance(o, eye) {
  if (o.isSkinnedMesh) return Math.hypot(o.matrixWorld.elements[12] - eye.x, o.matrixWorld.elements[14] - eye.z);
  const g = o.geometry;
  if (o.isInstancedMesh && !o.boundingSphere && g.attributes.position?.array) o.computeBoundingSphere();
  const s = (o.isInstancedMesh && o.boundingSphere) || g.boundingSphere;
  if (!s) { if (g.attributes.position?.array) g.computeBoundingSphere(); return 0; }
  _s.copy(s).applyMatrix4(o.matrixWorld);
  return Math.max(0, _s.center.distanceTo(eye) - _s.radius);
}

/** The distance of every picture, p.d: some 20 ms on a phone, so over several frames, and all of them new at the end. */
async function look(scene, eye) {
  const of = new Map(); // material -> its textures
  const near = new Map();
  await inSlices(each(scene, true, (o, shown) => {
    shown &&= o.visible;
    if (o.material && o.geometry) {
      let d = -1;
      for (const m of Array.isArray(o.material) ? o.material : [o.material]) {
        let list = of.get(m);
        if (!list) {
          of.set(m, (list = []));
          for (const k in m) { const x = m[k]; if (x?.isTexture && x.source && (x.source.nkPicture || kept.has(x.source.data))) list.push(x); } // (in: a variant of a material inherits them, core/lod.js)
        }
        for (const t of list) {
          const p = t.source.nkPicture || kept.get(t.source.data);
          if (!p.source) { p.source = t.source; t.source.nkPicture = p; known.add(p); }
          p.textures.add(t);
          if (!shown) continue;
          if (d < 0) d = distance(o, eye);
          if (o.isSkinnedMesh) p.body = true;
          if (d < (near.get(p) ?? Infinity)) near.set(p, d);
        }
      }
    }
    return shown;
  }));
  for (const p of known) p.d = near.get(p) ?? Infinity;
}

/** Everybody who draws with it takes the new picture at the next frame; the card's copy of the old one is freed. */
function change(p, bitmap) {
  for (const t of p.textures) t.dispose();
  p.source.data = bitmap;
  for (const t of p.textures) t.needsUpdate = true;
}

async function up(p) {
  p.busy = true;
  stats.up++;
  try {
    const full = await scaled(p.blob, p.how, p.max);
    p.full = full;
    p.closed = false;
    p.bytes = full.width * full.height * 5.33;
    change(p, full);
  } catch { p.failed = true; } finally { p.busy = false; }
}
function down(p) {
  stats.down++;
  change(p, p.mini);
  if (!p.closed) p.full.close();
  p.full = null;
  p.bytes = 0;
}

export function startPictures(ctx) {
  const { scene, camera, renderer } = ctx;
  ctx.pictures = stats;
  const eye = new THREE.Vector3();
  let looking = false;
  setInterval(async () => {
    if (document.hidden || looking) return;
    looking = true;
    try { await look(scene, camera.getWorldPosition(eye)); } finally { looking = false; }
    let bytes = 0, busy = 0;
    for (const p of known) {
      if (p.busy) { busy++; continue; }
      if (!p.full) continue;
      if (p.d > (p.body ? BODY_LEFT : LEFT)) { if ((p.away = (p.away || 0) + 1) > 4) down(p); } else p.away = 0;
      if (!p.full) continue;
      bytes += p.bytes;
      // the card has it: the decoded copy can go
      if (!p.closed && renderer?.properties?.get && [...p.textures].every((t) => { const q = renderer.properties.get(t); return q?.__webglTexture && q.__version === t.version; })) { p.full.close(); p.closed = true; }
    }
    const want = [...known].filter((p) => !p.full && !p.busy && !p.failed && p.d < (p.body ? BODY_NEAR : NEAR)).sort((a, b) => a.d - b.d);
    for (const p of want) {
      if (busy >= CHANGES) break;
      if (bytes > BUDGET) {
        // the farthest makes room, if it is farther than this one by a good bit
        const far = [...known].filter((q) => q.full && !q.busy).sort((a, b) => b.d - a.d)[0];
        if (!far || far.d < p.d + 8) break;
        bytes -= far.bytes;
        down(far);
      }
      busy++;
      up(p);
    }
    stats.bytes = bytes;
    stats.full = [...known].filter((p) => p.full).length;
    stats.known = known.size;
  }, 500);
}
