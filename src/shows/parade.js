// The Lantern Parade: a float for each of the company, a river of lantern bearers and the company on the ring road.
import * as THREE from 'three';
import {
  TAU, clamp, smooth, rand, pick, v3, mesh, box, cyl, ball, stdMat, glowMat, goldMat, glowPool, glowPoints,
  textTexture, heartPoint, markOf, pathOf, sampleCurve, safe, groundAt,
} from '../rides/kit.js';
import { Crowd, bake } from './company.js';

const DECK = 1.15;
const FLOATS = [
  { id: 'knight', name: 'Dame Solina Varrow', skirt: 0x8d1530, accent: 0xffcf5a, anim: 'wave' },
  { id: 'roxy', name: 'Fenna Rask', skirt: 0x1b1020, accent: 0xff2e9e, anim: 'dance' },
  { id: 'witch', name: 'Delyth Glynn', skirt: 0x42215c, accent: 0x9d5cff, anim: 'beckon' },
  { id: 'pirate', name: 'Captain Nima Corsen', skirt: 0x17727a, accent: 0x22e0ff, anim: 'bow' },
  { id: 'princess', name: 'Princess Marcella', skirt: 0xd2457f, accent: 0xffb8e0, anim: 'blowkiss' },
  { id: 'valkyrie', name: 'Revna Harth', skirt: 0x2f4fa8, accent: 0xff6a3d, anim: 'cheer' },
];
const FLOAT_GAP = 15;
// two abreast every 4.3 m, from ahead of the first float to behind the last
const BEARERS = 2 * Math.ceil((FLOATS.length * FLOAT_GAP + 18) / 4.3);

