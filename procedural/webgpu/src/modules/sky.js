// Perpetual twilight: TSL gradient sky with twinkling starfield, warm full moon and clouds,
// the environment map used for reflections, and the far silhouettes beyond the park wall.
import * as THREE from 'three';
import {
  uniform, attribute, positionLocal,
  vec2, vec3, float,
  normalize, dot, cross, clamp, max, mix, smoothstep, sin, cos, pow, exp, acos,
} from 'three/tsl';
import { country } from '../core/country.js';
import { MOON_DIR } from '../core/lighting.js';

export { MOON_DIR };
export const SKY_MOON = new THREE.Vector3(
  Math.sin(0.15) * Math.cos(0.35),
  Math.sin(0.35),
  -Math.cos(0.15) * Math.cos(0.35),
).normalize();

const uTime = uniform(0);

function skyMaterial() {
  const mat = new THREE.MeshBasicNodeMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
  });

  const d = normalize(positionLocal);
  const h = max(d.y, float(0.0));

  // Exact Nocturne perpetual twilight palette: warm rose horizon -> violet mid -> deep indigo zenith
  let col = mix(vec3(0.52, 0.14, 0.33), vec3(0.14, 0.055, 0.28), smoothstep(0.0, 0.20, h));
  col = mix(col, vec3(0.036, 0.028, 0.165), smoothstep(0.14, 0.52, h));
  col = mix(col, vec3(0.007, 0.007, 0.052), smoothstep(0.48, 1.0, h));

  // Warm twilight afterglow along the western horizon
  const horizDir = normalize(vec2(d.x, d.z).add(vec2(1e-5, 1e-5)));
  const west = max(float(0.0), dot(horizDir, vec2(-0.93, 0.36)));
  col = col.add(vec3(0.85, 0.30, 0.12).mul(pow(west, float(3.0))).mul(exp(h.mul(-9.0))));

  // Subtle drifting twilight clouds lit rose-plum from below
  const cloudUv = vec2(d.x, d.z).div(h.add(0.22)).mul(1.4).add(vec2(uTime.mul(0.005), uTime.mul(0.0018)));
  const w1 = sin(cloudUv.x.mul(1.7).add(cos(cloudUv.y.mul(1.3)))).mul(0.5).add(0.5);
  const w2 = cos(cloudUv.x.mul(3.1).sub(cloudUv.y.mul(2.4)).add(w1.mul(1.6))).mul(0.5).add(0.5);
  const cloudN = w1.mul(0.55).add(w2.mul(0.45));
  const cloudMask = smoothstep(0.56, 0.86, cloudN)
    .mul(smoothstep(0.02, 0.16, d.y))
    .mul(float(1.0).sub(smoothstep(0.45, 0.82, d.y)))
    .mul(0.32);
  const cloudCol = mix(vec3(0.08, 0.04, 0.16), vec3(0.34, 0.14, 0.28), w2.mul(float(1.0).sub(h)));
  col = mix(col, cloudCol, cloudMask);

  // Huge warm full moon at SKY_MOON (low over the northern skyline, matching WebGL2)
  const moonDir = vec3(SKY_MOON.x, SKY_MOON.y, SKY_MOON.z);
  const mDot = clamp(dot(d, moonDir), -1.0, 1.0);
  const ang = acos(mDot);
  const mr = float(0.105);

  // Wide luminous violet-rose moon halo
  const halo1 = exp(ang.mul(ang).negate().div(mr.mul(mr).mul(5.0))).mul(0.50);
  const halo2 = exp(ang.negate().div(mr.mul(4.5))).mul(0.20);
  const halo3 = exp(ang.negate().div(float(0.9))).mul(0.05);
  col = col.add(vec3(0.80, 0.50, 0.86).mul(halo1.add(halo2).add(halo3)));

  // Moon surface tangent coordinates for subtle lunar seas
  const side = normalize(cross(moonDir, vec3(0.0, 1.0, 0.0)));
  const up = cross(side, moonDir);
  const qx = dot(d, side).div(mr);
  const qy = dot(d, up).div(mr);
  const maria1 = sin(qx.mul(3.6).add(1.2)).mul(cos(qy.mul(3.1).sub(0.5))).mul(0.5).add(0.5);
  const maria2 = sin(qx.mul(6.8).sub(qy.mul(5.2)).add(2.3)).mul(0.5).add(0.5);
  const seas = smoothstep(0.35, 0.72, maria1.mul(0.65).add(maria2.mul(0.35)));
  const rNorm = clamp(ang.div(mr), 0.0, 1.0);
  const limb = mix(float(1.0), float(0.70), rNorm.mul(rNorm).mul(rNorm));
  const moonFace = mix(vec3(1.0, 0.90, 0.95), vec3(0.72, 0.56, 0.78), seas.mul(0.45)).mul(limb).mul(1.15);
  const disc = smoothstep(mr, mr.mul(0.96), ang);
  col = mix(col, moonFace, disc);

  // Below horizon (for environment reflections)
  col = mix(col, vec3(0.008, 0.004, 0.016), smoothstep(0.0, -0.14, d.y));

  mat.colorNode = col;
  return mat;
}

