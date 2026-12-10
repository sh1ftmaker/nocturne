// Shops and food stalls: illustrated menus, buying, eating, souvenirs and wearables.
// Publishes ctx.shops = { open(kind, id), eat(item), isWearable(id), isWorn(id), toggleWear(id) }.
import { h, loadPark, openModal, injectStyle, sfx, toast, give, owns, bump, spot, pick, rand, clamp } from '../play/common.js';
import { itemCanvas, drawItem, isDrink, kindOf } from '../play/art.js';
import { createWear, NOVELTIES, EFFECTS } from '../play/wear.js';

let ctx = null;
let park = null;
let wear = null;
let eating = null;

const worn = () => ctx.state.get('worn', []);

function setWorn(list) {
  ctx.state.set('worn', list);
  wear?.sync(list);
}

function toggleWear(id) {
  const def = EFFECTS[id];
  if (!def) return false;
  const list = worn();
  if (list.includes(id)) {
    setWorn(list.filter((x) => x !== id));
    toast(ctx, 'Tucked in your backpack. Scheming.');
    return false;
  }
  setWorn([...list.filter((x) => EFFECTS[x]?.slot !== def.slot), id]);
  sfx(ctx, 'magic');
  if (['head', 'back', 'body'].includes(def.slot) && ctx.player.view === 'first') toast(ctx, 'Unfair on you. Press V to see yourself.');
  return true;
}

const REMARKS = ['Decadent.', 'That suits the trouble.', 'Every glimmer, justified.', 'Dangerously sweet.', 'That\'s the one.'];

function eat(item) {
  eating?.stop();
  const drink = isDrink(item);
  const cv = h('canvas', { width: 600, height: 560 });
  const label = h('div', {}, item.name);
  const root = h('div', { class: 'nk-eat' }, cv, label);
  ctx.ui.root.append(root);
  const g = cv.getContext('2d');
  const sprite = document.createElement('canvas');
  sprite.width = sprite.height = 400;
  const sg = sprite.getContext('2d');
  drawItem(sg, item, 200, 200, 380);
  const crumbs = [];
  const BITES = [[300, 80, 95], [100, 130, 100], [210, 190, 130], [200, 210, 280]];
  let bitten = 0;
  let level = 1;
  let start = performance.now();
  let last = start;
  let raf = 0;
  const stop = () => { cancelAnimationFrame(raf); root.remove(); eating = null; };
  eating = { stop };

  function frame(now) {
    raf = requestAnimationFrame(frame);
    const t = (now - start) / 1000;
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    const due = t < 0.55 ? 0 : Math.min(4, Math.floor((t - 0.55) / 0.55) + 1);
    while (bitten < due) {
      sfx(ctx, drink ? 'splash' : 'step_stone', { volume: drink ? 0.18 : 0.5 });
      if (drink) {
        level = Math.max(0, 1 - (bitten + 1) * 0.26);
        sg.clearRect(0, 0, 400, 400);
        drawItem(sg, item, 200, 200, 380, level);
      } else {
        const [bx, by, r] = BITES[bitten];
        sg.save();
        sg.globalCompositeOperation = 'destination-out';
        sg.beginPath(); sg.arc(bx, by, r * 0.7, 0, 7); sg.fill();
        for (let i = 0; i < 9; i++) { sg.beginPath(); sg.arc(bx + Math.cos(i * 0.7) * r * 0.68, by + Math.sin(i * 0.7) * r * 0.68, r * 0.2, 0, 7); sg.fill(); }
        sg.restore();
        for (let i = 0; i < 12; i++) crumbs.push({ x: 300 + rand(-90, 90), y: 240 + rand(-50, 30), vx: rand(-160, 160), vy: rand(-220, 20), r: rand(3, 8), c: pick(['#f3c98b', '#d99a52', '#ffd1ea', '#fff4ea']) });
      }
      bitten++;
      if (bitten === 4) { label.textContent = pick(REMARKS); sfx(ctx, 'heart'); }
    }
    const rise = Math.min(1, t / 0.45);
    const exit = clamp((t - 3.1) / 0.45, 0, 1);
    const chomp = Math.max(0, 1 - Math.abs(((t - 0.55) % 0.55) - 0.04) * 8) * (t > 0.45 && t < 2.3 ? 1 : 0);
    g.clearRect(0, 0, 600, 560);
    g.save();
    g.translate(300, 300 + (1 - rise) * 340 + exit * 380 - chomp * 40 + Math.sin(t * 5) * 5);
    g.rotate((drink ? chomp * -0.38 : chomp * -0.12) + Math.sin(t * 2.4) * 0.04);
    g.scale(1 + chomp * 0.12, 1 + chomp * 0.12);
    if (drink || bitten < 4) g.drawImage(sprite, -200, -200);
    g.restore();
    for (const c of crumbs) {
      c.vy += 700 * dt; c.x += c.vx * dt; c.y += c.vy * dt;
      g.fillStyle = c.c;
      g.beginPath(); g.arc(c.x, c.y, c.r, 0, 7); g.fill();
    }
    if (t > 3.6) {
      stop();
      ctx.bus.emit('food:eat', { id: item.id, kind: kindOf(item) });
    }
  }
  raf = requestAnimationFrame(frame);
}

