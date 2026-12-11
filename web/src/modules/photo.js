// Photo mode (from the pause sheet or a photo spot): free framing, pose requests to the nearest mascot, filters, a branded frame,
// PNG saving and the journal album. Publishes ctx.photo = { toggle, active }.
// Bus: emits photo:start, photo:pose {id, anim}, photo:taken, photo:end; listens to photo:selfie.
import { h, loadPark, injectStyle, typing, sfx, clamp, rand, pick, MASCOTS } from '../play/common.js';
import { heartPath, starPath } from '../play/art.js';
import { isTouch } from '../core/touch.js';

const FILTERS = [
  ['natural', 'Natural', 'none'],
  ['rose', 'Rose', 'saturate(1.15) sepia(.22) hue-rotate(-18deg) brightness(1.06)'],
  ['golden', 'Golden Hour', 'sepia(.38) saturate(1.35) contrast(1.05) brightness(1.05)'],
  ['neon', 'Neon Dream', 'saturate(1.9) contrast(1.15) hue-rotate(8deg)'],
  ['noir', 'Noir', 'grayscale(1) contrast(1.3) brightness(1.02)'],
  ['moon', 'Moonlit', 'hue-rotate(22deg) saturate(.85) brightness(1.08) contrast(.95)'],
];
const SHAPES = [['wide', 'Wide', 3 / 2], ['square', 'Square', 1], ['portrait', 'Portrait', 4 / 5]];
const POSES = [['wave', 'Wave'], ['blowkiss', 'Blow a kiss'], ['curtsy', 'Curtsy'], ['pose', 'Pose'], ['dance', 'Dance'], ['cheer', 'Cheer'], ['shy', 'Shy'], ['bow', 'Bow']];
const REPLIES = {
  knight: ['Of course. Stand next to me and smile.', 'I\'ll count you in. Three, two, one.'],
  roxy: ['Get my good side. That\'s all of them.', 'Closer. I want you in it too.'],
  witch: ['Fine. Get the whole hat in.', 'One photo. Make it a good one.'],
  pirate: ['Aye. Hold still and smile.', 'Get the ship in the back if you can.'],
  princess: ['Marci is ready. Take as many as you like.', 'Left side, please. It\'s my best one.'],
  valkyrie: ['Fine. Hold still.', 'Quickly. I\'m on duty.'],
};
const CLEAR_KEYS = /^(Key[WASDQERVMJGP]|Space|Arrow\w+|Escape)$/;
const ALBUM_MAX = 12;

let ctx = null;
let park = null;
let session = null;

function nearestMascot(range = 16) {
  const p = ctx.player.position;
  let best = null;
  let bd = range;
  for (const m of ctx.mascots?.list?.() || []) {
    if (m.root && m.root.visible === false) continue;
    const d = Math.hypot(m.pos.x - p.x, m.pos.z - p.z);
    if (d < bd) { bd = d; best = m; }
  }
  return best;
}

// ---------------------------------------------------------------- composing the picture

