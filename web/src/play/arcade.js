// Shared mini-game cabinet: payment, intro, loop, particles, shake, floating text, prizes, replay.
//
// A game definition is { id, title, howto, howtoTouch?, prizes:[small, medium, grand], create(api) } and create()
// returns { update(dt), draw(g), down(p)?, move(p)?, up(p)?, key(code)?, dispose()? }.
import { h, openModal, sfx, toast, give, owns, bump, clamp, rand } from './common.js';
import { itemCanvas, starPath, heartPath } from './art.js';
import { isTouch } from '../core/touch.js';


export const W = 800;
export const H = 512;

export function glowText(g, text, x, y, { size = 22, color = '#fff0c8', glow = '#ff4fb4', align = 'center', italic = true } = {}) {
  g.save();
  g.font = `${italic ? 'italic ' : ''}${size}px Didot, Cochin, Georgia, serif`;
  g.textAlign = align;
  g.textBaseline = 'middle';
  g.shadowColor = glow;
  g.shadowBlur = size * 0.45;
  g.fillStyle = color;
  g.fillText(text, x, y);
  g.restore();
}

// Twilight carnival backdrop shared by the booths.
export function backdrop(g, t, top = '#1c0a3a', bottom = '#5a1d5e') {
  const gr = g.createLinearGradient(0, 0, 0, H);
  gr.addColorStop(0, top);
  gr.addColorStop(1, bottom);
  g.fillStyle = gr;
  g.fillRect(-20, -20, W + 40, H + 40);
  for (let i = 0; i < 46; i++) {
    const a = 0.3 + 0.3 * Math.sin(t * 2 + i);
    g.fillStyle = `rgba(255,240,200,${a})`;
    g.fillRect((i * 173) % W, (i * 97) % (H * 0.55), 2, 2);
  }
}

export function awning(g, t, c1 = '#7a1750', c2 = '#f4e6cc') {
  for (let i = 0; i < 16; i++) {
    g.fillStyle = i % 2 ? c1 : c2;
    g.fillRect(i * 50, 0, 50, 34);
    g.beginPath();
    g.arc(i * 50 + 25, 34, 25, 0, Math.PI);
    g.fill();
  }
  for (let i = 0; i < 21; i++) {
    const on = Math.sin(t * 5 + i * 1.3) > 0;
    g.save();
    g.shadowColor = '#ffcf6e';
    g.shadowBlur = on ? 16 : 4;
    g.fillStyle = on ? '#fff0c8' : '#c99a52';
    g.beginPath();
    g.arc(i * 40, 62 + Math.sin(i * 1.57) * 5, 4.5, 0, 7);
    g.fill();
    g.restore();
  }
}

