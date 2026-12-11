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
//   phys.setGround(id, height)             the character's ground plane height (game y)
//   phys.teleport(id, pos, yaw)            keeps pose, height above ground and (turned) velocities
//   phys.reset(id, pos, yaw)               start standing again at pos
//   phys.despawn(id)
//
//   The guest's own body (puppet.js): spawn('guest', { pos, yaw, puppet: true, knock, brace }) makes a body
//   whose parts follow a pose instead of the controller:
//   phys.drive(id, pose)                   Float32Array, per body in BODY_NAMES order: position 3, quaternion 4,
//                                          velocity 3, angular velocity 3 (game frame), the pose shown now
//   phys.mode(id, mode)                    'puppet' (follow the pose), 'ragdoll' (the controller has it: command,
//                                          push, teleport... apply as for any character) or 'off' (out of the scene)
//   phys.takeHits(id) -> { mode, j: [x, y, z] N s received since the last call, block: [x, z] N s a heavier
//                          character pushed back with, peak, knocked } | null
//                                          a hit beyond `knock` N s (less the share `brace` against the body's own
//                                          motion) turns it to 'ragdoll' by itself; knocked says it happened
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

export async function createPhysics(opts = {}) {
  const base = new URL('../../', import.meta.url);
  const models = opts.models || {
    mascot: new URL('assets/physics/gpc_mascot_mlp_batched.onnx', base).href,
    guest: new URL('assets/physics/gpc_guest178_mlp_batched.onnx', base).href,
  };
  for (const k in models) models[k] = new URL(models[k], location.href).href;
  const maxBodies = opts.maxBodies || 32;
  const vendor = new URL(opts.vendor || new URL('vendor/', base).href, location.href).href;

  const worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' });
  const kinds = await new Promise((resolve, reject) => {
    worker.onmessage = e => {
      if (e.data.type === 'ready') resolve(e.data.kinds);
      else if (e.data.type === 'error') reject(new Error(e.data.message));
    };
    worker.onerror = e => reject(new Error(e.message || 'physics worker failed to load'));
    worker.postMessage({ type: 'init', models, maxBodies, characterCollision: opts.characterCollision !== false, vendor });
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
  const hits = new Map();            // puppet id -> what it received since takeHits()
  let clock = 0, lastNow = null, lag = 0;
  const out = { n: 0, ids: new Int32Array(maxBodies), data: new Float32Array(maxBodies * STRIDE), stride: STRIDE, t: 0, row: null };
  const rowOf = new Map();
  out.row = id => { const r = rowOf.get(id); return r === undefined ? -1 : r; };
  // frames that wanted a time before the previous step (early) or after the latest one (late, motion holds)
  const api = { kinds, stats: null, interp: { frames: 0, early: 0, late: 0, lag: 0 } };

  worker.onmessage = e => {
    const m = e.data;
    if (m.type === 'state') {
      if (latest) spareBuf = latest.buf;
      latest = m; latestUsed = false;
      api.stats = m.stats;
      tickPending = false;
      for (const p of m.puppets || []) {
        const h = hits.get(p.id);
        if (!h) { hits.set(p.id, p); continue; }
        h.mode = p.mode;
        h.j[0] += p.j[0]; h.j[1] += p.j[1]; h.j[2] += p.j[2];
        h.block[0] += p.block[0]; h.block[1] += p.block[1];
        h.peak = Math.max(h.peak, p.peak);
        h.knocked = h.knocked || p.knocked;
      }
      const w = waiters.get(m.seq);
      if (w) { waiters.delete(m.seq); w(); }
    } else if (m.type === 'idle') tickPending = false;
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
    spawn(kind, { pos = [0, 0, 0], yaw = 0, state = -1, puppet = false, knock = 0, brace = 0 } = {}) {
      if (!kinds[kind]) throw new Error(`physics: unknown kind ${kind}`);
      if (alive.size >= maxBodies) throw new Error(`physics: maxBodies (${maxBodies}) reached`);
      const id = nextId++;
      alive.set(id, kind);
      op({ op: 'spawn', id, kind, ...toP(pos), heading: yaw - HEADING_OFFSET, state, puppet, knock, brace });
      return id;
    },
    drive(id, pose) {
      // the pose shown now is where the body should be at the simulation time shown now
      if (alive.has(id)) op({ op: 'drive', id, d: pose.slice(), t: clock - api.interp.lag });
    },
    mode(id, mode) { if (alive.has(id)) op({ op: 'mode', id, mode }); },
    takeHits(id) {
      const h = hits.get(id);
      if (!h) return null;
      hits.delete(id);
      return h;
    },
    command(id, { speed = 0, yaw = 0 } = {}) {
      const k = kinds[alive.get(id)];
      if (!k) return;
      op({ op: 'command', id, speed: Math.max(k.speedMin, Math.min(k.speedMax, speed)), heading: yaw - HEADING_OFFSET });
    },
    push(id, body, f, seconds) {
      op({ op: 'push', id, body, f: [f[0], -f[2], f[1]], steps: Math.max(1, Math.round(seconds / CONTROL_DT)) });
    },
    impulse(id, body, j) { op({ op: 'impulse', id, body, f: [j[0], -j[2], j[1]] }); },
    setGround(id, height) { op({ op: 'ground', id, h: height }); },
    teleport(id, pos, yaw) { op({ op: 'teleport', id, ...toP(pos), heading: yaw - HEADING_OFFSET }); },
    reset(id, pos, yaw) { op({ op: 'reset', id, ...toP(pos), heading: yaw - HEADING_OFFSET }); },
    despawn(id) { if (alive.delete(id)) { op({ op: 'despawn', id }); hits.delete(id); } },
    resetStats() { op({ op: 'resetStats' }); },
    /** Contact tuning (worker.js TRIP, HEAVY; puppet.js DRIVE): { drive, trip, heavy }, each merged in. */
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
