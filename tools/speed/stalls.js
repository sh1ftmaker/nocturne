// Frames over 50 ms after the park has started: first sight of each land (teleported to its centre, from the middle of
// the park), then each show forced to start at its mark. Run in the loaded park: tools/speed/run.sh '?auto' 20 tools/speed/stalls.js
(async () => {
  const nk = __nk, V = nk.THREE.Vector3, P = nk.player, out = [];
  const wait = (s) => new Promise((r) => setTimeout(r, s * 1000));
  let label = 'start', last = performance.now(), run = true; const stalls = [];
  const raf = (now) => { const d = now - last; last = now; if (d > 50) stalls.push([label, Math.round(d)]); if (run) requestAnimationFrame(raf); };
  requestAnimationFrame(raf);
  const at = async (name, x, z, yaw, secs) => { label = name; P.teleport(new V(x, nk.world.ground(x, z, 3), z), yaw); await wait(secs); };
  await wait(6);
  P.teleport(new V(0, nk.world.ground(0, 100, 3), 100), Math.PI); await wait(4);
  const spots = { court: [0, -60], hexwood: [-60, 0], circuit: [60, 0], lagoon: [60, 60], revue: [-60, 60], hub: [0, 40] };
  for (const [n, [x, z]] of Object.entries(spots)) await at('land ' + n, x, z, 1, 5);
  const shows = nk.world.marks('SHOW');
  out.push('SHOW marks ' + shows.map((m) => m.id + '@' + m.pos.x.toFixed(0) + ',' + m.pos.z.toFixed(0)).join(' '));
  for (const id of Object.keys(nk.clock.shows)) {
    const m = shows.find((s) => id.startsWith(s.id) || s.id.startsWith(id.slice(0, 5)));
    const [x, z] = m ? [m.pos.x + 6, m.pos.z + 6] : [0, 20];
    await at('show ' + id + ' arrive', x, z, 0, 3);
    label = 'show ' + id; nk.clock.force(id); await wait(10);
  }
  run = false;
  const by = {}; for (const [l, d] of stalls) (by[l] ||= []).push(d);
  return out.join('\n') + '\n' + Object.entries(by).map(([l, v]) => l + ': ' + v.join(',')).join('\n') + '\nstalls ' + stalls.length;
})()
