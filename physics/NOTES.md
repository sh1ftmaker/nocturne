# Nocturne physics: physical character controllers (guests and mascots)

Working notes for whoever picks this up. Everything here lives in `physics/`; nothing outside it was touched.
Based on https://github.com/zalo/MimicKit branch `gpc-robust-web-demo` (commit `cde1487`), cloned to
`physics/MimicKit/` (ignored by git; local changes are kept as `patches/mimickit_nocturne.patch`).

Status lines marked **[measured]** were measured on this machine on 2026-12-10; **[assumed]** are not.

## Results that matter (fill in as each chain's eval finishes)

Queue (changed 12-10 16:30 on the coordinator's instruction; `chain.py` re-reads `configs/queue.txt` between chains, so the
running base chain was not interrupted): **base -> guest178 -> mascot**. The 1.61 m `guest` chain is dropped (configs kept, not queued).
Expected finish [assumed from budgets]: base ~18:15 on 12-10, guest178 ~22:50 on 12-10, mascot ~03:40 on 12-11.

| Policy | Stumbles/min undisturbed | Down under 2 s torso pull 100 / 200 / 300 N | Holds a stand at 0 m/s | Get-up success |
|---|---|---|---|---|
| shipped `gpc_robust3` (browser, measured) | 2.65 (branch's figure) | 4.8 / 21.7 / 54.5 % | no: walks at 0.80 m/s | 95 % back / 98 % front (branch's figure) |
| base | 1.06 | 7.2 / 37.0 / 53.4 % | no: walks at 0.90 m/s (browser 0.80) | 100 % back / 100 % front |
| guest178 | 3.20 | 0.4 / 4.0 / 26.6 % | yes: 0.06 m/s drift (browser 0.00) | 99 % back / 99 % front |
| mascot | 0.23 (lurch + jolt only, see below) | 0.2 / 0.9 / 1.6 % | yes: 0.07 m/s drift (browser 0.01) | 100 % back / 100 % front |

Filled in on 2026-12-11 [measured]. Evals finished: base 17:54 and guest178 22:10 on 12-10, mascot 02:41 on 12-11 (`logs/chain.log`).
- **Mascot stumbles are not comparable.** The step detector found no steps for the mascot body (`step_s` nan, misstep and stutter 0):
  its foot contact height is 0.177 m against 0.065-0.071 m for the human bodies, so the contact threshold never fires. Only
  lurch (0.22/min) and jolt (0.06/min) count. Fix `stumble_report.py`'s contact test to use the body's own contact height before trusting it.
- **Torso pull is a fixed force, and the mascot weighs 110 kg** (guest178 67.5 kg, base 50 kg), so 300 N is a smaller shove for it.
- guest178 stumbles more than base when undisturbed (3.20 vs 1.06/min, mostly misstep and stutter, step_cv 1.18), but it also
  spends a quarter of its time on the stand command and slow walking, which base never trains. Its `slow` row is the weak spot (9.18/min).
- Get-up: every policy recovers from the `fall` rollout (913-1017 knock-downs each); mean get-up time is base 1.83 s, guest178 1.53 s and mascot 0.97 s.
- Browser cost is the same for all three (identical 2x1024 MLP): 16 characters ~2.5 ms per control step, 1.25 ms per 60 Hz frame.

Where each number comes from: stumbles = `clean` row of the stumble report, get-up = `fall` row of the robustness report, stand =
`stand` row of `eval_stand.py` (all at the end of `logs/<chain>_eval.log`, Isaac Gym). The torso-pull column is a browser measurement:
`sbg start physweb -- python3 -m http.server 8852 --bind 127.0.0.1 --directory physics/web`, then
`python scripts/bench_web.py --ns 16 --steps 1800 --extra "&spacing=10&speed=1.5&grab=100&model=./models/gpc_<name>_mlp_batched.onnx"`
(also 200, 300; `&speed=0` for the stand check). Live demo: https://sh1ftmaker.github.io/nocturne/physics/multi.html
(`?model=./models/gpc_mascot_mlp_batched.onnx`, likewise `gpc_guest178_` and `gpc_base_`).

## 1. Environment (works) [measured]

RTX 4090, driver 620.73.04. Isaac Gym Preview 4 runs with the GPU pipeline on this driver.

