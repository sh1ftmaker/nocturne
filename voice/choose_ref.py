#!/usr/bin/env python
"""Record the chosen reference clip for a character in characters.json.

  python choose_ref.py witch witch_03          # a candidate from refs/candidates/
  python choose_ref.py --list                  # what is chosen so far

The clip is copied to refs/chosen/<character>.wav with its transcript beside it, so later re-runs of
design_voices.py cannot change a voice that lines were already rendered with.
"""
import json
import shutil
import sys

from voicelib import VOICE

path = VOICE / "characters.json"
chars = json.loads(path.read_text())
if len(sys.argv) == 2 and sys.argv[1] == "--list":
    for k, v in chars.items():
        if not k.startswith("_"):
            print(f"{k:10s} {v.get('chosen_ref')}")
    sys.exit(0)
if len(sys.argv) != 3:
    sys.exit(__doc__)
cid, stem = sys.argv[1], sys.argv[2]
src = VOICE / "refs" / "candidates" / cid / f"{stem}.wav"
if cid not in chars or not src.exists():
    sys.exit(f"unknown character or missing clip: {src}")
dst = VOICE / "refs" / "chosen" / f"{cid}.wav"
dst.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(src, dst)
text = src.with_suffix(".txt").read_text().strip()
dst.with_suffix(".txt").write_text(text + "\n")
chars[cid]["chosen_ref"] = {"wav": str(dst.relative_to(VOICE)), "text": text, "from": stem}
path.write_text(json.dumps(chars, indent=2, ensure_ascii=False) + "\n")
print(f"{cid}: {dst.relative_to(VOICE)}  \"{text[:60]}...\"")
