# -*- coding: utf-8 -*-
"""β P2（Ric 2026-11-24・docs/78 §5v-2）: UI の面積を画素で数える（格子の計器 [CC-HUD-AREA] の確かめ = 2 通りで測る）。

  撮る口 4（xgear.CCShotPair 4・時間を止めた同じ瞬間）の枚: n_ = 前の見え / g_ = 後の見え / c_ と c2_ = HUD なし 2 枚
  UI の面積 = HUD ありと HUD なし（c_）で画素の色が変わった所の割合（どの色の成分でも差 > 閾）。
  🔴 床（陰性対照）= c_ と c2_（HUD なしの 2 枚・時間は止まっている）の差 = 時間の止めが効いていれば 0 に近い。床が大きい = 面積の数は使えない。
  中央の域 = 横 0.30〜0.70・縦 0.25〜0.75（格子の計器と同じ）。

  py -3 -X utf8 tools/look/beta/ui/hud_footprint.py <枚の dir> [--thr 20]
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def diff_mask(a, b, thr):
    return (np.abs(a - b).max(axis=2) > thr)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--thr", type=int, default=20)
    a = ap.parse_args()
    scenes = sorted(os.path.basename(p)[2:] for p in glob.glob(os.path.join(a.dir, "c_*.png")))
    if not scenes:
        print("🔴 c_ の枚が無い（0 件 = 空振りの合格にしない）")
        return 2
    rows = []
    for sc in scenes:
        c = load(os.path.join(a.dir, "c_" + sc))
        H, W = c.shape[:2]
        cy0, cy1, cx0, cx1 = int(0.25 * H), int(0.75 * H), int(0.30 * W), int(0.70 * W)
        r = {"scene": sc}
        for tag, pre in (("floor", "c2_"), ("before", "n_"), ("after", "g_")):
            p = os.path.join(a.dir, pre + sc)
            if not os.path.exists(p):
                r[tag] = None
                continue
            m = diff_mask(load(p), c, a.thr)
            r[tag] = (100.0 * m.mean(), 100.0 * m[cy0:cy1, cx0:cx1].mean())
        rows.append(r)
    print("[HUD-FOOTPRINT] %s ｜ 閾 %d ｜ 場面 %d" % (a.dir, a.thr, len(rows)))
    print("  場面                    床（c_ と c2_）   前（n_）全体 / 中央   後（g_）全体 / 中央")
    acc = {"floor": [], "before": [], "after": []}
    for r in rows:
        cells = []
        for tag in ("floor", "before", "after"):
            v = r[tag]
            cells.append("—" if v is None else "%5.1f%% / %4.1f%%" % v)
            if v is not None:
                acc[tag].append(v)
        print("  %-22s  %s   %s   %s" % (r["scene"][:22], cells[0], cells[1], cells[2]))
    for tag, nm in (("floor", "床"), ("before", "前"), ("after", "後")):
        if acc[tag]:
            m = np.array(acc[tag])
            print("  平均 %s: 全体 %.1f%%・中央の域 %.1f%%（中央値 全体 %.1f%%）" % (nm, m[:, 0].mean(), m[:, 1].mean(), float(np.median(m[:, 0]))))
    if acc["floor"] and np.array(acc["floor"])[:, 0].max() > 2.0:
        print("  🔴 床が 2% を越える枚がある = 時間の止めが効いていない枚がある（その枚の面積は使えない）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
