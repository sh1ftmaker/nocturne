// The pause sheet: Esc while nothing else is open (☰ on a touch screen). Resume, picture quality, view, keys,
// reset; on a touch screen also the map, the journal and photo mode, which have no keys there.
import { keyList } from './ui.js';
import { isTouch } from './touch.js';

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

    if (isTouch()) {
      // the sheet closes first, so whatever opens next is the only thing up
      const go = (label, fn) => {
        const b = el('button', 'nk-btn', label);
        b.addEventListener('click', () => { ctx.audio.sfx('click', { volume: 0.6 }); sheet?.close(); setTimeout(fn, 0); });
        return b;
      };
      const row = el('div', 'nk-pause-go');
      row.append(
        go('Map', () => ctx.journal?.open('map')),
        go('Journal', () => ctx.journal?.open('passport')),
        go('Photo', () => ctx.photo?.toggle()),
      );
      body.append(row);
    }

    const presets = ctx.post?.presets;
    if (presets) {
      body.append(choice('Quality', ['low', 'medium', 'high'].filter((id) => presets[id]).map((id) => [id, presets[id].label || id]),
        () => ctx.post.quality, (id) => ctx.post.setQuality(id)));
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
        reset.textContent = `Erase every stamp, heart and glimmer? ${isTouch() ? 'Tap' : 'Click'} again to confirm.`;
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
