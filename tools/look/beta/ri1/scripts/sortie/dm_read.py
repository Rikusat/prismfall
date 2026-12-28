# -*- coding: utf-8 -*-
"""dm.sh の 1 本を読む: 出撃のコマ +0〜+3 の長さと、その前後のディスクからの読み込み（ページ）"""
import sys, csv, io, re
src = io.open("D:/xgear_tools/vfx_off/dev/sortie.py", encoding="utf-8").read().replace("\nmain()\n", "\n"); a = sys.argv[1:]; sys.argv = ["x"]; exec(src)
for T in a:
    f = "D:/xgear_tools/vfx_off/shot_%s/ue.log" % T; L = parse(f); k = next(i for i, x in enumerate(L) if "相 = 試合（出撃）" in x[2]); t0, f0 = L[k][0], L[k][1]
    fr = []; prev = None
    for i in range(k, min(len(L), k + 900)):
        if prev is None or L[i][1] != prev[1]:
            if prev: n = (L[i][1] - prev[1]) % 1000; fr.append("+%d: %.0f%s" % ((prev[1] - f0) % 1000, 1000 * (L[i][0] - prev[0]) / n, " ×%d" % n if n > 1 else ""))
            prev = (L[i][0], L[i][1])
            if (L[i][1] - f0) % 1000 >= 6: break
    ln = next(l for l in io.open(f, encoding="utf-8", errors="replace") if "相 = 試合（出撃）" in l); m = re.search(r"-(\d\d)\.(\d\d)\.(\d\d):(\d\d\d)\]", ln); u = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4]) / 1000
    P = []
    for r in csv.DictReader(io.open("D:/xgear_tools/vfx_off/dev/mem_%s/page.csv" % T, encoding="ascii")):
        h, mi, s = r["utc"].split(":"); P.append((int(h) * 3600 + int(mi) * 60 + float(s) - u, int(r["pages_in"]), int(r["avail_mb"])))
    def pg(x0, x1):
        b = [p for p in P if p[0] <= x0]; e = [p for p in P if p[0] >= x1]
        return (e[0][1] - b[-1][1], e[0][0] - b[-1][0]) if b and e else (-1, 0)
    q = [("%.1f〜%.1f 秒" % (x, y), pg(x, y)) for x, y in ((-3, -0.6), (-0.05, 0.25), (0.25, 1.5))]
    av = min((p[2] for p in P if -3 <= p[0] <= 3), default=-1)
    print("%s ｜ 出撃のコマ ms: %s ｜ ディスクからの読み込み（ページ・測れた窓の秒）: %s ｜ 出撃の前後 3 秒の空き 最小 %d MB・控え %d 行" % (T, "・".join(fr[:5]), " / ".join("%s = %d（%.2f 秒）" % (a, b[0], b[1]) for a, b in q), av, len(P)))
