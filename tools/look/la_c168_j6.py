# -*- coding: utf-8 -*-
"""L-A §1（C-168）: J6 の構図（外環の西の門 ge・南東 ose・東の脚 d3m）で、合格した見え（A）と直した後（SunSpec 0.15）を並べ、
   走る面の白い塊の数と白い面積を枚の上に書く（Ric は次の確認で J6 だけ見る）。同じランの A/B（ラン 10）。
   使い方: py -3 -X utf8 tools/look/la_c168_j6.py <框の dir> --after B10 --out assets/preview/CC/LA_C168_J6.jpg
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "c2n", "kit"))
import la_export as E  # noqa: E402
from la_white_src import blobs  # noqa: E402
from la_white_fine import dil  # noqa: E402
from ue_mark_frac import _lab, marked  # noqa: E402


def f(d, n, s):
    return sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s))))[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--frames", default="ge,ose,d3m")
    ap.add_argument("--after", default="B10")
    ap.add_argument("--off", default="B2")
    ap.add_argument("--floor", default="B4")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    fr = [x for x in a.frames.split(",") if x]
    tw, th = 760, 428
    im = Image.new("RGB", (2 * tw + 12, len(fr) * (th + 8) + 50), E.NAVY)
    d = ImageDraw.Draw(im)
    d.text((14, 10), "J6（C-168）白い照り返し: 左 = 合格した見え / 右 = 太陽の specular × 0.15（床のビット・戻す = xgear.LAParam SunSpec=1）", fill=(255, 255, 255), font=E.font(21))
    for k, n in enumerate(fr):
        fm = dil(marked(f(a.dir, n, a.off), f(a.dir, n, a.floor)), 3)
        for j, st in enumerate(("A", a.after)):
            p = f(a.dir, n, st)
            lab = _lab(np.asarray(Image.open(p).convert("RGB")))
            w = (lab[..., 0] > 95) & (np.hypot(lab[..., 1], lab[..., 2]) < 6)
            nb = sum(1 for pts in blobs(w) if fm[pts[len(pts) // 2]])
            area = int((w & fm).sum())
            y = 50 + k * (th + 8)
            im.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (j * (tw + 12), y))
            d.rectangle((j * (tw + 12), y, j * (tw + 12) + 520, y + 34), fill=(6, 12, 30))
            d.text((j * (tw + 12) + 8, y + 6), "%s ｜ 走る面の白い塊 %d・白い面積 %d px" % (n, nb, area), fill=(255, 230, 120), font=E.font(20))
    im.save(a.out, quality=88)
    print("[LA-C168-J6] → %s" % a.out)


if __name__ == "__main__":
    main()
