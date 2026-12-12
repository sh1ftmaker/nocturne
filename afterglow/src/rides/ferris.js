// The Violet Wheel: twelve upright cabins and a long look from the top.
import * as THREE from 'three';
import {
  TAU, clamp, lerp, smooth, v3, UP, mesh, box, cyl, stdMat, glowMat, glowSprite, glowPoints, goldMat,
  markOf, nodeOf, cloneDynMany, localBox, thaw, stow, groundAt, onGround,
} from './kit.js';

const COUNT = 12;
const BOTTOM = -Math.PI / 2;
const RISE = 28, HOLD = 13, FALL = 26;

/**
 * Which way the wheel faces: the horizontal unit vector along its axle, pointing at the side one boards and
 * looks out from. The land says so with the yaw of its marks (a mark's yaw turns about the vertical, as
 * everywhere): DYN "ferris_wheel" yaw 0 is the wheel as first modelled, axle east-west with its face to the
 * east, and the capture tools turn that yaw with the geometry; RIDE "ferris" looks at the wheel from the
 * boarding side. A wheel raised some other way is believed over its marks: the axle is the direction its
 * model is thin in.
 */
function facing(dyn, boarding, wheelNode, axle, R) {
  const fromDyn = dyn ? v3(Math.cos(dyn.yaw), 0, -Math.sin(dyn.yaw)) : null;
  const fromRide = boarding ? v3(-Math.sin(boarding.yaw), 0, -Math.cos(boarding.yaw)) : null;
  if (!wheelNode) return (dyn && dyn.yaw ? fromDyn : fromRide) || fromDyn || v3(1, 0, 0);
  // how thick the model is along a direction (the rim is 2R across, the wheel a few metres deep)
  const pts = [];
  const p = v3();
  wheelNode.updateWorldMatrix(true, true);
  wheelNode.traverse((o) => {
    const pos = o.isMesh && o.geometry?.attributes?.position;
    if (!pos) return;
    const step = Math.max(1, Math.floor(pos.count / 4000));
    for (let i = 0; i < pos.count; i += step) pts.push(p.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld).sub(axle).clone());
  });
  if (!pts.length) return fromDyn || fromRide || v3(1, 0, 0);
  const thick = (n) => { let a = Infinity, b = -Infinity; for (const q of pts) { const d = q.dot(n); a = Math.min(a, d); b = Math.max(b, d); } return b - a; };
  const thin = (n) => n && thick(n) < R * 0.7;
  if (thin(fromDyn)) return fromDyn;
  if (thin(fromRide)) return fromRide;
  // neither mark agrees with the model: find the axle in it, and face the boarding side
  let best = v3(1, 0, 0), least = Infinity;
  for (let k = 0; k < 36; k++) {
    const n = v3(Math.cos((k / 36) * Math.PI), 0, -Math.sin((k / 36) * Math.PI));
    const d = thick(n);
    if (d < least) { least = d; best = n; }
  }
  const side = boarding ? v3().subVectors(boarding.pos, axle).dot(best) : (fromRide || fromDyn).dot(best);
  if (side < 0) best.negate();
  console.warn('[ferris] the yaw of DYN "ferris_wheel" / RIDE "ferris" does not match the wheel\'s model: '
    + `its axle runs along (${best.x.toFixed(2)}, ${best.z.toFixed(2)}); set the marks' yaw to match`);
  return best;
}

