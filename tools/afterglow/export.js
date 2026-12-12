// Runs in the park (tools/afterglow/export.mjs): everything that stands still, as world-space triangles with a colour.
// scene.bin = per mesh: vertices f32x3, colours u8x4 (sqrt of linear albedo; a = 1 when it lets lamps through), indices u32
(async () => {
  const nk = window.__nk, T = nk.THREE, scene = nk.scene; scene.updateMatrixWorld(true);
  const baseName = (n) => String(n || '').replace(/[._]\d{3}$/, ''), means = new Map();
  const mean = (t) => { if (!t?.image) return [1, 1, 1]; const k = t.source?.uuid || t.uuid; if (means.has(k)) return means.get(k); let o = [0.5, 0.5, 0.5];
    try { const c = document.createElement('canvas'); c.width = c.height = 16; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(t.image, 0, 0, 16, 16); const d = g.getImageData(0, 0, 16, 16).data; o = [0, 0, 0]; for (let i = 0; i < d.length; i += 4) for (let j = 0; j < 3; j++) o[j] += (d[i + j] / 255) ** 2.2 / 256; } catch { /* keep */ } means.set(k, o); return o; };
  const meshes = [], chunks = []; let off = 0, tris = 0;
  const push = (a) => { const b = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); chunks.push(b.slice()); off += b.byteLength; };
  const v = new T.Vector3(), m4 = new T.Matrix4();
  scene.traverse((o) => {
    if (!o.isMesh || !o.castShadow) return; const g = o.geometry, P = g.attributes.position; if (!P?.array) return;
    const mats = [].concat(o.material), groups = g.groups.length && mats.length > 1 ? g.groups : [{ start: 0, count: g.index ? g.index.count : P.count, materialIndex: 0 }];
    for (const q of groups) {
      const m = mats[q.materialIndex ?? 0]; if (!m || m.visible === false) continue;
      const name = baseName(m.name), mm = mean(m.map), base = m.color ? [m.color.r * mm[0], m.color.g * mm[1], m.color.b * mm[2]] : [0.4, 0.4, 0.4];
      const em = m.emissive ? mean(m.emissiveMap).map((x, i) => x * [m.emissive.r, m.emissive.g, m.emissive.b][i] * (m.emissiveIntensity ?? 1)) : [0, 0, 0];
      const basic = m.isMeshBasicMaterial, glowing = basic && /glow|bulb|lamp/.test(name), water = /water|fall|foam/.test(name), gen = name.startsWith('gen_');
      const light = glowing || Math.max(...em) > 0.5 || m.transparent;
      const n = o.isInstancedMesh ? o.count : 1, count = P.count, I = new Uint32Array(q.count); for (let i = 0; i < q.count; i++) I[i] = g.index ? g.index.getX(q.start + i) : q.start + i;
      const C = m.vertexColors ? g.attributes.color : null, GC = gen ? g.attributes.aCol : null, GM = gen ? g.attributes.aMat : null;
      const col = new Uint8Array(count * 4), enc = (x) => Math.max(0, Math.min(255, Math.round(Math.sqrt(Math.max(0, x)) * 255)));
      for (let i = 0; i < count; i++) {
        let r = base[0], gg = base[1], b = base[2], a = light ? 255 : 0;
        if (C) { r *= C.getX(i); gg *= C.getY(i); b *= C.getZ(i); }
        if (GC) { const id = Math.round(GM.getX(i) * 255); if (id === 10 || id === 17) { r = gg = b = 0.03; } else { r = GC.getX(i) ** 2.2 * 0.95; gg = GC.getY(i) ** 2.2 * 0.95; b = GC.getZ(i) ** 2.2 * 0.95; if (id === 13) a = 255; } if (id === 10) a = 10; if (id === 17) a = 17; }
        if (glowing) r = gg = b = 0.3; if (water) { r = 0.03; gg = 0.08; b = 0.09; }
        col.set([enc(r), enc(gg), enc(b), a], i * 4);
      }
      for (let k = 0; k < n; k++) {
        if (n > 1 || o.isInstancedMesh) { o.getMatrixAt(k, m4); m4.premultiply(o.matrixWorld); } else m4.copy(o.matrixWorld);
        const pos = new Float32Array(count * 3); for (let i = 0; i < count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m4); pos[i * 3] = v.x; pos[i * 3 + 1] = v.y; pos[i * 3 + 2] = v.z; }
        const e = water ? [0, 0, 0] : em.map((x) => Math.min(2, x)), flip = m4.determinant() < 0 ? 1 : 0;
        meshes.push([off, count, I.length, m.side ?? 0, flip, light && !gen ? 1 : 0, ...e]); push(pos); push(col); push(I); tris += I.length / 3;
      }
    }
  });
  const all = nk.lights.all, L = new Float32Array(all.length * 8); all.forEach((l, i) => L.set([l.x, l.y, l.z, l.radius, l.color.r * l.power, l.color.g * l.power, l.color.b * l.power, l.power], i * 8));
  const moon = nk.lights.moon, md = moon.position.clone().normalize(), head = { meshes: meshes.length, tris, lights: all.length, moon: [...md.toArray(), moon.color.r * moon.intensity, moon.color.g * moon.intensity, moon.color.b * moon.intensity] };
  const put = (n, b) => fetch(`/__save/${n}`, { method: 'POST', body: b }).then((r) => r.text());
  await put('scene.bin', new Blob(chunks)); await put('meshes.bin', new Float64Array(meshes.flat())); await put('lights.bin', L); await put('scene.json', JSON.stringify(head));
  return JSON.stringify(head);
})()
