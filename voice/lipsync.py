#!/usr/bin/env python
"""Mouths for the recorded lines: what each recording says, when, as mouth shapes.

Every recording in web/assets/audio/voice/ is lined up with its known text phoneme by phoneme (forced alignment: a
wav2vec2 that names the phoneme of every 10 ms, and the best path through the phonemes of the words), and that plus
the loudness becomes a short list of mouth keys. The game reads web/assets/audio/mouth/<character>.json
(web/src/talk/mouths.js) and people/vrmActor.js plays the keys by the clock of the sound.

  python lipsync.py                  # after export_web.py: does new and changed recordings, drops what is gone
  python lipsync.py --all            # everything again (if the rules below change for good, raise VERSION)
  python lipsync.py --check          # the same, and a plausibility report over all the lines
  python lipsync.py --web /path/to/web

Needs what voice/env has (torch, transformers, numpy) plus `pip install cmudict`, and ffmpeg. The model
(charsiu/en_w2v2_fc_10ms, 380 MB) comes from Hugging Face on the first run. A GPU helps but is not needed.

The file: { "<line id>": "<8 hex digits><length><keys>" }. The digits are a hash of the recording, its text and VERSION, which is
how a later run knows what is done. The length of the recording (2 characters, base 91, in 10 ms) lets the game refuse a
track of another take. A key is two characters: 10 ms steps since the last key, then shape * 11 + openness (0 to 10).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

VERSION = 1
MODEL, VOCAB = "charsiu/en_w2v2_fc_10ms", "charsiu/tokenizer_en_cmu"
RATE, HOP = 16000, 160            # 10 ms
NO_FACE = {"announcer"}
POOR = -1.6                       # mean log probability of the spoken phonemes below which the line does not say its text

# ---------------------------------------------------------------- text to phonemes

NAMES = {  # what the CMU dictionary does not have
    "lunalia": "L UW2 N AA1 L IY0 AH0", "belladonna": "B EH2 L AH0 D AA1 N AH0", "seraphina": "S EH2 R AH0 F IY1 N AH0", "mimi": "M IY1 M IY0", "mimis": "M IY1 M IY0 Z",
    "mwah": "M W AA1", "teehee": "T IY1 HH IY1", "oopsie": "UW1 P S IY0", "oi": "OY1", "wahey": "W AH0 HH EY1", "grrr": "G ER1", "toot": "T UW1 T",
    "candyfloss": "K AE1 N D IY0 F L AO2 S", "magnifique": "M AA2 N Y IY0 F IY1 K", "wriggling": "R IH1 G AH0 L IH0 NG", "gerald": "JH EH1 R AH0 L D",
    "solina": "S AH0 L IY1 N AH0", "delyth": "D EH1 L IH0 TH", "nima": "N IY1 M AH0", "fenna": "F EH1 N AH0",
    "revna": "R EH1 V N AH0", "erza": "EH1 R Z AH0", "jezza": "JH EH1 Z AH0", "morwenna": "M AO0 R W EH1 N AH0",
    "ottoline": "AA1 T AH0 L IY2 N", "sunniva": "S UW1 N IH0 V AH0", "orla": "AO1 R L AH0", "marcella": "M AA0 R S EH1 L AH0",
    "hmph": "HH AH1 M F", "hmm": "HH AH1 M", "mmm": "M AH0 M", "ooh": "UW1", "wonky": "W AA1 NG K IY0",
    "honeyed": "HH AH1 N IY0 D", "macarons": "M AE2 K ER0 AA1 N Z", "squish": "S K W IH1 SH", "practising": "P R AE1 K T IH0 S IH0 NG",
}
LETTERS = [  # the last resort, for a word nobody knows: near enough for a mouth
    ("tch", "CH"), ("igh", "AY1"), ("sch", "SH"), ("ch", "CH"), ("sh", "SH"), ("th", "TH"), ("ph", "F"), ("ck", "K"), ("ng", "NG"), ("qu", "K W"),
    ("wh", "W"), ("ee", "IY1"), ("ea", "IY1"), ("oo", "UW1"), ("ou", "AW1"), ("ow", "OW1"), ("ai", "EY1"), ("ay", "EY1"), ("oa", "OW1"),
    ("oi", "OY1"), ("oy", "OY1"), ("au", "AO1"), ("aw", "AO1"), ("er", "ER0"), ("ar", "AA1 R"), ("or", "AO1 R"), ("ir", "ER1"), ("ur", "ER1"),
    ("a", "AE1"), ("b", "B"), ("c", "K"), ("d", "D"), ("e", "EH1"), ("f", "F"), ("g", "G"), ("h", "HH"), ("i", "IH1"), ("j", "JH"), ("k", "K"),
    ("l", "L"), ("m", "M"), ("n", "N"), ("o", "AA1"), ("p", "P"), ("r", "R"), ("s", "S"), ("t", "T"), ("u", "AH1"), ("v", "V"), ("w", "W"),
    ("x", "K S"), ("y", "IY0"), ("z", "Z"),
]
_dict = None
unknown = set()


def dictionary():
    global _dict
    if _dict is None:
        import cmudict
        _dict = cmudict.dict()
    return _dict


def known(word):
    if word in NAMES:
        return [NAMES[word].split()]
    return [list(p) for p in dictionary().get(word, [])]


def say(word):
    """Every way to say a word: [[phoneme with its stress, ...], ...]"""
    if found := known(word):
        return found
    if word.endswith("'s") or word.endswith("s'"):
        return [p + (["IH0", "Z"] if p[-1] in ("S", "Z", "SH", "CH", "JH", "ZH") else ["S"] if p[-1] in ("P", "T", "K", "F", "TH") else ["Z"])
                for p in say(word[:-2])]
    for end, sound in (("ing", "IH0 NG"), ("able", "AH0 B AH0 L"), ("ed", "D"), ("es", "IH0 Z"), ("s", "Z"), ("er", "ER0")):
        stem = word[: -len(end)]
        if word.endswith(end) and len(stem) > 2:
            for s in (stem, stem + "e", stem[:-1] if stem[-1] == stem[-2] else stem):
                if found := known(s):
                    return [p + sound.split() for p in found]
    for i in range(len(word) - 3, 2, -1):  # two words in one
        if (a := known(word[:i])) and (b := known(word[i:])):
            return [a[0] + b[0]]
    unknown.add(word)
    out, i = [], 0
    while i < len(word):
        for letters, sound in LETTERS:
            if word.startswith(letters, i):
                out += sound.split()
                i += len(letters)
                break
        else:
            i += 1
    return [out] if out else []


def words_of(text):
    text = text.lower().replace("’", "'")
    return [w for w in (x.strip("'") if x.strip("'") in dictionary() or not x.endswith("s'") else x for x in re.findall(r"[a-z']+", text)) if w.strip("'")]


# ---------------------------------------------------------------- the recording

def listen(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def loudness(x, bright=False):
    """dB of every 10 ms (25 ms around it), against the loud parts of the line. bright: of what is above some 2 kHz, which shut lips take away."""
    if bright:
        x = np.diff(x, 3)
    n = len(x) // HOP + 1
    e = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    at = np.arange(n) * HOP + HOP // 2
    a, b = np.clip(at - 200, 0, len(x)), np.clip(at + 200, 0, len(x))
    db = 10 * np.log10((e[b] - e[a]) / np.maximum(1, b - a) + 1e-10)
    return db - np.percentile(db, 92)


class Ear:
    def __init__(self):
        import torch
        from huggingface_hub import hf_hub_download
        from transformers import Wav2Vec2ForCTC
        from transformers.utils import logging
        logging.set_verbosity_error()
        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.ids = json.loads(Path(hf_hub_download(VOCAB, "vocab.json")).read_text())
        self.model = Wav2Vec2ForCTC.from_pretrained(MODEL).to(self.device).eval()

    def __call__(self, x):
        """Log probability of each phoneme in each 10 ms: [frames, phonemes]"""
        t = self.torch
        x = (x - x.mean()) / (x.std() + 1e-7)
        with t.inference_mode():
            out = self.model(t.from_numpy(np.pad(x, (120, 280)))[None].to(self.device)).logits[0]
            return t.log_softmax(out.float(), -1).cpu().numpy()


# ---------------------------------------------------------------- lining the two up

SIL = "[SIL]"


def align(logp, ids, text):
    """-> [(phoneme, from, to)] in seconds, and how well it fits."""
    label, before, starts = [], [], []   # states; which states may come before each; the states a path may start in
    tag = []                             # (word, phoneme with stress), None for silence

    def add(ph, pred, what):
        # two states a phoneme: 20 ms at the least
        label.append(ids[ph]); before.append(list(pred)); tag.append(what)
        label.append(ids[ph]); before.append([len(label) - 2]); tag.append(what)
        return len(label) - 1

    words = words_of(text)
    quiet = add(SIL, [], None)
    starts.append(quiet - 1)
    ends = [quiet]
    fresh = True
    k = 0
    for w in words:
        into, out = ends, []
        seen = set()
        for way in say(w):
            if tuple(way) in seen:
                continue
            seen.add(tuple(way))
            prev = into
            for j, ph in enumerate(way):
                last = add(ph.rstrip("012"), prev, (k + j, ph))
                if fresh and j == 0:
                    starts.append(last - 1)
                prev = [last]
            out.append(last)
        if not out:
            continue
        k += 100
        fresh = False
        quiet = add(SIL, out, None)
        ends = out + [quiet]
    n = len(label)
    if fresh or len(logp) < 8:
        return [], -99.0
    wide = max(len(b) for b in before)
    pred = np.full((n, wide + 1), n)     # n: nowhere
    for i, b in enumerate(before):
        pred[i, 0] = i
        pred[i, 1 : 1 + len(b)] = b
    emit = np.maximum(logp, -9.0)
    emit[:, ids[SIL]] = np.maximum(emit[:, ids[SIL]], emit[:, ids["[UNK]"]])
    emit = emit[:, label]
    score = np.full(n + 1, -np.inf)
    score[starts] = emit[0, starts]
    back = np.zeros((len(emit), n), np.int32)
    rows = np.arange(n)
    for t in range(1, len(emit)):
        came = score[pred]
        best = came.argmax(1)
        back[t] = pred[rows, best]
        score[:n] = came[rows, best] + emit[t]
    s = max(ends, key=lambda i: score[i])
    path = np.zeros(len(emit), np.int32)
    for t in range(len(emit) - 1, -1, -1):
        path[t] = s
        s = back[t, s]
    out, fit = [], []
    for t, s in enumerate(path):
        what = tag[s]
        if out and out[-1][3] == what:
            out[-1][2] = t + 1
        else:
            out.append([what[1] if what else SIL, t, t + 1, what])
        if what:
            fit.append(emit[t, s])
    return [(p, a / 100, b / 100) for p, a, b, _ in out], float(np.mean(fit))


def hear(ear, x, text):
    """Aligned phonemes of a recording. A high, excited voice is heard better slowed down, so a poor fit is tried again."""
    best = None
    for speed in (1, 0.9, 0.8, 0.7):
        n = int(len(x) / speed)
        y = x if speed == 1 else np.interp(np.arange(n) * speed, np.arange(len(x)), x).astype(np.float32)
        seg, fit = align(ear(y), ear.ids, text)
        if best is None or fit > best[1]:
            best = [(p, a * speed, b * speed) for p, a, b in seg], fit
        if best[1] > -0.3:
            break
    return best


# ---------------------------------------------------------------- phonemes to a mouth

REST, AA, IH, OU, EE, OH, FV, PRESS = range(8)  # mouths.js has the same list. REST and PRESS are both shut; openness is 0
VOWELS = {  # phoneme: shape and openness at a normal stress; a diphthong ends in a second one
    "AA": [(AA, 1.0)], "AE": [(AA, 0.9)], "AH": [(AA, 0.65)], "AO": [(OH, 0.9)], "EH": [(IH, 0.85)], "IH": [(IH, 0.6)], "IY": [(EE, 0.75)],
    "UH": [(OU, 0.6)], "UW": [(OU, 0.8)], "ER": [(OH, 0.45)], "EY": [(IH, 0.8), (EE, 0.65)], "AY": [(AA, 1.0), (IH, 0.55)],
    "AW": [(AA, 1.0), (OU, 0.6)], "OW": [(OH, 0.9), (OU, 0.65)], "OY": [(OH, 0.9), (IH, 0.55)],
}
ROUND = {"W": 0.6, "SH": 0.45, "CH": 0.4, "JH": 0.4, "ZH": 0.45, "R": 0.4}
TEETH = {"S": 0.2, "Z": 0.2, "T": 0.25, "D": 0.28, "N": 0.3, "TH": 0.3, "DH": 0.3, "L": 0.42, "Y": 0.4}  # the jaw comes up, the lips stay with the vowel
# K G NG HH happen behind the teeth: the mouth goes from vowel to vowel
HOLD = 0.045   # seconds shut lips stay shut: shorter would fall between two frames


def noises(db, a, b):
    """A laugh, a gasp, a breath or a drawn-out vowel outside the words: the mouth is as open as it is loud. -> [(seconds, openness)]"""
    i, j = int(a * 100) + 3, int(b * 100) - 3
    if j - i < 8:
        return []
    soft = np.convolve(np.pad(db, 2, mode="edge"), np.ones(5) / 5, "valid")[i:j]
    w = np.clip((soft + 24) / 24, 0, 1) * 0.7
    if w.max() < 0.12:
        return []
    at = {0, len(w) - 1, *range(4, len(w), 8)}
    for k in range(3, len(w) - 3):  # the bursts of a laugh and the gaps between them
        near = w[k - 3 : k + 4]
        if w[k] in (near.max(), near.min()) and np.ptp(near) > 0.05:
            at -= set(range(k - 4, k + 5))
            at.add(k)
    return [((i + k) / 100 + 0.005, float(w[k]) if w[k] > 0.08 else 0.0) for k in sorted(at)]


def mouth(seg, db):
    """-> [(seconds, shape, openness 0 to 1)], to be read with straight lines between the keys."""
    def loud(a, b):
        part = db[int(a * 100) : max(int(a * 100) + 1, int(np.ceil(b * 100)))]
        return float(np.clip(1 + ((part.max() if len(part) else -40) + 4) / 26, 0.35, 1))

    said = [list(s) for s in seg]
    for s in said:  # a vowel starts when it sounds
        if s[0].rstrip("012") in VOWELS and s[2] - s[1] > 0.08:
            on = np.flatnonzero(db[int(s[1] * 100) : int(s[2] * 100)] > -25)
            if len(on) > 4:
                s[1], s[2] = s[1] + on[0] / 100, min(s[2], s[1] + (on[-1] + 1) / 100)
    # a silence of a moment is the closing of a T or a P, not a pause
    said = [s for i, s in enumerate(said) if s[0] != SIL or s[2] - s[1] >= 0.09 or i in (0, len(said) - 1)]
    vowels = [(i, VOWELS[p.rstrip("012")][0]) for i, (p, _, _) in enumerate(said) if p.rstrip("012") in VOWELS]
    keys = []  # [time, shape, openness, weight]: of two that meet, the heavier stays

    def key(t, shape, w, weight=1):
        keys.append([t, shape, w, weight])

    def beside(i):
        """The shape the lips have or are going to have around a consonant, and how open."""
        near = [(abs(j - i) + (j < i) * 0.5, v) for j, v in vowels if abs(j - i) < 4 and not any(said[k][0] == SIL for k in range(min(i, j), max(i, j)))]
        return min(near)[1] if near else (IH, 0.5)

    for i, (p, a, b) in enumerate(said):
        ph, d = p.rstrip("012"), b - a
        if p == SIL:
            if i:
                key(min(a + 0.05, (a + b) / 2), REST, 0, 2)
            for t, w in noises(db, a, b):
                key(t, AA if w else REST, w, 2)
            if i < len(said) - 1:
                key(max(b - 0.07, (a + b) / 2) if i else max(0, b - 0.07), REST, 0, 2)
        elif ph in "MBP":
            # shut from the moment the sound dips; a B or a P opens with its burst, at the end
            s, e = a + min(0.012, d * 0.2), b - (0.012 if ph != "M" else min(0.02, d * 0.2))
            if e - s < HOLD:
                s, e = (s + e - HOLD) / 2, (s + e + HOLD) / 2
            key(s, PRESS, 0, 4)
            key(e, PRESS, 0, 4)
        elif ph in "FV":
            s, e = a + min(0.02, d * 0.25), b - min(0.02, d * 0.25)
            key(s, FV, 0.5, 3)
            if e - s > 0.03:
                key(e, FV, 0.5, 3)
        elif ph in VOWELS:
            stress = {"0": 0.72, "2": 0.9}.get(p[-1], 1)
            shapes = VOWELS[ph]
            k = stress * loud(a, b)
            first, last = shapes[0], shapes[-1]
            if len(shapes) > 1 and d >= 0.09:
                key(a + d * 0.3, first[0], first[1] * k, 2)
                key(a + d * 0.85, last[0], last[1] * k, 1.5)
            elif d > 0.13:
                key(a + d * 0.3, first[0], first[1] * k, 2)
                key(b - d * 0.25, first[0], first[1] * k * (0.6 + 0.4 * loud(b - d * 0.3, b)), 1.5)
            else:
                key(a + d * 0.45, first[0], first[1] * k, 2)
        elif ph in ROUND:
            key(a + d * 0.5, OU, ROUND[ph] * (0.6 + 0.4 * loud(a, b)), 1.5)
        elif ph in TEETH:
            shape, w = beside(i)
            key(a + d * 0.5, shape, min(TEETH[ph], w * 0.7) if w else TEETH[ph], 1)
    if not keys:
        return []
    keys.sort(key=lambda k: k[0])
    # no flapping: keys closer than the lips can follow give way to the heavier one (shut lips always stay)
    kept = []
    for k in keys:
        while kept and k[0] - kept[-1][0] < 0.04 and not (k[3] == kept[-1][3] and k[1] == kept[-1][1] and k[1] in (REST, PRESS, FV)):
            if k[3] > kept[-1][3]:
                kept.pop()
            else:
                break
        else:
            kept.append(k)
    # and a key that says what the line between its neighbours says already is not needed
    slim = True
    while slim:
        slim = False
        for i in range(1, len(kept) - 1):
            (t0, s0, w0, _), (t, s, w, g), (t1, s1, w1, _) = kept[i - 1 : i + 2]
            if s == s0 == s1 and g < 3 and abs(w0 + (w1 - w0) * (t - t0) / (t1 - t0) - w) < 0.07:
                del kept[i]
                slim = True
                break
    return [(t, s, w) for t, s, w, _ in kept]


# ---------------------------------------------------------------- the file

SAFE = [c for c in range(35, 127) if c != 92]    # printable, and nothing JSON would escape
BASE = len(SAFE)                                  # 91


def write(keys, seconds):
    n = round(seconds * 100)
    out = [SAFE[n // BASE], SAFE[n % BASE]]
    at = 0
    for t, shape, w in keys:
        t = max(at, round(t * 100))
        while t - at >= BASE:      # a long wait: the mouth as it was
            held = out[-1] if len(out) > 2 else SAFE[0]
            out += [SAFE[BASE - 1], held]
            at += BASE - 1
        out += [SAFE[t - at], SAFE[shape * 11 + round(min(1, w) * 10)]]
        at = t
    return "".join(map(chr, out))


def stamp(audio, text):
    return hashlib.sha1(b"%d\0%s\0" % (VERSION, text.encode()) + audio).hexdigest()[:8]


# ---------------------------------------------------------------- does it look right

def closures(seg):
    """The middles of the M B P that have a vowel on both sides: there the loudness has to dip."""
    v = lambda i: seg[i][0].rstrip("012") in VOWELS
    return [(p, a, b) for i, (p, a, b) in enumerate(seg) if p in ("M", "B", "P") and 0 < i < len(seg) - 1 and v(i - 1) and v(i + 1)]


def report(done):
    """done: {id: (seg, fit, db, keys, bright)}"""
    starts, ends, dips, wrong, odd, rate = [], [], {"B": [], "P": [], "M": []}, [], [], []
    laughs = 0
    for id_, (seg, fit, db, keys, bright) in done.items():
        said = [s for s in seg if s[0] != SIL]
        on = np.flatnonzero(db > -30) / 100
        s, e = said[0][1] - on[0], said[-1][2] - on[-1] - 0.01
        # (a laugh before or after the words has keys of its own: see noises)
        opens = [t for t, _, w in keys if w > 0]
        if opens[0] < said[0][1] - 0.15 or opens[-1] > said[-1][2] + 0.1:
            laughs += 1
            s, e = min(s, opens[0] - on[0]), max(e, opens[-1] - on[-1])
        starts.append(s)
        ends.append(e)
        # sound where the alignment says silence, and silence where it says vowel
        for p, a, b in seg:
            part = db[int(a * 100) : max(int(a * 100) + 1, int(b * 100))]
            if p == SIL and b - a > 0.2 and np.median(part) > -14 and not any(a <= t <= b and w > 0 for t, _, w in keys):
                odd.append((id_, f"sound in a pause at {a:.2f}"))
            if p[-1] in "12" and b - a > 0.05 and part.max() < -28:
                odd.append((id_, f"no sound in {p} at {a:.2f}"))
        for p, a, b in closures(seg):
            i, j = int(a * 100), int(np.ceil(b * 100))
            env = bright if p == "M" else db
            inside, around = env[i : j + 1].min(), min(env[max(0, i - 8) : i + 1].max(), env[j : j + 9].max())
            dips[p].append(around - inside)
        if abs(s) > 0.25 or abs(e) > 0.35:
            wrong.append((id_, round(float(s), 2), round(float(e), 2)))
        rate.append(len(keys) / max(0.3, said[-1][2] - said[0][1]))
    q = lambda v: " ".join(f"{x * 1000:+.0f}" for x in np.percentile(v, [5, 50, 95]))
    fits = np.array([d[1] for d in done.values()])
    print(f"\n{len(done)} lines looked at. Fit (mean log probability of what is said): median {np.median(fits):.2f}, worst 1% under {np.percentile(fits, 1):.2f}")
    print(f"first phoneme against the first sound, ms (5 50 95%): {q(starts)};  last against the last: {q(ends)}")
    for p, v in dips.items():
        print(f"{p} between vowels: {len(v)}, dip in loudness{" (treble)" if p == "M" else ""} median {np.median(v):.0f} dB, at least 3 dB in {np.mean(np.array(v) >= 3):.0%}")
    print(f"{laughs} lines laugh or breathe before or after the words, and have a mouth for it")
    print(f"mouth keys a second: {np.mean(rate):.1f}")
    print(f"{len(wrong)} lines start or end apart from the sound: {wrong[:12]}")
    print(f"{len(odd)} spots with sound in a pause or a silent vowel: {odd[:12]}")


# ---------------------------------------------------------------- all of it

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--web", default=str(Path(__file__).resolve().parent.parent / "web"))
    ap.add_argument("--all", action="store_true", help="redo every line")
    ap.add_argument("--check", action="store_true", help="look at every line and report; writes as well")
    ap.add_argument("--dump", help="write the phonemes of every line looked at to this JSON file")
    a = ap.parse_args()
    voice, dst = Path(a.web) / "assets/audio/voice", Path(a.web) / "assets/audio/mouth"
    index = json.loads((voice / "index.json").read_text())
    have = {}
    for f in dst.glob("*.json"):
        have.update(json.loads(f.read_text()))
    todo, tracks, missing = [], {}, []
    for id_, (who, _, text) in index.items():
        if who in NO_FACE:
            continue
        f = voice / who / f"{id_}.m4a"
        if not f.exists():
            missing.append(id_)
            continue
        mark = stamp(f.read_bytes(), text)
        if have.get(id_, "").startswith(mark) and not a.all and not a.check:
            tracks[id_] = have[id_]
        else:
            todo.append((id_, f, text, mark))
    poor, done = [], {}
    if todo:
        ear = Ear()
        with ThreadPoolExecutor(8) as pool:
            for n, ((id_, f, text, mark), x) in enumerate(zip(todo, pool.map(lambda t: listen(t[1]), todo))):
                seg, fit = hear(ear, x, text)
                if fit < POOR:
                    poor.append((id_, round(fit, 2), text))
                    continue
                db = loudness(x)
                keys = mouth(seg, db)
                tracks[id_] = mark + write(keys, len(x) / RATE)
                done[id_] = seg, fit, db, keys, loudness(x, True) if a.check else None
                if n % 250 == 249:
                    print(f"  {n + 1} of {len(todo)}", flush=True)
    dst.mkdir(parents=True, exist_ok=True)
    size = 0
    people = {index[i][0] for i in tracks}
    for who in sorted(people):
        out = json.dumps({i: tracks[i] for i in sorted(tracks) if index[i][0] == who}, ensure_ascii=True, separators=(",", ":")) + "\n"
        f = dst / f"{who}.json"
        size += len(out)
        if not f.exists() or f.read_text() != out:
            f.write_text(out)
    for f in dst.glob("*.json"):
        if f.stem not in people:
            f.unlink()
    print(f"{len(tracks)} lines with a mouth ({len(done)} done now, {len(set(have) - set(tracks))} dropped), {size / 1e3:.0f} KB -> {dst}")
    if poor:
        print(f"{len(poor)} whose recording does not seem to say its text (their mouths go by the letters): {poor}")
    if missing:
        print(f"{len(missing)} in the index without a recording: {missing[:10]}")
    if unknown:
        print(f"words spelled out by rule, add them to NAMES if it matters: {sorted(unknown)}")
    if a.dump:
        Path(a.dump).write_text(json.dumps({i: {"text": index[i][2], "fit": round(d[1], 2), "seg": d[0], "keys": d[3]} for i, d in done.items()}))
    if a.check and done:
        report(done)
    return 0


if __name__ == "__main__":
    sys.exit(main())
