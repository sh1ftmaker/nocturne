// Everything that already glows picks up the new light without its land changing anything.
// The lands' GLBs are searched by material name (docs/light/AUTHORING.md has the convention):
//   *bulb* / lamp / lantern / tungsten / candle   each small island gets a halo sprite (light/glow.js)
//   *neon*                                        hot core, halos along the tube, coloured light on the walls
//   *window*                                      each island becomes a lit window: panes, on/off, a room behind
//   any other emission of strength >= 1.5         small islands get a halo
// LanternTown houses: their lit windows are brightened and their dark panes mostly lit, per land.
import * as THREE from 'three';
import { chainCompile } from '../core/lighting.js';

export const LAMP_HALO = '#ffd27a';
// lit windows are amber and stay under the white point, so their glazing bars read (the hub's burnt out to white)
export const WINDOW_AMBER = '#ffb347';
const WINDOW_PEAK = 1.0;

export const classOf = (name) => {
  const n = String(name || '').replace(/[._]\d{3}$/, '').toLowerCase();
  if (/window_dark|glass/.test(n)) return null;
  if (/window|lit_pane/.test(n)) return 'window';
  if (/neon/.test(n)) return 'neon';
  if (/lamp|lantern/.test(n)) return 'lamp';
  if (/bulb|tungsten|candle/.test(n)) return 'bulb';
  if (/waterfall|water|fall|foam|beam|blossom|wisteria|leaf|sail|bougain|portal|mirror|puddle/.test(n)) return null;
  return 'glow';
};

// core/lod.js draws a material through variants that inherit from it: edits belong on the base
export const baseOf = (m) => {
  while (m && m.userData?.nkLod && Object.getPrototypeOf(m)?.isMaterial) m = Object.getPrototypeOf(m);
  return m;
};

// ---------------------------------------------------------------- islands
// Vertices at the same place are one vertex (flat shading splits them); triangles that share one are an island.
function islands(geometry, matrix) {
  const pos = geometry.attributes.position;
  if (!pos) return [];
  const n = pos.count;
  geometry.computeBoundingBox();
  const bb = geometry.boundingBox;
  const size = Math.max(bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z, 0.001);
  const step = Math.max(0.002, size / 16000);
  const ids = new Map();
  const parent = new Int32Array(n);
  for (let i = 0; i < n; i++) {
    const key = Math.round((pos.getX(i) - bb.min.x) / step) * 268435456 + Math.round((pos.getY(i) - bb.min.y) / step) * 16384 + Math.round((pos.getZ(i) - bb.min.z) / step);
    const first = ids.get(key);
    if (first === undefined) { ids.set(key, i); parent[i] = i; } else parent[i] = first;
  }
  const find = (a) => { while (parent[a] !== a) { parent[a] = parent[parent[a]]; a = parent[a]; } return a; };
  const index = geometry.index;
  const tris = index ? index.count / 3 : n / 3;
  const at = (k) => (index ? index.getX(k) : k);
  for (let t = 0; t < tris; t++) {
    const a = find(at(t * 3)), b = find(at(t * 3 + 1)), c = find(at(t * 3 + 2));
    if (b !== a) parent[b] = a;
    if (c !== a) parent[find(c)] = a;
  }
  const out = new Map();
  const v = new THREE.Vector3();
  for (let i = 0; i < n; i++) {
    const r = find(i);
    let g = out.get(r);
    if (!g) out.set(r, g = { verts: [], box: new THREE.Box3() });
    g.verts.push(i);
    g.box.expandByPoint(v.fromBufferAttribute(pos, i).applyMatrix4(matrix));
  }
  return [...out.values()];
}