| Piece | Version | Where |
|---|---|---|
| Python | 3.8.20 (uv-managed, python-build-standalone) | `env/python/` |
| venv | `env/ig/` | |
| PyTorch | 2.4.1+cu118 (last release with Python 3.8 wheels) | pip index `https://download.pytorch.org/whl/cu118` |
| Isaac Gym | Preview 4 (1.0rc4), installed `-e --no-deps` | `isaacgym_pkg/isaacgym/python` (tarball from `https://developer.nvidia.com/isaac-gym-preview-4`, no login needed) |
| other | numpy<1.24, scipy, pyyaml, gymnasium, tensorboardX, wandb (imported unconditionally by MimicKit; run with `WANDB_MODE=disabled`), diffusers, onnx, onnxruntime, websocket-client | |

Recreate from scratch:

```bash
cd physics
export UV_PYTHON_INSTALL_DIR=$PWD/env/python UV_CACHE_DIR=$PWD/env/uv-cache
uv python install 3.8 && uv venv --python 3.8 env/ig
uv pip install --python env/ig/bin/python torch==2.4.1 --index-url https://download.pytorch.org/whl/cu118
uv pip install --python env/ig/bin/python "numpy<1.24" scipy pyyaml pillow imageio ninja gymnasium matplotlib \
    tensorboardX onnx onnxruntime pyglet moviepy setuptools wandb diffusers websocket-client
curl -sL -o data/dl/isaacgym.tar.gz https://developer.nvidia.com/isaac-gym-preview-4
mkdir -p isaacgym_pkg && tar xzf data/dl/isaacgym.tar.gz -C isaacgym_pkg
uv pip install --python env/ig/bin/python --no-deps -e isaacgym_pkg/isaacgym/python
git clone -b gpc-robust-web-demo https://github.com/zalo/MimicKit && git -C MimicKit apply ../patches/mimickit_nocturne.patch
# MimicKit assets + motions + pretrained models (402 MB zip, link in MimicKit/README.md, append &download=1)
unzip data/dl/mimickit_data.zip -d data/mimickit_data && cp -rn data/mimickit_data/MimicKit_Data/* MimicKit/data/
```

Activate and run (always from `MimicKit/`, paths in the configs are relative to it):

```bash
source physics/activate.sh        # venv + LD_LIBRARY_PATH for libpython3.8.so (Isaac Gym needs it)
cd physics/MimicKit
# smoke test (27 s): pretrained DeepMimic spin kick, should print "Mean Return: ~280"
WANDB_MODE=disabled python mimickit/run.py --arg_file args/deepmimic_humanoid_ppo_args.txt --num_envs 64 \
    --visualize false --mode test --test_episodes 64 --model_file data/models/deepmimic_humanoid_spinkick_model.pt
```

Gotchas:
- `libpython3.8.so.1.0: cannot open shared object` -> `source activate.sh` (sets `LD_LIBRARY_PATH`).
- `import wandb` fails -> it is a hard import in `mimickit/util/wandb_logger.py`; install it and set `WANDB_MODE=disabled`.
- py-spy cannot attach here (no ptrace); profile inside the process instead.
- The first tracker iterations take ~1 min: `torch.compile` warm-up, not a hang.
- Nothing was lost by staying on Isaac Gym: the randomised-dynamics engine (`data/engines/isaac_gym_rand_engine.yaml`) is used for
  the adapter and distillation stages, as in the branch. Isaac Lab and Newton were not installed.

## 2. Training pipeline

`scripts/chain.py` runs chains of stages and survives restarts: a train stage resumes from its `model.pt`
(MimicKit saves it every `iters_per_output` iterations; optimizer state and replay buffer are not saved, so a
resume costs a short warm-up) and counts training minutes from `log.txt`; a `cmd` stage (distil, export, eval)
is simply rerun. State: `output/<chain>/<stage>/stage_state.json`; log: `logs/chain.log`, per stage
`logs/<chain>_<stage>.log`; timings: `logs/timings.tsv`. Budgets (`minutes:`) in `configs/chains/*.yaml` are
re-read while running, so a stage can be shortened or extended live by editing the file.

```bash
python scripts/make_chain.py base|guest|mascot|smoke   # regenerates configs/<name>/ and configs/chains/<name>.yaml
# the long-running job (GPU): runs the chains listed in configs/queue.txt in order
sbg start phystrain --mem 16G -- bash -c "cd $PWD && source activate.sh && exec python scripts/chain.py --queue configs/queue.txt >> logs/sbg_phystrain.log 2>&1"
sbg logs phystrain ; tail -f logs/chain.log ; cat output/base/tracker/stage_state.json
```

