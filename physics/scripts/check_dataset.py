#!/usr/bin/env python3
"""Sanity check of a tracker env config and its dataset in Isaac Gym, without an agent: every environment
plays the reference pose of its clip as PD targets for a few seconds. Reports, per clip, how many episodes
terminate early. A clip that fails far more often than the stock clips is badly retargeted (feet under the
ground, impossible poses). Uses about 1 GB of GPU memory, so it can run next to a training job.

    cd MimicKit && python ../scripts/check_dataset.py ../configs/guest/tracker_env.yaml [num_envs] [steps]
"""
import os, sys
import isaacgym  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "MimicKit", "mimickit"))
import numpy as np
import torch
import envs.env_builder as env_builder
import envs.base_env as base_env
import util.mp_util as mp_util
import run

env_file = sys.argv[1]
num_envs = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
steps = int(sys.argv[3]) if len(sys.argv) > 3 else 150
run.disable_torch_compile()
mp_util.init(0, 1, "cuda:0", 6399)
env = env_builder.build_env(env_file, "data/engines/isaac_gym_engine.yaml", num_envs, "cuda:0", visualize=False)
lib = env._motion_lib
n_motions = lib.get_num_motions()
names = [os.path.basename(f) for f in lib._motion_files] if hasattr(lib, "_motion_files") else [str(i) for i in range(n_motions)]
fails = torch.zeros(n_motions); eps = torch.zeros(n_motions); lens = torch.zeros(n_motions)
ep_len = torch.zeros(num_envs, device="cuda:0")
obs, info = env.reset()
with torch.no_grad():
    for t in range(steps):
        a = env._ref_dof_pos.clone()
        mids = env._motion_ids.clone()
        obs, r, done, info = env.step(a)
        ep_len += 1
        d = done != 0
        if d.any():
            ids = d.nonzero().flatten()
            for i in ids.tolist():
                m = int(mids[i]); eps[m] += 1; lens[m] += float(ep_len[i])
                fails[m] += float(done[i] == base_env.DoneFlags.FAIL.value)
            ep_len[ids] = 0
            env.reset(ids)
print("{:40s} {:>6s} {:>6s} {:>8s}".format("clip", "eps", "fail%", "mean_len"))
groups = {}
for m in range(n_motions):
    if eps[m] > 0:
        g = "style100" if "style100" in names[m] else ("getup" if "getup" in names[m] else "stock")
        groups.setdefault(g, []).append((fails[m].item(), eps[m].item(), lens[m].item()))
        if "style100" in names[m] or "getup" in names[m] or m < 3:
            print("{:40s} {:6.0f} {:6.1f} {:8.1f}".format(names[m][:40], eps[m], 100 * fails[m] / eps[m], lens[m] / eps[m]))
for g, v in groups.items():
    f, e, l = map(sum, zip(*v))
    print("GROUP {:10s} episodes {:6.0f} fail {:5.1f}%  mean length {:6.1f} steps".format(g, e, 100 * f / e, l / e))
