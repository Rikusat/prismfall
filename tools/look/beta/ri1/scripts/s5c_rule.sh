#!/usr/bin/env bash
# RI1 段 5c C-5（Rb 2026-12-27）: 口（xgear.CCRi）を渡さない規則の台本・網の道具を 1 本（1 ジョブ・前景で待つ）。口を渡して 2 通り（既定 63 / 口 0）で回し、どれが口 0 を明示する物かを決める。
#   使い方: s5c_rule.sh <札> <名> [口]     口を書かない = 既定のまま / 0 = xgear.CCRi 0 を足す / old = その道具の線が書かれた時の形（下の表 = 空回しで全部の行が通った形。s10 だけ 1 行 = 台帳 C-443）
#   名 = s4 s6 s8 s10 s11 s14 s16 s27（スキルの台本）・s30 s37（加速パネル）・s19（押し合い）・s20（誤射）・s21（得点表）・hit（被弾の向き）・swap（ロールの乗り換え）・
#        hp decoy hud clock（形 A = サーバー + クライアント）
#   出力 = D:/xgear_tools/ri1s5c/rule_<札>_<名>/（ue.log か server.log・client.log）・合否 = 読む道具の行（最後に出す）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T=$1; K=$2; RI=$3; D=D:/xgear_tools/ri1s5c; J="py -3 -X utf8 tools/xgear_job.py"; N=rule_${T}_$K; O=$D/$N
# 台本 30・37 = 道具が無い（台本の行が自分で ✅ / 🔴 を付ける）。🔴 この shell の grep は 4 バイトの字に当たらない = LC_ALL=C でバイトで数える
cnt() { local n=$1 a b; a=$(LC_ALL=C grep -a "台本 $n" $O/ue.log | LC_ALL=C grep -a -c "✅"); b=$(LC_ALL=C grep -a "台本 $n" $O/ue.log | LC_ALL=C grep -a -c "🔴"); LC_ALL=C grep -a "台本 $n" $O/ue.log | LC_ALL=C grep -a "🔴" | sed 's/^.*Warning: /  🔴 /' | cut -c1-200; echo "[台本 $n] $([ "$b" = 0 ] && [ "$a" -gt 0 ] && echo ✅ || echo ❌) ✅ の行 $a・🔴 の行 $b"; }
if [ "$RI" = old ]; then case "$K" in
  s4|s6|s8|s10|s11|s14|s20) RI="0, xgear.CCTune 0, xgear.CC5t 0";;
  s27) RI="0, xgear.CCTune 0, xgear.CC5t 47";;
  s30) RI="0, xgear.CCTune 127, xgear.CC5tP PanelShape=0";;
  s37|swap) RI="0";;
  *) RI="";;   # s16 s19 s21 hit hp decoy hud clock = 既定のままで全部の行が通る
