# -*- coding: utf-8 -*-
"""HUD4j: 節の丸のある所ごとに、版を横に並べる（等倍の段と 3 倍の段）。
  使い方: py -3 -X utf8 sheet3.py <出す画> "<列の名前 1>,<列の名前 2>,..." <行>...
          行 = "見出し|枚 1|枚 2|...|cx,cy|半分の幅"（枚の数 = 列の数）
  1 行 = 見出し ｜ 各版 ×1 ｜ 各版 ×3 ｜ 隣どうしの違う画素（差 > 3）の数"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def font(sz):
    for f in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:  # noqa: BLE001
            pass
    return ImageFont.load_default()


def main():
    out, cols = sys.argv[1], sys.argv[2].split(",")
    rows = []
    for a in sys.argv[3:]:
        q = a.split("|")
        t, imgs, c, hw = q[0], q[1:-2], q[-2], int(q[-1])
        cx, cy = [int(v) for v in c.split(",")]
        box = (cx - hw, cy - hw, cx + hw, cy + hw)
        crops = [Image.open(p).convert("RGB").crop(box) for p in imgs]
        ds = []
        for i in range(len(crops) - 1):
            d = np.abs(np.asarray(crops[i]).astype(int) - np.asarray(crops[i + 1]).astype(int)).max(axis=2)
            ds.append("%d（最大 %d）" % (int((d > 3).sum()), int(d.max())))
        rows.append((t, crops, ds, box))
    F, Fs = font(17), font(13)
    g, W, n = 10, rows[0][1][0].size[0], len(cols)
    tw = 400
    width = tw + (W + g) * n + 16 + (W * 3 + g) * n + g
    height = sum(W * 3 + 30 for _ in rows) + 34
    sh = Image.new("RGB", (width, height), (22, 24, 30))
    dr = ImageDraw.Draw(sh)
    for i, cn in enumerate(cols):
        dr.text((tw + (W + g) * i, 4), cn[:2] if len(cn) > 4 else cn, fill=(200, 205, 215), font=Fs)
        dr.text((tw + (W + g) * n + 16 + (W * 3 + g) * i, 4), cn + "（3 倍）", fill=(200, 205, 215), font=Fs)
    y = 30
    for t, crops, ds, box in rows:
        dr.text((g, y + 4), t, fill=(235, 238, 245), font=F)
        dr.text((g, y + 30), "箱 (%d, %d)〜(%d, %d)" % box, fill=(160, 170, 185), font=Fs)
        dr.text((g, y + 50), "違う画素: " + " → ".join(ds), fill=(160, 170, 185), font=Fs)
        for i, c in enumerate(crops):
            sh.paste(c, (tw + (W + g) * i, y))
            sh.paste(c.resize((W * 3, W * 3), Image.NEAREST), (tw + (W + g) * n + 16 + (W * 3 + g) * i, y))
        y += W * 3 + 30
    sh.save(out)
    print("書いた %s（%d 行・%d x %d）" % (out, len(rows), width, height))


if __name__ == "__main__":
    main()
