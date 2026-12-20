#!/usr/bin/env bash
# β: ready の 1 工程を 1 ジョブで回す（content だけ・ビルドだけ など）。終わりの印 = <出力>.done（rc と時刻）。
#   引数 1 = 名前（<置き場>/<名前>.txt・置き場 = 環境の値 XGEAR_GATE_DIR = gate_dir.sh）/ 残り = ready の引数
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
S="$(bash tools/look/beta/board/gate_dir.sh)" || exit $?
N="$1"; shift
rm -f "$S/$N.done"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py "$@" > "$S/$N.txt" 2>&1
rc=$?
# 🔴 2026-12-09: この shell（ja_JP.UTF-8）の grep は 4 バイトの字（🔴）に当たらない = 前の「🔴=」はいつも 0 だった → バイトで数える（LC_ALL=C）。EVO の登録簿の知らせ（前から在る 8 行・Ric の物）は数えない = 0 でない時は読む
echo "rc=$rc $(date +%H:%M:%S) 🔴=$(LC_ALL=C grep -a '🔴' "$S/$N.txt" | LC_ALL=C grep -a -v -c 'EVO-REG\|登録簿\|_baloon') PyErr=$(grep -a -c 'LogPython: Error' "$S/$N.txt") X2MatErr=$(grep -a 'Failed to compile Material' /c/UE/XGear5/Saved/Logs/XGear5.log 2>/dev/null | grep -a -c 'M_X2_')" > "$S/$N.done"
