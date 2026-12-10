// The programme: seven shows on the 600 s park clock, countdowns, show lines, passport stamps
// and the Night Bell's announcements.
import { clamp, mmss, safe, stamp, markOf } from '../rides/kit.js';
import { Sparks } from '../shows/sparks.js';
import { createCompany } from '../shows/company.js';
import { createParade } from '../shows/parade.js';
import { createCabaret, createSoundcheck, createChanging, createPaperStar, createWatch } from '../shows/stages.js';
import { createFinale } from '../shows/finale.js';
import { placeAmbience } from '../audio/ambience.js';

const CYCLE = 600;
const PROGRAMME = {
  soundcheck: { start: 60, duration: 75, name: 'Soundcheck for One City', where: 'Velvet Circuit' },
  changing: { start: 150, duration: 55, name: 'Changing of the Charm', where: 'the lamplit castle steps' },
  paperstar: { start: 210, duration: 55, name: 'Paper Star Reading', where: 'the manor\'s lit lawn' },
  watch: { start: 270, duration: 55, name: 'Watch, If You Please', where: 'Siren’s Lagoon' },
  cabaret: { start: 330, duration: 80, name: 'One More Bow', where: 'the Velvet Revue tonight' },
  parade: { start: 420, duration: 105, name: 'The Lantern Parade', where: 'the lamplit ring road' },
  fireworks: { start: 540, duration: 55, name: 'Fireworks in the Key of Gold', where: 'the sky over Castle Encore' },
};
const ORDER = Object.keys(PROGRAMME);
let bill = ORDER; // the shows that could be staged from the lands' marks (all of them, normally)
const FACTORIES = {
  soundcheck: createSoundcheck, changing: createChanging, paperstar: createPaperStar, watch: createWatch,
  cabaret: createCabaret, parade: createParade, fireworks: createFinale,
};
// Used only if the writer's lines are missing.
const FALLBACK_LINES = {
  soundcheck: ['Check, hotshot. Is that my front row sneaking into the glare?', 'Your name crashed my bridge. Say the word and I pull it, smiling.', 'Gorgeous and slightly out of tune. I would encore this glorious mess.'],
  changing: ['Steps, all of you. The charm is changing hands, and I am enjoying it.', 'Three volunteers. Three paper orders. Decline one and I will salute you harder.', 'The watch is changed. I am yours until the final note leaves the steps.'],
  paperstar: ['Three stars. Three fortunes. Heckle the weak ones.', 'Violets are pushy and my meter just died. Have a caramel.', 'If a fortune bores you, hand it back. I rewrite without pouting.'],
  watch: ['Eyes to the falls. They perform if you give them a proper audience.', 'The crimson ship, still faithfully here, and the lanterns gossiping gold beside her.', 'A bow if you asked. A smile if you only drifted close and hoped.'],
  cabaret: ['Marci requests the attention. May it be spared, gloriously?', 'This one is the ballad. Phones down. Eyes may rest where they like.', 'A curtsy for all who watched. Attention was the ticket, paid in full.'],
  parade: ['The Lantern Parade is on the prowl.', 'Wave if the spirit\'s wicked. A nod spends just as well.', 'Thank you for hemming the night in light.'],
  fireworks: ['Eyes up. The castle wants a word, and it dressed.', 'Gold. The promises you kept just paid.', 'A comma in gold. The night has more to say.'],
};
const PA_FALLBACK = [
  'Good evening. The sun took a seat and is pretending that was always the arrangement. Nocturne is yours.',
  'In the Gilded Court, armour is ceremonial. Your yes is coin, and you spend it only when you mean to.',
  'Heartbreaker Express boards on the downbeat. Hold your keepsakes close and your courage closer.',
  'The Violet Wheel is boarding. Curtains close from the inside and open again whenever you fancy.',
  'A velvet rope is a question wearing nicer fabric than most answers. Use your own voice.',
  'Lost a glove, a glimmer, or your nerve? The Promise keeps them safe until you ask.',
  'Princess Marcella takes the stage soon. Late seating is romantic. The aisle stays clear, romance or not.',
  'For selfies with the company, flash off, chin up, and wait for her count. She will count. She lives for it.',
  'Lantern parade shortly on the ring road. Tell your wish to a person, then let the sky have a turn.',
  'Captain Nima\'s lagoon runs deep. The gold clip vest is couture. Do wear yours. The silhouette is the point.',
  'Passing on an offered hand is the scene done properly. The lights stay up. So does the grin.',
  'Fireworks soon, in the key of gold. Look up, or leave the encore early and keep the mystery.',
].map((text, i) => ({ id: `pa_${String(i + 1).padStart(2, '0')}`, text }));
const SHOW_PA = { cabaret: 'pa_07', parade: 'pa_09', fireworks: 'pa_12' };

