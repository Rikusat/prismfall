# -*- coding: utf-8 -*-
"""tune9 段 2: 同じランの A-B-A（台本の行で口を替えた）の重さ = [CC-MOTE]（xgear.CCMoteLog 1）の 1 秒ごとのフレームの平均と GPU を、口の値ごとに集める。
   切り替えの時刻 = [CC-ROLE-SCRIPT] t=<世界の時刻> … 打つ: <口> <値>（同じ時計 = 世界の時刻）。切り替えの後の 2 秒は数えない。
   py -3 -X utf8 t9_ab_cost.py <ログ> <口の名前>"""
import io
import re
import statistics
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
log, knob = sys.argv[1], sys.argv[2]
SW = re.compile(r"\[CC-ROLE-SCRIPT\] t=([\d.]+) .*?打つ: " + re.escape(knob) + r" (\S+)")
MO = re.compile(r"\[CC-MOTE\] t=([\d.]+) .*?この 1 秒: フレーム (\d+)・平均 ([\d.]+) ms（最大 ([\d.]+)）・GPU ([\d.]+) ms")
sw, mo = [], []
for ln in io.open(log, encoding="utf-8", errors="replace"):
    m = SW.search(ln)
    if m:
        sw.append((float(m.group(1)), m.group(2)))
        continue
    m = MO.search(ln)
    if m:
        mo.append((float(m.group(1)), int(m.group(2)), float(m.group(3)), float(m.group(5))))
if not sw or not mo:
    print("🔴 切り替え %d・[CC-MOTE] %d = 未測定" % (len(sw), len(mo)))
    sys.exit(1)
by = {}
win = []
for i, (t0, v) in enumerate(sw):
    t1 = sw[i + 1][0] if i + 1 < len(sw) else t0 + 10.0
    xs = [m for m in mo if t0 + 2.0 <= m[0] - 1.0 and m[0] <= t1]   # [CC-MOTE] の t は 1 秒の窓の終わり
    by.setdefault(v, []).extend(xs)
    if xs:
        win.append((v, statistics.median(x[2] for x in xs), statistics.median(x[3] for x in xs)))
print("[T9-AB] %s ｜ 口 %s ｜ 切り替え %d 回" % (log, knob, len(sw)))
for v, xs in sorted(by.items()):
    print("   値 %s: 1 秒の窓 %d・フレームの平均の中央 %.3f ms・GPU の中央 %.3f ms" % (v, len(xs), statistics.median(x[2] for x in xs), statistics.median(x[3] for x in xs)))
print("   窓ごと（値・フレーム・GPU）:", " / ".join("%s %.2f %.2f" % w for w in win))
ks = sorted(by)
if len(ks) == 2:
    d_fr = statistics.median(x[2] for x in by[ks[1]]) - statistics.median(x[2] for x in by[ks[0]])
    d_gp = statistics.median(x[3] for x in by[ks[1]]) - statistics.median(x[3] for x in by[ks[0]])
    same = [w for w in win if w[0] == ks[0]]
    spread = (max(w[1] for w in same) - min(w[1] for w in same)) if len(same) > 1 else 0.0
    print("   差（%s − %s）: フレーム %+.3f ms・GPU %+.3f ms ｜ 同じ値（%s）の窓どうしの幅 %.3f ms" % (ks[1], ks[0], d_fr, d_gp, ks[0], spread))
