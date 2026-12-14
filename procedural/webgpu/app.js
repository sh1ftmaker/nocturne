// Nocturne Phase 2: WebGPU + TSL Golden Checkpoint Showcase
import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { LANDS, GI_GRID } from './config.js';
import { loadGzippedGLB, loadAllManifests, loadPbrLibrary } from './assets.js';
import { createComputeGISystem } from './computeGI.js';
import { createCameraController } from './controls.js';

const $ = (id) => document.getElementById(id);

function setLoadProgress(pct, text) {
  const bar = $('load-bar-fill');
  const msg = $('load-status');
  if (bar) bar.style.width = `${Math.round(pct * 100)}%`;
  if (msg) msg.textContent = text;
}

function showFallbackModal(title, message, allowWebGL2Fallback = true) {
  const modal = $('fallback-modal');
  if (!modal) return;
  $('fallback-title').textContent = title;
  $('fallback-msg').textContent = message;
  const tryBtn = $('btn-try-webgl2');
  if (tryBtn) tryBtn.style.display = allowWebGL2Fallback ? 'inline-flex' : 'none';
  modal.classList.add('visible');
}

async function queryGpuAdapterLabel() {
  if (!navigator.gpu) return 'No WebGPU API';
  try {
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) return 'No WebGPU Adapter';
    const info = adapter.info || (adapter.requestAdapterInfo ? await adapter.requestAdapterInfo() : null);
    if (info) {
      const parts = [info.description, info.vendor, info.architecture].filter(Boolean);
      if (parts.length) return parts[0];
    }
    return 'WebGPU GPU Adapter';
  } catch {
    return 'WebGPU Adapter';
  }
}

