#!/usr/bin/env python3
"""Resumable training-chain runner for the MimicKit GPC pipeline.

    python scripts/chain.py --queue configs/queue.txt

configs/queue.txt lists chain yaml files (one per line, '#' comments), run in order. The queue file and the
chain files are re-read whenever a stage or chain finishes, so later chains and budgets can be edited while
earlier ones run. Everything is restart-safe: kill it at any time and start the same command again.

A chain yaml:
    name: base
    out_root: output/base            # relative to physics/
    stages:
      - name: tracker
        type: train                  # mimickit/run.py, checkpointed, budget in minutes of training
        minutes: 90
        args: [--num_envs, 4096, --engine_config, ..., --env_config, ..., --agent_config, ...]
      - name: distill
        type: cmd                    # any command, run from MimicKit/; rerun from scratch when interrupted
        cmd: [python, tools/gpc_distill.py, ...]
        log: distill.log             # optional: stdout is also copied to out_root/<stage>/<log>

`{out}` in args/cmd is replaced by the absolute out_root. A train stage resumes from its model.pt (the
optimizer state and the replay buffer are not saved by MimicKit, so a resume costs a short warm-up).
State: <out_root>/<stage>/stage_state.json. Timings are appended to logs/timings.tsv.
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import time

import yaml

PHYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MK = os.path.join(PHYS, "MimicKit")
LOGS = os.path.join(PHYS, "logs")
child = None


def log(msg):
    line = "[chain {}] {}".format(time.strftime("%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    with open(os.path.join(LOGS, "chain.log"), "a") as f:
        f.write(line + "\n")


def load_state(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {"train_secs": 0.0, "done": False, "segments": 0}


def save_state(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.replace(tmp, path)


def gpu_mem_mb(pid):
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-compute-apps=pid,used_memory",
                                       "--format=csv,noheader,nounits"], text=True)
        for l in out.splitlines():
            p, m = [x.strip() for x in l.split(",")]
            if int(p) == pid:
                return int(m)
    except Exception:
        pass
    return 0


def last_log_row(log_file):
    # returns (wall_hours, samples, dict) of the last row of a MimicKit log.txt
    try:
        with open(log_file) as f:
            lines = [l for l in f.read().splitlines() if l.strip()]
        if len(lines) < 2:
            return None
        keys = lines[0].split()
        vals = lines[-1].split()
        row = dict(zip(keys, vals))
        return float(row["Wall_Time"]), float(row["Samples"]), row
    except Exception:
        return None


def subst(items, out_root):
    return [str(x).replace("{out}", out_root) for x in items]


def env_for_child():
    env = dict(os.environ)
    env["WANDB_MODE"] = "disabled"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def find_stage(chain_file, stage_name):
    with open(chain_file) as f:
        chain = yaml.safe_load(f)
    for s in chain["stages"]:
        if s["name"] == stage_name:
            return s
    return None


def run_train(chain_file, chain, stage, out_root):
    global child
    name = stage["name"]
    out_dir = os.path.join(out_root, name)
    os.makedirs(out_dir, exist_ok=True)
    state_file = os.path.join(out_dir, "stage_state.json")
    state = load_state(state_file)
    if state["done"]:
        return True
    model_file = os.path.join(out_dir, "model.pt")
    log_txt = os.path.join(out_dir, "log.txt")
    stdout_file = os.path.join(LOGS, "{}_{}.log".format(chain["name"], name))
    fails = 0
    peak_mem = state.get("peak_gpu_mb", 0)

    while True:
        budget = float(find_stage(chain_file, name)["minutes"]) * 60.0
        if state["train_secs"] >= budget and os.path.exists(model_file):
            break
        if os.path.exists(log_txt):
            os.replace(log_txt, os.path.join(out_dir, "log_seg{:02d}.txt".format(state["segments"])))
        cmd = [sys.executable, "mimickit/run.py", "--mode", "train", "--visualize", "false",
               "--out_dir", out_dir + "/"] + subst(stage["args"], out_root)
        if os.path.exists(model_file):
            cmd += ["--model_file", model_file]
        elif stage.get("init_model"):
            cmd += ["--model_file", subst([stage["init_model"]], out_root)[0]]
        state["segments"] += 1
        save_state(state_file, state)
        log("{}/{}: start segment {} ({:.1f} of {:.1f} min done){}".format(
            chain["name"], name, state["segments"], state["train_secs"] / 60, budget / 60,
            ", resuming from model.pt" if "--model_file" in cmd else ""))
        with open(stdout_file, "a") as so:
            child = subprocess.Popen(cmd, cwd=MK, stdout=so, stderr=subprocess.STDOUT, env=env_for_child())
        base = state["train_secs"]
        t_last_ckpt = os.path.getmtime(model_file) if os.path.exists(model_file) else 0.0
        over_since = None
        while child.poll() is None:
            time.sleep(20)
            peak_mem = max(peak_mem, gpu_mem_mb(child.pid))
            row = last_log_row(log_txt)
            if row is not None:
                state["train_secs"] = base + row[0] * 3600.0
                state["samples_segment"] = row[1]
                state["peak_gpu_mb"] = peak_mem
                state["last"] = {k: row[2].get(k) for k in ("Iteration", "Samples", "Test_Return",
                                                            "Test_Episode_Length", "Train_Return") if k in row[2]}
                save_state(state_file, state)
            budget = float(find_stage(chain_file, name)["minutes"]) * 60.0
            if state["train_secs"] >= budget:
                # stop right after the next checkpoint, or after 15 minutes without one
                over_since = over_since or time.time()
                ckpt = os.path.getmtime(model_file) if os.path.exists(model_file) else 0.0
                if ckpt > t_last_ckpt and ckpt >= over_since - 60 or time.time() - over_since > 900:
                    child.send_signal(signal.SIGTERM)
                    try:
                        child.wait(timeout=60)
                    except subprocess.TimeoutExpired:
                        child.kill()
                    break
        rc = child.poll()
        child = None
        if state["train_secs"] >= budget and os.path.exists(model_file):
            break
        fails += 1
        log("{}/{}: segment ended early (rc={}), failure {}".format(chain["name"], name, rc, fails))
        if fails >= 3:
            log("{}/{}: giving up, see {}".format(chain["name"], name, stdout_file))
            return False
        time.sleep(10)

    state["done"] = True
    state["peak_gpu_mb"] = peak_mem
    save_state(state_file, state)
    with open(os.path.join(LOGS, "timings.tsv"), "a") as f:
        f.write("{}\t{}\t{}\ttrain\t{:.1f} min\t{} MiB\t{}\n".format(
            time.strftime("%Y-%m-%d %H:%M"), chain["name"], name, state["train_secs"] / 60, peak_mem,
            json.dumps(state.get("last", {}))))
    log("{}/{}: done, {:.1f} min, peak GPU {} MiB, last {}".format(
        chain["name"], name, state["train_secs"] / 60, peak_mem, state.get("last")))
    return True


def run_cmd(chain, stage, out_root):
    global child
    name = stage["name"]
    out_dir = os.path.join(out_root, name)
    os.makedirs(out_dir, exist_ok=True)
    state_file = os.path.join(out_dir, "stage_state.json")
    state = load_state(state_file)
    if state["done"]:
        return True
    stdout_file = os.path.join(LOGS, "{}_{}.log".format(chain["name"], name))
    cmds = stage["cmds"] if "cmds" in stage else [stage["cmd"]]
    t0 = time.time()
    peak_mem = 0
    for cmd in cmds:
        cmd = subst(cmd, out_root)
        if cmd[0] == "python":
            cmd[0] = sys.executable
        log("{}/{}: {}".format(chain["name"], name, " ".join(cmd)))
        with open(stdout_file, "a") as so:
            so.write("\n$ {}\n".format(" ".join(cmd)))
            so.flush()
            child = subprocess.Popen(cmd, cwd=MK, stdout=so, stderr=subprocess.STDOUT, env=env_for_child())
        while child.poll() is None:
            time.sleep(10)
            peak_mem = max(peak_mem, gpu_mem_mb(child.pid))
        rc = child.returncode
        child = None
        if rc != 0:
            log("{}/{}: command failed (rc={}), see {}".format(chain["name"], name, rc, stdout_file))
            if not stage.get("optional", False):
                return False
            log("{}/{}: optional stage, continuing".format(chain["name"], name))
            break
    state["done"] = True
    state["train_secs"] = time.time() - t0
    state["peak_gpu_mb"] = peak_mem
    save_state(state_file, state)
    with open(os.path.join(LOGS, "timings.tsv"), "a") as f:
        f.write("{}\t{}\t{}\tcmd\t{:.1f} min\t{} MiB\t\n".format(
            time.strftime("%Y-%m-%d %H:%M"), chain["name"], name, (time.time() - t0) / 60, peak_mem))
    log("{}/{}: done in {:.1f} min".format(chain["name"], name, (time.time() - t0) / 60))
    return True


def run_chain(chain_file):
    i = 0
    while True:
        with open(chain_file) as f:
            chain = yaml.safe_load(f)
        if i >= len(chain["stages"]):
            return True
        stage = chain["stages"][i]
        out_root = os.path.join(PHYS, chain["out_root"])
        os.makedirs(out_root, exist_ok=True)
        ok = run_train(chain_file, chain, stage, out_root) if stage.get("type", "train") == "train" \
            else run_cmd(chain, stage, out_root)
        if not ok:
            return False
        i += 1


def read_queue(queue_file):
    with open(queue_file) as f:
        return [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]


def on_term(signum, frame):
    if child is not None and child.poll() is None:
        child.send_signal(signal.SIGTERM)
        try:
            child.wait(timeout=30)
        except subprocess.TimeoutExpired:
            child.kill()
    log("terminated by signal {}".format(signum))
    sys.exit(143)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--queue", default=None)
    parser.add_argument("chains", nargs="*")
    args = parser.parse_args()
    os.makedirs(LOGS, exist_ok=True)
    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGINT, on_term)

    finished = set()
    while True:
        chains = list(args.chains) + (read_queue(os.path.join(PHYS, args.queue)) if args.queue else [])
        todo = [c for c in chains if c not in finished]
        if not todo:
            break
        chain_file = os.path.join(PHYS, todo[0])
        log("chain {}".format(todo[0]))
        ok = run_chain(chain_file)
        log("chain {} {}".format(todo[0], "finished" if ok else "FAILED"))
        subprocess.call(["tm-notify", "physics training", "chain {} {}".format(
            os.path.basename(todo[0]), "finished" if ok else "FAILED"), "--tag", "phystrain"])
        finished.add(todo[0])
    log("queue empty, exiting")


if __name__ == "__main__":
    main()
