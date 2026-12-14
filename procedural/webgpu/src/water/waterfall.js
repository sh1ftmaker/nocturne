// Falling water. A fall is a lip (a line, a bow or a closed ring of points with the way the water leaves
// them) and a profile (how far out and how far down it has got after each moment): shells of scrolling,
// eroding foam on a ballistic ribbon, a churning skirt where it lands, mist and thrown drops, a light of the
// land's colour at the foot, and rings and foam stamped into the pool below. Water stairs are the same thing
// with a stepped profile. All the falls of the park share two draw calls (createFallBatch).
import * as THREE from 'three';
import { shared } from './shared.js';

const G = 9.8;
const premultiplied = {
  transparent: true, depthWrite: false, side: THREE.DoubleSide,
  blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
  blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
};

const RIBBON_VERT = /* glsl */`
attribute vec2 aUv;      // metres along the lip, seconds since the lip
attribute vec4 aK;       // shell (5: the skirt), falling (1) or running over stone (0), progress 0..1, foot of a drop
attribute vec4 aE;       // 0 at the ends of the lip .. 1 inside, metres fallen, seed, amount
attribute vec3 aA;       // the land's colour times its glow
attribute vec3 aB;       // foam colour
attribute vec2 aS;       // speed, how white (0 the style's colour .. 1 white water)
uniform float uWTime;
varying vec2 vUv; varying vec4 vK; varying vec4 vE; varying vec3 vA; varying vec3 vB; varying vec2 vS; varying vec3 vW;
void main() {
  vUv = aUv; vK = aK; vE = aE; vA = aA; vB = aB; vS = aS;
  vec3 p = position;
  float shell = aK.x > 4.0 ? 0.0 : aK.x;
  float sway = sin(aUv.x * 1.3 + uWTime * 1.9 + aK.z * 7.0 + shell * 2.1) * 0.05 + sin(aUv.x * 3.7 - uWTime * 2.7 + aK.z * 13.0) * 0.02;
  // the further it has fallen the more the wind has it
  p += normal * sway * aK.y * smoothstep(0.02, 0.4, aK.z) * (1.0 + shell) * (1.0 + aE.y * 0.12) * step(aK.x, 4.0);
  vec4 w = modelMatrix * vec4(p, 1.0);
  vW = w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
}`;

