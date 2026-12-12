// Heartbreaker Express: banked, gravity driven, first person.
import * as THREE from 'three';
import {
  TAU, clamp, lerp, smooth, rand, v3, UP, mesh, box, ball, cyl, stdMat, glowMat, glowSprite, glowPool, goldMat,
  heartPoint, markOf, nodeOf, pathOf, sampleCurve, cloneDynMany, localBox, modelQuat, stow, groundAt, onGround, safe,
} from './kit.js';

const CARS = 5;

// ---------------------------------------------------------------- which way is up along the track
// The PATH "coaster" may say how the car sits on the rails, one value per PATH point (docs/maps/LAND_AGENT.md):
//   up    [[x, y, z], ...]  the car's up vector (three space, as the points). Unambiguous; best for inversions.
//   bank  [radians, ...]    roll about the direction of travel from the upright (gravity) frame, + leans the
//                           car's up to its LEFT, pi = upside down (blender/scripts/asset_coaster.py
//                           ride_path). Where the track is near vertical the upright frame means nothing, so
//                           those points are carried over from their neighbours without twisting.
//   roll  [radians, ...]    roll (same sign) from the frame that follows the track without twisting, which
//                           starts upright at the first point. For hand-laid tracks.
// With none of these the car banks into turns by its speed, as it always did (level tracks only).

const _q = new THREE.Quaternion();
/** Carries u from a point where the track runs along a to one where it runs along b, without twisting. */
function carry(u, a, b) {
  return across(u.applyQuaternion(_q.setFromUnitVectors(a, b)), b);
}
/** The part of u square to the track direction t, unit length (null if there is none). */
function across(u, t) {
  u.addScaledVector(t, -u.dot(t));
  return u.lengthSq() > 1e-8 ? u.normalize() : null;
}
/** Upright on a track running along t: null where it runs (nearly) straight up or down. */
function upright(t, steep = 0.95) {
  return Math.abs(t.y) > steep ? null : v3(0, 1, 0).addScaledVector(t, -t.y).normalize();
}

/**
 * The car's up at every sample of `track` (sampleCurve of path.curve), from the PATH's up / bank / roll.
 * Returns { ups, from } or null when the PATH gives none of them.
 */
