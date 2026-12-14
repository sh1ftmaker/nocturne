// What the guest can tell a mascot. Three things, whoever she is, wherever she stands, whatever is going on:
//
// tap    a click, a tap or E (core/interact.js): yes, hello, I like you
// nod    the same with enthusiasm: yes please, hold me
// shake  no, not now, let go
//
// bus 'guest:verb' { verb, how, id }: id is whom it was for (target()), or null.
//
// nod    quick mouse down-up (or up-down): two vertical strokes that come back to where they began
// shake  quick left-right-left: three horizontal strokes that come back to where they began
// Both are read from the same look deltas that turn the view (pointer-locked or dragged), and both need
// short, fast strokes that cancel out, which ordinary looking around does not produce. Y and N do the same
// (not listed anywhere; a fallback for anyone who cannot make the mouse gesture).
// On a touch screen the same strokes come from the right thumb (core/touch.js).
// Walking off, and simply standing there looking, are read by answer() while a line waits.
import * as THREE from 'three';

// Mouse values; a touch screen tunes them (tune(), from core/touch.js): a thumb jitters more than a mouse
// and swipes further, so its strokes must be longer and only a clearer reversal ends one.
let STROKE_MIN = 0.045;     // radians a stroke must travel (about 20 px locked)
const STROKE_MAX_TIME = 0.34; // seconds a stroke may take
let REVERSE = 0.012;        // travel the other way that ends a stroke
const NOTICE = 9;           // m: a mascot further away than this is not who it is for
const EARLY = 5;            // seconds: an answer given while she was still speaking is kept this long
const ANSWERS = { tap: 'yes', nod: 'love', shake: 'no' };
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();

/** One axis of the mouse, cut into strokes: runs in one direction. */
function strokeReader() {
  let dir = 0, amp = 0, back = 0, start = 0, cross = 0, last = 0;
  const done = []; // { dir, amp, time, end, cross }
  return {
    done,
    feed(d, other, t) {
      if (t - last > 0.14 && dir) this.close(last);
      if (!d) { cross += Math.abs(other); return; }
      last = t;
      const s = Math.sign(d);
      if (!dir) { dir = s; amp = 0; back = 0; start = t; cross = 0; }
      if (s === dir) { amp += Math.abs(d) + back * 0; back = 0; cross += Math.abs(other); } else {
        back += Math.abs(d);
        if (back > REVERSE) {
          this.close(t);
          dir = s; amp = back; back = 0; start = t; cross = Math.abs(other);
        }
      }
    },
    close(t) {
      if (dir && amp > 0.008) done.push({ dir, amp, time: t - start, end: t, cross });
      while (done.length > 4) done.shift();
      dir = 0;
    },
    reset() { dir = 0; done.length = 0; },
  };
}

