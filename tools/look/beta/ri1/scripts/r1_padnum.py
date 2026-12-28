# -*- coding: utf-8 -*-
"""本作成 1 回目 C（加速パネル）の基準を画素で数える: r1_padnum.py <昼の置き場> <夜の置き場>
  C-8  チームの色が無い = 自分の物（P5）と敵の物（P6）で、パネル無しの枚（P0・同じ所・同じ秒）から変わった画素の、足された光の色相（15〜55 度か、彩度 0.15 以下）
  C-9  味方の目と敵の目で同じ = P5 と P6（同じ場所・同じ向き・同じ目・同じ秒）の差が、揺れ（P0 の別の秒どうし）と同じくらい
  撮り = cap.sh <札> <day|night> P0,P5,P6 --hud 0
"""
import sys
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])


def lin(p):
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def lab(l):
    x = l @ M.T / np.array([.9505, 1, 1.089]); f = np.where(x > 0.008856, np.cbrt(np.maximum(x, 1e-9)), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def hsv(rgb):
    mx = rgb.max(-1); mn = rgb.min(-1); d = np.maximum(mx - mn, 1e-9); r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0.0)


BOX = (200, 120, 1720, 1000)
ME = (690, 640, 1240, 1080)   # 自機
for sky, d in (("昼", sys.argv[1]), ("夜", sys.argv[2])):
    m = np.zeros((1080, 1920), bool); m[BOX[1]:BOX[3], BOX[0]:BOX[2]] = True; m[ME[1]:ME[3], ME[0]:ME[2]] = False
    zero = [lin("%s/P0_%04d.jpg" % (d, i)) for i in range(5)]; Z = [lab(a) for a in zero]
    nz = np.mean([np.sqrt(((Z[i] - Z[i + 1]) ** 2).sum(-1))[m].mean() for i in range(4)])
    LA = {}
    for sc, nm in (("P5", "自分の物"), ("P6", "敵の物")):
        LA[sc] = []
        for i in (1, 3):
            a = lin("%s/%s_%04d.jpg" % (d, sc, i)); L = lab(a); LA[sc].append(L)
            de = np.sqrt(((L - Z[i]) ** 2).sum(-1)); k = m & (de > 12); up = k & (a.max(-1) > zero[i].max(-1) + 0.03); dn = k & ~up
            h, s = hsv(np.maximum(a - zero[i], 0.0)); hk, sk = h[up], s[up]
            ok = ((hk >= 15) & (hk <= 55)) | (sk <= 0.15); bl = (sk > 0.15) & (hk > 170) & (hk < 270); rd = (sk > 0.15) & ((hk < 12) | (hk > 335))
            h2, s2 = hsv(a); hd, sd = h2[dn], s2[dn]
            print("C-8 %s %s: 変わった画素 %.1f 万 ｜ 明るくなった %.1f 万 = 足された光 温かい白 %.1f%%・青 %.2f%%・赤 %.2f%% ｜ 暗くなった %.1f 万 = 濃い青 %.2f%%・濃い赤 %.2f%%" % (sky, nm, k.sum() / 1e4, up.sum() / 1e4, 100 * ok.mean() if up.any() else 0, 100 * bl.mean() if up.any() else 0, 100 * rd.mean() if up.any() else 0, dn.sum() / 1e4, 100 * ((sd > 0.45) & (hd > 170) & (hd < 262)).mean(), 100 * ((sd > 0.45) & ((hd < 12) | (hd > 335))).mean()))
    d1 = np.sqrt(((LA["P5"][0] - LA["P6"][0]) ** 2).sum(-1))[m]; d2 = np.sqrt(((LA["P5"][1] - LA["P6"][1]) ** 2).sum(-1))[m]; j = np.sqrt(((LA["P5"][0] - LA["P5"][1]) ** 2).sum(-1))[m]; pz = np.sqrt(((LA["P5"][0] - Z[1]) ** 2).sum(-1))[m]
    print("C-9 %s: 同じ秒の 自分の物 − 敵の物 = ΔE 平均 %.2f・%.2f ／ 揺れ（パネル無しの別の秒どうし）%.2f ／ 同じ物の 0.8 秒ちがい %.2f ／ 陽性対照（パネル有り − 無し）%.2f" % (sky, d1.mean(), d2.mean(), nz, j.mean(), pz.mean()))
