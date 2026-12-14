// PhysX scene and one physics character (articulation, start state, observations, PD targets). Ported from
// physics/web/multi.html (makeCharacter / initPhysX); the observation and action math is unchanged. Runs in the
// physics worker. Physics frame: Z-up, metres.
import {
  quatRotateVec, quatMul, axisAngleToQuat, expMapToQuat, calcHeading, calcHeadingQuatInv, quatToTanNorm, quatFromTwoVec,
} from './model.js';

export const DT = 1 / 120, CONTROL_DT = 1 / 30, SUBSTEPS = 4;

// Collision filter bits (word0 = own bits, word1 = bits it collides with; a pair collides when each side's
// word0 meets the other's word1). Bit 0: character links. Bit 1: props. Bits 2..30: ground groups, one per
// character up to 29 characters, shared above that.
// Bit 31: somebody being held (hold()), who passes through the one holding them but nobody else.
export const BIT_CHAR = 1, BIT_PROP = 2, GROUND_GROUPS = 29, BIT_HELD = 0x80000000;
export const groundBit = g => (1 << (2 + g)) >>> 0;

// Ground box: half extents, and how far the root may drift from its centre before it is moved under it again.
const GROUND_HALF = 4, GROUND_RECENTRE = 1.5;
// Ground height changes carry the character with them, LIFT m/s at the most; above GROUND_JUMP (m) at once.
const GROUND_JUMP = 1.5, LIFT = 5;
// How fast the ground box may turn to the slope of the park (change of slope a second); it turns about the point under the root.
const TILT = 0.8;
// A wall it can touch: half extents of the panel, how far in front of a limb that is already past its face it is put, and how
// fast it then comes forward (m/s); over: how far past the walkers' edge the hips may get before it is braked after all. Nothing may ever find itself inside it: the solver would throw it out.
const PANEL = { half: [0.2, 1.2, 1.4], room: 0.1, ease: 0.5, over: 0.2 };

// Held (the guest in a mascot's arms or dragged by the hand): next to no weight, slack joints, air that slows what flaps.
const HELD = { weight: 0.1, air: 0.9, stiff: 0.03, damp: 0.12 };

// Steady (a mascot who has hold of the guest): past a lean of `slack` (rad) something sets her pelvis and torso upright
// again, and her weight is taken once her hips come below `low` of their standing height. Her legs do the rest.
const STEADY = { slack: 0.14, spring: 900, damp: 60, low: 0.9, lift: 160, liftDamp: 18 };

// Edges (fend): a body nearer than `near` metres comes up to them at `slow` times the metres left a second at most, and goes
// back over them at `ease` times the metres it is too far, never faster than `back`; `grip` of what that asks for per step.
const WALL = { near: 0.6, slow: 7, ease: 4, back: 0.6, grip: 0.5 };

const ARM_EASE = CONTROL_DT / 0.3; // per control step

export function createWorld(PhysX) {
  const E = {
    TWIST: PhysX.PxArticulationAxisEnum.eTWIST,
    SWING1: PhysX.PxArticulationAxisEnum.eSWING1,
    SWING2: PhysX.PxArticulationAxisEnum.eSWING2,
    LIMITED: PhysX.PxArticulationMotionEnum.eLIMITED,
    LOCKED: PhysX.PxArticulationMotionEnum.eLOCKED,
    SPHERICAL: PhysX.PxArticulationJointTypeEnum.eSPHERICAL,
    REVOLUTE: PhysX.PxArticulationJointTypeEnum.eREVOLUTE,
    FIX: PhysX.PxArticulationJointTypeEnum.eFIX,
    FORCE: PhysX.PxArticulationDriveTypeEnum.eFORCE,
    F_FORCE: PhysX.PxForceModeEnum.eFORCE,
    F_IMPULSE: PhysX.PxForceModeEnum.eIMPULSE,
    SHAPE_FLAGS: PhysX.PxShapeFlagEnum.eSCENE_QUERY_SHAPE | PhysX.PxShapeFlagEnum.eSIMULATION_SHAPE,
  };
  E.AXES = [E.TWIST, E.SWING1, E.SWING2];
  const tlf = PhysX.PxTopLevelFunctions.prototype;
  const foundation = tlf.CreateFoundation(PhysX.PHYSICS_VERSION, new PhysX.PxDefaultAllocator(), new PhysX.PxDefaultErrorCallback());
  const tolerances = new PhysX.PxTolerancesScale();
  const physics = tlf.CreatePhysics(PhysX.PHYSICS_VERSION, foundation, tolerances);
  const sceneDesc = new PhysX.PxSceneDesc(tolerances);
  sceneDesc.set_gravity(new PhysX.PxVec3(0, 0, -9.81));
  sceneDesc.set_cpuDispatcher(tlf.DefaultCpuDispatcherCreate(0));
  sceneDesc.set_filterShader(tlf.DefaultFilterShader());
  sceneDesc.set_bounceThresholdVelocity(0.2);
  // TGS as in Isaac Lab's defaults
  if (PhysX.PxSolverTypeEnum && PhysX.PxSolverTypeEnum.eTGS !== undefined) sceneDesc.set_solverType(PhysX.PxSolverTypeEnum.eTGS);
  if (typeof sceneDesc.set_frictionType === 'function') sceneDesc.set_frictionType(PhysX.PxFrictionTypeEnum.ePATCH);
  if (typeof sceneDesc.set_frictionCorrelationDistance === 'function') sceneDesc.set_frictionCorrelationDistance(0.025);
  if (typeof sceneDesc.set_frictionOffsetThreshold === 'function') sceneDesc.set_frictionOffsetThreshold(0.04);
  if (typeof sceneDesc.set_maxBiasCoefficient === 'function') sceneDesc.set_maxBiasCoefficient(100);
  const scene = physics.createScene(sceneDesc);
  const material = physics.createMaterial(1.0, 1.0, 0.0);
  // scratch objects, reused instead of allocating on the wasm heap every call
  const tmp = {
    v: new PhysX.PxVec3(0, 0, 0), v2: new PhysX.PxVec3(0, 0, 0),
    q: new PhysX.PxQuat(0, 0, 0, 1), tf: new PhysX.PxTransform(new PhysX.PxVec3(0, 0, 0), new PhysX.PxQuat(0, 0, 0, 1)),
  };
  return { PhysX, E, physics, scene, material, tmp };
}

