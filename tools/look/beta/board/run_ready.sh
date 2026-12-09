#!/usr/bin/env bash
# β: ready の 1 工程を 1 ジョブで回す（content だけ・ビルドだけ など）。終わりの印 = <出力>.done（rc と時刻）。
#   引数 1 = 名前（C:/xgear_tools/board/<名前>.txt）/ 残り = ready の引数
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
S="/c/xgear_tools/board"; mkdir -p "$S"
N="$1"; shift
rm -f "$S/$N.done"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py "$@" > "$S/$N.txt" 2>&1
rc=$?
echo "rc=$rc $(date +%H:%M:%S) 🔴=$(LC_ALL=C grep -a -c '🔴' "$S/$N.txt") PyErr=$(grep -a -c 'LogPython: Error' "$S/$N.txt") X2MatErr=$(grep -a 'Failed to compile Material' /c/UE/XGear5/Saved/Logs/XGear5.log 2>/dev/null | grep -a -c 'M_X2_')" > "$S/$N.done"
