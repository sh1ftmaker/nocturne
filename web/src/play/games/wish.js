// Fountain of Small Oaths: choose a wish, then sling a glimmer up into the Promise.
import { backdrop, glowText } from '../arcade.js';
import { clamp, pick, rand } from '../common.js';
import { starPath } from '../art.js';

const GRAVITY = 620;
const START = { x: 400, y: 450 };

const WISHES = [
  { id: 'love', label: 'Romance, if you dare', fortunes: ['Someone saved you the last dance. Noted in gold.', 'A glove will be offered. Take it, or just admire the stitching.', 'Tonight your compliment lands where you aimed it.'] },
  { id: 'luck', label: 'Bright fortune', fortunes: ['The next ring has plans for that bottle.', 'A swan is drifting your way, smug.', 'Your glimmers return with friends. Show-offs.'] },
  { id: 'courage', label: 'Bold courage', fortunes: ['Ask. Yes or no, the room applauds.', 'The front row is closer than the lights admit.', 'By the waterfall, the shy sentence finally gets said.'] },
  { id: 'surprise', label: 'A bright ambush', fortunes: ['Look up when the next bell rings.', 'Return a kind fortune. It shows off better.', 'Still the sun in the royal box. Still you, somehow.'] },
];

export default {
  id: 'wish',
  title: 'Fountain of Small Oaths',
  howto: 'Pick a wish. DRAG back from the coin and release to flick it, slingshot style. Higher basin, sweeter blessing. The Promise\'s open hands are the sweetest catch of all.',
  prizes: [
    { id: 'prize_wet_penny', name: 'Wet-Gold Penny', icon: '🪙', desc: 'Kept a wish warm. Devoted.' },
    { id: 'prize_wisteria_charm', name: 'Wisteria Petal Charm', icon: '🌸', desc: 'Pressed in violet glass. Proud.' },
    { id: 'prize_promise_feather', name: "The Promise's Feather", icon: '🪶', desc: 'A single gold feather. Rare, and it knows.', art: 'star' },
  ],
  create(api) {
    const { fx, sfx } = api;
    let wish = null;
    let drag = null;
    let coin = null;
    let result = null;
    let spin = 0;
    const ripples = [];
    const handsX = () => 400 + Math.sin(api.t * 1.1) * 46;
    const targets = () => [
      { name: 'hands', x: handsX(), y: 112, w: 24, tier: 3, glim: 15 },
      { name: 'higher bowl', x: 400, y: 214, w: 56, tier: 2, glim: 6 },
      { name: 'midmost bowl', x: 400, y: 300, w: 112, tier: 1, glim: 2 },
      { name: 'vast basin', x: 400, y: 388, w: 250, tier: 0, glim: 0 },
    ];

    const velocity = (p) => ({ vx: clamp((START.x - p.x) * 5, -520, 520), vy: clamp((START.y - p.y) * 7.2, -780, 0) });

    const choices = WISHES.map((w, i) => ({ ...w, x: 150 + (i % 2) * 500, y: 190 + Math.floor(i / 2) * 90 }));

    function land(target) {
      const hitY = target ? target.y : 470;
      if (target) {
        sfx('splash');
        sfx(target.tier ? 'magic' : 'coin');
        ripples.push({ x: coin.x, y: hitY, t: 0 });
        fx.burst(coin.x, hitY, '#ffcf5a', 14 + target.tier * 14, { shape: target.tier ? 'star' : 'dot' });
        fx.burst(coin.x, hitY, '#bfeaff', 18, { speed: 140 });
        if (target.tier >= 2) fx.shake(target.tier * 4);
        const fortune = pick(wish.fortunes);
        fx.float(target.name === 'hands' ? 'THE PROMISE CAUGHT IT!' : `Into the ${target.name}. Yes.`, 400, 150, '#ffcf5a', 30);
        result = { fortune, target };
        api.finish({
          score: [10, 25, 50, 100][target.tier], tier: target.tier, glimmers: target.glim, delay: 1500,
          title: 'The Promise hears you now.', text: `"${fortune}"`, scoreLabel: 'Bright blessing',
        });
      } else {
        sfx('click');
        api.ctx.wallet.earn(api.price);
        api.finish({ score: 0, tier: 0, delay: 900, title: 'Rolled back, unspent.', text: 'Cobbles gave the glimmer back. Wishes can still be changed.', scoreLabel: 'Bright blessing' });
      }
      coin = null;
    }

    return {
      down(p) {
        if (!wish) {
          const c = choices.find((w) => Math.abs(p.x - w.x) < 125 && Math.abs(p.y - w.y) < 30);
          if (c) { wish = c; sfx('magic'); }
          return;
        }
        if (!coin && !result) drag = p;
      },
      move(p) { if (drag) drag = p; },
      up(p) {
        if (!drag) return;
        drag = null;
        const v = velocity(p);
        if (v.vy > -150) return;
        coin = { ...START, vx: v.vx + rand(-6, 6), vy: v.vy };
        sfx('whoosh');
      },
      update(dt) {
        spin += dt * 14;
        for (let i = ripples.length - 1; i >= 0; i--) { ripples[i].t += dt; if (ripples[i].t > 1.4) ripples.splice(i, 1); }
        if (!coin) return;
        for (let n = 0; n < 4 && coin; n++) {
          const s = dt / 4;
          const py = coin.y;
          coin.vy += GRAVITY * s;
          coin.x += coin.vx * s;
          coin.y += coin.vy * s;
          if (coin.vy > 0) {
            const hit = targets().find((t) => py <= t.y && coin.y >= t.y && Math.abs(coin.x - t.x) <= t.w);
            if (hit) land(hit);
            else if (coin.y > 480 || coin.x < -20 || coin.x > 820) land(null);
          }
        }
      },
      draw(g) {
        backdrop(g, api.t, '#160a3c', '#4c1b60');
        const gold = '#e6b455';
        const bowl = (y, w, d) => {
          g.fillStyle = '#d8c7d6';
          g.beginPath(); g.moveTo(400 - w, y); g.quadraticCurveTo(400, y + d * 2, 400 + w, y); g.closePath(); g.fill();
          g.fillStyle = '#18b4c8';
          g.beginPath(); g.ellipse(400, y, w, 9, 0, 0, 7); g.fill();
          g.strokeStyle = gold; g.lineWidth = 3; g.stroke();
        };
        g.fillStyle = '#c4b0c8';
        g.fillRect(386, 214, 28, 200);
        bowl(388, 250, 38);
        bowl(300, 112, 26);
        bowl(214, 56, 20);
        // water curtains
        g.strokeStyle = 'rgba(190,235,255,.6)'; g.lineWidth = 2;
        for (const [y, w, drop] of [[214, 54, 82], [300, 108, 84]]) {
          for (const side of [-1, 1]) for (let i = 0; i < 3; i++) {
            g.setLineDash([8, 7]); g.lineDashOffset = -api.t * 60 - i * 5;
            g.beginPath(); g.moveTo(400 + side * (w - i * 7), y + 4); g.quadraticCurveTo(400 + side * (w + 20 - i * 4), y + 20, 400 + side * (w + 16 - i * 8), y + drop); g.stroke();
          }
        }
        g.setLineDash([]);
        // the Promise: winged gold figure with open hands that sway
        const hx = handsX();
        g.save();
        g.shadowColor = '#ffcf5a'; g.shadowBlur = 20; g.fillStyle = gold; g.strokeStyle = gold;
        for (const side of [-1, 1]) {
          g.beginPath(); g.moveTo(400, 160);
          g.quadraticCurveTo(400 + side * 70, 70 + Math.sin(api.t * 2) * 5, 400 + side * 108, 96);
          g.quadraticCurveTo(400 + side * 76, 120, 400 + side * 82, 146);
          g.quadraticCurveTo(400 + side * 52, 142, 400, 178); g.fill();
        }
        g.beginPath(); g.arc(400, 140, 12, 0, 7); g.fill();
        g.beginPath(); g.moveTo(392, 152); g.lineTo(408, 152); g.lineTo(420, 212); g.lineTo(380, 212); g.fill();
        g.lineWidth = 6; g.lineCap = 'round';
        g.beginPath(); g.moveTo(396, 156); g.quadraticCurveTo(hx - 34, 150, hx - 18, 114); g.moveTo(404, 156); g.quadraticCurveTo(hx + 34, 150, hx + 18, 114); g.stroke();
        g.beginPath(); g.arc(hx, 108, 22, 0.25, Math.PI - 0.25); g.stroke();
        g.restore();
        for (const r of ripples) {
          g.strokeStyle = `rgba(255,240,200,${1 - r.t / 1.4})`; g.lineWidth = 2;
          for (const k of [1, 0.6]) { g.beginPath(); g.ellipse(r.x, r.y, r.t * 60 * k, r.t * 14 * k, 0, 0, 7); g.stroke(); }
        }
        const drawCoin = (x, y, r) => {
          g.save(); g.translate(x, y); g.scale(Math.abs(Math.cos(spin * 0.5)) * 0.85 + 0.15, 1);
          g.shadowColor = '#ffcf5a'; g.shadowBlur = 16;
          g.fillStyle = '#ffcf5a'; g.beginPath(); g.arc(0, 0, r, 0, 7); g.fill();
          g.fillStyle = '#6a3fb0'; g.beginPath(); g.arc(0, 0, r * 0.65, 0, 7); g.fill();
          g.fillStyle = '#fff0c8'; starPath(g, 0, 0, r * 0.5); g.fill(); g.restore();
        };
        if (coin) drawCoin(coin.x, coin.y, 12);
        else if (wish && !result) {
          const at = drag || START;
          if (drag) {
            const v = velocity(drag);
            g.strokeStyle = '#ff4fb4'; g.lineWidth = 3; g.beginPath(); g.moveTo(START.x, START.y); g.lineTo(at.x, at.y); g.stroke();
            for (let i = 1; i < 11; i++) {
              const t = i * 0.065;
              g.fillStyle = `rgba(255,240,200,${0.8 - i * 0.065})`;
              g.beginPath(); g.arc(START.x + v.vx * t, START.y + v.vy * t + GRAVITY * t * t / 2, 3, 0, 7); g.fill();
            }
          }
          drawCoin(START.x, START.y, 17);
        }
        if (!wish) {
          g.fillStyle = 'rgba(14,4,26,.62)'; g.fillRect(0, 0, 800, 512);
          glowText(g, 'Speak your wish, then.', 400, 100, { size: 36 });
          for (const c of choices) {
            g.fillStyle = 'rgba(90,30,120,.9)'; g.strokeStyle = '#e6b455'; g.lineWidth = 1.5;
            g.beginPath(); g.roundRect(c.x - 125, c.y - 28, 250, 56, 28); g.fill(); g.stroke();
            glowText(g, c.label, c.x, c.y, { size: 22 });
          }
        } else {
          glowText(g, `Tonight you wished: ${wish.label.toLowerCase()}`, 400, 34, { size: 21 });
          glowText(g, result ? '' : coin ? '' : 'DRAG back from the coin, then let go, bravely', 400, 496, { size: 17, color: '#cbb8e0' });
        }
      },
    };
  },
};
