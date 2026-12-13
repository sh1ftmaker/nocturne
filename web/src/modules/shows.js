// The programme: the shows of core/clock.js SHOW_TIMES (the rest of PROGRAMME is off) on the 600 s park clock, their passport stamps, the hosts' recorded show lines
// and the park announcer. Nothing here is shown as text during play: the pause sheet lists the times
// (ctx.shows.tonight()), and show and announcer lines are heard only (talk/voices.js).
import { SHOW_TIMES } from '../core/clock.js';
import { safe, stamp, markOf } from '../rides/kit.js';
import { Sparks } from '../shows/sparks.js';
import { createCompany } from '../shows/company.js';
import { createParade } from '../shows/parade.js';
import { createCabaret, createSoundcheck, createChanging, createPaperStar, createWatch } from '../shows/stages.js';
import { createFinale } from '../shows/finale.js';
import { placeAmbience } from '../audio/ambience.js';

const CYCLE = 600;
const PROGRAMME = {
  soundcheck: { start: 60, duration: 75, name: 'Soundcheck for One City', where: 'Velvet Circuit' },
  changing: { start: 150, duration: 55, name: 'Changing of the Charm', where: 'the castle steps' },
  paperstar: { start: 210, duration: 55, name: 'Paper Star Reading', where: 'the manor lawn' },
  watch: { start: 270, duration: 55, name: 'Watch, If You Please', where: 'Siren’s Lagoon' },
  cabaret: { start: 330, duration: 80, name: 'One More Bow', where: 'the Velvet Revue' },
  parade: { start: 420, duration: 105, name: 'The Lantern Parade', where: 'the ring road' },
  fireworks: { start: 540, duration: 55, name: 'Fireworks in the Key of Gold', where: 'over the castle' },
};
const ORDER = Object.keys(PROGRAMME).filter((id) => id in SHOW_TIMES);
// the announcer's lines that belong to a show, 45 s before it starts
const SHOW_PA = { cabaret: 'pa_07', parade: 'pa_09', fireworks: 'pa_12' };
// and the one that speaks of the fireworks all the same ("open until the fireworks finish")
const FIREWORKS_PA = 'fireworks' in SHOW_TIMES ? [] : ['pa_01'];
let bill = ORDER; // the shows that could be staged from the lands' marks (all of them, normally)
const FACTORIES = {
  soundcheck: createSoundcheck, changing: createChanging, paperstar: createPaperStar, watch: createWatch,
  cabaret: createCabaret, parade: createParade, fireworks: createFinale,
};
let ctx = null;
let sparks = null;
let lines = {};
let announcements = []; // [{ id, text }] from park.json
const shows = new Map();
let mortars = null; // the finale's, for a volley now and then
const running = new Map(); // id -> { line, watched, stamped }
const lastNext = new Map();
let hudTimer = 0;
let paTimer = 14;
let paBag = [];
let quiet = 0; // seconds during which the announcer holds back
let time = 0;
let inDialogue = false;
let riding = null;
let musicShow = null;
let started = false;

const elapsedOf = (id) => (((ctx.clock.t - PROGRAMME[id].start) % CYCLE) + CYCLE) % CYCLE;
const untilOf = (id) => {
  const n = safe('clock', () => ctx.clock.next(id), undefined);
  return Number.isFinite(n) ? n : (CYCLE - elapsedOf(id)) % CYCLE;
};

function distanceTo(show) {
  const p = ctx.player.position;
  const c = show.focus?.(p) || show.center;
  return Math.hypot(c.x - p.x, c.z - p.z);
}

// ---------------------------------------------------------------- heard, not shown

// one recording at a time: a mascot's own words come first
const free = () => !inDialogue && !ctx.holds?.active && !ctx.together?.caption.busy && !ctx.ui.isModalOpen?.();

function announce(id) {
  if (!id || !free() || riding === 'boat' || riding === 'manor') return false;
  safe('pa', () => ctx.voices?.play(id, announcements.find((a) => a.id === id)?.text));
  quiet = 12;
  return true;
}

function nextAnnouncement() {
  if (!paBag.length) {
    const reserved = [...Object.values(SHOW_PA), ...FIREWORKS_PA];
    paBag = announcements.map((a) => a.id).filter((id) => !reserved.includes(id));
    for (let i = paBag.length - 1; i > 1; i--) {
      const j = 1 + Math.floor(Math.random() * i); // keeps the welcome first
      [paBag[i], paBag[j]] = [paBag[j], paBag[i]];
    }
  }
  return paBag[0];
}

