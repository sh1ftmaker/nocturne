#!/usr/bin/env python
"""Invent candidate reference voices from text descriptions (Qwen3-TTS 1.7B VoiceDesign, Apache-2.0).

Reads voice/characters.json, renders N candidates per character into
  voice/refs/candidates/<character>/<character>_<nn>.wav   (+ .txt with the exact transcript)
and an index voice/refs/candidates/index.json. Resumable: existing clips are skipped.
No real person's voice is involved: every clip is generated from the written description.

  python design_voices.py                      # all characters, N from config.json
  python design_voices.py --only witch -n 8
  python design_voices.py --dry-run            # print the plan, load nothing

Needs the GPU (about 6 GB VRAM in bf16); run it BEFORE starting the Drama 3 server or after stopping it.
UNTESTED on the GPU. Tested: imports, config/processor load, --dry-run.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from voicelib import CONFIG, VOICE

OUT = VOICE / "refs" / "candidates"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append", help="character id (repeatable)")
    ap.add_argument("-n", type=int, default=CONFIG["design"]["candidates_per_character"])
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    chars = {k: v for k, v in json.loads((VOICE / "characters.json").read_text()).items() if not k.startswith("_")}
    todo = []
    for cid, c in chars.items():
        if a.only and cid not in a.only:
            continue
        for i in range(a.n):
            script = c["ref_scripts"][i % len(c["ref_scripts"])]
            wav = OUT / cid / f"{cid}_{i + 1:02d}.wav"
            todo.append((cid, i, script, c["voice"], wav))
    pending = [t for t in todo if not t[4].exists()]
    print(f"{len(todo)} candidates planned, {len(pending)} to render")
    if a.dry_run:
        for cid, i, script, voice, wav in pending[:8]:
            print(f"  {wav.relative_to(VOICE)}: {script[:60]}...")
        return
    if not pending:
        return

    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    model = Qwen3TTSModel.from_pretrained(str(VOICE / CONFIG["design"]["model"]), device_map=a.device,
                                          dtype=torch.bfloat16)
    index_path = OUT / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    for cid, i, script, voice, wav in pending:
        wav.parent.mkdir(parents=True, exist_ok=True)
        torch.manual_seed(7000 + 97 * i + sum(map(ord, cid)))
        wavs, sr = model.generate_voice_design(text=script, language=CONFIG["design"]["language"], instruct=voice)
        tmp = wav.with_suffix(".tmp.wav")
        sf.write(tmp, wavs[0], sr)
        tmp.rename(wav)
        wav.with_suffix(".txt").write_text(script + "\n")
        dur = len(wavs[0]) / sr
        index[wav.stem] = {"character": cid, "wav": str(wav.relative_to(VOICE)), "text": script,
                           "seconds": round(dur, 2), "sample_rate": sr}
        index_path.write_text(json.dumps(index, indent=1))
        flag = "" if 8 <= dur <= 18 else "   <-- outside 8-18 s, probably not usable as a reference"
        print(f"{wav.relative_to(VOICE)}  {dur:.1f}s{flag}", flush=True)
    print("done. Listen, then record one choice per character:  python choose_ref.py <character> <candidate-stem>")


if __name__ == "__main__":
    sys.exit(main())
