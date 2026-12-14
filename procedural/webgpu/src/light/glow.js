// Point glows by the thousand: bulbs, lantern halos, festoon strings, marquee chasers, glow cards.
// No light sources: each glow is one instanced quad (GTA V's "distant lights" trick), additive, with a hot core
// that the bloom picks up and a soft halo of its own. One draw call per batch; a batch is a land (static,
// world coordinates) or a moving node (a ride: local coordinates, the mesh is its child).
// Patterns run in the vertex shader: nothing is updated per frame but one time uniform.
import * as THREE from 'three';
import {
  attribute, uniform, varying, select,
  float, vec2, vec3, vec4,
  sin, cos, pow, exp, sqrt, dot, abs, max, min, clamp, mix, smoothstep, normalize,
  positionLocal, modelViewMatrix, cameraProjectionMatrix,
} from 'three/tsl';

export const PATTERNS = { steady: 0, twinkle: 1, chase: 2, alternate: 3, flicker: 4, pulse: 5, sparkle: 6, wave: 7 };

const quad = new THREE.BufferGeometry();
quad.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
quad.setIndex([0, 1, 2, 0, 2, 3]);

export function createGlow(ctx) {
  const uTime = uniform(0);
  const uView = uniform(new THREE.Vector4(600, 1.5, 1, 1));

  // TSL instanced billboard + wash-card glow material
  const aPS = attribute('aPS', 'vec4');
  const aCI = attribute('aCI', 'vec4');
  const aAN = attribute('aAN', 'vec4');
  const aWH = attribute('aWH', 'vec2');

  const sp = aAN.y;
  const seed = aAN.z;
  const t = uTime.mul(sp);
  // Subtle animated modulation for patterned bulbs (steady keeps ~1.0)
  const isAnimated = aCI.w.greaterThan(0.5);
  const pulse = float(0.76).add(sin(t.mul(2.1).add(seed.mul(28.0)).add(aAN.x.mul(0.55))).mul(0.24));
  const k = select(isAnimated, pulse, float(1.0));

  const isCard = aAN.w.greaterThan(0.5);

  // Billboard view-space position
  const mvCenter = modelViewMatrix.mul(vec4(aPS.xyz, 1.0));
  const dist = max(float(0.05), mvCenter.z.negate());
  const size = aPS.w.mul(uView.z);
  const px = size.mul(uView.x).div(dist);
  const grow = max(float(1.0), uView.y.div(max(px, float(1e-3))));
  const dimFar = pow(grow, float(-1.6));
  const closeFade = mix(float(1.0), float(0.24), smoothstep(36.0, 170.0, px)).mul(smoothstep(0.3, 1.6, dist));
  const pull = min(dist.mul(0.4), size.mul(0.55).add(0.04));
  const mvDir = normalize(mvCenter.xyz);
  const mvBill = vec4(
    mvCenter.x.sub(mvDir.x.mul(pull)).add(positionLocal.x.mul(size.mul(grow))),
    mvCenter.y.sub(mvDir.y.mul(pull)).add(positionLocal.y.mul(size.mul(grow))),
    mvCenter.z.sub(mvDir.z.mul(pull)),
    float(1.0)
  );

  // Card world/local-space position
  const yaw = aAN.w.sub(10.0);
  const right = vec3(cos(yaw), float(0.0), sin(yaw).negate());
  const flatAxis = vec3(sin(yaw), float(0.0), cos(yaw));
  const upAxis = select(aPS.w.lessThan(0.0), flatAxis, vec3(0.0, 1.0, 0.0));
  const pCard = aPS.xyz
    .add(right.mul(positionLocal.x.mul(aWH.x).mul(0.5)))
    .add(upAxis.mul(positionLocal.y.mul(aWH.y).mul(0.5)));
  const mvCardRaw = modelViewMatrix.mul(vec4(pCard, 1.0));
  const mvCardDir = normalize(mvCardRaw.xyz);
  const mvCard = vec4(mvCardRaw.xyz.sub(mvCardDir.mul(0.06)), float(1.0));

  const mvFinal = select(isCard, mvCard, mvBill);
  const clipPos = cameraProjectionMatrix.mul(mvFinal);

  const billCol = aCI.rgb.mul(k).mul(dimFar).mul(closeFade);
  const cardCol = aCI.rgb.mul(k).mul(0.42);
  const vCol = varying(select(isCard, cardCol, billCol), 'vGlowCol');
  const vUv = varying(positionLocal.xy, 'vGlowUv');
  const vCardFlag = varying(select(isCard, float(1.0), float(0.0)), 'vGlowCard');
  const vWashFlag = varying(select(abs(aPS.w).greaterThan(1.5), float(1.0), float(0.0)), 'vGlowWash');

  // Fragment soft radial halo & card wash
  const r2 = dot(vUv, vUv);
  const r = sqrt(min(r2, float(1.0)));
  const billHalo = pow(max(float(0.0), float(1.0).sub(r)), float(3.0)).mul(uView.w).mul(0.16);
  const billCore = exp(r2.mul(-18.0)).mul(0.95);
  const billMask = select(r2.greaterThan(1.0), float(0.0), billCore.add(billHalo));

  const q = abs(vUv);
  const rectEdge = float(1.0).sub(smoothstep(0.35, 1.0, q.x)).mul(float(1.0).sub(smoothstep(0.35, 1.0, q.y)));
  const rectAlpha = rectEdge.mul(rectEdge);
  const washAlpha = exp(r2.mul(-2.6)).mul(float(1.0).sub(smoothstep(0.55, 1.0, r2)));
  const cardAlpha = select(vWashFlag.greaterThan(0.5), washAlpha, rectAlpha);

  const alpha = clamp(select(vCardFlag.greaterThan(0.5), cardAlpha, billMask), 0.0, 1.5);

  const material = new THREE.MeshBasicNodeMaterial({
    name: 'nk_glow',
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  material.vertexNode = clipPos;
  material.colorNode = vCol.mul(alpha);
  material.opacityNode = float(1.0);
  const batches = new Map(); // key -> { parent, zone, data: number[], mesh, dirty }
  const tmpC = new THREE.Color();

  function batch(key, parent, zone) {
    let b = batches.get(key);
    if (!b) {
      b = { key, parent, zone, ps: [], ci: [], an: [], wh: [], mesh: null, dirty: true, count: 0 };
      batches.set(key, b);
    }
    return b;
  }

  function rebuild(b) {
    b.dirty = false;
    const n = b.ps.length / 4;
    if (b.mesh) { b.mesh.geometry.dispose(); b.mesh.parent?.remove(b.mesh); b.mesh = null; }
    if (!n) return;
    const g = new THREE.InstancedBufferGeometry();
    g.index = quad.index;
    g.setAttribute('position', quad.attributes.position);
    g.setAttribute('aPS', new THREE.InstancedBufferAttribute(new Float32Array(b.ps), 4));
    g.setAttribute('aCI', new THREE.InstancedBufferAttribute(new Float32Array(b.ci), 4));
    g.setAttribute('aAN', new THREE.InstancedBufferAttribute(new Float32Array(b.an), 4));
    g.setAttribute('aWH', new THREE.InstancedBufferAttribute(new Float32Array(b.wh), 2));
    g.instanceCount = n;
    const box = new THREE.Box3();
    const p = new THREE.Vector3();
    for (let i = 0; i < n; i++) box.expandByPoint(p.set(b.ps[i * 4], b.ps[i * 4 + 1], b.ps[i * 4 + 2]));
    box.expandByScalar(3);
    g.boundingBox = box;
    g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
    const mesh = new THREE.Mesh(g, material);
    mesh.name = `glow_${b.key}`;
    mesh.renderOrder = 6;
    mesh.matrixAutoUpdate = false;
    mesh.userData.nkCast = false;
    b.parent.add(mesh);
    b.mesh = mesh;
    b.count = n;
    // a land's glows come and go with the land (core/world.js vis); a ride's follow the ride
    if (b.zone && !b.registered && b.parent === ctx.scene) {
      b.registered = ctx.world.vis.register({ meshes: [mesh], zone: b.zone, box });
    } else if (b.registered) {
      b.registered.meshes = [mesh];
      b.registered.box = box;
      mesh.visible = b.registered.on !== false;
    }
  }

  const api = {
    material, uTime, uView, batches,
    /** The batch of a land (static glows in world coordinates). */
    land(zone) { return batch(`land_${zone}`, ctx.scene, zone); },
    /** The batch of a moving node: positions are in the node's own space. */
    node(node, zone) { return batch(`node_${node.uuid}`, node, zone); },
    /**
     * One glow. size = halo radius in metres (a 7 cm bulb wants about 0.4), intensity ~1 = a bulb,
     * pattern = a PATTERNS name, index = place along its string (chase, alternate, wave), speed, seed.
     */
    add(b, { pos, color = '#ffcf7a', size = 0.4, intensity = 1, pattern = 'steady', index = 0, speed = 1, seed = 0 }) {
      tmpC.set(color);
      const k = intensity * 3.2;
      b.ps.push(pos.x ?? pos[0], pos.y ?? pos[1], pos.z ?? pos[2], size);
      b.ci.push(tmpC.r * k, tmpC.g * k, tmpC.b * k, PATTERNS[pattern] ?? 0);
      b.an.push(index, speed, seed, 0);
      b.wh.push(0, 0);
      b.dirty = true;
    },
    /** A soft rectangle of light standing at pos facing yaw (flat = lying on the ground): w x h metres. */
    card(b, { pos, yaw = 0, w = 2, h = 2, color = '#ffb45a', intensity = 1, pattern = 'steady', speed = 1, seed = 0, flat = false, wash = false }) {
      tmpC.set(color);
      const k = intensity * 1.2;
      b.ps.push(pos.x ?? pos[0], pos.y ?? pos[1], pos.z ?? pos[2], (flat ? -1 : 1) * (wash ? 2 : 1));
      b.ci.push(tmpC.r * k, tmpC.g * k, tmpC.b * k, PATTERNS[pattern] ?? 0);
      b.an.push(0, speed, seed, yaw + 10);
      b.wh.push(w, h);
      b.dirty = true;
    },
    /**
     * The light a big sign throws, with no light source: a round wash 1.5 times its size in its own plane (on
     * the wall behind it) and a pool on the ground under it. points = Vector3[] that span the sign (its tube, or
     * the corners of boxes round it); the plane is found from them. Returns its area, or 0 if the points do not
     * make a sign (a single strip, a pole, a knot of track). ground(x, z, y) = height of the ground there.
     */
    signWash(b, points, color, { intensity = 0.34, pool = 0.3, ground = null } = {}) {
      const n = points.length;
      if (n < 2) return 0;
      let mx = 0, mz = 0, y0 = Infinity, y1 = -Infinity;
      for (const q of points) { mx += q.x; mz += q.z; if (q.y < y0) y0 = q.y; if (q.y > y1) y1 = q.y; }
      mx /= n; mz /= n;
      let xx = 0, zz = 0, xz = 0;
      for (const q of points) { const dx = q.x - mx, dz = q.z - mz; xx += dx * dx; zz += dz * dz; xz += dx * dz; }
      // the long way of the sign seen from above
      const ang = 0.5 * Math.atan2(2 * xz, xx - zz), ux = Math.cos(ang), uz = Math.sin(ang);
      let a0 = Infinity, a1 = -Infinity, t0 = Infinity, t1 = -Infinity;
      for (const q of points) {
        const dx = q.x - mx, dz = q.z - mz, a = dx * ux + dz * uz, t = -dx * uz + dz * ux;
        if (a < a0) a0 = a; if (a > a1) a1 = a; if (t < t0) t0 = t; if (t > t1) t1 = t;
      }
      const w = a1 - a0, h = y1 - y0, thick = t1 - t0;
      if (w < 1.5 || h < 1.5 || w > 40 || h > 30 || thick > Math.max(1.0, 0.3 * Math.min(w, h))) return 0;
      const cx = mx + ux * (a0 + a1) / 2 - uz * (t0 + t1) / 2, cz = mz + uz * (a0 + a1) / 2 + ux * (t0 + t1) / 2;
      const yaw = Math.atan2(-uz, ux);
      api.card(b, { pos: { x: cx, y: (y0 + y1) / 2, z: cz }, yaw, w: w * 1.12 + 0.4, h: h * 1.12 + 0.4, color, intensity: intensity * 0.45, wash: true });
      if (pool > 0 && ground) {
        const g = ground(cx, cz, y0);
        const drop = y0 - g;
        if (Number.isFinite(g) && drop > -1 && drop < 14) {
          api.card(b, { pos: { x: cx, y: g + 0.07, z: cz }, yaw, w: w * 1.5 + 2, h: 5 + h * 0.6, color, intensity: pool * (1 - Math.max(0, drop) / 16), flat: true, wash: true });
        }
      }
      return w * h;
    },
    get count() { let n = 0; for (const b of batches.values()) n += b.ps.length / 4; return n; },
    update(t, camera, renderer, tier) {
      uTime.value = t;
      const h = renderer.getDrawingBufferSize(api.tmp || (api.tmp = new THREE.Vector2())).y;
      uView.value.x = h / (2 * Math.tan((camera.fov * Math.PI) / 360));
      uView.value.y = tier === 'low' ? 1.0 : 1.25;
      uView.value.w = tier === 'low' ? 0.6 : 1;
      for (const b of batches.values()) if (b.dirty) rebuild(b);
    },
  };
  return api;
}
