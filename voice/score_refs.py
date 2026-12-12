#!/usr/bin/env python
"""Score the candidate reference clips by measurable criteria and pick one per character (RUN.md step 3).

Per clip:
  length    10 to 15 s
  clean     noise floor (10th percentile of 20 ms frame RMS, dB re the loud frames) and no clipped samples
  ending    speech has stopped before the file ends (last word heard, last 60 ms quiet)
  words     Whisper large-v3 transcript against the script (WER, same normalisation as pick_takes.py)
  profile   median pitch, pitch spread (semitones), speaking rate (letters per second of speech) against the
            character's targets below (relative to the median of all candidates), and the CommonAccent ECAPA accent classifier's probability for the
            accent in characters.json (England, US, Wales, Ireland, Scotland; none for the valkyrie)
A clip that fails length, clean, ending or words is out. The rest are ranked by profile match.

  python score_refs.py                 # all characters; writes refs/candidates/scores.json and audition.html
  python score_refs.py --choose        # also records the top pick of each character (choose_ref.py)
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys

import numpy as np
import soundfile as sf

from voicelib import CONFIG, VOICE, norm_words, wer

CAND = VOICE / "refs" / "candidates"
# targets relative to the median of every candidate clip (the designed voices share one pitch and pace
# range): median F0, pitch spread (st), letters per second of speech; then the accent label (CommonAccent)
TARGETS = {
    "knight":    (1.00, 1.00, 1.00, "england"),
    "roxy":      (1.05, 1.15, 1.12, "us"),
    "witch":     (0.85, 0.80, 0.88, "wales"),
    "pirate":    (1.00, 1.15, 1.08, "ireland"),
    "princess":  (1.12, 1.25, 1.00, "england"),
    "valkyrie":  (0.85, 0.65, 0.95, None),
    "wanderer":  (0.90, 0.90, 0.90, "scotland"),
    "announcer": (0.95, 0.85, 1.00, "england"),
    "sunniva":   (1.10, 1.20, 1.10, None),
    "morwenna":  (0.90, 1.20, 1.00, "england"),
    "erza":      (0.86, 0.80, 0.95, "us"),
    "jezza":     (1.00, 1.25, 1.12, "us"),
    "juno":      (0.84, 0.70, 0.92, "us"),
    "wren":      (0.88, 0.90, 0.82, "us"),
    "plush":     (1.14, 1.30, 1.12, "us"),
    "ottoline":  (0.94, 1.10, 0.84, None),
}
SCALE = (0.08, 0.15, 0.08)  # one unit of mismatch: 8 % off the pitch target, 15 % off the spread, 8 % off the pace


def frames_db(x, sr, ms=20):
    hop = int(sr * ms / 1000)
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-12)


def shape(x, sr):
    db = frames_db(x, sr)
    loud = np.percentile(db, 95)
    floor = float(np.percentile(db, 10) - loud)
    rel = db - loud
    speech = np.flatnonzero(rel > -35)
    tail_s = (len(rel) - 1 - speech[-1]) * 0.02 if len(speech) else 0.0
    last50 = float(np.max(rel[-3:]))
    speech_s = (speech[-1] - speech[0] + 1) * 0.02 if len(speech) else 0.0
    clipped = int(np.sum(np.abs(x) >= 0.999))
    return {"floor_db": round(floor, 1), "tail_s": round(float(tail_s), 2), "last50_db": round(last50, 1),
            "speech_s": round(float(speech_s), 2), "clipped": clipped}


def pitch(x, sr):
    import librosa
    y = librosa.resample(x, orig_sr=sr, target_sr=16000)
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=500, sr=16000, frame_length=1024)
    f = f0[voiced & np.isfinite(f0)]
    if len(f) < 20:
        return 0.0, 0.0
    st = 12 * np.log2(f / np.median(f))
    return float(np.median(f)), float(np.std(st))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--choose", action="store_true")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--only", action="append", help="character id (repeatable); picks of the others are kept")
    a = ap.parse_args()

    import torch
    from faster_whisper import WhisperModel
    from speechbrain.inference.classifiers import EncoderClassifier
    asr = WhisperModel(str(VOICE / CONFIG["pick"]["asr_model"]), device=a.device,
                       compute_type="float16" if a.device == "cuda" else "int8")
    acc_dir = VOICE / "models" / "accent-ecapa"
    accent = EncoderClassifier.from_hparams(source=str(acc_dir), savedir=str(acc_dir),
                                            overrides={"pretrained_path": str(acc_dir)}, run_opts={"device": "cpu"})
    labels = [accent.hparams.label_encoder.ind2lab[i] for i in range(len(accent.hparams.label_encoder.ind2lab))]

    chars = json.loads((VOICE / "characters.json").read_text())
    rows = {}
    old = json.loads((CAND / "scores.json").read_text()) if (CAND / "scores.json").exists() else {}
    for stem, r in old.get("clips", {}).items():
        if a.only and r["character"] not in a.only:
            rows[stem] = r
    for cid, (_, _, _, acc_t) in TARGETS.items():
        if a.only and cid not in a.only:
            continue
        for wav in sorted((CAND / cid).glob(f"{cid}_*.wav")):
            script = wav.with_suffix(".txt").read_text().strip()
            x, sr = sf.read(str(wav), dtype="float32")
            x = x.mean(axis=1) if x.ndim > 1 else x
            m = {"character": cid, "wav": str(wav.relative_to(VOICE)), "seconds": round(len(x) / sr, 2)}
            m.update(shape(x, sr))
            import librosa
            x16 = librosa.resample(x, orig_sr=sr, target_sr=16000)
            segs, _ = asr.transcribe(x16, language="en", beam_size=5, condition_on_previous_text=False)
            m["asr"] = " ".join(s.text.strip() for s in segs)
            m["wer"] = round(wer(script, m["asr"]), 3)
            last = norm_words(script)[-1:]
            m["last_word_ok"] = bool(last) and norm_words(m["asr"])[-1:] == last
            f0, spread = pitch(x, sr)
            letters = len(re.sub(r"[^A-Za-z]", "", script))
            m.update(f0=round(f0, 1), spread_st=round(spread, 2), rate=round(letters / max(m["speech_s"], 0.1), 1))
            with torch.no_grad():
                out = accent.classify_batch(torch.from_numpy(x16).unsqueeze(0))
            # the classifier gives cosine scores; scaled by 30 as in its AAM-softmax training
            s = out[0].squeeze().float()
            p = torch.softmax(s * 30 if s.abs().max() <= 1.0 else s, dim=-1).numpy()
            top = int(np.argmax(p))
            m["accent_top"] = f"{labels[top]} {p[top]:.2f}"
            m["accent_p"] = round(float(p[labels.index(acc_t)]), 3) if acc_t else None
            why = []
            if not 10 <= m["seconds"] <= 15:
                why.append(f"length {m['seconds']} s")
            if m["floor_db"] > -45 or m["clipped"] > 0:
                why.append(f"noise floor {m['floor_db']} dB" if m["floor_db"] > -45 else f"{m['clipped']} clipped samples")
            if m["tail_s"] < 0.06 or m["last50_db"] > -40 or not m["last_word_ok"]:
                why.append("ending cut")
            if m["wer"] > 0.08:
                why.append(f"words (WER {m['wer']})")
            m["fails"] = why
            rows[wav.stem] = m

    # profile match against the targets, relative to the median of all candidates
    med = [float(np.median([r[k] for r in rows.values()])) for k in ("f0", "spread_st", "rate")]
    for stem, m in sorted(rows.items()):
        kf, ks, kr, acc_t = TARGETS[m["character"]]
        d = sum(((m[k] / (med[i] * t)) - 1) ** 2 / SCALE[i] ** 2
                for i, (k, t) in enumerate((("f0", kf), ("spread_st", ks), ("rate", kr))))
        # accent: up to 2 units of credit for a confident match
        m["match"] = round(float(np.sqrt(d) - (2.0 * m["accent_p"] if acc_t else 0.0)), 2)
        print(f"{stem:12s} {m['seconds']:5.1f}s floor {m['floor_db']:6.1f} tail {m['tail_s']:.2f} "
              f"wer {m['wer']:.2f} f0 {m['f0']:5.0f} sp {m['spread_st']:.1f} rate {m['rate']:4.1f} "
              f"acc {m['accent_top']:14s} match {m['match']:5.2f} {'; '.join(m['fails'])}", flush=True)

    picks = {}
    for cid in TARGETS:
        cands = sorted((r for r in rows.values() if r["character"] == cid), key=lambda r: (bool(r["fails"]), r["match"]))
        for rank, r in enumerate(cands):
            r["rank"] = rank + 1
        if a.choose and a.only and cid not in a.only:
            continue
        if cands and not cands[0]["fails"]:
            picks[cid] = cands[0]["wav"].rsplit("/", 1)[-1][:-4]
    (CAND / "scores.json").write_text(json.dumps({"targets": TARGETS, "picks": picks, "clips": rows}, indent=1))
    write_audition(rows, picks, chars)
    print("picks:", picks)
    if a.choose:
        for cid, stem in picks.items():
            subprocess.run([sys.executable, str(VOICE / "choose_ref.py"), cid, stem], check=True)
    return 0


def write_audition(rows, picks, chars):
    """refs/candidates/audition.html: every candidate by character, the pick marked, measurements beside it."""
    esc = html.escape
    out = ["<!doctype html><meta charset=utf-8><title>Nocturne voice references</title>",
           "<style>body{font:14px system-ui,sans-serif;background:#16121c;color:#eee;max-width:1100px;margin:auto;padding:1em}"
           "h2{margin-top:2em;color:#f6c}section p{color:#bbb;margin:.2em 0 .8em}table{border-collapse:collapse;width:100%}"
           "td{padding:.35em .5em;border-top:1px solid #333;vertical-align:middle}tr.pick{background:#2c2040}"
           "tr.out{opacity:.55}audio{height:32px;width:260px}.tag{color:#fc6;font-weight:600}code{color:#9cf}</style>",
           "<h1>Nocturne: voice reference candidates</h1>",
           "<p>Generated with Qwen3-TTS VoiceDesign from the descriptions in <code>voice/characters.json</code>. "
           "Ranked by measured criteria (length, noise floor, ending, Whisper transcript, pitch, pitch spread, pace, "
           "accent classifier). The marked row is the one the lines were rendered with. To swap: "
           "<code>python choose_ref.py &lt;character&gt; &lt;clip&gt;</code>, then re-render that character.</p>"]
    for cid in TARGETS:
        c = chars.get(cid, {})
        cands = sorted((r for r in rows.values() if r["character"] == cid), key=lambda r: r.get("rank", 99))
        out.append(f"<section><h2>{esc(c.get('name', cid))} <small>({cid})</small></h2><p>{esc(c.get('voice', ''))}</p><table>")
        for r in cands:
            stem = r["wav"].rsplit("/", 1)[-1][:-4]
            cls = "pick" if picks.get(cid) == stem else ("out" if r["fails"] else "")
            tag = '<span class="tag">PICK</span> ' if cls == "pick" else ""
            notes = "; ".join(r["fails"]) or "passes"
            out.append(f"<tr class='{cls}'><td>{tag}<b>{stem}</b></td><td><audio controls preload=none src='{cid}/{stem}.wav'></audio></td>"
                       f"<td>{r['seconds']} s, f0 {r['f0']:.0f} Hz, spread {r['spread_st']} st, {r['rate']} letters/s, "
                       f"accent {esc(r['accent_top'])}, match {r['match']}</td><td>{esc(notes)}</td></tr>")
        out.append("</table></section>")
    (CAND / "audition.html").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    sys.exit(main())
