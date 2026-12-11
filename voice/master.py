#!/usr/bin/env python
"""Master the picked takes: trim silence, 10 ms fades, one loudness gain per character, AAC-LC mono .m4a.

  python master.py                 # every line in takes/picks.json
  python master.py --only witch
  python master.py --include-rejects   # also export lines whose best take failed a check (default: skip them)

Loudness: all of a character's trimmed takes are measured together (integrated LUFS, ITU-R BS.1770 via
pyloudnorm) and ONE gain moves that character to the target (-16 LUFS), so her quiet lines stay quieter than
her loud ones. A take whose true peak would pass the ceiling (-1.5 dBTP, 4x oversampled) after that gain is
caught by ffmpeg's limiter instead of getting its own gain; the count is reported.
Output: out/<character>/<id>.m4a (44.1 kHz mono AAC-LC, 80 kbps) and out/index.json (id -> file, seconds).
CPU only. Tested with synthetic audio.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

import numpy as np
import soundfile as sf

from voicelib import CONFIG, VOICE

M = CONFIG["master"]
TAKES, OUT = VOICE / "takes", VOICE / "out"


def load(path, sr_out):
    x, sr = sf.read(str(path), dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    if sr != sr_out:
        from math import gcd
        from scipy.signal import resample_poly
        g = gcd(sr, sr_out)
        x = resample_poly(x, sr_out // g, sr // g).astype(np.float32)
    return x


def trim_fade(x, sr):
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    if peak > 1e-4:
        hop = int(sr * 0.005)
        n = len(x) // hop
        rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
        idx = np.flatnonzero(rms > peak * 10 ** (M["trim_db"] / 20))
        if len(idx):
            pad = int(sr * M["pad_ms"] / 1000)
            x = x[max(0, idx[0] * hop - pad): min(len(x), (idx[-1] + 1) * hop + pad)]
    x = x.copy()
    f = min(int(sr * M["fade_ms"] / 1000), len(x) // 2)
    if f > 0:
        ramp = np.linspace(0.0, 1.0, f, dtype=np.float32)
        x[:f] *= ramp
        x[-f:] *= ramp[::-1]
    return x


def true_peak_db(x):
    from scipy.signal import resample_poly
    if not len(x):
        return -120.0
    return 20 * np.log10(max(float(np.max(np.abs(resample_poly(x, 4, 1)))), 1e-6))


def encode(x, sr, dst, limit_lin=None):
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp.m4a")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-"]
    if limit_lin is not None:
        cmd += ["-af", f"alimiter=limit={limit_lin:.4f}:level=disabled:attack=2:release=40"]
    cmd += ["-c:a", "aac", "-profile:a", "aac_low", "-b:a", M["aac_bitrate"], "-ac", "1", "-ar", str(sr),
            "-movflags", "+faststart", "-f", "ipod", str(tmp)]
    subprocess.run(cmd, input=x.astype("<f4").tobytes(), check=True)
    tmp.rename(dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append")
    ap.add_argument("--include-rejects", action="store_true")
    a = ap.parse_args()
    import pyloudnorm as pyln

    picks = json.loads((TAKES / "picks.json").read_text())
    sr = M["sample_rate"]
    by_char = {}
    for id_, p in picks.items():
        if a.only and p["character"] not in a.only:
            continue
        if not p["ok"] and not a.include_rejects:
            continue
        by_char.setdefault(p["character"], []).append((id_, p))
    index_path = OUT / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    meter = pyln.Meter(sr)
    ceiling = M["ceiling_dbtp"]
    for c, items in sorted(by_char.items()):
        clips = {id_: trim_fade(load(VOICE / p["wav"], sr), sr) for id_, p in items}
        joined = np.concatenate(list(clips.values()))
        if len(joined) < sr:  # the meter needs at least 0.4 s; pad very small sets with themselves
            joined = np.tile(joined, int(np.ceil(sr / max(len(joined), 1))) + 1)
        lufs = meter.integrated_loudness(joined.astype(np.float64))
        gain_db = M["target_lufs"] - lufs
        g = 10 ** (gain_db / 20)
        limited = 0
        for id_, x in clips.items():
            y = x * g
            tp = true_peak_db(y)
            lim = None
            if tp > ceiling:
                limited += 1
                lim = 10 ** ((ceiling - 0.3) / 20)  # 0.3 dB of room for the AAC encoder's overshoot
            dst = OUT / c / f"{id_}.m4a"
            encode(y, sr, dst, lim)
            index[id_] = {"character": c, "file": str(dst.relative_to(OUT)), "seconds": round(len(y) / sr, 3)}
        print(f"{c}: {len(clips)} lines, measured {lufs:.1f} LUFS, one gain {gain_db:+.1f} dB, "
              f"{limited} takes caught by the {ceiling} dBTP limiter")
    OUT.mkdir(exist_ok=True)
    index_path.write_text(json.dumps(index, indent=1, sort_keys=True))
    print(f"{len(index)} files indexed in {index_path.relative_to(VOICE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