function buildStars() {
  const count = 1400;
  const positions = new Float32Array(count * 3);
  const colors = new Float32Array(count * 3);
  const phases = new Float32Array(count * 2);

  let s = 48271;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const tmp = new THREE.Vector3();
  const palette = [
    [1.0, 0.96, 0.92],
    [0.92, 0.88, 1.0],
    [1.0, 0.88, 0.78],
    [0.84, 0.90, 1.0],
  ];

  let placed = 0;
  while (placed < count) {
    const u = rnd();
    const v = rnd();
    const theta = u * Math.PI * 2;
    const sinPhi = 0.05 + Math.pow(v, 0.75) * 0.95;
    const cosPhi = Math.sqrt(Math.max(0, 1 - sinPhi * sinPhi));
    tmp.set(Math.cos(theta) * cosPhi, sinPhi, Math.sin(theta) * cosPhi);

    // Keep stars clear of the moon disc
    if (tmp.dot(MOON_DIR) > Math.cos(0.09)) continue;

    const r = 440;
    positions[placed * 3] = tmp.x * r;
    positions[placed * 3 + 1] = tmp.y * r;
    positions[placed * 3 + 2] = tmp.z * r;

    const tint = palette[placed % palette.length];
    const bright = 0.35 + Math.pow(rnd(), 2.2) * 0.65;
    colors[placed * 3] = tint[0] * bright;
    colors[placed * 3 + 1] = tint[1] * bright;
    colors[placed * 3 + 2] = tint[2] * bright;

    phases[placed * 2] = rnd() * Math.PI * 2;
    phases[placed * 2 + 1] = 1.1 + rnd() * 2.8;
    placed++;
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geo.setAttribute('aPhase', new THREE.BufferAttribute(phases, 2));

  const mat = new THREE.PointsNodeMaterial({
    size: 2.2,
    sizeAttenuation: false,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    fog: false,
  });

  const aCol = attribute('color', 'vec3');
  const aPhase = attribute('aPhase', 'vec2');
  const tw = float(0.55).add(sin(uTime.mul(aPhase.y).add(aPhase.x)).mul(0.45));
  mat.colorNode = aCol.mul(tw);
  mat.opacityNode = tw.mul(0.92);

  const pts = new THREE.Points(geo, mat);
  pts.name = 'sky_stars';
  pts.frustumCulled = false;
  pts.renderOrder = -99;
  return pts;
}

function buildEnvironment(renderer) {
  try {
    const env = new THREE.Scene();
    env.add(new THREE.Mesh(new THREE.SphereGeometry(80, 32, 16), skyMaterial()));
    const blob = (color, power, az, el, r) => {
      const m = new THREE.Mesh(
        new THREE.SphereGeometry(r, 10, 6),
        new THREE.MeshBasicNodeMaterial({ color: new THREE.Color(color).multiplyScalar(power) }),
      );
      m.position.set(Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az)).multiplyScalar(40);
      env.add(m);
    };
    for (let i = 0; i < 26; i++) {
      const az = i * 2.399, el = 0.03 + ((i * 7) % 11) * 0.018;
      const kind = i % 5;
      blob(kind === 3 ? '#ff3fa4' : kind === 4 ? '#8b5cff' : '#ffb45a', kind > 2 ? 4 : 6, az, el, 0.7 + (i % 3) * 0.35);
    }
    blob('#ffd9a8', 2.5, 1.2, 0.5, 6);
    blob('#b9a0ff', 1.8, -2.0, 0.9, 9);
    const pmrem = new THREE.PMREMGenerator(renderer);
    const rt = pmrem.fromScene(env, 0.02, 0.1, 200);
    pmrem.dispose();
    return rt.texture;
  } catch (e) {
    console.warn('[sky] PMREM environment skipped:', e);
    return null;
  }
}

