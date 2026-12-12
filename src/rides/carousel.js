// Oath Carousel: turning platform, horses that rise and fall, a brass ring.
import * as THREE from 'three';
import {
  TAU, clamp, lerp, rand, v3, UP, mesh, box, cyl, ball, stdMat, goldMat, glowSprite, glowPoints,
  markOf, nodeOf, thaw, onGround,
} from './kit.js';

const AMP = 0.24;

/**
 * The zone model merges the horses into the platform meshes. Find the loose pieces that
 * float between floor and canopy, group touching ones into horses, and bob those in the
 * vertex shader.
 */
function riggedHorses(node, uniforms, count) {
  node.updateWorldMatrix(true, true);
  const inv = node.matrixWorld.clone().invert();
  const pieces = [];
  const meshes = [];
  const p = v3();
  node.traverse((o) => {
    if (!o.isMesh || !o.geometry?.attributes?.position) return;
    const pos = o.geometry.attributes.position;
    const rel = inv.clone().multiply(o.matrixWorld);
    const parent = new Int32Array(pos.count).map((_, i) => i);
    const find = (i) => { while (parent[i] !== i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
    const join = (a, b) => { parent[find(a)] = find(b); };
    const welded = new Map();
    const local = [];
    for (let i = 0; i < pos.count; i++) {
      p.fromBufferAttribute(pos, i).applyMatrix4(rel);
      local.push(p.clone());
      const key = `${Math.round(p.x * 500)},${Math.round(p.y * 500)},${Math.round(p.z * 500)}`;
      if (welded.has(key)) join(i, welded.get(key)); else welded.set(key, i);
    }
    const idx = o.geometry.index;
    const n = idx ? idx.count : pos.count;
    for (let i = 0; i + 2 < n; i += 3) {
      const a = idx ? idx.getX(i) : i, b = idx ? idx.getX(i + 1) : i + 1, c = idx ? idx.getX(i + 2) : i + 2;
      join(a, b); join(b, c);
    }
    const byRoot = new Map();
    for (let i = 0; i < pos.count; i++) {
      const r = find(i);
      let piece = byRoot.get(r);
      if (!piece) byRoot.set(r, (piece = { mesh: o, ids: [], box: new THREE.Box3(), pts: [] }));
      piece.ids.push(i);
      piece.box.expandByPoint(local[i]);
      piece.pts.push(local[i]);
    }
    meshes.push(o);
    for (const piece of byRoot.values()) {
      const b = piece.box;
      const cx = (b.min.x + b.max.x) / 2, cz = (b.min.z + b.max.z) / 2;
      if (b.min.y > 0.5 && b.max.y < 3.5 && b.max.x - b.min.x < 3 && b.max.z - b.min.z < 3 && Math.hypot(cx, cz) > 2) {
        pieces.push(piece);
      }
    }
  });
  if (!pieces.length || pieces.length > 4000) return [];

  // Horses are evenly spaced: find the phase of the ring and bucket the pieces by sector.
  const angleOf = (q) => Math.atan2((q.box.min.x + q.box.max.x) / 2, (q.box.min.z + q.box.max.z) / 2);
  let sx = 0, cx = 0;
  pieces.forEach((q) => { sx += Math.sin(angleOf(q) * count) * q.ids.length; cx += Math.cos(angleOf(q) * count) * q.ids.length; });
  const offset = Math.atan2(sx, cx) / count;
  const clusters = new Map();
  pieces.forEach((q) => {
    const k = ((Math.round((angleOf(q) - offset) / (TAU / count)) % count) + count) % count;
    if (!clusters.has(k)) clusters.set(k, []);
    clusters.get(k).push(q);
  });

  const horses = [];
  for (const group of clusters.values()) {
    const b = new THREE.Box3();
    group.forEach((q) => b.union(q.box));
    const verts = group.reduce((a, q) => a + q.ids.length, 0);
    if (b.max.y - b.min.y < 0.6 || b.max.x - b.min.x > 3.4 || b.max.z - b.min.z > 3.4 || verts < 60) continue;
    const center = b.getCenter(v3());
    // the head is the highest part: it tells which way the horse faces
    const head = v3();
    let heads = 0;
    group.forEach((q) => q.pts.forEach((v) => { if (v.y > b.max.y - 0.3) { head.add(v); heads++; } }));
    if (heads) head.divideScalar(heads).sub(center);
    horses.push({ pieces: group, center, head, angle: Math.atan2(center.x, center.z) });
  }
  if (horses.length < 3) return [];
  horses.sort((a, b) => a.angle - b.angle);
  horses.forEach((h, i) => { h.phase = (i % 2) * Math.PI + i * 0.35; });

  const patched = new Map();
  for (const m of meshes) {
    const attr = new Float32Array(m.geometry.attributes.position.count * 2);
    let used = false;
    horses.forEach((h) => h.pieces.forEach((q) => {
      if (q.mesh !== m) return;
      used = true;
      q.ids.forEach((i) => { attr[i * 2] = AMP; attr[i * 2 + 1] = h.phase; });
    }));
    if (!used || Array.isArray(m.material)) continue;
    m.geometry = m.geometry.clone();
    m.geometry.setAttribute('aBob', new THREE.BufferAttribute(attr, 2));
    const base = m.material;
    if (!patched.has(base)) {
      const mat = base.clone();
      const before = base.onBeforeCompile;
      mat.onBeforeCompile = (shader, renderer) => {
        before?.call(mat, shader, renderer);
        shader.uniforms.uBobTime = uniforms.uBobTime;
        shader.vertexShader = 'attribute vec2 aBob;\nuniform float uBobTime;\n' + shader.vertexShader.replace(
          '#include <begin_vertex>', '#include <begin_vertex>\ntransformed.y += aBob.x * sin(uBobTime + aBob.y);');
      };
      const key = base.customProgramCacheKey?.() ?? '';
      mat.customProgramCacheKey = () => `${key}|nk-bob`;
      patched.set(base, mat);
    }
    m.material = patched.get(base);
    m.frustumCulled = false;
  }
  return horses;
}

function plushHorse(gold) {
  const g = new THREE.Group();
  const white = stdMat(0xfdf6f0, { roughness: 0.35, emissive: 0x2a2230 });
  ball(0.45, white, 0, 0, 0, g).scale.set(0.7, 0.75, 1.35);
  const neck = cyl(0.14, 0.24, 0.75, white, 0, 0.42, 0.5, g, 10);
  neck.rotation.x = 0.55;
  ball(0.2, white, 0, 0.78, 0.78, g).scale.set(0.8, 0.85, 1.4);
  for (const x of [-0.09, 0.09]) mesh(new THREE.ConeGeometry(0.05, 0.18, 8), gold, x, 1.0, 0.68, g);
  for (const [x, z, r] of [[-0.2, 0.4, -0.7], [0.2, 0.4, -0.4], [-0.2, -0.4, 0.5], [0.2, -0.4, 0.7]]) {
    cyl(0.07, 0.05, 0.65, white, x, -0.42, z, g, 8).rotation.x = r;
  }
  box(0.5, 0.12, 0.55, stdMat(0x8d1530), 0, 0.34, -0.05, g);
  ball(0.17, gold, 0, 0.18, -0.65, g).scale.set(0.7, 1.4, 1);
  return g;
}

export function createCarousel(ctx) {
  // the land places the carousel: the DYN group's pivot (or its mark) is the centre of the deck it turns on
  let node = nodeOf(ctx, 'DYN__carousel');
  const dyn = markOf(ctx, 'DYN', 'carousel');
  const boarding = markOf(ctx, 'RIDE', 'carousel');
  if (!node && !dyn && !boarding) {
    console.warn('[carousel] no DYN or RIDE "carousel" in the court data: the Oath Carousel is not built');
    return null;
  }
  const root = new THREE.Group();
  root.name = 'rides_carousel';
  ctx.scene.add(root);
  const gold = goldMat();
  const uniforms = { uBobTime: { value: 0 } };

  const spec = dyn?.props || {};
  // the mark's radius is the ring of horses; the deck and its crown of bulbs reach a little further out
  const radius = (Number(spec.radius) || 6.2) / 0.775;
  const center = v3();
  let horses = [];
  const standIns = [];
  if (node) {
    thaw(node);
    node.getWorldPosition(center);
    try { horses = riggedHorses(node, uniforms, Number(spec.horses) || 12); } catch (e) { console.warn('[carousel] horses stay still', e); }
  } else {
    // a stand-in at the mark, on the ground there (with only a boarding mark, just beyond it)
    if (dyn) center.copy(dyn.pos);
    else onGround(ctx, center.copy(boarding.pos).add(v3(Math.sin(boarding.yaw), 0, Math.cos(boarding.yaw)).multiplyScalar(radius + 2.5)));
    node = new THREE.Group();
    node.position.copy(center);
    root.add(node);
    cyl(radius, radius + 0.2, 0.5, stdMat(0xefe6dc, { roughness: 0.2 }), 0, 0.25, 0, node, 40);
    cyl(1.4, 1.4, 5, gold, 0, 3, 0, node, 20);
    mesh(new THREE.ConeGeometry(radius + 0.6, 2.8, 24), stdMat(0x4b1d6b, { emissive: 0x12061f }), 0, 6.6, 0, node);
    ball(0.45, gold, 0, 8.2, 0, node);
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * TAU;
      const r = radius * 0.74;
      const x = Math.sin(a) * r, z = Math.cos(a) * r;
      cyl(0.05, 0.05, 4.8, gold, x, 2.9, z, node, 8);
      const h = plushHorse(gold);
      h.position.set(x, 1.7, z);
      h.rotation.y = a + Math.PI / 2;
      node.add(h);
      const horse = { obj: h, center: v3(x, 1.7, z), head: v3(Math.cos(a), 0, -Math.sin(a)), phase: (i % 2) * Math.PI + i * 0.35 };
      horses.push(horse);
      standIns.push(horse);
    }
  }

  // Direction of travel follows the way most horses face.
  let facing = 0;
  horses.forEach((h) => {
    const a = Math.atan2(h.center.x, h.center.z);
    facing += h.head.x * Math.cos(a) - h.head.z * Math.sin(a);
  });
  const dir = facing < -0.05 ? -1 : 1;

  const ringPts = [];
  for (let i = 0; i < 90; i++) {
    const a = (i / 90) * TAU;
    ringPts.push(v3(Math.sin(a) * radius * 0.98, 4.35, Math.cos(a) * radius * 0.98));
  }
  const crown = glowPoints(ringPts, 0xffcf6e, 0.55, 0.85);
  crown.position.copy(center);
  root.add(crown);

  let angle = 0, rate = 0.22, bobT = 0;
  let ride = null;

  function pose() {
    node.rotation.y = angle;
    crown.rotation.y = angle;
    uniforms.uBobTime.value = bobT;
    standIns.forEach((h) => { h.obj.position.y = 1.7 + Math.sin(bobT + h.phase) * AMP; });
  }

  function turn(dt, target) {
    rate = lerp(rate, target, Math.min(1, dt * 0.7));
    angle = (angle + dir * rate * dt) % TAU;
    bobT = (bobT + dt * (1.2 + rate * 3.2)) % (TAU * 1000);
    pose();
  }

  const names = ['Valour', 'Devotion', 'the Swan'];
  return {
    id: 'carousel',
    pos: boarding ? v3().copy(boarding.pos) : onGround(ctx, v3(center.x, center.y, center.z + radius + 2.5)),
    choices: names.map((n, i) => ({ label: `Ride ${n}`, value: i })),

    ambient(dt, t) {
      crown.material.opacity = 0.6 + 0.35 * Math.sin(t * 2.5);
      if (!ride) turn(dt, 0.22);
    },

    start(session) {
      const idx = horses.length ? Math.floor((Number(session.choice) || 0) * horses.length / 3) % horses.length : -1;
      ride = { t: 0, horse: horses[idx] || null, rung: false, chime: 3, name: names[session.choice] || 'your chosen horse' };
      session.say('Dame Solina Varrow', `${ride.name} it is. Hold on to the pole.`, 4);
      session.sfx('bell');
    },

    step(dt, t, session) {
      const r = ride;
      r.t += dt;
      const target = r.t > 42 ? 0.12 : 0.62;
      turn(dt, target);

      const local = r.horse ? r.horse.center : v3(0, 1.8, radius * 0.72);
      const a = Math.atan2(local.x, local.z) + angle;
      const rr = Math.hypot(local.x, local.z);
      const bob = Math.sin(bobT + (r.horse?.phase || 0)) * AMP;
      const eyeY = clamp((r.horse?.center.y ?? 1.8) + 0.9, 2.2, 3.1);
      const tangent = v3(Math.cos(a), 0, -Math.sin(a)).multiplyScalar(dir);
      const radial = v3(Math.sin(a), 0, Math.cos(a));
      const eye = v3(center.x + radial.x * (rr + 0.12), center.y + eyeY + bob, center.z + radial.z * (rr + 0.12))
        .addScaledVector(tangent, -0.35);
      const fwd = tangent.clone().addScaledVector(radial, 0.35).setY(-0.1).normalize();
      if (session.company && horses.length > 2) { // side-saddle on the horse ahead, half turned to you
        const next = horses[(horses.indexOf(r.horse) + dir + horses.length) % horses.length];
        const b = Math.atan2(next.center.x, next.center.z) + angle, far = Math.hypot(next.center.x, next.center.z);
        const outward = v3(Math.sin(b), 0, Math.cos(b));
        const at = outward.clone().multiplyScalar(far).add(center);
        at.y = center.y + next.center.y + 0.14 + Math.sin(bobT + next.phase) * AMP;
        // you lean to the inside of your own pole, which would stand between you, and look along the ring at her
        eye.addScaledVector(radial, -0.42);
        fwd.copy(tangent).addScaledVector(radial, -0.12).setY(-0.08).normalize();
        session.seat('sit', at, outward.addScaledVector(v3(Math.cos(b), 0, -Math.sin(b)), -dir * 0.45), UP);
      }
      session.view(eye, fwd, UP, 4);

      r.chime -= dt;
      if (r.chime <= 0 && r.t < 42) { r.chime = rand(4.5, 7); session.sfx('magic', { volume: 0.35 }); }
      if (r.t > 20 && !r.said) {
        r.said = true;
        session.say('Dame Solina Varrow', 'Brass ring coming up. Grab it if you can.', 4);
      }
      session.hud(`Riding ${r.name} now.`, r.t / 48);
      return r.t >= 48;
    },

    action: {
      label: 'Grab the brass ring',
      use(session) {
        if (!ride) return;
        if (ride.rung) { session.say('Dame Solina Varrow', 'One ring per ride, I\'m afraid.', 3); return; }
        session.sfx('ring_clink');
        if (ride.t > 8 && Math.random() < 0.65) {
          ride.rung = true;
          session.sfx('win');
          ctx.wallet?.earn(3);
          session.say('Dame Solina Varrow', 'Got it! Three Glimmers for you.', 3.5);
        } else {
          session.say('Dame Solina Varrow', 'Just missed. Try again.', 3);
        }
      },
    },

    stop() { ride = null; },

    // two neighbouring horses, for modules/dates.js
    companion: {
      begin() {
        if (ride || horses.length < 2) return false;
        ride = { companion: true };
        return true;
      },
      turn(dt) { turn(dt, 0.34); },
      /** Saddle of horse i: pos (seat height), forward (travel) and out (away from the middle). */
      seat(i, to) {
        const h = horses[i % horses.length];
        const a = Math.atan2(h.center.x, h.center.z) + angle;
        const r = Math.hypot(h.center.x, h.center.z);
        to.out.set(Math.sin(a), 0, Math.cos(a));
        to.forward.set(Math.cos(a), 0, -Math.sin(a)).multiplyScalar(dir);
        to.pos.set(center.x + to.out.x * r, center.y + h.center.y + 0.1 + Math.sin(bobT + h.phase) * AMP, center.z + to.out.z * r);
        return to;
      },
      end() { ride = null; },
    },
  };
}
