# -*- coding: utf-8 -*-
"""β P2（Ric 2026-11-24・docs/78 §5u-1）: ガラスの板の濃さ = 「明るい結晶の前でも数字が読める最小」を枚から数で決める。

  板の上の字の無い所（点の外側の翼・味方の板の右の端）の画素から、板の後ろの明るさを逆に求める
    見える色 = 後ろ × (1 − α) + 板の色 × α（線形の色）→ 後ろ = (見える色 − 板の色 × α) ÷ (1 − α)
  その後ろの明るさ（枚ごとの上位 90%）に対して、α を変えたときの字とのコントラスト比（WCAG の式）を出す:
    時計（白・大きい字）・点（チームの色・大きい字）= 3 : 1 以上（大きい字の AA）/ 名前（白・小さい字）= 4.5 : 1 以上
  🔴 字には暗い縁（1〜2 画素）がある = この物差しは縁を数えない分だけ厳しい側

  py -3 -X utf8 tools/look/beta/ui/glass_alpha.py <枚の dir> [--prefix g1_ --alpha 0.40]
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image

PLATE = np.array([0.010, 0.016, 0.045])   # 板の色（XGearCCHUDLook.cpp の LGlass と同じ = 線形）


def lin(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lum(rgb_lin):
    return 0.2126 * rgb_lin[..., 0] + 0.7152 * rgb_lin[..., 1] + 0.0722 * rgb_lin[..., 2]


def ratio(l1, l2):
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


# 字の無い窓（画面の比）: 上の板の左右の翼の外側・味方の板の右の端
WINS = {
    "上の板（左の翼）": (0.356, 0.016, 0.392, 0.058),
    "上の板（右の翼）": (0.608, 0.016, 0.644, 0.058),
    "味方の板（右の端）": (0.112, 0.020, 0.140, 0.040),
}
# 字の色（線形の輝度）: 白 = 1.0 / 味方の青を白へ 30% 寄せた色 / 相手の赤を白へ 30% 寄せた色（XGearCCCfg::TeamColor の代表 = 枚から読んだ値の近似）
TEXT = {"時計（白・大きい字 3:1）": (1.0, 3.0), "点（チームの色・大きい字 3:1）": (0.36, 3.0), "名前（白・小さい字 4.5:1）": (0.90, 4.5)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--prefix", default="g1_")
    ap.add_argument("--alpha", type=float, default=0.40)
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.dir, a.prefix + "*.png")))
    if not files:
        print("🔴 枚が無い（0 件 = 空振りの合格にしない）")
        return 2
    worst = {k: 0.0 for k in WINS}
    worst_f = {k: "" for k in WINS}
    for f in files:
        im = np.asarray(Image.open(f).convert("RGB")).astype(np.float32)
        H, W = im.shape[:2]
        L = lin(im)
        for k, (x0, y0, x1, y1) in WINS.items():
            p = L[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)].reshape(-1, 3)
            bg = (p - PLATE * a.alpha) / max(1e-3, 1.0 - a.alpha)
            lb = float(np.percentile(lum(np.clip(bg, 0, 1)), 90))
            if lb > worst[k]:
                worst[k], worst_f[k] = lb, os.path.basename(f)
    print("[GLASS-ALPHA] 枚 %d（%s・撮った時の α %.2f）" % (len(files), a.prefix, a.alpha))
    for k in WINS:
        print("  %s: 板の後ろの明るさ（最も明るい枚 %s・上位 90%%）= 輝度 %.3f" % (k, worst_f[k], worst[k]))
    lb = max(worst.values())
    pl = float(lum(PLATE[None, :])[0])
    print("  最も明るい後ろ = 輝度 %.3f → α ごとの板の輝度とコントラスト比:" % lb)
    need = {}
    for al in [x / 100.0 for x in range(10, 81, 5)]:
        lp = lb * (1 - al) + pl * al
        cells = []
        for t, (lt, thr) in TEXT.items():
            r = ratio(lt, lp)
            cells.append("%s %.1f%s" % (t.split("（")[0], r, "" if r >= thr else " ✕"))
            if r >= thr and t not in need:
                need[t] = al
        print("    α %.2f ｜ 板の輝度 %.3f ｜ %s" % (al, lp, " ・ ".join(cells)))
    print("  読める最小の α: " + " ・ ".join("%s = %.2f" % (t, need.get(t, float("nan"))) for t in TEXT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
