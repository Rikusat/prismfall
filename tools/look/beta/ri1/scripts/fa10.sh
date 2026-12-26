#!/bin/bash
# 段 5b 実装の監査 1 巡目 破り 1 の計器: 規則が退ける所で V を押し直し続ける（0.25 秒ごと × 40 回 = 10 秒）。形 A・往復 100 ms・走り。使い方: fa10.sh <札> <30|31>
#   31 = いつも退ける + 歯止め無し（直す前の形）/ 30 = いつも退ける（歯止め有り = 直した後）。見る物 = サーバーの「退けた」の回数・その間の進んだ距離・手元の戻しの回数
S="xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCMatchSec 100, xgear.CCJoinNoFree 1, xgear.CCVfxDo after:50:rdm:me:hash:60000, xgear.CCRole 2, xgear.CCRi 63, xgear.CCRdmBug $2"
C="xgear.CCRdmRigHold 52:1.2:6/55.00:0.10:v/55.25:0.10:v/55.50:0.10:v/55.75:0.10:v/56.00:0.10:v/56.25:0.10:v/56.50:0.10:v/56.75:0.10:v/57.00:0.10:v/57.25:0.10:v/57.50:0.10:v/57.75:0.10:v/58.00:0.10:v/58.25:0.10:v/58.50:0.10:v/58.75:0.10:v/59.00:0.10:v/59.25:0.10:v/59.50:0.10:v/59.75:0.10:v/60.00:0.10:v/60.25:0.10:v/60.50:0.10:v/60.75:0.10:v/61.00:0.10:v/61.25:0.10:v/61.50:0.10:v/61.75:0.10:v/62.00:0.10:v/62.25:0.10:v/62.50:0.10:v/62.75:0.10:v/63.00:0.10:v/63.25:0.10:v/63.50:0.10:v/63.75:0.10:v/64.00:0.10:v/64.25:0.10:v/64.50:0.10:v/64.75:0.10:v"
bash D:/xgear_tools/ri1s5b/dev/netA.sh $1_spam_$2 112 "$S" "$C" 2>&1 | tail -2 | cut -c1-200
G=/d/xgear_tools/ri1s5b/gates/net_$1_spam_$2
ls -la --time-style=+%H:%M:%S $G/server.log | awk '{print "server.log", $6}'
F='s/^\[[^]]*\]\[[ 0-9]*\]LogTemp: \(Warning\|Error\): //'
grep -a 'CC-RDM\] t=.*V = 刻みが受けた加速パネルを退けた' $G/server.log | sed "$F" > $G/rej.txt
py -3 -X utf8 - $G/rej.txt <<'EOF'
import re, sys, io
rows = []
for l in io.open(sys.argv[1], encoding="utf-8", errors="replace"):
    m = re.search(r"t=([\d.]+) .*盤面 \((-?[\d.]+), (-?[\d.]+)\)・前向きの速さ (-?[\d.]+)", l)
    if m: rows.append(tuple(float(x) for x in m.groups()))
print("退けた %d 回" % len(rows))
if len(rows) >= 2:
    t0, x0, y0, _ = rows[0]; t1, x1, y1, _ = rows[-1]
    d = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    print("最初 t=%.2f (%.1f, %.1f) → 最後 t=%.2f (%.1f, %.1f) ｜ 進んだ %.1f m / %.2f 秒 = 平均 %.2f m/s ｜ 退けた時の前向きの速さ 最小 %.2f・最大 %.2f m/s" % (t0, x0, y0, t1, x1, y1, d, t1 - t0, d / max(0.01, t1 - t0), min(r[3] for r in rows), max(r[3] for r in rows)))
    gaps = [rows[i + 1][0] - rows[i][0] for i in range(len(rows) - 1)]
    print("退けた間隔 最小 %.2f・中央 %.2f 秒" % (min(gaps), sorted(gaps)[len(gaps) // 2]))
EOF
grep -a "加速パネル v2（運動の刻みの中）" $G/server.log | sed 's/.*加速パネル v2/加速パネル v2/' | cut -c1-200
grep -a 'CC-NET\] 自機' $G/client.log | tail -1 | sed "$F" | cut -c1-330
