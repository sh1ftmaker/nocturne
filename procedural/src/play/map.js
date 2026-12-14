// The illuminated park map: drawn from the contract layout and manifest, with fast travel.
import { h, spot, MASCOTS, SPOTS, toast, sfx } from './common.js';
import { heartPath, starPath } from './art.js';
import { isTouch } from '../core/touch.js';
import { VRM_CAST, bodiesOf } from '../people/vrmCast.js';

// The map is drawn from data/layout.json (land footprints, portals) and the manifest (lanes, tracks, water,
// marks), so it follows whatever the land scripts build.
// Extents follow layout.bounds (set by fit() when the map is built), so the same code draws any park.
let S = 3; // pixels per metre
let X0 = -112;
let Z0 = -146;
let MW = 224 * S;
let MH = 262 * S;
const px = (x) => (x - X0) * S;
const pz = (z) => (z - Z0) * S; // three z grows southwards, so it maps straight to screen y
function fit(lay) {
  if (!lay) return;
  const [x0, x1, z0, z1] = lay.bounds;
  S = Math.max(1.6, Math.min(3, 680 / (x1 - x0 + 24)));
  X0 = x0 - 12;
  Z0 = z0 - 42; // room for the castle beyond the north wall
  MW = (x1 - x0 + 24) * S;
  MH = (z1 - Z0 + 12) * S;
}

const TINT = { "promise": '#3a2a5c', "revue": '#6a2a48', "market": '#5a2430', "cyber": '#2a2a6a', "circuit": '#6a1f5a', "hexwood": '#4a2a6a', "frost": '#3a5478', "garden": '#1f4a4a', "lagoon": '#14505e', "court": '#7a6a4a', "arrival": '#4a3048', hub: '#3a2a5c', court: '#7a6a4a', hexwood: '#4a2a6a', circuit: '#6a1f5a', lagoon: '#14505e', revue: '#6a2a48' };
/** Where a land's name is written: low in its largest rectangle. */
function labelAt(lay, id) {
  const r = [...lay.zones[id].rects].sort((p, q) => (q[1] - q[0]) * (q[3] - q[2]) - (p[1] - p[0]) * (p[3] - p[2]))[0];
  return [(r[0] + r[1]) / 2, r[3] - 5];
}

/** Where fast travel puts you for a land: a few steps inside its gate from The Promise (the hub: its arrival court). */
function districts(ctx) {
  const lay = ctx.world.layout;
  const out = {};
  if (!lay) return out;
  out.hub = [lay.spawn.pos[0], lay.spawn.pos[1], lay.spawn.pos[2] - 4];
  for (const [id, at] of Object.entries(lay.arrive || {})) out[id] = at; // a layout without portals lists arrivals
  for (const p of lay.portals) {
    if (!p.zones.includes('hub')) continue;
    const zone = p.zones.find((z) => z !== 'hub');
    const [x, y, z] = p.pos;
    // step away from the hub: north for the Court, sideways for the others
    const dx = Math.abs(x) > 1 ? Math.sign(x) * 4 : 0;
    out[zone] = [x + dx, y, z - (dx ? 0 : 4), dx < 0 ? Math.PI / 2 : dx > 0 ? -Math.PI / 2 : Math.PI];
  }
  return out;
}

const KINDS = {
  zone: { label: 'Districts', color: '#fff0c8' },
  mascot: { label: 'Company', color: '#ff4fb4' },
  ride: { label: 'Rides', color: '#69f0ff' },
  game: { label: 'Games', color: '#ffcf5a' },
  stall: { label: 'Food', color: '#ff9a5c' },
  shop: { label: 'Shops', color: '#c9a2ff' },
  stamp: { label: 'Stamps', color: '#7ee0a0' },
};

/**
 * Every mascot there is, one heart each, where she is at this moment (live: the map follows her). Those who are not
 * loaded yet (a crew comes when the guest is near, modules/mascots.js) are at the place they walk round; those the
 * phone has no room for tonight are there too, faded (away).
 */
