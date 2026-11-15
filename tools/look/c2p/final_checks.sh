#!/usr/bin/env bash
# C-2P stage 1: one-job checks on the final build (run one at a time). arg 1 = which
#   sight   : sight signatures (eye 1.5 / 0.6, walls on / off, bridge up / down) + shade grid (bridge up / down)
#   edge    : edge response rig (xgear.CCRig 12)
#   fall    : movable bridge falling (mid-fall shot at 2.5 s of 5 s, then end pose)
#   raise   : movable bridge rising (mid-rise shot, then end pose)
#   prac    : enter the practice room through the shell (TITLE -> PRACTICE -> stage list -> board B) and take shots with the HUD
set -u
D="$(cd "$(dirname "$0")" && pwd)"
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/9275d9ef-9828-4311-8e27-9ea194115cc7/scratchpad/c2p"
case "$1" in
  sight)
    AX='xgear.CCSightEyeM 1.5|xgear.CCSight 1|xgear.CCShade 1' BR=-1 bash "$D/cap_ext.sh" inst3 480 "top" "xgear.CCSightEyeM 0.6|xgear.CCSight 2||xgear.CCKitAsset 8385271|xgear.CCSightEyeM 0.6|xgear.CCSight 3||xgear.CCKitAsset 8385271|xgear.CCSightEyeM 1.5|xgear.CCSight 4||xgear.CCBridge 1|xgear.CCSightEyeM 1.5|xgear.CCSight 5|xgear.CCShade 2||xgear.CCBridge 1|xgear.CCSightEyeM 0.6|xgear.CCSight 6" "--skip-build"
    grep -a "\[CC-SIGHT\]\|\[CC-SHADE\] 総括" "$S/inst3/XGear5.log" | sed 's/^.*LogTemp: [A-Za-z]*: //' | cut -c1-200 ;;
  edge)
    bash "$D/job.sh" edge3 --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --lookdev-sec 150 --shots 2 --force-attack 0 --exec-extra "xgear.CCHud 0, xgear.CCRig 12"
    grep -a "\[CC-EDGE\]" "$S/edge3/XGear5.log" | sed 's/^.*LogTemp: [A-Za-z]*: //' | cut -c1-200 ;;
  fall)
    AX='xgear.CCBridgeSec 0' BR=0 bash "$D/cap_ext.sh" fall1 110 "xbrE:xbrS" "xgear.CCBridgeSec 5|xgear.CCBridge 2||xgear.CCBridge 0||xgear.CCBridgeSec 2|xgear.CCBridge 2" "--skip-build"
    grep -a "\[CC-EXT\] 可動橋.*動き\|\[CC-EXT\] 可動橋の姿" "$S/fall1/XGear5.log" | sed 's/^.*LogTemp: [A-Za-z]*: //' | cut -c1-160 ;;
  raise)
    AX='xgear.CCBridgeSec 0' BR=1 bash "$D/cap_ext.sh" raise1 110 "xbrE:xbrS" "xgear.CCBridgeSec 5|xgear.CCBridge 3||xgear.CCBridge 1||xgear.CCBridgeSec 2|xgear.CCBridge 3" "--skip-build"
    grep -a "\[CC-EXT\] 可動橋.*動き\|\[CC-EXT\] 可動橋の姿" "$S/raise1/XGear5.log" | sed 's/^.*LogTemp: [A-Za-z]*: //' | cut -c1-160 ;;
  prac)
    bash "$D/job.sh" prac1 --skip-content --skip-build --practice --lookdev --kill --lookdev-sec 75 --shots 8 --exec-extra "xgear.StageEntryIdx 5"
    grep -a "\[PRAC-STAGE\]\|\[CC\] mode=\|\[CC-EXT\] 増築\|\[CC-KITFENCE\]" "$S/prac1/XGear5.log" | sed 's/^.*LogTemp: [A-Za-z]*: //' | cut -c1-230 ;;
esac
