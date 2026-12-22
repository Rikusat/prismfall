#!/usr/bin/env bash
# RI1 段 2b（s2_ritest.sh の写し・置き場 ri1s2b）: 規則の台本（xgear.CCRuleTest 70〜76）を 1 本走らせる（撮らない・1 本 = 1 ジョブ・包み tools/xgear_job.py から起こす）。
#   s1d_shot.sh の写し。違い = 撮る間隔なし・撮る秒（ShotSec）を走らせる秒の外へ（枚 0 = _archive を増やさない）・台本と規則の行を ritest.txt へ抜き出す。
#   🔴 置き場を名前の型で消さない・札が在れば断る（前のログを上書きしない）。
#   引数 1 = 札（出力 C:/xgear_tools/ri1s2b/rt_<札>/）/ 2 = 走らせる秒 / 3 = 足す命令（カンマ区切り。例 "xgear.CCRuleTest 70, xgear.CCRi 7"）
#   起こし方: py -3 -X utf8 tools/xgear_job.py start rt_<札> --dir C:/xgear_tools/ri1s2b -- bash tools/look/beta/ri1/scripts/s2b_ritest.sh <札> <秒> "<命令>"
#   🔸 rc=6 は想定どおり = xgear_ready.py の「FAIL lookdev（スクショ 0 枚）」だけ（撮らない形）。ほかの FAIL が無いかは rt_<札>/ready.txt を見る。
#      合否は rc でなく ritest.txt の [CC-RITEST] のまとめの行と 🔴 の行で読む（台本の行 0 = 台本が動いていない）。
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; SEC="${2:-60}"; X="${3:-}"
O="/c/xgear_tools/ri1s2b/rt_$T"
py -3 -X utf8 tools/xgear_job.py gate "s2b_ritest $T" --owner "$(cat /proc/$$/winpid)" || exit $?
if [ -d "$O" ]; then echo "🔴 札 $T は在る（前のログを上書きしない）= 別の札で"; exit 8; fi
mkdir -p "$O"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 0, xgear.CCMatchSec 400, xgear.CCShotEvent 0, xgear.CCShotEvery 0, xgear.CCIdleFwd 0, DisableAllScreenMessages"   # 🔴 CCIdleFwd 0 = 人の機体を止める（台本の HoldOthers は人の機体を止めない = 無操作の牛歩で台本の機体を押した・72b2 / 72b3 と 72b3i の比べ）
[ -n "$X" ] && EX="$EX, $X"
echo "$EX" > "$O/exec.txt"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc XGEAR_LOOKDEV_RES="${XGEAR_LOOKDEV_RES:-1920x1080}" py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill \
  --lookdev-sec "$SEC" --shots "$((SEC + 300))" --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
grep -a -e "CC-RITEST" -e "\[CC-RI\]" -e "CC-MOVEKIND" -e "時刻のキー" -e "CC-BOT\] 🔴" -e "Error:" "$O/ue.log" > "$O/ritest.txt"
echo "rc=$rc $(date +%H:%M:%S) 台本の行 $(grep -c "CC-RITEST" "$O/ritest.txt") 規則の行 $(grep -c "\[CC-RI\]" "$O/ritest.txt")" > "$O.done"
exit $rc