// Every fall of the park in one draw: what differs from fall to fall rides on the vertices.
const RIBBON_FRAG = /* glsl */`
precision highp float;
uniform sampler2D tWNoise; uniform float uWTime;
varying vec2 vUv; varying vec4 vK; varying vec4 vE; varying vec3 vA; varying vec3 vB; varying vec2 vS; varying vec3 vW;
void main() {
  float seed = vE.z, amount = vE.w;
  if (vK.x > 4.0) {
    // where it lands: torn white churn drifting outwards, never a pad of colour
    float r = vK.z, tt = uWTime;
    float n1 = texture2D(tWNoise, vec2(vUv.x * 0.27 + seed, r * 0.9 - tt * 0.21)).a;
    float n2 = texture2D(tWNoise, vec2(vUv.x * 0.71 + 0.3, r * 1.9 - tt * 0.37 + seed)).a;
    float churn = n1 * 0.55 + n2 * 0.45;
    float a = smoothstep(r * 0.95 + 0.22, r * 0.95 + 0.7, churn + (1.0 - r) * 0.7) * (1.0 - smoothstep(0.4, 1.0, r));
    a *= smoothstep(0.0, 0.4, vE.x) * amount * (0.3 + 0.5 * n2);
    vec3 col = vB * (0.16 + 0.3 * churn) + vA * 0.04;
    gl_FragColor = vec4(col * a, a);
    return;
  }
  float t = uWTime * vS.x + seed;
  float fall = vK.y, prog = vK.z, shell = vK.x;
  float h = vE.y;
  float dist = length(vW - cameraPosition);
  // streaks: the noise pulled long down the fall. Two speeds so nothing repeats, a third fine one up close.
  vec2 q = vec2(vUv.x * 0.21 + shell * 0.37, (vUv.y - t) * 0.33);
  float n1 = texture2D(tWNoise, q).a;
  float n2 = texture2D(tWNoise, vec2(vUv.x * 0.57 + 0.5, (vUv.y - t * 1.35) * 0.61 + shell * 0.2)).a;
  float n3 = texture2D(tWNoise, vec2(vUv.x * 1.7, (vUv.y - t * 1.1) * 1.3)).a;
  float streak = n1 * 0.55 + n2 * 0.45;
  float fine = mix(n3, 0.5, smoothstep(6.0, 40.0, dist));
  streak = streak * 0.8 + fine * 0.2;
  // An uneven lip: thick tongues and thin places that stay where they are all the way down, and strands
  // that wander slowly. The further the water has fallen the more of it has gone to spray: the thin places
  // open into gaps, the tongues narrow, and a tall fall ends as separate ropes in mist.
  float lipA = texture2D(tWNoise, vec2(vUv.x * 0.093 + seed * 0.37, 0.31 + seed * 0.11)).a;
  float lipB = texture2D(tWNoise, vec2(vUv.x * 0.31 + seed, 0.77)).a;
  float strand = texture2D(tWNoise, vec2(vUv.x * 0.37 + shell * 0.41 + seed, (vUv.y - t) * 0.05)).a;
  float body = lipA * 0.45 + lipB * 0.25 + strand * 0.3;
  float broke = smoothstep(1.5, 15.0, h);
  float th = mix(0.2, 0.5, broke) - (amount - 0.6) * 0.22 + vS.y * 0.05;
  float gaps = smoothstep(th, th + 0.07 + 0.1 * (1.0 - broke), body);
  // The body is water of the land's colour that you can see into, streaked, the streaks going down at the
  // speed it falls. It is white only where it is full of air: as it breaks over the lip, where it lands, in
  // the brightest streaks, and more and more the further it has fallen.
  float aer = clamp(max((1.0 - smoothstep(0.05, 0.6, h)) * 0.55, smoothstep(0.84, 1.0, prog)) + broke * 0.55 + vS.y * 0.45, 0.0, 1.0);
  float white = clamp(aer * (0.3 + 0.7 * smoothstep(0.35, 0.7, streak)) + smoothstep(0.72, 0.95, streak) * 0.3, 0.0, 1.0);
  vec3 glass = vA * (0.2 + 0.5 * streak) + vB * 0.03;
  vec3 foam = vB * (0.13 + 0.42 * streak * streak) * (0.55 + 0.45 * amount) * (1.0 + 0.6 * vS.y) + vA * 0.1;
  vec3 col; float a;
  if (shell < 0.5) {
    col = mix(glass, foam, white);
    // dense enough in its tongues to hide the wall behind, feathered where it breaks over the lip
    a = mix(0.6, 0.97, white) * (0.7 + 0.3 * smoothstep(0.25, 0.6, streak)) * gaps;
    a *= mix(1.0, smoothstep(-0.1, 0.5, h + (lipA - 0.5) * 0.6), step(0.99, fall) * 0.85);
    // the lip itself: thicker where the tongues are
    a *= mix(0.55 + 0.45 * smoothstep(0.3, 0.6, lipA), 1.0, smoothstep(0.0, 0.25, prog));
  } else if (shell < 1.5) {
    // strands torn off in front
    float s = smoothstep(0.56, 0.86, n2 * 0.6 + n3 * 0.4) * smoothstep(0.05, 0.4, prog);
    col = foam * 1.2;
    a = s * 0.8 * (0.4 + 0.6 * gaps);
  } else {
    // a veil of spray round it, more of it the further down
    col = foam * 0.7;
    a = smoothstep(0.35, 0.8, n1) * (0.16 + 0.2 * broke) * smoothstep(0.1, 0.6, prog);
  }
  // running over stone: a thin clear sheet, bright lines sliding along it, a lip of foam at the foot of every drop
  float lines = smoothstep(0.55, 0.9, texture2D(tWNoise, vec2(vUv.x * 1.9 + seed, (vUv.y - t) * 0.21)).a);
  float thin = 0.42 + 0.3 * lines + vK.w * (0.3 + 0.8 * n3);
  vec3 run = mix(vA * (0.3 + 0.45 * streak) + vB * 0.05, vB * (0.3 + 0.3 * n2), clamp(lines * 0.45 + vK.w * (0.45 + 0.9 * n3), 0.0, 1.0));
  col = mix(run, col, fall);
  a = mix(min(thin, 1.0), a, fall);
  // white where it strikes a ledge and leaps again
  float hit = vK.w * step(0.99, fall);
  col = mix(col, vB * (0.3 + 0.45 * n3), hit * 0.85);
  a = mix(a, 0.55 + 0.4 * n2, hit * 0.8);
  // ragged sides that close in as it falls, a soft start and a soft end
  a *= smoothstep(0.0, min(0.8, 0.16 + 0.5 * n1 * (0.3 + prog) + broke * 0.6 * fall), vE.x);
  a *= smoothstep(0.0, 0.03, prog) * (1.0 - smoothstep(0.93, 1.0, prog) * 0.6);
  a = clamp(a * amount, 0.0, 1.0);
  gl_FragColor = vec4(min(col, vec3(1.4)) * a, a);
}`;