function company(ctx) {
  const T = ctx.THREE;
  const list = [];
  const pin = (id, name, label, color, live, at, away = false) => list.push({ kind: 'mascot', id, name, label, color, live, away, x: (live?.pos || at).x, z: (live?.pos || at).z, pos: at });
  for (const [id, her] of Object.entries(MASCOTS)) {
    const live = ctx.mascots?.get?.(id), mark = spot(ctx, 'MASCOT', id);
    if (live || mark) pin(id, her.name, her.short, her.color, live, mark?.pos);
  }
  const crews = ctx.mascots?.crews || [];
  for (const def of VRM_CAST) {
    const coming = crews.some((c) => c.def.id === def.id && c.state !== 'here');
    const y = ctx.world.ground?.(def.beat.x, def.beat.z, 2) ?? 0;
    bodiesOf(def).forEach((body, i, all) => {
      const a = (i / all.length) * Math.PI * 2, r = all.length > 1 ? 7 : 0;
      const at = new T.Vector3(def.beat.x + Math.cos(a) * r, y, def.beat.z + Math.sin(a) * r);
      const live = ctx.mascots?.get?.(body.id);
      pin(body.id, def.name, i ? null : def.short, def.color, live, at, !live && !coming);
    });
  }
  return list;
}

/** Where the guest arrives who goes to see her: a few steps from her (a wanderer: on her own lanes), facing her. */
function beside(ctx, p) {
  const { live } = p;
  if (!live) return p;
  let at = null, best = 6;
  for (const n of live.roam?.nodes || []) {
    if (!n.main || Math.abs(n.p.y - live.pos.y) > 1.5) continue;
    const d = Math.abs(Math.hypot(n.p.x - live.pos.x, n.p.z - live.pos.z) - 3.6);
    if (d < best) { best = d; at = n.p.clone(); }
  }
  at ||= new ctx.THREE.Vector3(live.pos.x + Math.sin(live.yaw) * 3.4, live.pos.y, live.pos.z + Math.cos(live.yaw) * 3.4);
  return { pos: at, yaw: Math.atan2(live.pos.x - at.x, live.pos.z - at.z) };
}

function pins(ctx, park) {
  const T = ctx.THREE;
  const list = [];
  const add = (kind, id, name, at, yaw) => { if (at) list.push({ kind, id, name, x: at.x, z: at.z, pos: at, yaw }); };
  for (const [id, [x, y, z, yaw]] of Object.entries(districts(ctx))) {
    add('zone', id, park.zones[id]?.name || id, new T.Vector3(x, y, z), yaw ?? Math.PI);
  }
  list.push(...company(ctx));
  const groups = [['ride', 'RIDE', park.rides], ['game', 'GAME', park.games], ['stall', 'STALL', park.stalls], ['shop', 'SHOP', park.shops]];
  for (const [kind, mk, table] of groups) {
    for (const [id, data] of Object.entries(table)) {
      const s = spot(ctx, mk, id);
      // counters and booths face the customer, so the guest faces the other way
      if (s) add(kind, id, data.name, s.pos, s.real ? s.yaw + Math.PI : Math.atan2(-s.pos.x, -s.pos.z));
    }
  }
  for (const id of Object.keys(SPOTS.STAMP)) {
    const s = spot(ctx, 'STAMP', id);
    if (s) add('stamp', id, `${park.zones[id]?.name || id} · passport stamp`, s.pos);
  }
  return list;
}

