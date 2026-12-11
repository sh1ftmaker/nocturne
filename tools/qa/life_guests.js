(async()=>{
const nk=window.__nk, w=nk.world, G=nk.guests.list;const out={n:G.length,pairs:0,queue:{},sit:0,facing:{ok:0,bad:0}};
for(let i=0;i<G.length;i++)for(let j=i+1;j<G.length;j++){const a=G[i],b=G[j];if(a.kind!=='walk'&&b.kind!=='walk'&&Math.hypot(a.x-b.x,a.z-b.z)<0.45&&Math.abs(a.y-b.y)<1)out.pairs++;}
for(const g of G){if(g.role==='queue'){const z=w.zoneAt({x:g.x,z:g.z});out.queue[z]=(out.queue[z]||0)+1}if(g.role==='sit')out.sit++;}
const tables=w.marks('PROP').filter(m=>m.id==='cafe_table');
for(const g of G.filter(g=>g.role==='sit')){let best=9,bt;for(const t of tables){const d=Math.hypot(t.pos.x-g.x,t.pos.z-g.z);if(d<best){best=d;bt=t}}if(!bt||best>1.6)continue;const dot=((bt.pos.x-g.x)*Math.sin(g.yaw)+(bt.pos.z-g.z)*Math.cos(g.yaw))/best;dot>0.5?out.facing.ok++:out.facing.bad++;}
return JSON.stringify(out);
})()
