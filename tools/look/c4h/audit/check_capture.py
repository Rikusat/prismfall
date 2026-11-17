# -*- coding: utf-8 -*-
"""監査の枚の確かめ（撮った後・批評役へ渡す前）: 框ごとに A 対 A2（同じ状態 = 小さいはず）/ A 対 B1（組み込み前 = 資産の写る框で大きいはず）/
A 対 B2（倒れた）/ A 対 B4（途中 = 大きいはず）の画素の差（輝度の平均の絶対差）。r0 は撮影の口が解けず立った姿が 41° のままだった = この表で見つけた。
  py -3 -X utf8 check_capture.py <撮った枚の dir>"""
import glob
import os
import sys

from PIL import Image, ImageChops, ImageStat

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
D = sys.argv[1]
names = sorted({os.path.basename(p).split("_", 2)[2].rsplit("_", 1)[0] for p in glob.glob(os.path.join(D, "frame_*_*.png"))})


def g(n, s):
    h = glob.glob(os.path.join(D, "frame_*_%s_%s.png" % (n, s)))
    return Image.open(h[0]).convert("L") if len(h) == 1 else None


bad = 0
print("| 框 | A↔A2 | A↔B1 前 | A↔B2 倒れた | A↔B4 途中 | 判定 |")
for n in names:
    a = g(n, "A")
    if a is None:
        continue
    d = {}
    for s in ("A2", "B1", "B2", "B4"):
        b = g(n, s)
        d[s] = ImageStat.Stat(ImageChops.difference(a, b)).mean[0] if b is not None else float("nan")
    ok = d["A2"] <= 1.0 and d["B4"] > 2.0 * max(d["A2"], 0.3)
    bad += 0 if ok else 1
    print("| %s | %.2f | %.2f | %.2f | %.2f | %s |" % (n, d["A2"], d["B1"], d["B2"], d["B4"], "✅" if ok else "🔴"))
print("🔴 %d 框（A↔A2 > 1.0 = 状態が戻っていない / 途中が立った姿と同じ）" % bad if bad else "✅ 全框: 立った姿が戻り、途中が立った姿と違う")
