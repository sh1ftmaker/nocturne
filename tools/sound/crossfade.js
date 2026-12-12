// Renders hub -> court (3 s fade at t=6) offline with a linear fade ("linear": the current music.js with the sin/cos curve
// swapped for a straight ramp, as it was before) and with the current equal-power fade ("equal"); prints rms per 0.5 s.
(async () => {
  const { makeKit } = await import('/src/audio/instruments.js');
  const src = await (await fetch('/src/audio/music.js')).text();
  const lin = src.replace(/Math\.sin\(x\)/, '(x / (Math.PI / 2))').replace(/Math\.cos\(x\)/, '(1 - x / (Math.PI / 2))')
    .replace("'./songs.js'", `'${location.origin}/src/audio/songs.js'`).replace("'./instruments.js'", `'${location.origin}/src/audio/instruments.js'`);
  if (lin === src) throw new Error('curve not found');
  const urls = { linear: URL.createObjectURL(new Blob([lin], { type: 'text/javascript' })), equal: '/src/audio/music.js' };
  const out = {};
  for (const [label, path] of Object.entries(urls)) {
    const { MusicPlayer } = await import(path);
    const SR = 22050, ctx = new OfflineAudioContext(2, SR * 14, SR), kit = makeKit(ctx);
    const dry = ctx.createGain(); dry.connect(ctx.destination);
    const wet = ctx.createGain(); wet.connect(dry);
    const p = new MusicPlayer(kit, dry, wet);
    p.play('hub', 1.2);
    let fired = false;
    for (let t = 0.03; t < 14; t += 0.03) {
      ctx.suspend(t).then(() => { p.tick(); if (ctx.currentTime >= 6 && !fired) { fired = true; p.play('court', 3); } ctx.resume(); });
    }
    const d = (await ctx.startRendering()).getChannelData(0);
    const rows = []; for (let s = 0; s < 14; s += 0.5) { let q = 0; for (let i = s * SR; i < (s + 0.5) * SR; i++) q += d[i] ** 2; rows.push(Math.sqrt(q / (SR * 0.5)).toFixed(3)); }
    out[label] = rows.join(' ');
  }
  return JSON.stringify(out, null, 1);
})()
