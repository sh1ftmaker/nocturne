// Fireworks in the Key of Gold, over Castle Encore.
import { TAU, rand, pick, v3, markPos, safe } from '../rides/kit.js';
import { FW_COLORS } from './sparks.js';

const GOLD = 0xffc24a, MAGENTA = 0xff2e9e, VIOLET = 0x9d5cff;

export function launchSites(ctx) {
  const marks = safe('marks', () => ctx.world.marks('FIREWORK'), []) || [];
  if (marks.length) return marks.map((m) => v3().copy(m.pos));
  return [-24, -12, 0, 12, 24].map((x) => v3(x, 10, -170 - (24 - Math.abs(x)) / 3));
}

export function createFinale(ctx, { sparks }) {
  const sites = launchSites(ctx).sort((a, b) => a.x - b.x);
  let next = 0, ground = 0, fired = new Set();

  const apex = (site, low = 62, high = 100) => v3(site.x * rand(1.4, 3) + rand(-12, 12), rand(low, high), site.z + rand(-8, 22));
  const shell = (i, kind, color, color2, low, high) => {
    const site = sites[((i % sites.length) + sites.length) % sites.length];
    sparks.shell(site, apex(site, low, high), kind, color, color2);
  };
  const anyShell = () => shell(Math.floor(rand(0, sites.length)));

  return {
    id: 'fireworks',
    speaker: 'The Night Bell',
    mascot: null,
    music: 'fireworks',
    center: markPos(ctx, 'SHOW', 'fireworks', [0, 0, 18]),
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
      // golden ground fountains along the castle foot
      ground -= dt;
      if (ground <= 0 && elapsed < D - 6) {
        ground = 2.4;
        sites.forEach((s, i) => sparks.fountain(s, i % 2 ? MAGENTA : GOLD, { count: 70, power: 26, spread: 2.2, size: 1, spanSeconds: 2.2, gravity: 12, life: 2 }));
      }

      cue('overture', 0.5, () => sites.forEach((s, i) => sparks.at(sparks.time + i * 0.22, () => shell(i, 'palm', GOLD, 0xfff0c8, 55, 70))));
      cue('hearts', D * 0.22, () => [0, 2, 4].forEach((i, k) => sparks.at(sparks.time + k * 0.55, () => shell(i, 'heart', MAGENTA, GOLD, 70, 92))));
      cue('rings', D * 0.4, () => sites.forEach((s, i) => sparks.at(sparks.time + i * 0.18, () => shell(i, 'ring', i % 2 ? VIOLET : 0x22e0ff, GOLD))));
      cue('willows', D * 0.55, () => sites.forEach((s, i) => sparks.at(sparks.time + Math.abs(i - 2) * 0.35, () => shell(i, 'willow', GOLD, GOLD, 75, 95))));
      cue('salvo', D - 16, () => {
        for (let k = 0; k < 34; k++) sparks.at(sparks.time + k * 0.17 + rand(0, 0.1), anyShell);
      });
      cue('name', D - 9, () => sparks.writeSky('NOCTURNE', v3(0, 96, -140), 118));
      cue('last', D - 6, () => {
        sites.forEach((s, i) => shell(i, 'willow', GOLD, GOLD, 52, 70));
        shell(2, 'heart', MAGENTA, GOLD, 118, 122);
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
      label: 'Aim your wish upward',
      use() {
        const p = ctx.player.position;
        const from = v3(p.x, 1, p.z).addScaledVector(ctx.player.forward(v3()), 4);
        const a = rand(0, TAU);
        sparks.shell(from, v3(from.x + Math.cos(a) * 6, 40, from.z + Math.sin(a) * 6), 'heart', MAGENTA, GOLD);
      },
    },
  };
}
