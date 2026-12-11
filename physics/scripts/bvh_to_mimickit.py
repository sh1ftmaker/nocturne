#!/usr/bin/env python3
"""Retargets BVH clips whose rest pose is a T-pose (100STYLE; Y up, Z forward, +X left, centimetres) to the
MimicKit humanoid (Z up, X forward, +Y left, T-pose rest), and writes MimicKit .pkl motions.

Both skeletons rest in a T-pose with identity rotations, so the global rotation of each humanoid body is the
global rotation of its source bone with the axes relabelled. Local joint rotations follow from the humanoid's
hierarchy; elbows and knees keep only the rotation about their hinge axis. The root translation is scaled by
the leg-length ratio, and each clip is shifted vertically so that its feet rest on the ground.

    python scripts/bvh_to_mimickit.py --set guest      # the clip list in GUEST_SET below
    python scripts/bvh_to_mimickit.py --bvh a.bvh --start 100 --stop 900 --out x.pkl

Output: data/motions_nocturne/humanoid/style100_*.pkl (not committed: retarget again from the dataset).
"""
import argparse
import csv
import os
import pickle
import sys

import numpy as np
from scipy.spatial.transform import Rotation as R

PHYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE100 = os.path.join(PHYS, "data/datasets/100style/bvh/100STYLE")
OUT_DIR = os.path.join(PHYS, "data/motions_nocturne/humanoid")

# humanoid body -> source bone (100STYLE names)
BODY_MAP = {
    "pelvis": "Hips", "torso": "Chest3", "head": "Head",
    "right_upper_arm": "RightShoulder", "right_lower_arm": "RightElbow",
    "left_upper_arm": "LeftShoulder", "left_lower_arm": "LeftElbow",
    "right_thigh": "RightHip", "right_shin": "RightKnee", "right_foot": "RightAnkle",
    "left_thigh": "LeftHip", "left_shin": "LeftKnee", "left_foot": "LeftAnkle",
}
# humanoid joints in dof order: (child body, parent body, kind, hinge axis)
JOINTS = [
    ("torso", "pelvis", "sph", None), ("head", "torso", "sph", None),
    ("right_upper_arm", "torso", "sph", None), ("right_lower_arm", "right_upper_arm", "hinge", [0, 0, 1]),
    ("left_upper_arm", "torso", "sph", None), ("left_lower_arm", "left_upper_arm", "hinge", [0, 0, 1]),
    ("right_thigh", "pelvis", "sph", None), ("right_shin", "right_thigh", "hinge", [0, 1, 0]),
    ("right_foot", "right_shin", "sph", None),
    ("left_thigh", "pelvis", "sph", None), ("left_shin", "left_thigh", "hinge", [0, 1, 0]),
    ("left_foot", "left_shin", "sph", None),
]
HINGE_RANGE = {"right_lower_arm": (0.0, 2.7925), "left_lower_arm": (-2.7925, 0.0),
               "right_shin": (0.0, 2.7925), "left_shin": (0.0, 2.7925)}
HUMANOID_LEG = 0.421546 + 0.409870
HUMANOID_SOLE = 0.05
# BVH (x left, y up, z forward) -> humanoid (x forward, y left, z up)
C = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])

# (style, type, weight, max seconds) for the guest set: standing, slow and normal walking, starts/stops/turns
GUEST_SET = [
    ("Neutral", "ID", 3.0, 60), ("Neutral", "FW", 2.0, 60), ("Neutral", "TR1", 3.0, 90),
    ("Neutral", "BW", 0.5, 30), ("Neutral", "SW", 0.5, 30), ("Neutral", "FR", 1.0, 40),
    ("Old", "ID", 1.0, 30), ("Old", "FW", 1.5, 60), ("Old", "TR1", 1.0, 60),
    ("Depressed", "ID", 1.0, 30), ("Depressed", "FW", 1.0, 40),
    ("Proud", "ID", 1.0, 30), ("Proud", "FW", 1.0, 40),
    ("Elated", "ID", 1.0, 30), ("Elated", "FW", 0.5, 30),
    ("Texting", "ID", 1.0, 30), ("Texting", "FW", 1.0, 40),
    ("Tiptoe", "FW", 0.25, 20),
]


