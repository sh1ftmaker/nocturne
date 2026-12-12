#!/usr/bin/env python
"""Render K takes of every spoken line with Drama 3 (audio.cpp server), in each character's chosen voice.

  python render_lines.py --collect                  # only rebuild lines.json from the game data (no GPU)
  python render_lines.py --only witch --limit 10    # smoke test
  python render_lines.py                            # everything, resumable
  python render_lines.py --source dialogue --source dates
  python render_lines.py --ids knight_hello,pa_07 --takes 5 --redo

Output: takes/<character>/<id>__t<k>.wav and one JSON line per take in takes/manifest.jsonl.
The id is the game's own line key (see voicelib.py for the mapping per data file), so
out/<character>/<id>.m4a maps straight back to web/data/*.json.
Resumable: a take whose WAV exists is skipped. Seeds are fixed per (line, take): seed_base + take index
+ a hash of the id, so a re-run reproduces the same take under the same offload profile.

UNTESTED on the GPU. Tested: --collect, --dry-run, and the request path against a server with no weights.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import zlib

from voicelib import CONFIG, VOICE, drama_prompt, load_lines, write_lines_json

TAKES = VOICE / "takes"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--collect", action="store_true", help="rebuild lines.json (keeps directions.json) and exit")
    ap.add_argument("--only", action="append", help="character id (repeatable)")
    ap.add_argument("--source", action="append", choices=["dialogue", "dates", "wanderer", "moments", "vrm"])
    ap.add_argument("--ids", help="comma-separated line ids")
    ap.add_argument("--limit", type=int, help="stop after this many lines")
    ap.add_argument("--takes", type=int, default=CONFIG["render"]["takes_per_line"])
    ap.add_argument("--redo", action="store_true", help="re-render even if the take exists")
    ap.add_argument("--no-direction", action="store_true", help="send the bare text without the bracketed direction")
    ap.add_argument("--profile", help="offload profile name from config.json (default: chosen by free VRAM)")
    ap.add_argument("--backend", default="cuda", choices=["cuda", "cpu"])
    ap.add_argument("--dry-run", action="store_true", help="print the plan and the first prompts, start nothing")
    a = ap.parse_args()

    if a.collect:
        ls = write_lines_json()
        print(f"{len(ls)} lines written to lines.json, {sum(1 for l in ls if l['direction'])} with a direction")
        return 0

    chars = json.loads((VOICE / "characters.json").read_text())
    lines = load_lines()
    ids = set(a.ids.split(",")) if a.ids else None
    sel = [l for l in lines
           if (not a.only or l["character"] in a.only)
           and (not a.source or l["source"] in a.source)
           and (ids is None or l["id"] in ids)]
    if a.limit:
        sel = sel[:a.limit]

    jobs, missing_ref = [], set()
    for l in sel:
        ref = (chars.get(l["character"]) or {}).get("chosen_ref")
        if not ref or not (VOICE / ref["wav"]).exists():
            missing_ref.add(l["character"])
            continue
        for k in range(a.takes):
            wav = TAKES / l["character"] / f"{l['id']}__t{k}.wav"
            if wav.exists() and not a.redo:
                continue
            jobs.append((l, k, wav, ref))
    secs = sum(len(l["text"]) / 14.0 for l, *_ in jobs)
    print(f"{len(sel)} lines selected, {len(jobs)} takes to render (about {secs / 60:.0f} min of speech)")
    if missing_ref:
        print("no chosen reference yet for: " + ", ".join(sorted(missing_ref)) + "  (python choose_ref.py ...); skipped")
    if a.dry_run or not jobs:
        for l, k, wav, ref in jobs[:5]:
            print(f"  {wav.relative_to(VOICE)}  <-  {drama_prompt(l)}")
        return 0

    import drama3
    prof = drama3.preflight(a.profile, a.backend)
    manifest = TAKES / "manifest.jsonl"
    TAKES.mkdir(exist_ok=True)
    t0, done, audio_s, fails = time.time(), 0, 0.0, 0
    with drama3.Server(prof, a.backend), open(manifest, "a") as mf:
        for l, k, wav, ref in jobs:
            prompt = l["text"] if a.no_direction else drama_prompt(l)
            seed = CONFIG["render"]["seed_base"] + k + (zlib.crc32(l["id"].encode()) % 100000) * 10
            wav.parent.mkdir(parents=True, exist_ok=True)
            t1 = time.time()
            try:
                data = drama3.synth(prompt, VOICE / ref["wav"], ref["text"], seed, drama3.max_tokens_for(len(l["text"])))
            except Exception as e:  # keep going: one bad take must not stop a night's render
                fails += 1
                print(f"FAIL {l['id']} t{k}: {e}", flush=True)
                if fails >= 20 and done == 0:
                    raise SystemExit("20 failures and no success: stopping. See logs/drama3-server.log")
                continue
            tmp = wav.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.rename(wav)
            dur = max(0.0, (len(data) - 44) / (2 * CONFIG["drama3"]["sample_rate"]))  # 16-bit mono estimate
            done += 1
            audio_s += dur
            mf.write(json.dumps({"id": l["id"], "character": l["character"], "take": k, "seed": seed,
                                 "wav": str(wav.relative_to(VOICE)), "prompt": prompt, "ref": ref["wav"],
                                 "profile": prof["name"], "gen_seconds": round(time.time() - t1, 2)}) + "\n")
            mf.flush()
            if done % 10 == 0 or done == 1:
                el = time.time() - t0
                print(f"{done}/{len(jobs)} takes, {el / done:.1f} s per take, about {audio_s / el:.2f}x real time, "
                      f"ETA {(len(jobs) - done) * el / done / 3600:.1f} h", flush=True)
    print(f"finished: {done} takes, {fails} failures, {(time.time() - t0) / 3600:.2f} h")
    return 0 if fails == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
