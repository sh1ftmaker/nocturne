// Stolen Tide: a slow boat with Captain Nima narrating.
import * as THREE from 'three';
import {
  TAU, clamp, lerp, rand, v3, UP, mesh, box, cyl, ball, stdMat, glowSprite, glowPool, glowPoints, goldMat,
  markPos, nodeOf, pathOr, sampleCurve, cloneDyn, localBox, modelQuat,
} from './kit.js';

const FALLBACK = Array.from({ length: 16 }, (_, i) => {
  const a = Math.PI + (i / 16) * TAU;
  return [112 + Math.cos(a) * 36, 0.06, 100 + Math.sin(a) * 24];
});
const FALLS = v3(150, 0, 122);
const SHIP = v3(126, 0, 102);
const KISS = v3(66, 0, 66);

const NARRATION = [
  'Step in. I have the oars, the gossip, and a shameless sense of timing.',
  'Lanterns to port. Left, if you insist on land words. Look, if you like.',
  'This tide was stolen from an opera. We kept it. They still have not asked nicely.',
  'Gold buttons, polished daily. Not for the sea. For the one looking.',
  'The long way round. I take it when someone is carrying a shy sentence.',
  'No answer required. The lagoon does quiet more beautifully than I do.',
  'Dock ahead. Step off, or wish you had lingered. Both count as fair weather.',
];

