// Tiny event bus. on() returns an unsubscribe function; a throwing handler never stops the others.
export function createBus() {
  const map = new Map();
  return {
    on(name, fn) {
      if (!map.has(name)) map.set(name, new Set());
      map.get(name).add(fn);
      return () => map.get(name)?.delete(fn);
    },
    off(name, fn) { map.get(name)?.delete(fn); },
    emit(name, data) {
      for (const fn of [...(map.get(name) || [])]) {
        try { fn(data); } catch (e) { console.error(`[bus] handler for "${name}" failed`, e); }
      }
    },
  };
}