export function trackUps(path, track) {
  const { tans, count: N, ds, closed } = track;
  const props = path.props || {};
  const ctrl = path.curve.points;
  const n = ctrl.length;
  const given = ['up', 'bank', 'roll'].find((k) => Array.isArray(props[k]) && props[k].length === n);
  for (const k of ['up', 'bank', 'roll']) {
    if (Array.isArray(props[k]) && props[k].length !== n) console.warn(`[coaster] PATH "coaster" has ${n} points but ${props[k].length} "${k}" values: ignored`);
  }
  if (!given) return null;
  const wrapC = (i) => (closed ? ((i % n) + n) % n : clamp(i, 0, n - 1));
  // where each PATH point lies along the sampled track
  const lens = path.curve.getLengths();
  const D = lens.length - 1;
  const sOf = (i) => { const f = (closed ? i / n : i / (n - 1)) * D, a = Math.min(D, Math.floor(f)); return lens[a] + (lens[Math.min(D, a + 1)] - lens[a]) * (f - a); };
  const at = Array.from({ length: n }, (_, i) => sOf(i));
  const span = closed ? n : n - 1; // segments between PATH points
  let seg = 0;
  const locate = (s) => { // -> [point before, point after, share of the way]
    while (seg < span - 1 && s >= sOf(seg + 1)) seg++;
    const a = at[seg], b = seg + 1 < n ? at[seg + 1] : lens[D];
    return [seg, wrapC(seg + 1), b > a ? clamp((s - a) / (b - a), 0, 1) : 0];
  };

  if (given === 'roll') {
    // the frame that follows the track without twisting, upright at the start ...
    const frame = [upright(tans[0], 0.999) || v3(1, 0, 0)];
    for (let i = 1; i < N; i++) frame.push(carry(frame[i - 1].clone(), tans[i - 1], tans[i]) || frame[i - 1].clone());
    let slip = 0;
    if (closed) { // ... which on a circuit must come home as it left: the leftover twist is spread over the lap
      const home = carry(frame[N - 1].clone(), tans[N - 1], tans[0]) || frame[0];
      slip = Math.atan2(v3().crossVectors(frame[0], home).dot(tans[0]), frame[0].dot(home));
    }
    const ups = frame.map((u, i) => {
      const [a, b, k] = locate(i * ds);
      const angle = lerp(Number(props.roll[a]) || 0, Number(props.roll[b]) || 0, k) + (slip * i) / N;
      // + leans to the car's left (up x forward)
      return v3().crossVectors(u, tans[i]).multiplyScalar(Math.sin(angle)).addScaledVector(u, Math.cos(angle)).normalize();
    });
    return { ups, from: 'roll' };
  }

  // up at each PATH point
  const cT = ctrl.map((_, i) => v3().subVectors(ctrl[wrapC(i + 1)], ctrl[wrapC(i - 1)]).normalize());
  const cU = ctrl.map((_, i) => {
    if (given === 'up') { const u = props.up[i]; return Array.isArray(u) ? across(v3(u[0], u[1], u[2]), cT[i]) : null; }
    const g = upright(cT[i]);
    const b = Number(props.bank[i]);
    if (!g || !Number.isFinite(b)) return null;
    return v3().crossVectors(g, cT[i]).multiplyScalar(Math.sin(b)).addScaledVector(g, Math.cos(b)).normalize();
  });
  const known = cU.map((u, i) => (u ? i : -1)).filter((i) => i >= 0);
  if (!known.length) return null;
  // points without one (vertical track under "bank") take theirs from both neighbours, carried without twist
  known.forEach((a, k) => {
    let b = known[(k + 1) % known.length];
    if (k === known.length - 1) { if (!closed) return; b += n; }
    const gap = b - a - 1;
    if (gap < 1) return;
    const fwd = [], back = [];
    let u = cU[a].clone();
    for (let j = 1; j <= gap; j++) { u = carry(u.clone(), cT[wrapC(a + j - 1)], cT[wrapC(a + j)]) || u; fwd.push(u); }
    u = cU[wrapC(b)].clone();
    for (let j = gap; j >= 1; j--) { u = carry(u.clone(), cT[wrapC(a + j + 1)], cT[wrapC(a + j)]) || u; back[j - 1] = u; }
    for (let j = 1; j <= gap; j++) {
      const f = fwd[j - 1], w = j / (gap + 1);
      cU[wrapC(a + j)] = f.dot(back[j - 1]) > 0 ? f.clone().lerp(back[j - 1], w).normalize() : f;
    }
  });
  if (!closed) { // open ends beyond the first and last known point
    for (let i = known[0] - 1; i >= 0; i--) cU[i] = carry(cU[i + 1].clone(), cT[i + 1], cT[i]) || cU[i + 1].clone();
    for (let i = known[known.length - 1] + 1; i < n; i++) cU[i] = carry(cU[i - 1].clone(), cT[i - 1], cT[i]) || cU[i - 1].clone();
  }
  // and between the points the up turns evenly from one to the next
  const ups = [];
  for (let i = 0; i < N; i++) {
    const [a, b, k] = locate(i * ds);
    const u = cU[a].clone().lerp(cU[b], k);
    ups.push(across(u, tans[i]) || across(cU[a].clone(), tans[i]) || (ups[i - 1] ? ups[i - 1].clone() : v3(0, 1, 0)));
  }
  return { ups, from: given };
}

