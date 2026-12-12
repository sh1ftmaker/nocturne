// Marks of the attractions (ride, shop, stall, game, date, photo, stage, show) and the parade route against the scenery.
(() => {
  const nk = window.__nk, T = nk.THREE, w = nk.world, out = { marks: [], parade: [] };
  const r2 = (v) => Math.round(v * 100) / 100;
  const dirs = Array.from({ length: 8 }, (_, i) => [Math.sin(i * Math.PI / 4), Math.cos(i * Math.PI / 4)]);
  for (const kind of ['RIDE', 'SHOP', 'STALL', 'GAME', 'DATE', 'PHOTO', 'STAGE', 'SHOW', 'STAMP']) {
    for (const m of w.marks(kind)) {
      const p = m.pos, g = w.ground(p.x, p.z, p.y);
      const up = __qa.cast(p.x, g + 0.1, p.z, 0, 1, 0, 6, false);
      const ring = dirs.map(([dx, dz]) => { const h = __qa.cast(p.x, g + 1.0, p.z, dx, 0, dz, 1.5, false); return h ? r2(h.t) : null; });
      const near = ring.filter((v) => v != null && v < 0.5).length;
      const down = __qa.cast(p.x, p.y + 1, p.z, 0, -1, 0, 3, false);
      out.marks.push({ kind, id: m.id, zone: w.zoneAt(p), at: [r2(p.x), r2(p.y), r2(p.z)], ground: r2(g), dy: r2(p.y - g), blocked: w.blocked(p, 0.4), head: up ? r2(up.t) + ' ' + up.name : null, near, ring: ring.map((v) => v ?? '-').join(' '), floor: down ? r2(down.t) + ' ' + down.name : null });
    }
  }
  // parade: floats are 3.8 wide, 6.4 long, 5 tall
  const path = w.path('parade'), L = path.curve.getLength(), step = 2;
  for (let s = 0; s < L; s += step) {
    const p = path.curve.getPointAt(s / L), t = path.curve.getTangentAt(s / L), n = { x: -t.z, z: t.x };
    const g = w.ground(p.x, p.z, p.y); const issues = [];
    if (Math.abs(g - p.y) > 0.4) issues.push('ground ' + r2(g - p.y));
    for (const h of [0.7, 1.6, 3, 5]) for (const lat of [-1.9, 0, 1.9]) {
      const ox = p.x + n.x * lat, oz = p.z + n.z * lat;
      const hit = __qa.cast(ox, g + h, oz, t.x, 0, t.z, 3.2, false); if (hit) issues.push(`fwd h${h} lat${lat} ${r2(hit.t)} ${hit.name}`);
      const sd = __qa.cast(ox - t.x * 3, g + h, oz - t.z * 3, t.x, 0, t.z, 6, false);
    }
    for (const sx of [-1, 1]) for (const h of [1.2, 3, 5]) for (const f of [-3, 0, 3]) {
      const ox = p.x + t.x * f, oz = p.z + t.z * f; const hit = __qa.cast(ox, g + h, oz, n.x * sx, 0, n.z * sx, 1.95, false); if (hit) issues.push(`side${sx} h${h} f${f} ${r2(hit.t)} ${hit.name}`);
    }
    const roof = __qa.cast(p.x, g + 0.2, p.z, 0, 1, 0, 5.6, false); if (roof) issues.push(`roof ${r2(roof.t)} ${roof.name}`);
    if (w.blocked(new T.Vector3(p.x, g, p.z), 0.4)) issues.push('blocked');
    const kb = [-1, 1].map((sx) => { const q = new T.Vector3(p.x + n.x * sx * 3.05, g, p.z + n.z * sx * 3.05); return w.blocked(q, 0.3) ? 'kerb' + sx + ' blocked' : null; }).filter(Boolean);
    issues.push(...kb);
    if (issues.length) out.parade.push({ s, zone: w.zoneAt(p), at: [r2(p.x), r2(p.y), r2(p.z)], issues: issues.slice(0, 5), n: issues.length });
  }
  out.paradeLen = L; out.paradeBad = out.parade.length;
  return JSON.stringify(out);
})()
