#!/usr/bin/env python3
"""Generates the config files of one GPC chain (tracker -> prior -> adapter -> distil -> export -> eval)
from the templates in MimicKit/data, into configs/<name>/ and configs/chains/<name>.yaml.

    python scripts/make_chain.py base
    python scripts/make_chain.py guest
    python scripts/make_chain.py mascot
    python scripts/make_chain.py guest178
    python scripts/make_chain.py smoke

The variants are defined in VARIANTS below. Paths inside the generated files are relative to MimicKit/,
which is the working directory of every training command.
"""
import copy
import os
import sys

import yaml

PHYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MK = os.path.join(PHYS, "MimicKit")

CONTACT_HEIGHT = 0.0646  # the value of the stock humanoid on the locomotion set (docs/README_GPC.md)

# sustained external forces ("grabs"), see patches/mimickit_nocturne.patch (deepmimic_env.py)
GRAB = {
    "grab_prob": 0.5,                 # share of the environments that get grabbed at all in an episode
    "grab_interval_min": 2.0,         # s between grabs
    "grab_interval_max": 6.0,
    "grab_time_min": 0.4,             # s that a grab lasts
    "grab_time_max": 3.0,
    "grab_bodies": ["torso", "pelvis", "right_hand", "left_hand"],
    "grab_body_weights": [0.4, 0.2, 0.2, 0.2],
    "grab_force_max": [250.0, 250.0, 100.0, 100.0],   # N, constant-force mode, per body
    "grab_spring_prob": 0.5,          # share of the grabs that hold the body at a moving anchor instead
    "grab_spring_k": [2500.0, 2500.0, 500.0, 500.0],  # N/m
    "grab_spring_d": [250.0, 250.0, 30.0, 30.0],      # N s/m
    "grab_spring_force_max": [600.0, 600.0, 200.0, 200.0],
    "grab_anchor_vel_max": 1.2,       # m/s, the anchor drifts with a random velocity (carried / dragged)
    "grab_anchor_lift_max": 0.25,     # m, the anchor may be raised (picked up)
}

# arms that are told what to do while the rest keeps the balance (a wave, a hug, holding hands, carrying), see
# _update_arm_cmd in deepmimic_env.py. The game drives the arms the same way (web/src/physics/worker.js "arms")
ARMS = {
    "arm_cmd_prob": 0.7,
    "arm_cmd_interval_min": 1.0,
    "arm_cmd_interval_max": 4.0,
    "arm_cmd_time_min": 1.0,
    "arm_cmd_time_max": 8.0,
    "arm_cmd_wave": 0.5,
    "arm_load_prob": 0.5,
}

