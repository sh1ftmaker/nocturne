(() => { const nk = __nk, T = nk.THREE, out = [];
const pts = [[84.45,35.04,-40.27],[97.71,18.86,3.61],[83.97,13.28,-52.37],[79.34,16.7,-58.39],[66.82,18.16,-71.6],[73.4,-4.66,67.2],[56,-4.63,82.21],[64.21,-4.6,63.99],[-67.51,34.21,-94.7]];
const box = new T.Box3();
for (const p of pts) { const q = new T.Vector3(...p), hits = [];
  nk.scene.traverse((o) => { if (!o.isMesh || !o.geometry) return; if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld); if (box.expandByScalar(0.5).containsPoint(q)) { const ch = []; for (let a = o; a && a !== nk.scene; a = a.parent) ch.push(a.name || a.type); hits.push(ch.join('<') + ' ' + (o.material?.name || o.material?.type) + ' sz ' + box.getSize(new T.Vector3()).toArray().map((v) => v.toFixed(1)).join('x') + (o.userData && Object.keys(o.userData).length ? ' ud ' + Object.keys(o.userData).join() : '')); } });
  out.push({ p, hits: hits.slice(0, 6) }); }
return JSON.stringify(out); })()
