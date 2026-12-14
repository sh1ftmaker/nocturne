// The pause sheet: Esc while nothing else is open (☰ on a touch screen). Everything that is not walking,
// looking or the one action lives here: Step off (on a ride), Map, Journal, Photo, the finale once earned,
// Tonight (the show times, live, when there are shows), the passport count and the wallet, Recent (ui.log), Quality, View,
// the controls, Reset, and the credit for the voices.
import { keyList } from './ui.js';
import { isTouch } from './touch.js';
import { GROUPS } from '../play/quests.js';

const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};

function ago(ms) {
  const s = Math.max(0, Math.round(ms / 1000));
  if (s < 60) return 'just now';
  const m = Math.round(s / 60);
  return m === 1 ? '1 min ago' : `${m} min ago`;
}

export function createPause(ctx) {
  const { ui, bus, state } = ctx;
  let sheet = null;
  let tick = 0;
  let paintLight = null;
  let lightBound = false;

  // anything that already answers Esc, or holds the guest, keeps the sheet away
  // (not a hold or a ride: Esc pauses in the middle of one, and it carries on when the sheet closes)
  const busy = () => !ctx.started || ui.isModalOpen() || !!ctx.photo?.active
    || (!ctx.holds?.active && !ctx.rides?.active && (ctx.player.isLocked() || !!ctx.player.autopilot));

  function choice(label, options, current, pick) {
    const row = el('div', options.length > 3 ? 'nk-pause-row stack' : 'nk-pause-row');
    row.append(el('span', null, label));
    const set = el('div', 'nk-pause-set');
    const paint = () => { for (const b of set.children) b.classList.toggle('on', b.dataset.value === current()); };
    for (const [value, text, title] of options) {
      const b = el('button', 'nk-btn', text);
      b.dataset.value = value;
      if (title) b.title = title;
      b.addEventListener('click', () => { ctx.audio.sfx('click', { volume: 0.6 }); pick(value); paint(); });
      set.append(b);
    }
    paint();
    row.append(set);
    row.paint = paint;
    return row;
  }

  const section = (title) => {
    const box = el('section', 'nk-pause-sec');
    box.append(el('h3', null, title));
    return box;
  };

  /** Tonight: every show, on now or when it starts, and where. */
  function tonight() {
    const box = section('Tonight');
    const list = el('ul', 'nk-pause-list');
    box.append(list);
    const paint = () => {
      const rows = ctx.shows?.tonight?.() || [];
      list.replaceChildren(...rows.map((r) => {
        const li = el('li');
        li.append(el('b', null, r.on ? 'On now' : r.at), el('span', null, `${r.name}, ${r.where}`));
        if (r.on) li.classList.add('on');
        return li;
      }));
      if (!rows.length) list.append(el('li', null, 'No shows tonight.'));
    };
    paint();
    return { box, paint };
  }

  function progress() {
    const box = section('Progress');
    const ids = Object.values(GROUPS).flat();
    const got = ids.filter((id) => ctx.passport.has(id)).length;
    const list = el('ul', 'nk-pause-list');
    const line = (k, v) => { const li = el('li'); li.append(el('b', null, k), el('span', null, v)); list.append(li); };
    line('Stamps', `${got} of ${ids.length}`);
    line('Glimmers', String(ctx.wallet.balance));
    box.append(list);
    return box;
  }

  function recent() {
    const notes = ui.recent();
    if (!notes.length) return null;
    const box = section('Recent');
    const list = el('ul', 'nk-pause-list');
    const now = performance.now();
    for (const n of notes.slice(0, 6)) {
      const li = el('li');
      li.append(el('b', null, ago(now - n.at)), el('span', null, n.text));
      list.append(li);
    }
    box.append(list);
    return box;
  }

  function open() {
    if (sheet || busy()) return;
    const body = el('div', 'nk-pause');

    // the sheet closes first, so whatever opens next is the only thing up
    const go = (label, fn, primary) => {
      const b = el('button', primary ? 'nk-btn primary' : 'nk-btn', label);
      b.addEventListener('click', () => { ctx.audio.sfx('click', { volume: 0.6 }); sheet?.close(); setTimeout(fn, 0); });
      return b;
    };
    const row = el('div', 'nk-pause-go');
    if (ctx.rides?.active) row.append(go('Step off the ride', () => ctx.rides.stepOff(), true));
    else {
      row.append(
        go('Map', () => ctx.journal?.open('map')),
        go('Journal', () => ctx.journal?.open('passport')),
        go('Photo', () => ctx.photo?.toggle()),
      );
      if (state.get('finale', false) && !ctx.holds?.active) row.append(go('Finale', () => ctx.journal?.finale()));
    }
    body.append(row);

    const show = Object.keys(ctx.clock.shows).length ? tonight() : null;
    if (show) body.append(show.box);
    body.append(progress());
    const log = recent();
    if (log) body.append(log);

    const presets = ctx.post?.presets;
    if (presets) {
      body.append(choice('Quality', ['low', 'medium', 'high'].filter((id) => presets[id]).map((id) => [id, presets[id].label || id]),
        () => ctx.post.quality, (id) => ctx.post.setQuality(id)));
    }
    if (ctx.lightModes?.list?.length) {
      const lightRow = choice(
        'Baked Light (G)',
        ctx.lightModes.list.map((m) => [m.id, m.short || m.label || m.id, m.label && m.label !== m.short ? m.label : '']),
        () => ctx.lightModes.current()?.id,
        (id) => ctx.lightModes.set(id),
      );
      body.append(lightRow);
      paintLight = lightRow.paint;
      if (!lightBound && typeof ctx.lightModes.onChange === 'function') {
        lightBound = true;
        ctx.lightModes.onChange(() => paintLight?.());
      }
    } else {
      const baked = ctx.lights?.baked;
      if (baked?.setMode && (baked.hasVolume || baked.hasLamps)) {
        body.append(choice('Baked Light (G)', [['shadows', 'Shadows'], ['full', 'Shadows + GI'], ['off', 'Off']],
          () => baked.mode || 'off', (v) => baked.setMode(v)));
      }
    }
    body.append(choice('View', [['first', 'First person'], ['third', 'Third person']],
      () => ctx.player.view, (v) => { ctx.player.view = v; state.set('view', v); }));

    const keys = el('dl', 'nk-pause-keys');
    for (const [key, what] of keyList()) {
      const item = el('div');
      item.append(el('dt', null, key), el('dd', null, what));
      keys.append(item);
    }
    body.append(keys);

    // two clicks to erase: the first one only asks
    const reset = el('button', 'nk-link', 'Reset progress');
    let armed = false;
    reset.addEventListener('click', () => {
      if (!armed) {
        armed = true;
        reset.textContent = `Erase all stamps, items and Glimmers? ${isTouch() ? 'Tap' : 'Click'} again to confirm.`;
        reset.classList.add('armed');
        return;
      }
      state.reset();
      location.reload();
    });
    body.append(reset);
    // the voices were made up and spoken with Breeze TTS 2 (non-commercial licence, which asks to be named)
    body.append(el('p', 'nk-pause-credit', 'Voices: Breeze TTS 2 by BreezeBlue, non-commercial'));

    if (show) tick = setInterval(show.paint, 1000);
    sheet = ui.modal({
      title: 'Paused',
      body,
      className: 'nk-pause-sheet',
      actions: [{ label: 'Resume', primary: true, onClick: () => { setTimeout(() => ui.captureMouse(), 0); } }],
      onClose() { clearInterval(tick); paintLight = null; sheet = null; },
    });
  }

  window.addEventListener('keydown', (e) => {
    if (e.code !== 'Escape' || e.repeat || e.defaultPrevented) return;
    open();
  });
  bus.on('ui:escape', open);

  return { open, close: () => sheet?.close(), get active() { return !!sheet; } };
}
