// Navigation measure, for `tools/qa.sh eval tools/qa/nav.js` (runs in the page). Simulated minutes: __NAV.minutes (default 6).
// Reports: guest overlaps, guests in solid things, mascots walking on the spot / stuck / jumping, steps through solids
// (__qa.cast), failed routes between random pairs of marks and floor cells (roam and holds/route.js, mascot width).
(async () => {
  const nk = window.__nk, qa = window.__qa, T = nk.THREE, w = nk.world;
  const minutes = window.__NAV?.minutes ?? 6, DT = 0.1, steps = Math.round(minutes * 600);
  const out = { minutes, ms: {} };
  const t0 = performance.now();
  const r2 = (v) => Math.round(v * 100) / 100;
  const P = new T.Vector3();
  const zone = (x, z) => w.zoneAt({ x, z });

  // ---- park the player somewhere harmless and let the crews load (they come when the guest is near a land)
  nk.player.lock('nav');
  const lanes = (w.marks('PATH') || []).filter((m) => /^lane/.test(m.id));
  const stand = (x, y, z) => { nk.player.teleport(new T.Vector3(x, y, z)); };
  const spawn = w.mark('SPAWN', 'player')?.pos || new T.Vector3();
  const zoneCentres = {};
  for (const m of lanes) { const p = w.path(m.id); if (!p?.curve) continue; const c = p.curve.getPointAt(0.5); const z = zone(c.x, c.z); (zoneCentres[z] ||= []).push(c); }
  const nap = (ms) => new Promise((r) => setTimeout(r, ms));
  for (const z of Object.keys(zoneCentres)) { const c = zoneCentres[z][0]; stand(c.x, c.y, c.z); let same = 0, last = -1; for (let k = 0; k < 80 && (same < 14 || k < 16); k++) { nk.step(20, 1 / 20); await nap(450); const n = nk.mascots.list().length; same = n === last ? same + 1 : 0; last = n; } }
  stand(spawn.x, spawn.y, spawn.z); nk.step(60, 1 / 20);
  out.ms.setup = Math.round(performance.now() - t0);

  // ---- routes: random pairs
  const roam = nk.mascots.list().find((m) => m.roam)?.roam;
  const rt = performance.now();
  let seed = 12345; const rnd = (n) => { seed = (seed * 16807) % 2147483647; return seed % n; }; // the same pairs every run
  if (roam) {
    const main = roam.nodes.filter((n) => n.main), N = 300;
    let fail = 0, bad = 0; const fails = [];
    for (let i = 0; i < N; i++) {
      const a = main[rnd(main.length)], b = main[rnd(main.length)];
      const r = roam.route(a, b);
      if (!r) { fail++; if (fails.length < 5) fails.push([a.p, b.p].map((p) => [r2(p.x), r2(p.y), r2(p.z)])); continue; }
      for (let k = 1; k < r.length; k++) if (!roam.canWalk(r[k - 1].p, r[k].p)) { bad++; break; }
    }
    out.roamRoutes = { pairs: N, noRoute: fail, edgeNotWalkable: bad, nodes: roam.nodes.length, mainNodes: main.length, report: roam.report(), fails };
  }
  // holds/route.js (carry, drag, hand in hand): between random floor cells, at mascot width
  {
    const cells = w.reach().list, N = 60; let direct = 0, solid = 0, long = 0; const fails = [];
    let worstMs = 0;
    for (let i = 0; i < N; i++) {
      const a = cells[rnd(cells.length)], b = cells[rnd(cells.length)];
      if (w.blocked(a, 0.45) || w.blocked(b, 0.45)) { i--; continue; }
      const s = performance.now();
      const r = nk.together.route(new T.Vector3(a.x, a.y, a.z), new T.Vector3(b.x, b.y, b.z));
      worstMs = Math.max(worstMs, performance.now() - s);
      if (r.direct) { direct++; if (fails.length < 6) fails.push([a, b].map((p) => [r2(p.x), r2(p.y), r2(p.z)])); continue; }
      let hit = 0; const q = new T.Vector3();
      for (let u = 0; u <= r.length; u += 0.5) { r.at(u, q); if (w.blocked(q, 0.4)) hit++; }
      if (hit) { solid++; if (fails.length < 12) { let u = 0; for (; u <= r.length; u += 0.5) { r.at(u, q); if (w.blocked(q, 0.4)) break; } fails.push({ solidAt: [r2(q.x), r2(q.y), r2(q.z)], from: [a.x, a.y, a.z].map(r2), to: [b.x, b.y, b.z].map(r2), hits: hit }); } }
      if (r.length > 3.2 * Math.hypot(a.x - b.x, a.z - b.z) + 30) long++;
    }
    out.carryRoutes = { pairs: N, direct, pathThroughSolid: solid, veryLong: long, worstMs: Math.round(worstMs), fails };
  }
  // between marks (rides, shops, stalls, games, shows, photo, stamp, date, mascot posts) and to every nook's standing place
  {
    const marks = ['RIDE', 'SHOP', 'STALL', 'GAME', 'SHOW', 'PHOTO', 'STAMP', 'DATE', 'MASCOT'].flatMap((k) => w.marks(k) || []).map((m) => ({ id: `${m.kind}:${m.id}`, p: new T.Vector3(...(Array.isArray(m.pos) ? m.pos : m.pos.toArray())) }));
    const N = 80; let direct = 0, solid = 0; const fails = [];
    const solidPts = (r) => { let hit = 0; const q = new T.Vector3(); for (let u = 0; u <= r.length; u += 0.5) { r.at(u, q); if (w.blocked(q, 0.4)) hit++; } return hit; };
    for (let i = 0; i < N; i++) {
      const a = marks[rnd(marks.length)], b = marks[rnd(marks.length)];
      if (a === b) { i--; continue; }
      const r = nk.together.route(a.p, b.p);
      if (r.direct) { direct++; fails.push(`${a.id} > ${b.id}`); } else if (solidPts(r) > 2) solid++;
    }
    const nooks = nk.together.nooks(); let badStand = 0; const nf = [];
    for (const n of nooks) for (const d of [1.0, 1.15]) {
      const q = n.stand ? n.stand(d) : n.local(0, 0, d).setY(n.pos.y);
      const g = w.ground(q.x, q.z, q.y);
      if (w.blocked(q, 0.4) || !w.hasFloor(q.x, q.z) || Math.abs(g - q.y) > 0.5) { badStand++; nf.push(`${n.key}@${d}`); }
    }
    out.markRoutes = { pairs: N, noRoute: direct, pathThroughSolid: solid, fails: fails.slice(0, 8), nooks: nooks.length, nookStandBad: badStand, nookFails: nf };
  }
  out.ms.routes = Math.round(performance.now() - rt);

  // ---- the long run
  const guests = nk.guests.list, ms = () => nk.mascots.list();
  const S = { samples: 0, gg: {}, gm: 0, gp: 0, gSolid: { walk: 0, other: 0 }, gTotal: { walk: 0, other: 0 } };
  const pairSecs = { 'walk-walk': 0, 'walk-still': 0, 'still-still': 0 };
  const roleP = {}, solidBy = {}, seenPairs = new Set(), newPairs = { 'walk-walk': 0, 'walk-still': 0, 'still-still': 0 };
  const M = {}; // per mascot
  const prev = new Map();
  let wallCrossings = 0, jumps = 0; const crossLog = [];
  const R = 0.5; // two guests closer than this overlap
  const cell = (v) => Math.floor(v / 1);
  const events = [], mm = { sec: 0 }; const ev = (kind, m, extra = '') => { if (events.length < 60) events.push(`${kind} ${m.id}/${m.state} ${r2(m.pos.x)},${r2(m.pos.y)},${r2(m.pos.z)} ${zone(m.pos.x, m.pos.z)} ${extra}`); };
  // let the player stand on a street where guests walk by
  const sample = (s) => {
    S.samples++;
    const hash = new Map(), act = [];
    for (const g of guests) {
      if (g.role === 'sit') continue;
      const x = g.x + g.ox, z = g.z + g.oz;
      const key = cell(x) * 4096 + cell(z);
      let l = hash.get(key); if (!l) hash.set(key, l = []); l.push(g);
      const kind = g.role === 'walk' ? 'walk' : 'other';
      S.gTotal[kind]++;
      P.set(x, g.y, z);
      if (w.blocked(P, 0.25)) { S.gSolid[kind]++; const sk = `${zone(x, z)}:${g.role}`; solidBy[sk] = (solidBy[sk] || 0) + 1; }
    }
    for (const g of guests) {
      if (g.role === 'sit') continue;
      const x = g.x + g.ox, z = g.z + g.oz, cx = cell(x), cz = cell(z);
      for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const h of hash.get((cx + i) * 4096 + cz + j) || []) {
        if (h === g || guests.indexOf(h) < guests.indexOf(g)) continue;
        if (Math.abs(h.y - g.y) > 1.2) continue;
        if (Math.hypot(h.x + h.ox - x, h.z + h.oz - z) < R) {
          const k = (g.role === 'walk' ? 1 : 0) + (h.role === 'walk' ? 1 : 0);
          const kind = ['still-still', 'walk-still', 'walk-walk'][k];
          pairSecs[kind] += DT;
          const id = guests.indexOf(g) * 1000 + guests.indexOf(h);
          if (!seenPairs.has(id)) { seenPairs.add(id); newPairs[kind]++; const rk = [g.role, h.role].sort().join('+'); roleP[rk] = (roleP[rk] || 0) + 1; }
        }
      }
      for (const m of ms()) if (Math.abs(m.pos.y - g.y) < 1.5 && Math.hypot(m.pos.x - x, m.pos.z - z) < 0.6) S.gm += DT;
    }
    { const L = ms(); for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) if (Math.abs(L[i].pos.y - L[j].pos.y) < 1.5 && Math.hypot(L[i].pos.x - L[j].pos.x, L[i].pos.z - L[j].pos.z) < 0.6 && L[i].state !== 'held' && L[j].state !== 'held') mm.sec += DT; }
    for (const m of ms()) {
      const rec = (M[m.id] ||= { name: m.id, spot: 0, stuck: 0, moving: 0, jump: 0, solid: 0, cross: 0, rescue: 0, win: [] });
      const pv = prev.get(m);
      (rec.states ||= {})[m.state] = (rec.states[m.state] || 0) + DT;
      if (pv) {
        const moved = Math.hypot(m.pos.x - pv.x, m.pos.z - pv.z);
        if (moved > 3) { rec.jump++; jumps++; ev('jump', m, `from ${r2(pv.x)},${r2(pv.z)}`); }
        else {
          if (m.state === 'held' || m.phys?.on) { /* bodies carried or physical */ }
          rec.win.push([m.moving > 0.3 ? 1 : 0, moved]);
          if (rec.win.length > 20) rec.win.shift();
          if (rec.win.length === 20) { // 2 s: wanted to move, did less than a fifth of it
            const want = rec.win.reduce((s, q) => s + q[0], 0) * (m.actor?.walkSpeed ?? 1.2) * 0.8 * DT, got = rec.win.reduce((s, q) => s + q[1], 0);
            if (rec.win.every((q) => q[0]) && got < want * 0.2) { if (rec.spot === 0 || rec.spotAt !== s) { const pa = m.debug?.path?.() || [], nx = pa[0]; ev('spot', m, `stuck=${r2(m.stuck)} next=${nx ? nx.p.toArray().map(r2) : '-'} n=${pa.length} walkable=${nx ? m.roam.canWalk(m.pos, nx.p) : '-'} near=${ms().filter((o) => o !== m && Math.hypot(o.pos.x - m.pos.x, o.pos.z - m.pos.z) < 2).map((o) => o.id + ':' + r2(Math.hypot(o.pos.x - m.pos.x, o.pos.z - m.pos.z)) + o.state).join(',')}`); } rec.spot += DT; rec.spotAt = s; }
          }
          if (m.moving > 0.3) rec.moving += DT;
          if (m.stuck > 0.5) rec.stuck += DT;
          if (moved > 0.02 && !m.phys?.on && m.state !== 'held') {
            const dx = (m.pos.x - pv.x) / moved, dz = (m.pos.z - pv.z) / moved;
            let hit = null;
            for (const h of [0.35, 1.0]) { const c = qa.cast(pv.x, pv.y + h, pv.z, dx, 0, dz, moved + 0.3, false); if (c && c.ny < 0.5 && c.t < moved) { hit = c; break; } }
            if (hit) { rec.cross++; ev('cross', m, hit.name); wallCrossings++; if (crossLog.length < 8) crossLog.push(`${m.id} ${hit.name} at ${r2(m.pos.x)},${r2(m.pos.y)},${r2(m.pos.z)} ${zone(m.pos.x, m.pos.z)}`); }
          }
        }
        P.copy(m.pos); if (w.blocked(P, 0.3) && m.state !== 'held') rec.solid += DT;
      }
      prev.set(m, { x: m.pos.x, y: m.pos.y, z: m.pos.z });
    }
  };
  const lt = performance.now();
  // the player visits points along lanes now and then so that crews / guests near him behave as in play
  const stops = [];
  for (const z of Object.keys(zoneCentres).filter((z) => !window.__NAV?.only || z === window.__NAV.only)) for (const c of zoneCentres[z]) stops.push(c);
  for (let s = 0; s < steps; s++) {
    if (s % 1200 === 0 && stops.length) { const c = stops[rnd(stops.length)]; stand(c.x, c.y, c.z); }
    nk.step(1, DT);
    sample(s);
  }
  out.ms.run = Math.round(performance.now() - lt);
  const hours = steps * DT / 3600;
  out.simMinutes = minutes;
  out.guests = { count: guests.length, walkers: guests.filter((g) => g.role === 'walk').length };
  out.guestOverlap = { secondsPerSimHour: Object.fromEntries(Object.entries(pairSecs).map(([k, v]) => [k, Math.round(v / hours)])), distinctPairs: newPairs,
    meanPairsAtOnce_walkwalk: r2(pairSecs['walk-walk'] / DT / S.samples), guestMascotSecPerHour: Math.round(S.gm / hours) };
  out.overlapByRole = roleP; out.solidBy = solidBy;
  out.guestInSolid = { walkersFraction: r2(S.gSolid.walk / Math.max(1, S.gTotal.walk) * 100) + '%', standersFraction: r2(S.gSolid.other / Math.max(1, S.gTotal.other) * 100) + '%' };
  out.mascots = Object.values(M).map((r) => ({ id: r.name, states: Object.fromEntries(Object.entries(r.states || {}).map(([k, v]) => [k, Math.round(v)])), onSpotSec: r2(r.spot), stuckSec: r2(r.stuck), movingSec: r2(r.moving), jumps: r.jump, inSolidSec: r2(r.solid), throughSolid: r.cross }));
  out.mascotTotals = { onSpotSecPerHour: Math.round(Object.values(M).reduce((s, r) => s + r.spot, 0) / hours), stuckSecPerHour: Math.round(Object.values(M).reduce((s, r) => s + r.stuck, 0) / hours), jumpsPerHour: Math.round(jumps / hours), throughSolid: wallCrossings, mascotCount: Object.keys(M).length, crossLog, events, mascotMascotOverlapSecPerHour: Math.round(mm.sec / hours) };
  return JSON.stringify(out, null, 1);
})()
