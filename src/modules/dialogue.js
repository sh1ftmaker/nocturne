// Visual-novel courting: voiced branching talk, two-shot camera, affection, keepsakes,
// gifts, selfies, dances and companionship. Publishes ctx.dialogue.
import * as THREE from 'three';
import { buildUI, button } from '../people/dialogueUI.js';
import { CAST, MASCOT_IDS, loadDialogue } from '../people/data.js';
import { damp, webURL, yawTo } from '../people/util.js';

let ctx = null;
let data = null;
let ui = null;
let keyLight = null;
let foodIds = new Set();

let active = null; // mascot id
let m = null; // mascot record from ctx.mascots
let nodeId = null;
let session = 0; // bumps on every open/close, cancels stale async steps
let busy = false;
let closing = null; // { held, max, declined } while a goodbye plays out
let line = null; // { text, n, cps, voiceDone, token }
let lineToken = 0;
let pendingAnim = null;
let choiceHandlers = [];
let shot = 'talk';
let shotTime = 0;
let savedFov = 60;
let dismissPhoto = null;
let skipStage = null;
const granted = new Set();

const camPos = new THREE.Vector3();
const camLook = new THREE.Vector3();
const wantPos = new THREE.Vector3();
const wantLook = new THREE.Vector3();
const axis = new THREE.Vector3(0, 0, 1);
const _v = new THREE.Vector3();

const sfx = (name) => ctx.audio?.sfx?.(name);
const info = (id) => {
  const d = data[id];
  const c = CAST[id];
  return { name: d.name || c.name, short: c.short, title: d.title || c.title, age: d.age || c.age, color: d.color || c.color };
};
const affectionOf = (id) => ctx.affection?.get?.(id) || 0;
const levelsOf = (id) => [...(data[id].levels || [])].sort((a, b) => a.at - b.at);

function levelLabel(id) {
  let label = 'New, and already trouble';
  for (const l of levelsOf(id)) if (affectionOf(id) >= l.at) label = l.title || label;
  return label;
}

function refreshMeter(bump) {
  if (active) ui.setAffection(affectionOf(active), levelLabel(active), bump);
}

/** Awards the keepsake of every level reached and not yet given. */
function checkLevels(id) {
  if (!data[id] || !CAST[id]) return;
  const value = affectionOf(id);
  const had = ctx.state.get('keepsakes', {}) || {};
  for (const level of levelsOf(id)) {
    const key = `${id}:${level.at}`;
    if (value < level.at || had[key]) continue;
    had[key] = true;
    ctx.state.set('keepsakes', { ...had });
    if (level.keepsake) ctx.inventory?.add?.({ ...level.keepsake, kind: 'keepsake' });
    ui.levelUp(CAST[id].short, level);
    sfx('win');
    ctx.mascots?.burst(id, 20);
  }
}

// ---------------------------------------------------------------- speaking

function voiceSeconds(lineId) {
  return new Promise((resolve) => {
    const a = new Audio();
    a.preload = 'metadata';
    a.onloadedmetadata = () => resolve(Number.isFinite(a.duration) ? a.duration : 0);
    a.onerror = () => resolve(0);
    a.src = webURL(`assets/audio/voice/${lineId}.m4a`);
  });
}

function say(lineId, fallback) {
  const text = (lineId && data.lines[lineId]) || fallback || '…';
  const token = ++lineToken;
  const started = performance.now();
  line = { text, n: 0, cps: 34, voiceDone: !lineId };
  ui.setText(text, 0);
  ui.text.scrollTop = 0;
  ctx.audio?.stopVoice?.();
  if (!lineId) return;
  const voiced = ctx.audio?.voice?.(lineId, { pos: ctx.mascots.headPosition(active, new THREE.Vector3()) });
  const ended = () => {
    if (token !== lineToken || !line) return;
    line.voiceDone = true;
    // a real recording just finished: make sure the words have caught up
    if (performance.now() - started > 800) line.n = text.length;
    ui.setText(text, Math.floor(line.n));
  };
  if (voiced?.then) voiced.then(ended, ended);
  else line.voiceDone = true;
  voiceSeconds(lineId).then((s) => {
    if (token === lineToken && line && s > 0.5) line.cps = text.length / (s * 0.9);
  });
}

function finishTyping() {
  if (!line) return;
  line.n = line.text.length;
  ui.setText(line.text, line.n);
}

function act(anim) {
  if (!anim || !m) return;
  const name = anim === 'walk' ? 'beckon' : anim;
  if (m.stage) pendingAnim = name; // wait until she has stepped up to the guest
  else m.actor.play(name);
}

