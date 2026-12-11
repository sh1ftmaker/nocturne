// DOM UI toolkit: panels, modals, toasts, the land title and the prompt. Nothing here stays on screen while
// the guest just walks, and there is never more than one piece of text up: land titles, toasts and spoken
// announcements take turns (notice()), and all of them wait while a mascot is speaking or holding the guest.
import { isTouch, TOUCH_KEYS } from './touch.js';

const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};

export const KEYS = [
  ['Click', 'look'], ['W A S D', 'walk'], ['Shift', 'run'], ['E', 'shops, rides, games'], ['V', 'view'],
  ['Nod', 'yes (or Y)'], ['Shake head', 'no (or N)'], ['Q', 'wave'], ['F', 'offer a hand'], ['B', 'bow'], ['Click her', 'touch'],
  ['M', 'map'], ['J', 'journal'], ['P', 'photo'], ['G', 'quality'], ['Esc', 'pause'],
];
/** The control list for whatever the guest is holding. */
export const keyList = () => (isTouch() ? TOUCH_KEYS : KEYS);
const HINTED = 'nocturne.hinted';

export function createUI({ root, canvas, bus, audio }) {
  const panels = new Map();
  const modals = [];
  const listeners = new Set();

  const hud = el('div', 'nk-hud');
  const wallet = el('div', 'nk-wallet nk-glass');
  const walletNum = el('b');
  wallet.append(el('span', 'nk-coin', '✦'), walletNum, el('small', null, 'Glimmers'));
  const banner = el('div', 'nk-zone');
  const toasts = el('div', 'nk-toasts');
  const prompt = el('button', 'nk-prompt');
  const hint = el('div', 'nk-hint');
  function fillHint() {
    hint.textContent = '';
    for (const [key, what] of keyList()) {
      const item = el('span');
      item.append(el('kbd', null, key), ` ${what}`);
      hint.append(item);
    }
  }
  fillHint();
  hud.append(wallet, banner, toasts, prompt, hint);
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
    if (shownBalance !== null && v !== shownBalance) {
      walletOn(3);
      wallet.classList.remove('bump');
      void wallet.offsetWidth;
      wallet.classList.add('bump');
    }
    shownBalance = v;
  }
  bus.on('wallet:change', ({ balance }) => setBalance(balance));

  /** The key list, once per browser session, for a few seconds. */
  function showHint(seconds = 8) {
    try {
      if (sessionStorage.getItem(HINTED)) return;
      sessionStorage.setItem(HINTED, '1');
    } catch { /* private mode: show it anyway */ }
    fillHint();
    notice({ kind: 'hint', seconds, show: () => hint.classList.add('on'), hide: () => hint.classList.remove('on') });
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

  // ------------------------------------------------------------ one piece of text at a time
  const STALE = 20000; // a notice that has waited this long is no longer news
  const queue = [];
  let current = null;
  let yields = () => false; // true while her words or a hold have the screen
  let speak = null;         // (name, text, seconds) => hide(): set by modules/together.js

  function pump() {
    const t = performance.now();
    const blocked = yields() || modals.length > 0; // a sheet is its own piece of text
    if (current) {
      if (!blocked && t < current.until) return;
      current.hide();
      current = null;
    }
    if (blocked) return;
    while (queue.length) {
      const n = queue.shift();
      if (t - n.born > STALE) continue;
      current = n;
      n.until = t + n.seconds * 1000;
      n.show();
      return;
    }
  }
  setInterval(pump, 120);

  /** Queue a piece of text: { kind, seconds, show(), hide() }. A newer one of the same kind replaces a waiting one. */
  function notice(n) {
    n.born = performance.now();
    if (n.kind !== 'toast') for (let i = queue.length - 1; i >= 0; i--) if (queue[i].kind === n.kind) queue.splice(i, 1);
    queue.push(n);
    pump();
  }

  function toast(text, seconds = 3.6) {
    const t = el('div', 'nk-toast nk-glass', text);
    const hide = () => { t.classList.add('out'); setTimeout(() => t.remove(), 700); };
    if (modals.length) {
      // inside a shop or a game sheet the receipt shows at once
      toasts.append(t);
      while (toasts.children.length > 3) toasts.firstChild.remove();
      setTimeout(hide, seconds * 1000);
      return;
    }
    notice({ kind: 'toast', seconds: Math.min(seconds, queue.length ? 2.2 : seconds), show: () => toasts.append(t), hide });
  }

  /** A spoken line from a show, a ride or the park's announcer: shown like any other speech, by the speaker. */
  function sub(name, text, seconds) {
    for (let i = queue.length - 1; i >= 0; i--) if (queue[i].kind === 'speech') queue.splice(i, 1);
    if (current?.kind === 'speech') { current.hide(); current = null; }
    if (!text || !speak) return;
    let hide = null;
    notice({
      kind: 'speech',
      seconds: seconds ?? Math.max(2.5, String(text).length * 0.065),
      show() { hide = speak(name, text, this.seconds); },
      hide() { hide?.(); },
    });
  }

  function zoneBanner(name, tagline) {
    notice({
      kind: 'banner',
      seconds: 3.8,
      show() {
        banner.textContent = '';
        banner.append(el('h3', null, name));
        if (tagline) banner.append(el('p', null, tagline));
        banner.classList.add('on');
      },
      hide() { banner.classList.remove('on'); },
    });
  }

  let promptText = null;
  function setPrompt(text) {
    if (text === promptText) return;
    promptText = text;
    prompt.textContent = '';
    if (text) {
      if (!isTouch()) prompt.append(el('kbd', null, 'E'));
      prompt.append(el('span', null, text));
    }
    prompt.classList.toggle('on', !!text);
  }

  return {
    root,
    panel,
    modal,
    toast,
    subtitle: sub,
    /** fn() is true while a mascot's words or a hold have the screen: everything queued here waits. */
    yieldTo(fn) { yields = fn; },
    /** fn(name, text, seconds) shows a spoken line and returns a function that takes it down. */
    onSpeech(fn) { speak = fn; },
    isModalOpen: () => modals.length > 0,
    // extensions
    freeMouse,
    captureMouse,
    zoneBanner,
    setPrompt,
    setBalance,
    holdWallet,
    showHint,
    promptEl: prompt,
    hud,
    onModalChange(fn) { listeners.add(fn); return () => listeners.delete(fn); },
  };
}
