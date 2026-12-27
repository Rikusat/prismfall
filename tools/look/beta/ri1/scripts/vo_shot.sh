#!/usr/bin/env bash
# RI1 段 3（s2b_shot.sh の写し・🔴 _archive へのリンクをやめて写すだけ = Rb 2026-12-25「まとめは先に聞く」）: 開発の版の 1 本を撮る（1 本 = 1 ジョブ・包み tools/xgear_job.py から起こす）。h4_shot.sh と同じ形（出す所と、最初の命令だけ違う）。
#   🔴 置き場の PNG を名前の型で消さない・動かさない。この回の始まりの印より新しい物だけ写す（Ric 2026-12-08）。
#   引数 1 = 札（出力 D:/xgear_tools/vfx_off/shot_<札>/）/ 2 = 走らせる秒 / 3 = 足す命令（カンマ区切り）/ 4 = 撮る間隔の秒（既定 0 = 撮る口 17 など命令の側で撮る）
#   起こし方: py -3 -X utf8 tools/xgear_job.py start shot_<札> --dir D:/xgear_tools/vfx_off -- bash tools/look/beta/ri1/scripts/s2b_shot.sh <札> <秒> "<命令>"
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; SEC="${2:-60}"; X="${3:-}"; EV="${4:-0}"
O="/d/xgear_tools/vfx_off/shot_$T"
py -3 -X utf8 tools/xgear_job.py gate "s1_shot $T" --owner "$(cat /proc/$$/winpid)" || exit $?
if [ -d "$O" ]; then echo "🔴 札 $T は在る（前の枚を上書きしない）= 別の札で"; exit 8; fi
mkdir -p "$O"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 0, xgear.CCMatchSec 400, xgear.CCShotEvent 0, xgear.CCShotBobT 4.17, xgear.CCShotEvery $EV, DisableAllScreenMessages"
[ -n "$X" ] && EX="$EX, $X"
echo "$EX" > "$O/exec.txt"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc XGEAR_LOOKDEV_RES="${XGEAR_LOOKDEV_RES:-1920x1080}" py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill \
  --lookdev-sec "$SEC" --shots 90 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
N=0
for f in $(find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 -name "*.png" -newer "$O/.start" 2>/dev/null); do cp "$f" "$O/"; N=$((N + 1)); done
echo "rc=$rc $(date +%H:%M:%S) 枚 $N" > "$O.done"
exit $rc
