// The guest's own body while the guest is in control: one free rigid body per body part of a trained model,
// with that model's collision shapes and masses, made to follow a pose the game sends (the walk and run clips
// on the guest's skeleton) by setting the velocities that reach it at the end of each substep. Contacts with
// the characters are real: within a substep the solver trades momentum by mass, and the next substep the
// drive takes the part back to its pose, no faster than ACCEL. What the contacts took from the parts in a
// control step (the impulse the guest received) is summed for the game. Runs in the physics worker.
// Physics frame: Z-up, metres. No gravity, no ground, no collisions between its own parts.
import { DT, BIT_CHAR, BIT_PUPPET, makeShape, setTf, setVec } from './character.js';

// m/s^2 a part's velocity may be changed by to get back to its pose, and rad/s^2 for turning (tune())
export const DRIVE = { accel: 250, spin: 400 };
// The shins and feet touch nothing: swung at a walk they would kick other characters' legs from under them.
// (A run-in still takes their feet: worker.js trip.)
const NO_CONTACT = /shin|foot/;
const SNAP = 1.0;       // metres off its pose: the part is put there instead of driven
const LEAD_MAX = 0.15;  // seconds a pose is carried forward (or back) along its velocity at most

export function createPuppet(w, model) {
  const { PhysX, physics, E } = w;
  const shapeFlags = new PhysX.PxShapeFlags(E.SHAPE_FLAGS);
  const filter = new PhysX.PxFilterData(BIT_PUPPET, BIT_CHAR, 0, 0);
  const none = new PhysX.PxFilterData(BIT_PUPPET, 0, 0, 0);
  const parts = [];
  for (const body of model.bodies) {
    const actor = physics.createRigidDynamic(setTf(w, [0, 0, -100], [0, 0, 0, 1]));
    for (const geom of body.geoms) {
      const shape = makeShape(w, geom, shapeFlags);
      if (!shape) continue;
      shape.setSimulationFilterData(NO_CONTACT.test(body.name) ? none : filter);
      actor.attachShape(shape);
    }
    if (body.mass && body.inertia && body.com) {
      actor.setMass(body.mass);
      actor.setMassSpaceInertiaTensor(new PhysX.PxVec3(body.inertia[0], body.inertia[1], body.inertia[2]));
      actor.setCMassLocalPose(setTf(w, body.com, [0, 0, 0, 1]));
    } else PhysX.PxRigidBodyExt.prototype.updateMassAndInertia(actor, 1000);
    actor.setActorFlag(PhysX.PxActorFlagEnum.eDISABLE_GRAVITY, true);
    actor.setRigidBodyFlag(PhysX.PxRigidBodyFlagEnum.eENABLE_SPECULATIVE_CCD, true);
    actor.setLinearDamping(0);
    actor.setAngularDamping(0);
    actor.setMaxDepenetrationVelocity(3);
    actor.setSolverIterationCounts(4, 1);
    if (typeof actor.setSleepThreshold === 'function') actor.setSleepThreshold(0);
    parts.push({ actor, mass: actor.getMass(), set: [0, 0, 0] });
  }
  const n = parts.length;
  // the pose to follow, physics frame: per part position 3, quaternion 4, velocity 3, angular velocity 3
  const target = new Float32Array(n * 13);
  const p = {
    parts, target, mass: parts.reduce((s, q) => s + q.mass, 0),
    has: false,           // a pose has come
    t: 0,                 // the simulation time the pose is for
    inScene: false,
    j: [0, 0, 0],         // impulse received this control step (N s)
    peak: 0,              // largest impulse in one substep this control step
    sub: 0,               // impulse in the last substep
    vel: [0, 0, 0],       // velocity the drive gave the pelvis
  };

  // Pose from the game: Float32Array, 13 floats per part in the game frame (as physics.js drive()).
  p.setTarget = (d, t) => {
    for (let i = 0; i < n; i++) {
      const a = i * 13, o = i * 13;
      target[o] = d[a]; target[o + 1] = -d[a + 2]; target[o + 2] = d[a + 1];
      target[o + 3] = d[a + 3]; target[o + 4] = -d[a + 5]; target[o + 5] = d[a + 4]; target[o + 6] = d[a + 6];
      target[o + 7] = d[a + 7]; target[o + 8] = -d[a + 9]; target[o + 9] = d[a + 8];
      target[o + 10] = d[a + 10]; target[o + 11] = -d[a + 12]; target[o + 12] = d[a + 11];
    }
    p.t = t;
    p.has = true;
  };

  // where part i should be at simulation time t: [x, y, z, qx, qy, qz, qw]
  const at = new Float64Array(7);
  function poseAt(i, t) {
    const o = i * 13;
    const dt = Math.max(-LEAD_MAX, Math.min(LEAD_MAX, t - p.t));
    at[0] = target[o] + target[o + 7] * dt;
    at[1] = target[o + 1] + target[o + 8] * dt;
    at[2] = target[o + 2] + target[o + 9] * dt;
    // turn by the angular velocity over dt, then the pose's rotation
    const wx = target[o + 10] * dt, wy = target[o + 11] * dt, wz = target[o + 12] * dt;
    const ang = Math.hypot(wx, wy, wz);
    let rx = 0, ry = 0, rz = 0, rw = 1;
    if (ang > 1e-6) { const s = Math.sin(ang / 2) / ang; rx = wx * s; ry = wy * s; rz = wz * s; rw = Math.cos(ang / 2); }
    const qx = target[o + 3], qy = target[o + 4], qz = target[o + 5], qw = target[o + 6];
    at[3] = rw * qx + rx * qw + ry * qz - rz * qy;
    at[4] = rw * qy - rx * qz + ry * qw + rz * qx;
    at[5] = rw * qz + rx * qy - ry * qx + rz * qw;
    at[6] = rw * qw - rx * qx - ry * qy - rz * qz;
    return at;
  }

  /** Put every part on its pose at time t, at rest (after a teleport or when it comes back into the scene). */
  p.place = (t) => {
    for (let i = 0; i < n; i++) {
      const q = poseAt(i, t);
      const a = parts[i].actor;
      a.setGlobalPose(setTf(w, [q[0], q[1], q[2]], [q[3], q[4], q[5], q[6]]), true);
      a.setLinearVelocity(setVec(w.tmp.v, 0, 0, 0), true);
      a.setAngularVelocity(setVec(w.tmp.v, 0, 0, 0), true);
    }
  };

  p.add = (t) => {
    if (p.inScene) return;
    p.place(t);
    for (const q of parts) w.scene.addActor(q.actor);
    p.inScene = true;
  };
  p.remove = () => {
    if (!p.inScene) return;
    for (const q of parts) w.scene.removeActor(q.actor);
    p.inScene = false;
  };

  /** Before a substep that ends at simulation time t: the velocities that take every part to its pose. */
  p.drive = (t) => {
    const dvMax = DRIVE.accel * DT, dwMax = DRIVE.spin * DT;
    for (let i = 0; i < n; i++) {
      const part = parts[i], a = part.actor;
      const q = poseAt(i, t);
      const pose = a.getGlobalPose();
      const cp = pose.get_p(), cq = pose.get_q();
      const ex = q[0] - cp.get_x(), ey = q[1] - cp.get_y(), ez = q[2] - cp.get_z();
      if (ex * ex + ey * ey + ez * ez > SNAP * SNAP) {
        a.setGlobalPose(setTf(w, [q[0], q[1], q[2]], [q[3], q[4], q[5], q[6]]), true);
        const o = i * 13;
        a.setLinearVelocity(setVec(w.tmp.v, target[o + 7], target[o + 8], target[o + 9]), true);
        part.set[0] = target[o + 7]; part.set[1] = target[o + 8]; part.set[2] = target[o + 9];
        continue;
      }
      const lv = a.getLinearVelocity();
      let dx = ex / DT - lv.get_x(), dy = ey / DT - lv.get_y(), dz = ez / DT - lv.get_z();
      const dl = Math.hypot(dx, dy, dz);
      if (dl > dvMax) { const k = dvMax / dl; dx *= k; dy *= k; dz *= k; }
      const vx = lv.get_x() + dx, vy = lv.get_y() + dy, vz = lv.get_z() + dz;
      a.setLinearVelocity(setVec(w.tmp.v, vx, vy, vz), true);
      part.set[0] = vx; part.set[1] = vy; part.set[2] = vz;
      if (i === 0) { p.vel[0] = vx; p.vel[1] = vy; p.vel[2] = vz; }
      // turn: target * current^-1 as an axis and angle, the short way round
      const cx = cq.get_x(), cy = cq.get_y(), cz = cq.get_z(), cw = cq.get_w();
      let rx = q[6] * -cx + q[3] * cw + q[4] * -cz - q[5] * -cy;
      let ry = q[6] * -cy - q[3] * -cz + q[4] * cw + q[5] * -cx;
      let rz = q[6] * -cz + q[3] * -cy - q[4] * -cx + q[5] * cw;
      let rw = q[6] * cw - q[3] * -cx - q[4] * -cy - q[5] * -cz;
      if (rw < 0) { rx = -rx; ry = -ry; rz = -rz; rw = -rw; }
      const s = Math.hypot(rx, ry, rz);
      const ang = 2 * Math.atan2(s, rw);
      const k = s > 1e-9 ? ang / s / DT : 0;
      const av = a.getAngularVelocity();
      let ax = rx * k - av.get_x(), ay = ry * k - av.get_y(), az = rz * k - av.get_z();
      const al = Math.hypot(ax, ay, az);
      if (al > dwMax) { const m = dwMax / al; ax *= m; ay *= m; az *= m; }
      a.setAngularVelocity(setVec(w.tmp.v, av.get_x() + ax, av.get_y() + ay, av.get_z() + az), true);
    }
  };

  /** After a substep: what the contacts changed of the velocities set by drive(). */
  p.measure = () => {
    let sx = 0, sy = 0, sz = 0;
    for (const part of parts) {
      const v = part.actor.getLinearVelocity();
      sx += part.mass * (v.get_x() - part.set[0]);
      sy += part.mass * (v.get_y() - part.set[1]);
      sz += part.mass * (v.get_z() - part.set[2]);
    }
    p.j[0] += sx; p.j[1] += sy; p.j[2] += sz;
    p.sub = Math.hypot(sx, sy, sz);
    p.peak = Math.max(p.peak, Math.hypot(sx, sy));
  };
  p.clear = () => { p.j[0] = p.j[1] = p.j[2] = 0; p.peak = 0; };

  /** The parts' poses as a pose record (game frame), as character.readPoses(). */
  p.readPoses = (out, off) => {
    for (let b = 0; b < n; b++) {
      const pose = parts[b].actor.getGlobalPose();
      const pp = pose.get_p(), q = pose.get_q();
      const o = off + b * 7;
      out[o] = pp.get_x(); out[o + 1] = pp.get_z(); out[o + 2] = -pp.get_y();
      out[o + 3] = q.get_x(); out[o + 4] = q.get_z(); out[o + 5] = -q.get_y(); out[o + 6] = q.get_w();
    }
    const v = parts[0].actor.getLinearVelocity();
    const o = off + n * 7;
    out[o] = v.get_x(); out[o + 1] = v.get_z(); out[o + 2] = -v.get_y();
  };

  /** Mass-weighted position and velocity of the parts (physics frame), for the hand-over to the controller. */
  p.centre = () => {
    const r = [0, 0, 0, 0, 0, 0];
    for (const part of parts) {
      const a = part.actor, m = part.mass / p.mass;
      const pp = a.getGlobalPose().get_p(), v = a.getLinearVelocity();
      r[0] += pp.get_x() * m; r[1] += pp.get_y() * m; r[2] += pp.get_z() * m;
      r[3] += v.get_x() * m; r[4] += v.get_y() * m; r[5] += v.get_z() * m;
    }
    return r;
  };
  return p;
}
