# -*- coding: utf-8 -*-
"""紹介映像のテスト撮影: 1-3 の最後のコマと参照（Downloads/XGEAR_film_F2/ref/2-3_start_v01.png）を横に並べた画を作る（F2 §1-2）。
   🔴 参照の画が入るので、出力はリポジトリに入れない（Saved/FilmShots と Downloads/XGEAR_film_F2/out と C:/xgear_tools/film だけ）。
   py -3 -X utf8 tools/film/film_compare.py [カットの名前 = 1-3_v01]"""
import glob
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
name = sys.argv[1] if len(sys.argv) > 1 else "1-3_v01"
D = "C:/UE/XGear5/Saved/FilmShots/"
OUT2 = r"C:\Users\佐藤　陸\Downloads\XGEAR_film_F2\out"
fr = sorted(glob.glob(D + "%s/frames/%s_*.png" % (name, name)))
last = Image.open(fr[-1]).convert("RGB")
ref = Image.open(r"C:\Users\佐藤　陸\Downloads\XGEAR_film_F2\ref\2-3_start_v01.png").convert("RGB").resize((1920, 1080), Image.LANCZOS)
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryob.ttc", 34)
im = Image.new("RGB", (1920 * 2, 1080 + 70), (14, 14, 20))
d = ImageDraw.Draw(im)
d.text((20, 14), "左 = UE の %s の最後のコマ（%d 枚目）｜ 右 = 参照 ref/2-3_start_v01.png（昼の光と空）" % (name, len(fr)), font=F, fill=(240, 240, 250))
im.paste(last, (0, 70))
im.paste(ref, (1920, 70))
dst = "C:/xgear_tools/film/1-3_vs_2-3_v01.jpg"
im.save(dst, quality=92)
for q in (D, OUT2):
    shutil.copy2(dst, os.path.join(q, "1-3_vs_2-3_v01.jpg"))
im.resize((1920, 575), Image.LANCZOS).save("C:/xgear_tools/film/1-3_vs_2-3_small.jpg", quality=88)


def st(x, box):
    a = np.asarray(x.crop(box)).reshape(-1, 3).astype(float)
    return tuple(int(round(v)) for v in a.mean(axis=0))


print("[FILM-CMP] 空（雲の無い青い所）: UE %s ｜ 参照 %s" % (st(last, (1500, 300, 1900, 520)), st(ref, (1150, 250, 1650, 420))))
print("[FILM-CMP] 床（下の 12%%）: UE %s ｜ 参照 %s" % (st(last, (1100, 950, 1900, 1080)), st(ref, (500, 960, 1900, 1080))))
print("[FILM-CMP] 水道橋の石（日の当たる柱）: UE %s ｜ 参照 %s" % (st(last, (560, 640, 640, 760)), st(ref, (40, 420, 130, 600))))
print("[FILM-CMP] 並べた画 → %s（と Saved/FilmShots・Downloads/XGEAR_film_F2/out）" % dst)
