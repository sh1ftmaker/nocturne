// D3: can the guest be lost? Puts the player where nobody should be and counts what the park does about it.
// Run: tools/qa.sh eval tools/qa/player_lost.js
(() => {
  const nk = __nk, T = nk.THREE, w = nk.world, pl = nk.player;
  const puts = []; const info = console.info; console.info = (...a) => { if (String(a[0]).startsWith('[player] put back')) puts.push(String(a[0])); else info(...a); };
  pl.release('qa');
  const out = {};
  const free = (x, z, y) => w.hasFloor(x, z) && !w.blocked(new T.Vector3(x, y, z), 0.45);
  const settle = (n = 120) => nk.step(n, 1 / 60);
  const here = () => pl.position.toArray().map((v) => +v.toFixed(1));
  const run = (name, place, keys = false) => {
    pl.teleport(new T.Vector3(0, 0, 95), Math.PI); settle(150); // a stretch of standing freely first
    puts.length = 0;
    place();
    if (keys) window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW' }));
    settle(keys ? 330 : 120);
    if (keys) window.dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyW' }));
    out[name] = { puts: puts.length, now: here(), floor: w.hasFloor(pl.position.x, pl.position.z), blockedNow: w.blocked(pl.position, 0.35), msg: puts[0] };
  };
  // a place with no floor (water, a hole), found on a 2 m grid near a floor
  let hole = null;
  for (let x = -90; x < 90 && !hole; x += 2) for (let z = -95; z < 95 && !hole; z += 2) if (!w.hasFloor(x, z) && w.hasFloor(x + 2, z)) hole = [x, z];
  out.hole = hole;
  if (hole) run('no floor', () => pl.position.set(hole[0], 0, hole[1]));
  // inside a solid: a collider's own middle
  let solid = null;
  for (let x = -90; x < 90 && !solid; x += 1) for (let z = -95; z < 95 && !solid; z += 1) { const p = new T.Vector3(x, w.ground(x, z), z); if (w.hasFloor(x, z) && w.blocked(p, 1.0) && w.blocked(p, 0.01)) solid = [x, p.y, z]; }
  out.solid = solid;
  if (solid) run('inside a solid', () => pl.position.set(solid[0], solid[1], solid[2]));
  run('below the world', () => pl.position.set(5, -300, 95));
  run('not a number', () => pl.position.set(NaN, 0, 95));
  // boxed in on open ground: a cell 0.9 m square, W held for 5 s
  let open = null;
  for (let x = -60; x < 60 && !open; x += 2) for (let z = -60; z < 100 && !open; z += 2) { const p = new T.Vector3(x, w.ground(x, z), z); if (w.hasFloor(x, z) && !w.blocked(p, 4) && Math.abs(w.ground(x + 3, z + 3) - p.y) < 0.05) open = [x, p.y, z]; }
  out.open = open;
  const [ox, oy, oz] = open;
  w.addBox(ox + 0.95, oz, 1, 3, 0); w.addBox(ox - 0.95, oz, 1, 3, 0); w.addBox(ox, oz - 0.95, 3, 1, 0); w.addBox(ox, oz + 0.95, 3, 1, 0);
  run('boxed in', () => { pl.position.set(ox, oy, oz); }, true);
  console.info = info;
  return JSON.stringify(out, null, 1);
})()