def parse_bvh(path):
    names, parents, offsets, channels = [], [], [], []
    stack = []
    with open(path) as f:
        lines = f.read().split("\n")
    i = 0
    end_site = False
    while i < len(lines):
        t = lines[i].split()
        i += 1
        if not t:
            continue
        if t[0] in ("ROOT", "JOINT"):
            names.append(t[1])
            parents.append(stack[-1] if stack else -1)
            offsets.append(None)
            channels.append(None)
            cur = len(names) - 1
        elif t[0] == "End":
            end_site = True
        elif t[0] == "{":
            stack.append(cur if not end_site else -2)
        elif t[0] == "}":
            if stack.pop() == -2:
                end_site = False
        elif t[0] == "OFFSET" and not end_site:
            offsets[cur] = [float(x) for x in t[1:4]]
        elif t[0] == "CHANNELS":
            channels[cur] = t[2:]
        elif t[0] == "MOTION":
            break
    num_frames = int(lines[i].split()[1])
    frame_time = float(lines[i + 1].split()[2])
    data = np.array([[float(x) for x in l.split()] for l in lines[i + 2:i + 2 + num_frames] if l.strip()])
    return names, parents, np.array(offsets), channels, data, frame_time


def bvh_global(names, parents, offsets, channels, data):
    # returns the root positions [T, 3] and the global rotation matrices {bone: [T, 3, 3]} in BVH axes
    T = data.shape[0]
    col = 0
    glob = {}
    root_pos = None
    for j, name in enumerate(names):
        ch = channels[j]
        vals = data[:, col:col + len(ch)]
        col += len(ch)
        rot_ch = [c for c in ch if c.endswith("rotation")]
        pos_ch = [c for c in ch if c.endswith("position")]
        if pos_ch:
            idx = [ch.index(a + "position") for a in "XYZ"]
            root_pos = vals[:, idx]
        order = "".join(c[0] for c in rot_ch)   # intrinsic rotations in channel order
        ridx = [ch.index(c) for c in rot_ch]
        local = R.from_euler(order.upper(), vals[:, ridx], degrees=True).as_matrix()
        glob[name] = local if parents[j] < 0 else glob[names[parents[j]]] @ local
    return root_pos, glob


def twist_angle(rot, axis):
    # angle of the rotation about `axis` (swing-twist decomposition)
    q = rot.as_quat()  # xyzw
    axis = np.array(axis, dtype=float)
    proj = q[:, :3] @ axis
    return 2.0 * np.arctan2(proj, q[:, 3])


def retarget(path, start, stop):
    names, parents, offsets, channels, data, frame_time = parse_bvh(path)
    data = data[start:stop]
    root_pos_b, glob_b = bvh_global(names, parents, offsets, channels, data)
    T = data.shape[0]
    glob_h = {b: C @ glob_b[s] @ C.T for b, s in BODY_MAP.items()}

    # leg length of the source skeleton
    def off(n):
        return np.linalg.norm(offsets[names.index(n)])
    src_leg = off("RightKnee") + off("RightAnkle")
    scale = HUMANOID_LEG / src_leg

    root_pos = (root_pos_b @ C.T) * scale
    root_rot = R.from_matrix(glob_h["pelvis"])
    dofs = []
    for child, parent, kind, axis in JOINTS:
        local = R.from_matrix(np.transpose(glob_h[parent], (0, 2, 1)) @ glob_h[child])
        if kind == "sph":
            dofs.append(local.as_rotvec())
        else:
            ang = twist_angle(local, axis)
            ang = (ang + np.pi) % (2 * np.pi) - np.pi
            lo, hi = HINGE_RANGE[child]
            dofs.append(np.clip(ang, lo, hi)[:, None])
    frames = np.concatenate([root_pos, root_rot.as_rotvec()] + dofs, axis=1)

    # start at the origin, facing +x
    heading = np.arctan2(glob_h["pelvis"][0, 1, 0], glob_h["pelvis"][0, 0, 0])
    Rz = R.from_euler("z", -heading)
    frames[:, 0:3] = Rz.apply(frames[:, 0:3] - np.array([frames[0, 0], frames[0, 1], 0.0]))
    frames[:, 3:6] = (Rz * root_rot).as_rotvec()
    return frames, 1.0 / frame_time, scale


_kin = None


def kin_model():
    global _kin
    if _kin is None:
        sys.path.insert(0, os.path.join(PHYS, "MimicKit", "mimickit"))
        import torch
        import anim.mjcf_char_model as mjcf_char_model
        _kin = mjcf_char_model.MJCFCharModel("cpu")
        cwd = os.getcwd()
        os.chdir(os.path.join(PHYS, "MimicKit"))
        _kin.load("data/assets/humanoid/humanoid.xml")
        os.chdir(cwd)
    return _kin