const WINDOW_VERT_PARS = /* glsl */`
attribute vec4 aWinA; attribute vec4 aWinB;
varying vec4 vWinA; varying vec4 vWinB;
`;
const WINDOW_FRAG_PARS = /* glsl */`
varying vec4 vWinA; varying vec4 vWinB;
uniform vec4 uNkWin; // lit fraction, brightness, time, parallax (0 = off)
float nkWHash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
`;
// replaces the emissive of a window with a lit room seen through leaded panes
const WINDOW_FRAG = /* glsl */`
#include <emissivemap_fragment>
if ( vWinA.z > 0.0 ) {
  vec2 nkSz = vWinA.zw, nkQ = vWinA.xy;
  vec2 nkBays = max( vec2( 1.0 ), floor( nkSz / vec2( 2.6, 3.6 ) + 0.5 ) );
  vec2 nkBp = nkQ / nkSz * nkBays;
  vec2 nkId = floor( nkBp ), nkF = fract( nkBp );
  vec2 nkCell = nkSz / nkBays;
  float nkSd = floor( vWinB.w * 255.0 + 0.5 );
  float nkH1 = nkWHash( nkId + nkSd ), nkH2 = nkWHash( nkId.yx + nkSd + vec2( 17.0, 59.0 ) );
  // most rooms are lit; a few change their mind every minute or two
  float nkSwap = floor( uNkWin.z / ( 50.0 + nkH2 * 90.0 ) + nkH2 * 7.0 );
  float nkOn = step( fract( nkH1 + nkSwap * 0.618 * step( 0.8, nkH2 ) ), uNkWin.x );
  // leaded panes
  vec2 nkPn = max( vec2( 1.0 ), floor( nkCell / vec2( 0.6, 0.8 ) + 0.5 ) );
  vec2 nkPf = fract( nkF * nkPn );
  vec2 nkPm = min( nkPf, 1.0 - nkPf ) * nkCell / nkPn;
  float nkLead = smoothstep( 0.012, 0.04, min( nkPm.x, nkPm.y ) );
  // the room: a lamp on the back wall, seen with a little parallax through the opening
  vec2 nkR = nkF;
  if ( uNkWin.w > 0.0 ) {
    vec3 nkD1 = dFdx( vViewPosition ), nkD2 = dFdy( vViewPosition );
    vec2 nkU1 = dFdx( nkQ ), nkU2 = dFdy( nkQ );
    vec3 nkGN = normalize( cross( nkD1, nkD2 ) );
    vec3 nkP2 = cross( nkD2, nkGN ), nkP1 = cross( nkGN, nkD1 );
    vec3 nkT = nkP2 * nkU1.x + nkP1 * nkU2.x, nkB = nkP2 * nkU1.y + nkP1 * nkU2.y;
    float nkInv = inversesqrt( max( max( dot( nkT, nkT ), dot( nkB, nkB ) ), 1e-12 ) );
    vec3 nkVV = normalize( vViewPosition );
    vec2 nkPar = vec2( dot( nkVV, nkT ), dot( nkVV, nkB ) ) * nkInv / max( abs( dot( nkVV, nkGN ) ), 0.3 );
    nkR = nkF - clamp( nkPar * uNkWin.w / nkCell, vec2( -0.3 ), vec2( 0.3 ) );
  }
  vec2 nkLamp = vec2( 0.3 + 0.4 * nkH2, 0.42 );
  vec2 nkLd = ( nkR - nkLamp ) * nkCell;
  float nkBlob = exp( - dot( nkLd, nkLd ) * 0.8 );
  float nkBack = smoothstep( -0.02, 0.02, nkR.x ) * smoothstep( 1.02, 0.98, nkR.x ) * smoothstep( -0.02, 0.02, nkR.y ) * smoothstep( 1.02, 0.98, nkR.y );
  float nkRoom = mix( 0.5, 0.62 + 1.1 * nkBlob, nkBack ) * ( 0.8 + 0.4 * nkF.y );
  float nkCurtain = mix( 1.0, 0.5, step( 0.55, nkH2 ) * smoothstep( 0.26, 0.2, min( nkF.x, 1.0 - nkF.x ) ) );
  vec3 nkTint = vWinB.rgb * mix( vec3( 1.0 ), vec3( 1.12, 0.84, 0.58 ), nkH2 * 0.8 );
  // never past the white point: the hottest pane stays amber and the leads stay drawn
  vec3 nkLit = nkTint * min( uNkWin.y * nkRoom * nkCurtain, ${WINDOW_PEAK.toFixed(2)} ) * ( 0.18 + 0.82 * nkLead );
  totalEmissiveRadiance = mix( nkTint * 0.035 * nkLead, nkLit, nkOn );
  diffuseColor.rgb *= 0.25;
}
// else: no window data on this face (a tiny pane, an instanced or LOD copy): the material's own emissive stands
`;

