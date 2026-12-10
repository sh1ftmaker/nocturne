// Screen furniture for the one-to-one evenings. Borrows the conversation's look (the nd- classes
// come from people/dialogueUI.js) and adds a walking bar, a place card, a fade and a keepsake.
import { button } from '../people/dialogueUI.js';

const CSS = `
.nkd{position:fixed!important;inset:0!important;pointer-events:none!important;background:none!important;border:0!important;
  padding:0!important;margin:0!important;box-shadow:none!important;backdrop-filter:none!important;transform:none!important;
  max-width:none!important;max-height:none!important;z-index:31;display:block!important;
  font-family:Cochin,Baskerville,Georgia,serif;color:#f8ecdd}
.nkd-walk{position:absolute;left:50%;top:14px;transform:translateX(-50%);display:none;min-width:min(430px,92vw);padding:10px 18px 12px;
  text-align:center;pointer-events:auto}
.nkd-walk b{display:block;font:18px Didot,Cochin,Georgia,serif;color:#ffe9bd;letter-spacing:.04em;font-weight:normal}
.nkd-walk small{display:block;font-style:italic;font-size:13px;color:#e8cfe0;margin-top:2px}
.nkd-bar{height:3px;margin:8px 0;background:rgba(255,255,255,.14);border-radius:2px;overflow:hidden}
.nkd-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#ff4fb4,#ffcf5a)}
.nkd-walk .nd-btn{font-size:14px;padding:4px 13px;margin:0 4px}
.nkd-scene{position:absolute;left:50%;bottom:3vh;width:min(880px,94vw);transform:translate(-50%,24px);opacity:0;visibility:hidden;
  transition:opacity .35s,transform .35s,visibility .35s}
.nkd-scene.on{opacity:1;visibility:visible;transform:translate(-50%,0);pointer-events:auto}
.nkd-scene .nd-text{min-height:48px}
.nkd-card{position:absolute;left:0;right:0;top:12%;text-align:center;opacity:0;transition:opacity 1s;
  color:#ffe3a3;text-shadow:0 0 18px #ff4fb4,0 2px 6px #000;font:40px Didot,Cochin,Georgia,serif;letter-spacing:.07em}
.nkd-card small{display:block;font:italic 18px Cochin,Georgia,serif;color:#f8eadb;letter-spacing:.03em}
.nkd-card.on{opacity:1}
.nkd-fade{position:absolute;inset:0;background:#07030d;opacity:0;transition:opacity .38s ease}
.nkd-fade.on{opacity:1}
.nkd-keep{position:absolute;right:24px;top:14vh;width:270px;text-align:center;opacity:0;transform:translateX(30px);
  transition:opacity .45s,transform .45s}
.nkd-keep.on{opacity:1;transform:none}
.nkd-keep .icon{font-size:46px;margin:6px 0;filter:drop-shadow(0 0 12px #ffcf6e)}
.nd-btn.nkd-hot{border-color:#ffd98a;background:linear-gradient(90deg,#8d1f6b,#c92f8c);box-shadow:0 0 14px rgba(255,90,180,.55)}
`;

function el(tag, cls, parent, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}

export function buildDateUI(ctx) {
  const style = el('style', '', document.head, CSS);
  void style;
  const root = ctx.ui.panel('dates', 'nkd');

  const fade = el('div', 'nkd-fade', root);
  const card = el('div', 'nkd-card', root);
  const walk = el('div', 'nd-box nkd-walk', root);
  const walkTitle = el('b', '', walk);
  const walkSub = el('small', '', walk);
  const bar = el('i', '', el('div', 'nkd-bar', walk));
  const walkBtns = el('div', '', walk);

  const scene = el('div', 'nkd-scene', root);
  const box = el('div', 'nd-box', scene);
  const head = el('div', 'nd-head', box);
  const who = el('div', '', head);
  const name = el('div', 'nd-name', who);
  const where = el('div', 'nd-title', who);
  const text = el('div', 'nd-text', box);
  const shown = el('span', '', text);
  const ghost = el('span', 'ghost', text);
  const choices = el('div', 'nd-choices', box);
  const foot = el('div', 'nd-foot', box);

  const count = el('div', 'nd-count', root);
  const flash = el('div', 'nd-flash', root);
  const photo = el('div', 'nd-photo', root);
  const keep = el('div', 'nd-box nkd-keep', root);

  for (const type of ['pointerdown', 'mousedown', 'mouseup', 'click', 'wheel', 'touchstart']) {
    for (const target of [walk, scene, photo]) target.addEventListener(type, (e) => e.stopPropagation());
  }

  let cardTimer = 0;
  let keepTimer = 0;

  return {
    text,
    count,
    fade(on) { fade.classList.toggle('on', on); },
    walk: {
      show(title, sub, buttons) {
        walkTitle.textContent = title;
        walkSub.textContent = sub;
        walkBtns.textContent = '';
        for (const [label, fn] of buttons) button(label, fn, walkBtns);
        walk.style.display = 'block';
      },
      progress(k, title) {
        bar.style.width = `${(Math.max(0, Math.min(1, k)) * 100).toFixed(1)}%`;
        if (title && walkTitle.textContent !== title) walkTitle.textContent = title;
      },
      hide() { walk.style.display = 'none'; },
    },
    scene: {
      show(speaker, place, color) {
        root.style.setProperty('--accent', color);
        name.textContent = speaker;
        where.textContent = place;
        scene.classList.add('on');
      },
      hide() {
        scene.classList.remove('on');
        photo.style.display = 'none';
        count.textContent = '';
      },
      visible(on) { scene.classList.toggle('on', on); },
      setText(full, n) {
        shown.textContent = full.slice(0, n);
        ghost.textContent = full.slice(n);
      },
      choices(list) {
        choices.textContent = '';
        list.forEach(([label, fn, hot], i) => button(label, fn, choices, hot ? 'nkd-hot' : '', String(i + 1)));
      },
      foot(list) {
        foot.textContent = '';
        for (const [label, fn, cls] of list) button(label, fn, foot, cls || '');
      },
    },
    card(title, sub, seconds = 3.5) {
      card.textContent = title;
      el('small', '', card, sub || '');
      card.classList.add('on');
      clearTimeout(cardTimer);
      cardTimer = setTimeout(() => card.classList.remove('on'), seconds * 1000);
    },
    snap() {
      flash.classList.add('on');
      void flash.offsetWidth;
      requestAnimationFrame(() => flash.classList.remove('on'));
    },
    photo(url, fileName, labels, done) {
      photo.textContent = '';
      if (url) {
        const pic = el('img', '', photo);
        pic.src = url;
        pic.alt = labels.alt;
      }
      const row = el('div', '', photo);
      if (url) {
        const a = el('a', 'nd-btn', row, labels.save);
        a.href = url;
        a.download = fileName;
      }
      const close = () => {
        if (photo.style.display === 'none') return;
        photo.style.display = 'none';
        done();
      };
      button(labels.keep, close, row);
      photo.style.display = 'block';
      return close;
    },
    keepsake(heading, item) {
      keep.textContent = '';
      el('div', 'nd-title', keep, heading);
      el('div', 'icon', keep, item.icon || '🎀').className = 'icon';
      el('div', 'nd-name', keep, item.name);
      el('div', 'nd-title', keep, item.desc || '');
      keep.classList.add('on');
      clearTimeout(keepTimer);
      keepTimer = setTimeout(() => keep.classList.remove('on'), 6500);
    },
  };
}
