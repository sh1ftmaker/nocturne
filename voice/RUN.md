# Voice pipeline: run sheet

Staged 2026-12-10 while the GPU was busy. **Nothing below has been run on the GPU yet.** Everything is in
`voice/`; weights, env, caches, takes, output and logs are git-ignored.

```bash
cd /bigdata/agent-tom/projects/nocturne/voice && source env/bin/activate
```

## What is here

| Piece | Where | State |
|---|---|---|
| Drama 3, 24 GB-card build: one GGUF (routed experts Q4_K, backbone Q8_0, FP16 audio tower + codec, tokenizer and config embedded), from Fish Audio's 2026-10-29 checkpoint `78e5ab7` | `models/drama3-gguf/drama-3-backbone-8bit-experts-Q4_K_S.gguf` (24.6 GB, repo `Jmica/Drama-3-GGUF`) | downloaded, SHA-256 verified |
| Runtime: audio.cpp v0.9.8 `audiocpp_server` (C++/ggml, CUDA 12.8 build) + bundled CUDA runtime | `bin/audiocpp/`, `bin/cudart/` | release SHA-256 verified; starts, parses our config, lists the model; **no weights loaded yet** |
| Plan B weights for the ComfyUI-Drama3 node pack (W4A8 experts + codec) | `models/drama3-comfyui/` (26.2 GB, repo `PedroMarinhoDev/Drama-3-ComfyUI`) | downloaded, verified; ComfyUI itself is NOT installed |
| Voice design: Qwen3-TTS 1.7B VoiceDesign | `models/qwen3-tts-voicedesign/` (4.5 GB) | verified; package imports, API checked |
| ASR: faster-whisper large-v3; speaker embedding: SpeechBrain ECAPA | `models/faster-whisper-large-v3/`, `models/ecapa/` | verified; both ran on CPU on a sample clip |
| Python 3.12 env, torch 2.11.0+cu128 (driver 620.73 runs CUDA 12.8 builds) | `env/` | imports verified |
| 1244 lines with a direction each | `lines.json` (built from `directions.json` + the game data) | written |

Why audio.cpp and not the official runtime: the official routes (SGLang-Omni, vLLM-Omni) keep the whole model
on the GPU. The official card's int4 checkpoint (`fishaudio/drama-3-int4`) is 20.8 GB of engine weights before
KV cache, codec and preprocessing, and its card says serving on 32 GB and 48 GB cards is unverified (its one
memory figure is 57 GB reserved on an A100-80GB). It has no CPU offload, so it cannot fit 24 GB (18 GB free
here), and it was not downloaded. The full FP8
checkpoint (`fishaudio/drama-3`, 41.5 GB) is only useful as a source for conversions, so it was not downloaded either.
audio.cpp is a headless server with a plain HTTP API, a per-request seed, voice references with transcripts,
`previous_takes`, and a setting for how many of the 40 expert layers run on the CPU.
Caveat from its own docs: the offload settings were measured on a 96 GB card with a memory cap; "physical 16 GB
and 24 GB cards have not been tested". The ComfyUI port is the only one with published RTX 4090 numbers
(W4A8: 3.8x real time, about 21 GB peak VRAM with a 16 GB expert cache, about 32 GB system RAM), hence plan B.

Line ids are the game's own keys (see the header of `voicelib.py`): `dialogue.json` and `dates.json` both key
`lines[<id>]` and `dialogue.js` / `dates.js` look lines up by that id; `wanderer.json` uses `darkness_*`;
`moments.json` has no ids, so those are `moment_<character>_<moment>_<index>`. Counts: dialogue 414, dates 270,
wanderer 19, moments 541. Show lines `show_<show>_<n>` are mapped to the mascot who hosts that show;
`pa_*`, `show_parade_*`, `show_fireworks_*` go to an extra `announcer` voice.

## 0. If anything was moved or cleaned

