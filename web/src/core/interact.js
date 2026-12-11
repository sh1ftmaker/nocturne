// The one action: E, a left click while the mouse is captured, or a tap on a touch screen (core/touch.js).
// What it does depends on what is there:
//   on a ride          the ride's own action (grab the ring, skip the room, ...)
//   a mascot           looked at, holding you, talking to you, or within reach: a gesture chosen by distance
//                      (gestureFor below)
//   a shop, ride, game, show seat, stamp lectern or photo spot within reach: use it
//   nothing            reach out (the guest's arm goes out; she reacts if she is close)
// While something usable is in reach a small ring shows at the middle of the view (ui.setPrompt).

const REACH = 1.6;  // m: closer than this the action is a touch
const HAND = 3.0;   // m: closer than this it is an offered hand
const NOTICE = 9;   // m: a mascot further away than this is not who the action is for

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

  /** The mascot the action is for, if any: { m, d, looked }. */
  function mascotTarget() {
    const mascots = game.mascots;
    const g = game.together?.gestures;
    if (!mascots || !g) return null;
    const p = player.position;
    const at = (id, looked) => {
      const m = id && mascots.get(id);
      if (!m || !m.root?.visible) return null;
      const d = flat(m.pos, p);
      return d < NOTICE ? { m, d, looked } : null;
    };
    const gaze = g.gaze;
    const seen = gaze.id && gaze.seconds > 0.15 ? at(gaze.id, true) : null;
    if (seen) return seen;
    const held = game.holds?.active;
    if (held) return at(held.id, false);
    const talking = at(game.talk?.active, false);
    if (talking) return talking;
    // otherwise the nearest one within 3 m, or one the guest is facing (within about 25 degrees)
    let best = null;
    const f = player.forward();
    for (const m of mascots.list?.() || []) {
      if (!m.root?.visible || Math.abs(m.pos.y - p.y) > 3) continue;
      const d = flat(m.pos, p);
      const facing = d > 0.1 ? ((m.pos.x - p.x) * f.x + (m.pos.z - p.z) * f.z) / d : 1;
      if ((d < HAND || (d < NOTICE && facing > 0.9)) && (!best || d < best.d)) best = { m, d, looked: d >= HAND };
    }
    return best;
  }

  /**
   * One gesture. In a hold it is a wave (a yes to her question, and it wakes her on the smush bench, where
   * a touch would not). Otherwise by distance:
   *   within 1.6 m           touch (reach out to her)
   *   within 3 m             offer a hand
   *   further, she has asked something and waits    bow (a polite yes)
   *   further, otherwise     wave
   */
  function gestureFor({ d }) {
    if (game.holds?.active) return 'wave';
    if (d < REACH) return 'touch';
    if (d < HAND) return 'offer';
    return game.together?.gestures.waiting ? 'bow' : 'wave';
  }

  /** The action. how: 'key', 'click' or 'tap'. Returns what it did, for tests. */
  function act(how = 'key') {
    if (!isActive() || ui.isModalOpen() || game.photo?.active) return null;
    if (game.rides?.active) { game.rides.action(); return 'ride'; }
    const g = game.together?.gestures;
    const her = mascotTarget();
    refresh();
    // a mascot looked at wins over a stall behind her; a stall in reach wins over one only standing near or further off
    let stall = Infinity;
    if (current) { try { stall = flat(resolve(current.pos), player.position); } catch { /* keep Infinity */ } }
    if (her && (!current || game.holds?.active || (her.looked && her.d <= stall + 1))) {
      const verb = gestureFor(her);
      g?.verb(verb, how);
      return verb;
    }
    if (use()) return 'use';
    if (g?.verb('touch', how)) return 'touch';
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
