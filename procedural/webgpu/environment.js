// Nocturne WebGPU + TSL Environment:
// Perpetual twilight sky dome, twinkling starfield, full moon at MOON_DIR,
// nocturnal lighting rig, procedural PMREM reflections, and TSL HDR Bloom post-processing.
import * as THREE from 'three/webgpu';
import {
  Fn, uniform, positionLocal, vertexColor, pass,
  float, vec2, vec3,
  clamp, max, dot, length, mix, smoothstep, sin, cos, exp, pow, normalize, acos,
} from 'three/tsl';

// Exact Nocturne moon direction (matches procedural/src/core/lighting.js)
export const MOON_DIR = new THREE.Vector3(0.34, 0.46, -0.82).normalize();

/**
 * Build a TSL procedural twilight sky material (works on both WebGPU & WebGL2 fallback).
 * Matches Nocturne's deep indigo-violet zenith (#150e2e) -> magenta-plum horizon (#482356)
 * -> warm rose-amber western afterglow + glowing full moon disc at MOON_DIR.
 */
function createTwilightSkyMaterial({ uTime, showMoon = true, showClouds = true } = {}) {
  const moonDir = MOON_DIR.clone().normalize();
  // Orthonormal basis around MOON_DIR for moon disc surface detail
  const moonSide = new THREE.Vector3().crossVectors(moonDir, new THREE.Vector3(0, 1, 0)).normalize();
  const moonUp = new THREE.Vector3().crossVectors(moonSide, moonDir).normalize();

  const uMoonDir = uniform(moonDir);
  const uMoonSide = uniform(moonSide);
  const uMoonUp = uniform(moonUp);

  // Convert Nocturne sRGB palette stops to linear for physically-correct HDR rendering
  const cZenith = new THREE.Color('#150e2e');
  const cMid = new THREE.Color('#281446');
  const cHorizon = new THREE.Color('#482356');
  const cRoseGlow = new THREE.Color('#7a2952');
  const cGroundBounce = new THREE.Color('#2a1f3d');

  const uZenith = uniform(cZenith);
  const uMid = uniform(cMid);
  const uHorizon = uniform(cHorizon);
  const uRoseGlow = uniform(cRoseGlow);
  const uGroundBounce = uniform(cGroundBounce);

  const skyColorNode = Fn(() => {
    const d = normalize(positionLocal);
    const h = max(d.y, float(0.0));

    // Twilight vertical gradient: warm rose-plum horizon -> violet mid -> deep indigo zenith
    const baseHoriz = mix(uRoseGlow, uHorizon, smoothstep(float(0.0), float(0.11), h));
    const midMix = mix(baseHoriz, uMid, smoothstep(float(0.08), float(0.34), h));
    const col = mix(midMix, uZenith, smoothstep(float(0.30), float(0.88), h)).toVar();

    // Warm sunset afterglow low in the west (matches sky.js)
    const horizLen = max(length(vec2(d.x, d.z)), float(0.0001));
    const horizDir = vec2(d.x, d.z).div(horizLen);
    const west = max(float(0.0), dot(horizDir, vec2(-0.93, 0.36)));
    const afterglow = vec3(0.82, 0.28, 0.14).mul(pow(west, float(3.0))).mul(exp(h.negate().mul(8.5)));
    col.addAssign(afterglow);

    // Subtle warm horizon mist band so the skyline reads clearly
    const horizonMist = vec3(0.28, 0.14, 0.34).mul(exp(h.negate().mul(14.0))).mul(0.55);
    col.addAssign(horizonMist);

    // Full moon disc + wide lavender atmospheric halo at MOON_DIR
    const mDot = dot(d, uMoonDir);
    const ang = acos(clamp(mDot, float(-1.0), float(1.0)));
    const mr = float(0.072); // crisp full moon angular radius

    const haloWide = exp(ang.mul(ang).negate().div(mr.mul(mr).mul(6.5))).mul(0.55);
    const haloSoft = exp(ang.negate().div(mr.mul(5.0))).mul(0.22);
    const haloSky = exp(ang.negate().div(float(0.95))).mul(0.06);
    col.addAssign(vec3(0.78, 0.56, 0.90).mul(haloWide.add(haloSoft).add(haloSky)));

    if (showMoon) {
      const qx = dot(d, uMoonSide).div(mr);
      const qy = dot(d, uMoonUp).div(mr);
      const qr = length(vec2(qx, qy));
      const discMask = smoothstep(float(1.0), float(0.955), qr).mul(smoothstep(float(0.0), float(0.1), mDot));

      // Gentle procedural lunar maria shading (rose-warm full moon)
      const sea1 = sin(qx.mul(3.1).add(0.9)).mul(cos(qy.mul(2.7).sub(0.5)));
      const sea2 = sin(qx.mul(6.4).sub(qy.mul(5.2)).add(1.7)).mul(0.5);
      const maria = smoothstep(float(-0.2), float(0.85), sea1.mul(0.65).add(sea2.mul(0.35)));
      const limb = mix(float(1.0), float(0.76), qr.mul(qr).mul(qr));

      const moonFace = mix(vec3(1.05, 0.95, 0.98), vec3(0.76, 0.64, 0.80), maria.mul(0.55))
        .mul(limb)
        .mul(1.55); // HDR > 1.0 so the moon blooms gently

      col.assign(mix(col, moonFace, discMask));
    }

    // Drifting twilight cloud wisps lit rose from below
    if (showClouds) {
      const cloudUv = vec2(d.x, d.z).div(h.add(0.18)).mul(1.15);
      const drift = vec2(uTime.mul(0.008), uTime.mul(0.003));
      const p = cloudUv.add(drift);
      const w1 = sin(p.x.mul(1.7).add(sin(p.y.mul(1.3)))).mul(0.5).add(0.5);
      const w2 = cos(p.y.mul(2.4).sub(p.x.mul(1.1)).add(w1.mul(1.4))).mul(0.5).add(0.5);
      const w3 = sin(p.x.mul(4.1).add(p.y.mul(3.7))).mul(0.5).add(0.5);
      const density = w1.mul(0.45).add(w2.mul(0.38)).add(w3.mul(0.17));
      const cover = smoothstep(float(0.56), float(0.86), density)
        .mul(smoothstep(float(0.02), float(0.15), d.y))
        .mul(float(1.0).sub(smoothstep(float(0.48), float(0.85), d.y)));

      const cloudLit = smoothstep(float(0.42), float(0.82), w2);
      const cloudCol = mix(vec3(0.08, 0.045, 0.17), vec3(0.58, 0.24, 0.42), cloudLit.mul(float(1.0).sub(h.mul(1.15))))
        .add(vec3(0.65, 0.48, 0.78).mul(pow(max(mDot, float(0.0)), float(8.0))).mul(0.42));
      col.assign(mix(col, cloudCol, cover.mul(0.65)));
    }

    // Below horizon: warm purple ground bounce (primarily visible in PMREM reflections)
    col.assign(mix(col, uGroundBounce, smoothstep(float(0.0), float(-0.14), d.y)));

    return col;
  })();

  const mat = new THREE.MeshBasicNodeMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
  });
  mat.colorNode = skyColorNode;
  return mat;
}

