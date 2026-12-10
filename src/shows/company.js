// The people of the shows: headline mascots (borrowed from the mascots module), instanced adult
// extras (faceless, like the park's guests), and a few staging helpers.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { TAU, rand, v3, glowPoints, safe, groundAt } from '../rides/kit.js';

const OWNER = 'shows';

// ---------------------------------------------------------------- headliners

/**
 * Ask a mascot to perform. Returns a handle, or null when she is busy (for example walking with
 * the guest); callers simply try again later.
 */
export function createCompany(ctx) {
  const own = new Map(); // only used when there is no mascots module

  function understudy(id) {
    let entry = own.get(id);
    if (entry) return entry;
    entry = { group: new THREE.Group(), actor: null };
    own.set(id, entry);
    ctx.scene.add(entry.group);
    import('../people/actor.js')
      .then(async ({ Actor }) => {
        const actor = new Actor(id, '#ff8fc4');
        await actor.load(ctx.world);
        entry.actor = actor;
        entry.group.add(actor.root);
      })
      .catch((e) => console.warn(`[shows] no performer for ${id}`, e));
    return entry;
  }

  return function borrow(id, pos, yaw, anim = 'idle') {
    const api = ctx.mascots;
    if (api?.hold) {
      if (!api.hold(id, OWNER, { pos, yaw, anim })) return null;
      const m = api.get(id);
      return {
        place(p, y) {
          if (m.state === 'held') {
            m.pos.copy(p);
            m.holdYaw = y;
          } else if (m.state === 'talk') m.pos.y = groundAt(ctx, m.pos.x, m.pos.z, m.pos.y); // step down to talk
        },
        play(a, opts) { if (m.state === 'held') api.play(id, a, opts); },
        update() {},
        release() { api.release(id, OWNER); },
      };
    }
    const u = understudy(id);
    u.group.visible = true;
    u.group.position.copy(pos);
    u.group.rotation.y = yaw;
    let wanted = anim;
    let applied = false;
    return {
      place(p, y) { u.group.position.copy(p); u.group.rotation.y = y; },
      play(a) { wanted = a; applied = false; },
      update(dt) {
        if (!u.actor) return;
        if (!applied) { u.actor.play(wanted, { seconds: 600 }); applied = true; }
        u.actor.update(dt, ctx.camera.position);
      },
      release() { u.group.visible = false; },
    };
  };
}

// ---------------------------------------------------------------- extras

const _m = new THREE.Matrix4();
const _local = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _qa = new THREE.Quaternion();
const _e = new THREE.Euler();
const _p = new THREE.Vector3();
const _s = new THREE.Vector3(1, 1, 1);
const _zero = new THREE.Matrix4().makeScale(0, 0, 0);

const lathe = (pts) => new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), 10);

/**
 * `count` simple adult figures drawn with instancing. staff: 'lantern' | 'lance' | 'glow' | null
 */
