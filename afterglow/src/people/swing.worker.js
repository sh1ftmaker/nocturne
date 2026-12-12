// Hair and cloth of the VRM mascots, off the main thread. The same sums as VRMSpringBoneManager of three-vrm, on plain
// arrays and without three.js (it is one more worker in a phone's memory). people/swing.js talks to it.
const bodies = new Map();

const mul = (o, oi, a, ai, b, bi) => { // affine 4x4, column by column
  for (let c = 0; c < 4; c++) {
    const x = b[bi + c * 4], y = b[bi + c * 4 + 1], z = b[bi + c * 4 + 2], w = c === 3 ? 1 : 0;
    for (let r = 0; r < 3; r++) o[oi + c * 4 + r] = a[ai + r] * x + a[ai + 4 + r] * y + a[ai + 8 + r] * z + a[ai + 12 + r] * w;
    o[oi + c * 4 + 3] = w;
  }
};
const compose = (o, oi, p, pi, q, qi, s, si) => {
  const x = q[qi], y = q[qi + 1], z = q[qi + 2], w = q[qi + 3], a = s[si], b = s[si + 1], c = s[si + 2];
  o[oi] = (1 - 2 * (y * y + z * z)) * a; o[oi + 1] = 2 * (x * y + w * z) * a; o[oi + 2] = 2 * (x * z - w * y) * a; o[oi + 3] = 0;
  o[oi + 4] = 2 * (x * y - w * z) * b; o[oi + 5] = (1 - 2 * (x * x + z * z)) * b; o[oi + 6] = 2 * (y * z + w * x) * b; o[oi + 7] = 0;
  o[oi + 8] = 2 * (x * z + w * y) * c; o[oi + 9] = 2 * (y * z - w * x) * c; o[oi + 10] = (1 - 2 * (x * x + y * y)) * c; o[oi + 11] = 0;
  o[oi + 12] = p[pi]; o[oi + 13] = p[pi + 1]; o[oi + 14] = p[pi + 2]; o[oi + 15] = 1;
};
let X = 0, Y = 0, Z = 0; // what the next three leave behind
const point = (m, i, x, y, z) => { X = m[i] * x + m[i + 4] * y + m[i + 8] * z + m[i + 12]; Y = m[i + 1] * x + m[i + 5] * y + m[i + 9] * z + m[i + 13]; Z = m[i + 2] * x + m[i + 6] * y + m[i + 10] * z + m[i + 14]; };
const turn = (m, i, x, y, z) => {
  X = m[i] * x + m[i + 4] * y + m[i + 8] * z; Y = m[i + 1] * x + m[i + 5] * y + m[i + 9] * z; Z = m[i + 2] * x + m[i + 6] * y + m[i + 10] * z;
  const l = Math.hypot(X, Y, Z) || 1; X /= l; Y /= l; Z /= l;
};
const back = (m, i, x, y, z) => { // the point in m's own space
  const a = m[i], b = m[i + 4], c = m[i + 8], d = m[i + 1], e = m[i + 5], f = m[i + 9], g = m[i + 2], h = m[i + 6], k = m[i + 10];
  x -= m[i + 12]; y -= m[i + 13]; z -= m[i + 14];
  const A = e * k - f * h, B = f * g - d * k, C = d * h - e * g, det = 1 / (a * A + b * B + c * C || 1e-12);
  X = (A * x + (c * h - b * k) * y + (b * f - c * e) * z) * det;
  Y = (B * x + (a * k - c * g) * y + (c * d - a * f) * z) * det;
  Z = (C * x + (b * g - a * h) * y + (a * e - b * d) * z) * det;
};

function add(b) {
  const n = b.joints.length;
  b.world = new Float64Array(b.count * 16);
  b.tail = new Float64Array(n * 3); b.prev = new Float64Array(n * 3);
  b.q = Float64Array.from(b.rest);
  b.m = new Float64Array(16); b.rigid = new Float64Array(n * 16); // parent space -> where the joint rests
  for (let i = 0; i < n; i++) compose(b.rigid, i * 16, b.pos, i * 3, b.rest, i * 4, b.scale, i * 3);
  bodies.set(b.id, b);
}

function place(b, i) {
  const j = b.joints[i], W = b.world;
  compose(b.m, 0, b.pos, i * 3, b.q, i * 4, b.scale, i * 3);
  mul(W, j.node * 16, W, j.parent * 16, b.m, 0);
}
const follow = (b, list) => { for (const f of list) mul(b.world, f.node * 16, b.world, f.parent * 16, f.local, 0); };

function rest(b) {
  const W = b.world;
  b.q.set(b.rest);
  for (let i = 0; i < b.joints.length; i++) {
    const j = b.joints[i], t = i * 3;
    place(b, i);
    follow(b, j.after);
    point(W, j.node * 16, b.child[t], b.child[t + 1], b.child[t + 2]);
    if (j.center >= 0) back(W, j.center * 16, X, Y, Z);
    b.tail[t] = b.prev[t] = X; b.tail[t + 1] = b.prev[t + 1] = Y; b.tail[t + 2] = b.prev[t + 2] = Z;
  }
}

