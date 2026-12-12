// node tools/afterglow/first.mjs <base url> [query] [--phone]: the first sight of each land after the gate opens: the longest frames, ms
import { open } from './cdp.mjs';
const phone = process.argv.includes('--phone'), q = process.argv[3] && !process.argv[3].startsWith('--') ? `&${process.argv[3]}` : '';
const p = await open(`${process.argv[2]}?auto&safe=0${q}`);
const AT = { hub: [0, 60, 0, 0], court: [0, -44, 0, -90], hexwood: [-64, 10, -64, -20], circuit: [64, 10, 64, -20], lagoon: [60, 60, 70, 40], revue: [-60, 60, -70, 40] };
try {
  if (phone) await p.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await p.wait('window.__nk?.started && __nk.modules', 200000); await new Promise((r) => setTimeout(r, +(process.env.WAIT || 8) * 1000));
  console.log(await p.ev(`(async()=>{const nk=__nk,T=nk.THREE,out={programs0:nk.renderer.info.programs.length};window.requestAnimationFrame=()=>0;nk.post.adaptive=false;const g=nk.renderer.getContext(),b=new Uint8Array(4);let view=null;const o=nk.engine.render;nk.engine.render=(d)=>{if(view){const y=nk.world.ground(view[0],view[1]);nk.camera.position.set(view[0],y+1.7,view[1]);nk.camera.lookAt(view[2],y+6,view[3]);nk.camera.updateMatrixWorld(true)}o(d)};nk.step(30);
    for(const [k,v] of Object.entries(${JSON.stringify(AT)})){view=v;nk.player.teleport(new T.Vector3(v[0],nk.world.ground(v[0],v[1]),v[1]));const t=[];for(let i=0;i<24;i++){const a=performance.now();nk.step(1,1/30);g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,b);t.push(performance.now()-a)}t.sort((x,y)=>y-x);out[k]=t.slice(0,3).map(Math.round).join('/')+' sum '+Math.round(t.reduce((x,y)=>x+y,0));}
    out.programs1=nk.renderer.info.programs.length;return JSON.stringify(out)})()`));
} finally { await p.close(); } process.exit(0);
