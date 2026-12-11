#!/usr/bin/env python3
"""Generate one image with the Codex CLI's image tool (ChatGPT image model) and save it in the project.

Usage: gen_image_codex.py OUT_PATH PROMPT [--ref IMG ...]
"""
import argparse, glob, os, shutil, subprocess, sys, time

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("prompt")
ap.add_argument("--ref", action="append", default=[])
a = ap.parse_args()
out = os.path.abspath(a.out)
work = os.path.splitext(out)[0] + "_codexwork"
os.makedirs(work, exist_ok=True)
t0 = time.time()
head = ("Use your image generation tool to create ONE image, then copy the generated file into the current "
        "directory as result.png. Do not draw it with code. Do nothing else. ")
if a.ref:
    head += f"The {len(a.ref)} attached image(s) are references, described in the brief. "
cmd = ["codex", "exec", "--skip-git-repo-check", "-s", "workspace-write", "-C", work]
for r in a.ref:
    cmd += ["-i", os.path.abspath(r)]
cmd += ["--", head + "Brief: " + a.prompt]
res = subprocess.run(cmd, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
found = [p for p in glob.glob(os.path.join(work, "*")) if p.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
if not found:  # the tool saved it under ~/.codex and the copy did not happen
    cand = [p for p in glob.glob(os.path.expanduser("~/.codex/**/*.png"), recursive=True) if os.path.getmtime(p) > t0]
    found = sorted(cand, key=os.path.getmtime)[-1:]
if not found:
    print("NO IMAGE for", out, "\n", (res.stdout + res.stderr)[-1200:], file=sys.stderr)
    sys.exit(1)
src = max(found, key=os.path.getmtime)
final = os.path.splitext(out)[0] + os.path.splitext(src)[1].lower()
shutil.copy(src, final)
shutil.rmtree(work, ignore_errors=True)
print("OK", final)