function step(b, dt) {
  const W = b.world, { tail, prev } = b;
  for (let i = 0; i < b.joints.length; i++) {
    const j = b.joints[i], t = i * 3, w = j.node * 16, p = j.parent * 16;
    place(b, i);
    const bx = W[w + 12], by = W[w + 13], bz = W[w + 14];
    point(W, w, b.child[t], b.child[t + 1], b.child[t + 2]);
    const long = Math.hypot(X - bx, Y - by, Z - bz);
    const keep = 1 - j.drag;
    let x = tail[t] + (tail[t] - prev[t]) * keep, y = tail[t + 1] + (tail[t + 1] - prev[t + 1]) * keep, z = tail[t + 2] + (tail[t + 2] - prev[t + 2]) * keep;
    if (j.center >= 0) { point(W, j.center * 16, x, y, z); x = X; y = Y; z = Z; }
    turn(b.rigid, i * 16, b.axis[t], b.axis[t + 1], b.axis[t + 2]);
    turn(W, p, X, Y, Z);
    const s = j.stiff * dt, g = j.weight * dt;
    x += X * s + j.down[0] * g - bx; y += Y * s + j.down[1] * g - by; z += Z * s + j.down[2] * g - bz;
    let l = long / (Math.hypot(x, y, z) || 1);
    x = x * l + bx; y = y * l + by; z = z * l + bz;
    for (const c of j.hits) {
      const { shape: h, node } = b.colliders[c];
      point(W, node * 16, h.offset[0], h.offset[1], h.offset[2]);
      const cx = X, cy = Y, cz = Z;
      let dx = x - cx, dy = y - cy, dz = z - cz;
      if (h.tail) {
        // (as the library has it: the tail less the offset is taken through the collider's matrix, whose origin is the offset)
        const m = node * 16, a = h.tail[0] - h.offset[0], e = h.tail[1] - h.offset[1], f = h.tail[2] - h.offset[2];
        const ux = W[m] * a + W[m + 4] * e + W[m + 8] * f, uy = W[m + 1] * a + W[m + 5] * e + W[m + 9] * f, uz = W[m + 2] * a + W[m + 6] * e + W[m + 10] * f;
        const len2 = ux * ux + uy * uy + uz * uz, dot = ux * dx + uy * dy + uz * dz;
        if (dot > 0) { const k = dot >= len2 ? 1 : dot / len2; dx -= ux * k; dy -= uy * k; dz -= uz * k; }
      }
      const d = Math.hypot(dx, dy, dz) || 1e-9, gap = h.inside ? h.radius - j.radius - d : d - j.radius - h.radius;
      if (gap >= 0) continue;
      const push = ((h.inside ? -1 : 1) * -gap) / d;
      x += dx * push - bx; y += dy * push - by; z += dz * push - bz;
      l = long / (Math.hypot(x, y, z) || 1);
      x = x * l + bx; y = y * l + by; z = z * l + bz;
    }
    prev[t] = tail[t]; prev[t + 1] = tail[t + 1]; prev[t + 2] = tail[t + 2];
    if (j.center >= 0) { back(W, j.center * 16, x, y, z); tail[t] = X; tail[t + 1] = Y; tail[t + 2] = Z; } else { tail[t] = x; tail[t + 1] = y; tail[t + 2] = z; }
    // the turn from where it rests to where its tip has gone
    back(W, p, x, y, z);
    back(b.rigid, i * 16, X, Y, Z);
    l = Math.hypot(X, Y, Z) || 1; X /= l; Y /= l; Z /= l;
    const ax = b.axis[t], ay = b.axis[t + 1], az = b.axis[t + 2];
    let qw = ax * X + ay * Y + az * Z + 1, qx, qy, qz;
    if (qw < 1e-8) { qw = 0; if (Math.abs(ax) > Math.abs(az)) { qx = -ay; qy = ax; qz = 0; } else { qx = 0; qy = -az; qz = ay; } } else { qx = ay * Z - az * Y; qy = az * X - ax * Z; qz = ax * Y - ay * X; }
    l = 1 / Math.hypot(qx, qy, qz, qw); qx *= l; qy *= l; qz *= l; qw *= l;
    const r = i * 4, rx = b.rest[r], ry = b.rest[r + 1], rz = b.rest[r + 2], rw = b.rest[r + 3];
    b.q[r] = rx * qw + rw * qx + ry * qz - rz * qy;
    b.q[r + 1] = ry * qw + rw * qy + rz * qx - rx * qz;
    b.q[r + 2] = rz * qw + rw * qz + rx * qy - ry * qx;
    b.q[r + 3] = rw * qw - rx * qx - ry * qy - rz * qz;
    place(b, i);
    follow(b, j.after);
  }
}

self.onmessage = ({ data: m }) => {
  if (m.add) { add(m.add); return; }
  const b = bodies.get(m.id);
  if (!b) return;
  for (let i = 0; i < b.anchors.length; i++) for (let k = 0; k < 16; k++) b.world[b.anchors[i] * 16 + k] = m.at[i * 16 + k];
  follow(b, b.still);
  if (m.reset) rest(b);
  else {
    if (m.shift) for (let i = 0; i < b.joints.length; i++) if (b.joints[i].center < 0) for (let k = 0; k < 3; k++) { b.tail[i * 3 + k] += m.shift[k]; b.prev[i * 3 + k] += m.shift[k]; }
    for (let s = 0; s < m.steps; s++) step(b, m.dt / m.steps);
  }
  const q = m.q || new Float32Array(b.q.length);
  q.set(b.q);
  self.postMessage({ id: m.id, at: m.at, q, reset: m.reset }, [m.at.buffer, q.buffer]);
};
