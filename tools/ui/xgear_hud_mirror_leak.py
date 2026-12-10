# -*- coding: utf-8 -*-
"""xgear_hud_mirror_leak.py — 鏡の旗の漏れ（網の監査 tune5 c1・直してから）の再現と直しの確かめ。

使い方: py -3 -X utf8 tools/ui/xgear_hud_mirror_leak.py <直す前の枚の dir> <直した後の枚の dir> [並べた画の出力.jpg]
台本 = tools/look/beta/tune5/scripts/t5_leak.txt（枚 hm_lk_all = 自チーム赤・全部 / hm_lk_hide1 = 得点の帯の群を隠した / hm_lk_blue_all・hm_lk_blue_hide1 = 自チーム青）

測る物（dir ごと）:
  自機の板の所（画面の左 28%・下 20% = 得点の帯の次に LPart で描く板 U86）で、「全部」と「隠した」が違う画素の数（しきい値 = 色の差 24）と、その箱。
  （画面の全部で数えると、世界の揺れ = 真ん中の機体と床の照り返しが 6〜7 万画素あって埋もれた = 初めの版の誤り）
  鏡の旗が漏れていれば、隠した枚で別の板が左右の鏡で描かれる = 帯の外に大きな差が出る。漏れていなければ、世界の揺れだけ。
  陰性対照 = 自チーム青（鏡なし）の同じ差 = 世界の揺れの大きさ。
判定: 直す前 = 赤の差が青の差の 5 倍より大きい（再現した）/ 直した後 = 赤の差が青の差の 2 倍以内（消えた）。
"""
import os
import sys

import numpy as np
from PIL import Image

DIFF = 24
REG = (0.28, 0.80)   # 見る所 = 画面の左 28%・下 20%（自機の板 U86 = 得点の帯の次に LPart で描く板）


def load(d, n):
    return np.asarray(Image.open(os.path.join(d, n + ".png")).convert("RGB")).astype(np.int16)


def outside_diff(d, a, b):
    A, B = load(d, a), load(d, b)
    h, w = A.shape[:2]
    m = (np.abs(A - B).max(axis=2) > DIFF)
    m[: int(h * REG[1])] = False   # 自機の板の所だけ（画面の左下）= 世界の揺れ（真ん中の機体・空・床の照り返し）を入れない
    m[:, int(w * REG[0]):] = False
    ys, xs = np.nonzero(m)
    box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
    return int(m.sum()), box, (w, h)


def main():
    d0, d1 = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else None
    res = {}
    for tag, d in (("直す前", d0), ("直した後", d1)):
        r, rb, sz = outside_diff(d, "hm_lk_all", "hm_lk_hide1")
        b, bb, _ = outside_diff(d, "hm_lk_blue_all", "hm_lk_blue_hide1")
        res[tag] = (r, rb, b, bb)
        print("[MIRROR-LEAK] %s（%d × %d）: 自チーム赤 = 自機の板の所の差 %d 画素（箱 %s）｜ 自チーム青（陰性対照）= %d 画素（箱 %s）" % (tag, sz[0], sz[1], r, rb, b, bb))
    r0, _, b0, _ = res["直す前"]
    r1, _, b1, _ = res["直した後"]
    ok0 = r0 > 5 * max(b0, 50)
    ok1 = r1 <= 2 * max(b1, 50)
    print("[MIRROR-LEAK] %s 直す前に再現した（赤 %d > 5 × 青 %d）" % ("✅" if ok0 else "🔴", r0, max(b0, 50)))
    print("[MIRROR-LEAK] %s 直した後に消えた（赤 %d ≤ 2 × 青 %d）" % ("✅" if ok1 else "🔴", r1, max(b1, 50)))
    if out:
        ims = [Image.open(os.path.join(d, "hm_lk_hide1.png")).convert("RGB") for d in (d0, d1)]
        w, h = ims[0].size
        sh = Image.new("RGB", (w * 2 + 8, h), (20, 20, 24))
        sh.paste(ims[0], (0, 0))
        sh.paste(ims[1], (w + 8, 0))
        sh = sh.resize((sh.width // 2, sh.height // 2), Image.LANCZOS)
        sh.save(out, quality=88)
        print("[MIRROR-LEAK] 並べた画 = %s（左 = 直す前・右 = 直した後・どちらも自チーム赤で得点の帯の群を隠した枚）" % out)
    return 0 if (ok0 and ok1) else 1


if __name__ == "__main__":
    sys.exit(main())
