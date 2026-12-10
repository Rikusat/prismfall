#!/usr/bin/env bash
# docs/100 §7.1: 試合の中の はみ出しの監査の枚（撮る口 9 = 時間を止めて群ごとに隠す）を、チームの色を決めた試合で撮る（1 本 = 1 ジョブ）。
#   元 = tools/look/beta/ui/run_glass.sh（自機は bot が操縦・出来事の枚 + 一定の間隔の枚）。
#   🔴 違い = 置き場の PNG を名前の型で消さない。この回の始まりの印より新しい物だけ写す（Ric 2026-12-08）
#   引数 1 = 札（出力 C:/xgear_tools/tune5/glass_<札>/）/ 2 = 自機の役 / 3 = 足す命令 / 4 = 走らせる秒
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; R="${2:-0}"; X="${3:-}"; SEC="${4:-110}"
O="/c/xgear_tools/tune5/glass_$T"
if tasklist 2>/dev/null | grep -qi "UnrealEditor"; then echo "🔴 UnrealEditor が動いている = 起こさない"; exit 7; fi
mkdir -p "$O"; rm -f "$O.done"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 1, xgear.CCRole $R, xgear.CCMatchSec 70, xgear.CCEndgameSec 40, xgear.CCShotPair 9, xgear.CCShotEvent 1, xgear.CCShotEvery 20, DisableAllScreenMessages"
[ -n "$X" ] && EX="$EX, $X"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill \
  --lookdev-sec "$SEC" --shots 30 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
N=0
for f in $(find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 -name "*.png" -newer "$O/.start" 2>/dev/null); do cp "$f" "$O/"; N=$((N + 1)); done
echo "rc=$rc $(date +%H:%M:%S) 枚 $N" > "$O.done"