export function createGestures(ctx) {
  const { player, bus, camera } = ctx;
  const vertical = strokeReader();
  const sideways = strokeReader();
  let clock = 0;
  let lastVerb = -9;
  let waiting = null; // an answer() in progress
  let gaze = { id: null, seconds: 0 };
  let early = null; // { id, value, at }: the guest answered before she had finished asking
  let seen = { id: null, at: -9 }; // whom they were looking at last: a nod or a shake takes the view off her

  function emit(verb, how) {
    if (clock - lastVerb < 0.45 && (verb === 'nod' || verb === 'shake')) return;
    lastVerb = clock;
    vertical.reset();
    sideways.reset();
    const her = target();
    const id = her?.m.id || null;
    // (a tap looks like what it is: reaching out to her, or a wave from further off)
    if (player.body) player.body.emote(verb !== 'tap' ? verb : her && her.d > 2 ? 'wave' : 'reach');
    const asked = waiting, speaking = her && !asked && (her.m.state === 'talk' || ctx.talk?.active === id);
    early = speaking ? { id, value: ANSWERS[verb], at: clock } : null;
    bus.emit('guest:verb', { verb, how, id });
    if (asked && waiting === asked) resolve(ANSWERS[verb]);
  }

  /**
   * The mascot all of this is meant for, if any: { m, d, looked }. Whoever has hold of the guest or waits for an
   * answer, then the one looked at, the one talking, the nearest within 3 m or in front.
   */
  function target() {
    const mascots = ctx.mascots;
    if (!mascots) return null;
    const p = player.position;
    const at = (id, looked) => {
      const m = id && mascots.get(id);
      if (!m || !m.root?.visible) return null;
      const d = Math.hypot(m.pos.x - p.x, m.pos.z - p.z);
      return d < NOTICE ? { m, d, looked } : null;
    };
    const held = ctx.holds?.active;
    if (held) return at(held.id, true);
    const looking = gaze.seconds > 0.15 ? gaze.id : clock - seen.at < 0.8 ? seen.id : null;
    if (waiting) { const w = at(waiting.m.id, looking === waiting.m.id); if (w) return w; }
    const her = at(looking, true) || at(ctx.talk?.active, false);
    if (her) return her;
    let best = null;
    const f = player.forward();
    for (const m of mascots.list?.() || []) {
      if (!m.root?.visible || Math.abs(m.pos.y - p.y) > 3) continue;
      const d = Math.hypot(m.pos.x - p.x, m.pos.z - p.z);
      const facing = d > 0.1 ? ((m.pos.x - p.x) * f.x + (m.pos.z - p.z) * f.z) / d : 1;
      if ((d < 3 || (d < NOTICE && facing > 0.9)) && (!best || d < best.d)) best = { m, d, looked: d >= 3 };
    }
    return best;
  }

  function check(t) {
    // nod: the last two vertical strokes, opposite, quick, about equal, and little sideways travel
    const v = vertical.done;
    if (v.length >= 2) {
      const [a, b] = v.slice(-2);
      const fresh = t - b.end < 0.3 && b.end - a.end < 0.5;
      const even = Math.min(a.amp, b.amp) / Math.max(a.amp, b.amp) > 0.4;
      if (fresh && a.dir !== b.dir && a.amp > STROKE_MIN && b.amp > STROKE_MIN && a.time < STROKE_MAX_TIME && b.time < STROKE_MAX_TIME
        && even && a.cross + b.cross < (a.amp + b.amp) * 0.45) { emit('nod', 'mouse'); return; }
    }
    // shake: the last three sideways strokes, alternating, quick, little vertical travel. In a hold it is the way out,
    // and there is nothing to aim at, so a slower or sloppier one will do
    const held = !!ctx.holds?.active;
    const s = sideways.done;
    if (s.length >= 3) {
      const [a, b, c] = s.slice(-3);
      const fresh = t - c.end < 0.3 && c.end - a.end < (held ? 1.3 : 0.85);
      const big = Math.min(a.amp, b.amp, c.amp) > STROKE_MIN * 1.2;
      const quick = Math.max(a.time, b.time, c.time) < (held ? 0.5 : STROKE_MAX_TIME);
      // b undoes a, c undoes b: the view ends up near where it started or one stroke off, never far
      const net = Math.abs(a.dir * a.amp + b.dir * b.amp + c.dir * c.amp);
      if (fresh && big && quick && a.dir !== b.dir && b.dir !== c.dir && (held || net < b.amp * 1.1)
        && a.cross + b.cross + c.cross < (a.amp + b.amp + c.amp) * (held ? 0.7 : 0.4)) emit('shake', 'mouse');
    }
  }

  player.onLook((dYaw, dPitch) => {
    const t = performance.now() / 1000;
    vertical.feed(dPitch, dYaw, t);
    sideways.feed(dYaw, dPitch, t);
  });

  const KEYS = { KeyY: 'nod', KeyN: 'shake' };
  const quiet = () => !ctx.started || ctx.ui.isModalOpen() || ctx.rides?.active || ctx.photo?.active || ctx.games?.active;
  window.addEventListener('keydown', (e) => {
    const verb = KEYS[e.code];
    if (!verb || e.repeat || e.metaKey || e.ctrlKey || quiet()) return;
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
    emit(verb, 'key');
  });
  /** A verb from the action (E, a click, a tap); same rules as a key. */
  function verb(name, how = 'button') {
    if (quiet()) return false;
    emit(name, how);
    return true;
  }

  // ------------------------------------------------------------ gaze
  /** Angle (radians) between the middle of the view and a world point. */
  function angleTo(point) {
    camera.getWorldDirection(_a);
    _b.copy(point).sub(camera.position);
    const d = _b.length();
    return d < 0.01 ? 0 : Math.acos(Math.min(1, Math.max(-1, _a.dot(_b) / d)));
  }

  // ------------------------------------------------------------ answers
  function resolve(value) {
    const w = waiting;
    waiting = null;
    w?.done(value);
  }

  return {
    angleTo,
    verb,
    target,
    /** Stroke thresholds for another input: { strokeMin, reverse } in radians of view turn. */
    tune({ strokeMin, reverse } = {}) {
      if (strokeMin) STROKE_MIN = strokeMin;
      if (reverse) REVERSE = reverse;
    },
    /** Which mascot the guest has been looking at, and for how long: { id, seconds }. */
    get gaze() { return gaze; },
    /**
     * Wait for the guest to answer `m` (a mascot record). Resolves with one of:
     * yes (a tap), love (a nod), no (a shake), leave (walked off), goon (stood and kept looking), ignored (looked
     * away until time ran out).
     */
    answer(m, { timeout = 7 } = {}) {
      if (waiting) resolve('ignored');
      const said = early;
      early = null;
      if (said && said.id === m.id && clock - said.at < EARLY) return Promise.resolve(said.value);
      const p = player.position;
      const d0 = Math.hypot(p.x - m.pos.x, p.z - m.pos.z);
      return new Promise((done) => { waiting = { m, d0, left: timeout, looked: 0, total: 0, done }; });
    },
    cancel() { early = null; if (waiting) resolve('cancel'); },
    get waiting() { return !!waiting; },
    update(dt) {
      clock += dt;
      const t = performance.now() / 1000;
      vertical.feed(0, 0, t);
      sideways.feed(0, 0, t);
      check(t);

      // steady looking: the nearest mascot within ten degrees of the middle of the view
      let best = null, bestAngle = 0.19;
      for (const m of ctx.mascots?.list() || []) {
        if (!m.root.visible) continue;
        const d = Math.hypot(m.pos.x - player.position.x, m.pos.z - player.position.z);
        if (d > 18) continue;
        _b.set(m.pos.x, m.pos.y + 1.7, m.pos.z);
        const a = angleTo(_b);
        if (a < Math.max(bestAngle, d < 4 ? 0.34 : 0)) { best = m; bestAngle = a; }
      }
      if (best && best.id === gaze.id) gaze.seconds += dt;
      else gaze = { id: best?.id || null, seconds: 0 };

      if (gaze.seconds > 0.15) seen = { id: gaze.id, at: clock };

      if (!waiting) return;
      const w = waiting;
      const p = player.position;
      const dx = w.m.pos.x - p.x, dz = w.m.pos.z - p.z;
      const d = Math.hypot(dx, dz);
      const f = player.forward();
      const facing = (dx * f.x + dz * f.z) / (d || 1);
      w.left -= dt;
      w.total += dt;
      if (gaze.id === w.m.id || facing > 0.9) w.looked += dt;
      if (d > 6.5 || (d - w.d0 > 2 && facing < 0.2)) resolve('leave');
      else if (w.left <= 0) resolve(w.looked > w.total * 0.5 ? 'goon' : 'ignored');
    },
  };
}
