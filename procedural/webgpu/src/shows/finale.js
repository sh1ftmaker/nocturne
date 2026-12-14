// Fireworks in the Key of Gold, over Castle Encore.
// Where it plays is the hub's data: the FIREWORK marks are the mortars, STAGE "fireworks" the castle they
// stand on, SHOW "fireworks" the place it is meant to be watched from. Every height and spread below is a
// share of the distance between the last two, so the display keeps its shape when the castle moves.
import { TAU, rand, pick, v3, markOf, safe } from '../rides/kit.js';
import { FW_COLORS } from './sparks.js';

const GOLD = 0xffc24a, MAGENTA = 0xff2e9e, VIOLET = 0x9d5cff;

/** The mortars: the FIREWORK marks, else five along the STAGE "fireworks" mark, else none. */
export function launchSites(ctx) {
  const marks = safe('marks', () => ctx.world.marks('FIREWORK'), []) || [];
  if (marks.length) return marks.map((m) => v3().copy(m.pos));
  const stage = markOf(ctx, 'STAGE', 'fireworks');
  if (!stage) return [];
  // across the stage's front (its yaw looks at the audience)
  const ax = Math.cos(stage.yaw), az = -Math.sin(stage.yaw);
  return [-2, -1, 0, 1, 2].map((i) => v3(stage.pos.x + ax * i * 11, stage.pos.y, stage.pos.z + az * i * 11));
}

export function createFinale(ctx, { sparks }) {
  const sites = launchSites(ctx).sort((a, b) => a.x - b.x);
  if (!sites.length) {
    console.debug('[shows] no FIREWORK or STAGE "fireworks" marks in the hub data: no fireworks tonight');
    return null;
  }
  const middle = sites.reduce((sum, s) => sum.add(s), v3()).divideScalar(sites.length);
  const stage = markOf(ctx, 'STAGE', 'fireworks')?.pos.clone() || middle.clone();
  const seat = markOf(ctx, 'SHOW', 'fireworks');
  const spawn = markOf(ctx, 'SPAWN', 'player');
  const b = ctx.world.bounds; // with no SHOW mark it plays to the arrival, or to the middle of the park
  const view = seat?.pos.clone() || spawn?.pos.clone() || v3((b.x0 + b.x1) / 2, stage.y, (b.z0 + b.z1) / 2);
  // towards the audience, and across their view
  const to = v3(view.x - stage.x, 0, view.z - stage.z);
  const reach = Math.max(40, to.length());
  to.normalize();
  const across = v3(-to.z, 0, to.x);
  let width = 1;
  for (const s of sites) width = Math.max(width, Math.abs(v3().subVectors(s, middle).dot(across)));
  // the widest shell bursts this far to the side of the middle one
  const fan = (0.37 * reach) / width;

  sparks.skyOver(stage);

  let next = 0, ground = 0, fired = new Set();

  /** Burst point over a mortar: low and high are shares of the viewing distance above it. */
  const apex = (site, low = 0.27, high = 0.47) => {
    const side = v3().subVectors(site, middle).dot(across);
    return v3(site.x, site.y + rand(low, high) * reach, site.z)
      .addScaledVector(across, side * (fan * rand(0.47, 1) - 1) + rand(-0.06, 0.06) * reach)
      .addScaledVector(to, rand(-0.04, 0.115) * reach);
  };
  const shell = (i, kind, color, color2, low, high) => {
    const site = sites[((i % sites.length) + sites.length) % sites.length];
    sparks.shell(site, apex(site, low, high), kind, color, color2);
  };
  const anyShell = () => shell(Math.floor(rand(0, sites.length)));
  const centre = Math.floor(sites.length / 2);

  return {
    id: 'fireworks',
    speaker: 'The Night Bell',
    mascot: null,
    music: 'fireworks',
    center: view,
    hear: 1000,
    watch: 1000, // visible from the whole park

    start() { next = 1; ground = 0; fired = new Set(); },

    update(dt, elapsed, t, duration) {
      const cue = (key, at, fn) => { if (elapsed >= at && !fired.has(key)) { fired.add(key); if (elapsed - at < 3) fn(); } };
      const D = Math.max(40, duration);

      // steady volleys that quicken
      next -= dt;
      if (next <= 0 && elapsed < D - 16) {
        next = rand(0.5, 1.1) * (elapsed < D * 0.35 ? 1.2 : 0.75);
        anyShell();
        if (Math.random() < 0.3) anyShell();
      }
      // golden fountains at the mortars
      ground -= dt;
      if (ground <= 0 && elapsed < D - 6) {
        ground = 2.4;
        sites.forEach((s, i) => sparks.fountain(s, i % 2 ? MAGENTA : GOLD, { count: 70, power: 26, spread: 2.2, size: 1, spanSeconds: 2.2, gravity: 12, life: 2 }));
      }

      cue('overture', 0.5, () => sites.forEach((s, i) => sparks.at(sparks.time + i * 0.22, () => shell(i, 'palm', GOLD, 0xfff0c8, 0.23, 0.31))));
      cue('hearts', D * 0.22, () => [0, 2, 4].forEach((i, k) => sparks.at(sparks.time + k * 0.55, () => shell(i, 'heart', MAGENTA, GOLD, 0.31, 0.42))));
      cue('rings', D * 0.4, () => sites.forEach((s, i) => sparks.at(sparks.time + i * 0.18, () => shell(i, 'ring', i % 2 ? VIOLET : 0x22e0ff, GOLD))));
      cue('willows', D * 0.55, () => sites.forEach((s, i) => sparks.at(sparks.time + Math.abs(i - centre) * 0.35, () => shell(i, 'willow', GOLD, GOLD, 0.34, 0.44))));
      cue('salvo', D - 16, () => {
        for (let k = 0; k < 34; k++) sparks.at(sparks.time + k * 0.17 + rand(0, 0.1), anyShell);
      });
      // the name, written over the castle a little way towards the audience
      cue('name', D - 9, () => sparks.writeSky('NOCTURNE', stage.clone().addScaledVector(to, 0.18 * reach).setY(stage.y + 0.445 * reach), 0.61 * reach));
      cue('last', D - 6, () => {
        sites.forEach((s, i) => shell(i, 'willow', GOLD, GOLD, 0.22, 0.31));
        shell(centre, 'heart', MAGENTA, GOLD, 0.56, 0.58);
        safe('cheer', () => { ctx.audio.sfx('cheer'); ctx.audio.sfx('applause'); });
      });
    },

    stop() {},

    /** A small courtesy volley, e.g. for the view from the top of the wheel. */
    salute() {
      for (let k = 0; k < 8; k++) {
        sparks.at(sparks.time + k * 0.7, () => shell(k, pick(['heart', 'peony', 'ring', 'willow']), pick(FW_COLORS), GOLD));
      }
    },

    action: {
      label: 'Launch a heart firework',
      use() {
        const p = ctx.player.position;
        const from = v3(p.x, p.y + 1, p.z).addScaledVector(ctx.player.forward(v3()), 4);
        const a = rand(0, TAU);
        sparks.shell(from, v3(from.x + Math.cos(a) * 6, from.y + 39, from.z + Math.sin(a) * 6), 'heart', MAGENTA, GOLD);
      },
    },
  };
}
