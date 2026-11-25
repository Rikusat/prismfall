# -*- coding: utf-8 -*-
"""β フィールドの改良（docs/80 13.20）: 框の枚を並べた 1 枚（ラベル付き）。
   py -3 -X utf8 f1_sheet.py <出力 jpg> <列の数> <幅 px> "<枚のパス>=<ラベル>" ...
   枚のパスは C:/xgear_tools/board/<ラン>/frame_NN_<框>_<状態>.png。框の番号は glob で拾う（"<ラン>/<框>_<状態>" と書けば番号を探す）"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
out, ncol, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
items = []
for a in sys.argv[4:]:
    p, lab = a.split("=", 1)
    if not os.path.exists(p):
        d, fs = os.path.split(p)
        hits = sorted(glob.glob(os.path.join("C:/xgear_tools/board", d, "frame_*_" + fs + ".png")))
        hits = [h for h in hits if os.path.basename(h).split("_", 2)[2] == fs + ".png"]
        if not hits:
            print("無い:", p)
            continue
        p = hits[0]
    items.append((p, lab))
ims = []
for p, lab in items:
    im = Image.open(p).convert("RGB")
    h = int(im.height * w / im.width)
    ims.append((im.resize((w, h), Image.LANCZOS), lab))
h = max(i.height for i, _ in ims)
nrow = (len(ims) + ncol - 1) // ncol
sheet = Image.new("RGB", (w * ncol, h * nrow), (20, 20, 24))
try:
    f = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", max(14, w // 40))
except Exception:  # noqa: BLE001
    f = ImageFont.load_default()
d = ImageDraw.Draw(sheet)
for k, (im, lab) in enumerate(ims):
    x, y = (k % ncol) * w, (k // ncol) * h
    sheet.paste(im, (x, y))
    tw = d.textlength(lab, font=f)
    d.rectangle([x, y, x + tw + 12, y + f.size + 10], fill=(10, 10, 16))
    d.text((x + 6, y + 4), lab, fill=(255, 255, 255), font=f)
os.makedirs(os.path.dirname(out), exist_ok=True)
sheet.save(out, quality=88)
print(out, sheet.size)
