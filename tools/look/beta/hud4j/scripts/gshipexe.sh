#!/bin/bash
# HUD4j: 製品の版（Shipping）の exe だけを建てる（クックも梱包もしない）。1 本 = 1 ジョブ・前景で待つ。
# 使い方: gshipexe.sh <札> <1|0>   1 = 計器つき（-ProjectDefine:XGEAR_WITH_PROBE=1 = 測る版の exe）/ 0 = 計器なし（配る版の exe）
#   出る所 = C:\UE\XGear5\Binaries\Win64\XGear5-Win64-Shipping.exe（前の exe は上書きされる。PKG1 の stage と stage_dist の exe は別のファイル = 触らない）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
T=$1; PB=$2; D=/c/xgear_tools/hud4j
if [ -e $D/gj_shipexe_$T.txt ]; then echo "🔴 札 $T は在る"; exit 8; fi
DEF=""; [ "$PB" = "1" ] && DEF="-ProjectDefine:XGEAR_WITH_PROBE=1"
cat > $D/shipexe_$T.sh <<EOF
#!/bin/bash
"/c/Program Files/Epic Games/UE_5.7/Engine/Build/BatchFiles/Build.bat" XGear5 Win64 Shipping "-Project=C:\\\\UE\\\\XGear5\\\\XGear5.uproject" -WaitMutex $DEF > $D/shipexe_$T.txt 2>&1
echo "rc=\$? \$(date +%H:%M:%S)" > $D/shipexe_$T.done
EOF
(MSYS_NO_PATHCONV=1 H4D=$D bash tools/look/beta/hud4/scripts/h4_gj.sh shipexe_$T bash $D/shipexe_$T.sh > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py C:/xgear_tools/hud4j/gj_shipexe_$T.done C:/xgear_tools/hud4j/gj_shipexe_$T.txt 560 | cut -c1-60
cat $D/shipexe_$T.done 2>/dev/null; grep -a "Succeeded\|Total execution\|error C\|error LNK\|Result:" $D/shipexe_$T.txt | tail -4 | cut -c1-160
ls -la --time-style=long-iso /c/UE/XGear5/Binaries/Win64/XGear5-Win64-Shipping.exe | cut -c1-130