def foot_fix(frames):
    # shifts the clip vertically so that the lower foot is on the ground for most of the clip
    import torch
    kin = kin_model()
    fr = torch.tensor(frames, dtype=torch.float32)
    sys.path.insert(0, os.path.join(PHYS, "MimicKit", "mimickit"))
    import util.torch_util as torch_util
    root_rot = torch_util.exp_map_to_quat(fr[:, 3:6])
    joint_rot = kin.dof_to_rot(fr[:, 6:])
    body_pos, body_rot = kin.forward_kinematics(fr[:, 0:3], root_rot, joint_rot)
    ids = [kin.get_body_id("right_foot"), kin.get_body_id("left_foot")]
    # the corners of the sole of each foot
    corners = torch.tensor([[0.1335, 0.045, -0.05], [0.1335, -0.045, -0.05], [-0.0435, 0.045, -0.05],
                            [-0.0435, -0.045, -0.05]])
    lows = []
    for i in ids:
        p = body_pos[:, i].unsqueeze(1) + torch_util.quat_rotate(body_rot[:, i].unsqueeze(1).expand(-1, 4, -1), corners.unsqueeze(0).expand(fr.shape[0], -1, -1))
        lows.append(p[..., 2].min(dim=1).values)
    low = torch.minimum(lows[0], lows[1]).numpy()
    shift = -np.percentile(low, 10)
    frames[:, 2] += shift
    return shift, float(np.percentile(low + shift, 1)), float((low + shift).max())


def save(frames, fps, out_file, loop_mode=0):
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "wb") as f:
        pickle.dump({"loop_mode": loop_mode, "fps": float(fps), "frames": frames.astype(np.float32).tolist()}, f)


def clip_stats(frames, fps):
    k = max(1, int(fps / 3))
    v = np.linalg.norm(frames[k:, :2] - frames[:-k, :2], axis=1) * fps / k
    return dict(dur=len(frames) / fps, speed_mean=float(v.mean()), speed_p10=float(np.percentile(v, 10)),
                speed_p90=float(np.percentile(v, 90)), root_h=float(frames[:, 2].mean()),
                stand_frac=float((v < 0.15).mean()), slow_frac=float(((v >= 0.15) & (v < 0.9)).mean()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="")
    ap.add_argument("--bvh", default="")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--stop", type=int, default=None)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    if args.bvh:
        frames, fps, scale = retarget(args.bvh, args.start, args.stop)
        print("foot fix", foot_fix(frames))
        save(frames, fps, args.out)
        print(args.out, clip_stats(frames, fps))
        return

    assert args.set == "guest"
    cuts = {}
    with open(os.path.join(STYLE100, "Frame_Cuts.csv")) as f:
        for row in csv.DictReader(f):
            cuts[row["STYLE_NAME"]] = row
    entries = []
    for style, typ, weight, max_s in GUEST_SET:
        path = os.path.join(STYLE100, style, "{}_{}.bvh".format(style, typ))
        if not os.path.exists(path) or cuts[style][typ + "_START"] == "N/A":
            print("missing", path)
            continue
        start, stop = int(cuts[style][typ + "_START"]), int(cuts[style][typ + "_STOP"])
        stop = min(stop, start + int(max_s * 60))
        frames, fps, scale = retarget(path, start, stop)
        shift, low1, lowmax = foot_fix(frames)
        out = os.path.join(OUT_DIR, "style100_{}_{}.pkl".format(style.lower(), typ.lower()))
        save(frames, fps, out)
        st = clip_stats(frames, fps)
        print("{:28s} {:5.1f}s speed {:.2f} (p10 {:.2f} p90 {:.2f}) stand {:.0%} slow {:.0%} root_h {:.3f} scale {:.3f} "
              "zshift {:+.3f} low1% {:+.3f}".format(os.path.basename(out), st["dur"], st["speed_mean"], st["speed_p10"],
                                                    st["speed_p90"], st["stand_frac"], st["slow_frac"], st["root_h"], scale, shift, low1))
        entries.append((out, weight, st))
    import yaml
    with open(os.path.join(OUT_DIR, "style100_guest_index.yaml"), "w") as f:
        yaml.safe_dump([{"file": os.path.relpath(o, os.path.join(PHYS, "MimicKit")), "weight": w,
                         **{k: round(v, 3) for k, v in st.items()}} for o, w, st in entries], f, sort_keys=False)


if __name__ == "__main__":
    main()
