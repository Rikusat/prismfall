#!/usr/bin/env bash
# L-B 段 1: content の 1 工程だけを回す（起動しない）。引数 1 = 札 / 2 = --content の絞り込み
set -u
REPO="/c/Users/佐藤　陸/prismfall/prismfall"
S="/c/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/9275d9ef-9828-4311-8e27-9ea194115cc7/scratchpad/lb1"
rm -f "$S/$1.done"
cd "$REPO" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-build --content "$2" --no-launch --kill > "$S/$1_ready.txt" 2>&1
echo "exit=$? $(date +%H:%M:%S)" | tee "$S/$1.done"
