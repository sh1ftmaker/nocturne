// WebGPU Renderer, scene, camera and resize.
import * as THREE from 'three';
import { onlyTheShown } from './matrices.js';
import { BASE_FOV } from './player.js';

const NEAR = 0.2;

export async function createEngine(canvas) {
  const renderer = new THREE.WebGPURenderer({
    canvas,
    antialias: false,
    powerPreference: 'high-performance',
  });
  await renderer.init();

  // Log backend & capture any WebGPU device validation errors to console + optional terminal telemetry
  const isWgpu = Boolean(renderer.backend?.isWebGPUBackend);
  console.info('[webgpu] initialized backend:', isWgpu ? 'WebGPU' : (renderer.backend?.constructor?.name || 'WebGL-fallback'));
  const postTel = (payload) => {
    if (typeof location === 'undefined' || location.hostname !== 'terminal.sels.tech') return;
    const url = `${location.pathname.replace(/\/procedural\/.*$/, '')}/telemetry`;
    fetch(url, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }).catch(() => {});
  };
  postTel({ event: 'webgpu_init', backend: isWgpu ? 'WebGPU' : (renderer.backend?.constructor?.name || 'unknown'), ua: navigator.userAgent });
  renderer.backend?.device?.addEventListener?.('uncapturederror', (ev) => {
    const msg = ev.error?.message || String(ev.error);
    console.error('[webgpu] uncapturederror:', msg);
    postTel({ event: 'webgpu_error', msg });
  });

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

  // Safety sanitizer: replace any unported raw GLSL ShaderMaterial with a safe NodeMaterial
  // so WebGPURenderer never crashes on a legacy particle/fx shader.
  const sanitized = new WeakSet();
  function sanitizeScene() {
    scene.traverse((obj) => {
      if (!obj.isMesh && !obj.isPoints && !obj.isLine && !obj.isSprite) return;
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