export function setVec(v, x, y, z) { v.set_x(x); v.set_y(y); v.set_z(z); return v; }
export function setTf(w, p, q) {
  const tf = w.tmp.tf;
  setVec(w.tmp.v, p[0], p[1], p[2]);
  const tq = w.tmp.q; tq.set_x(q[0]); tq.set_y(q[1]); tq.set_z(q[2]); tq.set_w(q[3]);
  tf.set_p(w.tmp.v); tf.set_q(tq);
  return tf;
}
/** One MJCF geom as a PhysX shape, posed in its body's frame (null for a type it does not know). */
export function makeShape(w, geom, shapeFlags) {
  const { PhysX, physics, material } = w;
  let shape = null;
  if (geom.type === 'sphere') {
    shape = physics.createShape(new PhysX.PxSphereGeometry(geom.radius), material, true, shapeFlags);
    shape.setLocalPose(setTf(w, geom.pos, [0, 0, 0, 1]));
  } else if (geom.type === 'capsule' && geom.fromto) {
    const ft = geom.fromto;
    const dx = ft[3] - ft[0], dy = ft[4] - ft[1], dz = ft[5] - ft[2];
    const len = Math.sqrt(dx * dx + dy * dy + dz * dz);
    shape = physics.createShape(new PhysX.PxCapsuleGeometry(geom.radius, Math.max(len / 2, 0.001)), material, true, shapeFlags);
    const dir = len > 0.001 ? [dx / len, dy / len, dz / len] : [1, 0, 0];
    shape.setLocalPose(setTf(w, [(ft[0] + ft[3]) / 2, (ft[1] + ft[4]) / 2, (ft[2] + ft[5]) / 2], quatFromTwoVec([1, 0, 0], dir)));
  } else if (geom.type === 'box') {
    const he = geom.halfExtents;
    shape = physics.createShape(new PhysX.PxBoxGeometry(he[0], he[1], he[2]), material, true, shapeFlags);
    shape.setLocalPose(setTf(w, geom.pos, [0, 0, 0, 1]));
  }
  return shape;
}

function rotZ(v, c, s) { return [c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]]; }

// The per-character ground: a kinematic box whose top is at the ground height, moved along under the character.
function createGround(w) {
  const { PhysX, physics, material, E } = w;
  const shape = physics.createShape(new PhysX.PxBoxGeometry(GROUND_HALF, GROUND_HALF, 0.5), material, true, new PhysX.PxShapeFlags(E.SHAPE_FLAGS));
  const actor = physics.createRigidDynamic(setTf(w, [0, 0, -0.5], [0, 0, 0, 1]));
  actor.attachShape(shape);
  actor.setRigidBodyFlag(PhysX.PxRigidBodyFlagEnum.eKINEMATIC, true);
  // h: its height at cx, cy; sx, sy: how much it rises a metre along x and y
  return { actor, shape, filter: new PhysX.PxFilterData(0, 0, 0, 0), h: 0, cx: 0, cy: 0, sx: 0, sy: 0, group: -1, inScene: false };
}
const heightAt = (g, x, y) => g.h + g.sx * (x - g.cx) + g.sy * (y - g.cy);
function groundPose(w, g) {
  if (!g.sx && !g.sy) return setTf(w, [g.cx, g.cy, g.h - 0.5], [0, 0, 0, 1]);
  const l = Math.hypot(g.sx, g.sy, 1), n = [-g.sx / l, -g.sy / l, 1 / l];
  return setTf(w, [g.cx - n[0] * 0.5, g.cy - n[1] * 0.5, g.h - n[2] * 0.5], quatFromTwoVec([0, 0, 1], n));
}

