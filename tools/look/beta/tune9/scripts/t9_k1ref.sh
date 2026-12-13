#!/usr/bin/env bash
# tune9 段 2（docs/78 §5z-36 の 4）: 型 1 の機体の行の 1 本 = スタンドアロンで台本 41（直線の加速と保つ・壁・遮蔽物・見えない壁の 12 場面）を 1 ロール（1 本 = 1 ジョブ）。
#   引数 1 = 札 / 2 = 役（0〜4）。出力 = C:/xgear_tools/tune9/shot_<札>_r<役>/（t9_shot.sh）。読む = t9_k1rows.py
#   命令 = 段 1 のスタンドアロンの基準（shot_ref_r<役>）と同じ（置き直しの表・踏み車）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; R="$2"
PL=$(cat /c/xgear_tools/tune9/place41b.txt)
X="xgear.CCMoveKind 1, xgear.CCDummies 0, xgear.CCScript 41, xgear.CCSpdLog 1, xgear.CCHitLog 1, xgear.CCNetPlace $PL, xgear.CCNetWrap 600:2040:-178:-104"
echo "shot_${T}_r$R $(date +%H:%M:%S)" >> /c/xgear_tools/tune9/${T9_JOBS:-jobs_s2.txt}
bash tools/look/beta/tune9/scripts/t9_shot.sh "${T}_r$R" "$R" "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune9/scripts/idle.txt" 150 "$X" 200
rc=$?
echo "shot_${T}_r$R end $(date +%H:%M:%S)" >> /c/xgear_tools/tune9/${T9_JOBS:-jobs_s2.txt}
cat "/c/xgear_tools/tune9/shot_${T}_r$R.done"
exit $rc
