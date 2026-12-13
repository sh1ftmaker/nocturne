// The VRM mascots (people/vrmCast.js), who have no post. Each walks the whole park along the guests' lanes,
// stops to look at things, waves, poses, notices you, and has a short word if you stand with her or look
// at her: her lines are captions by her head and the guest answers with a nod, a shake or their feet.
// Built by modules/mascots.js (which keeps her in ctx.mascots.list()); her body is people/vrmActor.js,
// her routes people/roam.js, her words data/vrm/<persona>.json (Lunalia's greeting: data/wanderer.json), her
// holds people/vrmFit.js. No keepsakes, evenings or dialogue tree.
import * as THREE from 'three';
import { VrmActor } from './vrmActor.js';
import { createRoam } from './roam.js';
import { fitHolds } from './vrmFit.js';
import { pickCorner, pickRide } from './vrmPlaces.js';
import { createFeel } from './vrmFeel.js';
import { readyFar } from './farbody.js';
import { compileShaders, frame } from './vrmLoad.js';
import { clamp, dampAngle, flatDist, pick, rand, webURL, wrapAngle, yawTo } from './util.js';

const STROLL = 0.8;       // of the speed at which her walk clip does not skate: an unhurried stride
const NOTICE = 8;         // metres: she turns her head
const GREET = 9.5;        // metres: she may call out
// coming over to the guest of her own accord: one of them at a time, and not one straight after another
let lastVisit = -99;
let clock = 0;
const PAUSE_ACTS = ['look', 'look', 'wave', 'pose', 'giggle', 'curtsy', 'look', 'cheer', 'shy', 'dance', 'blowkiss', 'beckon'];

const CREW_ACTS = ['dance', 'giggle', 'cheer', 'wave', 'pose', 'look', 'blowkiss', 'look'];

let roams = null;
/** The lanes, joined up over a few frames (about 25 ms of work in all), once for all of them. */
export function roamOf(ctx) {
  roams ||= (async () => {
    const roam = createRoam(ctx);
    while (!roam.step(3)) await new Promise((r) => setTimeout(r, 16));
    return roam;
  })();
  return roams;
}

async function readJSON(path) {
  if (!path) return {};
  try {
    const r = await fetch(webURL(path), { cache: 'no-cache' });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return await r.json();
  } catch (e) {
    console.warn(`[mascots] ${path} unavailable, she will be quieter:`, e.message);
    return {};
  }
}

/** Of the VRM mascots, the first on the list: whoever keeps the clock they share. */
const leader = (ctx) => ctx.mascots.list().find((o) => o.wanderer);

/**
 * env comes from modules/mascots.js: { walk, teleport, burst, busy, forward, blobShadow,
 * quiet(), hushFor(s), playerSpeed(), lingering(), riding() }.
 * One of a crew (people/crew.js) also gets { crew, group, start (a lane node), aside (where beside it) }.
 * Resolves to a mascot record (the same shape the other six have) or throws.
 */