// ---------------------------------------------------------------- choices

function addChoice(label, fn, enabled = true) {
  const i = choiceHandlers.length;
  const b = button(label, fn, ui.choices, '', enabled && i < 9 ? String(i + 1) : '');
  b.disabled = !enabled;
  if (enabled) choiceHandlers.push(fn);
  return b;
}

/** What modules/dates.js needs to speak and offer choices inside this conversation. */
function kit() {
  return {
    id: active,
    foot: ui.foot,
    add(label, fn, hot) {
      const b = addChoice(label, fn);
      if (hot) b.classList.add('nkd-hot');
    },
    clear() { ui.clearChoices(); choiceHandlers = []; },
    hold() { closing = null; },
    say, act, back: renderChoices, close: () => close(),
  };
}

function renderChoices() {
  const node = data[active].nodes[nodeId];
  ui.clearChoices();
  choiceHandlers = [];
  const have = affectionOf(active);
  const following = ctx.mascots.follower === active;
  let locked = null;
  for (const c of node.choices || []) {
    if (c.action === 'follow' && following && !c.next) continue;
    if (c.action === 'unfollow' && !following) continue;
    if ((c.min || 0) > have) {
      if (!locked || c.min < locked.min) locked = c;
      continue;
    }
    addChoice(c.text, () => choose(c));
  }
  if (!choiceHandlers.length) addChoice('The night keeps your place.', () => close({ declined: true }));
  if (locked) addChoice(`🔒 ♥ ${locked.min} · ${locked.text}`, () => {}, false);
  ctx.dates?.talkChoice?.(kit());
  renderFoot();
}

function renderFoot() {
  ui.foot.textContent = '';
  const nodes = data[active].nodes;
  const following = ctx.mascots.follower === active;
  const has = (id) => (nodes[id] ? id : null);
  button('🎁 Offer a wicked treat', () => choose({ action: 'gift', next: has('gift_thanks') }), ui.foot);
  button('📸 Selfie', () => choose({ action: 'selfie', next: has('selfie_done') }), ui.foot);
  button('💃 Dance', () => choose({ action: 'dance', next: has('dance_done') }), ui.foot);
  if (following) button('✋ Leave on a high note', () => choose({ action: 'unfollow', next: has('follow_off') }), ui.foot);
  else button('👣 Come walk with me', () => choose({ action: 'follow', next: has('follow_on') }), ui.foot);
  button('Not tonight · Esc', decline, ui.foot, 'nd-no');
  ctx.dates?.talkFoot?.(kit());
}

function go(id, { quiet = false } = {}) {
  const node = data[active]?.nodes[id];
  if (!node) {
    close();
    return;
  }
  nodeId = id;
  closing = null;
  if (!quiet) {
    act(node.anim);
    say(node.line);
  }
  renderChoices();
}

/** The graceful exit that is always on screen. A second press leaves at once. */
function decline() {
  if (!active) return;
  if (closing) {
    close({ declined: true });
    return;
  }
  const nodes = data[active].nodes;
  if (nodes.farewell && nodeId !== 'farewell') {
    go('farewell');
  } else {
    act('bow');
    say(null, CAST[active].farewell);
  }
  closing = { declined: true, held: 0, max: 0 };
}

function grant(c) {
  const n = c.affection || 0;
  if (!n) return;
  if (n < 0) return; // a "no" never costs anything
  const key = `${nodeId}|${c.text}|${c.next}`;
  if (granted.has(key)) return;
  granted.add(key);
  ctx.affection?.add?.(active, n);
}

function advance(c) {
  if (c.next && data[active].nodes[c.next]) go(c.next);
  else go(data[active].start, { quiet: true });
}

async function choose(c) {
  if (!active || busy) return;
  const mine = session;
  sfx('click');
  if (c.action !== 'gift') grant(c);
  const { short } = CAST[active];
  switch (c.action) {
    case 'follow':
      ctx.mascots.follow(active);
      ctx.ui.toast?.(`${short} matches your stride`);
      if (c.next) advance(c);
      else close();
      break;
    case 'unfollow':
      ctx.mascots.unfollow();
      ctx.ui.toast?.(`${short} waves you off, grinning`);
      advance(c);
      break;
    case 'selfie':
      await selfie();
      if (mine === session) advance(c);
      break;
    case 'dance':
      await dance();
      if (mine === session) advance(c);
      break;
    case 'gift':
      offerGifts(c);
      break;
    case 'end':
      if (c.next && c.next !== nodeId && data[active].nodes[c.next]) {
        go(c.next);
        closing = { declined: true, held: 0, max: 0 };
      } else {
        close({ declined: true });
      }
      break;
    default:
      if (c.next) go(c.next);
      else close({ declined: !c.affection });
  }
}

