// SIGN marks drawn to canvas in eight styles, and framed BILLBOARD art.
import * as THREE from 'three';
import { PHONE, SCENERY, smaller } from '../core/phone.js';
import { newcomerOf as postOf } from '../people/vrmCast.js';
import { recast } from '../people/recast.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const DISPLAY = '"Didot", "Cochin", "Baskerville", Georgia, serif';
const SERIF = '"Cochin", "Baskerville", Georgia, serif';
const SCRIPT = '"Snell Roundhand", "Savoye LET", "Zapfino", cursive';
const NEON_CAPS = '"Futura", "Avenir Next Condensed", "Gill Sans", sans-serif';
const GOTHIC = '"Luminari", "Cochin", Georgia, serif';
const CHALK = '"Chalkboard SE", "Chalkduster", "Marker Felt", cursive';
const MARQUEE = '"Bodoni 72", "Didot", "Rockwell", Georgia, serif';

let seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

// Split into at most `max` lines so that the lettering can be as large as possible.
function layout(g, text, font, boxW, boxH, max) {
  const words = text.split(/\s+/);
  let best = null;
  for (let lines = 1; lines <= Math.min(max, words.length); lines++) {
    const target = text.length / lines;
    const out = [];
    let cur = '';
    for (let i = 0; i < words.length; i++) {
      const next = cur ? `${cur} ${words[i]}` : words[i];
      if (cur && out.length < lines - 1 && next.length > target + words[i].length / 2) { out.push(cur); cur = words[i]; } else cur = next;
    }
    out.push(cur);
    g.font = font(100);
    const widest = Math.max(...out.map((l) => g.measureText(l).width));
    const px = Math.min((boxW / widest) * 100, boxH / (out.length * 1.12));
    if (!best || px > best.px * 1.08) best = { lines: out, px };
  }
  return best;
}

function writeBlock(g, W, H, text, sub, { font, subFont, paint, subPaint, maxLines = 3, padX = 0.08, padY = 0.1 }) {
  const boxW = W * (1 - padX * 2), boxH = H * (1 - padY * 2);
  const subH = sub ? boxH * 0.27 : 0;
  const m = layout(g, text, font, boxW, boxH - subH, maxLines);
  const total = m.lines.length * m.px * 1.1 + subH;
  let y = H / 2 - total / 2 + m.px * 0.55;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.font = font(m.px);
  for (const l of m.lines) {
    paint(g, l, W / 2, y, m.px);
    y += m.px * 1.1;
  }
  if (sub) {
    g.font = subFont(100);
    const px = Math.min((boxW / g.measureText(sub).width) * 100, subH * 0.78);
    g.font = subFont(px);
    subPaint(g, sub, W / 2, y - m.px * 0.55 + subH * 0.55, px);
  }
}

const rounded = (g, x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, Math.min(r, w / 2, h / 2)); };

function goldFill(g, y, px) {
  const gr = g.createLinearGradient(0, y - px / 2, 0, y + px / 2);
  gr.addColorStop(0, '#fff3cf');
  gr.addColorStop(0.45, '#f0c56a');
  gr.addColorStop(0.55, '#b9822f');
  gr.addColorStop(1, '#ffe2a0');
  return gr;
}

function star(g, x, y, r) {
  g.beginPath();
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2, k = i % 2 ? r * 0.3 : r;
    g.lineTo(x + Math.cos(a) * k, y + Math.sin(a) * k);
  }
  g.closePath();
  g.fill();
}

