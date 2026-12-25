# -*- coding: utf-8 -*-
"""RI1 段 4: 通信量の表（台帳 C-463）。形 A のクライアントの [CC-SKILLV] の上り・下りを、ランごとに並べる。
使い方: py -3 -X utf8 bw_table.py <名前=client.log のフォルダ> [...]
  窓 = 試合の 20〜80 秒。線 = 上り 6・下り 20 KB/s（docs/86 §9）。「かたまり」= 線を越えた行が 1.5 秒の内に続いた区間（試合の秒）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
R = re.compile(r"\[CC-SKILLV\] t=([0-9.]+) .*?上り (-?\d+) B/s・下り (-?\d+) B/s")
print("| ラン | 行 | 下り 平均 | 20〜60 秒 | 60〜80 秒 | 下り 最大 | 線 20 を越えた行 | 越えたかたまり（試合の秒）| 上り 最大 |")
print("|---|---|---|---|---|---|---|---|---|")
for a in sys.argv[1:]:
    nm, d = a.split("=", 1)
    rows = [(float(m.group(1)), int(m.group(2)), int(m.group(3))) for m in (R.search(l) for l in io.open(d + "/client.log", encoding="utf-8", errors="replace")) if m]
    w = [r for r in rows if 20 <= r[0] <= 80]
    if not w:
        print("| %s | 0 | 🔴 空振り |" % nm)
        continue
    mean = lambda xs: sum(xs) / max(len(xs), 1) / 1000.0
    over = [r[0] for r in w if r[2] > 20000]
    grp = []
    for t in over:
        if grp and t - grp[-1][1] < 1.5:
            grp[-1][1] = t
        else:
            grp.append([t, t])
    print("| %s | %d | %.2f | %.2f | %.2f | %.2f | %d（%.0f %%）| %s | %.2f |" % (
        nm, len(w), mean([r[2] for r in w]), mean([r[2] for r in w if r[0] < 60]), mean([r[2] for r in w if r[0] >= 60]), max(r[2] for r in w) / 1000.0,
        len(over), 100.0 * len(over) / len(w), "・".join("%.0f〜%.0f" % (x, y) for x, y in grp) or "—", max(r[1] for r in w) / 1000.0))
