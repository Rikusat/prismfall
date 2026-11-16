#!/usr/bin/env bash
# C-4H 測定の行列の 1 本（1 本 = 1 ジョブ）。引数: 種類（a9 | r5 | s10 | s13 | e12 | r3）・組（0〜3）・ブースト（0 | 1）[・追加の ExecCmds]
#   a9 = 盤面 A の全段 / r5 = 盤面 B の経路の到達 / s10・s13 = 盤面 B の坂の周回 1・2 回目 / e12 = 盤面 B の縁
set -u
D="/c/Users/佐藤　陸/prismfall/prismfall"; cd "$D" || exit 9
K="$1"; R="$2"; B="${3:-0}"; X="${4:-}"
S="${C4H_SCRATCH:-/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/563bd7d6-de5a-47b2-bbe2-540a9655bac0/scratchpad/c4h}"
N="m_${K}_r${R}_b${B}"
KIT="--map /Game/XGear/Maps/XGear_CCK_HaloB"
EX="xgear.CCHud 0, xgear.CCRide $R, xgear.CCRigBoost $B"
[ -n "$X" ] && EX="$EX, $X"
case "$K" in
  a9)  ARGS="--field cc"; SEC=470; EX="$EX, xgear.CCRig 9" ;;
  r5)  ARGS="--field cc $KIT"; SEC=$([ "$R" = "0" ] && echo 480 || echo 420); EX="$EX, xgear.CCRig 5" ;;
  s10) ARGS="--field cc $KIT"; SEC=225; EX="$EX, xgear.CCRig 10" ;;
  s13) ARGS="--field cc $KIT"; SEC=230; EX="$EX, xgear.CCRig 13" ;;
  c15) ARGS="--field cc $KIT"; SEC=125; EX="$EX, xgear.CCRig 15" ;;
  e12) ARGS="--field cc $KIT"; SEC=50; EX="$EX, xgear.CCBoostInf $B, xgear.CCRig 12" ;;
  *) echo "kind?"; exit 2 ;;
esac
bash tools/look/c4h/job.sh "$N" $ARGS --skip-content --skip-build --lookdev --kill --lookdev-sec $SEC --shots 2 --force-attack 0 --exec-extra "$EX"
py -3 -X utf8 tools/look/c4h/rig_sum.py "$S/$N/XGear5.log" > "$S/$N.sum.txt" 2>&1
echo "sum -> $N.sum.txt"