let ctx = null;
let sparks = null;
let lines = {};
let announcements = PA_FALLBACK;
const shows = new Map();
const running = new Map(); // id -> { line, watched, stamped }
const lastNext = new Map();
let hud = null;
let hudTimer = 0;
let time = 0;
let paTimer = 14;
let paBag = [];
let quiet = 0; // seconds during which the Night Bell holds back
let inDialogue = false;
let riding = null;
let musicShow = null;
let started = false;
let primed = false;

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

// ---------------------------------------------------------------- speech

function announce(entry) {
  if (!entry) return;
  const seconds = clamp(entry.text.length * 0.07, 4, 10);
  safe('pa', () => {
    ctx.bus.emit('pa', { lineId: entry.id, text: entry.text });
    ctx.ui.subtitle('The Night Bell', entry.text, seconds);
    ctx.audio.voice(entry.id);
  });
  quiet = seconds + 3;
}

const canAnnounce = () => !inDialogue && riding !== 'boat' && riding !== 'manor' && !ctx.ui.isModalOpen?.() && quiet <= 0;

function nextAnnouncement() {
  if (!paBag.length) {
    const reserved = Object.values(SHOW_PA);
    paBag = announcements.filter((a) => !reserved.includes(a.id));
    for (let i = paBag.length - 1; i > 1; i--) {
      const j = 1 + Math.floor(Math.random() * i); // keeps the welcome first
      [paBag[i], paBag[j]] = [paBag[j], paBag[i]];
    }
  }
  return paBag.shift();
}

function speakShowLine(show, state, elapsed, duration) {
  const ids = state.lines;
  const count = ids.length || FALLBACK_LINES[show.id].length;
  const at = 3 + state.line * ((duration - 10) / count);
  if (state.line >= count || elapsed < at) return;
  const i = state.line;
  state.line += 1;
  if (elapsed - at > 6 || inDialogue || riding || distanceTo(show) > show.hear) return;
  const id = ids[i];
  let text = id ? lines[id] : null;
  const real = text && text !== 'Welcome to the show.';
  if (!real) text = FALLBACK_LINES[show.id][Math.floor((i / count) * FALLBACK_LINES[show.id].length)];
  if (!real && i % 2) return;
  safe('line', () => {
    ctx.ui.subtitle(show.speaker, text, clamp(text.length * 0.07, 3.5, 8));
    if (real) ctx.audio.voice(id, show.hear < 200 ? { pos: show.center } : {});
  });
  quiet = Math.max(quiet, 8);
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
    ctx.ui.subtitle('Revna Harth', text, clamp(text.length * 0.07, 3.5, 7));
    ctx.audio.voice(id, { pos: spot.pos });
  });
  quiet = Math.max(quiet, 8);
}

// ---------------------------------------------------------------- scheduling