export function createFerris(ctx) {
  // the land raises the wheel: the DYN group's origin (or its mark) is the axle
  const wheelNode = nodeOf(ctx, 'DYN__ferris_wheel');
  const dyn = markOf(ctx, 'DYN', 'ferris_wheel');
  const boarding = markOf(ctx, 'RIDE', 'ferris');
  if (!wheelNode && !dyn) {
    console.warn('[ferris] no DYN "ferris_wheel" in the hexwood data: The Violet Wheel is not raised');
    return null;
  }
  const root = new THREE.Group();
  root.name = 'rides_ferris';
  ctx.scene.add(root);

  const R = Number(dyn?.props?.radius) || 18;
  const axle = v3();
  if (wheelNode) { thaw(wheelNode); wheelNode.getWorldPosition(axle); }
  else axle.copy(dyn.pos);
  // the cobbles the wheel stands on: where one boards, else the ground under the lowest cabin
  const cobbles = boarding ? boarding.pos.y : groundAt(ctx, axle.x, axle.z, axle.y - R);
  // the wheel's own frame: `out` along the axle (towards the boarding side), `along` level in its plane
  const out = facing(dyn, boarding, wheelNode, axle, R);
  const along = v3().crossVectors(out, UP).normalize();
  const turned = new THREE.Quaternion().setFromAxisAngle(UP, Math.atan2(-out.z, out.x));
  const spin = new THREE.Quaternion();

  const gold = goldMat();
  let wheel = wheelNode;
  if (!wheel) {
    wheel = new THREE.Group();
    wheel.position.copy(axle);
    wheel.quaternion.copy(turned);
    const iron = stdMat(0x4b1d6b, { metalness: 0.6, emissive: 0x1a0830 });
    for (const x of [-1.3, 1.3]) {
      mesh(new THREE.TorusGeometry(R, 0.2, 8, 72), gold, x, 0, 0, wheel).rotation.y = Math.PI / 2;
      mesh(new THREE.TorusGeometry(R * 0.55, 0.14, 6, 48), iron, x, 0, 0, wheel).rotation.y = Math.PI / 2;
      for (let i = 0; i < COUNT; i++) {
        const a = BOTTOM + (i / COUNT) * TAU;
        const spoke = cyl(0.1, 0.1, R, iron, x, (Math.sin(a) * R) / 2, (Math.cos(a) * R) / 2, wheel, 6);
        spoke.rotation.x = Math.PI / 2 - a;
      }
    }
    root.add(wheel);
    const top = v3(), foot = v3(), up = v3(0, 1, 0);
    for (const x of [-2.4, 2.4]) {
      for (const z of [-8, 8]) {
        top.copy(axle).addScaledVector(out, x);
        onGround(ctx, foot.copy(top).addScaledVector(along, z), 0, cobbles);
        const leg = cyl(0.35, 0.5, top.distanceTo(foot), iron, 0, 0, 0, root, 8);
        leg.position.copy(top).add(foot).multiplyScalar(0.5);
        leg.quaternion.setFromUnitVectors(up, top.clone().sub(foot).normalize());
      }
    }
  }
  const wheelBase = wheel.quaternion.clone();

  // Chasing bulbs around the rim.
  const lights = new THREE.Group();
  lights.position.copy(axle);
  lights.quaternion.copy(turned);
  root.add(lights);
  const bulbSets = [0xff4fb4, 0xffcf6e, 0xb06bff].map((color, set) => {
    const pts = [];
    for (let i = 0; i < 144; i++) {
      if (i % 3 !== set) continue;
      const a = (i / 144) * TAU;
      pts.push(v3(1.65, Math.sin(a) * (R + 0.25), Math.cos(a) * (R + 0.25)));
    }
    for (let i = 0; i < 12; i++) {
      const a = BOTTOM + (i / 12) * TAU;
      for (let r = 3 + set; r < R - 4; r += 3) pts.push(v3(1.5, Math.sin(a) * r, Math.cos(a) * r));
    }
    const p = glowPoints(pts, color, 0.65, 0.9);
    lights.add(p);
    return p;
  });

  // Cabins.
  const source = nodeOf(ctx, 'DYN__gondola');
  let floorY = -2.7, width = 2.2;
  if (source) {
    const b = localBox(source);
    if (!b.isEmpty()) {
      floorY = clamp(b.min.y + 0.18, -3.6, -1.8);
      width = clamp(Math.min(b.max.x - b.min.x, b.max.z - b.min.z), 1.6, 3.4);
    }
    stow(source);
  }
  const standIn = (i) => {
    const g = new THREE.Group();
    const velvet = stdMat([0x8d1530, 0x4b1d6b, 0xd2457f][i % 3], { emissive: 0x16040f });
    cyl(1.25, 1.1, 1.0, velvet, 0, -2.3, 0, g, 12);
    cyl(0.15, 1.45, 0.7, velvet, 0, -0.55, 0, g, 12);
    for (let k = 0; k < 4; k++) {
      const a = (k / 4) * TAU + TAU / 8;
      cyl(0.04, 0.04, 1.35, gold, Math.cos(a) * 1.1, -1.35, Math.sin(a) * 1.1, g, 6);
    }
    cyl(0.04, 0.04, 0.5, gold, 0, -0.05, 0, g, 6);
    return g;
  };
  const copies = source ? cloneDynMany(source, COUNT, root) : null; // one draw per material for all cabins
  const cabins = [];
  for (let i = 0; i < COUNT; i++) {
    const c = copies ? copies[i] : standIn(i);
    const lamp = glowSprite(0xffcf8a, 1.3, 0.7);
    lamp.position.y = floorY + 1.9;
    c.add(lamp);
    c.userData.lamp = lamp;
    root.add(c);
    cabins.push(c);
  }

  // The open cabin the rider actually sits in, so nothing blocks the view.
  const rig = new THREE.Group();
  rig.visible = false;
  rig.quaternion.copy(turned);
  root.add(rig);
  const half = clamp(width / 2, 0.95, 1.4);
  const velvet = stdMat(0x4b1d6b, { emissive: 0x140620, roughness: 0.9 });
  cyl(half * 1.15, half * 1.05, 0.14, velvet, 0, floorY - 0.07, 0, rig, 28);
  const rail = mesh(new THREE.TorusGeometry(half * 1.12, 0.045, 8, 40), gold, 0, floorY + 0.92, 0, rig);
  rail.rotation.x = Math.PI / 2;
  for (let k = 0; k < 8; k++) {
    const a = (k / 8) * TAU + TAU / 16;
    cyl(0.025, 0.025, 0.92, gold, Math.cos(a) * half * 1.12, floorY + 0.46, Math.sin(a) * half * 1.12, rig, 6);
    if (k % 2 === 0) {
      cyl(0.03, 0.03, 1.45, gold, Math.cos(a) * half * 1.12, floorY + 1.6, Math.sin(a) * half * 1.12, rig, 6);
    }
  }
  mesh(new THREE.ConeGeometry(half * 1.35, 0.5, 24, 1, true),
    stdMat(0x8d1530, { side: THREE.DoubleSide, emissive: 0x22040c }), 0, floorY + 2.55, 0, rig);
  for (let k = 0; k < 20; k++) {
    const a = (k / 20) * TAU;
    const b = glowSprite(0xffcf6e, 0.16, 0.9);
    b.position.set(Math.cos(a) * half * 1.3, floorY + 2.3, Math.sin(a) * half * 1.3);
    rig.add(b);
  }
  const curtains = [-1, 1].map((side) => {
    const m = mesh(new THREE.CylinderGeometry(half * 1.1, half * 1.1, 1.5, 24, 1, true, side < 0 ? Math.PI : 0, Math.PI),
      stdMat(0x6a1240, { side: THREE.DoubleSide, emissive: 0x1c0310 }), 0, floorY + 1.6, 0, rig);
    m.visible = false;
    return m;
  });

  let theta = 0;
  let ride = null;
  const cabinPos = (i, to = v3()) => {
    const a = BOTTOM + (i / COUNT) * TAU - theta;
    return to.copy(axle).addScaledVector(UP, Math.sin(a) * R).addScaledVector(along, Math.cos(a) * R);
  };

  function pose(t) {
    // the wheel turns about its axle, wherever that points
    spin.setFromAxisAngle(out, theta);
    wheel.quaternion.copy(spin).multiply(wheelBase);
    lights.quaternion.copy(spin).multiply(turned);
    cabins.forEach((c, i) => {
      cabinPos(i, c.position);
      c.quaternion.setFromAxisAngle(out, Math.sin(t * 1.1 + i * 1.7) * 0.025);
    });
    bulbSets.forEach((b, i) => { b.material.opacity = 0.45 + 0.55 * Math.max(0, Math.sin(t * 3 - (i * TAU) / 3)); });
  }

  return {
    id: 'ferris',
    pos: boarding ? v3().copy(boarding.pos) : onGround(ctx, v3().copy(axle).addScaledVector(out, 6), 0, cobbles),
    choices: [{ label: 'Get in', value: 'go' }],

    ambient(dt, t) {
      if (ride) { bulbSets.forEach((b, i) => { b.material.opacity = 0.45 + 0.55 * Math.max(0, Math.sin(t * 3 - (i * TAU) / 3)); }); return; }
      theta = (theta + dt * 0.055) % TAU;
      pose(t);
    },

    start(session) {
      // the cabin nearest the bottom
      let best = 0, err = Infinity;
      for (let i = 0; i < COUNT; i++) {
        const e = Math.abs(Math.atan2(Math.sin((i / COUNT) * TAU - theta), Math.cos((i / COUNT) * TAU - theta)));
        if (e < err) { err = e; best = i; }
      }
      theta = (best / COUNT) * TAU;
      ride = { cabin: best, t: 0, theta0: theta, said: new Set(), curtain: false };
      cabins[best].visible = false;
      rig.visible = true;
      if (session.company) rig.scale.setScalar(1.35);
      curtains.forEach((c) => { c.visible = false; });
      session.say('Delyth Glynn', 'Up we go. Don\'t rock it.', 4);
      session.sfx('bell');
    },

    step(dt, t, session) {
      const r = ride;
      r.t += dt;
      const ease = (k) => k * k * (3 - 2 * k);
      let turn;
      if (r.t < RISE) turn = ease(r.t / RISE) * Math.PI;
      else if (r.t < RISE + HOLD) turn = Math.PI + Math.sin(((r.t - RISE) / HOLD) * Math.PI) * 0.015;
      else turn = Math.PI + ease(clamp((r.t - RISE - HOLD) / FALL, 0, 1)) * Math.PI;
      theta = r.theta0 + turn;
      pose(t);
      rig.position.copy(cabins[r.cabin].position);
      const pivot = cabins[r.cabin].position;
      if (session.company) { // at the rail beside you, in the roomier cabin
        rig.position.y += floorY * (1 - rig.scale.y);
        session.seat('stand', pivot.clone().addScaledVector(UP, floorY).addScaledVector(out, 0.6).addScaledVector(along, 0.85),
          out.clone().addScaledVector(along, -0.75), UP);
      }

      const once = (key, at, fn) => { if (r.t >= at && !r.said.has(key)) { r.said.add(key); fn(); } };
      once('mid', 12, () => session.say('Delyth Glynn', 'That\'s the whole park under us. The plaza and all five lands.', 4.5));
      once('top', RISE - 0.8, () => {
        session.sfx('magic');
        session.title('The Top of the Wheel', 'All of Nocturne.', 6);
        ctx.bus.emit('ferris:top', {});
      });
      once('sun', RISE + 4, () => session.say('Delyth Glynn', 'Last of the sunset. Make a wish, quick.', 5.5));
      once('down', RISE + HOLD + 3, () => session.say('Delyth Glynn', 'Going down. That was the best bit.', 4.5));

      const atTop = smooth(RISE - 7, RISE, r.t) * (1 - smooth(RISE + HOLD, RISE + HOLD + 7, r.t));
      const eye = pivot.clone().addScaledVector(out, session.company ? -0.45 : 0.3).addScaledVector(UP, floorY + (session.company ? 1.62 : 1.5));
      if (session.company) eye.addScaledVector(along, -0.35);
      const pan = atTop * Math.sin((r.t - RISE) * 0.25) * 0.65;
      const fwd = v3().addScaledVector(out, Math.cos(pan)).addScaledVector(along, Math.sin(pan)).setY(lerp(-0.08, -0.26, atTop)).normalize();
      session.view(eye, fwd, UP, atTop * 9);
      session.hud(`${Math.max(0, Math.round(eye.y - cobbles))} m above the cobbles`, r.t / (RISE + HOLD + FALL));
      return r.t >= RISE + HOLD + FALL + 0.5;
    },

    action: {
      label: () => (ride?.curtain ? 'Open the curtain' : 'Close the curtain'),
      use(session) {
        if (!ride) return;
        ride.curtain = !ride.curtain;
        curtains.forEach((c) => { c.visible = ride.curtain; });
        session.sfx('whoosh', { volume: 0.4 });
        session.say('Delyth Glynn', ride.curtain ? 'Curtain shut. Just us, then.' : 'Curtain open. There\'s the park again.', 3);
      },
    },

    stop() {
      if (ride) cabins[ride.cabin].visible = true;
      rig.visible = false;
      rig.scale.setScalar(1);
      ride = null;
    },

    // a cabin for two, driven by modules/dates.js (a mascot needs a roomier one)
    companion: {
      begin() {
        if (ride) return null;
        let best = 0, err = Infinity;
        for (let i = 0; i < COUNT; i++) {
          const e = Math.abs(Math.atan2(Math.sin((i / COUNT) * TAU - theta), Math.cos((i / COUNT) * TAU - theta)));
          if (e < err) { err = e; best = i; }
        }
        theta = (best / COUNT) * TAU;
        ride = { cabin: best, theta0: theta, companion: true };
        cabins[best].visible = false;
        rig.visible = true;
        rig.scale.setScalar(1.35);
        curtains.forEach((c) => { c.visible = false; });
        return { floorY, forward: out.clone() };
      },
      /** angle 0 = boarding, PI = the top. Returns the cabin pivot; its floor is floorY below. */
      turn(angle, t) {
        theta = ride.theta0 + angle;
        pose(t);
        rig.position.copy(cabins[ride.cabin].position);
        rig.position.y += floorY * (1 - rig.scale.y);
        return cabins[ride.cabin].position;
      },
      end() {
        if (ride) cabins[ride.cabin].visible = true;
        rig.visible = false;
        rig.scale.setScalar(1);
        ride = null;
      },
    },
  };
}
