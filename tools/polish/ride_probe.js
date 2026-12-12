// Rides every ride start to finish; samples camera and tests it against scenery and floor. Run: tools/qa.sh eval this.js
(() => {
  const DT = 1 / 12;
  const nk = window.__nk, T = nk.THREE, out = [];
  const ids = window.__IDS || ['coaster', 'ferris', 'boat', 'carousel', 'swingship', 'manor'];
  const cam = nk.camera;
  for (const id of ids) {
    const ride = nk.rides.get(id); if (!ride) { out.push({ id, error: 'missing' }); continue; }
    const choices = (ride.choices || [{ value: 'go' }]).map((c) => c.value);
    for (const ch of choices) {
      const from = nk.player.position.clone();
      nk.player.teleport(new T.Vector3(ride.pos.x, ride.pos.y, ride.pos.z), 0); nk.step(3, DT);
      const startPos = nk.player.position.clone();
      // start
      const ctxRides = nk.rides;
      // use board() but with the choice
      const session = { ok: false };
      if (ch === (ride.choices?.[0]?.value ?? 'go')) session.ok = nk.rides.board(id);
      else { // emulate choice: temporarily reorder
        const c0 = ride.choices; ride.choices = [ride.choices.find((c) => c.value === ch)]; session.ok = nk.rides.board(id); ride.choices = c0;
      }
      const samples = []; let steps = 0;
      const q = (fn) => fn;
      while (nk.rides.active && steps < Math.round(420 / DT)) {
        nk.step(1, DT); steps++;
        const p = cam.position;
        samples.push([p.x, p.y, p.z]);
      }
      const bad = [], floors = [];
      const last = [];
      for (let i = 1; i < samples.length; i++) {
        const a = samples[i - 1], b = samples[i];
        const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], len = Math.hypot(dx, dy, dz);
        if (len > 0.02) {
          const h = __qa.cast(a[0], a[1], a[2], dx / len, dy / len, dz / len, len);
          if (h && !/^DYN|ride_|rides/i.test(h.name)) bad.push({ t: +(i * DT).toFixed(1), at: a.map((v) => +v.toFixed(2)), hit: h.name, d: +h.t.toFixed(2) });
        }
        if (len > 4) bad.push({ t: +(i * DT).toFixed(1), jump: +len.toFixed(2), at: a.map((v) => +v.toFixed(1)) });
      }
      // below floor: camera under ground (ray up from camera finds a floor surface within 1 m with upward normal)
      for (let i = 0; i < samples.length; i += 3) {
        const s = samples[i];
        const up = __qa.cast(s[0], s[1] - 0.1, s[2], 0, 1, 0, 0.9);
        if (up && up.ny > 0.7) floors.push({ t: +(i * DT).toFixed(1), at: s.map((v) => +v.toFixed(2)), hit: up.name });
      }
      const end = nk.player.position.clone();
      const group = (arr) => { const o = []; for (const b of arr) { const l = o[o.length - 1]; if (l && Math.abs(l.t1 - b.t) < 0.6 && l.hit === b.hit) { l.t1 = b.t; l.n++; } else o.push({ ...b, t1: b.t, n: 1 }); } return o; };
      out.push({ id, ch, ok: session.ok, secs: +(steps * DT).toFixed(1), start: startPos.toArray().map((v) => +v.toFixed(2)), end: end.toArray().map((v) => +v.toFixed(2)),
        endDist: +end.distanceTo(startPos).toFixed(2), camHits: group(bad).slice(0, 14), nBad: bad.length, underFloor: group(floors).slice(0, 8), nFloor: floors.length });
    }
  }
  return JSON.stringify(out);
})()
