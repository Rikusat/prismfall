#!/usr/bin/env bash
# tune9 段 2: 落とし口の入り方の行列（段 17 = xgear.CCRig 17・盤面 B）だけを 1 本（1 ジョブ）。
#   引数 1 = 札（出力 C:/xgear_tools/tune9/hatch_<札>/）/ 2 = 足す命令（カンマ区切り・例 "xgear.CCMoveKind 1, xgear.CCWallLog 1"）/ 3 = 走らせる秒（既定 640）
#   🔴 置き場の物を名前の型で消さない（Ric 2026-12-08）。この回のログだけ写す
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; X="${2:-}"; SEC="${3:-640}"
O="/c/xgear_tools/tune9/hatch_$T"
py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py "t9_hatch $1" || { echo "🔴 メモリの門で止まった = 起こさない"; exit 7; }
if [ -d "$O" ]; then echo "🔴 札 $T は在る（前の物を上書きしない）= 別の札で"; exit 8; fi
mkdir -p "$O"; rm -f "$O.done"
EX="xgear.CCRig 17"
[ -n "$X" ] && EX="$EX, $X"
echo "$EX" > "$O/exec.txt"
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill \
  --lookdev-sec "$SEC" --shots 2 --force-attack 0 --exec-extra "$EX" > "$O/ready.txt" 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$O/ue.log"
echo "rc=$rc $(date +%H:%M:%S) 判定 $(grep -a -o '\[CC-HATCH-RIG\] 判定 [^｜]*' "$O/ue.log" | tail -1) 型 $(grep -a -o 'CC-MOVEKIND\] 走行の型 = [0-9]' "$O/ue.log" | head -1)" > "$O.done"
