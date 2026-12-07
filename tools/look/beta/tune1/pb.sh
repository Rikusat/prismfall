#!/usr/bin/env bash
# 段 1 の道具: 差し込みを当てる → 通った時だけ C++ をビルドして待つ（差し込みが落ちたら何も回さずに終わる = 待ちで時間を無駄にしない）
#   引数 1 = 差し込みの台本（tools/look/beta/tune1/patches/<名前>.py・「-」= 当てない）/ 2 = ビルドの名前（C:/xgear_tools/board/<名前>.done）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
P="$1"; N="$2"
if [ "$P" != "-" ]; then
  py -3 -X utf8 "tools/look/beta/tune1/patches/$P" || { echo "🔴 差し込みが落ちた = ビルドしない"; exit 1; }
fi
rm -f "/c/xgear_tools/board/$N.done"
(bash tools/look/beta/board/run_ready.sh "$N" --skip-pull --skip-content --no-launch --kill > /dev/null 2>&1 &)
sleep 2
py -3 -X utf8 tools/look/beta/wait_job.py "C:/xgear_tools/board/$N.done" "C:/xgear_tools/board/$N.txt" 560
cat "/c/xgear_tools/board/$N.done" 2>/dev/null
grep -a "error C\|error LNK\|warning C4\|fatal error" "/c/xgear_tools/board/$N.txt" | head -14 | cut -c1-320
grep -q "rc=0 " "/c/xgear_tools/board/$N.done" 2>/dev/null
