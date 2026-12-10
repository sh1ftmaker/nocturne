// Quest progress, rewards and passport groupings.
import { MASCOTS, SPOTS, toast, sfx } from './common.js';

export const GROUPS = {
  zone: Object.keys(SPOTS.STAMP),
  ride: Object.keys(SPOTS.RIDE),
  show: Object.keys(SPOTS.SHOW),
  mascot: Object.keys(MASCOTS),
};

export const FINALE_AT = 60;

export function progress(ctx, park, q) {
  const target = q.target || 'any';
  const need = Math.max(1, q.count || 1);
  const has = (id) => (ctx.passport.has(id) ? 1 : 0);
  const group = GROUPS[target.replace(/s$/, '')];
  let value = 0;
  if (q.type === 'stamp') {
    if (group) value = group.filter(has).length;
    else if (target === 'any') value = Object.values(GROUPS).flat().filter(has).length;
    else value = has(target);
  } else if (q.type === 'ride') {
    value = target === 'any' ? GROUPS.ride.filter(has).length : has(target) * need;
  } else if (q.type === 'game') {
    const played = ctx.state.get('games.played', {});
    value = target === 'any' ? Object.keys(played).length : played[target] || 0;
  } else if (q.type === 'item') {
    const bought = ctx.state.get('shops.bought', {});
    if (target === 'food' || target === 'any') {
      const food = new Set(Object.values(park.stalls).flatMap((s) => s.items.map((i) => i.id)));
      value = Object.keys(bought).filter((id) => target === 'any' || food.has(id)).length;
    } else value = bought[target] || (ctx.inventory.has(target) ? 1 : 0);
  } else if (q.type === 'affection') {
    const all = Object.keys(MASCOTS).map((id) => ctx.affection.get(id));
    if (target === 'any') value = Math.max(...all);
    else if (target === 'all') value = Math.min(...all);
    else value = ctx.affection.get(target);
  }
  return { value: Math.min(value, need), need, done: value >= need };
}

export const questDone = (ctx) => ctx.state.get('quests.done', []);

// Pays out anything newly finished.
export function checkQuests(ctx, park) {
  const done = questDone(ctx);
  let changed = false;
  for (const q of park.quests) {
    if (done.includes(q.id) || !progress(ctx, park, q).done) continue;
    done.push(q.id);
    changed = true;
    const reward = typeof q.reward === 'number' ? q.reward : q.reward?.glimmers || 10;
    ctx.state.set('quests.done', done);
    ctx.wallet.earn(reward);
    toast(ctx, `Quest complete: ${q.title} · +${reward} glimmers. Preen.`);
    sfx(ctx, 'win');
  }
  return changed;
}
