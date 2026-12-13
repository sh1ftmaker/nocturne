// The guest and the mascots, together: her words in the world, the guest's gestures, what she remembers,
// conversation, and the holds. Publishes ctx.together (and ctx.heart, ctx.holds, ctx.talk).
// It has no update of its own: modules/mascots.js calls ctx.together.update(dt) before it poses anyone.
import * as THREE from 'three';
import { CAST, loadDialogue } from '../people/data.js';
import { webURL } from '../people/util.js';
import { recastDates, recastMoments } from '../people/recast.js';
import { newcomerOf as postOf } from '../people/vrmCast.js';
import { createCaption } from '../talk/caption.js';
import { createVoices } from '../talk/voices.js';
import { createGestures } from '../talk/gestures.js';
import { createHeart } from '../talk/heart.js';
import { createTalk } from '../talk/converse.js';
import { createHolds } from '../holds/engine.js';
import { createDirector } from '../holds/director.js';
import { createRouter } from '../holds/route.js';
import { createSpots } from '../holds/spots.js';
import carry from '../holds/modes/carry.js';
import hug from '../holds/modes/hug.js';
import smush from '../holds/modes/smush.js';
import pin from '../holds/modes/pin.js';
import place from '../holds/modes/place.js';
import wrap from '../holds/modes/wrap.js';
import drag from '../holds/modes/drag.js';
import block from '../holds/modes/block.js';
import tug from '../holds/modes/tug.js';
import specials from '../holds/modes/special.js';
import moments from '../holds/modes/moments.js';
import crew from '../holds/modes/crew.js';
import { sevenstep } from '../people/crewGames.js';

const MODES = [carry, hug, smush, pin, place, wrap, drag, block, tug, ...specials, ...moments, ...crew, sevenstep];

export default {
  id: 'together',

  async init(ctx) {
    const [dialogue, lines, dates, letGo] = await Promise.all([
      loadDialogue(),
      fetch(webURL('data/moments.json'), { cache: 'no-cache' }).then((r) => r.json()).then(recastMoments),
      fetch(webURL('data/dates.json'), { cache: 'no-cache' }).then((r) => r.json()).then(recastDates),
      // what the six say when a shake of the head makes them let go (the VRM mascots have theirs in data/vrm)
      fetch(webURL('data/let_go.json'), { cache: 'no-cache' }).then((r) => r.json()).catch(() => ({})),
    ]);
    for (const [id, said] of Object.entries(letGo)) if (lines[id] && !lines[id].let_go && !postOf(id)) lines[id].let_go = said;
    const voices = createVoices(ctx);
    ctx.voices = voices;
    const caption = createCaption({ root: ctx.ui.root, camera: ctx.camera, voices });
    const gestures = createGestures(ctx);
    const heart = createHeart(ctx, dialogue);
    const router = createRouter(ctx);
    const spots = createSpots(ctx, dates, router);
    spots.build();
    const holds = createHolds(ctx, { lines, caption, gestures, heart });
    for (const mode of MODES) holds.register(mode);

    const talk = createTalk(ctx, { dialogue, lines, caption, gestures, heart, holds });
    const director = createDirector(ctx, { holds, heart, talk, gestures, caption });
    const paused = () => !ctx.started || ctx.ui.isModalOpen();
    ctx.talk = talk;

    ctx.heart = heart;
    ctx.holds = holds;
    ctx.together = {
      caption, gestures, heart, holds, talk, director, lines, dialogue, dates,
      /** Her own corner: { pos, yaw, stand(d) } (d metres out of its open front). */
      nookOf(id) {
        const n = spots.nooks.get(id) || spots.nooks.get('plaza');
        if (!n) return null;
        return { pos: n.pos, yaw: n.yaw, local: n.local, stand: (d = 1.2) => (n.stand ? n.stand(d) : n.local(0, 0, d).setY(n.pos.y)) };
      },
      /** Every private corner: [{ key (her id, or a name), pos, yaw, local }]. */
      nooks: () => [...spots.nooks.values()],
      route: (from, to) => router.find(from.clone(), to.clone()),
      way: (from, to) => router.way(from.clone(), to.clone()),
      /** Room for somebody r metres round at a point: no wall, no post, no water. */
      room: (x, y, z, r) => router.free(x, y, z, r),
      /** The evenings out, for the journal's passport page (stamps date_<her>_<place>). */
      evenings: {
        stampName(stamp) {
          const m = /^date_([a-z]+)_([a-z]+)$/.exec(stamp);
          if (!m || !CAST[m[1]]) return null;
          const place = dates.places[m[2]];
          return `${CAST[m[1]].short} · ${m[2] === 'nook' ? dates.mascots[m[1]]?.nook || place?.label : place?.name || place?.label}`;
        },
        seal(stamp) {
          const m = /^date_([a-z]+)_([a-z]+)$/.exec(stamp);
          return m ? dates.places[m[2]]?.icon || null : null;
        },
        passport() {
          return {
            title: dates.ui.passport,
            ids: ctx.state.get('dates.done', []).map((k) => `date_${k}`),
            total: Object.values(dates.mascots).reduce((n, cfg) => n + cfg.places.filter((t) => cfg.scenes[t]).length, 0),
          };
        },
      },
      update(dt) {
        spots.cull(ctx.camera);
        const step = paused() ? 0 : dt;
        gestures.update(step);
        holds.update(step);
        talk.update(step);
        director.update(step);
        caption.update(step);
      },
    };

    // staging: __nk.hold('hug', 'knight') or ?hold=hug:knight puts any hold on any mascot
    ctx.hold = async (kind, id = 'knight', opts = {}) => {
      const m = ctx.mascots.get(id);
      if (!m) return { ok: false, reason: 'nobody' };
      talk.interrupt();
      if (opts.near !== false && Math.hypot(m.pos.x - ctx.player.position.x, m.pos.z - ctx.player.position.z) > 6) {
        const yaw = m.yaw;
        ctx.player.teleport(new THREE.Vector3(m.pos.x + Math.sin(yaw) * 2.6, m.pos.y, m.pos.z + Math.cos(yaw) * 2.6), yaw + Math.PI);
      }
      return holds.start(kind, id, opts);
    };
    const want = new URLSearchParams(location.search).get('hold');
    if (want) {
      const [kind, id] = want.split(':');
      // the VRM mascots join a while after the gate opens (modules/mascots.js)
      // (and a crew one after the other: wait for all of them)
      const here = () => { const m = ctx.mascots.get(id || 'knight'); return m && m.crew?.state !== 'coming'; };
      const go = (tries) => { if (here() || tries <= 0) ctx.hold(kind, id); else setTimeout(go, 500, tries - 1); };
      ctx.bus.on('park:ready', () => setTimeout(go, 1500, 120));
    }
  },
};
