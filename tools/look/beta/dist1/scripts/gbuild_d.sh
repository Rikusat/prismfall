#!/bin/bash
# HUD4l（HUD4k の台本の写し）: 開発の版のビルド 1 本（1 本 = 1 ジョブ・前景で待つ）。使い方: gbuild.sh <札>
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1
(H4D=/c/xgear_tools/dist1 bash tools/look/beta/hud4/scripts/h4_gj.sh build_$T bash tools/look/beta/board/run_ready.sh build_$T --skip-pull --no-launch --kill --skip-content > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/dist1/gj_build_$T.done C:/xgear_tools/dist1/gj_build_$T.txt 560 | cut -c1-60
cat /c/xgear_tools/dist1/gj_build_$T.done; cat /c/xgear_tools/board/build_$T.done 2>/dev/null; grep -a "error C\|error LNK\|Error:\|rror :" /c/xgear_tools/board/build_$T.txt | head -8 | cut -c1-260; grep -a "Succeeded\|READY .*ビルド\|Total execution" /c/xgear_tools/board/build_$T.txt | tail -3 | cut -c1-160
