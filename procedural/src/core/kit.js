// The asset kit's models (parkgen/backends/kitexport.py): a land's lamps, windows, roofs, houses, trees by the thousand.
// One land = one geometry with every model in three levels of detail, one table of places, and one batched mesh per
// material, so a whole street is some forty draw calls. This class is three's BatchedMesh cut down to what the renderer
// reads: all batches of a land share geometry, place table and draw list, and one pass over the places fills them all.
//
// Which level a PIXEL shows is decided in the shader on core/lod.js's screen pattern: every vertex knows its distances
// (aKit), so levels dissolve into each other and nothing swaps. Beyond the land's far boundary its far mesh takes over.
// Small motions (spin, sway, bob, blink) run in the vertex shader too, each place in its own rhythm.
import * as THREE from 'three';
import { lod, lodVariant, lodZone, setLod, NB } from './lod.js';
import { isTouch } from './touch.js';
import { isLeaf, leafMaterial, leafPicture, leafShadow, leafTime } from './leaves.js';

const QUALITY = { high: 1.3, medium: 1, low: 0.66 };
const KEEP = isTouch() ? 3 : 99;                       // lands whose models a phone holds at a time, nearest first
const NEAR = 60;                                       // metres from its border at which a land's models are fetched
// a phone's budget: whatever a seed puts into one view, near things give way to their simpler forms sooner until the frame is light enough again.
// triangles a frame above which it saves and below which it lets go, the least share of the distances, change a second
const THRIFT = { above: 430e3, below: 370e3, least: 0.45, rate: 0.2 };
const LAYER = 7;            // only the visitor's camera sees it: the bakes from above use the shadow mesh instead
const uKit = { value: new THREE.Vector4(1, 0, 0, 0) };   // x scale of the distances, y seconds

class Batch extends THREE.Mesh {
  constructor(geometry, material, places, ids, most) {
    super(geometry, material);
    this.isBatchedMesh = true;
    this._matricesTexture = places;
    this._indirectTexture = ids;
    this._colorsTexture = null;
    this._multiDrawInstances = null;
    this._multiDrawStarts = new Int32Array(most);
    this._multiDrawCounts = new Int32Array(most);
    this._multiDrawCount = 0;
    this.frustumCulled = false;
    this.matrixAutoUpdate = false;
  }

  raycast() {}
}

const PARS = /* glsl */`
attribute vec4 aKit;        // from, to (metres), flags + 4 * motion / 256, motion % 256
uniform vec4 uKit; uniform highp sampler2D uKitMo; uniform int uKitAt;
varying vec3 vKitV; varying float vKitI; varying vec3 vKitR;
vec3 kitTurn( vec3 v, vec3 a, float t ) { return v * cos( t ) + cross( a, v ) * sin( t ) + a * dot( a, v ) * ( 1.0 - cos( t ) ); }
`;
const MOVE = /* glsl */`
int kitN = int( aKit.w + 0.5 ) + 256 * ( int( aKit.z + 0.5 ) / 4 );
vec4 kitA = vec4( 0.0 ), kitB = vec4( 0.0 ); float kitT = 0.0, kitK = 0.0;
if ( kitN > 0 ) {
  int at = ( kitN - 1 ) * 3, w = textureSize( uKitMo, 0 ).x;
  kitA = texelFetch( uKitMo, ivec2( at % w, at / w ), 0 );                         // pivot, kind
  kitB = texelFetch( uKitMo, ivec2( ( at + 1 ) % w, ( at + 1 ) / w ), 0 );         // axis, first number
  vec2 c = texelFetch( uKitMo, ivec2( ( at + 2 ) % w, ( at + 2 ) / w ), 0 ).xy;    // second number, phase
  float ph = c.y + fract( dot( batchingMatrix[ 3 ].xz, vec2( 0.137, 0.291 ) ) );
  if ( kitA.w < 1.5 ) kitT = mod( kitB.w * uKit.y, 6.2831853 );
  else if ( kitA.w < 2.5 ) kitT = kitB.w * sin( 6.2831853 * ( uKit.y / c.x + ph ) );
  else if ( kitA.w < 3.5 ) kitK = 0.5 * kitB.w * sin( 6.2831853 * ( uKit.y / c.x + ph ) );
  else kitK = mod( uKit.y + ph * ( kitB.w + c.x ), kitB.w + c.x ) < kitB.w ? 1.0 : 0.001;
}`;
const FADE = /* glsl */`
  float kitL = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
  float kitD = length( vKitV );
  float kitW = mod( vKitR.z + 0.5, 4.0 );
  if ( vKitR.x > 0.5 ) { float D = vKitR.x * uKit.x; if ( kitL >= clamp( ( ( mod( kitW, 2.0 ) >= 1.0 ? kitD : vKitI ) + 0.6 - D ) / ( D * 0.16 ) + 1.0, 0.0, 1.0 ) ) discard; }
  if ( vKitR.y < 254.5 ) { float D = vKitR.y * uKit.x; if ( kitL < clamp( ( ( kitW >= 2.0 ? kitD : vKitI ) - D ) / ( D * 0.16 ) + 1.0, 0.0, 1.0 ) ) discard; }
`;

