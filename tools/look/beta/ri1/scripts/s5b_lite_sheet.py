# -*- coding: utf-8 -*-
# B: 軽い床の案の同じ瞬間の続きの枚（口 0 → 1 → 2 → 3 → 0）を並べる + 差の量
from PIL import Image, ImageDraw, ImageFont, ImageChops
import os, sys
D = sys.argv[1]
names = ["今の形（口 0）", "案 1 = 遠い場の小さいかけら無し", "案 2 = 遠い場のかけら・冷気・粉 無し", "案 3 = 全部の場で小さいかけら無し"]
f = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 30)
os.makedirs("assets/preview/CC", exist_ok=True)
for sc, box in (("LA", (0.18, 0.12, 0.82, 0.62)), ("LB", (0.10, 0.12, 0.95, 0.70)), ("LC", (0.0, 0.25, 1.0, 1.0))):
    ims = [Image.open("{}/{}_{:04d}.jpg".format(D, sc, i)).convert("RGB") for i in range(5)]
    W, H = ims[0].size
    b = (int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H))
    cw, ch = b[2] - b[0], b[3] - b[1]
    sheet = Image.new("RGB", (cw * 2 + 12, (ch + 44) * 2 + 4), (20, 20, 24))
    dr = ImageDraw.Draw(sheet)
    for i in range(4):
        x, y = (i % 2) * (cw + 12), (i // 2) * (ch + 44)
        dr.text((x + 8, y + 4), names[i], fill=(255, 235, 150), font=f)
        sheet.paste(ims[i].crop(b), (x, y + 44))
    out = "assets/preview/CC/ri1_s5b_lite_{}.jpg".format(sc)
    sheet.save(out, quality=88)
    def diff(a, c):
        h = ImageChops.difference(a.crop(b), c.crop(b)).convert("L").histogram()
        return 100.0 * sum(h[24:]) / sum(h)
    print(sc, W, H, "差が 24 を越える画素の割合: 案1 {:.2f}・案2 {:.2f}・案3 {:.2f}・口0 の 2 枚（地） {:.2f} ｜ {} KB".format(diff(ims[0], ims[1]), diff(ims[0], ims[2]), diff(ims[0], ims[3]), diff(ims[0], ims[4]), os.path.getsize(out) // 1024))
