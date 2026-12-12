// Stolen Tide: a slow boat with Captain Nima narrating.
import * as THREE from 'three';
import {
  TAU, clamp, lerp, rand, v3, UP, mesh, box, cyl, ball, stdMat, glowSprite, glowPool, glowPoints, goldMat,
  markOf, nodeOf, pathOf, pathOr, sampleCurve, cloneDynMany, localBox, modelQuat, stow, waters, waterAt, afloat, safe,
} from './kit.js';

// The boat rides this far above the water, lanterns float this far above it.
const FREEBOARD = 0.06;
const LANTERN = 0.22;

const NARRATION = [
  'Step in. I row, you look.',
  'Lanterns on your left. Port side, if you want to sound like a sailor.',
  'This is the Stolen Tide. Best ride in the park. I\'m biased.',
  'I polish these gold buttons every night, in case someone\'s looking.',
  'I\'m taking the long way round. You don\'t mind.',
  'You don\'t have to talk. I like the quiet out here too.',
  'Dock ahead. Mind your step getting off.',
];

/**
 * Where the land's waterfall meets the water the boat is on, from the water system's WATERFALL marks
 * (docs/water/AUTHORING.md: pos = the middle of the lip, yaw = the way it falls, props.drop and props.out).
 * Of the falls in this land that come down to this water (drains that fall away below it do not count), the
 * widest. Null when there is none.
 */
function fallFoot(ctx, zone, sea) {
  let best = null, size = 0;
  for (const m of safe('falls', () => ctx.world.marks('WATERFALL'), []) || []) {
    const p = m.props || {};
    const drop = Number(p.drop) || 0;
    if (m.zone !== zone || Math.abs(m.pos.y - drop - sea) > 1.5) continue;
    const top = p.top;
    const width = Array.isArray(top) && top.length === 2 ? Math.hypot(top[0][0] - top[1][0], top[0][2] - top[1][2]) : Number(p.width) || 1;
    const s = width * (Number(p.amount) || 1);
    if (s <= size) continue;
    size = s;
    const out = Number(p.out) || clamp(drop * 0.3, 0.4, 2.5);
    best = v3(m.pos.x + Math.sin(m.yaw) * out, sea, m.pos.z + Math.cos(m.yaw) * out);
  }
  return best;
}

