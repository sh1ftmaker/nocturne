#!/bin/sh
# Export the park, bake its light, pack it for the web. Needs Embree 4 in $EMBREE (default ../third/embree), the server (serve.mjs) and a browser on $NK_CDP.
set -e; cd "$(dirname "$0")/../.."; EMBREE=${EMBREE:-$PWD/../third/embree}
[ "$1" = nopark ] || node tools/afterglow/export.mjs
[ build/afterglow/bake -nt tools/afterglow/bake.cpp ] || g++ -O3 -march=native -std=c++17 -I"$EMBREE/include" tools/afterglow/bake.cpp -o build/afterglow/bake -L"$EMBREE/lib64" -lembree4 -ltbb -Wl,-rpath,"$EMBREE/lib64" -pthread
build/afterglow/bake build/afterglow 2 2048 1 4; build/afterglow/bake build/afterglow 1 768 0 6; node tools/afterglow/pack.mjs