function drawBase(g, ctx, park) {
  const lay = ctx.world.layout;
  const marks = (kind) => ctx.world.marks?.(kind) || [];
  g.fillStyle = '#120a2a';
  g.fillRect(0, 0, MW, MH);
  for (let i = 0; i < 140; i++) {
    g.fillStyle = 'rgba(255,240,200,.35)';
    g.fillRect((i * 211) % MW, (i * 53) % Math.max(40, pz(lay ? lay.bounds[2] : -104)), 1.5, 1.5);
  }
  if (!lay) return;
  // the crag and the castle beyond the north wall, where the hub's STAGE "fireworks" mark says the castle is
  const north = lay.bounds[2];
  const castle = marks('STAGE').find((m) => m.id === 'fireworks');
  const cx = castle ? castle.pos.x : (lay.bounds[0] + lay.bounds[1]) / 2;
  if (!castle) console.warn('[map] no STAGE "fireworks" mark: the castle is drawn mid-wall');
  g.fillStyle = '#2c2452';
  g.beginPath(); g.ellipse(px(cx), pz(north), 50 * S, 21 * S, 0, Math.PI, 0); g.fill();
  g.save();
  g.shadowColor = '#ffd9a0'; g.shadowBlur = 24; g.fillStyle = '#d8c7d6';
  for (const [x, w, hh] of [[-24, 9, 30], [-12, 10, 42], [0, 16, 54], [12, 10, 42], [24, 9, 30]]) {
    const bx = px(cx + x);
    const by = pz(north - 8);
    g.fillRect(bx - w, by - hh, w * 2, hh);
    g.fillStyle = '#6a58b0';
    g.beginPath(); g.moveTo(bx - w - 3, by - hh); g.lineTo(bx, by - hh - 22); g.lineTo(bx + w + 3, by - hh); g.fill();
    g.fillStyle = '#d8c7d6';
  }
  g.restore();
  const [bx0, bx1, bz0, bz1] = lay.bounds;
  // the lands
  for (const id of lay.order) {
    g.fillStyle = TINT[id] || '#23183e';
    for (const [x0, x1, z0, z1] of lay.zones[id].rects) g.fillRect(px(x0), pz(z0), (x1 - x0) * S + 0.5, (z1 - z0) * S + 0.5);
  }
  // water sheets
  g.fillStyle = '#18b4c8';
  for (const m of marks('WATER')) {
    g.beginPath();
    m.props.poly.forEach(([x, z], i) => g[i ? 'lineTo' : 'moveTo'](px(x), pz(z)));
    g.closePath(); g.fill();
  }
  // walkways: every guest lane
  const track = (id, color, width, n = 220) => {
    const p = ctx.world.path?.(id);
    if (!p) return false;
    g.strokeStyle = color; g.lineWidth = width; g.lineJoin = 'round'; g.lineCap = 'round';
    g.beginPath();
    p.curve.getSpacedPoints(n).forEach((v, i) => g[i ? 'lineTo' : 'moveTo'](px(v.x), pz(v.z)));
    if (p.closed) g.closePath();
    g.stroke();
    return true;
  };
  for (const m of marks('PATH')) if (String(m.id).startsWith('lane_')) track(m.id, 'rgba(201,184,176,.8)', 4 * S, 120);
  track('parade', 'rgba(230,180,85,.55)', 1.5 * S);
  // the fountain of The Promise: the hub's largest fountain EMITTER, its basin reaching to the wishing spot
  const jet = marks('EMITTER').filter((m) => m.id === 'fountain' && m.zone === 'hub')
    .sort((a, b) => (b.props.radius || 0) - (a.props.radius || 0))[0];
  if (jet) {
    const fx = jet.pos.x, fz = jet.pos.z;
    const wish = marks('GAME').find((m) => m.id === 'wish');
    const rim = wish ? Math.hypot(wish.pos.x - fx, wish.pos.z - fz) : (jet.props.radius || 3.5) * 3;
    g.fillStyle = '#c9b8b0'; g.beginPath(); g.arc(px(fx), pz(fz), rim * 1.65 * S, 0, 7); g.fill();
    g.fillStyle = '#18b4c8'; g.beginPath(); g.arc(px(fx), pz(fz), rim * 0.63 * S, 0, 7); g.fill();
    g.strokeStyle = '#e6b455'; g.lineWidth = 3; g.stroke();
    g.fillStyle = '#ffcf5a'; starPath(g, px(fx), pz(fz), 9, 0.4, 6); g.fill();
  }
  // rides
  track('coaster', '#ff4fb4', 4);
  track('boat', 'rgba(255,255,255,.5)', 1.5);
  const ride = (id) => marks('RIDE').find((m) => m.id === id);
  const dyn = (id) => marks('DYN').find((m) => m.id === id);
  const wheel = dyn('ferris_wheel') || ride('ferris');
  if (wheel) {
    const x = px(wheel.pos.x), y = pz(wheel.pos.z);
    g.strokeStyle = '#e5ccff'; g.lineWidth = 3;
    g.beginPath(); g.arc(x, y, 12 * S, 0, 7);
    for (let i = 0; i < 12; i++) { g.moveTo(x, y); g.lineTo(x + Math.cos(i * 0.524) * 12 * S, y + Math.sin(i * 0.524) * 12 * S); }
    g.stroke();
  }
  const carousel = dyn('carousel') || ride('carousel');
  if (carousel) {
    const x = px(carousel.pos.x), y = pz(carousel.pos.z);
    g.fillStyle = '#e6b455'; g.beginPath(); g.arc(x, y, 8 * S, 0, 7); g.fill();
    g.strokeStyle = '#fff'; g.lineWidth = 1.5; g.beginPath();
    for (let i = 0; i < 8; i++) { g.moveTo(x, y); g.lineTo(x + Math.cos(i * 0.785) * 8 * S, y + Math.sin(i * 0.785) * 8 * S); }
    g.stroke();
  }
  const ship = dyn('swing_ship');
  if (ship) { g.fillStyle = '#6b4430'; g.beginPath(); g.ellipse(px(ship.pos.x), pz(ship.pos.z), 26, 11, ship.props.axis === 'x' ? Math.PI / 2 : 0, 0, 7); g.fill(); }
  for (const m of marks('STAGE')) {
    if (m.id === 'parade' || m.id === 'fireworks') continue;
    g.fillStyle = '#ff2e9e'; g.strokeStyle = '#e6b455'; g.lineWidth = 1.5;
    g.fillRect(px(m.pos.x) - 5 * S, pz(m.pos.z) - 3 * S, 10 * S, 6 * S); g.strokeRect(px(m.pos.x) - 5 * S, pz(m.pos.z) - 3 * S, 10 * S, 6 * S);
  }
  // land borders, with the gates left open
  g.strokeStyle = 'rgba(230,180,85,.55)'; g.lineWidth = 2;
  for (const id of lay.order) for (const [x0, x1, z0, z1] of lay.zones[id].rects) g.strokeRect(px(x0), pz(z0), (x1 - x0) * S, (z1 - z0) * S);
  for (const p of lay.portals) {
    const [x, , z] = p.pos;
    const a = lay.zones[p.zones[0]].rects.some(([x0, x1]) => x === x0 || x === x1) ? [0, p.width / 2] : [p.width / 2, 0];
    g.strokeStyle = '#c9b8b0'; g.lineWidth = 5;
    g.beginPath(); g.moveTo(px(x - a[0]), pz(z - a[1])); g.lineTo(px(x + a[0]), pz(z + a[1])); g.stroke();
  }
  // the park wall and the gate
  g.strokeStyle = '#e6b455'; g.lineWidth = 4;
  g.strokeRect(px(bx0), pz(bz0), (bx1 - bx0) * S, (bz1 - bz0) * S);
  const gateX = lay.spawn?.pos?.[0] ?? 0; // the gate is where one arrives
  g.fillStyle = '#e6b455'; g.fillRect(px(gateX - 6), pz(bz1) - 5, 12 * S, 10);
  // lettering
  g.textAlign = 'center';
  g.shadowColor = '#000'; g.shadowBlur = 6;
  g.fillStyle = '#fff0c8';
  g.font = 'italic 20px Didot, Georgia, serif';
  for (const id of lay.order) { const [x, z] = labelAt(lay, id); g.fillText(park.zones[id]?.name || id, px(x), pz(z)); }
  g.font = '12px Cochin, Georgia, serif';
  g.fillText('CASTLE ENCORE', px(cx), pz(bz0 - 3));
  g.fillText('THE GATE', px(gateX), pz(bz1) + 22);
  g.shadowBlur = 0;
}