// One character of a model. `model` comes from buildModel(). The articulation is built once and reused through
// reset() (pooled by the worker after despawn).
export function createCharacter(w, model, characterCollision) {
  const { PhysX, physics, scene, material, E } = w;
  const hd = model;
  const shapeFlags = new PhysX.PxShapeFlags(E.SHAPE_FLAGS);
  const articulation = physics.createArticulationReducedCoordinate();
  articulation.setSolverIterationCounts(4, 0);
  if (typeof articulation.setSleepThreshold === 'function') articulation.setSleepThreshold(5e-5);
  if (typeof articulation.setStabilizationThreshold === 'function') articulation.setStabilizationThreshold(1e-5);
  articulation.setArticulationFlag(PhysX.PxArticulationFlagEnum.eDISABLE_SELF_COLLISION, false);

  const linkByName = {};
  const links = [];
  const shapes = [];
  const zOff = hd.tpose_pelvis_z;
  for (const body of hd.bodies) {
    const wp = body.pos;
    const link = articulation.createLink(body.parent ? linkByName[body.parent] : null, setTf(w, [wp[0], wp[1], wp[2] + zOff], [0, 0, 0, 1]));
    for (const geom of body.geoms) {
      const shape = makeShape(w, geom, shapeFlags);
      if (shape) { link.attachShape(shape); shapes.push(shape); }
    }
    if (body.mass && body.inertia && body.com) {
      link.setMass(body.mass);
      link.setMassSpaceInertiaTensor(new PhysX.PxVec3(body.inertia[0], body.inertia[1], body.inertia[2]));
      link.setCMassLocalPose(setTf(w, body.com, [0, 0, 0, 1]));
    } else PhysX.PxRigidBodyExt.prototype.updateMassAndInertia(link, 1000);
    link.setAngularDamping(0.01);
    link.setLinearDamping(0.0);
    link.setMaxDepenetrationVelocity(10.0);
    link.setMaxLinearVelocity(1000.0);
    link.setMaxAngularVelocity(1000.0);
    if (typeof link.setSleepThreshold === 'function') link.setSleepThreshold(5e-5);
    if (typeof link.setStabilizationThreshold === 'function') link.setStabilizationThreshold(1e-5);
    if (typeof link.setCfmScale === 'function') link.setCfmScale(0.025);
    if (typeof link.setRigidBodyFlag === 'function') {
      try { link.setRigidBodyFlag(PhysX.PxRigidBodyFlagEnum.eENABLE_GYROSCOPIC_FORCES, true); } catch (e) { /* older builds */ }
    }
    linkByName[body.name] = link;
    links.push(link);
  }
  for (const jdata of hd.joints) {
    const joint = linkByName[jdata.child_body].getInboundJoint();
    joint.setJointType(jdata.jointType === 'spherical' ? E.SPHERICAL : E.REVOLUTE);
    joint.setFrictionCoefficient(0);
    if (typeof joint.setMaxJointVelocity === 'function') joint.setMaxJointVelocity(1000000);
    const lp = jdata.localPos0, lr = jdata.localRot;
    joint.setParentPose(setTf(w, lp, [lr[1], lr[2], lr[3], lr[0]]));
    joint.setChildPose(setTf(w, [0, 0, 0], [lr[1], lr[2], lr[3], lr[0]]));
    if (jdata.jointType === 'spherical') {
      for (let i = 0; i < jdata.axes.length; i++) {
        const axE = E.AXES[jdata.axisMap[i]];
        const ax = jdata.axes[i];
        joint.setMotion(axE, E.LIMITED);
        joint.setLimitParams(axE, new PhysX.PxArticulationLimit(ax.range[0], ax.range[1]));
        joint.setDriveParams(axE, new PhysX.PxArticulationDrive(ax.stiffness, ax.damping, ax.maxForce, E.FORCE));
        joint.setArmature(axE, ax.armature);
      }
      for (let i = jdata.axes.length; i < 3; i++) joint.setMotion(E.AXES[i], E.LOCKED);
    } else {
      const ax = jdata.axes[0];
      joint.setMotion(E.TWIST, E.LIMITED);
      joint.setLimitParams(E.TWIST, new PhysX.PxArticulationLimit(ax.range[0], ax.range[1]));
      joint.setDriveParams(E.TWIST, new PhysX.PxArticulationDrive(ax.stiffness, ax.damping, ax.maxForce, E.FORCE));
      joint.setArmature(E.TWIST, ax.armature);
      joint.setMotion(E.SWING1, E.LOCKED);
      joint.setMotion(E.SWING2, E.LOCKED);
    }
  }
  for (const fj of hd.fixedJoints) {
    const joint = linkByName[fj.child_body].getInboundJoint();
    joint.setJointType(E.FIX);
    joint.setParentPose(setTf(w, fj.localPos0, [0, 0, 0, 1]));
    joint.setChildPose(setTf(w, [0, 0, 0], [0, 0, 0, 1]));
  }
  // per DOF: the inbound joint and its PhysX axis, in action order
  const dofJoint = hd.dofInfo.map(d => linkByName[d.child_body].getInboundJoint());
  const dofAxis = hd.dofInfo.map(d => E.AXES[d.physx_axis]);
  const nDof = dofJoint.length;
  const cacheFlags = new PhysX.PxArticulationCacheFlags(PhysX.PxArticulationCacheFlagEnum.eALL);
  let cache = null;   // created once the articulation is in a scene
  const filter = new PhysX.PxFilterData(0, 0, 0, 0);
  const ground = createGround(w);

  const c = {
    model: hd, articulation, links, ground, inScene: false,
    task: { tarDir: [1, 0], faceDir: [1, 0], tarSpeed: 0 },
    gpc: null,
    pushes: [],           // { link, f: [x, y, z], steps }
    impulses: [],         // { link, f }
    fallen: false, upTime: 0, down: false, gettingUp: false,
    fresh: true,          // no previous pose to interpolate from
    groundTo: { h: 0, x: 0, y: 0, sx: 0, sy: 0 }, // the plane the ground is on its way to: height at x, y and slopes
    held: null,           // the hands that have hold of it (hold())
    steady: false,        // it is kept from falling (brace())
    holding: false,       // it has hold of somebody (worker.js), whom it does not collide with
    wall: null,           // the edge it may not cross (fend): { w: [x, y, nx, ny], left }
    move: null,           // the clip it is playing with its whole body (worker.js playMoves): { clip, k }
    arms: null,           // arm joint targets from the game instead of the controller's: { to, now, w, want }
  };

  function setFilter(group) {
    const gb = groundBit(group);
    const own = ((c.held ? BIT_HELD : BIT_CHAR) | gb) >>> 0;
    const mask = (gb | BIT_PROP | (characterCollision ? BIT_CHAR | (c.holding ? 0 : BIT_HELD) : 0)) >>> 0;
    // self collision goes through the same mask, so it is on only together with character collision
    filter.set_word0(own); filter.set_word1(mask);
    for (const s of shapes) s.setSimulationFilterData(filter);
    ground.filter.set_word0(gb); ground.filter.set_word1(gb);
    ground.shape.setSimulationFilterData(ground.filter);
    ground.group = group;
  }

  function placeGround(h, x, y, carried = false) {
    if (!carried) { ground.sx = ground.sy = 0; c.groundTo = { h, x, y, sx: 0, sy: 0 }; } // (the slope comes with the next setGround)
    ground.h = h; ground.cx = x; ground.cy = y;
    ground.actor.setGlobalPose(groundPose(w, ground), true);
  }
  // The ground at x, y lies at h and rises sx, sy a metre. On a slope it is walked as a slope; what is left (steps, kerbs, a level
  // ground that changes its height) moves ground and character together (a lift, not a push from below): nothing
  // about the balance changes. A jump of more than GROUND_JUMP is made at once, as a teleport.
  function setGround(h, x, y, sx = 0, sy = 0) {
    const pose = links[0].getGlobalPose();
    const p = pose.get_p(), q = pose.get_q();
    if (x === undefined) { x = p.get_x(); y = p.get_y(); }
    if (Math.abs(h - heightAt(ground, x, y)) <= GROUND_JUMP) { c.groundTo = { h, x, y, sx, sy }; return; }
    teleport(p.get_x(), p.get_y(), h, calcHeading([q.get_x(), q.get_y(), q.get_z(), q.get_w()]));
  }
  // Before a substep: the ground goes up or down with what is left of a ground change (a step, a slope), and the
  // whole character with it: relative to its ground nothing has happened, so the controller never notices
  // (buildObservation takes it off).
  let riding = 0;
  function carry() {
    const p = links[0].getGlobalPose().get_p(), to = c.groundTo;
    const x = p.get_x(), y = p.get_y();
    const have = heightAt(ground, x, y);
    let vz = (to.h + to.sx * (x - to.x) + to.sy * (y - to.y) - have) / DT;
    vz = Math.abs(vz) < 1e-3 ? 0 : Math.max(-LIFT, Math.min(LIFT, vz));
    if (c.held) { dangle(); riding = vz; } // (the ground moves by itself: somebody else has hold of this one)
    const dz = vz - riding;
    if (dz) {
      for (const link of links) link.addForce(setVec(w.tmp.v, 0, 0, dz * link.getMass()), E.F_IMPULSE, true);
      riding = vz;
    }
    const tx = to.sx - ground.sx, ty = to.sy - ground.sy, turn = Math.hypot(tx, ty);
    if (!vz && turn < 1e-4) return;
    if (turn) { const k = Math.min(1, (TILT * DT) / turn); ground.sx += tx * k; ground.sy += ty * k; }
    ground.h = have + vz * DT - ground.sx * (x - ground.cx) - ground.sy * (y - ground.cy);
    ground.actor.setKinematicTarget(groundPose(w, ground));
  }
  function followGround() {
    const p = links[0].getGlobalPose().get_p();
    const x = p.get_x(), y = p.get_y();
    if (Math.abs(x - ground.cx) > GROUND_RECENTRE || Math.abs(y - ground.cy) > GROUND_RECENTRE) placeGround(heightAt(ground, x, y), x, y, true);
  }

  function addToScene(group) {
    setFilter(group);
    scene.addActor(ground.actor);
    scene.addArticulation(articulation);
    if (!cache) cache = articulation.createCache();
    c.inScene = true;
  }
  function removeFromScene() {
    if (!c.inScene) return;
    hold(null);
    c.holding = c.steady = false;
    c.move = c.wall = null;
    dropPanel();
    scene.removeArticulation(articulation);
    scene.removeActor(ground.actor);
    c.inScene = false;
  }

  // Root pose, velocities and joint state, then the drive targets (multi.html applyInitPose). pos is the root
  // xy, h the ground height; the state is turned about z to the given heading.
  function setState(st, x, y, h, heading) {
    const rq0 = expMapToQuat(st.pose[3], st.pose[4], st.pose[5]);
    const dh = heading - calcHeading(rq0);
    const cz = Math.cos(dh), sz = Math.sin(dh);
    const rq = quatMul(axisAngleToQuat([0, 0, 1], dh), rq0);
    const dof = st.pose.slice(6);
    const vel = st.vel;
    placeGround(h, x, y);
    articulation.setRootGlobalPose(setTf(w, [x, y, h + st.pose[2]], rq), true);
    for (let i = 0; i < nDof; i++) {
      dofJoint[i].setJointPosition(dofAxis[i], dof[i]);
      dofJoint[i].setJointVelocity(dofAxis[i], vel ? vel[6 + i] : 0);
    }
    const lv = vel ? rotZ([vel[0], vel[1], vel[2]], cz, sz) : [0, 0, 0];
    const av = vel ? rotZ([vel[3], vel[4], vel[5]], cz, sz) : [0, 0, 0];
    articulation.setRootLinearVelocity(setVec(w.tmp.v2, lv[0], lv[1], lv[2]), true);
    articulation.setRootAngularVelocity(setVec(w.tmp.v2, av[0], av[1], av[2]), true);
    articulation.copyInternalStateToCache(cache, cacheFlags);
    articulation.applyCache(cache, cacheFlags, true);
    // applying the cache can discard the velocities that were set above
    for (let i = 0; i < nDof; i++) dofJoint[i].setJointVelocity(dofAxis[i], vel ? vel[6 + i] : 0);
    articulation.setRootLinearVelocity(setVec(w.tmp.v2, lv[0], lv[1], lv[2]), true);
    articulation.setRootAngularVelocity(setVec(w.tmp.v2, av[0], av[1], av[2]), true);
    for (let i = 0; i < nDof; i++) dofJoint[i].setDriveTarget(dofAxis[i], dof[i]);
  }

  // Start (or restart) standing at (x, y) on ground height h, facing heading (physics yaw about +z).
  function reset(x, y, h, heading, state) {
    const ss = hd.stand_states;
    const st = ss[state >= 0 && state < ss.length ? state : Math.floor(Math.random() * ss.length)];
    setState(st, x, y, h, heading);
    c.task.tarDir = [Math.cos(heading), Math.sin(heading)];
    c.task.faceDir = c.task.tarDir;
    c.task.tarSpeed = 0;
    c.gpc = { hist: null, phase: null };
    c.pushes.length = 0; c.impulses.length = 0;
    riding = 0; c.arms = c.move = c.wall = null;
    c.fallen = false; c.upTime = 0; c.down = false; c.gettingUp = false;
    c.fresh = true;
  }

  // Move to (x, y) on ground h and turn to heading; keeps the pose, the height above ground and the
  // (rotated) velocities.
  function teleport(x, y, h, heading) {
    const rp = links[0].getGlobalPose();
    const p = rp.get_p(), q = rp.get_q();
    const rq0 = [q.get_x(), q.get_y(), q.get_z(), q.get_w()];
    const relZ = p.get_z() - heightAt(ground, p.get_x(), p.get_y());
    const dh = heading - calcHeading(rq0);
    const cz = Math.cos(dh), sz = Math.sin(dh);
    const rq = quatMul(axisAngleToQuat([0, 0, 1], dh), rq0);
    const lv0 = articulation.getRootLinearVelocity(); const lv = rotZ([lv0.get_x(), lv0.get_y(), lv0.get_z()], cz, sz);
    const av0 = articulation.getRootAngularVelocity(); const av = rotZ([av0.get_x(), av0.get_y(), av0.get_z()], cz, sz);
    placeGround(h, x, y);
    articulation.setRootGlobalPose(setTf(w, [x, y, h + relZ], rq), true);
    articulation.setRootLinearVelocity(setVec(w.tmp.v2, lv[0], lv[1], lv[2]), true);
    articulation.setRootAngularVelocity(setVec(w.tmp.v2, av[0], av[1], av[2]), true);
    articulation.copyInternalStateToCache(cache, cacheFlags);
    articulation.applyCache(cache, cacheFlags, true);
    articulation.setRootLinearVelocity(setVec(w.tmp.v2, lv[0], lv[1], lv[2]), true);
    articulation.setRootAngularVelocity(setVec(w.tmp.v2, av[0], av[1], av[2]), true);
    // the command direction turns with the character
    const td = rotZ([c.task.tarDir[0], c.task.tarDir[1], 0], cz, sz);
    c.task.tarDir = [td[0], td[1]]; c.task.faceDir = c.task.tarDir;
    c.fresh = true;
  }

  // --- observations (multi.html readCharState / buildBaseObs / buildTaskObs / buildObservation) ---
  // Heights are measured from this character's ground.
  const dofPositions = new Float32Array(nDof);
  function buildObservation(out, off) {
    const rootPose = links[0].getGlobalPose();
    const rpx = rootPose.get_p(), rqx = rootPose.get_q();
    const rootPos = [rpx.get_x(), rpx.get_y(), rpx.get_z()];
    const rootRot = [rqx.get_x(), rqx.get_y(), rqx.get_z(), rqx.get_w()];
    const rv = links[0].getLinearVelocity();
    const rootVel = [rv.get_x(), rv.get_y(), rv.get_z() - riding];
    const ra = links[0].getAngularVelocity();
    const rootAngVel = [ra.get_x(), ra.get_y(), ra.get_z()];

    const headingInv = hd.global_obs ? [0, 0, 0, 1] : calcHeadingQuatInv(rootRot);
    const baseDim = hd.base_obs_dim;
    const base = out.subarray(off, off + baseDim);
    let idx = 0;
    base[idx++] = rootPos[2] - heightAt(ground, rootPos[0], rootPos[1]);
    const rt = quatToTanNorm(quatMul(headingInv, rootRot));
    for (let i = 0; i < 6; i++) base[idx++] = rt[i];
    const lv = quatRotateVec(headingInv, rootVel);
    base[idx++] = lv[0]; base[idx++] = lv[1]; base[idx++] = lv[2];
    const lav = quatRotateVec(headingInv, rootAngVel);
    base[idx++] = lav[0]; base[idx++] = lav[1]; base[idx++] = lav[2];
    for (let i = 0; i < nDof; i++) dofPositions[i] = dofJoint[i].getJointPosition(dofAxis[i]);
    for (const kj of hd.kinematicJoints) {
      let quat;
      if (kj.type === 'SPHERICAL') quat = expMapToQuat(dofPositions[kj.dof_idx], dofPositions[kj.dof_idx + 1], dofPositions[kj.dof_idx + 2]);
      else if (kj.type === 'HINGE') quat = axisAngleToQuat(kj.axis, dofPositions[kj.dof_idx]);
      else quat = [0, 0, 0, 1];
      const tn = quatToTanNorm(quat);
      for (let k = 0; k < 6; k++) base[idx++] = tn[k];
    }
    for (let i = 0; i < nDof; i++) base[idx++] = dofJoint[i].getJointVelocity(dofAxis[i]);
    for (const bid of hd.key_body_ids) {
      const bp = links[bid].getGlobalPose().get_p();
      const lr = quatRotateVec(headingInv, [bp.get_x() - rootPos[0], bp.get_y() - rootPos[1], bp.get_z() - rootPos[2]]);
      base[idx++] = lr[0]; base[idx++] = lr[1]; base[idx++] = lr[2];
    }
    if (idx !== baseDim) throw new Error(`base obs size ${idx}, expected ${baseDim}`);

    idx = off + baseDim;
    if (hd.model_kind === 'gpc') {
      const numHist = hd.char_obs_history;
      if (numHist > 0) {
        // most recent frame first; at the start the history is filled with the current frame
        const g = c.gpc;
        if (g.hist === null) {
          g.hist = new Float32Array(numHist * baseDim);
          for (let h = 0; h < numHist; h++) g.hist.set(base, h * baseDim);
        }
        out.set(g.hist, idx);
        idx += numHist * baseDim;
        g.hist.copyWithin(baseDim, 0, (numHist - 1) * baseDim);
        g.hist.set(base, 0);
      }
      if (hd.foot_body_ids.length > 0) {
        updateContactPhase();
        out.set(c.gpc.phase, idx);
        idx += c.gpc.phase.length;
      }
    }
    // steering task: [local_tar_dir.xy, tar_speed, local_face_dir.xy]
    if (hd.task_obs_dim > 0) {
      const hi = calcHeadingQuatInv(rootRot);
      const ltd = quatRotateVec(hi, [c.task.tarDir[0], c.task.tarDir[1], 0]);
      const lfd = quatRotateVec(hi, [c.task.faceDir[0], c.task.faceDir[1], 0]);
      out[idx] = ltd[0]; out[idx + 1] = ltd[1]; out[idx + 2] = c.task.tarSpeed; out[idx + 3] = lfd[0]; out[idx + 4] = lfd[1];
      idx += hd.task_obs_dim;
    }
    if (idx - off !== hd.obs_dim) throw new Error(`obs size ${idx - off}, expected ${hd.obs_dim}`);
  }

  function updateContactPhase() {
    const feet = hd.foot_body_ids;
    const n = feet.length;
    const step = CONTROL_DT / hd.contact_phase_max_time;
    const g = c.gpc;
    const first = g.phase === null;
    if (first) g.phase = new Float32Array(3 * n);
    for (let i = 0; i < n; i++) {
      const fp = links[feet[i]].getGlobalPose().get_p();
      const contact = fp.get_z() - heightAt(ground, fp.get_x(), fp.get_y()) < hd.contact_height;
      if (first) {
        // the times are not known at the start of an episode, so they start at the max time
        g.phase[n + i] = 1.0;
        g.phase[2 * n + i] = 1.0;
      } else {
        const prev = g.phase[i] > 0.5;
        g.phase[n + i] = (contact && !prev) ? 0.0 : Math.min(g.phase[n + i] + step, 1.0);
        g.phase[2 * n + i] = (!contact && prev) ? 0.0 : Math.min(g.phase[2 * n + i] + step, 1.0);
      }
      g.phase[i] = contact ? 1.0 : 0.0;
    }
  }

  // The arms told what to do (a wave, a hug): the same joint targets the controller gives, from the game. They
  // ease in and out over ARM_EASE, and a body that is down has its arms back (as in training, _update_arm_cmd).
  const armDofs = hd.dofInfo.map((d, i) => [/upper_arm|lower_arm/.test(d.child_body) ? (/^right/.test(d.child_body) ? 1 : 2) : 0, i]).filter((d) => d[0]);
  const armSlot = new Map([1, 2].flatMap((side) => armDofs.filter((d) => d[0] === side).map((d, k) => [d[1], (side - 1) * 4 + k])));
  /** to: right shoulder x y z, right elbow, left shoulder x y z, left elbow (rad), or null; sides: 1 right, 2 left, 3 both */
  function setArms(to, sides = 3) {
    if (!to) { if (c.arms) c.arms.sides = 0; return; }
    if (!c.arms) c.arms = { to: new Float32Array(8), w: [0, 0], sides: 0 };
    c.arms.to.set(to);
    c.arms.sides = sides;
  }
  function applyActions(act, off) {
    const lo = hd.action_low, hi = hd.action_high;
    const arms = c.arms;
    if (arms) {
      for (let k = 0; k < 2; k++) {
        const want = arms.sides & (k + 1) && !c.down && !c.fallen ? 1 : 0;
        arms.w[k] += Math.max(-ARM_EASE, Math.min(ARM_EASE, want - arms.w[k]));
      }
      if (!arms.sides && arms.w[0] <= 0 && arms.w[1] <= 0) c.arms = null;
    }
    for (let i = 0; i < nDof; i++) {
      let a = act[off + i];
      if (arms) {
        const k = armSlot.get(i);
        if (k !== undefined) a += (arms.to[k] - a) * arms.w[k >> 2];
      }
      a = Math.max(lo[i], Math.min(hi[i], a));
      dofJoint[i].setDriveTarget(dofAxis[i], a);
    }
  }

  // So much more speed for the whole body at once (a wall gives way to nobody): nothing about it tips.
  function shove(x, y) {
    for (const link of links) link.addForce(setVec(w.tmp.v, x * link.getMass(), y * link.getMass(), 0), E.F_IMPULSE, true);
  }

  // One substep at the edge it may not cross (a wall, a ledge, the water): the whole body is slowed as it comes up to it, so
  // that it gets there at no speed, and eased back when it is over. Only ever as much as its speed right now asks for.
  function fend() {
    if (--c.wall.left <= 0) { c.wall = null; return; }
    const [x, y, nx, ny, deep] = c.wall.w;
    if (deep) touch(x - nx * deep, y - ny * deep, nx, ny); else if (panel?.on) dropPanel();
    const p = links[0].getGlobalPose().get_p();
    const gap = (p.get_x() - x) * nx + (p.get_y() - y) * ny + (deep ? PANEL.over : 0); // metres to go; under 0: over it
    if (gap > (deep ? 0 : WALL.near)) return; // (a wall it can touch stops it by itself)
    let v = 0, mass = 0;
    for (const link of links) { const l = link.getLinearVelocity(), m = link.getMass(); v += (l.get_x() * nx + l.get_y() * ny) * m; mass += m; }
    v /= mass;
    const least = gap > 0 ? -gap * WALL.slow : Math.min(WALL.back, -gap * WALL.ease);
    if (v < least) shove(nx * (least - v) * WALL.grip, ny * (least - v) * WALL.grip);
  }

  // The wall in front of it as a thing to bump into and lean on: a panel that only this character meets, its face through x, y.
  let panel = null;
  function touch(x, y, nx, ny) {
    if (!panel) {
      const [a, b, d] = PANEL.half;
      const actor = physics.createRigidDynamic(setTf(w, [0, 0, -60], [0, 0, 0, 1]));
      const shape = physics.createShape(new PhysX.PxBoxGeometry(a, b, d), material, true, new PhysX.PxShapeFlags(E.SHAPE_FLAGS));
      actor.attachShape(shape);
      actor.setRigidBodyFlag(PhysX.PxRigidBodyFlagEnum.eKINEMATIC, true);
      panel = { actor, shape, on: false, x: 0, y: 0, nx: 0, ny: 0, back: 0 };
    }
    const far = !panel.on || nx * panel.nx + ny * panel.ny < 0.985 || Math.abs((x - panel.x) * nx + (y - panel.y) * ny) > 0.06;
    if (far) {
      let deep = 0;
      for (const l of links) { const p = l.getGlobalPose().get_p(); deep = Math.max(deep, PANEL.room - (p.get_x() - x) * nx - (p.get_y() - y) * ny); }
      panel.shape.setSimulationFilterData(ground.filter);
      panel.back = deep;
    } else panel.back = Math.max(0, panel.back - PANEL.ease * DT);
    const p = links[0].getGlobalPose().get_p();
    const along = -(p.get_x() - x) * ny + (p.get_y() - y) * nx, off = panel.back + PANEL.half[0];
    const th = Math.atan2(ny, nx);
    const tf = setTf(w, [x - ny * along - nx * off, y + nx * along - ny * off, ground.h + 1], [0, 0, Math.sin(th / 2), Math.cos(th / 2)]);
    if (!panel.on) scene.addActor(panel.actor);
    if (far) panel.actor.setGlobalPose(tf, true); else panel.actor.setKinematicTarget(tf);
    Object.assign(panel, { on: true, x, y, nx, ny });
  }
  function dropPanel() { if (panel?.on) { scene.removeActor(panel.actor); panel.on = false; } }

  // Held by somebody: points = [{ link, p, q (or null), k }] in the physics frame, each a hand that has hold of that
  // link (a driven joint to a body without a shape that goes where the point goes); null lets go, and the
  // controller has the balance again. firm: being put down, the body pulls itself together into standing first.
  const IDENTITY = new PhysX.PxTransform(new PhysX.PxVec3(0, 0, 0), new PhysX.PxQuat(0, 0, 0, 1));
  function slack(on) {
    for (const j of hd.joints) {
      const joint = linkByName[j.child_body].getInboundJoint();
      j.axes.forEach((ax, i) => {
        const drive = new PhysX.PxArticulationDrive(ax.stiffness * (on ? HELD.stiff : 1), ax.damping * (on ? HELD.damp : 1), ax.maxForce, E.FORCE);
        joint.setDriveParams(j.jointType === 'spherical' ? E.AXES[j.axisMap[i]] : E.TWIST, drive);
        PhysX.destroy(drive); // (copied)
      });
    }
  }
  function grab(pt) {
    const link = linkByName[pt.link];
    const q = link.getGlobalPose().get_q(), at = link.getGlobalPose().get_p();
    const g = { link: pt.link, p: [at.get_x(), at.get_y(), at.get_z()], q: pt.q || [q.get_x(), q.get_y(), q.get_z(), q.get_w()] };
    g.actor = physics.createRigidDynamic(setTf(w, g.p, g.q));
    g.actor.setRigidBodyFlag(PhysX.PxRigidBodyFlagEnum.eKINEMATIC, true);
    scene.addActor(g.actor);
    const frames = [IDENTITY, IDENTITY];
    const J = PhysX.PxTopLevelFunctions.prototype.D6JointCreate(physics, g.actor, frames[0], link, frames[1]);
    const A = PhysX.PxD6AxisEnum, D = PhysX.PxD6DriveEnum;
    for (const a of [A.eX, A.eY, A.eZ, A.eTWIST, A.eSWING1, A.eSWING2]) J.setMotion(a, PhysX.PxD6MotionEnum.eFREE);
    let drive = new PhysX.PxD6JointDrive(pt.k, 2 * Math.sqrt(pt.k), 1e6, true);
    for (const a of [D.eX, D.eY, D.eZ]) J.setDrive(a, drive);
    PhysX.destroy(drive);
    if (pt.q) { drive = new PhysX.PxD6JointDrive(60, 14, 1e6, true); J.setDrive(D.eSLERP, drive); PhysX.destroy(drive); }
    g.joint = J;
    return g;
  }
  const letGo = (g) => { g.joint.release(); scene.removeActor(g.actor); g.actor.release(); return false; };
  function hold(points, firm = false) {
    if (!points) {
      if (!c.held) return;
      c.held.forEach(letGo);
      c.held = null;
      slack(false);
      setFilter(ground.group);
      c.gpc = { hist: null, phase: null };
      c.fallen = false; c.upTime = 0;
      return;
    }
    const loose = !firm;
    if (c.held && c.slack !== loose) { c.slack = loose; slack(loose); }
    if (!c.held) {
      c.slack = true;
      c.held = [];
      c.arms = c.move = c.wall = null; c.pushes.length = 0; c.impulses.length = 0;
      slack(true);
      setFilter(ground.group);
      const rest = hd.stand_states[0].pose;
      for (let i = 0; i < nDof; i++) dofJoint[i].setDriveTarget(dofAxis[i], rest[6 + i]);
    }
    c.held = c.held.filter((g) => points.some((pt) => pt.link === g.link) || letGo(g));
    for (const pt of points) {
      let g = c.held.find((x) => x.link === pt.link);
      if (!g) c.held.push(g = grab(pt));
      g.to = pt.p; g.toQ = pt.q;
    }
  }
  // one substep of it
  function dangle() {
    for (const g of c.held) {
      for (let i = 0; i < 3; i++) g.p[i] += (g.to[i] - g.p[i]) * 0.25;
      if (g.toQ) {
        const s = g.q[0] * g.toQ[0] + g.q[1] * g.toQ[1] + g.q[2] * g.toQ[2] + g.q[3] * g.toQ[3] < 0 ? -1 : 1;
        let n = 0;
        for (let i = 0; i < 4; i++) { g.q[i] += (g.toQ[i] * s - g.q[i]) * 0.25; n += g.q[i] ** 2; }
        n = Math.sqrt(n);
        for (let i = 0; i < 4; i++) g.q[i] /= n;
      }
      g.actor.setKinematicTarget(setTf(w, g.p, g.q));
    }
    for (const link of links) {
      const m = link.getMass(), v = link.getLinearVelocity();
      const x = v.get_x(), y = v.get_y(), z = v.get_z(), a = HELD.air * m;
      link.addForce(setVec(w.tmp.v, -x * a, -y * a, 9.81 * (1 - HELD.weight) * m - z * a), E.F_FORCE, true);
    }
  }

  // One substep of being kept on its feet (STEADY).
  const trunk = [links[0], links[1]];
  function brace() {
    for (const link of trunk) {
      const q = link.getGlobalPose().get_q();
      const x = q.get_x(), y = q.get_y(), z = q.get_z(), s = q.get_w();
      // which way its own up points, and the turn that takes that back to the vertical
      const ux = 2 * (x * z + s * y), uy = 2 * (y * z - s * x), uz = 1 - 2 * (x * x + y * y);
      const lean = Math.atan2(Math.hypot(ux, uy), uz);
      if (lean < STEADY.slack) continue;
      const n = Math.hypot(ux, uy) || 1, v = link.getAngularVelocity();
      const t = STEADY.spring * Math.min(0.8, lean - STEADY.slack), d = STEADY.damp * Math.min(1, (lean - STEADY.slack) * 8);
      link.addTorque(setVec(w.tmp.v, (uy / n) * t - v.get_x() * d, (-ux / n) * t - v.get_y() * d, 0), E.F_FORCE, true);
    }
    const sag = STEADY.low * hd.stand_z - rootHeight();
    if (sag <= 0) return;
    const vz = links[0].getLinearVelocity().get_z() - riding;
    const a = Math.max(0, Math.min(16, sag * STEADY.lift - vz * STEADY.liftDamp));
    for (const link of links) link.addForce(setVec(w.tmp.v, 0, 0, a * link.getMass()), E.F_FORCE, true);
  }

  // External forces for one substep; pushes last whole control steps.
  function applyForces() {
    for (const p of c.pushes) p.link.addForce(setVec(w.tmp.v, p.f[0], p.f[1], p.f[2]), E.F_FORCE, true);
  }
  function applyImpulses() {
    for (const p of c.impulses) p.link.addForce(setVec(w.tmp.v, p.f[0], p.f[1], p.f[2]), E.F_IMPULSE, true);
    c.impulses.length = 0;
  }
  function endStep() {
    for (let i = c.pushes.length - 1; i >= 0; i--) if (--c.pushes[i].steps <= 0) c.pushes.splice(i, 1);
  }

  // Writes the 15 body poses (game frame: p_g = (x, z, -y), q_g = (qx, qz, -qy, qw)) and the root velocity.
  function readPoses(out, off) {
    for (let b = 0; b < links.length; b++) {
      const pose = links[b].getGlobalPose();
      const p = pose.get_p(), q = pose.get_q();
      const o = off + b * 7;
      out[o] = p.get_x(); out[o + 1] = p.get_z(); out[o + 2] = -p.get_y();
      out[o + 3] = q.get_x(); out[o + 4] = q.get_z(); out[o + 5] = -q.get_y(); out[o + 6] = q.get_w();
    }
    const v = links[0].getLinearVelocity();
    const o = off + links.length * 7;
    out[o] = v.get_x(); out[o + 1] = v.get_z(); out[o + 2] = -v.get_y();
  }

  // Root height above ground and whether the torso is upright.
  function rootHeight() {
    const p = links[0].getGlobalPose().get_p();
    return p.get_z() - heightAt(ground, p.get_x(), p.get_y());
  }
  function torsoUp() {
    const q = links[1].getGlobalPose().get_q();
    const x = q.get_x(), y = q.get_y();
    return 1 - 2 * (x * x + y * y);   // z of the torso's local z axis
  }

  return Object.assign(c, {
    linkByName, dropPanel, setGround, followGround, carry, setArms, addToScene, removeFromScene, reset, teleport,
    buildObservation, applyActions, shove, fend, hold, brace, setFilter, applyForces, applyImpulses, endStep, readPoses, rootHeight, torsoUp,
  });
}
