// The six booth games: world markers, interactions and the fountain's golden splash.
import { loadPark, injectStyle, spot, rand } from '../play/common.js';
import { starPath } from '../play/art.js';
import { runGame } from '../play/arcade.js';
import wish from '../play/games/wish.js';
import ringtoss from '../play/games/ringtoss.js';
import highstriker from '../play/games/highstriker.js';
import claw from '../play/games/claw.js';
import rhythm from '../play/games/rhythm.js';
import cannon from '../play/games/cannon.js';

const GAMES = [wish, ringtoss, highstriker, claw, rhythm, cannon];

let ctx = null;
let park = null;
const markers = [];
let splash = null;

function markerTexture(T) {
  const cv = document.createElement('canvas');
  cv.width = cv.height = 128;
  const g = cv.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 6, 64, 64, 62);
  gr.addColorStop(0, 'rgba(255,79,180,.75)');
  gr.addColorStop(1, 'rgba(255,79,180,0)');
  g.fillStyle = gr;
  g.fillRect(0, 0, 128, 128);
  g.fillStyle = '#fff0c8';
  g.strokeStyle = '#e6b455';
  g.lineWidth = 4;
  starPath(g, 64, 64, 30);
  g.fill();
  g.stroke();
  const tex = new T.CanvasTexture(cv);
  tex.colorSpace = T.SRGBColorSpace;
  return tex;
}

// Gold sparks thrown up from the real fountain after a wish.
function makeSplash(T, scene, floor = 0) {
  const N = 220;
  const pos = new Float32Array(N * 3);
  const vel = new Float32Array(N * 3);
  const geo = new T.BufferGeometry();
  geo.setAttribute('position', new T.BufferAttribute(pos, 3));
  const mat = new T.PointsMaterial({ color: 0xffd36a, size: 0.17, transparent: true, depthWrite: false, blending: T.AdditiveBlending });
  const points = new T.Points(geo, mat);
  points.visible = false;
  points.frustumCulled = false;
  points.position.y = floor;
  scene.add(points);
  let t = 0;
  return {
    burst(strength) {
      t = 0;
      points.visible = true;
      for (let i = 0; i < N; i++) {
        const a = rand(0, 6.283);
        const r = rand(0.3, 2.6);
        pos[i * 3] = Math.cos(a) * 1.2;
        pos[i * 3 + 1] = rand(1.5, 3);
        pos[i * 3 + 2] = Math.sin(a) * 1.2;
        vel[i * 3] = Math.cos(a) * r;
        vel[i * 3 + 1] = rand(2, 5 + strength * 2.5);
        vel[i * 3 + 2] = Math.sin(a) * r;
      }
    },
    update(dt) {
      if (!points.visible) return;
      t += dt;
      for (let i = 0; i < N; i++) {
        vel[i * 3 + 1] -= 5.5 * dt;
        for (let k = 0; k < 3; k++) pos[i * 3 + k] += vel[i * 3 + k] * dt;
      }
      geo.attributes.position.needsUpdate = true;
      mat.opacity = Math.max(0, 1 - t / 2.4);
      if (t > 2.4) points.visible = false;
    },
  };
}

export default {
  id: 'games',

  async init(c) {
    ctx = c;
    injectStyle();
    park = await loadPark();
    const T = ctx.THREE;
    const tex = markerTexture(T);
    for (const def of GAMES) {
      const at = spot(ctx, 'GAME', def.id);
      if (!at) continue;
      const sprite = new T.Sprite(new T.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
      sprite.scale.setScalar(0.85);
      sprite.position.set(at.pos.x, at.pos.y + 3.1, at.pos.z);
      sprite.userData.base = at.pos.y + 3.1;
      ctx.scene.add(sprite);
      markers.push(sprite);
      const name = park.games[def.id]?.name || def.title;
      ctx.interact.add({
        pos: at.pos,
        radius: def.id === 'wish' ? 3.5 : 3,
        label: () => `Play ${name} · ${park.games[def.id]?.price ?? 4} gl.`,
        onUse: () => runGame(ctx, def, park),
      });
    }
    // the whole rim of the fountain takes wishes, not only the marked spot
    const price = park.games.wish?.price ?? 1;
    // the fountain stands at the park's origin; its rim radius and floor height come from the GAME mark
    const wishAt = spot(ctx, 'GAME', 'wish')?.pos;
    const rim = wishAt ? Math.hypot(wishAt.x, wishAt.z) : 8, floor = wishAt ? wishAt.y : 0;
    ctx.interact.add({
      pos: () => {
        const p = ctx.player.position;
        const d = Math.hypot(p.x, p.z) || 1;
        return { x: (p.x / d) * rim, y: floor, z: (p.z / d) * rim };
      },
      radius: 1.4,
      label: `Wish, if you dare · ${price} gl.`,
      onUse: () => runGame(ctx, wish, park),
    });
    splash = makeSplash(T, ctx.scene, floor);
    ctx.bus.on('game:end', ({ id, tier }) => {
      if (id !== 'wish') return;
      splash.burst(tier || 0);
      ctx.audio.sfx('magic');
    });
    ctx.games = { play: (id) => { const d = GAMES.find((g) => g.id === id); if (d) runGame(ctx, d, park); } };
  },

  update(dt, t) {
    markers.forEach((m, i) => {
      m.position.y = (m.userData.base ?? 3.1) + Math.sin(t * 2 + i) * 0.14;
      m.material.rotation = Math.sin(t * 0.8 + i) * 0.35;
      // fade out up close so the star never blocks the booth
      const d = Math.hypot(m.position.x - ctx.camera.position.x, m.position.z - ctx.camera.position.z);
      m.material.opacity = Math.min(1, Math.max(0.15, (d - 2) / 5));
    });
    splash?.update(dt);
  },
};
