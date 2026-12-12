// Conversation without a box. She speaks one line at a time by her head; the guest answers with the body
// (talk/gestures.js). The trees in data/dialogue.json are played as beats: a node that used to offer choice
// buttons becomes a yes / no moment, and where a node offered several topics she
// picks one herself from what you have done tonight and what the two of you have already been through.
// Publishes ctx.talk. Game time only: a pause sheet stops it mid-line.
import { CAST } from '../people/data.js';
import { readTime } from './caption.js';
import { nextEvening } from '../holds/modes/moments.js';

class Gone extends Error {}
const LEAVE_AT = 7;
const DECLINES = /(_no|graceful_no|_friend|_lose)$/;
const TOPICS = ['vow', 'evening', 'return_visit', 'favours', 'flirt', 'about'];
// what she says she is about to do, she does (holds/director.js hears the cue)
const CUES = [[/\bhug/i, 'hug'], [/\b(carry|carrying|pick(ing)? you up|lift(ing)? you)\b/i, 'carry'], [/\bsit (next to|with|by) me\b/i, 'smush']];
const YES = new Set(['yes', 'love', 'goon']);

export function createTalk(ctx, { dialogue, lines, caption, gestures, heart, holds }) {
  const { bus, player } = ctx;
  let S = null; // the conversation in progress
  let foodIds = new Set();
  const done = { selfie: new Set(), dance: new Set() }; // once a night each, per mascot
  const lastLine = new Map();
  const asked = new Set(); // she proposes an evening once a night

  const dist = (m) => Math.hypot(player.position.x - m.pos.x, player.position.z - m.pos.z);
  const head = (m) => () => m.actor.headPosition(new ctx.THREE.Vector3());
  const sfx = (name) => ctx.audio?.sfx?.(name);

  // ------------------------------------------------------------ game-time waits
  function wait(seconds, test) {
    const s = S;
    return new Promise((resolve, reject) => s.waits.add({ left: seconds, test, resolve, reject }));
  }
  const guard = (s, promise) => promise.then((v) => { if (!s.alive) throw new Gone(); return v; });

  // ------------------------------------------------------------ words
  function moment(id, situation) {
    const list = lines[id]?.[situation];
    if (!list?.length) return null;
    const key = `${id}/${situation}`;
    let i = Math.floor(Math.random() * list.length);
    if (list.length > 1 && i === lastLine.get(key)) i = (i + 1) % list.length;
    lastLine.set(key, i);
    return list[i];
  }

  /** Say a line and let it be read. */
  async function say(text, opts) {
    if (!text) return;
    const s = S;
    bus.emit('heart:line', { id: s.id, text });
    await guard(s, caption.say(head(s.m), text, { ...opts, who: s.id }));
  }

  /** Say a line and wait for the guest's body to answer it. */
  async function ask(text) {
    const s = S;
    const timeout = readTime(text) + 4.5;
    bus.emit('heart:line', { id: s.id, text });
    caption.say(head(s.m), text, { ask: true, seconds: timeout + 0.5, who: s.id });
    const answer = await guard(s, gestures.answer(s.m, { timeout }));
    caption.clear();
    bus.emit('talk:answer', { id: s.id, answer });
    if (answer === 'leave') throw new Gone('left');
    return answer;
  }

  // ------------------------------------------------------------ the tree, read as beats
  const nodesOf = (id) => dialogue[id]?.nodes || {};
  const lineOf = (id, node) => dialogue.lines[nodesOf(id)[node]?.line] || null;

  function treats() {
    return (ctx.inventory.list() || []).filter((it) => it.kind !== 'keepsake' && (it.count ?? 1) > 0
      && (foodIds.has(it.id) || /food|drink|snack|sweet|treat|stall/i.test(it.kind || '')));
  }

  /** The choices of a node that she can act on right now, sorted into what a yes and a no mean. */
  function read(id, nodeId) {
    const node = nodesOf(id)[nodeId];
    const warmth = heart.warmth(id);
    const following = ctx.mascots.follower === id;
    const accept = [], decline = [];
    for (const c of node?.choices || []) {
      if ((c.min || 0) > warmth) continue;
      if (c.action === 'follow' && following) continue;
      if (c.action === 'unfollow') continue; // she goes back to her post when you walk off
      if (c.action === 'gift' && !treats().length) continue;
      if ((c.action === 'selfie' || c.action === 'dance') && (done[c.action].has(id) || !holds.mode(c.action))) continue;
      if (c.action === 'end' || c.next === 'farewell' || c.next === 'hello' || !c.next) {
        if (c.action && c.action !== 'end') accept.push(c);
        continue;
      }
      if (DECLINES.test(c.next)) decline.push(c);
      else accept.push(c);
    }
    return { node, accept, decline };
  }

  /** Which way she takes it when you say yes: something new first, then whatever tonight suggests. */
  function choose(id, accept) {
    const t = heart.tonight;
    const hint = { work: t.rides.size, show_tip: t.lands.size > 2 ? 2 : 0, likes: t.ate, boundaries: t.met.size > 1 ? 2 : 0, game: t.games.size, favours: treats().length ? 3 : 0 };
    const score = (c) => (heart.hasSeen(id, c.next) ? 0 : 10) + (hint[c.next] || 0) + (c.action === 'gift' ? 6 : 0) + (c.affection || 0) * 0.5;
    return [...accept].sort((a, b) => score(b) - score(a))[0];
  }

  /** She picks the topic: the furthest thing the two of you are ready for that you have not done. */
  function topic(s) {
    const id = s.id;
    const { accept } = read(id, dialogue[id].start);
    const open = new Map(accept.map((c) => [c.next, c]));
    const fresh = (n) => !s.visited.has(n) && open.has(n);
    for (const n of TOPICS) {
      if (!fresh(n)) continue;
      if (n === 'favours' && !(treats().length || s.topics > 0)) continue;
      if (n === 'return_visit' && heart.rel(id).met < 2) continue;
      if (!heart.hasSeen(id, n) || n === 'favours' || n === 'flirt') return open.get(n);
    }
    return [...open.values()].find((c) => !s.visited.has(c.next)) || null;
  }

  async function act(s, action) {
    const id = s.id;
    if (action === 'follow') ctx.mascots.follow(id);
    else if (action === 'gift') {
      const item = treats()[0];
      if (!item) return;
      ctx.inventory.remove(item.id);
      const fav = CAST[id].favourite.test(`${item.id} ${item.name}`);
      heart.warm(id, fav ? 10 : 6);
      heart.note(id, 'gift');
      s.m.actor.play('cheer');
      bus.emit('talk:gift', { id, item: item.id, favourite: fav });
    } else if (action === 'selfie' || action === 'dance') {
      done[action].add(id);
      await guard(s, holds.start(action, id));
    }
  }

  async function runNode(s, nodeId, depth) {
    const id = s.id;
    const { node, accept, decline } = read(id, nodeId);
    const text = lineOf(id, nodeId);
    if (!node || !text) return 'done';
    s.visited.add(nodeId);
    heart.seen(id, nodeId);
    if (node.anim) s.m.actor.play(node.anim === 'walk' ? 'beckon' : node.anim);
    if (!accept.length || depth >= 3) {
      await say(text);
      const cue = CUES.find(([re]) => re.test(text));
      if (cue) bus.emit('talk:cue', { id, kind: cue[1] });
      return 'done';
    }
    let answer = await ask(text);
    if (answer === 'ignored') {
      // she noticed
      heart.note(id, 'ignored');
      s.ignored++;
      bus.emit('talk:ignored', { id, times: s.ignored });
      await say(moment(id, 'ignored'));
      answer = await ask(text);
      if (answer === 'ignored') return 'ignored';
    }
    if (!YES.has(answer)) {
      const c = decline[0];
      if (c) { s.visited.add(c.next); await say(lineOf(id, c.next)); }
      return 'declined';
    }
    const c = choose(id, accept);
    const key = `${id}|${nodeId}|${c.next}`;
    if (!s.granted.has(key)) {
      s.granted.add(key);
      heart.warm(id, Math.max(0, c.affection || 0) * (answer === 'goon' ? 0.5 : 1) + (answer === 'love' ? 2 : 0));
    }
    if (c.action) await act(s, c.action);
    else if (answer === 'love') {
      // a nod is an invitation too (holds/director.js): she takes it, and then goes on with what she was saying
      const kind = ctx.together.director.invite(id);
      const r = kind && await guard(s, holds.start(kind, id));
      if (r?.no) throw new Gone('cut');
    }
    if (!c.next || c.next === 'hello' || c.next === 'farewell' || !nodesOf(id)[c.next]) return 'done';
    return runNode(s, c.next, depth + 1);
  }

  async function script(s, why) {
    const id = s.id;
    const rel = heart.rel(id);
    const cameBack = rel.last === 'walkedOff' && s.walkedOffTonight;
    heart.note(id, 'met');
    if (ctx.passport.stamp(id)) sfx('stamp');
    if (why === 'resume') await wait(0.6);
    else if (cameBack) {
      s.m.actor.play('cheer');
      await say(moment(id, 'come_back'));
      bus.emit('talk:back', { id });
    } else {
      const start = dialogue[id].start;
      s.m.actor.play(nodesOf(id)[start]?.anim || 'wave');
      await say(lineOf(id, start));
    }
    let declines = 0;
    while (s.topics < 3 && declines < 2) {
      await wait(0.7);
      const pick = topic(s);
      if (!pick) break;
      const r = await runNode(s, pick.next, 0);
      s.topics++;
      if (r === 'declined' || r === 'ignored') declines++;
    }
    await wait(0.5);
    // an evening out, once the two of you are close enough: her favourite place first
    const dates = ctx.together.dates;
    if (declines < 2 && !asked.has(id) && heart.warmth(id) >= (dates.offerAt ?? 20) && nextEvening(ctx, id) && dates.lines[`${id}_date_offer`]) {
      asked.add(id);
      const answer = await ask(dates.lines[`${id}_date_offer`]);
      if (YES.has(answer) && answer !== 'goon') {
        await say(dates.lines[`${id}_date_yes`]);
        bus.emit('talk:cue', { id, kind: 'evening' });
        await wait(1.5);
      } else await say(dates.lines[`${id}_date_no`]);
    }
    // she ends it herself; the director may have something better than a goodbye
    s.closing = true;
    bus.emit('talk:closing', { id });
    await wait(0.4);
    s.m.actor.play('wave');
    await say(lineOf(id, 'farewell'));
  }

  function finish(s, reason) {
    if (!s.alive) return;
    s.alive = false;
    for (const w of s.waits) w.reject(new Gone(reason));
    s.waits.clear();
    gestures.cancel();
    if (S === s) S = null;
    player.face = null;
    const left = reason === 'left';
    if (ctx.mascots.get(s.id)?.state === 'talk') ctx.mascots.endTalk(s.id, { declined: left });
    if (left) {
      // walking away ends it, and she says so
      const mid = caption.busy;
      heart.note(s.id, 'walkedOff');
      walkedOff.add(s.id);
      const bark = moment(s.id, 'walked_off');
      if (bark) caption.say(head(s.m), bark, { who: s.id });
      bus.emit('talk:left', { id: s.id, mid });
    } else if (reason !== 'done') caption.clear();
    bus.emit('talk:end', { id: s.id, reason });
  }
  const walkedOff = new Set();

  function begin(id, why = 'near') {
    const m = ctx.mascots.get(id);
    if (S || !m || !dialogue[id]?.nodes || holds.active || ctx.ui.isModalOpen() || player.isLocked() || ctx.rides?.active) return false;
    if (!ctx.mascots.beginTalk(id)) return false;
    const s = { id, m, alive: true, waits: new Set(), visited: new Set(), granted: new Set(), topics: 0, ignored: 0, age: 0, closing: false,
      walkedOffTonight: walkedOff.has(id) };
    S = s;
    walkedOff.delete(id);
    bus.emit('talk:start', { id, why });
    script(s, why).then(() => finish(s, 'done'), (e) => {
      if (!(e instanceof Gone)) console.error('[talk] script failed', e);
      finish(s, e?.message === 'left' ? 'left' : 'cut');
    });
    return true;
  }

  fetch(new URL('../../../data/park.json', import.meta.url)).then((r) => (r.ok ? r.json() : null)).then((park) => {
    foodIds = new Set(Object.values(park?.stalls || {}).flatMap((st) => (st.items || []).map((i) => i.id)));
  }).catch(() => {});
  bus.on('ride:start', () => S && finish(S, 'cut'));

  return {
    get active() { return S ? S.id : null; },
    get session() { return S; },
    begin,
    /** Stop the conversation without a word (a hold is about to start). */
    interrupt() { if (S) finish(S, 'cut'); },
    /** The guest shook their head while she was talking: a goodbye, and she leaves them be. */
    dismiss() {
      const s = S;
      if (!s) return;
      finish(s, 'no');
      ctx.mascots.get(s.id).talkCooldown = 60;
      caption.say(head(s.m), lineOf(s.id, 'farewell') || moment(s.id, 'let_go'), { who: s.id });
    },
    moment,
    update(dt) {
      const s = S;
      if (!s || dt <= 0) return;
      s.age += dt;
      if (holds.active) return; // a selfie or a dance inside the conversation
      player.face = s.m.pos;
      if (dist(s.m) > LEAVE_AT) { finish(s, 'left'); return; }
      for (const w of [...s.waits]) {
        w.left -= dt;
        if (w.left <= 0 || w.test?.()) { s.waits.delete(w); w.resolve(); }
      }
    },
  };
}
