#!/usr/bin/env bash
# Resumable weight download for the voice pipeline. Run through sbg:
#   sbg start voice-dl -- bash voice/scripts/download.sh
# Re-running is safe: `hf download` skips files that are complete and resumes partial ones.
# One repo at a time, at most 8 parallel connections.
set -u
V="$(cd "$(dirname "$0")/.." && pwd)"
HF="$V/env/bin/hf"
export HF_HOME="$V/cache/hf"
CONN="${VOICE_DL_CONN:-8}"   # total parallel connections for this unit
export HF_XET_NUM_CONCURRENT_RANGE_GETS="$CONN"
export HF_HUB_DISABLE_TELEMETRY=1
LOG="$V/logs/download.log"
mkdir -p "$V/logs" "$V/models"
fail=0

get() { # get <repo> <local-dir> [files...]
  local repo="$1" dir="$2"; shift 2
  echo "[$(date -Is)] START $repo $* -> $dir" | tee -a "$LOG"
  local n
  for n in 1 2 3 4 5; do
    if nice -n 10 ionice -c 3 "$HF" download "$repo" "$@" --local-dir "$dir" --max-workers "$CONN" >>"$LOG" 2>&1; then
      echo "[$(date -Is)] DONE  $repo $*" | tee -a "$LOG"; return 0
    fi
    echo "[$(date -Is)] RETRY $n $repo" | tee -a "$LOG"; sleep $((n * 20))
  done
  echo "[$(date -Is)] FAIL  $repo $*" | tee -a "$LOG"; fail=1
}

M="$V/models"
# small things first so the CPU-side checks can start early
get speechbrain/spkrec-ecapa-voxceleb        "$M/ecapa"
get Systran/faster-whisper-large-v3          "$M/faster-whisper-large-v3"
get Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign     "$M/qwen3-tts-voicedesign"
# Drama 3 for a 24 GB card: one self-contained GGUF (backbone Q8_0, routed experts Q4_K,
# FP16 audio tower + codec, tokenizer and config embedded) for audio.cpp
get Jmica/Drama-3-GGUF                       "$M/drama3-gguf" \
    drama-3-backbone-8bit-experts-Q4_K_S.gguf LICENSE NOTICE README.md
# plan B (ComfyUI-Drama3 node pack): W4A8 experts + codec, the only build with published 4090 numbers
get PedroMarinhoDev/Drama-3-ComfyUI          "$M/drama3-comfyui" \
    drama3_w4a8experts_bf16.safetensors drama3_codec.safetensors LICENSE README.md

echo "[$(date -Is)] ALL FINISHED fail=$fail" | tee -a "$LOG"
exit $fail
