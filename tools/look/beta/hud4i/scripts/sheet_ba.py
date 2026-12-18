# -*- coding: utf-8 -*-
"""HUD4i: 直した所ごとに、前と後を等倍と 3 倍で並べた 1 枚の画を書く。
  使い方: py -3 -X utf8 sheet_ba.py <出す画> <行>...   行 = "見出し|前の枚|後の枚|cx,cy|半分の幅[,半分の高さ]"
  1 行 = 見出し ｜ 前 ×1 ｜ 後 ×1 ｜ 前 ×3 ｜ 後 ×3 ｜ 違う画素（差 > 3）の数と差の最大"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def font(sz):
    for f in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:  # noqa: BLE001
            pass
    return ImageFont.load_default()


def main():
    out = sys.argv[1]
    rows = []
    for a in sys.argv[2:]:
        t, pa, pb, c, hw = a.split("|")
        cx, cy = [int(v) for v in c.split(",")]
        hh = hw.split(",")
        w2, h2 = int(hh[0]), int(hh[-1])
        A = Image.open(pa).convert("RGB"); B = Image.open(pb).convert("RGB")
        box = (cx - w2, cy - h2, cx + w2, cy + h2)
        ca, cb = A.crop(box), B.crop(box)
        d = np.abs(np.asarray(ca).astype(int) - np.asarray(cb).astype(int)).max(axis=2)
        rows.append((t, ca, cb, int((d > 3).sum()), int(d.max()), box))
    F, Fs = font(17), font(13)
    g = 10
    W = max(r[1].size[0] for r in rows);
    tw = 430
    width = tw + (W + g) * 2 + (W * 3 + g) * 2 + g
    height = sum(max(r[1].size[1] * 3, 60) + 34 for r in rows) + 30
    sh = Image.new("RGB", (width, height), (22, 24, 30))
    dr = ImageDraw.Draw(sh)
    x1, x2, x3, x4 = tw, tw + W + g, tw + (W + g) * 2, tw + (W + g) * 2 + W * 3 + g
    for x, s in ((x1, "前 ×1"), (x2, "後 ×1"), (x3, "前 ×3"), (x4, "後 ×3")):
        dr.text((x, 4), s, fill=(200, 205, 215), font=Fs)
    y = 26
    for t, ca, cb, n, dm, box in rows:
        w, h = ca.size
        dr.text((g, y + 4), t, fill=(235, 238, 245), font=F)
        dr.text((g, y + 30), "箱 (%d, %d)〜(%d, %d)・違う画素 %d 個・差の最大 %d" % (box[0], box[1], box[2], box[3], n, dm), fill=(160, 170, 185), font=Fs)
        sh.paste(ca, (x1, y)); sh.paste(cb, (x2, y))
        sh.paste(ca.resize((w * 3, h * 3), Image.NEAREST), (x3, y)); sh.paste(cb.resize((w * 3, h * 3), Image.NEAREST), (x4, y))
        y += max(h * 3, 60) + 34
    sh.save(out)
    print("書いた %s（%d 行・%d x %d）" % (out, len(rows), width, height))


if __name__ == "__main__":
    main()