const PART_VERT = /* glsl */`
attribute vec3 aBase; attribute vec3 aOut; attribute vec4 aSeed; // seed.w: 0 mist, 1 drop
attribute vec4 aPar;  // size of the fall (drop), mist rise, amount, -
attribute vec3 aCol;
uniform float uWTime;
varying vec2 vQ; varying float vA; varying float vType; varying float vRot; varying vec3 vC;
void main() {
  vec3 c; float size;
  if (aSeed.w < 0.5) {
    float age = fract(aSeed.x + uWTime * (0.07 + 0.06 * aSeed.y));
    float rise = aPar.y * (0.35 + 0.65 * aSeed.z);
    c = aBase + vec3(0.0, age * rise + 0.2, 0.0) + aOut * (0.3 + age * (0.8 + 2.2 * aSeed.y))
      + vec3(sin(age * 5.0 + aSeed.x * 40.0), 0.0, cos(age * 4.0 + aSeed.y * 31.0)) * 0.35 * age;
    size = mix(0.9, 2.6, age) * (0.6 + 0.8 * aSeed.z) * clamp(aPar.x * 0.14, 0.45, 2.8);
    vA = sin(3.14159 * pow(age, 0.6)) * 0.3;
    vRot = aSeed.x * 6.28 + age * (aSeed.y - 0.5) * 2.0;
  } else {
    float T = 0.5 + 0.5 * aSeed.y;
    float age = fract(aSeed.x + uWTime * (0.9 + 0.5 * aSeed.z));
    float tt = age * T;
    vec3 v0 = aOut * (0.6 + 2.2 * aSeed.z) + vec3(0.0, 2.2 + 2.6 * aSeed.y, 0.0);
    c = aBase + (v0 * tt + vec3(0.0, -4.9 * tt * tt, 0.0)) * clamp(aPar.x * 0.12, 0.3, 1.4);
    size = 0.05 + 0.07 * aSeed.z;
    vA = (1.0 - age) * 0.8;
    vRot = 0.0;
  }
  vA *= aPar.z;
  vType = aSeed.w; vC = aCol;
  vQ = position.xy;
  vec4 mv = viewMatrix * vec4(c, 1.0);
  mv.xy += position.xy * size;
  gl_Position = projectionMatrix * mv;
}`;
const PART_FRAG = /* glsl */`
precision highp float;
uniform sampler2D tWNoise;
varying vec2 vQ; varying float vA; varying float vType; varying float vRot; varying vec3 vC;
void main() {
  float r = length(vQ);
  if (r > 1.0) discard;
  float a;
  vec3 col = vC;
  if (vType < 0.5) {
    float c = cos(vRot), s = sin(vRot);
    float n = texture2D(tWNoise, (mat2(c, -s, s, c) * vQ) * 0.11 + vRot).a;
    a = pow(1.0 - r, 1.6) * (0.35 + 0.9 * n) * vA;
  } else {
    a = (1.0 - r * r) * vA;
    col *= 2.0;
  }
  gl_FragColor = vec4(col * a, a);
}`;

/**
 * lip: [{ p: Vector3, n: Vector3 (level unit vector, the way the water leaves) }], closed for a ring.
 * profile: [{ o (metres out), d (metres down), t (seconds since the lip), fall (0 | 1), foot (0..1) }]
 * shells: 1..3. Returns a BufferGeometry.
 */
