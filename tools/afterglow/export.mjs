// node tools/afterglow/export.mjs [base url served by serve.mjs]: writes build/afterglow/{scene,meshes,lights}.bin, scene.json
import fs from 'node:fs'; import { open } from './cdp.mjs';
const p = await open(`${process.argv[2] || 'http://127.0.0.1:8841/'}?auto&safe=0&bake`);
try { await p.wait('window.__nk?.started && __nk.modules', 200000); await new Promise((r) => setTimeout(r, 6000)); await p.ev('__nk.step(60,1/30)'); console.log(await p.ev(fs.readFileSync(new URL('./export.js', import.meta.url), 'utf8'))); } finally { await p.close(); }
process.exit(0);