/** What is only seen from far off (kitexport.py PLAIN): all its colours in one material, read from a table by the number a vertex carries. */
function plainMaterial(defs) {
  const t = table(Float32Array, defs.length, 2, THREE.RGBAFormat, THREE.FloatType), c = new THREE.Color();
  defs.forEach((m, i) => {
    c.set(m.color);
    t.image.data.set([c.r, c.g, c.b, m.rough], i * 8);
    if (m.emit) c.set(m.emit).multiplyScalar(glowOf(m)); else c.setRGB(0, 0, 0);
    t.image.data.set([c.r, c.g, c.b, m.metal], i * 8 + 4);
  });
  const mat = new THREE.MeshStandardMaterial({ name: 'kit_plain', roughness: 0.8 });
  mat.userData.plainTable = t;
  mat.onBeforeCompile = (s) => {
    s.uniforms.uPlain = { value: t };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aNkm;\nuniform highp sampler2D uPlain;\nvarying vec4 vPlainC;\nvarying vec4 vPlainE;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{ int n = int( aNkm.y * 127.0 + 0.5 ) * 2, w = textureSize( uPlain, 0 ).x;
  vPlainC = texelFetch( uPlain, ivec2( n % w, n / w ), 0 ); vPlainE = texelFetch( uPlain, ivec2( ( n + 1 ) % w, ( n + 1 ) / w ), 0 ); }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vPlainC;\nvarying vec4 vPlainE;')
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = vPlainC.rgb;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vPlainC.a;')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vPlainE.a;')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance = vPlainE.rgb;');
  };
  mat.customProgramCacheKey = () => 'kit_plain';
  return mat;
}
const glowOf = (m) => (/window/.test(m.name) ? Math.min(1.1, m.strength) : Math.min(3, m.strength));

