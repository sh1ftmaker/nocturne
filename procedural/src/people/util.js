// Small shared helpers for the people modules (mascots, dialogue, guests).
import * as THREE from 'three';

export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const damp = (a, b, rate, dt) => b + (a - b) * Math.exp(-rate * dt);
export const wrapAngle = (a) => Math.atan2(Math.sin(a), Math.cos(a));
export const dampAngle = (a, b, rate, dt) => a + wrapAngle(b - a) * (1 - Math.exp(-rate * dt));
export const rand = (a, b) => a + Math.random() * (b - a);
export const pick = (list) => list[Math.floor(Math.random() * list.length)];
export const flatDist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
/** rotation.y that makes a +Z-facing model look from `from` towards `to`. */
export const yawTo = (from, to) => Math.atan2(to.x - from.x, to.z - from.z);

/** URL of a file under web/, independent of the page's own location. */
export const webURL = (rel) => new URL('../../../' + rel, import.meta.url).href;

let heartTex = null;
export function heartTexture() {
  if (heartTex) return heartTex;
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  g.translate(32, 34);
  g.shadowColor = '#ff2e9e';
  g.shadowBlur = 10;
  g.fillStyle = '#ff6fb8';
  g.beginPath();
  g.moveTo(0, 18);
  g.bezierCurveTo(-30, -2, -18, -26, 0, -11);
  g.bezierCurveTo(18, -26, 30, -2, 0, 18);
  g.fill();
  g.shadowBlur = 0;
  g.fillStyle = 'rgba(255,255,255,0.7)';
  g.beginPath();
  g.ellipse(-8, -8, 4, 2.5, -0.7, 0, Math.PI * 2);
  g.fill();
  heartTex = new THREE.CanvasTexture(c);
  heartTex.colorSpace = THREE.SRGBColorSpace;
  return heartTex;
}

/** Pool of rising, fading heart sprites. */
export class Hearts {
  constructor(scene, size = 70) {
    this.items = [];
    this.next = 0;
    const map = heartTexture();
    for (let i = 0; i < size; i++) {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map, transparent: true, depthWrite: false }));
      s.visible = false;
      scene.add(s);
      this.items.push({ s, life: 0, max: 1, vx: 0, vy: 0, vz: 0, phase: 0, size: 0.2 });
    }
  }

  burst(pos, n = 8, spread = 0.5) {
    for (let i = 0; i < n; i++) {
      const h = this.items[this.next];
      this.next = (this.next + 1) % this.items.length;
      h.s.position.set(pos.x + rand(-spread, spread), pos.y + rand(-0.25, 0.25), pos.z + rand(-spread, spread));
      h.vx = rand(-0.15, 0.15);
      h.vy = rand(0.35, 0.8);
      h.vz = rand(-0.15, 0.15);
      h.max = h.life = rand(1.4, 2.6);
      h.phase = rand(0, 6.28);
      h.size = rand(0.1, 0.22);
      h.s.visible = true;
    }
  }

  update(dt) {
    for (const h of this.items) {
      if (h.life <= 0) continue;
      h.life -= dt;
      if (h.life <= 0) {
        h.s.visible = false;
        continue;
      }
      const age = h.max - h.life;
      h.s.position.x += (h.vx + Math.sin(age * 3 + h.phase) * 0.12) * dt;
      h.s.position.y += h.vy * dt;
      h.s.position.z += h.vz * dt;
      h.s.scale.setScalar(h.size * Math.min(1, age * 5));
      h.s.material.opacity = Math.min(1, h.life * 1.4);
    }
  }
}
