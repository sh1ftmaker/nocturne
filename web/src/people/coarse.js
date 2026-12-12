// The coarse copy of a body part, for people/farbody.js: plain arrays, worked out in core/backroom.worker.js.
const UVQ = 48; // texture coordinates closer than about a 48th of the texture may merge

/** d: the geometry's attributes (attribute() of core/backroom.js), index, groups, and cell, the grid's step in its own units. */
/** The geometry with its vertices merged per grid cell (and per leading bone and material, so that legs and
 *  fingers that touch in the bind pose do not weld into one). */
export function coarse({ position: pos, normal: nor, uv, color: col, skinIndex: si, skinWeight: sw, index, groups: own, cell }) {
  const count = index ? index.length : pos.count;
  const at = index ? (i) => index[i] : (i) => i;
  const get = (a, i, k) => a.array[i * a.stride + a.offset + k] * a.unit;
  const groups = own.length ? own : [{ start: 0, count, materialIndex: 0 }];
  const cells = new Map(); // grid cell -> [x, y, z, n]: where all its vertices come to lie
  const made = new Map(); // cell + bone + material -> new vertex
  const P = [], N = [], U = [], C = [], SI = [], SW = [], cellOf = [], out = [], outGroups = [];
  const bone = (i) => {
    if (!si) return 0;
    let best = 0, w = -1;
    for (let k = 0; k < 4; k++) { const x = get(sw, i, k); if (x > w) { w = x; best = get(si, i, k); } }
    return best;
  };
  const vertex = (i, material) => {
    const x = get(pos, i, 0), y = get(pos, i, 1), z = get(pos, i, 2);
    const ck = `${Math.floor(x / cell)},${Math.floor(y / cell)},${Math.floor(z / cell)}`;
    let c = cells.get(ck);
    if (!c) cells.set(ck, c = [0, 0, 0, 0]);
    // texture seams stay apart: vertices only merge when their texture coordinates are close as well (they
    // still share the cell's position, so no cracks open), else one cell's texture spot smears over her
    const key = uv ? `${ck},${bone(i)},${material},${Math.round(get(uv, i, 0) * UVQ)},${Math.round(get(uv, i, 1) * UVQ)}`
      : `${ck},${bone(i)},${material}`;
    let v = made.get(key);
    if (v === undefined) {
      v = cellOf.length;
      made.set(key, v);
      cellOf.push(c);
      N.push(0, 0, 0);
      if (uv) U.push(get(uv, i, 0), get(uv, i, 1));
      if (col) for (let k = 0; k < col.size; k++) C.push(get(col, i, k));
      if (si) for (let k = 0; k < 4; k++) { SI.push(get(si, i, k)); SW.push(get(sw, i, k)); }
    }
    c[0] += x; c[1] += y; c[2] += z; c[3]++;
    if (nor) for (let k = 0; k < 3; k++) N[v * 3 + k] += get(nor, i, k);
    return v;
  };
  for (const g of groups) {
    const start = out.length, seen = new Set(), old = new Map();
    const end = Math.min(count, g.start + g.count);
    for (let t = g.start; t + 2 < end; t += 3) {
      const tri = [0, 0, 0];
      for (let k = 0; k < 3; k++) {
        const i = at(t + k);
        let v = old.get(i);
        if (v === undefined) old.set(i, v = vertex(i, g.materialIndex ?? 0));
        tri[k] = v;
      }
      const [a, b, c] = tri;
      if (a === b || b === c || a === c) continue;
      if (cellOf[a] === cellOf[b] || cellOf[b] === cellOf[c] || cellOf[a] === cellOf[c]) continue; // no area left
      // one of each, facing each way (two layers that became one sheet stay visible from both sides)
      const key = a < b && a < c ? `${a},${b},${c}` : b < c ? `${b},${c},${a}` : `${c},${a},${b}`;
      if (seen.has(key)) continue;
      seen.add(key);
      out.push(a, b, c);
    }
    outGroups.push({ start, count: out.length - start, materialIndex: g.materialIndex ?? 0 });
  }
  const n = cellOf.length;
  for (let v = 0; v < n; v++) {
    const c = cellOf[v];
    P.push(c[0] / c[3], c[1] / c[3], c[2] / c[3]);
    const len = Math.hypot(N[v * 3], N[v * 3 + 1], N[v * 3 + 2]);
    if (len < 1e-4) { N[v * 3] = N[v * 3 + 2] = 0; N[v * 3 + 1] = 1; } else for (let k = 0; k < 3; k++) N[v * 3 + k] /= len;
  }
  return {
    position: Float32Array.from(P), normal: nor && Float32Array.from(N), uv: uv && Float32Array.from(U), color: col && Float32Array.from(C), colorSize: col?.size,
    skinIndex: si && Uint16Array.from(SI), skinWeight: si && Float32Array.from(SW), index: n > 65535 ? Uint32Array.from(out) : Uint16Array.from(out), groups: own.length ? outGroups : [],
  };
}