export function ribbonGeometry(lip, profile, { closed = false, shells = 2, fade = true } = {}) {
  const arrays = newArrays();
  appendRibbon(arrays, lip, profile, { closed, shells, fade });
  return toGeometry(arrays);
}
const newArrays = () => ({ pos: [], nor: [], uv: [], k: [], e: [], a: [], b: [], s: [], index: [] });
function toGeometry(A) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(A.pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(A.nor, 3));
  g.setAttribute('aUv', new THREE.Float32BufferAttribute(A.uv, 2));
  g.setAttribute('aK', new THREE.Float32BufferAttribute(A.k, 4));
  g.setAttribute('aE', new THREE.Float32BufferAttribute(A.e, 4));
  g.setAttribute('aA', new THREE.Float32BufferAttribute(A.a, 3));
  g.setAttribute('aB', new THREE.Float32BufferAttribute(A.b, 3));
  g.setAttribute('aS', new THREE.Float32BufferAttribute(A.s, 2));
  g.setIndex(A.index);
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}
/** kind 5: a skirt. accent (already times glow), foam: [r, g, b]. */
function appendRibbon(A, lip, profile, { closed = false, shells = 2, fade = true, kind = 0, seed = 0, amount = 1, accent = [0, 0, 0], foam = [1, 1, 1], speed = 1, spread: fan = 0, white = 0 } = {}) {
  const cols = lip.length + (closed ? 1 : 0), rows = profile.length;
  const along = [0];
  for (let i = 1; i < cols; i++) along.push(along[i - 1] + lip[i % lip.length].p.distanceTo(lip[(i - 1) % lip.length].p));
  const width = along[cols - 1];
  if (fan && lip[0].hand === undefined) {
    const d = new THREE.Vector3().subVectors(lip[lip.length - 1].p, lip[0].p);
    for (const l of lip) l.hand = Math.sign(-l.n.z * d.x + l.n.x * d.z) || 1;
  }
  const tEnd = profile[rows - 1].t || 1;
  const dEnd = Math.max(0.01, profile[rows - 1].d);
  for (let s = 0; s < shells; s++) {
    const base = A.pos.length / 3;
    // each shell stands a little further out and falls a little differently
    const lift = s * 0.09, spread = s === 2 ? 0.35 : 0;
    for (let j = 0; j < rows; j++) {
      const pr = profile[j];
      for (let i = 0; i < cols; i++) {
        const l = lip[i % lip.length];
        const o = pr.o + lift * (0.4 + pr.fall) + spread * (j / (rows - 1));
        // it fans out sideways as it falls (the far shells a little more)
        const side = fan ? (along[i] - width / 2) * fan * (1 + s * 0.25) * Math.pow(Math.max(0, pr.d) / dEnd, 0.7) * pr.fall : 0;
        A.pos.push(l.p.x + l.n.x * o - l.n.z * side * (l.hand || 1), l.p.y - pr.d + (pr.fall === 1 ? 0 : lift * 0.3 + 0.035), l.p.z + l.n.z * o + l.n.x * side * (l.hand || 1));
        A.nor.push(l.n.x, 0, l.n.z);
        A.uv.push(along[i] + s * 3.1, pr.t * (1 + s * 0.07));
        A.k.push(kind || s, pr.fall, pr.t / tEnd, pr.foot || 0);
        const e = closed || !fade ? 1 : Math.min(along[i], width - along[i]) / Math.max(0.2, Math.min(width * 0.28, 1.2));
        A.e.push(Math.min(1, e), Math.max(0, pr.d) * pr.fall, seed, amount);
        A.a.push(accent[0], accent[1], accent[2]);
        A.b.push(foam[0], foam[1], foam[2]);
        A.s.push(speed, white);
      }
    }
    for (let j = 0; j < rows - 1; j++) {
      for (let i = 0; i < cols - 1; i++) {
        const a = base + j * cols + i, b = a + 1, c = a + cols, d = c + 1;
        A.index.push(a, c, b, b, c, d);
      }
    }
  }
}

/**
 * Free fall from the lip: out metres forward by the time it has dropped `drop`. leaps: depths below the lip
 * of ledges it strikes on the way (it lands in foam and leaps again from rest).
 */
