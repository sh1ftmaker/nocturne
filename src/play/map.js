// The illuminated park map: drawn from the contract layout and manifest, with fast travel.
import { h, spot, MASCOTS, SPOTS, toast, sfx } from './common.js';
import { heartPath, starPath } from './art.js';

const S = 2; // pixels per metre
const X0 = -176;
const Z0 = -184;
const MW = 352 * S;
const MH = 356 * S;
const px = (x) => (x - X0) * S;
const pz = (z) => (z - Z0) * S; // three z grows southwards, so it maps straight to screen y

const REGIONS = [
  ['court', -40, 40, -118, -66, '#7a6a4a'], ['hexwood', -168, -68, -90, 30, '#4a2a6a'], ['circuit', 68, 168, -95, 30, '#6a1f5a'],
  ['lagoon', 45, 168, 40, 145, '#14505e'], ['revue', -168, -45, 40, 145, '#6a2a48'],
];
const DISTRICTS = { hub: [0, 20], court: [0, -68], hexwood: [-74, 0], circuit: [74, 0], lagoon: [52, 54], revue: [-52, 54] };

const KINDS = {
  zone: { label: 'Districts', color: '#fff0c8' },
  mascot: { label: 'Company', color: '#ff4fb4' },
  ride: { label: 'Rides', color: '#69f0ff' },
  game: { label: 'Games', color: '#ffcf5a' },
  stall: { label: 'Food', color: '#ff9a5c' },
  shop: { label: 'Shops', color: '#c9a2ff' },
  stamp: { label: 'Stamps', color: '#7ee0a0' },
};

function pins(ctx, park) {
  const T = ctx.THREE;
  const list = [];
  const add = (kind, id, name, at, yaw) => { if (at) list.push({ kind, id, name, x: at.x, z: at.z, pos: at, yaw }); };
  for (const [id, [x, z]] of Object.entries(DISTRICTS)) {
    add('zone', id, park.zones[id]?.name || id, new T.Vector3(x, 0, z), Math.atan2(x, z));
  }
  for (const id of Object.keys(MASCOTS)) {
    const live = ctx.mascots?.get?.(id);
    const mark = spot(ctx, 'MASCOT', id);
    const home = live ? live.pos : mark?.pos;
    if (!home) continue;
    const yaw = live ? live.yaw : mark.yaw;
    // arrive a few steps in front of her, facing her
    const at = new T.Vector3(home.x + Math.sin(yaw) * 3.4, 0, home.z + Math.cos(yaw) * 3.4);
    add('mascot', id, MASCOTS[id].name, at, yaw + Math.PI);
  }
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
    if (s) add('stamp', id, `${park.zones[id]?.name || id} · the passport podium`, s.pos);
  }
  return list;
}

