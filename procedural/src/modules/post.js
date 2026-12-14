// The HDR pipeline and the quality presets (G cycles them; the pause sheet picks one).
//
//   scene (linear half float, MSAA, depth texture)
//     -> resolve: reflections on wet ground and water (screen-space march, only where the baked wet mask
//                 says the ground is glossy) and height fog tinted by the lights nearby
//     -> bloom:   13-tap downsample chain / tent upsample, soft knee, no hard threshold
//     -> final:   exposure, ACES tone curve, twilight grade, dither
//
// The wet mask is a top-down picture of the park's ground (which paving is glossy, where water is), drawn
// once whenever the fixed scenery changes. Resolution follows measured GPU time when the browser offers a
// timer query, and frame time otherwise.
import * as THREE from 'three';
import { GRID } from '../core/lighting.js';
import { shared as water, WAVES } from '../water/shared.js';
import { isTouch } from '../core/touch.js';
import { bakedUniforms, VOLUME_PARS } from '../light/baked.js';
import { createLightModes } from '../light/modes.js';
import { CARE, PHONE } from '../core/phone.js';
import { CAST_PARS, castUniforms, render as renderCast } from '../people/cast.js';

const QUALITY = {
  high: { ratio: 2, samples: 4, lights: 16, ssr: 28, grow: 1.26, shadow: 4096, bloom: 6, ao: 0.9, aoSize: 2, air: 10, taps: 2, label: 'High' },
  medium: { ratio: 1.25, samples: 4, lights: 8, ssr: 16, grow: 1.46, shadow: 4096, bloom: 6, ao: 0.9, aoSize: 3, air: 7, haze: true, taps: 2, label: 'Medium' },
  low: { ratio: 1, samples: 0, lights: 6, ssr: 0, grow: 1.5, shadow: 2048, bloom: 5, ao: 0, air: 5, haze: true, taps: 1, label: 'Low' },
};
const DEFAULT = 'medium';
// a phone or tablet starts on the lightest preset, with more pixels than a desktop gets from it (its screen has 3 for
// every CSS pixel); if those turn out to be what its frames wait for, adapt() takes them back. After a crash: 1.
const TOUCH_DEFAULT = 'low';
const TOUCH_RATIO = CARE ? { low: 1, medium: 1, high: 1.25 } : { low: 1.5, medium: 1.5, high: 2 };
const WET_SIZE = PHONE ? 1024 : 2048;
const PARK = { x0: GRID.x0, z0: GRID.z0, w: GRID.w * GRID.cell, h: GRID.h * GRID.cell };

const VERT = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';