esac; fi
X=""; [ -n "$RI" ] && X=", xgear.CCRi $RI"
M="xgear.CCMatch 1"; P="py -3 -X utf8 tools/net/xgear_"
case "$K" in
  s4)  SEC=58; EX="$M, xgear.CCRuleTest 4, xgear.CCPreSec 4";  RD="${P}skill_check.py $O/ue.log";;
  s6)  SEC=62; EX="$M, xgear.CCRuleTest 6, xgear.CCPreSec 4";  RD="${P}skill_check6.py $O/ue.log";;
  s8)  SEC=82; EX="$M, xgear.CCRuleTest 8, xgear.CCPreSec 4, xgear.CCEndgameSec 60";  RD="${P}skill_check8.py $O/ue.log";;
  s10) SEC=66; EX="$M, xgear.CCRuleTest 10, xgear.CCPreSec 4"; RD="${P}skill_check10.py $O/ue.log";;
  s11) SEC=40; EX="$M, xgear.CCRuleTest 11, xgear.CCPreSec 4"; RD="${P}skill_check11.py $O/ue.log";;
  s14) SEC=42; EX="$M, xgear.CCRuleTest 14, xgear.CCPreSec 4"; RD="${P}skill_check14.py $O/ue.log";;
  s16) SEC=46; EX="$M, xgear.CCRuleTest 16, xgear.CCPreSec 4, xgear.CCEndgameSec 10"; RD="${P}skill_check16.py $O/ue.log";;
  s27) SEC=30; EX="$M, xgear.CCRuleTest 27, xgear.CCPreSec 4"; RD="${P}skill_check27.py $O/ue.log";;
  s30) SEC=44; EX="$M, xgear.CCRuleTest 30, xgear.CCPreSec 4"; RD="cnt 30";;
  s37) SEC=60; EX="$M, xgear.CCRuleTest 37, xgear.CCPreSec 4"; RD="cnt 37";;
  s19) SEC=22; EX="$M, xgear.CCRuleTest 19, xgear.CCPreSec 4"; RD="${P}push_check.py $O/ue.log";;
  s20) SEC=24; EX="$M, xgear.CCRuleTest 20, xgear.CCPreSec 4"; RD="${P}ff_check.py $O/ue.log";;
  s21) SEC=22; EX="$M, xgear.CCRuleTest 21, xgear.CCPreSec 4"; RD="${P}tab_check.py $O/ue.log";;
  hit) SEC=14; EX="$M, xgear.CCPreSec 3, xgear.CCHitTest 5, xgear.CCHitTestNear 1, xgear.CCHitMoveTest 1"; RD="${P}hitdir_check.py --hit $O/ue.log";;
  swap) SEC=16; EX="$M, xgear.CCPreSec 3, xgear.CCRoleSwapTest 1, xgear.CCHitTest 5, xgear.CCHitTestDmg 5000"; RD="${P}roleswap_check.py $O/ue.log";;
  hp)  SEC=46; NET=1; EX="$M, xgear.CCRuleTest 18, xgear.CCPreSec 6"; CX="xgear.CCSkillProbe 1"; RD="${P}hp_check.py $O";;
  decoy) SEC=40; NET=1; EX="$M, xgear.CCRuleTest 15, xgear.CCPreSec 6"; CX="xgear.CCSkillProbe 1"; RD="${P}decoy_check.py $O";;
  hud) SEC=42; NET=1; EX="$M, xgear.CCRuleTest 11, xgear.CCHitTest 20"; CX="xgear.CCSkillProbe 1"; RD="${P}hud_net_check.py $O";;
  clock) SEC=70; NET=1; EX="$M, xgear.CCRuleTest 11, xgear.CCHitTest 20, xgear.CCKillTest 36, xgear.CCClockLog 0.5"; CX="xgear.CCClockLog 0.5"; RD="${P}clock_check.py $O --gate";;
  *) echo "名が違う: $K"; exit 9;;
esac
[ -e /d/xgear_tools/ri1s5c/$N ] && { echo "🔴 札 $N は在る（前のログを上書きしない）"; exit 8; }
if [ -n "$NET" ]; then
  MSYS_NO_PATHCONV=1 $J start $N --dir $D -- py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $SEC --lag 100 --jitter 10 --res 1280x720 --server-exec "$EX$X" --client-exec "$CX" --out $O | tail -1 | cut -c1-60
else
  mkdir -p /d/xgear_tools/ri1s5c/$N; echo "$EX$X" > $O/exec.txt
  cat > $O/run.sh <<RUN
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull --lookdev --kill --lookdev-sec $SEC --shots 900 --force-attack 0 --exec-extra "$EX$X" > $O/ready.txt 2>&1
cp /c/UE/XGear5/Saved/Logs/XGear5.log $O/ue.log
RUN
  $J start $N --dir $D -- bash $O/run.sh | tail -1 | cut -c1-60
fi
[ -e /d/xgear_tools/ri1s5c/gj_$N.txt ] || { echo "🔴 起きていない"; exit 5; }
$J wait $N --dir $D 400 | tail -1 | cut -c1-60
echo "== $K（口 ${RI:-指定なし}）: $(cat /d/xgear_tools/ri1s5c/$N/exec.txt 2>/dev/null)"
eval "$RD" 2>&1 | cut -c1-240 | tail -${TAILN:-30}
