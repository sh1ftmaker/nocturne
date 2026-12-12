#!/bin/bash
# prof.mjs in one of the QA slots (the same ones tools/qa.sh uses)
D=/tmp/nk-qa/slots; mkdir -p $D
while :; do
  for i in $(seq 1 ${NK_QA_SLOTS:-4}); do
    exec 9>$D/$i
    if flock -n 9; then timeout ${NK_QA_TIMEOUT:-600} node "$(dirname "$0")/prof.mjs" "$@"; exit $?; fi
  done
  sleep 2
done
