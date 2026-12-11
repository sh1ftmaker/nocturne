(async () => {
  const { makeKit } = await import('/src/audio/instruments.js'); const { SFX } = await import('/src/audio/sfx.js');
  const res = [];
  for (const name of Object.keys(SFX)) {
    const ctx = new OfflineAudioContext(1, 44100 * 8, 44100), kit = makeKit(ctx);
    const g = ctx.createGain(); g.connect(ctx.destination);
    try { SFX[name](kit, g, 0.05); } catch (e) { res.push(name + ' ERR ' + e.message); continue; }
    const d = (await ctx.startRendering()).getChannelData(0);
    let peak = 0, last = 0, maxd = 0, rms = 0, first = -1;
    for (let i = 0; i < d.length; i++) { const a = Math.abs(d[i]); if (a > peak) peak = a; if (a > 1e-4) { last = i; if (first < 0) first = i; } rms += d[i] * d[i]; if (i) maxd = Math.max(maxd, Math.abs(d[i] - d[i - 1])); }
    res.push(`${name.padEnd(16)} peak ${peak.toFixed(2)} maxStep ${maxd.toFixed(3)} firstSample ${Math.abs(d[first]).toFixed(4)} endSec ${(last / 44100).toFixed(2)} lastAbs ${Math.abs(d[last]).toFixed(4)}${peak > 0.95 ? ' HOT' : ''}${maxd > 0.35 ? ' STEP' : ''}`);
  }
  return res.join('\n');
})()
