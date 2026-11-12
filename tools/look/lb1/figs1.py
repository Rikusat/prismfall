# -*- coding: utf-8 -*-
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
S = os.path.dirname(os.path.abspath(__file__))
PR = os.path.join(os.path.dirname(S), "lb0", "proto")
OUT = r"C:\Users\佐藤　陸\prismfall\prismfall\assets\preview\CC"
font = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 19)
def fr(d, n, s): return glob.glob(os.path.join(S, d, "frame_*_%s_%s.png" % (n, s)))[0]
W, H = 800, 450
def sheet(title, cells, cols, out):
    rows = (len(cells) + cols - 1) // cols
    sh = Image.new("RGB", (W * cols, (H + 30) * rows + 36), (10, 12, 26))
    d = ImageDraw.Draw(sh)
    d.text((10, 7), title, font=font, fill=(255, 220, 140))
    for i, (cap, im) in enumerate(cells):
        x, y = (i % cols) * W, 36 + (i // cols) * (H + 30)
        sh.paste(im.convert("RGB").resize((W, H), Image.LANCZOS), (x, y + 28))
        d.text((x + 6, y + 2), cap, font=font, fill=(235, 235, 245))
    sh.save(os.path.join(OUT, out), quality=90)
    print(out)
crop = (60, 40, 1340, 760)
sheet("L-B 段 1 結晶 v2: 上限と下限を同じ盤面の光で（UE・框 xcr / vf）と試作の 2 枚（オフライン）— 数は REPORT_LB_1 §3",
      [("UE 上限（濃淡 1 = 全部の結晶）框 xcr", Image.open(fr("g4", "xcr", "B1")).crop(crop)), ("UE 下限（濃淡 0 = 全部の結晶）框 xcr", Image.open(fr("g4", "xcr", "B5")).crop(crop)),
       ("試作 v2（上限の元・LB0_5 の中段右）", Image.open(os.path.join(PR, "proto_v2.png"))), ("試作 v2 − 明暗のある環境（下限の元・LB0_5 の下段左）", Image.open(os.path.join(PR, "proto_v2_flatenv.png"))),
       ("UE 既定（濃淡 = 場所で決まる）框 vf", Image.open(fr("g2", "vf", "A"))), ("UE 前（C-2N-G = xgear.LB 0）框 vf", Image.open(fr("g2", "vf", "B1")))], 2, "LB1_1_crystal_upper_lower.jpg")
sheet("L-B 段 1（途中）: 左 = xgear.LB 既定（光 40 lx・空 1.6・EV −0.75 + 距離場の陰 + VSM・床 v2・発光・結晶 v2）/ 右 = xgear.LB 0（C-2N-G）— 同じランの A/B",
      [("vA（aaa_ref と同じ構図の固定の框）既定", Image.open(fr("g2", "vA", "A"))), ("vA  xgear.LB 0", Image.open(fr("g2", "vA", "B1"))),
       ("d3m（暗い東・p10 35.3 = 下限 37 を割る）既定", Image.open(fr("g2", "d3m", "A"))), ("d3m  xgear.LB 0（p10 46.6）", Image.open(fr("g2", "d3m", "B1"))),
       ("xcc（コア）既定", Image.open(fr("g2", "xcc", "A"))), ("xcc  xgear.LB 0", Image.open(fr("g2", "xcc", "B1"))),
       ("xcv 既定", Image.open(fr("g2", "xcv", "A"))), ("xcv  xgear.LB 0", Image.open(fr("g2", "xcv", "B1")))], 2, "LB1_2_before_after.jpg")
