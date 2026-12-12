// What she knows about you. One record per mascot in the save (state key "heart"): how warm she is, how
// often you met, what the two of you did, whether you walked off on her. Nothing here is drawn; it shows
// in how forward she is, which holds she uses, and as one plain sentence in the journal.
import { CAST } from '../people/data.js';
import { personaOf, vrmOf } from '../people/vrmCast.js';

const blank = () => ({ warmth: 0, met: 0, walkedOff: 0, ignored: 0, did: {}, seen: [], last: null });

export function createHeart(ctx, dialogue) {
  const { state, bus } = ctx;
  // the old save kept one number per mascot under "affection"
  const all = () => {
    const h = state.get('heart', null);
    if (h) return h;
    const old = state.get('affection', {});
    const out = {};
    for (const id of Object.keys(old)) out[id] = { ...blank(), warmth: old[id], met: old[id] > 0 ? 1 : 0 };
    return out;
  };
  const tonight = { lands: new Set(), rides: new Set(), games: new Set(), met: new Set(), ate: 0, bought: 0, held: 0 };

  function write(id, fn) {
    const data = all();
    id = personaOf(id); // two bodies of one character remember you as one
    const rec = { ...blank(), ...data[id] };
    fn(rec);
    data[id] = rec;
    state.set('heart', data);
    return rec;
  }

  const levels = (id) => [...(dialogue[id]?.levels || [])].sort((a, b) => a.at - b.at);

  /** Keepsakes come with warmth: she hands over each one once. */
  function keepsakes(id, warmth) {
    const had = state.get('keepsakes', {}) || {};
    for (const level of levels(id)) {
      const key = `${personaOf(id)}:${level.at}`;
      if (warmth < level.at || had[key]) continue;
      had[key] = true;
      state.set('keepsakes', { ...had });
      if (level.keepsake) {
        ctx.inventory.add({ ...level.keepsake, kind: 'keepsake' });
        bus.emit('heart:keepsake', { id, keepsake: level.keepsake });
      }
    }
  }

  const heart = {
    tonight,
    rel(id) { return { ...blank(), ...all()[personaOf(id)] }; },
    warmth(id) { return all()[personaOf(id)]?.warmth || 0; },
    /** 0 strangers, 1 friendly, 2 close, 3 hers. Decides how physical she gets. */
    tier(id) { const w = heart.warmth(id); return w >= 55 ? 3 : w >= 25 ? 2 : w >= 8 ? 1 : 0; },
    warm(id, n) {
      if (!n) return heart.warmth(id);
      let delta = 0;
      const rec = write(id, (r) => {
        const v = Math.max(0, Math.min(100, r.warmth + n));
        delta = v - r.warmth;
        r.warmth = v;
      });
      if (delta) {
        bus.emit('heart:warmth', { id, value: rec.warmth, delta });
        if (delta > 0) keepsakes(id, rec.warmth);
      }
      return rec.warmth;
    },
    /** Something happened between you: met, walkedOff, ignored, or a deed (hug, carry, selfie...). */
    note(id, what) {
      write(id, (r) => {
        if (what === 'met') r.met++;
        else if (what === 'walkedOff') r.walkedOff++;
        else if (what === 'ignored') r.ignored++;
        else r.did[what] = (r.did[what] || 0) + 1;
        r.last = what;
      });
      if (what === 'met') tonight.met.add(id);
    },
    /** Conversation nodes she has already been through with you. */
    seen(id, node) { write(id, (r) => { if (!r.seen.includes(node)) r.seen.push(node); }); },
    hasSeen(id, node) { return (all()[personaOf(id)]?.seen || []).includes(node); },
    favourite() {
      let best = null;
      for (const id of Object.keys(CAST)) if (heart.warmth(id) > (best ? heart.warmth(best) : 0)) best = id;
      return best;
    },
    /** One plain sentence for the journal. */
    sentence(id) {
      const r = heart.rel(id);
      const name = CAST[id]?.short || vrmOf(id)?.short || id;
      if (!r.met) return `You have not met ${name}.`;
      const deeds = [['carry', 'carried you off'], ['hug', 'hugged you'], ['smush', 'sat on you'], ['wrap', 'wrapped you up'], ['drag', 'dragged you onto a ride'],
        ['pin', 'held you in place'], ['place', 'picked you up and moved you'], ['tug', 'fought over you'], ['block', 'stood in your way'],
        ['nook', 'sat with you in her corner'], ['dance', 'danced with you'], ['selfie', 'took a picture with you'], ['gift', 'ate what you brought her']];
      const top = deeds.filter(([k]) => r.did[k]).sort((a, b) => r.did[b[0]] - r.did[a[0]])[0];
      const feel = ['is still working you out', 'likes you', 'likes you a lot', 'has decided you are hers'][heart.tier(id)];
      const times = r.met === 1 ? 'once' : r.met === 2 ? 'twice' : `${r.met} times`;
      const deed = top ? ` She has ${top[1]}${r.did[top[0]] > 1 ? ` ${r.did[top[0]]} times` : ''}.` : '';
      const off = r.walkedOff > 1 ? ' You keep walking off on her.' : r.walkedOff === 1 ? ' You walked off on her once.' : '';
      return `You have met ${name} ${times}. She ${feel}.${deed}${off}`;
    },
  };

  bus.on('zone:enter', (e) => e?.zone && tonight.lands.add(e.zone));
  bus.on('ride:end', (e) => e?.id && tonight.rides.add(e.id));
  bus.on('game:end', (e) => e?.id && tonight.games.add(e.id));
  bus.on('food:eat', () => { tonight.ate++; });
  bus.on('shop:buy', () => { tonight.bought++; });
  return heart;
}
