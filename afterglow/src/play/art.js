// Procedural canvas illustrations for menu items, prizes and wearables.

const PALETTES = [
  ['#ff4fb4', '#ffd1ea'], ['#e6b455', '#fff0c8'], ['#a566e0', '#e5ccff'],
  ['#2fc4c9', '#c9f7f4'], ['#d6203f', '#ffb3bd'], ['#ff9a3c', '#ffe0b8'],
];

function hash(s) {
  let n = 0;
  for (const c of String(s)) n = (n * 31 + c.charCodeAt(0)) >>> 0;
  return n;
}

// order matters: first match wins
const KINDS = [
  ['balloon', /balloon/], ['glowstick', /glow|wand/], ['lantern', /lantern/],
  ['plush', /plush|doll|mini (solina|fenna|delyth|nima|marci)|(solina|fenna|delyth|nima|marci) mini|duck|bear/],
  ['crown', /crown|tiara/], ['hat', /hat|tricorn/], ['goggles', /goggle|glasses/],
  ['noodles', /noodle|aioli|ramen/], ['fries', /fries/], ['crepe', /cr[eê]pe|blin/],
  ['macaron', /macaron/], ['cupcake', /puff|cupcake/], ['sorbet', /sorbet|float|cloud|ice/],
  ['cake', /cake|tart|slice/], ['apple', /apple(?!.*sparkl)/], ['pretzel', /pretzel/],
  ['choc', /chocolate(?!.*coin)|toffee|caramel/], ['coin', /coin|token/], ['cookie', /biscuit|shortbread|cookie/],
  ['nuts', /nuts|almonds/], ['skewer', /skewer|cucumber(?!.*cool)/], ['candy', /candy|candied|sour|violets|peel(?!.*spritz)|popping|strap/],
  ['mug', /cocoa|latte|toddy|hot|blackcurrant|spiced|bergamot|tea(?!.*cold)/],
  ['flute', /sparkling|toast|cider|champagne/], ['drink', /fizz|lemonade|cup|spritz|cooler|soda|citrus|brew|oil|barley|tea/],
  ['perfume', /perfume|overture|intermission|taxi|scent/], ['pin', /pin|stud|button|badge/],
  ['ribbon', /ribbon|bow|clip/], ['map', /map|chart/], ['book', /passport|programme|cover/],
  ['card', /card|stub|pass|slip|ticket|fortune/], ['glove', /gauntlet|glove/], ['pearl', /pearl|glass(?!es)|gem/],
  ['telescope', /telescope/], ['pen', /pen/], ['star', /star|charm|trophy|medal/], ['heart', /heart|kiss/],
  ['umbrella', /umbrella/], ['tube', /tube|poster/], ['comb', /comb/],
];

export function kindOf(item) {
  const s = `${item.id || ''} ${item.name || ''}`.toLowerCase().replace(/_/g, ' ');
  for (const [k, re] of KINDS) if (re.test(s)) return k;
  return 'generic';
}

export const isDrink = (item) => ['mug', 'drink', 'flute'].includes(kindOf(item));

function circle(g, x, y, r, fill) { g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fillStyle = fill; g.fill(); }
function poly(g, pts, fill) {
  g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fillStyle = fill; g.fill();
}
function rrect(g, x, y, w, hh, r, fill) { g.beginPath(); g.roundRect(x, y, w, hh, r); g.fillStyle = fill; g.fill(); }
export function heartPath(g, x, y, s) {
  g.beginPath();
  g.moveTo(x, y + s * 0.75);
  g.bezierCurveTo(x - s * 1.3, y - s * 0.1, x - s * 0.65, y - s * 0.95, x, y - s * 0.3);
  g.bezierCurveTo(x + s * 0.65, y - s * 0.95, x + s * 1.3, y - s * 0.1, x, y + s * 0.75);
  g.closePath();
}
export function starPath(g, x, y, r, inner = 0.45, n = 5) {
  g.beginPath();
  for (let i = 0; i < n * 2; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / n;
    const rr = i % 2 ? r * inner : r;
    g[i ? 'lineTo' : 'moveTo'](x + Math.cos(a) * rr, y + Math.sin(a) * rr);
  }
  g.closePath();
}
function steam(g) {
  g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 2.5; g.lineCap = 'round';
  for (const x of [40, 50, 60]) {
    g.beginPath(); g.moveTo(x, 32); g.bezierCurveTo(x - 7, 25, x + 7, 19, x, 10); g.stroke();
  }
}

