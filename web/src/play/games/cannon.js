// Broadside of Roses: angle and power, a shifting wind, floating targets on the lagoon.
import { W, H, backdrop, glowText } from '../arcade.js';
import { clamp, rand } from '../common.js';
import { heartPath, starPath } from '../art.js';

const SEA = 420;
const GRAVITY = 520;
const MOUTH = { x: 96, y: 372 };

export default {
  id: 'cannon',
  title: 'Broadside of Roses',
  howto: 'Aim with the mouse. HOLD to charge, RELEASE to fire (or W/S to aim and Space). Seven rose shells. Barrels 15, balloons 25, the golden swan 60. Hits in a row score a bonus. Watch the wind.',
  howtoTouch: 'Touch to aim. HOLD to charge, LET GO to fire. Seven rose shells. Barrels 15, balloons 25, the golden swan 60. Hits in a row score a bonus. Watch the wind.',
  prizes: [
    { id: 'prize_rose', name: 'Cannon Rose', icon: '🌹', desc: 'A soft fabric rose from the cannon.' },
    { id: 'prize_toy_spyglass', name: 'Brass Spyglass Charm', icon: '🔭', desc: 'A tiny brass spyglass on a chain.' },
    { id: 'prize_plush_pirate', name: 'Mini Misty Plush', icon: '🧸', desc: 'A small plush Captain Misty.', color: '#2fc4c9' },
  ],
  create(api) {
    const { fx, sfx } = api;
    let angle = 0.7;
    let power = 0;
    let phase = 0;
    let charging = false;
    let shells = 7;
    let score = 0;
    let chain = 0;
    let hits = 0;
    let wind = rand(-70, 70);
    let ball = null;
    let recoil = 0;
    let over = false;
    const trail = [];
    const splashes = [];

    const make = (type) => {
      if (type === 'balloon') return { type, x: rand(330, 740), y: rand(130, 270), r: 24, pts: 25, v: rand(-18, 18), ph: rand(0, 7), color: ['#ff4fb4', '#b06bff', '#ffcf5a'][Math.floor(rand(0, 3))] };
      if (type === 'swan') return { type, x: 730, y: SEA - 22, r: 19, pts: 60, v: -26, ph: 0, color: '#ffcf5a' };
      return { type, x: rand(280, 740), y: SEA - 8, r: 25, pts: 15, v: rand(-22, 22), ph: rand(0, 7), color: '#a8652c' };
    };
    const targets = [make('barrel'), make('barrel'), make('barrel'), make('balloon'), make('balloon'), make('swan')];

    const speed = () => 240 + power * 520;
    function fire() {
      charging = false;
      if (ball || shells <= 0) return;
      shells--;
      const s = speed();
      ball = { x: MOUTH.x, y: MOUTH.y, vx: Math.cos(angle) * s, vy: -Math.sin(angle) * s, hit: false };
      trail.length = 0;
      recoil = 1;
      fx.shake(7);
      fx.burst(MOUTH.x + Math.cos(angle) * 30, MOUTH.y - Math.sin(angle) * 30, '#ffd9ee', 20, { speed: 140, gravity: 40, size: 7 });
      sfx('launch');
    }

    function end() {
      const wasHit = ball.hit;
      ball = null;
      if (!wasHit) chain = 0;
      wind = rand(-90, 90);
      if (shells <= 0 && !over) {
        over = true;
        api.finish({
          score, tier: score >= 150 ? 3 : score >= 90 ? 2 : score >= 40 ? 1 : 0, glimmers: Math.floor(score / 18),
          text: hits ? `${hits} targets hit.` : 'No hits this time. Try again.',
        });
      }
    }

    function charge(down) {
      if (down && !ball && shells > 0 && !charging) { charging = true; phase = 0; }
      else if (!down && charging) fire();
    }

    return {
      move(p) { angle = clamp(Math.atan2(MOUTH.y - p.y, Math.max(20, p.x - MOUTH.x)), 0.08, 1.4); },
      down(p) { this.move(p); charge(true); },
      up() { charge(false); },
      key(code, down) { if (code === 'Space') charge(down); },
      update(dt) {
        if (api.held.has('KeyW') || api.held.has('ArrowUp')) angle = clamp(angle + dt * 0.8, 0.08, 1.4);
        if (api.held.has('KeyS') || api.held.has('ArrowDown')) angle = clamp(angle - dt * 0.8, 0.08, 1.4);
        if (charging) { phase += dt * 0.75; power = 1 - Math.abs((phase % 2) - 1); }
        recoil = Math.max(0, recoil - dt * 4);
        for (const t of targets) {
          t.x += t.v * dt;
          t.ph += dt * 2;
          if (t.x < 270 || t.x > 760) { t.v *= -1; t.x = clamp(t.x, 270, 760); }
        }
        for (let i = splashes.length - 1; i >= 0; i--) { splashes[i].t += dt; if (splashes[i].t > 1) splashes.splice(i, 1); }
        if (!ball) return;
        // small substeps so fast shells cannot skip a target
        for (let n = 0; n < 4 && ball; n++) {
          const s = dt / 4;
          ball.vy += GRAVITY * s;
          ball.vx += wind * s;
          ball.x += ball.vx * s;
          ball.y += ball.vy * s;
          for (let i = 0; i < targets.length; i++) {
            const t = targets[i];
            const ty = t.y + Math.sin(t.ph) * (t.type === 'balloon' ? 8 : 3);
            if (Math.hypot(ball.x - t.x, ball.y - ty) > t.r + 9) continue;
            chain++;
            hits++;
            const pts = t.pts + (chain - 1) * 10;
            score += pts;
            ball.hit = true;
            fx.burst(t.x, ty, '#ff3d6e', 26, { shape: 'heart', speed: 220 });
            fx.burst(t.x, ty, t.color, 18, { shape: 'rect', speed: 260 });
            fx.float(chain > 1 ? `+${pts}  x${chain}!` : `+${pts}`, t.x, ty - 24, '#ffcf5a', 30);
            fx.shake(t.type === 'swan' ? 14 : 7);
            sfx('firework_burst', { volume: 0.5 });
            if (t.type === 'swan') sfx('cheer');
            targets[i] = make(t.type);
          }
          if (ball.y > SEA + 4 && ball.vy > 0) {
            splashes.push({ x: ball.x, t: 0 });
            fx.burst(ball.x, SEA, '#bfeaff', 24, { speed: 190 });
            sfx('splash');
            end();
          } else if (ball.x > W + 60 || ball.x < -60) end();
        }
        if (ball) { trail.push([ball.x, ball.y]); if (trail.length > 22) trail.shift(); }
      },
      draw(g) {
        backdrop(g, api.t, '#10103c', '#7a2a6a');
        g.fillStyle = '#fff0c8';
        g.shadowColor = '#ffd9a0'; g.shadowBlur = 40;
        g.beginPath(); g.arc(640, 90, 30, 0, 7); g.fill();
        g.shadowBlur = 0;
        // distant ship
        g.fillStyle = '#2a0e36';
        g.beginPath(); g.moveTo(520, 370); g.lineTo(660, 370); g.lineTo(640, 402); g.lineTo(540, 402); g.closePath(); g.fill();
        g.fillRect(588, 280, 4, 92);
        g.beginPath(); g.moveTo(594, 290); g.quadraticCurveTo(650, 320, 594, 358); g.closePath(); g.fill();
        // sea
        const sea = g.createLinearGradient(0, SEA - 20, 0, H);
        sea.addColorStop(0, '#1bb4c4'); sea.addColorStop(1, '#0b2f5c');
        g.fillStyle = sea;
        g.beginPath(); g.moveTo(0, H);
        for (let x = 0; x <= W; x += 20) g.lineTo(x, SEA + Math.sin(x * 0.04 + api.t * 2.4) * 5);
        g.lineTo(W, H); g.closePath(); g.fill();
        for (const t of targets) {
          const y = t.y + Math.sin(t.ph) * (t.type === 'balloon' ? 8 : 3);
          g.save();
          g.translate(t.x, y);
          if (t.type === 'balloon') {
            g.strokeStyle = '#eee'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(0, 20); g.quadraticCurveTo(-8, 38, 3, 55); g.stroke();
            g.shadowColor = t.color; g.shadowBlur = 14; g.fillStyle = t.color; heartPath(g, 0, 0, 27); g.fill();
          } else if (t.type === 'swan') {
            g.scale(Math.sign(t.v) || 1, 1);
            g.shadowColor = '#ffcf5a'; g.shadowBlur = 20; g.fillStyle = '#ffcf5a'; g.strokeStyle = '#ffcf5a'; g.lineWidth = 8; g.lineCap = 'round';
            g.beginPath(); g.ellipse(0, 8, 24, 13, 0, 0, 7); g.fill();
            g.beginPath(); g.moveTo(15, 4); g.bezierCurveTo(32, -10, 2, -22, 18, -30); g.stroke();
            g.beginPath(); g.arc(21, -30, 7, 0, 7); g.fill();
          } else {
            g.rotate(Math.sin(t.ph) * 0.15);
            g.fillStyle = '#a8652c'; g.beginPath(); g.roundRect(-21, -26, 42, 46, 11); g.fill();
            g.fillStyle = '#e6b455'; g.fillRect(-22, -17, 44, 5); g.fillRect(-22, 6, 44, 5);
            g.fillStyle = '#fff'; starPath(g, 0, -3, 8); g.fill();
          }
          g.restore();
        }
        for (const s of splashes) {
          g.strokeStyle = `rgba(220,250,255,${1 - s.t})`; g.lineWidth = 3;
          g.beginPath(); g.ellipse(s.x, SEA + 4, 10 + s.t * 60, 3 + s.t * 12, 0, 0, 7); g.stroke();
        }
        // deck and cannon
        g.fillStyle = '#35221c'; g.fillRect(0, 398, 180, 114);
        g.fillStyle = '#e6b455'; g.fillRect(0, 398, 180, 6);
        g.save();
        g.translate(MOUTH.x, MOUTH.y);
        g.rotate(-angle);
        g.translate(-recoil * 16, 0);
        g.fillStyle = '#2b2036'; g.beginPath(); g.roundRect(-44, -18, 84, 36, 14); g.fill();
        g.fillStyle = '#e6b455'; g.fillRect(30, -22, 12, 44); g.fillRect(-22, -20, 8, 40);
        g.restore();
        g.fillStyle = '#8d1530'; g.beginPath(); g.arc(MOUTH.x - 6, MOUTH.y + 18, 22, 0, 7); g.fill();
        g.strokeStyle = '#e6b455'; g.lineWidth = 4; g.stroke();
        // short trajectory hint
        if (!ball && shells > 0) {
          const s = charging ? speed() : 420;
          for (let i = 1; i <= 8; i++) {
            const tt = i * 0.055;
            g.fillStyle = `rgba(255,240,200,${0.8 - i * 0.08})`;
            g.beginPath();
            g.arc(MOUTH.x + Math.cos(angle) * s * tt + wind * tt * tt / 2, MOUTH.y - Math.sin(angle) * s * tt + GRAVITY * tt * tt / 2, 3, 0, 7);
            g.fill();
          }
        }
        if (ball) {
          trail.forEach(([x, y], i) => { g.fillStyle = `rgba(255,90,160,${i / 30})`; g.beginPath(); g.arc(x, y, 2 + i / 5, 0, 7); g.fill(); });
          g.fillStyle = '#ff2e6e'; g.beginPath(); g.arc(ball.x, ball.y, 10, 0, 7); g.fill();
          g.strokeStyle = '#ffd1ea'; g.lineWidth = 2; g.beginPath(); g.arc(ball.x, ball.y, 5, 0, 4.5); g.stroke();
        }
        g.fillStyle = 'rgba(10,2,20,.65)'; g.fillRect(20, 440, 150, 20);
        g.fillStyle = '#ff4fb4'; g.fillRect(20, 440, 150 * (charging ? power : 0), 20);
        glowText(g, 'charge', 95, 478, { size: 15 });
        glowText(g, `Shells ${'●'.repeat(Math.max(0, shells))}`, 24, 30, { align: 'left', size: 21 });
        glowText(g, `Score ${score}`, 776, 30, { align: 'right', size: 24 });
        const arrows = Math.ceil(Math.abs(wind) / 30);
        glowText(g, `wind ${(wind > 0 ? '▶' : '◀').repeat(arrows)}`, 400, 30, { size: 19, color: '#bfeaff' });
      },
    };
  },
};
