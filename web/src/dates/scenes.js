// Staging for each one-to-one moment: where the two of you are, what your hands do, and the
// cameras. Every position hangs off a mark or off the ride that is carrying you.
import * as THREE from 'three';
import { glowSprite } from '../rides/kit.js';
import { aimLimb, restLimbs } from './hands.js';
import { yawTo } from '../people/util.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const dirOf = (yaw, out = V()) => out.set(Math.sin(yaw), 0, Math.cos(yaw));
/** Left hand side of someone facing yaw. */
const leftOf = (yaw, out = V()) => out.set(Math.cos(yaw), 0, -Math.sin(yaw));
const SOLE = 0.04;
const HIP = 0.9; // the avatar's hips above its feet

function treatProp() {
  const g = new THREE.Group();
  const paper = new THREE.MeshStandardMaterial({ color: 0xf6e2c4, roughness: 0.8 });
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.1, 0.24, 14, 1, true), paper);
  cone.rotation.x = Math.PI;
  cone.position.y = 0.02;
  g.add(cone);
  const colors = [0xff5fa8, 0xffb347, 0xb06bff, 0xff3d6e, 0xffd76a];
  colors.forEach((c, i) => {
    const a = (i / colors.length) * Math.PI * 2;
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.048, 12, 10), new THREE.MeshStandardMaterial({ color: c, roughness: 0.25, emissive: c, emissiveIntensity: 0.25 }));
    m.position.set(Math.cos(a) * 0.05, 0.15 + (i % 2) * 0.025, Math.sin(a) * 0.05);
    g.add(m);
  });
  const shine = glowSprite(0xffd08a, 0.45, 0.45);
  shine.position.y = 0.18;
  g.add(shine);
  return g;
}

/**
 * kit = { ctx, router, m, right, left, sit, hand }. Returns
 * { anchor, shot(name, pos, look) -> fov, povEye, povYaw, update(dt, t, step), dispose(), shots }
 */
