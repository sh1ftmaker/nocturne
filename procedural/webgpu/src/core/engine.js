// WebGPU Renderer, scene, camera and resize.
import * as THREE from 'three';
import { onlyTheShown } from './matrices.js';
import { BASE_FOV } from './player.js';

const NEAR = 0.2;

export async function createEngine(canvas) {
  const qp = new URLSearchParams(location.search);
  const forceWebGL = qp.has('forcewebgl');
  const renderer = new THREE.WebGPURenderer({
    canvas,
    antialias: false,
    forceWebGL,
    powerPreference: 'high-performance',
  });
  await renderer.init();

  // Log backend & capture any WebGPU device validation / runtime errors to console + optional terminal telemetry
  const isWgpu = Boolean(renderer.backend?.isWebGPUBackend);
  console.info('[webgpu] initialized backend:', isWgpu ? 'WebGPU' : (renderer.backend?.constructor?.name || 'WebGL-fallback'));
  const postTel = (payload) => {
    if (typeof location === 'undefined' || location.hostname !== 'terminal.sels.tech') return;
    const url = `${location.pathname.replace(/\/procedural\/.*$/, '')}/telemetry`;
    fetch(url, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }).catch(() => {});
  };
  const errBuf = [];
  const reportErr = (kind, msg) => {
    const s = String(msg || '').slice(0, 600);
    if (errBuf.length < 30 && !errBuf.includes(s)) {
      errBuf.push(s);
      postTel({ event: kind, msg: s, backend: isWgpu ? 'WebGPU' : 'WebGL' });
    }
  };
  postTel({ event: 'webgpu_init', backend: isWgpu ? 'WebGPU' : (renderer.backend?.constructor?.name || 'unknown'), forceWebGL, ua: navigator.userAgent, dpr: window.devicePixelRatio, w: window.innerWidth, h: window.innerHeight });
  renderer.backend?.device?.addEventListener?.('uncapturederror', (ev) => {
    const msg = ev.error?.message || String(ev.error);
    console.error('[webgpu] uncapturederror:', msg);
    reportErr('webgpu_uncaptured', msg);
  });
  renderer.backend?.device?.lost?.then?.((info) => {
    reportErr('webgpu_device_lost', `${info?.reason}: ${info?.message}`);
  });
  window.addEventListener('error', (ev) => reportErr('js_error', ev.message || ev.error?.stack));
  window.addEventListener('unhandledrejection', (ev) => reportErr('promise_reject', ev.reason?.stack || ev.reason));
  const origErr = console.error.bind(console);
  console.error = (...args) => {
    origErr(...args);
    reportErr('console_error', args.map((a) => (a?.stack || a?.message || String(a))).join(' '));
  };
  setTimeout(() => {
    const nk = window.__nk;
    postTel({
      event: 'webgpu_heartbeat',
      backend: isWgpu ? 'WebGPU' : (renderer.backend?.constructor?.name || 'unknown'),
      calls: renderer.info?.render?.calls,
      tris: renderer.info?.render?.triangles,
      canvasW: canvas.width,
      canvasH: canvas.height,
      lights: nk?.lights?.stats,
      started: nk?.started,
      errCount: errBuf.length,
    });
  }, 6000);

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  // Compatibility shims for modules expecting WebGLRenderer properties
  if (!renderer.capabilities) {
    renderer.capabilities = {
      isWebGL2: false,
      isWebGPU: true,
      maxTextures: 64,
      maxVertexTextures: 64,
      maxCombinedTextureImageUnits: 128,
      getMaxAnisotropy: () => 8,
    };
  } else {
    renderer.capabilities.isWebGPU = true;
    renderer.capabilities.maxTextures = renderer.capabilities.maxTextures || 64;
    if (!renderer.capabilities.getMaxAnisotropy) renderer.capabilities.getMaxAnisotropy = () => 8;
  }
  if (!renderer.debug) renderer.debug = { checkShaderErrors: false, onShaderError: null };
  if (!renderer.initTexture) renderer.initTexture = () => {};
  if (!renderer.getContext) renderer.getContext = () => null;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x1d1440);
  const camera = new THREE.PerspectiveCamera(BASE_FOV, window.innerWidth / window.innerHeight, NEAR, 1400);
  camera.position.set(0, 7, 168);
  onlyTheShown(scene, camera);

  // Safety sanitizer:
  // 1) Replace any unported raw GLSL ShaderMaterial with a safe NodeMaterial.
  // 2) Align all vertex buffer attributes to 4-byte strides (WebGPU/Metal on iOS WebKit strictly rejects
  //    arrayStride % 4 !== 0, e.g. 3-byte Uint8Array COLOR_0 or 6-byte Int16Array normals, causing invalid RenderPipeline).
  const sanitized = new WeakSet();
  const alignedGeos = new WeakSet();
  function alignGeometryForWebGPU(geo, isMesh = false) {
    if (!geo || alignedGeos.has(geo)) return;
    alignedGeos.add(geo);
    const attrs = geo.attributes;
    if (!attrs) return;
    // Prevent TSL missing-attribute warnings on meshes lacking normals or UVs
    if (isMesh && attrs.position) {
      if (!attrs.normal) {
        try { geo.computeVertexNormals(); } catch {}
      }
      if (!attrs.uv) {
        geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(attrs.position.count * 2), 2));
      }
    }
    for (const name of Object.keys(attrs)) {
      const a = attrs[name];
      if (!a) continue;
      if (a.isInterleavedBufferAttribute) {
        const bpe = a.data?.array?.BYTES_PER_ELEMENT || 4;
        const byteStride = (a.data?.stride || 0) * bpe;
        if (byteStride % 4 !== 0) {
          const out = new Float32Array(a.count * a.itemSize);
          for (let i = 0; i < a.count; i++) {
            for (let k = 0; k < a.itemSize; k++) out[i * a.itemSize + k] = a.getComponent(i, k);
          }
          geo.setAttribute(name, new THREE.BufferAttribute(out, a.itemSize, false));
        }
        continue;
      }
      if (!a.array || !a.itemSize) continue;
      const bpe = a.array.BYTES_PER_ELEMENT || 4;
      const byteStride = bpe * a.itemSize;
      if (byteStride % 4 !== 0) {
        const count = a.count;
        const itemSize = a.itemSize;
        const out = new Float32Array(count * itemSize);
        let scale = 1;
        if (a.normalized) {
          if (a.array instanceof Uint8Array || a.array instanceof Uint8ClampedArray) scale = 1 / 255;
          else if (a.array instanceof Int8Array) scale = 1 / 127;
          else if (a.array instanceof Uint16Array) scale = 1 / 65535;
          else if (a.array instanceof Int16Array) scale = 1 / 32767;
        }
        const src = a.array;
        for (let i = 0; i < out.length; i++) out[i] = src[i] * scale;
        const nextAttr = a.isInstancedBufferAttribute
          ? new THREE.InstancedBufferAttribute(out, itemSize, false, a.meshPerAttribute)
          : new THREE.BufferAttribute(out, itemSize, false);
        nextAttr.usage = a.usage;
        geo.setAttribute(name, nextAttr);
      }
    }
  }
  function sanitizeScene() {
    scene.traverse((obj) => {
      if (!obj.isMesh && !obj.isPoints && !obj.isLine && !obj.isSprite) return;
      if (obj.geometry) alignGeometryForWebGPU(obj.geometry, Boolean(obj.isMesh));
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      let changed = false;
      const next = mats.map((m) => {
        if (!m || sanitized.has(m)) return m;
        if (m.isShaderMaterial && !m.isNodeMaterial) {
          const nm = obj.isPoints
            ? new THREE.PointsNodeMaterial({
                color: m.uniforms?.uColor?.value || m.uniforms?.color?.value || 0xffd27a,
                size: 0.18,
                transparent: true,
                opacity: m.transparent ? 0.65 : 1.0,
                depthWrite: m.depthWrite,
                blending: m.blending,
              })
            : new THREE.MeshBasicNodeMaterial({
                color: m.uniforms?.uColor?.value || m.uniforms?.color?.value || 0xffd27a,
                transparent: m.transparent,
                opacity: m.transparent ? 0.35 : 1.0,
                depthWrite: m.depthWrite,
                side: m.side,
                blending: m.blending,
              });
          nm.name = `wgpu_safe_${m.name || 'shader'}`;
          sanitized.add(nm);
          changed = true;
          return nm;
        }
        sanitized.add(m);
        return m;
      });
      if (changed) obj.material = Array.isArray(obj.material) ? next : next[0];
    });
  }

  const resizers = new Set();
  function resize() {
    const w = window.innerWidth, h = window.innerHeight;
    if (!w || !h) return;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    resizers.forEach((fn) => fn(w, h));
  }
  window.addEventListener('resize', resize);

  const engine = {
    renderer, scene, camera, resize, sanitizeScene,
    onResize(fn) { resizers.add(fn); },
    render() {
      sanitizeScene();
      renderer.render(scene, camera);
    },
  };
  return engine;
}
