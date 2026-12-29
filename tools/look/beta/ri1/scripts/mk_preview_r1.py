# -*- coding: utf-8 -*-
"""本作成 1 回目: 並べた画（前 c22 ｜ 初稿 ｜ 最後）を昼と夜で作る: mk_preview_r1.py <最後の札の頭> [出す場所]
  札の頭 = 夜は <頭>n・昼は <頭>d（D:/xgear_tools/vfx_r1/cap の下）。出す物 = vfx_r1_night.jpg・vfx_r1_day.jpg
"""
import sys
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding="utf-8")
CAP = "D:/xgear_tools/vfx_r1/cap/"
F1 = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 20); F2 = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 26)
ROWS = [("構え（自分）", "S1", 5, (300, 440, 1620, 1060)), ("構え（敵 6.5 m）", "S2", 8, (740, 330, 1380, 631)), ("破甲（敵 6.5 m）", "K1", 5, (900, 390, 1412, 630)), ("破甲（自分が受けた）", "K4", 7, (480, 560, 1440, 1011)),
        ("ゲートインパクト（自分）", "G1", 3, (240, 330, 1680, 1006)), ("ゲートインパクト（敵 20 m）", "G3", 6, (320, 230, 1600, 831)), ("制圧 2 倍（自分）", "G1", 14, (300, 440, 1620, 1060)),
        ("加速パネル（自分が置いた）", "P1", 11, (240, 330, 1680, 1006)), ("加速パネル（敵が置いた）", "P3", 12, (500, 330, 1460, 781)), ("加速パネルを踏む", "P2", 58, (240, 400, 1680, 1076))]
W = 630


def main():
    new = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else "assets/preview/CC"
    for sky, nm, name in (("n", "夜", "vfx_r1_night"), ("d", "昼", "vfx_r1_day")):
        cols = (("前（ビルド c22）", "b0" + sky), ("初稿", "r1a_" + sky), ("最後", new + sky)); rows = []
        for t, sc, i, c in ROWS:
            h = round(W * (c[3] - c[1]) / (c[2] - c[0])); r = Image.new("RGB", (W * 3 + 8, h))
            for j, (_, d) in enumerate(cols):
                r.paste(Image.open("%s%s/%s_%04d.jpg" % (CAP, d, sc, i)).convert("RGB").crop(c).resize((W, h), Image.LANCZOS), (j * (W + 4), 0))
            dr = ImageDraw.Draw(r); w = dr.textlength(t, font=F1); dr.rectangle((0, 0, w + 14, 30), fill=(0, 0, 0)); dr.text((7, 2), t, font=F1, fill=(255, 255, 255)); rows.append(r)
        H = 44 + sum(r.size[1] + 4 for r in rows); o = Image.new("RGB", (W * 3 + 8, H), (18, 18, 24)); dr = ImageDraw.Draw(o)
        for j, (t, _) in enumerate(cols):
            dr.text((j * (W + 4) + 8, 6), "%s ・ %s" % (t, nm), font=F2, fill=(255, 255, 255))
        y = 44
        for r in rows:
            o.paste(r, (0, y)); y += r.size[1] + 4
        p = "%s/%s.jpg" % (out, name); o.save(p, quality=88); print(p, o.size)


main()
