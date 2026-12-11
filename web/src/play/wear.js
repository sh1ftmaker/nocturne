// Visible wearables and effects: held things, balloon, trails, avatar dressing and face tints.
import { h, rand } from './common.js';
import { heartPath, starPath } from './art.js';

// Extra novelties stocked on top of park.json, and park.json items that can also be worn.
export const NOVELTIES = {
  first_glance: [
    { id: 'wear_glowstick', name: 'Violet Glow Stick', price: 6, icon: '🪄', desc: 'A violet glow stick to carry around.', art: 'glowstick' },
    { id: 'wear_balloon', name: 'Heart Balloon', price: 8, icon: '🎈', desc: 'A heart balloon that floats beside you.', art: 'balloon' },
  ],
  exchange: [{ id: 'wear_lantern', name: 'Paper Lantern', price: 9, icon: '🏮', desc: 'A round paper lantern on a stick.', art: 'lantern' }],
  cartridge_heart: [{ id: 'wear_neonstick', name: 'Neon Rave Stick', price: 7, icon: '🪄', desc: 'A bright cyan glow stick.', art: 'glowstick', color: '#22e0ff' }],
  charm_cabinet: [{ id: 'wear_hearttrail', name: 'Heart Sparkle Powder', price: 14, icon: '💖', desc: 'Leaves a trail of little hearts behind you.', art: 'heart' }],
  pearl_counter: [{ id: 'wear_bubbles', name: 'Mermaid Bubble Wand', price: 11, icon: '🫧', desc: 'Leaves a trail of bubbles behind you.', art: 'pearl' }],
  wig_crown: [
    { id: 'wear_tiara', name: 'Rhinestone Tiara', price: 20, icon: '👑', desc: 'A sparkly tiara (press V to see it).', art: 'crown' },
    { id: 'wear_rosetint', name: 'Rose-Tinted Glasses', price: 12, icon: '🕶️', desc: 'Pink glasses. Everything looks rosier.', art: 'goggles', color: '#ff7ab8' },
  ],
};

export const EFFECTS = {
  wear_glowstick: { slot: 'hand', type: 'stick', color: '#b06bff' },
  wear_neonstick: { slot: 'hand', type: 'stick', color: '#22e0ff' },
  wear_lantern: { slot: 'hand', type: 'lantern', color: '#ffb860' },
  wear_balloon: { slot: 'float', type: 'balloon', color: '#ff3d8b' },
  wear_hearttrail: { slot: 'trail', type: 'trail', shape: 'heart', color: '#ff5cb0' },
  wear_bubbles: { slot: 'trail', type: 'trail', shape: 'bubble', color: '#8fe8ff' },
  wear_tiara: { slot: 'head', type: 'crown', color: '#cfe6ff' },
  wear_rosetint: { slot: 'face', type: 'tint', css: 'linear-gradient(rgba(255,110,170,.17), rgba(255,160,200,.10))' },
  finale_crown: { slot: 'head', type: 'crown', color: '#ffcf5a', sparkle: true },
  // park.json merchandise
  ribbon_clip: { slot: 'head', type: 'ribbon', color: '#d6203f' },
  crown_comb: { slot: 'head', type: 'crown', color: '#ff9ac6' },
  half_cape: { slot: 'back', type: 'cape', color: '#a3142f' },
  riot_jacket: { slot: 'body', type: 'jacket', color: '#17131d' },
  goggle_replica: { slot: 'face', type: 'tint', css: 'radial-gradient(ellipse 34% 46% at 28% 46%, transparent 78%, rgba(255,79,180,.55) 88%, rgba(25,8,35,.86) 100%), radial-gradient(ellipse 34% 46% at 72% 46%, transparent 78%, rgba(255,79,180,.55) 88%, rgba(25,8,35,.86) 100%)', goggles: true },
  moon_umbrella: { slot: 'hand', type: 'umbrella', color: '#4b1d6b' },
  scent_overture: { slot: 'trail', type: 'trail', shape: 'star', color: '#ffd1ea' },
  scent_intermission: { slot: 'trail', type: 'trail', shape: 'star', color: '#ffab4c' },
  scent_taxi: { slot: 'trail', type: 'trail', shape: 'star', color: '#ffe44c' },
  defendant_perfume: { slot: 'trail', type: 'trail', shape: 'star', color: '#b06bff' },
};

