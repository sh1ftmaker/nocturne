#!/usr/bin/env python3
"""Command-following summary of rollouts recorded by tools/gpc_distill.py --rollout_file (or
tools/stumble_rollout.py): for each rollout, by commanded speed band, the mean speed error, the drift when
the command is to stand, and the share of time the character is down.

    python scripts/eval_stand.py name=file.npz [name=file.npz ...]
"""
import sys
import numpy as np

print("{:10s} {:>12s} {:>8s} {:>10s} {:>10s} {:>8s}".format("rollout", "cmd band", "share", "speed m/s", "err m/s", "down"))
for arg in sys.argv[1:]:
    name, f = arg.split("=", 1)
    d = np.load(f)
    if "cmd" not in d:
        continue
    cmd = d["cmd"][..., :2]            # [envs, steps, 2] commanded velocity
    vel = d["root_vel"][..., :2]
    h = d["root_h"]
    n = min(cmd.shape[1], vel.shape[1], h.shape[1])
    cmd, vel, h = cmd[:, :n], vel[:, :n], h[:, :n]
    cs = np.linalg.norm(cmd, axis=-1)
    sp = np.linalg.norm(vel, axis=-1)
    err = np.linalg.norm(vel - cmd, axis=-1)
    stand_h = 0.7 * np.percentile(h, 90)
    down = h < stand_h
    # skip the first second of each rollout (start states)
    t0 = 30
    for lo, hi in ((-1, 0.05), (0.05, 1.0), (1.0, 2.0), (2.0, 9.0)):
        m = (cs > lo) & (cs <= hi)
        m[:, :t0] = False
        if m.sum() == 0:
            continue
        up = m & ~down
        print("{:10s} {:>12s} {:8.1%} {:10.2f} {:10.2f} {:8.1%}".format(
            name, "stand" if hi < 0.1 else "{:.1f}-{:.1f}".format(max(lo, 0), hi), m.mean(),
            sp[up].mean() if up.any() else float("nan"), err[up].mean() if up.any() else float("nan"), down[m].mean()))
