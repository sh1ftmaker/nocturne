# Voices: Breeze TTS 2 (since 2026-12-13)

The voices in the game are made with Breeze TTS 2 (`breeze/`). Weights **and the audio made with them** are for non-commercial use only, and a public
demo has to name it (the pause sheet does). What follows further down is the earlier Drama 3 pipeline.

```bash
bash voice/breeze/setup.sh                                  # source, environment and weights (7.7 GB), once
cd voice; export NOCTURNE_WEB=/path/to/checkout/web
breeze/env/bin/python breeze/design.py                      # 12 auditions per voice from voices.json (3 min)
env/bin/python breeze/choose.py                             # one each: clear, near the wanted pitch and pace, unlike the others
breeze/env/bin/python breeze/render.py                      # 3 takes of every line that is missing (5 takes a second on a 4090)
env/bin/python breeze/finish.py                             # score, pick, even out, into web/assets/audio/voice
env/bin/python lipsync.py --web $NOCTURNE_WEB               # the mouths
```
Changed words only: run the last three again; takes are kept by a hash of the words and the voice. Another voice: change `voices.json`, design with `--only`,
choose (or `--keep plush=3`), and the last three.

# Voice pipeline: run sheet

Staged 2026-12-10 while the GPU was busy; **first run on the GPU 2026-12-11** (RTX 4090, 22.8 GB free). What
that run measured is under "Run log 2026-12-11" at the end; the steps below are updated with it. Everything is in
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
   | 21.8 GB+ | gpu24 | 6 (measured: 4 runs out of memory encoding the reference) |
   | 19 GB+ | gpu20 | 12 |
   | 17 GB+ | gpu18 | 18 (the likely one) |
   | 15 GB+ | gpu16 | 24 |
   | 11 GB+ | gpu12 | 32 |

   gpu24 is measured (see the run log); the others are starting points interpolated from the audio.cpp docs.
   If the first take dies with a CUDA out-of-memory error, go one profile down: `--profile gpu16`.
3. **RAM.** The 32 GB figure belongs to the ComfyUI port, which pins all experts in RAM. This runtime keeps
   GPU expert layers in VRAM and reads CPU expert layers straight from the file mapping
   (`moe_cpu_expert_mmap`), so it needs about 3 GB of its own plus page cache for the CPU layers
   (about 0.45 GB per layer: 8 GB for gpu18). Preflight wants 4 GB plus 0.45 GB per CPU
   layer (6.7 GB for gpu24); `python drama3.py fits` exits 0 when a profile fits the free VRAM and RAM. If RAM is short: use a profile
   with fewer CPU layers, or ask the other agents to pause; do not lean on swap (zram here), it makes the
   CPU layers crawl.
4. **Disk.** `/bigdata` is a spinning disk: the first load reads 24.6 GB (2 to 4 min) and CPU expert layers
   that fall out of the page cache are re-read from it. If takes are slow and `iostat` shows `sda` busy,
   copy the GGUF to an SSD (`/tmp` is one, 165 GB free) and point `DRAMA3_GGUF` at the copy (an absolute path;
   it overrides `config.json` `drama3.gguf`). Measured: the load reads `/bigdata` at about 150 MB/s, so about
   3 min per server start; from the SSD copy the first take (load included) took 55 s.
5. One GPU job at a time: voice design, the Drama 3 server and GPU scoring do not fit together.

## 2. Voice design (about 15 min, about 6 GB VRAM)

```bash
python design_voices.py                  # 6 candidates x 8 voices -> refs/candidates/<character>/
python design_voices.py --only witch -n 10   # more of one
```
Descriptions and the reference transcripts are in `characters.json`. Output is 24 kHz. If `import qwen_tts`
complains about SoX it is only a warning.

## 3. Choose references (by measurement, 2 min; or by ear, 20 min)

