#!/usr/bin/env python
"""Copy the mastered lines into the game: out/<character>/<id>.m4a -> web/assets/audio/voice/<character>/<id>.m4a
and write web/assets/audio/voice/index.json: { id: [character, seconds, text] }.

The game finds a line by its exact text (web/src/talk/voices.js), so a line whose text in web/data has changed
since it was rendered is left out here and stays silent in the game until it is rendered again.

  python export_web.py                 # into ../web (this checkout)
  python export_web.py --web /path/to/web
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from voicelib import REPO, VOICE, collect_lines

OUT = VOICE / "out"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--web", default=str(REPO / "web"))
    a = ap.parse_args()
    dst = Path(a.web) / "assets" / "audio" / "voice"
    index = json.loads((OUT / "index.json").read_text())
    current = {l["id"]: l for l in collect_lines()}
    rendered = {l["id"]: l["text"] for l in json.loads((VOICE / "lines.json").read_text())}
    if dst.exists():
        shutil.rmtree(dst)
    out, stale, total = {}, [], 0
    for id_, e in sorted(index.items()):
        line = current.get(id_)
        if not line or line["text"] != rendered.get(id_):
            stale.append(id_)
            continue
        src = OUT / e["file"]
        (dst / e["character"]).mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst / e["character"] / src.name)
        total += src.stat().st_size
        out[id_] = [e["character"], e["seconds"], line["text"]]
    (dst / "index.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n")
    print(f"{len(out)} lines, {total / 1e6:.1f} MB of audio -> {dst}")
    if stale:
        print(f"{len(stale)} left out because the game text changed since rendering: {', '.join(stale[:10])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