export class Crowd {
  constructor(parent, count, { colors = [0x4b1d6b, 0x2a1c44, 0x6a1240], staff = null, plume = null } = {}) {
    this.count = count;
    this.staff = staff;
    this.group = new THREE.Group();
    parent.add(this.group);
    const cloth = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.65, emissive: 0x120a1c });
    const dark = new THREE.MeshStandardMaterial({ color: 0x1c1428, roughness: 0.7 });
    const skin = new THREE.MeshStandardMaterial({ color: 0xb98a74, roughness: 0.8 });
    const make = (geo, mat, n) => {
      const mesh = new THREE.InstancedMesh(geo, mat, n);
      mesh.frustumCulled = false;
      this.group.add(mesh);
      return mesh;
    };
    this.body = make(lathe([[0.01, 0.8], [0.27, 0.82], [0.17, 1.12], [0.23, 1.38], [0.1, 1.53], [0.01, 1.55]]), cloth, count);
    this.head = make(new THREE.SphereGeometry(0.13, 12, 10), skin, count);
    const leg = new THREE.CapsuleGeometry(0.075, 0.7, 3, 8).translate(0, -0.42, 0);
    this.legs = make(leg, dark, count * 2);
    const arm = new THREE.CapsuleGeometry(0.052, 0.48, 3, 8).translate(0, -0.28, 0);
    this.arms = make(arm, cloth, count * 2);
    const c = new THREE.Color();
    for (let i = 0; i < count; i++) {
      c.set(colors[i % colors.length]);
      this.body.setColorAt(i, c);
      this.arms.setColorAt(i * 2, c);
      this.arms.setColorAt(i * 2 + 1, c);
    }
    if (plume) {
      this.plume = make(new THREE.ConeGeometry(0.09, 0.34, 8), new THREE.MeshStandardMaterial({ color: plume, emissive: plume, emissiveIntensity: 0.3 }), count);
    }
    if (staff) {
      const len = staff === 'glow' ? 0.4 : staff === 'lance' ? 2.5 : 2.1;
      const mat = staff === 'glow'
        ? new THREE.MeshBasicMaterial({ color: new THREE.Color(0x69f0ff).multiplyScalar(2.4) })
        : new THREE.MeshStandardMaterial({ color: 0xe6b455, metalness: 0.8, roughness: 0.3, emissive: 0x3a2405 });
      this.rod = make(new THREE.CylinderGeometry(0.025, 0.025, len, 6), mat, count);
      this.rodLength = len;
      if (staff !== 'glow') {
        const tip = staff === 'lantern'
          ? new THREE.SphereGeometry(0.2, 12, 10)
          : new THREE.ConeGeometry(0.07, 0.3, 8);
        const tipMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffffff).multiplyScalar(staff === 'lantern' ? 1.7 : 1.2) });
        this.tip = make(tip, tipMat, count);
        const tints = staff === 'lantern' ? [0xffb454, 0xff6fb0, 0xc89bff] : [0xffe0a0];
        for (let i = 0; i < count; i++) this.tip.setColorAt(i, c.set(tints[i % tints.length]));
        if (staff === 'lantern') {
          this.halo = glowPoints(Array.from({ length: count }, () => v3()), 0xffa45c, 1.5, 0.55);
          this.halo.frustumCulled = false;
          this.group.add(this.halo);
        }
      }
    }
    for (let i = 0; i < count; i++) this.hide(i);
  }

  hide(i) {
    for (const [mesh, per] of [[this.body, 1], [this.head, 1], [this.legs, 2], [this.arms, 2], [this.rod, 1], [this.tip, 1], [this.plume, 1]]) {
      if (!mesh) continue;
      for (let k = 0; k < per; k++) mesh.setMatrixAt(i * per + k, _zero);
      mesh.instanceMatrix.needsUpdate = true;
    }
    if (this.halo) this.halo.geometry.attributes.position.setXYZ(i, 0, -999, 0);
  }

  part(mesh, index, x, y, z, rx = 0, rz = 0) {
    _qa.setFromEuler(_e.set(rx, 0, rz));
    _local.compose(_p.set(x, y, z), _qa, _s);
    mesh.setMatrixAt(index, _local.premultiply(_m));
    mesh.instanceMatrix.needsUpdate = true;
  }

  /** swing: leg swing (rad). arms: 0 hang .. 1 raised. wave: extra side sway. */
  set(i, pos, yaw, { swing = 0, arms = 0, wave = 0 } = {}) {
    _q.setFromAxisAngle(_p.set(0, 1, 0), yaw);
    _m.compose(pos, _q, _s);
    const world = _m;
    this.part(this.body, i, 0, 0, 0, 0, wave * 0.08);
    this.part(this.head, i, -wave * 0.08, 1.68, 0);
    this.part(this.legs, i * 2, -0.11, 0.88, 0, swing);
    this.part(this.legs, i * 2 + 1, 0.11, 0.88, 0, -swing);
    const raise = arms * 2.7;
    const carrying = !!this.rod;
    this.part(this.arms, i * 2, -0.27, 1.42, 0, -swing * 0.7, -0.1 - raise - wave * 0.4);
    this.part(this.arms, i * 2 + 1, 0.27, 1.42, 0, carrying ? -1.1 : swing * 0.7, carrying ? 0.1 : 0.1 + raise - wave * 0.4);
    if (this.plume) this.part(this.plume, i, 0, 1.92, -0.02, -0.25);
    if (this.rod) {
      const glow = this.staff === 'glow';
      const baseY = glow ? 1.45 + arms * 0.5 : 0.35;
      const cy = baseY + this.rodLength / 2;
      const tilt = glow ? wave * 0.7 : wave * 0.05;
      this.part(this.rod, i, 0.32, cy, 0.32, 0, tilt);
      if (this.tip) {
        const ty = baseY + this.rodLength + 0.12;
        this.part(this.tip, i, 0.32 - Math.sin(tilt) * this.rodLength / 2, ty, 0.32);
        if (this.halo) {
          _p.set(0.32, ty, 0.32).applyMatrix4(world);
          this.halo.geometry.attributes.position.setXYZ(i, _p.x, _p.y, _p.z);
          this.halo.geometry.attributes.position.needsUpdate = true;
        }
      }
    }
  }
}

