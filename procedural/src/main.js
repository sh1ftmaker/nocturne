// Boot order and frame loop.
import * as THREE from 'three';
import { createEngine } from './core/engine.js';
import { createLighting } from './core/lighting.js';
import { createBus } from './core/bus.js';
import { createState, createWallet, createInventory, createPassport } from './core/state.js';
import { createClock, timeOf } from './core/clock.js';
import { createWorld } from './core/world.js';
import { createUI } from './core/ui.js';
import { createPlayer } from './core/player.js';
import { createInteract } from './core/interact.js';
import { loadAudio, wrapAudio } from './core/audiostub.js';
import { createTitle } from './core/title.js';
import { createPause } from './core/pause.js';
import { createTouch } from './core/touch.js';
import { createLife } from './core/life.js';
import { createMotion } from './core/motion.js';
import { createNav } from './core/nav.js';
import { createKit } from './core/kit.js';
import { loadPark } from './play/common.js';
import { keepInMemory } from './core/phone.js';
import { createLightModes } from './light/modes.js';

const MODULES = [
  'sky', '../materials/index', 'surfaces', 'water', 'props', 'buildings', 'lights', 'signs', 'particles', '../physics/bodies', 'mascots', 'together', 'guests', 'rides', 'shows',
  'games', 'shops', 'journal', 'photo', '../light/index', 'halos', 'post',
];
const params = new URLSearchParams(location.search);
const canvas = document.getElementById('gl');
const title = createTitle(document.getElementById('title'));

