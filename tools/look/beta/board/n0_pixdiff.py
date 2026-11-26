# -*- coding: utf-8 -*-
"""β 夜 段 0（Ric 2026-11-26 = 組んだ下書きを既定にした）: 新しい既定の見えが「前に入れて見た状態」と同じか・前の既定の数で元の見えへ戻るかを画素で比べる。
   前 = C:/xgear_tools/board/f3_cap5（A = 前の既定 −1 = 組んだ下書きを切 / B = xgear.CCKitAsset 1606381815）
   今 = C:/xgear_tools/board/<引数 1>（n_cap.sh n0: A = xgear.CCKitAsset 1136619767 = 前の既定 / B = 新しい既定 −1）= 同じ框・同じ順・同じ時刻の枠
   本題 = 今の B ↔ 前の B（新しい既定 = 前に入れて見た状態）・今の A ↔ 前の A（前の既定の数 = 前の見え）
   揺れの床 = 同じランの A ↔ A2 / 陽性対照 = 今の A ↔ 今の B（切 ↔ 入 = 変わるはず）
   指標 = 画素ごとの RGB の差の最大が 24 を越える画素の割合（%）= f3_pixdiff.py と同じ
   py -3 -X utf8 tools/look/beta/board/n0_pixdiff.py <今のラン名> [前のラン名]"""
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BD = "C:/xgear_tools/board"
FR = ["ttl", "topC", "hS", "arcS", "eyNE", "hP", "bar", "hatch", "brE", "plin", "isl", "brC", "brN", "brTop", "pdT", "cbS", "cbS2"]
RUN = sys.argv[1]
REF = sys.argv[2] if len(sys.argv) > 2 else "f3_cap5"


def img(run, fr, st):
    g = [p for p in glob.glob("%s/%s/frame_*_%s_%s.png" % (BD, run, fr, st)) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (fr, st)]
    return np.asarray(Image.open(sorted(g)[0]).convert("RGB"), np.int16) if g else None


def diff(a, b):
    if a is None or b is None or a.shape != b.shape:
        return None
    return float((np.abs(a - b).max(2) > 24).mean() * 100.0)


def f(v):
    return "   —  " if v is None else "%6.2f" % v


def main():
    print("[N0-PIX] 前 = %s・今 = %s ｜ 数 = 差の大きい画素の割合 %%" % (REF, RUN))
    print("  框     ｜ 今 B ↔ 前 B（新しい既定 = 前の入）｜ 今 A ↔ 前 A（前の既定の数 = 前の切）｜ 揺れの床（前 A↔A2・今 A↔A2）｜ 陽性対照 今 A ↔ 今 B")
    w_on = w_off = fl_max = 0.0
    n = n_pos = 0
    for fr in FR:
        pa, pa2, pb = img(REF, fr, "A"), img(REF, fr, "A2"), img(REF, fr, "B")
        na, na2, nb = img(RUN, fr, "A"), img(RUN, fr, "A2"), img(RUN, fr, "B")
        on, off, f1, f2, pos = diff(nb, pb), diff(na, pa), diff(pa, pa2), diff(na, na2), diff(na, nb)
        if on is None or off is None:
            print("  %-6s ｜ 🔴 枚が無い" % fr)
            continue
        n += 1
        fl = max(v for v in (f1, f2) if v is not None)
        w_on, w_off, fl_max = max(w_on, on), max(w_off, off), max(fl_max, fl)
        n_pos += 1 if (pos is not None and pos > max(4.0 * fl, 0.3)) else 0
        print("  %-6s ｜ %s ｜ %s ｜ %s・%s ｜ %s" % (fr, f(on), f(off), f(f1), f(f2), f(pos)))
    print("[N0-PIX] 框 %d ｜ 今 B ↔ 前 B 最大 %.2f%%・今 A ↔ 前 A 最大 %.2f%% ｜ 揺れの床の最大 %.2f%% ｜ 陽性対照（切 ↔ 入で変わった框）%d / %d"
          % (n, w_on, w_off, fl_max, n_pos, n))


main()
