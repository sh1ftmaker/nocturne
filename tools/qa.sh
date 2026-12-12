#!/bin/bash
# tools/qa.mjs in one of NK_QA_SLOTS places (the park needs some 3 GB of memory a tab). Waits for a free one.
# Looks after the test browser: starts it when it does not answer, and closes tabs that killed runs left behind.
D=/tmp/nk-qa/slots; mkdir -p $D; N=${NK_QA_SLOTS:-4}; MINE=http://127.0.0.1:9351
up() { curl -s -m 8 -o /dev/null "$1/json/version"; }
tend() {
  if [ -n "$NK_QA_CDP" ] && ! up "$NK_QA_CDP"; then echo "qa: no browser at $NK_QA_CDP, using the shared one" >&2; unset NK_QA_CDP; fi
  [ -n "$NK_QA_CDP" ] && return
  exec 8>/tmp/nk-qa/chrome.lock; flock 8
  if ! up $MINE && ! { sleep 4; up $MINE; }; then
    echo "qa: starting the test browser" >&2; sbg stop qachrome >/dev/null 2>&1; sleep 1
    sbg start qachrome --mem 14G -- /usr/lib/chromium/chromium --headless=new --use-gl=angle --use-angle=vulkan --enable-features=Vulkan --ignore-gpu-blocklist --enable-gpu --remote-debugging-port=9351 --user-data-dir=/tmp/nk-qa/prof --no-first-run --noerrdialogs --ozone-platform=headless about:blank >/dev/null 8>&- 9>&-
    for k in $(seq 20); do up $MINE && break; sleep 0.5; done
  else # alone? then every other tab is a leftover
    local j n=0; for j in $(seq 1 $N); do [ $j = $1 ] && continue; ( flock -n 7 ) 7>$D/$j && n=$((n + 1)); done
    if [ $n = $((N - 1)) ]; then curl -s $MINE/json/list | grep -B9 '"url": "http' | sed -n 's/.*"id": "\([^"]*\)".*/\1/p' | while read t; do curl -s -o /dev/null $MINE/json/close/$t; done; fi
  fi
  flock -u 8
}
while :; do
  for i in $(seq 1 $N); do
    exec 9>$D/$i
    if flock -n 9; then tend $i; timeout ${NK_QA_TIMEOUT:-900} node --max-old-space-size=1500 "$(dirname "$0")/qa.mjs" "$@"; exit $?; fi
  done
  sleep 2
done
