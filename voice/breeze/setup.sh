#!/usr/bin/env bash
# Breeze TTS 2 (BreezeBlue; weights and what they render: research and non-commercial use only) in an environment of its own.
set -e
cd "$(dirname "$0")"
[ -d src ] || git clone --depth 1 https://github.com/breezeblue-ai/breeze-tts.git src
[ -d env ] || { command -v uv >/dev/null && uv venv --python 3.12 env || ../env/bin/python -m venv env; }
PIP="env/bin/python -m pip"; command -v uv >/dev/null && PIP="uv pip"
export VIRTUAL_ENV="$PWD/env"
$PIP install torch==2.9.1 torchaudio==2.9.1 --index-url https://download.pytorch.org/whl/cu128
grep -v "^torch\|pytest\|ruff" src/requirements.txt > req.txt
$PIP install -r req.txt
env/bin/python - <<'P'
from huggingface_hub import snapshot_download
print(snapshot_download("BreezeBlue/Breeze-TTS-2", local_dir="../models/breeze-tts-2"))
P
echo SETUP-DONE
