#!/usr/bin/env bash
# tune8（tune7 の写し + メモリの門）: bot の試合（4 対 4・自機も bot が操縦）を一定の間隔で撮る（1 本 = 1 ジョブ）。HUD は出したまま。tune6 の t6_match_shot.sh と同じ形（出す所だけ tune7）。
#   🔴 置き場の PNG を名前の型で消さない・動かさない。この回の始まりの印より新しい物だけ写す（Ric 2026-12-08）。
#   引数 1 = 札（出力 C:/xgear_tools/tune8/match_<札>/）/ 2 = 自機の役 / 3 = 足す命令 / 4 = 走らせる秒 / 5 = 試合の秒 / 6 = 終盤の始まりの秒 / 7 = 撮る間隔の秒
#   環境変数 XGEAR_LOOKDEV_RES=2560x1440 = その解像度で撮る（無ければ 1600 × 900）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; R="${2:-0}"; X="${3:-}"; SEC="${4:-200}"; MS="${5:-150}"; EG="${6:-94}"; EV="${7:-2.5}"
O="/c/xgear_tools/tune8/match_$T"
py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py "match_shot $1" || { echo "🔴 メモリの門で止まった = 起こさない"; exit 7; }
if [ -d "$O" ]; then echo "🔴 札 $T は在る（前の枚を上書きしない）= 別の札で"; exit 8; fi
mkdir -p "$O"; rm -f "$O.done"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 1, xgear.CCRole $R, xgear.CCMatchSec $MS, xgear.CCEndgameSec $EG, xgear.CCShotEvent 0, xgear.CCShotEvery $EV, DisableAllScreenMessages"
[ -n "$X" ] && EX="$EX, $X"
echo "$EX" > "$O/exec.txt"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill \
  --lookdev-sec "$SEC" --shots 90 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
N=0
for f in $(find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 -name "*.png" -newer "$O/.start" 2>/dev/null); do cp "$f" "$O/"; N=$((N + 1)); done
echo "rc=$rc $(date +%H:%M:%S) 枚 $N" > "$O.done"
