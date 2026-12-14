// Persistent state (one JSON blob in localStorage) plus the wallet, inventory and passport.
import { recast } from '../people/recast.js';
// The afterglow edition lives in a folder of the same site: it keeps a save of its own and starts from the park's.
// Other versions of the park on the same site (tools/edition.py), each with progress of its own, started from a copy
const HERE = /\/(afterglow|hexwood|procedural)\//.exec(location.pathname)?.[1] || '';
const PARK = 'nocturne.save.v1', KEY = HERE ? `${PARK}.${HERE}` : PARK;
const START_BALANCE = 120;
const copy = (v) => (v === null || typeof v !== 'object' ? v : JSON.parse(JSON.stringify(v)));

export function createState() {
  let data = {};
  try { data = JSON.parse(localStorage.getItem(KEY) || (HERE && localStorage.getItem(PARK)) || 'null') || {}; } catch { data = {}; }
  let timer = 0;
  let dead = false;
  const flush = () => {
    clearTimeout(timer);
    timer = 0;
    if (dead) return;
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) { console.warn('[state] save failed', e); }
  };
  window.addEventListener('pagehide', flush);
  return {
    get(key, fallback) { return Object.prototype.hasOwnProperty.call(data, key) ? copy(data[key]) : fallback; },
    set(key, value) {
      if (value === undefined) delete data[key];
      else data[key] = copy(value);
      if (!timer) timer = setTimeout(flush, 250);
    },
    reset() { dead = true; data = {}; try { if (HERE) localStorage.setItem(KEY, '{}'); else localStorage.removeItem(KEY); } catch { /* private mode */ } },
    flush,
  };
}

export function createWallet(state, bus) {
  const read = () => state.get('wallet', START_BALANCE);
  const write = (v) => {
    state.set('wallet', v);
    bus.emit('wallet:change', { balance: v });
  };
  return {
    get balance() { return read(); },
    spend(n) {
      n = Math.max(0, Math.round(Number(n) || 0));
      if (read() < n) return false;
      write(read() - n);
      return true;
    },
    earn(n) {
      n = Math.max(0, Math.round(Number(n) || 0));
      write(read() + n);
    },
  };
}

export function createInventory(state, bus) {
  const read = () => state.get('inventory', []);
  const write = (list) => {
    state.set('inventory', list);
    bus.emit('inventory:change', { items: copy(list) });
  };
  return {
    add(item) {
      if (item?.name) item = { ...item, name: recast(item.name), desc: recast(item.desc) };
      if (!item || !item.id) return;
      const list = read();
      const have = list.find((i) => i.id === item.id);
      if (have) have.count = (have.count || 1) + 1;
      else list.push({ ...copy(item), count: 1 });
      write(list);
    },
    // extension: consume one (used for gifting food)
    remove(id) {
      const list = read();
      const i = list.findIndex((x) => x.id === id);
      if (i < 0) return false;
      if ((list[i].count || 1) > 1) list[i].count -= 1;
      else list.splice(i, 1);
      write(list);
      return true;
    },
    has(id) { return read().some((i) => i.id === id); },
    list() { return read(); },
  };
}

export function createPassport(state, bus) {
  const read = () => state.get('passport', []);
  return {
    stamp(id) {
      const list = read();
      if (!id || list.includes(id)) return false;
      list.push(id);
      state.set('passport', list);
      bus.emit('stamp', { id });
      return true;
    },
    has(id) { return read().includes(id); },
    list() { return read(); },
  };
}