/**
 * Create twinkling nocturnal starfield points on the upper sky hemisphere.
 */
function createStarfield(uTime, count = 1800) {
  const positions = new Float32Array(count * 3);
  const colors = new Float32Array(count * 3);

  // Deterministic PRNG so the night sky is consistent across loads
  let seed = 4219;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };

  const c = new THREE.Color();
  for (let i = 0; i < count; i++) {
    const theta = rand() * Math.PI * 2;
    const u = 0.07 + Math.pow(rand(), 0.75) * 0.93; // bias slightly above horizon
    const phi = Math.acos(u);
    const r = 365 + rand() * 30;

    const x = r * Math.sin(phi) * Math.cos(theta);
    const y = r * Math.cos(phi);
    const z = r * Math.sin(phi) * Math.sin(theta);

    positions[i * 3 + 0] = x;
    positions[i * 3 + 1] = y;
    positions[i * 3 + 2] = z;

    // Subtle warm-gold, pale-lavender, and blue-white star tints
    const tint = rand();
    const bright = rand() > 0.93 ? 1.45 : 0.65 + rand() * 0.55;
    if (tint < 0.25) c.setRGB(1.0 * bright, 0.88 * bright, 0.76 * bright);
    else if (tint < 0.65) c.setRGB(0.88 * bright, 0.92 * bright, 1.0 * bright);
    else c.setRGB(0.96 * bright, 0.86 * bright, 1.0 * bright);

    colors[i * 3 + 0] = c.r;
    colors[i * 3 + 1] = c.g;
    colors[i * 3 + 2] = c.b;
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const mat = new THREE.PointsNodeMaterial({
    size: 2.1,
    sizeAttenuation: true,
    transparent: true,
    depthWrite: false,
    fog: false,
    blending: THREE.AdditiveBlending,
    vertexColors: true,
  });

  // Per-star GPU twinkle driven by position hash + uTime
  const phase = positionLocal.x.mul(0.13).add(positionLocal.y.mul(0.29)).add(positionLocal.z.mul(0.19));
  const twinkle = sin(uTime.mul(2.1).add(phase)).mul(0.32).add(0.68);
  mat.colorNode = vertexColor().xyz.mul(twinkle);

  const points = new THREE.Points(geo, mat);
  points.name = 'nocturne_starfield';
  points.frustumCulled = false;
  points.renderOrder = -1;
  return points;
}