// Draws into a 100x100 box. `level` (0..1) is how full a drink is.
const DRAW = {
  mug(g, c, c2, level) {
    steam(g);
    g.strokeStyle = c; g.lineWidth = 7; g.beginPath(); g.arc(73, 60, 13, -1.4, 1.4); g.stroke();
    rrect(g, 24, 38, 50, 48, [4, 4, 18, 18], c);
    g.fillStyle = '#4a2418'; g.beginPath(); g.ellipse(49, 40, 23, 6, 0, 0, 7); g.fill();
    g.fillStyle = c2; g.beginPath(); g.ellipse(49, 40, 18 * level, 4 * level, 0, 0, 7); g.fill();
    heartPath(g, 49, 62, 9); g.fillStyle = c2; g.fill();
  },
  drink(g, c, c2, level) {
    g.strokeStyle = '#fff'; g.lineWidth = 4; g.beginPath(); g.moveTo(52, 50); g.lineTo(66, 8); g.stroke();
    poly(g, [[27, 28], [73, 28], [64, 90], [36, 90]], 'rgba(255,255,255,.22)');
    const top = 86 - 50 * level;
    const w = (y) => 14 + ((y - 28) / 62) * -0 + (90 - y) * 0.14;
    poly(g, [[50 - w(top), top], [50 + w(top), top], [62, 87], [38, 87]], c);
    for (let i = 0; i < 7; i++) if (88 - i * 7 > top) circle(g, 42 + ((i * 13) % 18), 83 - i * 7, 2, c2);
    circle(g, 73, 29, 11, '#ffd24a'); circle(g, 73, 29, 7, '#fff2b0');
  },
  flute(g, c, c2, level) {
    poly(g, [[34, 10], [66, 10], [58, 58], [50, 64], [42, 58]], 'rgba(255,255,255,.22)');
    const top = 58 - 40 * level;
    poly(g, [[36 + (top - 10) * 0.16, top], [64 - (top - 10) * 0.16, top], [57, 57], [50, 62], [43, 57]], c);
    rrect(g, 48, 62, 4, 24, 2, '#fff'); rrect(g, 34, 85, 32, 6, 3, '#fff');
    for (let i = 0; i < 6; i++) if (52 - i * 8 > top) circle(g, 46 + ((i * 5) % 9), 52 - i * 8, 1.8, c2);
  },
  crepe(g, c, c2) {
    poly(g, [[20, 30], [80, 30], [52, 92]], '#f0b65e');
    poly(g, [[24, 30], [58, 30], [48, 80]], '#ffd58a');
    for (let i = 0; i < 4; i++) circle(g, 30 + i * 13, 28, 10, c2);
    circle(g, 42, 22, 7, c); circle(g, 61, 21, 7, c); circle(g, 52, 16, 6, '#d6203f');
    poly(g, [[34, 62], [68, 55], [52, 92]], 'rgba(150,60,200,.85)');
  },
  cake(g, c, c2) {
    poly(g, [[14, 46], [86, 38], [86, 74], [14, 82]], '#f3c98b');
    poly(g, [[14, 46], [86, 38], [66, 24]], c2);
    poly(g, [[14, 60], [86, 52], [86, 60], [14, 68]], c);
    for (const x of [30, 52, 72]) circle(g, x, 42 - (x - 14) * 0.11, 4, c);
    circle(g, 62, 28, 8, '#d6203f'); circle(g, 59, 25, 2.5, '#fff');
  },
  macaron(g) {
    [['#ff9ac6', 72], ['#c9a2ff', 50], ['#ffe08a', 28]].forEach(([col, y]) => {
      rrect(g, 24, y - 12, 52, 12, 8, col); rrect(g, 28, y - 1, 44, 5, 2, '#fff4ea'); rrect(g, 24, y + 3, 52, 10, 8, col);
    });
  },
  cupcake(g, c, c2) {
    poly(g, [[28, 58], [72, 58], [64, 90], [36, 90]], c);
    g.strokeStyle = 'rgba(255,255,255,.4)'; for (let x = 36; x < 68; x += 8) { g.beginPath(); g.moveTo(x, 60); g.lineTo(x + (50 - x) * 0.15, 88); g.stroke(); }
    circle(g, 36, 54, 13, c2); circle(g, 64, 54, 13, c2); circle(g, 50, 48, 17, c2); circle(g, 50, 33, 12, c2);
    circle(g, 50, 21, 7, '#d6203f');
  },
  sorbet(g, c, c2) {
    circle(g, 38, 46, 17, c2); circle(g, 62, 46, 17, c); circle(g, 50, 30, 17, '#fff4ea');
    poly(g, [[22, 54], [78, 54], [62, 76], [38, 76]], '#cfd0e8'); rrect(g, 47, 75, 6, 12, 2, '#cfd0e8'); rrect(g, 34, 86, 32, 6, 3, '#cfd0e8');
  },
  apple(g, c) {
    rrect(g, 47, 4, 6, 40, 2, '#e8cfa0');
    circle(g, 40, 62, 24, '#c0182f'); circle(g, 60, 62, 24, '#d6203f'); circle(g, 38, 52, 7, 'rgba(255,255,255,.5)');
    g.strokeStyle = c; g.lineWidth = 5; g.beginPath(); g.moveTo(18, 70); g.bezierCurveTo(40, 52, 60, 88, 84, 60); g.stroke();
  },
  pretzel(g) {
    g.strokeStyle = '#b4702e'; g.lineWidth = 12; g.lineCap = 'round';
    g.beginPath(); g.moveTo(34, 72); g.bezierCurveTo(-4, 34, 40, 4, 50, 42); g.bezierCurveTo(60, 4, 104, 34, 66, 72); g.stroke();
    g.beginPath(); g.moveTo(34, 72); g.lineTo(60, 52); g.moveTo(66, 72); g.lineTo(40, 52); g.stroke();
    for (let i = 0; i < 12; i++) circle(g, 24 + ((i * 29) % 56), 30 + ((i * 17) % 40), 1.8, '#fff');
  },
  noodles(g, c, c2) {
    steam(g);
    g.strokeStyle = '#a9713c'; g.lineWidth = 4; g.beginPath(); g.moveTo(56, 52); g.lineTo(94, 14); g.moveTo(64, 54); g.lineTo(98, 24); g.stroke();
    g.fillStyle = '#b3342c'; g.beginPath(); g.ellipse(50, 52, 38, 9, 0, 0, 7); g.fill();
    g.strokeStyle = '#ffe08a'; g.lineWidth = 2.5; for (let i = 0; i < 9; i++) { g.beginPath(); g.moveTo(18 + i * 7, 54); g.bezierCurveTo(22 + i * 7, 42, 30 + i * 5, 62, 36 + i * 5, 48); g.stroke(); }
    g.fillStyle = c; g.beginPath(); g.moveTo(12, 53); g.bezierCurveTo(18, 96, 82, 96, 88, 53); g.bezierCurveTo(70, 65, 30, 65, 12, 53); g.fill();
    heartPath(g, 50, 74, 8); g.fillStyle = c2; g.fill();
    circle(g, 38, 50, 6, '#fff'); circle(g, 38, 50, 3, '#ffb020');
  },
  fries(g, c, c2) {
    for (let i = 0; i < 9; i++) { g.save(); g.translate(24 + i * 6.5, 56); g.rotate((i - 4) * 0.08); rrect(g, -3, -34 - (i % 3) * 5, 7, 40, 2, i % 2 ? '#ffd24a' : '#f2b02a'); g.restore(); }
    g.fillStyle = '#f4eee6'; g.beginPath(); g.moveTo(8, 52); g.lineTo(92, 52); g.lineTo(74, 86); g.lineTo(26, 86); g.closePath(); g.fill();
    rrect(g, 24, 64, 52, 6, 2, c); circle(g, 50, 77, 4, c2);
  },
  cookie(g, c, c2) {
    circle(g, 50, 52, 33, '#d99a52'); circle(g, 50, 52, 27, '#eab56a');
    starPath(g, 50, 52, 18, 0.35, 4); g.fillStyle = c; g.fill(); circle(g, 50, 52, 4, c2);
    for (let i = 0; i < 8; i++) circle(g, 50 + Math.cos(i * 0.8) * 23, 52 + Math.sin(i * 0.8) * 23, 2, '#fff4ea');
  },
  choc(g, c, c2) {
    g.save(); g.translate(50, 52); g.rotate(-0.25); rrect(g, -30, -34, 60, 68, 5, '#5a2c1c');
    for (let y = -30; y < 24; y += 22) for (let x = -26; x < 20; x += 28) rrect(g, x, y, 24, 18, 3, '#76402a');
    poly(g, [[-32, 6], [32, -2], [32, 36], [-32, 36]], c); heartPath(g, 0, 20, 8); g.fillStyle = c2; g.fill(); g.restore();
  },
  candy(g, c, c2) {
    for (const [x, y, col] of [[34, 40, c], [66, 58, c2], [40, 72, '#ffb020']]) {
      poly(g, [[x - 26, y - 9], [x - 10, y], [x - 26, y + 9]], col); poly(g, [[x + 26, y - 9], [x + 10, y], [x + 26, y + 9]], col);
      circle(g, x, y, 13, col); g.strokeStyle = 'rgba(255,255,255,.7)'; g.lineWidth = 2.5; g.beginPath(); g.arc(x, y, 7, 0, 4.4); g.stroke();
    }
  },
  nuts(g, c, c2) {
    for (let i = 0; i < 11; i++) { g.fillStyle = i % 2 ? '#c4803f' : '#a8652c'; g.beginPath(); g.ellipse(28 + ((i * 23) % 46), 26 + ((i * 11) % 22), 8, 11, i, 0, 7); g.fill(); }
    poly(g, [[20, 40], [80, 40], [50, 94]], c); poly(g, [[28, 50], [72, 50], [68, 58], [32, 58]], c2);
  },
  skewer(g) {
    g.strokeStyle = '#c99a62'; g.lineWidth = 4; g.beginPath(); g.moveTo(12, 90); g.lineTo(88, 12); g.stroke();
    for (const [x, y, col] of [[34, 68, '#ff8a4c'], [50, 51, '#ffa95a'], [66, 35, '#ff7440']]) { circle(g, x, y, 14, col); circle(g, x - 4, y - 4, 4, '#ffd2a0'); }
  },
  balloon(g, c, c2) {
    g.strokeStyle = '#ddd'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(50, 64); g.bezierCurveTo(40, 76, 62, 82, 50, 96); g.stroke();
    heartPath(g, 50, 38, 32); g.fillStyle = c; g.fill(); circle(g, 36, 30, 6, c2);
  },
  glowstick(g, c, c2) {
    g.save(); g.translate(50, 50); g.rotate(0.7); g.shadowColor = c; g.shadowBlur = 18; rrect(g, -6, -40, 12, 66, 6, c); rrect(g, -2, -36, 4, 58, 2, c2); g.shadowBlur = 0; rrect(g, -7, 22, 14, 18, 4, '#2b2036'); g.restore();
  },
  lantern(g) {
    g.shadowColor = '#ffb860'; g.shadowBlur = 22; g.fillStyle = '#ffcf6e'; g.beginPath(); g.ellipse(50, 52, 26, 30, 0, 0, 7); g.fill(); g.shadowBlur = 0;
    rrect(g, 36, 18, 28, 8, 3, '#6e1c2c'); rrect(g, 36, 78, 28, 8, 3, '#6e1c2c'); rrect(g, 48, 4, 4, 15, 2, '#e6b455');
    g.strokeStyle = '#d6762c'; g.lineWidth = 1.5; for (const w of [8, 18]) { g.beginPath(); g.ellipse(50, 52, w, 30, 0, 0, 7); g.stroke(); }
  },
  plush(g, c, c2) {
    circle(g, 50, 76, 18, c); circle(g, 33, 70, 7, '#ffd9c4'); circle(g, 67, 70, 7, '#ffd9c4');
    circle(g, 50, 40, 30, c); circle(g, 50, 45, 23, '#ffe3d0');
    poly(g, [[26, 40], [34, 20], [55, 18], [74, 30], [74, 42], [60, 30], [46, 36], [38, 30]], c);
    for (const x of [41, 59]) { circle(g, x, 47, 4.5, '#3b2a4a'); circle(g, x + 1.5, 45.5, 1.6, '#fff'); }
    circle(g, 34, 55, 4, 'rgba(255,100,140,.45)'); circle(g, 66, 55, 4, 'rgba(255,100,140,.45)');
    g.strokeStyle = '#a0405c'; g.lineWidth = 2; g.beginPath(); g.arc(50, 55, 5, 0.3, 2.8); g.stroke();
    heartPath(g, 50, 77, 6); g.fillStyle = c2; g.fill();
  },
  crown(g, c) {
    poly(g, [[18, 74], [14, 30], [34, 52], [50, 20], [66, 52], [86, 30], [82, 74]], '#e6b455'); rrect(g, 18, 72, 64, 10, 3, '#c8922f');
    for (const [x, y] of [[14, 28], [50, 18], [86, 28]]) circle(g, x, y, 6, c); circle(g, 50, 62, 7, '#d6203f'); circle(g, 32, 66, 4, '#2fc4c9'); circle(g, 68, 66, 4, '#2fc4c9');
  },
  hat(g) {
    g.fillStyle = '#42215c'; g.beginPath(); g.ellipse(50, 74, 42, 12, 0, 0, 7); g.fill();
    poly(g, [[28, 73], [48, 14], [62, 24], [58, 30], [72, 73]], '#4b1d6b');
    poly(g, [[31, 63], [69, 63], [72, 73], [28, 73]], '#e6b455'); starPath(g, 50, 68, 6); g.fillStyle = '#fff0c8'; g.fill();
  },
  goggles(g, c) {
    rrect(g, 4, 44, 92, 10, 4, '#2b2036');
    for (const x of [31, 69]) { circle(g, x, 50, 20, '#e6b455'); circle(g, x, 50, 15, c); circle(g, x - 5, 44, 5, 'rgba(255,255,255,.6)'); }
  },
  perfume(g, c, c2) {
    rrect(g, 42, 20, 16, 16, 3, '#e6b455'); circle(g, 50, 14, 8, '#e6b455'); rrect(g, 26, 36, 48, 52, 16, 'rgba(255,255,255,.25)');
    rrect(g, 30, 50, 40, 34, 12, c); heartPath(g, 50, 66, 9); g.fillStyle = c2; g.fill(); rrect(g, 34, 42, 5, 34, 3, 'rgba(255,255,255,.55)');
  },
  pin(g, c, c2) { circle(g, 50, 50, 34, '#e6b455'); circle(g, 50, 50, 28, c); starPath(g, 50, 50, 18); g.fillStyle = c2; g.fill(); circle(g, 38, 36, 5, 'rgba(255,255,255,.6)'); },
  ribbon(g, c, c2) {
    poly(g, [[50, 46], [34, 90], [44, 82], [52, 92]], c); poly(g, [[50, 46], [68, 88], [58, 82], [52, 90]], c);
    poly(g, [[50, 46], [12, 24], [10, 66]], c); poly(g, [[50, 46], [88, 24], [90, 66]], c); circle(g, 50, 46, 10, c2);
  },
  map(g) {
    poly(g, [[12, 24], [37, 16], [63, 26], [88, 18], [88, 78], [63, 86], [37, 76], [12, 84]], '#f0ddb4');
    g.strokeStyle = '#a07840'; g.beginPath(); g.moveTo(37, 16); g.lineTo(37, 76); g.moveTo(63, 26); g.lineTo(63, 86); g.stroke();
    g.setLineDash([5, 4]); g.strokeStyle = '#d6203f'; g.lineWidth = 2.5; g.beginPath(); g.moveTo(20, 70); g.bezierCurveTo(40, 30, 55, 80, 76, 38); g.stroke(); g.setLineDash([]); heartPath(g, 76, 36, 6); g.fillStyle = '#d6203f'; g.fill();
  },
  book(g, c, c2) { rrect(g, 24, 12, 54, 76, 5, c); rrect(g, 30, 12, 4, 76, 0, 'rgba(0,0,0,.25)'); starPath(g, 56, 46, 15, 0.4, 8); g.fillStyle = '#e6b455'; g.fill(); rrect(g, 44, 70, 26, 4, 2, c2); },
  card(g, c) { g.save(); g.translate(50, 50); g.rotate(-0.18); rrect(g, -36, -26, 72, 52, 5, '#f7ecd6'); g.strokeStyle = '#e6b455'; g.lineWidth = 2.5; g.strokeRect(-31, -21, 62, 42); heartPath(g, 0, 0, 12); g.fillStyle = c; g.fill(); g.restore(); },
  glove(g, c) {
    rrect(g, 32, 40, 36, 36, 14, '#f4eee6'); for (let i = 0; i < 4; i++) rrect(g, 32 + i * 9.2, 16 + (i === 0 || i === 3 ? 8 : 0), 8.5, 36, 5, '#f4eee6');
    rrect(g, 20, 46, 18, 10, 5, '#f4eee6'); rrect(g, 28, 72, 44, 18, 4, '#e6b455'); circle(g, 50, 81, 5, c);
  },
  pearl(g, c, c2) { const gr = g.createRadialGradient(40, 38, 4, 50, 50, 34); gr.addColorStop(0, '#fff'); gr.addColorStop(0.5, c2); gr.addColorStop(1, c); circle(g, 50, 50, 32, gr); circle(g, 38, 38, 7, 'rgba(255,255,255,.85)'); },
  telescope(g) { g.save(); g.translate(50, 50); g.rotate(-0.6); rrect(g, -40, -8, 30, 16, 2, '#8a5a2c'); rrect(g, -10, -11, 28, 22, 2, '#b4702e'); rrect(g, 18, -14, 24, 28, 2, '#8a5a2c'); for (const x of [-12, 16, 40]) rrect(g, x, -15, 4, 30, 1, '#e6b455'); g.restore(); },
  pen(g, c) { g.save(); g.translate(50, 50); g.rotate(0.75); rrect(g, -7, -42, 14, 56, 6, c); rrect(g, -8, 6, 16, 8, 1, '#e6b455'); poly(g, [[-7, 14], [7, 14], [0, 40]], '#e6b455'); g.restore(); },
  star(g, c, c2) { g.shadowColor = c; g.shadowBlur = 14; starPath(g, 50, 52, 38); g.fillStyle = '#ffcf5a'; g.fill(); g.shadowBlur = 0; starPath(g, 50, 52, 18); g.fillStyle = c2; g.fill(); },
  heart(g, c, c2) { g.shadowColor = c; g.shadowBlur = 16; heartPath(g, 50, 52, 34); g.fillStyle = c; g.fill(); g.shadowBlur = 0; circle(g, 36, 38, 6, c2); },
  umbrella(g, c) { g.strokeStyle = '#e6b455'; g.lineWidth = 4; g.beginPath(); g.moveTo(50, 40); g.lineTo(50, 82); g.arc(43, 82, 7, 0, 3.14); g.stroke(); g.fillStyle = c; g.beginPath(); g.arc(50, 50, 42, Math.PI, 0); for (let i = 0; i < 4; i++) g.arc(81.5 - i * 21, 50, 10.5, 0, Math.PI, true); g.fill(); },
  tube(g, c, c2) { g.save(); g.translate(50, 50); g.rotate(-0.7); rrect(g, -12, -42, 24, 84, 4, c); rrect(g, -13, -42, 26, 10, 3, '#e6b455'); rrect(g, -13, 32, 26, 10, 3, '#e6b455'); rrect(g, -12, -8, 24, 16, 0, c2); g.restore(); },
  comb(g, c) { rrect(g, 16, 34, 68, 18, 8, '#e6b455'); for (let x = 20; x < 82; x += 8) rrect(g, x, 48, 4, 30, 2, '#e6b455'); for (const x of [30, 50, 70]) circle(g, x, 40, 6, c); },
  coin(g) { circle(g, 50, 50, 36, '#6a3fb0'); circle(g, 50, 50, 30, '#e6b455'); circle(g, 50, 50, 24, '#8b5ad0'); starPath(g, 50, 50, 18, 0.4, 5); g.fillStyle = '#fff0c8'; g.fill(); },
  generic(g, c, c2) { rrect(g, 24, 42, 52, 44, 5, c); rrect(g, 20, 32, 60, 14, 4, c2); rrect(g, 45, 32, 10, 54, 1, '#e6b455'); circle(g, 40, 26, 9, '#e6b455'); circle(g, 60, 26, 9, '#e6b455'); },
};

const TINT = {
  glowstick: ['#39ffcf', '#eafff8'], balloon: ['#ff3d8b', '#ffd1ea'],
};

export function drawItem(g, item, x, y, size, level = 1) {
  const kind = item.art || kindOf(item);
  const [c, c2] = TINT[kind] || PALETTES[hash(item.id || item.name) % PALETTES.length];
  g.save();
  g.translate(x - size / 2, y - size / 2);
  g.scale(size / 100, size / 100);
  (DRAW[kind] || DRAW.generic)(g, item.color || c, c2, level);
  g.restore();
}

export function itemCanvas(item, size = 96, level = 1) {
  const cv = document.createElement('canvas');
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  cv.width = size * dpr; cv.height = size * dpr;
  cv.style.width = cv.style.height = `${size}px`;
  const g = cv.getContext('2d');
  g.scale(dpr, dpr);
  drawItem(g, item, size / 2, size / 2, size * 0.94, level);
  return cv;
}
