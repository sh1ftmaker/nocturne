#!/usr/bin/env python
"""Score the takes, keep the best of each line, even out the loudness and put them in the game.

  NOCTURNE_WEB=/path/to/web env/bin/python breeze/finish.py [--only plush] [--score]     (from voice/; --score: only score, while render.py is still at it)

A line whose best take still has the wrong words goes to takes_breeze/again.txt (render.py --keys) and is left silent if it is hopeless.
Then: env/bin/python lipsync.py --web /path/to/web
"""
import argparse, json, os, shutil, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, soundfile as sf
from lines import CAST, REFS, TAKES, VOICE, lines
from pick_takes import Scorer, resample, shape_metrics
from voicelib import norm_words, wer
from master import encode, load, trim_fade, true_peak_db, M
ap = argparse.ArgumentParser(); ap.add_argument("--only", action="append"); ap.add_argument("--score", action="store_true"); a = ap.parse_args()
L = lines(a.only); CP = TAKES / "metrics.json"; cache = json.loads(CP.read_text()) if CP.exists() else {}
todo = [(l, p) for l in L for p in sorted((TAKES / l["character"]).glob(f"{l['key']}_t*.wav")) if f"{l['character']}/{p.name}" not in cache]
print(len(L), "lines,", len(todo), "takes to score", flush=True)
if todo:
    sc = Scorer("cuda")
    for i, (l, p) in enumerate(todo):
        try: x, sr = sf.read(p, dtype="float32")
        except Exception: continue
        m = shape_metrics(x, sr); x16 = resample(x, sr, 16000)
        m["asr"] = " ".join(s.text.strip() for s in sc.asr.transcribe(x16, language="en", beam_size=1, condition_on_previous_text=False, without_timestamps=True)[0]) if len(x16) > 1600 else ""
        m["wer"] = round(wer(l["text"], m["asr"]), 3); m["sim"] = round(float(sc.embed(x16) @ sc.ref(str((REFS / f"{l['character']}.wav").relative_to(VOICE)))), 3) if len(x16) > 4000 else 0.0
        cache[f"{l['character']}/{p.name}"] = m
        if i % 500 == 499: CP.write_text(json.dumps(cache)); print(i + 1, flush=True)
    CP.write_text(json.dumps(cache))
if a.score: sys.exit()


def worth(l, m):
    n = max(1, len(norm_words(l["text"]))); pace = n / max(m["speech_s"], .1)
    v = -5 * max(0, m["wer"] - (.34 if n <= 3 else .12 if n <= 8 else .08)) + 1.5 * min(m["sim"], .65)
    v -= .8 * max(0, m["gap_s"] - 1.0) + .5 * max(0, pace - 5.2) + .8 * max(0, 1.0 - pace) + (.5 if m["peak"] >= .999 else 0) + (9 if m["peak"] < .02 or m["speech_s"] < .15 else 0)
    return v


best, again, poor = {}, [], []
for l in L:
    rows = [(worth(l, m), k) for p in (TAKES / l["character"]).glob(f"{l['key']}_t*.wav") if (m := cache.get(k := f"{l['character']}/{p.name}"))]
    if not rows: again.append(l["key"]); continue
    v, k = max(rows); m = cache[k]
    if v < .25: again.append(l["key"]); poor.append(f"{l['character']:9} {v:.2f} wer {m['wer']:.2f} sim {m['sim']:.2f}  {l['text']}  ->  {m['asr']}")
    if v > -1.2: best.setdefault(l["character"], []).append((l, k))
(TAKES / "again.txt").write_text("\n".join(again)); (TAKES / "poor.txt").write_text("\n".join(poor))
import pyloudnorm as pyln
dst = Path(os.environ["NOCTURNE_WEB"]) / "assets" / "audio" / "voice"; tmp = dst.with_name("voice_new"); shutil.rmtree(tmp, ignore_errors=True)
sr, index, pool = M["sample_rate"], {}, ThreadPoolExecutor(16)
if a.only and (dst / "index.json").exists(): index = {k: v for k, v in json.loads((dst / "index.json").read_text()).items() if v[0] not in a.only}
for c, items in sorted(best.items()):
    clips = dict(zip([l["id"] for l, _ in items], pool.map(lambda t: trim_fade(load(TAKES / t[1], sr), sr), items)))
    g = 10 ** ((M["target_lufs"] - pyln.Meter(sr).integrated_loudness(np.concatenate(list(clips.values())).astype(np.float64))) / 20)
    def out(t):
        l, _ = t; y = clips[l["id"]] * g; tp = true_peak_db(y)
        encode(y, sr, tmp / c / f"{l['id']}.m4a", 10 ** ((M["ceiling_dbtp"] - .3) / 20) if tp > M["ceiling_dbtp"] else None)
        return l["id"], [c, round(len(y) / sr, 3), l["text"]]
    index.update(pool.map(out, items)); print(c, len(items), flush=True)
if a.only:
    for c in best: shutil.rmtree(dst / c, ignore_errors=True); shutil.move(str(tmp / c), str(dst / c))
    shutil.rmtree(tmp)
else: shutil.rmtree(dst, ignore_errors=True); tmp.rename(dst)
(dst / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n")
print(f"{len(index)} of {len(L)} lines in the game, {sum(v[1] for v in index.values()) / 60:.0f} min; {len(again)} worth another go (takes_breeze/again.txt, poor.txt)")
