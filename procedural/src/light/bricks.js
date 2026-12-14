// The baked light of a generated park (parkgen/backends/light/bake.cpp) on the page: one 3D texture made of bricks of 8 m. Each holds
// corner samples every 1 m (where guests walk), 2 m (other surfaces) or 4 m (empty air), twice: picture A = bounced light and openness to
// the sky, picture B behind it = direction and light in the air. Behind both lies the directory, where each brick is, so the materials
// still need a single texture for all of it (an iPhone has 16, and they use every one). On the border of two bricks both show the same.
// light/baked.js and light/bake.worker.js are patched at export to use this (parkgen/backends/bake.py).
export const BRICK = 8, AIR = 4;                       // metres

// uNkVol0 = corner, 1 when it is there; uNkVol1 = 1 / size, how far a surface looks out along its normal (x 1.3)
// nkVolB reads the place nkVolA was asked for last: every caller asks both about the same one
export const BRICK_PARS = /* glsl */`
uniform mediump sampler3D uNkVol; uniform vec4 uNkVol0; uniform vec4 uNkVol1;
vec3 nkVolP = vec3( 0.0 ); float nkVolD = 0.5;
vec4 nkVolA( vec3 p ) {
  vec3 T = vec3( textureSize( uNkVol, 0 ) ), n = floor( 1.0 / ( uNkVol1.xyz * 8.0 ) + 0.5 ), b = clamp( p, 0.0, 0.99999 ) * n, i = min( floor( b ), n - 1.0 );
  float D = floor( ( T.z - n.z ) * 0.5 + 0.5 );
  vec4 e = floor( texelFetch( uNkVol, ivec3( i.xy, i.z + 2.0 * D ), 0 ) * 255.0 + 0.5 );
  float far = floor( e.w * 0.25 ), k = e.w - far * 4.0;
  nkVolP = ( vec3( e.xy, e.z + far * 256.0 ) + 0.5 + ( b - i ) * ( k < 0.5 ? 8.0 : k < 1.5 ? 4.0 : 2.0 ) ) / T; nkVolD = D / T.z;
  return texture( uNkVol, nkVolP );
}
vec4 nkVolB( vec3 p ) { return texture( uNkVol, nkVolP + vec3( 0.0, 0.0, nkVolD ) ); }
`;

/** volume.bin, unzipped -> the texture's bytes, its size, where it lies, and how much light hangs in the air on a 4 m grid */
export function unpackBricks(u8) {
  const f = new Float32Array(u8.buffer, u8.byteOffset, 3), h = new Uint32Array(u8.buffer, u8.byteOffset + 12, 9), [nx, ny, nz, w, deep, n1, n2, n4] = h, many = nx * ny * nz, depth = deep * 2 + nz;
  const data = new Uint8Array(w * w * depth * 4), dir = u8.subarray(48, 48 + many * 4), air = u8.subarray(48 + many * 4, 48 + many * 12);
  for (let z = 0, i = 0; z < nz; z++) for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++, i += 4) data.set(dir.subarray(i, i + 4), (((2 * deep + z) * w + y) * w + x) * 4);
  let q = 48 + many * 12; const half = w * w * deep * 4;
  for (let c = 0; c < 8; c++) {
    let before = 0, z0 = 0; const to = (c >> 2) * half + (c & 3);
    for (const [n, count] of [[9, n1], [5, n2], [3, n4]]) {
      const row = Math.floor(w / n), layer = row * row;
      for (let k = 0; k < count; k++) {
        const ox = (k % row) * n, oy = (Math.floor(k / row) % row) * n, oz = z0 + Math.floor(k / layer) * n; let first = 0;
        for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) {
          let o = (((oz + z) * w + oy + y) * w + ox) * 4 + to, a = y ? data[o - w * 4] : z ? data[o - w * w * 4] : before;
          for (let x = 0; x < n; x++, o += 4) data[o] = a = (a + u8[q++]) & 255;
          if (!y && !z) first = data[(((oz * w) + oy) * w + ox) * 4 + to];
        }
        before = first;
      }
      z0 += Math.ceil(count / layer) * n;
    }
  }
  const glow = new Float32Array(air.length); for (let i = 0; i < glow.length; i++) glow[i] = (2 ** ((air[i] / 255) * 10.3242) - 1) / 40;
  return { data, w, depth, usual: new Float32Array(u8.buffer, u8.byteOffset + 44, 1)[0], at: [f[0], f[1], f[2]], size: [nx * BRICK, ny * BRICK, nz * BRICK], glow };
}

/** light in the air at a place, smoothed between the points of the 4 m grid; -1 outside it */
export function airAt({ glow, at, size }) {
  const [w, h, d] = size.map((s) => s / AIR);
  return (x, y, z) => {
    const fx = (x - at[0]) / AIR - 0.5, fy = (y - at[1]) / AIR - 0.5, fz = (z - at[2]) / AIR - 0.5; if (!(fx >= 0 && fy >= 0 && fz >= 0 && fx < w - 1 && fy < h - 1 && fz < d - 1)) return -1;
    const i = fx | 0, j = fy | 0, k = fz | 0; let s = 0;
    for (let c = 0; c < 8; c++) { const a = c & 1, b = (c >> 1) & 1, e = c >> 2; s += glow[((k + e) * h + j + b) * w + i + a] * (a ? fx - i : 1 - fx + i) * (b ? fy - j : 1 - fy + j) * (e ? fz - k : 1 - fz + k); }
    return s;
  };
}
