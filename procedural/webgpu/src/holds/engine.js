// The hold engine: one system that takes the guest's body away from the guest.
//
// A hold is a mode (src/holds/modes/*.js: { kind, styles, run(h) }) played by one mascot on the guest. The
// engine locks the walker, hands the mode a context `h` to script with, and every frame places the guest's
// body where the mode attached it, moves her, runs the mode's camera, reads struggling (movement keys) and
// shows her lines. The mode's run(h) is an async script on game time; it ends on HER condition. Esc pauses
// (game time stops while a sheet is open) and nothing here ever opens a menu.
import * as THREE from 'three';
import { MascotRig } from '../people/mascotRig.js';
import { dampAngle, wrapAngle, yawTo } from '../people/util.js';
import { BASE_FOV } from '../core/player.js';
import { viewFor } from './views.js';

class Cancelled extends Error {}
class Refused extends Cancelled {} // the guest shook their head
const OWNER = 'hold';
/** The parts of the guest she has hold of (c.limp): with a physical body, the rest hangs limp from them (physics/bodies.js). */
const UPRIGHT = ['pelvis', 'torso'];
/** m/s: as fast as a mascot's own legs go (physics/bodies.js MASCOT_MAX); no hold takes anybody along faster. */
export const LEGS = 2.8;
const MOVE_KEYS = /^(Key[WASD]|Arrow(Up|Down|Left|Right))$/;
const smooth = (t) => { t = Math.min(1, Math.max(0, t)); return t * t * (3 - 2 * t); };
const UP = new THREE.Vector3(0, 1, 0);
const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _m = new THREE.Matrix4();

/** Orientation of a carried body from the way its head points (up) and the way its chest faces (front), in her frame. */
export function carriedQuat(up, front, herYaw, out = new THREE.Quaternion()) {
  const y = _v.set(up[0], up[1], up[2]).normalize().clone();
  const z = _v2.set(front[0], front[1], front[2]);
  z.addScaledVector(y, -z.dot(y)).normalize();
  const x = new THREE.Vector3().crossVectors(y, z);
  out.setFromRotationMatrix(_m.makeBasis(x, y, z));
  return out.premultiply(_q.setFromAxisAngle(UP, herYaw));
}

