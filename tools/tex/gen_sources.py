#!/usr/bin/env python3
"""Generate the organic source paintings for the texture library with an image model.

    tools/tex/gen_sources.py [agy|codex] [NAME ...]

Prompts: tools/tex/prompts.json. Output: tools/tex/src/<name>.<engine>.<ext> (raw, not yet tileable;
tools/tex/build.py makes them seamless). Only the texture description is sent to the model.
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "prompts.json")))
engine = sys.argv[1] if len(sys.argv) > 1 else "agy"
names = sys.argv[2:] or list(P["sources"])
tool = os.path.join(HERE, "..", {"agy": "gen_image.py", "codex": "gen_image_codex.py"}[engine])
# run from a neutral directory so the CLIs see no project files
cwd = os.environ.get("TEX_GEN_CWD", "/tmp")


def run(n):
    out = os.path.join(HERE, "src", f"{n}.{engine}.png")
    r = subprocess.run([sys.executable, tool, out, P["sources"][n] + " " + P["suffix"]],
                       capture_output=True, text=True, cwd=cwd)
    return n, (r.stdout + r.stderr).strip()[-300:]


with ThreadPoolExecutor(4) as ex:
    for n, msg in ex.map(run, names):
        print(n, "->", msg, flush=True)
