# -*- coding: utf-8 -*-
"""β ビットの整理: 前と後の画素の差（同じ框）を、同じビルドどうしの差（揺れの床）と並べる。
   前 = f2_bits_before（畳む前のビルド・A = 既定 / B = 可動橋の資産を全部切）
   後 = f2_bits_after（畳んだビルド・A = 新しい既定〔台地 案 2〕/ B1 = 台地だけ前〔MesaFarR 2.0〕/ B2 = B1 + 可動橋の資産を全部切）
   揺れの床 = 前の A と前の A2（同じラン・約 10 秒あと）/ 前の A と f1_rock1 の A（同じビルドの別のラン）
   指標 = 画素ごとの RGB の差の最大が 24 を越える画素の割合（%）と平均の差（0〜255）"""
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BD = "C:/xgear_tools/board"
FR = ["brC", "brN", "brE", "brTop", "topC", "arcS", "ttl", "isl", "pdT"]


def img(run, fr, st):
    g = [p for p in glob.glob("%s/%s/frame_*_%s_%s.png" % (BD, run, fr, st)) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (fr, st)]
    return np.asarray(Image.open(g[0]).convert("RGB"), np.int16) if g else None


def d(a, b):
    if a is None or b is None:
        return None
    m = np.abs(a - b).max(2)
    return 100.0 * float((m > 24).mean()), float(np.abs(a - b).mean())


def fmt(x):
    return "     —     " if x is None else "%5.2f%%/%4.1f" % x


rows = []
print("框     | 揺れ: 前A↔前A2 | 揺れ: 前A↔別ランA | 本題: 後B1↔前A | 陽性: 後B1↔後B2 | 全部切どうし: 後B2↔前B | 台地: 後A↔後B1")
worst = []
for fr in FR:
    bA, bA2, bB = img("f2_bits_before", fr, "A"), img("f2_bits_before", fr, "A2"), img("f2_bits_before", fr, "B")
    aA, aB1, aB2 = img("f2_bits_after", fr, "A"), img("f2_bits_after", fr, "B1"), img("f2_bits_after", fr, "B2")
    oA = img("f1_rock1", fr, "A")
    r = [d(bA, bA2), d(bA, oA), d(aB1, bA), d(aB1, aB2), d(aB2, bB), d(aA, aB1)]
    rows.append((fr, r))
    print("%-6s | %s | %s | %s | %s | %s | %s" % (fr, *[fmt(x) for x in r]))
    floor = max(x[0] for x in (r[0], r[1]) if x is not None)
    worst.append((fr, r[2][0] if r[2] else None, floor, r[3][0] if r[3] else None))
print()
for fr, main, floor, pos in worst:
    verdict = "✅ 揺れの床の内" if main is not None and main <= floor * 1.25 + 0.05 else "🔴 床より大きい（枚で見る）"
    print("[F2-PIX] %-6s 本題 %.2f%% ｜ 揺れの床 %.2f%% ｜ 陽性（可動橋を切る）%s ｜ %s" % (fr, main, floor, ("%.2f%%" % pos) if pos is not None else "—", verdict))
