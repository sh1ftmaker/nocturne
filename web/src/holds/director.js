// Who grabs the guest, and when. Three kinds of reason:
//   initiative  she has been talking to you for a while and wants more than talk
//   reaction    you walked off mid-sentence, ignored her twice, looked at somebody else, stood on her stage,
//               waved, offered a hand, reached out
//   invitation  you nodded at her: a hug, a ride in her arms or a walk by the hand, whichever comes up
//   place       you are by the bench in her corner, her ride, the way out of her land
// Holds are the point of the game, so one comes along every minute or two while you are near mascots, but
// never back to back and never during a ride, a game, a shop, a show you are watching or the photo mode.
import { CAST, MASCOT_IDS } from '../people/data.js';
import { VRM_IDS, vrmOf } from '../people/vrmCast.js';
import { flatDist, pick, rand } from '../people/util.js';

// what each of them does on her own initiative, and how close you have to be first (heart.tier)
const REPERTOIRE = {
  knight: [['pin', 0], ['place', 0], ['hug', 1], ['wrap', 1], ['drag', 1], ['rise', 2], ['carry', 2]],
  roxy: [['armrest', 0], ['block', 0], ['place', 0], ['hug', 1], ['drag', 1], ['smush', 1], ['carry', 2]],
  witch: [['pin', 0], ['hat', 0], ['block', 0], ['hug', 1], ['wrap', 1], ['drag', 1], ['carry', 2]],
  pirate: [['cling', 0], ['hug', 0], ['wrap', 1], ['drag', 1], ['smush', 1], ['carry', 1]],
  princess: [['preen', 0], ['place', 0], ['block', 0], ['hug', 1], ['smush', 1], ['drag', 1], ['carry', 2]],
  valkyrie: [['pin', 0], ['inspect', 0], ['place', 0], ['hug', 1], ['smush', 1], ['drag', 1], ['carry', 2]],
};
// what she does about it
const REACT = {
  walkedOff: { knight: 'hug', roxy: 'carry', witch: null, pirate: 'carry', princess: 'block', valkyrie: 'pin' },
  ignored: { knight: 'pin', roxy: 'block', witch: 'pin', pirate: 'hug', princess: 'preen', valkyrie: 'pin' },
  jealous: { knight: 'wrap', roxy: 'armrest', witch: 'hat', pirate: 'carry', princess: 'preen', valkyrie: 'hug' },
  wave: { knight: 'hug', princess: 'hug', pirate: 'hug' },
  offer: { knight: 'carry' },
  touch: { knight: 'hug', roxy: 'hug', witch: 'hug', pirate: 'hug', princess: 'hug', valkyrie: 'hug' },
  stage: { knight: 'place', roxy: 'place', witch: 'place', pirate: 'place', princess: 'place', valkyrie: 'carry' },
  leaving: { witch: 'block', princess: 'block', roxy: 'block' },
};
// the ride each of them drags you onto, and the land she will not let you leave unseen
export const RIDE_OF = { knight: 'carousel', roxy: 'coaster', witch: 'ferris', pirate: 'swingship' };
const LAND_OF = { knight: 'court', valkyrie: 'court', roxy: 'circuit', witch: 'hexwood', pirate: 'lagoon', princess: 'revue' };
const MIN_GAP = 22;
const CROWD_GAP = 40; // seconds since the last hold (anybody's) after which a crew standing round the guest has ideas
// the VRM mascots bring their own (people/vrmCast.js holds, react); everything else about them is the same
// (also one who has taken over a post: what the old one did there is not hers)
const repertoire = (id) => vrmOf(id)?.holds || REPERTOIRE[id] || [];
const reaction = (why, id) => (vrmOf(id) ? vrmOf(id).react : { [why]: REACT[why]?.[id] })[why] || null;
// with others of her crew at hand (holds/modes/crew.js) she asks them to join in, most of the time
const TOGETHER = { hug: 'grouphug', carry: 'groupcarry' };
const WITH_OTHERS = 0.8;
// what a nod at her asks for: one of these, the first of each row that she has (her own way of doing it)
const INVITED = [['hug'], ['carry'], ['hands', 'drag']];
const REFUSED_FOR = 75; // seconds a shake in a hold keeps her hands off, unless the guest asks for them
const memoryOf = (id) => vrmOf(id)?.crew || id; // a crew does not repeat itself either
const EVERYONE = new Set([...MASCOT_IDS, ...VRM_IDS]);