const AIR = /* glsl */`
// haze round the lamps: light that is really there (and stops at the walls), gathered along the view
vec3 lampAir(vec3 P) {
  if (uNkVol0.w < 0.5 || uAir.x < 1.0) return vec3(0.0);
  vec3 d = P - uCamPos; float L = length(d), far = min(L, 70.0); d /= L;
  float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))), prev = 0.0; vec3 sum = vec3(0.0);
  for (int i = 0; i < 12; i++) {
    if (float(i) >= uAir.x) break;
    float t = (float(i) + 0.5 + (j - 0.5) * 0.9) / uAir.x, s = far * t * t, w = s - prev; prev = s; // closer steps near the eye
    vec3 q = (uCamPos + d * s - uNkVol0.xyz) * uNkVol1.xyz;
    if (any(lessThan(q, vec3(0.0))) || any(greaterThan(q, vec3(1.0)))) continue;
    vec3 a = exp2(nkVolA(q).rgb * 10.3242) - 1.0; float g = (exp2(nkVolB(q).a * 10.3242) - 1.0) * 0.025;
    sum += a / (dot(a, vec3(0.2126, 0.7152, 0.0722)) + 0.04) * min(g, 3.0) * w * exp(-s * 0.02);
  }
  return sum * uAir.y;
}
`;
const RESOLVE = /* glsl */`
uniform sampler2D tColor; uniform sampler2D tDepth; uniform sampler2D tWet; uniform sampler2D tAmb; uniform sampler2D tNoise;
// light/atmosphere.js: tLand = each land's fog colour (as a multiple of uFogColor) and density; the mist sea
// outside the walls: uSea = density, top height, billow, glow; uBounds = the park's x0, x1, z0, z1
uniform sampler2D tLand; uniform vec4 uSea; uniform vec3 uSeaColor; uniform vec4 uBounds;
uniform mat4 uProjInv; uniform mat4 uCamWorld; uniform mat4 uViewProj;
uniform vec3 uCamPos; uniform vec2 uNearFar; uniform vec4 uPark; uniform vec4 uFog; uniform vec3 uFogColor;
uniform vec3 uSsr; // steps, growth, strength
// the baked volume (light/baked.js): how much lamp light hangs in the air; uAir = steps of the walk, strength
${VOLUME_PARS}
uniform vec2 uAir;
${CAST_PARS}
uniform sampler2D tAo; uniform float uAo; uniform sampler2D tHaze; uniform float uHaze;
uniform sampler2D tSsgi; uniform float uSsgi;
uniform float uTime;
varying vec2 vUv;
${WAVES}
float linearZ(float d) {
  float z = d * 2.0 - 1.0;
  return 2.0 * uNearFar.x * uNearFar.y / (uNearFar.y + uNearFar.x - z * (uNearFar.y - uNearFar.x));
}
vec3 worldAt(vec2 uv, float d) {
  vec4 v = uProjInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0);
  return (uCamWorld * vec4(v.xyz / v.w, 1.0)).xyz;
}
vec2 parkUv(vec2 xz) { return (xz - uPark.xy) * uPark.zw; }

${AIR}vec3 fog(vec3 col, vec3 P) {
  if (uCamPos.y < -100.0) return col; // the manor's rooms, far below the park: the fog has no end down there
  vec3 d = P - uCamPos;
  float L = length(d);
  float b = uFog.y, py = max(P.y, -12.0);
  float dy = py - uCamPos.y;
  float k = abs(dy) > 0.05 ? (exp(-b * uCamPos.y) - exp(-b * py)) / (b * dy) : exp(-b * uCamPos.y);
  vec4 land = texture2D(tLand, parkUv(uCamPos.xz + d.xz * 0.75));
  float a = 1.0 - exp(-uFog.x * land.a * L * k);
  // the air glows where there are lamps: sample the bounce map along the way
  vec3 glow = texture2D(tAmb, parkUv(P.xz)).rgb * 0.5 + texture2D(tAmb, parkUv(uCamPos.xz + d.xz * 0.5)).rgb * 0.5;
  return mix(col, uFogColor * land.rgb + glow * uFog.z, a * uFog.w);
}

// A sea of mist lying outside the park wall and below it: everything under its top fades into it by the depth
// of mist the eye looks through, so cliffs stand in it with a soft shoreline and the flat country is gone.
vec3 mistSea(vec3 col, vec3 P) {
  float outside = max(max(uBounds.x - P.x, P.x - uBounds.y), max(uBounds.z - P.z, P.z - uBounds.w));
  float m = smoothstep(-3.0, 9.0, outside);
  if (m <= 0.0 || uSea.x <= 0.0) return col;
  vec3 V = normalize(P - uCamPos);
  float n = texture2D(tNoise, P.xz / 61.0 + vec2(uTime * 0.004, uTime * 0.0023)).r * 0.6 + texture2D(tNoise, P.xz / 17.0 - vec2(uTime * 0.007, 0.0)).r * 0.4;
  float top = uSea.y + (n - 0.5) * uSea.z;
  float depth = top - P.y;
  // what stands outside the wall stands in haze for its first 16 m (the crag's foot, the tree cards)
  if (depth <= 0.0) return mix(col, uSeaColor * 1.5 + texture2D(tAmb, parkUv(P.xz)).rgb * uSea.w, m * 0.6 * (1.0 - smoothstep(0.0, 16.0, -depth)));
  float path = depth / max(0.1, abs(V.y));
  float a = (1.0 - exp(-uSea.x * path)) * m;
  vec3 glow = texture2D(tAmb, parkUv(P.xz)).rgb;
  vec3 sea = uSeaColor * (0.72 + 0.7 * n) + glow * uSea.w;
  return mix(col, sea, a);
}

vec3 reflection(vec3 P, vec2 uv) {
  vec4 wet = texture2D(tWet, vec2(parkUv(P.xz).x, 1.0 - parkUv(P.xz).y));
  float glossy = max(wet.r, wet.g);
  if (glossy < 0.03 || uSsr.x < 1.0) return vec3(0.0);
  vec3 V = normalize(P - uCamPos);
  // the same puddles the paving shader draws (surfaces.js)
  float na = texture2D(tNoise, P.xz / 37.0).r, nb = texture2D(tNoise, P.xz / 9.0 + 0.37).r;
  float pool = smoothstep(0.52, 0.64, na * 0.65 + nb * 0.35);
  vec2 bump;
  if (wet.g > 0.5) {
    // the same moving surface the water itself is drawn with (web/src/water)
    bump = -(nkWaveSlope(P.xz, 0.3, length(P - uCamPos)) + nkRipple(P.xz).rg);
  } else {
    bump = (vec2(texture2D(tNoise, P.xz * 0.61).r, texture2D(tNoise, P.zx * 0.61 + 0.5).r) - 0.5) * 0.10 * (1.0 - pool * 0.85);
  }
  vec3 N = normalize(vec3(bump.x, 1.0, bump.y));
  vec3 R = reflect(V, N);
  if (R.y < 0.02) R = normalize(vec3(R.x, 0.02, R.z));
  float cosT = max(dot(-V, N), 0.0);
  float fres = mix(0.045, 1.0, pow(1.0 - cosT, 3.5));
  float strength = fres * mix(wet.r * (0.32 + 0.68 * pool), 0.85, step(0.5, wet.g)) * uSsr.z;
  if (strength < 0.004) return vec3(0.0);

  float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  float t = 0.14 * (1.0 + jitter * 0.6), prev = 0.0;
  vec2 hit = vec2(-1.0);
  bool onScreen = true;
  for (int i = 0; i < 32; i++) {
    if (float(i) >= uSsr.x) break;
    vec4 c = uViewProj * vec4(P + R * t, 1.0);
    if (c.w < 0.05) { onScreen = false; break; }
    vec2 q = c.xy / c.w * 0.5 + 0.5;
    if (q.x < 0.0 || q.x > 1.0 || q.y < 0.0 || q.y > 1.0) { onScreen = false; break; }
    hit = q;
    float sz = linearZ(texture2D(tDepth, q).r);
    float gap = c.w - sz;
    if (gap > 0.0) {
      float step = t - prev;
      if (gap < step * 2.5 + 0.6 + sz * 0.06) {
        // refine between the last two samples
        float lo = prev, hi = t;
        for (int j = 0; j < 4; j++) {
          float mid = 0.5 * (lo + hi);
          vec4 m = uViewProj * vec4(P + R * mid, 1.0);
          vec2 mq = m.xy / m.w * 0.5 + 0.5;
          if (m.w > linearZ(texture2D(tDepth, mq).r)) hi = mid; else lo = mid;
        }
        vec4 m = uViewProj * vec4(P + R * hi, 1.0);
        hit = m.xy / m.w * 0.5 + 0.5;
        break;
      }
    }
    prev = t;
    t = t * uSsr.y + 0.04;
  }
  if (!onScreen && hit.x < 0.0) return vec3(0.0);
  float edge = smoothstep(0.0, 0.07, hit.x) * smoothstep(1.0, 0.93, hit.x) * smoothstep(1.0, 0.9, hit.y);
  if (!onScreen) edge *= 0.5;
  // wet stone smears reflections down the screen; puddles and water keep them sharp
  float s = mix(0.022, 0.004, max(pool, step(0.5, wet.g)));
  vec3 col = texture2D(tColor, hit).rgb * 2.0
    + texture2D(tColor, hit + vec2(0.0, s)).rgb + texture2D(tColor, hit - vec2(0.0, s * 0.7)).rgb
    + texture2D(tColor, hit + vec2(s * 0.35, s * 2.0)).rgb + texture2D(tColor, hit + vec2(-s * 0.35, s * 0.4)).rgb;
  col = min(col / 6.0, vec3(6.0));
  return col * strength * edge;
}

void main() {
  vec3 col = min(texture2D(tColor, vUv).rgb, vec3(48.0));
  if (!(col.r + col.g + col.b < 1e6)) col = vec3(0.0); // NaN or infinity from a degenerate highlight
  float d = texture2D(tDepth, vUv).r;
  if (d < 1.0) {
    vec3 P = worldAt(vUv, d);
    // the shadows of whoever stands about (people/cast.js); a little of the night's violet stays in them
    col *= 1.0 - nkCast(P) * vec3(1.0, 0.98, 0.9);
    // corners and contacts: less where a lamp shines straight in
    if (uAo > 0.0) { float ao = texture2D(tAo, vUv).r; col *= mix(vec3(1.0), mix(vec3(ao), vec3(1.0), 0.45 * smoothstep(0.3, 1.6, max(col.r, max(col.g, col.b)))), uAo); }
    // the wet mask also holds the height of the glossy surface it saw (b, a): paving and water mirror at
    // any level, and nothing above or below them does
    vec2 wq = parkUv(P.xz);
    vec4 wh = texelFetch(tWet, ivec2(vec2(wq.x, 1.0 - wq.y) * float(textureSize(tWet, 0).x)), 0);
    bool isWetSurf = abs(P.y - ((wh.b * 255.0 + wh.a) * (128.0 / 255.0) - 32.0)) < 0.35;
    if (isWetSurf) col += reflection(P, vUv);
    if (uSsgi > 0.0) {
      vec4 sg = texture2D(tSsgi, vUv);
      col *= mix(1.0, sg.a, uSsgi * 0.7);
      float wetBoost = isWetSurf ? (1.0 + max(wh.r, wh.g) * 0.55) : 1.0;
      vec3 bounce = sg.rgb * uSsgi * wetBoost;
      col += bounce / (1.0 + bounce * 0.35);
    }
    if (P.y < uSea.y + uSea.z + 18.0) col = mistSea(col, P);
    col = fog(col, P);
    if (uHaze > 0.5) col += texture2D(tHaze, vUv).rgb; else col += lampAir(P);
  }
  gl_FragColor = vec4(max(col, vec3(0.0)), 1.0);
}`;

