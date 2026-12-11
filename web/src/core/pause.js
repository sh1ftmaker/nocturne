// The pause sheet: Esc while nothing else is open. Resume, picture quality, view, keys, reset.
import { KEYS } from './ui.js';

const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};

export function createPause(ctx) {
  const { ui, bus, state } = ctx;
  let sheet = null;

  // anything that already answers Esc, or holds the guest, keeps the sheet away
  // (not a hold: Esc pauses in the middle of one, and it carries on when the sheet closes)
  const busy = () => !ctx.started || ui.isModalOpen() || !!ctx.photo?.active || !!ctx.rides?.active
    || (!ctx.holds?.active && (ctx.player.isLocked() || !!ctx.player.autopilot));

  function choice(label, options, current, pick) {
    const row = el('div', 'nk-pause-row');
    row.append(el('span', null, label));
    const set = el('div', 'nk-pause-set');
    const paint = () => { for (const b of set.children) b.classList.toggle('on', b.dataset.value === current()); };
    for (const [value, text] of options) {
      const b = el('button', 'nk-btn', text);
      b.dataset.value = value;
      b.addEventListener('click', () => { ctx.audio.sfx('click', { volume: 0.6 }); pick(value); paint(); });
      set.append(b);
    }
    paint();
    row.append(set);
    return row;
  }

  function open() {
    if (sheet || busy()) return;
    const body = el('div', 'nk-pause');

    const presets = ctx.post?.presets;
    if (presets) {
      body.append(choice('Quality', ['low', 'medium', 'high'].filter((id) => presets[id]).map((id) => [id, presets[id].label || id]),
        () => ctx.post.quality, (id) => ctx.post.setQuality(id)));
    }
    body.append(choice('View', [['first', 'First person'], ['third', 'Third person']],
      () => ctx.player.view, (v) => { ctx.player.view = v; state.set('view', v); }));

    const keys = el('dl', 'nk-pause-keys');
    for (const [key, what] of KEYS) {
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
        reset.textContent = 'Erase every stamp, heart and glimmer? Click again to confirm.';
        reset.classList.add('armed');
        return;
      }
      state.reset();
      location.reload();
    });
    body.append(reset);

    sheet = ui.modal({
      title: 'Paused',
      body,
      className: 'nk-pause-sheet',
      actions: [{ label: 'Resume', primary: true, onClick: () => { setTimeout(() => ui.captureMouse(), 0); } }],
      onClose() { sheet = null; },
    });
  }

  window.addEventListener('keydown', (e) => {
    if (e.code !== 'Escape' || e.repeat || e.defaultPrevented) return;
    open();
  });
  bus.on('ui:escape', open);

  return { open, close: () => sheet?.close(), get active() { return !!sheet; } };
}
