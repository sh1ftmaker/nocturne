// Boot order and frame loop.
import * as THREE from 'three';
import { createEngine } from './core/engine.js';
import { createLighting } from './core/lighting.js';
import { createBus } from './core/bus.js';
import { createState, createWallet, createInventory, createPassport, createAffection } from './core/state.js';
import { createClock } from './core/clock.js';
import { createWorld } from './core/world.js';
import { createUI } from './core/ui.js';
import { createPlayer } from './core/player.js';
import { createInteract } from './core/interact.js';
import { loadAudio, wrapAudio } from './core/audiostub.js';
import { createTitle } from './core/title.js';

const MODULES = [
  'sky', 'surfaces', 'props', 'buildings', 'lights', 'signs', 'particles', 'mascots', 'dialogue', 'guests', 'rides', 'dates', 'shows',
  'games', 'shops', 'journal', 'photo', 'post',
];
const ZONE_FALLBACK = {
  hub: ['The Promise', 'Fountain. Castle. You, already mid-glance.'],
  court: ['The Gilded Court', 'Gold on marble, chivalry in the grin.'],
  hexwood: ['Hexwood Carnival', 'The hexes sweeten. The dark does not.'],
  circuit: ['Velvet Circuit', 'Neon hearts synced to a guilty downbeat.'],
  lagoon: ["Siren's Lagoon", 'Tales taller than the water is deep.'],
  revue: ['The Velvet Revue', 'House lights dressed for you tonight.'],
};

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
    affection: createAffection(state, bus),
    manifest: [],
    get started() { return started; },
  };
  window.__nk = ctx; // console debugging
  ctx.audio = wrapAudio(null);
  ctx.audio = await loadAudio(ctx);
  ctx.ui = createUI({ root: document.getElementById('ui'), canvas, bus, audio: ctx.audio });
  ctx.ui.setBalance(ctx.wallet.balance);

  title.progress(0.03, 'Coaxing the lanterns into gold');
  ctx.world = await createWorld({ scene, onProgress: (f, label) => title.progress(0.03 + f * 0.55, label) });
  ctx.manifest = ctx.world.manifest;

  ctx.player = createPlayer({
    camera, canvas, scene, world: ctx.world, ui: ctx.ui, audio: ctx.audio, state, isActive: () => started,
  });
  const spawn = ctx.world.mark('SPAWN', 'player');
  ctx.player.teleport(spawn ? spawn.pos : new THREE.Vector3(0, 0, 140), spawn ? spawn.yaw : Math.PI);
  ctx.interact = createInteract({ ui: ctx.ui, player: ctx.player, audio: ctx.audio, isActive: () => started });
  bus.on('dialogue:start', () => ctx.ui.freeMouse());

  let park = null;
  try {
    const r = await fetch('data/park.json', { cache: 'no-cache' });
    if (r.ok) park = await r.json();
  } catch (e) { console.warn('[main] park.json unavailable', e); }

  const running = [];
  for (let i = 0; i < MODULES.length; i++) {
    const name = MODULES[i];
    title.progress(0.6 + (i / MODULES.length) * 0.38, 'The company, armed in sequins');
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
  ctx.modules = Object.fromEntries(running.map((r) => [r.name, r.mod]));

  // ---------------------------------------------------------- zones
  let zone = null;
  function checkZone() {
    const z = ctx.world.zoneAt(ctx.player.position);
    if (z === zone) return;
    zone = z;
    ctx.audio.setZone(z);
    const info = park?.zones?.[z];
    const fall = ZONE_FALLBACK[z];
    ctx.ui.zoneBanner(info?.name || fall[0], info?.tagline || fall[1]);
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
  }

  // ---------------------------------------------------------- loop
  let last = performance.now();
  let elapsed = 0;
  let zoneTimer = 0;
  const fpsBox = params.has('fps') ? ctx.ui.panel('fps', 'nk-fps') : null;
  let frames = 0, fpsTime = 0;
  renderer.info.autoReset = false;

  function frame(now) {
    requestAnimationFrame(frame);
    tick(now);
  }
  function tick(now) {
    const real = (now - last) / 1000;
    const dt = Math.min(0.05, Math.max(0, real));
    last = now;
    elapsed += dt;
    renderer.info.reset();

    if (started) {
      // the park clock follows real time, so shows stay on schedule on slow machines
      clock.tick(Math.min(1, Math.max(0, real)));
      ctx.player.update(dt);
    } else {
      // slow cinematic drift behind the title screen
      const a = Math.sin(elapsed * 0.06);
      const s0 = ctx.player.position;
      camera.position.set(s0.x + a * 4, s0.y + 4.6 + Math.sin(elapsed * 0.11) * 0.5, s0.z + 6 - Math.cos(elapsed * 0.045) * 3);
      camera.lookAt(s0.x + a * 1.5, s0.y + 12, s0.z - 90);
    }
    ctx.interact.update(dt);
    ctx.lights.update(dt, camera, elapsed);
    if (started && (zoneTimer -= dt) <= 0) { zoneTimer = 0.4; checkZone(); }

    for (const r of running) {
      if (!r.mod.update || r.errors > 30) continue;
      try { r.mod.update(dt, elapsed); } catch (e) {
        if (r.errors++ === 0 || r.errors > 30) console.error(`[main] module "${r.name}" update failed`, e);
      }
    }
    ctx.audio.update(dt, camera);
    ctx.world.vis.update(dt, camera, renderer);
    engine.render(dt);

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
  title.fail('Gate stuck mid-smirk. Check the browser console.');
});
