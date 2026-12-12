// Held views: for each mascot and hold, are both faces in the picture and clear of walls, and is the camera out of geometry?
// Run: tools/qa.sh eval tools/qa/hold_views.js   (window.__HV = { kinds: ['hug','carry','dance'], ids: [...], secs: 14 } to narrow it)
// Per hold, each frame while it runs: her face and the guest's face inside 90 % of the picture, nothing solid between lens and
// either face (head to camera ray), the lens clear of solids (0.12 m), and how far the lens is from the pair.
(async () => {
  const H = Object.assign({ kinds: ['hug', 'carry', 'dance', 'place', 'pin', 'smush'], ids: null, secs: 14, from: 0 }, window.__HV || {});
  const nk = __nk, T = nk.THREE, cam = nk.camera, pl = nk.player;
  const have = new Set(nk.holds.kinds());
  const ids = H.ids || nk.mascots.list().map((m) => m.id);
  const out = [];
  const v = new T.Vector3(), g = new T.Vector3(), q = new T.Vector3();
  const dirs = []; for (let i = 0; i < 14; i++) { const a = i * 2.399, y = 1 - (i + 0.5) / 7, r = Math.sqrt(Math.max(0, 1 - y * y)); dirs.push([Math.cos(a) * r, y, Math.sin(a) * r]); }
  const clearOf = (from, to) => { const d = from.distanceTo(to) - 0.2; if (d < 0.2) return true; const h = __qa.cast(from.x, from.y, from.z, (to.x - from.x) / (d + 0.2), (to.y - from.y) / (d + 0.2), (to.z - from.z) / (d + 0.2), d, false); return !h; };
  for (const id of ids.slice(H.from)) for (const kind of H.kinds) {
    if (!have.has(kind)) continue;
    const m = nk.mascots.get(id); if (!m) continue;
    nk.holds.abort(); nk.step(10, 1 / 30);
    nk.hold(kind, id).catch(() => {});
    const r = { id, kind, frames: 0, both: 0, clear: 0, lens: 0, behind: 0, minD: 9, maxD: 0, at: null, why: {} };
    for (let f = 0; f < H.secs * 30; f++) {
      nk.step(1, 1 / 30);
      const a = nk.holds.active; if (!a || a.kind !== kind) { if (f > 150) break; continue; }
      cam.updateMatrixWorld(true);
      const rig = nk.holds.rigOf(m); if (!pl.body) continue;
      pl.body.point('face', g); rig.point('head', v);
      v.y += 0.05; // her face is a little above her head joint
      r.frames++; r.at ||= [+m.pos.x.toFixed(1), +m.pos.y.toFixed(1), +m.pos.z.toFixed(1)];
      const inView = (p) => { q.copy(p).project(cam); return q.z < 1 && Math.abs(q.x) < 0.9 && Math.abs(q.y) < 0.9; };
      const both = inView(g) && inView(v);
      const clear = clearOf(cam.position, g) && clearOf(cam.position, v);
      if (both) r.both++; else (r.why.frame = (r.why.frame || 0) + 1);
      if (clear) r.clear++; else (r.why.wall = (r.why.wall || 0) + 1);
      let near = 9; for (const [x, y, z] of dirs) { const h = __qa.cast(cam.position.x, cam.position.y, cam.position.z, x, y, z, 0.12, false); if (h && h.t < near) near = h.t; }
      if (near >= 0.12) r.lens++;
      const d = cam.position.distanceTo(g); r.minD = Math.min(r.minD, d); r.maxD = Math.max(r.maxD, d);
    }
    nk.holds.abort(); nk.step(30, 1 / 30);
    out.push(r);
  }
  const pct = (n, t) => t ? Math.round((100 * n) / t) : null;
  return JSON.stringify(out.map((r) => ({ ...r, bothPct: pct(r.both, r.frames), clearPct: pct(r.clear, r.frames), lensPct: pct(r.lens, r.frames), minD: +r.minD.toFixed(2), maxD: +r.maxD.toFixed(2) })));
})()