async function boot() {
  const engine = createEngine(canvas);
  const { renderer, scene, camera } = engine;
  const bus = createBus();
  const state = createState();
  const clock = createClock();
  let started = false;

  const ctx = {
    THREE, scene, camera, renderer, bus, state, clock, engine,
    lights: createLighting(engine),
    wallet: createWallet(state, bus),
    inventory: createInventory(state, bus),
    passport: createPassport(state, bus),
    manifest: [],
    get started() { return started; },
  };
  window.__nk = ctx; // console debugging
  keepInMemory(ctx);
  ctx.audio = wrapAudio(null);
  ctx.audio = await loadAudio(ctx);
  ctx.ui = createUI({ root: document.getElementById('ui'), canvas, bus, audio: ctx.audio });
  ctx.ui.setBalance(ctx.wallet.balance);

  title.progress(0.03, 'Lighting the lanterns');
  ctx.world = await createWorld({ scene, onProgress: (f, label) => title.progress(0.03 + f * 0.55, label) });
  ctx.manifest = ctx.world.manifest;
  ctx.nav = await createNav(ctx, ["arrival", "market", "foundry", "cyber", "garden"]);

  ctx.player = createPlayer({
    camera, canvas, scene, world: ctx.world, ui: ctx.ui, audio: ctx.audio, state, isActive: () => started,
  });
  const spawn = ctx.world.mark('SPAWN', 'player');
  ctx.player.teleport(spawn ? spawn.pos : new THREE.Vector3(0, 0, 140), spawn ? spawn.yaw : Math.PI);
  ctx.interact = createInteract({ ui: ctx.ui, player: ctx.player, audio: ctx.audio, isActive: () => started, game: ctx, canvas });
  ctx.pause = createPause(ctx);

  // park.json laid over the built-in fallback (play/data.js), loaded once here for the modules that share it
  await loadPark();

  const running = [];
  for (let i = 0; i < MODULES.length; i++) {
    const name = MODULES[i];
    title.progress(0.6 + (i / MODULES.length) * 0.38, 'Waking the company');
    try {
      const mod = (await import(`./modules/${name}.js`)).default;
      if (!mod) throw new Error('no default export');
      if (mod.init) {
        const init = Promise.resolve(mod.init(ctx));
        // A slow module must not hold the gate shut.
        let late = 0;
        await Promise.race([init, new Promise((res) => { late = setTimeout(res, 20000, 'late'); })])
          .then((r) => { if (r === 'late') console.warn(`[main] module "${name}" init still running`); });
        clearTimeout(late);
        init.catch((e) => console.error(`[main] module "${name}" init failed`, e));
      }
      running.push({ name, mod, errors: 0 });
    } catch (e) {
      console.error(`[main] module "${name}" failed to load`, e);
    }
  }
  if (ctx.nav) running.push({ name: 'nav', mod: ctx.nav, errors: 0 });
  ctx.modules = Object.fromEntries(running.map((r) => [r.name, r.mod]));
  ctx.lightModes = createLightModes(ctx);
  const syncLightBadge = (mode) => {
    if (mode) ctx.ui.setLightMode(mode.label || mode.short || mode.id);
  };
  ctx.lightModes.onChange(syncLightBadge);
  syncLightBadge(ctx.lightModes.current());
  ctx.ui.onLightModeClick(() => {
    const mode = ctx.lightModes.next();
    if (mode) ctx.ui?.toast?.(`Lighting: ${mode.label || mode.short || mode.id}`);
  });
  // thumbs on a touch screen (hidden, and idle, everywhere else)
  ctx.touch = createTouch(ctx);
  running.push({ name: 'touch', mod: ctx.touch, errors: 0 });
  ctx.motion = await createMotion(ctx);
  if (ctx.motion) running.push({ name: 'motion', mod: ctx.motion, errors: 0 });
  ctx.life = createLife(ctx);
  running.push({ name: 'life', mod: ctx.life, errors: 0 });
  ctx.kit = await createKit(ctx, [["arrival", "", [-32, 32, 0, 100]], ["market", "", [-100, -32, 0, 100]], ["foundry", "", [32, 100, 0, 100]], ["cyber", "", [-100, 38, -104, 0]], ["garden", "", [38, 100, -104, 0]]]);
  running.push({ name: 'kit', mod: ctx.kit, errors: 0 });

  // ---------------------------------------------------------- zones
  let zone = null;
  function checkZone() {
    const z = ctx.world.zoneAt(ctx.player.position);
    if (z === zone) return;
    zone = z;
    ctx.audio.setZone(z);
    bus.emit('zone:enter', { zone: z });
  }

  function enter() {
    if (started) return;
    started = true;
    ctx.audio.unlock();
    title.hide();
    document.body.classList.add('in-park');
    ctx.player.teleport(ctx.player.position, ctx.player.yaw);
    checkZone();
    bus.emit('park:ready', {});
    ctx.ui.captureMouse();
    ctx.ui.showHint();
    // what does this device wait for? Only where the answer can go (tools/phone/serve.mjs)
    if (params.has('bench') && window.__probe) import('./core/bench.js').then((m) => m.bench(ctx));
  }

  // ---------------------------------------------------------- loop
  let last = performance.now();
  let elapsed = 0;
  let zoneTimer = 0;
  const fpsBox = params.has('fps') ? ctx.ui.panel('fps', 'nk-fps') : null;
  let clockShown = -1;
  let frames = 0, fpsTime = 0;
  renderer.info.autoReset = false;

  function frame(now) {
    requestAnimationFrame(frame);
    tick(now);
  }
  const probe = window.__probe; // frame times by part, only in the copy served by tools/phone/serve.mjs
  function tick(now) {
    probe?.frame();
    const real = (now - last) / 1000;
    const dt = Math.min(0.05, Math.max(0, real));
    last = now;
    elapsed += dt;
    renderer.info.reset();

    if (started) {
      // the park clock follows real time, so shows stay on schedule on slow machines
      clock.tick(Math.min(1, Math.max(0, real)));
      const five = Math.floor(clock.t / 5) * 5; // in steps of five park minutes, so that it does not tick in the corner of the eye
      if (five !== clockShown) ctx.ui.setTime(timeOf(clockShown = five));
      ctx.player.update(dt);
    } else {
      // slow cinematic drift behind the title screen
      const a = Math.sin(elapsed * 0.06);
      const s0 = ctx.player.position;
      camera.position.set(s0.x + a * 4, s0.y + 4.6 + Math.sin(elapsed * 0.11) * 0.5, s0.z + 6 - Math.cos(elapsed * 0.045) * 3);
      camera.lookAt(s0.x + a * 1.5, s0.y + 12, s0.z - 90);
    }
    probe?.lap('player');
    ctx.interact.update(dt);
    ctx.lights.update(dt, camera, elapsed);
    probe?.lap('lights');
    if (started && (zoneTimer -= dt) <= 0) { zoneTimer = 0.4; checkZone(); }

    for (const r of running) {
      if (!r.mod.update || r.errors > 30) continue;
      try { r.mod.update(dt, elapsed); } catch (e) {
        if (r.errors++ === 0 || r.errors > 30) console.error(`[main] module "${r.name}" update failed`, e);
      }
      probe?.lap(r.name);
    }
    ctx.audio.update(dt, camera);
    ctx.world.vis.update(dt, camera, renderer);
    probe?.lap('audio, sight');
    engine.render(dt);
    probe?.lap('render');
    probe?.done();

    if (fpsBox) {
      frames++;
      fpsTime += real;
      if (fpsTime >= 0.5) {
        const i = renderer.info.render;
        const g = ctx.post?.gpuMs ? ` · gpu ${ctx.post.gpuMs.toFixed(1)} ms · ${ctx.post.size.join('x')}` : '';
        fpsBox.textContent = `${Math.round(frames / fpsTime)} fps · ${i.calls} calls · ${(i.triangles / 1e6).toFixed(2)} M tris${g}`;
        frames = 0;
        fpsTime = 0;
      }
    }
  }
  engine.resize();
  // Preload full baked GI + all VRM mascots upfront on desktop (zero streaming pop-in!)
  if (ctx.lights?.baked?.ready) {
    title.progress(0.95, 'Baking the night');
    await Promise.race([ctx.lights.baked.ready, new Promise((r) => setTimeout(r, 20000))]).catch(() => {});
  }
  ctx.lightModes?.set('shadows');
  if (!ctx.touch?.on && ctx.mascots?.ready) {
    title.progress(0.97, 'Waking the cast');
    await Promise.race([ctx.mascots.ready, new Promise((r) => setTimeout(r, 45000))]).catch(() => {});
  }
  // Quick in-game hotkey (G) to cycle lighting modes
  window.addEventListener('keydown', (e) => {
    if (!started || e.code !== 'KeyG' || e.repeat || e.metaKey || e.ctrlKey || e.altKey) return;
    const tag = document.activeElement?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA') return;
    if (!ctx.lightModes) return;
    const mode = ctx.lightModes.next();
    if (mode) ctx.ui?.toast?.(`Lighting: ${mode.label || mode.short || mode.id}`);
  });
  // The shaders are made while the title's bar still runs: made by the first frame they freeze the page, for seconds where
  // the browser has not kept them from the last visit (after every change to core/lighting.js, for everybody).
  if (!params.has('nowarm')) {
    title.progress(0.99, 'Painting the night');
    const t = performance.now();
    try {
      await Promise.race([(async () => { await ctx.materials?.dressed; await ctx.post?.warm(); })(), new Promise((r) => { setTimeout(r, 30000); })]);
    } catch (e) { console.warn('[main] shaders ahead of time:', e); }
    ctx.warmed = Math.round(performance.now() - t);
  }
  last = performance.now();
  requestAnimationFrame(frame);
  ctx.enter = enter;
  // debugging: advance frames by hand (the browser pauses rAF while a page is hidden)
  ctx.step = (n = 1, dt = 1 / 60) => { for (let i = 0; i < n; i++) tick(last + dt * 1000); };
  title.ready(enter, () => { state.reset(); location.reload(); });
  title.onGesture(() => { ctx.audio.unlock(); ctx.audio.music('title'); });
  // ?auto skips the title screen (and its 21+ box), so it only works on this machine
  if (params.has('auto') && ['127.0.0.1', 'localhost'].includes(location.hostname)) {
    enter();
    const at = params.get('at'); // ?auto&at=x,z,yaw (three space) for testing
    if (at) {
      const [x, z, y] = at.split(',').map(Number);
      ctx.player.teleport(new THREE.Vector3(x, 0, z), y ?? Math.PI);
    }
  }
}

boot().catch((e) => {
  console.error('[main] boot failed', e);
  title.fail('The park failed to load. Check the browser console.');
});