const STYLES = {
  gold(g, W, H, text, sub) {
    const u = Math.min(W, H);
    const bg = g.createRadialGradient(W / 2, H * 0.4, 0, W / 2, H / 2, Math.max(W, H) * 0.65);
    bg.addColorStop(0, '#4a2368');
    bg.addColorStop(1, '#1b0b2e');
    g.fillStyle = bg;
    g.fillRect(0, 0, W, H);
    g.strokeStyle = goldFill(g, H / 2, H);
    g.lineWidth = u * 0.055;
    rounded(g, u * 0.035, u * 0.035, W - u * 0.07, H - u * 0.07, u * 0.16);
    g.stroke();
    g.lineWidth = Math.max(1.5, u * 0.012);
    rounded(g, u * 0.11, u * 0.11, W - u * 0.22, H - u * 0.22, u * 0.09);
    g.stroke();
    g.fillStyle = '#f0c56a';
    for (const [x, y] of [[u * 0.11, u * 0.11], [W - u * 0.11, u * 0.11], [u * 0.11, H - u * 0.11], [W - u * 0.11, H - u * 0.11]]) star(g, x, y, u * 0.07);
    writeBlock(g, W, H, text, sub, {
      font: (p) => `600 ${p}px ${DISPLAY}`,
      subFont: (p) => `italic ${p}px ${SERIF}`,
      paint: (c, s, x, y, px) => {
        c.shadowColor = 'rgba(0,0,0,0.65)'; c.shadowBlur = px * 0.08; c.shadowOffsetY = px * 0.05;
        c.fillStyle = goldFill(c, y, px); c.fillText(s, x, y);
        c.shadowColor = 'transparent'; c.shadowOffsetY = 0;
      },
      subPaint: (c, s, x, y) => { c.fillStyle = '#f6e6d2'; c.fillText(s, x, y); },
      padX: 0.09, padY: 0.13,
    });
  },

  neon_pink(g, W, H, text, sub) { neon(g, W, H, text, sub, '#ff2e9e', '#7be9ff'); },
  neon_cyan(g, W, H, text, sub) { neon(g, W, H, text, sub, '#22d8ff', '#ff6fc0'); },

  wood(g, W, H, text, sub) {
    const u = Math.min(W, H);
    g.fillStyle = '#4a2c1e';
    g.fillRect(0, 0, W, H);
    const planks = Math.max(2, Math.round((H / W) * 7) + 1);
    for (let i = 0; i < planks; i++) {
      const y = (i * H) / planks;
      g.fillStyle = `rgba(${rnd() > 0.5 ? '255,190,120' : '0,0,0'},${0.05 + rnd() * 0.1})`;
      g.fillRect(0, y, W, H / planks);
      g.fillStyle = 'rgba(10,4,2,0.7)';
      g.fillRect(0, y, W, Math.max(2, u * 0.012));
    }
    g.strokeStyle = 'rgba(20,8,4,0.35)';
    g.lineWidth = 1;
    for (let i = 0; i < 160; i++) {
      const x = rnd() * W, y = rnd() * H, len = 20 + rnd() * W * 0.2;
      g.beginPath();
      g.moveTo(x, y);
      g.bezierCurveTo(x + len / 3, y + 3, x + (len * 2) / 3, y - 3, x + len, y);
      g.stroke();
    }
    g.strokeStyle = '#c8964a';
    g.lineWidth = u * 0.045;
    rounded(g, u * 0.045, u * 0.045, W - u * 0.09, H - u * 0.09, u * 0.12);
    g.stroke();
    writeBlock(g, W, H, text, sub, {
      font: (p) => `bold ${p}px ${SERIF}`,
      subFont: (p) => `italic ${p}px ${SERIF}`,
      paint: (c, s, x, y, px) => {
        c.lineWidth = px * 0.1; c.strokeStyle = '#2a120a'; c.lineJoin = 'round'; c.strokeText(s, x, y);
        c.fillStyle = '#ffe9bd'; c.fillText(s, x, y);
      },
      subPaint: (c, s, x, y) => { c.fillStyle = '#ffd9a0'; c.fillText(s, x, y); },
      padY: 0.14,
    });
  },

  marquee(g, W, H, text, sub) {
    const u = Math.min(W, H);
    const bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#8e1250');
    bg.addColorStop(0.5, '#c41f6d');
    bg.addColorStop(1, '#6d0c41');
    g.fillStyle = bg;
    g.fillRect(0, 0, W, H);
    g.strokeStyle = '#f0c56a';
    g.lineWidth = u * 0.03;
    g.strokeRect(u * 0.13, u * 0.13, W - u * 0.26, H - u * 0.26);
    const r = u * 0.032, inset = u * 0.065;
    const bulb = (x, y) => {
      const gr = g.createRadialGradient(x, y, 0, x, y, r * 2);
      gr.addColorStop(0, '#ffffff');
      gr.addColorStop(0.45, '#ffe29a');
      gr.addColorStop(1, 'rgba(255,180,60,0)');
      g.fillStyle = gr;
      g.beginPath();
      g.arc(x, y, r * 2, 0, 7);
      g.fill();
    };
    const nx = Math.max(3, Math.round((W - inset * 2) / (r * 4.2))), ny = Math.max(2, Math.round((H - inset * 2) / (r * 4.2)));
    for (let i = 0; i <= nx; i++) { const x = inset + ((W - inset * 2) * i) / nx; bulb(x, inset); bulb(x, H - inset); }
    for (let j = 1; j < ny; j++) { const y = inset + ((H - inset * 2) * j) / ny; bulb(inset, y); bulb(W - inset, y); }
    writeBlock(g, W, H, text, sub, {
      font: (p) => `bold ${p}px ${MARQUEE}`,
      subFont: (p) => `italic ${p}px ${SERIF}`,
      paint: (c, s, x, y, px) => {
        c.shadowColor = '#ff9ccf'; c.shadowBlur = px * 0.22;
        c.lineWidth = px * 0.08; c.strokeStyle = '#4a0428'; c.lineJoin = 'round'; c.strokeText(s, x, y);
        c.fillStyle = '#fff4d8'; c.fillText(s, x, y);
        c.shadowBlur = 0;
      },
      subPaint: (c, s, x, y) => { c.fillStyle = '#ffe3ac'; c.fillText(s, x, y); },
      padX: 0.12, padY: 0.18,
    });
  },

  banner(g, W, H, text, sub) {
    const u = Math.min(W, H);
    const tail = Math.min(H * 0.14, W * 0.35);
    g.beginPath();
    g.moveTo(0, 0); g.lineTo(W, 0); g.lineTo(W, H - tail); g.lineTo(W / 2, H); g.lineTo(0, H - tail);
    g.closePath();
    const bg = g.createLinearGradient(0, 0, W, 0);
    bg.addColorStop(0, '#2c0f48');
    bg.addColorStop(0.3, '#5a2584');
    bg.addColorStop(0.55, '#3b1560');
    bg.addColorStop(0.8, '#5a2584');
    bg.addColorStop(1, '#2c0f48');
    g.fillStyle = bg;
    g.fill();
    g.strokeStyle = '#e6b455';
    g.lineWidth = u * 0.06;
    g.stroke();
    g.fillStyle = '#f0c56a';
    star(g, W / 2, H - tail * 0.95, u * 0.08);
    const tall = H > W * 1.4;
    writeBlock(g, W, H - tail * (tall ? 1.4 : 0.8), text, sub, {
      font: (p) => `600 ${p}px ${DISPLAY}`,
      subFont: (p) => `italic ${p}px ${SERIF}`,
      paint: (c, s, x, y, px) => { c.fillStyle = goldFill(c, y, px); c.fillText(s, x, y); },
      subPaint: (c, s, x, y) => { c.fillStyle = '#f6e6d2'; c.fillText(s, x, y); },
      maxLines: tall ? 6 : 2, padX: 0.13, padY: 0.12,
    });
  },

  gothic(g, W, H, text, sub) {
    const u = Math.min(W, H);
    const bg = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, W * 0.6);
    bg.addColorStop(0, '#2b1d3d');
    bg.addColorStop(1, '#0c0712');
    g.fillStyle = bg;
    g.fillRect(0, 0, W, H);
    for (let i = 0; i < 700; i++) {
      g.fillStyle = `rgba(180,150,220,${rnd() * 0.07})`;
      g.fillRect(rnd() * W, rnd() * H, 2 + rnd() * 4, 1 + rnd() * 3);
    }
    g.strokeStyle = '#a98adc';
    g.lineWidth = u * 0.025;
    const k = u * 0.18, m = u * 0.05;
    g.beginPath();
    g.moveTo(m + k, m);
    g.lineTo(W / 2 - k, m); g.quadraticCurveTo(W / 2, m + k * 0.35, W / 2 + k, m);
    g.lineTo(W - m - k, m); g.quadraticCurveTo(W - m - k, m + k, W - m, m + k);
    g.lineTo(W - m, H - m - k); g.quadraticCurveTo(W - m - k, H - m - k, W - m - k, H - m);
    g.lineTo(m + k, H - m); g.quadraticCurveTo(m + k, H - m - k, m, H - m - k);
    g.lineTo(m, m + k); g.quadraticCurveTo(m + k, m + k, m + k, m);
    g.stroke();
    writeBlock(g, W, H, text, sub, {
      font: (p) => `${p}px ${GOTHIC}`,
      subFont: (p) => `italic ${p}px ${SERIF}`,
      paint: (c, s, x, y, px) => {
        c.shadowColor = '#9d5cff'; c.shadowBlur = px * 0.3;
        c.fillStyle = '#efe2ff'; c.fillText(s, x, y);
        c.shadowBlur = 0;
      },
      subPaint: (c, s, x, y) => { c.fillStyle = '#e6b455'; c.fillText(s, x, y); },
      padX: 0.09, padY: 0.14,
    });
  },

  chalk(g, W, H, text, sub) {
    const u = Math.min(W, H);
    g.fillStyle = '#6b4430';
    g.fillRect(0, 0, W, H);
    g.fillStyle = '#1d2226';
    g.fillRect(u * 0.08, u * 0.08, W - u * 0.16, H - u * 0.16);
    for (let i = 0; i < 260; i++) {
      g.fillStyle = `rgba(255,255,255,${rnd() * 0.05})`;
      g.fillRect(rnd() * W, rnd() * H, 6 + rnd() * 30, 1 + rnd() * 2);
    }
    writeBlock(g, W, H, text, sub, {
      font: (p) => `${p}px ${CHALK}`,
      subFont: (p) => `${p}px ${CHALK}`,
      paint: (c, s, x, y) => { c.fillStyle = '#f4f1e8'; c.fillText(s, x, y); },
      subPaint: (c, s, x, y) => { c.fillStyle = '#ffb8d8'; c.fillText(s, x, y); },
      padX: 0.09, padY: 0.16, maxLines: 4,
    });
  },
};

