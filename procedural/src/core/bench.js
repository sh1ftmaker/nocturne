// ?bench in the copy served by tools/phone/serve.mjs: a minute and a half in which the park leaves out one thing after another at three places and
// times the frames without it, so that a phone can tell what it waits for (Safari has no clock for the graphics chip).
// The plain view comes up again and again between them: a phone that grows warm slows down meanwhile.
import * as THREE from 'three';
import { CUT } from './lighting.js';
import { bakedUniforms as baked } from '../light/baked.js';

// ?bench: the shading of one view piece by piece (core/lighting.js CUT), with more pixels than usual, so that a cool phone
// has more to do than fits a frame and shows the differences too. ?bench=parts: the parts of the park.
const SHADING = ['as it is', ['no lamp shadows', { shadows: false }], 'as it is', ['no baked bounce', { bounce: false }], 'as it is', ['as before the cuts', { cut: 0 }], 'as it is', ['no dissolve', { cut: CUT | 4 }], 'as it is', ['no reflections', { cut: CUT | 8 }],
  'as it is', ['no moon shadow', { cut: CUT | 16 }], 'as it is', ['no lamps', { cut: CUT | 32 }], 'as it is', ['no patterns', { flat: true }],
  'as it is', ['plain materials', { plain: true }], 'as it is'].map((x) => (Array.isArray(x) ? x : [x]));
const SETTLE = 700, TAKE = 1500; // ms
const names = (re) => (o) => re.test(o.name);
const WITHOUT = [
  ['as it is'],
  ['fewer pixels', { scale: 0.6 }],
  ['plain materials', { plain: true }],
  ['nothing after the scene', { bare: true }],
  ['as it is'],
  ['no mascots', { hide: names(/^mascot_/) }],
  ['no crowd', { crowd: true }],
  ['physics still', { still: true }],
  ['as it is'],
  ['no particles, no water', { hide: (o) => /^(particles_|water_|wet)/.test(o.name) || o.isPoints }],
  ['no buildings', { hide: names(/^buildings$/) }],
  ['as it is'],
];

export async function bench(ctx) {
  const { scene, camera, engine, post, player } = ctx, probe = window.__probe;
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const box = document.createElement('div');
  box.style.cssText = 'position:fixed;left:50%;top:12%;transform:translateX(-50%);z-index:99;padding:10px 16px;border-radius:12px;background:#120a24cc;color:#fff;font:15px system-ui;text-align:center';
  box.textContent = 'Measuring starts in a moment, and will stutter on purpose. Please leave it alone until it is done.';
  document.body.append(box);
  await wait(12000); // the mascots come in
  const own = engine.render, basic = new THREE.MeshBasicMaterial({ color: 0x8877aa });
  let now = {}, look = null, gaps = null, last = 0, spent = 0, drawn = 0;
  engine.render = (dt) => {
    const t = performance.now();
    if (gaps && last) gaps.push(t - last);
    last = t;
    look?.();
    const hidden = [];
    for (const o of scene.children) if (o.visible && ((now.hide && now.hide(o)) || (now.crowd && /^guest/.test(o.name)))) { o.visible = false; hidden.push(o); }
    if (now.plain) scene.overrideMaterial = basic;
    own(dt);
    scene.overrideMaterial = null;
    for (const o of hidden) o.visible = true;
    spent += performance.now() - t;
    drawn++;
  };
  post.adaptive = false;
  const keep = post.scale, light = [baked.uNkBake.value.x, baked.uNkVol0.value.w];
  const bake = (set) => { baked.uNkBake.value.x = set.shadows === false ? 0 : light[0]; baked.uNkVol0.value.w = set.bounce === false ? 0 : light[1]; };
  const eye = new THREE.Vector3(), to = new THREE.Vector3();
  const beside = () => { // as close as in a hug
    const p = player.position, m = (ctx.mascots?.list?.() || []).filter((x) => x.actor?.vrm && x.root?.visible).sort((a, b) => a.pos.distanceTo(p) - b.pos.distanceTo(p))[0];
    if (!m) return;
    to.set(m.pos.x, m.pos.y + 1.6, m.pos.z);
    eye.set(m.pos.x + Math.sin(m.yaw) * 1.3, m.pos.y + 1.9, m.pos.z + Math.cos(m.yaw) * 1.3);
    camera.position.copy(eye);
    camera.lookAt(to);
  };
  const ground = (x, z) => new THREE.Vector3(x, ctx.world.ground(x, z, 6), z);
  const parts = new URLSearchParams(location.search).get('bench') === 'parts';
  const setCut = (n) => scene.traverse((o) => { for (const m of [].concat(o.material || [])) if (m.isMaterial && !m.isShaderMaterial && (m.userData.nkCut ?? CUT) !== n) { m.defines = { ...m.defines, NK_CUT: n }; m.userData.nkCut = n; m.needsUpdate = true; } });
  const flat = (on) => ctx.materials?.debug?.({ flat: on });
  const PLACES = !parts ? [['street', ground(2, 45), null]] : [['gate', ground(0, 90), null], ['street', ground(2, 45), null], ['beside a mascot', ground(0, 66), beside], ['gate again', ground(0, 90), null]];
  let done = 0;
  const all = parts ? (PLACES.length - 1) * WITHOUT.length + 1 : SHADING.length;
  try {
    for (const [place, at, view] of PLACES) {
      player.teleport(at, Math.PI);
      look = view;
      for (const [name, set = {}] of !parts ? SHADING : place === 'gate again' ? WITHOUT.slice(0, 1) : WITHOUT) {
        now = set;
        post.scale = set.scale || (parts ? 1 : 1.5);
        if (!parts) { setCut(set.cut ?? CUT); flat(!!set.flat); }
        bake(set);
        post.bare = !!set.bare;
        if (ctx.physics) ctx.physics.still = !!set.still;
        box.textContent = `Measuring, ${Math.round((done++ / all) * 100)} %`;
        // new shaders are made in the first frames, which can take seconds: those frames are over before the clock starts
        for (const until = drawn + 12; drawn < until;) await wait(50);
        await wait(SETTLE);
        gaps = []; spent = 0;
        await wait(TAKE);
        const s = gaps.sort((a, b) => a - b), n = s.length, i = ctx.renderer.info.render;
        gaps = null;
        probe.tell('bench', JSON.stringify({ place, name, no: done, n, mean: +(s.reduce((a, b) => a + b, 0) / n).toFixed(1), p50: Math.round(s[n >> 1]), p95: Math.round(s[Math.floor(n * 0.95)]), draw: +(spent / n).toFixed(1), calls: i.calls, triangles: i.triangles }));
      }
    }
    box.textContent = 'Done, thank you. Walk on as you like.';
  } catch (e) { console.error('[bench]', e); box.textContent = 'The measuring broke off.'; } finally {
    engine.render = own; scene.overrideMaterial = null; bake({});
    if (!parts) { setCut(CUT); flat(false); } post.scale = keep; post.bare = false; post.adaptive = true;
    if (ctx.physics) ctx.physics.still = false;
    setTimeout(() => box.remove(), 5000);
  }
}
