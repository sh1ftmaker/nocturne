// Player/camera walk test. Run: tools/qa.sh eval tools/qa/player_walk.js   (set window.__PW = { land, n, frames, run } first
// with a tiny wrapper, see docs/polish/player-camera.md). Walks the real player with real key events from sampled floor cells
// in random directions, in third person, and measures per frame:
//   behind  head -> camera ray hits solid geometry before the camera (camera on the far side of a wall/awning/post)
//   close   nearest solid within 0.12 m of the camera in 14 directions (the near plane would cut into it)
//   floor   camera lower than 0.2 m over the walkable floor under it
//   jerk    camera moved by more than 3x the player did between two frames while the player kept its heading (jitter)
//   back    the player moved against its own velocity direction (bounce / corner jitter)
//   snag    the player pressed forward for 1 s and moved less than 0.3 m while the cell ahead was free of a collider
(() => {
  const P = Object.assign({ land: null, n: 12, frames: 150, run: false, seed: 7, first: false }, window.__PW || {});
  const nk = __nk, T = nk.THREE, w = nk.world, pl = nk.player, cam = nk.camera;
  let s = P.seed; const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296;
  const cells = w.reach().list.filter((c) => !P.land || w.zoneAt(c) === P.land);
  const t0 = performance.now();
  const out = { land: P.land, walks: 0, behind: [], close: [], floor: [], jerk: [], back: [], snag: [], bounce: [], frames: 0 };
  const dirs = []; for (let i = 0; i < 14; i++) { const a = i * 2.399, y = 1 - (i + 0.5) / 7; const r = Math.sqrt(Math.max(0, 1 - y * y)); dirs.push([Math.cos(a) * r, y, Math.sin(a) * r]); }
  pl.release('qa'); pl.view = P.first ? 'first' : 'third';
  const down = (c) => window.dispatchEvent(new KeyboardEvent('keydown', { code: c }));
  const up = (c) => window.dispatchEvent(new KeyboardEvent('keyup', { code: c }));
  let cur = new Map(); // per walk: one record per kind, the first, with how many frames and the worst number
  const note = (list, rec) => { const e = cur.get(list); if (!e) cur.set(list, { ...rec, frames: 1 }); else { e.frames++; for (const q of ['by', 'gap', 'over', 'cam', 'moved', 'acc']) if (q in rec && (q === 'gap' || q === 'over' || q === 'moved' ? rec[q] < e[q] : rec[q] > e[q])) e[q] = rec[q]; } };
  for (let k = 0; k < P.n; k++) {
    if (performance.now() - t0 > (P.budget || 240000)) { out.stopped = k; break; }
    const tk = performance.now();
    const c = cells[Math.floor(rnd() * cells.length)];
    const yaw = rnd() * Math.PI * 2;
    pl.teleport(new T.Vector3(c.x, c.y, c.z), yaw);
    nk.step(25, 1 / 60);
    pl.yaw = yaw;
    down('KeyW'); if (P.run) down('ShiftLeft');
    let prevY = null, prevY2 = null, prevC = cam.position.clone(), prevP = pl.position.clone(), prevV = null, stuck0 = pl.position.clone();
    const tag = (f) => ({ land: w.zoneAt(pl.position), at: [pl.position.x, pl.position.y, pl.position.z].map((v) => +v.toFixed(2)), from: [c.x, c.y, c.z].map((v) => +v.toFixed(1)), yaw: +yaw.toFixed(2), f });
    for (let f = 0; f < P.frames; f++) {
      nk.step(1, 1 / 60); out.frames++;
      const H = pl.position, C = cam.position;
      cam.updateMatrixWorld(true);
      const hy = H.y + 1.5, dx = C.x - H.x, dy = C.y - hy, dz = C.z - H.z, d = Math.hypot(dx, dy, dz);
      if (!P.first && d > 0.3) {
        const hit = __qa.cast(H.x, hy, H.z, dx / d, dy / d, dz / d, d, false);
        if (hit && hit.t < d - 0.05) {
          // is there a collider at the surface that was hit? (no: the wall is not solid for walkers either; navigation's)
          const q = new T.Vector3(H.x + dx / d * (hit.t + 0.1), hy + dy / d * (hit.t + 0.1), H.z + dz / d * (hit.t + 0.1)), a = q.clone(), b = q.clone();
          a.y -= 0.6; b.y -= 1.4;
          const col = w.blocked(a, 0.3) || w.blocked(b, 0.3);
          note(out.behind, { ...tag(f), by: +(d - hit.t).toFixed(2), what: hit.name, collider: col });
        }
      }
      let near = 9, nn = '';
      for (const [x, y, z] of dirs) { const h = __qa.cast(C.x, C.y, C.z, x, y, z, 0.12, false); if (h && h.t < near) { near = h.t; nn = h.name; } }
      if (near < 0.12) note(out.close, { ...tag(f), gap: +near.toFixed(3), what: nn });
      const gy = w.ground(C.x, C.z, H.y + 1);
      if (C.y - gy < 0.2 && w.hasFloor(C.x, C.z)) note(out.floor, { ...tag(f), over: +(C.y - gy).toFixed(2) });
      const mp = Math.hypot(H.x - prevP.x, H.z - prevP.z), mc = C.distanceTo(prevC);
      const v = new T.Vector3(H.x - prevP.x, 0, H.z - prevP.z);
      if (f > 40 && mc > 3 * mp + 0.05) note(out.jerk, { ...tag(f), cam: +mc.toFixed(3), body: +mp.toFixed(3) });
      if (f > 40 && prevV && prevV.length() > 0.02 && v.length() > 1e-4 && v.dot(prevV) < -1e-5) note(out.back, { ...tag(f), dot: +v.dot(prevV).toFixed(5) });
      if (v.length() > 1e-4) prevV = v;
      // vertical bounce: the camera's height changing its mind (2nd difference, m per frame^2) while the feet keep going
      if (prevY !== null && prevY2 !== null && f > 40 && mp > 0.02) { const a = Math.abs(C.y - 2 * prevY + prevY2); if (a > 0.025) note(out.bounce, { ...tag(f), acc: +a.toFixed(3) }); }
      prevY2 = prevY; prevY = C.y;
      prevC.copy(C); prevP.copy(H);
      if (f === 100) { const m = Math.hypot(H.x - stuck0.x, H.z - stuck0.z); if (m < 0.3) note(out.snag, { ...tag(f), moved: +m.toFixed(2) }); }
      if (f === 40) stuck0.copy(H);
    }
    up('KeyW'); up('ShiftLeft'); out.walks++; (out.times ||= []).push(Math.round(performance.now() - tk));
    for (const [list, e] of cur) list.push(e); cur = new Map();
  }
  const sum = {}; for (const key of ['behind', 'close', 'floor', 'jerk', 'back', 'snag', 'bounce']) { sum[key] = out[key].length; }
  out.sum = sum; out.ms = Math.round(performance.now() - t0);
  return JSON.stringify(out);
})()
