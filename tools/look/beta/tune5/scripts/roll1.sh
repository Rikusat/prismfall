#!/usr/bin/env bash
# 製品のランダムの枝（口 0 + 起動の引数 -XGearColorRoll）を、サーバーだけの短いランで 1 回通す（1 本 = 1 ジョブ）。引数 1 = 番号
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
N="$1"; O="/c/xgear_tools/tune5/roll_$N"
if tasklist 2>/dev/null | grep -qi "UnrealEditor"; then echo "🔴 UnrealEditor が動いている = 起こさない"; exit 7; fi
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 6 --server-only --out "C:/xgear_tools/tune5/roll_$N" \
  --server-args=-XGearColorRoll --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1" > "$O.txt" 2>&1
echo "rc=$?"
py -3 -X utf8 -c "
import io,sys
for l in io.open(sys.argv[1],encoding='utf-8',errors='replace'):
    if '[CC-RULE] チームの色' in l: print(l[l.index('[CC-RULE]'):].rstrip()[:130])
" "C:/xgear_tools/tune5/roll_$N/server.log"