`sbg` ties the job to the agent session that started it: if that session ends the job stops. Start the same
command again (any session) and it continues where it was. For a run that must outlive every session make it
a `systemctl --user` service with the same command line.

Chain = tracker (SuperMimic + FSQ, Muon) -> prior (transformer, DAgger 0.3/10) -> adapter (steering, PPO+KL,
`code_hold: 2`, randomised dynamics) -> distil (DAgger into 2x1024 MLP, 15000 steps) -> export (ONNX with start
states, to `web/models/gpc_<name>_mlp.onnx`) -> eval (stumble / robustness / command following in six
conditions: clean, stand, slow, push, fall, grab; results at the end of `logs/<chain>_eval.log`).

| Chain | What | Dataset | Body |
|---|---|---|---|
| `smoke` | 3+2+2 min, 1024 envs: proves every stage runs | stock | stock |
| `base` | the branch's `gpc_robust3` recipe, reduced wall-clock | 56 locomotion + 2 get-up clips | stock humanoid |
| `guest` | + stand command, 0-3.5 m/s, grabs, half the action noise | stock + 16 retargeted 100STYLE clips (74) | stock humanoid |
| `mascot` | same as guest, 0-3.0 m/s | the guest set retargeted by scaling | `assets/mascot/mascot.xml` |
| `guest178` | same as guest on a 1.78 m body, 0-3.5 m/s; **queued instead of `guest`** | the guest set retargeted by scaling | `assets/guest178/guest178.xml` |

### Timings and GPU memory [measured]

See `logs/timings.tsv` (appended as stages finish). Base tracker: 47.2 min, 4000 iterations, 32.8M samples, test return 89.5 at
mean test episode length 94.9 steps (0.94 per step; it was at 88 after 11 min, so the tracker converges early), including one
deliberate stop/restart at 18.4 min to prove the resume path (return 91.2 before, 89.5 at the first test after). So far:

| Stage | Envs | Speed | GPU memory of the process |
|---|---|---|---|
| tracker | 4096 | 0.38 s/iteration (8192 samples), ~17.5k samples/s; learner-bound (10 world-model + 1 policy update per iteration), not simulator-bound | 12.4 GB |
| tracker | 1024 | 2.6 iterations/s | 10.3 GB (the imagination batch dominates, not the envs) |
| prior | 1024 | ~44k samples/s | 4.2 GB |
| adapter | 1024 (smoke) | ~23k samples/s | 3.8 GB |
| distil / export / eval | | 300 steps 0.3 min / 0.3 min / ~3 min | < 4 GB |

With ~3.7 GB used by the shared browser and desktop, the tracker stage puts the card at ~15.2 GB. Two trainings
at once do not fit under the 18 GB budget and would not be faster (GPU is at 97-100 %): the chains run in sequence.

### Queue started 2026-12-10 15:35 (sbg name `phystrain`), expected schedule [assumed from the budgets]

| Chain | Budget: tracker / prior / adapter min (+ ~25 distil, ~10 export+eval) | Expected finish |
|---|---|---|
| base | 45 / 30 / 45 | ~18:15 on 12-10 |
| guest178 (replaces guest) | 75 / 45 / 120 | ~22:50 on 12-10 |
| mascot | 90 / 45 / 120 | ~03:40 on 12-11 |

The distil time at 4096 envs has not been measured yet (300 steps at 1024 envs took 0.3 min incl. start-up). A push
notification (`tm-notify`, tag `phystrain`) is sent as each chain finishes or fails.

### Changes to MimicKit (`patches/mimickit_nocturne.patch`)

- `envs/task_steering_env.py`: `tar_speed_zero_prob` (share of commands that are exactly "stand"),
  `tar_speed_stand` (below this command speed the reward is for standing in place: sharper velocity term, and
  the "moving the wrong way gives zero" rule is dropped, which otherwise zeroes half of the standing frames).
- `envs/deepmimic_env.py`: grabs, `grab_*` options. A grab holds for 0.4-3 s on torso, pelvis or a hand, and is
  either a constant force (up to 250 N on the trunk, 100 N on a hand) or a spring to an anchor that starts at
  the body and may drift at up to 1.2 m/s and lift 0.25 m (held, dragged, picked up), force-capped at 600 /
  200 N. Applied through `engine.set_body_forces` on every 120 Hz substep. Used in the adapter and distil
  stages only: the tracker's world model cannot represent external forces (pushes are masked out of its
  training data for the same reason).
