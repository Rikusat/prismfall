# -*- coding: utf-8 -*-
"""C-4H: 縁の試験（xgear.CCRig 12）の 1 行の要約。 py -3 -X utf8 edge_sum.py <log>"""
import io, re, sys
sys.stdout.reconfigure(encoding="utf-8")
L = io.open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
rows = {}
for l in L:
    m = re.search(r"\[CC-EDGE\] 機体 (\S+) ｜ (外縁|内縁) へ\s*(\d+)°.*｜ (\S.*?) ｜ 当たる前 (-?[\d.]+) → 1 秒の内の最小 (-?[\d.]+) m/s（保った割合 (-?\d+)%）→ 2 秒後 (-?[\d.]+) m/s .*落下 (\d+)", l)
    if m:
        rows.setdefault(m.group(2), []).append((int(m.group(3)), m.group(5), m.group(7), m.group(8), m.group(9), "届かず" if "届かなかった" in m.group(4) else ""))
for k, v in rows.items():
    print(k + ": " + " / ".join("%d°: %s m/s → %s%%（2 秒後 %s）%s%s" % (a, b, c, d, " 落下 " + e if e != "0" else "", " " + f if f else "") for a, b, c, d, e, f in sorted(v)))
for l in L:
    if "[CC-EDGE] 総括" in l: print(l.split("[CC-EDGE] ", 1)[1][:200])
