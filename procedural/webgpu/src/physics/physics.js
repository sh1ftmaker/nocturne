// Physics characters (mascots and guests) driven by trained controllers, run in a Web Worker.
//
// One PhysX scene and one ONNX Runtime session per kind live in the worker (worker.js); the main thread only
// queues commands and interpolates the pose records it gets back. Nothing is fetched until createPhysics() is
// called: PhysX (5.3 MB wasm + 4.8 MB js), ONNX Runtime (12.7 MB wasm) and one 5.6 MB model per kind.
//
// API
//   const phys = await createPhysics({ models: { mascot: url, guest: url }, maxBodies = 32,
//                                      characterCollision = true, vendor })   // defaults: web/assets/physics, web/vendor
//   phys.kinds[kind]                  { standHeight, mass, speedMin, speedMax, bodies: [{ name, mass, geoms }] }
//                                     geoms in the body's game frame: { type: 'capsule', radius, from, to } |
//                                     { type: 'sphere', radius, pos } | { type: 'box', pos, half }
//   phys.spawn(kind, { pos, yaw }) -> id   standing start state; pos = [x, y, z] game, y = ground height there
//   phys.command(id, { speed, yaw })       target speed (m/s) along game yaw; speed 0 = stand facing yaw.
//                                          Speed is clamped to the kind's trained range.
//   phys.push(id, bodyName, force, seconds)  constant force [x, y, z] (game frame, N) for whole 30 Hz steps
//   phys.impulse(id, bodyName, impulse)    one impulse [x, y, z] (N s) at the next step
//   phys.wall(id, x, z, nx, nz, deep)      an edge the body may not cross: through x, z, its free side towards nx, nz. Send it
//                                          again while it matters (it lapses after a quarter of a second); null ends it
//   phys.shove(id, x, z)                   so much speed (m/s) for the whole body at once; it does not tip it
//   phys.setGround(id, height, x, z, sx, sz)  the character's ground plane: its height (game y), at x, z, and how much it rises
//                                          a metre along x and z (left out: level). phys.slopes[kind]: may it have a slope
//   phys.teleport(id, pos, yaw)            keeps pose, height above ground and (turned) velocities
//   phys.reset(id, pos, yaw)               start standing again at pos
//   phys.despawn(id)
//
//   phys.hold(id, points, by)              somebody has hold of the character: it goes limp and all but weightless and hangs from
//                                          points = [{ link: body name, p: [x, y, z], q: [x, y, z, w] or null, k: stiffness }]
//                                          (game frame, sent every frame); by: ids it does not collide with. null lets go; firm: it
//                                          pulls itself together into standing, to be put down
//   phys.arms(id, to, sides)               joint targets for the arms instead of the controller's: right shoulder
//                                          x y z and elbow, then left (rad, retarget.js readArms); sides 1 right,
//                                          2 left, 3 both; null gives them back. The legs keep the balance
//   phys.loadMoves(kinds)                  fetches the whole-body clips (moves.js) of these kinds; about 5.4 MB each
//   phys.moves[kind]                       once they are there: [{ name, as, seconds }], as: what it is good for
//   phys.move(id, name)                    play that clip with the whole body from where it stands, balancing; null
//                                          leaves off. It stops by itself at the end, or when knocked over
//   spawn(..., hero: true)                 the guest's own body: shoulders through (worker.js HERO)
//   phys.frame(now) -> state               call once per rendered frame with performance.now(); advances the
//                                          worker in real time and interpolates between the last two physics steps.
//                                          frame() without an argument returns the latest step as is.
//   phys.advance(steps) -> Promise<state>  step the worker by hand (tests, benchmarks); do not mix with frame(now)
//   phys.stats                             worker totals: { steps, obs, infer, apply, physics, total (ms), resets }
//   phys.interp                            { frames, early, late, lag (s) }: how well frame(now) interpolates
//   phys.dispose()
//
//   state = { n, ids: Int32Array, data: Float32Array, stride: STRIDE, t, row(id) -> row index or -1 }
//   row r of data, at r * STRIDE: 15 bodies in BODY_NAMES order, each [px, py, pz, qx, qy, qz, qw];
//   then root velocity [vx, vy, vz] at OFF_VEL, down at OFF_DOWN, gettingUp at OFF_UP (1 or 0).
//   data and ids are reused by the next frame() call.
//
// Frames: game is Y-up, yaw forward = (sin yaw, 0, cos yaw). Physics is Z-up; p_g = (x, z, -y)_p and
// q_g = T q_p T^-1 = (qx, qz, -qy, qw)_p, so a body in its MJCF zero pose has the identity quaternion.
// Physics characters face +x_p at heading 0, which is game yaw PI/2: heading = yaw - PI/2.
//
// down: root below half the standing root height above its ground. gettingUp: has been down and is not yet
// back above 0.85 of standing height with the torso upright for 0.3 s.
//
// Ground: each character has its own static box (8 x 8 m, top at its ground height) that follows it, filtered
// so only that character touches it. Characters collide with each other and with their own links (as in
// training). Up to 30 characters have separate ground filters; beyond that two characters share one and could
// touch each other's ground box when they come within ~5 m at different heights.

