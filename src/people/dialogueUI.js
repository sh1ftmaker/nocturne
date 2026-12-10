// DOM for the courting screen: dark plum glass, gold hairlines, serif display type.
import { webURL } from './util.js';

const CSS = `
.nd-root{position:fixed!important;inset:0!important;pointer-events:none!important;background:none!important;border:0!important;
  padding:0!important;margin:0!important;box-shadow:none!important;backdrop-filter:none!important;transform:none!important;
  max-width:none!important;max-height:none!important;z-index:30;
  font-family:Cochin,Baskerville,Georgia,serif;color:#f8ecdd}
.nd-bar{position:absolute;left:0;right:0;height:6vh;background:#0b0412;transition:transform .5s ease}
.nd-bar.top{top:0;transform:translateY(-100%)}.nd-bar.bot{bottom:0;height:2.5vh;transform:translateY(100%)}
.nd-on .nd-bar{transform:none}
.nd-wrap{position:absolute;left:50%;bottom:3.5vh;width:min(1060px,95vw);transform:translate(-50%,30px);opacity:0;visibility:hidden;
  transition:opacity .35s,transform .35s,visibility .35s;display:grid;grid-template-columns:170px 1fr;gap:14px;align-items:end}
.nd-on .nd-wrap{opacity:1;visibility:visible;transform:translate(-50%,0);pointer-events:auto}
.nd-on.nd-staged .nd-wrap{opacity:0;visibility:hidden;pointer-events:none}
.nd-portrait{height:236px;border:1px solid #d8b366;border-radius:90px 90px 10px 10px;overflow:hidden;position:relative;
  box-shadow:0 0 0 4px rgba(32,10,48,.9),0 0 0 5px #9c7a3a,0 12px 40px rgba(0,0,0,.6),0 0 40px var(--accent)}
.nd-portrait img{width:100%;height:100%;object-fit:cover;object-position:50% 12%;display:block}
.nd-portrait span{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font:italic 80px Didot,Georgia,serif;
  color:#fff3dc;text-shadow:0 0 18px #000}
.nd-box{background:linear-gradient(165deg,rgba(58,20,76,.93),rgba(24,8,38,.95));border:1px solid #d8b366;border-radius:12px;
  box-shadow:inset 0 0 0 3px rgba(20,6,32,.9),inset 0 0 0 4px rgba(216,179,102,.45),0 18px 50px rgba(0,0,0,.55);
  backdrop-filter:blur(8px);padding:14px 22px 12px}
.nd-head{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-bottom:1px solid rgba(216,179,102,.4);padding-bottom:7px}
.nd-name{font:26px/1.1 Didot,Cochin,Georgia,serif;letter-spacing:.03em;color:#ffe9bd}
.nd-title{font-style:italic;font-size:14px;color:var(--accent);margin-top:2px}
.nd-meter{text-align:right;font-size:13px;color:#e8cfe0}
.nd-hearts{display:flex;gap:4px;justify-content:flex-end;margin-bottom:2px}
.nd-heart{width:22px;height:20px;position:relative;filter:drop-shadow(0 0 4px rgba(255,60,160,.5))}
.nd-heart svg{position:absolute;inset:0;width:100%;height:100%}
.nd-heart .fill{clip-path:inset(0 100% 0 0);transition:clip-path .8s ease}
.nd-meter.bump .nd-hearts{animation:nd-bump .6s ease}
@keyframes nd-bump{35%{transform:scale(1.22)}}
.nd-text{font-size:20px;line-height:1.42;min-height:58px;max-height:19vh;overflow:auto;margin:10px 0 8px;cursor:pointer;text-shadow:0 1px 3px #000}
.nd-text .ghost{opacity:0}
.nd-choices{display:flex;flex-wrap:wrap;gap:7px;max-height:19vh;overflow:auto}
.nd-btn{font:16px Cochin,Baskerville,Georgia,serif;color:#fbeede;background:rgba(120,36,110,.42);border:1px solid rgba(216,179,102,.7);
  border-radius:20px;padding:6px 15px;cursor:pointer;transition:background .15s,transform .15s,box-shadow .15s;text-align:left}
.nd-btn:hover:not(:disabled){background:#c92f8c;box-shadow:0 0 16px rgba(255,70,170,.65);transform:translateY(-1px)}
.nd-btn b{color:#ffd27a;font-weight:normal;margin-right:7px;font-size:13px}
.nd-btn:disabled{opacity:.45;cursor:default}
.nd-foot{display:flex;gap:7px;margin-top:10px;border-top:1px solid rgba(216,179,102,.3);padding-top:9px;flex-wrap:wrap}
.nd-foot .nd-btn{font-size:14px;padding:4px 13px;background:rgba(40,14,58,.7)}
.nd-foot .nd-no{margin-left:auto;border-color:#f3d9a0;color:#ffe9bd}
.nd-count{position:absolute;left:50%;top:22%;transform:translate(-50%,-50%);font:italic 64px Didot,Georgia,serif;color:#fff3dc;
  text-shadow:0 0 24px #ff2e9e,0 2px 8px #000;white-space:nowrap}
.nd-flash{position:absolute;inset:0;background:#fff;opacity:0;transition:opacity .7s ease-out}
.nd-flash.on{opacity:.95;transition:none}
.nd-stagebtn{position:absolute;left:50%;bottom:6vh;transform:translateX(-50%);pointer-events:auto;display:none}
.nd-photo{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%) rotate(-1.5deg);pointer-events:auto;text-align:center;display:none}
.nd-photo img{display:block;max-width:min(760px,86vw);max-height:68vh;box-shadow:0 24px 70px rgba(0,0,0,.75),0 0 50px rgba(255,60,160,.35)}
.nd-photo div{margin-top:14px;display:flex;gap:10px;justify-content:center}
.nd-photo a{text-decoration:none}
.nd-level{position:absolute;right:24px;top:12vh;width:280px;pointer-events:none;text-align:center;opacity:0;transform:translateX(30px);
  transition:opacity .45s,transform .45s}
.nd-level.on{opacity:1;transform:none}
.nd-level .icon{font-size:46px;margin:6px 0;filter:drop-shadow(0 0 12px #ffcf6e)}
.nd-level .t{font:22px Didot,Georgia,serif;color:#ffe9bd}
.nd-level .s{font-size:14px;color:#e8cfe0;font-style:italic;line-height:1.35}
@media (max-width:760px){.nd-wrap{grid-template-columns:1fr}.nd-portrait{display:none}}
`;

