// Shared helpers for the games, shops, journal and photo modules.
import { FALLBACK, SPOTS, MASCOTS } from './data.js';

import { newcomerOf as postOf } from '../people/vrmCast.js';
import { recast } from '../people/recast.js';

export { MASCOTS, SPOTS };

let parkPromise = null;

function merge(base, over) {
  if (!over || typeof over !== 'object') return base;
  const out = { ...base };
  for (const [k, v] of Object.entries(over)) {
    if (v && typeof v === 'object' && !Array.isArray(v)) out[k] = merge(base[k] || {}, v);
    else if (v !== undefined && v !== null && !(Array.isArray(v) && !v.length)) out[k] = v;
  }
  return out;
}

export function loadPark() {
  if (!parkPromise) {
    // no-cache: revalidate, so an edit to the data is never hidden behind a stale copy
    parkPromise = fetch(new URL('../../data/park.json', import.meta.url), { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null)
      .then((d) => {
        if (!d) console.warn('[play] park.json missing, using fallback data');
        return recast(merge(FALLBACK, d));
      });
  }
  return parkPromise;
}

export function loadDialogue() {
  return fetch(new URL('../../../data/dialogue.json', import.meta.url))
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);
}

// the writer's names win over the built-in ones
if (typeof window !== 'undefined') {
  loadDialogue().then((d) => {
    for (const [id, m] of Object.entries(MASCOTS)) if (d?.[id]?.name && !postOf(id)) m.name = d[id].name;
  });
}

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => (
  { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// h('div', {class:'x', onclick}, child, child)
export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (k === 'html') el.innerHTML = v;
    else if (k === 'style') el.style.cssText = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of children.flat()) {
    if (c === undefined || c === null || c === false) continue;
    el.append(c.nodeType ? c : document.createTextNode(recast(String(c))));
  }
  return el;
}

export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const rand = (a, b) => a + Math.random() * (b - a);
export const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

export const sfx = (ctx, name, opts) => { try { ctx.audio?.sfx(name, opts); } catch { /* audio optional */ } };
export const toast = (ctx, text) => { try { ctx.ui.toast(text); } catch { console.log(text); } };

// A manifest mark's position as a Vector3, with a layout fallback.
export function spot(ctx, kind, id) {
  const m = ctx.world?.mark?.(kind, id);
  if (m) return { pos: m.pos.clone(), yaw: m.yaw || 0, props: m.props || {}, real: true };
  const f = SPOTS[kind]?.[id];
  if (!f) return null;
  return { pos: new ctx.THREE.Vector3(f[0], 0, -f[1]), yaw: 0, props: {}, real: false };
}

// ---- modal wrapper: idempotent close, Esc, and a watchdog in case the core removes it ----
const stack = [];
export const myModalOpen = () => stack.length > 0;

export function openModal(ctx, { title = '', body, className = '', actions = [], onClose } = {}) {
  let done = false;
  let m = null;
  const wrap = h('div', { class: 'nk-body' }, body);
  const handle = { body: wrap, closed: false, close };
  function cleanup() {
    if (done) return;
    done = true;
    handle.closed = true;
    clearInterval(watch);
    window.removeEventListener('keydown', onKey, true);
    const i = stack.indexOf(handle);
    if (i >= 0) stack.splice(i, 1);
    try { onClose?.(); } catch (e) { console.error(e); }
  }
  function close() {
    cleanup();
    try { m?.close(); } catch (e) { console.warn(e); }
  }
  function onKey(e) {
    if (e.code === 'Escape' && stack[stack.length - 1] === handle) {
      e.preventDefault();
      e.stopImmediatePropagation();
      close();
    }
  }
  m = ctx.ui.modal({ title, body: wrap, actions, className: `nk-modal ${className}`, onClose: cleanup });
  stack.push(handle);
  window.addEventListener('keydown', onKey, true);
  const watch = setInterval(() => { if (!wrap.isConnected) cleanup(); }, 300);
  return handle;
}

export const typing = (e) => {
  const t = e.target;
  return t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable);
};

// ---- inventory ----
export function give(ctx, item) {
  try {
    const rec = { id: item.id, name: item.name, icon: item.icon || '✦', desc: item.desc || '', kind: item.kind || 'souvenir' };
    if (item.art) rec.art = item.art; // illustration hints for the backpack
    if (item.color) rec.color = item.color;
    ctx.inventory.add(rec);
  } catch (e) { console.warn('[play] inventory', e); }
}
export const owns = (ctx, id) => { try { return !!ctx.inventory.has(id); } catch { return false; } };

export function bump(ctx, key, id, n = 1) {
  const o = { ...ctx.state.get(key, {}) };
  o[id] = (o[id] || 0) + n;
  ctx.state.set(key, o);
}

let styled = false;
export function injectStyle() {
  if (styled || typeof document === 'undefined') return;
  styled = true;
  const link = document.createElement('link');
  link.rel = 'stylesheet';
  link.href = new URL('./play.css', import.meta.url).href;
  document.head.append(link);
}
