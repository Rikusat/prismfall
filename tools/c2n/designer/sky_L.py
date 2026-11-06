# -*- coding: utf-8 -*-
"""走行の框の空の L*（空の型抜きの中）: 全体の中央値・上 1/3 の中央値・遠景の型抜きの中の L* の p10 / p90（日向と影の差 = 山の陰影が見えるか）"""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit"))
import c2n_post as PO
d = sys.argv[1]
for nm in sys.argv[2:]:
    r = os.path.join(d, "render")
    im = np.asarray(Image.open(os.path.join(r, nm + ".png")).convert("RGB"))
    L = PO._lab(im)[0]
    H, W = L.shape
    sk = np.asarray(Image.open(os.path.join(r, nm + "__sky.png")).convert("L").resize((W, H), Image.NEAREST)) > 127
    far = np.asarray(Image.open(os.path.join(r, nm + "__far.png")).convert("L").resize((W, H), Image.NEAREST)) > 127
    top = np.zeros_like(sk); top[: H // 3] = True
    road = os.path.join(r, nm + "__road.png")
    print("%s %-4s 空 L* 中央値 %.1f（上 1/3 の空 %.1f・p90 %.1f）｜ 遠景 L* p10 %.1f / p50 %.1f / p90 %.1f（差 %.1f）" % (
        os.path.basename(d), nm, np.median(L[sk]), np.median(L[sk & top]), np.percentile(L[sk], 90),
        np.percentile(L[far], 10), np.median(L[far]), np.percentile(L[far], 90), np.percentile(L[far], 90) - np.percentile(L[far], 10)))
