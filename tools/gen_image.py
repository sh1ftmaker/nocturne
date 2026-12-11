#!/usr/bin/env python3
"""Generate one image with the agy CLI (Gemini image model) and copy it into the project.

Usage: gen_image.py OUT_PATH PROMPT [--ref IMG ...]
agy runs headless without shell permissions, so it only generates and reports the
file path; this script does the copy.
"""
import argparse, os, re, shutil, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("prompt")
ap.add_argument("--ref", action="append", default=[])
a = ap.parse_args()

out = os.path.abspath(a.out)
refs = [os.path.abspath(r) for r in a.ref]
head = ("Generate ONE image with your image generation tool (newest Gemini image model, "
        "Nano Banana). Do not run any shell command and do not copy or move files; just reply "
        "with the absolute path of the generated image file. ")
if refs:
    head += "Use these reference image files: " + ", ".join(f"'{r}'" for r in refs) + ". "

cmd = ["agy", "-p", head + "Image: " + a.prompt, "--print-timeout", "8m"]
for d in sorted({os.path.dirname(r) for r in refs}):
    cmd += ["--add-dir", d]
res = subprocess.run(cmd, capture_output=True, text=True, timeout=540)
text = res.stdout + res.stderr
paths = [p for p in re.findall(r"(/(?:Users|home)/[^\s\]\)`'\"]+\.(?:png|jpe?g|webp))", text)
         if "/.gemini/" in p and os.path.exists(p)]
if not paths:
    print("NO IMAGE for", out, "\n", text[-800:], file=sys.stderr)
    sys.exit(1)
src = paths[-1]
os.makedirs(os.path.dirname(out), exist_ok=True)
final = os.path.splitext(out)[0] + os.path.splitext(src)[1].lower()
shutil.copy(src, final)
print("OK", final)
