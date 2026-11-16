#!/usr/bin/env bash
# C-4H 1 本 = 1 ジョブ: ready をそのままの引数で走らせ、枚とログを <名前>/ へ控える。引数 1 = 名前 / 残り = ready の引数
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="${C4H_SCRATCH:-/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/563bd7d6-de5a-47b2-bbe2-540a9655bac0/scratchpad/c4h}"
NAME="$1"; shift
mkdir -p "$S/${NAME}_stale" && mv /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$S/${NAME}_stale/" 2>/dev/null
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py "$@" > "$S/${NAME}_ready.txt" 2>&1
rc=$?
mkdir -p "$S/$NAME"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$S/$NAME/" 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$S/$NAME/" 2>/dev/null
echo "exit=$rc shots=$(ls "$S/$NAME"/*.png 2>/dev/null | wc -l) $(date +%H:%M:%S)"
