// Rides each ride; every mesh of the ride that moves is tested against the static scenery (6 rays from its centre to its faces).
const nk = __nk, T = nk.THREE, res = [];
const ids = window.__IDS || ['coaster', 'ferris', 'boat', 'carousel', 'swingship', 'manor'];
const DT = 0.25;
const own = (n) => /^(rides_|show_|DYN__|Mesh\/|Group\/)/.test(n);
for (const id of ids) {
  const ride = nk.rides.get(id);
  const movers = [];
  nk.scene.traverse((o) => {
    if (!o.isMesh || o.isSkinnedMesh) return;
    for (let q = o; q; q = q.parent) if (new RegExp(`^(rides_${id}|DYN__${id}|DYN__.*${id})`).test(q.name || '')) { movers.push({ o, last: o.matrixWorld.elements.slice() }); return; }
  });
  const choice = (ride.choices || [{ value: 'go' }])[0].value;
  nk.player.teleport(new T.Vector3(ride.pos.x, ride.pos.y, ride.pos.z), 0); nk.step(2, 0.1);
  nk.rides.board(id);
  const hits = new Map(); let steps = 0, tested = 0;
  const box = new T.Box3(), c = new T.Vector3(), sz = new T.Vector3();
  while (nk.rides.active && steps * DT < 420) {
    nk.step(1, DT); steps++;
    nk.scene.updateMatrixWorld(true);
    for (const m of movers) {
      const e = m.o.matrixWorld.elements; let ch = false;
      for (let i = 0; i < 16; i++) if (Math.abs(e[i] - m.last[i]) > 1e-3) { ch = true; break; }
      if (!ch) continue; m.last = e.slice();
      if (!m.o.visible || !m.o.geometry) continue;
      if (!m.o.geometry.boundingBox) m.o.geometry.computeBoundingBox();
      box.copy(m.o.geometry.boundingBox).applyMatrix4(m.o.matrixWorld); box.getCenter(c); box.getSize(sz);
      if (Math.max(sz.x, sz.y, sz.z) < 0.5 || Math.max(sz.x, sz.y, sz.z) > 12 || m.o.material?.transparent) continue;
      tested++;
      for (const [dx, dy, dz, h] of [[1, 0, 0, sz.x], [-1, 0, 0, sz.x], [0, 1, 0, sz.y], [0, -1, 0, sz.y], [0, 0, 1, sz.z], [0, 0, -1, sz.z]]) {
        const half = h / 2; if (half < 0.15) continue;
        const hit = __qa.cast(c.x, c.y, c.z, dx, dy, dz, half, false);
        if (hit && !own(hit.name) && hit.t < half - 0.04) { const k = `${m.o.name || m.o.parent?.name}|${hit.name}`; const g = hits.get(k) || { n: 0, first: null }; g.n++; g.first ||= { t: +(steps * DT).toFixed(1), at: c.toArray().map((v) => +v.toFixed(1)), d: +hit.t.toFixed(2), half: +half.toFixed(2) }; hits.set(k, g); }
      }
    }
  }
  res.push(`${id}: movers ${movers.length} tested ${tested} secs ${steps * DT} hits ${hits.size}`);
  for (const [k, g] of [...hits].sort((a, b) => b[1].n - a[1].n).slice(0, 8)) res.push('   ' + k + ' x' + g.n + ' ' + JSON.stringify(g.first));
}
return res;
