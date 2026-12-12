// Heart Claw: a crane cabinet with depth. Two drops per credit; shaky grips slip.
import { W, backdrop, glowText } from '../arcade.js';
import { clamp, lerp, rand, pick, MASCOTS } from '../common.js';
import { drawItem, heartPath } from '../art.js';

const project = (x, y, z) => {
  const s = 1 / (1 + z * 0.38);
  return { x: W / 2 + x * 330 * s, y: 438 - z * 120 - y * 285 * s, s };
};
const CHUTE = { x: -0.8, z: 0.12 };

const PLUSH = [
  ...Object.entries(MASCOTS).map(([id, m]) => ({ id: `prize_plush_${id}`, name: `Mini ${m.short} Plush`, icon: '🧸', desc: `A small plush ${m.name}.`, color: m.color, weight: 0.12, art: 'plush' })),
  { id: 'prize_plush_heart', name: 'Plush Neon Heart', icon: '💗', desc: 'Squishy, bright, trouble.', color: '#ff4fb4', weight: 0, art: 'heart' },
  { id: 'prize_gold_duck', name: 'Gilded Lucky Star', icon: '⭐', desc: 'A heavy gold star. Worth 20 Glimmers.', color: '#ffcf5a', weight: 0.25, art: 'star', bonus: 20 },
];