export function createFx() {
  const parts = [];
  const texts = [];
  let shake = 0;
  return {
    burst(x, y, color = '#ffcf5a', n = 16, { speed = 200, shape = 'dot', gravity = 320, size = 4 } = {}) {
      for (let i = 0; i < n; i++) {
        const a = rand(0, 6.283);
        const s = rand(0.25, 1) * speed;
        parts.push({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s - speed * 0.3, life: rand(0.5, 1.1), t: 0, color, shape, gravity, size: rand(0.6, 1.4) * size, spin: rand(-6, 6) });
      }
    },
    confetti(n = 90) {
      const cols = ['#ff4fb4', '#ffcf5a', '#69f0ff', '#b06bff', '#fff0c8'];
      for (let i = 0; i < n; i++) {
        parts.push({ x: rand(0, W), y: rand(-80, -5), vx: rand(-40, 40), vy: rand(60, 190), life: rand(2, 3.2), t: 0, color: cols[i % cols.length], shape: 'rect', gravity: 40, size: rand(4, 7), spin: rand(-9, 9) });
      }
    },
    float(text, x, y, color = '#fff0c8', size = 26) { texts.push({ text, x, y, color, size, t: 0 }); },
    shake(n) { shake = Math.max(shake, n); },
    update(dt) {
      for (let i = parts.length - 1; i >= 0; i--) {
        const p = parts[i];
        p.t += dt;
        if (p.t > p.life) { parts.splice(i, 1); continue; }
        p.vy += p.gravity * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
      }
      for (let i = texts.length - 1; i >= 0; i--) {
        texts[i].t += dt;
        if (texts[i].t > 1.4) texts.splice(i, 1);
      }
      shake = Math.max(0, shake - dt * 40);
    },
    offset() { return shake ? [rand(-shake, shake), rand(-shake, shake)] : [0, 0]; },
    draw(g) {
      for (const p of parts) {
        g.save();
        g.globalAlpha = clamp((p.life - p.t) * 2.5, 0, 1);
        g.translate(p.x, p.y);
        g.rotate(p.spin * p.t);
        g.fillStyle = p.color;
        if (p.shape === 'rect') g.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2);
        else if (p.shape === 'star') { starPath(g, 0, 0, p.size * 1.8); g.fill(); }
        else if (p.shape === 'heart') { heartPath(g, 0, 0, p.size * 1.7); g.fill(); }
        else { g.beginPath(); g.arc(0, 0, p.size / 1.4, 0, 7); g.fill(); }
        g.restore();
      }
      for (const f of texts) {
        g.save();
        g.globalAlpha = clamp((1.4 - f.t) * 2, 0, 1);
        const k = f.t < 0.15 ? 0.5 + f.t * 4.5 : 1.15 - Math.min(0.15, f.t - 0.15);
        glowText(g, f.text, f.x, f.y - f.t * 36, { size: f.size * k, color: f.color });
        g.restore();
      }
    },
  };
}

function awardPrize(ctx, def, tier) {
  if (!tier) return null;
  const table = def.prizes || [];
  // the earned tier first, then any lower tier not yet owned
  for (let i = Math.min(tier, table.length) - 1; i >= 0; i--) {
    if (!owns(ctx, table[i].id)) {
      const item = { kind: 'prize', ...table[i] };
      give(ctx, item);
      return item;
    }
  }
  return null;
}

