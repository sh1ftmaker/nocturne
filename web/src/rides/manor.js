// Manor of Maybe: a self-contained dark ride built far below the park (BASE is that set's own origin, not a
// place in the park).
// Everything is unlit (fog off) so the park's twilight does not leak in.
import * as THREE from 'three';
import {
  TAU, clamp, lerp, smooth, rand, v3, UP, mesh, box, cyl, ball, canvasTex, glowSprite, glowPool, textTexture, markOf,
} from './kit.js';

const BASE = v3(0, -420, 0);
const W = 9, H = 6;
const ROOMS = [
  { id: 'gallery', from: -8, to: -26, name: 'The Gallery of Second Looks' },
  { id: 'ballroom', from: -28, to: -48, name: 'The Ballroom of Almost' },
  { id: 'wardrobe', from: -50, to: -68, name: 'The Wardrobe of Perhaps Not' },
];
const END = -80;

const flat = (color, extra = {}) => new THREE.MeshBasicMaterial({ color, fog: false, ...extra });

function damask(base, ink) {
  const t = canvasTex(256, 256, (g) => {
    g.fillStyle = base; g.fillRect(0, 0, 256, 256);
    g.fillStyle = ink;
    for (let y = 0; y < 4; y++) {
      for (let x = 0; x < 4; x++) {
        const cx = x * 64 + (y % 2 ? 32 : 0), cy = y * 64 + 32;
        for (let k = 0; k < 6; k++) {
          g.beginPath();
          g.ellipse(cx + Math.cos(k) * 9, cy + Math.sin(k * TAU / 6) * 14, 4, 11, k * TAU / 6, 0, TAU);
          g.fill();
        }
      }
    }
    const shade = g.createLinearGradient(0, 0, 0, 256);
    shade.addColorStop(0, 'rgba(0,0,0,0.75)');
    shade.addColorStop(0.55, 'rgba(0,0,0,0.05)');
    shade.addColorStop(1, 'rgba(0,0,0,0.6)');
    g.fillStyle = shade; g.fillRect(0, 0, 256, 256);
  });
  t.wrapS = THREE.RepeatWrapping;
  t.repeat.set(5, 1);
  return t;
}

function portrait(hue) {
  return canvasTex(256, 320, (g) => {
    const bg = g.createRadialGradient(128, 130, 20, 128, 160, 220);
    bg.addColorStop(0, `hsl(${hue},45%,28%)`); bg.addColorStop(1, '#0b0610');
    g.fillStyle = bg; g.fillRect(0, 0, 256, 320);
    g.fillStyle = `hsl(${hue},55%,18%)`;
    g.beginPath(); g.ellipse(128, 300, 100, 90, 0, 0, TAU); g.fill();
    g.fillStyle = '#d9b9b0';
    g.beginPath(); g.ellipse(128, 140, 55, 72, 0, 0, TAU); g.fill();
    g.fillStyle = `hsl(${hue + 40},50%,20%)`;
    g.beginPath(); g.ellipse(128, 88, 72, 42, 0, Math.PI, TAU); g.fill();
    g.fillStyle = '#fff';
    for (const x of [106, 150]) { g.beginPath(); g.ellipse(x, 135, 13, 8, 0, 0, TAU); g.fill(); }
    g.strokeStyle = '#8d1530'; g.lineWidth = 5;
    g.beginPath(); g.arc(128, 168, 20, 0.2, Math.PI - 0.2); g.stroke();
  });
}

function ghost(scale = 1, opacity = 0.9) {
  const g = new THREE.Group();
  const white = flat(0xcfc4f2, { transparent: true, opacity });
  const pts = [[0.01, 1.75], [0.3, 1.68], [0.47, 1.4], [0.45, 1.1], [0.55, 0.65], [0.75, 0.2], [0.6, 0.28], [0.5, 0.12], [0.3, 0.26], [0.01, 0.2]]
    .map(([r, y]) => new THREE.Vector2(r, y));
  mesh(new THREE.LatheGeometry(pts.reverse(), 24), white, 0, 0, 0, g);
  const ink = flat(0x1a1028);
  for (const x of [-0.16, 0.16]) {
    ball(0.075, ink, x, 1.38, 0.43, g).scale.set(1, 1.45, 0.5);
    ball(0.022, flat(0xffffff), x + 0.025, 1.43, 0.48, g);
    ball(0.07, flat(0xff8fc0, { transparent: true, opacity: 0.8 }), x * 1.9, 1.22, 0.42, g).scale.set(1, 0.6, 0.3);
  }
  const mouth = ball(0.06, ink, 0, 1.17, 0.46, g);
  mouth.scale.set(1.2, 0.8, 0.5);
  const arms = [-1, 1].map((s) => {
    const a = ball(0.16, white, s * 0.55, 0.85, 0.15, g);
    a.scale.set(1.5, 0.7, 0.8);
    return a;
  });
  const halo = glowSprite(0x9d7cff, 2.6, 0.35);
  halo.material.fog = false;
  halo.position.y = 1;
  g.add(halo);
  g.scale.setScalar(scale);
  g.userData = { mouth, arms };
  return g;
}