export async function createWanderer(ctx, env, def, { crew = null, group = 0, start: begin = null, aside = null } = {}) {
  const [words, own] = await Promise.all([readJSON(def.words), readJSON(def.data)]);
  const data = { ...words, ...own, lines: { ...words.lines, ...own.lines } };
  const id = def.id;
  const name = data.name || def.name;
  const short = data.short || def.short;
  const title = data.title || def.title;
  const color = data.color || def.color;
  const lines = data.lines || {};
  const barks = (data.barks || []).filter((k) => lines[k]);
  const greeting = data.greeting || null;

  const actor = new VrmActor(id, color, ctx);
  await actor.load(ctx.world, { url: webURL(def.model), motion: webURL(def.motion), armDrop: def.armDrop, crew: !!crew, fine: def.fine, crown: def.crown, cloth: def.cloth });
  if (crew) {
    await readyFar(actor.root);
  }
  if (!crew?.members.length) await compileShaders(ctx, actor.root);

  const roam = await roamOf(ctx);
  const root = actor.root;
  const glow = env.blobShadow(1.3, color);
  glow.position.y = 0.06;
  glow.material.blending = THREE.AdditiveBlending;
  glow.material.opacity = env.glow;
  root.add(glow);

  // ---- where she starts: on a lane of the land the guest arrives in, a short walk from the gate
  const spawn = ctx.world.mark?.('SPAWN', 'player')?.pos || ctx.player.position;
  let start = begin || (def.beat && roam.around(def.beat)[0]) || null;
  if (!start) {
    let best = Infinity;
    for (const n of roam.nodes) {
      if (!n.main) continue;
      const d = flatDist(n.p, spawn);
      const s = Math.abs(d - (def.start ?? 22)) + (n.ride ? 50 : 0) + Math.random() * 4;
      if (s < best) { best = s; start = n; }
    }
  }
  const home = start ? start.p.clone() : spawn.clone();
  if (aside) { home.x += aside[0]; home.z += aside[1]; ctx.world.collide?.(home, 0.45); home.y = ctx.world.ground(home.x, home.z, home.y + 0.3); }
  root.position.copy(home);
  const startYaw = yawTo(home, spawn);
  root.rotation.y = startYaw;
  ctx.scene.add(root);

  const m = {
    id, name, color, actor, root,
    cast: { name, short, title, age: data.age || def.age, color, courtAnim: 'curtsy', showAnim: [null, 'cheer'] },
    home, homeYaw: startYaw, yaw: startYaw, pos: root.position,
    target: home.clone(), stage: null,
    state: 'wait', timer: rand(1, 3), stuck: 0, moving: 0,
    barkCooldown: rand(2, 5), courtCooldown: 0, chatter: 30,
    lastBark: null, catching: false, holder: null, wasHeld: false, holdYaw: undefined, lag: 0,
    roam, wanderer: true, def, crew, group, nth: def.nth ?? 0,
    styles: Object.entries(def.ways).reduce((all, [kind, way]) => ({ ...all, [kind]: { ...all[kind], ...way } }), fitHolds(actor.body, def)), // the holds, at her size (holds/engine.js)
    get position() { return this.pos; },
  };

  // holds: what she says in them, where she takes the guest (holds/modes/carry.js, drag.js)
  if (ctx.together) ctx.together.lines[id] = { ...ctx.together.lines[def.persona], ...words.moments, // (a second body of somebody with a post says what she says)
    ...ctx.together.lines[id] };
  const feel = createFeel(ctx, m, def);
  m.feel = feel.update;
  m.company = 0;     // seconds the guest has been with her (holds/director.js)
  m.declined = 0;    // seconds left of keeping her hands to herself after a no
  // ... which a crew keeps together: setting it on one sets it for all
  if (crew) Object.defineProperty(m, 'declined', { get: () => crew.declined, set: (v) => { crew.declined = v; } });
  let lastCorner = null;
  m.corner = () => { const c = pickCorner(ctx, m, def, lastCorner); lastCorner = c?.key || null; return c; };
  m.dragTo = () => pickRide(ctx, m, def);

  // ---------------------------------------------------------------- her words
  let talkToken = 0;
  function say(lineId, seconds) {
    const text = lines[lineId];
    if (!text) return Promise.resolve();
    const hold = seconds ?? clamp(text.length * 0.065, 2.8, 10);
    env.hushFor(hold + 2.5);
    ctx.together?.caption.say(() => actor.headPosition(new THREE.Vector3()), text, { seconds: hold, who: id });
    // her mouth moves, and whoever waits for her waits, for the time the words take to say (the recording's, if any)
    const spoken = Math.max(hold * 0.8, ctx.voices?.find(text, id)?.seconds || 0);
    actor.speak(text, spoken);
    const token = ++talkToken;
    return new Promise((res) => setTimeout(res, spoken * 1000)).then(() => {
      if (token === talkToken) actor.hush();
    });
  }

  // ---------------------------------------------------------------- routes
  let path = [];        // nodes still ahead
  let dest = null;
  let walked = 0;       // metres since the last stop
  let nextStop = rand(16, 34);
  let recent = [];      // lands she was in last
  let failures = 0;
  let lost = 0;         // times running she found no way on from where she stands
  let lookPoint = null; // what she turns to while paused
  const _p = new THREE.Vector3();
  const _f = new THREE.Vector3();
  // a watch over every state: wanting to walk and getting nowhere for seconds is being stuck, whatever the state
  // thinks (it may reset its own count each time it gives up and tries again)
  const watch = { x: 0, z: 0, t: 0, stuck: 0, tried: false };

  function plan() {
    const from = roam.nearest(m.pos, { walkable: true, main: true }) || roam.nearest(m.pos, { main: true, max: 12, maxDy: 2 });
    if (!from) return false;
    for (let tries = 0; tries < 5; tries++) {
      const to = roam.pick(from, recent, def.land, def.beat);
      if (!to) break;
      const r = roam.route(from, to, def.land);
      if (r && r.length > 1) {
        path = r;
        dest = to;
        return true;
      }
      to.tried++;
    }
    return false;
  }

  function setState(state, timer = 0) {
    m.state = state;
    m.timer = timer;
    m.stuck = 0;
  }

  function pause(seconds, act) {
    setState('pause', seconds);
    const a = act || pick(crew ? CREW_ACTS : PAUSE_ACTS);
    const node = roam.nearest(m.pos, { maxDy: 2, max: 6 });
    lookPoint = node?.sight || null;
    if (a !== 'look') {
      actor.play(a);
      if (a === 'dance') m.timer = Math.max(m.timer, 8);
    }
  }

  /** Off the lanes and nothing walkable near: step back onto the nearest lane (only when no one is looking). */
  function rescue() {
    const lead = crew?.leader(m);
    const at = lead && lead.state !== 'held' ? lead.pos : m.pos; // a follower comes back to the one she walks with
    const n = roam.nearest(at, { maxDy: 6, max: 200, main: true }) || roam.nearest(at, { maxDy: 40, max: 400, main: true });
    if (!n) return;
    watch.stuck = 0;
    env.teleport(m, n.p, m.yaw, actor.level > 0);
    actor.resetSprings();
    path = [];
    failures = 0;
    setState('pause', rand(1.5, 3));
  }

  // ---------------------------------------------------------------- the short greeting
  // Her greeting, then one thing she can be told: a tap (or a nod) is "I like you", a shake is "just
  // passing", standing there listening is "go on".
  const YES = ['yes', 'love'];
  let said = false; // has greeted the guest tonight (a crew: each says hello once when they crowd round)
  let talk = null; // { token }
  let liked = false; // the guest's last answer to her was a yes
  let aloof = 0;   // seconds during which a guest standing close does not stop her (she has said goodbye)
  const metKey = def.persona === 'darkness' ? 'wanderer.met' : `wanderer.met.${def.persona}`;
  function beginTalk() {
    if (!greeting || talk || (crew && !crew.mayTalk(m)) || m.state === 'held' || !ctx.together || ctx.talk?.active || ctx.holds?.active) return;
    const met = !!ctx.state?.get?.(metKey, false);
    const first = (met && lines[greeting.again]) ? greeting.again : greeting.first;
    talk = { token: {} };
    const mine = talk.token;
    const live = () => talk && talk.token === mine;
    setState('talk');
    greetedAt = age;
    path = [];
    actor.play('wave');
    ctx.state?.set?.(metKey, true);
    ctx.heart?.note(id, 'met');
    const replies = (greeting.replies || []).filter((r) => lines[r.line]);
    say(first).then(() => {
      if (!live()) return null;
      return ctx.together.gestures.answer(m, { timeout: 7 });
    }).then((answer) => {
      if (!live() || !answer) return null;
      if (answer === 'leave') { endTalk(true); return null; }
      if (answer === 'no') { m.declined = 75; feel.verb('shake'); }
      if (answer === 'ignored') { ctx.heart?.note(id, 'ignored'); feel.event('ignored'); }
      liked = YES.includes(answer);
      const reply = YES.includes(answer) ? replies[0] : answer === 'no' ? replies[replies.length - 1] : replies[Math.min(1, replies.length - 1)];
      if (!reply) return null;
      if (reply.anim) actor.play(reply.anim);
      if (reply.mood) actor.flash(reply.mood, 3);
      ctx.heart?.warm(id, answer === 'love' ? 7 : answer === 'yes' ? 5 : answer === 'goon' ? 2 : 0);
      return say(reply.line).then(() => reply);
    }).then((reply) => {
      if (!live()) return null;
      const bye = reply && !reply.end ? pick((greeting.farewell || []).filter((k) => lines[k])) : null;
      if (!bye) return null;
      actor.play('curtsy');
      return say(bye);
    }).then(() => { if (live()) endTalk(false, true); });
  }
  /** walkedOff: the guest left; she takes it lightly. */
  function endTalk(walkedOff = false, spoken = false) {
    if (!talk) return;
    talk = null;
    ctx.together?.gestures.cancel();
    if (walkedOff) {
      feel.event('left');
      if (!env.riding()) {
        ctx.heart?.note(id, 'walkedOff');
        // as for the six (director.js talk:left): mid-line, or not for the first time
        if (!(m.declined > 0) && (actor.speaking || ctx.heart?.rel(id).walkedOff > 1)) ctx.together?.director.react('walkedOff', id);
      }
      actor.hush();
      actor.play('wave');
      // a parting word, unless the guest is already on a ride
      if (lines[greeting?.walkoff] && !env.riding()) say(greeting.walkoff);
    } else if (!spoken) actor.play('wave');
    m.barkCooldown = walkedOff ? 90 : 50;
    if (!walkedOff && liked && !(m.declined > 0)) { aloof = 12; stroll(rand(14, 24)); return; }
    aloof = 30;
    setState('pause', walkedOff ? 2.6 : 3.2);
    lookPoint = null;
  }

  // ---------------------------------------------------------------- beside the guest
  const _b = new THREE.Vector3();
  /** Walk with the guest for a while. */
  function stroll(seconds) {
    path = [];
    lookPoint = null;
    setState('beside', seconds);
  }
  /** Leave the guest be and get on with her own evening. */
  function partWays() {
    aloof = 25;
    m.company = 0;
    if (!actor.shot) actor.play('wave');
    setState('pause', 2.2);
  }

  // whatever the guest does with their body at her gets an answer: her face (people/vrmFeel.js) and a gesture.
  // What she does about it with her hands is the director's (holds/director.js guest:verb).
  let warmIn = 0;
  let greetedAt = -99; // when she last said hello (in her own seconds)
  ctx.bus?.on?.('guest:verb', ({ verb, id: whom }) => {
    if (m.state === 'hold' || m.state === 'game') { if (m.state === 'hold' || whom === id) feel.verb(verb); return; } // (people/crewGames.js answers)
    if (m.state === 'held' || ctx.talk?.active) return;
    if (whom !== id) return;
    const d = flatDist(m.pos, ctx.player.position);
    feel.verb(verb);
    if (verb === 'shake') {
      m.declined = 75;
      if (!talk && m.state !== 'travel') partWays();
      return;
    }
    m.declined = aloof = 0;
    crew?.welcome();
    if (warmIn <= 0) { warmIn = 20; ctx.heart?.warm(id, verb === 'nod' ? 2 : 1); }
    if (talk) return; // her reply has its own gesture
    if (verb === 'nod') { if (m.state === 'travel') setState('notice', 4); actor.play('cheer'); return; } // and then the director's
    actor.play(d > 3 ? 'wave' : def.temper.shy > 0.5 ? 'shy' : 'giggle');
    if (env.riding()) return;
    // a hello: she says hers, or comes over for it; if she just has, she keeps the guest company for a bit
    if (age - greetedAt < 40) { if (m.state !== 'beside') stroll(rand(14, 24)); } else if (d < 6) beginTalk(); else { path = []; setState('visit', 10); }
  });

  // a hold takes over from whatever she was saying
  m.quit = () => {
    talk = null;
    path = [];
    talkToken++;
    actor.hush();
  };
  ctx.bus?.on?.('hold:end', (e) => {
    if (e?.id !== id && !e?.others?.includes(id)) return;
    aloof = 12; // she has had you to herself: a little room before she says hello again
    if (e.no || (crew && e.fled)) m.declined = 75; // said no (or got away from a crew): she leaves it at that, and so do the others
    if (e.no) aloof = 30;
    m.barkCooldown = Math.max(m.barkCooldown, 30);
  });
  // her mouth moves for the lines the holds say for her
  ctx.bus?.on?.('heart:line', (e) => { if (e?.id === id && e.text) actor.speak(e.text, clamp(e.text.length * 0.06, 0.9, 6)); });

  ctx.bus?.on?.('ride:start', (e) => {
    endTalk(true);
    // keep out of the way: if she is standing by the ride that is starting, she moves on
    const ride = e?.id && ctx.world.mark?.('RIDE', e.id);
    if (ride && flatDist(ride.pos, m.pos) < 9 && (m.state === 'pause' || m.state === 'notice')) setState('pause', 0.2);
  });

  // ---------------------------------------------------------------- brain (once a frame, from mascots.js)
  let stare = 0;
  let visitIn = rand(12, 30);
  let waveIn = 4;
  let stareCooldown = 6;
  let startleCooldown = 0;
  let lastDist = 99;
  // no two of a crew keep step
  const pace = crew ? rand(0.88, 1.14) : 1;
  let age = rand(0, 60);
  let chatIn = rand(1, 8);
  let chatWith = null;
  let leaveIn = 0;
  const _along = new THREE.Vector3();
  const _place = new THREE.Vector3();
  const _apart = new THREE.Vector3();
  let slotCheck = 0, slotOk = true, crawl = 0, crawlT = 0, restUntil = 0;
  const crawlAt = new THREE.Vector3();

  // ---- round the guest with the others (people/crew.js)
  if (crew) {
    m.wants = () => !talk && aloof <= 0 && ['travel', 'along', 'errand', 'pause', 'notice', 'visit', 'wait'].includes(m.state);
    m.comeRound = (run) => { path = []; setState('gather'); if (run) { actor.play('cheer'); feel.verb('tap'); } };
    m.giveRoom = (after, friendly = false) => {
      if (talk) endTalk(false, true);
      if (m.state === 'held' || flatDist(m.pos, ctx.player.position) > 9) return;
      aloof = friendly ? 30 : 40;
      m.company = 0;
      path = [];
      setState('leave', 6);
      leaveIn = after;
      if (friendly) setTimeout(() => { if (m.state === 'leave' && !actor.shot) actor.play('wave'); }, after * 600);
    };
  }

  m.think = (dt) => {
    const p = ctx.player.position;
    // (a guest on another storey is not near; a slope underfoot does not count)
    const dist = Math.hypot(p.x - m.pos.x, p.z - m.pos.z) + Math.max(0, Math.abs(p.y - m.pos.y) - 1) * 2;
    const closing = (lastDist - dist) / Math.max(dt, 1e-3);
    lastDist = dist;
    const free = !env.busy() && !talk;
    const speed = env.playerSpeed();
    // out of view she is not animated (modules/mascots.js), so a gesture or a line begun just before would never end and she
    // would stand there for good: the clocks of both run on here
    if (!m.root.visible) {
      if (actor.shot && (actor.shot.left -= dt) <= 0) actor.shot = null;
      if (actor.speech && (actor.speech.t += dt) > actor.speech.duration + 0.15) actor.speech = null;
    }
    m.timer -= dt;
    m.barkCooldown -= dt;
    stareCooldown -= dt;
    startleCooldown -= dt;
    aloof -= dt;
    m.moving = 0;
    visitIn -= dt;
    age += dt;
    waveIn -= dt;
    warmIn -= dt;
    if (!crew) m.declined = Math.max(0, m.declined - dt);
    if (m === leader(ctx)) clock += dt;
    // a land the park is not drawing (core/world.js culling) does not draw her either
    actor.holder.visible = ctx.world.vis?.zoneVisible?.(ctx.world.zoneAt?.(m.pos)) !== false;

    const faceP = (rate = 4) => { m.yaw = dampAngle(m.yaw, yawTo(m.pos, p), rate, dt); };
    const withHer = dist < 4.4 && !env.busy() && ['talk', 'beside', 'notice', 'pause', 'gather'].includes(m.state);
    m.company = withHer ? m.company + dt : Math.max(0, m.company - dt * 3);
    const roaming = m.state === 'travel' || m.state === 'along' || m.state === 'pause' || m.state === 'wait' || m.state === 'notice' || m.state === 'errand';
    const walking = m.state === 'travel' || m.state === 'along' || m.state === 'errand';

    // ---- how she takes the guest in
    if (roaming && free) {
      // someone running up: a start, then a smile
      if (dist < 5.5 && speed > 2.4 && closing > 2 && startleCooldown <= 0) {
        startleCooldown = 14;
        actor.flash('surprised', 1.5);
        setState('notice', 3.5);
      }
      // a call-out as you pass
      if (dist < GREET && dist > 2 && m.barkCooldown <= 0 && env.quiet() && barks.length && actor.level > 0) {
        let line;
        do line = pick(barks); while (barks.length > 1 && line === m.lastBark);
        m.lastBark = line;
        m.barkCooldown = rand(32, 50);
        setState('notice', rand(5, 7));
        actor.play(pick(['wave', 'wave', 'beckon', 'giggle', 'blowkiss']));
        say(line);
        env.burst(m, 5);
        ctx.audio?.sfx?.('heart', { pos: m.pos, volume: 0.4 });
      }
      // a look from across the way gets a wave
      const seen = ctx.together?.gestures.gaze;
      if (seen?.id === id && seen.seconds > 0.7 && dist > 6 && dist < 18 && waveIn <= 0 && !actor.shot && actor.level > 0) {
        waveIn = rand(18, 30);
        setState('notice', 3);
        actor.play('wave');
        feel.verb('tap');
      }
      // now and then she comes over herself; the bold ones more often
      if (visitIn <= 0 && dist > 4.5 && dist < 17 && env.lingering() > 0.8 && env.quiet() && actor.level > 0 && m.declined <= 0
        && aloof <= 0 && clock - lastVisit > 25) {
        visitIn = rand(50, 95) * (1.4 - def.temper.bold * 0.8);
        lastVisit = clock;
        path = [];
        setState('visit', 10);
      }
      // lingering beside her: she stops for you
      if (walking && dist < 3.4 && env.lingering() > 1.2 && aloof <= 0) setState('notice', 4);
      // standing with her, or looking at her for a second or two from close by: she says hello
      const gaze = ctx.together?.gestures.gaze;
      const looked = gaze && gaze.id === id ? gaze.seconds : 0;
      if (aloof <= 0 && !env.riding() && actor.level > 0 && !actor.speaking
        && ((dist < 3.2 && env.lingering() > 1.6) || (looked > 1.2 && dist < 6))) beginTalk();
      // being looked at, steadily, from close by: the shy beat
      env.forward(_f);
      const facing = dist > 0.3 ? ((m.pos.x - p.x) * _f.x + (m.pos.z - p.z) * _f.z) / Math.max(0.3, Math.hypot(m.pos.x - p.x, m.pos.z - p.z)) : 0;
      stare = dist < 5.5 && speed < 0.4 && facing > 0.94 ? stare + dt : 0;
      if (stare > 3.2 && stareCooldown <= 0 && !actor.shot && !actor.speaking) {
        stareCooldown = rand(22, 34);
        stare = 0;
        if (Math.random() < def.temper.shy) { actor.play('shy'); feel.event('caught'); } else actor.play(pick(['pose', 'blowkiss', 'beckon']));
        if (walking && aloof <= 0) setState('notice', 4.5);
        else m.timer = Math.max(m.timer, 4);
      }
    }

    switch (m.state) {
      case 'wait': // the lanes are still being joined up
        if (dist < 12) faceP(3);
        if (roam.ready && m.timer <= 0) {
          if (crew?.leader(m)) setState('along');
          else if (plan()) setState('travel');
          else { failures++; m.timer = 3; if (failures > 2) rescue(); }
        } else if (m.timer <= 0 && !actor.shot) {
          actor.play(pick(['wave', 'pose', 'giggle']));
          m.timer = rand(5, 8);
        }
        break;

      case 'errand': // what she is out for (people/minds.js)
        path = [];
        env.minds.step(m, dt);
        break;

      case 'travel': {
        if (crew && (m.declined > 0 || crew.full) && path.length > 1 && flatDist(path[0].p, p) < 4.5) path.shift(); // round the guest
        const next = path[0];
        if (!next) {
          recent = [dest?.zone, ...recent].filter(Boolean).slice(0, 2);
          pause(rand(5, 10));
          dest = null;
          break;
        }
        const speedNow = actor.walkSpeed * STROLL * pace;
        const before = _p.copy(m.pos);
        if (env.walk(m, next.p, speedNow, dt, path.length > 1 ? 0.7 : 0.25)) path.shift();
        walked += flatDist(before, m.pos);
        if (m.stuck > 1.1) {
          // something in the way that the graph did not know about: try another way, then give in
          failures++;
          m.stuck = 0;
          if (failures > 2 || !plan()) rescue();
          break;
        }
        if (walked > nextStop && path.length > 2 && !path[0].ride) {
          walked = 0;
          nextStop = rand(18, 40);
          pause(rand(2.5, 5.5), Math.random() < 0.55 ? 'look' : undefined);
        }
        break;
      }

      case 'along': { // with the one of her crew who leads
        const lead = crew.leader(m);
        if (!lead) { setState('pause', rand(0.3, 1.5)); break; }
        chatIn -= dt;
        // (one storey off is far: a stair or a ramp she took on the way leaves her above or below the others)
        const far = flatDist(m.pos, lead.pos) + Math.max(0, Math.abs(m.pos.y - lead.pos.y) - 0.8) * 8;
        if (path.length) { // catching up by the lanes
          if (far < 6) { path = []; break; }
          if (env.walk(m, path[0].p, 2.4, dt, 0.7)) path.shift();
          if (m.stuck > 1.5) { path = []; if (actor.level === 0) rescue(); else m.stuck = 0; }
          break;
        }
        if (far > 11 || m.stuck > 1.6) {
          m.stuck = 0;
          const a = roam.nearest(m.pos, { walkable: true, main: true }) || roam.nearest(m.pos, { main: true, max: 12, maxDy: 2 }), b = roam.nearest(lead.pos, { main: true });
          path = (a && b && roam.route(a, b, def.land)) || [];
          if (!path.length) { if (actor.level === 0) rescue(); else setState('pause', 2); }
          break;
        }
        crew.beside(m, lead, _along, age);
        ctx.world.collide?.(_along, 0.5); // her place beside the leader may be in a wall
        // ... or behind one: a place she cannot walk to from the leader is not hers (a wall between, a pocket on the far side)
        if ((slotCheck -= dt) <= 0) {
          slotCheck = 0.5;
          slotOk = roam.canWalk(lead.pos, _along);
        }
        if (!slotOk) crew.behind(m, lead, _along);
        const gap = flatDist(m.pos, _along);
        if (lead.moving > 0.2 ? gap > 0.45 : gap > 1.3) m.catching = true;
        if (gap < (lead.moving > 0.2 ? 0.15 : 0.6)) m.catching = false;
        // walking and not arriving (the others in her way, pressing her back): she stops trying for a while
        crawl = m.catching && m.moving > 0.3 && flatDist(m.pos, crawlAt) < 0.12 * Math.max(crawlT, 0.01) ? crawl + dt : 0;
        crawlT += dt;
        if (crawlT >= 1) { crawlT = 0; crawlAt.copy(m.pos); }
        if (crawl > 1.2) { m.catching = false; restUntil = age + 4; crawl = 0; }
        if (age < restUntil && gap < 3) m.catching = false;
        if (m.catching && !actor.shot) env.walk(m, _along, clamp((lead.moving || 0.5) * 0.9 + gap * 0.8, 0.6, 2.6) * (0.5 + pace * 0.5), dt, 0.1);
        else if (!lead.moving) {
          // standing about together: turned to one another, now and then something to do
          const other = chatWith && chatWith.group === group && chatWith.state !== 'hold' ? chatWith : lead;
          m.yaw = dampAngle(m.yaw, dist < 5 && free ? yawTo(m.pos, p) : yawTo(m.pos, other.pos), 2.5, dt);
          if (chatIn <= 0 && !actor.shot) {
            chatIn = rand(4, 11);
            const a = pick(CREW_ACTS);
            if (a !== 'look') actor.play(a);
            chatWith = pick(crew.members.filter((o) => o !== m && o.group === group)) || null;
          }
        }
        break;
      }

      case 'pause':
        if (dist < NOTICE && free) faceP(3.5);
        else if (lookPoint) m.yaw = dampAngle(m.yaw, yawTo(m.pos, lookPoint), 2.5, dt);
        if (m.timer <= 0 && !actor.shot && !actor.speaking) {
          failures = 0;
          if (crew?.leader(m)) { path = []; setState('along'); }
          else if (env.minds?.takes(m)) lost = 0;
          else if (path.length) setState('travel');
          else if (roam.ready && plan()) { walked = 0; lost = 0; setState('travel'); }
          else { m.timer = 2; if (++lost > 2) { lost = 0; rescue(); } }
        }
        break;

      case 'notice': // stopped because of the guest
        faceP(5);
        if ((m.timer <= 0 && !actor.shot && !actor.speaking && dist > 3.2) || dist > 13 || m.timer < -8) {
          if (m.timer < -8) aloof = 20; // she has stood with you long enough; the lanes are calling
          setState('pause', rand(0.6, 1.6));
        }
        break;

      case 'visit': // coming over
        if (!free || dist > 20 || m.timer <= 0 || m.stuck > 1) { setState('pause', 1.5); break; }
        if (env.walk(m, p, dist > 6 ? 2.2 : 1.5, dt, 2.3)) {
          if (!env.riding() && greeting && def.temper.bold > Math.random() * 0.8) beginTalk();
          if (!talk) { setState('notice', rand(5, 8)); actor.play(pick(['wave', 'beckon', 'curtsy', 'pose'])); }
        }
        break;

      case 'gather': { // one of those round the guest
        const at = crew.place(m, _place);
        if (!at || !free || dist > 34) { setState('pause', rand(0.4, 1.6)); break; }
        const gap = flatDist(m.pos, at);
        if (gap > 0.9) m.catching = true;
        if (gap < 0.3 || m.stuck > 0.8) m.catching = false;
        if (m.catching) env.walk(m, at, clamp(gap * 0.9, 1.1, 3.4), dt, 0.2);
        else {
          m.stuck = 0;
          faceP(5);
          chatIn -= dt;
          if (chatIn <= 0 && !actor.shot && dist < 4) { chatIn = rand(3.5, 8); actor.play(pick(['giggle', 'wave', 'cheer', 'beckon', 'pose', 'blowkiss'])); }
          if (dist < 3.2 && greeting && aloof <= 0 && !said && crew.mayTalk(m) && env.quiet()) { said = true; beginTalk(); }
        }
        break;
      }

      case 'leave': { // giving the guest room: a moment, then off, away from them
        leaveIn -= dt;
        if (leaveIn > 0) { if (dist < NOTICE) faceP(3); break; }
        if (dist > 7.5 || m.timer <= 0 || m.stuck > 1.2) { setState('pause', rand(0.5, 2)); break; }
        // straight away from the guest, fanning out a little
        const a = yawTo(p, m.pos) + (m.nth % 3 - 1) * 0.45;
        _place.set(p.x + Math.sin(a) * 9, m.pos.y, p.z + Math.cos(a) * 9);
        env.walk(m, _place, 1.7, dt, 0.3);
        break;
      }

      case 'beside': { // walking with the guest
        if (!free || dist > 12 || m.timer <= 0 || m.stuck > 1.6 || env.riding()) {
          if (free && dist < 6) partWays(); else setState('pause', 1.5);
          break;
        }
        env.beside(_b, 1.35, 0.1);
        const gap = flatDist(m.pos, _b);
        if (gap > 1.0) m.catching = true;
        if (gap < 0.35 || (speed < 0.2 && dist < 2.6 && dist > 1.2)) m.catching = false;
        if (m.catching) env.walk(m, _b, clamp(gap * 1.5 + speed * 0.6, 1, 5), dt, 0.2);
        else faceP(4);
        break;
      }

      case 'talk':
        // she comes to a talking distance, as the six do (mascots.js beginTalk); but not while she waits for an
        // answer: the guest walking off is one, and following would undo it
        if (!ctx.together?.gestures.waiting && dist > 2.7 && dist < 7.5 && m.stuck < 0.8) env.walk(m, p, dist > 4 ? 1.9 : 1.3, dt, 2.2);
        faceP(6);
        if (dist > 7.5 || env.riding()) endTalk(true);
        break;

      case 'held':
        if (m.holdYaw !== undefined) m.yaw = dampAngle(m.yaw, m.holdYaw, 5, dt);
        path = [];
        break;

      default: // 'return', 'idle' and the like, set by the shared mascot API: carry on roaming from here
        path = [];
        setState('pause', Math.max(1.2, m.timer));
    }

    // ---- the watch: seconds spent walking (in any state) within 0.8 m of where she was
    if (Math.hypot(m.pos.x - watch.x, m.pos.z - watch.z) > 0.8 || m.state === 'held') {
      watch.x = m.pos.x; watch.z = m.pos.z; watch.stuck = 0; watch.tried = false;
    } else if (m.moving > 0.3 && (m.state === 'travel' || m.state === 'along' || m.state === 'gather' || m.state === 'leave')) {
      watch.stuck += dt;
      if (watch.stuck >= 4 && !watch.tried) {
        // first a try of her own: to the nearest lane node, sliding along what is in the way
        watch.tried = true;
        const n = roam.nearest(m.pos, { maxDy: 2, max: 25, walkable: true, tries: 40 }) || roam.nearest(m.pos, { maxDy: 2, max: 14 });
        path = n ? [n] : [];
        dest = null;
        setState('travel');
      } else if (watch.stuck >= 9) {
        failures = 0;
        rescue();
      }
    }

    if (crew && m.state !== 'held' && m.state !== 'talk' && !m.phys?.on) {
      const d = crew.apart(m, _apart);
      if (d > 0.01) { const k = Math.min(d, 0.9 * dt) / d; ctx.world.walk?.(m.pos, _apart.x * k, _apart.z * k, 0.45); }
    }
    // she does not crowd a guest, and a guest cannot walk through her
    // (a crew passes at three metres after a no, and stays out of a ring that is full)
    const berth = !crew || crew.round.includes(m) ? 1.15 : m.declined > 0 ? 3 : crew.full ? 4.4 : 1.15;
    if (m.state !== 'held' && dist < berth && dist > 0.01) {
      const d = Math.max(0.05, Math.hypot(m.pos.x - p.x, m.pos.z - p.z));
      const bx = ((m.pos.x - p.x) / d) * 1.1 * dt;
      const bz = ((m.pos.z - p.z) / d) * 1.1 * dt;
      if (ctx.world.walk) ctx.world.walk(m.pos, bx, bz, 0.45);
      else { m.pos.x += bx; m.pos.z += bz; ctx.world.collide?.(m.pos, 0.45); }
    }
    // "home" follows her, so the shared hold / release never snaps her back to a post
    if (m.state !== 'held') { m.home.copy(m.pos); m.homeYaw = m.yaw; }
    if (Math.abs(wrapAngle(m.yaw)) > 50) m.yaw = wrapAngle(m.yaw);
    return dist;
  };

  m.debug = { roam, data, plan: () => plan(), path: () => path, endTalk, beginTalk, say };
  return m;
}
