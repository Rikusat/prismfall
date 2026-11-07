# -*- coding: utf-8 -*-
"""L-A ビット 2（docs/80 §6.3 = LUT は色の最後の仕上げ）: UE の 256×16 の LUT（16 枚 × 16×16・sRGB の値の表）を作る。

  🔴 合わせるのは「色の性格」だけ（彩度と色相の偏り）。明るさは露出とトーンカーブ（ビット 1・128）の仕事 = LUT では動かさない（L* は不変）。
  変換（Lab）:
    ① 主色の帯（色相 195〜320° = la_masks の main_hues）の彩度 × gain_main（参照の環の彩度 ÷ 製品の環の彩度・上限 1.25）
    ② 影（L* < 40）を藍へ寄せる（b* を下げ a* を少し上げる・暗いほど強い = split toning）= 参照動画の「青〜藍に寄せた黒」
    ③ 🔴 赤〜橙（色相 330〜60° = 赤のチーム色・夕暮れの太陽）は守る（重み 0）= R-3（チーム色は読める）・夕暮れの暖かい西
  出力: data/look/LUT_<名前>_v1.png（+ 恒等の LUT_ID.png = 陰性対照 = これを掛けて画素が変わらないこと）
  使い方: py -3 -X utf8 tools/look/la_lut.py --name CC --gain-main 1.15 --shadow 6
"""
import argparse
import os

import numpy as np
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
Mi = np.linalg.inv(M)
WP = np.array([0.9505, 1.0, 1.089])


def to_lab(srgb):
    xyz = srgb_to_lin(srgb) @ M.T / WP
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def from_lab(lab):
    fy = (lab[..., 0] + 16) / 116
    fx = fy + lab[..., 1] / 500
    fz = fy - lab[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f ** 3 > 0.008856, f ** 3, (f - 16 / 116) / 7.787) * WP
    return lin_to_srgb(xyz @ Mi.T)


def neutral():
    r = np.arange(16) / 15.0
    img = np.zeros((16, 256, 3))
    for b in range(16):
        for g in range(16):
            img[g, b * 16:(b + 1) * 16, 0] = r
            img[g, b * 16:(b + 1) * 16, 1] = g / 15.0
            img[g, b * 16:(b + 1) * 16, 2] = b / 15.0
    return img


def grade(img, gain_main, shadow):
    lab = to_lab(img)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    hue = (np.degrees(np.arctan2(b, a)) + 360) % 360
    # Lab の色相 → 帯の重み（主色 = 青〜藍〜菫 ≈ Lab の色相 260〜320°・赤〜橙 ≈ 0〜70° と 340〜360° は守る）
    def band(h, lo, hi, soft=20.0):
        w = np.clip((h - lo) / soft, 0, 1) * np.clip((hi - h) / soft, 0, 1)
        return w
    w_main = band(hue, 230.0, 330.0)
    protect = np.maximum(band(hue, -40.0, 75.0), band(hue, 320.0, 400.0))
    g = 1.0 + (gain_main - 1.0) * w_main * (1.0 - protect)
    a2, b2 = a * g, b * g
    # 影を藍へ（L* < 40・暗いほど強い・無彩色に近い所ほど効く = 色のある所は色相を保つ）
    t = np.clip(1.0 - L / 40.0, 0, 1) * np.clip(1.0 - C / 30.0, 0, 1) * (1.0 - protect)
    a2 = a2 + 0.35 * shadow * t
    b2 = b2 - shadow * t
    out = from_lab(np.stack([L, a2, b2], -1))
    return np.clip(out, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--gain-main", type=float, default=1.15)
    ap.add_argument("--shadow", type=float, default=6.0)
    a = ap.parse_args()
    n = neutral()
    d = os.path.join(REPO, "data", "look")
    Image.fromarray((n * 255 + 0.5).astype(np.uint8)).save(os.path.join(d, "LUT_ID.png"))
    gimg = grade(n, a.gain_main, a.shadow)
    p = os.path.join(d, "LUT_%s_v1.png" % a.name)
    Image.fromarray((gimg * 255 + 0.5).astype(np.uint8)).save(p)
    dl = np.abs(to_lab(gimg)[..., 0] - to_lab(n)[..., 0])
    print("[LA-LUT] %s: 主色の帯の彩度 ×%.2f・影の藍 %.1f ｜ L* の変化 最大 %.2f（🔴 明るさは動かさない）→ %s（+ 恒等 LUT_ID.png）" % (a.name, a.gain_main, a.shadow, dl.max(), p))


if __name__ == "__main__":
    main()
