# -*- coding: utf-8 -*-
# tune6: 枚を 1 枚に並べる（読むだけ）。
#   使い方: py -3 -X utf8 t6_sheet.py <出力.jpg> <列の数> <枚の幅> "<名札>=<枚>" …   （枚が無い = 「未撮影」と赤字）
#           名札に「|」を入れると改行。--crop x0,y0,x1,y1（0〜1 の比）で全部の枚を同じ所で切る
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def font(sz):
    for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        if os.path.isfile(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def main():
    a = sys.argv[1:]
    crop = None
    if "--crop" in a:
        i = a.index("--crop")
        crop = [float(v) for v in a[i + 1].split(",")]
        del a[i:i + 2]
    out, ncol, cw = a[0], int(a[1]), int(a[2])
    items = [s.rsplit("=", 1) for s in a[3:]]      # 名札に「=」が入っていてもよい（枚のパスには入らない）
    F = font(max(13, cw // 34))
    lab = F.size + 10
    ims = []
    for t, p in items:
        if os.path.isfile(p):
            im = Image.open(p).convert("RGB")
            if crop:
                W, H = im.size
                im = im.crop((int(crop[0] * W), int(crop[1] * H), int(crop[2] * W), int(crop[3] * H)))
            ims.append((t, im))
        else:
            ims.append((t, None))
    ar = next((im.size[1] / im.size[0] for _, im in ims if im is not None), 9 / 16)
    ch = int(cw * ar)
    nrow = (len(ims) + ncol - 1) // ncol
    sheet = Image.new("RGB", (ncol * (cw + 4), nrow * (ch + lab + 4)), (18, 18, 22))
    d = ImageDraw.Draw(sheet)
    for k, (t, im) in enumerate(ims):
        x, y = (k % ncol) * (cw + 4), (k // ncol) * (ch + lab + 4)
        d.text((x + 5, y + 3), t.replace("|", " "), font=F, fill=(235, 235, 235))
        if im is None:
            d.text((x + 6, y + lab + 20), "（枚が無い = 未撮影）", font=F, fill=(255, 120, 120))
        else:
            sheet.paste(im.resize((cw, ch), Image.LANCZOS), (x, y + lab))
    sheet.save(out, quality=88)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