- Not yet done for (c): a true kinematic constraint (PhysX joint to a moving kinematic actor) in training. The
  spring-to-anchor is the stand-in; in the browser a real `PxD6Joint`/distance joint to the mascot's hand can be
  used and should behave like a stiff version of it. **[assumed]**

## 3. Animation data

| Dataset | Obtained | Size | Licence | Clips in a public demo? | Use here |
|---|---|---|---|---|---|
| MimicKit upstream zip (SFU OneDrive) | yes, `data/mimickit_data/` | 402 MB zip; humanoid motions 28 MB (158 clips incl. 51 "sie" runs, 11 long walks, 68 parkour, 2 get-ups) | ships with an Apache-2.0 LICENSE file | yes (Apache-2.0), with attribution | base set for all chains |
| 100STYLE (Zenodo 8127870) | yes, `data/datasets/100style/` | 1.47 GB zip, 810 BVH (100 styles x 8 gaits incl. idle and transitions), 60 fps | CC BY 4.0 | yes, with attribution | 16 clips retargeted for standing / slow walking / starts and stops (`scripts/bvh_to_mimickit.py`); the 14.7 GB labelled variant was not downloaded |
| LaFAN1 (Ubisoft) | yes, `data/datasets/lafan1/` | 144 MB zip, 77 BVH | CC BY-NC-ND 4.0 | no (NC, ND) | **not used for training**: non-commercial and no-derivatives; a policy trained on it for a game is at least a grey area. Kept for reference only |
| CMU mocap, BVH conversion (`una-dinosauria/cmu-mocap`) | yes, `data/datasets/cmu_bvh/` | 4.2 GB, 2548 BVH | CMU: free to use incl. commercial products, no resale of the data itself | yes in a product, not as a dataset | not used yet; needs a retarget from the CMU skeleton (rest pose is not a T-pose, so `bvh_to_mimickit.py` needs a rest-pose alignment first) |
| BONES-SEED (`bones-studio/seed`) | **no** | 23.5 GB (`g1.tar.gz`) + more | gated, custom licence | no | no HF token on this machine; file download returns 401. Gate not circumvented |
| AMASS | no | | login required | no | no credentials on this machine; skipped. `tools/smpl_to_mimickit/` is the converter if it becomes available |
| Mixamo | no | | Adobe terms | | raw FBX not on this machine; skipped |
| Unitree LAFAN1 retarget (HF `lvhaidong/LAFAN1_Retargeting_Dataset`; the `unitreerobotics/...` id answers "invalid username") | not downloaded | | derived from LaFAN1 (NC-ND) | no | G1/H1 robot morphologies, not this humanoid; `tools/gmr_to_mimickit/` converts GMR output if wanted |

What ships is the trained policy (ONNX, 5.3-5.6 MB each) with a few recorded start states, not clips.

Retargeting [measured]: 100STYLE rests in a T-pose with the same conventions as the MimicKit humanoid up to an
axis relabelling, so global rotations map one to one (`scripts/bvh_to_mimickit.py`, check with
`scripts/plot_motion.py` and `scripts/check_dataset.py`). Open-loop PD playback of the reference in Isaac Gym:
0 % early failures on the retargeted clips vs 6 % on the stock clips. Guest set (`configs/datasets/dataset_guest.yaml`):
74 clips, 1008 s; sampling share 15.6 % standing, 17.1 % walking under 0.9 m/s (the stock set has ~4 % under 0.5 m/s and no standing).

## 4. Mascot body [measured unless noted]

`assets/mascot/mascot.xml` from `scripts/make_char.py mascot`; proportions from `scripts/measure_mascot.py`
(Blender 5.2, `logs/mascot_measure.json`) on the six `web/assets/glb/mascot_*.glb` (Mixamo rigs, 2.15 units tall,
shown at 2.45 m). Same 15 bodies / 28 DoF / names / order as the stock humanoid.

- 2.45 m, 110 kg (pelvis 22, torso 28, head 9, arm 6.2 each, leg 19.3 each). Hip 1.14 m, knee 0.63, ankle 0.16, neck 1.75.
- Head sphere r 0.30 m (0.60 m wide = 2.2 x the stock head scaled to this height; the meshes measure 0.68-0.86 units incl. hair,
  which is not collision), limbs: thigh r 0.11, shin 0.09, upper arm 0.075, forearm 0.068, mitten hand sphere r 0.095, shoe box 0.36 x 0.17 x 0.14.
