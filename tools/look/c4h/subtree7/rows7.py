# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 面の表（CRYSTAB.png）の「前の行」が前と同じか（後の表の先頭 N 行 = 前の表の N 行がビットまで同じ）と、足した行の数。
   py -3 -X utf8 rows7.py <前 CRYSTAB.png> <後 CRYSTAB.png> <kit の dir（crystal_gen2 を読む）>"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
a, b, kit = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, kit)
sys.path.insert(0, os.path.dirname(os.path.dirname(kit)))
import numpy as np  # noqa: E402
import crystal_gen2 as C2  # noqa: E402

A = C2.read_png16(a)
B = C2.read_png16(b)
n = A.shape[0]
same = A.shape[1] == B.shape[1] and B.shape[0] >= n and np.array_equal(A, B[:n])
diff = int((A != B[:n]).any(axis=(1, 2)).sum()) if B.shape[0] >= n and A.shape[1] == B.shape[1] else -1
print("[ROWS7] 前の表 %d 行 × %d 画素 ｜ 後の表 %d 行 × %d 画素 ｜ 後の先頭 %d 行 = 前の %d 行 %s（違う行 %d）｜ 足した行 %d" % (
    A.shape[0], A.shape[1], B.shape[0], B.shape[1], n, n, "✅ ビットまで同じ" if same else "🔴 違う", diff, B.shape[0] - n))