export function createWear(ctx) {
  const T = ctx.THREE;
  const active = new Map(); // slot -> { id, def, parts }
  const textures = new Map();
  const particles = [];
  const trailGroup = new T.Group();
  ctx.scene.add(trailGroup);
  const tint = h('div', { class: 'nk-tint' });
  ctx.ui.root.prepend(tint);

  const v = new T.Vector3();
  const w = new T.Vector3();
  const fwd = new T.Vector3();
  const lastPos = new T.Vector3().copy(ctx.player.position);
  let travelled = 0;
  let idle = 0;

  function texture(shape) {
    if (textures.has(shape)) return textures.get(shape);
    const cv = document.createElement('canvas');
    cv.width = cv.height = 64;
    const g = cv.getContext('2d');
    g.fillStyle = '#fff';
    g.strokeStyle = '#fff';
    if (shape === 'heart') { heartPath(g, 32, 32, 24); g.fill(); }
    else if (shape === 'star') { starPath(g, 32, 32, 29, 0.28, 4); g.fill(); }
    else if (shape === 'bubble') {
      g.lineWidth = 3; g.beginPath(); g.arc(32, 32, 26, 0, 7); g.stroke();
      g.beginPath(); g.arc(23, 22, 6, 0, 7); g.fill();
    } else {
      const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.4, 'rgba(255,255,255,.4)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
    }
    const tex = new T.CanvasTexture(cv);
    tex.colorSpace = T.SRGBColorSpace;
    textures.set(shape, tex);
    return tex;
  }

  const sprite = (shape, color, size, additive = true) => {
    const s = new T.Sprite(new T.SpriteMaterial({ map: texture(shape), color, transparent: true, depthWrite: false, blending: additive ? T.AdditiveBlending : T.NormalBlending }));
    s.scale.setScalar(size);
    return s;
  };
  const basic = (color, boost = 1) => {
    const m = new T.MeshBasicMaterial({ color });
    m.color.multiplyScalar(boost);
    return m;
  };
  const std = (color, extra) => new T.MeshStandardMaterial({ color, roughness: 0.5, ...extra });
  const mesh = (geo, mat, x = 0, y = 0, z = 0) => {
    const m = new T.Mesh(geo, mat);
    m.position.set(x, y, z);
    return m;
  };

  function build(def) {
    const parts = {};
    const g = new T.Group();
    if (def.type === 'stick') {
      g.add(mesh(new T.CylinderGeometry(0.014, 0.014, 0.34, 8), basic(def.color, 2.4), 0, 0.14, 0));
      g.add(mesh(new T.CylinderGeometry(0.022, 0.022, 0.09, 8), std(0x14101c), 0, -0.06, 0));
      const glow = sprite('glow', def.color, 0.42);
      glow.position.y = 0.15;
      g.add(glow);
      parts.hand = g;
    } else if (def.type === 'lantern') {
      g.add(mesh(new T.CylinderGeometry(0.006, 0.006, 0.32, 6), std(0x35221c), 0, 0.1, 0));
      const body = mesh(new T.SphereGeometry(0.085, 14, 10), basic(def.color, 1.7), 0, 0.32, 0);
      body.scale.y = 1.15;
      g.add(body);
      const glow = sprite('glow', def.color, 0.55);
      glow.position.y = 0.32;
      g.add(glow);
      parts.hand = g;
    } else if (def.type === 'umbrella') {
      g.add(mesh(new T.CylinderGeometry(0.01, 0.01, 0.9, 6), std(0xe6b455, { metalness: 1 }), 0, 0.4, 0));
      const top = mesh(new T.ConeGeometry(0.55, 0.22, 12, 1, true), std(def.color, { side: T.DoubleSide, emissive: 0x1d0830 }), 0, 0.9, 0);
      g.add(top);
      parts.hand = g;
      parts.umbrella = top;
    } else if (def.type === 'balloon') {
      const shape = new T.Shape();
      shape.moveTo(0, -0.22);
      shape.bezierCurveTo(-0.42, 0.04, -0.2, 0.34, 0, 0.12);
      shape.bezierCurveTo(0.2, 0.34, 0.42, 0.04, 0, -0.22);
      const geo = new T.ExtrudeGeometry(shape, { depth: 0.07, bevelEnabled: true, bevelSize: 0.05, bevelThickness: 0.07, bevelSegments: 4 });
      geo.center();
      g.add(mesh(geo, std(def.color, { roughness: 0.15, metalness: 0.35, emissive: 0x66102f })));
      const lineGeo = new T.BufferGeometry().setFromPoints([new T.Vector3(), new T.Vector3()]);
      const string = new T.Line(lineGeo, new T.LineBasicMaterial({ color: 0xf4eee6, transparent: true, opacity: 0.7 }));
      string.frustumCulled = false;
      ctx.scene.add(string);
      parts.float = g;
      parts.string = string;
    } else if (def.type === 'crown') {
      const metal = std(0xe6b455, { metalness: 1, roughness: 0.2, emissive: 0x5a3a08 });
      const band = mesh(new T.TorusGeometry(0.115, 0.016, 6, 24), metal, 0, 1.775, 0);
      band.rotation.x = Math.PI / 2;
      g.add(band);
      for (let i = 0; i < 7; i++) {
        const a = (i / 7) * Math.PI * 2;
        g.add(mesh(new T.ConeGeometry(0.022, 0.09, 6), metal, Math.sin(a) * 0.115, 1.825, Math.cos(a) * 0.115));
        g.add(mesh(new T.SphereGeometry(0.016, 6, 5), basic(def.color, 2), Math.sin(a) * 0.115, 1.875, Math.cos(a) * 0.115));
      }
      parts.avatar = g;
    } else if (def.type === 'ribbon') {
      const mat = std(def.color, { emissive: 0x3a0610 });
      for (const s of [-1, 1]) {
        const loop = mesh(new T.ConeGeometry(0.055, 0.12, 8), mat, 0.12 + s * 0.06, 1.75, 0);
        loop.rotation.z = s * Math.PI / 2;
        g.add(loop);
      }
      g.add(mesh(new T.SphereGeometry(0.03, 8, 6), mat, 0.12, 1.75, 0));
      parts.avatar = g;
    } else if (def.type === 'cape') {
      const cape = mesh(new T.CylinderGeometry(0.24, 0.44, 0.95, 16, 4, true, Math.PI * 0.6, Math.PI * 0.8), std(def.color, { side: T.DoubleSide, roughness: 0.85 }), 0, 0.98, -0.03);
      g.add(cape);
      parts.avatar = g;
      parts.cape = cape;
    } else if (def.type === 'jacket') {
      g.add(mesh(new T.CapsuleGeometry(0.228, 0.34, 4, 14), std(def.color, { roughness: 0.28, metalness: 0.4 }), 0, 1.24, 0));
      const trim = mesh(new T.TorusGeometry(0.232, 0.014, 6, 24), basic('#ff2e9e', 2), 0, 1.04, 0);
      trim.rotation.x = Math.PI / 2;
      g.add(trim);
      parts.avatar = g;
    }
    if (parts.hand) ctx.scene.add(parts.hand);
    if (parts.float) { ctx.scene.add(parts.float); parts.float.position.copy(ctx.player.position).y = 2.4; }
    if (parts.avatar) ctx.player.avatar?.add(parts.avatar);
    return parts;
  }

  function destroy(rec) {
    for (const o of Object.values(rec.parts)) {
      o.removeFromParent();
      o.traverse?.((c) => { c.geometry?.dispose(); c.material?.dispose?.(); });
    }
  }

  function sync(ids) {
    const want = new Map();
    for (const id of ids) if (EFFECTS[id]) want.set(EFFECTS[id].slot, id);
    for (const [slot, rec] of active) {
      if (want.get(slot) !== rec.id) { destroy(rec); active.delete(slot); }
    }
    for (const [slot, id] of want) {
      if (!active.has(slot)) active.set(slot, { id, def: EFFECTS[id], parts: build(EFFECTS[id]) });
    }
    const face = active.get('face');
    tint.style.background = face ? face.def.css : 'none';
  }

  function emit(def, pos, spread = 0.5) {
    if (particles.length > 90) return;
    const s = sprite(def.shape === 'bubble' ? 'bubble' : def.shape, def.color, rand(0.07, 0.16), def.shape !== 'heart');
    s.position.set(pos.x + rand(-spread, spread), pos.y + rand(-0.15, 0.35), pos.z + rand(-spread, spread));
    trailGroup.add(s);
    particles.push({ s, t: 0, life: rand(1.2, 2.2), vy: rand(0.15, 0.55), phase: rand(0, 7) });
  }

  // camera-relative point (x right, y up, z negative = ahead)
  const fromCamera = (out, x, y, z) => out.set(x, y, z).applyQuaternion(ctx.camera.quaternion).add(ctx.camera.position);
  // player-relative point (x right, y up, z ahead)
  const fromPlayer = (out, x, y, z) => {
    const p = ctx.player.position;
    return out.set(p.x + fwd.x * z - fwd.z * x, p.y + y, p.z + fwd.z * z + fwd.x * x);
  };

  function update(dt, t) {
    const player = ctx.player;
    fwd.copy(player.forward());
    const locked = player.isLocked?.() || false;
    const first = player.view === 'first';
    const moved = Math.hypot(player.position.x - lastPos.x, player.position.z - lastPos.z);
    lastPos.copy(player.position);

    const handRec = active.get('hand');
    let handPos = null;
    if (handRec) {
      const o = handRec.parts.hand;
      o.visible = !locked;
      const wobble = Math.sin(t * 5.2) * 0.012 * Math.min(1, moved * 30);
      const brolly = handRec.def.type === 'umbrella';
      if (first && !locked) {
        fromCamera(o.position, brolly ? 0.55 : 0.34, (brolly ? -0.55 : -0.3) + wobble, brolly ? -0.9 : -0.7);
        o.quaternion.copy(ctx.camera.quaternion);
        o.rotateZ(brolly ? 0.18 : -0.35 + Math.sin(t * 1.7) * 0.07);
      } else {
        fromPlayer(o.position, 0.34, 0.95 + wobble, 0.16);
        o.rotation.set(0, 0, brolly ? 0.1 : -0.2 + Math.sin(t * 3) * 0.12);
      }
      if (handRec.parts.umbrella) handRec.parts.umbrella.rotation.y = t * 0.4;
      handPos = o.position;
    }

    const floatRec = active.get('float');
    if (floatRec) {
      const { float: o, string } = floatRec.parts;
      const riding = locked;
      o.visible = !riding;
      string.visible = !riding;
      if (first && !locked) fromCamera(v, 0.95, 0.42, -2.1);
      else fromPlayer(v, 0.6, 2.45, -0.15);
      v.y += Math.sin(t * 1.4) * 0.08;
      if (o.position.distanceTo(v) > 6) o.position.copy(v);
      o.position.lerp(v, 1 - Math.exp(-dt * 4));
      o.lookAt(ctx.camera.position.x, o.position.y, ctx.camera.position.z);
      o.rotateZ(Math.sin(t * 1.1) * 0.12 + (v.x - o.position.x) * 0.2);
      if (first && !locked) fromCamera(w, 0.45, -0.55, -1.1);
      else fromPlayer(w, 0.33, 0.95, 0.1);
      const a = string.geometry.attributes.position;
      a.setXYZ(0, w.x, w.y, w.z);
      a.setXYZ(1, o.position.x, o.position.y - 0.24, o.position.z);
      a.needsUpdate = true;
    }

    const cape = active.get('back')?.parts.cape;
    if (cape) cape.rotation.x = Math.min(0.5, moved / Math.max(dt, 0.001) * 0.06) + Math.sin(t * 6) * 0.02;

    const trail = active.get('trail');
    const crown = active.get('head');
    if (!locked) {
      travelled += moved;
      idle += dt;
      if (trail && (travelled > 0.28 || idle > 0.45)) {
        travelled = 0;
        idle = 0;
        // in first person, sprinkle a little ahead so the trail can be seen
        if (first) fromPlayer(v, rand(-1.1, 1.1), rand(0.1, 0.9), rand(1.6, 3.2));
        else fromPlayer(v, 0, 0.5, -0.5);
        emit(trail.def, v, 0.3);
      }
      if (crown?.def.sparkle && Math.random() < dt * 7) {
        if (first) fromPlayer(v, rand(-1.4, 1.4), rand(1.6, 2.5), rand(1.5, 3));
        else fromPlayer(v, 0, 1.95, 0);
        emit({ shape: 'star', color: crown.def.color }, v, 0.2);
      }
      if (handPos && handRec.def.type === 'stick' && moved > 0.01 && Math.random() < dt * 8) {
        emit({ shape: 'star', color: handRec.def.color }, v.copy(handPos).setY(handPos.y + 0.15), 0.04);
      }
    }
    for (let i = particles.length - 1; i >= 0; i--) {
      const p = particles[i];
      p.t += dt;
      if (p.t >= p.life) {
        trailGroup.remove(p.s);
        p.s.material.dispose();
        particles.splice(i, 1);
        continue;
      }
      p.s.position.y += p.vy * dt;
      p.s.position.x += Math.sin(t * 3 + p.phase) * 0.15 * dt;
      p.s.material.opacity = Math.min(1, p.t * 5) * Math.min(1, (p.life - p.t) * 1.6);
    }
  }

  return { sync, update };
}