export default {
  id: 'claw',
  title: 'Heart Claw',
  howto: 'Steer with WASD / arrows, or drag on the cabinet floor. The shadow shows where the claw will drop. Press SPACE or the DROP button. Two drops, 20 seconds each. Grab a prize dead centre and it won\'t slip.',
  howtoTouch: 'Drag on the cabinet floor to steer. The shadow shows where the claw will drop. Tap DROP. Two drops, 20 seconds each. Grab a prize dead centre and it won\'t slip.',
  prizes: [],
  create(api) {
    const { fx, sfx } = api;
    const pile = [];
    for (let i = 0; i < 11; i++) {
      // one of every prize first, then extra plush and hearts
      const base = i < PLUSH.length ? PLUSH[i] : pick(PLUSH.slice(0, -1));
      let x;
      let z;
      let n = 0;
      do { x = rand(-0.9, 0.9); z = rand(0.08, 0.92); n++; }
      while (n < 60 && (Math.hypot(x - CHUTE.x, z - CHUTE.z) < 0.38 || pile.some((p) => Math.hypot(x - p.x, z - p.z) < 0.2)));
      pile.push({ ...base, x, z, y: 0, rot: rand(-0.35, 0.35) });
    }
    const claw = { x: CHUTE.x, z: CHUTE.z, y: 1 };
    let state = 'aim';
    let timer = 20;
    let drops = 2;
    let held = null;
    let grip = 0;
    let slipAt = null;
    let open = 1;
    let t = 0;
    let from = null;
    let dragging = false;
    let won = null;
    const BUTTON = { x: 720, y: 468, r: 34 };

    function drop() {
      if (state !== 'aim') return;
      state = 'down';
      drops--;
      sfx('click');
      sfx('whoosh');
    }

    function steer(p) {
      const z = clamp((420 - p.y) / 120, 0, 1);
      const s = 1 / (1 + z * 0.38);
      claw.x = clamp((p.x - W / 2) / (330 * s), -0.95, 0.95);
      claw.z = z;
    }

    function grab() {
      let best = null;
      let bd = 9;
      for (const p of pile) {
        const d = Math.hypot(p.x - claw.x, p.z - claw.z);
        if (d < bd) { bd = d; best = p; }
      }
      slipAt = null;
      if (best && bd < 0.17) {
        held = best;
        grip = clamp(1.15 - bd / 0.14 - (best.weight || 0), 0, 1);
        sfx('ring_clink');
        // weak grips usually let go somewhere on the way
        if (bd > 0.045 && Math.random() > grip + 0.2) slipAt = rand(0.15, 0.85);
        const pt = project(best.x, 0.1, best.z);
        fx.float(slipAt === null ? 'That\'s a grip.' : 'Loose grip...', pt.x, pt.y - 40, '#ff9ad2');
      } else {
        const pt = project(claw.x, 0.1, claw.z);
        fx.float('Nothing.', pt.x, pt.y - 40, '#cbb8e0');
      }
    }

    function next() {
      held = null;
      open = 1;
      if (drops > 0 && !won) { state = 'aim'; timer = 20; return; }
      state = 'done';
      api.finish(won
        ? { score: 1, scoreLabel: 'Plushies', tier: 3, prize: { ...won }, glimmers: won.bonus || 0, title: 'You won!', text: `${won.name} is yours.` }
        : { score: 0, scoreLabel: 'Plushies', tier: 0, text: 'No prize this time.' });
    }

    return {
      down(p) {
        if (Math.hypot(p.x - BUTTON.x, p.y - BUTTON.y) < BUTTON.r + 8) return drop();
        if (state === 'aim') { dragging = true; steer(p); }
      },
      move(p) { if (dragging && state === 'aim') steer(p); },
      up() { dragging = false; },
      key(code, down) { if (down && (code === 'Space' || code === 'Enter')) drop(); },
      update(dt) {
        const k = api.held;
        if (state === 'aim') {
          const v = dt * 0.75;
          if (k.has('ArrowLeft') || k.has('KeyA')) claw.x -= v;
          if (k.has('ArrowRight') || k.has('KeyD')) claw.x += v;
          if (k.has('ArrowUp') || k.has('KeyW')) claw.z += v;
          if (k.has('ArrowDown') || k.has('KeyS')) claw.z -= v;
          claw.x = clamp(claw.x, -0.95, 0.95);
          claw.z = clamp(claw.z, 0, 1);
          claw.y = lerp(claw.y, 1, dt * 6);
          timer -= dt;
          if (timer <= 0) drop();
        } else if (state === 'down') {
          claw.y -= dt * 0.85;
          if (claw.y <= 0.14) { claw.y = 0.14; state = 'close'; t = 0; grab(); }
        } else if (state === 'close') {
          t += dt;
          open = clamp(1 - t * 2.5, held ? 0.35 : 0, 1);
          if (t > 0.6) state = 'up';
        } else if (state === 'up') {
          claw.y += dt * 0.7;
          if (claw.y >= 1) { claw.y = 1; state = 'carry'; t = 0; from = { x: claw.x, z: claw.z }; }
        } else if (state === 'carry') {
          t += dt / 1.5;
          claw.x = lerp(from.x, CHUTE.x, clamp(t, 0, 1));
          claw.z = lerp(from.z, CHUTE.z, clamp(t, 0, 1));
          if (held && slipAt !== null && t > slipAt) {
            held.vy = 0;
            held.falling = true;
            held = null;
            open = 1;
            sfx('lose');
            fx.float('Oh no, it slipped.', 400, 200, '#ff9ad2', 30);
            fx.shake(5);
          }
          if (t >= 1) {
            state = 'release';
            t = 0;
            open = 1;
            if (held) { held.falling = true; held.vy = 0; held.toChute = true; }
          }
        } else if (state === 'release') {
          t += dt;
          if (t > 1.1) next();
        }
        if (held && !held.falling) {
          held.x = claw.x;
          held.z = claw.z;
          held.y = claw.y - 0.12;
          held.rot = Math.sin(api.t * 7) * (1 - grip) * 0.45;
        }
        for (let i = pile.length - 1; i >= 0; i--) {
          const p = pile[i];
          if (!p.falling) continue;
          p.vy += 2.6 * dt;
          p.y -= p.vy * dt;
          if (p.y <= (p.toChute ? -0.2 : 0)) {
            p.y = 0;
            p.falling = false;
            if (p.toChute) {
              won = p;
              pile.splice(i, 1);
              held = null;
              sfx('win');
              const pt = project(CHUTE.x, 0, CHUTE.z);
              fx.burst(pt.x, pt.y, p.color, 40, { shape: 'heart' });
              fx.shake(8);
            } else sfx('click');
          }
        }
      },
      draw(g) {
        backdrop(g, api.t, '#14052e', '#3a0f52');
        const quad = (pts, fill) => {
          g.beginPath();
          pts.forEach(([x, y, z], i) => { const p = project(x, y, z); g[i ? 'lineTo' : 'moveTo'](p.x, p.y); });
          g.closePath();
          if (fill) { g.fillStyle = fill; g.fill(); }
        };
        quad([[-1.08, 0, 1.05], [1.08, 0, 1.05], [1.08, 1.12, 1.05], [-1.08, 1.12, 1.05]], '#26104a');
        quad([[-1.08, 0, -0.05], [1.08, 0, -0.05], [1.08, 0, 1.05], [-1.08, 0, 1.05]], '#4a1b6a');
        for (let i = 0; i < 18; i++) {
          const p = project(-0.95 + (i % 6) * 0.38, 0.25 + Math.floor(i / 6) * 0.3, 1.05);
          g.fillStyle = `rgba(255,79,180,${0.18 + 0.12 * Math.sin(api.t * 2 + i)})`;
          heartPath(g, p.x, p.y, 12); g.fill();
        }
        // chute
        quad([[CHUTE.x - 0.2, 0.002, CHUTE.z - 0.13], [CHUTE.x + 0.2, 0.002, CHUTE.z - 0.13], [CHUTE.x + 0.2, 0.002, CHUTE.z + 0.15], [CHUTE.x - 0.2, 0.002, CHUTE.z + 0.15]], '#0b0316');
        g.strokeStyle = '#ffcf5a'; g.lineWidth = 3; g.stroke();
        // shadow
        const sh = project(claw.x, 0, claw.z);
        g.fillStyle = 'rgba(0,0,0,.45)';
        g.beginPath(); g.ellipse(sh.x, sh.y, 34 * sh.s, 11 * sh.s, 0, 0, 7); g.fill();
        g.strokeStyle = '#69f0ff'; g.lineWidth = 2;
        g.beginPath(); g.ellipse(sh.x, sh.y, 14 * sh.s, 5 * sh.s, 0, 0, 7); g.stroke();
        for (const p of [...pile].sort((a, b) => b.z - a.z)) {
          const pt = project(p.x, p.y, p.z);
          const size = 82 * pt.s;
          g.save();
          g.translate(pt.x, pt.y - size * 0.4);
          g.rotate(p.rot);
          drawItem(g, p, 0, 0, size);
          g.restore();
        }
        // rail, cable and claw
        const rail = project(claw.x, 1.12, claw.z);
        const head = project(claw.x, claw.y, claw.z);
        g.strokeStyle = '#8a86b0'; g.lineWidth = 7;
        const r0 = project(-1.08, 1.12, claw.z);
        const r1 = project(1.08, 1.12, claw.z);
        g.beginPath(); g.moveTo(r0.x, r0.y); g.lineTo(r1.x, r1.y); g.stroke();
        g.lineWidth = 3; g.strokeStyle = '#cfd0e8';
        g.beginPath(); g.moveTo(rail.x, rail.y); g.lineTo(head.x, head.y - 44 * head.s); g.stroke();
        g.save();
        g.translate(head.x, head.y - 40 * head.s);
        g.scale(head.s, head.s);
        g.fillStyle = '#cfd0e8';
        g.beginPath(); g.arc(0, 0, 13, 0, 7); g.fill();
        g.strokeStyle = '#cfd0e8'; g.lineWidth = 6; g.lineCap = 'round';
        for (const side of [-1, 1]) {
          g.beginPath(); g.moveTo(side * 6, 6); g.lineTo(side * (18 + open * 22), 26); g.lineTo(side * (6 + open * 22), 50); g.stroke();
        }
        g.beginPath(); g.moveTo(0, 10); g.lineTo(0, 38); g.stroke();
        g.restore();
        // glass frame
        quad([[-1.08, 0, -0.05], [1.08, 0, -0.05], [1.08, 1.12, -0.05], [-1.08, 1.12, -0.05]]);
        g.strokeStyle = '#ff4fb4'; g.lineWidth = 6; g.shadowColor = '#ff4fb4'; g.shadowBlur = 16; g.stroke(); g.shadowBlur = 0;
        // drop button
        g.fillStyle = state === 'aim' ? '#ff2e9e' : '#6a3a60';
        g.beginPath(); g.arc(BUTTON.x, BUTTON.y, BUTTON.r, 0, 7); g.fill();
        glowText(g, 'DROP', BUTTON.x, BUTTON.y, { size: 18, italic: false, color: '#fff' });
        glowText(g, `Drops left ${drops}`, 24, 30, { align: 'left', size: 22 });
        glowText(g, state === 'aim' ? `${Math.ceil(timer)}s` : '', 776, 30, { align: 'right', size: 26, color: timer < 5 ? '#ff6a8a' : '#fff0c8' });
      },
    };
  },
};
