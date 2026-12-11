#!/bin/bash
# tools/qa.mjs in one of NK_QA_SLOTS places (the park needs some 3 GB of memory a tab). Waits for a free one.
D=/tmp/nk-qa/slots; mkdir -p $D
while :; do
  for i in $(seq 1 ${NK_QA_SLOTS:-4}); do
    exec 9>$D/$i
    if flock -n 9; then timeout ${NK_QA_TIMEOUT:-900} node --max-old-space-size=1500 "$(dirname "$0")/qa.mjs" "$@"; exit $?; fi
  done
  sleep 2
done
