(async () => {
  const A = await import('/src/audio/ambience.js'), U = await import('/src/audio/util.js');
  const w = __nk.world, { beds, spots } = A.layOut(w);
  const Z = w.layout.zones;
  const zoneOf = (x, z) => { for (const [id, zz] of Object.entries(Z)) for (const [a, b, c, d] of zz.rects) if (x >= a && x <= b && z >= c && z <= d) return id; return '-'; };
  const caps = {}; for (const e of beds) caps[e.type] = Math.max(caps[e.type] || 0, e.level); for (const k in A.TYPE_CAP) caps[k] = A.TYPE_CAP[k];
  const level = (x, z) => { const L = { x, y: 1.7, z, rx: 1, rz: 0 }; const o = {}; for (const e of beds) { const p = e.rect ? { x: Math.min(e.rect.x1, Math.max(e.rect.x0, x)), z: Math.min(e.rect.z1, Math.max(e.rect.z0, z)), y: e.rect.y ?? 1.7 } : e.pos; const s = U.spatialise(L, p, e.ref, e.max); o[e.type] = (o[e.type] || 0) + s.gain * e.level; } for (const k in o) o[k] = Math.min(o[k], caps[k]); return o; };
  const out = { counts: {}, perZone: {}, transects: {} };
  for (const e of beds) out.counts[e.type] = (out.counts[e.type] || 0) + 1;
  // mean bed level by zone from grid
  for (const id of Object.keys(Z)) { const acc = {}; let n = 0; for (let x = -100; x <= 100; x += 8) for (let z = -104; z <= 100; z += 8) if (zoneOf(x, z) === id) { n++; const l = level(x, z); for (const k in l) acc[k] = (acc[k] || 0) + l[k]; } for (const k in acc) acc[k] = +(acc[k] / n).toFixed(3); out.perZone[id] = acc; }
  const T = { 'hub>revue': [[-10, 40], [-45, 40]], 'hub>lagoon': [[10, 40], [45, 40]], 'hub>hexwood': [[-20, -4], [-55, -4]], 'hub>circuit': [[20, -4], [55, -4]], 'hub>court': [[0, -25], [0, -60]] };
  for (const [k, [a, b]] of Object.entries(T)) { const row = []; for (let i = 0; i <= 10; i++) { const x = a[0] + (b[0] - a[0]) * i / 10, z = a[1] + (b[1] - a[1]) * i / 10; const l = level(x, z); row.push(+Object.values(l).reduce((s, v) => s + v, 0).toFixed(2)); } out.transects[k] = row; }
  out.zoneTrack = null;
  return JSON.stringify(out, null, 1);
})()
