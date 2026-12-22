#!/usr/bin/env bash
# RI1 段 2（設計 §14.10 の最後の行）: 旧の技の台本（11・35 = アーマーブレイク / 30・37・54 = パネル / 6 = アンカー）を口 0（既定）のまま 1 本走らせる。
#   s2_ritest.sh の写し。違い = 足す命令を前のランと同じ形にする（run_meas.sh の回し方 = "xgear.CCMatch 1, xgear.CCRuleTest N, xgear.CCPreSec 4"）。
#   🔴 xgear.CCBots 1 を足さない（生の xgear.CCMatch 1 = bot なしが旧の台本の前提）。撮らない（枚 0 = _archive を増やさない）。
#   🔴 置き場を名前の型で消さない・札が在れば断る（前のログを上書きしない）。
#   引数 1 = 札（出力 C:/xgear_tools/ri1s2/ort_<札>/）/ 2 = 台本の番号 / 3 = 走らせる秒 / 4 = 足す命令（省略可・カンマ区切り）
#   起こし方: py -3 -X utf8 tools/xgear_job.py start ort_<札> --dir C:/xgear_tools/ri1s2 -- bash tools/look/beta/ri1/scripts/s2_oldrt.sh <札> <番号> <秒> ["<命令>"]
#   🔸 rc=6 は想定どおり = xgear_ready.py の「FAIL lookdev（スクショ 0 枚）」だけ（撮らない形）。合否は台本の行と比べる道具で読む（old.txt = 台本の行・🔴 の行）。
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; N="$2"; SEC="${3:-60}"; X="${4:-}"
O="/c/xgear_tools/ri1s2/ort_$T"
py -3 -X utf8 tools/xgear_job.py gate "s2_oldrt $T" --owner "$(cat /proc/$$/winpid)" || exit $?
if [ -d "$O" ]; then echo "🔴 札 $T は在る（前のログを上書きしない）= 別の札で"; exit 8; fi
case "$N" in ''|*[!0-9]*) echo "🔴 台本の番号が数でない: $N"; exit 7;; esac
mkdir -p "$O"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCRuleTest $N, xgear.CCPreSec 4"
[ -n "$X" ] && EX="$EX, $X"
echo "$EX" > "$O/exec.txt"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc XGEAR_LOOKDEV_RES="${XGEAR_LOOKDEV_RES:-1920x1080}" py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill \
  --lookdev-sec "$SEC" --shots "$((SEC + 300))" --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
grep -a -e "台本 $N[ :：（]" -e "\[CC-RI\]" -e "Error:" "$O/ue.log" > "$O/old.txt"
NG=$(LC_ALL=C grep -a -c "🔴" "$O/old.txt")   # 🔴 この shell の grep は 4 バイトの字に当たらない = バイトで数える
echo "rc=$rc $(date +%H:%M:%S) 台本 $N の行 $(grep -a -c "台本 $N[ :：（]" "$O/old.txt") 🔴 の行 $NG 規則の行 $(grep -a -c "\[CC-RI\]" "$O/old.txt")" > "$O.done"
exit $rc
