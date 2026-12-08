# -*- coding: utf-8 -*-
"""tune3 段 2: 止めた瞬間の重さ（xgear.CCFxABFrames）の行を読む。相 A B A B … の 12 相。
  差 = B の相 − 両隣の A の相の平均（順が B からの本は A − 両隣の B の平均の符号を返す）= ゆっくりした流れを消す。
  py -3 -X utf8 tools/look/beta/tune3/t3_weigh.py <名前>=<ログ> …"""
import io, re, sys
R = re.compile(r"止めた瞬間の重さ 相 (\d+)（([AB])）: (\d+) フレーム・1 フレーム 平均 ([0-9.]+) ms・最大 ([0-9.]+) ms・GPU 平均 ([0-9.]+) ms")
print("| ラン | 相の数 | A の GPU ms（平均）| B の GPU ms | 差 B − A（両隣の平均と比べる・GPU）| 差の幅（最小〜最大）| 1 フレームの差（実時間）|")
print("|---|---:|---:|---:|---:|---|---:|")
for a in sys.argv[1:]:
    nm, p = a.split("=", 1)
    rows = [(int(m.group(1)), m.group(2), float(m.group(4)), float(m.group(6))) for m in (R.search(l) for l in io.open(p, encoding="utf-8", errors="replace")) if m]
    if len(rows) < 12:
        print("| %s | 🔴 %d | | | | | |" % (nm, len(rows))); continue
    A = [r for r in rows if r[1] == "A"]; B = [r for r in rows if r[1] == "B"]
    dg, df = [], []
    for i in range(1, 11):
        me, l, r = rows[i], rows[i - 1], rows[i + 1]
        sgn = 1.0 if me[1] == "B" else -1.0
        dg.append(sgn * (me[3] - (l[3] + r[3]) / 2)); df.append(sgn * (me[2] - (l[2] + r[2]) / 2))
    m = lambda v: sum(v) / len(v)
    print("| %s | %d | %.3f | %.3f | %+.3f | %+.3f 〜 %+.3f | %+.3f |" % (nm, len(rows), m([r[3] for r in A]), m([r[3] for r in B]), m(dg), min(dg), max(dg), m(df)))