// the haze alone at a quarter of the size (all but High): a sixteenth of the work, and haze has no edges of its own
const HAZE = /* glsl */`
uniform highp sampler2D tDepth; uniform mat4 uProjInv; uniform mat4 uCamWorld; uniform vec3 uCamPos;
${VOLUME_PARS}
uniform vec2 uAir;
varying vec2 vUv;
${AIR}
void main() {
  vec4 v = uProjInv * vec4(vUv * 2.0 - 1.0, texture2D(tDepth, vUv).r * 2.0 - 1.0, 1.0);
  gl_FragColor = vec4(lampAir((uCamWorld * vec4(v.xyz / v.w, 1.0)).xyz), 1.0);
}`;
// contact shade at half size (a third on Medium), from the depth alone: eight looks round each point, then a 4x4 blur that stops at edges
const AO = /* glsl */`
uniform highp sampler2D tDepth; uniform mat4 uProjInv; uniform vec2 uTexel; uniform vec2 uNearFar; uniform float uScale;
varying vec2 vUv;
vec3 at(vec2 uv) { vec4 v = uProjInv * vec4(uv * 2.0 - 1.0, texture2D(tDepth, uv).r * 2.0 - 1.0, 1.0); return v.xyz / v.w; }
void main() {
  vec3 P = at(vUv); if (-P.z > 60.0) { gl_FragColor = vec4(1.0, -P.z / 256.0, 0.0, 1.0); return; }
  vec3 r = at(vUv + vec2(uTexel.x, 0.0)) - P, l = P - at(vUv - vec2(uTexel.x, 0.0)), u = at(vUv + vec2(0.0, uTexel.y)) - P, d = P - at(vUv - vec2(0.0, uTexel.y));
  vec3 N = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(u.z) < abs(d.z) ? u : d));
  ivec2 ip = ivec2(gl_FragCoord.xy) & 3; float turn = float((ip.x * 5 + ip.y * 7 + ((ip.x ^ ip.y) << 2)) & 15) / 16.0 * 6.2832;
  float R = 0.75, px = min(uScale * R / -P.z, 0.14), sum = 0.0;
  for (int i = 0; i < 8; i++) {
    float a = turn + float(i) * 2.39996, k = (float(i) + 0.6) / 8.0; vec2 o = vec2(cos(a), sin(a)) * px * k; o.x *= uTexel.x / uTexel.y;
    vec3 v = at(vUv + o) - P; float vv = dot(v, v), vn = dot(v, N) - 0.012 * -P.z * 0.3 - 0.015;
    float f = max(1.0 - vv / (R * R), 0.0); sum += f * f * max(vn / (sqrt(vv) + 0.01), 0.0);
  }
  gl_FragColor = vec4(mix(clamp(1.0 - sum * 0.36, 0.0, 1.0), 1.0, smoothstep(35.0, 60.0, -P.z)), -P.z / 256.0, 0.0, 1.0);
}`;
const AOBLUR = /* glsl */`
uniform sampler2D tMap; uniform vec2 uTexel; varying vec2 vUv;
void main() {
  vec2 c = texture2D(tMap, vUv).rg; float s = 0.0, w = 0.0;
  for (int y = -2; y < 2; y++) for (int x = -2; x < 2; x++) { vec2 q = texture2D(tMap, vUv + (vec2(x, y) + 0.5) * uTexel).rg; float k = max(1e-3, 1.0 - abs(q.g - c.g) / (0.02 * c.g + 2e-4)); s += q.r * k; w += k; }
  gl_FragColor = vec4(s / w, c.g, 0.0, 1.0);
}`;

// Real-time Screen-Space GI + Glossy Bounce + Horizon AO (2 samplers: tColor + tDepth, 0 extra scene samplers)
const SSGI = /* glsl */`
uniform sampler2D tColor; uniform highp sampler2D tDepth;
uniform mat4 uProjInv; uniform vec2 uTexel; uniform float uScale;
varying vec2 vUv;
vec3 viewAt(vec2 uv) {
  float d = texture2D(tDepth, uv).r;
  vec4 v = uProjInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0);
  return v.xyz / v.w;
}
void main() {
  float d0 = texture2D(tDepth, vUv).r;
  if (d0 >= 0.9999) { gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0); return; }
  vec3 P = viewAt(vUv);
  float distZ = -P.z;
  if (distZ > 95.0) { gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0); return; }
  vec3 r = viewAt(vUv + vec2(uTexel.x, 0.0)) - P;
  vec3 l = P - viewAt(vUv - vec2(uTexel.x, 0.0));
  vec3 u = viewAt(vUv + vec2(0.0, uTexel.y)) - P;
  vec3 d = P - viewAt(vUv - vec2(0.0, uTexel.y));
  vec3 N = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(u.z) < abs(d.z) ? u : d));
  vec3 V = normalize(-P);
  vec3 Rdir = reflect(-V, N);
  ivec2 ip = ivec2(gl_FragCoord.xy) & 3;
  float turn = float((ip.x * 5 + ip.y * 7 + ((ip.x ^ ip.y) << 2)) & 15) / 16.0 * 6.2831853;
  float R = 6.5;
  float px = clamp(uScale * R / max(distZ, 0.5), 0.025, 0.24);
  float aspect = uTexel.x / uTexel.y;
  vec3 gi = vec3(0.0);
  float ao = 0.0;
  for (int i = 0; i < 12; i++) {
    float fi = float(i);
    float a = turn + fi * 2.39996323;
    float frac = (fi + 0.5) / 12.0;
    vec2 o = vec2(cos(a) * aspect, sin(a)) * px * pow(frac, 0.72);
    vec2 q = vUv + o;
    if (q.x < 0.002 || q.x > 0.998 || q.y < 0.002 || q.y > 0.998) continue;
    float dq = texture2D(tDepth, q).r;
    if (dq >= 0.9999) continue;
    vec3 Q = viewAt(q);
    vec3 v = Q - P;
    float vv = dot(v, v);
    if (vv < 1e-4 || vv > R * R) continue;
    float invL = inversesqrt(vv);
    float dist = vv * invL;
    vec3 dir = v * invL;
    float vn = dot(N, dir);
    if (dist < 2.2) {
      float fAo = 1.0 - dist / 2.2;
      ao += fAo * fAo * max(vn - 0.08 - 0.004 * distZ, 0.0);
    }
    if (vn > -0.1) {
      vec3 L = min(texture2D(tColor, q).rgb, vec3(8.0));
      if (!(L.r + L.g + L.b < 1e4)) L = vec3(0.0);
      float lum = dot(L, vec3(0.2126, 0.7152, 0.0722));
      float emitW = 0.28 + 1.55 * smoothstep(0.18, 1.35, lum);
      float ndotl = max(vn, 0.05);
      float gloss = pow(max(dot(Rdir, dir), 0.0), 5.0) * 1.4;
      float fall = (1.0 - dist / R) / (1.0 + vv * 0.28);
      gi += L * (ndotl * 0.85 + gloss) * fall * emitW;
    }
  }
  float fade = 1.0 - smoothstep(55.0, 95.0, distZ);
  gi = gi * (0.28 * fade);
  float occ = mix(1.0, clamp(1.0 - ao * 0.34, 0.18, 1.0), fade);
  gl_FragColor = vec4(gi, occ);
}`;