function neon(g, W, H, text, sub, color, accent) {
  const u = Math.min(W, H);
  const bg = g.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#1a0a2c');
  bg.addColorStop(1, '#0a0414');
  g.fillStyle = bg;
  g.fillRect(0, 0, W, H);
  const tube = (c, draw, col, width, core) => {
    c.shadowColor = col;
    c.strokeStyle = col;
    c.lineJoin = c.lineCap = 'round';
    for (const [blur, w] of [[u * 0.16, width], [u * 0.06, width]]) {
      c.shadowBlur = blur;
      c.lineWidth = w;
      draw();
    }
    c.shadowBlur = 0;
    c.strokeStyle = core;
    c.lineWidth = width * 0.34;
    draw();
  };
  tube(g, () => { rounded(g, u * 0.09, u * 0.09, W - u * 0.18, H - u * 0.18, u * 0.2); g.stroke(); }, accent, u * 0.028, '#ffffff');
  const caps = text === text.toUpperCase();
  writeBlock(g, W, H, text, sub, {
    font: (p) => (caps ? `600 ${p}px ${NEON_CAPS}` : `bold ${p}px ${SCRIPT}`),
    subFont: (p) => `600 ${p}px ${NEON_CAPS}`,
    paint: (c, s, x, y, px) => {
      c.shadowColor = color;
      c.fillStyle = color;
      for (const blur of [px * 0.45, px * 0.16]) { c.shadowBlur = blur; c.fillText(s, x, y); }
      c.shadowBlur = 0;
      c.lineWidth = Math.max(1, px * 0.022);
      c.strokeStyle = '#fff2fa';
      c.strokeText(s, x, y);
    },
    subPaint: (c, s, x, y, px) => {
      c.shadowColor = accent; c.shadowBlur = px * 0.4; c.fillStyle = accent; c.fillText(s, x, y);
      c.shadowBlur = 0; c.fillStyle = 'rgba(255,255,255,0.7)'; c.fillText(s, x, y);
    },
    padX: 0.1, padY: caps ? 0.17 : 0.1,
  });
}

