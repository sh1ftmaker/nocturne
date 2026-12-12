// Neon tube and sign shapes from NEON marks: a tube mesh per land (one draw call) that is white-hot where you
// look into it and saturated at its edge, a soft halo along it (light/glow.js) and real coloured light on the
// wall behind and the ground below through the light grid (core/lighting.js), which the wet-ground
// reflections then pick up.
import * as THREE from 'three';

const VERT = /* glsl */`
attribute vec3 aColor; attribute vec2 aSeed;
uniform float uTime;
varying vec3 vN; varying vec3 vV; varying vec3 vCol;
float hash(float n) { return fract(sin(n) * 43758.5453); }
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  vN = normalMatrix * normal; vV = -mv.xyz;
  // aSeed.y = how nervous the sign is: a slow hum, and now and then a stutter
  float t = uTime, s = aSeed.x;
  float hum = 0.94 + 0.06 * sin(t * 6.0 + s * 40.0);
  float c = floor(t * 0.6 + s * 13.0);
  float stutter = step(0.86, hash(c + s * 7.0)) * step(0.5, fract(t * 9.0 + s)) * 0.75;
  vCol = aColor * hum * (1.0 - stutter * aSeed.y);
  gl_Position = projectionMatrix * mv;
}`;
const FRAG = /* glsl */`
varying vec3 vN; varying vec3 vV; varying vec3 vCol;
void main() {
  float f = abs(dot(normalize(vN), normalize(vV)));
  vec3 col = vCol * (2.2 + 3.0 * f * f) + vec3(1.0) * pow(f, 5.0) * 2.6 * max(vCol.r, max(vCol.g, vCol.b));
  gl_FragColor = vec4(col, 1.0);
}`;

// unit shapes in a 1 x 1 box centred on 0 (x right, y up); each is a list of strokes
const SHAPES = {
  ring: () => [circle(0, 0, 0.5, 40)],
  heart: () => {
    const p = [];
    for (let i = 0; i <= 48; i++) {
      const t = (i / 48) * Math.PI * 2;
      p.push([0.03125 * 16 * Math.sin(t) ** 3, 0.03125 * (13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t)) + 0.05]);
    }
    return [p];
  },
  bolt: () => [[[0.12, 0.5], [-0.28, -0.02], [0.02, -0.02], [-0.14, -0.5], [0.3, 0.1], [0.0, 0.1], [0.12, 0.5]]],
  star: () => { const p = []; for (let i = 0; i <= 10; i++) { const a = (i / 10) * Math.PI * 2 + Math.PI / 2, r = i % 2 ? 0.2 : 0.5; p.push([Math.cos(a) * r, Math.sin(a) * r]); } return [p]; },
  arrow: () => [[[-0.5, 0.12], [0.1, 0.12], [0.1, 0.32], [0.5, 0], [0.1, -0.32], [0.1, -0.12], [-0.5, -0.12], [-0.5, 0.12]]],
  note: () => [circle(-0.18, -0.34, 0.16, 20), [[-0.02, -0.34], [-0.02, 0.5], [0.34, 0.36], [0.34, 0.12]]],
  moon: () => { const p = []; for (let i = 0; i <= 24; i++) { const a = Math.PI * (0.5 + i / 24); p.push([Math.cos(a) * 0.5 + 0.1, Math.sin(a) * 0.5]); } for (let i = 24; i >= 0; i--) { const a = Math.PI * (0.5 + i / 24); p.push([Math.cos(a) * 0.3 + 0.18, Math.sin(a) * 0.5]); } return [p]; },
  frame: () => [[[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5], [-0.5, -0.5]]],
  line: () => [[[-0.5, 0], [0.5, 0]]],
  zigzag: () => [[[-0.5, -0.2], [-0.3, 0.2], [-0.1, -0.2], [0.1, 0.2], [0.3, -0.2], [0.5, 0.2]]],
};
function circle(cx, cy, r, n) { const p = []; for (let i = 0; i <= n; i++) { const a = (i / n) * Math.PI * 2; p.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]); } return p; }
export const NEON_SHAPES = Object.keys(SHAPES);