VARIANTS = {
    # the stock robust chain of docs/WORK_SUMMARY.md ("gpc_robust3")
    "base": {
        "out_root": "output/base",
        "minutes": {"tracker": 45, "prior": 30, "adapter": 45},
        "distill_steps": 15000,
        "env_all": {},
        "env_steer": {},
        "web_name": "gpc_base",
    },
    # guest: can stand still and walk slowly, grabs, no action noise in the adapter (stumbles)
    "guest": {
        "out_root": "output/guest",
        "minutes": {"tracker": 75, "prior": 45, "adapter": 120},
        "distill_steps": 15000,
        "dataset": "../configs/datasets/dataset_guest.yaml",
        "env_all": {},
        "env_steer": dict({
            "tar_speed_min": 0.0,
            "tar_speed_max": 3.5,
            "tar_speed_zero_prob": 0.25,   # share of the commands that are "stand still"
            "tar_speed_stand": 0.3,        # commands below this are rewarded for standing in place
            "action_noise_std": 0.015,
        }, **GRAB),
        "web_name": "gpc_guest",
    },
    # mascot: 2.45 m plush body, same joints
    "mascot": {
        "out_root": "output/mascot",
        "minutes": {"tracker": 90, "prior": 45, "adapter": 120},
        "distill_steps": 15000,
        "dataset": "../configs/datasets/dataset_mascot.yaml",
        "char_file": "../assets/mascot/mascot.xml",
        "contact_height": None,            # filled from assets/mascot/mascot_meta.yaml
        "env_all": {},
        "env_steer": dict({
            "tar_speed_min": 0.0,
            "tar_speed_max": 3.0,
            "tar_speed_zero_prob": 0.25,
            "tar_speed_stand": 0.3,
            "action_noise_std": 0.015,
        }, **GRAB),
        "web_name": "gpc_mascot",
    },
    # guest on a 1.78 m body (the stock humanoid scaled by 1.105). Not in configs/queue.txt by default
    "guest178": {
        "out_root": "output/guest178",
        "minutes": {"tracker": 75, "prior": 45, "adapter": 120},
        "distill_steps": 15000,
        "dataset": "../configs/datasets/dataset_guest178.yaml",
        "char_file": "../assets/guest178/guest178.xml",
        "env_all": {},
        "env_steer": dict({
            "tar_speed_min": 0.0,
            "tar_speed_max": 3.5,
            "tar_speed_zero_prob": 0.25,
            "tar_speed_stand": 0.3,
            "action_noise_std": 0.015,
        }, **GRAB),
        "web_name": "gpc_guest178",
    },
    # mascot, second controller: faster, arms on command, loads in the arms; a new adapter on the mascot chain's
    # tracker and prior ("reuse")
    "mascot2": {
        "out_root": "output/mascot2",
        "reuse": "output/mascot",
        "minutes": {"adapter": 120},
        "distill_steps": 15000,
        "dataset": "../configs/datasets/dataset_mascot.yaml",
        "char_file": "../assets/mascot/mascot.xml",
        "env_all": {},
        "env_steer": dict({
            "tar_speed_min": 0.0,
            "tar_speed_max": 4.5,
            "tar_speed_zero_prob": 0.3,
            "tar_speed_stand": 0.3,
            "action_noise_std": 0.015,
            "arm_load_max": 450.0,
        }, **GRAB, **ARMS),
        "web_name": "gpc_mascot2",
    },
    # the player (and the crowd): the same on the 1.78 m body, up to the speed the training clips reach
    "guest178b": {
        "out_root": "output/guest178b",
        "reuse": "output/guest178",
        "minutes": {"adapter": 120},
        "distill_steps": 15000,
        "dataset": "../configs/datasets/dataset_guest178.yaml",
        "char_file": "../assets/guest178/guest178.xml",
        "env_all": {},
        "env_steer": dict({
            "tar_speed_min": 0.0,
            "tar_speed_max": 5.5,
            "tar_speed_zero_prob": 0.25,
            "tar_speed_stand": 0.3,
            "action_noise_std": 0.015,
            "arm_load_max": 120.0,
        }, **GRAB, **ARMS),
        "web_name": "gpc_guest178b",
    },
    # a few minutes end to end, to check that every stage runs
    "smoke_arms": {
        "out_root": "output/smoke_arms",
        "reuse": "output/mascot",
        "minutes": {"adapter": 2},
        "distill_steps": 200,
        "num_envs": 1024,
        "dataset": "../configs/datasets/dataset_mascot.yaml",
        "char_file": "../assets/mascot/mascot.xml",
        "env_all": {},
        "env_steer": dict({"tar_speed_min": 0.0, "tar_speed_max": 4.5, "arm_load_max": 450.0}, **GRAB, **ARMS),
        "web_name": "gpc_smoke_arms",
    },
    "smoke": {
        "out_root": "output/smoke",
        "minutes": {"tracker": 3, "prior": 2, "adapter": 2},
        "distill_steps": 300,
        "num_envs": 1024,
        "env_all": {},
        "env_steer": {},
        "web_name": "gpc_smoke",
    },
}


def load(path):
    with open(os.path.join(MK, path)) as f:
        return yaml.safe_load(f)


def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("# generated by scripts/make_chain.py, do not edit by hand\n")
        yaml.safe_dump(obj, f, sort_keys=False, default_flow_style=None, width=200)