const HEART = 'M12 21C5 15.5 2 12 2 8.2 2 5.3 4.2 3 7 3c2 0 3.8 1.2 5 3 1.2-1.8 3-3 5-3 2.8 0 5 2.3 5 5.2 0 3.8-3 7.3-10 12.8z';
const heartSVG = (fill) => `<svg viewBox="0 0 24 22"><path d="${HEART}" fill="${fill}" stroke="#e6b455" stroke-width="1.2"/></svg>`;

function el(tag, cls, parent, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}

export function button(label, onClick, parent, cls = '', key = '') {
  const b = el('button', `nd-btn ${cls}`.trim(), parent);
  b.type = 'button';
  if (key) el('b', '', b, key);
  b.appendChild(document.createTextNode(label));
  b.addEventListener('click', () => {
    b.blur();
    onClick();
  });
  return b;
}

export function buildUI(ctx) {
  const style = document.createElement('style');
  style.textContent = CSS;
  document.head.appendChild(style);

  let root = ctx.ui.panel?.('dialogue', 'nd-root');
  if (!root) {
    root = el('div', '', ctx.ui.root || document.body);
  }
  root.classList.add('nd-root');
  root.hidden = false;
  root.style.display = 'block';

  el('div', 'nd-bar top', root);
  el('div', 'nd-bar bot', root);
  const wrap = el('div', 'nd-wrap', root);
  const portrait = el('div', 'nd-portrait', wrap);
  const initial = el('span', '', portrait);
  const img = el('img', '', portrait);
  img.alt = '';
  img.addEventListener('error', () => { img.style.display = 'none'; });
  img.addEventListener('load', () => { img.style.display = 'block'; initial.textContent = ''; });
  const box = el('div', 'nd-box', wrap);
  const head = el('div', 'nd-head', box);
  const who = el('div', '', head);
  const name = el('div', 'nd-name', who);
  const title = el('div', 'nd-title', who);
  const meter = el('div', 'nd-meter', head);
  const heartsRow = el('div', 'nd-hearts', meter);
  const fills = [];
  for (let i = 0; i < 5; i++) {
    const h = el('div', 'nd-heart', heartsRow);
    h.innerHTML = heartSVG('rgba(20,5,30,.6)');
    const f = el('div', 'fill', h);
    f.style.cssText = 'position:absolute;inset:0';
    f.innerHTML = heartSVG('#ff4fa8');
    fills.push(f);
  }
  const levelText = el('div', '', meter);
  const text = el('div', 'nd-text', box);
  const shown = el('span', '', text);
  const ghost = el('span', 'ghost', text); // reserves the final height while typing
  const choices = el('div', 'nd-choices', box);
  const foot = el('div', 'nd-foot', box);

  const count = el('div', 'nd-count', root);
  const flash = el('div', 'nd-flash', root);
  const stageBtn = el('div', 'nd-stagebtn', root);
  const photo = el('div', 'nd-photo', root);

  const levelRoot = el('div', 'nd-box nd-level', root);

  for (const type of ['pointerdown', 'mousedown', 'mouseup', 'click', 'wheel', 'touchstart']) {
    for (const target of [wrap, photo, stageBtn]) target.addEventListener(type, (e) => e.stopPropagation());
  }

  let levelTimer = 0;
  return {
    root, wrap, text, choices, foot, count, stageBtn,
    show(on) {
      root.classList.toggle('nd-on', on);
      if (!on) {
        root.classList.remove('nd-staged');
        count.textContent = '';
        stageBtn.style.display = 'none';
        photo.style.display = 'none';
      }
    },
    staged(on) { root.classList.toggle('nd-staged', on); },
    setSpeaker(id, info) {
      root.style.setProperty('--accent', info.color);
      name.textContent = info.name;
      title.textContent = `${info.title} · ${info.age}`;
      initial.textContent = info.short.charAt(0);
      portrait.style.background = `linear-gradient(170deg, ${info.color}, #2a0c3c)`;
      img.style.display = 'none';
      img.src = webURL(`assets/art/poster_${id}.jpg`);
    },
    setAffection(value, label, bump) {
      fills.forEach((f, i) => {
        const part = Math.max(0, Math.min(1, (value - i * 20) / 20));
        f.style.clipPath = `inset(0 ${(1 - part) * 100}% 0 0)`;
      });
      levelText.textContent = `${label} · ${Math.round(value)}`;
      if (bump) {
        meter.classList.remove('bump');
        void meter.offsetWidth;
        meter.classList.add('bump');
      }
    },
    setText(full, n) {
      shown.textContent = full.slice(0, n);
      ghost.textContent = full.slice(n);
    },
    clearChoices() { choices.textContent = ''; },
    note(msg) { el('div', 'nd-title', choices, msg).style.width = '100%'; },
    snap() {
      flash.classList.add('on');
      void flash.offsetWidth;
      requestAnimationFrame(() => flash.classList.remove('on'));
    },
    /** Shows the framed picture; calls done() when the guest closes it. */
    showPhoto(url, fileName, done) {
      photo.textContent = '';
      if (url) {
        const pic = el('img', '', photo);
        pic.src = url;
        pic.alt = 'Your lit selfie';
      }
      const row = el('div', '', photo);
      if (url) {
        const a = el('a', 'nd-btn', row, 'Save picture');
        a.href = url;
        a.download = fileName;
      }
      const close = () => {
        photo.style.display = 'none';
        done();
      };
      button('Ravishing', close, row);
      photo.style.display = 'block';
      return close;
    },
    levelUp(who2, level) {
      levelRoot.textContent = '';
      el('div', 's', levelRoot, `${who2} · level rises`);
      el('div', 't', levelRoot, level.title || 'Closer still');
      if (level.keepsake) {
        el('div', 'icon', levelRoot, level.keepsake.icon || '🎀');
        el('div', 't', levelRoot, level.keepsake.name || 'A real keepsake');
        el('div', 's', levelRoot, level.keepsake.desc || '');
      }
      levelRoot.classList.add('on');
      clearTimeout(levelTimer);
      levelTimer = setTimeout(() => levelRoot.classList.remove('on'), 5500);
    },
  };
}
