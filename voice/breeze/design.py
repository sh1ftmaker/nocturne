#!/usr/bin/env python
"""Audition the voices in voices.json with Breeze TTS 2 and keep one take of each as the reference every line is then spoken from.

  breeze/env/bin/python breeze/design.py [--only plush] [--seeds 12]     # -> refs/breeze/auditions/<character>_<seed>.wav
  env/bin/python breeze/choose.py                                        # -> refs/breeze/<character>.wav, choices.json, audition.html
"""
import argparse, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from engine import Engine
import soundfile as sf

ap = argparse.ArgumentParser(); ap.add_argument("--only", action="append"); ap.add_argument("--seeds", type=int, default=12); ap.add_argument("--first", type=int, default=0); a = ap.parse_args()
cast = json.loads((HERE / "voices.json").read_text())
out = HERE.parent / "refs" / "breeze" / "auditions"; out.mkdir(parents=True, exist_ok=True)
E = Engine()
for who, v in cast.items():
    if who.startswith("_") or (a.only and who not in a.only): continue
    # "from": a variation on another character's voice, spoken from her reference and directed by the description
    src = v.get("from"); said = json.loads((out.parent / "choices.json").read_text())[src]["text"] if src else ""
    n = 0
    for cfg in ((4.0, 3.0) if src else (4.0,)):
        for x in E.speak([v["script"]] * a.seeds, instruction=v["voice"], cfg=cfg, seed=4000 + a.first, **({"ref": out.parent / f"{src}.wav", "ref_text": said} if src else {})):
            sf.write(out / f"{who}_{a.first + n:02d}.wav", x, E.rate, subtype="PCM_16"); n += 1
    print(who, n, flush=True)