export function runGame(ctx, def, park) {
  if (ctx.ui.isModalOpen?.()) return null;
  const info = park.games[def.id] || {};
  const price = info.price ?? 4;
  const canvas = h('canvas');
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  canvas.width = W * dpr;
  canvas.height = H * dpr;
  const g = canvas.getContext('2d');
  const box = h('div', { class: 'nk-arcade' }, canvas);
  const fx = createFx();
  let game = null;
  let card = null;
  let raf = 0;
  let last = performance.now();
  let t = 0;
  let running = false;
  const held = new Set();

  const api = {
    ctx, fx, held, price,
    get t() { return t; },
    sfx: (n, o) => sfx(ctx, n, o),
    finish(result) {
      if (!running) return;
      running = false;
      setTimeout(() => { if (!modal.closed) showResult(result); }, result.delay ?? 900);
    },
  };

  function setCard(...children) {
    card?.remove();
    card = children.length ? h('div', { class: 'nk-card' }, ...children) : null;
    if (card) box.append(card);
  }

  function start() {
    if (!ctx.wallet.spend(price)) {
      sfx(ctx, 'lose');
      toast(ctx, `You need ${price} Glimmers. The Exchange of Glances can help.`);
      return;
    }
    sfx(ctx, 'coin');
    bump(ctx, 'games.played', def.id);
    game?.dispose?.();
    held.clear();
    setCard();
    running = true;
    game = def.create(api);
    ctx.bus.emit('game:start', { id: def.id });
  }

  function showIntro() {
    setCard(
      h('h3', {}, info.name || def.title),
      h('p', { class: 'nk-muted' }, info.blurb || ''),
      h('p', {}, (isTouch() && def.howtoTouch) || def.howto),
      h('div', { class: 'nk-row' },
        h('button', { class: 'nk-btn primary', onclick: start }, `Play · ${price} gl.`),
        h('button', { class: 'nk-btn', onclick: () => modal.close() }, 'Not now')),
      h('p', { class: 'nk-muted' }, `You have ${ctx.wallet.balance} Glimmers`),
    );
  }

  function showResult(r) {
    const tier = r.tier || 0;
    let prize = null;
    if (r.prize) { // a specific thing was won (the crane)
      if (!owns(ctx, r.prize.id)) { prize = { kind: 'prize', ...r.prize }; give(ctx, prize); }
    } else prize = awardPrize(ctx, def, tier);
    let glim = r.glimmers || 0;
    if (tier && !prize) glim += tier * 3; // already own it: pay out instead
    if (glim) ctx.wallet.earn(glim);
    const best = { ...ctx.state.get('games.best', {}) };
    const record = r.score > (best[def.id] || 0);
    if (record) { best[def.id] = r.score; ctx.state.set('games.best', best); }
    if (tier) { bump(ctx, 'games.won', def.id); sfx(ctx, tier >= 3 ? 'cheer' : 'win'); fx.confetti(40 * tier); }
    else sfx(ctx, 'lose');
    ctx.bus.emit('game:end', { id: def.id, score: r.score, win: !!tier, tier });
    setCard(
      h('h3', {}, r.title || (tier ? 'Well done!' : 'Better luck next time')),
      h('p', {}, r.text || ''),
      prize ? itemCanvas(prize, 110) : null,
      prize ? h('p', {}, h('b', { class: 'nk-gold' }, prize.name), ' is in your backpack.') : null,
      h('p', {}, `${r.scoreLabel || 'Score'}: ${r.score}${record ? '  ·  new best!' : `  ·  best ${best[def.id] || 0}`}`),
      glim ? h('p', { class: 'nk-gold' }, `+${glim} Glimmers`) : null,
      h('div', { class: 'nk-row' },
        h('button', { class: 'nk-btn primary', onclick: start }, `Play again · ${price} gl.`),
        h('button', { class: 'nk-btn', onclick: () => modal.close() }, 'Done')),
    );
  }

  const point = (e) => {
    const r = canvas.getBoundingClientRect();
    return { x: ((e.clientX - r.left) / r.width) * W, y: ((e.clientY - r.top) / r.height) * H };
  };
  canvas.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    try { canvas.setPointerCapture(e.pointerId); } catch { /* synthetic pointer */ }
    if (running) game?.down?.(point(e));
  });
  canvas.addEventListener('pointermove', (e) => { if (running) game?.move?.(point(e)); });
  canvas.addEventListener('pointerup', (e) => { if (running) game?.up?.(point(e)); });

  const GAME_KEYS = /^(Space|Enter|Arrow|Key[ADEFJKMPSVWQ])/;
  const keydown = (e) => {
    if (!GAME_KEYS.test(e.code)) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    held.add(e.code);
    if (running && !e.repeat) game?.key?.(e.code, true);
    else if (!running && card && (e.code === 'Space' || e.code === 'Enter') && !e.repeat) card.querySelector('.primary')?.click();
  };
  const keyup = (e) => {
    held.delete(e.code);
    if (running) game?.key?.(e.code, false);
  };
  window.addEventListener('keydown', keydown, true);
  window.addEventListener('keyup', keyup, true);

  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    t += dt;
    fx.update(dt);
    if (running) game?.update(dt);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const [ox, oy] = fx.offset();
    g.translate(ox, oy);
    if (game) game.draw(g);
    else { backdrop(g, t); awning(g, t); }
    fx.draw(g);
  }

  const putAway = ctx.ui.holdWallet?.();
  const modal = openModal(ctx, {
    title: info.name || def.title,
    body: box,
    className: 'nk-wide',
    onClose() {
      putAway?.();
      cancelAnimationFrame(raf);
      window.removeEventListener('keydown', keydown, true);
      window.removeEventListener('keyup', keyup, true);
      running = false;
      game?.dispose?.();
    },
  });
  showIntro();
  raf = requestAnimationFrame(frame);
  return modal;
}