- PD gains scaled per joint to keep the stock natural frequency and damping ratio (abdomen x3.8, neck x13.3 for the big head,
  shoulder x2.7, elbow x2.6, hip x3.0, knee x3.3, ankle x3.4); torque limits and armature by the same factors.
- Motions retarget by scaling (`scripts/retarget_scale.py`): leg ratio 1.179 on root translation, time x1.086 (Froude),
  shoulders abducted 0.22 rad so the mittens clear the hips, per-frame root height from ground clearance of bounding spheres.
- Sanity in Isaac Gym (`scripts/check_dataset.py ../configs/mascot/tracker_env.yaml`): 110.0 kg, open-loop PD playback fails as
  rarely as the stock body (5.7 % vs 6.0 % of locomotion episodes). **No policy has been trained on it yet**: it is queued after `guest`.
- valkyrie has no leg bones in its rig (skirt), princess has a floor-length dress: both get the same physics body. **[assumed]** fine.

## 5. Browser: N characters [measured]

`web/multi.html` (generated by `scripts/build_multi_html.py` from the branch's `web/smp.html`: the MJCF parser,
articulation setup, start states, observation and action code are copied verbatim into a per-character closure;
one PhysX scene; one batched ONNX Runtime Web (wasm, 1 thread) call per 30 Hz control step). The shipped ONNX
files have a fixed batch of 1: `scripts/onnx_make_batched.py` makes the batch dimension dynamic (outputs identical).
Libraries are vendored under `web/vendor/` (not committed; URLs in section 1 of `scripts/build_multi_html.py`... see below).

```bash
sbg start physweb -- python3 -m http.server 8852 --bind 127.0.0.1 --directory physics/web
python scripts/bench_web.py --ns 1 4 8 16 32 --steps 300 --out logs/web_bench.json   # own tab over CDP, closed afterwards
# look at it: https://terminal.sels.tech/lp/8852/multi.html?n=16   (P push, K knock down)
```

See section "Results" at the end for the table.

Vendored files (fetch again if `web/vendor/` is missing), all from `https://cdn.jsdelivr.net/npm/`:
`onnxruntime-web@1.21.0/dist/{ort.wasm.min.js,ort-wasm-simd-threaded.mjs,ort-wasm-simd-threaded.wasm}` -> `web/vendor/ort/`,
`physx-js-webidl@2.7.2/physx-js-webidl.{mjs,wasm}` -> `web/vendor/physx/`,
`three@0.170.0/build/three.module.js` -> `web/vendor/three/`, `three@0.170.0/examples/jsm/controls/OrbitControls.js` -> `web/vendor/three/addons/controls/`.

## 6. What failed / dead ends

- `PUT /json/new?<url>` with an unencoded `&` in the URL drops every query parameter after the first: percent-encode the whole URL.
- `pkill -f scripts/bench_web.py` from a shell whose own command line contains that string kills the shell. Use the PID.
- A grid spacing that puts characters beyond the 100 m ground box makes them fall off the world (looked like 50 % "down").
- ORT Web with a relative `wasmPaths` resolves against the script URL, not the page: use an absolute URL.
- GPU memory: a second tracker (even at 1024 envs, 10.3 GB) does not fit next to the running one. Dataset/body checks that
  must run during training use `scripts/check_dataset.py` (about 1 GB, no agent).

## 7. Open items, in order

1. Read `logs/base_eval.log` when the base chain finishes; compare stumbles/min with the branch's 2.65.
2. Guest: judge standing (eval `stand` row: drift m/s and down share), slow walking, grabs; tune `tar_speed_zero_prob`, grab forces.
3. Guest height: the stock body is 1.61 m, guests are 1.78 m. Either render the guest mesh on the 1.61 m body (scale 0.905), or
   train the prepared 1.78 m body: `assets/guest178/guest178.xml` (stock x1.105, 67.5 kg, gains x1.65), clips already retargeted
   (`configs/datasets/dataset_guest178.yaml`), chain generated (`configs/chains/guest178.yaml`), open-loop check passes
   (4.7 % failures vs 6.0 % stock) [measured]. It replaced the 1.61 m `guest` chain in `configs/queue.txt` on 12-10 16:30.