function stock(kind, id) {
  const data = (kind === 'STALL' ? park.stalls : park.shops)[id];
  if (!data) return null;
  const items = [...(data.items || [])];
  for (const n of NOVELTIES[id] || []) if (!items.some((i) => i.id === n.id)) items.push(n);
  return { ...data, items };
}

function open(kind, id) {
  const data = stock(kind, id);
  if (!data || ctx.ui.isModalOpen()) return;
  const food = kind === 'STALL';
  const purse = h('span', { class: 'nk-purse' });
  const grid = h('div', { class: 'nk-grid' });
  let modal = null;

  function buy(item, then) {
    if (!ctx.wallet.spend(item.price)) {
      sfx(ctx, 'lose');
      toast(ctx, 'Not enough glimmers. A booth game pays, or the Exchange of Glances might wink.');
      return;
    }
    sfx(ctx, 'coin');
    bump(ctx, 'shops.bought', item.id);
    then();
    ctx.bus.emit('shop:buy', { id: item.id, shop: id, kind: food ? 'food' : 'goods' });
    render();
  }

  function card(item) {
    const record = { ...item, kind: food ? 'food' : EFFECTS[item.id] ? 'wearable' : 'souvenir' };
    const buttons = h('div', { class: 'nk-row' });
    const btn = (text, onclick, primary, disabled) => buttons.append(h('button', { class: `nk-btn${primary ? ' primary' : ''}`, onclick, disabled }, text));
    const poor = ctx.wallet.balance < item.price;
    if (food) {
      btn('Savor it here', () => buy(item, () => { modal.close(); eat(record); }), true, poor);
      btn('Bag for later', () => buy(item, () => { give(ctx, record); toast(ctx, `${item.name} waits in your backpack. Someone is about to be lucky.`); }), false, poor);
    } else if (EFFECTS[item.id] && owns(ctx, item.id)) {
      const on = worn().includes(item.id);
      btn(on ? 'Take off' : 'Wear', () => { toggleWear(item.id); render(); }, !on);
    } else {
      const have = owns(ctx, item.id);
      btn(have ? 'Buy another' : 'Buy', () => buy(item, () => {
        give(ctx, record);
        if (EFFECTS[item.id]) toggleWear(item.id);
        else toast(ctx, `${item.name} is yours. Behave.`);
      }), !have, poor);
    }
    return h('div', { class: 'nk-item' },
      itemCanvas(item, 88),
      h('b', {}, item.name),
      h('small', {}, item.desc || ''),
      h('span', { class: 'nk-gold' }, `${item.price} gl.${EFFECTS[item.id] ? ' · wearable' : ''}`),
      buttons);
  }

  function render() {
    purse.textContent = `✦ ${ctx.wallet.balance} gl.`;
    grid.replaceChildren(...data.items.map(card));
  }

  const extra = h('div', { class: 'nk-row' });
  if (id === 'exchange') {
    // the house never lets an evening run dry
    extra.append(h('button', {
      class: 'nk-btn',
      onclick() {
        const now = Date.now();
        if (ctx.wallet.balance >= 25) return toast(ctx, '"Still heavy with glimmers. Come back when the purse goes quiet."');
        if (now - ctx.state.get('shops.float', 0) < 180000) return toast(ctx, '"One courtesy float at a time. Give it a song or three."');
        ctx.state.set('shops.float', now);
        ctx.wallet.earn(40);
        sfx(ctx, 'coin');
        toast(ctx, 'The Exchange palms you 40 glimmers and pretends innocence.');
        render();
      },
    }, 'Request the courtesy float'));
  }

  const body = h('div', { class: 'nk-shop' },
    h('div', { class: 'nk-shop-head' }, h('span', { class: 'nk-muted' }, data.blurb || ''), purse),
    grid, extra);
  render();
  modal = openModal(ctx, { title: data.name, body, className: 'nk-wide' });
}

export default {
  id: 'shops',

  async init(c) {
    ctx = c;
    injectStyle();
    park = await loadPark();
    wear = createWear(ctx);
    wear.sync(worn());
    for (const [kind, table] of [['SHOP', park.shops], ['STALL', park.stalls]]) {
      for (const [id, data] of Object.entries(table)) {
        const at = spot(ctx, kind, id);
        if (!at) continue;
        ctx.interact.add({
          pos: at.pos,
          radius: 3,
          label: kind === 'SHOP' ? `Have a look: ${data.name}` : `Place an order · ${data.name}`,
          onUse: () => open(kind, id),
        });
      }
    }
    ctx.shops = {
      open,
      eat,
      toggleWear,
      isWearable: (id) => !!EFFECTS[id],
      isWorn: (id) => worn().includes(id),
    };
  },

  update(dt, t) {
    wear?.update(dt, t);
  },
};
