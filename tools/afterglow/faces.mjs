// node tools/afterglow/faces.mjs <base url> <out dir>: each mascot who is in the park, seen from in front (light on characters)
import fs from 'node:fs'; import { open } from './cdp.mjs';
const p = await open(`${process.argv[2]}?auto&safe=0`), out = process.argv[3]; fs.mkdirSync(out, { recursive: true });
try {
  await p.wait('window.__nk?.started && __nk.modules', 200000); await new Promise((r) => setTimeout(r, 25000));
  const names = JSON.parse(await p.ev(`JSON.stringify(__nk.scene.children.filter(o=>/^mascot_/.test(o.name)).map(o=>o.name))`)); console.log(names.join(' '));
  for (const n of names.slice(0, 9)) { const s = await p.ev(`(()=>{const nk=__nk,T=nk.THREE,o=nk.scene.getObjectByName('${n}'),q=o.getWorldPosition(new T.Vector3()),d=new T.Vector3(0,0,1).applyQuaternion(o.getWorldQuaternion(new T.Quaternion()));const raf=window.requestAnimationFrame;window.requestAnimationFrame=()=>0;nk.player.teleport(q.clone().addScaledVector(d,3.2));const r=nk.__r||(nk.__r=nk.engine.render);nk.engine.render=(t)=>{o.getWorldPosition(q);d.set(0,0,1).applyQuaternion(o.getWorldQuaternion(new T.Quaternion()));nk.camera.position.copy(q).addScaledVector(d,3.2);nk.camera.position.y+=1.6;nk.camera.lookAt(q.x,q.y+1.15,q.z);nk.camera.updateMatrixWorld(true);r(t)};nk.step(40,1/30);return document.getElementById('gl').toDataURL('image/jpeg',.9)})()`); fs.writeFileSync(`${out}/${n}.jpg`, Buffer.from(s.split(',')[1], 'base64')); }
} catch (e) { console.error(e.message); } finally { await p.close(); } process.exit(0);
