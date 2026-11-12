#!/usr/bin/env bash
# L-B 段 3 の前半: PRISMFALL（F-2）の前後を同じランで（xgear.LBSeq 0:-1・3 秒ごとに交互・撮影は各段の中ほど）。引数 1 = 名前 / 2 = ready に足す引数（例 "--skip-content --skip-build"）
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/9275d9ef-9828-4311-8e27-9ea194115cc7/scratchpad/lb3"
NAME="${1:-pf1}"; MORE="${2:-}"
OUT="$S/$NAME"
rm -f "$S/${NAME}.done"
SHOTS=""
for k in $(seq 0 15); do SHOTS="$SHOTS;$(py -3 -c "print(21.5+3*$k)")"; done
SHOTS="${SHOTS#;}"
EXTRA="xgear.LBSeq 0:-1, xgear.LBSeqSec 3, xgear.LBSeqStart 20"
mkdir -p "$S/${NAME}_stale" && mv /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$S/${NAME}_stale/" 2>/dev/null
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field f2 --map /Game/XGear/Maps/XGear_F2 $MORE --nomenu \
  --lookdev --kill --lookdev-sec 80 --shots "$SHOTS" --force-attack 0 --exec-extra "$EXTRA" > "$S/${NAME}_ready.txt" 2>&1
rc=$?
mkdir -p "$OUT"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$OUT/" 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$OUT/" 2>/dev/null
echo "exit=$rc shots=$(ls "$OUT"/*.png 2>/dev/null | wc -l) $(date +%H:%M:%S)" | tee "$S/${NAME}.done"
