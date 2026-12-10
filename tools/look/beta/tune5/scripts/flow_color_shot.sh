#!/usr/bin/env bash
# docs/100 §7.1: 導線の画面（リザルトほか）と はみ出しの監査の枚を、チームの色を決めた試合で撮る（1 本 = 1 ジョブ）。
#   元 = tools/look/beta/ui/run_flow_shot.sh（台本は同じ = 実キーの導線 + 撮る口 9 + xgear.CCShotMenus 31）。
#   🔴 違い = 置き場の PNG を名前の型で消さない。この回の始まりの印より新しい物だけ写す（Ric 2026-12-08: 台本が消してよいのは、その回の台本が作った物だけ）
#   引数 1 = 札（出力 C:/xgear_tools/tune5/flow_<札>/）/ 2 = 足す命令（色 = xgear.CCTeamColor 1 / 2・勝ち = xgear.CCBotLevelA 2, xgear.CCBotLevelB 0・負け = xgear.CCFlowRigBot 1）/ 3 = 走らせる秒
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; X="${2:-}"; SEC="${3:-200}"
O="/c/xgear_tools/tune5/flow_$T"
if tasklist 2>/dev/null | grep -qi "UnrealEditor"; then echo "🔴 UnrealEditor が動いている = 起こさない"; exit 7; fi
mkdir -p "$O"; rm -f "$O.done"; touch "$O/.start"
EX="xgear.CCFlowRig 2, xgear.CCFlowRigSet 1, xgear.CCMatchSec 40, xgear.CCEndgameSec 25, xgear.CCShotPair 9, xgear.CCShotMenus 31, DisableAllScreenMessages"
[ -n "$X" ] && EX="$EX, $X"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --shell \
  --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
N=0
for f in $(find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 -name "*.png" -newer "$O/.start" 2>/dev/null); do cp "$f" "$O/"; N=$((N + 1)); done
echo "rc=$rc $(date +%H:%M:%S) 枚 $N" > "$O.done"
