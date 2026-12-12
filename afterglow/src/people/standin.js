// Procedural plush stand-in for a mascot whose GLB does not exist yet.
// Faces +Z, feet at y = 0, about 2.15 m tall. Animated by damping joints towards pose targets.
import * as THREE from 'three';
import { CAST } from './data.js';
import { damp, webURL } from './util.js';

const LOOKS = {
  knight: { hair: '#f4c95a', eye: '#3f8fd8', dress: '#f4eee6', trim: '#e6b455', accent: '#b01c34', leg: '#f4eee6', boot: '#e6b455' },
  roxy: { hair: '#ff3f9f', eye: '#8b4dff', dress: '#191420', trim: '#ff4fb4', accent: '#7b2cbf', leg: '#3a2c38', boot: '#141018' },
  witch: { hair: '#a51630', eye: '#9c2348', dress: '#4b1d6b', trim: '#e6b455', accent: '#2c1040', leg: '#1b1422', boot: '#4b1d6b' },
  pirate: { hair: '#1fa6a8', eye: '#5a5ad0', dress: '#8d1530', trim: '#e6b455', accent: '#f4eee6', leg: '#2b2230', boot: '#5a3320' },
  princess: { hair: '#ff9ccb', eye: '#d8457f', dress: '#f7b3d1', trim: '#e6b455', accent: '#fff1e4', leg: '#fbf5f0', boot: '#e0588f' },
  valkyrie: { hair: '#c8341f', eye: '#3a8f6a', dress: '#c9ced9', trim: '#e6b455', accent: '#2f4fa8', leg: '#2a2740', boot: '#aab0be' },
};

const SKIN = '#ffe0cf';

function mat(color, opts = {}) {
  return new THREE.MeshStandardMaterial({
    color, roughness: 0.88, metalness: 0,
    emissive: new THREE.Color(color).multiplyScalar(0.14), ...opts,
  });
}