function sprite(color, size, opacity, parent, x, y, z) {
  const s = glowSprite(color, size, opacity);
  s.material.fog = false;
  s.position.set(x, y, z);
  parent.add(s);
  return s;
}

function buildManor() {
  const root = new THREE.Group();
  root.position.copy(BASE);
  root.visible = false;
  const flames = [];
  const gold = flat(0xb8893a);
  const wood = flat(0x24121c);

  const wallTex = damask('#2a1440', '#43205f');
  const wallMat = flat(0xffffff, { map: wallTex });
  const length = -END + 12;
  const mid = (6 + END - 6) / 2;
  for (const s of [-1, 1]) {
    const wall = mesh(new THREE.PlaneGeometry(length, H), wallMat, s * W / 2, H / 2, mid, root);
    wall.rotation.y = -s * Math.PI / 2;
    box(0.12, 0.14, length, gold, s * (W / 2 - 0.06), 1.1, mid, root);
    box(0.12, 0.2, length, gold, s * (W / 2 - 0.06), H - 0.5, mid, root);
  }
  const checker = canvasTex(128, 128, (g) => {
    g.fillStyle = '#140b1e'; g.fillRect(0, 0, 128, 128);
    g.fillStyle = '#3d2c52'; g.fillRect(0, 0, 64, 64); g.fillRect(64, 64, 64, 64);
  });
  checker.wrapS = checker.wrapT = THREE.RepeatWrapping;
  checker.repeat.set(W / 2.4, length / 2.4);
  mesh(new THREE.PlaneGeometry(W, length), flat(0xffffff, { map: checker }), 0, 0, mid, root).rotation.x = -Math.PI / 2;
  mesh(new THREE.PlaneGeometry(W, length), flat(0x0a0512), 0, H, mid, root).rotation.x = Math.PI / 2;
  mesh(new THREE.PlaneGeometry(W, H), wallMat, 0, H / 2, 6, root).rotation.y = Math.PI;
  mesh(new THREE.PlaneGeometry(W, H), wallMat, 0, H / 2, END - 6, root);

  // runner and candles
  mesh(new THREE.PlaneGeometry(2.2, length), flat(0x4a0c1e), 0, 0.01, mid, root).rotation.x = -Math.PI / 2;
  for (let z = 2; z > END - 4; z -= 4.5) {
    for (const s of [-1, 1]) {
      box(0.3, 0.08, 0.1, gold, s * (W / 2 - 0.2), 2.5, z, root);
      cyl(0.04, 0.04, 0.35, flat(0xf4eee6), s * (W / 2 - 0.34), 2.72, z, root, 6);
      flames.push(sprite(0xffa040, 0.75, 0.9, root, s * (W / 2 - 0.34), 3.0, z));
      const pool = glowPool(0xff8a3a, 2.6, 0.18);
      pool.material.fog = false;
      pool.position.set(s * (W / 2 - 1), 0.03, z);
      root.add(pool);
    }
  }

  // archways between rooms with names
  const arches = [...ROOMS.map((r) => ({ z: r.from + 1, name: r.name })), { z: END + 8, name: 'Way Out' }];
  for (const a of arches) {
    for (const s of [-1, 1]) box(1.5, H, 0.4, wood, s * (W / 2 - 0.75), H / 2, a.z, root);
    box(W, 1.3, 0.4, wood, 0, H - 0.65, a.z, root);
    box(W - 3, 0.1, 0.46, gold, 0, H - 1.32, a.z, root);
    const label = textTexture(a.name, { w: 1024, h: 128, size: 76 });
    mesh(new THREE.PlaneGeometry(6, 0.75), flat(0xffffff, { map: label, transparent: true }), 0, H - 0.65, a.z + 0.22, root);
  }

  // gold SKIP doors, one per fright, hinged so they can swing open
  const doors = ROOMS.map((room, i) => {
    const z = room.from - 5.5;
    const side = i % 2 ? -1 : 1;
    const frame = new THREE.Group();
    frame.position.set(side * (W / 2 - 0.12), 0, z);
    frame.rotation.y = -side * Math.PI / 2;
    root.add(frame);
    box(1.75, 3.05, 0.06, flat(0x000000), 0, 1.52, 0, frame);
    const hinge = new THREE.Group();
    hinge.position.set(-0.75, 0, 0.1);
    frame.add(hinge);
    const leaf = box(1.5, 2.85, 0.1, flat(0xd9a441), 0.75, 1.45, 0, hinge);
    const text = textTexture('SKIP', { w: 256, h: 128, size: 92, color: '#3a1450' });
    mesh(new THREE.PlaneGeometry(1.2, 0.6), flat(0xffffff, { map: text, transparent: true }), 0.75, 2.05, 0.06, hinge);
    ball(0.07, flat(0xfff0c8), 1.3, 1.35, 0.1, hinge);
    const halo = sprite(0xffcf5a, 3.4, 0.35, frame, 0, 1.6, 0.3);
    return { frame, hinge, leaf, halo, z, side };
  });

  // room 1: portraits with following eyes and one that leans out
  const eyes = [];
  [330, 270, 210, 15, 290, 190].forEach((hue, i) => {
    const side = i % 2 ? 1 : -1;
    const z = ROOMS[0].from - 2.5 - Math.floor(i / 2) * 4.6;
    if (side === doors[0].side && Math.abs(z - doors[0].z) < 2.4) return;
    const g = new THREE.Group();
    g.position.set(side * (W / 2 - 0.08), 2.9, z);
    g.rotation.y = -side * Math.PI / 2;
    root.add(g);
    box(1.7, 2.1, 0.08, gold, 0, 0, 0, g);
    mesh(new THREE.PlaneGeometry(1.5, 1.88), flat(0xffffff, { map: portrait(hue) }), 0, 0, 0.05, g);
    for (const x of [-0.13, 0.13]) {
      const e = ball(0.032, flat(0x150a20), x, 0.15, 0.07, g, 8);
      eyes.push({ e, x, y: 0.15, g });
    }
  });
  const lunger = new THREE.Group();
  root.add(lunger);
  box(2.5, 3.1, 0.1, gold, 0, 0, 0, lunger);
  mesh(new THREE.PlaneGeometry(2.25, 2.8), flat(0xffffff, { map: portrait(300) }), 0, 0, 0.07, lunger);
  const lungeGhost = ghost(1.1, 0.95);
  lungeGhost.position.set(0, -1.4, 0.15);
  lunger.add(lungeGhost);

  // room 2: waltzing ghosts and a chandelier that drops
  const dancers = [];
  for (let i = 0; i < 6; i++) {
    const g = ghost(0.85, 0.55);
    root.add(g);
    dancers.push(g);
  }
  const chandelier = new THREE.Group();
  root.add(chandelier);
  cyl(0.03, 0.03, 8, gold, 0, 4.4, 0, chandelier, 6);
  for (const [r, y, n] of [[1.3, 0, 12], [0.8, 0.55, 8], [0.4, 1.0, 5]]) {
    mesh(new THREE.TorusGeometry(r, 0.05, 6, 36), gold, 0, y, 0, chandelier).rotation.x = Math.PI / 2;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * TAU;
      flames.push(sprite(0xffd08a, 0.42, 0.95, chandelier, Math.cos(a) * r, y + 0.2, Math.sin(a) * r));
      ball(0.05, flat(0xd8ecff), Math.cos(a) * r, y - 0.2, Math.sin(a) * r, chandelier, 6);
    }
  }
  const chandelierZ = ROOMS[1].from - 10;
  chandelier.position.set(0, 4.2, chandelierZ);

  // room 3: the wardrobe and what is in it
  const wardrobeZ = ROOMS[2].from - 13;
  const robe = new THREE.Group();
  robe.position.set(0, 0, wardrobeZ);
  root.add(robe);
  box(3.4, 4, 0.2, wood, 0, 2, -0.8, robe);
  for (const x of [-1.7, 1.7]) box(0.2, 4, 1.4, wood, x, 2, -0.15, robe);
  box(3.7, 0.35, 1.6, gold, 0, 4.15, -0.15, robe);
  const robeDoors = [-1, 1].map((s) => {
    const h = new THREE.Group();
    h.position.set(s * 1.6, 0, 0.55);
    robe.add(h);
    box(1.58, 3.8, 0.1, flat(0x3a1c2a), -s * 0.8, 2, 0, h);
    box(1.2, 3.2, 0.12, flat(0x2b1320), -s * 0.8, 2, 0, h);
    ball(0.08, gold, -s * 1.45, 2, 0.1, h);
    return h;
  });
  const big = ghost(1.7, 0.97);
  root.add(big);
  const candy = ball(0.14, flat(0xffb040), 0, 0, 0, root);

  // finale: fireflies of wisteria
  for (let i = 0; i < 80; i++) {
    flames.push(sprite(i % 2 ? 0xb06bff : 0xff8fd0, rand(0.15, 0.4), 0.8, root, rand(-3.8, 3.8), rand(0.6, 5.4), rand(END - 4, END + 7)));
  }
  const thanks = textTexture('Thank you for visiting. Come back soon.', { w: 1024, h: 128, size: 60 });
  mesh(new THREE.PlaneGeometry(7, 0.9), flat(0xffffff, { map: thanks, transparent: true }), 0, 3.4, END - 5.9, root);
  const host = ghost(1.25);
  host.position.set(0, 0, END - 3);
  root.add(host);

  return {
    root, flames, doors, eyes, lunger, dancers, chandelier, chandelierZ, robeDoors, big, candy, wardrobeZ, host,
  };
}

