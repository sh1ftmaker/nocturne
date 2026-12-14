// Everything in a generated park that moves with its air: reads data/motion.json and .bin (parkgen/motion.py) and starts the wind
// (wind.js), what swings in it (sway.js), mist and smoke (air.js), what drifts (floats.js) and what travels or runs (movers.js).
// All of it is a function of one clock, which stands still while the pause sheet is open.
//   ?motion=0 in the address shows the park without it. Who asks the system for less motion gets light gusts and hardly any drift.
import { createAir } from './air.js';
import { createFloats } from './floats.js';
import * as leaves from './leaves.js';
import { createMovers, loadMovers } from './movers.js';
import { createSway } from './sway.js';
import { createWind, mapsOf, WIND_PARS } from './wind.js';

export async function createMotion(ctx) {
  return null; // Golden Checkpoint has no motion.json/movers.json (avoids 404 console spam)
  const ask = new URLSearchParams(location.search).get('motion');
  if (ask === '0') return null;
  let J, B, M;
  try {
    [J, B, M] = await Promise.all([fetch('data/motion.json', { cache: 'no-cache' }).then((r) => r.json()), fetch('data/motion.bin', { cache: 'no-cache' }).then((r) => r.arrayBuffer()), loadMovers()]);
  } catch (e) { console.warn('[motion] no data', e); return null; }
  const calm = ask === 'calm' || (ask !== '1' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches);
  const maps = mapsOf(J, B), wind = createWind(J, maps), parts = [];
  wind.uniforms.uWind.value.y = calm ? 0.35 : 1;
  if (leaves.leafWind) Object.assign(leaves.leafWind, { uniforms: wind.uniforms, pars: WIND_PARS });
  const motion = { data: J, maps, wind, calm, parts, time: 0, seek(t) { motion.time = t; } };
  const start = (name, make) => { try { const p = make(); if (p) { motion[name] = p; parts.push(p); } } catch (e) { console.error(`[motion] ${name} failed`, e); } };
  start('sway', () => createSway(ctx, J, wind, maps));
  start('air', () => createAir(ctx, J, wind, maps));
  start('floats', () => createFloats(ctx, J, wind, maps, calm));
  start('movers', () => createMovers(ctx, J, M, wind));
  const petals = ctx.scene.getObjectByName('particles_ambient');       // the same petals in every land: each now has its own
  if (petals) petals.visible = false;
  motion.update = (dt) => {
    if (!ctx.pause?.active) motion.time += dt;
    const t = motion.time;
    wind.uniforms.uWind.value.x = t;
    for (const p of parts) p.update?.(p === motion.sway ? t : dt, calm ? 0.4 : 1);
  };
  motion.update(0);
  return motion;
}