function drawBase(g, ctx, park) {
  g.fillStyle = '#120a2a';
  g.fillRect(0, 0, MW, MH);
  for (let i = 0; i < 140; i++) {
    g.fillStyle = 'rgba(255,240,200,.35)';
    g.fillRect((i * 211) % MW, (i * 53) % pz(-120), 1.5, 1.5);
  }
  // castle hill and Castle Encore
  g.fillStyle = '#2c2452';
  g.beginPath(); g.ellipse(px(0), pz(-124), 190, 60, 0, Math.PI, 0); g.fill();
  g.save();
  g.shadowColor = '#ffd9a0'; g.shadowBlur = 24; g.fillStyle = '#d8c7d6';
  for (const [x, w, hh] of [[-34, 11, 34], [-18, 13, 46], [0, 22, 58], [18, 13, 46], [34, 11, 34]]) {
    const bx = px(x);
    const by = pz(-134);
    g.fillRect(bx - w, by - hh, w * 2, hh);
    g.fillStyle = '#6a58b0';
    g.beginPath(); g.moveTo(bx - w - 3, by - hh); g.lineTo(bx, by - hh - 24); g.lineTo(bx + w + 3, by - hh); g.fill();
    g.fillStyle = '#d8c7d6';
  }
  g.restore();
  // park ground and wall
  g.fillStyle = '#23183e';
  g.fillRect(px(-168), pz(-118), 336 * S, 283 * S);
  for (const [, x0, x1, z0, z1, color] of REGIONS) {
    g.fillStyle = color;
    g.beginPath(); g.roundRect(px(x0), pz(z0), (x1 - x0) * S, (z1 - z0) * S, 26); g.fill();
    g.strokeStyle = 'rgba(230,180,85,.45)'; g.lineWidth = 1.5; g.stroke();
  }
  // trees as soft dots
  for (let i = 0; i < 520; i++) {
    const x = -164 + ((i * 97.3) % 328);
    const z = -114 + ((i * 61.7) % 274);
    const r = Math.hypot(x, z);
    if (r < 68 || (Math.abs(x) < 12 && z > 0)) continue;
    g.fillStyle = i % 5 ? 'rgba(60,120,90,.33)' : 'rgba(242,154,198,.4)';
    g.beginPath(); g.arc(px(x), pz(z), 3 + (i % 3), 0, 7); g.fill();
  }
  // lagoon
  g.fillStyle = '#18b4c8';
  g.beginPath(); g.ellipse(px(112), pz(100), 45 * S, 32 * S, 0, 0, 7); g.fill();
  g.strokeStyle = '#bfeaff'; g.lineWidth = 2; g.stroke();
  // walkways
  g.strokeStyle = '#b9a7a0'; g.lineCap = 'butt';
  g.lineWidth = 8 * S;
  g.beginPath(); g.arc(px(0), pz(0), 60 * S, 0, 7); g.stroke();
  g.beginPath();
  for (const [x, z] of [[0, -66], [72, 0], [0, 60], [-72, 0]]) { g.moveTo(px(0), pz(0)); g.lineTo(px(x), pz(z)); }
  g.stroke();
  g.lineWidth = 12 * S;
  g.beginPath(); g.moveTo(px(0), pz(20)); g.lineTo(px(0), pz(92)); g.stroke();
  g.fillStyle = '#c9b8b0';
  for (const [x, z, r] of [[0, 0, 22], [0, 115, 25]]) { g.beginPath(); g.arc(px(x), pz(z), r * S, 0, 7); g.fill(); }
  g.fillStyle = '#18b4c8';
  g.beginPath(); g.arc(px(0), pz(0), 7 * S, 0, 7); g.fill();
  g.strokeStyle = '#e6b455'; g.lineWidth = 3; g.stroke();
  g.fillStyle = '#ffcf5a'; starPath(g, px(0), pz(0), 9, 0.4, 6); g.fill();
  // landmarks
  const track = (id, color, width) => {
    const p = ctx.world.path?.(id);
    if (!p) return false;
    g.strokeStyle = color; g.lineWidth = width;
    g.beginPath();
    p.curve.getSpacedPoints(220).forEach((v, i) => g[i ? 'lineTo' : 'moveTo'](px(v.x), pz(v.z)));
    g.stroke();
    return true;
  };
  if (!track('coaster', '#ff4fb4', 4)) {
    g.strokeStyle = '#ff4fb4'; g.lineWidth = 4;
    g.beginPath(); g.ellipse(px(128), pz(-54), 32 * S, 30 * S, 0, 0, 7); g.stroke();
  }
  track('boat', 'rgba(255,255,255,.4)', 1.5);
  g.strokeStyle = '#e5ccff'; g.lineWidth = 3;
  g.beginPath(); g.arc(px(-135), pz(-50), 18 * S, 0, 7);
  for (let i = 0; i < 12; i++) { g.moveTo(px(-135), pz(-50)); g.lineTo(px(-135) + Math.cos(i * 0.524) * 36, pz(-50) + Math.sin(i * 0.524) * 36); }
  g.stroke();
  g.fillStyle = '#e6b455'; g.beginPath(); g.arc(px(24), pz(-92), 8 * S, 0, 7); g.fill();
  g.strokeStyle = '#fff'; g.lineWidth = 1.5; g.beginPath(); for (let i = 0; i < 8; i++) { g.moveTo(px(24), pz(-92)); g.lineTo(px(24) + Math.cos(i * 0.785) * 16, pz(-92) + Math.sin(i * 0.785) * 16); } g.stroke();
  const block = (x, z, w, d, color) => { g.fillStyle = color; g.fillRect(px(x - w / 2), pz(z - d / 2), w * S, d * S); g.strokeStyle = '#e6b455'; g.lineWidth = 1.5; g.strokeRect(px(x - w / 2), pz(z - d / 2), w * S, d * S); };
  block(-138, 8, 16, 20, '#2a1a36'); // manor
  block(112, 16, 18, 10, '#3a1250'); // arcade
  block(118, -2, 14, 8, '#ff2e9e'); // soundcheck stage
  block(-118, 112, 20, 14, '#8d1530'); // theatre
  g.fillStyle = '#6b4430';
  g.beginPath(); g.ellipse(px(126), pz(102), 24, 10, -0.4, 0, 7); g.fill(); // pirate ship
  // wall and gate
  g.strokeStyle = '#e6b455'; g.lineWidth = 4;
  g.strokeRect(px(-168), pz(-118), 336 * S, 283 * S);
  g.fillStyle = '#e6b455'; g.fillRect(px(-9), pz(150) - 5, 36, 10);
  // lettering
  g.textAlign = 'center';
  g.shadowColor = '#000'; g.shadowBlur = 6;
  g.fillStyle = '#fff0c8';
  g.font = 'italic 20px Didot, Georgia, serif';
  const at = { hub: [0, 138], court: [0, -108], hexwood: [-117, 22], circuit: [118, -82], lagoon: [106, 138], revue: [-106, 138] };
  for (const [id, [x, z]] of Object.entries(at)) g.fillText(park.zones[id]?.name || id, px(x), pz(z));
  g.font = '12px Cochin, Georgia, serif';
  g.fillText('CASTLE ENCORE', px(0), pz(-124));
  g.fillText('THE GATE', px(0), pz(160));
  g.shadowBlur = 0;
}