/** base drawn as a kit batch: a view of it, like lodVariant's, that owns its shader edit and where its part of the draw list begins */
function kitVariant(base, motions) {
  void base.onBeforeCompile;
  const symbol = (o, d) => { for (; o; o = Object.getPrototypeOf(o)) { const s = Object.getOwnPropertySymbols(o).find((x) => x.description === d); if (s) return s; } return null; };
  const wrap = symbol(base, 'nkCompile'), user = symbol(base, 'nkUserCompile');
  const inner = wrap ? (user ? base[user] : null) : base.onBeforeCompile;
  const v = Object.create(base), at = { value: 0 };
  v.isKitVariant = true;
  Object.defineProperty(v, 'id', { value: new THREE.Material().id });
  v.uuid = THREE.MathUtils.generateUUID();
  v._listeners = undefined;
  if (wrap) v[wrap] = null;
  v.onBeforeCompile = function kitCompile(shader, renderer) {
    if (typeof inner === 'function') inner.call(this, shader, renderer);
    if (renderer && renderer.capabilities.maxTextures <= 16) {
      shader.fragmentShader = '#define NK_NO_WATER_GLOW\n' + shader.fragmentShader;
    }
    Object.assign(shader.uniforms, { uKit, uKitMo: { value: motions }, uKitAt: at });
    shader.vertexShader = shader.vertexShader
      .replaceAll('USE_INSTANCING', 'USE_BATCHING').replaceAll('instanceMatrix', 'batchingMatrix')
      .replace('#include <common>', `#include <common>\n${PARS}`)
      .replace('#include <batching_vertex>', `mat4 batchingMatrix = getBatchingMatrix( getIndirectIndex( gl_DrawID + uKitAt ) );\n${MOVE}`)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nif ( kitT != 0.0 ) objectNormal = kitTurn( objectNormal, kitB.xyz, kitT );')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
if ( kitT != 0.0 ) transformed = kitA.xyz + kitTurn( transformed - kitA.xyz, kitB.xyz, kitT );
else if ( kitA.w > 3.5 ) transformed = kitA.xyz + ( transformed - kitA.xyz ) * kitK;
else if ( kitA.w > 2.5 ) transformed.y += kitK;`)
      .replace('#include <project_vertex>', `#include <project_vertex>
vKitV = mvPosition.xyz;
vKitI = length( ( modelViewMatrix * vec4( batchingMatrix[ 3 ].xyz, 1.0 ) ).xyz );
vKitR = aKit.xyz;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec4 uKit; varying vec3 vKitV; varying float vKitI; varying vec3 vKitR;')
      .replace('void main() {', `void main() {${FADE}`);
  };
  v.customProgramCacheKey = () => `${base.customProgramCacheKey()}|kit`;
  v.userData = { ...base.userData, nkWet: undefined };
  return { material: v, at };
}

function table(Type, n, per, format, type) {           // n rows of `per` texels of 4 (or 1) numbers
  const texels = Math.max(4, n * per), side = Math.max(4, Math.ceil(Math.sqrt(texels) / 4) * 4), c = format === THREE.RedIntegerFormat ? 1 : 4;
  const t = new THREE.DataTexture(new Type(side * side * c), side, side, format, type);
  t.needsUpdate = true;
  return t;
}

function materialOf(ctx, zone, m, root, leaves) {
  if (isLeaf(m.name)) return { mat: leafMaterial(m.name, m.color, leaves), role: 0, leaf: true };
  let mat = new THREE.MeshStandardMaterial({ name: m.name, color: m.color, roughness: m.rough, metalness: m.metal });
  if (m.emit) { mat.emissive.set(m.emit); mat.emissiveIntensity = glowOf(m); }
  const old = mat, probe = new THREE.Mesh(root, mat);
  ctx.surfaces?.apply?.(probe, zone);                 // the same paint, stone and metal as the land round it
  mat = probe.material;
  let role = 0;
  try { role = (mat !== old && ctx.materials?.resolve?.(m.name, zone, old)?.role) || 0; } catch { /* library switched off */ }
  ctx.motion?.sway?.room(mat, m.name, zone);
  return { mat, role };
}

const stand = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)), new THREE.MeshStandardMaterial({ name: 'kit_shadow' }));


