// What makes a generated park breathe: plays the motion of the asset kit's moving parts (DYN groups with props.motion,
// docs/ASSET_KIT.md) and lets steam rise from chimneys and vents (STEAM marks). core/world.js hides what is far away;
// what is hidden is not moved. Everything is a function of the clock, so nothing drifts and nothing needs saving.
import * as THREE from 'three';
import { isTouch } from './touch.js';

const TAU = Math.PI * 2;
const SEE = 110;            // metres: steam further off is not drawn

function puffTexture() {
  const cv = document.createElement('canvas');
  cv.width = cv.height = 64;
  const g = cv.getContext('2d');
  for (const [x, y, r, a] of [[32, 32, 30, 0.55], [24, 28, 18, 0.35], [40, 36, 17, 0.35], [34, 22, 14, 0.25]]) {
    const k = g.createRadialGradient(x, y, 0, x, y, r);
    k.addColorStop(0, `rgba(255,255,255,${a})`);
    k.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = k;
    g.fillRect(0, 0, 64, 64);
  }
  return new THREE.CanvasTexture(cv);
}

function steam(ctx, list) {
  const each = isTouch() ? 7 : 12, n = list.length * each;
  const pos = new Float32Array(n * 3), col = new Float32Array(n * 4), size = new Float32Array(n);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 4));
  geo.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
  const mat = new THREE.PointsMaterial({ map: puffTexture(), size: 1, vertexColors: true, transparent: true, depthWrite: false });
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('void main() {', 'attribute float aSize;\nvoid main() {').replace('gl_PointSize = size;', 'gl_PointSize = size * aSize;');
  };
  const points = new THREE.Points(geo, mat);
  points.name = 'steam';
  points.frustumCulled = false;
  points.renderOrder = 4;
  ctx.scene.add(points);
  const src = list.map((m, i) => ({ p: m.pos, s: m.props.size || 1, c: new THREE.Color(m.props.color || '#b7a9c6'), seed: i * 7.31 }));
  return (t, cam) => {
    let k = 0;
    for (const o of src) {
      const far = Math.hypot(o.p.x - cam.x, o.p.z - cam.z);
      if (far > SEE) continue;
      const fade = Math.min(1, (SEE - far) / 25);
      for (let i = 0; i < each; i++, k++) {
        const u = (t * 0.11 + o.seed + i / each) % 1, w = o.seed + i * 2.4 + Math.floor(t * 0.11 + o.seed + i / each) * 1.7;
        const rise = u * 7.5 * o.s, lean = u * u * 3.2 * o.s;   // the wind takes it as it rises
        pos[k * 3] = o.p.x + lean + Math.sin(w + u * 4) * 0.35 * o.s * u;
        pos[k * 3 + 1] = o.p.y + rise;
        pos[k * 3 + 2] = o.p.z + lean * 0.45 + Math.cos(w * 1.3 + u * 3) * 0.35 * o.s * u;
        size[k] = (0.9 + u * 4.2) * o.s;
        col[k * 4] = o.c.r; col[k * 4 + 1] = o.c.g; col[k * 4 + 2] = o.c.b;
        col[k * 4 + 3] = fade * 0.42 * Math.min(1, u * 7) * (1 - u) ** 1.4;
      }
    }
    points.visible = k > 0;
    geo.setDrawRange(0, k);
    for (const a of Object.values(geo.attributes)) a.needsUpdate = true;
  };
}

export function createLife(ctx) {
  const parts = [];
  const turn = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), a = new THREE.Vector3(), b = new THREE.Vector3();
  for (const m of ctx.manifest || []) {
    const mo = m.kind === 'DYN' && m.props?.motion;
    const node = mo && ctx.world.node(`DYN__${m.id}`);
    if (!node) continue;
    node.traverse((o) => { o.matrixAutoUpdate = true; });
    const s = { mo, node, p: node.position.clone(), q: node.quaternion.clone(), axis: new THREE.Vector3(...(mo.axis || [0, 1, 0])), phase: mo.phase || 0 };
    if (mo.kind === 'travel') {
      s.path = mo.path.map((v) => new THREE.Vector3(...v));
      if (mo.closed) s.path.push(s.path[0].clone());
      s.at = [0];
      for (let i = 1; i < s.path.length; i++) s.at.push(s.at[i - 1] + s.path[i].distanceTo(s.path[i - 1]));
      s.len = s.at.at(-1) || 1;
      s.head = heading(s, 0);
    }
    parts.push(s);
  }
  function along(s, d, out) {
    if (s.mo.closed) d = ((d % s.len) + s.len) % s.len;
    let lo = 0, hi = s.at.length - 2;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (s.at[mid] <= d) lo = mid; else hi = mid - 1; }
    return out.copy(s.path[lo]).lerp(s.path[lo + 1], Math.min(1, Math.max(0, (d - s.at[lo]) / (s.at[lo + 1] - s.at[lo] || 1))));
  }
  function heading(s, d) {
    along(s, d + 1.5, a); along(s, d - 1.5, b);   // looking ahead and back rounds the corners off
    return Math.atan2(a.x - b.x, a.z - b.z);
  }
  function pose(s, t) {
    const { mo, node } = s, wave = mo.period ? Math.sin(TAU * (t / mo.period + s.phase)) : 0;
    if (mo.kind === 'spin') node.quaternion.setFromAxisAngle(s.axis, (mo.speed * t) % TAU).multiply(s.q);
    else if (mo.kind === 'sway') node.quaternion.setFromAxisAngle(s.axis, mo.angle * wave).multiply(s.q);
    else if (mo.kind === 'bob') node.position.y = s.p.y + mo.height / 2 * wave;
    else if (mo.kind === 'blink') node.scale.setScalar((t + s.phase * (mo.on + mo.off)) % (mo.on + mo.off) < mo.on ? 1 : 1e-4);
    else if (mo.kind === 'travel' && mo.closed) {
      const d = mo.speed * t + s.phase * s.len;
      along(s, d, node.position);
      node.quaternion.setFromAxisAngle(turn && up, heading(s, d) - s.head).multiply(s.q);
    } else if (mo.kind === 'travel') {             // there and back: pull away gently, stop at the end for a while
      const run = s.len / mo.speed * 1.5, stop = 5, u = (t + s.phase * 2 * (run + stop)) % (2 * (run + stop));
      const k = Math.min(1, (u % (run + stop)) / run), e = k * k * (3 - 2 * k);
      along(s, (u < run + stop ? e : 1 - e) * s.len, node.position);
    }
  }
  const vents = ctx.world.marks?.('STEAM') || [];
  const rise = vents.length && !ctx.motion?.air ? steam(ctx, vents) : null;
  return {
    parts,
    update(dt, t) {
      const now = Number.isFinite(t) ? t : performance.now() / 1000;
      for (const s of parts) if (s.mo.kind === 'travel' || s.node.visible) pose(s, now);
      rise?.(now, ctx.camera.position);
    },
  };
}
