# -*- coding: utf-8 -*-
"""xgear_hud_mark_bleed.py — 試合中の HUD の敵の印・体力の棒・暗い下敷きのはみ出し（U-1）を画素で測る（UE なし・数秒）。

  py -3 -X utf8 tools/ui/xgear_hud_mark_bleed.py <枚の dir>（hud_shot.sh の出力 = mk_<場面>_a.png・mk_<場面>_b.png・ue.log）

枚 = tools/look/beta/tune5/scripts/t5_hudmark.txt（実験のビルド = 印の箱を記録する口 xgear.CCHudMarkLog の在る版）。
  a = 印の大きさ 0.3 倍・b = 1.0 倍（同じ場面・0.4 秒おき）。a と b の差 = 印と棒と暗い下敷きの画素だけ（前の線の形は出てこない・小さい印は大きい印の箱の内）。
箱 = ログの「[CC-HUD] 印の箱 t=… 絵 x0 y0 x1 y1 棒 x0 y0 x1 y1 …」（b の枚を撮った時刻にいちばん近い行）。
数える所 = 絵の箱と棒の箱を合わせた四角を 4 画素ふくらませた外・14 画素ふくらませた内（下の辺より下は数えない = 敵の機体と括弧が在る）で、a と 24 より大きく違う画素。
証人 = 箱の内の違う画素 > 0。陰性対照 = 箱の左の外 8 画素に縦 9 画素の筋を足した写しを名指しする事。
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int32)


def measure(a, b, art, bar, streak=False):
    h, w = a.shape[:2]
    x0, y0 = min(art[0], bar[0]), min(art[1], bar[1])
    x1, y1 = max(art[2], bar[2]), max(art[3], bar[3])
    d = np.abs(b - a).max(axis=2)
    if streak:
        d = d.copy()
        yy = int((y0 + y1) / 2)
        d[max(0, yy - 4):yy + 5, max(0, int(x0) - 8)] = 90
    ys, xs = np.mgrid[0:h, 0:w]
    inner = (xs >= x0 - 4) & (xs < x1 + 4) & (ys >= y0 - 4) & (ys < y1 + 4)
    roi = (xs >= x0 - 14) & (xs < x1 + 14) & (ys >= y0 - 14) & (ys < y1 + 4)
    out = roi & ~inner
    core = (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
    return int((d[out] > 24).sum()), (int(d[out].max()) if out.any() else 0), int((d[core] > 24).sum()), int(out.sum())


def main():
    d = sys.argv[1]
    lines = open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace").read().splitlines()
    shots, boxes = {}, []
    for l in lines:
        m = re.search(r"\[CC-ROLE-SCRIPT\] t=([\d.]+) 試合 -?[\d.]+ 打つ: xgear\.CCVfxDo png:(mk_\w+)", l)
        if m:
            shots[m.group(2)] = float(m.group(1))
        m = re.search(r"\[CC-HUD\] 印の箱 t=([\d.]+) 絵 (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) 棒 (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) 倍 ([\d.]+) 幅 ([\d.]+) 距離 ([\d.]+)", l)
        if m:
            boxes.append([float(v) for v in m.groups()])
    if not boxes:
        print("[HUD-MARK-BLEED] 🔴 印の箱の行が無い（実験のビルド + xgear.CCHudMarkLog 1 で撮った枚か）")
        return 2
    bad = 0
    H = None
    print("敵の印・体力の棒・暗い下敷きのはみ出し（箱の 4 画素より外・14 画素の内・下の辺より上で、小さい印の枚と 24 より大きく違う画素）")
    names = sorted(os.path.basename(p)[3:-6] for p in glob.glob(os.path.join(d, "mk_*_b.png")))
    first = None
    for nm in names:
        pa, pb = os.path.join(d, "mk_%s_a.png" % nm), os.path.join(d, "mk_%s_b.png" % nm)
        tb = shots.get("mk_%s_b" % nm)
        if not os.path.exists(pa) or tb is None:
            print("  🔴 %s: a の枚か、撮った時刻の行が無い" % nm)
            bad += 1
            continue
        bx = min(boxes, key=lambda r: abs(r[0] - tb))
        a, b = load(pa), load(pb)
        H = a.shape[0]
        art, bar = bx[1:5], bx[5:9]
        n_out, mx, n_in, n_px = measure(a, b, art, bar)
        ok = n_out == 0 and n_in > 0 and abs(bx[0] - tb) < 0.3
        bad += 0 if ok else 1
        if first is None:
            first = (a, b, art, bar)
        print("  %s %-11s 箱の外の画素 %d（見た画素 %d・外の差の最大 %d）・箱の内の違う画素 %d（証人）｜ 絵の箱 x %.0f〜%.0f・y %.0f〜%.0f（幅 %.0f px・距離 %.0f m・絵の上の端 = 画面の上から %.3f H）・棒の箱 y %.0f〜%.0f" % (
            "✅" if ok else "🔴", nm, n_out, n_px, mx, n_in, art[0], art[2], art[1], art[3], bx[10], bx[11], art[1] / H, bar[1], bar[3]))
    if first:
        n_neg = measure(first[0], first[1], first[2], first[3], streak=True)[0]
        print("  陰性対照（箱の左の外 8 画素に縦 9 画素の筋を足した写し）: 箱の外の画素 %d → %s" % (n_neg, "✅ 名指しした" if n_neg >= 9 else "🔴 見落とした = 計器が甘い"))
        bad += 0 if n_neg >= 9 else 1
    print("[HUD-MARK-BLEED] %s（場面 %d）" % ("✅ 全部通った" if bad == 0 else "🔴 %d 行" % bad, len(names)))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
