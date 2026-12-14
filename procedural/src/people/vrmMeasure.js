// A VRM's outline in her T-pose, from every vertex she has. Plain arrays: it runs in core/backroom.worker.js, or in the
// park when there is none.

/**
 * d: { meshes: [{ position, skinIndex, skinWeight (attribute() of core/backroom.js), bones, bind, unbind, world (16
 *      numbers each, bones one after the other), every }], head, shoulder, hip, ribs, knee: [x, y, z] }
 * -> { floor, crown (straight above the head joint), top (of anything), out: how far chest, belly and skirt stand out
 *      before her spine, and the top of her shoulder pads }
 */
export function measureBody({ meshes, head, shoulder, hip, ribs, knee }) {
  const out = { chest: -Infinity, belly: -Infinity, skirt: -Infinity, pad: -Infinity };
  let floor = Infinity, crown = -Infinity, top = -Infinity;
  const half = Math.abs(shoulder[0] - head[0]);
  for (const { position: p, skinIndex: si, skinWeight: sw, bones, bind, unbind, world, every } of meshes) {
    for (let i = 0; i < p.count; i += every) {
      let o = i * p.stride + p.offset;
      let x = p.array[o] * p.unit, y = p.array[o + 1] * p.unit, z = p.array[o + 2] * p.unit, t = 0, u = 0;
      const by = (m, k) => {
        t = m[k] * x + m[k + 4] * y + m[k + 8] * z + m[k + 12];
        u = m[k + 1] * x + m[k + 5] * y + m[k + 9] * z + m[k + 13];
        z = m[k + 2] * x + m[k + 6] * y + m[k + 10] * z + m[k + 14];
        x = t; y = u;
      };
      if (si) {
        by(bind, 0);
        const x0 = x, y0 = y, z0 = z;
        let X = 0, Y = 0, Z = 0;
        for (let k = 0; k < 4; k++) {
          const w = sw.array[i * sw.stride + sw.offset + k] * sw.unit;
          if (!w) continue;
          x = x0; y = y0; z = z0;
          by(bones, si.array[i * si.stride + si.offset + k] * 16);
          X += x * w; Y += y * w; Z += z * w;
        }
        x = X; y = Y; z = Z;
        by(unbind, 0);
      }
      by(world, 0);
      if (y < floor) floor = y;
      if (y > top) top = y;
      const ax = Math.abs(x - head[0]);
      if (ax < half * 0.95) {
        const band = y > shoulder[1] ? null : y > ribs[1] ? 'chest' : y > hip[1] ? 'belly' : y > knee[1] ? 'skirt' : null;
        if (band && z > out[band]) out[band] = z;
      }
      if (Math.abs(ax - half) < 0.05 && Math.abs(z - shoulder[2]) < 0.07 && y > out.pad) out.pad = y;
      if (y > crown && Math.hypot(x - head[0], z - head[2]) < 0.05) crown = y;
    }
  }
  return { floor, crown, top, out };
}