const SSGIBLUR = /* glsl */`
uniform sampler2D tMap; uniform highp sampler2D tDepth; uniform vec2 uTexel; uniform vec2 uNearFar;
varying vec2 vUv;
float linZ(float d) {
  float z = d * 2.0 - 1.0;
  return 2.0 * uNearFar.x * uNearFar.y / (uNearFar.y + uNearFar.x - z * (uNearFar.y - uNearFar.x));
}
void main() {
  float cz = linZ(texture2D(tDepth, vUv).r);
  vec4 acc = vec4(0.0);
  float wSum = 0.0;
  for (int y = -2; y <= 2; y++) {
    for (int x = -2; x <= 2; x++) {
      vec2 uv = vUv + vec2(float(x), float(y)) * uTexel;
      float sz = linZ(texture2D(tDepth, uv).r);
      float dz = abs(sz - cz) / (0.04 * cz + 0.08);
      float w = exp(-0.18 * float(x * x + y * y) - dz * dz * 2.5);
      acc += texture2D(tMap, uv) * w;
      wSum += w;
    }
  }
  gl_FragColor = acc / max(wSum, 1e-4);
}`;

const DOWN = /* glsl */`
uniform sampler2D tMap; uniform vec2 uTexel; uniform float uFirst; uniform vec2 uKnee;
varying vec2 vUv;
vec3 tap(vec2 o) { return min(texture2D(tMap, vUv + o * uTexel).rgb, vec3(48.0)); }
float karis(vec3 c) { return 1.0 / (1.0 + max(c.r, max(c.g, c.b))); }
void main() {
  vec3 a = tap(vec2(-2, 2)), b = tap(vec2(0, 2)), c = tap(vec2(2, 2));
  vec3 d = tap(vec2(-2, 0)), e = tap(vec2(0, 0)), f = tap(vec2(2, 0));
  vec3 g = tap(vec2(-2, -2)), h = tap(vec2(0, -2)), i = tap(vec2(2, -2));
  vec3 j = tap(vec2(-1, 1)), k = tap(vec2(1, 1)), l = tap(vec2(-1, -1)), m = tap(vec2(1, -1));
  vec3 col;
  if (uFirst > 0.5) {
    // weight each box by its brightness so one hot pixel does not flicker
    vec3 g0 = (j + k + l + m) * 0.25, g1 = (a + b + d + e) * 0.25, g2 = (b + c + e + f) * 0.25;
    vec3 g3 = (d + e + g + h) * 0.25, g4 = (e + f + h + i) * 0.25;
    float w0 = karis(g0) * 0.5, w1 = karis(g1) * 0.125, w2 = karis(g2) * 0.125, w3 = karis(g3) * 0.125, w4 = karis(g4) * 0.125;
    col = (g0 * w0 + g1 * w1 + g2 * w2 + g3 * w3 + g4 * w4) / (w0 + w1 + w2 + w3 + w4);
    // soft knee: dim surfaces add almost nothing, lamps and neon everything
    float br = max(col.r, max(col.g, col.b));
    col *= smoothstep(uKnee.x, uKnee.y, br);
  } else {
    col = e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125;
  }
  gl_FragColor = vec4(col, 1.0);
}`;

const UP = /* glsl */`
uniform sampler2D tMap; uniform sampler2D tBase; uniform vec2 uTexel; uniform float uScatter;
varying vec2 vUv;
void main() {
  vec2 t = uTexel;
  vec3 s = texture2D(tMap, vUv).rgb * 4.0
    + (texture2D(tMap, vUv + vec2(t.x, 0.0)).rgb + texture2D(tMap, vUv - vec2(t.x, 0.0)).rgb
     + texture2D(tMap, vUv + vec2(0.0, t.y)).rgb + texture2D(tMap, vUv - vec2(0.0, t.y)).rgb) * 2.0
    + texture2D(tMap, vUv + t).rgb + texture2D(tMap, vUv - t).rgb
    + texture2D(tMap, vUv + vec2(t.x, -t.y)).rgb + texture2D(tMap, vUv + vec2(-t.x, t.y)).rgb;
  gl_FragColor = vec4(mix(texture2D(tBase, vUv).rgb, s / 16.0, uScatter), 1.0);
}`;