const LT_VERT_PARS = /* glsl */`
varying vec3 vNkObj; varying vec3 vNkObjN; varying float vNkSeed;
`;
const LT_FRAG_PARS = /* glsl */`
varying vec3 vNkObj; varying vec3 vNkObjN; varying float vNkSeed;
uniform vec4 uNkWin;
float nkWHash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
`;
const LT_VERT = /* glsl */`
#include <begin_vertex>
vNkObj = position; vNkObjN = normal; vNkSeed = 0.0;
#ifdef USE_INSTANCING
  vNkSeed = dot( instanceMatrix[ 3 ].xyz, vec3( 1.37, 2.11, 3.73 ) );
#endif
`;
// a dark LanternTown pane: lit by the room behind it, decided per storey and per 1.5 m of wall
const LT_DARK_FRAG = /* glsl */`
#include <emissivemap_fragment>
{
  vec3 nkON = normalize( vNkObjN );
  float nkAlong = dot( vNkObj.xz, vec2( - nkON.z, nkON.x ) );
  vec2 nkCellId = floor( vec2( nkAlong / 1.5 + 0.5 + dot( nkON.xz, vec2( 3.0, 7.0 ) ), vNkObj.y / 2.9 ) );
  float nkSd = floor( fract( vNkSeed * 0.013 ) * 255.0 + 0.5 );
  float nkH1 = nkWHash( nkCellId + nkSd ), nkH2 = nkWHash( nkCellId.yx + nkSd + vec2( 17.0, 59.0 ) );
  float nkOn = step( nkH1, uNkWin.x ) * step( abs( nkON.y ), 0.7 );
  vec2 nkPf = fract( vec2( nkAlong, vNkObj.y ) / 0.34 );
  vec2 nkPm = min( nkPf, 1.0 - nkPf );
  float nkLead = smoothstep( 0.03, 0.1, min( nkPm.x, nkPm.y ) );
  float nkGrad = 0.7 + 0.6 * fract( vNkObj.y / 2.9 );
  vec3 nkTint = uNkLtTint * mix( vec3( 1.0 ), vec3( 1.1, 0.82, 0.55 ), nkH2 );
  totalEmissiveRadiance += nkTint * uNkWin.y * 1.1 * nkGrad * ( 0.3 + 0.7 * nkLead ) * nkOn * ( 0.75 + 0.5 * nkH2 );
}
`;

