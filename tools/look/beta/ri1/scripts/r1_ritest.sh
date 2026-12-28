#!/usr/bin/env bash
# VFX の本作成 1 回目: 規則の台本（xgear.CCRuleTest N）を 1 本走らせる（撮らない・1 本 = 1 ジョブ・包み tools/xgear_job.py から起こす）。s5b_ritest.sh の写し（違い = 置き場と、抜き出す行に [CC-PANFOE]）
#   🔴 置き場を名前の型で消さない・札が在れば断る（前のログを上書きしない）。
#   引数 1 = 札（出力 D:/xgear_tools/vfx_r1/rt_<札>/）/ 2 = 走らせる秒 / 3 = 足す命令（カンマ区切り。例 "xgear.CCRuleTest 82, xgear.CCPanelAll 0"）
#   起こし方: py -3 -X utf8 tools/xgear_job.py start rt_<札> --dir D:/xgear_tools/vfx_r1 -- bash tools/look/beta/ri1/scripts/r1_ritest.sh <札> <秒> "<命令>"
#   🔸 rc=6 は想定どおり = xgear_ready.py の「FAIL lookdev（スクショ 0 枚）」だけ（撮らない形）。ほかの FAIL が無いかは rt_<札>/ready.txt を見る。
#      合否は rc でなく ritest.txt の [CC-RITEST] のまとめの行と 🔴 の行で読む（台本の行 0 = 台本が動いていない）。
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; SEC="${2:-60}"; X="${3:-}"
O="/d/xgear_tools/vfx_r1/rt_$T"
py -3 -X utf8 tools/xgear_job.py gate "r1_ritest $T" --owner "$(cat /proc/$$/winpid)" || exit $?
if [ -d "$O" ]; then echo "🔴 札 $T は在る（前のログを上書きしない）= 別の札で"; exit 8; fi
mkdir -p "$O"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 0, xgear.CCMatchSec 400, xgear.CCShotEvent 0, xgear.CCShotEvery 0, DisableAllScreenMessages"
[ -n "$X" ] && EX="$EX, $X"
echo "$EX" > "$O/exec.txt"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc XGEAR_LOOKDEV_RES="${XGEAR_LOOKDEV_RES:-1920x1080}" py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill \
  --lookdev-sec "$SEC" --shots "$((SEC + 300))" --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
grep -a -e "CC-RITEST" -e "\[CC-RI\]" -e "CC-RULETEST" -e "CC-PANFOE" -e "CC-BOT\] 🔴" -e "Error:" "$O/ue.log" > "$O/ritest.txt"
echo "rc=$rc $(date +%H:%M:%S) 台本の行 $(grep -c "CC-RITEST" "$O/ritest.txt") 規則の行 $(grep -c "\[CC-RI\]" "$O/ritest.txt")" > "$O.done"
exit $rc
