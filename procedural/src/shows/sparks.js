// GPU sparks: one ring buffer of points animated entirely in the vertex shader. Particles may be
// written with a start time in the future, so a whole firework (trail, burst, crackle) is
// uploaded once at launch. Also drives water jets and the lit-up sky.
import * as THREE from 'three';
import { TAU, rand, pick, v3, heartPoint, safe } from '../rides/kit.js';

const CAPACITY = 60000;

const vertex = /* glsl */`
uniform float uTime;
uniform float uScale;
attribute vec3 aVel;
attribute vec3 aColor;
attribute vec4 aLife;      // start, duration, drag, gravity
attribute vec2 aLook;      // size, twinkle
varying vec3 vColor;
varying float vAlpha;
void main() {
  float a = uTime - aLife.x;
  if (a < 0.0 || a > aLife.y) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    gl_PointSize = 0.0;
    vAlpha = 0.0;
    vColor = vec3(0.0);
    return;
  }
  float u = a / max(aLife.y, 0.001);
  float k = max(aLife.z, 0.01);
  float e = (1.0 - exp(-k * a)) / k;
  vec3 p = position + aVel * e;
  p.y -= aLife.w * (a - e) / k;
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mv;
  float tw = 1.0;
  if (aLook.y > 0.0 && u > 0.4) {
    tw = 2.2 * step(0.55, fract(sin(dot(aVel.xz, vec2(12.9898, 78.233)) + floor(uTime * 17.0) * 7.31) * 4375.85));
  }
  vAlpha = (1.0 - u * u) * tw;
  vColor = mix(vec3(2.4, 2.2, 1.9), aColor, smoothstep(0.0, 0.16, u));
  gl_PointSize = clamp(aLook.x * (1.0 - 0.45 * u) * uScale / max(-mv.z, 0.1), 0.0, 72.0);
}`;

