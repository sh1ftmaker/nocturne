// Close views of every building plot, for any checkout: node tools/afterglow/houses.mjs <base url> <out dir> [ids]
import fs from 'node:fs';
import { open } from './cdp.mjs';
const [, , base, out, ids = ''] = process.argv; fs.mkdirSync(out, { recursive: true });
const p = await open(`${base}?auto&safe=0`, { w: 1200, h: 900 });
try {
  await p.wait('window.__nk?.started && __nk.modules', 200000); await new Promise((r) => setTimeout(r, 4000));
  await p.ev(`(()=>{const nk=__nk,T=nk.THREE;nk.post.adaptive=false;nk.post.setQuality('high');nk.player.lock?.('qa');window.requestAnimationFrame=()=>0;const r=nk.engine.render;window.__set=()=>{};nk.engine.render=(d)=>{window.__set();r(d)};
   window.__marks=nk.world.marks('BUILDING');window.__look=(i,k)=>{const m=__marks[i],c=Math.cos(m.yaw),s=Math.sin(m.yaw),at=(x,y,z)=>new T.Vector3(m.pos.x+x*c+z*s,m.pos.y+y,m.pos.z-x*s+z*c);const V=[[at(5,1.7,11),at(0,5.5,0)],[at(-1.6,1.7,7.2),at(0.2,2.1,3)],[at(3,6.5,10),at(0,8.5,0)]][k];nk.player.teleport(new T.Vector3(V[0].x,nk.world.ground(V[0].x,V[0].z),V[0].z));__set=()=>{nk.camera.position.copy(V[0]);nk.camera.lookAt(V[1]);nk.camera.updateMatrixWorld(true)};nk.step(40,1/30);nk.scene.traverse(o=>{if(o.isSkinnedMesh||/^(guest|physics_guest|crowd|player_avatar)/.test(o.name))o.visible=false});nk.engine.render(0);return document.getElementById('gl').toDataURL('image/jpeg',.92)}})()`);
  const names = await p.ev('__marks.map(m=>m.id)');
  for (const [i, n] of names.entries()) { if (ids && !ids.split(',').includes(n)) continue; for (const k of [0, 1, 2]) fs.writeFileSync(`${out}/${i}_${n}_${k}.jpg`, Buffer.from((await p.ev(`__look(${i},${k})`)).split(',')[1], 'base64')); }
  const bad = p.logs.filter((l) => /error|EXC|warn/i.test(l)).slice(0, 8); if (bad.length) console.log(bad.join('\n'));
} finally { await p.close(); }
process.exit(0);
