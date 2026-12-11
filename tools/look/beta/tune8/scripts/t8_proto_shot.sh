#!/usr/bin/env bash
# tune8（tune7 の写し + メモリの門） 段 B: 操作の試作（xgear.CCProto）を台本（実キーの口）で動かして撮る（1 本 = 1 ジョブ）。bot なし・人の機体だけ。
#   引数 1 = 札（出力 C:/xgear_tools/tune8/proto_<札>/）/ 2 = 自機の役 / 3 = 台本（絶対パス）/ 4 = 走らせる秒 / 5 = 足す命令 / 6 = 撮る間隔の秒（既定 0.5）
#   🔴 置き場の PNG を名前の型で消さない・動かさない。この回の始まりの印より新しい物だけ写す（Ric 2026-12-08）。
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; R="${2:-0}"; SC="$3"; SEC="${4:-60}"; X="${5:-}"; EV="${6:-0.5}"
O="/c/xgear_tools/tune8/proto_$T"
py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py "proto_shot $1" || { echo "🔴 メモリの門で止まった = 起こさない"; exit 7; }
if [ -d "$O" ]; then echo "🔴 札 $T は在る（前の枚を上書きしない）= 別の札で"; exit 8; fi
case "$SC" in C:/*|c:/*) ;; *) echo "🔴 台本は絶対パス（C:/…）で"; exit 6;; esac
mkdir -p "$O"; rm -f "$O.done"; touch "$O/.start"
EX="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCMatchSec 900, xgear.CCEndgameSec 800, xgear.CCBots 0, xgear.CCVoice 0, xgear.CCKillTpl 0, xgear.CCMatchCue 0, xgear.CCRole $R, xgear.CCShotEvent 0, xgear.CCShotEvery $EV, xgear.CCRoleScriptFile $SC, DisableAllScreenMessages"
[ -n "$X" ] && EX="$EX, $X"
echo "$EX" > "$O/exec.txt"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill \
  --lookdev-sec "$SEC" --shots 90 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
N=0
for f in $(find /c/UE/XGear5/Saved/Screenshots/XGearAuto -maxdepth 1 -name "*.png" -newer "$O/.start" 2>/dev/null); do cp "$f" "$O/"; N=$((N + 1)); done
echo "rc=$rc $(date +%H:%M:%S) 枚 $N 読んだ行 $(grep -a -c 'CC-ROLE-SCRIPT\] t=' "$O/ue.log") 試作の行 $(grep -a -c 'CC-PROTO\] 速さ' "$O/ue.log")" > "$O.done"
