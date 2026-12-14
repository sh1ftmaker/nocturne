// What lies under a few points: the first upward-facing surface of one mesh below each. Plain arrays (it runs in
// core/backroom.worker.js). One pass over the triangles for all the points, not a ray through all of them for each.

/** d: { position (attribute() of core/backroom.js), index, matrix (world, 16 numbers), points: [x, y, z, ...], reach }
 *  -> Float32Array: for each point the height of the highest such surface less than `reach` below it, or NaN */
export function dropOnto({ position: p, index, matrix: m, points, reach }) {
  const n = points.length / 3, best = new Float32Array(n).fill(NaN);
  const X = new Float32Array(p.count), Y = new Float32Array(p.count), Z = new Float32Array(p.count);
  for (let i = 0; i < p.count; i++) {
    const o = i * p.stride + p.offset, x = p.array[o] * p.unit, y = p.array[o + 1] * p.unit, z = p.array[o + 2] * p.unit;
    X[i] = m[0] * x + m[4] * y + m[8] * z + m[12];
    Y[i] = m[1] * x + m[5] * y + m[9] * z + m[13];
    Z[i] = m[2] * x + m[6] * y + m[10] * z + m[14];
  }
  const flip = m[0] * (m[5] * m[10] - m[6] * m[9]) - m[4] * (m[1] * m[10] - m[2] * m[9]) + m[8] * (m[1] * m[6] - m[2] * m[5]) < 0 ? -1 : 1;
  const count = index ? index.length : p.count;
  for (let t = 0; t + 2 < count; t += 3) {
    const a = index ? index[t] : t, b = index ? index[t + 1] : t + 1, c = index ? index[t + 2] : t + 2;
    const ax = X[a], az = Z[a], bx = X[b], bz = Z[b], cx = X[c], cz = Z[c];
    const x0 = Math.min(ax, bx, cx), x1 = Math.max(ax, bx, cx), z0 = Math.min(az, bz, cz), z1 = Math.max(az, bz, cz);
    let up = 0;
    for (let i = 0; i < n; i++) {
      const x = points[i * 3], z = points[i * 3 + 2];
      if (x < x0 || x > x1 || z < z0 || z > z1) continue;
      if (!up) {
        const ux = bx - ax, uy = Y[b] - Y[a], uz = bz - az, vx = cx - ax, vy = Y[c] - Y[a], vz = cz - az;
        const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        up = (flip * ny) / (Math.hypot(nx, ny, nz) || 1) > 0.5 ? 1 : -1;
      }
      if (up < 0) break;
      const d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz);
      if (Math.abs(d) < 1e-12) break;
      const u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d, v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d, w = 1 - u - v;
      if (u < 0 || v < 0 || w < 0) continue;
      const h = u * Y[a] + v * Y[b] + w * Y[c], y = points[i * 3 + 1];
      if (h < y - 0.3 && h > y - reach && !(h <= best[i])) best[i] = h;
    }
  }
  return best;
}
