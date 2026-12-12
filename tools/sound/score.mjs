// Reads a song as notes, without a browser: bars add up, notes in range, the tune against the chord on strong beats,
// and how many audio nodes and sources sound at once (the instruments run on a stand-in AudioContext that only counts).
//   node tools/sound/score.mjs [song=hub] [passes=4] [--src <another checkout's web/src/audio>]
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const args = process.argv.slice(2), at = args.indexOf('--src');
const dir = at < 0 ? path.join(import.meta.dirname, '../../web/src/audio') : path.resolve(args.splice(at, 2)[1]);
const load = (f) => import(pathToFileURL(path.join(dir, f)));
const [{ SONGS, composePass }, { INSTRUMENTS, makeKit }, T] = [await load('songs.js'), await load('instruments.js'), await load('theory.js')];
const id = args[0] || 'hub', passes = Number(args[1] || 4), song = SONGS[id], spb = 60 / song.bpm;
const NAMES = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'], nm = (m) => NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);

// ---- the written tune
let bars = 0; const weak = [], strong = [0, song.beats === 4 ? 2 : 0]; let lo = 999, hi = 0;
for (const sec of song.form) song.sections[sec].forEach((row, i) => {
  bars++;
  const mel = T.parseBar(row.melody); if (Math.abs(mel.length - song.beats) > 1e-6) throw new Error(`${sec}${i + 1} has ${mel.length} beats`);
  const names = row.chords.split(' '), chords = names.map(T.parseChord);
  for (const n of mel.notes) {
    lo = Math.min(lo, n.midi); hi = Math.max(hi, n.midi);
    const c = chords[Math.min(chords.length - 1, Math.floor(n.beat / (song.beats / chords.length)))];
    if ((strong.includes(n.beat) || n.dur >= 1.5) && !c.pcs.includes(n.midi % 12)) weak.push(`${sec}${i + 1}:${nm(n.midi)}/${c.name}`);
  }
});
console.log(`${id}: ${bars} bars of ${song.beats}, ${song.bpm} bpm, ${(bars * song.beats * spb).toFixed(1)} s a pass; tune ${nm(lo)} to ${nm(hi)}; tune notes on strong beats outside the chord: ${weak.join(' ') || 'none'}`);

// ---- nodes
let made = [], lastStop = 0, buffers = 0, bytes = 0;
const param = () => new Proxy({ value: 0 }, { get: (o, k) => (k === 'value' ? o.value : () => {}), set: () => true });
const node = (kind) => { const n = { kind, frequency: param(), detune: param(), gain: param(), Q: param(), pan: param(), playbackRate: param(), connect: (d) => d, disconnect() {}, setPeriodicWave() {}, start() {}, stop: (t) => { n.off = t; lastStop = Math.max(lastStop, t); } }; made.push(n); return n; };
const ctx = { sampleRate: 48000, createOscillator: () => node('source'), createBufferSource: () => node('source'), createGain: () => node('gain'), createBiquadFilter: () => node('filter'), createPeriodicWave: (r) => { bytes += 4096 * 4 * 36; return {}; },
  createBuffer: (c, n) => { buffers++; bytes += n * c * 4; const d = new Float32Array(n); return { getChannelData: () => d }; } };
const kit = makeKit(ctx); const base = { buffers, bytes }; buffers = 0; bytes = 0;
const life = [], notes = {}, range = {}, perPass = [];
let t0 = 0;
for (let p = 0; p < passes; p++) {
  const c0 = performance.now(), part = composePass(id, p); perPass.push({ events: part.events.length, ms: +(performance.now() - c0).toFixed(1) });
  for (const e of part.events) {
    if (!song.mix[e.ch]) throw new Error(`no channel ${e.ch}`); if (e.inst === 'pump') continue;
    if (!INSTRUMENTS[e.inst]) throw new Error(`no instrument ${e.inst}`);
    if (!Number.isFinite(e.midi + e.dur + e.vel + e.beat)) throw new Error(`bad note ${JSON.stringify(e)}`);
    made = []; lastStop = 0; const t = t0 + e.beat * spb;
    INSTRUMENTS[e.inst](kit, {}, t, e.midi, e.dur * spb, e.vel, e.o);
    for (const n of made) { if (n.kind === 'source' && n.off == null) throw new Error(`${e.inst}: a source is never stopped`); life.push([t, 1, n.kind === 'source' ? 1 : 0], [lastStop, -1, n.kind === 'source' ? -1 : 0]); }
    notes[e.inst] = (notes[e.inst] || 0) + 1; const r = (range[e.inst] ??= [999, 0]); r[0] = Math.min(r[0], e.midi); r[1] = Math.max(r[1], e.midi);
  }
  t0 += part.beats * spb;
}
life.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
let n = 0, s = 0, N = 0, S = 0, sum = 0, sumS = 0, last = 0, when = 0;
for (const [t, d, src] of life) { sum += n * (t - last); sumS += s * (t - last); last = t; n += d; s += src; if (n > N) { N = n; when = t; } S = Math.max(S, s); }
console.log(`at once: ${N} nodes (at ${when.toFixed(1)} s), ${S} sources; mean ${(sum / last).toFixed(1)} nodes, ${(sumS / last).toFixed(1)} sources`);
console.log(`made for this song: ${buffers} buffers, ${(bytes / 1048576).toFixed(1)} MB with waveforms (the kit itself: ${(base.bytes / 1048576).toFixed(1)} MB)`);
console.log('passes:', JSON.stringify(perPass));
console.log('notes:', Object.entries(notes).map(([k, v]) => `${k} ${v} (${range[k][0] > 12 ? `${nm(range[k][0])}-${nm(range[k][1])}` : 'unpitched'})`).join(', '));

// ---- notes a semitone (or a minor ninth) apart that sound together for half a beat or more, unless both belong to the chord
const clash = {};
for (let p = 0; p < passes; p++) {
  const seen = composePass(id, p).events.filter((e) => e.midi > 12 && !['wood', 'triangle', 'tom', 'timpani'].includes(e.inst));
  const where = []; let b0 = 0; for (const sec of song.form) song.sections[sec].forEach((row, i) => { where.push([`${sec}:${i + 1}`, row.chords.split(' ').map(T.parseChord)]); b0++; });
  seen.forEach((a, i) => { for (let j = i + 1; j < seen.length && seen[j].beat < a.beat + a.dur - 0.5; j++) {
    const b = seen[j], gap = Math.abs(a.midi - b.midi); if (gap !== 1 && gap !== 13) continue;
    if (Math.min(a.beat + a.dur, b.beat + b.dur) - b.beat < 0.5) continue;
    const bar = Math.floor((b.beat + 0.06) / song.beats), [name, chords] = where[bar] || where[0], c = chords[Math.min(chords.length - 1, Math.floor(((b.beat + 0.06) % song.beats) / (song.beats / chords.length)))];
    if (c.pcs.includes(a.midi % 12) && c.pcs.includes(b.midi % 12)) continue;
    const k = `${name} ${c.name}: ${a.inst} ${nm(a.midi)} + ${b.inst} ${nm(b.midi)}`; clash[k] = (clash[k] || 0) + 1;
  } });
}
console.log(`semitone rubs held half a beat or more: ${Object.keys(clash).length}`); for (const [k, v] of Object.entries(clash)) console.log(`  ${k} x${v}`);
