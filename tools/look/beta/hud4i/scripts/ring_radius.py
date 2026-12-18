# -*- coding: utf-8 -*-
"""HUD4i: 試合開始の合図（帯）の広がる輪の半径を枚から測る。中心 (960, 275.4)（1080p）。
  輪 = LArc（XGearCCHUDLook.cpp:1423-1427）: R = Is·(0.80 + 1.60·fmod(Age·0.80 + 0.5k, 1))・Is = H·0.060 = 64.8
  測り方 = 角度で平均した明るさの r の分布（0.1 px 刻み・双線形）から、輪の前後の線形の下地を引いた山の重心。
  使い方: py -3 -X utf8 ring_radius.py <名前=枚の道> ...
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

CX, CY, IS = 960.0, 0.255 * 1080.0, 0.060 * 1080.0


def profile(p, r0, r1, step=0.1):
    im = np.asarray(Image.open(p).convert("RGB")).astype(np.float64)
    lum = im.mean(axis=2)
    rs = np.arange(r0, r1 + 1e-6, step)
    th = np.deg2rad(np.arange(0, 360, 0.5))
    # 輪の上と下は 3D の光の輪・得点板に近い = 左右の ±60° だけ使う
    keep = (np.abs(np.cos(th)) > 0.5)
    th = th[keep]
    out = []
    for r in rs:
        xs, ys = CX + r * np.cos(th), CY + r * np.sin(th)
        out.append(ndimage.map_coordinates(lum, [ys - 0.5, xs - 0.5], order=1).mean())
    return rs, np.array(out)


def centroid(rs, v, lo, hi):
    m = (rs >= lo) & (rs <= hi)
    # 下地 = 窓の両端 1.5 px の平均を結ぶ線
    a = v[m][:15].mean(); b = v[m][-15:].mean()
    base = np.linspace(a, b, m.sum())
    w = np.clip(v[m] - base, 0, None)
    return float((rs[m] * w).sum() / max(w.sum(), 1e-9)), float(w.max())


def age_from_r(r, k):
    ph = (r / IS - 0.80) / 1.60
    return ((ph - 0.5 * k) % 1.0) / 0.80   # 1.25 秒の周期の中の位置（Age = これ + 1.25·n）


def main():
    for arg in sys.argv[1:]:
        nm, p = arg.split("=", 1)
        rs, v = profile(p, 70.0, 150.0)
        r1, h1 = centroid(rs, v, 77.0, 91.0)      # 内の輪（k = 1）
        r0, h0 = centroid(rs, v, 128.0, 143.0)    # 外の輪（k = 0・薄い）
        print("%-22s 内の輪 R = %7.3f px（山 %.1f）→ 周期の中の Age = %.4f 秒 ｜ 外の輪 R = %7.3f px（山 %.1f）→ %.4f 秒" % (nm, r1, h1, age_from_r(r1, 1), r0, h0, age_from_r(r0, 0)))


if __name__ == "__main__":
    main()