export function createNeon(ctx, glow) {
  const uTime = { value: 0 };
  const material = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: { uTime } });
  const lands = new Map(); // zone -> { pos: [], nrm: [], col: [], seed: [], idx: [] }
  const col = new THREE.Color();
  const stats = { signs: 0, metres: 0, lights: 0 };
  const T = new THREE.Vector3(), N = new THREE.Vector3(), Bn = new THREE.Vector3(), P = new THREE.Vector3(), up = new THREE.Vector3();

  function tube(buf, pts, radius, color, seed, flicker) {
    const SEG = 6, base = buf.pos.length / 3;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
      T.subVectors(b, a).normalize();
      up.set(0, 1, 0);
      if (Math.abs(T.y) > 0.95) up.set(1, 0, 0);
      N.crossVectors(up, T).normalize();
      Bn.crossVectors(T, N);
      for (let s = 0; s < SEG; s++) {
        const ang = (s / SEG) * Math.PI * 2, cx = Math.cos(ang), sy = Math.sin(ang);
        P.copy(N).multiplyScalar(cx).addScaledVector(Bn, sy);
        buf.nrm.push(P.x, P.y, P.z);
        buf.pos.push(pts[i].x + P.x * radius, pts[i].y + P.y * radius, pts[i].z + P.z * radius);
        buf.col.push(color.r, color.g, color.b);
        buf.seed.push(seed, flicker);
      }
      if (i > 0) {
        const r0 = base + (i - 1) * SEG, r1 = base + i * SEG;
        for (let s = 0; s < SEG; s++) {
          const s2 = (s + 1) % SEG;
          buf.idx.push(r0 + s, r1 + s, r1 + s2, r0 + s, r1 + s2, r0 + s2);
        }
      }
    }
  }

  const api = {
    stats, material, SHAPES: NEON_SHAPES,
    /**
     * One sign. Either points (three space polyline, or a list of polylines) or shape (a NEON_SHAPES name) drawn
     * w x h metres in the plane facing `yaw` at `pos`. radius = tube radius; spill = light it throws (0 = none);
     * flicker 0..1; off = metres it stands off its wall (where the spill light is put).
     */
    add(zone, { pos, yaw = 0, points = null, shape = null, w = 2, h = 2, color = '#ff2e9e', radius = 0.05, intensity = 1, spill = 1,
      flicker = 0.3, closed = false, smooth = false, off = 0.5, seed = Math.random() }) {
      let strokes;
      const fwd = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw)), right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
      if (points) {
        const many = Array.isArray(points[0]?.[0]) ? points : [points];
        strokes = many.map((s) => s.map((p) => new THREE.Vector3(p[0], p[1], p[2])));
      } else {
        const make = SHAPES[shape] || SHAPES.ring;
        strokes = make().map((s) => s.map(([x, y]) => new THREE.Vector3().copy(pos).addScaledVector(right, x * w).add(new THREE.Vector3(0, y * h, 0))));
      }
      let buf = lands.get(zone);
      if (!buf) lands.set(zone, buf = { pos: [], nrm: [], col: [], seed: [], idx: [], dirty: true, mesh: null });
      col.set(color);
      const lin = col.clone().multiplyScalar(intensity);
      const batch = glow.land(zone);
      for (let pts of strokes) {
        if (closed && pts.length > 2) pts = [...pts, pts[0].clone()];
        if (smooth && pts.length > 2) pts = new THREE.CatmullRomCurve3(pts, false, 'centripetal').getSpacedPoints(Math.max(8, Math.ceil(pts.length * 4)));
        tube(buf, pts, radius, lin, seed, flicker);
        // halo every 0.5 m, light every 3.5 m
        let carry = 0.25, lightCarry = 1.2;
        for (let i = 1; i < pts.length; i++) {
          const a = pts[i - 1], b = pts[i], L = a.distanceTo(b);
          stats.metres += L;
          let s = carry;
          for (; s < L; s += 0.5) glow.add(batch, { pos: P.copy(a).lerp(b, s / L).clone(), color, size: Math.max(0.6, radius * 14), intensity: 0.15 * intensity, pattern: 'steady' });
          carry = s - L;
          if (spill > 0) {
            let q = lightCarry;
            for (; q < L; q += 3.5) {
              const lp = P.copy(a).lerp(b, q / L).clone().addScaledVector(fwd, off);
              ctx.lights.add({ pos: lp, color, intensity: 0.55 * spill * intensity, radius: 8.5 });
              stats.lights++;
            }
            lightCarry = q - L;
          }
        }
      }
      // a big sign washes its wall and the ground under it (glow cards: no light, no draw call of its own)
      if (spill > 0) {
        const all = strokes.flat();
        if (glow.signWash(batch, all, color, { intensity: 0.34 * Math.min(1.5, spill * intensity), pool: 0.3 * Math.min(1.5, spill * intensity), ground: (x, z, y) => ctx.world.ground(x, z, y) })) stats.washes = (stats.washes || 0) + 1;
      }
      // a short sign still lights its wall
      if (spill > 0 && points == null && Math.max(w, h) < 3.5) { ctx.lights.add({ pos: pos.clone().addScaledVector(fwd, off), color, intensity: 0.5 * spill * intensity, radius: 7 }); stats.lights++; }
      buf.dirty = true;
      stats.signs++;
    },
    update(t) {
      uTime.value = t;
      for (const [zone, buf] of lands) {
        if (!buf.dirty) continue;
        buf.dirty = false;
        if (buf.mesh) { buf.mesh.geometry.dispose(); ctx.scene.remove(buf.mesh); }
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.Float32BufferAttribute(buf.pos, 3));
        g.setAttribute('normal', new THREE.Float32BufferAttribute(buf.nrm, 3));
        g.setAttribute('aColor', new THREE.Float32BufferAttribute(buf.col, 3));
        g.setAttribute('aSeed', new THREE.Float32BufferAttribute(buf.seed, 2));
        g.setIndex(buf.idx);
        g.computeBoundingBox(); g.computeBoundingSphere();
        const mesh = new THREE.Mesh(g, material);
        mesh.name = `neon_${zone}`;
        mesh.matrixAutoUpdate = false;
        mesh.userData.nkCast = false;
        ctx.scene.add(mesh);
        if (buf.reg) { buf.reg.meshes = [mesh]; buf.reg.box = g.boundingBox; mesh.visible = buf.reg.on !== false; } else buf.reg = ctx.world.vis.register({ meshes: [mesh], zone, box: g.boundingBox });
        buf.mesh = mesh;
      }
    },
  };
  return api;
}
