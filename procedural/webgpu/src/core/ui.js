// DOM UI toolkit: panels, modals, the wallet, the start-of-play control list and the use cue.
// During play the only text on screen is the park's time (top left), the control list at the start and the mascots' own
// words (talk/caption.js). Notes from shows, rides, stamps and quests go to log(), which the pause sheet shows.
// toast() only prints inside an open sheet (a shop's or a game's receipt); outside one it does nothing.
import { isTouch, TOUCH_KEYS } from './touch.js';
import { recast } from '../people/recast.js';

const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};

export const KEYS = [
  ['Mouse', 'look'], ['W A S D', 'walk (Shift: run)'], ['Click or E', 'use, or be friendly to her'], ['Nod the mouse', 'yes please, hold me'], ['Shake it', 'no, let go'],
  ['Esc', 'pause, map, journal'],
];
/** The control list for whatever the guest is holding. */
export const keyList = () => (isTouch() ? TOUCH_KEYS : KEYS);
const HINTED = 'nocturne.hinted';
const LOG_SIZE = 12;

export function createUI({ root, canvas, bus, audio }) {
  const panels = new Map();
  const modals = [];
  const listeners = new Set();
  const notes = []; // { text, at }: newest last

  const hud = el('div', 'nk-hud');
  const wallet = el('div', 'nk-wallet nk-glass');
  const walletNum = el('b');
  wallet.append(el('span', 'nk-coin', '✦'), walletNum, el('small', null, 'Glimmers'));
  const toasts = el('div', 'nk-toasts');
  // a small ring at the middle of the view while something usable is in reach; no words
  const cue = el('div', 'nk-cue');
  const hint = el('div', 'nk-hint');
  const topLeft = el('div', 'nk-topleft');
  const time = el('div', 'nk-time');
  topLeft.append(time);

  // Top-right expandable Graphics mixer menu (collapsed by default)
  const gfxWrap = el('div', 'nk-gfx');
  const stopProp = (e) => { e.stopPropagation(); };
  gfxWrap.addEventListener('pointerdown', stopProp);
  gfxWrap.addEventListener('mousedown', stopProp);
  gfxWrap.addEventListener('click', stopProp);

  const gfxToggle = el('button', 'nk-gfx-toggle nk-glass');
  gfxToggle.type = 'button';
  gfxToggle.setAttribute('aria-expanded', 'false');
  gfxToggle.title = 'Graphics settings (G)';
  const gfxTitle = el('span', 'nk-gfx-title', 'Graphics');
  const gfxCaret = el('span', 'nk-gfx-caret', '▾');
  gfxToggle.append(gfxTitle, gfxCaret);

  const gfxPanel = el('div', 'nk-gfx-panel nk-glass');
  gfxPanel.hidden = true;

  const fmtPct = (v) => `${Math.round(v * 100)}%`;
  const fmtBloomPct = (v) => `${Math.round((v / 0.8) * 100)}%`;
  const fmtDec2 = (v) => Number(v).toFixed(2);

  const GFX_CONTROLS = [
    { key: 'bakedShadows', label: 'Baked Shadows', options: [[false, 'Off'], [true, 'On']] },
    { key: 'bakedGi',      label: 'Baked Path-Traced GI', options: [['off', 'Off'], ['moody', 'Moody'], ['full', 'Full']] },
    {
      key: 'puddles', label: 'Puddle Reflections (SSR)', options: [[false, 'Off'], [true, 'On']],
      sliders: [
        { key: 'puddleStrength', label: 'Strength', min: 0,    max: 2,    step: 0.05, def: 1.0,  fmt: fmtPct },
        { key: 'puddleCoverage', label: 'Coverage', min: 0.10, max: 0.80, step: 0.02, def: 0.42, fmt: fmtPct },
      ],
    },
    {
      key: 'ssgi', label: 'Real-Time SSGI', options: [[false, 'Off'], [true, 'On']],
      sliders: [
        { key: 'ssgiStrength', label: 'Strength', min: 0, max: 1.5, step: 0.05, def: 0.45, fmt: fmtPct },
      ],
    },
    {
      key: 'gtao', label: 'GTAO (Ambient Occlusion)', options: [[false, 'Off'], [true, 'On']],
      sliders: [
        { key: 'gtaoStrength', label: 'Strength', min: 0, max: 1.5, step: 0.05, def: 0.78, fmt: fmtPct },
      ],
    },
    {
      key: 'fogScatter', label: 'Atmospheric Fog Scatter', options: [[false, 'Off'], [true, 'On']],
      sliders: [
        { key: 'fogScatterStrength', label: 'Strength', min: 0, max: 1.5, step: 0.05, def: 0.55, fmt: fmtPct },
      ],
    },
    {
      key: 'volFog', label: 'Volumetric Fog', options: [[false, 'Off'], [true, 'On']],
      sliders: [
        { key: 'volFogStrength', label: 'Density', min: 0, max: 1.5, step: 0.05, def: 0.60, fmt: fmtPct },
      ],
    },
    {
      key: 'godRays', label: 'God-Rays (Light Shafts)', options: [[false, 'Off'], [true, 'On']],
      sliders: [
        { key: 'godRaysStrength', label: 'Strength', min: 0, max: 1.5, step: 0.05, def: 0.65, fmt: fmtPct },
      ],
    },
    {
      key: 'glare', label: 'Anamorphic Neon Glare', options: [[false, 'Off'], [true, 'On']],
      sliders: [
        { key: 'glareStrength', label: 'Strength', min: 0, max: 1.0, step: 0.05, def: 0.35, fmt: fmtPct },
      ],
    },
    { key: 'bloomStrength', label: 'HDR Bloom', sliderOnly: true, min: 0,    max: 0.8,  step: 0.02, def: 0.24, fmt: fmtBloomPct },
    { key: 'exposure',      label: 'Exposure',  sliderOnly: true, min: 0.65, max: 1.35, step: 0.02, def: 0.90, fmt: fmtDec2 },
  ];

  let gfxApi = null;
  let gfxUnsub = null;
  let gfxOpen = false;
  const gfxButtons = new Map();
  const gfxSliders = [];

  function buildSliderRow(spec, parentKey, solo) {
    const sRow = el('div', solo ? 'nk-gfx-slider-row solo' : 'nk-gfx-slider-row');
    const sLabel = el('span', solo ? 'nk-gfx-label' : 'nk-gfx-slider-label', spec.label);
    const valEl = el('span', 'nk-gfx-val', spec.fmt(spec.def));
    const range = document.createElement('input');
    range.type = 'range';
    range.className = 'nk-gfx-range';
    range.min = String(spec.min);
    range.max = String(spec.max);
    range.step = String(spec.step);
    range.value = String(spec.def);
    range.setAttribute('aria-label', solo ? spec.label : `${parentKey} ${spec.label}`);

    const stopOnly = (e) => { e.stopPropagation(); };
    sRow.addEventListener('pointerdown', stopOnly);
    sRow.addEventListener('mousedown', stopOnly);
    range.addEventListener('pointerdown', stopOnly);
    range.addEventListener('mousedown', stopOnly);
    range.addEventListener('click', stopOnly);
    const onRangeUpdate = (e) => {
      e.stopPropagation();
      const num = parseFloat(range.value);
      if (!Number.isFinite(num)) return;
      valEl.textContent = spec.fmt(num);
      gfxApi?.set(spec.key, num);
    };
    range.addEventListener('input', onRangeUpdate);
    range.addEventListener('change', onRangeUpdate);

    if (solo) {
      const head = el('div', 'nk-gfx-slider-head');
      head.append(sLabel, valEl);
      sRow.append(head, range);
    } else {
      sRow.append(sLabel, range, valEl);
    }

    gfxSliders.push({ key: spec.key, parentKey, row: sRow, range, valEl, fmt: spec.fmt, def: spec.def });
    return sRow;
  }

  for (const ctrl of GFX_CONTROLS) {
    const row = el('div', 'nk-gfx-row');
    if (ctrl.sliderOnly) {
      row.append(buildSliderRow(ctrl, null, true));
      gfxPanel.append(row);
      continue;
    }
    row.append(el('span', 'nk-gfx-label', ctrl.label));
    const seg = el('div', 'nk-gfx-seg');
    const btns = [];
    for (const [val, text] of ctrl.options) {
      const btn = el('button', 'nk-gfx-opt', text);
      btn.type = 'button';
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        e.preventDefault();
        btn.blur();
        audio.sfx('click', { volume: 0.45 });
        gfxApi?.set(ctrl.key, val);
      });
      seg.append(btn);
      btns.push({ btn, val });
    }
    gfxButtons.set(ctrl.key, btns);
    row.append(seg);
    if (ctrl.sliders?.length) {
      for (const s of ctrl.sliders) {
        row.append(buildSliderRow(s, ctrl.key, false));
      }
    }
    gfxPanel.append(row);
  }

  function paintGraphics() {
    if (!gfxApi) return;
    const st = gfxApi.state;
    for (const [key, btns] of gfxButtons) {
      const cur = st[key];
      for (const { btn, val } of btns) {
        const active = cur === val;
        btn.classList.toggle('on', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      }
    }
    for (const s of gfxSliders) {
      const cur = typeof st[s.key] === 'number' ? st[s.key] : s.def;
      if (Math.abs(parseFloat(s.range.value) - cur) > 1e-4) {
        s.range.value = String(cur);
      }
      s.valEl.textContent = s.fmt(cur);
      const disabled = s.parentKey ? !st[s.parentKey] : false;
      s.range.disabled = disabled;
      s.row.classList.toggle('disabled', disabled);
    }
  }

  function toggleGraphics(force) {
    const next = typeof force === 'boolean' ? force : !gfxOpen;
    if (next === gfxOpen) return gfxOpen;
    gfxOpen = next;
    gfxPanel.hidden = !gfxOpen;
    gfxWrap.classList.toggle('open', gfxOpen);
    gfxToggle.setAttribute('aria-expanded', gfxOpen ? 'true' : 'false');
    if (gfxOpen) {
      freeMouse();
      paintGraphics();
    }
    return gfxOpen;
  }

  gfxToggle.addEventListener('click', (e) => {
    e.stopPropagation();
    e.preventDefault();
    gfxToggle.blur();
    audio.sfx('click', { volume: 0.45 });
    toggleGraphics();
  });

  gfxWrap.append(gfxToggle, gfxPanel);

  function fillHint() {
    hint.textContent = '';
    for (const [key, what] of keyList()) {
      const item = el('span');
      item.append(el('kbd', null, key), ` ${what}`);
      hint.append(item);
    }
  }
  fillHint();
  hud.append(topLeft, gfxWrap, wallet, toasts, cue, hint);
  root.append(hud);

  let walletTimer = 0, walletHolds = 0, shownBalance = null;
  let letGo = false; // we gave the mouse back ourselves (as opposed to the guest pressing Esc)

  // The wallet slides in when the balance changes or while something that takes money is open.
  function walletOn(seconds) {
    clearTimeout(walletTimer);
    wallet.classList.add('on');
    walletTimer = setTimeout(() => { if (!walletHolds) wallet.classList.remove('on'); }, seconds * 1000);
  }
  /** Keeps the wallet up (a shop, a game); call the returned function when done. */
  function holdWallet() {
    let held = true;
    walletHolds++;
    wallet.classList.add('on');
    return () => {
      if (!held) return;
      held = false;
      walletHolds--;
      walletOn(1.5);
    };
  }

  function setBalance(v) {
    walletNum.textContent = String(v);
    // the wallet shows only inside a shop or a game; the pause sheet has the balance otherwise
    if (shownBalance !== null && v !== shownBalance && walletHolds) {
      walletOn(3);
      wallet.classList.remove('bump');
      void wallet.offsetWidth;
      wallet.classList.add('bump');
    }
    shownBalance = v;
  }
  bus.on('wallet:change', ({ balance }) => setBalance(balance));

  /** The park's time in the corner. */
  function setTime(text) { time.textContent = text; }

  /** Binds the top-right Graphics mixer menu to ctx.graphics. */
  function bindGraphics(graphics) {
    gfxUnsub?.();
    gfxApi = graphics || null;
    if (gfxApi?.onChange) {
      gfxUnsub = gfxApi.onChange(() => paintGraphics());
    } else {
      gfxUnsub = null;
    }
    paintGraphics();
  }

  /** The control list, once per browser session, for a few seconds at the start of play. */
  function showHint(seconds = 9) {
    try {
      if (sessionStorage.getItem(HINTED)) return;
      sessionStorage.setItem(HINTED, '1');
    } catch { /* private mode: show it anyway */ }
    fillHint();
    hint.classList.add('on');
    setTimeout(() => hint.classList.remove('on'), seconds * 1000);
  }

  function freeMouse() {
    if (!document.pointerLockElement) return;
    letGo = true;
    document.exitPointerLock();
  }
  document.addEventListener('pointerlockchange', () => {
    if (document.pointerLockElement) { letGo = false; return; }
    const byGuest = !letGo;
    letGo = false;
    // the browser swallows the Esc that ends mouse look, so this is how the pause sheet hears about it
    if (byGuest) bus.emit('ui:escape', {});
  });

  function captureMouse() {
    if (modals.length || document.pointerLockElement || isTouch()) return;
    try {
      const p = canvas.requestPointerLock();
      if (p?.catch) p.catch(() => {});
    } catch { /* needs a user gesture */ }
  }

  function panel(id, className) {
    let p = panels.get(id);
    if (!p) {
      p = el('div', 'nk-panel');
      p.dataset.panel = id;
      panels.set(id, p);
      root.append(p);
    }
    if (className) for (const c of String(className).split(/\s+/).filter(Boolean)) p.classList.add(c);
    return p;
  }

  function modal({ title, body, actions = [], onClose, className } = {}) {
    const wasLocked = !!document.pointerLockElement;
    freeMouse();
    const back = el('div', 'nk-backdrop');
    const box = el('div', `nk-modal nk-glass ${className || ''}`.trim());
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-modal', 'true');
    const x = el('button', 'nk-x', '×');
    x.setAttribute('aria-label', 'Close');
    box.append(x);
    if (title) box.append(el('h2', null, title));
    const content = el('div', 'nk-modal-body');
    if (body instanceof Node) content.append(body);
    else if (body !== undefined && body !== null) content.innerHTML = String(body);
    box.append(content);
    const bar = el('div', 'nk-actions');
    if (actions.length) box.append(bar);
    back.append(box);

    let open = true;
    const handle = {
      el: box,
      close(fromClick) {
        if (!open) return;
        open = false;
        modals.splice(modals.indexOf(handle), 1);
        back.remove();
        audio.sfx('close', { volume: 0.5 });
        listeners.forEach((fn) => fn(modals.length > 0));
        try { onClose?.(); } catch (e) { console.error('[ui] onClose failed', e); }
        if (!modals.length && wasLocked && fromClick === true) captureMouse();
      },
    };
    // An action closes the modal unless its onClick returns (or resolves to) false.
    for (const a of actions) {
      const b = el('button', a.primary ? 'nk-btn primary' : 'nk-btn', a.label);
      b.addEventListener('click', async () => {
        audio.sfx('click', { volume: 0.6 });
        let keep;
        try { keep = await a.onClick?.(handle); } catch (e) { console.error('[ui] action failed', e); }
        if (keep !== false) handle.close(true);
      });
      bar.append(b);
    }
    x.addEventListener('click', () => handle.close(true));
    back.addEventListener('mousedown', (e) => { if (e.target === back) handle.close(true); });
    modals.push(handle);
    root.append(back);
    audio.sfx('open', { volume: 0.5 });
    listeners.forEach((fn) => fn(true));
    return handle;
  }

  window.addEventListener('keydown', (e) => {
    if (e.code === 'Escape' && modals.length) {
      e.preventDefault();
      e.stopImmediatePropagation();
      modals[modals.length - 1].close();
    }
  }, true);

  /** A receipt inside an open sheet (shop, game, map). Outside a sheet nothing is shown. */
  function toast(text, seconds = 3.6) {
    if (!modals.length) return;
    const t = el('div', 'nk-toast nk-glass', recast(text));
    toasts.append(t);
    while (toasts.children.length > 3) toasts.firstChild.remove();
    setTimeout(() => { t.classList.add('out'); setTimeout(() => t.remove(), 700); }, seconds * 1000);
  }

  /** A line for the pause sheet's "Recent" list. Plain and short: "Stamp: Oath Carousel". */
  function log(text) {
    if (!text) return;
    notes.push({ text: String(text), at: performance.now() });
    while (notes.length > LOG_SIZE) notes.shift();
  }

  /** Shows or hides the use cue (core/interact.js calls it with the label of what is in reach). */
  function setPrompt(label) {
    cue.classList.toggle('on', !!label);
  }

  return {
    root,
    panel,
    modal,
    toast,
    log,
    /** The log, newest first: [{ text, at }] with `at` in performance.now() milliseconds. */
    recent: () => notes.slice().reverse(),
    /** Spoken lines from shows, rides and the announcer are not shown as text. Kept so callers need no guard. */
    subtitle() {},
    isModalOpen: () => modals.length > 0,
    // extensions
    freeMouse,
    captureMouse,
    setPrompt,
    setBalance,
    holdWallet,
    showHint,
    setTime,
    bindGraphics,
    toggleGraphics,
    isGraphicsOpen: () => gfxOpen,
    hud,
    onModalChange(fn) { listeners.add(fn); return () => listeners.delete(fn); },
  };
}
