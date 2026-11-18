#!/usr/bin/env bash
# C-4H 段 7: 新しい口の証人のラン（1 本 = 1 ジョブ）= レリックを既定で置かない・中州の状態の色の見本（xgear.CCIsleState）・樹の段（xgear.CCSubTree）
#   状態 = WARM（A = 既定 = 中立・レリックなし）,ST3（SW 青・NW 赤）,ST1（両方青）,ST2（両方赤）,RELIC1（前の見え = レリック・中立）（A2 = A の取り直し）
#   框 = isw / inw（外環の SW・NW の角から中州へ・機体の目の高さより少し上）+ top（真上の全体図）
#   引数: 出力 dir・（任意）追加の状態の組（樹が入った後 = "xgear.CCSubTree 1||xgear.CCSubTree 2||xgear.CCSubTree 3" など）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="$1"; more="$2"
FR="isw/aerial/-152.0/-152.0/6.0/62.5/-6/60~inw/aerial/-152.0/152.0/6.0/-62.5/-6/60"
A="xgear.CCIsleState 0|xgear.CCRelic 0|xgear.CCSubTree -1"
B="xgear.CCIsleState 3||xgear.CCIsleState 1||xgear.CCIsleState 2||xgear.CCIsleState 0|xgear.CCRelic 2"
if [ -n "$more" ]; then B="$B||xgear.CCRelic 0|$more"; fi
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --skip-pull \
  --lookdev-sec 300 --shots 1 --force-attack 0 \
  --exec-extra "xgear.CCHud 0, xgear.CCFrameABSettle 3, xgear.CCFrameExtra $FR, xgear.CCFrameOnly isw:inw:top, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8" > /dev/null 2>&1
rc=$?
mkdir -p "$out"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$out"/ 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$out"/XGear5.log
echo "rc=$rc 枚 $(ls "$out"/frame_*.png 2>/dev/null | wc -l) → $out $(date +%H:%M)"