// brightness: values above 1 push lettering into the bloom
const GLOW = { gold: 0.95, neon_pink: 1.7, neon_cyan: 1.6, wood: 0.8, marquee: 1.2, banner: 0.85, gothic: 1.05, chalk: 0.75 };

function canvasFor(w, h) {
  const ppm = Math.max(48, Math.min(230, 1280 / w, 900 / h));
  const c = document.createElement('canvas');
  c.width = Math.max(64, Math.round(w * ppm));
  c.height = Math.max(32, Math.round(h * ppm));
  return c;
}

function toTexture(c) {
  const t = new THREE.CanvasTexture(smaller(c, 768));
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

// a readable face on both sides of the board
function doubleFace(w, h, gap) {
  const front = new THREE.PlaneGeometry(w, h).translate(0, 0, gap);
  const back = new THREE.PlaneGeometry(w, h).rotateY(Math.PI).translate(0, 0, -gap);
  return mergeGeometries([front, back]);
}

let ctxRef = null;

// All signs are painted into a few shared pictures and drawn as one mesh a picture (they were one texture, one
// material and one draw call each). A sign further off than it can be read folds up in the vertex shader.
const PAGE = { w: PHONE ? 2048 : 4096, h: PHONE ? 2048 : 4096, pad: 6 };
function packed(items) {
  const area = items.reduce((a, q) => a + (q.c.width + PAGE.pad * 2) * (q.c.height + PAGE.pad * 2), 0);
  const k = Math.min(1, Math.sqrt((PAGE.w * PAGE.h * (PHONE ? 0.8 : 1.6)) / area)); // at most this many pixels in all
  for (const q of items) { q.pw = Math.max(24, Math.round(q.c.width * k)); q.ph = Math.max(16, Math.round(q.c.height * k)); }
  const pages = []; let x = 0, y = 0, row = 0, page = null;
  for (const q of [...items].sort((a, b) => b.ph - a.ph)) {
    const w = q.pw + PAGE.pad * 2, h = q.ph + PAGE.pad * 2;
    if (!page || x + w > PAGE.w) { x = 0; y += row; row = 0; }
    if (!page || y + h > PAGE.h) { page = { list: [], h: 0 }; pages.push(page); x = y = 0; }
    q.x = x + PAGE.pad; q.y = y + PAGE.pad; x += w; row = Math.max(row, h); page.h = Math.max(page.h, y + h); page.list.push(q);
  }
  return pages;
}
function buildSigns(ctx, holder) {
  const painted = new Map(), W3 = new THREE.Vector3();
  const put = (pos, yaw, w, h, style, text, sub, gap = 0.08) => {
    const key = `${style}|${w.toFixed(2)}|${h.toFixed(2)}|${text}|${sub}`;
    let q = painted.get(key);
    if (!q) {
      const c = canvasFor(w, h);
      seed = 7 + text.length * 13;
      STYLES[style](c.getContext('2d'), c.width, c.height, recast(String(text)), sub);
      painted.set(key, q = { c: smaller(c, 768), glow: GLOW[style], at: [] });
    }
    q.at.push({ pos, yaw, w, h, gap, far: Math.min(260, 35 + Math.max(w, h * 2) * 22) });
  };
  const marks = ctx.world.marks('SIGN');
  for (const m of marks) put(m.pos, m.yaw, m.props.w || 3, m.props.h || 1, STYLES[m.props.style] ? m.props.style : 'gold', m.id, m.props.sub || '');
  // a generated shop writes its own name over the door where the land has not hung a sign there (gen/place.js)
  for (const s of ctx.buildings?.signs || []) if (!marks.some((m) => m.pos.distanceTo(s.pos) < 3.2)) put(s.pos, s.yaw, s.w, s.h, 'gold', s.text, '', 0.004);
  for (const page of packed([...painted.values()])) {
    const c = document.createElement('canvas'); c.width = PAGE.w; c.height = Math.min(PAGE.h, Math.ceil(page.h / 4) * 4);
    const g = c.getContext('2d'); g.imageSmoothingQuality = 'high';
    const pos = [], uv = [], col = [], at = [], idx = [];
    for (const q of page.list) {
      g.drawImage(q.c, q.x - 3, q.y - 3, q.pw + 6, q.ph + 6); // a rim of itself, for the smaller mip levels
      g.clearRect(q.x, q.y, q.pw, q.ph); g.drawImage(q.c, q.x, q.y, q.pw, q.ph);
      const u0 = q.x / c.width, u1 = (q.x + q.pw) / c.width, v0 = 1 - (q.y + q.ph) / c.height, v1 = 1 - q.y / c.height;
      for (const s of q.at) for (const f of [1, -1]) { // readable from both sides
        const b = pos.length / 3, cs = Math.cos(s.yaw), sn = Math.sin(s.yaw);
        for (const [x, y, u, v] of [[-1, -1, u0, v0], [1, -1, u1, v0], [1, 1, u1, v1], [-1, 1, u0, v1]]) { const lx = (x * f * s.w) / 2, lz = f * s.gap; W3.set(lx * cs + lz * sn, (y * s.h) / 2, lz * cs - lx * sn).add(s.pos); pos.push(W3.x, W3.y, W3.z); uv.push(u, v); col.push(q.glow, q.glow, q.glow); at.push(s.pos.x, s.pos.y, s.pos.z, s.far); }
        idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
      }
      q.c = null;
    }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const geo = new THREE.BufferGeometry();
    for (const [k, d, n] of [['position', pos, 3], ['uv', uv, 2], ['color', col, 3], ['aAt', at, 4]]) geo.setAttribute(k, new THREE.Float32BufferAttribute(d, n));
    geo.setIndex(idx);
    const mat = new THREE.MeshBasicMaterial({ name: 'sign_boards', map: t, vertexColors: true, alphaTest: 0.5 });
    mat.onBeforeCompile = (sh) => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aAt;').replace('#include <project_vertex>', '#include <project_vertex>\n\tif ( distance( aAt.xyz, cameraPosition ) > aAt.w ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );'); };
    mat.customProgramCacheKey = () => 'nk-signs';
    const mesh = new THREE.Mesh(geo, mat); mesh.name = 'signs_all'; mesh.matrixAutoUpdate = false; holder.add(mesh);
  }
}

function placeholder(id, w, h) {
  const c = canvasFor(w, h);
  const g = c.getContext('2d'), W = c.width, H = c.height;
  const hue = ([...id].reduce((a, ch) => a + ch.charCodeAt(0), 0) * 47) % 90;
  const bg = g.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, `hsl(${250 + hue * 0.6}, 55%, 22%)`);
  bg.addColorStop(0.7, `hsl(${300 + hue * 0.5}, 60%, 38%)`);
  bg.addColorStop(1, '#1b0b2e');
  g.fillStyle = bg;
  g.fillRect(0, 0, W, H);
  const u = Math.min(W, H);
  g.fillStyle = 'rgba(255,225,170,0.9)';
  g.beginPath();
  g.arc(W / 2, H * 0.34, u * 0.2, 0, 7);
  g.fill();
  g.fillStyle = `hsl(${250 + hue * 0.6}, 55%, 24%)`;
  g.beginPath();
  g.arc(W / 2 + u * 0.09, H * 0.34 - u * 0.05, u * 0.17, 0, 7);
  g.fill();
  g.fillStyle = '#ffe2a8';
  for (let i = 0; i < 36; i++) star(g, rnd() * W, rnd() * H * 0.62, u * (0.006 + rnd() * 0.014));
  const NAMES = {
    key_art: 'Nocturne', menu_board: 'A Menu with Nerve', poster_knight: 'Dame Solina', poster_roxy: 'Fenna Rask',
    poster_witch: 'Delyth Glynn', poster_pirate: 'Captain Nima', poster_princess: 'Princess Marcella',
    poster_valkyrie: 'Revna Harth',
    zone_court: 'The Gilded Court', zone_hexwood: 'Hexwood Carnival', zone_circuit: 'Velvet Circuit',
    zone_lagoon: 'Siren’s Lagoon', zone_revue: 'The Velvet Revue',
  };
  const title = recast(NAMES[id]) || id.replace(/^(poster|zone)_/, '').replace(/_/g, ' ').replace(/\b\w/g, (ch) => ch.toUpperCase());
  g.save();
  g.translate(0, H * 0.24);
  writeBlock(g, W, H, title, 'Nocturne · the violet hour', {
    font: (p) => `${p}px ${DISPLAY}`,
    subFont: (p) => `italic ${p}px ${SERIF}`,
    paint: (cx, s, x, y, px) => { cx.fillStyle = goldFill(cx, y, px); cx.fillText(s, x, y); },
    subPaint: (cx, s, x, y) => { cx.fillStyle = '#f6e6d2'; cx.fillText(s, x, y); },
    padY: 0.3,
  });
  g.restore();
  return toTexture(c);
}