function buildFloat(spec) {
  const g = new THREE.Group();
  const gold = goldMat();
  const skirt = stdMat(spec.skirt, { roughness: 0.85, emissive: new THREE.Color(spec.skirt).multiplyScalar(0.18) });
  const accent = glowMat(spec.accent, 1.9);
  box(3.6, 0.75, 6.2, skirt, 0, 0.6, 0, g);
  box(3.8, 0.14, 6.4, gold, 0, DECK - 0.07, 0, g);
  box(3.7, 0.08, 6.3, gold, 0, 0.28, 0, g);
  for (const x of [-1.7, 1.7]) {
    for (const z of [-2.2, 2.2]) {
      cyl(0.42, 0.42, 0.28, stdMat(0x1b1624), x, 0.42, z, g, 16).rotation.z = Math.PI / 2;
      cyl(0.14, 0.14, 0.34, gold, x, 0.42, z, g, 8).rotation.z = Math.PI / 2;
    }
  }
  for (const x of [-1.6, 1.6]) {
    for (const z of [-2.9, 2.9]) {
      cyl(0.04, 0.04, 2.2, gold, x, DECK + 1.1, z, g, 8);
      ball(0.2, accent, x, DECK + 2.3, z, g, 10);
    }
  }
  // scalloped swags along the sides
  const swag = new THREE.TorusGeometry(0.55, 0.05, 6, 16, Math.PI);
  for (const x of [-1.82, 1.82]) {
    for (let i = 0; i < 5; i++) {
      const m = mesh(swag, gold, x, 0.92, -2.4 + i * 1.2, g);
      m.rotation.set(0, Math.PI / 2, Math.PI);
    }
  }

  const back = -2.1;
  if (spec.id === 'knight') {
    for (const x of [-1.2, 0, 1.2]) {
      const h = x === 0 ? 3.4 : 2.4;
      cyl(0.42, 0.5, h, stdMat(0xefe6dc, { emissive: 0x242028 }), x, DECK + h / 2, back - 0.3, g, 12);
      mesh(new THREE.ConeGeometry(0.6, 1.1, 12), stdMat(0x8d1530), x, DECK + h + 0.55, back - 0.3, g);
      ball(0.09, accent, x, DECK + h + 1.2, back - 0.3, g, 8);
      box(0.2, 0.34, 0.05, accent, x, DECK + h * 0.65, back + 0.16, g);
    }
  } else if (spec.id === 'roxy') {
    for (const x of [-1.15, 1.15]) {
      box(1, 2.1, 0.8, stdMat(0x14101c), x, DECK + 1.05, back, g);
      for (const y of [0.55, 1.5]) mesh(new THREE.TorusGeometry(0.32, 0.06, 8, 24), accent, x, DECK + y, back + 0.43, g);
    }
    const pts = Array.from({ length: 40 }, (_, i) => {
      const [x, y] = heartPoint((i / 40) * TAU, 1.35);
      return v3(x, y + DECK + 3.3, back);
    });
    mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), 80, 0.09, 6, true), accent, 0, 0, 0, g);
  } else if (spec.id === 'witch') {
    const hat = stdMat(0x4b1d6b, { emissive: 0x180828 });
    cyl(1.9, 1.9, 0.12, hat, 0, DECK + 1.6, back, g, 28);
    mesh(new THREE.ConeGeometry(1.05, 2.6, 20), hat, 0, DECK + 2.95, back, g);
    mesh(new THREE.TorusGeometry(0.98, 0.08, 8, 32), gold, 0, DECK + 1.85, back, g).rotation.x = Math.PI / 2;
    cyl(0.1, 0.14, 1.6, gold, 0, DECK + 0.8, back, g, 8);
    for (let i = 0; i < 9; i++) ball(0.11, accent, rand(-1.6, 1.6), DECK + rand(2, 4.4), back + rand(-0.4, 0.6), g, 6);
    cyl(0.45, 0.3, 0.55, stdMat(0x1b1624), 1.2, DECK + 0.28, 2.3, g, 14);
    cyl(0.4, 0.4, 0.05, glowMat(0x7dff9a, 1.6), 1.2, DECK + 0.57, 2.3, g, 14);
  } else if (spec.id === 'pirate') {
    const wood = stdMat(0x6b4430);
    cyl(0.12, 0.16, 4.6, wood, 0, DECK + 2.3, back, g, 10);
    const sail = new THREE.PlaneGeometry(2.8, 2.4, 10, 1);
    const sp = sail.attributes.position;
    for (let i = 0; i < sp.count; i++) sp.setZ(i, Math.cos((sp.getX(i) / 2.8) * Math.PI) * 0.45);
    sail.computeVertexNormals();
    mesh(sail, stdMat(0x8d1530, { side: THREE.DoubleSide, emissive: 0x2a0610 }), 0, DECK + 2.8, back + 0.12, g);
    box(3, 0.1, 0.1, wood, 0, DECK + 4.05, back, g);
    box(0.9, 0.5, 0.05, stdMat(0x14101c), 0.45, DECK + 4.8, back, g);
    mesh(new THREE.TorusGeometry(0.5, 0.07, 8, 24), gold, 0, DECK + 0.8, 2.9, g);
    for (let k = 0; k < 4; k++) box(1.15, 0.05, 0.05, gold, 0, DECK + 0.8, 2.9, g).rotation.z = (k / 4) * Math.PI;
  } else if (spec.id === 'valkyrie') {
    // the guild's quest board under crossed swords
    const wood = stdMat(0x6b4430);
    for (const x of [-1.35, 1.35]) cyl(0.1, 0.12, 2.9, wood, x, DECK + 1.45, back, g, 10);
    box(2.9, 1.6, 0.14, wood, 0, DECK + 1.9, back, g);
    box(3.1, 0.12, 0.3, gold, 0, DECK + 2.76, back, g);
    const parchment = stdMat(0xf1dfb4, { emissive: 0x3a2c14 });
    for (let i = 0; i < 6; i++) {
      box(0.55, 0.55, 0.03, parchment, -0.85 + (i % 3) * 0.85, DECK + 1.55 + Math.floor(i / 3) * 0.7, back + 0.09, g)
        .rotation.z = rand(-0.12, 0.12);
    }
    const steel = stdMat(0xd5dae6, { metalness: 0.8, roughness: 0.25, emissive: 0x20242c });
    for (const side of [-1, 1]) {
      const sword = new THREE.Group();
      sword.position.set(0, DECK + 3.75, back);
      sword.rotation.z = side * 0.7;
      g.add(sword);
      box(0.16, 1.7, 0.06, steel, 0, 0.15, 0, sword);
      box(0.6, 0.1, 0.12, gold, 0, -0.72, 0, sword);
      cyl(0.05, 0.05, 0.36, wood, 0, -0.95, 0, sword, 8);
    }
    ball(0.22, accent, 0, DECK + 3.75, back + 0.1, g, 10);
  } else {
    mesh(new THREE.CylinderGeometry(1.15, 1, 0.55, 24, 1, true), stdMat(0xe6b455, { metalness: 0.85, roughness: 0.28, side: THREE.DoubleSide, emissive: 0x3a2405 }), 0, DECK + 2.3, back, g);
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * TAU;
      mesh(new THREE.ConeGeometry(0.22, 0.8, 8), gold, Math.cos(a) * 1.1, DECK + 2.95, back + Math.sin(a) * 1.1, g);
      ball(0.13, accent, Math.cos(a) * 1.1, DECK + 3.45, back + Math.sin(a) * 1.1, g, 8);
    }
    cyl(0.25, 0.7, 2.05, stdMat(0xfdf6f0, { emissive: 0x2a2228 }), 0, DECK + 1.02, back, g, 14);
  }
  bake(g);

  const bulbs = [];
  for (let z = -3.2; z <= 3.2; z += 0.32) bulbs.push(v3(-1.93, DECK - 0.05, z), v3(1.93, DECK - 0.05, z));
  for (let x = -1.8; x <= 1.8; x += 0.32) bulbs.push(v3(x, DECK - 0.05, 3.22), v3(x, DECK - 0.05, -3.22));
  const lights = glowPoints(bulbs, spec.accent, 0.34, 1);
  g.add(lights);
  const plate = textTexture(spec.name, { w: 512, h: 96, size: 56, bg: '#1c0b2c', border: '#e6b455' });
  for (const side of [-1, 1]) {
    const m = mesh(new THREE.PlaneGeometry(3.4, 0.62), new THREE.MeshBasicMaterial({ map: plate }), side * 1.84, 0.6, 0, g);
    m.rotation.y = side * Math.PI / 2;
  }
  const pool = glowPool(spec.accent, 9, 0.32);
  pool.position.y = 0.07;
  g.add(pool);
  g.userData.lights = lights;
  return g;
}