function drawPin(g, p, hover, got) {
  const x = px(p.x);
  const y = pz(p.z);
  const color = p.kind === 'mascot' ? MASCOTS[p.id].color : KINDS[p.kind].color;
  const r = hover ? 11 : p.kind === 'mascot' ? 9 : 6.5;
  g.save();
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
  if (p.kind === 'stamp' && got) { g.strokeStyle = '#0b3a1c'; g.beginPath(); g.moveTo(x - 3, y); g.lineTo(x - 1, y + 3); g.lineTo(x + 4, y - 3); g.stroke(); }
  g.restore();
}

// Returns { node, dispose }. `onTravel` is called after a successful jump.
export function createMap(ctx, park, onTravel) {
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
    let bd = 18;
    for (const p of visible()) {
      const d = Math.hypot(px(p.x) - mx, pz(p.z) - my);
      if (d < bd) { bd = d; best = p; }
    }
    return best;
  }

  canvas.addEventListener('mousemove', (e) => {
    hover = nearest(e);
    if (!hover) { tip.style.display = 'none'; return; }
    const r = canvas.parentElement.getBoundingClientRect();
    tip.textContent = `${hover.name} · a click, and you're there`;
    tip.style.display = 'block';
    tip.style.left = `${Math.min(r.width - 220, e.clientX - r.left + 14)}px`;
    tip.style.top = `${e.clientY - r.top + 10}px`;
  });
  canvas.addEventListener('mouseleave', () => { hover = null; tip.style.display = 'none'; });
  canvas.addEventListener('click', (e) => {
    const p = nearest(e);
    if (!p) return;
    if (travel(ctx, p.pos, p.yaw)) {
      toast(ctx, `A lantern shortcut to ${p.name}, glowing.`);
      onTravel?.();
    }
  });

  function frame(now) {
    raf = requestAnimationFrame(frame);
    g.drawImage(base, 0, 0);
    for (const p of visible()) if (p !== hover) drawPin(g, p, false, ctx.passport.has(p.id));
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
  if (ctx.player.isLocked?.() || ctx.dialogue?.active) {
    toast(ctx, 'Finish this moment first. Travel is patient.');
    return false;
  }
  ctx.player.teleport(pos.clone ? pos.clone() : new ctx.THREE.Vector3(pos.x, 0, pos.z), yaw ?? ctx.player.yaw);
  ctx.player.position.y = 0;
  sfx(ctx, 'whoosh');
  return true;
}