function compose(crop, { filter = 'none', stickers = false, caption = '' } = {}) {
  ctx.engine.render(); // a fresh frame, read back within the same task
  const src = ctx.renderer.domElement;
  const k = src.width / (src.clientWidth || window.innerWidth);
  const sx = crop.x * k;
  const sy = crop.y * k;
  const sw = crop.w * k;
  const sh = crop.h * k;
  const w = Math.round(Math.min(1600, Math.max(900, sw)));
  const hh = Math.round((w * sh) / sw);
  const M = Math.round(w * 0.028);
  const foot = Math.round(w * 0.095);
  const out = document.createElement('canvas');
  out.width = w + M * 2;
  out.height = hh + M * 2 + foot;
  const g = out.getContext('2d');
  const bg = g.createLinearGradient(0, 0, out.width, out.height);
  bg.addColorStop(0, '#2a0b40');
  bg.addColorStop(0.5, '#3d1456');
  bg.addColorStop(1, '#1d0730');
  g.fillStyle = bg;
  g.fillRect(0, 0, out.width, out.height);
  g.save();
  if ('filter' in g) g.filter = filter;
  g.drawImage(src, sx, sy, sw, sh, M, M, w, hh);
  g.restore();
  // soft vignette
  const vg = g.createRadialGradient(M + w / 2, M + hh / 2, Math.min(w, hh) * 0.4, M + w / 2, M + hh / 2, Math.hypot(w, hh) * 0.6);
  vg.addColorStop(0, 'rgba(20,0,40,0)');
  vg.addColorStop(1, 'rgba(20,0,40,.45)');
  g.fillStyle = vg;
  g.fillRect(M, M, w, hh);
  if (stickers) {
    for (let i = 0; i < 26; i++) {
      const side = i % 2;
      const x = M + (side ? rand(0.86, 0.99) : rand(0.01, 0.14)) * w;
      const y = M + rand(0.03, 0.97) * hh;
      const r = rand(0.008, 0.024) * w;
      g.save();
      g.shadowColor = '#ff4fb4';
      g.shadowBlur = r;
      g.fillStyle = pick(['#ff4fb4', '#ff9ad2', '#ffcf5a', '#fff0c8']);
      if (i % 3) heartPath(g, x, y, r); else starPath(g, x, y, r, 0.3, 4);
      g.fill();
      g.restore();
    }
  }
  // gilt frame with corner flourishes
  g.strokeStyle = '#e6b455';
  g.lineWidth = Math.max(2, w * 0.0025);
  g.strokeRect(M - 3, M - 3, w + 6, hh + 6);
  g.strokeRect(M * 0.35, M * 0.35, out.width - M * 0.7, out.height - M * 0.7);
  for (const [cx, cy, dx, dy] of [[M, M, 1, 1], [M + w, M, -1, 1], [M, M + hh, 1, -1], [M + w, M + hh, -1, -1]]) {
    const L = w * 0.05;
    g.beginPath();
    g.moveTo(cx + dx * L, cy + dy * L * 0.16);
    g.quadraticCurveTo(cx + dx * L * 0.16, cy + dy * L * 0.16, cx + dx * L * 0.16, cy + dy * L);
    g.stroke();
    g.fillStyle = '#fff0c8';
    starPath(g, cx + dx * L * 0.3, cy + dy * L * 0.3, L * 0.16, 0.35, 4);
    g.fill();
  }
  const mid = out.width / 2;
  const base = M + hh;
  g.textAlign = 'center';
  g.shadowColor = '#ff4fb4';
  g.shadowBlur = w * 0.012;
  g.fillStyle = '#ffe9bd';
  g.font = `${Math.round(w * 0.043)}px Didot, Cochin, Georgia, serif`;
  g.fillText('N O C T U R N E', mid, base + foot * 0.55);
  g.shadowBlur = 0;
  g.fillStyle = '#ff9ad2';
  g.font = `italic ${Math.round(w * 0.021)}px Cochin, Georgia, serif`;
  g.fillText(caption || 'The City of Enchantment', mid, base + foot * 0.93);
  return out;
}

function remember(canvas, caption) {
  const thumb = document.createElement('canvas');
  thumb.width = 480;
  thumb.height = Math.round((480 * canvas.height) / canvas.width);
  thumb.getContext('2d').drawImage(canvas, 0, 0, thumb.width, thumb.height);
  const album = [{ img: thumb.toDataURL('image/jpeg', 0.74), caption, at: Date.now() }, ...ctx.state.get('album', [])];
  ctx.state.set('album', album.slice(0, ALBUM_MAX));
}

function captionFor(mascot) {
  const zone = park.zones[ctx.world.zoneAt(ctx.player.position)]?.name || 'Nocturne';
  // hook: a mascot outside the MASCOTS table (the wanderer) is captioned with her live name, never her id
  return mascot ? `With ${MASCOTS[mascot]?.name || ctx.mascots?.get?.(mascot)?.name || mascot} · ${zone}` : zone;
}

// ---------------------------------------------------------------- photo mode