function drawPin(g, p, hover, got) {
  const x = px(p.x);
  const y = pz(p.z);
  const color = p.kind === 'mascot' ? (p.color || '#f3d98a') : KINDS[p.kind].color;
  const r = hover ? 11 : p.kind === 'mascot' ? 9 : 6.5;
  g.save();
  if (p.away) g.globalAlpha = 0.45;
  g.fillStyle = color;
  g.strokeStyle = '#1a0828';
  g.lineWidth = 2.5;
  if (hover) { g.shadowColor = color; g.shadowBlur = 16; }
  if (p.kind === 'mascot') heartPath(g, x, y, r * 1.15);
  else if (p.kind === 'game') starPath(g, x, y, r * 1.45);
  else if (p.kind === 'ride') { g.beginPath(); g.moveTo(x, y - r * 1.2); g.lineTo(x + r * 1.2, y); g.lineTo(x, y + r * 1.2); g.lineTo(x - r * 1.2, y); g.closePath(); }
  else if (p.kind === 'shop') { g.beginPath(); g.rect(x - r * 0.85, y - r * 0.85, r * 1.7, r * 1.7); }
  else { g.beginPath(); g.arc(x, y, p.kind === 'zone' ? r * 1.1 : r * 0.85, 0, 7); }
  g.stroke();
  g.fill();
  if (p.label) {
    g.shadowBlur = 0;
    g.font = '600 13px Cochin, Georgia, serif';
    g.textAlign = 'center';
    g.lineWidth = 3.5;
    g.lineJoin = 'round';
    g.strokeText(p.label, x, y + 22);
    g.fillStyle = '#fff0c8';
    g.fillText(p.label, x, y + 22);
  }
  if (p.kind === 'stamp' && got) { g.strokeStyle = '#0b3a1c'; g.beginPath(); g.moveTo(x - 3, y); g.lineTo(x - 1, y + 3); g.lineTo(x + 4, y - 3); g.stroke(); }
  g.restore();
}