// The six cast posters have the cast's former names painted into the artwork. Until the art is redrawn, a
// title cartouche with the current name is composited over that band when the poster loads.
// [small line, name, top, bottom] with top and bottom as fractions of the poster's height.
const RETITLE = {
  poster_knight: ['Dame', 'Solina Varrow', 0.066, 0.252],
  poster_roxy: ['', 'Fenna Rask', 0.074, 0.232],
  poster_witch: ['', 'Delyth Glynn', 0.082, 0.218],
  poster_pirate: ['Captain', 'Nima Corsen', 0.082, 0.222],
  poster_princess: ['Princess', 'Marcella Rosemere', 0.062, 0.212],
  poster_valkyrie: ['', 'Revna Harth', 0.1, 0.232],
};
function retitled(img, id) {
  let r = RETITLE[id];
  const her = r && postOf(id.slice(7)); // (the picture is still of the one who had the post before her)
  if (her) r = ['', her.name, r[2], r[3]];
  if (!r) return null;
  const c = document.createElement('canvas');
  c.width = img.width;
  c.height = img.height;
  const g = c.getContext('2d');
  g.drawImage(img, 0, 0);
  const W = c.width, H = c.height, x0 = W * 0.088, x1 = W * 0.912, y0 = H * r[2], y1 = H * r[3], rad = W * 0.02;
  const plate = (inset) => {
    g.beginPath();
    g.roundRect(x0 + inset, y0 + inset, x1 - x0 - inset * 2, y1 - y0 - inset * 2, Math.max(1, rad - inset));
  };
  const back = g.createLinearGradient(0, y0, 0, y1);
  back.addColorStop(0, '#24103c');
  back.addColorStop(1, '#3b1b5a');
  plate(0);
  g.fillStyle = back;
  g.fill();
  g.strokeStyle = '#e9c070';
  g.lineWidth = W * 0.006;
  plate(W * 0.004);
  g.stroke();
  g.lineWidth = W * 0.002;
  plate(W * 0.014);
  g.stroke();
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  const room = (x1 - x0) * 0.86, tall = y1 - y0;
  const small = r[0] ? tall * 0.2 : 0;
  let px = tall * (r[0] ? 0.5 : 0.62);
  const name = r[1].toUpperCase();
  g.font = `${px}px ${DISPLAY}`;
  const wide = g.measureText(name).width;
  if (wide > room) px *= room / wide;
  const cy = y0 + tall * (r[0] ? 0.62 : 0.52);
  if (r[0]) {
    g.font = `${small}px ${DISPLAY}`;
    g.fillStyle = '#f6e6d2';
    g.fillText(r[0].toUpperCase().split('').join(' '), W / 2, y0 + tall * 0.24);
  }
  g.font = `${px}px ${DISPLAY}`;
  g.fillStyle = goldFill(g, cy, px);
  g.fillText(name, W / 2, cy);
  return toTexture(c);
}

