// Particle volumes against drawn solids (roofs above steam/smoke/mist, rock). It still measures from the mark, not from the
// floor the emitter settled on: for floors use life_floor.js.
(async()=>{
const nk=window.__nk,w=nk.world,Q=window.__qa;const out=[];
for(const m of w.marks('EMITTER')){const p=m.props||{};const r=p.radius??p.r;const hx=p.w?p.w/2:(r??4),hz=p.d?p.d/2:(r??4);const t=m.id,s=p.scale??1;
 let up=0,dn=0;
 if(t==='petals'){dn=Math.max(1.5,m.pos.y)}
 else if(t==='steam')up=1.8*s;else if(t==='smoke')up=4.5*s;
 else if(t==='fireflies'){const a=Math.min(2.2,m.pos.y+.6)+.5;up=a;dn=a}
 else if(t==='mist')up=0.8;else if(t==='sparkle')up=Math.max(.8,hx*.55);else if(t==='bubbles')up=3.5*s;
 else if(t==='fountain')up=3;
 let hu=0,hd=0,names=new Set();
 const pts=t==='steam'||t==='smoke'||t==='fountain'?[[0,0]]:[[0,0],[.7,0],[-.7,0],[0,.7],[0,-.7],[.7,.7],[-.7,-.7]];
 for(const [fx,fz] of pts){const x=m.pos.x+fx*hx,z=m.pos.z+fz*hz;const g=w.ground(x,z,m.pos.y+1);
  if(up){const u=Q.cast(x,m.pos.y+0.05,z,0,1,0,up,false);if(u&&u.t<up){hu++;names.add('^'+u.name)}}
  if(dn){const d=Q.cast(x,m.pos.y,z,0,-1,0,dn,false);if(d&&d.t>0.5){hd++;names.add('v'+d.name+'@'+d.t.toFixed(1))}}}
 if(hu||hd)out.push([w.zoneAt(m.pos),t,m.pos.x.toFixed(1),m.pos.y.toFixed(1),m.pos.z.toFixed(1),'up'+hu+' dn'+hd+'/'+pts.length,[...names].slice(0,2).join('|')].join(' '));
}
return out.length+'\n'+out.join('\n');
})()