export function createBoat(ctx) {
  // everything hangs on the land's own data: the PATH is the course, the RIDE mark the dock, the WATER marks
  // the level the boats and lanterns float at
  const berth = markOf(ctx, 'RIDE', 'boat');
  const pivot = markOf(ctx, 'DYN', 'boat');
  const sheets = waters(ctx);
  let path = pathOf(ctx, 'boat');
  if (!path) {
    // no course: circle the sheet of water the dock stands at
    const at = berth?.pos || pivot?.pos;
    const sheet = at ? waterAt(ctx, at.x, at.z, 30, sheets) : null;
    const loop = sheet ? Array.from({ length: 16 }, (_, i) => {
      const a = Math.PI + (i / 16) * TAU;
      return [sheet.centre.x + Math.cos(a) * (sheet.x1 - sheet.x0) * 0.36, sheet.y + FREEBOARD, sheet.centre.z + Math.sin(a) * (sheet.z1 - sheet.z0) * 0.36];
    }) : null;
    path = pathOr(ctx, 'boat', loop, true);
  }
  if (!path) {
    console.warn('[boat] no PATH "boat" and no WATER by a RIDE or DYN "boat" mark: Stolen Tide stays ashore');
    return null;
  }

  const root = new THREE.Group();
  root.name = 'rides_boat';
  ctx.scene.add(root);

  const course = sampleCurve(path.curve, path.closed, 0.8);
  // float on the water where the land says there is water, at the course's own height elsewhere (a tunnel)
  const level = (p) => waterAt(ctx, p.x, p.z, 0, sheets)?.y ?? p.y - FREEBOARD;
  for (const p of course.pts) p.y = level(p) + FREEBOARD;
  const L = course.length;
  const dock = v3().copy(berth?.pos || pivot?.pos || course.pts[0]);
  const s0 = course.nearest(dock);
  const zone = berth?.zone || pivot?.zone || ctx.world.zoneAt(course.pts[0]);
  const sea = level(course.point(s0));

  // What the captain points out, each found by its mark: the falls (WATERFALL), the Crimson Excuse (the swing
  // ship's DYN pivot, else its RIDE mark) and the Kiss (STALL). A beat whose mark is not there is left out.
  const reach = clamp(L / 11, 6, 20);
  const beats = [
    ['falls', fallFoot(ctx, zone, sea), 'The waterfall. It\'s loud, so if you want to tell me something, now\'s your chance.'],
    ['ship', (markOf(ctx, 'DYN', 'swing_ship') || markOf(ctx, 'RIDE', 'swingship'))?.pos, 'That\'s my ship, The Crimson Excuse. She\'s never left this lagoon.'],
    ['kiss', markOf(ctx, 'STALL', 'sirens_kiss')?.pos, 'The Siren\'s Kiss, off the bow. Get the grilled peach.'],
  ].filter(([key, at]) => {
    if (!at) console.warn(`[boat] nothing in the ${zone} data to find the "${key}" by: the captain skips that line`);
    return !!at;
  }).map(([key, at, text]) => {
    let pass = Infinity; // how close the course comes
    for (const c of course.pts) pass = Math.min(pass, Math.hypot(c.x - at.x, c.z - at.z));
    // the line is due where the boat first comes within reach of it, counted from the dock
    const radius = pass + reach;
    let due = 0;
    while (due < L && Math.hypot(course.point(s0 + due).x - at.x, course.point(s0 + due).z - at.z) >= radius) due += course.ds;
    return { key, at, text, radius, due: Math.max(due, 8) };
  });
  const falls = beats.find((b) => b.key === 'falls') || null;

  const source = nodeOf(ctx, 'DYN__boat');
  let len = 3.6;
  if (source) {
    const b = localBox(source);
    if (!b.isEmpty()) len = clamp(b.max.z - b.min.z, 2, 7);
    stow(source);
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

  const copies = source ? cloneDynMany(source, 4, root) : null; // one draw per material for the fleet
  const boats = [];
  for (let i = 0; i < 4; i++) {
    const b = copies ? copies[i] : standIn();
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

  // Floating blossom lanterns along the course, on open water only.
  const floats = [];
  for (let i = 0; i < 26; i++) {
    const s = (i / 26) * L;
    const t = course.tangent(s);
    const out = v3(t.z, 0, -t.x).normalize();
    const at = course.point(s);
    const far = (i % 2 ? 1 : -1) * rand(2.4, 4.2);
    // to one side of the boats if there is room, else the other, else closer in, else on the course itself
    const offset = [far, -far, far / 2, -far / 2].find((d) => afloat(ctx, at.x + out.x * d, at.z + out.z * d, sheets)) ?? 0;
    const sp = glowSprite(i % 3 ? 0xffa45c : 0xff7ac8, rand(0.5, 0.9), 0.9);
    sp.position.copy(at).addScaledVector(out, offset);
    sp.userData.y = level(sp.position) + LANTERN;
    sp.position.y = sp.userData.y;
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
    choices: [
      { label: 'With the tour', value: 'talk' },
      { label: 'Quiet', value: 'quiet' },
    ],

    ambient(dt, t) {
      drift = (drift + dt * 1.1) % L;
      boats.forEach((b, i) => {
        if (ride && i === 0) return;
        const s = ride ? ride.s + (i * L) / 4 : s0 + drift + (i * L) / 4;
        place(b, s, t, i * 2.1);
      });
      floats.forEach((f, i) => { f.position.y = f.userData.y + Math.sin(t * 1.3 + i) * 0.05; });
    },

    start(session) {
      const v = clamp(L / 85, 1.5, 4);
      ride = { s: s0, d: 0, t: 0, v, line: 0, next: 1.5, quiet: session.choice === 'quiet', near: new Set(), splash: 0 };
      flies.visible = true;
      session.say('Captain Nima Corsen', ride.quiet ? 'Quiet it is. Just the oars, then.' : 'Off we go. Sit back.', 3);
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
      if (session.company) { // on the thwart ahead of yours, facing you; the course stays in sight beside her
        const b = boats[0], on = v3(0, 0, 1).applyQuaternion(b.quaternion), side = v3(1, 0, 0).applyQuaternion(b.quaternion);
        const at = b.position.clone().addScaledVector(UP, 0.58).addScaledVector(on, 0.82 - len * 0.18).addScaledVector(side, 0.2);
        eye.addScaledVector(on, -0.5).addScaledVector(side, -0.15);
        session.seat('sit', at, v3().subVectors(eye, at).setY(0), UP);
      }
      session.view(eye, fwd, UP, 0);
      flies.position.set(eye.x, boats[0].position.y, eye.z);
      flies.rotation.y = Math.sin(r.t * 0.13) * 0.5 + Math.atan2(fwd.x, fwd.z);
      flies.material.opacity = 0.55 + 0.45 * Math.sin(r.t * 2.2);

      const say = (text, sec = 5.5) => { if (!r.quiet) session.say('Captain Nima Corsen', text, sec); };
      for (const b of beats) {
        if (r.near.has(b.key) || r.d < b.due) continue;
        r.near.add(b.key);
        r.next = r.t + 8;
        say(b.text);
      }
      // her small talk waits when a landmark is about to come up
      const landmarkSoon = beats.some((b) => !r.near.has(b.key) && b.due - r.d < r.v * 6);
      if (r.t >= r.next && r.line < NARRATION.length && !landmarkSoon) {
        const fraction = r.d / total;
        if (r.line < NARRATION.length - 1 || fraction > 0.86) {
          say(NARRATION[r.line]);
          r.line += 1;
          r.next = r.t + Math.max(9, (total / r.v - 8) / NARRATION.length);
        }
      }
      if (falls && Math.hypot(eye.x - falls.at.x, eye.z - falls.at.z) < falls.radius) {
        r.splash -= dt;
        if (r.splash <= 0) { r.splash = rand(1.2, 2.2); session.sfx('splash', { volume: 0.45 }); }
      }
      session.hud(r.quiet ? 'Quiet ride' : 'Captain\'s tour', r.d / total);
      return r.d >= total - 0.05;
    },

    action: {
      label: () => (ride?.quiet ? 'Ask Nima to talk' : 'Ask for quiet'),
      use(session) {
        if (!ride) return;
        ride.quiet = !ride.quiet;
        session.say('Captain Nima Corsen', ride.quiet ? 'Sure. I\'ll stop talking.' : 'Happy to. Where was I?', 3);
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