// ---------------------------------------------------------------- gifts

const givenIds = () => ctx.state.get('gifted', []) || [];

function treats() {
  const all = ctx.inventory?.list?.() || [];
  return all.filter((it) => {
    if (it.kind === 'keepsake') return false;
    if ((it.qty ?? it.count ?? 1) <= 0) return false;
    // without inventory.remove, a given treat is simply not offered twice
    if (!ctx.inventory.remove && givenIds().includes(it.id)) return false;
    return foodIds.has(it.id) || /food|drink|snack|sweet|treat|stall/i.test(it.kind || '');
  });
}

function offerGifts(c) {
  const mine = session;
  closing = null;
  ui.clearChoices();
  choiceHandlers = [];
  const items = treats();
  if (!items.length) ui.note('No treats in your pockets yet. The food stalls are open, and they know your name.');
  const seen = new Set();
  for (const item of items) {
    if (seen.has(item.id)) continue;
    seen.add(item.id);
    addChoice(`${item.icon || '🍬'} ${item.name}${item.count > 1 ? ` ×${item.count}` : ''}`, () => {
      if (mine !== session) return;
      if (ctx.inventory.remove) ctx.inventory.remove(item.id);
      else ctx.state.set('gifted', [...givenIds(), item.id]);
      const fav = CAST[active].favourite.test(`${item.id} ${item.name}`);
      grant(c);
      ctx.affection?.add?.(active, fav ? 10 : 6);
      ctx.ui.toast?.(fav ? `${CAST[active].short} goes shameless for the ${item.name}!` : `You handed ${CAST[active].short} the ${item.name}. Bold.`);
      if (c.next && data[active].nodes[c.next]) go(c.next);
      else {
        act('cheer');
        say(null, CAST[active].gift);
        renderChoices();
      }
    });
  }
  addChoice('Not this moment.', () => renderChoices());
}

// ---------------------------------------------------------------- set pieces

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

function capture() {
  const r = ctx.renderer;
  const previous = r.getRenderTarget();
  r.setRenderTarget(null);
  // draw and read back within one task, through the post chain when there is one
  if (ctx.engine?.render) ctx.engine.render(0);
  else r.render(ctx.scene, ctx.camera);
  const src = r.domElement;
  const w = 1280;
  const h = Math.round((w * src.height) / src.width);
  const c = document.createElement('canvas');
  c.width = w + 56;
  c.height = h + 150;
  const g = c.getContext('2d');
  g.fillStyle = '#26093a';
  g.fillRect(0, 0, c.width, c.height);
  g.drawImage(src, 28, 28, w, h);
  r.setRenderTarget(previous);
  g.strokeStyle = '#e6b455';
  g.lineWidth = 3;
  g.strokeRect(14, 14, c.width - 28, c.height - 28);
  g.strokeRect(26, 26, w + 4, h + 4);
  g.textAlign = 'center';
  g.fillStyle = '#ffe9bd';
  g.font = '50px Didot, Georgia, serif';
  g.fillText('N O C T U R N E', c.width / 2, h + 88);
  g.fillStyle = '#ff8fc4';
  g.font = 'italic 28px Cochin, Georgia, serif';
  g.fillText(`one charged evening with ${info(active).name} ♥`, c.width / 2, h + 126);
  return c.toDataURL('image/jpeg', 0.92);
}

async function selfie() {
  const mine = session;
  busy = true;
  closing = null;
  shot = 'selfie';
  shotTime = 0;
  ui.staged(true);
  m.actor.play('pose', { seconds: 8 });
  for (const label of ['Steady as neon.', '3', '2', '1']) {
    ui.count.textContent = label;
    sfx(label === 'Steady as neon.' ? 'magic' : 'click');
    await wait(label === 'Steady as neon.' ? 900 : 700);
    if (mine !== session) return;
  }
  ui.count.textContent = '';
  let url = null;
  try {
    url = capture();
  } catch (e) {
    console.warn('[dialogue] selfie capture failed:', e);
  }
  sfx('camera');
  ui.snap();
  if (!granted.has('selfie')) {
    granted.add('selfie');
    ctx.affection?.add?.(active, 2);
  }
  ctx.bus.emit('photo:selfie', { id: active });
  await new Promise((resolve) => {
    dismissPhoto = ui.showPhoto(url, `nocturne_${active}.jpg`, resolve);
  });
  dismissPhoto = null;
  if (mine !== session) return;
  m.actor.play('giggle');
  shot = 'talk';
  ui.staged(false);
  busy = false;
}

