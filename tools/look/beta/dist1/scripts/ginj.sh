#!/bin/bash
# DIST1 手順 3e: 閉じた口に ini と命令で値を入れても見えが変わらないか（OS の側から窓を撮る・1 本 = 1 ジョブ・前景）。
# 使い方: ginj.sh <札> <dist|meas|dev> <plain|inj> <撮る秒（カンマ）> <キー>
#   置き場の分け: 起こすたびに新しい -UserDir=C:/xgear_tools/dist1/ud_<札>（Ric の保存した設定・ini に触らない）。inj = その下の Saved/Config/{Windows,WindowsEditor}/Engine.ini に
#   inj/Engine_inj.ini を置く + 起動の引数 -ExecCmds=・-ini:Engine:[SystemSettings]:…・-dpcvars=…（配る版はどれも読まないはず）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; KIND=$2; MODE=$3; AT=$4; KEYS=$5; D=/c/xgear_tools/dist1
UD="C:/xgear_tools/dist1/ud_$N"
OUTW="C:/xgear_tools/dist1/$N"
if [ ! -e $D/gj_os_$N.txt ]; then
  pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/env_snap.ps1 -Out "C:/xgear_tools/dist1/env_os_$N.txt" -Sec 2 > /dev/null 2>&1
  if grep -q "止まって聞く" "$D/env_os_$N.txt"; then echo "🔴 OBS か動画の編集が開いている = 起こさない（Ric 2026-12-19 の決まり）"; exit 9; fi
  if [ -e "$D/ud_$N" ]; then echo "🔴 ud_$N が在る（前の札）"; exit 8; fi
  mkdir -p "$D/ud_$N/Saved/Config/Windows" "$D/ud_$N/Saved/Config/WindowsEditor"
  XA="-UserDir=$UD -windowed -ResX=1920 -ResY=1080"
  if [ "$MODE" = "inj" ]; then
    cp $D/inj/Engine_inj.ini "$D/ud_$N/Saved/Config/Windows/Engine.ini"
    cp $D/inj/Engine_inj.ini "$D/ud_$N/Saved/Config/WindowsEditor/Engine.ini"
    XA="$XA -ExecCmds=\"xgear.LA 0, xgear.HighQuality 1, xgear.LAClient 0, xgear.CCFxSet 0\" -ini:Engine:[SystemSettings]:xgear.LA=0,[SystemSettings]:xgear.HighQuality=1 -dpcvars=xgear.LA=0,xgear.HighQuality=1,r.Lumen.Reflections.Allow=1"
  fi
  case $KIND in
    dist) EXE="C:/xgear_tools/dist1/stage_dist/Windows/XGear5.exe" ;;
    meas) EXE="C:/xgear_tools/dist1/stage/Windows/XGear5.exe"; XA="$XA -XGearProbe=C:/xgear_tools/dist1/pr_$N" ;;   # 測る版 = 見えの読み戻しを probe.txt の la_look_local へ
    dev)  EXE="C:/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe"; XA="C:/UE/XGear5/XGear5.uproject -game -nosplash -log $XA" ;;
  esac
  echo "$KIND $MODE ｜ exe=$EXE ｜ args=$XA" > "$D/inj_$N.txt"
  (MSYS_NO_PATHCONV=1 H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh os_$N pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/oscap.ps1 -Exe "$EXE" -Out "$OUTW" -At "$AT" -ExeArgs:"$XA" -Keys:"$KEYS" > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_os_$N.done C:/xgear_tools/dist1/gj_os_$N.txt 560 | cut -c1-60
cat $D/gj_os_$N.done 2>/dev/null; grep -a "shot\|🔴\|key\|start" "$D/$N/oscap.txt" 2>/dev/null | cut -c1-200 | tail -9
