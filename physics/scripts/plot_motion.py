#!/usr/bin/env python3
"""Stick-figure contact sheet of MimicKit motions (front, side and top views), to eyeball a retarget.
    python scripts/plot_motion.py out.png [--char MimicKit/data/assets/humanoid/humanoid.xml] a.pkl b.pkl ..."""
import os, sys, pickle
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
PHYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PHYS, "MimicKit", "mimickit"))
import torch
import anim.mjcf_char_model as mjcf_char_model
import util.torch_util as torch_util
args = sys.argv[1:]
out = args.pop(0)
char = os.path.join(PHYS, "MimicKit/data/assets/humanoid/humanoid.xml")
if args[0] == "--char":
    args.pop(0); char = os.path.abspath(args.pop(0))
kin = mjcf_char_model.MJCFCharModel("cpu"); kin.load(char)
names = kin.get_body_names()
par = [kin.get_parent_id(j) for j in range(len(names))]
K = 7
fig, axes = plt.subplots(len(args), 3, figsize=(18, 3.6 * len(args)), squeeze=False)
for r, f in enumerate(args):
    d = pickle.load(open(f, "rb")); fr = torch.tensor(np.array(d["frames"]), dtype=torch.float32)
    ids = np.linspace(0, len(fr) - 1, K).astype(int) if len(fr) > 400 else np.linspace(0, min(len(fr) - 1, int(d["fps"] * 1.2)), K).astype(int)
    fr = fr[ids]
    bp, br = kin.forward_kinematics(fr[:, :3], torch_util.exp_map_to_quat(fr[:, 3:6]), kin.dof_to_rot(fr[:, 6:]))
    bp = bp.numpy()
    for c, (ax, (a, b, ttl)) in enumerate(zip(axes[r], [(1, 2, "front (y,z)"), (0, 2, "side (x,z)"), (0, 1, "top (x,y)")])):
        for k in range(K):
            p = bp[k].copy(); p[:, 0] -= bp[k, 0, 0]; p[:, 1] -= bp[k, 0, 1]
            offx = k * 1.3
            for j in range(1, len(names)):
                col = "tab:red" if names[j].startswith("right") else ("tab:blue" if names[j].startswith("left") else "k")
                ax.plot([p[j, a] + offx, p[par[j], a] + offx], [p[j, b], p[par[j], b]], color=col, lw=2)
        if b == 2: ax.axhline(0, color="gray", lw=0.5)
        ax.set_aspect("equal"); ax.set_title("{}  {}".format(os.path.basename(f), ttl), fontsize=9)
plt.tight_layout(); plt.savefig(out, dpi=60)
