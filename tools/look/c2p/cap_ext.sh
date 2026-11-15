#!/usr/bin/env bash
# C-2P: frames of the extended board B (1 run = 1 job). args: 1 = name / 2 = sec / 3 = ONLY (: separated) / 4 = B states (|| separated) / 5 = extra ready args / env AX = more "A" cvars, BR = bridge state of A (default 1 = down)
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/9275d9ef-9828-4311-8e27-9ea194115cc7/scratchpad/c2p"
NAME="$1"; SEC="$2"; ONLY="$3"; B="$4"; MORE="${5:-}"
BR="${BR:-1}"
OUT="$S/$NAME"
rm -f "$S/${NAME}.done"
A="xgear.CCBridge $BR|xgear.CCHud 0|xgear.CCPlaceholder 1|xgear.CCRelic 1|xgear.CCKitGeom 0|xgear.CCKitAsset -1|xgear.LA 511|xgear.LB -1|xgear.LC -1|xgear.CCMarkState 0"
A="$A${AX:+|$AX}"
# extra aerial frames (board coordinates): bridges from SE / one bridge side view / islands / core from south-above / core from east / top-down close of core / edge close
XF='xbrE/aerial/300/-260/120/137.5/-17/70~xbrS/aerial/80/-360/70/71.8/4.4/80~xisl/aerial/-260/-200/70/36.2/-21.4/70~xcore/aerial/0/-110/75/90/-36/70~xcoreE/aerial/120/0/60/180/-27/70~xcoreT/aerial/0/0/140/90/-89.9/60~xedge/aerial/-232/-60/6/60/-12/80~xislL/aerial/-126/-150/5/90/-4/80~xbrER/aerial/300/260/120/-137.5/-17/70~xbrSR/aerial/80/360/70/-71.8/4.4/80~xislR/aerial/-260/200/70/-36.2/-21.4/70~xcoreR/aerial/0/110/75/-90/-36/70~xislLR/aerial/-126/150/5/-90/-4/80~v3R/aerial/-180/390/150/-65.2/-15/75'
XF="$XF${XFX:+~$XFX}"   # more extra frames (env XFX)
EXTRA="xgear.CCHud 0, xgear.CCBridge $BR, xgear.CCFrameABSettle 2.5, xgear.CCFrameExtra $XF, xgear.CCFrameOnly $ONLY, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8"
echo "$EXTRA" > "$S/${NAME}_exec.txt"
mkdir -p "$S/${NAME}_stale" && mv /c/UE/XGear5/Saved/Screenshots/XGearAuto/*.png "$S/${NAME}_stale/" 2>/dev/null
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content $MORE \
  --lookdev --kill --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$EXTRA" > "$S/${NAME}_ready.txt" 2>&1
rc=$?
mkdir -p "$OUT"
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$OUT/" 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$OUT/" 2>/dev/null
echo "exit=$rc frames=$(ls "$OUT"/frame_*.png 2>/dev/null | wc -l) $(date +%H:%M:%S)" | tee "$S/${NAME}.done"
