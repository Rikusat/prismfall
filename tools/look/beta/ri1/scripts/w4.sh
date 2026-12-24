#!/usr/bin/env bash
# RI1 段 2c A4: いちばん重い場面（5 対 5・場 2 つ + 弾 2 発 + アサルト全機のオーラ + 壁）を 1 本。GPU とほかのプロセスを横で控える。
#   使い方: w4.sh <札> <n|r>   n = 切 新 切 新 切 / r = 新 切 新 切 新（順を逆 = 同じ時刻の窓の地を取る）  [足す命令]
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; ORD="${2:-n}"; ADD="${3:-}"
O=C:/xgear_tools/ri1s2c/shot_$T
[ -e "$O" ] && { echo "🔴 $O は在る"; exit 3; }
AV=$(df -k /c | tail -1 | awk '{print $4}'); [ "$AV" -lt 16252928 ] && { echo "🔴 C: の余り $(awk "BEGIN{printf \"%.2f\", $AV/1048576}") GiB < 15.5 = 止まる"; exit 4; }
[ -n "$(git status --porcelain --untracked-files=no)" ] && { echo "🔴 未コミットの変更が在る"; exit 5; }
if [ "$ORD" = "n" ]; then SEQ="0|0|15:7|1|15:0|0|15:7|1|15:0|0|15"; WT="29.6 93.6"; else SEQ="7|1|15:0|0|15:7|1|15:0|0|15:7|1|15"; WT="0.6 61.6 125.6"; fi
SC=C:/xgear_tools/ri1s2c/dev/wall_$T.txt; : > $SC
for t in $WT; do echo "$t xgear.CCVfxDo wall:14:14" >> $SC; echo "$(awk "BEGIN{print $t+15}") xgear.CCVfxDo wall:14:14" >> $SC; done
py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py "$T" 2>&1 | tail -1 | cut -c1-60
EX="$(sed 's/^.*DisableAllScreenMessages, //; s/xgear.CCHudSeqVar .*$//' C:/xgear_tools/ri1s2b/shot_w62v/exec.txt)${ADD:+$ADD, }xgear.CCRoleScriptFile $SC, xgear.CCHudSeqVar xgear.CCRiDemoLoop+xgear.CCRiDemoTwin+xgear.CCRiVfx, xgear.CCHudSeqSec 32, xgear.CCHudSeq $SEQ"
TMP=C:/xgear_tools/ri1s2c/dev/samp_$T; mkdir -p $TMP; rm -f $TMP/stop
( while [ ! -e $TMP/stop ]; do nvidia-smi --query-gpu=timestamp,temperature.gpu,clocks.current.graphics,power.draw,utilization.gpu,memory.used --format=csv,noheader >> $TMP/gpu.csv; sleep 1.4; done ) & NV=$!
pwsh -NoProfile -File C:/xgear_tools/ri1s2c/dev/samp.ps1 $TMP/proc.csv $TMP/stop & PS=$!
MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/xgear_job.py start "shot_$T" --dir C:/xgear_tools/ri1s2c -- bash tools/look/beta/ri1/scripts/s2c_shot.sh "$T" 172 "$EX" 2>&1 | tail -1 | cut -c1-50
py -3 -X utf8 tools/xgear_job.py wait "shot_$T" 420 --dir C:/xgear_tools/ri1s2c 2>&1 | tail -1 | cut -c1-60
touch $TMP/stop; sleep 5; kill $PS 2>/dev/null; wait $NV 2>/dev/null
cp $TMP/gpu.csv $TMP/proc.csv $O/ 2>/dev/null
py -3 -X utf8 C:/xgear_tools/ri1s2c/dev/w4_rep.py $O --json $O/w4.json
date '+%H:%M:%S'; df -k /c | tail -1 | awk '{printf "%.2f GiB\n", $4/1048576}'
