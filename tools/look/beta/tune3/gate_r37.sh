#!/usr/bin/env bash
# tune3: 規則の台本 37（加速パネル v2 = ① コアの内部で Q ② 速さ ③ 味方が踏む ④ 相手が踏む ⑤ 落とし口の上で Q ⑥ 規則が退けた Q ⑦ 加速の残りが半分以下の時に規則が退けた Q ⑧ 残りが半分をわずかに越える時に規則が退けた Q）を 1 本だけ回す（1 本 = 1 ジョブ）。
#   監査 tune3_b 破-1（規則が退けた Q が速さの上げを残す）は、この台本をゲートに入れていなかったので気づけなかった = 加速パネル・規則の取り消しに触ったら回す。
#   引数 1 = 札 / 2 = 足す命令（空 = 既定・例 "xgear.CC5tP PanelShape=0" = 前の形）。線 = ✅ 8 行（前の形は 6 行）・🔴 0 行。出力 = C:/xgear_tools/board/gate_r37_<札>.txt・終わりの印 = .done
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="${1:-t3}"; EX="$2"
O="/c/xgear_tools/board/gate_r37_${T}"
rm -f "$O.done"
SHOTS=0 bash tools/look/cc_final/run_meas.sh "gate_r37_${T}" 50 "xgear.CCMatch 1, xgear.CCRuleTest 37, xgear.CCPreSec 4${EX:+, $EX}" > /dev/null 2>&1
L="/c/xgear_tools/meas/gate_r37_${T}.log"
grep -a -o "台本 37.*" "$L" > "$O.txt"   # 行を切らない（バイトで切ると字が壊れた = 監査 tune3_d 軽い 2）
OK=$(grep -a -c "台本 37.*✅" "$L"); NG=$(LC_ALL=C grep -a -c "台本 37.*🔴" "$L")   # 🔴 この shell（ja_JP.UTF-8）の grep は 4 バイトの字（🔴）に当たらない = いつも 0 と数えた → バイトで数える
# 線 = 既定（新しい形）は ①〜⑧ の 8 行・前の形（PanelShape=0）は ⑦・⑧ を測らない = 6 行
WANT=8; case "$EX" in *PanelShape=0*) WANT=6 ;; esac
if [ "$OK" = "$WANT" ] && [ "$NG" = "0" ]; then R="✅"; rc=0; else R="🔴"; rc=1; fi
echo "$R 台本 37: ✅ $OK 行（線 $WANT）・🔴 $NG 行（線 0）${EX:+ ｜ 足した命令 = $EX}" | tee -a "$O.txt"
echo "rc=$rc $(date +%H:%M:%S)" > "$O.done"
exit $rc