4. Mascot chain result; if the head makes it unstable, lower head mass or raise neck gains in `make_char.py`.
5. Browser: replay an Isaac Gym trajectory for the mascot body in `multi.html` (the branch's method) before trusting it there;
   real grab constraint (PhysX joint) between a mascot hand and a guest torso; N guests + mascots in one scene with two ONNX sessions.
6. More data: CMU retarget (needs rest-pose alignment), more 100STYLE styles for guest personality.

## Results

### N characters in the browser [measured]

Shared Chrome 158 on this machine (desktop CPU, while the 4090 was training; the GPU is not involved), `multi.html?bench=300&render=0`,
shipped `gpc_robust3_mlp.onnx` (2x1024 MLP, obs 291, 28 actions), one PhysX scene, self-collision on, ORT wasm single thread
(the page is not cross-origin isolated, so no wasm threads), 60 warm-up + 300 timed control steps. Times in ms.

| N | obs | policy (batched) | apply | physics (4 x 120 Hz) | control step mean | p95 | per 60 Hz frame (= half a control step) | faster than real time |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.02 | 0.08 | 0.01 | 0.09 | 0.19 | 0.30 | 0.10 | x131.9 |
| 4 | 0.04 | 0.25 | 0.01 | 0.31 | 0.62 | 0.80 | 0.31 | x48.4 |
| 8 | 0.09 | 0.50 | 0.02 | 0.60 | 1.21 | 1.40 | 0.60 | x26.0 |
| 16 | 0.17 | 1.00 | 0.03 | 1.23 | 2.43 | 2.60 | 1.22 | x13.3 |
| 32 | 0.30 | 1.92 | 0.06 | 2.50 | 4.78 | 5.00 | 2.39 | x6.8 |
| 64 | 0.61 | 3.85 | 0.13 | 4.89 | 9.47 | 9.90 | 4.74 | x3.5 |

- Cost is linear: about 0.075 ms per character per 60 Hz frame (physics 0.039, policy 0.030, observations 0.005).
- `performance.now()` is clamped to 0.1 ms in Chrome, so the per-phase means of small N are coarse; the "faster than real time"
  column is from total wall time and agrees.
- Characters 3 m apart with random commands bump into each other (4-11 % of character-time on the ground at N=16-32, and they
  get up); 8 m apart at a fixed 1.5 m/s command: 0 % down at N=1 and 8 over 30 s, 1.9 % at N=32, 2.4 % at N=64.
- Rendering (capsule meshes, three.js) is not in these numbers; the page shows 41-45 fps in a headless tab at N=4-16, vsync-bound.
- **[assumed]** A phone CPU is 3-6x slower per thread: budget ~0.3-0.45 ms per character per frame there, so 8-16 physical
  characters cost 2.5-7 ms of a 16.7 ms frame. Measure on the target phone with `https://terminal.sels.tech/lp/8852/multi.html?n=16`.

### Shipped `gpc_robust3` in the browser: the numbers the guest chain has to beat [measured]

`multi.html`, 16 characters 10 m apart, 60 s (1800 control steps), `python scripts/bench_web.py --ns 16 --steps 1800 --extra "&spacing=10&speed=V[&grab=F&grabbody=B]"`.
"down" = share of character-time with the root below 0.5 m. Speed is root path length / time (includes sway, so it reads a little high).

| Commanded speed | Actual | Down |
|---|---|---|
| 0 (stand) | 0.80 m/s: it cannot stand, it keeps walking | 0.9 % |
| 0.5 | 1.01 | 1.6 % |
| 1.0 | 1.33 | 0.0 % |
| 1.5 | 1.48 | 1.3 % |
| 3.0 | 2.85 | 1.5 % |

| Grab: constant horizontal force, 2 s of every 6 s, walking at 1.5 m/s | Down |
|---|---|
| none | 1.3 % |
| torso 100 N | 4.8 % |
| torso 200 N | 21.7 % |
| torso 300 N | 54.5 % |
| right hand 50 N | 3.4 % |
| right hand 100 N | 19.8 % |

The same commands with `&model=./models/gpc_guest_mlp_batched.onnx` (after the guest chain) give the comparison.
Note: `web/smp.html` of the branch treats `tar_speed_min: 0` as unset (`|| 0.5`); `multi.html` uses `??`.
