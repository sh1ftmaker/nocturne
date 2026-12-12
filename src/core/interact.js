// The one action: E, a left click while the mouse is captured, or a tap on a touch screen (core/touch.js).
// What it does depends on what is there:
//   on a ride          the ride's own action (grab the ring, skip the room, ...)
//   a mascot           looked at, holding you, talking to you, or within reach: a yes, or a hello ('tap', talk/gestures.js)
//   a shop, ride, game, show seat, stamp lectern or photo spot within reach: use it
//   nothing            reach out (the guest's arm goes out; she reacts if she is close)
// While something usable is in reach a small ring shows at the middle of the view (ui.setPrompt).

export function createInteract({ ui, player, audio, isActive, game, canvas }) {
  const items = new Set();
  let current = null;
  let timer = 0;

  const resolve = (v) => (typeof v === 'function' ? v() : v);

  function pick() {
    if (!isActive() || ui.isModalOpen() || player.isLocked() || player.autopilot) return null;
    let best = null, bestScore = Infinity;
    const p = player.position;
    for (const it of items) {
      try {
        if (it.enabled && !it.enabled()) continue;
        const q = resolve(it.pos);
        if (!q) continue;
        const dx = q.x - p.x, dz = q.z - p.z;
        const d = Math.hypot(dx, dz);
        const r = it.radius || 2;
        if (d > r || Math.abs((q.y || 0) - p.y) > 4) continue;
        // prefer what the player is facing when several overlap
        const f = player.forward();
        const facing = d > 0.2 ? (dx * f.x + dz * f.z) / d : 1;
        const score = d - facing * 0.7;
        if (score < bestScore) { best = it; bestScore = score; }
      } catch (e) {
        console.warn('[interact] bad interaction removed', e);
        items.delete(it);
      }
    }
    return best;
  }

  function refresh() {
    current = pick();
    let label = null;
    if (current) {
      try { label = String(resolve(current.label) ?? 'Use'); } catch { label = 'Use'; }
    }
    ui.setPrompt(label);
  }

  function use() {
    refresh();
    if (!current) return false;
    audio.sfx('click', { volume: 0.6 });
    try { current.onUse?.(); } catch (e) { console.error('[interact] onUse failed', e); }
    timer = 0;
    return true;
  }

  const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

  /** The action. how: 'key', 'click' or 'tap'. Returns what it did, for tests. */
  function act(how = 'key') {
    if (!isActive() || ui.isModalOpen() || game.photo?.active) return null;
    if (game.rides?.active) { game.rides.action(); return 'ride'; }
    const g = game.together?.gestures;
    const her = g?.target();
    refresh();
    // a mascot looked at wins over a stall behind her; a stall in reach wins over one only standing near or further off
    let stall = Infinity;
    if (current) { try { stall = flat(resolve(current.pos), player.position); } catch { /* keep Infinity */ } }
    if (her && (!current || game.holds?.active || (her.looked && her.d <= stall + 1))) {
      g.verb('tap', how);
      return 'tap';
    }
    if (use()) return 'use';
    if (g?.verb('tap', how)) return 'tap';
    return null;
  }

  window.addEventListener('keydown', (e) => {
    if (e.code !== 'KeyE' || e.repeat || e.metaKey || e.ctrlKey) return;
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
    act('key');
  });
  // a left click with the mouse captured; the first click only captures it (core/player.js)
  canvas?.addEventListener('mousedown', (e) => {
    if (e.button !== 0 || document.pointerLockElement !== canvas) return;
    act('click');
  });

  return {
    add(def) {
      items.add(def);
      return { remove: () => { items.delete(def); if (current === def) current = null; } };
    },
    update(dt) {
      timer -= dt;
      if (timer <= 0) { timer = 0.1; refresh(); }
    },
    use,
    act,
    get current() { return current; },
  };
}
