# Texture library generators

Output: `web/assets/tex/<stem>_a.webp`, `<stem>_n.webp`, `manifest.json` (format: `docs/materials/AUTHORING.md`,
"Texture slots"). Contact sheets: `docs/materials/textures.jpg` (albedo 3x3) and `textures_lit.jpg` (tinted, lit).

    uv venv /path/venv && uv pip install -p /path/venv/bin/python numpy scipy pillow
    /path/venv/bin/python tools/tex/build.py                    # everything, about 15 s on 8 cores
    /path/venv/bin/python tools/tex/build.py cobble --check /tmp/chk   # one set + a 4x4 tiled seam sheet
    python3 tools/tex/gen_sources.py codex cobble               # repaint a source (agy | codex), then rebuild

* `prompts.json`: the prompts (texture description only; nothing about the project is sent).
* `src/`: the source paintings in use (`<name>.<engine>.<ext>`); which one a set uses is in `SETS` in `build.py`.
* `texlib.py`: periodic noise and patterns, light flattening, minimum-error seam cut at the best period per
  axis (cross-fade along the grain for wood), normal / roughness derivation.
* `sets` = the slots the runtime asks for (painted sources). `extras` = deterministic procedural sets for the
  coursed families the shader draws itself; listed under `extras` in the manifest so the runtime does not load them.
