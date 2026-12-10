// "E · label" for the nearest usable thing.
export function createInteract({ ui, player, audio, isActive }) {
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
      try { label = String(resolve(current.label) ?? 'Interact'); } catch { label = 'Interact'; }
    }
    ui.setPrompt(label);
  }

  function use() {
    refresh();
    if (!current) return;
    audio.sfx('click', { volume: 0.6 });
    try { current.onUse?.(); } catch (e) { console.error('[interact] onUse failed', e); }
    timer = 0;
  }

  window.addEventListener('keydown', (e) => {
    if (e.code !== 'KeyE' || e.repeat || e.metaKey || e.ctrlKey) return;
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
    use();
  });
  ui.promptEl.addEventListener('click', (e) => { e.stopPropagation(); use(); });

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
    get current() { return current; },
  };
}