export function createManor(ctx) {
  // the ride itself is a set of its own (BASE); only its door is in the park, at the land's RIDE mark
  const door = markOf(ctx, 'RIDE', 'manor');
  if (!door) {
    console.warn('[manor] no RIDE "manor" in the hexwood data: the Manor of Maybe keeps its door shut');
    return null;
  }
  let m = null;
  let ride = null;
  const ray = new THREE.Raycaster();

  const frights = {
    gallery: { stop: ROOMS[0].from - 7, hold: 8, boo: 2.6 },
    ballroom: { stop: ROOMS[1].from - 5.5, hold: 8.5, boo: 3.2 },
    wardrobe: { stop: ROOMS[2].from - 7.5, hold: 9, boo: 2.8 },
  };

  function room() {
    if (!ride) return -1;
    return ROOMS.findIndex((r, i) => ride.z <= r.from && ride.z > r.to - 1 && !ride.done[i]);
  }

  function skip(session) {
    const i = room();
    if (i < 0 || ride.skipping >= 0) return false;
    ride.skipping = i;
    ride.skipT = 0;
    session.sfx('open');
    return true;
  }

  function onClick(e) {
    if (!ride?.session || !m) return;
    const el = ctx.renderer?.domElement;
    if (!el || e.target !== el) return;
    const i = room();
    if (i < 0) return;
    const rect = el.getBoundingClientRect();
    const p = document.pointerLockElement === el
      ? new THREE.Vector2(0, 0)
      : new THREE.Vector2(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
    ray.setFromCamera(p, ctx.camera);
    if (ray.intersectObject(m.doors[i].leaf, false).length) skip(ride.session);
  }

  function animate(dt, session) {
    const r = ride;
    const eye = v3(0, 1.65, r.z);
    m.flames.forEach((f, i) => { f.material.opacity = 0.65 + 0.3 * Math.sin(r.t * 9 + i * 7.3) * Math.sin(r.t * 5 + i); });
    m.doors.forEach((d, i) => {
      d.halo.material.opacity = 0.25 + 0.2 * Math.sin(r.t * 3 + i);
      const target = r.skipping === i || r.skipped.has(i) ? -1.9 : 0;
      d.hinge.rotation.y = lerp(d.hinge.rotation.y, target, Math.min(1, dt * 4));
    });
    // eyes follow
    m.eyes.forEach(({ e, x, y, g }) => {
      const local = g.worldToLocal(eye.clone().add(BASE));
      e.position.x = x + clamp(local.x * 0.01, -0.045, 0.045);
      e.position.y = y + clamp(local.y * 0.01, -0.025, 0.025);
    });

    const phase = (id) => (r.at === id ? r.holdT : r.passed.has(id) ? 99 : -1);

    // gallery lunge
    const g = phase('gallery');
    const lunge = g < 0 ? 0 : smooth(2.6, 2.95, g) * (1 - smooth(5, 6.6, g));
    m.lunger.position.set(lerp(-2.4, -0.6, lunge), 2.9, lerp(ROOMS[0].from - 12.5, frights.gallery.stop - 3.1, lunge));
    m.lunger.rotation.y = lerp(0.6, 0.12, lunge);
    m.lunger.children.at(-1).position.z = 0.15 + lunge * 0.6;

    // ballroom
    const b = phase('ballroom');
    m.dancers.forEach((d, i) => {
      const a = r.t * 0.7 + (i / 6) * TAU;
      const rad = 2.6 + (i % 2) * 0.5;
      d.position.set(Math.cos(a) * rad, 0.35 + Math.sin(r.t * 2 + i) * 0.2, m.chandelierZ + Math.sin(a) * rad * 1.4);
      d.rotation.y = -a + r.t * 2.2;
    });
    const fall = b < 0 || b > 90 ? 0 : smooth(3.2, 3.55, b) * (1 - smooth(5.5, 8, b));
    const bounce = b > 3.5 && b < 6 ? Math.sin((b - 3.5) * 14) * Math.exp(-(b - 3.5) * 2) * 0.35 : 0;
    m.chandelier.position.y = 4.2 - fall * 2.1 + bounce;
    m.chandelier.rotation.y = r.t * 0.25;
    m.chandelier.rotation.z = Math.sin(r.t * 2.4) * (0.02 + fall * 0.08);

    // wardrobe
    const w = phase('wardrobe');
    const burst = w < 0 ? 0 : smooth(2.8, 3.1, w);
    const leap = w < 0 || w > 90 ? 0 : smooth(2.8, 3.3, w);
    const bow = w > 90 ? 0 : smooth(4.8, 5.6, w);
    m.robeDoors.forEach((h, i) => { h.rotation.y = (i ? 1 : -1) * burst * 2.1 + (w >= 0 && w < 2.8 ? Math.sin(w * 31) * 0.03 : 0); });
    if (w > 90) m.big.position.set(2.6, 0, m.wardrobeZ + 2);
    else m.big.position.set(0, -0.2 + leap * Math.sin(r.t * 4) * 0.08, lerp(m.wardrobeZ - 0.3, frights.wardrobe.stop - 3.4, leap));
    m.big.visible = burst > 0.02;
    m.big.rotation.x = bow * 0.4 * (1 - smooth(6.4, 7.2, w));
    m.big.userData.mouth.scale.set(1.2 + (1 - bow) * 1.6 * leap, 0.8 + (1 - bow) * 2 * leap, 0.5);
    m.candy.visible = bow > 0.8 && w < 90;
    m.candy.position.set(0.9, 1.5, frights.wardrobe.stop - 2.4);

    m.host.position.y = Math.sin(r.t * 2) * 0.1;
    m.host.userData.arms[1].position.y = 1.2 + Math.sin(r.t * 7) * 0.18;
  }

  return {
    id: 'manor',
    pos: door.pos.clone(),
    ask: 'Each room has a gold door. Use it to skip the room.',
    choices: [{ label: 'Go in', value: 'go' }],

    ambient() {},

    start(session) {
      if (!m) { m = buildManor(); ctx.scene.add(m.root); }
      m.root.visible = true;
      m.doors.forEach((d) => { d.hinge.rotation.y = 0; });
      ride = { t: 0, z: 3, was: 3, at: null, holdT: 0, passed: new Set(), skipped: new Set(), done: [false, false, false], skipping: -1, skipT: 0, fired: new Set(), end: 0, session };
      window.addEventListener('click', onClick);
      session.fade(1, true);
      session.say('The Manor of Maybe', 'Come in. Nothing in here will touch you. Something might make you jump.', 4.5);
      session.sfx('bell');
    },

    step(dt, t, session) {
      const r = ride;
      r.t += dt;
      let fade = clamp(1 - r.t / 1.5, 0, 1);

      const once = (key, fn) => { if (!r.fired.has(key)) { r.fired.add(key); fn(); } };

      if (r.skipping >= 0) {
        r.skipT += dt;
        fade = Math.max(fade, smooth(0.5, 1.3, r.skipT));
        if (r.skipT > 1.5) {
          const i = r.skipping;
          r.done[i] = true;
          r.skipped.add(i);
          r.passed.add(ROOMS[i].id);
          r.z = ROOMS[i].to - 0.5;
          r.at = null;
          r.skipping = -1;
          r.unfade = 1;
          session.sfx('magic');
          session.say('The Ghost', 'Skipped. No hard feelings.', 4.5);
        }
      } else if (r.at) {
        r.holdT += dt;
        const f = frights[r.at];
        if (r.holdT >= f.boo) {
          once(`boo-${r.at}`, () => {
            if (r.at === 'gallery') {
              session.sfx('drumroll', { volume: 0.5 });
              session.sfx('horn');
              session.say('The Portrait', 'GOTCHA! ...Sorry. I don\'t get many visitors.', 4.5);
            } else if (r.at === 'ballroom') {
              session.sfx('whoosh');
              session.sfx('bell');
              session.say('A voice from the chandelier', 'Caught you looking up! I only wanted a dance.', 4.5);
            } else {
              session.sfx('horn');
              session.sfx('cheer', { volume: 0.4 });
              session.say('The Ghost', 'BOO! Too much? There\'s a caramel on the way out.', 5);
            }
          });
        }
        if (r.holdT >= f.hold) {
          const i = ROOMS.findIndex((q) => q.id === r.at);
          r.done[i] = true;
          r.passed.add(r.at);
          r.at = null;
        }
      } else {
        const next = ROOMS.find((q, i) => !r.done[i]);
        const stop = next ? frights[next.id].stop : END + 2;
        const speed = 2.4 * clamp(r.t / 2, 0.3, 1);
        r.z = Math.max(stop, r.z - speed * dt);
        if (r.z <= stop + 0.001) {
          if (next) { r.at = next.id; r.holdT = 0; session.sfx('whoosh', { volume: 0.3 }); }
          else {
            r.end += dt;
            once('end', () => {
              session.sfx('applause');
              session.say('The Ghost', r.skipped.size ? 'That\'s the way out. Come back for the rooms you skipped.' : 'All three! You were very brave.', 4.5);
            });
          }
        }
      }
      if (r.unfade > 0) { r.unfade -= dt; fade = Math.max(fade, clamp(r.unfade, 0, 1)); }
      if (r.end > 3.8) fade = Math.max(fade, smooth(3.8, 5, r.end));
      session.fade(fade);

      animate(dt, session);

      const eye = v3(0, 1.65 + Math.sin(r.t * 3.4) * (r.at ? 0.005 : 0.03), r.z).add(BASE);
      const fwd = v3(Math.sin(r.t * 0.5) * 0.12, 0.02, -1);
      if (r.at === 'gallery') fwd.x -= 0.14;
      if (r.at === 'ballroom') fwd.y += 0.3 * smooth(1, 3, r.holdT) * (1 - smooth(5.5, 7.5, r.holdT));
      if (r.skipping >= 0) {
        const d = m.doors[r.skipping];
        const to = v3(d.side * (W / 2), 1.5, d.z).add(BASE).sub(eye).normalize();
        fwd.normalize().lerp(to, smooth(0, 0.8, r.skipT));
      }
      if (session.company) { // a pace ahead of you on the carpet
        const on = dt > 0 ? (r.was - r.z) / dt : 0;
        r.was = r.z;
        session.seat(on > 0.15 ? 'walk' : 'stand', v3(0.8, 0, r.z - 1.5).add(BASE), v3(on > 0.15 ? 0 : -0.5, 0, on > 0.15 ? -1 : 0.6), UP, on);
      }
      session.view(eye, fwd.normalize(), UP, 2);
      const i = room();
      session.hud(i >= 0 ? `${ROOMS[i].name} · gold door marked SKIP` : 'Manor of Maybe', clamp((3 - r.z) / (3 - END - 2), 0, 1));
      return r.end >= 5.1;
    },

    action: {
      label: () => (room() >= 0 ? 'Skip this room (gold door)' : 'Wave at the ghost'),
      use(session) {
        if (!ride) return;
        if (!skip(session)) { session.sfx('heart'); session.say('The Ghost', 'Oh! A wave. Hello to you too.', 2.5); }
      },
    },

    stop() {
      window.removeEventListener('click', onClick);
      ride = null;
      if (m) m.root.visible = false;
    },
  };
}
