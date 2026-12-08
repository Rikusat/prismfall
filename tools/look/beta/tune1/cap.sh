#!/usr/bin/env bash
# 段 2: 撮る場面（台本 40〜52）を 1 本だけ回して、枚を C:/xgear_tools/tune1/cap/<名前>/ へ写す（1 本 = 1 ジョブ）
#   引数 1 = 名前 / 2 = 台本の番号 / 3 = 人の役（0〜4）/ 4 = 撮る時刻（試合の秒・; 区切り）/ 5 = 足す命令（例 "xgear.CCFxTune 0"・空でもよい）
#   撮る時刻は 試合の秒 + 11.4（起動から試合の始まりまで = 測った値）で xgear.ShotSec へ渡す
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; TEST="$2"; ROLE="$3"; TS="$4"; EX="$5"
SH=$(py -3 -c "import sys; print(';'.join('%.2f' % (float(x) + 11.4) for x in sys.argv[1].split(';')))" "$TS")
LAST=$(py -3 -c "import sys; print(int(max(float(x) for x in sys.argv[1].split(';')) + 11.4 + 3))" "$TS")
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/shot_*.png
SHOTS="$SH" bash tools/look/cc_final/run_meas.sh "cap_$N" "$LAST" "xgear.CCMatch 1, xgear.CCRuleTest $TEST, xgear.CCPreSec 4, xgear.CCRole $ROLE${EX:+, $EX}" > /dev/null 2>&1
O="/c/xgear_tools/tune1/cap/$N"; rm -rf "$O"; mkdir -p "$O"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/shot_*.png "$O/" 2>/dev/null
grep -a "台本 $TEST\|CC-TUNEFX" "/c/xgear_tools/meas/cap_$N.log" | cut -c60-400 > "$O/_log.txt"
echo "枚 $(ls "$O"/*.png 2>/dev/null | wc -l)" >> "$O/_log.txt"
