# -*- coding: utf-8 -*-
"""HUD4i: 基準の枚と今の枚の、覆いの外の生の差（差 > 24）の場所を、暗くした枚の上に桃色の印（半径 5 px の丸）で描く。複数の場面を 1 枚に並べる。
  使い方: py -3 -X utf8 changed_map.py <出す画> <組/場面=ランの置き場> ...   （1 場面 = 960 x 540 に縮めて 2 列で並べる）"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

BASE = "C:/UE/XGear5/Saved/Screenshots/XGearCCHudBaseline"


def font(sz):
    for f in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:  # noqa: BLE001
            pass
    return ImageFont.load_default()


def main():
    out = sys.argv[1]
    tiles = []
    F = font(20)
    for a in sys.argv[2:]:
        key, run = a.split("=", 1)
        grp, scene = key.split("/")
        A = np.asarray(Image.open(os.path.join(BASE, "%s_%s.png" % (grp, scene))).convert("RGB")).astype(np.int16)
        B = np.asarray(Image.open(os.path.join(run, "%s_s_1_start.png" % scene)).convert("RGB")).astype(np.int16)
        mk = np.asarray(Image.open(os.path.join(BASE, "mask_%s_%s.png" % (grp, scene))).convert("L")) > 127
        ch = (np.abs(A - B).max(axis=2) > 24) & ~mk
        n = int(ch.sum())
        lab, k = ndimage.label(ndimage.binary_dilation(ch, iterations=3))
        v = (B // 2).astype("uint8")
        v[mk] = (v[mk] * 0.6).astype("uint8")
        im = Image.fromarray(v)
        dr = ImageDraw.Draw(im)
        for sl in ndimage.find_objects(lab):
            cx, cy = (sl[1].start + sl[1].stop) / 2, (sl[0].start + sl[0].stop) / 2
            dr.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=(255, 0, 255), width=3)
        im = im.resize((960, 540), Image.LANCZOS)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 960, 30], fill=(16, 18, 24))
        dr.text((8, 3), "%s/%s — 覆いの外で差 > 24 の画素 %d 個・%d か所（桃色の丸）・暗い所 = 覆い" % (grp, scene, n, k), fill=(240, 240, 245), font=F)
        tiles.append(im)
    cols = 2
    rows = (len(tiles) + cols - 1) // cols
    sh = Image.new("RGB", (cols * 960 + (cols - 1) * 8, rows * 540 + (rows - 1) * 8), (10, 10, 12))
    for i, t in enumerate(tiles):
        sh.paste(t, ((i % cols) * 968, (i // cols) * 548))
    sh.save(out, quality=88)
    print("書いた %s（%d 場面）" % (out, len(tiles)))


if __name__ == "__main__":
    main()
