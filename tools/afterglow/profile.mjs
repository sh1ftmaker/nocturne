// node tools/afterglow/profile.mjs <base url> <view e.g. "x,y,z,lx,ly,lz"> [--off=js]: where the page's time goes in a frame (self time, top 25)
import { open } from './cdp.mjs';
const p = await open(`${process.argv[2]}?auto&safe=0`); const v = process.argv[3].split(',').map(Number);
try {
  await p.wait('window.__nk?.started && __nk.modules', 200000); await new Promise((r) => setTimeout(r, 15000));
  await p.ev(`(()=>{const nk=__nk,T=nk.THREE;nk.post.adaptive=false;const raf=requestAnimationFrame;window.requestAnimationFrame=()=>0;const y=nk.world.ground(${v[0]},${v[2]});nk.player.teleport(new T.Vector3(${v[0]},y,${v[2]}));const o=nk.engine.render;nk.engine.render=(d)=>{nk.camera.position.set(${v[0]},y+${v[1]},${v[2]});nk.camera.lookAt(${v[3]},y+${v[4]},${v[5]});nk.camera.updateMatrixWorld(true);o(d)};${process.argv[4] || ''};nk.step(120,1/30);return 1})()`);
  await p.send('Profiler.enable'); await p.send('Profiler.setSamplingInterval', { interval: 200 }); await p.send('Profiler.start');
  const ms = await p.ev(`(()=>{const g=__nk.renderer.getContext(),b=new Uint8Array(4),t=performance.now();for(let i=0;i<200;i++){__nk.step(1);g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,b)}return (performance.now()-t)/200})()`);
  const { result: { profile: { nodes, samples, timeDeltas } } } = await p.send('Profiler.stop'); const self = new Map(), by = new Map(nodes.map((n) => [n.id, n]));
  samples.forEach((s, i) => { const n = by.get(s).callFrame, k = `${n.functionName || '(anon)'} ${n.url.split('/').slice(-2).join('/')}:${n.lineNumber + 1}`; self.set(k, (self.get(k) || 0) + timeDeltas[i] / 1000 / 200); });
  console.log('ms a frame', ms.toFixed(2)); for (const [k, t] of [...self].sort((a, b) => b[1] - a[1]).slice(0, 25)) console.log(t.toFixed(3), k);
} finally { await p.close(); } process.exit(0);
