// High striker: wind up (hold/release), then strike as the closing ring meets the gold ring.
import { backdrop, glowText } from '../arcade.js';
import { clamp, lerp } from '../common.js';

const BASE = 440;
const TOP = 80;
const PAD = { x: 330, y: 462 };
const TARGET = 42;
const RANKS = [[0, 'Tap'], [0.4, 'Not Bad'], [0.6, 'Strong'], [0.75, 'Crowd Favourite'], [0.88, 'Knight-Consort'], [0.95, 'FULL BELL']];

export default {
  id: 'highstriker',
  title: 'The Swooning Bell',
  howto: 'HOLD to lift the mallet, RELEASE near full power. A pink ring closes on the pad: CLICK (or Space) the moment it meets the gold ring. Three swings. Timing beats strength.',
  howtoTouch: 'HOLD to lift the mallet, LET GO near full power. A pink ring closes on the pad: TAP the moment it meets the gold ring. Three swings. Timing beats strength.',
  prizes: [
    { id: 'prize_glow_mallet', name: 'Pocket Glow Mallet', icon: '🔨', desc: 'A little glowing mallet that squeaks.' },
    { id: 'prize_bell_charm', name: 'Little Bell Charm', icon: '🔔', desc: 'A tiny gold bell that rings when you shake it.' },
    { id: 'prize_plush_knight', name: 'Mini Valentine Plush', icon: '🧸', desc: 'A small plush Dame Valentine.', color: '#f0c848' },
  ],
  create(api) {
    const { fx, sfx } = api;
    let swings = 3;
    let best = 0;
    let state = 'ready'; // ready | wind | strike | fly | rest
    let phase = 0;
    let power = 0;
    let ring = 0;
    let quality = 0;
    let t = 0;
    let puck = 0;
    let puckV = 0;
    let peak = 0;
    let belled = 0;

    function press() {
      if (state === 'ready') { state = 'wind'; phase = 0; sfx('click'); }
      else if (state === 'strike') strike();
    }
    function release() {
      if (state !== 'wind') return;
      state = 'strike';
      ring = 150;
      sfx('drumroll', { volume: 0.5 });
    }
    function strike(missed = false) {
      const acc = missed ? 0 : clamp(1 - Math.max(0, Math.abs(ring - TARGET) - 5) / 55, 0, 1);
      quality = clamp(power * 0.45 + acc * 0.55, 0.05, 1) * (acc > 0.2 ? 1 : 0.6);
      peak = quality >= 0.95 ? 1 : quality * 0.97;
      state = 'fly';
      puck = 0;
      puckV = Math.sqrt(2 * 2.2 * peak);
      fx.shake(4 + quality * 12);
      fx.burst(PAD.x, PAD.y, '#ffcf5a', Math.round(10 + quality * 30), { speed: 260 });
      fx.float(acc > 0.9 ? 'DEAD ON' : acc > 0.6 ? 'QUITE CLOSE' : acc > 0.2 ? 'BIT WIDE' : 'MISSED', PAD.x + 130, 420, '#ff9ad2');
      sfx('launch');
    }

    function land() {
      state = 'rest';
      t = 0;
      swings--;
      best = Math.max(best, quality);
      const rank = [...RANKS].reverse().find(([v]) => quality >= v)[1];
      fx.float(rank, 560, 250, '#fff0c8', 38);
      if (quality >= 0.95) {
        belled = 1.6;
        sfx('bell');
        sfx('cheer');
        fx.confetti(110);
        fx.shake(18);
      } else sfx('whoosh');
    }

    return {
      down: press,
      up: release,
      key(code, down) {
        if (code !== 'Space') return;
        if (down) press(); else release();
      },
      update(dt) {
        belled = Math.max(0, belled - dt);
        if (state === 'wind') { phase += dt * 1.15; const k = 1 - Math.abs((phase % 2) - 1); power = k * k * (3 - 2 * k); }
        if (state === 'strike') {
          ring -= dt * (95 + (3 - swings) * 25);
          if (ring < 8) strike(true);
        }
        if (state === 'fly') {
          puckV -= 2.2 * dt;
          puck += puckV * dt;
          if (puckV <= 0 || puck >= 1) { puck = Math.min(puck, 1); land(); }
        }
        if (state === 'rest') {
          t += dt;
          if (t > 0.6) puck = Math.max(0, puck - dt * 1.4);
          if (t > 1.5) {
            if (swings > 0) { state = 'ready'; power = 0; puck = 0; }
            else {
              state = 'done';
              const score = Math.round(best * 1000);
              api.finish({
                score, delay: 300,
                tier: best >= 0.95 ? 3 : best >= 0.8 ? 2 : best >= 0.62 ? 1 : 0,
                glimmers: best >= 0.95 ? 12 : Math.floor(best * 5),
                text: best >= 0.95 ? 'You rang the bell!' : 'Your best swing.',
              });
            }
          }
        }
      },
      draw(g) {
        backdrop(g, api.t, '#190a33', '#4a1550');
        // tower
        g.fillStyle = '#3a1233';
        g.fillRect(372, TOP, 56, BASE - TOP);
        g.strokeStyle = '#e6b455';
        g.lineWidth = 4;
        g.strokeRect(372, TOP, 56, BASE - TOP);
        g.fillStyle = '#0d0418';
        g.fillRect(395, TOP + 4, 10, BASE - TOP - 8);
        RANKS.forEach(([v, name], i) => {
          const y = lerp(BASE - 14, TOP + 14, v);
          const lit = puck >= v - 0.03 && state !== 'ready';
          glowText(g, name, 444, y, { align: 'left', size: i === 5 ? 24 : 17, color: lit ? '#fff' : '#b89bc8', glow: lit ? '#ffcf5a' : 'transparent' });
          g.fillStyle = lit ? '#ffcf5a' : '#7a4a80';
          g.fillRect(428, y - 1, 10, 3);
        });
        for (let i = 0; i < 16; i++) {
          const on = (i / 16) < puck;
          g.fillStyle = on ? '#ff4fb4' : '#5a2a55';
          g.beginPath(); g.arc(382, BASE - 12 - i * 22, 4, 0, 7); g.arc(418, BASE - 12 - i * 22, 4, 0, 7); g.fill();
        }
        // bell
        g.save();
        g.translate(400, TOP - 28);
        g.rotate(Math.sin(api.t * 34) * 0.4 * Math.min(1, belled));
        g.shadowColor = '#ffcf5a'; g.shadowBlur = belled ? 40 : 10;
        g.fillStyle = '#e6b455';
        g.beginPath(); g.moveTo(-30, 22); g.quadraticCurveTo(-24, -28, 0, -28); g.quadraticCurveTo(24, -28, 30, 22); g.closePath(); g.fill();
        g.beginPath(); g.arc(0, 27, 7, 0, 7); g.fill();
        g.restore();
        // puck
        const py = lerp(BASE - 10, TOP + 8, clamp(puck, 0, 1));
        g.save(); g.shadowColor = '#69f0ff'; g.shadowBlur = 18; g.fillStyle = '#c9f7ff'; g.fillRect(378, py - 6, 44, 12); g.restore();
        // pad
        g.fillStyle = '#e6b455';
        g.fillRect(PAD.x - 52, PAD.y, 104, 14);
        g.fillStyle = '#8d1530';
        g.fillRect(PAD.x - 40, PAD.y - 12, 80, 13);
        g.strokeStyle = '#e6b455'; g.lineWidth = 3;
        g.beginPath(); g.moveTo(PAD.x + 52, PAD.y + 8); g.lineTo(384, BASE + 6); g.stroke();
        if (state === 'strike') {
          g.lineWidth = 6; g.strokeStyle = '#ffcf5a';
          g.beginPath(); g.arc(PAD.x, PAD.y - 6, TARGET, 0, 7); g.stroke();
          g.lineWidth = 4; g.strokeStyle = '#ff4fb4';
          g.beginPath(); g.arc(PAD.x, PAD.y - 6, Math.max(0, ring), 0, 7); g.stroke();
        }
        // mallet
        const ang = state === 'ready' ? -0.5 : state === 'wind' ? -0.5 - power * 1.9 : state === 'strike' ? lerp(0.95, -2.4, clamp((ring - TARGET) / 108, 0, 1)) : 0.95;
        g.save();
        g.translate(200, 380);
        g.rotate(ang);
        g.fillStyle = '#6b4430'; g.fillRect(0, -7, 130, 14);
        g.fillStyle = '#d2457f'; g.fillRect(112, -36, 44, 72);
        g.fillStyle = '#e6b455'; g.fillRect(112, -36, 44, 9); g.fillRect(112, 27, 44, 9);
        g.restore();
        // power meter
        g.fillStyle = 'rgba(10,2,20,.65)'; g.fillRect(36, 140, 28, 300);
        g.fillStyle = power > 0.92 ? '#ffcf5a' : '#ff4fb4';
        g.fillRect(36, 440 - power * 300, 28, power * 300);
        g.fillStyle = '#ffcf5a'; g.fillRect(30, 440 - 0.92 * 300, 40, 2);
        glowText(g, 'power', 50, 460, { size: 15 });
        glowText(g, `Swings ${'🔨'.repeat(Math.max(0, swings))}`, 24, 34, { align: 'left', size: 22 });
        glowText(g, `Best ${Math.round(best * 1000)}`, 776, 34, { align: 'right', size: 22 });
        const hint = { ready: 'HOLD to wind the mallet', wind: 'RELEASE near full power', strike: 'NOW: CLICK as the rings meet.', fly: '', rest: '', done: '' }[state];
        glowText(g, hint, 640, 470, { size: 20 });
      },
    };
  },
};
