#!/usr/bin/env python
"""Score every rendered take and pick the best one per line.

Checks per take:
  words     ASR (faster-whisper large-v3) against the line text with [directions] and <tags> stripped -> WER
  voice     speaker similarity (ECAPA cosine) against the character's chosen reference
  shape     duration against the text length, longest internal silence, leading/trailing silence, clipping
Pick: among takes that pass everything, lowest WER, then highest similarity. If none passes, the least bad
take is still picked but the line goes to takes/rejects.tsv for a human ear.

  python pick_takes.py                      # everything rendered so far (metrics are cached, so it resumes)
  python pick_takes.py --only witch
  python pick_takes.py --device cpu         # no GPU needed, just slower (about 3 GB RAM with int8)

Writes takes/metrics.jsonl (cache), takes/picks.json, takes/rejects.tsv.
Tested on CPU with synthetic takes (see RUN.md); thresholds are first guesses to tune after the smoke test.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

import numpy as np
import soundfile as sf

from voicelib import CONFIG, VOICE, load_lines, norm_words, strip_tags, wer

TAKES = VOICE / "takes"
P = CONFIG["pick"]


def to_mono(x):
    return x.mean(axis=1) if x.ndim > 1 else x


def resample(x, sr, to):
    if sr == to:
        return x.astype(np.float32)
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(sr, to)
    return resample_poly(x, to // g, sr // g).astype(np.float32)


def shape_metrics(x, sr):
    """Durations of leading, trailing and the longest internal quiet stretch (below -45 dB re peak)."""
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    if peak < 1e-4:
        return {"seconds": len(x) / sr, "peak": peak, "lead_s": len(x) / sr, "trail_s": 0.0, "gap_s": 0.0, "speech_s": 0.0}
    hop = int(sr * 0.01)
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    loud = rms > peak * 10 ** (-45 / 20)
    idx = np.flatnonzero(loud)
    lead, trail = idx[0] * 0.01, (n - 1 - idx[-1]) * 0.01
    gap, run = 0, 0
    for v in loud[idx[0]: idx[-1] + 1]:
        run = 0 if v else run + 1
        gap = max(gap, run)
    return {"seconds": round(len(x) / sr, 3), "peak": round(peak, 4), "lead_s": round(float(lead), 2),
            "trail_s": round(float(trail), 2), "gap_s": round(gap * 0.01, 2),
            "speech_s": round(float((idx[-1] - idx[0] + 1) * 0.01), 2)}


class Scorer:
    def __init__(self, device):
        import torch
        from faster_whisper import WhisperModel
        from speechbrain.inference.speaker import EncoderClassifier
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.torch = torch
        self.asr = WhisperModel(str(VOICE / P["asr_model"]), device=device,
                                compute_type="float16" if device == "cuda" else "int8")
        self.spk = EncoderClassifier.from_hparams(source=str(VOICE / P["spk_model"]),
                                                  savedir=str(VOICE / P["spk_model"]), run_opts={"device": device})
        self.ref_emb = {}

    def embed(self, x16):
        with self.torch.no_grad():
            e = self.spk.encode_batch(self.torch.from_numpy(x16).unsqueeze(0)).squeeze()
        return (e / e.norm()).cpu().numpy()

    def ref(self, path):
        if path not in self.ref_emb:
            x, sr = sf.read(str(VOICE / path), dtype="float32")
            self.ref_emb[path] = self.embed(resample(to_mono(x), sr, 16000))
        return self.ref_emb[path]

    def score(self, wav_path, text, ref_path):
        x, sr = sf.read(str(wav_path), dtype="float32")
        x = to_mono(x)
        m = shape_metrics(x, sr)
        x16 = resample(x, sr, 16000)
        hint = strip_tags(text)
        segs, _ = self.asr.transcribe(x16, language="en", beam_size=5, condition_on_previous_text=False,
                                      vad_filter=False)
        hyp = " ".join(s.text.strip() for s in segs)
        m["asr"] = hyp
        m["wer"] = round(wer(hint, hyp), 3)
        m["sim"] = round(float(np.dot(self.embed(x16), self.ref(ref_path))), 3) if len(x16) > 4000 else 0.0
        return m


def judge(m, text):
    """List of reasons this take fails; empty means it passes."""
    why = []
    words = norm_words(text)
    n = len(words)
    errors = round(m["wer"] * max(n, 1))
    if m["wer"] > P["max_wer"] and not (n <= 5 and errors <= 1):
        why.append(f"words(wer {m['wer']})")
    if m["sim"] < P["min_speaker_sim"]:
        why.append(f"voice(sim {m['sim']})")
    chars = len(re.sub(r"[^A-Za-z0-9]", "", strip_tags(text)))
    cps = chars / max(m["speech_s"], 0.05)
    lo, hi = P["chars_per_second_range"]
    if not lo <= cps <= hi:
        why.append(f"pace({cps:.0f} chars/s)")
    if m["gap_s"] > P["max_internal_silence_s"]:
        why.append(f"gap({m['gap_s']} s)")
    if m["peak"] >= 0.999:
        why.append("clipped")
    if m["peak"] < 0.02:
        why.append("silent")
    return why


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--rescore", action="store_true", help="ignore the metrics cache")
    a = ap.parse_args()

    chars = json.loads((VOICE / "characters.json").read_text())
    lines = {l["id"]: l for l in load_lines() if not a.only or l["character"] in a.only}
    cache_path = TAKES / "metrics.jsonl"
    cache = {}
    if cache_path.exists() and not a.rescore:
        for row in cache_path.read_text().splitlines():
            r = json.loads(row)
            cache[r["wav"]] = r
    takes = {}
    for wav in sorted(TAKES.glob("*/*__t*.wav")):
        id_ = wav.stem.rsplit("__t", 1)[0]
        if id_ in lines:
            takes.setdefault(id_, []).append(wav)
    todo = [w for ws in takes.values() for w in ws if str(w.relative_to(VOICE)) not in cache]
    print(f"{len(takes)} lines with takes, {sum(map(len, takes.values()))} takes, {len(todo)} to score")
    if todo:
        sc = Scorer(a.device)
        with open(cache_path, "a") as f:
            for i, wav in enumerate(todo, 1):
                l = lines[wav.stem.rsplit("__t", 1)[0]]
                ref = chars[l["character"]]["chosen_ref"]["wav"]
                m = sc.score(wav, l["text"], ref)
                m.update(wav=str(wav.relative_to(VOICE)), id=l["id"])
                cache[m["wav"]] = m
                f.write(json.dumps(m) + "\n")
                f.flush()
                if i % 50 == 0:
                    print(f"  scored {i}/{len(todo)}", flush=True)

    picks, rejects = {}, []
    for id_, ws in takes.items():
        l = lines[id_]
        rows = []
        for w in ws:
            m = cache[str(w.relative_to(VOICE))]
            rows.append((judge(m, l["text"]), m))
        rows.sort(key=lambda r: (len(r[0]), r[1]["wer"], -r[1]["sim"]))
        why, best = rows[0]
        # config.json pick.accept: lines whose flags were checked and overruled (the words were right)
        if why and id_ in P.get("accept", []):
            why = []
        picks[id_] = {"character": l["character"], "wav": best["wav"], "wer": best["wer"], "sim": best["sim"],
                      "seconds": best["seconds"], "ok": not why, "passing_takes": sum(1 for r in rows if not r[0])}
        if why:
            rejects.append((l["character"], id_, best["wav"], "; ".join(why), l["text"], best["asr"]))
    (TAKES / "picks.json").write_text(json.dumps(picks, indent=1))
    with open(TAKES / "rejects.tsv", "w") as f:
        f.write("character\tid\tbest_take\twhy\ttext\tasr_heard\n")
        for r in sorted(rejects):
            f.write("\t".join(r) + "\n")
    missing = [i for i in lines if i not in takes]
    print(f"picked {len(picks)} lines: {len(picks) - len(rejects)} clean, {len(rejects)} need a human ear "
          f"(takes/rejects.tsv), {len(missing)} lines have no takes yet")
    print("re-render the rejects with fresh seeds:  python render_lines.py --ids <id,id,...> --takes 6 --redo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