// Returns { node, dispose }. `onTravel` is called after a successful jump.
export function createMap(ctx, park, onTravel) {
  fit(ctx.world.layout);
  const hidden = new Set(ctx.state.get('map.hidden', []));
  const all = pins(ctx, park);
  const base = document.createElement('canvas');
  base.width = MW;
  base.height = MH;
  drawBase(base.getContext('2d'), ctx, park);
  const canvas = h('canvas', { width: MW, height: MH });
  const g = canvas.getContext('2d');
  const tip = h('div', { class: 'nk-maptip' });
  let hover = null;
  let raf = 0;

  const visible = () => all.filter((p) => !hidden.has(p.kind));

  function nearest(e) {
    const r = canvas.getBoundingClientRect();
    // object-fit: contain may letterbox the canvas
    const k = Math.min(r.width / MW, r.height / MH);
    const mx = (e.clientX - r.left - (r.width - MW * k) / 2) / k;
    const my = (e.clientY - r.top - (r.height - MH * k) / 2) / k;
    let best = null;
    let bd = isTouch() ? Math.max(18, 22 / k) : 18; // a fingertip, at least 22 px
    for (const p of visible()) {
      const d = Math.hypot(px(p.x) - mx, pz(p.z) - my);
      if (d < bd) { bd = d; best = p; }
    }
    return best;
  }

  function showTip(e) {
    if (!hover) { tip.style.display = 'none'; return; }
    const r = canvas.parentElement.getBoundingClientRect();
    tip.textContent = hover.away ? `${hover.name} · not in the park tonight` : `${hover.name} · ${isTouch() ? 'tap again' : 'click'} to go there`;
    tip.style.display = 'block';
    tip.style.left = `${Math.max(0, Math.min(r.width - 220, e.clientX - r.left + 14))}px`;
    tip.style.top = `${e.clientY - r.top + 10}px`;
  }
  canvas.addEventListener('mousemove', (e) => {
    if (isTouch()) return; // a tap's own mouse events; the click below shows the name
    hover = nearest(e);
    showTip(e);
  });
  canvas.addEventListener('mouseleave', () => { hover = null; tip.style.display = 'none'; });
  canvas.addEventListener('click', (e) => {
    const p = nearest(e);
    // no hover on a touch screen: the first tap names the place, a second tap on it goes there
    if (isTouch() && p !== hover) { hover = p; showTip(e); return; }
    if (!p || p.away) return;
    const to = p.kind === 'mascot' ? beside(ctx, p) : p;
    if (travel(ctx, to.pos, to.yaw)) {
      onTravel?.();
    }
  });

  function frame(now) {
    raf = requestAnimationFrame(frame);
    g.drawImage(base, 0, 0);
    for (const p of all) if (p.live) { p.x = p.live.pos.x; p.z = p.live.pos.z; }
    // the mascots over everything else
    for (const p of visible()) if (p !== hover && p.kind !== 'mascot') drawPin(g, p, false, ctx.passport.has(p.id));
    for (const p of visible()) if (p !== hover && p.kind === 'mascot') drawPin(g, p, false);
    if (hover) drawPin(g, hover, true, ctx.passport.has(hover.id));
    const pos = ctx.player.position;
    const f = ctx.player.forward();
    const x = px(pos.x);
    const y = pz(pos.z);
    const pulse = (now / 900) % 1;
    g.strokeStyle = `rgba(255,255,255,${1 - pulse})`;
    g.lineWidth = 2;
    g.beginPath(); g.arc(x, y, 8 + pulse * 18, 0, 7); g.stroke();
    g.save();
    g.translate(x, y);
    g.rotate(Math.atan2(f.x, -f.z));
    g.fillStyle = '#fff';
    g.strokeStyle = '#ff2e9e';
    g.lineWidth = 3;
    g.beginPath(); g.moveTo(0, -15); g.lineTo(10, 11); g.lineTo(0, 5); g.lineTo(-10, 11); g.closePath();
    g.stroke(); g.fill();
    g.restore();
  }
  raf = requestAnimationFrame(frame);

  const legend = h('div', { class: 'nk-maplegend' }, Object.entries(KINDS).map(([kind, k]) => {
    const b = h('button', {
      class: `nk-btn${hidden.has(kind) ? ' off' : ''}`,
      style: `border-color:${k.color}`,
      onclick() {
        if (hidden.has(kind)) hidden.delete(kind); else hidden.add(kind);
        ctx.state.set('map.hidden', [...hidden]);
        b.classList.toggle('off', hidden.has(kind));
      },
    }, k.label);
    return b;
  }));

  return {
    node: h('div', { class: 'nk-mapwrap' }, canvas, legend, tip),
    dispose: () => cancelAnimationFrame(raf),
  };
}

export function travel(ctx, pos, yaw) {
  if (ctx.player.isLocked?.() || ctx.holds?.active) {
    toast(ctx, 'Finish what you are doing first.');
    return false;
  }
  ctx.player.teleport(pos.clone ? pos.clone() : new ctx.THREE.Vector3(pos.x, pos.y || 0, pos.z), yaw ?? ctx.player.yaw);
  sfx(ctx, 'whoosh');
  return true;
}