// crop to fill, like CSS background-size: cover
function cover(tex, w, h) {
  const img = tex.image;
  const a = img.width / img.height, b = w / h;
  if (a > b) { tex.repeat.set(b / a, 1); tex.offset.set((1 - b / a) / 2, 0); } else { tex.repeat.set(1, a / b); tex.offset.set(0, (1 - a / b) * 0.65); }
}

function buildBillboards(ctx, holder) {
  const marks = ctx.world.marks('BILLBOARD');
  if (!marks.length) return;
  const loader = new THREE.TextureLoader();
  const gold = [], dark = [], bulbs = [];
  const matrix = new THREE.Matrix4(), q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1);
  const bulbGeo = new THREE.SphereGeometry(0.045, 6, 4);
  for (const m of marks) {
    const w = m.props.w || 2, h = m.props.h || 3;
    q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), m.yaw);
    matrix.compose(m.pos, q, one);

    const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color().setScalar(0.98), map: placeholder(m.id, w, h) });
    const art = new THREE.Mesh(new THREE.PlaneGeometry(w, h).translate(0, 0, 0.09), mat);
    art.applyMatrix4(matrix);
    art.matrixAutoUpdate = false;
    art.updateMatrix();
    art.name = `billboard_${m.id}`;
    holder.add(art);
    loader.load(`assets/art/${m.id}.jpg`, (loaded) => {
      const tex = retitled(loaded.image, m.id) || loaded;
      tex.image = smaller(tex.image, SCENERY);
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = 8;
      cover(tex, w, h);
      mat.map.dispose();
      mat.map = tex;
      mat.needsUpdate = true;
    }, undefined, () => {});

    if (m.props.frame === false) continue;
    const t = Math.max(0.1, Math.min(0.28, Math.min(w, h) * 0.07));
    const bar = (list, bw, bh, bd, x, y, z) => list.push(new THREE.BoxGeometry(bw, bh, bd).translate(x, y, z).applyMatrix4(matrix));
    bar(dark, w + t * 1.6, h + t * 1.6, 0.1, 0, 0, 0.02);
    for (const s of [-1, 1]) {
      bar(gold, w + t * 2, t, 0.18, 0, s * (h / 2 + t / 2), 0.07);
      bar(gold, t, h, 0.18, s * (w / 2 + t / 2), 0, 0.07);
      bar(gold, w, t * 0.22, 0.12, 0, s * (h / 2 - t * 0.11), 0.07);
      bar(gold, t * 0.22, h, 0.12, s * (w / 2 - t * 0.11), 0, 0.07);
    }
    // crest and marquee bulbs
    gold.push(new THREE.CylinderGeometry(t * 1.1, t * 1.1, 0.14, 20).rotateX(Math.PI / 2).translate(0, h / 2 + t * 1.2, 0.07).applyMatrix4(matrix));
    const spacing = 0.34;
    const nx = Math.round((w + t) / spacing), ny = Math.round((h + t) / spacing);
    const put = (x, y) => bulbs.push(bulbGeo.clone().translate(x, y, 0.18).applyMatrix4(matrix));
    for (let i = 0; i <= nx; i++) for (const s of [-1, 1]) put(-(w + t) / 2 + ((w + t) * i) / nx, s * (h + t) / 2);
    for (let j = 1; j < ny; j++) for (const s of [-1, 1]) put(s * (w + t) / 2, -(h + t) / 2 + ((h + t) * j) / ny);
  }
  const add = (list, material) => {
    if (!list.length) return;
    const mesh = new THREE.Mesh(mergeGeometries(list), material);
    mesh.matrixAutoUpdate = false;
    holder.add(mesh);
  };
  add(gold, ctx.surfaces?.material('gold') || new THREE.MeshStandardMaterial({ color: 0xe6b455, metalness: 1, roughness: 0.25 }));
  add(dark, new THREE.MeshStandardMaterial({ color: 0x1c0d2c, roughness: 0.5 }));
  add(bulbs, ctx.surfaces?.material('bulb') || new THREE.MeshBasicMaterial({ color: 0xffd890 }));
}

export default {
  id: 'signs',
  async init(ctx) {
    ctxRef = ctx;
    const holder = new THREE.Group();
    holder.name = 'signs';
    ctx.scene.add(holder);
    try { await Promise.race([document.fonts?.ready, new Promise((r) => setTimeout(r, 1500))]); } catch { /* system fonts */ }
    buildSigns(ctx, holder);
    buildBillboards(ctx, holder);
  },
};