function enter() {
  if (session || !ctx.started || ctx.ui.isModalOpen() || ctx.player.isLocked?.() || ctx.holds?.active) return;
  const T = ctx.THREE;
  const cam = ctx.camera;
  const e = new T.Euler().setFromQuaternion(cam.quaternion, 'YXZ');
  const first = ctx.player.view === 'first';
  session = {
    yaw: e.y, pitch: e.x, roll: 0, fov: cam.fov,
    pos: cam.position.clone(),
    saved: { yaw: ctx.player.yaw, pitch: ctx.player.pitch },
    filter: 0, shape: 0, stickers: false, me: !first, held: new Set(), mascot: null, countdown: 0, preview: null,
    keys: new Set(),
  };
  const s = session;
  ctx.player.lock('photo');
  document.exitPointerLock?.();

  const drag = h('div', { class: 'drag' });
  const frame = h('div', { class: 'frame' }, h('span', {}, 'Nocturne'));
  const bar = h('div', { class: 'pbar' });
  const reply = h('div', { class: 'reply' }); // the core HUD is hidden, so she answers here
  const flash = h('div', { class: 'flash' });
  const count = h('div', { class: 'count' });
  const root = h('div', { class: 'nk-photo' }, drag, frame, reply, count, bar, flash);
  Object.assign(s, { root, frame, bar, flash, count, reply });
  ctx.ui.root.append(root);
  ctx.ui.root.classList.add('nk-photo-on');

  let last = null;
  drag.addEventListener('pointerdown', (ev) => { last = [ev.clientX, ev.clientY]; try { drag.setPointerCapture(ev.pointerId); } catch { /* synthetic */ } });
  drag.addEventListener('pointermove', (ev) => {
    if (!last) return;
    s.yaw -= (ev.clientX - last[0]) * 0.0035;
    s.pitch = clamp(s.pitch - (ev.clientY - last[1]) * 0.0035, -1.3, 1.3);
    last = [ev.clientX, ev.clientY];
  });
  drag.addEventListener('pointerup', () => { last = null; });
  drag.addEventListener('wheel', (ev) => { ev.preventDefault(); s.fov = clamp(s.fov + ev.deltaY * 0.03, 22, 90); }, { passive: false });

  render();
  sfx(ctx, 'open');
  ctx.bus.emit('photo:start', {});
}

function exit() {
  const s = session;
  if (!s) return;
  session = null;
  clearTimeout(s.timer);
  for (const id of s.held) ctx.mascots?.release?.(id, 'photo');
  ctx.renderer.domElement.style.filter = '';
  s.root.remove();
  ctx.ui.root.classList.remove('nk-photo-on');
  if (ctx.player.avatar) ctx.player.avatar.visible = false;
  ctx.player.yaw = s.saved.yaw;
  ctx.player.pitch = s.saved.pitch;
  ctx.player.release('photo');
  sfx(ctx, 'close');
  ctx.bus.emit('photo:end', {});
}

function say(text) {
  const s = session;
  if (!s) return;
  s.reply.textContent = text;
  clearTimeout(s.replyTimer);
  s.replyTimer = setTimeout(() => { s.reply.textContent = ''; }, 2600);
}

function askPose(anim) {
  const s = session;
  const m = nearestMascot();
  if (!s || !m) return say('No mascot is close enough to ask.');
  const yaw = Math.atan2(s.pos.x - m.pos.x, s.pos.z - m.pos.z);
  if (!s.held.has(m.id) && ctx.mascots.hold?.(m.id, 'photo', { yaw })) s.held.add(m.id);
  else if (s.held.has(m.id)) ctx.mascots.hold?.(m.id, 'photo', { yaw });
  ctx.mascots.play?.(m.id, anim, { seconds: 600 });
  ctx.mascots.burst?.(m.id, 6);
  say(`${MASCOTS[m.id]?.short || m.name}: “${pick(REPLIES[m.id] || ['With pleasure.'])}”`);
  sfx(ctx, 'heart');
  s.mascot = m.id;
  ctx.bus.emit('photo:pose', { id: m.id, anim });
}

// A ready-made two-shot: camera in front of her, the guest at her side.
function frameUs() {
  const s = session;
  const m = nearestMascot();
  if (!s || !m) return say('Get closer to her first.');
  const p = ctx.player.position;
  let dx = p.x - m.pos.x;
  let dz = p.z - m.pos.z;
  const d = Math.hypot(dx, dz) || 1;
  dx /= d;
  dz /= d;
  s.pos.set(m.pos.x + dx * 3.45, 1.8, m.pos.z + dz * 3.45);
  ctx.world.collide(s.pos, 0.2);
  s.yaw = Math.atan2(s.pos.x - m.pos.x, s.pos.z - m.pos.z); // camera looks down its -Z
  s.pitch = -0.1;
  s.fov = 46;
  s.me = true;
  s.beside = { x: m.pos.x + dz * 0.95 + dx * 0.25, z: m.pos.z - dx * 0.95 + dz * 0.25 };
  askPose('pose');
  render();
}

function cropRect() {
  const s = session;
  const aspect = SHAPES[s.shape][2];
  const W = window.innerWidth;
  const H = window.innerHeight;
  const top = 18;
  const maxH = Math.max(160, H - (s.bar.offsetHeight || 150) - top - 30);
  const maxW = W * 0.92;
  const w = Math.min(maxW, maxH * aspect);
  const hh = w / aspect;
  return { x: (W - w) / 2, y: top + (maxH - hh) / 2, w, h: hh };
}