export function fallProfile(drop, out, rows = 28, cave = 0, leaps = []) {
  const p = [];
  if (cave > 0) {
    // the stream on its way out of the dark
    const n = 5;
    for (let i = 0; i < n; i++) p.push({ o: -cave * (1 - i / n), d: -0.04 * (1 - i / n), t: -(cave / 2.5) * (1 - i / n), fall: 0 });
  }
  const stops = [0, ...leaps.filter((d) => d > 0.3 && d < drop - 0.3).sort((a, b) => a - b), drop];
  let t0 = 0;
  for (let k = 0; k < stops.length - 1; k++) {
    const d0 = stops[k], h = stops[k + 1] - d0, T = Math.sqrt((2 * h) / G);
    const n = Math.max(5, Math.round(rows * h / drop) + 1);
    for (let i = k ? 1 : 0; i < n; i++) {
      const s = i / (n - 1), t = s * T, d = d0 + 0.5 * G * t * t;
      const last = i === n - 1 && k < stops.length - 2;
      p.push({ o: out * Math.sqrt(d / drop), d, t: t0 + t, fall: 1, foot: last ? 1 : (k && i === 1 ? 0.6 : 0) });
    }
    t0 += T + 0.15;
  }
  const first = p[0].t;
  for (const q of p) q.t -= first;
  return p;
}

/** A sheet running down `steps` steps: run metres forward, drop metres down in all. */
export function stairProfile(drop, run, steps) {
  const rise = drop / steps, tread = run / steps;
  const p = [];
  let t = 0;
  const lean = Math.min(0.08, tread * 0.2);
  p.push({ o: -Math.min(0.5, tread), d: 0, t: 0, fall: 0 });
  t += 0.4;
  for (let s = 0; s < steps; s++) {
    const o0 = s * tread, d0 = s * rise;
    // over the nosing, down the riser, then along the tread below
    p.push({ o: o0, d: d0, t, fall: 0, foot: 0 });
    const tf = Math.sqrt((2 * rise) / G) * 1.6;
    p.push({ o: o0 + lean * 0.5, d: d0 + rise * 0.5, t: t + tf * 0.6, fall: 0.85, foot: 0 });
    p.push({ o: o0 + lean, d: d0 + rise, t: t + tf, fall: 0.6, foot: 1 });
    t += tf;
    p.push({ o: o0 + lean + (tread - lean) * 0.3, d: d0 + rise, t: t + (tread * 0.3) / 1.4, fall: 0, foot: 0.25 });
    t += (tread - lean) / 1.4;
  }
  p.push({ o: steps * tread, d: drop, t, fall: 0, foot: 0 });
  return p;
}

/** A lip from two ends: `bow` metres of bulge towards `facing` in the middle. */
export function lineLip(a, b, facing, bow = 0, step = 0.6) {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
  const n = Math.max(2, Math.ceil(A.distanceTo(B) / step) + 1);
  const dir = new THREE.Vector3().subVectors(B, A).setY(0).normalize();
  let out = new THREE.Vector3(-dir.z, 0, dir.x);
  if (facing && out.dot(facing) < 0) out.negate();
  const lip = [];
  for (let i = 0; i < n; i++) {
    const u = i / (n - 1);
    const p = new THREE.Vector3().lerpVectors(A, B, u).addScaledVector(out, bow * 4 * u * (1 - u));
    // on a bow the water leaves at right angles to the curve
    const slope = bow * 4 * (1 - 2 * u) / Math.max(0.01, A.distanceTo(B));
    const nn = out.clone().addScaledVector(dir, -slope).normalize();
    lip.push({ p, n: nn });
  }
  return lip;
}

export function ringLip(centre, r, seg = 28) {
  const lip = [];
  for (let i = 0; i < seg; i++) {
    const a = (i / seg) * Math.PI * 2;
    const n = new THREE.Vector3(Math.cos(a), 0, Math.sin(a));
    lip.push({ p: new THREE.Vector3(centre.x + n.x * r, centre.y, centre.z + n.z * r), n });
  }
  return lip;
}

let serial = 0;
/**
 * What a fall is: nothing is drawn until it is given to a batch (createFallBatch), which draws every fall
 * of the park in two calls.
 * opts: lip, closed, drop, out, style (shared.styleOf), amount 0..1, cave (metres of stream behind the lip),
 * steps + run (a water stair instead of a free fall), skirt / mist / light (false to leave out).
 */
