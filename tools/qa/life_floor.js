// Petals, fireflies and sparkles: the floor each one stops on (instance data aC.y) against the first drawn surface
// below its mark. Lists emitters whose volume falls more than 0.5 m through a drawn surface. Run after the park stands.
(async()=>{
const nk=window.__nk,w=nk.world,Q=window.__qa;const scene=nk.scene||nk.ctx?.scene;const out=[];
for(let i=0;i<900&&!nk.lifeSettled;i++)await new Promise(r=>setTimeout(r,500));
const meshes=[];scene.traverse(o=>{if(/^particles_(petals|fireflies|sparkle)$/.test(o.name))meshes.push(o)});
let n=0;
for(const o of meshes){const a=o.geometry.getAttribute('aA'),c=o.geometry.getAttribute('aC');
 const p={x:a.getX(0),y:a.getY(0),z:a.getZ(0)},fl=c.getY(0);n++;
 const d=Q.cast(p.x,p.y,p.z,0,-1,0,60,false);const drawn=d?p.y-d.t:null;
 if(drawn!=null&&drawn>fl+0.5&&drawn<p.y-0.3)out.push([o.name.slice(10),w.zoneAt(p),p.x.toFixed(1),p.y.toFixed(1),p.z.toFixed(1),'floor',fl.toFixed(2),'drawn',drawn.toFixed(2),d.name.slice(0,30)].join(' '));}
return n+' emitters, '+out.length+' fall through a drawn surface\n'+out.join('\n');})()