let sharedCache = null;
function loadSharedKit() {
  return (sharedCache ??= Promise.all([
    fetch('assets/kit/shared.json', { cache: 'no-cache' }).then((r) => r.json()),
    fetch('assets/kit/shared.bin', { cache: 'no-cache' }).then((r) => r.arrayBuffer()),
  ]).then(([meta, buf]) => ({ meta, buf })));
}
let treeWorker = null, treeSeq = 0;
const treePending = new Map(), treeCache = new Map();
function buildTrees(specs) {
  if (!specs.length) return Promise.resolve([]);
  const keys = specs.map((s) => `${s.species}|${s.seed}|${s.height}|${s.radius}|${s.lod}|${s.n}|${s.f}|${s.w}|${s.barkMat}|${s.leafMats.join(',')}|${s.lightMat}|${s.lights}`);
  const missing = [], missingKeys = [];
  for (let i = 0; i < specs.length; i++) {
    if (!treeCache.has(keys[i]) && !missingKeys.includes(keys[i])) {
      missing.push(specs[i]);
      missingKeys.push(keys[i]);
    }
  }
  const done = () => keys.map((k) => treeCache.get(k));
  if (!missing.length) return Promise.resolve(done());
  if (!treeWorker) {
    treeWorker = new Worker(new URL('./treeGen.worker.js', import.meta.url), { type: 'module' });
    treeWorker.onmessage = (e) => {
      const p = treePending.get(e.data.id);
      if (!p) return;
      treePending.delete(e.data.id);
      if (e.data.error) p.reject(new Error(e.data.error));
      else p.resolve(e.data.out);
    };
  }
  const id = ++treeSeq;
  return new Promise((resolve, reject) => {
    treePending.set(id, { resolve, reject });
    treeWorker.postMessage({ id, specs: missing });
  }).then((out) => {
    for (let i = 0; i < missingKeys.length; i++) treeCache.set(missingKeys[i], out[i]);
    return done();
  });
}
async function assembleShared(J) {
  const treeSpecs = [], treeIdx = [];
  for (let i = 0; i < J.geo.length; i++) {
    if (J.geo[i].tree) { treeSpecs.push(J.geo[i].tree); treeIdx.push(i); }
  }
  const [{ meta, buf }, built] = await Promise.all([loadSharedKit(), buildTrees(treeSpecs)]);
  const treeMap = new Map();
  for (let i = 0; i < treeIdx.length; i++) treeMap.set(treeIdx[i], built[i]);
  let totalV = 0, totalI = 0;
  for (let i = 0; i < J.geo.length; i++) {
    const g = J.geo[i];
    if (g.tree) { const t = treeMap.get(i); totalV += t.pos.length / 4; totalI += t.idx.length; }
    else { totalV += g.s[1]; totalI += g.s[3]; }
  }
  const pos = new Int16Array(totalV * 4), nrm = new Int8Array(totalV * 4), nkm = new Int8Array(totalV * 4);
  const kit = new Uint8Array(totalV * 4), idx = new Uint32Array(totalI);
  const sPos = new Int16Array(buf, meta.at.pos, meta.verts * 4);
  const sNrm = new Int8Array(buf, meta.at.nrm, meta.verts * 4);
  const sNkm = new Int8Array(buf, meta.at.nkm, meta.verts * 4);
  const sKit = new Uint8Array(buf, meta.at.kit, meta.verts * 4);
  const sIdx = new Uint32Array(buf, meta.at.idx, meta.index);
  let vOff = 0, iOff = 0;
  for (let i = 0; i < J.geo.length; i++) {
    const g = J.geo[i];
    if (g.tree) {
      const t = treeMap.get(i), nv = t.pos.length / 4, ni = t.idx.length;
      pos.set(t.pos, vOff * 4); nrm.set(t.nrm, vOff * 4); nkm.set(t.nkm, vOff * 4); kit.set(t.kit, vOff * 4);
      for (let j = 0; j < ni; j++) idx[iOff + j] = t.idx[j] + vOff;
      g.k = t.k;
      g.p = t.parts.map(([m, pv, pnv, pi, pni]) => [m, vOff + pv, pnv, iOff + pi, pni]);
      vOff += nv; iOff += ni;
    } else {
      const [sv, nv, si, ni] = g.s;
      pos.set(sPos.subarray(sv * 4, (sv + nv) * 4), vOff * 4);
      nrm.set(sNrm.subarray(sv * 4, (sv + nv) * 4), vOff * 4);
      nkm.set(sNkm.subarray(sv * 4, (sv + nv) * 4), vOff * 4);
      kit.set(sKit.subarray(sv * 4, (sv + nv) * 4), vOff * 4);
      for (let j = 0; j < ni; j++) idx[iOff + j] = sIdx[si + j] + vOff;
      g.p = g.p.map(([m, pv, pnv, pi, pni]) => [m, vOff + pv, pnv, iOff + pi, pni]);
      vOff += nv; iOff += ni;
    }
  }
  return { pos, nrm, nkm, kit, idx, verts: totalV, index: totalI };
}

