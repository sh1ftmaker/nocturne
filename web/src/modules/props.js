// Kit props from assets/glb/kit.glb, drawn with InstancedMesh (chunked so off-screen areas cull),
// plus the soft halo around every lantern head.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { OUT2, OUT_SMALL, lodVariant } from '../core/lod.js';

const CHUNK = 48; // metres: whole blocks of props still leave the view frustum; at 24 m most chunks held one or two props (a draw each per material)
// Street furniture: fades out (dithered, core/lod.js) at the "small" distance of the quality preset and is
// not part of the far lands. Everything else (trees, lamps, stalls, banners) is drawn up to the far boundary
// and is in the far mesh beyond it. KEEP IN STEP with SMALL in blender/scripts/build_far.py.
const SMALL = new Set(['cafe_chair', 'cafe_table', 'bin', 'crate', 'rope_post', 'barrel', 'fence', 'bench', 'candelabra',
  'flower_urn', 'planter', 'grass_tuft', 'fern', 'lily_pads', 'rock_small', 'reeds', 'flowerbed', 'bush_round',
  'bush_flower', 'bush_rose', 'ivy_wall', 'vine_hang', 'topiary_ball', 'balloon_cluster']);
const FOLIAGE = new Set(['leaf', 'blossom_pink', 'wisteria']);
const chunks = [];
let halo = null;
let timer = 0;
let ctxRef = null;

// All the plain materials of a prop are baked into vertex attributes, so each prop type costs one
// draw for its solid parts, one for its glowing parts and one per foliage texture.
function solidMaterial() {
  const m = new THREE.MeshStandardMaterial({ name: 'kit_solid', vertexColors: true, envMapIntensity: 1.3 });
  m.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec3 aRME;\nvarying vec3 vRME;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRME = aRME;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vRME;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vRME.x;')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vRME.y;')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += diffuseColor.rgb * vRME.z;');
  };
  m.customProgramCacheKey = () => 'nk-kit-solid';
  return m;
}

// colour and surface response of a source material, by name where the palette knows it
function describe(material, prop, palette) {
  const name = String(material.name || '').replace(/[._]\d{3}$/, '');
  if (FOLIAGE.has(name)) return { bucket: name };
  if (name === 'window_warm' || (prop === 'candelabra' && name === 'glass')) return { bucket: 'glow', color: new THREE.Color('#ffb257').multiplyScalar(2.3) };
  const p = palette?.[name];
  if (p) {
    const [hex, rough, metal, emit, strength] = p;
    if (emit && strength > 0.5) {
      const k = name === 'glass' ? 1.2 : Math.min(3.6, strength * 0.55);
      return { bucket: 'glow', color: new THREE.Color(emit).multiplyScalar(k) };
    }
    return { bucket: 'solid', color: new THREE.Color(hex), rme: [rough, metal, name === 'gold' ? 0.07 : 0] };
  }
  const color = material.color ? material.color.clone() : new THREE.Color(0x888888);
  if (/lantern_/.test(name)) return { bucket: 'glow', color: color.multiplyScalar(2.2) };
  return {
    bucket: 'solid', color,
    rme: [material.roughness ?? 0.7, material.metalness ?? 0, /blossom|wisteria/.test(name) ? 0.14 : /balloon/.test(name) ? 0.1 : 0],
  };
}

function bakePart(part, info) {
  const src = part.geometry;
  const g = new THREE.BufferGeometry();
  for (const key of ['position', 'normal']) g.setAttribute(key, src.getAttribute(key).clone());
  if (info.bucket !== 'solid' && info.bucket !== 'glow' && src.getAttribute('uv')) g.setAttribute('uv', src.getAttribute('uv').clone());
  if (src.index) g.setIndex(src.index.clone());
  g.applyMatrix4(part.matrix);
  const n = g.getAttribute('position').count;
  if (info.color) {
    const c = new Float32Array(n * 3), r = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      c.set([info.color.r, info.color.g, info.color.b], i * 3);
      if (info.rme) r.set(info.rme, i * 3);
    }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3));
    if (info.bucket === 'solid') g.setAttribute('aRME', new THREE.BufferAttribute(r, 3));
  }
  return g;
}

