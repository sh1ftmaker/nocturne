#!/bin/bash
# tools/qa/pw.sh <land|all> [n] [frames] [run] [first]  -> /tmp/nk-qa/player-camera/pw_<land>.json
cd "$(dirname "$0")/../.." || exit 1
land=$1; n=${2:-12}; fr=${3:-150}; run=${4:-false}; first=${5:-false}
f=/tmp/nk-qa/player-camera/pw_run_$$.js
l=null; [ "$land" != all ] && l="\"$land\""
echo "window.__PW={land:$l,n:$n,frames:$fr,run:$run,first:$first};" > $f
cat tools/qa/player_walk.js >> $f
NK_QA_CDP=${NK_QA_CDP:-http://127.0.0.1:9361} tools/qa.sh eval $f --out /tmp/nk-qa/player-camera ${OVER:+--over $OVER} > /tmp/nk-qa/player-camera/${TAG:-pw}_${land}_${run}_${first}.json
rm $f
