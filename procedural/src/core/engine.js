// Renderer, scene, camera and resize. Lights live in core/lighting.js; the HDR pipeline in modules/post.js.
import * as THREE from 'three';
import { onlyTheShown } from './matrices.js';
import { BASE_FOV } from './player.js';

// 24-bit depth steps at distance z are z^2 / (NEAR * 2^24): 6 mm at 100 m with 0.1, 3 mm with 0.2. The body keeps 0.4 m from walls
// (player.js RADIUS), so nothing the eye can reach is nearer than this. rides.js lowers it for the ride camera.
const NEAR = 0.2;

export function createEngine(canvas) {
  const renderer = new THREE.WebGLRenderer({
    canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.setSize(window.innerWidth, window.innerHeight);
  // the scene is drawn in linear HDR; post.js applies exposure, tone curve and grade
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x1d1440);
  const camera = new THREE.PerspectiveCamera(BASE_FOV, window.innerWidth / window.innerHeight, NEAR, 1400);
  camera.position.set(0, 7, 168);
  onlyTheShown(scene, camera);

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
    renderer, scene, camera, resize,
    onResize(fn) { resizers.add(fn); },
    // post.js replaces this with the composer
    render() { renderer.render(scene, camera); },
  };
  return engine;
}

