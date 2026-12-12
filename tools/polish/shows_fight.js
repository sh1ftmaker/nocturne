// Forces each show, then looks for z-fighting around its stage and seats. Run through tools/polish/shoot.py (body form).
const nk = __nk, w = nk.world, T = nk.THREE, res = [];
for (const id of ['changing', 'paperstar', 'soundcheck', 'watch', 'cabaret', 'parade', 'fireworks']) {
  nk.clock.force(id); nk.step(150, 0.1);
  __qa.found.clear();
  const st = w.mark('STAGE', id), sh = w.mark('SHOW', id);
  const c = (st || sh).pos, v = [];
  for (const [dx, dz] of [[0, 4], [0, 8], [-4, 6], [4, 6], [-6, 0], [6, 0], [0, -4], [0, 0]]) v.push([c.x + dx, c.y + 1.65, c.z + dz]);
  if (sh) v.push([sh.pos.x, sh.pos.y + 1.65, sh.pos.z]);
  for (const p of v) for (const yaw of [0, 1.57, 3.14, 4.71]) { try { __qa.fight(p, yaw); } catch (e) { res.push('err ' + e.message); } }
  const f = [...__qa.found.values()].filter((x) => x.names.some((n) => /^show_|rides_|DYN/.test(n)));
  res.push(id + ': ' + f.length + ' ' + f.map((x) => `${x.names.join(' <> ')} @${x.at} ${x.gap_mm}mm px${x.pixels}`).join(' ;; '));
}
return res;