/**
 * Build a procedural PMREM environment map from Nocturne's twilight sky + warm streetlamp
 * and neon bounce orbs so wet cobblestones & metallic trims get rich, bright reflections.
 */
function buildProceduralPMREM(renderer, uTime) {
  try {
    const envScene = new THREE.Scene();
    const envSkyMat = createTwilightSkyMaterial({ uTime, showMoon: true, showClouds: false });
    const envSky = new THREE.Mesh(new THREE.SphereGeometry(80, 32, 18), envSkyMat);
    envScene.add(envSky);

    const blobGeo = new THREE.SphereGeometry(1, 10, 8);
    const addBlob = (hex, power, az, el, radius) => {
      const col = new THREE.Color(hex).multiplyScalar(power);
      const mat = new THREE.MeshBasicNodeMaterial();
      mat.colorNode = vec3(col.r, col.g, col.b);
      const m = new THREE.Mesh(blobGeo, mat);
      m.scale.setScalar(radius);
      m.position.set(
        Math.cos(el) * Math.sin(az),
        Math.sin(el),
        Math.cos(el) * Math.cos(az),
      ).multiplyScalar(42);
      envScene.add(m);
    };

    // Streetlamps & neon bounce around the horizon (matches sky.js buildEnvironment)
    for (let i = 0; i < 26; i++) {
      const az = i * 2.39996;
      const el = 0.04 + ((i * 7) % 11) * 0.02;
      const kind = i % 5;
      const hex = kind === 3 ? '#ff3fa4' : kind === 4 ? '#38d6ff' : '#ffb864';
      const power = kind > 2 ? 4.5 : 6.5;
      addBlob(hex, power, az, el, 0.8 + (i % 3) * 0.35);
    }
    // Broad warm + violet sky fill lobes
    addBlob('#ffd9a8', 2.8, 1.2, 0.45, 6.5);
    addBlob('#b9a0ff', 2.2, -2.0, 0.85, 9.0);

    const pmrem = new THREE.PMREMGenerator(renderer);
    const envRT = pmrem.fromScene(envScene, 0.02, 0.1, 200);
    pmrem.dispose();

    // Clean up temporary envScene resources
    envSky.geometry.dispose();
    envSkyMat.dispose();
    blobGeo.dispose();

    return envRT;
  } catch (err) {
    console.warn('[environment] Procedural PMREM skipped:', err);
    return null;
  }
}

/**
 * Configure Nocturne's twilight sky, lighting rig, PMREM environment, and TSL HDR Bloom.
 */