export function createCoaster(ctx) {
  // the track is the land's PATH; without one there is nothing to ride
  const path = pathOf(ctx, 'coaster');
  if (!path) {
    console.warn('[coaster] no PATH "coaster" in the circuit data: Heartbreaker Express stays in the shed');
    return null;
  }
  const root = new THREE.Group();
  root.name = 'rides_coaster';
  ctx.scene.add(root);

  const track = sampleCurve(path.curve, true, 0.75);
  const L = track.length;
  const { count: N, ds, pts, tans } = track;
  // heights along the ride are told from the track's own lowest point, not from the park's zero
  let low = Infinity;
  for (const p of pts) low = Math.min(low, p.y);

  // Speed profile: one lap of energy simulation with a launch and a chain lift.
  const speed = new Float32Array(N);
  const lift = new Uint8Array(N);
  let v2 = 9;
  for (let i = 0; i < N; i++) {
    let v = Math.sqrt(v2);
    const slope = tans[i].y;
    let acc = -9.81 * slope - 0.0021 * v2 - 0.1;
    if (i * ds < 28) acc += 5.5;
    v2 = Math.max(4, v2 + 2 * acc * ds);
    v = Math.sqrt(v2);
    if (slope > 0.07 && v < 7) { v = 7; lift[i] = 1; }
    v = clamp(v, 6, 27);
    speed[i] = v;
    v2 = v * v;
  }

  // How the car sits on the rails: what the PATH says (up, bank or roll per point: loops, corkscrews and
  // helices ride through on those), else it leans into the turn in proportion to the centripetal acceleration.
  let steepest = 0;
  for (const t of tans) steepest = Math.max(steepest, Math.abs(t.y));
  const said = safe('coaster frame', () => trackUps(path, track), null);
  let ups = said?.ups;
  if (!ups && steepest > 0.9) {
    // a track that stands on end with nothing to say which way up the car is: follow it without twisting
    console.warn('[coaster] PATH "coaster" goes vertical but has no "up", "bank" or "roll" per point: the cars keep an untwisted frame (docs/maps/LAND_AGENT.md)');
    ups = trackUps({ curve: path.curve, props: { roll: path.curve.points.map(() => 0) } }, track).ups;
  }
  if (!ups) {
    const rawBank = new Float32Array(N);
    const right = v3();
    const turn = v3();
    for (let i = 0; i < N; i++) {
      right.crossVectors(tans[i], UP).normalize();
      turn.copy(tans[track.wrap(i + 1)]).sub(tans[track.wrap(i - 1)]).divideScalar(2 * ds);
      rawBank[i] = (speed[i] * speed[i] * turn.dot(right)) / 9.81;
    }
    ups = [];
    for (let i = 0; i < N; i++) {
      let b = 0;
      for (let j = -7; j <= 7; j++) b += rawBank[track.wrap(i + j)];
      b = clamp(b / 15, -1.5, 1.5);
      right.crossVectors(tans[i], UP).normalize();
      const u = v3().crossVectors(right, tans[i]).addScaledVector(right, b).normalize();
      ups.push(u);
    }
  }
  // the chain only clanks on an upright climb (a slow crawl over the top of a loop is not a lift hill)
  for (let i = 0; i < N; i++) if (lift[i] && (ups[i].y < 0.5 || tans[i].y > 0.8)) lift[i] = 0;
  // PATH props.lifts = [[from, to], ...] (metres along the path) names the chain lifts: then only those clank.
  // It changes no speed (blender/scripts/asset_coaster.py validate() mirrors the speed model above).
  const chains = Array.isArray(path.props.lifts) ? path.props.lifts.filter((c) => Array.isArray(c) && c.length === 2) : null;
  if (chains) for (let i = 0; i < N; i++) lift[i] = lift[i] && chains.some(([s0, s1]) => i * ds >= s0 && i * ds <= s1) ? 1 : 0;
  const upAt = (s, out = v3()) => {
    const [a, b, k] = track.index(s);
    out.copy(ups[a]).lerp(ups[b], k);
    return out.lengthSq() > 1e-6 ? out.normalize() : out.copy(ups[a]);
  };

  // Rails of our own when the land's model is not there (its car is modelled with the track).
  const source = nodeOf(ctx, 'DYN__coaster_car');
  if (!source) {
    const railMat = stdMat(0xe0448f, { metalness: 0.7, roughness: 0.3, emissive: 0x3a0a22 });
    for (const side of [-0.55, 0.55]) {
      const line = [];
      for (let s = 0; s < L; s += 1.2) {
        const t = track.tangent(s);
        const r = v3().crossVectors(t, upAt(s)).normalize();
        line.push(track.point(s).addScaledVector(r, side));
      }
      mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(line, true), line.length, 0.09, 6, true),
        railMat, 0, 0, 0, root);
    }
    const iron = stdMat(0x1b1624, { metalness: 0.7 });
    for (let s = 0; s < L; s += 7) {
      const p = track.point(s);
      const g = groundAt(ctx, p.x, p.z, p.y);
      if (p.y - g > 1.5) cyl(0.12, 0.18, p.y - g, iron, p.x, (p.y + g) / 2, p.z, root, 6);
    }
  }

  // The train.
  let carLen = 2.4;
  const eyeH = source ? 1.48 : 1.45; // just above the front-row headrests
  if (source) {
    const b = localBox(source);
    if (!b.isEmpty()) carLen = clamp(b.max.z - b.min.z, 1.4, 4);
    stow(source);
  }
  const standIn = () => {
    const g = new THREE.Group();
    const body = stdMat(0xe0448f, { metalness: 0.6, roughness: 0.25, emissive: 0x44082a });
    box(1.4, 0.55, 2.2, body, 0, 0.45, 0, g);
    ball(0.7, body, 0, 0.45, 1.05, g).scale.set(1, 0.45, 0.6);
    box(1.3, 0.8, 0.22, stdMat(0x3a1450), 0, 1.0, -0.75, g);
    const gold = goldMat();
    box(1.5, 0.08, 2.25, gold, 0, 0.75, 0, g);
    cyl(0.04, 0.04, 1.2, gold, 0, 1.02, 0.35, g, 6).rotation.z = Math.PI / 2;
    return g;
  };
  const copies = source ? cloneDynMany(source, CARS, root) : null; // one draw per material for the train
  const cars = [];
  for (let i = 0; i < CARS; i++) {
    const car = copies ? copies[i] : standIn();
    const under = glowSprite(i % 2 ? 0x69f0ff : 0xff4fb4, 2.4, 0.55);
    under.position.y = 0.15;
    car.add(under);
    if (i === 0) {
      for (const x of [-0.45, 0.45]) {
        const head = glowSprite(0xfff0c8, 0.55, 0.9);
        head.position.set(x, 0.55, carLen / 2 + 0.1);
        car.add(head);
      }
    }
    root.add(car);
    cars.push(car);
  }
  const spacing = carLen + 0.35;

  function placeTrain(s) {
    cars.forEach((car, i) => {
      const cs = s - i * spacing;
      track.point(cs, car.position);
      modelQuat(track.tangent(cs), upAt(cs), car.quaternion);
    });
  }

  // Neon hearts to fly through.
  const hearts = [];
  const heartPts = [];
  for (let i = 0; i < 48; i++) {
    const [x, y] = heartPoint((i / 48) * TAU, 3.3);
    heartPts.push(v3(x, y, 0));
  }
  const heartGeo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(heartPts, true), 96, 0.09, 6, true);
  [0.11, 0.37, 0.58, 0.79].forEach((f, i) => {
    const s = f * L;
    const m = mesh(heartGeo, glowMat(i % 2 ? 0xb06bff : 0xff2e9e, 2.2), 0, 0, 0, root);
    modelQuat(track.tangent(s), upAt(s), m.quaternion);
    track.point(s, m.position).addScaledVector(upAt(s), 1.4);
    hearts.push(m);
  });

  // Station glow, on the platform one boards from.
  const boarding = markOf(ctx, 'RIDE', 'coaster')?.pos.clone()
    || onGround(ctx, track.point(0).addScaledVector(v3().crossVectors(tans[0], UP).normalize(), -3));
  const pool = glowPool(0xff4fb4, 7, 0.35);
  pool.position.set(boarding.x, boarding.y + 0.08, boarding.z);
  root.add(pool);

  // Speed streaks around the rider.
  const STREAKS = 90;
  const streakData = [];
  for (let i = 0; i < STREAKS; i++) streakData.push({ a: rand(0, TAU), r: rand(1.6, 5), z: rand(-4, 16) });
  const streakGeo = new THREE.BufferGeometry();
  streakGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(STREAKS * 6), 3));
  const streaks = new THREE.LineSegments(streakGeo, new THREE.LineBasicMaterial({
    color: 0xd9c8ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending,
  }));
  streaks.frustumCulled = false;
  streaks.visible = false;
  root.add(streaks);

  // Hearts thrown when hands go up.
  const thrown = [];

  function brake(v, remaining) {
    return Math.min(v, Math.max(1.6, remaining * 0.38 + 1));
  }
  const profile = (s) => { const [a, b, k] = track.index(s); return lerp(speed[a], speed[b], k); };

  const amb = { s: 0, v: 2, dwell: 4 };
  let ride = null;

  return {
    id: 'coaster',
    pos: boarding,
    choices: [{ label: 'Ride', value: 'go' }],

    ambient(dt, t) {
      hearts.forEach((h, i) => h.scale.setScalar(1 + 0.04 * Math.sin(t * 5 + i)));
      if (ride) return;
      if (amb.dwell > 0) {
        amb.dwell -= dt;
      } else {
        const rem = L - amb.s;
        amb.v = lerp(amb.v, brake(profile(amb.s), rem), Math.min(1, dt * 2.5));
        amb.s += amb.v * dt;
        if (amb.s >= L - 0.4) { amb.s = 0; amb.v = 2; amb.dwell = 7; }
      }
      placeTrain(amb.s);
    },

    start(session) {
      const laps = L < 260 ? 2 : 1;
      ride = { s: 0, v: 0, t: 0, total: L * laps, clank: 0, wind: 0, drop: false, flash: 0, done: 0, launched: false, up: null };
      placeTrain(0);
      streaks.visible = true;
      session.say('Dr. Violette Ohm', 'Bar down. Snug? Good. Launching in three.', 4);
      session.sfx('horn', { volume: 0.7 });
    },

    step(dt, t, session) {
      const r = ride;
      r.t += dt;
      const remaining = r.total - r.s;
      if (r.t > 3.6) {
        if (!r.launched) { r.launched = true; session.sfx('launch'); session.say('Fenna Rask', 'Hold the bar. Here we go!', 2.5); }
        const target = brake(profile(r.s), remaining);
        r.v = lerp(r.v, target, Math.min(1, dt * (r.s < 30 ? 1.3 : 3)));
        r.s = Math.min(r.total, r.s + r.v * dt);
      }
      placeTrain(r.s);

      const [i] = track.index(r.s);
      const tan = track.tangent(r.s);
      const up = upAt(r.s);
      const ahead = track.tangent(r.s + 3 + r.v * 0.15);
      const look = tan.clone().lerp(ahead, 0.55).normalize();
      const shake = clamp(r.v / 27, 0, 1);
      const eye = track.point(r.s).addScaledVector(up, eyeH).addScaledVector(tan, source ? 0.22 : -0.25);
      eye.x += rand(-1, 1) * 0.014 * shake;
      eye.y += rand(-1, 1) * 0.018 * shake + (lift[i] ? Math.abs(Math.sin(r.t * 18)) * 0.012 : 0);
      eye.z += rand(-1, 1) * 0.014 * shake;
      // The rider's horizon. Upside down the camera goes with the car, all the way round and without a jump
      // (the frame along the track is continuous). The right way up it takes only part of the bank, and it
      // always turns a little behind the car, so the horizon swings instead of snapping.
      const level = upright(tan);
      const want = up.clone();
      if (level) want.lerp(level, 0.3 * smooth(0.3, 0.8, up.y)).normalize();
      if (!r.up) r.up = want.clone();
      else if (r.up.lerp(want, Math.min(1, dt * 9)).lengthSq() > 1e-6) r.up.normalize();
      else r.up.copy(want);
      if (session.company) { // the front row for two: you on the left, her on the right
        const side = v3().crossVectors(tan, up).normalize();
        session.seat('sit', eye.clone().addScaledVector(side, 0.38).addScaledVector(up, -0.8).addScaledVector(tan, -0.08), tan, up);
        eye.addScaledVector(side, -0.36);
      }
      session.view(eye, look, r.up, 27 * smooth(8, 25, r.v));

      if (lift[i] && r.v > 0.5) {
        r.clank -= dt;
        if (r.clank <= 0) { r.clank = 0.34; session.sfx('coaster_clank', { volume: 0.8 }); }
      }
      r.wind -= dt;
      if (r.v > 11 && r.wind <= 0) {
        r.wind = clamp(1.4 - r.v / 25, 0.35, 1.2);
        session.sfx('whoosh', { volume: clamp(r.v / 27, 0.2, 1) });
      }
      const slopeAhead = track.tangent(r.s + 4).y;
      if (!r.drop && r.launched && slopeAhead < -0.35 && track.point(r.s).y - low > 8) {
        r.drop = true;
        r.flash = 1.2;
        session.sfx('cheer');
        session.say('The Night Bell', 'Hands up if you like.', 2);
      }
      if (r.flash > 0) {
        r.flash -= dt;
        if (r.flash <= 0) {
          session.flash(0.85);
          session.sfx('camera');
          session.say('Open ride camera', 'Click. Great photo.', 2.5);
        }
      }

      // streaks
      const amount = smooth(10, 24, r.v);
      streaks.material.opacity = amount * 0.55;
      streaks.position.copy(eye);
      modelQuat(tan, up, streaks.quaternion);
      const arr = streakGeo.attributes.position.array;
      streakData.forEach((k, j) => {
        k.z -= r.v * dt * 1.7;
        if (k.z < -4) { k.z = rand(10, 18); k.a = rand(0, TAU); }
        const x = Math.cos(k.a) * k.r, y = Math.sin(k.a) * k.r;
        arr.set([x, y, k.z, x, y, k.z + 0.4 + amount * 2.4], j * 6);
      });
      streakGeo.attributes.position.needsUpdate = true;

      for (let j = thrown.length - 1; j >= 0; j--) {
        const h = thrown[j];
        h.life -= dt;
        h.sprite.position.addScaledVector(h.vel, dt);
        h.sprite.material.opacity = clamp(h.life, 0, 1);
        if (h.life <= 0) { root.remove(h.sprite); h.sprite.material.dispose(); thrown.splice(j, 1); }
      }

      session.hud(`${Math.round(r.v * 3.6)} km/h`, r.s / r.total);
      if (r.s >= r.total - 0.6) {
        r.done += dt;
        if (r.done > 1.6) {
          session.say('Fenna Rask', 'Back in one piece. Again?', 3.5);
          return true;
        }
      }
      return false;
    },

    action: {
      label: 'Hands up',
      use(session) {
        if (!ride) return;
        session.sfx('cheer', { volume: 0.7 });
        session.sfx('heart');
        const base = track.point(ride.s + 7).addScaledVector(upAt(ride.s), 2);
        for (let i = 0; i < 18; i++) {
          const sprite = glowSprite(i % 3 ? 0xff4fb4 : 0xffcf5a, rand(0.3, 0.8), 1);
          sprite.position.copy(base);
          root.add(sprite);
          thrown.push({ sprite, vel: v3(rand(-4, 4), rand(-1, 5), rand(-4, 4)), life: rand(0.8, 1.6) });
        }
      },
    },

    stop() {
      ride = null;
      streaks.visible = false;
      thrown.splice(0).forEach((h) => { root.remove(h.sprite); h.sprite.material.dispose(); });
      amb.s = 0; amb.v = 2; amb.dwell = 6;
    },
  };
}