async function dance() {
  const mine = session;
  busy = true;
  closing = null;
  shot = 'dance';
  shotTime = 0;
  ui.staged(true);
  say(null, '♪');
  m.actor.play('dance', { seconds: 9 });
  sfx('magic');
  const pulse = setInterval(() => ctx.mascots.burst(m.id, 4), 900);
  await new Promise((resolve) => {
    const timer = setTimeout(resolve, 9000);
    skipStage = () => {
      clearTimeout(timer);
      resolve();
    };
    ui.stageBtn.textContent = '';
    button('Applaud 👏', () => skipStage(), ui.stageBtn);
    ui.stageBtn.style.display = 'block';
  });
  clearInterval(pulse);
  skipStage = null;
  ui.stageBtn.style.display = 'none';
  if (mine !== session) return;
  sfx('applause');
  m.actor.play('curtsy');
  if (!granted.has('dance')) {
    granted.add('dance');
    ctx.affection?.add?.(active, 3);
  }
  shot = 'talk';
  ui.staged(false);
  busy = false;
}

// ---------------------------------------------------------------- open / close

function open(id) {
  if (active || !data?.[id] || !ctx.mascots || ctx.ui.isModalOpen?.() || ctx.player.isLocked?.() || ctx.dates?.active) return false;
  const rec = ctx.mascots.beginTalk(id);
  if (!rec) return false;
  active = id;
  m = rec;
  session++;
  busy = false;
  closing = null;
  pendingAnim = null;
  granted.clear();
  shot = 'talk';
  shotTime = 0;

  ctx.player.lock('dialogue');
  document.exitPointerLock?.();
  savedFov = ctx.camera.fov;
  camPos.copy(ctx.camera.position);
  ctx.camera.getWorldDirection(camLook).multiplyScalar(3).add(camPos);
  axis.set(ctx.player.position.x - m.pos.x, 0, ctx.player.position.z - m.pos.z);
  if (axis.lengthSq() < 0.01) axis.set(0, 0, 1);
  axis.normalize();

  ctx.ui.subtitle?.('', ''); // clear her call-out
  ui.setSpeaker(id, info(id));
  ui.show(true);
  refreshMeter(false);
  ctx.audio?.duck?.(true);
  sfx('open');
  ctx.bus.emit('dialogue:start', { id });
  if (ctx.passport?.stamp?.(id)) sfx('stamp');
  go(data[id].start);
  checkLevels(id);
  return true;
}

function close({ declined = false } = {}) {
  if (!active) return;
  const id = active;
  session++;
  lineToken++;
  active = null;
  busy = false;
  closing = null;
  line = null;
  pendingAnim = null;
  choiceHandlers = [];
  dismissPhoto?.();
  dismissPhoto = null;
  skipStage?.();
  ui.show(false);
  keyLight.intensity = 0;
  ctx.audio?.stopVoice?.();
  ctx.audio?.duck?.(false);
  ctx.camera.fov = savedFov;
  ctx.camera.updateProjectionMatrix();
  // hand the view back still facing her
  ctx.player.yaw = yawTo(ctx.player.position, m.pos);
  ctx.player.pitch = 0;
  ctx.player.release('dialogue');
  ctx.mascots.endTalk(id, { declined });
  sfx('close');
  ctx.bus.emit('dialogue:end', { id });
}

function onKey(e) {
  if (!active || ctx.ui.isModalOpen?.()) return;
  const eat = () => {
    e.preventDefault();
    e.stopImmediatePropagation();
  };
  if (e.code === 'Escape') {
    eat();
    if (dismissPhoto) dismissPhoto();
    else if (skipStage) skipStage();
    else close({ declined: true });
    return;
  }
  const digit = /^(?:Digit|Numpad)([1-9])$/.exec(e.code);
  if (digit) {
    eat();
    if (!busy && !e.repeat) choiceHandlers[Number(digit[1]) - 1]?.();
  } else if (e.code === 'Space' || e.code === 'Enter') {
    eat();
    if (dismissPhoto) dismissPhoto();
    else if (skipStage) skipStage();
    else finishTyping();
  } else if (/^(Key[WASDEVMJPQ]|Arrow\w+|Shift\w+)$/.test(e.code) && !e.metaKey && !e.ctrlKey) {
    eat();
  }
}

// ---------------------------------------------------------------- camera

