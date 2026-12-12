// Whole-body clips for the physics characters: a second controller per kind (the tracker that physics/ trains on
// motion-capture clips) plays a given clip with the body's own muscles, keeping its balance as it goes. Runs in the
// physics worker, next to the walking controller (worker.js). Files by physics/scripts/export_moves.py:
//   moves_<kind>.onnx  [n, obs] -> [n, 28] joint targets
//   moves_<kind>.bin   uint32 header length, JSON header, int16 frames at 30 fps
//
// What the tracker sees: the character as the walking controller sees it (the same first numbers of the observation),
// then the clip's next second in ten frames, seen from the first of those. So it does not matter where the
// character stands or which way it faces: the clip is played from there.
import { quatRotateVec, quatMul, axisAngleToQuat, expMapToQuat, calcHeadingQuatInv, quatToTanNorm } from './model.js';

const EASE_IN = 8, EASE_OUT = 10; // control steps (30 a second) between the two controllers

export function parseMoves(buffer, model) {
  const hl = new DataView(buffer).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, hl)));
  const raw = new Int16Array(buffer, 4 + hl);
  const { stride, steps, scale } = head;
  const joints = model.kinematicJoints.filter((j) => j.type === 'SPHERICAL' || j.type === 'HINGE');
  const keys = (stride - 35) / 3;
  const block = 9 + 6 * model.kinematicJoints.length + 3 * keys;
  if (block * steps.length !== head.tar) throw new Error(`moves: a clip frame makes ${block * steps.length} numbers, not ${head.tar}`);
  const clips = new Map(head.clips.map((c) => [c.name, c]));

  /** The clip's frames k + steps[i] as the tracker sees them, into out at off. */
  function target(clip, k, out, off) {
    let o = off, inv = null, x0 = 0, y0 = 0;
    for (const s of steps) {
      const f = (clip.at + Math.min(k + s, clip.n - 1)) * stride;
      const x = raw[f] / scale[0], y = raw[f + 1] / scale[0], z = raw[f + 2] / scale[0];
      const q = [raw[f + 3] / scale[1], raw[f + 4] / scale[1], raw[f + 5] / scale[1], raw[f + 6] / scale[1]];
      const ql = 1 / Math.hypot(q[0], q[1], q[2], q[3]);
      for (let i = 0; i < 4; i++) q[i] *= ql;
      if (!inv) { inv = calcHeadingQuatInv(q); x0 = x; y0 = y; }
      const p = quatRotateVec(inv, [x - x0, y - y0, 0]);
      out[o++] = p[0]; out[o++] = p[1]; out[o++] = z;
      o = put(out, o, quatToTanNorm(quatMul(inv, q)));
      for (const j of model.kinematicJoints) {
        const d = f + 7 + j.dof_idx;
        let r = [0, 0, 0, 1];
        if (j.type === 'SPHERICAL') r = expMapToQuat(raw[d] / scale[2], raw[d + 1] / scale[2], raw[d + 2] / scale[2]);
        else if (j.type === 'HINGE') r = axisAngleToQuat(j.axis, raw[d] / scale[2]);
        o = put(out, o, quatToTanNorm(r));
      }
      for (let i = 0; i < keys; i++) {
        const d = f + 35 + 3 * i;
        o = put(out, o, quatRotateVec(inv, [raw[d] / scale[3], raw[d + 1] / scale[3], raw[d + 2] / scale[3]]));
      }
    }
    return o - off;
  }
  return { head, clips, target, joints: joints.length, list: head.clips.map((c) => ({ name: c.name, as: c.as, seconds: c.n / head.fps })) };
}

function put(out, o, v) { for (let i = 0; i < v.length; i++) out[o++] = v[i]; return o; }

/** How much of the clip's controller there is at step k of n (the rest is the walking one's, standing). */
export function share(k, n) {
  const t = Math.max(0, Math.min(1, Math.min((k + 1) / EASE_IN, (n - k) / EASE_OUT)));
  return t * t * (3 - 2 * t);
}
