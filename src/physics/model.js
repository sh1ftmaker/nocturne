// Model data for the physics worker: ONNX metadata, MJCF parsing and the per-model tables (DOF order, action
// bounds, start states). Ported from physics/web/multi.html; the math is unchanged. Workers have no DOMParser,
// so a small XML reader stands in for it.

// --- minimal XML reader (elements, attributes, comments; enough for MJCF) ---
class XEl {
  constructor(tagName, attrs) { this.tagName = tagName; this.attrs = attrs; this.children = []; }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  kids(tag) { return this.children.filter(c => c.tagName === tag); }
  find(tag) {
    for (const c of this.children) {
      if (c.tagName === tag) return c;
      const r = c.find(tag);
      if (r) return r;
    }
    return null;
  }
  findAll(tag, out = []) {
    for (const c of this.children) { if (c.tagName === tag) out.push(c); c.findAll(tag, out); }
    return out;
  }
}

export function parseXML(text) {
  const root = new XEl('#doc', {});
  const stack = [root];
  const re = /<!--[\s\S]*?-->|<\?[\s\S]*?\?>|<!\[CDATA\[[\s\S]*?\]\]>|<!DOCTYPE[^>]*>|<\/\s*([\w:.-]+)\s*>|<([\w:.-]+)((?:\s+[\w:.-]+\s*=\s*(?:"[^"]*"|'[^']*'))*)\s*(\/?)>/g;
  const attrRe = /([\w:.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g;
  let m;
  while ((m = re.exec(text))) {
    if (m[1]) { stack.pop(); continue; }
    if (!m[2]) continue;
    const attrs = {};
    let a;
    attrRe.lastIndex = 0;
    while ((a = attrRe.exec(m[3]))) attrs[a[1]] = a[2] !== undefined ? a[2] : a[3];
    const el = new XEl(m[2], attrs);
    stack[stack.length - 1].children.push(el);
    if (!m[4]) stack.push(el);
  }
  return root.children[0];
}

// --- quaternion helpers (x, y, z, w) ---
export function quatRotateVec(q, v) {
  const [qx, qy, qz, qw] = q;
  const [vx, vy, vz] = v;
  const tx = 2 * (qy * vz - qz * vy), ty = 2 * (qz * vx - qx * vz), tz = 2 * (qx * vy - qy * vx);
  return [vx + qw * tx + (qy * tz - qz * ty), vy + qw * ty + (qz * tx - qx * tz), vz + qw * tz + (qx * ty - qy * tx)];
}
export function quatMul(a, b) {
  const [ax, ay, az, aw] = a, [bx, by, bz, bw] = b;
  return [aw * bx + ax * bw + ay * bz - az * by,
          aw * by - ax * bz + ay * bw + az * bx,
          aw * bz + ax * by - ay * bx + az * bw,
          aw * bw - ax * bx - ay * by - az * bz];
}
export function quatNorm(q) {
  const [x, y, z, w] = q;
  const len = Math.sqrt(x * x + y * y + z * z + w * w) || 1;
  return [x / len, y / len, z / len, w / len];
}
export function axisAngleToQuat(axis, angle) {
  const ha = angle * 0.5, s = Math.sin(ha), c = Math.cos(ha);
  const len = Math.sqrt(axis[0] * axis[0] + axis[1] * axis[1] + axis[2] * axis[2]) || 1;
  return quatNorm([axis[0] / len * s, axis[1] / len * s, axis[2] / len * s, c]);
}
export function expMapToQuat(ex, ey, ez) {
  const angle = Math.sqrt(ex * ex + ey * ey + ez * ez);
  if (angle < 1e-5) return [0, 0, 0, 1];
  return axisAngleToQuat([ex / angle, ey / angle, ez / angle], angle);
}
export function calcHeading(q) {
  const d = quatRotateVec(q, [1, 0, 0]);
  return Math.atan2(d[1], d[0]);
}
export function calcHeadingQuatInv(q) { return axisAngleToQuat([0, 0, 1], -calcHeading(q)); }
export function quatToTanNorm(q) {
  const tan = quatRotateVec(q, [1, 0, 0]);
  const norm = quatRotateVec(q, [0, 0, 1]);
  return [tan[0], tan[1], tan[2], norm[0], norm[1], norm[2]];
}
export function quatFromTwoVec(from, to) {
  const [fx, fy, fz] = from, [tx, ty, tz] = to;
  const dot = fx * tx + fy * ty + fz * tz;
  if (dot > 0.999999) return [0, 0, 0, 1];
  if (dot < -0.999999) {
    let ax = [0, -fz, fy];
    if (Math.abs(fx) > 0.9) ax = [fz, 0, -fx];
    const len = Math.sqrt(ax[0] * ax[0] + ax[1] * ax[1] + ax[2] * ax[2]);
    return [ax[0] / len, ax[1] / len, ax[2] / len, 0];
  }
  const cx = fy * tz - fz * ty, cy = fz * tx - fx * tz, cz = fx * ty - fy * tx;
  const w = 1 + dot;
  const len = Math.sqrt(cx * cx + cy * cy + cz * cz + w * w);
  return [cx / len, cy / len, cz / len, w / len];
}

// --- joint frames (as the branch's smp.html) ---
function _normalize(v) {
  const n = Math.sqrt(v.reduce((s, x) => s + x * x, 0));
  return n < 1e-12 ? v : v.map(x => x / n);
}
function _cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
function _dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
function _getRotationQuat(from, to) {
  const u = _normalize(from), v = _normalize(to);
  const d = _dot(u, v);
  if (d > 1 - 1e-6) return [0, 0, 0, 1];
  if (d < 1e-6 - 1) {
    let axis = _cross([1, 0, 0], u);
    if (_dot(axis, axis) < 1e-6) axis = _cross([0, 1, 0], u);
    axis = _normalize(axis);
    return [axis[0], axis[1], axis[2], 0];
  }
  const c = _cross(u, v);
  const s = Math.sqrt((1 + d) * 2), inv = 1 / s;
  const q = [c[0] * inv, c[1] * inv, c[2] * inv, 0.5 * s];
  const qn = Math.sqrt(q.reduce((s2, x) => s2 + x * x, 0));
  return q.map(x => x / qn);
}
function _quatRotate(q, v) {
  const qv = [q[0], q[1], q[2]], qw = q[3];
  const t = [2 * (qv[1] * v[2] - qv[2] * v[1]), 2 * (qv[2] * v[0] - qv[0] * v[2]), 2 * (qv[0] * v[1] - qv[1] * v[0])];
  return [v[0] + qw * t[0] + qv[1] * t[2] - qv[2] * t[1],
          v[1] + qw * t[1] + qv[2] * t[0] - qv[0] * t[2],
          v[2] + qw * t[2] + qv[0] * t[1] - qv[1] * t[0]];
}
function _mat33ToQuat(cols) {
  const [m00, m10, m20] = cols[0], [m01, m11, m21] = cols[1], [m02, m12, m22] = cols[2];
  const tr = m00 + m11 + m22;
  let x, y, z, w;
  if (tr >= 0) {
    const h = Math.sqrt(tr + 1); w = 0.5 * h; const f = 0.5 / h;
    x = (m21 - m12) * f; y = (m02 - m20) * f; z = (m10 - m01) * f;
  } else {
    let i = 0;
    if (m11 > m00) i = 1;
    if (m22 > [m00, m11, m22][i]) i = 2;
    if (i === 0) {
      const h = Math.sqrt(m00 - m11 - m22 + 1); x = 0.5 * h; const f = 0.5 / h;
      y = (m01 + m10) * f; z = (m20 + m02) * f; w = (m21 - m12) * f;
    } else if (i === 1) {
      const h = Math.sqrt(m11 - m22 - m00 + 1); y = 0.5 * h; const f = 0.5 / h;
      z = (m12 + m21) * f; x = (m01 + m10) * f; w = (m02 - m20) * f;
    } else {
      const h = Math.sqrt(m22 - m00 - m11 + 1); z = 0.5 * h; const f = 0.5 / h;
      x = (m20 + m02) * f; y = (m12 + m21) * f; w = (m10 - m01) * f;
    }
  }
  const q = [x, y, z, w], n = Math.sqrt(q.reduce((s, v) => s + v * v, 0));
  return q.map(v => v / n);
}
function _computeJointFrame(jointAxes) {
  const axisMap = [0, 1, 2];
  const n = jointAxes.length;
  if (n === 0) return { q: [0, 0, 0, 1], axisMap };
  if (n === 1) return { q: _getRotationQuat([1, 0, 0], jointAxes[0]), axisMap };
  const Q = _getRotationQuat(jointAxes[0], [1, 0, 0]);
  const b = _normalize(_quatRotate(Q, jointAxes[1]));
  if (n === 2) {
    if (Math.abs(_dot(b, [0, 1, 0])) > Math.abs(_dot(b, [0, 0, 1]))) {
      axisMap[1] = 1;
      const c = _normalize(_cross(jointAxes[0], jointAxes[1]));
      return { q: _mat33ToQuat([_normalize(jointAxes[0]), _normalize(jointAxes[1]), c]), axisMap };
    }
    axisMap[1] = 2; axisMap[2] = 1;
    const c = _normalize(_cross(jointAxes[1], jointAxes[0]));
    return { q: _mat33ToQuat([_normalize(jointAxes[0]), c, _normalize(jointAxes[1])]), axisMap };
  }
  if (Math.abs(_dot(b, [0, 1, 0])) > Math.abs(_dot(b, [0, 0, 1]))) {
    axisMap[1] = 1; axisMap[2] = 2;
    return { q: _mat33ToQuat([_normalize(jointAxes[0]), _normalize(jointAxes[1]), _normalize(jointAxes[2])]), axisMap };
  }
  axisMap[1] = 2; axisMap[2] = 1;
  return { q: _mat33ToQuat([_normalize(jointAxes[0]), _normalize(jointAxes[2]), _normalize(jointAxes[1])]), axisMap };
}
function _parseVec(s, n) {
  if (!s) return null;
  const parts = s.trim().split(/\s+/).map(Number);
  return n ? parts.slice(0, n) : parts;
}

// Same output as multi.html's parseMJCF.
export function parseMJCF(xmlText) {
  const root = parseXML(xmlText);
  const worldbody = root.find('worldbody');

  const fixedBodies = new Set();
  const scan = (el, isRoot) => {
    if (!isRoot) {
      const hinges = el.kids('joint').filter(j => (j.getAttribute('type') || 'hinge') !== 'free');
      const freeJ = el.kids('freejoint')[0];
      if (!hinges.length && !freeJ) fixedBodies.add(el.getAttribute('name'));
    }
    for (const child of el.kids('body')) scan(child, false);
  };
  for (const b of worldbody.kids('body')) scan(b, true);

  const actuatorMap = {};
  const actuatorOrder = [];
  const actuatorSec = root.find('actuator');
  if (actuatorSec) {
    for (const mot of actuatorSec.findAll('motor')) {
      const jname = mot.getAttribute('joint');
      if (!jname) continue;
      const gear = parseFloat(mot.getAttribute('gear') || '1');
      const frc = _parseVec(mot.getAttribute('actuatorfrcrange'), 2);
      const maxForce = frc ? Math.max(Math.abs(frc[0]), Math.abs(frc[1])) : gear;
      actuatorMap[jname] = { gear, maxForce };
      actuatorOrder.push(jname);
    }
  }

  const PI = Math.PI;
  const bodies = [], joints = [], fixedJoints = [];
  function processBody(el, parentName, parentWorldPos) {
    const name = el.getAttribute('name');
    const localPos = _parseVec(el.getAttribute('pos'), 3) || [0, 0, 0];
    const worldPos = localPos.map((v, i) => parentWorldPos[i] + v);
    const geoms = [];
    for (const ge of el.kids('geom')) {
      const g = { name: ge.getAttribute('name') || name, type: ge.getAttribute('type') || 'sphere' };
      g.pos = _parseVec(ge.getAttribute('pos'), 3) || [0, 0, 0];
      if (ge.getAttribute('size')) g.size = _parseVec(ge.getAttribute('size'));
      if (g.type === 'sphere') g.radius = g.size[0];
      else if (g.type === 'capsule') {
        g.radius = g.size[0];
        if (ge.getAttribute('fromto')) g.fromto = _parseVec(ge.getAttribute('fromto'), 6);
      } else if (g.type === 'box') {
        g.halfExtents = g.size.slice(0, 3);
      } else if (g.type === 'cylinder') {
        g.radius = g.size[0];
        if (g.size.length > 1) g.halfHeight = g.size[1];
        if (ge.getAttribute('fromto')) {
          g.fromto = _parseVec(ge.getAttribute('fromto'), 6);
          const ft = g.fromto;
          g.halfHeight = Math.sqrt((ft[3] - ft[0]) ** 2 + (ft[4] - ft[1]) ** 2 + (ft[5] - ft[2]) ** 2) / 2;
        }
        if (!g.halfHeight) g.halfHeight = 0.1;
      }
      g.density = parseFloat(ge.getAttribute('density') || '1000');
      geoms.push(g);
    }
    function geomMassAndCenter(g) {
      let volume = 0, center = g.pos.slice();
      if (g.type === 'sphere') volume = (4 / 3) * PI * g.radius ** 3;
      else if (g.type === 'capsule' && g.fromto) {
        const ft = g.fromto, r = g.radius;
        const halfH = Math.sqrt((ft[3] - ft[0]) ** 2 + (ft[4] - ft[1]) ** 2 + (ft[5] - ft[2]) ** 2) / 2;
        volume = PI * r * r * (2 * halfH) + (4 / 3) * PI * r ** 3;
        center = [(ft[0] + ft[3]) / 2, (ft[1] + ft[4]) / 2, (ft[2] + ft[5]) / 2];
      } else if (g.type === 'capsule') {
        const r = g.radius, hh = g.size.length > 1 ? g.size[1] : 0.1;
        volume = PI * r * r * (2 * hh) + (4 / 3) * PI * r ** 3;
      } else if (g.type === 'box') {
        const he = g.halfExtents || g.size.slice(0, 3);
        volume = 8 * he[0] * he[1] * he[2];
      } else if (g.type === 'cylinder') {
        const r = g.radius, hh = g.halfHeight || 0.1;
        volume = PI * r * r * (2 * hh);
        if (g.fromto) {
          const ft = g.fromto;
          center = [(ft[0] + ft[3]) / 2, (ft[1] + ft[4]) / 2, (ft[2] + ft[5]) / 2];
        }
      }
      return { mass: volume * g.density, center, volume };
    }
    function capsuleInertia(g) {
      const ft = g.fromto, r = g.radius;
      const dx = ft[3] - ft[0], dy = ft[4] - ft[1], dz = ft[5] - ft[2];
      const L = Math.sqrt(dx * dx + dy * dy + dz * dz);
      const halfH = L / 2;
      const cylM = PI * r * r * L * g.density;
      const sphM = (4 / 3) * PI * r ** 3 * g.density;
      const cylIaxial = cylM * r * r / 2;
      const cylIperp = cylM * (3 * r * r + L * L) / 12;
      const sphIaxial = 2 * sphM * r * r / 5;
      const sphIperp = sphIaxial + sphM * (3 * r / 8 + halfH) ** 2;
      const Iaxial = cylIaxial + sphIaxial;
      const Iperp = cylIperp + sphIperp;
      if (L < 1e-10) return [Iperp, Iperp, Iperp];
      const ax = [dx / L, dy / L, dz / L];
      return [Iperp + (Iaxial - Iperp) * ax[0] * ax[0], Iperp + (Iaxial - Iperp) * ax[1] * ax[1], Iperp + (Iaxial - Iperp) * ax[2] * ax[2]];
    }
    let totalMass = 0;
    let com = [0, 0, 0];
    const geomData = geoms.map(g => { const { mass, center } = geomMassAndCenter(g); return { g, mass, center }; });
    for (const { mass, center } of geomData) { com[0] += mass * center[0]; com[1] += mass * center[1]; com[2] += mass * center[2]; totalMass += mass; }
    if (totalMass > 0) com = com.map(c => c / totalMass);
    const inertia = [0, 0, 0];
    for (const { g, mass, center } of geomData) {
      let Ii;
      if (g.type === 'sphere') { const I = (2 / 5) * mass * g.radius ** 2; Ii = [I, I, I]; }
      else if (g.type === 'capsule' && g.fromto) Ii = capsuleInertia(g);
      else if (g.type === 'box') {
        const he = g.halfExtents || g.size.slice(0, 3);
        const a = 2 * he[0], b = 2 * he[1], c = 2 * he[2];
        Ii = [mass * (b * b + c * c) / 12, mass * (a * a + c * c) / 12, mass * (a * a + b * b) / 12];
      } else if (g.type === 'cylinder') {
        const r = g.radius, hh = g.halfHeight || 0.015;
        const Iaxial = mass * r * r / 2;
        const Iperp = mass * (3 * r * r + (2 * hh) ** 2) / 12;
        if (g.fromto) {
          const ft = g.fromto, L = 2 * hh;
          const ddx = ft[3] - ft[0], ddy = ft[4] - ft[1], ddz = ft[5] - ft[2];
          if (L > 1e-10) { const ax = [ddx / L, ddy / L, ddz / L]; Ii = [Iperp + (Iaxial - Iperp) * ax[0] * ax[0], Iperp + (Iaxial - Iperp) * ax[1] * ax[1], Iperp + (Iaxial - Iperp) * ax[2] * ax[2]]; }
          else Ii = [Iperp, Iperp, Iaxial];
        } else Ii = [Iperp, Iperp, Iaxial];
      } else Ii = [0, 0, 0];
      const dx = center[0] - com[0], dy = center[1] - com[1], dz = center[2] - com[2];
      inertia[0] += Ii[0] + mass * (dy * dy + dz * dz);
      inertia[1] += Ii[1] + mass * (dx * dx + dz * dz);
      inertia[2] += Ii[2] + mass * (dx * dx + dy * dy);
    }
    bodies.push({ name, parent: parentName, pos: worldPos, localPos, geoms, mass: totalMass, inertia, com });
    const jointEls = el.kids('joint').filter(j => (j.getAttribute('type') || 'hinge') !== 'free');
    if (fixedBodies.has(name)) {
      fixedJoints.push({ name: name + '_fixed', parent_body: parentName, child_body: name, localPos0: localPos });
    } else if (jointEls.length && parentName !== null) {
      const axesData = [], jointAxes = [];
      for (const je of jointEls) {
        const axis = _parseVec(je.getAttribute('axis') || '1 0 0', 3);
        jointAxes.push(axis);
        const rng = _parseVec(je.getAttribute('range') || '-3.14159 3.14159', 2);
        const jname = je.getAttribute('name');
        const act = actuatorMap[jname] || { gear: 100, maxForce: 100 };
        axesData.push({
          name: jname, mjcf_axis: axis,
          stiffness: parseFloat(je.getAttribute('stiffness') || '0'),
          damping: parseFloat(je.getAttribute('damping') || '0'),
          maxForce: act.maxForce,
          range: rng,
          armature: parseFloat(je.getAttribute('armature') || '0'),
        });
      }
      const { q, axisMap } = _computeJointFrame(jointAxes);
      joints.push({
        name: jointEls.length > 1 ? jointEls[0].getAttribute('name').replace(/_[^_]+$/, '') : jointEls[0].getAttribute('name'),
        parent_body: parentName, child_body: name,
        axes: axesData,
        axisMap: axisMap.slice(0, jointEls.length),
        localPos0: localPos, localRot: [q[3], q[0], q[1], q[2]],
        jointType: jointEls.length > 1 ? 'spherical' : 'revolute',
      });
    }
    for (const child of el.kids('body')) processBody(child, name, worldPos);
  }
  processBody(worldbody.kids('body')[0], null, [0, 0, 0]);

  const dofInfo = [];
  for (const actName of actuatorOrder) {
    for (const jdata of joints) {
      const ai = jdata.axes.findIndex(a => a.name === actName);
      if (ai >= 0) {
        dofInfo.push({ joint_name: jdata.name, axis_name: actName, physx_axis: jdata.axisMap[ai], child_body: jdata.child_body, range: jdata.axes[ai].range });
        break;
      }
    }
  }
  const kinematicJoints = [];
  let dofIdx = 0;
  for (let bi = 1; bi < bodies.length; bi++) {
    const bname = bodies[bi].name;
    const jdata = joints.find(j => j.child_body === bname);
    if (jdata) {
      const nDofs = jdata.axes.length;
      kinematicJoints.push({
        name: jdata.name, child_body: bname, type: nDofs > 1 ? 'SPHERICAL' : 'HINGE',
        dof_idx: dofIdx, dof_dim: nDofs, axis: nDofs === 1 ? jdata.axes[0].mjcf_axis : undefined,
      });
      dofIdx += nDofs;
    } else {
      kinematicJoints.push({ name: bname, child_body: bname, type: 'FIXED', dof_idx: dofIdx, dof_dim: 0 });
    }
  }
  return { bodies, joints, fixedJoints, actuatorOrder, dofInfo, kinematicJoints, act_dim: actuatorOrder.length };
}

// The JSON that the export script stores under the 'mimickit_config' metadata key (same protobuf scan as multi.html).
export function extractOnnxMetadata(buffer) {
  const bytes = new Uint8Array(buffer);
  const sentinel = new TextEncoder().encode('mimickit_config');
  outer: for (let i = 0; i < bytes.length - sentinel.length - 10; i++) {
    for (let j = 0; j < sentinel.length; j++) if (bytes[i + j] !== sentinel[j]) continue outer;
    const start = i + sentinel.length;
    for (let k = start; k < Math.min(start + 20, bytes.length); k++) {
      if (bytes[k] !== 0x12) continue;
      let len = 0, shift = 0, pos = k + 1;
      while (pos < bytes.length) {
        const b = bytes[pos++];
        len |= (b & 0x7f) << shift;
        shift += 7;
        if ((b & 0x80) === 0) break;
      }
      if (len > 0 && pos + len <= bytes.length) return JSON.parse(new TextDecoder().decode(bytes.subarray(pos, pos + len)));
      break;
    }
  }
  return null;
}

// Per-model tables from the metadata (multi.html loadModel). Torque limits are off, as in multi.html's default.
export function buildModel(meta) {
  const hd = parseMJCF(meta.mjcf_xml);
  for (const k of ['obs_dim', 'act_dim', 'base_obs_dim', 'task_obs_dim', 'task_kind', 'key_bodies', 'init_pose', 'global_obs', 'contact_height'])
    hd[k] = meta[k];
  hd.task_cfg = meta.task_cfg || {};
  hd.init_states = meta.init_states || null;
  hd.model_kind = meta.model_kind || 'smp';
  hd.char_obs_history = meta.char_obs_history || 0;
  hd.contact_phase_max_time = meta.contact_phase_max_time || 1.0;
  // PhysX wasm swing axis order differs from Isaac Lab: spherical joints use axes 0, 1, 2 in order
  for (const kj of hd.kinematicJoints) {
    if (kj.type !== 'SPHERICAL') continue;
    for (let d = 0; d < 3; d++) hd.dofInfo[kj.dof_idx + d].physx_axis = d;
  }
  for (const j of hd.joints) if (j.jointType === 'spherical' && j.axisMap) j.axisMap = [0, 1, 2];
  for (const j of hd.joints) for (const ax of j.axes) ax.maxForce = 1e9;
  const bodyNames = hd.bodies.map(b => b.name);
  hd.key_body_ids = (meta.key_bodies || []).map(n => bodyNames.indexOf(n)).filter(i => i >= 0);
  hd.foot_body_ids = (meta.foot_bodies || []).map(n => bodyNames.indexOf(n)).filter(i => i >= 0);
  const ip = meta.init_pose;
  hd.init_root_pos = [ip[0], ip[1], ip[2]];
  hd.init_root_rot_quat = expMapToQuat(ip[3], ip[4], ip[5]);
  hd.init_dof_pos = ip.slice(6);
  hd.tpose_pelvis_z = ip[2];
  // action bounds as char_env._build_action_bounds_pos (zero_center_action off)
  hd.action_low = new Float32Array(hd.act_dim);
  hd.action_high = new Float32Array(hd.act_dim);
  for (const kj of hd.kinematicJoints) {
    if (kj.type === 'FIXED') continue;
    const jdata = hd.joints.find(j => j.child_body === kj.child_body);
    if (!jdata) continue;
    if (kj.type === 'SPHERICAL') {
      let lo = 0, hi = 0;
      for (const ax of jdata.axes) { lo = Math.max(lo, Math.abs(ax.range[0])); hi = Math.max(hi, Math.abs(ax.range[1])); }
      const scale = 1.2 * Math.max(lo, hi);
      for (let d = 0; d < 3; d++) { hd.action_low[kj.dof_idx + d] = -scale; hd.action_high[kj.dof_idx + d] = scale; }
    } else {
      const ax = jdata.axes[0];
      const lo = ax.range[0], hi = ax.range[1];
      const mid = 0.5 * (hi + lo);
      const scale = 1.4 * Math.max(Math.abs(hi - mid), Math.abs(lo - mid));
      hd.action_low[kj.dof_idx] = mid - scale;
      hd.action_high[kj.dof_idx] = mid + scale;
    }
  }
  // standing start states: recorded with a stand command, slow, upright; else the init pose at rest
  const standZ = ip[2];
  hd.stand_states = (hd.init_states || []).filter(st => {
    const v = st.vel;
    return st.cmd && st.cmd[2] === 0 && Math.hypot(v[0], v[1], v[2]) < 0.5 && st.pose[2] > 0.9 * standZ;
  });
  if (!hd.stand_states.length) hd.stand_states = [{ pose: ip, vel: null }];
  hd.stand_z = standZ;
  hd.mass = hd.bodies.reduce((s, b) => s + b.mass, 0);
  return hd;
}