export function createEmissive(ctx, glow, zoneTint) {
  const uNkWin = { value: new THREE.Vector4(0.88, 1.1, 0, 0.55) };
  const uNkLtTint = { value: new THREE.Color(WINDOW_AMBER) };
  const stats = { bulbs: 0, neonHalos: 0, neonLights: 0, windows: 0, glows: 0, ltMaterials: 0 };
  const patched = new WeakSet();

  function patchWindow(material) {
    if (patched.has(material)) return;
    patched.add(material);
    // the material's own emissive (colour, map, strength) is left as it is: faces without window data show it
    chainCompile(material, 'nk-window', (shader) => {
      shader.uniforms.uNkWin = uNkWin;
      shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${WINDOW_VERT_PARS}`)
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n\tvWinA = aWinA; vWinB = aWinB;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${WINDOW_FRAG_PARS}`)
        .replace('#include <emissivemap_fragment>', WINDOW_FRAG);
    });
  }

  const v = new THREE.Vector3(), nrm = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const U = new THREE.Vector3(), V = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  const col = new THREE.Color();
  const amber = new THREE.Color(WINDOW_AMBER);

  function bakeWindows(mesh, groups, tint, seed0) {
    const g = mesh.geometry, pos = g.attributes.position, n = pos.count;
    const A = new Float32Array(n * 4), B = new Float32Array(n * 4);
    const index = g.index;
    // a normal per island: from the first triangle that touches it
    const owner = new Int32Array(n).fill(-1);
    groups.forEach((gr, k) => { for (const i of gr.verts) owner[i] = k; });
    const normals = groups.map(() => null);
    const tris = index ? index.count / 3 : n / 3;
    for (let t = 0; t < tris; t++) {
      const i0 = index ? index.getX(t * 3) : t * 3, k = owner[i0];
      if (k < 0) continue;
      a.fromBufferAttribute(pos, i0); b.fromBufferAttribute(pos, index ? index.getX(t * 3 + 1) : t * 3 + 1); c.fromBufferAttribute(pos, index ? index.getX(t * 3 + 2) : t * 3 + 2);
      nrm.subVectors(b, a).cross(v.subVectors(c, a));
      // area-weighted, flipped to agree with the first: one sliver or a frame return cannot turn the window's plane
      if (!normals[k]) normals[k] = nrm.clone(); else normals[k].addScaledVector(nrm, normals[k].dot(nrm) < 0 ? -1 : 1);
    }
    groups.forEach((gr, k) => {
      const N = normals[k] && normals[k].lengthSq() > 1e-12 ? normals[k].normalize() : new THREE.Vector3(0, 0, 1);
      if (Math.abs(N.y) > 0.9) U.set(1, 0, 0); else U.crossVectors(UP, N).normalize();
      V.crossVectors(N, U).normalize();
      let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
      for (const i of gr.verts) {
        v.fromBufferAttribute(pos, i);
        const uu = v.dot(U), vv = v.dot(V);
        if (uu < u0) u0 = uu; if (uu > u1) u1 = uu; if (vv < v0) v0 = vv; if (vv > v1) v1 = vv;
      }
      const w = Math.max(0.05, u1 - u0), h = Math.max(0.05, v1 - v0);
      // too small or too thin for panes and a room (a slit, a porthole, a badly welded pane): plain amber glow
      const plain = w < 0.3 || h < 0.3;
      const seed = Math.floor(((seed0 + k * 0.6180339) % 1) * 255) / 255;
      for (const i of gr.verts) {
        v.fromBufferAttribute(pos, i);
        A[i * 4] = v.dot(U) - u0; A[i * 4 + 1] = v.dot(V) - v0; A[i * 4 + 2] = plain ? 0 : w; A[i * 4 + 3] = h;
        B[i * 4] = tint.r; B[i * 4 + 1] = tint.g; B[i * 4 + 2] = tint.b; B[i * 4 + 3] = seed;
      }
      stats.windows++;
    });
    g.setAttribute('aWinA', new THREE.BufferAttribute(A, 4));
    g.setAttribute('aWinB', new THREE.BufferAttribute(B, 4));
  }

  /** Search one land's scenery. */
  function scanZone(zone, root) {
    const inv = new THREE.Matrix4(), rel = new THREE.Matrix4();
    const tintCfg = zoneTint(zone);
    const neonCells = new Map(), signCells = new Map();
    let serial = 0;
    root.updateMatrixWorld(true);
    root.traverse((mesh) => {
      if (!mesh.isMesh || mesh.isInstancedMesh || mesh.isSkinnedMesh || !mesh.geometry?.attributes?.position) return;
      const material = baseOf(Array.isArray(mesh.material) ? mesh.material[0] : mesh.material);
      // the rock kit (blender/scripts/asset_rock.py, any palette): core/lighting.js lights its feet and lips
      if (material && /^rock_|(^|_)(cliff|crag)(_|$)/.test(material.name) && !/glow|cave|bloom/.test(material.name) && !material.defines?.NK_ROCK) {
        material.defines = { ...(material.defines || {}), NK_ROCK: '' };
        material.needsUpdate = true;
        stats.rock = (stats.rock || 0) + 1;
      }
      if (!material || !material.emissive) return;
      const cls = classOf(material.name);
      if (!cls) return;
      const strength = material.emissiveIntensity * Math.max(material.emissive.r, material.emissive.g, material.emissive.b);
      if (cls === 'glow' && material.emissiveIntensity < 1.5) return;
      if (cls !== 'window' && strength <= 0.01) return;
      if (mesh.geometry.attributes.position.count > 400000) return;
      // a moving part keeps its glows in its own space
      let dyn = null;
      for (let p = mesh; p && p !== root; p = p.parent) if (p.name.startsWith('DYN__')) dyn = p;
      const batch = dyn ? glow.node(dyn, zone) : glow.land(zone);
      if (dyn) rel.multiplyMatrices(inv.copy(dyn.matrixWorld).invert(), mesh.matrixWorld); else rel.copy(mesh.matrixWorld);
      const groups = islands(mesh.geometry, rel);
      if (cls === 'window') {
        if (dyn) return;
        col.copy(material.emissive);
        const m = Math.max(col.r, col.g, col.b, 1e-3);
        col.multiplyScalar(1 / m);
        // warm windows are amber in every land; coloured ones (poison green, magenta, cyan) keep their hue
        if (material.emissiveMap || Math.min(col.r, col.g, col.b) > 0.7) col.copy(amber); // a white emissive: its colour was in a texture
        else if (col.r >= col.g && col.g >= col.b) col.lerp(amber, 0.6);
        if (tintCfg) col.lerp(tintCfg, 0.25);
        bakeWindows(mesh, groups, col, (serial++ * 0.137) % 1);
        patchWindow(material);
        return;
      }
      col.copy(material.emissive);
      const m = Math.max(col.r, col.g, col.b, 1e-3);
      col.multiplyScalar(1 / m);
      const hex = `#${col.clone().convertLinearToSRGB().getHexString()}`;
      for (const gr of groups) {
        const s = gr.box.getSize(v);
        const r = Math.max(s.x, s.y, s.z) / 2;
        const ctr = gr.box.getCenter(new THREE.Vector3());
        if (cls === 'lamp' || (cls === 'bulb' && r > 0.09 && r <= 0.6)) { // (a 'bulb' that size is a lamp globe)
          // a lamp globe or lantern pane: the glass itself glows and blooms; its halo is a small warm breath round
          // it (0.6 m across at most, a third of a bulb's), never a white ball that hides the lamp and the front behind
          if (r > 0.6) continue;
          glow.add(batch, { pos: ctr, color: LAMP_HALO, size: Math.min(0.3, Math.max(0.16, r * 1.5)), intensity: 0.27, pattern: 'twinkle', seed: (stats.bulbs * 0.618) % 1, speed: 0.7 });
          stats.bulbs++;
        } else if (cls === 'bulb' || (cls === 'glow' && r < 0.45)) {
          if (r > 0.6) continue;
          glow.add(batch, { pos: ctr, color: hex, size: Math.min(cls === 'bulb' ? 1.0 : 0.6, Math.max(0.3, r * 5.5)), intensity: cls === 'bulb' ? 0.8 : 0.3, pattern: 'twinkle', seed: (stats.bulbs * 0.618) % 1, speed: 0.7 });
          stats[cls === 'bulb' ? 'bulbs' : 'glows']++;
        } else if (cls === 'neon') {
          // halos along the tube: one per 0.6 m cell that holds any of it; light on the walls: one per 4.5 m cell
          const pos = mesh.geometry.attributes.position;
          const seen = new Set();
          const stride = Math.max(1, Math.floor(gr.verts.length / 4000));
          for (let q = 0; q < gr.verts.length; q += stride) {
            v.fromBufferAttribute(pos, gr.verts[q]).applyMatrix4(rel);
            const key = `${Math.round(v.x / 0.6)},${Math.round(v.y / 0.6)},${Math.round(v.z / 0.6)}`;
            if (!seen.has(key)) {
              seen.add(key);
              if (stats.neonHalos < 9000) { glow.add(batch, { pos: v.clone(), color: hex, size: 0.85, intensity: 0.16, pattern: 'steady' }); stats.neonHalos++; }
            }
            if (dyn) continue;
            // which 3 m cells the tubes of this colour pass through: neighbours make a sign (washes, below)
            const ck = `${Math.floor(v.x / 3)},${Math.floor(v.y / 3)},${Math.floor(v.z / 3)}`;
            let byHex = signCells.get(hex);
            if (!byHex) signCells.set(hex, byHex = new Map());
            let sc = byHex.get(ck);
            if (!sc) byHex.set(ck, sc = { box: new THREE.Box3(), i: [Math.floor(v.x / 3), Math.floor(v.y / 3), Math.floor(v.z / 3)], done: false });
            sc.box.expandByPoint(v);
            const big = `${hex}|${Math.round(v.x / 4.5)},${Math.round(v.y / 4.5)},${Math.round(v.z / 4.5)}`;
            let cellRec = neonCells.get(big);
            if (!cellRec) neonCells.set(big, cellRec = { sum: new THREE.Vector3(), n: 0, hex });
            cellRec.sum.add(v); cellRec.n++;
          }
        }
      }
    });
    // neon lights what is near it: real light through the grid, strongest cells first, at most 70 a land
    const cells = [...neonCells.values()].sort((p, q) => q.n - p.n).slice(0, 70);
    for (const cellRec of cells) {
      const p = cellRec.sum.multiplyScalar(1 / cellRec.n);
      ctx.lights.add({ pos: p, color: cellRec.hex, intensity: Math.min(0.75, 0.25 + cellRec.n * 0.004), radius: 8 });
      stats.neonLights++;
    }
    // a big sign washes its wall and the ground under it (glow cards in the land's one glow draw call, no lights):
    // found from the tubes themselves, the largest 48 of a land
    const signs = [];
    for (const [hex, byHex] of signCells) {
      for (const start of byHex.values()) {
        if (start.done) continue;
        start.done = true;
        const stack = [start], pts = [];
        while (stack.length) {
          const c = stack.pop(), b = c.box;
          for (let k = 0; k < 8; k++) pts.push(new THREE.Vector3(k & 1 ? b.max.x : b.min.x, k & 2 ? b.max.y : b.min.y, k & 4 ? b.max.z : b.min.z));
          for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (let dz = -1; dz <= 1; dz++) {
            const nb = byHex.get(`${c.i[0] + dx},${c.i[1] + dy},${c.i[2] + dz}`);
            if (nb && !nb.done) { nb.done = true; stack.push(nb); }
          }
        }
        const box = new THREE.Box3().setFromPoints(pts);
        signs.push({ hex, pts, size: box.getSize(new THREE.Vector3()).length() });
      }
    }
    signs.sort((p, q) => q.size - p.size);
    const washBatch = glow.land(zone);
    let made = 0;
    for (const sg of signs) {
      if (made >= 48) break;
      if (glow.signWash(washBatch, sg.pts, sg.hex, { ground: (x, z, y) => ctx.world.ground(x, z, y) })) { made++; stats.neonWashes = (stats.neonWashes || 0) + 1; }
    }
  }

  /** LanternTown: lit windows per land tint, dark panes lit from behind. */
  function scanBuildings(holder) {
    const done = new Set();
    holder.traverse((o) => {
      const m = baseOf(o.material);
      if (!o.isMesh || !m || done.has(m)) return;
      const name = String(m.name || '');
      if (name.startsWith('lt:window:') || name === 'lt:lit_pane') {
        done.add(m);
        if (patched.has(m)) return;
        patched.add(m);
        // amber, and under the white point so the glazing bars of its texture read
        if (m.emissive) { m.emissive.lerp(amber, 0.7); m.emissiveIntensity = Math.min(m.emissiveIntensity, m.emissiveMap ? 1.2 : 1.0); }
        stats.ltMaterials++;
      } else if (name.startsWith('lt:window_dark')) {
        done.add(m);
        if (patched.has(m)) return;
        patched.add(m);
        if (!m.emissive) return;
        chainCompile(m, 'nk-lt-dark', (shader) => {
          shader.uniforms.uNkWin = uNkWin;
          shader.uniforms.uNkLtTint = uNkLtTint;
          shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${LT_VERT_PARS}`).replace('#include <begin_vertex>', LT_VERT);
          shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${LT_FRAG_PARS}\nuniform vec3 uNkLtTint;`)
            .replace('#include <emissivemap_fragment>', LT_DARK_FRAG);
        });
        stats.ltMaterials++;
      }
    });
  }

  return { uNkWin, uNkLtTint, stats, scanZone, scanBuildings, classOf };
}