function frameShot(dt) {
  const p = ctx.player.position;
  const cam = ctx.camera;
  shotTime += dt;
  _v.set(p.x - m.pos.x, 0, p.z - m.pos.z);
  if (_v.lengthSq() > 0.5) axis.lerp(_v.normalize(), 1 - Math.exp(-3 * dt)).normalize();
  const sx = axis.z;
  const sz = -axis.x;
  const wide = Math.max(1, 1.25 / Math.max(0.4, cam.aspect));
  let fov = 40;
  const M = m.pos;
  if (shot === 'selfie') {
    wantPos.set(M.x + axis.x * 2.65 * wide + sx * 0.5, M.y + 1.98, M.z + axis.z * 2.65 * wide + sz * 0.5);
    wantLook.set(M.x + sx * 0.12, M.y + 1.6, M.z + sz * 0.12);
    fov = 46;
  } else if (shot === 'dance') {
    const a = Math.atan2(axis.x, axis.z) + Math.sin(shotTime * 0.4) * 0.85;
    wantPos.set(M.x + Math.sin(a) * 4.9 * wide, M.y + 2.15 + Math.sin(shotTime * 0.7) * 0.25, M.z + Math.cos(a) * 4.9 * wide);
    wantLook.set(M.x, M.y + 1.36, M.z);
    fov = 44;
  } else {
    const breathe = Math.sin(shotTime * 0.35) * 0.08;
    const back = 4.1 * wide;
    wantPos.set(M.x + axis.x * back + sx * (0.95 + breathe), M.y + 2.0, M.z + axis.z * back + sz * (0.95 + breathe));
    // aimed low so she stands clear above the text box
    wantLook.set(M.x + sx * 0.12, M.y + 1.22, M.z + sz * 0.12);
  }
  ctx.world.collide?.(wantPos, 0.25);
  const k = 1 - Math.exp(-4.5 * dt);
  camPos.lerp(wantPos, k);
  camLook.lerp(wantLook, k);
  cam.position.copy(camPos);
  cam.lookAt(camLook);
  cam.fov = damp(cam.fov, fov, 5, dt);
  cam.updateProjectionMatrix();

  keyLight.position.set(M.x + axis.x * 1.7 - sx * 0.9, M.y + 2.85, M.z + axis.z * 1.7 - sz * 0.9);
  keyLight.intensity = damp(keyLight.intensity, 7, 4, dt);
}

// ---------------------------------------------------------------- module

export default {
  id: 'dialogue',

  async init(c) {
    ctx = c;
    data = await loadDialogue();
    ui = buildUI(ctx);
    // present from the start so that opening a conversation never recompiles shaders
    keyLight = new THREE.PointLight('#ffd6c4', 0, 7, 2);
    ctx.scene.add(keyLight);

    fetch(webURL('data/park.json'))
      .then((r) => (r.ok ? r.json() : null))
      .then((park) => {
        const ids = Object.values(park?.stalls || {}).flatMap((s) => (s.items || []).map((i) => i.id));
        foodIds = new Set(ids);
      })
      .catch(() => {});

    ui.text.addEventListener('click', finishTyping);
    window.addEventListener('keydown', onKey, true);
    // clicks on the park must not grab the mouse or turn the player mid-conversation
    window.addEventListener('mousedown', (e) => {
      if (active && e.target === ctx.renderer.domElement) e.stopPropagation();
    }, true);
    document.addEventListener('pointerlockchange', () => {
      if (active && document.pointerLockElement) document.exitPointerLock();
    });
    ctx.bus.on('affection:change', (e) => {
      if (!e || !MASCOT_IDS.includes(e.id)) return;
      if (e.id === active) refreshMeter(e.delta > 0);
      checkLevels(e.id);
    });
    ctx.bus.on('ride:start', () => close());

    ctx.dialogue = {
      get active() { return active; },
      open,
      close,
    };
  },

  update(dt) {
    if (!active) return;
    dt = Math.min(dt, 0.1);
    // someone else moved the player away (map jump etc.)
    if (Math.hypot(ctx.player.position.x - m.pos.x, ctx.player.position.z - m.pos.z) > 14) {
      close();
      return;
    }
    if (pendingAnim && !m.stage) {
      m.actor.play(pendingAnim);
      pendingAnim = null;
    }
    if (line && line.n < line.text.length) {
      line.n = Math.min(line.text.length, line.n + line.cps * dt);
      ui.setText(line.text, Math.floor(line.n));
    }
    frameShot(dt);
    if (closing && line && line.n >= line.text.length) {
      closing.held += dt;
      closing.max += dt;
      if ((closing.held > 2.2 && line.voiceDone) || closing.max > 12) close({ declined: closing.declined });
    }
  },
};
