#!/usr/bin/env bash
# HUD4 段 D: 導線（CC のタイトル → 試合の用意 → 作戦会議 → 試合）を台本で通して撮る（1 本 = 1 ジョブ）。導線のゲート（gate_p3a.sh flow）と同じ起こし方 + 足す命令。
#   🔴 置き場の PNG を名前の型で消さない・動かさない。この回の始まりの印より新しい物だけ写す（Ric 2026-12-08）。
#   引数 1 = 札（出力 C:/xgear_tools/hud4/shot_<札>/）/ 2 = 走らせる秒 / 3 = 足す命令（カンマ区切り）
#   環境変数 XGEAR_LOOKDEV_RES=1672x941 = その解像度で撮る
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; SEC="${2:-120}"; X="${3:-}"
O="${H4D:-/c/xgear_tools/hud4}/shot_$T"   # 🔴 HUD4b: 置き場を替えられる
if tasklist 2>/dev/null | grep -qi "UnrealEditor"; then echo "🔴 UnrealEditor が動いている = 起こさない"; exit 7; fi
if [ -d "$O" ]; then echo "🔴 札 $T は在る（前の枚を上書きしない）= 別の札で"; exit 8; fi
mkdir -p "$O"; touch "$O/.start"
EX="xgear.CCFlowRig 2, xgear.CCMatchSec 40, xgear.CCEndgameSec 25, DisableAllScreenMessages"
[ -n "$X" ] && EX="$EX, $X"
echo "$EX" > "$O/exec.txt"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --shell \
  --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
N=0
for f in $(find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 -name "*.png" -newer "$O/.start" 2>/dev/null); do cp "$f" "$O/"; N=$((N + 1)); done
echo "rc=$rc $(date +%H:%M:%S) 枚 $N" > "$O.done"
exit $rc
