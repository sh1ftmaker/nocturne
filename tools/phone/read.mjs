// node tools/phone/read.mjs [visit | last] [--log file]   what the phone told (tools/phone/serve.mjs writes it down)
import fs from 'node:fs'; 
const args = process.argv.slice(2), k = args.indexOf('--log'), LOG = k < 0 ? '/tmp/nk-phone/log.jsonl' : args.splice(k, 2)[1];
const all = fs.readFileSync(LOG, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)), by = Map.groupBy(all, (e) => e.id); const want = args[0];
const ids = [...by.keys()], pick = want === 'last' ? ids.slice(-1) : want ? ids.filter((i) => i === want) : ids;
const clean = (s) => String(s).replace(/[\x00-\x08\x0b-\x1f\x7f]/g, ' ');
for (const id of pick) { const s = by.get(id).sort((a, b) => a.n - b.n), end = s.at(-1), dev = s.findLast((e) => e.device)?.device; const quiet = (Date.now() - Date.parse(end.got)) / 1000;
  console.log(`\n=== ${id}  ${s[0].got}  ${(end.t / 1000).toFixed(0)} s  ended: ${end.why}${end.why === 'beat' || end.why === 'open' || end.why === 'shown' ? (quiet > 20 ? ' WITHOUT A GOODBYE (killed, crashed or no net)' : ' still there') : ''}`);
  if (dev) console.log(clean(JSON.stringify(dev)));
  for (const e of s) { const f = e.frames, st = e.state || {};
    console.log(`${(e.t / 1000).toFixed(0).padStart(5)}s ${e.why} ${st.zone || clean(st.label || '')} ${st.at || ''} ${f?.gap ? `gap ${f.gap.p50}/${f.gap.p95}/${f.gap.worst} over50 ${f.gap.over50}/${f.gap.n} step ${f.step.p50}/${f.step.p95}` : ''} calls ${st.calls ?? '-'} tris ${((st.triangles || 0) / 1e6).toFixed(2)}M pics ${st.pictures ? st.pictures.mb + 'MB' : '-'} tex ${st.held?.textures ?? '-'} q ${st.quality || '-'} ${st.hold || ''}`);
    if (want && f) console.log('        ' + Object.entries(f.parts).slice(0, 8).map(([k, v]) => `${k} ${v}`).join(', '));
    if (want) for (const x of (e.slow || []).slice(0, 3)) console.log(`        slow ${x.gap} ms (its own ${x.step}) at ${(x.at / 1000).toFixed(1)}s ${clean(JSON.stringify(x.parts))}`);
    for (const x of e.events || []) console.log(`        ! ${x.kind}: ${clean(x.text).slice(0, want ? 900 : 200)}`); for (const x of e.again || []) console.log(`        ! again x${x.times}: ${clean(x.text)}`); } }
