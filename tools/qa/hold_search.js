// Finds the hold-view numbers (yaw, back, up) that keep both faces in the picture: tries a grid on each mascot with
// nk.hold(kind, id, { view }) and prints the share of frames with both faces inside 90 % of the picture and unblocked.
// Run: tools/qa.sh eval tools/qa/hold_search.js   (window.__HS = { kind, ids, yaws, backs, ups, secs })
(async () => {
  const S = Object.assign({ kind: 'hug', ids: ['erza'], yaws: [0, 0.6, -0.6, 1.2, -1.2, 2.4, -2.4], backs: [0, 0.8], ups: [0], secs: 6 }, window.__HS || {});
  const nk = __nk, T = nk.THREE, cam = nk.camera, pl = nk.player;
  const out = [], v = new T.Vector3(), g = new T.Vector3(), q = new T.Vector3();
  const clearOf = (from, to) => { const d = from.distanceTo(to) - 0.2; if (d < 0.2) return true; const h = __qa.cast(from.x, from.y, from.z, (to.x - from.x) / (d + 0.2), (to.y - from.y) / (d + 0.2), (to.z - from.z) / (d + 0.2), d, false); return !h; };
  const idle = () => { nk.holds.abort(); for (let i = 0; i < 200 && nk.holds.active; i++) nk.step(1, 1 / 30); nk.step(20, 1 / 30); };
  for (const id of S.ids) for (const yaw of S.yaws) for (const back of S.backs) for (const up of S.ups) {
    idle();
    const m = nk.mascots.get(id); if (!m) continue;
    nk.hold(S.kind, id, { view: { yaw, back, up } }).catch(() => {});
    let n = 0, both = 0, clear = 0, d = 0;
    for (let f = 0; f < S.secs * 30; f++) {
      nk.step(1, 1 / 30);
      const a = nk.holds.active; if (!a || a.kind !== S.kind || f < 75 || !pl.body) continue;
      cam.updateMatrixWorld(true);
      pl.body.point('face', g); nk.holds.rigOf(m).point('head', v); v.y += 0.05;
      const inView = (p) => { q.copy(p).project(cam); return q.z < 1 && Math.abs(q.x) < 0.9 && Math.abs(q.y) < 0.9; };
      n++; if (inView(g) && inView(v)) both++; if (clearOf(cam.position, g) && clearOf(cam.position, v)) clear++; d += cam.position.distanceTo(g);
    }
    out.push({ id, yaw, back, up, n, both: n ? Math.round(100 * both / n) : null, clear: n ? Math.round(100 * clear / n) : null, dist: n ? +(d / n).toFixed(1) : null, at: [m.pos.x, m.pos.y, m.pos.z].map((x) => +x.toFixed(0)) });
  }
  idle();
  return JSON.stringify(out);
})()