export function createDirector(ctx, { holds, heart, talk, gestures, caption }) {
  const { bus, player } = ctx;
  let clock = 0;
  let nextAt = rand(18, 30); // first initiative hold comes early: it is the point
  let queued = null; // a reaction waiting for its moment: { kind, id, opts, until }
  let showOn = null;
  let gameOn = false;
  let check = 0;
  let still = 0;
  const used = new Map(); // id -> recent kinds
  const jealousAt = new Map();
  const refused = new Map(); // id -> until when: the guest shook their head at her
  const invitedTo = new Map(); // id -> the row of INVITED last time
  const saidNo = (id) => (refused.get(memoryOf(id)) || 0) > clock;
  const byHerBench = (id) => { const n = ctx.together.nookOf(id); return !!n && flatDist(n.pos, player.position) < 6 && Math.abs(n.pos.y - player.position.y) < 1.5; };

  const blocked = () => !ctx.started || ctx.ui.isModalOpen() || !!ctx.rides?.active || gameOn || !!ctx.photo?.active
    || (player.isLocked() && !holds.active) || watching();
  function watching() {
    if (!showOn) return false;
    const mark = ctx.world.mark('SHOW', showOn);
    return !!mark && flatDist(mark.pos, player.position) < 14;
  }
  const near = (id, d) => { const m = ctx.mascots.get(id); return !!m && flatDist(m.pos, player.position) < d && Math.abs(m.pos.y - player.position.y) < 4; };
  const can = (kind, id, opts) => { const mode = holds.mode(kind); return !!mode && mode.can?.(ctx, id, opts) !== false && !(mode.styles && !mode.styles[id] && mode.only); };

  function remember(id, kind) {
    const list = used.get(memoryOf(id)) || [];
    list.push(kind);
    if (list.length > 3) list.shift();
    used.set(memoryOf(id), list);
  }

  /** The VRM mascot the guest is with, if any: they have no conversation of ctx.talk's to go by. */
  function company() {
    let best = null;
    for (const id of VRM_IDS) {
      const m = ctx.mascots.get(id);
      if (m && m.company > 0 && near(id, 5) && (!best || m.company > best.company)) best = m;
    }
    return best;
  }

  async function run(kind, id, opts = {}, asked = false) {
    if (holds.active || blocked() || !can(kind, id, opts) || (!asked && saidNo(id))) return null;
    talk.interrupt();
    remember(id, kind);
    const result = await holds.start(kind, id, opts);
    nextAt = clock + rand(70, 105);
    // back on your feet: she carries on talking if you are still there
    if (result.ok && !result.no && !ctx.rides?.active && near(id, 4.5) && !talk.active) talk.begin(id, 'resume');
    return result;
  }

  /** Whom a nod is meant for: the one talking to the guest, or whoever they are facing, or who stands right by them. */
  function nodded() {
    if (talk.active) return talk.active;
    let best = null, least = Infinity;
    const p = player.position, f = player.forward();
    for (const id of EVERYONE_HERE()) {
      const m = ctx.mascots.get(id);
      if (!near(id, 9) || m.state === 'held' || m.state === 'hold' || !m.root.visible) continue;
      const d = flatDist(m.pos, p) || 0.01;
      const off = Math.acos(Math.min(1, Math.max(-1, ((m.pos.x - p.x) * f.x + (m.pos.z - p.z) * f.z) / d)));
      if (off > (d < 3 ? 0.9 : 0.35)) continue;
      if (d + off * 4 < least) { least = d + off * 4; best = id; }
    }
    return best;
  }
  const EVERYONE_HERE = () => ctx.mascots.list().map((m) => m.id).filter((id) => EVERYONE.has(id));

  /** What she makes of it: a hug, a carry or a hand, not the same as last time. */
  function invitation(id) {
    const has = repertoire(id).map(([kind]) => kind);
    const rows = INVITED.map((row) => row.find((kind) => has.includes(kind) && can(kind, id))).map((kind, i) => ({ kind, i })).filter((x) => x.kind);
    const fresh = rows.filter((x) => x.i !== invitedTo.get(memoryOf(id)));
    const got = pick(fresh.length ? fresh : rows);
    if (!got) return null;
    invitedTo.set(memoryOf(id), got.i);
    refused.delete(memoryOf(id));
    const m = ctx.mascots.get(id);
    if (m.crew) m.crew.welcome(); else m.declined = 0;
    const all = TOGETHER[got.kind];
    return all && can(all, id) && Math.random() < WITH_OTHERS ? all : got.kind;
  }

  /** A reaction: it happens as soon as it decently can, or not at all. */
  function react(why, id, opts = {}) {
    let kind = opts.kind || reaction(why, id);
    if (TOGETHER[kind] && can(TOGETHER[kind], id) && Math.random() < WITH_OTHERS) kind = TOGETHER[kind];
    if (!kind || !EVERYONE.has(id) || !can(kind, id, opts)) return false;
    if (why === 'touch' || why === 'wave' || why === 'offer') refused.delete(memoryOf(id)); else if (saidNo(id)) return false;
    if (queued && queued.until > clock && queued.why !== 'touch') return false;
    // walking off on her is answered even right after a hold: that is the moment it matters
    queued = { kind, id, opts, why, until: clock + (why === 'walkedOff' ? 14 : 9) };
    return true;
  }

  function initiative(id) {
    const tier = heart.tier(id);
    const recent = used.get(memoryOf(id)) || [];
    let list = repertoire(id).filter(([kind, min]) => tier >= min && !recent.includes(kind) && can(kind, id));
    if (!list.length) return null;
    const together = list.filter(([kind]) => Object.values(TOGETHER).includes(kind));
    if (together.length && Math.random() < WITH_OTHERS) list = together;
    // the closer you two are, the more she reaches for the big ones
    const top = Math.max(...list.map(([, min]) => min));
    const best = list.filter(([, min]) => min >= top - 1);
    return pick(best)[0];
  }

  bus.on('show:start', (e) => { showOn = e?.id || null; });
  bus.on('show:end', () => { showOn = null; });
  bus.on('game:start', () => { gameOn = true; });
  bus.on('game:end', () => { gameOn = false; });
  bus.on('ride:start', () => holds.abort());
  bus.on('photo:start', () => holds.abort());
  bus.on('talk:left', ({ id, mid }) => { if (mid || heart.rel(id).walkedOff > 1) react('walkedOff', id); });
  bus.on('talk:ignored', ({ id, times }) => { if (times >= 2 || heart.rel(id).ignored >= 2) react('ignored', id); });
  bus.on('talk:back', ({ id }) => { if (id === 'knight' || id === 'princess') react('touch', id); });
  bus.on('talk:cue', ({ id, kind }) => {
    if (can(kind, id)) queued = { kind, id, opts: {}, why: 'cue', until: clock + 25 };
  });
  bus.on('talk:closing', ({ id }) => {
    if (queued?.why === 'cue') return;
    // she would rather end on a hold than on a goodbye
    if (clock >= nextAt - 25 && holds.quiet > MIN_GAP) { const kind = initiative(id); if (kind) queued = { kind, id, opts: {}, why: 'closing', until: clock + 4 }; }
  });
  bus.on('hold:end', ({ id, others = [], no }) => {
    if (!no) return;
    for (const who of [id, ...others]) {
      refused.set(memoryOf(who), clock + REFUSED_FOR);
      const m = ctx.mascots.get(who);
      if (m) m.talkCooldown = 15; // and she does not start talking again at once either
    }
    queued = null;
  });
  bus.on('guest:verb', ({ verb }) => {
    if (verb === 'shake' && queued?.why === 'nod') queued = null; // changed their mind
    if (verb === 'nod') {
      // a yes to a question is talk/converse.js's, which asks invite() itself
      if (holds.active || blocked() || (talk.active && gestures.waiting)) return;
      const id = nodded();
      const kind = id && invitation(id);
      if (kind) queued = { kind, id, opts: {}, why: 'nod', at: clock + 0.55, until: clock + 6 }; // the nod is seen first
      return;
    }
    const id = talk.active || (gestures.gaze.seconds > 0.3 ? gestures.gaze.id : null) || company()?.id;
    if (!id || !near(id, 9) || !reaction(verb, id)) return;
    if (verb === 'touch' && !near(id, 2.6)) return;
    if (heart.tier(id) >= (verb === 'offer' ? 1 : 0)) react(verb, id);
  });
  bus.on('zone:enter', ({ zone }) => {
    // walking out of her land after ignoring her: she is in the arch before you are
    for (const id of MASCOT_IDS) {
      const r = heart.rel(id);
      if (LAND_OF[id] !== zone && REACT.leaving[id] && near(id, 34) && (r.last === 'walkedOff' || r.last === 'ignored') && heart.tonight.met.has(id)) react('leaving', id);
    }
  });

  return {
    run,
    react,
    /** A nod in answer to her, in the middle of a conversation: what she does with it, or null (not every time). */
    invite(id) {
      if (holds.active || blocked() || holds.quiet < MIN_GAP) return null;
      const kind = invitation(id);
      if (kind) { remember(id, kind); nextAt = clock + rand(70, 105); }
      return kind;
    },
    get next() { return Math.max(0, nextAt - clock); },
    set next(seconds) { nextAt = clock + seconds; },
    update(dt) {
      clock += dt;
      if (dt <= 0 || holds.active || blocked()) return;
      still = player.speed < 0.3 ? still + dt : 0;
      const quiet = holds.quiet;
      if (queued) {
        const q = queued;
        if (q.until < clock) queued = null;
        else if (q.why === 'nod') { if (clock >= q.at) { queued = null; run(q.kind, q.id, q.opts, true); return; } }
        else if ((quiet > MIN_GAP || q.why === 'cue' || (q.why === 'walkedOff' && quiet > 4)) && near(q.id, 30) && !(gestures.waiting && q.why === 'closing') && !(q.why === 'cue' && caption.busy)) { queued = null; run(q.kind, q.id, q.opts); return; }
      }
      if ((check -= dt) > 0) return;
      check = 0.4;
      const id = talk.active;

      // looking at somebody else while she is talking to you
      if (id && gestures.gaze.id && gestures.gaze.id !== id && gestures.gaze.seconds > 2 && MASCOT_IDS.includes(gestures.gaze.id)
        && clock - (jealousAt.get(id) || -99) > 60) {
        jealousAt.set(id, clock);
        const line = talk.moment(id, 'jealous');
        const m = ctx.mascots.get(id);
        if (line) caption.say(() => m.actor.headPosition(new ctx.THREE.Vector3()), line, { who: id });
        if (quiet > MIN_GAP) react('jealous', id);
        return;
      }
      // standing on her stage
      for (const who of MASCOT_IDS) {
        const stage = ctx.world.mark('STAGE', CAST[who].showAnim[0]);
        if (stage && !showOn && flatDist(stage.pos, player.position) < 2.6 && Math.abs(stage.pos.y - player.position.y) < 1.5 && near(who, 26) && quiet > MIN_GAP) {
          if (react('stage', who)) return;
        }
      }
      const crowd = !id && company();
      const crowded = !!crowd?.crew && crowd.crew.round.length > 1 && quiet > CROWD_GAP;
      if ((clock < nextAt && !crowded) || quiet < MIN_GAP) return;

      // two of them and one of you
      if (id && can('tug', id)) {
        const other = MASCOT_IDS.find((o) => o !== id && near(o, 13) && ctx.mascots.get(o).state !== 'held' && heart.tonight.met.has(o));
        if (other && !(used.get(id) || []).includes('tug') && Math.random() < 0.5) { run('tug', id, { other }); return; }
      }
      // by her ride, or sitting-distance from a bench
      for (const who of MASCOT_IDS) {
        if (!near(who, 16) || heart.tier(who) < 1) continue;
        const ride = RIDE_OF[who] && ctx.world.mark('RIDE', RIDE_OF[who]);
        if (ride && flatDist(ride.pos, player.position) < 11 && !(used.get(who) || []).includes('drag') && can('drag', who)) { run('drag', who); return; }
        if (still > 1.5 && near(who, 9) && byHerBench(who) && can('smush', who) && repertoire(who).some(([k]) => k === 'smush')) { run('smush', who); return; }
      }
      // a VRM mascot's own idea, once the guest has kept her company a while and has not said no to her
      if (!id && !gestures.waiting) {
        const m = company();
        if (m && m.company > m.def.eager && !(m.declined > 0)) {
          const kind = initiative(m.id);
          if (kind) { run(kind, m.id); return; }
        }
      }
      // her own idea, mid-conversation
      if (id && talk.session.age > 5 && !gestures.waiting) {
        const kind = initiative(id);
        if (kind) run(kind, id);
      }
    },
  };
}
