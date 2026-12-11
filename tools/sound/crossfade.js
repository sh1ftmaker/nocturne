// Renders hub -> court (3 s fade at t=6) offline, with the old (linear) and the new (equal power) fade, and prints rms per 0.5 s.
(async () => {
  const { makeKit } = await import('/src/audio/instruments.js');
  const out = {};
    const { MusicPlayer } = await import(path);
    const SR = 22050, ctx = new OfflineAudioContext(2, SR * 14, SR), kit = makeKit(ctx);
    const dry = ctx.createGain(); dry.connect(ctx.destination);
    const wet = ctx.createGain(); wet.connect(dry);
    const p = new MusicPlayer(kit, dry, wet);
    p.play('hub', 1.2);
    for (let t = 0.03; t < 14; t += 0.03) {
      ctx.suspend(t).then(() => { p.tick(); if (Math.abs(ctx.currentTime - 6) < 0.02 || (ctx.currentTime > 6 && !p.fired)) { if (!p.fired) { p.fired = 1; p.play('court', 3); } } ctx.resume(); });
    }
    const d = (await ctx.startRendering()).getChannelData(0);
    const rows = []; for (let s = 0; s < 14; s += 0.5) { let q = 0; for (let i = s * SR; i < (s + 0.5) * SR; i++) q += d[i] ** 2; rows.push((Math.sqrt(q / (SR * 0.5))).toFixed(3)); }
    out[label] = rows.join(' ');
  }
  return JSON.stringify(out, null, 1);
})()