function shutter() {
  const s = session;
  if (!s) return;
  s.count.textContent = '';
  s.countdown = 0;
  const m = s.mascot || nearestMascot(6)?.id || null;
  const caption = captionFor(m);
  let canvas;
  try {
    canvas = compose(cropRect(), { filter: FILTERS[s.filter][2], stickers: s.stickers, caption });
  } catch (e) {
    console.warn('[photo] capture failed', e);
    return say('The photo didn\'t work. Try again.');
  }
  s.flash.classList.remove('go');
  void s.flash.offsetWidth;
  s.flash.classList.add('go');
  sfx(ctx, 'camera');
  remember(canvas, caption);
  ctx.bus.emit('photo:taken', { id: m });
  showPreview(canvas);
}

function showPreview(canvas) {
  const s = session;
  closePreview();
  canvas.style.cssText = 'max-width:80vw;max-height:70vh;border-radius:4px;box-shadow:0 20px 60px #000;transform:rotate(-1.2deg)';
  s.preview = h('div', { class: 'nk-preview' }, canvas,
    h('div', { class: 'nk-row' },
      h('button', {
        class: 'nk-btn primary',
        onclick() {
          canvas.toBlob((blob) => {
            if (!blob) return;
            const url = URL.createObjectURL(blob);
            const a = h('a', { href: url, download: `nocturne-${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.png` });
            document.body.append(a);
            a.click();
            a.remove();
            setTimeout(() => URL.revokeObjectURL(url), 4000);
          }, 'image/png');
        },
      }, 'Save PNG'),
      h('button', { class: 'nk-btn', onclick: closePreview }, 'One more shot'),
      h('button', { class: 'nk-btn', onclick: exit }, 'Done')),
    h('p', { class: 'nk-muted' }, 'A copy is saved in your journal album.'));
  s.root.append(s.preview);
}

function closePreview() {
  session?.preview?.remove();
  if (session) session.preview = null;
}

function timed() {
  const s = session;
  if (!s || s.countdown) return;
  s.countdown = 3;
  const tick = () => {
    if (session !== s) return;
    if (s.countdown <= 0) return shutter();
    s.count.textContent = String(s.countdown);
    sfx(ctx, 'click');
    s.countdown--;
    s.timer = setTimeout(tick, 850);
  };
  tick();
}

function render() {
  const s = session;
  if (!s) return;
  const row = (...kids) => h('div', { class: 'nk-row' }, ...kids);
  const btn = (label, onclick, cls = '') => h('button', { class: `nk-btn ${cls}`, onclick: (e) => { e.currentTarget.blur(); onclick(); } }, label);
  const m = nearestMascot();
  const touch = isTouch();
  s.shownMascot = m?.id || null;
  s.bar.replaceChildren(
    row(...FILTERS.map(([, label], i) => btn(label, () => { s.filter = i; render(); }, i === s.filter ? 'on' : ''))),
    row(
      ...SHAPES.map(([, label], i) => btn(label, () => { s.shape = i; render(); }, i === s.shape ? 'on' : '')),
      btn('Hearts', () => { s.stickers = !s.stickers; render(); }, s.stickers ? 'on' : ''),
      btn('I\'m in the frame', () => { s.me = !s.me; render(); }, s.me ? 'on' : ''),
    ),
    m
      ? row(h('span', { class: 'nk-gold' }, `Ask ${MASCOTS[m.id]?.short || m.name} this:`), ...POSES.map(([anim, label]) => btn(label, () => askPose(anim))), btn('Frame the pair', frameUs, 'on'))
      : h('div', { class: 'nk-muted' }, 'Walk up to a mascot first, then ask for a pose.'),
    touch
      ? row(btn('Shutter', shutter, 'primary'), btn('Timer', timed), btn('Zoom +', () => { s.fov = clamp(s.fov - 8, 22, 90); }),
        btn('Zoom −', () => { s.fov = clamp(s.fov + 8, 22, 90); }), btn('Up', () => { s.pos.y += 0.3; }), btn('Down', () => { s.pos.y -= 0.3; }),
        btn('Tilt', tilt), btn('Close', exit))
      : row(btn('Shutter · Space', shutter, 'primary'), btn('3-second timer', timed), btn('Close · Esc', exit)),
    h('div', { class: 'nk-muted' }, touch
      ? 'Left thumb moves the camera · right thumb looks'
      : 'In frame: drag to look · WASD move · Q/E lower/raise · scroll to zoom · R tilt'),
  );
  ctx.renderer.domElement.style.filter = FILTERS[s.filter][2] === 'none' ? '' : FILTERS[s.filter][2];
}

