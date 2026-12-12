// Downbeat: four-lane rhythm game with its own synthesised backing track.
import { W, H, backdrop, glowText } from '../arcade.js';
import { clamp, rand, pick } from '../common.js';
import { heartPath, starPath } from '../art.js';

const BPM = 112;
const BEAT = 60 / BPM;
const BARS = 16;
const LEAD = 2.0; // seconds a note is on screen
const HIT_Y = 430;
const LANES = [
  { x: 250, color: '#ff4fb4', keys: ['KeyD', 'ArrowLeft'], label: 'D', freq: 523.25 },
  { x: 350, color: '#b06bff', keys: ['KeyF', 'ArrowDown'], label: 'F', freq: 622.25 },
  { x: 450, color: '#69f0ff', keys: ['KeyJ', 'ArrowUp'], label: 'J', freq: 698.46 },
  { x: 550, color: '#ffcf5a', keys: ['KeyK', 'ArrowRight'], label: 'K', freq: 783.99 },
];

function makeChart() {
  const notes = [];
  const phrases = [[0, 1, 2, 3], [3, 2, 1, 0], [0, 2, 1, 3], [1, 1, 2, 2], [0, 3, 0, 3]];
  let phrase = phrases[0];
  let i = 0;
  for (let bar = 1; bar < BARS; bar++) {
    if (bar % 2 === 1) phrase = pick(phrases);
    const dense = bar >= 8 && bar !== 12;
    for (let e = 0; e < 8; e++) {
      const onBeat = e % 2 === 0;
      const p = onBeat ? (bar < 3 ? (e % 4 === 0 ? 1 : 0.35) : 0.85) : (dense ? 0.42 : bar > 3 ? 0.18 : 0);
      if (Math.random() > p) continue;
      const time = (bar * 4 + e / 2) * BEAT;
      const lane = phrase[i++ % phrase.length];
      notes.push({ time, lane });
      if (e === 0 && bar >= 6 && bar % 3 === 0) notes.push({ time, lane: (lane + 2) % 4 });
    }
  }
  return notes;
}

function makeSynth(volume) {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return null;
  const ac = new AC();
  ac.resume?.();
  const out = ac.createGain();
  out.gain.value = 0.5 * volume;
  out.connect(ac.destination);
  const noise = ac.createBuffer(1, ac.sampleRate * 0.25, ac.sampleRate);
  const d = noise.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  const tone = (type, f0, f1, at, dur, vol) => {
    const o = ac.createOscillator();
    const g = ac.createGain();
    o.type = type;
    o.frequency.setValueAtTime(f0, at);
    if (f1 !== f0) o.frequency.exponentialRampToValueAtTime(f1, at + dur);
    g.gain.setValueAtTime(vol, at);
    g.gain.exponentialRampToValueAtTime(0.001, at + dur);
    o.connect(g).connect(out);
    o.start(at);
    o.stop(at + dur + 0.02);
  };
  const hiss = (at, dur, vol, hp) => {
    const s = ac.createBufferSource();
    s.buffer = noise;
    const f = ac.createBiquadFilter();
    f.type = 'highpass';
    f.frequency.value = hp;
    const g = ac.createGain();
    g.gain.setValueAtTime(vol, at);
    g.gain.exponentialRampToValueAtTime(0.001, at + dur);
    s.connect(f).connect(g).connect(out);
    s.start(at);
    s.stop(at + dur);
  };
  const ROOTS = [65.41, 77.78, 58.27, 87.31]; // C Eb Bb F
  return {
    ac,
    // schedules one eighth-note step of the backing band
    step(n, at) {
      const e = n % 8;
      const root = ROOTS[Math.floor(n / 8 / 2) % 4];
      if (e === 0 || e === 4 || (e === 5 && Math.floor(n / 8) % 2)) tone('sine', 150, 45, at, 0.22, 0.9);
      if (e === 2 || e === 6) { hiss(at, 0.16, 0.35, 1500); tone('triangle', 220, 140, at, 0.1, 0.25); }
      hiss(at, 0.04, e % 2 ? 0.14 : 0.08, 7000);
      tone('sawtooth', root * (e % 4 === 3 ? 2 : 1), root, at, BEAT * 0.45, 0.14);
      if (n >= 8 && (e === 0 || e === 3 || e === 6)) for (const m of [4, 4.756, 6]) tone('square', root * m, root * m, at, 0.18, 0.025);
    },
    pluck(freq) { tone('triangle', freq, freq, ac.currentTime, 0.25, 0.4); tone('square', freq * 2, freq * 2, ac.currentTime, 0.08, 0.05); },
    thud() { tone('sawtooth', 90, 50, ac.currentTime, 0.15, 0.2); },
    close() { ac.close?.(); },
  };
}

