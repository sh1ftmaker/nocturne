// ?bench in the copy served by tools/phone/serve.mjs: a minute and a half in which the park leaves out one thing after another at three places and
// times the frames without it, so that a phone can tell what it waits for (Safari has no clock for the graphics chip).
// The plain view comes up again and again between them: a phone that grows warm slows down meanwhile.
import * as THREE from 'three';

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
  box.textContent = 'Measuring starts in a moment. Leave the phone alone, please.';
  document.body.append(box);
  await wait(12000); // the mascots come in
  const own = engine.render, basic = new THREE.MeshBasicMaterial({ color: 0x8877aa });
  let now = {}, look = null, gaps = null, last = 0, spent = 0;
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
  };
  post.adaptive = false;
  const keep = post.scale;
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
  const PLACES = [['gate', ground(0, 90), null], ['street', ground(2, 45), null], ['beside a mascot', ground(0, 66), beside], ['gate again', ground(0, 90), null]];
  let done = 0;
  const all = PLACES.length - 1;
  try {
    for (const [place, at, view] of PLACES) {
      player.teleport(at, Math.PI);
      look = view;
      for (const [name, set = {}] of place === 'gate again' ? WITHOUT.slice(0, 1) : WITHOUT) {
        now = set;
        post.scale = set.scale || 1;
        post.bare = !!set.bare;
        if (ctx.physics) ctx.physics.still = !!set.still;
        box.textContent = `Measuring, ${Math.round((done++ / (all * WITHOUT.length + 1)) * 100)} %`;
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
    engine.render = own; scene.overrideMaterial = null; post.scale = keep; post.bare = false; post.adaptive = true;
    if (ctx.physics) ctx.physics.still = false;
    setTimeout(() => box.remove(), 5000);
  }
}