function begin(show) {
  const info = PROGRAMME[show.id];
  const state = { line: 0, watched: 0, stamped: false, lines: info.lines || [] };
  try {
    show.start();
  } catch (e) {
    console.warn(`[shows] ${show.id} failed to start`, e);
    show.broken = true;
    return;
  }
  running.set(show.id, state);
  ctx.bus.emit('show:start', { id: show.id });
  if (elapsedOf(show.id) < 5) {
    safe('toast', () => ctx.ui.toast(`Now playing: ${info.name}, ${info.where}`));
    safe('bell', () => ctx.audio.sfx('bell', { volume: 0.5 }));
  }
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

function countdowns() {
  for (const id of bill) {
    const n = untilOf(id);
    const was = lastNext.get(id);
    lastNext.set(id, n);
    if (was === undefined || running.has(id)) continue;
    const info = PROGRAMME[id];
    const crossed = (mark) => was > mark && n <= mark && was - n < 5;
    if (crossed(45)) {
      safe('toast', () => ctx.ui.toast(`${info.name} · 45 seconds · ${info.where}`));
      const pa = announcements.find((a) => a.id === SHOW_PA[id]);
      if (pa && canAnnounce()) announce(pa);
    }
    if (crossed(10)) safe('toast', () => ctx.ui.toast(`${info.name} in ten. Look up.`));
  }
}

function drawHud() {
  if (!hud) return;
  hud.style.display = riding || !ctx.started ? 'none' : 'block';
  if (!bill.length) { hud.style.display = 'none'; return; }
  const now = [...running.keys()][0];
  let soon = bill[0];
  for (const id of bill) if (id !== now && untilOf(id) < untilOf(soon)) soon = id;
  if (soon === now) soon = bill[(bill.indexOf(now) + 1) % bill.length];
  const top = now ? `● Now · ${PROGRAMME[now].name}` : '';
  const bottom = `Next · ${PROGRAMME[soon].name} · ${mmss(untilOf(soon))}`;
  const key = `${top}|${bottom}`;
  if (hud.dataset.key === key) return;
  hud.dataset.key = key;
  hud.textContent = '';
  if (top) {
    const b = document.createElement('div');
    b.textContent = top;
    b.style.cssText = 'color:#ff7ac8;font-size:15px';
    hud.appendChild(b);
  }
  const s = document.createElement('div');
  s.textContent = bottom;
  hud.appendChild(s);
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
    body: `<p>${info.blurb || ''}</p><p>At ${info.where}. The curtain rises in <b>${mmss(untilOf(show.id))}</b>.</p>`,
    actions: [
      {
        label: 'Start the show', primary: true, onClick: () => {
          for (const id of [...running.keys()]) finish(id);
          ctx.clock.force(show.id);
        },
      },
      { label: 'I\'ll be back for it' },
    ],
  });
}

function addSeat(show) {
  const mark = markOf(ctx, 'SHOW', show.id);
  const pos = mark?.pos || show.view || show.center;
  safe('interact', () => ctx.interact.add({
    pos,
    radius: 3.2,
    label: () => (running.has(show.id) ? show.action?.label || 'A proper clap' : `Showtime: ${PROGRAMME[show.id].name} (${mmss(untilOf(show.id))})`),
    onUse: () => useSeat(show),
  }));
}

// ---------------------------------------------------------------- module

async function loadJson(url) {
  try {
    const r = await fetch(url);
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
    if (park?.announcements?.length) announcements = park.announcements;
    for (const [id, info] of Object.entries(park?.shows || {})) {
      const p = PROGRAMME[id];
      if (!p) continue;
      p.name = info.name || p.name;
      p.blurb = info.blurb;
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
    // the ambience beds and one-shots are placed from the same marks (audio/ambience.js)
    safe('ambience', () => placeAmbience(ctx.world));

    if (ctx.ui.panel) {
      hud = ctx.ui.panel('showtimes');
      hud.style.cssText = 'position:absolute;left:18px;top:16px;display:none;pointer-events:none;padding:7px 14px;'
        + 'background:rgba(34,17,52,.72);border:1px solid rgba(230,180,85,.45);border-radius:12px;'
        + 'font:13px Cochin,Baskerville,Georgia,serif;color:#f8ecdc;letter-spacing:.03em';
    }

    ctx.bus.on('dialogue:start', () => { inDialogue = true; });
    ctx.bus.on('dialogue:end', () => { inDialogue = false; quiet = Math.max(quiet, 5); });
    ctx.bus.on('ride:start', (e) => { riding = e?.id || 'ride'; musicShow = null; });
    ctx.bus.on('ride:end', () => { riding = null; });
    ctx.bus.on('park:ready', () => { started = true; });
    ctx.bus.on('ferris:top', () => safe('salute', () => shows.get('fireworks')?.salute()));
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
      if (primed) countdowns();
      primed = true;
      music();
      drawHud();
    }

    paTimer -= step;
    if (paTimer <= 0) {
      if (canAnnounce() && running.size === 0) {
        paTimer = 75 + Math.random() * 30;
        announce(nextAnnouncement());
      } else {
        paTimer = 6;
      }
    }
  },
};