// Layered hill, spire and tree silhouettes with tiny lit windows, far outside the wall.
function skyline(radius, height, color, seed, windows) {
  const c = document.createElement('canvas');
  c.width = 2048;
  c.height = 256;
  const g = c.getContext('2d');
  let s = seed;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  g.fillStyle = color;
  g.beginPath();
  g.moveTo(0, 256);
  const phase = rnd() * 6;
  const ridge = (x) => {
    const a = (x / 2048) * Math.PI * 2;
    return 150 - Math.sin(a * 3 + phase) * 34 - Math.sin(a * 7 + phase * 2) * 18 - Math.sin(a * 17) * 7;
  };
  for (let x = 0; x <= 2048; x += 8) g.lineTo(x, ridge(x));
  g.lineTo(2048, 256);
  g.fill();
  for (let i = 0; i < 420; i++) {
    const x = rnd() * 2048, y = ridge(x) + 6, h = 8 + rnd() * 22, w = 3 + rnd() * 5;
    g.beginPath();
    g.moveTo(x - w, y);
    g.lineTo(x, y - h);
    g.lineTo(x + w, y);
    g.fill();
  }
  for (let i = 0; i < 16; i++) {
    const x = rnd() * 2048, y = ridge(x) + 4, w = 9 + rnd() * 12, h = 22 + rnd() * 36;
    g.fillRect(x - w / 2, y - h, w, h + 20);
    g.beginPath();
    g.moveTo(x - w * 0.75, y - h);
    g.lineTo(x, y - h - 26 - rnd() * 20);
    g.lineTo(x + w * 0.75, y - h);
    g.fill();
  }
  for (let i = 0; i < windows; i++) {
    const x = rnd() * 2048, y = ridge(x) + 4 + rnd() * 70;
    g.fillStyle = rnd() > 0.8 ? '#ff7ac0' : '#ffc470';
    g.globalAlpha = 0.45 + rnd() * 0.55;
    g.fillRect(x, y, 2, 2.5);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  const m = new THREE.Mesh(
    new THREE.CylinderGeometry(radius, radius, height, 72, 1, true),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, side: THREE.BackSide, depthWrite: false, fog: false }),
  );
  m.position.y = height / 2 - 8;
  return m;
}

let sky, stars, ctxRef;

export default {
  id: 'sky',
  async init(ctx) {
    ctxRef = ctx;
    const { scene, renderer } = ctx;

    sky = new THREE.Mesh(new THREE.SphereGeometry(480, 48, 24), skyMaterial());
    sky.name = 'sky_dome';
    sky.frustumCulled = false;
    sky.renderOrder = -100;
    scene.add(sky);
    scene.background = null;

    stars = buildStars();
    scene.add(stars);

    const envTex = buildEnvironment(renderer);
    if (envTex) {
      scene.environment = envTex;
      scene.environmentIntensity = 0.55;
    }

    const far = skyline(560, 130, '#2c1a52', 11, 500);
    const near = skyline(420, 70, '#180f30', 23, 900);
    far.renderOrder = -9;
    near.renderOrder = -8;
    scene.add(far, near);

    const outer = new THREE.Mesh(
      new THREE.CircleGeometry(620, 64),
      new THREE.MeshLambertMaterial({ color: 0x17102a }),
    );
    outer.rotation.x = -Math.PI / 2;
    outer.position.y = -14;
    outer.name = 'outer_ground';
    scene.add(outer);
    country(scene, [-190, 194, -174, 176]);
  },
  update(dt, t) {
    uTime.value = Number.isFinite(t) ? t : performance.now() / 1000;
    if (ctxRef?.camera) {
      if (sky) sky.position.copy(ctxRef.camera.position);
      if (stars) stars.position.copy(ctxRef.camera.position);
    }
  },
};
