#!/usr/bin/env bash
# Downloads the freely available motion datasets into data/datasets/. Restart-safe (curl -C -).
set -uo pipefail
PHYS="$(cd "$(dirname "$0")/.." && pwd)"
D="$PHYS/data/datasets"; mkdir -p "$D"/{lafan1,100style,cmu_bvh,unitree_lafan1}
cd "$D"
echo "== LaFAN1 (CC BY-NC-ND 4.0)"
curl -L -C - --retry 5 -sS -o lafan1/lafan1.zip https://github.com/ubisoft/ubisoft-laforge-animation-dataset/raw/master/lafan1/lafan1.zip
curl -L -sS -o lafan1/LICENSE.md https://raw.githubusercontent.com/ubisoft/ubisoft-laforge-animation-dataset/master/license.txt
(cd lafan1 && [ -d bvh ] || (mkdir -p bvh && unzip -q -o lafan1.zip -d bvh))
echo "== 100STYLE (CC BY 4.0)"
curl -L -C - --retry 5 -sS -o 100style/100STYLE.zip https://zenodo.org/api/records/8127870/files/100STYLE.zip/content
(cd 100style && [ -d bvh ] || (mkdir -p bvh && unzip -q -o 100STYLE.zip -d bvh))
echo "== CMU mocap, BVH conversion (una-dinosauria/cmu-mocap; CMU: free for any use)"
[ -d cmu_bvh/cmu-mocap/.git ] || git clone -q --depth 1 https://github.com/una-dinosauria/cmu-mocap cmu_bvh/cmu-mocap
echo "== Unitree LAFAN1 retargeting (HF unitreerobotics/LAFAN1_Retargeting_Dataset), G1 csv only"
curl -s https://huggingface.co/api/datasets/unitreerobotics/LAFAN1_Retargeting_Dataset > unitree_lafan1/api.json
du -sh "$D"/*
echo DONE