async function loadSet(ctx, set) {
  const { zone, file } = set;
  const J = await fetch(`assets/kit/${file}.json`, { cache: 'no-cache' }).then((r) => r.json());
  let posA, nrmA, nkm, kitA, idxA;
  if (J.shared) {
    const a = await assembleShared(J);
    posA = a.pos; nrmA = a.nrm; nkm = a.nkm; kitA = a.kit; idxA = a.idx;
  } else {
    const B = await fetch(`assets/kit/${file}.bin`, { cache: 'no-cache' }).then((r) => r.arrayBuffer());
    const n = J.verts;
    posA = new Int16Array(B, J.at.pos, n * 4);
    nrmA = new Int8Array(B, J.at.nrm, n * 4);
    nkm = new Int8Array(B, J.at.nkm, n * 4);
    kitA = new Uint8Array(B, J.at.kit, n * 4);
    idxA = new Uint32Array(B, J.at.idx, J.index);
  }
  const places = J.inst.length;
  const geo = new THREE.BufferGeometry(), free = isTouch() ? function drop() { this.array = null; } : () => {};
  const none = new THREE.BufferGeometry();
  const leaves = J.materials.some((m) => isLeaf(m.name)) ? await leafPicture('assets/kit/leaves.png') : null;
  const looks = J.materials.map((m) => (m.name === 'kit_plain' ? { mat: plainMaterial(J.materials), role: 0 } : materialOf(ctx, zone, m, none, leaves)));
  for (const g of J.geo) for (const [m, v, c] of g.p) if (looks[m].role) roleOf(nkm, v, c, looks[m].role);
  geo.setAttribute('position', new THREE.BufferAttribute(posA, 4, true).onUpload(free));
  geo.setAttribute('normal', new THREE.BufferAttribute(nrmA, 4, true).onUpload(free));
  geo.setAttribute('aNkm', new THREE.BufferAttribute(nkm, 4, true).onUpload(free));
  geo.setAttribute('aKit', new THREE.BufferAttribute(kitA, 4, false).onUpload(free));
  geo.setIndex(new THREE.BufferAttribute(idxA, 1).onUpload(free));
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4);
  geo.boundingBox = new THREE.Box3(new THREE.Vector3(-1e4, -1e4, -1e4), new THREE.Vector3(1e4, 1e4, 1e4));

  const mats = table(Float32Array, places, 4, THREE.RGBAFormat, THREE.FloatType), M = mats.image.data;
  const moves = table(Float32Array, J.motions.length, 3, THREE.RGBAFormat, THREE.FloatType);
  J.motions.forEach(([kind, px, py, pz, ax, ay, az, a, b, phase], i) => moves.image.data.set([px, py, pz, kind, ax, ay, az, a, b, phase, 0, 0], i * 12));
  const S = new Float32Array(places * 7), G = new Uint16Array(places), sky = new Uint8Array(places);   // centre, radius, reach of the origin, from, to
  const front = new Float32Array(places * 3);         // where a thing set into a wall looks, and that times its place (0, 0: seen from all sides)
  const all = new THREE.Box3(), ball = new THREE.Vector3();
  const most = new Uint32Array(J.materials.length);
  J.inst.forEach(([g, x, y, z, yaw, s, up], i) => {
    const q = J.geo[g], k = q.k * s, c = Math.cos(yaw), e = Math.sin(yaw);
    M.set([c * k, 0, -e * k, 0, 0, k, 0, 0, e * k, 0, c * k, 0, x, y, z, 1], i * 16);
    S.set([x + (q.c[0] * c + q.c[2] * e) * s, y + q.c[1] * s, z + (q.c[2] * c - q.c[0] * e) * s, q.r * s * 1.05, Math.hypot(...q.c) * s, q.n, q.f > 254 ? 1e9 : q.f], i * 7);
    G[i] = g; sky[i] = up;
    if (q.b) front.set([e, c, e * x + c * z - 0.5], i * 3);
    all.expandByPoint(ball.fromArray(S, i * 7));
    for (const [m] of q.p) most[m]++;
  });
  const total = most.reduce((a, b) => a + b, 0);
  const ids = table(Uint32Array, total, 1, THREE.RedIntegerFormat, THREE.UnsignedIntType);
  ids.internalFormat = 'R32UI';

  const root = new THREE.Group();
  root.name = `zone_kit_${file}`;
  let at = 0;
  const batches = J.materials.map((m, i) => {
    const low = kitVariant(set.always ? looks[i].mat : lodVariant(looks[i].mat, 4, zone), moves);   // what stands above the park has no far land to give way to
    const b = new Batch(geo, low.material, mats, ids, most[i]);
    b.name = `prop_kit_${zone}_${m.name}`;
    b.layers.set(LAYER);
    b.userData.nkCast = false;
    b.first = low.at.value = at;
    at += most[i];
    root.add(b);
    return b;
  });

  // the moon's shadow map and the pictures from above are drawn once: they get every thing's simplest level
  const seen = new Map();
  J.inst.forEach(([g], i) => { const q = J.geo[g]; if (q.f > 89) seen.set(i, q); });
  const parts = [...seen].flatMap(([i, q]) => q.p.map((p) => [i, p[3], p[4], p[0]]));
  const casts = (name, some, material) => {
    const list = table(Uint32Array, some.length, 1, THREE.RedIntegerFormat, THREE.UnsignedIntType);
    list.internalFormat = 'R32UI';
    const b = new Batch(geo, material, mats, list, Math.max(1, some.length));
    some.forEach(([i, start, count], k) => { list.image.data[k] = i; b._multiDrawStarts[k] = start * 4; b._multiDrawCounts[k] = count; });
    b._multiDrawCount = some.length;
    b.name = name;
    root.add(b);
    return b;
  };
  const shadows = [casts(`prop_kit_shadow_${file}`, parts.filter((p) => !looks[p[3]].leaf), new THREE.MeshStandardMaterial({ name: 'kit_shadow' }))];
  if (leaves) {                                       // leaves throw their own shadow, with the sky between them
    const b = casts(`prop_kit_leafshadow_${file}`, parts.filter((p) => looks[p[3]].leaf), leafMaterial('kit_shadow_leaf', '#24402c', leaves));
    b.customDepthMaterial = leafShadow();
    shadows.push(b);
  }
  const chunk = ctx.world.vis.register({ meshes: shadows, box: all, limit: -1 });
  if (set.stand) ctx.scene.remove(set.stand);
  ctx.scene.add(root);

  const glow = ctx.light?.glow;
  if (glow && !set.lit) {
    set.lit = true;
    const b = glow.land(zone);
    J.glows.forEach(([x, y, z, cls, r, m], i) => {
      const def = J.materials[m], seed = (i * 0.618) % 1;
      if (cls === 'lamp') glow.add(b, { pos: [x, y, z], color: def.emit || '#ffd27a', size: Math.min(1, 0.5 + r * 1.2), intensity: 0.4, pattern: 'twinkle', seed });
      else if (cls === 'bulb') glow.add(b, { pos: [x, y, z], color: def.emit || '#ffd27a', size: Math.min(1, Math.max(0.3, r * 5)), intensity: 0.7, pattern: 'twinkle', seed });
      else glow.add(b, { pos: [x, y, z], color: def.emit || '#ffffff', size: 0.85, intensity: 0.15, pattern: 'steady' });
    });
  }
  return { zone, J, S, G, sky, front, ids, batches, root, places, count: 0, drop() {
    ctx.scene.remove(root);
    const at = ctx.world.vis.chunks.indexOf(chunk);
    if (at >= 0) ctx.world.vis.chunks.splice(at, 1);
    for (const x of [geo, mats, ids, moves, ...shadows.flatMap((b) => [b._indirectTexture, b.material, b.customDepthMaterial]), ...batches.map((b) => b.material)]) x?.dispose();
    // the moon's map keeps this land's shadows: an empty mesh in its place, or core/lighting.js would draw the map anew
    if (!set.stand) { set.stand = new THREE.Group(); set.stand.name = root.name; for (const b of shadows) { const m = stand.clone(); m.frustumCulled = true; m.position.y = -500; m.scale.setScalar(0); m.name = b.name; set.stand.add(m); } }
    ctx.scene.add(set.stand);
  } };
}