const fragment = /* glsl */`
varying vec3 vColor;
varying float vAlpha;
void main() {
  float d = length(gl_PointCoord - 0.5) * 2.0;
  if (d > 1.0) discard;
  float f = pow(1.0 - d, 1.4);
  gl_FragColor = vec4(vColor * f * vAlpha, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export const FW_COLORS = [0xffc24a, 0xff2e9e, 0x9d5cff, 0x22e0ff, 0xff6a5a, 0xfff0c8];
const GOLD = 0xffc24a, MAGENTA = 0xff2e9e;

const _c = new THREE.Color();
const _size = new THREE.Vector2();

function onSphere() {
  const z = rand(-1, 1), a = rand(0, TAU), r = Math.sqrt(1 - z * z);
  return v3(r * Math.cos(a), z, r * Math.sin(a));
}

export class Sparks {
  constructor(ctx) {
    this.ctx = ctx;
    this.time = 0;
    this.cursor = 0;
    this.dirtyFrom = 0;
    this.dirty = 0;
    this.aliveUntil = 0;
    this.queue = [];
    this.flash = new THREE.Color(0, 0, 0);

    const geo = new THREE.BufferGeometry();
    const attr = (name, size) => {
      const a = new THREE.BufferAttribute(new Float32Array(CAPACITY * size), size);
      a.setUsage(THREE.DynamicDrawUsage);
      geo.setAttribute(name, a);
      return a;
    };
    this.a = { pos: attr('position', 3), vel: attr('aVel', 3), color: attr('aColor', 3), life: attr('aLife', 4), look: attr('aLook', 2) };
    for (let i = 0; i < CAPACITY; i++) this.a.life.array[i * 4] = -1000;
    this.uniforms = { uTime: { value: 0 }, uScale: { value: 600 } };
    this.points = new THREE.Points(geo, new THREE.ShaderMaterial({
      uniforms: this.uniforms, vertexShader: vertex, fragmentShader: fragment,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
    }));
    this.points.frustumCulled = false;
    this.points.visible = false;
    this.points.renderOrder = 8;
    ctx.scene.add(this.points);

    // sky glow around the whole park
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(900, 24, 16), new THREE.ShaderMaterial({
      uniforms: { uColor: { value: this.flash }, uOver: { value: new THREE.Vector3(0, 0.33, -0.94) } },
      vertexShader: 'varying vec3 vDir; void main() { vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform vec3 uColor; uniform vec3 uOver; varying vec3 vDir;
        void main() {
          float there = pow(max(0.0, dot(vDir, uOver)), 3.0);
          float low = 1.0 - clamp(vDir.y, 0.0, 1.0);
          gl_FragColor = vec4(uColor * (0.06 + 0.5 * there + 0.1 * low * low), 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
      side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
    }));
    this.sky.frustumCulled = false;
    this.sky.visible = false;
    ctx.scene.add(this.sky);
    this.over = null; // the sky lights up brightest over this place (skyOver)
    // added once so materials compile with it from the start
    this.light = new THREE.HemisphereLight(0xffffff, 0x442255, 0);
    ctx.scene.add(this.light);
  }

  emit(p, vel, start, life, drag, gravity, color, size, twinkle = 0) {
    const i = this.cursor;
    const { a } = this;
    a.pos.array.set([p.x, p.y, p.z], i * 3);
    a.vel.array.set([vel.x, vel.y, vel.z], i * 3);
    _c.set(color).multiplyScalar(1.7);
    a.color.array.set([_c.r, _c.g, _c.b], i * 3);
    a.life.array.set([start, life, drag, gravity], i * 4);
    a.look.array.set([size, twinkle], i * 2);
    if (!this.dirty) this.dirtyFrom = i;
    this.dirty += 1;
    this.cursor = (i + 1) % CAPACITY;
    if (start + life > this.aliveUntil) this.aliveUntil = start + life;
  }

  flush() {
    if (!this.dirty) return;
    for (const attr of Object.values(this.a)) {
      attr.clearUpdateRanges();
      if (this.dirtyFrom + this.dirty <= CAPACITY) attr.addUpdateRange(this.dirtyFrom * attr.itemSize, this.dirty * attr.itemSize);
      attr.needsUpdate = true;
    }
    this.dirty = 0;
  }

  at(time, fn) { this.queue.push({ time, fn }); }

  /** Where the sky glow of the bursts is centred (the fireworks' stage); seen from wherever the camera is. */
  skyOver(pos) { this.over = pos ? pos.clone() : null; }

  sfx(name, pos, volume = 1) { safe('sfx', () => this.ctx.audio.sfx(name, { pos, volume })); }

  glow(color, strength) {
    _c.set(color).multiplyScalar(strength);
    this.flash.add(_c);
  }

  // ------------------------------------------------------------ effects

  /** Upward jet (stage fountains, lagoon water, gold sparkle). */
  fountain(pos, color, { count = 60, power = 8, spread = 1.4, size = 0.22, spanSeconds = 1, gravity = 9, life = 1.4 } = {}) {
    const vel = v3();
    for (let i = 0; i < count; i++) {
      vel.set(rand(-spread, spread), power * rand(0.75, 1.05), rand(-spread, spread));
      this.emit(pos, vel, this.time + (i / count) * spanSeconds, life * rand(0.7, 1.2), 0.9, gravity, color, size * rand(0.6, 1.3));
    }
  }

  puff(pos, color, count = 40, speed = 3, size = 0.5) {
    for (let i = 0; i < count; i++) {
      this.emit(pos, onSphere().multiplyScalar(speed * rand(0.3, 1)), this.time, rand(0.6, 1.6), 2.2, -0.6, color, size * rand(0.5, 1.5));
    }
  }

  burst(kind, p, color, color2, t) {
    const add = (vel, life, drag, grav, c, size, tw = 0, delay = 0) => this.emit(p, vel, t + delay, life, drag, grav, c, size, tw);
    switch (kind) {
      case 'ring': {
        const u = onSphere();
        u.y *= 0.35;
        u.normalize();
        const w = v3().crossVectors(u, v3(0, 1, 0)).normalize();
        const n = v3().crossVectors(u, w).normalize();
        for (let i = 0; i < 170; i++) {
          const a = (i / 170) * TAU;
          add(w.clone().multiplyScalar(Math.cos(a) * 34).addScaledVector(n, Math.sin(a) * 34), rand(1.9, 2.4), 1.7, 3, color, 1.1);
        }
        for (let i = 0; i < 140; i++) add(onSphere().multiplyScalar(rand(4, 14)), rand(1.2, 2), 1.7, 3, color2, 0.8, 1);
        break;
      }
      case 'heart': {
        for (let i = 0; i < 260; i++) {
          const [x, y] = heartPoint((i / 260) * TAU, 30);
          const k = i % 2 ? 1 : 0.94;
          add(v3(x * k + rand(-0.6, 0.6), y * k + rand(-0.6, 0.6), rand(-1, 1)), rand(2.6, 3), 1.8, 1.6, i % 7 ? color : 0xfff0c8, 1.25);
        }
        break;
      }
      case 'willow': {
        for (let i = 0; i < 150; i++) {
          const dir = onSphere().multiplyScalar(rand(18, 26));
          for (let k = 0; k < 6; k++) add(dir, 3.8 - k * 0.15, 1.25, 4.2, GOLD, 0.75 - k * 0.08, k === 0 ? 1 : 0, k * 0.07);
        }
        break;
      }
      case 'palm': {
        for (let i = 0; i < 11; i++) {
          const a = (i / 11) * TAU;
          const dir = v3(Math.cos(a) * 20, rand(8, 16), Math.sin(a) * 20);
          for (let k = 0; k < 18; k++) add(dir.clone().multiplyScalar(1 - k * 0.012), 2.4, 1.3, 7, k < 9 ? color : color2, 1.2 - k * 0.04, 0, k * 0.035);
        }
        break;
      }
      case 'crackle': {
        for (let i = 0; i < 420; i++) add(onSphere().multiplyScalar(rand(8, 32)), rand(1.4, 2.8), 2, 3.5, i % 2 ? color : 0xfff0c8, 0.8, 1);
        break;
      }
      default: { // peony with a coloured heart
        for (let i = 0; i < 380; i++) add(onSphere().multiplyScalar(rand(27, 31)), rand(1.8, 2.6), 1.65, 3.2, color, 1.15);
        for (let i = 0; i < 160; i++) add(onSphere().multiplyScalar(rand(11, 15)), rand(1.6, 2.2), 1.65, 3, color2, 1);
      }
    }
  }

  /** A shell: rising comet, then the burst. */
  shell(from, to, kind = pick(['peony', 'peony', 'ring', 'willow', 'palm', 'crackle']), color = pick(FW_COLORS), color2 = pick(FW_COLORS)) {
    const flight = rand(1.35, 1.75);
    const t0 = this.time;
    const p = v3();
    const jitter = v3();
    for (let i = 0; i < 46; i++) {
      const k = i / 46;
      p.lerpVectors(from, to, 1 - (1 - k) * (1 - k));
      for (let j = 0; j < 2; j++) {
        jitter.set(rand(-0.8, 0.8), rand(-2.5, 0), rand(-0.8, 0.8));
        this.emit(p, jitter, t0 + k * flight, rand(0.35, 0.8), 1.5, 3, j ? GOLD : color, j ? 0.55 : 0.9);
      }
    }
    this.burst(kind, to, color, color2, t0 + flight);
    this.sfx('firework_launch', from, 0.7);
    this.at(t0 + flight, () => {
      this.glow(color, 0.13);
      this.sfx('firework_burst', to, rand(0.8, 1.1));
      if (kind === 'crackle' || kind === 'willow') this.sfx('crackle', to, 0.8);
    });
  }

  /** Spell a word in the sky, facing south. */
  writeSky(text, center, width) {
    const c = document.createElement('canvas');
    c.width = 640;
    c.height = 128;
    const g = c.getContext('2d');
    g.font = '104px Didot, Cochin, Baskerville, Georgia, serif';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillStyle = '#fff';
    g.fillText(text, 320, 66, 620);
    const data = g.getImageData(0, 0, 640, 128).data;
    const drag = 3.2;
    const vel = v3();
    const scale = width / 640;
    for (let y = 0; y < 128; y += 4) {
      for (let x = 0; x < 640; x += 4) {
        if (data[(y * 640 + x) * 4 + 3] < 120) continue;
        vel.set((x - 320) * scale + rand(-0.25, 0.25), (64 - y) * scale + rand(-0.25, 0.25), rand(-0.5, 0.5)).multiplyScalar(drag);
        this.emit(center, vel, this.time, rand(5, 5.8), drag, 0.7, (x / 640) < 0.5 ? GOLD : MAGENTA, 1.5, Math.random() < 0.25 ? 1 : 0);
      }
    }
    this.glow(GOLD, 0.3);
    this.sfx('firework_burst', center, 1.2);
    this.sfx('crackle', center, 1);
  }

  update(dt) {
    this.time += dt;
    this.uniforms.uTime.value = this.time;
    for (let i = this.queue.length - 1; i >= 0; i--) {
      if (this.queue[i].time <= this.time) {
        const { fn } = this.queue.splice(i, 1)[0];
        safe('sparks queue', fn);
      }
    }
    this.flush();
    this.points.visible = this.time < this.aliveUntil;
    const { renderer, camera } = this.ctx;
    renderer.getDrawingBufferSize(_size);
    this.uniforms.uScale.value = _size.y * 0.5 * camera.projectionMatrix.elements[5];

    this.flash.multiplyScalar(Math.exp(-dt * 2.4));
    const peak = Math.max(this.flash.r, this.flash.g, this.flash.b);
    if (peak > 0.6) this.flash.multiplyScalar(0.6 / peak);
    this.sky.visible = peak > 0.004;
    this.sky.position.copy(camera.position);
    if (this.over && this.sky.visible) {
      const d = this.sky.material.uniforms.uOver.value.copy(this.over).sub(camera.position);
      d.y = 0;
      if (d.lengthSq() > 1) d.normalize().setY(0.35).normalize();
      else d.set(0, 1, 0);
    }
    this.light.intensity = Math.min(1.4, peak * 3);
    if (peak > 0.001) this.light.color.setRGB(this.flash.r / peak, this.flash.g / peak, this.flash.b / peak);
  }
}
