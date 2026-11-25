# -*- coding: utf-8 -*-
"""β F3（2026-11-26）: 既定（組んだ下書きは切）の見えが前のビルドと同じかを画素で比べる + 入れた状態が変わること（陽性対照）。
   前 = C:/xgear_tools/board/f2_bits_after（2026-11-25 夜の既定 = 前のビルド・A）
   今 = C:/xgear_tools/board/<引数 1>（f3_cap.sh f3 = 今夜のビルド・A = 既定 / B = xgear.CCKitAsset 1606381815）
   揺れの床 = 前の A と前の A2（同じラン・約 10 秒あと）/ 今の A と今の A2
   指標 = 画素ごとの RGB の差の最大が 24 を越える画素の割合（%）と平均の差（0〜255）= f2_pixdiff.py と同じ
   py -3 -X utf8 tools/look/beta/board/f3_pixdiff.py <今のラン名>"""
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BD = "C:/xgear_tools/board"
FR = ["brC", "brN", "brE", "brTop", "topC", "arcS", "ttl", "isl", "pdT"]
NEW_ONLY = ["hS", "eyNE", "hP", "bar", "plin"]
RUN = sys.argv[1] if len(sys.argv) > 1 else "f3_cap1"
REF = sys.argv[2] if len(sys.argv) > 2 else "f2_bits_after"      # 前のラン（既定 = 前の版。f3 のランを渡すと同じ順の框を全部比べる = 2026-11-26 06:xx 足した）
if REF.startswith("f3_"):
    FR, NEW_ONLY = FR + NEW_ONLY, []


def img(run, fr, st):
    g = [p for p in glob.glob("%s/%s/frame_*_%s_%s.png" % (BD, run, fr, st)) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (fr, st)]
    return np.asarray(Image.open(sorted(g)[0]).convert("RGB"), np.int16) if g else None


def diff(a, b):
    if a is None or b is None or a.shape != b.shape:
        return None
    d = np.abs(a - b).max(2)
    return float((d > 24).mean() * 100.0), float(np.abs(a - b).mean())


def fmt(r):
    return "—" if r is None else "%.2f%%（平均 %.2f）" % r


def main():
    print("[F3-PIX] 前 = %s・今 = %s" % (REF, RUN))
    print("[F3-PIX] 框 ｜ 本題 前の A ↔ 今の A（既定どうし）｜ 揺れの床 前 A ↔ 前 A2・今 A ↔ 今 A2 ｜ 陽性対照 今 A ↔ 今 B（組んだ下書きを入れた）")
    worst, floor_max = 0.0, 0.0
    for fr in FR:
        pa, pa2 = img(REF, fr, "A"), img(REF, fr, "A2")
        na, na2, nb = img(RUN, fr, "A"), img(RUN, fr, "A2"), img(RUN, fr, "B")
        r, f1, f2, pos = diff(pa, na), diff(pa, pa2), diff(na, na2), diff(na, nb)
        fl = max([x[0] for x in (f1, f2) if x] or [0.0])
        floor_max = max(floor_max, fl)
        if r:
            worst = max(worst, r[0])
        print("  %-6s ｜ %s ｜ %s・%s ｜ %s%s" % (fr, fmt(r), fmt(f1), fmt(f2), fmt(pos),
                                              "" if (r and fl and r[0] <= max(fl, 0.05)) or (r and r[0] <= 0.05) else "  ⚠ 本題が揺れの床より大きい"))
    for fr in NEW_ONLY:
        na, na2, nb = img(RUN, fr, "A"), img(RUN, fr, "A2"), img(RUN, fr, "B")
        print("  %-6s ｜ （前の版に無い框）｜ —・%s ｜ %s" % (fr, fmt(diff(na, na2)), fmt(diff(na, nb))))
    print("[F3-PIX] 本題の最大 %.2f%% ／ 揺れの床の最大 %.2f%%" % (worst, floor_max))


if __name__ == "__main__":
    main()
