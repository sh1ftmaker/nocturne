// Touch screens (phones, tablets). Everything a mouse and keyboard do, by thumb:
//
//   left half      a stick that appears where the thumb lands; pushed past 85 % of its ring the guest runs
//   right half     drag to look (the same look path as the mouse, so gestures.js reads nods and shakes from a
//                  quick flick up-down or left-right-left); a tap is a left click: reach out, click the world
//   action button  the "E" prompt (core/interact.js), restyled by touch.css into a button by the right thumb
//   ✋              fans out Wave, Offer, Bow
//   Yes / No       only while one of her lines waits for an answer
//   ☰              the pause sheet, which on touch also opens the map, the journal and photo mode
//
// While somebody else has the guest (a hold, a ride, photo mode) the stick presses W A S D instead, as
// synthetic key events, so a hold reads wiggling as struggling and photo mode moves its camera.
//
// Touch mode is on for a coarse pointer, or from the first touchstart; ?touch=1 forces it on, ?touch=0 off.
// It marks <html class="nk-touch">, which touch.css keys everything on. Desktop is untouched without it.
const params = new URLSearchParams(location.search);
const forced = params.get('touch');
const coarse = () => typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;
let on = forced === '1' || (forced !== '0' && coarse());

/** True on a touch screen. */
export const isTouch = () => on;

/** The control list on a touch screen (core/ui.js shows it as the hint, core/pause.js on the sheet). */
export const TOUCH_KEYS = [
  ['Left thumb', 'walk (push far to run)'], ['Right thumb', 'look'], ['Tap', 'touch her'], ['Button', 'shops, rides, games'],
  ['Flick up-down', 'yes'], ['Flick left-right', 'no'], ['Yes / No', 'answer her'], ['✋', 'wave, offer, bow'],
  ['Wiggle the stick', 'struggle'], ['☰', 'map, journal, photo, settings'],
];

const IOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};

function mark() {
  document.documentElement.classList.add('nk-touch');
  // the title screen's list of keys becomes the list of thumbs
  const list = document.querySelector('#title .controls');
  if (list) {
    list.textContent = '';
    for (const [k, what] of [['Left thumb', 'walk'], ['Push far', 'run'], ['Right thumb', 'look'], ['Tap', 'touch, use'],
      ['Flick up-down', 'yes'], ['Flick left-right', 'no'], ['Step closer / back', 'accept / decline'], ['Walk away', 'end it'],
      ['✋', 'wave, offer, bow'], ['Wiggle the stick', 'struggle'], ['☰', 'map, journal, photo']]) {
      const d = el('div');
      d.append(el('dt', null, k), el('dd', null, what));
      list.append(d);
    }
  }
}

if (on) mark();
if (forced !== '0') {
  window.addEventListener('touchstart', () => {
    if (on) return;
    // a laptop's touch screen used for the first time: the layer comes on (quality stays as it was)
    on = true;
    mark();
  }, { capture: true, passive: true, once: true });
}

// page-level guards: no pinch zoom (iOS ignores user-scalable=no), no long-press menu on the view
document.addEventListener('gesturestart', (e) => { if (on) e.preventDefault(); });
document.addEventListener('contextmenu', (e) => { if (on && !(e.target instanceof HTMLInputElement)) e.preventDefault(); });

const STICK_R = 54;       // px, the stick's ring
const DEAD = 0.14;        // of the ring: nothing
const RUN_AT = 0.85;      // of the ring: run
const LOOK = 0.0056;      // radians per px dragged (the mouse drag is 0.0042; a thumb travels less)
const TAP_PX = 12;        // a touch that moved less than this and lifted within TAP_MS is a tap
const TAP_MS = 320;