def main():
    name = sys.argv[1]
    v = copy.deepcopy(VARIANTS[name])
    cfg_dir = os.path.join(PHYS, "configs", name)
    rel = "../configs/{}".format(name)       # relative to MimicKit/
    out = "{out}"                             # replaced by chain.py

    mascot_meta = None
    if "char_file" in v:
        cname = os.path.splitext(os.path.basename(v["char_file"]))[0]
        meta_file = os.path.join(PHYS, "assets", cname, cname + "_meta.yaml")
        with open(meta_file) as f:
            mascot_meta = yaml.safe_load(f)

    envs = {
        "tracker": load("data/envs/gpc_tracker_robust_humanoid_env.yaml"),
        "prior": load("data/envs/gpc_prior_robust_humanoid_env.yaml"),
        "steer": load("data/envs/gpc_steering_robust_humanoid_env.yaml"),
    }
    for key, env in envs.items():
        env["contact_height"] = CONTACT_HEIGHT
        if "dataset" in v:
            env["motion_file"] = v["dataset"]
        if mascot_meta is not None:
            env["char_file"] = v["char_file"]
            env["contact_height"] = mascot_meta["contact_height"]
            env["init_pose"] = mascot_meta["init_pose"]
            if "pose_termination_dist" in env:
                env["pose_termination_dist"] = round(env["pose_termination_dist"] * mascot_meta["scale"], 3)
            for k in ("reward_min_root_h",):
                if k in env:
                    env[k] = round(env[k] * mascot_meta["scale"], 3)
            # position errors scale with the body: keep the rewards as sharp as on the stock humanoid
            for k in ("reward_key_pos_scale", "reward_root_pose_scale"):
                env[k] = round(env[k] / mascot_meta["scale"] ** 2, 4)
            env["fall_init_motions"] = mascot_meta["fall_init_motions"] if key != "steer" else env.get("fall_init_motions")
            if env.get("fall_init_motions") is None:
                env.pop("fall_init_motions", None)
            env["fall_drop_height"] = round(0.4 * mascot_meta["scale"], 3)
        env.update(v["env_all"])
    envs["steer"].update(v["env_steer"])
    for key, env in envs.items():
        dump(env, os.path.join(cfg_dir, "{}_env.yaml".format(key)))

    tracker_agent = load("data/agents/gpc_tracker_humanoid_muon_agent.yaml")
    prior_agent = load("data/agents/gpc_prior_humanoid_agent.yaml")
    adapter_agent = load("data/agents/gpc_adapter_humanoid_agent.yaml")
    out_rel = "../" + v["out_root"]
    base_rel = "../" + v.get("reuse", v["out_root"])   # where the tracker and the prior are
    if envs["steer"].get("arm_cmd_prob"):
        envs["steer"]["arm_cmd_min_root_h"] = envs["steer"].get("reward_min_root_h", 0.6)
        dump(envs["steer"], os.path.join(cfg_dir, "steer_env.yaml"))
    prior_agent["tracker_agent_config"] = base_rel + "/tracker/agent_config.yaml"
    prior_agent["tracker_model_file"] = base_rel + "/tracker/model.pt"
    prior_agent["dagger_prob"] = 0.3
    prior_agent["dagger_len"] = 10
    adapter_agent["prior_agent_config"] = base_rel + "/prior/agent_config.yaml"
    adapter_agent["prior_model_file"] = base_rel + "/prior/model.pt"
    adapter_agent["code_hold"] = 2
    dump(tracker_agent, os.path.join(cfg_dir, "tracker_agent.yaml"))
    dump(prior_agent, os.path.join(cfg_dir, "prior_agent.yaml"))
    dump(adapter_agent, os.path.join(cfg_dir, "adapter_agent.yaml"))

    n = v.get("num_envs", 4096)
    std_engine = "data/engines/isaac_gym_engine.yaml"
    rand_engine = "data/engines/isaac_gym_rand_engine.yaml"
    steer_env = rel + "/steer_env.yaml"
    adapter_cfg = rel + "/adapter_agent.yaml"
    adapter_model = out + "/adapter/model.pt"
    student = out + "/distill/student.pt"
    web = os.path.join(PHYS, "web", "models", v["web_name"])
    ch = str(envs["steer"]["contact_height"])
    # evaluation environments: the steering task without disturbances, and with one disturbance at a time
    clean = copy.deepcopy(envs["steer"])
    clean.update({"push_vel_min": 0.0, "push_vel_max": 0.0, "push_knock_prob": 0.0, "fall_init_prob": 0.0,
                  "action_noise_std": 0.0, "grab_prob": 0.0, "arm_cmd_prob": 0.0})
    eval_envs = {
        "clean": {},
        "stand": {"tar_speed_min": 0.0, "tar_speed_max": 0.0, "tar_speed_zero_prob": 1.0},
        "slow": {"tar_speed_min": 0.3, "tar_speed_max": 1.0, "tar_speed_zero_prob": 0.0},
        "push": {"push_vel_min": 1.0, "push_vel_max": 2.0},
        "fall": {"fall_init_prob": 1.0},
        "grab": dict(GRAB, grab_prob=1.0),
    }
    if envs["steer"].get("arm_cmd_prob"):
        arms = dict(ARMS, arm_cmd_prob=1.0)
        eval_envs["arms"] = dict(arms, arm_load_prob=0.0)
        eval_envs["armstand"] = dict(arms, arm_load_prob=0.0, tar_speed_min=0.0, tar_speed_max=0.0, tar_speed_zero_prob=1.0)
        eval_envs["load"] = dict(arms, arm_load_prob=1.0)
        eval_envs["fast"] = {"tar_speed_min": 3.0, "tar_speed_zero_prob": 0.0}
    eval_cmds = []
    prior_eval = copy.deepcopy(envs["prior"])
    prior_eval.update({"push_vel_min": 0.0, "push_vel_max": 0.0, "fall_init_prob": 0.0})
    dump(prior_eval, os.path.join(cfg_dir, "eval_tracker_env.yaml"))
    eval_cmds.append(["python", "tools/stumble_rollout.py", "--env_config", rel + "/eval_tracker_env.yaml",
                      "--agent_config", rel + "/prior_agent_calib.yaml", "--model_file", base_rel + "/prior/model.pt",
                      "--out_file", out + "/eval/tracker.npz"])
    for ename, over in eval_envs.items():
        e = copy.deepcopy(clean)
        e.update(over)
        dump(e, os.path.join(cfg_dir, "eval_{}_env.yaml".format(ename)))
        eval_cmds.append(["python", "tools/gpc_distill.py", "--mode", "test", "--engine_config", std_engine,
                          "--env_config", rel + "/eval_{}_env.yaml".format(ename), "--agent_config", adapter_cfg,
                          "--model_file", adapter_model, "--student_file", student,
                          "--rollout_file", out + "/eval/student_{}.npz".format(ename)])
    rollouts = ["{}={}/eval/student_{}.npz".format(e, out, e) for e in eval_envs]
    eval_cmds.append(["python", "tools/stumble_report.py", "--calibration", out + "/eval/tracker.npz",
                      "--rollouts"] + rollouts)
    eval_cmds.append(["python", "tools/robustness_report.py", "--rollouts"] + rollouts)
    eval_cmds.append(["python", "../scripts/eval_stand.py"] + rollouts)

    chain = {
        "name": name,
        "out_root": v["out_root"],
        "stages": [
            {"name": "tracker", "type": "train", "minutes": v["minutes"].get("tracker", 0),
             "args": ["--num_envs", n, "--engine_config", std_engine, "--env_config", rel + "/tracker_env.yaml",
                      "--agent_config", rel + "/tracker_agent.yaml"]},
            {"name": "prior", "type": "train", "minutes": v["minutes"].get("prior", 0),
             "args": ["--num_envs", min(n, 1024), "--engine_config", std_engine, "--env_config", rel + "/prior_env.yaml",
                      "--agent_config", rel + "/prior_agent.yaml"]},
            {"name": "adapter", "type": "train", "minutes": v["minutes"]["adapter"],
             "args": ["--num_envs", n, "--engine_config", rand_engine, "--env_config", steer_env,
                      "--agent_config", adapter_cfg]},
            {"name": "distill", "type": "cmd",
             "cmd": ["python", "tools/gpc_distill.py", "--mode", "train", "--engine_config", rand_engine,
                     "--env_config", steer_env, "--agent_config", adapter_cfg, "--model_file", adapter_model,
                     "--student_file", student, "--num_envs", n, "--steps", v["distill_steps"]]},
            {"name": "export", "type": "cmd", "cmds": [
                ["python", "tools/gpc_init_states.py", "--env_config", steer_env, "--agent_config", adapter_cfg,
                 "--model_file", adapter_model, "--out_file", out + "/export/init_states.json"],
                ["python", "tools/export_onnx_gpc.py", "--model_file", adapter_model, "--env_config", steer_env,
                 "--agent_config", adapter_cfg, "--output", web, "--contact_height", ch,
                 "--student_file", student, "--init_states", out + "/export/init_states.json"],
                # dynamic batch dimension, for web/multi.html
                ["python", "../scripts/onnx_make_batched.py", web + "_mlp.onnx", web + "_mlp_batched.onnx"],
            ]},
            {"name": "eval", "type": "cmd", "optional": True, "cmds": eval_cmds},
        ],
    }
    if "reuse" in v:
        chain["stages"] = [st for st in chain["stages"] if st["name"] not in ("tracker", "prior")]
    calib = copy.deepcopy(prior_agent)
    calib["test_tracker"] = True
    dump(calib, os.path.join(cfg_dir, "prior_agent_calib.yaml"))
    dump(chain, os.path.join(PHYS, "configs", "chains", name + ".yaml"))
    print("wrote configs/{}/ and configs/chains/{}.yaml".format(name, name))


if __name__ == "__main__":
    main()