function faceTexture(look) {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  const eye = (x, flip) => {
    g.fillStyle = '#fff';
    g.beginPath(); g.ellipse(x, 128, 26, 33, 0, 0, 7); g.fill();
    g.fillStyle = look.eye;
    g.beginPath(); g.ellipse(x, 134, 20, 27, 0, 0, 7); g.fill();
    g.fillStyle = '#24102a';
    g.beginPath(); g.ellipse(x, 136, 10, 16, 0, 0, 7); g.fill();
    g.fillStyle = '#fff';
    g.beginPath(); g.arc(x - 7, 120, 7, 0, 7); g.fill();
    g.beginPath(); g.arc(x + 8, 148, 3.5, 0, 7); g.fill();
    g.strokeStyle = '#3a1830';
    g.lineWidth = 9; g.lineCap = 'round';
    g.beginPath(); g.moveTo(x - 28 * flip, 112); g.quadraticCurveTo(x, 84, x + 30 * flip, 106); g.stroke();
  };
  eye(78, 1);
  eye(178, -1);
  g.fillStyle = 'rgba(255,90,130,0.42)';
  g.beginPath(); g.ellipse(52, 180, 24, 13, 0, 0, 7); g.fill();
  g.beginPath(); g.ellipse(204, 180, 24, 13, 0, 0, 7); g.fill();
  g.strokeStyle = '#8c2346';
  g.lineWidth = 6;
  g.beginPath(); g.moveTo(112, 190); g.quadraticCurveTo(128, 208, 144, 190); g.stroke();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export function buildStandin(id) {
  const look = LOOKS[id] || LOOKS.knight;
  const root = new THREE.Group();
  const M = {
    skin: mat(SKIN), hair: mat(look.hair), dress: mat(look.dress), trim: mat(look.trim, { roughness: 0.35, metalness: 0.6 }),
    accent: mat(look.accent, { side: THREE.DoubleSide }), leg: mat(look.leg), boot: mat(look.boot),
  };
  const add = (parent, geo, material, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => {
    const m = new THREE.Mesh(geo, material);
    m.position.set(x, y, z);
    m.rotation.set(rx, ry, rz);
    parent.add(m);
    return m;
  };
  const ball = (r, w = 18, h = 12) => new THREE.SphereGeometry(r, w, h);
  const capsule = (r, l) => new THREE.CapsuleGeometry(r, l, 4, 10);
  const joint = (parent, x, y, z) => {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    parent.add(g);
    return g;
  };

  const hips = joint(root, 0, 0.82, 0);
  const legs = [-1, 1].map((s) => {
    const leg = joint(hips, s * 0.12, 0, 0);
    add(leg, capsule(0.085, 0.56), M.leg, 0, -0.38, 0);
    add(leg, ball(0.12), M.boot, 0, -0.73, 0.045).scale.set(1, 0.75, 1.35);
    return leg;
  });

  const torso = joint(hips, 0, 0, 0);
  add(torso, new THREE.CylinderGeometry(0.14, 0.2, 0.46, 14), M.dress, 0, 0.27, 0);
  add(torso, ball(0.17), M.dress, 0, 0.4, 0.01).scale.set(1.15, 0.75, 0.9);
  add(torso, new THREE.TorusGeometry(0.17, 0.028, 8, 24), M.trim, 0, 0.1, 0, Math.PI / 2);
  const gown = id === 'witch' || id === 'princess';
  if (id !== 'valkyrie') { // she wears her own pleats, added below
    add(torso, new THREE.CylinderGeometry(0.17, gown ? 0.56 : 0.34, gown ? 0.46 : 0.22, 22, 1, true), M.dress, 0, gown ? -0.12 : -0.01, 0);
    add(torso, new THREE.TorusGeometry(gown ? 0.56 : 0.34, 0.025, 6, 32), M.trim, 0, gown ? -0.35 : -0.12, 0, Math.PI / 2);
  }

  const arms = [-1, 1].map((s) => {
    const arm = joint(torso, s * 0.23, 0.45, 0);
    add(arm, ball(0.095), id === 'knight' ? M.trim : M.dress, 0, 0, 0);
    if (id === 'valkyrie') add(arm, capsule(0.066, 0.12), M.dress, 0, -0.35, 0);
    add(arm, capsule(0.055, 0.38), M.skin, 0, -0.25, 0);
    add(arm, ball(0.08), id === 'witch' ? M.accent : id === 'knight' ? M.trim : M.skin, 0, -0.5, 0);
    return arm;
  });

  // head: about a third of the whole figure, mascot style
  const head = joint(torso, 0, 0.56, 0);
  add(head, ball(0.34, 30, 22), M.skin, 0, 0.3, 0);
  const faceGeo = new THREE.SphereGeometry(0.343, 24, 18, Math.PI / 2 - 0.95, 1.9, 0.95, 1.4);
  add(head, faceGeo, new THREE.MeshStandardMaterial({
    map: faceTexture(look), transparent: true, roughness: 0.8, emissive: '#ffffff', emissiveIntensity: 0.12,
    polygonOffset: true, polygonOffsetFactor: -2,
  }), 0, 0.3, 0);
  // hair cap (back and top) and fringe
  add(head, new THREE.SphereGeometry(0.375, 26, 18, Math.PI * 0.8, Math.PI * 1.4, 0, 2.2), M.hair, 0, 0.31, -0.012);
  add(head, new THREE.SphereGeometry(0.368, 26, 12, 0, Math.PI * 2, 0, 0.92), M.hair, 0, 0.32, 0);
  for (let i = -2; i <= 2; i++) {
    add(head, new THREE.ConeGeometry(0.075, 0.2, 8), M.hair, i * 0.11, 0.5 - Math.abs(i) * 0.015, 0.29 - Math.abs(i) * 0.03, Math.PI + 0.15, 0, i * 0.12);
  }

  const sway = []; // soft parts that lag behind the body
  if (id === 'knight') {
    const tail = joint(head, 0.33, 0.45, -0.1);
    add(tail, ball(0.07), M.accent, 0, 0, 0);
    add(tail, new THREE.ConeGeometry(0.09, 0.17, 4), M.accent, 0.1, 0.03, 0, 0, 0, -1.3);
    for (let i = 0; i < 5; i++) add(tail, ball(0.17 - i * 0.022), M.hair, 0.1 + i * 0.025, -0.12 - i * 0.17, -0.02);
    sway.push(tail);
    const cape = joint(torso, 0, 0.48, -0.15);
    add(cape, new THREE.CylinderGeometry(0.22, 0.5, 1.05, 16, 4, true, Math.PI * 0.65, Math.PI * 0.7), M.accent, 0, -0.52, 0.12);
    sway.push(cape);
    add(head, new THREE.TorusGeometry(0.27, 0.02, 6, 24, Math.PI), M.trim, 0, 0.48, 0.14, -0.5);
  } else if (id === 'roxy') {
    for (let i = 0; i < 11; i++) {
      const a = (i / 11) * Math.PI * 2;
      add(head, new THREE.ConeGeometry(0.09, 0.34, 6), M.hair, Math.cos(a) * 0.23, 0.62, Math.sin(a) * 0.2 - 0.08, Math.sin(a) * 0.9 - 0.4, 0, -Math.cos(a) * 0.9);
    }
    for (const s of [-1, 1]) add(head, new THREE.TorusGeometry(0.085, 0.028, 8, 18), M.trim, s * 0.11, 0.56, 0.27, -0.55);
    const tail = joint(head, -0.2, 0.55, -0.22);
    for (let i = 0; i < 4; i++) add(tail, new THREE.ConeGeometry(0.14 - i * 0.02, 0.34, 7), i % 2 ? M.accent : M.hair, -i * 0.05, -i * 0.16, -0.08, Math.PI - 0.3);
    sway.push(tail);
  } else if (id === 'witch') {
    const hat = joint(head, 0, 0.57, -0.03);
    hat.rotation.set(-0.16, 0, 0.1);
    add(hat, new THREE.CylinderGeometry(0.62, 0.62, 0.035, 32), M.dress, 0, 0, 0);
    add(hat, new THREE.TorusGeometry(0.6, 0.022, 6, 40), M.trim, 0, 0, 0, Math.PI / 2);
    add(hat, new THREE.ConeGeometry(0.28, 0.5, 20), M.dress, 0, 0.24, 0);
    add(hat, new THREE.TorusGeometry(0.255, 0.03, 8, 28), M.trim, 0, 0.07, 0, Math.PI / 2);
    add(hat, ball(0.055), mat('#ff2e55'), 0, 0.09, 0.27);
    const locks = joint(head, 0, 0.25, -0.2);
    for (let i = -1; i <= 1; i++) add(locks, capsule(0.12, 0.55), M.hair, i * 0.18, -0.28, -0.04, 0.12, 0, i * 0.12);
    sway.push(locks);
  } else if (id === 'pirate') {
    const hat = joint(head, 0, 0.6, -0.02);
    add(hat, ball(0.25), M.dress, 0, 0.06, 0).scale.set(1.1, 0.7, 1);
    add(hat, new THREE.CylinderGeometry(0.5, 0.42, 0.07, 3), M.dress, 0, 0, 0, 0, 0, 0);
    add(hat, new THREE.TorusGeometry(0.46, 0.022, 6, 3), M.trim, 0, 0.04, 0, -Math.PI / 2, 0, -Math.PI / 2);
    add(hat, ball(0.06), M.accent, 0, 0.09, 0.25);
    const locks = joint(head, 0, 0.25, -0.2);
    for (let i = -1; i <= 1; i++) add(locks, capsule(0.12, 0.6), M.hair, i * 0.19, -0.3, -0.03, 0.1, 0, i * 0.15);
    sway.push(locks);
    const coat = joint(torso, 0, 0.1, -0.08);
    add(coat, new THREE.CylinderGeometry(0.22, 0.46, 0.8, 18, 3, true, Math.PI * 0.45, Math.PI * 1.1), M.accent.clone(), 0, -0.34, 0.05);
    coat.children[0].material.color.set(look.dress);
    sway.push(coat);
    for (const s of [-1, 1]) add(torso, ball(0.11), M.trim, s * 0.25, 0.52, 0).scale.set(1.3, 0.45, 1.1);
  } else if (id === 'valkyrie') {
    const steel = mat('#d5dae6', { roughness: 0.32, metalness: 0.65 });
    // blue pleated skirt: flat-shaded facets with alternating radius
    const pleats = new THREE.CylinderGeometry(0.2, 0.42, 0.34, 36, 1, true);
    const pp = pleats.attributes.position;
    for (let i = 0; i < pp.count; i++) {
      if (pp.getY(i) < 0 && (i % 37) % 2) {
        pp.setX(i, pp.getX(i) * 0.86);
        pp.setZ(i, pp.getZ(i) * 0.86);
      }
    }
    pleats.computeVertexNormals();
    add(torso, pleats, mat(look.accent, { side: THREE.DoubleSide, flatShading: true }), 0, -0.07, 0);
    add(torso, ball(0.18), steel, 0, 0.38, 0.035).scale.set(1.12, 0.85, 0.9);
    for (const s of [-1, 1]) add(torso, ball(0.12), steel, s * 0.26, 0.51, 0).scale.set(1.25, 0.7, 1.1);
    const locks = joint(head, 0, 0.3, -0.2);
    for (let i = -1; i <= 1; i++) add(locks, capsule(0.125, 0.62), M.hair, i * 0.17, -0.32, -0.05, 0.14, 0, i * 0.13);
    sway.push(locks);
    add(head, new THREE.TorusGeometry(0.35, 0.022, 6, 28, Math.PI), steel, 0, 0.42, 0.06, -0.35);
    for (const s of [-1, 1]) add(head, new THREE.ConeGeometry(0.06, 0.22, 4), M.trim, s * 0.34, 0.52, 0.03, 0, 0, -s * 0.7);
    // sword slung across her back
    const sword = joint(torso, 0, 0.18, -0.24);
    sword.rotation.z = 0.7;
    add(sword, new THREE.BoxGeometry(0.075, 0.82, 0.025), steel, 0, -0.16, 0);
    add(sword, new THREE.BoxGeometry(0.28, 0.05, 0.05), M.trim, 0, 0.27, 0);
    add(sword, new THREE.CylinderGeometry(0.025, 0.025, 0.2, 8), mat('#5a3320'), 0, 0.39, 0);
    add(sword, ball(0.042), M.trim, 0, 0.5, 0);
  } else if (id === 'princess') {
    for (const s of [-1, 1]) {
      const curl = joint(head, s * 0.36, 0.36, -0.06);
      for (let i = 0; i < 5; i++) add(curl, new THREE.TorusGeometry(0.115 - i * 0.012, 0.055, 8, 16), M.hair, s * 0.03, -i * 0.14, 0, Math.PI / 2 - 0.25, i * 0.5, 0);
      sway.push(curl);
    }
    const crown = joint(head, 0, 0.69, -0.02);
    add(crown, new THREE.CylinderGeometry(0.15, 0.13, 0.08, 20, 1, true), M.trim, 0, 0, 0);
    for (let i = 0; i < 7; i++) {
      const a = (i / 7) * Math.PI * 2;
      add(crown, new THREE.ConeGeometry(0.03, 0.12, 6), M.trim, Math.sin(a) * 0.145, 0.09, Math.cos(a) * 0.145);
    }
    add(crown, ball(0.035), mat('#ff2e6a'), 0, 0.01, 0.15);
    const train = joint(torso, 0, 0.05, -0.15);
    add(train, new THREE.CylinderGeometry(0.2, 0.7, 0.82, 20, 3, true, Math.PI * 0.6, Math.PI * 0.8), M.accent, 0, -0.4, 0.1);
    sway.push(train);
  }

  // ---- pose animation ----
  const J = { py: 0, ry: 0, tx: 0, tz: 0, hx: 0, hz: 0, lx: 0, lz: 0, rx: 0, rz: 0, llx: 0, rlx: 0 };
  const cur = { ...J };
  let phase = 0;

  function target(name, t) {
    const p = { ...J, lz: -0.28, rz: 0.28 };
    const s = Math.sin;
    switch (name) {
      case 'walk':
        p.llx = s(phase) * 0.55; p.rlx = -p.llx; p.lx = -p.llx * 0.7; p.rx = p.llx * 0.7;
        p.py = Math.abs(s(phase)) * 0.05; p.tz = s(phase) * 0.05;
        break;
      case 'wave':
        p.rz = 2.55 + s(t * 9) * 0.28; p.hz = -0.14; p.tz = -0.03;
        break;
      case 'cheer':
        p.lz = -2.6 + s(t * 8) * 0.2; p.rz = 2.6 - s(t * 8) * 0.2; p.py = Math.abs(s(t * 6)) * 0.14; p.hx = -0.15;
        break;
      case 'blowkiss':
        if ((t % 2.4) < 1.0) { p.rx = -1.9; p.rz = -0.35; p.hx = 0.12; } else { p.rx = -1.45; p.rz = 0.35; p.hx = -0.1; p.hz = 0.2; }
        break;
      case 'curtsy':
        p.py = -0.15; p.tx = 0.2; p.hx = 0.2; p.lz = -0.85; p.rz = 0.85; p.llx = -0.2; p.rlx = 0.4;
        break;
      case 'bow':
        p.tx = 0.62; p.hx = 0.15; p.rx = -0.9; p.rz = -0.35; p.lz = -0.6;
        break;
      case 'beckon':
        p.rx = -1.35 + s(t * 7) * 0.4; p.rz = 0.25; p.hz = -0.18; p.tz = -0.05;
        break;
      case 'giggle':
        p.rx = -1.9; p.rz = -0.5; p.hz = 0.18; p.hx = 0.08 + s(t * 14) * 0.04; p.py = Math.abs(s(t * 12)) * 0.025;
        break;
      case 'dance':
        p.py = Math.abs(s(t * 5)) * 0.1; p.tz = s(t * 5) * 0.2; p.ry = s(t * 1.7) * 0.9; p.hz = -s(t * 5) * 0.15;
        p.lz = -1.4 - s(t * 5) * 1.0; p.rz = 1.4 - s(t * 5) * 1.0; p.llx = Math.max(0, s(t * 5)) * -0.5; p.rlx = Math.max(0, -s(t * 5)) * -0.5;
        break;
      case 'pose':
        p.rz = 2.1; p.rx = -0.5; p.lz = -0.9; p.lx = 0.2; p.hz = -0.22; p.tz = 0.08; p.rlx = 0.35; p.ry = 0.18;
        break;
      case 'shy':
        p.lx = -0.55; p.rx = -0.55; p.lz = 0.18; p.rz = -0.18; p.hx = 0.22; p.hz = 0.24; p.ry = s(t * 2.2) * 0.22;
        break;
      default: // idle
        p.py = s(t * 2) * 0.012; p.tz = s(t * 0.9) * 0.025; p.hz = s(t * 0.7) * 0.07;
        p.lx = s(t * 1.3) * 0.05; p.rx = -p.lx;
    }
    return p;
  }

  return {
    group: root,
    head,
    /** look = extra head rotation applied on top of the pose */
    update(name, t, dt, speed, lookYaw, lookPitch) {
      phase += dt * (3.2 + speed * 3.2);
      const p = target(name, t);
      const rate = name === 'walk' ? 18 : 9;
      for (const k in J) cur[k] = damp(cur[k], p[k], rate, dt);
      hips.position.y = 0.82 + cur.py;
      hips.rotation.y = cur.ry;
      torso.rotation.set(cur.tx, 0, cur.tz);
      head.rotation.set(cur.hx - lookPitch, lookYaw - cur.ry * 0.6, cur.hz);
      arms[0].rotation.set(cur.lx, 0, cur.lz);
      arms[1].rotation.set(cur.rx, 0, cur.rz);
      legs[0].rotation.x = cur.llx;
      legs[1].rotation.x = cur.rlx;
      for (let i = 0; i < sway.length; i++) {
        sway[i].rotation.x = damp(sway[i].rotation.x, speed * 0.2 + Math.sin(t * 1.8 + i) * 0.04, 5, dt);
        sway[i].rotation.z = damp(sway[i].rotation.z, -cur.tz * 0.8 + Math.sin(t * 1.4 + i * 2) * 0.035, 4, dt);
      }
    },
  };
}

/** Framed poster on a little gilt easel, shown next to a stand-in. */
export function buildPoster(id, color) {
  const g = new THREE.Group();
  const gold = new THREE.MeshStandardMaterial({ color: '#e6b455', metalness: 0.8, roughness: 0.3, emissive: '#3a2608' });
  const frame = new THREE.Mesh(new THREE.BoxGeometry(1.16, 1.66, 0.06), gold);
  frame.position.y = 1.45;
  g.add(frame);
  for (const s of [-1, 1]) {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.035, 0.75, 8), gold);
    leg.position.set(s * 0.45, 0.33, 0);
    leg.rotation.z = s * 0.12;
    g.add(leg);
  }
  const mat2 = new THREE.MeshBasicMaterial({ color, toneMapped: false });
  const pic = new THREE.Mesh(new THREE.PlaneGeometry(1.06, 1.56), mat2);
  pic.position.set(0, 1.45, 0.035);
  g.add(pic);
  new THREE.TextureLoader().load(webURL(`assets/art/poster_${id}.jpg`), (t) => {
    t.colorSpace = THREE.SRGBColorSpace;
    mat2.map = t;
    mat2.color.set('#d8d0dc');
    mat2.needsUpdate = true;
  }, undefined, () => {
    const card = document.createElement('canvas');
    card.width = 256;
    card.height = 376;
    const c = card.getContext('2d');
    c.fillStyle = '#26093a';
    c.fillRect(0, 0, 256, 376);
    c.fillStyle = color;
    c.fillRect(12, 12, 232, 352);
    c.textAlign = 'center';
    c.fillStyle = '#fff3dc';
    c.shadowColor = '#12001c';
    c.shadowBlur = 8;
    c.font = '34px Didot, Georgia, serif';
    c.fillText(CAST[id]?.short || 'Nocturne', 128, 196, 220);
    c.font = 'italic 18px Cochin, Georgia, serif';
    c.fillText('NOCTURNE', 128, 232);
    const t = new THREE.CanvasTexture(card);
    t.colorSpace = THREE.SRGBColorSpace;
    mat2.map = t;
    mat2.color.set('#d8d0dc');
    mat2.needsUpdate = true;
  });
  return g;
}