/** Builds the touch layer; ctx is the game (ctx.player, ctx.ui, ctx.pause, ctx.together...). */
export function createTouch(ctx) {
  const { ui, player } = ctx;
  const canvas = ctx.renderer.domElement;
  const root = ui.root;

  // ------------------------------------------------------------ DOM
  const pad = el('div', 'nk-tpad');
  const menu = el('button', 'nk-t-menu', '☰');
  menu.setAttribute('aria-label', 'Menu');
  const hands = el('div', 'nk-t-hands');
  const fan = el('div', 'nk-t-fan');
  for (const [verb, label] of [['wave', 'Wave'], ['offer', 'Offer'], ['bow', 'Bow']]) {
    const b = el('button', 'nk-t-btn', label);
    b.dataset.verb = verb;
    fan.append(b);
  }
  const hand = el('button', 'nk-t-hand', '✋');
  hand.setAttribute('aria-label', 'Wave, offer a hand, bow');
  hands.append(fan, hand);
  const answer = el('div', 'nk-t-answer');
  const yes = el('button', 'nk-t-btn nk-t-yes', 'Yes');
  const no = el('button', 'nk-t-btn nk-t-no', 'No');
  answer.append(yes, no);
  pad.append(menu, hands, answer);
  // the stick is its own child of #ui, so photo mode (which hides the rest of the HUD) still shows it
  const stickEl = el('div', 'nk-stick');
  const knob = el('i');
  stickEl.append(knob);
  root.append(pad, stickEl);

  const gestures = () => ctx.together?.gestures;
  let fanOpen = false, fanTimer = 0;
  const setFan = (v) => {
    fanOpen = v;
    fanTimer = v ? 4 : 0;
    pad.classList.toggle('fan', v);
  };
  hand.addEventListener('click', () => { setFan(!fanOpen); });
  fan.addEventListener('click', (e) => {
    const verb = e.target?.dataset?.verb;
    if (!verb) return;
    gestures()?.verb(verb, 'button');
    setFan(false);
  });
  yes.addEventListener('click', () => gestures()?.verb('nod', 'button'));
  no.addEventListener('click', () => gestures()?.verb('shake', 'button'));
  menu.addEventListener('click', () => { setFan(false); ctx.pause?.open(); });

  // a thumb is less steady than a mouse and swipes further: longer strokes, a clearer turn back
  let tuned = false;

  // ------------------------------------------------------------ synthetic keys (while somebody else has the guest)
  const down = new Set();
  const key = (code, press) => {
    if (press === down.has(code)) return;
    if (press) down.add(code); else down.delete(code);
    window.dispatchEvent(new KeyboardEvent(press ? 'keydown' : 'keyup', { code, key: code.slice(3).toLowerCase(), bubbles: true }));
  };
  const releaseKeys = () => { for (const code of [...down]) key(code, false); };

  // ------------------------------------------------------------ the stick and the look
  let stick = null; // { id, cx, cy, x, y }
  let look = null;  // { id, x, y, x0, y0, t0, moved }
  let wasLocked = false;

  function paintStick() {
    if (!stick) { stickEl.classList.remove('on', 'run'); return; }
    stickEl.style.transform = `translate(${stick.cx - STICK_R}px, ${stick.cy - STICK_R}px)`;
    const dx = stick.x - stick.cx, dy = stick.y - stick.cy;
    const len = Math.hypot(dx, dy) || 1;
    const k = Math.min(1, STICK_R / len);
    knob.style.transform = `translate(${dx * k}px, ${dy * k}px)`;
    stickEl.classList.add('on');
    stickEl.classList.toggle('run', player.stick.run);
  }

  function feedStick() {
    const s = player.stick;
    if (!stick) { s.on = false; s.x = s.z = 0; s.run = false; releaseKeys(); paintStick(); return; }
    let dx = stick.x - stick.cx, dy = stick.y - stick.cy;
    let len = Math.hypot(dx, dy);
    // the ring follows a thumb that slides past it, so turning back never needs a long trip
    if (len > STICK_R) {
      const over = (len - STICK_R) / len;
      stick.cx += dx * over;
      stick.cy += dy * over;
      dx = stick.x - stick.cx; dy = stick.y - stick.cy;
      len = STICK_R;
    }
    const raw = len / STICK_R;
    const walk = raw <= DEAD ? 0 : Math.min(1, (raw - DEAD) / (RUN_AT - DEAD));
    const nx = len ? dx / len : 0, nz = len ? -dy / len : 0;
    s.on = true;
    s.x = nx * walk;
    s.z = nz * walk;
    s.run = raw >= RUN_AT;
    // as keys, for whoever holds the guest: each new direction is one more wriggle
    if (player.isLocked()) {
      const ax = nx * raw, az = nz * raw;
      key('KeyW', az > (down.has('KeyW') ? 0.3 : 0.45));
      key('KeyS', az < -(down.has('KeyS') ? 0.3 : 0.45));
      key('KeyD', ax > (down.has('KeyD') ? 0.3 : 0.45));
      key('KeyA', ax < -(down.has('KeyA') ? 0.3 : 0.45));
    } else releaseKeys();
    paintStick();
  }

  const leftSide = (x) => x < window.innerWidth * (window.innerWidth < window.innerHeight ? 0.5 : 0.45);
  const live = () => ctx.started && !ui.isModalOpen();

  function startStick(t) {
    // keep the whole ring on screen, clear of a notch
    const m = STICK_R + 10;
    const cx = Math.max(m, Math.min(window.innerWidth - m, t.clientX));
    const cy = Math.max(m, Math.min(window.innerHeight - m, t.clientY));
    stick = { id: t.identifier, cx, cy, x: t.clientX, y: t.clientY };
    feedStick();
  }

  function onStart(e) {
    if (e.cancelable) e.preventDefault();
    if (!live()) return;
    setFan(false);
    for (const t of e.changedTouches) {
      if (!stick && (leftSide(t.clientX) || look || ctx.photo?.active)) startStick(t);
      else if (!look && !ctx.photo?.active) look = { id: t.identifier, x: t.clientX, y: t.clientY, x0: t.clientX, y0: t.clientY, t0: performance.now(), moved: 0 };
    }
  }

  function onMove(e) {
    if (e.cancelable) e.preventDefault();
    for (const t of e.changedTouches) {
      if (stick && t.identifier === stick.id) {
        stick.x = t.clientX;
        stick.y = t.clientY;
        feedStick();
      } else if (look && t.identifier === look.id) {
        const dx = t.clientX - look.x, dy = t.clientY - look.y;
        look.x = t.clientX;
        look.y = t.clientY;
        look.moved = Math.max(look.moved, Math.hypot(t.clientX - look.x0, t.clientY - look.y0));
        if (live() && (dx || dy)) player.look(dx, dy, LOOK);
      }
    }
  }

  function onEnd(e) {
    if (e.cancelable) e.preventDefault();
    for (const t of e.changedTouches) {
      if (stick && t.identifier === stick.id) {
        stick = null;
        feedStick();
      } else if (look && t.identifier === look.id) {
        const tap = look.moved < TAP_PX && performance.now() - look.t0 < TAP_MS && e.type === 'touchend';
        look = null;
        if (tap && live()) tapAt(t.clientX, t.clientY);
      }
    }
  }

  /** What a left click on the view does: reach out to her, and click whatever is there (the manor's doors). */
  function tapAt(x, y) {
    gestures()?.verb('touch', 'tap');
    canvas.dispatchEvent(new MouseEvent('click', { clientX: x, clientY: y, bubbles: true, cancelable: true, button: 0 }));
  }

  canvas.addEventListener('touchstart', onStart, { passive: false });
  canvas.addEventListener('touchmove', onMove, { passive: false });
  canvas.addEventListener('touchend', onEnd, { passive: false });
  canvas.addEventListener('touchcancel', onEnd, { passive: false });

  function drop() {
    stick = null;
    look = null;
    feedStick();
    setFan(false);
  }
  ui.onModalChange((open) => { if (open) drop(); });
  window.addEventListener('blur', drop);
  document.addEventListener('visibilitychange', () => { if (document.hidden) drop(); });

  // ------------------------------------------------------------ the screen turning
  let settle = 0;
  const refit = () => {
    clearTimeout(settle);
    drop();
    // iOS reports the old size for a moment after it turns
    ctx.engine.resize();
    settle = setTimeout(() => ctx.engine.resize(), 350);
  };
  window.addEventListener('orientationchange', refit);
  window.visualViewport?.addEventListener('resize', () => {
    if (Math.abs(window.visualViewport.width - canvas.clientWidth) > 2 || Math.abs(window.visualViewport.height - canvas.clientHeight) > 2) refit();
  });

  // full screen on the first tap in the park, where the browser allows it (not iOS; ?fs=0 to keep the bars)
  let askedFull = false;
  canvas.addEventListener('touchend', () => {
    if (askedFull || !ctx.started || IOS || params.get('fs') === '0') return;
    askedFull = true;
    const d = document.documentElement;
    if (!document.fullscreenElement && document.fullscreenEnabled && d.requestFullscreen) {
      d.requestFullscreen({ navigationUI: 'hide' }).catch(() => {});
    }
  });

  // ------------------------------------------------------------ what shows when
  const shown = { pad: null, menu: null, hands: null, answer: null };
  const flip = (name, node, v) => {
    if (shown[name] === v) return;
    shown[name] = v;
    node.classList.toggle('on', v);
  };

  return {
    get stick() { return stick; },
    get look() { return look; },
    update(dt) {
      if (!on) return;
      if (!tuned && gestures()) { tuned = true; gestures().tune({ strokeMin: 0.07, reverse: 0.02 }); }
      const locked = player.isLocked();
      if (locked !== wasLocked) {
        // the core clears its keys when it locks; send them again for the new owner
        wasLocked = locked;
        if (locked) { down.clear(); if (stick) feedStick(); } else releaseKeys();
      }
      if (fanOpen && (fanTimer -= dt) <= 0) setFan(false);
      const modal = ui.isModalOpen();
      const photo = !!ctx.photo?.active;
      const ride = !!ctx.rides?.active;
      const hold = !!ctx.holds?.active;
      flip('pad', pad, ctx.started && !modal && !photo);
      // the sheet does not open on a ride (its own Step off) or while led by the hand, but it does in a hold
      flip('menu', menu, !ride && (hold || !(locked || player.autopilot)));
      flip('hands', hands, !ride && !ctx.games?.active);
      flip('answer', answer, !!gestures()?.waiting && !ride);
      if (!ctx.started || modal) { if (stick || look) drop(); }
    },
  };
}
