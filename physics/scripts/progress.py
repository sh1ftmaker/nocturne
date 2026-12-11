#!/usr/bin/env python3
"""Prints the learning curve of a stage: python scripts/progress.py output/base/tracker [every_n_rows]"""
import sys, glob, os
d = sys.argv[1]; every = int(sys.argv[2]) if len(sys.argv) > 2 else 1
for f in sorted(glob.glob(os.path.join(d, "log_seg*.txt"))) + [os.path.join(d, "log.txt")]:
    if not os.path.exists(f): continue
    L = [l.split() for l in open(f) if l.strip()]
    h = {k: i for i, k in enumerate(L[0])}
    print(os.path.basename(f))
    for n, r in enumerate(L[1:]):
        if n % every and n != len(L) - 2: continue
        g = lambda k: float(r[h[k]]) if k in h else float("nan")
        print("  it %6d  %6.1f min  %6.1fM samples  test_ret %6.1f  test_len %6.1f  train_ret %6.1f" % (
            g("Iteration"), g("Wall_Time") * 60, g("Samples") / 1e6, g("Test_Return"), g("Test_Episode_Length"), g("Train_Return")))
