#!/usr/bin/env bash
# RI1 段 2b（s1d_shot.sh の写し）: 開発の版の 1 本を撮る（1 本 = 1 ジョブ・包み tools/xgear_job.py から起こす）。h4_shot.sh と同じ形（出す所と、最初の命令だけ違う）。
#   🔴 置き場の PNG を名前の型で消さない・動かさない。この回の始まりの印より新しい物だけ写す（Ric 2026-12-08）。
#   引数 1 = 札（出力 C:/xgear_tools/ri1s2b/shot_<札>/）/ 2 = 走らせる秒 / 3 = 足す命令（カンマ区切り）/ 4 = 撮る間隔の秒（既定 0 = 撮る口 17 など命令の側で撮る）
#   起こし方: py -3 -X utf8 tools/xgear_job.py start shot_<札> --dir C:/xgear_tools/ri1s2b -- bash tools/look/beta/ri1/scripts/s2b_shot.sh <札> <秒> "<命令>"
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; SEC="${2:-60}"; X="${3:-}"; EV="${4:-0}"
O="/c/xgear_tools/ri1s2b/shot_$T"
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
# 🔴 RI1 段 2b（C: の余り）: 準備の道具が _archive へ写した方の実体へリンクする（同じ絵を 2 つ持たない）。XGearAuto の直下へはリンクしない（次のランが上書きする）
A=$(ls -d /c/UE/XGear5/Saved/Screenshots/XGearAuto/_archive/*/ 2>/dev/null | tail -1)
for f in $(find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 -name "*.png" -newer "$O/.start" 2>/dev/null); do
  g="$A$(basename "$f")"
  if [ -n "$A" ] && [ "$g" -nt "$O/.start" ] && cmp -s "$f" "$g" && ln "$g" "$O/" 2>/dev/null; then :; else cp "$f" "$O/"; fi
  N=$((N + 1))
done
echo "rc=$rc $(date +%H:%M:%S) 枚 $N" > "$O.done"
exit $rc
