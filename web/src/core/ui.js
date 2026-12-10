// DOM UI toolkit: panels, modals, toasts, subtitles, prompt and the small core HUD.
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};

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
  const subtitle = el('div', 'nk-subtitle nk-glass');
  const prompt = el('button', 'nk-prompt nk-glass');
  const cross = el('div', 'nk-cross');
  const hint = el('div', 'nk-hint', 'Tonight: click to look · WASD walk · Shift run · E interact · V view · M map · J journal · P photo');
  const tools = el('div', 'nk-tools');
  hud.append(wallet, banner, toasts, subtitle, prompt, cross, hint, tools);
  root.append(hud);

  let subTimer = 0, bannerTimer = 0, shownBalance = null;

  function setBalance(v) {
    walletNum.textContent = String(v);
    if (shownBalance !== null && v !== shownBalance) {
      wallet.classList.remove('bump');
      void wallet.offsetWidth;
      wallet.classList.add('bump');
    }
    shownBalance = v;
  }
  bus.on('wallet:change', ({ balance }) => setBalance(balance));

  function freeMouse() { if (document.pointerLockElement) document.exitPointerLock(); }

  function captureMouse() {
    if (modals.length || document.pointerLockElement) return;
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

  function toast(text) {
    const t = el('div', 'nk-toast nk-glass', text);
    toasts.append(t);
    while (toasts.children.length > 4) toasts.firstChild.remove();
    setTimeout(() => t.classList.add('out'), 3600);
    setTimeout(() => t.remove(), 4300);
  }

  function sub(name, text, seconds) {
    clearTimeout(subTimer);
    subtitle.textContent = '';
    if (!text) { subtitle.classList.remove('on'); return; }
    if (name) subtitle.append(el('b', null, name));
    subtitle.append(el('span', null, text));
    subtitle.classList.add('on');
    const s = seconds ?? Math.max(2.5, String(text).length * 0.065);
    subTimer = setTimeout(() => subtitle.classList.remove('on'), s * 1000);
  }

  function zoneBanner(name, tagline) {
    clearTimeout(bannerTimer);
    banner.textContent = '';
    banner.append(el('h3', null, name));
    if (tagline) banner.append(el('p', null, tagline));
    banner.classList.add('on');
    bannerTimer = setTimeout(() => banner.classList.remove('on'), 3800);
  }

  let promptText = null;
  function setPrompt(text) {
    if (text === promptText) return;
    promptText = text;
    prompt.textContent = '';
    if (text) {
      prompt.append(el('kbd', null, 'E'), el('i', null, '·'), el('span', null, text));
    }
    prompt.classList.toggle('on', !!text);
  }

  return {
    root,
    panel,
    modal,
    toast,
    subtitle: sub,
    isModalOpen: () => modals.length > 0,
    // extensions
    freeMouse,
    captureMouse,
    zoneBanner,
    setPrompt,
    setBalance,
    promptEl: prompt,
    tools,
    hud,
    onModalChange(fn) { listeners.add(fn); return () => listeners.delete(fn); },
  };
}
