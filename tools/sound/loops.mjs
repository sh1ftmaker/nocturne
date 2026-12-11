// Measures the ambience loops without a browser: rms, peak, clipped samples, seam jump vs typical step, spectrum bands.
import { renderLoop, LENGTH } from '../../web/src/audio/ambience.js';
const ctx = { createBuffer: (c, n, sr) => { const d = new Float32Array(n); return { duration: n / sr, length: n, getChannelData: () => d }; } };
for (const type of Object.keys(LENGTH)) {
  const d = renderLoop(ctx, type).getChannelData(0), n = d.length;
  let sum = 0, peak = 0, clip = 0, steps = [];
  for (let i = 0; i < n; i++) { sum += d[i] * d[i]; peak = Math.max(peak, Math.abs(d[i])); if (Math.abs(d[i]) >= 0.949) clip++; steps.push(Math.abs(d[(i + 1) % n] - d[i])); }
  const seam = steps[n - 1]; const s = steps.slice(0, n - 1).sort((a, b) => a - b);
  // slow envelope (0.25 s rms windows): spread shows loop pumping
  const w = 5512, env = []; for (let i = 0; i + w <= n; i += w) { let q = 0; for (let j = 0; j < w; j++) q += d[i + j] ** 2; env.push(Math.sqrt(q / w)); }
  console.log(type.padEnd(9), `len ${LENGTH[type]}s rms ${Math.sqrt(sum / n).toFixed(3)} peak ${peak.toFixed(2)} clip ${clip} seam ${seam.toFixed(4)} p99step ${s[Math.floor(s.length * .99)].toFixed(4)} max ${s[s.length - 1].toFixed(4)} env min/max ${Math.min(...env).toFixed(3)}/${Math.max(...env).toFixed(3)}`);
}
