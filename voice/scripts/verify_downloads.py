#!/usr/bin/env python
"""Check every downloaded weight file against the SHA-256 that Hugging Face publishes for it.

  python scripts/verify_downloads.py            # all repos listed in scripts/download.sh
Prints OK / MISSING / MISMATCH per large file; exit code 1 if anything is wrong.
Small text files (not LFS) are compared by size only.
"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

M = Path(__file__).resolve().parent.parent / "models"
REPOS = {
    "speechbrain/spkrec-ecapa-voxceleb": ("ecapa", None),
    "Systran/faster-whisper-large-v3": ("faster-whisper-large-v3", None),
    "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign": ("qwen3-tts-voicedesign", None),
    "Jmica/Drama-3-GGUF": ("drama3-gguf", ["drama-3-backbone-8bit-experts-Q4_K_S.gguf", "LICENSE", "NOTICE"]),
    "PedroMarinhoDev/Drama-3-ComfyUI": ("drama3-comfyui", ["drama3_w4a8experts_bf16.safetensors",
                                                           "drama3_codec.safetensors", "LICENSE"]),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(8 << 20):
            h.update(chunk)
    return h.hexdigest()


bad = 0
for repo, (sub, only) in REPOS.items():
    url = f"https://huggingface.co/api/models/{repo}/tree/main?recursive=true&limit=1000"
    tree = json.load(urllib.request.urlopen(url, timeout=60))
    for f in tree:
        if f["type"] != "file" or (only and f["path"] not in only) or f["path"] == ".gitattributes":
            continue
        p = M / sub / f["path"]
        if not p.exists():
            print(f"MISSING   {sub}/{f['path']}")
            bad += 1
        elif p.stat().st_size != f["size"]:
            print(f"MISMATCH  {sub}/{f['path']} size {p.stat().st_size} != {f['size']}")
            bad += 1
        elif "lfs" in f:
            ok = sha256(p) == f["lfs"]["oid"]
            print(f"{'OK       ' if ok else 'MISMATCH '} {sub}/{f['path']}  {f['size'] / 1e9:.2f} GB  sha256")
            bad += not ok
        else:
            print(f"OK        {sub}/{f['path']}  (size)")
sys.exit(1 if bad else 0)