```bash
sbg start voice-dl -- bash voice/scripts/download.sh     # from the repo root; resumes, skips complete files
python scripts/verify_downloads.py                       # SHA-256 against Hugging Face; about 10 min on this HDD
```
An interrupted `hf download` restarts the file that was in flight (the finished ones are kept).
audio.cpp needs `bin/cudart/libnccl.so.2`, a symlink into `env/` (torch's NCCL wheel): if `env/` is rebuilt,
re-link it with `ln -sf $(find $PWD/env -name libnccl.so.2) bin/cudart/`.

## 1. Preflight (the day the GPU is free)

1. **Stop the training job**, with its owner's agreement: `sbg stop phystrain`. It holds about 12.3 GB.
   Do NOT close the shared browser (CDP :9222), Xvfb :99, sunshine or the desktop: together they hold about
   6 GB of VRAM and stay. Expect about **18 GB free, not 24**.
2. `python drama3.py preflight` picks the offload profile from the free VRAM (`config.json`, `drama3.profiles`):

   | Free VRAM | Profile | Expert layers on CPU (of 40) |
   |---|---|---|
   | 22.5 GB+ | gpu24 | 4 |
   | 19 GB+ | gpu20 | 12 |
   | 17 GB+ | gpu18 | 18 (the likely one) |
   | 15 GB+ | gpu16 | 24 |
   | 11 GB+ | gpu12 | 32 |

   These are starting points interpolated from the audio.cpp docs (4 layers for 24 GB, 24 for 16 GB), untested here.
   If the first take dies with a CUDA out-of-memory error, go one profile down: `--profile gpu16`.
3. **RAM.** The 32 GB figure belongs to the ComfyUI port, which pins all experts in RAM. This runtime keeps
   GPU expert layers in VRAM and reads CPU expert layers straight from the file mapping
   (`moe_cpu_expert_mmap`), so it needs about 3 GB of its own plus page cache for the CPU layers
   (about 0.45 GB per layer: 8 GB for gpu18). Preflight wants 12 GB available. If RAM is short: use a profile
   with fewer CPU layers, or ask the other agents to pause; do not lean on swap (zram here), it makes the
   CPU layers crawl.
4. **Disk.** `/bigdata` is a spinning disk: the first load reads 24.6 GB (2 to 4 min) and CPU expert layers
   that fall out of the page cache are re-read from it. If takes are slow and `iostat` shows `sda` busy,
   copy the GGUF to an SSD (`/tmp` is one, 165 GB free) and put the absolute path in `config.json`
   `drama3.gguf`. That is outside `voice/`, so ask first.
5. One GPU job at a time: voice design, the Drama 3 server and GPU scoring do not fit together.

## 2. Voice design (about 15 min, about 6 GB VRAM)

```bash
python design_voices.py                  # 6 candidates x 8 voices -> refs/candidates/<character>/
python design_voices.py --only witch -n 10   # more of one
```
Descriptions and the reference transcripts are in `characters.json`. Output is 24 kHz. If `import qwen_tts`
complains about SoX it is only a warning.

## 3. Choose references (by ear, 20 min)

Pick one 10 to 15 s clip per character: clean, no music, the accent and energy you want, no clipped ending.
```bash
python choose_ref.py witch witch_03      # copies it to refs/chosen/witch.wav and records it in characters.json
python choose_ref.py --list
```
`announcer` and `wanderer` are optional: lines of a character without a chosen reference are skipped.

## 4. Smoke test: 10 lines (about 10 min including the first load)

```bash
python render_lines.py --only witch --limit 10 --takes 2
python pick_takes.py --only witch --device cpu
python master.py --only witch && ls out/witch/
```
Listen to `takes/witch/`. Check, in this order:
- it speaks at all and the server log (`logs/drama3-server.log`) shows the model loaded on CUDA;
- two takes of the same line differ (the seed reaches the model) and a re-run reproduces them;
- the bracketed direction is acted, not read aloud. If it is read aloud, re-run with `--no-direction`
  to confirm, then report it: the free-form direction syntax comes from Fish's blog, the model card only
  documents point tags such as `[sighs]` and `[laughs]`;
- speed: `render_lines.py` prints seconds per take and the real-time factor.

Speed knobs if it is slow (edit `config.json`, restart): `"fish_drama3.perf_mode": "cuda_perf"` and
`"fish_drama3.reuse_reference_prefill": true` in `drama3.session_options` (the second reuses the encoded
reference between lines of one character; lines are already rendered character by character).

## 5. Full render

```bash
cd /bigdata/agent-tom/projects/nocturne
sbg start voice-render -- bash -c 'cd voice && source env/bin/activate && python render_lines.py 2>&1 | tee -a logs/render.log'
sbg logs voice-render -f
```
3 takes x 1244 lines = 3732 takes, about 3.2 h of speech. Nobody has measured this runtime on a 4090 with
18 layers on the CPU: plan for **4 to 12 hours**, and trust the ETA printed after the first 10 takes.
`--source dialogue --source dates` (684 lines, the conversation and outing lines) is a bit over half of that.
It resumes: existing takes are skipped, so stopping and restarting is safe. Useful flags: `--only <character>`,
`--limit N`, `--ids a,b,c`, `--takes K`, `--redo`.

## 6. Pick (20 min on the GPU after the render has stopped, or 2 to 3 h with `--device cpu`)

```bash
python pick_takes.py
```
Writes `takes/picks.json` and `takes/rejects.tsv` (line, best take, why it failed, what the ASR heard).
Listen to the rejects; re-render them with new seeds:
`python render_lines.py --ids <id,id> --takes 6 --redo`, then `pick_takes.py` again. Thresholds are in
`config.json` (`pick`) and are first guesses: tune them on the smoke test. Expect short lines and lines with
names (Solina, Delyth, Fenna) to be flagged more often than they deserve.

## 7. Master (5 min, CPU)

```bash
python master.py            # out/<character>/<id>.m4a + out/index.json; add --include-rejects to export flagged lines too
```
Trim, 10 ms fades, one gain per character to -16 LUFS, -1.5 dBTP ceiling, AAC-LC mono 80 kbps, 44.1 kHz.

## 8. Clean up

`sbg stop voice-render` if it is still up, check `pgrep -fa audiocpp_server` is empty, then restart the
training job the way its owner runs it.

## Plan B and C

- **B, ComfyUI-Drama3** (weights already in `models/drama3-comfyui/`): clone ComfyUI and
  `github.com/PedroMarinhoDev/ComfyUI-Drama3` into `voice/`, link the two files into `models/diffusion_models`
  and `models/vae`, run ComfyUI headless (`python main.py --listen 127.0.0.1 --port 8188`, started with `sbg`)
  and drive it with an API-format workflow through `POST /prompt`. Its W4A8 build wants about 32 GB of system
  RAM for the pinned experts; this machine has 30 GB shared with other agents, so set its expert cache small
  and expect to need the other agents quiet. Not set up.
- **C, Fish Audio API** (`POST https://api.fish.audio/v1/tts`, header `model: drama-3`, same prompt syntax):
  list price US$50 per million characters; three takes of all 1244 lines is about 160k characters, about US$8.
  Needs an API key and the reference clips uploaded to Fish.

## Licence (read from the `LICENSE` file in the model repos, Fish Audio Community License v1.0, 2026-10-13)

The Hugging Face metadata of `fishaudio/drama-3` says `license_name: fish-audio-research-license` with a link
to a `LICENSE.md` that does not exist; the actual file is `LICENSE` and is the Community License. What it says:
- **Outputs are yours** (IV(c)(iii)). Game character speech that you generate and ship in your own product is
  explicitly not a "Hosted Service" (III(c)(1)), so no separate licence is needed for shipping audio files.
- A free public web demo is covered either as Non-Commercial use (II) or, if the project is commercial, by the
  Community Commercial licence while you and affiliates have under US$500,000 total annual revenue (III(a)),
  with a 30-day notice duty and 90-day transition if you pass it (III(b)).
- **Attribution**: if you make available "a product or service that uses any portion" of the materials you must
  "prominently display 'Built with Fish Audio'" on a related website, UI, about page or documentation (IV(a)).
  Whether shipping only generated audio triggers this is not spelled out; adding the line to the game's
  credits is the safe reading.
- **Watermarks**: you may not intentionally remove, disable or obscure "any watermark or provenance signal
  applied by the Fish Audio Materials"; ordinary editing, mixing, compression and format conversion not
  intended to remove it are expressly allowed (IV(b)(iv)), so trimming, loudness and AAC encoding are fine.
  The licence does not say whether the open weights embed a watermark, and neither do the cards.
- Also in IV(b): no imitating an identifiable real person without consent (our voices are invented from text),
  no sexual content with a minor's or minor-presented voice (all characters are adults), and no using outputs
  to train or distil another speech or foundation model.
- Qwen3-TTS is Apache-2.0, faster-whisper large-v3 MIT, SpeechBrain ECAPA Apache-2.0, audio.cpp: see
  `bin/audiocpp/LICENSE`; the GGUF conversion carries the Fish licence and a NOTICE file (kept beside it).

## What was tested, and what was not

Tested (CPU only): downloads against published SHA-256; audio.cpp binary starts, parses the generated server
config on the CPU backend, answers `/health` and lists `drama-3` (family `fish_drama3`) without loading weights;
the GGUF header reads as architecture `audiocpp`, family `fish_drama3`, source `78e5ab7`; Python imports;
`Qwen3TTSModel.generate_voice_design(text, instruct, language)` exists with that signature; line collection and
all dry runs; Whisper large-v3 and ECAPA on a sample clip on CPU (transcript correct, self-similarity 1.0);
trim, gain and AAC export (ffprobe: AAC LC, mono, 44.1 kHz, 80 kbps; -15.8 LUFS on the sample).

Not tested: any Drama 3 generation, the VRAM and RAM of each profile, the speed, whether free-form directions
work through this port, the `/v1/audio/speech` request with a reference (field names are from the audio.cpp
v0.9.8 server docs), Qwen3 voice generation, and `pick_takes.py` / `master.py` end to end on real takes.