function roleOf(nkm, v, c, role) {
  const w = Math.round((1 - role / 4) * 127);
  for (let i = v; i < v + c; i++) nkm[i * 4 + 3] = w;
}

/** sets: [land, '' or '_sky', its rectangle x0, x1, z0, z1] */
export async function createKit(ctx, sets) {
  const list = sets.map(([zone, end, rect]) => ({ zone, file: zone + end, always: !!end, rect, data: null, busy: false })), lands = [], frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), eye = new THREE.Vector3();
  ctx.camera.layers.enable(LAYER);
  if (sets.length > 12) {                             // a round park of many lands: every border is near, so a land gives way to its far version sooner
    Object.assign(lod.presets.low, { d2: 50, w2: 9 });
    Object.assign(lod.presets.medium, { d2: 74, w2: 12 });
    Object.assign(NB, { grace: 2, slope: 5, shell0: 3, shell1: 6 });
    setLod();
  }
  const away = (s, p) => Math.hypot(Math.max(s.rect[0] - p.x, 0, p.x - s.rect[1]), Math.max(s.rect[2] - p.z, 0, p.z - s.rect[3]));
  async function load(s) {
    s.busy = true;
    try { s.data = await loadSet(ctx, s); lands.push(s.data); } catch (e) { s.failed = true; console.error(`[kit] ${s.file} not loaded`, e); }
    s.busy = false;
  }
  function drop(s) { lands.splice(lands.indexOf(s.data), 1); s.data.drop(); s.data = null; }
  /** one land at a time: what is seen from everywhere, then the nearest; a phone lets go of the farthest in exchange */
  function tend() {
    if (list.some((s) => s.busy)) return false;
    ctx.camera.getWorldPosition(eye);
    const up = Math.max(0, eye.y - ctx.world.ground(eye.x, eye.z) - 9) * 7;       // from up high you see over the roofs
    for (const s of list) s.away = s.always ? -1 : away(s, eye);
    const want = list.filter((s) => s.always || KEEP > 10 || s.away - up < NEAR).sort((a, b) => a.away - b.away);
    const few = want.filter((s) => !s.always).slice(0, KEEP), next = want.find((s) => !s.data && !s.failed && (s.always || few.includes(s)));
    if (!next) return true;
    if (!next.always && list.filter((s) => s.data && !s.always).length >= KEEP) drop(list.filter((s) => s.data && !few.includes(s)).filter((s) => !s.always).sort((a, b) => b.away - a.away)[0]);
    load(next);
    return false;
  }
  for (const s of list) s.away = away(s, ctx.player.position);
  const order = [...list].sort((a, b) => a.away - b.away || b.always - a.always);
  if (order.length) await Promise.all(order.filter((s) => s.zone === order[0].zone).map(load));   // where you stand is there when the gate opens
  let timer = 0;
  // whole houses are models, so a land without them would be windows in the air: until they are here (and again when a phone lets go of them)
  // its far version stands in, and then the land opens up from where one stands
  const open = ctx.world.vis.open = new Map(list.filter((s) => !s.always).map((s) => [s.zone, s.data ? 1 : 0]));
  const unfold = (dt) => { for (const s of list) if (!s.always && !s.failed) open.set(s.zone, s.data ? Math.min(1, open.get(s.zone) + dt / 0.8) : 0); };

  let thrift = 1, set_ = 1, drawn = 0;
  const info = ctx.renderer.info, reset = info.reset;
  info.reset = function () { drawn = info.render.triangles; reset.call(info); };      // the game counts every frame from 0
  const { d1, d2 } = lod.presets.low;
  function save(dt) {
    const n = drawn;
    if (lod.preset !== 'low') thrift = 1;
    else if (n > THRIFT.above) thrift = Math.max(THRIFT.least, thrift - THRIFT.rate * Math.min(dt, 0.1));
    else if (n && n < THRIFT.below) thrift = Math.min(1, thrift + 0.5 * THRIFT.rate * Math.min(dt, 0.1));
    if (Math.abs(thrift - set_) < 0.02 && (thrift === set_ || (thrift > THRIFT.least && thrift < 1))) return;
    set_ = thrift;
    lod.presets.low.d1 = d1 * (0.3 + 0.7 * thrift);
    lod.presets.low.d2 = d2 * (0.5 + 0.5 * thrift);
    setLod();
  }

  /** one pass over a land's places: what is near enough for its level and in the picture, sorted into the batches */
  function choose(L, planes) {
    const { S, G, J, sky, front, batches, ids } = L, data = ids.image.data, k = uKit.value.x;
    const far = ctx.world.vis.farZones.has(L.zone) && lod.far, end = far ? lodZone(L.zone).d2 + 2 : ctx.world.vis.zoneVisible(L.zone) ? 1e9 : 0;
    for (const b of batches) b._multiDrawCount = 0;
    let sum = 0, count = 0;
    for (let i = 0, o = 0; i < L.places; i++, o += 7) {
      const x = S[o], y = S[o + 1], z = S[o + 2], r = S[o + 3], d = Math.hypot(x - eye.x, y - eye.y, z - eye.z);
      if ((!sky[i] && d - r > end) || d - r - S[o + 4] > S[o + 6] * k || d + r + S[o + 4] + 1 < S[o + 5] * k * 0.84) continue;
      if (front[i * 3] * eye.x + front[i * 3 + 1] * eye.z < front[i * 3 + 2]) continue;      // its house turns its back
      let out = false;
      for (let p = 0; p < 6; p++) if (planes[p].normal.x * x + planes[p].normal.y * y + planes[p].normal.z * z + planes[p].constant < -r) { out = true; break; }
      if (out) continue;
      count++;
      for (const [m, , , start, n] of J.geo[G[i]].p) {
        const b = batches[m], c = b._multiDrawCount++;
        b._multiDrawStarts[c] = start * 4;
        b._multiDrawCounts[c] = n;
        if (data[b.first + c] !== i) { data[b.first + c] = i; sum++; }
      }
    }
    for (const b of batches) b.visible = b._multiDrawCount > 0;
    if (sum) ids.needsUpdate = true;
    L.count = count;
  }

  // a sheet of water behind houses is a draw call for nothing: the water culls by distance only
  let seen = null;
  const waters = () => {
    const S = ctx.water?.sheets;
    if (!S || !ctx.world.vis.occ) return;
    if (seen?.length !== S.length) {
      seen = [...S];
      for (const s of seen) {
        let on = s.mesh.visible;
        s.mesh.geometry.computeBoundingBox();
        s.area = s.mesh.geometry.boundingBox.clone();
        s.area.min.y -= 0.1; s.area.max.y += 0.3;
        Object.defineProperty(s.mesh, 'visible', { get: () => on && !s.behind, set: (v) => { on = v; }, configurable: true });
      }
    }
    for (const s of seen) s.behind = (lod.preset === 'low' && s.area.distanceToPoint(eye) > 45 + s.radius * 4) || ctx.world.vis.occ.occluded(s.area, eye);
  };

  const kit = {
    lands, list, uniforms: uKit, ready: !list.length, get thrift() { return thrift; },
    update(dt, t) {
      unfold(dt);
      if ((timer -= dt) <= 0) { timer = 0.5; kit.ready = tend() || kit.ready; waters(); }
      save(dt);
      uKit.value.x = (QUALITY[lod.preset] || 1) * lod.scale * thrift;
      uKit.value.y = leafTime.value = Number.isFinite(t) ? t : performance.now() / 1000;
      const cam = ctx.camera;
      cam.updateMatrixWorld();
      cam.getWorldPosition(eye);
      frustum.setFromProjectionMatrix(pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
      for (const L of lands) choose(L, frustum.planes);
    },
    /** debugging: places and triangles of each land in this frame */
    count: () => Object.fromEntries(list.filter((s) => s.data).map((s) => [s.file, s.data]).map(([name, L]) => [name, { places: L.count, batches: L.batches.filter((b) => b.visible).length,
      ranges: L.batches.reduce((a, b) => a + b._multiDrawCount, 0), tris: L.batches.reduce((a, b) => { let n = 0; for (let i = 0; i < b._multiDrawCount; i++) n += b._multiDrawCounts[i]; return a + n / 3; }, 0) }])),
  };
  return kit;
}