export default {
  id: 'rhythm',
  title: 'Downbeat',
  howto: 'Hit D F J K (or arrow keys, or tap the lanes) as each heart crosses the gold line. Chain hits for a bigger multiplier. Half a minute.',
  howtoTouch: 'Tap the lanes as each heart crosses the gold line. Chain hits for a bigger multiplier. Half a minute.',
  prizes: [
    { id: 'prize_rhythm_pick', name: "Fenna's Guitar Pick", icon: '🎸', desc: 'Warm. Deliberate.' },
    { id: 'prize_front_row', name: 'Holographic FRONT ROW Pass', icon: '🎫', desc: 'A shiny front-row pass from Fenna\'s show.' },
    { id: 'prize_plush_roxy', name: 'Mini Fenna Plush', icon: '🧸', desc: 'A small plush Fenna, spiky hair and all.', color: '#ff4fb4' },
  ],
  create(api) {
    const { fx, ctx } = api;
    const notes = makeChart();
    const vols = ctx.state.get('settings.volumes', {});
    const volume = (vols.music ?? 0.9) * (vols.master ?? 1);
    const synth = makeSynth(volume);
    try { ctx.audio?.duck(true); } catch { /* optional */ }
    const perf = () => performance.now() / 1000;
    const useAudio = () => synth && synth.ac.state === 'running';
    const perfStart = perf() + 0.4;
    let audioStart = null;
    let now = -0.4;
    let step = 0;
    const totalSteps = BARS * 8;
    let score = 0;
    let combo = 0;
    let maxCombo = 0;
    let points = 0;
    const flash = [0, 0, 0, 0];
    let judge = '';
    let judgeT = 0;
    let ended = false;

    function clockNow() {
      if (!useAudio()) return perf() - perfStart;
      if (audioStart === null) audioStart = synth.ac.currentTime - (perf() - perfStart);
      // the speaker lags the audio clock a little
      return synth.ac.currentTime - audioStart - (synth.ac.outputLatency || 0);
    }

    function miss(n, label = 'WHIFF') {
      if (n) n.done = true;
      combo = 0;
      judge = label;
      judgeT = 0.6;
    }

    function hit(lane) {
      flash[lane] = 1;
      let best = null;
      for (const n of notes) {
        if (n.done || n.lane !== lane) continue;
        const d = Math.abs(n.time - now);
        if (d < 0.17 && (!best || d < Math.abs(best.time - now))) best = n;
      }
      if (!best) { synth?.thud(); return; }
      const d = Math.abs(best.time - now);
      best.done = true;
      const [label, pts, w] = d < 0.055 ? ['FLAWLESS', 300, 1] : d < 0.105 ? ['SHARP', 200, 0.75] : ['FAIR', 100, 0.45];
      combo++;
      maxCombo = Math.max(maxCombo, combo);
      points += w;
      score += pts * (1 + Math.min(3, Math.floor(combo / 10)));
      judge = label;
      judgeT = 0.6;
      synth?.pluck(LANES[lane].freq);
      fx.burst(LANES[lane].x, HIT_Y, LANES[lane].color, d < 0.055 ? 18 : 9, { shape: d < 0.055 ? 'star' : 'dot', speed: 190 });
      if (combo && combo % 10 === 0) { fx.float(`${combo} COMBO!`, 400, 180, '#ffcf5a', 38); fx.shake(6); api.sfx('cheer', { volume: 0.4 }); }
    }

    return {
      key(code, down) {
        if (!down) return;
        const i = LANES.findIndex((l) => l.keys.includes(code));
        if (i >= 0) hit(i);
      },
      down(p) {
        const i = LANES.findIndex((l) => Math.abs(p.x - l.x) < 50);
        if (i >= 0) hit(i);
      },
      update(dt) {
        now = clockNow();
        if (useAudio()) {
          while (step < totalSteps && step * BEAT / 2 < now + 0.2) {
            const at = audioStart + step * BEAT / 2;
            if (at >= synth.ac.currentTime - 0.05) synth.step(step, Math.max(at, synth.ac.currentTime));
            step++;
          }
        }
        for (const n of notes) if (!n.done && now - n.time > 0.17) miss(n);
        for (let i = 0; i < 4; i++) flash[i] = Math.max(0, flash[i] - dt * 5);
        judgeT = Math.max(0, judgeT - dt);
        if (!ended && now > BARS * 4 * BEAT + 0.6) {
          ended = true;
          const acc = notes.length ? points / notes.length : 0;
          const grade = acc >= 0.92 ? 'S' : acc >= 0.8 ? 'A' : acc >= 0.65 ? 'B' : acc >= 0.45 ? 'C' : 'D';
          api.finish({
            score, tier: acc >= 0.88 ? 3 : acc >= 0.68 ? 2 : acc >= 0.45 ? 1 : 0,
            glimmers: Math.round(clamp(acc, 0, 1) * 10), title: `You earned a ${grade}.`, delay: 500,
            text: `${Math.round(acc * 100)}% in time · longest chain ${maxCombo}.`,
          });
        }
      },
      draw(g) {
        const beat = Math.max(0, 1 - (((now / BEAT) % 1) + 1) % 1 * 3);
        backdrop(g, api.t, '#10032a', '#3d0a45');
        // stage lights
        for (let i = 0; i < 6; i++) {
          const a = Math.sin(api.t * 1.3 + i) * 0.4;
          g.save();
          g.translate(60 + i * 136, -10);
          g.rotate(a);
          g.fillStyle = `${LANES[i % 4].color}22`;
          g.beginPath(); g.moveTo(0, 0); g.lineTo(-60 - beat * 20, 480); g.lineTo(60 + beat * 20, 480); g.closePath(); g.fill();
          g.restore();
        }
        g.fillStyle = 'rgba(8,2,18,.72)';
        g.fillRect(198, 0, 404, H);
        LANES.forEach((l, i) => {
          g.fillStyle = flash[i] ? `${l.color}55` : 'rgba(255,255,255,.04)';
          g.fillRect(l.x - 46, 0, 92, H);
          g.strokeStyle = l.color; g.lineWidth = 3 + flash[i] * 5;
          g.beginPath(); g.arc(l.x, HIT_Y, 28 + beat * 2, 0, 7); g.stroke();
          glowText(g, l.label, l.x, 482, { size: 22, italic: false, color: l.color });
        });
        g.fillStyle = '#e6b455';
        g.fillRect(198, HIT_Y - 1, 404, 2);
        for (const n of notes) {
          if (n.done) continue;
          const k = 1 - (n.time - now) / LEAD;
          if (k < 0 || k > 1.2) continue;
          const l = LANES[n.lane];
          const y = k * HIT_Y;
          g.save(); g.shadowColor = l.color; g.shadowBlur = 18; g.fillStyle = l.color;
          heartPath(g, l.x, y, 24); g.fill();
          g.fillStyle = '#fff'; starPath(g, l.x, y, 8); g.fill();
          g.restore();
        }
        // dancing silhouettes
        for (const x of [100, 700]) {
          const bob = beat * 14;
          g.fillStyle = x < 400 ? '#ff4fb4' : '#69f0ff';
          g.globalAlpha = 0.5;
          g.beginPath(); g.arc(x, 330 - bob, 30, 0, 7); g.fill();
          g.beginPath(); g.moveTo(x, 355 - bob); g.lineTo(x - 36, 440); g.lineTo(x + 36, 440); g.closePath(); g.fill();
          g.strokeStyle = g.fillStyle; g.lineWidth = 9; g.lineCap = 'round';
          g.beginPath(); g.moveTo(x - 14, 372 - bob); g.lineTo(x - 52, 340 - bob * 2 + rand(-1, 1)); g.moveTo(x + 14, 372 - bob); g.lineTo(x + 52, 330 + bob * 2); g.stroke();
          g.globalAlpha = 1;
        }
        glowText(g, `${score}`, 100, 40, { size: 30 });
        glowText(g, 'score', 100, 70, { size: 14 });
        glowText(g, `${combo}x`, 700, 40, { size: 30, color: combo >= 10 ? '#ffcf5a' : '#fff0c8' });
        glowText(g, 'chain', 700, 70, { size: 14 });
        if (judgeT) glowText(g, judge, W / 2, 370, { size: 26 + judgeT * 12, color: judge === 'WHIFF' ? '#a89ab8' : '#fff' });
        if (now < BEAT * 4) glowText(g, now < 0 ? 'Ready…' : `${4 - Math.floor(now / BEAT)}`, W / 2, 220, { size: 60 });
        g.fillStyle = '#ff4fb4';
        g.fillRect(198, 0, 404 * clamp(now / (BARS * 4 * BEAT), 0, 1), 5);
      },
      dispose() {
        synth?.close();
        try { ctx.audio?.duck(false); } catch { /* optional */ }
      },
    };
  },
};
