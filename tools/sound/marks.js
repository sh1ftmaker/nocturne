(() => { const w = __nk.world; const o = {};
 for (const k of ['EMITTER','WATER','SIGN','STALL','SHOP','GAME','SHOW','RIDE','DYN','STAGE']) { const m = w.marks(k) || []; o[k] = {}; for (const x of m) { const id = x.id || x.props?.kind || x.props?.id || ''; const key = (x.kind2 || x.sub || x.name || id); o[k][key] = (o[k][key]||0)+1; } }
 o.sample = { EM: (w.marks('EMITTER')||[]).slice(0,3), SIGN: (w.marks('SIGN')||[]).slice(0,3), WATER: (w.marks('WATER')||[]).slice(0,1).map(m=>({pos:m.pos,keys:Object.keys(m.props)})) };
 return JSON.stringify(o); })()