export function createStage(kit, dest) {
  const { ctx, router, m, right, left, sit, hand } = kit;
  const player = ctx.player;
  const limbs = () => player.limbs;
  const avatar = player.avatar;
  const anchor = V();
  const props = [];
  let time = 0;
  let sitting = false;

  const her = { yaw: 0 };
  const me = { pos: V(), yaw: 0, seatY: null };

  /** Put her somewhere; `seat` is the height of the seat under her, or null to stand. */
  function placeHer(x, y, z, yaw, seat = null) {
    her.yaw = yaw;
    m.yaw = yaw;
    m.root.rotation.y = yaw;
    if (seat === null) {
      m.pos.set(x, y + SOLE, z);
      return;
    }
    m.pos.set(x, seat + 0.17 - sit.hipHeight(), z);
  }

  function placeMe(x, y, z, yaw, seat = null) {
    me.yaw = yaw;
    me.seatY = seat;
    me.pos.set(x, seat === null ? y : seat - 0.48, z);
    player.position.copy(me.pos);
    avatar.position.set(x, seat === null ? y : seat + 0.1 - HIP, z);
    avatar.rotation.y = yaw;
    const l = limbs();
    if (l.legL) {
      l.legL.rotation.x = seat === null ? 0 : -1.45;
      l.legR.rotation.x = seat === null ? 0 : -1.45;
    }
  }

  function sitDown() {
    if (sitting) return;
    sitting = true;
    sit.on = true;
    if (sit.clip) m.actor.play('sit', { seconds: 1e9 });
  }

  const myEye = (out) => out.copy(me.pos).setY(me.seatY === null ? me.pos.y + player.eyeHeight : me.seatY + 0.78);
  const herHead = (out) => m.actor.headPosition(out);

  const _h = V();
  const _a = V();
  const _b = V();
  const _f = V();
  const _s = V();

  /** Cameras shared by every moment. `face` = the way the pair looks, `mid` between them. */
  function standardShot(name, face, mid, pos, look, { two = 3.7, height = 1.75, wide = 5.6 } = {}) {
    const aspect = Math.max(1, 1.3 / Math.max(0.4, ctx.camera.aspect));
    herHead(_h);
    _s.copy(m.pos).sub(me.pos).setY(0).normalize(); // from me towards her
    if (name === 'wide') {
      pos.copy(mid).addScaledVector(face, wide * aspect).addScaledVector(_s, -1.1);
      pos.y += height + 0.7;
      look.copy(mid).setY(mid.y + 0.85);
      return 44;
    }
    if (name === 'her') {
      pos.copy(_h).addScaledVector(face, 2.15 * aspect).addScaledVector(_s, -0.95);
      pos.y = _h.y - 0.05;
      look.copy(_h).addScaledVector(_s, -0.12);
      look.y = _h.y - 0.42;
      return 40;
    }
    pos.copy(mid).addScaledVector(face, two * aspect).addScaledVector(_s, -0.45);
    pos.y += height;
    look.copy(mid).setY(mid.y + 0.92);
    return 43;
  }

  const stage = {
    anchor,
    shots: ['two', 'her', 'pov', 'wide'],
    /** Whether cameras may be pushed out of walls (not at the top of a wheel). */
    grounded: true,
    povEye: myEye,
    povYaw: () => yawTo(me.pos, m.pos),
    povPitch: 0,
    update() {},
    dispose() {},
  };

  // ------------------------------------------------------------ the nook: a bench for two
  function nook() {
    const n = dest.nook;
    const seat = n.pos.y + 0.59;
    const face = dirOf(n.yaw);
    sitDown();
    stage.update = () => {
      const a = n.local(0.53, 0, -0.52);
      const b = n.local(-0.5, 0, -0.52);
      placeHer(a.x, n.pos.y, a.z, n.yaw - 0.28, seat);
      placeMe(b.x, n.pos.y, b.z, n.yaw + 0.22, seat);
      anchor.copy(n.local(0, 0, -0.5));
      // her hand finds yours on the cushion
      right.target.copy(n.local(0.02, 0.72, -0.28));
      right.want = 1;
      aimLimb(limbs().armL, right.target);
      hand.set(n.local(-0.38, 0.92, -0.42), right.palm, { sleeve: false });
    };
    stage.shot = (name, pos, look) => standardShot(name, face, anchor, pos, look, { two: 3.5, height: 1.6, wide: 5.4 });
    stage.povYaw = () => n.yaw + 0.85;
    stage.povPitch = -0.08;
  }

  // ------------------------------------------------------------ a slow dance
  function dance() {
    const n = dest.nook;
    const centre = n.local(0, 0, 0.75);
    centre.y = n.pos.y;
    const face = dirOf(n.yaw);
    let turn = n.yaw + Math.PI / 2;
    const clasp = V();
    stage.update = (dt) => {
      turn += dt * 0.2;
      const away = dirOf(turn, _a);
      const sway = Math.sin(time * 1.5);
      const side = leftOf(turn, _b);
      const hx = centre.x + away.x * 0.5 + side.x * sway * 0.07;
      const hz = centre.z + away.z * 0.5 + side.z * sway * 0.07;
      const mx = centre.x - away.x * 0.46 + side.x * sway * 0.07;
      const mz = centre.z - away.z * 0.46 + side.z * sway * 0.07;
      placeHer(hx, centre.y + Math.abs(sway) * 0.025, hz, turn + Math.PI);
      placeMe(mx, centre.y + Math.abs(sway) * 0.02, mz, turn);
      anchor.copy(centre);
      const l = limbs();
      l.legL.rotation.x = sway * 0.14;
      l.legR.rotation.x = -sway * 0.14;
      // one pair of hands held out to the side, her other hand on your shoulder
      leftOf(turn, _s); // my left is her right
      clasp.copy(centre).addScaledVector(_s, 0.52);
      clasp.y = centre.y + 1.33;
      right.target.copy(clasp);
      right.want = 1;
      left.target.set(mx - _s.x * 0.24, centre.y + 1.46, mz - _s.z * 0.24);
      left.want = 1;
      aimLimb(l.armL, right.palm);
      aimLimb(l.armR, _f.set(hx + _s.x * 0.2, centre.y + 1.16, hz + _s.z * 0.2));
      hand.set(_a.set(mx + _s.x * 0.32, centre.y + 1.08, mz + _s.z * 0.32), right.palm);
    };
    stage.shot = (name, pos, look) => {
      if (name === 'her') {
        herHead(_h);
        const away = dirOf(turn, _a);
        pos.copy(_h).addScaledVector(away, -2.1).addScaledVector(leftOf(turn, _b), -0.85);
        pos.y = _h.y + 0.05;
        look.copy(_h);
        look.y -= 0.38;
        keepInFront(pos, n);
        return 40;
      }
      const swing = Math.sin(time * 0.18) * 0.7 + (name === 'wide' ? -0.35 : 0.2);
      const r = name === 'wide' ? 6 : 3.9;
      pos.copy(centre).addScaledVector(dirOf(n.yaw + swing, _a), r);
      pos.y = centre.y + (name === 'wide' ? 2.5 : 1.8);
      look.copy(centre).setY(centre.y + 1.05);
      return 43;
    };
    stage.povYaw = () => yawTo(me.pos, m.pos);
    stage.povPitch = 0.08;
    stage.face = face;
  }

  function keepInFront(pos, n) {
    const local = n.group.worldToLocal(pos.clone());
    if (local.z < -1.05 || Math.abs(local.x) > 1.75) {
      local.z = Math.max(local.z, -1.05);
      local.x = THREE.MathUtils.clamp(local.x, -1.75, 1.75);
      pos.copy(n.group.localToWorld(local));
    }
  }

  // ------------------------------------------------------------ the big wheel
  function wheel() {
    const ride = dest.ride.companion;
    const cab = ride.begin();
    if (!cab) return false;
    const face = cab.forward.clone().normalize();
    const faceYaw = Math.atan2(face.x, face.z);
    let angle = 0.12;
    const targets = { arrive: 0.8, beat0: 1.6, reply0: 2.1, beat1: Math.PI, reply1: Math.PI, close: Math.PI };
    const floor = V();
    const velvet = new THREE.MeshStandardMaterial({ color: 0x8d1f5a, roughness: 0.85 });
    const seatMesh = new THREE.Group();
    const cushion = new THREE.Mesh(new THREE.BoxGeometry(2.05, 0.14, 0.62), velvet);
    cushion.position.set(0, 0.45, -0.42);
    const back = new THREE.Mesh(new THREE.BoxGeometry(2.05, 0.6, 0.1), velvet);
    back.position.set(0, 0.82, -0.78);
    seatMesh.add(cushion, back);
    seatMesh.rotation.y = faceYaw;
    ctx.scene.add(seatMesh);
    props.push(seatMesh);
    sitDown();
    stage.grounded = false;
    stage.shots = ['two', 'her', 'pov', 'view', 'wide'];
    stage.update = (dt, t, step) => {
      const goal = targets[step] ?? Math.PI;
      const gap = goal - angle;
      angle += Math.sign(gap) * Math.min(Math.abs(gap), dt * Math.min(0.2, Math.abs(gap) * 0.3 + 0.035));
      floor.copy(ride.turn(angle, t));
      floor.y += cab.floorY;
      seatMesh.position.copy(floor);
      const lf = leftOf(faceYaw, _b);
      const at = (side, fwd, out) => out.copy(floor).addScaledVector(lf, side).addScaledVector(face, fwd);
      const seat = floor.y + 0.54;
      at(0.5, -0.34, _a);
      placeHer(_a.x, floor.y, _a.z, faceYaw - 0.3, seat);
      at(-0.48, -0.34, _a);
      placeMe(_a.x, floor.y, _a.z, faceYaw + 0.25, seat);
      at(0, -0.34, anchor);
      at(0.02, -0.08, right.target).y = floor.y + 0.68;
      right.want = 1;
      aimLimb(limbs().armL, right.target);
      hand.set(at(-0.38, -0.2, _f).setY(floor.y + 0.9), right.palm, { sleeve: false });
    };
    stage.shot = (name, pos, look) => {
      if (name === 'view') {
        pos.copy(anchor).addScaledVector(face, -1.7);
        pos.y += 2.35;
        look.copy(anchor).addScaledVector(face, 14).setY(anchor.y - 3.4);
        return 62;
      }
      if (name === 'wide') {
        pos.copy(anchor).addScaledVector(face, 7).addScaledVector(leftOf(faceYaw, _b), 3.5);
        pos.y += 2.2;
        look.copy(anchor).setY(anchor.y + 0.4);
        return 46;
      }
      return standardShot(name, face, anchor, pos, look, { two: 3.1, height: 1.62 });
    };
    stage.povYaw = () => faceYaw;
    stage.povPitch = -0.2;
    stage.dispose = () => ride.end();
    return true;
  }

  // ------------------------------------------------------------ a rowing boat
  function boat() {
    const ride = dest.ride.companion;
    if (!ride.begin()) return false;
    let travelled = 0;
    let hull = ride.advance(0, 0);
    const face = V();
    const side = V();
    const oarMat = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.6 });
    const oars = [-1, 1].map((s) => {
      const g = new THREE.Group();
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 1.9, 8), oarMat);
      shaft.rotation.z = Math.PI / 2;
      shaft.position.x = s * 0.75;
      const blade = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.02, 0.18), oarMat);
      blade.position.x = s * 1.72;
      g.add(shaft, blade);
      ctx.scene.add(g);
      props.push(g);
      return g;
    });
    sitDown();
    stage.grounded = false;
    stage.update = (dt, t) => {
      travelled += dt * 0.85;
      hull = ride.advance(travelled, t);
      face.set(0, 0, 1).applyQuaternion(hull.quaternion).setY(0).normalize();
      const yaw = Math.atan2(face.x, face.z);
      const seat = hull.position.y + 0.46;
      const along = (d, out) => out.copy(hull.position).addScaledVector(face, d);
      along(0.78, _a);
      placeHer(_a.x, hull.position.y, _a.z, yaw + Math.PI, seat);
      along(-0.8, _a);
      placeMe(_a.x, hull.position.y, _a.z, yaw, seat);
      along(0, anchor);
      along(0.12, right.target).y = seat + 0.46;
      right.want = 1;
      aimLimb(limbs().armL, right.target);
      aimLimb(limbs().armR, right.target, 0.5);
      hand.set(along(-0.5, _f).setY(seat + 0.5), right.palm);
      oars.forEach((o, i) => {
        o.position.copy(hull.position).setY(hull.position.y + 0.5);
        o.rotation.set(0, yaw + Math.sin(t * 1.4) * 0.25 * (i ? 1 : -1), (i ? -1 : 1) * 0.16);
      });
    };
    stage.shot = (name, pos, look) => {
      side.set(face.z, 0, -face.x);
      herHead(_h);
      if (name === 'her') {
        pos.copy(_h).addScaledVector(face, -2.1).addScaledVector(side, 0.8);
        pos.y = _h.y + 0.08;
        look.copy(_h).setY(_h.y - 0.38);
        return 40;
      }
      const r = name === 'wide' ? 7 : 3.9;
      pos.copy(anchor).addScaledVector(side, r).addScaledVector(face, name === 'wide' ? -3 : -1.2);
      pos.y += name === 'wide' ? 3.4 : 2;
      look.copy(anchor).setY(anchor.y + 1.05);
      return 44;
    };
    stage.povYaw = () => Math.atan2(face.x, face.z);
    stage.povPitch = 0.02;
    stage.dispose = () => ride.end();
    return true;
  }

  // ------------------------------------------------------------ the carousel
  function carousel() {
    const ride = dest.ride.companion;
    if (!ride.begin()) return false;
    const mine = { pos: V(), forward: V(), out: V() };
    const hers = { pos: V(), forward: V(), out: V() };
    sitDown();
    stage.grounded = false;
    stage.update = (dt) => {
      ride.turn(dt);
      ride.seat(0, mine);
      ride.seat(1, hers);
      placeHer(hers.pos.x, hers.pos.y, hers.pos.z, Math.atan2(hers.forward.x, hers.forward.z), hers.pos.y);
      placeMe(mine.pos.x, mine.pos.y, mine.pos.z, Math.atan2(mine.forward.x, mine.forward.z), mine.pos.y);
      anchor.copy(mine.pos).lerp(hers.pos, 0.5);
      right.target.copy(hers.pos).lerp(mine.pos, 0.35);
      right.target.y = hers.pos.y + 0.55;
      right.want = 1;
      aimLimb(limbs().armL, right.target);
      hand.show(false);
    };
    stage.shot = (name, pos, look) => {
      herHead(_h);
      if (name === 'her') {
        pos.copy(_h).addScaledVector(hers.out, 1.9).addScaledVector(hers.forward, 1);
        pos.y = _h.y - 0.05;
        look.copy(_h).setY(_h.y - 0.4);
        return 42;
      }
      const wide = name === 'wide';
      _a.copy(mine.out).add(hers.out).normalize();
      pos.copy(anchor).addScaledVector(_a, wide ? 8 : 4.3);
      pos.y += wide ? 2.2 : 1.15;
      look.copy(anchor).setY(anchor.y + 0.5);
      return wide ? 46 : 48;
    };
    stage.povYaw = () => yawTo(mine.pos, hers.pos);
    stage.povPitch = 0.05;
    stage.dispose = () => ride.end();
    return true;
  }

  // ------------------------------------------------------------ a shared treat at a stall
  function treat() {
    const mark = dest.mark;
    const face = dirOf(mark.yaw); // from the counter towards the customer
    const side = leftOf(mark.yaw);
    const prop = treatProp();
    ctx.scene.add(prop);
    props.push(prop);
    const spot = (s, out) => {
      out.copy(mark.pos).addScaledVector(side, s).addScaledVector(face, 0.35);
      if (!router.free(out.x, mark.pos.y, out.z, 0.35)) ctx.world.collide(out, 0.4);
      return out;
    };
    const a = spot(0.55, V());
    const b = spot(-0.55, V());
    stage.update = () => {
      placeHer(a.x, mark.pos.y, a.z, yawTo(a, b) + 0.4);
      placeMe(b.x, mark.pos.y, b.z, yawTo(b, a) - 0.35);
      anchor.copy(a).lerp(b, 0.5);
      anchor.y = mark.pos.y;
      right.target.copy(anchor).addScaledVector(face, 0.22).addScaledVector(side, 0.08);
      right.target.y = mark.pos.y + 1.4;
      right.want = 1;
      prop.position.copy(right.palm).y += 0.05;
      _a.copy(right.palm).addScaledVector(side, -0.1).y -= 0.07;
      aimLimb(limbs().armL, _a);
      hand.set(_f.copy(me.pos).addScaledVector(side, 0.35).setY(mark.pos.y + 1.12), _a);
    };
    stage.shot = (name, pos, look) => standardShot(name, face, anchor, pos, look, { two: 3.4, height: 1.7, wide: 5.2 });
    stage.povPitch = -0.02;
    return true;
  }

  // ------------------------------------------------------------ a photograph together
  function photo() {
    const mark = dest.mark;
    const view = dirOf(mark.yaw); // the way the camera looks
    const face = view.clone().negate();
    const faceYaw = mark.yaw + Math.PI;
    const side = leftOf(faceYaw);
    const a = mark.pos.clone().addScaledVector(side, 0.48);
    const b = mark.pos.clone().addScaledVector(side, -0.46).addScaledVector(face, 0.12);
    m.actor.play('pose', { seconds: 1e9 });
    stage.update = () => {
      placeHer(a.x, mark.pos.y, a.z, faceYaw - 0.15);
      placeMe(b.x, mark.pos.y, b.z, faceYaw + 0.15);
      anchor.copy(mark.pos);
      left.want = 0;
      right.target.copy(anchor).addScaledVector(face, 0.1);
      right.target.y = mark.pos.y + 1.12;
      right.want = 1;
      aimLimb(limbs().armL, right.palm);
      hand.set(_f.copy(b).addScaledVector(side, 0.3).setY(mark.pos.y + 1.05), right.palm, { sleeve: false });
    };
    stage.shot = (name, pos, look) => standardShot(name, face, anchor, pos, look, { two: 3.8, height: 1.55, wide: 5.6 });
    stage.povPitch = 0;
    return true;
  }

  const ok = { nook, dance, wheel, boat, carousel, treat, photo }[dest.type]() !== false;
  if (!ok) return null;

  const run = stage.update;
  stage.update = (dt, t, step) => {
    time += dt;
    run(dt, t, step);
  };
  const leave = stage.dispose;
  stage.dispose = () => {
    leave();
    sit.on = false;
    right.want = left.want = 0;
    right.weight = left.weight = 0;
    hand.show(false);
    for (const p of props) p.removeFromParent();
    restLimbs(limbs());
    avatar.visible = false;
    m.actor.play('idle');
  };
  return stage;
}
