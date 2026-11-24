# -*- coding: utf-8 -*-
"""§5w-1: 書体の候補を同じ瞬間で並べる（撮る口 xgear.CCShotPair 6 = a1_ a4_ a5_ a6_ が同じ瞬間・時間を止めて撮った枚）。
   上 = お手本（concept/ref/CORE_CONQUEST/hud_goal_ref.png）の同じ場所の切り出し（参照 = 形を写さない・並べて見るだけ）/ 下 = A・D・E・F。
   切り出し = 上の得点の帯（中央 40%・上 13%）と下の自機の板 + スキルの列（左 62%・下 20%）。

   py -3 -X utf8 font_sheet.py <撮った dir> <枚の名前の後ろ（例 m_080）> <出力 jpg>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

d, shot, out = sys.argv[1], sys.argv[2], sys.argv[3]
REF = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "concept", "ref", "CORE_CONQUEST", "hud_goal_ref.png")
SETS = ((1, "A Tomorrow + M PLUS 1p（今の既定）"), (4, "D Kanit + M PLUS 1p"), (5, "E IBM Plex Sans Condensed + IBM Plex Sans JP"), (6, "F Titillium Web + M PLUS 1p"))


def label_font():
    for f in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        try:
            return ImageFont.truetype(f, 15)
        except Exception:
            pass
    return ImageFont.load_default()


LF = label_font()


def crops(im):
    w, h = im.size
    top = im.crop((int(w * 0.30), 0, int(w * 0.70), int(h * 0.13)))
    bl = im.crop((0, int(h * 0.80), int(w * 0.62), h))
    return top, bl


def row(im, lab, tw):
    top, bl = crops(im)
    k = tw / float(top.size[0] + bl.size[0])
    top = top.resize((max(1, int(top.size[0] * k)), max(1, int(top.size[1] * k))))
    bl = bl.resize((max(1, int(bl.size[0] * k)), max(1, int(bl.size[1] * k))))
    hh = max(top.size[1], bl.size[1])
    c = Image.new("RGB", (tw, hh + 22), (0, 0, 0))
    c.paste(top, (0, 22))
    c.paste(bl, (top.size[0], 22))
    ImageDraw.Draw(c).text((6, 2), lab, fill=(255, 230, 80), font=LF)
    return c


rows = []
TW = 1600
ref = Image.open(REF).convert("RGB")
rows.append(row(ref, "お手本 hud_goal_ref.png（参照・同じ場所の切り出し）", TW))
for k, lab in SETS:
    p = os.path.join(d, "a%d_%s.png" % (k, shot))
    rows.append(row(Image.open(p).convert("RGB"), lab, TW))
H = sum(r.size[1] for r in rows)
sheet = Image.new("RGB", (TW, H), (0, 0, 0))
y = 0
for r in rows:
    sheet.paste(r, (0, y))
    y += r.size[1]
sheet.save(out, quality=90)
print(out, sheet.size)
