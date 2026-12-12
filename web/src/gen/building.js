// The house grammar: a spec (gen/houses.js) -> one mesh, its lamps and its signs. Pure arithmetic, so it runs in a worker.
//   storeys of wall planes -> openings laid out per side -> frame (timber, stone, plaster) -> gables and roof -> trim
// Metres, three space: x right, y up, z towards the street. detail 0 = full, 1 = reduced (beyond ~40 m; the window
// rooms, bricks, tiles and leaded lights are in the shader, so the reduced house keeps them).
import { Geo, M, rng, plane, shift, hex, add, sub, norm, cross, mix, len } from './geo.js';

const IRON = '#23202a', BRASS = '#c9973f', LEADC = '#6a6f7c', GLAZE = '#efe2c4';
const tint = (c, k) => hexOf(c).map((v) => Math.max(0, Math.min(255, v * k)));
const hexOf = (c) => (typeof c === 'string' ? hex(c) : c);
const WALL = { plaster: M.plaster, brick: M.brick, rubble: M.rubble, ashlar: M.ashlar, timber: M.plaster };

export function building(spec, { seed = 1, detail = 0, house = 0 } = {}) {
  const g = new Geo(house), R = rng(seed), full = detail === 0, lights = [], signs = [];
  const S = { stone: '#cfc3ad', trim: '#cfc3ad', beam: '#3a2a22', paint: '#5a1a2c', sash: GLAZE, roof: '#8a4a36', ...spec.colors };
  const CH = full ? 0.012 : 0;
  // what a window looks like (lit, curtains, leaded) comes from its place, so both levels of detail agree
  const at = (p, k) => { const x = Math.sin(p[0] * 12.9898 + p[1] * 78.233 + p[2] * 37.719 + seed * 3.17 + k * 5.3) * 43758.5453; return x - Math.floor(x); };
  const light = (p, color, intensity, range) => lights.push({ pos: p, color, intensity, range });

  // ------------------------------------------------------------ openings
  /** glass with a room behind it. style bit 1 = leaded, 2 = dark, 4 = bars drawn by the shader, 8 = red curtains, 16 = shop */
  function pane(F, u0, u1, v0, v1, w, style = 0, arch = false) {
    const W = u1 - u0, H = v1 - v0, cu = (u0 + u1) / 2, cv = (v0 + v1) / 2;
    g.use(style & 16 ? M.shop : M.window, [Math.min(255, W * 50), Math.min(255, H * 50), style], { seed: at(F.at(cu, cv), 0) });
    if (!arch) { g.poly([F.at(u0, v0, w), F.at(u1, v0, w), F.at(u1, v1, w), F.at(u0, v1, w)], [[-W / 2, -H / 2], [W / 2, -H / 2], [W / 2, H / 2], [-W / 2, H / 2]], F.n); return; }
    const pts = [[u0, v0], [u1, v0]], r = W / 2, N = full ? 10 : 6;
    for (let i = 0; i <= N; i++) { const t = (i / N) * Math.PI; pts.push([cu + Math.cos(t) * r, v1 - r + Math.sin(t) * r]); }
    g.poly(pts.map((p) => F.at(p[0], p[1], w)), pts.map((p) => [p[0] - cu, p[1] - cv]), F.n);
  }
  /** the four cheeks between the wall plane and something set back behind it */
  function reveal(F, u0, u1, v0, v1, d, mat, col) {
    g.use(mat, col, { ao: 0.62 });
    const P = F.at, A = [255, 110, 110, 255];
    g.quad(P(u0, v0, 0), P(u0, v0, -d), P(u0, v1, -d), P(u0, v1, 0), 0, v0, A); g.quad(P(u1, v0, -d), P(u1, v0, 0), P(u1, v1, 0), P(u1, v1, -d), 0, v0, [110, 255, 255, 110]);
    g.quad(P(u0, v1, -d), P(u1, v1, -d), P(u1, v1, 0), P(u0, v1, 0), u0, 0, [90, 90, 190, 190]); g.quad(P(u0, v0, 0), P(u1, v0, 0), P(u1, v0, -d), P(u0, v0, -d), u0, 0, [255, 255, 130, 130]);
  }
  /** wall plane corners left over where an arched opening sits in a square hole */
  function spandrel(F, u0, u1, vTop, mat, col, d, inner) {
    const r = (u1 - u0) / 2, cu = (u0 + u1) / 2, cy = vTop - r, N = full ? 10 : 6; g.use(mat, col);
    for (let i = 0; i < N; i++) {
      const a = (i / N) * Math.PI, b = ((i + 1) / N) * Math.PI, p = [cu + Math.cos(a) * r, cy + Math.sin(a) * r], q = [cu + Math.cos(b) * r, cy + Math.sin(b) * r];
      const poly = [[p[0], vTop], [q[0], vTop], q, p]; g.poly(poly.map((x) => F.at(x[0], x[1], 0)), poly, F.n);
      g.use(inner[0], inner[1], { ao: 0.6 }); g.quad(F.at(q[0], q[1], 0), F.at(q[0], q[1], -d), F.at(p[0], p[1], -d), F.at(p[0], p[1], 0)); g.use(mat, col);
    }
  }
  function archRing(F, u0, u1, vTop, bw, w, mat, col, key = true) {
    const r = (u1 - u0) / 2, cu = (u0 + u1) / 2, cy = vTop - r, N = full ? 9 : 5;
    for (let i = 0; i < N; i++) {
      const gap = full ? 0.012 : 0, a = (i / N) * Math.PI + gap, b = ((i + 1) / N) * Math.PI - gap; g.use(mat, tint(col, 0.94 + R() * 0.12), { seed: R() });
      const at = (t, k, d) => F.at(cu + Math.cos(t) * k, cy + Math.sin(t) * k, d), o = r + bw * (key && i === (N >> 1) ? 1.35 : 1), W = w * (key && i === (N >> 1) ? 1.5 : 1);
      g.quad(at(b, r, W), at(a, r, W), at(a, o, W), at(b, o, W)); g.quad(at(a, o, W), at(a, o, 0), at(b, o, 0), at(b, o, W)); g.quad(at(b, r, W), at(b, r, 0), at(a, r, 0), at(a, r, W));
      if (full) { g.quad(at(a, r, W), at(a, r, 0), at(a, o, 0), at(a, o, W)); g.quad(at(b, r, 0), at(b, r, W), at(b, o, W), at(b, o, 0)); }
    }
  }
  function leaves(F, u0, u1, v, w, colors, n, spread = 0.12) {
    for (let i = 0; i < n; i++) {
      const p = F.at(R.in(u0, u1), v + R.in(-0.03, spread), w + R.in(-0.07, 0.1)), s = R.in(0.035, 0.075), a = norm([R() - 0.5, R() * 0.7, R() - 0.5]), b = norm(cross(a, [R() - 0.5, R() + 0.2, R() - 0.5]));
      g.use(M.leaf, tint(colors[Math.floor(R() * colors.length)], R.in(0.75, 1.2)), { seed: R(), ao: R.in(0.65, 1) });
      const n0 = norm(add(F.n, [0, 0.8, 0]));
      g.poly([add(p, a, -s), add(p, b, s * 0.6), add(p, a, s), add(p, b, -s * 0.6)], [[0, 0], [1, 0], [1, 1], [0, 1]], n0);
    }
  }
  function flowerBox(F, cu, w, v) {
    g.use(M.boards, S.paint, { seed: R() }).box(F, cu - w / 2, cu + w / 2, v - 0.2, v, 0.02, 0.24, { chamfer: CH });
    if (full) for (const s of [-1, 1]) { g.use(M.iron, IRON); g.beam(F, [cu + s * w * 0.32, v - 0.36], [cu + s * w * 0.32, v - 0.18], 0.025, 0, 0.16, 0); }
    leaves(F, cu - w / 2 + 0.03, cu + w / 2 - 0.03, v + 0.02, 0.13, ['#3f6a35', '#55803f', '#2f5530', ...(spec.flowers || ['#e0588e', '#f29ac6', '#c93a4e'])], full ? 70 : 16, 0.18);
  }
  /** a window in its hole: surround, sash or casement, glass, sill, shutters, flower box */
  function window_(F, o) {
    const { u0, u1, v0, v1, arch } = o, style = o.style || S.window || 'sash', stone = style !== 'casement', d = stone ? 0.17 : 0.1, w = u1 - u0, h = v1 - v0, cu = (u0 + u1) / 2;
    const c0 = F.at(cu, v0), dark = !o.lit && at(c0, 1) < (o.dark ?? 0.16) ? 2 : 0, leaded = style === 'casement' && at(c0, 2) < 0.5 ? 1 : 0, red = at(c0, 3) < 0.3 ? 8 : 0;
    if (arch) spandrel(F, u0, u1, v1, o.wallMat, o.wallCol, d, [M.stone, S.trim]);
    reveal(F, u0, u1, v0, arch ? v1 - w / 2 : v1, d, stone ? M.stone : M.beam, stone ? S.trim : S.beam);
    pane(F, u0, u1, v0, v1, -d + 0.005, dark | leaded | red | (full || leaded ? 0 : 4), arch);
    if (full) { // the sash itself
      const c = stone ? S.sash : S.beam, f = 0.05, zi = -d + 0.005, top = arch ? v1 - w / 2 : v1; g.use(M.paint, c, { wear: 0.7, seed: R() });
      const b = (a, bb, cc, dd, z = 0.045) => g.box(F, a, bb, cc, dd, zi, zi + z, { skip: 'k' });
      b(u0, u0 + f, v0, top); b(u1 - f, u1, v0, top); b(u0 + f, u1 - f, v0, v0 + f * 1.2); if (!arch) b(u0 + f, u1 - f, v1 - f, v1);
      const cols = Math.max(2, Math.round(w / 0.36)), rows = Math.max(2, Math.round(h / 0.46)), m = 0.011;
      if (style === 'casement') b(cu - 0.035, cu + 0.035, v0, top, 0.06);
      else if (!arch) b(u0 + f, u1 - f, v0 + h * 0.5 - 0.02, v0 + h * 0.5 + 0.02, 0.055);
      if (!leaded) { for (let i = 1; i < cols; i++) { const x = u0 + (w * i) / cols; b(x - m, x + m, v0 + f, arch ? v1 - w / 2 + Math.sqrt(Math.max(0, (w / 2) ** 2 - (x - cu) ** 2)) : v1 - f, 0.022); } for (let j = 1; j < rows; j++) { const y = v0 + (h * j) / rows; if (y < top) b(u0 + f, u1 - f, y - m, y + m, 0.022); } }
    }
    if (stone) {
      const bw = 0.13, p = 0.045; g.use(M.stone, S.trim, { seed: R() });
      if (arch) archRing(F, u0, u1, v1, bw, p, M.stone, S.trim); else { g.box(F, u0 - bw, u1 + bw, v1, v1 + bw * 1.25, 0, p * 1.3, { chamfer: CH }); if (o.key && full) g.poly([F.at(cu - 0.07, v1, 0.1), F.at(cu + 0.07, v1, 0.1), F.at(cu + 0.11, v1 + bw * 1.6, 0.1), F.at(cu - 0.11, v1 + bw * 1.6, 0.1)], [[0, 0], [0.14, 0], [0.18, 0.2], [0, 0.2]], F.n); if (o.hood) g.box(F, u0 - bw - 0.05, u1 + bw + 0.05, v1 + bw * 1.25, v1 + bw * 1.25 + 0.07, 0, 0.16, { chamfer: 0.02 }); }
      g.box(F, u0 - bw, u0, v0, arch ? v1 - w / 2 : v1, 0, p, { chamfer: CH }); g.box(F, u1, u1 + bw, v0, arch ? v1 - w / 2 : v1, 0, p, { chamfer: CH });
      g.box(F, u0 - bw - 0.04, u1 + bw + 0.04, v0 - 0.1, v0, -0.02, 0.13, { chamfer: CH * 1.5 });
    } else if (o.frame !== false) { g.use(M.beam, S.beam, { seed: R() }); const bw = 0.11; g.box(F, u0 - bw, u1 + bw, v0 - bw, v0, 0, 0.085, { chamfer: CH }); g.box(F, u0 - bw, u1 + bw, v1, v1 + bw, 0, 0.075, { chamfer: CH }); g.box(F, u0 - bw, u0, v0, v1, 0, 0.065, { chamfer: CH }); g.box(F, u1, u1 + bw, v0, v1, 0, 0.065, { chamfer: CH }); }
    if (o.shutters) for (const s of [-1, 1]) {
      const sw = w * 0.5, a = s < 0 ? u0 - 0.15 - sw : u1 + 0.15, b = a + sw; g.use(M.boards, S.paint, { seed: R() }).box(F, a, b, v0 - 0.02, v1 + 0.02, 0.015, 0.055, { chamfer: CH });
      if (full) { g.use(M.paint, tint(S.paint, 0.82), { seed: R() }); for (const [y0, y1] of [[v0 + 0.08, v0 + h * 0.46], [v0 + h * 0.54, v1 - 0.08]]) for (let y = y0; y < y1 - 0.03; y += 0.075) g.poly([F.at(a + 0.07, y, 0.06), F.at(b - 0.07, y, 0.06), F.at(b - 0.07, y + 0.07, 0.085), F.at(a + 0.07, y + 0.07, 0.085)], [[0, 0], [sw, 0], [sw, 0.07], [0, 0.07]], null, [150, 150, 255, 255]); }
    }
    if (o.box) flowerBox(F, cu, w + 0.2, v0 - 0.02);
  }
  function door(F, o) {
    const { u0, u1, v0, v1, arch } = o, d = 0.22, w = u1 - u0, cu = (u0 + u1) / 2, fan = o.fan ? w / 2 : 0, top = arch ? v1 - w / 2 : v1;
    if (arch) spandrel(F, u0, u1, v1, o.wallMat, o.wallCol, d, [M.stone, S.trim]);
    reveal(F, u0, u1, v0, top, d, M.stone, S.trim);
    g.use(M.boards, o.paint || S.paint, { seed: R() });
    if (fan) { pane(F, u0, u1, top - 0.001, v1, -d + 0.01, 0, true); g.use(M.paint, S.sash); if (full) { for (let i = 1; i < 5; i++) { const t = (i / 5) * Math.PI; g.beam(F, [cu + Math.cos(t) * 0.12, top + Math.sin(t) * 0.12], [cu + Math.cos(t) * w * 0.48, top + Math.sin(t) * w * 0.48], 0.022, -d + 0.01, -d + 0.04, 0); } } g.box(F, u0, u1, top - 0.05, top + 0.03, -d, -d + 0.09, { chamfer: CH }); g.use(M.boards, o.paint || S.paint, { seed: R() }); }
    if (arch && !fan) { const pts = []; const N = 10; pts.push([u0, v0], [u1, v0]); for (let i = 0; i <= N; i++) { const t = (i / N) * Math.PI; pts.push([cu + Math.cos(t) * w / 2, top + Math.sin(t) * w / 2]); } g.poly(pts.map((p) => F.at(p[0], p[1], -d)), pts.map((p) => [p[0], p[1]]), F.n); }
    else g.quad(F.at(u0, v0, -d), F.at(u1, v0, -d), F.at(u1, top, -d), F.at(u0, top, -d));
    if (full) {
      const c = o.paint || S.paint;
      if (o.planks) { g.use(M.iron, IRON); for (const y of [0.2, 0.75]) g.box(F, u0 + 0.02, u1 - 0.12, v0 + (top - v0) * y, v0 + (top - v0) * y + 0.06, -d, -d + 0.015); }
      else { g.use(M.paint, tint(c, 1.12), { seed: R(), wear: 0.8 }); for (const x of [u0 + 0.09, cu + 0.03]) for (const [a, b] of [[0.08, 0.36], [0.42, 0.93]]) { const pw = w / 2 - 0.12, y0 = v0 + (top - v0) * a, y1 = v0 + (top - v0) * b; g.box(F, x, x + pw, y0, y1, -d, -d + 0.03, { chamfer: 0.028 }); } }
      g.use(M.brass, BRASS); const k = F.at(u1 - 0.09, v0 + 1.02, -d); g.rod(k, add(k, F.n, 0.07), 0.018, 0.018, 6, false); g.lathe(add(add(k, F.n, 0.09), [0, -0.03, 0]), [[0.005, 0], [0.034, 0.02], [0.034, 0.045], [0.005, 0.065]], 8);
      if (!o.planks) g.box(F, cu - 0.12, cu + 0.12, v0 + 0.98, v0 + 1.03, -d + 0.03, -d + 0.04);
    }
    if (o.surround !== false) { const bw = 0.16; if (arch) archRing(F, u0, u1, v1, bw, 0.07, M.stone, S.trim); g.use(M.stone, S.trim, { seed: R() }); for (const [a, b] of [[u0 - bw, u0], [u1, u1 + bw]]) g.box(F, a, b, v0, top, 0, 0.07, { chamfer: CH * 1.5 }); if (!arch) { g.box(F, u0 - bw - 0.05, u1 + bw + 0.05, v1, v1 + 0.2, 0, 0.1, { chamfer: CH * 1.5 }); g.box(F, u0 - bw - 0.12, u1 + bw + 0.12, v1 + 0.2, v1 + 0.27, 0, 0.22, { chamfer: 0.02 }); } }
    if (o.steps) steps(F, cu, w + 0.5, v0, o.steps, o.rail);
    if (o.hood) hood(F, cu, w + 0.7, v1 + 0.28);
  }
  function steps(F, cu, w, h, run, rail) {
    const n = Math.max(1, Math.round(h / 0.17)), r = run / n; g.use(M.stone, S.trim, { seed: R(), ao: 0.9 });
    for (let i = 0; i < n; i++) g.box(F, cu - w / 2, cu + w / 2, 0, h - (h / n) * i, 0, r * (i + 1) + (i === 0 ? 0.25 : 0.25), { chamfer: CH * 1.5, skip: 'kb' });
    if (!rail) return; g.use(M.iron, IRON);
    for (const s of [-1, 1]) { const x = cu + s * (w / 2 - 0.05), a = [x, h + 0.92], at = (t) => F.at(x, h * (1 - t), 0.25 + run * t); const N = full ? n * 2 : 2; const up = (p, k) => add(p, [0, k, 0]);
      const p0 = F.at(x, h, 0.1), p1 = at(1); g.rod(up(p0, 0.92), up(p1, 0.95), 0.022, 0.022, 5, false); if (full) g.rod(up(p0, 0.14), up(p1, 0.17), 0.012, 0.012, 4, false);
      for (let i = 0; i <= N; i++) { const p = mix(p0, p1, i / N); g.rod(p, up(p, 0.93), i % N ? 0.009 : 0.024, i % N ? 0.009 : 0.024, i % N ? 4 : 6, false); } if (full) { g.use(M.brass, BRASS); g.lathe(up(p1, 0.95), [[0.01, 0], [0.045, 0.04], [0.045, 0.06], [0.004, 0.1]], 8); g.use(M.iron, IRON); } void a; }
  }
  function hood(F, cu, w, v) { // a little tiled porch roof on brackets
    roofPatch(F.at(cu - w / 2, v, 0.75), F.at(cu + w / 2, v, 0.75), F.at(cu + w / 2, v + 0.45, 0), F.at(cu - w / 2, v + 0.45, 0), { mat: spec.roof.mat, col: S.roof, thick: 0.05 });
    g.use(M.beam, S.beam); for (const s of [-1, 1]) { const x = cu + s * (w / 2 - 0.1), E = plane(F.at(x, v, 0), F.n, s > 0 ? F.t : F.t.map((k) => -k)); g.beam(E, [0.02, -0.65], [0.6, -0.03], 0.08, -0.04, 0.04, CH); g.beam(E, [0.04, -0.75], [0.04, 0.02], 0.09, -0.04, 0.04, CH); g.beam(E, [0.0, -0.03], [0.72, -0.03], 0.09, -0.04, 0.04, CH); }
  }
  function lantern(F, u, v, { color = '#ffbf6a', intensity = 8, range = 7, out = 0.42, s = 1 } = {}) {
    const top = F.at(u, v + 0.42 * s, 0), end = F.at(u, v + 0.42 * s, out), c = F.at(u, v, out); g.use(M.iron, IRON);
    g.rod(top, end, 0.016, 0.016, 5, false); if (full) { const E = plane(F.at(u, v, 0), F.n, F.t); for (let i = 0; i < 7; i++) { const a = (i / 7) * Math.PI * 0.5, b = ((i + 1) / 7) * Math.PI * 0.5; g.beam(E, [0.02 + Math.sin(a) * 0.3, 0.05 + (1 - Math.cos(a)) * 0.36], [0.02 + Math.sin(b) * 0.3, 0.05 + (1 - Math.cos(b)) * 0.36], 0.018, -0.008, 0.008, 0); } }
    g.box(F, u - 0.05, u + 0.05, v + 0.02, v + 0.52, 0, 0.025); g.rod(end, add(end, [0, -0.1 * s, 0]), 0.01, 0.01, 4, false);
    g.lathe(add(c, [0, 0.14 * s, 0]), [[0.15 * s, 0], [0.13 * s, 0.03 * s], [0.05 * s, 0.13 * s], [0.02 * s, 0.17 * s]], 6); g.lathe(add(c, [0, -0.17 * s, 0]), [[0.02 * s, -0.04 * s], [0.085 * s, 0], [0.085 * s, 0.02 * s]], 6);
    for (let i = 0; i < 6; i++) { const t = (i / 6) * Math.PI * 2, q = [Math.sin(t), 0, Math.cos(t)]; g.rod(add(add(c, q, 0.083 * s), [0, -0.15 * s, 0]), add(add(c, q, 0.135 * s), [0, 0.14 * s, 0]), 0.008, 0.008, 3, false); }
    g.use(M.glow, color, { wear: 0.6 }).lathe(add(c, [0, -0.15 * s, 0]), [[0.078 * s, 0], [0.128 * s, 0.29 * s]], 6);
    light(add(c, F.n, 0.02), color, intensity, range);
  }
  function shopfront(F, o) { // a joiner's front: stall riser, plate glass with transom lights, door, pilasters, fascia
    const { u0, u1, v1, doorAt = 'l', awning } = o, p = 0.16, c = S.paint, gold = BRASS, fas = 0.62, vt = v1 - fas, dw = 1.0, pil = 0.2;
    g.use(M.paint, c, { seed: R(), wear: 0.7 });
    const D = doorAt === 'l' ? [u0 + pil, u0 + pil + dw] : doorAt === 'r' ? [u1 - pil - dw, u1 - pil] : null, W = !D ? [u0 + pil, u1 - pil] : doorAt === 'l' ? [D[1] + pil * 0.8, u1 - pil] : [u0 + pil, D[0] - pil * 0.8];
    const post = (a, b) => { g.use(M.paint, c, { seed: R(), wear: 0.7 }).box(F, a, b, 0.22, vt, 0, p + 0.04, { chamfer: CH * 1.5 }); g.box(F, a - 0.03, b + 0.03, 0, 0.26, 0, p + 0.08, { chamfer: CH * 1.5 }); if (full) { g.box(F, a - 0.03, b + 0.03, vt - 0.16, vt, 0, p + 0.09, { chamfer: 0.02 }); g.use(M.paint, tint(c, 1.2)); g.box(F, a + 0.045, b - 0.045, 0.42, vt - 0.3, p + 0.04, p + 0.052, { chamfer: 0.01 }); } };
    post(u0, u0 + pil); post(u1 - pil, u1); if (D) { const a = doorAt === 'l' ? D[1] : W[1]; post(a, a + pil * 0.8); }
    const sill = 0.62; g.use(M.paint, c, { seed: R(), wear: 0.7 }).box(F, W[0], W[1], 0, sill, 0, p, { chamfer: CH }); g.box(F, W[0], W[1], sill, sill + 0.06, 0, p + 0.07, { chamfer: CH });
    const n = Math.max(2, Math.round((W[1] - W[0]) / 0.8)), tr = vt - 0.5; if (full) { g.use(M.paint, tint(c, 1.2)); for (let i = 0; i < n; i++) { const a = W[0] + ((W[1] - W[0]) * i) / n + 0.06, b = W[0] + ((W[1] - W[0]) * (i + 1)) / n - 0.06; g.box(F, a, b, 0.12, sill - 0.1, p, p + 0.02, { chamfer: 0.018 }); } }
    pane(F, W[0], W[1], sill + 0.06, vt, p - 0.1, 16); reveal(shift(F, 0, 0, p), W[0], W[1], sill + 0.06, vt, 0.1, M.paint, c);
    g.use(M.paint, c, { wear: 0.8 }); g.box(F, W[0], W[1], tr - 0.03, tr + 0.03, p - 0.1, p); for (let i = 1; i < n; i++) { const x = W[0] + ((W[1] - W[0]) * i) / n; g.box(F, x - 0.022, x + 0.022, sill + 0.06, vt, p - 0.1, p - 0.02); }
    if (full) for (let i = 0; i < n; i++) { const a = W[0] + ((W[1] - W[0]) * i) / n, b = W[0] + ((W[1] - W[0]) * (i + 1)) / n, m = (a + b) / 2; for (const [x, s] of [[a + 0.02, 1], [b - 0.02, -1]]) g.poly(s > 0 ? [F.at(x, tr, p - 0.03), F.at(x, tr - 0.2, p - 0.03), F.at(m, tr, p - 0.03)] : [F.at(x, tr, p - 0.03), F.at(m, tr, p - 0.03), F.at(x, tr - 0.2, p - 0.03)], [[0, 0], [0, 0.2], [0.3, 0]], F.n); }
    if (D) { const a = D[0], b = D[1], dz = -0.35; reveal(shift(F, 0, 0, p), a, b, 0.16, vt, p - dz, M.paint, c); g.use(M.stone, S.trim, { ao: 0.8 }).box(F, a, b, 0, 0.16, dz, p + 0.28, { skip: 'kb' });
      g.use(M.paint, tint(c, 1.1), { wear: 0.8 }); g.quad(F.at(a, 0.16, dz), F.at(b, 0.16, dz), F.at(b, 0.95, dz), F.at(a, 0.95, dz)); g.quad(F.at(a, 2.2, dz + 0.02), F.at(b, 2.2, dz + 0.02), F.at(b, 2.3, dz + 0.02), F.at(a, 2.3, dz + 0.02)); pane(F, a, b, 0.95, 2.2, dz, 16); pane(F, a, b, 2.3, vt, dz, 16);
      if (full) { g.use(M.paint, tint(c, 1.1), { wear: 0.8 }); g.box(F, a, a + 0.11, 0.16, 2.25, dz, dz + 0.04); g.box(F, b - 0.11, b, 0.16, 2.25, dz, dz + 0.04); g.box(F, a + 0.11, b - 0.11, 0.9, 1.02, dz, dz + 0.04); g.box(F, a + 0.18, b - 0.18, 0.3, 0.8, dz, dz + 0.03, { chamfer: 0.03 }); g.use(M.brass, BRASS).rod(F.at(b - 0.07, 1.02, dz + 0.09), F.at(b - 0.07, 1.35, dz + 0.09), 0.014, 0.014, 6); } }
    g.use(M.paint, c, { seed: R(), wear: 0.7 }).box(F, u0 - 0.04, u1 + 0.04, vt, v1 - 0.12, 0, p + 0.05, { chamfer: CH }); g.box(F, u0 - 0.12, u1 + 0.12, v1 - 0.12, v1 - 0.05, 0, p + 0.2, { chamfer: 0.03 }); g.use(M.lead, LEADC).box(F, u0 - 0.15, u1 + 0.15, v1 - 0.05, v1 - 0.02, 0, p + 0.24);
    if (full) { g.use(M.brass, gold); const f0 = p + 0.05; for (const [a, b, y0, y1] of [[u0 + 0.08, u1 - 0.08, vt + 0.05, vt + 0.065], [u0 + 0.08, u1 - 0.08, v1 - 0.185, v1 - 0.17], [u0 + 0.08, u0 + 0.095, vt + 0.05, v1 - 0.17], [u1 - 0.095, u1 - 0.08, vt + 0.05, v1 - 0.17]]) g.box(F, a, b, y0, y1, f0, f0 + 0.008); }
    if (o.name) signs.push({ text: o.name, pos: F.at((u0 + u1) / 2, vt + (fas - 0.12) / 2, p + 0.062), n: F.n, w: Math.min(u1 - u0 - 0.5, o.name.length * 0.27 + 0.4), h: 0.34, color: o.lettering || '#f0c56a' });
    // goose-neck lamps wash the fascia
    const k = Math.max(2, Math.round((u1 - u0) / 1.6)); for (let i = 0; i < k; i++) { const x = u0 + ((i + 0.5) / k) * (u1 - u0); g.use(M.brass, BRASS); if (full) { g.rod(F.at(x, v1 + 0.16, 0), F.at(x, v1 + 0.3, 0.3), 0.012, 0.012, 5, false); g.rod(F.at(x, v1 + 0.3, 0.3), F.at(x, v1 + 0.2, 0.5), 0.012, 0.012, 5, false); } g.lathe(F.at(x, v1 + 0.08, 0.52), [[0.1, 0], [0.085, 0.05], [0.02, 0.13]], 8); g.use(M.glow, '#ffd9a0', { wear: 0.75 }).lathe(F.at(x, v1 + 0.075, 0.52), [[0.001, 0], [0.08, 0.02]], 8); }
    light(F.at((u0 + u1) / 2, v1 - 0.02, 0.62), '#ffcf96', 9, 5.5);
    light(F.at((W[0] + W[1]) / 2, 1.75, p + 0.35), '#ffc37a', 22, 8.5);
    if (awning) { const a = W[0] - 0.12, b = W[1] + 0.12, y = vt + 0.02, out = 1.05, dr = 0.5, N = Math.round((b - a) / 0.3); g.use(M.canvas, awning, { seed: 0 }); const P = (u, t) => F.at(u, y - dr * t, p + 0.06 + out * t), U = b - a;
      g.poly([P(a, 1), P(b, 1), P(b, 0), P(a, 0)], [[0, 1.2], [U, 1.2], [U, 0], [0, 0]]); g.poly([P(b, 1), P(a, 1), P(a, 0), P(b, 0)].map((x) => add(x, [0, -0.012, 0])), [[U, 1.2], [0, 1.2], [0, 0], [U, 0]], null, [150, 150, 90, 90]);
      for (let i = 0; i < N; i++) { const x0 = a + (U * i) / N, x1 = a + (U * (i + 1)) / N, m = (x0 + x1) / 2, e = P(0, 1), dn = (u, k) => { const q = P(u, 1); return [q[0], q[1] - k, q[2]]; }; const pts = [[x0, 0.12], [m - (x1 - x0) * 0.25, 0.2], [m + (x1 - x0) * 0.25, 0.2], [x1, 0.12], [x1, 0], [x0, 0]]; g.poly(pts.map(([u, k]) => dn(u, k)), pts.map(([u, k]) => [u - a, 1.2 + k]), F.n); g.poly(pts.slice().reverse().map(([u, k]) => dn(u, k)), pts.slice().reverse().map(([u, k]) => [u - a, 1.2 + k]), F.n.map((z) => -z)); void e; }
      g.use(M.iron, IRON); for (const x of [a, b]) g.rod(F.at(x, y - 0.95, p), P(x, 1), 0.012, 0.012, 5, false); }
  }
  function balcony(F, cu, v, w, out = 0.75, n = 0) {
    g.use(M.stone, S.trim).box(F, cu - w / 2, cu + w / 2, v - 0.14, v, 0, out, { chamfer: 0.02 }); for (const s of [-1, 1]) g.box(F, cu + s * w * 0.36 - 0.07, cu + s * w * 0.36 + 0.07, v - 0.42, v - 0.14, 0, out * 0.55, { chamfer: 0.04 });
    g.use(M.iron, IRON); const run = (a, b) => { const up = (p, k) => add(p, [0, k, 0]), L = len(sub(b, a)), N = full ? Math.round(L / 0.11) : 3; g.rod(up(a, 0.95), up(b, 0.95), 0.022, 0.022, 5, false); g.rod(up(a, 0.08), up(b, 0.08), 0.012, 0.012, 4, false); if (full) g.rod(up(a, 0.78), up(b, 0.78), 0.01, 0.01, 4, false); for (let i = 0; i <= N; i++) { const p = mix(a, b, i / N); g.rod(up(p, 0), up(p, 0.95), 0.008, 0.008, 4, false); } };
    const e = out - 0.05, a = F.at(cu - w / 2 + 0.05, v, 0), b = F.at(cu - w / 2 + 0.05, v, e), c = F.at(cu + w / 2 - 0.05, v, e), d = F.at(cu + w / 2 - 0.05, v, 0); run(a, b); run(b, c); run(c, d); void n;
  }

  // ------------------------------------------------------------ timber frame
  /** posts, rails, braces round the openings of one storey (or a gable: top(u) is the height of the slope there) */
  function frame(F, u0, u1, v0, v1, holes, pattern, top = null) {
    const bw = 0.17, w1 = 0.055, T = (u) => (top ? Math.min(v1, top(u)) : v1), rnd = () => R.in(-0.012, 0.012);
    const B = (p, q, w = bw, d = w1) => { g.use(M.beam, tint(S.beam, R.in(0.85, 1.18)), { seed: R() }); g.beam(F, p, q, w, 0, d + rnd() * 0.4, CH, R() * 7); };
    const post = (u, a = v0 + bw / 2, b = T(u) - (top ? 0.02 : bw / 2), w = bw * 0.82) => { if (b - a > 0.15) B([u + rnd(), a], [u + rnd(), b], w, w1 - 0.012); };
    B([u0, v0 + bw / 2], [u1, v0 + bw / 2], bw, w1 + 0.01); if (!top) { B([u0, v1 - bw / 2], [u1, v1 - bw / 2], bw, w1 + 0.01); post(u0 + bw / 2, v0 + bw, v1 - bw, bw * 1.15); post(u1 - bw / 2, v0 + bw, v1 - bw, bw * 1.15); }
    const hs = holes.map((h) => [h[0] - 0.11, h[1] + 0.11, h[2] - 0.11, h[3] + 0.11]).sort((a, b) => a[0] - b[0]);
    for (const h of hs) { for (const u of [h[0] - bw * 0.41, h[1] + bw * 0.41]) post(u); B([h[0], h[2] - 0.03], [h[1], h[2] - 0.03], 0.1, w1 - 0.01);
      const a = v0 + bw, b = h[2] - 0.08; if (b - a > 0.4) { if (pattern === 'x' || pattern === 'curve') { B([h[0], a], [h[1], b], 0.11, w1 - 0.02); B([h[0], b], [h[1], a], 0.11, w1 - 0.025); } else if (pattern === 'stud' || pattern === 'herring') { const n = 2; for (let i = 1; i <= n; i++) { const u = h[0] + ((h[1] - h[0]) * i) / (n + 1); post(u, a, b, 0.1); } } } }
    // the spans between openings
    const edges = [u0 + bw, ...hs.flatMap((h) => [h[0] - bw * 0.82, h[1] + bw * 0.82]), u1 - bw], mid = v0 + (v1 - v0) * 0.46;
    for (let i = 0; i + 1 < edges.length; i += 2) {
      const a = edges[i], b = edges[i + 1], L = b - a, lo = v0 + bw, hi = (u) => T(u) - (top ? 0.02 : bw); if (L < 0.28) continue;
      if (pattern === 'herring') { const n = Math.max(1, Math.round(L / 0.42)); for (let k = 0; k < n; k++) { const x0 = a + (L * k) / n, x1 = a + (L * (k + 1)) / n, f = k % 2 ? [x1, x0] : [x0, x1]; const h = Math.min(hi(f[0]), hi(f[1])); if (h - lo > 0.4) B([f[0], lo], [f[1], h], 0.1, w1 - 0.02); } if (!top) B([a, mid], [b, mid], 0.1, w1 - 0.005); continue; }
      if (pattern === 'stud') { const n = Math.max(1, Math.round(L / 0.5)); for (let k = 1; k < n; k++) post(a + (L * k) / n, lo, hi(a + (L * k) / n), 0.12); continue; }
      const n = Math.max(1, Math.round(L / 1.15)); for (let k = 1; k < n; k++) post(a + (L * k) / n, lo, hi(a + (L * k) / n), 0.13);
      if (!top) B([a, mid], [b, mid], 0.12, w1 - 0.018);
      for (let k = 0; k < n; k++) { const x0 = a + (L * k) / n, x1 = a + (L * (k + 1)) / n; if (x1 - x0 < 0.5) continue; const flip = i === 0 ? k % 2 === 0 : k % 2 === 1, p = flip ? x0 : x1, q = flip ? x1 : x0;
        if (pattern === 'curve') { const N = full ? 5 : 2; for (const [y0, y1] of [[lo, mid], [top ? mid : v1 - bw, mid]]) { if (top && hi(q) < y0) continue; for (let m = 0; m < N; m++) { const s = (t) => [p + (q - p) * t * 0.85, y0 + (y1 - y0) * (1 - Math.cos(t * Math.PI * 0.5))]; B(s(m / N), s((m + 1) / N + 0.03), 0.11, w1 - 0.022); } } }
        else { const y1 = Math.min(hi(p), hi(q)); if (y1 - lo > 0.6) B([p, top ? lo : mid], [q, top ? Math.min(y1, lo + (x1 - x0) * 1.3) : lo], 0.12, w1 - 0.022); if (!top && pattern === 'x') B([p, mid], [q, v1 - bw], 0.12, w1 - 0.024); } }
    }
  }
  function quoins(F, u, side, v0, v1) { for (let y = v0, i = 0; y < v1 - 0.12; y += 0.31, i++) { const L = i % 2 ? 0.42 : 0.27; g.use(M.stone, tint(S.trim, R.in(0.9, 1.1)), { seed: R() }).box(F, side > 0 ? u - L : u, side > 0 ? u : u + L, y + 0.008, Math.min(v1, y + 0.3), 0, 0.035, { chamfer: full ? 0.015 : 0 }); } }

  // ------------------------------------------------------------ roofs
  /** one slope, a b = eaves left to right seen from outside, c d = ridge right to left. Courses are real steps. */
  function roofPatch(a, b, c, d, { mat, col, thick = 0.07, sag = 0, course = mat === M.pantile ? 0.36 : 0.27, segs = sag ? 7 : 1 } = {}) {
    const slope = len(sub(d, a)), rows = full ? Math.max(1, Math.round(slope / course)) : 1, n = norm(cross(sub(b, a), sub(d, a))), lip = full ? (mat === M.pantile ? 0.045 : 0.028) : 0; if (!full) segs = sag ? 4 : 1;
    const P = (s, t, k = 0) => { const p = mix(mix(a, b, s), mix(d, c, s), t); p[1] -= sag * Math.sin(Math.PI * s) * t; return add(p, n, k); };
    const W0 = len(sub(b, a)), W1 = len(sub(c, d)); g.use(mat, col, { seed: R() });
    for (let j = 0; j < rows; j++) for (let i = 0; i < segs; i++) {
      const t0 = j / rows, t1 = (j + 1) / rows, s0 = i / segs, s1 = (i + 1) / segs, u = (s, t) => (s - 0.5) * (W0 + (W1 - W0) * t);
      g.poly([P(s0, t0, lip + thick), P(s1, t0, lip + thick), P(s1, t1, thick), P(s0, t1, thick)], [[u(s0, t0), t0 * slope], [u(s1, t0), t0 * slope], [u(s1, t1), t1 * slope], [u(s0, t1), t1 * slope]], null, [255, 255, full ? 215 : 235, full ? 215 : 235]);
      if (full) g.poly([P(s0, t0, j ? thick : 0), P(s1, t0, j ? thick : 0), P(s1, t0, lip + thick), P(s0, t0, lip + thick)], [[u(s0, t0), t0 * slope], [u(s1, t0), t0 * slope], [u(s1, t0), t0 * slope + 0.03], [u(s0, t0), t0 * slope + 0.03]], null, [150, 150, 190, 190]);
    }
    if (!full) g.quad(P(0, 0, 0), P(1, 0, 0), P(1, 0, thick), P(0, 0, thick));
    g.use(M.boards, tint(S.beam, 1.1), { ao: 0.45 }); g.quad(P(1, 0), P(0, 0), P(0, 1), P(1, 1)); // the underside
    return P;
  }
  /** A gable roof. Ridge along 'x' or 'z' over the rectangle; overhangs; returns helpers for what sits on it. */
  function gableRoof(b, y0, y1, o) {
    const X = o.axis === 'x', cx = (b.x0 + b.x1) / 2, cz = (b.z0 + b.z1) / 2 + (o.shift || 0), eave = o.eave ?? 0.35, verge = o.verge ?? 0.28, sag = o.sag ?? 0.1;
    const half = X ? (b.z1 - b.z0) / 2 : (b.x1 - b.x0) / 2, k = (y1 - y0) / half, drop = eave * k, mat = o.mat, col = S.roof;
    const L0 = (X ? b.x0 : b.z0) - (o.vergeA ?? verge), L1 = (X ? b.x1 : b.z1) + (o.vergeB ?? verge), p = (along, side, y) => (X ? [along, y, cz + side] : [cx + side, y, along]);
    // seen from outside: for a ridge along x the front slope runs left to right with x
    const slopes = X ? [[p(L0, half + eave, y0 - drop), p(L1, half + eave, y0 - drop), p(L1, 0, y1), p(L0, 0, y1)], [p(L1, -half - eave, y0 - drop), p(L0, -half - eave, y0 - drop), p(L0, 0, y1), p(L1, 0, y1)]]
      : [[p(L1, half + eave, y0 - drop), p(L0, half + eave, y0 - drop), p(L0, 0, y1), p(L1, 0, y1)], [p(L0, -half - eave, y0 - drop), p(L1, -half - eave, y0 - drop), p(L1, 0, y1), p(L0, 0, y1)]];
    slopes.forEach((s) => roofPatch(...s, { mat, col, sag }));
    const ry = (t) => y1 + 0.07 - sag * Math.sin(Math.PI * t); // ridge tiles
    const N = full ? Math.round((L1 - L0) / 0.42) : 4; for (let i = 0; i < N; i++) { const a = i / N, c = (i + 1) / N; g.use(mat === M.slate ? M.lead : M.clay, mat === M.slate ? LEADC : tint(col, R.in(0.85, 1.15)), { seed: R() }); g.rod(p(L0 + (L1 - L0) * a, 0, ry(a) - 0.02), p(L0 + (L1 - L0) * c + 0.03, 0, ry(c) - 0.02), 0.115, 0.1, 8, false); }
    if (o.barge !== false) for (const [at, dir] of [[L0, -1], [L1, 1]]) { // barge boards down the verge
      const n = X ? [dir, 0, 0] : [0, 0, dir], t = cross([0, 1, 0], n), F = plane(p(at, 0, 0), t, n), e = half + eave; g.use(M.paint, o.bargeCol || S.paint, { wear: 0.8, seed: R() });
      for (const s of [-1, 1]) g.beam(F, s < 0 ? [-e, y0 - drop - 0.02] : [0, y1 - 0.02], s < 0 ? [0, y1 - 0.02] : [e, y0 - drop - 0.02], 0.2, -0.03, 0.035, CH);
      if (o.finial !== false) { g.use(mat === M.slate ? M.lead : M.clay, mat === M.slate ? LEADC : col).lathe(p(at - dir * 0.08, 0, y1 + 0.1), [[0.06, 0], [0.04, 0.12], [0.085, 0.2], [0.07, 0.27], [0.015, 0.42], [0.004, 0.5]], 8); }
    }
    // exposed rafter feet and gutters
    for (const s of [1, -1]) { const e = half + eave; if (full && o.rafters !== false) { const m = Math.round((L1 - L0) / 0.5); g.use(M.beam, S.beam, { ao: 0.6 }); for (let i = 0; i <= m; i++) { const x = L0 + 0.12 + ((L1 - L0 - 0.24) * i) / m, A = p(x, s * (half - 0.02), y0 - 0.06), B = p(x, s * (e - 0.04), y0 - drop + 0.02 * k - 0.04); g.rod(A, B, 0.05, 0.05, 4, true); } }
      g.use(M.iron, IRON); const A = p(L0 + 0.02, s * (e + 0.05), y0 - drop + 0.02), B = p(L1 - 0.02, s * (e + 0.05), y0 - drop + 0.02); g.rod(A, B, 0.06, 0.06, full ? 7 : 4, true); }
    return { top: (along, side) => p(along, side, y1 - Math.abs(side) * k), k, half, p, X, eaveY: y0 - drop, eave };
  }
  function chimney(x, z, y0, y1, o = {}) {
    const w = o.w ?? 0.75, d = o.d ?? 0.55, mat = o.mat ?? M.brick, col = o.col ?? '#8a5440'; g.use(mat, col, { seed: R() }); const F = [plane([x - w / 2, 0, z + d / 2], [1, 0, 0], [0, 0, 1]), plane([x + w / 2, 0, z + d / 2], [0, 0, -1], [1, 0, 0]), plane([x + w / 2, 0, z - d / 2], [-1, 0, 0], [0, 0, -1]), plane([x - w / 2, 0, z - d / 2], [0, 0, 1], [-1, 0, 0])];
    F.forEach((f, i) => { const L = i % 2 ? d : w; g.quad(f.at(0, y0), f.at(L, y0), f.at(L, y1), f.at(0, y1), i, 0); });
    for (const [h0, h1, e] of [[y1 - 0.5, y1 - 0.42, 0.04], [y1 - 0.14, y1 - 0.06, 0.05], [y1 - 0.06, y1 + 0.02, 0.1]]) { g.use(h0 > y1 - 0.1 ? M.stone : mat, h0 > y1 - 0.1 ? S.trim : col); g.box(plane([x, 0, z], [1, 0, 0], [0, 0, 1]), -w / 2 - e, w / 2 + e, h0, h1, -d / 2 - e, d / 2 + e, { skip: '', chamfer: 0 }); }
    const n = o.pots ?? 2; for (let i = 0; i < n; i++) { const px = x + (n > 1 ? (i / (n - 1) - 0.5) * (w - 0.3) : 0), h = R.in(0.42, 0.62); g.use(M.clay, tint('#b4684a', R.in(0.8, 1.1)), { seed: R() }).lathe([px, y1 + 0.02, z], [[0.13, 0], [0.1, 0.06], [0.095, h - 0.1], [0.125, h - 0.06], [0.125, h], [0.09, h], [0.08, h - 0.2]], full ? 9 : 5); }
  }
  /** a gabled dormer on a slope. side: which way it looks (a plane's n), u along the eaves */
  function dormer(F, u, v0, w, h, depth, o = {}) {
    const G = shift(F, u, v0, 0), gh = w * 0.62, hw = w / 2, wh = [-hw + 0.17, hw - 0.17, 0.14, h - 0.08], wm = o.wall ?? M.boards, wc = o.col ?? S.beam;
    g.use(wm, wc, { seed: R() }); g.wall(G, [[[-hw, -0.15], [hw, -0.15], [hw, h], [-hw, h]], [[-hw, h], [hw, h], [0, h + gh]]], [wh]);
    for (const s of [-1, 1]) { const E = [G.at(s * hw, -0.15, 0), G.at(s * hw, h, 0), G.at(s * hw, h, -depth), G.at(s * hw, -0.15, -depth)]; g.use(wm === M.boards ? M.lead : wm, wm === M.boards ? LEADC : wc); if (s > 0) g.quad(E[0], E[3], E[2], E[1]); else g.quad(E[3], E[0], E[1], E[2]); }
    window_(G, { u0: wh[0], u1: wh[1], v0: wh[2], v1: wh[3], style: 'casement', dark: 0.25 });
    const e = 0.14, ov = 0.2, D = depth + gh * 0.8, k = gh / hw, yE = h - e * k; const q = (x, y, z) => G.at(x, y, z);
    roofPatch(q(hw + e, yE, ov), q(hw + e, yE, -D), q(0, h + gh, -D), q(0, h + gh, ov), { mat: spec.roof.mat, col: S.roof, thick: 0.05 }); roofPatch(q(-hw - e, yE, -D), q(-hw - e, yE, ov), q(0, h + gh, ov), q(0, h + gh, -D), { mat: spec.roof.mat, col: S.roof, thick: 0.05 });
    g.use(M.paint, S.paint, { wear: 0.8 }); g.beam(G, [-hw - e, yE], [0, h + gh], 0.13, ov - 0.02, ov + 0.03, CH); g.beam(G, [0, h + gh], [hw + e, yE], 0.13, ov - 0.02, ov + 0.03, CH);
    g.use(M.lead, LEADC, { ao: 0.9 }).box(G, -hw - 0.1, hw + 0.1, -0.12, 0.0, -0.1, 0.16);
  }
  function parapetGable(F, hw, y0, y1, kind, col, mat) { // the shaped gable that stands in front of the roof
    const H = y1 - y0, pieces = [], coping = [], t = 0.36; let win = [];
    if (kind === 'step') { const n = 5, sh = (H - 0.2) / n; for (let i = 0; i < n; i++) { const a = hw * (1 - i / n) - 0.02, v = y0 + i * sh, top = i === n - 1 ? y1 : v + sh; pieces.push([[-a, v], [a, v], [a, top], [-a, top]]); const b = hw * (1 - (i + 1) / n); coping.push(i === n - 1 ? [-a - 0.06, a + 0.06, top] : [-a - 0.06, -b + 0.04, top], i === n - 1 ? null : [b - 0.04, a + 0.06, top]); } }
    else { // bell / neck: a curve up to a neck with a little pediment
      const neck = kind === 'neck' ? hw * 0.2 : hw * 0.48, N = full ? 12 : 6, hc = H * (kind === 'neck' ? 0.74 : 0.62), wAt = (s) => hw + (neck - hw) * (kind === 'neck' ? 0.82 * s + 0.18 * s * s : 1 - (1 - s) ** 2.2); let p = wAt(0);
      for (let i = 0; i < N; i++) { const b = wAt((i + 1) / N), v0 = y0 + (hc * i) / N, v1 = y0 + (hc * (i + 1)) / N; pieces.push([[-p, v0], [p, v0], [b, v1], [-b, v1]]); for (const s of [-1, 1]) { g.use(M.stone, S.trim, { seed: 0.3 }); g.beam(F, [s * p, v0], [s * b, v1], 0.14, -t - 0.04, 0.06, 0); } p = b; }
      pieces.push([[-neck, y0 + hc], [neck, y0 + hc], [neck, y1], [-neck, y1]]); coping.push([-neck - 0.14, neck + 0.14, y1]);
      g.use(M.stone, S.trim); g.beam(F, [-neck - 0.1, y1 + 0.05], [0, y1 + 0.32], 0.1, -t, 0.1, 0); g.beam(F, [0, y1 + 0.32], [neck + 0.1, y1 + 0.05], 0.1, -t, 0.1, 0); g.use(mat, col); g.poly([F.at(-neck, y1 + 0.02, 0.02), F.at(neck, y1 + 0.02, 0.02), F.at(0, y1 + 0.3, 0.02)], [[-neck, y1], [neck, y1], [0, y1 + 0.3]], F.n);
      if (kind === 'bell' && full) for (const s of [-1, 1]) { g.use(M.stone, S.trim); let a0 = null; for (let i = 0; i <= 16; i++) { const a = i * 0.55, r = 0.27 * (1 - i / 20), q = [s * (hw - 0.34 + Math.cos(a) * r), y0 + 0.4 + Math.sin(a) * r]; if (a0) g.beam(F, a0, q, 0.07, 0, 0.07, 0); a0 = q; } }
    }
    const lw = 0.33, lv = [y0 + 0.5, y0 + 1.85]; win = [[-lw, lw, lv[0], lv[1]]]; g.use(mat, col); g.wall(F, pieces, win); // back face
    const B = plane(F.at(0, 0, -t), F.t.map((k) => -k), F.n.map((k) => -k)); g.wall(B, pieces, []);
    for (const pc of pieces) { const r = [pc[1], pc[2]], l = [pc[3], pc[0]]; for (const [a, b] of [r, l]) g.quad(F.at(a[0], a[1], 0), F.at(a[0], a[1], -t), F.at(b[0], b[1], -t), F.at(b[0], b[1], 0)); }
    for (const c of coping) if (c) { g.use(M.stone, tint(S.trim, R.in(0.92, 1.08)), { seed: R() }).box(F, c[0], c[1], c[2], c[2] + 0.1, -t - 0.06, 0.08, { skip: '', chamfer: 0 }); }
    g.use(M.stone, S.trim).lathe(F.at(0, y1 + (kind === 'step' ? 0.1 : 0.32), -t / 2), [[0.13, 0], [0.13, 0.08], [0.06, 0.13], [0.05, 0.2], [0.14, 0.32], [0.12, 0.44], [0.03, 0.56], [0.005, 0.68]], full ? 10 : 6);
    // the loft door with its hoist beam
    reveal(F, ...win[0], 0.15, M.stone, S.trim); g.use(M.boards, S.paint, { seed: R() }).quad(F.at(-lw, lv[0], -0.15), F.at(lw, lv[0], -0.15), F.at(lw, lv[1], -0.15), F.at(-lw, lv[1], -0.15)); g.use(M.stone, S.trim); g.box(F, -lw - 0.12, -lw, lv[0] - 0.05, lv[1] + 0.12, 0, 0.04, { chamfer: CH }); g.box(F, lw, lw + 0.12, lv[0] - 0.05, lv[1] + 0.12, 0, 0.04, { chamfer: CH }); g.box(F, -lw, lw, lv[1], lv[1] + 0.12, 0, 0.04, { chamfer: CH }); g.box(F, -lw - 0.16, lw + 0.16, lv[0] - 0.12, lv[0], 0, 0.1, { chamfer: CH });
    g.use(M.beam, S.beam).box(F, -0.08, 0.08, lv[1] + 0.2, lv[1] + 0.38, 0, 0.95, { chamfer: 0.02 }); g.use(M.iron, IRON).rod(F.at(0, lv[1] + 0.22, 0.85), F.at(0, lv[1] - 0.75, 0.85), 0.009, 0.009, 4, false);
  }
  function turret(t) {
    const N = t.sides ?? 8, ph = Math.PI / N, at = (r, i, y) => { const a = ph + (i / N) * Math.PI * 2; return [t.x + Math.sin(a) * r, y, t.z + Math.cos(a) * r]; }; const r = t.r / Math.cos(Math.PI / N);
    let y = t.y0 ?? 0;
    for (const [fi, f] of t.floors.entries()) {
      const R0 = r * (f.k ?? 1);
      for (let i = 0; i < N; i++) { const a = at(R0, i - 1, 0), b = at(R0, i, 0), T = norm(sub(b, a)), n = cross(T, [0, 1, 0]), F = plane(add(mix(a, b, 0.5), [0, y, 0]), T, n), w = len(sub(b, a)), mat = WALL[f.wall], col = f.col; if (t.only && !t.only(n)) continue;
        const ww = f.win?.[0] ?? 0, hole = ww && (f.every || (i + fi) % 2 === 0) ? [-ww / 2, ww / 2, f.win[1], f.win[1] + f.win[2]] : null; g.use(mat, col, { seed: (i + 1) / 20 }).wall(F, [[[-w / 2, 0], [w / 2, 0], [w / 2, f.h], [-w / 2, f.h]]], hole ? [hole] : [], { cutsV: [0.5, f.h - 0.6], ao: (u, v) => (v > f.h - 0.1 ? 0.6 : v < 0.1 ? 0.72 : 1), uv: [i * w, y] });
        if (hole) window_(F, { u0: hole[0], u1: hole[1], v0: hole[2], v1: hole[3], arch: f.arch, style: f.style || 'sash', wallMat: mat, wallCol: col, dark: 0.05 });
        if (f.wall === 'timber') { g.use(M.beam, S.beam, { seed: R() }); g.box(F, -w / 2 - 0.03, w / 2 + 0.03, 0, 0.16, 0, 0.07, { chamfer: CH }); g.box(F, -w / 2 - 0.03, w / 2 + 0.03, f.h - 0.16, f.h, 0, 0.07, { chamfer: CH }); g.box(F, -w / 2 - 0.03, -w / 2 + 0.06, 0.16, f.h - 0.16, 0, 0.06); g.box(F, w / 2 - 0.06, w / 2 + 0.03, 0.16, f.h - 0.16, 0, 0.06); }
        else if (f.band !== false) g.use(M.stone, S.trim, { seed: R() }).box(F, -w / 2 - 0.05, w / 2 + 0.05, f.h - 0.16, f.h, 0, 0.1, { chamfer: 0.025 }); }
      y += f.h;
    }
    const e = r * 1.16, sl = t.cone, rows = full ? Math.round(sl / 0.3) : 2, c0 = [t.x, 0, t.z]; const prof = (s) => (e * (1 - s)) * (1 + 0.13 * (1 - s) ** 3); // a slight kick at the eaves
    for (let j = 0; j < rows; j++) for (let i = 0; i < N; i++) { const s0 = j / rows, s1 = (j + 1) / rows, y0 = y + s0 * t.cone - (j ? 0 : 0.0), y1 = y + s1 * t.cone, l = full ? 0.03 : 0; g.use(t.mat ?? spec.roof.mat, t.col || S.roof, { seed: i / 20 }); const r0 = prof(s0), r1 = Math.max(0.02, prof(s1)), A = at(r0 + l, i - 1, y0), B = at(r0 + l, i, y0), C = at(r1, i, y1), D = at(r1, i - 1, y1), wa = len(sub(B, A)), wb = len(sub(C, D)), sv = s0 * Math.hypot(t.cone, e), sw = s1 * Math.hypot(t.cone, e); g.poly([A, B, C, D], [[-wa / 2, sv], [wa / 2, sv], [wb / 2, sw], [-wb / 2, sw]], null, [255, 255, 215, 215]); if (full && j) g.poly([at(r0, i - 1, y0), at(r0, i, y0), B, A], [[0, sv], [wa, sv], [wa, sv + 0.03], [0, sv + 0.03]], null, [150, 150, 190, 190]); if (!j) { g.use(M.boards, S.beam, { ao: 0.4 }).poly([at(r0 + l, i, y0), at(r0 + l, i - 1, y0), at(r * 0.95, i - 1, y0 + 0.02), at(r * 0.95, i, y0 + 0.02)], [[0, 0], [1, 0], [1, 0.3], [0, 0.3]]); } }
    const tip = add(c0, [0, y + t.cone - 0.12, 0]); g.use(M.lead, LEADC).lathe(tip, [[0.1, 0], [0.05, 0.1], [0.11, 0.22], [0.1, 0.32], [0.03, 0.45], [0.012, 0.5], [0.012, 1.2]], 8); g.use(M.brass, BRASS); const V = plane(add(tip, [0, 1.05, 0]), norm([0.8, 0, 0.6]), norm([-0.6, 0, 0.8])); g.box(V, -0.28, 0.42, -0.015, 0.015, -0.012, 0.012, { skip: '' }); g.poly([V.at(0.38, -0.09, 0), V.at(0.62, 0, 0), V.at(0.38, 0.09, 0)], [[0, 0], [1, 0], [0, 1]]); g.poly([V.at(0.38, 0.09, 0), V.at(0.62, 0, 0), V.at(0.38, -0.09, 0)], [[0, 0], [1, 0], [0, 1]]); g.box(V, -0.36, -0.12, -0.11, 0.11, -0.006, 0.006, { skip: '' });
  }

  // ------------------------------------------------------------ the body of the house
  const body = (b, floors, roof) => {
    let y = 0; const planes = (q) => ({ front: [plane([(q.x0 + q.x1) / 2, 0, q.z1], [1, 0, 0], [0, 0, 1]), (q.x1 - q.x0) / 2], right: [plane([q.x1, 0, (q.z0 + q.z1) / 2], [0, 0, -1], [1, 0, 0]), (q.z1 - q.z0) / 2], back: [plane([(q.x0 + q.x1) / 2, 0, q.z0], [-1, 0, 0], [0, 0, -1]), (q.x1 - q.x0) / 2], left: [plane([q.x0, 0, (q.z0 + q.z1) / 2], [0, 0, 1], [-1, 0, 0]), (q.z1 - q.z0) / 2] });
    let q = { ...b };
    for (const [i, f] of floors.entries()) {
      const j = f.jetty || 0, next = floors[i + 1]; if (j) { const was = { ...q }; q = { x0: q.x0 - (f.jettySides ? j : 0), x1: q.x1 + (f.jettySides ? j : 0), z0: q.z0, z1: q.z1 + j }; g.use(M.boards, tint(S.beam, 0.9), { ao: 0.4 }); g.quad([q.x0, y, q.z0], [q.x1, y, q.z0], [q.x1, y, q.z1], [q.x0, y, q.z1]); // the soffit, with joist ends
        g.use(M.beam, S.beam); const W = q.x1 - q.x0, n = Math.round(W / 0.45), F = plane([q.x0, y, was.z1], [1, 0, 0], [0, 0, 1]); if (full) for (let k = 0; k <= n; k++) { const x = 0.1 + ((W - 0.2) * k) / n; g.box(F, x - 0.06, x + 0.06, -0.15, 0.0, -0.1, j + 0.05, { chamfer: CH }); } for (const x of [was.x0 - q.x0 + 0.14, W - (was.x0 - q.x0) - 0.14]) { const E = plane([q.x0 + x, y, was.z1], [0, 0, 1], [-1, 0, 0]); g.beam(E, [0.02, -0.62], [j + 0.02, -0.1], 0.13, -0.07, 0.07, CH); } }
      const pl = planes(q), mat = WALL[f.wall], col = f.col;
      for (const side of ['front', 'right', 'back', 'left']) {
        const [F0, hw] = pl[side], F = shift(F0, 0, y, 0), list = f[side] || [], holes = [], later = []; const M0 = { wallMat: mat, wallCol: col };
        if (f.hide?.includes(side)) continue;
        for (const o of list) {
          if (o.shop) { const s = o.shop, u0 = Math.max(-hw + 0.05, s.u0), u1 = Math.min(hw - 0.05, s.u1); holes.push([u0, u1, 0, s.v1]); later.push(() => shopfront(F, { ...s, u0, u1 })); continue; }
          if (o.door) { const d = o.door, h = [d.u - d.w / 2, d.u + d.w / 2, d.v ?? 0, (d.v ?? 0) + d.h]; holes.push(h); later.push(() => door(F, { ...d, ...M0, u0: h[0], u1: h[1], v0: h[2], v1: h[3] })); continue; }
          if (o.lantern) { later.push(() => lantern(F, o.lantern.u, o.lantern.v, o.lantern)); continue; }
          if (o.balcony) { later.push(() => balcony(F, o.balcony.u, o.balcony.v, o.balcony.w)); continue; }
          if (o.flue) { later.push(() => { g.use(mat, col).box(F, o.flue.u - o.flue.w / 2, o.flue.u + o.flue.w / 2, 0, f.h, 0, 0.22, { chamfer: 0 }); }); continue; }
          const us = o.at || Array.from({ length: o.n }, (_, k) => ((k + 0.5) / o.n - 0.5) * 2 * hw * (o.spread ?? 0.86));
          for (const u of us) { const h = [u - o.w / 2, u + o.w / 2, o.sill, o.sill + o.h]; holes.push(h); later.push(() => window_(F, { ...o, ...M0, u0: h[0], u1: h[1], v0: h[2], v1: h[3] })); if (o.lit && at(F.at(u, o.sill), 4) < o.lit) light(F.at(u, o.sill + o.h * 0.55, 0.45), '#ffb45a', 4.2, 5.5); }
        }
        const over = next?.jetty && side === 'front'; g.use(mat, col, { seed: (i * 4 + side.length) / 40 });
        g.wall(F, [[[-hw, 0], [hw, 0], [hw, f.h], [-hw, f.h]]], holes, { cutsV: [0.45, f.h - 0.5], ao: (u, v) => (v > f.h - 0.05 ? (i === floors.length - 1 || over ? 0.55 : 0.85) : v < 0.05 ? (i ? 0.9 : 0.6) : 1), uv: [side.length * 3.1, y] });
        if (f.wall === 'timber') frame(F, -hw, hw, 0, f.h, holes, f.pattern || 'brace');
        else { if (f.quoins) { quoins(F, -hw, -1, i ? 0 : 0.5, f.h); quoins(F, hw, 1, i ? 0 : 0.5, f.h); } if (f.band !== false && i < floors.length) g.use(M.stone, S.trim, { seed: R() }).box(F, -hw - 0.06, hw + 0.06, f.h - 0.13, f.h, 0, 0.075, { chamfer: full ? 0.02 : 0 }); }
        if (!i) { const gaps = list.filter((o) => o.door || o.shop).map((o) => (o.shop ? [o.shop.u0 - 0.02, o.shop.u1 + 0.02] : [o.door.u - o.door.w / 2 - 0.16, o.door.u + o.door.w / 2 + 0.16])).sort((a, c) => a[0] - c[0]); let u = -hw - 0.08; for (const [a, c] of [...gaps, [hw + 0.08, 0]]) { if (a > u + 0.05) g.use(M.ashlar, tint(S.trim, 0.82), { seed: R(), ao: 0.85 }).box(F, u, a, 0, 0.42, 0, 0.09, { chamfer: CH * 2 }); u = c; } }
        for (const fn of later) fn();
        if (full && f.ties && side !== 'back') for (const s of [-1, 0, 1]) { const p = s * hw * 0.62; g.use(M.iron, IRON).box(F, p - 0.016, p + 0.016, f.h - 0.62, f.h - 0.2, 0, 0.03); }
      }
      y += f.h;
    }
    if (!roof) return { y, q };
    // gables in the plane of the walls, then the roof
    const X = roof.axis === 'x', y1 = y + roof.h, half = X ? (q.z1 - q.z0) / 2 : (q.x1 - q.x0) / 2, pl = planes(q), slope = (u) => roof.h * (1 - Math.abs(u) / half) - 0.1;
    for (const side of X ? ['left', 'right'] : ['front', 'back']) {
      const [F0] = pl[side], F = shift(F0, 0, y, 0), top = floors[floors.length - 1], gw = roof.gable || top.wall, gc = roof.gableCol || top.col, w = roof.gwin, holes = [], shaped = side === 'front' && roof.shaped;
      if (shaped) { parapetGable(F, half + 0.06, 0, roof.h + (roof.rise ?? 0.8), roof.shaped, gc, WALL[gw]); g.use(M.stone, S.trim).box(F, -half - 0.18, half + 0.18, -0.12, 0.06, 0, 0.2, { chamfer: 0.04 }); continue; }
      if (w) holes.push([-w[0] / 2, w[0] / 2, w[1], w[1] + w[2]]);
      g.use(WALL[gw], gc, { seed: 0.5 }).wall(F, [[[-half, 0], [half, 0], [0, roof.h]]], holes, { cutsV: [0.5], ao: (u, v) => (slope(u) - v < 0.25 ? 0.6 : 1), uv: [1, y] });
      if (gw === 'timber') frame(F, -half, half, 0, roof.h, holes, roof.pattern || 'stud', slope);
      if (w) window_(F, { u0: holes[0][0], u1: holes[0][1], v0: holes[0][2], v1: holes[0][3], style: gw === 'timber' ? 'casement' : undefined, dark: 0.1, wallMat: WALL[gw], wallCol: gc });
      if (roof.coped) { g.use(M.stone, S.trim); const r = 0.3; for (const s of [-1, 1]) { const n = full ? 7 : 1; for (let k = 0; k < n; k++) { const a = k / n, b = (k + 1) / n - (full ? 0.008 : 0), P = (t) => [s * (half + 0.1) * (1 - t), roof.h * t + 0.12 + 0.05]; g.use(M.stone, tint(S.trim, R.in(0.9, 1.1)), { seed: R() }); s < 0 ? g.beam(F, P(a), P(b), r * 0.75, -0.3, 0.07, CH) : g.beam(F, P(b), P(a), r * 0.75, -0.3, 0.07, CH); } g.box(F, s * (half + 0.02) - 0.2, s * (half + 0.02) + 0.2, -0.3, 0.12, -0.3, 0.14, { chamfer: 0.03, skip: '' }); } }
    }
    const rf = gableRoof(q, y, y1, { ...roof, mat: roof.mat, ...(roof.shaped ? { vergeB: -0.3, barge: false } : {}), ...(roof.coped ? { verge: -0.25, barge: false } : {}) });
    for (const d of roof.dormers || []) { const s = d.side === 'back' || d.side === 'left' ? -1 : 1, [F0] = pl[X ? (s > 0 ? 'front' : 'back') : s > 0 ? 'right' : 'left'], v = y + (d.v ?? 0.8), inset = -((v - y) / rf.k) + 0.15; dormer(shift(F0, 0, 0, inset), d.u, v, d.w ?? 1.15, d.h ?? 1.15, ((d.h ?? 1.15) + 0.2) / rf.k, d); }
    for (const c of roof.chimneys || []) chimney(c.x, c.z, y, c.top, c);
    for (const p of roof.pipes || [[1, 1], [-1, 1]]) { // down pipes at the corners
      const x = X ? (p[0] > 0 ? q.x1 - 0.16 : q.x0 + 0.16) : p[0] * (half + 0.09) + (q.x0 + q.x1) / 2, z = X ? (p[1] > 0 ? q.z1 + 0.09 : q.z0 - 0.09) : p[1] > 0 ? q.z1 - 0.2 : q.z0 + 0.2, e = X ? [x, rf.eaveY, p[1] > 0 ? q.z1 + rf.eave : q.z0 - rf.eave] : [(q.x0 + q.x1) / 2 + p[0] * (half + rf.eave), rf.eaveY, z];
      g.use(M.iron, IRON); g.rod(e, [x, rf.eaveY - 0.55, z], 0.045, 0.045, 6, false); g.rod([x, rf.eaveY - 0.5, z], [b.x1 < x ? b.x1 + 0.09 : b.x0 > x ? b.x0 - 0.09 : x, 0.1, z], 0.045, 0.045, 6, false); if (full) for (let k = 1; k < 6; k++) { const yy = (rf.eaveY * k) / 6; g.lathe([x, yy, z], [[0.058, 0], [0.058, 0.05]], 6); } }
    return { y, q, rf };
  };
  const main = body(spec.box, spec.floors, spec.roof);
  for (const t of spec.turrets || []) turret(t);
  if (spec.gallery) { // the open gallery of the cafe: posts, deck, balusters, under the roof's long eaves
    const G = spec.gallery, b = spec.box, z0 = b.z1, z1 = G.z, n = G.bays, w = b.x1 - b.x0, F = plane([b.x0, 0, z1], [1, 0, 0], [0, 0, 1]); g.use(M.boards, tint(S.beam, 1.3), { ao: 0.8 }).box(plane([b.x0, G.y, z0], [1, 0, 0], [0, 0, 1]), 0, w, -0.12, 0, 0, z1 - z0, { skip: '' });
    for (let i = 0; i <= n; i++) { const x = 0.12 + ((w - 0.24) * i) / n; g.use(M.stone, S.trim).box(F, x - 0.2, x + 0.2, 0, 0.35, -0.34, 0.06, { chamfer: 0.03, skip: '' }); g.use(M.beam, S.beam, { seed: R() }).box(F, x - 0.11, x + 0.11, 0.35, G.top, -0.25, -0.03, { chamfer: 0.02, skip: '' }); for (const s of [-1, 1]) if ((i || s > 0) && (i < n || s < 0)) for (const y of [G.y - 0.2, G.top - 0.12]) g.beam(F, s > 0 ? [x + 0.08, y - 0.75] : [x - 0.72, y], s > 0 ? [x + 0.72, y] : [x - 0.08, y - 0.75], 0.11, -0.2, -0.08, CH); }
    g.use(M.beam, S.beam); for (const y of [G.y - 0.2, G.top - 0.12, G.y + 0.95]) g.box(F, 0, w, y - (y > G.y + 0.5 && y < G.top - 0.5 ? 0.04 : 0.1), y + (y > G.y + 0.5 && y < G.top - 0.5 ? 0.04 : 0.1), -0.24, -0.04, { chamfer: CH, skip: '' });
    const N = Math.round(w / (full ? 0.17 : 0.5)); for (let i = 0; i < N; i++) { const x = ((i + 0.5) / N) * w; g.use(M.beam, tint(S.beam, R.in(0.9, 1.2)), { seed: R() }); if (full) g.lathe([b.x0 + x, G.y + 0.02, z1 - 0.14], [[0.03, 0], [0.03, 0.15], [0.045, 0.3], [0.025, 0.55], [0.035, 0.75], [0.03, 0.92]], 5); else g.box(F, x - 0.03, x + 0.03, G.y, G.y + 0.95, -0.17, -0.11, { skip: '' }); }
    for (const [x, w2] of G.flowers || []) { const P = shift(F, 0, 0, -0.02); g.use(M.boards, S.paint).box(P, x - w2 / 2, x + w2 / 2, G.y + 0.72, G.y + 0.95, 0, 0.22, { chamfer: CH }); leaves(P, x - w2 / 2, x + w2 / 2, G.y + 0.9, 0.13, ['#3f6a35', '#55803f', '#2f5530', '#e0588e', '#f29ac6'], full ? 130 : 24, 0.2); leaves(P, x - w2 / 2, x + w2 / 2, G.y + 0.45, 0.25, ['#3f6a35', '#55803f', '#2f5530'], full ? 90 : 12, 0.4); }
    for (let i = 0; i < n; i++) { const c = [b.x0 + ((i + 0.5) / n) * w, G.y - 0.55, (z0 + z1) / 2 + 0.2]; g.use(M.iron, IRON).rod(add(c, [0, 0.42, 0]), add(c, [0, 0.14, 0]), 0.01, 0.01, 4, false); g.lathe(add(c, [0, 0.12, 0]), [[0.15, 0], [0.04, 0.12], [0.01, 0.16]], 6); g.use(M.glow, '#ffc37a', { wear: 0.6 }).lathe(add(c, [0, -0.15, 0]), [[0.07, 0], [0.12, 0.27]], 6); light(c, '#ffc37a', 12, 7.5); } }
  void main;
  return { ...g.done(), lights, signs, tris: g.ni / 3 };
}
