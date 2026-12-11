#!/usr/bin/env python3
"""Bird's-eye maps of the park and each land from tools/map_prompts.json, with either image engine.

    tools/gen_maps.py ENGINE AREA [AREA ...] [--style IMG]     ENGINE: agy (Nano Banana) | codex (ChatGPT image)
AREA: park, hub, court, hexwood, circuit, lagoon, revue. Output: docs/maps/<engine>/<area>.<ext>
--style IMG: a finished image whose painting style, palette and lighting the result must match (the park map).
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = json.load(open(os.path.join(ROOT, "tools", "map_prompts.json")))
args = sys.argv[1:]
style = None
if "--style" in args:
    i = args.index("--style")
    style = args[i + 1]
    del args[i:i + 2]
engine, areas = args[0], args[1:]
tool = {"agy": "gen_image.py", "codex": "gen_image_codex.py"}[engine]


def run(area):
    subject = P["park"] if area == "park" else P["lands"][area]
    prompt = f"{subject} {P['view']} {P['quality']}"
    refs = [os.path.join(ROOT, "docs", "maps", "plan", f"{area}_clean.png")]
    if style:
        prompt += (" The second reference image is the finished map of the whole park: this picture is a closer, "
                   "far more detailed view of one district of that same map: match its painting style, palette, "
                   "lighting and the look of this district in it.")
        refs.append(style)
    out = os.path.join(ROOT, "docs", "maps", engine, area + ".png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd = ["python3", os.path.join(ROOT, "tools", tool), out, prompt]
    for r in refs:
        cmd += ["--ref", r]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return area, (r.stdout + r.stderr).strip()[-300:]


with ThreadPoolExecutor(6) as ex:
    for area, msg in ex.map(run, areas):
        print(area, "->", msg, flush=True)
