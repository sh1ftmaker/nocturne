#!/usr/bin/env python
"""Every line by Breeze TTS 2, from the character's chosen reference and a direction for the moment. Does only what is missing.

  NOCTURNE_WEB=/path/to/web breeze/env/bin/python breeze/render.py [--only plush] [--takes 3] [--ids file]   (from voice/)
"""
import argparse, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import soundfile as sf
from lines import CAST, CHOICE, REFS, lines, take
from engine import Engine

ap = argparse.ArgumentParser(); ap.add_argument("--only", action="append"); ap.add_argument("--takes", type=int, default=3); ap.add_argument("--first", type=int, default=0)
ap.add_argument("--keys"); ap.add_argument("--batch", type=int, default=32); a = ap.parse_args()
keys = set(Path(a.keys).read_text().split()) if a.keys else None
L = [l for l in lines(a.only) if not keys or l["key"] in keys]
E, t0, made, secs = Engine(), time.time(), 0, 0.0
for c in CAST:
    mine = sorted((l for l in L if l["character"] == c), key=lambda l: len(l["text"]))
    for k in range(a.first, a.first + a.takes):
        todo = [l for l in mine if not take(l, k).exists()]
        for i in range(0, len(todo), a.batch):
            b = todo[i:i + a.batch]
            texts = [(l["spoken"], f"{CAST[c]['voice']} {l['mood']}") for l in b]
            longest = 40 + 10 * max(len(l["text"].split()) for l in b)
            for l, x in zip(b, E.speak(texts, ref=REFS / f"{c}.wav", ref_text=CHOICE[c]["text"], cfg=(4.0, 3.0, 2.0)[k % 3], seed=7000 + 97 * k + i, longest=longest)):
                p = take(l, k); p.parent.mkdir(parents=True, exist_ok=True)
                sf.write(p, x, E.rate, subtype="PCM_16"); made += 1; secs += len(x) / E.rate
    print(f"{c} {len(mine)} lines  [{made} takes, {secs / 60:.0f} min of speech in {(time.time() - t0) / 60:.1f} min]", flush=True)
print("RENDER-DONE", flush=True)