export const BODY_NAMES = [
  'pelvis', 'torso', 'head', 'right_upper_arm', 'right_lower_arm', 'right_hand', 'left_upper_arm', 'left_lower_arm',
  'left_hand', 'right_thigh', 'right_shin', 'right_foot', 'left_thigh', 'left_shin', 'left_foot',
];
export const OFF_VEL = 105, OFF_DOWN = 108, OFF_UP = 109, STRIDE = 110;
export const CONTROL_DT = 1 / 30;

// Worker record layout (worker.js): prev pose (108), cur pose (108), down, gettingUp.
const POSE = 108, REC = 2 * POSE + 2;
const HEADING_OFFSET = Math.PI / 2;
const BODY = { mascot: 'mascot', guest: 'guest178' }; // the trained body of a kind
// Which controllers have learnt to walk on slopes and to bump into walls (physics/NOTES.md section 9); the others get level ground.
const SLOPES = { mascot: false, guest: true };

export async function createPhysics(opts = {}) {
  const base = new URL('../../../../', import.meta.url);
  const models = opts.models || {
    mascot: new URL('assets/physics/gpc_mascot_mlp_batched.onnx', base).href,
    guest: new URL('assets/physics/gpc_guest178_mlp_batched.onnx', base).href,
  };
  for (const k in models) models[k] = new URL(models[k], location.href).href;
  const slopes = { ...(opts.slopes || SLOPES) };
  const slopeModels = {};
  if (slopes.guest && !opts.models) slopeModels.guest = new URL('assets/physics/gpc_guest_ground_mlp_batched.onnx', base).href;
  const maxBodies = opts.maxBodies || 32;
  const vendor = new URL(opts.vendor || new URL('vendor/', base).href, location.href).href;

  const worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' });
  const kinds = await new Promise((resolve, reject) => {
    worker.onmessage = e => {
      if (e.data.type === 'ready') resolve(e.data.kinds);
      else if (e.data.type === 'error') reject(new Error(e.data.message));
    };
    worker.onerror = e => reject(new Error(e.message || 'physics worker failed to load'));
    worker.postMessage({ type: 'init', models, slopeModels, maxBodies, characterCollision: opts.characterCollision !== false, vendor });
  });

  let nextId = 1, seq = 0;
  const alive = new Map();           // id -> kind
  let ops = [];
  let flushQueued = false;
  let latest = null;                 // last state message
  let latestUsed = false;
  let spareBuf = null;
  let tickPending = false;
  const waiters = new Map();         // seq -> resolve, for advance()
  let clock = 0, lastNow = null, lag = 0;
  const out = { n: 0, ids: new Int32Array(maxBodies), data: new Float32Array(maxBodies * STRIDE), stride: STRIDE, t: 0, row: null };
  const rowOf = new Map();
  out.row = id => { const r = rowOf.get(id); return r === undefined ? -1 : r; };
  // frames that wanted a time before the previous step (early) or after the latest one (late, motion holds)
  const api = { slopes, moves: {}, kinds, stats: null, interp: { frames: 0, early: 0, late: 0, lag: 0 } };

  worker.onmessage = e => {
    const m = e.data;
    if (m.type === 'state') {
      if (latest) spareBuf = latest.buf;
      latest = m; latestUsed = false;
      api.stats = m.stats;
      tickPending = false;
      const w = waiters.get(m.seq);
      if (w) { waiters.delete(m.seq); w(); }
    } else if (m.type === 'idle') tickPending = false;
    else if (m.type === 'moves') api.moves[m.kind] = m.list;
    else if (m.type === 'error') console.error('physics worker:', m.message);
  };

  function flush() {
    flushQueued = false;
    if (!ops.length) return;
    worker.postMessage({ type: 'ops', ops });
    ops = [];
  }
  function op(o) {
    ops.push(o);
    if (!flushQueued) { flushQueued = true; queueMicrotask(flush); }
  }
  function go(msg) {
    flush();
    msg.type = 'go'; msg.seq = ++seq;
    if (spareBuf) { msg.buf = spareBuf; spareBuf = null; worker.postMessage(msg, [msg.buf]); }
    else worker.postMessage(msg);
    return msg.seq;
  }
  const toP = p => ({ x: p[0], y: -p[2], h: p[1] });

  function interpolate(alpha) {
    const L = latest;
    rowOf.clear();
    if (!L) { out.n = 0; return out; }
    const f = new Float32Array(L.buf);
    const d = out.data;
    let n = 0;
    for (let i = 0; i < L.n; i++) {
      const id = L.ids[i];
      if (!alive.has(id)) continue;
      const a = i * REC, b = a + POSE, o = n * STRIDE;
      for (let k = 0; k < 15; k++) {
        const pa = a + k * 7, pb = b + k * 7, po = o + k * 7;
        d[po] = f[pa] + (f[pb] - f[pa]) * alpha;
        d[po + 1] = f[pa + 1] + (f[pb + 1] - f[pa + 1]) * alpha;
        d[po + 2] = f[pa + 2] + (f[pb + 2] - f[pa + 2]) * alpha;
        // nlerp along the short arc
        const s = (f[pa + 3] * f[pb + 3] + f[pa + 4] * f[pb + 4] + f[pa + 5] * f[pb + 5] + f[pa + 6] * f[pb + 6]) < 0 ? -1 : 1;
        const ia = 1 - alpha, ib = alpha * s;
        const x = f[pa + 3] * ia + f[pb + 3] * ib, y = f[pa + 4] * ia + f[pb + 4] * ib;
        const z = f[pa + 5] * ia + f[pb + 5] * ib, w = f[pa + 6] * ia + f[pb + 6] * ib;
        const inv = 1 / Math.sqrt(x * x + y * y + z * z + w * w);
        d[po + 3] = x * inv; d[po + 4] = y * inv; d[po + 5] = z * inv; d[po + 6] = w * inv;
      }
      for (let k = 0; k < 3; k++) d[o + OFF_VEL + k] = f[a + 105 + k] + (f[b + 105 + k] - f[a + 105 + k]) * alpha;
      d[o + OFF_DOWN] = f[a + 2 * POSE];
      d[o + OFF_UP] = f[a + 2 * POSE + 1];
      out.ids[n] = id;
      rowOf.set(id, n);
      n++;
    }
    out.n = n;
    out.t = L.tPrev + (L.t - L.tPrev) * alpha;
    return out;
  }

  Object.assign(api, {
    spawn(kind, { pos = [0, 0, 0], yaw = 0, state = -1, hero = false } = {}) {
      if (!kinds[kind]) throw new Error(`physics: unknown kind ${kind}`);
      if (alive.size >= maxBodies) throw new Error(`physics: maxBodies (${maxBodies}) reached`);
      const id = nextId++;
      alive.set(id, kind);
      op({ op: 'spawn', id, kind, ...toP(pos), heading: yaw - HEADING_OFFSET, state, hero });
      return id;
    },
    hold(id, points, by = [], firm = false) {
      if (alive.has(id)) op({ op: 'hold', id, by, firm, points: points && points.map((h) => ({ link: h.link, k: h.k, p: [h.p[0], -h.p[2], h.p[1]], q: h.q && [h.q[0], -h.q[2], h.q[1], h.q[3]] })) });
    },
    /** Kept on its feet, whatever runs into it (a mascot who has hold of the guest). */
    steady(id, on) { if (alive.has(id)) op({ op: 'steady', id, on }); },
    arms(id, to, sides = 3) { if (alive.has(id)) op({ op: 'arms', id, to: to ? to.slice() : null, sides }); },
    loadMoves(which = Object.keys(kinds)) {
      const url = (f) => new URL(`assets/physics/${f}`, base).href;
      const files = {};
      for (const kind of which) files[kind] = { model: url(`moves_${BODY[kind]}.onnx`), clips: url(`moves_${BODY[kind]}.bin`) };
      worker.postMessage({ type: 'loadMoves', files });
    },
    move(id, clip) { if (alive.has(id)) op({ op: 'move', id, clip }); },
    command(id, { speed = 0, yaw = 0 } = {}) {
      const k = kinds[alive.get(id)];
      if (!k) return;
      op({ op: 'command', id, speed: Math.max(k.speedMin, Math.min(k.speedMax, speed)), heading: yaw - HEADING_OFFSET });
    },
    push(id, body, f, seconds) {
      op({ op: 'push', id, body, f: [f[0], -f[2], f[1]], steps: Math.max(1, Math.round(seconds / CONTROL_DT)) });
    },
    impulse(id, body, j) { op({ op: 'impulse', id, body, f: [j[0], -j[2], j[1]] }); },
    wall(id, x, z, nx, nz, deep = 0) { if (alive.has(id)) op({ op: 'wall', id, w: x === null ? null : [x, -z, nx, -nz, deep] }); },
    shove(id, x, z) { op({ op: 'shove', id, x, y: -z }); },
    setGround(id, height, x, z = 0, sx = 0, sz = 0) { op({ op: 'ground', id, h: height, x, y: -z, sx, sy: -sz }); },
    teleport(id, pos, yaw) { op({ op: 'teleport', id, ...toP(pos), heading: yaw - HEADING_OFFSET }); },
    reset(id, pos, yaw) { op({ op: 'reset', id, ...toP(pos), heading: yaw - HEADING_OFFSET }); },
    despawn(id) { if (alive.delete(id)) { op({ op: 'despawn', id }); } },
    resetStats() { op({ op: 'resetStats' }); },
    /** Contact tuning (worker.js HERO): { hero }, merged in. */
    tune(t) { op({ op: 'tune', ...t }); },

    frame(now) {
      if (now === undefined) return interpolate(1);
      if (lastNow === null) lastNow = now;
      clock += Math.min(0.1, Math.max(0, (now - lastNow) / 1000));
      lastNow = now;
      // the worker cannot keep up (or was stalled): let the clock wait for it
      if (latest && clock - latest.t > 0.25) clock = latest.t + 0.25;
      if (latest && !latestUsed && latest.target !== undefined) {
        // how far behind the request this result is consumed: fast rise, slow decay
        const age = clock - latest.target;
        lag = age > lag ? age : lag + (age - lag) * 0.05;
        latestUsed = true;
      }
      if (!tickPending) { tickPending = true; go({ target: clock }); }
      if (!latest) return interpolate(1);
      const rt = clock - CONTROL_DT - lag;
      const span = latest.t - latest.tPrev;
      const a = span > 0 ? (rt - latest.tPrev) / span : 1;
      const ip = api.interp;
      ip.frames++; if (a < 0) ip.early++; else if (a > 1) ip.late++;
      ip.lag = CONTROL_DT + lag;
      return interpolate(Math.max(0, Math.min(1, a)));
    },
    advance(steps = 1) {
      return new Promise(resolve => {
        const s = go({ advance: steps });
        waiters.set(s, () => resolve(interpolate(1)));
      });
    },
    dispose() { worker.terminate(); alive.clear(); },
  });
  return api;
}