const FINAL = /* glsl */`
uniform sampler2D tColor; uniform sampler2D tBloom; uniform vec3 uLook; // exposure, bloom, vignette
// light/atmosphere.js, blended between lands as you walk: uLift tints the shadows, uGain the lights,
// uGrade = saturation, contrast, tone curve (0 ACES, 1 AgX), unused
uniform vec3 uLift; uniform vec3 uGain; uniform vec4 uGrade;
uniform vec4 uMode; // ssgi, noir, lantern, time
varying vec2 vUv;
// AgX (Troy Sobotka), the approximation three.js ships (MIT)
vec3 agxContrast(vec3 x) { vec3 x2 = x * x; vec3 x4 = x2 * x2; return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232; }
vec3 agx(vec3 color) {
  const mat3 toRec2020 = mat3(vec3(0.6274, 0.0691, 0.0164), vec3(0.3293, 0.9195, 0.0880), vec3(0.0433, 0.0113, 0.8956));
  const mat3 fromRec2020 = mat3(vec3(1.6605, -0.1246, -0.0182), vec3(-0.5876, 1.1329, -0.1006), vec3(-0.0728, -0.0083, 1.1187));
  const mat3 inset = mat3(vec3(0.856627153315983, 0.137318972929847, 0.11189821299995), vec3(0.0951212405381588, 0.761241990602591, 0.0767994186031903), vec3(0.0482516061458583, 0.101439036467562, 0.811302368396859));
  const mat3 outset = mat3(vec3(1.1271005818144368, -0.1413297634984383, -0.14132976349843826), vec3(-0.11060664309660323, 1.157823702216272, -0.11060664309660294), vec3(-0.016493938717834573, -0.016493938717834257, 1.2519364065950405));
  color = inset * (toRec2020 * color);
  color = clamp((log2(max(color, 1e-10)) + 12.47393) / 16.5, 0.0, 1.0);
  color = outset * agxContrast(color);
  color = fromRec2020 * pow(max(vec3(0.0), color), vec3(2.2));
  return clamp(color, 0.0, 1.0);
}
// ACES fit by Stephen Hill (as in three.js ACESFilmicToneMapping)
vec3 rrtOdt(vec3 v) { vec3 a = v * (v + 0.0245786) - 0.000090537; vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081; return a / b; }
vec3 aces(vec3 c) {
  const mat3 inM = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777);
  const mat3 outM = mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602);
  return clamp(outM * rrtOdt(inM * (c / 0.6)), 0.0, 1.0);
}
void main() {
  vec2 q = vUv - 0.5;
  vec3 baseCol = texture2D(tColor, vUv).rgb;
  if (uMode.y > 0.001) {
    vec2 ca = q * (0.0038 * uMode.y);
    baseCol.r = mix(baseCol.r, texture2D(tColor, vUv + ca).r, uMode.y);
    baseCol.b = mix(baseCol.b, texture2D(tColor, vUv - ca).b, uMode.y);
  }
  vec3 bloomCol = texture2D(tBloom, vUv).rgb;
  float bloomMul = uLook.y * (1.0 + 0.55 * uMode.y + 0.42 * uMode.z);
  vec3 bloomTint = mix(vec3(1.0), vec3(1.24, 0.95, 0.66), uMode.z);
  vec3 c = baseCol + bloomCol * bloomMul * bloomTint;
  float vig = uLook.z + 0.36 * uMode.y + 0.14 * uMode.z;
  c *= max(0.0, 1.0 - dot(q, q) * vig);
  float expMul = uLook.x * (1.0 + 0.08 * uMode.y + 0.04 * uMode.z);
  c = uGrade.z > 0.5 ? agx(c * expMul * 1.7) : aces(c * expMul);
  c = mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = mix(vec3(l), c, 1.14 * uGrade.x);                                // richer
  c = mix(c, c * c * (3.0 - 2.0 * c), 0.16 * uGrade.y);                // gentle contrast
  c = c * uGain + uLift * (1.0 - c) * (1.0 - c);                       // the land's own cast
  c += vec3(0.014, 0.003, 0.032) * (1.0 - smoothstep(0.0, 0.45, l));   // violet shadows
  c *= mix(vec3(1.0), vec3(1.04, 0.995, 0.95), smoothstep(0.4, 1.0, l)); // warm lights
  if (uMode.y > 0.001) {
    vec3 nc = clamp(c, 0.0, 1.0);
    float nl = dot(nc, vec3(0.2126, 0.7152, 0.0722));
    float chroma = max(nc.r, max(nc.g, nc.b)) - min(nc.r, min(nc.g, nc.b));
    float neonMask = smoothstep(0.08, 0.32, chroma) * smoothstep(0.12, 0.55, nl);
    nc = smoothstep(vec3(0.045), vec3(0.96), nc);
    nc = mix(nc, nc * nc * (3.0 - 2.0 * nc), 0.38);
    float n2 = dot(nc, vec3(0.2126, 0.7152, 0.0722));
    vec3 coolBase = mix(vec3(n2) * vec3(0.86, 0.92, 1.06), nc, 0.52);
    vec3 neonPop = mix(vec3(n2), nc, 1.48);
    nc = mix(coolBase, neonPop, neonMask);
    float gn = fract(sin(dot(gl_FragCoord.xy + fract(uMode.w) * 173.0, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
    nc += gn * (0.032 * (1.0 - n2 * 0.4));
    c = mix(c, nc, uMode.y);
  }
  if (uMode.z > 0.001) {
    vec3 lc = clamp(c, 0.0, 1.0);
    float ll = dot(lc, vec3(0.2126, 0.7152, 0.0722));
    lc = mix(lc, lc * lc * (3.0 - 2.0 * lc), 0.28);
    lc = mix(vec3(0.024, 0.016, 0.020), vec3(1.0), lc);
    lc *= mix(vec3(0.98, 0.95, 0.96), vec3(1.10, 1.01, 0.85), smoothstep(0.18, 0.85, ll));
    float l2 = dot(lc, vec3(0.2126, 0.7152, 0.0722));
    lc = mix(vec3(l2), lc, 1.12);
    float gn = fract(sin(dot(gl_FragCoord.xy + fract(uMode.w) * 97.0, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
    lc += gn * 0.014;
    c = mix(c, lc, uMode.z);
  }
  c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
  gl_FragColor = vec4(c, 1.0);
}`;

let ctxRef = null;
let level = DEFAULT;
let sceneRT = null, resolveRT = null, wetRT = null;
let downs = [], ups = [];
let scale = 1;              // dynamic resolution, 0.6..1 of the preset
let width = 1, height = 1;
const quadCam = new THREE.Camera();
const tri = new THREE.BufferGeometry();
tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
const pass = (fragmentShader, uniforms) => {
  const m = new THREE.Mesh(tri, new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader, uniforms, depthTest: false, depthWrite: false }));
  m.frustumCulled = false;
  return m;
};
const blit = pass('uniform sampler2D tMap; varying vec2 vUv; void main() { gl_FragColor = texture2D(tMap, vUv); }', { tMap: { value: null } });
const black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
black.needsUpdate = true;
const white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
white.needsUpdate = true;

const resolve = pass(RESOLVE, {
  tColor: { value: null }, tDepth: { value: null }, tWet: { value: black }, tAmb: { value: black }, tNoise: { value: black },
  uProjInv: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() }, uViewProj: { value: new THREE.Matrix4() },
  uCamPos: { value: new THREE.Vector3() }, uNearFar: { value: new THREE.Vector2(0.1, 1400) },
  uPark: { value: new THREE.Vector4(PARK.x0, PARK.z0, 1 / PARK.w, 1 / PARK.h) },
  // density at the ground, height falloff, glow from lights, overall amount
  uFog: { value: new THREE.Vector4(0.0034, 0.05, 0.3, 1) },
  uFogColor: { value: new THREE.Color(0.075, 0.035, 0.16) },
  tLand: { value: white }, uSea: { value: new THREE.Vector4(0, -4, 3, 0.4) }, uSeaColor: { value: new THREE.Color(0.2, 0.14, 0.34) },
  uBounds: { value: new THREE.Vector4(-190, 194, -174, 176) },
  uNkVol: bakedUniforms.uNkVol, uNkVol0: bakedUniforms.uNkVol0, uNkVol1: bakedUniforms.uNkVol1,
  ...castUniforms,
  uAir: { value: new THREE.Vector2(0, 0.0007) }, tAo: { value: white }, uAo: { value: 0 }, tHaze: { value: black }, uHaze: { value: 0 },
  tSsgi: { value: black }, uSsgi: { value: 0 },
  uSsr: { value: new THREE.Vector3(16, 1.4, 1) }, uTime: { value: 0 },
  tWNoise: water.tWNoise, tWRipple: water.tWRipple, uWRipple: water.uWRipple, uWTime: water.uWTime,
});
const aoPass = pass(AO, { tDepth: { value: null }, uProjInv: { value: new THREE.Matrix4() }, uTexel: { value: new THREE.Vector2() }, uNearFar: { value: new THREE.Vector2(0.1, 1400) }, uScale: { value: 1 } });
const aoBlur = pass(AOBLUR, { tMap: { value: null }, uTexel: { value: new THREE.Vector2() } });
const ssgiPass = pass(SSGI, { tColor: { value: null }, tDepth: { value: null }, uProjInv: { value: new THREE.Matrix4() }, uTexel: { value: new THREE.Vector2() }, uScale: { value: 1 } });
const ssgiBlur = pass(SSGIBLUR, { tMap: { value: null }, tDepth: { value: null }, uTexel: { value: new THREE.Vector2() }, uNearFar: { value: new THREE.Vector2(0.1, 1400) } });
let aoRT = null, aoRT2 = null, hazeRT = null, ssgiRT = null, ssgiRT2 = null;
const lookState = { ssgi: 0, noir: 0, lantern: 0, air: 1 };
const ru = resolve.material.uniforms, hazePass = pass(HAZE, Object.fromEntries(['tDepth', 'uProjInv', 'uCamWorld', 'uCamPos', 'uNkVol', 'uNkVol0', 'uNkVol1', 'uAir'].map((k) => [k, ru[k]])));
const down = pass(DOWN, { tMap: { value: null }, uTexel: { value: new THREE.Vector2() }, uFirst: { value: 0 }, uKnee: { value: new THREE.Vector2(0.25, 1.6) } });
const up = pass(UP, { tMap: { value: null }, tBase: { value: null }, uTexel: { value: new THREE.Vector2() }, uScatter: { value: 0.62 } });
const final = pass(FINAL, {
  tColor: { value: null }, tBloom: { value: null }, uLook: { value: new THREE.Vector3(1.0, 0.36, 0.55) },
  uLift: { value: new THREE.Vector3(0, 0, 0) }, uGain: { value: new THREE.Vector3(1, 1, 1) }, uGrade: { value: new THREE.Vector4(1, 1, 0, 0) },
  uMode: { value: new THREE.Vector4(0, 0, 0, 0) },
});

