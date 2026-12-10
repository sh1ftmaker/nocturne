// Perpetual twilight: gradient sky with stars, moon and clouds, the environment map used for every
// reflection, and the far silhouettes beyond the park wall. (Lights: core/lighting.js.)
import * as THREE from 'three';
import { MOON_DIR } from '../core/lighting.js';

export { MOON_DIR };

const vert = /* glsl */`
varying vec3 vDir;
void main() {
  vDir = position;
  vec4 p = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0);
  gl_Position = p.xyww;
}`;

const frag = /* glsl */`
uniform float uTime;
uniform float uStars;
uniform vec3 uMoon;
varying vec3 vDir;

float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise2(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash(vec3(i, 1.0)), b = hash(vec3(i + vec2(1, 0), 1.0));
  float c = hash(vec3(i + vec2(0, 1), 1.0)), d = hash(vec3(i + vec2(1, 1), 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float fbm(vec2 p) {
  float v = 0.0, a = 0.5;
  for (int i = 0; i < 5; i++) { v += a * noise2(p); p = p * 2.03 + 17.1; a *= 0.5; }
  return v;
}

void main() {
  vec3 d = normalize(vDir);
  float h = max(d.y, 0.0);

  // gradient: warm rose horizon, violet middle, deep indigo zenith
  vec3 col = mix(vec3(0.52, 0.14, 0.33), vec3(0.14, 0.055, 0.28), smoothstep(0.0, 0.2, h));
  col = mix(col, vec3(0.036, 0.028, 0.165), smoothstep(0.14, 0.52, h));
  col = mix(col, vec3(0.007, 0.007, 0.052), smoothstep(0.48, 1.0, h));
  // afterglow in the west
  float west = max(0.0, dot(normalize(vec2(d.x, d.z) + 1e-5), vec2(-0.93, 0.36)));
  col += vec3(0.85, 0.30, 0.12) * pow(west, 3.0) * exp(-h * 9.0);

  // moon: a crescent with a soft halo
  float m = dot(d, uMoon);
  col += vec3(0.42, 0.34, 0.62) * (pow(max(m, 0.0), 320.0) * 0.4 + pow(max(m, 0.0), 40.0) * 0.07);
  vec3 side = normalize(cross(uMoon, vec3(0.0, 1.0, 0.0)));
  vec3 up = cross(side, uMoon);
  vec2 q = vec2(dot(d, side), dot(d, up)) / 0.036;
  float disc = m > 0.0 ? smoothstep(1.0, 0.94, length(q)) : 0.0;
  float bite = smoothstep(0.80, 0.90, length(q - vec2(0.46, 0.20)));
  float crater = 0.85 + 0.3 * fbm(q * 3.0);
  float moon = disc * bite;
  col = mix(col, vec3(2.6, 2.25, 1.9) * crater, moon);

  // stars
  if (uStars > 0.0 && d.y > 0.02) {
    vec3 s = d * 210.0;
    vec3 cell = floor(s);
    float r = hash(cell);
    if (r > 0.975) {
      vec3 jitter = vec3(hash(cell + 1.3), hash(cell + 2.7), hash(cell + 5.1)) * 0.6 + 0.2;
      float dist = length(fract(s) - jitter);
      float tw = 0.65 + 0.35 * sin(uTime * (1.0 + r * 5.0) + r * 90.0);
      float big = step(0.997, r);
      col += vec3(1.0, 0.92, 1.0) * smoothstep(0.34 + big * 0.2, 0.0, dist) * tw * (0.7 + big * 2.6)
             * smoothstep(0.05, 0.3, d.y) * (1.0 - disc) * uStars;
    }
  }

  // drifting clouds, lit rose from below
  if (d.y > 0.0) {
    vec2 uv = d.xz / (d.y + 0.16) * 1.35 + vec2(uTime * 0.006, uTime * 0.002);
    float n = fbm(uv + fbm(uv * 0.7) * 0.9);
    float cover = smoothstep(0.50, 0.80, n) * smoothstep(0.015, 0.14, d.y) * (1.0 - smoothstep(0.5, 0.85, d.y));
    float lit = smoothstep(0.52, 0.78, fbm(uv * 1.9 + 3.0));
    vec3 cloud = mix(vec3(0.075, 0.04, 0.16), vec3(0.62, 0.23, 0.40), lit * (1.0 - h * 1.3));
    cloud += vec3(0.5, 0.42, 0.7) * pow(max(m, 0.0), 12.0) * 0.35;
    col = mix(col, cloud, cover * 0.85 * (1.0 - moon * 0.8));
  }

  // below the horizon (only the environment map really sees this)
  col = mix(col, vec3(0.045, 0.022, 0.06), smoothstep(0.0, -0.12, d.y));

  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

function skyMaterial(stars) {
  return new THREE.ShaderMaterial({
    vertexShader: vert,
    fragmentShader: frag,
    uniforms: { uTime: { value: 0 }, uStars: { value: stars }, uMoon: { value: MOON_DIR } },
    side: THREE.BackSide,
    depthWrite: false,
  });
}

function buildEnvironment(renderer) {
  const env = new THREE.Scene();
  env.add(new THREE.Mesh(new THREE.SphereGeometry(80, 48, 24), skyMaterial(0)));
  const blob = (color, power, az, el, r) => {
    const m = new THREE.Mesh(
      new THREE.SphereGeometry(r, 12, 8),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power) }),
    );
    m.position.set(Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az)).multiplyScalar(40);
    env.add(m);
  };
  // lanterns and neon all round, so wet stone and gold have something warm to mirror
  for (let i = 0; i < 26; i++) {
    const az = i * 2.399, el = 0.03 + ((i * 7) % 11) * 0.018;
    const kind = i % 5;
    blob(kind === 3 ? '#ff3fa4' : kind === 4 ? '#8b5cff' : '#ffb45a', kind > 2 ? 5 : 7, az, el, 0.7 + (i % 3) * 0.35);
  }
  blob('#ffd9a8', 3, 1.2, 0.5, 6);
  blob('#b9a0ff', 2, -2.0, 0.9, 9);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const rt = pmrem.fromScene(env, 0.02, 0.1, 200);
  pmrem.dispose();
  return rt.texture;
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

let sky, material, ctxRef;

export default {
  id: 'sky',
  async init(ctx) {
    ctxRef = ctx;
    const { scene, renderer } = ctx;
    material = skyMaterial(1);
    sky = new THREE.Mesh(new THREE.SphereGeometry(100, 48, 24), material);
    sky.frustumCulled = false;
    // drawn after the scenery, at the far plane, so only the visible part of the sky is shaded
    sky.renderOrder = 1000;
    scene.add(sky);
    scene.background = null;

    scene.environment = buildEnvironment(renderer);
    scene.environmentIntensity = 0.55;
    // Fog is applied in post.js (height fog tinted by nearby lights); the hemisphere, moon and dusk lights
    // belong to core/lighting.js.

    const far = skyline(560, 130, '#2c1a52', 11, 500);
    const near = skyline(420, 70, '#180f30', 23, 900);
    far.renderOrder = -9;
    near.renderOrder = -8;
    scene.add(far, near);

    // dark country beyond the wall; zone 'hub' draws the real ground just above it
    const outer = new THREE.Mesh(
      new THREE.CircleGeometry(620, 64),
      new THREE.MeshLambertMaterial({ color: 0x17102a }),
    );
    outer.rotation.x = -Math.PI / 2;
    outer.position.y = -14; // below the sunken lagoon; each land banks its own edge of the park up from it
    outer.name = 'outer_ground';
    scene.add(outer);

    // if the hub (which owns the ground) is missing, stand in a plain cobbled floor
    if (!ctx.world.zoneRoots.hub) {
      const floor = new THREE.Mesh(
        new THREE.PlaneGeometry(336, 283).rotateX(-Math.PI / 2),
        new THREE.MeshStandardMaterial({ name: 'cobble' }),
      );
      floor.position.set(0, -0.01, 23.5);
      const uv = floor.geometry.attributes.uv, p = floor.geometry.attributes.position;
      for (let i = 0; i < uv.count; i++) uv.setXY(i, p.getX(i), -p.getZ(i));
      floor.name = 'fallback_ground';
      scene.add(floor);
      ctx.fallbackGround = floor;
    }
  },
  update(dt, t) {
    if (material) material.uniforms.uTime.value = t;
    if (sky && ctxRef) sky.position.set(0, 0, 0);
  },
};
