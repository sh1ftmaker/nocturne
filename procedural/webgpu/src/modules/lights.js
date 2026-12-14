// Fills the light grid (core/lighting.js) from the park's data: LIGHT marks, the lamps of every placed
// LanternTown model (lt/catalog.json), neon and marquee signs, and the small lit kit props.
// Lamp posts and candelabra register their own heads in props.js.
import * as THREE from 'three';
import { HEIGHT } from '../people/actor.js';
import { createShade } from '../people/shade.js';
import { startCast } from '../people/cast.js';

const SIGN_LIGHT = {
  neon_pink: ['#ff3fae', 1.3, 13],
  neon_cyan: ['#3fe2ff', 1.2, 13],
  marquee: ['#ffc56e', 1.0, 11],
  gold: ['#ffc77a', 0.35, 7],
  gothic: ['#b98cff', 0.45, 8],
};
const PROP_LIGHT = {
  lantern_string: ['#ffb866', 0.7, 10, 3.2],
  market_stall: ['#ffbe78', 0.8, 9, 2.3],
  food_cart: ['#ffc680', 0.7, 8, 2.1],
};

// The shadows at the feet of the mascots and of the guest's own figure (the crowd's: modules/guests.js).
const MOST = 32, SEEN = 70, LIFT = 0.04; // metres
let shade = null;
let ctxRef = null;
let avatar = null;

export default {
  id: 'lights',
  update() {
    if (!shade) return;
    const cam = ctxRef.camera.position;
    shade.begin();
    avatar ||= ctxRef.scene.getObjectByName('player_avatar');
    if (avatar?.visible) {
      // (carried, or on a ride: the shadow lies on the ground below, and from higher up there is none)
      const p = avatar.position, g = ctxRef.world.ground(p.x, p.z, p.y + 0.6), y = g < p.y ? g : p.y;
      if (p.y - y < 3) shade.put(p.x, y + LIFT, p.z, 1.78, 0.33, 1, avatar, { root: avatar, body: ctxRef.player.body?.mesh, own: true });
    }
    for (const m of ctxRef.mascots?.list?.() || []) {
      const { root, body } = m.actor || {};
      if (!root || root.visible === false) continue;
      const p = root.position, near = Math.min(1, (SEEN - cam.distanceTo(p)) / 15);
      if (near > 0) shade.put(p.x, p.y + LIFT, p.z, HEIGHT, body ? Math.min(0.65, Math.max(0.4, body.skirt)) : 0.42, near, m, { root });
    }
    shade.end();
  },
  async init(ctx) {
    ctxRef = ctx;
    shade = createShade(ctx, MOST, 'contact_shadows');
    startCast(ctx);
    const L = ctx.lights;
    if (!L) return;
    const Y = new THREE.Vector3(0, 1, 0);

    for (const m of ctx.world.marks('LIGHT')) {
      const p = m.props;
      L.add({ pos: m.pos, color: p.color || '#ffc477', intensity: (p.intensity ?? 1) * 1.5, radius: (p.radius ?? 14) * 1.25 });
    }

    const catalog = ctx.buildings?.catalog;
    if (catalog) {
      for (const m of ctx.world.marks('BUILDING')) {
        const entry = ctx.buildings.entryOf?.(m) || catalog[m.id];
        if (!entry?.lights) continue;
        const scale = m.props.scale || 1;
        entry.lights.forEach((p, i) => {
          const info = entry.light_info?.[i] || {};
          const pos = new THREE.Vector3(p[0], p[1], p[2]).multiplyScalar(scale).applyAxisAngle(Y, m.yaw).add(m.pos);
          L.add({
            pos, color: info.color || '#ffbf6a',
            intensity: Math.min(0.9, (info.intensity ?? 8) / 14) * scale,
            radius: Math.max(6, (info.range ?? 5) * 1.6) * scale,
          });
        });
      }
    }

    for (const m of ctx.world.marks('SIGN')) {
      const def = SIGN_LIGHT[m.props.style || 'gold'];
      if (!def) continue;
      const w = m.props.w || 2, h = m.props.h || 0.5;
      const size = Math.min(1.6, 0.45 + Math.sqrt(w * h) * 0.38);
      if (def[1] * size < 0.3 || m.pos.y < 1.2) continue;
      // a little in front of the board, so the wall behind and the ground below both catch it
      const pos = m.pos.clone().add(new THREE.Vector3(Math.sin(m.yaw), 0, Math.cos(m.yaw)).multiplyScalar(0.9));
      L.add({ pos, color: def[0], intensity: def[1] * size, radius: def[2] * (0.75 + size * 0.35) });
    }
    for (const m of ctx.world.marks('BILLBOARD')) {
      const pos = m.pos.clone().add(new THREE.Vector3(Math.sin(m.yaw), 0, Math.cos(m.yaw)).multiplyScalar(1.2));
      pos.y = Math.max(pos.y, 1.6);
      L.add({ pos, color: '#ffd0a8', intensity: 0.6, radius: 9 });
    }

    for (const m of ctx.world.marks('PROP')) {
      const def = PROP_LIGHT[m.id];
      if (!def) continue;
      const s = m.props.scale || 1;
      L.add({ pos: new THREE.Vector3(m.pos.x, m.pos.y + def[3] * s, m.pos.z), color: def[0], intensity: def[1], radius: def[2] });
    }
    console.info(`[lights] ${L.count} lights in the grid`);
  },
};