export function createHolds(ctx, { lines, caption, gestures, heart }) {
  const { player, camera, world, bus } = ctx;
  const modes = new Map();
  const rigs = new Map();
  let h = null;
  let ended = -999; // game time the last hold ended
  let clock = 0;
  let lastKind = null;
  let handback = null; // easing the view back to the guest's own camera
  const lastLine = new Map();

  const close = document.createElement('div');
  close.className = 'nk-close';
  ctx.ui.root.append(close);

  const flash = document.createElement('div');
  flash.className = 'nk-flash';
  ctx.ui.root.append(flash);

  const orbit = { yaw: 0, pitch: 0 };
  player.onLook((dYaw, dPitch) => {
    if (!h?.cam) return;
    const free = h.cam.free ?? 1;
    orbit.yaw = THREE.MathUtils.clamp(orbit.yaw - dYaw, -free, free);
    orbit.pitch = THREE.MathUtils.clamp(orbit.pitch - dPitch, -0.45, 0.55);
  });
  window.addEventListener('keydown', (e) => {
    if (!h || e.repeat || !MOVE_KEYS.test(e.code) || ctx.ui.isModalOpen()) return;
    if (e.code === 'KeyS' || e.code === 'ArrowDown') h.struggle.back++;
    h.struggle.count++;
    h.struggle.total++;
    h.struggle.level = Math.min(1, h.struggle.level + 0.22);
  });

  // A shake of the head gets the guest out of any hold: h.no. The modes marked `lets` watch it themselves and put
  // the guest down their own way; the rest are cut short and end in letGo(). Where she has asked something, or the
  // hold is all questions (`asks`), a shake is the answer to that instead. (A crew takes any no as a no.)
  bus.on('guest:verb', ({ verb }) => {
    if (verb !== 'shake' || !h || h.no || (!h.m.crew && (gestures.waiting || h.mode.asks))) return;
    h.no = h.result.no = true;
  });

  function rigOf(m) {
    let rig = rigs.get(m.id);
    if (!rig) {
      rig = new MascotRig(m.actor, m.actor.findBone ? (n) => m.actor.findBone(n) : null);
      m.actor.layers?.push(rig);
      rig.body = player.body; // a hand with fingers lays its palm on the guest
      rigs.set(m.id, rig);
    }
    return rig;
  }

  /** A line of hers for a situation, never the same one twice running. */
  function pickLine(id, situation) {
    const list = lines[id]?.[situation];
    if (!list?.length) return null;
    const key = `${id}/${situation}`;
    let i = Math.floor(Math.random() * list.length);
    if (list.length > 1 && i === lastLine.get(key)) i = (i + 1) % list.length;
    lastLine.set(key, i);
    return list[i];
  }
  const headOf = (m) => () => m.actor.headPosition(_v.clone());

  function makeContext(mode, m, opts) {
    const guest = player.body;
    const rig = rigOf(m);
    const waits = new Set();
    const c = {
      mode, kind: mode.kind, id: m.id, m, rig, guest, opts, ctx,
      style: { ...(mode.styles?.default || {}), ...((!m.styles && mode.styles?.[m.id]) || {}), ...(m.styles?.[mode.kind] || {}), ...(opts.style || {}) },
      t: 0, alive: true, seized: false, limp: null, result: {},
      struggle: { count: 0, total: 0, level: 0, back: 0 },
      no: false, cam: null, tick: null, crowd: null, lines: null, phase: null, others: [], next: null, props: [], look: orbit,
      tr: { pos: new THREE.Vector3(), quat: new THREE.Quaternion(), byHips: false },
      _attach: null, _from: null, _blend: 1, _blendTime: 0.5, _vignette: 0, vignetteNow: 0,

      // ---- time
      wait(seconds) {
        return new Promise((resolve, reject) => waits.add({ left: seconds, resolve, reject }));
      },
      /** Resolves true as soon as test() is, or false after timeout seconds. */
      until(test, timeout = 30) {
        return new Promise((resolve, reject) => waits.add({ left: timeout, test, resolve, reject }));
      },
      /** Run fn(k) with k from 0 to 1 over the given seconds. */
      async over(seconds, fn) {
        let t = 0;
        await c.until(() => { t += c.dt; fn(smooth(t / seconds)); return t >= seconds; }, seconds + 1);
      },

      // ---- words
      /** Her line for a situation (data/moments.json). ask: it waits on a nod or a shake. */
      say(situation, { who = m, ask = false, text = null } = {}) {
        const words = text || pickLine(who.id, c.lines?.[situation] || situation);
        if (!words) return Promise.resolve();
        bus.emit('heart:line', { id: who.id, text: words });
        // awaited or not, it ends with the hold
        const said = new Promise((resolve, reject) => {
          const w = { left: Infinity, resolve, reject };
          waits.add(w);
          caption.say(headOf(who), words, { ask, who: who.id }).then(() => { if (waits.delete(w)) resolve(); });
        });
        said.catch(() => {});
        return said;
      },
      /** Say it and wait for the guest: yes, love (an eager one), no, leave, goon, ignored. */
      async ask(situation, timeout = 8) {
        c.say(situation, { ask: true });
        caption.hold(timeout);
        const answer = await c.guard(gestures.answer(m, { timeout }));
        caption.clear();
        return answer;
      },
      /** Say these exact words (a line from dialogue.json or dates.json). */
      tell(text, opts = {}) { return c.say(null, { ...opts, text }); },
      /** Bring a second mascot into the hold (a tug of war). */
      also(other) {
        if (!ctx.mascots.takeForHold(other.id)) return null;
        c.others.push(other);
        return rigOf(other);
      },
      /** Something made of cloth or felt that exists for this hold only. */
      prop(object) { ctx.scene.add(object); c.props.push(object); return object; },
      /** Movement keys the guest is holding, as a vector in the world (x, z), for leaning one way. */
      push(out) {
        const k = player.keys;
        const ix = (k.has('KeyD') || k.has('ArrowRight') ? 1 : 0) - (k.has('KeyA') || k.has('ArrowLeft') ? 1 : 0);
        const iz = (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0);
        camera.getWorldDirection(_v2).setY(0).normalize();
        return out.set(_v2.x * iz - _v2.z * ix, 0, _v2.z * iz + _v2.x * ix);
      },
      /** Struggles since the last call. */
      struggled() { const n = c.struggle.count; c.struggle.count = 0; return n; },
      guard(promise) {
        return promise.then((v) => { if (!c.alive) throw new Cancelled(); return v; });
      },

      // ---- the guest
      /** Take the body: no more walking until release. The guest turns to face her. */
      seize() {
        if (c.seized) return;
        c.seized = true;
        if (mode.limp) c.limp = UPRIGHT;
        player.lock(OWNER, { body: true });
        const p = player.position;
        const yaw = player.heading;
        guest.root.position.copy(p);
        guest.root.rotation.set(0, yaw, 0);
        c.stand(p.clone(), yawTo(p, m.pos), 0.3);
      },
      /** fn(tr) fills tr.pos / tr.quat every frame (tr.byHips: pos is where the hips go). */
      attach(fn, blend = 0.5) {
        c._from = { pos: guest.root.position.clone(), quat: guest.root.quaternion.clone() };
        c._attach = fn;
        c._blend = blend > 0 ? 0 : 1;
        c._blendTime = Math.max(0.01, blend);
      },
      /** Stand the guest on the ground at a point, facing yaw. */
      stand(pos, yaw, blend = 0.5) {
        const at = pos.clone();
        if (c.limp) c.limp = UPRIGHT; // put down on their feet
        at.y = world.ground(at.x, at.z, at.y);
        const q = new THREE.Quaternion().setFromAxisAngle(UP, yaw);
        c.attach((tr) => { tr.pos.copy(at); tr.quat.copy(q); tr.byHips = false; }, blend);
        return at;
      },
      /** Carry: hips at a point in her frame [left, up, ahead], body along up/front (her frame too). */
      carry(offset, up, front, blend = 0.6, bob = 0.03) {
        c.attach((tr) => {
          const step = m.moving ? Math.sin(c.t * 7.5) * bob * Math.min(1, m.moving / 2) : Math.sin(c.t * 1.6) * 0.008;
          rig.local(offset[0], offset[1] + step - rig.drop - rig.now.bend * 0.35, offset[2] + rig.now.bend * 0.3, tr.pos);
          carriedQuat(up, front, m.yaw, tr.quat);
          tr.byHips = true;
        }, blend);
      },
      squash(x, y, z, rate = 6) { c._squash = { x, y, z, rate }; },
      /** Darken and tint the edges of the view (0..1): face in fleece, under a hat, inside a coat. */
      /** A camera flash. */
      flash() {
        flash.style.transition = 'none';
        flash.style.opacity = '0.9';
        requestAnimationFrame(() => requestAnimationFrame(() => { flash.style.transition = 'opacity .6s'; flash.style.opacity = '0'; }));
      },
      vignette(amount, colour) {
        c._vignette = amount;
        if (colour) close.style.setProperty('--cloth', colour);
      },

      // ---- her
      /** She walks to a point; resolves true on arrival, false if she plainly cannot get there. */
      async herTo(target, speed = 2, stop = 0.15) {
        const to = target.clone();
        const ok = await c.until(() => ctx.mascots.walk(m, to, speed, c.dt, stop) || m.stuck > 1.2, 12);
        m.moving = 0;
        return ok && m.stuck <= 1.2;
      },
      /** She follows a route ({ length, at(s, pos, dir) }); speed may be a function of the hold. */
      async herAlong(path, speed, from = 0, to = path.length) {
        if (path.direct) {
          // no lane route between here and there: she finds her way on foot, round what is in the way, and
          // stops where she can get no further
          const goal = path.points[path.points.length - 1];
          const stop = Math.max(0.3, path.length - to);
          await c.until(() => {
            const v = Math.min(LEGS, typeof speed === 'function' ? speed() : speed);
            return ctx.mascots.walk(m, goal, v, c.dt, stop) || m.stuck > 1.5 || c.no;
          }, 60);
          m.moving = 0;
          return;
        }
        let s = from;
        const dir = new THREE.Vector3();
        await c.until(() => {
          const v = Math.min(LEGS, typeof speed === 'function' ? speed() : speed);
          s = Math.min(to, s + v * c.dt);
          path.at(s, _v, dir);
          m.pos.set(_v.x, world.ground(_v.x, _v.z, _v.y + 0.5), _v.z);
          if (dir.lengthSq() > 1e-6) m.yaw = dampAngle(m.yaw, Math.atan2(dir.x, dir.z), 7, c.dt);
          m.moving = v;
          return s >= to - 0.01 || c.no;
        }, 240);
        m.moving = 0;
      },
      async herTurn(yaw, seconds = 0.5) {
        const from = m.yaw;
        const d = wrapAngle(yaw - from);
        await c.over(seconds, (k) => { m.yaw = from + d * k; });
      },
      /**
       * She comes for the guest, who can still run. Resolves true once she is on them (and has them), false
       * if they got clean away.
       */
      async approach({ reach = 1.3, speed = 3.2, timeout = 7 } = {}) {
        const p = player.position;
        const dist = () => Math.hypot(p.x - m.pos.x, p.z - m.pos.z);
        const got = await c.until(() => {
          if (dist() <= reach + 0.1 || c.no) return true;
          const k = c.dt * speed;
          ctx.mascots.walk(m, p, speed, c.dt, reach);
          if (m.stuck > 0.6 && dist() < 4) m.pos.lerp(_v.copy(p).setY(m.pos.y), Math.min(1, k * 0.5));
          return false;
        }, timeout);
        m.moving = 0;
        if (c.no) { c.say('let_go'); await c.wait(0.9); return false; }
        if (!got && dist() > 4.5) return false;
        c.seize();
        // settle at arm's length, square on
        const yaw = yawTo(m.pos, p);
        const from = m.pos.clone();
        const to = _v.set(p.x - Math.sin(yaw) * reach, m.pos.y, p.z - Math.cos(yaw) * reach).clone();
        to.y = world.ground(to.x, to.z, p.y);
        const y0 = m.yaw;
        await c.over(0.35, (k) => { m.pos.lerpVectors(from, to, k); m.yaw = y0 + wrapAngle(yaw - y0) * k; });
        return true;
      },
      /** A point in her frame: [left, up, ahead] metres from her feet. */
      at(x, y, z, out = new THREE.Vector3()) { return rig.local(x, y, z, out); },
      head: headOf(m),
    };
    c._waits = waits;
    return c;
  }

  function cleanup(c, cancelled) {
    for (const w of c._waits) w.reject(new Cancelled());
    c._waits.clear();
    c.alive = false;
    gestures.cancel();
    caption.clear();
    const guest = c.guest;
    for (const who of [c.m, ...c.others]) {
      rigOf(who).rest();
      who.moving = 0;
      who.holdLook = null;
      who.root.rotation.set(0, who.yaw, 0);
      who.actor.play('idle');
      if (who.state === 'hold') ctx.mascots.afterHold(who.id);
    }
    for (const o of c.props) {
      o.removeFromParent();
      o.traverse((n) => { n.geometry?.dispose(); n.material?.dispose?.(); });
    }
    player.autopilot = null;
    player.avatar.visible = true;
    guest.setPose(null, null, cancelled ? 0 : 0.35);
    guest.arm('L', null);
    guest.arm('R', null);
    flash.style.opacity = '0';
    if (c.seized) {
      // on the ground, upright, where the hips ended up
      guest.play('idle');
      guest.point('hips', _v);
      const yaw = Math.atan2(_v2.set(0, 0, 1).applyQuaternion(guest.root.quaternion).x, _v2.z);
      player.position.set(_v.x, world.ground(_v.x, _v.z, _v.y), _v.z);
      guest.squash.scale.set(1, 1, 1);
      guest.root.quaternion.setFromAxisAngle(UP, yaw);
      // hand the view back looking the way the hold's camera was
      camera.getWorldDirection(_v2);
      player.yaw = Math.atan2(_v2.x, _v2.z);
      player.pitch = Math.asin(THREE.MathUtils.clamp(_v2.y, -1, 1));
      player.heading = yaw;
      handback = { pos: camera.position.clone(), quat: camera.quaternion.clone(), fov: camera.fov, t: 0 };
      player.release(OWNER);
      camera.fov = handback.fov;
      camera.updateProjectionMatrix();
    }
    close.style.opacity = '0';
    ctx.audio.duck?.(false);
    ended = clock;
    lastKind = c.kind;
  }

  /** The guest shook their head: hands off, the guest on their feet a step away from her, wherever the mode had got to. */
  async function letGo(c) {
    const { m, guest } = c;
    c.phase = 'out';
    c.tick = c.crowd = null;
    for (const who of [m, ...c.others]) { rigOf(who).rest(); who.actor.play('idle'); }
    for (const o of c.props) o.visible = false;
    player.autopilot = null;
    player.avatar.visible = true;
    ctx.audio.duck?.(false);
    c.squash(1, 1, 1);
    c.vignette(0);
    guest.arm('L', null);
    guest.arm('R', null);
    c.say('let_go');
    if (c.seized) {
      const y = world.ground(m.pos.x, m.pos.z, m.pos.y + 0.3);
      // a place to stand, r metres from a point, the nearest there is to the way `yaw`
      const room = (from, yaw, r) => {
        for (const a of [0, 0.8, -0.8, 1.6, -1.6, 2.4, -2.4, Math.PI]) {
          const at = new THREE.Vector3(from.x + Math.sin(yaw + a) * r, y, from.z + Math.cos(yaw + a) * r);
          at.y = world.ground(at.x, at.z, y + 0.3);
          if (Math.abs(at.y - y) < 0.5 && !world.blocked(at, 0.3)) return at;
        }
        return null;
      };
      const was = m.pos.clone(), tilt = m.root.rotation.z;
      const hers = (world.blocked(_v.copy(m.pos).setY(y), 0.25) && room(m.pos, m.yaw, 1)) || m.pos.clone().setY(y); // up off a bench
      const hips = guest.point('hips', new THREE.Vector3());
      const way = Math.hypot(hips.x - hers.x, hips.z - hers.z) > 0.25 ? yawTo(hers, hips) : m.yaw;
      const spot = room(hers, way, 1.1) || hips;
      guest.play('idle', { fade: 0.4 });
      guest.setPose(null, null, 0.5);
      c.stand(spot, yawTo(spot, hers), 0.6);
      const y0 = m.yaw, turn = wrapAngle(yawTo(hers, spot) - y0);
      await c.over(0.6, (k) => { m.pos.lerpVectors(was, hers, k); m.yaw = y0 + turn * k; m.root.rotation.z = tilt * (1 - k); });
    }
    await c.wait(1);
  }

  async function start(kind, id, opts = {}) {
    const mode = modes.get(kind);
    const m = ctx.mascots.get(id);
    if (!mode || !m || h || !player.body) return { ok: false, reason: !mode ? 'unknown' : h ? 'busy' : 'unready' };
    if (!ctx.mascots.takeForHold(id)) return { ok: false, reason: 'taken' };
    const c = makeContext(mode, m, opts);
    h = c;
    orbit.yaw = orbit.pitch = 0;
    c.camStart = null;
    gestures.cancel(); // whatever she was waiting to hear, this is what happens instead
    bus.emit('hold:start', { kind, id });
    let cancelled = false;
    try {
      try { await mode.run(c); } catch (e) {
        if (!(e instanceof Refused) || !c.alive) throw e;
        await letGo(c);
      }
    } catch (e) {
      cancelled = true;
      if (!(e instanceof Cancelled)) console.error(`[holds] ${kind} on ${id} failed`, e);
    }
    cleanup(c, cancelled);
    h = null;
    if (!cancelled && !c.result.fled && !c.result.no) {
      heart.note(id, kind);
      heart.warm(id, mode.warmth ?? 2);
      heart.tonight.held++;
    }
    const result = { ok: !cancelled && !c.result.fled, kind, id, others: c.others.map((o) => o.id), ...c.result };
    bus.emit('hold:end', result);
    if (c.next && !cancelled && !c.no) return start(c.next.kind, c.next.id || id, c.next.opts || {});
    return result;
  }

  function placeGuest(c, dt) {
    if (!c.seized || !c._attach) return;
    const guest = c.guest;
    const tr = c.tr;
    tr.byHips = false;
    c._attach(tr);
    if (c._squash) {
      const s = guest.squash.scale;
      const k = Math.min(1, dt * c._squash.rate);
      s.set(s.x + (c._squash.x - s.x) * k, s.y + (c._squash.y - s.y) * k, s.z + (c._squash.z - s.z) * k);
    }
    if (tr.byHips) _v.set(0, guest.hipHeight * guest.squash.scale.y, 0).applyQuaternion(tr.quat).negate().add(tr.pos);
    else _v.copy(tr.pos);
    c._blend = Math.min(1, c._blend + dt / c._blendTime);
    if (c._blend < 1) {
      const k = smooth(c._blend);
      guest.root.position.lerpVectors(c._from.pos, _v, k);
      guest.root.quaternion.slerpQuaternions(c._from.quat, tr.quat, k);
    } else {
      guest.root.position.copy(_v);
      guest.root.quaternion.copy(tr.quat);
    }
    guest.root.updateMatrixWorld(true);
    guest.point('hips', _v2);
    player.position.set(_v2.x, world.ground(_v2.x, _v2.z, _v2.y), _v2.z);
  }

  const camState = { pivot: new THREE.Vector3(), yaw: 0, pitch: 0, dist: 4, fov: BASE_FOV, set: false };
  function placeCamera(c, dt) {
    const rig = c.cam;
    if (!rig) { camState.set = false; return; }
    const view = c.opts.view ? { ...viewFor(c.kind, c.id), ...c.opts.view } : viewFor(c.kind, c.id);
    const pivot = rig.pivot(_v);
    pivot.y += view.up;
    const pitch = (rig.pitch ?? -0.1) + view.pitch + orbit.pitch;
    const dist = (typeof rig.dist === 'function' ? rig.dist() : rig.dist) + view.back;
    const s = camState;
    // a wall behind the camera: swing round to a side with room rather than press the lens against it
    const base = (typeof rig.yaw === 'function' ? rig.yaw() : rig.yaw) + view.yaw + orbit.yaw;
    s.check = (s.check || 0) - dt;
    if (s.check <= 0) {
      s.check = 0.25;
      let best = s.swing || 0, bestReach = player.boomReach(pivot, base + best, pitch, dist);
      if (bestReach < dist * 0.8) {
        for (const a of [0, 0.7, -0.7, 1.4, -1.4, 2.2, -2.2, 3.14]) {
          const r = player.boomReach(pivot, base + a, pitch, dist);
          if (r > bestReach + 0.3) { best = a; bestReach = r; }
          if (r >= dist * 0.8) break;
        }
      } else if (best && player.boomReach(pivot, base, pitch, dist) >= dist * 0.95) best = 0;
      s.swing = best;
    }
    const yaw = base + (s.swing || 0);
    if (!s.set) {
      s.set = true;
      s.pivot.copy(pivot);
      s.yaw = yaw;
      s.pitch = pitch;
      s.dist = dist;
      s.swing = 0;
      c.camStart = { pos: camera.position.clone(), quat: camera.quaternion.clone(), fov: camera.fov, t: 0 };
    }
    const rate = rig.rate ?? 3;
    s.pivot.lerp(pivot, Math.min(1, dt * 8));
    s.yaw = dampAngle(s.yaw, yaw, rate, dt);
    s.pitch += (pitch - s.pitch) * Math.min(1, dt * rate);
    s.dist += (dist - s.dist) * Math.min(1, dt * rate);
    player.boomCamera(s.pivot, s.yaw, s.pitch, s.dist, dt, rig.shoulder ?? 0);
    // never inside her
    for (const who of [c.m, ...c.others]) {
      const dx = camera.position.x - who.pos.x, dz = camera.position.z - who.pos.z;
      const d = Math.hypot(dx, dz);
      const min = rig.clear ?? 0.9;
      if (d < min && camera.position.y < who.pos.y + 2.75) {
        const k = d > 0.01 ? min / d : 1;
        camera.position.x = who.pos.x + (d > 0.01 ? dx * k : min);
        camera.position.z = who.pos.z + dz * k;
      }
    }
    const fov = rig.fov ?? 58;
    s.fov += (fov - s.fov) * Math.min(1, dt * 3);
    if (c.camStart && c.camStart.t < 1) {
      c.camStart.t = Math.min(1, c.camStart.t + dt / 0.7);
      const k = smooth(c.camStart.t);
      camera.position.lerpVectors(c.camStart.pos, camera.position, k);
      camera.quaternion.slerpQuaternions(c.camStart.quat, camera.quaternion.clone(), k);
      camera.fov = c.camStart.fov + (s.fov - c.camStart.fov) * k;
    } else camera.fov = s.fov;
    camera.updateProjectionMatrix();
  }

  return {
    register(mode) { modes.set(mode.kind, mode); },
    kinds: () => [...modes.keys()],
    mode: (kind) => modes.get(kind),
    start,
    rigOf,
    pickLine,
    get active() { return h ? { kind: h.kind, id: h.id, no: !!h.no, seized: h.seized, limp: h.alive ? h.limp : null, hands: [h.id, ...h.others.map((o) => o.id)], struggle: h.struggle.level } : null; },
    /** Seconds of game time since the last hold ended. */
    get quiet() { return h ? 0 : clock - ended; },
    get lastKind() { return lastKind; },
    abort() {
      if (!h) return;
      h.alive = false; // anything it is waiting on outside its own clock (an answer) ends it too
      for (const w of h._waits) w.reject(new Cancelled());
      gestures.cancel();
    },
    /** Called first thing in the mascots' update, so her rig and the guest are in place before she is posed. */
    update(dt) {
      clock += dt;
      if (handback) {
        // the guest's own camera has been placed this frame already: ease from where the hold left it
        handback.t += dt / 0.6;
        if (handback.t >= 1 || player.isLocked()) handback = null;
        else {
          const k = smooth(handback.t);
          camera.position.lerpVectors(handback.pos, camera.position, k);
          camera.quaternion.slerpQuaternions(handback.quat, camera.quaternion.clone(), k);
          camera.fov = handback.fov + (BASE_FOV - handback.fov) * k;
          camera.updateProjectionMatrix();
        }
      }
      const c = h;
      if (!c || dt <= 0) return;
      c.dt = dt;
      c.t += dt;
      c.struggle.level = Math.max(0, c.struggle.level - dt * 0.7);
      for (const who of [c.m, ...c.others]) who.moving = 0;
      if (c.no && !c.mode.lets && !c.refused && c._waits.size) {
        c.refused = true;
        const waits = [...c._waits];
        c._waits.clear();
        for (const w of waits) w.reject(new Refused());
        return; // letGo() has the next frame
      }
      for (const w of [...c._waits]) {
        w.left -= dt;
        let hit = false;
        try { hit = w.test ? !!w.test() : false; } catch (e) { c._waits.delete(w); w.reject(e); continue; }
        if (hit || w.left <= 0) { c._waits.delete(w); w.resolve(w.test ? hit : undefined); }
      }
      if (!c.alive || h !== c) return;
      try { c.tick?.(dt); } catch (e) { console.error('[holds] tick', e); c.tick = null; }
      // (what the others of a crew do meanwhile: holds/modes/crew.js)
      try { c.crowd?.(dt); } catch (e) { console.error('[holds] crowd', e); c.crowd = null; }
      placeGuest(c, dt);
      for (const who of [c.m, ...c.others]) who.holdLook = c.seized ? c.guest.point('head', who.holdLook || new THREE.Vector3()) : null;
      placeCamera(c, dt);
      c.vignetteNow += (c._vignette - c.vignetteNow) * Math.min(1, dt * 3);
      close.style.opacity = c.vignetteNow.toFixed(3);
    },
  };
}
