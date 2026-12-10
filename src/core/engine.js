// Renderer, scene, camera and resize. Lights live in core/lighting.js; the HDR pipeline in modules/post.js.
import * as THREE from 'three';
import { BASE_FOV } from './player.js';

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
  const camera = new THREE.PerspectiveCamera(BASE_FOV, window.innerWidth / window.innerHeight, 0.1, 1400);
  camera.position.set(0, 7, 168);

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

