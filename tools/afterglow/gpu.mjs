// node tools/afterglow/gpu.mjs <base url> [--phone] [--eval js]: the graphics chip's time for one picture in each view, ms (timer query, smoothed), with the picture drawn large so that the pixels count. Compare editions with it, not devices.
import { open } from './cdp.mjs';
const phone = process.argv.includes('--phone'), i = process.argv.indexOf('--eval'), js = i > 0 ? process.argv[i + 1] : '';
const V = { gate: [0, 88, 0, 20], plaza: [0, 26, 0, -20], court: [0, -44, 0, -90], hexwood: [-64, 10, -64, -20], circuit: [64, 10, 64, -20], revue: [-60, 60, -70, 40] };
const p = await open(`${process.argv[2]}?auto&safe=0`, phone ? { w: 603, h: 1026, dpr: 3, touch: true } : { w: 2560, h: 1440 });
try {
  await p.wait('window.__nk?.started && __nk.modules', 200000); await new Promise((r) => setTimeout(r, 12000));
  console.log(await p.ev(`(async()=>{const nk=__nk,T=nk.THREE,out={};window.requestAnimationFrame=()=>0;nk.post.setQuality('${phone ? 'low' : 'medium'}');nk.post.adaptive=false;nk.post.scale=${phone ? 3 : 1.5};${js};
    nk.scene.traverse(o=>{if(o.isSkinnedMesh)o.visible=false});const g=nk.renderer.getContext(),x=g.getExtension('EXT_disjoint_timer_query_webgl2');if(!x)return 'no timer';let view=null;const o=nk.engine.render;
    const draw=nk.engine.render;nk.engine.render=(d)=>{if(view){const y=nk.world.ground(view[0],view[1]);nk.camera.position.set(view[0],y+1.7,view[1]);nk.camera.lookAt(view[2],y+5,view[3]);nk.camera.updateMatrixWorld(true)}draw(d)};
    for(const [k,v] of Object.entries(${JSON.stringify(V)})){view=v;nk.player.teleport(new T.Vector3(v[0],nk.world.ground(v[0],v[1]),v[1]));nk.step(60,1/30);const t=[];for(let n=0;n<60;n++){nk.step(1);g.finish();await new Promise(r=>setTimeout(r,6));t.push(nk.post.gpuMs)}t.sort((a,b)=>a-b);out[k]=+t[45].toFixed(2)}
    out.size=nk.post.size.join('x');return JSON.stringify(out)})()`));
} catch (e) { console.error(e.message); } finally { await p.close(); } process.exit(0);