// ---------------------------------------------------------------- staging helpers

/** Local frame of a stage: +Z is towards the audience. */
export function stageFrame(pos, yaw) {
  const q = new THREE.Quaternion().setFromAxisAngle(v3(0, 1, 0), yaw);
  return {
    pos, yaw,
    at: (x, y, z) => v3(x, y, z).applyQuaternion(q).add(pos),
    group(parent) {
      const g = new THREE.Group();
      g.position.copy(pos);
      g.rotation.y = yaw;
      parent.add(g);
      return g;
    },
  };
}

/** Merge the plain meshes of a static prop group by material to save draw calls. */
export function bake(group) {
  safe('bake', () => {
    group.updateMatrixWorld(true);
    const inv = group.matrixWorld.clone().invert();
    const byMat = new Map();
    const done = [];
    group.traverse((o) => {
      if (!o.isMesh || o.isInstancedMesh || o.userData.live) return;
      const g = (o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone());
      g.applyMatrix4(inv.clone().multiply(o.matrixWorld));
      if (!byMat.has(o.material)) byMat.set(o.material, []);
      byMat.get(o.material).push(g);
      done.push(o);
    });
    for (const [mat, geos] of byMat) {
      const merged = mergeGeometries(geos, false);
      if (!merged) throw new Error('could not merge');
      group.add(new THREE.Mesh(merged, mat));
    }
    done.forEach((o) => o.removeFromParent());
  });
  return group;
}

/** Tumbling confetti. */
export class Confetti {
  constructor(parent, count = 500, floor = 0.07) {
    this.floor = floor;
    this.mesh = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.09, 0.14),
      new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), count);
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    parent.add(this.mesh);
    const c = new THREE.Color();
    const tints = [0xff4fb4, 0xffcf5a, 0xb06bff, 0xfdf6f0, 0x69f0ff];
    this.bits = [];
    for (let i = 0; i < count; i++) {
      this.mesh.setColorAt(i, c.set(tints[i % tints.length]));
      this.bits.push({ p: v3(), v: v3(), r: v3(), life: 0 });
      this.mesh.setMatrixAt(i, _zero);
    }
    this.alive = 0;
  }

  burst(origin, spread = 4) {
    this.bits.forEach((b) => {
      b.p.copy(origin).add(v3(rand(-1, 1), rand(-0.5, 0.5), rand(-1, 1)));
      b.v.set(rand(-spread, spread), rand(1, 7), rand(-spread, spread));
      b.r.set(rand(0, TAU), rand(0, TAU), rand(2, 8));
      b.life = rand(3.5, 6);
    });
    this.alive = 6;
    this.mesh.visible = true;
  }

  update(dt) {
    if (this.alive <= 0) return;
    this.alive -= dt;
    this.bits.forEach((b, i) => {
      b.life -= dt;
      if (b.life <= 0) { this.mesh.setMatrixAt(i, _zero); return; }
      b.v.multiplyScalar(Math.max(0, 1 - 1.6 * dt));
      b.v.y -= 2.6 * dt;
      b.p.addScaledVector(b.v, dt);
      if (b.p.y < this.floor) { b.p.y = this.floor; b.v.set(0, 0, 0); }
      else b.r.x += b.r.z * dt;
      _q.setFromEuler(_e.set(b.r.x, b.r.y, b.r.x * 0.5));
      this.mesh.setMatrixAt(i, _local.compose(b.p, _q, _s));
    });
    this.mesh.instanceMatrix.needsUpdate = true;
    if (this.alive <= 0) this.mesh.visible = false;
  }
}

/** A theatrical light beam hanging from its apex; point it with aim(). */
export function beam(color, length, radius, opacity = 0.13) {
  const geo = new THREE.ConeGeometry(radius, length, 20, 1, true).translate(0, -length / 2, 0);
  const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({
    uniforms: { uColor: { value: new THREE.Color(color) }, uOpacity: { value: opacity }, uLength: { value: length } },
    vertexShader: 'varying float vDown; uniform float uLength; void main() { vDown = -position.y / uLength; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform vec3 uColor; uniform float uOpacity; varying float vDown;
      void main() {
        gl_FragColor = vec4(uColor * uOpacity * (1.0 - vDown * 0.85), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, fog: false,
  }));
  const dir = v3();
  const down = v3(0, -1, 0);
  /** target in the same space as the beam's position */
  m.userData.aim = (target) => m.quaternion.setFromUnitVectors(down, dir.copy(target).sub(m.position).normalize());
  m.userData.live = true;
  m.frustumCulled = false;
  return m;
}
