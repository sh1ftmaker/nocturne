#!/bin/bash
# like tools/qa.sh, for tools/polish/qa_variants.mjs: pictures of one place with parts of the scene switched off
D=/tmp/nk-qa/slots; mkdir -p $D
while :; do
  for i in $(seq 1 ${NK_QA_SLOTS:-4}); do
    exec 9>$D/$i
    if flock -n 9; then timeout ${NK_QA_TIMEOUT:-900} node --max-old-space-size=1500 "$(dirname "$0")/qa_variants.mjs" variants "$@"; exit $?; fi
  done
  sleep 2
done
