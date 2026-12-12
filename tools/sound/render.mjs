// Renders a song offline in a headless Chromium, through the game's own music path (MusicPlayer, the music reverb and
// gain of core/audio.js, no compressor), writes a wav and prints rms and peak per section, bands and the loop's seam.
//   NK_QA_CDP=http://127.0.0.1:<port> node tools/sound/render.mjs <song> <out.wav|-> [--passes 1] [--first 0] [--secs n]
//     [--web <another checkout's web>] [--sr 44100] [--only fiddle,musette]
//     [--solo fiddle:0,musette:-12   instead: each instrument alone on the song's first tune, loudness (K weighted) in dB]
//       (plain page, not the park: a 3.5 min song takes seconds)
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
const args = process.argv.slice(2), opt = { passes: 1, first: 0, sr: 44100, web: path.join(import.meta.dirname, '../../web') }, pos = [];
while (args.length) { const a = args.shift(); if (a.startsWith('--')) opt[a.slice(2)] = args.shift(); else pos.push(a); }
const [song = 'hub', out = '-'] = pos, WEB = path.resolve(opt.web), CDP = process.env.NK_QA_CDP || 'http://127.0.0.1:9351';
const server = http.createServer((q, r) => { const p = path.join(WEB, q.url.split('?')[0]); if (q.url === '/') { r.writeHead(200, { 'Content-Type': 'text/html' }); return r.end('<title>render</title>'); } if (!p.startsWith(WEB) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': 'text/javascript', 'Cache-Control': 'no-store' }); fs.createReadStream(p).pipe(r); });
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const tab = await (await fetch(`${CDP}/json/new?http://127.0.0.1:${server.address().port}/`, { method: 'PUT' })).json(), ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((r) => { ws.onopen = r; });
let seq = 0; const wait = new Map(); ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { wait.get(m.id)(m); wait.delete(m.id); } };
const ev = async (expression) => { const m = await new Promise((r) => { const i = ++seq; wait.set(i, r); ws.send(JSON.stringify({ id: i, method: 'Runtime.evaluate', params: { expression, awaitPromise: true, returnByValue: true } })); }); const x = m.result?.exceptionDetails; if (x) throw new Error(x.exception?.description || x.text); return m.result?.result?.value; };
let code = 0;
try {
  await new Promise((r) => setTimeout(r, 300));
  if (opt.only) await ev(`import('/src/audio/instruments.js').then(({ INSTRUMENTS }) => { const keep = ${JSON.stringify(opt.only.split(','))}; for (const k in INSTRUMENTS) if (!keep.includes(k)) INSTRUMENTS[k] = () => {}; })`);
  if (opt.solo) {
    console.log(await ev(`(async () => {
      const { makeKit, INSTRUMENTS } = await import('/src/audio/instruments.js'), { SONGS } = await import('/src/audio/songs.js'), { parseBar } = await import('/src/audio/theory.js');
      const song = SONGS[${JSON.stringify(song)}], rows = song.sections[song.form.find((s) => song.sections[s].length > 8) || song.form[0]].slice(0, 8), spb = 60 / song.bpm, out = [];
      for (const part of ${JSON.stringify(opt.solo.split(','))}) {
        const [inst, shift] = part.split(':'), ctx = new OfflineAudioContext(1, 44100 * 14, 44100), kit = makeKit(ctx);
        const hs = ctx.createBiquadFilter(); hs.type = 'highshelf'; hs.frequency.value = 1680; hs.gain.value = 4; const hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 38; hs.connect(hp); hp.connect(ctx.destination);
        rows.forEach((r, i) => { for (const n of parseBar(r.melody).notes) INSTRUMENTS[inst](kit, hs, 0.1 + (i * song.beats + n.beat) * spb, n.midi + Number(shift || 0), n.dur * spb, 0.7); });
        const d = (await ctx.startRendering()).getChannelData(0); let q = 0, pk = 0; const N = Math.min(d.length, 8 * song.beats * spb * 44100); for (let i = 0; i < N; i++) { q += d[i] * d[i]; pk = Math.max(pk, Math.abs(d[i])); }
        out.push(part.padEnd(16) + (10 * Math.log10(q / N)).toFixed(1) + ' dB  peak ' + pk.toFixed(3));
      }
      return out.join('\\n');
    })()`));
    throw 0;
  }
  const info = await ev(`(async () => {
    const [{ makeKit }, { MusicPlayer }, { SONGS }, { makeImpulse }] = await Promise.all(['instruments', 'music', 'songs', 'util'].map((f) => import('/src/audio/' + f + '.js')));
    const song = SONGS[${JSON.stringify(song)}], bars = song.form.reduce((n, s) => n + song.sections[s].length, 0), pass = bars * song.beats * 60 / song.bpm;
    const secs = ${opt.secs ? Number(opt.secs) : `pass * ${Number(opt.passes)} + 5`}, SR = ${Number(opt.sr)}, ctx = new OfflineAudioContext(2, Math.ceil(SR * secs), SR), kit = makeKit(ctx);
    const g = (v, d) => { const n = ctx.createGain(); n.gain.value = v; n.connect(d); return n; };
    const dry = g(0.72, ctx.destination), conv = ctx.createConvolver(), wet = ctx.createGain(); conv.buffer = makeImpulse(ctx, 2.9, 2.6); wet.connect(conv); conv.connect(g(0.5, dry));
    const p = new MusicPlayer(kit, dry, wet), first = ${Number(opt.first)};
    if (first) { const { composePass } = await import('/src/audio/songs.js'); p.play(${JSON.stringify(song)}, 0.05); const d = p.decks.values().next().value; d.pass = first; d.part = composePass(d.id, first); d.index = 0; } else p.play(${JSON.stringify(song)}, 0.05);
    for (let t = 0.2; t < secs; t += 0.2) ctx.suspend(t).then(() => { p.tick(); ctx.resume(); });
    const t0 = performance.now(), buf = await ctx.startRendering(); window.__L = buf.getChannelData(0); window.__R = buf.getChannelData(1);
    return { secs, SR, n: __L.length, pass, ms: Math.round(performance.now() - t0), bar: song.beats * 60 / song.bpm, form: song.form.map((s) => [s, song.sections[s].length]) };
  })()`);
  const L = new Float32Array(info.n), R = new Float32Array(info.n), step = 2 ** 20;
  for (const [name, arr] of [['__L', L], ['__R', R]]) for (let i = 0; i < info.n; i += step) {
    const b = Buffer.from(await ev(`(() => { const u = new Uint8Array(${name}.slice(${i}, ${i + step}).buffer); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return btoa(s); })()`), 'base64');
    arr.set(new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), i);
  }
  const SR = info.SR, stat = (a, b) => { a = Math.max(0, Math.floor(a * SR)); b = Math.min(info.n, Math.floor(b * SR)); let q = 0, pk = 0; for (let i = a; i < b; i++) { q += (L[i] ** 2 + R[i] ** 2) / 2; pk = Math.max(pk, Math.abs(L[i]), Math.abs(R[i])); } return [Math.sqrt(q / (b - a)), pk]; };
  const f3 = (x) => x.toFixed(3), all = stat(1, info.secs - 5);
  console.log(`${song}: ${info.pass.toFixed(1)} s a pass, rendered ${info.secs.toFixed(0)} s in ${info.ms} ms; rms ${f3(all[0])} peak ${f3(all[1])}`);
  let t = 0.12; for (let p = 0; p < Number(opt.passes) && !opt.secs; p++) { const row = []; for (const [s, n] of info.form) { const [r, k] = stat(t, t + n * info.bar); row.push(`${s} ${f3(r)}/${f3(k)}`); t += n * info.bar; } console.log(`pass ${p + Number(opt.first)} rms/peak: ${row.join('  ')}`); }
  let jump = 0, at = 0; for (let i = 1; i < info.n; i++) { const d = Math.abs(L[i] - L[i - 1]); if (d > jump) { jump = d; at = i / SR; } } console.log(`largest step between samples ${jump.toFixed(3)} at ${at.toFixed(2)} s`);
  if (out !== '-') {
    const b = Buffer.alloc(44 + info.n * 4); b.write('RIFF', 0); b.writeUInt32LE(36 + info.n * 4, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 4, 28); b.writeUInt16LE(4, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(info.n * 4, 40);
    const c = (x) => Math.round(Math.max(-1, Math.min(1, x)) * 32767); for (let i = 0; i < info.n; i++) { b.writeInt16LE(c(L[i]), 44 + i * 4); b.writeInt16LE(c(R[i]), 46 + i * 4); } fs.writeFileSync(out, b);
  }
} catch (e) { if (e) { console.error(e.message); code = 1; } }
await fetch(`${CDP}/json/close/${tab.id}`).catch(() => {}); ws.close(); server.close(); process.exit(code);