async function boot({ forceFallback = false } = {}) {
  const hasWebGPU = Boolean(navigator.gpu);
  if (!hasWebGPU && !forceFallback) {
    $('load-overlay')?.classList.add('hidden');
    showFallbackModal(
      'WebGPU Not Available in This Browser',
      'Your browser does not expose navigator.gpu. Open this showcase in Chrome 113+, Edge 113+, or Safari 26+ for native WebGPU Compute GI, or switch to the WebGL2 Golden Checkpoint.',
      true,
    );
    return;
  }

  $('fallback-modal')?.classList.remove('visible');
  $('load-overlay')?.classList.remove('hidden');
  setLoadProgress(0.05, 'Initializing Three.js WebGPURenderer...');

  const adapterLabel = await queryGpuAdapterLabel();

  const renderer = new THREE.WebGPURenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;
  $('canvas-wrap').innerHTML = '';
  $('canvas-wrap').appendChild(renderer.domElement);

  try {
    await renderer.init();
  } catch (err) {
    console.error('WebGPURenderer init failed:', err);
    $('load-overlay')?.classList.add('hidden');
    showFallbackModal(
      'Renderer Initialization Failed',
      `Could not initialize WebGPURenderer: ${err?.message || err}. Try opening the WebGL2 Golden Checkpoint instead.`,
      false,
    );
    return;
  }

  const isWebGPU = Boolean(renderer.backend?.isWebGPUBackend);
  const pill = $('backend-pill');
  pill.textContent = isWebGPU ? 'WebGPU Native' : 'WebGL2 Fallback';
  pill.className = `pill ${isWebGPU ? 'gpu' : 'gl'}`;

  $('stat-adapter').textContent = isWebGPU ? adapterLabel : 'WebGL2 Compatibility';
  if (isWebGPU && renderer.backend?.device?.limits) {
    const lim = renderer.backend.device.limits;
    $('stat-limits').textContent = `${lim.maxSampledTexturesPerShaderStage} tex / ${lim.maxStorageBuffersPerShaderStage} SSBO`;
  } else {
    $('stat-limits').textContent = '16 tex (WebGL2)';
  }

  // Scene & nocturnal atmosphere
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x070918);
  scene.fog = new THREE.FogExp2(0x090c1e, 0.0046);

  const camera = new THREE.PerspectiveCamera(56, window.innerWidth / window.innerHeight, 0.15, 520);

  // Subtle moonlight + twilight hemisphere base (Compute GI + 200 lanterns supply the nocturnal drama)
  const hemi = new THREE.HemisphereLight(0x8a8ef0, 0x261a38, 0.34);
  const moon = new THREE.DirectionalLight(0xb8c0ff, 0.58);
  moon.position.set(45, 72, -85);
  scene.add(hemi, moon);

  // Nocturnal starfield dome
  const starCount = 1200;
  const starPos = new Float32Array(starCount * 3);
  for (let i = 0; i < starCount; i++) {
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(0.15 + Math.random() * 0.85);
    const r = 240 + Math.random() * 40;
    starPos[i * 3 + 0] = r * Math.sin(phi) * Math.cos(theta);
    starPos[i * 3 + 1] = r * Math.cos(phi);
    starPos[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
  const starMat = new THREE.PointsMaterial({ color: 0xd8e0ff, size: 0.9, sizeAttenuation: true, transparent: true, opacity: 0.72 });
  scene.add(new THREE.Points(starGeo, starMat));

  // ------------------------------------------------------------------
  // Load Manifests (200 LIGHT marks + GROUND heightfields) & PBR Library
  // ------------------------------------------------------------------
  setLoadProgress(0.14, 'Loading 5 land manifests (200 lights) & LanternTown PBR maps...');
  const [manifestData, pbrLibrary] = await Promise.all([
    loadAllManifests(LANDS),
    loadPbrLibrary('../assets/pbr/'),
  ]);

  const { lights: manifestLights, sampleGroundHeight } = manifestData;

  // Build WebGPU Compute GI system + visualizers
  const gi = createComputeGISystem({ manifestLights, sampleGroundHeight });
  const { lanternMesh, capMesh, probeMesh } = gi.createVisualizers();
  scene.add(lanternMesh, capMesh, probeMesh);

  $('stat-lights').textContent = `${gi.stats.lightCount} lights / ${gi.stats.capsuleCount} caps`;
  $('stat-probes').textContent = `${GI_GRID.GX}×${GI_GRID.GY}×${GI_GRID.GZ} (${gi.stats.probeCount.toLocaleString()})`;

  // ------------------------------------------------------------------
  // Stream & Decompress ALL 5 Golden Checkpoint GLBs in Parallel
  // ------------------------------------------------------------------
  const gltfLoader = new GLTFLoader();
  let loadedLands = 0;
  let totalMeshes = 0;
  let totalTris = 0;
  let totalUpgradedMats = 0;
  const upgradedMatCache = new Map();

  setLoadProgress(0.25, 'Streaming & decompressing 5 Golden Checkpoint lands (0/5)...');

  await Promise.all(
    LANDS.map(async (land) => {
      try {
        const gltf = await loadGzippedGLB(land.glb, gltfLoader);
        const root = gltf.scene;
        root.name = `land_${land.id}`;

        root.traverse((obj) => {
          if (!obj.isMesh) return;
          totalMeshes++;
          const idx = obj.geometry.index;
          totalTris += idx ? idx.count / 3 : (obj.geometry.attributes.position?.count || 0) / 3;

          if (Array.isArray(obj.material)) {
            obj.material = obj.material.map((m) => {
              if (!upgradedMatCache.has(m)) {
                upgradedMatCache.set(m, gi.upgradeToNocturneMaterial(m, pbrLibrary));
                totalUpgradedMats++;
              }
              return upgradedMatCache.get(m);
            });
          } else if (obj.material) {
            if (!upgradedMatCache.has(obj.material)) {
              upgradedMatCache.set(obj.material, gi.upgradeToNocturneMaterial(obj.material, pbrLibrary));
              totalUpgradedMats++;
            }
            obj.material = upgradedMatCache.get(obj.material);
          }
        });

        scene.add(root);
      } catch (err) {
        console.error(`Failed to load land ${land.id}:`, err);
      } finally {
        loadedLands++;
        const pct = 0.25 + (loadedLands / LANDS.length) * 0.72;
        setLoadProgress(pct, `Loaded ${land.label} (${loadedLands}/${LANDS.length}) — upgrading TSL NodeMaterials...`);
      }
    }),
  );

  $('stat-geo').textContent = `${totalMeshes} meshes / ${(totalTris / 1000).toFixed(0)}k tris`;
  $('stat-mats').textContent = `${totalUpgradedMats} TSL mats (0 stripped)`;

  // ------------------------------------------------------------------
  // Camera Controller + Teleport Bar + Top-Right "WebGPU Graphics ▾" Panel
  // ------------------------------------------------------------------
  let activeLandId = LANDS[0].id;

  const camCtrl = createCameraController({
    camera,
    domElement: renderer.domElement,
    sampleGroundHeight,
    onModeChange: (m) => {
      const sel = $('cam-mode');
      if (sel) sel.value = m;
      updateHintText(m);
    },
  });

  function updateHintText(mode) {
    const el = $('ctrl-hint');
    if (!el) return;
    if (mode === 'walk') {
      el.textContent = 'WASD Walk · Shift Sprint · Space Jump · Drag or Click Lock to Look · 1–5 Teleport';
    } else if (mode === 'fly') {
      el.textContent = 'WASD Fly · Q/E Down/Up · Shift Boost · Drag or Click Lock to Look · 1–5 Teleport';
    } else {
      el.textContent = 'Left-Drag Orbit · Right-Drag Pan · Scroll Zoom · 1–5 Teleport';
    }
  }

  function selectLand(landId) {
    const land = LANDS.find((l) => l.id === landId) || LANDS[0];
    activeLandId = land.id;
    camCtrl.teleportToLand(land);
    document.querySelectorAll('.land-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.land === activeLandId);
    });
  }

  // Build Land Teleport buttons
  const bar = $('land-bar');
  bar.innerHTML = '';
  for (const land of LANDS) {
    const btn = document.createElement('button');
    btn.className = 'land-btn';
    btn.dataset.land = land.id;
    btn.style.setProperty('--accent', land.accent);
    btn.innerHTML = `<span class="k">${land.key}</span>${land.label}`;
    btn.addEventListener('click', () => selectLand(land.id));
    bar.appendChild(btn);
  }

  // Pointer Lock button
  $('btn-walk-lock').addEventListener('click', () => camCtrl.requestPointerLock());

  // Keyboard shortcuts 1–5 for instant land teleports + O to toggle Orbit/Walk
  window.addEventListener('keydown', (e) => {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT')) return;
    const idx = Number(e.key) - 1;
    if (idx >= 0 && idx < LANDS.length) {
      selectLand(LANDS[idx].id);
    } else if (e.code === 'KeyO') {
      camCtrl.setMode(camCtrl.getMode() === 'orbit' ? 'walk' : 'orbit');
    } else if (e.code === 'KeyF') {
      camCtrl.setMode(camCtrl.getMode() === 'fly' ? 'walk' : 'fly');
    }
  });

  // Top-right "WebGPU Graphics ▾" collapsible panel
  const gfxBtn = $('gfx-toggle-btn');
  const gfxBody = $('gfx-panel-body');
  gfxBtn.addEventListener('click', () => {
    const open = gfxBody.classList.toggle('open');
    gfxBtn.textContent = open ? 'WebGPU Graphics ▴' : 'WebGPU Graphics ▾';
  });

  // Live graphics toggles
  $('tog-gi').addEventListener('change', (e) => {
    gi.uniforms.uGiGain.value = e.target.checked ? 1.0 : 0.0;
  });
  $('tog-caps').addEventListener('change', (e) => {
    gi.uniforms.uCapGain.value = e.target.checked ? 1.0 : 0.0;
    capMesh.visible = e.target.checked;
  });
  $('tog-pbr').addEventListener('change', (e) => {
    gi.uniforms.uPbrGain.value = e.target.checked ? 1.0 : 0.0;
  });
  $('tog-lights').addEventListener('change', (e) => {
    gi.uniforms.uLampGain.value = e.target.checked ? 1.0 : 0.0;
    lanternMesh.visible = e.target.checked;
  });
  $('tog-probes').addEventListener('change', (e) => {
    probeMesh.visible = e.target.checked;
  });
  $('cam-mode').addEventListener('change', (e) => {
    camCtrl.setMode(e.target.value);
  });

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  // Spawn at Arrival looking down the lantern promenade
  selectLand('arrival');
  updateHintText('walk');
  setLoadProgress(1.0, 'Ready!');
  setTimeout(() => $('load-overlay')?.classList.add('hidden'), 220);

  // ------------------------------------------------------------------
  // Frame Loop: Update Controls -> WebGPU Compute GI -> Render
  // ------------------------------------------------------------------
  const fpsEl = $('stat-fps');
  const hudFpsEl = $('hud-fps');
  let frames = 0;
  let lastStat = performance.now();
  let lastFrame = performance.now();
  const t0 = performance.now();

  renderer.setAnimationLoop(() => {
    const now = performance.now();
    const dt = (now - lastFrame) * 0.001;
    lastFrame = now;

    gi.uniforms.uTime.value = (now - t0) * 0.001;
    camCtrl.update(dt);

    // Sync player capsule proxy (index 0) slightly below walkable camera eye
    gi.uniforms.uPlayerPos.value.set(
      camera.position.x,
      Math.max(0.5, camera.position.y - 0.85),
      camera.position.z,
    );

    if (isWebGPU) {
      renderer.compute(gi.computes.computeLights);
      renderer.compute(gi.computes.computeCapsules);
      renderer.compute(gi.computes.computeGIProbes);
    }

    renderer.render(scene, camera);

    frames++;
    if (now - lastStat >= 450) {
      const fps = (frames * 1000) / (now - lastStat);
      const ms = 1000 / Math.max(fps, 1);
      const txt = `${fps.toFixed(0)} FPS (${ms.toFixed(1)} ms)`;
      if (fpsEl) fpsEl.textContent = txt;
      if (hudFpsEl) hudFpsEl.textContent = `${fps.toFixed(0)} FPS`;
      frames = 0;
      lastStat = now;
    }
  });
}

// Wire fallback modal button before boot
$('btn-try-webgl2')?.addEventListener('click', () => boot({ forceFallback: true }));

boot();
