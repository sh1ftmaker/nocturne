// Park map (M), journal (J): passport, quests, hearts, backpack, showtimes, album, settings. No standing HUD:
// a quest row flashes when its count moves, and the journal's head carries the next show and the night bill;
// passport podiums, stamp thud, and the grand finale. Publishes ctx.journal.open(tab).
import { h, loadPark, openModal, injectStyle, typing, spot, toast, sfx, give, rand, MASCOTS } from '../play/common.js';
import { itemCanvas } from '../play/art.js';
import { createMap, travel } from '../play/map.js';
import { GROUPS, FINALE_AT, progress, questDone, checkQuests } from '../play/quests.js';
import { isTouch } from '../core/touch.js';

let ctx = null;
let park = null;
let hud = null; // where quest rows flash
const questSeen = new Map(); // quest id -> last count shown
let book = null; // open journal: { modal, tab, show(tab), tick, head, dispose }
let timer = 0;
let finaleParty = null;

const SHOW_START = { soundcheck: 60, changing: 150, paperstar: 210, watch: 270, cabaret: 330, parade: 420, fireworks: 540 };
const SEALS = {
  hub: '⛲', court: '⚔️', hexwood: '🔮', circuit: '⚡', lagoon: '⚓', revue: '🎭',
  carousel: '🎠', ferris: '🎡', manor: '👻', coaster: '🎢', boat: '🛶', swingship: '🏴‍☠️',
  soundcheck: '🎸', changing: '🛡️', paperstar: '⭐', watch: '🔭', cabaret: '💃', parade: '🏮', fireworks: '🎆',
  knight: '🎀', roxy: '🎤', witch: '🌙', pirate: '🧭', princess: '👑', valkyrie: '🗡️', finale: '💞',
};