/** The host's lines, spread over the show, heard from the stage by whoever is near enough. */
function speakShowLine(show, state, elapsed, duration) {
  const ids = PROGRAMME[show.id].lines || [];
  const at = 3 + state.line * ((duration - 10) / Math.max(1, ids.length));
  if (state.line >= ids.length || elapsed < at) return;
  const id = ids[state.line++];
  if (elapsed - at > 6 || riding || distanceTo(show) > show.hear || !free()) return;
  safe('line', () => ctx.voices?.play(id, lines[id], show.hear < 200 ? show.center : undefined));
  quiet = Math.max(quiet, 8);
}

function countdowns() {
  for (const id of bill) {
    const n = untilOf(id);
    const was = lastNext.get(id);
    lastNext.set(id, n);
    if (was === undefined || running.has(id) || !SHOW_PA[id]) continue;
    if (was > 45 && n <= 45 && was - n < 5) announce(SHOW_PA[id]);
  }
}

// Revna's guild muster fills the quiet minute at the top of the cycle: her lines only,
// heard near her quest board. No stage, no stamp.
const MUSTER = { start: 2, gap: 7.5, lines: 7, hear: 40 };
let musterSaid = -1;

function muster() {
  const i = Math.floor((ctx.clock.t - MUSTER.start) / MUSTER.gap);
  if (i < 0 || i >= MUSTER.lines) { musterSaid = -1; return; }
  if (i === musterSaid) return;
  musterSaid = i;
  const spot = markOf(ctx, 'MASCOT', 'valkyrie');
  const id = `valkyrie_show_${i + 1}`;
  const text = lines[id];
  if (!spot || !text || inDialogue || riding || running.size) return;
  const p = ctx.player.position;
  if (Math.hypot(spot.pos.x - p.x, spot.pos.z - p.z) > MUSTER.hear) return;
  safe('muster', () => {
    // her own words, by her own head
    const her = ctx.mascots?.get('valkyrie');
    if (her && !ctx.holds?.active && !ctx.together.caption.busy) ctx.together.caption.say(() => her.actor.headPosition(new ctx.THREE.Vector3()), text, { who: 'valkyrie' });
  });
}

// ---------------------------------------------------------------- scheduling

function begin(show) {
  const state = { line: 0, watched: 0, stamped: false };
  try {
    show.start();
  } catch (e) {
    console.warn(`[shows] ${show.id} failed to start`, e);
    show.broken = true;
    return;
  }
  running.set(show.id, state);
  ctx.bus.emit('show:start', { id: show.id });
  // the bell only; the pause sheet's Tonight list has the times
  if (elapsedOf(show.id) < 5) safe('bell', () => ctx.audio.sfx('bell', { volume: 0.5 }));
}

function finish(id) {
  const show = shows.get(id);
  running.delete(id);
  safe(`stop ${id}`, () => show.stop());
  if (musicShow === id) {
    musicShow = null;
    if (!riding) safe('music', () => ctx.audio.music(null, { fade: 3 }));
  }
  ctx.bus.emit('show:end', { id });
}

function music() {
  if (riding) return;
  let want = null;
  for (const id of running.keys()) {
    const s = shows.get(id);
    if (s.music && distanceTo(s) < Math.min(s.hear, id === 'parade' ? 30 : 1000)) want = id;
  }
  if (want === musicShow) return;
  musicShow = want;
  safe('music', () => ctx.audio.music(want ? shows.get(want).music : null, { fade: 2.5 }));
}

/** Every show in the programme, soonest first: { id, name, where, on, in, at } (in: seconds until it starts, at: '7:00 PM'). */
function tonight() {
  return bill.map((id) => {
    const info = PROGRAMME[id];
    return { id, name: info.name, where: info.where, on: running.has(id), in: untilOf(id), at: ctx.clock.when(id) };
  }).sort((a, b) => (b.on - a.on) || a.in - b.in);
}

// ---------------------------------------------------------------- seats

function useSeat(show) {
  const info = PROGRAMME[show.id];
  if (running.has(show.id)) {
    safe(`action ${show.id}`, () => show.action?.use.call({ ...show.action, show }));
    return;
  }
  ctx.ui.modal({
    title: info.name,
    body: `<p>${info.where[0].toUpperCase()}${info.where.slice(1)}. Starts at ${ctx.clock.when(show.id)}.</p>`,
    actions: [
      {
        label: 'Start the show', primary: true, onClick: () => {
          for (const id of [...running.keys()]) finish(id);
          ctx.clock.force(show.id);
        },
      },
      { label: 'Later' },
    ],
  });
}