function onKeyDown(e) {
  if (typing(e) || e.metaKey || e.ctrlKey) return;
  if (!session) return; // photo mode opens from the pause sheet or a photo spot
  if (!CLEAR_KEYS.test(e.code) || ctx.ui.isModalOpen()) return;
  e.preventDefault();
  e.stopImmediatePropagation();
  session.keys.add(e.code);
  if (e.repeat) return;
  if (e.code === 'Escape') {
    if (session.preview && e.code === 'Escape') closePreview(); else exit();
  } else if (e.code === 'Space') {
    if (session.preview) closePreview(); else shutter();
  } else if (e.code === 'KeyR') tilt();
}

function tilt() {
  if (session) session.roll = session.roll >= 0.2 ? -0.24 : session.roll + 0.12;
}

export default {
  id: 'photo',

  async init(c) {
    ctx = c;
    injectStyle();
    park = await loadPark();
    window.addEventListener('keydown', onKeyDown, true);
    window.addEventListener('keyup', (e) => session?.keys.delete(e.code));
    window.addEventListener('blur', () => session?.keys.clear());
    ctx.bus.on('ride:start', exit);
    ctx.bus.on('hold:start', exit);
    // a picture she takes with you also lands in the album
    ctx.bus.on('photo:selfie', ({ id }) => {
      try {
        const W = window.innerWidth;
        const H = window.innerHeight;
        const w = Math.min(W, H * 1.5);
        remember(compose({ x: (W - w) / 2, y: (H - w / 1.5) / 2, w, h: w / 1.5 }, { caption: captionFor(id) }), captionFor(id));
      } catch (e) { console.warn('[photo] could not keep the selfie', e); }
    });
    for (const mark of ctx.world.marks('PHOTO')) {
      ctx.interact.add({
        pos: mark.pos,
        radius: 2.2,
        label: 'Take a photo here',
        onUse: enter,
      });
    }
    ctx.photo = { toggle: () => (session ? exit() : enter()), get active() { return !!session; } };
  },

  update(dt) {
    const s = session;
    if (!s) return;
    const cam = ctx.camera;
    const k = s.keys;
    const speed = 2.6 * dt;
    const fx = -Math.sin(s.yaw);
    const fz = -Math.cos(s.yaw);
    let mf = 0;
    let mr = 0;
    if (k.has('KeyW') || k.has('ArrowUp')) mf += 1;
    if (k.has('KeyS') || k.has('ArrowDown')) mf -= 1;
    if (k.has('KeyD') || k.has('ArrowRight')) mr += 1;
    if (k.has('KeyA') || k.has('ArrowLeft')) mr -= 1;
    s.pos.x += (fx * mf - fz * mr) * speed;
    s.pos.z += (fz * mf + fx * mr) * speed;
    if (k.has('KeyE')) s.pos.y += speed;
    if (k.has('KeyQ')) s.pos.y -= speed;
    // the camera stays on a short leash around the guest
    const p = ctx.player.position;
    const dx = s.pos.x - p.x;
    const dz = s.pos.z - p.z;
    const d = Math.hypot(dx, dz);
    if (d > 9) { s.pos.x = p.x + (dx / d) * 9; s.pos.z = p.z + (dz / d) * 9; }
    s.pos.y = clamp(s.pos.y, 0.3, 7);
    if (mf || mr) ctx.world.collide(s.pos, 0.25);
    cam.position.copy(s.pos);
    cam.rotation.set(s.pitch, s.yaw, s.roll, 'YXZ');
    if (Math.abs(cam.fov - s.fov) > 0.01) { cam.fov = s.fov; cam.updateProjectionMatrix(); }

    const avatar = ctx.player.avatar;
    if (avatar) {
      avatar.visible = s.me;
      if (s.me) {
        const at = s.beside || p;
        avatar.position.set(at.x, p.y, at.z);
        avatar.rotation.y = Math.atan2(s.pos.x - at.x, s.pos.z - at.z);
        // do not let the guest's head fill the lens
        if (Math.hypot(s.pos.x - at.x, s.pos.z - at.z) < 0.9) avatar.visible = false;
      }
    }

    const r = cropRect();
    Object.assign(s.frame.style, { left: `${r.x}px`, top: `${r.y}px`, width: `${r.w}px`, height: `${r.h}px` });
    const near = nearestMascot()?.id || null;
    if (near !== s.shownMascot) render();
  },
};
