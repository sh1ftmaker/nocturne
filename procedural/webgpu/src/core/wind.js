// The wind of a generated park (parkgen/motion.py): one field, a function of place and clock, that everything that swings, drifts
// or smokes reads, so that a gust is seen coming down the street. The maps hold, for every 2 m of ground, which way the wind blows
// there (along the streets) and how much of it gets there, how far down the streets that is from where a gust enters the park,
// and how high the ground lies.
//   GLSL   put WIND_PARS into a shader, wind.uniforms into its uniforms:  vec4 w = windAt( worldPosition );
//   JS     wind.at(x, y, z) or wind.at(x, y, z, seconds)                 -> { x, z, strength, far }
// xy / x, z: direction; z / strength: 0 still .. about 1.4 in a strong gust in the market; w / far: metres from the source.
import * as THREE from 'three';

export const SPEED = 7.5;                              // metres a second at which a gust travels
// how strong it blows at a moment, where the gusts enter: sums of long waves that never line up the same way twice
const gust = (u) => {
  const a = 0.5 + 0.5 * Math.sin(u * 0.5712), b = 0.5 + 0.5 * Math.sin(u * 0.3632 + 1.3), c = 0.5 + 0.5 * Math.sin(u * 0.1532 + 4);
  return 0.16 + a * a * (0.45 + 0.75 * b) * (0.35 + 0.85 * c) * (0.8 + 0.2 * Math.sin(u * 1.83));
};

export const WIND_PARS = /* glsl */`
#ifndef PARK_WIND
#define PARK_WIND
uniform highp sampler2D uWindMap; uniform vec4 uWindRect; uniform vec4 uWind;    // x0, z0, 1 / width, 1 / depth; seconds, strength, direction above the roofs
float windGust( float u ) {
  float a = 0.5 + 0.5 * sin( u * 0.5712 ), b = 0.5 + 0.5 * sin( u * 0.3632 + 1.3 ), c = 0.5 + 0.5 * sin( u * 0.1532 + 4.0 );
  return 0.16 + a * a * ( 0.45 + 0.75 * b ) * ( 0.35 + 0.85 * c ) * ( 0.8 + 0.2 * sin( u * 1.83 ) );
}
vec4 windAt( vec3 p ) {
  vec4 m = textureLod( uWindMap, ( p.xz - uWindRect.xy ) * uWindRect.zw, 0.0 );
  float high = smoothstep( 14.0, 24.0, p.y - m.w ), g = length( m.xy );
  vec2 d = mix( m.xy / max( g, 0.01 ), uWind.zw, high );
  return vec4( d / max( length( d ), 0.01 ), windGust( uWind.x - m.z / ${SPEED.toFixed(1)} ) * mix( g, max( g, 0.6 ), high ) * uWind.y, m.z );
}
#endif
`;

/** The maps of data/motion.bin as textures: { wind, mist, color, neon } */
export function mapsOf(J, buffer) {
  const { w, h, layers } = J.map, raw = new Int16Array(buffer), half = THREE.DataUtils.toHalfFloat, out = {}, size = w * h * 4;
  layers.forEach(([name, ...scale], l) => {
    const values = new Float32Array(size), data = new Uint16Array(size);
    for (let i = 0; i < size; i++) data[i] = half(values[i] = raw[l * size + i] / scale[i % 4]);
    const t = new THREE.DataTexture(data, w, h, THREE.RGBAFormat, THREE.HalfFloatType);
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.needsUpdate = true;
    out[name] = { texture: t, values };
  });
  return out;
}

export function createWind(J, maps) {
  const { x, z, w, h, cell } = J.map, V = maps.wind.values;
  const uniforms = {
    uWindMap: { value: maps.wind.texture }, uWindRect: { value: new THREE.Vector4(x, z, 1 / (w * cell), 1 / (h * cell)) },
    uWind: { value: new THREE.Vector4(0, 1, J.blows[0], J.blows[1]) },
  };
  const read = (values, px, pz, c) => {
    const u = Math.min(w - 1.001, Math.max(0, (px - x) / cell - 0.5)), v = Math.min(h - 1.001, Math.max(0, (pz - z) / cell - 0.5));
    const i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, k = (j * w + i) * 4 + c;
    return (values[k] * (1 - a) + values[k + 4] * a) * (1 - b) + (values[k + w * 4] * (1 - a) + values[k + w * 4 + 4] * a) * b;
  };
  return {
    uniforms, read,
    get time() { return uniforms.uWind.value.x; },
    at(px, py, pz, t = uniforms.uWind.value.x) {
      const up = Math.min(1, Math.max(0, (py - read(V, px, pz, 3) - 14) / 10)), high = up * up * (3 - 2 * up), far = read(V, px, pz, 2);
      const mx = read(V, px, pz, 0), mz = read(V, px, pz, 1), g = Math.hypot(mx, mz), q = (1 - high) / Math.max(g, 0.01);
      const dx = mx * q + J.blows[0] * high, dz = mz * q + J.blows[1] * high, l = Math.max(0.01, Math.hypot(dx, dz));
      return { x: dx / l, z: dz / l, strength: gust(t - far / SPEED) * (g * (1 - high) + Math.max(g, 0.6) * high) * uniforms.uWind.value.y, far };
    },
  };
}
