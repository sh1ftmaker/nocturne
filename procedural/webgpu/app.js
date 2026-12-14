// Nocturne Phase 2: WebGPU + TSL Golden Checkpoint Showcase
import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { LANDS } from './config.js';
import { loadGzippedGLB, loadAllManifests, loadPbrLibrary } from './assets.js';
import { createComputeGISystem } from './computeGI.js';
import { setupEnvironment } from './environment.js';
import { loadAllKits, upgradeEmissiveGLB } from './kitLoader.js';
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

function formatAdapterName(raw) {
  if (!raw) return 'GPU';
  let s = String(raw).trim();
  // Clean up verbose browser ANGLE/Metal strings for the compact top-left HUD
  const m = s.match(/ANGLE \([^,]+,\s*([^,)]+)/i);
  if (m && m[1]) s = m[1].trim();
  s = s.replace(/\s*\(0x[0-9a-f]+\)/ig, '').replace(/\s+/g, ' ').trim();
  return s.length > 28 ? `${s.slice(0, 27)}…` : s;
}

async function queryGpuAdapterLabel() {
  if (!navigator.gpu) return 'No WebGPU';
  try {
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) return 'GPU';
    const info = adapter.info || (adapter.requestAdapterInfo ? await adapter.requestAdapterInfo() : null);
    if (info) {
      const candidate = info.description || info.device || [info.vendor, info.architecture].filter(Boolean).join(' ');
      if (candidate) return formatAdapterName(candidate);
    }
    return 'WebGPU GPU';
  } catch {
    return 'WebGPU GPU';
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
  setLoadProgress(0.05, 'Initializing Three.js WebGPURenderer…');

  const adapterLabel = await queryGpuAdapterLabel();

  const renderer = new THREE.WebGPURenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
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
  const backendLabel = isWebGPU ? 'WebGPU' : 'WebGL2';
  const hudAdapter = isWebGPU ? adapterLabel : 'Compatibility';
  const hudDot = $('hud-dot');
  if (hudDot) hudDot.className = isWebGPU ? '' : 'gl';
  const hudSummary = $('hud-summary');
  if (hudSummary) hudSummary.textContent = `${backendLabel} · ${hudAdapter} · -- fps`;

  // ------------------------------------------------------------------
  // Scene, Camera & Nocturne Twilight Environment (Sky, Moon, Lighting, PMREM, HDR Bloom)
  // ------------------------------------------------------------------
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(56, window.innerWidth / window.innerHeight, 0.15, 520);

  setLoadProgress(0.10, 'Building twilight sky dome, moon & HDR bloom pipeline…');
  const env = await setupEnvironment({
    renderer,
    scene,
    camera,
    enableBloom: true,
    bloomThreshold: 0.85,
    bloomStrength: 0.48,
    bloomRadius: 0.55,
    exposure: 1.32,
  });

  // ------------------------------------------------------------------
  // Load Manifests (200 LIGHT marks + GROUND heightfields) & LanternTown PBR Library
  // ------------------------------------------------------------------
  setLoadProgress(0.16, 'Loading 5 land manifests (200 lights) & LanternTown PBR maps…');
  const [manifestData, pbrLibrary] = await Promise.all([
    loadAllManifests(LANDS),
    loadPbrLibrary('../assets/pbr/'),
  ]);

  const { lights: manifestLights, sampleGroundHeight } = manifestData;

  // Build WebGPU Compute GI system (32x6x32 probes + 200 storage lights + 24 capsules)
  const gi = createComputeGISystem({ manifestLights, sampleGroundHeight });
  const { lanternMesh, capMesh, probeMesh } = gi.createVisualizers();
  scene.add(lanternMesh, capMesh, probeMesh);

  const statLights = $('stat-lights');
  const statProbes = $('stat-probes');
  if (statLights) statLights.textContent = `${gi.stats.lightCount} / ${gi.stats.capsuleCount}`;
  if (statProbes) statProbes.textContent = `${gi.stats.gx}×${gi.stats.gy}×${gi.stats.gz} (${gi.stats.probeCount.toLocaleString()})`;

  // ------------------------------------------------------------------
  // Stream & Decompress ALL 5 Lands' GLBs + ALL 5 Lands' Kit Props in Parallel
  // ------------------------------------------------------------------
  const gltfLoader = new GLTFLoader();
  let loadedSteps = 0;
  const totalSteps = LANDS.length + 1; // 5 GLBs + 1 combined kit batch
  let totalMeshes = 0;
  let totalTris = 0;
  let totalUpgradedMats = 0;
  const upgradedMatCache = new Map();

  const upgradeMaterialCached = (m) => {
    if (!m) return m;
    if (!upgradedMatCache.has(m)) {
      upgradedMatCache.set(m, gi.upgradeToNocturneMaterial(m, pbrLibrary));
      totalUpgradedMats++;
    }
    return upgradedMatCache.get(m);
  };

  setLoadProgress(0.24, 'Streaming 5 Golden Checkpoint lands & kit props…');

  const glbPromises = LANDS.map(async (land) => {
    try {
      const gltf = await loadGzippedGLB(land.glb, gltfLoader);
      const root = gltf.scene;
      root.name = `land_${land.id}`;

      root.traverse((obj) => {
        if (!obj.isMesh) return;
        totalMeshes++;
        const idx = obj.geometry.index;
        totalTris += idx ? idx.count / 3 : (obj.geometry.attributes.position?.count || 0) / 3;
        obj.castShadow = true;
        obj.receiveShadow = true;

        if (Array.isArray(obj.material)) {
          obj.material = obj.material.map(upgradeMaterialCached);
        } else if (obj.material) {
          obj.material = upgradeMaterialCached(obj.material);
        }
      });

      // Boost HDR emissive radiance on static GLB neon/windows/lamps/flames for crisp TSL Bloom
      upgradeEmissiveGLB(root);
      scene.add(root);
    } catch (err) {
      console.error(`Failed to load land ${land.id}:`, err);
    } finally {
      loadedSteps++;
      const pct = 0.24 + (loadedSteps / totalSteps) * 0.72;
      setLoadProgress(pct, `Loaded ${land.label} (${Math.min(loadedSteps, LANDS.length)}/${LANDS.length}) — upgrading TSL GI…`);
    }
  });

  const kitPromise = loadAllKits({
    scene,
    lands: LANDS,
    basePath: '../assets/kit/',
    upgradeMaterial: upgradeMaterialCached,
  })
    .then((kitRes) => {
      if (kitRes?.stats) {
        totalMeshes += kitRes.stats.meshes;
        totalTris += kitRes.stats.tris;
      }
      return kitRes;
    })
    .catch((err) => {
      console.warn('Kit prop loading failed:', err);
      return null;
    })
    .finally(() => {
      loadedSteps++;
      const pct = 0.24 + (loadedSteps / totalSteps) * 0.72;
      setLoadProgress(pct, 'Instancing 5 lands of kit props, streetlamps & neon…');
    });

  await Promise.all([...glbPromises, kitPromise]);

  const statGeo = $('stat-geo');
  const statMats = $('stat-mats');
  if (statGeo) statGeo.textContent = `${totalMeshes} / ${(totalTris / 1000).toFixed(0)}k tris`;
  if (statMats) statMats.textContent = `${totalUpgradedMats} TSL`;

  // ------------------------------------------------------------------
  // Nocturne Third-Person Player & Controls + Teleport Bar
  // ------------------------------------------------------------------
  let activeLandId = LANDS[0].id;

  const updateHintText = (mode, view) => {
    const el = $('ctrl-hint');
    if (!el) return;
    if (mode === 'fly') {
      el.textContent = 'WASD Fly · Q/E Down/Up · Shift Boost · Drag or Click to Look · F Walk · G Graphics · 1–5 Lands';
    } else if (mode === 'orbit') {
      el.textContent = 'Left-Drag Orbit · Right-Drag Pan · Scroll Zoom · O Walk · G Graphics · 1–5 Lands';
    } else {
      const viewLabel = view === 'first' ? '1st' : '3rd';
      el.textContent = `WASD Walk · Shift Run · Space Jump · Drag/Click Look · V View (${viewLabel}) · F Fly · G Graphics · 1–5 Lands`;
    }
  };

  const camCtrl = createCameraController({
    camera,
    scene,
    domElement: renderer.domElement,
    sampleGroundHeight,
    lands: LANDS,
    onModeChange: (m) => updateHintText(m, camCtrl.getView()),
    onViewChange: (v) => updateHintText(camCtrl.getMode(), v),
  });

  function selectLand(landId) {
    const land = LANDS.find((l) => l.id === landId) || LANDS[0];
    activeLandId = land.id;
    camCtrl.teleportToLand(land);
    document.querySelectorAll('.land-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.land === activeLandId);
    });
  }

  // Prevent UI clicks from triggering canvas pointer lock
  const stopProp = (e) => e.stopPropagation();
  for (const id of ['gfx-wrap', 'bottom-dock']) {
    const el = $(id);
    if (!el) continue;
    el.addEventListener('pointerdown', stopProp);
    el.addEventListener('mousedown', stopProp);
    el.addEventListener('click', stopProp);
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

  // ------------------------------------------------------------------
  // Apples-to-Apples Top-Right "WebGPU Graphics ▾" Panel (collapsed by default)
  // ------------------------------------------------------------------
  const gfxWrap = $('gfx-wrap');
  const gfxBtn = $('gfx-toggle-btn');
  const gfxBody = $('gfx-panel-body');
  let gfxOpen = false;

  function setGfxOpen(next) {
    gfxOpen = typeof next === 'boolean' ? next : !gfxOpen;
    if (gfxBody) gfxBody.hidden = !gfxOpen;
    if (gfxWrap) gfxWrap.classList.toggle('open', gfxOpen);
    if (gfxBtn) gfxBtn.setAttribute('aria-expanded', gfxOpen ? 'true' : 'false');
    if (gfxOpen && document.pointerLockElement) {
      document.exitPointerLock?.();
    }
  }

  gfxBtn?.addEventListener('click', (e) => {
    e.stopPropagation();
    e.preventDefault();
    gfxBtn.blur();
    setGfxOpen();
  });

  // Graphics state & segmented button wiring
  const gfxState = {
    gi: 'full',
    lights: 'on',
    capsules: 'on',
    pbr: 'on',
    bloom: env.hasBloom ? 'on' : 'off',
    probes: 'off',
  };

  function applyGfxControl(key, val) {
    gfxState[key] = val;
    if (key === 'gi') {
      gi.uniforms.uGiGain.value = val === 'full' ? 1.15 : val === 'moody' ? 0.55 : 0.0;
    } else if (key === 'lights') {
      const on = val === 'on';
      gi.uniforms.uLampGain.value = on ? 1.0 : 0.0;
      lanternMesh.visible = on;
    } else if (key === 'capsules') {
      const on = val === 'on';
      gi.uniforms.uCapGain.value = on ? 1.0 : 0.0;
      capMesh.visible = on;
    } else if (key === 'pbr') {
      gi.uniforms.uPbrGain.value = val === 'on' ? 1.0 : 0.0;
    } else if (key === 'bloom') {
      env.setBloomEnabled(val === 'on');
    } else if (key === 'probes') {
      probeMesh.visible = val === 'on';
    }

    const seg = document.querySelector(`.nk-gfx-seg[data-control="${key}"]`);
    if (seg) {
      seg.querySelectorAll('.nk-gfx-opt').forEach((btn) => {
        const active = btn.dataset.val === val;
        btn.classList.toggle('on', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
    }
  }

  document.querySelectorAll('.nk-gfx-seg').forEach((seg) => {
    const key = seg.dataset.control;
    seg.querySelectorAll('.nk-gfx-opt').forEach((btn) => {
      btn.addEventListener('click', () => applyGfxControl(key, btn.dataset.val));
    });
  });

  // Sync initial UI state (e.g. if BloomNode was unavailable on a fallback backend)
  for (const [k, v] of Object.entries(gfxState)) {
    applyGfxControl(k, v);
  }

  // Keyboard shortcuts: 1-5 Lands, G Graphics panel, F Fly, O Orbit
  window.addEventListener('keydown', (e) => {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT' || e.target.tagName === 'TEXTAREA')) return;
    if (e.metaKey || e.ctrlKey) return;
    const idx = Number(e.key) - 1;
    if (idx >= 0 && idx < LANDS.length) {
      selectLand(LANDS[idx].id);
    } else if (e.code === 'KeyG') {
      setGfxOpen();
    } else if (e.code === 'KeyO') {
      camCtrl.setMode(camCtrl.getMode() === 'orbit' ? 'walk' : 'orbit');
    } else if (e.code === 'KeyF') {
      camCtrl.setMode(camCtrl.getMode() === 'fly' ? 'walk' : 'fly');
    } else if (e.code === 'Escape' && gfxOpen) {
      setGfxOpen(false);
    }
  });

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  // Spawn at Arrival in third-person looking down the lantern promenade
  selectLand('arrival');
  updateHintText(camCtrl.getMode(), camCtrl.getView());
  setLoadProgress(1.0, 'Ready!');
  setTimeout(() => $('load-overlay')?.classList.add('hidden'), 220);

  // ------------------------------------------------------------------
  // Frame Loop: Update Controls & Sky -> WebGPU Compute GI -> Render (with HDR Bloom)
  // ------------------------------------------------------------------
  const playerPosTmp = new THREE.Vector3();
  let frames = 0;
  let lastStat = performance.now();
  let lastFrame = performance.now();
  const t0 = performance.now();

  renderer.setAnimationLoop(() => {
    const now = performance.now();
    const dt = (now - lastFrame) * 0.001;
    lastFrame = now;
    const timeSec = (now - t0) * 0.001;

    gi.uniforms.uTime.value = timeSec;
    camCtrl.update(dt);
    env.update(timeSec, camera);

    // Sync player capsule proxy (index 0) to the actual third-person player avatar torso
    camCtrl.getPlayerPos(playerPosTmp);
    gi.uniforms.uPlayerPos.value.set(
      playerPosTmp.x,
      playerPosTmp.y + 0.9,
      playerPosTmp.z,
    );

    if (isWebGPU) {
      renderer.compute(gi.computes.computeLights);
      renderer.compute(gi.computes.computeCapsules);
      renderer.compute(gi.computes.computeGIProbes);
    }

    env.render();

    frames++;
    if (now - lastStat >= 450) {
      const fps = (frames * 1000) / (now - lastStat);
      if (hudSummary) {
        hudSummary.textContent = `${backendLabel} · ${hudAdapter} · ${Math.round(fps)} fps`;
      }
      frames = 0;
      lastStat = now;
    }
  });
}

// Wire fallback modal button before boot
$('btn-try-webgl2')?.addEventListener('click', () => boot({ forceFallback: true }));

boot();
