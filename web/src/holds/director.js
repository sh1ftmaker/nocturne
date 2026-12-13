// Who grabs the guest, and when. Three kinds of reason:
//   initiative  she has been talking to you for a while and wants more than talk
//   reaction    you walked off mid-sentence, ignored her twice, looked at somebody else, stood on her stage,
//               or came back after you left
//   invitation  you nodded at her: the next thing in her order
//   place       you are by the bench in her corner, her ride, the way out of her land
// Holds are the point of the game, so one comes along every minute or two while you are near mascots, but
// never back to back and never during a ride, a game, a shop, a show you are watching or the photo mode.
import { CAST, MASCOT_IDS } from '../people/data.js';
import { VRM_IDS, vrmOf } from '../people/vrmCast.js';
import { flatDist, pick, rand } from '../people/util.js';
import { freeToTug } from './modes/tug.js';

// what each of them does on her own initiative, and how close you have to be first (heart.tier; not for the ones in STEPS)
const REPERTOIRE = {
  knight: [['pin', 0], ['place', 0], ['hug', 1], ['wrap', 1], ['drag', 1], ['rise', 2], ['dance', 1], ['carry', 2]],
  roxy: [['armrest', 0], ['block', 0], ['place', 0], ['hug', 1], ['drag', 1], ['smush', 1], ['dance', 1], ['carry', 2]],
  witch: [['pin', 0], ['hat', 0], ['block', 0], ['hug', 1], ['wrap', 1], ['drag', 1], ['dance', 1], ['carry', 2]],
  pirate: [['cling', 0], ['hug', 0], ['wrap', 1], ['drag', 1], ['smush', 1], ['dance', 1], ['carry', 1]],
  princess: [['preen', 0], ['place', 0], ['block', 0], ['hug', 1], ['smush', 1], ['drag', 1], ['dance', 1], ['carry', 2]],
  valkyrie: [['pin', 0], ['inspect', 0], ['place', 0], ['hug', 1], ['smush', 1], ['drag', 1], ['dance', 1], ['carry', 2]],
};
// The order she does the big ones in, round and round, whoever starts them (she, a nod of the guest's): a hug, a walk by the
// hand, a dance, and only then does she carry the guest off. Nobody is carried off by her who has not walked by her
// hand first, since the last time. What she has no way of doing is left out (Plush does not dance).
const STEPS = { hug: ['hug'], hand: ['hands', 'drag'], dance: ['dance'], take: ['carry'] };
const STEP_OF = { hug: 'hug', grouphug: 'hug', hands: 'hand', drag: 'hand', dance: 'dance', carry: 'take', groupcarry: 'take' };
const LIFTS = new Set(['carry', 'groupcarry', 'place']); // she picks the guest up and goes
const ORDER = ['hug', 'hand', 'dance', 'take'];
const ORDERS = { // by memory (memoryOf); anybody else: ORDER
  roxy: ['dance', 'hand', 'hug', 'take'],      // the stage first
  princess: ['hand', 'dance', 'hug', 'take'],  // she is led to the floor, properly
  witch: ['hand', 'hug', 'dance', 'take'],
  pirate: ['hand', 'hug', 'take', 'dance'],    // cannot wait to steal somebody
  valkyrie: ['hand', 'hug', 'take', 'dance'],  // duty first; dancing is for after
  erza: ['hand', 'take', 'hug', 'dance'],      // her hand, then over her shoulder
  sunniva: ['hug', 'hand', 'take', 'dance'],
  jezza: ['hand', 'dance', 'take', 'hug'],     // everything is a contest; the hug is the prize
  juno: ['hand', 'hug', 'take', 'dance'],
};
const ASIDE = 0.3; // how often she does one of her other things in between (pin, hat, selfie ...)
// what she does about it
const REACT = {
  walkedOff: { knight: 'hug', roxy: 'carry', witch: null, pirate: 'carry', princess: 'block', valkyrie: 'pin' },
  ignored: { knight: 'pin', roxy: 'block', witch: 'pin', pirate: 'hug', princess: 'preen', valkyrie: 'pin' },
  jealous: { knight: 'wrap', roxy: 'armrest', witch: 'hat', pirate: 'carry', princess: 'preen', valkyrie: 'hug' },
  stage: { knight: 'place', roxy: 'place', witch: 'place', pirate: 'place', princess: 'place', valkyrie: 'carry' },
  leaving: { witch: 'block', princess: 'block', roxy: 'block' },
};
// the ride each of them drags you onto, and the land she will not let you leave unseen
export const RIDE_OF = { knight: 'carousel', roxy: 'coaster', witch: 'ferris', pirate: 'swingship' };
const LAND_OF = { knight: 'court', valkyrie: 'court', roxy: 'circuit', witch: 'hexwood', pirate: 'lagoon', princess: 'revue' };
const MIN_GAP = 22;
const TUG_GAP = 240;   // seconds between two tugs of war
const TUG_NEAR = 8;    // metres from the guest at which two of them may both have hold of them
const TUG_ODDS = 0.04; // a second, while two are that near (rivals: three times that)
const CROWD_GAP = 40; // seconds since the last hold (anybody's) after which a crew standing round the guest has ideas
// the VRM mascots bring their own (people/vrmCast.js holds, react); everything else about them is the same
// (also one who has taken over a post: what the old one did there is not hers)
const repertoire = (id) => vrmOf(id)?.holds || REPERTOIRE[id] || [];
const reaction = (why, id) => (vrmOf(id)?.react || { [why]: REACT[why]?.[id] })[why] || null;
// with others of her crew at hand (holds/modes/crew.js) she asks them to join in, most of the time
const TOGETHER = { hug: 'grouphug', carry: 'groupcarry' };
const WITH_OTHERS = 0.8;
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
  let tuggedAt = -60;
  const turn = new Map(); // id -> { at: where she is in her order, hand: walked by her hand since she last carried the guest off }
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

  const orderOf = (id) => ORDERS[memoryOf(id).replace(/_.*/, '')] || ORDER;
  const turnOf = (id) => { const k = memoryOf(id); if (!turn.has(k)) turn.set(k, { at: 0, hand: false }); return turn.get(k); };
  /** Not yet: she would pick the guest up, and they have not walked by her hand. */
  const tooSoon = (kind, id) => LIFTS.has(kind) && !turnOf(id).hand && !!wayTo('hand', id);
  /** Her way of doing a step, or null. (Whatever heart.tier says: the order itself is how one gets closer.) */
  const wayTo = (step, id) => STEPS[step].find((kind) => repertoire(id).some(([k]) => k === kind) && can(kind, id)) || null;
  /** The next thing in her order, or null. */
  function upNext(id) {
    const order = orderOf(id), { at } = turnOf(id);
    for (let i = 0; i < order.length; i++) {
      const kind = wayTo(order[(at + i) % order.length], id);
      if (kind && !tooSoon(kind, id)) return kind;
    }
    return null;
  }
  const withOthers = (kind, id) => { const all = TOGETHER[kind]; return all && can(all, id) && Math.random() < WITH_OTHERS ? all : kind; };
  bus.on('hold:start', ({ kind, id }) => {
    const step = STEP_OF[kind], t = turnOf(id);
    if (!step) return;
    t.at = (orderOf(id).indexOf(step) + 1) % orderOf(id).length;
    if (step === 'hand') t.hand = true; else if (step === 'take') t.hand = false;
  });

  /** What she makes of it: the next thing in her order. */
  function invitation(id) {
    const got = upNext(id);
    if (!got) return null;
    refused.delete(memoryOf(id));
    const m = ctx.mascots.get(id);
    if (m.crew) m.crew.welcome(); else m.declined = 0;
    return withOthers(got, id);
  }

  /** Two of them both want the guest: is this the moment? */
  const mayTug = () => !holds.active && !blocked() && holds.quiet > MIN_GAP && clock - tuggedAt > TUG_GAP && !ctx.mascots.hunt?.on && !ctx.mascots.games?.on; // (in the middle of a question, too)
  function contest(a, b) {
    if (!mayTug() || a === b || memoryOf(a) === memoryOf(b) || saidNo(a) || saidNo(b) || !near(a, 14) || !near(b, 14)) return null;
    tuggedAt = clock;
    queued = null;
    return run('tug', a, { other: b });
  }
  /** Those of them who are free and near enough to have a go, one of each character, nearest first. */
  function suitors() {
    const p = player.position, seen = new Set();
    return ctx.mascots.list().filter((m) => (m.state === 'talk' || freeToTug(ctx, m)) && flatDist(m.pos, p) < TUG_NEAR && Math.abs(m.pos.y - p.y) < 1.5 && !saidNo(m.id))
      .sort((a, b) => flatDist(a.pos, p) - flatDist(b.pos, p)).filter((m) => { const k = memoryOf(m.id).replace(/_.*/, ''); return !seen.has(k) && seen.add(k); });
  }

  /** A reaction: it happens as soon as it decently can, or not at all. */
  function react(why, id, opts = {}) {
    let kind = opts.kind || reaction(why, id);
    if (why !== 'stage' && tooSoon(kind, id)) kind = wayTo('hand', id); // (off her stage she puts anybody)
    if (kind) kind = withOthers(kind, id);
    if (!kind || !EVERYONE.has(id) || !can(kind, id, opts)) return false;
    if (saidNo(id)) return false;
    if (queued && queued.until > clock) return false;
    // walking off on her is answered even right after a hold: that is the moment it matters
    queued = { kind, id, opts, why, until: clock + (why === 'walkedOff' ? 14 : 9) };
    return true;
  }

  function initiative(id) {
    const tier = heart.tier(id);
    const recent = used.get(memoryOf(id)) || [];
    const next = upNext(id);
    // now and then one of her other things, never two of those running and not before she has begun
    const aside = repertoire(id).filter(([kind, min]) => !STEP_OF[kind] && tier >= min && !recent.includes(kind) && !tooSoon(kind, id) && can(kind, id));
    if (aside.length && (!next || (recent.length && STEP_OF[recent[recent.length - 1]] && Math.random() < ASIDE))) return pick(aside)[0];
    return next && withOthers(next, id);
  }

  bus.on('show:start', (e) => { showOn = e?.id || null; });
  bus.on('show:end', () => { showOn = null; });
  bus.on('game:start', () => { gameOn = true; });
  bus.on('game:end', () => { gameOn = false; });
  bus.on('ride:start', () => holds.abort());
  bus.on('photo:start', () => holds.abort());
  bus.on('talk:left', ({ id, mid }) => { if (mid || heart.rel(id).walkedOff > 1) react('walkedOff', id); });
  bus.on('talk:ignored', ({ id, times }) => { if (times >= 2 || heart.rel(id).ignored >= 2) react('ignored', id); });
  bus.on('talk:back', ({ id }) => { if (id === 'knight' || id === 'princess') react('back', id, { kind: 'hug' }); });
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
  // the three things the guest can say (talk/gestures.js); an answer to a question is talk/converse.js's
  bus.on('guest:verb', ({ verb, id }) => {
    if (verb === 'shake' && queued?.why === 'nod') queued = null; // changed their mind
    if (ctx.mascots.get(id)?.state === 'game') return; // (people/crewGames.js)
    if (!id || !EVERYONE.has(id) || holds.active || blocked() || (talk.active && gestures.waiting)) return;
    if (verb === 'nod') {
      const kind = invitation(id);
      if (kind) queued = { kind, id, opts: {}, why: 'nod', at: clock + 0.55, until: clock + 6 }; // the nod is seen first
    } else if (verb === 'shake') {
      refused.set(memoryOf(id), clock + REFUSED_FOR);
      if (queued?.id === id) queued = null;
      if (talk.active === id) talk.dismiss();
    } else {
      refused.delete(memoryOf(id));
      if (!talk.active && near(id, 6)) talk.begin(id, 'tap');
    }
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
    /** A no she was given is forgotten. */
    forgive(id) { refused.delete(memoryOf(id)); },
    react,
    contest,
    mayTug,
    /** `kind`, or the walk by the hand that has to come before it. */
    inOrder: (kind, id) => (tooSoon(kind, id) ? wayTo('hand', id) : kind),
    /** A nod in answer to her, in the middle of a conversation: what she does with it, or null (right after another hold). */
    invite(id) {
      if (holds.active || blocked() || holds.quiet < 6) return null;
      const kind = invitation(id);
      if (kind) { remember(id, kind); nextAt = clock + rand(70, 105); }
      return kind;
    },
    get next() { return Math.max(0, nextAt - clock); },
    set next(seconds) { nextAt = clock + seconds; },
    update(dt) {
      clock += dt;
      if (dt <= 0 || holds.active || blocked() || ctx.mascots.games?.on) return;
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
      // two of them and one of you, whatever else she had in mind
      if (mayTug()) {
        const [a, b] = suitors();
        if (b && Math.random() < TUG_ODDS * 0.4 * (ctx.mascots.minds?.rivals(a, b) ? 3 : 1)) { contest(a.id, b.id); return; }
      }
      const crowd = !id && company();
      const crowded = !!crowd?.crew && crowd.crew.round.length > 1 && quiet > CROWD_GAP;
      if ((clock < nextAt && !crowded) || quiet < MIN_GAP) return;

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
