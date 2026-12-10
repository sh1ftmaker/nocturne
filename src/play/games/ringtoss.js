// Glynn's Ring Toss: aim with the mouse, hold to wind up, release to throw. Pseudo-3D booth.
import { W, backdrop, awning, glowText } from '../arcade.js';
import { clamp, lerp, pick, rand } from '../common.js';

const project = (x, y, z) => {
  const s = 1 / (1 + z * 0.8);
  return { x: W / 2 + x * 360 * s, y: 96 + (390 - y * 220) * s, s };
};

const NECK = 0.42;

export default {
  id: 'ringtoss',
  title: "Glynn's Ring Toss",
  howto: 'Move to aim. HOLD to wind up (the meter swings), RELEASE to throw. Three rings. Back row pays best; the golden bottle pays most. Mind the breeze; it gossips badly.',
  prizes: [
    { id: 'prize_star_ribbon', name: 'Paper Star Ribbon', icon: '🌟', desc: 'Tipped out of an unwise hat.' },
    { id: 'prize_mini_hat', name: 'Delyth Mini Hat', icon: '🎩', desc: 'Gold filigree, one thimble of nerve.' },
    { id: 'prize_plush_witch', name: 'Mini Delyth Plush', icon: '🧸', desc: 'Dry wit. Unfairly soft.', color: '#9a4fd0' },
  ],
  create(api) {
    const { fx, sfx } = api;
    const bottles = [];
    [[0.45, 4, 10, '#2f8f6a'], [0.72, 5, 20, '#7a3fb8'], [1.0, 4, 35, '#c0305c']].forEach(([z, n, pts, col], row) => {
      for (let i = 0; i < n; i++) bottles.push({ x: (i - (n - 1) / 2) * (row === 1 ? 0.3 : 0.34), z, pts, col, ringed: false, wob: 0 });
    });
    const gold = pick(bottles.filter((b) => b.z === 1));
    gold.pts = 60;
    gold.col = '#e6b455';

    let rings = 3;
    let score = 0;
    let hits = 0;
    let goldHit = false;
    let aim = 0;
    let charging = false;
    let phase = 0;
    let power = 0;
    let wind = rand(-0.08, 0.08);
    let flight = null;
    let quip = 'Bottles are waiting. Charm the gold one, if you have the nerve.';
    const landed = [];

    const sway = () => aim + Math.sin(api.t * 2.3) * 0.045 + Math.sin(api.t * 3.7) * 0.02;

    function throwRing() {
      charging = false;
      if (flight || rings <= 0) return;
      rings--;
      const x = sway() + wind;
      const z = 0.22 + power * 0.95;
      flight = { t: 0, dur: 0.85, x0: 0, x1: x, z1: z, state: 'air' };
      sfx('whoosh');
    }

    function arrive() {
      let best = null;
      let bd = 9;
      for (const b of bottles) {
        const d = Math.hypot(flight.x1 - b.x, (flight.z1 - b.z) * 0.9);
        if (d < bd && !b.ringed) { bd = d; best = b; }
      }
      const p = project(flight.x1, NECK, flight.z1);
      if (best && bd < 0.075) {
        best.ringed = true;
        best.wob = 1;
        score += best.pts;
        hits++;
        goldHit = goldHit || best === gold;
        const bp = project(best.x, NECK, best.z);
        fx.burst(bp.x, bp.y, '#ffcf5a', 30, { shape: 'star' });
        fx.float(`+${best.pts}`, bp.x, bp.y - 20, '#ffcf5a', 34);
        fx.shake(best === gold ? 12 : 5);
        sfx('ring_clink');
        sfx('bell');
        quip = best === gold ? 'Gold. I am undone in a professional capacity.' : pick(['Rude of that ring. The bottles are gloating. Once more.', 'Ringed. I am charmed, which I will deny in writing.', 'A clean toss. I have no clever note. Suspicious.']);
        done();
      } else if (best && bd < 0.16) {
        best.wob = 1;
        sfx('ring_clink');
        fx.float('So close, petal.', p.x, p.y - 20, '#ff9ad2');
        fx.shake(3);
        const dir = Math.sign(flight.x1 - best.x) || 1;
        flight = { state: 'bounce', t: 0, dur: 0.5, x0: flight.x1, x1: flight.x1 + dir * 0.18, z0: flight.z1, z1: flight.z1 - 0.12 };
        quip = pick(['Nearly. My favorite species of miss. Infuriating. Do continue.', 'The bottle blushed first. I only followed its lead.', 'Dreadful arc. Caramel is available. Mercy is not.']);
      } else {
        landed.push({ x: clamp(flight.x1, -1, 1), z: flight.z1 });
        fx.float('TIN CLATTER', p.x, p.y, '#cbb8e0', 22);
        sfx('click');
        quip = flight.z1 > 1.1 ? 'Clear over the back. Ambitious, doomed, oddly fetching.' : 'The table thanks you. Dryly.';
        done();
      }
    }

    function done() {
      flight = null;
      wind = rand(-0.1, 0.1);
      if (rings <= 0) {
        const tier = goldHit || score >= 70 ? 3 : score >= 35 ? 2 : hits ? 1 : 0;
        api.finish({
          score, tier, glimmers: Math.floor(score / 12),
          text: hits ? `${hits} of 3 ringed. Delyth tips that unwise brim.` : '"Rings come back. Pride may stay. Rhymes won\'t."',
        });
      }
    }

    function drawRing(g, x, y, z, tilt, color = '#ff4fb4') {
      const p = project(x, y, z);
      g.save();
      g.shadowColor = color;
      g.shadowBlur = 10;
      g.strokeStyle = color;
      g.lineWidth = 7 * p.s;
      g.beginPath();
      g.ellipse(p.x, p.y, 34 * p.s, (9 + Math.abs(tilt) * 10) * p.s, tilt * 0.3, 0, 7);
      g.stroke();
      g.restore();
    }

    function drawBottle(g, b) {
      const base = project(b.x, 0, b.z);
      const s = base.s;
      g.save();
      g.translate(base.x, base.y);
      g.rotate(Math.sin(api.t * 40) * 0.08 * b.wob);
      g.scale(s, s);
      if (b === gold) { g.shadowColor = '#ffcf5a'; g.shadowBlur = 18; }
      g.fillStyle = b.col;
      g.beginPath();
      g.moveTo(-22, 0);
      g.lineTo(-22, -44);
      g.quadraticCurveTo(-20, -60, -8, -66);
      g.lineTo(-7, -92);
      g.lineTo(7, -92);
      g.lineTo(8, -66);
      g.quadraticCurveTo(20, -60, 22, -44);
      g.lineTo(22, 0);
      g.closePath();
      g.fill();
      g.fillStyle = 'rgba(255,255,255,.35)';
      g.fillRect(-16, -42, 5, 36);
      g.fillStyle = '#fff0c8';
      g.fillRect(-9, -96, 18, 6);
      g.fillStyle = '#f4e6cc';
      g.fillRect(-16, -34, 32, 18);
      g.fillStyle = '#3a1650';
      g.font = '13px Georgia';
      g.textAlign = 'center';
      g.fillText(String(b.pts), 0, -21);
      g.restore();
    }

    return {
      move(p) { aim = clamp((p.x - W / 2) / 230, -0.9, 0.9); },
      down(p) { this.move(p); if (!flight && rings > 0) { charging = true; phase = 0; } },
      up() { if (charging) throwRing(); },
      key(code, down) {
        if (code !== 'Space') return;
        if (down && !flight && rings > 0) { charging = true; phase = 0; } else if (!down && charging) throwRing();
      },
      update(dt) {
        if (api.held.has('ArrowLeft') || api.held.has('KeyA')) aim = clamp(aim - dt * 0.8, -0.9, 0.9);
        if (api.held.has('ArrowRight') || api.held.has('KeyD')) aim = clamp(aim + dt * 0.8, -0.9, 0.9);
        if (charging) { phase += dt * 0.8; power = 1 - Math.abs((phase % 2) - 1); }
        for (const b of bottles) b.wob = Math.max(0, b.wob - dt * 2.5);
        if (flight) {
          flight.t += dt;
          if (flight.t >= flight.dur) {
            if (flight.state === 'air') arrive();
            else { landed.push({ x: clamp(flight.x1, -1, 1), z: flight.z1 }); done(); }
          }
        }
      },
      draw(g) {
        backdrop(g, api.t);
        // table
        const a = project(-1.15, 0, 0.3);
        const b = project(1.15, 0, 0.3);
        const c = project(1.15, 0, 1.2);
        const d = project(-1.15, 0, 1.2);
        g.fillStyle = '#4b1d3c';
        g.beginPath();
        g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.lineTo(c.x, c.y); g.lineTo(d.x, d.y);
        g.closePath();
        g.fill();
        g.strokeStyle = '#e6b455';
        g.lineWidth = 3;
        g.stroke();
        g.fillStyle = '#2c0f26';
        g.fillRect(a.x, a.y, b.x - a.x, 40);
        for (const r of landed) drawRing(g, r.x, 0.02, r.z, 0, '#a85a9a');
        for (const bt of [...bottles].sort((m, n) => n.z - m.z)) {
          drawBottle(g, bt);
          if (bt.ringed) drawRing(g, bt.x, NECK - 0.12 + bt.wob * 0.1, bt.z, Math.sin(api.t * 30) * bt.wob);
        }
        awning(g, api.t, '#4b1d6b', '#e6b455');
        if (flight) {
          const k = clamp(flight.t / flight.dur, 0, 1);
          if (flight.state === 'air') {
            const x = lerp(flight.x0, flight.x1, k);
            const y = lerp(0.1, NECK, k) + Math.sin(k * Math.PI) * 0.85;
            drawRing(g, x, y, flight.z1 * k, Math.sin(k * 18) * 0.5);
          } else {
            drawRing(g, lerp(flight.x0, flight.x1, k), lerp(NECK, 0, k) + Math.sin(k * Math.PI) * 0.25, lerp(flight.z0, flight.z1, k), Math.sin(k * 25));
          }
        } else if (rings > 0) {
          const x = sway();
          drawRing(g, x * 0.35, 0.12, 0, 0.2);
          // aim line (direction only: depth is yours to judge)
          g.setLineDash([6, 9]);
          g.strokeStyle = 'rgba(255,240,200,.55)';
          g.lineWidth = 2;
          const from = project(x * 0.35, 0.12, 0);
          const to = project(x * 0.8, 0.12, 0.38);
          g.beginPath(); g.moveTo(from.x, from.y); g.lineTo(to.x, to.y); g.stroke();
          g.setLineDash([]);
        }
        // power meter with row marks
        g.fillStyle = 'rgba(10,2,20,.65)';
        g.fillRect(742, 140, 26, 300);
        const gr = g.createLinearGradient(0, 440, 0, 140);
        gr.addColorStop(0, '#69f0ff'); gr.addColorStop(1, '#ff4fb4');
        g.fillStyle = gr;
        const ph = (charging ? power : 0) * 300;
        g.fillRect(742, 440 - ph, 26, ph);
        for (const z of [0.45, 0.72, 1.0]) {
          const y = 440 - ((z - 0.22) / 0.95) * 300;
          g.fillStyle = '#fff0c8';
          g.fillRect(734, y - 1, 42, 2);
        }
        glowText(g, `Rings ${'◯'.repeat(rings)}`, 24, 92, { align: 'left', size: 22 });
        glowText(g, `Score ${score}`, 776, 92, { align: 'right', size: 22 });
        glowText(g, wind > 0.02 ? 'breeze  →' : wind < -0.02 ? '←  breeze' : 'still air', 400, 92, { size: 17, color: '#cbb8e0' });
        glowText(g, `"${quip}"`, 400, 492, { size: 20 });
      },
    };
  },
};