export function createFall(ctx, opts) {
  const { lip, closed = false, drop, style, amount = 1, cave = 0, steps = 0, run = 0, leaps = [] } = opts;
  const out = opts.out ?? Math.min(2.5, 0.35 + drop * 0.07);
  const stair = steps > 0;
  const profile = stair ? stairProfile(drop, run, steps) : fallProfile(drop, out, Math.max(8, Math.min(40, Math.round(drop * 2.5) + 8)), cave, leaps);
  const reach = stair ? run : out;
  const seed = (serial++ * 7.31) % 50;

  // where it lands
  const foot = lip.map((l) => ({ p: new THREE.Vector3(l.p.x + l.n.x * reach, l.p.y - drop, l.p.z + l.n.z * reach), n: l.n }));
  const centre = foot.reduce((s, f) => s.add(f.p), new THREE.Vector3()).divideScalar(foot.length);
  const width = lip.reduce((s, l, i) => (i ? s + l.p.distanceTo(lip[i - 1].p) : 0), 0) + (closed ? lip[0].p.distanceTo(lip[lip.length - 1].p) : 0);
  const box = new THREE.Box3();
  for (const l of lip) box.expandByPoint(l.p);
  for (const f of foot) box.expandByPoint(f.p);

  let light = null;
  const big = Math.sqrt(Math.max(0.2, drop)) * (0.5 + 0.5 * amount);
  if (opts.light !== false && drop > 1.5) {
    const n = foot[foot.length >> 1].n;
    // a breath of the land's colour on the rock, not a lamp: the water itself is not a light source
    light = ctx.lights?.add({
      pos: [centre.x + n.x * 1.2, centre.y + Math.min(2.5, drop * 0.3), centre.z + n.z * 1.2], color: style.accent,
      intensity: Math.min(1.3, 0.3 + drop * 0.045) * style.glow * amount, radius: Math.max(6, Math.min(16, drop * 0.8 + 4)),
    });
    if (light) light.light.nkWater = true;
  }

  return {
    foot, centre, width, drop, style, stair, lip, closed, amount, profile, reach, seed, box, big,
    skirt: opts.skirt !== false && !stair, mist: opts.mist, leaps,
    // white water with a blue shadow whatever the land's colour (0 = a sheet of the style's colour)
    white: Math.max(0, Math.min(1, opts.white ?? (stair ? 0 : 1))),
    spread: opts.spread ?? (closed || stair || drop < 2.5 ? 0 : 0.3),
    radius: Math.hypot(width, drop) / 2 + 3,
    /**
     * A stand-in that is never drawn, to hang under the land's root: the boat captain and the ambience find
     * falling water by meshes of this name (rides/kit.js landmark, audio/ambience.js).
     */
    proxy() {
      const m = new THREE.Mesh(ribbonGeometry(lip, profile, { closed, shells: 1 }), new THREE.MeshBasicMaterial({ name: 'nk_waterfall_proxy', visible: false }));
      m.name = 'static_waterfall_nk';
      m.userData.nkCast = false;
      m.userData.nkWater = true;
      m.matrixAutoUpdate = false;
      return m;
    },
    dispose() { light?.remove(); },
  };
}

