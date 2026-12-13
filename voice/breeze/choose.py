#!/usr/bin/env python
"""Pick one audition per character: the words right, near the pitch and pace asked for, lively, and the fifteen as unlike each other as can be.
  env/bin/python breeze/choose.py [--keep plush=3]     (run from voice/)"""
import argparse, json, sys
from pathlib import Path
import librosa, numpy as np, soundfile as sf
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
from pick_takes import Scorer, resample, shape_metrics
from voicelib import norm_words, wer
ap = argparse.ArgumentParser(); ap.add_argument("--keep", action="append", default=[]); a = ap.parse_args()
keep = dict(k.split("=") for k in a.keep)
cast = {k: v for k, v in json.loads((HERE / "voices.json").read_text()).items() if not k.startswith("_")}
D = HERE.parent / "refs" / "breeze"; cache_p = D / "auditions.json"
cache = json.loads(cache_p.read_text()) if cache_p.exists() else {}
sc = None
for who, v in cast.items():
    for w in sorted((D / "auditions").glob(f"{who}_*.wav")):
        if w.name in cache and cache[w.name].get("at") == w.stat().st_mtime: continue
        sc = sc or Scorer("cuda")
        x, sr = sf.read(w, dtype="float32"); m = shape_metrics(x, sr); x16 = resample(x, sr, 16000)
        hyp = " ".join(s.text.strip() for s in sc.asr.transcribe(x16, language="en", beam_size=5, condition_on_previous_text=False)[0])
        f0 = librosa.yin(x16, fmin=90, fmax=520, sr=16000, frame_length=1024); rms = librosa.feature.rms(y=x16, frame_length=1024, hop_length=256)[0]
        n = min(len(f0), len(rms)); f = f0[:n][rms[:n] > rms.max() * .15]
        m.update(asr=hyp, wer=wer(v["script"], hyp), hz=float(np.median(f)), swing=float(np.std(12 * np.log2(f / np.median(f)))), pace=len(norm_words(v["script"])) / max(m["speech_s"], .1), emb=sc.embed(x16).tolist(), at=w.stat().st_mtime)
        cache[w.name] = m
cache_p.write_text(json.dumps(cache))
opts = {}
for who, v in cast.items():
    rows = []
    for k, m in cache.items():
        if k.rsplit("_", 1)[0] != who: continue
        own = -6 * m["wer"] - 4 * abs(np.log2(m["hz"] / v["hz"])) - 1.5 * abs(np.log2(m["pace"] / v["pace"])) + .12 * min(m["swing"], 6) - (1 if m["gap_s"] > 1.6 else 0) - (1 if m["peak"] >= .999 else 0)
        rows.append((own, k, np.array(m["emb"])))
    rows.sort(key=lambda r: -r[0])
    opts[who] = [r for r in rows if r[1] == f"{who}_{int(keep[who]):02d}.wav"] if who in keep else rows[:7]
pick = {w: o[0] for w, o in opts.items()}
for _ in range(8):
    for w, o in opts.items():
        pick[w] = max(o, key=lambda r: r[0] - 2.5 * sum(max(0, float(r[2] @ p[2]) - .35) for u, p in pick.items() if u not in (w, cast[w].get('from')) and cast[u].get('from') != w))
out = {}
for w, p in pick.items():
    m = cache[p[1]]; x, sr = sf.read(D / "auditions" / p[1], dtype="float32"); x = x * (10 ** (-3 / 20) / max(abs(x).max(), 1e-4))
    sf.write(D / f"{w}.wav", x, sr, subtype="PCM_16")
    near = max(((float(p[2] @ q[2]), u) for u, q in pick.items() if u != w))
    out[w] = {"name": cast[w]["name"], "from": p[1], "text": cast[w]["script"], "wer": round(m["wer"], 3), "hz": round(m["hz"]), "swing": round(m["swing"], 1), "pace": round(m["pace"], 2), "nearest": [near[1], round(near[0], 2)], "asr": m["asr"]}
    print(f"{cast[w]['name']:12} {p[1]:18} wer {m['wer']:.2f}  {m['hz']:.0f} Hz ({cast[w]['hz']})  pace {m['pace']:.1f} ({cast[w]['pace']})  swing {m['swing']:.1f}  nearest {near[1]} {near[0]:.2f}")
(D / "choices.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
