# -*- coding: utf-8 -*-
"""C-2N-D: 見た目と当たりの照合（R-3 = 見た目 = 判定・敵対的レビュー 2 の作法）。

  当たり = 手続き生成の仮の形（xgear.CCKitAsset 0 の PX = 当たりの類の頂点の写し = 当たりと同じ形）/ 見た目 = 資産（31）。
  同じランのジオメトリ ID の枚（類ごとの単色・色相で類を読む = la_export の class_map）で、類ごとに
    はみ出し = 資産の画素のうち当たりの形の外（見えるのに当たらない）/ 欠け = 当たりの形の画素のうち資産が無い（見えないのに当たる）
  を数える（当たりの形の画素数に対する割合）。🔴 写り込みの違い（資産が大きいと後ろが隠れる）も含む = 画面の見えの差としてそのまま数える。
  py -3 -X utf8 tools/look/cc_r3_overlay.py <ランの dir> --proxy B4 --asset B2 --frames xcv,xcp,xpy,xgw,d1,d2m,d3m,d6 [--json out]
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import la_export as LE  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--proxy", default="B4")
    ap.add_argument("--asset", default="B2")
    ap.add_argument("--frames", default="xcv,xcp,xpy,xgw,d1,d2m,d3m,d6")
    ap.add_argument("--classes", default="COVER,TRIM")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    order = LE.CFG["geom_order"]
    out = {}
    print("[CC-R3] 見た目（資産 %s）と当たり（仮の形 = 当たりの写し %s）の照合 ｜ 割合 = 当たりの形の画素に対して" % (a.asset, a.proxy))
    for cls in a.classes.split(","):
        k = order.index(cls) + 1
        tot_p = tot_over = tot_under = 0
        rows = []
        for fr in a.frames.split(","):
            try:
                cp = LE.class_map(LE.frame(a.run, fr, a.proxy))
                ca = LE.class_map(LE.frame(a.run, fr, a.asset))
            except SystemExit:
                continue
            P, A = cp == k, ca == k
            n_p = int(P.sum())
            if n_p < 50 and int(A.sum()) < 50:
                continue
            over, under = int((A & ~P).sum()), int((P & ~A).sum())
            tot_p += n_p
            tot_over += over
            tot_under += under
            rows.append((fr, n_p, int(A.sum()), over, under))
        if not rows:
            print("  %s: 写っている框なし" % cls)
            continue
        out[cls] = {"frames": rows, "proxy_px": tot_p, "over": tot_over, "under": tot_under}
        print("  %s: 当たりの形 %d 画素・はみ出し %d（%.1f%%）・欠け %d（%.1f%%）｜ %s"
              % (cls, tot_p, tot_over, 100.0 * tot_over / max(1, tot_p), tot_under, 100.0 * tot_under / max(1, tot_p),
                 " ".join("%s(当 %d・見 %d・は %.0f%%・欠 %.0f%%)" % (fr, n_p, n_a, 100.0 * o / max(1, n_p), 100.0 * u / max(1, n_p))
                          for fr, n_p, n_a, o, u in rows)))
    if a.json:
        json.dump(out, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
