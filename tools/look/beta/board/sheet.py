# -*- coding: utf-8 -*-
"""框の枚を並べる（行 = 框・列 = 状態 か、行 = 版・列 = 框）。
   py -3 -X utf8 tools/look/beta/board/sheet.py <出力.jpg> --cells "<dir>|<框>|<状態>|<札>" ... [--cols N] [--w 640] [--crop x0,y0,x1,y1（0〜1）]
   <状態> = A / B / B2 / B3 / A2（frame_NN_<框>_<状態>.png）"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def find(d, frame, state):
    g = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (frame, state)))
    return g[0] if g else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--cells", nargs="+", required=True)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--w", type=int, default=640)
    ap.add_argument("--crop", default="")
    ap.add_argument("--q", type=int, default=88)
    a = ap.parse_args()
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", max(14, a.w // 36))
    except Exception:  # noqa: BLE001
        font = ImageFont.load_default()
    ims = []
    for c in a.cells:
        d, fr, st, lab = (c.split("|") + ["", "", ""])[:4]
        p = find(d, fr, st) if not os.path.isfile(d) else d
        if not p:
            print("無い:", c)
            im = Image.new("RGB", (a.w, a.w * 9 // 16), (60, 0, 0))
        else:
            im = Image.open(p).convert("RGB")
            if a.crop:
                x0, y0, x1, y1 = [float(v) for v in a.crop.split(",")]
                im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
            im = im.resize((a.w, int(a.w * im.height / im.width)), Image.LANCZOS)
        dr = ImageDraw.Draw(im)
        t = lab or ("%s %s" % (fr, st))
        bb = dr.textbbox((0, 0), t, font=font)
        dr.rectangle((0, 0, bb[2] + 12, bb[3] + 8), fill=(12, 10, 28))
        dr.text((6, 3), t, fill=(255, 255, 255), font=font)
        ims.append(im)
    h = max(i.height for i in ims)
    rows = (len(ims) + a.cols - 1) // a.cols
    W = Image.new("RGB", (a.cols * a.w, rows * h), (0, 0, 0))
    for k, im in enumerate(ims):
        W.paste(im, ((k % a.cols) * a.w, (k // a.cols) * h))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    W.save(a.out, quality=a.q)
    print("ok", a.out, W.size)


if __name__ == "__main__":
    main()