const COUNT_WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
const companySize = () => Object.keys(MASCOTS).length;
const countWord = () => COUNT_WORDS[companySize()] || String(companySize());
const listNames = (names) => (names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names.at(-1)}` : names.join(''));

const stampName = (id) => park.zones[id]?.name || park.rides[id]?.name || park.shows[id]?.name
  || MASCOTS[id]?.name || (id === 'finale' ? 'One More Song' : ctx.together?.evenings.stampName(id) || id);
const sealOf = (id) => SEALS[id] || ctx.together?.evenings.seal(id) || '✦';

const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

const sinceStart = (id) => (ctx.clock.t - SHOW_START[id] + 600) % 600;
const running = (id) => sinceStart(id) < (park.shows[id]?.duration || 55);

// ---------------------------------------------------------------- stamps

let thudQueue = Promise.resolve();
function thud(id) {
  thudQueue = thudQueue.then(() => new Promise((resolve) => {
    const el = h('div', { class: 'nk-thud' },
      h('small', {}, 'NOCTURNE'), h('span', {}, sealOf(id)), h('b', {}, stampName(id)), h('small', {}, 'GOLD SEAL'));
    ctx.ui.root.append(el);
    setTimeout(() => sfx(ctx, 'stamp'), 240);
    setTimeout(() => { el.remove(); resolve(); }, 2200);
  }));
}

// ---------------------------------------------------------------- pages

function passportPage() {
  const section = (title, ids) => {
    const got = ids.filter((id) => ctx.passport.has(id)).length;
    return [
      h('div', { class: 'nk-section' }, `${title}  ${got} / ${ids.length}`),
      h('div', { class: 'nk-passport' }, ids.map((id) => {
        const have = ctx.passport.has(id);
        return h('div', { class: `nk-slot${have ? ' got' : ''}` },
          h('div', { class: 'nk-seal' }, have ? sealOf(id) : '?'), stampName(id));
      })),
    ];
  };
  return h('div', {},
    h('p', { class: 'nk-muted' }, 'Every land has a gold lectern with a stamp. Rides, shows and the mascots stamp it too.'),
    section('Districts', GROUPS.zone), section('Rides', GROUPS.ride), section('Shows', GROUPS.show), section('The Company', GROUPS.mascot),
    ...(() => {
      const evenings = ctx.together?.evenings.passport();
      if (!evenings?.ids.length) return [];
      return [section(`${evenings.title} · ${evenings.total} to find`, evenings.ids)];
    })(),
    ctx.passport.has('finale') ? section('The Grand Finale', ['finale']) : null);
}

function questPage() {
  const done = questDone(ctx);
  const rows = [...park.quests].sort((a, b) => done.includes(a.id) - done.includes(b.id)).map((q) => {
    const p = progress(ctx, park, q);
    const finished = done.includes(q.id);
    return h('div', { class: `nk-line${finished ? ' done' : ''}` },
      h('div', { class: 'grow' }, h('b', {}, q.title), h('div', { class: 'nk-muted' }, q.desc),
        h('div', { class: 'nk-bar' }, h('i', { style: `width:${finished ? 100 : (p.value / p.need) * 100}%` }))),
      h('span', { class: 'nk-gold' }, finished ? '✓ done' : `+${typeof q.reward === 'number' ? q.reward : q.reward?.glimmers || 10} gl.`));
  });
  return h('div', { class: 'nk-list' }, rows);
}

function heartsPage() {
  // one plain sentence each: how it stands between you is shown by how she behaves, not by a meter
  const rows = Object.entries(MASCOTS).map(([id, m]) => h('div', { class: 'nk-line' },
    h('div', { class: 'nk-heartface', style: `background:${m.color}33;color:${m.color}` }, SEALS[id]),
    h('div', { class: 'grow' }, h('b', {}, m.name), h('div', { class: 'nk-muted' }, ctx.heart.sentence(id))),
    h('button', {
      class: 'nk-btn',
      onclick() {
        const live = ctx.mascots?.get?.(id);
        const s = spot(ctx, 'MASCOT', id);
        const pos = live?.pos || s?.pos;
        const yaw = live ? live.yaw : s?.yaw || 0;
        if (!pos) return;
        const at = new ctx.THREE.Vector3(pos.x + Math.sin(yaw) * 3.4, 0, pos.z + Math.cos(yaw) * 3.4);
        if (travel(ctx, at, yaw + Math.PI)) book?.modal.close();
      },
    }, 'Visit')));
  const ready = Object.keys(MASCOTS).filter((id) => ctx.heart.warmth(id) >= FINALE_AT).length;
  return h('div', { class: 'nk-list' },
    h('p', { class: 'nk-muted' }, ctx.state.get('finale', false)
      ? 'You have seen the finale. You can watch it again below.'
      : `When all ${countWord()} of them really like you, they put on a finale. ${ready} of ${companySize()} so far.`),
    rows,
    ctx.state.get('finale', false) ? h('div', { class: 'nk-row' }, h('button', { class: 'nk-btn primary', onclick: () => { book?.modal.close(); startParty(); } }, 'Replay the finale')) : null);
}

function backpackPage(rerender) {
  const items = ctx.inventory.list();
  if (!items.length) return h('p', { class: 'nk-muted' }, 'Empty. Prizes, treats and souvenirs go here.');
  return h('div', { class: 'nk-grid' }, items.map((item) => {
    const actions = h('div', { class: 'nk-row' });
    if (item.kind === 'food') {
      actions.append(h('button', {
        class: 'nk-btn primary',
        onclick() {
          if (!ctx.shops) return;
          ctx.inventory.remove?.(item.id);
          book?.modal.close();
          ctx.shops.eat(item);
        },
      }, 'Eat it'));
    } else if (ctx.shops?.isWearable(item.id)) {
      actions.append(h('button', {
        class: `nk-btn${ctx.shops.isWorn(item.id) ? ' on' : ' primary'}`,
        onclick() { ctx.shops.toggleWear(item.id); rerender(); },
      }, ctx.shops.isWorn(item.id) ? 'Take off' : 'Wear'));
    }
    return h('div', { class: 'nk-item' },
      itemCanvas(item, 72),
      h('b', {}, `${item.name}${item.count > 1 ? ` ×${item.count}` : ''}`),
      h('small', {}, item.desc || ''),
      actions);
  }));
}

function showsPage() {
  const list = h('div', { class: 'nk-list' });
  const rows = Object.keys(SHOW_START).map((id) => {
    const info = park.shows[id] || { name: id, blurb: '' };
    const when = h('span', { class: 'nk-gold', style: 'min-width:74px;text-align:right' });
    const node = h('div', { class: 'nk-line' },
      h('div', { class: 'nk-heartface' }, SEALS[id]),
      h('div', { class: 'grow' }, h('b', {}, info.name), ctx.passport.has(id) ? h('span', { class: 'nk-gold' }, '  ✓') : null,
        h('div', { class: 'nk-muted' }, `${park.zones[info.zone]?.name || 'Ring road'} · ${info.blurb || ''}`)),
      when,
      h('button', {
        class: 'nk-btn primary',
        onclick() { ctx.clock.force(id); sfx(ctx, 'bell'); toast(ctx, `${info.name} is starting.`); update(); },
      }, 'Cue it now'),
      h('button', {
        class: 'nk-btn',
        onclick() {
          const s = spot(ctx, 'SHOW', id);
          if (s && travel(ctx, s.pos, s.real ? s.yaw : Math.atan2(-s.pos.x, -s.pos.z))) book?.modal.close();
        },
      }, 'Go'));
    return { id, node, when };
  });
  function update() {
    for (const r of rows) r.when.textContent = running(r.id) ? 'ON NOW' : `in ${mmss(ctx.clock.next(r.id))}`;
  }
  list.append(...[...rows].sort((a, b) => ctx.clock.next(a.id) - ctx.clock.next(b.id)).map((r) => r.node));
  update();
  return { node: list, tick: update };
}

function albumPage(rerender) {
  const album = ctx.state.get('album', []);
  if (!album.length) return h('p', { class: 'nk-muted' }, 'No photos yet. Press P anywhere to take one.');
  return h('div', { class: 'nk-album' }, album.map((shot, i) => h('figure', {},
    h('img', { src: shot.img, alt: shot.caption }),
    h('figcaption', {}, h('span', {}, shot.caption),
      h('span', { class: 'nk-row' },
        h('a', { class: 'nk-btn', href: shot.img, download: `nocturne-${i + 1}.jpg` }, 'Save'),
        h('button', {
          class: 'nk-btn',
          onclick() { ctx.state.set('album', album.filter((_, j) => j !== i)); rerender(); },
        }, 'Remove'))))));
}

const VOLUMES = [['master', 'Everything'], ['music', 'Music'], ['sfx', 'Effects'], ['ambience', 'Ambience']];
const QUALITIES = ['low', 'medium', 'high'];

function applyVolumes() {
  for (const [kind, v] of Object.entries(ctx.state.get('settings.volumes', {}))) ctx.audio.setVolume(kind, v);
}

// the post module owns what each level means
function setQuality(name) {
  if (ctx.post?.setQuality) ctx.post.setQuality(name);
  else {
    ctx.state.set('quality', name);
    ctx.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, { low: 0.9, medium: 1.15, high: 1.5 }[name]));
    ctx.engine?.resize?.();
  }
}

function settingsPage(rerender) {
  const volumes = ctx.state.get('settings.volumes', {});
  const rows = VOLUMES.map(([kind, label]) => {
    const value = volumes[kind] ?? 1;
    const out = h('span', {}, `${Math.round(value * 100)}%`);
    const input = h('input', { type: 'range', min: 0, max: 100, value: Math.round(value * 100) });
    input.addEventListener('input', () => {
      const v = input.value / 100;
      out.textContent = `${input.value}%`;
      volumes[kind] = v;
      ctx.state.set('settings.volumes', volumes);
      ctx.audio.setVolume(kind, v);
    });
    return h('label', { class: 'nk-setting' }, h('span', {}, label), input, out);
  });
  const current = ctx.post?.quality || ctx.state.get('quality', 'high');
  return h('div', {},
    h('div', { class: 'nk-section' }, 'Sound'), rows,
    h('div', { class: 'nk-section' }, 'Picture'),
    h('div', { class: 'nk-row' }, QUALITIES.map((q) => h('button', {
      class: `nk-btn${q === current ? ' on' : ''}`,
      onclick() { setQuality(q); rerender(); },
    }, q[0].toUpperCase() + q.slice(1)))),
    h('div', { class: 'nk-section' }, 'Controls'),
    h('p', {}, isTouch()
      ? 'Left thumb walk (push far to run) · right thumb look · tap to touch · the button by the thumb to use things · ☰ map, journal, photo, view'
      : 'WASD walk · Shift run · mouse look · E interact · V view · M map · J journal · P photo · Esc close'));
}

// ---------------------------------------------------------------- journal window

const TABS = [['map', 'Map'], ['passport', 'Passport'], ['quests', 'Quests'], ['hearts', 'Hearts'], ['backpack', 'Backpack'], ['shows', 'Showtimes'], ['album', 'Album'], ['settings', 'Settings']];

function open(tab = 'passport') {
  if (book && !book.modal.closed) { book.show(tab); return; }
  if (ctx.ui.isModalOpen() || ctx.holds?.active) return;
  const tabs = h('div', { class: 'nk-tabs' });
  const page = h('div', { class: 'nk-page' });
  const tonight = h('div', { class: 'nk-tonight' });
  const state = { tab: null, tick: null, dispose: null, modal: null, head: () => { const t = tonightLine(); if (tonight.textContent !== t) tonight.textContent = t; } };

  function show(name) {
    state.dispose?.();
    state.dispose = state.tick = null;
    const scroll = name === state.tab ? page.scrollTop : 0;
    state.tab = name;
    for (const b of tabs.children) b.classList.toggle('on', b.dataset.tab === name);
    const again = () => show(name);
    let node;
    if (name === 'map') {
      const map = createMap(ctx, park, () => state.modal.close());
      node = map.node;
      state.dispose = map.dispose;
    } else if (name === 'shows') {
      const s = showsPage();
      node = s.node;
      state.tick = s.tick;
    } else {
      node = ({ passport: passportPage, quests: questPage, hearts: heartsPage, backpack: backpackPage, album: albumPage, settings: settingsPage }[name] || passportPage)(again);
    }
    page.replaceChildren(node);
    page.scrollTop = scroll;
  }

  for (const [id, label] of TABS) {
    tabs.append(h('button', { class: 'nk-btn', 'data-tab': id, onclick: () => { sfx(ctx, 'click'); show(id); } }, label));
  }
  state.show = show;
  state.modal = openModal(ctx, {
    title: 'Night Passport',
    body: h('div', { class: 'nk-journal' }, tonight, tabs, page),
    className: 'nk-wide',
    onClose() { state.dispose?.(); if (book === state) book = null; },
  });
  book = state;
  state.head();
  show(tab);
}

// ---------------------------------------------------------------- grand finale

function confetti(seconds = 7) {
  const cv = h('canvas', { class: 'nk-confetti' });
  cv.width = window.innerWidth;
  cv.height = window.innerHeight;
  ctx.ui.root.append(cv);
  const g = cv.getContext('2d');
  const cols = ['#ff4fb4', '#ffcf5a', '#69f0ff', '#b06bff', '#fff0c8'];
  const bits = Array.from({ length: 220 }, (_, i) => ({ x: rand(0, cv.width), y: rand(-cv.height, 0), v: rand(80, 220), s: rand(5, 10), c: cols[i % cols.length], p: rand(0, 7) }));
  let last = performance.now();
  const start = last;
  (function frame(now = last) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    const t = (now - start) / 1000;
    if (t > seconds) { cv.remove(); return; }
    g.clearRect(0, 0, cv.width, cv.height);
    g.globalAlpha = Math.min(1, seconds - t);
    for (const b of bits) {
      b.y += b.v * dt;
      b.x += Math.sin(t * 3 + b.p) * 40 * dt;
      g.fillStyle = b.c;
      g.fillRect(b.x, b.y, b.s, b.s * (0.3 + Math.abs(Math.sin(t * 6 + b.p)) * 0.5));
    }
    requestAnimationFrame(frame);
  })();
}

function endParty() {
  if (!finaleParty) return;
  for (const id of finaleParty.held) ctx.mascots?.release?.(id, 'finale');
  finaleParty = null;
}

// Gather the company at the fountain, with fireworks over the castle behind.
function startParty() {
  endParty();
  if (ctx.player.isLocked?.() || ctx.holds?.active) return;
  const T = ctx.THREE;
  ctx.player.teleport(new T.Vector3(0, 0, 19), Math.PI);
  ctx.mascots?.unfollow?.();
  const held = [];
  const middle = (companySize() - 1) / 2;
  Object.keys(MASCOTS).forEach((id, i) => {
    // a shallow arc centred in front of the fountain, however many are in the company
    const x = (i - middle) * 2.3;
    const ok = ctx.mascots?.hold?.(id, 'finale', { pos: new T.Vector3(x, 0, 11.2 + Math.abs(i - middle) * 0.5), yaw: -x * 0.06, anim: i % 2 ? 'cheer' : 'dance' });
    if (ok) held.push(id);
  });
  finaleParty = { held, time: 75 };
  ctx.clock.force('fireworks');
  sfx(ctx, 'cheer');
  sfx(ctx, 'applause');
  confetti();
}

function finale() {
  ctx.state.set('finale', true);
  ctx.passport.stamp('finale');
  ctx.wallet.earn(200);
  give(ctx, { id: 'finale_crown', name: 'Crown of One More Song', icon: '👑', desc: `A gold crown from all ${countWord()} of them.`, kind: 'wearable', art: 'crown' });
  if (ctx.shops && !ctx.shops.isWorn('finale_crown')) ctx.shops.toggleWear('finale_crown');
  sfx(ctx, 'win');
  confetti(5);
  const modal = openModal(ctx, {
    title: 'The Grand Finale',
    className: 'nk-wide',
    body: h('div', { class: 'nk-shop', style: 'text-align:center' },
      h('p', {}, `${listNames(Object.values(MASCOTS).map((m) => m.short))} all like you. They want you at the fountain for the finale, with fireworks.`),
      itemCanvas({ id: 'finale_crown', name: 'crown', art: 'crown' }, 130),
      h('p', { class: 'nk-gold' }, 'Crown of One More Song · +200 Glimmers · a gold passport stamp'),
      h('div', { class: 'nk-row', style: 'justify-content:center' },
        h('button', { class: 'nk-btn primary', onclick: () => { modal.close(); startParty(); } }, 'Go to the fountain'),
        h('button', { class: 'nk-btn', onclick: () => modal.close() }, 'Later'))),
  });
}

// ---------------------------------------------------------------- what used to be the HUD

/** One line for the journal's head: what is on, what is next, and how the night bill stands. */
function tonightLine() {
  const ids = Object.keys(SHOW_START).filter((id) => park.shows[id]);
  const on = ids.find(running);
  const next = ids.filter((id) => id !== on).sort((a, b) => ctx.clock.next(a) - ctx.clock.next(b))[0];
  const parts = [];
  if (on) parts.push(`● Now · ${park.shows[on].name}`);
  if (next) parts.push(`Next show · ${park.shows[next].name} · ${mmss(ctx.clock.next(next))}`);
  parts.push(`Quests · ${questDone(ctx).length} of ${park.quests.length} done`);
  return parts.join('   ·   ');
}

/** A quest row shows for a few seconds when its count moves (a finished one gets its toast instead). */
function flashQuests() {
  const done = questDone(ctx);
  for (const q of park.quests) {
    if (done.includes(q.id)) continue;
    const p = progress(ctx, park, q);
    const was = questSeen.get(q.id);
    questSeen.set(q.id, p.value);
    if (was === undefined || was === p.value || p.done) continue;
    hud.querySelector(`[data-quest="${q.id}"]`)?.remove();
    const row = h('div', { class: 'nkp-box nkp-quest', 'data-quest': q.id }, // how she feels about you is never a number on the screen: those quests show their bar only
      `${q.title}${p.need > 1 && q.type !== 'affection' ? `  ${p.value}/${p.need}` : ''}`,
      h('div', { class: 'nk-bar' }, h('i', { style: `width:${(p.value / p.need) * 100}%` })));
    hud.append(row);
    while (hud.children.length > 3) hud.firstChild.remove();
    setTimeout(() => row.classList.add('out'), 3500);
    setTimeout(() => row.remove(), 4000);
  }
}

export default {
  id: 'journal',

  async init(c) {
    ctx = c;
    injectStyle();
    park = await loadPark();

    hud = ctx.ui.panel('play-hud', 'nkp-hud');

    window.addEventListener('keydown', (e) => {
      if (e.repeat || e.metaKey || e.ctrlKey || e.altKey || typing(e) || ctx.started === false) return;
      if (e.code !== 'KeyM' && e.code !== 'KeyJ') return;
      const tab = e.code === 'KeyM' ? 'map' : 'passport';
      if (book && !book.modal.closed) {
        if ((book.tab === 'map') === (tab === 'map')) book.modal.close();
        else book.show(tab);
      } else if (!ctx.photo?.active) open(tab);
    });

    for (const id of GROUPS.zone) {
      const at = spot(ctx, 'STAMP', id);
      if (!at) continue;
      const name = park.zones[id]?.name || id;
      ctx.interact.add({
        pos: at.pos,
        radius: 2.4,
        label: () => (ctx.passport.has(id) ? `Show off your ${name} stamp` : `Stamp this passport · ${name}`),
        onUse: () => { if (!ctx.passport.stamp(id)) open('passport'); },
      });
    }

    ctx.bus.on('stamp', ({ id }) => thud(id));
    applyVolumes();

    ctx.journal = { open, finale: startParty };
  },

  update(dt) {
    if (!ctx) return;
    book?.head?.();
    book?.tick?.();
    if (finaleParty) {
      finaleParty.time -= dt;
      const far = Math.hypot(ctx.player.position.x, ctx.player.position.z) > 40;
      if (finaleParty.time <= 0 || far) endParty();
    }
    timer -= dt;
    if (timer > 0) return;
    timer = 0.5;
    if (!ctx.started) return;
    hud.classList.toggle('away', !!ctx.player.isLocked?.() || ctx.ui.isModalOpen());
    flashQuests();
    checkQuests(ctx, park);
    if (!ctx.state.get('finale', false) && !ctx.ui.isModalOpen() && !ctx.player.isLocked?.() && !ctx.holds?.active && !ctx.talk?.active
      && Object.keys(MASCOTS).every((id) => ctx.heart.warmth(id) >= FINALE_AT)) finale();
  },
};
