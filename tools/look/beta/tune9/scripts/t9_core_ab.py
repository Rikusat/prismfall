# -*- coding: utf-8 -*-
"""tune9 段 1（docs/78 §5z-35）: コアの粒を消す前と後の白飛びの芯（画素の基準の数え方 = 自機の窓を除く）を 8 框の中央値で並べ、粒が芯に入れていた画素を数える。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_core_ab.py <前の枚の dir> <後の枚の dir> [--md out.md]

  芯の画素 = 空でない面で V > 0.95（tools/look/lb_gap.py の E1 と同じ）・自機の後ろから撮る框は自機の窓を除く（xgear_cc_freeze.py と同じ）。
  粒が芯に入れていた画素 = 前で芯・後で芯でない画素（同じ框・同じ位置）。逆（前で芯でない・後で芯）= 2 本の撮りの揺れの目安。
"""
import argparse
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tools", "look"))
import xgear_cc_freeze as F  # noqa: E402
import lb_gap as G  # noqa: E402


def core_mask(d, n):
    p, ip = F.frame_path(d, n, "A"), F.frame_path(d, n, "B")
    rgb, valid = G.load(p)
    cm = G.class_map(ip, (rgb.shape[1], rgb.shape[0]))
    sky = cm == 0
    if F.frame_kinds().get(n) == "chase":
        sky = sky.copy()
        sky[int(F.WIN_ROW0 * sky.shape[0]):, int(F.WIN_COL0 * sky.shape[1]):int(F.WIN_COL1 * sky.shape[1])] = True
    c = rgb.astype(np.float32) / 255.0
    v = c.max(-1)
    surf = valid & ~sky
    core = surf & (v > 0.95)
    e1 = G.metrics(rgb, valid, sky, None).get("E1_core_area", float("nan"))
    return core, surf, e1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--md", default="")
    ap.add_argument("--frames", default="", help="框の名前（カンマ区切り・既定 = 白飛びの芯の 8 框 AER）")
    a = ap.parse_args()
    rows = []
    for n in ([x for x in a.frames.split(",") if x] or F.AER):
        cb, sb, eb = core_mask(a.before, n)
        ca, sa, ea = core_mask(a.after, n)
        if cb.shape != ca.shape:
            print("🔴 大きさが違う %s" % n)
            return 2
        gone = int((cb & ~ca).sum())
        came = int((~cb & ca).sum())
        rows.append((n, eb, ea, int(cb.sum()), int(ca.sum()), gone, came, int(sb.sum())))
    out = ["| 框 | 前の芯 | 後の芯 | 前の芯の画素 | 後の芯の画素 | 前だけ芯（粒）| 後だけ芯（揺れ）|", "|---|---|---|---|---|---|---|"]
    for n, eb, ea, nb, na, g, c, s in rows:
        out.append("| %s | %.3f%% | %.3f%% | %d | %d | %d | %d |" % (n, eb * 100, ea * 100, nb, na, g, c))
    mb = float(np.median([r[1] for r in rows])) * 100
    ma = float(np.median([r[2] for r in rows])) * 100
    out.append("| **框の中央値** | **%.3f%%** | **%.3f%%** | — | — | 合計 %d | 合計 %d |" % (mb, ma, sum(r[5] for r in rows), sum(r[6] for r in rows)))
    txt = "\n".join(out)
    print(txt)
    if a.md:
        io.open(a.md, "w", encoding="utf-8").write(txt + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
