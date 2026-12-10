// The Crimson Excuse: a swinging pirate ship.
import * as THREE from 'three';
import {
  TAU, clamp, lerp, smooth, v3, mesh, box, cyl, ball, stdMat, goldMat, glowSprite,
  markPos, markOf, nodeOf, thaw, localBox,
} from './kit.js';

const DURATION = 46;

export function createSwingShip(ctx) {
  const root = new THREE.Group();
  root.name = 'rides_swingship';
  ctx.scene.add(root);
  const gold = goldMat();

  const dyn = markOf(ctx, 'DYN', 'swing_ship');
  const alongX = dyn?.props?.axis !== 'x'; // Blender "y" axis is three's Z
  const axis = alongX ? v3(0, 0, 1) : v3(1, 0, 0);
  const longDir = alongX ? v3(1, 0, 0) : v3(0, 0, 1);

  const pivot = v3(140, 11, 55);
  let node = nodeOf(ctx, 'DYN__swing_ship');
  let drop = -9, length = 10;
  if (node) {
    thaw(node);
    node.getWorldPosition(pivot);
    const b = localBox(node);
    if (!b.isEmpty()) {
      drop = b.min.y;
      length = alongX ? b.max.x - b.min.x : b.max.z - b.min.z;
    }
  } else {
    if (dyn?.pos) pivot.copy(dyn.pos);
    node = new THREE.Group();
    node.position.copy(pivot);
    root.add(node);
    const wood = stdMat(0x6e1c2c, { emissive: 0x1a0408 });
    const hull = mesh(new THREE.SphereGeometry(1, 24, 12, 0, TAU, Math.PI / 2, Math.PI / 2), wood, 0, -8, 0, node);
    hull.scale.set(5.5, 1.8, 1.9);
    box(10.6, 0.2, 3.6, gold, 0, -7.95, 0, node);
    for (const x of [-4.6, 4.6]) box(1.4, 1.6, 3, wood, x, -7.2, 0, node);
    for (const z of [-1.7, 1.7]) {
      const len = 8.2;
      for (const x of [-1, 1]) cyl(0.12, 0.12, len, gold, x * 1.5, -4, z, node, 8).rotation.z = x * 0.37;
    }
    for (const z of [-2.6, 2.6]) {
      for (const x of [-4, 4]) {
        cyl(0.22, 0.3, Math.hypot(pivot.y, x), stdMat(0x35221c), pivot.x + x / 2, pivot.y / 2, pivot.z + z, root, 8)
          .rotation.z = Math.atan2(x, pivot.y);
      }
    }
    drop = -9.8; length = 11;
  }

  // Lanterns swinging with the hull.
  const lamps = new THREE.Group();
  lamps.position.copy(pivot);
  root.add(lamps);
  for (let i = -3; i <= 3; i++) {
    for (const side of [-1, 1]) {
      const l = glowSprite(i % 2 ? 0xffcf6e : 0xff6a8a, 0.55, 0.9);
      l.position.copy(longDir).multiplyScalar((i / 3) * length * 0.42);
      l.position.y = drop + 2.1 + Math.abs(i) * 0.18;
      l.position.addScaledVector(axis, side * 1.8);
      lamps.add(l);
    }
  }

  const base = node.quaternion.clone();
  const q = new THREE.Quaternion();
  const omega = Math.sqrt(9.81 / clamp(Math.abs(drop) * 0.9, 4, 14));
  let ride = null, phase = 0, amp = 0.35;

  function pose(angle) {
    q.setFromAxisAngle(axis, angle);
    node.quaternion.copy(q).multiply(base);
    lamps.quaternion.copy(q);
  }

  return {
    id: 'swingship',
    pos: markPos(ctx, 'RIDE', 'swingship', [pivot.x - 8, 0, pivot.z + 5]),
    ask: 'The front row is the boast. The middle is called wise, and I mean every word.',
    choices: [
      { label: 'Front row (the big boast)', value: 0.32 },
      { label: 'Middle (wise, and I mean it)', value: 0.12 },
    ],

    ambient(dt) {
      if (ride) return;
      phase = (phase + omega * dt) % TAU;
      amp = lerp(amp, 0.42, Math.min(1, dt * 0.5));
      pose(Math.sin(phase) * amp);
    },

    start(session) {
      ride = { t: 0, side: 0, seat: Number(session.choice) || 0.12, shout: false };
      phase = 0;
      amp = 0;
      session.say('Captain Nima Corsen', ride.seat > 0.2 ? 'Front row. Bold choice. Boot braced, hat ready, grin unwise.' : 'The middle. Wise, and I mean that without a drop of teasing.', 3.5);
      session.sfx('bell');
    },

    step(dt, t, session) {
      const r = ride;
      r.t += dt;
      const peak = r.seat > 0.2 ? 1.22 : 1.05;
      const target = peak * smooth(0, 20, r.t) * (1 - smooth(33, DURATION - 2, r.t));
      amp = lerp(amp, Math.max(0.03, target), Math.min(1, dt * 1.5));
      const before = Math.cos(phase);
      phase = (phase + omega * dt) % TAU;
      const angle = Math.sin(phase) * amp;
      pose(angle);

      if (before * Math.cos(phase) < 0 && amp > 0.35) {
        session.sfx('whoosh', { volume: clamp(amp, 0.3, 1) });
        r.side += 1;
        if (amp > 0.8 && r.side % 4 === 0) session.sfx('cheer', { volume: 0.6 });
      }
      if (!r.shout && amp > 0.95) {
        r.shout = true;
        session.say('Captain Nima Corsen', 'A following sea. In plain speech, your stomach is still two waves back.', 4);
      }

      q.setFromAxisAngle(axis, angle);
      const seat = longDir.clone().multiplyScalar(length * r.seat);
      seat.y = drop + 2.6 + r.seat * 1.4;
      seat.addScaledVector(alongX ? v3(0, 0, 1) : v3(1, 0, 0), -0.55); // clear of the mast
      const eye = seat.applyQuaternion(q).add(pivot);
      const side = alongX ? v3(0, 0, 1) : v3(1, 0, 0);
      const fwd = longDir.clone().negate().addScaledVector(side, 0.18).setY(-0.1).normalize().applyQuaternion(q);
      const up = v3(0, 1, 0).applyQuaternion(q);
      session.view(eye, fwd, up, amp * 11);
      session.hud(`${Math.round((Math.abs(angle) * 180) / Math.PI)}° of shameless excuse`, r.t / DURATION);
      return r.t >= DURATION;
    },

    action: {
      label: 'Cheer with Nima\'s crew',
      use(session) { if (ride) { session.sfx('cheer'); session.say('The crew', 'Huzzah! (They practised that.)', 2); } },
    },

    stop() { ride = null; amp = 0.2; },
  };
}