function setLook({ ssgi = 0, noir = 0, lantern = 0, air = 1 } = {}) {
  lookState.ssgi = Number(ssgi) || 0;
  lookState.noir = Number(noir) || 0;
  lookState.lantern = Number(lantern) || 0;
  lookState.air = Number.isFinite(air) ? air : 1;
  ru.uSsgi.value = lookState.ssgi;
  if (lookState.ssgi <= 0) ru.tSsgi.value = black;
  final.material.uniforms.uMode.value.set(lookState.ssgi, lookState.noir, lookState.lantern, final.material.uniforms.uMode.value.w);
  const b = ctxRef?.lights?.baked;
  ru.uAir.value.y = 0.0007 * Math.min(1, EYE.pivot / (b?.usual || EYE.pivot)) * lookState.air;
}

function target(w, h, extra = {}) {
  return new THREE.WebGLRenderTarget(Math.max(1, w), Math.max(1, h), {
    type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, ...extra,
  });
}

function build() {
  const { renderer } = ctxRef;
  const q = QUALITY[level];
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isTouch() ? TOUCH_RATIO[level] : q.ratio));
  renderer.setSize(window.innerWidth, window.innerHeight);
  const size = renderer.getDrawingBufferSize(new THREE.Vector2());
  width = Math.max(2, Math.round(size.x * scale));
  height = Math.max(2, Math.round(size.y * scale));
  for (const t of [sceneRT, resolveRT, aoRT, aoRT2, hazeRT, ssgiRT, ssgiRT2, ...downs, ...ups]) { t?.depthTexture?.dispose(); t?.dispose(); }
  ssgiRT = ssgiRT2 = null;
  ru.tSsgi.value = black;
  const depth = new THREE.DepthTexture(width, height);
  depth.minFilter = depth.magFilter = THREE.NearestFilter;
  sceneRT = target(width, height, { samples: q.samples, depthBuffer: true, depthTexture: depth });
  resolveRT = target(width, height);
  const aw = Math.round(width / (q.aoSize || 2)), ah = Math.round(height / (q.aoSize || 2));
  aoRT = q.ao ? target(aw, ah) : null; aoRT2 = q.ao ? target(aw, ah) : null;
  hazeRT = q.haze ? target(width >> 2, height >> 2) : null; ru.uHaze.value = q.haze ? 1 : 0; if (!q.haze) ru.tHaze.value = black;
  resolve.material.uniforms.uAo.value = q.ao; resolve.material.uniforms.uAir.value.x = q.air;
  if (bakedUniforms.uNkBake.value.x) bakedUniforms.uNkBake.value.x = q.taps; else bakedUniforms.uNkBake.want = q.taps;
  downs = [];
  ups = [];
  let w = width, h = height;
  for (let i = 0; i < q.bloom; i++) {
    w = Math.max(2, w >> 1);
    h = Math.max(2, h >> 1);
    downs.push(target(w, h));
    if (i < q.bloom - 1) ups.push(target(w, h));
  }
  resolve.material.uniforms.uSsr.value.set(q.ssr, q.grow, 1);
  ctxRef.lights?.setQuality({ perPixel: q.lights, shadowSize: q.shadow });
}

// ------------------------------------------------------------------ wet mask
const wetMats = new Map();
const WET = [
  [/^cobble/, 1, 0], [/^plaza_stone/, 0.85, 0], [/^marble_dark/, 0.9, 0], [/^marble/, 0.5, 0],
  [/water$/, 0, 1], [/^lt:(cobble|paving|flag|street|quay)/, 0.9, 0],
];
function wetClass(material) {
  const m = Array.isArray(material) ? material[0] : material;
  const name = String(m?.name || '').replace(/[._]\d{3}$/, '');
  if (/waterfall/.test(name)) return null;
  for (const [re, r, g] of WET) if (re.test(name)) return [r, g];
  return null;
}
const SOFT = /tree|wisteria|festoon|banner|lamp|planter|signpost|clock|pergola|balustrade|marquee|lantern/;
function masksGround(o) {
  if (o.name.startsWith('lt_')) return !SOFT.test(o.name);
  if (o.name.startsWith('prop_')) return false;
  for (let p = o.parent; p; p = p.parent) if (p.name.startsWith('zone_')) return true;
  return false;
}
function flat(r, g) {
  const key = `${r}|${g}`;
  // r wet paving, g water, and the height of the surface in b (coarse) and a (fine): -32 .. 96 m
  if (!wetMats.has(key)) {
    wetMats.set(key, new THREE.ShaderMaterial({
      uniforms: { uC: { value: new THREE.Vector2(r, g) } }, side: THREE.DoubleSide,
      vertexShader: `varying float vY;
        void main() {
          vec4 p = vec4(position, 1.0);
          #ifdef USE_INSTANCING
            p = instanceMatrix * p;
          #endif
          vec4 w = modelMatrix * p;
          vY = w.y;
          gl_Position = projectionMatrix * viewMatrix * w;
        }`,
      fragmentShader: `uniform vec2 uC; varying float vY;
        void main() { float h = clamp((vY + 32.0) / 128.0, 0.0, 1.0) * 255.0; gl_FragColor = vec4(uC, floor(h) / 255.0, fract(h)); }`,
    }));
  }
  return wetMats.get(key);
}
function bakeWet() {
  const { renderer, scene } = ctxRef;
  // the picture is drawn with a depth buffer (16.8 MB) that is dropped again: what stays is the colour alone, copied 1:1
  const drawRT = new THREE.WebGLRenderTarget(WET_SIZE, WET_SIZE, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true });
  drawRT.texture.colorSpace = THREE.NoColorSpace;
  if (!wetRT) {
    wetRT = new THREE.WebGLRenderTarget(WET_SIZE, WET_SIZE, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false });
    wetRT.texture.colorSpace = THREE.NoColorSpace;
  }
  // looking straight down from above the roofs: the topmost surface decides (the park has hills, bridges and
  // a sunken lagoon). Roofs and building bodies mask the ground under them; trees and street furniture do not.
  ctxRef.world?.vis?.showAll();
  const cam = new THREE.OrthographicCamera(-PARK.w / 2, PARK.w / 2, PARK.h / 2, -PARK.h / 2, 0, 110);
  cam.position.set(PARK.x0 + PARK.w / 2, 90, PARK.z0 + PARK.h / 2);
  cam.up.set(0, 0, -1);
  cam.lookAt(cam.position.x, 0, cam.position.z);
  cam.updateMatrixWorld(true);
  cam.layers.enable(5); // WETGROUND patches (web/src/water) live on a layer only this camera sees
  const undo = [];
  scene.traverse((o) => {
    if (!(o.isMesh || o.isPoints || o.isLine || o.isSprite)) return;
    const cls = o.isMesh ? (o.userData.nkWet || wetClass(o.material)) : null;
    const keep = o.isMesh && o.visible && (cls || (o.castShadow && masksGround(o)));
    undo.push([o, o.material, o.visible]);
    if (!keep) { o.visible = false; return; }
    o.material = cls ? flat(cls[0], cls[1]) : flat(0, 0);
  });
  const env = scene.environment, auto = renderer.shadowMap.needsUpdate;
  const clear = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
  renderer.shadowMap.needsUpdate = false; // not with half the park hidden
  renderer.setRenderTarget(drawRT);
  renderer.setClearColor(0x000000, 1);
  renderer.clear();
  renderer.render(scene, cam);
  blit.material.uniforms.tMap.value = drawRT.texture;
  renderer.setRenderTarget(wetRT);
  renderer.render(blit, quadCam);
  blit.material.uniforms.tMap.value = null;
  drawRT.dispose();
  renderer.setRenderTarget(null);
  renderer.setClearColor(clear, alpha);
  scene.environment = env;
  renderer.shadowMap.needsUpdate = auto;
  for (const [o, material, visible] of undo) { o.material = material; o.visible = visible; }
  resolve.material.uniforms.tWet.value = wetRT.texture;
}

