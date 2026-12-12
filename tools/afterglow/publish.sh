#!/bin/bash
# Put this branch on the site as /afterglow/, next to the park and without touching it: only src, the baked light and an
# index.html with <base href="../"> go up; models, pictures, sounds and libraries are the park's own.
#   tools/afterglow/publish.sh stage <dir>   build the folder only        tools/afterglow/publish.sh push   commit and push
set -euo pipefail; cd "$(dirname "$0")/../.."; mode=$1; out=${2:-$PWD/build/afterglow/site}
rm -rf "$out/afterglow"; mkdir -p "$out/afterglow/data"; cp -r web/src "$out/afterglow/src"; cp -r web/data/light "$out/afterglow/data/light"
# paths written from a module's own place have one folder more to climb (all but the baked light's)
grep -rlE "'\.\./\.\./(vendor/|data/|assets/|')" "$out/afterglow/src" | grep -v light/baked.js | xargs sed -i -E "s#'\.\./\.\./(vendor/|data/|assets/|')#'../../../\1#g"
python3 - "$out/afterglow/index.html" <<'P'
import sys
s = open('web/index.html').read()
for a, b in [('<meta charset="utf-8">', '<meta charset="utf-8">\n  <base href="../">'), ('src="src/main.js"', 'src="afterglow/src/main.js"'), ('<title>NOCTURNE', '<title>AFTERGLOW · NOCTURNE')]:
    assert s.count(a) == 1, a; s = s.replace(a, b)
open(sys.argv[1], 'w').write(s)
P
du -sh "$out/afterglow"; [ "$mode" = push ] || exit 0
for try in 1 2 3; do
  git fetch -q origin gh-pages; tip=$(git rev-parse origin/gh-pages); export GIT_INDEX_FILE=$(mktemp -u)
  git read-tree "$tip"; git rm -rq --cached --ignore-unmatch afterglow; (cd "$out" && GIT_DIR=$(cd "$OLDPWD" && git rev-parse --absolute-git-dir) GIT_WORK_TREE="$out" git add -f afterglow)
  tree=$(git write-tree); rm -f "$GIT_INDEX_FILE"; unset GIT_INDEX_FILE
  [ -z "$(git diff --name-only "$tip" "$tree" | grep -v '^afterglow/' || true)" ] || { echo "would touch the park itself: stopped"; exit 1; }
  c=$(git commit-tree "$tree" -p "$tip" -m "Afterglow: $(git log -1 --format=%s) ($(git rev-parse --short HEAD))" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
  git push origin "$c:refs/heads/gh-pages" && exit 0; sleep 2
done; exit 1
