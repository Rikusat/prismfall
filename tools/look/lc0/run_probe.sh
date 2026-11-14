#!/usr/bin/env bash
# PRISMFALL の静止の框（xgear.LookProbe = 世界を止めて同じ框で状態を順に撮る）。引数 1 = 名前 / 2 = 足す cvar（, 区切り）/ 3 = 秒 / 4 = ready に足す引数（例 --practice）
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/9275d9ef-9828-4311-8e27-9ea194115cc7/scratchpad/lc0"
NAME="$1"; ADD="$2"; SEC="${3:-45}"; MORE="${4:-}"
OUT="$S/$NAME"
rm -f "$S/${NAME}.done"
mkdir -p "$S/${NAME}_stale" && mv /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$S/${NAME}_stale/" 2>/dev/null
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field f2 --map /Game/XGear/Maps/XGear_F2 --skip-content --skip-build --nomenu $MORE \
  --lookdev --kill --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$ADD" > "$S/${NAME}_ready.txt" 2>&1
rc=$?
mkdir -p "$OUT"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$OUT/" 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$OUT/" 2>/dev/null
echo "exit=$rc shots=$(ls "$OUT"/*.png 2>/dev/null | wc -l) $(date +%H:%M:%S)" | tee "$S/${NAME}.done"