// ------------------------------------------------------------------ frame
const gpu = { ext: null, query: null, pending: [], ms: 0 };
function render() {
  const { renderer, scene, camera, lights, surfaces } = ctxRef;
  const t0 = document.timeline?.currentTime;
  const gl = renderer.getContext();
  let q = null;
  if (gpu.ext && gpu.pending.length < 3) {
    q = gl.createQuery();
    gl.beginQuery(gpu.ext.TIME_ELAPSED_EXT, q);
  }
  try { draw(renderer, scene, camera, lights, surfaces); } finally {
    if (q) {
      gl.endQuery(gpu.ext.TIME_ELAPSED_EXT);
      gpu.pending.push(q);
    }
    if (t0) busy += (Math.min(250, Math.max(0, performance.now() - t0)) - busy) * 0.1;
  }
}

let bare = false;
function draw(renderer, scene, camera, lights, surfaces) {
  renderer.setRenderTarget(sceneRT);
  renderer.render(scene, camera);
  if (bare) {
    final.material.uniforms.tColor.value = sceneRT.texture;
    final.material.uniforms.tBloom.value = black;
    renderer.setRenderTarget(null);
    renderer.render(final, quadCam);
    return;
  }

  renderCast(renderer, camera);
  const u = resolve.material.uniforms;
  u.tColor.value = sceneRT.texture;
  u.tDepth.value = sceneRT.depthTexture;
  u.tAmb.value = lights?.uniforms.uNkAmb.value || black;
  u.tNoise.value = surfaces?.uniforms.uPuddle.value || black;
  u.uProjInv.value.copy(camera.projectionMatrixInverse);
  u.uCamWorld.value.copy(camera.matrixWorld);
  u.uViewProj.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  u.uCamPos.value.setFromMatrixPosition(camera.matrixWorld);
  u.uNearFar.value.set(camera.near, camera.far);
  u.uTime.value = surfaces?.uniforms.uTime.value || 0;
  if (aoRT) {
    const a = aoPass.material.uniforms; a.tDepth.value = sceneRT.depthTexture; a.uProjInv.value.copy(camera.projectionMatrixInverse); a.uTexel.value.set(1 / width, 1 / height); a.uScale.value = camera.projectionMatrix.elements[5] * 0.5;
    renderer.setRenderTarget(aoRT); renderer.render(aoPass, quadCam);
    aoBlur.material.uniforms.tMap.value = aoRT.texture; aoBlur.material.uniforms.uTexel.value.set(1 / aoRT.width, 1 / aoRT.height);
    renderer.setRenderTarget(aoRT2); renderer.render(aoBlur, quadCam); u.tAo.value = aoRT2.texture;
  } else u.tAo.value = white;
  if (hazeRT) { u.tHaze.value = null; renderer.setRenderTarget(hazeRT); renderer.render(hazePass, quadCam); u.tHaze.value = hazeRT.texture; }
  if (lookState.ssgi > 0.001) {
    const sw = Math.max(2, width >> 1), sh = Math.max(2, height >> 1);
    if (!ssgiRT || ssgiRT.width !== sw || ssgiRT.height !== sh) {
      ssgiRT?.dispose(); ssgiRT2?.dispose();
      ssgiRT = target(sw, sh); ssgiRT2 = target(sw, sh);
    }
    u.tSsgi.value = black;
    const s = ssgiPass.material.uniforms;
    s.tColor.value = sceneRT.texture; s.tDepth.value = sceneRT.depthTexture;
    s.uProjInv.value.copy(camera.projectionMatrixInverse);
    s.uTexel.value.set(1 / sw, 1 / sh);
    s.uScale.value = camera.projectionMatrix.elements[5] * 0.5;
    renderer.setRenderTarget(ssgiRT); renderer.render(ssgiPass, quadCam);
    const sb = ssgiBlur.material.uniforms;
    sb.tMap.value = ssgiRT.texture; sb.tDepth.value = sceneRT.depthTexture;
    sb.uTexel.value.set(1 / sw, 1 / sh); sb.uNearFar.value.set(camera.near, camera.far);
    renderer.setRenderTarget(ssgiRT2); renderer.render(ssgiBlur, quadCam);
    u.tSsgi.value = ssgiRT2.texture;
  } else u.tSsgi.value = black;
  renderer.setRenderTarget(resolveRT);
  renderer.render(resolve, quadCam);
  // light in the air (light/volumes.js): beams and fog volumes, added to the resolved frame before the bloom.
  // This target has no depth buffer, so their shaders can read the scene's depth texture.
  const air = ctxRef.light?.volumes;
  if (air) air.render(renderer, camera, sceneRT.depthTexture, width, height, { noise: u.tNoise.value, amb: u.tAmb.value, park: u.uPark.value });

  let src = resolveRT;
  for (let i = 0; i < downs.length; i++) {
    down.material.uniforms.tMap.value = src.texture;
    down.material.uniforms.uTexel.value.set(1 / src.width, 1 / src.height);
    down.material.uniforms.uFirst.value = i === 0 ? 1 : 0;
    renderer.setRenderTarget(downs[i]);
    renderer.render(down, quadCam);
    src = downs[i];
  }
  for (let i = ups.length - 1; i >= 0; i--) {
    up.material.uniforms.tMap.value = src.texture;
    up.material.uniforms.tBase.value = downs[i].texture;
    up.material.uniforms.uTexel.value.set(1 / src.width, 1 / src.height);
    renderer.setRenderTarget(ups[i]);
    renderer.render(up, quadCam);
    src = ups[i];
  }
  final.material.uniforms.tColor.value = resolveRT.texture;
  final.material.uniforms.tBloom.value = src.texture;
  final.material.uniforms.uMode.value.w = u.uTime.value;
  renderer.setRenderTarget(null);
  renderer.render(final, quadCam);
}