function addSeat(show) {
  const mark = markOf(ctx, 'SHOW', show.id);
  const pos = mark?.pos || show.view || show.center;
  safe('interact', () => ctx.interact.add({
    pos,
    radius: 3.2,
    label: () => (running.has(show.id) ? show.action?.label || 'Clap' : `Showtime: ${PROGRAMME[show.id].name} (${ctx.clock.when(show.id)})`),
    onUse: () => useSeat(show),
  }));
}

// ---------------------------------------------------------------- module

async function loadJson(url) {
  try {
    const r = await fetch(url, { cache: 'no-cache' });
    return r.ok ? await r.json() : null;
  } catch (e) {
    console.warn(`[shows] ${url} unavailable`, e);
    return null;
  }
}

export default {
  id: 'shows',

  async init(context) {
    ctx = context;
    const [park, dialogue] = await Promise.all([loadJson('data/park.json'), loadJson('data/dialogue.json')]);
    lines = dialogue?.lines || {};
    announcements = park?.announcements || [];
    for (const [id, info] of Object.entries(park?.shows || {})) {
      const p = PROGRAMME[id];
      if (!p) continue;
      p.name = info.name || p.name;
      p.lines = info.lines;
      if (info.duration > 10) p.duration = info.duration;
    }
    // never run into the next show
    ORDER.forEach((id, i) => {
      const next = PROGRAMME[ORDER[(i + 1) % ORDER.length]].start;
      const gap = (next - PROGRAMME[id].start + CYCLE) % CYCLE;
      PROGRAMME[id].duration = Math.min(PROGRAMME[id].duration, gap - 2);
    });

    sparks = safe('sparks', () => new Sparks(ctx), null);
    const borrow = createCompany(ctx);
    for (const id of ORDER) {
      const show = safe(`create ${id}`, () => FACTORIES[id](ctx, { borrow, sparks }), null);
      if (!show) continue;
      shows.set(id, show);
      addSeat(show);
    }
    bill = ORDER.filter((id) => shows.has(id));
    mortars = shows.get('fireworks') || safe('mortars', () => createFinale(ctx, { sparks }), null);
    const salute = () => safe('salute', () => mortars?.salute());
    // the ambience beds and one-shots are placed from the same marks (audio/ambience.js)
    safe('ambience', () => placeAmbience(ctx.world));

    ctx.bus.on('talk:start', () => { inDialogue = true; });
    ctx.bus.on('talk:end', () => { inDialogue = false; quiet = Math.max(quiet, 5); });
    ctx.bus.on('ride:start', (e) => { riding = e?.id || 'ride'; musicShow = null; });
    ctx.bus.on('ride:end', () => { riding = null; });
    ctx.bus.on('park:ready', () => { started = true; });
    ctx.bus.on('ferris:top', salute);
    ctx.shows = { tonight, salute };
  },

  update(dt, t) {
    if (!ctx || !sparks) return;
    const step = Math.min(dt, 0.05);
    time = Number.isFinite(t) ? t : time + step;
    if (!started && !ctx.started) return;
    started = true;
    quiet -= step;

    // ends first, so a mascot is free before the next show asks for her
    for (const id of [...running.keys()]) {
      if (elapsedOf(id) >= PROGRAMME[id].duration) finish(id);
    }
    for (const [id, show] of shows) {
      if (!running.has(id) && !show.broken && elapsedOf(id) < PROGRAMME[id].duration - 4) begin(show);
    }

    for (const [id, state] of [...running]) {
      const show = shows.get(id);
      const duration = PROGRAMME[id].duration;
      const elapsed = elapsedOf(id);
      const near = distanceTo(show);
      try {
        show.update(step, elapsed, time, duration, near);
      } catch (e) {
        console.warn(`[shows] ${id} failed`, e);
        show.broken = true;
        finish(id);
        continue;
      }
      speakShowLine(show, state, elapsed, duration);
      // watching from a seat (or the top of the wheel) earns the stamp
      if (near < show.watch && riding !== 'manor') state.watched += step;
      if (!state.stamped && state.watched > 15) {
        state.stamped = true;
        stamp(ctx, id, PROGRAMME[id].name);
      }
    }

    muster();
    sparks.update(step);

    hudTimer -= step;
    if (hudTimer <= 0) {
      hudTimer = 0.4;
      countdowns();
      music();
    }

    paTimer -= step;
    if (paTimer <= 0) {
      paTimer = 6;
      if (running.size === 0 && quiet <= 0 && announce(nextAnnouncement())) {
        paBag.shift();
        paTimer = 75 + Math.random() * 30;
      }
    }
  },
};
