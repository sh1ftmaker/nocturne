// One lap of the soak (soak.mjs): every land, walking about in each, and a hug and a carry on the way. Runs in real time.
(async () => {
  const nk = __nk, V = nk.THREE.Vector3, P = nk.player, out = []; const wait = (s) => new Promise((r) => setTimeout(r, s * 1000));
  const spots = { hub: [0, 60], court: [0, -60], hexwood: [-60, 0], circuit: [60, 0], lagoon: [60, 60], revue: [-60, 60] };
  let k = 0, worst = 0, last = performance.now(), on = true; const raf = (t) => { k++; worst = Math.max(worst, t - last); last = t; if (on) requestAnimationFrame(raf); }; requestAnimationFrame(raf);
  for (const [n, [x, z]] of Object.entries(spots)) {
    P.teleport(new V(x, nk.world.ground(x, z, 2), z), __lap * 2); k = 0; worst = 0; const t = performance.now();
    P.keys.add('KeyW'); await wait(5); P.yaw += 1.6; await wait(4); P.keys.delete('KeyW');
    out.push(n + ' ' + (k * 1000 / (performance.now() - t)).toFixed(0) + '/' + worst.toFixed(0));
  }
  const near = ['witch', 'knight', 'princess', 'pirate', 'valkyrie', 'roxy'].map((i) => nk.mascots.get(i)).filter(Boolean);
  for (const [i, kind] of [[0, 'hug'], [1, 'carry']]) { const m = near[(i + __lap * 2) % near.length]; if (!m) continue; nk.holds.abort(); P.teleport(new V(m.pos.x + Math.sin(m.yaw) * 2.4, m.pos.y, m.pos.z + Math.cos(m.yaw) * 2.4), m.yaw + Math.PI); await wait(2); nk.talk.interrupt(); nk.holds.start(kind, m.id); await wait(9); out.push(kind + ' ' + m.id + (nk.holds.active ? ' on' : ' -')); nk.holds.abort(); await wait(1); }
  on = false; return 'fps/worst ms: ' + out.join(', ');
})()