export function createBoat(ctx) {
  const root = new THREE.Group();
  root.name = 'rides_boat';
  ctx.scene.add(root);

  const path = pathOr(ctx, 'boat', FALLBACK, true);
  const course = sampleCurve(path.curve, path.closed, 0.8);
  const L = course.length;
  const dock = markPos(ctx, 'RIDE', 'boat', [74, 0, 92]);
  const s0 = course.nearest(dock);

  const source = nodeOf(ctx, 'DYN__boat');
  let len = 3.6;
  if (source) {
    const b = localBox(source);
    if (!b.isEmpty()) len = clamp(b.max.z - b.min.z, 2, 7);
    source.visible = false;
  }
  const gold = goldMat();
  const standIn = () => {
    const g = new THREE.Group();
    const wood = stdMat(0x6b4430, { emissive: 0x140a05 });
    const hull = ball(1, wood, 0, 0.18, 0, g, 20);
    hull.scale.set(0.9, 0.45, 2);
    box(1.4, 0.08, 2.6, stdMat(0x8d1530), 0, 0.48, 0, g);
    mesh(new THREE.TorusGeometry(1, 0.06, 6, 40), gold, 0, 0.52, 0, g).rotation.x = Math.PI / 2;
    g.children[g.children.length - 1].scale.set(0.86, 1.95, 1);
    return g;
  };

  const boats = [];
  for (let i = 0; i < 4; i++) {
    const b = source ? cloneDyn(source) : standIn();
    // the modelled rowboat carries its own bow lantern
    if (!source) cyl(0.03, 0.03, 1.2, gold, 0, 0.9, len * 0.42, b, 6);
    const lamp = glowSprite(0xffcf8a, 0.9, 0.95);
    lamp.position.set(0, 1.55, source ? 2.22 : len * 0.42);
    b.add(lamp);
    const wake = glowPool(0x69f0ff, len * 1.4, 0.22);
    wake.position.y = 0.03;
    b.add(wake);
    root.add(b);
    boats.push(b);
  }

  // Floating blossom lanterns along the course.
  const floats = [];
  for (let i = 0; i < 26; i++) {
    const s = (i / 26) * L;
    const t = course.tangent(s);
    const side = v3(t.z, 0, -t.x).normalize().multiplyScalar((i % 2 ? 1 : -1) * rand(2.4, 4.2));
    const sp = glowSprite(i % 3 ? 0xffa45c : 0xff7ac8, rand(0.5, 0.9), 0.9);
    sp.position.copy(course.point(s)).add(side).setY(0.22);
    root.add(sp);
    floats.push(sp);
  }

  // Fireflies that follow the rider.
  const flyBase = Array.from({ length: 50 }, () => v3(rand(-5, 5), rand(0.4, 3.2), rand(-4, 8)));
  const flies = glowPoints(flyBase, 0xd9ff9a, 0.16, 0.9);
  flies.visible = false;
  flies.frustumCulled = false;
  root.add(flies);

  let drift = 0;
  let ride = null;

  function place(b, s, t, phase) {
    course.point(s, b.position);
    b.position.y += Math.sin(t * 1.5 + phase) * 0.045;
    modelQuat(course.tangent(s), UP, b.quaternion);
    b.rotateZ(Math.sin(t * 1.1 + phase) * 0.03);
  }

  return {
    id: 'boat',
    pos: dock,
    ask: 'A slow boat past the waterfall and the crimson ship. Two may board, or one with a parasol. Come aboard is a question, stranger.',
    choices: [
      { label: 'Aboard. I\'ll do the talking.', value: 'talk' },
      { label: 'Aboard. Hush it is.', value: 'quiet' },
    ],

    ambient(dt, t) {
      drift = (drift + dt * 1.1) % L;
      boats.forEach((b, i) => {
        if (ride && i === 0) return;
        const s = ride ? ride.s + (i * L) / 4 : s0 + drift + (i * L) / 4;
        place(b, s, t, i * 2.1);
      });
      floats.forEach((f, i) => { f.position.y = 0.22 + Math.sin(t * 1.3 + i) * 0.05; });
    },

    start(session) {
      const v = clamp(L / 85, 1.5, 4);
      ride = { s: s0, d: 0, t: 0, v, line: 0, next: 1.5, quiet: session.choice === 'quiet', near: new Set(), splash: 0 };
      flies.visible = true;
      session.say('Captain Nima Corsen', ride.quiet ? 'Quiet, then. I will row the way a secret crosses a room.' : 'Cast off. Try to look as if you meant to be lucky.', 3);
      session.sfx('splash');
    },

    step(dt, t, session) {
      const r = ride;
      r.t += dt;
      const total = L;
      const ramp = clamp(r.t / 3, 0.15, 1) * clamp((total - r.d) / 5, 0.3, 1);
      r.d = Math.min(total, r.d + r.v * ramp * dt);
      r.s = s0 + r.d;
      place(boats[0], r.s, t, 0);

      const tan = course.tangent(r.s + 2);
      const eye = boats[0].position.clone().add(v3(0, 1.3, 0)).addScaledVector(course.tangent(r.s), -len * 0.18);
      const fwd = tan.setY(-0.04).normalize();
      session.view(eye, fwd, UP, 0);
      flies.position.set(eye.x, 0, eye.z);
      flies.rotation.y = Math.sin(r.t * 0.13) * 0.5 + Math.atan2(fwd.x, fwd.z);
      flies.material.opacity = 0.55 + 0.45 * Math.sin(r.t * 2.2);

      const say = (text, sec = 5.5) => { if (!r.quiet) session.say('Captain Nima Corsen', text, sec); };
      const near = (key, target, radius, text) => {
        if (!r.near.has(key) && Math.hypot(eye.x - target.x, eye.z - target.z) < radius) {
          r.near.add(key);
          r.next = r.t + 8;
          say(text);
          return true;
        }
        return false;
      };
      near('falls', FALLS, 22, 'The falls applaud themselves. Their noise will cover any sentence you would rather keep.');
      near('ship', SHIP, 17, 'The Crimson Excuse. She never sails. Her reasons are better than most alibis.');
      near('kiss', KISS, 17, 'The Siren\'s Kiss, off the bow. That grilled peach could start a loyal mutiny.');
      if (r.t >= r.next && r.line < NARRATION.length) {
        const fraction = r.d / total;
        if (r.line < NARRATION.length - 1 || fraction > 0.86) {
          say(NARRATION[r.line]);
          r.line += 1;
          r.next = r.t + Math.max(9, (total / r.v - 8) / NARRATION.length);
        }
      }
      if (Math.hypot(eye.x - FALLS.x, eye.z - FALLS.z) < 20) {
        r.splash -= dt;
        if (r.splash <= 0) { r.splash = rand(1.2, 2.2); session.sfx('splash', { volume: 0.45 }); }
      }
      session.hud(r.quiet ? 'Hushed water' : 'Captain\'s own tour', r.d / total);
      return r.d >= total - 0.05;
    },

    action: {
      label: () => (ride?.quiet ? 'Ask the captain to speak' : 'Keep the water quiet'),
      use(session) {
        if (!ride) return;
        ride.quiet = !ride.quiet;
        session.say('Captain Nima Corsen', ride.quiet ? 'Understood. Not a word from me until you want the weather again.' : 'Gladly. Where was I? Somewhere charming, and aimed at you.', 3);
      },
    },

    stop() {
      ride = null;
      flies.visible = false;
      drift = 0;
    },

    // a boat for two, rowed by modules/dates.js
    companion: {
      begin() {
        if (ride) return false;
        ride = { s: s0, companion: true };
        return true;
      },
      advance(distance, t) {
        ride.s = s0 + distance;
        place(boats[0], ride.s, t, 0);
        return boats[0];
      },
      end() {
        ride = null;
        drift = 0;
      },
    },
  };
}
