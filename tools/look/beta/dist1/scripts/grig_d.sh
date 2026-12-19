#!/bin/bash
# DIST1（HUD4l の grig.sh の写し・置き場だけ dist1）: rig.ps1（計器の引数で起こして撮るリグの枚と probe.txt を集める）を 1 ジョブで起こして前景で待つ。
# 使い方: grig.sh <札 = 出す置き場の名前> <dev|ship> <命令のファイル> [秒 150] [stage の Windows]
#   dev = 開発の版（UnrealEditor -game・-Vis dev = PKG1 の開発の版の登録と同じ起こし方）/ ship = 製品の版（stage の XGear5.exe・-Vis ship）
#   終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
N=$1; K=$2; EF=$3; S=${4:-150}; ST=${5:-C:\\xgear_tools\\dist1\\stage\\Windows}
D=/c/xgear_tools/dist1
EX=$(cat "$EF")
V=ship; [ "$K" = "dev" ] && V=dev
if [ ! -e $D/gj_rig_$N.txt ]; then
  (H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh rig_$N pwsh -NoProfile -File C:/xgear_tools/hud4l/scripts/rig.ps1 -Kind $K -Vis $V -Out "C:\\xgear_tools\\dist1\\$N" -Exec "$EX" -Sec $S -Res 1920x1080 -Stage "$ST" > /dev/null 2>&1 &)
  sleep 2
fi
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_rig_$N.done C:/xgear_tools/dist1/gj_rig_$N.txt 560 | cut -c1-60
cat $D/gj_rig_$N.done 2>/dev/null; tail -1 "$D/$N/run.txt" 2>/dev/null