function buildHalos(scene, points) {
  const n = points.length;
  const quad = new THREE.PlaneGeometry(1, 1);
  const geo = new THREE.InstancedBufferGeometry();
  geo.index = quad.index;
  geo.setAttribute('position', quad.getAttribute('position'));
  geo.setAttribute('aPos', new THREE.InstancedBufferAttribute(new Float32Array(points.flatMap((p) => [p.x, p.y, p.z, p.s])), 4));
  geo.instanceCount = n;
  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uScale: { value: 1 } },
    vertexShader: `
      attribute vec4 aPos; uniform float uTime; varying vec2 vUv; varying float vA;
      void main() {
        vUv = position.xy * 2.0;
        vec4 mv = viewMatrix * vec4(aPos.xyz, 1.0);
        float d = -mv.z;
        mv.xyz += normalize(-mv.xyz) * 0.55;
        mv.xy += position.xy * aPos.w;
        vA = (0.94 + 0.06 * sin(uTime * 3.0 + aPos.x * 7.0 + aPos.z * 3.0)) * smoothstep(0.6, 4.0, d) * (1.0 - smoothstep(110.0, 220.0, d));
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      varying vec2 vUv; varying float vA;
      void main() {
        float r = length(vUv);
        float a = pow(max(0.0, 1.0 - r), 2.6);
        // #ffd27a, a third of what it was: the lantern glass glows and blooms by itself (docs/light/AUTHORING.md)
        gl_FragColor = vec4(vec3(1.0, 0.644, 0.194) * a * 0.19 * vA, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  halo = new THREE.Mesh(geo, mat);
  halo.frustumCulled = false;
  halo.renderOrder = 3;
  scene.add(halo);
}

export default {
  id: 'props',
  async init(ctx) {
    ctxRef = ctx;
    const marks = ctx.world.marks('PROP');
    if (!marks.length) return;
    const gltf = await ctx.world.load('assets/glb/kit.glb');
    if (!gltf) { console.warn('[props] kit.glb missing: no props'); return; }
    const kit = gltf.scene;
    ctx.surfaces?.apply(kit);
    kit.updateMatrixWorld(true);

    const palette = ctx.surfaces?.palette;
    const solid = solidMaterial();
    const glow = new THREE.MeshBasicMaterial({ name: 'kit_glow', vertexColors: true });
    const materialFor = (bucket) => (bucket === 'solid' ? solid : bucket === 'glow' ? glow : ctx.surfaces?.material(bucket) || solid);

    const library = new Map();
    const lampBoxes = new Map();
    for (const root of kit.children) {
      const name = root.name.replace(/[._]\d{3}$/, '');
      const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
      const buckets = new Map();
      root.traverse((o) => {
        if (!o.isMesh) return;
        const source = Array.isArray(o.material) ? o.material[0] : o.material;
        const info = describe(source, name, palette);
        const part = { geometry: o.geometry, matrix: new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld) };
        const baked = bakePart(part, info);
        if (!buckets.has(info.bucket)) buckets.set(info.bucket, []);
        buckets.get(info.bucket).push(baked);
        const head = (/^lamp/.test(name) && source.name === 'window_warm') || (name === 'candelabra' && source.name === 'bulb');
        if (head) {
          baked.computeBoundingBox();
          if (!lampBoxes.has(name)) lampBoxes.set(name, new THREE.Box3());
          lampBoxes.get(name).union(baked.boundingBox);
        }
      });
      const parts = [];
      for (const [bucket, list] of buckets) {
        const geometry = list.length > 1 ? mergeGeometries(list) : list[0];
        if (geometry) parts.push({ geometry, material: materialFor(bucket) });
        else console.warn(`[props] could not merge ${name}/${bucket}`);
      }
      library.set(name, parts);
    }

    // group marks by kind and area
    const groups = new Map();
    const missing = new Set();
    const counts = {};
    for (const m of marks) counts[m.id] = (counts[m.id] || 0) + 1;
    for (const m of marks) {
      if (!library.has(m.id)) { missing.add(m.id); continue; }
      const key = `${m.id}|${m.zone}|${m.props.vis || ''}|${Math.floor(m.pos.x / CHUNK)}|${Math.floor(m.pos.z / CHUNK)}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(m);
    }
    if (missing.size) console.warn('[props] not in kit.glb:', [...missing].join(', '));

    const holder = new THREE.Group();
    holder.name = 'props';
    const q = new THREE.Quaternion(), s = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
    const base = new THREE.Matrix4();
    const vis = ctx.world.vis;
    for (const [key, list] of groups) {
      const name = key.split('|')[0];
      const chunk = { meshes: [], centre: new THREE.Vector3(), small: SMALL.has(name), box: new THREE.Box3() };
      for (const m of list) chunk.centre.addScaledVector(m.pos, 1 / list.length);
      const sky = list[0].props.vis === 'sky';
      // what a prop gives way to: street furniture to nothing, the rest to its land's far mesh (if it has one)
      // (in a land with a far version both go by that land's own far boundary: core/lod.js lodZone)
      const far = !sky && vis.farZones.has(list[0].zone);
      const mode = sky ? 0 : (chunk.small ? OUT_SMALL : 0) | (far ? OUT2 : 0);
      for (const part of library.get(name)) {
        const inst = new THREE.InstancedMesh(part.geometry, lodVariant(part.material, mode, far ? list[0].zone : undefined), list.length);
        list.forEach((m, i) => {
          q.setFromAxisAngle(Y, m.yaw);
          s.setScalar(m.props.scale || 1);
          base.compose(m.pos, q, s);
          inst.setMatrixAt(i, base);
        });
        inst.instanceMatrix.needsUpdate = true;
        inst.computeBoundingBox();
        inst.computeBoundingSphere();
        chunk.box.union(inst.boundingBox);
        inst.name = `prop_${name}`;
        inst.matrixAutoUpdate = false;
        holder.add(inst);
        chunk.meshes.push(inst);
      }
      chunks.push(chunk);
      // the box also lets occlusion hide props behind walls and house rows
      vis.register({
        meshes: chunk.meshes, centre: chunk.centre, box: chunk.box.isEmpty() ? undefined : chunk.box,
        zone: list[0].zone, sky, tier: 'prop', small: chunk.small, limit: chunk.small ? undefined : 150,
      });
    }
    ctx.scene.add(holder);

    // halos: one per lamp head per mark
    const heads = new Map();
    for (const [name, box] of lampBoxes) {
      const c = box.getCenter(new THREE.Vector3());
      const width = box.max.x - box.min.x;
      heads.set(name, name === 'lamp_double' && width > 0.8
        ? [new THREE.Vector3(box.min.x + 0.2, c.y, c.z), new THREE.Vector3(box.max.x - 0.2, c.y, c.z)]
        : [c]);
    }
    const points = [];
    for (const m of marks) {
      for (const h of heads.get(m.id) || []) {
        const sc = m.props.scale || 1;
        const p = h.clone().multiplyScalar(sc).applyAxisAngle(Y, m.yaw).add(m.pos);
        points.push({ x: p.x, y: p.y, z: p.z, s: (m.id === 'candelabra' ? 0.45 : 0.6) * sc, candle: m.id === 'candelabra', twin: m.id === 'lamp_double' });
      }
    }
    if (points.length) buildHalos(ctx.scene, points);
    // every lamp head is a real light (core/lighting.js)
    for (const p of points) {
      const candle = p.candle;
      ctx.lights?.add({ pos: p, color: candle ? '#ffb060' : '#ffbd72', intensity: candle ? 0.5 : p.twin ? 0.9 : 1.4, radius: candle ? 8 : 13 });
    }
    ctx.lampHeads = points;
  },
  update(dt, t) {
    if (halo) halo.material.uniforms.uTime.value = t;
    timer -= dt;
    if (timer > 0 || !ctxRef) return;
    timer = 0.4;
    // which chunks are drawn is world.vis's job (core/world.js)
  },
};