export function createParade(ctx, { borrow, sparks }) {
  // the route is the hub's PATH "parade" (it follows the slopes); the parade forms up at its first point
  const path = pathOf(ctx, 'parade');
  if (!path) {
    console.warn('[shows] no PATH "parade" in the hub data: the Lantern Parade stays in the wings');
    return null;
  }
  const road = sampleCurve(path.curve, true, 1);
  const KERB = path.props.lateral ?? 3.05; // how far out the bearers walk
  const muster = 0;
  let root = null;
  let floats = [], bearers = null, performers = [], sky = [];
  let timer = {};

  function build() {
    root = new THREE.Group();
    root.name = 'show_parade';
    ctx.scene.add(root);
    floats = FLOATS.map((spec) => {
      const g = buildFloat(spec);
      root.add(g);
      return { spec, g };
    });
    bearers = new Crowd(root, BEARERS, { staff: 'lantern', colors: [0x4b1d6b, 0x8d1530, 0x2a1c44, 0x17727a] });
    // paper lanterns released into the sky
    const lanternGeo = new THREE.CylinderGeometry(0.34, 0.24, 0.55, 10);
    const lanternMat = glowMat(0xff9a45, 1.8);
    sky = Array.from({ length: 36 }, () => {
      const m = mesh(lanternGeo, lanternMat, 0, -50, 0, root);
      m.visible = false;
      return { m, life: 0, v: v3() };
    });
  }

  const _p = v3(), _t = v3(), _s = v3();
  function roadside(s, lateral, out) {
    road.point(s, out);
    road.tangent(s, _t);
    out.x += -_t.z * lateral;
    out.z += _t.x * lateral;
    return Math.atan2(_t.x, _t.z);
  }

  return {
    id: 'parade',
    speaker: 'The Night Bell',
    mascot: null,
    music: 'parade',
    center: markOf(ctx, 'SHOW', 'parade')?.pos.clone() || road.point(0),
    hear: 400,
    watch: 22, // measured to the nearest float
    /** where the show currently is, for hearing and stamping */
    focus(from) {
      let best = null, d = Infinity;
      for (const f of floats) {
        const e = Math.hypot(f.g.position.x - from.x, f.g.position.z - from.z);
        if (e < d) { d = e; best = f.g.position; }
      }
      return best;
    },

    start() {
      if (!root) build();
      root.visible = true;
      performers = FLOATS.map(() => null);
      timer = { retry: 0, confetti: 3, lantern: 1, horn: 0 };
    },

    update(dt, elapsed, t, duration) {
      const speed = 3.1;
      const lead = muster + elapsed * speed;
      const grow = smooth(0, 2.5, elapsed) * (1 - smooth(duration - 3, duration, elapsed));
      timer.retry -= dt;

      floats.forEach(({ spec, g }, i) => {
        const s = lead - 8 - i * FLOAT_GAP;
        const yaw = roadside(s, 0, _p);
        g.position.copy(_p);
        // nose up or down with the road, so a float lies on a ramp instead of cutting into it
        const rise = Math.max(-0.35, Math.min(0.35, _t.y / (_t.length() || 1)));
        g.rotation.order = 'YXZ';
        g.rotation.y = yaw;
        g.rotation.x = -Math.asin(rise);
        g.scale.setScalar(Math.max(0.001, grow));
        g.userData.lights.material.opacity = 0.6 + 0.4 * Math.sin(t * 6 + i * 2);
        const seat = _s.set(_p.x + Math.sin(yaw) * 1.1, _p.y + DECK + rise * 1.1, _p.z + Math.cos(yaw) * 1.1);
        // she turns to greet each side of the road
        const facing = yaw + Math.sin(t * 0.7 + i * 1.9) * 1.2;
        if (!performers[i] && timer.retry <= 0 && grow > 0.9) performers[i] = safe('borrow', () => borrow(spec.id, seat, facing, spec.anim), null);
        performers[i]?.place(seat, facing);
        performers[i]?.update(dt);
      });
      if (timer.retry <= 0) timer.retry = 2;

      // bearers: a vanguard, two between each pair of floats on both kerbs, and a rearguard
      for (let i = 0; i < BEARERS; i++) {
        const row = Math.floor(i / 2);
        const s = lead + 6 - row * 4.3;
        const lateral = (i % 2 ? 1 : -1) * (KERB + Math.sin(s * 0.35 + t) * 0.2);
        const yaw = roadside(s, lateral, _p);
        if (grow < 0.5) { bearers.hide(i); continue; }
        // on the street itself beside the route (kerbs, steps), with a little bounce
        _p.y = groundAt(ctx, _p.x, _p.z, _p.y) + Math.abs(Math.sin(t * 5 + row)) * 0.05;
        bearers.set(i, _p, yaw, { swing: Math.sin(t * 5 + row * Math.PI) * 0.45, wave: Math.sin(t * 2.5 + row) });
      }

      timer.confetti -= dt;
      if (timer.confetti <= 0) {
        timer.confetti = 1.1;
        const f = pick(floats).g.position;
        sparks.fountain(v3(f.x, f.y + 4, f.z), pick([0xff2e9e, 0xffc24a, 0x9d5cff]), { count: 45, power: 6, spread: 2.5, gravity: 5, size: 0.2, spanSeconds: 0.4 });
      }
      timer.lantern -= dt;
      if (timer.lantern <= 0) {
        timer.lantern = 0.8;
        const l = sky.find((q) => q.life <= 0);
        if (l) {
          const f = pick(floats).g.position;
          l.m.position.set(f.x + rand(-3, 3), f.y + 3, f.z + rand(-3, 3));
          l.v.set(rand(-0.5, 0.5), rand(1.2, 2.2), rand(-0.5, 0.5));
          l.life = rand(18, 28);
          l.m.visible = true;
        }
      }
      sky.forEach((l) => {
        if (l.life <= 0) return;
        l.life -= dt;
        l.m.position.addScaledVector(l.v, dt);
        l.m.rotation.y += dt * 0.3;
        l.m.scale.setScalar(clamp(l.life / 5, 0, 1));
        if (l.life <= 0) l.m.visible = false;
      });
    },

    stop() {
      performers.forEach((p) => p?.release());
      performers = [];
      sky.forEach((l) => { l.life = 0; l.m.visible = false; });
      if (root) root.visible = false;
    },

    action: {
      label: 'Give the lantern a wish',
      use() {
        const p = ctx.player.position;
        sparks.fountain(v3(p.x, p.y + 1.4, p.z), 0xffc24a, { count: 80, power: 7, spread: 0.7, gravity: 3, life: 2.4 });
        ctx.audio.sfx('magic');
        ctx.ui.subtitle('The Night Bell', 'Noted. Tell a person, then tell the sky. Manners.', 4);
      },
    },
  };
}