function pollGpu() {
  if (!gpu.ext || !gpu.pending.length) return;
  const gl = ctxRef.renderer.getContext();
  const q = gpu.pending[0];
  if (!gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) return;
  gpu.pending.shift();
  const disjoint = gl.getParameter(gpu.ext.GPU_DISJOINT_EXT);
  if (!disjoint) {
    const ms = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6;
    gpu.ms = gpu.ms ? gpu.ms * 0.9 + ms * 0.1 : ms;
  }
  gl.deleteQuery(q);
}

// Resolution follows the load. A step down that does not help (the scene is limited by geometry, by the processor or
// by a phone saving power, not by pixels) is undone, and each time the next try waits four times as long: every step
// makes all the render targets anew. It goes back up when there is room: with a GPU timer (no iPhone has one) soon,
// without one after half a minute of full frame rate, and more rarely each time that turned out too much.
const adaptState = { last: 0, warm: 6, frames: 0, spent: 0, over: 0, under: 0, before: 0, hold: 0, vain: 30, patience: 30, raised: 0 };
let adaptive = true;
let busy = 0; // ms of a frame the page itself worked, smoothed: what is left of a long frame is the graphics chip's
function adapt() {
  pollGpu();
  if (!adaptive) return;
  const a = adaptState;
  const now = performance.now();
  const ms = now - a.last;
  a.last = now;
  if (!ctxRef?.started || document.hidden || ms > 250) return;
  if (a.warm > 0) { a.warm -= ms / 1000; return; }
  a.frames++;
  a.spent += ms;
  if (a.spent < 1000) return;
  const frame = a.spent / a.frames;
  a.frames = 0;
  a.spent = 0;
  // no timer, and the page is done long before the frame is: it is the pixels, whatever the last step down bought (a
  // phone that grows warm gets slower meanwhile). Down fast, and not up again because it "did not help". An even 33 ms is
  // a phone saving power, which fewer pixels do not change
  const pixels = !gpu.ms && frame > 24 && Math.abs(frame - 33.4) > 0.8 && busy < frame * 0.5;
  if (pixels) a.before = a.hold = 0;
  if (a.hold > 0) { a.hold--; return; }
  const load = gpu.ms || frame;
  if (a.before) {
    // did the last step down buy anything?
    if (load > a.before * 0.93) { scale = Math.min(1, scale + 0.15); a.hold = a.vain; a.vain = Math.min(3600, a.vain * 4); a.before = 0; a.warm = 2; build(); return; }
    a.before = 0;
  }
  // (the timer alone does not say it: a chip with time to spare clocks itself down and fills the frame all the same)
  const slow = gpu.ms ? gpu.ms > 14.5 && frame > 17.8 : frame > 19.5;
  const fast = gpu.ms ? gpu.ms < 8.5 && frame < 17.5 : frame < 17.6;
  a.over = slow ? a.over + 1 : 0;
  a.under = fast ? a.under + 1 : 0;
  if (a.raised > 0) a.raised--;
  if (a.over >= (pixels ? 2 : 3) && scale > 0.61) {
    if (a.raised > 0) { a.patience = Math.min(3600, a.patience * 4); a.raised = 0; }
    a.before = pixels ? 0 : load;
    scale = Math.max(0.6, scale - (pixels && frame > 32 ? 0.4 : 0.15));
    a.over = 0; a.warm = 2;
    build();
  } else if (a.under >= (gpu.ms ? 5 : a.patience) && scale < 1) {
    a.raised = 20;
    scale = Math.min(1, scale + 0.15);
    a.under = 0; a.warm = 2;
    build();
  }
}

// The eye gets used to the light: exposure follows the light that hangs in the air here and ahead (the baked volume),
// slowly, and only part of the way, so the lanes stay darker than the squares.
const look = new THREE.Vector3(); let eye = 0;
let dim = 0; // of the light, gone (people/hunt.js)
const EYE = { base: 1.05, pivot: 0.45, power: 0.25, min: 0.64, max: 1.15 };
function expose(dt) {
  const b = ctxRef?.lights?.baked, x = final.material.uniforms.uLook.value; if (!b?.glow) return; ru.uAir.value.y = 0.0007 * Math.min(1, EYE.pivot / (b.usual || EYE.pivot)); ru.uAir.value.y = 0.0007 * Math.min(1, EYE.pivot / (b.usual || EYE.pivot)) * lookState.air;
  const { camera } = ctxRef, p = camera.position; camera.getWorldDirection(look); look.y *= 0.3; let s = 0, w = 0;
  for (const [d, k] of [[0, 1], [5, 1.5], [11, 1.5], [20, 1]]) { const g = b.glowAt(p.x + look.x * d, Math.max(p.y + look.y * d, bakedUniforms.uNkVol0.value.y + 2), p.z + look.z * d); if (g >= 0) { s += Math.log(g + 0.03) * k; w += k; } }
  const want = w ? Math.min(EYE.max, Math.max(b.usual ? 0.95 : EYE.min, EYE.base * ((b.usual || EYE.pivot) / Math.exp(s / w)) ** EYE.power)) : 1;
  eye = eye ? eye + (want - eye) * (1 - Math.exp(-dt * 1.6)) : want; x.x = eye * (1 - dim);
}

function setQuality(next) {
  if (!QUALITY[next]) return;
  level = next;
  scale = 1;
  Object.assign(adaptState, { warm: 3, over: 0, under: 0, before: 0, hold: 0, vain: 30, patience: 30, raised: 0 });
  ctxRef.state.set('quality2', level);
  build();
}

export default {
  id: 'post',
  async init(ctx) {
    ctxRef = ctx;
    const first = isTouch() ? TOUCH_DEFAULT : DEFAULT;
    const saved = ctx.state.get('quality2', first);
    level = QUALITY[saved] ? saved : first;
    const gl = ctx.renderer.getContext();
    gpu.ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
    build();
    ctx.engine.render = render;
    ctx.engine.onResize(() => build());
    ctx.post = {
      setQuality,
      get quality() { return level; },
      get gpuMs() { return gpu.ms; },
      get scale() { return scale; },
      /** Makes the shaders of everything in the scene without holding up the page; resolves when the card has them. */
      warm() {
        const { renderer, scene, camera } = ctx, was = renderer.getRenderTarget();
        renderer.setRenderTarget(sceneRT); // (a program depends on what it draws into)
        try { return renderer.compileAsync(scene, camera); } finally { renderer.setRenderTarget(was); }
      },
      set scale(v) { if (v !== scale) { scale = v; build(); } },
      set bare(v) { bare = !!v; }, // the scene alone, without what comes after it (core/bench.js)
      get size() { return [width, height]; },
      uniforms: { resolve: resolve.material.uniforms, final: final.material.uniforms, up: up.material.uniforms, down: down.material.uniforms, ssgi: ssgiPass.material.uniforms },
      setLook,
      get look() { return { ...lookState }; },
      bakeWet,
      get dim() { return dim; },
      set dim(v) { dim = v; },
      EYE, get eye() { return eye; },
      presets: QUALITY,
      set adaptive(v) { adaptive = !!v; },
    };
    ctx.lights?.onStatic(bakeWet);
    createLightModes(ctx);

    // the quality is set on the pause sheet and the journal's settings page
  },
  update(dt) { adapt(); expose(Math.min(0.1, dt || 0)); },
};