export async function setupEnvironment({
  renderer,
  scene,
  camera,
  enableBloom = true,
  bloomThreshold = 0.85,
  bloomStrength = 0.48,
  bloomRadius = 0.55,
  exposure = 1.35,
} = {}) {
  const uTime = uniform(0);

  // 1. Tone mapping & shadow map configuration
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = exposure;
  if (renderer.shadowMap) {
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  }

  // 2. Scene twilight background & exponential purple-indigo night fog
  scene.background = new THREE.Color(0x150e2e);
  scene.fog = new THREE.FogExp2(0x1b1230, 0.0042);

  // 3. Twilight Sky Dome (follows camera position in update())
  const skyGeo = new THREE.SphereGeometry(420, 48, 28);
  const skyMat = createTwilightSkyMaterial({ uTime, showMoon: true, showClouds: true });
  const skyDome = new THREE.Mesh(skyGeo, skyMat);
  skyDome.name = 'nocturne_sky_dome';
  skyDome.frustumCulled = false;
  skyDome.renderOrder = -2;
  scene.add(skyDome);

  // 4. Twinkling Starfield Points
  const stars = createStarfield(uTime, 1800);
  scene.add(stars);

  // 5. Night Lighting Rig (never dark: twilight hemisphere + moon directional + soft dusk fill)
  const hemiLight = new THREE.HemisphereLight(0x6e5ea8, 0x2a1f3d, 1.35);
  hemiLight.name = 'nocturne_hemi_light';

  const moonLight = new THREE.DirectionalLight(0xc8d2ff, 1.25);
  moonLight.name = 'nocturne_moon_light';
  moonLight.position.copy(MOON_DIR).multiplyScalar(180);
  moonLight.target.position.set(0, 0, 0);
  moonLight.castShadow = true;
  moonLight.shadow.mapSize.set(2048, 2048);
  moonLight.shadow.camera.left = -125;
  moonLight.shadow.camera.right = 125;
  moonLight.shadow.camera.top = 125;
  moonLight.shadow.camera.bottom = -125;
  moonLight.shadow.camera.near = 10;
  moonLight.shadow.camera.far = 420;
  moonLight.shadow.bias = -0.0005;
  moonLight.shadow.normalBias = 0.08;

  // Subtle western afterglow fill to sculpt silhouettes
  const duskLight = new THREE.DirectionalLight(0xff8e6e, 0.30);
  duskLight.name = 'nocturne_dusk_light';
  duskLight.position.set(-60, 28, 52);

  scene.add(hemiLight, moonLight, moonLight.target, duskLight);

  // 6. Procedural PMREM Environment Map for wet cobblestone & metallic reflections
  const envRT = buildProceduralPMREM(renderer, uTime);
  if (envRT?.texture) {
    scene.environment = envRT.texture;
    scene.environmentIntensity = 0.72;
  }

  // 7. WebGPU TSL Post-Processing: HDR Bloom with safe fallback to renderer.render()
  let postProcessing = null;
  let bloomPass = null;
  let bloomActive = false;

  if (enableBloom && typeof THREE.PostProcessing === 'function') {
    try {
      const { bloom } = await import('three/addons/tsl/display/BloomNode.js');
      const pp = new THREE.PostProcessing(renderer);
      const scenePass = pass(scene, camera);
      const scenePassColor = scenePass.getTextureNode('output');
      // Three.js r175 signature: bloom(node, strength, radius, threshold)
      bloomPass = bloom(scenePassColor, bloomStrength, bloomRadius, bloomThreshold);
      pp.outputNode = scenePassColor.add(bloomPass);
      postProcessing = pp;
      bloomActive = true;
    } catch (err) {
      console.warn('[environment] TSL BloomNode unavailable, falling back to direct render:', err);
      postProcessing = null;
      bloomPass = null;
      bloomActive = false;
    }
  }

  let usePost = bloomActive;

  function update(timeSec, cam = camera) {
    uTime.value = timeSec;
    if (cam) {
      skyDome.position.copy(cam.position);
      stars.position.copy(cam.position);
    }
  }

  function render() {
    if (usePost && postProcessing) {
      try {
        postProcessing.render();
        return;
      } catch (err) {
        console.warn('[environment] PostProcessing render error, switching to direct render:', err);
        usePost = false;
      }
    }
    renderer.render(scene, camera);
  }

  function setBloomEnabled(enabled) {
    usePost = Boolean(enabled) && Boolean(postProcessing);
    if (bloomPass && bloomPass.strength) {
      bloomPass.strength.value = usePost ? bloomStrength : 0.0;
    }
  }

  function dispose() {
    scene.remove(skyDome, stars, hemiLight, moonLight, moonLight.target, duskLight);
    skyGeo.dispose();
    skyMat.dispose();
    stars.geometry.dispose();
    stars.material.dispose();
    if (envRT) envRT.dispose();
  }

  return {
    skyDome,
    stars,
    hemiLight,
    moonLight,
    duskLight,
    envMap: envRT?.texture || null,
    postProcessing,
    bloomPass,
    hasBloom: bloomActive,
    uniforms: { uTime },
    update,
    render,
    setBloomEnabled,
    dispose,
  };
}
