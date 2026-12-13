#!/usr/bin/env bash
# tune9 段 2: 形 A で台本 42（落とし口の縁）/ 43（巡回する分身）を 1 本（t9_net.sh の写し・T9_SCRIPT・T9_PLACE・T9_SEC）（1 本 = 1 ジョブ）。引数 = 札 / 役 / 遅れ（往復 ms）/ 揺れ ms / 欠け % / 型（0・1）/ 足す命令（サーバー・任意）/ 足す命令（クライアント・任意）
#   出力 = C:/xgear_tools/tune9/net_<札>/（server.log・client.log）+ まとめ t9_net_sum.py。🔴 札が在れば上書きしない
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; R="$2"; LAG="${3:-0}"; JIT="${4:-0}"; LOSS="${5:-0}"; K="${6:-1}"; SX="${7:-}"; CX="${8:-}"; SC="${T9_SCRIPT:-42}"; PF="${T9_PLACE:-place42d.txt}"; SEC="${T9_SEC:-150}"
O="C:/xgear_tools/tune9/net_$T"
if [ -d "/c/xgear_tools/tune9/net_$T" ]; then echo "🔴 札 $T は在る = 別の札で"; exit 8; fi
py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py "net $T" || { echo "🔴 メモリの門で止まった = 起こさない"; exit 7; }
PL=$(cat /c/xgear_tools/tune9/$PF)
S="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCMatchSec 600, xgear.CCEndgameSec 500, xgear.CCBots 0, xgear.CCDummies 0, xgear.CCRole $R, xgear.CCJoinNoFree 1, xgear.CCMoveKind $K, xgear.CCSpdLog 1, xgear.CCHitLog 1, xgear.CCNetPlace $PL, xgear.CCNetPlaceS0 601"
[ -n "$SX" ] && S="$S, $SX"
C="xgear.CCScript $SC, xgear.CCSpdLog 1, xgear.CCSkillProbe 1"
[ -n "$CX" ] && C="$C, $CX"
echo "net_$T $(date +%H:%M:%S)" >> /c/xgear_tools/tune9/${T9_JOBS:-jobs_s1.txt}
MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $SEC --out "$O" --lag "$LAG" --jitter "$JIT" --loss "$LOSS" --server-exec "$S" --client-exec "$C" > "/c/xgear_tools/tune9/net_$T.txt" 2>&1
rc=$?
echo "net_$T end $(date +%H:%M:%S)" >> /c/xgear_tools/tune9/${T9_JOBS:-jobs_s1.txt}
tail -1 "/c/xgear_tools/tune9/net_$T.txt" | cut -c1-200
REF="C:/xgear_tools/tune9/shot_ref_r$R/ue.log"
py -3 -X utf8 tools/look/beta/tune9/scripts/t9_net_sum.py "$O" --ref "$REF" --kind "$K" --json "$O/sum.json" 2>&1 | grep -v "^\[T9-SCENE\]"
exit $rc
