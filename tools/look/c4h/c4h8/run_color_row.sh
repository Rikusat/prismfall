#!/usr/bin/env bash
# C-4H 段 8: 機体の発光とチーム色のぶつかり（色見本の列 = xgear.CCColorRow 2・止めた姿）。1 本 = 1 ジョブ・同じランの中で役割を替える
#   状態 = A ASSAULT（対照）/ B1 DEFENDER / B2 SUPPORT / B3 JAMMER / B4 OPERATOR（参考）/ A2 ASSAULT（取り直し）
#   読む = py -3 -X utf8 tools/look/c4h/c4h8/color_row_measure.py <出力 dir>
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="$1"
mkdir -p "$out"
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --skip-pull \
  --lookdev-sec 200 --shots 1 --force-attack 0 \
  --exec-extra "xgear.CCHud 0, xgear.CCColorRow 2, xgear.CCFrameABSettle 4, xgear.CCFrameExtra cr/aerial/-6/-184/3/0/-8/70, xgear.CCFrameOnly cr, xgear.CCFrameABCmdA xgear.CCColorRowRole 0, xgear.CCFrameABCmdB xgear.CCColorRowRole 1||xgear.CCColorRowRole 2||xgear.CCColorRowRole 4||xgear.CCColorRowRole 3, xgear.CCRig 8" > /dev/null 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$out"/ 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$out"/XGear5.log
echo "rc=$rc 枚 $(ls "$out"/frame_*.png 2>/dev/null | wc -l) → $out $(date +%H:%M)"