Pick one 10 to 15 s clip per character: clean, no music, the accent and energy you want, no clipped ending.
`score_refs.py` does it by measurement (length, noise floor, ending, Whisper transcript, pitch, pitch range,
pace and an accent classifier against each description; it needs `models/accent-ecapa`, which is
`hf download Jzuluaga/accent-id-commonaccent_ecapa --local-dir models/accent-ecapa`) and writes
`refs/candidates/audition.html` (every candidate by character, the pick marked) to listen and overrule it.
```bash
python score_refs.py --choose            # scores, writes the audition page, records the top pick of each
python -m http.server 8741 --bind 127.0.0.1 --directory refs   # (with sbg) then open /candidates/audition.html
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

Start the server once on its own, so the render and any re-renders reuse it (each start loads the weights again):
```bash
cd /bigdata/agent-tom/projects/nocturne
sbg start voice-server -- bash -c 'cd voice && source env/bin/activate && DRAMA3_GGUF=/path/on/ssd.gguf exec python drama3.py serve'
sbg start voice-render -- bash -c 'cd voice && source env/bin/activate && python -u render_lines.py 2>&1 | grep --line-buffered -v "TRACE\|SERVER_HTTP\|TIMING" | tee -a logs/render.log'
sbg logs voice-render -f
```
3 takes x 1244 lines = 3732 takes. Measured with gpu24: about 1.4 s per take, about 3x faster than real time,
**about 1.5 h** for everything.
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

## 7. Master (5 min, CPU) and copy into the game

```bash
python master.py            # out/<character>/<id>.m4a + out/index.json; add --include-rejects to export flagged lines too
python export_web.py        # -> web/assets/audio/voice/<character>/<id>.m4a + index.json { id: [character, seconds, text] }
```
The game (web/src/talk/voices.js) finds a recording by the exact words of the line, so a line whose text
changed after rendering stays silent until it is rendered again; `export_web.py` lists those.
Trim, 10 ms fades, one gain per character to -16 LUFS, -1.5 dBTP ceiling, AAC-LC mono 80 kbps, 44.1 kHz.

### And the mouths

```bash
pip install cmudict         # once; the rest is in env/ already
python lipsync.py           # after every export_web.py: web/assets/audio/mouth/<character>.json
python lipsync.py --check   # every line again, with a report on how well the phonemes sit on the sound (25 s on the GPU)
```
It lines each recording up with its words phoneme by phoneme and writes what the mouth does. It knows a recording by its content
and its text: only new and changed ones are done, and lines that are gone are dropped, so it is safe to run at any time. A line it has
no track for (or an old one, of another length) is spoken with the mouth going by the letters. New names: `NAMES` in the script.
Commit the JSON with the recordings.

## 8. Clean up

`sbg stop voice-render voice-server` if they are still up, check `pgrep -fa audiocpp_server` is empty, delete
the SSD copy of the GGUF, then restart the training job the way its owner runs it (if there is one).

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

Not tested before 2026-12-11: everything on the GPU. The run log below covers it; still untested are the
gpu20 to gpu12 profiles, `perf_mode cuda_perf` and `reuse_reference_prefill` (not needed at this speed).

## Run log 2026-12-11

- **Voice design**: 48 candidates in about 5 min (about 6 s each, 6.8 GB VRAM). Picks by `score_refs.py`:
  knight_04, roxy_01, witch_03, pirate_02, princess_02, valkyrie_03, wanderer_04, announcer_03.
  The accent classifier hears every candidate as US English. That held even with an instruction that leads with the
  accent ("Welsh woman with a strong lilting Welsh accent ..."), so Qwen3 VoiceDesign does not realise the
  British, Welsh, Irish or Scottish accents in these descriptions. The picks rest on pitch, range and pace.
- **Drama 3, gpu24**: with 4 CPU expert layers the first request failed, "failed to allocate Fish DAC codec
  encode graph" (another 1.14 GB was needed to encode the reference). 6 layers plus
  `codec_encoder_chunk_samples 131072` works: 17.2 GB of weights on the card, server about 21.2 GB VRAM
  (23.4 GB on the card in all), RSS 4.3 GB.
- **Directions are acted, not read aloud**: all 20 smoke takes had Whisper WER 0 against the bare words, and
  their lengths fit the words alone. Two takes of a line differ. A re-run with the same seed is byte-identical.
- **Speed**: 1.0 to 1.4 s per take, 2.6 to 3x faster than real time, 46 takes a minute. Loading from `/bigdata`
  reads about 150 MB/s (about 3 min); from an SSD copy the first take, load included, took 55 s.
- **Render stopped at 1026 takes** at the user's request (the dialogue is being rewritten): the 64 `dialogue.json`
  lines (barks, conversation, show lines) of each of knight, roxy, witch, pirate and princess, and 21 of
  valkyrie's. Nothing yet from `dates.json`, `moments.json` or `wanderer.json`, and no announcer.
- **Pick**: 341 lines scored (4.4 min on the GPU), 9 flagged. Four of them were accepted by hand in
  `takes/picks.json` because the transcript was right and only the spelling or a slow, acted pace tripped the
  check (princess_bold, roxy_evening, roxy_selfie_done, roxy_vow_slow). Five low speaker similarity flags
  were left out: pirate_bark_2, pirate_return_visit, princess_bark_3, princess_bark_8, roxy_bark_1. Mastered
  and exported: 336 lines, 13.3 MB.
- **Second run, the other 904 lines** (2710 takes plus 3 new seeds for each of the five lines left out): 58 min,
  no failed requests. `drama3.py serve` used to leave the server process holding the card when it was
  stopped with SIGTERM; fixed, but check `pgrep -fa audiocpp_server` before running `pick_takes.py` on the GPU
  (about 6 min for 2725 takes there, hours on the CPU).
- **Pick of all 1244**: 52 flagged, every one with the right words. The ones flagged only for a slow pace or a
  spelling variant are accepted in `config.json` `pick.accept`. The ones flagged for speaker similarity (mostly
  short shouted lines) are left out and stay silent in the game; they are in `takes/rejects.tsv`.
- **After a dialogue rewrite**: `python render_lines.py --collect`, then render. Takes are kept by line id, so a
  line whose text changed needs `--ids <id,...> --redo`.
