#!/bin/bash
# run a command in one of the QA slots (the ones tools/qa.sh uses): tools/speed/slot.sh node tools/speed/budget.mjs ...
D=/tmp/nk-qa/slots; mkdir -p $D
while :; do
  for i in $(seq 1 ${NK_QA_SLOTS:-4}); do
    exec 9>$D/$i
    if flock -n 9; then timeout ${NK_QA_TIMEOUT:-900} "$@"; exit $?; fi
  done
  sleep 2
done