/** Every fall in two draw calls: the shells and skirts, and the mist and drops. rebuild(falls, tier). */
export function createFallBatch(ctx) {
  const group = new THREE.Group();
  group.name = 'water_falls';
  ctx.scene.add(group);
  const uniforms = { tWNoise: shared.tWNoise, uWTime: shared.uWTime };
  const ribbonMat = new THREE.MeshStandardNodeMaterial({
    name: 'nk_waterfall',
    color: 0x9fd8f0,
    emissive: 0x3b8ca8,
    emissiveIntensity: 0.55,
    roughness: 0.25,
    metalness: 0.05,
    transparent: true,
    opacity: 0.68,
    depthWrite: false,
    side: THREE.DoubleSide,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -4,
  });
  const partMat = new THREE.MeshBasicNodeMaterial({
    name: 'nk_water_mist',
    color: 0xcbe8f8,
    transparent: true,
    opacity: 0.25,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  let ribbons = null, parts = null;
  const rgb = (c, k = 1) => [c.r * k, c.g * k, c.b * k];
  const SHADE = new THREE.Color('#bcd6f2'), WHITE = new THREE.Color(1, 1, 1);
  const body = (f) => { const c = f.style.accent.clone().multiplyScalar(f.style.glow).lerp(SHADE.clone().multiplyScalar(0.5), f.white); return [c.r, c.g, c.b]; };
  const froth = (f) => rgb(f.style.foam.clone().lerp(WHITE, f.white));
  return {
    group,
    rebuild(falls, tier) {
      for (const m of [ribbons, parts]) if (m) { m.geometry.dispose(); m.removeFromParent(); }
      ribbons = parts = null;
      if (!falls.length) return;
      const A = newArrays();
      // skirts first: they lie under the shells
      if (tier.q > 0) {
        for (const f of falls) {
          if (!f.skirt) continue;
          const span = 0.5 + f.big * 0.75;
          const prof = [0, 0.25, 0.5, 0.75, 1].map((r) => ({ o: f.reach - span * 0.45 + r * span * 1.45, d: f.drop - 0.04, t: r, fall: 0 }));
          appendRibbon(A, f.lip, prof, { closed: f.closed, shells: 1, kind: 5, seed: f.seed, amount: f.amount, accent: body(f), foam: froth(f) });
        }
      }
      for (const f of falls) {
        appendRibbon(A, f.lip, f.profile, {
          closed: f.closed, shells: f.stair ? 1 : tier.layers, seed: f.seed, amount: f.amount,
          accent: body(f), foam: froth(f), speed: f.stair ? 0.8 : 1, spread: f.spread, white: f.white,
        });
      }
      ribbons = new THREE.Mesh(toGeometry(A), ribbonMat);
      ribbons.name = 'water_fall_ribbons';
      ribbons.renderOrder = 2;
      ribbons.frustumCulled = false;
      ribbons.userData.nkWater = true;
      ribbons.userData.nkCast = false;
      group.add(ribbons);

      if (!tier.mist) return;
      const base = [], dir = [], seed = [], par = [], col = [];
      for (const f of falls) {
        if (f.mist === false || f.drop < 0.8) continue;
        const scale = (f.mist ?? 1) * tier.mist;
        // a tall fall gives most of itself to the air
        const nm = Math.round(Math.min(70, Math.max(6, f.width * 1.6 + f.drop * 1.7)) * scale * (f.stair ? 0.3 : 1) * (1 + 0.3 * f.white));
        const nd = f.stair ? 0 : Math.round(Math.min(50, Math.max(6, f.width * 4)) * scale);
        const white = rgb(f.style.foam.clone().lerp(WHITE, f.white), 0.36 + 0.08 * f.white), tint = rgb(f.style.accent, 0.03 * f.style.glow * (1 - f.white));
        for (let i = 0; i < nm + nd; i++) {
          const u = Math.random() * (f.foot.length - 1), i0 = Math.floor(u), k = u - i0;
          const a = f.foot[i0], b = f.foot[Math.min(f.foot.length - 1, i0 + 1)];
          // some of the mist hangs beside the column on the way down
          let up = i < nm && f.drop > 5 && Math.random() < 0.4 ? Math.random() * f.drop * 0.6 : 0;
          if (f.leaps.length && Math.random() < 0.45) up = f.drop - f.leaps[Math.floor(Math.random() * f.leaps.length)];
          const back = f.reach * (1 - Math.sqrt(Math.max(0, 1 - up / f.drop)));
          base.push(a.p.x + (b.p.x - a.p.x) * k - a.n.x * back, a.p.y + up, a.p.z + (b.p.z - a.p.z) * k - a.n.z * back);
          const side = (Math.random() - 0.5) * 0.9;
          dir.push(a.n.x - a.n.z * side, 0, a.n.z + a.n.x * side);
          seed.push(Math.random(), Math.random(), Math.random(), i < nm ? 0 : 1);
          par.push(f.drop, Math.min(9, 1.5 + f.drop * 0.45) * (up ? 0.4 : 1), f.amount, 0);
          col.push(white[0] + tint[0], white[1] + tint[1], white[2] + tint[2]);
        }
      }
      const n = seed.length / 4;
      if (!n) return;
      const g = new THREE.InstancedBufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
      g.setIndex([0, 1, 2, 0, 2, 3]);
      g.setAttribute('aBase', new THREE.InstancedBufferAttribute(new Float32Array(base), 3));
      g.setAttribute('aOut', new THREE.InstancedBufferAttribute(new Float32Array(dir), 3));
      g.setAttribute('aSeed', new THREE.InstancedBufferAttribute(new Float32Array(seed), 4));
      g.setAttribute('aPar', new THREE.InstancedBufferAttribute(new Float32Array(par), 4));
      g.setAttribute('aCol', new THREE.InstancedBufferAttribute(new Float32Array(col), 3));
      g.instanceCount = n;
      parts = new THREE.Mesh(g, partMat);
      parts.name = 'water_fall_mist';
      parts.frustumCulled = false;
      parts.renderOrder = 3;
      parts.userData.nkWater = true;
      group.add(parts);
    },
    dispose() { group.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); }); group.removeFromParent(); },
  };
}
